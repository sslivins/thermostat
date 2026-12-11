idf_component_register(SRCS "main.c" "stub_hal.c"
                       INCLUDE_DIRS "."
                       REQUIRES control_core esp_timer)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
