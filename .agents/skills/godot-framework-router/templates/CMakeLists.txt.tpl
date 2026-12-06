cmake_minimum_required(VERSION 3.22)
project(GodotNativeBackend LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

option(ENABLE_ASAN "Enable AddressSanitizer & UndefinedBehaviorSanitizer for CppTests" OFF)
option(BUILD_MACOS_UNIVERSAL "Build universal arm64+x86_64 binaries on macOS" ON)

if(APPLE AND BUILD_MACOS_UNIVERSAL)
    set(CMAKE_OSX_ARCHITECTURES "arm64;x86_64" CACHE STRING "macOS Universal Architectures" FORCE)
endif()

# Route compiled shared libraries directly into Godot's flat platform-specific native asset folder
if(WIN32)
    set(GODOT_NATIVE_OUT "${CMAKE_CURRENT_SOURCE_DIR}/../../assets/native/win_x64")
elseif(APPLE)
    set(GODOT_NATIVE_OUT "${CMAKE_CURRENT_SOURCE_DIR}/../../assets/native/macos_universal")
else()
    set(GODOT_NATIVE_OUT "${CMAKE_CURRENT_SOURCE_DIR}/../../assets/native/linux_x64")
endif()

include_directories(
    "${CMAKE_CURRENT_SOURCE_DIR}/Utils"
    "${CMAKE_CURRENT_SOURCE_DIR}/ThirdParty"
)

if(MSVC)
    add_compile_options(/W4 /O2 /EHsc)
    if(ENABLE_ASAN)
        add_compile_options(/fsanitize=address)
    endif()
else()
    add_compile_options(-Wall -Wextra -O3 -fvisibility=hidden)
    if(ENABLE_ASAN)
        add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer)
        add_link_options(-fsanitize=address,undefined)
    endif()
endif()

# Ensures both single-config (Ninja/Make) and multi-config (MSVC/Xcode) generators
# output directly into `${GODOT_NATIVE_OUT}` without `/Debug` or `/Release` subdirectories.
function(configure_godot_native_target TARGET_NAME)
    set_target_properties(${TARGET_NAME} PROPERTIES
        LIBRARY_OUTPUT_DIRECTORY "$<1:${GODOT_NATIVE_OUT}>"
        RUNTIME_OUTPUT_DIRECTORY "$<1:${GODOT_NATIVE_OUT}>"
    )
endfunction()

# Example Module Target (Duplicate block per C++ module under Src/Cpp/<ModuleName>/)
# add_library(spatial_sim SHARED
#     SpatialSim/spatial_sim_core.cpp
# )
# configure_godot_native_target(spatial_sim)
