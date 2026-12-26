using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using Godot;

namespace GodotFramework.Utils.NativeInterop;

/// <summary>Register once per assembly. Resolution can allocate, do I/O and load a native library.</summary>
/// <remarks>Warm up native entry points on the owning thread before scheduling work.</remarks>
public static class NativeLibraryResolver
{
    public const string EDITOR_FEATURE_TAG = "editor";
    public const string WIN_SUBDIR = "win_x64";
    public const string LINUX_SUBDIR = "linux_x64";
    public const string MACOS_SUBDIR = "macos_universal";
    public const int MAX_ANCESTOR_SEARCH_DEPTH = 8;

    private static readonly object s_syncLock = new();
    private static readonly HashSet<Assembly> s_registeredAssemblies = new();
    private static readonly FieldInfo? s_godotNativeInitializedField =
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
        lock (s_syncLock)
        {
            if (s_registeredAssemblies.Contains(targetAssembly))
            {
                return;
            }
            NativeLibrary.SetDllImportResolver(targetAssembly, ResolvePlatformLibrary);
            s_registeredAssemblies.Add(targetAssembly);
        }
    }

    /// <summary>
    /// Returns <c>true</c> only when Godot's native C++ engine has initialized <c>GodotSharp</c> icall pointers.
    /// Prevents null unmanaged function-pointer SIGSEGV crashes during standalone <c>dotnet test</c> runs.
    /// </summary>
    public static bool IsGodotNativeRuntimeActive()
    {
        return s_godotNativeInitializedField?.GetValue(null) is true;
    }

    private static nint ResolvePlatformLibrary(
        string libraryName,
        Assembly assembly,
        DllImportSearchPath? searchPath)
    {
        (string platformFolder, string fileName) = GetPlatformTarget(libraryName);

        // 1. Standalone export & local test output directory check (pure .NET 10, zero Godot runtime dependency)
        string baseCandidate = Path.Combine(AppContext.BaseDirectory, fileName);
        if (TryLoadIfPresent(baseCandidate, out nint baseHandle))
        {
            return baseHandle;
        }

        // 2. Headless CLI `dotnet test` & unpacked Editor workspace walk up to `<RepoRoot>/assets/native/<platform>/`
        DirectoryInfo? cursorDir = new(AppContext.BaseDirectory);
        for (int depth = 0; depth < MAX_ANCESTOR_SEARCH_DEPTH && cursorDir is not null; depth++)
        {
            string repoNativeCandidate = Path.Combine(
                cursorDir.FullName, "assets", "native", platformFolder, fileName);
            if (TryLoadIfPresent(repoNativeCandidate, out nint repoHandle))
            {
                return repoHandle;
            }
            cursorDir = cursorDir.Parent;
        }

        // 3. Godot Engine hosted runtime fallback (guarded against uninitialized native icalls)
        if (IsGodotNativeRuntimeActive())
        {
            string? godotCandidate = TryResolveViaGodotRuntime(platformFolder, fileName);
            if (!string.IsNullOrEmpty(godotCandidate) && TryLoadIfPresent(godotCandidate, out nint godotHandle))
            {
                return godotHandle;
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

        string? exeDir = Path.GetDirectoryName(OS.GetExecutablePath());
        return string.IsNullOrEmpty(exeDir) ? null : Path.Combine(exeDir, fileName);
    }
}
