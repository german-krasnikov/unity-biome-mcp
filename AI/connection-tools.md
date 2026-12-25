# Connection Tools & Diagnostics

TCP connection management, port discovery, health checks.

## Tools

### list_connections()

**Read-only.** Show current TCP slot status.

```python
await list_connections()
# → "port 9500 | tcp:connected | stdio:alive"
```

**Returns:** `"port {N} | {tcp-status} | {stdio-status}"`. The two status
fields distinguish the Unity socket from the MCP client's stdio transport:

| Status | Meaning |
|---|---|
| `tcp:none` | The session slot has no bridge instance |
| `tcp:connected` | Unity TCP writer is live |
| `tcp:reconnecting` | No live writer; the bridge may retry |
| `tcp:failed` | Startup/reconnect grace expired |
| `tcp:dormant` / `tcp:waking` | Idle suspension or its reconnect transition |
| `stdio:alive` / `stdio:dead` | MCP client transport health |

---

### reconnect_unity

```python
await reconnect_unity(port=0)
```

**Write-idempotent.** Reconnect to Unity via TCP.

```python
# Auto-discover port from ~/.unity-biome-mcp/ports/*.port
await reconnect_unity()

# Manual port
await reconnect_unity(port=9500)
```

**Port discovery waterfall:**
1. Explicit `port` param (if > 0)
2. `UNITY_MCP_PORT` env var
3. `port` in `~/.unity-biome-mcp/cli-config.json`, when set
4. Live `.port` file whose project path is the longest prefix of `UNITY_MCP_PROJECT_DIR`, `CLAUDE_PROJECT_DIR`, or the current working directory
5. Otherwise the most recently written live `.port` file
6. Default: 9500

**Returns:** Connection status message or error.

**Post-connect behavior (on successful connection):**
- `gating.reset()` — clears session-enabled tools only when the port changes (project switch)
- `_refresh_tools_cache(bridge)` — rebuilds tool cache from current state
- `_push_catalog(bridge)` — sends the Python tool catalog to Unity
- `ctx.session.send_tool_list_changed()` — sends MCP notification, forcing client re-query of `ListTools` (no debounce; user explicitly asked for reconnect)

---

## Internal Protocol Commands

`get_aliases` and `set_client_label` are Unity TCP protocol commands, not public MCP tools. Agents must not call them directly.

### get_aliases

Returns `name=path|component|field` lines (or `name=value` for constants) from the first `PlaytestConfig` that has aliases, or `"no aliases"`. Runtime variables and `.defs` files are not included.

The middleware uses it to populate `_alias_cache`; normal tool calls then resolve `$name` values through that cache. It is allowed during compile.

---

### set_client_label

Internal connection-identification command:
- Sets `MCPServer._mainSlot.Label = label` on the C# side.
- Always allowed: registered as `alwaysAllowed` + `allowedDuringCompile`.
- Appears in disconnect logs only when the connection entry has no label from
  `client_hello`.
- Cleared when a new connection's first message is not `client_hello`.

**Called automatically** by `server_filtering._schedule_client_label` on the first
`ListTools` request of a connection. A missing name or "Claude Code" sends
nothing. A failure is logged at DEBUG and retried on a later request.

**How a connection gets its label:**

| Path | Mechanism | When used |
|------|-----------|-----------|
| `client_hello` | `UNITY_MCP_CLIENT` (read in `_build_hello()`), else `mcp`, is sent as `role` and `displayName` | Every bridge handshake |
| First `ListTools` | `_schedule_client_label` reads `client_info.name` and calls `set_client_label` | Clients other than Claude Code |

**RoleToLabel mapping (`ClientConnectionHandler.cs`):** used when a connection
sends a `role` without a `displayName`. The Python bridge always sends a
`displayName`, which becomes the label.

| Role string | Label |
|-------------|-------|
| `mcp` | Claude Code session |
| `chat-relay` | Chat relay |
| `codex` | Codex session |
| `cursor` | Cursor session |
| `windsurf` | Windsurf session |
| `claude-desktop` | Claude Desktop session |

Unrecognized non-empty role strings are used as their own label.

---

### mcp_status()

**Read-only.** One status report from both sides. It answers even when Unity is
unreachable.

| Field | Meaning |
|---|---|
| `liveness` | Bridge status (see [`tcp-bridge.md`](tcp-bridge.md)), or `connected-stalled` when the socket is open but Unity does not answer |
| `unity_status` | `reachable` or `unreachable` |
| `pid_alive`, `last_contact_s` | Editor process and last successful contact |
| `ping_fail`, `ping_stall`, `queue_depth` | Heartbeat failures and waiting requests |
| `python_version` | Version of the server package |

When Unity answers, the report also carries its status lines: scene, dirty flag,
play and compile state, port, alias count, read-only flag, plugin and protocol
versions.

### diagnose()

Returns one verdict for the compile and reload state, for example `CLEAN-LIVE`,
`FAIL:<code>`, `STALE-DOMAIN`, `WEDGE-ENGINE` or `UNKNOWN`. The full list is the
docstring of `server/src/unity_mcp/tools/diagnose.py`.

---

### doctor(fix: bool = False)

**Diagnosis only unless `fix=True`.** Health diagnostics with optional auto-fix. The MCP annotation marks it as a write tool; a read-only server blocks `fix=True`.

```python
# Diagnosis only
result = await doctor()

# Remove confirmed stale discovery/lock files while running the health checks
result = await doctor(fix=True)
```

**5 Checks:**

| Check | Tests | Auto-fix? |
|-------|-------|-----------|
| `python_version` | Python ≥ 3.14 | ❌ Manual: Install Python 3.14+ |
| `port_file` | ~/.unity-biome-mcp/ports/*.port exist + PIDs alive | ✅ Remove stale files, report if none live |
| `lockfile` | ~/.unity-biome-mcp/*.lock holds live PID | ✅ Clean stale files |
| `tcp_connection` | A TCP connection to the discovered port can be opened | ❌ Diagnostic only |
| `unity_state` | The direct TCP `diagnose` response reports a healthy editor state | ❌ Diagnostic only |

**Returns:** Formatted report with summary + details.

---

## Port Discovery

The canonical order is documented once under
[`reconnect_unity`](#reconnect_unity). Discovery files contain the
port and project identity recorded by Unity; do not select the first file from
the directory when multiple Editors are open.

---

## Troubleshooting Cheatsheet

### "No connections"

1. **Is Unity running?**
   ```bash
   lsof -i :9500  # check port bound
   ```

2. **Plugin installed?**
   - Open Unity → `🧬MCP → Setup Wizard` and confirm the package is loaded
   - Check the project Package Manager entry for `com.unity-biome-mcp.editor`

3. **Port file stale?**
   ```python
   await doctor(fix=True)  # removes confirmed stale discovery files
   ```

4. **Firewall blocking?**
   ```bash
   # Test socket locally (127.0.0.1 only)
   python3 -c "
   import socket
   s = socket.socket(); s.connect(('127.0.0.1', 9500))
   print('OK'); s.close()
   "
   ```

### "Connected but commands hang"

1. **Classify the connection and reload state:**
   ```python
   await diagnose()
   ```

2. **Cross-check errors if the verdict is unexpected:**
   ```python
   await get_console_logs(level='error')
   ```

3. **Reconnect only when diagnostics identify a connection problem:**
   ```python
   await reconnect_unity()
   ```

### "Stale assembly / tests fail but compile clean"

Use the canonical reload sequence:

```python
await sync_compilation()
```

`sync_compilation` refreshes assets, waits for compilation/domain reload, and invokes
the recovery ladder when the assembly stays stale. Run tests only after it
returns a clean result. If it returns `STOP:`, `REIMPORT-NEEDED:`, or
`MANUAL-REQUIRED:`, continue with the constraints in
`AI/reload-reference.md`.

### "Repeated reconnect failures"

One common cause is a stale discovery entry after the Editor exits. Confirm the
diagnosis before deleting discovery files.

**Fix:** Confirm the discovery entries are stale, then use:

```python
await doctor(fix=True)
await reconnect_unity()
```

### "Multiple Unity instances, wrong port"

1. **Set explicitly:**
   ```bash
   export UNITY_MCP_PORT=9501
   ```

2. **Or discover by project name:**
   ```bash
   # Lists all active instances with ports
   ls -la ~/.unity-biome-mcp/ports/
   cat ~/.unity-biome-mcp/ports/*.port  # file name = port; line 1 = Unity PID; line 2 = project path
   ```

3. **Then reconnect:**
   ```python
   await reconnect_unity(port=9501)
   ```

---

## Connection Slot Architecture

Each MCP server process has one `ConnectionSlot` with one TCP socket to one Unity
instance. Heartbeat, reconnect backoff, retry, timeouts and the client slots of the
Unity listeners are owned by [`tcp-bridge.md`](tcp-bridge.md).

Tool calls do not invoke `list_connections()` first. Python-only discovery and
session helpers do not necessarily touch the socket. Use `reconnect_unity()` only
after you diagnosed the target port.

**See also:** `CONTRIBUTING.md` (server and test commands) and
`AI/reload-reference.md` (domain reload strategy).
