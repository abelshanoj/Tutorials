from redis.asyncio import Redis, from_url
from app.config import get_settings
from typing import AsyncGenerator

settings = get_settings()

_redis: Redis | None = None


async def get_redis() -> AsyncGenerator[Redis, None]:
    global _redis
    if _redis is None:
        _redis = from_url(settings.redis_url, decode_responses=True)
    yield _redis


async def close_redis():
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None
