
from app.graph.state import AgentFlowState


def route_after_research(state: AgentFlowState) -> str:
    if state.get("workflow_status") == "failed":
        return "end"

    return "analyst"


def route_after_analyst(state: AgentFlowState) -> str:
    if state.get("workflow_status") == "failed":
        return "end"

    return "writer"


def route_after_writer(state: AgentFlowState) -> str:
    if state.get("workflow_status") == "failed":
        return "end"

    return "reviewer"


def route_after_review(state: AgentFlowState) -> str:
    if state.get("workflow_status") == "failed":
        return "end"

    if state.get("workflow_status") == "completed":
        return "end"

    if state.get("workflow_status") == "rejected":
        return "end"

    if state.get("workflow_status") == "needs_revision":
        if state.get("revision_count", 0) < state.get(
            "max_revisions", 0
        ):
            return "writer"

        return "end"

    return "end"
