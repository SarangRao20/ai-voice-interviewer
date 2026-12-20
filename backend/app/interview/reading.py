"""What an analysis says, and the check every rating in it has to pass."""

from typing import Literal

from pydantic import BaseModel

from app.interview.assessment import expectation_points, matches_quote, non_answer, substantial


class Answer(BaseModel):
    turn: str
    intent: str


class Finding(BaseModel):
    question: str
    point: int
    quote: str = ""
    result: Literal["supported", "partial", "incorrect", "unresolved"]
    reason: str


class Note(BaseModel):
    """Something the recruiter should check for themselves."""

    question: str
    note: str


class Reading(BaseModel):
    model: str | None = None
    summary: str
    answers: list[Answer]
    findings: list[Finding]
    notes: list[Note] = []


def points_of(question: dict) -> list[str]:
    return expectation_points(question["expectation"])


def source_turn(item: Finding, turns: list[dict]) -> dict | None:
    """The candidate turn holding the quote: the latest under its own question, else the latest anywhere."""
    said = [turn for turn in turns if turn["speaker"] == "candidate" and matches_quote(item.quote, turn["text"])]
    own = [turn for turn in said if turn["question"] == item.question]
    return (own or said or [None])[-1]


def rejection(item: Finding, questions: list[dict], turns: list[dict]) -> str | None:
    """Why this rating cannot be accepted, or None when it can."""
    points = {question["id"]: len(points_of(question)) for question in questions}
    if not 1 <= item.point <= points.get(item.question, 0):
        return "there is no such question or expected point"
    if not item.reason.strip():
        return "the reason is missing"
    if item.result == "unresolved":
        return None
    if not substantial(item.quote) or non_answer(item.quote):
        return "the quote is too short or says nothing"
    if not source_turn(item, turns):
        return "the quote is not word for word with complete context. Include the full term and any negation"
    return None
