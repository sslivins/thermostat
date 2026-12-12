# control_core: builds as an ESP-IDF component (ESP_PLATFORM) or as a plain
# CMake static library for host tests. No board, pin or part lives here.
set(CC_SRCS
  src/cc_sense.c
  src/cc_pfb.c
  src/cc_persist.c
  src/cc_tables.c
  src/cc_lastgasp.c
  src/cc_wdproof.c
  src/cc_climate.c
  src/cc_core.c
  src/cc_render.c
  src/cc_holdup.c
  src/cc_dui.c
  src/cc_rsst.c
)

if(ESP_PLATFORM)
  idf_component_register(SRCS ${CC_SRCS} INCLUDE_DIRS include)
  target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
else()
  add_library(control_core STATIC ${CC_SRCS})
  target_include_directories(control_core PUBLIC include)
  set_target_properties(control_core PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED ON C_EXTENSIONS OFF)
  target_compile_options(control_core PRIVATE -Wall -Wextra -Werror -Wshadow -Wstrict-prototypes)
  find_library(MATH_LIB m)
  if(MATH_LIB)
    target_link_libraries(control_core PUBLIC ${MATH_LIB})
  endif()
endif()
