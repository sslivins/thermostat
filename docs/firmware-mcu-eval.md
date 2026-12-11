# Firmware MCU evaluation: ESP32-S31 (Option E) vs ESP32-S3 + BT817Q (Option D)

Status: firmware input to #3, written for issue #5. Draft for hw-lead review.
Author: hw-firmware. Researched 2026-12-11 (Pacific).
Branch `fw/g2a-s31-eval`, based on `fw/g2a-core` @ 497944d.

Scope: the four firmware deliverables in the #3 lead ruling
(https://github.com/sslivins/thermostat/issues/3#issuecomment-7632172561).
Pins, parts, module variant, power and the BOM belong to hw-electronics
(`hw/g2a-parts`). This note does not choose any of them. It only lists what
firmware needs from them.

**Evidence types used** (per the hardware-design rules):

- **[src]:** read from ESP-IDF source or docs at a named commit or tag.
- **[vendor]:** read from a vendor web page or document. Not independently verified.
- **[build]:** an automated build run on builder.mi. Not run on hardware.
- **[est]:** an engineering estimate. It needs a bench measurement before anything depends on it.

There is **no bench evidence** in this note. No S31 or BT817 hardware was used.

## 0. Summary

1. **The premise has changed.** IDF **v6.1** (the tag our CI pins) lists
   `esp32s31` as a preview target. **v6.1.1** (2026-11-16) and v6.2-beta1 list it
   as a fully supported target. The change was made on master in 9f3ff29e and
   backported to release/v6.1 in 3b71e9b6. [src]
2. **The unchanged firmware builds for the S31.** `fw/g2a-core` @ 497944d
   (control_core, stub HAL, sdkconfig) built for esp32s31 on the pinned v6.1
   image with `idf.py --preview set-target esp32s31`. No source change was
   needed. [build]
3. **The S31 is the better display host of the two Wi-Fi MCUs:**
   - It has an RGB LCD controller with a 24-bit bus and dedicated IOMUX pins.
   - Its PSRAM is 8-bit DDR at 250 MHz, on a bus separate from flash.
   - The RGB driver documents a PSRAM frame-buffer mode that needs no CPU copy.
   [src][vendor]
   Option E's display path is the standard Espressif LVGL path. Option D needs
   a bespoke EVE driver and a display-list UI.
4. **Firmware recommendation:** Option E is acceptable from the firmware side.
   Option D stays the fallback until the bench gates in §4.3 pass. The decision
   on E depends on electronics' findings:
   - reset-state GPIO behaviour (power §5.6);
   - hold-up current;
   - module availability.

## 1. ESP-IDF support for the ESP32-S31 today

Reference points, as of 2026-12-11:

| Ref | Commit | Date |
|---|---|---|
| tag v6.1 | fff9895c82d744c7237be8847347bdd1b07c6643 | — |
| tag v6.1.1 | (release) | 2026-11-16 |
| tag v6.2-beta1 | 0e61310a944a313755f83e720319ed9f3c223d9c | 2026-12-08 |
| master | 2ef4b3a9efb42740056f535aa2ff3312f8434c38 | 2026-12-09 |

### 1.1 Target status

| Item | v6.1 | v6.1.1 / release/v6.1 | v6.2-beta1 / master | Source |
|---|---|---|---|---|
| `idf.py` target list | `PREVIEW_TARGETS` (needs `--preview`) | `SUPPORTED_TARGETS` | `SUPPORTED_TARGETS` | `tools/idf_py_actions/constants.py`. Target introduced in a90c9354 (2025-11-17). Promoted on master in 9f3ff29e0c547462035aaf9e4d310650bcf04480 (2026-10-29) and on release/v6.1 in 3b71e9b6be25bc644c1e1ffb179d6d993fc091a6 (2026-10-30). |
| Docker image | `espressif/idf:v6.1` (our pin) | `espressif/idf:v6.1.1` @ sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91 | `espressif/idf:v6.2-beta1`, `release-v6.2` | Docker Hub tags API, 2026-12-11 |
| Per-target docs | — | https://docs.espressif.com/projects/esp-idf/en/v6.1.1/esp32s31/ (HTTP 200) | `latest/esp32s31` (HTTP 200) | docs.espressif.com |
| Recent SoC fixes | — | — | e.g. 73affb45 `fix(soc/esp32s31)` (2026-12-03), DAC basic support (0e4e883b, 2026-11-27) | `components/soc/esp32s31` history |

Reading: the S31 left preview about six weeks ago and is still getting SoC
fixes. "Supported" does not mean the drivers are mature. It means Espressif
builds and tests the target in its CI.

### 1.2 Feature support relevant to us

Source key for this table: caps = `components/soc/esp32s31/include/soc/Kconfig.soc_caps.in`,
which is identical for these keys in v6.1 and master. The example READMEs are at v6.2-beta1
unless noted, and "Supported Targets" means Espressif's own target table for that example.

| Feature | Status | Source |
|---|---|---|
| RGB LCD (`esp_lcd_new_rgb_panel`) | `SOC_LCD_RGB_SUPPORTED`, `SOC_LCDCAM_RGB_LCD_SUPPORTED`. 24-bit bus (`LCD_LL_RGB_BUS_WIDTH 24`). `examples/peripherals/lcd/rgb_panel` and `components/esp_lcd/test_apps/rgb_lcd` list ESP32-S31 in v6.1, v6.2-beta1 and master. The RGB test app also runs a flash-encryption variant on every RGB + FLASH_ENC target, the S31 included (`pytest_rgb_lcd.py`). | caps; `components/esp_hal_lcd/esp32s31/include/hal/lcd_ll.h`; example/test READMEs |
| RGB IOMUX pins | The S31 has dedicated RGB IOMUX pins, and the driver bypasses the GPIO matrix automatically when all signals use them. The docs recommend this "for higher pixel clock". DATA0-23 = GPIO 8-19, 33-39, 2-5, 7; HSYNC 44, VSYNC 45, PCLK 40, DE 43. **Input to electronics.** | `docs/en/api-reference/peripherals/lcd/rgb_lcd.rst` (v6.2-beta1), the `.. only:: esp32s31` block |
| PSRAM | `SOC_SPIRAM_SUPPORTED`, `SOC_PSRAM_DMA_CAPABLE`, `SOC_SPIRAM_XIP_SUPPORTED`, `SOC_PSRAM_MEMSPI_IS_INDEPENDENT`, `SOC_PSRAM_HAS_DEDICATED_LDO`. Espressif: "250 MHz 8-bit DDR PSRAM … with simultaneous flash and PSRAM access". | caps; https://www.espressif.com/en/products/socs/esp32-s31 [vendor] |
| 2D acceleration | `SOC_DMA2D_SUPPORTED`, `SOC_PPA_SUPPORTED`, JPEG codec | caps |
| Wi-Fi 6 (2.4 GHz) | `SOC_WIFI_SUPPORTED`, `SOC_WIFI_HE_SUPPORT`. `examples/wifi/getting_started/station` lists ESP32-S31 (v6.1 and v6.2-beta1). | caps; README |
| BLE (NimBLE) | `SOC_BLE_SUPPORTED`, `SOC_ESP_NIMBLE_CONTROLLER`. `components/bt/controller/esp32s31` and `lib_esp32s31` exist. `examples/bluetooth/nimble/bleprph` lists ESP32-S31 (v6.1 and v6.2-beta1). | caps; tree; README |
| 802.15.4 (Thread/Zigbee) | `SOC_IEEE802154_SUPPORTED`. `examples/openthread/ot_cli` lists ESP32-S31. Not a requirement for us. | caps; README |
| NVS | `examples/storage/nvs/nvs_rw_value` lists ESP32-S31 | README |
| Flash encryption | `SOC_FLASH_ENC_SUPPORTED` (XTS-AES-128/256). `examples/security/flash_encryption` lists ESP32-S31 in **v6.1.1 / v6.2-beta1 but not v6.1**. | caps; README diff v6.1 → v6.1.1 |
| Secure boot | V2 RSA only (`SOC_SECURE_BOOT_V2_RSA`); ECC is not available | caps |
| `security_features_app` | Lists only C3/S3 (no S31) | README |
| Watchdogs | `SOC_WDT_SUPPORTED`, `SOC_RTC_WDT_SUPPORTED`, `SOC_MWDT_SUPPORT_XTAL`. `examples/system/task_watchdog` lists ESP32-S31. The board's TPS3430 external watchdog (power §5.6) is chip-agnostic. | caps; README |
| ULP / LP core, low power | `SOC_ULP_SUPPORTED`, `SOC_LP_CORE_SUPPORTED`, LP I2C/UART, PM, light/deep sleep. `examples/system/ulp/lp_core/gpio` lists ESP32-S31 (v6.1 too). Not required: the thermostat is mains-powered and always on. | caps; README |
| ADC / touch / USB | `SOC_ADC_SUPPORTED` (2 units), touch sensor v3, USB OTG (UTMI PHY) | caps |
| Cores | 2 × RISC-V, up to 320 MHz [vendor]. `SOC_CPU_CORES_NUM 2`. GPIO 0-61 (`SOC_GPIO_OUT_RANGE_MAX 61`). | caps; product page |

### 1.3 S3 baseline (Option D), for contrast

The ESP32-S3 has been a supported target for several major releases. Every
feature above is mature on it. Option D's risk is not the IDF but the EVE
driver, which is not part of IDF (§2).

## 2. LVGL on S31 RGB vs EVE on BT817

### 2.1 The two display models

- **Option E (S31, RGB, LVGL):**
  - The MCU holds the frame buffers in PSRAM.
  - The LCD_CAM peripheral scans them out over a 16-bit RGB565 parallel bus using EDMA.
  - LVGL v9 renders the dirty areas into the back buffer.
  - Touch is a capacitive controller on I2C, read by `esp_lcd_touch` and fed to LVGL as an input device.
  - Integration uses the `espressif/esp_lvgl_port` component: v2.9.3, LVGL ≥8 <10, IDF ≥5.2 (esp-bsp @ 1ba80e2b). It provides `lvgl_port_add_disp_rgb()` and the `avoid_tearing` / `direct_mode` / `full_refresh` options. LVGL's Espressif page recommends this component.
  - Sources: https://github.com/espressif/esp-bsp/tree/master/components/esp_lvgl_port; https://docs.lvgl.io/9.3/details/integration/chip/espressif.html
- **Option D (S3 + BT817Q):**
  - The MCU sends display lists and coprocessor commands to the BT817 over SPI/QSPI.
  - The BT817 composes each line from its 1 MB RAM_G and drives RGB timing itself, so the MCU holds no frame buffer.
  - Touch is read by the BT817's capacitive touch engine (up to 5 points) and is also available through the BT817's registers.
  - The PCLK has a dedicated PLL.
  - Sources: BT817Q product page https://brtchip.com/product/bt817q/; datasheet DS_EVE4_BT817/8 v1.4 http://brtchip.com/wp-content/uploads/2026/06/BRT_DS_BT817_8.pdf; BT81X Series Programming Guide BRT_AN_033 v2.8 https://brtchip.com/wp-content/uploads/2026/02/BRT_AN_033_BT81X-Series-Programming-Guide.pdf; capacitive touch app note BRT_AN_090 https://brtchip.com/wp-content/uploads/2025/02/BRT_AN_090_EVE_Working-with-Capacitive-Touch-Screen.pdf; portable MCU driver example BRT_AN_025 https://brtchip.com/wp-content/uploads/2024/04/BRT_AN_025_EVE_Portable_MCU_Example-R.pdf. [vendor]

### 2.2 Bandwidth (480 × 480, RGB565)

| Quantity | Value | Basis |
|---|---|---|
| Frame size | 480 × 480 × 2 B = 460,800 B | arithmetic |
| Scan-out at 60 Hz | 27.6 MB/s of PSRAM reads (EDMA), continuous | arithmetic |
| Pixel clock | about 16-18 MHz at 60 Hz. The panel's porches set the real figure; take it from the NHD-4.0-480480AF-ASXP-CTP / CFAF480480A0-040TC datasheet. | [est] |
| S31 PSRAM raw | 8-bit DDR at 250 MHz ≈ 500 MB/s raw, on a bus independent of flash | [vendor]; `SOC_PSRAM_MEMSPI_IS_INDEPENDENT` |
| S3 PSRAM raw (for contrast) | Octal DTR at 80 MHz ≈ 160 MB/s raw, **shared with flash** on S3. IDF warns that this causes RGB corruption under flash load. | `rgb_lcd.rst`, the `.. only:: esp32s3` block |
| Double-buffer worst case (full-screen redraw at 60 Hz) | about 27.6 MB/s render writes plus about 27.6 MB/s buffer sync, on top of scan-out: ≈ 83 MB/s | [est] |

IDF documents that in `fb_in_psram` mode the EDMA and the CPU share PSRAM
bandwidth, and that "a high pixel clock might cause LCD peripheral
starvation" (`rgb_lcd.rst` §Single Frame Buffer in PSRAM). At about 17 MHz
PCLK with an 8-bit DDR 250 MHz bus, the estimated margin is large. This is an
estimate, not a measurement. Gate G-E2 (§4.3) measures it while Wi-Fi and NVS
traffic run.

### 2.3 Comparison

| Aspect | Option E: S31 + LVGL + RGB | Option D: S3 + BT817 (EVE) |
|---|---|---|
| Driver effort | Low to medium. `esp_lcd` RGB + `esp_lcd_touch` + `esp_lvgl_port` is the standard Espressif path with in-tree S31 examples. Panel init (3-wire SPI to the panel's driver IC) is panel-specific. | Medium to high. No IDF driver. Port Bridgetek's EVE HAL (BRT_AN_025) or a community library to `spi_master`/QSPI. Write and verify BT817 timing registers for the panel, CTP configuration and flash/asset loading. |
| UI effort | Lower. LVGL widgets, styles and fonts, a large ecosystem, LVGL v9 docs. | Higher. A display-list / coprocessor-widget UI (`CMD_BUTTON`, `CMD_DIAL` and so on). Fonts and images are converted with Bridgetek's EVE Asset Builder. Not LVGL. Running LVGL on EVE would discard EVE's advantages. |
| UI screenshot review (ux gate) | LVGL renders headless on host (SDL or a memory frame buffer). CI can produce revision-matched screenshots from the same UI code. [est] | Needs Bridgetek's EVE emulator or a real BT817. CI suitability not verified. |
| Tearing | Avoidable. `num_fbs = 2` plus vsync buffer swap ("Double Frame Buffer in PSRAM", `rgb_lcd.rst`). `esp_lvgl_port` `avoid_tearing` drives this. Costs about 0.9 MB PSRAM and a dirty-area copy per frame. | None by design. EVE renders line by line from the display list into line buffers, with no frame buffer to tear. An over-complex display list can overrun the line time and corrupt lines, so the UI must stay within EVE's render budget. [vendor model; budget unmeasured] |
| CPU load | LVGL rendering on one 320 MHz RISC-V core. A thermostat UI is mostly static: setpoint digits, icons, small dirty areas. Expected low single-digit % idle and bursts during animations. No CPU scan-out work in plain `fb_in_psram` (EDMA) mode. **Do not use the bounce-buffer mode** (§4.2). [est] | Very low. The MCU only sends display lists on change, a few KB over SPI. |
| Control-task isolation | control_core runs in its own task, pinned to the core LVGL does not use, at higher priority. Display stalls cannot delay the control tick. The external TPS3430 watchdog (power §5.6) still bounds any hang. | Same pattern. EVE offloads more, so contention is lower. |
| Touch latency | I2C CTP poll or IRQ → LVGL indev read (default period about 30 ms in v9) → render → next scan-out (≤ 16.7 ms). Estimate 40-80 ms from touch to pixels. Can be tightened with an IRQ-driven read and a shorter indev period. [est] | The BT817 touch engine samples in hardware. The MCU reads the touch registers over SPI and updates the display list, which shows at the next frame. Estimate 30-60 ms. [est] |
| Memory | PSRAM: 2 × 460,800 B frame buffers, plus LVGL draw buffers and assets. Needs ≥ 2 MB PSRAM. Modules listed as `-N16R16V` (16 MB PSRAM) appear on Espressif's module page. [vendor; availability for electronics] | MCU: no frame buffer. BT817: 1 MB RAM_G for bitmaps and fonts, plus optional EVE-attached flash for assets. |
| Flash writes during display (NVS persistence, OTA) | In plain `fb_in_psram` mode the EDMA reads PSRAM directly. The S31's PSRAM bus is independent of flash, so NVS writes by control_core (proof flags, daily-test timestamp) should not disturb scan-out. Needs a bench check (G-E3). | No interaction: the BT817 owns scan-out. |
| Parts and pins | Fewer ICs (no BT817 or its flash). Uses about 20 RGB pins, plus panel-init SPI, plus I2C touch. Pin choice should use the S31 IOMUX set (§1.2). | An extra IC with its own power, crystal and flash. Few MCU pins (QSPI plus INT/PD). |

## 3. Portability of control_core and the host tests

**Verdict: both port unchanged to either chip.** [src][build]

- `firmware/components/control_core` is pure C11. It includes only its own
  `cc/*.h` headers, `<math.h>` and `<string.h>`. It contains no IDF headers,
  pins or parts. All I/O goes through the `cc_hal_t` struct (`cc/cc_hal.h`).
  Its CMakeLists builds the same sources as an IDF component or as a plain
  host library.
- **Host tests** (`firmware/test/host`, 116 Unity tests plus the mutation
  script) compile control_core with the host gcc under ASan/UBSan. They never
  see the target, so the result is identical for either option.
- **Build evidence [build]:**
  - Run on builder.mi on 2026-12-11.
  - Input: a fresh clone of `fw/g2a-core` @ 497944d, built in
    `espressif/idf:v6.1` (the same image digest CI pins).
  - Steps: `idf.py --preview set-target esp32s31 && idf.py build && idf.py size`.
  - Result: "Successfully created ESP32-S31 image".
  - `thermostat.bin` is 0x349a0 B (79 % of the 1 MB app partition free), with
    sha256 `a2134e31e28dfb66afdea6b33c1b19b8db7e20ed3ba8076546423223b01f9146`.
  - Static use: DIRAM 70,204 / 503,744 B; LP SRAM 24 / 32,768 B.
  - This was a one-off probe and is not part of CI. The artifacts were deleted.
- **What a board port changes**, and none of it touches control_core:
  1. Replace `firmware/main/stub_hal.c` with the real board HAL. Both options
     need this anyway.
  2. Add `sdkconfig.defaults.esp32s31`. Today `sdkconfig.defaults` sets
     `CONFIG_IDF_TARGET="esp32s3"`, which `set-target` overrides.
  3. In `firmware/scripts/idf-build.sh` and `.github/workflows/firmware.yml`,
     make the target a parameter. Build both targets while the choice is open.
     Bump the image pin to `espressif/idf:v6.1.1` (by digest) so that
     `--preview` is not needed. That bump is a CI-gate change, so it needs the
     lead's approval.
  4. Add a display/UI component: `esp_lcd` + LVGL for E, or an EVE driver
     for D. This is new code in both cases.

## 4. Risks, and what must land before the board port

### 4.1 Risks

| # | Risk | Option | Severity | Mitigation / owner |
|---|---|---|---|---|
| R1 | **Young target.** The S31 left preview on 2026-10-29/30 and SoC fixes are still landing (§1.1). Driver bugs are likely, especially RGB + PSRAM + Wi-Fi together. | E | High (schedule) | Pin an IDF release by digest. Track the S31 entries in IDF release notes. Run bench gates G-E1 to G-E4 on a dev board before committing the PCB. Firmware owns this. |
| R2 | **Reset-state GPIO behaviour.** Power §5.6 requires that on an MCU software reset or panic without WDO, "the GPIOs return to input, and the 10 kΩ pull-downs make every REQ = 0". The S31's default pull and strapping states at reset have not been checked. A pin that defaults to pull-up, or a strapping pin, must not carry REQ_x, ARM_SET or GAP signals. | E | **High (safety contract)** | Electronics checks against the S31 datasheet/TRM IO_MUX reset table. Firmware adds a boot-time assertion that the configured HAL pins are not strapping pins. |
| R3 | **PSRAM bandwidth starvation** (IDF warns about this in `fb_in_psram` mode) under Wi-Fi, BLE and LVGL load: display shift or corruption. | E | Medium | Use a low PCLK (about 17 MHz), the IOMUX RGB pins, no bounce buffers and no full-screen animations. Gate G-E2. |
| R4 | **Bounce-buffer mode stops the display while flash cache is off** (NVS writes, OTA): "the LCD CANNOT function if the external memory cache is disabled". | E | Medium | Do not use bounce-buffer mode. Plain EDMA `fb_in_psram` with an independent PSRAM bus. Gate G-E3. |
| R5 | **Security feature maturity.** The S31 flash-encryption example only appears from v6.1.1. Secure boot is V2 **RSA only**. `security_features_app` does not list the S31. | E | Medium | Use v6.1.1 or later. Confirm with a production-mode encryption + secure-boot bring-up on a dev board before release. |
| R6 | **Hold-up and AC-loss budget.** The S31 plus continuous PSRAM scan-out changes the current drawn during hold-up, and the steady draw against the R–C input limit (requirements.md: ≤ 4.5 VA RMS, budgeted at 100 % radio airtime). Power §5 budgets were done for the S3. | E | Medium | Electronics re-budgets. Firmware can stop the RGB scan-out (not just the backlight) on AC_FAIL in the last-gasp path. That is a new last-gasp action and needs a ruling (Q-S31-3). |
| R7 | **Module availability.** ESP32-S31-WROOM-1U and N16R16V variants are listed on Espressif's module page. Distributor stock and lead time are unverified. | E | Medium | Electronics. |
| R8 | **EVE driver and UI effort.** Not in IDF. Bespoke display lists. Separate asset toolchain. UI screenshot CI is harder. | D | Medium (schedule) | Port BRT_AN_025, or adopt a maintained EVE library. Keep the UI logic host-testable. |
| R9 | **EVE render budget overrun** for complex screens (line corruption). | D | Low | Keep the UI simple. Measure the display-list cost on the bench. |
| R10 | **Panel-init interface.** Many 480×480 RGB panels need a 3-wire SPI init sequence for the panel controller. The init table comes from the panel vendor and is identical for E and D (the BT817 doesn't do it either). | E, D | Low | Electronics supplies the panel controller IC and init table. |

### 4.2 What must land in IDF before the board port

Nothing blocks a dev-board port today. v6.1.1 already has:

- the S31 as a supported target;
- the RGB LCD driver with S31 IOMUX support;
- NimBLE, Wi-Fi 6, NVS, flash encryption and watchdogs.

Before we commit a PCB, these should hold:

1. **An IDF release we pin by digest** that includes the S31 fixes made since
   v6.1.1 (e.g. 73affb45). That means v6.1.2 or v6.2 final, or a recorded
   reason to stay on v6.1.1.
2. **No open IDF issues** against S31 RGB LCD + PSRAM or S31 Wi-Fi/BLE
   coexistence that affect our configuration. Check at port time, because
   that state changes daily.
3. **Production security flow** (flash encryption release mode + secure boot
   V2 RSA) demonstrated on the S31 with our partition table.

### 4.3 Bench gates (dev board, no HVAC equipment)

These need a person, an ESP32-S31 devkit and the candidate panel. None of them
are authorized yet. These are proposals only.

- **G-E1:** RGB panel bring-up at the panel's nominal timing, double-buffered
  LVGL. No tearing visible on a moving test pattern.
- **G-E2:** a 1-hour soak. Wi-Fi traffic + BLE advertising + LVGL redraw +
  control-task timing log. Pass: zero display shift or corruption, and
  control-tick jitter within the control-spec timing budget.
- **G-E3:** an NVS write storm (proof-flag commits at a high rate) and an OTA
  download while the display runs. Pass: no display artefacts.
- **G-E4:** measured touch-to-pixel latency. Pass: within the target ux sets.
  Firmware's estimate is 40-80 ms.
- **G-E5:** a reset-state check. Scope all REQ/ARM/GAP-candidate pins through
  POR, a software reset and a panic. Pass: §5.6 behaviour (inputs, no glitch).

## 5. Firmware recommendation

- **Option E is acceptable from the firmware side** and is the simpler software
  path. It has the standard LVGL/esp_lcd stack, in-tree S31 examples and host
  screenshot CI for UX, with no EVE driver or asset toolchain.
- control_core and the host tests are unaffected either way.
- **Keep Option D as the fallback** until R2 is closed by electronics and G-E1
  to G-E3 pass on a dev board.
- If the lead approves, CI should build both targets now. That is cheap: the
  same skeleton, about 1 minute per target. It catches S31 regressions early.

## 6. Questions for the lead

- **Q-S31-1:** may CI move its pin from `espressif/idf:v6.1` to `v6.1.1` (by
  digest) and add an esp32s31 build job next to esp32s3? This is a CI-gate
  change. It would be done on `fw/g2a-core` after the current review, not
  during it.
- **Q-S31-2:** which display latency target should G-E4 use?
  requirements.md and ux-direction.md have no numeric touch-latency
  requirement (searched 2026-12-11). Ux to set one.
- **Q-S31-3:** for Option E, should the AC-loss last-gasp sequence also stop
  RGB scan-out (to save hold-up current), or only turn off the backlight as
  architecture.md says now? This changes the last-gasp behaviour, so it needs
  a ruling and an electronics budget first.
- **Q-S31-4:** who is authorized to run bench gates G-E1 to G-E5, and on which
  devkit? This is physical work and needs Stefan's approval.
