# FastAPI Identity Provider — Phase 1

A self-hosted OAuth 2.0 Authorization Server built with FastAPI.
Implements RFC 6749 (OAuth 2.0), RFC 7636 (PKCE), RFC 7591 (Dynamic Client Registration),
RFC 8414 (Authorization Server Metadata), and RFC 9728 (Protected Resource Metadata).

---

## Quick start

### 1. Generate RSA keys
```bash
python scripts/generate_keys.py
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env — at minimum set a real SECRET_KEY and your IDP_DOMAIN
```

### 3. Start dependencies + server
```bash
docker compose up postgres redis -d
pip install -e .
uvicorn app.main:app --reload
```

### 4. Serve the login UI
```bash
# Any static file server works. Python's built-in:
cd login-ui && python -m http.server 5173
```

The IdP is now running at http://localhost:8000.
API docs: http://localhost:8000/docs

---

## Phase 1 endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/.well-known/oauth-protected-resource` | RFC 9728 — points clients to auth server |
| GET | `/.well-known/oauth-authorization-server` | RFC 8414 — full server metadata |
| GET | `/.well-known/jwks.json` | Public RSA keys for token validation |
| POST | `/oauth/register` | Dynamic client registration (RFC 7591) |
| GET | `/oauth/authorize` | Start OAuth flow (redirects to login UI) |
| POST | `/oauth/token` | Exchange code → JWT, or refresh token → JWT |
| POST | `/auth/login` | Validate credentials, create IdP session |
| POST | `/auth/consent` | User approves/denies, redirects with code |
| POST | `/auth/register` | Self-service user signup |
| POST | `/auth/logout` | Clear IdP session cookie |
| GET | `/auth/me` | Current user info (requires IdP session) |
| GET | `/health` | Liveness check |

---

## Integrating with your FastMCP server

Point `BearerAuthProvider` at this IdP instead of Stytch:

```python
from mcp.server.auth.provider import BearerAuthProvider

auth = BearerAuthProvider(
    jwks_uri="http://localhost:8000/.well-known/jwks.json",
    issuer="http://localhost:8000",
    algorithm="RS256",
    audience="http://localhost:8000",   # must match IDP_DOMAIN
)
```

That's it. No other changes needed in your MCP server.

## Integrating with any FastAPI project

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
import httpx, functools

bearer = HTTPBearer()

@functools.lru_cache
def get_jwks():
    r = httpx.get("http://localhost:8000/.well-known/jwks.json")
    return r.json()["keys"][0]  # grab first key; match by kid in production

async def require_auth(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        payload = jwt.decode(
            creds.credentials,
            get_jwks(),
            algorithms=["RS256"],
            audience="http://localhost:8000",
            issuer="http://localhost:8000",
        )
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.get("/protected")
async def protected(claims = Depends(require_auth)):
    return {"user_id": claims["sub"], "scope": claims.get("scope")}
```

---

## Project structure

```
fastapi-idp/
├── app/
│   ├── main.py            # FastAPI app + CORS + lifespan
│   ├── config.py          # Pydantic settings (reads .env)
│   ├── db.py              # Async SQLAlchemy engine + session
│   ├── redis_client.py    # Redis async connection
│   ├── models.py          # ORM: User, Application, AuthCode, UserSession
│   ├── schemas.py         # Pydantic request/response models
│   ├── routers/
│   │   ├── discovery.py   # /.well-known/* + JWKS
│   │   ├── oauth.py       # /oauth/register, /authorize, /token
│   │   └── auth.py        # /auth/login, /consent, /register, /logout, /me
│   └── services/
│       ├── token_service.py   # JWT sign/verify, JWKS builder
│       ├── user_service.py    # User CRUD + session management
│       ├── pkce_service.py    # PKCE verify + auth code management
│       └── refresh_service.py # Refresh tokens in Redis
├── login-ui/
│   └── index.html         # Single-file login + consent UI
├── scripts/
│   └── generate_keys.py   # One-time RSA key generation
├── keys/                  # Generated keys (gitignored)
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── .env.example
```

---

## What's coming in Phase 2

- Multi-application management (one IdP, many registered projects)
- Per-app scopes and consent tracking
- Admin API (`/admin/users`, `/admin/apps`, `/admin/sessions`)
- Token revocation (blacklist by `jti`)
- Rate limiting on `/auth/login`
- TOTP second factor (`pyotp`)
- Email magic links
