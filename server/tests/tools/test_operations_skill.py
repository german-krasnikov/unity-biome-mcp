"""The stock Unity guide is served through the native MCP Skills extension."""

from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.skills.client import SkillsClientExtension
from mcp.shared.exceptions import MCPError


async def test_operations_skill_serves_the_canonical_guide_and_references(monkeypatch):
    from unity_mcp.server import mcp

    @asynccontextmanager
    async def without_editor(_server):
        yield {}

    monkeypatch.setattr(mcp, "_lifespan", without_editor)
    canonical = (
        Path(__file__).resolve().parents[3]
        / "unity-plugin/ClientSkills/skills/unity-mcp-operations"
    )
    expected = {
        file.relative_to(canonical).as_posix(): file.read_bytes()
        for file in canonical.rglob("*.md")
    }
    assert set(expected) == {
        "SKILL.md",
        "references/batching.md",
        "references/session-and-reuse.md",
        "references/transactions-and-verification.md",
    }

    uri = "skill://unity-mcp-operations/SKILL.md"
    async with Client(mcp, extensions=[SkillsClientExtension()]) as client:
        entries = [entry for entry in await client.list_skills() if str(entry.uri) == uri]
        assert len(entries) == 1
        assert dict((await client.read_skill(uri)).files) == expected
        with pytest.raises(MCPError):
            await client.read_resource(f"{uri}.meta")
