using System;
using System.Collections.Generic;
using Godot;
using GodotFramework.Utils.PrefabPool;

namespace GodotFramework.Bootstrap;

/// <summary>
/// Composition Root attached to <c>res://assets/scenes/boot/app_bootstrap.tscn</c>.
/// Exclusively wires <c>Data -&gt; Logic -&gt; Presentation</c> modules at startup and disposes
/// reverse-ordered lifecycles (including C++ <c>SafeNativeHandle</c> contexts and pooled prefabs) on shutdown.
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
        // Register & initialize modules in strict bottom-up dependency order:
        // 1. Data repositories / config tables
        // 2. Logic services / ECS systems / C++ native bridges
        // 3. Presentation HUD / World coordinators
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

        for (int _index = _registeredModules.Count - 1; _index >= 0; _index--)
        {
            _registeredModules[_index].Dispose();
        }
        _registeredModules.Clear();
        PrefabPoolUtil.ClearAll();
    }
}
