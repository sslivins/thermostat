# ESP-IDF 6.1 project: thermostat firmware skeleton (Gate 2a).
# Board-specific code (pins, expander, ADC channels) arrives with the board
# port once hw-electronics fixes the pin contract (issue #3).
cmake_minimum_required(VERSION 3.22)
set(EXTRA_COMPONENT_DIRS "${CMAKE_CURRENT_LIST_DIR}/components")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(thermostat)
