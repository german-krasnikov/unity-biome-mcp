# Build a toy shop with Claude Code

Start with a scene name. By the fifth request, a blue cube spins beside a house with a pitched roof. Click any request below to see how Claude used the local CLI and what Unity returned.

To follow along, open a disposable Unity project with the matching editor plugin, install the [CLI](./index.md), and copy [DemoSpinner.cs](DemoSpinner.cs) into `Assets/`. Wait for compilation, then allow Claude Code to run `ubiome` from your terminal. Keep the same project open for all five requests.

The gallery uses the original prompts and condensed replies. The Desktop illustration shows those same outcomes. The [machine-readable capture](claude-code-capture.json) pairs each selected command with its original result, including the retries during cube and house creation.

### Start a new scene called Toyshop.

Toyshop is saved with a Main Camera.

<details markdown="1">
<summary>Show Claude’s CLI calls and Unity’s replies</summary>

```sh
ubiome scene action=new && ubiome scene action=save path=Assets/Scenes/Toyshop.unity && ubiome get_scene_tree
```

```text
Assets/Scenes/Toyshop.unity
Main Camera &4GFeHE
```

</details>

### Add a camera and a display cube.

The scene already had its camera. Claude kept it, added a display cube named Spinner and saved both in one batch.

<details markdown="1">
<summary>Show Claude’s CLI calls and Unity’s replies</summary>

```sh
ubiome scene action=new; ubiome get_scene_tree
```

```text
Main Camera &4GFeF4
```

```sh
ubiome execute_batch commands='create_node name=Spinner primitive=Cube
scene action=save path=Assets/Scenes/Toyshop.unity'; ubiome get_scene_tree; ubiome mcp_status
```

```text
Exit code 1
error: execute_batch: expected space after command name 'commands' (line 1)
Main Camera &4GFeF4

error: mcp_status: 'mcp_status' is a Python-only tool — use the MCP server (not direct TCP) to call it
```

```sh
ubiome execute_batch 'create_node name=Spinner primitive=Cube
scene action=save path=Assets/Scenes/Toyshop.unity'; ubiome get_scene_tree
```

```text
create_node: Created /Spinner
[next: get_scene_tree depth=1]
scene: Assets/Scenes/Toyshop.unity
Main Camera &4GFeF4
Spinner &4GFeDC
```

</details>

### Make the cube spin.

Claude attached DemoSpinner. Two Play Mode readings showed the cube turning from 45.56° to 263.4° on the Y axis.

<details markdown="1">
<summary>Show Claude’s CLI calls and Unity’s replies</summary>

```sh
ubiome manage_component path=/Spinner type=DemoSpinner action=add && ubiome scene action=save path=Assets/Scenes/Toyshop.unity && ubiome editor action=play
```

```text
Added: DemoSpinner. Components: MeshFilter,BoxCollider,MeshRenderer,DemoSpinner
[next: list_components]
Assets/Scenes/Toyshop.unity
requested
```

```sh
ubiome get_component path=/Spinner type=Transform
```

```text
m_LocalRotation: (0, 45.56, 0)
m_LocalPosition: (0, 0, 0)
m_LocalScale: (1, 1, 1)
```

```sh
ubiome get_component path=/Spinner type=Transform
```

```text
m_LocalRotation: (0, 263.4, 0)
m_LocalPosition: (0, 0, 0)
m_LocalScale: (1, 1, 1)
```

```sh
ubiome editor action=stop
```

```text
ok
```

</details>

### Paint the cube blue.

Spinner’s material is blue. Unity returned #2878FFFF and saved the scene.

<details markdown="1">
<summary>Show Claude’s CLI calls and Unity’s replies</summary>

```sh
ubiome scene action=open path=Assets/Scenes/Toyshop.unity && ubiome get_scene_tree
```

```text
Toyshop
Main Camera &b36
Spinner &b3e
```

```sh
ubiome set_material path=Spinner color=#2878FF && ubiome scene action=save && ubiome material action=get object_path=Spinner
```

```text
shader=Universal Render Pipeline/Lit color=#2878FFFF
Assets/Scenes/Toyshop.unity
Shader: Universal Render Pipeline/Lit
renderQueue: 2000
_WorkflowMode: 1 [Float]
_BaseMap:  [Texture]
_BaseColor: RGBA(0.157, 0.471, 1.000, 1.000) [Color]
_Cutoff: 0.5 [Float]
_Smoothness: 0.5 [Float]
_SmoothnessTextureChannel: 0 [Float]
_Metallic: 0 [Float]
_MetallicGlossMap:  [Texture]
_SpecColor: RGBA(0.200, 0.200, 0.200, 1.000) [Color]
_SpecGlossMap:  [Texture]
_SpecularHighlights: 1 [Float]
_EnvironmentReflections: 1 [Float]
_BumpScale: 1 [Float]
_BumpMap:  [Texture]
_Parallax: 0.005 [Float]
_ParallaxMap:  [Texture]
_OcclusionStrength: 1 [Float]
_OcclusionMap:  [Texture]
_EmissionColor: RGBA(0.000, 0.000, 0.000, 1.000) [Color]
_EmissionMap:  [Texture]
_DetailMask:  [Texture]
_DetailAlbedoMapScale: 1 [Float]
_DetailAlbedoMap:  [Texture]
_DetailNormalMapScale: 1 [Float]
_DetailNormalMap:  [Texture]
_ClearCoatMask: 0 [Float]
_ClearCoatSmoothness: 0 [Float]
_Surface: 0 [Float]
_Blend: 0 [Float]
_Cull: 2 [Float]
_AlphaClip: 0 [Float]
_SrcBlend: 1 [Float]
_DstBlend: 0 [Float]
_SrcBlendAlpha: 1 [Float]
_DstBlendAlpha: 0 [Float]
_ZWrite: 1 [Float]
_BlendModePreserveSpecular: 1 [Float]
_AlphaToMask: 0 [Float]
_AddPrecomputedVelocity: 0 [Float]
_ReceiveShadows: 1 [Float]
_QueueOffset: 0 [Float]
_MainTex:  [Texture]
_Color: RGBA(0.157, 0.471, 1.000, 1.000) [Color]
_GlossMapScale: 0 [Float]
_Glossiness: 0 [Float]
_GlossyReflections: 0 [Float]
unity_Lightmaps:  [Texture]
unity_LightmapsInd:  [Texture]
unity_ShadowMasks:  [Texture]
```

</details>

### Build a little house beside it.

A house stands three units to the right of Spinner. The final batch positioned the walls, angled the roof and fitted a door. Claude read the transforms back from Unity.

<details markdown="1">
<summary>Show Claude’s CLI calls and Unity’s replies</summary>

```sh
ubiome execute_batch on_error=stop commands='create_node name=House
set_properties path=/House props=Transform.m_LocalPosition=(3,0,0)
create_node name=Walls parent=/House primitive=Cube
set_properties path=/House/Walls props=Transform.m_LocalPosition=(0,0.75,0);Transform.m_LocalScale=(2,1.5,2)
create_node name=Roof parent=/House primitive=Cube
set_properties path=/House/Roof props=Transform.m_LocalPosition=(0,1.85,0);Transform.m_LocalRotation=(0,0,45);Transform.m_LocalScale=(1.5,1.5,2.2)
create_node name=Door parent=/House primitive=Cube
set_properties path=/House/Door props=Transform.m_LocalPosition=(0,0.45,-1.03);Transform.m_LocalScale=(0.5,0.9,0.05)'; ubiome list | grep -i "save"
```

```text
usage: execute_batch [--file FILE] [--stdin] [dsl]
execute_batch: error: unrecognized arguments: commands=create_node name=House
set_properties path=/House props=Transform.m_LocalPosition=(3,0,0)
create_node name=Walls parent=/House primitive=Cube
set_properties path=/House/Walls props=Transform.m_LocalPosition=(0,0.75,0);Transform.m_LocalScale=(2,1.5,2)
create_node name=Roof parent=/House primitive=Cube
set_properties path=/House/Roof props=Transform.m_LocalPosition=(0,1.85,0);Transform.m_LocalRotation=(0,0,45);Transform.m_LocalScale=(1.5,1.5,2.2)
create_node name=Door parent=/House primitive=Cube
set_properties path=/House/Door props=Transform.m_LocalPosition=(0,0.45,-1.03);Transform.m_LocalScale=(0.5,0.9,0.05)
list_skills       List all saved skills with descriptions and usage counts.
save (3)
save_session   Save current scene state to .claude/session-context.json for cold-start
save_skill     Save a learned skill (C# code or batch commands) for reuse across sessio
save_template  Save C# code as a reusable scene template in .claude/templates/.
scene_diff         Compare scene with last snapshot. First call saves snapshot. Returns dif
screenshot_baseline  Save screenshot as baseline for visual regression. name: file-safe ident
screenshot_compare   Compare current screenshot with saved baseline.
use_skill  Execute a previously saved skill. params: comma-separated key=value for
```

```sh
ubiome execute_batch --stdin <<'EOF'
create_node name=House
set_properties path=/House props=Transform.m_LocalPosition=3,0,0
create_node name=Walls parent=/House primitive=Cube
set_properties path=/House/Walls props=Transform.m_LocalPosition=0,0.75,0;Transform.m_LocalScale=2,1.5,2
create_node name=Roof parent=/House primitive=Cube
set_properties path=/House/Roof props=Transform.m_LocalPosition=0,1.85,0;Transform.m_LocalRotation=0,0,45;Transform.m_LocalScale=1.2,1.2,2.2
create_node name=Door parent=/House primitive=Cube
set_properties path=/House/Door props=Transform.m_LocalPosition=0,0.45,-1.03;Transform.m_LocalScale=0.5,0.9,0.05
EOF
ubiome list | grep -E "^scene|^  scene"; ubiome describe scene 2>&1 | head -20
```

```text
error: execute_batch: bad bare value 'Transform.m_LocalPosition=0,0.75,0;Transform.m_LocalScale=2,1.5,2'
scene (5)
scene              Scene management.
scene_change_plan  Pre-flight + plan for safe scene edit.
scene_diff         Compare scene with last snapshot. First call saves snapshot. Returns dif
scene_environment  Read/write scene environment: ambient light, fog, skybox, reflections.
scene_health       Scene hierarchy/health audit.
== scene ==
Scene management.
path: required for open/open_additive/close/set_active/save_copy. For save,
omit it to save to the current path; an untitled scene requires a path.
scene: save/discard/save_copy target when multiple scenes loaded (identifies by name).
include_unsaved: always True — save_copy always captures current in-memory state.
action: new|open|save|discard|open_additive|close|set_active|list|
save_copy (writes current dirty state to path as backup; active scene reference unchanged).
Effect: delete

Parameters:
  action*           string
  path              any
  scene             any
  include_unsaved   boolean

Example: scene action=<string> path=<value> scene=<value> include_unsaved=true
```

```sh
ubiome get_scene_tree
```

```text
Main Camera &b36
Spinner &b3e
```

```sh
ubiome execute_batch --stdin <<'EOF'
create_node name=House
set_properties path=/House props=Transform.m_LocalPosition=3,0,0
create_node name=Walls parent=/House primitive=Cube
set_properties path=/House/Walls props=Transform.m_LocalPosition=0,0.75,0
set_properties path=/House/Walls props=Transform.m_LocalScale=2,1.5,2
create_node name=Roof parent=/House primitive=Cube
set_properties path=/House/Roof props=Transform.m_LocalPosition=0,1.85,0
set_properties path=/House/Roof props=Transform.m_LocalRotation=0,0,45
set_properties path=/House/Roof props=Transform.m_LocalScale=1.2,1.2,2.2
create_node name=Door parent=/House primitive=Cube
set_properties path=/House/Door props=Transform.m_LocalPosition=0,0.45,-1.03
set_properties path=/House/Door props=Transform.m_LocalScale=0.5,0.9,0.05
EOF
ubiome scene action=save path=Assets/Scenes/Toyshop.unity
ubiome get_scene_tree
ubiome inspect paths=/House,/House/Walls,/House/Roof,/House/Door components=Transform
```

```text
error: execute_batch[2]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[4]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[5]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[7]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[8]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[9]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[11]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
error: execute_batch[12]: set_properties: 'set_properties' is a Python-only tool — use the MCP server (not direct TCP) to call it
create_node: Created /House
[next: get_scene_tree depth=1]
create_node: Created /House/Walls
--- parent ---
House &4GFeJ8
   └─ Walls &4GFeIY
[next: get_scene_tree depth=1]
create_node: Created /House/Roof
--- parent ---
House &4GFeJ8
   ├─ Walls &4GFeIY
   └─ Roof &4GFeIG
[next: get_scene_tree depth=1]
create_node: Created /House/Door
--- parent ---
House &4GFeJ8
   ├─ Walls &4GFeIY
   ├─ Roof &4GFeIG
   └─ Door &4GFeIo
[next: get_scene_tree depth=1]
Assets/Scenes/Toyshop.unity
Main Camera &b36
Spinner &b3e
House &4GFeJ8
   ├─ Walls &4GFeIY
   ├─ Roof &4GFeIG
   └─ Door &4GFeIo

--- /House ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0, 0)
m_LocalScale: (1, 1, 1)

--- /House/Walls ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0, 0)
m_LocalScale: (1, 1, 1)

--- /House/Roof ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0, 0)
m_LocalScale: (1, 1, 1)

--- /House/Door ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0, 0)
m_LocalScale: (1, 1, 1)
```

```sh
ubiome execute_batch --stdin <<'EOF'
set_component_property path=/House component=Transform prop=m_LocalPosition value=3,0,0
set_component_property path=/House/Walls component=Transform prop=m_LocalPosition value=0,0.75,0
set_component_property path=/House/Walls component=Transform prop=m_LocalScale value=2,1.5,2
set_component_property path=/House/Roof component=Transform prop=m_LocalPosition value=0,1.85,0
set_component_property path=/House/Roof component=Transform prop=m_LocalRotation value=0,0,45
set_component_property path=/House/Roof component=Transform prop=m_LocalScale value=1.2,1.2,2.2
set_component_property path=/House/Door component=Transform prop=m_LocalPosition value=0,0.45,-1.03
set_component_property path=/House/Door component=Transform prop=m_LocalScale value=0.5,0.9,0.05
EOF
ubiome scene action=save path=Assets/Scenes/Toyshop.unity
ubiome inspect paths=/House,/House/Walls,/House/Roof,/House/Door components=Transform
```

```text
set_component_property: m_LocalPosition = (3, 0, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (3, 0, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
set_component_property: m_LocalPosition = (0, 0.75, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.75, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
set_component_property: m_LocalScale = (2, 1.5, 2) (was (1, 1, 1))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.75, 0)
m_LocalScale: (2, 1.5, 2)
[next: get_console_logs level=Error]
set_component_property: m_LocalPosition = (0, 1.85, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 1.85, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
set_component_property: m_LocalRotation = (0, 0, 45) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 45)
m_LocalPosition: (0, 1.85, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
set_component_property: m_LocalScale = (1.2, 1.2, 2.2) (was (1, 1, 1))
---
m_LocalRotation: (0, 0, 45)
m_LocalPosition: (0, 1.85, 0)
m_LocalScale: (1.2, 1.2, 2.2)
[next: get_console_logs level=Error]
set_component_property: m_LocalPosition = (0, 0.45, -1.03) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.45, -1.03)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
set_component_property: m_LocalScale = (0.5, 0.9, 0.05) (was (1, 1, 1))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.45, -1.03)
m_LocalScale: (0.5, 0.9, 0.05)
[next: get_console_logs level=Error]
Assets/Scenes/Toyshop.unity
--- /House ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (3, 0, 0)
m_LocalScale: (1, 1, 1)

--- /House/Walls ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.75, 0)
m_LocalScale: (2, 1.5, 2)

--- /House/Roof ---
[Transform]
m_LocalRotation: (0, 0, 45)
m_LocalPosition: (0, 1.85, 0)
m_LocalScale: (1.2, 1.2, 2.2)

--- /House/Door ---
[Transform]
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.45, -1.03)
m_LocalScale: (0.5, 0.9, 0.05)
```

</details>
