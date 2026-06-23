from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.db import get_db
from app.models import AuthCode
from app.schemas import LoginRequest, LoginResponse, ConsentRequest, UserResponse
from app.services import user_service
from app.services.pkce_service import get_auth_code
from urllib.parse import urlencode
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()

SESSION_COOKIE = "idp_session"
COOKIE_OPTS = dict(httponly=True, samesite="lax", secure=settings.idp_domain.startswith("https"))


# ── Login ─────────────────────────────────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Called by the login UI after the user submits email + password.
    Validates credentials, creates an IdP session cookie, and attaches
    the user to the pending auth code.
    """
    # Verify the pending auth code session exists
    auth_code = await _get_pending_code_by_session(db, body.session_id)
    if not auth_code:
        raise HTTPException(400, "Invalid or expired session_id")

    user = await user_service.authenticate_user(db, body.email, body.password)
    if not user:
        raise HTTPException(401, "Invalid email or password")

    # Attach user to auth code
    auth_code.user_id = user.id
    await db.flush()

    # Create IdP session
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    session = await user_service.create_session(db, user, user_agent=ua, ip_address=ip)

    response.set_cookie(SESSION_COOKIE, session.session_token, max_age=604800, **COOKIE_OPTS)

    # Tell the UI to redirect to the consent screen
    return LoginResponse(
        ok=True,
        redirect_to=f"{settings.login_ui_url}/consent?session_id={body.session_id}",
    )


# ── Consent ───────────────────────────────────────────────────────────────────

@router.post("/consent")
async def consent(
    body: ConsentRequest,
    db: AsyncSession = Depends(get_db),
    idp_session: str | None = Cookie(default=None),
):
    """
    Called by the consent UI after the user approves (or denies) the OAuth request.
    Redirects the browser back to the client's redirect_uri with either a code or error.
    """
    if not idp_session:
        raise HTTPException(401, "Not logged in")

    session = await user_service.get_session(db, idp_session)
    if not session:
        raise HTTPException(401, "Session expired — please log in again")

    auth_code = await _get_pending_code_by_session(db, body.session_id)
    if not auth_code:
        raise HTTPException(400, "Invalid or expired session_id")

    # Security: make sure the session user matches the auth code user
    if auth_code.user_id != session.user_id:
        raise HTTPException(403, "Session user does not match auth code")

    base_redirect = auth_code.redirect_uri

    if not body.approved:
        params = urlencode({"error": "access_denied", "state": auth_code.state})
        return RedirectResponse(f"{base_redirect}?{params}", status_code=302)

    params = urlencode({"code": auth_code.code, "state": auth_code.state})
    return RedirectResponse(f"{base_redirect}?{params}", status_code=302)


# ── Register (self-service user signup) ───────────────────────────────────────

@router.post("/register", response_model=UserResponse, status_code=201)
async def register_user(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new user account. Redirected to from login UI's "sign up" link.
    """
    existing = await user_service.get_user_by_email(db, body.email)
    if existing:
        raise HTTPException(400, "Email already registered")

    # Validate body.session_id still exists so registration stays in-flow
    auth_code = await _get_pending_code_by_session(db, body.session_id)
    if not auth_code:
        raise HTTPException(400, "Invalid or expired session_id")

    user = await user_service.create_user(db, body.email, body.password)
    return UserResponse.model_validate(user)


# ── Logout ────────────────────────────────────────────────────────────────────

@router.post("/logout")
async def logout(
    response: Response,
    db: AsyncSession = Depends(get_db),
    idp_session: str | None = Cookie(default=None),
):
    if idp_session:
        await user_service.delete_session(db, idp_session)
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


# ── /me — current user info ───────────────────────────────────────────────────

@router.get("/me", response_model=UserResponse)
async def me(
    db: AsyncSession = Depends(get_db),
    idp_session: str | None = Cookie(default=None),
):
    if not idp_session:
        raise HTTPException(401, "Not authenticated")
    session = await user_service.get_session(db, idp_session)
    if not session:
        raise HTTPException(401, "Session expired")
    user = await user_service.get_user_by_id(db, session.user_id)
    if not user:
        raise HTTPException(404, "User not found")
    return UserResponse.model_validate(user)


# ── Helper ────────────────────────────────────────────────────────────────────

async def _get_pending_code_by_session(db: AsyncSession, session_id: str) -> AuthCode | None:
    result = await db.execute(
        select(AuthCode)
        .where(AuthCode.session_id == session_id)
        .where(AuthCode.used == False)
    )
    return result.scalar_one_or_none()
