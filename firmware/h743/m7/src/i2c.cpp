#include "i2c.hpp"

#include "board.hpp"
#include "clock.hpp"
#include "gpio.hpp"

namespace omakase::i2c2 {
namespace {

std::uint32_t timing_100khz(std::uint32_t kernel_hz) {
    // PRESC+1 で割った 1 tick が、SCL の Low/High を 8bit に収める粗さにする。
    std::uint32_t divider = 1;
    if (kernel_hz > 51'200'000u) {
        divider = (kernel_hz + 51'200'000u - 1u) / 51'200'000u;
    }
    if (divider > 16u) {
        divider = 16u;
    }
    const std::uint32_t tick_hz = kernel_hz / divider;
    const auto field = [tick_hz](std::uint32_t ns) {
        std::uint64_t ticks = (static_cast<std::uint64_t>(ns) * tick_hz + 999'999'999ull) / 1'000'000'000ull;
        if (ticks == 0) {
            ticks = 1;
        }
        if (ticks > 256) {
            ticks = 256;
        }
        return static_cast<std::uint32_t>(ticks - 1u);
    };
    // Low 5.2us / High 5.0us で標準モードの 100 kHz を少し下回る。
    const std::uint32_t scll = field(5200);
    const std::uint32_t sclh = field(5000);
    constexpr std::uint32_t scldel = 8;
    constexpr std::uint32_t sdadel = 2;
    return ((divider - 1u) << 28) | (scldel << 20) | (sdadel << 16) | (sclh << 8) | scll;
}

bool wait_stop() {
    for (std::uint32_t i = 0; i < 200000u; ++i) {
        if ((I2C2->ISR & I2C_ISR_STOPF) != 0) {
            return true;
        }
    }
    return false;
}

bool probe(std::uint8_t address) {
    if ((I2C2->ISR & I2C_ISR_BUSY) != 0) {
        I2C2->CR1 &= ~I2C_CR1_PE;
        I2C2->CR1 |= I2C_CR1_PE;
    }
    I2C2->ICR = I2C_ICR_NACKCF | I2C_ICR_STOPCF;
    I2C2->CR2 = (static_cast<std::uint32_t>(address) << 1) | I2C_CR2_START | I2C_CR2_AUTOEND;
    const bool stopped = wait_stop();
    const bool nack = (I2C2->ISR & I2C_ISR_NACKF) != 0;
    I2C2->ICR = I2C_ICR_NACKCF | I2C_ICR_STOPCF;
    return stopped && !nack;
}

}  // namespace

void init(std::uint32_t kernel_hz) {
    gpio::enable_port(RCC_AHB4ENR_GPIOBEN);
    gpio::set_alternate(GPIOB, board::kI2cSclPin, 4);
    gpio::set_alternate(GPIOB, board::kI2cSdaPin, 4);
    gpio::set_open_drain(GPIOB, board::kI2cSclPin, true);
    gpio::set_open_drain(GPIOB, board::kI2cSdaPin, true);
    gpio::set_pull_up(GPIOB, board::kI2cSclPin);
    gpio::set_pull_up(GPIOB, board::kI2cSdaPin);
    gpio::set_very_high_speed(GPIOB, board::kI2cSclPin);
    gpio::set_very_high_speed(GPIOB, board::kI2cSdaPin);

    RCC->APB1LENR |= RCC_APB1LENR_I2C2EN;
    (void)RCC->APB1LENR;
    RCC->APB1LRSTR |= RCC_APB1LRSTR_I2C2RST;
    RCC->APB1LRSTR &= ~RCC_APB1LRSTR_I2C2RST;

    I2C2->CR1 &= ~I2C_CR1_PE;
    I2C2->TIMINGR = timing_100khz(kernel_hz);
    I2C2->CR1 = I2C_CR1_PE;
}

Scan scan() {
    Scan result{};
    std::uint8_t timeouts = 0;
    for (std::uint8_t address = 0x08; address <= 0x77; ++address) {
        if ((I2C2->CR1 & I2C_CR1_PE) == 0) {
            result.bus_stuck = true;
            break;
        }
        const std::uint32_t before = DWT->CYCCNT;
        const bool present = probe(address);
        if (!present && (DWT->CYCCNT - before) > (clock::cpu_hz() / 200u)) {
            ++timeouts;
            if (timeouts >= 3) {
                result.bus_stuck = true;
                break;
            }
            continue;
        }
        timeouts = 0;
        if (present && result.count < Scan::kMaxFound) {
            result.address[result.count] = address;
            ++result.count;
        }
    }
    return result;
}

}  // namespace omakase::i2c2
