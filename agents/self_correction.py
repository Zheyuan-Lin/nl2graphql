"""Self-correction agent — optional LLM-based fix loop."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from .base import AgentContext, AgentResult, BaseAgent, strip_json_from_llm_text


class SelfCorrectionAgent(BaseAgent):
    """
    Reads validation_errors + pending_query + pending_variables from context.metadata;
    returns updated query/variables when LLM is available.
    """

    def execute(self, context: AgentContext) -> AgentResult:
        meta = context.metadata or {}
        errors: List[str] = list(meta.get("validation_errors") or [])
        query = meta.get("pending_query", "")
        variables = meta.get("pending_variables")

        if not errors:
            return AgentResult(success=False, errors=["No validation errors to correct"])
        if not self.llm_client:
            return AgentResult(
                success=False,
                errors=["Self-correction requires an LLM client"],
            )

        prompt = (
            "Fix this GraphQL request. Return JSON only with keys query and variables.\n"
            f"Validation errors: {errors}\n"
            f"Query:\n{query}\n"
            f"Variables:\n{variables!r}\n"
        )
        try:
            raw = self.llm_client.invoke(prompt)
            text = raw.content if hasattr(raw, "content") else str(raw)
            clean = strip_json_from_llm_text(text)
            data: Dict[str, Any] = json.loads(clean)
            new_q = data.get("query", "")
            new_v = data.get("variables", {})
            if isinstance(new_v, str):
                new_v = json.loads(new_v)
            if not new_q:
                return AgentResult(success=False, errors=["LLM returned empty query"])
            return AgentResult(
                success=True,
                data={"query": new_q, "variables": new_v},
                confidence=0.6,
                reasoning="LLM self-correction",
            )
        except (json.JSONDecodeError, TypeError, AttributeError) as e:
            return AgentResult(success=False, errors=[str(e)])
