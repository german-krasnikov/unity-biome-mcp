"""The console after a mark, read by the get_console_logs_since tool, by the core adapter, and by the gates that save a scene or pass
a change, from a model of ConsoleCapture.GetLogs."""
import calendar
import time

import pytest

import unity_mcp.tools.transaction as tr
import unity_mcp.tools.verify as verify
from unity_mcp.adapters.core_adapters import UnityConsoleAdapter
from unity_mcp.middleware import Middleware, wrap_send
from unity_mcp.tools import console
from unity_mcp.tools.generated import catalog_tools

MARK = 1_700_000_000.25
DAY = 86400
OTHER = {"editor": "playing:False\ndirty:False", "get_compile_errors": "compile clean", "checkpoint": "cp", "execute_batch": "ok:1",
         "validate_references": "0 ERROR, 1 OK", "scene": "saved", "get_status": "dirty=False"}


class UnityConsole:
    """Unity counts `since` back from the moment it runs the command, and shows the local time of the entry, cut to milliseconds.

    entries: (seconds after the mark, text[, level]). step: at step[0] seconds the clock of the computer is moved by step[1] seconds.
    lag: what the clock of Unity shows more than the clock of the server.
    """

    def __init__(self, monkeypatch, entries, delays=(), tail="", step=(float("inf"), 0), lag=0, mark=MARK):
        self.at, self.start, self.entries, self.delays = 0, mark, entries, list(delays)
        self.tail, self.step, self.lag, self.asked = tail, step, lag, []
        monkeypatch.setattr(time, "time", lambda: self._clock(self.at))
        monkeypatch.setattr(time, "monotonic", lambda: 1000 + self.at)
        for module in (catalog_tools, verify, tr):
            monkeypatch.setattr(module, "_send", self.send)
        monkeypatch.setattr(catalog_tools, "_args", lambda **kw: {k: v for k, v in kw.items() if v is not None})

    async def send(self, cmd, args, **_):
        if cmd != "get_console_logs":
            return OTHER[cmd]
        self.asked.append(args)
        self.at += self.delays.pop(0) if self.delays else 0
        levels = (args.get("level") or "log,error,exception,assert").lower().split(",")
        begin = self._local(self._clock(self.at) + self.lag) - args["since"] if args["since"] else 0
        lines = [f"[{level[0] if level else 'Error'}] {self._shown(at)} {text}" for at, text, *level in self.entries
                 if self._local(self._clock(at) + self.lag) >= begin and (level[0] if level else "Error").lower() in levels]
        if args.get("count_only"):
            return str(len(lines))
        return ("\n".join(lines) + self.tail).strip() or "(no console entries)"

    def _clock(self, at):
        return self.start + at + (self.step[1] if at >= self.step[0] else 0)

    @staticmethod
    def _local(clock):
        return calendar.timegm(time.localtime(clock)) + clock % 1

    def _shown(self, at):
        clock = self._clock(at) + self.lag
        return time.strftime("%H:%M:%S", time.localtime(clock)) + f".{int(clock % 1 * 1000):03d}"


@pytest.fixture(params=["tool", "adapter"])
def read(request):
    async def read(unity, after=5.0):
        adapter = UnityConsoleAdapter(unity.send)
        mark = await (console.mark_console() if request.param == "tool" else adapter.mark())
        unity.at = after
        return await (console.get_console_logs_since(mark) if request.param == "tool" else _raw(adapter.get_since(mark)))
    return read


async def _raw(entries):
    [entry] = await entries
    return entry["raw"]


@pytest.mark.parametrize("delays", [[], [0.4], [2], [10], [30, 30]])
async def test_a_late_answer_loses_no_entry(read, monkeypatch, delays):
    unity = UnityConsole(monkeypatch, [(-0.1, "before"), (0.0001, "first"), (0.5, "second")], delays)
    result = await read(unity)
    assert "first" in result and "second" in result
    assert "before" not in result


async def test_a_quick_answer_costs_one_call(read, monkeypatch):
    unity = UnityConsole(monkeypatch, [(0.5, "x")], [0.4])
    await read(unity)
    assert len(unity.asked) == 1


async def test_a_slow_unity_is_asked_for_little_more_than_it_needs(read, monkeypatch):
    unity = UnityConsole(monkeypatch, [], [10] * 9)
    await read(unity)
    assert [args["since"] for args in unity.asked] == [5.5, 30]  # 15 seconds after the mark, and 15 for a wait of 10


async def test_only_older_entries_are_no_entries(read, monkeypatch):
    assert await read(UnityConsole(monkeypatch, [(-0.1, "before\nits second line")])) == "(no entries since mark)"


async def test_a_repeated_entry_that_began_before_the_mark_is_kept(read, monkeypatch):
    unity = UnityConsole(monkeypatch, [(-0.2, "before"), (-0.1, "two\nlines (x3) @ A.cs:1")])
    result = await read(unity)
    assert result.startswith("[Error]") and result.endswith("two\nlines (x3) @ A.cs:1") and "before" not in result


@pytest.mark.parametrize("entries,after,step", [
    ([(DAY - 0.3, "new")], DAY + 5, (0, 0)),  # shows the time of day of an entry before the mark
    ([(0.2, "new")], 5, (0.15, -0.6)),  # the clock was set back: a new entry shows a time before the mark
    ([(0.2, "new")], 20, (0.15, -10)),
], ids=["a day", "a small step", "a large step"])
async def test_an_entry_whose_time_is_in_doubt_stays(read, monkeypatch, entries, after, step):
    assert "new" in await read(UnityConsole(monkeypatch, entries, step=step), after)


async def test_a_mark_of_another_process_keeps_every_entry(monkeypatch):
    unity = UnityConsole(monkeypatch, [(-0.1, "maybe before")])
    unity.at = 5
    assert "maybe before" in await console.get_console_logs_since(f"mark:{MARK - 0.0001}")


async def test_the_lines_the_distiller_hides_are_not_no_entries(read, monkeypatch):
    result = await read(UnityConsole(monkeypatch, [(-0.2, "before")], tail="\n[... +40 hidden]"))
    assert result.endswith("[... +40 hidden]")


async def test_the_lost_entries_are_a_warning(read, monkeypatch):
    result = await read(UnityConsole(monkeypatch, [(1, "x")], tail="\n#MCP_INTERNAL overflow:3"))
    assert "#MCP_INTERNAL" not in result
    assert result.endswith("\n[WARN: ring overflow=3 — some error entries before this window may be lost]")


async def test_the_count_of_a_late_answer_is_complete(monkeypatch):
    UnityConsole(monkeypatch, [(0.5, "x")], [10]).at = 5
    assert await console.get_console_logs_since(f"mark:{MARK}", count_only=True) == "1"


@pytest.mark.parametrize("mark_id", ["mark:nan", "mark:-inf", "-1"])
async def test_the_tool_refuses_a_mark_that_is_no_time(mark_id):
    assert await console.get_console_logs_since(mark_id) == "err: invalid mark_id"


# --- The gates: a doubt is a problem ---


@pytest.fixture(params=["verify_after_change", "apply_scene_change"])
def passes(request):
    async def passes(unity, after=5.0):
        if request.param == "verify_after_change":
            mark = await console.mark_console()
            unity.at = after
            label, failure = await verify._gate_console(mark, [])
            assert bool(label) != bool(failure)
            return bool(label)
        plan_id = (await tr.scene_change_plan("goal")).partition("\n")[0].removeprefix("plan_id=")
        unity.at = after
        return "\nsaved=true" in await tr.apply_scene_change(plan_id, "create_node name=A")
    return passes


async def test_a_gate_passes_an_empty_console(passes, monkeypatch):
    assert await passes(UnityConsole(monkeypatch, [(-5, "long before"), (1, "no problem", "Log")]))


@pytest.mark.parametrize("entries,after,given", [
    ([(0.1, "x")], 5, {}),
    ([(0.1, "x", "Assert")], 5, {}),
    ([(DAY - 0.3, "x")], DAY + 5, {}),
    ([(0.1, "x")], 5, {"lag": -0.3}),
    ([(0.2, "x")], 5, {"step": (0.15, -0.6)}),
    ([(0.2, "x")], 0.4, {"step": (0.15, -0.6)}),  # the mark is still in the future
    ([(0.2, "x")], 20, {"step": (0.15, -10)}),
    ([(0.1, "x")], 5, {"delays": [0.6, 1.2, 2.4]}),
    ([(290, "x")], 400, {"mark": 1774745700.0}),  # Berlin leaves out an hour 300 seconds after this mark
    ([], 5, {"tail": "#MCP_INTERNAL overflow:3"}),
    ([], 5, {"tail": "[+3 older problem entries dropped]"}),
    ([], 5, {"tail": "[... +40 hidden]"}),
], ids=["error", "assert", "a day", "Unity is late", "set back", "mark in the future", "set far back", "slow", "summer time",
        "overflow", "dropped", "hidden"])
async def test_a_gate_refuses_what_may_hide_a_problem(passes, monkeypatch, entries, after, given):
    if given.get("mark"):
        if not hasattr(time, "tzset"):
            pytest.skip("no other time zone on this system")
        monkeypatch.setenv("TZ", "Europe/Berlin")
        time.tzset()
    try:
        assert not await passes(UnityConsole(monkeypatch, entries, **given), after)
    finally:
        monkeypatch.undo()
        if hasattr(time, "tzset"):
            time.tzset()


async def test_a_gate_and_the_adapter_read_past_the_distiller(monkeypatch):
    entries = [(-0.2, "/Foo before"), *((1, f"new {i} " + "x" * 60) for i in range(40))]
    unity = UnityConsole(monkeypatch, entries)
    mw = Middleware()
    mw._distiller_enabled = True
    mw._recent_focus.append("/Foo")
    distilled = wrap_send(unity.send, mw)
    assert "hidden]" in await distilled("get_console_logs", {"since": 10})
    monkeypatch.setattr(verify, "_send", distilled)
    adapter = UnityConsoleAdapter(distilled)
    mark = await adapter.mark()
    unity.at = 5
    entry = await _raw(adapter.get_since(mark))
    assert "new 0" in entry and "new 39" in entry and "hidden]" not in entry
    _, failure = await verify._gate_console(mark, [])
    assert "new 0" in failure and "new 39" in failure and "hidden]" not in failure


@pytest.mark.parametrize("mark_id", ["mark:nan", "not a mark"])
async def test_the_verify_gate_refuses_a_mark_that_is_no_time(monkeypatch, mark_id):
    UnityConsole(monkeypatch, [])
    label, failure = await verify._gate_console(mark_id, [])
    assert not label and "mark_id" in failure
