"""Build a graph view from Gen3 GraphQL introspection JSON (see ROADMAP Phase 1.3)."""

from __future__ import annotations

import json
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Dict, List, Optional


def extract_type_name(type_info: Optional[Dict[str, Any]]) -> Optional[str]:
    """Resolve the underlying named type from a GraphQL type reference."""
    if not type_info:
        return None
    if type_info.get("name"):
        return type_info["name"]
    if type_info.get("ofType"):
        return extract_type_name(type_info["ofType"])
    return None


def build_graph_topology(introspection_path: Path) -> Dict[str, Any]:
    """Build nodes, edges, entry points, and aggregation fields from introspection results."""
    with open(introspection_path, encoding="utf-8") as f:
        data = json.load(f)

    if "data" not in data or "__schema" not in data["data"]:
        raise ValueError("Invalid introspection JSON: missing data.__schema")

    schema = data["data"]["__schema"]

    topology: Dict[str, Any] = {
        "nodes": {},
        "edges": [],
        "entry_points": [],
        "aggregations": [],
    }

    edges: List[Dict[str, Any]] = []

    for type_def in schema["types"]:
        if type_def["name"].startswith("__"):
            continue
        if type_def["kind"] in ["SCALAR", "ENUM", "INPUT_OBJECT"]:
            continue
        if type_def["kind"] != "OBJECT":
            continue

        type_name = type_def["name"]
        if type_name in ("Query", "Mutation", "Subscription"):
            continue

        fields = type_def.get("fields") or []
        relationships: List[Dict[str, Any]] = []
        scalar_fields: List[Dict[str, Any]] = []

        for field in fields:
            field_name = field["name"]
            field_type_info = field["type"]
            underlying_type = extract_type_name(field_type_info)
            if not underlying_type:
                continue
            is_list = field_type_info.get("kind") == "LIST"

            target_type = next(
                (t for t in schema["types"] if t["name"] == underlying_type),
                None,
            )

            if target_type and target_type["kind"] == "OBJECT":
                cardinality = "one_to_many" if is_list else "one_to_one"
                relationships.append(
                    {
                        "field_name": field_name,
                        "target_type": underlying_type,
                        "cardinality": cardinality,
                    }
                )
                edges.append(
                    {
                        "from": type_name,
                        "to": underlying_type,
                        "field": field_name,
                        "cardinality": cardinality,
                    }
                )
            else:
                scalar_fields.append(
                    {
                        "name": field_name,
                        "type": underlying_type,
                        "is_list": is_list,
                    }
                )

        topology["nodes"][type_name] = {
            "description": type_def.get("description", ""),
            "relationships": relationships,
            "scalar_fields": scalar_fields[:10],
            "field_count": len(fields),
        }

    query_type = next((t for t in schema["types"] if t["name"] == "Query"), None)
    if query_type and query_type.get("fields"):
        for field in query_type["fields"]:
            field_name = field["name"]
            if field_name.startswith("_") and field_name.endswith("_count"):
                topology["aggregations"].append(field_name)
            elif not field_name.startswith("_"):
                target_type = extract_type_name(field["type"])
                if target_type:
                    topology["entry_points"].append(
                        {
                            "field": field_name,
                            "type": target_type,
                            "args": [arg["name"] for arg in field.get("args", [])],
                        }
                    )

    topology["edges"] = edges
    return topology


def find_path(topology: Dict[str, Any], start: str, end: str) -> Optional[List[str]]:
    """Shortest path between two node type names (undirected BFS over relationship edges)."""
    if start == end:
        return [start]

    graph: Dict[str, List[str]] = defaultdict(list)
    for edge in topology["edges"]:
        graph[edge["from"]].append(edge["to"])
        graph[edge["to"]].append(edge["from"])

    queue = deque([(start, [start])])
    visited = {start}

    while queue:
        node, path = queue.popleft()
        for neighbor in graph[node]:
            if neighbor == end:
                return path + [neighbor]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))

    return None
