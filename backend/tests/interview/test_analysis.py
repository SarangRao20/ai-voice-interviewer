from app.interview.analysis import Answer, Finding, Reading, verified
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
    assert result["summary"] == "Found the cause."
    assert result["intents"] == {"t2": "Explains the cause"}
    assert [(f["point"], f["turnId"]) for f in result["findings"]["q1"]] == [(1, "t2")]


def test_the_recogniser_listens_for_this_interviews_names(script):
    from dataclasses import replace

    terms = keyterms(replace(script, profile="Built billing on FastAPI and ClickHouse."))
    assert terms[:2] == ["FastAPI", "ClickHouse"] and "cache" in terms
