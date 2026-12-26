from unity_mcp._preflight import run_preflight

run_preflight()

import asyncio
import contextlib
import logging
import os
import threading
import time

os.environ.setdefault("UNITY_MCP_DISTILL", "1")
log = logging.getLogger("unity_mcp.server")

# SIGTERM graceful shutdown state — populated from lifespan, read by signal handler.
_sigterm_state: dict = {"loop": None, "task": None, "requested": False, "lock_fd": None}


def _handle_sigterm(signum, frame) -> None:
    """SIGTERM handler: release lockfile synchronously, then os._exit(0).

    Extracted to module level so it can be unit-tested without running main().
    The async lifespan finally cannot be used — anyio's stdio_server blocks on
    to_thread.run_sync(readline, cancellable=False), which ignores task
    cancellation while stdin is open.
    """
    if _sigterm_state["requested"]:
        return
    _sigterm_state["requested"] = True
    lock_fd = _sigterm_state.get("lock_fd")
    if lock_fd is not None:
        with contextlib.suppress(Exception):
            release_lock(lock_fd)
        _sigterm_state["lock_fd"] = None
    os._exit(0)

# --- Idle watchdog ---
_last_useful_activity: float = time.monotonic()
_last_transport_activity: float = time.monotonic()
_in_flight_count: int = 0
_reconnect_bg_tasks: set[asyncio.Task] = set()


def _touch_useful_activity() -> None:
    """Update last-useful-activity timestamp. Called before every MCP tool dispatch."""
    global _last_useful_activity
    _last_useful_activity = time.monotonic()


def _touch_transport_activity() -> None:
    """Update last-transport-activity timestamp. Called on heartbeat pings."""
    global _last_transport_activity
    _last_transport_activity = time.monotonic()


# Backward-compat alias — some tests and callers use the old name.
_touch_activity = _touch_useful_activity

_watchdog_stop: threading.Event = threading.Event()


def _start_idle_watchdog() -> threading.Thread | None:
    """Start daemon thread that exits after idle timeout. Returns None if both timeouts are 0.

    UNITY_MCP_IDLE_TIMEOUT     — orphan path: exit only when parent is dead (GlobalConfig).
    UNITY_MCP_USEFUL_IDLE_TIMEOUT — subagent path: exit regardless of parent (default 0 = off).
    Config is reloaded every 10 cycles (~300s) to pick up runtime changes.
    """
    from .global_config import GlobalConfig
    config = GlobalConfig.load()
    timeout, _ = config.effective_idle_timeout_s()
    try:
        subagent_timeout = int(os.environ.get("UNITY_MCP_USEFUL_IDLE_TIMEOUT", "0"))
    except ValueError:
        subagent_timeout = 0
    if timeout <= 0 and subagent_timeout <= 0:
        return None

    _watchdog_stop.clear()

    def _loop():
        nonlocal config
        cycle_count = 0
        # N2: check stop event for clean exit in tests (no unhandled exception warnings).
        while not _watchdog_stop.is_set():
            time.sleep(30)
            if _watchdog_stop.is_set():
                return
            cycle_count += 1
            if cycle_count % 10 == 0:
                config = GlobalConfig.load()
            if _in_flight_count > 0:
                continue  # in-flight guard: don't count idle while a tool call is running
            idle = time.monotonic() - _last_useful_activity
            loop_timeout, _ = config.effective_idle_timeout_s()
            # Path A: subagent timeout — exits regardless of parent liveness.
            if subagent_timeout > 0 and idle > subagent_timeout:
                log.warning("idle watchdog: subagent idle=%.0fs >= useful_timeout=%ds, exiting", idle, subagent_timeout)
                logging.shutdown()
                os._exit(0)
            # Path B: orphan — exit only when parent is dead.
            if loop_timeout > 0 and idle > loop_timeout:
                from .bridge_heartbeat import _ORIGINAL_PPID
                if os.getppid() == _ORIGINAL_PPID:
                    auto_suspend, _ = config.effective_auto_suspend()
                    if auto_suspend:
                        _schedule_dormant(idle, loop_timeout)
                    continue  # parent alive — don't kill; remain as orphan-reaper only
                log.warning("idle watchdog: parent dead + idle=%.0fs >= timeout=%ds, exiting", idle, loop_timeout)
                logging.shutdown()
                os._exit(0)

    t = threading.Thread(target=_loop, daemon=True, name="unity-biome-mcp-idle-watchdog")
    t.start()
    return t


def _schedule_dormant(idle: float, timeout: float) -> None:
    """Schedule bridge suspension on the asyncio event loop (called from watchdog thread)."""
    loop = _sigterm_state.get("loop")
    if loop is None or not loop.is_running():
        return

    async def _do_dormant() -> None:
        if time.monotonic() - _last_useful_activity < timeout:
            return  # TOCTOU guard: fresh activity arrived since the watchdog woke
        b = slot.bridge if slot else None
        if b is None or not b.connected:
            return
        suspended = await b.suspend()
        if suspended:
            log.info("bridge dormant after %.0fs idle", idle)

    asyncio.run_coroutine_threadsafe(_do_dormant(), loop)


from contextlib import asynccontextmanager, suppress

from biome_mcp.mcp.compose import inject_descriptions, inject_extras
from biome_mcp.models.result import CommandResult, CommandStatus
from fastmcp.exceptions import ToolError
from pydantic.json_schema import GenerateJsonSchema

from . import __version__
from .tools._param_descriptions import _COMMON, PARAM_DESCRIPTIONS, PARAM_SCHEMA_EXTRAS


def _force_additional_properties_false(tool_name: str, schema: dict) -> None:
    """additionalProperties=False for every tool with a declared properties object,
    including an empty one ({}) for a zero-param tool.

    biome-mcp's forbid_extra_properties skips an empty dict (a truthiness check), which
    would silently disable CompactMCP's reject_unknown_args guard for zero-param tools --
    the pre-migration postprocess_schema set it unconditionally whenever properties was
    present (even empty), so this keeps that exact contract instead.
    """
    if schema.get("properties") is not None:
        schema.setdefault("additionalProperties", False)

def _preserve_schema_titles(tool_name: str, schema: dict) -> None:
    """Restore the existing Unity catalog labels omitted by FastMCP's schema pruning."""
    schema.setdefault("title", f"{tool_name}Arguments")
    generator = GenerateJsonSchema()
    for name, parameter in schema.get("properties", {}).items():
        parameter.setdefault("title", generator.get_title_from_name(name))


from .connection_slot import ConnectionSlot
from .decisions.guard_facts import Verdict, guard_verdict
from .errors import UnityUnavailableError
from .lockfile import acquire_lock, cleanup_stale_locks, release_lock, write_lock_metadata
from .mcp_server import UnityMCP
from .middleware import Middleware, wrap_send
from .middleware_pipeline import _strip_flags
from .plugins import load_plugins
from .server_filtering import (
    _strip_deferred_schemas,  # noqa: F401  # re-exported; tests import from unity_mcp.server
    install_list_tools_filter,
)
from .server_filtering import (
    discover_port_with_retry as _discover_port_with_retry,
)
from .server_filtering import (
    filter_tools as _filter_tools_pure,
)
from .server_filtering import (
    push_catalog as _push_catalog,
)
from .server_filtering import (
    read_unity_port as _read_unity_port,
)
from .server_lifespan import build_middleware, init_budget, wire_circuit_breaker
from .tool_names import public_name, public_tool_names
from .tools import register_all
from .tools.animation import animation, animator, particle, timeline  # noqa: F401
from .tools.animator_intent_tool import animator_intent  # noqa: F401
from .tools.asset import asset, get_enabled_tools, material, prefab, project_settings, scriptable_object  # noqa: F401
from .tools.autobatch import configure_objects, set_properties, setup_objects  # noqa: F401
from .tools.batch import execute_batch, references, validate_references  # noqa: F401
from .tools.code_intel import compile_preflight  # noqa: F401
from .tools.codegen import auto_fix, execute_code, get_schema, smart_build  # noqa: F401
from .tools.connection import list_connections, reconnect_unity  # noqa: F401
from .tools.console import get_compile_errors, get_console_logs, recompile  # noqa: F401
from .tools.editor_control import checkpoint, editor  # noqa: F401
from .tools.meta import discover_tools, doctor, resolve_tool_schema, set_llm_config  # noqa: F401
from .tools.metrics_tool import get_metrics  # noqa: F401
from .tools.objects import (  # noqa: F401
    create_node,
    delete_node,
    describe_node,
    find_nodes,
    get_component,
    inspect,
    list_components,
    manage_component,
    object_diff,
    reparent_node,
    set_active,
    set_component_property,
    set_material,
    set_property_delta,
    set_sibling_index,
    unwire_event,
    wire_event,
)
from .tools.runtime import (  # noqa: F401
    export_playtest_aliases_to_defs,
    invoke_method,
    lint_playtest,
    lint_playtest_suite,
    move_to,
    query_state,
    run_playtest,
    run_playtest_suite,
    sync_playtest_aliases_from_defs,
    test_step,
    validate_playtest_aliases,
    wait_until,
)

# Re-exported for tests that import these from `unity_mcp.server` (split from advanced.py: F19).
# Re-export tool functions for test imports
from .tools.scene import (  # noqa: F401
    compress_hierarchy,
    fingerprint,
    get_changes,
    get_scene_tree,
    load_session,
    save_session,
    scene,
    scene_diff,
    screenshot_baseline,
    screenshot_compare,
    search_scene,
)
from .tools.screenshot import screenshot  # noqa: F401
from .tools.skills import (  # noqa: F401
    apply_template,
    list_skills,
    list_templates,
    save_skill,
    save_template,
    use_skill,
)
from .tools.spatial import (  # noqa: F401
    autofit_collider,
    check_colliders,
    get_spatial_context,
    scan_scene,
    spatial_query,
    validate_triggers,
)
from .tools.testing import get_test_results, run_tests  # noqa: F401
from .tools.ui import create_ui, lint_ugui, menu, set_rect, shader  # noqa: F401
from .tools.ui_intent_tool import ui_intent  # noqa: F401
from .tools.uitk import attach_uitk, inspect_uitk, lint_uitk, uitk_element, uitk_file  # noqa: F401
from .tools.vfx_intent_tool import vfx_intent  # noqa: F401
from .tools.watch import get_watches, watch  # noqa: F401

# Disabled-tools state lives here so tests can mutate srv._disabled_tools_cache directly.
_disabled_tools_cache: set | None = None
_refresh_tools_lock: asyncio.Lock | None = None


async def _refresh_tools_cache(bridge_) -> None:
    """Fetch disabled tools from Unity and populate cache. Called on connect/reconnect.

    Idempotent: if already refreshing, skip. Failures are silent — stale cache
    is acceptable until next successful reconnect.

    Fix 4: when the disabled set actually changes, notify the live MCP session
    (if one was captured during a prior ListTools call) so the client re-fetches
    ListTools instead of keeping a stale list around after a manual reconnect.
    """
    global _disabled_tools_cache, _refresh_tools_lock
    if _refresh_tools_lock is None:
        _refresh_tools_lock = asyncio.Lock()
    if _refresh_tools_lock.locked():
        return  # another refresh in flight — skip
    if bridge_ is None or not bridge_.connected:
        return
    async with _refresh_tools_lock:
        try:
            result = await bridge_.send("get_disabled_tools", {}, timeout=5.0)
            if result.get("ok"):
                data = result.get("data", "").strip()
                new_cache = {public_name(name) for name in data.split(",")} if data else set()
                changed = new_cache != _disabled_tools_cache
                _disabled_tools_cache = new_cache
                if changed:
                    from . import server_filtering
                    session = server_filtering.get_active_session()
                    if session is not None:
                        await session.send_tool_list_changed()
        except Exception:
            pass


async def _refresh_resources(bridge_) -> None:
    from .resources import refresh_dynamic
    await refresh_dynamic()


async def _warm_alias_cache(bridge_) -> None:
    """Seed _alias_cache from Unity alias table on connect/reconnect. Non-fatal."""
    if bridge_ is None or _middleware is None:
        return
    try:
        resp = await bridge_.send("get_aliases", {})
        if resp and resp.get("ok"):
            from .middleware_alias import parse_aliases_from_get_aliases
            _middleware._alias_cache = parse_aliases_from_get_aliases(resp.get("data", ""))
    except Exception:
        pass


async def _warm_cmd_flags(bridge_) -> None:
    """Augment WRITE_CMDS/_RUNTIME_ONLY_CMDS from C# capabilities. Non-fatal."""
    try:
        resp = await bridge_.send("get_capabilities", {}, timeout=5.0)
    except Exception:
        return  # TCP down — hardcoded baseline stays active
    data = resp.get("data", "") if resp else ""
    from .middleware_types import _RUNTIME_ONLY_CMDS, WRITE_CMDS
    for line in data.splitlines():
        if line.startswith("mutating_cmds:"):
            WRITE_CMDS.update(public_name(c) for c in line[14:].split(",") if c)
        elif line.startswith("runtime_cmds:"):
            _RUNTIME_ONLY_CMDS.update(public_name(c) for c in line[13:].split(",") if c)


async def _filter_tools(tools: list, bridge_) -> list:
    """Filter tools by gating then subtract disabled set (from Unity MCPSettings).
    Cache is None → gating-only fallback (no TCP call)."""
    return _filter_tools_pure(tools, _disabled_tools_cache)


from .timeout_categories import (
    TIMEOUT_CATEGORIES,
    get_timeout,
)

# Backward-compat alias used by tests that import COMMAND_TIMEOUTS from server.
COMMAND_TIMEOUTS = TIMEOUT_CATEGORIES

slot: ConnectionSlot | None = None
manager: ConnectionSlot | None = None  # backward-compat alias for tests/conftest
_middleware: Middleware | None = None
_wrapped_send = None
_budget_tracker = None
_budget_router = None

_STDIO_GRACE_S: float = 30.0
_stdio_last_confirmed: float = 0.0


def _stdio_alive() -> bool:
    """Return False when the stdio transport pipe is broken (server restart needed).

    Non-stdio transports (http, sse) are unaffected — always returns True for them.
    A single transient BrokenPipeError within _STDIO_GRACE_S of the last
    successful flush is treated as transient — returns True to avoid killing
    all subsequent tool calls prematurely.
    """
    global _stdio_last_confirmed
    import sys
    if os.environ.get("UNITY_MCP_TRANSPORT", "stdio") != "stdio":
        return True
    try:
        sys.stdout.buffer.flush()
        _stdio_last_confirmed = time.monotonic()
        return True
    except (BrokenPipeError, OSError):
        return time.monotonic() - _stdio_last_confirmed < _STDIO_GRACE_S


def _check_read_only(cmd: str, args: dict) -> None:
    """Raise ToolError when the server is in read-only mode and cmd is a write (the DECISION guardVerdict, site py)."""
    read_only = os.environ.get("UNITY_MCP_READ_ONLY", "0") == "1"
    mutating = False
    if read_only:  # a writable server never looks at the call
        from .middleware_types import is_write
        mutating = is_write(cmd, args, unknown_is_write=True)
    if guard_verdict("py", read_only=read_only, mutating=mutating) == Verdict.READ_ONLY_BLOCKED:
        raise ToolError(
            f"READ_ONLY_BLOCKED: '{cmd}' is a mutation command; endpoint is read-only"
        )


def _unsafe_for_notice_prefix(text: str) -> bool:
    """True if prefixing a notice line would corrupt `text` for a downstream
    parser. Covers JSON responses (get_test_run/run_tests_wait json.loads()
    it -- testing.py, verify.py) and pipe-delimited protocol records
    (tests-started|..., test-request|..., START-UNKNOWN|..., TIMEOUT|...,
    PROTOCOL-ERROR|... -- _parse_fields in tools/testing.py splits on '|'
    and expects parts[0] to be the exact verb)."""
    first_line = text.lstrip().splitlines()[0] if text.strip() else ""
    return first_line.startswith(("{", "[")) or "|" in first_line


def _classify_connection_error(e: Exception, probe) -> object | None:
    """Return a UnityError classification for a connection exception, or None."""
    ue = getattr(e, "unity_error", None)
    if ue is not None:
        return ue
    try:
        from .errors import classify_failure
        probe_busy = probe.has_strong_busy_signal() if probe else False
        rem = probe.estimated_remaining_s() if probe else 0.0
        return classify_failure(e, probe_busy, rem)
    except Exception:
        return None


async def _send_raw(cmd: str, args: dict, timeout: float = 0) -> str:
    if slot is None:
        raise ToolError("Server not initialized. Restart MCP server (/mcp).")
    from .tools.tool_specs import _SPECS
    spec = _SPECS.get(cmd)
    if guard_verdict("py", python_only=bool(spec is not None and spec.direct_only and not spec.unity_transport)) == Verdict.PYTHON_ONLY:
        raise ToolError(
            f"'{cmd}' is a Python-only control-plane tool and cannot be sent to Unity. "
            "Call it as a typed MCP tool."
        )
    if not _stdio_alive():
        raise ToolError(
            "[TRANSPORT_DEAD] stdio transport closed — restart the MCP server (/mcp)"
        )
    _check_read_only(cmd, args)
    bridge = slot.bridge
    if bridge is None:
        raise ToolError("No Unity connection configured. Use reconnect_unity(port).")
    if timeout <= 0:
        timeout = get_timeout(cmd)
    probe = getattr(bridge, "_probe", None)
    try:
        result = await bridge.send(cmd, args, timeout=timeout)
    except asyncio.CancelledError:
        raise
    except (ConnectionError, TimeoutError, OSError) as e:
        ue = _classify_connection_error(e, probe)
        if ue is not None:
            raise UnityUnavailableError(
                f"[UNITY_UNAVAILABLE] state={ue.unity_state} transient={ue.is_transient} "
                f"retry_after={ue.retry_after_seconds}s | {ue.message}"
            ) from e
        raise UnityUnavailableError(f"Unity connection lost: {e}. Retry or /mcp to reconnect.") from e
    except Exception as e:
        raise ToolError(f"Unexpected error: {type(e).__name__}: {e}") from e
    cr = CommandResult.from_raw(result)
    if cr.status != CommandStatus.OK:
        raise ToolError(result.get("err", "Unknown error"))
    data = public_tool_names(cmd, cr.data)
    if "file" in result:
        file_msg = f"Data saved to: {result['file']}"
        text = f"{data}\n{file_msg}" if data else file_msg
    else:
        text = data
    # ARC-9 T3: surface a same-pid port rebind on the next safe-to-prefix
    # response. Peek first (non-destructive) so an unsafe response (JSON,
    # a pipe-delimited protocol record) leaves the notice queued for a later
    # response instead of losing it -- only pop (consume) once we're about
    # to actually prefix. getattr(..., None) tolerates hand-rolled
    # test-double bridges that predate this API (e.g.
    # test_bridge_compile_state.py's FakeBridge). isinstance(str) guards the
    # ~270 mock_bridge tests: an unconfigured Mock().peek_port_drift_notice()
    # auto-vivifies into a truthy Mock instance, not None (ARC-9 design note).
    peek_notice = getattr(bridge, "peek_port_drift_notice", None)
    pending = peek_notice() if callable(peek_notice) else None
    if isinstance(pending, str) and pending and not _unsafe_for_notice_prefix(text):
        pop_notice = getattr(bridge, "pop_port_drift_notice", None)
        notice = pop_notice() if callable(pop_notice) else None
        if isinstance(notice, str) and notice:
            text = f"[{notice}]\n{text}"
    return text


def _spawn_reconnect_task(task_coro):
    """Run reconnect helper task with a hard reference until completion (S7502)."""
    task = asyncio.create_task(task_coro)
    _reconnect_bg_tasks.add(task)
    task.add_done_callback(_reconnect_bg_tasks.discard)


async def _send(cmd: str, args: dict, timeout: float = 0) -> str:
    global _in_flight_count
    _touch_useful_activity()
    _touch_transport_activity()
    _in_flight_count += 1
    try:
        if _wrapped_send is not None:
            return await _wrapped_send(cmd, args, timeout=timeout)
        return await _send_raw(cmd, _strip_flags(args)[0], timeout)
    finally:
        _in_flight_count -= 1


def _args(**kwargs) -> dict:
    return {k: v for k, v in kwargs.items() if v is not None}


@asynccontextmanager
async def lifespan(app):
    global slot, manager, _middleware, _wrapped_send, _budget_tracker, _budget_router
    # Register loop + task so the SIGTERM handler can cancel us and find the lock.
    _sigterm_state["loop"] = asyncio.get_running_loop()
    _sigterm_state["task"] = asyncio.current_task()
    unity_port = await _discover_port_with_retry()
    from biome_mcp.server_control import evict_duplicate_servers as _evict

    from .paths import unity_mcp_dir
    await asyncio.get_running_loop().run_in_executor(None, _evict, unity_mcp_dir())
    cleanup_stale_locks(port=unity_port)
    from .lockfile import cleanup_stale_port_files as _cleanup_ports
    _cleanup_ports(tcp_probe=True)
    lock_fd = acquire_lock(port=unity_port)  # raises on failure — do not swallow
    _sigterm_state["lock_fd"] = lock_fd  # expose for SIGTERM synchronous release

    def _on_port_change(old_port: int, new_port: int):
        nonlocal lock_fd
        # Atomic: acquire new lock BEFORE releasing old — no lockless window.
        try:
            new_fd = acquire_lock(port=new_port)
        except Exception as exc:
            log.warning("Failed to acquire lock for new port %d — keeping old: %s", new_port, exc)
            return
        old_fd, lock_fd = lock_fd, new_fd
        _sigterm_state["lock_fd"] = lock_fd
        try:
            release_lock(old_fd)
        except Exception as exc:
            log.warning("Failed to release old port lock fd=%s: %s", old_fd, exc)

    import threading
    def _bg_update_check():
        try:
            from unity_mcp._update_check import check_for_update, format_update_banner
            new = check_for_update()
            if new:
                log.info(format_update_banner(new))
        except Exception:
            pass
    threading.Thread(target=_bg_update_check, daemon=True).start()

    try:
        from .tools._annotations import retry_safe_cmds
        _retry_safe = await retry_safe_cmds(mcp)
        slot = ConnectionSlot(
            port_discoverer=_read_unity_port,
            on_port_change=_on_port_change,
            is_retry_safe=lambda cmd: cmd in _retry_safe,
        )
        manager = slot  # backward-compat alias
        _middleware = build_middleware(_send_raw)
        _budget_tracker, _budget_router = init_budget(_middleware)
        # T15/T16: ChangeSet coordinator + content store
        from .changeset_coordinator import init_coordinator as _init_coordinator
        _init_coordinator(get_session_id=lambda: slot.bridge.session_id if slot.bridge else "")
        import hashlib as _hashlib

        from .changeset_store import get_store as _get_cs
        from .changeset_store import init_store as _init_store
        # MVP: cwd-based fingerprint; post-MVP: wire bridge.project_id for stable identity
        _fp = _hashlib.sha256(os.getcwd().encode()).hexdigest()[:8]
        _init_store(_fp)
        with contextlib.suppress(Exception):
            from .checkpoint_store import CheckpointStore as _CheckpointStore
            _CheckpointStore(_fp, _get_cs()).evict()
        from .history.manager import init_history_manager as _init_history
        _init_history(_fp)
        if _budget_tracker is not None:
            from .tools import budget_tool as _bt
            _bt._tracker = _budget_tracker
        global _wrapped_send
        if _middleware is not None:
            _wrapped_send = wrap_send(_send_raw, _middleware)
        await slot.connect(unity_port)
        from . import editor_log as _editor_log
        _editor_log.init_corroboration(port=unity_port)
        active = slot.bridge
        if active is not None:
            # T5: record session identity in lockfile so C# can read lockToken/sessionId.
            with contextlib.suppress(Exception):
                write_lock_metadata(lock_fd, {
                    "v": 2,
                    "ppid": os.getppid(),
                    "lockToken": active.lock_token,
                    "sessionId": active.session_id,
                    "role": os.environ.get("UNITY_MCP_CLIENT") or "mcp",
                    "cwd": os.getcwd(),
                })
            if active.connected:
                await _refresh_tools_cache(active)
                await _warm_alias_cache(active)
                await _warm_cmd_flags(active)
                await _push_catalog(active)
                await _refresh_resources(active)
            _last_refresh_ts: float = 0.0

            from .reload.sync_module import _reset_bump_used as _sync_reset_bump

            def _on_reconnect():
                nonlocal _last_refresh_ts
                now = time.monotonic()
                # P9: re-resolve project path on reconnect — may be a different Unity instance.
                # Read slot.port live (not the `unity_port` closed over at startup) — an
                # automatic port-drift reconnect otherwise keeps corroborating the OLD project.
                _editor_log.init_corroboration(port=slot.port)
                if now - _last_refresh_ts < 30.0:
                    return
                _last_refresh_ts = now
                _spawn_reconnect_task(_refresh_tools_cache(slot.bridge))
                _spawn_reconnect_task(_warm_alias_cache(slot.bridge))
                _spawn_reconnect_task(_warm_cmd_flags(slot.bridge))
                _spawn_reconnect_task(_push_catalog(slot.bridge))
                _spawn_reconnect_task(_refresh_resources(slot.bridge))
            slot.add_reconnect_callback(_on_reconnect)
            slot.add_reconnect_callback(_sync_reset_bump)
            # gating.reset() is intentionally NOT wired here — automatic heartbeat
            # reconnects (incl. domain-reload of the SAME project) would otherwise
            # wipe discover_tools() unlocks on every recompile. Manual reconnects
            # (explicit user action, possibly a different project) reset gating
            # from tools/connection.py:reconnect_unity() instead.
            if _middleware is not None:
                slot.add_reconnect_callback(_middleware.reset_session)
                wire_circuit_breaker(_middleware, lambda: slot.bridge)
            active.start_heartbeat()
            active._on_transport_activity = _touch_transport_activity
        yield
    finally:
        _wrapped_send = None
        if slot and slot.bridge:
            slot.bridge.stop_heartbeat()
        if _middleware and _middleware.watchdog:
            with suppress(Exception):
                await _middleware.watchdog.cancel()
        for task in _reconnect_bg_tasks:
            task.cancel()
        _reconnect_bg_tasks.clear()
        if slot:
            await slot.close()
        if lock_fd is not None:
            release_lock(lock_fd)


mcp = UnityMCP(
    "UnityMCP",
    schema_hooks=[
        _force_additional_properties_false,
        _preserve_schema_titles,
        inject_descriptions(PARAM_DESCRIPTIONS, _COMMON),
        inject_extras(PARAM_SCHEMA_EXTRAS),
    ],
    reject_unknown_args=True,
    version=__version__,
    lifespan=lifespan,
    on_duplicate="ignore",
)

register_all(mcp, _send, _args, get_slot=lambda: slot,
             get_middleware=lambda: _middleware,
             stdio_alive=_stdio_alive,
             refresh_tools_cache=_refresh_tools_cache,
             push_catalog=_push_catalog)
load_plugins(mcp, _send, _args)


from .operations_skill import register_operations_skill
from .resources import register as register_resources

register_resources(mcp, _send, _args)
register_operations_skill(mcp)


# Install filtering handler — captures schemas + applies gating + disabled-set.
install_list_tools_filter(
    mcp,
    lambda: _disabled_tools_cache,
    lambda: slot.bridge if slot else None,
)


def main():
    from .paths import migrate_data_dir
    migrate_data_dir()
    global _last_useful_activity
    _last_useful_activity = time.monotonic()
    _start_idle_watchdog()
    import signal
    if hasattr(signal, "SIGPIPE"):
        with suppress(OSError, ValueError):
            signal.signal(signal.SIGPIPE, signal.SIG_IGN)

    # SIGTERM -> graceful shutdown.
    # POSIX only: on Windows, TerminateProcess (taskkill) does NOT invoke Python
    # signal handlers, so this path is unreachable on Windows. The Windows path
    # relies on parent-death / stdio-close to trigger lifespan cleanup.
    #
    # The handler releases the lockfile synchronously (the critical operation that
    # stop_server polls for), then calls os._exit(0). The async lifespan finally
    # block cannot be used because anyio's stdio_server uses to_thread.run_sync
    # (without cancellable=True) for readline(), which deadlocks under task
    # cancellation when stdin is still open.
    if hasattr(signal, "SIGTERM"):
        with suppress(OSError, ValueError):  # restricted environments
            signal.signal(signal.SIGTERM, _handle_sigterm)

    from unity_mcp.crash_log import log_crash
    transport = os.environ.get("UNITY_MCP_TRANSPORT", "stdio")
    try:
        try:
            if transport == "http":
                port = int(os.environ.get("UNITY_MCP_HTTP_PORT", "8765"))
                mcp.run(
                    transport="http",
                    host="127.0.0.1",
                    port=port,
                    show_banner=False,
                    host_origin_protection=True,
                )
            else:
                mcp.run(transport="stdio", show_banner=False)
        except BrokenPipeError:
            pass
        except OSError as e:
            import errno
            if e.errno != errno.EPIPE:
                raise
    except (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
        pass  # graceful shutdown paths: Ctrl-C, SystemExit, SIGTERM-cancel
    except BaseException as exc:
        log_crash(exc)
        raise


if __name__ == "__main__":
    main()
