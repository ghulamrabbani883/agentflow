
import json
from urllib.parse import urlsplit, urlunsplit

from app.core.llm import get_llm
from app.core.config import settings
from app.core.logging import get_logger

from app.prompts.research_prompt import (
    SEARCH_PLANNER_PROMPT,
    RESEARCH_SYNTHESIS_PROMPT,
)

from app.schemas.research_schema import (
    ResearchReport,
    SearchPlan,
    SourceReference,
)

from app.tools.search_tool import tavily_search


logger = get_logger(__name__)

MAX_SOURCE_CONTENT_CHARS = 2500
MAX_TOTAL_RESEARCH_CONTEXT_CHARS = 40000


class ResearchAgent:
    """Agent responsible for gathering and synthesizing research."""

    def __init__(self):
        self.planner_llm = get_llm("research_planner")
        self.synthesis_llm = get_llm("research_synthesis")


        self.search_planner = self.planner_llm.with_structured_output(
            SearchPlan,
            method="json_schema",
        )

        self.research_synthesizer = self.synthesis_llm.with_structured_output(
            ResearchReport,
            method="json_schema",
        )

    @staticmethod
    def _normalize_url(url: str) -> str:
        """Normalize URLs for reliable source matching."""

        try:
            parsed = urlsplit(str(url).strip())

            if parsed.scheme.lower() not in ("http", "https"):
                return ""

            return urlunsplit(
                (
                    parsed.scheme.lower(),
                    parsed.netloc.lower(),
                    parsed.path.rstrip("/"),
                    parsed.query,
                    "",
                )
            )

        except (TypeError, ValueError):
            return ""

    @staticmethod
    def _deduplicate_results(results: list[dict]) -> list[dict]:
        """Remove duplicate URLs from search results."""

        unique_results = {}

        for result in results:
            if not isinstance(result, dict):
                continue

            url = result.get("url", "").strip()

            if url and url not in unique_results:
                unique_results[url] = result

        return list(unique_results.values())

    def _generate_search_queries(self, topic: str) -> list[str]:
        """Generate search queries using Gemini."""

        logger.info("Generating search plan for: %s", topic)

        response = self.search_planner.invoke(
            [
                ("system", SEARCH_PLANNER_PROMPT),
                ("human", f"Research topic: {topic}"),
            ]
        )

        queries = []
        seen = set()

        for query in response.queries:
            query = query.strip()

            if query and query.lower() not in seen:
                queries.append(query)
                seen.add(query.lower())

            if len(queries) >= settings.MAX_SEARCH_QUERIES:
                break

        if not queries:
            raise ValueError(
                "Gemini failed to generate valid search queries."
            )

        logger.info("Generated %d search queries", len(queries))

        return queries

    def _execute_searches(self, queries: list[str]) -> list[dict]:
        """Execute Tavily searches for generated queries."""

        all_results = []

        for query in queries:
            logger.info("Searching: %s", query)

            results = tavily_search.invoke({"query": query})

            if isinstance(results, list):
                all_results.extend(results)

        unique_results = self._deduplicate_results(all_results)

        logger.info(
            "Collected %d unique research sources",
            len(unique_results),
        )

        return unique_results

    @staticmethod
    def _build_source_references(
        results: list[dict],
    ) -> list[SourceReference]:
        """Convert Tavily results into validated source references."""

        sources = []

        for result in results:
            url = result.get("url", "")

            if not url.startswith(("http://", "https://")):
                continue

            try:
                relevance_score = float(
                    result.get("relevance_score")
                    or result.get("score")
                    or 0.0
                )
            except (TypeError, ValueError):
                relevance_score = 0.0

            relevance_score = max(0.0, min(1.0, relevance_score))

            sources.append(
                SourceReference(
                    title=result.get("title") or "Untitled source",
                    url=url,
                    content=result.get("content", ""),
                    relevance_score=relevance_score,
                )
            )

        return sources

    @staticmethod
    def _build_research_context(
        topic: str,
        queries: list[str],
        results: list[dict],
        research_mode: str,
    ) -> str:
        """Build bounded, explicit JSON context for Gemini."""

        search_results = []
        total_chars = 0

        for result in results:
            content = str(result.get("content") or "")
            content = content[:MAX_SOURCE_CONTENT_CHARS]

            item = {
                "title": result.get("title") or "Untitled source",
                "url": result.get("url", ""),
                "content": content,
                "relevance_score": result.get(
                    "relevance_score",
                    result.get("score", 0.0),
                ),
            }

            item_size = len(json.dumps(item, ensure_ascii=False))

            if total_chars + item_size > MAX_TOTAL_RESEARCH_CONTEXT_CHARS:
                logger.warning(
                    "Research context limit reached. "
                    "Remaining sources excluded from synthesis."
                )
                break

            search_results.append(item)
            total_chars += item_size

        context = {
            "topic": topic,
            "research_mode": research_mode,
            "search_queries": queries,
            "search_results": search_results,
        }

        logger.info(
            "Prepared synthesis context: %d sources, approximately %d characters",
            len(search_results),
            total_chars,
        )

        return json.dumps(context, ensure_ascii=False, indent=2)

    def _synthesize_research(
        self,
        topic: str,
        queries: list[str],
        results: list[dict],
        sources: list[SourceReference],
        research_mode: str,
    ) -> ResearchReport:
        """Generate and validate structured research findings."""

        logger.info("Starting research synthesis")

        research_context = self._build_research_context(
            topic=topic,
            queries=queries,
            results=results,
            research_mode=research_mode,
        )

        response = self.research_synthesizer.invoke(
            [
                ("system", RESEARCH_SYNTHESIS_PROMPT),
                (
                    "human",
                    (
                        "Produce the requested structured research report "
                        "using the following JSON research package.\n\n"
                        "<research_data>\n"
                        f"{research_context}\n"
                        "</research_data>"
                    ),
                ),
            ]
        )

        if not isinstance(response, ResearchReport):
            raise TypeError(
                "Research synthesis returned an invalid response type."
            )

        logger.info(
            "Synthesis output received: findings=%d, observations=%d, "
            "information_gaps=%d, limitations=%d",
            len(response.key_findings),
            len(response.important_observations),
            len(response.information_gaps),
            len(response.research_limitations),
        )

        if research_mode == "live_search" and not response.key_findings:
            logger.error(
                "Research synthesis produced zero findings despite "
                "%d retrieved sources.",
                len(sources),
            )

            raise RuntimeError(
                "Research synthesis failed: Gemini returned zero "
                "key findings despite successful live search. "
                "The incomplete research package was rejected."
            )

        allowed_urls = {
            self._normalize_url(str(source.url))
            for source in sources
        }

        validated_findings = []

        for finding in response.key_findings:
            valid_urls = [
                str(url)
                for url in finding.source_urls
                if self._normalize_url(str(url)) in allowed_urls
            ]

            # A live-search finding without a verified retrieved source
            # must not be treated as evidence-backed.
            if research_mode == "live_search" and not valid_urls:
                logger.warning(
                    "Discarding unsupported finding: %s",
                    finding.title,
                )
                continue


            validated_findings.append(
                finding.model_copy(
                    update={"source_urls": valid_urls}
                )
            )

        limitations = list(response.research_limitations)

        if research_mode == "knowledge_only_fallback":
            limitations.append(
                "Live web search was unavailable. The report is based "
                "on model knowledge and has not been independently verified."
            )

        elif not validated_findings:
            limitations.append(
                "No findings contained URLs matching the retrieved sources."
            )

        report = response.model_copy(
            update={
                "topic": topic,
                "research_mode": research_mode,
                "key_findings": validated_findings,
                "sources": sources,
                "search_queries": queries,
                "research_limitations": list(dict.fromkeys(limitations)),
            }
        )

        logger.info(
            "Research synthesis validated: %d findings, %d sources",
            len(report.key_findings),
            len(report.sources),
        )

        return report

    def run(self, topic: str) -> ResearchReport:
        """Execute the complete research workflow."""

        topic = topic.strip()

        if not topic:
            raise ValueError("Research topic cannot be empty.")

        if len(topic) > 500:
            raise ValueError(
                "Research topic cannot exceed 500 characters."
            )

        logger.info("=" * 60)
        logger.info("Research Agent started")
        logger.info("Topic: %s", topic)

        queries = []
        results = []
        sources = []

        if settings.TAVILY_API_KEY:
            research_mode = "live_search"

            queries = self._generate_search_queries(topic)
            results = self._execute_searches(queries)

            if not results:
                raise RuntimeError(
                    "Tavily returned no search results. "
                    "Live research cannot continue."
                )

            sources = self._build_source_references(results)

            if not sources:
                raise RuntimeError(
                    "Search results did not contain valid source URLs."
                )

        else:
            if not settings.ALLOW_KNOWLEDGE_ONLY_FALLBACK:
                raise RuntimeError(
                    "Live research unavailable: TAVILY_API_KEY "
                    "is not configured and fallback is disabled."
                )

            logger.warning(
                "Tavily API key missing. Using knowledge-only fallback."
            )

            research_mode = "knowledge_only_fallback"

        report = self._synthesize_research(
            topic=topic,
            queries=queries,
            results=results,
            sources=sources,
            research_mode=research_mode,
        )

        logger.info(
            "Research Agent completed successfully. "
            "Findings: %d | Sources: %d",
            len(report.key_findings),
            len(report.sources),
        )

        logger.info("=" * 60)

        return report


def run_research(topic: str) -> ResearchReport:
    """Convenience function for executing the Research Agent."""

    return ResearchAgent().run(topic)
