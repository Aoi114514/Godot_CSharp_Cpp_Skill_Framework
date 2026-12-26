using System;
using System.Runtime.CompilerServices;

namespace GodotFramework.Utils.Diagnostics;

/// <summary>Translate negative ABI status codes. The success path returns immediately; failure allocates an exception.</summary>
public static class NativeErrorGuard
{
    public const int STATUS_OK = 0;
    public const int ERR_NULL_ARGUMENT = -1;
    public const int ERR_CAUGHT_CPP_EXCEPTION = -2;
    public const int ERR_OUT_OF_BOUNDS = -3;
    public const int ERR_INVALID_STATE = -4;

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static void ThrowIfFailed(int nativeStatusCode, string nativeFunctionName)
    {
        if (nativeStatusCode >= STATUS_OK)
        {
            return;
        }

        ThrowNativeFailure(nativeStatusCode, nativeFunctionName);
    }

    private static void ThrowNativeFailure(int nativeStatusCode, string nativeFunctionName)
    {
        string reason = nativeStatusCode switch
        {
            ERR_NULL_ARGUMENT => "Null pointer or invalid handle passed to C++ backend",
            ERR_CAUGHT_CPP_EXCEPTION => "C++ backend caught an internal exception across extern \"C\" firewall",
            ERR_OUT_OF_BOUNDS => "Buffer count or index out of bounds in C++ backend",
            ERR_INVALID_STATE => "C++ simulation context is in an invalid state",
            _ => "Unrecognized native backend error code"
        };

        throw new InvalidOperationException(
            $"[Native P/Invoke Failure] '{nativeFunctionName}' returned {nativeStatusCode}: {reason}.");
    }
}
