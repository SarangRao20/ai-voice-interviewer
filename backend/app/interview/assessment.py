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
    ack: str = Field(default="", description="At most 12 words reflecting what they said. No praise, no verdict.")
    rephrase: str = Field(default="", description="For clarify: the current question in simpler words.")
    findings: list[Finding]
    probe: str = Field(default="", description="One neutral question clarifying a missing detail.")
    basis: str = Field(
        default="", description="Exact words in the latest candidate answer motivating the probe."
    )


# Used when the model gives no follow-up of its own for a non-answer.
PUSH_BACK = {
    "brush_off": "Then walk me through it. What is one concrete thing you did, and why?",
    "unsure": "That's okay. Which part of it do you know, even roughly?",
}


def interpret(observation: Observation, question: Question, turns: list[Turn]) -> Proposal:
    intent = observation.intent
    nervous = observation.mood == "nervous"
    if intent in PUSH_BACK:
        # Nothing to score, but worth one push. Zero coverage stops a second one.
        probe = observation.probe.strip()
        if not 0 < len(probe.split()) <= 25:
            probe = PUSH_BACK[intent]
        return Proposal(action=Action.PROBE, probe=probe, assessed=True, coverage=0, nervous=nervous)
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
        return Proposal(
            action=actions[intent], clarify=intent == "unclear_audio", rephrase=rephrase, nervous=nervous
        )

    points = question.expectation.splitlines()
    findings = {}
    for item in observation.findings:
        if not (1 <= item.point <= len(points) and 1 <= item.turn <= len(turns)):
            continue
        source = turns[item.turn - 1]
        if (
            source.speaker == "candidate"
            and item.quote.strip()
            and item.quote in source.text
            and item.reason.strip()
        ):
            findings[item.point] = item.model_dump()

    complete = len(findings) == len(points) and all(f["result"] == "supported" for f in findings.values())
    probe = observation.probe.strip()
    grounded = _plain(observation.basis) and _plain(observation.basis) in _plain(turns[-1].text)
    action = Action.PROBE if grounded and 0 < len(probe.split()) <= 25 else Action.NEXT_QUESTION
    shown = sum({"supported": 1, "partial": 0.5}.get(f["result"], 0) for f in findings.values())
    ack = " ".join(observation.ack.split())
    return Proposal(
        action=action,
        probe=probe,
        findings=list(findings.values()),
        assessed=True,
        complete=complete,
        coverage=shown / len(points) if points else None,
        # A long or questioning "acknowledgement" would compete with the next question.
        ack=ack if ack and len(ack.split()) <= 15 and "?" not in ack else "",
        nervous=nervous,
    )


def _plain(text: str) -> str:
    """Speech recognition varies case and punctuation, which should not decide whether to follow up."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.casefold()).split())
