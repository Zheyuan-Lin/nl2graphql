"""Tests for tools.introspect_gen3 (mocked HTTP)."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

pytest.importorskip("httpx")

import tools.introspect_gen3 as intro  # noqa: E402


def test_introspect_gen3_success(tmp_path: Path) -> None:
    fake = {
        "data": {
            "__schema": {
                "queryType": {"name": "Query", "fields": [{"name": "subject"}]},
                "types": [{"name": "Query", "kind": "OBJECT"}],
            }
        }
    }
    mock_resp = MagicMock()
    mock_resp.json.return_value = fake
    mock_resp.raise_for_status = MagicMock()
    mock_resp.status_code = 200

    out = tmp_path / "out.json"
    with patch("tools.introspect_gen3.httpx.post", return_value=mock_resp):
        result = intro.introspect_gen3("https://example.test/graphql", None, out)

    assert result is not None
    assert out.exists()
