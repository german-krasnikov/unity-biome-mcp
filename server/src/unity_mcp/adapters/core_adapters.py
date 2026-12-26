"""Unity adapters for biome-editor-core ABCs.

Each adapter translates ABC method calls → bridge.send('tool', args) → parse response.
No imports from unity_mcp.tools — just the send callable.
"""
import json
import re
import time
import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from biome_editor.interfaces import (
    CONSOLE_NO_ENTRIES,
    CONSOLE_NO_ENTRIES_SINCE,
    IAnimationSystem,
    IAssetManager,
    IBatchSystem,
    ICompileSystem,
    IConsoleLog,
    IEditorOps,
    IFilesystem,
    IMaterialSystem,
    INodeOps,
    IPlayMode,
    IProjectSettings,
    IPropertySystem,
    ISceneGraph,
    ISignalSystem,
    ITestingSystem,
    ITimelineSystem,
    ITransformSystem,
    IVerifySystem,
    IVFXSystem,
    IViewportCapture,
    MaterialPropertyInfo,
    MaterialPropertyType,
)
from biome_editor.interfaces.verify import reference_report, verification_report

from ..answer_notes import json_object
from ..console_since import new_mark, read_console_since
from ..inference import PRIMITIVES
from ..input_normalizer import normalize_value

type SendFn = Callable[[str, dict[str, Any]], Coroutine[Any, Any, str]]

_TYPE_MAP: dict[str, MaterialPropertyType] = {
    "color": MaterialPropertyType.COLOR,
    "float": MaterialPropertyType.FLOAT,
    "single": MaterialPropertyType.FLOAT,
    "texture": MaterialPropertyType.TEXTURE,
    "texture2d": MaterialPropertyType.TEXTURE,
    "vector": MaterialPropertyType.VECTOR,
    "vector2": MaterialPropertyType.VECTOR,
    "vector3": MaterialPropertyType.VECTOR,
    "vector4": MaterialPropertyType.VECTOR,
    "bool": MaterialPropertyType.BOOL,
    "boolean": MaterialPropertyType.BOOL,
    "int": MaterialPropertyType.INT,
    "int32": MaterialPropertyType.INT,
}


def _parse_property_line(line: str) -> MaterialPropertyInfo | None:
    if ":" not in line:
        return None
    name, _, raw_type = line.partition(":")
    name = name.strip()
    raw_type = raw_type.strip().lower()
    prop_type = _TYPE_MAP.get(raw_type, MaterialPropertyType.FLOAT)
    return MaterialPropertyInfo(name=name, type=prop_type)


def _one_path(path: str) -> str:
    """inspect splits its paths at commas and has no escape for them."""
    if "," in path:
        raise ValueError(f"Unity would read a path with a comma as several objects: {path!r}")
    return path


class UnityMaterialAdapter(IMaterialSystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def create_material(self, path: str, shader: str | None = None) -> dict:
        r = await self._send("material", {"action": "create", "path": path, "shader": shader})
        return {"result": r}

    async def get_material(self, path: str | None = None, object_path: str | None = None, slot: int = 0) -> dict:
        r = await self._send("material", {"action": "get", "path": path, "object_path": object_path, "slot": slot})
        return {"result": r}

    async def set_material_property(self, path: str, prop: str, value: Any) -> dict:
        r = await self._send("material", {"action": "set", "path": path, "prop": prop, "value": str(value)})
        return {"result": r}

    async def assign_material(self, object_path: str, material_path: str, slot: int = 0) -> dict:
        r = await self._send("material", {
            "action": "copy", "source": material_path, "targets": object_path, "slot": slot,
        })
        return {"result": r}

    async def list_material_properties(self, path: str) -> list[MaterialPropertyInfo]:
        r = await self._send("material", {"action": "list_properties", "path": path})
        if not r or r == "(no properties)":
            return []
        props = []
        for line in r.splitlines():
            info = _parse_property_line(line)
            if info:
                props.append(info)
        return props


class UnityAnimationAdapter(IAnimationSystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def list_animations(self, object_path: str) -> list[str]:
        r = await self._send("animation", {"action": "get", "path": object_path})
        return [line.strip() for line in r.splitlines() if line.strip()] if r else []

    async def get_animation(self, object_path: str, name: str) -> dict:
        r = await self._send("animation", {"action": "get", "path": object_path, "clip": name})
        return {"result": r}

    async def play_animation(self, object_path: str, name: str, speed: float = 1.0) -> dict:
        r = await self._send("animation", {"action": "preview", "path": object_path, "clip": name, "time": 0.0})
        return {"result": r}

    async def stop_animation(self, object_path: str) -> dict:
        r = await self._send("animation", {"action": "preview", "path": object_path, "time": 0.0})
        return {"result": r}

    async def set_animation_property(self, object_path: str, name: str, prop: str, value: Any) -> dict:
        r = await self._send("animation", {
            "action": "edit", "path": object_path, "clip": name,
            "property": prop, "keys": str(value),
        })
        return {"result": r}


class UnityVFXAdapter(IVFXSystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def get_particle_system(self, object_path: str) -> dict:
        r = await self._send("particle", {"action": "get", "path": object_path})
        return {"result": r}

    async def set_particle_property(self, object_path: str, prop: str, value: Any) -> dict:
        r = await self._send("particle", {"action": "set", "path": object_path, "prop": prop, "value": str(value), "module": "main"})
        return {"result": r}

    async def play_particles(self, object_path: str) -> dict:
        r = await self._send("particle", {"action": "play", "path": object_path})
        return {"result": r}

    async def stop_particles(self, object_path: str) -> dict:
        r = await self._send("particle", {"action": "stop", "path": object_path})
        return {"result": r}


class UnityTimelineAdapter(ITimelineSystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def list_tracks(self, object_path: str) -> list[dict]:
        r = await self._send("timeline", {"action": "get", "path": object_path})
        tracks = []
        for line in r.splitlines():
            line = line.strip()
            if line:
                tracks.append({"raw": line})
        return tracks

    async def add_track(self, object_path: str, track_type: str, target: str) -> dict:
        r = await self._send("timeline", {"action": "add_track", "path": object_path, "track_type": track_type, "binding": target})
        return {"result": r}

    async def set_keyframe(self, object_path: str, track: str, time: float, value: Any) -> dict:
        r = await self._send("animation", {
            "action": "add_key", "path": object_path, "clip": track,
            "time": time, "keys": str(value),
        })
        return {"result": r}

    async def get_keyframes(self, object_path: str, track: str) -> list[dict]:
        r = await self._send("timeline", {"action": "get", "path": object_path, "track": track})
        keys = []
        for line in r.splitlines():
            line = line.strip()
            if line:
                keys.append({"raw": line})
        return keys

    async def remove_track(self, object_path: str, track: str) -> dict:
        r = await self._send("timeline", {"action": "remove_track", "path": object_path, "track": track})
        return {"result": r}

    async def play_timeline(self, object_path: str, from_time: float = 0.0) -> dict:
        r = await self._send("timeline", {"action": "preview", "path": object_path, "time": from_time})
        return {"result": r}

    async def stop_timeline(self, object_path: str) -> dict:
        raise NotImplementedError("stop_timeline not supported in Unity Editor mode (no runtime playback)")


class UnitySceneAdapter(ISceneGraph):
    def __init__(self, send: SendFn):
        self._send = send

    async def get_tree(self, depth: int = -1) -> dict:
        r = await self._send("get_scene_tree", {"depth": depth})
        return {"result": r}

    async def find_nodes(self, pattern: str) -> list[dict]:
        r = await self._send("find_nodes", {"pattern": pattern})
        return [{"result": r}]

    async def create_node(self, node_type: str, name: str, parent_path: str) -> dict:
        args = {"name": name, "parent": parent_path}
        # A GameObject has no type of its own: it is made as a primitive or gets the named component.
        if node_type in PRIMITIVES:
            args["primitive"] = node_type
        elif node_type != "GameObject":
            if "," in node_type or len(node_type.split()) != 1:
                raise ValueError(f"create_node takes one type, got {node_type!r}")
            # Unity creates the object before it looks for the component. An unknown name must not leave an empty object behind.
            # A short name can mean another type first (Image: UIElements.Image, not a component); the full name is always clear.
            schema = str(await self._send("get_schema", {"type": node_type}))
            if not any(line.startswith("Schema:") for line in schema.splitlines()):  # the middleware may put its lines first
                raise ValueError(f"nothing created, use the full name of a component: {schema}")
            args["components"] = node_type
        r = await self._send("create_node", args)
        return {"result": r}

    async def delete_node(self, path: str) -> dict:
        r = await self._send("delete_node", {"path": path})
        return {"result": r}

    async def instance_scene(self, path: str, parent_path: str) -> dict:
        r = await self._send("scene", {"action": "open", "path": path})
        return {"result": r}

    async def open_scene(self, path: str) -> dict:
        r = await self._send("scene", {"action": "open", "path": path})
        return {"result": r}

    async def save_scene(self, path: str | None = None) -> dict:
        r = await self._send("scene", {"action": "save", "path": path or ""})
        return {"result": r}


class UnityPropertyAdapter(IPropertySystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def get_properties(self, node_path: str) -> dict:
        r = await self._send("inspect", {"paths": _one_path(node_path)})
        return {"result": r}

    async def set_property(self, node_path: str, prop: str, value: Any) -> dict:
        r = await self._send("set_component_property", {"path": node_path, "prop": prop, "value": str(value)})
        return {"result": r}


class UnityConsoleAdapter(IConsoleLog):
    def __init__(self, send: SendFn):
        self._send = send

    async def get_logs(self, count: int = 50, level: str = "all") -> list[dict]:
        r = await self._send("get_console_logs", {"count": count, "level": level})
        return [{"raw": r}]

    async def mark(self) -> str:
        # Unity stores no marks: a mark is the time it was made, in the format of the mark_console tool.
        return f"mark:{new_mark()}"

    async def get_since(self, mark_id: str) -> list[dict]:
        try:
            mark = float(mark_id.removeprefix("mark:").partition(":")[0])
        except ValueError:
            raise ValueError(f"not a console mark: {mark_id!r}") from None
        if not 0 <= mark <= time.time():
            raise ValueError(f"console mark is not in the past: {mark_id!r}")
        r = await read_console_since(mark, lambda since: self._send("get_console_logs", {"since": since, "_no_distill": True}))
        return [{"raw": CONSOLE_NO_ENTRIES_SINCE if r in ("", CONSOLE_NO_ENTRIES) else r}]


class UnityViewportAdapter(IViewportCapture):
    def __init__(self, send: SendFn):
        self._send = send

    async def screenshot(self, camera: str = "scene") -> bytes:
        import base64
        r = await self._send("screenshot", {"camera": camera})
        return base64.b64decode(r) if r else b""

    async def screenshot_game(self, camera: str | None = None) -> bytes:
        import base64
        args: dict[str, Any] = {"camera": camera or "game"}
        r = await self._send("screenshot", args)
        return base64.b64decode(r) if r else b""


class UnityCompileAdapter(ICompileSystem):
    def __init__(self, send: SendFn):
        self._send = send
        self._compiling = False

    async def get_errors(self) -> list[dict]:
        r = await self._send("get_compile_errors", {})
        return [{"raw": r}]

    @property
    def is_compiling(self) -> bool:
        return self._compiling

    async def sync(self, timeout: float = 60.0) -> None:
        self._compiling = True
        try:
            await self._send("recompile", {"timeout": timeout})
        finally:
            self._compiling = False


class UnityPlayModeAdapter(IPlayMode):
    def __init__(self, send: SendFn):
        self._send = send
        self._playing = False

    async def enter(self) -> dict:
        r = await self._send("editor", {"action": "play"})
        self._playing = True
        return {"result": r}

    async def exit(self) -> dict:
        r = await self._send("editor", {"action": "stop"})
        self._playing = False
        return {"result": r}

    @property
    def is_playing(self) -> bool:
        return self._playing

    async def get_state(self) -> str:
        r = await self._send("editor", {"action": "state"})
        if "playing" in str(r).lower():
            self._playing = True
            return "playing"
        self._playing = False
        return "stopped"


class UnitySignalAdapter(ISignalSystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def list_signals(self, node_path: str) -> list[dict]:
        r = await self._send("list_events", {"path": node_path})
        return [{"raw": r}]

    async def connect_signal(self, source: str, signal: str, target: str, method: str) -> dict:
        r = await self._send("wire_event", {
            "source": source, "event": signal, "target": target, "method": method,
        })
        return {"result": r}

    async def disconnect_signal(self, source: str, signal: str, target: str, method: str) -> dict:
        r = await self._send("unwire_event", {
            "source": source, "event": signal, "target": target, "method": method,
        })
        return {"result": r}

    async def get_connections(self, node_path: str, signal: str) -> list[dict]:
        r = await self._send("get_unity_events", {"path": node_path, "event": signal})
        return [{"raw": r}]


class UnityNodeOpsAdapter(INodeOps):
    def __init__(self, send: SendFn):
        self._send = send

    async def rename(self, path: str, new_name: str) -> dict:
        r = await self._send("rename_node", {"path": path, "name": new_name})
        return {"result": r}

    async def reparent(self, path: str, new_parent: str) -> dict:
        r = await self._send("reparent_node", {"path": path, "parent": new_parent})
        return {"result": r}

    async def duplicate(self, path: str, new_name: str | None = None) -> dict:
        raise NotImplementedError("duplicate not exposed in Unity MCP tools")

    async def describe(self, path: str) -> dict:
        r = await self._send("inspect", {"paths": _one_path(path)})
        return {"result": r}

    async def call_method(self, path: str, method: str, args: list[Any] | None = None) -> dict:
        raise NotImplementedError("call_method not exposed in Unity MCP tools")


class UnityFilesystemAdapter(IFilesystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def read_file(self, path: str) -> str:
        raise NotImplementedError("read_file not exposed in Unity MCP tools")

    async def write_file(self, path: str, content: str) -> dict:
        raise NotImplementedError("write_file not exposed in Unity MCP tools")

    async def list_dir(self, path: str) -> list[dict]:
        raise NotImplementedError("list_dir not exposed in Unity MCP tools")

    async def search_files(self, pattern: str, in_path: str | None = None) -> list[str]:
        raise NotImplementedError("search_files not exposed in Unity MCP tools")


class UnityProjectSettingsAdapter(IProjectSettings):
    def __init__(self, send: SendFn):
        self._send = send

    async def get_setting(self, key: str, default: Any = None) -> Any:
        r = await self._send("project_settings", {"action": "get", "key": key})
        return r if r else default

    async def set_setting(self, key: str, value: Any) -> dict:
        r = await self._send("project_settings", {"action": "set", "key": key, "value": str(value)})
        return {"result": r}


class UnityEditorOpsAdapter(IEditorOps):
    def __init__(self, send: SendFn):
        self._send = send

    async def undo(self) -> dict:
        r = await self._send("undo", {})
        return {"result": r}

    async def get_selection(self) -> list[str]:
        r = await self._send("get_selection", {})
        if not r:
            return []
        return [line.strip() for line in str(r).splitlines() if line.strip()]

    async def select_node(self, path: str) -> dict:
        r = await self._send("editor", {"action": "select", "path": path})
        return {"result": r}

    async def describe_class(self, class_name: str) -> dict:
        r = await self._send("get_schema", {"type": class_name})
        return {"result": r}


class UnityTransformAdapter(ITransformSystem):
    def __init__(self, send: SendFn):
        self._send = send

    async def set_transform(
        self,
        path: str,
        position: list[float] | None = None,
        rotation: list[float] | None = None,
        scale: list[float] | None = None,
    ) -> dict:
        args: dict[str, Any] = {"path": path, "component": "Transform"}
        if position:
            args["prop"] = "localPosition"
            args["value"] = f"{position[0]},{position[1]},{position[2]}"
            await self._send("set_component_property", args)
        if rotation:
            args["prop"] = "localEulerAngles"
            args["value"] = f"{rotation[0]},{rotation[1]},{rotation[2]}"
            await self._send("set_component_property", args)
        if scale:
            args["prop"] = "localScale"
            args["value"] = f"{scale[0]},{scale[1]},{scale[2]}"
            await self._send("set_component_property", args)
        return {"result": "ok"}

    async def get_spatial_context(self, path: str) -> dict:
        r = await self._send("get_spatial_context", {"path": path})
        return {"result": r}


# The escapes BatchHelper.ParseValue knows. It takes every other character as it is.
_BATCH_ESCAPES = str.maketrans({"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"})


def _is_plain_item(item: Any) -> bool:
    """The item reads the same in the flat form a,b,c: a number, a bool, or a text without a comma that stands for itself."""
    if isinstance(item, str):
        return bool(item) and "," not in item and item == item.strip() == normalize_value(item)
    return isinstance(item, (int, float))


def _batch_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)) and all(map(_is_plain_item, value)):
        return normalize_value(value)
    return json.dumps(value)


def _split_as_unity(text: str) -> list[str]:
    """ValueParser.SplitArrayValues of the plugin: it knows brackets, but neither quotes nor escapes."""
    text = text.strip()
    if text in {"", "[]"}:
        return []
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1].strip()
    items, depth, start = [], 0, 0
    for i, char in enumerate(text):
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == "," and depth == 0:
            items.append(text[start:i].strip())
            start = i + 1
    return [*items, text[start:].strip()]


def _property_list(value: list | tuple) -> str:
    """A list for a property, in a form that Unity splits into the same elements. ValueError if there is none."""
    texts = []
    for item in value:
        if isinstance(item, (list, tuple)) and all(isinstance(x, (int, float)) for x in item):
            texts.append(json.dumps(item))  # a vector
        elif isinstance(item, (str, int, float, type(None))):
            texts.append(item if isinstance(item, str) else normalize_value(item))
        else:
            raise ValueError(f"Unity cannot read a list with the element {item!r} as the value of a property")
    flat = ",".join(texts)
    # Unity replaces a whole value such as red by a color. In brackets it does not.
    forms = [f"[{flat}]"] if len(value) == 1 and isinstance(value[0], str) else [flat, f"[{flat}]"]
    for form in forms:
        if _split_as_unity(form) == texts:
            return form
    raise ValueError("Unity cannot read this list as the value of a property: a text is empty, or it has a comma, a bracket without "
                     f"its pair, or a space at an edge: {value!r}")


def _batch_line(command: dict) -> str:
    """{"cmd": name, "args": {...}} as a line of the batch text. Every value is quoted, so spaces, quotes and line breaks stay in it."""
    cmd, args = command.get("cmd"), command.get("args") or {}
    if command.keys() - {"cmd", "args"} or not all(re.fullmatch(r"\w+", str(name or "")) for name in (cmd, *args)):
        raise ValueError(f"a batch command is {{'cmd': name, 'args': {{name: value}}}}, got {command!r}")
    if cmd == "set_component_property" and isinstance(args.get("value"), (list, tuple)):
        args = {**args, "value": _property_list(args["value"])}
    texts = {key: _batch_text(value).translate(_BATCH_ESCAPES) for key, value in args.items() if value is not None}
    return " ".join([cmd, *(f'{key}="{text}"' for key, text in texts.items())])


class UnityBatchAdapter(IBatchSystem):
    def __init__(self, send: SendFn) -> None:
        self._send = send

    async def execute_batch(self, commands: list[dict]) -> dict:
        # The interface promises one transaction: without atomic Unity goes on after a failed command.
        r = await self._send("execute_batch", {"commands": "\n".join(map(_batch_line, commands)), "atomic": "true"})
        return {"result": r}


class UnityVerifyAdapter(IVerifySystem):
    def __init__(self, send: SendFn) -> None:
        self._send = send

    async def validate_references(self) -> dict:
        return reference_report(json_object(await self._send("validate_references", {"path": "/"})))

    async def scan_scene(self) -> dict:
        return await self._send("scan_scene", {})

    async def verify_after_change(self) -> dict:
        status = (await self._send("compile_status", {})).partition("|")[0]
        state = {"idle": "idle", "idle-failed": "failed", "compiling": "compiling"}.get(status, "unavailable")
        references = await self.validate_references()
        return verification_report({
            "compilation": {"state": state},
            "references": {**references, "scope": "active_scene_visible_roots_depth_3_first_100_array_elements", "complete": True},
        })


class UnityTestingAdapter(ITestingSystem):
    def __init__(self, send: SendFn) -> None:
        self._send = send

    async def run_tests(self, filter: str = "", mode: str = "editor") -> dict:
        mode = "EditMode" if mode == "editor" else mode  # "editor" is the default of the interface
        request_id = uuid.uuid4().hex  # Unity refuses a run without one
        try:
            r = await self._send("run_tests", {"filter": filter, "mode": mode, "request_id": request_id})
        except OSError as lost:  # ConnectionError and TimeoutError too: the run may have started, answer as the run_tests tool does
            r = f"START-UNKNOWN|request_id={request_id}|reason={type(lost).__name__}"
        return {"result": r}

    async def get_test_run(self, run_id: str) -> dict:
        return await self._send("get_test_run", {"run_id": run_id})


class UnityAssetAdapter(IAssetManager):
    def __init__(self, send: SendFn) -> None:
        self._send = send

    async def list_assets(self, path: str, filter_pattern: str | None = None) -> list[dict]:
        args: dict[str, Any] = {"action": "find", "folder": path}
        if filter_pattern:
            args["name"] = filter_pattern
        r = await self._send("asset", args)
        return [r] if isinstance(r, dict) else r if isinstance(r, list) else [{"result": r}]

    async def get_asset_info(self, path: str) -> dict:
        return await self._send("asset", {"action": "get_info", "path": path})


# --- Module-level registry ---

_material: UnityMaterialAdapter | None = None
_animation: UnityAnimationAdapter | None = None
_vfx: UnityVFXAdapter | None = None
_timeline: UnityTimelineAdapter | None = None
_scene: UnitySceneAdapter | None = None
_property: UnityPropertyAdapter | None = None
_console: UnityConsoleAdapter | None = None
_viewport: UnityViewportAdapter | None = None
_compile: UnityCompileAdapter | None = None
_playmode: UnityPlayModeAdapter | None = None
_signal: UnitySignalAdapter | None = None
_node_ops: UnityNodeOpsAdapter | None = None
_filesystem: UnityFilesystemAdapter | None = None
_project_settings: UnityProjectSettingsAdapter | None = None
_editor_ops: UnityEditorOpsAdapter | None = None
_transform: UnityTransformAdapter | None = None
_asset: UnityAssetAdapter | None = None
_batch: UnityBatchAdapter | None = None
_verify: UnityVerifyAdapter | None = None
_testing: UnityTestingAdapter | None = None


def register(send: SendFn) -> None:
    global _material, _animation, _vfx, _timeline
    global _scene, _property, _console, _viewport
    global _compile, _playmode, _signal, _node_ops
    global _filesystem, _project_settings, _editor_ops, _transform
    global _asset, _batch, _verify, _testing
    _material = UnityMaterialAdapter(send)
    _animation = UnityAnimationAdapter(send)
    _vfx = UnityVFXAdapter(send)
    _timeline = UnityTimelineAdapter(send)
    _scene = UnitySceneAdapter(send)
    _property = UnityPropertyAdapter(send)
    _console = UnityConsoleAdapter(send)
    _viewport = UnityViewportAdapter(send)
    _compile = UnityCompileAdapter(send)
    _playmode = UnityPlayModeAdapter(send)
    _signal = UnitySignalAdapter(send)
    _node_ops = UnityNodeOpsAdapter(send)
    _filesystem = UnityFilesystemAdapter(send)
    _project_settings = UnityProjectSettingsAdapter(send)
    _editor_ops = UnityEditorOpsAdapter(send)
    _transform = UnityTransformAdapter(send)
    _asset = UnityAssetAdapter(send)
    _batch = UnityBatchAdapter(send)
    _verify = UnityVerifyAdapter(send)
    _testing = UnityTestingAdapter(send)


def get_material_system() -> UnityMaterialAdapter | None:
    return _material


def get_animation_system() -> UnityAnimationAdapter | None:
    return _animation


def get_vfx_system() -> UnityVFXAdapter | None:
    return _vfx


def get_timeline_system() -> UnityTimelineAdapter | None:
    return _timeline


def get_scene_graph() -> UnitySceneAdapter | None:
    return _scene


def get_property_system() -> UnityPropertyAdapter | None:
    return _property


def get_console_log() -> UnityConsoleAdapter | None:
    return _console


def get_viewport_capture() -> UnityViewportAdapter | None:
    return _viewport


def get_compile_system() -> UnityCompileAdapter | None:
    return _compile


def get_play_mode() -> UnityPlayModeAdapter | None:
    return _playmode


def get_signal_system() -> UnitySignalAdapter | None:
    return _signal


def get_node_ops() -> UnityNodeOpsAdapter | None:
    return _node_ops


def get_filesystem() -> UnityFilesystemAdapter | None:
    return _filesystem


def get_project_settings() -> UnityProjectSettingsAdapter | None:
    return _project_settings


def get_editor_ops() -> UnityEditorOpsAdapter | None:
    return _editor_ops


def get_transform_system() -> UnityTransformAdapter | None:
    return _transform


def get_asset_manager() -> UnityAssetAdapter | None:
    return _asset


def get_batch_system() -> UnityBatchAdapter | None:
    return _batch


def get_verify_system() -> UnityVerifyAdapter | None:
    return _verify


def get_testing_system() -> UnityTestingAdapter | None:
    return _testing
