"""Publish the stock client guide using the native MCP Skills provider."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from fastmcp import FastMCP, Skill
from fastmcp.skills.provider import SkillCatalogProvider

_NAME = "unity-mcp-operations"


def _load_operations_skill() -> Skill:
    package = Path(__file__).resolve().parent
    installed = package / "_skills" / _NAME
    if installed.is_dir():
        return Skill.from_directory(installed)

    # Editable installs use the same source as the build hook. Stage Markdown
    # only because Skill.from_directory snapshots every file in its folder.
    source = package.parents[2] / "unity-plugin/ClientSkills/skills" / _NAME
    with TemporaryDirectory(prefix="unity-operations-skill-") as directory:
        staged = Path(directory) / _NAME
        for file in source.rglob("*.md"):
            if file.is_file() and not file.is_symlink():
                target = staged / file.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
        return Skill.from_directory(staged)


def register_operations_skill(server: FastMCP) -> None:
    server.add_provider(SkillCatalogProvider([_load_operations_skill()]))
