using System;
using System.Buffers;

namespace GodotFramework.Utils.MemoryPool;

/// <summary>
/// Unified contract for zero-GC pooled buffer rentals and fixed-capacity ring buffers.
/// </summary>
/// <remarks>
/// Module: <c>Utils.MemoryPool</c> | Alloc-Free: <c>true</c> | Thread-Safe: <c>true (Shared ArrayPool)</c>
/// </remarks>
public interface IMemoryPoolUtil
{
    int Count { get; }
    int Capacity { get; }
    void Clear();
}

/// <summary>
/// Capacity constants for zero-GC pooled buffer utilities.
/// </summary>
public static class MemoryPoolConstants
{
    public const int MIN_RING_CAPACITY = 16;
}

/// <summary>
/// Zero-heap-allocation <c>ref struct</c> RAII rental wrapper around <see cref="ArrayPool{T}.Shared"/>.
/// Always invoke with <c>using var _rental = SpanBufferRental&lt;T&gt;.Rent(count);</c> to guarantee return.
/// </summary>
/// <example>
/// <code>
/// using var _scratchBuffer = SpanBufferRental&lt;AgentDto&gt;.Rent(activeCount);
/// Span&lt;AgentDto&gt; _workSpan = _scratchBuffer.Span;
/// </code>
/// </example>
public ref struct SpanBufferRental<T>
{
    private T[]? _rentedArray;
    private readonly int _requestedLength;

    private SpanBufferRental(T[]? rentedArray, int requestedLength)
    {
        _rentedArray = rentedArray;
        _requestedLength = requestedLength;
    }

    public readonly Span<T> Span =>
        _rentedArray is null ? Span<T>.Empty : _rentedArray.AsSpan(0, _requestedLength);

    public readonly int Length => _requestedLength;

    public static SpanBufferRental<T> Rent(int exactLength)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(exactLength);
        if (exactLength == 0)
        {
            return new SpanBufferRental<T>(null, 0);
        }

        T[] _backing = ArrayPool<T>.Shared.Rent(exactLength);
        return new SpanBufferRental<T>(_backing, exactLength);
    }

    public void Dispose()
    {
        T[]? _toReturn = _rentedArray;
        _rentedArray = null;
        if (_toReturn is not null)
        {
            ArrayPool<T>.Shared.Return(_toReturn, clearArray: false);
        }
    }
}

/// <summary>
/// Fixed-capacity, allocation-free circular buffer for cross-layer command/event queuing without GC pressure.
/// </summary>
public sealed class FixedRingBuffer<T> : IMemoryPoolUtil where T : struct
{
    private readonly T[] _storage;
    private int _headIndex;
    private int _tailIndex;
    private int _currentCount;

    public FixedRingBuffer(int capacity = MemoryPoolConstants.MIN_RING_CAPACITY)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(capacity, 1);
        _storage = new T[capacity];
    }

    public int Count => _currentCount;
    public int Capacity => _storage.Length;

    public bool TryEnqueue(in T itemValue)
    {
        if (_currentCount == _storage.Length)
        {
            return false;
        }

        _storage[_tailIndex] = itemValue;
        _tailIndex = (_tailIndex + 1) % _storage.Length;
        _currentCount++;
        return true;
    }

    public bool TryDequeue(out T itemValue)
    {
        if (_currentCount == 0)
        {
            itemValue = default;
            return false;
        }

        itemValue = _storage[_headIndex];
        _headIndex = (_headIndex + 1) % _storage.Length;
        _currentCount--;
        return true;
    }

    public void Clear()
    {
        _headIndex = 0;
        _tailIndex = 0;
        _currentCount = 0;
    }
}
