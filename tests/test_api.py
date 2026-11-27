
from fastapi.testclient import TestClient

from app.main import app
from app.api import routes


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "AgentFlow"
    assert response.json()["docs"] == "/docs"


def test_health_endpoint():
    response = client.get("/api/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["application"] == "AgentFlow"


def test_research_endpoint(monkeypatch):
    fake_result = {
        "topic": "Impact of AI agents",
        "workflow_status": "completed",
        "revision_count": 1,
        "agent_status": {
            "research": "completed",
            "analyst": "completed",
            "writer": "completed",
            "reviewer": "completed",
        },
        "research_report": None,
        "analysis_report": None,
        "writer_report": None,
        "review_report": None,
        "execution_history": [
            {
                "agent": "research",
                "status": "completed",
                "details": "Test research",
                "timestamp": "2026-01-01T00:00:00+00:00",
            }
        ],
        "errors": [],
    }

    def mock_run_workflow(topic, max_revisions=None):
        assert topic == "Impact of AI agents"
        assert max_revisions == 2

        return fake_result

    monkeypatch.setattr(
        routes,
        "run_workflow",
        mock_run_workflow,
    )

    response = client.post(
        "/api/research",
        json={
            "topic": "Impact of AI agents",
            "max_revisions": 2,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["workflow_status"] == "completed"
    assert data["revision_count"] == 1
    assert data["agent_status"]["research"] == "completed"


def test_stream_research_endpoint_formats_sse_events(monkeypatch):
    def mock_stream_workflow(topic, max_revisions=None):
        assert topic == "AI Agents"
        assert max_revisions == 2
        yield {
            "event": "progress",
            "data": {
                "type": "agent_status",
                "agent": "research",
                "status": "running",
            },
        }
        yield {
            "event": "complete",
            "data": {"workflow_status": "completed"},
        }

    monkeypatch.setattr(
        routes,
        "stream_workflow",
        mock_stream_workflow,
    )

    response = client.post(
        "/api/research/stream",
        json={"topic": "AI Agents", "max_revisions": 2},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text == (
        'event: progress\n'
        'data: {"type": "agent_status", "agent": "research", '
        '"status": "running"}\n\n'
        'event: complete\n'
        'data: {"workflow_status": "completed"}\n\n'
    )


def test_research_endpoint_trims_topic(monkeypatch):
    def mock_run_workflow(topic, max_revisions=None):
        assert topic == "AI Agents"

        return {
            "topic": topic,
            "workflow_status": "completed",
            "revision_count": 0,
            "agent_status": {},
            "research_report": None,
            "analysis_report": None,
            "writer_report": None,
            "review_report": None,
            "execution_history": [],
            "errors": [],
        }

    monkeypatch.setattr(
        routes,
        "run_workflow",
        mock_run_workflow,
    )

    response = client.post(
        "/api/research",
        json={"topic": "  AI Agents  "},
    )

    assert response.status_code == 200
    assert response.json()["topic"] == "AI Agents"


def test_research_endpoint_rejects_empty_topic():
    response = client.post(
        "/api/research",
        json={"topic": "   "},
    )

    assert response.status_code == 422


def test_research_endpoint_rejects_topic_over_500_chars():
    response = client.post(
        "/api/research",
        json={"topic": "A" * 501},
    )

    assert response.status_code == 422


def test_research_endpoint_rejects_invalid_revision_limit():
    response = client.post(
        "/api/research",
        json={
            "topic": "AI Agents",
            "max_revisions": 10,
        },
    )

    assert response.status_code == 422


def test_research_endpoint_handles_workflow_error(monkeypatch):
    def mock_run_workflow(topic, max_revisions=None):
        raise RuntimeError("Simulated workflow failure")

    monkeypatch.setattr(
        routes,
        "run_workflow",
        mock_run_workflow,
    )

    response = client.post(
        "/api/research",
        json={"topic": "AI Agents"},
    )

    assert response.status_code == 500
    assert "unexpected error" in response.json()["detail"]
