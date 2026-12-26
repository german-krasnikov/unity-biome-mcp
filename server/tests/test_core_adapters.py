"""TDD tests for core ABC adapters (17 adapters covering all applicable biome-editor-core ABCs)."""
import inspect
import re
from typing import Any, get_type_hints

import pytest
import toolmeta_reader
from biome_editor.interfaces import CONSOLE_NO_ENTRIES, CONSOLE_NO_ENTRIES_SINCE, ISceneGraph
from biome_editor.reference_examples import check_reference_example
from pydantic import TypeAdapter, ValidationError

from unity_mcp.adapters import core_adapters
from unity_mcp.adapters.core_adapters import (
    UnityAnimationAdapter,
    UnityAssetAdapter,
    UnityBatchAdapter,
    UnityCompileAdapter,
    UnityConsoleAdapter,
    UnityEditorOpsAdapter,
    UnityFilesystemAdapter,
    UnityMaterialAdapter,
    UnityNodeOpsAdapter,
    UnityPlayModeAdapter,
    UnityProjectSettingsAdapter,
    UnityPropertyAdapter,
    UnitySceneAdapter,
    UnitySignalAdapter,
    UnityTestingAdapter,
    UnityTimelineAdapter,
    UnityTransformAdapter,
    UnityVerifyAdapter,
    UnityVFXAdapter,
    UnityViewportAdapter,
)
from unity_mcp.inference import PRIMITIVES
from unity_mcp.middleware_pipeline import _strip_flags
from unity_mcp.tool_names import editor_payload
from unity_mcp.tools.generated import catalog_tools
from unity_mcp.tools.generated.catalog_actions import TOOL_ACTIONS
from unity_mcp.tools.generated.catalog_params import PARAM_DESCRIPTIONS
from unity_mcp.tools.testing_parse import unknown_start


def test_scene_adapter_inherits_shared_contract():
    assert issubclass(UnitySceneAdapter, ISceneGraph)


class FakeSend:
    """Records calls and returns canned responses."""

    def __init__(self, responses: dict[str, str] | None = None):
        self.calls: list[tuple[str, dict]] = []
        self._responses = responses or {}

    async def __call__(self, cmd: str, args: dict) -> str:
        self.calls.append((cmd, dict(args)))
        return self._responses.get(cmd, "ok")


async def test_verify_adapter_returns_reference_report():
    send = FakeSend({"validate_references": '{"missing_refs":0,"errors":0,"details":"0 ERROR, 1 OK"}'})
    report = await UnityVerifyAdapter(send).validate_references()

    assert send.calls == [("validate_references", {"path": "/"})]
    check_reference_example("live_target", report)
    assert report["details"] == "0 ERROR, 1 OK"


async def test_verify_adapter_rejects_noncanonical_report():
    send = FakeSend({"validate_references": '{"missing_refs":2,"errors":1}'})
    with pytest.raises(ValueError):
        await UnityVerifyAdapter(send).validate_references()


# --- IMaterialSystem ---


class TestUnityMaterialAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({
            "material": "StandardMaterial3D created at res://mat.tres",
        })

    @pytest.fixture
    def adapter(self, send):
        return UnityMaterialAdapter(send)

    async def test_create_material(self, adapter, send):
        result = await adapter.create_material("res://mat.tres", "Standard")
        assert send.calls[-1] == ("material", {"action": "create", "path": "res://mat.tres", "shader": "Standard"})
        assert "result" in result

    async def test_create_material_default_shader(self, adapter, send):
        await adapter.create_material("res://mat.tres")
        assert send.calls[-1][1]["shader"] is None

    async def test_get_material_by_path(self, adapter, send):
        await adapter.get_material(path="res://mat.tres")
        assert send.calls[-1] == ("material", {"action": "get", "path": "res://mat.tres", "object_path": None, "slot": 0})

    async def test_get_material_by_object(self, adapter, send):
        await adapter.get_material(object_path="/Cube")
        assert send.calls[-1][1]["object_path"] == "/Cube"

    async def test_set_material_property(self, adapter, send):
        await adapter.set_material_property("res://mat.tres", "albedo_color", "1,0,0,1")
        args = send.calls[-1][1]
        assert args == {"action": "set", "path": "res://mat.tres", "prop": "albedo_color", "value": "1,0,0,1"}

    async def test_assign_material(self, adapter, send):
        await adapter.assign_material("/Cube", "res://mat.tres", slot=1)
        args = send.calls[-1][1]
        assert args == {"action": "copy", "source": "res://mat.tres", "targets": "/Cube", "slot": 1}

    async def test_list_material_properties(self, adapter, send):
        send._responses["material"] = "albedo_color: Color\nmetallic: Float\nroughness: Float"
        props = await adapter.list_material_properties("res://mat.tres")
        assert len(props) == 3
        assert props[0].name == "albedo_color"

    async def test_list_material_properties_empty(self, adapter, send):
        send._responses["material"] = "(no properties)"
        props = await adapter.list_material_properties("res://mat.tres")
        assert props == []


# --- IAnimationSystem ---


class TestUnityAnimationAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"animation": "Idle\nRun\nJump", "animator": "ok"})

    @pytest.fixture
    def adapter(self, send):
        return UnityAnimationAdapter(send)

    async def test_list_animations(self, adapter, send):
        result = await adapter.list_animations("/Player")
        assert send.calls[-1][0] == "animation"
        assert send.calls[-1][1]["action"] == "get"
        assert result == ["Idle", "Run", "Jump"]

    async def test_list_animations_empty(self, adapter, send):
        send._responses["animation"] = ""
        result = await adapter.list_animations("/Player")
        assert result == []

    async def test_get_animation(self, adapter, send):
        send._responses["animation"] = "clip: Idle\nlength: 1.5\nloop: true"
        result = await adapter.get_animation("/Player", "Idle")
        assert send.calls[-1][1]["clip"] == "Idle"
        assert "result" in result

    async def test_play_animation(self, adapter, send):
        result = await adapter.play_animation("/Player", "Run", speed=2.0)
        args = send.calls[-1][1]
        assert send.calls[-1][0] == "animation"
        assert args["action"] == "preview"
        assert args["clip"] == "Run"
        assert "result" in result

    async def test_stop_animation(self, adapter, send):
        await adapter.stop_animation("/Player")
        assert send.calls[-1][0] == "animation"
        assert send.calls[-1][1]["action"] == "preview"

    async def test_set_animation_property(self, adapter, send):
        await adapter.set_animation_property("/Player", "Idle", "localPosition.x", "0,1,0")
        args = send.calls[-1][1]
        assert args["action"] == "edit"
        assert args["clip"] == "Idle"
        assert args["property"] == "localPosition.x"


# --- IVFXSystem ---


class TestUnityVFXAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"particle": "emission.rateOverTime: 50\nmain.startLifetime: 2"})

    @pytest.fixture
    def adapter(self, send):
        return UnityVFXAdapter(send)

    async def test_get_particle_system(self, adapter, send):
        result = await adapter.get_particle_system("/Sparks")
        assert send.calls[-1] == ("particle", {"action": "get", "path": "/Sparks"})
        assert "result" in result

    async def test_set_particle_property(self, adapter, send):
        await adapter.set_particle_property("/Sparks", "rateOverTime", "100")
        args = send.calls[-1][1]
        assert args["action"] == "set"
        assert args["prop"] == "rateOverTime"
        assert args["module"] == "main"

    async def test_play_particles(self, adapter, send):
        await adapter.play_particles("/Sparks")
        assert send.calls[-1] == ("particle", {"action": "play", "path": "/Sparks"})

    async def test_stop_particles(self, adapter, send):
        await adapter.stop_particles("/Sparks")
        assert send.calls[-1] == ("particle", {"action": "stop", "path": "/Sparks"})


# --- ITimelineSystem ---


class TestUnityTimelineAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({
            "timeline": "Track 0: AnimationTrack (binding: /Player)\nTrack 1: ActivationTrack",
            "animation": "ok",
        })

    @pytest.fixture
    def adapter(self, send):
        return UnityTimelineAdapter(send)

    async def test_list_tracks(self, adapter, send):
        result = await adapter.list_tracks("/Director")
        assert send.calls[-1][0] == "timeline"
        assert send.calls[-1][1]["action"] == "get"
        assert isinstance(result, list)

    async def test_add_track(self, adapter, send):
        await adapter.add_track("/Director", "AnimationTrack", "/Player")
        args = send.calls[-1][1]
        assert args == {"action": "add_track", "path": "/Director", "track_type": "AnimationTrack", "binding": "/Player"}

    async def test_set_keyframe(self, adapter, send):
        await adapter.set_keyframe("/Director", "Track0", 0.5, "1,2,3")
        args = send.calls[-1][1]
        assert args["action"] == "add_key"
        assert args["time"] == 0.5

    async def test_get_keyframes(self, adapter, send):
        send._responses["timeline"] = "key@0.0: 0\nkey@1.0: 1"
        result = await adapter.get_keyframes("/Director", "Track0")
        assert isinstance(result, list)

    async def test_remove_track(self, adapter, send):
        await adapter.remove_track("/Director", "Track0")
        args = send.calls[-1][1]
        assert args["action"] == "remove_track"

    async def test_play_timeline(self, adapter, send):
        await adapter.play_timeline("/Director", from_time=1.5)
        args = send.calls[-1][1]
        assert args["action"] == "preview"
        assert args["time"] == 1.5

    async def test_stop_timeline(self, adapter, send):
        with pytest.raises(NotImplementedError, match="not supported"):
            await adapter.stop_timeline("/Director")


# --- ISceneGraph ---


class TestUnitySceneAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"get_scene_tree": "Root\n  Child", "scene": "ok", "find_nodes": "/Cube", "create_node": "created", "delete_node": "deleted"})

    @pytest.fixture
    def adapter(self, send):
        return UnitySceneAdapter(send)

    async def test_get_tree(self, adapter, send):
        await adapter.get_tree(depth=3)
        assert send.calls[-1] == ("get_scene_tree", {"depth": 3})

    async def test_find_nodes(self, adapter, send):
        await adapter.find_nodes("Cube*")
        assert send.calls[-1] == ("find_nodes", {"pattern": "Cube*"})

    @pytest.mark.parametrize("node_type,sent", [
        ("Cube", {"primitive": "Cube"}), ("GameObject", {}),
    ])
    async def test_create_node(self, adapter, send, node_type, sent):
        await adapter.create_node(node_type, "MyNode", "/Root")
        assert send.calls == [("create_node", {"name": "MyNode", "parent": "/Root", **sent})]

    # The second answer has lines of the middleware before it.
    @pytest.mark.parametrize("node_type,schema", [
        ("Light", "Schema: Light\n  m_Type: Enum"), ("UnityEngine.UI.Image", "[WARN: x]\nSchema: Image\n  m_Color: Color"),
    ])
    async def test_create_node_with_a_component(self, adapter, send, node_type, schema):
        send._responses["get_schema"] = schema
        await adapter.create_node(node_type, "MyNode", "/Root")
        assert send.calls == [
            ("get_schema", {"type": node_type}), ("create_node", {"name": "MyNode", "parent": "/Root", "components": node_type})]

    @pytest.mark.parametrize("node_type,schema", [
        ("NoSuchType", "Type not found: NoSuchType"), ("Collider", "Cannot instantiate: Collider"),
        ("Material", "Cannot instantiate: Material (not a Component)"), ("Schema:", "Type not found: Schema:"),
    ])
    async def test_create_node_refuses_an_unknown_type_before_it_creates(self, adapter, send, node_type, schema):
        send._responses["get_schema"] = schema
        with pytest.raises(ValueError, match=re.escape(schema)):
            await adapter.create_node(node_type, "MyNode", "/Root")
        assert send.calls == [("get_schema", {"type": node_type})]

    @pytest.mark.parametrize("node_type", ["", " ", "Light,Rigidbody", "x\nSchema: y"])
    async def test_create_node_takes_one_type(self, adapter, send, node_type):
        with pytest.raises(ValueError, match="one type"):
            await adapter.create_node(node_type, "MyNode", "/Root")
        assert send.calls == []

    def test_primitives_are_those_of_the_catalog(self):
        assert PARAM_DESCRIPTIONS["create_node"]["primitive"].endswith(": " + "|".join(PRIMITIVES))

    async def test_delete_node(self, adapter, send):
        await adapter.delete_node("/MyCube")
        assert send.calls[-1] == ("delete_node", {"path": "/MyCube"})

    async def test_open_scene(self, adapter, send):
        await adapter.open_scene("Assets/Scenes/Main.unity")
        assert send.calls[-1] == ("scene", {"action": "open", "path": "Assets/Scenes/Main.unity"})

    async def test_save_scene(self, adapter, send):
        await adapter.save_scene()
        assert send.calls[-1] == ("scene", {"action": "save", "path": ""})


# --- IPropertySystem ---


class TestUnityPropertyAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"inspect": "--- /Player ---\nHealth: 100", "set_component_property": "ok"})

    @pytest.fixture
    def adapter(self, send):
        return UnityPropertyAdapter(send)

    async def test_get_properties(self, adapter, send):
        result = await adapter.get_properties("/Player")
        assert send.calls == [("inspect", {"paths": "/Player"})]
        assert result == {"result": "--- /Player ---\nHealth: 100"}

    @pytest.mark.parametrize("read", [lambda send: UnityPropertyAdapter(send).get_properties, lambda send: UnityNodeOpsAdapter(send).describe])
    async def test_a_path_with_a_comma_is_not_read_as_two(self, send, read):
        with pytest.raises(ValueError, match="comma"):
            await read(send)("/Enemy, big")
        assert send.calls == []

    async def test_set_property(self, adapter, send):
        await adapter.set_property("/Player", "health", 100)
        assert send.calls[-1] == ("set_component_property", {"path": "/Player", "prop": "health", "value": "100"})


# --- IConsoleLog ---


class TestUnityConsoleAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"get_console_logs": "log line 1\nlog line 2"})

    @pytest.fixture
    def adapter(self, send):
        return UnityConsoleAdapter(send)

    async def test_get_logs(self, adapter, send):
        result = await adapter.get_logs(count=10, level="error")
        assert send.calls[-1] == ("get_console_logs", {"count": 10, "level": "error"})
        assert len(result) == 1

    async def test_get_since_asks_for_the_time_after_the_mark(self, adapter, send, monkeypatch):
        now = 1000.0
        monkeypatch.setattr(core_adapters.time, "time", lambda: now)
        mark_id = await adapter.mark()
        assert send.calls == []
        now = 1002.5
        assert await adapter.get_since(mark_id) == [{"raw": "log line 1\nlog line 2"}]
        assert send.calls == [("get_console_logs", {"since": 3.0, "_no_distill": True})]  # half a second more, for the way to Unity

    async def test_get_since_takes_the_mark_of_the_mark_console_tool(self, adapter, send, monkeypatch):
        monkeypatch.setattr(core_adapters.time, "time", lambda: 1002.5)
        await adapter.get_since("mark:1000.0:e3:before build")
        assert send.calls == [("get_console_logs", {"since": 3.0, "_no_distill": True})]  # half a second more, for the way to Unity

    async def test_get_since_right_after_the_mark_still_limits_the_time(self, adapter, send, monkeypatch):
        monkeypatch.setattr(core_adapters.time, "time", lambda: 1000.0)
        await adapter.get_since("mark:1000.0")
        assert send.calls[-1][1]["since"] > 0  # Unity reads since=0 as "no limit"

    async def test_get_since_without_new_entries(self, adapter, send):
        send._responses["get_console_logs"] = CONSOLE_NO_ENTRIES
        assert await adapter.get_since(await adapter.mark()) == [{"raw": CONSOLE_NO_ENTRIES_SINCE}]

    @pytest.mark.parametrize("mark_id", ["mark_123", "mark:", "", "mark:nan", "mark:-inf", "mark:99999999999.0"])
    async def test_get_since_refuses_a_mark_it_cannot_use(self, adapter, send, mark_id):
        with pytest.raises(ValueError, match="mark"):
            await adapter.get_since(mark_id)
        assert send.calls == []


# --- IViewportCapture ---


class TestUnityViewportAdapter:
    @pytest.fixture
    def send(self):
        import base64
        return FakeSend({"screenshot": base64.b64encode(b"PNG_DATA").decode()})

    @pytest.fixture
    def adapter(self, send):
        return UnityViewportAdapter(send)

    async def test_screenshot(self, adapter, send):
        result = await adapter.screenshot(camera="scene")
        assert send.calls[-1] == ("screenshot", {"camera": "scene"})
        assert result == b"PNG_DATA"

    async def test_screenshot_game(self, adapter, send):
        result = await adapter.screenshot_game()
        assert send.calls[-1] == ("screenshot", {"camera": "game"})
        assert isinstance(result, bytes)


# --- ICompileSystem ---


class TestUnityCompileAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"get_compile_errors": "no errors", "recompile": "ok"})

    @pytest.fixture
    def adapter(self, send):
        return UnityCompileAdapter(send)

    async def test_get_errors(self, adapter, send):
        result = await adapter.get_errors()
        assert send.calls[-1] == ("get_compile_errors", {})
        assert len(result) == 1

    def test_is_compiling_default(self, adapter):
        assert adapter.is_compiling is False

    async def test_sync(self, adapter, send):
        await adapter.sync(timeout=30.0)
        assert send.calls[-1] == ("recompile", {"timeout": 30.0})


# --- IPlayMode ---


class TestUnityPlayModeAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"editor": "ok"})

    @pytest.fixture
    def adapter(self, send):
        return UnityPlayModeAdapter(send)

    async def test_enter(self, adapter, send):
        await adapter.enter()
        assert send.calls[-1] == ("editor", {"action": "play"})
        assert adapter.is_playing is True

    async def test_exit(self, adapter, send):
        await adapter.exit()
        assert send.calls[-1] == ("editor", {"action": "stop"})
        assert adapter.is_playing is False

    async def test_get_state(self, adapter, send):
        result = await adapter.get_state()
        assert send.calls[-1] == ("editor", {"action": "state"})
        assert result in ("stopped", "playing")


# --- ISignalSystem ---


class TestUnitySignalAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"list_events": "OnClick\nOnHover", "wire_event": "ok", "unwire_event": "ok", "get_unity_events": "Button->OnClick"})

    @pytest.fixture
    def adapter(self, send):
        return UnitySignalAdapter(send)

    async def test_list_signals(self, adapter, send):
        await adapter.list_signals("/Button")
        assert send.calls[-1] == ("list_events", {"path": "/Button"})

    async def test_connect_signal(self, adapter, send):
        await adapter.connect_signal("/Button", "OnClick", "/Handler", "HandleClick")
        assert send.calls[-1] == ("wire_event", {"source": "/Button", "event": "OnClick", "target": "/Handler", "method": "HandleClick"})

    async def test_disconnect_signal(self, adapter, send):
        await adapter.disconnect_signal("/Button", "OnClick", "/Handler", "HandleClick")
        assert send.calls[-1] == ("unwire_event", {"source": "/Button", "event": "OnClick", "target": "/Handler", "method": "HandleClick"})

    async def test_get_connections(self, adapter, send):
        await adapter.get_connections("/Button", "OnClick")
        assert send.calls[-1] == ("get_unity_events", {"path": "/Button", "event": "OnClick"})


# --- INodeOps ---


class TestUnityNodeOpsAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"rename_node": "ok", "reparent_node": "ok", "inspect": "--- /Cube ---\nname: Cube\nactive: true"})

    @pytest.fixture
    def adapter(self, send):
        return UnityNodeOpsAdapter(send)

    async def test_rename(self, adapter, send):
        await adapter.rename("/OldName", "NewName")
        assert send.calls[-1] == ("rename_node", {"path": "/OldName", "name": "NewName"})

    async def test_reparent(self, adapter, send):
        await adapter.reparent("/Child", "/NewParent")
        assert send.calls[-1] == ("reparent_node", {"path": "/Child", "parent": "/NewParent"})

    async def test_duplicate_raises(self, adapter):
        with pytest.raises(NotImplementedError):
            await adapter.duplicate("/Obj")

    async def test_describe(self, adapter, send):
        result = await adapter.describe("/Cube")
        assert send.calls == [("inspect", {"paths": "/Cube"})]
        assert result == {"result": "--- /Cube ---\nname: Cube\nactive: true"}

    async def test_call_method_raises(self, adapter):
        with pytest.raises(NotImplementedError):
            await adapter.call_method("/Obj", "DoSomething")


# --- IFilesystem ---


class TestUnityFilesystemAdapter:
    @pytest.fixture
    def adapter(self):
        return UnityFilesystemAdapter(FakeSend())

    async def test_read_file_raises(self, adapter):
        with pytest.raises(NotImplementedError):
            await adapter.read_file("Assets/test.txt")

    async def test_write_file_raises(self, adapter):
        with pytest.raises(NotImplementedError):
            await adapter.write_file("Assets/test.txt", "content")


# --- IProjectSettings ---


class TestUnityProjectSettingsAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"project_settings": "1920"})

    @pytest.fixture
    def adapter(self, send):
        return UnityProjectSettingsAdapter(send)

    async def test_get_setting(self, adapter, send):
        result = await adapter.get_setting("screenWidth")
        assert send.calls[-1] == ("project_settings", {"action": "get", "key": "screenWidth"})
        assert result == "1920"

    async def test_set_setting(self, adapter, send):
        await adapter.set_setting("screenWidth", "2560")
        assert send.calls[-1] == ("project_settings", {"action": "set", "key": "screenWidth", "value": "2560"})


# --- IEditorOps ---


class TestUnityEditorOpsAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"undo": "ok", "get_selection": "/Cube\n/Sphere", "editor": "selected:/Cube", "get_schema": "Schema: Rigidbody\n  m_Mass: Float"})

    @pytest.fixture
    def adapter(self, send):
        return UnityEditorOpsAdapter(send)

    async def test_undo(self, adapter, send):
        await adapter.undo()
        assert send.calls[-1] == ("undo", {})

    async def test_get_selection(self, adapter, send):
        result = await adapter.get_selection()
        assert send.calls[-1] == ("get_selection", {})
        assert result == ["/Cube", "/Sphere"]

    async def test_select_node(self, adapter, send):
        result = await adapter.select_node("/Cube")
        assert send.calls == [("editor", {"action": "select", "path": "/Cube"})]
        assert result == {"result": "selected:/Cube"}

    async def test_describe_class(self, adapter, send):
        result = await adapter.describe_class("Rigidbody")
        assert send.calls == [("get_schema", {"type": "Rigidbody"})]
        assert result == {"result": "Schema: Rigidbody\n  m_Mass: Float"}


# --- ITransformSystem ---


class TestUnityTransformAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"set_component_property": "ok", "get_spatial_context": "nearby: Sphere"})

    @pytest.fixture
    def adapter(self, send):
        return UnityTransformAdapter(send)

    async def test_set_transform_position(self, adapter, send):
        await adapter.set_transform("/Cube", position=[1.0, 2.0, 3.0])
        assert send.calls[-1][0] == "set_component_property"
        assert send.calls[-1][1]["prop"] == "localPosition"
        assert send.calls[-1][1]["value"] == "1.0,2.0,3.0"

    async def test_set_transform_rotation(self, adapter, send):
        await adapter.set_transform("/Cube", rotation=[0.0, 90.0, 0.0])
        assert send.calls[-1][1]["prop"] == "localEulerAngles"

    async def test_set_transform_scale(self, adapter, send):
        await adapter.set_transform("/Cube", scale=[2.0, 2.0, 2.0])
        assert send.calls[-1][1]["prop"] == "localScale"

    async def test_get_spatial_context(self, adapter, send):
        await adapter.get_spatial_context("/Cube")
        assert send.calls[-1] == ("get_spatial_context", {"path": "/Cube"})


# --- Registry ---


_ALL_ADAPTER_GLOBALS = [
    "_material", "_animation", "_vfx", "_timeline",
    "_scene", "_property", "_console", "_viewport",
    "_compile", "_playmode", "_signal", "_node_ops",
    "_filesystem", "_project_settings", "_editor_ops", "_transform",
]

_ALL_GETTERS = [
    "get_material_system", "get_animation_system", "get_vfx_system", "get_timeline_system",
    "get_scene_graph", "get_property_system", "get_console_log", "get_viewport_capture",
    "get_compile_system", "get_play_mode", "get_signal_system", "get_node_ops",
    "get_filesystem", "get_project_settings", "get_editor_ops", "get_transform_system",
]


class TestAdapterRegistry:
    def test_register_sets_all_16_adapters(self, monkeypatch):
        for name in _ALL_ADAPTER_GLOBALS:
            monkeypatch.setattr(core_adapters, name, None)
        core_adapters.register(FakeSend())
        for getter_name in _ALL_GETTERS:
            getter = getattr(core_adapters, getter_name)
            assert getter() is not None, f"{getter_name}() returned None after register()"

    def test_unregistered_returns_none(self, monkeypatch):
        for name in _ALL_ADAPTER_GLOBALS:
            monkeypatch.setattr(core_adapters, name, None)
        for getter_name in _ALL_GETTERS:
            getter = getattr(core_adapters, getter_name)
            assert getter() is None, f"{getter_name}() should be None before register()"

    async def test_registered_send_is_called(self, monkeypatch):
        for name in _ALL_ADAPTER_GLOBALS:
            monkeypatch.setattr(core_adapters, name, None)
        send = FakeSend({"material": "ok"})
        core_adapters.register(send)
        adapter = core_adapters.get_material_system()
        await adapter.create_material("Assets/M.mat")
        assert send.calls[0][0] == "material"


# --- IAssetManager ---


class TestUnityAssetAdapter:
    @pytest.fixture
    def send(self):
        return FakeSend({"asset": "found"})

    @pytest.fixture
    def adapter(self, send):
        return UnityAssetAdapter(send)

    async def test_list_assets(self, adapter, send):
        await adapter.list_assets("Assets/Materials")
        assert send.calls[0] == ("asset", {"action": "find", "folder": "Assets/Materials"})

    async def test_list_assets_with_filter(self, adapter, send):
        await adapter.list_assets("Assets/", filter_pattern="*.mat")
        assert send.calls[0] == ("asset", {"action": "find", "folder": "Assets/", "name": "*.mat"})

    async def test_get_asset_info(self, adapter, send):
        await adapter.get_asset_info("Assets/M.mat")
        assert send.calls[0] == ("asset", {"action": "get_info", "path": "Assets/M.mat"})

    async def test_accessor(self):
        core_adapters.register(FakeSend())
        a = core_adapters.get_asset_manager()
        assert isinstance(a, UnityAssetAdapter)


# --- IBatchSystem ---


class TestUnityBatchAdapter:
    async def _sent(self, commands):
        send = FakeSend({"execute_batch": "[0] ok:\nok:1"})
        assert await UnityBatchAdapter(send).execute_batch(commands) == {"result": "[0] ok:\nok:1"}
        [(command, args)] = send.calls
        assert command == "execute_batch"
        assert args["atomic"] == "true"  # the interface promises a single transaction
        return args["commands"]

    async def test_one_line_per_command(self):
        assert await self._sent([
            {"cmd": "create_node", "args": {"name": "Big Cube", "parent": None}},
            {"cmd": "undo"},
        ]) == 'create_node name="Big Cube"\nundo'

    async def test_values_as_batch_text(self):
        assert await self._sent([{"cmd": "x", "args": {"on": True, "n": 1.5, "text": 'a "b"\\\nпуть k=v'}}]) \
            == 'x on="true" n="1.5" text="a \\"b\\"\\\\\\nпуть k=v"'

    @pytest.mark.parametrize("value,text", [
        ([1, 2.5, 3], "1,2.5,3"), (("a", True), "a,true"), ([], ""),  # as normalize_value of set_component_property writes them
        (["/Big Cube", "b"], "/Big Cube,b"), (["1.5", "x"], "1.5,x"),
        # The flat form would read them as other values, or as another number of values.
        (["1", "0", "2"], '[\\"1\\", \\"0\\", \\"2\\"]'), (["Yes", "a"], '[\\"Yes\\", \\"a\\"]'), (["a,b", "c"], '[\\"a,b\\", \\"c\\"]'),
        ([" a", "b"], '[\\" a\\", \\"b\\"]'), ([""], '[\\"\\"]'), ([1, None], "[1, null]"),
        ([{"a": 1}], '[{\\"a\\": 1}]'), ([[1, 2], [3, 4]], "[[1, 2], [3, 4]]"),  # a structure stays JSON
        ("\x01\b\f\x0b\u2028\x85", "\x01\b\f\x0b\u2028\x85"),  # Unity knows no escape for them and takes them as they are
        ("\r\n\t", "\\r\\n\\t"),
    ])
    async def test_lists_and_control_characters(self, value, text):
        assert await self._sent([{"cmd": "x", "args": {"v": value}}]) == f'x v="{text}"'

    @pytest.mark.parametrize("value,text", [
        ([1, 2.5, 3], "1,2.5,3"), ([], ""), ([1, None], "1,null"), (["/Big Cube", "b"], "/Big Cube,b"),
        (["1", "0", "2"], "1,0,2"), (["Yes", "a"], "Yes,a"), (["f(a,b)", "c"], "f(a,b),c"), (["a", ""], "a,"), (["", ""], ","),
        (["red"], "[red]"), ([True], "true"), ([[1, 2], [3, 4]], "[[1, 2],[3, 4]]"),  # Unity reads a bare red as a color
    ])
    async def test_list_for_a_property_in_the_form_unity_splits(self, value, text):
        assert await self._sent([{"cmd": "set_component_property", "args": {"value": value}}]) == f'set_component_property value="{text}"'

    @pytest.mark.parametrize("value", [
        ["a,b", "c"], [" a", "b"], [""], ["a)", "b"], ["a(", "b"], [{"a": 1}], [["a"]],
    ])
    async def test_refuses_a_list_that_unity_would_read_as_another(self, value):
        send = FakeSend()
        with pytest.raises(ValueError, match="list"):
            await UnityBatchAdapter(send).execute_batch([{"cmd": "set_component_property", "args": {"value": value}}])
        assert send.calls == []

    @pytest.mark.parametrize("command", [
        {}, {"tool": "undo"}, {"cmd": "undo", "steps": 2}, {"cmd": "undo\ndelete_node"}, {"cmd": "undo\n"}, {"cmd": "#x"},
        {"cmd": "undo", "args": {"a\nb": 1}}, {"cmd": "undo", "args": {"a=1 b": 1}}, {"cmd": "undo", "args": {"": 1}},
    ])
    async def test_refuses_a_command_it_would_send_incomplete(self, command):
        send = FakeSend()
        with pytest.raises(ValueError, match="cmd"):
            await UnityBatchAdapter(send).execute_batch([command])
        assert send.calls == []


# --- ITestingSystem ---


class TestUnityTestingAdapter:
    @pytest.mark.parametrize("given,sent", [({}, "EditMode"), ({"mode": "editor"}, "EditMode"), ({"mode": "PlayMode"}, "PlayMode")])
    async def test_run_tests_names_the_mode_as_unity_does(self, given, sent):
        send = FakeSend({"run_tests": "tests-started|run_id=run-1"})
        assert await UnityTestingAdapter(send).run_tests("My.Test", **given) == {"result": "tests-started|run_id=run-1"}
        [(command, args)] = send.calls
        assert (command, args["mode"], args["filter"]) == ("run_tests", sent, "My.Test")

    @pytest.mark.parametrize("lost", [ConnectionError("gone"), TimeoutError()])
    async def test_a_lost_answer_names_the_request(self, lost):
        async def send(command, args):
            sent.append(args["request_id"])
            raise lost
        sent = []
        result = await UnityTestingAdapter(send).run_tests()
        assert result == {"result": unknown_start(sent[0], type(lost).__name__)}  # the answer of the run_tests tool

    async def test_a_refusal_stays_an_error(self):
        async def send(command, args):
            raise RuntimeError("mode must be EditMode or PlayMode")
        with pytest.raises(RuntimeError, match="EditMode"):
            await UnityTestingAdapter(send).run_tests(mode="x")

    async def test_every_run_has_its_own_request_id(self):
        send = FakeSend()
        await UnityTestingAdapter(send).run_tests()
        await UnityTestingAdapter(send).run_tests()
        first, second = (args["request_id"] for _, args in send.calls)
        assert first and second and first != second


@pytest.mark.asyncio
@pytest.mark.parametrize("case,errors", [("live_target", 0), ("deleted_target", 1)])
async def test_post_change_checks_references_and_compile_state(case, errors):
    from biome_editor.reference_examples import check_verification_example

    async def send(name, args):
        if name == "compile_status":
            return "idle|0.15"
        assert name == "validate_references" and args["path"] == "/"
        return {"missing_refs": errors, "errors": errors}

    report = await UnityVerifyAdapter(send).verify_after_change()
    check_verification_example(case, report, compile_state="idle", require_missing_refs=True)


# --- Every adapter call against the contract Unity registers ---

_SAMPLES = {"mark_id": "mark:1.0", str: "x", str | None: "x", int: 1, float: 1.0, Any: "x", list[float] | None: [1.0, 2.0, 3.0], list[dict]: [{"cmd": "ping"}], list[Any] | None: ["x"]}
_NO_CALL = {"UnityConsoleAdapter.mark"}  # answered in Python: a mark is the time it was made
_RESPONSES = {"validate_references": '{"missing_refs":0,"errors":0}', "screenshot": "", "get_schema": "Schema: x"}

# Calls Unity refuses today. Each needs a decision about the interface of the core; a fixed one must leave this table.
KNOWN_BROKEN_CALLS = {
    # recompile answers at once ("ok" or "blocked|reason=..."). The wait for its cycle, reload/sync.py, ends in a verdict: clean, compile
    # errors, blocked, wedged or unknown. sync() returns None and names TimeoutError only, so which verdict raises is not stated.
    "UnityCompileAdapter.sync": "recompile: not sent [], not read ['timeout']",
    # Unity wants a target (tags, quality, player, ...) and, for set, a prop in it. The interface does not say how one key names both,
    # and get answers with the whole target as text, never with one value.
    "UnityProjectSettingsAdapter.get_setting": "project_settings: not sent ['target'], not read ['key']",
    "UnityProjectSettingsAdapter.set_setting": "project_settings: not sent ['target'], not read ['key']",
    # The interface does not say what a pattern is: a glob for Godot, a substring for Unreal. Unity's name is a literal substring, so
    # "Cube*" sent as name would find nothing instead of failing.
    "UnitySceneAdapter.find_nodes": "find_nodes: not sent [], not read ['pattern']",
    # A UnityEvent is a field of a component, and the interface names only the object and the signal.
    "UnitySignalAdapter.connect_signal": "wire_event: not sent ['component', 'path'], not read ['source']",
    # The same, and unwire_event removes by index or clears the event: it cannot pick the listener by target and method.
    "UnitySignalAdapter.disconnect_signal": "unwire_event: not sent ['component', 'path'], not read ['method', 'source', 'target']",
    # get_unity_events counts the listeners of every event under the path, without their target and method. list_events has them for one component.
    "UnitySignalAdapter.get_connections": "get_unity_events: not sent [], not read ['event']",
    # list_events reads one event of one component. No command lists the events of an object that have no listener yet.
    "UnitySignalAdapter.list_signals": "list_events: not sent ['component', 'event'], not read []",
}


def _wrong_values(command: str, args: dict) -> list[str]:
    """Arguments whose value the catalog does not allow: an unknown action, or another type than the MCP tool takes."""
    wrong = {"action"} if args.get("action") not in TOOL_ACTIONS.get(command, (args.get("action"),)) else set()
    types = get_type_hints(getattr(catalog_tools, command, None) or (lambda: None))
    for name in types.keys() & args.keys():
        try:
            TypeAdapter(types[name]).validate_python(args[name])
        except ValidationError:
            wrong.add(name)
    return sorted(wrong)


def _broken(command: str, args: dict) -> str | None:
    if wrong := _wrong_values(command, args):
        return f"{command}: value not allowed {wrong}"
    wire, args = editor_payload(command, _strip_flags(args)[0])
    contract = toolmeta_reader.read_generated().get(wire)
    if contract is None:
        return f"{command}: Unity has no such command"
    missing, unread = contract["required"] - set(args), set(args) - contract["required"] - contract["optional"]
    return f"{command}: not sent {sorted(missing)}, not read {sorted(unread)}" if missing or unread else None


def test_wrong_values_are_found():
    assert _wrong_values("editor", {"action": "choose", "path": "/A"}) == ["action"]
    assert _wrong_values("execute_batch", {"commands": [{}], "atomic": "true"}) == ["commands"]
    assert _wrong_values("editor", {"action": "select", "path": "/A"}) == []


async def test_every_adapter_call_fits_the_command_unity_registers():
    broken, called, no_call = {}, 0, set()
    for adapter in vars(core_adapters).values():
        if not (inspect.isclass(adapter) and adapter.__module__ == core_adapters.__name__):
            continue
        for name, method in inspect.getmembers(adapter, inspect.iscoroutinefunction):
            send = FakeSend(_RESPONSES)
            params = list(inspect.signature(method).parameters.values())[1:]
            try:
                await method(adapter(send), *(_SAMPLES.get(param.name, _SAMPLES.get(param.annotation)) for param in params))
            except NotImplementedError:
                continue
            if not send.calls:
                no_call.add(f"{adapter.__name__}.{name}")
            called += len(send.calls)
            broken.update({f"{adapter.__name__}.{name}": why for call in send.calls if (why := _broken(*call))})
    assert called > 40
    assert no_call == _NO_CALL
    assert broken == KNOWN_BROKEN_CALLS
