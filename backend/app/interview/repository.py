from uuid import UUID

import asyncpg


async def find_role(pool: asyncpg.Pool, token: str) -> asyncpg.Record | None:
    """The role behind either its open link or one candidate's invite link."""
    return await pool.fetchrow(
        "SELECT r.id, r.title, r.duration_minutes, r.questions, i.token AS invite, i.candidate_name, "
        "i.expires_at <= now() AS expired, i.interview_id IS NOT NULL AS used "
        "FROM roles r LEFT JOIN invites i ON i.role_id = r.id AND i.token = $1 "
        "WHERE r.token = $1 OR i.token = $1",
        token,
    )


async def create(pool: asyncpg.Pool, role_id: int, candidate_name: str, email: str | None) -> UUID:
    return await pool.fetchval(
        "INSERT INTO interviews (role_id, candidate_name, candidate_email) VALUES ($1, $2, $3) RETURNING id",
        role_id,
        candidate_name,
        email,
    )


async def create_invited(pool: asyncpg.Pool, invite: str, candidate_name: str) -> UUID | None:
    """Uses up the invite. None when it has expired or already started an interview."""
    async with pool.acquire() as connection, connection.transaction():
        # The row lock makes a second, simultaneous start wait and then find the invite used.
        row = await connection.fetchrow(
            "SELECT role_id, email FROM invites WHERE token = $1 AND interview_id IS NULL "
            "AND expires_at > now() FOR UPDATE",
            invite,
        )
        if row is None:
            return None
        interview_id = await connection.fetchval(
            "INSERT INTO interviews (role_id, candidate_name, candidate_email) VALUES ($1, $2, $3) RETURNING id",
            row["role_id"],
            candidate_name,
            row["email"],
        )
        await connection.execute("UPDATE invites SET interview_id = $2 WHERE token = $1", invite, interview_id)
    return interview_id


async def claim(pool: asyncpg.Pool, interview_id: UUID, connection_id: UUID):
    """A newer connection owns all subsequent writes, including completion."""
    return await pool.fetchrow(
        "UPDATE interviews i SET connection_id=$2, status='live', started_at=COALESCE(started_at, now()) "
        "FROM roles r WHERE i.id=$1 AND i.role_id=r.id AND i.status <> 'ended' "
        "RETURNING i.checkpoint, i.candidate_name, i.profile, r.title, r.duration_minutes, COALESCE(i.questions, r.questions) AS questions, "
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
        "UPDATE interviews i SET status='ended', report_status='pending', report_due=now(), ended_at=COALESCE(i.ended_at, "
        "least(now(), i.started_at + r.duration_minutes * interval '1 minute')) "
        "FROM roles r WHERE i.role_id=r.id AND i.id=$1 AND i.connection_id=$2 AND i.status='live' RETURNING i.id",
        interview_id,
        connection_id,
    )
