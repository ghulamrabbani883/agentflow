# AgentFlow — Multi-Agent AI Research Assistant

**An AI-powered research assistant that autonomously researches, analyzes, writes, and reviews comprehensive research reports using a multi-agent architecture.**

![Python](https://img.shields.io/badge/Python-3.12+-blue?logo=python)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-green)
![LangChain](https://img.shields.io/badge/LangChain-Framework-1C3C3C?logo=langchain)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit)
![Gemini](https://img.shields.io/badge/Google-Gemini-8E75B2?logo=googlegemini)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Overview

AgentFlow is a multi-agent AI research assistant designed to automate the end-to-end research and report-generation process.

Instead of relying on a single LLM call, AgentFlow coordinates four specialized AI agents. Each agent is responsible for a specific stage of the research pipeline, and they collaborate through a shared state managed by LangGraph.

The system also includes an iterative review mechanism: if a generated report does not meet the required quality standards, the Reviewer Agent sends feedback to the Writer Agent for revision.

Users can monitor the workflow through a Streamlit interface with real-time progress updates powered by Server-Sent Events (SSE).

## Key Features

- **Multi-Agent Architecture:** Four specialized agents collaborate to produce research reports.
- **Web Research:** Uses Tavily to retrieve relevant information from the web.
- **Evidence-Grounded Analysis:** Extracts insights, trends, contradictions, and information gaps from collected research.
- **Automated Report Generation:** Produces structured research reports with references.
- **AI-Powered Review:** Evaluates reports for factual accuracy, evidence quality, citation integrity, completeness, and analytical depth.
- **Iterative Refinement:** Automatically sends rejected reports back to the Writer Agent for improvement.
- **Real-Time Progress:** Streams agent execution updates using Server-Sent Events.
- **Configurable Revisions:** Controls how many times a report can be revised.
- **Structured Outputs:** Uses Pydantic schemas to validate agent responses.
- **API Backend:** Exposes research functionality through FastAPI.
- **Interactive Frontend:** Provides a Streamlit interface for submitting topics and exploring generated reports.
- **Automated Tests:** Includes tests for agents, graph orchestration, API endpoints, and workflow behavior.

## Architecture

AgentFlow follows a modular multi-agent architecture built around LangGraph.

```mermaid
flowchart TD
    A[User submits research topic] --> B[FastAPI]
    B --> C[LangGraph Workflow]

    C --> D[Research Agent]
    D --> E[Analyst Agent]
    E --> F[Writer Agent]
    F --> G[Reviewer Agent]

    G -->|Approved| H[Final Research Report]
    G -->|Needs Revision| F
    G -->|Revision Limit Reached| I[Rejected Report]

    C -.-> J[Shared Workflow State]
    J -.-> D
    J -.-> E
    J -.-> F
    J -.-> G

    H --> K[Streamlit Frontend]
    I --> K
```

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Research Agent | Plans search queries, retrieves web sources, extracts findings, and synthesizes research. |
| Analyst Agent | Identifies key insights, trends, contradictions, evidence strength, and information gaps. |
| Writer Agent | Generates a structured research report using research and analytical outputs. |
| Reviewer Agent | Evaluates the report and either approves it or provides revision instructions. |

### Workflow Execution

1. The user submits a research topic.
2. The Research Agent creates search queries and retrieves relevant information using Tavily.
3. The Analyst Agent evaluates the collected research and generates analytical insights.
4. The Writer Agent creates a structured research report.
5. The Reviewer Agent evaluates the report against predefined quality criteria.
6. If approved, the workflow completes.
7. If rejected and revisions remain, the Writer Agent receives feedback and generates an improved report.
8. The workflow terminates when the report is approved, the revision limit is reached, or an agent fails.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| LangChain | LLM integration, prompts, tools, and structured outputs |
| LangGraph | Multi-agent orchestration and workflow management |
| Google Gemini | Large language models |
| Tavily | Web search and research retrieval |
| Pydantic | Data validation and structured schemas |
| FastAPI | REST API and SSE streaming |
| Streamlit | Interactive user interface |
| Pytest | Automated testing |

## Project Structure

```text
agentflow/
│
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   │
│   ├── ui/
│   │   └── streamlit_app.py
│   │
│   ├── agents/
│   │   ├── research_agent.py
│   │   ├── analyst_agent.py
│   │   ├── writer_agent.py
│   │   └── reviewer_agent.py
│   │
│   ├── graph/
│   │   ├── state.py
│   │   ├── nodes.py
│   │   ├── edges.py
│   │   └── workflow.py
│   │
│   ├── tools/
│   │   └── search_tool.py
│   │
│   ├── prompts/
│   │   ├── research_prompt.py
│   │   ├── analyst_prompt.py
│   │   ├── writer_prompt.py
│   │   └── reviewer_prompt.py
│   │
│   ├── schemas/
│   │   ├── research_schema.py
│   │   ├── analysis_schema.py
│   │   ├── writer_schema.py
│   │   ├── review_schema.py
│   │   └── api_schema.py
│   │
│   └── core/
│       ├── config.py
│       ├── logging.py
│       └── llm.py
│
├── tests/
│
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or higher
- Google Gemini API key
- Tavily API key

Obtain API keys:

- Google AI Studio: https://aistudio.google.com/
- Tavily: https://tavily.com/

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/agentflow.git

cd agentflow
```

### 2. Create a Virtual Environment

**macOS / Linux**

```bash
python3 -m venv venv

source venv/bin/activate
```

**Windows**

```bash
python -m venv venv

venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your local environment file:

```bash
cp .env.example .env
```

Configure the following values:

```env
# Application
APP_NAME=AgentFlow
APP_ENV=development
LOG_LEVEL=INFO

# API Keys
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key

# Default Gemini Model
GEMINI_MODEL=your_available_gemini_model

# Agent-Specific Models
RESEARCH_PLANNER_MODEL=your_planner_model
RESEARCH_SYNTHESIS_MODEL=your_research_model
ANALYST_MODEL=your_analyst_model
WRITER_MODEL=your_writer_model
REVIEWER_MODEL=your_reviewer_model

# Search Configuration
MAX_SEARCH_QUERIES=3
SEARCH_RESULTS_PER_QUERY=5
ALLOW_KNOWLEDGE_ONLY_FALLBACK=true

# Workflow Configuration
MAX_REVISIONS=2
MAX_GRAPH_STEPS=15

# Request Configuration
REQUEST_TIMEOUT_SECONDS=180
```

Use model identifiers available to your Google AI Studio account. The agent-specific model settings are optional; when omitted, the application can fall back to the default model.

**Security:** Never commit `.env` or expose API keys in source code, logs, screenshots, or public repositories.

## Running AgentFlow

### Option 1: Run the Complete Application

Start the FastAPI backend:

```bash
uvicorn app.main:app --reload
```

The API will be available at:

```text
http://localhost:8000
```

Open another terminal and start Streamlit:

```bash
streamlit run app/ui/streamlit_app.py
```

The frontend will be available at:

```text
http://localhost:8501
```

### Option 2: Run the Research Workflow

If the standalone workflow runner is configured:

```bash
python run.py
```

Alternatively, use the analysis runner if available in your checkout:

```bash
python run_analysis.py --topic "Impact of AI agents on software engineering"
```

## API Documentation

FastAPI provides interactive API documentation.

```text
http://localhost:8000/docs
```

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/api/health` | Health check |
| POST | `/api/research` | Execute a complete research workflow |
| POST | `/api/research/stream` | Execute research with real-time SSE updates |

### Example Research Request

```bash
curl -X POST http://localhost:8000/api/research \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Impact of AI agents on software engineering",
    "max_revisions": 2
  }'
```

### Real-Time Streaming

AgentFlow uses Server-Sent Events to stream workflow progress.

```bash
curl -N -X POST \
  http://localhost:8000/api/research/stream \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Impact of AI agents on software engineering",
    "max_revisions": 2
  }'
```

Progress events include:

- Agent started
- Agent completed
- Agent failed
- Revision progress
- Workflow completion

This allows the frontend to display workflow progress without waiting for the complete research report.

## Quality Assurance and Review

The Reviewer Agent evaluates generated reports using seven criteria:

| Evaluation Criterion | Description |
|---|---|
| Factual Accuracy | Checks factual consistency against available evidence. |
| Evidence Quality | Evaluates the quality and relevance of supporting evidence. |
| Citation Integrity | Checks whether references correspond to retrieved sources. |
| Completeness | Evaluates coverage of the research topic. |
| Analytical Depth | Evaluates the depth of insights and analysis. |
| Clarity and Structure | Evaluates readability and report organization. |
| Consistency | Checks consistency across the report. |

The reviewer uses a configurable approval threshold and can request revisions when quality requirements are not met.

**Note:** Source URL validation and citation filtering help establish citation integrity, but they do not independently prove that every cited source supports the associated claim.

## Error Handling and Reliability

AgentFlow incorporates several safeguards:

- Structured output validation using Pydantic.
- Source URL validation and deduplication.
- Bounded research context to control prompt size.
- Configurable workflow revision limits.
- LangGraph recursion limits.
- Agent-level error handling and execution history.
- Explicit research limitations and knowledge-only fallback labeling.
- Prompt-injection-aware handling of retrieved web content.

External LLM and search providers can experience rate limits, quota exhaustion, and temporary service outages. These conditions are surfaced through workflow error handling rather than treated as successful research.

## Testing

Run the automated test suite:

```bash
pytest -q
```

Run tests with verbose output:

```bash
pytest -v
```

The test suite covers:

- Agent behavior and structured outputs.
- Workflow state transitions.
- Conditional graph routing.
- Reviewer approval and revision decisions.
- Workflow termination and error handling.
- FastAPI endpoints and request validation.

## Deployment

The intended deployment architecture separates the frontend and backend.

| Component | Suggested Platform |
|---|---|
| FastAPI backend | Render |
| Streamlit frontend | Streamlit Community Cloud |
| Source control | GitHub |

The Streamlit frontend should use the deployed FastAPI URL through the `AGENTFLOW_API_URL` environment variable or Streamlit secrets.

Deployment URLs will be added here after successful deployment:

- **Live Application:** Coming soon
- **API:** Coming soon
- **API Documentation:** Coming soon

## Future Improvements

- Persistent workflow checkpoints and resumable execution.
- Authentication and API rate limiting.
- Token usage tracking and cost optimization.
- More resilient retry and provider fallback strategies.
- Improved citation-to-claim verification.
- Concurrent workflow execution.
- Workflow observability and performance monitoring.
- Additional search providers and LLM integrations.
- Human-in-the-loop report approval.
- Docker-based deployment.

## Engineering Decisions

Some of the core design decisions behind AgentFlow:

**Why multiple agents?**

Separating research, analysis, writing, and review creates clear responsibilities and makes individual components easier to test and improve.

**Why LangGraph?**

The application needs conditional execution, shared state, revision loops, and controlled termination. LangGraph provides the orchestration primitives needed for these requirements.

**Why structured outputs?**

Structured Pydantic models provide predictable interfaces between agents and reduce the risk of downstream components receiving malformed responses.

**Why a reviewer feedback loop?**

A single generation pass may produce incomplete or weak reports. Iterative review gives the system an opportunity to improve its output based on explicit quality criteria.

**Why SSE?**

The frontend needs server-to-client progress updates. SSE provides a straightforward HTTP-based streaming approach without requiring a full-duplex WebSocket connection.

## Author

**YOUR NAME**

Software Engineer | AI Engineering | Multi-Agent Systems

- GitHub: https://github.com/YOUR_USERNAME
- LinkedIn: YOUR_LINKEDIN_URL

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.

---

**AgentFlow — From research to insight, autonomously.**