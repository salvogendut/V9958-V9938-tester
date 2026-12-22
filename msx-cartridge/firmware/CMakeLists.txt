cmake_minimum_required(VERSION 3.13)

include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)

project(v9958_tester_msx C CXX ASM)
set(CMAKE_C_STANDARD 11)

pico_sdk_init()

set(ROM ${CMAKE_CURRENT_LIST_DIR}/../vdptest.rom)
set(ROM_HEADER ${CMAKE_CURRENT_BINARY_DIR}/vdptest_rom.h)
add_custom_command(OUTPUT ${ROM_HEADER}
  COMMAND ${CMAKE_COMMAND} -DROM=${ROM} -DOUT=${ROM_HEADER} -P ${CMAKE_CURRENT_LIST_DIR}/embed_rom.cmake
  DEPENDS ${ROM} ${CMAKE_CURRENT_LIST_DIR}/embed_rom.cmake)

add_executable(v9958_tester_msx main.c report.c ${ROM_HEADER})
target_include_directories(v9958_tester_msx PRIVATE ${CMAKE_CURRENT_BINARY_DIR})
# Set at build time because only then does the SDK also raise the core to 1.15 V.
target_compile_definitions(v9958_tester_msx PRIVATE SYS_CLK_HZ=200000000)
target_compile_options(v9958_tester_msx PRIVATE -Wall -Wextra)
pico_generate_pio_header(v9958_tester_msx ${CMAKE_CURRENT_LIST_DIR}/slot.pio)
target_link_libraries(v9958_tester_msx pico_stdlib hardware_pio hardware_dma hardware_pwm hardware_clocks)
pico_enable_stdio_usb(v9958_tester_msx 1)
pico_enable_stdio_uart(v9958_tester_msx 0)
pico_add_extra_outputs(v9958_tester_msx)
