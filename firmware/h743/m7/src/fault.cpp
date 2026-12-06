#include "stm32h7xx.h"

namespace {

[[noreturn]] void halt_for_debugger() {
    if ((CoreDebug->DHCSR & CoreDebug_DHCSR_C_DEBUGEN_Msk) != 0) {
        __BKPT(0);
    }
    while (true) {
    }
}

}  // namespace

extern "C" void HardFault_Handler() { halt_for_debugger(); }
extern "C" void MemManage_Handler() { halt_for_debugger(); }
extern "C" void BusFault_Handler() { halt_for_debugger(); }
extern "C" void UsageFault_Handler() { halt_for_debugger(); }
