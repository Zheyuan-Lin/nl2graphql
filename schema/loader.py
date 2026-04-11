"""Load and parse PCDC schema; extract relevant schema and standardize terms."""

import json
import re
from typing import Any, Dict, Tuple


def parse_pcdc_schema(schema_file: str) -> Tuple[Dict, Dict]:
    """Parse PCDC schema and build property mappings. Returns (node_properties, term_mappings)."""
    try:
        with open(schema_file, "r") as f:
            schema = json.load(f)

        node_properties: Dict[str, Any] = {}
        term_mappings: Dict[str, Any] = {}

        if "subject.yaml" in schema:
            for key, value in schema.items():
                if ".yaml" in key:
                    node_type = key.split(".")[0]
                    if "properties" in value:
                        node_properties[node_type] = {}
                        for prop, details in value["properties"].items():
                            if prop not in [
                                "type",
                                "id",
                                "project_id",
                                "created_datetime",
                                "updated_datetime",
                                "state",
                            ]:
                                node_properties[node_type][prop] = details
                                if "enum" in details:
                                    term_mappings[prop] = details["enum"]
                                if "term" in details:
                                    for term in details.get("term", []):
                                        if isinstance(term, dict) and "$ref" in term:
                                            term_name = term["$ref"].split("/")[-1]
                                            term_mappings[term_name] = prop
        else:
            node_properties["subject"] = {
                "consortium": {
                    "enum": ["INSTRuCT", "MaGIC", "INRG", "NODAL", "INTERACT", "HIBISCUS", "ALL"]
                },
                "sex": {"enum": ["Female", "Male", "Other", "Unknown", "Not Reported"]},
                "race": {
                    "enum": [
                        "American Indian or Alaska Native",
                        "Asian",
                        "Black or African American",
                        "Native Hawaiian or Other Pacific Islander",
                        "White",
                        "Multiple races",
                        "Other",
                        "Unknown",
                        "Not Reported",
                    ]
                },
                "ethnicity": {
                    "enum": [
                        "Hispanic or Latino",
                        "Not Hispanic or Latino",
                        "Unknown",
                        "Not Reported",
                    ]
                },
                "age_at_censor_status": {"type": ["number"]},
            }
            term_mappings = {
                "male": "sex",
                "female": "sex",
                "men": "sex",
                "women": "sex",
                "age": "age_at_censor_status",
                "years old": "age_at_censor_status",
                "multiracial": "race",
                "white": "race",
                "black": "race",
                "asian": "race",
                "hispanic": "ethnicity",
                "latino": "ethnicity",
            }

        return node_properties, term_mappings
    except Exception as e:
        print(f"Failed to parse PCDC schema: {str(e)}")
        return _fallback_schema()


def _fallback_schema() -> Tuple[Dict, Dict]:
    """Return minimal fallback schema on parse failure."""
    node_properties = {
        "subject": {
            "consortium": {
                "enum": ["INSTRuCT", "MaGIC", "INRG", "NODAL", "INTERACT", "HIBISCUS", "ALL"]
            },
            "sex": {"enum": ["Female", "Male", "Other", "Unknown", "Not Reported"]},
            "race": {
                "enum": [
                    "American Indian or Alaska Native",
                    "Asian",
                    "Black or African American",
                    "Native Hawaiian or Other Pacific Islander",
                    "White",
                    "Multiple races",
                    "Other",
                    "Unknown",
                    "Not Reported",
                ]
            },
            "ethnicity": {
                "enum": ["Hispanic or Latino", "Not Hispanic or Latino", "Unknown", "Not Reported"]
            },
            "age_at_censor_status": {"type": ["number"]},
        }
    }
    term_mappings = {
        "male": "sex",
        "female": "sex",
        "men": "sex",
        "women": "sex",
        "age": "age_at_censor_status",
        "years old": "age_at_censor_status",
        "multiracial": "race",
        "white": "race",
        "black": "race",
        "asian": "race",
        "hispanic": "ethnicity",
        "latino": "ethnicity",
    }
    return node_properties, term_mappings


def extract_relevant_schema(query: str, node_properties: Dict) -> Dict:
    """Extract schema for node types mentioned in the query. Defaults to subject if none found."""
    relevant_schema: Dict[str, Any] = {}
    node_types = ["subject", "disease_characteristic", "staging", "lab", "vital", "medical_history"]
    for node_type in node_types:
        if node_type in query.lower():
            relevant_schema[node_type] = node_properties.get(node_type, {})
    if not relevant_schema:
        relevant_schema["subject"] = node_properties.get("subject", {})
    return relevant_schema


def standardize_terms(user_input: str, term_mappings: Dict) -> str:
    """Standardize user input terms to PCDC schema terms (e.g. male -> sex)."""
    standardized_input = user_input
    common_mappings = {
        "male": "sex",
        "female": "sex",
        "men": "sex",
        "women": "sex",
        "age": "age_at_censor_status",
        "years old": "age_at_censor_status",
        "multiracial": "race",
        "white": "race",
        "black": "race",
        "asian": "race",
        "hispanic": "ethnicity",
        "latino": "ethnicity",
    }
    for term, mapped_term in common_mappings.items():
        pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        standardized_input = pattern.sub(f"{term} ({mapped_term})", standardized_input)
    for term, mapped_term in term_mappings.items():
        if isinstance(mapped_term, str):
            pattern = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
            standardized_input = pattern.sub(f"{term} ({mapped_term})", standardized_input)
    return standardized_input
