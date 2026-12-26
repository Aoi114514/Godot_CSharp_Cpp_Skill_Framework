namespace GodotFramework.Utils.MemoryPool;

/// <summary>Count, capacity and reset surface for a bounded container. No synchronization is implied.</summary>
public interface IMemoryPoolUtil
{
    int Count { get; }
    int Capacity { get; }
    void Clear();
}
