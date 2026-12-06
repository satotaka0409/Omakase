#include "uart.hpp"

#include "board.hpp"
#include "gpio.hpp"

namespace omakase::uart {
namespace {

bool g_ready = false;

void write_byte(std::uint8_t byte) {
    ITM_SendChar(byte);
    if (!g_ready) {
        return;
    }
    for (std::uint32_t spin = 0; spin < 100000u; ++spin) {
        if ((USART2->ISR & USART_ISR_TXE_TXFNF) != 0) {
            USART2->TDR = byte;
            return;
        }
    }
}

}  // namespace

void init(std::uint32_t kernel_hz, std::uint32_t baud) {
    g_ready = false;
    gpio::enable_port(RCC_AHB4ENR_GPIODEN);
    gpio::set_alternate(GPIOD, board::kUartTxPin, 7);
    gpio::set_alternate(GPIOD, board::kUartRxPin, 7);
    gpio::set_open_drain(GPIOD, board::kUartTxPin, false);
    gpio::set_open_drain(GPIOD, board::kUartRxPin, false);
    gpio::set_pull_up(GPIOD, board::kUartRxPin);
    gpio::set_very_high_speed(GPIOD, board::kUartTxPin);
    gpio::set_very_high_speed(GPIOD, board::kUartRxPin);

    RCC->APB1LENR |= RCC_APB1LENR_USART2EN;
    (void)RCC->APB1LENR;

    USART2->CR1 = 0;
    const std::uint32_t divisor = (kernel_hz + (baud / 2u)) / baud;
    USART2->BRR = divisor == 0 ? 1u : divisor;
    USART2->CR1 = USART_CR1_UE | USART_CR1_TE | USART_CR1_RE;
    g_ready = true;
}

void write(const std::uint8_t* data, std::size_t length) {
    if (data == nullptr) {
        return;
    }
    for (std::size_t i = 0; i < length; ++i) {
        write_byte(data[i]);
    }
}

void write(const char* text) {
    if (text == nullptr) {
        return;
    }
    while (*text != '\0') {
        write_byte(static_cast<std::uint8_t>(*text));
        ++text;
    }
}

void write_u32(std::uint32_t value) {
    char digits[10];
    std::uint32_t count = 0;
    do {
        digits[count] = static_cast<char>('0' + (value % 10u));
        value /= 10u;
        ++count;
    } while (value != 0 && count < 10);
    while (count > 0) {
        --count;
        write_byte(static_cast<std::uint8_t>(digits[count]));
    }
}

void write_hex8(std::uint8_t value) {
    constexpr char kHex[] = "0123456789ABCDEF";
    write_byte(static_cast<std::uint8_t>(kHex[value >> 4]));
    write_byte(static_cast<std::uint8_t>(kHex[value & 0x0F]));
}

}  // namespace omakase::uart
