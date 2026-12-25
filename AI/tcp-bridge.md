# Feature: TCP Bridge

## Overview

TCP communication between Python MCP Server and Unity Editor Plugin. Includes heartbeat-driven reconnects, compile state probing, one Python connection slot per MCP session, and the server lockfile.

## Architecture (for Architect)

```
Python (AsyncIO)                          C# (Unity)
┌────────────────────┐                   ┌──────────────────┐
│ ConnectionSlot     │                   │ MCPServer         │
│  └─ UnityBridge    │ ←── TCP:9500 ──→ │  ├─ HandleClient  │
│                     │                   │  ├─ ProcessQueue  │
│ CompileStateProbe   │                   │  ├─ PortDiscovery │
│ Lockfile (fcntl)    │                   │  └─ StateFile     │
│ CrashLogger         │                   │                   │
│ Heartbeat (15s/5s/  │                   │ going_away event  │
│   2s, reconnect)    │                   │ SO_KEEPALIVE      │
│                     │                   │ Per-cmd timeouts  │
└────────────────────┘                   └──────────────────┘
```

### Protocol

```
[4 bytes: uint32 BE length][UTF-8 JSON payload]
```

Max message size: 10MB (1 MB on the reload listener).

### Request Format

```json
{"id": "a1b2", "cmd": "get_hierarchy", "args": {"depth": 3}, "op_id": "<uuid>"}
```

Unity receives wire names; `tool_names.editor_payload` translates the public tool
name (here `get_scene_tree`).

### Response Format

```json
{"id": "a1b2", "ok": true, "data": "..."}
{"id": "a1b2", "ok": false, "err": "Not found"}
{"id": "a1b2", "ok": false, "err": "...", "retry": 2000}
```

`retry` is a busy hint in milliseconds. A response that writes a file also carries
`"file"` with its path.

### Event Frame (server → client, no id)

```json
{"ev": "going_away", "reason": "domain_reload"}
```

### Handshake: client_hello

The bridge sends `client_hello` on reconnect, and on the first connect when it
knows the expected project path.

- Request: `role`, `sessionId`, `lockToken`, `bridgePid`, `bridgeParentPid`,
  `agentId`, `displayName`, `bridgeVersion`, `cwd`, `startedAtUtc`, `chatMode`.
- Response: `"data":"pong"`, `helloVersion: 2`, `version`
  (`proto:3|plugin:<version>|stamp:<domain stamp>`), `projectPath`, `projectId`.
- Capacity rejection: `{"error":"CLIENT_CAPACITY_BUSY","capacity":8,"active":8,"retry_after_seconds":5}`.

A response without `helloVersion` falls back to a project check and `get_version`.
The protocol version is 3. If Unity is newer, the connection fails and asks for a
server upgrade. If Python is newer, it logs a warning.

### Command: search_context

**Purpose:** Return searchable scene objects and assets for MCP dynamic resource registration and chat mention indexing.

**Request:**
```json
{"id": "abc123", "cmd": "search_context", "args": {"query": "", "limit": 200, "types": null}}
```

**Args:**
- `query` (string, optional): filter text (empty = all)
- `limit` (int, optional): max results returned (default 30, capped at 200)
- `types` (string, optional): restrict to type codes (`"go"` for GameObjects only, or comma-separated: `"go,cs,pfb"`)

**Response Format (TSV):**
```
go	/Root/Player	Player
cs	Assets/Scripts/Player.cs	Player
pfb	Assets/Prefabs/Enemy	Enemy
mat	Assets/Materials/Default	Default
so	Assets/Config/Settings	Settings
```

Columns:
1. Type code: `go` (GameObject), `cs` (C# script), `pfb` (prefab), `mat` (material), `so` (scriptable object), `scene`, `tex`, `model`, `audio`, `anim`, `shader`, `folder`, `asset`
2. Path: hierarchy path (for go), asset path (for others)
3. Display name: friendly label

**Usage:** Python MCP Server calls this during `refresh_dynamic()` to populate the `biome://` resource catalog.

## Implementation Notes (for Developer)

### Python Client (bridge/__init__.py + bridge/heartbeat.py)

**UnityBridge** — single TCP connection to one Unity instance.

Current invariants:

- `BridgeState` is `DISCONNECTED`, `CONNECTED`, `DOMAIN_RELOADING`, `FAILED`,
  `DORMANT`, or `WAKING`. The user-facing status values are listed below.
- `send()` queues requests through one serial consumer. Each request carries an
  operation ID; a retry after a committed write carries `retry_op_id` so Unity
  can suppress duplicate execution.
- `DomainReloadTracker` marks a `going_away` event for up to 90 seconds and is
  cleared by a successful response or reconnect. A new send that is not
  retry-safe fails fast while that marker is active; callers use `sync_compilation` for the compile/reload
  lifecycle instead of waiting inside an unrelated tool call.
- `RetryPolicy` permits retries only for commands classified retry-safe. Busy or
  connection-refused attempts use bounded 2/4/8-second delays; an ordinary
  transient failure receives one grace retry. `SESSION_TIMEOUT` bounds the
  complete request lifecycle. A frame the writer has accepted (SENT) is never
  resent for a command that is not retry-safe. Why a failed send retries or
  stops is the generated decisions `retryGate` and `retryReason`
  (`dsl/decisions/retry.logic`); `bridge/retry.py` reads the facts and keeps the
  delays. When a SENT command cannot be resent, the caller gets
  `UncertainDeliveryError`.
- Connected bridges ping every 15 seconds with a 5-second ping timeout. The
  connection lock serializes ping and request write/read cycles. Protocol
  mismatch or a dead socket closes immediately; repeated timeouts from a live
  process use the bounded stall policy.
- A disconnected heartbeat polls after 1 second during a reload that shows no
  busy signal, 5 seconds when Unity is busy and 2 seconds otherwise. Reconnect attempts have a separate 5-to-60-second
  exponential cooldown with jitter, except for expected domain reloads (PlayMode
  enter/exit), which use 1-second backoff for faster reconnect. `DORMANT`
  disables heartbeat reconnect; the next request transitions through `WAKING`.
- Reconnect candidates must prove the expected project and protocol version.
  A live PID/port pin is reused only while it still identifies that project;
  refusal or identity mismatch returns to project-aware discovery.
- **EditorIdentity (MCP-SESS-024):** Immutable project_id + project_path captured
  on first successful handshake; raises SessionIdentityMismatch if a reconnect
  lands on a different project. Prevents silent cross-project mutation.
- **CommandLedger (MCP-TRANS-008):** Persistent op_id → (status, result) tracking
  survives transport disconnect and caller timeout. `get_command_status(op_id)`
  returns the recorded state after a disconnect.
  CommandStatus FSM: NOT_FOUND → SENT → ACCEPTED → COMPLETED|FAILED. TTL-based
  cleanup (300s) prevents unbounded memory growth.
- **CapacityBusyError (MCP-CAP-025):** Typed rejection when Unity TCP server is
  at MaxClients capacity; includes retry_after_seconds hint and capacity/active counts.
  Retryable: Python waits `retry_after_seconds` and tries again within the retry
  budget.
- Sockets use `TCP_NODELAY` and `SO_KEEPALIVE`. `close()` atomically detaches the
  reader/writer and uses the platform-appropriate shutdown direction.

### ConnectionSlot (connection_slot.py)

Single-connection manager (replaces former multi-connection BridgeManager):
- `connect(port, host)` — create/connect a bridge (closes previous if any)
- `close()` — stop heartbeat and close bridge
- `bridge` property — the single UnityBridge instance
- `connected` property — shortcut for bridge.connected
- `status` property (v0.78.10) — delegates to `bridge.status`; returns `"disconnected"` when bridge is None
- No `reconnect()` method — reconnection handled by UnityBridge heartbeat loop

**UnityBridge.status (v0.78.10):** Semantic connection state for user-facing display:
- `"connected"` — writer is open and not closing
- `"domain-reloading"` — `BridgeState.DOMAIN_RELOADING`
- `"disconnected"` — `BridgeState.FAILED` (startup grace expired)
- `"dormant"` — idle suspension intentionally closed the TCP connection
- `"waking"` — an incoming request is reconnecting a dormant bridge
- `"reconnecting"` — all other states (attempting reconnect)

`mcp_status` reports this value as `liveness`. `list_connections` shows the
separate `transport_status` (`tcp:*`), see
[`connection-tools.md`](connection-tools.md).

### Port Discovery & TCP Probe (server_filtering.py)

Port discovery reads `~/.unity-biome-mcp/ports/{port}.port` files (line 1 = Unity PID, line 2 = project path). `read_unity_port()` delegates to biome-mcp `ConnectionResolver`; the candidate order is the waterfall in [connection-tools.md](connection-tools.md#reconnect_unity). Discovery does not TCP-probe candidates; liveness is the PID check. `_tcp_probe` is used only by the 30-second phantom sweep (`heartbeat.py` → `cleanup_stale_port_files(tcp_probe=True)`).

`is_pid_alive(pid)` is the cross-platform liveness check (Windows:
OpenProcess/CloseHandle; Unix: `os.kill(pid, 0)`).

**Legacy directory:** `main()` renames `~/.unity-mcp` to `~/.unity-biome-mcp` when
only the old one exists. Lock-file helpers that use `paths.iter_port_files` also
read legacy port files; connection discovery does not.

### CompileStateProbe (compile_state.py)

Simplified detector for Unity C# compile/domain-reload:
- **State file**: reads `~/.unity-biome-mcp/state/port-{port}.state` via `unity_state.py`; `compiling`, `reloading` and `restarting` count as busy
- `is_process_dead()` — cross-checks PID from port file
- `has_strong_busy_signal()` — state file (authoritative) then lock file fallback
- `_lock_file_exists()` — checks Unity's BeeDriver Lock file

### Session Presence Locks (lockfile.py)

Each MCP session owns
`~/.unity-biome-mcp/server-{port}-{pid}.lock`:
- Multiple sessions can coexist on the same Unity port.
- The process takes a non-blocking lock on its own presence file.
- `phantom_cleaner.cleanup_stale_locks()` deletes files whose PID is no longer alive.
- Lock acquisition and cleanup signal no process. Separately, server startup
  stops duplicate and orphaned MCP servers, see
  [`mcp-server.md`](mcp-server.md#duplicate-server-cleanup).
- Windows locks a sentinel byte; POSIX uses `flock`.

### Crash Logging (crash_log.py)

Append-only JSONL crash log for unhandled exceptions:
- `log_crash(exc, *, log_dir=None)`: module-level function that writes `{"ev":"crash", "exc":"Type", "msg":"...", "tb":"...", "t":timestamp}` to `crash.jsonl` (defaults to `~/.unity-biome-mcp/crash.jsonl`)
- Auto-creates parent dir, silent on I/O failures
- Integrated into `main()`: outer try/except catches `BaseException` → calls `log_crash()` → re-raises (preserves clean shutdown for `KeyboardInterrupt`, `SystemExit`, EPIPE)
- **CrashLogger class**: JSONL append-only logger with rotation (500 entries max, 15MB size limit) — logs disconnect, reconnect events (older feature). Separate from module-level `log_crash()` used for unhandled server exceptions.

### Parent PID Monitoring (bridge/heartbeat.py)

The heartbeat also watches the parent process. See
[`mcp-server.md`](mcp-server.md#idle-watchdog-and-orphan-exit).

### C# Server (MCPServer.cs)

- **Main TCP listener** on port 9500 (configurable via `UNITY_MCP_PORT` env var)
- **Chat TCP listener** on port 9501 (or `main_port + 1`; configurable via `UNITY_MCP_CHAT_PORT` env var) — separate connection for in-Unity chat
- **Reload TCP listener** (independent package `com.unity-biome-mcp.reload`): `UNITY_MCP_RELOAD_PORT`, else the cached `reloadPort`, else the first free port from main port + 2. It has no client cap and drops a message over 1 MB
- **State file** written to `~/.unity-biome-mcp/state/port-{port}.state` with format: `state\ntimestamp\npid\nepoch` (e.g., "ready", "compiling", "reloading", "compile_failed")
- Max message size on the main and chat listeners: 10MB
- SO_KEEPALIVE with platform-specific tuning (idle=60s, interval=10s, count=3; relaxed from 10s/5s to survive macOS App Nap timer coalescing)
- **Windows `LingerOption(true, 0)` (v1.0.2, `#if UNITY_EDITOR_WIN`):** Set on every accepted client socket in `ClientConnectionHandler.cs`; `ClientSlot.cs` also sets it, on every platform, when it closes a client. Sends RST on `Dispose()` instead of FIN, preventing TIME_WAIT accumulation. Required because the Windows listener uses `ExclusiveAddressUse`, which blocks rebind if any local socket is in TIME_WAIT — a domain reload disconnect could leave a socket in TIME_WAIT and prevent the server from restarting on the same port.
- **Address reuse:** macOS and Linux set SO_REUSEADDR; macOS also sets SO_REUSEPORT. Windows uses `ExclusiveAddressUse`.
- The main and chat listeners have 8 client slots each. When all are taken, a new client receives `CLIENT_CAPACITY_BUSY` and is closed; connected clients are not touched.
- Client generation tracking: prevents stale handlers from clearing shared state
- Lifecycle hardening: `IsRunning` property guarded with try/catch for ObjectDisposedException; `Stop()` wraps listener teardown with try/catch; `OnBeforeReload()` wrapped with try/catch
- Socket shutdown: `Shutdown(Both)` before `Stop()` in OnBeforeReload and Stop (TCP_NODELAY + shutdown both directions → faster port release)

**Bind retry:**
- Main listener: up to 6 attempts on the configured port, then 1 fallback port.
  Base delay 600 ms on Windows, 400 ms on macOS/Linux.
- Chat listener: 3 attempts plus 1 fallback, 300 ms base delay.
- Linear backoff: `delay × (attempt + 1)`
- Socket teardown uses `SO_LINGER(0)` to send RST instead of FIN, avoiding
  TIME_WAIT on Windows (prevents rebind failures during rapid reload cycles)

**KillPhantoms:** `MCPServer.KillPhantoms()` is an explicit status-menu action.
It asks each `ClientSlot` to close inactive client entries while holding the
slot lock. It does not scan PID lockfiles or run automatically at startup.

**Watchdog:**
- Separate `EditorApplication.update` callback (WatchdogTick)
- Monitors server liveness, restarts if dead within 5 seconds
- Properly unregistered in Stop(), OnQuit(), OnBeforeReload()
- Re-registered in StartAsync() before the bind

**Port discovery:**
- Writes `~/.unity-biome-mcp/ports/{port}.port` (line 1 PID, line 2 project path, line 3 project name) and `{chatPort}.chat-port`
- Does not delete peer port files; the Python phantom sweep removes those whose PID is dead. It runs at server startup and, while disconnected, at most every 30 s (`PORT_SWEEP_INTERVAL_S`)
- Python auto-discovers port from these files
- Unity chooses its own port from `UNITY_MCP_PORT`, then `ProjectSettings/MCPSettings.json`, then `Library/MCP_Port.json`, then the first free port from 9500

**State file:**
- Writes `~/.unity-biome-mcp/state/port-{port}.state`
- A compilation start writes `compiling`. A failed compilation writes
  `compile_failed`; a successful compilation deliberately remains `compiling`
  until the reloaded server binds and `StartAsync` writes `ready`.
- Reload and bind lifecycle paths also write `reloading` and `bind_failed`.

**Domain reload handling (OnBeforeReload):**
1. Sets `_shuttingDown = true`
2. Writes "reloading" to state file
3. Sends `{"ev":"going_away","reason":"domain_reload"}` synchronously
4. Cancels CTS tokens, closes client + listener
5. Does NOT delete port file (port survives reload)
6. Re-starts via `[InitializeOnLoad]` static ctor `delayCall` after reload

**Fast-path commands** (bypass main thread dispatch):
- `client_hello`, `ping`, `get_version`, `status`, `get_enabled_tools`

### Timeout Layers

| Layer | Current contract |
|---|---|
| Python retry session | `SESSION_TIMEOUT=120s`, override with `UNITY_MCP_SESSION_TIMEOUT`; checked between attempts |
| Typed wrapper response wait | Tool-specific: for example `execute_batch` defaults to 75s and `run_playtest` waits for its internal timeout plus a 20s transport buffer |
| Unity request deadline | `run_tests`/`run_playtest`: 130s; `batch`: 65s; `wait_until`/`move_to`/`test_step`: 30s; `ask_user`: 300s; default: 25s |
| Operation-internal timeout | Passed in command arguments; it cannot extend the Unity request deadline |

The heartbeat uses a separate 15s ping interval and does not replace command
timeouts. Its disconnected-startup guard is not a tool-call deadline.

Batch timeout and atomic rollback: [`batch.md`](batch.md). Durable test runs:
[`testing.md`](testing.md) and [`architecture.md`](architecture.md).

## Code Locations

- Python bridge: `server/src/unity_mcp/bridge/__init__.py` (UnityBridge TCP client, BridgeState, should_retry())
- Python bridge heartbeat: `server/src/unity_mcp/bridge/heartbeat.py` (HeartbeatMixin, 15s ping loop, startup grace deadline, hard deadline)
- Python domain reload tracker: `server/src/unity_mcp/reload/reload_state.py` (DomainReloadTracker, 90s expiry)
- Python connection slot: `server/src/unity_mcp/bridge/connection_slot.py`
- Python compile probe: `server/src/unity_mcp/reload/compile_state.py`
- Python unity state: `server/src/unity_mcp/bridge/unity_state.py`
- Python lockfile: `server/src/unity_mcp/bridge/lockfile.py` (presence locks and port-file reads)
- Python crash log: `server/src/unity_mcp/bridge/crash_log.py`
- Python server filtering: `server/src/unity_mcp/server_filtering.py` (list filtering and port discovery)
- Python server wrapper: `server/src/unity_mcp/server.py` (main() crash handler)
- C#: `unity-plugin/Editor/CommandRouter.cs`, `unity-plugin/Editor/MCPServer.cs` (bind retry, state file, SubState), `unity-plugin/Editor/PortFileManager.cs` (thread-safe SaveRuntimePorts overload), `unity-plugin/Editor/BatchHelper.cs` (batch execution)
- Tests: see the source-backed [Tests](#tests) section and `AI/testing.md`.

## Reconnection Strategy

Unity domain reload closes the socket. Recovery is coordinated by the event,
state file, heartbeat, and project-aware port discovery:

1. Unity writes `reloading`, sends `going_away`, and closes the listener.
2. Python marks `DomainReloadTracker`, closes the socket, and fails new sends
   fast while the marker is active.
3. The disconnected heartbeat uses compile state only to choose its polling
   delay. The reconnect cooldown prevents concurrent retry storms.
4. A candidate must pass project identity and protocol checks before the bridge
   swaps its reader/writer pair and clears the reload marker.
5. Reconnect callbacks refresh the Unity tool cache and other session state.

Each Python process owns a per-PID presence lock. Multiple MCP sessions may use
the same Unity port; lock acquisition rejects only a duplicate from the same
PID, and stale dead-PID files are removed without terminating processes.

```
send(cmd, args, timeout=30.0)
  → enqueue one operation-id-bearing request
  → serial consumer writes frame and awaits the matching response
  → a written frame is resent only when the command is retry-safe
  
_heartbeat_loop():
  when connected:
    → await 15s
    → skip if lock held (RPC in progress)
    → _raw_ping(timeout=5s), with response-ID validation
    → dead socket/protocol mismatch closes immediately
    → live-process timeouts use the bounded stall policy
  when dormant:
    → do not reconnect until a request transitions the bridge to waking
  when disconnected:
    → await 1s (reload, not busy), 5s (probe busy) or 2s (idle)
    → reconnect only after the current 5–60s cooldown
```

## Tests

Python coverage is split by responsibility under `server/tests/bridge/test_bridge*.py`,
with focused lifecycle coverage in `server/tests/bridge/test_connection_slot.py`,
`server/tests/bridge/test_heartbeat.py`, `server/tests/config/test_lockfile.py`, and
`server/tests/bridge/test_parent_death.py`. Unity-side framing, connection,
and startup behavior is covered by `unity-plugin/Editor/Tests/ClientConnectionHandlerTests.cs`,
`MCPServerSplitTests.cs`, and `MCPServerStartGuardTests.cs`.

Use [`AI/testing.md`](testing.md) for current commands and acceptance policy.
Do not copy test names or counts into this protocol document.
## Review Checklist (for Reviewer)

- [ ] Big-endian byte order (4-byte prefix)
- [ ] Max message size validation (10MB both sides)
- [ ] Lock on Python writes (asyncio.Lock)
- [ ] NoDelay = true on both sides
- [ ] SO_KEEPALIVE configured (idle=60s, interval=10s, count=3; ~90s dead peer detect; relaxed from 10s/5s to survive App Nap)
- [ ] Domain reload expiry window (90s)
- [ ] Main thread dispatch via ConcurrentQueue
- [ ] Graceful shutdown (going_away event before close)
- [ ] Heartbeat reconnect logic correct
- [ ] Lockfile released on shutdown
- [ ] Port file cleaned up on exit
- [ ] State file written before compile/reload
- [ ] Heartbeat interval (15s) appropriate
- [ ] Reconnect cooldown (5s minimum by default) prevents thrashing
- [ ] Lifecycle guards: IsRunning, Stop(), OnBeforeReload() all try/catch protected

## Related

- MCP Server: `AI/mcp-server.md`
- Architecture: `AI/architecture.md`
