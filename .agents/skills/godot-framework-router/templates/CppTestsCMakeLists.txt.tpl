cmake_minimum_required(VERSION 3.22)
project(GodotNativeCppTests LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
enable_testing()

option(ENABLE_ASAN "Enable AddressSanitizer & UndefinedBehaviorSanitizer" ON)

include_directories(
    "${CMAKE_CURRENT_SOURCE_DIR}/../../Src/Cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/../../Src/Cpp/Utils"
    "${CMAKE_CURRENT_SOURCE_DIR}/../../Src/Cpp/ThirdParty"
)

if(MSVC)
    add_compile_options(/W4 /Od /Zi /EHsc)
    if(ENABLE_ASAN)
        add_compile_options(/fsanitize=address)
    endif()
else()
    add_compile_options(-Wall -Wextra -g -O1)
    if(ENABLE_ASAN)
        add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer)
        add_link_options(-fsanitize=address,undefined)
    endif()
endif()

# Example ASan Test Target (Uncomment or duplicate per C++ module under Src/Cpp/<ModuleName>/)
# add_executable(spatial_sim_tests
#     spatial_sim_tests.cpp
#     ../../Src/Cpp/SpatialSim/spatial_sim_core.cpp
# )
# add_test(NAME SpatialSimTests COMMAND spatial_sim_tests)
