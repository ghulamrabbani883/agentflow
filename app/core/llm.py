
from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _resolve_model(role: str) -> str:
    model_by_role = {
        "default": settings.GEMINI_MODEL,
        "research_planner": settings.RESEARCH_PLANNER_MODEL,
        "research_synthesis": settings.RESEARCH_SYNTHESIS_MODEL,
        "analyst": settings.ANALYST_MODEL,
        "writer": settings.WRITER_MODEL,
        "reviewer": settings.REVIEWER_MODEL,
    }

    if role not in model_by_role:
        raise ValueError(f"Unknown LLM role: {role}")

    return model_by_role[role] or settings.GEMINI_MODEL


@lru_cache(maxsize=16)
def _create_llm(model_name: str) -> ChatGoogleGenerativeAI:
    if not settings.GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Please configure it in your .env file."
        )

    logger.info("Initializing Gemini model: %s", model_name)

    try:
        return ChatGoogleGenerativeAI(
            model=model_name,
            api_key=settings.GEMINI_API_KEY.get_secret_value(),
            temperature=0,
            max_retries=2,
            timeout=settings.REQUEST_TIMEOUT_SECONDS,
        )
    except Exception:
        logger.exception("Failed to initialize Gemini client: %s", model_name)
        raise


def get_llm(role: str = "default") -> ChatGoogleGenerativeAI:
    model_name = _resolve_model(role)
    logger.info("Using model for role '%s': %s", role, model_name)
    return _create_llm(model_name)
def test_llm_connection() -> str:
    """Make a real Gemini API call to verify connectivity."""

    logger.info("Testing Gemini API connection")

    try:
        llm = get_llm()

        response = llm.invoke(
            "Reply with exactly: AgentFlow Gemini connection successful."
        )

        result = response.content

        if not isinstance(result, str):
            result = str(result)

        logger.info("Gemini API connection successful")

        return result

    except Exception:
        logger.exception("Gemini API connection test failed")
        raise
