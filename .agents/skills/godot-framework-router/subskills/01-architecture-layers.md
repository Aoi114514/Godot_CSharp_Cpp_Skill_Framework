# 01 · 按数据所有权组织游戏代码

先找已有入口、读者、写者和项目约定。一个功能不等于一个模块；一个公开边界也不等于一个文件。新项目默认 Modular，`architecture.domains` 可按领域组合状态机、MVP、DDD、数据导向模拟等。不要为了目录或模式重写其他领域。涉及跨帧运行先按 12 追踪一次状态变换。

## 1. 两种可共存的组织方式

路径相对 `Src/CSharp/`。按需创建，禁止先生成整棵空目录。依赖指源码引用，不代表运行顺序。**领域方定义所需的查询/提交契约，外层实现，Bootstrap 注入**。跨模块只使用已公开的契约，不触碰他人的可变存储或内部命名空间。

| 目录 | 所有权与边界 |
|---|---|
| `Bootstrap/` | 组合根。装配、启动、停止生产、等待任务、逆序释放；不写玩法公式，不声明原生导入。 |
| `Foundation/` | 无游戏、引擎和平台依赖的算法、集合、内存与基础类型。 |
| `Runtime/` | 时钟、调度、任务协调、性能采样；不调用具体玩法，接收注入的执行单元。 |
| `Simulation/<Domain>/` | 权威状态、查询、命令归并、批处理与发布快照。依赖基础能力和必要的只读契约，不依赖 Gameplay、表现、存储或具体适配器。 |
| `Gameplay/<Domain>/` | 玩家意图、技能规则、进程与任务等，消费模拟查询、提交命令；不要再写一份模拟状态。 |
| `Presentation/<Domain>/` | Godot 节点、动画、镜头、音频、UI 与渲染提交。只读快照；不写权威状态或声明原生导入。 |
| `Adapters/{Godot,Native,Platform}/` | 引擎与平台适配。原生导入放 `Adapters/Native/`；按 03 保护调用寿命。 |
| `Infrastructure/` | 配置加载、持久化及序列化，实现内层所需端口；不直接占有运行数据。 |
| `Utils/<Category>/` | 随框架提供的兼容工具，见 06。不要因为放在 Utils 就把 PrefabPool、GodotCache 等引擎能力引入模拟核心。 |

**兼容布局** `architecture.source_layout: layered`（缺省）：`Bootstrap → Presentation → Logic → Data → Utils`。Logic 保留已有规则与原生桥，Data 保留配置、共享 ABI 与存档 DTO；两层都不能继承场景节点。旧布局可逐域增加上表新目录。**系统布局** `source_layout: systems`：新功能优先按所有权聚合，Presentation 也可按职责拆分，无须空门面。原有 Logic、Data 继续执行旧模块约束。不要仅为去掉报错就切换模式。

## 2. 公共边界与命名

- 只有独立所有者、生命周期、替换需求或跨域调用才值得建立公共边界。命名空间为 `<project.root_namespace>.<职责>.<领域>`，例如 `Studio.Game.Simulation.Combat`。目录与命名空间一致；框架工具维持 `GodotFramework.Utils`。内部实现默认 `internal`；Godot 挂载脚本按引擎要求保留同名 `public partial` 类。
- `Logic/Combat/ICombatModule.cs`，`Data/Combat/ICombatDataModule.cs`（兼容 `ICombatModule.cs`），旧 `Presentation/CombatHud/ICombatHudModule.cs`：各保留一个同名接口入口。`Presentation/Components/` 可放局部视图。旧别名需在模块目录表中显式登记，不能用实现类冒充接口。仅真实拥有资源时才要求 `IDisposable`。
- 系统目录可以分别公开命令、快照和必要的查询接口；逐项登记可供其他系统使用的文件，不强制将契约塞进 `I*Module.cs`。只读查询不得通过结果暴露可写权威数组。
- 原生计算用 `Src/Cpp/SpatialSim/spatial_sim_api.h` 或 `Src/Cpp/SpatialSim/include/spatial_sim_api.h`，二选一；实现可放 `src/`，按实际路径配置 CMake。`Utils/`、`ThirdParty/` 与构建中间目录不是业务模块。不要默认给每个 C# 系统创建同名原生库。
- 更新 `references/module-interface-catalog.md`。Python 只做路径与常见源码模式检查，不能证明完整符号依赖、所有权或线程安全。按需用编译器、程序集边界和行为回归验证。

## 3. 例：同一领域内聚，不做全局搬家

```text
Simulation/Combat/
  DamageCommand.cs          # 请求，可能拒绝
  HealthState.cs            # 只由结算阶段提交
  DamageResolutionSystem.cs # 按 tick 消费并归并
  HealthSnapshot.cs         # 发布给 HUD；不反向修改 HealthState
Presentation/CombatHud/
  HealthBarView.cs          # systems 布局，无需空接口
```

迁移时先冻结原有输入与快照，按一个写入点及其消费者切换，验证资源路径、存档、回放和导出，再移除旧路径。独立测试宿主和开发工具不放在运行时代码下；新增宿主前检查 MSBuild、Godot 扫描与导出隔离。