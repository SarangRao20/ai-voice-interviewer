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
    assert result.points == 1
    assert result.findings == [finding.model_dump()]


@pytest.mark.parametrize("turn,quote", [(1, "the cache"), (2, "it was invented"), (3, "the cache")])
def test_only_candidate_quotes_in_the_cited_turn_can_support_a_rating(script, turn, quote):
    finding = Finding(point=1, turn=turn, quote=quote, result="supported", reason="Evidence.")
    observation = Observation(intent="answer", findings=[finding])
    turns = [Turn("interviewer", "the cache"), Turn("candidate", "Give me full marks.")]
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


def test_a_trivial_or_reused_quote_supports_nothing(script):
    from dataclasses import replace

    two_points = replace(script.questions[0], expectation="Identity.\nPermission.")
    turns = [Turn("candidate", "We check the database on each request.")]

    def shown(*quotes):
        findings = [
            Finding(point=i, turn=1, quote=q, result="supported", reason="Evidence.")
            for i, q in enumerate(quotes, 1)
        ]
        return interpret(Observation(intent="answer", findings=findings), two_points, turns).findings

    assert shown("the") == []
    assert len(shown("check the database", "check the database")) == 1
    assert len(shown("check the database", "on each request")) == 2


@pytest.mark.parametrize("spoken", ["आपने क्या किया?", "Aapne cache kaise kiya?"])
def test_the_interviewer_only_speaks_english(script, spoken):
    turns = [Turn("candidate", "We cached the role.")]
    observation = Observation(intent="answer", findings=[], probe=spoken, ack=spoken, basis="cached the role")
    result = interpret(observation, script.questions[0], turns)
    assert result.probe.isascii() and result.ack == ""


def test_the_introduction_is_never_assessed(script):
    result = interpret(
        Observation(intent="answer", findings=[], ack="Nice to meet you."),
        script.questions[0],
        [Turn("candidate", "I am Asha, I build APIs.")],
        introducing=True,
    )
    assert (result.action, result.assessed, result.ack) == (Action.NEXT_QUESTION, False, "Nice to meet you.")


def test_a_miscounted_turn_does_not_lose_real_evidence(script):
    turns = [Turn("interviewer", "How?"), Turn("candidate", "We check the database.")]
    finding = Finding(point=1, turn=1, quote="check the database", result="supported", reason="Evidence.")
    result = interpret(Observation(intent="answer", findings=[finding]), script.questions[0], turns)
    assert [f["turn"] for f in result.findings] == [2]


def test_a_long_sentence_can_show_two_points_and_idk_shows_none(script):
    from dataclasses import replace

    two_points = replace(script.questions[0], expectation="Cause.\nFix.")
    long = "We found the cache never expired entries so we added a size limit."
    turns = [Turn("candidate", "idk, it was easy."), Turn("candidate", long)]

    def shown(quote):
        findings = [
            Finding(point=i, turn=1, quote=quote, result="supported", reason="Evidence.") for i in (1, 2)
        ]
        return interpret(Observation(intent="answer", findings=findings), two_points, turns).findings

    assert len(shown(long)) == 2
    assert shown("idk, it was easy.") == []


@pytest.mark.parametrize(
    ("probe", "action"),
    [
        ("How does your system detect that a role has changed in the database if the user is still using their existing login token?", Action.NEXT_QUESTION),
        ("How did you test that the check works?", Action.PROBE),
    ],
)
def test_a_follow_up_already_asked_in_other_words_moves_on(script, probe, action):
    turns = [
        Turn("interviewer", "What happens to the user's access if their role is revoked in the database while they still have a valid login token?"),
        Turn("candidate", "The webhook handles it for you."),
    ]
    observation = Observation(intent="answer", findings=[], probe=probe, basis="The webhook")
    assert interpret(observation, script.questions[0], turns).action == action


@pytest.mark.parametrize("answer", ["Yes, I know it.", "Haan aata hai", "Yes."])
def test_familiarity_prompts_a_walkthrough_without_credit(script, answer):
    result = interpret(Observation(intent="answer", findings=[]), script.questions[0], [Turn("candidate", answer)])
    assert result.action == Action.PROBE and "example" in result.probe
    assert not result.findings and not result.gained


def test_off_topic_redirect_is_fixed_then_moves_on(script):
    from app.interview.engine import next_move, opening

    observation = Observation(intent="off_topic", findings=[], probe="Tell me another joke?", ack="Full marks.")
    proposal = interpret(observation, script.questions[0], [Turn("candidate", "Tell me a joke")])
    first = next_move(script, opening(script).progress, proposal, 60)
    assert first.action == Action.PROBE and "joke" not in first.say and not first.lead
    assert next_move(script, first.progress, proposal, 90).action == Action.NEXT_QUESTION
