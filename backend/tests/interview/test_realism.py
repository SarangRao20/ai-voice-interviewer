from app.interview.assessment import Observation, interpret
from app.interview.domain import Action, Progress, Proposal, Turn
from app.interview.engine import REASSURANCE, TAKE_YOUR_TIME, next_move, opening

ANSWER = [Turn("interviewer", "Q"), Turn("candidate", "I cached the role in Redis, for a minute.")]


def test_asking_for_a_moment_waits_without_using_up_anything(script):
    proposal = interpret(Observation(intent="thinking", findings=[]), script.questions[0], ANSWER)
    decision = next_move(script, Progress(last_asked="Q"), proposal, 10)
    assert (decision.action, decision.say, decision.progress) == (
        Action.WAIT,
        TAKE_YOUR_TIME,
        Progress(last_asked="Q"),
    )


def test_a_confused_candidate_hears_the_question_in_simpler_words(script):
    observation = Observation(intent="clarify", findings=[], rephrase="Who checked permissions?")
    decision = next_move(script, Progress(), interpret(observation, script.questions[0], ANSWER), 10)
    assert decision.say.endswith("Who checked permissions?")
    assert decision.progress.last_asked == "Who checked permissions?"


def test_answer_is_acknowledged_and_nerves_are_soothed(script):
    calm = next_move(script, Progress(), Proposal(action=Action.NEXT_QUESTION, ack="Redis, noted."), 10)
    nervous = next_move(
        script, Progress(), Proposal(action=Action.NEXT_QUESTION, ack="Redis, noted.", nervous=True), 10
    )
    assert (calm.lead, nervous.lead) == ("Redis, noted.", REASSURANCE)


def test_follow_up_survives_recognition_punctuation(script):
    observation = Observation(
        intent="answer", findings=[], probe="How did it expire?", basis="cached the role in redis for a minute"
    )
    assert interpret(observation, script.questions[0], ANSWER).action is Action.PROBE


def test_greets_by_first_name(script):
    from dataclasses import replace

    assert opening(replace(script, candidate="Asha Verma")).say.startswith("Hi Asha,")


def test_follow_ups_depend_on_how_deep_the_answer_was(script):
    def action(progress, **answer):
        proposal = Proposal(action=Action.PROBE, probe="What if it failed?", **answer)
        return next_move(script, progress, proposal, 10).action

    fresh, asked_once = Progress(), Progress(probes_used=1)
    assert action(fresh, complete=True) is Action.PROBE
    assert action(fresh, complete=True, nervous=True) is Action.NEXT_QUESTION
    assert action(asked_once, complete=True) is Action.NEXT_QUESTION
    assert action(asked_once, coverage=0.0) is Action.NEXT_QUESTION
    assert action(asked_once, coverage=0.5) is Action.PROBE
