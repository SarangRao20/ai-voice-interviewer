"""One live interview, independent of the network: it turns speech events into spoken replies.

Candidate side: `on_speech_start` and `on_transcript` are called as the speech recogniser reports.
Interviewer side: replies are pushed through an `Outbox`, which the WebSocket endpoint implements.

Messages the outbox receives (JSON events, plus binary audio):
    {"type": "status", "status": "listening" | "thinking" | "speaking"}
    {"type": "question", "index": 0, "total": 3, "text": "..."}      the question now being discussed
    {"type": "reply_start", "reply_id": 1, "text": "..."}            what is about to be spoken
    audio(reply_id, pcm16 bytes)                                      streamed while the reply is synthesised
    {"type": "reply_end", "reply_id": 1}
    {"type": "caption", "text": "..."}                                the candidate's finished turn
    {"type": "ended"}
"""

import asyncio
import logging
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from dataclasses import asdict, replace
from statistics import median
from typing import Protocol

from app.config import settings
from app.interview import adapter as question_adapter
from app.interview import engine
from app.interview.domain import Action, Progress, Proposal, Script, Turn
from app.voice import turn_taking
from app.voice.script_audio import ScriptAudio

log = logging.getLogger(__name__)

# While the recogniser reports speech it has not transcribed yet, the turn cannot be over: check again shortly.
STILL_SPEAKING_RECHECK_SECONDS = 0.25
# A speech start with no transcript after this long (noise, a lost event) stops holding the turn open.
UNTRANSCRIBED_SPEECH_LIMIT_SECONDS = 30

# If the next move is not decided this soon after the turn ends, a short acknowledgement fills the gap,
# the way a person says "okay" while gathering their thoughts. Neutral words only: nothing that grades.
FILLER_AFTER_SECONDS = 0.4
FILLERS = ("Okay.", "Right.", "I see.")
# Said after this much silence once the interviewer has finished speaking, at most once each per question.
# The second comes before Gnani closes a recognition session after 60 s without speech.
NUDGES = (
    (12, "Take your time. Would you like me to repeat the question?"),
    (25, "Whenever you're ready. If you'd rather skip this one, just say so."),
)


def fixed_lines() -> list[str]:
    """Lines this module may speak, so their audio can be prepared before the call needs it."""
    return [*FILLERS, *(text for _, text in NUDGES), *engine.WAIT_LINES, engine.INTRODUCE, engine.RESTART_LINE]

# "Done": how long the recogniser gets to hand over the last words. "Let me finish": the silence that ends the
# turn anyway, for someone who forgets to press it.
DONE_SECONDS = 0.6
DONE_LIMIT_SECONDS = 2.0
HOLD_SECONDS = 15.0
# A cough, a key press or an echo also starts the recogniser. Only speech that goes on this long, or that
# turns out to hold words, stops the interviewer mid-sentence. The browser lowers its volume meanwhile.
BARGE_IN_AFTER_SECONDS = 0.6
# Sounds that show someone is listening. Said over the interviewer, they are not an answer.
BACKCHANNELS = frozenset("hmm hm mm mmm uh um okay ok yeah yes right haan acha achha हाँ हां अच्छा ठीक".split())  # noqa: SIM905


# Sounds made while thinking. On their own they are never an answer, whoever is speaking.
HESITATIONS = frozenset("hmm hm mm mmm uh uhh um umm हम्म".split())  # noqa: SIM905


def _only(text: str, sounds: frozenset[str]) -> bool:
    words = [word.strip(".,!?।…-").casefold() for word in re.split(r"\s+", text.strip())]
    return all(word in sounds for word in words if word)


def is_backchannel(text: str) -> bool:
    return _only(text, BACKCHANNELS)


class Outbox(Protocol):
    async def event(self, payload: dict) -> None: ...
    async def audio(self, reply_id: int, pcm: bytes) -> None: ...


class Speaker(Protocol):
    def stream(self, text: str) -> AsyncIterator[bytes]: ...


class Proposer(Protocol):
    async def propose(
        self, script: Script, progress: Progress, transcript: Sequence[Turn], remaining_seconds: float
    ) -> Proposal: ...


async def _chain(*streams: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    for stream in streams:
        async for chunk in stream:
            yield chunk


class InterviewSession:
    def __init__(
        self,
        script: Script,
        proposer: Proposer,
        speaker: Speaker,
        outbox: Outbox,
        on_end: Callable[[], Awaitable[None]] | None = None,
        turn_wait: Callable[[str], float] = turn_taking.wait_seconds,
        silence_ms: int = 0,
        filler_after: float = FILLER_AFTER_SECONDS,
        nudges: Sequence[tuple[float, str]] = NUDGES,
        clock: Callable[[], float] = time.monotonic,
        checkpoint: dict | None = None,
        save: Callable[[dict], Awaitable[None]] | None = None,
        elapsed: float = 0,
        script_audio: ScriptAudio | None = None,
        barge_in_after: float = BARGE_IN_AFTER_SECONDS,
        adapt: Callable[..., Awaitable[dict[str, str]]] | None = None,
    ):
        self._script = script
        # Lines whose audio may be kept for reuse. Agent-written lines are spoken once and not cached.
        self._fixed = {*fixed_lines(), *engine.scripted_lines(script), engine.WRAP_UP, engine.CLOSING}
        self._proposer = proposer
        self._speaker = speaker
        self._script_audio = script_audio
        self._outbox = outbox
        self._on_end = on_end
        # The recogniser may split one answer at a pause, so a turn ends only after this much quiet.
        self._turn_wait = turn_wait
        self._silence_ms = silence_ms
        self._filler_after = filler_after
        self._nudges = nudges
        self._fillers_said = 0
        self._nudges_said = 0
        self._nudge_timer: asyncio.TimerHandle | None = None
        # When the browser will finish playing what was sent: synthesis runs faster than playback.
        self._speech_ends_at = 0.0
        self._clock = clock

        state = checkpoint or {}
        self._save = save
        self._started_at = clock() - elapsed
        self._progress = Progress(**state.get("progress", {}))
        self._records = state.get("turns", [])
        self._assessments = state.get("assessments", {})
        self._closing = state.get("closing", False)
        self._segments: list[str] = []
        self._draft: asyncio.Task[tuple[Proposal, dict | None]] | None = None
        self._pending_proposals: set[asyncio.Task[tuple[Proposal, dict | None]]] = set()
        self._merge_timer: asyncio.TimerHandle | None = None
        self._heard_at = 0.0
        # Utterances the recogniser has started but not transcribed. A segment's transcript often arrives
        # after the candidate has already started speaking again, so a timer alone would cut them off.
        self._untranscribed = 0
        self._speech_started_at = 0.0
        self._speech_phase: str | None = None
        self._stt_ms: int | None = None
        # Set by the candidate's own controls: waiting for them to say they are done, and when they did.
        self._hold = False
        self._done_at: float | None = None
        self._turn_task: asyncio.Task | None = None
        self._adapt_task: asyncio.Task | None = None
        self._adapt = adapt or question_adapter.adapt_questions
        self._reply_id = 0
        self._interrupted_reply = 0
        self._barge_in_after = barge_in_after
        self._barge_timer: asyncio.TimerHandle | None = None
        self._barge_task: asyncio.Task | None = None
        self._speech_lock = asyncio.Lock()
        self._ended = False

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(Turn(row["speaker"], row["text"]) for row in self._records)

    async def start(self) -> None:
        if self._closing:
            await self._finish()
            return
        if self._records:
            await self._announce_question()
            if self._records[-1]["speaker"] == "candidate":
                self._turn_task = asyncio.create_task(self._decide())
                await self._turn_task
                if self._segments and not self._ended:
                    self._arm_merge_timer()
                return
            await self._say(self._progress.last_asked)
        else:
            decision = engine.opening(self._script)
            self._progress = decision.progress
            await self._record(Turn("interviewer", f"{decision.lead} {decision.say}".strip()))
            await self._announce_question()
            await self._say(decision.say, scripted=True)
        await self._listen()

    async def on_speech_start(self) -> None:
        """More speech is coming, so the answer being assembled is not finished."""
        self._untranscribed += 1
        self._speech_started_at = self._clock()
        self._speech_phase = self._phase_label()
        self._cancel_nudge()
        if self._segments:
            # Keep checking buffered words even if STT never returns this new segment.
            self._arm_merge_timer()
        elif self._nudges_said < len(self._nudges) and not self._closing and not self._ended:
            # A noise event may never produce a final transcript to restart the silence timer.
            self._nudge_timer = asyncio.get_running_loop().call_later(
                UNTRANSCRIBED_SPEECH_LIMIT_SECONDS, self._nudge
            )
        self._discard_draft()
        if not self._audible():
            await self._interrupt()
        elif not self._barge_timer:
            self._barge_timer = asyncio.get_running_loop().call_later(self._barge_in_after, self._barge_in)

    def _audible(self) -> bool:
        """Whether the candidate is hearing, or about to hear, the interviewer."""
        return self._speech_lock.locked() or self._clock() < self._speech_ends_at

    def _cancel_barge_in(self) -> None:
        if self._barge_timer:
            self._barge_timer.cancel()
            self._barge_timer = None

    def _barge_in(self) -> None:
        self._cancel_barge_in()
        self._barge_task = asyncio.create_task(self._interrupt())

    async def _interrupt(self) -> None:
        self._interrupted_reply = self._reply_id
        self._speech_ends_at = min(self._speech_ends_at, self._clock())
        await self._outbox.event({"type": "interrupt", "reply_id": self._reply_id})

    def set_hold(self, hold: bool) -> None:
        """While on, a pause does not end their turn: only "Done", or a very long silence."""
        self._hold = hold
        if self._segments:
            self._arm_merge_timer()

    def finish_answer(self) -> None:
        """They pressed "Done": answer as soon as the last words have arrived."""
        if self._segments or self._untranscribed:
            self._done_at = self._clock()
            self._arm_merge_timer()

    def on_transcript(self, text: str, stt_ms: int | None = None) -> None:
        """`stt_ms` is the recogniser's own processing time for this segment, kept for the latency report."""
        self._untranscribed = max(0, self._untranscribed - 1)
        self._cancel_nudge()
        if self._ended or self._closing:
            return
        said_nothing = _only(text, HESITATIONS) or (self._audible() and is_backchannel(text))
        if self._barge_timer:
            if said_nothing:
                self._cancel_barge_in()
            else:
                self._barge_in()
        if said_nothing:
            if self._segments:
                self._arm_merge_timer()
            elif not self._untranscribed:
                self._done_at = None
                self._arm_nudge()
            return
        self._discard_draft()
        self._nudges_said = 0
        self._segments.append(text.strip())
        self._heard_at = self._clock()
        self._stt_ms = stt_ms
        if not self._turn_task or self._turn_task.done():
            # Start interpreting while the merge window is open. Only a settled turn can use this result.
            turns = self._question_turns()
            turns.append(Turn("candidate", " ".join(self._segments)))
            self._draft = asyncio.create_task(self._propose(turns))
            self._pending_proposals.add(self._draft)
            self._draft.add_done_callback(self._proposal_finished)
        self._arm_merge_timer()

    def _proposal_finished(self, task: asyncio.Task[Proposal]) -> None:
        self._pending_proposals.discard(task)
        if not task.cancelled():
            task.exception()  # Obsolete drafts may finish after their cancellation request.

    def _discard_draft(self) -> None:
        if self._draft:
            self._draft.cancel()
            self._draft = None

    async def close(self) -> None:
        self._cancel_merge_timer()
        self._cancel_nudge()
        self._cancel_barge_in()
        tasks = list(self._pending_proposals)
        if self._turn_task:
            tasks.append(self._turn_task)
        if self._adapt_task:
            tasks.append(self._adapt_task)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._draft = None
        self._adapt_task = None

    async def end(self) -> None:
        await self.close()
        if self._ended:
            return
        if self._segments:
            # A final STT segment can arrive just before End, inside the merge window.
            await self._record(Turn("candidate", " ".join(self._segments)))
            self._segments.clear()
        await self._finish()

    def _arm_merge_timer(self) -> None:
        self._cancel_merge_timer()
        if self._done_at is not None:
            wait = DONE_SECONDS
        elif self._hold:
            wait = HOLD_SECONDS
        else:
            wait = self._turn_wait(" ".join(self._segments)) if self._segments else 0
        self._merge_timer = asyncio.get_running_loop().call_later(wait, self._begin_turn)

    def _still_speaking(self) -> bool:
        if self._done_at is not None and self._clock() - self._done_at >= DONE_LIMIT_SECONDS:
            self._untranscribed = 0  # they said they are done: a sound with no words does not hold them
        if (
            self._untranscribed
            and self._clock() - self._speech_started_at >= UNTRANSCRIBED_SPEECH_LIMIT_SECONDS
        ):
            self._untranscribed = 0
        return self._untranscribed > 0

    def _cancel_merge_timer(self) -> None:
        if self._merge_timer:
            self._merge_timer.cancel()
            self._merge_timer = None

    def _begin_turn(self) -> None:
        self._merge_timer = None
        if self._turn_task and not self._turn_task.done():
            return  # the finished turn re-arms the timer if more speech is waiting
        if self._still_speaking():
            self._merge_timer = asyncio.get_running_loop().call_later(
                STILL_SPEAKING_RECHECK_SECONDS, self._begin_turn
            )
            return
        answer = " ".join(self._segments)
        self._segments.clear()
        self._done_at = None
        if not answer:
            return  # "Done" with nothing said
        draft, self._draft = self._draft, None
        timing = {"heard_at": self._heard_at, "stt_ms": self._stt_ms, "begun_at": self._clock()}
        self._turn_task = asyncio.create_task(self._answer(answer, draft, timing))

    async def _answer(self, answer: str, draft: asyncio.Task[Proposal] | None, timing: dict) -> None:
        try:
            await self._respond_to(answer, draft, timing)
        except Exception:
            # One bad turn must not end the interview: stay listening so the candidate can go on.
            log.exception("turn failed")
            await self._listen()
        finally:
            if draft:
                draft.cancel()
                await asyncio.gather(draft, return_exceptions=True)
        if self._segments and not self._ended:
            self._arm_merge_timer()

    async def _respond_to(self, answer: str, draft: asyncio.Task[Proposal] | None, timing: dict) -> None:
        await self._record(Turn("candidate", answer))
        await self._outbox.event({"type": "caption", "text": answer})
        await self._decide(draft, timing)

    def _phase_label(self) -> str:
        if self._progress.wrapping_up:
            return "wrap_up"
        if self._progress.introducing:
            return "mic_check" if self._progress.awaiting_ready else "intro"
        if self._progress.exploring:
            return "explore"
        return "core"

    def _question_id(self) -> str:
        # The introduction and explore turns are kept apart, so nothing said in them can score a role question.
        if self._progress.wrapping_up:
            return "wrap_up"
        if self._progress.introducing:
            return "intro"
        if self._progress.exploring:
            return f"x{self._progress.explored}"
        return self._script.questions[self._progress.question_index].id

    def _question_turns(self) -> list[Turn]:
        current = self._question_id()
        return [Turn(row["speaker"], row["text"]) for row in self._records if row["question"] == current]

    async def _propose(self, turns: list[Turn]) -> tuple[Proposal, dict | None]:
        remaining = self._script.duration_seconds - (self._clock() - self._started_at)
        script = replace(self._paced_script(), earlier=self._earlier())
        propose_with_trace = getattr(self._proposer, "propose_with_trace", None)
        if callable(propose_with_trace):
            return await propose_with_trace(script, self._progress, turns, remaining)
        proposal = await self._proposer.propose(script, self._progress, turns, remaining)
        return proposal, None

    def _paced_script(self) -> Script:
        """Rebuild pace from checkpointed timestamps, excluding warm-up and follow-ups."""
        starts = {}
        durations = {}
        for row in self._records:
            question = row["question"]
            if question == "intro" or "at" not in row:
                continue
            if row["speaker"] == "interviewer":
                starts.setdefault(question, row["at"])
            elif question in starts:
                durations.setdefault(question, row["at"] - starts[question])
        # Speculative proposals run before the current answer is saved.
        current = self._question_id()
        if current in starts and current not in durations:
            durations[current] = self._clock() - self._started_at - starts[current]
        return replace(self._script, answer_seconds=median(durations.values()) if durations else 0)

    def _earlier(self) -> tuple[str, ...]:
        """Rebuild bounded topic memory even after a refresh. Keep the original answer and latest detail."""
        current = self._question_id()
        topics = {q.id: q.text for q in self._script.questions}
        topics["intro"] = "Introduction"
        answers: dict[str, list[str]] = {}
        for row in self._records:
            key = row["question"]
            if row["speaker"] == "candidate" and key != current and key in topics:
                answers.setdefault(key, []).append(row["text"][:160])
        memory = []
        for key, replies in answers.items():
            detail = replies[0] if len(replies) == 1 else f"{replies[0]} … {replies[-1]}"
            memory.append(f"{topics[key][:100]} — {detail}")
        return tuple(memory)

    async def _decide(self, draft: asyncio.Task[Proposal] | None = None, timing: dict | None = None) -> None:
        await self._status("thinking")

        question = self._script.questions[self._progress.question_index]
        rows = [row for row in self._records if row["question"] == self._question_id()]
        proposal, trace = await self._await_proposal(
            draft or asyncio.create_task(self._propose(self._question_turns()))
        )
        # If the candidate started speaking during mic check and their transcript arrived after the
        # intro prompt began, treat it as a hearing confirmation instead of skipping the intro.
        if (
            self._speech_phase == "mic_check"
            and self._progress.introducing
            and not self._progress.awaiting_ready
            and rows
            and rows[-1]["speaker"] == "candidate"
            and len(rows[-1]["text"].split()) <= 10
        ):
            from app.interview.router_rules import ONLY_HEARING

            if ONLY_HEARING.fullmatch(rows[-1]["text"].strip()):
                proposal = Proposal(action=Action.REPEAT, intent="repeat")
        self._speech_phase = None
        decided_at = self._clock()
        if proposal.evaluation_pending and rows and rows[-1]["speaker"] == "candidate":
            rows[-1]["evaluationPending"] = True
        if proposal.intent == "skip" and rows and rows[-1]["speaker"] == "candidate":
            rows[-1]["skipped"] = True
        if (
            proposal.assessed
            and not self._progress.stretched
            and not self._progress.wrapping_up
            and not self._progress.exploring
            and not self._progress.introducing
            and not self._script.questions[self._progress.question_index].section
        ):
            # A point shown earlier stays shown; a newer finding on the same point replaces it.
            found = {finding["point"]: finding for finding in self._assessments.get(question.id, [])}
            for finding in proposal.findings:
                found[finding["point"]] = {**finding, "turnId": rows[finding["turn"] - 1]["id"]}
            self._assessments[question.id] = [found[point] for point in sorted(found)]
        was_introducing = self._progress.introducing
        prev_index = self._progress.question_index
        decision = engine.next_move(self._paced_script(), self._progress, proposal, self._clock() - self._started_at)
        self._progress = decision.progress
        self._closing = decision.action is Action.END
        # Kick off background adaptation for Q2+ once the introduction finishes (off the voice path).
        if (
            was_introducing
            and not self._progress.introducing
            and not self._closing
            and settings.adapt_questions
            and self._adapt_task is None
        ):
            self._start_adaptation()
        # Recorded as spoken: keep fairness metadata (hint/reframed/stretch/intent/askedAs) for review.
        metadata: dict = {}
        if decision.action is Action.PROBE:
            metadata = {"followUp": True, "depth": proposal.depth, "stretch": decision.progress.stretched}
        elif decision.action is Action.EXPLAIN:
            metadata = {"hint": True}
        elif decision.action is Action.REFRAME:
            metadata = {"reframed": True}
        elif decision.action is Action.NEXT_QUESTION and not self._progress.exploring and not self._progress.wrapping_up:
            moved_q = self._script.questions[self._progress.question_index]
            if self._progress.question_index != prev_index and moved_q.id in self._progress.asked_as:
                metadata["askedAs"] = self._progress.asked_as[moved_q.id]
        if proposal.intent:
            metadata["intent"] = proposal.intent
        if trace:
            metadata["trace"] = trace
        await self._record(Turn("interviewer", f"{decision.lead} {decision.say}".strip()), **metadata)
        reply = self._records[-1]
        if decision.action in (Action.NEXT_QUESTION, Action.PROBE, Action.EXPLAIN, Action.REFRAME, Action.RESTART):
            await self._announce_question()
        spoke_at = await self._say(
            decision.say,
            scripted=decision.say in self._fixed,
            lead=decision.lead,
        )
        if timing and spoke_at is not None:
            # Saved with the next turn, or when the interview ends: an extra write here would race a refresh.
            reply["latency"] = self._latency(timing, decided_at, spoke_at)
        if self._closing:
            await self._finish()
        else:
            await self._listen()

    def _start_adaptation(self) -> None:
        """Adapt upcoming core questions (strictly after current index) in the background."""
        upcoming = [
            q for i, q in enumerate(self._script.questions)
            if i > self._progress.question_index and not q.section
        ]
        parts = [
            self._progress.candidate_summary,
            ", ".join(self._progress.strengths),
            self._script.profile,
        ]
        background = " | ".join(part.strip() for part in parts if part.strip())
        if not upcoming or not background:
            return
        self._adapt_task = asyncio.create_task(self._run_adaptation(upcoming, background))

    async def _run_adaptation(self, upcoming: list, background: str) -> None:
        try:
            adapted = await self._adapt(upcoming, background)
            if not adapted or self._ended or self._closing:
                return
            # Apply ONLY to questions strictly after the current question_index when it lands.
            eligible_ids = {
                q.id for i, q in enumerate(self._script.questions)
                if i > self._progress.question_index and not q.section
            }
            fresh = {qid: text for qid, text in adapted.items() if qid in eligible_ids}
            if not fresh:
                return
            self._progress = replace(self._progress, asked_as={**self._progress.asked_as, **fresh})
            await self._persist()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.warning("background question adaptation failed", exc_info=True)

    async def _await_proposal(
        self, proposal: asyncio.Task[tuple[Proposal, dict | None]]
    ) -> tuple[Proposal, dict | None]:
        try:
            done, _ = await asyncio.wait({proposal}, timeout=self._filler_after)
            if not done:
                await self._say(FILLERS[self._fillers_said % len(FILLERS)], scripted=True, caption=False)
                self._fillers_said += 1
                await self._status("thinking")
            return await proposal
        finally:
            if not proposal.done():
                proposal.cancel()

    async def _listen(self) -> None:
        await self._status("listening")
        self._arm_nudge()

    def _arm_nudge(self) -> None:
        self._cancel_nudge()
        if self._ended or self._closing or self._nudges_said >= len(self._nudges):
            return
        after, _ = self._nudges[self._nudges_said]
        delay = max(0.0, self._speech_ends_at - self._clock()) + after
        self._nudge_timer = asyncio.get_running_loop().call_later(delay, self._nudge)

    def _cancel_nudge(self) -> None:
        if self._nudge_timer:
            self._nudge_timer.cancel()
            self._nudge_timer = None

    def _nudge(self) -> None:
        self._nudge_timer = None
        busy = self._turn_task and not self._turn_task.done()
        if busy or self._segments or self._ended or self._closing:
            return
        if self._still_speaking():
            self._nudge_timer = asyncio.get_running_loop().call_later(
                UNTRANSCRIBED_SPEECH_LIMIT_SECONDS - (self._clock() - self._speech_started_at), self._nudge
            )
            return
        _, text = self._nudges[self._nudges_said]
        self._nudges_said += 1
        self._turn_task = asyncio.create_task(self._speak_nudge(text))

    async def _speak_nudge(self, text: str) -> None:
        await self._record(Turn("interviewer", text))
        await self._say(text, scripted=True)
        if self._segments:
            self._arm_merge_timer()
        else:
            await self._listen()

    async def _finish(self) -> None:
        await self._persist()
        if self._on_end:
            await self._on_end()
        await self._outbox.event({"type": "ended"})
        self._ended = True

    def _latency(self, timing: dict, decided_at: float, spoke_at: float) -> dict:
        """Where the wait between the candidate's last word and the interviewer's first sound went.
        Measured on the server, so network time to the browser and to the speech services is not included."""

        def ms(seconds: float) -> int:
            return round(seconds * 1000)

        stages = {
            "silenceMs": self._silence_ms,
            "sttMs": timing["stt_ms"] or 0,
            "waitMs": ms(timing["begun_at"] - timing["heard_at"]),
            "thinkMs": ms(decided_at - timing["begun_at"]),
            "speakMs": ms(spoke_at - decided_at),
        }
        return {**stages, "totalMs": sum(stages.values())}

    async def _record(self, turn: Turn, **metadata) -> None:
        self._records.append(
            {
                "id": f"t{len(self._records) + 1}",
                "at": int(self._clock() - self._started_at),
                "question": self._question_id(),
                **asdict(turn),
                **metadata,
            }
        )
        await self._persist()

    async def _persist(self) -> None:
        if self._save:
            await self._save(
                {
                    "progress": asdict(self._progress),
                    "turns": self._records,
                    "assessments": self._assessments,
                    "closing": self._closing,
                }
            )

    async def _announce_question(self) -> None:
        index = self._progress.question_index
        await self._outbox.event(
            {
                "type": "question",
                "index": index,
                "total": len(self._script.questions),
                "text": self._progress.last_asked,
                **({"intro": True} if self._progress.introducing else {}),
                **({"wrapUp": True} if self._progress.wrapping_up else {}),
                **({"explore": True} if self._progress.exploring else {}),
            }
        )

    async def _say(
        self, text: str, *, scripted: bool = False, caption: bool = True, lead: str = ""
    ) -> float | None:
        """Returns when the first audio was sent, or None if none was (interrupted or speech failed)."""
        async with self._speech_lock:
            spoken = f"{lead} {text}".strip()
            if lead and not scripted:
                # Both are synthesised now, so ask for them together: two requests leave a gap between.
                text, lead = spoken, ""
            audio = (
                self._script_audio.stream(text, self._speaker.stream)
                if scripted and self._script_audio
                else self._speaker.stream(text)
            )
            if lead:
                # One reply, so an interruption stops both and the line keeps its prepared audio.
                audio = _chain(self._speaker.stream(lead), audio)
            return await self._stream_reply(spoken if caption else "", audio)

    async def _stream_reply(self, text: str, audio: AsyncIterator[bytes]) -> float | None:
        self._reply_id += 1
        reply_id = self._reply_id
        await self._outbox.event({"type": "reply_start", "reply_id": reply_id, "text": text})
        await self._status("speaking")
        first_sent = None
        sent_bytes = 0
        try:
            async for pcm in audio:
                if reply_id != self._interrupted_reply:
                    if first_sent is None:
                        first_sent = self._clock()
                    sent_bytes += len(pcm)
                    await self._outbox.audio(reply_id, pcm)
        except Exception:
            # The words are already on screen, so a speech failure degrades to reading, not to a dead call.
            log.exception("speech synthesis failed")
        finally:
            await self._outbox.event({"type": "reply_end", "reply_id": reply_id})
        if first_sent is not None and reply_id != self._interrupted_reply:
            seconds = sent_bytes / 2 / getattr(self._speaker, "sample_rate", 24000)
            self._speech_ends_at = max(self._speech_ends_at, first_sent + seconds)
        return first_sent

    async def _status(self, status: str) -> None:
        await self._outbox.event({"type": "status", "status": status})
