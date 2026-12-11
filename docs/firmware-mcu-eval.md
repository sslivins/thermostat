# Firmware MCU note: ESP32-S31 baseline (Option E)

Status: firmware input to #3, written for issue #5. Draft for hw-lead review.
Author: hw-firmware. Researched 2026-12-11; revised 2026-12-11 (Pacific) after
the decision below.
Branch `fw/g2a-s31-eval`, based on `fw/g2a-core` @ 497944d.

**Decision (Stefan, relayed 2026-12-11):** the baseline is **Option E**. An
ESP32-S31 drives the 480 × 480 RGB panel directly from a PSRAM frame buffer,
with LVGL and capacitive touch on I2C. The board-port target is `esp32s31`.
**Option D (S3 + BT817Q/EVE) is out.** It is not kept as a fallback in this
note. This note therefore covers only the chosen path, its risks, and what
must be in place in ESP-IDF and on the bench before the board port.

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

There is **no bench evidence** in this note. No S31 hardware was used.

## 0. Summary

1. **IDF status.** IDF **v6.1** (the tag our CI pins today) lists `esp32s31`
   as a preview target. **v6.1.1** (2026-11-16) and v6.2-beta1 list it as
   supported. It was promoted on master in 9f3ff29e and backported to
   release/v6.1 in 3b71e9b6. [src]
2. **control_core is unaffected.** `fw/g2a-core` @ 497944d (control_core,
   stub HAL, sdkconfig) built for esp32s31 on the pinned v6.1 image with
   `idf.py --preview set-target esp32s31`, with no source change. [build]
3. **The display path is the standard Espressif one:** `esp_lcd` RGB panel
   (24-bit capable LCD_CAM with dedicated IOMUX pins), frame buffers in
   PSRAM scanned out by EDMA with no CPU copy, `esp_lvgl_port`, and
   `esp_lcd_touch` on I2C. [src][vendor]
4. **Top risks** (§4): the reset-state behaviour of the S31's GPIOs against
   the power §5.6 safety contract (R1), the young target (R2), PSRAM
   bandwidth under Wi-Fi/BLE/LVGL load (R3), flash-cache interaction with
   scan-out (R4), and the hold-up/R–C budget with continuous scan-out (R6).
5. **Before the board port** (§5): pin an IDF release that has the S31
   fixes since v6.1.1, move CI to that image and to the esp32s31 target, and
   close R1 from the datasheet. Bench gates G-E1 to G-E5 must pass on a
   devkit before the PCB is committed.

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

## 2. The display path on the S31

### 2.1 Model

- The MCU holds the frame buffers in PSRAM.
- The LCD_CAM peripheral scans them out over a 16-bit RGB565 parallel bus
  using EDMA (`fb_in_psram`, no bounce buffers; §4, R4).
- LVGL v9 renders the dirty areas into the back buffer.
- Touch is a capacitive controller on I2C, read by `esp_lcd_touch` and fed
  to LVGL as an input device.
- Integration uses the `espressif/esp_lvgl_port` component: v2.9.3, LVGL ≥8
  <10, IDF ≥5.2 (esp-bsp @ 1ba80e2b). It provides
  `lvgl_port_add_disp_rgb()` and the `avoid_tearing` / `direct_mode` /
  `full_refresh` options. LVGL's Espressif page recommends this component.
- Sources: https://github.com/espressif/esp-bsp/tree/master/components/esp_lvgl_port;
  https://docs.lvgl.io/9.3/details/integration/chip/espressif.html;
  `rgb_lcd.rst` (v6.2-beta1).

### 2.2 Bandwidth (480 × 480, RGB565)

| Quantity | Value | Basis |
|---|---|---|
| Frame size | 480 × 480 × 2 B = 460,800 B | arithmetic |
| Scan-out at 60 Hz | 27.6 MB/s of PSRAM reads (EDMA), continuous | arithmetic |
| Pixel clock | about 16-18 MHz at 60 Hz. The panel's porches set the real figure; take it from the chosen panel's datasheet (candidates in #3: NHD-4.0-480480AF-ASXP-CTP, CFAF480480A0-040TC). | [est] |
| S31 PSRAM raw | 8-bit DDR at 250 MHz ≈ 500 MB/s raw, on a bus independent of flash | [vendor]; `SOC_PSRAM_MEMSPI_IS_INDEPENDENT` |
| Double-buffer worst case (full-screen redraw at 60 Hz) | about 27.6 MB/s render writes plus about 27.6 MB/s buffer sync, on top of scan-out: ≈ 83 MB/s | [est] |

IDF documents that in `fb_in_psram` mode the EDMA and the CPU share PSRAM
bandwidth, and that "a high pixel clock might cause LCD peripheral
starvation" (`rgb_lcd.rst` §Single Frame Buffer in PSRAM). At about 17 MHz
PCLK on an 8-bit DDR 250 MHz bus the estimated margin is large. This is an
estimate, not a measurement. Gate G-E2 measures it.

### 2.3 Design choices this implies

| Aspect | Choice | Why |
|---|---|---|
| Tearing | `num_fbs = 2` plus vsync buffer swap ("Double Frame Buffer in PSRAM", `rgb_lcd.rst`); `esp_lvgl_port` `avoid_tearing`. About 0.9 MB PSRAM. | Standard driver path. |
| CPU load | LVGL renders on one 320 MHz RISC-V core. The thermostat UI is mostly static with small dirty areas. Expected low single-digit % idle. No CPU scan-out work in plain EDMA mode. [est] | — |
| Control-task isolation | control_core runs in its own task, pinned to the core LVGL does not use, at higher priority. The external TPS3430 watchdog (power §5.6) still bounds any hang. The §1.3 kick checks (fresh classification, status read, read-back, no internal error) run in that task, so a display stall on the other core cannot earn a kick. | A display problem must never delay or fake the control tick. |
| Touch latency | I2C CTP IRQ → LVGL indev read → render → next scan-out (≤ 16.7 ms). Estimate 40-80 ms touch-to-pixel; can be tightened with an IRQ-driven read and a shorter indev period. [est] | Target to be set by ux (Q-S31-2). |
| Memory | 2 × 460,800 B frame buffers plus LVGL draw buffers and assets: ≥ 2 MB PSRAM. Modules listed as `-N16R16V` (16 MB PSRAM) appear on Espressif's module page. [vendor; availability for electronics] | — |
| UI screenshots | LVGL renders headless on host (SDL or a memory frame buffer), so CI can produce revision-matched screenshots for the ux gate from the same UI code. [est] | — |
| Panel init | Many 480×480 RGB panels need a 3-wire SPI init sequence for the panel's driver IC. The table comes from the panel vendor. | Electronics supplies the controller IC and table. |

**Option D (removed).** The BT817 would have owned scan-out (no frame
buffer, no PSRAM bandwidth or flash-cache interaction) at the cost of a
bespoke EVE driver and display-list UI outside IDF and LVGL. Its removal
moves the display risks onto the S31 itself; R3, R4 and R6 below are the
risks EVE would have avoided.

## 3. Portability of control_core and the host tests

**control_core and the host tests port unchanged.** [src][build]

- `firmware/components/control_core` is pure C11. It includes only its own
  `cc/*.h` headers, `<math.h>` and `<string.h>`. It contains no IDF headers,
  pins or parts. All I/O goes through the `cc_hal_t` struct (`cc/cc_hal.h`).
- **Host tests** (`firmware/test/host`, Unity plus the mutation script)
  compile control_core with the host gcc under ASan/UBSan. They never see the
  target.
- **Build evidence [build]:**
  - Run on builder.mi on 2026-12-11.
  - Input: a fresh clone of `fw/g2a-core` @ 497944d, built in
    `espressif/idf:v6.1` (the same image digest CI pins).
  - Steps: `idf.py --preview set-target esp32s31 && idf.py build && idf.py size`.
  - Result: "Successfully created ESP32-S31 image".
  - `thermostat.bin` is 0x349a0 B (79 % of the 1 MB app partition free), with
    sha256 `a2134e31e28dfb66afdea6b33c1b19b8db7e20ed3ba8076546423223b01f9146`.
  - Static use: DIRAM 70,204 / 503,744 B; LP SRAM 24 / 32,768 B.
  - A one-off probe, not part of CI. The artifacts were deleted.
- **What the board port changes** (none of it touches control_core):
  1. Replace `firmware/main/stub_hal.c` with the real S31 board HAL.
  2. Make esp32s31 the skeleton's target: `sdkconfig.defaults` sets
     `CONFIG_IDF_TARGET="esp32s3"` today; change it (or add
     `sdkconfig.defaults.esp32s31`) and update `firmware/scripts/idf-build.sh`
     and `.github/workflows/firmware.yml`.
  3. Bump the image pin from `espressif/idf:v6.1` to the release chosen in
     §5 item 1, by digest, so `--preview` is not needed.
  4. Add the display/UI component (`esp_lcd` RGB + `esp_lcd_touch` +
     `esp_lvgl_port`/LVGL) and a headless LVGL host build for screenshots.

  Items 2 and 3 change a CI gate, so they wait for the lead's approval
  (Q-S31-1) and are not done during the current Gate 2a review of
  `fw/g2a-core`.

## 4. Risks

Ordered by what they can break. Owner in the last column.

| # | Risk | Severity | Mitigation / owner |
|---|---|---|---|
| R1 | **Reset-state GPIO behaviour vs the safety contract.** Power §5.6 requires that on an MCU software reset or panic without WDO, "the GPIOs return to input, and the 10 kΩ pull-downs make every REQ = 0". The S31's default pull states, strapping pins and any pins driven during ROM boot have not been checked. A pin that defaults to pull-up, is a strapping pin, or is toggled by the ROM/bootloader (e.g. flash/PSRAM, USB-JTAG, ROM log UART) must not carry REQ_x, REQ_M, ARM_SET, CLR_GAP or WDI. The RGB IOMUX set (§1.2) takes about 20 pins, which narrows the choice. | **High (safety contract)** | Electronics: check every candidate against the S31 datasheet/TRM IO_MUX reset table and record it in the pin contract. Firmware: a build-time table check in the board HAL that refuses strapping/boot-driven pins for these signals, plus bench G-E5. |
| R2 | **Young target.** The S31 left preview on 2026-10-29/30 and SoC fixes are still landing (§1.1). Driver bugs are likely, especially RGB + PSRAM + Wi-Fi/BLE together. | High (schedule) | Firmware: pin a release by digest (§5), track S31 release-note entries, run G-E1 to G-E4 before the PCB is committed. |
| R3 | **PSRAM bandwidth starvation** under Wi-Fi, BLE and LVGL load: display shift or corruption (IDF warns about this in `fb_in_psram` mode). | Medium | Firmware: low PCLK (≈ 17 MHz), IOMUX RGB pins (electronics), no bounce buffers, no full-screen animations. Gate G-E2. |
| R4 | **Flash-cache interaction with scan-out.** Bounce-buffer mode stops the display while the cache is disabled (NVS writes, OTA): "the LCD CANNOT function if the external memory cache is disabled". control_core writes NVS on safety paths (proof flags, reservations, gate record, counters), and those writes must not be slowed or reordered by display work. | Medium | Firmware: plain EDMA `fb_in_psram` on the independent PSRAM bus; never bounce buffers. Gate G-E3 also measures the durable-commit time of the proof flag (the Q-FW-20 1.20 s bound) with the display running. |
| R5 | **Security feature maturity.** The S31 flash-encryption example only appears from v6.1.1. Secure boot is V2 **RSA only**. `security_features_app` does not list the S31. | Medium | Firmware: v6.1.1 or later; production-mode encryption + secure-boot bring-up on a devkit with our partition table before release. |
| R6 | **Hold-up and the R–C input limit.** The S31 plus continuous PSRAM scan-out changes the steady draw (requirements.md: ≤ 4.5 VA RMS, budgeted at 100 % radio airtime) and the draw during hold-up. Power §5 budgets were done for the S3. The last-gasp energy model (§2.4, power §3.2) depends on that draw. | Medium | Electronics re-budgets. Firmware can stop scan-out (not only the backlight) at AC_FAIL; that is a new last-gasp action and needs a ruling (Q-S31-3). |
| R7 | **Module availability.** ESP32-S31-WROOM-1U and N16R16V variants are listed on Espressif's module page. Stock and lead time unverified. | Medium | Electronics. |
| R8 | **Display-task coupling to control.** LVGL on PSRAM, Wi-Fi and BLE share the cache and DMA. A badly placed ISR or a long cache-disabled section could delay the control task. | Medium | Firmware: control task pinned to its own core at higher priority, its code and data in internal RAM (IRAM/DRAM, not PSRAM), and its timing logged in G-E2. The external watchdog bounds the worst case. |
| R9 | **Panel-init interface.** The 3-wire SPI init table is panel-specific and vendor-supplied. | Low | Electronics. |

## 5. What must be in place before the board port

### 5.1 In ESP-IDF (and our pin of it)

1. **A pinned IDF release with the post-v6.1.1 S31 fixes.** v6.1.1 is the
   first release with the S31 as a supported target and with the S31 in the
   flash-encryption example. Fixes such as 73affb45 (`fix(soc/esp32s31)`,
   2026-12-03) are on master and in v6.2-beta1 but not in v6.1.1. Wanted:
   v6.1.2 or v6.2 final, pinned by digest. Staying on v6.1.1 is acceptable
   only with a recorded reason and a check that none of the later S31 fixes
   touch LCD_CAM, PSRAM, GPIO/IO_MUX reset, Wi-Fi/BLE coexistence, NVS/flash
   or the watchdogs. **Status: not yet released** (as of 2026-12-11; v6.2 is
   at beta1).
2. **No open IDF issues** against S31 RGB LCD + PSRAM, S31 Wi-Fi/BLE
   coexistence, or S31 flash/NVS timing that affect our configuration.
   Check at port time; this changes daily. **Status: to check at port time.**
3. **Production security flow** (flash encryption release mode + secure
   boot V2 RSA) working on the S31 with our partition table. In IDF the
   pieces exist from v6.1.1; the demonstration is ours (devkit). **Status:
   not done.**
4. **`esp_lvgl_port` and `esp_lcd_touch` for our touch controller** resolve
   on the pinned IDF for esp32s31 via the component manager, pinned by
   version in `idf_component.yml`. **Status: to check when the touch
   controller is chosen** (electronics, #3).

### 5.2 In our repo

1. CI target and image pin move to esp32s31 and the release in 5.1 item 1
   (Q-S31-1; lead approval, after the Gate 2a review).
2. The pin contract from electronics lists, for every control signal, the
   S31 reset/strapping state (R1).
3. A board HAL skeleton for the S31 with the R1 build-time check and the
   control task's placement rules (R8).

### 5.3 On the bench (devkit, no HVAC equipment)

These need a person, an ESP32-S31 devkit and the candidate panel. None of
them are authorized yet; they are proposals (Q-S31-4).

- **G-E1:** RGB panel bring-up at the panel's nominal timing, double-buffered
  LVGL. No tearing visible on a moving test pattern.
- **G-E2:** a 1-hour soak with Wi-Fi traffic, BLE advertising, LVGL redraw
  and a control-task timing log. Pass: zero display shift or corruption, and
  control-step jitter within the control-spec budget (classification
  ≤ 100 ms, §1.2).
- **G-E3:** an NVS write storm (proof-flag commits at a high rate) and an OTA
  download while the display runs. Pass: no display artefacts, and every
  proof-flag durable commit inside the 1.20 s bound.
- **G-E4:** measured touch-to-pixel latency against the ux target (Q-S31-2).
- **G-E5:** reset-state check. Scope all REQ/ARM_SET/CLR_GAP/WDI candidate
  pins through POR, a software reset, a panic and a ROM download-mode boot.
  Pass: §5.6 behaviour (inputs, pulled low, no glitch).

## 6. Questions for the lead

- **Q-S31-1:** approve moving CI's IDF pin to the release in §5.1 item 1 (by
  digest) and the skeleton/CI target to esp32s31? Proposed: do it on a
  follow-up branch after the Gate 2a review of `fw/g2a-core`, keeping an
  esp32s3 build only until the S31 job is green. This is a CI-gate change.
- **Q-S31-2:** which touch-to-pixel latency target should G-E4 use?
  requirements.md and ux-direction.md have no numeric requirement (searched
  2026-12-11). Ux to set one.
- **Q-S31-3:** should the AC-loss last-gasp sequence also stop RGB scan-out
  to save hold-up current, or only turn off the backlight as architecture.md
  says now? This changes last-gasp behaviour and needs an electronics budget
  first.
- **Q-S31-4:** who is authorized to run bench gates G-E1 to G-E5, and on
  which devkit? This is physical work and needs Stefan's approval.
