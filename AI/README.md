# Developer documentation

Unity Biome MCP lets an MCP client, a terminal or an in-Editor chat inspect,
change and test an open Unity project. A Python server (`server/`) talks to a
Unity Editor package (`unity-plugin/`) over loopback TCP. An optional package
(`unity-plugin-reload/`) listens separately for recovery while the main assembly
cannot load.

`AI/` is the implementation reference for developers and coding agents. It records
current contracts and invariants. User workflows belong in `docs/`, and exhaustive
public tool parameters are generated in `docs/tools-schema/`.

## Where things live

| Path | Content |
|---|---|
| `server/` | Python MCP server, CLI, chat relay and their tests |
| `unity-plugin/` | Main Unity package: listener, command dispatch, Editor UI, C# tests |
| `unity-plugin-reload/` | Independent reload-recovery package |
| `dsl/` | Tool catalog, shared decisions and other generator sources |
| `scripts/`, `.github/` | Generators, checks, release and CI |
| `unity-test-project/` | Unity project for integration tests |

[`structure.md`](structure.md) maps ownership in detail.

## Generated: do not edit

Change the source, then run the generator.

| Output | Source and command |
|---|---|
| `server/src/unity_mcp/generated/`, `tools/generated/`, `decisions/generated/`, `config/generated/` (under `server/src/unity_mcp/`) | `dsl/`, `scripts/dsl.sh generate` |
| `unity-plugin/Editor/Generated/`, `Editor/Chat/CLI/Generated/`, `Runtime/Playtest/Core/Generated/`, `Editor/Primitives/ToolActions.g.cs`, `Editor/TestRuns/TestRunEnums.g.cs`, `unity-plugin/Tests~/ChatTurn/Generated/` | `dsl/`, `scripts/dsl.sh generate` |
| `dsl/content-lock.json`, `dsl/decisions/*.json`, the verb table in [`playtest-dsl.md`](playtest-dsl.md), the catalog region of `docs/tools/index.md` | `dsl/`, `scripts/dsl.sh generate` |
| `server/tests/conformance/generated/` | `scripts/gen_conformance.py` |
| `docs/tools-schema/index.md` | `scripts/export_tools.py`, `scripts/generate_schema_page.py` |
| Stats and changelog blocks in the root `README.md` | `scripts/update_readme.py` |
| `unity-plugin/CHANGELOG.md` | `scripts/sync_changelog.py` |

## Commands

Setup needs Git 2.14+, Python 3.14+ and, for Unity tests, Unity 6000.0+. Run from
the repository root unless the line says otherwise.

```bash
python install.py setup
server/.venv/bin/python install.py doctor
```

Tests that need no Unity:

```bash
(cd server && PYTHONWARNDEFAULTENCODING=1 .venv/bin/python -m pytest tests/ -m "not live and not monkey" -q)
PYTHONWARNDEFAULTENCODING=1 server/.venv/bin/python -m pytest install/tests/ -q
PYTHONWARNDEFAULTENCODING=1 server/.venv/bin/python -m pytest scripts/tests/ -q
```

Unity tests, with `unity-test-project` open in the Editor:

```bash
server/.venv/bin/python run_unity_tests.py EditMode --project unity-test-project
```

Gates:

```bash
pip install nox         # once; the lint session also needs uv
nox -s preflight        # lint, Python tests, README, version and skills checks
nox -s docs_build       # mkdocs build --strict
scripts/dsl.sh check    # generated files; needs BIOME_DSL_ROOT, see dsl/README.md
```

After a change to documentation only:

```bash
server/.venv/bin/python -m pytest scripts/tests/test_documentation_contracts.py scripts/tests/test_client_skills.py -q
```

[`testing.md`](testing.md) owns test selection and evidence rules.
[`CONTRIBUTING.md`](../CONTRIBUTING.md) lists what to run for each kind of change.

## Known limits

- The listeners bind to loopback and have no authentication. Any local process that
  reaches the port can send commands. See [`SECURITY.md`](../SECURITY.md).
- `execute_code` defaults to `AllowAll`, which skips the pattern scan. The scan is
  not a sandbox.
- Unity Undo and atomic batches revert only Undo-recorded changes, not files,
  assets, packages or external processes.
- Read-only mode has two switches: `UNITY_MCP_READ_ONLY=1` for the Python server
  and `readOnly` in `ProjectSettings/MCPSettings.json` for the Unity listener.
- The main and chat listeners each accept up to eight clients.
- Source Patch (mutation mode) is optional and experimental. Its recorded
  qualification does not cover the current baseline.

Known defects in the current source:

- Python does not find the reload listener's port file. C# writes
  `{pid}.reload-port` containing the port; Python reads `{port}.reload-port`
  containing the PID, and its stale-file sweep can delete the C# file.
- `config/resolver.find_port()` returns the PID from a port file instead of the
  port. `install.py version` uses it when `--port` is omitted.
- `await_compile` does not parse the three-field `compile_status` reply. Without a
  tracked sync cycle it can report a clean compile while Unity is still compiling.

## Which file owns what

| Fact | Owner |
|---|---|
| System boundaries, cross-language invariants, failure handling | [`architecture.md`](architecture.md) |
| Repository layout and ownership | [`structure.md`](structure.md) |
| Rules for adding or changing a tool | [`api-design-standards.md`](api-design-standards.md) |
| `ToolSpec` fields, categories, tiers, deferred schemas | [`tools-reference.md`](tools-reference.md) |
| Python server: startup, middleware, resources, plugins | [`mcp-server.md`](mcp-server.md) |
| TCP framing, handshake, heartbeat, retry, ports, state files | [`tcp-bridge.md`](tcp-bridge.md) |
| Connection tools, port discovery order, client labels, health checks | [`connection-tools.md`](connection-tools.md) |
| Batch format, error modes, atomic mode | [`batch.md`](batch.md) |
| Test policy and verification | [`testing.md`](testing.md) |
| CI pitfalls and workflows | [`ci.md`](ci.md) |
| Python conventions | [`python-guidelines.md`](python-guidelines.md) |
| Sync contract and its dated Unity research | [`reload-reference.md`](reload-reference.md) |
| Roslyn preflight, code execution, compile waiting | [`code-intel.md`](code-intel.md) |
| Chat relay and providers | [`agent-chat.md`](agent-chat.md) |
| Chat window rendering and chips | [`chat-view.md`](chat-view.md) |
| Hierarchy and component text formats | [`hierarchy-serializer.md`](hierarchy-serializer.md) |
| Scene search | [`search.md`](search.md) |
| Play Mode and playtest tools | [`runtime-playtest.md`](runtime-playtest.md) |
| Playtest script grammar | [`playtest-dsl.md`](playtest-dsl.md) |
| Playtest Composer window | [`playtest-composer.md`](playtest-composer.md) |
| Assets, materials, prefabs, project settings | [`assets.md`](assets.md) |
| Reference analysis and remapping | [`references.md`](references.md) |
| uGUI and UI Toolkit tools | [`ui.md`](ui.md) |
| Editor UI engineering standard | [`ui-style.md`](ui-style.md) |
| Editor menu and chrome | [`menu.md`](menu.md) |
| Animation clips | [`animation.md`](animation.md) |
| Animator Controllers | [`animator-controller.md`](animator-controller.md) |
| Particle systems | [`particles.md`](particles.md) |
| Timeline | [`timeline.md`](timeline.md) |
| Shaders | [`shaders.md`](shaders.md) |
| Spatial queries | [`spatial.md`](spatial.md) |
| Scene regions and annotations | [`region-tool.md`](region-tool.md) |
| Intent tools | [`intent-tools.md`](intent-tools.md) |
| Saved skills, templates, snapshots | [`session-skills.md`](session-skills.md) |
| Historical Source Patch release evidence | [`source-patch-release-evidence.md`](source-patch-release-evidence.md) |

Update the smallest canonical document that owns the changed contract. Link to it
from secondary documents instead of copying tool lists or workflows.
