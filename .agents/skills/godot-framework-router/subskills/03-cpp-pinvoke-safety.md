# Subskill 03: C# Main + Pure C++ P/Invoke Memory Safety & Interop Specification

## 1. Architectural Positioning (Scheme 2)
- **No `godot-cpp`, No SCons Required**: C++ modules under `Src/Cpp/` are pure standard C++20 dynamic libraries built with CMake (`Src/Cpp/CMakeLists.txt` / `templates/CMakeLists.txt.tpl`). `Src/Cpp/.gdignore` ensures Godot never imports C++ sources or CMake intermediates.
- **Complete Engine Decoupling**: C++ code NEVER includes Godot headers. It processes pure memory buffers, SIMD math, graph/grid algorithms, procedural generation data, or third-party C/C++ SDKs (`Src/Cpp/ThirdParty/`).
- **Modern .NET 10 Interop**: C# exclusively uses compile-time source-generated `[LibraryImport]` (`AllowUnsafeBlocks = true` via `Directory.Build.props`, scaffolded from `templates/NativeBridgeTemplate.cs.tpl`) strictly inside `Src/CSharp/Logic/`, NEVER legacy `[DllImport]` (enforced by `[PINVOKE-01..02]` in `verify_guardrails.py`).

---

## 2. Five Ironclad Memory Safety Laws

### Law 1: Strict Ownership ("Allocator Frees") & `SafeNativeHandle` Wrapping
- Never `malloc`/`new` memory in C++ and free it via C# `Marshal.FreeHGlobal` (or vice versa).
- Every C++ stateful context (`SimWorld*`, `PathfinderContext*`) MUST be wrapped in a C# subclass of `SafeNativeHandle` (`Src/CSharp/Utils/NativeInterop/INativeInteropUtil.cs`). Never store raw `nint` handles without a `SafeHandle` owner.

### Law 2: Exception Firewall Across `extern "C"`
- Allowing a C++ exception to unwind across `extern "C"` into the .NET CLR crashes the process immediately.
- Include `"NativeAbi/native_abi_guard.hpp"` (`Src/Cpp/Utils/NativeAbi/native_abi_guard.hpp`), mark every exported C++ function `noexcept`, wrap bodies in `GodotNativeAbi::ExecuteGuarded([&]() { ... })`, and validate return codes on the C# side via `NativeErrorGuard.ThrowIfFailed(...)` (`Src/CSharp/Utils/Diagnostics/IDiagnosticsUtil.cs`).

### Law 3: Blittable POD Structs & Dual-Side `static_assert`
- Shared structs between `Src/CSharp/Data/` (or `Logic` bridges) and `Src/Cpp/` MUST contain **only fixed-width unmanaged primitives** (`float`, `double`, `int32_t`/`int`, `uint32_t`/`uint`, `uint8_t`/`byte`).
- **NEVER put `bool` or `string` inside shared structs** (use `byte` / `uint8_t` with `0` and `1` for flags).
- Explicitly enforce `[StructLayout(LayoutKind.Sequential, Pack = 4)]` in C# and `#pragma pack(push, 4)` + `ASSERT_BLITTABLE_POD_STRUCT(T, ExpectedSize)` in C++.

### Law 4: Ephemeral Pinning & Pre-`unsafe` Bounds Validation
- Validate span/buffer length (`ArgumentOutOfRangeException.ThrowIfNegative`) BEFORE entering `unsafe` blocks.
- C++ MUST NEVER cache or store a pointer passed via C# `fixed (T* _ptr = span)` beyond the synchronous duration of that function call! For temporary scratch buffers, rent via `SpanBufferRental<T>.Rent(...)` (`Src/CSharp/Utils/MemoryPool/`).

### Law 5: GC-Immune Native Callbacks
- When C++ needs to invoke a C# callback, NEVER pass an unpinned `Action`/`Delegate` instance. Always use static `[UnmanagedCallersOnly(CallConvs = new[] { typeof(CallConvCdecl) })]` methods passed as `delegate* unmanaged[Cdecl]<int, void>`.

---

## 3. Cross-Platform Dynamic Library Resolution & Export Packaging
1. **Multi-Environment Resolution**: Call `NativeLibraryResolver.EnsureRegistered(typeof(MyBridge).Assembly)` inside your P/Invoke bridge's static constructor (`templates/NativeBridgeTemplate.cs.tpl`). It resolves `.dll` / `.so` / `.dylib` across:
   - Standalone exported builds (beside executable / `AppContext.BaseDirectory`),
   - Headless CLI `dotnet test` (walks ancestor directories to `assets/native/<os_arch>/` with zero Godot runtime dependency),
   - Godot Editor (`res://assets/native/<os_arch>/`).
2. **CMake Multi-Config Output**: Always use `configure_godot_native_target(<target_name>)` in `Src/Cpp/CMakeLists.txt` so Visual Studio/MSVC and Xcode emit binaries directly into `assets/native/<os_arch>/` without `/Release` or `/Debug` subfolders.
3. **Export Addon**: Install both `templates/native_export_plugin.cfg.tpl` (`plugin.cfg`) and `templates/NativeLibExportPlugin.cs.tpl` (`NativeLibExportPlugin.cs`) into `addons/native_export_helper/` (automated by `scripts/init_project.py`) and enable in `Project Settings -> Plugins` so Godot copies native shared libraries beside the exported executable.
