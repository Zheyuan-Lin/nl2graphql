"""Flat (subject-level) GraphQL filter and query building."""

import re
from typing import Any, Dict, List


def build_graphql_filter(criteria: Dict[str, Any]) -> Dict[str, Any]:
    """Build GraphQL filter from criteria dict (IN, min/max range, op)."""
    filters: List[Dict] = []
    for field, condition in criteria.items():
        if isinstance(condition, list):
            filters.append({"IN": {field: condition}})
        elif isinstance(condition, dict) and "min" in condition and "max" in condition:
            filters.append(
                {
                    "AND": [
                        {"GTE": {field: condition["min"]}},
                        {"LTE": {field: condition["max"]}},
                    ]
                }
            )
        elif isinstance(condition, dict) and "op" in condition:
            op = condition.get("op")
            val = condition.get("value")
            if op == "eq":
                filters.append({field: val})
            elif op == "gt":
                filters.append({"GT": {field: val}})
            elif op == "lt":
                filters.append({"LT": {field: val}})
            elif op == "gte":
                filters.append({"GTE": {field: val}})
            elif op == "lte":
                filters.append({"LTE": {field: val}})
    if len(filters) > 1:
        return {"filter": {"AND": filters}}
    if len(filters) == 1:
        return {"filter": filters[0]}
    return {"filter": {}}


def extract_query_conditions(query: str) -> Dict[str, Any]:
    """Extract race, age range, sex from query text (regex)."""
    conditions: Dict[str, Any] = {}
    race_match = re.search(r"race\s+is\s+(\w+)", query, re.IGNORECASE) or re.search(
        r"(\w+)\s+\(race\)", query, re.IGNORECASE
    )
    if race_match:
        conditions["race"] = [race_match.group(1)]
    age_range_match = re.search(
        r"age\s+between\s+(\d+)\s+and\s+(\d+)", query, re.IGNORECASE
    ) or re.search(r"between\s+(\d+)\s+and\s+(\d+)\s+years", query, re.IGNORECASE)
    if age_range_match:
        conditions["age_at_censor_status"] = {
            "min": int(age_range_match.group(1)),
            "max": int(age_range_match.group(2)),
        }
    sex_match = re.search(r"sex\s+is\s+(\w+)", query, re.IGNORECASE) or re.search(
        r"(\w+)\s+\(sex\)", query, re.IGNORECASE
    )
    if sex_match:
        conditions["sex"] = [sex_match.group(1)]
    return conditions


def build_graphql_query(fields: List[str], filter_var: str = "$filter") -> str:
    """Build subject query string with given fields and filter variable."""
    fields_str = "\n    ".join(fields)
    return f"""query ({filter_var}: JSON) {{
  subject(accessibility: accessible, offset: 0, first: 20, filter: {filter_var}) {{
    {fields_str}
  }}
}}"""


def decompose_query(query: str) -> Dict[str, Any]:
    """Split query into primary node (subject) and related node types mentioned in text."""
    node_types = [
        "subject",
        "disease_characteristic",
        "staging",
        "lab",
        "vital",
        "medical_history",
        "histology",
        "timing",
        "tumor_assessment",
    ]
    related_nodes = [n for n in node_types if n != "subject" and n in query.lower()]
    return {
        "primary_node": "subject",
        "related_nodes": related_nodes,
        "full_query": query,
    }


def combine_results(results: List[Dict], original_query: str) -> Dict[str, Any]:
    """Take first result that has 'query' key; else return empty query/variables."""
    if results and len(results) > 0 and isinstance(results[0], dict) and "query" in results[0]:
        return results[0]
    return {"query": "", "variables": {}}
