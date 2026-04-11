#!/usr/bin/env python3
"""
Build graph topology from Gen3 dictionary schema

This tool converts Gen3 dictionary format (pcdc-schema-prod-*.json)
to a graph topology suitable for NL2GraphQL development.

Usage:
    python tools/build_topology_from_dictionary.py \
        --schema schemas/pcdc-schema-prod-20250114.json \
        --output data_models/graph_topology.json
"""
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional
from collections import defaultdict, deque


def build_topology_from_dictionary(schema_path: Path) -> Dict:
    """
    Build graph topology from Gen3 dictionary schema

    Args:
        schema_path: Path to Gen3 dictionary JSON (e.g., pcdc-schema-prod-*.json)

    Returns:
        Dictionary with nodes, edges, entry_points, aggregations
    """
    with open(schema_path) as f:
        dictionary = json.load(f)

    topology = {
        "nodes": {},
        "edges": [],
        "entry_points": [],
        "aggregations": []
    }

    # Process each node (table) in the dictionary
    for key, node_def in dictionary.items():
        # Extract node name (remove .yaml suffix)
        node_name = key.replace(".yaml", "")

        # Skip administrative nodes
        if node_name in ["program", "project", "root"]:
            continue

        # Extract properties
        properties = node_def.get("properties", {})
        links = node_def.get("links", [])
        description = node_def.get("description", "")

        # Extract scalar fields (non-relationship fields)
        scalar_fields = []
        for field_name, field_def in properties.items():
            if isinstance(field_def, dict):
                field_type = field_def.get("type", "unknown")
                field_desc = field_def.get("description", "")
                enum_values = field_def.get("enum")

                scalar_fields.append({
                    "name": field_name,
                    "type": field_type,
                    "description": field_desc[:100] if field_desc else "",
                    "has_enum": bool(enum_values),
                    "enum_count": len(enum_values) if enum_values else 0
                })

        # Extract relationships from links
        relationships = []
        for link in links:
            target_type = link.get("target_type")
            field_name = link.get("name")  # This is the field name for this relationship
            backref = link.get("backref")
            multiplicity = link.get("multiplicity", "unknown")

            if target_type and field_name:
                relationships.append({
                    "field_name": field_name,
                    "target_type": target_type,
                    "backref": backref,
                    "cardinality": multiplicity
                })

                # Add to edges
                topology["edges"].append({
                    "from": node_name,
                    "to": target_type,
                    "field": field_name,
                    "cardinality": multiplicity,
                    "backref": backref
                })

        # Add to nodes
        topology["nodes"][node_name] = {
            "description": description,
            "relationships": relationships,
            "scalar_fields": scalar_fields[:15],  # Limit for summary
            "total_fields": len(properties),
            "category": node_def.get("category", "unknown"),
            "submittable": node_def.get("submittable", False)
        }

    # Determine entry points (typically nodes that can be queried at root)
    # In Gen3, these are usually nodes with no required parent links
    for node_name, node_info in topology["nodes"].items():
        # Check if node has required links pointing to parents
        has_required_parent = False
        for rel in node_info["relationships"]:
            # If it links to another node as required, it's probably not an entry point
            # unless it's a self-reference
            if rel["target_type"] != node_name:
                has_required_parent = True
                break

        # Common entry points in PCDC
        if node_name in ["subject", "person", "study"] or not has_required_parent:
            topology["entry_points"].append({
                "field": node_name,
                "type": node_name,
                "args": ["first", "offset", "order_by"]  # Standard Gen3 args
            })

    # Add aggregation fields (Gen3 pattern: _<node>_count)
    for node_name in topology["nodes"].keys():
        topology["aggregations"].append(f"_{node_name}_count")

    return topology


def find_path(topology: Dict, start: str, end: str) -> Optional[List[str]]:
    """Find shortest path between two nodes using BFS"""
    if start == end:
        return [start]

    # Build adjacency list
    graph = defaultdict(list)
    for edge in topology["edges"]:
        graph[edge["from"]].append(edge["to"])

    # BFS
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


def print_topology_summary(topology: Dict):
    """Print comprehensive topology summary"""
    print(f"\n{'='*70}")
    print(f"  PCDC Graph Topology Summary")
    print(f"{'='*70}\n")

    print(f"📊 Statistics:")
    print(f"   Nodes:        {len(topology['nodes'])}")
    print(f"   Edges:        {len(topology['edges'])}")
    print(f"   Entry Points: {len(topology['entry_points'])}")
    print(f"   Aggregations: {len(topology['aggregations'])}")

    print(f"\n🚪 Entry Points (Queryable at root):")
    for ep in topology["entry_points"][:10]:
        node_info = topology["nodes"].get(ep["type"], {})
        desc = node_info.get("description", "N/A")[:60]
        print(f"   - {ep['field']:30} {desc}")

    print(f"\n🔢 Aggregation Fields (Sample):")
    for agg in topology["aggregations"][:10]:
        print(f"   - {agg}")

    print(f"\n🔗 Key Relationships:")
    # Group edges by source
    edges_by_source = defaultdict(list)
    for edge in topology["edges"]:
        edges_by_source[edge["from"]].append(edge)

    # Show top nodes with most relationships
    top_nodes = sorted(
        edges_by_source.items(),
        key=lambda x: len(x[1]),
        reverse=True
    )[:5]

    for node_name, edges in top_nodes:
        print(f"\n   {node_name}:")
        for edge in edges[:3]:
            print(f"      → {edge['to']:20} (via {edge['field']}, {edge['cardinality']})")
        if len(edges) > 3:
            print(f"      ... {len(edges) - 3} more relationships")

    print(f"\n🛤️  Sample Graph Paths:")
    if "subject" in topology["nodes"]:
        targets = ["timing", "histology", "survival_characteristics"]
        for target in targets:
            if target in topology["nodes"]:
                path = find_path(topology, "subject", target)
                if path:
                    print(f"   subject → {target}:  {' → '.join(path)}")


def main():
    parser = argparse.ArgumentParser(
        description="Build graph topology from Gen3 dictionary schema"
    )
    parser.add_argument(
        "--schema",
        required=True,
        help="Path to Gen3 dictionary JSON (e.g., pcdc-schema-prod-20250114.json)"
    )
    parser.add_argument(
        "--output",
        default="data_models/graph_topology.json",
        help="Output path for topology JSON"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed output"
    )

    args = parser.parse_args()

    schema_path = Path(args.schema)
    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}")
        return 1

    print(f"🏗️  Building graph topology from Gen3 dictionary...")
    print(f"   Source: {schema_path}")

    # Build topology
    topology = build_topology_from_dictionary(schema_path)

    # Save to file
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(topology, f, indent=2)

    print(f"✅ Topology saved to: {output_path}")

    # Print summary
    if args.verbose or True:  # Always show summary
        print_topology_summary(topology)

    return 0


if __name__ == "__main__":
    exit(main())
