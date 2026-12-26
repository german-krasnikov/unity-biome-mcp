"""The visibility sets, command sets and timeouts are derived from the catalog.

The values themselves are held by golden/tool_surface.txt; here is only the rule of derivation, without tool names.
The legacy category names are no derivation: gating.py writes them by hand, so their groups are stated here once more.
"""
from unity_mcp import middleware_types as mw
from unity_mcp.timeout_categories import DEFAULT_TIMEOUT, TIMEOUT_CATEGORIES
from unity_mcp.tools import gating
from unity_mcp.tools.tool_specs import _SPECS


def names(rule):
    return {name for name, spec in _SPECS.items() if rule(spec) and spec.category not in gating._EXCLUDED_CATEGORIES}


def test_the_derived_sets_follow_the_catalog():
    assert names(lambda s: s.core) == set(gating._CORE_TOOLS)
    assert names(lambda s: s.core or s.tier1) == set(gating.TIER1)
    assert names(lambda s: s.direct_only) == set(gating._DIRECT_ONLY)
    public = names(lambda s: s.category != "_INTERNAL")
    assert public <= gating._ALL_KNOWN
    assert not names(lambda s: s.category == "_INTERNAL") & gating._ALL_KNOWN
    for name in public - names(lambda s: s.category in ("CORE", "DEPRECATED")):
        assert name in gating._THEMED_CATEGORIES[_SPECS[name].category], name


def test_the_command_sets_and_timeouts_follow_the_catalog():
    assert {n for n, s in _SPECS.items() if s.mutability == "write"} <= mw.WRITE_CMDS
    assert {n for n, s in _SPECS.items() if s.mutability == "read"} <= mw.READ_CMDS
    assert not mw.WRITE_CMDS & mw.READ_CMDS
    assert {n for n, s in _SPECS.items() if s.runtime_only} | {"watch_add"} <= mw._RUNTIME_ONLY_CMDS
    assert not {n for n, s in _SPECS.items() if not s.runtime_only} & mw._RUNTIME_ONLY_CMDS
    assert TIMEOUT_CATEGORIES == {n: s.timeout_s for n, s in _SPECS.items() if s.timeout_s != DEFAULT_TIMEOUT}


def test_a_plugin_can_add_a_read_command():
    from unity_mcp.plugin_api import register_read_cmds
    register_read_cmds("__test_plugin_tool__")
    assert "__test_plugin_tool__" in mw.READ_CMDS
    mw.READ_CMDS.discard("__test_plugin_tool__")


def test_the_default_timeout():
    assert DEFAULT_TIMEOUT == 30.0


def test_the_legacy_category_names_open_these_groups():
    groups = {
        "object": ["SCENE", "COMPONENTS"], "animation": ["MEDIA"], "asset": ["ASSETS"], "advanced": ["SYSTEM"],
        "ui": ["UGUI", "UITOOLKIT"], "ugui": ["UGUI"], "uitoolkit": ["UITOOLKIT"], "runtime": ["RUNTIME", "TESTS"],
        "connection": ["SYSTEM"], "session": ["SYSTEM"], "profiling": ["RUNTIME"], "rendering": ["MEDIA"],
        "debug": ["RUNTIME"], "perf": ["RUNTIME"], "plugins": ["SYSTEM"],
    }
    for name, keys in groups.items():
        members = set().union(*(gating._THEMED_CATEGORIES[key] for key in keys))
        assert members and members <= gating.CATEGORIES[name], name
