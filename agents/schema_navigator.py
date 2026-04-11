"""
Schema Navigation Agent — topology + find_path; optional PCDC/GitOps maps (INTEGRATION_PLAN).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from graphql.nested import (
    parse_gitops,
    parse_pcdc_schema_prod,
)
from tools.build_topology_from_dictionary import find_path

from .base import AgentContext, AgentResult, BaseAgent


class SchemaNavigatorAgent(BaseAgent):
    """Paths/fields from topology; optional PCDC enum + GitOps maps for downstream agents."""

    def __init__(self, topology_path: Optional[str] = None, **kwargs: Any):
        super().__init__(**kwargs)
        self.topology_path = topology_path or "data_models/graph_topology.json"

    def execute(self, context: AgentContext) -> AgentResult:
        meta = context.metadata or {}
        if "analysis" not in meta:
            return AgentResult(
                success=False,
                errors=["Missing query analysis from understanding phase"],
            )

        analysis = meta["analysis"]
        entities: List[str] = analysis.get("entities", [])
        self._log(f"Navigating schema for entities: {entities}")

        topology = context.graph_topology or self._load_topology()
        entry_point = self._select_entry_point(entities, topology)
        paths = self._find_paths(entities, topology)
        fields = self._discover_fields(entities, topology)

        suggested = "nested" if paths else "flat"
        pcdc_map, gitops_map = self._load_schema_maps()

        plan: Dict[str, Any] = {
            "entry_point": entry_point,
            "paths": paths,
            "fields": fields,
            "suggested_structure": suggested,
            "pcdc_enum_map": pcdc_map,
            "gitops_field_map": gitops_map,
        }

        self._log(f"Entry: {entry_point}, paths: {len(paths)}, structure: {suggested}")

        return AgentResult(
            success=True,
            data=plan,
            confidence=0.9 if paths else 0.7,
            reasoning="Topology paths + optional PCDC/GitOps maps (INTEGRATION_PLAN)",
            next_action="query_planning",
        )

    def _load_schema_maps(self) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """Load mappings when config paths are set; otherwise empty dicts."""
        cfg = self.config or {}
        pcdc_path = cfg.get("pcdc_schema_path")
        gitops_path = cfg.get("gitops_path")
        pcdc_map: Dict[str, Any] = {}
        gitops_map: Dict[str, Any] = {}
        if pcdc_path and Path(pcdc_path).is_file():
            pcdc_map = parse_pcdc_schema_prod(pcdc_path)
        if gitops_path and Path(gitops_path).is_file():
            gitops_map = parse_gitops(gitops_path)
        return pcdc_map, gitops_map

    def _load_topology(self) -> Dict[str, Any]:
        path = Path(self.topology_path)
        if not path.is_file():
            self._log(f"Topology not found: {path}", "WARNING")
            return {"nodes": {}, "edges": [], "entry_points": []}
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def _select_entry_point(self, entities: List[str], topology: Dict[str, Any]) -> str:
        entry_points = topology.get("entry_points", [])
        if any(ep.get("field") == "subject" for ep in entry_points):
            return "subject"
        for entity in entities:
            if any(ep.get("field") == entity for ep in entry_points):
                return entity
        return "subject"

    def _find_paths(self, entities: List[str], topology: Dict[str, Any]) -> Dict[str, List[str]]:
        paths: Dict[str, List[str]] = {}
        if len(entities) < 2:
            return paths
        start = entities[0]
        for target in entities[1:]:
            path = find_path(topology, start, target)
            if path:
                paths[f"{start} → {target}"] = path
        return paths

    def _discover_fields(
        self, entities: List[str], topology: Dict[str, Any]
    ) -> Dict[str, List[str]]:
        out: Dict[str, List[str]] = {}
        nodes = topology.get("nodes", {})
        for entity in entities:
            if entity not in nodes:
                continue
            scalars = nodes[entity].get("scalar_fields", [])
            out[entity] = [f.get("name", "") for f in scalars[:10] if f.get("name")]
        return out
