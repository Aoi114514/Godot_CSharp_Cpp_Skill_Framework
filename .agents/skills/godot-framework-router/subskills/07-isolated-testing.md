# Subskill 07: Versioned tests and local sandboxes

## What belongs where

- **`Tests/` is versioned.** Commit regression sources and `Tests/.gdignore`. Do not remove this marker, even for an editor session. Keep production dependencies one-way: no references from `Src/`, `assets/` or runtime plugins to tests or local experiments.
- `Tests/CSharpTests/` contains the .NET 10 xUnit suite, including ring-buffer wraparound and exact-length buffer rentals. `GodotFramework.Tests` has access to game internals via `Directory.Build.props`. Exercise pure code here; do not call APIs that need a running Godot engine.
- `Tests/CppTests/` contains a C++20 CMake project. `add_test` registers checks for real ABI status and exception handling. Every new test executable needs a registration and a nonzero failure exit, including under `NDEBUG`.
- `Tests/Framework/` contains Python regression tests for framework tooling. `Sandbox/` is for **untracked** experiments, e.g. `Sandbox/SandboxScenes/`. Legacy `Test/` stays ignored. Review and port reusable cases from it manually; do not delete or overwrite local work.

## Execute and report

Run from the repository root with Python 3.10+, a .NET 10-capable SDK and runtime, CMake/CTest 3.22+ and a C++20 compiler. The first managed restore needs NuGet or a populated package cache.

```sh
python3 .agents/skills/godot-framework-router/scripts/run_tests.py
python3 .agents/skills/godot-framework-router/scripts/run_tests.py --suite csharp
python3 .agents/skills/godot-framework-router/scripts/run_tests.py --suite cpp --asan
python3 -m unittest discover -s Tests/Framework -v
```

- Default `--suite all` runs **both** suites. `--asan` is opt-in for GCC/Clang with ASan and UBSan runtimes. A plain run is not sanitizer evidence.
- The runner discovers a sole `Tests/CSharpTests/*.csproj`. With multiple test projects use `--test-project MyGame.Tests.csproj` per suite. If a custom assembly needs internals, align `InternalsVisibleTo` with its effective assembly name. `--project` selects the separate game project.
- With no root `.csproj`, xUnit links the shipped memory-pool source directly. This verifies the utility, **not** a game build. With one root `.csproj`, the test project references that assembly automatically. With multiple root projects pass `--project "My Game.csproj"`; never select the first glob match silently. For a runtime compatibility check on a .NET 11-only host, `DOTNET_ROLL_FORWARD=Major` may be set for the command. Record the actual runtime; this does not replace a .NET 10 run.
- The runner prints executed, passed and failed counts from fresh TRX and CTest JUnit reports under `Tests/TestResults/`. Missing reports, process failures and zero executed cases (including all skipped) fail the run. Report exact commands, counts, failures and untested paths. Add regression cases for changed behavior; passing utility tests alone says nothing about scene loading, visuals or gameplay.

## Moving a real suite

Preserve the existing test projects, headers, fixtures and CMake registrations. Do not replace them with template examples. Run both versions against the same game revision and a freshly built backend. Keep reports outside the source tree. Repeat trusted bootstrap status after migration, then run `python3 .agents/skills/godot-framework-router/scripts/compare_tests.py before.trx after.trx` and repeat with the two CTest XML reports. Require both process exit codes and reports to pass. Missing or newly skipped pass names fail even at equal totals. Check renamed tests manually. A single CTest registration can hide many internal checks: compare their logs separately. See `docs/migration-v2.md`.

## Editor and release isolation

```sh
python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode status
python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode editor
# After the interactive session, before packaging:
python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode export
python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py
```

`editor` opens only `Sandbox/` by removing its empty marker. `export` creates the local marker and also hides legacy `Test/` if present. `--scaffold-tests` is obsolete and never generates or migrates projects. A `.gdignore` controls Godot scanning; verify the actual export preset and archive separately, especially custom filters and export plugins.

Root `Directory.Build.props` excludes `Tests/**`, `Sandbox/**` and `Test/**` from default game items in all configurations. Opening sandbox scenes does **not** compile local C# scripts into the game. Keep runtime `addons/` available; guard editor-only C# with `#if TOOLS`. Check adopted projects for explicit includes, overridden exclusions and old blanket `addons/**` removal via `dotnet msbuild Game.csproj -getItem:Compile -p:Configuration=ExportRelease` and repeat for `Debug` and `ExportDebug`.
