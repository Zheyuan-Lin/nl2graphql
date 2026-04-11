"""Structured logging for agents (ROADMAP Phase 4.4)."""

from __future__ import annotations

import logging
import sys
from typing import Optional, Union


def setup_nl2graphql_logging(
    level: Union[str, int] = logging.INFO,
    *,
    force: bool = False,
    stream: Optional[object] = None,
) -> None:
    """
    Configure root logging for nl2graphql when not already configured.
    Safe to call multiple times; no-op if handlers exist unless force=True.
    """
    root = logging.getLogger()
    if root.handlers and not force:
        return
    if isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=stream or sys.stderr,
        force=force,
    )


def get_agent_logger(name: str) -> logging.Logger:
    """Logger under nl2graphql.agents.*."""
    return logging.getLogger(f"nl2graphql.agents.{name}")
