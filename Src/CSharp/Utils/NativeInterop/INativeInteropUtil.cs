namespace GodotFramework.Utils.NativeInterop;

/// <summary>Compatibility surface for requesting disposal. In-flight SafeHandle references delay destruction.</summary>
public interface INativeInteropUtil
{
    void ReleaseNativeContext();
}
