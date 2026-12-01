"""Configuration for the FastAPI backend."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

_DEFAULT_DB_PATH = (BASE_DIR / "data" / "app.db").as_posix()


def _resolve_database_url() -> str:
    raw = os.getenv("DATABASE_URL")
    if not raw:
        return f"sqlite:///{_DEFAULT_DB_PATH}"
    # Normalize relative sqlite paths like sqlite:///./data/app.db against backend/
    if raw.startswith("sqlite:///./"):
        rel = raw.removeprefix("sqlite:///./")
        return f"sqlite:///{(BASE_DIR / rel).as_posix()}"
    return raw


class Settings:
    PROJECT_NAME = "Personalized Movie Recommendation"
    API_V1_STR = "/api/v1"
    SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key")
    ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day
    DATABASE_URL = _resolve_database_url()
    TMDB_API_KEY = os.getenv("TMDB_API_KEY", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")


settings = Settings()
