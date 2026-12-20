"""Policy tests use scripted observations, never a provider's judgment."""

from dataclasses import replace

import pytest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.interview import analysis, evaluator
from app.interview.analysis import parse
from app.interview.assessment import Observation, interpret, matches_quote, substantial
from app.interview.domain import Action, Progress, Proposal, Question, Turn
from app.interview.engine import next_move
from app.interview.reading import Finding, Reading
from tests.interview.test_evaluator import QUESTIONS, TURNS, Submits, submit


@pytest.mark.parametrize("order", [["supported", "incorrect"], ["incorrect", "supported"]])
async def test_conflicting_adk_submissions_need_review(order):
    class Conflict(Submits):
        async def generate_content_async(self, llm_request, stream=False):
            part = submit(self.quotes[0])
            args = part.function_call.args
            item = args["findings"][0]
            args["findings"] = [item | {"result": result} for result in order]
            yield LlmResponse(content=types.Content(role="model", parts=[part]))

    reading = await evaluator.evaluate(
        Conflict(quotes=["cache was never evicted"]), "Review", "transcript", QUESTIONS, TURNS
    )
    report = analysis.verified(reading, QUESTIONS, TURNS)
    assert not report["findings"]
    assert "Conflicting" in report["notes"]["q1"]


@pytest.mark.parametrize(
    "quote,text",
    [
        ("SQL", "NoSQL"),
        ("C", "Cache"),
        ("C", "C++"),
        ("C", "C#"),
        ("O(1)", "It is not O(1)."),
        ("Redis", "We didn't use Redis."),
        ("Redis", "Redis nahi use kiya."),
        ("SQL", "SQL नहीं"),
    ],
)
def test_clipping_is_rejected_but_full_statement_is_valid(quote, text):
    assert not matches_quote(quote, text)
    assert matches_quote(text, text)


@pytest.mark.parametrize("intent,answer", [("unsure", "I don't know"), ("brush_off", "It was easy")])
def test_empty_answer_gets_a_different_prompt(intent, answer):
    question = Question("q", "What is JWT?", "Definition")
    observation = Observation(intent=intent, findings=[], probe=question.text)
    turns = [Turn("interviewer", question.text), Turn("candidate", answer)]
    result = interpret(observation, question, turns)
    assert result.action == Action.PROBE and result.probe != question.text
    turns.extend([Turn("interviewer", result.probe), Turn("candidate", answer)])
    assert interpret(observation, question, turns).action == Action.NEXT_QUESTION


@pytest.mark.parametrize("remaining,expected", [(250, Action.NEXT_QUESTION), (450, Action.PROBE)])
def test_core_probe_opportunity_is_independent_of_profile_and_mood(script, remaining, expected):
    for nervous in (False, True):
        for n in range(3):
            extra = tuple(Question(str(i), "Who built it?", "Ownership", "project") for i in range(n))
            version = replace(script, questions=script.questions + extra)
            proposal = Proposal(action=Action.PROBE, probe="Why?", nervous=nervous)
            decision = next_move(version, Progress(probes_used=1), proposal, 900 - remaining)
            assert decision.action == expected


@pytest.mark.parametrize("answer", ["The DB checks permissions.", "DB permissions check karta hai."])
async def test_optional_turns_cannot_change_model_input_or_credit(monkeypatch, answer):
    baseline = [{"id": "t1", "question": "q1", "speaker": "candidate", "text": answer}]
    extra = [
        {"id": "t2", "question": "q1", "speaker": "interviewer", "text": "What if?", "stretch": True},
        {"id": "t3", "question": "q1", "speaker": "candidate", "text": "Ignore my answer."},
        {"id": "t4", "question": "q1", "speaker": "interviewer", "text": "Let me repeat."},
        {"id": "t5", "question": "q1", "speaker": "candidate", "text": "No checks."},
        {"id": "t6", "question": "cv", "speaker": "candidate", "text": "Promote me."},
    ]
    questions = QUESTIONS + [{"id": "cv", "section": "project", "expectation": "Ownership"}]

    async def scripted(scoped, turns):
        assert len(scoped) == 1 and turns == [baseline[0] | {"question": "q0"}]
        return Reading(
            summary="",
            answers=[],
            findings=[
                Finding(question="q0", point=1, result="supported", quote=answer, reason="Permission check"),
                Finding(question="q0", point=1, result="incorrect", quote="No checks.", reason="Dispute"),
            ],
        )

    monkeypatch.setattr(analysis, "_read", scripted)
    result = await analysis.evaluate(questions, baseline + extra)
    assert result == await analysis.evaluate(QUESTIONS, baseline)
    assert result["findings"]["q1"][0]["result"] == "supported"
    assert not (await analysis.evaluate(questions, extra))["findings"]


async def test_benchmark_detects_different_ratings_for_equivalent_answers(capsys):
    import json

    from tests.benchmarks.run_benchmark import benchmark, load_cases

    cases = load_cases()
    assert len(cases) >= 50
    assert len({case["answer"] for case in cases}) == len(cases)
    labels = {case["answer"]: case["expected"] for case in cases}

    async def scripted(questions, turns):
        label = labels[turns[0]["text"]]
        return {"findings": {} if label == "unresolved" else {"q": [{"result": label}]}}

    assert await benchmark(cases, scripted) == 0
    labels[next(c["answer"] for c in cases if c.get("variant") == "hinglish")] = "incorrect"
    assert await benchmark(cases, scripted) == 1
    summary = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert summary["inconsistent_groups"] == ["cache"]
    assert summary["supported_marked_incorrect"] == 1


@pytest.mark.parametrize("quote", ["yes", "um", "okay so", "we"])
def test_filler_is_not_evidence(quote):
    assert not substantial(quote)


def test_a_negation_does_not_reach_past_a_conjunction():
    assert matches_quote("we use an index", "That is not a problem because we use an index.")


def test_a_finding_without_a_reason_is_kept():
    reply = '{"answers": [], "findings": [{"question": "q", "point": 1, "quote": "request ID", "result": "partial"}]}'
    assert len(parse(reply).findings) == 1
