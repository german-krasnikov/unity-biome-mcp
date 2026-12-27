import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS.parent))
sys.path.insert(0, str(SCRIPTS))

import run_mutation_regression_cell as cell


def test_parse_args_accepts_target_unity_version() -> None:
    """Before the fix, parse_args would reject --target-unity-version and fail.
    After the fix, the args are accepted and worker.create_worker gets them."""
    args = cell.parse_args([
        "--worker-dir", "/tmp/w",
        "--mode", "full",
        "--receipt", "/tmp/r.json",
        "--target-unity-version", "6000.0.65f1",
        "--target-unity-revision", "a18e2220bd50",
    ])
    assert args.target_unity_version == "6000.0.65f1"
    assert args.target_unity_revision == "a18e2220bd50"


def test_run_cell_signature_accepts_target_unity_version() -> None:
    """run_cell must accept target_unity_version and target_unity_revision kwargs."""
    import inspect
    sig = inspect.signature(cell.run_cell)
    assert "target_unity_version" in sig.parameters
    assert "target_unity_revision" in sig.parameters


def test_burst_compilation_disabled_on_mutation_cell_launch() -> None:
    """Cold ILPP on Linux x64 takes >15 min because Burst processes every
    assembly at first open. Mutation tests do not use Burst (they test FSR
    hot-reload, not Burst-compiled jobs). Run 52116655460: ILPP still
    running at t=901 s without Burst disable. Run 52119832609: with
    -burst-disable-compilation non-Burst (Collections/Jobs) ILPP still
    ran >361 s before 420 s timeout.

    The cell's _launch call must pass -burst-disable-compilation.
    We verify by inspecting the source of run_mutation_regression_cell for
    the flag being passed to _launch / build_headed_unity_command.
    """
    import ast
    import pathlib

    src = pathlib.Path(cell.__file__).read_text(encoding="utf-8")
    assert "-burst-disable-compilation" in src, (
        "run_mutation_regression_cell must pass -burst-disable-compilation "
        "to skip Burst ILPP on cold Linux (run 52116655460: ILPP still running "
        "at t=901 s; both 600 s and 900 s timeouts exhausted)"
    )

def test_preseed_evidence_captured_in_mutation_cell() -> None:
    """Run 52119832609 showed preseed prints applied=True but Unity may not read
    the written XML (Run 6, 33390881487 had the same symptom in fsr-qual before
    evidence_out was added). evidence_out must be passed to _apply_preseed so
    prefs-after-preseed.txt is included in the wait-diagnostics artifact.
    _write_final_prefs_snapshot must also be called so post-run prefs content
    is captured, allowing comparison against what was preseeded."""
    import pathlib
    src = pathlib.Path(cell.__file__).read_text(encoding="utf-8")
    assert "_apply_preseed(worker_dir, os_name=os_name, evidence_out=worker_dir.parent)" in src, (
        "run_mutation_regression_cell must pass evidence_out=worker_dir.parent "
        "to _apply_preseed so prefs snapshot appears in wait-diagnostics artifact"
    )
    assert "_write_final_prefs_snapshot" in src, (
        "run_mutation_regression_cell must call _write_final_prefs_snapshot "
        "in finally block to capture post-run prefs for format/path diagnosis"
    )

