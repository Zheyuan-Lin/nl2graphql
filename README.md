# nl2graphql

Natural language to GraphQL for PCDC/Gen3 (Guppy). Converts user questions into executable GraphQL queries and filters.

## What it does

- **Flat & nested GraphQL** — Builds subject-level and nested filters (e.g. tumor_assessments, histologies) from natural language.
- **Schema & mappings** — Loads PCDC schema, maps terms to fields, and uses PCDC/GitOps configs for disambiguation.
- **LLM integration** — Uses an LLM to resolve ambiguous terms and to generate `{ query, variables }` from prompts.
- **Sessions** — Tracks conversation and schema cache per session.
- **Auth** — Gen3 token generation via `credentials.json` for the Guppy API.

## Layout

- `auth/` — Gen3 credentials and token generation
- `filters/` — FilterState ↔ GraphQL filter conversion, LLM response parsing
- `graphql/` — Flat filter/query building; nested keyword extraction, PCDC/GitOps parsing, executable conversion
- `prompts/` — Prompt templates for flat and nested query generation
- `schema/` — PCDC schema loading and term standardization
- `session/` — Query memory and session manager

## Setup

- Python 3.10+.
- Install: `pip install -r requirements.txt` (or `pip install -e ".[dev]"` for dev tools).
- Copy `.env.example` to `.env` and set `GEN3_*` if you use the Gen3 tools.
- Put `credentials.json` (Gen3 refresh credentials) in the project root for API access.
- Optional: PCDC schema JSON and GitOps JSON for full mapping (see `graphql/nested.py`).

## Roadmap tooling (Gen3)

Following `ROADMAP.md` Phase 0–1:

| Step | Command |
|------|---------|
| Introspect GraphQL | `python tools/introspect_gen3.py --endpoint <url> --output data_models/gen3_introspection.json` |
| Test queries | `python tools/test_gen3_queries.py --endpoint <url> --queries data_models/test_queries.json` |
| Build topology | `python tools/build_graph_topology.py --introspection data_models/gen3_introspection.json` |

From the repo root, scripts add the project to `sys.path` so `python tools/...` works. Alternatively: `python -m tools.build_graph_topology ...`.

Run tests: `pytest tests/ -v` (requires `pip install -r requirements-dev.txt`).

## Usage

Use the modules from your app: load schema and term mappings from `schema.loader`, build prompts with `prompts.builder`, run flat/nested logic in `graphql.flat` and `graphql.nested`, and manage sessions with `session.manager`. Auth is via `auth.credentials.generate_access_token()` when calling Guppy.
