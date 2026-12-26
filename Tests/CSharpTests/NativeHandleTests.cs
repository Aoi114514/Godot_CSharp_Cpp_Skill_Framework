using System;
using System.Runtime.InteropServices.Marshalling;
using System.Threading;
using GodotFramework.Utils.NativeInterop;
using Xunit;

namespace GodotFramework.Tests;

public sealed class NativeHandleTests
{
    private sealed class ProbeHandle(nint pointer) : SafeNativeHandle(pointer)
    {
        public int Destructions;

        protected override void DestroyNativePointer(nint validHandle)
        {
            Interlocked.Increment(ref Destructions);
        }
    }

    [Fact]
    public void DisposeDuringMarshalledCallDefersDestructionUntilReturn()
    {
        using var handle = new ProbeHandle(42);
        // LibraryImport uses this marshaller for the SafeHandle input parameter.
        var input = new SafeHandleMarshaller<ProbeHandle>.ManagedToUnmanagedIn();
        try
        {
            input.FromManaged(handle);
            Assert.Equal((nint)42, input.ToUnmanaged());
            var closer = new Thread(handle.ReleaseNativeContext);
            closer.Start();
            closer.Join();
            Assert.Equal(0, handle.Destructions);
        }
        finally
        {
            input.Free();
        }
        handle.Dispose();
        Assert.Equal(1, handle.Destructions);
    }

    [Fact]
    public void AlreadyClosedInputRejectsNewBorrow()
    {
        var handle = new ProbeHandle(42);
        handle.Dispose();
        Assert.Throws<ObjectDisposedException>(() =>
        {
            var input = new SafeHandleMarshaller<ProbeHandle>.ManagedToUnmanagedIn();
            try { input.FromManaged(handle); }
            finally { input.Free(); }
        });
        Assert.Equal(1, handle.Destructions);
    }
}
