/** @file native_abi_tests.cpp
 *  @brief Test the actual exception firewall; use exit codes even under NDEBUG.
 */
#include "Utils/NativeAbi/native_abi_guard.hpp"
#include <string_view>

int main(int argc, char** argv) {
    using namespace GodotNativeAbi;
    if (argc != 2) {
        return 2;
    }
    const std::string_view testName = argv[1];
    if (testName == "status") {
        return ExecuteGuarded([] { return STATUS_OK; }) == 0 &&
               ExecuteGuarded([] { return ERR_OUT_OF_BOUNDS; }) == -3 ? 0 : 1;
    }
    if (testName == "exception") {
        return ExecuteGuarded([]() -> int { throw 42; }) == ERR_CAUGHT_CPP_EXCEPTION ? 0 : 1;
    }
    return 2;
}
