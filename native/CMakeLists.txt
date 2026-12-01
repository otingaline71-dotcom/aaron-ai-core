cmake_minimum_required(VERSION 3.15)
project(aaron_native_core VERSION 6.1 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(aaron_native_core SHARED aaron_native_core.cpp)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(aaron_native_core PRIVATE -O3 -fvisibility=hidden)
endif()
set_target_properties(aaron_native_core PROPERTIES
    OUTPUT_NAME "aaron_native_core"
    PREFIX ""
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/../aaron_ai/native/lib"
)
