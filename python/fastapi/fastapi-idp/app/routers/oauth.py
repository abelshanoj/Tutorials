import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.config import get_settings
from app.db import get_db
from app.redis_client import get_redis
from app.models import Application
from app.schemas import ClientRegistrationRequest, ClientRegistrationResponse, TokenResponse
from app.services import pkce_service, user_service, refresh_service
from app.services.token_service import create_access_token
from argon2 import PasswordHasher

router = APIRouter(prefix="/oauth", tags=["OAuth"])
settings = get_settings()

_ph = PasswordHasher()

# ── Dynamic Client Registration (RFC 7591) ────────────────────────────────────

@router.post("/register", response_model=ClientRegistrationResponse, status_code=201)
async def register_client(
    body: ClientRegistrationRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Clients (Gemini CLI, etc.) call this to self-register.
    Returns a client_id they use for the entire auth flow.
    """
    client_id = secrets.token_urlsafe(16)
    is_public = body.token_endpoint_auth_method == "none"
    client_secret_hash = None
    raw_secret = None

    if not is_public:
        raw_secret = secrets.token_urlsafe(32)
        client_secret_hash = _ph.hash(raw_secret)

    requested_scopes = body.scope.split() if body.scope else ["profile", "email"]

    app = Application(
        client_id=client_id,
        client_secret_hash=client_secret_hash,
        client_name=body.client_name,
        redirect_uris=body.redirect_uris,
        allowed_scopes=requested_scopes,
        is_public=is_public,
    )
    db.add(app)
    await db.flush()

    response_data = ClientRegistrationResponse(
        client_id=client_id,
        client_name=body.client_name,
        redirect_uris=body.redirect_uris,
        grant_types=body.grant_types,
        response_types=body.response_types,
        scope=body.scope,
        token_endpoint_auth_method=body.token_endpoint_auth_method,
    )
    # Only include client_secret if this is a confidential client
    resp = response_data.model_dump()
    if raw_secret:
        resp["client_secret"] = raw_secret
    return JSONResponse(resp, status_code=201)


# ── Authorization endpoint ────────────────────────────────────────────────────

@router.get("/authorize")
async def authorize(
    response_type: str = Query(...),
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    code_challenge: str = Query(...),
    code_challenge_method: str = Query(default="S256"),
    scope: str = Query(default="profile email"),
    state: str = Query(default=""),
    db: AsyncSession = Depends(get_db),
):
    """
    Step 1: MCP client opens this URL in the user's browser.
    We validate the request, store the pending auth session, then
    redirect to the login UI.
    """
    # Validate client
    app = await pkce_service.get_application(db, client_id)
    if not app:
        raise HTTPException(400, "Unknown client_id")

    if response_type != "code":
        raise HTTPException(400, "Only response_type=code is supported")

    if code_challenge_method != "S256":
        raise HTTPException(400, "Only code_challenge_method=S256 is supported")

    if not pkce_service.validate_redirect_uri(app, redirect_uri):
        raise HTTPException(400, "redirect_uri not registered for this client")

    # Intersect requested scopes with what the app is allowed
    requested = set(scope.split())
    allowed = set(app.allowed_scopes)
    effective_scope = " ".join(requested & allowed) or "profile"

    # Generate a pending session_id that the login UI will carry
    session_id = secrets.token_urlsafe(24)

    auth_code = await pkce_service.create_auth_code(
        db,
        application=app,
        redirect_uri=redirect_uri,
        scope=effective_scope,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        state=state,
        session_id=session_id,
    )

    # Redirect browser to the hosted login UI
    params = urlencode({"session_id": session_id, "client_name": app.client_name, "scope": effective_scope})
    return RedirectResponse(f"{settings.login_ui_url}/login?{params}", status_code=302)


# ── Token endpoint ────────────────────────────────────────────────────────────

@router.post("/token", response_model=TokenResponse)
async def token(
    grant_type: str = Form(...),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    # authorization_code grant
    code: str | None = Form(default=None),
    code_verifier: str | None = Form(default=None),
    client_id: str | None = Form(default=None),
    redirect_uri: str | None = Form(default=None),
    # refresh_token grant
    refresh_token: str | None = Form(default=None),
):
    if grant_type == "authorization_code":
        return await _token_from_code(db, redis, code, code_verifier, client_id, redirect_uri)
    elif grant_type == "refresh_token":
        return await _token_from_refresh(db, redis, refresh_token, client_id)
    else:
        raise HTTPException(400, detail={"error": "unsupported_grant_type"})


async def _token_from_code(db, redis, code, code_verifier, client_id, redirect_uri):
    if not all([code, code_verifier, client_id, redirect_uri]):
        raise HTTPException(400, detail={"error": "invalid_request", "error_description": "Missing required parameters"})

    auth_code = await pkce_service.get_auth_code(db, code)
    if not auth_code:
        raise HTTPException(400, detail={"error": "invalid_grant", "error_description": "Code expired or already used"})

    app = await pkce_service.get_application(db, client_id)
    if not app or auth_code.application_id != app.id:
        raise HTTPException(400, detail={"error": "invalid_client"})

    if auth_code.redirect_uri != redirect_uri:
        raise HTTPException(400, detail={"error": "invalid_grant", "error_description": "redirect_uri mismatch"})

    if not pkce_service.verify_pkce(code_verifier, auth_code.code_challenge, auth_code.code_challenge_method):
        raise HTTPException(400, detail={"error": "invalid_grant", "error_description": "PKCE verification failed"})

    if auth_code.user_id is None:
        raise HTTPException(400, detail={"error": "invalid_grant", "error_description": "User has not authenticated"})

    await pkce_service.consume_auth_code(db, auth_code)

    # Mint access token — audience is the IdP itself (resource servers validate against issuer)
    # For per-project audiences, the client can pass resource= (RFC 8707); handle in Phase 2
    access_token = create_access_token(
        subject=str(auth_code.user_id),
        audience=settings.idp_domain,
        scope=auth_code.scope,
        ttl=app.access_token_ttl,
    )

    rt = await refresh_service.create_refresh_token(
        redis,
        user_id=str(auth_code.user_id),
        client_id=client_id,
        scope=auth_code.scope,
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=app.access_token_ttl,
        refresh_token=rt,
        scope=auth_code.scope,
    )


async def _token_from_refresh(db, redis, refresh_token, client_id):
    if not refresh_token or not client_id:
        raise HTTPException(400, detail={"error": "invalid_request"})

    data = await refresh_service.get_refresh_token(redis, refresh_token)
    if not data:
        raise HTTPException(400, detail={"error": "invalid_grant", "error_description": "Refresh token expired or revoked"})

    if data["client_id"] != client_id:
        raise HTTPException(400, detail={"error": "invalid_client"})

    app = await pkce_service.get_application(db, client_id)
    if not app:
        raise HTTPException(400, detail={"error": "invalid_client"})

    # Rotate refresh token (old one is consumed, new one issued)
    await refresh_service.revoke_refresh_token(redis, refresh_token)
    new_rt = await refresh_service.create_refresh_token(
        redis,
        user_id=data["user_id"],
        client_id=client_id,
        scope=data["scope"],
    )

    access_token = create_access_token(
        subject=data["user_id"],
        audience=settings.idp_domain,
        scope=data["scope"],
        ttl=app.access_token_ttl,
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=app.access_token_ttl,
        refresh_token=new_rt,
        scope=data["scope"],
    )
