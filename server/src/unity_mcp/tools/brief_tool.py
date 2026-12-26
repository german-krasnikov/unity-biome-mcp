"""T21: brief_build MCP tool — project context snapshot."""

from ._common import bind
from .generated.catalog_tools import brief_build, tools  # noqa: F401

_send = None
_args = None


async def _brief_build_body(
    kinds: str = "console,compile_errors,hierarchy",
    budget: int = 2000,
) -> str:
    if _send is None:
        return "[Project Brief]  hash=000000000000  tokens=0/0\n\n[Unity: disconnected]"

    from ..brief_builder import make_default_builder

    kind_list: list[str] | None = [k.strip() for k in kinds.split(",") if k.strip()] or None
    builder = make_default_builder(budget, _send)
    brief = await builder.build(kinds=kind_list)
    return brief.to_text()


def register(mcp, send, args) -> None:
    bind(globals(), send, args)
