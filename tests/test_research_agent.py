
import pytest

from app.agents.research_agent import ResearchAgent


def test_deduplicate_search_results():
    """Duplicate URLs should be removed."""

    results = [
        {
            "title": "Source One",
            "url": "https://example.com/one",
            "content": "Content one",
        },
        {
            "title": "Duplicate Source",
            "url": "https://example.com/one",
            "content": "Duplicate content",
        },
        {
            "title": "Source Two",
            "url": "https://example.com/two",
            "content": "Content two",
        },
    ]

    unique_results = ResearchAgent._deduplicate_results(results)

    assert len(unique_results) == 2

    urls = [item["url"] for item in unique_results]

    assert urls == [
        "https://example.com/one",
        "https://example.com/two",
    ]


def test_empty_research_topic():
    """Empty research topics should be rejected."""

    agent = object.__new__(ResearchAgent)

    with pytest.raises(ValueError, match="cannot be empty"):
        agent.run("   ")


def test_research_topic_length_limit():
    """Topics exceeding 500 characters should be rejected."""

    agent = object.__new__(ResearchAgent)

    with pytest.raises(ValueError, match="500 characters"):
        agent.run("A" * 501)


def test_search_result_deduplication_empty_list():
    """Empty search results should return an empty list."""

    results = ResearchAgent._deduplicate_results([])

    assert results == []
