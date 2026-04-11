"""Smoke test for schema.loader with minimal fixture."""

from pathlib import Path

import pytest

from schema.loader import parse_pcdc_schema


@pytest.fixture
def minimal_schema_path(project_root: Path) -> Path:
    return project_root / "tests" / "fixtures" / "minimal_pcdc_dictionary.json"


def test_parse_minimal_dictionary(minimal_schema_path: Path) -> None:
    if not minimal_schema_path.exists():
        pytest.skip("fixture missing")
    node_properties, term_mappings = parse_pcdc_schema(str(minimal_schema_path))
    assert "subject" in node_properties
    assert "sex" in node_properties["subject"]
