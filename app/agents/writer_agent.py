
import json
import re
from urllib.parse import urlsplit, urlunsplit

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.core.logging import get_logger
from app.prompts.writer_prompt import (
    WRITER_HUMAN_PROMPT,
    WRITER_SYSTEM_PROMPT,
)
from app.schemas.analysis_schema import AnalysisReport
from app.schemas.research_schema import ResearchReport
from app.schemas.review_schema import ReviewReport
from app.schemas.writer_schema import WriterReport


logger = get_logger(__name__)

MAX_SOURCE_CONTENT_CHARS = 2500
MAX_TOTAL_SOURCE_CHARS = 30000
MAX_PREVIOUS_REPORT_CHARS = 20000


class WriterAgent:
    """Generate research reports and revise them using reviewer feedback."""

    def __init__(self):
        self.llm = get_llm("writer")

        self.writer_chain = self.llm.with_structured_output(
            WriterReport,
            method="json_schema",
        )

    @staticmethod
    def _normalize_url(url: str) -> str:
        try:
            parsed = urlsplit(str(url).strip())

            if not parsed.scheme or not parsed.netloc:
                return str(url).strip().rstrip("/")

            return urlunsplit(
                (
                    parsed.scheme.lower(),
                    parsed.netloc.lower(),
                    parsed.path.rstrip("/"),
                    parsed.query,
                    "",
                )
            ).rstrip("/")

        except Exception:
            return str(url).strip().rstrip("/")

    @classmethod
    def _allowed_sources(
        cls,
        research_report: ResearchReport,
    ) -> dict[str, str]:
        return {
            cls._normalize_url(str(source.url)): str(source.url)
            for source in research_report.sources
        }

    @staticmethod
    def _prepare_research_context(
        report: ResearchReport,
    ) -> str:
        sources = []
        total_chars = 0

        for source in report.sources:
            if total_chars >= MAX_TOTAL_SOURCE_CHARS:
                break

            remaining = MAX_TOTAL_SOURCE_CHARS - total_chars
            content = source.content[
                :min(MAX_SOURCE_CONTENT_CHARS, remaining)
            ]

            total_chars += len(content)

            sources.append(
                {
                    "title": source.title,
                    "url": str(source.url),
                    "content": content,
                    "relevance_score": source.relevance_score,
                }
            )

        data = {
            "topic": report.topic,
            "research_mode": report.research_mode,
            "summary": report.summary,
            "key_findings": [
                finding.model_dump(mode="json")
                for finding in report.key_findings
            ],
            "important_observations": report.important_observations,
            "information_gaps": report.information_gaps,
            "limitations": report.research_limitations,
            "sources": sources,
        }

        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def _prepare_analysis_context(
        report: AnalysisReport,
    ) -> str:
        return report.model_dump_json(indent=2)

    @staticmethod
    def _prepare_review_context(
        review: ReviewReport | None,
    ) -> str:
        if review is None:
            return "No previous review exists. This is the initial draft."

        data = {
            "approved": review.approved,
            "overall_score": review.overall_score,
            "approval_reason": review.approval_reason,
            "reviewer_summary": review.reviewer_summary,
            "criteria": [
                criterion.model_dump(mode="json")
                for criterion in review.criteria
            ],
            "issues": [
                issue.model_dump(mode="json")
                for issue in review.issues
            ],
            "revision_instructions": review.revision_instructions,
        }

        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def _prepare_previous_report_context(
        report: WriterReport | None,
    ) -> str:
        if report is None:
            return "No previous report exists. Create the initial draft."

        content = report.markdown_content[:MAX_PREVIOUS_REPORT_CHARS]

        return (
            "PREVIOUS REPORT DRAFT:\n"
            f"{content}\n\n"
            "The previous report may be incomplete or contain issues. "
            "Improve it using the reviewer feedback."
        )

    @classmethod
    def _filter_urls(
        cls,
        urls: list[str],
        allowed_sources: dict[str, str],
    ) -> list[str]:
        filtered = []
        seen = set()

        for url in urls:
            normalized = cls._normalize_url(url)
            canonical = allowed_sources.get(normalized)

            if canonical and normalized not in seen:
                filtered.append(canonical)
                seen.add(normalized)

        return filtered

    @classmethod
    def _filter_report(
        cls,
        report: WriterReport,
        research_report: ResearchReport,
    ) -> WriterReport:
        allowed = cls._allowed_sources(research_report)

        sections = [
            section.model_copy(
                update={
                    "source_urls": cls._filter_urls(
                        section.source_urls,
                        allowed,
                    )
                }
            )
            for section in report.sections
        ]

        references = cls._filter_urls(
            report.references,
            allowed,
        )

        markdown = report.markdown_content

        markdown_links = re.findall(
            r"\[[^\]]+\]\((https?://[^)\s]+)\)",
            markdown,
        )

        for url in markdown_links:
            if cls._normalize_url(url) not in allowed:
                markdown = markdown.replace(
                    f"]({url})",
                    "](#unverified-reference-removed)",
                )

        return report.model_copy(
            update={
                "sections": sections,
                "references": references,
                "markdown_content": markdown,
            }
        )

    def run(
        self,
        research_report: ResearchReport,
        analysis_report: AnalysisReport,
        review_feedback: ReviewReport | None = None,
        previous_report: WriterReport | None = None,
    ) -> WriterReport:

        if not isinstance(research_report, ResearchReport):
            raise TypeError(
                "research_report must be a ResearchReport."
            )

        if not isinstance(analysis_report, AnalysisReport):
            raise TypeError(
                "analysis_report must be an AnalysisReport."
            )

        if review_feedback is not None and not isinstance(
            review_feedback,
            ReviewReport,
        ):
            raise TypeError(
                "review_feedback must be a ReviewReport or None."
            )

        if previous_report is not None and not isinstance(
            previous_report,
            WriterReport,
        ):
            raise TypeError(
                "previous_report must be a WriterReport or None."
            )

        if research_report.topic.strip() != analysis_report.topic.strip():
            raise ValueError(
                "Research and analysis topics must match."
            )

        if review_feedback is not None and review_feedback.approved:
            raise ValueError(
                "Cannot revise a report that has already been approved."
            )

        is_revision = review_feedback is not None

        logger.info(
            "Writer Agent started | Revision: %s",
            is_revision,
        )
        logger.info("Preparing report for: %s", research_report.topic)

        research_context = self._prepare_research_context(
            research_report
        )

        analysis_context = self._prepare_analysis_context(
            analysis_report
        )

        review_context = self._prepare_review_context(
            review_feedback
        )

        previous_report_context = self._prepare_previous_report_context(
            previous_report
        )

        messages = [
            SystemMessage(content=WRITER_SYSTEM_PROMPT),
            HumanMessage(
                content=WRITER_HUMAN_PROMPT.format(
                    research_context=research_context,
                    analysis_context=analysis_context,
                    review_context=review_context,
                    previous_report=previous_report_context,
                )
            ),
        ]

        try:
            response = self.writer_chain.invoke(messages)

            if isinstance(response, dict):
                report = WriterReport.model_validate(response)
            else:
                report = response

            if not isinstance(report, WriterReport):
                raise TypeError(
                    "Gemini returned an invalid WriterReport."
                )

            report = self._filter_report(
                report,
                research_report,
            )

            logger.info(
                "Report generated with %d sections and %d references",
                len(report.sections),
                len(report.references),
            )

            return report

        except Exception:
            logger.exception("Writer Agent execution failed")
            raise


def run_writer(
    research_report: ResearchReport,
    analysis_report: AnalysisReport,
    review_feedback: ReviewReport | None = None,
    previous_report: WriterReport | None = None,
) -> WriterReport:
    agent = WriterAgent()

    return agent.run(
        research_report=research_report,
        analysis_report=analysis_report,
        review_feedback=review_feedback,
        previous_report=previous_report,
    )
