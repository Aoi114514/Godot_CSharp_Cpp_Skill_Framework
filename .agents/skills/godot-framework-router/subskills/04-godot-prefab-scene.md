# Subskill 04: Editor-authored scenes and conditional pooling

## 1. Prefer visible, editable scenes
Use `.tscn` for authored actors, complex UI, gameplay objects and reusable effects. For a genuinely dynamic leaf (debug widget, generated row) or a necessary procedural host, document the reason on the constructor line, e.g. `var _label = new Label(); // GUARDRAIL_ALLOW_NODE_CTOR: one runtime diagnostic per connected controller`. One constructor per justification. Specify parent and cleanup. Do not bypass the guard to reconstruct an authored scene. Use `Sandbox/` for disposable experiments.

### Forbidden Anti-Patterns (Blocked by `verify_guardrails.py`)
```csharp
// ❌ STRICTLY FORBIDDEN: Piecing together functional objects via `new Node*()` in code
var _enemyRoot = new CharacterBody3D();
var _mesh = new MeshInstance3D();
_enemyRoot.AddChild(_mesh);

// ❌ STRICTLY FORBIDDEN: Building UI layouts dynamically with `new Button()` / `new Label()`
var _row = new HBoxContainer();
var _btn = new Button { Text = "Confirm" };
_row.AddChild(_btn);
```

### Choose a lifetime
For one-off menus and actors, use `PackedScene.Instantiate<T>()`, attach to the owning parent and `QueueFree()` when done. For frequent churn with a measured benefit use `PrefabPoolUtil` (`Src/CSharp/Utils/PrefabPool/`). Prewarming can enter and leave the tree: keep `_Ready` free of spawn effects. Bind/reset per acquisition, clear timers, tweens, targets, velocities, effects and subscriptions on release, and test a second acquisition. Do not rely on `_Ready` firing again. Example for a measured wave-spawn workload:

```csharp
public partial class EnemyWaveViewSpawner : Node3D
{
    [Export] private PackedScene? _gruntPrefab;

    public override void _Ready()
    {
        PackedScene validPrefab = GodotContractUtil.EnsureExportAssigned(_gruntPrefab, nameof(_gruntPrefab), this);
        PrefabPoolUtil.Prewarm(validPrefab, this, initialCount: 32);
    }

    public GruntActorView SpawnGrunt(Vector3 worldPosition)
    {
        GruntActorView _instance = PrefabPoolUtil.Acquire<GruntActorView>(_gruntPrefab!, this);
        _instance.GlobalPosition = worldPosition;
        return _instance;
    }
}
```

---

## 2. Explicit Exception: Procedural Generation Containers
Declare pipeline APIs, owners and host scenes under `procedural_generation_whitelist` in the profile before adding generated terrain, crowds, minimaps, RenderingDevice or compositor effects. Prefer an authored host with editable layers/materials; keep data generation separate. Review thread ownership, buffer bounds and disposal via guide 11. This profile is a review contract, not a runtime permission system.

---

## 3. Modular Scene Assembly Hierarchy
1. **Boot Entry Scene** (`assets/scenes/boot/app_bootstrap.tscn`):
   - Hosts `GameBootstrap` (`Src/CSharp/Bootstrap/`), wires module lifecycles, and transitions into the initial gameplay/menu scene.
2. **Atomic Sub-Element Prefabs** (`assets/scenes/prefabs_*/`):
   - Author individual UI widgets (`health_bar_widget.tscn`, `skill_slot_button.tscn`) and actor components (`weapon_muzzle_rig.tscn`, `hit_flash_component.tscn`) as standalone `.tscn` files.
3. **Assembled Master Scenes** (`assets/scenes/levels_assembled/`):
   - Master level/HUD scenes ONLY compose child `.tscn` prefabs and shared materials (`assets/materials/`).
4. **Dependency Wiring via `[Export]` (Zero Fragile Node Paths)**:
   - Bind child nodes via `[Export]` slots in the Inspector and validate in `_Ready()` with `GodotContractUtil.EnsureExportAssigned(...)`. **NEVER** write fragile `GetNode<Label>("../../Panel/Title")` relative paths.
