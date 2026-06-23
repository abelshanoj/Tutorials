from fastmcp import FastMCP
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware import Middleware
from starlette.requests import Request as StarletteRequest
from starlette.responses import JSONResponse
from fastmcp.server.auth.providers.jwt import JWTVerifier
from fastmcp.server.auth import RemoteAuthProvider
from fastmcp.server.dependencies import get_access_token, AccessToken
from database import NoteRepository
from jose import jwt
from pydantic import AnyHttpUrl
import os

load_dotenv()



# Create a JWT verifier
jwt_verifier = JWTVerifier(
    jwks_uri="http://localhost:8000/.well-known/jwks.json",
    issuer="http://localhost:8000",
    algorithm="RS256",
    audience="http://localhost:8000",
)

# Wrap it in RemoteAuthProvider
auth = RemoteAuthProvider(
    token_verifier=jwt_verifier,
    authorization_servers=[
        AnyHttpUrl("http://localhost:8000")   # Your auth provider's base URL
    ],
    base_url="https://fce7-202-141-47-117.ngrok-free.app"
)

mcp = FastMCP(name="Notes App", auth=auth)

@mcp.tool()
def get_my_notes() -> str:
    """Get all notes for a user"""
    access_token: AccessToken = get_access_token()
    user_id = jwt.get_unverified_claims(access_token.token)["sub"]

    notes = NoteRepository.get_notes_by_user(user_id)
    if not notes:
        return "no notes found"

    result = "Your notes:\n"
    for note in notes:
        result += f"{note.user_note_id}: {note.title}\n {note.content}\n"

    return result


@mcp.tool()
def add_note(content: str, title: str) -> str:
    """Add a note for a user"""
    access_token: AccessToken = get_access_token()
    user_id = jwt.get_unverified_claims(access_token.token)["sub"]

    note = NoteRepository.create_note(user_id, content, title)
    return f"added note: {note.content}"

@mcp.tool()
def search_notes(query: str, limit: int = 5) -> str:
    """Search notes using AI semantic search (meaning-based)"""
    access_token: AccessToken = get_access_token()
    user_id = jwt.get_unverified_claims(access_token.token)["sub"]

    results = NoteRepository.semantic_search(user_id, query, limit)

    if not results:
        return f"No notes found matching: '{query}'"

    output = f"🔍 Semantic Search Results for '{query}':\n\n"
    
    for note in results:
        sim_percent = int(note.similarity * 100)
        output += f"**Note #{note.user_note_id}** ({sim_percent}% relevant)\n"
        output += f"**Title:** {note.title or 'No Title'}\n"
        output += f"{note.content[:280]}{'...' if len(note.content) > 280 else ''}\n\n"

    return output

# @mcp.custom_route("/.well-known/oauth-protected-resource", methods=["GET", "OPTIONS"])
# def oauth_metadata(request: StarletteRequest) -> JSONResponse:
#     base_url = str(request.base_url).rstrip("/")

#     return JSONResponse(
#         {
#             "resource": base_url,
#             "authorization_servers": [os.getenv("STYTCH_DOMAIN")],
#             "scopes_supported": ["read", "write"],
#             "bearer_methods_supported": ["header", "body"]
#         }
#     )


if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8080,
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            )
        ]
    )