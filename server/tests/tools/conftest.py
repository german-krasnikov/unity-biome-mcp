"""Opt-in native verification observation for orchestrator-only tests."""

from unittest.mock import AsyncMock

import pytest

from unity_mcp.adapters.core_adapters import UnityVerifyAdapter


@pytest.fixture
def native_change_observations(monkeypatch):
    probe = AsyncMock(return_value={
        "compilation": {"state": "idle"}, "references": {"missing_refs": 0, "errors": 0},
    })
    monkeypatch.setattr(UnityVerifyAdapter, "verify_after_change", probe)
    return probe
