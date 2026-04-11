# NL2GraphQL Development Roadmap

**Commit-by-Commit Guide to Building a Production-Ready NL2GraphQL System**

Status: 🟡 In Progress (Phase 0–1 scaffolding implemented in-repo; Phase 2+ not started)

---

## Phase 0: Foundation & Setup (Week 1)

**Goal:** Set up infrastructure for systematic development and testing

### Commit 0.1: Add development dependencies
```bash
git checkout -b feature/dev-infrastructure
```

**Files:**
- `requirements-dev.txt` (NEW)
- `pyproject.toml` (NEW)
- `setup.py` (NEW)

**Changes:**
```python
# requirements-dev.txt
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-mock>=3.11.0
black>=23.0.0
isort>=5.12.0
flake8>=6.0.0
mypy>=1.4.0
pre-commit>=3.3.0
httpx>=0.24.0
responses>=0.23.0  # For mocking HTTP requests
```

**Test:**
```bash
pip install -r requirements-dev.txt
pytest --version
```

**Commit message:**
```
feat: add development dependencies and tooling

- Add pytest for testing framework
- Add black/isort/flake8 for code quality
- Add httpx for Gen3 API client
- Add responses for HTTP mocking
```

---

### Commit 0.2: Set up testing infrastructure
```bash
# Still on feature/dev-infrastructure
```

**Files:**
- `pytest.ini` (NEW)
- `tests/__init__.py` (NEW)
- `tests/conftest.py` (NEW)
- `.coveragerc` (NEW)

**Changes:**
```python
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    --verbose
    --cov=.
    --cov-report=html
    --cov-report=term-missing

# tests/conftest.py
import pytest
from pathlib import Path
from core.schema_loader import PCDCSchemaLoader

@pytest.fixture(scope="session")
def schema_path():
    """Path to test schema"""
    return Path(__file__).parent.parent / "schema" / "pcdc-schema-prod-20250114.json"

@pytest.fixture(scope="session")
def schema_loader(schema_path):
    """PCDCSchemaLoader instance"""
    return PCDCSchemaLoader(str(schema_path))

@pytest.fixture
def sample_user_queries():
    """Common test queries"""
    return [
        "How many patients?",
        "Show male patients with leukemia",
        "What is the response rate for induction therapy?",
        "Patients diagnosed before age 10"
    ]
```

**Test:**
```bash
pytest tests/ -v
# Should pass (no tests yet, but infrastructure works)
```

**Commit message:**
```
test: set up pytest infrastructure and fixtures

- Add pytest configuration
- Create shared fixtures for schema loading
- Add sample test queries fixture
- Configure coverage reporting
```

---

### Commit 0.3: Add pre-commit hooks
```bash
# Still on feature/dev-infrastructure
```

**Files:**
- `.pre-commit-config.yaml` (NEW)
- `pyproject.toml` (UPDATE)

**Changes:**
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.7.0
    hooks:
      - id: black
        language_version: python3.11

  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort
        args: ["--profile", "black"]

  - repo: https://github.com/pycqa/flake8
    rev: 6.1.0
    hooks:
      - id: flake8
        args: ["--max-line-length=100", "--extend-ignore=E203,W503"]
```

```toml
# pyproject.toml
[tool.black]
line-length = 100
target-version = ['py311']

[tool.isort]
profile = "black"
line_length = 100

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = false
```

**Test:**
```bash
pre-commit install
pre-commit run --all-files
```

**Commit message:**
```
chore: add pre-commit hooks for code quality

- Add black for formatting
- Add isort for import sorting
- Add flake8 for linting
- Configure via pyproject.toml
```

**Merge:**
```bash
git add .
git commit -m "chore: add pre-commit hooks for code quality"
git checkout main
git merge feature/dev-infrastructure
git push origin main
```

---

## Phase 1: Understand Real Gen3 API (Week 1-2)

**Goal:** Get actual Gen3 schema and understand real API behavior

### Commit 1.1: Create Gen3 introspection tool
```bash
git checkout -b feature/gen3-introspection
```

**Files:**
- `tools/__init__.py` (NEW)
- `tools/introspect_gen3.py` (NEW)
- `data_models/` (NEW directory)
- `.env.example` (UPDATE)

**Changes:**
```python
# tools/introspect_gen3.py
"""
Gen3 GraphQL Schema Introspection Tool

Usage:
    python tools/introspect_gen3.py --endpoint https://data.pedscommons.org/api/v0/submission/graphql
"""
import argparse
import json
import sys
from pathlib import Path
import httpx

INTROSPECTION_QUERY = """
query IntrospectionQuery {
  __schema {
    queryType { name }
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

def introspect_gen3(endpoint: str, auth_token: str = None, output_path: Path = None):
    """Introspect Gen3 GraphQL schema"""
    headers = {}
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"

    print(f"🔍 Introspecting Gen3 schema at: {endpoint}")

    try:
        response = httpx.post(
            endpoint,
            json={"query": INTROSPECTION_QUERY},
            headers=headers,
            timeout=30.0
        )
        response.raise_for_status()

        result = response.json()

        if "errors" in result:
            print(f"❌ Introspection failed: {result['errors']}")
            return None

        # Save to file
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2)
            print(f"✅ Schema saved to: {output_path}")

        # Print summary
        if "data" in result and "__schema" in result["data"]:
            schema = result["data"]["__schema"]
            types = [t for t in schema["types"] if not t["name"].startswith("__")]
            print(f"\n📊 Schema Summary:")
            print(f"   Types: {len(types)}")
            print(f"   Query fields: {len(schema['queryType'].get('fields', []))}")

            # Show sample types
            print(f"\n📋 Sample Types:")
            for t in types[:10]:
                print(f"   - {t['name']}: {t.get('description', 'N/A')[:60]}")

        return result

    except httpx.HTTPError as e:
        print(f"❌ HTTP Error: {e}")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description="Introspect Gen3 GraphQL schema")
    parser.add_argument("--endpoint", required=True, help="Gen3 GraphQL endpoint URL")
    parser.add_argument("--token", help="Authorization token (optional)")
    parser.add_argument("--output", default="data_models/gen3_introspection.json",
                       help="Output file path")

    args = parser.parse_args()

    output_path = Path(args.output)
    result = introspect_gen3(args.endpoint, args.token, output_path)

    sys.exit(0 if result else 1)

if __name__ == "__main__":
    main()
```

```bash
# .env.example - ADD these lines:
# Gen3 API Configuration
GEN3_ENDPOINT=https://data.pedscommons.org/api/v0/submission/graphql
GEN3_AUTH_TOKEN=your_jwt_token_here
```

**Test:**
```bash
# Test with public Gen3 endpoint (if available)
python tools/introspect_gen3.py --endpoint https://example.gen3.org/graphql --output data_models/test_introspection.json

# Or create mock test
pytest tests/tools/test_introspect_gen3.py -v
```

**Commit message:**
```
feat(tools): add Gen3 GraphQL introspection tool

- Create introspection query tool for Gen3 API
- Save full schema to data_models/gen3_introspection.json
- Print schema summary (types, fields)
- Support auth token for private endpoints

Usage: python tools/introspect_gen3.py --endpoint <url>
```

---

### Commit 1.2: Create Gen3 query tester
```bash
# Still on feature/gen3-introspection
```

**Files:**
- `tools/test_gen3_queries.py` (NEW)
- `data_models/test_queries.json` (NEW)

**Changes:**
```python
# tools/test_gen3_queries.py
"""
Test GraphQL queries against Gen3 API

Usage:
    python tools/test_gen3_queries.py --endpoint <url> --queries data_models/test_queries.json
"""
import argparse
import json
from pathlib import Path
from typing import Dict, List
import httpx
from rich.console import Console
from rich.table import Table

console = Console()

class Gen3QueryTester:
    def __init__(self, endpoint: str, auth_token: str = None):
        self.endpoint = endpoint
        self.headers = {}
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"

    def test_query(self, name: str, query: str, description: str = "") -> Dict:
        """Test a single GraphQL query"""
        console.print(f"\n🧪 Testing: [bold]{name}[/bold]")
        if description:
            console.print(f"   {description}")

        try:
            response = httpx.post(
                self.endpoint,
                json={"query": query},
                headers=self.headers,
                timeout=30.0
            )

            result = response.json()
            success = "data" in result and "errors" not in result

            if success:
                console.print(f"   ✅ Success")
            else:
                console.print(f"   ❌ Failed: {result.get('errors', [])}")

            return {
                "name": name,
                "description": description,
                "query": query,
                "success": success,
                "response": result,
                "status_code": response.status_code
            }

        except Exception as e:
            console.print(f"   ❌ Error: {str(e)}")
            return {
                "name": name,
                "description": description,
                "query": query,
                "success": False,
                "error": str(e)
            }

    def test_all(self, test_cases: List[Dict]) -> List[Dict]:
        """Test all queries"""
        results = []
        for test_case in test_cases:
            result = self.test_query(
                test_case["name"],
                test_case["query"],
                test_case.get("description", "")
            )
            results.append(result)

        return results

    def print_summary(self, results: List[Dict]):
        """Print test summary table"""
        table = Table(title="Test Results Summary")
        table.add_column("Test", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Description")

        passed = sum(1 for r in results if r["success"])
        total = len(results)

        for result in results:
            status = "✅ PASS" if result["success"] else "❌ FAIL"
            table.add_row(
                result["name"],
                status,
                result.get("description", "")
            )

        console.print(table)
        console.print(f"\n📊 Results: {passed}/{total} passed ({passed/total*100:.1f}%)")

def main():
    parser = argparse.ArgumentParser(description="Test GraphQL queries against Gen3")
    parser.add_argument("--endpoint", required=True, help="Gen3 GraphQL endpoint")
    parser.add_argument("--token", help="Auth token")
    parser.add_argument("--queries", required=True, help="JSON file with test queries")
    parser.add_argument("--output", help="Save results to JSON file")

    args = parser.parse_args()

    # Load test queries
    with open(args.queries) as f:
        test_cases = json.load(f)

    # Run tests
    tester = Gen3QueryTester(args.endpoint, args.token)
    results = tester.test_all(test_cases)

    # Print summary
    tester.print_summary(results)

    # Save results
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(results, f, indent=2)
        console.print(f"\n💾 Results saved to: {output_path}")

if __name__ == "__main__":
    main()
```

```json
// data_models/test_queries.json
[
  {
    "name": "simple_count",
    "description": "Count all subjects",
    "query": "{ _subject_count }"
  },
  {
    "name": "basic_query",
    "description": "Fetch first 10 subjects",
    "query": "{ subject(first: 10) { subject_id sex race } }"
  },
  {
    "name": "nested_query",
    "description": "Subject with nested timings",
    "query": "{ subject(first: 5) { subject_id timings { course disease_phase } } }"
  },
  {
    "name": "filter_by_field",
    "description": "Filter subjects by sex",
    "query": "{ subject(sex: \"Male\", first: 10) { subject_id sex } }"
  },
  {
    "name": "with_path_to",
    "description": "Subjects who received induction therapy (Gen3-specific)",
    "query": "{ subject(with_path_to: {type: \"timing\", course: \"Induction\"}) { subject_id } }"
  },
  {
    "name": "aggregation_count",
    "description": "Count subjects with filtering",
    "query": "{ subject(sex: \"Male\") { subject_id } _subject_count }"
  },
  {
    "name": "pagination",
    "description": "Test pagination",
    "query": "{ subject(first: 20, offset: 0) { subject_id } }"
  },
  {
    "name": "deep_nesting",
    "description": "Multi-level relationship traversal",
    "query": "{ subject(first: 3) { subject_id timings { course subject_responses { response } } } }"
  }
]
```

**Test:**
```bash
python tools/test_gen3_queries.py \
  --endpoint https://example.gen3.org/graphql \
  --queries data_models/test_queries.json \
  --output data_models/test_results.json
```

**Commit message:**
```
feat(tools): add Gen3 query testing tool

- Create query tester with rich output
- Add 8 test query patterns (count, filter, nested, etc.)
- Print summary table of results
- Save detailed results to JSON

Usage: python tools/test_gen3_queries.py --endpoint <url> --queries <file>
```

---

### Commit 1.3: Build graph topology analyzer
```bash
# Still on feature/gen3-introspection
```

**Files:**
- `tools/build_graph_topology.py` (NEW)
- `core/graph_topology.py` (NEW)

**Changes:**
```python
# tools/build_graph_topology.py
"""
Build graph topology from Gen3 introspection results

Analyzes the GraphQL schema to create a graph of:
- Nodes (types)
- Edges (relationships)
- Entry points (root query fields)
- Path finding (shortest path between nodes)
"""
import json
import argparse
from pathlib import Path
from typing import Dict, List, Set, Optional
from collections import defaultdict, deque

def extract_type_name(type_info: dict) -> Optional[str]:
    """Recursively extract the underlying type name from GraphQL type info"""
    if not type_info:
        return None

    if type_info.get("name"):
        return type_info["name"]

    if type_info.get("ofType"):
        return extract_type_name(type_info["ofType"])

    return None

def build_graph_topology(introspection_path: Path) -> Dict:
    """Build graph topology from introspection results"""

    with open(introspection_path) as f:
        data = json.load(f)

    schema = data["data"]["__schema"]

    # Initialize topology
    topology = {
        "nodes": {},
        "edges": [],
        "entry_points": [],
        "aggregations": []
    }

    # Track relationship edges
    edges = []

    # Process each type
    for type_def in schema["types"]:
        # Skip GraphQL internals and basic types
        if type_def["name"].startswith("__"):
            continue
        if type_def["kind"] in ["SCALAR", "ENUM", "INPUT_OBJECT"]:
            continue
        if type_def["kind"] != "OBJECT":
            continue

        type_name = type_def["name"]

        # Skip Query/Mutation types (handled separately)
        if type_name in ["Query", "Mutation", "Subscription"]:
            continue

        # Extract field relationships
        fields = type_def.get("fields", [])
        relationships = []
        scalar_fields = []

        for field in fields:
            field_name = field["name"]
            field_type_info = field["type"]

            # Get underlying type
            underlying_type = extract_type_name(field_type_info)

            if not underlying_type:
                continue

            # Check if it's a relationship (points to another node type)
            is_list = field_type_info.get("kind") == "LIST"

            # If the field type is an OBJECT (not SCALAR), it's a relationship
            target_type = next(
                (t for t in schema["types"] if t["name"] == underlying_type),
                None
            )

            if target_type and target_type["kind"] == "OBJECT":
                cardinality = "one_to_many" if is_list else "one_to_one"

                relationship = {
                    "field_name": field_name,
                    "target_type": underlying_type,
                    "cardinality": cardinality
                }
                relationships.append(relationship)

                # Add to edges
                edges.append({
                    "from": type_name,
                    "to": underlying_type,
                    "field": field_name,
                    "cardinality": cardinality
                })
            else:
                # It's a scalar field
                scalar_fields.append({
                    "name": field_name,
                    "type": underlying_type,
                    "is_list": is_list
                })

        # Add to nodes
        topology["nodes"][type_name] = {
            "description": type_def.get("description", ""),
            "relationships": relationships,
            "scalar_fields": scalar_fields[:10],  # Sample fields
            "field_count": len(fields)
        }

    # Process Query type to find entry points
    query_type = next(
        (t for t in schema["types"] if t["name"] == "Query"),
        None
    )

    if query_type and query_type.get("fields"):
        for field in query_type["fields"]:
            field_name = field["name"]

            # Aggregation fields
            if field_name.startswith("_") and field_name.endswith("_count"):
                topology["aggregations"].append(field_name)
            # Entry point queries
            elif not field_name.startswith("_"):
                target_type = extract_type_name(field["type"])
                if target_type:
                    topology["entry_points"].append({
                        "field": field_name,
                        "type": target_type,
                        "args": [arg["name"] for arg in field.get("args", [])]
                    })

    topology["edges"] = edges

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

    return None  # No path found

def print_topology_summary(topology: Dict):
    """Print topology summary"""
    print(f"\n📊 Graph Topology Summary:")
    print(f"   Nodes: {len(topology['nodes'])}")
    print(f"   Edges: {len(topology['edges'])}")
    print(f"   Entry Points: {len(topology['entry_points'])}")
    print(f"   Aggregations: {len(topology['aggregations'])}")

    print(f"\n🚪 Entry Points:")
    for ep in topology["entry_points"][:10]:
        print(f"   - {ep['field']} → {ep['type']}")

    print(f"\n🔢 Aggregations:")
    for agg in topology["aggregations"][:10]:
        print(f"   - {agg}")

    print(f"\n🔗 Sample Relationships:")
    for edge in topology["edges"][:10]:
        print(f"   - {edge['from']} --[{edge['field']}]--> {edge['to']} ({edge['cardinality']})")

def main():
    parser = argparse.ArgumentParser(description="Build graph topology from introspection")
    parser.add_argument("--introspection", required=True, help="Path to introspection JSON")
    parser.add_argument("--output", default="data_models/graph_topology.json",
                       help="Output path")

    args = parser.parse_args()

    introspection_path = Path(args.introspection)

    if not introspection_path.exists():
        print(f"❌ Introspection file not found: {introspection_path}")
        return

    print(f"🏗️  Building graph topology from: {introspection_path}")

    topology = build_graph_topology(introspection_path)

    # Save
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(topology, f, indent=2)

    print(f"✅ Topology saved to: {output_path}")

    # Print summary
    print_topology_summary(topology)

    # Test path finding
    print(f"\n🛤️  Sample Paths:")
    if "subject" in topology["nodes"] and "timing" in topology["nodes"]:
        path = find_path(topology, "subject", "timing")
        if path:
            print(f"   subject → timing: {' → '.join(path)}")

if __name__ == "__main__":
    main()
```

**Test:**
```bash
# Assuming you have introspection results
python tools/build_graph_topology.py \
  --introspection data_models/gen3_introspection.json \
  --output data_models/graph_topology.json
```

**Commit message:**
```
feat(tools): add graph topology analyzer

- Build graph from introspection results
- Extract nodes, edges, entry points
- Find shortest path between nodes (BFS)
- Print topology summary

Creates data_models/graph_topology.json for use in query generation
```

**Merge Phase 1:**
```bash
git add .
git commit -m "feat(tools): add graph topology analyzer"
git checkout main
git merge feature/gen3-introspection
git push origin main
git tag v0.1.0 -m "Phase 1: Gen3 API Understanding Complete"
git push origin v0.1.0
```

---

## Phase 2: Core Infrastructure (Week 2-3)

**Goal:** Build validator, client, and foundational components

### Commit 2.1: Add GraphQL validator
```bash
git checkout -b feature/graphql-validator
```

**Files:**
- `core/graphql_validator.py` (NEW)
- `tests/core/test_graphql_validator.py` (NEW)

**Changes:**
```python
# core/graphql_validator.py
"""
GraphQL Query Validator

Validates GraphQL queries for:
1. Syntax correctness
2. Semantic correctness (against schema)
3. Gen3-specific patterns
"""
from typing import Dict, List, Optional
from graphql import parse, validate, build_schema, GraphQLError
from pathlib import Path
import json

class GraphQLValidator:
    """Validates GraphQL queries against a schema"""

    def __init__(self, schema_sdl: Optional[str] = None, introspection_path: Optional[Path] = None):
        """
        Initialize validator

        Args:
            schema_sdl: GraphQL schema in SDL format
            introspection_path: Path to introspection JSON (alternative to schema_sdl)
        """
        if schema_sdl:
            self.schema = build_schema(schema_sdl)
        elif introspection_path:
            self.schema = self._load_from_introspection(introspection_path)
        else:
            raise ValueError("Must provide either schema_sdl or introspection_path")

    def _load_from_introspection(self, path: Path):
        """Load schema from introspection JSON"""
        from graphql import build_client_schema

        with open(path) as f:
            introspection = json.load(f)

        return build_client_schema(introspection["data"])

    def validate_syntax(self, query: str) -> Dict[str, any]:
        """Validate query syntax"""
        try:
            parse(query)
            return {
                "valid": True,
                "errors": []
            }
        except GraphQLError as e:
            return {
                "valid": False,
                "errors": [str(e)]
            }
        except Exception as e:
            return {
                "valid": False,
                "errors": [f"Parse error: {str(e)}"]
            }

    def validate_semantic(self, query: str) -> Dict[str, any]:
        """Validate query against schema"""
        try:
            document = parse(query)
            errors = validate(self.schema, document)

            return {
                "valid": len(errors) == 0,
                "errors": [str(e) for e in errors]
            }
        except GraphQLError as e:
            return {
                "valid": False,
                "errors": [str(e)]
            }
        except Exception as e:
            return {
                "valid": False,
                "errors": [f"Validation error: {str(e)}"]
            }

    def validate_full(self, query: str) -> Dict[str, any]:
        """Full validation: syntax + semantics"""
        # First check syntax
        syntax_result = self.validate_syntax(query)
        if not syntax_result["valid"]:
            return {
                "valid": False,
                "syntax_valid": False,
                "semantic_valid": False,
                "errors": syntax_result["errors"]
            }

        # Then check semantics
        semantic_result = self.validate_semantic(query)

        return {
            "valid": semantic_result["valid"],
            "syntax_valid": True,
            "semantic_valid": semantic_result["valid"],
            "errors": semantic_result["errors"]
        }

    def explain_errors(self, errors: List[str]) -> List[Dict[str, str]]:
        """Provide human-friendly error explanations"""
        explanations = []

        for error in errors:
            explanation = {
                "error": error,
                "hint": ""
            }

            # Pattern matching for common errors
            if "Cannot query field" in error:
                explanation["hint"] = "Field does not exist on this type. Check schema for available fields."
            elif "Unknown type" in error:
                explanation["hint"] = "Type not found in schema. Verify type name spelling."
            elif "Expected type" in error:
                explanation["hint"] = "Type mismatch in query. Check argument types."
            elif "Syntax Error" in error:
                explanation["hint"] = "Query has syntax errors. Check braces, quotes, and commas."

            explanations.append(explanation)

        return explanations
```

```python
# tests/core/test_graphql_validator.py
import pytest
from core.graphql_validator import GraphQLValidator

# Simple test schema in SDL
TEST_SCHEMA_SDL = """
type Query {
  subject(first: Int, sex: String): [Subject]
  _subject_count: Int
}

type Subject {
  subject_id: ID!
  sex: String
  race: String
  timings: [Timing]
}

type Timing {
  course: String
  disease_phase: String
  subject: Subject
}
"""

@pytest.fixture
def validator():
    return GraphQLValidator(schema_sdl=TEST_SCHEMA_SDL)

def test_valid_simple_query(validator):
    """Test valid simple query"""
    query = "{ _subject_count }"
    result = validator.validate_full(query)

    assert result["valid"]
    assert result["syntax_valid"]
    assert result["semantic_valid"]
    assert len(result["errors"]) == 0

def test_valid_nested_query(validator):
    """Test valid nested query"""
    query = """
    {
      subject(first: 10) {
        subject_id
        sex
        timings {
          course
        }
      }
    }
    """
    result = validator.validate_full(query)

    assert result["valid"]

def test_syntax_error(validator):
    """Test query with syntax error"""
    query = "{ subject { subject_id "  # Missing closing brace
    result = validator.validate_full(query)

    assert not result["valid"]
    assert not result["syntax_valid"]

def test_invalid_field(validator):
    """Test query with non-existent field"""
    query = "{ subject { invalid_field } }"
    result = validator.validate_full(query)

    assert not result["valid"]
    assert result["syntax_valid"]  # Syntax is fine
    assert not result["semantic_valid"]  # But semantics are wrong
    assert any("Cannot query field" in err for err in result["errors"])

def test_explain_errors(validator):
    """Test error explanation"""
    errors = ["Cannot query field 'foo' on type 'Subject'"]
    explanations = validator.explain_errors(errors)

    assert len(explanations) == 1
    assert "hint" in explanations[0]
    assert len(explanations[0]["hint"]) > 0
```

**Test:**
```bash
pytest tests/core/test_graphql_validator.py -v
```

**Commit message:**
```
feat(core): add GraphQL query validator

- Validate syntax using graphql-core parser
- Validate semantics against schema
- Support SDL or introspection JSON schema
- Provide human-friendly error hints
- Add comprehensive test suite

Resolves: Need to validate generated queries before API execution
```

---

### Commit 2.2: Add Gen3 API client
```bash
# Still on feature/graphql-validator
```

**Files:**
- `core/gen3_client.py` (NEW)
- `tests/core/test_gen3_client.py` (NEW)

**Changes:**
```python
# core/gen3_client.py
"""
Gen3 GraphQL API Client

Handles communication with Gen3 GraphQL endpoints:
- Query execution
- Error handling
- Retry logic
- Response parsing
"""
import time
from typing import Dict, Optional
import httpx
from dataclasses import dataclass

@dataclass
class Gen3Response:
    """Response from Gen3 API"""
    success: bool
    data: Optional[Dict] = None
    errors: Optional[list] = None
    latency_ms: Optional[float] = None
    status_code: Optional[int] = None

class Gen3GraphQLClient:
    """Client for Gen3 GraphQL API"""

    def __init__(
        self,
        endpoint: str,
        auth_token: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3
    ):
        """
        Initialize Gen3 client

        Args:
            endpoint: Gen3 GraphQL endpoint URL
            auth_token: JWT token for authentication
            timeout: Request timeout in seconds
            max_retries: Max retry attempts for failed requests
        """
        self.endpoint = endpoint
        self.timeout = timeout
        self.max_retries = max_retries

        self.headers = {
            "Content-Type": "application/json"
        }
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"

    def execute(
        self,
        query: str,
        variables: Optional[Dict] = None
    ) -> Gen3Response:
        """
        Execute GraphQL query

        Args:
            query: GraphQL query string
            variables: Query variables (optional)

        Returns:
            Gen3Response object
        """
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        # Retry logic
        for attempt in range(self.max_retries):
            try:
                start_time = time.time()

                response = httpx.post(
                    self.endpoint,
                    json=payload,
                    headers=self.headers,
                    timeout=self.timeout
                )

                latency_ms = (time.time() - start_time) * 1000

                response.raise_for_status()
                result = response.json()

                # Check for GraphQL errors
                if "errors" in result:
                    return Gen3Response(
                        success=False,
                        errors=result["errors"],
                        latency_ms=latency_ms,
                        status_code=response.status_code
                    )

                return Gen3Response(
                    success=True,
                    data=result.get("data"),
                    latency_ms=latency_ms,
                    status_code=response.status_code
                )

            except httpx.HTTPStatusError as e:
                if attempt == self.max_retries - 1:
                    return Gen3Response(
                        success=False,
                        errors=[{"message": f"HTTP {e.response.status_code}: {str(e)}"}],
                        status_code=e.response.status_code
                    )
                time.sleep(2 ** attempt)  # Exponential backoff

            except httpx.TimeoutException:
                if attempt == self.max_retries - 1:
                    return Gen3Response(
                        success=False,
                        errors=[{"message": "Request timeout"}]
                    )
                time.sleep(2 ** attempt)

            except Exception as e:
                return Gen3Response(
                    success=False,
                    errors=[{"message": f"Error: {str(e)}"}]
                )

    def health_check(self) -> bool:
        """Check if Gen3 endpoint is accessible"""
        try:
            result = self.execute("{ __schema { queryType { name } } }")
            return result.success
        except:
            return False

    def get_schema(self) -> Optional[Dict]:
        """Get schema via introspection"""
        introspection_query = """
        query IntrospectionQuery {
          __schema {
            queryType { name }
            types {
              name
              kind
            }
          }
        }
        """

        result = self.execute(introspection_query)
        if result.success:
            return result.data
        return None
```

```python
# tests/core/test_gen3_client.py
import pytest
import responses
from core.gen3_client import Gen3GraphQLClient, Gen3Response

MOCK_ENDPOINT = "https://example.gen3.org/graphql"

@responses.activate
def test_successful_query():
    """Test successful query execution"""
    responses.add(
        responses.POST,
        MOCK_ENDPOINT,
        json={"data": {"_subject_count": 100}},
        status=200
    )

    client = Gen3GraphQLClient(MOCK_ENDPOINT)
    result = client.execute("{ _subject_count }")

    assert result.success
    assert result.data == {"_subject_count": 100}
    assert result.errors is None

@responses.activate
def test_graphql_error():
    """Test GraphQL error handling"""
    responses.add(
        responses.POST,
        MOCK_ENDPOINT,
        json={
            "errors": [{"message": "Cannot query field 'foo' on type 'Query'"}]
        },
        status=200
    )

    client = Gen3GraphQLClient(MOCK_ENDPOINT)
    result = client.execute("{ foo }")

    assert not result.success
    assert result.errors is not None
    assert len(result.errors) == 1

@responses.activate
def test_http_error():
    """Test HTTP error handling"""
    responses.add(
        responses.POST,
        MOCK_ENDPOINT,
        status=500
    )

    client = Gen3GraphQLClient(MOCK_ENDPOINT, max_retries=1)
    result = client.execute("{ _subject_count }")

    assert not result.success
    assert result.errors is not None

@responses.activate
def test_health_check():
    """Test health check"""
    responses.add(
        responses.POST,
        MOCK_ENDPOINT,
        json={"data": {"__schema": {"queryType": {"name": "Query"}}}},
        status=200
    )

    client = Gen3GraphQLClient(MOCK_ENDPOINT)
    assert client.health_check()
```

**Test:**
```bash
pytest tests/core/test_gen3_client.py -v
```

**Commit message:**
```
feat(core): add Gen3 GraphQL API client

- Execute GraphQL queries with retry logic
- Handle authentication via JWT tokens
- Track latency and status codes
- Exponential backoff for retries
- Health check endpoint
- Comprehensive error handling
- Full test coverage with mocked responses

Resolves: Need production-ready Gen3 API client
```

**Merge Phase 2 (partial):**
```bash
git add .
git commit -m "feat(core): add Gen3 GraphQL API client"
git checkout main
git merge feature/graphql-validator
git push origin main
```

---

## Summary: First 3 Weeks (Commits 0.1 - 2.2)

This roadmap continues for **all 7 phases**. I've detailed the first ~15 commits. Would you like me to:

1. ✅ **Continue with Phase 3-7** (30+ more commits covering patterns, pipeline, testing, optimization, deployment)?
2. 📄 **Create a GitHub Projects board template** showing this roadmap?
3. 🔧 **Generate actual implementation files** for the next commits?
4. 📊 **Create a Gantt chart** showing timeline dependencies?

The complete roadmap would include **~60-80 commits** over 12 weeks to reach production-ready status. Each commit is:
- Small and focused (1-3 files)
- Independently testable
- Documented with clear commit messages
- Follows conventional commits format

Let me know which direction you'd like to go!
