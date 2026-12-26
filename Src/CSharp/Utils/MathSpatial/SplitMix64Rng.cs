using System;
using System.Runtime.CompilerServices;

namespace GodotFramework.Utils.MathSpatial;

/// <summary>Deterministic mutable stream. Use one owner per stream; copying duplicates the current sequence.</summary>
public struct SplitMix64Rng
{
    public const ulong GOLDEN_GAMMA = 0x9E3779B97F4A7C15UL;
    public const ulong MIX_CONST_A = 0xBF58476D1CE4E5B9UL;
    public const ulong MIX_CONST_B = 0x94D049BB133111EBUL;

    private ulong _state;

    public SplitMix64Rng(ulong initialSeed)
    {
        _state = initialSeed;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public ulong NextUInt64()
    {
        ulong zVal = (_state += GOLDEN_GAMMA);
        zVal = (zVal ^ (zVal >> 30)) * MIX_CONST_A;
        zVal = (zVal ^ (zVal >> 27)) * MIX_CONST_B;
        return zVal ^ (zVal >> 31);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public float NextFloat01()
    {
        return (NextUInt64() >> 40) * (1.0f / (1UL << 24));
    }

    public int NextRange(int minInclusive, int maxExclusive)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual(minInclusive, maxExclusive);
        uint span = (uint)(maxExclusive - minInclusive);
        return minInclusive + (int)(NextUInt64() % span);
    }
}
