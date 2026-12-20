from app.roles import draft


def test_question_count_grows_with_the_interview_length():
    assert [draft.count_for(minutes) for minutes in (5, 10, 15, 30, 45, 60)] == [3, 4, 4, 6, 7, 8]
