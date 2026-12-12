cmake_minimum_required(VERSION 3.16)
project(control_core_host_tests C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

# Unity: the copy inside ESP-IDF (same version CI pins), else fetch v2.6.0.
set(UNITY_DIR "$ENV{IDF_PATH}/components/unity/unity/src" CACHE PATH "Unity src directory")
if(NOT EXISTS "${UNITY_DIR}/unity.c")
  include(FetchContent)
  FetchContent_Declare(unity_src
    GIT_REPOSITORY https://github.com/ThrowTheSwitch/Unity.git
    GIT_TAG v2.6.0)
  FetchContent_MakeAvailable(unity_src)
  set(UNITY_DIR "${unity_src_SOURCE_DIR}/src")
endif()
message(STATUS "Unity: ${UNITY_DIR}")

add_library(unity STATIC ${UNITY_DIR}/unity.c)
target_include_directories(unity PUBLIC ${UNITY_DIR})
target_compile_definitions(unity PUBLIC UNITY_INCLUDE_DOUBLE UNITY_SUPPORT_64)

option(CC_SANITIZE "Build with ASan/UBSan" ON)
if(CC_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all)
  add_link_options(-fsanitize=address,undefined)
endif()

add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../../components/control_core ${CMAKE_BINARY_DIR}/control_core)

add_library(sim STATIC sim.c)
target_link_libraries(sim PUBLIC control_core)
target_compile_options(sim PRIVATE -Wall -Wextra -Werror)

enable_testing()
set(CC_TESTS
  test_tables
  test_sense_render
  test_persist
  test_lastgasp
  test_wdproof
  test_climate
  test_core
  test_review
  test_review2
  test_review3
  test_property
  test_holdup
  test_dui
  test_rsst
)
foreach(t ${CC_TESTS})
  add_executable(${t} ${t}.c)
  target_link_libraries(${t} PRIVATE sim unity)
  target_compile_options(${t} PRIVATE -Wall -Wextra -Werror -Wno-missing-field-initializers)
  add_test(NAME ${t} COMMAND ${t})
endforeach()
