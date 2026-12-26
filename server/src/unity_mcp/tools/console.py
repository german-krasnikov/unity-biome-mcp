"""Console logs + compilation error reporting (B2: split from scene.py)."""
import time as _time

from ..console_since import new_mark, read_console_since
from ._common import bind

# Wrappers the tool catalog (dsl/tools.biome) generates; server.py and the tests import them from here.
from .generated.catalog_tools import (  # noqa: F401
    get_compile_errors,
    get_console_logs,
    get_console_logs_since,
    mark_console,
    recompile,
    tools,
)

_send = None
_args = None
_mark_epoch: int = 0


async def _get_compile_errors_body() -> str:
    from .. import editor_log
    csharp = await _send("get_compile_errors", {})
    try:
        raw = await _send("compile_status", {})
        state = raw.split("|")[0] if "|" in raw else raw
    except Exception:
        state = ""
    return editor_log.corroborate(csharp, compile_status=state)


async def _mark_console_body(label: str = "") -> str:
    global _mark_epoch
    _mark_epoch += 1
    ts = f"mark:{new_mark()}:e{_mark_epoch}"
    return f"{ts}:{label}" if label else ts


def mark_time(mark_id: str) -> float | None:
    """The time in "mark:ts[:label]" or in a bare "ts[:label]"; None if there is none."""
    try:
        ts = float(mark_id.removeprefix("mark:").split(":", 1)[0])
    except ValueError:
        return None
    return ts if ts >= 0 else None


async def _get_console_logs_since_body(mark_id: str, level: str | None = None,
                             count: int = 500,
                             keyword: str | None = None,
                             count_only: bool = False) -> str:
    ts = mark_time(mark_id)
    if ts is None:
        return "err: invalid mark_id"
    if ts > _time.time():
        return "err: mark_id timestamp in future"
    result = await read_console_since(ts, lambda since: get_console_logs(
        count=count, level=level, since=since, keyword=keyword, count_only=count_only))
    return result or "(no entries since mark)"


def register(mcp, send, args):
    bind(globals(), send, args)
    from .. import editor_log
    editor_log.init_corroboration()
