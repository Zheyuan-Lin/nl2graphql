"""
Query Generator — INTEGRATION_PLAN:
- prompts/builder.create_enhanced_prompt
- graphql.flat build_graphql_filter / build_graphql_query
- filters/conversion.getGQLFilter + SchemaTypeHandler
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from filters.conversion import FILTER_TYPE, SchemaTypeHandler, getGQLFilter
from graphql.flat import build_graphql_filter, build_graphql_query
from prompts.builder import create_enhanced_prompt

from .base import AgentContext, AgentResult, BaseAgent, strip_json_from_llm_text


class QueryGeneratorAgent(BaseAgent):
    """Prefer FilterState→getGQLFilter when schema allows; else flat criteria."""

    def execute(self, context: AgentContext) -> AgentResult:
        meta = context.metadata or {}
        if "plan" not in meta or "analysis" not in meta:
            return AgentResult(success=False, errors=["Missing plan or analysis"])

        plan = meta["plan"]
        analysis = meta["analysis"]
        schema_info = context.schema_info or {}
        complexity = analysis.get("complexity", "simple")

        use_llm = self.llm_client is not None and (
            complexity in ("moderate", "complex") or plan.get("use_nested")
        )

        if use_llm:
            return self._generate_with_llm(context, schema_info, plan)

        handler = self._schema_handler(schema_info)
        filter_state = self._conditions_to_filter_state(analysis.get("conditions", []))
        gql_from_state = getGQLFilter(filter_state, handler) if filter_state else None

        if gql_from_state is not None:
            fields = self._pick_fields(plan, meta.get("navigation", {}))
            query_str = build_graphql_query(fields)
            variables: Dict[str, Any] = {"filter": gql_from_state}
            return AgentResult(
                success=True,
                data={"query": query_str, "variables": variables},
                confidence=0.8,
                reasoning="filters.conversion.getGQLFilter + graphql.flat (INTEGRATION_PLAN)",
                next_action="validation",
            )

        criteria = self._conditions_to_criteria(analysis.get("conditions", []))
        if not criteria:
            criteria = {}

        filter_obj = build_graphql_filter(criteria)
        inner = filter_obj.get("filter", {})
        fields = self._pick_fields(plan, meta.get("navigation", {}))
        query_str = build_graphql_query(fields)
        variables = {"filter": inner}

        return AgentResult(
            success=True,
            data={"query": query_str, "variables": variables},
            confidence=0.75,
            reasoning="graphql.flat fallback (no FilterState)",
            next_action="validation",
        )

    def _schema_handler(self, schema_info: Dict[str, Any]) -> SchemaTypeHandler:
        node_properties = schema_info.get("node_properties")
        if node_properties is None and isinstance(schema_info, dict):
            if any(k in schema_info for k in ("subject", "timing", "histology")):
                node_properties = schema_info
        return SchemaTypeHandler(node_properties=node_properties or {})

    def _conditions_to_filter_state(
        self, conditions: List[Dict[str, Any]]
    ) -> Dict[str, Any] | None:
        value: Dict[str, Any] = {}
        for c in conditions:
            op = c.get("operator")
            field = c.get("field")
            if not field:
                continue
            if op == "in":
                vals = c.get("value")
                value[field] = {
                    "__type": FILTER_TYPE.OPTION,
                    "selectedValues": vals if isinstance(vals, list) else [vals],
                    "isExclusion": False,
                }
            elif op == "range":
                value[field] = {
                    "__type": FILTER_TYPE.RANGE,
                    "lowerBound": c.get("min"),
                    "upperBound": c.get("max"),
                }
        if not value:
            return None
        return {
            "__combineMode": "AND",
            "__type": FILTER_TYPE.STANDARD,
            "value": value,
        }

    def _pick_fields(self, plan: Dict[str, Any], navigation: Dict[str, Any]) -> List[str]:
        merged = plan.get("fields") or navigation.get("fields") or {}
        entry = plan.get("entry_point", "subject")
        discovered = merged.get(entry) or []
        base = ["consortium", "subject_submitter_id"]
        for name in discovered[:5]:
            if name and name not in base:
                base.append(name)
        return base[:12]

    def _conditions_to_criteria(self, conditions: List[Dict[str, Any]]) -> Dict[str, Any]:
        criteria: Dict[str, Any] = {}
        for c in conditions:
            op = c.get("operator")
            field = c.get("field")
            if not field:
                continue
            if op == "in":
                val = c.get("value")
                criteria[field] = val if isinstance(val, list) else [val]
            elif op == "range":
                criteria[field] = {"min": c.get("min"), "max": c.get("max")}
        return criteria

    def _generate_with_llm(
        self, context: AgentContext, schema_info: Dict[str, Any], plan: Dict[str, Any]
    ) -> AgentResult:
        if not self.llm_client:
            return AgentResult(success=False, errors=["LLM client not configured"])

        fb = (context.metadata or {}).get("validation_feedback")
        user_q = context.user_query
        if fb:
            user_q = f"{user_q}\n\n(Previous validation issues: {fb})"

        enriched_schema = dict(schema_info)
        if plan.get("paths"):
            enriched_schema["suggested_paths"] = plan["paths"]

        prompt = create_enhanced_prompt(user_q, enriched_schema)
        try:
            raw = self.llm_client.invoke(prompt)
            text = raw.content if hasattr(raw, "content") else str(raw)
            clean = strip_json_from_llm_text(text)
            data = json.loads(clean)
            q = data.get("query", "")
            variables = data.get("variables", {})
            if isinstance(variables, str):
                variables = json.loads(variables)
            if not q:
                return AgentResult(success=False, errors=["LLM returned empty query"])
            return AgentResult(
                success=True,
                data={"query": q, "variables": variables},
                confidence=float(data.get("confidence", 0.7)),
                reasoning="LLM generation (prompts.builder) + optional path hints",
                next_action="validation",
            )
        except (json.JSONDecodeError, TypeError, AttributeError) as e:
            return AgentResult(success=False, errors=[f"LLM generation failed: {e}"])
