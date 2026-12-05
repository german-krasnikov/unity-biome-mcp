from mcp_types import ToolAnnotations

from .tags import tagged

RO = ToolAnnotations(read_only_hint=True)
RW = ToolAnnotations(read_only_hint=False)
RW_IDEM = ToolAnnotations(read_only_hint=False, idempotent_hint=True)
DEL = ToolAnnotations(read_only_hint=False, destructive_hint=True)


def derive(effect: str, session: bool = False) -> ToolAnnotations:
    """DERIVED MCP annotation from catalog `effect` + `SESSION` (owner D2, 2026-11-08).
    readOnlyHint = effect RO and not SESSION; idempotentHint = effect RW_IDEM or SESSION
    (set only when True, left unset otherwise); destructiveHint = effect DEL (same).
    mutability (guards) stays effect-only — see ToolSpec.session. Bit-for-bit identical to
    the RO/RW/RW_IDEM/DEL constants above when session=False: those only ever set
    idempotentHint/destructiveHint when True, never explicit False (ToolAnnotations' SDK
    default is None, not False — setting it unconditionally would change every tool's
    wire annotation, not just the ones that opt into SESSION)."""
    kwargs: dict[str, bool] = {"read_only_hint": effect == "RO" and not session}
    if effect == "RW_IDEM" or session:
        kwargs["idempotent_hint"] = True
    if effect == "DEL":
        kwargs["destructive_hint"] = True
    return ToolAnnotations(**kwargs)

# Internal wire commands with no MCP tool annotation (mcp.list_tools() never
# sees them -- they aren't registered via mcp.tool()) but proven safe to
# resend after a SENT/uncertain-delivery boundary:
#   get_status  -- CommandRouter.Registration.cs:76-90, pure read (scene/
#                  dirty/playing/compiling snapshot), zero mutation.
#   sync_status -- CommandRouter.Registration.cs:187 -> SyncHelper.GetSyncStatus()
#                  (SyncHelper.cs:155). Writes SessionState only as a
#                  self-converging self-heal (state -> "ready"); never bumps
#                  epoch, never triggers a compile, never touches the project.
#                  Same idempotent bar as the RW_IDEM tool class above -- a
#                  resend re-reads/re-converges the same status, never
#                  compounds. (The C# DedupRegistry op_id TTL cache also
#                  suppresses actual re-execution on retry regardless.)
#   compile_status -- CommandRouter.Registration.cs:186-188, pure read (compile
#                  notifier state + reload state string), allowedDuringCompile:
#                  true, zero mutation. await_compile (code_intel.py) polls it
#                  directly; without this it fails closed under
#                  UNITY_MCP_READ_ONLY=1 even though it is pure diagnostics.
_INTERNAL_RETRY_SAFE_CMDS = tagged("retry_safe_internal") | frozenset({"sync_status"})  # sync_status has no catalog block yet


async def retry_safe_cmds(mcp) -> frozenset[str]:
    """Tool names eligible for resend after a frame may have been delivered.

    Unknown/unannotated tools (including internal/plugin tools with no
    annotations) are NOT included — fail closed after SENT. The internal
    wire commands in _INTERNAL_RETRY_SAFE_CMDS are the sole exception: they
    have no MCP tool annotation to inspect but are read-only/idempotent by
    inspection of their C# handler.
    """
    mcp_safe = frozenset(
        t.name for t in await mcp.list_registered_tools()
        if t.annotations is not None
        and (t.annotations.read_only_hint or t.annotations.idempotent_hint)
    )
    return mcp_safe | _INTERNAL_RETRY_SAFE_CMDS
