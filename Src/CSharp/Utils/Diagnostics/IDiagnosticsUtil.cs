using System;
using System.Diagnostics;
using System.Runtime.CompilerServices;

namespace GodotFramework.Utils.Diagnostics;

/// <summary>
/// Unified contract for zero-allocation profiling timers and native P/Invoke status assertions.
/// </summary>
/// <remarks>
/// Module: <c>Utils.Diagnostics</c> | Alloc-Free: <c>true</c> | Thread-Safe: <c>true</c>
/// </remarks>
/// <example>
/// <code>
/// ValueStopwatch _timer = ValueStopwatch.StartNew();
/// int _status = SpatialNative.SimStepBatch(_worldPtr, _agentsPtr, agentCount, deltaTime);
/// NativeErrorGuard.ThrowIfFailed(_status, nameof(SpatialNative.SimStepBatch));
/// double _elapsedUs = _timer.GetElapsedMicroseconds();
/// </code>
/// </example>
public interface IDiagnosticsUtil
{
    double GetElapsedMicroseconds();
}

/// <summary>
/// Zero-allocation value-type high-resolution timer replacing heap-allocated <see cref="Stopwatch"/> instances.
/// </summary>
/// <remarks>
/// Module: <c>Utils.Diagnostics</c> | Alloc-Free: <c>true</c> | Thread-Safe: <c>true</c>
/// </remarks>
public readonly struct ValueStopwatch : IDiagnosticsUtil
{
    public const double MICROSECONDS_PER_SECOND = 1_000_000.0;
    public const double MILLISECONDS_PER_SECOND = 1_000.0;

    private static readonly double _timestampToSeconds = 1.0 / Stopwatch.Frequency;
    private readonly long _startTimestamp;

    private ValueStopwatch(long startTimestamp)
    {
        _startTimestamp = startTimestamp;
    }

    public bool IsActive => _startTimestamp != 0;

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static ValueStopwatch StartNew() => new(Stopwatch.GetTimestamp());

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public double GetElapsedMilliseconds()
    {
        long _deltaTicks = Stopwatch.GetTimestamp() - _startTimestamp;
        return _deltaTicks * _timestampToSeconds * MILLISECONDS_PER_SECOND;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public double GetElapsedMicroseconds()
    {
        long _deltaTicks = Stopwatch.GetTimestamp() - _startTimestamp;
        return _deltaTicks * _timestampToSeconds * MICROSECONDS_PER_SECOND;
    }
}

/// <summary>
/// Standardized status code constants and guard assertions for C++ <c>extern "C"</c> P/Invoke return values.
/// Mirrors <c>Src/Cpp/Utils/NativeAbi/native_abi_guard.hpp</c>.
/// </summary>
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
        string _reason = nativeStatusCode switch
        {
            ERR_NULL_ARGUMENT => "Null pointer or invalid handle passed to C++ backend",
            ERR_CAUGHT_CPP_EXCEPTION => "C++ backend caught an internal exception across extern \"C\" firewall",
            ERR_OUT_OF_BOUNDS => "Buffer count or index out of bounds in C++ backend",
            ERR_INVALID_STATE => "C++ simulation context is in an invalid state",
            _ => "Unrecognized native backend error code"
        };

        throw new InvalidOperationException(
            $"[Native P/Invoke Failure] '{nativeFunctionName}' returned {nativeStatusCode}: {_reason}.");
    }
}
