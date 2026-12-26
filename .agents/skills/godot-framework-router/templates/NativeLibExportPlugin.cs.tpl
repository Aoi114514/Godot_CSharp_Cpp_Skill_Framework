#if TOOLS
using System;
using System.IO;
using Godot;

namespace GodotFramework.EditorTools;

/// <summary>
/// Godot EditorPlugin entry point registering <see cref="NativeLibraryExporter"/> when enabled
/// under <c>Project Settings -&gt; Plugins</c>. Place alongside <c>plugin.cfg</c> inside
/// <c>addons/native_export_helper/</c>.
/// </summary>
[Tool]
public partial class NativeLibExportPlugin : EditorPlugin
{
    private NativeLibraryExporter? _exportPlugin;

    public override void _EnterTree()
    {
        _exportPlugin = new NativeLibraryExporter();
        AddExportPlugin(_exportPlugin);
    }

    public override void _ExitTree()
    {
        if (_exportPlugin is not null)
        {
            RemoveExportPlugin(_exportPlugin);
            _exportPlugin = null;
        }
    }
}

/// <summary>
/// Automatically copies compiled C++ P/Invoke dynamic libraries (<c>.dll</c>, <c>.so</c>, <c>.dylib</c>)
/// from <c>res://assets/native/</c> beside the exported game executable (outside the <c>.pck</c> archive).
/// </summary>
[Tool]
public partial class NativeLibraryExporter : EditorExportPlugin
{
    public const string PLUGIN_NAME = "GodotNativePInvokeExporter";

    public override string _GetName() => PLUGIN_NAME;

    public override void _ExportBegin(string[] features, bool isDebug, string path, uint flags)
    {
        string subdir = "";
        string searchExt = "";

        foreach (string feature in features)
        {
            if (feature == "windows")
            {
                subdir = "win_x64";
                searchExt = "*.dll";
                break;
            }
            if (feature == "linux")
            {
                subdir = "linux_x64";
                searchExt = "*.so";
                break;
            }
            if (feature == "macos")
            {
                subdir = "macos_universal";
                searchExt = "*.dylib";
                break;
            }
        }

        if (string.IsNullOrEmpty(subdir))
        {
            return;
        }

        string absNativeDir = ProjectSettings.GlobalizePath($"res://assets/native/{subdir}");
        if (!Directory.Exists(absNativeDir))
        {
            return;
        }

        foreach (string libFile in Directory.GetFiles(absNativeDir, searchExt))
        {
            string resPath = $"res://assets/native/{subdir}/{Path.GetFileName(libFile)}";
            AddSharedObject(resPath, tags: Array.Empty<string>(), target: "");
        }
    }
}
#endif
