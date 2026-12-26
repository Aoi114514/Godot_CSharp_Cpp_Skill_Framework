# Subskill 01: Three-Layer Separation, User Primary Architecture & Module Organization

## 1. Unidirectional Layer Hierarchy (`Src/`)
All code under `Src/` MUST obey strict top-down unidirectional dependency:
`Bootstrap` (Composition Root) ──▶ `Presentation Layer` ──▶ `Logic Layer` ──▶ `Data Layer` ──▶ `Utils`
Inner layers MUST NEVER reference outer layers (`Utils` knows nothing of domain layers; `Data` knows nothing of `Logic` or `Godot.Node`; `Logic` knows nothing of `Presentation` UI/Nodes; `Presentation` never references `Bootstrap`).

| Layer | Directory Root | Responsibilities & Allowed Dependencies | Strictly Forbidden |
| :--- | :--- | :--- | :--- |
| **Composition Root** (`Bootstrap`) | `Src/CSharp/Bootstrap/`<br>`assets/scenes/boot/` | • Startup dependency wiring (`Data -> Logic -> Presentation`)<br>• Deterministic reverse-order `IDisposable.Dispose()` & `PrefabPoolUtil.ClearAll()` on shutdown | • Implementing gameplay formulas or UI widget rendering<br>• Direct C++ `P/Invoke` declarations (`[LibraryImport]`)<br>• Being imported by `Presentation`, `Logic`, `Data`, or `Utils` |
| **Presentation Layer** (`Presentation`) | `Src/CSharp/Presentation/<Module>/`<br>`assets/scenes/` | • Godot `Node`, `Node2D`, `Node3D`, `Control` view binders attached to `.tscn` prefabs<br>• Input polling (`Input`), camera control, audio playback, tweening, animation tree triggers<br>• Bulk visual submission (`MultiMesh`, `RenderingServer`) reading snapshots from Logic/Data | • Mutating core gameplay state directly<br>• Implementing combat/economy/AI formulas<br>• Direct `P/Invoke` calls (`[LibraryImport]`) into C++ libraries |
| **Logic Layer** (`Logic`) | `Src/CSharp/Logic/<Module>/`<br>`Src/Cpp/<Module>/` | • **C# Logic**: Pure C# classes/systems implementing `primary_architecture`, state machines, rule orchestration, and `.NET 10` `[LibraryImport]` C++ bridges<br>• **C++ Backend**: Headless native dynamic libraries (`extern "C"`) executing SIMD math, spatial queries, pathfinding, procedural algorithms, or physics simulation | • Inheriting from `Godot.Node` or traversing SceneTree (`GetNode`, `GetTree`)<br>• Including `godot_cpp/` headers in C++ (strictly pure standard C++20 via Scheme 2 `P/Invoke`) |
| **Data Layer** (`Data`) | `Src/CSharp/Data/<Module>/`<br>`assets/configs/` | • Unmanaged POD structs (`[StructLayout(LayoutKind.Sequential, Pack = 4)]`) shared with C++<br>• Immutable config schemas (`assets/configs/` JSON/Luban/binary tables, SQLite row DTOs)<br>• Save/Load state snapshots, reactive value containers, repository interfaces | • Calling Logic services or Presentation nodes<br>• Direct `P/Invoke` calls (`[LibraryImport]`) or holding raw pointers without `SafeHandle` |

---

## 2. Choose patterns per domain, not per game
Preserve existing contracts. Consult `architecture.domains` before the default `primary_architecture`. Modular means ordinary C# features with local state and explicit dependencies. The following patterns **can coexist**, e.g. a StateChart player, MVP HUD and data-oriented simulation. They are examples, not dependency, pooling or native requirements. If unset on an existing project, document the observed arrangement before adding a new module. Do not migrate other domains.

* **If `ECS` (e.g., Arch.ECS / Pure Data-Oriented Design)**:
  - `Data`: Pure `unmanaged` component `struct` definitions, SoA buffers, and archetype config specs.
  - `Logic`: Pure C# ECS `ISystem` pipelines + C++ batch kernels (`*StepBatch`) operating over contiguous spans.
  - `Presentation`: Entity-View sync bridges mapping Entity IDs to pooled `.tscn` instances (`PrefabPoolUtil`) or `MultiMesh` transforms.
* **If `Hybrid-DOD` (OOP Domain Orchestration + Hot-Path Native DOD Buffers)**:
  - `Data`: Aggregate config/save models alongside contiguous blittable `unmanaged` simulation arrays (`Pack = 4`) for high-frequency entities (projectiles, crowds, fog-of-war).
  - `Logic`: High-level C# domain managers coordinating rules while delegating hot-loop array steps to C++ `extern "C"` SIMD batch kernels.
  - `Presentation`: `.tscn` hero/boss actor views combined with `MultiMeshInstance2D/3D` bulk renderers reading C++ output spans directly.
* **If `MVP` (Model-View-Presenter)**:
  - `Data`: `Model` state structs & config repositories.
  - `Logic`: `Presenter` classes depending on `I*View` contracts (declared in the module interface) and driving `Model` state transitions.
  - `Presentation`: `.tscn` root `Node`/`Control` scripts implementing `I*View` and forwarding Godot UI/input signals to `Presenter`.
* **If `MVVM` (Model-View-ViewModel)**:
  - `Data`: `Model` entities and persistence DTOs.
  - `Logic`: `ViewModel` observable properties, validation rules, and command handlers.
  - `Presentation`: `.tscn` `Control`/`Node` scripts binding declaratively to `ViewModel` state changes and commands.
* **If `DDD` (Domain-Driven Design — Tactical Rich Domain)**:
  - `Data`: Value Objects, Persistence/Config DTOs, and Repository interfaces (`I*Repository`) + table/save adapters.
  - `Logic`: Domain Entities/Aggregates, Domain Events, Domain Services, and Application Use-Case Services (orchestrating C++ native solvers where needed).
  - `Presentation`: Thin `.tscn` scene controllers translating player input into Application Service commands and subscribing to Domain Events.
* **If `StateChart` (Hierarchical Finite State Machines / HFSM)**:
  - `Data`: Immutable state transition tables, blackboard data structs, and timing/cooldown configs.
  - `Logic`: Pure C# hierarchical state nodes, guard evaluators, and transition routers (zero `Godot.Node` inheritance; testable at 10,000 ticks/sec in `dotnet test`).
  - `Presentation`: `.tscn` `AnimationTree` / VFX / Audio view listeners reacting to `OnStateEntered` / `OnStateExited` events emitted by `Logic`.

---

## 3. Source Directory Taxonomy (`Src/<Language>/<LayerOrType>/<ModuleName>/`)
```text
Src/
├── CSharp/
│   ├── Bootstrap/
│   │   └── GameBootstrap.cs                  # Composition Root (wires Data -> Logic -> Presentation)
│   ├── Presentation/
│   │   └── InventoryHud/
│   │       ├── IInventoryHudModule.cs        # ONLY public contract file for InventoryHud
│   │       ├── InventoryPanelView.cs         # View binder for inventory_panel.tscn
│   │       └── TooltipSubModule/             # Submodule in its own dedicated subfolder
│   │           └── ItemTooltipView.cs
│   ├── Logic/
│   │   └── Combat/
│   │       ├── ICombatModule.cs              # Unified facade/interfaces for Combat module
│   │       ├── CombatModuleImpl.cs           # internal implementation
│   │       ├── DamagePipeline/               # Submodule folder
│   │       │   └── ArmorMitigationCalc.cs    # internal class
│   │       └── ProjectileSolver/             # Submodule folder (bridges to C++ SpatialSim)
│   │           └── SpatialSimNativeBridge.cs # internal [LibraryImport] bridge
│   ├── Data/
│   │   └── Combat/
│   │       ├── ICombatDataModule.cs          # Unified public data contract & shared Pack=4 structs
│   │       └── WeaponConfigTable.cs          # internal table loader
│   └── Utils/
│       └── PrefabPool/
│           └── IPrefabPoolUtil.cs            # Unified utility contract & static entry points
└── Cpp/
    ├── .gdignore                             # Prevents Godot from scanning C++ & CMake artifacts
    ├── CMakeLists.txt
    ├── ThirdParty/                           # Vendored C/C++ headers/SDKs
    ├── Utils/
    │   └── NativeAbi/
    │       └── native_abi_guard.hpp          # Shared ABI export macro, status codes & noexcept guard
    └── SpatialSim/
        ├── spatial_sim_api.h                 # Unified extern "C" public header for SpatialSim
        ├── spatial_sim_core.cpp
        └── BroadphaseGrid/                   # C++ Submodule folder
            ├── uniform_grid.hpp
            └── uniform_grid.cpp
```

---

## 4. Single Unified Module Interface Rule (Strict Decoupling)
1. **One Gatekeeper Per Public Module**: Only promote a feature to a module for an independent owner/lifecycle, a replaceable implementation or a cross-module API. Keep a small behavior private to its parent. `Src/CSharp/Presentation/Components/` is reserved for local views without a top-level module API (not a backdoor for shared services). Other public module directories under `Src/CSharp/{Presentation,Logic,Data}/` and `Src/Cpp/` require one entry file (`templates/IModuleTemplate.cs.tpl` or `templates/module_api.h.tpl`):
   - C#: `I<ModuleName>Module.cs`
   - C++: `<module_name>_api.h`
2. **Encapsulate Concrete Classes**: Mark concrete service implementations inside a C# module as `internal` and wire their creation inside `Src/CSharp/Bootstrap/` (or expose a static `Create(...)` factory on `I<ModuleName>Module`). Godot `partial class` scripts attached directly to `.tscn` nodes remain `public partial` for Godot's source generator, but other modules MUST NEVER reference concrete `Node` classes directly.
3. **Submodule Aggregation**: Split complex sub-features into child folders (`<Module>/<SubModule>/`) and aggregate public contracts exclusively through the parent `I<ModuleName>Module.cs`.
4. **Bidirectional Catalog Sync**: Register every module contract in `references/module-interface-catalog.md` (`verify_guardrails.py` enforces `[REG-01]` & `[REG-02]` both ways).
