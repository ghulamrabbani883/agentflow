
import json
from urllib.parse import urlsplit, urlunsplit
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.research_agent import ResearchReport
from app.core.llm import get_llm
from app.core.logging import get_logger
from app.prompts.analyst_prompt import (
    ANALYST_HUMAN_PROMPT,
    ANALYST_SYSTEM_PROMPT,
)
from app.schemas.analysis_schema import AnalysisReport


logger = get_logger(__name__)

MAX_SOURCE_CONTENT_CHARS = 3000
MAX_TOTAL_SOURCE_CHARS = 45000


class AnalystAgent:
    def __init__(self):
        self.llm = get_llm("analyst")
        self.analysis_chain = self.llm.with_structured_output(
            AnalysisReport,
            method="json_schema",
        )

    @staticmethod
    def _normalize_url(url: str) -> str:
        """Normalize URLs for reliable source matching."""
        try:
            parsed = urlsplit(str(url).strip())

            if not parsed.scheme or not parsed.netloc:
                return str(url).strip().rstrip("/")

            normalized = urlunsplit(
                (
                    parsed.scheme.lower(),
                    parsed.netloc.lower(),
                    parsed.path.rstrip("/"),
                    parsed.query,
                    "",
                )
            )

            return normalized.rstrip("/")

        except Exception:
            return str(url).strip().rstrip("/")

    @staticmethod
    def _prepare_context(research_report: ResearchReport) -> str:
        """Build a bounded context from research findings and sources."""

        findings = [
            finding.model_dump(mode="json")
            for finding in research_report.key_findings
        ]

        source_context = []
        total_source_chars = 0

        for source in research_report.sources:
            if total_source_chars >= MAX_TOTAL_SOURCE_CHARS:
                break

            remaining = (
                MAX_TOTAL_SOURCE_CHARS - total_source_chars
            )

            content_limit = min(
                MAX_SOURCE_CONTENT_CHARS,
                remaining,
            )

            content = source.content[:content_limit]
            total_source_chars += len(content)

            source_context.append(
                {
                    "title": source.title,
                    "url": str(source.url),
                    "content": content,
                    "relevance_score": source.relevance_score,
                }
            )

        research_context = {
            "topic": research_report.topic,
            "research_mode": research_report.research_mode,
            "research_summary": research_report.summary,
            "key_findings": findings,
            "important_observations": (
                research_report.important_observations
            ),
            "information_gaps": research_report.information_gaps,
            "search_queries": research_report.search_queries,
            "research_limitations": (
                research_report.research_limitations
            ),
            "sources": source_context,
        }

        return json.dumps(
            research_context,
            ensure_ascii=False,
            indent=2,
        )

    @classmethod
    def _filter_urls(
        cls,
        urls: list[str],
        allowed_sources: dict[str, str],
    ) -> list[str]:
        """Keep only URLs present in the original research sources."""

        filtered = []
        seen = set()

        for url in urls:
            normalized = cls._normalize_url(url)
            canonical_url = allowed_sources.get(normalized)

            if canonical_url and normalized not in seen:
                filtered.append(canonical_url)
                seen.add(normalized)

        return filtered

    def _filter_report_sources(
        self,
        report: AnalysisReport,
        research_report: ResearchReport,
    ) -> AnalysisReport:
        """Remove source references not found in the research package."""

        allowed_sources = {
            self._normalize_url(str(source.url)): str(source.url)
            for source in research_report.sources
        }

        insights = [
            insight.model_copy(
                update={
                    "supporting_source_urls": self._filter_urls(
                        insight.supporting_source_urls,
                        allowed_sources,
                    )
                }
            )
            for insight in report.key_insights
        ]

        trends = [
            trend.model_copy(
                update={
                    "supporting_source_urls": self._filter_urls(
                        trend.supporting_source_urls,
                        allowed_sources,
                    )
                }
            )
            for trend in report.trends
        ]

        contradictions = [
            contradiction.model_copy(
                update={
                    "source_urls": self._filter_urls(
                        contradiction.source_urls,
                        allowed_sources,
                    )
                }
            )
            for contradiction in report.contradictions
        ]

        evidence_assessments = [
            assessment
            for assessment in report.evidence_assessments
            if self._normalize_url(assessment.source_url)
            in allowed_sources
        ]

        evidence_assessments = [
            assessment.model_copy(
                update={
                    "source_url": allowed_sources[
                        self._normalize_url(assessment.source_url)
                    ]
                }
            )
            for assessment in evidence_assessments
        ]

        implications = [
            implication.model_copy(
                update={
                    "evidence_urls": self._filter_urls(
                        implication.evidence_urls,
                        allowed_sources,
                    )
                }
            )
            for implication in report.strategic_implications
        ]

        return report.model_copy(
            update={
                "key_insights": insights,
                "trends": trends,
                "contradictions": contradictions,
                "evidence_assessments": evidence_assessments,
                "strategic_implications": implications,
            }
        )

    def run(self, research_report: ResearchReport) -> AnalysisReport:
        """Analyze a completed Research Agent report."""

        if not isinstance(research_report, ResearchReport):
            raise TypeError(
                "research_report must be a valid ResearchReport."
            )

        topic = research_report.topic.strip()

        if not topic:
            raise ValueError("Research topic cannot be empty.")

        logger.info("Analyst Agent started")
        logger.info("Analyzing topic: %s", topic)

        research_context = self._prepare_context(research_report)

        messages = [
            SystemMessage(content=ANALYST_SYSTEM_PROMPT),
            HumanMessage(
                content=ANALYST_HUMAN_PROMPT.format(
                    research_context=research_context
                )
            ),
        ]

        try:
            logger.info("Generating analytical report")

            response = self.analysis_chain.invoke(messages)

            if isinstance(response, dict):
                report = AnalysisReport.model_validate(response)
            else:
                report = response

            if not isinstance(report, AnalysisReport):
                raise TypeError(
                    "Gemini returned an invalid analysis response."
                )

            report = report.model_copy(
                update={"topic": topic}
            )

            report = self._filter_report_sources(
                report,
                research_report,
            )

            logger.info(
                "Analysis completed: %d insights, %d trends, "
                "%d contradictions",
                len(report.key_insights),
                len(report.trends),
                len(report.contradictions),
            )

            return report

        except Exception:
            logger.exception("Analyst Agent execution failed")
            raise


def run_analysis(
    research_report: ResearchReport,
) -> AnalysisReport:
    """Convenience function for running the Analyst Agent."""

    agent = AnalystAgent()
    return agent.run(research_report)
