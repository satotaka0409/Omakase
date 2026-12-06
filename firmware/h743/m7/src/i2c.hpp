#pragma once

#include <cstdint>

namespace omakase::i2c2 {

struct Scan {
    static constexpr std::uint8_t kMaxFound = 16;
    std::uint8_t address[kMaxFound]{};
    std::uint8_t count = 0;
    bool bus_stuck = false;
};

void init(std::uint32_t kernel_hz);
Scan scan();

}  // namespace omakase::i2c2
