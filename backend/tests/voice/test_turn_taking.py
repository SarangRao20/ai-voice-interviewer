import pytest

from app.voice.turn_taking import FINISHED_SECONDS, UNFINISHED_SECONDS, sounds_unfinished, wait_seconds


@pytest.mark.parametrize(
    "text",
    [
        "I check the logs first and then.",  # a real Gnani segment: full stop, sentence not finished
        "The token had the user ID, and",
        "We stored it in the",
        "Umm",
        "So basically, uh",
        "Pehle humne logs dekhe aur",
        "Restart kiya toh",
        "I think the issue was...",
    ],
)
def test_unfinished_speech_gets_time_to_continue(text):
    assert sounds_unfinished(text)
    assert wait_seconds(text) == UNFINISHED_SECONDS


@pytest.mark.parametrize(
    "text",
    [
        "So I closed the incident.",
        "The server read the role from the database",
        "I don't know.",
        "Rollback ke baad error rate baseline par aa gaya",
        "Yes",
    ],
)
def test_finished_speech_is_answered_promptly(text):
    assert not sounds_unfinished(text)
    assert wait_seconds(text) == FINISHED_SECONDS
