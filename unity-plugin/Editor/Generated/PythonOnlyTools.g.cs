// Generated from dsl/tools.biome
// source-sha256=75c7b93d85eabd3e4a271d24824956aef2edb686212a94a61548368ae88b29ec
// Edit the source, then run biome generate.

namespace UnityMCP.Editor
{
    // The tools that only the Python server implements (PYTOOL lines of dsl/tools.biome): a direct TCP caller gets an actionable error.
    internal static class PythonOnlyTools
    {
        internal static readonly System.Collections.Generic.HashSet<string> Names = new System.Collections.Generic.HashSet<string>
        {
"animator_intent",
"apply_scene_change",
"apply_template",
"ask",
"auto_fix",
"await_compile",
"brief_build",
"budget_status",
"checkpoint_create",
"checkpoint_restore",
"configure_objects",
"mark_console",
"debug",
"discover_tools",
"do",
"doctor",
"get_changeset",
"get_console_logs_since",
"get_metrics",
"lint_playtest_suite",
"list_connections",
"list_skills",
"list_templates",
"load_session",
"mcp_status",
"navmesh_query",
"permission_prompt",
"reconnect_unity",
"release_smoke",
"resolve_tool_schema",
"run_playtest_suite",
"run_tests_wait",
"save_session",
"save_skill",
"save_template",
"scene_change_plan",
"screenshot_baseline",
"screenshot_compare",
"set_llm_config",
"set_properties",
"setup_objects",
"smart_build",
"snapshot",
"sync_compilation",
"ui_intent",
"uitk_intent",
"use_skill",
"verify_after_change",
"vfx_intent",
"watch",
        };
    }
}
