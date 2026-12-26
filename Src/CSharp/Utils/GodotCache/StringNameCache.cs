using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Runtime.Loader;
using Godot;

namespace GodotFramework.Utils.GodotCache;

/// <summary>Intern Godot names on the engine thread. Misses create native resources.</summary>
/// <remarks>Returned names are borrowed until Clear. Stop consumers before clearing; do not dispose individual entries.</remarks>
public static class StringNameCache
{
    private static readonly ConcurrentDictionary<string, StringName> s_internPool = new(StringComparer.Ordinal);

    static StringNameCache()
    {
        AssemblyLoadContext? loadContext = AssemblyLoadContext.GetLoadContext(typeof(StringNameCache).Assembly);
        if (loadContext is not null)
        {
            loadContext.Unloading += static _ => Clear();
        }
    }

    public static StringName Get(string rawIdentifier)
    {
        ArgumentException.ThrowIfNullOrEmpty(rawIdentifier);
        if (s_internPool.TryGetValue(rawIdentifier, out StringName? cachedName))
        {
            return cachedName;
        }

        return s_internPool.GetOrAdd(rawIdentifier, static identifierKey => new StringName(identifierKey));
    }

    public static void Clear()
    {
        foreach (KeyValuePair<string, StringName> entry in s_internPool)
        {
            if (s_internPool.TryRemove(entry.Key, out StringName? removed) && removed is IDisposable disposable)
            {
                disposable.Dispose();
            }
        }
    }
}
