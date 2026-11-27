
from typing import Any, TypedDict

from app.schemas.analysis_schema import AnalysisReport
from app.schemas.research_schema import ResearchReport
from app.schemas.review_schema import ReviewReport
from app.schemas.writer_schema import WriterReport


class AgentFlowState(TypedDict, total=False):
    # User input
    topic: str

    # Agent outputs
    research_report: ResearchReport | None
    analysis_report: AnalysisReport | None
    writer_report: WriterReport | None
    review_report: ReviewReport | None

    # Revision control
    revision_count: int
    max_revisions: int

    # Workflow status
    workflow_status: str
    agent_status: dict[str, str]

    # Execution observability
    execution_history: list[dict[str, Any]]
    errors: list[str]
