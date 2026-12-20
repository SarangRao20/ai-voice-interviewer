from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


def text(max_length: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


class QuestionIn(BaseModel):
    criterion: text(80) = Field(description="The skill this question assesses, shown on the review.")
    text: text(500)
    expectation: text(600) = Field(description="What a strong answer covers. Never shown to candidates.")


DurationMinutes = Annotated[int, Field(ge=5, le=60)]


class RoleIn(BaseModel):
    title: text(120)
    duration_minutes: DurationMinutes
    questions: list[QuestionIn] = Field(min_length=1, max_length=8)


class DraftIn(BaseModel):
    title: text(120)
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ""
    duration_minutes: DurationMinutes


Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=200, pattern=r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$"
    ),
]


class InviteIn(BaseModel):
    candidate_name: text(80)
    email: Email


class Invite(BaseModel):
    path: str
    sent: bool


class RoleSummary(BaseModel):
    id: int
    token: str
    title: str
    duration_minutes: int
    question_count: int
    interview_count: int
    created_at: datetime
