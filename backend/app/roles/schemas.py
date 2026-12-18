from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


def text(max_length: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


class QuestionIn(BaseModel):
    criterion: text(80) = Field(description="The skill this question assesses, shown on the review.")
    text: text(500)
    expectation: text(600) = Field(description="What a strong answer covers. Never shown to candidates.")


class RoleIn(BaseModel):
    title: text(120)
    duration_minutes: int = Field(ge=5, le=30)
    questions: list[QuestionIn] = Field(min_length=1, max_length=8)


class RoleSummary(BaseModel):
    id: int
    token: str
    title: str
    duration_minutes: int
    question_count: int
    interview_count: int
    created_at: datetime
