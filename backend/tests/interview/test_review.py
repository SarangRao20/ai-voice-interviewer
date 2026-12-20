from app.interview.review import responsiveness


def reply(total: int, think: int) -> dict:
    stages = {
        "silenceMs": 250,
        "sttMs": 350,
        "waitMs": 800,
        "thinkMs": think,
        "speakMs": total - 1400 - think,
    }
    return {"speaker": "interviewer", "latency": {**stages, "totalMs": total}}


def test_responsiveness_reports_median_slowest_and_stages():
    turns = [
        {"speaker": "interviewer"},
        reply(1900, 200),
        {"speaker": "candidate"},
        reply(2600, 700),
        reply(2000, 300),
    ]
    summary = responsiveness(turns)
    assert summary["replies"] == 3
    assert (summary["medianMs"], summary["slowestMs"]) == (2000, 2600)
    assert summary["stagesMs"]["thinkMs"] == 300


def test_interview_without_measured_replies_has_no_summary():
    assert responsiveness([{"speaker": "interviewer"}, {"speaker": "candidate"}]) is None


def test_mixed_evidence_keeps_each_expectation_and_its_citation():
    from app.interview.review import criterion

    question = {"id": "q", "criterion": "Diagnosis", "expectation": "Find cause\nVerify fix\nMonitor"}
    findings = [
        {"point": 1, "result": "supported", "reason": "Found cause.", "quote": "query plan", "turnId": "a"},
        {"point": 2, "result": "incorrect", "reason": "Wrong check.", "quote": "no check needed", "turnId": "b"},
    ]
    turns = [{"speaker": "candidate", "evaluationPending": True}]
    result = criterion(question, findings, turns, final=False)
    assert result["rating"] == "mixed"
    assert result["points"][0]["evidence"]["turnId"] == "a"
    assert "pending" in result["points"][2]["result"]
    assert criterion(question, [], turns)["points"][0]["result"] == "No verified evidence"
    assert criterion(question, [], [])["points"][0]["result"] == "Question not reached"


def test_read_review_returns_evaluator_summary_and_strengths_card():
    import asyncio
    from types import SimpleNamespace
    from uuid import uuid4

    from app.interview.review import read_review

    row = {
        "title": "Backend Engineer",
        "questions": [{"id": "q1", "criterion": "Auth", "text": "How do you authorize?", "expectation": "Checks permission"}],
        "candidate_name": "Jainam",
        "candidate_email": "j@example.com",
        "duration": 218,
        "report_status": "completed",
        "decision": None,
        "checkpoint": {
            "turns": [
                {"id": "t0", "at": 10, "question": "intro", "speaker": "interviewer", "text": "Great. Could you tell me a little about yourself?"},
                {"id": "t1", "at": 30, "question": "intro", "speaker": "candidate", "text": "I am building agentic AI tools for college research."},
                {"id": "t2", "at": 60, "question": "q1", "speaker": "interviewer", "text": "Imagine an admin role is revoked.", "hint": True},
                {"id": "t3", "at": 90, "question": "q1", "speaker": "candidate", "text": "We look up the role in the database."},
                {"id": "t4", "at": 180, "question": "x1", "speaker": "candidate", "text": "My agentic AI router retries failed tool calls safely."},
            ],
            "analysis": {
                "model": "fake-eval",
                "summary": "Showed strong curiosity in agentic AI; core authorization needed a hint.",
                "intents": {"t3": "explained lookup"},
                "findings": {"q1": [{"point": 1, "turnId": "t3", "quote": "look up the role in the database", "result": "supported", "reason": "Checks permission. (After hint.)"}]},
                "gaps": {},
                "notes": {},
            },
        },
    }

    class FakePool:
        async def fetchrow(self, *_args):
            return row

    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(pool=FakePool())))
    result = asyncio.run(read_review(uuid4(), request, {"id": 1}))
    assert result["summary"] == "Showed strong curiosity in agentic AI; core authorization needed a hint."
    assert result["criteria"][0]["hintUsed"] is True
    assert len(result["strengthsHighlights"]) == 2
    assert {item["source"] for item in result["strengthsHighlights"]} == {"intro", "explore"}


def test_strengths_highlights_excludes_mic_check_restart_and_late_hearing():
    from app.interview.review import _strengths_highlights

    turns = [
        {"id": "i0", "question": "intro", "speaker": "interviewer", "text": "Hi Jainam. Can you hear me clearly?"},
        {"id": "c0", "question": "intro", "speaker": "candidate", "text": "Hello."},
        {"id": "i1", "question": "intro", "speaker": "interviewer", "text": "Sure, take your time."},
        {"id": "c1", "question": "intro", "speaker": "candidate", "text": "Can you just start with the interview again?"},
        {"id": "i2", "question": "intro", "speaker": "interviewer", "text": "Sure. Can you hear me clearly?"},
        {"id": "c2", "question": "intro", "speaker": "candidate", "text": "Yes, I can."},
        {"id": "i3", "question": "intro", "speaker": "interviewer", "text": "Take your time. Could you tell me a little about yourself?"},
        {"id": "c3", "question": "intro", "speaker": "candidate", "text": "Yes, I can hear you clearly."},
        {"id": "i4", "question": "intro", "speaker": "interviewer", "text": "Take your time. Could you tell me a little about yourself?"},
        {
            "id": "c4",
            "question": "intro",
            "speaker": "candidate",
            "text": "I am Jainam from ADS branch and I am learning about agentic AI and building projects near agents.",
        },
        {"id": "i5", "question": "intro", "speaker": "interviewer", "text": "To start, what was your part in the RAG chatbot?"},
        {
            "id": "c5",
            "question": "intro",
            "speaker": "candidate",
            "text": "I built the retrieval pipeline and integrated the evaluation harness for our team.",
        },
    ]

    highlights = _strengths_highlights(turns)
    quotes = [item["quote"] for item in highlights]
    assert "Can you just start with the interview again?" not in quotes
    assert "Yes, I can hear you clearly." not in quotes
    assert any("learning about agentic AI" in q for q in quotes)
    assert any("retrieval pipeline" in q for q in quotes)
    assert all(item["source"] == "intro" for item in highlights)
