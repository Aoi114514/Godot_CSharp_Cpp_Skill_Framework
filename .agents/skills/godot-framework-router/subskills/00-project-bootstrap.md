# Subskill 00: Day-0 Project Bootstrap, Solution Governance & Composition Root

## 1. Repository Layout Overview (`Src/` Game Engineering Standard)
```text
<RepoRoot>/
├── project-profile.yaml             # Project identity, intended SDK / framework & architecture defaults
├── Directory.Build.props            # Shared build defaults; verify effective properties after imports
├── Src/                             # First-party source code (strictly separated by language & layer)
│   ├── CSharp/
│   │   ├── Bootstrap/               # Composition Root: startup DI wiring & reverse-order Dispose()
│   │   ├── Presentation/            # Godot Node/Control view binders (.tscn) & MultiMesh visual bridges
│   │   ├── Logic/                   # Pure C# gameplay rules (Modular or domain-specific) & P/Invoke
│   │   ├── Data/                    # Blittable POD structs (Pack=4), immutable config DTOs, save snapshots
│   │   └── Utils/                   # Bundled utilities; allocation and thread contracts vary by type
│   └── Cpp/
│       ├── .gdignore                # Blocks Godot Editor from importing C++ sources & CMake build trees
│       ├── CMakeLists.txt           # C++20 build routing shared libs into assets/native/<platform>/
│       ├── ThirdParty/              # Vendored header-only or native C/C++ SDKs
│       └── Utils/NativeAbi/         # Shared ABI export macro, status codes & noexcept firewall
├── addons/                          # Godot Editor plugins (e.g., native_export_helper/)
├── assets/                          # Lowercase snake_case game resources (assets/<type>/<purpose>/)
├── Tests/                           # Tracked regression suites; keep .gdignore in place
└── Sandbox/                         # Ignored local experiments (legacy Test/ also ignored)
```

---

This is the compatible layout. `architecture.source_layout: systems` allows role-based organization (guide 01); create only needed directories. Keep existing ownership boundaries on adoption.

## 2. Two Supported Day-0 Initialization Workflows

For a review or initial inventory use **static inspection**, not initialization. This does not invoke MSBuild or require `primary_architecture` to be set:
```bash
python3 .agents/skills/godot-framework-router/scripts/init_project.py --status
```
`[PROFILE]` is intent, `[DECLARED]` is raw project XML (possibly conditional or unevaluated), and `[UNVERIFIED]` means the effective values are unknown. A zero exit with pending entries is **not** evidence of a build, launch or playable game. Multiple root projects require `--csproj Game.csproj`; the script does not guess from filenames or the first solution.

### Workflow A: Fresh framework checkout → game scaffold
When creating a game in a checkout with no root `project.godot` or `*.csproj`, use the requested project name. `--arch` is optional: keep the profile's chosen architecture, otherwise default to `Modular`. Accept custom names and preserve existing domain boundaries. `--init-git` is optional, only for an intended new repository.
```bash
python3 .agents/skills/godot-framework-router/scripts/init_project.py \
  --name "StarfrontTactics" --root-namespace Studio.Starfront
```
This deterministically generates:
1. `project.godot` (`config_version=5`, `dotnet/project/assembly_name`, `run/main_scene="res://assets/scenes/boot/app_bootstrap.tscn"`).
2. `GodotFramework.sln` + `GodotFramework.csproj` (default `Godot.NET.Sdk/4.7.2`, `net10.0`, `RollForward=LatestMajor`; compiler defaults in `Directory.Build.props`). `--assembly` and `--godot-version` override the new project defaults.
3. `Src/CSharp/Bootstrap/GameBootstrap.cs` + `assets/scenes/boot/app_bootstrap.tscn`.
4. `addons/native_export_helper/{plugin.cfg,NativeLibExportPlugin.cs}`; the **new** `project.godot` enables the plugin.
5. `git init -b main` + `git lfs install --local` (when `--init-git` is passed).

The game `RootNamespace` comes from `--root-namespace` or `project.root_namespace`. Bundled utilities retain `GodotFramework.Utils`. For trusted adoption the evaluated `RootNamespace` must agree across all three configurations and with any explicit expectation; adoption records it without renaming existing source.

### Workflow B: Adopting an Existing Godot Editor Project
1. Inspect the existing worktree and merge framework files deliberately, **never overwrite** the game's build configuration. Verify `Directory.Build.props` defaults and test exclusions: project properties and later imports can override them. Copying the file does **not** convert the project to .NET 10.
2. Use the static status first. **Only after trusting the project, imports and SDK sources**, opt into `dotnet msbuild -getProperty:... -getItem:Compile` (MSBuild 17.8+). Evaluation may load code and resolve SDK packages. No `Build` target is requested. Omit `--csproj` if there is exactly one root project.

   ```bash
   python3 .agents/skills/godot-framework-router/scripts/init_project.py --status --csproj MyGame.csproj --trust-msbuild
   python3 .agents/skills/godot-framework-router/scripts/init_project.py --name "MyGame" --csproj MyGame.csproj --trust-msbuild
   ```

3. Verify `[MSBUILD Debug]`, `ExportDebug` and `ExportRelease`: single `TargetFramework=net10.0`, Godot.NET.Sdk, consistent `AssemblyName` and SDK version. Unsupported or failed evaluation, a conflicting Godot assembly, or mismatched explicit `--assembly` / `--godot-version` expectations stop adoption **before scaffolding or profile changes**. Resolve intentionally and recheck; never silently retarget. A successful adoption records the evaluated assembly and SDK in the profile, not the `.csproj` stem or the editor's installed version.
   Check `[COMPILE ...] isolated_sources=0` in all three configurations **again after copying tests**. Root `Test/`, `Tests/` and `Sandbox/` sources in the evaluated game `Compile` list block adoption, including explicit includes. Preserve needed capture scripts in a separate test host before excluding them. This check cannot see items created inside build targets or custom export filters.
4. Existing `.csproj`, `.sln`/`.slnx`, `project.godot`, bootstrap and plugin files are preserved; missing scaffold files are added. If there is only `project.godot`, generation uses its configured assembly when available. **Check `run/main_scene` (including `uid://` references) and `[editor_plugins] enabled` in Godot.** A generated bootstrap scene does not replace an existing startup path; integrate the composition root manually and enable `native_export_helper` if needed. Check the solution references the selected project and the editor loads the correct DLL.
5. Build the actual game project, then exercise the intended entry scene in the matching .NET editor. Run the relevant regression and export checks separately; successful property evaluation only verifies the inspected settings, not other platforms, compiler switches or packaging.

---

## 3. Composition Root Lifecycle (`Src/CSharp/Bootstrap/`)
- **Composition root**: wire dependencies in `Src/CSharp/Bootstrap/GameBootstrap.cs`; do not register stateless operations as owned resources.
- **Initialization Order (`_Ready`)**: construct providers before consumers; e.g. configuration → simulation → views. Stop producers and drain in-flight tasks before destruction.
- **Shutdown Order (`_ExitTree` / `NotificationWMCloseRequest`)**: Reverse-order `Dispose()` on all registered `IDisposable` modules (deterministically freeing C++ `SafeNativeHandle` contexts) followed by `PrefabPoolUtil.ClearAll()`.
