"""TDD: console.py — #10 mark_id parsing + keyword/count_only forwarding."""
import time
from unittest.mock import AsyncMock, MagicMock, patch

_MARGIN = 0.5  # asked for in addition: the way to Unity takes time


def _freeze_time(monkeypatch, now: float):
    from unity_mcp import console_since
    from unity_mcp.tools import console
    mock_time = MagicMock(wraps=time)
    mock_time.time.side_effect = lambda: now
    monkeypatch.setattr(console, "_time", mock_time)
    monkeypatch.setattr(console_since, "time", mock_time)


def _patch_get_console_send(monkeypatch, response="logs"):
    """Patch _send/_args on console AND catalog_tools: get_console_logs is FORWARD (SV4), so
    get_console_logs_since's call to it runs on catalog_tools's _send, not console's."""
    from unity_mcp.tools import console
    from unity_mcp.tools.generated import catalog_tools
    mock_send = AsyncMock(return_value=response)
    args_fn = lambda **kw: {k: v for k, v in kw.items() if v is not None}
    for module in (console, catalog_tools):
        monkeypatch.setattr(module, "_send", mock_send)
        monkeypatch.setattr(module, "_args", args_fn)
    return mock_send


async def test_mark_id_standard_format(monkeypatch):
    """'mark:1234.5' → ts=1234.5, since_s = now - 1234.5."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:1234.5")
    call_args = mock_send.call_args[0][1]
    assert abs(call_args["since"] - _MARGIN - (10000.0 - 1234.5)) < 0.01


async def test_mark_id_with_label(monkeypatch):
    """'mark:1234.5:my label' → ts=1234.5."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:1234.5:my label")
    call_args = mock_send.call_args[0][1]
    assert abs(call_args["since"] - _MARGIN - (10000.0 - 1234.5)) < 0.01


async def test_mark_id_with_colons_in_label(monkeypatch):
    """'mark:1234.5:label:with:colons' → ts=1234.5 (only split on first colon after 'mark:')."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:1234.5:label:with:colons")
    call_args = mock_send.call_args[0][1]
    assert abs(call_args["since"] - _MARGIN - (10000.0 - 1234.5)) < 0.01


async def test_mark_id_bare_float(monkeypatch):
    """Bare float string '9999.0' → ts=9999.0 (no 'mark:' prefix needed)."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("9999.0")
    call_args = mock_send.call_args[0][1]
    assert abs(call_args["since"] - _MARGIN - 1.0) < 0.01


async def test_mark_id_invalid_returns_error(monkeypatch):
    """Non-parseable mark_id → 'err: invalid mark_id'."""
    from unity_mcp.tools import console
    mock_send = AsyncMock(return_value="logs")
    monkeypatch.setattr(console, "_send", mock_send)
    _freeze_time(monkeypatch, 10000.0)

    result = await console.get_console_logs_since("not_a_float")
    assert result == "err: invalid mark_id"
    mock_send.assert_not_called()


async def test_mark_id_future_timestamp_returns_error(monkeypatch):
    """mark_id timestamp in the future → 'err: mark_id timestamp in future'."""
    from unity_mcp.tools import console
    mock_send = AsyncMock(return_value="logs")
    monkeypatch.setattr(console, "_send", mock_send)
    _freeze_time(monkeypatch, 1000.0)  # now=1000, mark=9999 is future

    result = await console.get_console_logs_since("mark:9999.0")
    assert result == "err: mark_id timestamp in future"


async def test_keyword_forwarded(monkeypatch):
    """keyword= param forwarded to get_console_logs call."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:9000.0", keyword="error")
    call_args = mock_send.call_args[0][1]
    assert call_args.get("keyword") == "error"


async def test_count_only_forwarded(monkeypatch):
    """count_only=True forwarded to get_console_logs as 'true' string."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch, "5")
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:9000.0", count_only=True)
    call_args = mock_send.call_args[0][1]
    assert call_args.get("count_only") == "true"


# ── P-NEW-3: Epoch counter ─────────────────────────────────────────────────────

async def test_mark_has_epoch_segment(monkeypatch):
    """mark_console() must include ':e{N}' epoch segment."""
    from unity_mcp.tools import console
    _freeze_time(monkeypatch, 5000.0)
    result = await console.mark_console()
    assert ":e" in result, f"Expected ':eN' in mark, got: {result!r}"


async def test_epoch_monotonically_increasing(monkeypatch):
    """Two consecutive mark_console() calls must have strictly increasing epoch."""
    from unity_mcp.tools import console
    _freeze_time(monkeypatch, 5000.0)
    m1 = await console.mark_console()
    m2 = await console.mark_console()
    epoch1 = int(m1.split(":e")[1].split(":")[0])
    epoch2 = int(m2.split(":e")[1].split(":")[0])
    assert epoch2 == epoch1 + 1, f"Expected epoch2=epoch1+1, got {epoch1}→{epoch2}"


async def test_epoch_in_mark_does_not_break_timestamp_parse(monkeypatch):
    """'mark:9000.0:e3' → parser extracts ts=9000.0 correctly."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:9000.0:e3")
    call_args = mock_send.call_args[0][1]
    assert abs(call_args["since"] - _MARGIN - 1000.0) < 0.01


async def test_epoch_with_label_does_not_break_parse(monkeypatch):
    """'mark:9000.0:e3:my_label' → parser extracts ts=9000.0 correctly."""
    from unity_mcp.tools import console
    mock_send = _patch_get_console_send(monkeypatch)
    _freeze_time(monkeypatch, 10000.0)

    await console.get_console_logs_since("mark:9000.0:e3:my_label")
    call_args = mock_send.call_args[0][1]
    assert abs(call_args["since"] - _MARGIN - 1000.0) < 0.01


# ── P-NEW-3: Overflow signal ───────────────────────────────────────────────────

def _setup_console_send(monkeypatch, raw_response: str):
    mock_send = _patch_get_console_send(monkeypatch, raw_response)
    _freeze_time(monkeypatch, 10000.0)
    return mock_send


async def test_overflow_signal_detected(monkeypatch):
    """P-413: C# overflow is a warning appended to entries, not a hard error."""
    _setup_console_send(monkeypatch, "#MCP_INTERNAL overflow:5\n[Error] foo")
    from unity_mcp.tools import console
    result = await console.get_console_logs_since("mark:9000.0")
    assert not result.startswith("err:"), f"Got: {result!r}"
    assert "[Error] foo" in result, f"Entry missing: {result!r}"
    assert "overflow=5" in result, f"Warning missing: {result!r}"


async def test_overflow_no_error_lines_still_warns(monkeypatch):
    """P-413: overflow tag alone returns warning (not error), entries may be empty."""
    _setup_console_send(monkeypatch, "#MCP_INTERNAL overflow:1")
    from unity_mcp.tools import console
    result = await console.get_console_logs_since("mark:9000.0")
    assert not result.startswith("err:"), f"Got: {result!r}"
    assert "overflow" in result, f"Warning missing: {result!r}"


async def test_overflow_zero_count_treated_as_clean(monkeypatch):
    """No overflow tag → clean result returned."""
    _setup_console_send(monkeypatch, "[Log] foo")
    from unity_mcp.tools import console
    result = await console.get_console_logs_since("mark:9000.0")
    assert result == "[Log] foo", f"Got: {result!r}"


async def test_mcp_internal_non_overflow_still_stripped(monkeypatch):
    """Non-overflow #MCP_INTERNAL line stripped; no entries → sentinel returned."""
    _setup_console_send(monkeypatch, "#MCP_INTERNAL [+3 older problem entries dropped]")
    from unity_mcp.tools import console
    result = await console.get_console_logs_since("mark:9000.0")
    assert "#MCP_INTERNAL" not in result
    assert "overflow" not in result
    assert result == "(no entries since mark)"
