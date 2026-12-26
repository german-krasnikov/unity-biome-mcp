"""Translate canonical MCP names at the private Unity wire boundary."""

from biome_editor.public_names import public_vocabulary

from .generated.public_wire_names import PUBLIC_TO_WIRE

_PUBLIC_TO_RETIRED = {public: old for public, old in public_vocabulary("unity").items() if old}
_RETIRED_TO_PUBLIC = {old: public for public, old in _PUBLIC_TO_RETIRED.items()}


def public_name(wire_name: str) -> str:
    return _RETIRED_TO_PUBLIC.get(wire_name, wire_name)


def public_tool_names(command: str, data):
    """Expose public names in the editor's roster and command-flag fields."""
    if not isinstance(data, str):
        return data
    if command in {"get_enabled_tools", "get_disabled_tools"}:
        return ",".join(public_name(name) for name in data.split(","))
    if command == "get_capabilities":
        lines = []
        for line in data.splitlines():
            label, sep, values = line.partition(":")
            if sep and label in {"mutating_cmds", "runtime_cmds", "read_cmds", "commands", "tools"}:
                line = label + sep + ",".join(public_name(name) for name in values.split(","))
            lines.append(line)
        return "\n".join(lines)
    return data


def roster_name(public: str) -> str:
    """The settings key used by existing Unity binary versions."""
    return _PUBLIC_TO_RETIRED.get(public, public)


def is_retired_name(name: str) -> bool:
    return name in _RETIRED_TO_PUBLIC


def _wire_batch(commands: str) -> str:
    lines = []
    for line in commands.split("\n"):  # as BatchHelper.ParseLines: splitlines would also cut inside a value, at U+2028
        stripped = line.lstrip()
        if stripped and not stripped.startswith("#"):
            cmd = stripped.split(maxsplit=1)[0]
            wire = PUBLIC_TO_WIRE.get(cmd, cmd)
            start = len(line) - len(stripped)
            line = line[:start] + wire + stripped[len(cmd):]
        lines.append(line)
    return "\n".join(lines)


def editor_payload(command: str, args: dict) -> tuple[str, dict]:
    commands = args.get("commands")
    if command == "execute_batch" and isinstance(commands, str):
        args = {**args, "commands": _wire_batch(commands)}
    return PUBLIC_TO_WIRE.get(command, command), args
