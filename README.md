# Unity Biome MCP

**Let your AI edit Unity scenes and test them in Play Mode.**

Unity MCP server and CLI for Claude Code, Codex, Cursor, VS Code and other AI clients · Unity 6 or later · runs on your machine · free, MIT license

[![A Unity scene called Toyshop with a blue cube and a small grey house. Four requests build it, and Unity confirms each one: the new cube, its rotation, its color and the parts of the house.](docs/assets/film.svg)](docs/terminal/claude-code.md)

Illustration of four requests from a recorded Claude Code run. Retries are left out, and the spin script was already in the project. [See the requests, commands and replies](docs/terminal/claude-code.md).

[Quick start](#quick-start) · [Docs](https://german-krasnikov.github.io/unity-biome-mcp/) · [Play Unity browser games](https://german-krasnikov.github.io/biome-html/unity/) · [Changelog](CHANGELOG.md)

## Quick Start

You need Unity 6 (`6000.0` or later), Git 2.14+ and [uv](https://docs.astral.sh/uv/getting-started/installation/), which downloads the right Python for you. These steps use the `master` branch, which is newer than release v3.0.3.

**1. Add the package to Unity.** Open the Package Manager from the **Window** menu, choose **+ > Install package from git URL** and paste:

```text
https://github.com/german-krasnikov/unity-biome-mcp.git?path=unity-plugin#master
```

Wait until Unity finishes compiling. Keep the project open, and leave Prefab Mode if you are in it. If Unity says that Git is missing, install Git and restart Unity.

**2. Install the `ubiome` command.** In a terminal:

```sh
uv tool install 'git+https://github.com/german-krasnikov/unity-biome-mcp.git@master#subdirectory=server'
```

If uv warns that its folder is not on your `PATH`, run `uv tool update-shell` and open a new terminal.

**3. Create a cube.** Run this from your Unity project folder:

```sh
ubiome create_node name=Pickup primitive=Cube
```

A cube named Pickup appears in your open scene, and Unity answers:

```text
Created /Pickup
[next: get_scene_tree depth=1]
```

Now read the cube back from Unity:

```sh
ubiome get_scene_tree root=/Pickup components=true
```

The reply lists its components, `Pickup [MeshFilter,BoxCollider,MeshRenderer]`, and a reference code.

**If you see `Connect call failed`**, check that the project is open and has finished compiling. Then open **MCP > Status > Diagnose** in Unity or run `ubiome doctor`.

### Connect Your AI Client

**Fastest: through the terminal.** Claude Code built the scene above this way, with no MCP configuration. Paste this into Claude Code or another agent that can run commands:

```text
Use the ubiome command in the terminal.
Paint the Pickup cube blue in Unity.
Then read the color back from Unity.
```

**With every tool: as an MCP server.** Some tools, such as `set_properties` and `screenshot_compare`, need this route. The package writes a config file into your Unity project for each of these clients it finds installed: Claude Code (`.mcp.json`), Cursor (`.cursor/mcp.json`), VS Code (`.vscode/mcp.json`) and Codex (`.codex/config.toml`).

1. Open that file. It points at release v3.0.3, which does not have `get_scene_tree`, so replace its `--from` URL with the one below. Skip this step once a newer release is out.

   ```text
   git+https://github.com/german-krasnikov/unity-biome-mcp.git@master#subdirectory=server
   ```

2. Restart the client from the Unity project folder. In Codex, if the URL goes back to `v3.0.3`, edit it again.
3. Ask: "Read the loaded Unity scenes at depth 2." The client calls `get_scene_tree(depth=2)` and lists your GameObjects.

<details>
<summary>Claude Desktop, Windsurf, OpenCode, Rider and other clients</summary>

For Claude Desktop, run `ubiome configure --tool claude-desktop`, then quit and reopen the app. The entry does not pin v3.0.3, so there is no URL to change.

**MCP > Setup Wizard** in Unity also prepares client settings. It does not perform an end-to-end connection test, so finish with the request in step 3.

[Guides for every client](docs/install/index.md) cover Windsurf, Kimi, [OpenCode](docs/install/opencode.md#external-mcp-client), Junie and Rider.

</details>

## What You Can Do

Paste a request into your client and change the names to match your scene.

- **Build a scene.** "Build a little house beside the cube." [Objects](docs/tools/objects.md) · [Scenes](docs/tools/scene.md)
- **Fix many objects at once.** "Find enemies without colliders and add a BoxCollider to each." [Batch edits](docs/tools/batch.md)
- **Change how things look.** "Create a red material with smoothness 0.35 and put it on the door." [Materials](docs/tools/shaders.md)
- **Animate.** "Give the player a one-second jump clip, two units high." [Clips, Animator, Timeline and particles](docs/tools/animation.md)
- **Playtest a level.** "Run a playtest that moves the player to the door and checks that the score goes up." [PlayTest](docs/features/playtest.md)
- **Catch a visual change.** "Capture the Scene view and compare it with the saved baseline." [Screenshots](docs/tools/screenshots.md)

## Playtest Your Game in Four Lines

"Done" from an AI does not mean the game works. In the recorded run, Claude read the cube's rotation twice in Play Mode: 45.56°, then 263.4°. The cube really turned.

To repeat a check, write it as a PlayTest script and commit it. This one runs in Play Mode. It sends the player to a point, waits a second, then fails if the player has no health left or the console shows an error:

```text
MOVE /Player TO 5,0,0
WAIT 1.0
ASSERT /Player|Health|hp > 0
ASSERT_CONSOLE_CLEAN
```

```text
PLAYTEST: 4/4 (1.1s) OK
```

This example comes from the [PlayTest guide](docs/features/playtest.md), not from the recorded run. Your `/Player` needs a `Health` component and a [movement method](docs/tools/runtime.md#move_to). A `MOVE` that cannot run is not counted as a failure, so also check where the player ended up.

## How It Works

[![Your AI asks Biome to paint a cube blue. Biome changes the open Unity scene, reads the color back, and your AI answers with it: #2878FF. You can also type commands in a terminal.](docs/assets/how-it-works.svg)](docs/getting-started/index.md)

1. Your AI client calls a tool on a Python server that runs on your machine.
2. The server passes the call over localhost to the package in your open Unity Editor.
3. Unity makes the change and returns its own values, such as the new color or a compile error. Your AI reads them and decides what to do next.

You can also work without a separate AI client:

- **In a terminal.** `ubiome` sends commands straight to the open editor, with no AI. `ubiome shell` opens a prompt. [Terminal guide](docs/terminal/index.md)
- **In a chat inside Unity.** **MCP > Chat** uses your signed-in Claude, Codex, Kimi, Antigravity or OpenCode CLI. Until the next release, set it up from a [local checkout](docs/getting-started/index.md#in-unity-chat). [Chat guide](docs/chat/index.md)

## Safety, Undo and Limits

- **Access.** A connected client can edit your open project with your permissions. The Unity side listens only on `127.0.0.1`, without a login, so use it on a machine you trust.
- **Code.** The `execute_code` tool runs C# in the editor. By default (`AllowAll`) it does not block file, network or process calls, and no level is a sandbox. [Choose a stricter level](docs/features/code-execution.md#security-levels) or turn the tool off.
- **Undo.** Unity Undo covers many scene edits, but not every file or package, so keep the project in version control. Within that limit, `atomic=True` reverts a whole batch when one command fails (off by default). **Restore** in the editor chat reverts a turn and the turns after it.
- **Read-only.** Set `UNITY_MCP_READ_ONLY=1` to make the MCP server reject edits. `ubiome` talks to Unity directly and ignores it. To block both, add `"readOnly": true` to `ProjectSettings/MCPSettings.json` in your Unity project and restart Unity.
- **Cost and data.** Your AI client may send prompts and scene data to its provider, which may charge you.

Read the full [security policy](SECURITY.md), or see how to [update and uninstall](docs/getting-started/index.md#maintenance).

## Unity MCP Product Comparison

Choose Unity Biome MCP if you use Unity 6 and want gameplay checks written as text that you can review, commit and run again.

Another tool may fit you better (checked December 24, 2026):

- [MCP for Unity](https://github.com/CoplayDev/unity-mcp) supports Unity 2021.3 and remote servers.
- [AI Game Developer](https://github.com/IvanMurzak/Unity-MCP) can run MCP inside a built game.
- [Unity CLI](https://docs.unity.com/en-us/unity-cli/replace-mcp-server-unity-cli) is Unity's own tool. It also installs editors.

The [sourced comparison](docs/comparison.md) covers four other Unity MCP servers as of August 16, 2026. They have changed since.

## Documentation

| Goal | Guide |
|---|---|
| Install, connect and update | [Getting Started](docs/getting-started/index.md) |
| Find the right tool | [Tool Guide](docs/features/tool-guide.md) |
| Add Unity skills to Claude Code or Codex | [12 skills and 4 agents](docs/install/ai-skills.md) |
| Add your own tools | [Plugin Quick Start](docs/plugins/index.md) |
| Diagnose failures | [Diagnostics](docs/tools/diagnostics.md) |

## Project Status

<!-- CHANGELOG_START -->
**Current release: v3.0.3 (2026-11-17).** [Read the full changelog.](CHANGELOG.md)
<!-- CHANGELOG_END -->

The [December 5, 2026 report](docs/quality/REPORT.md) shows no failures in the Python suites or in the Unity EditMode suites on Linux, Windows and macOS.

<details>
<summary>Build badges and test inventory</summary>

<p align="center"><a href="https://german-krasnikov.github.io/unity-biome-mcp/"><img height="28" src="https://img.shields.io/badge/Documentation-blue?style=for-the-badge&logo=readthedocs&logoColor=white&labelColor=2b2b2b" alt="Documentation"></a> <img height="28" src="https://img.shields.io/github/license/german-krasnikov/unity-biome-mcp?style=for-the-badge&labelColor=2b2b2b&color=46e6a6" alt="MIT license"> <img height="28" src="https://img.shields.io/github/v/release/german-krasnikov/unity-biome-mcp?style=for-the-badge&labelColor=2b2b2b&color=46e6a6&label=release" alt="Latest release"></p>

<p align="center"><img height="28" src="https://img.shields.io/github/actions/workflow/status/german-krasnikov/unity-biome-mcp/ci-python.yml?branch=master&label=Python%20CI&style=for-the-badge&labelColor=2b2b2b&logo=python&logoColor=white" alt="Python CI"> <img height="28" src="https://img.shields.io/github/actions/workflow/status/german-krasnikov/unity-biome-mcp/unity-tests.yml?branch=master&job=EditMode%20Tests%20%28Linux%29&label=C%23%20Linux&style=for-the-badge&labelColor=2b2b2b&logo=linux&logoColor=white" alt="C# Linux EditMode"> <img height="28" src="https://img.shields.io/github/actions/workflow/status/german-krasnikov/unity-biome-mcp/unity-tests.yml?branch=master&job=EditMode%20Tests%20%28macOS%29&label=C%23%20macOS&style=for-the-badge&labelColor=2b2b2b&logo=apple&logoColor=white" alt="C# macOS EditMode"> <img height="28" src="https://img.shields.io/github/actions/workflow/status/german-krasnikov/unity-biome-mcp/unity-tests.yml?branch=master&job=EditMode%20Tests%20%28Windows%29&label=C%23%20Windows&style=for-the-badge&labelColor=2b2b2b&logo=windows&logoColor=white" alt="C# Windows EditMode"></p>

<p align="center"><a href="https://app.codecov.io/gh/german-krasnikov/unity-biome-mcp?flags%5B0%5D=python"><img height="28" src="https://img.shields.io/codecov/c/github/german-krasnikov/unity-biome-mcp?flag=python&style=for-the-badge&labelColor=2b2b2b&logo=codecov&logoColor=white&label=py%20cov" alt="Python coverage"></a> <a href="https://app.codecov.io/gh/german-krasnikov/unity-biome-mcp?flags%5B0%5D=csharp"><img height="28" src="https://img.shields.io/codecov/c/github/german-krasnikov/unity-biome-mcp?flag=csharp&style=for-the-badge&labelColor=2b2b2b&logo=codecov&logoColor=white&label=C%23%20cov" alt="C# coverage"></a> <a href="https://sonarcloud.io/summary/overall?id=german-krasnikov_unity-biome-mcp"><img height="28" src="https://img.shields.io/sonar/quality_gate/german-krasnikov_unity-biome-mcp?server=https%3A%2F%2Fsonarcloud.io&style=for-the-badge&labelColor=2b2b2b&logo=sonarcloud&logoColor=white&label=quality%20gate" alt="SonarCloud Quality Gate"></a> <a href="docs/quality/REPORT.md"><img height="28" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/german-krasnikov/unity-biome-mcp/master/.github/badges/quality.json&style=for-the-badge&labelColor=2b2b2b" alt="Tool quality score"></a></p>

<p align="center"><img height="28" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/german-krasnikov/unity-biome-mcp/master/.github/badges/tools.json&style=for-the-badge&labelColor=2b2b2b" alt="Registered MCP tools"> <img height="28" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/german-krasnikov/unity-biome-mcp/master/.github/badges/tests.json&style=for-the-badge&labelColor=2b2b2b" alt="Discovered test inventory"> <a href="https://glama.ai/mcp/servers/german-krasnikov/unity-biome-mcp"><img height="28" src="https://glama.ai/mcp/servers/german-krasnikov/unity-biome-mcp/badges/score.svg" alt="unity-biome-mcp MCP server"></a></p>

The numbers below count registered tools and discovered tests. They do not mean that every test ran on this commit.

<!-- README_STATS_START -->
<img src="docs/assets/stats.svg" width="100%" alt="160 registered MCP tools. Test inventory: 17748 entries: 7321 regular Python, 511 Python stress, 658 live Python, and 9258 Unity source attributes. Unity count source: static source scan. Server package version: v3.0.3.">
<!-- README_STATS_END -->

</details>

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before you open a pull request. For a small start, look for a [good first issue](https://github.com/german-krasnikov/unity-biome-mcp/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

## More from Biome

| Repository | What it does |
|---|---|
| [biome-html](https://github.com/german-krasnikov/biome-html) | Play the browser games built with these engines |
| [biome-godot-mcp](https://github.com/german-krasnikov/biome-godot-mcp) | Inspect and edit an open Godot .NET scene from a terminal |
| [biome-unreal-mcp](https://github.com/german-krasnikov/biome-unreal-mcp) | Experimental Unreal Engine 5 editor bridge |
| [biome-unity-spark-mcp](https://github.com/german-krasnikov/biome-unity-spark-mcp) | Experimental: let an AI client take screenshots of a Unity Spark tab |
| [playworks-biome-mcp](https://github.com/german-krasnikov/playworks-biome-mcp) | Debug Luna playable-ad builds in Chrome |

## License

[MIT](LICENSE) · [Third-party notices](THIRD-PARTY-NOTICES.md)
