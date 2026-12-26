# 工具索引：按类型查找，不把目录当成一个接口

公共工具的命名空间始终是 `GodotFramework.Utils.<Category>`，与游戏根命名空间独立。每个源文件单独登记；路径检查不验证内存分配、线程安全或业务语义。除非明确说明，并发调用不保证安全。

| 类型与入口 | 文件 | 所有权、资源成本与调用限制 |
|---|---|---|
| `SafeNativeHandle` | `Src/CSharp/Utils/NativeInterop/SafeNativeHandle.cs` | 一个上下文一个所有者。直接传给 LibraryImport 同步调用，在途引用延迟销毁，不提供写互斥。 |
| `INativeInteropUtil.ReleaseNativeContext` | `Src/CSharp/Utils/NativeInterop/INativeInteropUtil.cs` | 兼容原有释放接口，语义为请求 Dispose，不是等待全部任务结束。 |
| `NativeLibraryResolver.EnsureRegistered` | `Src/CSharp/Utils/NativeInterop/NativeLibraryResolver.cs` | 注册加锁。首次解析可分配、访问文件和调用引擎；启动时预热，导出、编辑器和 CLI 分别验证。 |
| `SpanBufferRental<T>.Rent` | `Src/CSharp/Utils/MemoryPool/SpanBufferRental.cs` | 池缺货可能分配；单所有者、不复制、及时释放。先写后读，归还时含引用类型会清理。 |
| `FixedRingBuffer<T>.TryEnqueue/TryDequeue` | `Src/CSharp/Utils/MemoryPool/FixedRingBuffer.cs` | 构造分配定长数组；单线程或外部同步，满队列返回 false。含引用元素清空时为 O(容量)。 |
| `IMemoryPoolUtil` | `Src/CSharp/Utils/MemoryPool/IMemoryPoolUtil.cs` | 容器 Count、Capacity、Clear 契约，不代表并发队列。 |
| `MemoryPoolConstants` | `Src/CSharp/Utils/MemoryPool/MemoryPoolConstants.cs` | 兼容默认容量常量 `MIN_RING_CAPACITY`；实际允许任意正容量。 |
| `PrefabPoolUtil` | `Src/CSharp/Utils/PrefabPool/PrefabPoolUtil.cs` | 主线程。预热、实例化、扩容、键转换、钩子和维护均可能分配；归还给原预制体，停机 ClearAll。 |
| `IPoolablePrefab` | `Src/CSharp/Utils/PrefabPool/IPoolablePrefab.cs` | 主线程激活/回收钩子。预热时可能先收到 OnPoolRelease。 |
| `StringNameCache.Get/Clear` | `Src/CSharp/Utils/GodotCache/StringNameCache.cs` | 仅借用缓存名；未命中创建引擎对象。主线程使用，停止消费者后统一清理，不能与使用并发。 |
| `GodotContractUtil.EnsureExportAssigned` | `Src/CSharp/Utils/GodotCache/GodotContractUtil.cs` | 主线程 `_Ready` 校验；失败路径会构造诊断和异常。 |
| `FastMathUtil` | `Src/CSharp/Utils/MathSpatial/FastMathUtil.cs` | 无共享可变状态。调用者保证网格边界与扁平索引不溢出。 |
| `SplitMix64Rng` | `Src/CSharp/Utils/MathSpatial/SplitMix64Rng.cs` | 可变值类型。每条随机流一个所有者，复制会复制序列状态。 |
| `ValueStopwatch.StartNew` | `Src/CSharp/Utils/Diagnostics/ValueStopwatch.cs` | 只读计时值，热路径保留具体值类型，避免接口装箱。 |
| `IDiagnosticsUtil.GetElapsedMicroseconds` | `Src/CSharp/Utils/Diagnostics/IDiagnosticsUtil.cs` | 微秒读数契约，非跨线程同步机制。 |
| `NativeErrorGuard.ThrowIfFailed` | `Src/CSharp/Utils/Diagnostics/NativeErrorGuard.cs` | 非负状态直接返回，负状态构建异常；与原生状态码同步。 |
| `MODULE_ABI_EXPORT`、`ExecuteGuarded`、`ASSERT_BLITTABLE_POD_STRUCT` | `Src/Cpp/Utils/NativeAbi/native_abi_guard.hpp` | C++ 头文件，提供导出、异常隔离和布局检查；回调体的分配与同步由调用者负责。 |
