
from functools import lru_cache

from tavily import TavilyClient
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@lru_cache
def get_tavily_client() -> TavilyClient:
    """Create and cache the Tavily client."""

    if not settings.TAVILY_API_KEY:
        raise RuntimeError(
            "TAVILY_API_KEY is not configured."
        )

    return TavilyClient(
        api_key=settings.TAVILY_API_KEY.get_secret_value()
    )


@tool
def tavily_search(query: str) -> list[dict]:
    """
    Search the live web using Tavily.

    Args:
        query: A specific research query.

    Returns:
        A list of search results containing titles,
        URLs, content, and relevance scores.
    """

    logger.info("Executing Tavily search: %s", query)

    try:
        client = get_tavily_client()

        response = client.search(
            query=query,
            search_depth="advanced",
            topic="general",
            max_results=settings.SEARCH_RESULTS_PER_QUERY,
            include_raw_content=True,
        )

        results = []

        for item in response.get("results", []):

            content = (
                item.get("raw_content")
                or item.get("content")
                or ""
            )

            results.append(
                {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": content[:12000],
                    "relevance_score": item.get("score", 0.0),
                }
            )

        logger.info(
            "Tavily returned %d results for query",
            len(results),
        )

        return results

    except Exception:
        logger.exception("Tavily search failed")
        raise
