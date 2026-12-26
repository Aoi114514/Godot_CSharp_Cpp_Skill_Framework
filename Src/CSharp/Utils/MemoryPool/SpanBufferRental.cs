using System;
using System.Buffers;
using System.Runtime.CompilerServices;

namespace GodotFramework.Utils.MemoryPool;

/// <summary>Single-owner, synchronous ArrayPool rental. A pool miss can allocate; contents are not initialized.</summary>
/// <remarks>Never copy this value or persist its Span. Dispose the original once, after every consumer has finished.</remarks>
/// <example><code>using var rental = SpanBufferRental&lt;float&gt;.Rent(count); rental.Span.Clear();</code></example>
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

    public readonly int Length => _rentedArray is null ? 0 : _requestedLength;

    public static SpanBufferRental<T> Rent(int exactLength)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(exactLength);
        if (exactLength == 0)
        {
            return new SpanBufferRental<T>(null, 0);
        }

        T[] backing = ArrayPool<T>.Shared.Rent(exactLength);
        return new SpanBufferRental<T>(backing, exactLength);
    }

    public void Dispose()
    {
        T[]? toReturn = _rentedArray;
        _rentedArray = null;
        if (toReturn is not null)
        {
            ArrayPool<T>.Shared.Return(toReturn, clearArray: RuntimeHelpers.IsReferenceOrContainsReferences<T>());
        }
    }
}
