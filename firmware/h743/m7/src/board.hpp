#pragma once

#include <cstdint>

// ピンは SocBoard.mdc の H743 側。ヘッド基板 J3 の相手は SoC 基板 J2。
// SWD（PA13 / PA14 / PB3）と PH0（HSE バイパス）はここでは触らない。

namespace omakase::board {

inline constexpr std::uint32_t kHsiHz = 64'000'000;
inline constexpr std::uint32_t kHseBypassHz = 30'000'000;
inline constexpr std::uint32_t kUartBaud = 115'200;

// J3。USART2、AF7。TX は MCU 出力、RX は MCU 入力。
inline constexpr std::uint32_t kUartTxPin = 5;  // PD5
inline constexpr std::uint32_t kUartRxPin = 6;  // PD6

// J2。ヘッド基板の SAI / I2C。
inline constexpr std::uint32_t kGpo1Pin = 4;    // PB4  GPIO（コーデック GPO1）
inline constexpr std::uint32_t kSaiFsPin = 4;   // PE4  SAI1_FS_A
inline constexpr std::uint32_t kSaiSckPin = 5;  // PE5  SAI1_SCK_A
inline constexpr std::uint32_t kSaiSdInPin = 3; // PE3  SAI1_SD_B コーデックから MCU
inline constexpr std::uint32_t kSaiSdOutPin = 6;// PE6  SAI1_SD_A MCU からコーデック
inline constexpr std::uint32_t kI2cSclPin = 10; // PB10 I2C2_SCL AF4
inline constexpr std::uint32_t kI2cSdaPin = 11; // PB11 I2C2_SDA AF4

// J10。録音バイアス。消去は H745 側。
// PA4 DAC1_OUT1 → J10 pin 2、PA5 DAC1_OUT2 → J10 pin 4。

// H745 との 5 本。PB12 はプルアップ、PB6 はプルダウン。出力にしない。
// PB12, PB13, PB14, PB15, PB6。

}  // namespace omakase::board
