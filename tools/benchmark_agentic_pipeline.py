#!/usr/bin/env python3
"""
Benchmark AgenticPipeline.process (ROADMAP Phase 4.3).

Usage:
  PYTHONPATH=. python tools/benchmark_agentic_pipeline.py [--runs 50]
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agents import AgenticPipeline  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark agentic NL2GraphQL pipeline")
    parser.add_argument("--runs", type=int, default=30, help="Number of iterations")
    args = parser.parse_args()

    pipeline = AgenticPipeline(
        config={
            "verbose": False,
            "setup_logging": False,
        }
    )
    query = "Male subjects between 0 and 18 years of age"
    schema_info: dict = {}
    times_ms: list[float] = []
    for _ in range(args.runs):
        t0 = time.perf_counter()
        pipeline.process(query, schema_info, graph_topology=None)
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    stdev = statistics.stdev(times_ms) if len(times_ms) > 1 else 0.0
    print(f"runs={args.runs} mean_ms={statistics.mean(times_ms):.3f} stdev_ms={stdev:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
