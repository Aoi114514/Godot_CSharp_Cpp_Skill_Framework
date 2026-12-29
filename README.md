# Godot C# + C++ 游戏开发 Skill 框架 · v2.1

![游戏开发框架概览](docs/images/01_hero_overview.svg)

这是一套供 AI 编程助手按需读取的项目模板，不是成品游戏。C# 主控、C++20 可选。先说明玩家能做什么、哪些行为不能变，再选实施方案，最后用运行结果验收。框架只生成空启动场景，不会预装角色或玩法。

**入口**：[任务路由](.agents/skills/godot-framework-router/SKILL.md) · [项目配置](project-profile.yaml) · [设计索引](docs/game/README.md) · [行为评测](Tests/Evals/README.md) · [v1.2 迁移与案例](docs/migration-v2.md)

## 1. 从空模板开始

准备 Python 3.10+、Godot **.NET** 版、可构建并运行 `net10.0` 的 .NET SDK 和运行时。默认模板 SDK 为 `4.7.2`，换用 4.8 编辑器时在首次初始化指定 `--godot-version 4.8.0`。原生测试需 CMake/CTest 3.22+ 和 C++20 编译器。首次还原 NuGet 包需联网或已有缓存。以下均在仓库根执行，示例使用 Bash；PowerShell 将 `s=...` 改成 `$s = "..."`，按本机情况使用 `python`。

```bash
s=.agents/skills/godot-framework-router/scripts
python3 "$s/init_project.py" --status
python3 "$s/init_project.py" --name "MyGame"
dotnet build GodotFramework.csproj
python3 "$s/verify_guardrails.py"
python3 "$s/check_design.py"
python3 "$s/run_tests.py"
python3 "$s/smoke_scene.py" --import-first --language en
```

`--name` 是显示名；`--assembly MyGame` 指定程序集和新工程文件名（相应地构建 `MyGame.csproj`），`--root-namespace Studio.Game` 指定游戏 C# 根命名空间。两者默认均为 `GodotFramework`，但互不推导；框架工具仍使用 `GodotFramework.Utils`。新项目不传 `--arch` 时优先保留已有配置，否则使用 `Modular`。`architecture.domains` 可为玩家选 StateChart、界面选 MVP。开发阶段与预算字段指导 Agent 决策，不会修改引擎设置或自动执行测试。

## 2. 已有工程：先检查，再决定是否接管

在备份或干净分支里合并所需框架文件，尤其不要整份覆盖构建属性、设计文档和注册表。默认状态查询只读文件。仅在信任 SDK、项目和导入文件时允许 MSBuild 求值，多个根工程需指定 `--csproj`：

```bash
s=.agents/skills/godot-framework-router/scripts
python3 "$s/init_project.py" --status --csproj Game.csproj
python3 "$s/init_project.py" --status --csproj Game.csproj --trust-msbuild
# 确认差异后才执行；会补缺失的模板文件并更新 profile
python3 "$s/init_project.py" --name "ExistingGame" --csproj Game.csproj --trust-msbuild
```

看清 `[PROFILE]`、`[DECLARED]` 和三个 `[MSBUILD ...]`、`[COMPILE ...]`。目标框架不兼容、导出配置程序集或根命名空间不一致、游戏编译项混入测试或沙盒源文件都会阻止接管。脚本不会自动升级现有项目，也不替换既有入口或插件。**迁入测试后重跑**，再按 [迁移操作](docs/migration-v2.md#迁移后的两道检查) 逐名对比两次真实测试报告。详情见 [接管指南](.agents/skills/godot-framework-router/subskills/00-project-bootstrap.md)。

**从 v2.0.x 升级**：保留原目录与命名空间。工具按类型拆文件，合并时同步更新显式 `Compile` 路径与工具注册表，避免把旧的聚合文件和新文件同时编入。空标记 `IMathSpatialUtil`、`IGodotCacheUtil`、`IPrefabPoolUtil` 已移除；若曾将它们用作类型约束，先替换调用方。旧 `DangerousGetValidPointer()` 已标记过时，迁移时改用具体 SafeHandle 入参。首次启用严格资源名检查，先核对第三方包、大小写与场景引用，不批量改名。

## 3. 让 Agent 按游戏行为做事

![按需路由](docs/images/02_progressive_router.svg)

支持项目指令的客户端从 `AGENTS.md` 或 `CLAUDE.md` 进入；其他客户端可明确要求先读 `SKILL.md`。首次立项只需填 [设计基线](docs/game/vision.md) 中已确认的内容。按需读取同主题唯一的 active 文档，不恢复归档方案。

> 修复角色下一级台阶误播起跳。保留主动跳跃和原有输入动作。先复现，再对比小台阶、真跳和悬崖三段输入的状态变化；不能运行引擎时列出未验证项。

这类请求使用 [工作流](.agents/skills/godot-framework-router/subskills/08-workflows.md)、[手感与角色](.agents/skills/godot-framework-router/subskills/09-gameplay.md) 和 [引擎运行时](.agents/skills/godot-framework-router/subskills/10-godot-runtime.md)。涉及流式地图或渲染再读 [跨端与 GPU](.agents/skills/godot-framework-router/subskills/11-world-render.md)，不要求每次加载全部规则。

### 系统编程：从一次异常写入开始

> 爆炸同帧产生 300 条伤害，容量 128，偶尔漏结算。先复现，不能仅靠扩容；给出满载时的行为，并证明恢复后没有重复扣血。

用 [系统编程指南](.agents/skills/godot-framework-router/subskills/12-systems-programming.md) 追踪请求、写入阶段和快照读者，再决定是否调整算法或存储。例中先区分已接收和被拒绝的命令，记录峰值与拒绝数；结算系统是生命值的唯一写者，HUD 只读已提交版本。[示例契约](.agents/skills/godot-framework-router/templates/systems.example.json) 和 [回放用例](Tests/CSharpTests/DamageReplayTests.cs) 只演示如何验收，不是默认玩法或调度器。

```bash
python3 "$s/check_systems.py" "$s/../templates/systems.example.json"
# 有真实跨系统约定的项目，另编写 docs/game/systems.json 后运行：
python3 "$s/check_systems.py"
```

按声明次序执行，`external` 为预先就绪的输入，`previous` 必须解释初值。队列 `overflow` 可用 `reject`、`coalesce`、`drop_low_priority` 或 `backpressure`，按业务选择并提供监测指标。检查器能发现重复写入者、发布前读取、错误阶段、无效容量等声明问题，不会分析实际 C# 执行流。小改动无须建表。

### 多子智能体并行协作：四条防造轮子硬约束

拆分子任务并行派发给多个子智能体时，按 [工作流规范](.agents/skills/godot-framework-router/subskills/08-workflows.md#多子智能体协作四条硬约束) 执行四条硬约束：

1. **契约先行，基元收归单点**：派发前先由主控（`lead`）落盘并编译通过公共基元（`Foundation/` 或 `Utils/`）与跨模块公共契约签名；严禁子智能体自建通用 ID、集合/对象池、随机数、JSON/序列化工具类或事件总线。
2. **物理写域互斥（Disjoint `write_scopes`）**：为每个子智能体分配互不重叠的目录/文件写集（交集严格为空），禁止跨目录顺手改写他人模块。
3. **单一集成门禁**：`GameBootstrap.cs`、工程与构建文件、`systems.json`、设计索引及三张注册表统一由 `lead` 单点维护集成。
4. **单阶段闭环验收**：每阶段合并后由 `lead` 统一跑通消费者联调、`verify_guardrails.py`、正式测试与场景冒烟，不拿子智能体局部通过记录替代集成验收，闭环后再推进下一阶段。

## 4. 验证分层

| 要回答的问题 | 命令（沿用上文 `$s`） | 不能据此声称 |
|---|---|---|
| 脚本和路由有无回归 | `python3 -B -m unittest discover -s Tests/Framework -v` | AI 已通过真实任务评测；没有缓存的 SDK 时部分接管测试会跳过 |
| 目录、引用和设计入口是否一致 | `python3 "$s/verify_guardrails.py"` 和 `python3 "$s/check_design.py"` | 动态路径、UID、运行状态和文档内容已正确 |
| 纯逻辑与原生用例是否执行 | `python3 "$s/run_tests.py"`；可选 `--suite csharp`、`--suite cpp --asan`；`--project Game.csproj` 选根工程，`--test-project Game.Tests.csproj` 选 `Tests/CSharpTests/` 下的测试工程 | 工具用例通过等于业务覆盖；零执行或没有新报告直接失败 |
| 场景能否加载并进入运行 | `python3 "$s/smoke_scene.py" --godot godot-mono --scene res://assets/scenes/boot/app_bootstrap.tscn` | 画面、手感、帧率、所有场景和导出均已验证 |
| 是否可发布 | `python3 "$s/toggle_test_gdignore.py" --mode export` 后检查包内容和干净环境启动 | `.gdignore` 能代替真实打包检查 |

场景探针需要可信工程和已编译的 C#，默认加载项目入口，检查完成标记、错误日志和退出码。`--import-first` 会启动编辑器，可能修改项目文件，建议在临时副本运行。本机 Godot 4.8 Mono 默认中文无头导入曾出现 `Message queue out of memory`；同一副本加 `--language en` 可运行，这不是对所有引擎版本的保证。有关测试目录及命令见 [测试隔离](.agents/skills/godot-framework-router/subskills/07-isolated-testing.md)。

## 5. 代码与场景约定

![分层与测试隔离](docs/images/03_architecture_layers.svg)

- **兼容布局**（`architecture.source_layout: layered`，缺省）：保留上图。`Logic/Inventory/IInventoryModule.cs` 是接口，`InventoryModule.cs` 是实现。Data 首选 `IInventoryDataModule.cs`，兼容 `IInventoryModule.cs`。局部视图可放 `Presentation/Components/`。
- **系统布局**（`source_layout: systems`）：`Simulation/Combat/` 聚合状态、命令与结算；`Gameplay/` 表达玩法意图，`Presentation/` 读取快照，不强制每个视图建接口。`Foundation/` 放纯算法，`Runtime/` 放调度，`Adapters/` 隔离 Godot 与原生调用，`Infrastructure/` 负责加载和持久化。`Bootstrap/` 组装并逆序释放。按需创建，不移动既有 Logic/Data。详见 [兼容边界](.agents/skills/godot-framework-router/subskills/01-architecture-layers.md)。
- 区分 `worldPosition` 与 `localPosition`、`entityId` 与 `denseIndex`、`simulationTick` 与 `renderFrame`。C# 局部用 `camelCase`，私有实例字段用 `_camelCase`；C++ 私有成员用 `camelCase_`。450 行是复核提醒，不是硬性拆分要求。静态守卫只做词法和路径检查，不能替代编译器。
- 正式测试在 `Tests/`，由 Git 保存，固定保留 `.gdignore`。本地实验放 `Sandbox/`，旧 `Test/` 仍忽略。`--mode editor` 仅开放新沙盒。不要从产品代码引用这三个目录。
- 先查 [工具注册表](.agents/skills/godot-framework-router/references/utility-registry.md)、[模块接口](.agents/skills/godot-framework-router/references/module-interface-catalog.md) 或 [资产台账](.agents/skills/godot-framework-router/references/asset-manifest.md)。命名和性能约定见 [编码指南](.agents/skills/godot-framework-router/subskills/02-coding-naming-perf.md)。池化、原生化和分配预算应以实测为准。

## 6. 可选：引入原生计算

<p align="center">
  <img src="docs/images/04_pinvoke_lifecycle.svg" alt="Scheme 2 C# 与 C++20 跨语言内存安全模型" width="100%" />
</p>

框架采用 **C# 主控引擎生命周期 + 纯标准 C++20 动态库承担密集计算** 的混合范式，并内置五条跨语言安全防线：

1. **谁分配谁释放 + `SafeNativeHandle` 托管**：所有 C++ 上下文指针（如 `SpatialWorld*`）必须封装在继承自 `SafeNativeHandle` 的 RAII 句柄类中，严禁裸存 `nint`。
2. **`extern "C"` `noexcept` 异常防火墙**：C++ 导出函数统一使用 `Src/Cpp/Utils/NativeAbi/native_abi_guard.hpp` 中的 `GodotNativeAbi::ExecuteGuarded([&]() { ... })` 捕获一切内部异常并转为标准负数错误码，C# 侧由 `NativeErrorGuard.ThrowIfFailed(...)` 翻译为清晰的托管异常，避免异常跨 ABI 展开。
3. **4 字节对齐 POD 与布局校验**：共享结构体禁用 `bool` 与 `string`（标志位统一用 `byte` / `uint8_t`），C# 标注 `[StructLayout(LayoutKind.Sequential, Pack = 4)]`，C++ 调用 `ASSERT_BLITTABLE_POD_STRUCT(Type, ExpectedBytes)` 在编译期锁死内存布局。
4. 同步批处理直接传具体 SafeHandle，让生成的 marshaller 在调用期保活。`fixed` 只固定数据；C++ 不得保留其地址。停机先停止提交并等待任务，再释放资源。另用非零样本验证偏移与步幅。
5. 用 `NativeLibraryResolver.EnsureRegistered` 注册程序集，分别验证编辑器、命令行和导出包中的动态库解析。参考 [互操作指南](.agents/skills/godot-framework-router/subskills/03-cpp-pinvoke-safety.md)。

下面是接线示意，需要业务实现、桥接和回归测试；不是可以直接运行的游戏模块。

#### 第 1 步：编写并编译 C++20 动态库（`Src/Cpp/SpatialSim/`）

参考 `.agents/skills/godot-framework-router/templates/module_api.h.tpl` 创建唯一公开头文件 `Src/Cpp/SpatialSim/spatial_sim_api.h`：

```cpp
#pragma once
#include <cstdint>
#include "NativeAbi/native_abi_guard.hpp"

#pragma pack(push, 4)
struct AgentDto {
    float PosX;
    float PosY;
    uint32_t EntityId;
    uint8_t IsActive;
    uint8_t _pad0;
    uint8_t _pad1;
    uint8_t _pad2;
};
#pragma pack(pop)

ASSERT_BLITTABLE_POD_STRUCT(AgentDto, 16);

struct SpatialWorld;

extern "C" {
    MODULE_ABI_EXPORT SpatialWorld* SimCreateContext() noexcept;
    MODULE_ABI_EXPORT void SimDestroyContext(SpatialWorld* contextPtr) noexcept;
    MODULE_ABI_EXPORT int32_t SimStepBatch(
        SpatialWorld* contextPtr, AgentDto* itemsPtr, int32_t itemCount, float deltaSeconds) noexcept;
}
```

在 `Src/Cpp/SpatialSim/spatial_sim_core.cpp` 中使用 `GodotNativeAbi::ExecuteGuarded` 实现逻辑后，在 `Src/Cpp/CMakeLists.txt` 末尾注册目标并编译：

```cmake
add_library(spatial_sim SHARED SpatialSim/spatial_sim_core.cpp)
configure_godot_native_target(spatial_sim)
```

```bash
cmake -S Src/Cpp -B Src/Cpp/build
cmake --build Src/Cpp/build --config Release
# 编译产物将自动平铺输出至 assets/native/win_x64/ (或 linux_x64/、macos_universal/)
```

#### 第 2 步：创建 C# `.NET 10` 安全桥接与模块门面（`Src/CSharp/Logic/SpatialSim/`）

- 兼容布局从 `templates/IModuleTemplate.cs.tpl` 创建 `ISpatialSimModule.cs`，填入 `__ROOT_NAMESPACE__`、`__LAYER__`、`__MODULE_NAME__` 和完整接口名 `__CONTRACT_NAME__`；系统布局可将桥接置于 `Adapters/Native/` 并同步命名空间；
- 从 `templates/NativeBridgeTemplate.cs.tpl` 创建内部桥接类 `SpatialSimNativeBridge.cs`（静态构造函数内已预置 `NativeLibraryResolver.EnsureRegistered`，自动按平台加载 `spatial_sim.dll` / `libspatial_sim.so` / `libspatial_sim.dylib`）；
- 在 `Src/CSharp/Bootstrap/GameBootstrap.cs` 的 `_Ready()` 中调用 `RegisterModule(...)` 托管实际拥有资源的 `IDisposable` 实现，纯查询接口无需声明释放方法。

#### 第 3 步：登记模块接口目录

在 `.agents/skills/godot-framework-router/references/module-interface-catalog.md` 中添加两行记录（去掉 `*(Template)*` 标记）：

```markdown
| `Logic (C++)` | `SpatialSim` | *(None)* | `Src/Cpp/SpatialSim/spatial_sim_api.h` | C++20 空间批处理步进内核 |
| `Logic (C#)` | `SpatialSim` | *(None)* | `Src/CSharp/Logic/SpatialSim/ISpatialSimModule.cs` | C# 逻辑编排与安全句柄封装 |
```

---

## 7. 场景示例：高频火花的预热与回收

一次性弹窗通常直接实例化 `PackedScene`。动态调试控件允许带理由的单行构造例外，复杂场景仍优先用编辑器。以下示例假设已确认大量火花重复创建是瓶颈；首次预热会触发入树，租还时需按实际脚本重置计时器、信号和播放状态。详见 [场景规范](.agents/skills/godot-framework-router/subskills/04-godot-prefab-scene.md)。

1. 在 Godot 编辑器（或基于 `templates/prefab_node3d.tscn.tpl`、`prefab_node2d.tscn.tpl`、`templates/prefab_control_ui.tscn.tpl`）将角色、子弹、血条组件保存至 `assets/scenes/prefabs_*/`（小写 `snake_case`）；
2. 在 `Src/CSharp/Presentation/<Module>/` 编写视图脚本，通过 `[Export]` 注入子节点并在 `_Ready()` 校验，通过 `PrefabPoolUtil` 预热与复用：

```csharp
using Godot;
using GodotFramework.Utils.GodotCache;
using GodotFramework.Utils.PrefabPool;

namespace GodotFramework.Presentation.CombatHud;

public partial class ProjectileSpawnerView : Node3D
{
    [Export] private PackedScene? _sparkPrefab;

    public override void _Ready()
    {
        // 启动期快速失败校验，杜绝脆弱的 GetNode("../../") 路径查找
        PackedScene validPrefab = GodotContractUtil.EnsureExportAssigned(_sparkPrefab, nameof(_sparkPrefab), this);
        // 预热 64 个实例（首帧入树完成校验后自动脱离 SceneTree 与物理世界待命）
        PrefabPoolUtil.Prewarm(validPrefab, this, initialCount: 64);
    }

    public Node3D SpawnSpark(Vector3 worldPosition)
    {
        Node3D instance = PrefabPoolUtil.Acquire<Node3D>(_sparkPrefab!, this);
        instance.GlobalPosition = worldPosition;
        return instance;
    }

    public void RecycleSpark(Node3D activeSpark)
    {
        PrefabPoolUtil.Release(_sparkPrefab!, activeSpark);
    }
}
```
