"""Smoke tests for QueryGeneratorAgent."""

from agents.base import AgentContext
from agents.generator import QueryGeneratorAgent


def test_rule_based_generates_subject_query():
    agent = QueryGeneratorAgent(config={"verbose": False})
    context = AgentContext(
        user_query="Subjects between 0 and 18 years of age",
        schema_info={},
        metadata={
            "analysis": {
                "complexity": "simple",
                "conditions": [
                    {
                        "field": "age_at_censor_status",
                        "operator": "range",
                        "min": 0,
                        "max": 18,
                    }
                ],
            },
            "plan": {"use_nested": False, "entry_point": "subject"},
            "navigation": {"fields": {"subject": ["consortium", "sex"]}},
        },
    )
    r = agent.execute(context)
    assert r.success and r.data is not None
    assert "subject" in r.data["query"]
    assert "variables" in r.data
