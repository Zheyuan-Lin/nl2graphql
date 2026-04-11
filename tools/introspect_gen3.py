"""
Gen3 GraphQL schema introspection (ROADMAP Phase 1.1).

Usage:
    python tools/introspect_gen3.py --endpoint https://example.commons.org/api/v0/submission/graphql
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import httpx  # noqa: E402

# Standard introspection query (extends queryType with fields for summaries)
INTROSPECTION_QUERY = """
query IntrospectionQuery {
  __schema {
    queryType {
      name
      fields(includeDeprecated: true) {
        name
      }
    }
    mutationType { name }
    subscriptionType { name }
    types {
      kind
      name
      description
      fields(includeDeprecated: true) {
        name
        description
        args {
          name
          description
          type {
            kind
            name
            ofType {
              kind
              name
              ofType {
                kind
                name
              }
            }
          }
          defaultValue
        }
        type {
          kind
          name
          ofType {
            kind
            name
            ofType {
              kind
              name
            }
          }
        }
        isDeprecated
        deprecationReason
      }
      inputFields {
        name
        description
        type {
          kind
          name
          ofType {
            kind
            name
          }
        }
        defaultValue
      }
      interfaces {
        kind
        name
      }
      enumValues(includeDeprecated: true) {
        name
        description
        isDeprecated
        deprecationReason
      }
      possibleTypes {
        kind
        name
      }
    }
    directives {
      name
      description
      locations
      args {
        name
        description
        type {
          kind
          name
          ofType {
            kind
            name
          }
        }
        defaultValue
      }
    }
  }
}
"""


def introspect_gen3(
    endpoint: str,
    auth_token: Optional[str] = None,
    output_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """POST introspection to a Gen3 GraphQL endpoint; optionally save JSON."""
    headers: Dict[str, str] = {"Content-Type": "application/json"}
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"

    print(f"Introspecting Gen3 schema at: {endpoint}")

    try:
        response = httpx.post(
            endpoint,
            json={"query": INTROSPECTION_QUERY},
            headers=headers,
            timeout=60.0,
        )
        response.raise_for_status()
        result = response.json()

        if "errors" in result and result["errors"]:
            print(f"Introspection errors: {result['errors']}")
            return None

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2)
            print(f"Schema saved to: {output_path}")

        if "data" in result and result["data"] and "__schema" in result["data"]:
            schema = result["data"]["__schema"]
            types = [t for t in schema["types"] if not t["name"].startswith("__")]
            print("\nSchema summary:")
            print(f"   Types (non-internal): {len(types)}")
            qf = schema.get("queryType") or {}
            qfields = qf.get("fields") or []
            print(f"   Query fields: {len(qfields)}")
            print("\nSample types:")
            for t in types[:10]:
                desc = (t.get("description") or "N/A")[:60]
                print(f"   - {t['name']}: {desc}")

        return result

    except httpx.HTTPError as e:
        print(f"HTTP error: {e}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Introspect Gen3 GraphQL schema")
    parser.add_argument("--endpoint", required=True, help="Gen3 GraphQL endpoint URL")
    parser.add_argument("--token", help="Bearer token (optional)")
    parser.add_argument(
        "--output",
        default="data_models/gen3_introspection.json",
        help="Output file path",
    )
    args = parser.parse_args()
    out = Path(args.output)
    result = introspect_gen3(args.endpoint, args.token, out)
    sys.exit(0 if result is not None else 1)


if __name__ == "__main__":
    main()
