using System;
using System.Runtime.CompilerServices;
using Godot;

namespace GodotFramework.Utils.MathSpatial;

/// <summary>
/// Unified contract for zero-allocation spatial math, frame-rate independent damping, 2D/3D grid indexing,
/// AABB intersection tests, and deterministic <c>SplitMix64</c> RNG.
/// </summary>
/// <remarks>
/// Module: <c>Utils.MathSpatial</c> | Alloc-Free: <c>true</c> | Thread-Safe: <c>true (pure functions)</c>
/// </remarks>
/// <example>
/// <code>
/// Vector3 _smoothedPos = FastMathUtil.ExpDecayVec3(currentPos, targetPos, FastMathUtil.DEFAULT_DECAY_SHARPNESS, deltaTime);
/// SplitMix64Rng _rng = new(initialSeed: 42UL);
/// float _roll = _rng.NextFloat01();
/// </code>
/// </example>
public interface IMathSpatialUtil
{
}

/// <summary>
/// High-performance, zero-allocation spatial math, frame-rate independent damping, and flat 2D/3D grid indexing.
/// </summary>
public static class FastMathUtil
{
    public const float EPSILON_SMALL = 1e-6f;
    public const float DEFAULT_DECAY_SHARPNESS = 16.0f;

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static float ExpDecay(float currentVal, float targetVal, float decaySharpness, float deltaTime)
    {
        float _blendFactor = MathF.Exp(-decaySharpness * deltaTime);
        return targetVal + (currentVal - targetVal) * _blendFactor;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static Vector2 ExpDecayVec2(Vector2 currentVec, Vector2 targetVec, float decaySharpness, float deltaTime)
    {
        float _blendFactor = MathF.Exp(-decaySharpness * deltaTime);
        return targetVec + (currentVec - targetVec) * _blendFactor;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static Vector3 ExpDecayVec3(Vector3 currentVec, Vector3 targetVec, float decaySharpness, float deltaTime)
    {
        float _blendFactor = MathF.Exp(-decaySharpness * deltaTime);
        return targetVec + (currentVec - targetVec) * _blendFactor;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static int ToFlatIndex2D(int cellX, int cellY, int gridWidth)
    {
        return cellY * gridWidth + cellX;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static int ToFlatIndex3D(int cellX, int cellY, int cellZ, int gridWidth, int gridHeight)
    {
        return (cellZ * gridHeight + cellY) * gridWidth + cellX;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static bool IsInBounds2D(int cellX, int cellY, int gridWidth, int gridHeight)
    {
        return (uint)cellX < (uint)gridWidth && (uint)cellY < (uint)gridHeight;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static bool IsInBounds3D(int cellX, int cellY, int cellZ, int gridWidth, int gridHeight, int gridDepth)
    {
        return (uint)cellX < (uint)gridWidth
            && (uint)cellY < (uint)gridHeight
            && (uint)cellZ < (uint)gridDepth;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static bool OverlapsAabb2D(
        float minAx, float minAy, float maxAx, float maxAy,
        float minBx, float minBy, float maxBx, float maxBy)
    {
        return minAx <= maxBx && maxAx >= minBx && minAy <= maxBy && maxAy >= minBy;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static bool OverlapsAabb3D(
        float minAx, float minAy, float minAz, float maxAx, float maxAy, float maxAz,
        float minBx, float minBy, float minBz, float maxBx, float maxBy, float maxBz)
    {
        return minAx <= maxBx && maxAx >= minBx
            && minAy <= maxBy && maxAy >= minBy
            && minAz <= maxBz && maxAz >= minBz;
    }
}

/// <summary>
/// Allocation-free, deterministic 64-bit <c>SplitMix64</c> RNG value struct for reproducible procedural generation.
/// </summary>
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
        ulong _zVal = (_state += GOLDEN_GAMMA);
        _zVal = (_zVal ^ (_zVal >> 30)) * MIX_CONST_A;
        _zVal = (_zVal ^ (_zVal >> 27)) * MIX_CONST_B;
        return _zVal ^ (_zVal >> 31);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public float NextFloat01()
    {
        return (NextUInt64() >> 40) * (1.0f / (1UL << 24));
    }

    public int NextRange(int minInclusive, int maxExclusive)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual(minInclusive, maxExclusive);
        uint _span = (uint)(maxExclusive - minInclusive);
        return minInclusive + (int)(NextUInt64() % _span);
    }
}
