"""End-to-end tests for AgenticPipeline."""

import pytest

from agents import AgenticPipeline


@pytest.fixture
def sample_schema():
    return {}


@pytest.fixture
def sample_topology():
    """Subject linked to histology and timing — forces nested navigation when both appear in NL."""
    return {
        "nodes": {
            "subject": {"scalar_fields": [{"name": "sex"}, {"name": "consortium"}]},
            "histology": {"scalar_fields": [{"name": "histology"}]},
            "timing": {"scalar_fields": [{"name": "course"}]},
        },
        "edges": [
            {
                "from": "subject",
                "to": "histology",
                "field": "histologies",
                "cardinality": "one_to_many",
            },
            {
                "from": "subject",
                "to": "timing",
                "field": "timings",
                "cardinality": "one_to_many",
            },
        ],
        "entry_points": [{"field": "subject", "type": "subject"}],
    }


def test_simple_query_e2e(sample_schema, sample_topology):
    pipeline = AgenticPipeline(config={"verbose": False})
    result = pipeline.process(
        user_query="Male subjects between 0 and 18 years of age",
        schema_info=sample_schema,
        graph_topology=sample_topology,
    )
    assert result["success"]
    assert "subject" in result["query"]
    assert "variables" in result


def test_multi_entity_nested_navigation_e2e(sample_schema, sample_topology):
    pipeline = AgenticPipeline(config={"verbose": False})
    result = pipeline.process(
        user_query="Show subjects with histology and timing information",
        schema_info=sample_schema,
        graph_topology=sample_topology,
    )
    assert result["success"]
    assert result["metadata"]["navigation"]["suggested_structure"] == "nested"
    assert "subject" in result["query"]
