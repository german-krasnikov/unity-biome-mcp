# Runtime & Playtest Tools

Play Mode runtime operations: reflection-based method invocation, state queries,
movement, and structured playtest DSL execution.

**Guard:** Runtime mutation, movement, and a single `run_playtest` require Play
Mode (except scripts marked `# @needs editmode`).
`run_playtest_suite(auto_play=True)` can enter Play Mode itself. Static
tools such as `lint_playtest`, `lint_playtest_suite`,
`validate_playtest_aliases`, `resolve_scene_refs`, and `lint_scene_refs` do not.

## Async Dispatch (Long-Running Playtests)

Two **internal** wire-level commands (not exposed as user-facing MCP tools)
enable non-blocking playtest dispatch for long-running scripts:

### start_playtest (E02)

**Wire command** (ToolSpec: `_INTERNAL` category, `direct_only=True`).

**Purpose:** Dispatch a playtest run asynchronously. Returns immediately with a
run ID instead of blocking until completion.

**Args:** Same as `run_playtest` (script, path, timeout, abort_on_fail, defs, etc.)

**Response:** `run_id=<hex-id>` on success, or error text.

**Gate:** Accepts identical parse/validation as `run_playtest` via shared
`CommandRouter.TryBuildPlaytestRunRequest`.

**Read-only:** read-only endpoints block `start_playtest` like `run_playtest`.

### get_playtest_run (E03)

**Wire command** (ToolSpec: `_INTERNAL` category, `direct_only=True`).

**Purpose:** Poll a running or completed playtest. Non-blocking; returns
immediately.

**Args:** `{"run_id": "<hex-id>"}`

**Response format:**
- **Running:** `phase=running|step=N/M|elapsed_ms=<ms>` — N is the current step, M the total
- **Terminal (pass):** `PLAYTEST: M/M (Ts) OK`
- **Terminal (fail):** `PLAYTEST: P/M (Ts)` followed by the failing lines
- **After a reload:** read from the receipt at `PlaytestReceiptStore.ReceiptPath(run_id)` when the run state is lost

**Poll interval:** 1 second (client-side in `playtest_async.py`)

**Run ID lifetime:** the receipt stays in `Library/UnityMCP/playtest/<run_id>.json`; a run killed by a domain reload is converted to an ABORTED receipt

### Dispatch/Poll Pattern (E04)

The Python module `playtest_async.py` owns the dispatch/poll state machine:

```python
# Threshold: if timeout > _RUN_PLAYTEST_SYNC_CEILING_S (120s), route to async
_RUN_PLAYTEST_SYNC_CEILING_S = 120.0  # seconds

# Poll every 1s; grid = floor(timeout / 1.0) + 1
_PLAYTEST_POLL_INTERVAL_S = 1.0  # seconds

# Coroutine: run_via_start_poll(send, args, timeout, tcp_buffer)
#   dispatch: start_playtest(args, timeout=tcp_buffer)
#   poll loop: get_playtest_run(run_id, timeout=tcp_buffer) × N
#   tcp_buffer reused from run_playtest's _TCP_PLAYTEST_BUFFER = 20.0s
```

**Cross-language contract:**
- Python `_RUN_PLAYTEST_SYNC_CEILING_S = 120.0` ← must be < C# `RunPlaytestTimeoutSeconds` (130s in `MCPServer.cs`)
- Margin absorbs TCP transport + dispatch overhead
- Verified by `server/tests/playtest/test_playtest_async.py::test_sync_ceiling_stays_below_csharp_hard_dispatch_timeout`

**Agent use:** Transparent — `run_playtest()` auto-selects sync or async based on timeout. Agents never call `start_playtest` or `get_playtest_run` directly.

### Outcome Classification

`run_playtest` classifies every result into one of three outcomes:

- **pass:** Playtest ran to completion, all assertions passed, teardown succeeded. See what [does not fail a run](playtest-dsl.md#verification-rules).
- **fail:** Playtest ran but one or more assertions failed.
- **error:** Playtest could not run, or the receipt is uninterpretable (empty, malformed JSON, contradictory ledger, or `0/0`).

On both sync (direct `_send`) and async (start/poll) routes:
- **Pass outcome:** Returns the structured report (text or JSON format).
- **Non-pass outcomes (fail/error):** Raises `ToolError` with the full text report. The error message preserves diagnostic information for troubleshooting.

The classification is performed by `_classify_outcome(result, format)` and is symmetric across both routes.

Whether a report passes, its outcome and the layered suite verdict are the generated decisions `passes`, `outcome`, `fileState`, `suiteInner` and `suiteOuter` (`dsl/decisions/verdict.logic`). `decisions/verdict_facts.py` reads a report for the Python plane (`_is_playtest_pass`, `_classify_outcome`, `suite_verdict`); `Editor/Decisions/PlaytestFacts.cs` reads it for the Unity plane (`CommandRouter.IsPlaytestSuccess`). The two planes read the same report differently (a header on any line and failure marker words in Python; the header at the very start in Unity): the rules are shared, the difference lives in the extractors and is an open owner question (Q-V1).

---

## Command Time Limits

Unity cancels a command that runs too long: 30 s for `wait_until`, `move_to` and
`test_step`, 130 s for a synchronous `run_playtest`. A larger `timeout` argument does
not extend these limits. `run_playtest_suite` has no async route, so a
`timeout_per_test` above about 130 s does not help.

---

## Cache Trust Guard During Playtest Scenarios (N0a)

When an async playtest is dispatched (`start_playtest` ack received), `Middleware._scenario_uncertain` is set to `True`. This guard bypasses both PrefetchCache lookup sites and suppresses background prefetch speculation while the playtest is in flight.

The guard survives:
- Client reconnect (reconnect doesn't prove the playtest stopped)
- `reset_session()` (volatile state is dropped, but the playtest guard persists)
- Cancel/timeout events

The guard is cleared only by:
- Terminal evidence (pass/fail/error receipt from `get_playtest_run`)
- Edit Mode transition (entering Edit Mode proves no playtest can be running)

Fallback `_force_scene_invalidate` clears scene caches but does not clear the guard; the guard is defensive and survives cache-only failures.

## Play Mode Readiness (MCP-LIFE-004)

**PlayReadinessTracker:** Waits for actual world readiness, not just `playing=True`.
Modern Unity sends `play_epoch` (increments each Play Mode enter) and `world_ready`
(true after first scene frame). Playtest execution uses `_enter_fresh_play()` which
calls `wait_for_ready()` before dispatching the first step. This prevents stale
frame-0 state corruption.

Backward compat: if Unity doesn't send world_ready, `ready = playing`.

**Handshake contract:** `playing=true + epoch=N + world_ready=true` is the
authoritative ready state. If either playing or world_ready is false, the state
is not ready even if epoch advanced. On Play Mode exit, playing drops to false
and ready follows immediately.

## invoke_method(path, component, method, args="")

**Purpose:** Call an instance or static component method via reflection at
runtime. The Unity handler searches both public and non-public methods.

**Args:** Comma-separated values matching method parameters (parsed as string, int, float, bool, Vector3, etc.).

**Errors:**
- Method not found → component error
- Argument count/type mismatch → reflection error
- Outside Play Mode → rejected by guard

**Example:**
```python
await invoke_method("/Player", "PlayerController", "MoveTo", "10,0,5")
await invoke_method("/UI/HealthBar", "Slider", "SetValueWithoutNotify", "0.5")
```

**RW Annotation:** Mutating (increments operation count).

The C# protocol retains an internal `set_runtime_property` command for
middleware compatibility, but there is no public Python MCP tool with that
name. Public callers use `set_component_property`; when the optional middleware is active
it can route eligible Play Mode writes to the internal runtime handler. Code
that disables middleware must not assume that route exists. The playtest DSL
`SET` command is the explicit runtime-state write for portable playtest flows.

## wait_until(path, component, field, value, timeout=5.0, negate=False, abort_on_fail=False)

**Purpose:** Poll field until it matches value or timeout (Play Mode only).

**Timeout Semantics:**
- Python timeout = Unity timeout + 5s buffer (prevents Python hanging if Unity lags)
- Returns after Unity completes or timeout

**Comparison:** text, ignoring case (no numeric tolerance).

**Negate:** If True, waits for field ≠ value.

**abort_on_fail:** If true, Unity also stops Play Mode on timeout. The timeout
still returns as an error.

**Errors:** Timeout → "timeout waiting for X" message.

**Example:**
```python
await wait_until("/Projectile", "Projectile", "Arrived", "true", timeout=3.0)
await wait_until("/Enemy", "AI", "IsDead", "true", timeout=10.0, abort_on_fail=True)
```

**RW_IDEM Annotation:** Idempotent; safe to call multiple times.

## move_to(path, position, timeout=15.0)

**Purpose:** High-level movement: command character to position, wait for arrival, detect blockage.

**Position Format:** "x,y,z" (e.g., "5,0,-3").

**Returns:** `MoveTo arrived at (x,y,z) after Ns`, `MoveTo blocked at …` or
`MoveTo timeout after Ns — still moving`. All three are successful responses, so read
the text. A missing object or movement method is an error. The object needs a
component with a `(Vector3, Action<bool>)` method.

**Timeout:** 15s default; see [Command Time Limits](#command-time-limits).

**Example:**
```python
await move_to("/Player", "10,0,5", timeout=20.0)
# → MoveTo arrived at (10.0,0.0,5.0) after 2.3s
```

**RW Annotation:** Mutating (modifies object position/state).

## query_state(queries)

**Purpose:** Snapshot multiple game values in one call (efficient batch).

**Query Format:** Comma-separated 'path|component|field_or_method' triplets.

**$alias expansion (v0.78.11):** `$alias` sigils in the queries string are expanded by `AliasExpander.ExpandJson` on the C# side before execution. ValPath aliases now resolve to the full `path|component|field` pipe string (fix in v0.78.11 — before that, aliases with component+field set would expand to path-only). Aliases are auto-warmed from `PlaytestConfig` assets on connect.

**Returns:** one `Component.field=value` line per query (field value or method return).

**Example:**
```python
await query_state("/GridPlayer|GridPlayer|Score,/GridPlayer|GridPlayer|PosX")
# → GridPlayer.Score=150
#   GridPlayer.PosX=5.2

# With $alias (requires PlaytestConfig with alias "score" → /GridPlayer|GridPlayer|Score):
await query_state("$score,$posX")
# → GridPlayer.Score=150
#   GridPlayer.PosX=5.2
```

**RO Annotation:** Read-only; no mutation.

## test_step(path, position, checks_before="", checks_after="", wait_after=0.5, timeout=15.0)

**Purpose:** Sequential test helper: snapshot state, move a character, wait,
snapshot again, and inspect the console. It does not provide rollback or atomic
execution.

**Checks Format:** Comma-separated 'path|component|field' triplets (same as query_state).

**Flow:**
1. BEFORE: snapshot checks_before fields
2. MOVE: move_to(path, position)
3. WAIT: sleep wait_after seconds
4. AFTER: snapshot checks_after fields
5. CONSOLE: last 10 error/warning entries (not limited to this call)

**Returns:** Structured report:
```
BEFORE:
GridPlayer.Score=100
MOVE: MoveTo arrived at (10.0,0.0,5.0) after 2.3s
AFTER:
GridPlayer.Score=105
CONSOLE: ok
```

**RW Annotation:** Mutating (movement + snapshots).

## run_playtest(script=None, timeout=120.0, abort_on_fail=False, defs=None, path=None, snapshot_on_failure=False, fresh=False, before_hook=None, after_hook=None, format="text")

**Purpose:** Execute a playtest DSL script and wait for its final report.

**Mutually exclusive:** `path` XOR `script` — exactly one must be provided.

**path:** project-root-relative path to a `.playtest` file on
disk (for example, `"Playtests/smoke.playtest"`). C# reads and executes the file
directly, avoiding an inline DSL payload. Internally sends `_explicit_path=true`
to bypass middleware path resolution.

**script:** Inline DSL text. Use for ad-hoc or generated scripts.

**abort_on_fail:** If True, enables the global fail-fast policy, equivalent to
placing `ABORT_ON_FAIL` as the first line. After any failed step or automatic
console failure, the runner stops Play Mode and finishes immediately; no
remaining SETUP, main, or TEARDOWN steps run. This is broader than a per-step
`WAIT_UNTIL ... ABORT`, which applies only when that wait times out.

**defs:** Optional inline VAL definitions. Works with both `script` and `path`. Format: one `VAL $name path|comp|field` line per entry. Note: `PlaytestConfig.aliases` are auto-injected by `PlaytestRunner` (v0.78.9) — no need to pass them via `defs`.

**snapshot_on_failure:** If True, appends recent console errors to each FAIL/ERR line in the report.

**fresh:** If True, stop any existing Play Mode session, enter Play Mode, and wait for the world to be ready before dispatching the playtest. If it is not ready in time, the tool returns a `PLAYTEST: 0/1 ERROR…` string instead of raising.

**before_hook / after_hook:** Optional C# snippets executed through
`CodeExecutor`. The before hook runs immediately before the runner starts. The
after hook runs on a later editor update, after the runner finishes, so the
returned report does not prove that asynchronous cleanup completed. Hooks run
only on the synchronous route (`timeout` ≤ 120); longer runs ignore them.
Prefer DSL `SETUP`/`TEARDOWN` when its command set is sufficient and reserve
hooks for code-only setup or cleanup.

**format:** Output format for the playtest report. Allowed values:
- `"text"` (default): Human-readable summary with compressed passing steps
- `"json"`: Full step-ledger receipt JSON, no compression. Each step has `index`, `type`, `ok`, `ms`, `source_file`, `source_line`, `raw_passed`, `expected_fail`, `console_errored`; `text_report` holds the same filtered summary as the text format: passing step lines are not kept. The canonical receipt is persisted to disk.

**Setup/Teardown:** `SETUP` and `TEARDOWN` blocks and their failure order are
described in [playtest-dsl.md](playtest-dsl.md#setup-and-teardown-blocks).

```python
defs = "VAL $hp /Player|Health|hp\nVAL $pos /Player|Transform|position"
await run_playtest(script, defs=defs)
# or from file:
await run_playtest(path="Playtests/smoke.playtest")
```

The complete directive, command, query, and parser contract is owned by
`AI/playtest-dsl.md`. Keep this wrapper document focused on execution and
transport semantics. Notably, `ALIAS` is removed; use `VAL $name value` or
`VAR $name @query` as documented there.

**Compression:** Passing step lines are removed locally. When the remaining
report exceeds 300 characters and the configured sampling service is enabled,
the `summarize` profile may reduce it to the result and failures. Sampling is
optional; no specific vendor model is part of this contract.

**Timeout:** The operation default is 120 seconds. The Python bridge deadline is
the requested timeout plus `_TCP_PLAYTEST_BUFFER`; the tool metadata also
provides a broader outer limit. Do not document a fixed 130-second ceiling.

**Returns:** The final report. Long reports may be compressed to the result and failures.

**Examples:**
```python
# inline script
script = """MOVE TO 5,0,0
WAIT 1
ASSERT /Player|PlayerController|Health < 100
ASSERT_CONSOLE_CLEAN"""
await run_playtest(script, timeout=30.0)

# file path — ~15 tokens vs 300-800 inline
await run_playtest(path="Playtests/smoke.playtest", timeout=60.0)

# file path + runtime defs
await run_playtest(
    path="Playtests/smoke.playtest",
    defs="VAL $hp /Player|Health|hp"
)
```

**RW Annotation:** Mutating (movement, state changes, assertions).

**Timeout buffers (internal constants):**
- `wait_until`/`move_to`: `_TCP_POLL_BUFFER = 5.0` added to Unity timeout
- `test_step`: `_TCP_STEP_BUFFER = 10.0` added
- `run_playtest`: `_TCP_PLAYTEST_BUFFER = 20.0` added

**Playtest Verdict Accuracy (F7):** `PlaytestStepReceipt.Ok` now accounts for
console errors detected after the step passes. Both text and JSON verdict consumers
reject ABORTED runs, receipts with contradictory aggregate/step ledgers, and
empty/malformed required receipts. Invariant: abort, console-error-on-passing-step,
cleanup failure, and empty receipt are non-PASS in all formats (text/JSON) and all
paths (sync/async start-poll).

**Scene Cache Invalidation (F2):** A public read immediately after a completed
playtest scenario returns fresh scene state, not a stale cached snapshot.
Middleware invalidates scene caches after playtest dispatch via a `_scene_generation`
counter that fences late in-flight background prefetches from re-poisoning cleared
caches. Covers sync, async start/poll, suite, wire-exception, and poll-give-up paths.

**Notes:**
- The call blocks until Unity returns the playtest report or the timeout expires.
- Do not poll `get_test_results`. `run_playtest` returns its own report; ordinary
  NUnit callers use `run_tests_wait`, while only low-level protocol clients poll
  an exact `get_test_run(run_id)`.
- A compile or domain reload interrupts the in-memory runner. Complete
  `sync_compilation`, then start the playtest again; there is no mid-script resume.

## run_playtest_suite(pattern=None, suite_path=None, timeout_per_test=120.0, stop_on_fail=False, stop_after=True, auto_play=False, restart_between=False, suite_timeout=300.0, tag=None)

**Purpose:** Run multiple `.playtest` files sequentially; return a compact pass/fail matrix.

**pattern:**
- Glob pattern: `"Playtests/*.playtest"` — Unity resolves via `list_playtest_files`
- Comma-separated: `"Playtests/a.playtest,Playtests/b.playtest"`
- Newline-separated list of project-relative paths

**suite_path:** Absolute path to a `.suite` file containing project-relative `.playtest` paths, one per line. Exactly one of `pattern` or `suite_path` is required.

**stop_on_fail:** Abort after first failure.

**stop_after:** Exit Play Mode when suite finishes (default True).

**auto_play:** Enter Play Mode before running when needed.

**restart_between:** Stop and re-enter Play Mode between files to reset runtime
state. Each requested transition is followed by a bounded `editor(action="state")`
check. A rejected transition, a missing `playing=true|false` field, or a state
that never reaches the requested value is reported as a suite failure rather
than treated as a successful restart. With both `auto_play=True` and
`restart_between=True`, an already-running Editor is also restarted before the
first file.

**suite_timeout:** Total wall-clock deadline for the entire suite in seconds (default 300s). Enforced at the suite level, not per-file.

**tag:** Filter files by `# @tags` header value (space-separated tags). The server reads each file from its own working directory: run it from the Unity project root, or every file is excluded. Only files whose header includes this exact tag are executed. Filters applied after pattern/suite_path resolution. If the filter matches zero files, the suite returns a fail-closed `SUITE: 0/0` report instead of silently running the unfiltered set.

**Output format:**
```
SUITE: 1/2 passed (45.2s) terminal:true play_stopped:true
OK    10.1s  smoke.playtest
FAIL  12.3s  combat.playtest  0/0

--- combat.playtest ---
PLAYTEST: 0/0 ERROR: ToolError: PLAYTEST: 2/5 (12.3s)
[3] ASSERT ... — FAIL (...)
SUITE_RESULT|INNER_PASS|OUTER_PASS|aggregate:4/4
```

The header may also carry `timed_out:true`. Use the `SUITE: X/Y passed` line as the
verdict. A file that fails its assertions on a live editor is listed with `0/0` and is
left out of `SUITE_RESULT`, which can read `INNER_PASS` beside a failed file.

**RW Annotation:** Mutating.

## lint_playtest(path=None, script=None)

**Purpose:** Static preflight check on a `.playtest` file or inline DSL. Read-only — no Play Mode required.

**Checks:**
- ERROR: removed `ALIAS` keyword, parse errors (unknown macro, mixed `AND`/`OR`), retired `MCP` command names, `ASSERT_ONE_ACTIVE` with fewer than two paths
- ERROR: no evidence step (`ASSERT`, `WAIT_UNTIL`, `CAPTURE` and the other checks), or no `ASSERT_CONSOLE_CLEAN` at the end
- WARN: unresolved `$sigil`, `TRACE_FLOW` (not implemented: the step fails when run), `MCP` step without a following check, polling under `TIMESCALE` above 1 (silence with `# @timescale-ok`)

**path / script:** Mutually exclusive; one required.

**Returns:** `"OK  <file>  no issues"` or severity-tagged lines `ERROR/WARN/INFO  file:line  message`. A report with an ERROR is returned as a tool error.

**Example:**
```python
await lint_playtest(path="Playtests/smoke.playtest")
# → "OK  Playtests/smoke.playtest  no issues"
await lint_playtest(script="INVOKE /Player PC Heal\nASSERT /Player|PC|Health == 100")
```

**RO Annotation:** Read-only.

## lint_playtest_suite(pattern=None, suite_path=None)

**Purpose:** Batch preflight check across multiple `.playtest` files. Read-only — no Play Mode required.

**pattern:** Glob pattern (`"Playtests/*.playtest"`) or comma-separated list of project-relative paths.

**suite_path:** Absolute path to a `.suite` file. Provide either `pattern` or
`suite_path`.

**Returns:** Aggregated report, one block per file. Summary line:
`LINT: X/Y clean`. The first file with an ERROR raises, and no aggregate is returned.

**Example:**
```python
await lint_playtest_suite("Playtests/*.playtest")
# → LINT: 4/4 clean
#   OK  Playtests/smoke.playtest  no issues
```

**RO Annotation:** Read-only.

## validate_playtest_aliases(defs, asset)

**Purpose:** Diff alias `.defs` file vs `PlaytestConfig.asset`. Reports missing/extra/changed entries.

**defs:** Project-relative path to a `.defs` file. Pass it explicitly in agent
workflows.

**asset:** Asset path to `PlaytestConfig`.

**Returns:** `"ok: N aliases in sync"` or a diff report with `missing:`, `extra:`, `changed:` sections. A diff also starts with `ok:`, so check for `aliases in sync`.

**Defaults:** `validate_playtest_aliases`, `sync_playtest_aliases_from_defs` and `export_playtest_aliases_to_defs` default to sample-project paths (`Assets/PlaytestDefs/farm_core.defs`, `Assets/Configs/PlaytestConfig.asset`); pass both `defs` and `asset`.

**RO Annotation:** Read-only.

## sync_playtest_aliases_from_defs(defs, asset)

**Purpose:** Overwrite `PlaytestConfig.asset` aliases from a `.defs` text file (bidirectional sync, defs → asset direction).

**Returns:** `"synced: N aliases -> path/to/PlaytestConfig.asset"`

**Effect:** Clears existing aliases, writes parsed `.defs` aliases, calls `SetDirty` + `SaveAssets`, invalidates `AliasExpander` cache.

**RW Annotation:** Mutating (writes Unity asset).

## export_playtest_aliases_to_defs(asset, defs)

**Purpose:** Export `PlaytestConfig.asset` aliases to a `.defs` text file (bidirectional sync, asset → defs direction).

**Returns:** `"exported: N aliases -> path/to/output.defs"`

**Effect:** Writes `FormatVALBlock(aliases)` to the specified file; creates directory if missing; calls `AssetDatabase.Refresh`.

**RW Annotation:** Mutating (writes file).

## resolve_scene_refs(refs, fields=None)

**Purpose:** Resolve `$alias`, `/path`, or `t:Type` tokens to scene paths in one batch call.

**refs:** Comma-separated list of tokens to resolve.

**fields:** Optional comma-separated field names to verify existence on the matched component.

**Returns:** Tab-aligned lines per ref: `OK <path> <detail>`, `MISS <ref>`, or `AMB <ref> <matches>`.

**RO Annotation:** Read-only.

## lint_scene_refs(path=None, snippet=None)

**Purpose:** Linter for scene references embedded in DSL scripts or batch commands.

**path:** Project-relative path to `.playtest` file.

**snippet:** Inline DSL or batch commands (mutually exclusive with `path`).

**Checks:** Unresolved aliases, embedded alias paths, missing scene objects, ambiguous GameObject names.

**Returns:** `"OK: no issues"` or severity-tagged issues `ERROR`/`WARN` with source, line and token.

**RO Annotation:** Read-only.

## run_tests_wait(mode="EditMode", filter="", timeout=900.0, poll_interval=5.0, request_id=None)

**Purpose:** Preferred consumer-project NUnit runner. Preserves one durable
request/run identity, resolves an uncertain start, and polls the exact
`get_test_run(run_id)` snapshot until reconciliation or an observational timeout.
Unity Biome MCP repository/disposable-worker runs use `run_unity_tests.py`.

**mode:** `"EditMode"` or `"PlayMode"`.

**filter:** Pipe-separated test class names.

**timeout:** Max wait in seconds (default 900). Timeout is nonterminal and does
not change the Unity run lifecycle.

**poll_interval:** Seconds between polls (default 5).

**request_id:** Optional caller-supplied durable request identity. Omission
generates one. A retry or recovery continuation for the same logical run must
reuse the original value.

**Returns:** Final test result string, `TIMEOUT|request_id=…|run_id=…|snapshot=…` (resume with `get_test_run(run_id)`), or `BLOCKED: <reason>`.

**RW Annotation:** Mutating and non-idempotent. Reuse the original `request_id`
to recover an uncertain dispatch; do not start a replacement run.

## mark_console(label="")

**Purpose:** Create a timestamp watermark. Pure Python — no TCP call. Returns `mark_id` string encoding `time.time()`.

Pass the returned `mark_id` to `get_console_logs_since()` to retrieve only logs produced after this point.

**Returns:** `mark:<timestamp>:e<epoch>` with an optional label suffix. Consumers
must treat the value as opaque and pass it back unchanged.

**RO Annotation:** Read-only.

## get_console_logs_since(mark_id, level=None, count=500, keyword=None, count_only=False)

**Purpose:** Console entries produced after a watermark created by `mark_console()`.

**mark_id:** String from `mark_console()`.

**level:** Optional filter, e.g. `"error,exception,assert"`.

**count:** Max entries to return (default 500).

**keyword:** Case-insensitive substring filter.

**count_only:** Return the match count instead of entries.

**Returns:** Same format as `get_console_logs()` but scoped to the time window after the mark.

**RO Annotation:** Read-only.

## verify_after_change(changed_files="", test_filter="", run_tests_mode="", playtests="", mark_id="", timeout=300.0, auto_play=False, restart_between=False, suite_timeout=300.0, report_format="text")

**Purpose:** Single call verification pipeline after any code or scene change. Additive gates — only the ones you enable run.

**Gates (always):**
1. `await_compile` — observe an already-triggered compilation until it finishes
2. `get_compile_errors` — confirm zero errors
3. `validate_references` — check visible active-scene roots through depth 3 and the first 100 elements per array. Pass `report_format="json"` to read compilation state, reference counts and gate outcomes.

**Gates (optional):**
4. Console after `mark_id` — if `mark_id` provided. Any error, exception or assert fails it, and so does a doubt: a warning about lost entries, or an error from the half second before the mark
5. `run_tests_wait mode filter` — if `run_tests_mode` provided
6. `run_playtest_suite(pattern=playtests)` — if `playtests` provided

`changed_files` is currently accepted for API compatibility but is not used to
select gates. The suite receives `auto_play` and `restart_between` independently.
Use `auto_play=True` to enter Play Mode before the first file. Add
`restart_between=True` to reset an already-running session before that file and
restart Play Mode between later files. Without `auto_play`, `restart_between`
does not enter Play Mode before the first file. `suite_timeout` is the suite
deadline in seconds. The playtest gate passes only for a valid `SUITE: X/X passed (...)` first line with
`X > 0` and no failure marker. Empty, malformed, partial, or transition-failed
suites fail closed.

**Console filtering (v1.15.0):** The gate automatically filters synthetic console lines that report dropped-message counts, preventing stale counts from the prior session from failing the gate. Real error/warning/log entries are not filtered.

**Returns:** Text success starts with `PASS(n/6):` and names the passed gates.
Unrequested optional gates are listed under `SKIPPED:`. A failure identifies
its gate and any skipped downstream gates. With `report_format="json"`, the
result contains compilation and reference observations, `passed`, and `summary`.
JSON mode can still collect reference evidence after a compile failure without
changing the failed verdict. It raises a tool error if reference evidence cannot
be read.

**RW Annotation:** Mutating (runs tests/playtests may alter state).

## mcp_status()

See [`connection-tools.md`](connection-tools.md#mcp_status).

## scene_change_plan(goal, targets="", dry_run=False)

**Purpose:** Pre-flight before a batch of scene mutations: rejects Play Mode, checks compile errors, resolves target refs and takes a checkpoint. Returns a `plan_id` valid for 600s.

**goal:** Human-readable intent string (stored in plan).

**targets:** Comma-separated `$alias`/`/path`/`t:Type` tokens to pre-resolve. Returns `FAIL` immediately if any miss.

**dry_run:** Run the checks only: no checkpoint and no plan.

**Returns:** `plan_id=<id>\ngoal=...\ncompile=clean\nconsole_errors=0` or `"FAIL: ..."`. The console is not read at this stage: `console_errors=0` is fixed text.

**RW Annotation:** Mutating (takes checkpoint).

## apply_scene_change(plan_id, commands, verify=True, save=True)

**Purpose:** Execute a planned batch of scene mutations with built-in post-verification and optional save.

**plan_id:** String from `scene_change_plan()`. Expires after 600s.

**commands:** Newline-delimited batch DSL. This stronger transaction accepts
only the scene commands with source-backed Unity Undo coverage:
`attach_uitk`, `auto_wire`, `autofit_collider`, `create_node`, `create_ui`,
`delete_node`, `manage_component`, `rename_node`, `set_active`,
`reparent_node`, `set_component_property`, `set_property_delta`, `set_rect`,
`set_sibling_index`, `unwire_event`, and `wire_event`. Empty input and every
other command are rejected before the batch is sent to Unity. Use `execute_batch`
directly for operations outside this allowlist and account for their own
partial or external side effects.

**verify:** If True, runs `validate_references` + console error check after mutations.

**save:** If True, saves the scene after mutations.

The batch is invoked with `atomic=true` and `on_error=stop`. Atomicity covers
changes recorded through Unity Undo; external side effects and handlers that do
not record Undo are not rolled back. The implementation reports the observed
batch state as `APPLIED`, `FAILED`, or `ROLLED_BACK` and does not infer rollback
from a generic error string.

When `verify=True`, reference validation must return a recognized zero-broken
summary and the console error query must be empty before save. Exceptions and
unrecognized verification responses fail closed. Save is followed by a
dirty-state readback and may report `saved=PARTIAL dirty=true` or
`saved=true dirty=unknown`; neither is equivalent to a confirmed clean save.

**RW Annotation:** Mutating.

## Common Patterns

| Pattern | Tool | Why |
|---------|------|-----|
| Set runtime field in a playtest | DSL `SET` | Explicit Play Mode write |
| Wait for event | wait_until | Avoids sleep; true blocking |
| Multi-field snapshot | query_state | Batch; one TCP call instead of N |
| Move + validate state | test_step | Sequential before/after with console read |
| Ad-hoc script | run_playtest(script=...) | DSL readable; compression saves tokens |
| Saved script | run_playtest(path="Playtests/x.playtest") | C# reads the file directly |
| Single file explicit | run_playtest(path="Playtests/x.playtest") | Same execution path |
| Multi-phase fail-fast | run_playtest(abort_on_fail=True) | Stop Play Mode after any failed step or automatic console failure; skip all remaining phases |
| Suite of files | run_playtest_suite(pattern="Playtests/*.playtest") | One call; compact pass/fail matrix |
| Lint before run | lint_playtest_suite(pattern="Playtests/*.playtest") | Catch errors without entering Play Mode |
| Compound wait | WAIT_UNTIL … AND/OR … | Single poll for multi-condition gate |
| Delta wait | WAIT_CAPTURED label DECREASED TIMEOUT 5 | Poll captured baseline vs live value |
| Dwell patrol sweep | SWEEP_PATH /Player DWELL 1.0 | Move+wait at each waypoint |
| Repeat invoke | INVOKE_REPEAT 3 /P PC Heal | N identical calls, one step sequence |
| Preflight check | lint_playtest(path="Playtests/x.playtest") | Catch unresolved $sigil before Play |
| Sync .defs → .asset | sync_playtest_aliases_from_defs(...) | Bidirectional alias sync |
| Failure root cause | run_playtest(path="...", snapshot_on_failure=True) | Recent console errors at each FAIL |
| Log-window slice | mark_console() → ... mutations ... → get_console_logs_since(mark_id) | Only see errors from this change |
| Post-change gate | verify_after_change(run_tests_mode="EditMode") | After `sync_compilation`, combine compile evidence with tests |
| Safe scene edit | scene_change_plan → apply_scene_change | Pre-flight + checkpoint + post-verify |
| Ref preflight | resolve_scene_refs("$player,$enemy") | Confirm all targets exist before batch |
| NUnit sync | run_tests_wait(mode="EditMode", filter="MyTest") | No manual poll loop |

## Errors & Recovery

| Error | Cause | Fix |
|-------|-------|-----|
| "not in Play Mode" | Tool called outside Play | Start Play Mode with `editor(action="play")` |
| "timeout waiting for X" | wait_until deadline exceeded | Increase timeout; check game logic |
| "blocked" | move_to collision | Choose different destination or clear obstacles |
| Sampling summary unavailable | Optional summarization failed | Read the locally compressed report or split the test |
| "reflection error: method not found" | Typo in method name | Verify via get_component inspect |

## Verification Gates

After each operation:
1. runtime write → `query_state` or a DSL assertion
2. `move_to` → `get_spatial_context` (confirm position)
3. `invoke_method` → `query_state` (confirm side effect)
4. `run_playtest` → inspect the terminal report for failures

---

**Related:** `AI/batch.md` (batch DSL), `AI/playtest-dsl.md` (complete DSL
contract), `AI/testing.md` (repository evidence), and
`unity-plugin/ClientSkills/skills/unity-testing-verification/SKILL.md`
(consumer-agent workflow).
