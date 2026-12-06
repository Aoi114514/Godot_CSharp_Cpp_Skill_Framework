using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Runtime.Loader;
using Godot;

namespace GodotFramework.Utils.GodotCache;

/// <summary>
/// Unified contract for Godot <see cref="StringName"/> interning and fail-fast <c>[Export]</c> validation.
/// </summary>
/// <remarks>
/// Module: <c>Utils.GodotCache</c> | Alloc-Free: <c>true (after first lookup)</c> | Thread-Safe: <c>true</c>
/// </remarks>
/// <example>
/// <code>
/// StringName _jumpAction = StringNameCache.Get("move_jump");
/// PackedScene validPrefab = GodotContractUtil.EnsureExportAssigned(_actorPrefab, nameof(_actorPrefab), this);
/// </code>
/// </example>
public interface IGodotCacheUtil
{
}

/// <summary>
/// Interned <see cref="StringName"/> pool preventing per-frame native string marshalling &amp; GC allocations.
/// Automatically releases native <see cref="StringName"/> handles during Godot Editor assembly hot-reload.
/// </summary>
public static class StringNameCache
{
    private static readonly ConcurrentDictionary<string, StringName> _internPool = new(StringComparer.Ordinal);

    static StringNameCache()
    {
        AssemblyLoadContext? _loadContext = AssemblyLoadContext.GetLoadContext(typeof(StringNameCache).Assembly);
        if (_loadContext is not null)
        {
            _loadContext.Unloading += static _ => Clear();
        }
    }

    public static StringName Get(string rawIdentifier)
    {
        ArgumentException.ThrowIfNullOrEmpty(rawIdentifier);
        if (_internPool.TryGetValue(rawIdentifier, out StringName? _cachedName))
        {
            return _cachedName;
        }

        return _internPool.GetOrAdd(rawIdentifier, static identifierKey => new StringName(identifierKey));
    }

    public static void Clear()
    {
        foreach (KeyValuePair<string, StringName> _entry in _internPool)
        {
            if (_internPool.TryRemove(_entry.Key, out StringName? _removed) && _removed is IDisposable _disposable)
            {
                _disposable.Dispose();
            }
        }
    }
}

/// <summary>
/// Fail-fast validation helpers for <c>[Export]</c> node/resource bindings on <c>.tscn</c> Presentation scripts.
/// </summary>
public static class GodotContractUtil
{
    public static T EnsureExportAssigned<T>(T? exportedValue, string exportFieldName, Node ownerNode) where T : class
    {
        ArgumentNullException.ThrowIfNull(ownerNode);
        if (exportedValue is not null)
        {
            return exportedValue;
        }

        string _sceneOrigin = string.IsNullOrEmpty(ownerNode.SceneFilePath)
            ? ownerNode.GetPath().ToString()
            : ownerNode.SceneFilePath;

        throw new InvalidOperationException(
            $"[Prefab Export Missing] Unassigned [Export] '{exportFieldName}' ({typeof(T).Name}) on node '{ownerNode.Name}' in '{_sceneOrigin}'.");
    }
}
