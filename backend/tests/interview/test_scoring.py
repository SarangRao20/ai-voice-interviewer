from app.interview.scoring import summarize


def test_unresolved_is_not_incorrect_and_resume_is_excluded():
    result = summarize([
        {'points': [{'result': 'supported'}, {'result': 'partial'}, {'result': 'Question not reached'}]},
        {'supplemental': True, 'points': [{'result': 'incorrect'}]},
    ])
    assert result['incorrect'] == 0
    assert result['unresolved'] == 1
    assert result['coveragePercent'] == 67
    assert result['demonstratedPercent'] == 33


def test_empty_rubric_has_no_percentage():
    assert summarize([])['coveragePercent'] is None
