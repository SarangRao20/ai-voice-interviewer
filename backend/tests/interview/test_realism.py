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
    assert (calm.lead, nervous.lead) == ("", REASSURANCE)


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

    everything = {"assessed": True, "points": 1, "findings": [{"point": 1, "result": "supported"}]}
    assert action(Progress(), **everything) is Action.NEXT_QUESTION
    assert action(Progress(), nervous=True, **everything) is Action.NEXT_QUESTION
    assert action(Progress(probes_used=1), **everything) is Action.NEXT_QUESTION
    assert action(Progress(probes_used=1, stretched=True), **everything) is Action.NEXT_QUESTION
    # A point shown earlier still counts when the latest answer is about another one.
    earlier = Progress(probes_used=1, stretched=True, shown={"2": "supported"})
    assert action(earlier, **{**everything, "points": 2}) is Action.NEXT_QUESTION
    assert action(Progress(probes_used=2), nervous=True) is Action.NEXT_QUESTION


def test_clarification_is_not_an_answer_even_if_model_misclassifies(script):
    for text in ('About which?', 'Which do you want?', 'What do you mean?'):
        proposal = interpret(Observation(intent='answer', findings=[]), script.questions[0], [Turn('candidate', text)])
        assert proposal.action is Action.REPEAT
        assert not proposal.assessed


def test_ungrounded_probe_is_not_spoken(script):
    observation = Observation(intent='answer', findings=[], probe='How did you configure Kafka?', basis='Kafka')
    assert interpret(observation, script.questions[0], ANSWER).action is Action.NEXT_QUESTION
