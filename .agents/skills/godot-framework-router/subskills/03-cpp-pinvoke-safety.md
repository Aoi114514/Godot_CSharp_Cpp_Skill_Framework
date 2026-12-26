# 03 · 原生计算与 P/Invoke 边界

## 先确定谁持有状态

- C# 编排固定步；C++20 独立动态库只接收批量数据，不包含 Godot 头文件，不调用场景树。先确认计算、复制和同步的实际成本，避免为了分层每帧跨边界逐实体调用。
- `[LibraryImport]` 只放在 `Src/CSharp/Logic/` 或 `Src/CSharp/Adapters/Native/` 的唯一桥接处，不用旧式 `[DllImport]`。`templates/NativeBridgeTemplate.cs.tpl` 默认业务命名空间 `__ROOT_NAMESPACE__.Logic.__MODULE_NAME__`，工具始终从 `GodotFramework.Utils` 引用。采用原生适配器时同步调整目录与业务命名空间，不复制两份桥接。显式替换所有占位符，核对双方导出名和调用约定。
- 原生创建后立即由一个 `SafeNativeHandle` 子类持有；检查空指针和无效句柄。分配方释放，禁止跨语言混用分配器。`DestroyNativePointer` 只调用对应、不会抛异常且允许在释放线程执行的销毁函数。线程亲和的资源另走所有者线程释放流程。

## 调用与停机

1. **同步调用直接传具体 SafeHandle 类型。** 生成的输入 marshaller 会在整个原生调用期间持有引用。`IsClosed`、`IsInvalid` 是快速失败检查；它们、`GC.KeepAlive` 和 `fixed` 均不能单独阻止并发 Dispose。不要将 `DangerousGetValidPointer()` 或 `DangerousGetHandle()` 的结果裸传给计算函数。创建返回值和销毁入口使用 `nint`，不再经该句柄重复借用。
2. **先验容量，再短时固定。** 验证计数、输出容量、索引、乘法溢出、别名约束及空批次语义。`fixed` 仅保护本次调用中 Span 指向的数据地址；返回前 C++ 必须完成所有读写，不缓存指针。异步任务应自持数据或显式转移所有权，完成或取消后再释放；不得把栈、已归还的租赁缓冲或托管短期固定地址交给异步作业。
3. **引用保护不是互斥锁。** 同一可变上下文采用单写者或外部串行化。跨上下文并行也需原生实现支持，且不能重叠写入。回调使用静态 `UnmanagedCallersOnly`、明确调用约定的函数指针及错误边界；不得让托管异常越过回调。停机时先阻止新请求、注销回调、等待在途任务和回调完成，再 Dispose、释放关联缓冲与库。不能用 Dispose 返回作为工作完成信号。
4. C++ `extern "C"` 入口标记 `noexcept`；返回状态码的入口使用 `GodotNativeAbi::ExecuteGuarded`（`Src/Cpp/Utils/NativeAbi/native_abi_guard.hpp`），创建失败返回无效指针，销毁不抛出。C# 对负状态用 `NativeErrorGuard.ThrowIfFailed`；记录失败的批次，不消费未定义的输出。

## 数据与部署验证

- 两端固定宽度 POD，标志用 `byte`/`uint8_t`；不传 `bool`、字符串、托管引用。模板中的 C# `[StructLayout(LayoutKind.Sequential, Pack = 4)]` 对应 `templates/module_api.h.tpl` 的 `#pragma pack(push, 4)` 与 `pop`。C++ `ASSERT_BLITTABLE_POD_STRUCT` 加 `offsetof`，C# `Marshal.SizeOf/OffsetOf` 和多元素哨兵往返验证大小、字段偏移、步幅及单位；GPU 布局另验。
- 在桥接静态构造函数调用 `NativeLibraryResolver.EnsureRegistered(typeof(MyBridge).Assembly)`。`Src/Cpp/CMakeLists.txt` 中为各模块调用 `configure_godot_native_target`，将库输出到 `assets/native/<platform>/`。`scripts/init_project.py` 可生成 `addons/native_export_helper/` 的配置和插件，已有工程需核对插件实际启用。分别验证编辑器、无宿主 CLI 和脱离源码的发布包；独立测试不使用要求引擎已初始化的 API。
- 最小回归：无效/已关闭句柄、调用中请求 Dispose、重复释放只销毁一次、空批次、容量不足、失败状态翻译。至少用真实动态库验证导出名及运行期行为；模拟句柄测试不能替代业务库集成验证。
