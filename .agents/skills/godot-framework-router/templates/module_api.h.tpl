#pragma once
#include <cstddef>
#include <cstdint>
#include "NativeAbi/native_abi_guard.hpp"

// Shared Blittable POD Struct (Must match C# [StructLayout(LayoutKind.Sequential, Pack = 4)])
#pragma pack(push, 4)
struct __MODULE_STRUCT_NAME__ {
    float PosX;
    float PosY;
    uint32_t EntityId;
    uint8_t IsActive;
    uint8_t _pad0;
    uint8_t _pad1;
    uint8_t _pad2;
};
#pragma pack(pop)

ASSERT_BLITTABLE_POD_STRUCT(__MODULE_STRUCT_NAME__, 16);
static_assert(offsetof(__MODULE_STRUCT_NAME__, PosY) == 4);
static_assert(offsetof(__MODULE_STRUCT_NAME__, EntityId) == 8);
static_assert(offsetof(__MODULE_STRUCT_NAME__, IsActive) == 12);

struct __MODULE_CONTEXT_TYPE__;

extern "C" {
    /**
     * @brief Allocates an isolated simulation context owned via C# SafeNativeHandle.
     * @note Module: __MODULE_NAME__ | Alloc-Free: false (init only) | Thread-Safe: true (distinct handles)
     */
    MODULE_ABI_EXPORT __MODULE_CONTEXT_TYPE__* __MODULE_PREFIX__CreateContext() noexcept;

    /**
     * @brief Releases a simulation context previously created by __MODULE_PREFIX__CreateContext.
     */
    MODULE_ABI_EXPORT void __MODULE_PREFIX__DestroyContext(__MODULE_CONTEXT_TYPE__* contextPtr) noexcept;

    /**
     * @brief Executes a contiguous batch step wrapped in GodotNativeAbi::ExecuteGuarded.
     * @return 0 (STATUS_OK) on success; negative error code matching NativeErrorGuard on failure.
     */
    MODULE_ABI_EXPORT int32_t __MODULE_PREFIX__StepBatch(
        __MODULE_CONTEXT_TYPE__* contextPtr,
        __MODULE_STRUCT_NAME__* itemsPtr,
        int32_t itemCount,
        float deltaSeconds) noexcept;
}
