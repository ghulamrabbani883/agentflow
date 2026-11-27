
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "AgentFlow"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Gemini
    GEMINI_API_KEY: SecretStr | None = None
    GEMINI_MODEL: str = "gemini-4-hydrogen"
    RESEARCH_PLANNER_MODEL: str | None = None
    RESEARCH_SYNTHESIS_MODEL: str | None = None
    ANALYST_MODEL: str | None = None
    WRITER_MODEL: str | None = None
    REVIEWER_MODEL: str | None = None

    # Tavily
    TAVILY_API_KEY: SecretStr | None = None

    # Search configuration
    MAX_SEARCH_QUERIES: int = Field(
        default=3,
        ge=1,
        le=3,
    )

    SEARCH_RESULTS_PER_QUERY: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    ALLOW_KNOWLEDGE_ONLY_FALLBACK: bool = True

    # Agent execution
    MAX_REVISIONS: int = Field(default=2, ge=0, le=5)

    MAX_GRAPH_STEPS: int = Field(
        default=15,
        ge=1,
        le=50,
    )

    REQUEST_TIMEOUT_SECONDS: int = Field(
        default=60,
        ge=5,
        le=300,
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""
    return Settings()


settings = get_settings()
