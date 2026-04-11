"""Nested GraphQL: keyword extraction, PCDC/GitOps mapping, executable conversion."""

import json
import os
import re
from typing import Any, Dict, List, Optional

# Stop words for keyword extraction
_STOP_WORDS = {
    "the",
    "a",
    "an",
    "but",
    "on",
    "at",
    "to",
    "for",
    "of",
    "with",
    "by",
    "from",
    "up",
    "about",
    "into",
    "through",
    "during",
    "before",
    "after",
    "above",
    "below",
    "between",
    "among",
    "under",
    "over",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "have",
    "has",
    "had",
    "do",
    "does",
    "did",
    "will",
    "would",
    "could",
    "should",
    "may",
    "might",
    "must",
    "can",
    "this",
    "that",
    "these",
    "those",
    "i",
    "you",
    "he",
    "she",
    "it",
    "we",
    "they",
    "me",
    "him",
    "her",
    "us",
    "them",
    "my",
    "your",
    "his",
    "her",
    "its",
    "our",
    "their",
    "who",
    "what",
    "when",
    "where",
    "why",
    "how",
    "consists",
    "participants",
    "specifically",
    "classified",
    "located",
    "as",
    "show",
    "find",
    "get",
    "select",
    "search",
    "list",
    "display",
    "return",
}


def extract_context_from_user_query(text: str) -> List[str]:
    """Extract keywords from user query (drop stop words, short tokens, numbers)."""
    words = re.split(r"[,.\s]+", text)
    return [
        w for w in words if w and len(w) >= 2 and w.lower() not in _STOP_WORDS and not w.isdigit()
    ]


def parse_pcdc_schema_prod(file: str) -> Dict[str, List[str]]:
    """Recursively map enum values to property names from PCDC schema JSON.

    Writes processed_pcdc_schema_prod.json next to the input file.
    """

    def recursive_enum_extract(obj: Any, current_key: str = None, result: Dict = None) -> Dict:
        if result is None:
            result = {}
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "enum" and isinstance(value, list) and current_key:
                    for enum_value in value:
                        if isinstance(enum_value, str):
                            if enum_value not in result:
                                result[enum_value] = []
                            if current_key not in result[enum_value]:
                                result[enum_value].append(current_key)
                else:
                    recursive_enum_extract(value, key, result)
        elif isinstance(obj, list):
            for item in obj:
                recursive_enum_extract(item, current_key, result)
        return result

    try:
        with open(file, "r", encoding="utf-8") as f:
            schema_data = json.load(f)
        result = recursive_enum_extract(schema_data)
        file_dir = os.path.dirname(file)
        output_file = os.path.join(file_dir, "processed_pcdc_schema_prod.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Processed schema saved to: {output_file}")
        return result
    except Exception as e:
        print(f"Error in parse_pcdc_schema_prod: {str(e)}")
        return {}


def parse_gitops(file: str) -> Dict[str, List[str]]:
    """Recursively map field names to GitOps table names from GitOps JSON.

    Writes processed_gitops.json next to the input file.
    """

    def recursive_fields_extract(obj: Any, result: Dict = None) -> Dict:
        if result is None:
            result = {}
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "fields" and isinstance(value, list):
                    for field in value:
                        if isinstance(field, str) and "." in field:
                            table_name, field_name = field.split(".", 1)
                            if field_name not in result:
                                result[field_name] = []
                            if table_name not in result[field_name]:
                                result[field_name].append(table_name)
                        elif isinstance(field, str) and field not in result:
                            result[field] = []
                else:
                    recursive_fields_extract(value, result)
        elif isinstance(obj, list):
            for item in obj:
                recursive_fields_extract(item, result)
        return result

    try:
        with open(file, "r", encoding="utf-8") as f:
            gitops_data = json.load(f)
        result = recursive_fields_extract(gitops_data)
        file_dir = os.path.dirname(file)
        output_file = os.path.join(file_dir, "processed_gitops.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"Processed gitops saved to: {output_file}")
        return result
    except Exception as e:
        print(f"Error in parse_gitops: {str(e)}")
        return {}


async def query_processed_pcdc_result(
    lowercase_pcdc_dict: Dict[str, List[str]],
    keyword: str,
    user_query: Any,
    llm: Any,
) -> str:
    """Resolve keyword to single PCDC property; use LLM when multiple candidates."""
    try:
        keyword_lower = keyword.lower()
        if keyword_lower not in lowercase_pcdc_dict:
            return ""
        mapping = lowercase_pcdc_dict[keyword_lower]
        if len(mapping) == 1:
            return mapping[0]
        if len(mapping) > 1:
            prompt = f"""
Multiple medical terms from the query map to overlapping or conflicting database fields.
Resolve to choose the most appropriate field.
Original Query: "{user_query}"
Current Term: "{keyword}"
Conflicting Fields: {mapping}
From the list, select the ONE field name that best matches the user query. \
Return only that field name, no explanation."""
            llm_result = llm.invoke(prompt)
            content = llm_result.content if hasattr(llm_result, "content") else str(llm_result)
            return content.strip().strip('"')
        return ""
    except Exception as e:
        print(f"Error in query_processed_pcdc_result: {str(e)}")
        return ""


async def query_processed_gitops_result(
    lowercase_gitops_dict: Dict[str, List[str]],
    pcdc_schema: str,
    user_query: Any,
    llm: Any,
) -> str:
    """Resolve PCDC property to single GitOps node; use LLM when multiple candidates."""
    try:
        if not pcdc_schema:
            return ""
        key = pcdc_schema.lower()
        if key not in lowercase_gitops_dict:
            return ""
        mapping = lowercase_gitops_dict[key]
        if len(mapping) == 0:
            return ""
        if len(mapping) == 1:
            return mapping[0]
        prompt = f"""
Multiple GitOps field nodes map to the same PCDC property. \
Choose the most contextually appropriate node.
Original Query: "{user_query}"
PCDC Schema Property: "{pcdc_schema}"
Conflicting GitOps Field Nodes: {mapping}
Examples: tumors+assessment → tumor_assessments; surgery/biopsy → biopsy_surgical_procedures; \
radiation → radiation_therapies.
Return only the ONE node name, no explanation."""
        llm_result = llm.invoke(prompt)
        content = llm_result.content if hasattr(llm_result, "content") else str(llm_result)
        return content.strip().strip('"')
    except Exception as e:
        print(f"Error in query_processed_gitops_result: {str(e)}")
        return ""


def convert_to_executable_nested_graphql(nested_graphql: str, llm: Any) -> Optional[Dict[str, Any]]:
    """Turn raw nested filter content into executable { query, variables } for Guppy."""
    _agg_q = (
        "query GetAggregation($filter: JSON) { _aggregation { "
        "subject(accessibility: all, filter: $filter) { _totalCount } } } }"
    )
    _nested_and = (
        '{ "nested": { "path": "tumor_assessments", "AND": ['
        '{ "IN": { "tumor_classification": ["Metastatic"] }}, '
        '{ "IN": { "tumor_site": ["Skin"] } }] } }'
    )
    prompt = f"""
Generate an executable nested GraphQL version based on the following nested GraphQL result.

Input nested GraphQL result:
{nested_graphql}

Output format (JSON only, no explanation):
{{
  "query": "{_agg_q}",
  "variables": {{
    "filter": {{
      "AND": [
        {{ "IN": {{ "consortium": ["INRG"] }}}},
        {_nested_and}
      ]
    }}
  }}
}}
Use aggregation query format; variables.filter must contain the full nested filter. \
Return only valid JSON."""
    try:
        response = llm.invoke(prompt)
        response_content = response.content if hasattr(response, "content") else str(response)
        clean = response_content.strip()
        if clean.startswith("```json"):
            clean = clean[7:].rstrip("`").strip()
        elif clean.startswith("```"):
            clean = clean[3:].rstrip("`").strip()
        guppy_graphql = json.loads(clean)
        if (
            isinstance(guppy_graphql, dict)
            and "query" in guppy_graphql
            and "variables" in guppy_graphql
        ):
            return guppy_graphql
        return None
    except Exception as e:
        print(f"Error in convert_to_executable_nested_graphql: {str(e)}")
        return None
