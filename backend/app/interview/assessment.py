"""Convert semantic observations into a verifiable assessment and a permitted next move."""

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
    intent: Literal["answer", "unclear_audio", "repeat", "skip", "stop"]
    findings: list[Finding]
    probe: str = Field(default="", description="One neutral question clarifying a missing detail.")
    basis: str = Field(
        default="", description="Exact words in the latest candidate answer motivating the probe."
    )


def interpret(observation: Observation, question: Question, turns: list[Turn]) -> Proposal:
    intent = observation.intent
    if intent != "answer":
        actions = {
            "repeat": Action.REPEAT,
            "unclear_audio": Action.REPEAT,
            "stop": Action.END,
            "skip": Action.NEXT_QUESTION,
        }
        return Proposal(action=actions[intent], clarify=intent == "unclear_audio")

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
    grounded = observation.basis.strip() and observation.basis in turns[-1].text
    action = (
        Action.PROBE if not complete and grounded and 0 < len(probe.split()) <= 25 else Action.NEXT_QUESTION
    )
    return Proposal(action=action, probe=probe, findings=list(findings.values()), assessed=True)
