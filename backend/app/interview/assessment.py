"""Convert semantic observations into a verifiable assessment and a permitted next move."""

import re
from typing import Literal

from pydantic import BaseModel, Field

from app.interview.domain import Action, Proposal, Question, Turn


class Finding(BaseModel):
    point: int = Field(description="One-based expectation number.")
    turn: int = Field(description="One-based turn number within this question.")
    quote: str
    result: Literal["supported", "partial", "incorrect"]
    reason: str


class Observation(BaseModel):
    intent: Literal["answer", "brush_off", "unsure", "unclear_audio", "repeat", "clarify", "thinking", "skip", "stop"]
    mood: Literal["calm", "nervous"] = "calm"
    ack: str = Field(default="", description="A short sentence picking up what they said. No praise, no verdict.")
    rephrase: str = Field(default="", description="For clarify: the current question in simpler words.")
    findings: list[Finding]
    gained: bool = Field(
        default=True,
        description="Whether the latest answer added correct or specific information not already given.",
    )
    probe: str = Field(default="", description="One neutral question clarifying a missing detail.")
    basis: str = Field(
        default="", description="Exact words in the latest candidate answer motivating the probe."
    )


# Used when the model gives no follow-up of its own for a non-answer.
PUSH_BACK = {
    "brush_off": "Then walk me through it. What is one concrete thing you did, and why?",
    "unsure": "That's okay. Which part of it do you know, even roughly?",
}


# Used when a follow-up comes back in another language: the interviewer only speaks English.
PLAIN_PROBE = "Can you walk me through one real example of that from your project?"
# Unambiguous Hindi written in Latin letters. Devanagari and other scripts are caught by code point.
ROMANISED_HINDI = re.compile(
    r"\b(aap|aapne|kya|kyun|kaise|hai|hain|nahi|nahin|mein|tha|thi|karo|karte|kiya|matlab|thoda|batao|bataiye)\b",
    re.IGNORECASE,
)
# Left out when comparing two questions: they say nothing about what is being asked.
FILLER_WORDS = frozenset(["a", "an", "and", "are", "be", "can", "could", "did", "do", "does", "for", "from", "have", "how", "if", "in", "is", "it", "of", "on", "or", "s", "that", "the", "their", "them", "then", "they", "this", "to", "was", "what", "when", "where", "which", "while", "why", "will", "with", "would", "you", "your"])
# A quote shorter than this shows nothing: "the" must not support an expected point.
MIN_QUOTE_WORDS = 2
MIN_QUOTE_CHARS = 8
LONG_QUOTE = 8


def interpret(
    observation: Observation, question: Question, turns: list[Turn], introducing: bool = False
) -> Proposal:
    intent = _checked_intent(observation.intent, turns[-1].text if turns else "")
    nervous = observation.mood == "nervous"
    if introducing and intent in ("answer", "brush_off", "unsure", "skip"):
        return Proposal(action=Action.NEXT_QUESTION, ack=_acknowledgement(observation.ack), nervous=nervous)
    if intent in PUSH_BACK:
        # Nothing to score, but worth a push. The engine stops after a second empty answer.
        probe = observation.probe.strip()
        if not (0 < len(probe.split()) <= 25 and _english(probe)):
            probe = PUSH_BACK[intent]
        return Proposal(action=Action.PROBE, probe=probe, assessed=True, gained=False, nervous=nervous)
    if intent != "answer":
        actions = {
            "repeat": Action.REPEAT,
            "unclear_audio": Action.REPEAT,
            "clarify": Action.REPEAT,
            "thinking": Action.WAIT,
            "stop": Action.END,
            "skip": Action.NEXT_QUESTION,
        }
        rephrase = observation.rephrase.strip() if intent == "clarify" else ""
        rephrase = rephrase if _english(rephrase) else ""
        return Proposal(
            action=actions[intent], clarify=intent == "unclear_audio", rephrase=rephrase, nervous=nervous
        )

    points = question.expectation.splitlines()
    findings = {}
    used = set()
    for item in observation.findings:
        if not 1 <= item.point <= len(points):
            continue
        turn = _said_in(item.quote, item.turn, turns)
        if (
            turn
            and substantial(item.quote)
            and item.reason.strip()
            and not non_answer(item.quote)
            # A short quote cannot show two different points; a long sentence may well cover both.
            and (item.quote.strip() not in used or item.point in findings or len(item.quote.split()) > LONG_QUOTE)
        ):
            used.add(item.quote.strip())
            findings[item.point] = item.model_dump() | {"turn": turn}

    probe = observation.probe.strip()
    complete = len(findings) == len(points) and all(f["result"] == "supported" for f in findings.values())
    grounded = _plain(observation.basis) and _plain(observation.basis) in _plain(turns[-1].text)
    usable = 0 < len(probe.split()) <= 25 and _english(probe) and (grounded or "you" in probe.casefold())
    if not usable:
        # Something is still open and the model gave nothing to ask: ask for more, plainly.
        probe = "" if complete else PLAIN_PROBE
    # The same question in other words has had its answer: move on. Only earlier questions are compared,
    # not the sentences leading into them, which repeat the candidate's own words.
    asked = [part for turn in turns if turn.speaker == "interviewer" for part in re.findall(r"[^.?!]*\?", turn.text)]
    if any(_rephrases(probe, question) for question in asked):
        probe = ""
    action = Action.PROBE if probe else Action.NEXT_QUESTION
    return Proposal(
        action=action,
        probe=probe,
        findings=list(findings.values()),
        assessed=True,
        points=len(points),
        gained=observation.gained,
        ack=_acknowledgement(observation.ack),
        nervous=nervous,
    )


# Short replies whose meaning is not in doubt, checked in code because the model can misread them.
BRUSH_OFF = re.compile(r"\b(really|very|so|too|pretty) easy\b|\bit was easy\b|\bwhatever\b|\bnothing much\b", re.IGNORECASE)
UNSURE = re.compile(r"\bidk\b|\bi (do not|don't) know\b|\bno idea\b|\bpata nahi\b|पता नहीं", re.IGNORECASE)
ASKS_AGAIN = re.compile(r"repeat|again|say that|the question|pardon|sorry|huh|what\?|hear|sunai|phir|dobara|फिर|दोबारा", re.IGNORECASE)
SHORT_WORDS = 10


def non_answer(text: str) -> bool:
    """A short "idk" or "it was easy" is never evidence of anything."""
    return len(text.split()) <= SHORT_WORDS and bool(UNSURE.search(text) or BRUSH_OFF.search(text))


def _checked_intent(intent: str, said: str) -> str:
    if len(said.split()) <= SHORT_WORDS:
        if UNSURE.search(said):
            return "unsure"
        if BRUSH_OFF.search(said):
            return "brush_off"
    # Without any request in it, "repeat" would replay the question at someone who answered it.
    if intent == "repeat" and not ASKS_AGAIN.search(said):
        return "answer"
    return intent


def _said_in(quote: str, cited: int, turns: list[Turn]) -> int | None:
    """The one-based candidate turn holding the quote. The model often miscounts turns, so its number only
    breaks a tie; otherwise the latest mention wins."""
    said = [
        index
        for index, turn in enumerate(turns, 1)
        if turn.speaker == "candidate" and quote.strip() and quote in turn.text
    ]
    if not said:
        return None
    return cited if cited in said else said[-1]


def _rephrases(probe: str, asked: str) -> bool:
    """Whether half the meaningful words of the shorter question are in the other one."""
    new, old = (set(_plain(text).split()) - FILLER_WORDS for text in (probe, asked))
    shared = len(new & old)
    return shared >= 4 and shared * 2 >= min(len(new), len(old))


def _acknowledgement(text: str) -> str:
    """A long or questioning "acknowledgement" would compete with the next question."""
    ack = " ".join(text.split())
    if ack.startswith(("I ", "I'", "We ", "My ")):
        return ""  # speaking as the candidate
    return ack if len(ack.split()) <= 22 and "?" not in ack and _english(ack) else ""


def _english(text: str) -> bool:
    latin = all(ord(char) < 0x250 for char in text if char.isalpha())
    return latin and not ROMANISED_HINDI.search(text)


def substantial(quote: str) -> bool:
    quote = quote.strip()
    return len(quote) >= MIN_QUOTE_CHARS and len(quote.split()) >= MIN_QUOTE_WORDS


def _plain(text: str) -> str:
    """Speech recognition varies case and punctuation, which should not decide whether to follow up."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.casefold()).split())
