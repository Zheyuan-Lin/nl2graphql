"""Base agent interface for all NL2GraphQL agents."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class AgentContext:
    """Shared context passed between agents."""

    user_query: str
    schema_info: Dict[str, Any]
    graph_topology: Optional[Dict] = None
    conversation_history: Optional[List[Dict]] = None
    metadata: Optional[Dict] = None


@dataclass
class AgentResult:
    """Result from an agent execution."""

    success: bool
    data: Optional[Dict] = None
    errors: Optional[List[str]] = None
    next_action: Optional[str] = None
    confidence: float = 0.0
    reasoning: Optional[str] = None


class BaseAgent(ABC):
    """Base class for all agents in the pipeline."""

    def __init__(self, llm_client: Any = None, config: Optional[Dict] = None):
        self.llm_client = llm_client
        self.config = config or {}

    @abstractmethod
    def execute(self, context: AgentContext) -> AgentResult:
        """Execute agent logic."""

    def _log(self, message: str, level: str = "INFO") -> None:
        """Emit to Python logging (Phase 4.4); optional console when verbose=True."""
        if self.config.get("use_logging"):
            log = logging.getLogger(f"nl2graphql.agents.{self.__class__.__name__}")
            log.log(getattr(logging, level.upper(), logging.INFO), message)
        if self.config.get("verbose"):
            print(f"[{self.__class__.__name__}] {level}: {message}")


def strip_json_from_llm_text(text: str) -> str:
    """Remove optional markdown fences and return JSON-looking substring."""
    clean = text.strip()
    if clean.startswith("```json"):
        clean = clean[7:]
    elif clean.startswith("```"):
        clean = clean[3:]
    clean = clean.rstrip("`").strip()
    return clean
