"""The console after a mark, read by the get_console_logs_since tool and by the core adapter, from a model of ConsoleCapture.GetLogs."""
import time

import pytest

from unity_mcp.adapters.core_adapters import UnityConsoleAdapter
from unity_mcp.tools import console
from unity_mcp.tools.generated import catalog_tools

MARK = 1_700_000_000.25


class UnityConsole:
    """Unity counts `since` back from the moment it runs the command, and shows the local time of the entry, cut to milliseconds."""

    def __init__(self, monkeypatch, entries, delays=(), tail=""):
        self.now, self.entries, self.delays, self.tail, self.asked = MARK + 5, entries, list(delays), tail, []
        monkeypatch.setattr(time, "time", lambda: self.now)

    async def send(self, cmd, args):
        assert cmd == "get_console_logs"
        self.asked.append(args)
        self.now += self.delays.pop(0) if self.delays else 0
        lines = [f"[Error] {self._clock(MARK + at)} {text}" for at, text in self.entries if MARK + at >= self.now - args["since"]]
        if args.get("count_only"):
            return str(len(lines))
        return "\n".join(lines) + self.tail if lines else "(no console entries)"

    @staticmethod
    def _clock(at):
        return time.strftime("%H:%M:%S", time.localtime(at)) + f".{int(at % 1 * 1000):03d}"


@pytest.fixture(params=["tool", "adapter"])
def read(request, monkeypatch):
    async def read(unity):
        if request.param == "adapter":
            [entry] = await UnityConsoleAdapter(unity.send).get_since(f"mark:{MARK}")
            return entry["raw"]
        monkeypatch.setattr(catalog_tools, "_send", unity.send)
        monkeypatch.setattr(catalog_tools, "_args", lambda **kw: {k: v for k, v in kw.items() if v is not None})
        return await console.get_console_logs_since(f"mark:{MARK}")
    return read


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


async def test_only_older_entries_are_no_entries(read, monkeypatch):
    assert await read(UnityConsole(monkeypatch, [(-0.1, "before\nits second line")])) == "(no entries since mark)"


async def test_a_repeated_entry_that_began_before_the_mark_is_kept(read, monkeypatch):
    unity = UnityConsole(monkeypatch, [(-0.2, "before"), (-0.1, "two\nlines (x3) @ A.cs:1")])
    result = await read(unity)
    assert result.startswith("[Error]") and result.endswith("two\nlines (x3) @ A.cs:1") and "before" not in result


async def test_the_lost_entries_are_a_warning(read, monkeypatch):
    result = await read(UnityConsole(monkeypatch, [(1, "x")], tail="\n#MCP_INTERNAL overflow:3"))
    assert "#MCP_INTERNAL" not in result
    assert result.endswith("\n[WARN: ring overflow=3 — some error entries before this window may be lost]")


async def test_the_count_of_a_late_answer_is_complete(monkeypatch):
    unity = UnityConsole(monkeypatch, [(0.5, "x")], [10])
    monkeypatch.setattr(catalog_tools, "_send", unity.send)
    monkeypatch.setattr(catalog_tools, "_args", lambda **kw: {k: v for k, v in kw.items() if v is not None})
    assert await console.get_console_logs_since(f"mark:{MARK}", count_only=True) == "1"


@pytest.mark.parametrize("mark_id", ["mark:nan", "mark:-inf", "-1"])
async def test_the_tool_refuses_a_mark_that_is_no_time(mark_id):
    assert await console.get_console_logs_since(mark_id) == "err: invalid mark_id"
