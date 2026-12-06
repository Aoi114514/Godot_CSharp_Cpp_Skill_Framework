<p align="center">
  <img src="docs/images/01_hero_overview.svg" alt="Godot C# + C++ AI Skill Framework Overview" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Godot-4.7.2%2B%20(.NET)-478CBF?style=flat-square&logo=godotengine&logoColor=white" alt="Godot 4.7.2+" />
  <img src="https://img.shields.io/badge/.NET-10.0%20LTS%20%2F%20C%23%2014-512BD4?style=flat-square&logo=dotnet&logoColor=white" alt=".NET 10 LTS" />
  <img src="https://img.shields.io/badge/Native%20Backend-C%2B%2B20%20P%2FInvoke-00599C?style=flat-square&logo=cplusplus&logoColor=white" alt="C++20 P/Invoke" />
  <img src="https://img.shields.io/badge/Context%20Router-~250%20Tokens-10B981?style=flat-square" alt="Zero Context Bloat" />
  <img src="https://img.shields.io/badge/Guardrails-v1.2%20Passing-F59E0B?style=flat-square" alt="Guardrails v1.2" />
</p>

> **面向 AI 辅助研发与中大型工程治理的 Godot 4 混合语言（C# .NET 10 主控 + 纯标准 C++20 算力后端）项目模板与渐进式 Skill 规范框架。**  
> 无需软链接，原生兼容 Windows / Linux / macOS 双端开发环境，开箱支持 **Claude Code、Codex、Cursor、Antigravity、DeepSeek Harness** 等主流 AI Coding Agent。

---

## 目录

- [一、为什么构建这套框架？](#一为什么构建这套框架)
- [二、核心机制图文解说](#二核心机制图文解说)
  - [2.1 AI Agent 三步渐进式披露路由（告别上下文膨胀）](#21-ai-agent-三步渐进式披露路由告别上下文膨胀)
  - [2.2 `Src/` 五级单向分层架构与资产/测试隔离](#22-src-五级单向分层架构与资产测试隔离)
  - [2.3 Scheme 2：C# (.NET 10) ↔ 纯 C++20 跨语言内存安全模型](#23-scheme-2c-net-10--纯-c20-跨语言内存安全模型)
  - [2.4 预置 7 组零 GC 基础设施工具库（防重复造轮子）](#24-预置-7-组零-gc-基础设施工具库防重复造轮子)
  - [2.5 编码、注释与 `_camelCase` 临时变量规范速览](#25-编码注释与-_camelcase-临时变量规范速览)
- [三、从 0 到 1 完整使用教学](#三从-0-到-1-完整使用教学)
  - [环境准备](#环境准备)
  - [教学 1：Day-0 项目初始化（空仓新建 vs 接管已有工程）](#教学-1day-0-项目初始化空仓新建-vs-接管已有工程)
  - [教学 2：如何驱动 AI Agent 按规范开发新功能](#教学-2如何驱动-ai-agent-按规范开发新功能)
  - [教学 3：手把手接入 C++20 原生算力模块与 C# `.NET 10` 桥接](#教学-3手把手接入-c20-原生算力模块与-c-net-10-桥接)
  - [教学 4：制作 `.tscn` 原子预制体与零 GC 对象池复用](#教学-4制作-tscn-原子预制体与零-gc-对象池复用)
  - [教学 5：无头 CLI 单元测试（xUnit + C++ ASan）与沙盒切换](#教学-5无头-cli-单元测试xunit--c-asan与沙盒切换)
  - [教学 6：静态架构守卫自检与跨平台打包发布](#教学-6静态架构守卫自检与跨平台打包发布)
- [四、工程完整目录结构速查](#四工程完整目录结构速查)

---

## 一、为什么构建这套框架？

在使用 AI Agent 开发中大型 Godot 游戏时，工程往往会迅速陷入四大典型泥潭。本框架针对性地给出了可落地的工程级解法：

| 传统 AI 游戏工程痛点 | 本框架的工程化解决方案 |
| :--- | :--- |
| **1. 上下文窗口污染（Context Bloat）**<br>将上万字的架构、命名、C++、美术规范一次性塞进系统提示词，导致有效上下文缩水、规则遵从率下降。 | **单入口渐进式路由（Progressive Disclosure）**<br>冷启动仅加载 ~250 Token 的 `.agents/skills/godot-framework-router/SKILL.md`，根据当前任务按需读取对应的子技能与模板。 |
| **2. 架构腐化与代码动态拼节点**<br>AI 习惯在业务类里直接操作 UI，或在 C# 代码中大量 `new Button()` / `new CharacterBody3D()` 硬拼层级，导致美术与策划无法在编辑器调参。 | **`Src/` 五级单向分层 + 零 `new Node()` 铁律**<br>强制单向依赖链与模块唯一 `I*Module.cs` 门面；所有实体与 UI 必须制作为 `.tscn` 原子预制体并通过 `[Export]` 注入。 |
| **3. `godot-cpp` 编译繁重与跨语言崩溃**<br>GDExtension 绑定引擎头文件编译慢、升级引擎易断；手写 P/Invoke 又容易出现内存泄漏或 C++ 异常穿透销毁 CLR。 | **Scheme 2 纯标准 C++20 P/Invoke 架构**<br>C++ 完全解耦 Godot 头文件，CMake 秒级构建直出 `assets/native/`；配套 `SafeNativeHandle`、`Pack=4` 静态断言与 `noexcept` 防火墙。 |
| **4. 重复造轮子与测试代码污染导出包**<br>不同模块各自手写对象池、环形队列、随机器和计时器；测试脚本与实验场景被误打进正式版 `.pck`。 | **7 组预置零 GC 工具库 + 三重隔离 `Test/` 沙盒**<br>写代码前强制检索双向校验的工具注册表；通过 `.gitignore` + `Directory.Build.props` + `Test/.gdignore` 彻底隔离测试与发布。 |

---

## 二、核心机制图文解说

### 2.1 AI Agent 三步渐进式披露路由（告别上下文膨胀）

<p align="center">
  <img src="docs/images/02_progressive_router.svg" alt="AI Agent 渐进式披露路由流程图" width="100%" />
</p>

无论你使用哪种 AI 编程助手，根目录的 `AGENTS.md` 与 `CLAUDE.md` 都会将其收敛到同一个三步工作流中：

1. **Step 1 编码前强制门禁**：先读取 `project-profile.yaml` 校验主玩法架构是否已由开发者指定（若为 `"UNSET"` 则立即暂停并询问开发者）；同时检索 `utility-registry.md` 与 `module-interface-catalog.md`。
2. **Step 2 按需加载子技能与脚手架模板**：严格按照任务触发条件读取下表中唯一相关的文档，绝不预加载无关文件：

| 子技能文档 (`subskills/`) | 触发场景与核心职责 | 配套模板 / 脚本 |
| :--- | :--- | :--- |
| `00-project-bootstrap.md` | Day-0 新项目初始化、接管已有 Godot 工程、`Bootstrap` 组合根装配 | `scripts/init_project.py`、`project.godot.tpl`、`GodotFramework.sln.tpl`、`GodotFramework.csproj.tpl`、`GameBootstrapTemplate.cs.tpl` |
| `01-architecture-layers.md` | 划分 `Src/` 目录、三层分离、映射 6 种主架构（`ECS`/`Hybrid-DOD`/`MVP`/`MVVM`/`DDD`/`StateChart`） | `IModuleTemplate.cs.tpl`、`module-interface-catalog.md` |
| `02-coding-naming-perf.md` | 编写或审查任意 C# / C++ 源码（`_camelCase` 临时变量规范、结构化注释、热路径零 GC） | `.editorconfig`、`Directory.Build.props` |
| `03-cpp-pinvoke-safety.md` | 编写 C++20 高性能计算内核、`extern "C"` 接口、`.NET 10` `[LibraryImport]` 与导出插件 | `CMakeLists.txt.tpl`、`module_api.h.tpl`、`NativeBridgeTemplate.cs.tpl`、`NativeLibExportPlugin.cs.tpl`、`native_export_plugin.cfg.tpl` |
| `04-godot-prefab-scene.md` | 制作 2D / 3D / UI `.tscn` 预制体、`[Export]` 契约绑定、`MultiMesh` 程序化容器 | `prefab_node3d.tscn.tpl`、`prefab_node2d.tscn.tpl`、`prefab_control_ui.tscn.tpl` |
| `05-asset-blender-svg.md` | 组织 `assets/<type>/<purpose>/`、Blender `.glb` 导出、外部资产合规台账、ThorVG 纯白 `.svg` | `asset-manifest.md` |
| `06-utils-anti-reinvent.md` | 提炼跨模块公共基础设施到 `Src/*/Utils/` 并同步登记工具表 | `utility-registry.md` |
| `07-isolated-testing.md` | 编写 `.NET 10` xUnit 无头测试、C++20 ASan 内存检测与切换 `Test/.gdignore` | `scripts/toggle_test_gdignore.py`、`GodotFramework.Tests.csproj.tpl`、`CppTestsCMakeLists.txt.tpl` |

3. **Step 3 交付前自动化闭环**：更新三张注册表，确认 `Test/.gdignore` 状态，并执行 `verify_guardrails.py` 做到 **0 违规交付**。

---

### 2.2 `Src/` 五级单向分层架构与资产/测试隔离

<p align="center">
  <img src="docs/images/03_architecture_layers.svg" alt="Src 五级单向分层架构全景图" width="100%" />
</p>

- **五级严格单向依赖链**：`Bootstrap` ──▶ `Presentation` ──▶ `Logic` ──▶ `Data` ──▶ `Utils`。
  - **`Bootstrap`（组合根层）**：全工程唯一允许实例化各层 `internal` 模块实现类并按逆序执行 `Dispose()` 的入口（挂载于 `assets/scenes/boot/app_bootstrap.tscn`）。
  - **`Presentation`（表现层）**：挂载在 `.tscn` 上的 `Node2D` / `Node3D` / `Control` 视图脚本与 `MultiMesh` 渲染桥接器。严禁在此层直接修改核心状态、写伤害/经济公式或调用 P/Invoke。
  - **`Logic`（核心逻辑层）**：C# 侧脱离 `Godot.Node` 纯净实现业务架构（`ECS`、`Hybrid-DOD`、`MVP`、`MVVM`、`DDD`、`StateChart`），并通过 `.NET 10` `[LibraryImport]` 调度 `Src/Cpp/` 下的纯 C++20 批处理算子。
  - **`Data`（数据契约层）**：跨语言 `Pack = 4` POD 结构体、只读配置表（`assets/configs/`）与存档 DTO。
  - **`Utils`（通用底座层）**：零业务领域依赖的高性能基础设施。
- **模块单一门面铁律（Single Gatekeeper）**：每个业务模块目录有且仅有一个对外公开接口文件（C# 为 `I<ModuleName>Module.cs`，C++ 为 `<module_name>_api.h`），内部实现类一律声明为 `internal`，跨模块严禁穿透引用子目录内部命名空间。
- **引擎扫描精准隔离（`.gdignore`）**：
  - `Src/Cpp/.gdignore`：阻止 Godot 编辑器扫描 C++ 源码与 CMake `build/` 数千个编译中间文件，彻底消除切回编辑器时的重导入卡顿；
  - `docs/.gdignore`：隔离仓库文档配图；
  - `Test/.gdignore`：发布打包时将本地实验沙盒完全挡在 `.pck` 之外。

---

### 2.3 Scheme 2：C# (.NET 10) ↔ 纯 C++20 跨语言内存安全模型

<p align="center">
  <img src="docs/images/04_pinvoke_lifecycle.svg" alt="Scheme 2 C# 与 C++20 跨语言内存安全模型" width="100%" />
</p>

框架采用 **C# 主控引擎生命周期 + 纯标准 C++20 动态库承担密集计算** 的混合范式，并内置五条跨语言安全防线：

1. **谁分配谁释放 + `SafeNativeHandle` 托管**：所有 C++ 上下文指针（如 `SpatialWorld*`）必须封装在继承自 `SafeNativeHandle` 的 RAII 句柄类中，严禁裸存 `nint`。
2. **`extern "C"` `noexcept` 异常防火墙**：C++ 导出函数统一使用 `Src/Cpp/Utils/NativeAbi/native_abi_guard.hpp` 中的 `GodotNativeAbi::ExecuteGuarded([&]() { ... })` 捕获一切内部异常并转为标准负数错误码，C# 侧由 `NativeErrorGuard.ThrowIfFailed(...)` 翻译为清晰的托管异常，杜绝进程闪退。
3. **4 字节对齐 POD 与编译期双端校验**：共享结构体禁用 `bool` 与 `string`（标志位统一用 `byte` / `uint8_t`），C# 标注 `[StructLayout(LayoutKind.Sequential, Pack = 4)]`，C++ 调用 `ASSERT_BLITTABLE_POD_STRUCT(Type, ExpectedBytes)` 在编译期锁死内存布局。
4. **瞬时固定（Ephemeral Pinning）与零 GC 租借**：C++ 绝不跨调用缓存 `fixed` 传入的栈/池指针；临时连续缓冲统一通过 `using var _buf = SpanBufferRental<T>.Rent(count)` 从共享池零分配租借。
5. **三端自适应动态库解析（`NativeLibraryResolver`）**：自动识别运行环境，无缝兼容 **Godot 编辑器**、**独立导出可执行包** 与 **脱离 Godot 宿主的 `dotnet test` 命令行无头测试**（内置 `IsGodotNativeRuntimeActive()` 门禁，防止无头环境下误触未初始化的 `GodotSharp` 原生函数指针引发段错误）。

---

### 2.4 预置 7 组零 GC 基础设施工具库（防重复造轮子）

所有预置工具均位于 `Src/CSharp/Utils/` 与 `Src/Cpp/Utils/` 下，并由守卫脚本与 `references/utility-registry.md` 实时双向校验：

| 工具分类 | 核心类型与关键 API | 零 GC | 功能简述 |
| :--- | :--- | :---: | :--- |
| **`NativeInterop` (C#)** | `SafeNativeHandle`、`NativeLibraryResolver.EnsureRegistered` | 是 | C++ 不透明指针 RAII 安全基类 + 跨平台（`.dll`/`.so`/`.dylib`）多程序集三态动态库加载器。 |
| **`MemoryPool` (C#)** | `SpanBufferRental<T>.Rent`、`FixedRingBuffer<T>` | 是 | 基于 `ArrayPool<T>.Shared` 的 `ref struct` 零堆分配缓冲租借器 + 固定容量环形队列。 |
| **`PrefabPool` (C#)** | `PrefabPoolUtil` (`Prewarm`/`Acquire<T>`/`Release`/`ClearAll`)、`IPoolablePrefab` | 是（预热后） | `.tscn` 预制体池化管理器；回收时自动脱离 `SceneTree` 与物理世界，彻底杜绝隐藏节点“幽灵碰撞”与重复回收。 |
| **`GodotCache` (C#)** | `StringNameCache.Get`、`GodotContractUtil.EnsureExportAssigned<T>` | 是（首查后） | 线程安全 `StringName` 驻留池（支持编辑器程序集热重载自动释放）+ `_Ready()` 阶段 `[Export]` 空引用快速失败断言。 |
| **`MathSpatial` (C#)** | `FastMathUtil` (`ExpDecay*`、`ToFlatIndex2D/3D`、`IsInBounds2D/3D`、`OverlapsAabb2D/3D`)、`SplitMix64Rng` | 是 | 帧率无关指数平滑阻尼、2D/3D 扁平网格索引与包围盒相交检测、确定性 64 位随机数生成器。 |
| **`Diagnostics` (C#)** | `ValueStopwatch.StartNew`、`NativeErrorGuard.ThrowIfFailed` | 是 | 值类型微秒级高精度计时器 + C++ `extern "C"` 返回状态码断言与异常转换器。 |
| **`NativeAbi` (C++)** | `MODULE_ABI_EXPORT`、`GodotNativeAbi::ExecuteGuarded`、`ASSERT_BLITTABLE_POD_STRUCT` | 是 | C++20 跨平台符号导出宏、与 C# 镜像对齐的状态码常量、POD 静态断言宏与 `noexcept` 异常防火墙。 |

---

### 2.5 编码、注释与 `_camelCase` 临时变量规范速览

全工程通过 `.editorconfig`（开启 `EnforceCodeStyleInBuild`）与 `verify_guardrails.py` 强制执行统一的 C# / C++ 命名规范，**特别区分“业务语义局部变量”与“短生命周期临时变量”**：

- **常量 / 宏 / 枚举值**：`ALL_UPPER_SNAKE_CASE`（如 `MAX_AGENT_COUNT`、`ERR_NULL_ARGUMENT`）
- **类 / 结构体 / 接口 / 方法 / 全局静态变量**：`PascalCase`（如 `SpatialSimModule`、`StepBatchSafe()`、`GlobalTickCount`）
- **函数参数 & 贯穿方法主逻辑的语义变量**：`camelCase`（如 `deltaTime`、`dragMultiplier`、`spawnOrigin`）
- **所有临时变量 & 私有瞬态字段**：**必须以 `_` 开头（`_camelCase`）**，包括 `for` / `foreach` 循环变量、`fixed` 指针、`using` 租借句柄、中间计算暂存值以及类 `private` 字段：

```csharp
public void UpdateProjectiles(Span<ProjectileDto> activeBatch, float deltaTime)
{
    // 语义局部变量 -> camelCase
    float dragFactor = MathF.Max(0.0f, 1.0f - 0.05f * deltaTime);

    // 循环索引与临时暂存变量 -> 必须使用 _camelCase
    for (int _index = 0; _index < activeBatch.Length; _index++)
    {
        ref ProjectileDto _proj = ref activeBatch[_index];
        float _gravityStep = GRAVITY_ACCEL * deltaTime;
        _proj.VelY = (_proj.VelY - _gravityStep) * dragFactor;
    }
}
```

---

## 三、从 0 到 1 完整使用教学

### 环境准备

| 工具依赖 | 推荐版本 | 用途说明 |
| :--- | :--- | :--- |
| **Godot Engine (.NET Edition)** | **`4.7.2+`**（兼容 `4.6.x` / `4.8+`） | 必须下载带 `.NET` 支持的编辑器版本 |
| **.NET SDK** | **`.NET 10.0 LTS`**（含 C# 14） | 编译 C# 主工程与运行 `dotnet test` 无头测试 |
| **CMake + C++20 编译器** | `CMake 3.22+` + MSVC 2022 / GCC 13+ / Clang 16+ | 编译 `Src/Cpp/` 纯标准 C++20 原生动态库与 ASan 测试 |
| **Python** | `Python 3.10+` | 运行项目初始化、测试沙盒切换与静态架构守卫脚本 |
| **Git + Git LFS** | `git 2.30+` + `git-lfs` | 管理源码及 `.glb` / `.png` / `.dll` / `.so` 等二进制资产 |

---

### 教学 1：Day-0 项目初始化（空仓新建 vs 接管已有工程）

#### 方式 A：克隆本仓库，从零创建新游戏工程（推荐）

```bash
# 1. 克隆仓库到你的新游戏目录
git clone https://github.com/Aoi114514/Godot_CSharp_Cpp_Skill_Framework.git MyAwesomeGame
cd MyAwesomeGame

# 2. 查看当前工程初始化就绪状态
python3 .agents/skills/godot-framework-router/scripts/init_project.py --status

# 3. 一键完成初始化（指定项目显示名与主玩法架构：ECS | Hybrid-DOD | MVP | MVVM | DDD | StateChart）
python3 .agents/skills/godot-framework-router/scripts/init_project.py \
  --name "MyAwesomeGame" \
  --arch "ECS" \
  --init-git
```

执行完成后，脚本会自动为你生成并配置好：
- `project.godot`（已绑定主启动场景 `res://assets/scenes/boot/app_bootstrap.tscn` 并启用原生库导出插件）；
- `GodotFramework.sln` 与 `GodotFramework.csproj`（锁定 `Godot.NET.Sdk/4.7.2` + `net10.0` + `C# 14.0`）；
- `Src/CSharp/Bootstrap/GameBootstrap.cs`（组合根生命周期入口）；
- `addons/native_export_helper/{plugin.cfg,NativeLibExportPlugin.cs}`（跨平台导出自动拷贝动态库插件）；
- 更新 `project-profile.yaml` 中的项目名与主架构配置。此时直接使用 Godot 4.7 .NET 编辑器打开目录即可运行！

#### 方式 B：将本框架接入已在 Godot 编辑器中创建的工程

如果你已经先用 Godot 编辑器创建了 `project.godot` 并点击了 *Project -> Tools -> C# -> Create C# Solution*：
1. 将本仓库中的 `.agents/`、`Src/`、`assets/`、`Directory.Build.props`、`.editorconfig`、`.gitignore`、`.gitattributes`、`project-profile.yaml`、`AGENTS.md`、`CLAUDE.md` 复制到你的项目根目录；
2. 执行同样的初始化命令：
   ```bash
   python3 .agents/skills/godot-framework-router/scripts/init_project.py --name "YourExistingGame" --arch "MVP"
   ```
3. 脚本会**自动保留并接管**你现有的 `project.godot`、`.sln` 和 `.csproj`；同时根目录的 **`Directory.Build.props`** 会通过 MSBuild 自动为你的工程注入 `net10.0`、`AllowUnsafeBlocks`、`EnforceCodeStyleInBuild`、`InternalsVisibleTo("GodotFramework.Tests")` 以及 `Test/` / `Src/Cpp/` 编译排除规则，无需手动修改 `.csproj`。

---

### 教学 2：如何驱动 AI Agent 按规范开发新功能

使用 Claude Code、Codex、Cursor 或 Antigravity 打开本项目后，无需手动粘贴规则文件，直接输入业务需求即可。例如：

```text
请帮我设计并实现一个弹幕空间宽相碰撞模块 BulletGrid：
1. 在 Src/Cpp/BulletGrid/ 下实现基于均匀网格的 C++20 批量碰撞检测内核；
2. 在 Src/CSharp/Data/BulletGrid/ 定义 Pack=4 的共享结构体，在 Src/CSharp/Logic/BulletGrid/ 封装 SafeNativeHandle 与 [LibraryImport] 桥接；
3. 在 Src/CSharp/Presentation/BulletGrid/ 提供基于 MultiMeshInstance3D 预制体容器的批量渲染同步器；
4. 在 Test/ 下补充 C++ ASan 测试与 C# xUnit 无头测试，最后通过守卫脚本验证。
```

AI Agent 会自动按 `AGENTS.md` -> `SKILL.md` 仅加载相关的 `01`、`02`、`03`、`04`、`07` 子技能，复用 `SpanBufferRental`、`SafeNativeHandle` 与 `NativeErrorGuard`，并在结束前自动同步注册表、跑通 `verify_guardrails.py`。

---

### 教学 3：手把手接入 C++20 原生算力模块与 C# `.NET 10` 桥接

如果你想手动体验一套跨语言高性能模块的完整搭建流程，只需 3 步：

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
        SpatialWorld* contextPtr, AgentDto* itemsPtr, int32_t itemCount, float deltaTime) noexcept;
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

- 从 `templates/IModuleTemplate.cs.tpl` 创建模块唯一公开接口 `ISpatialSimModule.cs`；
- 从 `templates/NativeBridgeTemplate.cs.tpl` 创建内部桥接类 `SpatialSimNativeBridge.cs`（静态构造函数内已预置 `NativeLibraryResolver.EnsureRegistered`，自动按平台加载 `spatial_sim.dll` / `libspatial_sim.so` / `libspatial_sim.dylib`）；
- 在 `Src/CSharp/Bootstrap/GameBootstrap.cs` 的 `_Ready()` 中调用 `RegisterModule(...)` 托管其生命周期。

#### 第 3 步：登记模块接口目录

在 `.agents/skills/godot-framework-router/references/module-interface-catalog.md` 中添加两行记录（去掉 `*(Template)*` 标记）：

```markdown
| `Logic (C++)` | `SpatialSim` | *(None)* | `Src/Cpp/SpatialSim/spatial_sim_api.h` | C++20 空间批处理步进内核 |
| `Logic (C#)` | `SpatialSim` | *(None)* | `Src/CSharp/Logic/SpatialSim/ISpatialSimModule.cs` | C# 逻辑编排与安全句柄封装 |
```

---

### 教学 4：制作 `.tscn` 原子预制体与零 GC 对象池复用

本框架**严禁在 C# 运行时通过 `new Node*()` 拼装场景或 UI**。正确流程如下：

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

    public Node3D SpawnSpark(Vector3 worldPos)
    {
        Node3D _instance = PrefabPoolUtil.Acquire<Node3D>(_sparkPrefab!, this);
        _instance.GlobalPosition = worldPos;
        return _instance;
    }

    public void RecycleSpark(Node3D activeSpark)
    {
        PrefabPoolUtil.Release(_sparkPrefab!, activeSpark);
    }
}
```

---

### 教学 5：无头 CLI 单元测试（xUnit + C++ ASan）与沙盒切换

所有单元测试、基准测试与实验场景均严格隔离在本地未追踪的 `Test/` 目录中：

```bash
# 1. 一键生成 C# (.NET 10 xUnit) 与 C++20 (ASan/UBSan) 测试工程，并保持导出安全模式
python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode export --scaffold-tests

# 2. 无需启动 Godot 编辑器，直接在命令行运行 C# 逻辑层与 P/Invoke 跨语言集成测试
dotnet test Test/CSharpTests/GodotFramework.Tests.csproj

# 3. 编译并运行开启了 AddressSanitizer + UBSan 的 C++20 内存越界/泄漏测试
cmake -S Test/CppTests -B Test/CppTests/build
cmake --build Test/CppTests/build
ctest --test-dir Test/CppTests/build --output-on-failure

# 4. 当你需要在 Godot 编辑器里交互运行 Test/SandboxScenes/ 下的压测场景时：
python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode editor

# 5. 压测完毕或准备打包游戏前，切回导出隔离模式（重新生成 Test/.gdignore）：
python3 .agents/skills/godot-framework-router/scripts/toggle_test_gdignore.py --mode export
```

---

### 教学 6：静态架构守卫自检与跨平台打包发布

每次提交代码或正式打包前，运行静态守卫脚本完成全仓 11 大类合规审计：

```bash
python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py
```

守卫脚本覆盖的检查项一览：

| 规则编号 | 自动审计内容 |
| :--- | :--- |
| `[GIT-01..05]` | 校验 `.gitignore` 对 `/Test/`、`.godot/`、`export_credentials.cfg` 的保护，确保 `Test/` 内零文件被 Git 追踪 |
| `[PROFILE-01..02]` | 校验 `dotnet_target: "net10.0"`，并在存在业务模块时强制检查 `primary_architecture` 已脱离 `"UNSET"` |
| `[ARCH-00..03]` | 拦截遗留 `Code/` 目录、强制每模块唯一 `I*Module.cs` 门面、拦截跨模块私自引用他人内部子模块命名空间 |
| `[LAYER-01..03]` | 校验五级单向依赖、禁止 `Logic`/`Data` 继承 `Node`、禁止 `Src/` 或 `assets/` 反向引用 `Test/` |
| `[PINVOKE-01..02]` | 全局禁用旧式 `[DllImport]`；强制 `[LibraryImport]` 仅出现在 `Src/CSharp/Logic/` |
| `[PREFAB-01..02]` | 全局拦截运行时 `new Node*()` / `new Control()` / `new CSG*3D()` 及脆弱相对路径 `GetNode("../...")` |
| `[PERF-01]` | 拦截 `Presentation/` 与 `Logic/` 层引入 `System.Linq` 导致的闭包与 GC 分配 |
| `[NAME-01..02]` | 跨行词法剥离后精准校验 C# / C++ 循环、指针固定与句柄变量的 `_camelCase` 前缀规范 |
| `[CPP-01..03]` | 强制 `Src/Cpp/.gdignore` 存在、每 C++ 模块唯一 `*_api.h`、禁用 `godot_cpp/` 头文件 |
| `[ASSET-01..03]` | 强制 `assets/` 全小写 `snake_case`、拦截 `.tscn` 内 `CSG*3D` 节点、校验 ThorVG `.svg` 属性合规性 |
| `[REG-01..02]` | 双向校验磁盘源码/工具/资源与三张 Markdown 注册表的一致性，杜绝漏登或死链 |

**打包发布提示**：通过 `init_project.py` 初始化后，`addons/native_export_helper/` 插件默认已生成并启用。在 Godot 编辑器执行 Windows / Linux / macOS 导出时，`NativeLibExportPlugin` 会自动将对应平台的 `.dll` / `.so` / `.dylib` 复制到游戏可执行文件同级目录（置于 `.pck` 外部以供操作系统动态加载器直接映射）。

---

## 四、工程完整目录结构速查

```text
Godot_CSharp_Cpp_Skill_Framework/
├── AGENTS.md & CLAUDE.md                # 跨平台 AI Agent 单入口引导契约
├── README.md                            # 图文架构说明与从 0 到 1 使用教学
├── project-profile.yaml                 # 项目元数据、Godot 4.7.2 + .NET 10 配置与主架构门禁
├── Directory.Build.props                # 全局 .NET 10 / C# 14 编译参数、分析器与编译隔离规则
├── .editorconfig                        # UTF-8 / LF 与 Roslyn 命名风格强约束
├── .gitignore & .gitattributes          # Git 忽略规则与 Git LFS 二进制资产规则
├── docs/                                # 仓库文档图文资源（含 .gdignore 排除引擎导入）
│   ├── .gdignore
│   └── images/                          # 架构、路由、P/Invoke 内存模型矢量图解
├── Src/                                 # 一方核心源代码主目录
│   ├── CSharp/
│   │   ├── Bootstrap/                   # 组合根层：模块注册组装与退出逆序释放
│   │   ├── Presentation/                # 表现层：.tscn 视图脚本与 MultiMesh 渲染提交
│   │   ├── Logic/                       # 逻辑层：主玩法架构实现与 .NET 10 [LibraryImport] 桥接
│   │   ├── Data/                        # 数据层：Pack=4 POD 共享结构体、配置表与存档 DTO
│   │   └── Utils/                       # 6 大预置零 GC C# 工具集（NativeInterop/MemoryPool/PrefabPool/...）
│   └── Cpp/
│       ├── .gdignore                    # 隔离 C++ 源码与 CMake 中间产物不被 Godot 扫描
│       ├── CMakeLists.txt               # C++20 多配置构建脚本（直出 assets/native/<os_arch>/）
│       ├── ThirdParty/                  # 第三方 C/C++ 纯头文件库或 SDK
│       └── Utils/NativeAbi/             # C++20 导出宏、镜像状态码与 noexcept 异常防火墙
├── addons/                              # Godot 编辑器插件（native_export_helper 在初始化时生成）
├── assets/                              # 全小写 snake_case 游戏资源目录（assets/<type>/<purpose>/）
│   ├── scenes/                          # boot/, levels_assembled/, prefabs_{actors,env,ui,vfx}/
│   ├── configs/                         # gameplay_tables/, balance_profiles/
│   ├── materials/ & fonts/              # shared_pbr/, shared_ui/, ui_typography/
│   ├── models/ & textures/ & shaders/   # Blender .glb、图集/PBR 贴图、UI/空间 Shader
│   ├── svg/ & audio/                    # ThorVG 纯白矢量图标、BGM/音效
│   └── native/                          # win_x64/, linux_x64/, macos_universal/ 编译产物目录
└── .agents/skills/godot-framework-router/
    ├── SKILL.md                         # 轻量主路由表（唯一冷启动加载文件）
    ├── subskills/00..07.md              # 8 份按需加载领域规范文档
    ├── references/*.md                  # 模块接口目录、工具注册表、非代码资产台账
    ├── templates/*.tpl                  # 15 个确定性工程、桥接、插件、预制体与测试模板
    └── scripts/*.py                     # init_project.py / verify_guardrails.py / toggle_test_gdignore.py
```
