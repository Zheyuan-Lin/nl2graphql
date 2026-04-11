"""
Query Planner — INTEGRATION_PLAN:
- graphql.nested.query_processed_pcdc_result / query_processed_gitops_result
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Tuple

from graphql.nested import query_processed_gitops_result, query_processed_pcdc_result

from .base import AgentContext, AgentResult, BaseAgent
from .mapping_utils import lowercase_term_map


class QueryPlannerAgent(BaseAgent):
    """Builds execution plan + optional keyword → PCDC / GitOps resolution."""

    def execute(self, context: AgentContext) -> AgentResult:
        meta = context.metadata or {}
        if "analysis" not in meta or "navigation" not in meta:
            return AgentResult(
                success=False,
                errors=["Missing analysis or navigation in context.metadata"],
            )

        analysis = meta["analysis"]
        navigation = meta["navigation"]
        pcdc_raw = navigation.get("pcdc_enum_map") or {}
        gitops_raw = navigation.get("gitops_field_map") or {}

        pcdc_lc = lowercase_term_map(pcdc_raw) if pcdc_raw else {}
        gitops_lc = lowercase_term_map(gitops_raw) if gitops_raw else {}

        resolved_pcdc: Dict[str, str] = {}
        resolved_gitops: Dict[str, str] = {}

        if pcdc_lc or gitops_lc:
            resolved_pcdc, resolved_gitops = self._resolve_keywords(
                context, analysis.get("keywords", []), pcdc_lc, gitops_lc
            )

        plan: Dict[str, Any] = {
            "compose": "AND",
            "use_nested": navigation.get("suggested_structure") == "nested",
            "paths": navigation.get("paths", {}),
            "entry_point": navigation.get("entry_point", "subject"),
            "keywords": analysis.get("keywords", []),
            "conditions": analysis.get("conditions", []),
            "resolved_pcdc_properties": resolved_pcdc,
            "resolved_gitops_nodes": resolved_gitops,
            "fields": self._merge_fields(navigation.get("fields"), resolved_pcdc),
        }

        return AgentResult(
            success=True,
            data=plan,
            confidence=0.85 if resolved_pcdc else 0.8,
            reasoning="Plan + optional PCDC/GitOps disambiguation (nested.py)",
            next_action="generation",
        )

    def _merge_fields(
        self,
        nav_fields: Any,
        resolved_pcdc: Dict[str, str],
    ) -> Dict[str, List[str]]:
        out: Dict[str, List[str]] = {k: list(v) for k, v in dict(nav_fields or {}).items()}
        for _kw, prop in resolved_pcdc.items():
            parts = prop.split(".")
            if len(parts) >= 2:
                node, field = parts[0], parts[-1]
                out.setdefault(node, [])
                if field not in out[node]:
                    out[node].append(field)
            elif len(parts) == 1:
                out.setdefault("subject", [])
                if prop not in out["subject"]:
                    out["subject"].append(prop)
        return out

    def _resolve_keywords(
        self,
        context: AgentContext,
        keywords: List[str],
        pcdc_lc: Dict[str, List[str]],
        gitops_lc: Dict[str, List[str]],
    ) -> Tuple[Dict[str, str], Dict[str, str]]:
        if self.llm_client and (pcdc_lc or gitops_lc):
            return asyncio.run(self._resolve_async(context, keywords, pcdc_lc, gitops_lc))
        return self._resolve_sync(keywords, pcdc_lc, gitops_lc)

    def _resolve_sync(
        self,
        keywords: List[str],
        pcdc_lc: Dict[str, List[str]],
        gitops_lc: Dict[str, List[str]],
    ) -> Tuple[Dict[str, str], Dict[str, str]]:
        resolved_pcdc: Dict[str, str] = {}
        resolved_gitops: Dict[str, str] = {}
        for kw in keywords[:12]:
            k = kw.lower()
            if k in pcdc_lc and len(pcdc_lc[k]) == 1:
                resolved_pcdc[kw] = pcdc_lc[k][0]
                prop = pcdc_lc[k][0]
                pk = prop.lower()
                if pk in gitops_lc and len(gitops_lc[pk]) == 1:
                    resolved_gitops[kw] = gitops_lc[pk][0]
        return resolved_pcdc, resolved_gitops

    async def _resolve_async(
        self,
        context: AgentContext,
        keywords: List[str],
        pcdc_lc: Dict[str, List[str]],
        gitops_lc: Dict[str, List[str]],
    ) -> Tuple[Dict[str, str], Dict[str, str]]:
        resolved_pcdc: Dict[str, str] = {}
        resolved_gitops: Dict[str, str] = {}
        llm = self.llm_client
        assert llm is not None
        for kw in keywords[:12]:
            prop = await query_processed_pcdc_result(pcdc_lc, kw, context.user_query, llm)
            if prop:
                resolved_pcdc[kw] = prop
                node = await query_processed_gitops_result(gitops_lc, prop, context.user_query, llm)
                if node:
                    resolved_gitops[kw] = node
        return resolved_pcdc, resolved_gitops
