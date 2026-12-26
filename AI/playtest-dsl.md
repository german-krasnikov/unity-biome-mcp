# Playtest DSL Reference

Run Play Mode scenarios (or Edit Mode scripts marked `# @needs editmode`) with step-by-step assertions. Parser phases: header scan → INCLUDE → MACRO and COMMENT → FOR and CALL expansion → VAL substitution → line parsing (VAR, SETUP, TEARDOWN, steps).

## Public Contract: One Verdict

`run_playtest` returns normally only for a passing run; every other outcome raises `ToolError` with the full report (a `fresh=True` readiness timeout instead returns a `PLAYTEST: 0/1 ERROR…` string).
`run_playtest_suite` does not raise for failed files: it returns a matrix.
Report formats and classification: [runtime-playtest.md](runtime-playtest.md#outcome-classification).
Some failures do not change the verdict: see [Verification Rules](#verification-rules).

## Path Syntax

Paths identify GameObjects in the hierarchy. Standard form: `/RootName/ChildName/GrandchildName` or `SceneName:/RootName/Child`. Paths support special characters in GameObject names through escaping.

### Backslash Escaping

Use backslash to escape literal `/` or `\` characters in GameObject names:

- `\/` = literal `/` in a name
- `\\` = literal `\` in a name

**Example:** A GameObject named `Day/Night` (slash in name):
```
# the slash in the name is escaped
ASSERT /Day\/Night|Health|hp > 0
CLICK /Day\/Night
```

**Round-trip guarantee:** `ComponentSerializer.GetPath(go)` always generates a path that `FindObject` can resolve back to the original object, preserving special characters.

**Partial paths:** if the exact path does not exist, objects are matched by last name (ignoring case), then by the end of their full path. Only the first five same-named objects are considered. One match is used, several are an error. Scene-qualified paths do not fall back.

### Bracket Protection

Square brackets protect content from path splitting. Use brackets when a GameObject name already contains `/` and escaping is inconvenient:

```
# one path segment, the slash is literal
ASSERT /[Zone A/Zone B]|Comp|field == value
# a child of "Zone A/Zone B"
ASSERT /[Zone A/Zone B]/Child|Comp|field == value
```

Brackets are nested-depth aware: `[[nested]]` is valid (inner brackets are data, not delimiters).

A path with a space must be quoted in verbs that take the path as one token (`INVOKE`, `SET`, `CLICK`, `TELEPORT` and others).

### Multi-Scene Paths

Qualify a path with a scene name using the colon operator:

```
SceneName:/RootObj/Child           # path in a specific scene
SceneName:/RootObj|Component|field # works with component paths too
```

The path is split at every `/` that is not escaped or inside brackets.

### Component Tokens (UIDocument, PanelRenderer, UI)

When accessing UI element properties, the component token identifies the host:

```text
ASSERT /UIRoot|UIDocument|element|text == "Label"       # explicit UIDocument
ASSERT /UIRoot|PanelRenderer|element|text == "Label"    # PanelRenderer (Unity 6.5+)
ASSERT /UIRoot|UI|element|text == "Label"               # generic UI (normalized to UIDocument)
```

All three forms `|UIDocument|`, `|PanelRenderer|`, and `|UI|` resolve to the
same internal representation at parse time. This allows playtest scripts to
reference UI hosts compatibly across Unity versions:

- Unity 6.0–6.4 use only `UIDocument`; `|PanelRenderer|` and `|UI|` are normalized to `|UIDocument|`
- Unity 6.5+ may have either component; the parser accepts all three forms and selects the correct host at runtime

### Parser Internals

- **SplitTokens**: Bracket/quote-aware tokenizer. Ignores spaces inside:
  - Double quotes: `"text with spaces"`
  - Square brackets: `[content/with/slashes]`
  - Backslash escapes: `\"` and `\[` inside quotes; `\/` and `\\` in paths
- **Line reader**: the generated grammar (`dsl/constructs/playtest.construct`) reads each line and `StepBuilder` builds the step. An empty operator is boolean shorthand (`ASSERT $flag` means `ASSERT $flag == True`). `SET_ACTIVE` and `SET` accept `true`, `false`, `1`, `0` as booleans; `ASSERT` compares text without case, so write `True` or `False`.
- **UI host tokens**: `|PanelRenderer|` and `|UI|` mean `|UIDocument|` in `CLICK`, `TAP`, `FILL` and `FOCUS` paths and in queries.

## Setup and Teardown Blocks

### SETUP

Declare a block of steps that run before the main test steps. Without global
abort, a failed SETUP step skips the remaining SETUP and all main steps, then
runs TEARDOWN if present.

```
SETUP
  TELEPORT /Player 0,0,0
  ASSERT /Player|Health|hp == 100
SETUP_END

# main steps
ASSERT /Player|Score|value > 0
```

**Syntax:** `SETUP` → steps → `SETUP_END` (no other tokens required)

With `ABORT_ON_FAIL`, the same failure stops Play Mode and finishes immediately;
pending TEARDOWN does not run.

---

### TEARDOWN

Declare a cleanup block that runs after normal main completion or after a
non-global SETUP failure. Useful for reverting test state or capturing final
diagnostics.

```
TEARDOWN
  LOG Test finished
  ASSERT_CONSOLE_CLEAN
TEARDOWN_END
```

**Syntax:** `TEARDOWN` → steps → `TEARDOWN_END`

Without global abort, TEARDOWN continues through its steps even when an ordinary
main or TEARDOWN step fails. Global abort stops immediately after any failed
step or automatic console failure, so remaining TEARDOWN steps are skipped.

---

## Run Rules

- One run at a time; a second one returns `Playtest already running`.
- The run `timeout` is a global deadline; when it expires the report ends with `ABORTED`.
- `TIMESCALE` uses `PlaytestConfig.timeScaleClass` and `timeScaleProperty` when set, otherwise `Time.timeScale`. The scale returns to 1 when the run ends.

**Edit Mode** (`# @needs editmode`):

- The run is refused while a loaded scene has unsaved changes.
- `MOVE`, `MOVE_PATH`, `SWEEP_PATH`, `SIMULATE`, `CAPTURE_FRAMES` and `TIMESCALE` are rejected at parse time.
- Scene changes stay after a successful run. The run's Undo group is reverted only when it aborts (global fail-fast, global timeout, unhandled exception); `INVOKE` side effects are not Undo-recorded.

---

## Step Types (Alphabetical)

The grammar of each verb, printed from `dsl/constructs/playtest.construct` by `scripts/dsl.sh generate` (the table is never edited by hand). `<name>` is one token, `<name...>` the text up to the next word of the line, `<name:A|B>` one of the words, `[...]` is optional. `MACRO`, `CALL`, `FOR` and `COMMENT` are phases of the parser that run before a line is read, so they are not in it.

<!-- biome:begin verbs -->
| Verb | Syntax |
|---|---|
| ABORT_ON_FAIL | `ABORT_ON_FAIL` |
| ASSERT | `ASSERT <query...> <op> <value...> [TIMEOUT <timeout>] [AS <label...> [TIMEOUT <timeout2>]]` |
| ASSERT | `ASSERT <flag>` |
| ASSERT_BATCH | `ASSERT_BATCH`, then lines `ASSERT <query...> <op> <value...>`, then `END` |
| ASSERT_CAPTURED | `ASSERT_CAPTURED <label> <mode:INCREASED\|DECREASED\|UNCHANGED\|INCREASED_BY\|DECREASED_BY> [<subop> <value>]` |
| ASSERT_CHANGED | `ASSERT_CHANGED <label>` |
| ASSERT_CONSERVED | `ASSERT_CONSERVED [SUM] <terms...> [== <expected>] OVER <over>` |
| ASSERT_CONSOLE_CLEAN | `ASSERT_CONSOLE_CLEAN [IGNORE <patterns...>]` |
| ASSERT_CTA | `ASSERT_CTA [<state:VISIBLE\|CLICKABLE>]` |
| ASSERT_FRAMES_DIFFER | `ASSERT_FRAMES_DIFFER <label>` |
| ASSERT_FRAMES_STATIC | `ASSERT_FRAMES_STATIC <label>` |
| ASSERT_MAX | `ASSERT_MAX <name> <op> <value>` |
| ASSERT_MIN | `ASSERT_MIN <name> <op> <value>` |
| ASSERT_NEAR | `ASSERT_NEAR <path1> <path2> <threshold>` |
| ASSERT_ONE_ACTIVE | `ASSERT_ONE_ACTIVE <path1> <path2> [<more...>]` |
| CAPTURE | `CAPTURE <label> <query...>` |
| CAPTURE_FRAMES | `CAPTURE_FRAMES <count> INTERVAL <interval> [CAMERA <camera>] [MODE <mode:strip\|list\|Strip\|List\|STRIP\|LIST>] [LABEL <label>]` |
| CAPTURE_MAX | `CAPTURE_MAX <name> <query> [OVER <over>]` |
| CAPTURE_MIN | `CAPTURE_MIN <name> <query> [OVER <over>]` |
| CLICK | `CLICK <path> [WAIT <wait>]` |
| COMPLETE_PURCHASE | `COMPLETE_PURCHASE <path> [EXPECT]` |
| DESC | `DESC [<label...>]` |
| EXPECT_FAIL | `EXPECT_FAIL` |
| FILL | `FILL <path> [<value...>]` |
| FOCUS | `FOCUS <path>` |
| INCLUDE | `INCLUDE <file...>` |
| INVARIANT | `INVARIANT <query...> <op> <value...>` |
| INVOKE | `INVOKE <path> <component> <method> [<args...>]` |
| INVOKE_REPEAT | `INVOKE_REPEAT <count> <path> <component> <method> [<args...>]` |
| LOG | `LOG [<message...>]` |
| MCP | `MCP <command> [<args...>] INTO <var>` |
| MCP | `MCP <command> [<args...>]` |
| MONITOR | `MONITOR [<query>]` |
| MOVE | `MOVE [<path>] TO <to> [<offset...>]` |
| MOVE_PATH | `MOVE_PATH <path...> [TIMEOUT <timeout>]` |
| PATH_PREFIX | `PATH_PREFIX <prefix...>` |
| SECTION | `SECTION [<name...>]` |
| SET | `SET <path> <component> <field> <value>` |
| SETUP | `SETUP` |
| SETUP_END | `SETUP_END` |
| SET_ACTIVE | `SET_ACTIVE <path> <active:true\|false\|True\|False\|TRUE\|FALSE\|1\|0>` |
| SET_DEFAULT_TIMEOUT | `SET_DEFAULT_TIMEOUT <seconds>` |
| SIMULATE | `SIMULATE <name> [DURATION <duration>] [TIMESCALE <timescale>] [TARGET <target>] [FREQUENCY <frequency>]` |
| SNAPSHOT | `SNAPSHOT [<queries...>]` |
| SWEEP_PATH | `SWEEP_PATH <path> DWELL <dwell>` |
| TAP | `TAP <path> [WAIT <wait>]` |
| TEARDOWN | `TEARDOWN` |
| TEARDOWN_END | `TEARDOWN_END` |
| TELEPORT | `TELEPORT <path> <to> [<offset...>]` |
| TIMESCALE | `TIMESCALE <scale>` |
| TRACE_FLOW | `TRACE_FLOW FROM <from> TO <to> FIELD <field> [TIMEOUT <timeout>]` |
| VAL | `VAL <name> <value...>` |
| VAR | `VAR <name> <query>` |
| WAIT | `WAIT <seconds>` |
| WAIT_CAPTURED | `WAIT_CAPTURED <label> <mode:INCREASED\|DECREASED\|UNCHANGED\|INCREASED_BY\|DECREASED_BY> [<subop> <value>] [TIMEOUT <timeout>] [OVER <over> [TIMEOUT <timeout2>]]` |
| WAIT_STABLE | `WAIT_STABLE <query> DELTA <delta> OVER <over> [TIMEOUT <timeout>]` |
| WAIT_UNTIL | `WAIT_UNTIL <q1...> <op1> <v1...> [AND <q2...> <op2> <v2...>] [AND <q3...> <op3> <v3...>] [OR <q4...> <op4> <v4...>] [OR <q5...> <op5> <v5...>] [TIMEOUT <timeout>] [ABORT]` |
| WAIT_UNTIL | `WAIT_UNTIL <flag>` |
<!-- biome:end verbs -->

### ALIAS (removed — use VAL)

**ALIAS was removed from the parser in v0.92.x.** The parser rejects the line with `PT_UNKNOWN_KEYWORD`. `PlaytestLinter` emits **ERROR** (not just WARN) when ALIAS is detected. Migrate to `VAL $name value`.

```
# Old (BROKEN — parser no longer handles ALIAS):
ALIAS player_start 100,50,0
MOVE player TO player_start

# Correct:
VAL $player_start 100,50,0
MOVE player TO $player_start
```

---

### ABORT_ON_FAIL

Global directive — after any failed step or automatic console failure, stop Play
Mode and finish immediately. All remaining SETUP, main, and TEARDOWN steps are
skipped.

```
ABORT_ON_FAIL
WAIT_UNTIL /Player|HP|value > 0 TIMEOUT 3
ASSERT /Player|HP|value == 100
```

Must appear as its own line anywhere in the script. Does not emit a step.

**Syntax:** `ABORT_ON_FAIL`

The per-step `ABORT` token is narrower: it stops Play Mode only when that
particular `WAIT_UNTIL` times out. It does not enable the global policy for other
failures.

```
WAIT_UNTIL /Enemy|AI|IsDead == true TIMEOUT 10 ABORT
```

---

### ASSERT

Test single property value with comparison operator.

```
ASSERT /Player|Health|hp == 100
ASSERT /Player|Score|value > 50
ASSERT /Enemy|Status|name != active
ASSERT /Player|HP|value > 0 AS "player must be alive"
```

**Syntax:** `ASSERT path|component|field op value [TIMEOUT n] [AS "description"]`\
**Operators (numeric):** `==`, `!=`, `>`, `<`, `>=`, `<=`\
**Operators (string):** `==` (case-insensitive), `!=`, `contains` (substring match)\
**Float equality:** `==` uses 0.001f tolerance — no `~=` operator exists\
**AS suffix:** label appended to the result line in `[brackets]` (not when `TIMEOUT` is used)\
**Timeout:** none by default, the value is checked once. `TIMEOUT n` retries until true or n seconds pass.

**Bool sugar (single-token form):** omit op and value when the field is boolean:

```
# same as ASSERT $isAlive == True
ASSERT $isAlive
# same as ASSERT $isAlive == False
ASSERT !$isAlive
# every listed $sigil must equal True
ASSERT ($hp,$mana)
# every listed $sigil must equal False
ASSERT !($hp,$mana)
```

- The token is a `$sigil` or a `/path|component|field` query, optionally with `!`
- Group form `($a,$b,...)` expands to an `ASSERT_BATCH` with `op=="==" value=="True"`
- Standard 3-token form unchanged when operator is present

---

### ASSERT_BATCH...END

Multiple assertions in one step. Every line is evaluated; the step fails if any line fails.

```
ASSERT_BATCH
  ASSERT /Player|Health|hp == 100
  ASSERT /Enemy|Health|hp > 0
  ASSERT /Game|Score|value != -1
END
```

**Syntax:**
```
ASSERT_BATCH
  ASSERT query op value
  ASSERT query op value
  ...
END
```

---

### ASSERT_NEAR

Check distance between two GameObjects ≤ threshold (meters).

```
ASSERT_NEAR Player Enemy 5.0
```

**Syntax:** `ASSERT_NEAR path1 path2 distance_threshold`\
**Output:** `(dist=X.XX)` actual distance in result

---

### ASSERT_CTA

Verify Call-To-Action state (VISIBLE or CLICKABLE).

```
ASSERT_CTA VISIBLE
ASSERT_CTA CLICKABLE
```

**Syntax:** `ASSERT_CTA VISIBLE | ASSERT_CTA CLICKABLE`\
**Default:** `VISIBLE` if mode omitted\
**Target:** `PlaytestConfig.ctaPath`, else the object tagged `CTA`, else the first object whose name starts with `CTA`. `VISIBLE` means active in the hierarchy; `CLICKABLE` also requires an interactable `Button` when there is one.

---

### ASSERT_CONSERVED

Check that a sum of quantities stays the same.

```
ASSERT_CONSERVED SUM /Player|Wallet|Gold + /Shop|Wallet|Gold OVER 5
```

**Syntax:** `ASSERT_CONSERVED [SUM] q1 + q2 [+ q3...] [== CONSTANT|number] OVER seconds`

The sum is taken when the step runs (or is the number you give), then compared after `OVER` seconds and on every later update. The step itself counts as passed. Violations are printed under the report and do not fail the run.

---

### ASSERT_CAPTURED

Compare the current value with a captured one.

```
CAPTURE gold_before /Player|Wallet|Gold
INVOKE /Store StoreFront BuyItem sword
ASSERT_CAPTURED gold_before DECREASED
ASSERT_CAPTURED gold_before DECREASED_BY == 50
```

**Syntax:** `ASSERT_CAPTURED label MODE [subOp value]`\
**MODE:** `INCREASED`, `DECREASED`, `UNCHANGED`, `INCREASED_BY`, `DECREASED_BY`. The `*_BY` modes need `subOp value`.\
Numeric values only (text reads as 0). Use `ASSERT_CHANGED` for text.

---

### ASSERT_CHANGED

Verify that a previously captured value has changed. String comparison is case-insensitive.

```
CAPTURE status_before /NPC|Status|name
INVOKE /NPC Status Advance
ASSERT_CHANGED status_before
```

**Syntax:** `ASSERT_CHANGED label`

---

### ASSERT_CONSOLE_CLEAN

Fail on errors, exceptions and failed asserts that were logged during the playtest.

```
ASSERT_CONSOLE_CLEAN
ASSERT_CONSOLE_CLEAN IGNORE "NullReferenceException,deprecation_warning"
```

**Syntax:** `ASSERT_CONSOLE_CLEAN [IGNORE "pattern1,pattern2"]`\
**Scope:** the last 20 problems since the playtest started. The first playtest after Play Mode was entered also covers entering it (`Awake`, `Start`)\
**Filters out:** comma-separated substring patterns (trimmed, quotes stripped)\
Problems logged while another step runs are also reported as `CONSOLE_ERR`; `IGNORE` does not filter those.

---

### ASSERT_FRAMES_DIFFER / ASSERT_FRAMES_STATIC

Check a frame set captured by `CAPTURE_FRAMES`. A frame assertion requires at least two captured frames.

```
CAPTURE_FRAMES 4 INTERVAL 0.25 LABEL movement
ASSERT_FRAMES_DIFFER movement

CAPTURE_FRAMES 3 INTERVAL 0.2 LABEL idle
ASSERT_FRAMES_STATIC idle
```

**Syntax:** `ASSERT_FRAMES_DIFFER label` or `ASSERT_FRAMES_STATIC label`

---

### ASSERT_ONE_ACTIVE

Verify that exactly one GameObject in a list is active in the hierarchy (inclusive of parent state).

```
ASSERT_ONE_ACTIVE /Cam_Intro /Cam_Menu /Cam_Game
```

**Syntax:** `ASSERT_ONE_ACTIVE path1 path2 [path3 ...]`

At least two paths are required. Missing objects count as inactive. Uses `GameObject.activeInHierarchy`, which returns true only if the object and all its parents are active; it differs from `activeSelf` (object's own state, ignoring parents).

---

### CAPTURE

Snapshot current value for later comparison.

```
CAPTURE health_before /Player|Health|currentHealth
SET Player Health currentHealth 50
ASSERT_CAPTURED health_before DECREASED
```

**Syntax:** `CAPTURE label query`\
**label:** key used later in `ASSERT_CAPTURED`, `ASSERT_CHANGED` and `WAIT_CAPTURED`\
**query:** `path|Component|field` expression evaluated at capture time

---

### CAPTURE_FRAMES

Capture a timed frame sequence for motion or stability assertions.

```
CAPTURE_FRAMES 4 INTERVAL 0.25
CAPTURE_FRAMES 3 INTERVAL 0.5 CAMERA Main MODE list LABEL run1
```

**Syntax:** `CAPTURE_FRAMES count INTERVAL seconds [CAMERA name] [MODE strip|list] [LABEL name]`

- `count` must be at least 2.
- Default camera is `game`.
- Default mode is `strip`; `list` returns individual frame paths.
- When `LABEL` is omitted, the runner assigns a step-based label.

Use the label with `ASSERT_FRAMES_DIFFER` or `ASSERT_FRAMES_STATIC`.

---

### CAPTURE_MIN / CAPTURE_MAX and ASSERT_MIN / ASSERT_MAX

Track the lowest or highest value of a numeric field from this step on, then assert on it.

```
CAPTURE_MIN lowest_hp /Player|Health|hp
WAIT 5
ASSERT_MIN lowest_hp > 0
```

**Syntax:** `CAPTURE_MIN name query`, `CAPTURE_MAX name query`, `ASSERT_MIN name op value`, `ASSERT_MAX name op value`

Write the name without `$`. The value is sampled on every editor update; a query that cannot be read aborts the run. The grammar accepts `OVER n` on the capture, but the runner ignores it.

---

### COMPLETE_PURCHASE

Parse-time expansion: invoke `PlacementPurchase.CompletePurchase()` then wait for all expected conditions.

```
COMPLETE_PURCHASE /Store/Item EXPECT
  /Store|PlacementPurchase|IsPurchased
  /Player|Currency|HasCoins
TIMEOUT 5
```

**Syntax:**
```
COMPLETE_PURCHASE <path> EXPECT
  query1
  query2,...
TIMEOUT n
```

- Expands to one `Invoke` step + one `WaitUntil` (AND of all EXPECT queries, each `== True`)
- EXPECT lines may be comma-separated; multiple EXPECT lines are merged
- `TIMEOUT` line (optional) sets the WaitUntil timeout; default 5s
- `component = "PlacementPurchase"`, `method = "CompletePurchase"` are hard-coded

---

### CLICK / TAP

Simulate a click on a UI element or world object. `TAP` is a synonym for `CLICK`.

```
CLICK /UI/StartButton
CLICK /WorldObject/Button WAIT 0.5
TAP /UI/ResumeButton
```

**Syntax:** `CLICK path [WAIT delay]` or `TAP path [WAIT delay]`\
**WAIT:** optional post-click delay in seconds before next step\
**Priority:** tries `Button.onClick.Invoke()` first; falls back to `ExecuteEvents` with `IPointerClickHandler`\
**ERR:** object not found, object inactive, or `Button.interactable == false`\
**FAIL:** object has neither `Button` nor `IPointerClickHandler`\
**UI Toolkit:** `CLICK /obj|UIDocument|element`

---

### FILL / FOCUS

Type into, or focus, a UI Toolkit element.

```
FILL /UIRoot|UIDocument|username "Ada"
FOCUS /UIRoot|UIDocument|username
```

**Syntax:** `FILL path|UIDocument|element [value]`, `FOCUS path|UIDocument|element`

Only the UI Toolkit form is supported. `FILL` needs a text field.

---

### DESC

Label the next emitted step in the report. Does not emit a step itself. Complements `AS` on ASSERT when you want to label non-ASSERT steps.

```
DESC "move player to start position"
TELEPORT Player 0,0,0
DESC "check health after spawn"
ASSERT /Player|Health|current == 100
```

**Syntax:** `DESC "label text"`\
**Scope:** applies to the immediately following step only; label is cleared after use

---

### EXPECT_FAIL

Invert the result of the next step.

```
EXPECT_FAIL
ASSERT /Player|Health|hp < 0
```

**Syntax:** `EXPECT_FAIL` on its own line before any step.

A failure counts as a pass and a pass as a failure. Console errors still count as failures.

---

### INCLUDE

Load a `.defs` file from `Assets/PlaytestDefs/` and inline its content at parse time (Phase -1, before MACROs).

```
INCLUDE aliases.defs
INCLUDE shared/combat.defs
```

**Syntax:** `INCLUDE filename`

**Constraints:** filename may not contain `..` or be rooted (path traversal rejected). Resolved against `Assets/PlaytestDefs/` only. Max recursion depth 5.

**Typical content:** `VAL` lines, reusable across multiple scripts.

---

### INVARIANT

Check a condition on every editor update, from this step to the end of the run.

```
INVARIANT /Player|Health|hp > 0
MOVE Player TO 100,0,0
```

**Syntax:** `INVARIANT query op value`

Violations are printed under the report. They do not fail the run.

---

### INVOKE

Call a method on a component by reflection.

```
INVOKE /Player PlayerController Launch 10,0,0
INVOKE /Enemy HealthComponent TakeDamage 25
# no arguments
INVOKE /Player PlayerController Heal
```

**Syntax:** `INVOKE path component method [args]`\
**path:** GameObject path (token 1)\
**component:** component type name (token 2)\
**method:** method name (token 3)\
**args:** comma-separated values (a `Vector3` takes three)\
**Returns:** the method result (`void` if none). An exception or a missing component or method marks the step `ERR`.

**Overloads:** chosen by the number of value slots. Zero or several matches is an error (for example `Rigidbody.AddForce` with three values). Trailing optional parameters may be omitted only when the method is not overloaded.

---

### SET_ACTIVE

Set a GameObject's active state in the hierarchy.

```
SET_ACTIVE /Player true
SET_ACTIVE /Boss false
```

**Syntax:** `SET_ACTIVE path active_state`\
**path:** GameObject path\
**active_state:** `true`, `false`, `1` or `0`\
**Returns:** "PASS" if state was set, "ERR" if path not found

**Difference from MOVE/INVOKE:** SET_ACTIVE is a first-class DSL command optimized for readability in play-mode test scripts. Equivalent to reflection: `SetActive(bool)`.

---

### INVOKE_REPEAT

Parse-time expansion: call the same method N times, then optionally wait for a condition.

```
INVOKE_REPEAT 3 /Player PlayerController TakeDamage 10
EXPECT /Player|PlayerController|Health < 70 TIMEOUT 5
```

**Syntax:**
```
INVOKE_REPEAT <count> <path> <component> <method> [args]
[EXPECT <query> <op> <value> [TIMEOUT n]]
```

- Expands to `count` Invoke steps with identical arguments
- EXPECT line (optional) emits a single `WaitUntil` after the last Invoke
- EXPECT line must immediately follow (blank/comment lines skipped); stops at first non-EXPECT non-blank line
- Label (preceding `DESC`) is applied to the first Invoke step only

---

### LOG

Print message to results.

```
LOG Starting combat test
INVOKE /Enemy EnemyAI Attack
LOG Combat finished
```

**Syntax:** `LOG message_text`

A passing run with no `SECTION` or `SNAPSHOT` returns only the header line, so its `LOG` lines are not shown.

---

### MCP

Execute an MCP command through the CommandRouter. In Play Mode, scene-editing commands are rejected as they are outside a playtest (`Play mode active`), so this example runs in Edit Mode.

```
# @needs editmode
MCP create_node name=cube_$RUN_ID primitive=Cube
MCP set_component_property path=/cube_$RUN_ID component=Transform prop=position value=1,2,3
ASSERT /cube_$RUN_ID|Transform|localPosition.x == 1
MCP get_scene_tree depth=2 INTO $tree
ASSERT $tree contains cube_$RUN_ID
MCP delete_node path=/cube_$RUN_ID
```

**Syntax:** `MCP <cmd> param1=value1 [param2=value2 ...] [INTO $varname]`

**Parameters:** `key=value` pairs, no spaces around `=`. Values `true`, `false`, `null`, numbers and `[...]` / `{...}` are sent as JSON; quote a value with spaces. Commands and parameters are listed in the [tool catalog](../docs/tools/index.md).

**INTO clause (optional):** keeps the response for a later `ASSERT $varname ...` without `TIMEOUT`. It works in an inline `script=` only: a file run with `path=` rejects the unknown `$varname`.

**System variable `$RUN_ID`:** 8 hex characters, unique per run. Use it in object names to avoid collisions.

**Restrictions:**

- Denied: `await_compile`, `batch`, `build`, `execute_code`, `package`, `run_playtest`, `run_tests`, `smart_build`, `source_patch_write`, `sync_compilation`, `editor` with `action=play|stop|pause|unpause`, and retired command names (the error names the replacement).
- In `# @needs editmode` scripts, runtime-only commands are rejected.

**Receipts:** `run_playtest(format="json")` returns one entry per step with `index`, `type`, `ok`, `ms`, `source_file`, `source_line`, `raw_passed`, `expected_fail`, `console_errored`. Successful command output is normally not in the receipt: `text_report` is the filtered text report, without passing step lines. Check a reply with `INTO $var` and `ASSERT`. The same JSON is saved at `PlaytestReceiptStore.ReceiptPath(runId)`.

---

### MACRO / CALL

Define reusable command blocks with positional parameters. Macros are collected first, then expanded in place at each `CALL`. Nesting up to 10 levels. Cannot nest MACRO definitions.

```
MACRO check_health $path $expected
  ASSERT $path|HealthComponent|CurrentHealth == $expected
END_MACRO

CALL check_health /Player 100
CALL check_health /Enemy 50
```

**Define syntax:** `MACRO name $param1 $param2 ... ` → body lines → `END_MACRO`\
**Call syntax:** `CALL name arg1 arg2 ...`\
**Parameters:** names declared on the `MACRO` line, replaced as whole words in the body\
**Forward references:** CALL may appear before MACRO definition in the script

---

### FOR / COMMENT

Repeat lines at parse time, or disable a block.

```
FOR $i IN 0..3
  LOG item $i
END_FOR

COMMENT
  nothing here runs
END_COMMENT
```

**Syntax:** `FOR $var IN start..end` ... `END_FOR`, `COMMENT` ... `END_COMMENT`

The range excludes `end` (the example logs 0, 1, 2) and is limited to 10000 iterations.

---

### MONITOR

Start a monitor provided by your project: a class implementing `IPlaytestMonitor`, addressed by its `Name`. The package ships none, so an unknown name fails the step.

```
MONITOR frame_budget
WAIT 3
MONITOR STOP
```

**Syntax:** `MONITOR name` to start, `MONITOR STOP` to stop all

Monitors that are still running at the end add their report to the output. `MONITOR STOP` stops them and discards their reports.

---

### MOVE

Ask the project's movement component to move an object. MCP does no pathfinding: the component needs a public `(Vector3, Action<bool>)` method (see [PlaytestConfig](playtest-composer.md#playtestconfig-scriptableobject)).

```
MOVE Player TO 100,50,0
# no path: the configured or detected player
MOVE TO 0,0,0
# another object's position; write an offset without spaces
MOVE Player TO @/Enemy.position
MOVE Player TO @/Enemy.position+(5,0,0)
MOVE Player TO @/Enemy.position-(0,0,3)
```

**Syntax:** `MOVE [path] TO x,y,z | @/GoPath.position[+(dx,dy,dz)|-(dx,dy,dz)]`\
**Position forms:**
- Literal `x,y,z` — resolved at parse time
- `@/GoPath.position` — resolved at run time from the object's `transform.position`. An offset written after a space is silently dropped.

**Player detection (no path):** `PlaytestConfig.characterPath`, else `Player`, `GridPlayer`, `Character`, `Hero`, else the first object with `moveComponent`.\
**Timeout:** 5s\
**Result:** the step counts as passed however the movement ends, and the report does not show the outcome. Only a position that cannot be resolved is an `ERR`. Verify arrival with `ASSERT_NEAR`.

---

### MOVE_PATH

Multi-waypoint movement — parser expands to N sequential `MOVE` steps.

```
MOVE_PATH 1,0,0 > 5,0,0 > 10,0,3
MOVE_PATH 0,0,0 > 5,0,5 > 10,0,0 TIMEOUT 8
```

**Syntax:** `MOVE_PATH x1,y1,z1 > x2,y2,z2 [> ...] [TIMEOUT n]`\
**Expansion:** each `x,y,z` segment between `>` separators becomes one `MOVE` step\
**TIMEOUT:** applied to every expanded step; without it each segment waits up to 15s\
**Path:** uses auto-detect player path (no explicit path token supported)

**Need dwell at each waypoint or a stop condition?** Use `SWEEP_PATH` instead.

---

### SNAPSHOT

Read several values into the report.

```
SNAPSHOT /Player|Health|hp, /Enemy|Health|hp
```

**Syntax:** `SNAPSHOT q1, q2, ...`\
**Output:** one `Component.field=value` line per query. For screenshots use `CAPTURE_FRAMES`.

---

### SECTION

Group header shown in report regardless of pass/fail state. Use to divide a long script into named phases.

```
SECTION "Setup"
TELEPORT Player 0,0,0
SECTION "Combat"
INVOKE /Enemy EnemyAI Attack
SECTION "Teardown"
ASSERT_CONSOLE_CLEAN
```

**Syntax:** `SECTION "title"` (quotes optional but recommended for multi-word titles)

---

### SIMULATE

Run a simulator provided by your project (a class implementing `IPlaytestSimulator`, addressed by its `Name`; the package ships none) for a duration with optional parameters.

```
SIMULATE physics DURATION 1.0
SIMULATE ai_patrol DURATION 2.0 TIMESCALE 2.0 TARGET "Enemy"
SIMULATE wave_spawner DURATION 5.0 FREQUENCY 10
```

**Syntax:** `SIMULATE name [DURATION n] [TIMESCALE n] [TARGET "path"] [FREQUENCY n]`\
**name:** simulator identifier (required)\
**DURATION:** seconds (stored as Timeout)\
**TIMESCALE:** time scale multiplier (stored as Delay)\
**TARGET:** GameObject path (quoted)\
**FREQUENCY:** rate parameter (stored as Value)

---

### SET

Set a field or public property on a component.

```
SET Player Rigidbody linearVelocity "0,10,0"
SET Enemy Health currentHealth 50
```

**Syntax:** `SET path component field value`\
**path:** GameObject path (token 1)\
**component:** component type name (token 2)\
**field:** field/property name (token 3)\
**value:** new value (token 4)

---

### SWEEP_PATH

Multi-waypoint movement with a dwell wait at each waypoint, plus an optional termination condition.

```
SWEEP_PATH /Player DWELL 1.5
  10,0,0 > 20,0,0 > 30,0,5
UNTIL /Trigger|Sensor|Activated == true TIMEOUT 10
```

**Syntax:**
```
SWEEP_PATH <path> DWELL <seconds>
  x,y,z > x,y,z [> ...]
[UNTIL <query> <op> <value> [TIMEOUT n]]
```

**Expansion** (parse time):
1. One `Move` step + one `Wait <dwell>` per waypoint
2. Optional `WaitUntil` from the `UNTIL` line (reads TIMEOUT from that line; default 5s)

- Waypoints on any number of following lines until `UNTIL` or next DSL keyword
- `>` separator between coordinates (ignored as separator token)
- `DWELL 0` emits Move steps only (no Wait)
- Label (`DESC`) applied to the first Move step
- `path` token must be explicit (no auto-detect like bare `MOVE_PATH`)

**Difference from MOVE_PATH:** MOVE_PATH has no dwell and no UNTIL clause; SWEEP_PATH is the dwell+condition variant.

---

### TELEPORT

Instantly move GameObject to position (no pathfind).

```
TELEPORT Player 100,50,0
TELEPORT Boss 0,0,0
# spawn at an offset from the player; no spaces in the offset
TELEPORT Enemy @/Player.position+(2,0,0)
```

**Syntax:** `TELEPORT path x,y,z | @/GoPath.position[+(dx,dy,dz)|-(dx,dy,dz)]`

Position forms identical to MOVE: literal `x,y,z` or `@/GoPath.position` runtime-resolved with optional offset.

---

### TIMESCALE

Change Time.timeScale for slow-mo / speedup.

```
# half speed, double speed, normal
TIMESCALE 0.5
TIMESCALE 2.0
TIMESCALE 1.0
```

**Syntax:** `TIMESCALE scale_factor`

---

### TRACE_FLOW

Reserved, not implemented: the step parses and always fails. Use `ASSERT` to check the field.

**Syntax:** `TRACE_FLOW FROM /path1 TO /path2 FIELD fieldName [TIMEOUT n]`

---

### VAL

Static text substitution at parse time. Uses the `$name` sigil, not whole-word replacement.

```
VAL $player_start 100,50,0
VAL $hp_path /Player|Health|currentHp

# expands to: MOVE Player TO 100,50,0
MOVE Player TO $player_start
# expands to: ASSERT /Player|Health|currentHp > 0
ASSERT $hp_path > 0
```

**Syntax:** `VAL $name value`

**Rules:**
- `$name` must match `[A-Za-z_][A-Za-z0-9_]*`
- Value cannot start with a DSL keyword (e.g., `VAL $x MOVE …` is rejected — prevents command injection)
- VAL values can reference earlier VALs: `VAL $base /Player`, `VAL $hp $base|Health|hp` → resolves chain via topo-sort
- Circular references detected at parse time (error thrown)
- Defined anywhere in the script; all VALs collected before expansion

**vs ALIAS:** VAL uses `$sigil` substitution (regex-based). ALIAS was removed from the parser in v0.92.x — linter flags it as ERROR. Migrate all ALIAS usages to VAL.

---

### PATH_PREFIX

Prefix every VAL value that starts with `/`.

```
PATH_PREFIX /World/Level1
# $hp becomes /World/Level1/Player|Health|hp
VAL $hp /Player|Health|hp
```

**Syntax:** `PATH_PREFIX prefix`

The first `PATH_PREFIX` wins, including one from an `INCLUDE`d file.

---

### VAR

Runtime-resolved sigil, read with `ReadValue()` when a step runs (not at parse time).

```
VAR $hp @/Player|Health|currentHp

ASSERT $hp > 0
WAIT_UNTIL $hp < 50 TIMEOUT 10
```

**Syntax:** `VAR $name @path|Component|field`

**Rules:**
- Query must start with `@`
- Must have pipe-separated `path|Component|field` format (3 parts minimum)
- In a query position `$name` stands for that query; in a value position it is replaced by the current value
- Not supported as a `MOVE` or `TELEPORT` position (parse error)
- VAL sigils in the `@query` are expanded at parse time (allows `VAR $hp @$base|Health|hp`)
- `PlaytestVarRegistry` holds bindings and expands per step

**Use case:** values that change during the script (live health, counters).

---

### Sigil Resolution and Error Handling

During parsing, `$sigil` tokens are matched against defined VAL and VAR names.
Unresolved sigils trigger different behavior based on the source:

- **File run with `path=`** (also in suites): strict mode → unresolved `$sigil` is a **fatal error** (`ParseResult.Errors`) that blocks execution
- **Inline `script=`**: lenient mode → unresolved `$sigil` is a **warning** (`ParseResult.Warnings`), execution continues

This prevents silent failures in saved fixtures while permitting exploratory inline scripts to degrade gracefully. Both modes suggest the closest matching VAL/VAR name.

Example (strict mode rejects, "did you mean $player?"):
```
VAL $player /Player
ASSERT $palyer == true
```

Example (lenient mode warns but runs):
```
run_playtest(script="""
VAL $player /Player
ASSERT $palyer == true
""")
```

---

### WAIT

Pause execution for N seconds.

```
WAIT 2.0
WAIT 0.1
```

**Syntax:** `WAIT duration_seconds`\
**Blocks:** all subsequent steps until delay expires

---

### WAIT_UNTIL

Poll condition with timeout, continue when true.

```
WAIT_UNTIL /Player|Health|hp == 100 TIMEOUT 10
WAIT_UNTIL /Enemy|Health|IsDead == true
```

**Compound conditions — AND (all must be true):**
```
WAIT_UNTIL /Player|HP|value > 0 AND /Enemy|HP|value == 0 TIMEOUT 10
```

**Compound conditions — OR (any must be true):**
```
WAIT_UNTIL /Door|Door|IsOpen == true OR /Player|Player|IsDead == true TIMEOUT 15
```

**Per-step abort on timeout:**
```
WAIT_UNTIL /Enemy|AI|IsPatrolling == true TIMEOUT 5 ABORT
```

`ABORT` applies only to this wait's timeout. Use the standalone
`ABORT_ON_FAIL` directive for fail-fast behavior across every step type and
automatic console failures.

**Syntax:** `WAIT_UNTIL query op value [AND|OR query op value ...] [TIMEOUT n] [ABORT]`\
**Operators (numeric):** `==`, `!=`, `>`, `<`, `>=`, `<=`\
**Operators (string):** `==` (case-insensitive), `!=`, `contains` (substring)\
**Constraint:** up to three terms joined by AND, or three by OR, never both; `TIMEOUT` and `ABORT` come after the last term\
**Flag form:** `WAIT_UNTIL $flag` works for a VAR, not for a VAL\
**Default timeout:** 5s, or `SET_DEFAULT_TIMEOUT`\
**Polling:** every editor update; the third read error within one step ends it with `ERR`

---

### WAIT_CAPTURED

Poll until a CAPTURE delta condition is met (compare current value against captured baseline).

```
CAPTURE gold /Player|Wallet|Gold
INVOKE /Store StoreFront BuyItem sword
WAIT_CAPTURED gold DECREASED TIMEOUT 5
WAIT_CAPTURED gold DECREASED_BY == 50 TIMEOUT 5
WAIT_CAPTURED gold UNCHANGED OVER 2 TIMEOUT 8
```

**Syntax:** `WAIT_CAPTURED <label> <mode> [subOp value] [TIMEOUT n] [OVER n]`

**Modes:**
| Mode | Condition |
|------|-----------|
| `INCREASED` | current > captured |
| `DECREASED` | current < captured |
| `UNCHANGED` | current == captured (numbers only) |
| `INCREASED_BY` | current − captured (subOp) value |
| `DECREASED_BY` | captured − current (subOp) value |

- `subOp value` (optional for `*_BY` modes): e.g., `== 50`, `>= 10`
- `OVER n`: for `UNCHANGED`, requires condition stable for n seconds (window check)
- `TIMEOUT n`: max wait in seconds (default 5s; `SET_DEFAULT_TIMEOUT` does not apply); TIMEOUT and OVER are independent keywords
- The step polls the same query used in the original CAPTURE, reading its live value each tick

---

### WAIT_STABLE

Wait until a numeric value stops changing.

```
WAIT_STABLE /Ball|Rigidbody|speed DELTA 0.05 OVER 1 TIMEOUT 8
```

**Syntax:** `WAIT_STABLE query DELTA d OVER seconds [TIMEOUT n]`

The step passes as soon as the last `OVER` seconds hold at least two samples and all of them are within `DELTA`; it does not wait for the whole window. Default timeout 5s.

---

### SET_DEFAULT_TIMEOUT

```
SET_DEFAULT_TIMEOUT 15
```

**Syntax:** `SET_DEFAULT_TIMEOUT seconds`

Sets the timeout of every `WAIT_UNTIL` that has no `TIMEOUT`.

---

## DSL Structure

```
# inline files from Assets/PlaytestDefs/
INCLUDE shared_aliases.defs

# a macro is collected, not run
MACRO patrol $start $end
  MOVE_PATH $start > $end > $start
END_MACRO

# VAL: static substitution at parse time
VAL $player_start 100,0,0
VAL $hp_query /Player|Health|currentHp
VAL $enemy_patrol 50,0,50

# VAR: read while the step runs
VAR $live_hp @/Player|Health|currentHp

ABORT_ON_FAIL

SECTION "Patrol intercept"
LOG Test: enemy patrol intercept
CAPTURE initial_pos /Enemy|Transform|position

# expands to three MOVE steps
CALL patrol $enemy_patrol 80,0,80

WAIT_UNTIL $hp_query > 0 AND /Enemy|AI|IsPatrolling == true TIMEOUT 8

DESC "verify combat started"
ASSERT /Player|Score|value > 0 AS "player scored during patrol"

ASSERT_BATCH
  ASSERT $hp_query > 0
  ASSERT /Enemy|Health|IsDead == false
END

TELEPORT Player $player_start
ASSERT $live_hp > 0
ASSERT_CHANGED initial_pos
SNAPSHOT $hp_query
LOG Test completed
ASSERT_CONSOLE_CLEAN IGNORE "warning"
```

## Method Args in Field Queries

A query field can be a method call, and fields can be chained with `.`:

```
WAIT_UNTIL /Inventory|Inventory|HasItem(sword) == true
ASSERT /Player|Movement|DistanceFromOrigin() < 1
ASSERT /Player|Player|stats.score > 0
```

**Syntax:** `path|Component|MethodName(arg1,arg2)` — reflection invoked with parsed args\
**Arguments:** one value per parameter, without decimal points (the query is split on `.`). `Vector3` parameters are not supported here.\
**Zero-arg:** `MethodName()` — invoked with no arguments

## Parsing Rules

**Preamble:** before parsing, `PlaytestRunner` prepends VAL lines: Unity tags (spaces → underscores), the aliases of the first `PlaytestConfig` asset, and `$RUN_ID` (reserved: a script cannot redeclare it). The last VAL wins, so a `VAL` or `INCLUDE` in your script overrides the tag and config defaults.

**Outside the DSL:** `$aliases` are also expanded in MCP tool arguments and batch lines (`AliasExpander`), from `PlaytestConfig` assets and `Assets/PlaytestDefs/*.defs`.

1. **Header:** `# @name` lines are scanned first
2. **INCLUDE:** `INCLUDE filename` is replaced with the content of `Assets/PlaytestDefs/filename`; max depth 5; path traversal rejected
3. **MACRO and COMMENT:** `MACRO … END_MACRO` blocks are collected and removed, `COMMENT` blocks dropped
4. **FOR and CALL:** expanded (nesting max 10)
5. **VAL:** `$sigil` substitution in all remaining lines, with [`PATH_PREFIX`](#path_prefix); cycles rejected
6. **Lines:** the grammar reads each line; `VAR`, `SETUP`, `TEARDOWN`, `DESC`, `ABORT_ON_FAIL` and `EXPECT_FAIL` are directives, not steps; an unknown keyword is an error
7. **Comments:** a line starting with `#`. There are no trailing comments: a `#` after a command is a parse error or becomes part of its last value
8. **Tokens:** split by spaces; quotes and brackets keep spaces
9. **Case:** command words, enum values and VAL/VAR names are case-insensitive (`MACRO` parameters and `FOR` variables are not); the parser keeps paths as written
10. **Queries:** `path|Component|field`; `path|activeSelf`, `activeInHierarchy`, `tag`, `layer`, `name` read the GameObject
11. **Positions (MOVE/TELEPORT):** `@/GoPath.position` is resolved when the step runs; a literal `x,y,z` at parse time

## Provenance Tracking

Each parsed step carries four optional fields populated during parse:

| Field | Content |
|-------|---------|
| `SourceFile` | Origin `.defs` file; null = main script |
| `SourceLine` | 0-based line index within `SourceFile` (or the script) |
| `MacroStack` | Non-null when step came from a `CALL` or `FOR`; outermost first, e.g. `outer -> inner`, `FOR:0` |
| `SectionContext` | `SECTION` label active when the step was parsed; null = no enclosing section |

On failure, the provenance follows the line:

```
[3] ASSERT /Player|Health|hp==100 — FAIL (75)
source: combat.defs:12
macro: check_hp
section: Combat
```

- `source:` omitted for lines of the main script
- `macro:` omitted outside a `MACRO` or `FOR` body
- `section:` omitted when no enclosing SECTION

## Verification Rules

- **PASS:** condition satisfied
- **FAIL:** condition false or timeout expired
- **ERR:** exception during evaluation (e.g., path not found, component missing)
- **CONSOLE_ERR:** an error, exception or assert was logged during the step. It increments the failed count even if the step passed.
- **Result format:** `[step_number] COMMAND ... — PASS/FAIL/ERR`
- **Failure provenance:** appended on FAIL (see [Provenance Tracking](#provenance-tracking))
- **Failure snapshot** (`snapshot_on_failure=true`): appends recent console errors to the failing line

**Not covered by the verdict:**

- `MOVE` counts as passed whatever the movement reported
- `INVARIANT` and `ASSERT_CONSERVED` violations are printed but not counted

## Player Runtime Support

The playtest DSL also runs in Player builds, through the engine-free `UnityMCP.Playtest.Core` assembly and the shared `Compare()` logic.

### Supported Step Types in Player

Player runs nine verbs: `ASSERT`, `ASSERT_CONSOLE_CLEAN`, `WAIT`, `WAIT_UNTIL`, `INVOKE`, `SET`, `SNAPSHOT` (reads the values, fails if one is unreadable), `TIMESCALE` and `LOG` (adds a receipt line). Every other verb is rejected before the first step.

- Queries are `/Path|field` or `/Path|Component|field`. No tag, `PlaytestConfig` or `$RUN_ID` aliases are injected.
- `INVOKE` arguments are separated by spaces in Player (by commas in the Editor).
- `INCLUDE` reads `StreamingAssets/PlaytestDefs/`.
- Launch flags: `-unityMcpPlaytest <file>`, `-unityMcpPlaytestJson <out>`, `-unityMcpPlaytestJunit <out>`, `-unityMcpPlaytestExit` (exit code 0 or 1).

### Player Profile Preflight

Before a Player script runs, `PlayerProfilePreflight.Validate(ParseResult)` in the
engine-free `Playtest.Core` assembly rejects it when it has:

- fatal parse errors
- `# @needs editmode`
- a `SETUP` or `TEARDOWN` block, `ABORT_ON_FAIL`, `SET_DEFAULT_TIMEOUT` or a `VAR`
- an unsupported verb
- `EXPECT_FAIL`, `ASSERT ... TIMEOUT`, `WAIT_UNTIL` with `AND`/`OR` or `ABORT`, or `ASSERT_CONSOLE_CLEAN IGNORE`
- an empty main section

`PlayerPlaytestRunner.Run()` wraps load and parse in try/catch and delegates the gate
decision to the preflight. An unsupported script ends with a terminal receipt before
any step runs.

---

## Header Directives

Lines of the form `# @name ...` in the main file (not in `INCLUDE`d files):

| Line | Effect |
|---|---|
| `# @needs editmode` | run in Edit Mode, see [Run Rules](#run-rules) |
| `# @tags a b` | selected by the suite `tag=` filter |
| `# @needs player` | selected by `scripts/run_player_playtests.py` |
| `# @timescale-ok` | silences the linter's timescale warning for the next line |

`# @needs playmode`, `# @expect steps=N failed=N` and `# @suite-only` are parsed (`PlaytestHeader`) but no runner enforces them.

---

## Async Dispatch (Long-Running Playtests)

`run_playtest` with a `timeout` above 120 s starts the run and polls it instead of blocking. The flow, reply formats and time limits are in [runtime-playtest.md](runtime-playtest.md#async-dispatch-long-running-playtests).

**See also:** `run_playtest` (inline `script=` or file `path=`) in
`AI/runtime-playtest.md`, `AI/playtest-composer.md` for the visual editor, and
`unity-plugin/ClientSkills/skills/unity-testing-verification/references/playtest-dsl.md`
for the concise installed-agent workflow.
