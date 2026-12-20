"""The interview's vocabulary, shared by the engine, the agent and storage."""

from dataclasses import dataclass, field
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
    # Where on the resume it comes from: "experience" or "project". Empty for the role's own questions.
    section: str = ""
    claim: str = ""
    focus: str = ""


@dataclass(frozen=True, slots=True)
class Script:
    """Everything fixed for a role, so every candidate gets the same core interview."""

    role: str
    questions: tuple[Question, ...]
    duration_seconds: int
    # Who is being interviewed. The profile is a short summary of their resume, empty without one.
    candidate: str = ""
    profile: str = ""
    # Greet and ask for a short introduction, which is never scored, before the first question.
    warm_up: bool = True
    # What the candidate said before this question, in short, so a follow-up can connect to it.
    earlier: tuple[str, ...] = ()
    # Estimated time from asking a question to receiving the first answer.
    answer_seconds: float = 0
    resume_topic: str = ""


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
    introducing: bool = False
    wrapping_up: bool = False
    # Greeted, and waiting to hear that they are ready before asking for the introduction.
    awaiting_ready: bool = False
    # Answers in a row on this question that added nothing, and whether the harder what-if was asked.
    dry_answers: int = 0
    stretched: bool = False
    # Expected points with evidence so far on this question: point number to result.
    shown: dict[str, str] = field(default_factory=dict)


class Proposal(BaseModel):
    """The agent's suggested next move. The engine decides whether it is allowed."""

    findings: list[dict] = Field(default_factory=list)
    evaluation_pending: bool = False
    assessed: bool = False
    # How many points the question expects, so the engine can tell when all of them are shown.
    points: int = 0
    # Whether the latest answer added anything that was not already on record.
    gained: bool = True
    clarify: bool = False
    stretch: bool = False
    depth: Literal["foundation", "application", "edge_case", "design"] = "application"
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
