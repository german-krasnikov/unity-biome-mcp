"""Readers of a Unity answer that passed the middleware, which adds its own lines before and after what Unity said."""
import json

import pytest

import unity_mcp.tools.batch as batch
import unity_mcp.tools.transaction as tr
import unity_mcp.tools.verify as verify
from unity_mcp.adapters.core_adapters import UnityVerifyAdapter
from unity_mcp.console_since import new_mark, read_problems_since
from unity_mcp.middleware import Middleware
from unity_mcp.middleware_pipeline import wrap_send

AUTO_STATE = "\n--- AUTO STATE (call #10) ---\nMain\nok:7\nError: a node name\ntimeout: 5"
REFERENCES = json.dumps({"missing_refs": 0, "errors": 0, "details": "0 ERROR"})
ANSWERS = {
    "editor": "playing: False\ndirty: False",
    "get_compile_errors": "No compilation errors",
    "resolve_scene_refs": "OK\t/A\t/A",
    "execute_batch": "[0] ok: renamed to /B\nok:1",
    "validate_references": REFERENCES,
    "get_console_logs": "(no console entries)",
    "get_scene_tree": "Main\nok:7\nError: a node name",
    "get_status": "dirty=False",
}


@pytest.fixture
def unity(monkeypatch):
    """The real middleware before a Unity that answers from ANSWERS."""
    async def send(cmd, args, timeout=0):
        return ANSWERS.get(cmd, "ok")

    wrapped = wrap_send(send, Middleware())
    monkeypatch.setattr(tr, "_send", wrapped)
    tr._plans.clear()
    return wrapped


async def _plan_and_apply() -> str:
    plan = await tr._scene_change_plan_body("goal", "/A")
    assert plan.startswith("plan_id="), plan
    return await tr._apply_scene_change_body(plan.splitlines()[0].removeprefix("plan_id="), "rename_node path=/A name=B")


async def test_every_applied_change_is_reported_and_saved(unity):
    answers = []
    for _ in range(40):
        answers.append(await _plan_and_apply())
        await unity("get_selection", {})  # shifts the calls, so that every tenth one meets the batch

    assert any("--- AUTO STATE" in a for a in answers)
    assert [a for a in answers if not a.startswith("state=APPLIED") or "saved=true" not in a] == []


async def test_plan_and_apply_work_after_many_writes(unity):
    for i in range(12):
        await unity("set_component_property", {"path": f"/N{i}", "component": "T", "prop": "x", "value": "1"})

    assert "saved=true" in await _plan_and_apply()


@pytest.mark.parametrize("notes", [
    AUTO_STATE,
    "\n[confidence: 0.22] [LOW CONFIDENCE: re-read state before writing]",
    "\n⚠ CONSOLE ERRORS:\nError: from the game",
    "\n[PREFETCH get_console_logs: Error: x\nok:0 err:1]",
])
def test_notes_after_the_summary_do_not_change_the_state(notes):
    assert tr._batch_state("[0] ok: done\nok:1" + notes) == "APPLIED"
    assert tr._batch_state("[0] err: no such node\nok:0 err:1" + notes) == "FAILED"
    assert tr._batch_state("[0] ok:\n[1] err: x\nATOMIC_ROLLBACK: reverted ops 0..0\nok:1 err:1" + notes) == "ROLLED_BACK"


def test_notes_before_the_first_row_do_not_change_the_state():
    assert tr._batch_state("LESSON: rename_node → timeout: 5. Try: x\nError: a scene\n[0] ok: done\nok:1") == "APPLIED"


def test_the_names_in_the_scene_tree_are_not_a_summary():
    assert tr._batch_state("[0] ok: done" + AUTO_STATE) == "FAILED"
    assert tr._batch_state("[0] ok: done\nok:1 skip:1" + AUTO_STATE) == "FAILED"


async def test_a_change_that_reads_back_wrong_is_applied_but_not_saved(monkeypatch):
    async def send(cmd, args, timeout=0):
        return ANSWERS[cmd] + ("\n[REFLECT: rename_node: path is still /A]" if cmd == "execute_batch" else "")

    monkeypatch.setattr(tr, "_send", send)
    tr._plans["p"] = {"targets": "", "created_at": new_mark()}
    answer = await tr._apply_scene_change_body("p", "rename_node path=/A name=B")

    assert answer.startswith("state=APPLIED")
    assert "verified=false" in answer
    assert "saved=false" in answer


def test_batch_counts_are_corrected_before_the_scene_tree():
    assert batch._add_preflight_errors_to_summary("[0] ok:\nok:1" + AUTO_STATE, 2) == "[0] ok:\nok:1 err:2" + AUTO_STATE
    assert batch._check_completeness("a\nb", "[0] ok:\nok:1" + AUTO_STATE).startswith("[BATCH_INCOMPLETE: 1 unaccounted]")


@pytest.mark.parametrize("answer", [
    REFERENCES + "\n[confidence: 0.45]",
    "[ISSUES] console: old\n" + REFERENCES,
])
async def test_the_reference_report_is_read_among_notes(answer):
    async def send(cmd, args):
        return answer

    assert tr._broken_reference_count(answer) == 0
    assert (await UnityVerifyAdapter(send).validate_references())["errors"] == 0


def test_a_broken_reference_report_stays_unchecked():
    assert tr._broken_reference_count(REFERENCES[:-5] + "\n[confidence: 0.45]") is None


def test_clean_compilation_is_read_before_a_note():
    assert verify._is_errors_clean("No compilation errors\n[confidence: 0.45]")
    assert not verify._is_errors_clean("Assets/A.cs(1,1): error CS1002\n[confidence: 0.45]")


async def test_the_console_gate_reads_an_empty_console_before_a_note():
    async def problems(answer):
        async def send(cmd, args):
            return answer
        return await read_problems_since(new_mark(), send)

    assert await problems("(no console entries)\n[confidence: 0.45]") == ""
    assert "[Error]" in await problems("[Error] 10:00:00.000 x\n[confidence: 0.45]")
