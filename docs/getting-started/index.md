---
hide:
  - navigation
---

# Getting Started

This guide owns the common package installation and verification flow. Install
the Unity package, complete the matching [client guide](../install/index.md),
then return here for the appropriate first-connection check.

## Prerequisites

- Unity 6000.0 or later
- Git 2.14 or later available on `PATH`
- `uvx`, provided by [uv](https://docs.astral.sh/uv/getting-started/installation/)
- An MCP-compatible client, or a supported CLI for [MCP Chat](../chat/index.md)

The server package requires Python 3.14 or later, but `uvx` downloads and
manages it for the standard package flow. Install Python separately only for a
local source checkout, manual Python execution, or optional Codex skill
synchronization.

The plugin starts on port `9500` by default and automatically selects another available port when necessary. You do not need to reserve port `9500`.

## 1. Install the Unity Package

1. Open **Window > Package Manager**.
2. Select **+ > Add package from git URL**.
3. Enter:

   ```text
   https://github.com/german-krasnikov/unity-biome-mcp.git?path=unity-plugin
   ```

4. Wait for Unity to import the package and finish compiling.

If Package Manager reports that Git is missing or invalid, install or update
Git, confirm `git --version` works in a new terminal, restart Unity, and retry
the Git URL.

The package starts the Unity-side server and maintains these project-local client files:

| Client | File relative to the Unity project |
|---|---|
| Claude Code | `.mcp.json` |
| Cursor | `.cursor/mcp.json` |
| VS Code | `.vscode/mcp.json` |
| Windsurf compatibility artifact | `.windsurf/mcp.json` |
| Codex | `.codex/config.toml` |
| Junie | `.junie/mcp/mcp.json` |

Each generated entry is pinned to the installed package version. Unity refreshes
an entry only when its generated ownership marker is present; an unmarked or
hand-edited Unity Biome MCP entry is preserved and reported in the Console.

The JSON clients discover the active Unity port at server startup and do not
store `UNITY_MCP_PORT`. Codex TOML stores the current port explicitly. After
changing the MCP port, restart the MCP server; for Codex, also reopen the Unity
project so `.codex/config.toml` is regenerated, then restart Codex.

## 2. Choose a Configuration Flow

Open **MCP > Setup Wizard** to choose a backend and optionally install the
bundled [AI skills and agents](../install/ai-skills.md). The Wizard configures
clients; it does not test the connection.

Use the flow that matches your client:

### Project-local configuration

Claude Code, Cursor, VS Code, Codex, and Junie use the generated files listed
above. Restart or reload the client after Unity creates the file.

Windsurf is an exception. Legacy Cascade's documented primary configuration is
the global `~/.codeium/windsurf/mcp_config.json` (or the platform equivalent).
The generated `.windsurf/mcp.json` is retained as a compatibility artifact; do
not assume every Windsurf or Devin surface discovers it. Follow the
[Windsurf guide](../install/windsurf.md).

### Chat-start configuration

The in-Unity Chat relay creates temporary backend-specific MCP configuration when it starts a supported CLI. This is separate from configuring that CLI as an external MCP client. See [Using MCP Chat](../chat/index.md).

### Manual clipboard configuration

For a UPM installation, the Wizard can copy standard `mcpServers` JSON for clients without a generated project file, such as Claude Desktop. Paste it into that client's MCP configuration and restart the client.

Some clients use a different root key or file format. Do not paste the standard JSON into VS Code, Codex, or OpenCode; follow the matching [client guide](../install/index.md).

For a backend configured through its own settings UI, the Wizard shows the required location and copies the server command.

### Python CLI global configuration

Use the packaged CLI when you prefer a user-level configuration or when the client does not discover the project-local file:

```bash
uvx --from git+https://github.com/german-krasnikov/unity-biome-mcp.git#subdirectory=server \
  unity-biome-mcp configure --tool <client-key>
```

Valid keys include `claude-desktop`, `claude-code`, `cursor`, `windsurf`, `vscode`, `codex`, `kimi`, `junie`, and `opencode`. The CLI writes the client-specific global path and format, preserving other configured servers.

## 3. Verify the First Connection

### External MCP client

1. Keep the Unity project open and compile-clean, and exit Prefab Mode.
2. Restart or reload the external MCP client after configuration.
3. Ask the client:

   ```text
   Read the hierarchy of the loaded Unity scenes at depth 2 and summarize their root GameObjects.
   ```

The client calls `get_hierarchy(depth=2)` and reads the GameObject hierarchy of
the loaded scenes, including additive scenes, without changing them. To narrow
the result in a multi-scene setup, use `get_hierarchy(depth=2, scene="Main")`
with your scene name. This is the connection check. The Setup Wizard does not
perform one.

### In-Unity Chat

1. Install and sign in to a supported CLI.
2. Open **MCP > Chat** and select that backend.
3. Send:

   ```text
   Read the hierarchy of the loaded Unity scenes at depth 2 and summarize their root GameObjects.
   ```

A successful turn shows a hierarchy tool call and a summary in the transcript.
The Chat relay configures its own temporary MCP connection; it does not require
an external client configuration. Continue with [Using MCP Chat](../chat/index.md).

## Call Tools from a Terminal

Use the CLI for quick checks and scripts. Keep the Unity project open with the plugin running. The examples assume `unity-biome-mcp` is on your `PATH`; otherwise use the `uvx --from ...` form shown above.

```bash
unity-biome-mcp port                                  # print the active Unity port
unity-biome-mcp list --grep hierarchy                 # find tools by name or description
unity-biome-mcp describe get_hierarchy                # show one tool's parameters
unity-biome-mcp get_hierarchy --help                  # same parameters, plus an example
unity-biome-mcp call get_hierarchy depth=1 summary=true
unity-biome-mcp call get_hierarchy depth=2          # read loaded scenes
unity-biome-mcp call get_hierarchy depth=2 --dry-run # parse arguments without Unity
unity-biome-mcp uitk                                  # list every uitk_* tool
printf 'get_hierarchy depth=1\nget_compile_errors\n' | unity-biome-mcp batch --stdin
unity-biome-mcp shell                                 # interactive prompt with tab completion
unity-biome-mcp --port 9500 call get_compile_errors   # target a specific port
```

- Arguments are `key=value`. `true`, `false`, integers, and decimals are converted automatically.
- `call --follow 10s` repeats the call at an interval (clamped to 3–15 seconds) until the response reports `state=terminal`, for example a finished test run. `--max-polls N` limits the number of polls.
- `unity-biome-mcp help` prints the top-level usage, and `unity-biome-mcp help <command>` prints the usage for one command.
- `ubiome` is a short alias for `unity-biome-mcp` and accepts the same commands.
- `batch --stdin` reads the batch commands from standard input. `batch --file FILE` reads them from a file.
- `shell` starts an interactive prompt. Type `help` for commands and `exit`, or press Ctrl-D, to leave.
- An unknown tool name exits with code 2. When a close match exists, the error adds `Did you mean: <tool>`.
- A call with missing required arguments lists them, prints an example, and exits with code 3.
- A prefix that is also a tool name runs that tool. For example, `unity-biome-mcp scene` runs the `scene` tool. Use a longer prefix such as `uitk` to list a namespace.
- A call without a tool name exits with code 3.

If `call` fails with `Connect call failed`, no Unity editor is listening on that port. Check that the project is open, then compare with `unity-biome-mcp port`.

## Diagnose a Failure

Start in Unity:

1. Open **MCP > Status**.
2. Select **Diagnose**.
3. Review the Python, server, compile, and `uv` checks.

`LISTENING` means the Unity server is running without an external MCP client. `ONLINE` means a client is connected.

For a deeper terminal check, run:

```bash
uvx --from git+https://github.com/german-krasnikov/unity-biome-mcp.git#subdirectory=server \
  unity-biome-mcp doctor
```

The CLI checks Python, port and lock files, TCP connectivity, and Unity state. To remove stale port and lock files, rerun it with `--fix`.

### Tools are missing

1. Confirm that the client loaded the expected project or global config.
2. Restart the client completely.
3. Open **MCP > Settings > Tools** and confirm the required tools are enabled.
4. Reconnect the MCP client after changing tool visibility.

### Connection is refused

1. Keep Unity open on the intended project.
2. Wait for compilation to finish.
3. Run **MCP > Status > Diagnose**.
4. Run the terminal `doctor` command above.

### A custom port does not apply

Port changes are saved immediately but require an MCP server restart. See [Settings](../settings.md#ports).

## Maintenance

- Use **MCP > Settings > Updates** to check for and install a newer release.
- For UPM installs, use **MCP > Settings > Version Picker** to roll back or realign the plugin and generated server pin.
- To remove a global client entry, run the packaged CLI with `uninstall --tool <client-key>`.
- To remove the Unity package, use Package Manager.

## Next Steps

- [Run a PlayTest workflow](../features/playtest.md)
- [Configure Settings](../settings.md)
- [Use MCP Chat](../chat/index.md)
- [Choose the right tool](../features/tool-guide.md)
- [Browse the tool reference](../tools/index.md)
