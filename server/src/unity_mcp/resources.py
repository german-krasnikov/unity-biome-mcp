"""MCP Resources — live Unity context exposed as resource URIs."""
import asyncio
import time
from collections.abc import Callable  # noqa: TC003

from fastmcp.resources import FunctionResource
from pydantic import AnyUrl

from .console_levels import PROBLEM_LEVELS

_send = None
_mcp = None
_dynamic_uris: set[str] = set()
_cache_ts: float = 0.0
_refresh_lock: asyncio.Lock | None = None

_DISPATCH: dict[str, tuple[str, str]] = {
    "go":  ("inspect",           "path"),
    "cs":  ("asset",             "path"),
    "pfb": ("prefab",            "name"),
    "mat": ("material",          "name"),
    "so":  ("scriptable_object", "name"),
}


async def _safe_send(cmd: str, args: dict) -> str:
    try:
        return await _send(cmd, args)
    except Exception as e:
        return f"[disconnected: {e}]"


def _parse_search_context(data: str) -> list[str]:
    uris = []
    for line in data.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            type_prefix, path, _ = parts
            uris.append(f"biome://{type_prefix}/{path.lstrip('/')}")
    return uris[:200]


def _make_reader(type_prefix: str, name: str) -> Callable:
    cmd, arg_key = _DISPATCH[type_prefix]
    async def read() -> str:
        return await _safe_send(cmd, {arg_key: name})
    read.__name__ = f"biome_{type_prefix}_{name}"
    return read


async def refresh_dynamic() -> None:
    """Refresh dynamic biome:// resources from Unity's search_context command.

    search_context is implemented entirely by Chat.CLI's SearchContextProvider
    (mention indices built for the chat composer); Core has no fallback. When Chat.CLI is
    not loaded, Unity's command layer returns an `err:...` string (not a raised exception),
    which _parse_search_context finds no tab-separated triples in, so new_uris stays empty
    and this function registers zero dynamic resources. That is the intended degraded
    behavior for a Chat-absent install, not a bug — see PR-05 Finding 3.
    """
    global _dynamic_uris, _cache_ts
    if _mcp is None or _send is None:
        return
    if _refresh_lock.locked():
        return
    async with _refresh_lock:
        result = await _safe_send("search_context", {"query": "", "limit": 200})
        if result.startswith("[disconnected"):
            return
        readers = {}
        for uri in _parse_search_context(result):
            type_prefix, _, path = uri.removeprefix("biome://").partition("/")
            if type_prefix in _DISPATCH:
                # FastMCP stores canonical URIs. Keep the original Unity path for reads.
                readers[str(AnyUrl(uri))] = (type_prefix, path)

        new_uris = set(readers)
        for uri in _dynamic_uris - new_uris:
            _mcp.local_provider.remove_resource(uri)
        for uri in sorted(new_uris - _dynamic_uris):
            type_prefix, path = readers[uri]
            resource = FunctionResource.from_function(_make_reader(type_prefix, path), uri=uri, name=path)
            _mcp.add_resource(resource)
        _dynamic_uris = new_uris
        _cache_ts = time.monotonic()


async def scene_hierarchy() -> str:
    """Current scene hierarchy summary."""
    return await _safe_send("get_scene_tree", {"summary": "true"})


async def console_errors() -> str:
    """Recent console errors."""
    return await _safe_send("get_console_logs", {"count": 20, "level": PROBLEM_LEVELS})


async def editor_state() -> str:
    """Editor state: play mode, scene, selection."""
    return await _safe_send("editor", {"action": "state"})


async def tool_categories() -> str:
    """Available tool categories."""
    from .tools.gating import get_categories
    return "\n".join(f"{k}: {', '.join(sorted(v))}" for k, v in get_categories().items())


def register(mcp, send, args) -> None:
    global _send, _mcp, _refresh_lock
    _send = send
    _mcp = mcp
    if _refresh_lock is None:
        _refresh_lock = asyncio.Lock()
    mcp.resource("biome://scene/hierarchy")(scene_hierarchy)
    mcp.resource("biome://console/errors")(console_errors)
    mcp.resource("biome://editor/state")(editor_state)
    mcp.resource("biome://tools/categories")(tool_categories)
