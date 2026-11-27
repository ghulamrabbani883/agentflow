
import json

import pytest

from app.agents.analyst_agent import AnalystAgent
from app.schemas.analysis_schema import (
    AnalysisReport,
    AnalystInsight,
    EvidenceAssessment,
    StrategicImplication,
    TrendAnalysis,
)
from app.schemas.research_schema import ResearchReport


def create_research_report() -> ResearchReport:
    return ResearchReport.model_validate(
        {
            "topic": "Impact of AI agents on software engineering",
            "research_mode": "live_search",
            "summary": "Research summary about AI coding agents.",
            "key_findings": [
                {
                    "title": "Productivity improvement",
                    "description": "AI tools improve routine coding speed.",
                    "evidence": "A study reports productivity gains.",
                    "source_urls": [
                        "https://example.com/study"
                    ],
                    "importance": "high",
                }
            ],
            "important_observations": [
                "Governance influences AI adoption outcomes."
            ],
            "information_gaps": [
                "Long-term productivity evidence is limited."
            ],
            "sources": [
                {
                    "title": "Research Study",
                    "url": "https://example.com/study",
                    "content": "A" * 10000,
                    "relevance_score": 0.95,
                },
                {
                    "title": "Industry Report",
                    "url": "https://example.com/report",
                    "content": "Industry evidence.",
                    "relevance_score": 0.85,
                },
            ],
            "search_queries": ["AI coding productivity"],
            "research_limitations": [],
        }
    )


def test_empty_research_topic_raises_error():
    agent = object.__new__(AnalystAgent)
    research_report = create_research_report().model_copy(
        update={"topic": "   "}
    )

    with pytest.raises(ValueError, match="cannot be empty"):
        agent.run(research_report)


def test_prepare_context_respects_source_content_limits():
    research_report = create_research_report()

    context = AnalystAgent._prepare_context(research_report)
    parsed_context = json.loads(context)

    first_source = parsed_context["sources"][0]

    assert len(first_source["content"]) == 3000
    assert len(parsed_context["sources"]) == 2


def test_filter_report_sources_removes_unknown_urls():
    agent = object.__new__(AnalystAgent)
    research_report = create_research_report()

    report = AnalysisReport(
        topic=research_report.topic,
        executive_summary="Analysis summary.",
        key_insights=[
            AnalystInsight(
                title="Productivity insight",
                insight="AI can improve routine productivity.",
                reasoning="The research identifies efficiency gains.",
                evidence_summary="Evidence from the supplied study.",
                supporting_source_urls=[
                    "https://example.com/study/",
                    "https://fake-example.com/fake",
                ],
                confidence="medium",
                implication="Organizations should measure outcomes.",
            )
        ],
        trends=[
            TrendAnalysis(
                name="AI adoption",
                description="AI adoption is increasing.",
                direction="increasing",
                supporting_source_urls=[
                    "https://fake-example.com/trend"
                ],
            )
        ],
        evidence_assessments=[
            EvidenceAssessment(
                source_url="https://example.com/study",
                source_title="Research Study",
                source_type="primary_research",
                credibility_score=0.9,
                evidence_strength="strong",
                rationale="The study provides empirical evidence.",
            ),
            EvidenceAssessment(
                source_url="https://fake-example.com/fake",
                source_title="Fake Source",
                source_type="unknown",
                credibility_score=0.5,
                evidence_strength="weak",
                rationale="Unknown source.",
            ),
        ],
        strategic_implications=[
            StrategicImplication(
                implication="Improve AI governance.",
                rationale="Governance affects implementation quality.",
                affected_stakeholders=["Engineering leadership"],
                evidence_urls=[
                    "https://example.com/report",
                    "https://fake-example.com/fake",
                ],
            )
        ],
        overall_confidence=0.8,
    )

    filtered = agent._filter_report_sources(
        report,
        research_report,
    )

    assert filtered.key_insights[0].supporting_source_urls == [
    "https://example.com/study"
    ]

    assert filtered.trends[0].supporting_source_urls == []

    assert len(filtered.evidence_assessments) == 1

    assert filtered.strategic_implications[0].evidence_urls == [
        "https://example.com/report"
    ]


def test_url_normalization_handles_trailing_slashes():
    assert AnalystAgent._normalize_url(
        "https://example.com/study/"
    ) == AnalystAgent._normalize_url(
        "https://example.com/study"
    )


def test_filter_urls_removes_duplicates():
    allowed_sources = {
        "https://example.com/study": "https://example.com/study/"
    }

    result = AnalystAgent._filter_urls(
        [
            "https://example.com/study",
            "https://example.com/study/",
            "https://unknown.com/source",
        ],
        allowed_sources,
    )

    assert result == ["https://example.com/study/"]
