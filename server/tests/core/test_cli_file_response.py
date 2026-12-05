"""Regression coverage for Unity responses with offloaded command results."""

import json

import pytest
from biome_mcp.transport import persistent

from unity_mcp import cli


@pytest.mark.parametrize("inline", ["", "inline output"], ids=["file-only", "mixed"])
def test_call_execute_code_retains_offloaded_path(monkeypatch, capsys, tmp_path, inline):
    output_path = str(tmp_path / "Temp" / "MCP" / "output.txt")
    code = "return 42;"
    calls = []
    closed = []

    class FakeTcpSession:
        _unity_patched = True

        def __init__(self, host, port, *, on_connect):
            assert port == 9500
            assert on_connect is cli._on_connect

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_exc):
            closed.append(self)

        async def call(self, payload, *, timeout):
            calls.append(json.loads(payload))
            return json.dumps({"id": "", "ok": True, "data": inline, "file": output_path}).encode()

    monkeypatch.setattr(persistent, "TcpSession", FakeTcpSession)
    monkeypatch.setattr("sys.argv", ["unity-biome-mcp", "--port", "9500", "call", "execute_code", f"code={code}"])

    with pytest.raises(SystemExit) as exited:
        cli.main()

    assert exited.value.code == 0
    assert len(calls) == 1
    assert len(closed) == 1
    assert calls[0]["cmd"] == "execute_code"
    assert calls[0]["args"]["code"] == code
    expected = f"Data saved to: {output_path}"
    if inline:
        expected = f"{inline}\n{expected}"
    assert capsys.readouterr().out == f"{expected}\n"
