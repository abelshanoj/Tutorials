from pydantic import BaseModel, EmailStr, field_validator
from typing import Literal
import uuid


# ── Dynamic Client Registration (RFC 7591) ────────────────────────────────────

class ClientRegistrationRequest(BaseModel):
    client_name: str
    redirect_uris: list[str]
    grant_types: list[str] = ["authorization_code"]
    response_types: list[str] = ["code"]
    scope: str = "profile email"
    token_endpoint_auth_method: str = "none"  # public client by default


class ClientRegistrationResponse(BaseModel):
    client_id: str
    client_name: str
    redirect_uris: list[str]
    grant_types: list[str]
    response_types: list[str]
    scope: str
    token_endpoint_auth_method: str


# ── Token endpoint ────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    refresh_token: str | None = None
    scope: str | None = None


class TokenErrorResponse(BaseModel):
    error: str
    error_description: str | None = None


# ── Auth / Login ──────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    session_id: str  # the pending auth code session


class LoginResponse(BaseModel):
    ok: bool
    redirect_to: str  # frontend redirects here after successful login


class ConsentRequest(BaseModel):
    session_id: str
    approved: bool


# ── User ──────────────────────────────────────────────────────────────────────

class UserCreateRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    is_active: bool
    email_verified: bool

    model_config = {"from_attributes": True}


# ── JWKS ──────────────────────────────────────────────────────────────────────

class JWK(BaseModel):
    kty: str
    use: str
    kid: str
    n: str
    e: str
    alg: str


class JWKSResponse(BaseModel):
    keys: list[JWK]


# ── Discovery ─────────────────────────────────────────────────────────────────

class ProtectedResourceMetadata(BaseModel):
    resource: str
    authorization_servers: list[str]
    bearer_methods_supported: list[str] = ["header"]
    resource_documentation: str | None = None


class AuthorizationServerMetadata(BaseModel):
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    registration_endpoint: str
    response_types_supported: list[str] = ["code"]
    grant_types_supported: list[str] = ["authorization_code", "refresh_token"]
    code_challenge_methods_supported: list[str] = ["S256"]
    token_endpoint_auth_methods_supported: list[str] = ["none", "client_secret_post"]
    scopes_supported: list[str] = ["openid", "profile", "email"]
