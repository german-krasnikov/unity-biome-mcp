"""N1b: second self-owned Python tool module (mirrors tools/watch.py's
WatchModule pilot). SyncModule owns the public `sync_compilation` MCP tool
registration, the explicit public->wire mapping, and instance-bound send
state so two independently-configured SDK hosts (or interleaved async calls
sharing one event loop) never cross-contaminate each other's Unity
connection. The ToolSpec kwargs themselves moved to the tool catalog
(dsl/tools.biome, S0 9/11) -- sync_spec.py now keeps only the wire-mapping
data. See Plans/N1b-second-module-sync.md section 2. (Phase 3.1: this module
now lives in unity_mcp.reload, with a back-compat shim at the old
unity_mcp.tools.sync_module path.)

Owned (public -> wire mapping):
    sync_compilation (public MCP tool) -> C# wire 'sync' / 'sync_status'

NOT owned (consumed dependencies; ownership of the wire command's C#
implementation and of the send() transport itself stays exactly where it is
today -- calling a dependency here does not transfer its ownership to this
module): get_compile_errors, compile_status, diagnose, warm_type_cache,
force_refresh (C# Reload/recovery owns force_refresh; Sync only consumes it
via the existing recovery ladder), plus non-wire dependencies
editor_log.get_corroborated_errors, lockfile.read_reload_port, reload_ladder.*.

The poll/recovery/error algorithm (_sync_unity, _await_sync_completion,
_get_errors, _attempt_recovery, _warm_type_cache) is NOT duplicated here --
it stays the single tested implementation in reload/sync.py, which each
SyncModule instance drives through an explicit sync.SyncContext
(send + its own BumpFlag) built from this instance's own state. Unlike the
pre-refactor version, sync_compilation() below never writes to sync module
globals (_send/_bump_used) -- those stay reserved for sync.py's own legacy
module-level sync_compilation() adapter (verified in tests/test_sync_module.py,
including an interleaved-instances regression).
"""
from unity_mcp import editor_log
from unity_mcp.constants import SESSION_TIMEOUT as _DEFAULT_TIMEOUT
from unity_mcp.tools.generated.catalog_tools import tools

from . import sync
from .sync_spec import CONSUMED_DEPENDENCIES, OWNED_WIRE_COMMANDS  # noqa: F401 -- re-export

# N1b pilot #2: SyncModule owns the sync_compilation wire-mapping exactly like
# WatchModule owns watch/get_watches' wire mapping, but the data itself lives
# in sync_spec.py (see that module's docstring for why: tool_specs.py must not
# transitively reach tools/sync.py, which this file imports for algorithm
# delegation). sync_compilation's ToolSpec kwargs are owned by the catalog
# (dsl/tools.biome) since S0 9/11, merged by tool_specs.py's generic catalog
# loop like every other cataloged tool.


class SyncModule:
    """Owns the public sync_compilation MCP tool. Instance-scoped (not a
    module-global singleton) so two independently-configured hosts -- or two
    interleaved async calls sharing one event loop -- never cross-contaminate
    each other's Unity connection. `args` is accepted only for signature
    symmetry with every other tools/*.py module's register(mcp, send, args)
    call in tools/__init__.py:register_all()'s uniform loop; the sync
    algorithm never builds wire args through a factory (only inline dict
    literals), so it is not stored."""

    def __init__(self, send, args):
        self._send = send
        self._bump = sync.BumpFlag()

    async def sync_compilation(self, resolve: bool = False, bump: bool = False,
                          timeout: float = _DEFAULT_TIMEOUT) -> str:
        """Refresh Unity and await its matching compile cycle within one timeout.

        resolve=True resolves packages first; bump=True increments the plugin patch
        version once per connection and implies resolve. 'sync clean' means the
        observed cycle completed without captured errors; it is not a hash proof
        that every source file was compiled. Timeout does not cancel Unity effects.
        """
        ctx = sync.SyncContext(send=self._send, bump=self._bump)
        return await sync._run_with_context(ctx, resolve, bump, timeout)

    def register(self, mcp) -> None:
        tools.register(mcp, self.sync_compilation)


# Process-wide singleton pointer -- same shape as every other tools/*.py
# module today (register_all() is called exactly once, at server startup).
# "Two instances never cross-contaminate" is proven at the SyncModule class
# level directly (test_sync_module.py), not by making this compat shim
# multi-tenant.
_default: SyncModule | None = None


async def sync_compilation(resolve: bool = False, bump: bool = False,
                      timeout: float = _DEFAULT_TIMEOUT) -> str:
    """Legacy compat adapter -- delegates to the process-wide _default
    instance. Actual SDK registration (register() below, called from
    tools/__init__.py:register_all) binds self.sync_compilation directly; this
    free function exists only for callers still importing the pre-N1b
    module-level shape (mirrors tools/watch.py's compat shim)."""
    return await _default.sync_compilation(resolve, bump, timeout)


def _reset_bump_used() -> None:
    """Reconnect callback (server.py): resets the production instance's own
    bump flag, plus the tools.sync module-global fallback used by direct
    (non-instance) callers/tests."""
    if _default is not None:
        _default._bump.used = False
    sync._reset_bump_used()


def register(mcp, send, args) -> SyncModule:
    global _default
    _default = SyncModule(send, args)
    editor_log.init_corroboration()
    _default.register(mcp)
    return _default
