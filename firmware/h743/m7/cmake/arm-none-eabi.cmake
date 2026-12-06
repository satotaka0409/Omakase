set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)

# ホスト向けの試しリンクをしない。arm-none-eabi-gcc は PC 用の実行ファイルを出せない。
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
set(CMAKE_C_COMPILER_WORKS TRUE CACHE INTERNAL "" FORCE)
set(CMAKE_CXX_COMPILER_WORKS TRUE CACHE INTERNAL "" FORCE)
set(CMAKE_ASM_COMPILER_WORKS TRUE CACHE INTERNAL "" FORCE)

# クロスコンパイル中でも、コンパイラ自体はホストの PATH と下のインストール先から探す。
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

set(_arm_bins "")
if(DEFINED ENV{ARM_TOOLCHAIN_BIN} AND NOT "$ENV{ARM_TOOLCHAIN_BIN}" STREQUAL "")
    list(APPEND _arm_bins "$ENV{ARM_TOOLCHAIN_BIN}")
endif()

file(GLOB _arm_installed
    "C:/Program Files (x86)/Arm GNU Toolchain arm-none-eabi/*/bin"
    "C:/Program Files/Arm GNU Toolchain arm-none-eabi/*/bin"
)
list(APPEND _arm_bins ${_arm_installed})

find_program(ARM_NONE_EABI_GCC NAMES arm-none-eabi-gcc HINTS ${_arm_bins} REQUIRED)
get_filename_component(_arm_bin "${ARM_NONE_EABI_GCC}" DIRECTORY)

set(CMAKE_C_COMPILER "${ARM_NONE_EABI_GCC}" CACHE FILEPATH "arm-none-eabi-gcc" FORCE)
set(CMAKE_CXX_COMPILER "${_arm_bin}/arm-none-eabi-g++.exe" CACHE FILEPATH "arm-none-eabi-g++" FORCE)
set(CMAKE_ASM_COMPILER "${ARM_NONE_EABI_GCC}" CACHE FILEPATH "arm-none-eabi-gcc" FORCE)
set(CMAKE_OBJCOPY "${_arm_bin}/arm-none-eabi-objcopy.exe" CACHE FILEPATH "arm-none-eabi-objcopy" FORCE)
set(CMAKE_OBJDUMP "${_arm_bin}/arm-none-eabi-objdump.exe" CACHE FILEPATH "arm-none-eabi-objdump" FORCE)
set(CMAKE_SIZE "${_arm_bin}/arm-none-eabi-size.exe" CACHE FILEPATH "arm-none-eabi-size" FORCE)

unset(_arm_bins)
unset(_arm_installed)
unset(_arm_bin)
