"""Unity's tool registration defaults on the native Biome FastMCP server."""

from biome_mcp.mcp.compose import CompactMCP


class UnityMCP(CompactMCP):
    def tool(self, name_or_fn=None, *, output_schema=None, **kwargs):
        """Keep Unity tool results in compact text or MCP media content blocks."""
        return super().tool(name_or_fn, output_schema=output_schema, **kwargs)
