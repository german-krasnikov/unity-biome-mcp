# Feature: MCP Server

## Overview

Python MCP server for controlling Unity Editor. `UnityMCP` (a `CompactMCP`
subclass) + ConnectionSlot + capability gating + the middleware pipeline. External
plugins can add tools dynamically. No output schema is declared, so results stay
compact text or MCP media blocks. Derive the
current tool and middleware counts from code/tests; do not preserve them here.

## Architecture (for Architect)

Selected files and ownership boundaries (not an exhaustive generated tree):

```
server/src/unity_mcp/
├── server.py           # FastMCP instance, lifespan, tool registration
├── bridge/              # UnityBridge, ConnectionSlot, heartbeat, retry, lockfile
├── reload/              # compile_state, reload_state, sync, reload_ladder
├── middleware.py        # Middleware state and feature composition; owns the session alias cache
├── middleware_alias.py  # Pure alias functions (stdlib only): parse_aliases_from_hierarchy, parse_aliases_from_get_aliases, resolve_aliases_in_args, strip_alias_block
├── middleware_pipeline.py  # wrap_send() — assembles all hooks in order
├── plugin_api.py       # Stable public API for external plugins
├── resources.py        # MCP Resources: static (hierarchy, console, editor, categories) + dynamic (biome://go/cs/pfb/mat/so) via search_context
├── tools/
│   ├── __init__.py     # Tool module registry
│   ├── _annotations.py # MCP ToolAnnotations constants (RO, RW, RW_IDEM, DEL)
│   ├── _common.py      # bind() helper — uniform binding across register() functions
│   ├── tool_specs.py   # merges the ToolSpec metadata (categories, tiers, timeouts, mutability, surfaces) that dsl/tools.biome generates
│   ├── gating.py       # Capability gating: CORE, TIER1, category-based filtering, catalog
│   ├── schema_registry.py  # Tool schema lazy-loading
│   ├── objects.py      # get_component/inspect/find/set_component_property/create/delete/manage_component/set_active/rename_node/wire_event/unwire_event/set_material/reparent_node/set_property_delta/transfer_object/object_diff
│   ├── scene.py        # get_scene_tree, scene, search_scene, fingerprint, scene_diff, scene_environment, save/load_session, screenshot_baseline/compare, get_changes
│   ├── console.py      # get_console_logs, get_compile_errors (B2: split from scene.py)
│   ├── screenshot.py   # screenshot + optional configured sampling description
│   ├── editor_control.py  # editor (play/pause/stop/select), ping_object, undo, checkpoint, get_capabilities (B2: split from scene.py)
│   ├── testing.py      # run_tests, get_test_results, get_test_count, get_test_progress (B2: split from scene.py)
│   ├── code_intel.py   # compile_preflight, await_compile
│   ├── runtime.py      # invocation, waits, state queries, movement and playtest execution
│   ├── batch.py        # batch, references, validate_references + DRY serialization
│   ├── spatial.py      # spatial_query, validate_triggers, get_spatial_context, scan_scene, check_colliders
│   ├── ui.py           # uGUI, menu and shader wrappers
│   ├── uitk.py         # UI Toolkit inspection, files, attachment and live elements
│   ├── codegen.py      # execute_code, get_schema, auto_fix, smart_build
│   ├── skills.py       # save_skill, use_skill, list_skills, apply_template, save_template, list_templates
│   ├── animation.py    # animation, timeline, animator, particle
│   ├── asset.py        # asset, material, prefab, scriptable_object, project_settings, get_enabled_tools
│   ├── connection.py   # list_connections, reconnect_unity
│   ├── autobatch.py    # setup_objects, set_properties, configure_objects
│   ├── auto_wire.py    # auto_wire — fill null ObjectReference fields by name/type matching
│   ├── do_tool.py      # sampled NL intent → validated plan → batch execute
│   ├── ask_tool.py     # read-only question → route → optional sampled summary
│   ├── ask_user_tool.py     # ask_user — interactive question shown as Unity UI card
│   ├── animator_intent_tool.py  # Domain-specific animator NL
│   ├── vfx_intent_tool.py       # Domain-specific VFX NL
│   ├── ui_intent_tool.py        # Domain-specific UI NL
│   ├── intent_common.py         # Shared intent infrastructure
│   ├── permission_prompt_tool.py  # --permission-prompt-tool MCP handler for Claude CLI
│   ├── budget_tool.py           # budget_status tool (sampling spend tracking)
│   ├── metrics_tool.py          # Performance metrics
│   ├── meta.py         # discover_tools, doctor, resolve_tool_schema, set_llm_config, alias_status
│   ├── diagnose.py     # Python wrapper for C# diagnose command
│   ├── diagnostics.py  # Performance and diagnostics tools (Play Mode and editor)
│   ├── debug_tool.py   # AI-assisted debugging: gather diagnostic context
│   ├── profiling.py    # get_frame_stats, profile sessions, get_memory
│   ├── rendering.py    # render_analyze — dispatches to RenderAnalyzer.cs
│   ├── scene_health.py # Scene hierarchy/health audit
│   ├── watch.py        # Watch system — path-based field polling in Play Mode
│   ├── transaction.py       # scene_change_plan + apply_scene_change (transactional scene edits)
│   └── verify.py            # verify_after_change orchestration
└── plugins/
    └── __init__.py              # Plugin discovery and loading
```

### Tool surface

The complete roster is derived from `dsl/tools.biome` and the registration tests;
it is not maintained in this architecture document. `AI/tools-reference.md`
owns visibility and schema-loading behavior, while generated
`docs/tools-schema/index.md` owns exhaustive public parameters.

Categories, tiers and schema deferral are owned by
[`tools-reference.md`](tools-reference.md).

### Compile-Tool Corroboration (v0.7.0+)

`get_compile_errors`, `await_compile`, `auto_fix`, and `ask` cross-verify clean responses via `editor_log.py`: an out-of-band reader of Unity's `Editor.log` that catches cases where the in-plugin C# reporter is itself broken (stale bytecode, unsafe to trust). It overrides only when both signals agree that the log shows errors and the DLL is stale; a fresh DLL signal remains trusted.

**get_unity_events:** Returns all UnityEvent fields on a component with fully-qualified
target paths. Replaces manual `get_component` + parsing when auditing event wiring.

### Capability Gating (gating.py)

- CORE tools remain visible with full schemas. Tier 1 bypasses category gating,
  but Unity settings can still hide a non-CORE Tier 1 tool.
- Categories enabled per-session via `discover_tools(category, enable=True)`
- Double-filtered: Python gating × Unity-side MCPSettings (cache of Unity-disabled tools from `get_disabled_tools`)
- Plugin self-registration: `gating.register_tools("category", tools_set)` adds
  tools to the category-gated surface; plugins have no tier1 escape hatch

`server_filtering.filter_tools()` applies two ordered visibility stages:

1. `_apply_gating()` exposes CORE, Tier 1, and session-enabled categories.
2. The Unity disabled-tool cache removes matching names, except CORE tools,
   which remain visible by contract.

Schema stripping happens only after both stages. Category visibility and the
disabled cache affect `ListTools`; they are not authorization boundaries.

**Client label:** the first `ListTools` request of a connection sends the client
name to Unity. See [`connection-tools.md`](connection-tools.md#set_client_label).

### Server Startup

```python
# server.py
# mcp_server.UnityMCP keeps results as compact text or media blocks (no output schema)
mcp = UnityMCP("UnityMCP", lifespan=lifespan, reject_unknown_args=True, ...)
register_all(mcp, _send, _args, get_slot=lambda: slot, ...)
load_plugins(mcp, _send, _args)
register_resources(mcp, _send, _args)

# Port configuration (v0.57.0)
# - DEFAULT_PORT = 9500 centralized in constants.py (replaces magic strings)
# - Discovered from ~/.unity-biome-mcp/ports/*.port or UNITY_MCP_PORT env;
#   main() renames a legacy ~/.unity-mcp directory once
# - Used throughout: lockfile creation, bridge connection, test harnesses

@asynccontextmanager
async def lifespan(app):
    # 1. Auto-discover Unity port from ~/.unity-biome-mcp/ports/*.port or UNITY_MCP_PORT env
    # 2. Stop duplicate or orphaned MCP server processes, then delete stale lock and port files
    # 3. Acquire this session's presence lock:
    #    ~/.unity-biome-mcp/server-{port}-{pid}.lock
    # 4. Create ConnectionSlot, connect bridge
    # 5. Build middleware (on by default through ToolHinter; UNITY_MCP_MIDDLEWARE adds sampling)
    # 6. Wire ToolHinter (default on, disable with UNITY_MCP_HINTS=0)
    # 7. Wire budget tracking (default on, disable with UNITY_MCP_BUDGET=0)
    # 8. Wire optional layers: SceneBrief, SpeculativeLayer, Lessons, Watchdog, Inference
    # 9. Fetch the disabled-tools cache, start heartbeat, register reconnect callbacks
    yield
    # Shutdown: stop heartbeat, cancel watchdog, close bridge, release lock

def main():
    _last_useful_activity = time.monotonic()
    _last_transport_activity = time.monotonic()
    _in_flight_count = 0
    _start_idle_watchdog()  # daemon thread, see "Idle watchdog and orphan exit"
    transport = os.environ.get("UNITY_MCP_TRANSPORT", "stdio")
    if transport == "http":
        port = int(os.environ.get("UNITY_MCP_HTTP_PORT", "8765"))
        mcp.run(transport="http", host="127.0.0.1", port=port, host_origin_protection=True)
    else:
        mcp.run(transport="stdio")
```

### Idle watchdog and orphan exit

A daemon thread has two idle paths:

- **Subagent path:** `UNITY_MCP_USEFUL_IDLE_TIMEOUT` (seconds, default 0 = off).
  Exits when useful activity is idle longer, whatever the parent does.
- **Idle parent / orphan path:** `UNITY_MCP_IDLE_TIMEOUT` (seconds), else
  `idle_timeout_min` in `~/.unity-biome-mcp/global-config.json` (default 30
  minutes). With a live parent the process stays and the bridge is suspended
  (`dormant`) when auto-suspend is on (`UNITY_MCP_AUTO_SUSPEND`, default on).
  With a dead parent the process exits.

Separately, the bridge heartbeat watches the parent PID captured at import.
`GlobalConfig` decides: a permanent bridge keeps running; otherwise it waits the
orphan grace period (2 minutes by default), schedules a hard exit and stops the
heartbeat. Overrides: `UNITY_MCP_TERMINATE_ORPHAN`,
`UNITY_MCP_ORPHAN_GRACE_MIN`.

**Activity Tracking Split (v1.x)**:
- `_last_useful_activity` — updated by `_touch_useful_activity()` before every MCP tool dispatch (in `_send()`). Measures work being done.
- `_last_transport_activity` — updated by `_touch_transport_activity()` on successful heartbeat ping. Measures transport-layer connectivity.
- `_in_flight_count` — counter incremented/decremented around `_send()` calls (try/finally guard). Watchdog skips idle check if `_in_flight_count > 0` — prevents premature exit while a tool is executing.
- Backward-compat alias: `_touch_activity = _touch_useful_activity` for legacy code.

### Bridge / Connection

One `ConnectionSlot` holds one `UnityBridge` per server process. Framing, status
values, heartbeat, reconnect backoff, retry and reload behavior are owned by
[`tcp-bridge.md`](tcp-bridge.md).

### Duplicate server cleanup

At startup `lifespan` calls `biome_mcp.server_control.evict_duplicate_servers` on
`~/.unity-biome-mcp`. It stops other MCP servers that have the same parent process
or a dead parent (SIGTERM, then SIGKILL; `taskkill` on Windows). The installer uses
`stop_server` from the same module. Neither is an MCP tool. Lock files are
described in [`tcp-bridge.md`](tcp-bridge.md).

### Compile status

The compile probe and the Unity state file are owned by
[`tcp-bridge.md`](tcp-bridge.md).

The internal `compile_status` command returns `<state>|<seconds>|reload=<sync state>`:

```
idle|8.2|reload=idle            # clean, last compile duration
idle-never|0|reload=idle        # nothing compiled this session
idle-failed|3.1|reload=failed
compiling|2.3|reload=compiling
idle-stale|310.0|reload=idle    # compiling for more than 300 s, wedge suspected
```

The `reload=` field is `SyncHelper.SyncState` (`idle`, `compiling`, `ready` or
`failed`) and is always present.

**console mark_id format (v0.89.x):** `mark_console()` accepts any non-empty string as
label. `get_console_logs_since(mark)` uses tolerant parsing — leading `mark:`, timestamps,
and label suffixes are all handled. `keyword` and `count_only` params are forwarded
to the underlying `get_console_logs` call.

```python
# All equivalent:
mark = await mark_console()                      # → "mark:1720000000.0:e1"
mark = await mark_console(label="before_spawn")  # → "mark:1720000000.0:e2:before_spawn"
errors = await get_console_logs_since(mark, keyword="NullRef", count_only=True)
# → "3"  (count of matching errors since mark)
```

### Auto-Batch (autobatch.py)

- `setup_objects(specs)` — create+configure multiple objects (one per line DSL)
- `set_properties(path, props)` — set multiple properties (component.prop=value)
- `configure_objects(config)` — configure multiple objects (/Path component.prop=value)
- All expand internally to `execute_batch` commands

### Intent Meta-Tools

- `do(intent, dry_run)` — sampled NL → plan → validate → batch execute
- `ask(question)` — read-only deterministic route with optional sampled summary
- `animator_intent`, `vfx_intent`, `ui_intent`, `uitk_intent` — constrained
  domain-specific intent tools; deterministic templates bypass sampling where supported

### MCP Resources (resources.py)

Static and dynamic resource URIs registered with `biome://` scheme:

**Static resources:**
- `biome://scene/hierarchy` — current scene hierarchy summary
- `biome://console/errors` — recent console errors
- `biome://editor/state` — editor state (play mode, scene, selection)
- `biome://tools/categories` — available tool categories

`register_operations_skill` also serves the bundled operations skill under
`skill://unity-mcp-operations/`.

**Dynamic resources** (auto-refreshed on connect/reconnect). They need the
Chat.CLI assembly, which provides `search_context`; without it none are registered.
- `biome://go/<path>` — GameObject at hierarchy path; reads via `inspect` command
- `biome://cs/<path>` — C# script asset; reads via `asset` command
- `biome://pfb/<path>` — Prefab asset; reads via `prefab` command
- `biome://mat/<path>` — Material asset; reads via `material` command
- `biome://so/<path>` — ScriptableObject asset; reads via `scriptable_object` command

**Registration and refresh:**
- `refresh_dynamic()` queries `search_context` TCP command (no args, max 200 results)
- C# `SearchContextPlugin` returns TSV: typeCode, path, displayName
- Python parses TSV and creates `FunctionResource` entries for each result
- Stale URIs removed, new URIs added on each refresh
- Called automatically on server lifespan init and on TCP reconnect

### Sampling service

`sampling.py` exports `sampling_service`; other callers construct their own
`SamplingService`. All instances share one class-level semaphore
(`UNITY_MCP_VISUAL_CONCURRENCY`, default 4). `UNITY_MCP_VISUAL_VERIFY=1` enables
sampled visual verification. Spend tracking is wired in `server_lifespan.py`.

### Plugin System

Discovery sources:
1. **pkgutil built-in**: discovers modules inside `plugins/` package
2. **entry_points**: `importlib.metadata.entry_points(group="unity_mcp.plugins")` for pip-installed packages
3. **UNITY_MCP_PLUGIN_DIRS**: env var pointing to filesystem directories with plugin modules

`UNITY_MCP_SKIP_PLUGINS` skips plugins by name prefix. Atomic registration is
described in [`architecture.md`](architecture.md).

Each plugin implements `register(mcp, send_fn, args_fn)`. Plugin API facade (`plugin_api.py`) provides stable exports: `API_VERSION`, `RO`, `RW`, `RW_IDEM`, `DEL`, `SamplingService`, `strip_fences`, `sanitize_intent`, `register_dsl_tools()`, `register_read_cmds()`, `register_write_cmds()`, `register_tools()`, `register_features()`.

### Code Intel Tools (server 0.4.0)

**await_compile:** Read-only observation of an already-triggered compile/reload.
It returns compile errors as plain text, retries the expected domain-reload
disconnect, and supports `timeout=0` for one immediate check. Use `sync_compilation`
after an external code or package edit because observation alone does not trigger
the refresh/compile handshake.

- `compile_preflight` — pre-compile validation + type inference for code edits

### Deferred tool schemas

`resolve_tool_schema(tools="comma,separated,names")` returns the full schema of
deferred tools as plain text. Which tools are deferred is owned by
[`tools-reference.md`](tools-reference.md).

### Chat Relay Permissions and User Input

The Python relay normalizes backend output before C# sees it (`stream_transform.py` for stream-json backends, `adapters/acp_parser.py` for ACP). The chat window receives `ChatEvent` values:

- `PermissionPrompt` events render `ToolApprovalCard`, apply Ask/Agent policy, and send responses via `RelayBackend.SendControlResponse()`
- `AskUser` events render `AskUserCard` with user choice collection
- `PlanUpdate` events render `PlanStepCard` with Approve/Reject buttons for agent plan steps
- `FileChange` events display brief change notifications
- `CapabilitiesChanged` events update provider capability state

Do not add backend-native JSON-RPC or stream parsers to the C# window. The
canonical detailed relay contract is [`agent-chat.md`](agent-chat.md).

### Middleware (on by default)

The current layers and order are defined by `middleware_pipeline.py` and its
focused tests. They cover retry/circuit behavior, taint and dead-write guards,
path/alias resolution, blast-radius and batch checks, optional configured
sampling verification, Play Mode routing, caching/distillation, and
post-mutation evidence. Do not maintain a numeric layer count here.

**Alias Resolution (middleware_alias.py):**

Two hooks wired into `wrap_send()` (middleware_pipeline.py):
- **Hook 1 (pre-call):** resolve `$name` in arg values using `_alias_cache` before the call reaches Unity. Whole-value only: `"$hp"` resolves, `"/prefix/$hp"` does NOT (define a VAL alias for the full path instead). Per-key extraction from pipe format: `path`/`paths` → `segment[0]`, `component` → `segment[1]`, `field`/`prop` → `segment[2]`, all others → full pipe value. Comma-separated keys (`paths`, `queries`, `checks_before`, `checks_after`) are split, each token resolved, rejoined.
- **Hook 2 (post-call):** `get_aliases` populates `_alias_cache` from bare
  `name=value` lines. The `get_scene_tree` alias-block parser/stripper is a
  compatibility safety net; current Unity hierarchy responses do not emit that
  block.
- Cache format: `{name: "path|comp|field"}` — keys WITHOUT `$` prefix.
- Cache cleared on `reset_session()`.
- `$alias` in batch lines is expanded in C#, not here (see [`batch.md`](batch.md)).

**Middleware pipeline order** (`wrap_send`):

1. Alias resolution in arguments.
2. PrefetchCache hit (served even when the circuit is half-open), then the circuit breaker.
3. Advisory warnings are computed: taint, dead write, blast radius, verification,
   batch conflicts. Read-only batches (`_is_batch_readonly()`) skip blast-radius
   and verification.
4. Blocking checks on the **original** command: read-only, retry dedup, Play Mode
   required.
5. Play Mode reroute (`set_component_property` → `set_runtime_property`), then
   speculation and inference.
6. Path resolution, schema guard and component check; each can block the call.
7. Send to Unity (with a ping first if the last success is older than 30 s), then
   post-processing.

Keep the guards ahead of the reroute, so a reroute cannot bypass them.

**Read/write classification:** `middleware_types.py` owns command-level
classification, including dual-use `editor` actions. The exact sets are tested
against `ToolSpec`; do not duplicate their roster in documentation.

### Additional Env-Gated Features

Other switches: `UNITY_MCP_READ_ONLY=1` rejects mutating commands,
`UNITY_MCP_NO_GATING` shows every tool, `UNITY_MCP_GD_TOOLS=0` drops the
scene, component, asset, media and UI categories, `UNITY_MCP_VALIDATE=0` disables the schema guard,
`UNITY_MCP_PREFETCH_CACHE=0` disables the prefetch cache and
`UNITY_MCP_REFLECT=0` disables response reflection. A response can start with a
one-time `[...]` notice when Unity moved to another port.

| Env Var | Default | Feature |
|---------|---------|---------|
| `UNITY_MCP_HINTS` | `1` (on) | ToolHinter — suggests underused tools. Set `=0` to disable |
| `UNITY_MCP_BUDGET` | `1` (on) | CostTracker/BudgetRouter — configured sampling spend tracking. Set `=0` to disable |
| `UNITY_MCP_SCENE_BRIEF` | off | SceneBrief — injects scene context on first call |
| `UNITY_MCP_SPECULATION` | off | SpeculativeLayer — speculative prefetch |
| `UNITY_MCP_LESSONS` | off | LessonStore/LessonRecorder — learns from usage patterns |
| `UNITY_MCP_WATCHDOG` | off | ProactiveWatchdog — background validate_references + console scan |
| `UNITY_MCP_INFERENCE` | off | SessionContext/Inferrer — argument inference from session |
| `UNITY_MCP_DISTILL` | `1` (on) | ResponseDistiller — heuristic response compression (set in server.py via setdefault); strip_defaults now always applies to {get_component, inspect, describe_node} regardless of this flag (use `_no_strip=1` arg to opt-out) |
| `UNITY_MCP_FULL_SCHEMAS` | off | Deferred Schema Loading — set `=1` to disable schema stripping (return full inputSchema for all tools instead of stubs) |

## Implementation Notes (for Developer)

### Tool Pattern

```python
@mcp.tool()
async def tool_name(arg1: str, arg2: int = 10) -> str:
    """Short description. Declare the tool in dsl/tools.biome."""
    return await _send("cmd_name", {"arg1": arg1, "arg2": arg2})
```

`_send()` raises `ToolError` on `!ok`, returns `data` or a file path, and routes
through the middleware pipeline. Timeout ownership
is split between typed wrappers, the 120s Python retry session, and Unity's
per-command request deadlines; use the canonical table in
[`AI/tcp-bridge.md`](tcp-bridge.md).

### Consolidated Tool Pattern (action-based)

```python
@mcp.tool()
async def animation(action: str, path: str, clip: str | None = None) -> str:
    """Animation clips. Actions include get, create, edit/key operations, preview, events, wrap/framerate, and get_clip_path."""
    return await _send("animation", {"action": action, "path": path, "clip": clip})
```

### Plugin Registration

```python
# plugins/my_plugin.py
def register(mcp, send_fn, args_fn):
    @mcp.tool()
    async def my_tool(arg: str) -> str:
        return await send_fn("my_cmd", {"arg": arg})
```

## Code Locations

- Server: `server/src/unity_mcp/server.py`
- Bridge: `server/src/unity_mcp/bridge/__init__.py`
- ConnectionSlot: `server/src/unity_mcp/bridge/connection_slot.py`
- Lockfile: `server/src/unity_mcp/bridge/lockfile.py`
- Compile probe: `server/src/unity_mcp/reload/compile_state.py`
- Middleware: `server/src/unity_mcp/middleware.py`
- Schema Registry (deferred): `server/src/unity_mcp/tools/schema_registry.py`
- Tools: `server/src/unity_mcp/tools/`
- Plugins: `server/src/unity_mcp/plugins/`
- Plugin API: `server/src/unity_mcp/plugin_api.py`
- Resources: `server/src/unity_mcp/resources.py`
- Tests: `server/tests/`

## TDD Scenarios (for Developer)

Tests organized by module in `server/tests/`:
- `core/test_server.py` — tool registration, _send helper, ToolError handling
- `server/tests/bridge/` — TCP connection, circuit breaker, heartbeat, keepalive, DomainReloadError
- `bridge/test_connection_slot.py` — single connection slot management
- `config/test_lockfile.py` — per-PID presence lock, stale cleanup, PID liveness
- `bridge/test_compile_state.py` — probe signals, estimated remaining
- `middleware/test_middleware.py` — each middleware layer independently
- `middleware/test_middleware_play_guard.py` — play mode fail-fast guard: state-unknown passthrough, edit-mode block, watch_remove exclusion
- `middleware/test_middleware_read_cmds.py` — `READ_CMDS`/`WRITE_CMDS` classification,
  `_is_batch_readonly()` edge cases (empty, comments, editor dual-use, mixed
  read/write), and read-only batch guard bypasses. Keep changing set membership
  and test counts in source and run evidence, not this guide.
- `boundary/test_tool_descriptions.py` — description rules, and `[Play Mode]` survives the short description
- `boundary/test_docstring_crossrefs.py` — all `use \`tool\`` cross-references in docstrings name real tools in _SPECS
- `config/test_gating.py` — tier filtering, category enable/disable
- `core/test_server_filtering.py` — list filtering and the client label
- `boundary/test_tool_schema_coverage.py` — validates actual JSON Schema generated by FastMCP for TIER1 tools (required params, type annotations, optional with defaults); catches schema drift between Python signatures and what MCP clients see
- `core/test_plugins.py` — plugin loader, skip env, error handling
- `tools/` — per-tool argument validation and response parsing

## Review Checklist (for Reviewer)

- [ ] Tool descriptions satisfy the executable length and content rules in
  `server/tests/boundary/test_tool_descriptions.py`
- [ ] All tools async
- [ ] ToolError for user-facing errors
- [ ] Logging to stderr, not stdout
- [ ] Type hints everywhere
- [ ] New tools declared in `dsl/tools.biome` (category, tier, effect) and regenerated with `scripts/dsl.sh generate`
- [ ] Plugin tools use `register(mcp, send_fn, args_fn)` pattern
- [ ] Middleware layers idempotent and env-gated

## Deployment Notes

Python changes take effect after the MCP server restarts. C# changes take effect
after Unity recompiles.

## Related

- API rules: `AI/api-design-standards.md`
- Bridge: `AI/tcp-bridge.md`
- Architecture: `AI/architecture.md`
- Batch: `AI/batch.md`
