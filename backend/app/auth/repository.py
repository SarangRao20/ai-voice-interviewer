"""Account and sign-in queries."""

import asyncpg


async def create_user(pool: asyncpg.Pool, email: str, name: str, password_hash: str) -> int | None:
    """Return the new user's id, or None if the email is taken."""
    return await pool.fetchval(
        "INSERT INTO users (email, name, password_hash) VALUES ($1, $2, $3) "
        "ON CONFLICT (email) DO NOTHING RETURNING id",
        email,
        name,
        password_hash,
    )


async def find_user(pool: asyncpg.Pool, email: str) -> asyncpg.Record | None:
    return await pool.fetchrow("SELECT id, name, password_hash FROM users WHERE email = $1", email)


async def record_auth_event(
    pool: asyncpg.Pool, email: str, kind: str, succeeded: bool, user_agent: str
) -> None:
    await pool.execute(
        "INSERT INTO auth_events (email, kind, succeeded, user_agent) VALUES ($1, $2, $3, $4)",
        email,
        kind,
        succeeded,
        user_agent[:300],
    )
