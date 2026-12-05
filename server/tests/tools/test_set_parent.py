"""Tests for reparent_node tool."""

from helpers import registered_tools
import pytest
from unittest.mock import AsyncMock
from fastmcp.exceptions import ToolError
from unity_mcp.tools import objects


async def test_set_parent_sends_correct_command(mock_bridge, bridge_response):
    """reparent_node sends cmd=reparent_node with path, parent; omits world_position_stays when default True (Pattern A')."""
    bridge_response(data="ok")
    from unity_mcp.tools.objects import reparent_node
    await reparent_node(path="/A", parent="/B")
    args = mock_bridge.send.call_args[0][1]
    assert mock_bridge.send.call_args[0][0] == "reparent_node"
    assert args["path"] == "/A"
    assert args["parent"] == "/B"
    assert "world_position_stays" not in args


async def test_set_parent_null_parent(mock_bridge, bridge_response):
    """reparent_node with parent=None does not send parent key."""
    bridge_response(data="ok")
    from unity_mcp.tools.objects import reparent_node
    await reparent_node(path="/A", parent=None)
    args = mock_bridge.send.call_args[0][1]
    assert "parent" not in args


async def test_set_parent_world_position_stays_false(mock_bridge, bridge_response):
    """world_position_stays=False sends 'false' string."""
    bridge_response(data="ok")
    from unity_mcp.tools.objects import reparent_node
    await reparent_node(path="/A", parent="/B", world_position_stays=False)
    args = mock_bridge.send.call_args[0][1]
    assert args["world_position_stays"] == "false"


async def test_delete_object_sends_force_true(mock_bridge, bridge_response):
    bridge_response(data="ok")
    from unity_mcp.tools.objects import delete_node
    await delete_node(path="/A", force=True)
    args = mock_bridge.send.call_args[0][1]
    assert args["force"] == "true"


async def test_delete_object_omits_force_when_false(mock_bridge, bridge_response):
    bridge_response(data="ok")
    from unity_mcp.tools.objects import delete_node
    await delete_node(path="/A", force=False)
    args = mock_bridge.send.call_args[0][1]
    assert "force" not in args


async def test_set_parent_error_raises_tool_error(mock_bridge):
    """reparent_node raises ToolError when Unity returns ok=False."""
    mock_bridge.send = AsyncMock(return_value={"ok": False, "err": "Object not found"})
    from unity_mcp.tools.objects import reparent_node
    with pytest.raises(ToolError, match="Object not found"):
        await reparent_node(path="/Missing", parent="/Root")


async def test_delete_object_error_raises_tool_error(mock_bridge):
    """delete_node raises ToolError when Unity returns ok=False."""
    mock_bridge.send = AsyncMock(return_value={"ok": False, "err": "Object not found"})
    from unity_mcp.tools.objects import delete_node
    with pytest.raises(ToolError, match="Object not found"):
        await delete_node(path="/Missing")


def test_set_parent_registered_as_rw_idem_tool():
    """reparent_node is registered with the idempotent-write annotation (the tool catalog states it as RW_IDEM)."""
    from unity_mcp.server import mcp
    annotations = registered_tools(mcp)["reparent_node"].annotations
    assert annotations.idempotent_hint is True
    assert annotations.read_only_hint is False
