"""Candidate-facing endpoints. No account: the role's link token is the only key."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from app.interview import repository

router = APIRouter(prefix="/api/public/roles/{token}")


class PublicRole(BaseModel):
    """Only what a candidate may see: never the expectations behind the questions."""

    title: str
    duration_minutes: int
    question_count: int


class Consent(BaseModel):
    candidate_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    # Recording may start only after an explicit yes, so anything else is rejected.
    consent: Literal[True]


class StartedInterview(BaseModel):
    interview_id: UUID


async def _role(request: Request, token: str):
    role = await repository.find_role(request.app.state.pool, token)
    if role is None:
        raise HTTPException(404, "This interview link is not valid. Ask the hiring team for a new one.")
    return role


@router.get("")
async def get_role(token: str, request: Request) -> PublicRole:
    role = await _role(request, token)
    return PublicRole(
        title=role["title"], duration_minutes=role["duration_minutes"], question_count=len(role["questions"])
    )


@router.post("/interviews", status_code=201)
async def start_interview(token: str, body: Consent, request: Request) -> StartedInterview:
    role = await _role(request, token)
    interview_id = await repository.create(request.app.state.pool, role["id"], body.candidate_name)
    return StartedInterview(interview_id=interview_id)


@router.get("/interviews/{interview_id}")
async def resume_status(token: str, interview_id: UUID, request: Request):
    row = await request.app.state.pool.fetchrow(
        "SELECT i.status FROM interviews i JOIN roles r ON r.id=i.role_id WHERE r.token=$1 AND i.id=$2",
        token,
        interview_id,
    )
    if not row:
        raise HTTPException(404, "Interview not found")
    return dict(row)
