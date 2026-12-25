# Deep Reference Analysis and Remapping

## Overview
Track and remap ObjectReferences within scenes. Provides outgoing reference analysis, reverse search, and automatic/explicit remapping.

## Architecture (for Architect)
- `ReferenceHelper.cs` — outgoing and reverse reference traversal
- `RemapReferencesHelper.cs` — reference remapping
- Three entry points: `GetReferences` (outgoing), `FindReferencesTo` (reverse), `RemapReferences` (mutate)
- Data flow:
  1. MCP client calls `references(action="get", path=...)` → Python → C# CommandRouter → ReferenceHelper.GetReferences
  2. Returns text grouped as `path [Component]` with `  property: target #id relation` lines (`find_to` returns `path [Component].field` lines and `found: N`)
  3. For remapping: `references(action="remap", source=..., target=..., mappings=...)` replaces matching refs
- RefEntry struct contains: ComponentType, PropertyPath, ReferencedPath, Relation, ReferencedId, ReferencedObject
- Relation types: `"self"`, `"child"` (in hierarchy), `"parent"`, `"sibling"` (same root), `"external"` (different root), `"asset"` (Material/Texture), `"null"`
- Cycle protection: `HashSet<GameObject> visited` tracks processed objects
- Constraints: MAX_SCAN = 5000 objects, MAX_ARRAY = 100 array elements per field

## Implementation Notes (for Developer)

**Data storage:**
- RefEntry is struct, not persisted — generated on-the-fly during traversal
- Visited set prevents infinite loops when objects reference each other
- Undo.RecordObject called before any remap mutation

**Key constraints:**
- Scene traversal capped at 5000 objects (for find_references_to)
- Array elements capped at 100 per field (safety limit)
- Asset references are left unchanged and not reported
- Scene references with no mapping are counted as `kept`
- A missing remap target prints `property: old -> new miss` and counts as an error; output ends `remapped: N, kept: N, errors: N`
- `ReferenceHelper` output includes the referenced path plus a process-local
  `#<unsigned-decimal>` instance ID. Treat it as transient and prefer paths for
  durable examples. Other tools print the same decimal ID; `$<hex>` is only accepted as input. See
  [`AI/hierarchy-serializer.md`](hierarchy-serializer.md#boundaries)
  for the format boundaries.

**Edge cases:**
- Null references → `fieldName: null`
- Cyclic references → visited set prevents infinite recursion
- Arrays of object references are listed as `name[index]` (first 100); references inside arrays of structs or classes are **not** reported or remapped
- Deleted targets in a mapping → the line ends in `miss`

**MCP Tools:**
- `references(action, path, children, depth, source, target, mappings)` — outgoing/reverse/remap reference analysis
- `validate_references(path, depth, verbose, ignore_optional)` — deep ObjectReference integrity check
  - `verbose=true` includes [OK] lines (off by default to save tokens)
  - `ignore_optional` is accepted but has no effect in this version; fields marked `[AllowNull]` are always skipped
  - Returns JSON: `missing_refs`, `errors`, and `details` text with `[ERROR]` / `[MISSING]` lines

**API (Python tools / C# commands):**
```
references(action="get", path=path, children=false, depth=1)
  → text: outgoing refs from path

references(action="find_to", path=path)
  → reverse search: all objects in scene referencing path

references(action="remap", path=source, source=source, target=target, mappings=null)
  → rewrites references held by components on the target object (not its children)
  → a reference to source (or below it) is moved to the same path under target
  → mappings: "old=new\nold2=new2" overrides the prefix rule
  → returns one line per remapped or missing reference, then the counts

set_component_property ObjectReference inputs:
  → prefer null or /path; transient $hex and legacy #decimal forms are accepted by compatible resolvers
```

## Code Locations
- Python: `server/src/unity_mcp/tools/batch.py` (`references`, `validate_references`)
- C#: `unity-plugin/Editor/ReferenceHelper.cs` and `RemapReferencesHelper.cs`
- C# Router: `unity-plugin/Editor/CommandRouter.MediaHandlers.cs` (`ExecReferencesConsolidated`)
- C# ObjectManager: `unity-plugin/Editor/Core/Scene/ObjectManager.cs` (set_component_property)
- C# ComponentSerializer: [`unity-plugin/Editor/Core/Scene/ComponentSerializer.cs`](../unity-plugin/Editor/Core/Scene/ComponentSerializer.cs) (ObjectReference output)
- Tests: see [Tests](#tests)

## Tests

- `server/tests/tools/test_server_references.py` verifies the public wrappers.
- `unity-plugin/Editor/Tests/ReferenceHelperTests.cs` covers traversal and
  multi-scene relation classification.
- `unity-plugin/Editor/Tests/ValidateReferencesHelperTests.cs` covers integrity
  diagnostics.
- Use [`AI/testing.md`](testing.md) for current commands and acceptance policy.
## Review Checklist (for Reviewer)
- [ ] Security: Undo.RecordObject called before mutations
- [ ] Performance: MAX_SCAN and MAX_ARRAY limits prevent hangs on large scenes/arrays
- [ ] Token efficiency: RefEntry struct serialized compactly, minimal output
- [ ] Edge cases: Cycles tested, null refs handled, assets skipped in remap
- [ ] Undo/Redo: All mutations recordable via Edit→Undo
- [ ] Type safety: ObjectReference deserialization correct (null/id/path)

## Chat Interactive References

References in chat replies are clickable links (click to navigate, Alt+click to add
to context). The implementation is described in [`AI/agent-chat.md`](agent-chat.md);
no MCP tool is involved.

## Related
- Scene-reference preflight (`resolve_scene_refs`, `lint_scene_refs`): [`AI/runtime-playtest.md`](runtime-playtest.md)
- `auto_wire` fills null ObjectReference fields by matching name or type; `dry_run=True` previews
- Consumer editing workflow: `unity-plugin/ClientSkills/skills/unity-csharp-editing/SKILL.md`
- Knowledge: [`AI/architecture.md`](architecture.md) (CommandRouter routing)
- Knowledge: [`AI/batch.md`](batch.md) (batch remapping pattern)
- Knowledge: [`AI/agent-chat.md`](agent-chat.md) (Chat interactive refs implementation)
