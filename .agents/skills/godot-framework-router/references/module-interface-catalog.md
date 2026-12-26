# Public module boundaries

> Register each public contract by repository-relative path. Keep the exact directory name in column 2 and the actual file in column 4. Remove `*(Template)*` for live entries. Legacy module roots use a single facade; systems can publish separate commands, snapshots and query contracts. Do not expose mutable storage. See `subskills/01-architecture-layers.md`. Paths alone do not establish a valid runtime schedule.

| Layer / Lang | Module Name | Submodules | Contract File | Responsibility Summary |
| :--- | :--- | :--- | :--- | :--- |
| *(Template)* `Data (C#)` | `ExampleCombat` | *(None)* | `Src/CSharp/Data/ExampleCombat/IExampleCombatDataModule.cs` | Blittable `AgentDto` structs & read-only weapon config contracts. |
| *(Template)* `Logic (C++)` | `SpatialSim` | `BroadphaseGrid` | `Src/Cpp/SpatialSim/spatial_sim_api.h` | Pure C++ `extern "C"` spatial hash & batch kinematics step API. |
| *(Template)* `Logic (C#)` | `ExampleCombat` | `DamagePipeline`, `ProjectileSolver` | `Src/CSharp/Logic/ExampleCombat/IExampleCombatModule.cs` | Orchestrates combat rules and schedules `SpatialSim` native batches. |
| *(Template)* `Presentation (C#)` | `CombatHud` | `TooltipSubModule` | `Src/CSharp/Presentation/CombatHud/ICombatHudModule.cs` | Binds `.tscn` HUD prefabs and `MultiMesh` projectile renderers to Logic snapshots. |
| *(Template)* `Simulation (C#)` | `Combat` | *(None)* | `Src/CSharp/Simulation/Combat/HealthSnapshot.cs` | Published health at the end of a committed tick. |
