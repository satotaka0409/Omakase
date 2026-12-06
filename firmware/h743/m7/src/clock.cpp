#include "clock.hpp"

#include "board.hpp"
#include "stm32h7xx.h"

namespace omakase::clock {
namespace {

std::uint32_t g_cpu_hz = board::kHsiHz;
std::uint32_t g_pclk1_hz = board::kHsiHz;

void note_hsi() {
    g_cpu_hz = board::kHsiHz;
    g_pclk1_hz = board::kHsiHz;
    SystemCoreClock = g_cpu_hz;
}

void start_dwt() {
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    // Cortex-M7 の DWT は LAR を開けてから CYCCNT が動く。
    *reinterpret_cast<volatile std::uint32_t*>(0xE0001FB0UL) = 0xC5ACCE55UL;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
}

template <typename Pred>
bool wait_until(Pred pred, std::uint32_t timeout_ms) {
    const std::uint32_t start = DWT->CYCCNT;
    const std::uint32_t limit = (g_cpu_hz / 1000u) * timeout_ms;
    while (!pred()) {
        if ((DWT->CYCCNT - start) >= limit) {
            return false;
        }
    }
    return true;
}

void select_hsi() {
    RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW_Msk) | RCC_CFGR_SW_HSI;
    while ((RCC->CFGR & RCC_CFGR_SWS_Msk) != RCC_CFGR_SWS_HSI) {
    }
    RCC->D1CFGR &= ~(RCC_D1CFGR_HPRE_Msk | RCC_D1CFGR_D1PPRE_Msk | RCC_D1CFGR_D1CPRE_Msk);
    RCC->D2CFGR &= ~(RCC_D2CFGR_D2PPRE1_Msk | RCC_D2CFGR_D2PPRE2_Msk);
    RCC->D3CFGR &= ~RCC_D3CFGR_D3PPRE_Msk;
    note_hsi();
}

}  // namespace

void init() {
    RCC->CR |= RCC_CR_HSION;
    while ((RCC->CR & RCC_CR_HSIRDY) == 0) {
    }
    select_hsi();
    start_dwt();
}

bool enable_hse_pll() {
    // VOS1 の上限は 400 MHz。64 MHz のまま切り替える。
    PWR->D3CR = (PWR->D3CR & ~PWR_D3CR_VOS_Msk) | PWR_D3CR_VOS_1 | PWR_D3CR_VOS_0;
    if (!wait_until([] { return (PWR->D3CR & PWR_D3CR_VOSRDY) != 0; }, 10)) {
        return false;
    }

    // Flash の待ちは HCLK 基準。AHB 200 MHz に対して 4 wait は多めに取ってある。
    FLASH->ACR = (FLASH->ACR & ~(FLASH_ACR_LATENCY_Msk | FLASH_ACR_WRHIGHFREQ_Msk)) |
                 FLASH_ACR_LATENCY_4WS | FLASH_ACR_WRHIGHFREQ;
    if (!wait_until([] { return (FLASH->ACR & FLASH_ACR_LATENCY_Msk) == FLASH_ACR_LATENCY_4WS; }, 10)) {
        return false;
    }

    RCC->CR &= ~RCC_CR_HSEON;
    if (!wait_until([] { return (RCC->CR & RCC_CR_HSERDY) == 0; }, 10)) {
        return false;
    }
    RCC->CR |= RCC_CR_HSEBYP;
    RCC->CR |= RCC_CR_HSEON;
    // USB3300 がリセットのままだと PH0 に 30 MHz は来ない。ここで諦めて HSI に残す。
    if (!wait_until([] { return (RCC->CR & RCC_CR_HSERDY) != 0; }, 50)) {
        RCC->CR &= ~RCC_CR_HSEON;
        return false;
    }

    RCC->CR &= ~RCC_CR_PLL1ON;
    if (!wait_until([] { return (RCC->CR & RCC_CR_PLL1RDY) == 0; }, 10)) {
        return false;
    }

    // 30 MHz / 3 = 10 MHz、×80 = VCO 800 MHz、/2 = 400 MHz。入力範囲は 8〜16 MHz、VCO は wide。
    RCC->PLLCKSELR = (RCC->PLLCKSELR & ~(RCC_PLLCKSELR_PLLSRC_Msk | RCC_PLLCKSELR_DIVM1_Msk)) |
                     RCC_PLLCKSELR_PLLSRC_HSE | (3u << RCC_PLLCKSELR_DIVM1_Pos);
    RCC->PLL1DIVR = ((80u - 1u) << RCC_PLL1DIVR_N1_Pos) | ((2u - 1u) << RCC_PLL1DIVR_P1_Pos) |
                    ((4u - 1u) << RCC_PLL1DIVR_Q1_Pos) | ((2u - 1u) << RCC_PLL1DIVR_R1_Pos);
    const std::uint32_t pll1_mask = RCC_PLLCFGR_PLL1FRACEN_Msk | RCC_PLLCFGR_PLL1VCOSEL_Msk |
                                    RCC_PLLCFGR_PLL1RGE_Msk | RCC_PLLCFGR_DIVP1EN_Msk |
                                    RCC_PLLCFGR_DIVQ1EN_Msk | RCC_PLLCFGR_DIVR1EN_Msk;
    RCC->PLLCFGR = (RCC->PLLCFGR & ~pll1_mask) | RCC_PLLCFGR_PLL1RGE_3 | RCC_PLLCFGR_DIVP1EN |
                   RCC_PLLCFGR_DIVQ1EN | RCC_PLLCFGR_DIVR1EN;

    RCC->CR |= RCC_CR_PLL1ON;
    if (!wait_until([] { return (RCC->CR & RCC_CR_PLL1RDY) != 0; }, 10)) {
        RCC->CR &= ~RCC_CR_PLL1ON;
        return false;
    }

    RCC->D1CFGR = (RCC->D1CFGR & ~(RCC_D1CFGR_HPRE_Msk | RCC_D1CFGR_D1PPRE_Msk | RCC_D1CFGR_D1CPRE_Msk)) |
                  RCC_D1CFGR_HPRE_DIV2 | RCC_D1CFGR_D1PPRE_DIV2 | RCC_D1CFGR_D1CPRE_DIV1;
    RCC->D2CFGR = (RCC->D2CFGR & ~(RCC_D2CFGR_D2PPRE1_Msk | RCC_D2CFGR_D2PPRE2_Msk)) |
                  RCC_D2CFGR_D2PPRE1_DIV2 | RCC_D2CFGR_D2PPRE2_DIV2;
    RCC->D3CFGR = (RCC->D3CFGR & ~RCC_D3CFGR_D3PPRE_Msk) | RCC_D3CFGR_D3PPRE_DIV2;

    RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW_Msk) | RCC_CFGR_SW_PLL1;
    if (!wait_until([] { return (RCC->CFGR & RCC_CFGR_SWS_Msk) == RCC_CFGR_SWS_PLL1; }, 10)) {
        select_hsi();
        RCC->CR &= ~RCC_CR_PLL1ON;
        return false;
    }

    g_cpu_hz = 400'000'000;
    g_pclk1_hz = 100'000'000;
    SystemCoreClock = g_cpu_hz;
    return true;
}

std::uint32_t cpu_hz() { return g_cpu_hz; }

std::uint32_t pclk1_hz() { return g_pclk1_hz; }

void delay_ms(std::uint32_t ms) {
    const std::uint32_t slice = g_cpu_hz / 1000u;
    for (std::uint32_t i = 0; i < ms; ++i) {
        const std::uint32_t start = DWT->CYCCNT;
        while ((DWT->CYCCNT - start) < slice) {
        }
    }
}

}  // namespace omakase::clock

extern "C" {
std::uint32_t SystemCoreClock = omakase::board::kHsiHz;
}
