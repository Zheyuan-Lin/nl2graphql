"""Tests for ValidatorAgent."""

from agents.base import AgentContext
from agents.validator import ValidatorAgent


def test_validator_passes_valid_query():
    agent = ValidatorAgent()
    context = AgentContext(
        user_query="",
        schema_info={},
        metadata={
            "pending_query": "query ($filter: JSON) { subject(filter: $filter) { sex } }",
            "pending_variables": {"filter": {}},
        },
    )
    r = agent.execute(context)
    assert r.success


def test_validator_rejects_empty():
    agent = ValidatorAgent()
    context = AgentContext(user_query="", schema_info={}, metadata={"pending_query": ""})
    r = agent.execute(context)
    assert not r.success
