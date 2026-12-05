"""M8 characterization test — golden snapshot of gating.py's derived collections.

Phase 2 update: CORE shrunk from 24 to 15 (9 tools demoted to SYSTEM tier1).
Phase 1a update: CORE shrunk from 15 to 11 (delete_node/reparent_node/scene/search_scene → SCENE tier1).
Phase 1b update: runtime tools demoted; set_active/validate_references/execute_code/undo promoted.
18 themed categories replaced with 8 task-oriented ones.
"""

_CORE_TOOLS_SNAPSHOT = frozenset({
    # Wave 2: 'do' demoted from CORE to SYSTEM direct_only (10 tools)
    "execute_batch", "create_node", "editor",
    "get_compile_errors", "get_component", "get_console_logs", "get_scene_tree",
    "inspect", "manage_component", "set_component_property",
    # sprint1-2: execute_code promoted (#04)
    "execute_code",
    # P-12440 Phase 1: compile_preflight + mcp_status promoted; 4 scene/verify demoted
    "compile_preflight", "mcp_status",
})

_TIER1_SNAPSHOT = frozenset({
    # 13 CORE tools
    "execute_batch", "compile_preflight", "create_node", "editor", "execute_code",
    "get_compile_errors", "get_component", "get_console_logs", "get_scene_tree",
    "inspect", "manage_component", "mcp_status", "set_component_property",
    # 23 TIER1-only (non-core) — P-12440 Phase 1; +2 mark_console/get_console_logs_since (B2); +1 get_changeset (T16)
    "apply_scene_change", "await_compile",
    "mark_console", "get_changeset", "get_console_logs_since",
    "delete_node", "discover_tools",
    "lint_scene_refs",
    "permission_prompt", "reconnect_unity", "resolve_tool_schema",
    "run_playtest", "run_playtest_suite", "run_tests", "run_tests_wait",
    "scene", "scene_change_plan", "screenshot",
    "search_scene", "set_active", "reparent_node",
    "sync_compilation", "validate_references", "verify_after_change",
    # Step 1: intent tools promoted to tier1
    "ui_intent", "vfx_intent", "uitk_intent",
})

_ALL_KNOWN_SNAPSHOT = frozenset({
    "analyze_lod_culling", "animation", "animator", "animator_intent",
    "apply_template", "ask", "ask_user", "asset", "auto_fix", "auto_wire",
    "autofit_collider", "await_compile", "bake", "execute_batch", "budget_status", "build",
    "cancel_test_run", "check_colliders", "checkpoint", "compile_preflight", "configure_objects",
    "create_node", "create_ui", "debug", "debug_animator", "debug_physics",
    "delete_node", "diagnose", "discover_tools", "do", "doctor", "editor",
    "execute_code", "find_nodes", "fingerprint",
    "get_capabilities", "get_changeset", "get_changes", "get_compile_errors", "get_component",
    "list_components", "get_console_logs", "get_enabled_tools", "get_frame_stats",
    "get_scene_tree", "get_memory", "get_metrics", "describe_node",
    "get_schema", "get_selection", "get_spatial_context", "get_test_count",
    "get_test_progress", "get_test_results", "get_test_run", "get_watches", "inspect", "invoke_method",
    "list_connections", "list_skills", "list_templates", "list_test_runs",
    "load_session",
    "manage_component", "material", "material_audit", "menu", "move_to",
    "navmesh_query", "object_diff", "particle", "permission_prompt", "ping_object",
    "prefab", "profile", "project_settings", "query_state", "recompile",
    "reconnect_unity", "references", "region_clear", "render_analyze",
    "resolve_test_request", "resolve_tool_schema", "run_playtest", "run_playtest_suite", "run_tests",
    "save_session",
    "export_playtest_aliases_to_defs",
    "attach_uitk", "inspect_uitk", "lint_playtest", "lint_playtest_suite", "lint_scene_refs", "lint_ugui", "lint_uitk",
    "uitk_element", "uitk_file",
    "save_skill", "save_template", "scan_scene", "scene", "scene_diff",
    "scene_environment", "scene_health", "screenshot", "screenshot_baseline",
    "screenshot_compare", "scriptable_object", "search_scene", "set_active",
    "set_llm_config", "set_material", "reparent_node", "set_properties",
    "set_component_property", "set_property_delta", "set_rect",
    "setup_objects", "shader", "smart_build", "snapshot", "spatial_query",
    "sync_playtest_aliases_from_defs",
    "sync_compilation", "test_step", "timeline", "transfer_object", "ui_intent",
    "undo", "unwire_event", "use_skill", "validate_triggers",
    "validate_playtest_aliases", "validate_references", "verify_after_change", "vfx_intent",
    "wait_until", "watch", "wire_event",
})

_THEMED_CATEGORIES_SNAPSHOT = {
    "SCENE": {
        # Phase 1a additions: demoted from CORE
        "delete_node", "scene", "search_scene", "reparent_node",
        "apply_scene_change", "autofit_collider", "check_colliders", "configure_objects",
        "find_nodes", "list_components", "describe_node", "get_selection",
        "get_spatial_context", "navmesh_query", "object_diff", "ping_object",
        "region_clear", "rename_node", "scene_change_plan", "scene_diff",
        "scene_environment", "set_active", "set_material", "set_properties",
        "set_property_delta", "set_sibling_index", "setup_objects", "spatial_query",
        "transfer_object", "validate_triggers",
    },
    "COMPONENTS": {"auto_wire", "references", "unwire_event", "wire_event"},
    "ASSETS": {"asset", "bake", "material", "material_audit", "prefab", "project_settings",
               "scriptable_object", "shader"},
    "MEDIA": {
        "analyze_lod_culling", "animation", "animator", "particle",
        "render_analyze", "screenshot", "screenshot_baseline", "screenshot_compare",
        "timeline", "vfx_intent",
    },
    "UGUI": {"create_ui", "lint_ugui", "set_rect", "ui_intent"},
    "UITOOLKIT": {"attach_uitk", "inspect_uitk", "lint_uitk", "uitk_element", "uitk_file"},
    "VERIFY": {
        "await_compile", "compile_preflight", "diagnose", "get_changeset", "lint_scene_refs",
        "resolve_scene_refs", "scan_scene", "scene_health", "validate_references",
        "verify_after_change",
    },
    "RUNTIME": {
        "mark_console", "debug", "debug_animator", "debug_physics", "get_console_logs_since",
        "get_frame_stats", "get_memory", "get_metrics", "get_watches",
        "invoke_method", "move_to", "profile", "query_state",
        "snapshot", "wait_until", "watch",
    },
    "TESTS": {
        "cancel_test_run", "export_playtest_aliases_to_defs", "get_test_count", "get_test_progress",
        "get_test_results", "get_test_run", "lint_playtest", "lint_playtest_suite", "list_test_runs",
        "resolve_test_request",
        "run_playtest", "run_playtest_suite", "run_tests",
        "run_tests_wait", "sync_playtest_aliases_from_defs", "test_step",
        "validate_playtest_aliases",
    },
    "SYSTEM": {
        "alias_status", "animator_intent", "apply_template", "ask", "ask_user",
        "auto_fix", "budget_status", "build", "checkpoint", "discover_tools", "doctor",
        "execute_code", "fingerprint", "get_capabilities", "get_changes",
        "get_enabled_tools", "get_schema", "list_connections", "list_skills",
        "list_templates", "load_session", "mcp_status", "menu", "permission_prompt",
        "recompile", "reconnect_unity", "resolve_tool_schema", "save_session",
        "save_skill", "save_template", "set_llm_config", "smart_build",
        "sync_compilation", "undo", "use_skill",
    },
}

_CATEGORY_SIZES_SNAPSHOT = {
    # Phase 1a: object grows +4 (delete_node/reparent_node/scene/search_scene added to SCENE)
    # Session 2: animation/rendering shrunk (UGUI/UITOOLKIT split from MEDIA); ui now UGUI+UITOOLKIT
    "advanced": 34, "animation": 10, "asset": 7, "connection": 34, "debug": 17,
    "object": 29, "perf": 17, "plugins": 34, "profiling": 17, "rendering": 10,
    "runtime": 30, "session": 34, "ui": 6,
    "ugui": 4, "uitoolkit": 2,
}

_TIMEOUT_CATEGORIES_SNAPSHOT = {
    "apply_scene_change": 120.0,
    "ask_user": 300.0, "execute_batch": 120.0, "build": 300.0,
    "compile_preflight": 15.0,  # SV4: catalog fixed to match the active 15s fast-fail value
    "execute_code": 60.0, "export_package": 120.0, "fingerprint": 10.0,
    "cancel_test_run": 10.0, "get_changeset": 5.0, "get_console_logs": 10.0, "get_scene_tree": 15.0,
    "get_test_count": 10.0, "get_test_run": 10.0, "get_version": 5.0,
    "import_package": 120.0,
    "inspect_uitk": 15.0, "lint_playtest": 60.0, "lint_playtest_suite": 120.0,
    "lint_ugui": 15.0, "lint_uitk": 15.0, "package": 60.0,
    "list_playtest_files": 10.0, "list_test_runs": 10.0,
    "ping": 5.0, "resolve_test_request": 10.0, "run_playtest": 300.0,
    "run_playtest_suite": 3600.0, "run_tests_wait": 1200.0,
    "resolve_scene_refs": 15.0, "search_scene": 15.0, "uitk_element": 15.0,
    "verify_after_change": 600.0,
    "uitk_intent": 60.0,
    # SV4: recompile/query_state move from code into the catalog (were absent here).
    # lint_scene_refs also gains a catalog TIMEOUT (30.0), but TIMEOUT_CATEGORIES omits any
    # entry equal to DEFAULT_TIMEOUT (30.0), so it still has no key here.
    "recompile": 60.0, "query_state": 10.0,
}


def test_core_tools_exact_snapshot():
    from unity_mcp.tools.gating import _CORE_TOOLS
    assert set(_CORE_TOOLS) == set(_CORE_TOOLS_SNAPSHOT)


def test_tier1_exact_snapshot():
    from unity_mcp.tools.gating import TIER1
    assert set(TIER1) == set(_TIER1_SNAPSHOT)


def test_all_known_contains_snapshot():
    """Subset check, not exact — register_tools() (plugin self-registration) can
    legitimately grow _ALL_KNOWN at runtime in environments with extra plugins."""
    from unity_mcp.tools.gating import _ALL_KNOWN
    missing = _ALL_KNOWN_SNAPSHOT - set(_ALL_KNOWN)
    assert not missing, f"tools dropped from _ALL_KNOWN by refactor: {sorted(missing)}"


def test_themed_categories_contains_snapshot():
    """Subset check per key, not exact — register_tools() can add plugin tools into
    an existing themed key at runtime in plugin-loaded environments."""
    from unity_mcp.tools.gating import _THEMED_CATEGORIES
    for key, expected_tools in _THEMED_CATEGORIES_SNAPSHOT.items():
        actual_tools = set(_THEMED_CATEGORIES.get(key, []))
        missing = expected_tools - actual_tools
        assert not missing, f"_THEMED_CATEGORIES[{key!r}] dropped tools by refactor: {sorted(missing)}"


def test_categories_sizes_at_least_snapshot():
    """Lower-bound check, not exact — CATEGORIES can only grow via register_tools()
    in environments with extra installed plugins."""
    from unity_mcp.tools.gating import CATEGORIES
    for key, min_size in _CATEGORY_SIZES_SNAPSHOT.items():
        actual_size = len(CATEGORIES.get(key, set()))
        assert actual_size >= min_size, f"CATEGORIES[{key!r}] shrank: {actual_size} < {min_size}"


def test_timeout_categories_exact_snapshot():
    from unity_mcp.timeout_categories import TIMEOUT_CATEGORIES
    assert TIMEOUT_CATEGORIES == _TIMEOUT_CATEGORIES_SNAPSHOT


def test_default_timeout_unchanged():
    from unity_mcp.timeout_categories import DEFAULT_TIMEOUT
    assert DEFAULT_TIMEOUT == 30.0
