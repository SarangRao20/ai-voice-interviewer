import json
from pathlib import Path

import asyncpg

SCHEMA = Path(__file__).with_name("schema.sql").read_text()


async def _register_codecs(connection: asyncpg.Connection) -> None:
    await connection.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")


async def connect(url: str) -> asyncpg.Pool:
    """Open the pool and apply the idempotent schema."""
    pool = await asyncpg.create_pool(url, min_size=1, max_size=10, init=_register_codecs)
    await pool.execute(SCHEMA)
    return pool
