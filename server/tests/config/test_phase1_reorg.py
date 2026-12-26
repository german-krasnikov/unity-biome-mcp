"""P-12440 Phase 1 tool surface reorganization tests."""
import pytest
from unity_mcp.tools.gating import _CORE_TOOLS, TIER1, is_visible, is_deferred, reset, enable_category

_DEMOTED_TOOLS = frozenset({
    "alias_status", "ask", "ask_user", "configure_objects",
    "get_test_results", "get_test_run", "lint_playtest",
    "release_smoke", "resolve_test_request", "setup_objects", "undo",
})


def test_promoted_compile_preflight_is_core():
    assert "compile_preflight" in _CORE_TOOLS
    assert not is_deferred("compile_preflight")


def test_promoted_mcp_status_is_core():
    assert "mcp_status" in _CORE_TOOLS
    assert not is_deferred("mcp_status")


def test_demoted_resolve_scene_refs_not_core_not_tier1():
    assert "resolve_scene_refs" not in _CORE_TOOLS
    assert "resolve_scene_refs" not in TIER1


def test_demoted_apply_scene_change_tier1_not_core():
    assert "apply_scene_change" in TIER1
    assert "apply_scene_change" not in _CORE_TOOLS


def test_bulk_demotions_not_visible_after_reset():
    reset()
    for tool in _DEMOTED_TOOLS:
        assert not is_visible(tool), f"{tool} should not be visible after reset()"


def test_demoted_tools_visible_after_discover():
    reset()
    for cat in ("SYSTEM", "SCENE", "RUNTIME", "TESTS"):
        enable_category(cat)
    for tool in _DEMOTED_TOOLS:
        assert is_visible(tool), f"{tool} should be visible after enable_category"
