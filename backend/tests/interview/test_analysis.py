from app.interview.analysis import parse, verified
from app.interview.reading import Answer, Finding, Reading, rejection
from app.voice.keyterms import keyterms

QUESTIONS = [{"id": "q1", "expectation": "Cause.\nFix."}]
TURNS = [
    {"id": "t1", "speaker": "interviewer", "question": "q1", "text": "What broke?"},
    {"id": "t2", "speaker": "candidate", "question": "q1", "text": "A cache was never evicted."},
]


def finding(point, quote, question="q1"):
    return Finding(question=question, point=point, quote=quote, result="supported", reason="Said so.")


def test_only_what_the_candidate_said_survives():
    reading = Reading(
        summary="Found  the cause.",
        answers=[Answer(turn="t2", intent="Explains the cause"), Answer(turn="t1", intent="No")],
        findings=[
            finding(1, "cache was never evicted"),
            finding(2, "we added a limit"),
            finding(2, "What broke?"),
            finding(2, "cache was never evicted"),
            finding(3, "never evicted."),
            finding(1, "A cache was", question="q9"),
        ],
    )
    result = verified(reading, QUESTIONS, TURNS)
    assert "summary" not in result
    assert result["intents"] == {"t2": "Explains the cause"}
    assert [(f["point"], f["turnId"]) for f in result["findings"]["q1"]] == [(1, "t2")]


def test_the_recogniser_listens_for_this_interviews_names(script):
    from dataclasses import replace

    terms = keyterms(replace(script, profile="Built billing on FastAPI and ClickHouse."))
    assert terms[:2] == ["FastAPI", "ClickHouse"] and "cache" in terms


def test_the_recogniser_listens_for_the_candidates_name(script):
    from dataclasses import replace

    assert keyterms(replace(script, candidate="Sarang Rao"))[:2] == ["Sarang", "Rao"]


def test_one_malformed_entry_does_not_lose_the_analysis():
    reading = parse('{"summary":"Fine.","answers":[{"turn":"t2"}],"findings":[{"question":"q1","point":1}]}')
    assert (reading.summary, reading.answers, reading.findings) == ("Fine.", [], [])


def test_something_said_under_another_question_still_counts():
    questions = [*QUESTIONS, {"id": "q2", "expectation": "Eviction."}]
    reading = Reading(summary="", answers=[], findings=[finding(1, "cache was never evicted", question="q2")])
    assert [f["turnId"] for f in verified(reading, questions, TURNS)["findings"]["q2"]] == ["t2"]


def test_a_rejected_rating_says_why():
    assert rejection(finding(1, "we added a limit"), QUESTIONS, TURNS).startswith("the quote is not")
    assert rejection(finding(1, "cache was never evicted"), QUESTIONS, TURNS) is None


async def test_final_clarification_can_supply_evidence_and_disagreements_are_flagged(monkeypatch):
    from app.interview import analysis

    questions = [QUESTIONS[0] | {"text": "What broke?"}]
    turns = [*TURNS, {"id": "t3", "speaker": "candidate", "question": "wrap_up", "text": "We added a limit."}]

    async def read(scoped, transcript):
        assert "We added a limit." in analysis.render(scoped, transcript)
        return Reading(summary="", answers=[], findings=[finding(2, "We added a limit.", "q0")])

    monkeypatch.setattr(analysis, "_read", read)
    report = await analysis.evaluate(questions, turns)
    live = {"point": 1, "turnId": "t2", "result": "partial", "quote": "cache was never evicted"}
    analysis.flag_disagreements(report, questions, {"turns": turns, "assessments": {"q1": [live]}})
    assert "partial" in report["notes"]["q1"] and "unresolved" in report["notes"]["q1"]
    assert [entry["turnId"] for entry in report["findings"]["q1"]] == ["t3"]
