# Unity Biome MCP in the terminal

Install the CLI and editor plugin using the [project README](https://github.com/german-krasnikov/unity-biome-mcp#read-your-scene-from-the-terminal). Open the included test project, then open `Assets/Scenes/SampleScene.unity`. These read-only commands ran against Unity 6000.0.83f1. Object references change between editor sessions.

<details markdown="1">
<summary>Watch the terminal session</summary>

![Five Unity CLI tasks](../assets/terminal-demo.svg)

</details>

<details markdown="1">
<summary>Watch the illustrated Claude Desktop conversations</summary>

![Five illustrated conversations using the same results](../assets/chat-demo.svg)

</details>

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
