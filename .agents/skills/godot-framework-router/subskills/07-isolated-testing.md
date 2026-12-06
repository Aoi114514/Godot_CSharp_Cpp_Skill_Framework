# Subskill 07: Isolated `Test/` Directory Specification (Untracked & Export-Safe)

## 1. Core Isolation Rules for `Test/`
All standalone class tests, algorithm verification harnesses, C++ memory-leak checks, benchmarks, and experimental Godot sandbox scenes MUST live exclusively inside the root **`Test/`** directory:

```text
Test/                            # Created locally on demand; NEVER tracked by Git!
├── .gdignore                    # Managed via scripts/toggle_test_gdignore.py
├── CSharpTests/                 # GodotFramework.Tests.csproj (.NET 10 xUnit + P/Invoke headless runner)
├── CppTests/                    # CMakeLists.txt (C++20 ASan + UBSan native test runners)
└── SandboxScenes/               # Isolated .tscn testbeds for prefab & MultiMesh stress testing
```

1. **Zero Git Tracking**: `/Test/` MUST always remain in `.gitignore`. Production files under `Src/` and `assets/` MUST NEVER reference anything inside `Test/` (enforced by `[GIT-04]` & `[LAYER-03]` in `verify_guardrails.py`).
2. **Testing `internal` Classes**: `[assembly: InternalsVisibleTo("GodotFramework.Tests")]` is pre-configured in root `Directory.Build.props`, allowing `Test/CSharpTests/GodotFramework.Tests.csproj` to test `internal` `Logic` and `Data` classes directly without exposing them publicly.

---

## 2. Three-Layer Build & Export Isolation Workflow

1. **MSBuild Multi-Project & Release Isolation (`Directory.Build.props` + `GodotFramework.csproj.tpl`)**:
   - `Test/CSharpTests/**` is **always excluded** from the root Godot game `.csproj` so xUnit test dependencies and `obj/` attributes never collide with Godot Editor builds.
   - When `Configuration == 'ExportRelease'`, all remaining `Test/**` and `addons/**` editor scripts are automatically stripped from the game assembly.
2. **Headless CLI Execution (Sub-Second Iteration)**:
   - **Scaffold Both C# & C++ Test Projects**:
     `python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode export --scaffold-tests`
   - **C++ ASan/UBSan Tests**: Build & run `Test/CppTests/CMakeLists.txt` (`ENABLE_ASAN=ON` by default) via `cmake -S Test/CppTests -B Test/CppTests/build && cmake --build Test/CppTests/build && ctest --test-dir Test/CppTests/build --output-on-failure`.
   - **C# Logic & P/Invoke Tests**: Run `dotnet test Test/CSharpTests/` directly from CLI without opening Godot Editor (`NativeLibraryResolver` detects headless mode safely and walks up to `assets/native/<os_arch>/`).
3. **Godot `.pck` Export Protection (`toggle_test_gdignore.py`)**:
   - Before testing interactive `.tscn` scenes in `Test/SandboxScenes/` inside Godot Editor:
     `python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode editor`
   - Before exporting a release build (or after sandbox testing finishes):
     `python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode export`
