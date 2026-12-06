#pragma once

#include <cstdint>

namespace omakase::clock {

void init();

// PH0 の 30 MHz を HSE バイパスとして入れ、CPU 400 MHz / AHB 200 MHz / APB 100 MHz にする。
// クロックが来ていなければ SYSCLK は HSI のまま。false を返す。
bool enable_hse_pll();

std::uint32_t cpu_hz();
std::uint32_t pclk1_hz();
void delay_ms(std::uint32_t ms);

}  // namespace omakase::clock
