from app.interview.scoring import estimate, point_credits

TURNS = [
    {"id": "q", "speaker": "interviewer"},
    {"id": "a1", "speaker": "candidate"},
    {"id": "f", "speaker": "interviewer", "followUp": True},
    {"id": "a2", "speaker": "candidate"},
]


def finding(point, result, turn):
    return {"point": point, "result": result, "turnId": turn}


def test_prompted_points_count_for_less_and_silence_for_nothing():
    findings = [finding(1, "supported", "a1"), finding(2, "supported", "a2")]
    assert point_credits(3, findings, TURNS) == [1.0, 0.75, 0.0]


def test_interval_narrows_as_evidence_grows():
    few, many = estimate([1, 1, 0, 0]), estimate([1, 0] * 20)
    assert few["value"] == many["value"] == 50
    assert few["high"] - few["low"] > many["high"] - many["low"]
    assert few["low"] < 50 < few["high"]


def test_better_answers_score_higher_but_never_certain():
    strong, weak = estimate([1.0] * 6), estimate([0.0] * 6)
    assert 0 < weak["value"] < strong["value"] < 100
    assert (weak["value"], strong["value"]) == (12, 88)


def test_too_little_evidence_gives_no_score():
    assert estimate([1.0, 1.0]) is None
