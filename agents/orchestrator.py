"""Orchestrates the agentic NL2GraphQL pipeline."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from .base import AgentContext
from .generator import QueryGeneratorAgent
from .logging_support import get_agent_logger, setup_nl2graphql_logging
from .planner import QueryPlannerAgent
from .schema_navigator import SchemaNavigatorAgent
from .self_correction import SelfCorrectionAgent
from .understanding import QueryUnderstandingAgent
from .validator import ValidatorAgent


class AgenticPipeline:
    """Understanding → Navigation → Planning → Generation → Validation (+ optional correction)."""

    def __init__(self, llm_client: Any = None, config: Optional[Dict[str, Any]] = None):
        self.config = dict(config or {})
        self.max_retries = int(self.config.get("max_retries", 3))
        if self.config.get("setup_logging"):
            self.config.setdefault("use_logging", True)
            setup_nl2graphql_logging(self.config.get("log_level", "INFO"))
        self._pipeline_log = get_agent_logger("AgenticPipeline")

        self.understanding = QueryUnderstandingAgent(llm_client, self.config)
        self.navigator = SchemaNavigatorAgent(
            topology_path=self.config.get("topology_path"),
            config=self.config,
        )
        self.planner = QueryPlannerAgent(llm_client, self.config)
        self.generator = QueryGeneratorAgent(llm_client, self.config)
        self.validator = ValidatorAgent(config=self.config)
        self.corrector = SelfCorrectionAgent(llm_client, self.config)

    def process(
        self,
        user_query: str,
        schema_info: Dict[str, Any],
        graph_topology: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self._pipeline_log.info(
            "pipeline.start query_chars=%d has_topology=%s",
            len(user_query),
            graph_topology is not None,
        )

        context = AgentContext(
            user_query=user_query,
            schema_info=schema_info,
            graph_topology=graph_topology,
            metadata={},
        )

        r1 = self.understanding.execute(context)
        self._pipeline_log.debug("stage.understanding success=%s", r1.success)
        if not r1.success or not r1.data:
            return self._fail("Understanding failed", r1.errors)
        context.metadata["analysis"] = r1.data

        r2 = self.navigator.execute(context)
        self._pipeline_log.debug("stage.navigation success=%s", r2.success)
        if not r2.success or not r2.data:
            return self._fail("Navigation failed", r2.errors)
        context.metadata["navigation"] = r2.data

        r3 = self.planner.execute(context)
        self._pipeline_log.debug("stage.planning success=%s", r3.success)
        if not r3.success or not r3.data:
            return self._fail("Planning failed", r3.errors)
        context.metadata["plan"] = r3.data

        r4 = self.generator.execute(context)
        self._pipeline_log.debug("stage.generation success=%s", r4.success)
        if not r4.success or not r4.data:
            return self._fail("Generation failed", r4.errors)

        query = r4.data["query"]
        variables = r4.data.get("variables", {})
        gen_confidence = r4.confidence

        last_val = None
        for attempt in range(self.max_retries):
            context.metadata["pending_query"] = query
            context.metadata["pending_variables"] = variables
            last_val = self.validator.execute(context)
            if last_val.success:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                self._pipeline_log.info(
                    "pipeline.success corrections=%d elapsed_ms=%.2f", attempt, elapsed_ms
                )
                return {
                    "success": True,
                    "query": query,
                    "variables": variables,
                    "metadata": {
                        "analysis": context.metadata.get("analysis"),
                        "navigation": context.metadata.get("navigation"),
                        "plan": context.metadata.get("plan"),
                        "corrections": attempt,
                        "confidence": gen_confidence,
                        "elapsed_ms": elapsed_ms,
                    },
                }

            context.metadata["validation_errors"] = last_val.errors or []
            cr = self.corrector.execute(context)
            if cr.success and cr.data:
                query = cr.data.get("query", query)
                variables = cr.data.get("variables", variables)
            else:
                # INTEGRATION_PLAN: regenerate via Query Generator with validation feedback
                context.metadata["validation_feedback"] = last_val.errors or []
                regen = self.generator.execute(context)
                if regen.success and regen.data:
                    query = regen.data.get("query", query)
                    variables = regen.data.get("variables", variables)
                    continue
                break

        return self._fail(
            "Validation failed after retries",
            (last_val.errors if last_val else None),
        )

    def _fail(self, message: str, details: Optional[List[str]]) -> Dict[str, Any]:
        return {"success": False, "error": message, "details": details or []}
