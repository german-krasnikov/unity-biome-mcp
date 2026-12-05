# Unity Biome MCP in the terminal

Watch two views of the same five requests that built a small Toyshop scene in Unity 6000.0.83f1. The Claude Code replay condenses a recorded live session into prompts, responses, and editor evidence. The Claude Desktop view illustrates the same exchange and does not claim a separate Desktop recording.

**Claude Code**

![Claude Code replay of five requests to build the Toyshop scene](../assets/claude-code-terminal.svg)

**Claude Desktop**

![Claude Desktop illustration of the same five Toyshop requests](../assets/chat-demo.svg)

[Reproduce the scene-building tasks and read the complete recorded output](claude-code.md).

## Run several Unity commands in one shell

Install the CLI and editor plugin using the [project README](https://github.com/german-krasnikov/unity-biome-mcp#quick-start). Use a disposable Unity project for this session. `scene action=new` opens a new unsaved scene, and the next commands create and move an object. The included sample scene is not needed.

![Recorded interactive Unity CLI session creating and inspecting a pickup](../assets/terminal-demo.svg)

Start with `ubiome shell` in a terminal. At the `unity-biome-mcp> ` prompt, type one command per line. Start with `help`. The same shell session creates a cube named `Pickup`, moves it to `(0, 2, 0)`, checks the component tree, and checks compiler errors. Type `exit` or press Ctrl-D to return to the system shell. Object references vary by editor session.

<details markdown="1">
<summary>Read the complete recorded session</summary>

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
unity-biome-mcp> scene action=new
unity-biome-mcp> create_node name=Pickup primitive=Cube
Created /Pickup
[next: get_scene_tree depth=1]
unity-biome-mcp> set_component_property path=/Pickup component=Transform prop=m_LocalPosition value=0,2,0
m_LocalPosition = (0, 2, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 2, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
unity-biome-mcp> get_scene_tree root=/Pickup components=true
Pickup [MeshFilter,BoxCollider,MeshRenderer] &4GFeCS
unity-biome-mcp> get_compile_errors
No compilation errors
unity-biome-mcp> exit
```

</details>
