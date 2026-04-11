"""
GraphQL filter conversion: FilterState <-> GQL filter, and LLM response parsing.
SchemaTypeHandler uses node_properties from utils.schema.loader.parse_pcdc_schema.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# Filter type constants
class FILTER_TYPE:
    COMPOSED = "COMPOSED"
    ANCHORED = "ANCHORED"
    STANDARD = "STANDARD"
    OPTION = "OPTION"
    RANGE = "RANGE"


FilterState = Dict[str, Any]
GqlFilter = Dict[str, Any]
GqlSimpleFilter = Dict[str, Any]


class SchemaTypeHandler:
    """Handle filter conversion for different field types based on PCDC schema."""

    def __init__(self, node_properties: Optional[Dict] = None):
        self.node_properties = node_properties or {}
        self._field_type_cache: Dict[str, Tuple[str, Dict]] = {}

    def get_field_type_info(self, field_path: str) -> Tuple[str, Dict]:
        parts = field_path.split(".")
        node_type = parts[0] if len(parts) > 1 else "subject"
        field_name = parts[-1]
        if field_path in self._field_type_cache:
            return self._field_type_cache[field_path]
        node_info = self.node_properties.get(node_type, {})
        field_info = node_info.get(field_name, {})
        field_type = "unknown"
        if "enum" in field_info:
            field_type = "enum"
        elif "type" in field_info:
            type_info = field_info["type"]
            if isinstance(type_info, list) and "number" in type_info:
                field_type = "number"
            elif isinstance(type_info, list) and "string" in type_info:
                field_type = "string"
            else:
                field_type = str(type_info)
        result = (field_type, field_info)
        self._field_type_cache[field_path] = result
        return result

    def parse_filter_value(
        self, field_name: str, filter_values: Dict[str, Any]
    ) -> Optional[GqlSimpleFilter]:
        field_type, _ = self.get_field_type_info(field_name)
        filter_type = filter_values.get("__type")
        if filter_type == FILTER_TYPE.OPTION:
            selected_values = filter_values.get("selectedValues", [])
            if selected_values:
                return {"IN": {field_name: selected_values}}
        elif filter_type == FILTER_TYPE.RANGE:
            lower_bound = filter_values.get("lowerBound")
            upper_bound = filter_values.get("upperBound")
            if lower_bound is not None and upper_bound is not None:
                return {
                    "AND": [{"GTE": {field_name: lower_bound}}, {"LTE": {field_name: upper_bound}}]
                }
            elif lower_bound is not None:
                return {"GTE": {field_name: lower_bound}}
            elif upper_bound is not None:
                return {"LTE": {field_name: upper_bound}}
        if field_type == "enum" and "value" in filter_values:
            return {field_name: filter_values["value"]}
        if field_type == "number" and "value" in filter_values:
            return {field_name: filter_values["value"]}
        if field_type == "string" and "value" in filter_values:
            return {field_name: filter_values["value"]}
        return None


def parse_anchored_filters(
    field_name: str, filter_values: Dict[str, Any], combine_mode: str
) -> List[Dict[str, Any]]:
    logger.warning("Anchored filter parsing not fully implemented: %s", field_name)
    return []


def parse_simple_filter(
    field_name: str,
    filter_values: Dict[str, Any],
    schema_handler: Optional[SchemaTypeHandler] = None,
) -> Optional[GqlSimpleFilter]:
    if schema_handler:
        return schema_handler.parse_filter_value(field_name, filter_values)
    if filter_values.get("__type") == FILTER_TYPE.OPTION:
        return {"IN": {field_name: filter_values.get("selectedValues", [])}}
    return None


def getGQLFilter(
    filter_state: Optional[FilterState],
    schema_handler: Optional[SchemaTypeHandler] = None,
) -> Optional[GqlFilter]:
    if filter_state is None or "value" not in filter_state or not filter_state["value"]:
        return None
    combine_mode = filter_state.get("__combineMode", "AND")
    if filter_state.get("__type") == FILTER_TYPE.COMPOSED:
        return {combine_mode: [getGQLFilter(fs, schema_handler) for fs in filter_state["value"]]}
    simple_filters: List[Dict] = []
    nested_filters: List[Dict] = []
    nested_filter_indices: Dict[str, int] = {}
    nested_filter_index = 0
    for filter_key, filter_values in filter_state["value"].items():
        parts = filter_key.split(".")
        field_str = parts[0]
        nested_field_str = parts[1] if len(parts) > 1 else None
        is_nested_field = nested_field_str is not None
        field_name = nested_field_str if is_nested_field else field_str
        if filter_values.get("__type") == FILTER_TYPE.ANCHORED:
            for item in parse_anchored_filters(field_name, filter_values, combine_mode):
                if "nested" in item:
                    nested = item["nested"]
                    path = nested["path"]
                    if path not in nested_filter_indices:
                        nested_filter_indices[path] = nested_filter_index
                        nested_filters.append({"nested": {"path": path, combine_mode: []}})
                        nested_filter_index += 1
                    nested_filters[nested_filter_indices[path]]["nested"][combine_mode].append(
                        {"AND": nested["AND"]}
                    )
        else:
            simple_filter = parse_simple_filter(field_name, filter_values, schema_handler)
            if simple_filter is not None:
                if is_nested_field:
                    path = field_str
                    if path not in nested_filter_indices:
                        nested_filter_indices[path] = nested_filter_index
                        nested_filters.append({"nested": {"path": path, combine_mode: []}})
                        nested_filter_index += 1
                    nested_filters[nested_filter_indices[path]]["nested"][combine_mode].append(
                        simple_filter
                    )
                else:
                    simple_filters.append(simple_filter)
    return (
        {combine_mode: simple_filters + nested_filters}
        if simple_filters or nested_filters
        else None
    )


def getFilterState(gql_filter: Optional[GqlFilter]) -> Optional[FilterState]:
    if gql_filter is None:
        return None
    combinator = list(gql_filter.keys())[0]
    filter_values = gql_filter[combinator]
    if not filter_values:
        return None
    if combinator in ("AND", "OR"):
        values: Dict[str, Any] = {}
        for filter_value in filter_values:
            value_combinator = list(filter_value.keys())[0]
            value = filter_value[value_combinator]
            if value_combinator == "IN":
                for field, val in value.items():
                    values[field] = {
                        "__type": FILTER_TYPE.OPTION,
                        "selectedValues": val,
                        "isExclusion": False,
                    }
            elif value_combinator in ("GTE", "LTE") and isinstance(value, dict):
                for field, val in value.items():
                    if field not in values:
                        values[field] = {
                            "__type": FILTER_TYPE.RANGE,
                            "lowerBound": val if value_combinator == "GTE" else None,
                            "upperBound": val if value_combinator == "LTE" else None,
                        }
                    else:
                        if value_combinator == "GTE":
                            values[field]["lowerBound"] = val
                        else:
                            values[field]["upperBound"] = val
            elif value_combinator == "nested" and isinstance(value, dict):
                path = value.get("path")
                nested_combinator = "AND"
                for key in value:
                    if key in ("AND", "OR"):
                        nested_combinator = key
                        break
                for nested_filter in value.get(nested_combinator, []):
                    nvc = list(nested_filter.keys())[0]
                    nv = nested_filter[nvc]
                    if nvc == "IN":
                        for field, val in nv.items():
                            values[f"{path}.{field}"] = {
                                "__type": FILTER_TYPE.OPTION,
                                "selectedValues": val,
                                "isExclusion": False,
                            }
        return {"__combineMode": combinator, "__type": FILTER_TYPE.STANDARD, "value": values}
    return None


def parse_llm_response(response_content: str, query_type: str = "") -> Dict[str, Any]:
    try:
        result = json.loads(response_content)
        logger.info("%s - Successfully parsed JSON directly", query_type)
        return result
    except Exception as e:
        logger.warning("%s - Failed to parse JSON: %s", query_type, e)
        content = response_content.strip()
        if not content.endswith("}"):
            content += "}"
        try:
            result = json.loads(content)
            logger.info("%s - Fixed and parsed JSON successfully", query_type)
            return result
        except Exception:
            logger.warning("%s - Still failed to parse, extracting manually", query_type)
            result = {"query": "", "variables": "{}"}
            try:
                query_match = re.search(r'"query":\s*"([^"]*)"', content)
                if query_match:
                    result["query"] = query_match.group(1)
                variables_start = content.find('"variables":')
                if variables_start != -1:
                    brace_start = content.find("{", variables_start)
                    if brace_start != -1:
                        brace_count = 0
                        end_pos = brace_start
                        for i in range(brace_start, len(content)):
                            if content[i] == "{":
                                brace_count += 1
                            elif content[i] == "}":
                                brace_count -= 1
                                if brace_count == 0:
                                    end_pos = i
                                    break
                        if brace_count == 0:
                            result["variables"] = content[brace_start : end_pos + 1]
            except Exception as extract_error:
                logger.error("%s - Failed to extract: %s", query_type, extract_error)
            return result
