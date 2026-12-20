"""Tests for the background QuestionAdapter agent, anti-leak validation, and late-landing safety."""

import asyncio
import json
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import Field

from app.config import settings
from app.interview import analysis, engine
from app.interview.adapter import adapt_questions, validate_adaptation
from app.interview.domain import Action, Progress, Proposal, Question, Script
from app.voice.session import InterviewSession


class FakeAdapterLlm(BaseLlm):
    model: str = "fake-writer"
    payload: dict = Field(default_factory=dict)

    async def generate_content_async(self, llm_request, stream=False) -> AsyncGenerator[LlmResponse, None]:
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=json.dumps(self.payload))])
        )


def _questions() -> tuple[Question, ...]:
    return (
        Question("q1", "After a user logs in, how does your service decide what they can do?", "Checks permission"),
        Question("q2", "How would you design a URL shortener for heavy reads?", "Describes short codes\nExplains caching"),
    )


def test_validate_adaptation_rejects_leaks_and_familiarity_questions():
    q = _questions()[1]
    assert validate_adaptation(q.text, q.expectation, "How would you design an agent session ID lookup for heavy reads?") is None
    assert validate_adaptation(q.text, q.expectation, "How would you use caching for agent session lookups?") is not None
    assert validate_adaptation(q.text, q.expectation, "Have you ever built a lookup service?") is not None
    assert validate_adaptation(q.text, q.expectation, "No question mark here.") is not None
    assert validate_adaptation(q.text, q.expectation, "Aapne kaise design kiya?") is not None


def test_validate_adaptation_matches_word_stems_and_prefixes():
    q = _questions()[1]
    # "cache" leaks "caching" from expectation.
    reason = validate_adaptation(q.text, q.expectation, "How would you cache chat session IDs so reads scale?")
    assert reason is not None
    assert "cache" in reason

    # "short" is already present in original "shortener", so it is not a leak.
    adapted = "Your app gives each chat session a short ID. How would you create those IDs, and keep lookups fast?"
    assert validate_adaptation(q.text, q.expectation, adapted) is None


def test_adapt_questions_uses_valid_entries_and_drops_leaks():
    qs = _questions()[1:]
    fake = FakeAdapterLlm(payload={
        "questions": [
            {"id": "q2", "text": "How would you design compact ID lookups for an agent handling heavy reads?"},
        ]
    })
    adapted = asyncio.run(adapt_questions(qs, "AI student building agentic AI systems", models=[fake]))
    assert adapted == {"q2": "How would you design compact ID lookups for an agent handling heavy reads?"}

    leaky = FakeAdapterLlm(payload={
        "questions": [
            {"id": "q2", "text": "How would you add caching to handle heavy reads?"},
        ]
    })
    assert asyncio.run(adapt_questions(qs, "AI student building agentic AI systems", models=[leaky])) == {}


def test_engine_uses_adapted_text_without_changing_core_question_or_rubric():
    qs = _questions()
    script = Script(role="Backend", duration_seconds=900, warm_up=True, questions=qs)
    adapted_text = "How would you design short ID lookups for an agent handling heavy reads?"
    progress = Progress(question_index=0, last_asked=qs[0].text, asked_as={"q2": adapted_text})
    decision = engine.next_move(script, progress, Proposal(action=Action.NEXT_QUESTION), 60)
    assert adapted_text in decision.say
    assert script.questions[1].text.startswith("How would you design a URL shortener")


def test_analysis_render_includes_asked_as_alongside_original():
    questions = [{"id": "q2", "text": "Original question?", "expectation": "Point one"}]
    turns = [
        {"id": "t1", "question": "q2", "speaker": "interviewer", "text": "Adapted question?", "askedAs": "Adapted question?"},
        {"id": "t2", "question": "q2", "speaker": "candidate", "text": "My answer."},
    ]
    rendered = analysis.render(questions, turns)
    assert "Question q2: Original question?" in rendered
    assert "Asked as: Adapted question?" in rendered


def test_old_checkpoint_without_asked_as_loads_cleanly():
    old = {"question_index": 1, "last_asked": "Original?"}
    loaded = Progress(**old)
    assert loaded.asked_as == {}


def test_session_applies_adaptation_only_to_questions_after_current_index():
    class Outbox:
        async def event(self, payload): ...
        async def audio(self, reply_id, pcm): ...

    class Speaker:
        sample_rate = 24000
        async def stream(self, text):
            yield b"\x00\x00"

    class Proposer:
        async def propose(self, *_args):
            return Proposal(action=Action.NEXT_QUESTION)

    qs = (
        Question("q1", "Q1 original?", "P1"),
        Question("q2", "Q2 original?", "P2"),
        Question("q3", "Q3 original?", "P3"),
    )
    script = Script(role="Backend", duration_seconds=900, warm_up=True, questions=qs)
    saved = []

    async def save(cp):
        saved.append(cp)

    async def fake_adapt(upcoming, background):
        return {"q2": "Q2 adapted for agents?", "q3": "Q3 adapted for agents?"}

    async def run():
        session = InterviewSession(script, Proposer(), Speaker(), Outbox(), save=save, adapt=fake_adapt)
        # Advance to Q2 (index=1) before background adaptation lands.
        session._progress = Progress(question_index=1, last_asked=qs[1].text)
        await session._run_adaptation(list(qs[1:]), "agentic AI")
        assert "q2" not in session._progress.asked_as  # Never overwrite current question!
        assert session._progress.asked_as == {"q3": "Q3 adapted for agents?"}
        await session.close()

    asyncio.run(run())


def test_flag_off_never_starts_adapter(monkeypatch):
    monkeypatch.setattr(settings, "adapt_questions", False)
    called = False

    async def fake_adapt(*_args):
        nonlocal called
        called = True
        return {}

    class Outbox:
        async def event(self, payload): ...
        async def audio(self, reply_id, pcm): ...

    class Speaker:
        sample_rate = 24000
        async def stream(self, text):
            yield b"\x00\x00"

    class Proposer:
        async def propose(self, *_args):
            return Proposal(action=Action.NEXT_QUESTION, strengths=["agentic AI"])

    script = Script(role="Backend", duration_seconds=900, warm_up=True, questions=_questions())

    async def run():
        session = InterviewSession(script, Proposer(), Speaker(), Outbox(), adapt=fake_adapt)
        session._progress = Progress(introducing=True, awaiting_ready=False, last_asked="Intro?")
        await session._decide(asyncio.create_task(session._propose([])))
        await session.close()

    asyncio.run(run())
    assert not called


def test_restart_before_adapter_finishes_asks_original_questions():
    qs = _questions()
    script = Script(role="Backend", duration_seconds=900, warm_up=True, questions=qs)
    checkpoint_progress = Progress(question_index=0, last_asked=qs[0].text)
    decision = engine.next_move(script, checkpoint_progress, Proposal(action=Action.NEXT_QUESTION), 90)
    assert qs[1].text in decision.say
