"""TDD tests for core ABC adapters (IMaterialSystem, IAnimationSystem, IVFXSystem, ITimelineSystem)."""
import pytest

from unity_mcp.adapters import core_adapters
from unity_mcp.adapters.core_adapters import (
    UnityAnimationAdapter,
    UnityMaterialAdapter,
    UnityTimelineAdapter,
    UnityVFXAdapter,
)


class FakeSend:
    """Records calls and returns canned responses."""

    def __init__(self, responses: dict[str, str] | None = None):
        self.calls: list[tuple[str, dict]] = []
        self._responses = responses or {}

    async def __call__(self, cmd: str, args: dict) -> str:
        self.calls.append((cmd, dict(args)))
        return self._responses.get(cmd, "ok")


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


# --- Registry ---


class TestAdapterRegistry:
    def test_register_sets_all_adapters(self, monkeypatch):
        monkeypatch.setattr(core_adapters, "_material", None)
        monkeypatch.setattr(core_adapters, "_animation", None)
        monkeypatch.setattr(core_adapters, "_vfx", None)
        monkeypatch.setattr(core_adapters, "_timeline", None)
        core_adapters.register(FakeSend())
        assert core_adapters.get_material_system() is not None
        assert core_adapters.get_animation_system() is not None
        assert core_adapters.get_vfx_system() is not None
        assert core_adapters.get_timeline_system() is not None

    def test_unregistered_returns_none(self, monkeypatch):
        monkeypatch.setattr(core_adapters, "_material", None)
        monkeypatch.setattr(core_adapters, "_animation", None)
        monkeypatch.setattr(core_adapters, "_vfx", None)
        monkeypatch.setattr(core_adapters, "_timeline", None)
        assert core_adapters.get_material_system() is None
        assert core_adapters.get_animation_system() is None
        assert core_adapters.get_vfx_system() is None
        assert core_adapters.get_timeline_system() is None

    async def test_registered_send_is_called(self, monkeypatch):
        monkeypatch.setattr(core_adapters, "_material", None)
        send = FakeSend({"material": "ok"})
        core_adapters.register(send)
        adapter = core_adapters.get_material_system()
        await adapter.create_material("Assets/M.mat")
        assert send.calls[0][0] == "material"
