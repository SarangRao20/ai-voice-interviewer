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
