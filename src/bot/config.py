"""Configuration module using pydantic-settings.

Reads all required settings from environment variables (or .env file).
Missing required variables cause a ValidationError at import / Settings() time,
preventing the server from starting with incomplete configuration.
"""
import functools

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings validated from environment variables."""

    # Required — no defaults; missing values raise ValidationError at startup
    telegram_bot_token: str
    routing_config_path: str
    webhook_secret: str

    # Optional with sensible defaults
    host: str = "0.0.0.0"
    port: int = 8080

    # Optional LLM integration settings
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-nano"
    openai_base_url: str = "https://api.openai.com/v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


@functools.lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Uses lru_cache so the env is only parsed once per process.
    Call get_settings.cache_clear() in tests to force re-evaluation.
    """
    return Settings()
