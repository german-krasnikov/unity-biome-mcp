"""Package the first-party guide from the Unity plugin's canonical Markdown."""

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

_SKILL = Path("_skills/unity-mcp-operations")
_PACKAGE = "unity_mcp"


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version, build_data):
        root = Path(self.root)
        staged = root / "src" / _PACKAGE / _SKILL
        if (staged / "SKILL.md").is_file():
            # A wheel built from sdist sees the guide as ordinary package data.
            return

        source = root.parent / "unity-plugin/ClientSkills/skills" / _SKILL.name
        if not (source / "SKILL.md").is_file():
            raise RuntimeError(f"Missing canonical operations guide: {source}")

        destination = Path("src") / _PACKAGE if self.target_name == "sdist" else Path(_PACKAGE)
        for file in sorted(source.rglob("*.md")):
            if file.is_file() and not file.is_symlink():
                target = destination / _SKILL / file.relative_to(source)
                build_data["force_include"][str(file)] = target.as_posix()
