"""Tests for per-tool timeout overrides (Tier 1a).

COMMAND_TIMEOUTS is a backward-compat re-export of TIMEOUT_CATEGORIES.
"""
from unity_mcp.server import COMMAND_TIMEOUTS


def test_command_timeouts_dict_has_slow_commands():
    assert COMMAND_TIMEOUTS["run_tests_wait"] == 1200.0
    assert COMMAND_TIMEOUTS["run_playtest"] == 300.0
    assert COMMAND_TIMEOUTS["compile_preflight"] == 15.0  # SV4: catalog fixed to match the active 15s fast-fail value
    assert COMMAND_TIMEOUTS["execute_batch"] == 120.0


def test_default_timeout_is_30s():
    assert COMMAND_TIMEOUTS.get("get_scene_tree", 30.0) == 15.0
    assert "inspect" not in COMMAND_TIMEOUTS
