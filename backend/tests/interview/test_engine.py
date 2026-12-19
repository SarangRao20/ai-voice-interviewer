from dataclasses import replace

import pytest

from app.interview.domain import Action, Progress, Proposal
from app.interview.engine import CLOSING, MAX_REPEATS_PER_QUESTION, next_move, opening, scripted_lines

EARLY = 60.0
PROBE = Proposal(action=Action.PROBE, probe="What happens on the next request?")


@pytest.fixture
def start(script):
    return opening(script).progress


def test_opening_asks_first_question_verbatim(script):
    decision = opening(script)
    assert decision.say.endswith(script.questions[0].text)
    assert decision.progress.last_asked == script.questions[0].text


def test_probe_is_spoken_and_counted(script, start):
    decision = next_move(script, start, PROBE, EARLY)
    assert (decision.action, decision.say, decision.overridden) == (Action.PROBE, PROBE.probe, False)
    assert decision.progress.probes_used == 1


def test_third_probe_becomes_next_question(script, start):
    probed = next_move(script, start, PROBE, EARLY).progress
    probed = next_move(script, probed, PROBE, EARLY).progress
    decision = next_move(script, probed, PROBE, EARLY)
    assert decision.action is Action.NEXT_QUESTION and decision.overridden
    assert decision.say.endswith(script.questions[1].text)
    assert decision.progress == Progress(question_index=1, last_asked=script.questions[1].text)


def test_empty_probe_is_not_spoken(script, start):
    decision = next_move(script, start, Proposal(action=Action.PROBE, probe="  "), EARLY)
    assert decision.action is Action.NEXT_QUESTION


def test_no_probes_in_final_stretch(script, start):
    decision = next_move(script, start, PROBE, script.duration_seconds - 60)
    assert decision.action is Action.NEXT_QUESTION


def test_no_new_question_without_time_to_answer(script, start):
    decision = next_move(script, start, Proposal(action=Action.NEXT_QUESTION), script.duration_seconds - 30)
    assert (decision.action, decision.say) == (Action.END, CLOSING)


def test_time_up_ends_whatever_was_proposed(script, start):
    assert next_move(script, start, PROBE, script.duration_seconds).action is Action.END


def test_after_last_question_the_interview_ends(script, start):
    last = replace(start, question_index=len(script.questions) - 1)
    assert next_move(script, last, Proposal(action=Action.NEXT_QUESTION), EARLY).action is Action.END


def test_repeat_says_last_question_again_until_limit(script, start):
    progress = start
    for _ in range(MAX_REPEATS_PER_QUESTION):
        decision = next_move(script, progress, Proposal(action=Action.REPEAT), EARLY)
        assert decision.action is Action.REPEAT and decision.say.endswith(script.questions[0].text)
        progress = decision.progress
    assert next_move(script, progress, Proposal(action=Action.REPEAT), EARLY).action is Action.NEXT_QUESTION


def test_candidate_can_end_early(script, start):
    assert next_move(script, start, Proposal(action=Action.END), EARLY).action is Action.END


def test_time_reservation_depends_on_the_questions_still_unasked(script, start):
    elapsed = script.duration_seconds - 50
    assert next_move(script, start, PROBE, elapsed).action is Action.NEXT_QUESTION
    assert next_move(script, replace(start, question_index=1), PROBE, elapsed).action is Action.PROBE


def test_scripted_lines_are_what_the_engine_says(script, start):
    """Audio prepared from these lines is only reused if the engine speaks exactly the same text."""
    spoken = []
    progress = start
    while True:
        decision = next_move(script, progress, Proposal(action=Action.NEXT_QUESTION), EARLY)
        spoken.append(decision.say)
        if decision.action is Action.END:
            break
        progress = decision.progress
    assert spoken == scripted_lines(script)


def test_last_question_is_announced_as_the_last(script, start):
    decision = next_move(script, start, Proposal(action=Action.NEXT_QUESTION), EARLY)
    assert decision.say.startswith("Thanks. And the last question.")  # the fixture has two questions
