# Chat View Architecture

In-Unity MCP Chat window: partial `MCPChatWindow`, Markdown-to-UIElements rendering, chip system for scene references, annotation overlays, and a unified relay backend.

## File Organization

### CLI Layer (Backend Abstraction)
- `Chat/CLI/IChatBackend.cs` — Backend interface used by the window
- `Chat/CLI/RelayBackend.cs` — Only C# backend implementation
- `Chat/CLI/RelayChatProcess.cs`, `RelaySpawner.cs` — Sidecar connection and lifecycle (ACP-only event dispatch)
- `Chat/CLI/BackendRegistry.cs`, `BackendConfigStore.cs` — Backend selection and project-local settings
- `Chat/CLI/ChipKindRegistry.cs` — Plugin-extensible chip display registry (provider pattern)
- `Chat/CLI/ChatTurnDriver.cs` + `Chat/CLI/Generated/ChatTurn/` — The phase of a turn and the protocol of its exits: the reducer is printed from `dsl/chat/chatturn.feature`, the driver is its one door (see agent-chat.md, Chat turn exit protocol)

### View Layer (UIElements Rendering)
- `Chat/View/MCPChatWindow.cs` — Main window lifecycle and shared state
- `Chat/View/MCPChatWindow.FlowBar.cs` — Activity animation bar + footer bar (BuildFooterBar, Send/Stop swap)
- `Chat/View/BackendSettingsForm.cs` — Per-backend settings forms (Claude/Codex/Antigravity/Kimi/OpenCode + chip display)
- `Chat/View/ChatSettingsSection.cs` — Settings panel builder (auto-scroll, timeout, per-backend foldouts, auth probe)
- `Chat/View/ChatTranscript.cs` — Message rendering + reload-survival serialization
- `Chat/View/Markdown/ChatBlockRendererRegistry.cs` — Block type → renderer dispatcher
- `Chat/View/Markdown/MarkdownParser.cs` — Pure markdown→MdBlock parse (no side effects)
- `Chat/View/Markdown/MarkdownBlockRenderer.cs` — MdBlock → UIElements (heading, code, table, etc.)
- `Chat/View/Markdown/Mermaid/MermaidBlockRenderer.cs` — Mermaid block rendering
- `Chat/View/ChipPillFactory.cs` — Unified chip pill rendering
- `Chat/CLI/ChipTextInterleaver.cs` — Interleave chip displays with plain text
- `unity-plugin/Editor/ChatHeaderAnim.cs` — Connection-state animation on the Chat Settings page (up/listen/down + ambient particles)

- `Chat/View/SessionPickerPopup.cs`, `ConversationHistoryPopup.cs` — Resume a CLI session or browse Biome history
- `Chat/View/ToolApprovalCard.cs`, `AskUserCard.cs` — Permission and question cards
- `Chat/View/Preview/` — Inline asset previews

### Shared Models
- `Chat/CLI/ChatEvent.cs` — Normalized relay event
- `Chat/CLI/InlineChipData.cs`, `InlineChipModel.cs` — User input chip data
- `Chat/CLI/ToolCallRecord.cs` — MCP tool invocation and result
- `Chat/View/ToolCards/ToolCardBase.cs` — Shared base for presentation-only tool renderers (idempotency, marker-last order, exception safety)

### Tool Cards (Presentation Renderers)
- `Chat/View/ToolCards/ScreenshotCard.cs` — `screenshot` + `screenshot_baseline` results as thumbnail preview (max 160px height); click-to-open via `ImageBlockRenderer`
- `Chat/View/ToolCards/HierarchyCard.cs` — `get_scene_tree` text-tree with depth-indented nodes; shows ≤20 nodes, "Show more" button reveals remainder; canonical object references drive click-to-select via `NavBindingHelper`
- `Chat/View/ToolCards/BashCard.cs` — `Bash` tool results: description (optional), command line, output (≤20 lines visible, "Show more" for rest); red border for non-zero exit; truncation indicator at ≥2000 chars
- `Chat/View/ToolCards/ComponentReadCard.cs` — `get_component`, `inspect`, `get_components_list` results: clickable object path, component type(s), property list (≤20 visible, "Show more" for rest); ObjectReference fields emit `&<base62>` compact refs that resolve via hierarchy navigation
- Also: `MutationDiffCard.cs`, `CodeEditDiffRenderer.cs`, `ChangeSetCard.cs`, `AgentCard.cs`, `TaskChecklistCard.cs`, `PlanStepCard.cs`

### Parsers (Result Extraction)
- `Chat/CLI/Parsers/ScreenshotResultParser.cs` — Extracts image file path from result text
- `Chat/CLI/Parsers/HierarchyResultParser.cs` — Parses text-tree into
  `HierarchyNode[]` (name, depth, inactive marker, hidden child count, object
  reference)
- `Chat/CLI/Parsers/BashArgsParser.cs` — Extracts command and description from args JSON
- `Chat/CLI/Parsers/ComponentReadArgsParser.cs` — Extracts path, component type, object list from args per tool name

## MCPChatWindow (Main Window) — Partials

| Partial | Responsibility |
|---------|-----------------|
| MCPChatWindow.cs | Lifecycle, fields, shared state, transcript construction |
| MCPChatWindow.Send.cs / MCPChatWindow.ChipInput.cs | Turn construction and send path |
| MCPChatWindow.Drain.cs / MCPChatWindow.EventHandlers.cs | Relay event draining and pending-turn recovery; each way a turn ends is detected here (or in Selector, Session, `OnDisable`) and dispatched to the chat-turn FEATURE |
| MCPChatWindow.TurnPorts.cs | The 16 effects of the chat-turn FEATURE (`IChatTurnPorts`) and the boxes they read (`_undoLabel`, `_exitEvent`, `_turnAskIds`) |
| MCPChatWindow.Selector.cs | Backend, model, and mode selection |
| MCPChatWindow.Session.cs | Session reset, resume and the session menu |
| MCPChatWindow.Chips.cs / MCPChatWindow.InlineChips.cs / MCPChatWindow.Mention.cs | Context-chip and mention workflows |
| MCPChatWindow.Approve.cs | Ask-to-Agent approval flow |
| MCPChatWindow.FlowBar.cs | Activity animation and footer controls |

**Key Fields:**
- `_backend`: Current `RelayBackend` through the `IChatBackend` interface
- `_transcript`: ChatTranscript renderer
- `_agentMode`: Agent (permission prompts auto-approved) vs Ask
- `_sentLlmCache`: Full-path payload cache (reload-survival)
- `_permConfig`: Permission UI state
- `_resumeRetryCount`: Bounded retry for compile-clean gate (max 30)
- `_turn`: `ChatTurnDriver` — owner of the phase (Idle / Sending / Receiving), of the count of open asks and of the protocol of every exit; `Phase`, `CanSend`, `Active`, `Asking` read it, `Dispatch(intent)` changes it
- `_sendBtn` / `_stopBtn`: Swapped via `OnActivityChanged` (idle shows Send, active shows Stop)

**Reload-Survival:** see [Reload-Survival](#reload-survival).

## FlowBar (MCPChatWindow.FlowBar.cs)

Active-only activity animation bar. Driven by `ArcadeAnim.ControlledSmoothLoop`.

**Elements:**
- `_flowBar` — container (`flowbar` class), `PickingMode.Ignore`, `GroupTransform` hint
- `_flowFill` — animated fill pill (`flowbar__fill`) with translate + scale + opacity
- `_flowAura` — glow halo behind fill (`flowbar__aura`)
- `_flowParticles[7]` — pooled particles; alternating `flowbar__particle--hot` / `--soft` classes

**State Machine (OnActivityChanged, the redraw of the chat-turn FEATURE, given the phase and the count of open asks):**
| Phase | CSS classes on _flowBar | Fill class |
|-------|------------------------|------------|
| Idle / asks open | none | removed |
| Sending | `flowbar--active flowbar--sending` | `flowbar__fill--sending` |
| Receiving | `flowbar--active flowbar--receiving` | `flowbar__fill--receiving` |

`OnActivityChanged` also swaps Send ↔ Stop button visibility.

**Animation (AnimateFlowBar):**
- Fill: yoyo translate (cosine) + breathing scale + opacity pulse
- Aura: offset scale/opacity pulse (180° out of phase with fill)
- Particles: gaussian wake brightening around fill lead position; per-particle drift (sin/cos)

**Footer bar:** `BuildFooterBar` and `MakeModeBtn` live in this partial. Footer contains: backend selector, model selector, Ask/Agent mode segment, plugin buttons, session menu, token readout, relay status label, context progress bar, Send/Stop buttons. Named subagents are picked with `@mention`, not in the backend selector.

## ChatTranscript

**Responsibility:** Render turn messages (user + assistant) to UIElements.

**Architecture:**
- `_entries`: List<TranscriptEntry> (reload-survival)
- `_registry`: ChatBlockRendererRegistry (dispatch MdBlock type → renderer)
- `_container`: VisualElement parent
- `_assistantBubble`: Live tail for streaming

**Key Methods:**
- `AppendUserBubble(UserMessage, llmPayload)` — Render user input with chips
- `AppendOrExtendAssistant(token)` / `FlushStreaming()` — Progressive Markdown rendering
- `AppendToolChip(...)` / `UpdateToolDetail(id, rec)` — Tool chips and cards
- `FinalizeAssistant()` — Close live tail; commit to transcript
- `SerializeForReload()` / `RestoreFromReload()` — Reload-survival

**Streaming:** Live assistant text appended to _assistantBubble; FinalizeAssistant() commits on LLM done.

**Tool Chips:** `ToolChipGrouper` collapses consecutive chips without a card renderer into a Foldout.

## Markdown Pipeline

### Parse: MarkdownParser.Parse(text) → List<MdBlock>

**Single-pass, pure (no side effects).**

**Block Types:** `Paragraph`, `Heading` (H1-H6), `CodeFence` (fenced only), `Mermaid`, `BulletList`, `OrderedList`, `BlockQuote`, `HorizontalRule`, `Table`, `Image`.

**Key Regex:**
- Fenced code: `^```(language)?` → `^```$`
- Image: `^!\[...\]\(...\)$`
- Table: `^|...|...|$` (GFM 3-row header-sep-body)

**Fence Priority:** Checked first (code blocks take precedence over other syntax).

### Render: ChatBlockRendererRegistry.RenderBlock(block) → VisualElement

**Dispatcher pattern:** the first renderer whose `CanRender` returns true wins (Mermaid, Image, then `MarkdownBlockRenderer`); otherwise a rich-text Label.

**Mermaid Diagrams:**
- Detected: ```` ```mermaid ```` fence
- Rendered: `MermaidBlockRenderer` → `MermaidView` (positioned VisualElements, edges drawn with Painter2D)
- Fallback: code box when the parser cannot read the diagram

**Code fences:** shown with a language label; there is no syntax highlighting.

**Tables:** Rendered as VisualElement grid (no native UIElements Table; built from Rows/Columns).

## Chip System

### ChipPillFactory (Unified Rendering)

**Purpose:** Single source for chip pills (references to objects and assets).

**Built-in kinds** (`ChipKindKeys`): hierarchy, scene, script, prefab, material, texture, so, folder, asset, image, model, audio, region, field, component, annotated_screenshot, agent, profile.

**Provider Model:** `IChipKindProvider` declares `Key`, `Priority`, `CanHandle`, `Create`, `IconName`, `HexColor`, `FormatPayload`, `DefaultDepth`, `BarePathExtensions`, `Navigate`, `Ping` and `AppendContextMenuItems`.

**Registration:**
```csharp
ChipKindRegistry.Register(new MyProvider());  // from [InitializeOnLoad]
```

**Markup:** a single token `[kind:ref]` in both directions; there is no closing tag.

### ChipTextInterleaver

**Purpose:** Interleave chips with plain text without double rendering. `UserMessage` holds `MessageSegment`s, each either text or one chip; `ToDisplayText` and `ToLlmPayload` produce the two forms.

## Annotation System

`Chat/View/Annotation/` is a screenshot annotation editor (`AnnotationEditorWindow`, canvas, toolbar, history). Sending adds an `annotated_screenshot` chip to the input.

## Viewers & Overlays

### Viewer Pattern

**Purpose:** Editor windows that open a referenced asset.

**Built-in Viewers:** model, sprite/image, audio and prefab windows (dispatched by file extension in `AssetViewerFactory`), plus image and Mermaid windows opened from the transcript. Inline previews come from `Chat/View/Preview/` (`PreviewBuilderRegistry`). Registration in `AssetViewerFactory` is internal.

### SceneMcpOverlay

**Purpose:** Scene View overlay panel `🧬MCP` with the controls of the region and annotation tools (mode, detail, grid snap, label, confirm, commit, cancel). The chat window receives committed regions through `SceneRegionTool.OnRegionCommitted`. See `AI/region-tool.md`.

## ToolCardBase Pattern (Read-Only Tool Rendering)

**Purpose:** Shared rendering lifecycle enforcing "content before marker" order (prevents empty cards from failed builds).

**Subclass flow:**
1. `TryBuildContent(chip, rec)` — called on each `OnUpdate` until it returns true; returns false if args are not ready; must not set the marker
2. The base sets the rendered marker LAST (after `TryBuildContent` returns true)
3. `OnAdditionalRender(chip, rec)` — called on every `OnUpdate` once the marker is set; use `RunSecondaryPass` when result data arrives separately
4. An exception in `TryBuildContent` leaves the marker unset, so the next `OnUpdate` retries

**Key fields:**
- `_renderedClass` — private CSS class set at the end (e.g. "screenshot-card-rendered", "hierarchy-rendered")
- Each card owns its page size (20 lines or entries); `ShowMoreButton.Append` reveals the rest

Built-in subclasses live under `Chat/View/ToolCards/` and register through
`ToolCardRendererRegistry`; inspect that directory for the current set.

## Common Patterns

| Pattern | File | Why |
|---------|------|-----|
| Add new block type | Markdown/MarkdownParser.cs + Markdown/MarkdownBlockRenderer.cs + ChatBlockRendererRegistry.cs / ChatBlockRendererFactory.cs | Single-pass parse + dispatch render |
| Add 3rd-party chip | ChipKindRegistry.Register(new MyProvider()) | No core edits; extensible |
| Persist chat state | ChatTranscript._entries + SerializeForReload() | Reload-survival; survives domain reload |
| Stream response | ChatTranscript._assistantBubble | Live tail; append + FinalizeAssistant() |
| Handle tool results | ChatTranscript.UpdateToolDetail(id, rec) | Card renderer, or ToolDetailBuilder as fallback |
| Add a CLI backend | Python backend registry + stream transformer, then existing settings/provider UI | Keeps CLI protocol knowledge out of C# |
| Animate activity state | MCPChatWindow.FlowBar.cs / OnActivityChanged | Drives CSS classes + particle animation from the `ChatTurnViewModel` (phase, asks) that `_turn` renders |
| Add a read-only tool card | Inherit `ToolCardBase`, implement `TryBuildContent()`, optionally `OnAdditionalRender()` | Base enforces marker-last + exception safety; register via `[InitializeOnLoad]` + `ToolCardRendererRegistry.Register()` |

## Reload-Survival

**Problem:** Domain reload clears memory; chat window loses transcript.

**Solution:** `SerializeForReload` → base64 line format in `SessionState` → `RestoreFromReload` + re-render.

**Pending turn:** what is saved and when it is re-sent is described in
[`agent-chat.md`](agent-chat.md#pending-turn-state-pendingturnstatecs).

**Circuit Breaker:** _resumeRetryCount prevents infinite loop (max 30 retries before giving up).

**Payload Cache:** `_sentLlmCache` holds the full-path LLM input and is saved in `PendingTurnState`, so the re-send is identical.

## BackendSettingsForm

Pure UIToolkit form builder — no persistence logic. Static class.

**Forms per backend:**

| Method | Backend | Fields |
|--------|---------|--------|
| `BuildClaudeForm` | Claude | Model |
| `BuildCodexForm` | Codex | Binary Path, Model |
| `BuildAntigravityForm` | Antigravity (agy) | Binary Path, Model |
| `BuildKimiForm` | Kimi | Binary Path, Model |
| `BuildOpenCodeForm` | OpenCode | Binary Path, Model, `provider/modelId` hint |
| `BuildModelPresetsForm` | each backend | Name / ID list for the model dropdown |
| `BuildChipDisplayForm` | (shared) | Allowed asset type toggles + per-kind depth/color overrides |

**Shared helper `BuildBinarySection`:** shows `ChatBinaryResolver.Resolve(binaryName)` auto-path hint (success/error class), optional install hint when not found, and an override `TextField` backed by EditorPrefs. Used by Antigravity, Kimi, OpenCode.

The `RelayBackend` start payload forwards backend ID, mode, the model selected in
the footer dropdown, MCP port, resume ID, and system prompt. The settings **Model**
fields and binary path overrides are saved but not used: set the model in the footer
dropdown; Python resolves backend binaries from the login-shell `PATH`.

## ChatSettingsSection

Builds the connection settings panel content (called by `ChatConnectionSection`).

**Layout (top to bottom):**
1. Auto-scroll toggle — `EditorPrefs` `PrefKeys.ChatAutoScroll`, default true
2. Inactivity Timeout field — clamped 30–600 s, persisted via `BackendConfigStore`
3. Claude foldout (expanded by default) — binary path hint + override, auth status probe, ANTHROPIC_API_KEY warning, **Show reasoning blocks**, `BuildClaudeForm`, model presets
4. Codex foldout (collapsed)
5. Antigravity foldout (collapsed)
6. Kimi foldout (collapsed)
7. OpenCode foldout (collapsed)
8. Context Chips foldout — `BuildChipDisplayForm`; on save calls `RefreshColorResolver` + `RefreshChipDisplay` on all open chat windows
9. @ Mention foldout — max results (3–20) and sort order
10. Plugin foldouts — one per `SettingsProviderRegistry.All` entry

**Auth probe (`ProbeAuthAsync`):** runs `claude auth status` on a ThreadPool thread (2 s timeout), updates label on main thread via `EditorApplication.delayCall`. Cancels cleanly on panel detach. Writes result to `EditorPrefs` `PrefKeys.ChatAuthStatus`.

## ChatHeaderAnim

The header animation of the Chat Settings page is described in
[`animation.md`](animation.md#connection-state-headers).

## Error Handling

| Error | File | Fix |
|-------|------|-----|
| Markdown parse fails | MarkdownParser.Parse() | Null/empty → empty list (graceful) |
| Chip provider missing | ChipKindRegistry | Fallback to plain text |
| Reload data corrupt | TranscriptSerializer | Bad lines are skipped |
| Mermaid cannot be parsed | MermaidBlockRenderer | Show the source in a code box |

---

**Related:** `AI/api-design-standards.md` (UTF-8 and response contracts),
`AI/batch.md` (tool result formatting), and `AI/agent-chat.md` (backend and
feature architecture).
