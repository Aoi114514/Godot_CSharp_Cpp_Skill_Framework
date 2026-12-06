using System;

namespace GodotFramework.__LAYER__.__MODULE_NAME__;

/// <summary>
/// Unified public contract for the <c>__MODULE_NAME__</c> module (<c>Src/CSharp/__LAYER__/__MODULE_NAME__/</c>).
/// Cross-module consumers MUST depend strictly on this single interface file.
/// </summary>
/// <remarks>
/// Module: <c>__LAYER__.__MODULE_NAME__</c> | Submodules aggregated via properties if applicable.
/// Concrete implementations remain <c>internal</c> and are wired inside <c>Src/CSharp/Bootstrap/</c>.
/// </remarks>
public interface I__MODULE_NAME__Module : IDisposable
{
    /// <summary>
    /// Initializes module state and binds dependencies.
    /// </summary>
    void Initialize();
}
