# config/settings.py

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # ── Anthropic ──────────────────────────────────────
    anthropic_api_key: str = Field(
        default="",
        env="ANTHROPIC_API_KEY"
    )

    # ── OpenRouter ─────────────────────────────────────
    openrouter_api_key: str = Field(
        default="",
        env="OPENROUTER_API_KEY"
    )

    # ── Google Gemini ──────────────────────────────────
    google_api_key: str = Field(
        default="",
        env="GOOGLE_API_KEY"
    )

    # ── App ────────────────────────────────────────────
    app_name: str = Field(default="LegalMind-AI")
    app_env: str = Field(default="development")
    log_level: str = Field(default="DEBUG")

    # ── API Auth ───────────────────────────────────────
    api_secret_key: str = Field(..., env="API_SECRET_KEY")

    # ── Redis ──────────────────────────────────────────
    redis_url: str = Field(
        default="redis://localhost:6379",
        env="REDIS_URL"
    )
    redis_ttl: int = Field(
        default=86400,
        env="REDIS_TTL"
    )

    # ── Models — LLM Router config se aate hain ────────
    # Yahan sirf fallback values hain
    planner_model: str = "anthropic/claude-haiku-4-5-20251001"
    reasoning_model: str = "anthropic/claude-sonnet-4-6"

    # ── Agent Config ───────────────────────────────────
    max_tokens: int = 4096
    max_tool_iterations: int = 10

    # ── Features ───────────────────────────────────────
    enable_prompt_caching: bool = True
    enable_web_search: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Extra fields ignore karo — error mat do


# Singleton
settings = Settings()