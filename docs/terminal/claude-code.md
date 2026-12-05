# Build a scene with Claude Code

These five tasks ran through **Claude Code 2.1.337 → Bash → `ubiome` → Unity 6000.0.83f1**. The animation selects commands and result lines from those tool calls. The expandable transcripts preserve their longer results, including the house batch that created its objects before reporting invalid transform values. Claude retried the transforms and verified the saved scene.

Use a disposable copy of the bundled Unity test project. Install the matching CLI and editor plugin, copy [DemoSpinner.cs](DemoSpinner.cs) into the project’s `Assets/` folder, and let Unity finish compiling. Connect Claude Code to the terminal with permission to run `ubiome`. Each task below starts from the saved result of the preceding task.

[Download the recorded commands and tool results](claude-code-capture.json).

<details markdown="1">
<summary>Create and save a new scene</summary>

Start a new scene, save it as Workshop and check which scene is active.

```sh
ubiome scene action=new
```

```text
(Bash completed with no output)
```

```sh
ubiome scene action=save path=Assets/Scenes/Workshop.unity
```

```text
Assets/Scenes/Workshop.unity
```

```sh
ubiome scene action=list
```

```text
* Workshop  Assets/Scenes/Workshop.unity  1 objs
```

</details>

<details markdown="1">
<summary>Create a cube and check its position</summary>

Create a cube named Turntable, raise it one unit and verify its local position.

```sh
ubiome create_node name=Turntable primitive=Cube
```

```text
Created /Turntable
[next: get_scene_tree depth=1]
```

```sh
ubiome set_component_property path=/Turntable component=Transform prop=m_LocalPosition value="(0,1,0)"
```

```text
m_LocalPosition = (0, 1, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 1, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
```

```sh
ubiome scene action=save
```

```text
Assets/Scenes/Workshop.unity
```

```sh
ubiome get_component path=/Turntable type=Transform fields=position
```

```text
m_LocalPosition: (0, 1, 0)
```

</details>

<details markdown="1">
<summary>Build a house from three cubes</summary>

Create a House root with Walls, Roof and Door. Position the pieces and save the scene.

```sh
ubiome execute_batch 'create_node name=House
create_node name=Walls parent=/House primitive=Cube
create_node name=Roof parent=/House primitive=Cube
create_node name=Door parent=/House primitive=Cube
set_component_property path=/House/Walls component=Transform prop=m_LocalPosition value=[0,1,0]
set_component_property path=/House/Walls component=Transform prop=m_LocalScale value=[4,2,4]
set_component_property path=/House/Roof component=Transform prop=m_LocalPosition value=[0,2.25,0]
set_component_property path=/House/Roof component=Transform prop=m_LocalScale value=[4.4,0.5,4.4]
set_component_property path=/House/Door component=Transform prop=m_LocalPosition value=[0,0.6,-2.05]
set_component_property path=/House/Door component=Transform prop=m_LocalScale value=[0.8,1.2,0.1]' on_error=stop
```

```text
Exit code 2
usage: execute_batch [--file FILE] [--stdin] [dsl]
execute_batch: error: unrecognized arguments: on_error=stop
```

```sh
ubiome execute_batch 'create_node name=House
create_node name=Walls parent=/House primitive=Cube
create_node name=Roof parent=/House primitive=Cube
create_node name=Door parent=/House primitive=Cube
set_component_property path=/House/Walls component=Transform prop=m_LocalPosition value=[0,1,0]
set_component_property path=/House/Walls component=Transform prop=m_LocalScale value=[4,2,4]
set_component_property path=/House/Roof component=Transform prop=m_LocalPosition value=[0,2.25,0]
set_component_property path=/House/Roof component=Transform prop=m_LocalScale value=[4.4,0.5,4.4]
set_component_property path=/House/Door component=Transform prop=m_LocalPosition value=[0,0.6,-2.05]
set_component_property path=/House/Door component=Transform prop=m_LocalScale value=[0.8,1.2,0.1]'
```

```text
Exit code 1
error: execute_batch[5]: set_component_property: VALIDATION: Expected 3 components but got 1: [0
error: execute_batch[6]: set_component_property: VALIDATION: Expected 3 components but got 1: [4
error: execute_batch[7]: set_component_property: VALIDATION: Expected 3 components but got 1: [0
error: execute_batch[8]: set_component_property: VALIDATION: Expected 3 components but got 1: [4.4
error: execute_batch[9]: set_component_property: VALIDATION: Expected 3 components but got 1: [0
error: execute_batch[10]: set_component_property: VALIDATION: Expected 3 components but got 1: [0.8
create_node: Created /House
[next: get_scene_tree depth=1]
create_node: Created /House/Walls
--- parent ---
House &4GFeCy
   └─ Walls &4GFeCo
[next: get_scene_tree depth=1]
create_node: Created /House/Roof
--- parent ---
House &4GFeCy
   ├─ Walls &4GFeCo
   └─ Roof &4GFeC6
[next: get_scene_tree depth=1]
create_node: Created /House/Door
--- parent ---
House &4GFeCy
   ├─ Walls &4GFeCo
   ├─ Roof &4GFeC6
   └─ Door &4GFeBO
[next: get_scene_tree depth=1]
```

```sh
ubiome set_component_property path=/House/Walls component=Transform prop=m_LocalPosition value=[0,1,0] &&
ubiome set_component_property path=/House/Walls component=Transform prop=m_LocalScale value=[4,2,4] &&
ubiome set_component_property path=/House/Roof component=Transform prop=m_LocalPosition value=[0,2.25,0] &&
ubiome set_component_property path=/House/Roof component=Transform prop=m_LocalScale value=[4.4,0.5,4.4] &&
ubiome set_component_property path=/House/Door component=Transform prop=m_LocalPosition value=[0,0.6,-2.05] &&
ubiome set_component_property path=/House/Door component=Transform prop=m_LocalScale value=[0.8,1.2,0.1]
```

```text
Exit code 1
(eval):1: no matches found: value=[0,1,0]
```

```sh
ubiome set_component_property path=/House/Walls component=Transform prop=m_LocalPosition 'value=[0,1,0]' &&
ubiome set_component_property path=/House/Walls component=Transform prop=m_LocalScale 'value=[4,2,4]' &&
ubiome set_component_property path=/House/Roof component=Transform prop=m_LocalPosition 'value=[0,2.25,0]' &&
ubiome set_component_property path=/House/Roof component=Transform prop=m_LocalScale 'value=[4.4,0.5,4.4]' &&
ubiome set_component_property path=/House/Door component=Transform prop=m_LocalPosition 'value=[0,0.6,-2.05]' &&
ubiome set_component_property path=/House/Door component=Transform prop=m_LocalScale 'value=[0.8,1.2,0.1]'
```

```text
Exit code 1
error: set_component_property: VALIDATION: Invalid float at index 0: [0,1,0]
```

```sh
ubiome set_component_property path=/House/Walls component=Transform prop=m_LocalPosition value=0,1,0 &&
ubiome set_component_property path=/House/Walls component=Transform prop=m_LocalScale value=4,2,4 &&
ubiome set_component_property path=/House/Roof component=Transform prop=m_LocalPosition value=0,2.25,0 &&
ubiome set_component_property path=/House/Roof component=Transform prop=m_LocalScale value=4.4,0.5,4.4 &&
ubiome set_component_property path=/House/Door component=Transform prop=m_LocalPosition value=0,0.6,-2.05 &&
ubiome set_component_property path=/House/Door component=Transform prop=m_LocalScale value=0.8,1.2,0.1
```

```text
m_LocalPosition = (0, 1, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 1, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
m_LocalScale = (4, 2, 4) (was (1, 1, 1))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 1, 0)
m_LocalScale: (4, 2, 4)
[next: get_console_logs level=Error]
m_LocalPosition = (0, 2.25, 0) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 2.25, 0)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
m_LocalScale = (4.4, 0.5, 4.4) (was (1, 1, 1))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 2.25, 0)
m_LocalScale: (4.4, 0.5, 4.4)
[next: get_console_logs level=Error]
m_LocalPosition = (0, 0.6, -2.05) (was (0, 0, 0))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.6, -2.05)
m_LocalScale: (1, 1, 1)
[next: get_console_logs level=Error]
m_LocalScale = (0.8, 1.2, 0.1) (was (1, 1, 1))
---
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.6, -2.05)
m_LocalScale: (0.8, 1.2, 0.1)
[next: get_console_logs level=Error]
```

```sh
ubiome get_scene_tree root=/House components=true && ubiome scene action=save
```

```text
House [] &4GFeCy
   ├─ Walls [MeshFilter,BoxCollider,MeshRenderer] &4GFeCo
   ├─ Roof [MeshFilter,BoxCollider,MeshRenderer] &4GFeC6
   └─ Door [MeshFilter,BoxCollider,MeshRenderer] &4GFeBO

Assets/Scenes/Workshop.unity
```

</details>

<details markdown="1">
<summary>Reopen the scene and verify the front door</summary>

Save and reopen Workshop. Check that the house and the door placement survived.

```sh
ubiome get_component path=/House/Door type=Transform
```

```text
m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.6, -2.05)
m_LocalScale: (0.8, 1.2, 0.1)
```

```sh
ubiome scene action=save && ubiome scene action=open path=Assets/Scenes/Workshop.unity && ubiome get_scene_tree root=/House components=true && ubiome get_component path=/House/Door type=Transform && ubiome editor action=state
```

```text
Assets/Scenes/Workshop.unity
Workshop
House [] &bii
   ├─ Walls [MeshFilter,BoxCollider,MeshRenderer] &bim
   ├─ Roof [MeshFilter,BoxCollider,MeshRenderer] &biw
   └─ Door [MeshFilter,BoxCollider,MeshRenderer] &biY

m_LocalRotation: (0, 0, 0)
m_LocalPosition: (0, 0.6, -2.05)
m_LocalScale: (0.8, 1.2, 0.1)
playing:False
paused:False
compiling:False
scene:Assets/Scenes/Workshop.unity
dirty:False
play_epoch:0
world_ready:False
```

</details>

<details markdown="1">
<summary>Attach rotation and measure it in Play Mode</summary>

Attach DemoSpinner to Turntable, run the scene and read its rotation twice. Stop Play Mode.

```sh
ubiome manage_component path=/Turntable type=DemoSpinner action=add
```

```text
Added: DemoSpinner. Components: MeshFilter,BoxCollider,MeshRenderer,DemoSpinner
[next: list_components]
```

```sh
ubiome editor action=save
```

```text
Exit code 1
error: editor: VALIDATION: Unknown action 'save'. Valid: state|mutation_mode|play|pause|stop|select|project_path.
```

```sh
ubiome scene action=save
```

```text
Assets/Scenes/Workshop.unity
```

```sh
ubiome editor action=play
```

```text
requested
```

```sh
ubiome get_component path=/Turntable type=Transform fields=rotation
```

```text
m_LocalRotation: (0, 38.35, 0)
```

```sh
ubiome editor action=state
```

```text
playing:True
paused:False
compiling:False
scene:Assets/Scenes/Workshop.unity
dirty:False
play_epoch:1
world_ready:True
```

```sh
ubiome get_component path=/Turntable type=Transform fields=rotation
```

```text
m_LocalRotation: (0, 253.8, 0)
```

```sh
ubiome editor action=stop
```

```text
ok
```

```sh
ubiome editor action=state
```

```text
playing:False
paused:False
compiling:False
scene:Assets/Scenes/Workshop.unity
dirty:False
play_epoch:1
world_ready:False
```

</details>
