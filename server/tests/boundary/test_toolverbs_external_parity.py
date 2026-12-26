"""The external tool verbs come from dsl/data and ToolVerbMap.cs reads the generated rows.

Wave 2C-3: external tool verbs (Claude Code built-ins) moved from a hardcoded
dict in ToolVerbMap.cs to dsl/data/toolverbs-external.core-data.
That the generated files state those rows is held by test_dsl_content_lock.py and scripts/dsl.sh check.
"""
from pathlib import Path

import pytest

pytestmark = pytest.mark.csharp_parity

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CORE_DATA = _REPO_ROOT / "dsl" / "data" / "toolverbs-external.core-data"
_CS_FILE = _REPO_ROOT / "unity-plugin" / "Editor" / "Generated" / "ExternalToolVerbs.g.cs"
_PY_FILE = _REPO_ROOT / "server" / "src" / "unity_mcp" / "generated" / "external_tool_verbs.py"


def test_core_data_file_exists():
    """dsl/data/toolverbs-external.core-data must exist."""
    assert _CORE_DATA.exists(), (
        f"{_CORE_DATA} not found — run Wave 2C-3 to create it"
    )


def test_py_generated_file_exists():
    """server/src/unity_mcp/generated/external_tool_verbs.py must exist."""
    assert _PY_FILE.exists(), (
        f"{_PY_FILE} not found — run Wave 2C-3 to generate it"
    )


def test_cs_generated_file_exists():
    """unity-plugin/Editor/Generated/ExternalToolVerbs.g.cs must exist."""
    assert _CS_FILE.exists(), (
        f"{_CS_FILE} not found — run Wave 2C-3 to generate it"
    )


def test_toolverbmap_references_generated_rows():
    """ToolVerbMap.cs must reference ExternalToolVerbRows (not a hardcoded dict)."""
    toolverbmap = _REPO_ROOT / "unity-plugin" / "Editor" / "Chat" / "CLI" / "ToolVerbMap.cs"
    text = toolverbmap.read_text(encoding="utf-8")
    assert "ExternalToolVerbRows" in text, (
        "ToolVerbMap.cs does not reference ExternalToolVerbRows — "
        "update it to use the generated rows (Wave 2C-3)"
    )
