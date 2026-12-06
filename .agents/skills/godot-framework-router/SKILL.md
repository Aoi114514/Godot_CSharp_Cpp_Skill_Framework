---
name: godot-framework-router
description: Master directory and on-demand routing skill for this Godot 4.7+ C# (.NET 10 LTS / C# 14) + C++20 (P/Invoke) game framework (`Src/` layout). Load ONLY this skill initially on every conversation turn, then selectively read matching subskills, registries, and templates as needed.
---

# Godot C# (.NET 10) + C++20 Framework — Master Directory & Router Skill (v1.2)

## Core Operating Principle (Zero Context Bloat)
This skill acts as a **lightweight routing table**. **NEVER** preload all files in `subskills/` or `templates/` at once.
- Paths starting with `subskills/`, `references/`, `templates/`, or `scripts/` resolve relative to `.agents/skills/godot-framework-router/`.
- Paths starting with `Src/`, `assets/`, `addons/`, or `project-profile.yaml` resolve relative to the **repository root**.

---

## Step 1: Mandatory Pre-Flight Checks (Run Before Planning or Writing Code)

1. **Verify Project Bootstrap & Primary Architecture**:
   - Inspect `project-profile.yaml` at the repository root.
   - If bootstrapping a new project or `architecture.primary_architecture` is `"UNSET"`, **STOP IMMEDIATELY**, ask the user for project name / primary gameplay architecture (`ECS`, `Hybrid-DOD`, `MVP`, `MVVM`, `DDD`, `StateChart`), and read `subskills/00-project-bootstrap.md`.
   - Enforce **`Bootstrap -> Presentation -> Logic -> Data -> Utils`** unidirectional separation under `Src/` and **C# Main (.NET 10) + Pure C++20 P/Invoke (Scheme 2)** boundaries.
2. **Anti-Reinventing-the-Wheel Lookup**:
   - Before writing ANY helper, pool, math routine, native handle wrapper, ring buffer, or Godot validator, read `references/utility-registry.md` and reuse `Src/CSharp/Utils/` & `Src/Cpp/Utils/`.
3. **Module Interface Lookup**:
   - Before referencing another module, read `references/module-interface-catalog.md`. Cross-module calls MUST go exclusively through `I<ModuleName>Module.cs` or `<module_name>_api.h`.

---

## Step 2: On-Demand Subskill & Template Routing Table

Selectively read **ONLY** the subskill(s) and companion template(s) matching your current task scope:

| Task Scope / Trigger Condition | Subskill File to Read | On-Demand Template / Script / Registry |
| :--- | :--- | :--- |
| Day-0 project initialization, adopting an existing Godot C# solution, `Directory.Build.props`, or wiring `Src/CSharp/Bootstrap/` | `subskills/00-project-bootstrap.md` | `scripts/init_project.py`<br>`templates/project.godot.tpl`<br>`templates/GodotFramework.sln.tpl`<br>`templates/GodotFramework.csproj.tpl`<br>`templates/GameBootstrapTemplate.cs.tpl` |
| Creating modules/submodules, organizing `Src/` directories, 3-layer separation, or mapping user's primary architecture (`ECS`/`MVP`/`MVVM`/`DDD`/`StateChart`/`Hybrid-DOD`) | `subskills/01-architecture-layers.md` | `references/module-interface-catalog.md`<br>`templates/IModuleTemplate.cs.tpl` |
| Writing or reviewing **ANY** C# or C++ source code (strict `_camelCase` temporaries, `ALL_UPPER_SNAKE_CASE` constants/enums, comments, zero-GC hot paths) | `subskills/02-coding-naming-perf.md` | *(Enforced by `.editorconfig`, `Directory.Build.props` & `verify_guardrails.py`)* |
| Writing C++20 compute backends, `extern "C"` APIs, `.NET 10` `[LibraryImport]` bridges, `SafeHandle`, CMake targets, or native export addons | `subskills/03-cpp-pinvoke-safety.md` | `templates/CMakeLists.txt.tpl`<br>`templates/module_api.h.tpl`<br>`templates/NativeBridgeTemplate.cs.tpl`<br>`templates/NativeLibExportPlugin.cs.tpl`<br>`templates/native_export_plugin.cfg.tpl` |
| Creating or editing Godot `.tscn` scenes (2D/3D/UI/Boot), `[Export]` wiring, `PrefabPoolUtil`, or `MultiMesh` procedural containers | `subskills/04-godot-prefab-scene.md` | `templates/prefab_node3d.tscn.tpl`<br>`templates/prefab_node2d.tscn.tpl`<br>`templates/prefab_control_ui.tscn.tpl`<br>`references/asset-manifest.md` |
| Organizing `assets/` (`configs`, `materials`, `fonts`, `models`, `textures`, `svg`), Blender `.glb` exports, external/AI art, or ThorVG `<svg>` | `subskills/05-asset-blender-svg.md` | `references/asset-manifest.md` |
| Extracting reusable infrastructure into `Src/CSharp/Utils/` or `Src/Cpp/Utils/` and preventing duplicate helpers | `subskills/06-utils-anti-reinvent.md` | `references/utility-registry.md` |
| Writing headless CLI unit tests (`dotnet test`), C++ ASan runners, or toggling `Test/.gdignore` for Editor vs. clean exports | `subskills/07-isolated-testing.md` | `scripts/toggle_test_gdignore.py`<br>`templates/GodotFramework.Tests.csproj.tpl`<br>`templates/CppTestsCMakeLists.txt.tpl` |

---

## Step 3: Post-Task Automated Verification & Registry Sync

1. **Sync Registries Bidirectionally**:
   - Added/modified a module contract? Update `references/module-interface-catalog.md`.
   - Added/extended a utility in `Src/*/Utils/`? Update `references/utility-registry.md`.
   - Added `.glb`, textures, `.svg`, config tables, or `.tscn` prefabs? Update `references/asset-manifest.md`.
2. **Ensure Export-Safe Test Isolation**:
   - Run `python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode export` before release packaging (`--mode editor` while testing `Test/SandboxScenes/`).
3. **Execute Static Guardrail Check**:
   - Run `python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py` and resolve all reported errors before finishing.
