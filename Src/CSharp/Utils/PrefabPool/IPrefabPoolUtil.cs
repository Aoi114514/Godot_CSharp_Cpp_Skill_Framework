using System;
using System.Collections.Generic;
using Godot;

namespace GodotFramework.Utils.PrefabPool;

/// <summary>
/// Unified marker contract for the <c>Utils.PrefabPool</c> subsystem.
/// </summary>
public interface IPrefabPoolUtil
{
}

/// <summary>
/// Optional lifecycle hook implemented on Presentation <c>.tscn</c> root scripts to reset visual, audio,
/// and transient state cleanly when acquired from or returned to <see cref="PrefabPoolUtil"/>.
/// </summary>
/// <remarks>
/// Module: <c>Utils.PrefabPool</c> | Alloc-Free: <c>true (after Prewarm)</c> | Thread-Safe: <c>false (Main Thread SceneTree)</c>
/// </remarks>
public interface IPoolablePrefab
{
    void OnPoolAcquire();
    void OnPoolRelease();
}

/// <summary>
/// Generic <see cref="PackedScene"/> (<c>.tscn</c>) instance pool enforcing the strict "Zero Runtime <c>new Node()</c>" rule.
/// Detaches inactive instances from the <see cref="SceneTree"/> on release so pooled physics bodies (<c>Area2D/3D</c>,
/// <c>CharacterBody2D/3D</c>) and UI <c>Control</c> widgets never intercept raycasts or pollute container layouts.
/// </summary>
/// <example>
/// <code>
/// PrefabPoolUtil.Prewarm(_sparkPrefab, _vfxContainerNode, initialCount: 64);
/// SparkView _spark = PrefabPoolUtil.Acquire&lt;SparkView&gt;(_sparkPrefab, _vfxContainerNode);
/// PrefabPoolUtil.Release(_sparkPrefab, _spark);
/// </code>
/// </example>
public static class PrefabPoolUtil
{
    public const int DEFAULT_PREWARM_COUNT = 16;

    private static readonly Dictionary<string, Stack<Node>> _inactiveBuckets = new(StringComparer.Ordinal);
    private static readonly HashSet<ulong> _pooledInstanceIds = new();

    public static void Prewarm(PackedScene prefabScene, Node hostParent, int initialCount = DEFAULT_PREWARM_COUNT)
    {
        ArgumentNullException.ThrowIfNull(prefabScene);
        ArgumentNullException.ThrowIfNull(hostParent);
        ArgumentOutOfRangeException.ThrowIfNegative(initialCount);

        string _sceneKey = GetSceneBucketKey(prefabScene);
        if (!_inactiveBuckets.TryGetValue(_sceneKey, out Stack<Node>? _bucketStack))
        {
            _bucketStack = new Stack<Node>(initialCount);
            _inactiveBuckets[_sceneKey] = _bucketStack;
        }

        for (int _index = 0; _index < initialCount; _index++)
        {
            Node _warmInstance = prefabScene.Instantiate();
            // Enter tree once to trigger _Ready() fail-fast [Export] validation & shader warmup, then detach cleanly.
            hostParent.AddChild(_warmInstance);
            SuspendAndDetachNode(_warmInstance);
            _pooledInstanceIds.Add(_warmInstance.GetInstanceId());
            _bucketStack.Push(_warmInstance);
        }
    }

    public static TNode Acquire<TNode>(PackedScene prefabScene, Node targetParent) where TNode : Node
    {
        ArgumentNullException.ThrowIfNull(prefabScene);
        ArgumentNullException.ThrowIfNull(targetParent);

        string _sceneKey = GetSceneBucketKey(prefabScene);
        if (_inactiveBuckets.TryGetValue(_sceneKey, out Stack<Node>? _bucketStack))
        {
            while (_bucketStack.Count > 0)
            {
                Node _pooledCandidate = _bucketStack.Pop();
                if (!GodotObject.IsInstanceValid(_pooledCandidate))
                {
                    continue;
                }

                _pooledInstanceIds.Remove(_pooledCandidate.GetInstanceId());
                if (_pooledCandidate is TNode _typedNode)
                {
                    AttachAndActivateNode(_typedNode, targetParent);
                    return _typedNode;
                }
            }
        }

        TNode _freshInstance = prefabScene.Instantiate<TNode>();
        AttachAndActivateNode(_freshInstance, targetParent);
        return _freshInstance;
    }

    public static void Release(PackedScene prefabScene, Node activeInstance)
    {
        ArgumentNullException.ThrowIfNull(prefabScene);
        if (!GodotObject.IsInstanceValid(activeInstance))
        {
            return;
        }

        ulong _instanceId = activeInstance.GetInstanceId();
        if (!_pooledInstanceIds.Add(_instanceId))
        {
            return;
        }

        string _sceneKey = GetSceneBucketKey(prefabScene);
        if (!_inactiveBuckets.TryGetValue(_sceneKey, out Stack<Node>? _bucketStack))
        {
            _bucketStack = new Stack<Node>(DEFAULT_PREWARM_COUNT);
            _inactiveBuckets[_sceneKey] = _bucketStack;
        }

        SuspendAndDetachNode(activeInstance);
        _bucketStack.Push(activeInstance);
    }

    /// <summary>
    /// Prunes invalidated <see cref="Node"/> references while keeping valid inactive instances pooled.
    /// </summary>
    public static void PurgeInvalidEntries()
    {
        _pooledInstanceIds.Clear();
        foreach (KeyValuePair<string, Stack<Node>> _pair in _inactiveBuckets)
        {
            Stack<Node> _sourceStack = _pair.Value;
            if (_sourceStack.Count == 0)
            {
                continue;
            }

            Node[] _snapshot = _sourceStack.ToArray();
            _sourceStack.Clear();
            for (int _index = _snapshot.Length - 1; _index >= 0; _index--)
            {
                Node _candidate = _snapshot[_index];
                if (GodotObject.IsInstanceValid(_candidate))
                {
                    _sourceStack.Push(_candidate);
                    _pooledInstanceIds.Add(_candidate.GetInstanceId());
                }
            }
        }
    }

    /// <summary>
    /// Frees all pooled inactive instances deterministically (invoked on shutdown by <c>GameBootstrap</c>).
    /// </summary>
    public static void ClearAll()
    {
        foreach (KeyValuePair<string, Stack<Node>> _pair in _inactiveBuckets)
        {
            while (_pair.Value.Count > 0)
            {
                Node _pooledNode = _pair.Value.Pop();
                if (!GodotObject.IsInstanceValid(_pooledNode))
                {
                    continue;
                }

                if (_pooledNode.IsInsideTree())
                {
                    _pooledNode.QueueFree();
                }
                else
                {
                    _pooledNode.Free();
                }
            }
        }
        _inactiveBuckets.Clear();
        _pooledInstanceIds.Clear();
    }

    private static string GetSceneBucketKey(PackedScene prefabScene)
    {
        return string.IsNullOrEmpty(prefabScene.ResourcePath)
            ? prefabScene.GetInstanceId().ToString()
            : prefabScene.ResourcePath;
    }

    private static void AttachAndActivateNode(Node targetNode, Node targetParent)
    {
        Node? _currentParent = targetNode.GetParent();
        if (_currentParent is null)
        {
            targetParent.AddChild(targetNode);
        }
        else if (_currentParent != targetParent)
        {
            targetNode.Reparent(targetParent, keepGlobalTransform: false);
        }

        targetNode.SetBlockSignals(false);
        targetNode.ProcessMode = Node.ProcessModeEnum.Inherit;
        if (targetNode is CanvasItem _canvasItem)
        {
            _canvasItem.Visible = true;
        }
        else if (targetNode is Node3D _spatialNode)
        {
            _spatialNode.Visible = true;
        }

        if (targetNode is IPoolablePrefab _poolable)
        {
            _poolable.OnPoolAcquire();
        }
    }

    private static void SuspendAndDetachNode(Node targetNode)
    {
        if (targetNode is IPoolablePrefab _poolable)
        {
            _poolable.OnPoolRelease();
        }

        targetNode.SetBlockSignals(true);
        if (targetNode is CanvasItem _canvasItem)
        {
            _canvasItem.Visible = false;
        }
        else if (targetNode is Node3D _spatialNode)
        {
            _spatialNode.Visible = false;
        }
        targetNode.ProcessMode = Node.ProcessModeEnum.Disabled;

        Node? _parent = targetNode.GetParent();
        _parent?.RemoveChild(targetNode);
    }
}
