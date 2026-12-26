using System;
using System.Collections.Generic;
using Godot;

namespace GodotFramework.Utils.PrefabPool;

/// <summary>Engine-thread-only pool for authored scenes. Return nodes to the same prefab once.</summary>
/// <remarks>Pool misses instantiate. Keys, resizing, callbacks and maintenance can allocate.</remarks>
/// <example>
/// <code>
/// PrefabPoolUtil.Prewarm(_sparkPrefab, _vfxContainerNode, initialCount: 64);
/// SparkView spark = PrefabPoolUtil.Acquire&lt;SparkView&gt;(_sparkPrefab, _vfxContainerNode);
/// PrefabPoolUtil.Release(_sparkPrefab, spark);
/// </code>
/// </example>
public static class PrefabPoolUtil
{
    public const int DEFAULT_PREWARM_COUNT = 16;

    private static readonly Dictionary<string, Stack<Node>> s_inactiveBuckets = new(StringComparer.Ordinal);
    private static readonly HashSet<ulong> s_pooledInstanceIds = new();

    public static void Prewarm(PackedScene prefabScene, Node hostParent, int initialCount = DEFAULT_PREWARM_COUNT)
    {
        ArgumentNullException.ThrowIfNull(prefabScene);
        ArgumentNullException.ThrowIfNull(hostParent);
        ArgumentOutOfRangeException.ThrowIfNegative(initialCount);

        string sceneKey = GetSceneBucketKey(prefabScene);
        if (!s_inactiveBuckets.TryGetValue(sceneKey, out Stack<Node>? bucketStack))
        {
            bucketStack = new Stack<Node>(initialCount);
            s_inactiveBuckets[sceneKey] = bucketStack;
        }

        for (int index = 0; index < initialCount; index++)
        {
            Node warmInstance = prefabScene.Instantiate();
            // Enter tree once to trigger _Ready() fail-fast [Export] validation & shader warmup, then detach cleanly.
            hostParent.AddChild(warmInstance);
            SuspendAndDetachNode(warmInstance);
            s_pooledInstanceIds.Add(warmInstance.GetInstanceId());
            bucketStack.Push(warmInstance);
        }
    }

    public static TNode Acquire<TNode>(PackedScene prefabScene, Node targetParent) where TNode : Node
    {
        ArgumentNullException.ThrowIfNull(prefabScene);
        ArgumentNullException.ThrowIfNull(targetParent);

        string sceneKey = GetSceneBucketKey(prefabScene);
        if (s_inactiveBuckets.TryGetValue(sceneKey, out Stack<Node>? bucketStack))
        {
            while (bucketStack.Count > 0)
            {
                Node pooledCandidate = bucketStack.Pop();
                if (!GodotObject.IsInstanceValid(pooledCandidate))
                {
                    continue;
                }

                s_pooledInstanceIds.Remove(pooledCandidate.GetInstanceId());
                if (pooledCandidate is TNode typedNode)
                {
                    AttachAndActivateNode(typedNode, targetParent);
                    return typedNode;
                }
            }
        }

        TNode freshInstance = prefabScene.Instantiate<TNode>();
        AttachAndActivateNode(freshInstance, targetParent);
        return freshInstance;
    }

    public static void Release(PackedScene prefabScene, Node activeInstance)
    {
        ArgumentNullException.ThrowIfNull(prefabScene);
        if (!GodotObject.IsInstanceValid(activeInstance))
        {
            return;
        }

        ulong instanceId = activeInstance.GetInstanceId();
        if (!s_pooledInstanceIds.Add(instanceId))
        {
            return;
        }

        string sceneKey = GetSceneBucketKey(prefabScene);
        if (!s_inactiveBuckets.TryGetValue(sceneKey, out Stack<Node>? bucketStack))
        {
            bucketStack = new Stack<Node>(DEFAULT_PREWARM_COUNT);
            s_inactiveBuckets[sceneKey] = bucketStack;
        }

        SuspendAndDetachNode(activeInstance);
        bucketStack.Push(activeInstance);
    }

    /// <summary>
    /// Prunes invalidated <see cref="Node"/> references while keeping valid inactive instances pooled.
    /// </summary>
    public static void PurgeInvalidEntries()
    {
        s_pooledInstanceIds.Clear();
        foreach (KeyValuePair<string, Stack<Node>> pair in s_inactiveBuckets)
        {
            Stack<Node> sourceStack = pair.Value;
            if (sourceStack.Count == 0)
            {
                continue;
            }

            Node[] snapshot = sourceStack.ToArray();
            sourceStack.Clear();
            for (int index = snapshot.Length - 1; index >= 0; index--)
            {
                Node candidate = snapshot[index];
                if (GodotObject.IsInstanceValid(candidate))
                {
                    sourceStack.Push(candidate);
                    s_pooledInstanceIds.Add(candidate.GetInstanceId());
                }
            }
        }
    }

    /// <summary>
    /// Frees all pooled inactive instances deterministically (invoked on shutdown by <c>GameBootstrap</c>).
    /// </summary>
    public static void ClearAll()
    {
        foreach (KeyValuePair<string, Stack<Node>> pair in s_inactiveBuckets)
        {
            while (pair.Value.Count > 0)
            {
                Node pooledNode = pair.Value.Pop();
                if (!GodotObject.IsInstanceValid(pooledNode))
                {
                    continue;
                }

                if (pooledNode.IsInsideTree())
                {
                    pooledNode.QueueFree();
                }
                else
                {
                    pooledNode.Free();
                }
            }
        }
        s_inactiveBuckets.Clear();
        s_pooledInstanceIds.Clear();
    }

    private static string GetSceneBucketKey(PackedScene prefabScene)
    {
        return string.IsNullOrEmpty(prefabScene.ResourcePath)
            ? prefabScene.GetInstanceId().ToString()
            : prefabScene.ResourcePath;
    }

    private static void AttachAndActivateNode(Node targetNode, Node targetParent)
    {
        Node? currentParent = targetNode.GetParent();
        if (currentParent is null)
        {
            targetParent.AddChild(targetNode);
        }
        else if (currentParent != targetParent)
        {
            targetNode.Reparent(targetParent, keepGlobalTransform: false);
        }

        targetNode.SetBlockSignals(false);
        targetNode.ProcessMode = Node.ProcessModeEnum.Inherit;
        if (targetNode is CanvasItem canvasItem)
        {
            canvasItem.Visible = true;
        }
        else if (targetNode is Node3D spatialNode)
        {
            spatialNode.Visible = true;
        }

        if (targetNode is IPoolablePrefab poolable)
        {
            poolable.OnPoolAcquire();
        }
    }

    private static void SuspendAndDetachNode(Node targetNode)
    {
        if (targetNode is IPoolablePrefab poolable)
        {
            poolable.OnPoolRelease();
        }

        targetNode.SetBlockSignals(true);
        if (targetNode is CanvasItem canvasItem)
        {
            canvasItem.Visible = false;
        }
        else if (targetNode is Node3D spatialNode)
        {
            spatialNode.Visible = false;
        }
        targetNode.ProcessMode = Node.ProcessModeEnum.Disabled;

        Node? parent = targetNode.GetParent();
        parent?.RemoveChild(targetNode);
    }
}
