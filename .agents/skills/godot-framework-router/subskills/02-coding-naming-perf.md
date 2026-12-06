# Subskill 02: Naming Rules, Structured Comments & High-Abstraction Performance

## 1. Mandatory Identifier Naming Convention (C# & C++)
Follow these exact casing and prefix rules across **both C# and C++** under `Src/`. Pay special attention to the distinction between **semantic local variables (`camelCase`)** and **temporary/transient variables (`_camelCase`)**:

| Category | Convention | Concrete Scope & Mandatory Examples |
| :--- | :--- | :--- |
| **Constants / Macros / Enum Values** | `ALL_UPPER_SNAKE_CASE` | All `const`, `constexpr`, `#define`, and `enum` members (enforced via separate `constant_fields_group` & `enum_members_group` in `.editorconfig`).<br>✅ `MAX_BULLET_COUNT`, `DEFAULT_GRAVITY_ACCEL`, `ERR_NULL_ARGUMENT` |
| **Classes / Structs / Interfaces / Delegates** | `PascalCase` | Types start with an uppercase letter; C# interfaces start with `I`.<br>✅ `SpatialHashGrid`, `AgentKinematicsDto`, `ICombatModule` |
| **Methods / Member & Module Functions** | `PascalCase` | All public, internal, protected, and private class/module functions.<br>✅ `StepWorldSimulation()`, `TryAcquireInstance()`, `ComputeDamage()` |
| **Global Variables / Static Global Properties** | `PascalCase` | Any `public` / `internal` / `protected` `static` field or property accessible across scopes.<br>✅ `GlobalFrameCounter`, `ActivePhysicsTickRate` |
| **Semantic Local Variables & Parameters** | `camelCase` | Function parameters, named domain variables whose meaning persists across the main business logic of a method, and local lambda/helper variables.<br>✅ `deltaTime`, `playerHealthState`, `spawnOrigin`, `filterPredicate` |
| **Temporary Variables & Private Transient Fields** | **`_camelCase`** *(MUST start with `_`)* | **MANDATORY `_` prefix** for ALL short-lived / scratch / transient variables:<br>1. Loop indices & iterators: `for (int _index = 0; ...)`, `foreach (var _item in ...)`<br>2. Pointer pins & `using` handles: `fixed (AgentDto* _agentsPtr = ...)`, `using var _rentedBuffer = ...`<br>3. Intermediate math/swap/parse scratch values: `float _distSq = ...;`, `int _nativeErr = ...;`, `if (dict.TryGetValue(key, out var _foundVal))`<br>4. Private class backing/transient cache fields: `private Vector3 _cachedVelocity;` |

### Quick Naming Self-Check Example
```csharp
public sealed class BallisticsCalculator
{
    public const float GRAVITY_CONSTANT = 9.81f;
    public static int GlobalCalculationCount = 0;

    private float _lastStepDuration;

    public void UpdateTrajectories(Span<ProjectileDto> activeProjectiles, float deltaTime)
    {
        // Semantic local variable -> camelCase (represents domain rule across method)
        float dragMultiplier = MathF.Max(0.0f, 1.0f - 0.05f * deltaTime);

        // Loop index & intermediate scratch values -> MUST start with `_`
        for (int _index = 0; _index < activeProjectiles.Length; _index++)
        {
            ref ProjectileDto _currentProj = ref activeProjectiles[_index];
            float _verticalDrop = GRAVITY_CONSTANT * deltaTime;
            _currentProj.VelocityY = (_currentProj.VelocityY - _verticalDrop) * dragMultiplier;
            _currentProj.PosY += _currentProj.VelocityY * deltaTime;
        }

        _lastStepDuration = deltaTime;
        GlobalCalculationCount++;
    }
}
```

---

## 2. Mandatory Commenting Standard
Every file, interface, class, and non-trivial method MUST include concise, structured comments so neither humans nor AI agents misinterpret ownership, performance cost, or side effects:

* **C# XML Documentation Template**:
```csharp
/// <summary>
/// Solves 2D broadphase collision pairs over a contiguous unmanaged buffer via native C++ grid.
/// </summary>
/// <remarks>
/// Module: <c>Logic.SpatialSim</c> | Alloc-Free: <c>true</c> | Thread-Safe: <c>false (single world handle)</c>
/// Reuse Note: Use <see cref="GodotFramework.Utils.MemoryPool.SpanBufferRental{T}"/> for pair output buffers.
/// </remarks>
```

* **C++ Header Doxygen Template**:
```cpp
/**
 * @brief Advances velocity integration and boundary clamping for a contiguous batch of agents.
 * @note Module: SpatialSim | Alloc-Free: true | Thread-Safe: true (disjoint buffers)
 * @return 0 (STATUS_OK) on success; negative error code matching NativeErrorGuard on failure.
 */
```

---

## 3. High-Abstraction WITHOUT Performance Penalty (Zero-Cost Design)
High architectural abstraction is **encouraged**, provided hot paths (`_Process`, `_PhysicsProcess`, tick loops) obey data-oriented execution patterns:

1. **Batch Interface Dispatch (Push Interfaces Up One Level)**:
   - ❌ **Forbidden**: Calling `IEntityBehavior.Tick(float dt)` inside a `for` loop of 5,000 objects.
   - ✅ **Required**: Abstract at the **Processor / Pipeline** boundary:
     `public interface ISimulationStage<TData> where TData : unmanaged { void ExecuteBatch(Span<TData> dataBatch, float deltaTime); }`
2. **Constrained Generics for Static Polymorphism**:
   - Use `where TPolicy : struct, IExecutionPolicy<TItem> where TItem : unmanaged` so RyuJIT / NativeAOT completely devirtualizes and inlines `policy` calls at compile time with zero heap boxing.
3. **Strict Hot-Path Blacklist (Zero GC Spikes)**:
   - **NO `System.Linq`** (`.Where`, `.Select`, `.ToList`, `.OrderBy`) in per-frame or per-tick gameplay paths.
   - **NO Boxing / Closure Captures**: Never pass `struct` instances as `object` or capture local variables in per-frame lambdas.
   - **NO Runtime String Lookups**: Always fetch Godot `StringName` values via `StringNameCache.Get(...)` (`Src/CSharp/Utils/GodotCache/`).
   - **NO Per-Frame `GetNode<T>("path")`**: Inject node dependencies via `[Export]` and validate once in `_Ready()` via `GodotContractUtil.EnsureExportAssigned(...)`.
