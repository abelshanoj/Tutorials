import hashlib
import base64
import secrets
from datetime import datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Application, AuthCode

settings = get_settings()


# ── PKCE ─────────────────────────────────────────────────────────────────────

def verify_pkce(code_verifier: str, code_challenge: str, method: str = "S256") -> bool:
    """Verify a PKCE code_verifier against the stored code_challenge."""
    if method != "S256":
        raise ValueError(f"Unsupported code_challenge_method: {method}")
    digest = hashlib.sha256(code_verifier.encode()).digest()
    computed = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return secrets.compare_digest(computed, code_challenge)


# ── Application (client) lookup ───────────────────────────────────────────────

async def get_application(db: AsyncSession, client_id: str) -> Application | None:
    result = await db.execute(
        select(Application).where(Application.client_id == client_id, Application.is_active == True)
    )
    return result.scalar_one_or_none()


def validate_redirect_uri(app: Application, redirect_uri: str) -> bool:
    """
    Check redirect_uri against the registered list.
    Supports a trailing wildcard on the port for CLI apps: 'http://localhost:*/callback'
    """
    for registered in app.redirect_uris:
        if "*" in registered:
            # simple wildcard: split on * and match prefix + suffix
            prefix, suffix = registered.split("*", 1)
            if redirect_uri.startswith(prefix) and redirect_uri.endswith(suffix):
                return True
        elif registered == redirect_uri:
            return True
    return False


# ── Auth Code ─────────────────────────────────────────────────────────────────

async def create_auth_code(
    db: AsyncSession,
    *,
    application: Application,
    redirect_uri: str,
    scope: str,
    code_challenge: str,
    code_challenge_method: str,
    state: str,
    session_id: str,   # pending until user logs in
) -> AuthCode:
    code = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.auth_code_ttl)

    auth_code = AuthCode(
        code=code,
        application_id=application.id,
        redirect_uri=redirect_uri,
        scope=scope,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        state=state,
        session_id=session_id,
        expires_at=expires_at,
    )
    db.add(auth_code)
    await db.flush()
    return auth_code


async def get_auth_code(db: AsyncSession, code: str) -> AuthCode | None:
    result = await db.execute(
        select(AuthCode)
        .where(AuthCode.code == code)
        .where(AuthCode.used == False)
        .where(AuthCode.expires_at > datetime.now(timezone.utc))
    )
    return result.scalar_one_or_none()


async def consume_auth_code(db: AsyncSession, auth_code: AuthCode) -> None:
    """Mark code as used so it cannot be replayed."""
    auth_code.used = True
    await db.flush()
