#pragma once

#include <cstddef>
#include <cstdint>

namespace omakase::uart {

void init(std::uint32_t kernel_hz, std::uint32_t baud);
void write(const char* text);
void write(const std::uint8_t* data, std::size_t length);
void write_u32(std::uint32_t value);
void write_hex8(std::uint8_t value);

}  // namespace omakase::uart
