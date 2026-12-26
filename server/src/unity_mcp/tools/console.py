"""Console logs + compilation error reporting (B2: split from scene.py)."""
import time as _time

from ..console_since import read_console_since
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
    ts = f"mark:{_time.time()}:e{_mark_epoch}"
    return f"{ts}:{label}" if label else ts


async def _get_console_logs_since_body(mark_id: str, level: str | None = None,
                             count: int = 500,
                             keyword: str | None = None,
                             count_only: bool = False) -> str:
    try:
        # Support "mark:ts[:label]" format and bare float
        part = mark_id.split(":")[1] if mark_id.startswith("mark:") else mark_id.split(":", 1)[0]
        ts = float(part)
    except (IndexError, ValueError):
        return "err: invalid mark_id"
    if not ts >= 0:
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
