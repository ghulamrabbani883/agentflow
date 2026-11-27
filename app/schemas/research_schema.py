
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator


def validate_url(value: str) -> str:
    """Validate a URL and retain it as a regular string."""
    return str(HttpUrl(value))


class SearchPlan(BaseModel):
    """Search queries generated for a research topic."""

    queries: list[str] = Field(
        min_length=1,
        max_length=3,
        description="Up to three distinct web search queries.",
    )


class SourceReference(BaseModel):
    """A source retrieved through Tavily."""

    title: str
    url: str
    content: str
    relevance_score: float = Field(ge=0, le=1)

    @field_validator("url", mode="before")
    @classmethod
    def validate_source_url(cls, value):
        return validate_url(value)


class ResearchFinding(BaseModel):
    """An individual finding supported by retrieved evidence."""

    title: str
    description: str
    evidence: str

    source_urls: list[str] = Field(
        default_factory=list,
        description="URLs from the supplied research sources.",
    )

    importance: Literal["high", "medium", "low"]

    @field_validator("source_urls", mode="before")
    @classmethod
    def validate_source_urls(cls, values):
        return [validate_url(url) for url in values]


class ResearchReport(BaseModel):
    """Structured output produced by the Research Agent."""

    topic: str

    research_mode: Literal[
        "live_search",
        "knowledge_only_fallback",
    ]

    summary: str

    key_findings: list[ResearchFinding]

    important_observations: list[str]

    information_gaps: list[str]

    sources: list[SourceReference]

    search_queries: list[str]

    research_limitations: list[str] = Field(default_factory=list)
