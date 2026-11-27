
from langgraph.graph import StateGraph, START, END

from app.core.config import settings
from app.core.logging import get_logger
from typing import Iterator
from app.graph.state import AgentFlowState
from app.graph.nodes import create_nodes
from app.graph.edges import (
    route_after_research,
    route_after_analyst,
    route_after_writer,
    route_after_review,
)


logger = get_logger(__name__)

def stream_workflow(
    topic: str,
    max_revisions: int | None = None,
    research_agent=None,
    analyst_agent=None,
    writer_agent=None,
    reviewer_agent=None,
) -> Iterator[dict]:
    """Run AgentFlow and yield real-time progress events."""

    topic = topic.strip()

    if not topic or len(topic) > 500:
        raise ValueError("Topic must contain between 1 and 500 characters.")

    if max_revisions is None:
        max_revisions = settings.MAX_REVISIONS

    if not 0 <= max_revisions <= 5:
        raise ValueError("max_revisions must be between 0 and 5.")

    initial_state = {
        "topic": topic,
        "research_report": None,
        "analysis_report": None,
        "writer_report": None,
        "review_report": None,
        "revision_count": 0,
        "max_revisions": max_revisions,
        "workflow_status": "running",
        "agent_status": {
            "research": "pending",
            "analyst": "pending",
            "writer": "pending",
            "reviewer": "pending",
        },
        "execution_history": [],
        "errors": [],
    }

    graph = build_workflow(
        research_agent=research_agent,
        analyst_agent=analyst_agent,
        writer_agent=writer_agent,
        reviewer_agent=reviewer_agent,
    )

    latest_state = initial_state.copy()

    try:
        for mode, chunk in graph.stream(
            initial_state,
            config={"recursion_limit": settings.MAX_GRAPH_STEPS},
            stream_mode=["custom", "values"],
        ):
            if mode == "custom":
                yield {
                    "event": "progress",
                    "data": chunk,
                }

            elif mode == "values":
                latest_state = chunk

    except Exception as exc:
        logger.exception("Streaming workflow execution failed")

        latest_state["workflow_status"] = "failed"
        latest_state.setdefault("errors", []).append(str(exc))

        yield {
            "event": "error",
            "data": {"message": str(exc)},
        }

    yield {
        "event": "complete",
        "data": latest_state,
    }

def build_workflow(
    research_agent=None,
    analyst_agent=None,
    writer_agent=None,
    reviewer_agent=None,
):
    """Build and compile the AgentFlow LangGraph workflow."""

    logger.info("Building AgentFlow LangGraph workflow")

    nodes = create_nodes(
        research_agent=research_agent,
        analyst_agent=analyst_agent,
        writer_agent=writer_agent,
        reviewer_agent=reviewer_agent,
    )

    graph = StateGraph(AgentFlowState)

    graph.add_node("research", nodes["research"])
    graph.add_node("analyst", nodes["analyst"])
    graph.add_node("writer", nodes["writer"])
    graph.add_node("reviewer", nodes["reviewer"])

    graph.add_edge(START, "research")

    graph.add_conditional_edges(
        "research",
        route_after_research,
        {
            "analyst": "analyst",
            "end": END,
        },
    )

    graph.add_conditional_edges(
        "analyst",
        route_after_analyst,
        {
            "writer": "writer",
            "end": END,
        },
    )

    graph.add_conditional_edges(
        "writer",
        route_after_writer,
        {
            "reviewer": "reviewer",
            "end": END,
        },
    )

    graph.add_conditional_edges(
        "reviewer",
        route_after_review,
        {
            "writer": "writer",
            "end": END,
        },
    )

    compiled_graph = graph.compile()

    logger.info("AgentFlow LangGraph workflow compiled successfully")

    return compiled_graph


def run_workflow(
    topic: str,
    max_revisions: int | None = None,
    research_agent=None,
    analyst_agent=None,
    writer_agent=None,
    reviewer_agent=None,
) -> AgentFlowState:
    """Execute the complete AgentFlow research workflow."""

    topic = topic.strip()

    if not topic:
        raise ValueError("Research topic cannot be empty.")

    if len(topic) > 500:
        raise ValueError(
            "Research topic cannot exceed 500 characters."
        )

    revision_limit = (
        settings.MAX_REVISIONS
        if max_revisions is None
        else max_revisions
    )

    if revision_limit < 0:
        raise ValueError("max_revisions cannot be negative.")

    logger.info("=" * 60)
    logger.info("AGENTFLOW WORKFLOW STARTED")
    logger.info("Topic: %s", topic)
    logger.info("Maximum revisions: %d", revision_limit)

    workflow = build_workflow(
        research_agent=research_agent,
        analyst_agent=analyst_agent,
        writer_agent=writer_agent,
        reviewer_agent=reviewer_agent,
    )

    initial_state: AgentFlowState = {
        "topic": topic,
        "research_report": None,
        "analysis_report": None,
        "writer_report": None,
        "review_report": None,
        "revision_count": 0,
        "max_revisions": revision_limit,
        "workflow_status": "running",
        "agent_status": {
            "research": "pending",
            "analyst": "pending",
            "writer": "pending",
            "reviewer": "pending",
        },
        "execution_history": [],
        "errors": [],
    }

    result = workflow.invoke(
        initial_state,
        config={
            "recursion_limit": settings.MAX_GRAPH_STEPS,
        },
    )

    logger.info(
        "AGENTFLOW WORKFLOW FINISHED | Status: %s | Revisions: %d",
        result.get("workflow_status"),
        result.get("revision_count", 0),
    )

    logger.info("=" * 60)

    return result
