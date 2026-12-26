"""The console entries after a mark: for a reader (the get_console_logs_since tool, the core console adapter), and for the gates that
save a scene or pass a change (apply_scene_change, verify_after_change). A gate takes a doubt for a problem."""
import contextlib
import re
import time
from collections.abc import Awaitable, Callable
from typing import Any

from .answer_notes import without_trailing_notes
from .console_levels import PROBLEM_LEVELS

type ReadLast = Callable[[float], Awaitable[str]]

# The words for "nothing there": of Unity (ExecGetConsole), of the get_console_logs_since tool, and of older plugins.
_EMPTY = {"", "(no console entries)", "(no entries since mark)", "no logs"}
_DAY = 86400
_ENTRY = re.compile(r"\[\w+\] (\d\d):(\d\d):(\d\d\.\d{3}) ")
_REPEATED = re.compile(r" \(x\d+\)")
_HIDDEN = re.compile(r"\+\d+ (?:sections )?hidden\]?$")  # the distiller left lines out

_made: dict[float, float] = {}  # mark -> time.monotonic() of the same moment


def new_mark() -> float:
    """The time now. The steady clock is kept beside it: it shows later whether the clock of the computer was changed."""
    mark = time.time()
    _made[mark] = time.monotonic()
    return mark


async def read_console_since(mark: float, read_last: ReadLast) -> str:
    """The log after `mark` for a reader; read_last(seconds) asks Unity for the log of the last `seconds`. "" if there is no entry."""
    raw, margin = await _read_window(mark, read_last)
    lines = raw.splitlines()
    if _times_are_sure(mark) and not any(map(_HIDDEN.search, lines)):
        lines = _without_older(lines, mark, margin)
    return _with_overflow_warning(lines)


async def read_problems_since(mark: float, send: Callable[[str, dict[str, Any]], Awaitable[str]]) -> str:
    """The problems after `mark` for a gate; "" only if Unity answers that there are none. Nothing is dropped: an error of the half
    second before the mark fails the gate too, which costs one more try, while a new error taken for an old one would be saved."""
    raw, _ = await _read_window(mark, lambda since: send(
        "get_console_logs", {"level": PROBLEM_LEVELS, "since": since, "_no_distill": True}))
    return "" if without_trailing_notes(raw).strip().lower() in _EMPTY else _with_overflow_warning(raw.splitlines()) or raw


async def _read_window(mark: float, read_last: ReadLast) -> tuple[str, float]:
    """The log that holds every entry after `mark`, and the seconds it may begin before the mark.

    Unity counts the seconds back from the moment it runs the command, so a call that waits would lose the first entries. The window
    gets a margin, and a call that took longer than its margin is made again with a larger one.
    """
    margin = 0.5
    while True:
        asked, started = time.time(), time.monotonic()
        # Unity compares local times: the window grows by an hour that summer time added or left out since the mark.
        shift = abs(time.localtime(asked).tm_gmtoff - time.localtime(mark).tm_gmtoff)
        age = max(asked - mark, started - _made.get(mark, started)) + shift
        raw = await read_last(age + margin if asked >= mark else 0)  # 0: the whole log
        took = max(time.time() - asked, time.monotonic() - started)
        if took <= margin:
            return raw, margin
        margin = took * 1.5


def _times_are_sure(mark: float) -> bool:
    """A line shows its local time of day only. It is compared with the mark if no day, no summer time and no change of the clock can lie
    between them, and that is known only for a mark of this process."""
    passed = time.monotonic() - _made.get(mark, float("-inf"))
    return passed < 1000 and abs(time.time() - mark - passed) < 0.01


def _without_older(lines: list[str], mark: float, margin: float) -> list[str]:
    """Drop the entries the margin added. A repeated entry shows the time of its first one: what is not surely older than the mark stays."""
    local = time.localtime(mark)
    mark_of_day = local.tm_hour * 3600 + local.tm_min * 60 + local.tm_sec + mark % 1
    older = None
    for i, line in enumerate(lines):
        if entry := _ENTRY.match(line):
            hours, minutes, seconds = entry.groups()
            before = (mark_of_day - int(hours) * 3600 - int(minutes) * 60 - float(seconds)) % _DAY
            if not 0.03 < before <= margin + 0.03:  # 0.03: one tick of the clock on Windows, and a change of the clock too small to see
                return lines[i:]
            older = i
        if older is not None and _REPEATED.search(line):
            return lines[older:]
    return lines if older is None else []


def _with_overflow_warning(lines: list[str]) -> str:
    """Replace the #MCP_INTERNAL lines of Unity by a warning about the entries it lost."""
    overflow_count = 0
    clean_lines = []
    for line in lines:
        if line.startswith("#MCP_INTERNAL overflow:"):
            with contextlib.suppress(IndexError, ValueError):
                overflow_count = int(line.split(":", 1)[1])
        elif not line.startswith("#MCP_INTERNAL "):
            clean_lines.append(line)
    if overflow_count > 0:
        clean_lines.append(f"[WARN: ring overflow={overflow_count} — some error entries before this window may be lost]")
    return "\n".join(clean_lines)
