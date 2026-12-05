---
hide:
  - toc
---

# Choose an MCP Client

Complete the [prerequisites](../getting-started/index.md#prerequisites) and
[Unity package installation](../getting-started/index.md#1-install-the-unity-package),
choose the matching client setup below, then return to
[first-connection verification](../getting-started/index.md#3-verify-the-first-connection).

| Client | Primary configuration | In-Unity Chat |
|---|---|---|
| [Claude Code](claude-code.md) | Project `.mcp.json` | Claude backend |
| [Claude Desktop](claude-desktop.md) | Wizard clipboard or global CLI | Not used |
| [Codex](codex.md) | Project `.codex/config.toml` | Codex backend |
| [Cursor](cursor.md) | Project `.cursor/mcp.json` | Not used |
| [Windsurf](windsurf.md) | Global legacy Cascade `mcp_config.json` | Not used |
| [VS Code](vscode.md) | Project `.vscode/mcp.json` | Not used |
| [Kimi](kimi.md) | Global CLI | Kimi backend |
| [OpenCode](opencode.md) | Global CLI | OpenCode backend |
| [Junie](junie.md) | Project `.junie/mcp/mcp.json` | Not used |
| [Rider AI Assistant](rider.md) | Rider Settings UI | Not used |
| [Gemini](gemini.md) | Deprecated | Not supported |

Project-local configuration stays with one Unity project. For global
configuration, use the canonical
[Python CLI command](../getting-started/index.md#python-cli-global-configuration)
with the client key from the matching guide.

Do not copy configuration between clients: Codex uses TOML, VS Code uses a
`servers` object, OpenCode uses its own local-server shape, and the supported
JSON clients use `mcpServers`. Windsurf's generated project file is only a
compatibility artifact; use the global path documented in its guide for legacy
Cascade.

## CLI Performance

`uvx` resolves and creates a fresh environment on every call (~8 s cold start, good for one-off use).
For frequent CLI use, install once with `uv tool install` for a persistent binary (~1.4 s cold, ~0.1 s warm):

```bash
uv tool install git+https://github.com/german-krasnikov/unity-biome-mcp.git#subdirectory=server
```

After installation, `unity-biome-mcp` and the `ubiome` alias are available directly.

## Optional Project Guidance

After configuring Claude Code or Codex, install the bundled
[AI skills and agents](ai-skills.md) when you want project-local MCP workflows
and focused Unity subagents. This installation is separate from the MCP server
configuration above.
