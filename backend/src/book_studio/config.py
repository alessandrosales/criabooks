"""Process-wide settings, read from the environment (prefix ``BOOK_STUDIO_``)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BOOK_STUDIO_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./var/book_studio.db"
    blob_root: Path = Path("./var/blobs")
    api_host: str = "127.0.0.1"
    api_port: int = 8001
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    # Apply pending migrations when the API or the worker starts (local mode).
    auto_migrate: bool = True
    max_upload_bytes: int = 25 * 1024 * 1024
    # A whole book exported as .zip, with every image revision and exported PDF.
    max_archive_bytes: int = 2 * 1024 * 1024 * 1024
    sse_poll_seconds: float = 0.3
    # Personal-only provider that reuses a ChatGPT plan login (ADR-0016).
    enable_codex_provider: bool = True
    # AI judge of generated images: redraw an image up to N times when it has visible defects
    # (twisted limbs, wrong outfit, stray text). 0 turns it off. Each retry costs one more image.
    image_judge_retries: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()
