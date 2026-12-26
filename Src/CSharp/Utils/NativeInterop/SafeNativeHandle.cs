using System;
using Microsoft.Win32.SafeHandles;

namespace GodotFramework.Utils.NativeInterop;

/// <summary>Owns one native context. Pass the handle directly to synchronous LibraryImport methods.</summary>
/// <remarks>Lifetime protection is not mutual exclusion. Serialize writes and stop new calls before disposal.</remarks>
public abstract class SafeNativeHandle : SafeHandleZeroOrMinusOneIsInvalid, INativeInteropUtil
{
    protected SafeNativeHandle(nint preexistingHandle, bool ownsHandle = true)
        : base(ownsHandle)
    {
        SetHandle(preexistingHandle);
    }

    /// <summary>
    /// Compatibility only. This checks validity, not lifetime; callers must already hold a reference.
    /// </summary>
    [Obsolete("Pass SafeNativeHandle directly to LibraryImport; reading a pointer does not keep it alive.")]
    public nint DangerousGetValidPointer()
    {
        ObjectDisposedException.ThrowIf(IsClosed || IsInvalid, this);
        return handle;
    }

    /// <inheritdoc />
    public void ReleaseNativeContext()
    {
        Dispose();
    }

    /// <inheritdoc />
    protected sealed override bool ReleaseHandle()
    {
        nint targetPtr = handle;
        handle = nint.Zero;
        if (targetPtr != nint.Zero)
        {
            DestroyNativePointer(targetPtr);
        }
        return true;
    }

    /// <summary>
    /// Invokes the module-specific C++ <c>extern "C"</c> destruction routine. Must never throw.
    /// </summary>
    protected abstract void DestroyNativePointer(nint validHandle);
}
