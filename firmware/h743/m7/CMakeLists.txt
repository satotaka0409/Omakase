cmake_minimum_required(VERSION 3.23)

if(NOT CMAKE_TOOLCHAIN_FILE)
    set(CMAKE_TOOLCHAIN_FILE
        "${CMAKE_CURRENT_SOURCE_DIR}/cmake/arm-none-eabi.cmake"
        CACHE FILEPATH "ARM GCC toolchain" FORCE)
endif()

project(h743_m7 C CXX ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(OMAKASE_USE_HSE_PLL
    "PH0 の 30 MHz（HSE バイパス）から PLL で CPU 400 MHz にする。USB3300 の CLKOUT が来ているときだけ成功する。"
    OFF)

add_executable(h743_m7
    src/main.cpp
    src/system.cpp
    src/fault.cpp
    src/clock.cpp
    src/uart.cpp
    src/i2c.cpp
    src/syscalls.cpp
    third_party/cmsis/startup/startup_stm32h743xx.s
)

target_include_directories(h743_m7 PRIVATE src)
target_include_directories(h743_m7 SYSTEM PRIVATE
    third_party/cmsis/core
    third_party/cmsis/device
)

target_compile_definitions(h743_m7 PRIVATE
    STM32H743xx
    HSE_VALUE=30000000U
    OMAKASE_USE_HSE_PLL=$<BOOL:${OMAKASE_USE_HSE_PLL}>
)

target_compile_options(h743_m7 PRIVATE
    -mcpu=cortex-m7
    -mthumb
    -mfpu=fpv5-d16
    -mfloat-abi=hard
    -ffunction-sections
    -fdata-sections
    -fno-common
    --specs=nano.specs
    $<$<COMPILE_LANGUAGE:CXX>:-fno-exceptions -fno-rtti -fno-use-cxa-atexit -Wall -Wextra -Wpedantic -Wshadow -Wundef>
    $<$<COMPILE_LANGUAGE:C>:-Wall -Wextra -Wpedantic -Wshadow -Wundef>
    $<$<AND:$<COMPILE_LANGUAGE:CXX>,$<CONFIG:Debug>>:-Og -g3>
    $<$<AND:$<COMPILE_LANGUAGE:C>,$<CONFIG:Debug>>:-Og -g3>
    $<$<AND:$<COMPILE_LANGUAGE:CXX>,$<CONFIG:Release>>:-O2 -g>
    $<$<AND:$<COMPILE_LANGUAGE:C>,$<CONFIG:Release>>:-O2 -g>
)

target_link_options(h743_m7 PRIVATE
    -mcpu=cortex-m7
    -mthumb
    -mfpu=fpv5-d16
    -mfloat-abi=hard
    -nostartfiles
    --specs=nano.specs
    -Wl,--gc-sections
    -Wl,--print-memory-usage
    -Wl,-Map=$<TARGET_FILE_DIR:h743_m7>/h743_m7.map
    -T${CMAKE_CURRENT_SOURCE_DIR}/linker/stm32h743vitx.ld
)

set_target_properties(h743_m7 PROPERTIES
    OUTPUT_NAME h743_m7
    SUFFIX .elf
)

add_custom_command(TARGET h743_m7 POST_BUILD
    COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:h743_m7> $<TARGET_FILE_DIR:h743_m7>/h743_m7.hex
    COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:h743_m7> $<TARGET_FILE_DIR:h743_m7>/h743_m7.bin
    COMMAND ${CMAKE_SIZE} --format=berkeley $<TARGET_FILE:h743_m7>
    VERBATIM
)
