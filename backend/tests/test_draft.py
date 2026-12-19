from app.roles import draft


def test_question_count_grows_with_the_interview_length():
    assert [draft.count_for(minutes) for minutes in (5, 15, 30)] == [3, 4, 6]
