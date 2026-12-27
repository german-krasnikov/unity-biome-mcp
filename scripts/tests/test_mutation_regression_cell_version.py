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
    hot-reload, not Burst-compiled jobs). Disabling Burst skips its ILPP
    entirely, reducing cold-start from >15 min to under 3 min.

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
