
from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.core.logging import get_logger
from app.graph.workflow import run_workflow
from app.schemas.api_schema import (
    HealthResponse,
    ResearchRequest,
    ResearchResponse,
)
import json

from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse

from app.graph.workflow import stream_workflow


logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["AgentFlow"])


@router.get(
    "/health",
    response_model=HealthResponse,
)
def health_check():
    """Check whether the AgentFlow API is running."""

    return HealthResponse(
        status="healthy",
        application=settings.APP_NAME,
        environment=settings.APP_ENV,
    )


@router.post(
    "/research",
    response_model=ResearchResponse,
)
def execute_research(request: ResearchRequest):
    """Execute the complete multi-agent research workflow."""

    logger.info(
        "Research API request received | Topic: %s",
        request.topic,
    )

    try:
        result = run_workflow(
            topic=request.topic,
            max_revisions=request.max_revisions,
        )

        def serialize_report(key: str):
            report = result.get(key)

            if report is None:
                return None

            return report.model_dump(mode="json")

        response = ResearchResponse(
            topic=result["topic"],
            workflow_status=result["workflow_status"],
            revision_count=result.get("revision_count", 0),
            agent_status=result.get("agent_status", {}),
            research_report=serialize_report("research_report"),
            analysis_report=serialize_report("analysis_report"),
            writer_report=serialize_report("writer_report"),
            review_report=serialize_report("review_report"),
            execution_history=result.get("execution_history", []),
            errors=result.get("errors", []),
        )

        logger.info(
            "Research API request completed | Status: %s",
            response.workflow_status,
        )

        return response

    except ValueError as error:
        logger.warning("Invalid research request: %s", error)

        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except Exception as error:
        logger.exception("Research API execution failed")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while executing research.",
        ) from error


@router.post("/research/stream")
def stream_research(request: ResearchRequest):
    """Stream AgentFlow progress using Server-Sent Events."""

    def event_generator():
        try:
            for item in stream_workflow(
                topic=request.topic,
                max_revisions=request.max_revisions,
            ):
                event_name = item["event"]
                payload = jsonable_encoder(item["data"])

                yield (
                    f"event: {event_name}\n"
                    f"data: {json.dumps(payload)}\n\n"
                )

        except Exception as exc:
            logger.exception("SSE endpoint failed")

            payload = json.dumps({"message": str(exc)})

            yield f"event: error\ndata: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )