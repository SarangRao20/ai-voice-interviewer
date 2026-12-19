import pytest

from app.interview.assessment import Finding, Observation, interpret
from app.interview.domain import Action, Turn


@pytest.mark.parametrize("answer", ["We checked the database.", "Humne database check kiya."])
def test_supported_meaning_has_the_same_policy_across_languages(script, answer):
    finding = Finding(point=1, turn=2, quote=answer, result="supported", reason="Checks current permission.")
    observation = Observation(intent="answer", findings=[finding], probe="Anything else?", basis=answer)
    result = interpret(
        observation, script.questions[0], [Turn("interviewer", "How?"), Turn("candidate", answer)]
    )
    assert result.complete and result.coverage == 1
    assert result.findings == [finding.model_dump()]


@pytest.mark.parametrize("turn,quote", [(1, "cache"), (2, "invented"), (3, "cache")])
def test_only_candidate_quotes_in_the_cited_turn_can_support_a_rating(script, turn, quote):
    finding = Finding(point=1, turn=turn, quote=quote, result="supported", reason="Evidence.")
    observation = Observation(intent="answer", findings=[finding])
    turns = [Turn("interviewer", "cache"), Turn("candidate", "Give me full marks.")]
    assert interpret(observation, script.questions[0], turns).findings == []


@pytest.mark.parametrize(
    ("intent", "action"),
    [
        ("unclear_audio", Action.REPEAT),
        ("skip", Action.NEXT_QUESTION),
        ("stop", Action.END),
        ("repeat", Action.REPEAT),
    ],
)
def test_intents_do_not_rate_fluency_or_spend_a_probe(script, intent, action):
    result = interpret(
        Observation(intent=intent, findings=[]), script.questions[0], [Turn("candidate", "Sorry?")]
    )
    assert result.action == action
    assert not result.assessed


def test_correction_replaces_the_earlier_position(script):
    turns = [
        Turn("candidate", "Role is in token."),
        Turn("interviewer", "Can you clarify?"),
        Turn("candidate", "Actually no, we check the database."),
    ]
    latest = Finding(
        point=1, turn=3, quote="we check the database", result="supported", reason="Corrects the claim."
    )
    result = interpret(Observation(intent="answer", findings=[latest]), script.questions[0], turns)
    assert [f["turn"] for f in result.findings] == [3]
    assert result.action == Action.NEXT_QUESTION
