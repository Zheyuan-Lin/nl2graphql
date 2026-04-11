"""Lightweight GraphQL query / variables checks (Phase 2-style validation, minimal deps)."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple


def validate_graphql_query(query: str, variables: Any = None) -> Tuple[bool, List[str]]:
    """
    Return (ok, errors). Does not parse full GraphQL grammar — enough for pipeline smoke checks.
    """
    errors: List[str] = []
    if not query or not str(query).strip():
        errors.append("Empty query string")
        return False, errors

    q = query.strip()
    lowered = q.lower()
    if "query" not in lowered and "mutation" not in lowered and "subscription" not in lowered:
        errors.append("Expected a GraphQL operation (query/mutation/subscription)")

    if "{" not in q or "}" not in q:
        errors.append("Unbalanced or missing braces in GraphQL document")

    if variables is not None:
        if isinstance(variables, str):
            try:
                json.loads(variables)
            except json.JSONDecodeError:
                errors.append("Variables string is not valid JSON")
        elif not isinstance(variables, dict):
            errors.append("Variables must be a dict or JSON string")

    return len(errors) == 0, errors


class GraphQLValidator:
    """
    Thin wrapper matching INTEGRATION_PLAN.md (Phase 2 validator hook).
    Optional introspection_path reserved for future schema-aware checks.
    """

    def __init__(self, introspection_path: Optional[str] = None):
        self.introspection_path = introspection_path

    def validate_full(self, query: str, variables: Any = None) -> Dict[str, Any]:
        ok, errs = validate_graphql_query(query, variables)
        return {"valid": ok, "errors": errs}
