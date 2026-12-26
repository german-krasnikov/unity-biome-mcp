"""Public names and editor wire commands remain separate."""

from contextlib import asynccontextmanager
from importlib import import_module
from unittest.mock import AsyncMock

import pytest
from biome_editor.public_names import public_vocabulary, validate_public_catalog
from fastmcp import Client
from fastmcp.exceptions import ToolError

from unity_mcp.tool_names import editor_payload, public_tool_names
from unity_mcp.tools.batch import batch_name_error


async def test_public_catalog_and_retired_mcp_names(monkeypatch):
    from unity_mcp.server import mcp
    from unity_mcp.tools.generated.catalog_tools import tools

    @asynccontextmanager
    async def without_editor(_server):
        yield {}

    monkeypatch.setattr(mcp, "_lifespan", without_editor)
    canonical = public_vocabulary("unity")
    validate_public_catalog("unity", tools._expected)
    async with Client(mcp) as client:
        for retired in (name for name in canonical.values() if name):
            result = await client.call_tool(retired, {}, raise_on_error=False)
            assert result.is_error, retired


@pytest.mark.parametrize("on_error,atomic", [("stop", False), ("continue", True)])
@pytest.mark.parametrize("command", ["rename_object", "client_hello", "set_tool_catalog"])
async def test_rejects_nonpublic_commands_before_sending(monkeypatch, on_error, atomic, command):
    module = import_module("unity_mcp.tools.batch")
    send = AsyncMock(return_value="[0] ok: Marker\nok:1")
    monkeypatch.setattr(module, "_send", send)
    if not atomic:
        result = await module.execute_batch(commands=f"create_node name=Marker\n{command}", on_error=on_error)
        assert f"[1] err: Unknown tool '{command}'" in result
        assert send.await_args.args[1]["commands"] == "create_node name=Marker"
        return
    with pytest.raises(ToolError, match=f"Unknown tool '{command}'"):
        await module.execute_batch(
            commands=f"create_node name=Marker\n{command}",
            on_error=on_error,
            atomic=atomic,
        )
    send.assert_not_awaited()


async def test_continue_rejects_retired_line_and_preserves_valid_public_line(monkeypatch):
    module = import_module("unity_mcp.tools.batch")
    send = AsyncMock(return_value="[0] ok: read\nok:1")
    monkeypatch.setattr(module, "_send", send)
    result = await module.execute_batch(commands="rename_object path=/Marker name=Changed\nget_scene_tree")
    assert "Unknown tool 'rename_object'" in result
    assert send.await_args.args[0] == "execute_batch"
    assert send.await_args.args[1]["commands"] == "get_scene_tree"


def test_wire_rewrites_only_outer_command_and_nested_command_positions():
    cmd, args = editor_payload(
        "execute_batch", {"commands": ' # header\n  rename_node path="/rename_node" name="get_scene_tree"\n'}
    )
    assert cmd == "batch"
    assert args["commands"] == ' # header\n  rename_object path="/rename_node" name="get_scene_tree"\n'
    assert public_tool_names("get_enabled_tools", "get_hierarchy,rename_object,batch") == (
        "get_scene_tree,rename_node,execute_batch"
    )



@pytest.mark.parametrize("separator", ["\u2028", "\x85", "\x0b", "\x0c", "\r"])
def test_wire_starts_a_line_only_where_unity_does(separator):
    text = f'delete_node path="a{separator}create_node b"\r\ncreate_node name=b\n\n'
    _, args = editor_payload("execute_batch", {"commands": text})
    assert args["commands"] == f'delete_object path="a{separator}create_node b"\r\ncreate_object name=b\n\n'


def test_batch_requires_plugin_registration_and_selection(monkeypatch):
    from unity_mcp.tools import gating

    monkeypatch.delenv("UNITY_MCP_NO_GATING", raising=False)
    monkeypatch.setattr(gating, "_ALL_KNOWN", {"example_query"})
    monkeypatch.setattr("unity_mcp.tools.batch._ALL_KNOWN", gating._ALL_KNOWN)
    monkeypatch.setattr(gating, "_session_enabled", set())
    assert batch_name_error("example_query") == "Unknown tool 'example_query'"
    gating._session_enabled.update({"example_query", "client_hello"})
    assert batch_name_error("example_query") is None
    assert batch_name_error("client_hello") == "Unknown tool 'client_hello'"
