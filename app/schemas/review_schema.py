
from typing import Literal

from pydantic import BaseModel, Field


class ReviewCriterion(BaseModel):
    name: Literal[
        "factual_accuracy",
        "evidence_quality",
        "citation_integrity",
        "completeness",
        "analytical_depth",
        "clarity_and_structure",
        "consistency",
    ]
    score: int = Field(ge=0, le=100)
    feedback: str


class ReviewIssue(BaseModel):
    title: str
    description: str
    severity: Literal["critical", "major", "minor"]
    affected_section: str
    source_urls: list[str] = Field(default_factory=list)
    suggested_fix: str


class ReviewReport(BaseModel):
    topic: str

    approved: bool
    overall_score: int = Field(ge=0, le=100)
    approval_reason: str

    criteria: list[ReviewCriterion] = Field(default_factory=list)
    issues: list[ReviewIssue] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)

    revision_instructions: list[str] = Field(default_factory=list)
    reviewer_summary: str
