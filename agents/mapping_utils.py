"""Helpers for PCDC / GitOps maps used by the planner (INTEGRATION_PLAN)."""

from __future__ import annotations

from typing import Dict, List


def lowercase_term_map(enum_to_props: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """Map lowercased enum / term strings to property name lists (for nested.query_processed_*)."""
    out: Dict[str, List[str]] = {}
    for term, props in enum_to_props.items():
        key = term.lower() if isinstance(term, str) else str(term).lower()
        out[key] = props
    return out
