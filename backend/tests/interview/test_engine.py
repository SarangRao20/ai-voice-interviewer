from dataclasses import replace

import pytest

from app.interview.domain import Action, Progress, Proposal
from app.interview.engine import (
    CLOSING,
    MAX_PROBES_PER_QUESTION,
    MAX_REPEATS_PER_QUESTION,
    next_move,
    opening,
    scripted_lines,
)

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


def test_follow_ups_have_a_hard_cap(script, start):
    probed = start
    for _ in range(MAX_PROBES_PER_QUESTION):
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
    assert next_move(script, progress, Proposal(action=Action.REPEAT), EARLY).action is Action.REPEAT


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
    assert decision.say.startswith("Alright, last one.")  # the fixture has two questions


def test_two_answers_in_a_row_that_add_nothing_end_the_follow_ups(script, start):
    empty = PROBE.model_copy(update={"assessed": True, "gained": False})
    first = next_move(script, start, empty, EARLY)
    assert first.action is Action.PROBE
    assert next_move(script, first.progress, empty, EARLY).action is Action.NEXT_QUESTION
    useful = next_move(script, first.progress, PROBE.model_copy(update={"assessed": True}), EARLY)
    assert useful.progress.dry_answers == 0


def test_a_second_follow_up_leaves_the_later_questions_their_time(script, start):
    once = replace(start, probes_used=1)
    assert next_move(script, once, PROBE, EARLY).action is Action.PROBE
    assert next_move(script, once, PROBE, script.duration_seconds - 300).action is Action.NEXT_QUESTION


def test_warm_up_greets_then_asks_the_first_question_word_for_word(script):
    warm = replace(script, warm_up=True, candidate="Asha Verma")
    hello = opening(warm)
    assert hello.say.startswith("Hi Asha,") and script.questions[0].text not in hello.say
    ready = next_move(warm, hello.progress, Proposal(action=Action.NEXT_QUESTION), EARLY)
    decision = next_move(warm, ready.progress, Proposal(action=Action.NEXT_QUESTION, ack="Nice."), EARLY)
    assert (decision.say, decision.lead) == (script.questions[0].text, "Nice. Let's begin.")
    assert decision.progress == Progress(last_asked=script.questions[0].text)
    assert decision.say == scripted_lines(warm)[0]


def test_they_say_they_are_ready_before_introducing_themselves(script):
    warm = replace(script, warm_up=True)
    hello = opening(warm)
    assert "AI interviewer" in hello.say
    assert hello.say.endswith("Can you hear me clearly?")
    ready = next_move(warm, hello.progress, Proposal(action=Action.NEXT_QUESTION), EARLY)
    assert ready.say.endswith("tell me a little about yourself?") and ready.progress.introducing
    first = next_move(warm, ready.progress, Proposal(action=Action.NEXT_QUESTION), EARLY)
    assert first.say == script.questions[0].text and not first.progress.introducing


def test_each_part_of_the_interview_is_announced(script):
    job, built, skill = (
        replace(script.questions[0], section=section) for section in ("experience", "project", "")
    )
    lines = scripted_lines(replace(script, warm_up=False, questions=(job, built, skill)))
    assert "your projects" in lines[0] and "skills for this role" in lines[1]


def test_crowded_slot_goes_from_readiness_to_first_question(script):
    short = replace(script, warm_up=True, duration_seconds=300, questions=script.questions * 4)
    first = next_move(short, opening(short).progress, Proposal(action=Action.NEXT_QUESTION), 20)
    assert first.say == short.questions[0].text
    assert not first.progress.introducing


def test_pacing_preserves_time_for_core_and_closing_discussion(script):
    from app.interview.prompt import render_context

    progress = Progress()
    slow = replace(script, answer_seconds=100)
    assert next_move(script, progress, PROBE, 800).action == Action.PROBE
    assert next_move(slow, progress, PROBE, 800).action == Action.NEXT_QUESTION
    assert "Probe available: no" in render_context(slow, progress, [], 100)
    last = Progress(question_index=1)
    optional = PROBE.model_copy(update={"stretch": True})
    assert next_move(script, last, optional, 820).action == Action.END
    assert next_move(script, last, PROBE, 820).action == Action.PROBE


def test_resume_opener_stays_in_unscored_intro_and_keeps_core_order(script):
    warm = replace(script, warm_up=True, resume_topic="Campus Connect")
    ready = opening(warm).progress
    advance = Proposal(action=Action.NEXT_QUESTION)
    intro = next_move(warm, ready, advance, 20)
    assert intro.progress.introducing and "Campus Connect" in intro.say
    first = next_move(warm, intro.progress, advance, 65)
    assert not first.progress.introducing and first.say == script.questions[0].text


def test_final_clarification_once_when_time_permits(script):
    from app.interview.engine import MAX_EXPLORE_TOPICS

    warm = replace(script, warm_up=True)
    # Remaining time enters explore first; once explore topics finish, wrap-up runs once.
    last = Progress(question_index=1, explored=MAX_EXPLORE_TOPICS)
    advance = Proposal(action=Action.NEXT_QUESTION, assessed=True)
    wrap = next_move(warm, last, advance, 400)
    assert wrap.progress.wrapping_up
    assert next_move(warm, wrap.progress, advance, 450).action == Action.END
    assert next_move(warm, last, advance, 860).action == Action.END
    assert next_move(warm, last, Proposal(action=Action.END), 400).action == Action.END
