"""Shared fixtures (ROADMAP Phase 0.2)."""

from __future__ import annotations

from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def sample_user_queries() -> list[str]:
    return [
        "How many patients?",
        "Show male patients with leukemia",
        "What is the response rate for induction therapy?",
        "Patients diagnosed before age 10",
    ]


@pytest.fixture(scope="session")
def minimal_introspection_path(project_root: Path) -> Path:
    return project_root / "tests" / "fixtures" / "minimal_introspection.json"
