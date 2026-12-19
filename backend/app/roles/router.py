import secrets

from fastapi import APIRouter, HTTPException, Request

from app.auth.dependencies import CurrentUser
from app.config import settings
from app.roles import draft, mail, repository
from app.roles.schemas import DraftIn, Invite, InviteIn, QuestionIn, RoleIn, RoleSummary

router = APIRouter(prefix="/api/roles")


@router.post("", status_code=201)
async def create_role(body: RoleIn, user: CurrentUser, request: Request) -> RoleSummary:
    return RoleSummary(**await repository.create(request.app.state.pool, user["id"], body))


@router.post("/questions")
async def draft_questions(body: DraftIn, user: CurrentUser) -> list[QuestionIn]:
    questions = await draft.write_questions(body.title, body.description, body.duration_minutes)
    if not questions:
        raise HTTPException(502, "Questions could not be written just now. Try again, or type your own.")
    return [QuestionIn(**q) for q in questions]


@router.get("")
async def list_roles(user: CurrentUser, request: Request) -> list[RoleSummary]:
    return [RoleSummary(**row) for row in await repository.list_for_owner(request.app.state.pool, user["id"])]


@router.post("/{role_id}/invites", status_code=201)
async def invite(role_id: int, body: InviteIn, user: CurrentUser, request: Request) -> Invite:
    """Creates a single-use link for one candidate and mails it when this recruiter may send mail."""
    token = secrets.token_urlsafe(16)
    role = await repository.add_invite(request.app.state.pool, user["id"], role_id, token, body)
    if role is None:
        raise HTTPException(404, "Role not found")
    path = f"/interview/{token}"
    sent = mail.can_send(user["email"]) and await mail.send(
        mail.invite_message(
            body.email,
            body.candidate_name,
            role["title"],
            role["duration_minutes"],
            settings.app_url.rstrip("/") + path,
        )
    )
    return Invite(path=path, sent=sent)
