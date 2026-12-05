# Unity Biome MCP in the terminal

Install the CLI and editor plugin using the [project README](https://github.com/german-krasnikov/unity-biome-mcp#watch-claude-build-a-unity-scene). Open the included test project, then open `Assets/Scenes/SampleScene.unity`. These read-only commands ran against Unity 6000.0.83f1. Object references change between editor sessions.

**Claude Code → Bash → CLI** · Recorded against the live Workshop scene.

![Five real Claude Code tasks](../assets/claude-code-demo.svg)

**Claude Desktop** · An illustrated replay of recorded editor results.

![Illustrated Claude Desktop conversations](../assets/chat-demo.svg)

**Interactive CLI** · Enter `ubiome shell`, ask for help and keep issuing commands in the same process.

![Five Unity CLI tasks in one interactive session](../assets/terminal-demo.svg)

[Reproduce the scene-building tasks and read the Claude Code output](claude-code.md).

<details markdown="1">
<summary>Copy the interactive session and read the complete output</summary>

Start with `ubiome shell` in a terminal. At the `unity-biome-mcp> ` prompt, type one command per line. The editor plugin must be running for scene reads. Type `exit` or press Ctrl-D to return to your system shell. The final `clear` in the animation runs there.

```console
$ ubiome shell
Interactive shell. Type 'help' for commands, Ctrl-D to exit.
unity-biome-mcp> help
Usage: unity-biome-mcp <command|tool> [args]

Commands:
  help           Show this help or help for a command
  list           List available tools
  describe       Show tool schema and parameters
  call           Call a tool (shortcut: <tool> [key=value ...])
  execute_batch  Execute batch DSL
  shell          Interactive REPL with tab-completion
  serve          Start MCP stdio server

App commands:
  configure
  doctor
  version
  uninstall
  port
unity-biome-mcp> get_scene_tree depth=1
Main Camera &ba0
Global Light 2D &bac
House &beI
│  ├─ Floor &b8G
│  ├─ WallBack &beS
│  ├─ WallFrontL &baE
│  ├─ WallFrontR &b8Y
│  ├─ WallFrontTop &bfA
│  ├─ WallLeft &b9Q
│  ├─ WallRight &bb0
│  ├─ RoofLeft &bf6
│  ├─ RoofRight &b8c
│  ├─ Door &bfg
│  ├─ DoorHandle &bfq
│  ├─ WinLeft1 &b7S
│  ├─ WinLeft2 &bbc
│  ├─ WinRight1 &bcu
│  ├─ WinRight2 &b82
│  ├─ WinBack &bc4
│  ├─ FrameL1 &b9G
│  ├─ FrameL2 &bem
│  ├─ FrameR1 &bcU
│  └─ FrameR2 &bdy
Car &bdq
│  ├─ Body &bas
│  ├─ Cabin &bda
│  ├─ Windshield &bey
│  ├─ RearWindow &bea
│  ├─ WheelFL &bdQ
│  ├─ WheelFR &bce
│  ├─ WheelBL &b9i
│  ├─ WheelBR &b8m
│  ├─ HeadL &b7I
│  └─ HeadR &bbo
Tree0 &bdM
│  ├─ Trunk &b9w
│  └─ Crown &bai
Tree1 &b8y
│  ├─ Trunk &bbM
│  └─ Crown &bcG
Tree2 &b8Q
│  ├─ Trunk &bfM
│  └─ Crown &be0
Tree3 &bd6
│  ├─ Trunk &b98
│  └─ Crown &bbC
Ground &baO
unity-biome-mcp> search_scene query=Door limit=3
/House/Door &bfg [MeshFilter,BoxCollider,MeshRenderer]
/House/DoorHandle &bfq [MeshFilter,SphereCollider,MeshRenderer]
unity-biome-mcp> get_component 'path=Main Camera' type=Transform fields=position
m_LocalPosition: (8, 8.14, -8)
unity-biome-mcp> get_compile_errors
No compilation errors
unity-biome-mcp> scene action=list
* SampleScene  Assets/Scenes/SampleScene.unity  9 objs
unity-biome-mcp> exit
```

</details>

<details markdown="1">
<summary>Read the commands and captured output</summary>

## Inspect the structure of the sample house

```sh
ubiome get_scene_tree depth=2 | head -6
```

```text
Main Camera &asK
Global Light 2D &asW
House &axs
│  ├─ Floor &arq
│  ├─ WallBack &axC
│  ├─ WallFrontL &ato
```

## Locate the door objects before editing

```sh
ubiome search_scene query=Door limit=3
```

```text
/House/Door &ay0 [MeshFilter,BoxCollider,MeshRenderer]
/House/DoorHandle &aya [MeshFilter,SphereCollider,MeshRenderer]
```

## Read the camera position without opening Inspector

```sh
ubiome get_component 'path=Main Camera' type=Transform fields=position
```

```text
m_LocalPosition: (8, 8.14, -8)
```

## Check for compiler errors before entering Play Mode

```sh
ubiome get_compile_errors
```

```text
No compilation errors
```

## Check which scenes will receive editor commands

```sh
ubiome scene action=list
```

```text
* SampleScene  Assets/Scenes/SampleScene.unity  9 objs
```

</details>
