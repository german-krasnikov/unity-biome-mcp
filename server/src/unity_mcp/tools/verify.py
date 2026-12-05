"""Single verification gate after code/scene changes (P1.7).

Additive gates — only enabled ones run:
  1. await_compile  (always)
  2. get_compile_errors  (always)
  3. validate_references on active scene roots (depth 3)
  4. get_console_logs_since mark_id  (if mark_id provided)
  5. run_tests_wait mode filter  (if run_tests_mode provided)
  6. run_playtest_suite paths  (if playtests provided)

Returns PASS when all enabled gates pass, FAIL at the first gate that fails.
"""

import json
import re

from fastmcp.exceptions import ToolError

from ..adapters.core_adapters import UnityVerifyAdapter
from . import code_intel as _ci
from . import console as _con
from . import runtime as _rt
from . import testing as _test
from ._common import bind
from .generated.catalog_tools import verify_after_change  # noqa: F401

_DROPPED_RE = re.compile(r"\[\+\d+ older problem entries dropped\]")
_ALWAYS_GATES = ("compile", "errors_clean", "references")
_ALL_OPTIONAL = ("console", "tests", "playtests")
_TOTAL_GATES = len(_ALWAYS_GATES) + len(_ALL_OPTIONAL)

_send = None
_args = None


def _is_compile_clean(result: str) -> bool:
    r = result.strip().lower()
    return r.startswith("compile clean") or "no compilation errors" in r or r in ("", "no errors")


def _is_errors_clean(result: str) -> bool:
    r = result.strip()
    return r.casefold() in {"", "no compilation errors", "no errors"}


def _snapshot_count(snapshot: dict, *names: str) -> int | None:
    counts = snapshot.get("counts")
    sources = (counts, snapshot) if isinstance(counts, dict) else (snapshot,)
    for source in sources:
        for name in names:
            value = source.get(name)
            if isinstance(value, int) and not isinstance(value, bool):
                return value
    return None


def _is_snapshot_pass(snapshot: dict) -> bool:
    if not isinstance(snapshot.get("request_id"), str) or not snapshot["request_id"]:
        return False
    if not isinstance(snapshot.get("run_id"), str) or not snapshot["run_id"]:
        return False
    if not isinstance(snapshot.get("utf_guid"), str) or not snapshot["utf_guid"]:
        return False
    state = snapshot.get("state")
    lifecycle = snapshot.get("lifecycle")
    if state is not None and lifecycle is not None and state != lifecycle:
        return False
    if (state or lifecycle) != "terminal" or snapshot.get("outcome") != "passed":
        return False
    if snapshot.get("is_terminal") is not True:
        return False
    if snapshot.get("execution_finished") is not True:
        return False
    if snapshot.get("cleanup_complete") is not True:
        return False
    if snapshot.get("build_coherent") is not True:
        return False
    if snapshot.get("utf_version") != "1.6.0":
        return False
    if snapshot.get("manifest_complete") is not True:
        return False
    if snapshot.get("run_started_observed") is not True:
        return False
    if snapshot.get("run_finished_observed") is not True:
        return False

    expected = _snapshot_count(snapshot, "expected", "expected_count")
    completed = _snapshot_count(
        snapshot, "completed", "finished", "completed_expected_count"
    )
    missing = _snapshot_count(snapshot, "missing", "missing_count")
    unexpected = _snapshot_count(snapshot, "unexpected", "unexpected_count")
    conflicts = _snapshot_count(snapshot, "conflicts", "conflict", "conflict_count")
    if expected is None or completed is None or expected <= 0:
        return False
    if completed != expected:
        return False
    if (missing, unexpected, conflicts) != (0, 0, 0):
        return False

    errors = snapshot.get("errors")
    if errors not in (None, []):
        return False
    issues = snapshot.get("issues")
    return isinstance(issues, list) and not any(
        isinstance(issue, dict) and issue.get("severity") == "error"
        for issue in issues
    )


def _is_tests_pass(result: str) -> bool:
    stripped = result.strip()
    if stripped.startswith((
        "BLOCKED:", "TIMEOUT", "START-UNKNOWN", "PROTOCOL-ERROR", "tests-started",
    )):
        return False
    try:
        snapshot = json.loads(stripped)
    except (TypeError, ValueError, json.JSONDecodeError):
        return False
    return isinstance(snapshot, dict) and _is_snapshot_pass(snapshot)


def _is_suite_pass(result: str) -> bool:
    if not result:
        return False
    first_line = result.strip().splitlines()[0]
    match = re.match(
        r"SUITE:\s*(\d+)\s*/\s*(\d+)\s+passed\s*\([^)]*\)",
        first_line,
        re.IGNORECASE,
    )
    if not match:
        return False
    passed, total = int(match.group(1)), int(match.group(2))
    if total <= 0 or passed != total:
        return False
    return not re.search(
        r"\b(?:FAIL|ERROR|CONSOLE_ERR|BLOCKED|TIMEOUT)\b|timed_out:true",
        result,
        re.IGNORECASE,
    )


def _extract_ratio(result: str) -> str:
    try:
        snapshot = json.loads(result)
    except (TypeError, ValueError, json.JSONDecodeError):
        snapshot = None
    if isinstance(snapshot, dict):
        expected = _snapshot_count(snapshot, "expected", "expected_count")
        completed = _snapshot_count(
            snapshot, "completed", "finished", "completed_expected_count"
        )
        if expected is not None and completed is not None:
            return f"{completed}/{expected}"
    m = re.search(r"\d+/\d+", result)
    if m:
        return m.group(0)
    m2 = re.search(r"(\d+)\s+(?:tests?\s+)?passed", result, re.IGNORECASE)
    return f"{m2.group(1)} passed" if m2 else "ok"


def _fail(gate: str, detail: str, skipped: list[str]) -> str:
    lines = [f"FAIL: {gate} gate failed", f"  {detail.strip()}"]
    if skipped:
        lines.append(f"next gates skipped: {', '.join(skipped)}")
    return "\n".join(lines)


# --- Gate helpers (each runs one gate; returns (label, fail_msg)) ---

async def _gate_compile(timeout: float, skip: list[str]) -> tuple[str, str]:
    compile_timeout = min(timeout, 120.0)
    try:
        result = await _ci.await_compile(timeout=compile_timeout)
        if _is_compile_clean(result):
            return "compile", ""
        return "", _fail("await_compile", result, skip)
    except Exception as e:
        return "", _fail("await_compile", str(e), skip)


async def _gate_errors(skip: list[str]) -> tuple[str, str]:
    try:
        errors = await _con.get_compile_errors()
        if _is_errors_clean(errors):
            return "errors_clean", ""
        return "", _fail("get_compile_errors", errors, skip)
    except Exception as e:
        return "", _fail("get_compile_errors", str(e), skip)


async def _gate_console(mark_id: str, skip: list[str]) -> tuple[str, str]:
    try:
        result = await _con.get_console_logs_since(mark_id, level="error,exception,assert")
        if result.startswith("err: overflow:"):
            return "", _fail("console_overflow", result, skip)
        filtered = _DROPPED_RE.sub("", result).strip()
        if filtered and filtered != "no logs":
            return "", _fail("console_since", result, skip)
        return "console_clean", ""
    except Exception as e:
        return "", _fail("console_since", str(e), skip)


async def _gate_tests(
    run_tests_mode: str, test_filter: str, timeout: float, skip: list[str]
) -> tuple[str, str]:
    test_result = await _test.run_tests_wait(
        mode=run_tests_mode, filter=test_filter, timeout=timeout
    )
    if _is_tests_pass(test_result):
        return f"tests({_extract_ratio(test_result)})", ""
    classes = re.findall(r"^FAIL\s+(\w+)", test_result, re.MULTILINE)
    rec = f'run_tests_wait mode="{run_tests_mode}"'
    if classes:
        rec += f' filter="{"|".join(dict.fromkeys(classes))}"'
    first_line = test_result.split("\n")[0]
    return "", _fail("tests", f"{first_line}\n  recommended: {rec}", skip)


async def _gate_playtests(
    playtests: str, auto_play: bool, restart_between: bool, suite_timeout: float
) -> tuple[str, str]:
    try:
        result = await _rt.run_playtest_suite(
            playtests,
            auto_play=auto_play,
            restart_between=restart_between,
            suite_timeout=suite_timeout,
        )
    except Exception as e:
        return "", _fail("playtests", f"{type(e).__name__}: {e}", [])
    if _is_suite_pass(result):
        return f"playtests({_extract_ratio(result)})", ""
    return "", _fail("playtests", result, [])


async def _optional_gates(
    mark_id: str,
    run_tests_mode: str,
    test_filter: str,
    playtests: str,
    timeout: float,
    auto_play: bool,
    restart_between: bool,
    suite_timeout: float,
    optional_gates: list[str],
) -> tuple[list[str], str]:
    """Run all enabled gates in order. Returns (passed_labels, fail_msg)."""
    passed: list[str] = []

    if mark_id:
        skip = [g for g in optional_gates if g != "console"]
        label, err = await _gate_console(mark_id, skip)
        if err:
            return passed, err
        passed.append(label)

    if run_tests_mode:
        skip = ["playtests"] if playtests else []
        label, err = await _gate_tests(run_tests_mode, test_filter, timeout, skip)
        if err:
            return passed, err
        passed.append(label)

    if playtests:
        label, err = await _gate_playtests(playtests, auto_play, restart_between, suite_timeout)
        if err:
            return passed, err
        passed.append(label)

    return passed, ""


async def _verify_after_change_body(
    changed_files: str = "",
    test_filter: str = "",
    run_tests_mode: str = "",
    playtests: str = "",
    mark_id: str = "",
    timeout: float = 300.0,
    auto_play: bool = False,
    restart_between: bool = False,
    suite_timeout: float = 300.0,
    report_format: str = "text",
) -> str:
    """Single verification gate after code/scene changes.
    Gates are additive — only enabled ones run:
    1. await_compile (always)
    2. get_compile_errors (always)
    3. validate_references on active scene roots (depth 3)
    4. get_console_logs_since mark_id (if mark_id provided)
    5. run_tests_wait mode filter (if run_tests_mode provided)
    6. run_playtest_suite paths (if playtests provided)
    Returns PASS only when ALL enabled gates pass.
    Failure includes which gate failed and recommended next command."""
    optional_gates = [
        g for g, flag in [
            ("console", mark_id),
            ("tests", run_tests_mode),
            ("playtests", playtests),
        ]
        if flag
    ]
    if report_format not in {"text", "json"}:
        raise ToolError("report_format must be text or json")

    passed = []
    label, err = await _gate_compile(timeout, optional_gates)
    if not err:
        passed.append(label)
        label, err = await _gate_errors(optional_gates)
        if not err:
            passed.append(label)

    # In text mode retain fail-fast behaviour if the project cannot compile.
    if err and report_format == "text":
        return err
    try:
        report = await UnityVerifyAdapter(_send).verify_after_change()
    except Exception as exc:
        failure = _fail("references", str(exc), optional_gates)
        if report_format == "json":
            raise ToolError(failure) from exc
        return failure

    refs = report["references"]
    if not err:
        state = report["compilation"]["state"]
        if state != "idle":
            err = _fail("compile", state, optional_gates)
        elif refs["errors"]:
            err = _fail("references", f"missing_refs={refs['missing_refs']} errors={refs['errors']}", optional_gates)
        else:
            passed.append("references")
            optional, err = await _optional_gates(
                mark_id, run_tests_mode, test_filter, playtests, timeout,
                auto_play, restart_between, suite_timeout, optional_gates,
            )
            passed.extend(optional)
    skipped = [g for g in _ALL_OPTIONAL if g not in set(optional_gates)]
    suffix = f" | SKIPPED: {', '.join(skipped)}" if skipped else ""
    summary = err or (f"PASS({len(passed)}/{_TOTAL_GATES}): " + " + ".join(passed) + suffix)
    if report_format == "json":
        return json.dumps({**report, "passed": not err, "summary": summary}, ensure_ascii=False)
    return summary


def register(mcp, send, args):
    bind(globals(), send, args)
