"""Convert semantic observations into a verifiable assessment and a permitted next move."""

import re
from typing import Literal

from pydantic import BaseModel, Field

from app.interview.domain import Action, Proposal, Question, Turn
from app.interview.router_rules import (
    ASKS_AGAIN,
    CONFUSED,
    GREETING,
    HELP,
    has_skip_conflict,
    is_usable_lead,
)


class Finding(BaseModel):
    point: int = Field(description="One-based expectation number.")
    turn: int = Field(description="One-based turn number within this question.")
    quote: str
    result: Literal["supported", "partial", "incorrect"]
    reason: str


class Observation(BaseModel):
    intent: Literal[
        "answer", "off_topic", "brush_off", "unsure", "unclear_audio",
        "repeat", "clarify", "help", "thinking", "skip", "stop",
    ]
    mood: Literal["calm", "nervous"] = "calm"
    ack: str = Field(default="", description="A short natural sentence picking up what they said. No praise, no verdict.")
    rephrase: str = Field(default="", description="For clarify: the current question in simpler words.")
    findings: list[Finding] = Field(default_factory=list)
    gained: bool = Field(
        default=True,
        description="Whether the latest answer added correct or specific information not already given.",
    )
    probe: str = Field(default="", description="One neutral question clarifying a missing detail.")
    stretch: bool = False
    reframed: bool = False
    depth: Literal["foundation", "application", "edge_case", "design"] = "application"
    say: str = Field(default="", description="For help/reframe: plain explanation + simpler question. For thinking: brief reassurance.")
    bridge: str = Field(default="", description="Natural sentence said before moving to the next question.")
    topic: str = Field(default="", description="Opening question about one of the candidate's strengths.")
    strengths: list[str] = Field(default_factory=list)
    candidate_summary: str = ""
    basis: str = Field(
        default="", description="Exact words in the latest candidate answer motivating the probe."
    )


# Used when the model gives no follow-up of its own for a non-answer.
PUSH_BACK = {
    "brush_off": "What is one concrete thing you did?",
    "unsure": "That's okay. Which part of it do you know, even roughly?",
}
MOVING_ON = "No problem, let's try a different one."

# Unambiguous Hindi written in Latin letters. Devanagari and other scripts are caught by code point.
ROMANISED_HINDI = re.compile(
    r"\b(aap|aapne|kya|kyun|kaise|hai|hain|nahi|nahin|mein|tha|thi|karo|karte|kiya|matlab|thoda|batao|bataiye)\b",
    re.IGNORECASE,
)
# Left out when comparing two questions: they say nothing about what is being asked.
FILLER_WORDS = frozenset([
    "a", "an", "and", "are", "be", "can", "could", "did", "do", "does", "for", "from", "have",
    "how", "if", "in", "is", "it", "of", "on", "or", "s", "that", "the", "their", "them", "then",
    "they", "this", "to", "was", "what", "when", "where", "which", "while", "why", "will", "with",
    "would", "you", "your",
])
LONG_QUOTE = 8
# Words that show nothing on their own. A short technical answer such as "O(1)" still counts.
EMPTY_WORDS = FILLER_WORDS | frozenset([
    "yes", "no", "yeah", "yep", "ok", "okay", "um", "uh", "hmm", "so", "well", "sure", "right",
    "maybe", "i", "we", "haan", "nahi",
])

BRUSH_OFF = re.compile(
    r"\b(really|very|so|too|pretty) easy\b|\bit was easy\b|\bwhatever\b|\bnothing much\b",
    re.IGNORECASE,
)
UNSURE = re.compile(
    r"\bidk\b|\bi (do not|don't) know\b|\bno idea\b|\bpata nahi\b|पता नहीं"
    r"|\bsocha (nahi|nahin)\b|\b(nahi|nahin) socha\b|\b(haven't|have not|didn't|did not|never) thought\b",
    re.IGNORECASE,
)
SHORT_WORDS = 10


def interpret(
    observation: Observation,
    question: Question,
    turns: list[Turn],
    introducing: bool = False,
    *,
    force_reframe: bool = False,
    exploring: bool = False,
) -> Proposal:
    said = turns[-1].text if turns else ""
    intent = _checked_intent(observation.intent, said)
    nervous = observation.mood == "nervous"
    talk = {
        "bridge": _spoken(observation.bridge, 25),
        "topic": _spoken(observation.topic, 30, require_question=True),
        "strengths": [
            " ".join(item.split())[:40]
            for item in observation.strengths
            if _english(item) and 0 < len(item.split()) <= 5
        ][:4],
        "candidate_summary": _spoken(observation.candidate_summary, 40),
        "intent": intent,
    }

    if introducing and GREETING.fullmatch(said.strip()):
        intent = "answer"
        talk["intent"] = "answer"
    if introducing and intent == "help":
        intent = "clarify"
        talk["intent"] = "clarify"
    if introducing and intent in ("answer", "brush_off", "unsure", "skip"):
        return Proposal(
            action=Action.NEXT_QUESTION,
            ack=_acknowledgement(observation.ack),
            nervous=nervous,
            **talk,
        )

    asked = _asked(question, turns)

    if intent in ("help", "unsure") or force_reframe:
        # Allow a full plain-English explanation (up to 60 words); don't drop it just for omitting '?'.
        explanation = _spoken(observation.say, 60)
        if explanation and not any(_rephrases(explanation, old) for old in asked):
            if force_reframe or observation.reframed:
                return Proposal(
                    action=Action.REFRAME,
                    say=explanation,
                    reframed=True,
                    assessed=True,
                    gained=False,
                    nervous=nervous,
                    **talk,
                )
            return Proposal(
                action=Action.EXPLAIN,
                say=explanation,
                assessed=True,
                gained=False,
                nervous=nervous,
                **talk,
            )
        if intent == "help" or force_reframe:
            # Never silently skip a candidate asking for help/reframe; repeat with plain framing instead.
            rephrase = _spoken(observation.rephrase, 35)
            return Proposal(
                action=Action.REPEAT,
                rephrase=rephrase,
                assessed=True,
                gained=False,
                nervous=nervous,
                **talk,
            )

    if intent == "skip":
        return Proposal(
            action=Action.NEXT_QUESTION,
            nervous=nervous,
            **talk | {"bridge": talk["bridge"] or MOVING_ON},
        )
    if intent == "thinking":
        return Proposal(
            action=Action.WAIT,
            say=_spoken(observation.say, 12),
            nervous=nervous,
            **talk,
        )
    if intent == "off_topic":
        if introducing:
            return Proposal(action=Action.REPEAT, intent="repeat")
        return Proposal(
            action=Action.PROBE,
            assessed=True,
            gained=False,
            intent="off_topic",
            probe="Let's return to the question. Can you walk me through your approach?",
        )
    if intent in ("answer", "brush_off") and turns and familiarity_only(turns[-1].text):
        return Proposal(
            action=Action.PROBE,
            assessed=True,
            gained=False,
            intent="brush_off",
            probe="Could you walk me through a small example, step by step?",
        )
    if intent in PUSH_BACK:
        # In the unscored explore phase, don't push back on "I don't know" — move cleanly onward.
        if exploring and intent == "unsure":
            return Proposal(
                action=Action.NEXT_QUESTION,
                assessed=True,
                gained=False,
                nervous=nervous,
                **talk | {"bridge": talk["bridge"] or MOVING_ON},
            )
        # Nothing to score, but worth one easier push. Engine stops after two dry answers.
        probe = observation.probe.strip()
        if not (0 < len(probe.split()) <= 25 and _english(probe)) or any(
            _rephrases(probe, old) for old in asked
        ):
            probe = PUSH_BACK[intent]
            if any(_rephrases(probe, old) for old in asked):
                return Proposal(
                    action=Action.NEXT_QUESTION,
                    assessed=True,
                    gained=False,
                    nervous=nervous,
                    **talk | {"bridge": talk["bridge"] or MOVING_ON},
                )
        return Proposal(
            action=Action.PROBE,
            probe=probe,
            assessed=True,
            gained=False,
            nervous=nervous,
            **talk,
        )
    if intent != "answer":
        actions = {
            "repeat": Action.REPEAT,
            "unclear_audio": Action.REPEAT,
            "clarify": Action.REPEAT,
            "stop": Action.END,
        }
        rephrase = observation.rephrase.strip() if intent == "clarify" else ""
        rephrase = rephrase if _english(rephrase) and len(rephrase.split()) <= 35 else ""
        return Proposal(
            action=actions[intent],
            clarify=intent == "unclear_audio",
            rephrase=rephrase,
            nervous=nervous,
            **talk,
        )

    points = expectation_points(question.expectation)
    findings = {}
    used = set()
    conflicts = set()
    for item in observation.findings:
        if item.point in conflicts or not 1 <= item.point <= len(points):
            continue
        turn = _said_in(item.quote, item.turn, turns)
        if (
            turn
            and substantial(item.quote)
            and item.reason.strip()
            and not non_answer(item.quote)
            and (item.quote.strip() not in used or item.point in findings or len(item.quote.split()) > LONG_QUOTE)
        ):
            if item.point in findings and findings[item.point]["result"] != item.result:
                conflicts.add(item.point)
                findings.pop(item.point)
                continue
            used.add(item.quote.strip())
            findings[item.point] = item.model_dump() | {"turn": turn}

    probe = observation.probe.strip()
    complete = bool(points) and len(findings) == len(points) and all(f["result"] == "supported" for f in findings.values())
    grounded = _plain(observation.basis) and bool(turns) and _plain(observation.basis) in _plain(turns[-1].text)
    usable = 0 < len(probe.split()) <= 25 and _english(probe) and bool(grounded)
    if (complete and not observation.stretch) or not usable:
        probe = ""
    if any(_rephrases(probe, old) for old in asked):
        probe = ""
    action = Action.PROBE if probe else Action.NEXT_QUESTION
    return Proposal(
        action=action,
        probe=probe,
        findings=list(findings.values()),
        assessed=True,
        points=len(points),
        stretch=complete and observation.stretch,
        depth=observation.depth,
        gained=observation.gained,
        ack=_acknowledgement(observation.ack) if probe and len(observation.ack.split()) <= 10 else "",
        nervous=nervous,
        **talk,
    )


def familiarity_only(text: str) -> bool:
    """A bare claim of familiarity gives us a reason to ask for an example."""
    return bool(re.fullmatch(
        r"(?:(?:yes|yeah|yep|haan|ha|sure)[, ]+)?"
        r"(?:yes|yeah|yep|haan|i (?:know|understand)(?: it| that| this)?|"
        r"i(?:'m| am) familiar with (?:it|that|this)|(?:mujhe )?(?:aata|ata|pata) hai)",
        text.strip().rstrip(".!।").strip(), re.IGNORECASE,
    ))


def non_answer(text: str) -> bool:
    """A short 'idk' or 'it was easy' is never evidence of anything."""
    return familiarity_only(text) or (
        len(text.split()) <= SHORT_WORDS and bool(UNSURE.search(text) or BRUSH_OFF.search(text))
    )


def _checked_intent(intent: str, said: str) -> str:
    # Conflict resolution: a request to repeat/explain/clarify always beats "skip"/"अगला".
    if len(said.split()) <= 45:
        if HELP.search(said) and intent in ("skip", "unsure", "off_topic", "brush_off", "answer"):
            return "help"
        if CONFUSED.search(said) and intent in ("skip", "unsure", "off_topic", "brush_off"):
            return "clarify"
        if has_skip_conflict(said):
            return "help" if HELP.search(said) else ("clarify" if CONFUSED.search(said) else "repeat")
    if re.fullmatch(
        r"(?:about which|which (?:one|project|tool|example|do you want)|what do you mean)[?.! ]*",
        said.strip(), re.IGNORECASE,
    ):
        return "clarify"
    if intent in ("clarify", "help", "unclear_audio", "thinking", "stop", "skip"):
        return intent
    if len(said.split()) <= SHORT_WORDS:
        if UNSURE.search(said):
            return "unsure"
        if BRUSH_OFF.search(said):
            return "brush_off"
    # Without any request in it, "repeat" would replay the question at someone who answered it.
    if intent == "repeat" and not ASKS_AGAIN.search(said):
        return "answer"
    return intent


# Require the whole technical term, including suffixes like C++ and C#.
NEGATION = re.compile(
    r"(?:\b(?:no|not|never|without|nahi|nahin)|n't|n’t|नहीं)(?:\s+(?!(?:but|because|so)\b)\w+){0,3}\s*$",
    re.IGNORECASE,
)


def matches_quote(quote: str, text: str) -> bool:
    """Reject clipped terms and quotes that omit nearby negation. Ask for more context."""
    if not quote.strip() or quote not in text:
        return False
    pattern = r"(?<![\w+#])" + re.escape(quote.strip()) + r"(?![\w+#])"
    for match in re.finditer(pattern, text):
        before = text[:match.start()]
        after = text[match.end():]
        if NEGATION.search(before) or re.match(r"\s+(?:nahi\b|nahin\b|नहीं)", after, re.IGNORECASE):
            continue
        return True
    return False


def _said_in(quote: str, cited: int, turns: list[Turn]) -> int | None:
    """The one-based candidate turn holding the quote. Latest mention wins on a tie/miscount."""
    said = [
        index
        for index, turn in enumerate(turns, 1)
        if turn.speaker == "candidate" and matches_quote(quote, turn.text)
    ]
    if not said:
        return None
    return cited if cited in said else said[-1]


def _rephrases(probe: str, asked: str) -> bool:
    """Whether half the meaningful words of the shorter question are in the other one."""
    if probe.strip() and _plain(probe) == _plain(asked):
        return True
    new, old = (set(_plain(text).split()) - FILLER_WORDS for text in (probe, asked))
    shared = len(new & old)
    return shared >= 4 and shared * 2 >= min(len(new), len(old))


def _asked(question: Question, turns: list[Turn]) -> list[str]:
    return [
        question.text,
        *(part for turn in turns if turn.speaker == "interviewer" for part in re.findall(r"[^.?!]*\?", turn.text)),
    ]


def _spoken(text: str, words: int, *, require_question: bool = False) -> str:
    """Keep short, plain English lines written to be spoken aloud."""
    line = " ".join(text.split())
    if not line or len(line.split()) > words or not _english(line):
        return ""
    if require_question and "?" not in line:
        return ""
    return line


def _acknowledgement(text: str) -> str:
    """Keep warm natural openers; drop bare labels like 'role assigned' or first-person leaks."""
    ack = " ".join(text.split())
    if len(ack.split()) > 22 or not _english(ack):
        return ""
    return ack if is_usable_lead(ack) else ""


def _english(text: str) -> bool:
    latin = all(ord(char) < 0x250 for char in text if char.isalpha())
    return latin and not ROMANISED_HINDI.search(text)


def substantial(quote: str) -> bool:
    return any(word not in EMPTY_WORDS for word in _plain(quote).split())


def expectation_points(expectation: str) -> list[str]:
    return [point.strip() for point in expectation.splitlines() if point.strip()]


def _plain(text: str) -> str:
    """Speech recognition varies case and punctuation, which should not decide whether to follow up."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.casefold()).split())
