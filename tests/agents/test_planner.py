"""Tests for QueryPlannerAgent."""

from agents.base import AgentContext
from agents.planner import QueryPlannerAgent


def test_planner_builds_plan():
    agent = QueryPlannerAgent(config={"verbose": False})
    context = AgentContext(
        user_query="test",
        schema_info={},
        metadata={
            "analysis": {"keywords": ["x"], "conditions": []},
            "navigation": {
                "suggested_structure": "nested",
                "paths": {"a": []},
                "entry_point": "subject",
            },
        },
    )
    r = agent.execute(context)
    assert r.success and r.data is not None
    assert r.data["use_nested"] is True
    assert r.data["compose"] == "AND"


def test_planner_requires_prior_agents():
    agent = QueryPlannerAgent()
    context = AgentContext(user_query="x", schema_info={}, metadata={})
    r = agent.execute(context)
    assert not r.success
