"""
Backend utils: schema, prompts, filters, graphql (flat + nested), auth, session.

Import from subpackages for clarity, e.g.:
  from utils.schema import parse_pcdc_schema, extract_relevant_schema, standardize_terms
  from utils.prompts import create_enhanced_prompt
  from utils.filters import parse_llm_response, SchemaTypeHandler
  from utils.graphql import decompose_query, extract_context_from_user_query, ...
  from utils.auth import generate_access_token
  from utils.session import session_manager
"""

from utils.schema import extract_relevant_schema, parse_pcdc_schema, standardize_terms
from utils.prompts import create_enhanced_prompt, create_nested_query_prompt
from utils.filters import (
    FILTER_TYPE,
    SchemaTypeHandler,
    getGQLFilter,
    getFilterState,
    parse_llm_response,
)
from utils.graphql.flat import (
    build_graphql_filter,
    build_graphql_query,
    combine_results,
    decompose_query,
    extract_query_conditions,
)
from utils.graphql.nested import (
    convert_to_executable_nested_graphql,
    extract_context_from_user_query,
    parse_gitops,
    parse_pcdc_schema_prod,
    query_processed_gitops_result,
    query_processed_pcdc_result,
)
from utils.auth import generate_access_token
from utils.session import session_manager

__all__ = [
    "parse_pcdc_schema",
    "extract_relevant_schema",
    "standardize_terms",
    "create_enhanced_prompt",
    "create_nested_query_prompt",
    "FILTER_TYPE",
    "SchemaTypeHandler",
    "getGQLFilter",
    "getFilterState",
    "parse_llm_response",
    "build_graphql_filter",
    "extract_query_conditions",
    "build_graphql_query",
    "decompose_query",
    "combine_results",
    "extract_context_from_user_query",
    "parse_pcdc_schema_prod",
    "parse_gitops",
    "query_processed_pcdc_result",
    "query_processed_gitops_result",
    "convert_to_executable_nested_graphql",
    "generate_access_token",
    "session_manager",
]
