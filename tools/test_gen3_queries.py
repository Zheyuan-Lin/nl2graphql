"""
Run saved GraphQL queries against a Gen3 endpoint (ROADMAP Phase 1.2).

Usage:
    python tools/test_gen3_queries.py --endpoint <url> --queries data_models/test_queries.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import httpx  # noqa: E402
from rich.console import Console  # noqa: E402
from rich.table import Table  # noqa: E402

console = Console()


class Gen3QueryTester:
    def __init__(self, endpoint: str, auth_token: Optional[str] = None):
        self.endpoint = endpoint
        self.headers: Dict[str, str] = {"Content-Type": "application/json"}
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"

    def test_query(self, name: str, query: str, description: str = "") -> Dict[str, Any]:
        console.print(f"\nTesting: [bold]{name}[/bold]")
        if description:
            console.print(f"   {description}")

        try:
            response = httpx.post(
                self.endpoint,
                json={"query": query},
                headers=self.headers,
                timeout=60.0,
            )
            result = response.json()
            errors = result.get("errors")
            success = response.status_code == 200 and not errors and "data" in result

            if success:
                console.print("   [green]OK[/green]")
            else:
                console.print(f"   [red]Failed[/red]: {errors or result}")

            return {
                "name": name,
                "description": description,
                "query": query,
                "success": success,
                "response": result,
                "status_code": response.status_code,
            }

        except Exception as e:
            console.print(f"   [red]Error:[/red] {e}")
            return {
                "name": name,
                "description": description,
                "query": query,
                "success": False,
                "error": str(e),
            }

    def test_all(self, test_cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            self.test_query(tc["name"], tc["query"], tc.get("description", "")) for tc in test_cases
        ]

    def print_summary(self, results: List[Dict[str, Any]]) -> None:
        table = Table(title="Gen3 query test results")
        table.add_column("Test", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Description")

        passed = sum(1 for r in results if r.get("success"))
        total = len(results) or 1

        for result in results:
            status = "PASS" if result.get("success") else "FAIL"
            table.add_row(result["name"], status, result.get("description", ""))

        console.print(table)
        console.print(f"\nResults: {passed}/{total} passed ({100.0 * passed / total:.1f}%)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Test GraphQL queries against Gen3")
    parser.add_argument("--endpoint", required=True, help="Gen3 GraphQL endpoint")
    parser.add_argument("--token", help="Bearer token")
    parser.add_argument("--queries", required=True, help="JSON file with test cases")
    parser.add_argument("--output", help="Save results JSON")
    args = parser.parse_args()

    with open(args.queries, encoding="utf-8") as f:
        test_cases = json.load(f)

    tester = Gen3QueryTester(args.endpoint, args.token)
    results = tester.test_all(test_cases)
    tester.print_summary(results)

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        console.print(f"\nResults saved to: {out}")

    sys.exit(0 if all(r.get("success") for r in results) else 1)


if __name__ == "__main__":
    main()
