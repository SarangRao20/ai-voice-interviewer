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
