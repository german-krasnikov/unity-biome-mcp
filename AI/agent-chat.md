# Feature: Optional In-Unity Agent Chat

## Overview

An optional Editor window that brings agentic chat directly into Unity. A single C# `RelayBackend` talks to the Python `chat_relay.py` sidecar, which owns the selected local CLI process and reuses the existing MCP tools.

**Isolation:** Chat is split into `UnityMCP.Editor.Chat.CLI` and
`UnityMCP.Editor.Chat.View`. Both reference Core; Core does not reference Chat.

## Architecture

```
Unity Editor Window (MCPChatWindow)
    │
    └─ RelayBackend / RelayChatProcess
        │
        └─ TCP relay protocol
            │
            └─ Python chat_relay.py
                │
                └─ selected local CLI + unity-biome-mcp server
```

### Relay Lifecycle

Unity sends semantic `start`, `send`, `events`, `set_mode`, and `kill` commands
to the relay. `server/src/unity_mcp/backend_def.py` is the source of truth for
available backend IDs, argv, environment, authentication, resume, and MCP
configuration. Lifecycle is capability-driven: stdin-driven backends may stay
alive, while one-shot backends are started per turn.

This document is the canonical detailed relay contract. Do not add CLI-specific
process logic to the Unity window or create another C# backend implementation.

### Module Isolation

**C# asmdefs:**
- `UnityMCP.Editor.Chat.CLI` references Core, Parsers, and the Wizard assembly.
- `UnityMCP.Editor.Chat.View` references Core, Parsers, and Chat.CLI.
- Both are Editor-only and `autoReferenced=false`.

**InternalsVisibleTo:**
- Core exposes internals separately to `UnityMCP.Editor.Chat.CLI` and
  `UnityMCP.Editor.Chat.View` in `AssemblyInfo.cs`.

**Settings Hook (Event-Driven):**
- Core invokes `ChatSettingsHook.OnBuildConnection` when building Chat Settings.
- `ChatSettingsSection` subscribes and contributes the settings controls.
- Preserves one-way dependency: core does not know Chat exists
- Removed the GUI code for Chat settings completely in core for clarity

## Multi-Backend Architecture

`RelayBackend` is the only C# chat backend implementation. `BackendRegistry` selects a backend ID and configuration, while Python `BackendDef` implementations own binary resolution, arguments, environment, resume behavior, and output format. `stream_transform.py` normalizes backend output to the relay pipe protocol before C# converts it to `ChatEvent` values.

To add a backend, extend the Python backend registry and transformer coverage, then expose its configuration through the existing provider/registry UI. Do not reintroduce `CliBackendBase`, `ClaudeBackend`, `CodexAppServerBackend`, or backend-specific parsers in C#.

## IChatBackend Abstraction

Single interface for pluggable chat backends:

```csharp
public interface IChatBackend
{
    bool IsRunning { get; }
    string SessionId { get; }
    void Start();
    void SendTurn(string turnJson);
    void DrainEvents(List<ChatEvent> output, List<ToolCallRecord> toolOutput = null);
    void Stop();
    void SendControlResponse(string json);
}
```

**Implementation:** `RelayBackend`. Backend-specific lifecycle remains in the Python relay.

`RelayEventParser` converts relay records into the `ChatEventKind` values defined
in `Chat/CLI/ChatEvent.cs`. They cover streamed text, tool lifecycle, turn and
session lifecycle, control requests, errors, reasoning, plans, and capability
updates. Treat that enum as the exhaustive event contract; consumers should not
invent display-oriented event kinds.

## Features

### Scene Regions and Chat Chips

The Scene region tools store `RegionSnapshot` values in `SceneRegionState` and
refer to them with eight-character UUID paths such as `[region:12ab34cd]`.
`RegionChipProvider` formats those snapshots for chat, frames or highlights the
region, and removes it from the registry. It deliberately returns `false` from
`CanHandle`: region chips are created by the region workflow, not by dragging a
scene component. Rendering and annotation modes belong to the Region Tool
implementation; see [`region-tool.md`](region-tool.md).

### Compile Auto-Fix Loop (F5, plugin 0.8.0)

`CompileAutoFix.cs` automatically retries after edits fail to compile. Lifecycle:

1. **On turn start:** Arm the retry loop (MAX_RETRIES = 3)
2. **On each compile finish:** Check if retries remain
3. **If compile succeeds:** Disarm immediately
4. **If retries exhausted:** Show a cap chip; final compile absorbed silently (no error spam)

**Provenance gating:** Only arms when the turn actually edited a `.cs` file (tracked by `_turnEditedCode` flag in MCPChatWindow.Drain.cs). Manual IDE edits never trigger auto-retries, preventing false positives.

### Editor State Snapshot Injection (F7, plugin 0.8.0)

`EditorStateSnapshot.cs` builds a lightweight context block for recovery after a
domain reload:

**Content:**
- Active scene name
- Compile status (OK, Compiling, Error)
- Console error count
- First 500 chars of scene hierarchy (with "…(truncated)" if longer)

**Injection:** During pending-turn recovery, `MCPChatWindow.Drain` prepends the
fresh snapshot before resending and caches the exact payload through
`SentTextCache`. Normal new turns do not receive this snapshot automatically.

### Tool Ping on Call Complete (F29, plugin 0.8.0)

`ToolPing.cs` flashes any GameObject a tool call touches. Behavior:

1. Tool call completes with args (e.g., `set_component_property path=/Enemies/Boss`)
2. `ToolPing` extracts the object path from the args
3. Resolves via `ComponentSerializer.FindObject(path)`
4. Calls `EditorGUIUtility.PingObject(instance)` (main thread, inside MCPChatWindow.Drain)
5. Object flashes briefly in the Hierarchy window

**Graceful:** If path missing or unresolvable, no-op (no error shown). Fires exactly once per tool call. Immediate visual feedback for the user on which object was just mutated.

### Plan/Act "Approve & Execute" Bridge (F11, plugin 0.10.0)

After a Plan-mode (Ask) turn finishes, `MCPChatWindow.Drain.cs` injects a one-shot "Approve & Execute" button into the transcript via `ApproveButtonFactory`. Clicking it:
1. Captures the current backend `SessionId`
2. Flips the window to Agent mode
3. Keeps Claude's active relay session when available and switches the UI to
   Agent-mode approval behavior
4. Auto-dispatches the prompt "Execute the plan above."

Files: `MCPChatWindow.Approve.cs` (event handler), `ApproveHelper.cs` (session management), `ApproveButtonFactory.cs` (button builder), `ChatTranscript.Append(VisualElement)` made internal.

**Result:** Claude preserves the relay session across the planning-to-execution
bridge. Per-turn backends can start Agent mode, but do not currently retain the
selected resume ID through deferred startup.

### Slash-Command Templates (F12, plugin 0.10.0)

Typing `/` in the composer opens a UIToolkit popup of 5 builtin templates: `/fix-compile`, `/add-component`, `/playtest`, `/inspect`, `/screenshot`. Selecting one resolves to plain composer text BEFORE send — a pure input transform with NO MCP coupling.

Files: `SlashTemplate.cs` (`[Flags] ContextGather` enum + readonly struct), `SlashRegistry.cs` (Builtins/Match/Resolve), `SlashPopup.cs` (UIToolkit popup, MaxVisible=5), `MCPChatWindow.Slash.cs` (SetupSlash wires ChangeEvent + KeyDownEvent on parent `_inputArea` at TrickleDown).

**Optional context-gather** (compile errors / selection / scene state / console) with graceful "(context unavailable)" fallback on throw. KeyDown handler on parent at TrickleDown ensures deterministic trickle-down order: Enter resolves template BEFORE `EnterKeySend` fires.

**Result:** Common workflows start from one keystroke, and templates gather the
requested context before the turn is sent.

### Per-Turn Undo Rollback (F6, plugin 0.11.0)

`TurnUndoTracker.cs` + `RestoreButton.cs` wrap each agent turn in a named Unity Undo group. An amber **Restore** button appears after each turn and reverts that turn's scene mutations in one click (native Unity Undo, scene-only). Only the last turn's button is active; older buttons disable when a new turn starts. Resumed-after-domain-reload turns also get a group.

Files: `TurnUndoTracker.cs` (group lifecycle), `RestoreButton.cs` (button UI +
revert logic), the `_undoTracker` field and call sites in `MCPChatWindow*.cs`,
and `.chat-btn--restore` in `MCPChatWindow.uss`.

**Reusable Primitive:** Built on the public `UndoGroupHelper` core API (`OpenNamedGroup`, `CloseNamedGroup`, `RevertToBeforeGroup`, `CanRevert`). Batch Undo rollback reuses the same mechanism for Undo-recorded Unity changes.

**Result:** Scene mutations made during the latest turn can be reverted through
the same Undo primitive used by batch rollback. Filesystem and other non-Undo
side effects are outside this guarantee.

### Inactivity Watchdog for Reasoning Models (v0.30.5, v0.36.0 timeout messaging)

**MCPChatWindow.Drain.cs** now monitors event silence to handle Codex reasoning models (o3, o3-pro) that think silently for 2–5 minutes. **Implementation:**

1. **`_lastEventTime`** — timestamp of the most recent drained event
2. **`InactivityTimeoutSec`** property — applies the saved timeout with a
   300-second minimum for Codex and a 30-second minimum for other backends
3. **DrainAndRender() watchdog check** — If no events for longer than timeout while backend is running, dispatch the exit `timeout` of the chat turn (see Chat turn exit protocol): the note with the context hint, finalize, unlock reload, close the undo group
4. **Resets:** `_lastEventTime` updated on every OnSend (turn start) and every event drain

**Timeout context hint:** The failure message includes the last tool name,
tracked through `_lastToolName` in `MCPChatWindow.EventHandlers.cs` when a
`ToolStart` event arrives. This identifies the operation that was in flight.
The `timeout` exit writes the note before it resets the per-turn scratch (the `resetTurn` port is the last effect of every exit), so the hint is printed.

**Dead-Process Guard (v0.36.0)** — If the backend is not running while a turn is open (checked in `DrainAndRender` when no event is buffered), the window dispatches the exit `dead`: `[Process exited]` is appended to the transcript, which is then finalized. Surfaces unexpected connection loss (vs. timeout) as distinct error. Like every exit it releases the reload lock and closes the undo group.

**Why:** Event silence is not treated as an immediate process death. Relay heartbeat events reset the watchdog without rendering anything, while the configurable inactivity timeout handles a genuinely stalled turn.

### Chat Context Resolution via Chips (F2, plugin 0.9.0)

`ChipContextResolver.cs` resolves object-path chips to plain text at send-time. Three depth levels:

1. **PathOnly** — just the path (e.g., `/Enemies/Boss`)
2. **Summary** — path + top 3 non-Transform components (e.g., `/Enemies/Boss (Health, Animator, Collider)`)
3. **Full** — path + all components with serialized state

**Resolution logic:**
- **One chip** → Full depth (rich context for single object)
- **Many chips** → Summary depth (token budget)
- **Asset paths** → PathOnly (no components)
- **Budget cap** (2000 chars) → if Full exceeds cap, fall back to Summary

**Integration:** Wired into MCPChatWindow's send path via `OnSend` callback + `AttachScreenshot`. Before sending user message, `ChipContextResolver.ResolveAll()` translates each chip to plain text and inlines it. Reuses `SelectionSummary` + `ComponentSerializer` (DRY).

**Result:** The first turn receives useful object context without an initial
`get_component` round trip.

### Tool Card Rendering System

Stream-json output from backend CLIs emits raw JSON tool calls. Chat parses and renders them as specialized **tool cards** via the pluggable `IToolCardRenderer` registry:

**Architecture:**
- `ToolCardRendererRegistry` — provider pattern for tool-specific renderers
- `IToolCardRenderer` interface — `OnStart()`, `OnUpdate()`, and render lifecycle hooks
- `ChatTranscript` — dispatch tool calls to registry, render via the matched renderer

**Built-in Card Renderers:**

1. **CodeEditDiffRenderer** (Edit / Write / MultiEdit)
   - Inline diff per changed file (Myers algorithm with intra-line highlights)
   - Shows added/removed/modified code with unified diff coloring
   - Click to navigate to file or view full diff

2. **MutationDiffCard** (scene mutations: set_component_property, set_active, create_node, delete_node, manage_component, wire_event, etc.)
   - Object path → click to ping in Hierarchy
   - Before/after value (e.g., `health = 50 (was 100)`)
   - Summaries operations across multiple objects

3. **TaskChecklistCard** (TaskCreate / TaskUpdate)
   - Accumulated task list with checkbox per task
   - Task ID, subject, description, status (open/closed)
   - Click to mark complete or reopen

4. **AgentCard** (Agent tool delegation)
   - Subagent name, type, and task description
   - Shows whether invocation succeeded or failed
   - Nested tool results from the delegated work

**Fallback Rendering:**
Simple tool calls without a registered renderer display as humanized text via `ToolVerbMap.cs` (e.g., `🔧 Editing /Enemies/Boss (Health.value = 100)`).

**Extension:**
Plugins register custom renderers via `ToolCardRendererRegistry.Register()` to handle domain-specific tools.

### Model Thinking Blocks (v1.29.0)

When backends emit thinking blocks (e.g., Claude with `extended_thinking`), Chat captures and displays them as collapsed blocks with a live thinking timer:

**Python Side (stream_transform.py):**
- Detects `content_block_type=thinking` events
- Emits `th|<text>` pipe-protocol messages
- Accumulates thinking text until block completes

**C# Side (MCPChatWindow.HandleEvent):**
- ACP `thinking` events → creates `ThinkingBlock` with accumulated text
- Renders as collapsible Foldout: `▶ Reasoning…` (user can expand to read full text)
- Default state: collapsed
- Ephemeral: not persisted in transcript after domain reload

**Feature:** Keeps chat concise by default while preserving reasoning visibility for debugging or inspection. Independent of tool invocation — thinking blocks are rendered separately from tool cards and the final response.

### Tool Result Passthrough (v1.29.0)

Backends that return tool results (Claude via stdin streaming) now propagate them through Chat instead of losing them in the relay:

**Python Side (stream_transform.py):**
- Detects `content_block_type=tool_result` events
- Stores result ID, success/error flag, and text
- Emits `tr|<tool_use_id>|<ok>|<text>` pipe-protocol messages upon block completion

**C# Side (ChatTranscript):**
- Parses `tr|` events → creates `ToolResultBlock`
- Renders as a labeled section under the corresponding tool call card
- Shows result text (truncated to ~500 chars to avoid spam)
- Color-coded: green for success, red for error

**Availability:** The current transformers emit tool results for Claude, Codex,
and OpenCode when their native event contains one. Other backends still render
tool-call summaries even when their protocol exposes no result event. Keep this
capability statement aligned with `server/src/unity_mcp/stream_transform.py`.

### Per-Backend Model Selector

`MCPChatWindow.Selector.cs` builds the model selector from `ModelPresetDefaults`
and optional `Library/MCP_ChatBackendConfig.json` overrides. Presets are keyed
by `BackendKind` (Claude, Codex, Antigravity, Kimi, and OpenCode); every backend
also accepts a custom model ID. `BackendConfigStore` persists the selected model
per backend, and Python `BackendDef.build_args()` is the authority for forwarding
that value to the corresponding CLI. Keep concrete model rosters in
`ModelPresets.cs`, not in this document.

### Drag-Drop GameObjects / Assets

- Drag a GameObject or asset into the chat input → creates a clickable "chip"
- Chip text: stable hierarchy path (e.g., `/Player/Sword`)
- Chip click: `PingObject(path)` + `SelectObject(path)` (Unity editor highlights the object)
- On scene change, chips invalidated (path refs are scene-relative)

### Agent Mentions via @-Mentions (v1.29.0)

Users now delegate work to subagents by mentioning them in the chat input, instead of selecting from a footer dropdown:

**Architecture:**
- `AgentMentionSource` — scans ancestor `.claude/agents/` directories (nearest-first via `AgentSearchPath.Resolve`), then `{homeDir}/.claude/agents/*.md`. Walk order: project folder → parent → parent → … → filesystem root, stopping at first match per agent name.
- `AgentChipProvider` — renders agent mentions as chip kind in chat input
- `AgentMissDetector` — warns if a mention was typed but the Agent tool was never invoked
- System prompt injects instruction: `[agent:name]` syntax invokes the `Agent` tool with `subagent_type=name`

**User Experience:**
1. Type `@` in the chat input → mention popup shows available agents (name, type, description from `.md` header)
2. Select an agent → inserts `[agent:agent-name]` as a chip in the message
3. Message is sent with the mention
4. Backend model reads the mention in the system prompt and decides whether to invoke `Agent` tool
5. If mention was typed but Agent tool never called → warning chip shows "Agent @name was mentioned but not delegated"

**Mention Sorting:** `MentionConfig` in `BackendConfigStore` controls sort order (Relevance, Name, Type, Recency) and popup size (3–20 rows, default 8).

**Why Removed from Footer:** Agents are now treated as context (like object references) rather than a backend selection. Cleaner UI; agents can be mixed in the same request without switching a dropdown.

### Auto-Include Selection Context (F4, plugin 0.7.0)

**SelectionSummary.cs** prepends the active GameObject's context to user messages. Format:

```
[Selection: /Path/To/GameObject (Component1, Component2, Component3)]

<user message>
```

Extracts top 3 non-Transform components; deduped against existing object-chip references. Result: Claude always knows what you're editing without explicit mention. Deferred rendering; chip paths persisted but not repainted after domain reload (UX-only; turn executes with correct context).

### Screenshot Attach

- Capture button → `MultiViewCapture` (4-panel: Front, Left, Top, Isometric)
- Attach screenshot to next user message
- Sends as base64-encoded binary in the stdin JSON turn

### Ask / Agent Mode Toggle

Two permission modes:
- **Ask** — permission prompts are rendered for explicit user approval.
- **Agent** — permission prompts are auto-approved by the Unity-side policy.

The relay maps the selected mode to backend-specific CLI arguments. Users can toggle mode mid-conversation without adding backend-specific logic to the window.

### Domain-Reload Safety & Turn Survival (F4, plugin 0.7.0)

### Reload Guard (ReloadGuard.cs)

When a turn is in-flight, prevents domain reload from interrupting by calling `EditorBuildSettingsScenes.LockReloadAssemblies()`. Lifecycle:

1. **On turn start:** Acquire lock via `LockReloadAssemblies()` (blocks Unity domain reload)
2. **Watchdog timer:** 120s countdown; if turn completes, unlock early. If timer fires, auto-unlock (fail-safe)
3. **On turn done:** Release lock immediately via `UnlockReloadAssemblies()`

Result: Domain reload queued during a turn waits until the turn finishes, so the chat session survives intact.

Every way out of a turn releases the lock, not only the answer: the lock is the port `lockReload` of `send` and `unlockReload` of the first effect of every exit (below). The depth counter and the watchdog stay as a safety net.

### Chat turn exit protocol (dsl/chat, step 7.3)

A turn ends in eight ways, and the list of what must happen when it does is **one** source, `dsl/chat/chatturn.feature`: STATE `phase` (idle, sending, receiving), `exit` (none, done, error, dead, timeout, cancel, abort, reset, disable) and `asks` (0..8); 16 PORTs (the effects) and 15 `ON ... BECOMES` lines whose order is the order of the effects, the same for every exit. The reducer is printed into `Editor/Chat/CLI/Generated/ChatTurn/` (C# 9, never edited by hand); `ChatTurnDriver` is its one door (a queue, so a dispatch made by an effect waits for the exit that is running); `MCPChatWindow.TurnPorts.cs` holds the bodies of the 16 ports.

| Exit | Detected by | Intent | Extra effects |
|---|---|---|---|
| `done` | `TurnDone` event | `TurnDone` | sync assets, refresh resolver, usage and auto-fix chips, Restore button, Approve button |
| `error` | `Error` event while a turn is open | `Fail` | error chip, Restore button |
| `dead` | `DrainAndRender`: the backend is not running | `DeadProcess` | `[Process exited]` note |
| `timeout` | `DrainAndRender`: no event for `InactivityTimeoutSec` | `Timeout` | timeout note with the last tool |
| `cancel` | Stop button, Esc | `Cancel` | restart the backend |
| `abort` | switch of backend or model (3 paths of `Selector`) | `Abort` | none: the caller owns the switch |
| `reset` | New Session / resume a CLI session | `ResetSession` | none: the rest of `ResetSession` erases the window |
| `disable` | `OnDisable` | `Disable` | none |

The order, for every exit: **resources** (unlock the reload, cancel the asks the turn raised, close the undo group), then the **transcript** (sync, resolver, notes, finalize, error chip, usage, Restore, Approve), then the **backend** (cancel only), the **per-turn scratch last** (`resetTurn`; the timeout note and the Approve button read it). An exit is a rising edge of `phase`, so a second exit finds no turn open and does nothing: a late `TurnDone` adds no second Restore button, and `send` over an open turn is refused (`DispatchTurn`, `TryResumePendingTurn`, an Approve click). An `Error` event with no turn open is not an exit: it is still shown as a chip.

`asks` counts the open questions of the turn (the `AskUser` events and the MCP `ask_user` calls); every exit sets it to 0 and the `cancelAsks` port cancels the `ask_user` calls the turn raised in `PendingAskRegistry` (`_turnAskIds`), so the next turn shows Stop and the caller is released at once. `OnDisable` still cancels every ask of the window.

To change what an exit does: edit `chatturn.examples` (the requirement; a change of it is its own commit, with the reason) and `chatturn.feature` (a new effect is a PORT line, an `ON` line at its place and a body in `TurnPorts.cs`), `scripts/dsl.sh generate`, then `scripts/dsl.sh check` and `dotnet test unity-plugin/Tests~/ChatTurn/ChatTurn.Tests.csproj -c Release`; the bodies and the wiring are covered by the EditMode tests `ChatTurnPortsTests` and `ChatTurnWiringTests`. See `dsl/README.md`.

### Pending Turn State (PendingTurnState.cs)

Serializes in-flight turn state to `Library/MCP_ChatPendingTurn.txt` (plain-text pipe-delimited, base64-encoded payload). On `afterAssemblyReload`, the window restores the pending state and starts `RelayBackend` with the persisted session ID.

```csharp
new RelayBackend(backendId, mode, model, mcpPort, resumeSessionId: sessionId)
```

The Python backend definition consumes the session ID for Claude. For
non-stdin backends, deferred startup currently drops that ID before spawning the
per-turn process; do not rely on in-Chat resume for those backends.

**Persistence:** Plain-text, survives recompilation and process restart. Cleaned up after resume or on window close.

### Sent Text Cache (SentTextCache.cs)

Tracks recently sent text (last 10 messages) to dedup against accumulated text during resume. Prevents duplicate context on reconnect.

### Relay Process Lifecycle

- Relay PID and TCP port are stored in `SessionState`.
- A domain reload leaves the relay alive and reattaches the C# process handle afterward.
- Unity quit terminates the relay. Backend stop or session replacement terminates the current CLI process while leaving the relay sidecar available for reuse.

### Binary Resolution on macOS

**Problem:** Finder-launched Unity has a minimal PATH; `claude` binary may not be found.

**Solution:** The Python backend resolver checks the inherited PATH, then queries the user's login shell when needed. C# does not construct a backend-specific shell command.

## File Layout

```
unity-plugin/Editor/Chat/
├── CLI/                              # Relay protocol, backend configuration, shared chat models
│   ├── IChatBackend.cs               # Backend interface
│   ├── RelayBackend.cs               # Only C# backend implementation
│   ├── RelayChatProcess.cs, RelaySpawner.cs
│   ├── BackendRegistry.cs            # Backend factory + enum
│   ├── ChatEvent.cs                  # Normalized event struct
│   ├── ChatBinaryResolver.cs         # Binary PATH resolution
│   ├── ModelPresets.cs               # Per-backend model dropdown presets
│   ├── PendingTurnState.cs           # Domain-reload: persist in-flight turn state
│   ├── ChatTurnDriver.cs             # The one door of the chat-turn FEATURE (dsl/chat): a queue around the generated reducer
│   ├── Generated/ChatTurn/           # Printed from dsl/chat/chatturn.feature (C# 9, never edited by hand)
│   ├── EditorStateSnapshot.cs        # Inject context block (scene, compile, errors)
│   ├── ChipContextResolver.cs        # Resolve object chips to plain text at 3 depths
│   ├── InlineChipModel.cs, InlineChipData.cs, ChipKindRegistry.cs  # Chip system
│   ├── BareNameNormalizer.cs, AtMentionNormalizer.cs  # Name normalization
│   ├── Mentions/                     # @mention discovery and ranking
│   └── UnityMCP.Editor.Chat.CLI.asmdef
├── View/                             # UI rendering
│   ├── MCPChatWindow.cs + focused partials (Drain, FlowBar, Send, Selector, Chips, etc.)
│   ├── MCPChatWindow.TurnPorts.cs    # The 16 effects of the chat-turn FEATURE (ports) and the boxes they read
│   ├── MCPChatWindow.uss             # UIToolkit styling
│   ├── Annotation/                   # Screenshot annotation overlay
│   ├── Markdown/                     # Markdown rendering + Mermaid
│   ├── Preview/                      # Asset/object preview cards
│   └── Viewers/                      # Specialized content viewers
├── Tests/
│   ├── CLI/                          # Backend + chip logic tests
│   │   ├── Helpers/                  # Test utilities
│   │   └── Mentions/                 # @mention tests
│   └── View/                         # UI rendering tests
│       └── Helpers/                  # Test utilities
└── [.meta files omitted]
```

## Enabling the Feature

Open **🧬MCP > Chat**. Chat is compiled and available without an enable toggle.
Use **🧬MCP > Settings > Chat Settings** for the inactivity timeout, model
selection, context-chip display, and extension-provided settings. Backend
binaries must be available on the login-shell `PATH`; stored binary overrides
are not forwarded by the current relay start request.

## JSON-Only-at-Boundaries Principle

Internal C# models are structs and plain text strings. JSON is limited to protocol boundaries:

- **Unity → relay** — command envelopes for start, send, control response, and mode changes
- **Backend → relay** — backend-native JSON or text, normalized in Python
- **Relay → Unity** — ACP events dispatched directly to `MCPChatWindow.HandleEvent()` with no parser
- **MCP configuration** — backend-specific JSON or TOML generated in Python

All Unity-side rendering uses `ChatEvent`, transcript models, and plain text rather than backend-native protocol objects.

**Protocol overhead:**
- Omit JSON serialization inside Chat logic (→ no JsonConvert overhead)
- Humanize at parse time (→ one-pass JSON→text, not JSON→object→JSON)
- No intermediate JSON round-trips

## Testing

Chat tests are split between `unity-plugin/Editor/Chat/Tests/CLI/` for relay protocol and shared models, and `unity-plugin/Editor/Chat/Tests/View/` for UI behavior. Python backend definitions, relay lifecycle, and stream transformers are covered under `server/tests/`.

Use [`AI/testing.md`](testing.md) for the current Unity and Python test commands;
do not hand-maintain suite counts here.

## Billing / Terms of Service

**Important:** MCP Chat runs the user's selected locally installed CLI with that provider's local authentication. Usage, credits, and terms remain between the user and the selected provider. The relay does not proxy or share login credentials.

## Content Rendering

The Chat module includes an **extensible render subsystem** for displaying rich Markdown and Mermaid flowcharts in the transcript.

### Markdown Rendering

**Pipeline:** `string` (raw) → `MarkdownParser.Parse()` → `List<MdBlock>` → registry → `VisualElement` trees

- **MdBlock.cs** — Block model: enums `Heading`, `Paragraph`, `CodeFence`, `Mermaid`, `BulletList`, `OrderedList`, `BlockQuote`, `HorizontalRule`, `Table`, `Image` with metadata (Level, Lang, Lines, TableRows, Src/Alt).
- **MarkdownParser.cs + .Blocks.cs** — Single-pass string→blocks: fences parsed FIRST (lang==`mermaid` → Mermaid else CodeFence), `![alt](src)` standalone lines → Image blocks, table separator peek-ahead detection.
- **MarkdownInline.cs** — Rich-text escaping (angle-brackets FIRST, then inline markup): `**bold**`, `*italic*`, `` `code` ``, links `[text](url)` (renders text + dim URL), code-span protects inner stars.

**Renderers:**
- **MarkdownBlockRenderer** — dispatch 8 kinds (heading/paragraph/code/blockquote/rule/lists/table), partial files for table grid and bullet/ordered list layout
- **ImageBlockRenderer** — PNG/JPG paths/bytes → Texture2D, click opens via `EditorUtility.OpenWithDefaultApp`, textures freed on `DetachFromPanelEvent`

### Native Mermaid Flowchart Support

**Pure parse/layout stack (NO external library):**
- **MermaidGraph.cs** — POCO model: nodes (rect/round/diamond shapes), edges (with optional labels), direction (TD/LR/RL/BT)
- **MermaidParser.cs** — lines → graph or null (non-flowchart syntax → null); chained edges `A-->B-->C`, self-loops, labels non-greedy
- **MermaidLayout.cs + .Layers.cs** — Kahn topological sort + longest-path layering, pixel rects (float, no Vector2); cycle/self-loop guarded via visited-set cap; edge endpoints on node border not center. **Dynamic node sizing:** `MeasureNode(label)` calculates width from text lines + char-width estimate (fixes hardcoded 120px distortion). Bounds clamped (minW=60, maxW=280, minH=30, maxH=120) to prevent explosion on long text.
- **MermaidBlockRenderer** — `CanRender`= Mermaid kind; delegates to MermaidView; code-box fallback when TryBuild false
- **MermaidView.cs** — Absolute-positioned VE nodes + Label + edge overlay; **MANDATORY `edgeLayer.RegisterCallback<GeometryChangedEvent>(_ => edgeLayer.MarkDirtyRepaint())`** for edge redraws on resize
- **MermaidEdgePainter.cs** — Painter2D lines + arrowhead chevrons; no box-shadow, no transform (2021.3-safe)

### Extensible Registry Seam (Open/Closed Principle)

New content types = **1 new renderer file + 1 line in factory**, zero elsewhere edits.

- **IChatBlockRenderer.cs** — Interface: `bool CanRender(in MdBlock)`, `VisualElement Render(in MdBlock)`
- **ChatBlockRendererRegistry.cs** — Ordered, first-match-wins, Label fallback (never null)
- **ChatBlockRendererFactory.cs** — `CreateDefault()`: registers Mermaid + Image FIRST, MarkdownBlockRenderer LAST (catch-all)

**Future proof:** To add a 3D model preview renderer: (1) add `Model3D` to `MdBlockKind`, (2) parser maps fenced `lang=="unity-model"` → block, (3) new file `Model3DBlockRenderer : IChatBlockRenderer`, (4) one line in factory `reg.Register(new Model3DBlockRenderer())`. Done.

### Streaming → Finalize Strategy

Two-phase accumulation:
1. **Stream live** — plain text enters a Label (current behavior), accumulated into `_assistantRaw` StringBuilder
2. **Finalize on TurnDone** — `FinalizeAssistant()` clears live label, re-renders accumulated raw via `MarkdownParser.Parse()` + registry, replaces row children with rendered blocks

Called from `AppendUserBubble` + `AppendToolChip` so interrupted segments + text-between-tools each get their own bubble.

**Pinned invariant:** In `AppendOrExtendAssistant` null-branch: (1) `_assistantRaw.Clear()` FIRST, (2) create new row + label, (3) then (BOTH branches) append token. Raw is cleared exactly when a new live label begins.

### Texture Lifecycle

`ImageBlockRenderer`: `Texture2D` created from bytes → attached to `Image` VE → `DetachFromPanelEvent` callback destroys via `Object.DestroyImmediate()`. Eviction (first message dropped), finalize clears all children, OnDisable detaches all → callback fires for each texture.

### UX: Enter-to-Send + Removable Chips + Interactive Scene/Script Refs

- **EnterKeySend.cs** — Pure `Classify(KeyDownEvent)` → enum (Send/Newline/Ignore) + `InsertNewline(ref Caret)` logic (NUnit-testable); `Attach()` glue registers KeyDownEvent TrickleDown callback → Send calls `StopPropagation()` + `StopImmediatePropagation()` + `PreventDefault()` + onSend; Newline inserts `\n` at caret.
- **MCPChatWindow.Chips** partial — `AddObjChip(path)` + `CollectChipPaths()` → HashSet dedup; chip.userData=path; ✕ remove button = `_objChipStrip.Remove(chip)`. Ping moves to label on click.
- **Interactive Refs** — Chat messages can embed reference links via inline syntax `obj:/Path/To/Obj` or `script:Assets/MyScript.cs`. **ChatRefResolver** scans hierarchy at startup, **ChatRefAction** installs click/context-menu handlers (click=navigate+PingObject, Alt+click="Add to Context" → inject into input). LinkTag rendering (Unity rich-text `<link="obj:/...">`), hover tooltip, right-click menu with "Navigate" + "Add to context" options.
- **Tool-Call Grouping** — Multiple tool events from same tool call (e.g., 3 set_component_property on same object) group into 1 chip via ID tracking. Eliminates scatter when Claude chains mutations.
- **Copyable Text** — All transcript Labels have mouse selection enabled (drag select copies to clipboard). New CopyableText wrapper + CopyTextBuilder for multi-line copy blocks.

### Styling

**MCPChatWindow.uss** — ~156 lines appended: md-* classes (bubble, heading-1–6, code, code-fence, blockquote, hr, list-bullet, list-ordered, table, table-row, table-cell), mermaid-* (bubble, node-rect, node-round, node-diamond, edge-arrow), md-image + md-image-alt, obj-chip-remove. House palette: `#16161e/#1e1e2e/#2a2a44/#3a6aaa/#7aa2f7/#c0caf5/#d0d8ff`.

## Implementation Notes

### Why the Relay Sidecar

- **Domain-reload survival** — the Python relay owns the CLI process outside the Unity AppDomain.
- **One C# protocol** — Unity handles semantic commands and normalized events, not backend-specific output formats.
- **Backend isolation** — argv, authentication, environment, and resume behavior live in `backend_def.py`.
- **Reconnect safety** — the relay buffer preserves sequenced events across C# reconnects.

### macOS PATH Gotchas

- Finder-launched Unity has minimal PATH (e.g., `/usr/bin:/bin:/usr/sbin:/sbin`)
- `claude` binary typically installed in `/opt/homebrew/bin/claude` or user-local `~/.local/bin/claude`
- `BackendDef.resolve_binary()` checks the current PATH and then uses a login-shell lookup on macOS/Linux.
- Successful login-shell PATH resolution is cached; failed lookups are retried after a short TTL.
- Windows uses registry PATH entries and known user-local install directories.

### MCP Config Generation

The relay delegates scoped MCP configuration to `server/src/unity_mcp/mcp_config_writer.py`. Each `BackendDef` chooses the format and how `UNITY_MCP_PORT` is delivered. The Unity layer passes only semantic backend settings and the MCP port.

Do not duplicate backend-specific JSON/TOML or environment rules in C#.

### Interactive Questions and Permissions

The relay normalizes permission prompts and user questions into pipe-protocol events. `ToolApprovalCard` and `AskUserCard` collect the response in Unity, and `RelayBackend.SendControlResponse()` sends it back through the active relay session.

### Domain Reload Lifecycle

1. User edits a C# script in the Chat assembly or core
2. Unity detects domain reload, fires `[InitializeOnLoad]` finalizers
3. The Python relay and CLI process remain outside the Unity AppDomain
4. Domain reload completes; the Chat window reconnects to the relay
5. Pending session and event sequence state are restored

### Full-Path Chip Payload + "Show LLM payload" Inspector (Plugin v0.20.6)

Two paired changes guarantee the model receives full object/file paths and the UI can reveal the exact raw text of any sent turn.

**Full-path payload (`ChipTextInterleaver` + `AtMentionNormalizer`):**
- `ToLlmPayload`/`ToLlmText` emit each chip's `Path` (e.g. `@/Env/Player`) instead of its short `DisplayName` (`@Player`), falling back to `DisplayName` only for an orphan chip with an empty path. The display bubble still shows the short name via `ToDisplayText`.
- `AtMentionNormalizer` now builds match candidates from BOTH `DisplayName` and `Path`, sorted globally longest-first, so an echoed `@/UI Canvas/Main Camera` in the response wins over `@Main Camera` over `@Main`.
- **Reload-resume keeps the full path (task#10, plugin v0.20.7):** `DispatchTurn` caches the exact full-path `llmText` in `_sentLlmCache`; `SaveStateBeforeReload` persists it as `PendingTurnState.PendingLlmPayload` (v6 base64 header column) for in-flight saves only. `TryResumePendingTurn` re-sends `EditorStateSnapshot + PendingLlmPayload`, so a resumed turn carries the SAME full `@paths` + `[kind:path]` block as a fresh send. Pre-v6 blobs (no field) and idle saves fall back to `PendingText`; the serializer's `header.Length > 9` guard makes old blobs deserialize to `payload=""` with no crash. Idle-reload input restore is untouched.

**Always-raw inspector (`UserBubbleData` + `CopyableText`):**
- New `UserBubbleData { Display, Llm }` carries the bubble's short display text alongside the exact string sent to the model. User-bubble `userData` becomes a `UserBubbleData` whenever an `llmPayload` is threaded; it stays a bare `string` for the legacy null-payload path (assistant/tool bubbles are untouched).
- The sent-bubble right-click action is **"Show LLM payload"** (was "Show as text"); it logs `[MCP Chat] LLM payload:\n<raw>` reading `UserBubbleData.Llm`. **Copy** still returns `Display`.
- Payload is threaded for every turn type: fresh send / screenshot (`llmText`), compile-inject + approve (`displayText`, since sent == displayed), reload-resume (`sentText = EditorStateSnapshot + PendingLlmPayload`, the persisted full-path payload — see task#10 below — so the inspector reveals the state snapshot prefix AND the full @paths + `[kind:path]` block), and reload-restore (persisted `LlmPayload`). Backend-agnostic — identical for Claude and Codex.
- `TranscriptSerializer` persists a 4th base64 column `LlmPayload`; old 3-column blobs restore with `LlmPayload = null` (bare-string userData, no crash). Round-trip is idempotent.

## Known Limitations

- **ChipPath Repaint After Resume:** Object chips are persisted via `PendingTurnState` and restored after domain reload, but the chip strip UI is not repainted. The turn executes with correct context; the visual strip just shows stale paths until the next user message. This is a cosmetic UX issue; the actual turn data is correct.

## Related

- **Core Architecture:** `AI/architecture.md` (CommandRouter, TCP bridge, tools catalog)
- **TCP Bridge:** `AI/tcp-bridge.md` (4-byte framing, heartbeat, SO_KEEPALIVE)
- **MCP Server:** `AI/mcp-server.md` (Python _UnstructuredMCP(FastMCP), structured_output=False on all tools, deferred schema loading, plugin system, tool gating)
- **Changelog:** `CHANGELOG.md` (feature timeline)
- **Testing:** `AI/testing.md` (current commands and acceptance policy)
