# Assets, Materials, Prefabs & Project Settings

Asset database CRUD, prefab lifecycle, material configuration, ScriptableObject management, project-wide settings.

## asset(action, path=None, type=None, name=None, folder=None, source=None, dest=None, prop=None, value=None, recursive=False, labels=None, output=None, include_deps=True, content=None, class_name=None, path_only=False)

**Write.** Asset database operations with import/export.

### Actions

| Action | Purpose | Required Params | Example |
|--------|---------|-----------------|---------|
| find | Search assets (200 results max) | at least one of type, name, folder, labels | `asset("find", name="PlayerMesh", folder="Assets/Meshes")` |
| get_info | Read asset metadata | path | `asset("get_info", path="Assets/Models/Player.fbx")` |
| create | Create `Folder`, `Material`, `PhysicMaterial`, `AnimatorController` or `ScriptableObject` | type, path; `class_name` for ScriptableObject | `asset("create", type="Material", path="Assets/NewMat.mat")` |
| move | Relocate asset + .meta | source, dest (both Assets/ paths) | `asset("move", source="Assets/A.prefab", dest="Assets/Prefabs/A.prefab")` |
| validate_move | Test move without executing | source, dest; optional `path_only` | `asset("validate_move", source="Assets/Old/X.cs", dest="Assets/New/X.cs")` |
| duplicate | Copy asset | source, dest | `asset("duplicate", source="Assets/Material.mat", dest="Assets/MaterialCopy.mat")` |
| delete | Remove asset | path | `asset("delete", path="Assets/Temp.prefab")` |
| get_dependencies | List dependencies | path, recursive (bool) | `asset("get_dependencies", path="Assets/Scene.unity", recursive=True)` |
| find_dependents | Find assets that reference an asset | path | `asset("find_dependents", path="Assets/Player.mat")` |
| import_settings | Read (no `value`) or set an importer property | path; prop = importer property name | `asset("import_settings", path="Assets/Mesh.fbx", prop="animationType", value="Human")` |
| export_package | Serialize to .unitypackage | path, output (filesystem path), include_deps (bool) | `asset("export_package", path="Assets/MyFeature", output="/tmp/export.unitypackage", include_deps=True)` |
| import_package | Load .unitypackage | path (filesystem) | `asset("import_package", path="/tmp/export.unitypackage")` |
| read_text | Read a text asset | path | `asset("read_text", path="Assets/Config.json")` |
| write_text | Write a text asset with change capture | path, content | `asset("write_text", path="Assets/Config.json", content="{}")` |
| reimport | Force asset reimport | path | `asset("reimport", path="Assets/Config.json")` |

**Batch find:**
```python
await asset("find", type="Material", folder="Assets/UI", labels="hud,animated")
```

**Recursive operations:**
```python
await asset("get_dependencies", path="Assets/", recursive=True)
```

---

## material(action, path=None, object_path=None, shader=None, prop=None, value=None, source=None, targets=None, slot=None, filter=None, target=None)

**Write.** Material asset operations + runtime material assignment.

### Actions

| Action | Purpose | Required Params | Example |
|--------|---------|-----------------|---------|
| create | Create material with shader | path, shader (name) | `material("create", path="Assets/NewMat.mat", shader="Standard")` |
| get | Read material properties | path OR object_path | `material("get", path="Assets/PlayerMat.mat")` |
| set | Modify material property | path OR object_path, prop, value | `material("set", path="Assets/Mat.mat", prop="_Color", value="1,0,0,1")` |
| set_fields | Batch property setting — multiple `prop=value` pairs | path, value (`\n`-separated `prop=value`) | `material("set_fields", path="Assets/Mat.mat", value="_Color=1,0,0,1\n_Glossiness=0.8")` |
| copy | Assign one material to other renderers | source (material asset or scene object), targets (comma-sep scene paths) | `material("copy", source="Assets/Base.mat", targets="Player,Enemy")` |
| list_properties | Enumerate all properties | path OR object_path | `material("list_properties", path="Assets/Mat.mat")` |
| list_slots | List Renderer material slots | object_path | `material("list_slots", object_path="/Player")` |
| list_shaders | List available shaders with optional name filter | filter (optional substring) | `material("list_shaders", filter="URP")` |
| get_errors | Return shader compilation errors | path (shader asset) | `material("get_errors", path="Assets/Shaders/Effect.shader")` |

**Shader lookup:**
```python
# Auto-find by name (case-sensitive)
await material("create", path="Assets/CustomMat.mat", shader="Standard")
await material("create", path="Assets/Unlit.mat", shader="Unlit/Color")
```

**Scene object reference:**
```python
# Get material from Renderer on scene object
await material("get", object_path="Player")
# Set property on that material
await material("set", object_path="Player", prop="_MainColor", value="0,1,0,1")
```

For `set`, `target="shared"|"instance"|"asset"` selects ownership. The default
is `shared`; use `instance` only when a scene-local material clone is intended.
`set` also accepts `prop="renderQueue"`, `prop="shader"`, and
`value="true"|"false"` to toggle a shader keyword.

---

## prefab(action, path=None, asset_path=None, base_path=None, variant_path=None, component=None, prop=None, value=None, add_component=None, remove_component=None, recursive=False, mode=None, scope=None, format=None, parent=None, child_path=None)

**Write.** Prefab save, variant creation, apply/revert, component management, prefab editing.

### Actions

| Action | Purpose | Required Params | Example |
|--------|---------|-----------------|---------|
| save | Save scene instance → prefab asset | path (scene), asset_path (destination) | `prefab("save", path="Player", asset_path="Assets/Prefabs/Player.prefab")` |
| create_variant | Make variant from base prefab | base_path, variant_path | `prefab("create_variant", base_path="Assets/Enemy.prefab", variant_path="Assets/Variants/EnemyFast.prefab")` |
| apply | Push instance changes → base prefab | path (scene instance) | `prefab("apply", path="Player")` |
| revert | Discard instance changes → base state | path (scene instance) | `prefab("revert", path="Player")` |
| get_overrides | List property modifications | path (scene instance) | `prefab("get_overrides", path="Enemy")` |
| unpack | Convert instance → normal GameObject | path (scene instance) | `prefab("unpack", path="SpawnedPrefab")` |
| instantiate | Instantiate a prefab in the active scene | asset_path; optional parent | `prefab("instantiate", asset_path="Assets/Enemy.prefab")` |
| edit | Modify prefab asset directly | asset_path, component, prop, value; optional child_path | `prefab("edit", asset_path="Assets/Prefabs/Player.prefab", component="Health", prop="MaxHP", value="200")` |
| edit (add component) | Add component to prefab asset | asset_path, add_component | `prefab("edit", asset_path="Assets/Prefabs/Player.prefab", add_component="Rigidbody")` |
| edit (remove component) | Remove component from prefab | asset_path, remove_component | `prefab("edit", asset_path="Assets/Prefabs/Player.prefab", remove_component="AudioSource")` |

**Two-step prefab creation:**
```python
# 1. Design in scene
await set_component_property(path="Player", component="Health", prop="MaxHP", value="100")
# 2. Save as prefab
await prefab("save", path="Player", asset_path="Assets/Prefabs/Player.prefab")
```

**Prefab editing without unpacking:**
```python
# Modify prefab asset directly
await prefab("edit", asset_path="Assets/Prefabs/Player.prefab", 
             component="Collider", prop="enabled", value="false")
```

`save` accepts `mode="new"|"overwrite"` (default `overwrite`), `revert` accepts
`scope="object"|"children"`, and `get_overrides` accepts
`format="text"|"structured"`.

---

## scriptable_object(action, path=None, type=None, prop=None, value=None, fields=None, filter=None)

**Write.** ScriptableObject CRUD + type discovery.

### Actions

| Action | Purpose | Required Params | Example |
|--------|---------|-----------------|---------|
| create | Create SO instance | type (C# class name), path (asset destination) | `scriptable_object("create", type="GameConfig", path="Assets/Config.asset")` |
| get | Read property | path | `scriptable_object("get", path="Assets/Config.asset")` |
| set | Modify property | path, prop, value | `scriptable_object("set", path="Assets/Config.asset", prop="difficulty", value="hard")` |
| list_types | SO type names (first 100; case-sensitive filter) | [filter] | `scriptable_object("list_types", filter="Config")` |
| find | Find SOs of type | type | `scriptable_object("find", type="GameConfig")` |

`create` and `set` also accept newline-separated `fields="a=1\nb=2"`; `set` takes
either `prop`+`value` or `fields`. `get` accepts a comma-separated `fields` filter.

**Type discovery:**
```python
# List all ScriptableObject subclasses
await scriptable_object("list_types")

# Filter by substring
await scriptable_object("list_types", filter="Preset")
```

---

## project_settings(action, target, prop=None, value=None, index=None, build_target=None)

**Write-idempotent.** Project-wide settings: tags, layers, sorting layers,
quality, physics, time, player, graphics, audio, and input.

### Targets & Properties

| Target | Purpose | Get Example | Set Example |
|--------|---------|-------------|-------------|
| tags | Tag list | `project_settings("get", target="tags")` | `project_settings("set", target="tags", prop="add", value="Enemy")` |
| layers | Layer list | `project_settings("get", target="layers")` | `project_settings("set", target="layers", index=8, value="Pickups")` (index ≥ 6) |
| sorting_layers | Sorting layer list | `project_settings("get", target="sorting_layers")` | read-only |
| quality | QualitySettings (presets) | `project_settings("get", target="quality")` | `project_settings("set", target="quality", prop="currentLevel", value="2")` |
| physics | Physics settings | `project_settings("get", target="physics")` | `project_settings("set", target="physics", prop="gravity", value="0,-9.81,0")` |
| time | Time settings | `project_settings("get", target="time")` | `project_settings("set", target="time", prop="fixedDeltaTime", value="0.02")` |
| player | Player settings | `project_settings("get", target="player")` | `project_settings("set", target="player", prop="bundleVersion", value="1.2.0")` |
| graphics | Graphics settings | `project_settings("get", target="graphics")` | Action-specific property/value |
| audio | Audio settings | `project_settings("get", target="audio")` | read-only |
| input | Input axes | `project_settings("get", target="input")` | read-only |

`graphics` `set` accepts `colorSpace` or a static `GraphicsSettings` property.

Changing `player` property `ScriptingBackend` takes `build_target`
(for example `iOS` or `Android`; default `Standalone`).

**Batch tag/layer setup:**
```python
# Add multiple tags
for tag in ["Player", "Enemy", "Projectile"]:
    await project_settings("set", target="tags", prop="add", value=tag)
```

---

## material_audit(action="summary", platform=None)

**Read-only.** Scene-wide material and texture audit. Actions: `summary`,
`materials`, `textures`, `duplicates`, `compression`, `recommendations`. `platform`
(`Android|iOS|Standalone|Default`) selects the compression check.

---

## Integration Patterns

**One-shot prefab creation:**
```python
# Design object in scene
await create_node(name="Player", parent="/", components="Rigidbody,Health")
await set_component_property(path="Player", component="Health", prop="MaxHP", value="100")

# Save → prefab
await prefab("save", path="Player", asset_path="Assets/Prefabs/Player.prefab")

# Spawn an instance from the asset
await prefab("instantiate", asset_path="Assets/Prefabs/Player.prefab")

# Or derive a variant asset
await prefab("create_variant", base_path="Assets/Prefabs/Player.prefab",
             variant_path="Assets/Variants/BossPlayer.prefab")
```

**Material workflow:**
```python
# Create material asset
await material("create", path="Assets/Enemy.mat", shader="Standard")

# Configure it
await material("set", path="Assets/Enemy.mat", prop="_Color", value="1,0,0,1")

# Apply to scene objects
await material("copy", source="Assets/Enemy.mat", targets="Enemy1,Enemy2")
```

**ScriptableObject config:**
```python
# Create config asset
await scriptable_object("create", type="GameConfig", path="Assets/GameConfig.asset")

# Load + modify
await scriptable_object("set", path="Assets/GameConfig.asset", prop="difficulty", value="hard")
```

---

**See also:** `AI/tools-reference.md` (ASSETS ownership), `AI/batch.md` (batch
operations), and `unity-plugin/ClientSkills/skills/unity-assets-prefabs/SKILL.md`
(consumer workflow).
