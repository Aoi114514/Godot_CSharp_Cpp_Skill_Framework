# Module Unified Interface Catalog

> **AI Agent Rule**: Cross-module communication MUST depend strictly on the single unified interface file listed below for each module (`subskills/01-architecture-layers.md`). Remove `*(Template)*` when registering real project modules—`verify_guardrails.py` verifies bidirectional sync between disk and this catalog!

| Layer / Lang | Module Name | Submodules | Unified Interface File | Responsibility Summary |
| :--- | :--- | :--- | :--- | :--- |
| *(Template)* `Data (C#)` | `ExampleCombat` | *(None)* | `Src/CSharp/Data/ExampleCombat/IExampleCombatDataModule.cs` | Blittable `AgentDto` structs & read-only weapon config contracts. |
| *(Template)* `Logic (C++)` | `SpatialSim` | `BroadphaseGrid` | `Src/Cpp/SpatialSim/spatial_sim_api.h` | Pure C++ `extern "C"` spatial hash & batch kinematics step API. |
| *(Template)* `Logic (C#)` | `ExampleCombat` | `DamagePipeline`, `ProjectileSolver` | `Src/CSharp/Logic/ExampleCombat/IExampleCombatModule.cs` | Orchestrates combat rules and schedules `SpatialSim` native batches. |
| *(Template)* `Presentation (C#)` | `CombatHud` | `TooltipSubModule` | `Src/CSharp/Presentation/CombatHud/ICombatHudModule.cs` | Binds `.tscn` HUD prefabs and `MultiMesh` projectile renderers to Logic snapshots. |
