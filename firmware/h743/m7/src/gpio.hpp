#pragma once

#include "stm32h7xx.h"

#include <cstdint>

namespace omakase::gpio {

inline void enable_port(std::uint32_t rcc_ahb4_bit) {
    RCC->AHB4ENR |= rcc_ahb4_bit;
    (void)RCC->AHB4ENR;
}

inline void set_alternate(GPIO_TypeDef* port, std::uint32_t pin, std::uint32_t af) {
    const std::uint32_t index = pin >> 3;
    const std::uint32_t shift = (pin & 7u) * 4u;
    port->AFR[index] = (port->AFR[index] & ~(0xFu << shift)) | ((af & 0xFu) << shift);
    const std::uint32_t mode = pin * 2u;
    port->MODER = (port->MODER & ~(0x3u << mode)) | (0x2u << mode);
}

inline void set_open_drain(GPIO_TypeDef* port, std::uint32_t pin, bool open_drain) {
    if (open_drain) {
        port->OTYPER |= (1u << pin);
    } else {
        port->OTYPER &= ~(1u << pin);
    }
}

inline void set_pull_up(GPIO_TypeDef* port, std::uint32_t pin) {
    const std::uint32_t mode = pin * 2u;
    port->PUPDR = (port->PUPDR & ~(0x3u << mode)) | (0x1u << mode);
}

inline void set_very_high_speed(GPIO_TypeDef* port, std::uint32_t pin) {
    const std::uint32_t mode = pin * 2u;
    port->OSPEEDR |= (0x3u << mode);
}

}  // namespace omakase::gpio
