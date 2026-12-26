"""An argument the catalog promises to the client is read by the Unity handler of that command.

The walk starts at the methods that CommandRegistry.Register*("cmd", Method, ..., fileHandler: Method) names and follows the calls
from there. A search through all of the C# would not do: "path" is read somewhere, but not by every command that could promise it.
It is a text walk, not a compiler: a key is read when its literal "key" stands in a reached method (an accessor of ToolArgs.g.cs
holds it too), and a call through a variable or a delegate is not followed.
So it is green for a literal that reads nothing: code inside `#if false`, or an exception text that is only the key. And it is red for a
key that is read through a constant or by a method of an instance.
"""
import re
from functools import cache
from pathlib import Path

import pytest
import toolmeta_reader

pytestmark = pytest.mark.csharp_parity

EDITOR = Path(__file__).resolve().parents[3] / "unity-plugin" / "Editor"

# Promised and not read. Whether Unity should read them or the catalog drop them is a decision of the owner.
NOT_READ = {
    "get_frame_stats.include": "ExecGetFrameStats passes no arguments on: the answer is never narrowed",
    "profile.threshold_ms": "mode=triggered, the only mode it is for, answers 'not yet implemented'",
    "scene.include_unsaved": "save_copy always writes the state in memory, as the description says",
}
# Commands of the catalog that Unity does not register, so none of their arguments is checked. They promise none today.
NO_HANDLER = {
    "export_package": "an action of asset; the catalog keeps the name for its timeout only",
    "get_version": "ClientConnectionHandler answers it before the command router",
    "import_package": "an action of asset; the catalog keeps the name for its timeout only",
}

_STRING = r'@"(?:[^"]|"")*"|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)+\''
_REGISTER = re.compile(r'CommandRegistry\.Register(Async|Action)?\(\s*"(\w+)",\s*(?:(?:\w+\.)*(\w+)\.)?(\w+)\s*,(?:[^;]*?\bfileHandler:\s*(\w+))?')


def _blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match[0])


def _close(text: str, start: int, pair: str) -> int:
    """The end of the bracket that opens at `start`."""
    depth = 0
    for match in re.compile(f"[{re.escape(pair)}]").finditer(text, start):
        depth += 1 if match[0] == pair[0] else -1
        if depth == 0:
            return match.end()
    return len(text)


def _methods(source: str):
    """(class, method, body) of every method of a C# file; `if (...) {` comes out too, and nothing calls it."""
    code = re.sub(rf"({_STRING})|//[^\n]*|/\*.*?\*/", lambda m: m[1] or _blank(m), source, flags=re.S)
    bare = re.sub(_STRING, _blank, code)  # brackets inside strings do not count
    classes = [(m[1], m.start(), _close(bare, bare.find("{", m.end()), "{}")) for m in re.finditer(r"\b(?:class|struct)\s+(\w+)", bare)]
    for match in re.finditer(r"(\w+)\s*(?:<[\w, ]+>)?\(", bare):
        head = _close(bare, match.end() - 1, "()")
        opening = re.compile(r"\s*(?:where [^{]*)?(\{|=>)").match(bare, head)
        owner = [name for name, start, end in classes if start < match.start() < end]
        if opening and owner:
            end = _close(bare, opening.start(1), "{}") if opening[1] == "{" else bare.find(";", head)
            yield owner[-1], match[1], code[match.start():end]


@cache
def _editor() -> tuple[dict, dict]:
    """command -> its (class, method)s, and "action" if RegisterAction reads it for them; (class, method) -> its bodies."""
    handlers, bodies = {}, {}
    for path in EDITOR.rglob("*.cs"):
        if "Tests" in path.parts:
            continue
        for owner, name, body in _methods(path.read_text(encoding="utf-8-sig")):
            bodies.setdefault((owner, name), []).append(body)
            for kind, command, cls, method, file_method in _REGISTER.findall(body):
                roots = {(cls or owner, method)} | ({(owner, file_method)} if file_method else set())
                handlers[command] = frozenset(roots), {"action"} if kind == "Action" else set()
    return handlers, bodies


def _calls(owner: str, body: str):
    """What a body may call: Class.Method, and Method of its own class."""
    for dot, name, member in re.findall(r"(\.?)\b([A-Z]\w*)(?=\.(\w+))?", body):
        yield name, member
        if not dot:
            yield owner, name


@cache
def _reached(roots: frozenset) -> str:
    _, bodies = _editor()
    seen, layer = set(), set(roots)
    while layer:
        seen |= layer
        layer = {call for method in layer for body in bodies[method] for call in _calls(method[0], body)} & set(bodies) - seen
    return "\n".join(body for method in seen for body in bodies[method])


def not_read(command: str, keys: set[str]) -> set[str]:
    roots, read_before = _editor()[0][command]
    return {key for key in keys - read_before if f'"{key}"' not in _reached(roots)}


def _promised() -> dict[str, set[str]]:
    return {command: meta["required"] | meta["optional"] for command, meta in toolmeta_reader.read_generated().items()}


def test_every_command_has_a_handler_the_walk_finds():
    handlers, bodies = _editor()
    assert {command for command in _promised() if command not in handlers or not handlers[command][0] <= set(bodies)} == set(NO_HANDLER)


def test_every_promised_argument_is_read_by_its_handler():
    unread = {f"{command}.{key}" for command, keys in _promised().items() if command not in NO_HANDLER for key in not_read(command, keys)}
    assert unread == set(NOT_READ)


def test_an_argument_only_other_commands_read_is_not_read():
    assert not_read("inspect", {"paths", "path", "probe_x"}) == {"path", "probe_x"}
