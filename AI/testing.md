# Repository Test Policy

This document is the canonical test-authoring policy for Unity Biome MCP.
It applies to this repository and its disposable workers. It is not installed
into consumer projects with `ClientSkills`.

The canonical Unity test project uses Unity `6000.0.83f1` and the Editor's
built-in Unity Test Framework `1.6.0`. Product code, fixtures, and runners are
written against Unity `6000.0`. `.github/workflows/unity-compat.yml` also compiles
newer editors, so production code has a few version branches.

## Three Test Carriers (CI & local)

Tests live in **three** locations; different CI lanes exercise each:

| Location | What | CI Lane | Mode | When to update |
|----------|------|---------|------|----------------|
| `unity-plugin/Editor/Tests/` | Plugin unit tests (shipped in UPM) | pr-unity-core | EditMode | Always — primary location |
| `unity-test-project/Assets/Tests/Editor/` | EditMode corpus and integration | pr-unity-core | EditMode | When plugin API or contract changes |
| `unity-test-project/Assets/Tests/PlayMode/` | PlayMode corpus (E06a, E06b) | unity-tests.yml PlayMode job | PlayMode | When runtime DSL/MCP protocol changes |

**Corpus coverage:**
- **EditMode:** 8 fixture files (F, I1, I2, A→B chain, INVOKE args, L long, MOVEMENT profiles) plus `ci_smoke` and `biome_smoke`, via `PlaytestCorpusEditModeTests`
- **PlayMode:** 3 Play-bound files (C_shared_finish coroutines, DSL_types, I3_independent_pass) plus the A→B→C chain in one session, via `PlaytestCorpusPlayModeTests` (`-testPlatform PlayMode -testFilter PlaytestCorpusPlayModeTests`)
- **Player:** `scripts/run_player_playtests.py` fans out the 3 files tagged `# @needs player` in `StreamingAssets/Playtests/`. Smoke, expected-failure, preflight-reject and optional graphics smoke have their own steps in `unity-player-playtest.yml` (Linux and Windows, macOS best-effort; pull requests run Linux only)
- **Python `.suite` lane (local, live):** `server/tests/live/test_playtest_suite_corpus.py` runs `ABC_shared.suite` in one Play session and `I123_isolated.suite` with restarts, via `run_playtest_suite(suite_path=…)`

When changing RefManager, ComponentSerializer, ValueParser, or any public API:
grep for stale references in BOTH C# test projects before committing. Player
tests verify parity via the `Compare()` core contract.

## Version-Agnostic Tests (no `#if` in test code)

Tests must never use `#if UNITY_*` preprocessor guards. A guarded test means
zero coverage on the excluded version — the opposite of what CI compat matrices
exist for.

When production code branches on Unity version (`#if UNITY_6000_4_OR_NEWER`),
test the **behavioral contract** that holds on ALL versions, not
implementation details that differ.

```csharp
// WRONG — tests a numeric range that is version-specific
[Test]
public void RawId_FitsIn32Bits()
{
    Assert.LessOrEqual(ObjectIdCompat.GetRawId(go), uint.MaxValue); // fails on 6.4+
}

// WRONG — #if guard hides the test on 6.4+, zero coverage there
#if !UNITY_6000_4_OR_NEWER
[Test]
public void RawId_FitsIn32Bits() { ... }
#endif

// RIGHT — behavioral invariant that holds on every Unity version
[Test]
public void ObjectId_RoundTrip_ResolvesToSameObject()
{
    var go = TrackOwnedObject(new GameObject("RoundTrip"));
    var rawId = ObjectIdCompat.GetRawId(go);
    Assert.That(ObjectIdCompat.ResolveObject(rawId), Is.SameAs(go));
}
```

Rule: test the contract (round-trip, uniqueness, null safety), not the
encoding (bit width, hex length, numeric range). If a test assertion would
fail on a different Unity version, it is testing an implementation detail.

## C# Fixtures

Every Unity fixture inherits the narrowest supported base:

| Base | Use |
|---|---|
| `UnityMcpTestBase` | Logic or explicitly owned non-scene Unity state |
| `SceneTestBase` | Tests that open, create, or mutate a scene |
| `SceneCleanTestBase` | Scene tests that also detect leaked root objects |
| `MultiSceneTestBase` | Additive and multi-scene behavior |

**MCPFeedbackFixture** (`unity-test-project/Assets/MCPFeedbackFixture/`): conformance test
fixture with C# components (FixtureState, FixtureMover, FixtureReceiver, FixtureId, FixtureAsyncState),
11 DSL playtest files (8 EditMode-capable, 3 Play-bound) and 4 `.suite` files. The fixture scene
(`McpFeedbackFixture.unity`) loads into both EditMode and PlayMode carriers listed above to verify protocol contracts end-to-end.

Use this fixture as the MCP + DSL protocol compliance baseline.

Use native NUnit/UTF attributes such as `[TestFixture]`, `[Test]`, `[SetUp]`,
and `[TearDown]`. Do not introduce aliases for discovery or lifecycle.

Register ownership immediately after acquiring a resource:

- `RegisterCleanup(Action)` for exact synchronous restoration;
- `TrackOwnedObject<T>(T)` for `UnityEngine.Object` instances;
- `CreateOwnedEditorWindow<T>()` for a window that cannot alias a user's window;
- `TrackOwnedScene(Scene)` for a scene opened by the test;
- `CreateOwnedPreviewScene()` for a fixture-owned preview scene;
- `TrackOwnedAsset(string)` for an exact path below `Assets/TestsTemp`;
- typed `SetEditorPref*` and `DeleteEditorPref*` helpers for direct preference
  changes, and `ProtectEditorPref*` before invoking a production writer.

The common base owns final cleanup. Do not duplicate its scene reset, registry,
reload, relay, update-check, domain-stamp, log-policy, or `SyncHelper.Ops`
restoration in fixture teardown. Install a sync double with
`SyncHelper.OverrideOpsForTest`. Use `OnBeforeIsolationCleanup()` only when
ownership registration cannot represent a fixture-specific cleanup action.
Cleanup errors fail the test.

Pre-existing scenes, assets, Editor windows, and preview scenes are not owned by
the runner. Never save user scenes, clear their dirty state, close ambient
windows or previews, call `Undo.ClearAll()`, or delete unregistered assets.
Editor-window tests use `CreateOwnedEditorWindow<T>()`, not `GetWindow<T>()`,
`GetWindowWithRect<T>()`, or a production `ShowWindow()` entry point.

Exception: Unity can create assets that a test cannot name in advance. The
default UI Toolkit theme appears under `Assets/UI Toolkit/`, outside
`Assets/TestsTemp/`, the first time a UXML or USS asset is touched. A fixture
that touches it snapshots the directories and files under that root before the
test and registers a cleanup that removes only the entries absent from the
snapshot. It never deletes a pre-existing directory or asset. Example:
`UnknownActionErrorTextCharacterizationTests`, `RegisterUiToolkitCleanup`.

## Asynchronous Tests

Write new asynchronous tests as `[Test] async Task` and await every task before
the fixture ends. All waits must be bounded and cancellation-aware.

Do not use:

- `[UnityTest]`, `[UnitySetUp]`, or `[UnityTearDown]`;
- `IEnumerator` test or helper methods;
- `async void` or fire-and-forget work;
- `Thread.Sleep`, `.Wait()`, or `.Result`;
- `Assert.ThrowsAsync` or `Assert.DoesNotThrowAsync` under UTF 1.6;
- `AssetDatabase.Refresh()` in test source.

Use `WaitForEditorUpdatesAsync` for bounded EditMode Editor ticks. In PlayMode,
an `async Task` may await the matching Unity `Awaitable` API for runtime frames.
`Task.Delay` is only for bounded wall-clock backoff with cancellation; it is not
frame synchronization.

## Disposable Worker Boundary

Use a disposable worker for tests that may reload or restart Unity, recompile,
write source or assembly definitions, mutate packages or project settings,
refresh imported source, manipulate process-global UTF callbacks, or
intentionally crash or hang a subsystem.

Mark destructive C# tests with a reason-bearing
`[BiomeWorkerOnly("specific reason")]`. Do not add one-time setup or teardown to
a worker-only fixture because it could execute before the per-test guard.

Repository persistence tests use injected temporary storage. They do not write
live discovery files, production port caches, or singleton state. While a TCP
listener is running, its bound endpoint is authoritative; configuration and
cached ports are only pre-bind or stopped-listener inputs.

## Durable Unity Runs

Run repository C# tests through the standalone durable runner against the
already-open canonical test project:

```bash
python3 run_unity_tests.py EditMode \
  --project /absolute/path/to/unity-test-project \
  --filter UnityMCP.Editor.Tests.ExampleTests \
  --timeout 1800 \
  --json
```

Omit `--filter` for a complete suite. Do not open a second ordinary Editor.
Only explicit fault and reload lanes create a disposable project copy.

Every run is identified by `request_id`, `run_id`, and `utf_guid`. A disconnect,
caller timeout, partial aggregate, or uncorrelated latest result is not a
verdict. Only a reconciled terminal snapshot for the exact run is evidence.

**Test Run Durability (MCP-TRANS-008, MCP-SUITE-006):** TestRunHandle + TestRunRegistry
provide in-memory metadata persistence so run state survives transport disconnect and
caller timeout. The bridge CommandLedger tracks op_id → delivery state for command-level
idempotency. SuiteVerdict separates inner (per-file assertion) verdicts from outer
(lifecycle/transport) verdicts so cleanup failures do not mask passing test results.

The low-level `run_tests` protocol is dispatch, not completion. Resolve
`START-UNKNOWN` with the original `request_id`. A correlated `state=prepared`
intent may be continued once with the identical payload and assigned `run_id`.
After dispatch, observe or cancel that run; never create a replacement logical
run. Consumer agents use `run_tests_wait` and do not reproduce this protocol.

## Python Tests

Python tests live in subsystem folders under `server/tests/` (for example `bridge/`,
`boundary/`, `dsl/`, `middleware/`, `plugins/`, `playtest/`, `tools/`, `wire/` and `live/`).
Import-boundary and hygiene guards are in `boundary/`.

Keep unit tests hermetic and restore module state with pytest fixtures or
`monkeypatch`. Every live-Unity pytest uses the shared per-test
`unity_state_owner` fixture. It records exact owned state, registers restoration
before the test, restores in `finally`, verifies the restored state, and fails
on cleanup errors.

Live tests fail closed when required project state, tools, or transitions are
unavailable. Only the explicitly paid `live_cli` lane may skip because its
external dependency was not enabled. Run that lane only with
`UNITY_MCP_RUN_LIVE_CLI=1`, valid credentials, and an explicit cost and network
expectation.

Use registered Python markers and C# `TestCategories` constants. Important
boundaries are:

- `live`: requires the project-pinned Unity endpoint;
- `live_cli`: paid external CLI or API;
- `monkey` / `Stress`: stress and chaos behavior;
- `conformance`: portable MCP conformance, combined with `live`;
- `cross_project`: two project-pinned Editors, combined with `live`;
- `slow`: Python tests longer than five seconds;
- `RequiresGraphics`, `InteractiveVisual`, and `Perf`: specialized lanes;
- `WorkerOnly` and `FaultInjection`: disposable-worker-only behavior.

Prefer module-level `pytestmark` when every test in a Python module shares the
same requirement. Prefer class-level NUnit categories and category constants.
Do not duplicate a category already applied by an attribute such as
`BiomeWorkerOnly` or `RequiresGraphicsDevice`.

## Test Layers

The repository uses specialized test layers to verify protocol contracts and
conformance invariants:

**Regression guard tests** (`server/tests/boundary/test_regression_guards.py` and v1.46+ audit
coverage suite) — Named guards RG-01 through RG-11 prevent specific confirmed bugs from
reoccurring; each guard documents the prior break and its fix. Audit coverage tests
validate protocol lifecycle fences (session identity, command durability, Play Mode
readiness), edge cases (console overflow, zero-match filters, pre-existing dirty state),
and schema prerequisites. All are CI-safe.

**Seam tests** (`server/tests/seams/`, markers: `live + conformance`) — Live
round-trip conformance tests that verify batch completeness, surface consistency,
differential behavior (batch vs. sequential), and invariants against a running
Unity endpoint, covering core tool contracts.

**Wire tests** (`server/tests/wire/`, marker: `wire`) — Protocol-level CI tests
without a running Unity process. Use `FakeUnityServer`, MITM fault injection, and
cassette playback to validate TCP shape, timeout behavior, command ordering, and
error recovery. They run in `ci-python.yml` without editor dependency.

## EditMode DSL Execution

The playtest DSL now supports EditMode execution through the `# @needs editmode` header directive:

- **Header parsing** (B05): `PlaytestHeaderScanner.Scan()` detects `# @needs editmode` at parse time. `AsyncRunPlaytest` uses this to opt out of the Play Mode gate
- **ExecutionPolicy** (B06): `PlaytestRunner.Run(..., requiresPlayMode: false)` bypasses Play Mode checks. EditMode steps run through `EditorApplication.update` ticks (not `delayCall`) via a centralized `MainThreadDispatcher`
- **Isolation** (B08): an Edit-mode run opens an Undo group and reverts it only when the run aborts. User-facing rules: [playtest-dsl.md](playtest-dsl.md#run-rules)
- **Fixture scene** (B21): EditMode carrier opens the MCPFeedbackFixture via `EditorSceneManager.OpenScene(..., Additive)` to resolve loose ASSERT/INVOKE paths against real GameObjects
- **`fresh` and EditMode** (B05): the wire command rejects `fresh` with `# @needs editmode`. The public tool enters Play Mode itself and does not forward `fresh`, so do not combine them

## Policy Vector Tests (PR-04)

The C# and Python policy-vector tests cover command read/write, batch eligibility, retry-safety,
and metadata classification for five commands (`inspect`, `set_component_property`,
`editor`, `run_playtest`, `uitk_file`). Each command's registration site declares
`MutatingArgsPolicy` delegate (for argument-aware classification) and `NotBatchable`
bool. Vectors validate parity between:

- Python `WRITE_CMDS` and C# mutating flag
- Batch eligibility per command and argument combinations
- Retry-safety guarantees
- Metadata (timeout, category, required/optional params)

The Python vectors are in `server/tests/boundary/test_pr04_policy_vectors.py`, and the C#
vectors are the `Pr04_*` tests in `unity-plugin/Editor/Tests/CommandRouterTests.cs`. They
ensure that central lists are no longer needed for new commands; metadata is
purely declarative at registration.

## Plugin Registration Atomicity Tests (F3)

Two suites verify that failed plugin registration leaves zero callable state:

**Python tests** (`server/tests/plugins/test_plugin_atomicity.py`):
- Snapshots all registries (tools, READ/WRITE_CMDS, dsl_tools, gating, budget)
- Exercises `register()` that throws during command addition
- Validates zero tools, zero gating entries, zero budget features remain

**C# tests** (`unity-plugin/Editor/Tests/PluginRegistryTests.cs`):
- `CaptureForTest()` and `RestoreForTest()` per-plugin
- Duplicate command registration throws when `CallerIsPlugin=true`
- Empty `CommandRegistry.Register` call before plugin cleanup

Invariant: a plugin that crashes during `register()` cannot leave stale callable
state that would execute in subsequent runs.

## DSL Preflight Validation Tests (F1)

`PlayerProfilePreflight.Validate()` rejects unsupported DSL constructs before a Player
run executes any step. The rejected constructs are listed in
[playtest-dsl.md](playtest-dsl.md#player-profile-preflight).

- Pure dotnet cases: `unity-plugin/Tests~/Pure/PlayerProfilePreflightTests.cs`
- Player workflow: `player_ci_preflight_reject.playtest` must be rejected with a readable receipt

## SourcePatch Off/Absence Proof Tests (PR-06)

Two C# contract tests prove SourcePatch module boundary isolation:

**SourcePatchReloadContractTests.cs:**
- Real lazy-reconciliation to Off confirmed via state machine walk
- Concurrent-sync epoch drift resolves to Recovery (not false-Off)
- `ForceUnreconciledForTests()` seam enables controlled test timing

**Python boundary scan** (`server/tests/boundary/test_source_patch_reload_control_boundary.py`):
- Locks `SyncHelper.TriggerSync` out of SourcePatch control files
- Allows only sanctioned FSR adapter import
- CI enforces: violation = build failure

Invariant: SourcePatch Off leaves normal writes and domain reload unintercepted;
algorithm swaps happen via composition, not core edits.

## Characterization Fixture Before a Handler Migration

Before a C# handler reads its arguments through `ToolArgs.g.cs`, add an EditMode fixture that dispatches the command through
`CommandRouter` and asserts what it returns. Run it on the hand-written code first: it must pass there. The migration is complete when the
same fixture passes unchanged after the swap. Examples: `AnimationHandlerArgsCharacterizationTests` and
`TimelineHandlerArgsCharacterizationTests` in `unity-plugin/Editor/Tests/`.

The same pattern pins an error text. Assert the full message, not a substring, and
run the fixture on the old text before the change. An intended change of the text
is a separate change; its commit message states the old and the new text. Example:
`UnknownActionErrorTextCharacterizationTests` (the unknown-action text of 21 of the
23 action-dispatched tools; `build` and `package` are not pinned there; see
[`dsl/README.md`](../dsl/README.md#actions)).

## Pure Dotnet Lane for Parser Core

The engine-free `UnityMCP.Playtest.Core` assembly (v1.53.0+) can be tested outside Unity using dotnet:

```bash
dotnet test unity-plugin/Tests~/Pure/UnityMCP.Playtest.Core.Tests.csproj -c Release
```

**Why the `~` folder name:** Unity's asset importer automatically skips folders ending with `~`, so this project folder and its compiled artifacts stay invisible to the Editor. This prevents `Microsoft.NET.Test.Sdk` references (which are incompatible with Editor compilation) from breaking the Editor assembly build. The `.csproj` pulls `Runtime/Playtest/Core/*.cs` files directly, avoiding any Unity-specific dependencies.

Use this lane for:
- Parser correctness (DSL tokenization, operator precedence, macro expansion, etc.)
- Numeric utilities (`Float3`, `NumericParsing`)
- `Compare()` parity across platforms

Tests here must not reference Unity or Editor types. Any new utility pulled from Core must have matching coverage in this lane before merging.

## Offline Contract Validation: Freshness, Reload Readiness, and Adapter

Six further offline NUnit projects validate critical contracts without Editor:

**`unity-plugin/Tests~/AssemblyFreshness/UnityMCP.AssemblyFreshness.Tests.csproj`**
- Proves DLL/PDB bytecode comparison logic in `AssemblySourceFreshness`
- Validates import-before-global-Refresh readiness contract
- No Unity Editor required; pure C# reflection

Run with:
```bash
dotnet test unity-plugin/Tests~/AssemblyFreshness/UnityMCP.AssemblyFreshness.Tests.csproj -c Release
```

**`unity-plugin/Tests~/SourcePatchReadiness/UnityMCP.SourcePatchReadiness.Tests.csproj`**
- Proves state-machine transitions (Off → OnReady → Busy → Recovery)
- Validates ACK-based patch lease lifecycle
- Confirms reload-block-reason propagation across domain boundaries

Run with:
```bash
dotnet test unity-plugin/Tests~/SourcePatchReadiness/UnityMCP.SourcePatchReadiness.Tests.csproj -c Release
```

**`unity-plugin/Tests~/MutationAdapterContract/AdapterContract.Tests.csproj`**
- Validates SourcePatch seam contract and adapter Apply outcomes
- `AdapterApplyOutcomeTests` exercises the Apply outcomes (Applied, Rejected, Uncertain)
- `Seam.csproj` compiles the public seam types; seam-drift negative control ensures renamed members break the build
- Adapter sources fetched and pinned by `scripts/gauntlet/fetch_adapter_sources.py` (SHA256 atomic lock)

Run with:
```bash
dotnet test unity-plugin/Tests~/MutationAdapterContract/AdapterContract.Tests.csproj -c Release
```

**`unity-plugin/Tests~/Decisions/UnityMCP.Decisions.Tests.csproj`**
- Compiles the C# printed from `dsl/` (`Editor/Generated/*.g.cs`, except `ToolBindings.g.cs`, which needs UnityEditor) with the real `CommandRegistry.cs`, `CommandOptions.cs`, `JsonHelper.cs`, `Wire.cs` and `Editor/Decisions/*.cs` at LangVersion 9 with warnings as errors (`UnityStubs.cs` stands for the few Unity symbols they touch)
- `ToolArgsAccessorTests` and `ToolArgsPascalCaseTests` check the typed accessors of `ToolArgs.g.cs` against the catalog (see [dsl/README.md](../dsl/README.md#c-arguments))
- `RowsTests` runs the machine rows of the examples (`dsl/decisions/<module>.json`) through the generated policies; `MutabilityWireTests`, `GuardsOracleTests` and `PlaytestOracleTests` compare the registry, the guard facts and `PlaytestFacts` with the old hand-written code (`Oracle/`) or the golden of the Python side (`server/tests/golden/decisions`)
- Python tier 0 is `server/tests/dsl/test_decisions_examples.py`: the rows of every decision module run through its generated Python. The C# lane above runs only the modules printed to C#
- Does not run `CommandRouter` or `BatchHelper` (they need Unity): their guards and texts are covered by the EditMode tests only

Run with:
```bash
dotnet test unity-plugin/Tests~/Decisions/UnityMCP.Decisions.Tests.csproj -c Release
```

**`unity-plugin/Tests~/ChatTurn/ChatTurn.Tests.csproj`**
- Compiles the reducer printed from `dsl/chat/chatturn.feature` (`Editor/Chat/CLI/Generated/ChatTurn/*.cs`) and `Editor/Chat/CLI/ChatTurnDriver.cs` at LangVersion 9 with warnings as errors; a use of `UnityEngine` in either fails the build
- `Generated/ChatTurn.Examples.cs` is printed from `dsl/chat/chatturn.examples`: the 19 examples of how a chat turn ends (the order of the effects of each exit, the inert repeat, the count of asks) and the 2 tests the generator adds; `ChatTurnDriverTests` (7) cover the queue, the redraw that throws and `Dispose`
- Does not run the ports or the window (they need Unity): `ChatTurnPortsTests` (the 16 bodies) and `ChatTurnWiringTests` (what the window does around the FEATURE) are EditMode tests

Run with:
```bash
dotnet test unity-plugin/Tests~/ChatTurn/ChatTurn.Tests.csproj -c Release
```

**`unity-plugin/Tests~/PlaytestGrammar/UnityMCP.Playtest.Grammar.Tests.csproj`**
- Holds the generated playtest reader and grammar table (`dsl/constructs/playtest.construct`), compiled at C# 9 with warnings as errors

Run with:
```bash
dotnet test unity-plugin/Tests~/PlaytestGrammar/UnityMCP.Playtest.Grammar.Tests.csproj -c Release
```

All seven projects use the `~` folder convention to stay invisible to the Editor. `ci-pure-dotnet.yml` runs them on changes to the paths it lists.

The generated files of `dsl/` also have their own checks (`scripts/dsl.sh check`, `server/tests/dsl/`); see [dsl/README.md](../dsl/README.md#checks).

## Test Taxonomy and Lanes

Test organization is data-driven via two canonical JSON files:

**`ci/taxonomy-map.json`** (C13): Single source of truth for cross-language test dimensions (pytest markers, C# TestCategories, DSL `@needs` header values). Each dimension maps to its representation in pytest, C#, and DSL. Example dimension entries:
- `live`: pytest marker, Python-only
- `slow`: pytest marker + C# `TestCategories.Slow` constant
- `editmode`: DSL header value `@needs editmode` (PlayMode default, EditMode opt-in)
- `playmode`: DSL header value `@needs playmode` (symmetric to editmode)

**`ci/biome-test-lanes.json`** (C15): the lanes listed under [CI Lanes](#ci-lanes-and-acceptance-order). Each lane specifies:
- `filter`: layer/mode/environment/speed/include-tags/exclude-tags/exclude-capabilities selectors
- `source`: exact CI job reference (file path and line number)
- Cross-checked against taxonomy-map.json by `scripts/tests/test_lanes_config.py`

**Enforcement** (C18): `scripts/check_test_metadata.py` is run in CI and locally to validate:
1. Every `[Category(...)]` in C# resolves to a `TestCategories.*` const (or allow-listed wrapper)
2. Every lane filter field references a known taxonomy dimension
3. Every `.playtest` `@needs` value has a matching taxonomy-map dimension

**Python test-lane directory convention:** Python tests live in topic subdirectories under `server/tests/` (for example `bridge/`, `tools/`, `live/`, `wire/`, `mutation/`); place new tests in the relevant topic directory. Some legacy or cross-cutting tests, such as `server/tests/test_core_adapters.py`, live at the `server/tests/` root. Each test file carries its own marker set. The lane filter configuration generates pytest `-m` expressions that CI lanes use to select tests at runtime.

## Why No C# .suite Driver

C# EditMode tests cannot enter Play Mode mid-test (it would require a domain reload), so
suite orchestration with restarts is tested from Python:
`server/tests/live/test_playtest_suite_corpus.py` runs the fixture `.suite` files.

## Source Patch (Mutation Mode) Qualification

The optional body-only source patching is checked by
`.github/workflows/mutation-regression.yml` (weekly and manual; macOS ARM64 and Linux
x64), described under [CI Lanes](#ci-lanes-and-acceptance-order). The provider pin
(`scripts/source_patch_provider_pin.json`) follows a branch and is resolved to one SHA
per run. `.github/workflows/fsr-qualification.yml` is superseded and kept for history;
its results are in [source-patch-release-evidence.md](source-patch-release-evidence.md).

Source Patch mutations run only in disposable provider workers. `mcp_status()` reports
`source_patch_state`.

## Cross-Runtime Parity Gate (`csharp_parity` marker)

Several Python tests read C# source text directly (regex/substring scan) to
pin a wire-format literal, constant, or timeout value to its C# emitter —
e.g. `server/tests/bridge/test_sync_compile_guard.py::test_sync_compile_guard_text_matches_csharp_compile_branch`,
`test_editor_control_tools.py::test_noop_recovery_result_matches_csharp_constant`,
`test_reload_module_boundary.py`, `test_source_patch_reload_control_boundary.py`,
the C#-parity test in `test_tool_specs.py`, `test_timing_invariants.py`,
the C#-source-scan tests in `test_mvid_tracking.py`, `test_action_vocabulary_parity.py` (the action dispatch arms and error lists), and the C#-scanning tests
in `test_playtest_async.py`. These run in CI, but a developer working only the
C# side and running `run_unity_tests.py EditMode` would not naturally trigger
them, so drift can land unnoticed until the next full Python CI pass. After
any C# edit that changes a wire-format string, guard literal, timeout
constant, or boundary-scanned file, run `uv run pytest -m csharp_parity -q`
plus the scripts C#-scanning tests (`scripts/tests/test_pure_core_asmdef_boundaries.py`,
`scripts/tests/test_unity_test_source_hygiene.py`, `scripts/tests/test_taxonomy_map.py`)
before reporting the C# task green.

## N3 A/B Reload Identity Harness (Local-Only, Deferred CI)

`scripts/run_ab_reload_identity.py` proves cross-worker reload identity
(nonce/MVID/counter, cross-identity rejection, lost-ACK, compile-error
recovery) between two simultaneously running headed Unity instances (Worker
A and Worker B). This lane is local-only for v2.0.0 — deferred from CI per
the ROI panel decision, not an oversight — because it needs a memory-safe
runner: the owning Unity plus two headed disposable workers hit `warn`
memory pressure on a 32 GB machine (measured ~31 GB used during a live run).
GH-hosted runners do not have this headroom alongside the other lanes.

Invocation (both workers already launched and disposable-marked):
```bash
python scripts/run_ab_reload_identity.py \
  --worker-a-dir /private/tmp/biome-ab-a --port-a 9620 \
  --worker-b-dir /private/tmp/biome-ab-b --port-b 9630 \
  --unity /path/to/Unity --mode both \
  --receipt /tmp/ab-reload-receipt.json --confirm-disposable-worker
```
`--port-a`/`--port-b` default to 9620/9630. Run twice in a row for evidence
parity with the other durable lanes. The September 8, 2026 qualification
receipts were internal and are not published in this repository. For fresh
evidence, use the invocation above and the checked-in
[`validate_receipt` implementation](../scripts/gauntlet/ab_reload_receipt.py).

## Documentation and Skill Checks

Run `python scripts/check_skills_freshness.py --strict` after changing bundled
skills or agents. Strict mode exits non-zero for findings classified as errors;
warnings still require human triage. The checker is a heuristic static guard, so
even a clean report does not prove that a workflow remains semantically current.
Review the affected instructions against the live tool and product contracts.

## CI Lanes and Acceptance Order

**Core CI lanes** (data-driven by `ci/biome-test-lanes.json`):
- `pr-python-core`: Python tests without `live`, `monkey` and `slow` (plus install and scripts tests)
- `pr-unity-core`: C# EditMode + PlayMode corpus on PR branches (pr-gating)
- `master-conformance`: Python tests without `live` and `monkey`, plus the hosted disposable-Unity round trip in `ci-conformance.yml`
- `nightly-full`: all non-live Python tests (including `monkey` and `slow`), install and scripts tests, and a full EditMode run. The Player workflow has its own nightly schedule

Other workflows: `unity-compat.yml` (newer Unity editors on pull requests), `ci-csharp-inspect.yml`, `ci-sonar.yml`, `codeql.yml`, `version-check.yml`, `release-preflight.yml`.

**Mutation Regression Lane** (`.github/workflows/mutation-regression.yml`):
- Weekly and manual runs; live cases are gated by `UNITY_MCP_RUN_MUTATION_LIVE=1`
- Python suite (`server/tests/mutation`) with pytest marker `mutation_live`; run via `scripts/run_mutation_regression_cell.py --mode full` (1800 s budget for the Python lane)
- Requires a disposable provider worker. The driver creates it from `--worker-dir`, `--port` (default 9610) and `--receipt`. To run the suite directly set `UNITY_MCP_PORT`, `UNITY_MCP_PROJECT_PATH` and `UNITY_MCP_RUN_MUTATION_LIVE=1`
- Stories S11–S16c: explicit disable (S14), source restore (S15), provider absence (S16), isolation (S16), remove (S16b), re-add (S16c)
- Supersedes legacy `fsr-qualification.yml`

**Player fan-out runner:**
```bash
python scripts/run_player_playtests.py --player <built player> --jobs 2 \
  "unity-test-project/Assets/StreamingAssets/Playtests/*.playtest"
```
Runs each file tagged `# @needs player` in its own process of an already built Player
and merges JUnit into `--out`. Other flags: `--timeout` (per file, default 600 s) and
`--extra-arg`. Prints `PLAYER FANOUT: N/M files clean -> <out>`.

**Acceptance Order (pre-release):**
Freeze executable files before a formal release gate. Run these lanes
sequentially, with no edits or parallel test process:

1. `server/.venv/bin/python -m pytest scripts/tests -q`
2. `server/.venv/bin/python -m pytest install/tests -q`
3. From `server`: `uv run pytest tests -m 'not live' -q`
4. Complete C# EditMode suite twice against one disposable worker (Worker A), followed by
   cleanup fault injection and the domain-reload scenarios.
5. Python `.suite` lane, from `server`: `uv run pytest tests/live/test_playtest_suite_corpus.py -m live -q`
6. Player fan-out: `python scripts/run_player_playtests.py --player <built player> --jobs 2 "unity-test-project/Assets/StreamingAssets/Playtests/*.playtest"`
7. **Mutation regression lane** (separate disposable provider worker, never concurrent with other Unity lanes):
   `python scripts/run_mutation_regression_cell.py --mode full --worker-dir <dir> --receipt <file>`
8. Rediscover and verify the final worker port (Worker A).
9. From `server`, run project-pinned deterministic `tests/live` with the final
   host, port, and `UNITY_MCP_PROJECT_PATH`.

Retain commands, counts, durations, run identities, port transitions, and paid
lane skips. A focused pass is development evidence, not a release verdict.

## Review Gate

Reject a test change when any applicable answer is no:

- Does every Unity fixture use an approved base and exact ownership?
- Can cleanup complete and report errors after setup, body, or teardown failure?
- Are async lifetimes awaited and synchronization mechanisms appropriate?
- Are destructive operations isolated to a disposable worker?
- Do persistence tests avoid live storage and endpoint state?
- Does live Python state restoration use `unity_state_owner`?
- Does Unity evidence name the exact run and reconciled terminal state?
- Would the test remain independent under arbitrary ordering and repetition?

## References

- [Unity 6 Test Framework manual](https://docs.unity3d.com/6000.0/Documentation/Manual/com.unity.test-framework.html)
- [UTF 1.6 changelog](https://docs.unity3d.com/Packages/com.unity.test-framework@1.6/changelog/CHANGELOG.html)
- [Unity Awaitable](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Awaitable.html)
