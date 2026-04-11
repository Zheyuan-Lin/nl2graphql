"""Tests for SchemaNavigatorAgent."""

import pytest

from agents.base import AgentContext
from agents.schema_navigator import SchemaNavigatorAgent


@pytest.fixture
def sample_topology():
    return {
        "nodes": {
            "subject": {
                "scalar_fields": [{"name": "subject_id"}, {"name": "sex"}],
                "relationships": [{"field_name": "timings", "target_type": "timing"}],
            },
            "timing": {
                "scalar_fields": [{"name": "course"}, {"name": "disease_phase"}],
                "relationships": [],
            },
        },
        "edges": [
            {
                "from": "subject",
                "to": "timing",
                "field": "timings",
                "cardinality": "one_to_many",
            }
        ],
        "entry_points": [{"field": "subject", "type": "subject"}],
    }


def test_single_entity_navigation(sample_topology):
    agent = SchemaNavigatorAgent(config={"verbose": False})
    context = AgentContext(
        user_query="Test",
        schema_info={},
        graph_topology=sample_topology,
        metadata={"analysis": {"entities": ["subject"]}},
    )
    result = agent.execute(context)
    assert result.success
    assert result.data is not None
    assert result.data["entry_point"] == "subject"
    assert result.data["suggested_structure"] == "flat"


def test_multi_entity_navigation(sample_topology):
    agent = SchemaNavigatorAgent(config={"verbose": False})
    context = AgentContext(
        user_query="Test",
        schema_info={},
        graph_topology=sample_topology,
        metadata={"analysis": {"entities": ["subject", "timing"]}},
    )
    result = agent.execute(context)
    assert result.success
    assert result.data is not None
    assert "subject → timing" in result.data["paths"]
    assert result.data["suggested_structure"] == "nested"


def test_field_discovery(sample_topology):
    agent = SchemaNavigatorAgent(config={"verbose": False})
    context = AgentContext(
        user_query="Test",
        schema_info={},
        graph_topology=sample_topology,
        metadata={"analysis": {"entities": ["subject", "timing"]}},
    )
    result = agent.execute(context)
    assert result.success
    assert result.data is not None
    assert "subject" in result.data["fields"]
    assert "subject_id" in result.data["fields"]["subject"]
