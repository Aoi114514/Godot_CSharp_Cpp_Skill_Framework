using GodotFramework.Utils.MemoryPool;
using Xunit;

namespace GodotFramework.Tests;

/// <summary>Exercise the shipped pool utilities without starting Godot.</summary>
public sealed class MemoryPoolTests
{
    [Fact]
    public void FullQueueRejectsWritesAndPreservesOrderAcrossWraparound()
    {
        var queue = new FixedRingBuffer<int>(2);
        Assert.True(queue.TryEnqueue(10));
        Assert.True(queue.TryEnqueue(20));
        Assert.False(queue.TryEnqueue(30));
        Assert.True(queue.TryDequeue(out int first));
        Assert.Equal(10, first);
        Assert.True(queue.TryEnqueue(30));
        Assert.True(queue.TryDequeue(out int second));
        Assert.Equal(20, second);
        Assert.True(queue.TryDequeue(out int third));
        Assert.Equal(30, third);
        Assert.False(queue.TryDequeue(out _));
    }

    [Theory]
    [InlineData(0)]
    [InlineData(17)]
    public void RentalExposesOnlyRequestedLength(int length)
    {
        using var rental = SpanBufferRental<int>.Rent(length);
        Assert.Equal(length, rental.Span.Length);
    }

    [Fact]
    public void DisposedRentalHasNoVisibleBuffer()
    {
        var rental = SpanBufferRental<string>.Rent(3);
        rental.Span.Fill("borrowed");
        rental.Dispose();
        Assert.True(rental.Span.IsEmpty);
        Assert.Equal(0, rental.Length);
        rental.Dispose(); // Re-disposing this instance must not return the array twice.
    }
}
