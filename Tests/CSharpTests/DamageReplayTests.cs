using System.Collections.Generic;
using GodotFramework.Utils.MemoryPool;
using Xunit;

namespace GodotFramework.Tests;

/// <summary>Test fixture only: the producer keeps unaccepted commands for the next tick.</summary>
public sealed class DamageReplayTests
{
    private readonly record struct DamageCommand(int Sequence, int Amount);
    private readonly record struct HealthSnapshot(int Tick, int Health, int Pending, int RejectedAttempts);

    private static HealthSnapshot[] Replay(int commandCount)
    {
        var queue = new FixedRingBuffer<DamageCommand>(128);
        var snapshots = new List<HealthSnapshot>();
        int health = 1000;
        int nextToSend = 0;
        int nextToApply = 0;
        int rejectedAttempts = 0;
        // Include a quiet tick to expose accidental re-delivery after draining.
        for (int tick = 1; tick <= 4; tick++)
        {
            while (nextToSend < commandCount)
            {
                if (!queue.TryEnqueue(new DamageCommand(nextToSend, 1)))
                {
                    rejectedAttempts++;
                    break; // Do not advance the producer's cursor or block the game thread.
                }
                nextToSend++;
            }

            while (queue.TryDequeue(out DamageCommand command))
            {
                Assert.Equal(nextToApply++, command.Sequence);
                health -= command.Amount;
            }
            snapshots.Add(new(tick, health, commandCount - nextToApply, rejectedAttempts));
        }
        Assert.Equal(commandCount, nextToApply);
        return snapshots.ToArray();
    }

    [Theory]
    [InlineData(127, 0)]
    [InlineData(128, 0)]
    [InlineData(129, 1)]
    public void BoundaryHonorsCapacity(int count, int retries)
    {
        var trace = Replay(count);
        Assert.Equal(retries, trace[0].RejectedAttempts);
        Assert.Equal(new HealthSnapshot(4, 1000 - count, 0, retries), trace[^1]);
    }

    [Fact]
    public void OverloadReplaysWithNoLostOrDuplicateDamage()
    {
        HealthSnapshot[] expected = [new(1, 872, 172, 1), new(2, 744, 44, 2),
                                     new(3, 700, 0, 2), new(4, 700, 0, 2)];
        Assert.Equal(expected, Replay(300));
        Assert.Equal(expected, Replay(300));
    }
}
