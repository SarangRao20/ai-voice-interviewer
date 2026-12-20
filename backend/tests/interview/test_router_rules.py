import pytest

from app.interview.domain import Action, Progress
from app.interview.router_rules import (
    clean_spoken_reply,
    has_skip_conflict,
    is_usable_lead,
    pre_route,
    safe_fallback,
)


def test_greeting_in_mic_check_routes_as_ready():
    progress = Progress(introducing=True, awaiting_ready=True, last_asked="Can you hear me clearly?")
    route = pre_route("Hello.", progress)
    assert route is not None and route.intent == "greeting" and route.immediate is None


def test_late_hearing_confirmation_repeats_intro_instead_of_skipping():
    progress = Progress(introducing=True, awaiting_ready=False, last_asked="Could you tell me a little about yourself?")
    route = pre_route("Yes, I can hear you clearly.", progress)
    assert route is not None and route.immediate is not None
    assert route.immediate.action is Action.REPEAT


def test_restart_request_allowed_once_early():
    first = Progress(introducing=True, awaiting_ready=True, last_asked="Can you hear me clearly?")
    route = pre_route("Can you just start with the interview again?", first)
    assert route is not None and route.immediate is not None
    assert route.immediate.action is Action.RESTART

    already = Progress(introducing=True, awaiting_ready=True, restarts_used=1, last_asked="Can you hear me clearly?")
    route2 = pre_route("Can you just start with the interview again?", already)
    assert route2 is not None and route2.immediate is not None
    assert route2.immediate.action is Action.REPEAT


@pytest.mark.parametrize(
    "text,expected_intent",
    [
        ("अगला। Can you repeat this question? I actually didn't get what exactly are you asking for.", "clarify"),
        ("Ah. I think I don't know answer about this. Can we move on? Can you just explain it slightly?", "help"),
        ("It would be helpful if you guide me out.", "help"),
        ("Thoda samjhao please", "help"),
    ],
)
def test_conflict_and_help_requests_never_skip(text, expected_intent):
    progress = Progress(question_index=0, last_asked="After a user logs in, how does your service decide?")
    route = pre_route(text, progress)
    assert route is not None and route.intent == expected_intent


def test_has_skip_conflict_detects_mixed_hindi_english():
    assert has_skip_conflict("अगला। Can you repeat this question? I actually didn't get what you are asking.")
    assert not has_skip_conflict("Please skip this question.")


def test_domain_mismatch_routes_to_reframe_once():
    fresh = Progress(question_index=2, last_asked="How would you design a URL shortener?")
    route = pre_route("Actually, I have no idea about this URL shortener thing.", fresh)
    assert route is not None and route.intent == "domain_mismatch"

    already_reframed = Progress(question_index=2, reframes_used=1, last_asked="Think of short session IDs...")
    assert pre_route("Actually, I have no idea about this URL shortener thing.", already_reframed) is None


@pytest.mark.parametrize(
    "text",
    [
        "Let me explain the flow. First the token is checked and then we read the role.",
        "The cause was unclear, so I read the query plan and added an index.",
        "I would pick which tool fits, like EXPLAIN ANALYZE, to inspect the slow query.",
        "I have never used Redis, but I would cache the short code in memory.",
    ],
)
def test_real_answers_are_never_hijacked_as_help_or_reframe(text):
    progress = Progress(question_index=1, last_asked="A query that used to be fast has become slow. How would you find out why?")
    assert pre_route(text, progress) is None


def test_safe_fallback_never_skips_help_or_repeat_and_never_burns_hint():
    q = "How does your service verify if a token is still valid after revocation?"
    help_fb = safe_fallback("Can you just explain it slightly?", q, hint_available=True)
    assert help_fb.action is Action.REPEAT and help_fb.evaluation_pending
    assert help_fb.rephrase == q

    no_hint_fb = safe_fallback("Can you just explain it slightly?", q, hint_available=False)
    assert no_hint_fb.action is Action.REPEAT

    repeat_fb = safe_fallback("अगला। Can you repeat this question?", q, hint_available=True)
    assert repeat_fb.action is Action.REPEAT

    normal_fb = safe_fallback("We check Redis and Postgres on each write.", q, hint_available=True)
    assert normal_fb.action is Action.NEXT_QUESTION and normal_fb.evaluation_pending


@pytest.mark.parametrize(
    "line",
    [
        "No worries, that one's tricky.",
        "Thanks, Jainam.",
        "Thanks for sharing that.",
        "Interesting approach with role checks.",
        "That covers access control nicely.",
    ],
)
def test_warm_bridges_are_preserved(line):
    assert is_usable_lead(line)


def test_clean_spoken_reply_drops_bare_label_fragments():
    assert not is_usable_lead("role assigned")
    assert is_usable_lead("Thanks.")
    assert is_usable_lead("Got it, so you check the role in the database.")
    lead, say = clean_spoken_reply(
        "role assigned",
        "If a user's role is revoked after they have a valid token, how does your service handle that token?",
    )
    assert lead == ""
    assert say.startswith("If a user's role is revoked")


def test_clean_spoken_reply_deduplicates_identical_lead_and_opener():
    lead, say = clean_spoken_reply("No worries.", "No worries. Let's try a simpler angle.")
    assert lead == ""
    assert say == "No worries. Let's try a simpler angle."
