#!/usr/bin/env python3
"""
Minimal demo: run AgenticPipeline on a sample query (Phase 3).

Usage (from repo root):
  PYTHONPATH=. python experiments/agentic_demo.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents import AgenticPipeline  # noqa: E402


def main() -> None:
    topo_path = ROOT / "data_models" / "graph_topology.json"
    topology = None
    if topo_path.is_file():
        with open(topo_path, encoding="utf-8") as f:
            topology = json.load(f)

    pipeline = AgenticPipeline(config={"verbose": True, "topology_path": str(topo_path)})
    out = pipeline.process(
        user_query="Male subjects between 0 and 18 years of age",
        schema_info={},
        graph_topology=topology,
    )
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
