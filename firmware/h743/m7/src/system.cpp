#include "stm32h7xx.h"

// Reset_Handler は .data をコピーする前にこの二つを呼ぶ。グローバルは触らない。

extern "C" void ExitRun0Mode() {
    // STM32H743VITx は内蔵 SMPS が無い。VCAP の 2.2µF と LDO のリセット値のままにする。
}

extern "C" void SystemInit() {
    SCB->CPACR |= (0xFUL << 20);
    __DSB();
    __ISB();
    SCB->VTOR = 0x08000000UL;
    SCB->SHCSR |= SCB_SHCSR_USGFAULTENA_Msk | SCB_SHCSR_BUSFAULTENA_Msk | SCB_SHCSR_MEMFAULTENA_Msk;
}
