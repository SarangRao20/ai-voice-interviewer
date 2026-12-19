"""Candidate-facing endpoints. No account: the role's link token is the only key."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from app.interview import repository, resume
from app.roles.schemas import Email

router = APIRouter(prefix="/api/public/roles/{token}")


class PublicRole(BaseModel):
    """Only what a candidate may see: never the expectations behind the questions."""

    title: str
    duration_minutes: int
    question_count: int
    # Set only on an invite link.
    candidate_name: str | None = None
    used: bool | None = None


class Consent(BaseModel):
    candidate_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    # Recording may start only after an explicit yes, so anything else is rejected.
    consent: Literal[True]
    email: Email | None = None


class StartedInterview(BaseModel):
    interview_id: UUID


async def _role(request: Request, token: str):
    role = await repository.find_role(request.app.state.pool, token)
    if role is None:
        raise HTTPException(404, "This interview link is not valid. Ask the hiring team for a new one.")
    return role


@router.get("", response_model_exclude_none=True)
async def get_role(token: str, request: Request) -> PublicRole:
    role = await _role(request, token)
    invited = role["invite"] is not None
    if invited and role["expired"] and not role["used"]:
        raise HTTPException(410, "This invite has expired. Ask the hiring team for a new one.")
    return PublicRole(
        title=role["title"],
        duration_minutes=role["duration_minutes"],
        question_count=len(role["questions"]),
        candidate_name=role["candidate_name"],
        used=role["used"] if invited else None,
    )


@router.post("/interviews", status_code=201)
async def start_interview(token: str, body: Consent, request: Request) -> StartedInterview:
    role = await _role(request, token)
    pool = request.app.state.pool
    if role["invite"] is None:
        interview_id = await repository.create(pool, role["id"], body.candidate_name, body.email)
    else:
        interview_id = await repository.create_invited(pool, role["invite"], body.candidate_name)
    if interview_id is None:
        raise HTTPException(409, "This invite has expired or was already used. Ask the hiring team for a new one.")
    return StartedInterview(interview_id=interview_id)


@router.get("/interviews/{interview_id}")
async def resume_status(token: str, interview_id: UUID, request: Request):
    row = await request.app.state.pool.fetchrow(
        "SELECT i.status FROM interviews i JOIN roles r ON r.id=i.role_id WHERE i.id=$2 AND (r.token=$1 OR EXISTS (SELECT 1 FROM invites v WHERE v.token=$1 AND v.interview_id=i.id))",
        token,
        interview_id,
    )
    if not row:
        raise HTTPException(404, "Interview not found")
    return dict(row)


@router.post("/interviews/{interview_id}/resume")
async def add_resume(token: str, interview_id: UUID, request: Request):
    """The raw PDF as the request body. Accepted once, before the call starts."""
    role = await _role(request, token)
    pool = request.app.state.pool
    waiting = "SELECT 1 FROM interviews WHERE id=$1 AND role_id=$2 AND status='consented' AND questions IS NULL"
    if not await pool.fetchval(waiting, interview_id, role["id"]):
        raise HTTPException(409, "A resume can only be added once, before the interview starts.")
    pdf = bytearray()
    async for chunk in request.stream():
        pdf += chunk
        if len(pdf) > resume.MAX_BYTES:
            raise HTTPException(413, "The resume must be under 2 MB.")
    if not pdf.startswith(b"%PDF-"):
        raise HTTPException(415, "Attach the resume as a PDF.")
    written = await resume.questions_from_resume(
        bytes(pdf), role["title"], [q["text"] for q in role["questions"]]
    )
    if written:
        # Resume questions warm the candidate up; the role's own follow, the same for everyone.
        await pool.execute(
            "UPDATE interviews SET questions=$2 WHERE id=$1 AND status='consented'",
            interview_id,
            written + role["questions"],
        )
    return {"added": len(written)}
