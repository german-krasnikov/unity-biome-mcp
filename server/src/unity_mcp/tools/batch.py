"""Bulk command execution + reference inspection/validation."""
import os
import re

from fastmcp.exceptions import ToolError

from ..decisions.guard_facts import Verdict, guard_verdict
from ..tool_names import is_retired_name
from ._common import bind
from .gating import _ALL_KNOWN, is_visible

# Wrappers the tool catalog (dsl/tools.biome) generates; server.py and the tests import them from here.
from .generated.catalog_tools import execute_batch, references, tools, validate_references  # noqa: F401
from .tool_specs import _SPECS, GD_CATEGORIES, gd_tools_enabled

_send = None
_args = None

# DEV-55 [B3-#11]: ceiling for the caller-tunable inner timeout_ms sent to
# Unity's batch executor. Must stay below MCPServer.cs's hardcoded outer
# "batch" dispatch watchdog (65s) with margin -- otherwise the outer watchdog
# kills the whole command before Unity's own soft-timeout can return a
# graceful partial result. Mirrored by test_timing_invariants.py.
_TIMEOUT_MS_CEILING = 60000

# C#'s CommandRouter.Registration.cs "batch" dispatch default when the
# timeout_ms arg is omitted -- keep in sync (guarded by
# test_timing_invariants.py::test_batch_default_ms_source_matches_fixture).
_UNITY_BATCH_DEFAULT_MS = 25000

# Dispatch/serialization overhead subtracted from the caller's `timeout`
# before deriving the inner timeout_ms budget sent to Unity.
_BATCH_DISPATCH_GUARD_S = 5

# Tools that require their typed MCP wrapper (Python DSL expansion) — rejected inside batch.
_dsl_tools: set[str] = set()

# Python-only params that don't exist in C# — strip before forwarding to batch.
# Key: command name, Value: set of param names to remove.
_PYTHON_ONLY_PARAMS: dict[str, set[str]] = {
    "get_component": {"full"},
    "get_scene_tree": {"full"},
    "inspect": {"full"},
}

_SUMMARY_RE = re.compile(
    r"(?m)^ok:(?P<ok>\d+)(?: err:(?P<err>\d+))?"
    r"(?: skip:(?P<skip>\d+))?"
    r"(?P<timeout> timeout:\d+)?[ \t\r\n]*\Z"
)
_AUTO_STATE_RE = re.compile(r"--- AUTO STATE \(call #\d+\) ---")


def find_summary(lines: list[str]) -> tuple[int, re.Match[str]] | None:
    """The line of Unity's summary and its counts. The middleware adds lines after it: a scene tree, which may have a node named like
    a summary, and single notes."""
    end = next((i for i, line in enumerate(lines) if _AUTO_STATE_RE.fullmatch(line)), len(lines))
    for i in range(end - 1, -1, -1):
        if summary := _SUMMARY_RE.fullmatch(lines[i]):
            return i, summary
    return None


def _strip_python_params(line: str) -> str:
    parts = line.strip().split(None, 1)
    if len(parts) < 2:
        return line
    cmd = parts[0]
    params_to_strip = _PYTHON_ONLY_PARAMS.get(cmd)
    if not params_to_strip:
        return line
    rest = parts[1]
    for p in params_to_strip:
        rest = re.sub(rf'\b{p}=(?:"[^"]*"|\'[^\']*\'|\S+)\s*', '', rest)
    return f"{cmd} {rest}".rstrip()


def _add_preflight_errors_to_summary(result: str, count: int) -> str:
    """Merge Python-side filtered errors into Unity's terminal summary."""
    if count <= 0:
        return result

    lines = result.split("\n")
    if found := find_summary(lines):
        position, match = found
        total_errors = int(match.group("err") or "0") + count
        skip = match.group("skip")
        skip_part = f" skip:{skip}" if skip else ""
        lines[position] = f"ok:{match.group('ok')} err:{total_errors}{skip_part}{match.group('timeout') or ''}"
    return "\n".join(lines)


def _check_completeness(commands: str, result: str) -> str:
    """Prepend warning if summary counts don't cover all sent commands."""
    n_sent = sum(
        1 for line in commands.splitlines()
        if line.strip() and not line.strip().startswith("#")
    )
    found = find_summary(result.split("\n"))
    if not found:
        return result
    m = found[1]
    ok = int(m.group("ok") or 0)
    err = int(m.group("err") or 0)
    skip = int(m.group("skip") or 0)
    timeout_part = (m.group("timeout") or "").strip()
    timeout_val = int(timeout_part.split(":")[-1]) if timeout_part else 0
    if ok + err + skip + timeout_val != n_sent:
        unaccounted = n_sent - (ok + err + skip + timeout_val)
        return f"[BATCH_INCOMPLETE: {unaccounted} unaccounted]\n{result}"
    return result


# Existing batch clients use the read-only liveness probe explicitly.
_NATIVE_BATCH_COMMANDS = frozenset({"ping"})


def batch_name_error(name: str) -> str | None:
    if name == "execute_batch":
        return "Nested execute_batch is not supported"
    if name in _NATIVE_BATCH_COMMANDS:
        return None

    unknown = f"Unknown tool '{name}'"
    if is_retired_name(name):
        return unknown
    spec = _SPECS.get(name)
    if spec is None:
        if name in _ALL_KNOWN and (os.environ.get("UNITY_MCP_NO_GATING") or is_visible(name)):
            return None
        return unknown
    if spec.category == "_INTERNAL" or (spec.category in GD_CATEGORIES and not gd_tools_enabled()):
        return unknown
    return None


def _not_batchable(cmd: str) -> bool:
    """A direct_only tool must be called as its typed wrapper: not a line of a batch (the DECISION guardVerdict, site batch)."""
    spec = _SPECS.get(cmd)
    return guard_verdict("batch", batchable=not (spec and spec.direct_only)) == Verdict.ASYNC_ONLY


def _preprocess_continue_mode(commands: str) -> tuple[str, list[str], list[int]]:
    """Filter/validate commands for on_error=continue. Returns (commands, pre_errors, orig_indices)."""
    pre_errors: list[str] = []
    orig_indices: list[int] = []
    clean: list[str] = []
    command_index = 0
    for line in commands.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            clean.append(line)
            continue
        i = command_index
        command_index += 1
        cmd = stripped.split()[0]
        if cmd in _dsl_tools:
            pre_errors.append(f"[{i}] err: '{cmd}' requires typed MCP tool, not batch")
            continue
        if error := batch_name_error(cmd):
            pre_errors.append(f"[{i}] err: {error}")
            continue
        if _not_batchable(cmd):
            pre_errors.append(f"[{i}] err: '{cmd}' is direct-only; call it as a typed MCP tool, not in batch")
            continue
        clean.append(_strip_python_params(line))
        orig_indices.append(i)
    if pre_errors and not orig_indices:
        raise ToolError("\n".join(pre_errors))
    return "\n".join(clean), pre_errors, orig_indices


def _preprocess_stop_mode(commands: str) -> str:
    """Validate commands for on_error=stop. Raises ToolError on first DSL/direct-only hit."""
    stripped_lines: list[str] = []
    for line in commands.splitlines():
        cmd = line.strip().split()[0] if line.strip() else ""
        if cmd in _dsl_tools:
            raise ToolError(f"{cmd} requires typed MCP tool (Python DSL expansion), not batch")
        if cmd and not cmd.startswith("#") and (error := batch_name_error(cmd)):
            raise ToolError(error)
        if _not_batchable(cmd):
            raise ToolError(f"'{cmd}' is direct-only; call it as a typed MCP tool, not in batch")
        stripped_lines.append(_strip_python_params(line))
    return "\n".join(stripped_lines)


def _stop_prefix(commands: str) -> tuple[str, tuple[int, str, int] | None]:
    """Partition at the first public name that cannot be sent to the editor."""
    lines = commands.splitlines()
    operations = [(i, line.split()[0]) for i, line in enumerate(lines)
                  if line.strip() and not line.lstrip().startswith("#")]
    for index, (line, name) in enumerate(operations):
        if error := batch_name_error(name):
            if index == 0:
                raise ToolError(error)
            return "\n".join(lines[:line]), (index, error, len(operations))
    return commands, None


def _finish_stopped_prefix(result: str, index: int, error: str, total: int) -> str:
    lines = result.splitlines()
    found = find_summary(lines)
    if not found:
        raise ToolError(f"Unable to confirm batch prefix before row {index}: {result}")
    position, summary = found
    ok = int(summary["ok"])
    errors = int(summary["err"] or 0)
    skipped = int(summary["skip"] or 0)
    reached = ok == index and not (errors or skipped or summary["timeout"])
    suffix = [f"[{index}] err: {error}"] if reached else []
    suffix.extend(f"[{i}] skip" for i in range(index + int(reached), total))
    errors += int(reached)
    skipped += total - index - int(reached)
    counts = f"ok:{ok}" + (f" err:{errors}" if errors else "") + (f" skip:{skipped}" if skipped else "")
    lines[position:position + 1] = [*suffix, counts + (summary["timeout"] or "")]
    return "\n".join(lines)


def _build_send_args(
    commands: str, on_error: str, timeout_ms: int, atomic: bool, validate_aliases: bool
) -> dict:
    """Build TCP args dict, omitting default/falsy values."""
    args: dict = {"commands": commands}
    if on_error != "continue":
        args["on_error"] = on_error
    # _UNITY_BATCH_DEFAULT_MS is C#'s own hardcoded internal batch-executor
    # default (NOT Python's local default above) -- only omit timeout_ms
    # when it happens to match what Unity would use anyway. Post-A4 the two
    # deliberately diverge (75s client default -> clamped to the 60000ms
    # DEV-55 ceiling, still above Unity's old 25000ms floor), so timeout_ms
    # is now sent on effectively every call; that's intentional, not a
    # token-economy regression (see test_batch_timeout.py::test_batch_default_timeout_75s).
    if timeout_ms != _UNITY_BATCH_DEFAULT_MS:
        args["timeout_ms"] = timeout_ms
    if atomic:
        args["atomic"] = "true"
    if validate_aliases:
        args["validate_aliases"] = "true"
    return args


def _remap_indices(match: re.Match, orig_indices: list[int]) -> str:
    """Remap a Unity-side zero-based index to original command ordinal."""
    n = int(match.group(1))
    return f"[{orig_indices[n]}]" if 0 <= n < len(orig_indices) else match.group(0)


def _merge_pre_errors(result: str, pre_errors: list[str], orig_indices: list[int]) -> str:
    """Prepend Python-side pre_errors to Unity result and remap indices."""
    if orig_indices:
        result = re.sub(
            r'(?m)^\[(\d+)\]',
            lambda m: _remap_indices(m, orig_indices),
            result,
        )
    result = _add_preflight_errors_to_summary(result, len(pre_errors))
    return "\n".join(pre_errors) + "\n" + result


async def _execute_batch_body(commands: str, on_error: str = "continue", timeout: float = 75.0,
                atomic: bool = False, validate_aliases: bool = False) -> str:
    pre_errors: list[str] = []
    orig_indices: list[int] = []
    stopped = None
    if on_error == "stop" and not atomic:
        commands, stopped = _stop_prefix(commands)
    if atomic:
        for line in commands.splitlines():
            tokens = line.strip().split(maxsplit=1)
            if tokens and not tokens[0].startswith("#") and (error := batch_name_error(tokens[0])):
                raise ToolError(error)
    if on_error == "continue":
        commands, pre_errors, orig_indices = _preprocess_continue_mode(commands)
    else:
        commands = _preprocess_stop_mode(commands)
    timeout_ms = min(_TIMEOUT_MS_CEILING, max(1000, int((timeout - _BATCH_DISPATCH_GUARD_S) * 1000)))
    args = _build_send_args(commands, on_error, timeout_ms, atomic, validate_aliases)
    result = await _send("execute_batch", args, timeout=timeout)
    result = _check_completeness(commands, result)
    if stopped:
        return _finish_stopped_prefix(result, *stopped)
    if pre_errors:
        return _merge_pre_errors(result, pre_errors, orig_indices)
    return result


def register(mcp, send, args):
    bind(globals(), send, args)
