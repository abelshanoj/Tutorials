from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    # ── Core ──────────────────────────────────────────────────────────────
    idp_domain: str = "http://localhost:8000"
    secret_key: str = "4a5d84ea6f76374008e48e82bba683fbb035293ace962b04ac9e1f1ae3449e8f"

    # ── Database ──────────────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://idp:idp@localhost:5432/idp"

    # ── Redis ─────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Keys (paths to PEM files) ─────────────────────────────────────────
    private_key_path: str = "keys/private.pem"
    public_key_path: str = "keys/public.pem"
    key_id: str = "idp-key-1"

    # ── Token lifetimes (seconds) ─────────────────────────────────────────
    access_token_ttl: int = 3600          # 1 hour
    refresh_token_ttl: int = 86400 * 30   # 30 days
    auth_code_ttl: int = 300              # 5 minutes

    # ── Login UI ─────────────────────────────────────────────────────────
    login_ui_url: str = "http://localhost:5173"  # Vite dev server; set to IdP domain in prod

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
