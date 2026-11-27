"""Unity adapters for biome-editor-core ABCs.

Each adapter translates ABC method calls → bridge.send('tool', args) → parse response.
No imports from unity_mcp.tools — just the send callable.
Requires: pip install unity-biome-mcp[core]
"""
from collections.abc import Callable, Coroutine
from typing import Any

try:
    from biome_editor import (
        IAnimationSystem,
        IMaterialSystem,
        ITimelineSystem,
        IVFXSystem,
        MaterialPropertyInfo,
        MaterialPropertyType,
    )
except ImportError:  # noqa: B024
    from abc import ABC  # type: ignore[assignment]
    from dataclasses import dataclass as _dc
    from enum import StrEnum

    IMaterialSystem = ABC  # type: ignore[misc,assignment]
    IAnimationSystem = ABC  # type: ignore[misc,assignment]
    IVFXSystem = ABC  # type: ignore[misc,assignment]
    ITimelineSystem = ABC  # type: ignore[misc,assignment]

    class MaterialPropertyType(StrEnum):  # type: ignore[no-redef]
        COLOR = "color"
        FLOAT = "float"
        TEXTURE = "texture"
        VECTOR = "vector"
        BOOL = "bool"
        INT = "int"

    @_dc(frozen=True)
    class MaterialPropertyInfo:  # type: ignore[no-redef]
        name: str
        type: MaterialPropertyType
        value: Any = None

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


# --- Module-level registry ---

_material: UnityMaterialAdapter | None = None
_animation: UnityAnimationAdapter | None = None
_vfx: UnityVFXAdapter | None = None
_timeline: UnityTimelineAdapter | None = None


def register(send: SendFn) -> None:
    global _material, _animation, _vfx, _timeline
    _material = UnityMaterialAdapter(send)
    _animation = UnityAnimationAdapter(send)
    _vfx = UnityVFXAdapter(send)
    _timeline = UnityTimelineAdapter(send)


def get_material_system() -> UnityMaterialAdapter | None:
    return _material


def get_animation_system() -> UnityAnimationAdapter | None:
    return _animation


def get_vfx_system() -> UnityVFXAdapter | None:
    return _vfx


def get_timeline_system() -> UnityTimelineAdapter | None:
    return _timeline
