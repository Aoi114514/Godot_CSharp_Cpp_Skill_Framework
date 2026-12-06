using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using Godot;
using Microsoft.Win32.SafeHandles;

namespace GodotFramework.Utils.NativeInterop;

/// <summary>
/// Unified contract and static entry points for cross-platform C++ P/Invoke library loading
/// and RAII unmanaged handle management.
/// </summary>
/// <remarks>
/// Module: <c>Utils.NativeInterop</c> | Alloc-Free: <c>true (steady-state)</c> | Thread-Safe: <c>true</c>
/// </remarks>
public interface INativeInteropUtil
{
    /// <summary>
    /// Releases the underlying C++ opaque context pointer cleanly.
    /// </summary>
    void ReleaseNativeContext();
}

/// <summary>
/// Base RAII <see cref="SafeHandle"/> wrapper for C++ opaque context pointers (Scheme 2 P/Invoke).
/// Ensures deterministic cleanup on <see cref="SafeHandle.Dispose()"/> and fallback safety if an exception occurs.
/// </summary>
/// <example>
/// <code>
/// internal sealed class SpatialWorldHandle : SafeNativeHandle
/// {
///     public SpatialWorldHandle(nint rawHandle) : base(rawHandle) { }
///     protected override void DestroyNativePointer(nint validHandle) =&gt; SpatialNative.SimDestroyWorld(validHandle);
/// }
/// </code>
/// </example>
public abstract class SafeNativeHandle : SafeHandleZeroOrMinusOneIsInvalid, INativeInteropUtil
{
    protected SafeNativeHandle(nint preexistingHandle, bool ownsHandle = true)
        : base(ownsHandle)
    {
        SetHandle(preexistingHandle);
    }

    /// <summary>
    /// Returns the raw native pointer after verifying the handle has not been closed or invalidated.
    /// </summary>
    public nint DangerousGetValidPointer()
    {
        ObjectDisposedException.ThrowIf(IsClosed || IsInvalid, this);
        return handle;
    }

    /// <inheritdoc />
    public void ReleaseNativeContext()
    {
        Dispose();
    }

    /// <inheritdoc />
    protected sealed override bool ReleaseHandle()
    {
        nint _targetPtr = handle;
        handle = nint.Zero;
        if (_targetPtr != nint.Zero)
        {
            DestroyNativePointer(_targetPtr);
        }
        return true;
    }

    /// <summary>
    /// Invokes the module-specific C++ <c>extern "C"</c> destruction routine. Must never throw.
    /// </summary>
    protected abstract void DestroyNativePointer(nint validHandle);
}

/// <summary>
/// Centralized cross-platform native dynamic library resolver (<c>.dll</c>, <c>.so</c>, <c>.dylib</c>)
/// supporting Godot Editor (<c>res://assets/native/</c>), standalone exported game builds,
/// and headless CLI <c>dotnet test</c> execution without the Godot Engine host running.
/// </summary>
public static class NativeLibraryResolver
{
    public const string EDITOR_FEATURE_TAG = "editor";
    public const string WIN_SUBDIR = "win_x64";
    public const string LINUX_SUBDIR = "linux_x64";
    public const string MACOS_SUBDIR = "macos_universal";
    public const int MAX_ANCESTOR_SEARCH_DEPTH = 8;

    private static readonly object _syncLock = new();
    private static readonly HashSet<Assembly> _registeredAssemblies = new();
    private static readonly FieldInfo? _godotNativeInitializedField =
        typeof(GodotObject).Assembly
            .GetType("Godot.NativeInterop.NativeFuncs")?
            .GetField("initialized", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static);

    /// <summary>
    /// Registers <see cref="NativeLibrary.SetDllImportResolver"/> once per distinct <see cref="Assembly"/>.
    /// Safe to invoke from both the main game assembly and <c>GodotFramework.Tests</c>.
    /// </summary>
    public static void EnsureRegistered(Assembly targetAssembly)
    {
        ArgumentNullException.ThrowIfNull(targetAssembly);
        lock (_syncLock)
        {
            if (!_registeredAssemblies.Add(targetAssembly))
            {
                return;
            }
            NativeLibrary.SetDllImportResolver(targetAssembly, ResolvePlatformLibrary);
        }
    }

    /// <summary>
    /// Returns <c>true</c> only when Godot's native C++ engine has initialized <c>GodotSharp</c> icall pointers.
    /// Prevents null unmanaged function-pointer SIGSEGV crashes during standalone <c>dotnet test</c> runs.
    /// </summary>
    public static bool IsGodotNativeRuntimeActive()
    {
        return _godotNativeInitializedField?.GetValue(null) is true;
    }

    private static nint ResolvePlatformLibrary(
        string libraryName,
        Assembly assembly,
        DllImportSearchPath? searchPath)
    {
        (string _platformFolder, string _fileName) = GetPlatformTarget(libraryName);

        // 1. Standalone export & local test output directory check (pure .NET 10, zero Godot runtime dependency)
        string _baseCandidate = Path.Combine(AppContext.BaseDirectory, _fileName);
        if (TryLoadIfPresent(_baseCandidate, out nint _baseHandle))
        {
            return _baseHandle;
        }

        // 2. Headless CLI `dotnet test` & unpacked Editor workspace walk up to `<RepoRoot>/assets/native/<platform>/`
        DirectoryInfo? _cursorDir = new(AppContext.BaseDirectory);
        for (int _depth = 0; _depth < MAX_ANCESTOR_SEARCH_DEPTH && _cursorDir is not null; _depth++)
        {
            string _repoNativeCandidate = Path.Combine(
                _cursorDir.FullName, "assets", "native", _platformFolder, _fileName);
            if (TryLoadIfPresent(_repoNativeCandidate, out nint _repoHandle))
            {
                return _repoHandle;
            }
            _cursorDir = _cursorDir.Parent;
        }

        // 3. Godot Engine hosted runtime fallback (guarded against uninitialized native icalls)
        if (IsGodotNativeRuntimeActive())
        {
            string? _godotCandidate = TryResolveViaGodotRuntime(_platformFolder, _fileName);
            if (!string.IsNullOrEmpty(_godotCandidate) && TryLoadIfPresent(_godotCandidate, out nint _godotHandle))
            {
                return _godotHandle;
            }
        }

        return nint.Zero;
    }

    private static (string PlatformFolder, string FileName) GetPlatformTarget(string libraryName)
    {
        if (OperatingSystem.IsWindows())
        {
            return (WIN_SUBDIR, $"{libraryName}.dll");
        }
        if (OperatingSystem.IsMacOS())
        {
            return (MACOS_SUBDIR, $"lib{libraryName}.dylib");
        }
        return (LINUX_SUBDIR, $"lib{libraryName}.so");
    }

    private static bool TryLoadIfPresent(string candidatePath, out nint loadedHandle)
    {
        if (File.Exists(candidatePath) && NativeLibrary.TryLoad(candidatePath, out loadedHandle))
        {
            return true;
        }
        loadedHandle = nint.Zero;
        return false;
    }

    private static string? TryResolveViaGodotRuntime(string platformFolder, string fileName)
    {
        if (OS.HasFeature(EDITOR_FEATURE_TAG))
        {
            return ProjectSettings.GlobalizePath($"res://assets/native/{platformFolder}/{fileName}");
        }

        string? _exeDir = Path.GetDirectoryName(OS.GetExecutablePath());
        return string.IsNullOrEmpty(_exeDir) ? null : Path.Combine(_exeDir, fileName);
    }
}
