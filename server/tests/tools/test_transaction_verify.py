"""P-098: apply_scene_change validate_references arg threading + state field."""
import time

import pytest

import unity_mcp.tools.transaction as tr

_EDIT_MODE_STATE = "playing:False\npaused:False\ncompiling:False"


async def _ok_send(cmd, args, **kw):
    if cmd == "editor": return _EDIT_MODE_STATE
    if cmd == "execute_batch": return "ok:3"
    if cmd == "validate_references": return "0 broken"
    if cmd == "get_console_logs": return ""
    if cmd == "scene": return "saved"
    return ""


@pytest.fixture(autouse=True)
def patch_send(monkeypatch):
    monkeypatch.setattr(tr, "_send", _ok_send)
    tr._plans.clear()


def _insert_plan(targets: str = "") -> str:
    plan_id = "p098test"
    tr._plans[plan_id] = {
        "goal": "test", "targets": targets, "checkpoint": "cp",
        "created_at": time.time(), "resolved": {},
    }
    return plan_id


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (None, None),
        ('{"missing_refs":true,"errors":1,"details":"1 ERROR"}', None),
        ('{"missing_refs":1,"errors":2,"details":"100 ERROR, 10 MISSING"}', 2),
        ("1 ERROR, 3 OK (1 missing ref(s), 0 broken script(s))", 1),
        ("1 ERROR, 3 OK, 2 MISSING", 3),
    ],
)
def test_broken_count_uses_canonical_total(response, expected):
    assert tr._broken_reference_count(response) == expected


class TestValidateRefsArgThreading:
    async def test_apply_passes_target_path_to_validate_refs(self, monkeypatch):
        """P-098: validate_references must receive path when plan has targets."""
        plan_id = _insert_plan(targets="/Root/Player")
        calls: list[tuple] = []

        async def tracking_send(cmd, args, **kw):
            calls.append((cmd, dict(args)))
            return await _ok_send(cmd, args, **kw)

        monkeypatch.setattr(tr, "_send", tracking_send)
        await tr.apply_scene_change(plan_id, "create_node name=A")

        vr_calls = [(c, a) for c, a in calls if c == "validate_references"]
        assert vr_calls, "validate_references was not called"
        assert vr_calls[0][1] == {"path": "/Root/Player"}

    async def test_apply_verify_checks_active_scene_when_no_targets(self, monkeypatch):
        """Missing targets use the explicit active-scene path."""
        plan_id = _insert_plan(targets="")
        calls: list[tuple] = []

        async def tracking_send(cmd, args, **kw):
            calls.append((cmd, dict(args)))
            return await _ok_send(cmd, args, **kw)

        monkeypatch.setattr(tr, "_send", tracking_send)
        await tr.apply_scene_change(plan_id, "create_node name=A")

        vr_calls = [(c, a) for c, a in calls if c == "validate_references"]
        assert vr_calls, "validate_references was not called"
        assert vr_calls[0][1] == {"path": "/"}


class TestStateField:
    async def test_apply_returns_APPLIED_on_success(self):
        plan_id = _insert_plan()
        result = await tr.apply_scene_change(plan_id, "create_node name=A")
        assert "state=APPLIED" in result

    async def test_apply_returns_ROLLED_BACK_when_batch_reports_rollback(self, monkeypatch):
        plan_id = _insert_plan()

        async def rollback_send(cmd, args, **kw):
            if cmd == "execute_batch": return "ATOMIC_ROLLBACK: reverted ops 0..0\nok:1 err:1"
            return await _ok_send(cmd, args, **kw)

        monkeypatch.setattr(tr, "_send", rollback_send)
        result = await tr.apply_scene_change(plan_id, "create_node name=A")
        assert "state=ROLLED_BACK" in result

    async def test_op_zero_nothing_to_revert_is_FAILED_first_line(self, monkeypatch):
        plan_id = _insert_plan()

        async def no_rollback_send(cmd, args, **kw):
            if cmd == "execute_batch":
                return (
                    "[0] err: missing target\n"
                    "ATOMIC_ROLLBACK: op 0 failed, nothing to revert\n"
                    "ok:0 err:1"
                )
            return await _ok_send(cmd, args, **kw)

        monkeypatch.setattr(tr, "_send", no_rollback_send)
        result = await tr.apply_scene_change(plan_id, "create_node name=A")

        assert result.splitlines()[0] == "state=FAILED"
        assert "state=ROLLED_BACK" not in result

    async def test_real_reverted_prefix_is_ROLLED_BACK_first_line(self, monkeypatch):
        plan_id = _insert_plan()

        async def rollback_send(cmd, args, **kw):
            if cmd == "execute_batch":
                return (
                    "[0] ok\n[1] err: missing target\n"
                    "ATOMIC_ROLLBACK: reverted ops 0..0\n"
                    "ok:1 err:1"
                )
            return await _ok_send(cmd, args, **kw)

        monkeypatch.setattr(tr, "_send", rollback_send)
        result = await tr.apply_scene_change(plan_id, "create_node name=A")

        assert result.splitlines()[0] == "state=ROLLED_BACK"

    async def test_state_field_is_first_line(self):
        plan_id = _insert_plan()
        result = await tr.apply_scene_change(plan_id, "create_node name=A")
        first_line = result.splitlines()[0]
        assert first_line.startswith("state=")
