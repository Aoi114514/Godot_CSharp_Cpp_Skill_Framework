# Subskill 04: Godot `.tscn` Atomic Prefab Workflow & Zero Runtime Node Piecing

## 1. Absolute Ban on Runtime Code-Driven Node Piecing
**STRICT RULE**: It is **strictly forbidden** to construct gameplay entities, UI widgets, props, VFX, or scene hierarchies at runtime by instantiating raw Godot nodes in C# code (`Src/CSharp/`) and parenting them together!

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

### Mandatory `.tscn` Prefab Instantiation Pattern
Every object, UI widget, projectile visual, audio emitter, or interactive element MUST be authored beforehand as a modular `.tscn` scene (use `templates/prefab_node3d.tscn.tpl`, `templates/prefab_node2d.tscn.tpl`, or `templates/prefab_control_ui.tscn.tpl` when scaffolding text scenes) and instantiated via `PrefabPoolUtil` (`Src/CSharp/Utils/PrefabPool/`):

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
Only features explicitly declared under `procedural_generation_whitelist` in `project-profile.yaml` (e.g., procedural voxel/terrain `ArrayMesh`, bullet-hell / crowd `MultiMeshInstance2D/3D`, procedural minimap `ImageTexture`) may populate geometry/instance buffers in code—**and their host container node (`MultiMeshInstance3D`, `MeshInstance3D` with preconfigured `ShaderMaterial` & collision layers) MUST still be authored as a `.tscn` prefab!**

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
