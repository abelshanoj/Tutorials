from fastapi import APIRouter
from app.config import get_settings
from app.schemas import ProtectedResourceMetadata, AuthorizationServerMetadata
from app.services.token_service import get_jwks

router = APIRouter(tags=["Discovery"])
settings = get_settings()

D = settings.idp_domain


@router.get(
    "/.well-known/oauth-protected-resource",
    response_model=ProtectedResourceMetadata,
    summary="Protected Resource Metadata (RFC 9728)",
)
async def protected_resource_metadata():
    """
    Tells MCP clients (Gemini CLI, etc.) that this server is a protected resource
    and points them to the authorization server.
    """
    return ProtectedResourceMetadata(
        resource=D,
        authorization_servers=[D],
    )


@router.get(
    "/.well-known/oauth-authorization-server",
    response_model=AuthorizationServerMetadata,
    summary="Authorization Server Metadata (RFC 8414)",
)
async def authorization_server_metadata():
    """
    Full OAuth 2.0 authorization server metadata.
    Clients read this to discover all endpoint URLs and supported features.
    """
    return AuthorizationServerMetadata(
        issuer=D,
        authorization_endpoint=f"{D}/oauth/authorize",
        token_endpoint=f"{D}/oauth/token",
        jwks_uri=f"{D}/.well-known/jwks.json",
        registration_endpoint=f"{D}/oauth/register",
    )


@router.get(
    "/.well-known/jwks.json",
    summary="JSON Web Key Set",
)
async def jwks():
    """
    Public RSA key(s) used to sign JWTs.
    Resource servers (FastMCP, etc.) fetch this to validate access tokens locally.
    """
    return get_jwks()
