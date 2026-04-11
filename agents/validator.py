"""Validator agent — core.GraphQLValidator + optional parse_llm_response (INTEGRATION_PLAN)."""

from __future__ import annotations

from core.graphql_validator import GraphQLValidator
from filters.conversion import parse_llm_response

from .base import AgentContext, AgentResult, BaseAgent


class ValidatorAgent(BaseAgent):
    """Validates pending_query / pending_variables in context.metadata."""

    def __init__(self, llm_client=None, config=None):
        super().__init__(llm_client=llm_client, config=config or {})
        ip = (self.config or {}).get("introspection_path")
        self._validator = GraphQLValidator(introspection_path=ip)

    def execute(self, context: AgentContext) -> AgentResult:
        meta = context.metadata or {}
        query = meta.get("pending_query", "")
        variables = meta.get("pending_variables")

        vr = self._validator.validate_full(query, variables)
        if not vr["valid"]:
            return AgentResult(
                success=False,
                errors=vr.get("errors"),
                confidence=0.0,
                reasoning="GraphQLValidator.validate_full",
            )

        if (self.config or {}).get("validate_llm_json_blob"):
            raw = meta.get("pending_llm_raw")
            if isinstance(raw, str) and raw.strip():
                try:
                    parse_llm_response(raw)
                except Exception as e:
                    return AgentResult(
                        success=False,
                        errors=[f"parse_llm_response: {e}"],
                        confidence=0.0,
                    )

        return AgentResult(
            success=True,
            confidence=1.0,
            reasoning="GraphQLValidator",
        )
