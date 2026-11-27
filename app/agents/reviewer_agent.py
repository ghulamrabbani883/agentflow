
import json
from urllib.parse import urlsplit, urlunsplit

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.llm import get_llm
from app.core.logging import get_logger
from app.prompts.reviewer_prompt import (
    REVIEWER_HUMAN_PROMPT,
    REVIEWER_SYSTEM_PROMPT,
)
from app.schemas.analysis_schema import AnalysisReport
from app.schemas.research_schema import ResearchReport
from app.schemas.review_schema import ReviewReport
from app.schemas.writer_schema import WriterReport


logger = get_logger(__name__)

APPROVAL_THRESHOLD = 80
MAX_WRITER_CONTENT_CHARS = 25000


class ReviewerAgent:
    def __init__(self):
        self.llm = get_llm("reviewer")
        self.review_chain = self.llm.with_structured_output(
            ReviewReport,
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
            "research_limitations": report.research_limitations,
            "sources": [
                {
                    "title": source.title,
                    "url": str(source.url),
                    "content": source.content[:2000],
                    "relevance_score": source.relevance_score,
                }
                for source in report.sources[:10]
            ],
        }

        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def _prepare_analysis_context(
        report: AnalysisReport,
    ) -> str:
        return report.model_dump_json(indent=2)

    @staticmethod
    def _prepare_writer_context(
        report: WriterReport,
    ) -> str:
        data = report.model_dump(mode="json")

        data["markdown_content"] = (
            report.markdown_content[:MAX_WRITER_CONTENT_CHARS]
        )

        return json.dumps(data, ensure_ascii=False, indent=2)

    @classmethod
    def _filter_review_sources(
        cls,
        report: ReviewReport,
        allowed_sources: dict[str, str],
    ) -> ReviewReport:
        filtered_issues = []

        for issue in report.issues:
            valid_urls = []
            seen = set()

            for url in issue.source_urls:
                normalized = cls._normalize_url(url)
                canonical = allowed_sources.get(normalized)

                if canonical and normalized not in seen:
                    valid_urls.append(canonical)
                    seen.add(normalized)

            filtered_issues.append(
                issue.model_copy(
                    update={"source_urls": valid_urls}
                )
            )

        return report.model_copy(
            update={"issues": filtered_issues}
        )

    @staticmethod
    def _enforce_approval_policy(
        report: ReviewReport,
    ) -> ReviewReport:
        """
        Enforce deterministic approval rules.

        The model must recommend approval, the score must meet
        the threshold, and no critical issues may remain.
        """

        has_critical_issues = any(
            issue.severity == "critical"
            for issue in report.issues
        )

        approved = (
            report.approved
            and report.overall_score >= APPROVAL_THRESHOLD
            and not has_critical_issues
        )

        if not approved and report.approved:
            reasons = []

            if report.overall_score < APPROVAL_THRESHOLD:
                reasons.append(
                    f"Score is below the required "
                    f"{APPROVAL_THRESHOLD}/100 threshold."
                )

            if has_critical_issues:
                reasons.append(
                    "One or more critical issues remain unresolved."
                )

            return report.model_copy(
                update={
                    "approved": False,
                    "approval_reason": (
                        report.approval_reason
                        + " Automatic review policy: "
                        + " ".join(reasons)
                    ),
                }
            )

        return report

    def run(
        self,
        research_report: ResearchReport,
        analysis_report: AnalysisReport,
        writer_report: WriterReport,
    ) -> ReviewReport:

        if not isinstance(research_report, ResearchReport):
            raise TypeError(
                "research_report must be a ResearchReport."
            )

        if not isinstance(analysis_report, AnalysisReport):
            raise TypeError(
                "analysis_report must be an AnalysisReport."
            )

        if not isinstance(writer_report, WriterReport):
            raise TypeError(
                "writer_report must be a WriterReport."
            )

        topics = {
            research_report.topic.strip(),
            analysis_report.topic.strip(),
        }

        if len(topics) != 1:
            raise ValueError(
                "Research and analysis topics must match."
            )

        topic = research_report.topic.strip()

        if not topic:
            raise ValueError("Research topic cannot be empty.")

        logger.info("Reviewer Agent started")
        logger.info("Reviewing report for: %s", topic)

        research_context = self._prepare_research_context(
            research_report
        )

        analysis_context = self._prepare_analysis_context(
            analysis_report
        )

        writer_context = self._prepare_writer_context(
            writer_report
        )

        messages = [
            SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
            HumanMessage(
                content=REVIEWER_HUMAN_PROMPT.format(
                    research_context=research_context,
                    analysis_context=analysis_context,
                    writer_context=writer_context,
                )
            ),
        ]

        try:
            logger.info("Evaluating report quality")

            response = self.review_chain.invoke(messages)

            if isinstance(response, dict):
                review = ReviewReport.model_validate(response)
            else:
                review = response

            if not isinstance(review, ReviewReport):
                raise TypeError(
                    "Gemini returned an invalid ReviewReport."
                )

            review = review.model_copy(
                update={"topic": topic}
            )

            review = self._filter_review_sources(
                review,
                self._allowed_sources(research_report),
            )

            review = self._enforce_approval_policy(review)

            logger.info(
                "Review completed: approved=%s, score=%d",
                review.approved,
                review.overall_score,
            )

            return review

        except Exception:
            logger.exception("Reviewer Agent execution failed")
            raise


def run_review(
    research_report: ResearchReport,
    analysis_report: AnalysisReport,
    writer_report: WriterReport,
) -> ReviewReport:
    agent = ReviewerAgent()

    return agent.run(
        research_report,
        analysis_report,
        writer_report,
    )
