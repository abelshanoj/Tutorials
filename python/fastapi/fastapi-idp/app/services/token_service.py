"""
Token service: RSA key loading, JWT sign/verify, JWKS endpoint data.
Keys are loaded once at startup from PEM files.  Generate them with:

    python -c "
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    open('keys/private.pem','wb').write(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()))
    open('keys/public.pem','wb').write(key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo))
    print('Keys written to keys/')
    "
"""

import time
import uuid
import base64
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey
from jose import jwt, jwk as jose_jwk
from jose.constants import ALGORITHMS

from app.config import get_settings

settings = get_settings()

# ── Key loading (module-level, once at import) ────────────────────────────────

def _load_keys() -> tuple[RSAPrivateKey, RSAPublicKey]:
    priv_path = Path(settings.private_key_path)
    pub_path = Path(settings.public_key_path)

    if not priv_path.exists() or not pub_path.exists():
        raise RuntimeError(
            "RSA key files not found. Generate them with:\n"
            "  python scripts/generate_keys.py\n"
            f"Expected: {priv_path} and {pub_path}"
        )

    private_key: RSAPrivateKey = serialization.load_pem_private_key(
        priv_path.read_bytes(), password=None
    )
    public_key: RSAPublicKey = serialization.load_pem_public_key(pub_path.read_bytes())
    return private_key, public_key


_PRIVATE_KEY, _PUBLIC_KEY = _load_keys()
_PRIVATE_PEM = _PRIVATE_KEY.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.TraditionalOpenSSL,
    serialization.NoEncryption(),
).decode()
_PUBLIC_PEM = _PUBLIC_KEY.public_bytes(
    serialization.Encoding.PEM,
    serialization.PublicFormat.SubjectPublicKeyInfo,
).decode()


# ── JWT signing ───────────────────────────────────────────────────────────────

def create_access_token(
    *,
    subject: str,           # user id (UUID string)
    audience: str,          # resource server URL
    scope: str = "",
    extra_claims: dict | None = None,
    ttl: int | None = None,
) -> str:
    now = int(time.time())
    lifetime = ttl or settings.access_token_ttl
    payload = {
        "iss": settings.idp_domain,
        "sub": subject,
        "aud": audience,
        "iat": now,
        "exp": now + lifetime,
        "jti": str(uuid.uuid4()),
        "scope": scope,
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(
        payload,
        _PRIVATE_PEM,
        algorithm=ALGORITHMS.RS256,
        headers={"kid": settings.key_id},
    )


def decode_access_token(token: str, audience: str) -> dict:
    """Verify and decode a JWT. Raises jose.JWTError on failure."""
    return jwt.decode(
        token,
        _PUBLIC_PEM,
        algorithms=[ALGORITHMS.RS256],
        audience=audience,
        issuer=settings.idp_domain,
    )


# ── JWKS ──────────────────────────────────────────────────────────────────────

def get_jwks() -> dict:
    """Return the public key set in JWKS format for the /.well-known/jwks.json endpoint."""
    pub_numbers = _PUBLIC_KEY.public_key().public_numbers() if hasattr(_PUBLIC_KEY, "public_key") else _PUBLIC_KEY.public_numbers()

    def _b64(n: int, length: int) -> str:
        return base64.urlsafe_b64encode(n.to_bytes(length, "big")).rstrip(b"=").decode()

    # RSA key size in bytes
    key_size_bytes = (_PUBLIC_KEY.key_size + 7) // 8

    return {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "alg": "RS256",
                "kid": settings.key_id,
                "n": _b64(pub_numbers.n, key_size_bytes),
                "e": _b64(pub_numbers.e, 3),
            }
        ]
    }
