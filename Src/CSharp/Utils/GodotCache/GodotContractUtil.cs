using System;
using Godot;

namespace GodotFramework.Utils.GodotCache;

/// <summary>Check exported references in _Ready on the engine thread. Failures allocate diagnostic text.</summary>
public static class GodotContractUtil
{
    public static T EnsureExportAssigned<T>(T? exportedValue, string exportFieldName, Node ownerNode) where T : class
    {
        ArgumentNullException.ThrowIfNull(ownerNode);
        if (exportedValue is not null)
        {
            return exportedValue;
        }

        string sceneOrigin = string.IsNullOrEmpty(ownerNode.SceneFilePath)
            ? ownerNode.GetPath().ToString()
            : ownerNode.SceneFilePath;

        throw new InvalidOperationException(
            $"[Prefab Export Missing] Unassigned [Export] '{exportFieldName}' ({typeof(T).Name}) on node '{ownerNode.Name}' in '{sceneOrigin}'.");
    }
}
