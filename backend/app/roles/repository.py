import secrets

import asyncpg

from app.config import settings
from app.roles.schemas import InviteIn, RoleIn

SUMMARY = """
    SELECT r.id, r.token, r.title, r.duration_minutes, r.created_at,
           jsonb_array_length(r.questions) AS question_count,
           (SELECT count(*) FROM interviews i WHERE i.role_id = r.id) AS interview_count
    FROM roles r
"""


async def create(pool: asyncpg.Pool, owner_id: int, role: RoleIn) -> asyncpg.Record:
    questions = [
        {"id": f"q{index}", **question.model_dump()} for index, question in enumerate(role.questions, 1)
    ]
    role_id = await pool.fetchval(
        "INSERT INTO roles (owner_id, token, title, duration_minutes, questions) "
        "VALUES ($1, $2, $3, $4, $5) RETURNING id",
        owner_id,
        secrets.token_urlsafe(9),
        role.title,
        role.duration_minutes,
        questions,
    )
    return await pool.fetchrow(f"{SUMMARY} WHERE r.id = $1", role_id)


async def list_for_owner(pool: asyncpg.Pool, owner_id: int) -> list[asyncpg.Record]:
    return await pool.fetch(f"{SUMMARY} WHERE r.owner_id = $1 ORDER BY r.created_at DESC", owner_id)


async def add_invite(
    pool: asyncpg.Pool, owner_id: int, role_id: int, token: str, invite: InviteIn
) -> asyncpg.Record | None:
    """None when the role is not this recruiter's."""
    async with pool.acquire() as connection, connection.transaction():
        role = await connection.fetchrow(
            "SELECT title, duration_minutes FROM roles WHERE id = $1 AND owner_id = $2", role_id, owner_id
        )
        if role:
            await connection.execute(
                "INSERT INTO invites (token, role_id, candidate_name, email, expires_at) "
                "VALUES ($1, $2, $3, $4, now() + make_interval(days => $5))",
                token,
                role_id,
                invite.candidate_name,
                invite.email,
                settings.invite_days,
            )
    return role
