"""End-to-end replay tests covering both real candidate transcripts, single-call latency,
timeout safety, fairness invariants, restart clock safety, and old checkpoint loading.
"""

import asyncio
import json
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import Field

from app.interview import analysis, engine
from app.interview.agent import InterviewAgent
from app.interview.domain import Action, Progress, Question, Script, Turn
from app.interview.reading import Reading


class CountingScriptedLlm(BaseLlm):
    """Fake model that returns queued JSON replies and counts every live invocation."""

    model: str = "counting-fake"
    replies: list[str] = Field(default_factory=list)
    fail: bool = False
    calls: int = 0
    seen_nodes: list[str] = Field(default_factory=list)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self.calls += 1
        self.seen_nodes.append(str(llm_request.config.system_instruction).splitlines()[0])
        if self.fail:
            raise TimeoutError("simulated provider timeout")
        payload = self.replies.pop(0) if self.replies else '{"intent":"answer","findings":[]}'
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=payload)]))


def backend_script() -> Script:
    return Script(
        role="Backend Engineer",
        candidate="Jainam Dhiraaj Dudhediya",
        duration_seconds=20 * 60,
        warm_up=True,
        questions=(
            Question(
                "authz",
                "After a user logs in, how does your service decide what they are allowed to do?",
                "Separates proving identity from checking current permission\nSays what happens to a valid token after the role is revoked",
            ),
            Question(
                "sql",
                "A query that used to be fast has become slow. How would you find out why?",
                "Reads the query plan or measures where the time goes\nConfirms the fix with a before and after measurement",
            ),
            Question(
                "design",
                "How would you design a URL shortener that has to handle a lot of reads?",
                "Describes how short codes are generated and stored\nExplains how reads are scaled, such as caching",
            ),
        ),
    )


def _reply(**kwargs) -> str:
    return json.dumps(kwargs)


def test_transcript_1_replay_fixes_every_failure_with_single_call_per_turn():
    script = backend_script()
    fake = CountingScriptedLlm(
        replies=[
            # "Hello." in mic check -> ready
            _reply(intent="answer", ack="Great, I can hear you."),
            # Intro response (late hearing handled deterministically with 0 LLM calls before this)
            _reply(
                intent="answer",
                ack="Nice to meet you, Jainam.",
                bridge="I'd love to hear more about your agentic AI work after the core questions.",
                strengths=["agentic AI"],
                candidate_summary="AI and Data Science student building agentic AI systems.",
            ),
            # Q1 help request -> EXPLAIN (never skipped)
            _reply(
                intent="help",
                say="Imagine a user's admin access is removed right after they logged in. What should happen on their very next request?",
            ),
            # Q1 skip/move on -> Q2
            _reply(intent="skip", bridge="No worries, let's try a database question."),
            # Q2 "अगला। Can you repeat this question? I actually didn't get..." -> clarify wins over अगला
            _reply(
                intent="clarify",
                rephrase="If an API query suddenly gets much slower, how would you start finding the bottleneck?",
            ),
            # Q2 move on -> Q3
            _reply(intent="skip", bridge="Fair enough, let's move on."),
            # Q3 domain mismatch -> REFRAME (same concept, relatable analogy; core question text untouched!)
            _reply(
                intent="help",
                reframed=True,
                say="No worries if you haven't built a URL shortener. Think of mapping short session IDs to stored agent data read constantly—how would you keep lookups fast?",
            ),
            # Q3 still unfamiliar, mentions agentic AI -> enters explore phase instead of ending at 3:38!
            _reply(
                intent="skip",
                strengths=["agentic AI"],
                bridge="That's totally fair, let's switch to what you know best.",
                topic="You mentioned agentic AI. What's an agent workflow you built, and what was your part in it?",
            ),
        ]
    )
    agent = InterviewAgent(fake, timeout_seconds=2.0)

    def step(progress: Progress, text: str, elapsed: float):
        before = fake.calls
        proposal = asyncio.run(agent.propose(script, progress, [Turn("candidate", text)], script.duration_seconds - elapsed))
        assert fake.calls - before <= 1, "live turn must never make more than 1 LLM call"
        decision = engine.next_move(script, progress, proposal, elapsed)
        return decision, fake.calls - before

    start = engine.opening(script)
    p = start.progress

    # 1. "Hello." -> moves cleanly to intro (NOT "take your time")
    d, calls = step(p, "Hello.", 8)
    assert calls == 1
    assert "take your time" not in d.say.casefold()
    assert d.progress.introducing and not d.progress.awaiting_ready
    p = d.progress

    # 2. "Can you just start with the interview again?" -> RESTART (0 LLM calls, clock stays at 15s!)
    d, calls = step(p, "Can you just start with the interview again?", 15)
    assert calls == 0
    assert d.action is Action.RESTART and d.progress.restarts_used == 1
    assert d.progress.awaiting_ready and "start fresh" in d.say.casefold()
    p = d.progress

    # Confirm ready again -> back to intro
    fake.replies.insert(0, _reply(intent="answer", ack="Great, let's continue."))
    d, _ = step(p, "Yes, I can hear you.", 22)
    assert d.progress.introducing and not d.progress.awaiting_ready
    p = d.progress

    # 3. Late "Yes, I can hear you clearly." -> repeats intro instead of skipping straight to Q1
    d, calls = step(p, "Yes, I can hear you clearly.", 28)
    assert calls == 0
    assert d.action is Action.REPEAT and d.progress.introducing
    p = d.progress

    # 4. Real intro naming agentic AI -> moves to Q1 verbatim
    d, _ = step(p, "I'm Jainam studying AI and Data Science and building agentic AI projects.", 50)
    assert not d.progress.introducing
    assert d.say == script.questions[0].text
    assert "agentic AI" in d.progress.strengths
    p = d.progress

    # 5. "Can you just explain it slightly?" -> EXPLAIN (NOT skipped!)
    d, _ = step(p, "Ah. I think I don't know answer about this. Can we move on? Can you just explain it slightly?", 120)
    assert d.action is Action.EXPLAIN and d.progress.question_index == 0
    assert d.progress.hints_used == 1
    p = d.progress

    # Move to Q2
    d, _ = step(p, "Okay, let's skip this one.", 135)
    assert d.progress.question_index == 1
    p = d.progress

    # 6. "अगला। Can you repeat this question?..." -> clarifies, does NOT jump to Q3
    d, _ = step(p, "अगला। Can you repeat this question? I actually didn't get what exactly are you asking for.", 165)
    assert d.action is Action.REPEAT and d.progress.question_index == 1
    assert "bottleneck" in d.say
    p = d.progress

    # Move to Q3 (core question text unchanged)
    d, _ = step(p, "Skip please.", 180)
    assert d.progress.question_index == 2
    assert d.say == script.questions[2].text
    p = d.progress

    # 7. Domain mismatch -> REFRAME, core Script question remains untouched
    d, _ = step(p, "Actually, I have no idea about this URL shortener thing.", 195)
    assert d.action is Action.REFRAME and d.progress.reframes_used == 1
    assert script.questions[2].text.startswith("How would you design a URL shortener")
    assert d.progress.question_outcomes["design"] == "reframed"
    p = d.progress

    # 8. Move past Q3 with ~16 min left -> enters explore phase on agentic AI (NOT ending at 3:38!)
    d, _ = step(p, "I still don't know, I mostly work on agentic AI.", 218)
    assert d.action is Action.NEXT_QUESTION
    assert d.progress.exploring and d.progress.explored == 1
    assert "agentic AI" in d.say


def test_wait_line_never_repeats_twice_in_a_row():
    script = backend_script()
    p = Progress(question_index=0, last_asked=script.questions[0].text)
    wait = engine.next_move(script, p, engine.Proposal(action=Action.WAIT, intent="thinking"), 60)
    wait2 = engine.next_move(script, wait.progress, engine.Proposal(action=Action.WAIT, intent="thinking"), 70)
    assert wait.say != wait2.say


def test_bare_role_assigned_ack_is_stripped():
    script = backend_script()
    p = Progress(question_index=0, last_asked=script.questions[0].text)
    decision = engine.next_move(
        script,
        p,
        engine.Proposal(
            action=Action.PROBE,
            ack="role assigned",
            probe="If a user's role is revoked after they have a valid token, how does your service handle that token?",
        ),
        80,
    )
    assert "role assigned" not in f"{decision.lead} {decision.say}".casefold()
    assert decision.say.startswith("If a user's role is revoked")


def test_model_timeout_on_help_or_repeat_never_skips_question():
    script = backend_script()
    dead = CountingScriptedLlm(fail=True)
    agent = InterviewAgent(dead, timeout_seconds=1.0)
    p = Progress(question_index=0, last_asked=script.questions[0].text)

    help_p = asyncio.run(agent.propose(script, p, [Turn("candidate", "Can you just explain it slightly?")], 600))
    assert help_p.action is Action.REPEAT and help_p.rephrase == script.questions[0].text
    assert help_p.evaluation_pending

    repeat_p = asyncio.run(
        agent.propose(script, p, [Turn("candidate", "अगला। Can you repeat this question?")], 600)
    )
    assert repeat_p.action is Action.REPEAT


def test_call_still_explores_past_four_minutes_even_when_no_strengths_recorded():
    script = backend_script()
    last = Progress(question_index=len(script.questions) - 1, last_asked=script.questions[-1].text)
    decision = engine.next_move(
        script,
        last,
        engine.Proposal(action=Action.NEXT_QUESTION, assessed=True, gained=False),
        elapsed_seconds=220,
    )
    assert decision.action is Action.NEXT_QUESTION
    assert decision.progress.exploring and decision.progress.explored == 1
    assert "project you're proud of" in decision.say


def test_explore_never_repeats_fallback_topic_and_moves_to_wrap_up():
    script = backend_script()
    progress = Progress(question_index=len(script.questions) - 1, last_asked=script.questions[-1].text)
    seen = []
    empty = engine.Proposal(action=Action.NEXT_QUESTION, assessed=True, gained=False, topic="")
    for elapsed in (220, 260, 300):
        decision = engine.next_move(script, progress, empty, elapsed_seconds=elapsed)
        if decision.progress.wrapping_up:
            break
        seen.append(decision.say)
        progress = decision.progress
    assert len(seen) == 2
    assert len(set(seen)) == 2
    assert seen[0].startswith("Tell me about a project you're proud of.")
    assert seen[1] == "Is there another project or skill you'd like to tell me about?"
    assert decision.progress.wrapping_up


def test_last_role_question_transition_does_not_claim_interview_is_ending():
    script = backend_script()
    progress = Progress(question_index=1, last_asked=script.questions[1].text)
    decision = engine.next_move(script, progress, engine.Proposal(action=Action.NEXT_QUESTION), elapsed_seconds=120)
    assert decision.say.startswith("Last one from the role list.")
    assert "Alright, last one." not in decision.say


def test_old_checkpoint_loads_cleanly_into_expanded_progress():
    old_checkpoint = {
        "question_index": 1,
        "probes_used": 1,
        "repeats_used": 0,
        "last_asked": "A query became slow.",
        "introducing": False,
        "wrapping_up": False,
        "awaiting_ready": False,
        "dry_answers": 0,
        "stretched": False,
        "shown": {"1": "partial"},
    }
    loaded = Progress(**old_checkpoint)
    assert loaded.question_index == 1
    assert loaded.hints_used == 0
    assert loaded.reframes_used == 0
    assert loaded.exploring is False
    assert loaded.strengths == []


def test_fairness_explore_excluded_and_hint_attributed_in_report():
    questions = [
        {"id": "q1", "criterion": "Auth", "text": "How do you authorize?", "expectation": "Checks role"},
        {"id": "r1", "section": "project", "criterion": "Resume: Agent", "text": "Tell me about your agent.", "expectation": "Ownership"},
    ]
    turns = [
        {"id": "t1", "question": "q1", "speaker": "interviewer", "text": "How do you authorize?"},
        {"id": "t2", "question": "q1", "speaker": "interviewer", "text": "Imagine a revoked admin.", "hint": True},
        {"id": "t3", "question": "q1", "speaker": "candidate", "text": "We check the current role in Postgres on every request."},
        {"id": "t4", "question": "x1", "speaker": "candidate", "text": "I built an agentic AI orchestrator with tool retries."},
        {"id": "t5", "question": "r1", "speaker": "candidate", "text": "I owned the routing layer."},
    ]
    common, baseline = analysis.common_evidence(questions, turns)
    assert [q["id"] for q in common] == ["q1"]
    assert all(t["question"] not in ("x1", "r1") for t in baseline)

    reading = Reading(
        model="fake-eval",
        summary="Checked live role permission after a hint.",
        answers=[{"turn": "t3", "intent": "explained role lookup"}],
        findings=[
            {
                "question": "q1",
                "point": 1,
                "quote": "We check the current role in Postgres on every request",
                "result": "supported",
                "reason": "Describes checking current permission.",
            }
        ],
    )
    report = analysis.verified(reading, questions, turns)
    assert "after hint" in report["findings"]["q1"][0]["reason"].casefold()
    assert "r1" not in report["findings"]

    async def fake_read(*_args):
        return reading

    original_read = analysis._read
    analysis._read = fake_read
    try:
        full_report = asyncio.run(analysis.evaluate(questions, turns))
    finally:
        analysis._read = original_read
    assert full_report["summary"] == "Checked live role permission after a hint."
