
import pytest

from app.agents.reviewer_agent import ReviewerAgent
from app.schemas.analysis_schema import AnalysisReport
from app.schemas.research_schema import ResearchReport
from app.schemas.review_schema import (
    ReviewIssue,
    ReviewReport,
)
from app.schemas.writer_schema import WriterReport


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


def create_writer_report():
    return WriterReport(
        title="AI Agents",
        subtitle="Research report",
        executive_summary="Executive summary.",
        sections=[],
        conclusion="Conclusion.",
        references=["https://example.com/research"],
        markdown_content="# AI Agents\nResearch report.",
    )


def create_review_report(
    approved=True,
    score=90,
    issues=None,
):
    return ReviewReport(
        topic="AI agents in software engineering",
        approved=approved,
        overall_score=score,
        approval_reason="The report meets quality standards.",
        criteria=[],
        issues=issues or [],
        strengths=["Clear structure."],
        revision_instructions=[],
        reviewer_summary="Review completed.",
    )


def test_prepare_writer_context_respects_size_limit():
    report = create_writer_report().model_copy(
        update={
            "markdown_content": "A" * 50000
        }
    )

    context = ReviewerAgent._prepare_writer_context(report)

    assert len(context) < 30000


def test_reviewer_rejects_mismatched_topics():
    agent = object.__new__(ReviewerAgent)

    research = create_research_report()
    analysis = create_analysis_report().model_copy(
        update={"topic": "Different topic"}
    )

    with pytest.raises(ValueError, match="topics must match"):
        agent.run(
            research,
            analysis,
            create_writer_report(),
        )


def test_reviewer_rejects_invalid_writer_report():
    agent = object.__new__(ReviewerAgent)

    with pytest.raises(TypeError, match="WriterReport"):
        agent.run(
            create_research_report(),
            create_analysis_report(),
            {},
        )


def test_approval_policy_accepts_high_quality_report():
    report = create_review_report(
        approved=True,
        score=90,
    )

    result = ReviewerAgent._enforce_approval_policy(report)

    assert result.approved is True


def test_approval_policy_rejects_low_score():
    report = create_review_report(
        approved=True,
        score=75,
    )

    result = ReviewerAgent._enforce_approval_policy(report)

    assert result.approved is False
    assert "below the required" in result.approval_reason


def test_approval_policy_rejects_critical_issue():
    critical_issue = ReviewIssue(
        title="Unsupported factual claim",
        description="A major claim has no supporting evidence.",
        severity="critical",
        affected_section="Key Findings",
        source_urls=["https://example.com/research"],
        suggested_fix="Remove or substantiate the claim.",
    )

    report = create_review_report(
        approved=True,
        score=95,
        issues=[critical_issue],
    )

    result = ReviewerAgent._enforce_approval_policy(report)

    assert result.approved is False
    assert "critical issues" in result.approval_reason


def test_reviewer_filters_unknown_source_urls():
    report = create_review_report(
        approved=False,
        score=65,
        issues=[
            ReviewIssue(
                title="Citation problem",
                description="A reference cannot be verified.",
                severity="major",
                affected_section="References",
                source_urls=[
                    "https://example.com/research",
                    "https://fake.com/source",
                ],
                suggested_fix="Use a valid research source.",
            )
        ],
    )

    allowed_sources = {
        "https://example.com/research":
            "https://example.com/research"
    }

    result = ReviewerAgent._filter_review_sources(
        report,
        allowed_sources,
    )

    assert result.issues[0].source_urls == [
        "https://example.com/research"
    ]


def test_reviewer_does_not_approve_if_model_rejects():
    report = create_review_report(
        approved=False,
        score=95,
    )

    result = ReviewerAgent._enforce_approval_policy(report)

    assert result.approved is False
