"""The interview's vocabulary, shared by the engine, the agent and storage."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Action(StrEnum):
    PROBE = "probe"
    # Explain what the question is after in plain words, without giving away the answer.
    EXPLAIN = "explain"
    # Reframe an unfamiliar question using a relatable scenario while keeping the rubric intact.
    REFRAME = "reframe"
    # Restart the intro/mic-check once when explicitly asked early in the call (clock keeps running).
    RESTART = "restart"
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
    """Where an interview stands. Small and serialisable, so it can be checkpointed every turn.

    All new fields carry defaults so checkpoints saved before this version load without error.
    """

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
    # Explanations and reframings given on this question.
    hints_used: int = 0
    reframes_used: int = 0
    # After the role's questions: unscored conversation about what the candidate knows best.
    exploring: bool = False
    explored: int = 0
    # Conversational memory persisted across turns and restarts. Excluded from structural equality so
    # older unit tests comparing question position stay intact.
    restarts_used: int = field(default=0, compare=False)
    strengths: list[str] = field(default_factory=list, compare=False)
    candidate_summary: str = field(default="", compare=False)
    unfamiliar_topics: list[str] = field(default_factory=list, compare=False)
    explored_topics: list[str] = field(default_factory=list, compare=False)
    empty_topics: int = field(default=0, compare=False)
    topic_gained: bool = field(default=False, compare=False)
    last_said: str = field(default="", compare=False)
    last_intents: list[str] = field(default_factory=list, compare=False)
    used_leads: list[str] = field(default_factory=list, compare=False)
    used_lines: list[str] = field(default_factory=list, compare=False)
    question_outcomes: dict[str, str] = field(default_factory=dict, compare=False)
    asked_as: dict[str, str] = field(default_factory=dict, compare=False)

    def next_question(self, index: int, asked: str) -> "Progress":
        """Move to a fresh question while carrying call-wide conversational memory forward."""
        return Progress(
            question_index=index,
            last_asked=asked,
            exploring=self.exploring,
            explored=self.explored,
            restarts_used=self.restarts_used,
            strengths=list(self.strengths),
            candidate_summary=self.candidate_summary,
            unfamiliar_topics=list(self.unfamiliar_topics),
            explored_topics=list(self.explored_topics),
            empty_topics=self.empty_topics,
            topic_gained=False,
            last_said=self.last_said,
            last_intents=list(self.last_intents),
            used_leads=list(self.used_leads),
            used_lines=list(self.used_lines),
            question_outcomes=dict(self.question_outcomes),
            asked_as=dict(self.asked_as),
        )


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
    reframed: bool = False
    depth: Literal["foundation", "application", "edge_case", "design"] = "application"
    # A few words showing the answer was heard, and the same question in simpler words.
    ack: str = ""
    rephrase: str = ""
    # Changes only how the next line is said. It is never stored or shown to the recruiter.
    nervous: bool = False
    # Natural lines written by the focused phase node.
    say: str = ""
    bridge: str = ""
    topic: str = ""
    strengths: list[str] = Field(default_factory=list)
    candidate_summary: str = ""
    # Recorded as lightweight turn audit metadata (never shown as a score).
    intent: str = ""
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
