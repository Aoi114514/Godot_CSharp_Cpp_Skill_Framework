using System.Diagnostics;
using System.Runtime.CompilerServices;

namespace GodotFramework.Utils.Diagnostics;

/// <summary>Immutable start timestamp. Keep the concrete value type in hot paths; interface conversion boxes it.</summary>
public readonly struct ValueStopwatch : IDiagnosticsUtil
{
    public const double MICROSECONDS_PER_SECOND = 1_000_000.0;
    public const double MILLISECONDS_PER_SECOND = 1_000.0;

    private static readonly double s_timestampToSeconds = 1.0 / Stopwatch.Frequency;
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
        long deltaTicks = Stopwatch.GetTimestamp() - _startTimestamp;
        return deltaTicks * s_timestampToSeconds * MILLISECONDS_PER_SECOND;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public double GetElapsedMicroseconds()
    {
        long deltaTicks = Stopwatch.GetTimestamp() - _startTimestamp;
        return deltaTicks * s_timestampToSeconds * MICROSECONDS_PER_SECOND;
    }
}
