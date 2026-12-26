"""The console entries after a mark, for the get_console_logs_since tool and the core console adapter."""
import contextlib
import re
import time
from collections.abc import Awaitable, Callable

type ReadLast = Callable[[float], Awaitable[str]]

# The words for "nothing there": of Unity (ExecGetConsole), of the get_console_logs_since tool, and of older plugins.
_EMPTY = {"", "(no console entries)", "(no entries since mark)", "no logs"}
_DAY = 86400
_ENTRY = re.compile(r"\[\w+\] (\d\d):(\d\d):(\d\d\.\d{3}) ")
_REPEATED = re.compile(r" \(x\d+\)")


def is_empty_console(text: str) -> bool:
    return text.strip().lower() in _EMPTY


async def read_console_since(mark: float, read_last: ReadLast) -> str:
    """The log after `mark`; read_last(seconds) asks Unity for the log of the last `seconds`. "" if there is no entry.

    Unity counts the seconds back from the moment it runs the command, so a call that waits would lose the first entries. The window
    gets a margin, and a call that took longer than its margin is made again with a larger one.
    """
    margin = 0.5
    while True:
        asked = time.time()
        raw = await read_last(asked - mark + margin)
        if time.time() - asked <= margin:
            return _with_overflow_warning(raw, mark, margin)
        margin *= 4


def _without_older(lines: list[str], mark: float, margin: float) -> list[str]:
    """Drop the entries the margin added. A line shows its local time of day only, and a repeated entry the time of its first one:
    what is not surely older than the mark stays."""
    local = time.localtime(mark)
    mark_of_day = local.tm_hour * 3600 + local.tm_min * 60 + local.tm_sec + mark % 1
    older = None
    for i, line in enumerate(lines):
        if entry := _ENTRY.match(line):
            hours, minutes, seconds = entry.groups()
            before = (mark_of_day - int(hours) * 3600 - int(minutes) * 60 - float(seconds)) % _DAY
            if not 0.02 < before <= margin + 0.02:  # 0.02: the clocks of Unity and Python differ by one tick on Windows
                return lines[i:]
            older = i
        if older is not None and _REPEATED.search(line):
            return lines[older:]
    return lines if older is None else []


def _with_overflow_warning(raw: str, mark: float, margin: float) -> str:
    """Replace the #MCP_INTERNAL lines of Unity by a warning about the entries it lost."""
    overflow_count = 0
    clean_lines = []
    for line in raw.splitlines():
        if line.startswith("#MCP_INTERNAL overflow:"):
            with contextlib.suppress(IndexError, ValueError):
                overflow_count = int(line.split(":", 1)[1])
        elif not line.startswith("#MCP_INTERNAL "):
            clean_lines.append(line)
    result = "\n".join(_without_older(clean_lines, mark, margin))
    if overflow_count > 0:
        warning = f"[WARN: ring overflow={overflow_count} — some error entries before this window may be lost]"
        return f"{result}\n{warning}" if result else warning
    return result
