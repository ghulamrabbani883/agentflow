
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ResearchRequest(BaseModel):
    topic: str = Field(
        min_length=1,
        max_length=500,
        description="Research topic to investigate.",
    )

    max_revisions: int | None = Field(
        default=None,
        ge=0,
        le=5,
        description="Maximum number of Writer revisions.",
    )

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Research topic cannot be empty.")

        return value


class ResearchResponse(BaseModel):
    topic: str

    workflow_status: Literal[
        "completed",
        "rejected",
        "failed",
        "running",
    ]

    revision_count: int

    agent_status: dict[str, str]

    research_report: dict[str, Any] | None = None
    analysis_report: dict[str, Any] | None = None
    writer_report: dict[str, Any] | None = None
    review_report: dict[str, Any] | None = None

    execution_history: list[dict[str, Any]] = Field(
        default_factory=list
    )

    errors: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    application: str
    environment: str
