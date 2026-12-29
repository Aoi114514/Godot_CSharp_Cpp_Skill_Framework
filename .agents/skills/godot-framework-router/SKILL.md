---
name: godot-framework-router
description: Route Godot C# game design, gameplay, debugging, native C++20 interop, rendering, testing and delivery tasks by outcome. Read only matching guides.
---

# Godot 游戏研发路由 · v2.1

目标是可验证的游戏行为。不要为符合模板而改玩法、引入 C++、迁移架构或重写现有场景。下表路径相对本目录；`Src/`、`assets/`、`docs/`、`Tests/`、`project-profile.yaml` 相对项目根。只读命中的行，不扫描整个技能库。

## 1 · 先定范围与依据

- **只读**：分析、评审、估算时不初始化、不写文件、不运行有副作用的构建或引擎。`UNSET` 不阻塞。其他任务先看工作区已有修改、目标实现及调用方；不覆盖、回滚或顺带格式化他人的工作。
- **玩法或跨系统变更**：看 profile 和 `development.design_index`（默认 `docs/game/index.json`），按主题读 active 文档。以用户当前明确要求和已确认设计为准；历史草稿不是需求，路线图不是已实现功能。缺少索引的旧项目就地查当前文档和测试，不擅自立项。权威冲突会改变玩法时先列差异并确认。
- **先给出可观察结果**：玩家操作 → 状态变化 → 可见反馈；至少一个不应发生的结果。小改动一句即可。原型优先可撤销的最小方案，垂直切片验证完整循环，正式版本保留回归和迁移路径。新工程默认 Modular；既有工程沿用本地约定。破坏性迁移、引入新依赖、存档不兼容、删除资产需明确授权。
- **多子智能体协作**：派发并行子智能体前必读 `subskills/08-workflows.md` 的四条硬约束——契约与公共基元由主控先行落盘、物理写域严格互斥（Disjoint `write_scopes`）、组合根/工程文件/注册表单一集成门禁、单阶段联调闭环验收后再推进下一阶段。

## 2 · 选工作流，再选相关领域

**涉及跨帧写入、批处理、线程、资源寿命或队列时，先读 12。** 从输入到首次状态写入再到反馈，先确定数据归谁、何时读写和失败行为，再选类型与算法。单纯改文案、颜色或查资料不建系统清单。不要把“系统编程”翻译成强制 ECS、C++、多线程或零分配。

| 触发条件 | 按需阅读 | 伴随材料（用到再读） |
|---|---|---|
| 新建、接管、项目文件、启动 | `subskills/00-project-bootstrap.md` | `scripts/init_project.py`、`templates/project.godot.tpl`、`templates/GameBootstrapTemplate.cs.tpl` |
| 跨模块、新领域、依赖 | `subskills/01-architecture-layers.md` | 调用其他模块先查 `references/module-interface-catalog.md`；旧布局门面用 `templates/IModuleTemplate.cs.tpl` |
| C# / C++ 编码或性能 | `subskills/02-coding-naming-perf.md` | 已有代码局部修改勿全局改名 |
| 原生、ABI、动态库、导出插件 | `subskills/03-cpp-pinvoke-safety.md` | `templates/module_api.h.tpl`、`templates/NativeBridgeTemplate.cs.tpl`、`templates/CMakeLists.txt.tpl` |
| 场景、预制体、对象池 | `subskills/04-godot-prefab-scene.md` | `templates/prefab_node3d.tscn.tpl` 等、`references/asset-manifest.md` |
| 美术、模型、纹理、SVG | `subskills/05-asset-blender-svg.md` | `references/asset-manifest.md` |
| 新增工具、池、数学函数、封装 | `subskills/06-utils-anti-reinvent.md` | 先查 `references/utility-registry.md` |
| 自动测试、打包隔离、回归迁移 | `subskills/07-isolated-testing.md` | `scripts/run_tests.py`、`scripts/toggle_test_gdignore.py`；迁移时用 `scripts/compare_tests.py` |
| 新玩法、设计、Bug、优化、重构、多子智能体并行、发布 | `subskills/08-workflows.md` | 多智能体先定契约与互斥写域；仅持久决策用 `docs/game/README.md` |
| 操作、战斗、角色、手感、UI | `subskills/09-gameplay.md` | 选对应交互与反例，不默认堆特效 |
| Godot 运行时、输入、物理、资源、切场景 | `subskills/10-godot-runtime.md` | `scripts/smoke_scene.py` |
| 流式世界、GPU、跨端数据、渲染回归 | `subskills/11-world-render.md` | 仅有原生边界时追加 03 |
| 模拟、跨帧状态、调度、并发、资源与过载 | `subskills/12-systems-programming.md` | 新增长期跨系统约定时参考 `templates/systems.example.json`，用 `scripts/check_systems.py` 校验 |

## 3 · 以证据交付

1. 改动公共接口、工具、资源时同步对应注册表，移动/删除要反查旧路径。设计换代时同步索引和回归。运行 `python3 .agents/skills/godot-framework-router/scripts/verify_guardrails.py`；设计索引另运行 `scripts/check_design.py`。项目存在 `docs/game/systems.json` 时运行 `scripts/check_systems.py`，另用回放验证真实读写顺序。不要靠删除测试、放宽阈值或批量豁免换绿灯。
2. **代码**构建受影响目标并跑相关测试，报告通过/失败/跳过数；**场景或运行时**用匹配的 Godot .NET 冒烟；**可见变化**还要真实渲染、固定视角对照或提供人工复现；**性能**同场景前后实测；**发布**检查导出产物并在干净环境启动。只读任务只给分析证据。
3. 分开报告改动、实际执行结果、未验证项及下一条复现命令。零用例、仅编译、静态通过、无图形冒烟均不能证明玩法/画面正确。工具缺失或目标无法启动时说明阻塞，不把未验证写成通过。
