"""Deterministic, zero-latency routing and reply hygiene for live voice turns.

Pure functions only (no I/O, no LLM calls). These rules handle unambiguous Hindi/English
requests, resolve conflicting signals safely, keep timeouts from ignoring a candidate, and
strip bare keyword fragments before text-to-speech.
"""

import re
from dataclasses import dataclass
from typing import Literal

from app.interview.domain import Action, Progress, Proposal

PreIntent = Literal["greeting", "late_hearing", "restart", "repeat", "help", "clarify", "domain_mismatch"]

GREETING = re.compile(
    r"^(?:hello|hi|hey|hii|hey there|good (?:morning|afternoon|evening)|namaste|नमस्ते)"
    r"(?:[ ,]+(?:there|everyone|sir|ma'?am))?[.!। ]*$",
    re.IGNORECASE,
)

ONLY_HEARING = re.compile(
    r"^(?:(?:yes|yeah|yep|haan|ha|ji)[ ,]+)*"
    r"(?:i(?:'m| am)? )?(?:can )?(?:hear (?:you|it)|audible|sunai de raha(?: hai)?)"
    r"(?:[ ,]+(?:clearly|fine|well|loud and clear|now))*[.!। ]*$",
    re.IGNORECASE,
)

RESTART_REQUEST = re.compile(
    r"\b(?:start (?:with )?(?:the )?interview (?:again|over|from (?:the )?(?:start|beginning))"
    r"|restart (?:the )?interview|start over|begin again"
    r"|phir se shuru|dobara shuru|shuru se(?: start| shuru)?)\b"
    r"|फिर से शुरू|दोबारा शुरू|शुरू से",
    re.IGNORECASE,
)

EXPLICIT_REPEAT = re.compile(
    r"\b(?:please )?(?:can|could|would) you (?:please )?(?:just )?repeat (?:this|that|the) question\b"
    r"|\brepeat (?:this|that|the) question\b"
    r"|\bcould you repeat that\b"
    r"|\bsay that again\b"
    r"|\bquestion repeat (?:karoge|karo|kardo|kijiye)\b"
    r"|\b(?:phir|dobara) (?:se )?(?:pucho|puchna|bolna|bolo)\b"
    r"|दोबारा (?:पूछो|पूछिए|बोलो)|फिर से (?:पूछो|पूछिए)",
    re.IGNORECASE,
)

ASKS_AGAIN = re.compile(
    r"repeat|again|say that|pardon|sorry|huh|what\?|sunai|phir|dobara|फिर|दोबारा",
    re.IGNORECASE,
)

CONFUSED = re.compile(
    r"\b(?:didn't|did not|don't|do not) (?:really )?(?:get|understand) (?:it|that|this|the question|what you)\b"
    r"|\b(?:didn't|did not|don't|do not) (?:really )?(?:get|understand)\b(?![a-z ]*\b(?:why|how|the cause|the bug|the error)\b)"
    r"|what (?:exactly )?(?:are|do) you (?:asking|mean)"
    r"|\b(?:could|can) you clarify\b"
    r"|\bi(?:'m| am) confused\b"
    r"|\bwhich (?:one|project|tool|example) do you mean\b"
    r"|\bsamajh (?:nahi|nahin|nhi)|समझ (?:नहीं|नही)",
    re.IGNORECASE,
)

HELP = re.compile(
    r"\b(?:can|could|would) you (?:please )?(?:just )?(?:explain|guide|help|elaborate|walk me through)"
    r"|\bplease explain\b"
    r"|\bexplain (?:it|this|that|to me|what you mean)\b"
    r"|\b(?:give me|need) (?:a |some )?(?:hint|idea|clue)\b"
    r"|\bguide me\b|\bhelp me (?:out|understand)\b"
    r"|\bsamjha(?:o|iye|do|na)\b|समझाओ|समझाइए|थोड़ा समझा",
    re.IGNORECASE,
)

SKIP_REQUEST = re.compile(
    r"\b(?:next question|move on|skip(?: this| it)?|some other (?:topic|question)|another question)\b"
    r"|अगला|आगे बढ़ो|आगे चलो|स्किप",
    re.IGNORECASE,
)

DOMAIN_MISMATCH = re.compile(
    r"\b(?:no idea about (?:this|the) (?:project|topic|system|concept|url shortener)"
    r"|never (?:built|worked on|designed|used) (?:a |an |this )?"
    r"|haven't (?:built|worked on|designed|used)"
    r"|have not (?:built|worked on|designed|used)"
    r"|don't have (?:an |any )?idea about)\b",
    re.IGNORECASE,
)

# If a candidate says "I have never used X, but I would..." they ARE answering — never divert to reframe.
_SUBSTANTIVE_AFTER_MISMATCH = re.compile(
    r"\b(?:but|though|however|instead|still|i would|i'd|we would|we'd|maybe we|probably)\b",
    re.IGNORECASE,
)

# Short, polite standalone acknowledgements that are safe even without 3 words.
SAFE_SHORT_LEADS = frozenset({
    "thanks.", "thanks!", "thanks,", "thank you.", "got it.", "got it!", "fair enough.",
    "no worries.", "no problem.", "alright.", "okay.", "sure.", "makes sense.",
    "of course.", "understood.", "good point.", "nice.", "great.", "appreciate that.",
})


@dataclass(frozen=True, slots=True)
class PreRoute:
    """Fast deterministic routing hint computed before any LLM call."""

    intent: PreIntent
    # When set, the agent can answer immediately with zero LLM calls.
    immediate: Proposal | None = None


def pre_route(text: str, progress: Progress) -> PreRoute | None:
    """Inspect the latest candidate utterance for unambiguous control or conflict intents.

    Conflict rule: when a turn asks BOTH to move on (e.g. "अगला") and to repeat/explain/clarify,
    the repeat/explain/clarify request always wins so a candidate asking for clarity is never skipped.
    """
    cleaned = text.strip()
    if not cleaned:
        return None
    words = len(cleaned.split())

    # 1. Explicit restart requests early in the interview (capped at 1; clock keeps running).
    if words <= 20 and RESTART_REQUEST.search(cleaned):
        if progress.restarts_used == 0 and (progress.introducing or progress.question_index == 0):
            return PreRoute("restart", Proposal(action=Action.RESTART, intent="restart"))
        return PreRoute("repeat", Proposal(action=Action.REPEAT, intent="repeat"))

    # 2. Greeting during mic check means they can hear us: move to the intro question.
    if progress.introducing and progress.awaiting_ready and GREETING.fullmatch(cleaned):
        return PreRoute("greeting")

    # 3. Late "Yes, I can hear you clearly" after the intro prompt must NOT skip the introduction.
    if progress.introducing and not progress.awaiting_ready and ONLY_HEARING.fullmatch(cleaned):
        return PreRoute("late_hearing", Proposal(action=Action.REPEAT, intent="repeat"))

    # 4. Requests for help / clarification / repeat take priority over any stray "next"/"अगला".
    if words <= 45:
        if HELP.search(cleaned):
            return PreRoute("help")
        if CONFUSED.search(cleaned):
            return PreRoute("clarify")
        if EXPLICIT_REPEAT.search(cleaned):
            return PreRoute("repeat", Proposal(action=Action.REPEAT, intent="repeat"))

    # 5. Domain mismatch signals ("never built a URL shortener") get reframed only when there is
    # no substantive answer attempt alongside them (e.g. "I have never used Redis, but I would cache...").
    if (
        not progress.introducing
        and not progress.wrapping_up
        and not progress.exploring
        and progress.reframes_used == 0
        and words <= 25
        and DOMAIN_MISMATCH.search(cleaned)
        and not _SUBSTANTIVE_AFTER_MISMATCH.search(cleaned)
        and not SKIP_REQUEST.search(cleaned)
    ):
        return PreRoute("domain_mismatch")

    return None


def safe_fallback(said: str, question_text: str, *, hint_available: bool = False) -> Proposal:
    """Fallback used when every LLM fails or times out. Never skips a help or repeat request,
    and never burns a hint quota or marks a non-hint repeat as a hint."""
    del hint_available
    text = said.strip()
    if text and len(text.split()) <= 45:
        if HELP.search(text) or CONFUSED.search(text):
            return Proposal(
                action=Action.REPEAT,
                intent="repeat",
                rephrase=question_text,
                evaluation_pending=True,
            )
        if EXPLICIT_REPEAT.search(text) or ASKS_AGAIN.search(text):
            return Proposal(action=Action.REPEAT, intent="repeat", evaluation_pending=True)
    return Proposal(action=Action.NEXT_QUESTION, evaluation_pending=True)


def is_usable_lead(text: str) -> bool:
    """Drop bare 1-3 word fragments with no sentence punctuation (like 'role assigned'),
    while keeping warm complete lines such as 'No worries, that one's tricky.' or 'Thanks, Jainam.'."""
    lead = " ".join(text.split()).strip()
    if not lead or "?" in lead:
        return False
    if lead.startswith(("I ", "I'", "We ", "My ")):
        return False
    if lead.casefold() in SAFE_SHORT_LEADS:
        return True
    words = lead.split()
    ends_sentence = lead.endswith((".", "!", "…"))
    if len(words) >= 3 and ends_sentence:
        return True
    if len(words) == 2 and ends_sentence and lead.lower().startswith(("thanks,", "thank you")):
        return True
    return len(words) >= 4


def clean_spoken_reply(lead: str, say: str, last_said: str = "") -> tuple[str, str]:
    """Tidy a (lead, say) pair so TTS sounds natural and never glues duplicate or bare fragments."""
    clean_say = " ".join(say.split()).strip()
    clean_lead = " ".join(lead.split()).strip()

    if clean_lead and not is_usable_lead(clean_lead):
        clean_lead = ""
    if clean_lead and not clean_lead.endswith((".", "!", "…")):
        clean_lead = f"{clean_lead}."
    if clean_lead and last_said and clean_lead.casefold() == last_said.strip().casefold():
        clean_lead = ""

    if clean_lead and clean_say:
        lead_plain = re.sub(r"[^\w\s]", "", clean_lead.casefold()).strip()
        say_plain = re.sub(r"[^\w\s]", "", clean_say.casefold()).strip()
        if say_plain.startswith(lead_plain) and lead_plain:
            clean_lead = ""
    return clean_lead, clean_say


def has_skip_conflict(text: str) -> bool:
    """True when a turn mentions moving on alongside a request to repeat, explain, or clarify."""
    return bool(SKIP_REQUEST.search(text) and (ASKS_AGAIN.search(text) or CONFUSED.search(text) or HELP.search(text)))
