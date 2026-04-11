"""
Query Understanding Agent — reuses graphql.flat + graphql.nested utilities.
"""

from __future__ import annotations

from typing import Any, Dict, List

from graphql.flat import decompose_query, extract_query_conditions
from graphql.nested import extract_context_from_user_query

from .base import AgentContext, AgentResult, BaseAgent


class QueryUnderstandingAgent(BaseAgent):
    """Analyzes user queries using existing extraction helpers (no duplicate regex)."""

    def execute(self, context: AgentContext) -> AgentResult:
        self._log(f"Analyzing query: {context.user_query}")

        conditions_raw = extract_query_conditions(context.user_query)
        decomposition = decompose_query(context.user_query)
        keywords = extract_context_from_user_query(context.user_query)
        intent = self._infer_intent(context.user_query)

        analysis: Dict[str, Any] = {
            "intent": intent,
            "entities": [decomposition["primary_node"]] + decomposition["related_nodes"],
            "conditions": self._normalize_conditions(conditions_raw),
            "keywords": keywords,
            "complexity": self._classify_complexity(keywords, decomposition["related_nodes"]),
            "ambiguities": [],
        }

        confidence = 0.8 if (conditions_raw or keywords) else 0.5

        self._log(
            f"Extracted: intent={intent}, entities={analysis['entities']}, "
            f"conditions={len(analysis['conditions'])}"
        )

        return AgentResult(
            success=True,
            data=analysis,
            confidence=confidence,
            reasoning="Extracted using rule-based utilities (graphql.flat + graphql.nested)",
            next_action="schema_navigation",
        )

    def _infer_intent(self, query: str) -> str:
        q = query.lower()
        if any(w in q for w in ["how many", "count", "number of"]):
            return "count"
        if any(w in q for w in ["average", "mean", "median"]):
            return "aggregate"
        if any(w in q for w in ["compare", "vs", "versus"]):
            return "compare"
        return "list"

    def _normalize_conditions(self, conditions: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Map flat.py condition dict to a stable list form for downstream agents."""
        normalized: List[Dict[str, Any]] = []
        for field, value in conditions.items():
            if isinstance(value, list):
                normalized.append({"field": field, "operator": "in", "value": value})
            elif isinstance(value, dict) and "min" in value and "max" in value:
                normalized.append(
                    {
                        "field": field,
                        "operator": "range",
                        "min": value["min"],
                        "max": value["max"],
                    }
                )
        return normalized

    def _classify_complexity(self, keywords: List[str], related_nodes: List[str]) -> str:
        if len(related_nodes) > 2 or len(keywords) > 10:
            return "complex"
        if len(related_nodes) > 0 or len(keywords) > 5:
            return "moderate"
        return "simple"
