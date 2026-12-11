from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import uuid

import redis.asyncio as aioredis

from app.core.config import settings

redis_client: aioredis.Redis = aioredis.from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
)


@asynccontextmanager
async def redis_lock(lock_name: str, ttl_ms: int = 5000) -> AsyncIterator[bool]:
    key = f"lock:{lock_name}"
    token = str(uuid.uuid4())
    try:
        acquired = await redis_client.set(key, token, nx=True, px=ttl_ms)
    except Exception:
        yield True
        return
    try:
        yield bool(acquired)
    finally:
        if acquired:
            release_script = """
            if redis.call("get", KEYS[1]) == ARGV[1] then
                return redis.call("del", KEYS[1])
            else
                return 0
            end
            """
            try:
                await redis_client.eval(release_script, 1, key, token)
            except Exception:
                pass
