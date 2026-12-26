using System;
using System.Runtime.CompilerServices;
using Godot;

namespace GodotFramework.Utils.MathSpatial;

/// <summary>Stateless spatial math. Coordinates must fit the grid and flattened int index range.</summary>
public static class FastMathUtil
{
    public const float EPSILON_SMALL = 1e-6f;
    public const float DEFAULT_DECAY_SHARPNESS = 16.0f;

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static float ExpDecay(float currentVal, float targetVal, float decaySharpness, float deltaTime)
    {
        float blendFactor = MathF.Exp(-decaySharpness * deltaTime);
        return targetVal + (currentVal - targetVal) * blendFactor;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static Vector2 ExpDecayVec2(Vector2 currentVec, Vector2 targetVec, float decaySharpness, float deltaTime)
    {
        float blendFactor = MathF.Exp(-decaySharpness * deltaTime);
        return targetVec + (currentVec - targetVec) * blendFactor;
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static Vector3 ExpDecayVec3(Vector3 currentVec, Vector3 targetVec, float decaySharpness, float deltaTime)
    {
        float blendFactor = MathF.Exp(-decaySharpness * deltaTime);
        return targetVec + (currentVec - targetVec) * blendFactor;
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
