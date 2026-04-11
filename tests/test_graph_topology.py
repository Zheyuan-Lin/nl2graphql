"""Tests for core.graph_topology."""

from pathlib import Path

from core.graph_topology import build_graph_topology, find_path


def test_build_graph_topology(minimal_introspection_path: Path) -> None:
    top = build_graph_topology(minimal_introspection_path)
    assert "subject" in top["nodes"]
    assert "timing" in top["nodes"]
    assert any(e["from"] == "subject" and e["to"] == "timing" for e in top["edges"])
    assert any(ep["field"] == "subject" for ep in top["entry_points"])
    assert "_subject_count" in top["aggregations"]


def test_find_path(minimal_introspection_path: Path) -> None:
    top = build_graph_topology(minimal_introspection_path)
    path = find_path(top, "subject", "timing")
    assert path == ["subject", "timing"]
