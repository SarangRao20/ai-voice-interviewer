from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request

from app.auth import sessions


async def current_user(request: Request, session: Annotated[str | None, Cookie()] = None) -> dict:
    user = await sessions.read(request.app.state.redis, session) if session else None
    if user is None:
        raise HTTPException(401, "Sign in to continue.")
    return user


CurrentUser = Annotated[dict, Depends(current_user)]
