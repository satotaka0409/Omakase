#include "board.hpp"
#include "clock.hpp"
#include "i2c.hpp"
#include "stm32h7xx.h"
#include "uart.hpp"

namespace {

void write_reset_flags() {
    const std::uint32_t flags = RCC->RSR;
    RCC->RSR |= RCC_RSR_RMVF;
    omakase::uart::write("reset:");
    if ((flags & RCC_RSR_PORRSTF) != 0) {
        omakase::uart::write(" POR");
    }
    if ((flags & RCC_RSR_BORRSTF) != 0) {
        omakase::uart::write(" BOR");
    }
    if ((flags & RCC_RSR_PINRSTF) != 0) {
        omakase::uart::write(" PIN");
    }
    if ((flags & RCC_RSR_SFTRSTF) != 0) {
        omakase::uart::write(" SFT");
    }
    if ((flags & RCC_RSR_IWDG1RSTF) != 0) {
        omakase::uart::write(" IWDG");
    }
    if ((flags & RCC_RSR_WWDG1RSTF) != 0) {
        omakase::uart::write(" WWDG");
    }
    if ((flags & RCC_RSR_LPWRRSTF) != 0) {
        omakase::uart::write(" LPWR");
    }
    omakase::uart::write("\r\n");
}

void write_clock() {
    omakase::uart::write("cpu_hz ");
    omakase::uart::write_u32(omakase::clock::cpu_hz());
    omakase::uart::write(" pclk1 ");
    omakase::uart::write_u32(omakase::clock::pclk1_hz());
    omakase::uart::write("\r\n");
}

void write_i2c_scan() {
    const omakase::i2c2::Scan found = omakase::i2c2::scan();
    omakase::uart::write("i2c2");
    if (found.bus_stuck) {
        omakase::uart::write(" bus_stuck");
    }
    if (found.count == 0) {
        omakase::uart::write(" none");
    }
    for (std::uint8_t i = 0; i < found.count; ++i) {
        omakase::uart::write(" ");
        omakase::uart::write_hex8(found.address[i]);
    }
    omakase::uart::write("\r\n");
}

}  // namespace

int main() {
    omakase::clock::init();
    omakase::uart::init(omakase::clock::pclk1_hz(), omakase::board::kUartBaud);

    omakase::uart::write("\r\nOmakase H743 M7 HeadCircuit\r\n");
    write_reset_flags();
    write_clock();

#if OMAKASE_USE_HSE_PLL
    if (omakase::clock::enable_hse_pll()) {
        omakase::uart::init(omakase::clock::pclk1_hz(), omakase::board::kUartBaud);
        omakase::uart::write("hse 30MHz pll 400MHz\r\n");
    } else {
        omakase::uart::write("hse not ready, hsi\r\n");
    }
    write_clock();
#endif

    omakase::i2c2::init(omakase::clock::pclk1_hz());
    write_i2c_scan();

    std::uint32_t alive = 0;
    while (true) {
        omakase::uart::write("alive ");
        omakase::uart::write_u32(alive);
        omakase::uart::write("\r\n");
        ++alive;
        omakase::clock::delay_ms(1000);
    }
}
