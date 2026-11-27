
from typing import Literal

from pydantic import BaseModel, Field


class AnalystInsight(BaseModel):
    title: str
    insight: str
    reasoning: str
    evidence_summary: str
    supporting_source_urls: list[str] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low"]
    implication: str


class TrendAnalysis(BaseModel):
    name: str
    description: str
    direction: Literal[
        "increasing",
        "decreasing",
        "mixed",
        "stable",
        "unclear",
    ]
    supporting_source_urls: list[str] = Field(default_factory=list)


class ContradictionAnalysis(BaseModel):
    topic: str
    conflicting_claims: list[str]
    source_urls: list[str] = Field(default_factory=list)
    assessment: str
    resolution_status: Literal[
        "resolved",
        "partially_resolved",
        "unresolved",
    ]


class EvidenceAssessment(BaseModel):
    source_url: str
    source_title: str
    source_type: Literal[
        "primary_research",
        "peer_reviewed",
        "industry_report",
        "vendor_material",
        "news_or_blog",
        "unknown",
    ]
    credibility_score: float = Field(ge=0, le=1)
    evidence_strength: Literal["strong", "moderate", "weak"]
    rationale: str
    limitations: list[str] = Field(default_factory=list)


class ResearchGap(BaseModel):
    gap: str
    why_it_matters: str
    suggested_follow_up: str


class StrategicImplication(BaseModel):
    implication: str
    rationale: str
    affected_stakeholders: list[str] = Field(default_factory=list)
    evidence_urls: list[str] = Field(default_factory=list)


class AnalysisReport(BaseModel):
    topic: str
    executive_summary: str

    key_insights: list[AnalystInsight] = Field(default_factory=list)
    trends: list[TrendAnalysis] = Field(default_factory=list)
    contradictions: list[ContradictionAnalysis] = Field(
        default_factory=list
    )

    evidence_assessments: list[EvidenceAssessment] = Field(
        default_factory=list
    )

    research_gaps: list[ResearchGap] = Field(default_factory=list)
    strategic_implications: list[StrategicImplication] = Field(
        default_factory=list
    )

    overall_confidence: float = Field(ge=0, le=1)
    analysis_limitations: list[str] = Field(default_factory=list)
