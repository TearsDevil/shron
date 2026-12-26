from __future__ import annotations
import asyncio
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import redis.asyncio as aioredis
from app.core.config import settings
from app.core.campaign228 import namespace
redis_client: aioredis.Redis = aioredis.from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=0.5,
    socket_timeout=0.5,
    retry_on_timeout=False,
)
_LOCAL_LOCKS: dict[str, float] = {}
_LOCAL_GUARD = asyncio.Lock()
@asynccontextmanager
async def redis_lock(lock_name: str, ttl_ms: int = 5000) -> AsyncIterator[bool]:
    """
    Распределённая блокировка в Redis (для общего ларя, лавки Коробейника,
    осад и рейдов) с безопасным локальным fallback при недоступности Redis.
    """
    key = namespace(f"lock:{lock_name}")
    token = str(uuid.uuid4())
    acquired = False
    used_redis = False
    try:
        acquired = bool(await redis_client.set(key, token, nx=True, px=ttl_ms))
        used_redis = True
    except Exception:
        async with _LOCAL_GUARD:
            now = time.monotonic()
            exp = _LOCAL_LOCKS.get(key, 0.0)
            if now >= exp:
                _LOCAL_LOCKS[key] = now + (ttl_ms / 1000.0)
                acquired = True
    try:
        yield acquired
    finally:
        if acquired and used_redis:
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
        elif acquired:
            async with _LOCAL_GUARD:
                _LOCAL_LOCKS.pop(key, None)
