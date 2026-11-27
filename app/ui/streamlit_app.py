
import os

import requests
import streamlit as st
import json

API_BASE_URL = os.getenv("AGENTFLOW_API_URL")

if not API_BASE_URL:
    try:
        API_BASE_URL = st.secrets["AGENTFLOW_API_URL"]
    except (KeyError, FileNotFoundError):
        API_BASE_URL = "http://localhost:8000"

API_BASE_URL = API_BASE_URL.rstrip("/")

RESEARCH_ENDPOINT = f"{API_BASE_URL}/api/research"
STREAM_ENDPOINT = f"{API_BASE_URL}/api/research/stream"
HEALTH_ENDPOINT = f"{API_BASE_URL}/api/health"

st.set_page_config(
    page_title="AgentFlow | AI Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)


def check_api_health():
    try:
        response = requests.get(
            HEALTH_ENDPOINT,
            timeout=5,
        )

        response.raise_for_status()
        return True, response.json()

    except requests.RequestException as error:
        return False, str(error)


def execute_research(topic, max_revisions):
    response = requests.post(
        RESEARCH_ENDPOINT,
        json={
            "topic": topic,
            "max_revisions": max_revisions,
        },
        timeout=900,
    )

    response.raise_for_status()

    return response.json()


def render_agent_status(statuses):
    st.subheader("Agent Execution Status")

    agent_names = {
        "research": "Research Agent",
        "analyst": "Analyst Agent",
        "writer": "Writer Agent",
        "reviewer": "Reviewer Agent",
    }

    columns = st.columns(4)

    for column, (agent_key, agent_name) in zip(
        columns,
        agent_names.items(),
    ):
        status = statuses.get(agent_key, "pending")

        with column:
            if status == "completed":
                st.success(f"✓ {agent_name}")

            elif status == "failed":
                st.error(f"✗ {agent_name}")

            else:
                st.info(f"○ {agent_name}")

            st.caption(f"Status: {status.title()}")


def render_research_report(report):
    st.subheader("Research Report")

    if not report:
        st.info("Research report is not available.")
        return

    st.markdown(f"**Research mode:** `{report['research_mode']}`")
    st.markdown(report["summary"])

    st.markdown("### Key Findings")

    for index, finding in enumerate(
        report.get("key_findings", []),
        start=1,
    ):
        with st.expander(
            f"{index}. {finding['title']} "
            f"({finding['importance'].title()} importance)"
        ):
            st.write(finding["description"])
            st.markdown(f"**Evidence:** {finding['evidence']}")

            for url in finding.get("source_urls", []):
                st.markdown(f"- [Source]({url})")

    st.markdown("### Important Observations")

    for observation in report.get("important_observations", []):
        st.markdown(f"- {observation}")

    st.markdown("### Information Gaps")

    for gap in report.get("information_gaps", []):
        st.markdown(f"- {gap}")

    st.markdown("### Research Sources")

    for source in report.get("sources", []):
        st.markdown(
            f"- [{source['title']}]({source['url']})"
        )


def render_analysis_report(report):
    st.subheader("Analytical Report")

    if not report:
        st.info("Analysis report is not available.")
        return

    st.metric(
        "Overall Confidence",
        f"{report['overall_confidence'] * 100:.1f}%",
    )

    st.markdown("### Executive Summary")
    st.write(report["executive_summary"])

    st.markdown("### Key Insights")

    for insight in report.get("key_insights", []):
        with st.expander(insight["title"]):
            st.write(insight["insight"])
            st.markdown(f"**Reasoning:** {insight['reasoning']}")
            st.markdown(
                f"**Evidence:** {insight['evidence_summary']}"
            )
            st.markdown(
                f"**Implication:** {insight['implication']}"
            )
            st.caption(
                f"Confidence: {insight['confidence'].title()}"
            )

    st.markdown("### Emerging Trends")

    for trend in report.get("trends", []):
        st.markdown(
            f"- **{trend['name']}** — {trend['description']} "
            f"({trend['direction']})"
        )

    st.markdown("### Contradictions")

    for contradiction in report.get("contradictions", []):
        with st.expander(contradiction["topic"]):
            st.write(contradiction["assessment"])

            for claim in contradiction.get(
                "conflicting_claims",
                [],
            ):
                st.markdown(f"- {claim}")

    st.markdown("### Strategic Implications")

    for item in report.get("strategic_implications", []):
        st.markdown(f"**{item['implication']}**")
        st.write(item["rationale"])

    st.markdown("### Research Gaps")

    for gap in report.get("research_gaps", []):
        st.markdown(f"**{gap['gap']}**")
        st.write(gap["why_it_matters"])
        st.caption(f"Follow-up: {gap['suggested_follow_up']}")


def render_review_report(report):
    st.subheader("Reviewer Evaluation")

    if not report:
        st.info("Review report is not available.")
        return

    if report["approved"]:
        st.success("Report approved by Reviewer Agent.")
    else:
        st.error("Report was not approved.")

    col1, col2 = st.columns(2)

    col1.metric(
        "Overall Review Score",
        f"{report['overall_score']}/100",
    )

    col2.metric(
        "Revision Decision",
        "Approved" if report["approved"] else "Rejected",
    )

    st.markdown("### Reviewer Summary")
    st.write(report["reviewer_summary"])

    st.markdown("### Approval Reason")
    st.write(report["approval_reason"])

    st.markdown("### Evaluation Criteria")

    for criterion in report.get("criteria", []):
        st.markdown(
            f"**{criterion['name'].replace('_', ' ').title()}**"
            f" — {criterion['score']}/100"
        )
        st.caption(criterion["feedback"])

    st.markdown("### Review Issues")

    issues = report.get("issues", [])

    if not issues:
        st.success("No review issues reported.")

    for issue in issues:
        with st.expander(
            f"{issue['severity'].upper()}: {issue['title']}"
        ):
            st.write(issue["description"])
            st.markdown(
                f"**Affected section:** {issue['affected_section']}"
            )
            st.markdown(f"**Suggested fix:** {issue['suggested_fix']}")

    st.markdown("### Revision Instructions")

    for instruction in report.get("revision_instructions", []):
        st.markdown(f"- {instruction}")

    st.markdown("### Strengths")

    for strength in report.get("strengths", []):
        st.markdown(f"- {strength}")


def render_execution_history(history):
    st.subheader("Execution History")

    if not history:
        st.info("No execution history available.")
        return

    for event in history:
        timestamp = event.get("timestamp", "")

        st.markdown(
            f"**{event['agent'].title()}** — "
            f"`{event['status']}`"
        )

        if event.get("details"):
            st.caption(event["details"])

        if timestamp:
            st.caption(timestamp)


def render_result(result):
    st.markdown("---")
    st.header("Research Results")

    status = result["workflow_status"]

    if status == "completed":
        st.success("Research workflow completed successfully.")

    elif status == "rejected":
        st.warning(
            "Research completed, but the report did not pass "
            "the review process."
        )

    else:
        st.error("Research workflow failed.")

    st.markdown(f"**Topic:** {result['topic']}")
    st.markdown(
        f"**Revisions performed:** {result['revision_count']}"
    )

    render_agent_status(result.get("agent_status", {}))

    tabs = st.tabs(
        [
            "Final Report",
            "Research",
            "Analysis",
            "Review",
            "Execution History",
            "Raw JSON",
        ]
    )

    with tabs[0]:
        writer_report = result.get("writer_report")

        if writer_report:
            st.markdown(
                writer_report["markdown_content"],
                unsafe_allow_html=False,
            )

            st.download_button(
                label="Download Markdown Report",
                data=writer_report["markdown_content"],
                file_name="agentflow_research_report.md",
                mime="text/markdown",
            )
        else:
            st.info("No final report was generated.")

    with tabs[1]:
        render_research_report(result.get("research_report"))

    with tabs[2]:
        render_analysis_report(result.get("analysis_report"))

    with tabs[3]:
        render_review_report(result.get("review_report"))

    with tabs[4]:
        render_execution_history(
            result.get("execution_history", [])
        )

        errors = result.get("errors", [])

        if errors:
            st.error("Workflow Errors")

            for error in errors:
                st.code(error)

    with tabs[5]:
        st.json(result)


# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------

with st.sidebar:
    st.title("🔬 AgentFlow")

    st.caption("Multi-Agent AI Research Assistant")

    st.markdown("---")

    api_healthy, health_data = check_api_health()

    if api_healthy:
        st.success("Backend connected")
        st.caption(
            f"Environment: {health_data.get('environment', 'unknown')}"
        )
    else:
        st.error("Backend unavailable")
        st.caption(str(health_data))

    st.markdown("---")

    st.markdown("### Agent Architecture")

    st.markdown(
        """
        1. 🔎 Research Agent
        2. 📊 Analyst Agent
        3. ✍️ Writer Agent
        4. 🛡️ Reviewer Agent
        """
    )

    st.markdown("---")

    max_revisions = st.slider(
        "Maximum Writer Revisions",
        min_value=0,
        max_value=5,
        value=2,
    )

    st.caption(f"API endpoint: {API_BASE_URL}")


# ---------------------------------------------------------
# Main page
# ---------------------------------------------------------

st.title("AgentFlow")
st.subheader("Multi-Agent AI Research Assistant")

st.write(
    "Research complex topics using independent AI agents, "
    "analytical reasoning, report generation, and automated review."
)

st.markdown("---")

with st.form("research_form"):
    topic = st.text_area(
        "Enter your research topic",
        placeholder=(
            "Example: Impact of AI agents on software engineering"
        ),
        height=120,
        max_chars=500,
    )

    submitted = st.form_submit_button(
        "🚀 Start Research",
        type="primary",
        use_container_width=True,
    )


if submitted:
    if not topic.strip():
        st.warning("Please enter a research topic.")

    elif not api_healthy:
        st.error(
            "Cannot connect to the backend. "
            "Start the FastAPI server first."
        )

    else:
        with st.status(
            "AgentFlow is running...",
            expanded=True,
        ) as workflow_status:
            progress_placeholder = st.empty()
            agent_statuses = {}
            final_result = None

            try:
                response = requests.post(
                    RESEARCH_STREAM_ENDPOINT,
                    json={
                        "topic": topic,
                        "max_revisions": max_revisions,
                    },
                    stream=True,
                    timeout=(10, 900),
                )

                response.raise_for_status()

                current_event = None
                data_buffer = []

                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        if current_event and data_buffer:
                            payload = json.loads("\n".join(data_buffer))

                            if current_event == "progress":
                                agent = payload.get("agent", "unknown")
                                status = payload.get("status", "unknown")

                                agent_statuses[agent] = status

                                labels = {
                                    "research": "Research Agent",
                                    "analyst": "Analyst Agent",
                                    "writer": "Writer Agent",
                                    "reviewer": "Reviewer Agent",
                                }

                                progress_text = "\n".join(
                                    f"- **{labels.get(name, name)}:** {state}"
                                    for name, state in agent_statuses.items()
                                )

                                progress_placeholder.markdown(progress_text)

                            elif current_event == "error":
                                st.error(
                                    payload.get(
                                        "message",
                                        "Workflow execution failed.",
                                    )
                                )

                            elif current_event == "complete":
                                final_result = payload

                        current_event = None
                        data_buffer = []
                        continue

                    if line.startswith("event:"):
                        current_event = line[len("event:"):].strip()

                    elif line.startswith("data:"):
                        data_buffer.append(line[len("data:"):].strip())

                if final_result is None:
                    raise RuntimeError(
                        "Stream ended without a completion event."
                    )

                st.session_state["agentflow_result"] = final_result

                if final_result.get("workflow_status") == "completed":
                    workflow_status.update(
                        label="Research completed successfully!",
                        state="complete",
                        expanded=False,
                    )
                else:
                    workflow_status.update(
                        label="Workflow finished with issues.",
                        state="error",
                        expanded=True,
                    )

            except requests.RequestException as exc:
                workflow_status.update(
                    label="Unable to connect to AgentFlow API.",
                    state="error",
                )
                st.error(f"API request failed: {exc}")

            except Exception as exc:
                workflow_status.update(
                    label="Unexpected workflow error.",
                    state="error",
                )
                st.error(str(exc))



if "agentflow_result" in st.session_state:
    render_result(st.session_state["agentflow_result"])
