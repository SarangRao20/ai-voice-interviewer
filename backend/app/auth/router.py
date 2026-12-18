from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, StringConstraints

from app.auth import repository, sessions
from app.auth.dependencies import CurrentUser
from app.config import settings

COOKIE = "session"
router = APIRouter(prefix="/api/auth")
hasher = PasswordHasher()
# Verified against when the email is unknown, so both failures take the same time.
DUMMY_HASH = hasher.hash("no such user")

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]


class Credentials(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def _matches(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


async def _sign_in(request: Request, response: Response, user: dict) -> dict:
    token = await sessions.create(request.app.state.redis, user, settings.session_seconds)
    response.set_cookie(
        COOKIE,
        token,
        max_age=settings.session_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return user


async def _limit(request: Request, email: str) -> None:
    allowed = await sessions.allow_attempt(
        request.app.state.redis, email, settings.login_attempts_per_window, settings.login_window_seconds
    )
    if not allowed:
        raise HTTPException(429, "Too many attempts. Wait 15 minutes, then try again.")


@router.post("/register", status_code=201)
async def register(body: Registration, request: Request, response: Response):
    await _limit(request, body.email)
    pool = request.app.state.pool
    password_hash = await run_in_threadpool(hasher.hash, body.password)
    user_id = await repository.create_user(pool, body.email, body.name, password_hash)
    await repository.record_auth_event(
        pool, body.email, "register", user_id is not None, request.headers.get("user-agent", "")
    )
    if user_id is None:
        raise HTTPException(409, "That email already has an account. Sign in instead.")
    return await _sign_in(request, response, {"id": user_id, "name": body.name, "email": body.email})


@router.post("/login")
async def login(body: Credentials, request: Request, response: Response):
    await _limit(request, body.email)
    pool = request.app.state.pool
    user = await repository.find_user(pool, body.email)
    matches = await run_in_threadpool(_matches, user["password_hash"] if user else DUMMY_HASH, body.password)
    succeeded = user is not None and matches
    await repository.record_auth_event(
        pool, body.email, "login", succeeded, request.headers.get("user-agent", "")
    )
    if not succeeded:
        raise HTTPException(401, "Email or password is incorrect.")
    return await _sign_in(request, response, {"id": user["id"], "name": user["name"], "email": body.email})


@router.get("/me")
async def me(user: CurrentUser):
    return user


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, session: Annotated[str | None, Cookie()] = None):
    if session:
        await sessions.delete(request.app.state.redis, session)
    response.delete_cookie(COOKIE)
