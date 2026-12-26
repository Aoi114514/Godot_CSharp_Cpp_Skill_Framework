namespace GodotFramework.Utils.Diagnostics;

/// <summary>Elapsed time in microseconds. Prefer concrete value types in hot paths to avoid boxing.</summary>
public interface IDiagnosticsUtil
{
    double GetElapsedMicroseconds();
}
