using System;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using GodotFramework.Utils.Diagnostics;
using GodotFramework.Utils.NativeInterop;

namespace GodotFramework.Logic.__MODULE_NAME__;

/// <summary>
/// Blittable 4-byte packed struct shared across C# and C++ (<c>Src/Cpp/__MODULE_NAME__/</c>).
/// Never include <c>bool</c>, <c>string</c>, or managed references.
/// </summary>
[StructLayout(LayoutKind.Sequential, Pack = 4)]
public struct __MODULE_STRUCT_NAME__
{
    public float PosX;
    public float PosY;
    public uint EntityId;
    public byte IsActive;
    private readonly byte _pad0;
    private readonly byte _pad1;
    private readonly byte _pad2;
}

/// <summary>
/// RAII handle wrapping the C++ opaque <c>__MODULE_CONTEXT_TYPE__*</c> pointer.
/// </summary>
internal sealed class __MODULE_NAME__ContextHandle : SafeNativeHandle
{
    public __MODULE_NAME__ContextHandle(nint rawPointer)
        : base(rawPointer, ownsHandle: true)
    {
    }

    protected override void DestroyNativePointer(nint validHandle)
    {
        __MODULE_NAME__NativeMethods.__MODULE_PREFIX__DestroyContext(validHandle);
    }
}

/// <summary>
/// Source-generated .NET 10 <see cref="LibraryImportAttribute"/> bridge for <c>__NATIVE_LIB_NAME__</c>.
/// Restricted strictly to the <c>Logic</c> layer (<c>Presentation</c> and <c>Data</c> MUST NOT call P/Invoke directly).
/// </summary>
/// <remarks>
/// Module: <c>Logic.__MODULE_NAME__</c> | Alloc-Free: <c>true (steady-state)</c> | Thread-Safe: <c>true (distinct handles)</c>
/// </remarks>
internal static partial class __MODULE_NAME__NativeMethods
{
    public const string NATIVE_LIB_NAME = "__NATIVE_LIB_NAME__";

    static __MODULE_NAME__NativeMethods()
    {
        NativeLibraryResolver.EnsureRegistered(typeof(__MODULE_NAME__NativeMethods).Assembly);
    }

    [LibraryImport(NATIVE_LIB_NAME)]
    [UnmanagedCallConv(CallConvs = new[] { typeof(CallConvCdecl) })]
    internal static partial nint __MODULE_PREFIX__CreateContext();

    [LibraryImport(NATIVE_LIB_NAME)]
    [UnmanagedCallConv(CallConvs = new[] { typeof(CallConvCdecl) })]
    internal static partial void __MODULE_PREFIX__DestroyContext(nint contextPtr);

    [LibraryImport(NATIVE_LIB_NAME)]
    [UnmanagedCallConv(CallConvs = new[] { typeof(CallConvCdecl) })]
    internal static unsafe partial int __MODULE_PREFIX__StepBatch(
        nint contextPtr,
        __MODULE_STRUCT_NAME__* itemsPtr,
        int itemCount,
        float deltaTime);

    public static unsafe void StepBatchSafe(
        __MODULE_NAME__ContextHandle contextHandle,
        Span<__MODULE_STRUCT_NAME__> itemsSpan,
        float deltaTime)
    {
        ArgumentNullException.ThrowIfNull(contextHandle);
        if (itemsSpan.IsEmpty)
        {
            return;
        }

        nint _rawContextPtr = contextHandle.DangerousGetValidPointer();
        fixed (__MODULE_STRUCT_NAME__* _pinnedItemsPtr = itemsSpan)
        {
            int _status = __MODULE_PREFIX__StepBatch(_rawContextPtr, _pinnedItemsPtr, itemsSpan.Length, deltaTime);
            NativeErrorGuard.ThrowIfFailed(_status, nameof(__MODULE_PREFIX__StepBatch));
        }
    }
}
