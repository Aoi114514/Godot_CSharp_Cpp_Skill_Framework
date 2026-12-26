namespace GodotFramework.Utils.PrefabPool;

/// <summary>Engine-thread hooks. Reset subscriptions, transient state and effects on reuse.</summary>
/// <remarks>Prewarming may invoke OnPoolRelease before the first OnPoolAcquire.</remarks>
public interface IPoolablePrefab
{
    void OnPoolAcquire();
    void OnPoolRelease();
}
