# Subskill 00: Day-0 Project Bootstrap, Solution Governance & Composition Root

## 1. Repository Layout Overview (`Src/` Game Engineering Standard)
```text
<RepoRoot>/
├── project-profile.yaml             # Project identity, Godot 4.7.2 + .NET 10 targets & architecture gate
├── Directory.Build.props            # Shared .NET 10 / C# 14 compiler, unsafe, Roslyn style & Test/Export isolation
├── Src/                             # First-party source code (strictly separated by language & layer)
│   ├── CSharp/
│   │   ├── Bootstrap/               # Composition Root: startup DI wiring & reverse-order Dispose()
│   │   ├── Presentation/            # Godot Node/Control view binders (.tscn) & MultiMesh visual bridges
│   │   ├── Logic/                   # Pure C# gameplay rules (ECS/MVP/MVVM/DDD/StateChart/Hybrid-DOD) & P/Invoke
│   │   ├── Data/                    # Blittable POD structs (Pack=4), immutable config DTOs, save snapshots
│   │   └── Utils/                   # Pre-implemented zero-GC engine & native interop infrastructure
│   └── Cpp/
│       ├── .gdignore                # Blocks Godot Editor from importing C++ sources & CMake build trees
│       ├── CMakeLists.txt           # C++20 build routing shared libs into assets/native/<platform>/
│       ├── ThirdParty/              # Vendored header-only or native C/C++ SDKs
│       └── Utils/NativeAbi/         # Shared ABI export macro, status codes & noexcept firewall
├── addons/                          # Godot Editor plugins (e.g., native_export_helper/)
├── assets/                          # Lowercase snake_case game resources (assets/<type>/<purpose>/)
└── Test/                            # Untracked local sandbox (managed via toggle_test_gdignore.py)
```

---

## 2. Two Supported Day-0 Initialization Workflows

Before scaffolding gameplay modules, inspect readiness via:
```bash
python3 .agents/skills/godot-framework-router/scripts/init_project.py --status
```
If `primary_architecture` (or `project_name` when bootstrapping a game) is `"UNSET"`, **ask the user first**, then run `init_project.py`:

### Workflow A: Fresh Repository Bootstrap (Empty Folder -> Playable Godot Project)
When no `project.godot` or `*.csproj` exists at the repository root:
```bash
python3 .agents/skills/godot-framework-router/scripts/init_project.py \
  --name "<ProjectName>" \
  --arch "<ECS|MVP|MVVM|DDD|StateChart|Hybrid-DOD>" \
  --init-git
```
This deterministically generates:
1. `project.godot` (`config_version=5`, `dotnet/project/assembly_name`, `run/main_scene="res://assets/scenes/boot/app_bootstrap.tscn"`).
2. `GodotFramework.sln` + `GodotFramework.csproj` (`Godot.NET.Sdk/4.7.2`, `net10.0`, `C# 14.0`, `RollForward=LatestMajor`, governed by root `Directory.Build.props`).
3. `Src/CSharp/Bootstrap/GameBootstrap.cs` + `assets/scenes/boot/app_bootstrap.tscn`.
4. `addons/native_export_helper/{plugin.cfg,NativeLibExportPlugin.cs}`.
5. `git init -b main` + `git lfs install --local` (when `--init-git` is passed).

### Workflow B: Adopting an Existing Godot Editor Project
If the user already created `project.godot`, `<MyGame>.sln`, and `<MyGame>.csproj` via Godot Editor (*Project -> Tools -> C# -> Create C# Solution*):
1. Run the same `init_project.py --name "<MyGame>" --arch "<Arch>"` command—it **preserves** the existing `project.godot`, `<MyGame>.sln`, and `<MyGame>.csproj`, recording `assembly_name` in `project-profile.yaml`.
2. Because root **`Directory.Build.props`** is automatically imported by MSBuild into every `.csproj`, `net10.0`, `C# 14.0`, `AllowUnsafeBlocks`, `Nullable`, `EnforceCodeStyleInBuild`, `InternalsVisibleTo("GodotFramework.Tests")`, and `Test/` / `Src/Cpp/` exclusions apply **automatically**!

---

## 3. Composition Root Lifecycle (`Src/CSharp/Bootstrap/`)
- **Why `Bootstrap/` Exists**: Because concrete `Logic` and `Data` implementations are `internal` and `Logic` never inherits `Godot.Node`, `Src/CSharp/Bootstrap/GameBootstrap.cs` acts as the **single Composition Root**.
- **Initialization Order (`_Ready`)**: `Data` config/repositories ──▶ `Logic` systems & C++ bridges ──▶ `Presentation` scene coordinators.
- **Shutdown Order (`_ExitTree` / `NotificationWMCloseRequest`)**: Reverse-order `Dispose()` on all registered `IDisposable` modules (deterministically freeing C++ `SafeNativeHandle` contexts) followed by `PrefabPoolUtil.ClearAll()`.
