"""The interview's vocabulary, shared by the engine, the agent and storage."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Action(StrEnum):
    PROBE = "probe"
    NEXT_QUESTION = "next_question"
    REPEAT = "repeat"
    WAIT = "wait"
    END = "end"


@dataclass(frozen=True, slots=True)
class Question:
    id: str
    text: str
    # What a complete answer covers. Drives probing during the call and scoring after it.
    expectation: str


@dataclass(frozen=True, slots=True)
class Script:
    """Everything fixed for a role, so every candidate gets the same core interview."""

    role: str
    questions: tuple[Question, ...]
    duration_seconds: int
    # Who is being interviewed. The profile is a short summary of their resume, empty without one.
    candidate: str = ""
    profile: str = ""


@dataclass(frozen=True, slots=True)
class Turn:
    speaker: Literal["interviewer", "candidate"]
    text: str


@dataclass(frozen=True, slots=True)
class Progress:
    """Where an interview stands. Small and serialisable, so it can be checkpointed every turn."""

    question_index: int = 0
    probes_used: int = 0
    repeats_used: int = 0
    last_asked: str = ""


class Proposal(BaseModel):
    """The agent's suggested next move. The engine decides whether it is allowed."""

    findings: list[dict] = Field(default_factory=list)
    assessed: bool = False
    # Every point shown, or how much was: the engine uses these to decide whether another follow-up helps.
    complete: bool = False
    coverage: float | None = None
    clarify: bool = False
    # A few words showing the answer was heard, and the same question in simpler words.
    ack: str = ""
    rephrase: str = ""
    # Changes only how the next line is said. It is never stored or shown to the recruiter.
    nervous: bool = False
    action: Action = Field(description="The next move.")
    probe: str = Field(
        default="",
        description="The follow-up question to speak. Required for probe, empty otherwise.",
    )


@dataclass(frozen=True, slots=True)
class Decision:
    action: Action
    say: str
    progress: Progress
    # True when the engine replaced the agent's proposal, kept for the audit trail.
    overridden: bool = False
    # Said just before `say`, in the same breath: an acknowledgement or a reassurance.
    lead: str = ""
