"""Registration parity: every spec has a tool, every tool has a spec."""

from helpers import registered_tools
from unity_mcp.tools.tool_specs import _SPECS

_SPEC_MCP_NAMES = frozenset(n for n, s in _SPECS.items()
                            if s.category not in ("_INTERNAL", "DEPRECATED"))


def _get_registered() -> frozenset[str]:
    from unity_mcp.server import mcp
    return frozenset(t.name for t in registered_tools(mcp).values())


def _get_first_party_registered() -> frozenset[str]:
    """Registered tools from unity_mcp.* modules (excludes external plugins)."""
    from unity_mcp.server import mcp
    tools = registered_tools(mcp)
    return frozenset(
        name for name, tool in tools.items()
        if hasattr(tool, 'fn') and tool.fn.__module__.startswith("unity_mcp.")
    )


def test_every_spec_has_registered_tool():
    """Every non-_INTERNAL _SPECS entry must be a registered MCP tool."""
    registered = _get_registered()
    missing = _SPEC_MCP_NAMES - registered
    assert not missing, f"In _SPECS but not registered: {sorted(missing)}"


def test_every_registered_tool_has_spec():
    """Every first-party registered MCP tool must have a _SPECS entry (no orphan registrations)."""
    registered = _get_first_party_registered()
    orphans = registered - _SPEC_MCP_NAMES
    assert not orphans, f"Registered but no _SPECS entry: {sorted(orphans)}"
