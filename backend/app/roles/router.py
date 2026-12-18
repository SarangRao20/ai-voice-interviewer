from fastapi import APIRouter, Request

from app.auth.dependencies import CurrentUser
from app.roles import repository
from app.roles.schemas import RoleIn, RoleSummary

router = APIRouter(prefix="/api/roles")


@router.post("", status_code=201)
async def create_role(body: RoleIn, user: CurrentUser, request: Request) -> RoleSummary:
    return RoleSummary(**await repository.create(request.app.state.pool, user["id"], body))


@router.get("")
async def list_roles(user: CurrentUser, request: Request) -> list[RoleSummary]:
    return [RoleSummary(**row) for row in await repository.list_for_owner(request.app.state.pool, user["id"])]
