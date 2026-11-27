
import pytest

from app.agents.writer_agent import WriterAgent
from app.schemas.analysis_schema import AnalysisReport
from app.schemas.research_schema import ResearchReport
from app.schemas.writer_schema import (
    ReportSection,
    WriterReport,
)


def create_research_report():
    return ResearchReport.model_validate(
        {
            "topic": "AI agents in software engineering",
            "research_mode": "live_search",
            "summary": "Research summary.",
            "key_findings": [],
            "important_observations": [],
            "information_gaps": [],
            "sources": [
                {
                    "title": "Research Source",
                    "url": "https://example.com/research",
                    "content": "Research evidence.",
                    "relevance_score": 0.9,
                }
            ],
            "search_queries": ["AI agents"],
            "research_limitations": [],
        }
    )


def create_analysis_report():
    return AnalysisReport(
        topic="AI agents in software engineering",
        executive_summary="Analysis summary.",
        overall_confidence=0.8,
    )


def test_prepare_research_context():
    report = create_research_report()

    context = WriterAgent._prepare_research_context(report)

    assert "AI agents in software engineering" in context
    assert "Research Source" in context


def test_writer_rejects_mismatched_topics():
    agent = object.__new__(WriterAgent)

    research = create_research_report()
    analysis = create_analysis_report().model_copy(
        update={"topic": "Different topic"}
    )

    with pytest.raises(ValueError, match="topics must match"):
        agent.run(research, analysis)


def test_writer_rejects_invalid_research_report():
    agent = object.__new__(WriterAgent)

    analysis = create_analysis_report()

    with pytest.raises(TypeError, match="ResearchReport"):
        agent.run({}, analysis)


def test_filter_report_removes_unknown_references():
    research = create_research_report()

    report = WriterReport(
        title="AI Agents",
        subtitle="Research report",
        executive_summary="Executive summary.",
        sections=[
            ReportSection(
                heading="Findings",
                content="Research findings.",
                source_urls=[
                    "https://example.com/research",
                    "https://fake.com/source",
                ],
            )
        ],
        conclusion="Conclusion.",
        references=[
            "https://example.com/research",
            "https://fake.com/source",
        ],
        markdown_content=(
            "# AI Agents\n"
            "[Valid](https://example.com/research)\n"
            "[Invalid](https://fake.com/source)"
        ),
    )

    filtered = WriterAgent._filter_report(
        report,
        research,
    )

    assert filtered.references == [
        "https://example.com/research"
    ]

    assert filtered.sections[0].source_urls == [
        "https://example.com/research"
    ]

    assert "https://fake.com/source" not in (
        filtered.markdown_content
    )


def test_writer_url_normalization():
    assert WriterAgent._normalize_url(
        "https://example.com/research/"
    ) == WriterAgent._normalize_url(
        "https://example.com/research"
    )
