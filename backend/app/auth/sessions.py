"""Sessions and sign-in attempt counters, kept in Redis because they are read often and expire."""

import hashlib
import json
import secrets

from redis.asyncio import Redis


def _session_key(token: str) -> str:
    # Only a hash is stored, so a leaked Redis dump cannot be replayed as cookies.
    return f"session:{hashlib.sha256(token.encode()).hexdigest()}"


async def create(redis: Redis, user: dict, ttl: int) -> str:
    token = secrets.token_urlsafe(32)
    await redis.set(_session_key(token), json.dumps(user), ex=ttl)
    return token


async def read(redis: Redis, token: str) -> dict | None:
    stored = await redis.get(_session_key(token))
    return json.loads(stored) if stored else None


async def delete(redis: Redis, token: str) -> None:
    await redis.delete(_session_key(token))


async def allow_attempt(redis: Redis, email: str, limit: int, window: int) -> bool:
    key = f"attempts:{email}"
    async with redis.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        count, _ = await pipe.execute()
    return count <= limit
