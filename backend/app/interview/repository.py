from uuid import UUID

import asyncpg


async def find_role(pool: asyncpg.Pool, token: str) -> asyncpg.Record | None:
    return await pool.fetchrow(
        "SELECT id, title, duration_minutes, questions FROM roles WHERE token = $1", token
    )


async def create(pool: asyncpg.Pool, role_id: int, candidate_name: str) -> UUID:
    return await pool.fetchval(
        "INSERT INTO interviews (role_id, candidate_name) VALUES ($1, $2) RETURNING id",
        role_id,
        candidate_name,
    )


async def claim(pool: asyncpg.Pool, interview_id: UUID, connection_id: UUID):
    """A newer connection owns all subsequent writes, including completion."""
    return await pool.fetchrow(
        "UPDATE interviews i SET connection_id=$2, status='live', started_at=COALESCE(started_at, now()) "
        "FROM roles r WHERE i.id=$1 AND i.role_id=r.id AND i.status <> 'ended' "
        "RETURNING i.checkpoint, r.title, r.duration_minutes, r.questions, "
        "extract(epoch FROM now()-i.started_at)::float8 AS elapsed",
        interview_id,
        connection_id,
    )


async def save(pool, interview_id, connection_id, checkpoint):
    result = await pool.execute(
        "UPDATE interviews SET checkpoint=$3 WHERE id=$1 AND connection_id=$2 AND status='live'",
        interview_id,
        connection_id,
        checkpoint,
    )
    if result != "UPDATE 1":
        raise ConnectionError("Interview continued on another connection")


async def mark_ended(pool, interview_id, connection_id):
    return await pool.fetchval(
        "UPDATE interviews i SET status='ended', ended_at=COALESCE(i.ended_at, "
        "least(now(), i.started_at + r.duration_minutes * interval '1 minute')) "
        "FROM roles r WHERE i.role_id=r.id AND i.id=$1 AND i.connection_id=$2 RETURNING i.id",
        interview_id,
        connection_id,
    )
