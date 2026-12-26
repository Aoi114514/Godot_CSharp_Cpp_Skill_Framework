using System;
using System.Runtime.CompilerServices;

namespace GodotFramework.Utils.MemoryPool;

/// <summary>Single-owner FIFO. Construction allocates; enqueue refuses a full queue without overwriting.</summary>
/// <remarks>Not thread-safe. Check the result and choose retry, coalescing or rejection explicitly.</remarks>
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
        if (RuntimeHelpers.IsReferenceOrContainsReferences<T>())
        {
            _storage[_headIndex] = default;
        }
        _headIndex = (_headIndex + 1) % _storage.Length;
        _currentCount--;
        return true;
    }

    public void Clear()
    {
        if (RuntimeHelpers.IsReferenceOrContainsReferences<T>())
        {
            Array.Clear(_storage);
        }
        _headIndex = 0;
        _tailIndex = 0;
        _currentCount = 0;
    }
}
