"""Tests for SelfCorrectionAgent."""

from agents.base import AgentContext
from agents.self_correction import SelfCorrectionAgent


def test_self_correction_requires_llm():
    agent = SelfCorrectionAgent(llm_client=None)
    context = AgentContext(
        user_query="",
        schema_info={},
        metadata={
            "validation_errors": ["bad"],
            "pending_query": "query { x }",
            "pending_variables": {},
        },
    )
    r = agent.execute(context)
    assert not r.success
