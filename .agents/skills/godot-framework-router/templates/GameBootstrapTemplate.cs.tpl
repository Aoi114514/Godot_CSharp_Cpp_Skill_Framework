using System;
using System.Collections.Generic;
using Godot;
using GodotFramework.Utils.PrefabPool;

namespace __ROOT_NAMESPACE__.Bootstrap;

/// <summary>
/// Composition Root attached to <c>res://assets/scenes/boot/app_bootstrap.tscn</c>.
/// Wires dependencies at startup and disposes registered resource owners in reverse order.
/// </summary>
/// <remarks>
/// Module: <c>Bootstrap</c> | Alloc-Free: <c>false (startup/shutdown only)</c> | Thread-Safe: <c>false (Main Thread)</c>
/// </remarks>
public partial class GameBootstrap : Node
{
    private readonly List<IDisposable> _registeredModules = new();
    private bool _isDisposed;

    public override void _Ready()
    {
        // Construct dependencies before consumers. Register only owned disposable resources,
        // not borrowed views, read-only contracts or stateless systems.
    }

    public override void _Notification(int what)
    {
        if (what == NotificationWMCloseRequest || what == NotificationPredelete)
        {
            ShutdownModules();
        }
    }

    public override void _ExitTree()
    {
        ShutdownModules();
    }

    protected TModule RegisterModule<TModule>(TModule moduleInstance) where TModule : class, IDisposable
    {
        ArgumentNullException.ThrowIfNull(moduleInstance);
        _registeredModules.Add(moduleInstance);
        return moduleInstance;
    }

    private void ShutdownModules()
    {
        if (_isDisposed)
        {
            return;
        }
        _isDisposed = true;

        for (int index = _registeredModules.Count - 1; index >= 0; index--)
        {
            _registeredModules[index].Dispose();
        }
        _registeredModules.Clear();
        PrefabPoolUtil.ClearAll();
    }
}
