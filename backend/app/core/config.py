from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env at the repository root regardless of working directory
ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Required — app fails fast at startup if missing
    DATABASE_URL: str

    # Optional defaults for local development
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    MAX_UPLOAD_SIZE_MB: int = 20


settings = Settings()
