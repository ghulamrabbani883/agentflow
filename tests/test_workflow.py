
from app.graph.workflow import run_workflow, stream_workflow

from app.schemas.research_schema import ResearchReport
from app.schemas.analysis_schema import AnalysisReport
from app.schemas.writer_schema import WriterReport
from app.schemas.review_schema import ReviewReport


class FakeResearchAgent:
    def run(self, topic):
        return ResearchReport(
            topic=topic,
            research_mode="knowledge_only_fallback",
            summary="Test research summary.",
            key_findings=[],
            important_observations=[],
            information_gaps=[],
            sources=[],
            search_queries=[],
        )


class FakeAnalystAgent:
    def run(self, research_report):
        return AnalysisReport(
            topic=research_report.topic,
            executive_summary="Test analysis.",
            overall_confidence=0.8,
        )


class FakeWriterAgent:
    def __init__(self):
        self.calls = []

    def run(
        self,
        research_report,
        analysis_report,
        review_feedback=None,
        previous_report=None,
    ):
        self.calls.append({
            "review_feedback": review_feedback,
            "previous_report": previous_report,
        })

        revision = len(self.calls)

        return WriterReport(
            title=f"Test Report Revision {revision}",
            subtitle="Test subtitle",
            executive_summary="Test executive summary",
            sections=[],
            conclusion="Test conclusion",
            references=[],
            limitations=[],
            markdown_content=f"# Test Report Revision {revision}",
        )


class FakeReviewerAgent:
    def __init__(self, decisions):
        self.decisions = iter(decisions)
        self.calls = 0

    def run(
        self,
        research_report,
        analysis_report,
        writer_report,
    ):
        self.calls += 1

        approved = next(self.decisions)

        return ReviewReport(
            topic=research_report.topic,
            approved=approved,
            overall_score=90 if approved else 65,
            approval_reason=(
                "Report meets quality requirements."
                if approved
                else "Report requires revision."
            ),
            reviewer_summary="Test review.",
            revision_instructions=(
                [] if approved else ["Improve evidence quality."]
            ),
        )


def create_fake_agents(review_decisions):
    writer = FakeWriterAgent()
    reviewer = FakeReviewerAgent(review_decisions)

    return (
        FakeResearchAgent(),
        FakeAnalystAgent(),
        writer,
        reviewer,
    )


def test_workflow_completes_when_report_is_approved():
    agents = create_fake_agents([True])

    result = run_workflow(
        topic="Test topic",
        research_agent=agents[0],
        analyst_agent=agents[1],
        writer_agent=agents[2],
        reviewer_agent=agents[3],
    )

    assert result["workflow_status"] == "completed"
    assert result["review_report"].approved is True
    assert result["revision_count"] == 0

    assert agents[2].calls.__len__() == 1
    assert agents[3].calls == 1


def test_stream_workflow_emits_agent_progress_events():
    agents = create_fake_agents([True])

    events = list(
        stream_workflow(
            topic="Test topic",
            research_agent=agents[0],
            analyst_agent=agents[1],
            writer_agent=agents[2],
            reviewer_agent=agents[3],
        )
    )

    progress = [
        (event["data"]["agent"], event["data"]["status"])
        for event in events
        if event["event"] == "progress"
    ]

    assert progress == [
        ("research", "running"),
        ("research", "completed"),
        ("analyst", "running"),
        ("analyst", "completed"),
        ("writer", "running"),
        ("writer", "completed"),
        ("reviewer", "running"),
        ("reviewer", "completed"),
    ]
    assert events[-1]["event"] == "complete"
    assert events[-1]["data"]["workflow_status"] == "completed"


def test_workflow_revises_report_before_approval():
    agents = create_fake_agents([False, True])

    result = run_workflow(
        topic="Test topic",
        research_agent=agents[0],
        analyst_agent=agents[1],
        writer_agent=agents[2],
        reviewer_agent=agents[3],
    )

    assert result["workflow_status"] == "completed"
    assert result["review_report"].approved is True
    assert result["revision_count"] == 1

    assert len(agents[2].calls) == 2
    assert agents[3].calls == 2

    # The second Writer call must receive reviewer feedback.
    assert agents[2].calls[1]["review_feedback"] is not None

    # It must also receive the previous report.
    assert agents[2].calls[1]["previous_report"] is not None


def test_workflow_stops_after_maximum_revisions():
    agents = create_fake_agents([False, False, False])

    result = run_workflow(
        topic="Test topic",
        max_revisions=2,
        research_agent=agents[0],
        analyst_agent=agents[1],
        writer_agent=agents[2],
        reviewer_agent=agents[3],
    )

    assert result["workflow_status"] == "rejected"
    assert result["review_report"].approved is False
    assert result["revision_count"] == 2

    assert len(agents[2].calls) == 3
    assert agents[3].calls == 3


def test_workflow_stops_after_zero_revisions():
    agents = create_fake_agents([False])

    result = run_workflow(
        topic="Test topic",
        max_revisions=0,
        research_agent=agents[0],
        analyst_agent=agents[1],
        writer_agent=agents[2],
        reviewer_agent=agents[3],
    )

    assert result["workflow_status"] == "rejected"
    assert result["revision_count"] == 0

    assert len(agents[2].calls) == 1
    assert agents[3].calls == 1


def test_workflow_rejects_empty_topic():
    try:
        run_workflow("   ")
        assert False, "Expected ValueError"
    except ValueError as error:
        assert "cannot be empty" in str(error)
