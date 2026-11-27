
from app.graph.edges import (
    route_after_research,
    route_after_analyst,
    route_after_writer,
    route_after_review,
)


def test_research_routes_to_analyst():
    state = {"workflow_status": "running"}

    assert route_after_research(state) == "analyst"


def test_failed_research_ends_workflow():
    state = {"workflow_status": "failed"}

    assert route_after_research(state) == "end"


def test_analyst_routes_to_writer():
    state = {"workflow_status": "running"}

    assert route_after_analyst(state) == "writer"


def test_writer_routes_to_reviewer():
    state = {"workflow_status": "running"}

    assert route_after_writer(state) == "reviewer"


def test_approved_report_ends_workflow():
    state = {"workflow_status": "completed"}

    assert route_after_review(state) == "end"


def test_rejected_report_routes_to_writer_when_revisions_remain():
    state = {
        "workflow_status": "needs_revision",
        "revision_count": 0,
        "max_revisions": 2,
    }

    assert route_after_review(state) == "writer"


def test_rejected_report_ends_when_revision_limit_reached():
    state = {
        "workflow_status": "rejected",
        "revision_count": 2,
        "max_revisions": 2,
    }

    assert route_after_review(state) == "end"


def test_failed_review_ends_workflow():
    state = {"workflow_status": "failed"}

    assert route_after_review(state) == "end"
