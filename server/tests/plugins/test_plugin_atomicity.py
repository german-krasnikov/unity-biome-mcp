"""F3 (PR-03): plugin registration is all-or-nothing.

A plugin's register() call must never leave a partial registration behind —
neither its own tools nor a duplicate-name collision with another plugin.
See Plans/PR-03.md for the full architecture.
"""
from helpers import registered_tools
from unity_mcp.mcp_server import UnityMCP

from tests.plugins.conftest import _mk_module
from unity_mcp.plugins import _atomic

# _reset_atomic_scoped_state / _restore_gating_state autouse fixtures live in
# tests/plugins/conftest.py — applied automatically, no import needed.


def test_register_plugin_module_second_tool_raises_rolls_back_first(monkeypatch):
    """RED — first tool registered, second raises → nothing survives (exact F3 repro)."""
    monkeypatch.setattr(_atomic, "_command_owner", {})
    mcp = UnityMCP("test_plugin", on_duplicate="ignore")

    def register(m, send, args):
        @m.tool()
        def leftover():
            pass
        raise RuntimeError("boom")

    ok = _atomic.register_plugin_module(_mk_module(register), "bad", mcp, None, None)

    assert ok is False
    assert "leftover" not in registered_tools(mcp)
    failed = _atomic.get_failed_plugins()
    assert len(failed) == 1
    assert failed[0][0] == "bad"
    assert "boom" in failed[0][1]


def test_register_plugin_module_failure_does_not_affect_host_or_sibling_plugin(monkeypatch):
    """Host tool (registered before any plugin loaded) and an independent, successfully
    loaded sibling plugin both keep working after a failing plugin rolls back."""
    monkeypatch.setattr(_atomic, "_command_owner", {})
    mcp = UnityMCP("test_plugin", on_duplicate="ignore")

    def host_tool():
        pass
    mcp.add_tool(host_tool)

    def bad_register(m, send, args):
        @m.tool()
        def leftover():
            pass
        raise RuntimeError("boom")

    def good_register(m, send, args):
        @m.tool()
        def good_tool():
            pass

    ok_bad = _atomic.register_plugin_module(_mk_module(bad_register), "bad", mcp, None, None)
    ok_good = _atomic.register_plugin_module(_mk_module(good_register), "good", mcp, None, None)

    assert ok_bad is False
    assert ok_good is True
    assert "host_tool" in registered_tools(mcp)
    assert "good_tool" in registered_tools(mcp)
    assert "leftover" not in registered_tools(mcp)


def test_register_plugin_module_duplicate_tool_name_second_plugin_rejected(monkeypatch):
    """Plugin A claims 'shared_tool' first and succeeds. Plugin B also tries to claim
    'shared_tool' — B must fail with a diagnosable message, A's registration survives."""
    monkeypatch.setattr(_atomic, "_command_owner", {})
    mcp = UnityMCP("test_plugin", on_duplicate="ignore")

    def register_a(m, send, args):
        @m.tool()
        def shared_tool():
            return "A"

    def register_b(m, send, args):
        @m.tool()
        def shared_tool():
            return "B"

    ok_a = _atomic.register_plugin_module(_mk_module(register_a), "plugin_a", mcp, None, None)
    ok_b = _atomic.register_plugin_module(_mk_module(register_b), "plugin_b", mcp, None, None)

    assert ok_a is True
    assert ok_b is False
    failed = _atomic.get_failed_plugins()
    assert any("shared_tool" in msg for _, msg in failed)
    assert registered_tools(mcp)["shared_tool"].fn() == "A"


def test_register_plugin_module_same_identity_reload_no_duplicate_no_failure(monkeypatch):
    """Calling register_plugin_module twice with the SAME identity (domain-reload-style
    re-run) must not fail and must not duplicate the tool."""
    monkeypatch.setattr(_atomic, "_command_owner", {})
    mcp = UnityMCP("test_plugin", on_duplicate="ignore")

    def register(m, send, args):
        @m.tool()
        def stable_tool():
            pass

    ok1 = _atomic.register_plugin_module(_mk_module(register), "same_id", mcp, None, None)
    count_after_first = len(registered_tools(mcp))
    ok2 = _atomic.register_plugin_module(_mk_module(register), "same_id", mcp, None, None)
    count_after_second = len(registered_tools(mcp))

    assert ok1 is True
    assert ok2 is True
    assert count_after_second == count_after_first


def test_register_write_cmds_rejects_core_command_name():
    """A plugin must never reclassify an existing core command's read/write direction."""
    from unity_mcp.middleware import WRITE_CMDS
    from unity_mcp.plugin_api import register_write_cmds

    register_write_cmds("get_scene_tree")
    assert "get_scene_tree" not in WRITE_CMDS

    register_write_cmds("my_new_plugin_tool")
    try:
        assert "my_new_plugin_tool" in WRITE_CMDS
    finally:
        WRITE_CMDS.discard("my_new_plugin_tool")


def test_host_tool_collision_rejects_plugin_and_rolls_back_staged_tools(monkeypatch):
    """A plugin tool name colliding with a pre-existing HOST tool must be caught
    BEFORE the MCPServer SDK's silent add_tool() no-op (SDK: warn + return the
    existing Tool, never raise). Uses a REAL CompactMCP instance because that
    no-op behavior is a property of the SDK's ToolManager, not of
    a separate tool registry."""
    monkeypatch.setattr(_atomic, "_command_owner", {})

    mcp = UnityMCP("test_host_collision", on_duplicate="ignore")

    def host_fn():
        return "host"
    mcp.tool()(host_fn)
    original_host_tool = registered_tools(mcp)["host_fn"].fn

    def register(m, send, args):
        @m.tool()
        def plugin_ok_tool():
            pass

        @m.tool()
        def host_fn():
            return "plugin"

    ok = _atomic.register_plugin_module(_mk_module(register), "bad_plugin", mcp, None, None)

    assert ok is False
    assert registered_tools(mcp)["host_fn"].fn is original_host_tool
    assert "plugin_ok_tool" not in registered_tools(mcp)
    assert "host_fn" not in _atomic._command_owner
    failed = _atomic.get_failed_plugins()
    assert any(identity == "bad_plugin" for identity, _ in failed)


def test_api_v1_order_equivalence_register_tools_then_read_cmds(monkeypatch):
    """A plugin's own tool, added to _ALL_KNOWN by its own register_tools() call,
    must not then be rejected as 'core' by register_read_cmds() — order must not
    matter. This order (register_tools BEFORE register_read_cmds) is the one that
    fails against the old mutable _ALL_KNOWN guard."""
    monkeypatch.setattr(_atomic, "_command_owner", {})
    from unity_mcp.middleware import READ_CMDS
    from unity_mcp.plugin_api import register_read_cmds, register_tools
    from unity_mcp.tools import gating

    mcp = UnityMCP("test_plugin", on_duplicate="ignore")
    _atomic._command_owner["pre_existing_tool"] = "other_plugin"

    def register(m, send, args):
        @m.tool()
        def my_cmd():
            pass
        register_tools("SYSTEM", {"my_cmd"})
        register_read_cmds("my_cmd")

    try:
        ok = _atomic.register_plugin_module(_mk_module(register), "order_plugin_a", mcp, None, None)
        assert ok is True
        assert "my_cmd" in READ_CMDS
        assert "my_cmd" in gating._ALL_KNOWN
        assert "my_cmd" not in gating._BUILTIN_NAMES
        assert "get_scene_tree" in gating._BUILTIN_NAMES
        assert _atomic._command_owner["my_cmd"] == "order_plugin_a"
        assert _atomic._command_owner["pre_existing_tool"] == "other_plugin"
    finally:
        READ_CMDS.discard("my_cmd")


def test_api_v1_order_equivalence_read_cmds_then_register_tools(monkeypatch):
    """Same as above with the call order reversed (register_read_cmds BEFORE
    register_tools) — must produce an identical result."""
    monkeypatch.setattr(_atomic, "_command_owner", {})
    from unity_mcp.middleware import READ_CMDS
    from unity_mcp.plugin_api import register_read_cmds, register_tools
    from unity_mcp.tools import gating

    mcp = UnityMCP("test_plugin", on_duplicate="ignore")
    _atomic._command_owner["pre_existing_tool"] = "other_plugin"

    def register(m, send, args):
        @m.tool()
        def my_cmd():
            pass
        register_read_cmds("my_cmd")
        register_tools("SYSTEM", {"my_cmd"})

    try:
        ok = _atomic.register_plugin_module(_mk_module(register), "order_plugin_b", mcp, None, None)
        assert ok is True
        assert "my_cmd" in READ_CMDS
        assert "my_cmd" in gating._ALL_KNOWN
        assert "my_cmd" not in gating._BUILTIN_NAMES
        assert "get_scene_tree" in gating._BUILTIN_NAMES
        assert _atomic._command_owner["my_cmd"] == "order_plugin_b"
        assert _atomic._command_owner["pre_existing_tool"] == "other_plugin"
    finally:
        READ_CMDS.discard("my_cmd")


# Commit-time ownership validation (cross-plugin metadata, typo rejection,
# and parametrized coverage of all 5 API-v1 functions) lives in
# test_plugin_ownership.py — kept separate to stay under the 300-line budget.
