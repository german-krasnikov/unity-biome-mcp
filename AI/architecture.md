# Architecture Overview

Unity Biome MCP connects MCP-compatible clients to a Python server, which
orchestrates typed tools and communicates with a Unity Editor plugin over a
loopback TCP transport. This document owns stable system boundaries and
cross-language invariants. Domain details belong in the linked `AI/` references;
public workflows and exhaustive parameters belong in `docs/`.

## Process Boundaries

```text
MCP client
    │ MCP transport
    ▼
Python server (`server/src/unity_mcp/`)
    │ length-prefixed JSON over loopback TCP
    ▼
Unity Editor package (`unity-plugin/Editor/`)
    │ main-thread Unity API calls
    ▼
Scenes, assets, Editor state, runtime state, and test runners
```

The optional reload package (`unity-plugin-reload/`) provides an independent
recovery listener when the main Editor assembly is unavailable during a compile
or domain reload. The chat relay is a separate Python entrypoint that normalizes
backend events before the Unity chat UI consumes them.

## Distribution and Ownership

- `server/` is the installable Python MCP server. `server.py` is its composition
  root; typed wrappers live under `tools/`.
- `unity-plugin/` is the main Unity Package Manager package. Its Editor assembly
  owns the listener, command dispatch, Unity integrations, and Editor UI.
- `unity-plugin-reload/` is deliberately independent of the main plugin assembly
  so it can assist recovery when that assembly does not load.
- `unity-plugin/ClientSkills/` is the canonical bundled source for consumer-agent
  skills and agents. It is not part of the internal `AI/` documentation tree.
- `docs/` owns user-facing guidance and the generated public schema reference.
  `AI/` owns implementation contracts only.

See [`structure.md`](structure.md) for subsystem entrypoints. Use `rg --files`
for the exact current inventory.

## Request Lifecycle

### Python side

1. `server.py` registers the built-in tool modules, loads external Python plugins,
   then registers resources.
2. A typed wrapper validates and normalizes its public arguments. A wrapper may
   orchestrate Python-local work, make one Unity request, or coordinate multiple
   Unity requests.
3. `ToolSpec` metadata supplies the default category, timeout, mutability,
   runtime-only, direct-only, and transport behavior.
4. `middleware_pipeline.py` applies pre-call guards and normalization, dispatches
   through the bridge, and applies post-call evidence, cache, and response
   transforms. It is on by default: the ToolHinter creates the middleware unless
   `UNITY_MCP_HINTS=0`.
5. `bridge/` frames the command and correlates the response. Connection and
   reload state survive transient disconnects according to the bridge contract.

**In-process core adapters.** `register_all()` calls
`adapters/core_adapters.register(send)`. It builds adapters for the
`biome-editor-core` interfaces. They use the same `send` as the tools, so the
middleware pipeline applies. They are not MCP tools and add no tool names or
actions. Some methods raise `NotImplementedError` by design, for example
`stop_timeline`.

**Public and wire names.** Unity receives wire names, which differ from the public
tool name for some tools (`execute_batch` → `batch`, `set_component_property` →
`set_property`, `get_scene_tree` → `get_hierarchy`, `create_node` →
`create_object`). `tool_names.editor_payload` translates them, including every
line of a batch. The full map is the generated
`server/src/unity_mcp/generated/public_wire_names.py`. Unity errors show wire names.

### Unity side

1. `MCPServer.cs` owns loopback listeners and connection lifecycle.
2. Network work stays off the Unity API thread. `MainThreadDispatcher` queues
   Unity work for `EditorApplication.update`.
3. `CommandRouter` expands cached aliases, applies guards, opens an Undo group
   for a mutating command when applicable, and invokes `CommandRegistry`.
4. Synchronous, asynchronous, and file-response handlers return the common
   protocol envelope. The Python bridge converts a failed envelope to a tool
   error.

Python-only orchestration names are rejected on direct TCP. Conversely,
`direct_only=True` means the public tool must use its typed wrapper rather than
the batch text DSL; it does not necessarily mean that the wrapper makes no Unity
request.

## Tool Contract Sources

No single handwritten roster is authoritative. Keep these sources aligned:

| Contract | Source |
|---|---|
| Public Python signature and docstring | Owning module under `server/src/unity_mcp/tools/` |
| Category, visibility tier, timeout, mutability, runtime and direct-only metadata | `dsl/tools.biome`, generated into `server/src/unity_mcp/tools/generated/` and merged by `tools/tool_specs.py` |
| Session category visibility | `server/src/unity_mcp/tools/gating.py` |
| Deferred schema behavior | `server/src/unity_mcp/tools/schema_registry.py` and `server_filtering.py` |
| Unity handler and validation metadata | `unity-plugin/Editor/CommandRegistry.cs` registration sites |
| C# argument reads of a catalog tool | `dsl/tools.biome` `ARG` lines, printed to `unity-plugin/Editor/Generated/ToolArgs.g.cs` (`{Tool}Args.{Key}(args)`; `LOCAL` args have none, `WIRE` names the accessor by its key, `DEFAULT` is not applied; a required `str`/`ostr`/`Any` ARG throws through `JsonHelper.RequireString` on an empty value). Migrated handlers read through it; see `dsl/README.md` |
| Declared actions of an `action`-dispatched tool, and the unknown-action error | `dsl/tools.biome` `ACTION` lines, printed to `server/src/unity_mcp/tools/generated/catalog_actions.py` (`TOOL_ACTIONS`) and `unity-plugin/Editor/Primitives/ToolActions.g.cs` (`ToolActions.Names`, `IsKnown`); the handler reports an unknown action through `ErrorHelper.InvalidAction` with that list. See `dsl/README.md` (Actions) |
| Argument-dependent read/write behavior | The decision `isMutating` (`dsl/decisions/mutability.logic`), read by `middleware_types.is_write` and `CommandRegistry.IsMutating(cmd, argsJson)`; the read actions of a tool are the `READ` lines of `dsl/tools.biome`. Python is the authority |
| Which guard stops a call, and in which order | The decision `guardVerdict` (`dsl/decisions/guards.logic`), read by `CommandRouter.CheckGuards`, the per-line guards of `BatchHelper` and the Python read-only, Play Mode and direct-only gates |
| Play Mode allowance of a command | `GUARD play_ok` in `dsl/tools.biome`, read by `CommandRegistry.IsPlayOk` (`CommandRouter.IsAllowedMutationInPlayMode` delegates to it) |
| Command registration of a catalog tool | `HANDLER` lines in `dsl/tools.biome`, printed to `unity-plugin/Editor/Generated/ToolBindings.g.cs`; a command without a `HANDLER` is registered by hand in `CommandRouter.Registration.cs` |
| Shared rules and typed rows (decisions, data contracts) | `dsl/decisions/` and `dsl/data/`; the decisions and their wiring are listed in `dsl/README.md` (Decisions) |
| Exhaustive generated public parameters | `docs/tools-schema/` |

Tool visibility is a discoverability control, not an authorization boundary.
Read-only enforcement, Play Mode restrictions, compile guards, session mode, and
Unity tool settings are separate checks. `UNITY_MCP_GD_TOOLS=0` also removes the
scene, component, asset, media and both UI categories from registration.

## C# Command Registration API

`CommandRegistry` is a public extension surface. Core code also uses internal
`CommandOptions` overloads, but external callers use the public bool-parameter
overloads:

```csharp
public static void Register(string cmd, Func<string, string> handler,
    bool mutating = false, bool runtime = false, string required = null, string optional = null,
    bool specialDispatch = false, bool alwaysAllowed = false, bool allowedDuringCompile = false,
    Func<string, string, string> fileHandler = null, string description = null, int maxResponseChars = 0,
    Func<string, bool> mutatingArgsPolicy = null, bool notBatchable = false,
    bool playOk = false, bool noUndo = false);

public static void RegisterAction(string cmd, Func<string, string, string> handler,
    bool mutating = false, bool runtime = false, string required = null, string optional = null,
    bool alwaysAllowed = false, bool allowedDuringCompile = false,
    string description = null, int maxResponseChars = 0, bool playOk = false, bool noUndo = false);

public static void RegisterAsync(string cmd, Action<string, string, TaskCompletionSource<string>> handler,
    bool mutating = false, bool runtime = false, string required = null, string optional = null,
    bool alwaysAllowed = false, bool allowedDuringCompile = false,
    string description = null, int maxResponseChars = 0, bool playOk = false, bool noUndo = false);
```

Registration rules:

- Command names are unique; a duplicate is logged and skipped.
- `required` and `optional` are comma-separated parameter names. `null` for both
  marks a free-form contract; an empty string represents no parameters.
- `RegisterAction` adds `action` to the required contract automatically.
- `mutating` is the registered base of the write classification and `runtime`
  feeds the Play Mode guard. Whether a given call is a write is the decision
  `isMutating`, which starts from `mutating` and then reads the `action` and the
  switch arguments of the call, as Python's `is_write` does: a command whose
  actions differ needs its read actions in the catalog (`READ` lines), not a
  second table in C#.
- `playOk` lets a mutating command run in Play Mode (it stays a write for
  read-only workers); `noUndo` opens no Undo group for a mutating command whose
  effect is no Undo-recorded scene change. Neither is a trust flag: they are
  kept when a third-party plugin registers a command.
- `specialDispatch`, asynchronous handlers, file handlers, and externally owned
  file effects are not ordinary batch operations.
- `alwaysAllowed` and `allowedDuringCompile` are core trust flags. They are
  stripped when a third-party plugin registers a command.
- `description` and `maxResponseChars` travel with the registry entry.

The registry is initialized explicitly before the listener is treated as ready.
Do not restore eager static registration or a second handwritten metadata table.

## Guard and Trust Boundaries

The layers are complementary:

- The Python endpoint checks `UNITY_MCP_READ_ONLY` before dispatch and uses
  source-derived mutability in middleware when enabled.
- The Unity listener separately reads `readOnly` from
  `ProjectSettings/MCPSettings.json` and blocks mutating commands. Configure both boundaries when both must be read-only.
- Unity checks registry readiness, Python-only misuse, chat session mode,
  compilation state, Play Mode rules, runtime requirements, read-only state, and
  per-tool settings before execution. Which of them stops a call, and the order
  (the top-level guards and the per-line guards of `batch` differ), is the
  decision `guardVerdict`; the code states the facts and says what each verdict
  tells the caller.
- Conditional commands fail closed when an action or flag is absent, malformed,
  or not in a known read subset, except where the command contract explicitly
  defines a read default.
- Tool/category visibility does not prevent a caller that already knows a tool
  name from invoking it; it is not authentication.
- The listeners bind to loopback. The transport does not provide an independent
  authentication boundary. See [`../SECURITY.md`](../SECURITY.md) for the user
  threat model and supported controls.

`execute_code` is mutating and can change Editor, runtime, scene, asset, file, or
process state. The configurable pattern scan is not a sandbox, and the default
Allow All level skips it. Unity Undo can cover only operations that actually
record Undo state; it cannot reverse arbitrary external effects.

## Mutation, Undo, and Batch

For normal mutating C# commands, `CommandRouter` opens and closes a named Unity
Undo group and records mutation evidence, unless the registration says `noUndo`.
This is a best-effort Unity-state boundary, not a general transaction manager.
Reverting an Undo group never undoes file, asset-import, package, process, or
other external effects.

`execute_batch` runs compatible command lines in order. Its line format, error
modes and atomic mode are in [`batch.md`](batch.md).

Higher-level scene transactions must use their explicit allowlist and
verification contract; they do not make arbitrary commands transactional.

## Failure Handling

**FailureCategory (MCP-DIAG-009):** Typed protocol-level cause classification
for command failures. Categories:

- `TRANSPORT_CLOSED` — Connection lost before response
- `CAPACITY_BUSY` — Unity TCP server at MaxClients capacity (retryable)
- `SESSION_MISMATCH` — Reconnect landed on different project
- `TIMEOUT` — Operation exceeded deadline
- `COMPILE_PENDING` — Compile or domain reload blocked the operation
- `PLAY_NOT_READY` — Play Mode readiness check failed
- `PROTOCOL_ERROR` — JSON/frame malformation
- `COMMAND_NOT_FOUND` — Tool name not recognized
- `UNKNOWN` — Unmapped exception

`categorize_failure(exc)` converts an exception to a `(category, detail)` tuple.
It currently returns only `CAPACITY_BUSY`, `SESSION_MISMATCH`, `TIMEOUT`,
`TRANSPORT_CLOSED` or `UNKNOWN`, and no production code calls it yet.
`classify_failure()` builds the messages that `_send_raw` reports.

**Uncertain delivery.** A command that was already written to the socket and is
not retry-safe is never sent again. The call raises `UncertainDeliveryError`.
Read the state before repeating the change. Retry rules are in
[`tcp-bridge.md`](tcp-bridge.md).

## Compile and Reload

Agents call the public `sync_compilation` wrapper after external code or package
changes. `reload/sync.py` (imported through the `tools/sync.py` shim) triggers the C# `sync` command, tracks its epoch, waits
for `SyncHelper` to report the matching ready or failed state, tolerates the
expected domain-reload disconnect, corroborates errors, and invokes bounded
internal recovery only when needed.

`force_refresh`, `recompile`, and `force_play_stop` are recovery implementation
details, not the public agent workflow. `sync_compilation` is mutating because import,
compile, optional package resolution, and optional version bump can change
project or Editor state. See [`reload-reference.md`](reload-reference.md).

## Lifecycle Support

**Version tracking:** `BiomeVersion.cs` is the single source of truth for version
constants — Plugin (semantic version matching `package.json`) and Protocol (numeric
version matching `PROTOCOL_VERSION` in `server/src/unity_mcp/bridge/protocol.py`). `mcp_status`
exposes both plus `python_version` for cross-language version diagnostics and
pre-release compatibility checks.

**Play Mode readiness:** `PlayModeEpochTracker` ([InitializeOnLoad]) tracks a
monotonic `play_epoch` (incremented on each `EnteredPlayMode` callback) and a
`world_ready` flag that becomes true after the first `EditorApplication.update`
fires in Play Mode (post-Awake/Start completion). This is the robust gate for
playtest setup phases; it replaces heuristic frame waits. `PlayReadinessTracker`
on the Python side queries both to implement the `wait_for_ready` fence in
`_enter_fresh_play`.

## Playtest Execution

`PlaytestParser` converts the DSL to a `ParseResult`; `PlaytestRunner` executes
setup, main, and teardown phases on Editor updates.

- Global `ABORT_ON_FAIL` or `run_playtest(abort_on_fail=True)` stops Play Mode
  after any failed step or automatic console failure and finishes immediately.
  All remaining setup, main, and teardown steps are skipped.
- Without global abort, a failed setup step skips the remaining setup and all
  main steps, then runs teardown.
- Without global abort, an ordinary main-step failure does not suppress later
  main steps or teardown.
- A per-step `WAIT_UNTIL ... ABORT` modifier applies only when that wait times
  out; it stops Play Mode independently of the global policy.

See [`runtime-playtest.md`](runtime-playtest.md) for tool orchestration and
[`playtest-dsl.md`](playtest-dsl.md) for grammar.

## Main-Thread Dispatch & Configuration Persistence

**Main-thread dispatcher:** `MainThreadDispatcher` is the single queueing point for
all non-network Editor API calls. It uses `[InitializeOnLoad]` to subscribe directly
to `EditorApplication.update`, independent of `MCPServer` lifecycle (so it remains
active in batchmode and survives domain reloads). `Enqueue(action)` queues work;
`Drain(shuttingDown)` executes a snapshot-bounded batch per tick, with per-action
exception handling and reentrancy guards. This design prevents hangups when the
Editor loses focus (e.g., Task Manager interaction) or during domain reload cycles.
`delayCall` is restricted by an allowlist test to GUI contexts, plus the
`MCPServer` static constructor that defers `StartAsync`.

**Atomic file writes:** `MCP_Port.json`, editor state files, wizard config and the
test-run store are written to a temporary sibling and moved into place with
`AtomicFile.Swap(tmp, path)`. Discovery files such as `{port}.port` are written
directly.

**Durable test-run protocol:** Test run state is persisted in the project under
`Library/UnityMCP/TestRuns/` and survives transport disconnect and caller timeout.
Results include:
  - `health` (enum: `healthy`, `reloading`, `no_test_progress`,
    `editor_unresponsive`, `suspected_stall`): gate for stalled dispatch detection
    and disk-fallback recovery
  - `expected_count` (nullable int): expected test count for zero-match validation
  - `issues` (list of dicts): includes a `ZERO_TEST_MATCH` warning when a filter
    produces no tests
  - Terminal states reconcile with the durable store on every query. If dispatch
    is stuck, a disk-fallback read returns the last stable snapshot.

Lifecycle-gate self-heal: a run that stays in `Finalizing` for more than 180
seconds after a recorded execution boundary is forced through the activity gate
and finalized, so later runs can start.

How to run and read tests: [`testing.md`](testing.md).

**Error classification (UNITY-UNREACHABLE):** `await_compile` and
`sync_compilation` report `UNITY-UNREACHABLE` when the Editor cannot be reached to
verify compile status; `get_compile_errors` fails with `[UNITY_UNAVAILABLE]`.
`mcp_status` shows the connection diagnostics, see
[`connection-tools.md`](connection-tools.md). Connected bridges ping every 15
seconds.

## Extension Boundaries

Python plugins implement `register(mcp, send_fn, args_fn)` and use the supported
facade in `plugin_api.py`. Explicit custom categories should be registered via
the gating API. An uncategorized plugin tool is auto-enrolled through the legacy
`plugins` compatibility category, which shares SYSTEM visibility; visibility
still is not authorization.

**Plugin registration is all or nothing.** A plugin whose `register()` throws
leaves no callable commands, gating entries or budget features: `_atomic.py`
snapshots and restores the registries (tools, `READ_CMDS`/`WRITE_CMDS`, DSL tools,
gating, budget). A plugin that declares a reserved built-in name, collides with a
host tool, or declares a name it never registers as a tool is rejected at commit
time: `_owner.py` journals the names declared through API-v1 calls and
`_atomic.py` validates them. `plugin_api` rejects core-name hijacking. On the C#
side, `CommandRegistry.Register` throws on a duplicate when the caller is a
plugin, and `PluginRegistry.RegisterAllPlugins` rolls that plugin back. Commands
are attributed to the registering plugin, not by name prefix. Failures are listed
by `get_failed_plugins()` (Python) and `GetFailedPlugins()` (C#).

C# plugins implement `IMCPPlugin`, register with `PluginRegistry`, and add
commands through the public `CommandRegistry` overloads. A plugin assembly
depends on the main Editor assembly, never the reverse.

## Modular Command Registration (PR-04 & N1a–N1b)

Two pilot modules own their Python wrappers and keep instance-scoped send and argument state:

1. **watch.py** (WatchModule): owns the `watch` and `get_watches` wrappers.
2. **reload/sync_module.py** (SyncModule): owns the `sync_compilation` wrapper and its
   `reload/sync_spec.py` wire mapping, delegating the poll/recovery algorithm to `reload/sync.py`. Instance-scoped `_send` state prevents
   cross-contamination when two independently-configured SDK hosts or interleaved async
   calls share one event loop.

Their ToolSpec metadata is declared in the tool catalog (`dsl/tools.biome`). Every ToolSpec
is generated from that catalog and merged by `tool_specs.py`; the `_SPECS` literal there is empty.

Instance-scoped `_send` and `_args` injection prove modules don't cross-contaminate.
C# `CommandRegistry.Entry` gains `MutatingArgsPolicy` delegate (for argument-aware
read/write classification) and `NotBatchable` bool; hardcoded name-switches migrate
to registration sites. Target invariant (not yet enforced): adding a command should
require only the module's registration. Currently, new commands also need a
block in `dsl/tools.biome` and may need gating entries.
Policy-vector tests (`server/tests/boundary/test_pr04_policy_vectors.py` and the `Pr04_*` tests in
`unity-plugin/Editor/Tests/CommandRouterTests.cs`) validate parity for five representative commands.

## Reload Module Isolation (PR-04R & N2)

The Reload module's algorithm is swappable via composition seams and a narrow facade:

- `IReloadAlgorithm` interface (N2) provides the narrow facade with structured outcomes.
  `Bind` injects the algorithm via composition instead of direct calls.
- Reload-port outcome (N2): C# `SourcePatchReloadPort.ReloadPortOutcome` enum (`Accepted`,
  `AcceptedNoOp`, `Rejected`) distinguishes when a compile/reload is needed vs. when the
  port acknowledges no-op (nothing to compile); Python returns literal string `"noop_recovery"`
  (constant `NOOP_RECOVERY_RESULT`) when `editor(action="mutation_mode", enable=false)`
  receives `AcceptedNoOp` — the mutation mode policy moves to Recovery state rather than Off.
- `SyncHelper.IsMainAssemblyCompiling` is an injectable predicate (the identified
  architectural seam) instead of a direct MCPServer check
- `ISourcePatchReloadPort` interface lets `SourcePatchModePolicy.RequestDisable()`
  delegate instead of calling `SyncHelper.TriggerSync` directly
- `SyncModule` (N1b) instance-owns `sync_compilation` MCP tool and delegates the poll/recovery
  algorithm to `sync.py`, which consumes the facade via an explicit `SyncContext` built
  from the module instance's own send state. Python-only module globals (`_send`, `_bump_used`)
  stay reserved for sync.py's legacy module-level adapter.
- Import-linter forbids diagnose/reload_ladder from importing sync.py
- The algorithm modules live in the `unity_mcp.reload` package; the `tools/` sync modules are
  shims that resolve to them (see [`structure.md`](structure.md))
- Source-scan confirms Reload-owner files have no Chat/SourcePatch/Scenario refs

Invariant: Reload algorithm can be swapped (e.g., for a custom reconciler) via composition
seams without edits to core, transport, Chat, or SourcePatch code.

## Chat Module Off State (PR-05)

When Chat.CLI/Chat.View is absent or disabled:

- `ChatBackendProbe` and `ChatSettingsHook` use owned delegate providers wired
  via `[InitializeOnLoad]` instead of stale reflection probes
- `ask_user` returns immediately with no 300-second hang
- `search_context` throws `ProviderUnavailableException` (classified UNAVAILABLE,
  logged as warning not error)
- Chat-dependent test files live in the `UnityMCP.Editor.Chat.Tests.CLI` and
  `UnityMCP.Editor.Chat.Tests.View` assemblies; the base asmdef no longer references Chat

Invariant: Chat Off/absent leaves MCP tools fully operational. No stale process,
no pending-ask leak, no false-positive error log.

## SourcePatch Module Off State (PR-06)

When SourcePatch package is absent or disabled:

- `SourcePatchHost.ForceUnreconciledForTests()` seam enables contract testing
- Real lazy-reconciliation to Off confirmed by C# tests
- Concurrent-sync epoch drift resolves to Recovery (not false-Off)
- Python boundary scan locks `SyncHelper.TriggerSync` out of SourcePatch control
  files except the sanctioned FSR adapter

Invariant: SourcePatch Off leaves normal writes and domain reload unintercepted.
Provider and algorithm swaps happen via composition without core changes.

## Architectural Isolation (PR-02)

Dependency boundaries are enforced by Import Linter contracts:

- **Python (import-linter, `server/pyproject.toml`):** eight forbidden-import contracts. Tools
  do not import the composition root or the middleware policy layer. The transport/session layer
  stays independent of `server` and `tools`. The public plugin API stays independent of the
  composition root, and built-in plugins use only that facade. `diagnose` and `reload_ladder` do
  not import the sync facade. The `reload` package does not import the server or tools, except the
  reviewed exceptions. The `decisions` package imports nothing else from `unity_mcp`.
- **Unity (assembly references):** `Primitives` references nothing. `Transport`, `Core.Scene`,
  `Playtest`, `Roslyn`, `SourcePatch` and `TestRuns` sit below the main `UnityMCP.Editor` assembly,
  which references them. The main assembly does not reference Chat or Wizard; those and the test
  assemblies sit above it. `ClientConnectionHandler` and `PlaytestRunner` reach the router through
  `ICommandDispatcher` (Primitives), which `CommandRouterDispatcher` implements.
- **Static checks:** Playtest.Core (`noEngineReferences`), SourcePatch (no provider refs)
- **CI gate:** CI validates architectural integrity on every build; violations
  are caught mechanically, not by review

Invariant: core architectural boundaries cannot be violated without CI failure.

## Maintenance Rules

- Update the smallest domain document that owns a changed invariant; link to it
  from secondary documents rather than copying parameter tables or rosters.
- Derive current inventories from source and tests. Release history belongs in
  [`CHANGELOG.md`](../CHANGELOG.md), and test policy/evidence belongs in
  [`testing.md`](testing.md).
- Follow [`testing.md`](testing.md) for the skills-freshness heuristic: strict
  failures, warning triage, and semantic review are distinct evidence levels.
- Validate cross-language mutability, runtime, registration, and schema parity
  whenever a public tool contract changes.

## Source Patch (Optional Mutation Mode)

**Scope:** Optional FSR-based body-only source patching. Enabled via `editor(action="mutation_mode")` intent and optional `com.unity-biome-mcp.source-patch.fsr` adapter package.

**Architecture boundary:**

```
Public MCP tools (editor / asset / mcp_status)
       ↓
Python internal router (_source_patch_mutation_is_on)
       ↓
C# SourcePatchHost (seam in asset.write_text path)
       ↓
Neutral SourcePatch asmdef (state machine, coordinator, no provider dependency)
       ↓
Optional FSR adapter (Roslyn body classifier, Harmony detour, exact-target loader)
```

**State machine:** `Unavailable` (package absent) → `Off` (default) → `OnReady/Busy` (intent ON, provider ready) ↔ `Recovery` (failed write). One causal domain reload on `Disabling → Off`. Lazy-reconciliation and epoch-drift behavior are contract-tested (PR-06) to prevent false-Off transitions and ensure boundary isolation from Reload control.

**Limitations (release-tier):**
- Body-only mutations only (existing sync non-generic methods in `Assets/`)
- MonoBehaviour-derived mutable types unsupported (fail-closed Recovery)
- Async/iterator/lambda/local-fn/generic/overloaded methods rejected in preflight
- Single file at a time; no multi-file transactions
- No Play Mode mutations; auto-OFF on domain reload
- Mono backend only; deterministic one-at-a-time operations
- The historical qualification used Unity `6000.0.65f1` (Mono). It does not qualify the current baseline, see [`source-patch-release-evidence.md`](source-patch-release-evidence.md).

**CI:** `.github/workflows/mutation-regression.yml` runs the regression lane on macOS ARM64 and Linux x64, weekly and on manual dispatch. It resolves the provider branch named in `scripts/source_patch_provider_pin.json` to one SHA per run. There is no Windows cell. `fsr-qualification.yml` is superseded and kept only as a record.

See `docs/features/mutation-mode.md` for the user workflow.

## Related

- [`mcp-server.md`](mcp-server.md) — Python server implementation details
- [`tcp-bridge.md`](tcp-bridge.md) — connection and framing lifecycle
- [`tools-reference.md`](tools-reference.md) — registration and discovery rules
- [`api-design-standards.md`](api-design-standards.md) — API conventions
- [`testing.md`](testing.md) — canonical verification policy
- [`agent-chat.md`](agent-chat.md) — chat relay and provider architecture
