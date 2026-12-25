# Shader Management

## Overview
The consolidated `shader` MCP tool reads and authors ShaderLab and Shader Graph
assets. Material assets are managed by the separate `material` tool.

## Architecture (for Architect)
- **ShaderSerializer** — reads shader/material properties via Unity API (`Shader.GetPropertyCount/Name/Type`)
- **ShaderHelper** — creates .shader files from presets (unlit/lit/transparent) or custom code, sets material properties with Undo
- **ShaderGraphHelper** — reads/creates/edits .shadergraph files; uses Unity API for compiled info, raw file parsing for graph structure (no public API exists)
- **CommandRouter** — routes `shader` command to appropriate helper based on `action` field
- `dsl/tools.biome` is the public signature source (generated into
  `tools/generated/catalog_tools.py`); `CommandRouter.MediaHandlers.cs` is the C#
  action source.

## Implementation Notes (for Developer)
- **Shader Graph has NO public C# API** for graph structure — must parse MultiJson format directly
- **MultiJson format**: several top-level JSON objects separated by blank lines, each with `m_SGVersion`, `m_Type` and `m_ObjectId`
- **GraphData root block**: `m_Nodes` and `m_Properties` reference other blocks by `m_Id`; `m_Edges` holds the edges inline as `m_OutputSlot` / `m_InputSlot` pairs (`m_Node.m_Id` + `m_SlotId`)
- `graph_create` writes a URP graph from a template built into `ShaderGraphHelper`; `preset` is `unlit_graph` or `lit_graph`
- `AssetDatabase.ImportAsset` wrapped in try/catch for node/edge edits (incomplete slot blocks cause warnings)
- Material property types: Color (`#RRGGBB`), Float, Range, Vector (`(x,y,z,w)`), Texture (asset path), Int
- ShaderLab presets use string concatenation (NOT verbatim `@""` strings — `{{` stays literal there)
- **RemoveNode** removes the node block, then filters its references and edges line by line
- **AddNode** writes a node with an empty `m_Slots` array, so edges to a new node may not work until the graph is rebuilt in Unity
- `create` takes `shader_name` (default `Custom/<file name>`); a shader with compile errors returns a `warning:` line

### Actions (Shader Tool)
| Action | Helper | Description |
|--------|--------|-------------|
| get | ShaderSerializer | Read shader properties (from scene object or asset path); `target="material"` reads the material values |
| create | ShaderHelper | Create .shader from preset or custom code |
| set | ShaderHelper | Set material property or keyword on scene object |
| graph_get | ShaderGraphHelper | Read .shadergraph structure (nodes, edges, properties) |
| graph_create | ShaderGraphHelper | Create a URP .shadergraph from a built-in template |
| graph_node | ShaderGraphHelper | Add/remove node in .shadergraph |
| graph_edge | ShaderGraphHelper | Add/remove edge in .shadergraph |
| graph_add_property | ShaderGraphHelper | Add a graph property |
| graph_remove_property | ShaderGraphHelper | Remove a graph property |
| graph_rename_property | ShaderGraphHelper | Rename a graph property |
| graph_get_layout | ShaderGraphHelper | Read node positions |
| graph_set_layout | ShaderGraphHelper | Apply explicit node positions |
| graph_auto_layout | ShaderGraphHelper | Arrange nodes by data flow |

### Material Tool

Material assets are handled by the `material` tool; its actions are listed in
[`assets.md`](assets.md).

## Code Locations
- Python: `server/src/unity_mcp/tools/ui.py` (shader tool)
- C#: `unity-plugin/Editor/ShaderSerializer.cs`, `ShaderHelper.cs`, `ShaderGraphHelper.cs`, `ShaderGraphHelper.Mutations.cs`
- C# Material: `unity-plugin/Editor/MaterialHelper.cs`
- Router: `unity-plugin/Editor/CommandRouter.MediaHandlers.cs`
- Tests: `server/tests/tools/test_server_shader.py`, `server/tests/tools/test_server_material.py`,
  and `unity-plugin/Editor/Tests/ShaderGraphLayoutTests.cs`

## Review Checklist (for Reviewer)
- [ ] Security: `create` checks only the file extension; review the target path
- [ ] Performance: ShaderGraph parsing is O(n) on file size
- [ ] Token efficiency: text output format, no JSON overhead
- [ ] Edge cases: URP vs Standard pipeline, missing Shader Graph package, invalid presets

## Related
- Consumer workflow: `unity-plugin/ClientSkills/skills/unity-materials-shaders/SKILL.md`
- Knowledge: [`AI/architecture.md`](architecture.md)
- Testing: [`AI/testing.md`](testing.md)
