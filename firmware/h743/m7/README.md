# H743 M7（ヘッド基板側）

STM32H743VITx の C++ ファームです。相手はヘッド基板で、SAI / I2C は SoC 基板 J2、デバッグ UART は J3、SWD は J4 です。ピンの正本は `.cursor/rules/SocBoard.mdc`、ヘッド基板側は `.cursor/rules/MagneticHeadBoard.mdc` です。

起動時の SYSCLK は内蔵 HSI の 64 MHz です。PH0 に入る 30 MHz は USB3300 の CLKOUT を 2 分周したもので、USB3300 は H745 の PA1 が L になるまでリセットのままです。H743 単体ではこのクロックが来ないので、既定では HSE に切り替えません。切り替えるときは CMake の `OMAKASE_USE_HSE_PLL` を ON にします。来ていれば CPU 400 MHz、来ていなければ HSI のまま動きます。

起動メッセージは USART2（PD5 = TX、PD6 = RX、115200 8N1）と、デバッガが有効にした ITM ポート 0 に出ます。I2C2（PB10 / PB11）で 0x08〜0x77 を一度スキャンします。

## ツール

`scripts/setup.ps1` が次を入れます。

- CMake
- Ninja
- Arm GNU Toolchain（`arm-none-eabi-gcc` / `gdb`）
- OpenOCD（ST-LINK V2 は HLA/SWD）

Arm のインストーラはユーザー権限では入らないことがあります。そのときは表示された管理者の確認を通します。Cortex-Debug、CMake Tools、clangd は入っています。Cursor のウィンドウを再読み込みすると、この拡張とデバッグ構成が有効になります。`setup.ps1` はデバッグ設定の `gdb` と `openocd` を絶対パスへ書き換えるので、別の PC ではこれを再実行します。

## ビルドと書き込み

Cursor で `Omakase-dev.code-workspace` を開きます。フォルダ `H743 M7` のビルドタスクが `scripts/build.ps1` です。デバッグ構成は `H743 ST-Link V2` で、開始前にビルドします。書き込みだけのタスクは `Flash` です。

ST-LINK V2 と J4:

| ST-LINK | J4 | 信号 |
| --- | --- | --- |
| VTref | 1 | +D3.3V |
| SWCLK | 2 | PA14 |
| GND | 3 | AGND |
| SWDIO | 4 | PA13 |
| RST | 5 | NRST |
| SWO | 6 | PB3 |

UART の J3 は 1 が +D3.3V、2 が TX（MCU から）、3 が RX（MCU へ）、4 が GND です。ピン 1 を USB シリアルの 5V にはつながないでください。クラシックの ST-LINK V2 に仮想 COM はありません。ログを見るときは J3 に 3.3V の USB シリアルを付けるか、SWO 付きのデバッグ構成を使います。SWO 構成の CPU 周波数は 64 MHz です。`OMAKASE_USE_HSE_PLL` で 400 MHz にしたときは、この値を 400000000 に変えます。

クロックを壊して SWD が応答しなくなったときは、`openocd/stm32h743_stlink_v2.cfg` の `reset_config none` を、コメントにある `reset_config srst_only srst_nogate` に替えます。J4 pin 5 の NRST が ST-LINK の RST につながっている必要があります。

## メモリ

コードは Flash 0x08000000、変数とスタックは DTCM です。DMA から見えるバッファは `.dma_buffer` に置きます。実体は AXI SRAM（0x24000000）で、スタートアップは初期化しません。SWD の PA13 / PA14 / PB3 と、HSE の PH0 はファームから設定しません。
