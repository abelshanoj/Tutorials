"""
Refresh tokens are stored in Redis (not the DB) for fast lookup and easy revocation.
Key pattern:  refresh:{token_hash}  →  JSON {user_id, client_id, scope, exp}
"""

import json
import secrets
import hashlib
import time
from redis.asyncio import Redis
from app.config import get_settings

settings = get_settings()


def _key(token: str) -> str:
    h = hashlib.sha256(token.encode()).hexdigest()
    return f"refresh:{h}"


async def create_refresh_token(
    redis: Redis,
    *,
    user_id: str,
    client_id: str,
    scope: str,
) -> str:
    token = secrets.token_urlsafe(48)
    payload = json.dumps({
        "user_id": user_id,
        "client_id": client_id,
        "scope": scope,
        "exp": int(time.time()) + settings.refresh_token_ttl,
    })
    await redis.setex(_key(token), settings.refresh_token_ttl, payload)
    return token


async def get_refresh_token(redis: Redis, token: str) -> dict | None:
    raw = await redis.get(_key(token))
    if raw is None:
        return None
    data = json.loads(raw)
    if data["exp"] < int(time.time()):
        await redis.delete(_key(token))
        return None
    return data


async def revoke_refresh_token(redis: Redis, token: str) -> None:
    await redis.delete(_key(token))


async def revoke_all_for_user(redis: Redis, user_id: str) -> None:
    """Best-effort: scan and delete all refresh tokens for a user.
    In production, maintain a set of token keys per user instead.
    """
    cursor = 0
    while True:
        cursor, keys = await redis.scan(cursor, match="refresh:*", count=100)
        for key in keys:
            raw = await redis.get(key)
            if raw:
                try:
                    data = json.loads(raw)
                    if data.get("user_id") == user_id:
                        await redis.delete(key)
                except Exception:
                    pass
        if cursor == 0:
            break
