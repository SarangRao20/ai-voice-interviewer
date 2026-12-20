import asyncio
from collections.abc import AsyncIterator

import pytest

from app.interview.domain import Action, Proposal
from app.voice.session import InterviewSession

MERGE = 0.02
NEXT = Proposal(action=Action.NEXT_QUESTION)
PROBE = Proposal(action=Action.PROBE, probe="What happens after the role is revoked?")


class Outbox:
    def __init__(self):
        self.events: list[dict] = []
        self.audio_chunks: list[tuple[int, bytes]] = []

    async def event(self, payload: dict) -> None:
        self.events.append(payload)

    async def audio(self, reply_id: int, pcm: bytes) -> None:
        self.audio_chunks.append((reply_id, pcm))

    def types(self) -> list[str]:
        return [event["type"] for event in self.events]

    async def wait_for(self, kind: str, count: int = 1) -> None:
        async with asyncio.timeout(2):
            while self.types().count(kind) < count:
                await asyncio.sleep(0.005)


class Speaker:
    def __init__(self, fail: bool = False):
        self.spoken: list[str] = []
        self.fail = fail

    async def stream(self, text: str) -> AsyncIterator[bytes]:
        self.spoken.append(text)
        if self.fail:
            raise ConnectionError("tts down")
        yield b"\x01\x00" * 4
        yield b"\x02\x00" * 4


class Proposer:
    """Returns the queued proposals in order and records what it was asked."""

    def __init__(self, *proposals: Proposal):
        self.queue = list(proposals)
        self.calls: list[list] = []

    async def propose(self, script, progress, transcript, remaining_seconds):
        self.calls.append(list(transcript))
        return self.queue.pop(0)


@pytest.fixture
def outbox():
    return Outbox()


def make(script, outbox, *proposals, speaker=None, **options):
    proposer = Proposer(*proposals)
    speaker = speaker or Speaker()
    return InterviewSession(script, proposer, speaker, outbox, turn_wait=lambda _: MERGE, **options), proposer, speaker


async def test_start_asks_the_first_question_aloud(script, outbox):
    session, _, speaker = make(script, outbox)
    await session.start()
    assert speaker.spoken[0].endswith(script.questions[0].text)
    assert outbox.types() == ["question", "reply_start", "status", "reply_end", "status"]
    assert outbox.events[0] == {"type": "question", "index": 0, "total": 2, "text": script.questions[0].text}
    assert [reply_id for reply_id, _ in outbox.audio_chunks] == [1, 1]
    assert outbox.events[-1] == {"type": "status", "status": "listening"}


async def test_segments_close_together_become_one_answer(script, outbox):
    session, proposer, _ = make(script, outbox, NEXT)
    await session.start()
    session.on_transcript("The role was in the JWT.")
    session.on_transcript("Actually no, only the user ID.")
    await outbox.wait_for("caption")
    assert outbox.events[outbox.types().index("caption")]["text"] == (
        "The role was in the JWT. Actually no, only the user ID."
    )
    assert len(proposer.calls) == 1


async def test_speech_start_holds_the_answer_open(script, outbox):
    session, proposer, _ = make(script, outbox, NEXT)
    await session.start()
    session.on_transcript("The role was in the JWT.")
    await session.on_speech_start()
    await asyncio.sleep(MERGE * 3)
    assert proposer.calls == []
    session.on_transcript("Actually no, only the user ID.")
    await outbox.wait_for("caption")
    assert len(proposer.calls) == 1


async def test_blank_transcripts_are_ignored(script, outbox):
    session, proposer, _ = make(script, outbox)
    await session.start()
    session.on_transcript("   ")
    await asyncio.sleep(MERGE * 3)
    assert proposer.calls == []


async def test_follow_ups_stop_once_answers_add_nothing(script, outbox):
    empty = PROBE.model_copy(update={"assessed": True, "gained": False})
    session, proposer, speaker = make(script, outbox, PROBE, empty, empty)
    await session.start()

    session.on_transcript("The role was in the JWT.")
    await outbox.wait_for("caption", 1)
    await outbox.wait_for("reply_end", 2)
    assert speaker.spoken[-1] == PROBE.probe

    session.on_transcript("The server checks the database.")
    await outbox.wait_for("reply_end", 3)
    assert speaker.spoken[-1] == PROBE.probe
    session.on_transcript("It caches it for a minute.")
    await outbox.wait_for("reply_end", 4)
    assert speaker.spoken[-1].endswith(script.questions[1].text)
    assert {"type": "question", "index": 1, "total": 2, "text": script.questions[1].text} in outbox.events
    # The agent sees only this question's conversation, not earlier ones.
    assert [turn.speaker for turn in proposer.calls[0]] == ["interviewer", "candidate"]
    assert [turn.speaker for turn in proposer.calls[1]] == [
        "interviewer",
        "candidate",
        "interviewer",
        "candidate",
    ]


async def test_new_question_resets_what_the_agent_sees(script, outbox):
    session, proposer, _ = make(script, outbox, NEXT, PROBE)
    await session.start()
    session.on_transcript("Identity is the token, permission is the database.")
    await outbox.wait_for("reply_end", 2)
    session.on_transcript("I would cache it.")
    await outbox.wait_for("caption", 2)
    assert [turn.speaker for turn in proposer.calls[1]] == ["interviewer", "candidate"]


async def test_last_answer_ends_the_interview(script, outbox):
    session, _, _ = make(script, outbox, NEXT, NEXT)
    await session.start()
    session.on_transcript("First answer.")
    await outbox.wait_for("reply_end", 2)
    session.on_transcript("Second answer.")
    await outbox.wait_for("ended")
    assert outbox.types().index("ended") > len(outbox.types()) - 3
    session.on_transcript("Anything else?")
    await asyncio.sleep(MERGE * 3)
    assert outbox.types().count("caption") == 2


async def test_speech_failure_still_closes_the_reply(script, outbox):
    session, _, _ = make(script, outbox, speaker=Speaker(fail=True))
    await session.start()
    assert outbox.types().count("reply_start") == outbox.types().count("reply_end") == 1
    assert outbox.events[-1] == {"type": "status", "status": "listening"}


async def test_agent_failure_keeps_the_call_alive(script, outbox):
    class Broken:
        async def propose(self, *_):
            raise RuntimeError("boom")

    session = InterviewSession(script, Broken(), Speaker(), outbox, turn_wait=lambda _: MERGE)
    await session.start()
    session.on_transcript("An answer.")
    await outbox.wait_for("caption")
    await asyncio.sleep(MERGE)
    assert outbox.events[-1] == {"type": "status", "status": "listening"}
    await session.close()


async def test_speech_during_processing_is_answered_afterwards(script, outbox):
    gate = asyncio.Event()

    class Slow(Proposer):
        async def propose(self, *args):
            await gate.wait()
            return await super().propose(*args)

    proposer = Slow(NEXT, PROBE)
    session = InterviewSession(script, proposer, Speaker(), outbox, turn_wait=lambda _: MERGE)
    await session.start()
    session.on_transcript("First part.")
    await outbox.wait_for("caption")
    session.on_transcript("Second part.")
    await asyncio.sleep(MERGE * 3)
    gate.set()
    await outbox.wait_for("caption", 2)
    assert [turn.text for turn in session.turns if turn.speaker == "candidate"] == [
        "First part.",
        "Second part.",
    ]
    await session.close()


async def test_interruption_discards_the_rest_of_the_spoken_reply(script, outbox):
    resume = asyncio.Event()

    class PausedSpeaker:
        async def stream(self, text: str):
            yield b"first"
            await resume.wait()
            yield b"remaining"

    session, _, _ = make(script, outbox, speaker=PausedSpeaker(), barge_in_after=MERGE)
    opening = asyncio.create_task(session.start())
    await outbox.wait_for("reply_start")
    await session.on_speech_start()
    await asyncio.sleep(MERGE * 3)  # still talking
    resume.set()
    await opening
    assert {"type": "interrupt", "reply_id": 1} in outbox.events
    assert outbox.audio_chunks == [(1, b"first")]


@pytest.mark.parametrize(("heard", "stops"), [("", False), ("Hmm.", False), ("Sorry, can I stop you?", True)])
async def test_only_words_stop_the_interviewer_mid_sentence(script, outbox, heard, stops):
    resume = asyncio.Event()

    class PausedSpeaker:
        async def stream(self, text: str):
            yield b"first"
            await resume.wait()
            yield b"remaining"

    session, _, _ = make(script, outbox, NEXT, speaker=PausedSpeaker(), barge_in_after=10)
    opening = asyncio.create_task(session.start())
    await outbox.wait_for("reply_start")
    await session.on_speech_start()
    session.on_transcript(heard)
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    resume.set()
    await opening
    assert ("interrupt" in outbox.types()) is stops
    assert ((1, b"remaining") in outbox.audio_chunks) is not stops
    await session.close()


async def test_resume_after_candidate_commit_during_agent_request(script, outbox):
    import copy

    checkpoint = {}

    async def save(state):
        checkpoint.update(copy.deepcopy(state))

    class Blocked(Proposer):
        async def propose(self, *args):
            await asyncio.Event().wait()

    first = InterviewSession(script, Blocked(), Speaker(), outbox, turn_wait=lambda _: MERGE, save=save)
    await first.start()
    first.on_transcript("A finished answer.")
    await outbox.wait_for("caption")
    await first.close()
    second = InterviewSession(script, Proposer(NEXT), Speaker(), outbox, checkpoint=checkpoint, save=save)
    await second.start()
    assert checkpoint["progress"]["question_index"] == 1
    assert [t.text for t in second.turns if t.speaker == "candidate"] == ["A finished answer."]
    assert [t["id"] for t in checkpoint["turns"]] == ["t1", "t2", "t3"]


async def test_manual_end_saves_final_transcript_in_merge_window(script, outbox):
    session, _, _ = make(script, outbox)
    await session.start()
    session.on_transcript("My latest answer.")
    await session.end()
    assert session.turns[-1].text == "My latest answer."
    await session.end()
    assert outbox.types().count("ended") == 1


async def test_correction_discards_early_model_result_before_it_can_be_committed(script, outbox):
    asked = asyncio.Event()

    class EarlyProposal(Proposer):
        async def propose(self, *args):
            result = await super().propose(*args)
            asked.set()
            return result

    agent = EarlyProposal(PROBE, NEXT)
    session = InterviewSession(script, agent, Speaker(), outbox, turn_wait=lambda _: 0.1)
    await session.start()
    session.on_transcript("In the token.")
    await asyncio.wait_for(asked.wait(), timeout=1)
    assert "caption" not in outbox.types()
    await session.on_speech_start()
    session.on_transcript("Actually, in the database.")
    await outbox.wait_for("reply_end", 2)
    assert agent.calls[-1][-1].text == "In the token. Actually, in the database."
    assert [turn.text for turn in session.turns if turn.speaker == "candidate"] == [agent.calls[-1][-1].text]
    assert PROBE.probe not in [turn.text for turn in session.turns]
    await session.close()


async def test_unfinished_segment_waits_for_the_rest_of_the_answer(script, outbox):
    waits = {"long": 0.3, "short": MERGE}
    proposer = Proposer(NEXT)
    session = InterviewSession(
        script,
        proposer,
        Speaker(),
        outbox,
        turn_wait=lambda text: waits["long" if text.endswith("then") else "short"],
    )
    await session.start()
    session.on_transcript("I checked the logs and then")
    await asyncio.sleep(MERGE * 5)
    assert "caption" not in outbox.types()  # a fixed short wait would have answered already
    session.on_transcript("restarted the service.")
    await outbox.wait_for("caption")
    assert outbox.events[outbox.types().index("caption")]["text"] == (
        "I checked the logs and then restarted the service."
    )


async def test_each_reply_records_where_its_latency_went(script, outbox):
    import copy

    checkpoint = {}

    async def save(state):
        checkpoint.update(copy.deepcopy(state))

    session = InterviewSession(
        script, Proposer(NEXT), Speaker(), outbox, turn_wait=lambda _: MERGE, silence_ms=250, save=save
    )
    await session.start()
    session.on_transcript("An answer.", stt_ms=355)
    await outbox.wait_for("reply_end", 2)
    await outbox.wait_for("status", 5)
    await session.end()  # latency is saved with the next write, here the end of the interview
    reply = checkpoint["turns"][2]
    latency = reply["latency"]
    assert reply["speaker"] == "interviewer"
    assert (latency["silenceMs"], latency["sttMs"]) == (250, 355)
    assert latency["waitMs"] >= MERGE * 1000 * 0.8
    stages = ("silenceMs", "sttMs", "waitMs", "thinkMs", "speakMs")
    assert latency["totalMs"] == sum(latency[key] for key in stages)
    assert "latency" not in checkpoint["turns"][0]  # the opening answers no one


async def test_turn_stays_open_while_newer_speech_awaits_its_transcript(script, outbox):
    """The recogniser often reports a segment's text after the candidate has started speaking again."""
    session, _, _ = make(script, outbox, NEXT)
    await session.start()
    await session.on_speech_start()
    await session.on_speech_start()  # the candidate resumed before the first segment was transcribed
    session.on_transcript("The server read the role from the database.")
    await asyncio.sleep(MERGE * 10)
    assert "caption" not in outbox.types()
    session.on_transcript("So a revoked role stopped working.")
    await outbox.wait_for("caption")
    assert outbox.events[outbox.types().index("caption")]["text"] == (
        "The server read the role from the database. So a revoked role stopped working."
    )


class Slow(Proposer):
    async def propose(self, *args):
        await asyncio.sleep(0.1)
        return await super().propose(*args)


async def test_slow_decision_is_filled_with_a_neutral_acknowledgement(script, outbox):
    speaker = Speaker()
    session = InterviewSession(
        script, Slow(NEXT), speaker, outbox, turn_wait=lambda _: MERGE, filler_after=0.02
    )
    await session.start()
    session.on_transcript("An answer.")
    await outbox.wait_for("reply_end", 3)
    assert speaker.spoken[1] == "Okay."
    assert speaker.spoken[2].endswith(script.questions[1].text)
    # The acknowledgement is heard but not captioned, and is not part of the transcript.
    starts = [event for event in outbox.events if event["type"] == "reply_start"]
    assert starts[1]["text"] == ""
    assert "Okay." not in [turn.text for turn in session.turns]


async def test_fast_decision_needs_no_filler(script, outbox):
    speaker = Speaker()
    session = InterviewSession(
        script, Proposer(NEXT), speaker, outbox, turn_wait=lambda _: MERGE, filler_after=0.5
    )
    await session.start()
    session.on_transcript("An answer.")
    await outbox.wait_for("reply_end", 2)
    assert len(speaker.spoken) == 2


async def test_silence_brings_a_nudge_then_one_more_then_none(script, outbox):
    nudges = ((0.03, "Take your time."), (0.03, "Whenever you're ready."))
    speaker = Speaker()
    session = InterviewSession(script, Proposer(), speaker, outbox, turn_wait=lambda _: MERGE, nudges=nudges)
    await session.start()
    await outbox.wait_for("reply_end", 3)
    await asyncio.sleep(0.15)
    assert speaker.spoken[1:] == ["Take your time.", "Whenever you're ready."]
    assert [turn.text for turn in session.turns][-2:] == ["Take your time.", "Whenever you're ready."]
    await session.close()


async def test_speaking_cancels_the_nudge(script, outbox):
    nudges = ((0.05, "Take your time."),)
    speaker = Speaker()
    session = InterviewSession(script, Proposer(), speaker, outbox, turn_wait=lambda _: 10, nudges=nudges)
    await session.start()
    await session.on_speech_start()
    await asyncio.sleep(0.12)
    assert "Take your time." not in speaker.spoken
    await session.close()


async def test_empty_recognition_after_a_pause_keeps_the_previous_answer(script, outbox):
    session, _, _ = make(script, outbox, NEXT)
    await session.start()
    session.on_transcript("I checked the database.")
    await session.on_speech_start()
    session.on_transcript(" ")
    await outbox.wait_for("reply_end", 2)
    assert [t.text for t in session.turns if t.speaker == "candidate"] == ["I checked the database."]
    await session.close()


async def test_what_is_said_in_the_introduction_is_kept_apart_from_the_first_question(script, outbox):
    from dataclasses import replace

    saved = []

    async def save(state):
        saved.append(state)

    session, proposer, speaker = make(replace(script, warm_up=True), outbox, NEXT, NEXT, NEXT, save=save)
    await session.start()
    assert outbox.events[0]["intro"] is True
    session.on_transcript("Yes, I am ready.")
    await outbox.wait_for("reply_end", 2)
    assert speaker.spoken[-1].endswith("tell me a little about yourself?")
    session.on_transcript("I am Asha and I build APIs.")
    await outbox.wait_for("reply_end", 3)
    assert speaker.spoken[-1].endswith(script.questions[0].text)
    session.on_transcript("We check the database.")
    await outbox.wait_for("reply_end", 4)
    assert [turn.text for turn in proposer.calls[-1]][-1] == "We check the database."
    assert all("Asha" not in turn.text for turn in proposer.calls[-1])
    assert saved[-1]["turns"][1]["question"] == "intro"
    await session.close()


async def test_lost_first_transcript_recovers_silence_prompt(script, outbox, monkeypatch):
    monkeypatch.setattr("app.voice.session.UNTRANSCRIBED_SPEECH_LIMIT_SECONDS", 0.03)
    speaker = Speaker()
    session = InterviewSession(script, Proposer(), speaker, outbox, nudges=((1, "Need a repeat?"),))
    await session.start()
    await session.on_speech_start()
    await outbox.wait_for("reply_end", 2)
    assert speaker.spoken[-1] == "Need a repeat?"
    assert all(turn.speaker != "candidate" for turn in session.turns)
    await session.close()


async def test_let_me_finish_waits_for_done_however_long_they_pause(script, outbox, monkeypatch):
    monkeypatch.setattr("app.voice.session.DONE_SECONDS", MERGE)
    session, _, _ = make(script, outbox, NEXT)
    await session.start()
    session.set_hold(True)
    session.finish_answer()  # Pressing Done during silence must not finish the next answer.
    session.on_transcript("First I checked the logs.")
    await asyncio.sleep(MERGE * 5)
    assert all(turn.speaker != "candidate" for turn in session.turns)
    session.finish_answer()
    await outbox.wait_for("caption")
    assert [t.text for t in session.turns if t.speaker == "candidate"] == ["First I checked the logs."]
    await session.close()


async def test_reconnect_reconstructs_pace_from_first_answers(script, outbox):
    checkpoint = {"turns": [
        {"question": "intro", "speaker": "interviewer", "at": 0},
        {"question": "intro", "speaker": "candidate", "at": 10},
        {"question": "authz", "speaker": "interviewer", "at": 15},
        {"question": "authz", "speaker": "candidate", "at": 105},
        {"question": "authz", "speaker": "interviewer", "at": 110},
        {"question": "authz", "speaker": "candidate", "at": 130},
    ]}
    session, _, _ = make(script, outbox, checkpoint=checkpoint, elapsed=140)
    assert session._paced_script().answer_seconds == 90


async def test_reconnect_at_closing_retains_correction_separately(script, outbox):
    import copy
    from dataclasses import replace

    checkpoint = {}

    async def save(state):
        checkpoint.update(copy.deepcopy(state))

    warm = replace(script, warm_up=True, resume_topic="Campus Connect", questions=script.questions[:1])
    first, _, _ = make(
        warm, outbox, NEXT, NEXT, NEXT.model_copy(update={"assessed": True}), NEXT, NEXT, NEXT, save=save
    )
    await first.start()
    await asyncio.sleep(MERGE)  # Let the fake greeting finish playing before the short reply.
    for count, answer in enumerate(["Yes.", "I built the API.", "The token contains a role."], 2):
        first.on_transcript(answer)
        await outbox.wait_for("reply_end", count)
    assert checkpoint["progress"]["exploring"]
    for count, answer in enumerate(["I built routing.", "No more topics."], 5):
        first.on_transcript(answer)
        await outbox.wait_for("reply_end", count)
    assert checkpoint["progress"]["wrapping_up"]
    await first.close()

    resumed, _, speaker = make(warm, outbox, NEXT, save=save, checkpoint=checkpoint, elapsed=90)
    await resumed.start()
    assert "add or correct" in speaker.spoken[0]
    assert any("I built the API." in detail for detail in resumed._earlier())
    resumed.on_transcript("Actually, only the user ID is in the token.")
    await outbox.wait_for("ended")
    assert checkpoint["turns"][-2]["question"] == "wrap_up"
    assert checkpoint["closing"]
    await resumed.close()
