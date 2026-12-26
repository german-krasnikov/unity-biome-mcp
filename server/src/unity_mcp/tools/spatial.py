"""Spatial / scene-analysis queries: layout, context, scan, raycast, colliders."""
from ._common import bind

# Wrappers the tool catalog (dsl/tools.biome) generates; server.py and the tests import them from here.
from .generated.catalog_tools import (  # noqa: F401
    analyze_lod_culling,
    autofit_collider,
    check_colliders,
    get_spatial_context,
    navmesh_query,
    region_clear,
    scan_scene,
    spatial_query,
    tools,
    validate_triggers,
)

_send = None
_args = None


def _validate_polygon(vertices: str | None) -> None:
    """Fast-fail validation for polygon CSV. Raises ToolError on bad input."""
    from fastmcp.exceptions import ToolError
    if not vertices:
        raise ToolError("vertices required for objects_in_polygon")
    pairs = vertices.split(";")
    if len(pairs) < 3:
        raise ToolError(f"polygon needs >=3 vertices, got {len(pairs)}")
    if len(pairs) > 256:
        raise ToolError(f"polygon max 256 vertices, got {len(pairs)}. Simplify contour.")
    for i, pair in enumerate(pairs):
        parts = pair.strip().split(",")
        if len(parts) != 2:
            raise ToolError(f"vertex {i}: expected 'x,z', got '{pair.strip()}'")
        try:
            x, z = float(parts[0]), float(parts[1])
        except ValueError:
            raise ToolError(f"vertex {i}: non-numeric '{pair.strip()}'") from None
        if abs(x) > 100_000 or abs(z) > 100_000:
            raise ToolError(f"vertex {i}: coordinates out of range (max 100000)")


async def _spatial_query_body(action: str, path: str | None = None, target: str | None = None,
                        distance: float | None = None, radius: float | None = None,
                        component: str | None = None, cell_size: float | None = None,
                        layer_mask: str | None = None,
                        center: str | None = None,
                        vertices: str | None = None,
                        region_id: str | None = None,
                        cap: int | None = None) -> str:
    if action == "objects_in_polygon":
        if vertices is None and not region_id:
            from fastmcp.exceptions import ToolError
            raise ToolError("vertices or region_id required for objects_in_polygon")
        if vertices is not None:
            _validate_polygon(vertices)
    return await _send("spatial_query", _args(
        action=action, path=path, target=target,
        distance=str(distance) if distance is not None else None,
        radius=str(radius) if radius is not None else None,
        component=component,
        cell_size=str(cell_size) if cell_size is not None else None,
        layer_mask=layer_mask,
        center=center,
        vertices=vertices,
        region_id=region_id,
        cap=str(cap) if cap is not None else None))


async def _region_clear_body(vertices: str, dry_run: bool = True,
                       filter: str | None = None, cap: int = 50) -> str:
    _validate_polygon(vertices)
    return await _send("region_clear", _args(
        vertices=vertices,
        dry_run="true" if dry_run else "false",
        filter=filter,
        cap=str(cap)))


async def _navmesh_query_body(action: str, center: str | None = None,
                        from_pos: str | None = None, to: str | None = None,
                        max_distance: float = 5.0, area_mask: int = -1,
                        agentRadius: float | None = None,
                        agentHeight: float | None = None,
                        agentClimb: float | None = None,
                        agentSlope: float | None = None) -> str:
    d: dict = {"action": action, "area_mask": str(area_mask)}
    if center: d["center"] = center
    if from_pos: d["from"] = from_pos
    if to: d["to"] = to
    if action == "sample": d["max_distance"] = str(max_distance)
    if agentRadius is not None: d["agentRadius"] = agentRadius
    if agentHeight is not None: d["agentHeight"] = agentHeight
    if agentClimb is not None: d["agentClimb"] = agentClimb
    if agentSlope is not None: d["agentSlope"] = agentSlope
    result = await _send("navmesh", _args(**d))
    if "Command not registered: navmesh" in result:
        return "NavMesh unavailable: AI Navigation package not installed in this project."
    return result


def register(mcp, send, args):
    bind(globals(), send, args)
