from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import engine, Base
from app.redis_client import close_redis
from app.routers import discovery, oauth, auth

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (use Alembic for production migrations)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await close_redis()


app = FastAPI(
    title="FastAPI Identity Provider",
    description="Self-hosted OAuth 2.0 Authorization Server",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow the login UI origin to make requests with cookies
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.login_ui_url],
    allow_credentials=True,  # required for cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(discovery.router)
app.include_router(oauth.router)
app.include_router(auth.router)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "issuer": settings.idp_domain}
