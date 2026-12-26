# 02 · 让名字说明状态、单位与边界

## 1. 每种语言按其习惯命名

| 对象 | C# | C++20 |
|---|---|---|
| 命名空间 | `Studio.Game.Simulation` | `game::simulation` |
| 类型、方法、枚举成员 | `MotionState`、`ResolveContacts`、`Grounded` | 同左，既有 C ABI 符号优先 |
| 参数、局部、迭代、临时租用或固定 | `deltaSeconds`、`i`、`rental`、`itemsPtr` | `deltaSeconds`、`i`、`scratch` |
| 私有实例字段 | `_velocity` | `velocity_` |
| 私有静态字段 | `s_activeCount` | 遵循所在库约定，避免可变全局量 |
| 编译期常量、宏 | `MAX_ENTITY_COUNT` | `MAX_ENTITY_COUNT`、`STORM_API_EXPORT` |
| 文件 | 以主要类型命名，接口有 `I` 前缀；Godot 脚本与挂载类同名 | `snake_case.cpp`、`snake_case.hpp`、`spatial_sim_api.h` |

不要猜局部变量是“临时”还是“业务”变量。`_Ready`、`_PhysicsProcess`、生成代码、外部库、持久化字段与已有公开 ABI 保持契约；不要批量改名。C++ 避开双下划线、下划线接大写、全局下划线前缀等保留标识符。`.editorconfig` 覆盖部分 C# 风格；代码语义与 C++ 约定由评审及项目已有工具负责，不靠 Python 正则替代编译器。

## 2. 让易混淆的量无法悄悄互换

- 区分 `simulationTick` / `renderFrame`、`deltaSeconds` / `durationMs`、`yawRadians` / `yawDegrees`、`elementCount` / `byteCount` / `capacity`、`distanceSquared` / `distance`。
- 区分 `worldPosition`、`localPosition`、`chunkCoord`、`ringSlot`；`entityId` 是身份，`denseIndex` 是存储位置，`generation` 防止复用旧引用，`revision` 判断内容更新。跨边界容易传错才引入 `readonly record struct` 语义类型，禁止无理由改变 ABI 布局。
- 按实际职责命名 `MovementSystem`、`MotionState`、`FireCommand`、`DamageAppliedEvent`、`WorldSnapshot`、`ContactBuffer`、`WorldHandle`、`GodotInputAdapter`。只有真实替换契约才建接口；不要用 `Manager`、`Util`、`Impl` 遮住职责。
- 对公开 API、资源持有者与非显然算法，C# XML / C++ Doxygen 记录单位、有效期、可写性、失败路径、线程条件和测得成本。不要把“通常复用”写成“永不分配”。简单局部代码无需重复释义。

```csharp
public static void Integrate(Span<float> positionsMeters,
    ReadOnlySpan<float> velocitiesMetersPerSecond, float deltaSeconds)
{
    if (positionsMeters.Length != velocitiesMetersPerSecond.Length)
        throw new ArgumentException("Mismatched movement buffers.");
    for (int i = 0; i < positionsMeters.Length; i++)
        positionsMeters[i] += velocitiesMetersPerSecond[i] * deltaSeconds;
}
```

## 3. 按预算优化

1. 与 08、12 配合，记录硬件、渲染器、负载、预热、p50/p95、峰值、分配与跨端数据量。未配置预算不代表必须零分配。先看算法、频率、布局与同步，再实测批处理、原生或 GPU 的端到端收益。收益不足保留简单实现。
2. 热点避免不必要的 LINQ、装箱、闭包与逐实体原生调用。静态导入检查不知道频率；冷路径确需时同一行注明 `using System.Linq; // GUARDRAIL_ALLOW_LINQ: startup table sort`。
3. 缓存热路径的 Godot `StringName`、节点与资源引用；优先 `[Export]` 注入并在 `_Ready()` 验证。超过 450 行先按写者与执行阶段复核，不能为行数机械拆文件。
