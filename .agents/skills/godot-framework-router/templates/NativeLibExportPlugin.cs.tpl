#if TOOLS
using System;
using System.IO;
using Godot;

namespace GodotFramework.EditorTools;

/// <summary>
/// Godot EditorPlugin entry point registering <see cref="NativeLibExportPlugin"/> when enabled
/// under <c>Project Settings -&gt; Plugins</c>. Place alongside <c>plugin.cfg</c> inside
/// <c>addons/native_export_helper/</c>.
/// </summary>
[Tool]
public partial class NativeExportHelperPlugin : EditorPlugin
{
    private NativeLibExportPlugin? _exportPlugin;

    public override void _EnterTree()
    {
        _exportPlugin = new NativeLibExportPlugin();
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
public partial class NativeLibExportPlugin : EditorExportPlugin
{
    public const string PLUGIN_NAME = "GodotNativePInvokeExporter";

    public override string _GetName() => PLUGIN_NAME;

    public override void _ExportBegin(string[] features, bool isDebug, string path, uint flags)
    {
        string _subdir = "";
        string _searchExt = "";

        foreach (string _feat in features)
        {
            if (_feat == "windows")
            {
                _subdir = "win_x64";
                _searchExt = "*.dll";
                break;
            }
            if (_feat == "linux")
            {
                _subdir = "linux_x64";
                _searchExt = "*.so";
                break;
            }
            if (_feat == "macos")
            {
                _subdir = "macos_universal";
                _searchExt = "*.dylib";
                break;
            }
        }

        if (string.IsNullOrEmpty(_subdir))
        {
            return;
        }

        string _absNativeDir = ProjectSettings.GlobalizePath($"res://assets/native/{_subdir}");
        if (!Directory.Exists(_absNativeDir))
        {
            return;
        }

        foreach (string _libFile in Directory.GetFiles(_absNativeDir, _searchExt))
        {
            string _resPath = $"res://assets/native/{_subdir}/{Path.GetFileName(_libFile)}";
            AddSharedObject(_resPath, tags: Array.Empty<string>(), target: "");
        }
    }
}
#endif
