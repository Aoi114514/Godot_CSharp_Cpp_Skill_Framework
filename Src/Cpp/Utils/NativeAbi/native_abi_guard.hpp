#pragma once
/**
 * @file native_abi_guard.hpp
 * @brief Shared C++20 P/Invoke ABI export macro, standardized status codes, POD layout validator,
 *        and noexcept exception firewall matching `Src/CSharp/Utils/Diagnostics/IDiagnosticsUtil.cs`.
 * @note Module: Cpp.Utils.NativeAbi | Alloc-Free: true | Thread-Safe: true
 */

#include <cstdint>
#include <type_traits>

#if defined(_WIN32)
    #define MODULE_ABI_EXPORT __declspec(dllexport)
#else
    #define MODULE_ABI_EXPORT __attribute__((visibility("default")))
#endif

namespace GodotNativeAbi {

inline constexpr int32_t STATUS_OK = 0;
inline constexpr int32_t ERR_NULL_ARGUMENT = -1;
inline constexpr int32_t ERR_CAUGHT_CPP_EXCEPTION = -2;
inline constexpr int32_t ERR_OUT_OF_BOUNDS = -3;
inline constexpr int32_t ERR_INVALID_STATE = -4;

/**
 * @brief Executes a callable inside an `extern "C"` boundary without ever allowing C++ exceptions
 *        to unwind into the .NET 10 CLR.
 */
template <typename TCallable>
inline int32_t ExecuteGuarded(TCallable&& actionFn) noexcept {
    try {
        return static_cast<int32_t>(actionFn());
    } catch (...) {
        return ERR_CAUGHT_CPP_EXCEPTION;
    }
}

} // namespace GodotNativeAbi

#define ASSERT_BLITTABLE_POD_STRUCT(StructType, ExpectedByteSize) \
    static_assert(sizeof(StructType) == (ExpectedByteSize), "ABI size mismatch between C++ and C# Pack=4 struct"); \
    static_assert(std::is_trivially_copyable_v<StructType>, "Shared interop struct must be trivially copyable POD"); \
    static_assert(std::is_standard_layout_v<StructType>, "Shared interop struct must have standard C layout")
