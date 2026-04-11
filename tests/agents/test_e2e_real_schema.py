"""
End-to-end pipeline with schema loaded via schema.loader (ROADMAP Phase 4.2).

Uses committed fixture JSON (minimal PCDC dictionary shape).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agents import AgenticPipeline
from schema.loader import parse_pcdc_schema


@pytest.fixture
def minimal_schema_path(project_root: Path) -> Path:
    return project_root / "tests" / "fixtures" / "minimal_pcdc_dictionary.json"


def test_pipeline_with_parsed_schema(minimal_schema_path: Path):
    node_properties, term_mappings = parse_pcdc_schema(str(minimal_schema_path))
    schema_info = {"node_properties": node_properties, "term_mappings": term_mappings}

    pipeline = AgenticPipeline(
        config={
            "verbose": False,
            "setup_logging": False,
        }
    )

    result = pipeline.process(
        user_query="Male subjects between 0 and 18 years of age",
        schema_info=schema_info,
        graph_topology=None,
    )

    assert result["success"]
    assert "subject" in result["query"]
    assert "variables" in result
    assert result["metadata"].get("elapsed_ms", 0) >= 0
