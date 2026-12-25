# CI Pitfalls & Lessons Learned

## 1. File moves require a full stale-path sweep

Moving a `.cs` file (e.g. `Editor/JsonHelper.cs` → `Editor/Primitives/JsonHelper.cs`) breaks:

- **`Tests~/` csproj** — `<Compile Include="../../Editor/X.cs" />` references
- **Python tests** — `Path("unity-plugin/Editor/X.cs")` hardcoded paths in `scripts/tests/`
- **Golden files** — `server/tests/golden/registration.txt` if required/optional changed
- **AI/ docs** — stale file paths in architecture/structure docs

**Checklist after any file move:**
```bash
# Find all references to the old path
grep -rn "Editor/OldName.cs" unity-plugin/Tests~/ server/tests/ scripts/tests/ AI/ --include="*.py" --include="*.cs" --include="*.csproj" --include="*.md"
```

## 1b. Python scripts in scripts/ may be test-imported via sys.path

`scripts/decisions_golden.py`, `dsl_golden.py`, `dsl_content_lock.py`, `playtest_oracle.py` are imported by tests through the `pythonpath` setting in `server/pyproject.toml` (`playtest_oracle.py` by `scripts/tests/`). They look like orphans (no YAML reference) but are NOT movable.

**Before moving any script, also check:**
```bash
grep -rn "import <module_name>\|from <module_name>" server/tests/ scripts/tests/ --include="*.py"
```

## 1c. scripts/dev/ convention

`scripts/dev/` holds true orphan scripts — not referenced by CI YAML, not imported by tests, not in sys.path. Currently: `check_relay_schema.py`, `create_sonar_sln.py`, `dedup_sln.py`, `export_agent_schema.py`.

A script referenced only in a test error message string (not an import) counts as orphan.

## 2. Never edit generated files

Edit the source under `dsl/`, then run `scripts/dsl.sh generate && scripts/dsl.sh check`
(needs `BIOME_DSL_ROOT`, see [`dsl/README.md`](../dsl/README.md#checks)).
`generate` also refreshes `dsl/content-lock.json`. These tests fail on stale or
hand-edited output without Node:

| Test | What it checks |
|------|---------------|
| `test_dsl_fresh` | banner sha256 matches source file hash |
| `test_dsl_content_lock` | file hash matches `dsl/content-lock.json` |
| `test_toolmeta_vs_golden` | ToolMeta required/optional matches `registration.txt` |

If a command's required or optional parameters change, update
`server/tests/golden/registration.txt`.

## 3. Unity Library cache key must include C# sources

`unity-tests.yml` caches `Library/ScriptAssemblies` with other `Library` folders. If the cache key doesn't hash `.cs` files, a cached stale DLL survives even when source changed → tests run old code.

**Current key** (hashes Editor and test-project sources, not `unity-plugin/Runtime/` or `unity-plugin-reload/`):
```yaml
key: unity-library-${{ runner.os }}-${{ hashFiles('...packages-lock.json', '...ProjectSettings/**', 'unity-plugin/Editor/**/*.cs', 'unity-test-project/Assets/**/*.cs') }}
```

## 4. ArgContract changes test behavior

When a tool enters `ArgContract._enabled`, validation moves from the handler (throws `ArgumentException` → `Debug.LogWarning`) to `CommandValidator.Validate` (returns error JSON directly, no exception, no Warning log).

Tests that `LogAssert.Expect(LogType.Warning, ...)` for validation errors will break. Fix: assert on the JSON response instead.

## 5. DSL `ARG path str` blocks create actions

`ARG path str` (no DEFAULT) generates `RequireString` → throws on empty. Tools with `ACTION create` that don't need `path` in C# (they use `asset_path` or create new objects) must declare `ARG path str WIRE_OPTIONAL`: the public parameter stays required and C# reads it without requiring it.

Affected tools: `animation`, `particle`, `timeline`.

## 6. BODY wrapper lazy imports break mocks on Windows

`tools/generated/catalog_tools.py` BODY wrappers do `from .. import X as _biome_body_mod` at call time. On Windows, this lazy import can resolve to a different module object than what `monkeypatch` patched.

**Fix:** test the inner function directly (e.g. `_fetch_test_run_json`) instead of the BODY wrapper.

## 7. SonarCloud is external and non-blocking

`.github/workflows/ci-sonar.yml` uploads to SonarCloud, which judges its quality
gate outside the repository's tests. Treat that gate as advisory, not a merge
blocker.

## 8. jscpd baseline is pinned

`JSCPD_BASELINE_REF` in `ci-python.yml` is a pinned commit SHA. After bulk file moves or extractions that increase duplication count, bump the baseline to the commit that introduced the new clones.

**After squash merge:** the baseline SHA from the feature branch disappears from master history. Update `JSCPD_BASELINE_REF` to the squash merge commit SHA on master immediately after merge.

## Workflows

| Workflow file | What it covers |
|---|---|
| `ci-python.yml` | ruff on `server/src`, `install` and `scripts`; server, installer and script tests (import boundaries run inside pytest); README facts; tool quality; jscpd |
| `ci-pure-dotnet.yml` | .NET tests under `unity-plugin/Tests~/` that need no Unity |
| `unity-tests.yml`, `unity-compat.yml`, `ci-conformance.yml` | Unity tests, version compatibility and conformance |
| `version-check.yml` | version and changelog mirror sync |
| `docs.yml` | tool schema page and strict MkDocs build |

See `.github/workflows/` for the rest (release, nightly, CodeQL, Sonar, C#
inspection, player playtests, mutation regression).
