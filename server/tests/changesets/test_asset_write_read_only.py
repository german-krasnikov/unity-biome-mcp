"""asset(write_text) in read-only mode: the snapshot of the file is a write of its own, made before _send can refuse."""
from unittest.mock import AsyncMock

import pytest
from fastmcp.exceptions import ToolError

from unity_mcp import changeset_store
from unity_mcp.tools import asset as mod


async def test_write_text_refused_in_read_only_takes_no_snapshot(tmp_path, monkeypatch):
    f = tmp_path / "a.txt"
    f.write_text("user work", encoding="utf-8")
    store = changeset_store.ContentStore(tmp_path / "store")
    monkeypatch.setattr(changeset_store, "get_store", lambda: store)
    send = AsyncMock(return_value="ok")
    monkeypatch.setattr(mod, "_send", send)
    monkeypatch.setattr(mod, "_args", lambda **kw: kw)

    def files():
        return sorted(p.name for p in (tmp_path / "store").rglob("*") if p.is_file())

    before = files()
    monkeypatch.setenv("UNITY_MCP_READ_ONLY", "1")
    with pytest.raises(ToolError, match="READ_ONLY_BLOCKED"):
        await mod._write_text_with_capture(str(f), "new")
    assert files() == before
    send.assert_not_awaited()

    monkeypatch.setenv("UNITY_MCP_READ_ONLY", "0")
    assert await mod._write_text_with_capture(str(f), "new") == "ok"
    assert files() != before  # the same call does take a snapshot when writes are allowed
