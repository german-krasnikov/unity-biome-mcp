"""Test protocol parsing and terminal-snapshot validation.

Extracted from tools/testing.py for P22 compliance (≤400 lines).
Pure functions — no bridge I/O, no MCP registration.
"""

import json
import re
import uuid
from typing import Any

from ..decisions.generated.terminalerror_logic import (
    TerminalErrorInput,
    TerminalErrorValues,
    terminal_error,
)
from ..generated.testrun_enums import Lifecycle, RunOutcome

_STARTED = "tests-started"
_REQUEST_STATUS = "test-request"
_START_UNKNOWN = "START-UNKNOWN"
_RUN_STATES = frozenset(Lifecycle)
_TERMINAL_OUTCOMES = frozenset(RunOutcome)
_IDENTITY_RE = re.compile(r"^[A-Za-z0-9._-]{1,200}$")
_HEALTH_STREAK_TIMEOUT_THRESHOLD = 3


def new_request_id() -> str:
    return uuid.uuid4().hex


def valid_identity(value: str) -> bool:
    return isinstance(value, str) and _IDENTITY_RE.fullmatch(value) is not None


def parse_fields(value: str, prefix: str) -> dict[str, str] | None:
    """Parse a pipe-delimited protocol record and reject malformed fields."""
    if not isinstance(value, str):
        return None
    parts = value.split("|")
    if not parts or parts[0] != prefix:
        return None
    fields: dict[str, str] = {}
    for part in parts[1:]:
        if "=" not in part:
            return None
        key, field_value = part.split("=", 1)
        if not key or key in fields:
            return None
        fields[key] = field_value
    return fields


def parse_ack(value: str, expected_request_id: str) -> dict[str, str] | None:
    fields = parse_fields(value, _STARTED)
    if fields is None:
        return None
    if fields.get("request_id") != expected_request_id:
        return None
    if not fields.get("run_id") or not fields.get("utf_guid"):
        return None
    if fields.get("state") != "dispatched":
        return None
    return fields


def parse_request_status(
    value: str,
    expected_request_id: str,
) -> dict[str, str] | None:
    fields = parse_fields(value, _REQUEST_STATUS)
    if fields is None or fields.get("request_id") != expected_request_id:
        return None
    if not fields.get("run_id") or fields.get("state") not in _RUN_STATES:
        return None
    outcome = fields.get("outcome", "")
    if fields["state"] == "terminal" and outcome not in _TERMINAL_OUTCOMES:
        return None
    if outcome and outcome not in _TERMINAL_OUTCOMES:
        return None
    return fields


def parse_correlated_start(
    value: str,
    expected_request_id: str,
) -> dict[str, str] | None:
    return (
        parse_ack(value, expected_request_id)
        or parse_request_status(value, expected_request_id)
    )


def is_recoverable_prepared(value: str, fields: dict[str, str] | None) -> bool:
    return (
        fields is not None
        and value.startswith(f"{_REQUEST_STATUS}|")
        and fields.get("state") == "prepared"
        and not fields.get("outcome")
    )


def unknown_start(request_id: str, reason: str) -> str:
    return f"{_START_UNKNOWN}|request_id={request_id}|reason={reason}"


def compact_snapshot(value: str) -> str:
    try:
        return json.dumps(
            json.loads(value), separators=(",", ":"), sort_keys=True, ensure_ascii=False
        )
    except (TypeError, ValueError, json.JSONDecodeError):
        return value or "none"


def decode_snapshot(
    value: str,
    *,
    expected_request_id: str,
    expected_run_id: str,
) -> tuple[dict[str, Any] | None, str | None]:
    try:
        snapshot = json.loads(value)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None, None
    if not isinstance(snapshot, dict):
        return None, None
    run_id = snapshot.get("run_id")
    if run_id is None:
        return None, "run-id-missing"
    if run_id != expected_run_id:
        return None, "run-id-mismatch"
    request_id = snapshot.get("request_id")
    if request_id is None:
        return None, "request-id-missing"
    if request_id != expected_request_id:
        return None, "request-id-mismatch"
    return snapshot, None


def snapshot_matches_intent(
    snapshot: dict[str, Any], *, mode: str, filter_name: str
) -> bool:
    return (
        snapshot.get("source") == "mcp"
        and snapshot.get("mode") == mode
        and str(snapshot.get("filter") or "") == filter_name
    )


_REGEX_METACHARS = frozenset("+*?()[]{}^$\\")


def filter_has_regex_metachar(filter_name: str) -> bool:
    return any(ch in _REGEX_METACHARS for ch in filter_name)


_TERMINAL_ERROR_REASONS = {
    TerminalErrorValues.LIFECYCLE_MISMATCH: "lifecycle-mismatch",
    TerminalErrorValues.REQUEST_INTENT_MISMATCH: "request-intent-mismatch",
    TerminalErrorValues.HEALTH_NO_PROGRESS: "run-health-no-test-progress",
    TerminalErrorValues.HEALTH_UNRESPONSIVE: "run-health-editor-unresponsive",
    TerminalErrorValues.TERMINAL_FLAG_MISSING: "terminal-flag-missing",
    TerminalErrorValues.EXECUTION_BOUNDARY_MISSING: "execution-boundary-missing",
    TerminalErrorValues.CLEANUP_BOUNDARY_MISSING: "cleanup-boundary-missing",
    TerminalErrorValues.RUN_START_BOUNDARY_MISSING: "run-start-boundary-missing",
    TerminalErrorValues.MANIFEST_BOUNDARY_MISSING: "manifest-boundary-missing",
    TerminalErrorValues.RUN_FINISH_BOUNDARY_MISSING: "run-finish-boundary-missing",
    TerminalErrorValues.BUILD_INCOHERENT: "build-incoherent",
    TerminalErrorValues.INVALID_TERMINAL_OUTCOME: "invalid-terminal-outcome",
    TerminalErrorValues.UTF_GUID_MISSING: "utf-guid-missing",
    TerminalErrorValues.UTF_XML_SCOPE_MISSING: "utf-xml-scope-missing",
    TerminalErrorValues.EXPECTED_COUNT_INVALID: "expected-count-invalid",
    TerminalErrorValues.RUN_ZERO_MATCH_METACHAR: "run-zero-match-metachar",
    TerminalErrorValues.RUN_ZERO_MATCH_FILTER: "run-zero-match-filter",
    TerminalErrorValues.TERMINAL_COUNT_INVARIANT: "terminal-count-invariant",
    TerminalErrorValues.TERMINAL_STATUS_COUNT_INVALID: "terminal-status-count-invalid",
    TerminalErrorValues.TERMINAL_STATUS_TOTAL_MISMATCH: "terminal-status-total-mismatch",
    TerminalErrorValues.ISSUES_EVIDENCE_INVALID: "issues-evidence-invalid",
    TerminalErrorValues.INFRASTRUCTURE_ERRORS: "infrastructure-errors",
}


def expected_count_facts(
    snapshot: dict[str, Any], expected: int | None
) -> tuple[bool, str, int]:
    if expected is None:
        return False, "ok", 0
    if isinstance(expected, bool) or not isinstance(expected, int):
        return True, "invalidType", 0
    if expected == 0:
        return True, "zero", 0
    if expected < 0:
        return True, "negative", 0
    invariant_fields = (
        "declared_expected_count", "readable_manifest_count",
        "completed_expected_count", "unique_terminal_count",
    )
    zero_fields = (
        "unmaterialized_expected_count", "missing_count",
        "unexpected_count", "conflict_count",
    )
    broken = any(
        isinstance(snapshot.get(f), bool) or not isinstance(snapshot.get(f), int)
        or snapshot.get(f) != expected
        for f in invariant_fields
    ) or any(
        isinstance(snapshot.get(f), bool) or not isinstance(snapshot.get(f), int)
        or snapshot.get(f) != 0
        for f in zero_fields
    )
    return True, "invariantBroken" if broken else "ok", expected


def status_total_facts(snapshot: dict[str, Any]) -> tuple[bool, int]:
    total = 0
    for field in ("passed", "failed", "skipped", "inconclusive", "cancelled", "invalid"):
        value = snapshot.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return False, 0
        total += value
    return True, total


def gather_terminal_facts(
    snapshot: dict[str, Any], *, mode: str, filter_name: str
) -> TerminalErrorInput:
    health = snapshot.get("health")
    has_expected, expected_count_case, expected_count_value = expected_count_facts(
        snapshot, snapshot.get("expected_count")
    )
    status_counts_valid, status_total = status_total_facts(snapshot)
    issues = snapshot.get("issues")
    issues_valid = isinstance(issues, list) and all(
        isinstance(issue, dict) for issue in issues
    )
    return TerminalErrorInput(
        terminal_lifecycle_ok=snapshot.get("state") == "terminal"
        and snapshot.get("lifecycle") == "terminal",
        terminal_intent_matches=snapshot_matches_intent(
            snapshot, mode=mode, filter_name=filter_name
        ),
        terminal_health_no_progress=health == "no_test_progress",
        terminal_health_unresponsive=health == "editor_unresponsive",
        terminal_is_terminal_flag=snapshot.get("is_terminal") is True,
        terminal_execution_finished=snapshot.get("execution_finished") is True,
        terminal_cleanup_complete=snapshot.get("cleanup_complete") is True,
        terminal_run_started_observed=snapshot.get("run_started_observed") is True,
        terminal_manifest_complete=snapshot.get("manifest_complete") is True,
        terminal_run_finished_observed=snapshot.get("run_finished_observed") is True,
        terminal_build_coherent=snapshot.get("build_coherent") is True,
        terminal_outcome_valid=snapshot.get("outcome") in _TERMINAL_OUTCOMES,
        terminal_utf_guid_present=bool(snapshot.get("utf_guid")),
        terminal_utf_xml_scope_valid=snapshot.get("utf_xml_scope") in {"complete", "partial"},
        terminal_has_expected=has_expected,
        terminal_expected_count_case=expected_count_case,
        terminal_filter_has_metachar=filter_has_regex_metachar(filter_name),
        terminal_status_counts_valid=status_counts_valid,
        terminal_status_total=status_total,
        terminal_expected_count_value=expected_count_value,
        terminal_issues_valid=issues_valid,
        terminal_has_infrastructure_error=issues_valid
        and any(issue.get("severity") == "error" for issue in issues),
    )


def terminal_snapshot_error(
    snapshot: dict[str, Any], *, mode: str, filter_name: str
) -> str | None:
    facts = gather_terminal_facts(snapshot, mode=mode, filter_name=filter_name)
    return _TERMINAL_ERROR_REASONS.get(terminal_error(facts))
