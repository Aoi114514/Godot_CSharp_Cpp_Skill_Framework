# Subskill 06: Utility Class Extraction & Anti-Reinventing-the-Wheel Protocol

## 1. Mandatory Pre-Implementation Lookup
Before writing ANY helper method, data structure, object pool, ring buffer, math interpolation routine, native interop wrapper, or Godot node validation snippet:
1. **Read `references/utility-registry.md` first**.
2. Directly reuse or cleanly extend the pre-implemented core utilities in `Src/CSharp/Utils/` and `Src/Cpp/Utils/` instead of creating private duplicates inside business modules.

---

## 2. Proactive Extraction Criteria
Keep a single-use domain helper local. Extract to `Src/CSharp/Utils/<Category>/` or `Src/Cpp/Utils/<Category>/` when concrete consumers share the same semantics, or a central invariant (e.g. native ownership) requires one implementation. Do not build speculative abstractions.

---

## 3. Structural & Documentation Requirements for Every Utility
1. **Pure Layer Independence**: `Utils/` MUST NEVER import domain or outer namespaces (`Bootstrap`, `Presentation`, `Logic`, `Data`), strictly enforced by `[LAYER-02]` in `verify_guardrails.py`.
2. **Unified Entry File & Structured Docs**:
   - C#: Expose through `I<Category>Util.cs` inside `Src/CSharp/Utils/<Category>/` with `<remarks>Module: ... | Alloc-Free: ... | Thread-Safe: ...</remarks>` and `<example><code>...</code></example>`.
   - C++: Expose through `<category>.hpp` / `<category>.h` inside `Src/Cpp/Utils/<Category>/` with Doxygen `@file`, `@brief`, and `@note` tags.
3. **Bidirectional Registry Sync (Verified on Disk)**:
   - Immediately add the file path and signature summary to `references/utility-registry.md`. `verify_guardrails.py` (`[REG-01]` & `[REG-02]`) checks both that every registered file exists AND that every `Src/*/Utils/` utility is registered!
