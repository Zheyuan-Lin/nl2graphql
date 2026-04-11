"""
CLI: build graph_topology.json from Gen3 introspection (ROADMAP Phase 1.3).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from core.graph_topology import build_graph_topology, find_path


def print_topology_summary(topology: dict) -> None:
    print("\nGraph topology summary:")
    print(f"   Nodes: {len(topology['nodes'])}")
    print(f"   Edges: {len(topology['edges'])}")
    print(f"   Entry points: {len(topology['entry_points'])}")
    print(f"   Aggregations: {len(topology['aggregations'])}")

    print("\nEntry points (sample):")
    for ep in topology["entry_points"][:10]:
        print(f"   - {ep['field']} -> {ep['type']}")

    print("\nAggregations (sample):")
    for agg in topology["aggregations"][:10]:
        print(f"   - {agg}")

    print("\nRelationships (sample):")
    for edge in topology["edges"][:10]:
        print(
            f"   - {edge['from']} --[{edge['field']}]--> {edge['to']} ({edge['cardinality']})"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build graph topology from introspection JSON")
    parser.add_argument("--introspection", required=True, help="Path to introspection JSON")
    parser.add_argument("--output", default="data_models/graph_topology.json", help="Output path")
    args = parser.parse_args()

    intro = Path(args.introspection)
    if not intro.exists():
        print(f"File not found: {intro}")
        sys.exit(1)

    print(f"Building topology from: {intro}")
    topology = build_graph_topology(intro)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(topology, f, indent=2)
    print(f"Topology saved to: {out}")

    print_topology_summary(topology)

    if "subject" in topology["nodes"] and "timing" in topology["nodes"]:
        path = find_path(topology, "subject", "timing")
        if path:
            print(f"\nSample path subject -> timing: {' -> '.join(path)}")


if __name__ == "__main__":
    main()
