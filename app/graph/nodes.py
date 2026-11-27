
from datetime import datetime, timezone

from app.agents.research_agent import ResearchAgent
from app.agents.analyst_agent import AnalystAgent
from app.agents.writer_agent import WriterAgent
from app.agents.reviewer_agent import ReviewerAgent

from app.core.logging import get_logger
from app.graph.state import AgentFlowState
from langgraph.config import get_stream_writer

logger = get_logger(__name__)


def _emit_progress(
    agent: str,
    status: str,
    message: str | None = None,
    revision_count: int | None = None,
) -> None:
    """Emit a progress event when running inside a LangGraph stream."""
    try:
        writer = get_stream_writer()

        event: dict[str, str | int] = {
            "type": "agent_status",
            "agent": agent,
            "status": status,
        }

        if message:
            event["message"] = message

        if revision_count is not None:
            event["revision_count"] = revision_count

        writer(event)

    except RuntimeError:
        # Allows nodes to be called outside a streaming graph context.
        pass

def _history_event(
    agent: str,
    status: str,
    details: str = "",
) -> dict:
    return {
        "agent": agent,
        "status": status,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _failure_update(
    state: AgentFlowState,
    agent: str,
    error: Exception,
) -> dict:
    message = f"{agent} failed: {type(error).__name__}: {error}"

    logger.exception(message)
    _emit_progress(agent, "failed", str(error))

    statuses = dict(state.get("agent_status", {}))
    statuses[agent] = "failed"

    return {
        "workflow_status": "failed",
        "agent_status": statuses,
        "errors": state.get("errors", []) + [message],
        "execution_history": state.get("execution_history", [])
        + [_history_event(agent, "failed", str(error))],
    }


def create_nodes(
    research_agent=None,
    analyst_agent=None,
    writer_agent=None,
    reviewer_agent=None,
):
    """Create graph nodes with injectable agent dependencies."""

    research_agent = research_agent or ResearchAgent()
    analyst_agent = analyst_agent or AnalystAgent()
    writer_agent = writer_agent or WriterAgent()
    reviewer_agent = reviewer_agent or ReviewerAgent()

    def research_node(state: AgentFlowState) -> dict:
        try:
            logger.info("Executing Research Agent node")
            _emit_progress("research", "running")

            report = research_agent.run(state["topic"])
            _emit_progress("research", "completed")

            statuses = dict(state.get("agent_status", {}))
            statuses["research"] = "completed"

            return {
                "research_report": report,
                "workflow_status": "running",
                "agent_status": statuses,
                "execution_history": state.get("execution_history", [])
                + [_history_event(
                    "research",
                    "completed",
                    f"{len(report.key_findings)} findings, "
                    f"{len(report.sources)} sources",
                )],
            }

        except Exception as error:
            return _failure_update(state, "research", error)

    def analyst_node(state: AgentFlowState) -> dict:
        try:
            logger.info("Executing Analyst Agent node")
            _emit_progress("analyst", "running")

            report = analyst_agent.run(state["research_report"])
            _emit_progress("analyst", "completed")

            statuses = dict(state.get("agent_status", {}))
            statuses["analyst"] = "completed"

            return {
                "analysis_report": report,
                "workflow_status": "running",
                "agent_status": statuses,
                "execution_history": state.get("execution_history", [])
                + [_history_event(
                    "analyst",
                    "completed",
                    f"{len(report.key_insights)} insights",
                )],
            }

        except Exception as error:
            return _failure_update(state, "analyst", error)

    def writer_node(state: AgentFlowState) -> dict:
        try:
            previous_review = state.get("review_report")
            previous_report = state.get("writer_report")

            is_revision = (
                previous_review is not None
                and not previous_review.approved
            )

            revision_count = state.get("revision_count", 0)

            if is_revision:
                revision_count += 1

            logger.info(
                "Executing Writer Agent node | revision=%d",
                revision_count,
            )
            _emit_progress(
                "writer",
                "running",
                revision_count=revision_count,
            )

            report = writer_agent.run(
                research_report=state["research_report"],
                analysis_report=state["analysis_report"],
                review_feedback=previous_review if is_revision else None,
                previous_report=previous_report if is_revision else None,
            )
            _emit_progress(
                "writer",
                "completed",
                revision_count=revision_count,
            )

            statuses = dict(state.get("agent_status", {}))
            statuses["writer"] = "completed"

            details = (
                f"Generated report with {len(report.sections)} sections"
            )

            if is_revision:
                details += f" | Revision {revision_count}"

            return {
                "writer_report": report,
                "revision_count": revision_count,
                "workflow_status": "running",
                "agent_status": statuses,
                "execution_history": state.get("execution_history", [])
                + [_history_event("writer", "completed", details)],
            }

        except Exception as error:
            return _failure_update(state, "writer", error)

    def reviewer_node(state: AgentFlowState) -> dict:
        try:
            logger.info("Executing Reviewer Agent node")
            _emit_progress("reviewer", "running")

            report = reviewer_agent.run(
                research_report=state["research_report"],
                analysis_report=state["analysis_report"],
                writer_report=state["writer_report"],
            )
            _emit_progress("reviewer", "completed")

            statuses = dict(state.get("agent_status", {}))
            statuses["reviewer"] = "completed"

            revision_count = state.get("revision_count", 0)
            max_revisions = state.get("max_revisions", 0)

            if report.approved:
                workflow_status = "completed"

            elif revision_count < max_revisions:
                workflow_status = "needs_revision"

            else:
                workflow_status = "rejected"

            details = (
                f"Score: {report.overall_score}/100 | "
                f"Approved: {report.approved} | "
                f"Status: {workflow_status}"
            )

            return {
                "review_report": report,
                "workflow_status": workflow_status,
                "agent_status": statuses,
                "execution_history": state.get("execution_history", [])
                + [_history_event("reviewer", "completed", details)],
            }

        except Exception as error:
            return _failure_update(state, "reviewer", error)


    return {
        "research": research_node,
        "analyst": analyst_node,
        "writer": writer_node,
        "reviewer": reviewer_node,
    }
