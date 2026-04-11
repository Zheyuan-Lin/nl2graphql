"""Tests for QueryUnderstandingAgent (reuses graphql.flat / graphql.nested)."""

import pytest

from agents.base import AgentContext
from agents.understanding import QueryUnderstandingAgent


@pytest.fixture
def agent():
    return QueryUnderstandingAgent(config={"verbose": False})


def test_simple_query(agent):
    """Age range + subject entity via extract_query_conditions + decompose."""
    context = AgentContext(
        user_query="Male subjects between 0 and 18 years of age",
        schema_info={},
    )
    result = agent.execute(context)
    assert result.success
    assert result.data is not None
    assert "subject" in result.data["entities"]
    assert len(result.data["conditions"]) >= 1
    assert result.confidence > 0.5


def test_complex_query(agent):
    """Multi-entity / keyword-heavy query."""
    context = AgentContext(
        user_query=(
            "Show subjects older than 18 with neuroblastoma who received induction therapy"
        ),
        schema_info={},
    )
    result = agent.execute(context)
    assert result.success
    assert result.data is not None
    assert result.data["complexity"] in ["moderate", "complex"]
    assert len(result.data["keywords"]) > 0


def test_intent_detection(agent):
    """Intent classification."""
    r1 = agent.execute(AgentContext(user_query="How many male patients?", schema_info={}))
    assert r1.success and r1.data is not None
    assert r1.data["intent"] == "count"

    r2 = agent.execute(AgentContext(user_query="Show Asian subjects", schema_info={}))
    assert r2.success and r2.data is not None
    assert r2.data["intent"] == "list"
