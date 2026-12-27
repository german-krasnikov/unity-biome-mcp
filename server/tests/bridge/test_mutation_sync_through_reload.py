"""The mutation lane's sync helper recovers from one dropped ACK and nothing else."""
import types

import pytest
from fastmcp.exceptions import ToolError

from tests.mutation._canary import sync_through_reload
from unity_mcp.errors import UncertainDeliveryError


def _uncertain() -> ToolError:
    error = ToolError("Unity unreachable")
    error.__cause__ = UncertainDeliveryError(cmd="sync", op_id="op-1", delivery="ACCEPTED")
    return error


def _harness(outcomes, states=("ready",)):
    calls = []
    outcomes, states = iter(outcomes), iter(states)

    async def sync_compilation(timeout):
        calls.append("sync")
        outcome = next(outcomes)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def raw_send(cmd, args):
        calls.append(cmd)
        return f"sync_status|epoch=1|state={next(states)}"

    return types.SimpleNamespace(sync_compilation=sync_compilation), raw_send, calls


async def test_clean_sync_is_not_repeated():
    sdk, raw_send, calls = _harness(["sync clean (no compile needed)"])
    assert await sync_through_reload(sdk, raw_send) == "sync clean (no compile needed)"
    assert calls == ["sync"]


async def test_dropped_ack_waits_for_idle_then_syncs_once_more(monkeypatch):
    monkeypatch.setattr("tests.mutation._canary._SETTLE_POLL_S", 0)
    sdk, raw_send, calls = _harness(
        [_uncertain(), "sync clean (no compile needed)"], states=("reloading", "ready"))
    with pytest.warns(UserWarning, match="raced a domain reload"):
        assert await sync_through_reload(sdk, raw_send) == "sync clean"
    assert calls == ["sync", "sync_status", "sync_status", "sync"]


async def test_compile_failure_after_recovery_is_reported():
    sdk, raw_send, _ = _harness([_uncertain(), "error CS1002"])
    with pytest.warns(UserWarning):
        assert await sync_through_reload(sdk, raw_send) == "error CS1002"


async def test_second_dropped_ack_fails():
    sdk, raw_send, calls = _harness([_uncertain(), _uncertain()])
    with pytest.warns(UserWarning), pytest.raises(ToolError):
        await sync_through_reload(sdk, raw_send)
    assert calls.count("sync") == 2


async def test_other_tool_errors_are_not_retried():
    sdk, raw_send, calls = _harness([ToolError("boom")])
    with pytest.raises(ToolError, match="boom"):
        await sync_through_reload(sdk, raw_send)
    assert calls == ["sync"]
