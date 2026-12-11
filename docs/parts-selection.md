# Parts selection v0 (Gate 2a)

Status: **proposed** (hw-electronics, issue #3). Baseline: `main` @ 0befcca
(power-architecture v7.6, architecture, bench-plan v8.6, control-spec
v13.8.1, ux-direction v10.9). This document picks exact parts. It does
not change any Gate 1 decision; where a real part conflicts with one, the
conflict is listed in §8 as a question for the lead.

Evidence types used here: **[datasheet]** (primary manufacturer document,
revision given, all accessed 2026-12-11), **[distributor]** (price/stock
snapshot 2026-12-11, raw files in `hardware/bom/evidence/`),
**[calculated]**, **[estimate]**, **[unverified]**. Nothing here has been
built or measured.

## 1. Summary

| Item | Result |
|---|---|
| Recommended display + MCU | **ESP32-P4 + ESP32-C6, 4" 720×720 IPS MIPI-DSI panel (ST7703 class) with capacitive touch**, conditional on two lead rulings (§3.4) |
| Why not the Gate 1 baseline | No 480×480 QSPI panel with on-panel frame memory exists in the 3.5–4" class (§3.2). S3 + RGB parallel does not fit the pin budget (§3.3). |
| Parts cost, qty 10 | **$136/unit (P4 + C6)**; $121 S3 with a placeholder panel. **~$29 of the P4 figure is estimate.** |
| Per-unit total, qty 10 | **≈ $184 (P4 + C6)**, ≈ $167 (S3 placeholder): parts + 5 % attrition + fab/assembly **model** |
| Per-unit total, qty 100 | ≈ $123 (P4 + C6), ≈ $110 (S3 placeholder) |
| Earlier figure given to Stefan | $55–80 parts, $80–130 per unit at qty 10. **Corrected upward** (§7). |
| Blocking questions | Q-E1 (panel/MCU and VA budget), Q-E2 (ADC reference vs ADS7953), Q-E3 (PTC trip). §8. |

## 2. Block-by-block selection

Ratings are checked against the Gate 1 requirement named in the
"Design" column. "Count provisional" means the schematic sets the final
quantity. Prices are qty 10 / qty 100, USD, per part.

### 2.1 Input, protection and power

| Block | Design (Gate 1) | Chosen MPN | Key ratings [datasheet] | Alternate | Price | Stock / notes |
|---|---|---|---|---|---|---|
| Wall terminal J1 (plate board) | 7 positions: R, C, W1, Y1, G, 2 spare (§8 of power-arch) | WAGO 2601-3107 | 3.5 mm push-in THR [unverified] | WAGO 2604-3107 | 8.27 / 6.57 (LCSC) | LCSC 25. Datasheet not retrieved. Cost-down candidate (§7.2). |
| Plate-to-body contacts J2 | 7 circuits; R/C carry up to 2.35 A | Mill-Max 0906-series spring pin, MPN TBD | [unverified] | Preci-Dip 90155 [unverified] | 0.80 / 0.60 each [estimate] | Rating and hot-unplug behaviour open (Q-M1) |
| F1 | 2.5 A time-lag | Littelfuse 454 series 2.5 A (`04542.50MR`, orderable code **unverified**) | 125 V [unverified] | Bel 0697H series | 0.32 / 0.25 (price of 0454002.MR, 2 A, as proxy) | Clearing at 10–20 A prospective is the open Gate 2 SOA item (power-arch §2.3) |
| PTC1 | hold ≥ 0.40 A at 40 °C, trip ≤ 0.9 A, ≥ 60 V | Bourns MF-MSMF050/60X-2 | 60 V; hold 0.44 A at 40 °C; **trip 1.00 A at 23 °C** [datasheet: MF-MSMF Rev BE 09/26] | MF-MSMF035/60X (hold 0.30 A at 40 °C: fails); MF-R040 (radial; 40 °C derating not retrieved) | 0.37 / 0.27 | **Q-E3**: no 1812 60 V part found that meets both hold and trip |
| Bridge D1–D4 | ≥ 100 V Schottky | onsemi MBRA1H100T3G | 100 V, 1 A, SMA | Vishay SS1H10-E3/61T | 0.21 / 0.17 | LCSC 10 545 |
| TVS_in | ≥ 45 V | Bourns SMBJ45CA | VRWM 45 V, VC ≈ 72.7 V at IPP | Littelfuse SMBJ45CA | 0.02 / 0.02 | VC exceeds a 60 V buck; resolved by the 80 V buck below |
| Master TVS | SMBJ48CA | Littelfuse SMBJ48CA | VRWM 48 V, 600 W | Bourns | 0.05 / 0.04 | |
| Output TVS ×3 | SMAJ48CA | Littelfuse SMAJ48CA | VRWM 48 V, 400 W | Bourns | 0.04 / 0.04 | TVS datasheets themselves not retrieved |
| R_S | 8.2 Ω series | Vishay AC03 8.2 Ω 5 % (AC03000008208JAC00) | 3 W axial | Vishay AC05 | 0.65 / 0.46 | Pulse rating vs the cold-start energy to check at schematic |
| C_bulk | 330 µF ≥ 63 V | Panasonic EEUFR1J331 | 63 V low-ESR, radial | Nichicon UVZ1J331MPD | 0.51 / 0.39 | LCSC 3 (low). **Height** is an interface item. |
| Buck to 3.5 V | ≥ 60 V input | **TI LMR38020SDDAR** | 4.2–80 V, 2 A, 40 µA Iq, PFM, spread spectrum [datasheet: SNVSC40E] | TI LMR38010SDDAR (1 A: no margin over the TX + backlight + charge peak) | 1.84 / 1.48 | LCSC 16 201, DigiKey 2485. **80 V** rating sits above the SMBJ45CA clamp (≈ 72.7 V). |
| Buck inductor | — | Sunlord SWPA4030S150MT (placeholder) | 15 µH; **Isat must exceed the LMR38020 current limit** [unverified] | Coilcraft XGL4030-153MEC | 0.30 / 0.20 [estimate] | Final L at schematic |
| Hold-up | TPS61094 | **TI TPS61094DSSR** | [datasheet: SLVSFH6C] | — | 2.30 / 1.89 | |
| Hold-up inductor | — | Sunlord SWPA4020S1R0NT | 1 µH; Isat vs TPS61094 limit [unverified] | Coilcraft XGL4020-102MEC | 0.06 / 0.04 | |
| Cell | 15 F Ø12.5×30 (kept, power-arch §3) | **Eaton SCCT30B156SRB** | 15 F 3.0 V [datasheet not retrieved this gate; Gate 1 values used] | SCCS30B126SRB (12 F: not admitted for HA) | 2.51 / 1.27 | authorized 1106 |
| V_SYS supervisor | 3.10 V ± 1.5 %, delay ≥ 300 ms | **TI TPS389001DSER** (adjustable) | VIT 1.15 V ± 1 % max; CT sets delay [datasheet: SLVSD65A] | — | 1.28 / 1.04 | No fixed 3.1 V option exists; the fixed 3.0 V part trips at 2.89 V. 0.1 % divider gives ≈ ± 1.3 % [calculated]. |
| VIN_OK supervisor | 3.0 V | TI TPS3840PL30DBVR | push-pull, active-low [datasheet: SNVSB03E] | — | 0.63 / 0.49 | |
| Watchdog | TPS3430 | **TI TPS3430WDRCR** | [datasheet: SBVS366A] | — | 2.00 / 1.64 | LCSC 5; Mouser stocked |
| V_DRV load switch | quick discharge | TI TPS22918DBVR | 5.5 V, 2 A, QOD [datasheet: SLVSD76C] | — | 0.35 / 0.28 | |
| Cell OV comparator | M18 | TI TLV3012AIDBVR | comparator + 1.242 V ref [datasheet: SBOS300C] | — | 1.91 / 1.56 | |
| Q_CELL | P-FET | Diodes DMG2305UX-7 | −20 V [datasheet: DMG2305UX] | — | 0.10 / 0.08 | |

### 2.2 AC switches

| Block | Chosen MPN | Ratings [datasheet] | Alternate | Price | Notes |
|---|---|---|---|---|---|
| FETs ×8 (Q_M, Q_W, Q_Y, Q_G pairs) | **TI CSD19538Q3A** | 100 V, 49/59 mΩ at 10 V, Coss 69/90 pF at 50 V, IDSS ≤ 1 µA, EAS 8.1 mJ [SLPS583B] | CSD19537Q3 [SLPS549B]: breaks the leakage budget (Coss 251/326 pF) | 1.33 / 1.18 (LCSC price of the CSD19538Q3AT reel variant) | **Availability:** no authorized US distributor stock on 2026-12-11; LCSC 6 (AT) / 4289 (A at $5.35, an outlier price); TI direct 128. Flagged. |
| Drivers ×4 | **TI TPSI3050DWZR** | three-wire mode, [SLVSGO9C] | TPSI3050QDWZRQ1 (automotive grade, +$2.4) | 4.01 / 3.48 | LCSC 1091, Mouser 426, TI 23 632 |
| G–S clamp ×4 | Diodes AZ23C12-7-F (dual 12 V) | [AZ23C2V7–C51 datasheet] | — | 0.18 / 0.12 | |

### 2.3 Sensing, logic and ADC

| Block | Design | Chosen MPN | Ratings [datasheet] | Alternate | Price | Notes |
|---|---|---|---|---|---|---|
| External ADC | ≥ 12 ch (16 preferred), 12 bit, SPI, sequencer, ≥ 100 kS/s in burst | **TI ADS7953SDBTR** | 16 ch, 12 bit, 1 MS/s, auto-sequence; **REFP 2.0–3.0 V max, 2.5 V nominal** [SLAS605C] | ADS7952 (12 ch); ADI AD7490 / MAX11131 (datasheets not retrievable: analog.com timed out) | 7.85 / 5.04 | 10 used + 2 v2 spares + 4 free. See **Q-E2** on VREF. |
| ADC reference | 3.0 V ± 0.5 % | TI REF3030AIDBZR (0.2 %) | 3.000 V ± 0.2 % → up to 3.006 V | TI REF3025AIDBZR (2.5 V) | 0.39 / 0.29 | 3.006 V can exceed the ADS7953's 3.0 V REFP maximum: **Q-E2** |
| TS buffers + V_OFS buffer | rail-to-rail CMOS, ≤ 1 nA bias, ± 1 mV offset budget | **TI OPA4388IPWR ×2** | Vos ± 8 µV, Ib ± 500 pA (± 600 pA 0–85 °C) [SBOS777D] | TLV9064 **fails**: Vos ± 1.6 mV at 25 °C, ± 2 mV over temperature [SBOS839N] | 3.75 / 3.18 | 7 of 8 channels used |
| TS strings, 6 × 20 MΩ | ≥ 20 MΩ ± 0.5 %, series chain | **Vishay MCA1206MD5004BP500 ×4 per string** | 5 MΩ, ± 0.1 %, 25 ppm/K thin film [distributor listing; datasheet not retrieved] | Susumu RG3216P-5004-B-T5 (0 stock) | 0.34 / 0.25 each | ± 0.1 % also meets the tighter Gate 2 option (power-arch §5.7). 24 parts. Max working voltage per resistor to confirm (string sees ≤ 47.6 V). |
| TS taps ×6 | 1.00 MΩ ± 0.1 % | Vishay TNPW12061M00BEEA | 0.1 %, 25 ppm | — | 0.26 / 0.20 | |
| Tap capacitors ×6 | 100 pF ± 2 % C0G | Murata GRM1885C1H101GA01D | 50 V C0G | — | 0.10 / 0.08 | |
| R_probe, R_pd | 4.7 MΩ | Vishay CRCW12064M70FKEA (generic) | 1 % 1206 | any | ≈ 0.02 [estimate] | count provisional |
| Comparators (AC_FAIL, PF, HOLD_TRIP, LOWPK) | push-pull | TI TLV7034PWR | quad push-pull [SLVSE13J]; TLV704x is open-drain | — | 1.76 / 1.44 | count provisional |
| Hold timer | one-shot | TI SN74LVC1G123DCUR | [SCES586E] | DCTR reel | 1.06 / 1.03 | authorized stock 18; LCSC 1377 |
| WDT_RST + ACF_SEEN | 74LVC2G74 | TI SN74LVC2G74DCUR | [SCES203Q] | SN74LVC2G74DCTR | 0.99 / 0.76 | no authorized US stock; LCSC 6808 |
| Other latches ×3 | D FF | TI SN74LVC1G74DCUR | [SCES794G] | — | 0.37 / 0.30 | count provisional |
| Gating | AND / 3-AND / INV | SN74LVC1G08DBVR ×4, SN74LVC1G11DBVR ×2, SN74LVC1G04DBVR ×2 | [SCES217AA, SCES487J] | — | ≤ 0.14 | count provisional |
| Status registers ×2 | 74HC165 | TI SN74HC165PWR | [SCLS116H] | SN74LV165A | 0.33 / 0.26 | |
| **MISO share buffer (new)** | — | TI SN74LVC1G126DBVR, OE = ADC_CS (inverted sense as needed) | 3-state buffer | — | 0.07 / 0.05 | The 74HC165 QH output does not tri-state, so it would fight the ADS7953 on a shared MISO. A design detail, not a Gate 1 change. |
| Temp / RH | SHT4x | **Sensirion SHT45-AD1B-R2** | [datasheet not retrieved this gate] | SHT41-AD1B-R2 | 3.45 / 3.45 | On the thermal tab (interface contract §6) |
| Ambient light | ALS | TI OPT3001DNPR | photopic [SBOS681C] | **Vishay VEML7700-TT** (in stock) | 1.95 / 1.53 | OPT3001: no authorized US stock, LCSC 3. Switch to VEML7700 if still short at order time. |
| Proximity (wake on approach) | prox | Panasonic EKMC1603111 (PIR, digital) | [datasheet not retrieved] | EKMB1303111K (lower current) | 5.83 / 4.82 | Needs a lens window: mechanical item (Q-M2). A cost-down candidate if UX accepts touch/ALS wake only. |
| Backlight | boost LED driver | TI TPS61169DCKR | [SNVSA40B] | TPS61160ADRVR [SLVS937C] | 0.49 / 0.38 | Panel LED string to confirm with the chosen panel |
| Recovery button | rear, recessed | C&K PTS810SJM250SMTRLFS | 50 mA 16 V | — | 0.52 / 0.40 | |
| Debug | isolated | Tag-Connect TC2030 footprint (no part) | — | — | 0 | No USB receptacle: logic ground is the bridge negative (bench-plan §3.3). USB D+/D− go to test pads; debug always through FX-USB. |

## 3. Display and MCU

### 3.1 Requirement

UX (§2): square, about 3.5–4", 480×480 class, capacitive touch, ≥ 300 cd/m²
(400 preferred), smooth dimming. Gate 1 baseline: ESP32-S3 with a QSPI
480×480 panel that has **on-panel frame memory** (rendered once, panel
self-refreshes; a hung MCU can't leave a stale image lit). Alternative
named in architecture: ESP32-P4 + C6.

### 3.2 Controller survey (QSPI with frame memory) [datasheet]

| Controller | Interface | Frame memory | Max resolution | Fits 480×480? |
|---|---|---|---|---|
| Sitronix ST77903 (spec P0.5) | QSPI | **none** (RAM-less; MCU streams every frame) | 400×480 | no (and no memory) |
| Sitronix ST77916 (V1.0) | QSPI | yes | 360×390 | no |
| Sitronix ST77922 (V0.1) | QSPI | yes | ≤ 400×400 (with RAM) | no |
| Solomon SPD2010 (L-WEA2010 rev 0.50) | QSPI | yes | 454×454 | close, but no 3.5–4" square glass found [unverified] |
| Sitronix ST7701S (V1.4) | RGB / MIPI | **none** | 480×864 | resolution yes, frame memory no |
| Square AMOLED (CO5300/SH8601 class) | QSPI | yes | ≈ 466×466 at ≤ 2" | size no |

**Conclusion [datasheet]: an ESP32-S3 + 480×480 QSPI frame-memory panel at
3.5–4" is not available.** The baseline cannot be built as written.

### 3.3 Options

| Option | Panel | Pins / fit | Frame memory | Notes |
|---|---|---|---|---|
| A. S3 + smaller QSPI panel | ≤ 400×400 (ST77922) or 454×454 (SPD2010) | fits (map in §4) | yes | Breaks UX "3.5–4", 480×480" unless UX accepts ≈ 2.8–3.4" glass. No verified panel MPN. |
| B. S3 + 480×480 ST7701S RGB | 4" (e.g. the Waveshare ESP32-S3-Touch-LCD-4 reference) | **does not fit**: 16-bit RGB + sync uses ≈ 20 GPIO; the reference board uses almost every GPIO plus a TCA9554 expander; our design needs 29 | no (MCU streams at PCLK ≈ 21 MHz; 26 fps LVGL on the reference) | Moving safety outputs to an expander is a Gate 1 change (direct, non-strapping safety pins). Rejected. |
| **C. P4 + C6 + MIPI-DSI** | **4" 720×720 IPS (ST7703 class)**; or 4" 480×480 MIPI (ST7701S MIPI) | P4 has 55 GPIO: no pin pressure | no (DSI streams from PSRAM; the P4 has a DMA2D and PPA) | Reference: Waveshare ESP32-P4-WIFI6-Touch-LCD-4B (ESP32-P4NRW32 + ESP32-C6-MINI-1U over SDIO). Espressif ships `esp_lcd_st7703`. |

**Frame memory.** Gate 1 credited frame memory with "a hung MCU can't leave a
stale image lit", but the same paragraph also relies on the watchdog reset
pulling the backlight and panel reset off until a fresh frame. On option C,
PANEL_RST and BL_PWM keep their pull-downs, so the stale-image rule still
holds through the reset path. Firmware must not light the backlight before
the first frame; this is unchanged.

### 3.4 Recommendation

**Option C: ESP32-P4NRW32X + ESP32-C6-MINI-1-N4, 4" 720×720 IPS MIPI-DSI
panel with capacitive touch.** Conditional on:

1. **Q-E1 power.** P4 + C6 draw more than the S3 [datasheet, estimate]:
   C6 TX 802.11b at 20.5 dBm 382 mA vs S3 340 mA (C6 v1.5, S3 v2.2); P4 at
   400 MHz 56–150 mA (P4 v0.7 Table 5-7) vs the 60 mA CPU line in the
   Gate 1 budget; plus the DSI PHY and the P4 core DC-DC. Estimate
   **+≈ 100 mA at 3.3 V ≈ +0.33 W**, which takes the 1.946 W bound to
   ≈ 2.28 W and the worst-case input from 4.26 VA to **≈ 4.9 VA, over the
   4.5 VA limit** (≈ 2.2 VA per W at that corner) [calculated from Gate 1
   §2.2]. A C6 TX power cap would recover most of it, but Gate 1 treats
   stack caps as defence in depth only. The lead must re-run §2.2 or rule.
2. **Chip-down P4.** No P4 module exists: QFN-104, external flash
   (W25Q128JVSIQ), 40 MHz crystal, external DC-DC for VDD_HP and a 2.5 V
   supply for the MIPI PHY (topology to confirm against Espressif's P4
   hardware design guidelines, not retrieved). 4-layer board required
   (assumed in the cost model anyway).
3. **Availability.** ESP32-P4NRW32X shows **no stock** at LCSC or
   authorized US distributors (2026-12-11). P4 datasheet is v0.7
   pre-release (chip revision v3.x).
4. **Panel MPN.** No bare-panel vendor MPN or panel datasheet is verified.
   Luminance ≥ 300 cd/m² and cover reflectance are unverified.
5. **BLE.** The Shelly BLU (BTHome) path moves to the C6 (BLE 5) over
   ESP-Hosted. Firmware feasibility is hw-firmware's call.

If Q-E1 cannot close, the fallback is **option A** with UX accepting a
smaller panel, which keeps the S3 GPIO map in §4.

## 4. ESP32-S3 GPIO map (option A / Gate 1 baseline)

Module ESP32-S3-WROOM-1-N16R2 (quad PSRAM, so GPIO35–37 are free; GPIO47/48
are 3.3 V on R2) [datasheet: WROOM-1 v1.8, S3 v2.2 Tables 2-1, 2-2]. 29
functions per power-arch §9 plus USB/UART/BOOT test access. Reset-state
notes: WPU at reset on GPIO0, 43, 44 (39 eFuse-dependent); WPD on 45, 46;
GPIO18–20 glitch high at power-up; GPIO1–14 and 17 have 60 µs low glitches
(harmless on pull-down outputs). Strapping pins: 0, 3, 45, 46.

| GPIO | Signal | Dir | Ext. pull | Why this pin |
|---|---|---|---|---|
| 4 | REQ_W1 | out | 10 k down | non-strapping, no high glitch |
| 5 | REQ_Y1 | out | 10 k down | " |
| 6 | REQ_G | out | 10 k down | " |
| 7 | REQ_M | out | 10 k down | " |
| 15 | ARM_SET | out | 10 k down | " |
| 16 | WDI | out | 10 k down | " |
| 17 | CLR_GAP | out | 10 k down | low glitch only |
| 21 | RUN_HOLD | out | 10 k down | no power-up glitch listed |
| 1 | CLR_WDR | out | 10 k down | low glitch only |
| 2 | CHG_INH | out | per power-arch | " |
| 8 | I²C SDA | io | 2.2 k up | |
| 18 | I²C SCL | out | 2.2 k up | high glitch is harmless on I²C |
| 10 / 12 / 11 / 13 / 14 / 9 | Panel QSPI CS / CLK / D0 / D1 / D2 / D3 | out/io | — | SPI2 IO_MUX pins (full speed) |
| 35 / 36 / 37 | ADC + 165 SPI3 SCK / MOSI / MISO | io | — | GPIO matrix; ≤ 20 MHz is enough for the burst |
| 40 | ADC_CS | out | 10 k up | |
| 41 | STAT_LD | out | 10 k up | |
| 38 | AC_FAIL | in (IRQ) | per power-arch | |
| 39 | PIR_OUT (proximity) | in | — | input only role; eFuse WPU irrelevant |
| 42 | TOUCH_INT | in | 10 k up | |
| 45 | PANEL_RST | out | 10 k down | strap needs low at reset: pull-down agrees |
| 46 | TOUCH_RST | out | 10 k down | strap: same |
| 47 | RECOVERY_BTN | in | 10 k up | non-strapping; no path to drive logic |
| 48 | BL_PWM | out | 10 k down | |
| 19 / 20 | USB D− / D+ | — | — | **test pads only** (debug via FX-USB) |
| 43 / 44 | UART0 TX / RX | — | — | TC2030 |
| 0 | BOOT | strap | 10 k up | TC2030 / test pad |
| 3 | spare (strap) | — | — | leave unconnected |

30 functions assigned; GPIO3 (strap) is the only unused GPIO. The 6 spare bits of the second 74HC165 cover
v2 slow inputs (power-arch §8). If option C is chosen, a P4 map follows;
the P4 has no pin pressure.

## 5. Panel shortlist

| # | Panel | Controller | MCU | Status |
|---|---|---|---|---|
| 1 (**recommended**) | 4" 720×720 IPS MIPI-DSI + CTP | ST7703 class | P4 + C6 | reference board exists; bare-panel MPN unverified |
| 2 | 4" 480×480 IPS MIPI-DSI + CTP | ST7701S (MIPI) | P4 + C6 | panel family common [unverified MPN] |
| 3 | 4" 480×480 IPS RGB + GT911 | ST7701S | S3 | rejected: pin budget (§3.3 B) |
| 4 | ≈ 2.8–3.4" ≤ 400×400 QSPI | ST77922 / ST77916 | S3 | needs a UX waiver |
| 5 | ≈ 3.4" 454×454 QSPI | SPD2010 | S3 | no square glass found |

Price for #1: **$20 (qty 10) / $15 (qty 100) [estimate]**; no distributor
price was retrievable.

## 6. Off-board mechanical low-limit survey

Requirement (power-arch §7, requirements §Freeze): SPST/SPDT closes on fall,
≈ 4–5 °C (≈ 40 °F) fixed or lockable, differential ≤ 3 K, contacts ≥ 30 VAC
≥ 1 A pilot duty at 24 VAC with a stated low-voltage minimum load, senses
the protected zone, wired R–W at the equipment on the same R. Stefan
confirmed (2026-12-11) it stays at both sites.

**Method and limits.** Manufacturer sites (Copeland/White-Rodgers, Johnson
Controls, Resideo) and the distributors that carry these parts (SupplyHouse,
Grainger, Mouser, DigiKey) blocked or soft-404'd automated retrieval on
2026-12-11. **No low-limit datasheet was obtained.** Every value below is
[unverified] and must be checked from the manufacturer's literature before
the site qualification in requirements §Freeze.

| Candidate | Class | Believed range / action | Concern to verify |
|---|---|---|---|
| Johnson Controls A19 family (e.g. A19ABC-24C) | line-voltage room/remote-bulb, SPDT | wide range reaching below 40 °F [unverified] | silver contacts: minimum load at 24 VAC into a furnace-board W input (tens of mA); differential |
| White-Rodgers 1F56N-444 | low-voltage mechanical heat thermostat | lowest setpoint may be 45–50 °F [unverified]; may not reach 40 °F | range; lockable setpoint |
| Honeywell T6031 / similar remote-bulb | line-voltage | wide range [unverified] | same as A19 |
| Snap-disc fixed 40 °F close-on-fall (Sensata/Airpax, Portage, Elmwood class) | fixed bimetal | fixed 40 °F, but differential typically 10–20 °F [unverified] | differential > 3 K; mounting |

**Recommendation (provisional).** A **Johnson Controls A19-family room
thermostat with an SPDT snap switch, set ≈ 40 °F and locked**, because it
is the only class that plausibly meets range and lockability together.
Before Gate 6 someone with browser access pulls the A19 bulletin and
confirms: range, differential, contact material and minimum load at
24 VAC, and NEMA enclosure. If the minimum load is not stated for low
voltage, choose a variant with gold contacts or a low-voltage model.
No purchase.

## 7. Cost

### 7.1 Summary [distributor + estimate]

From `hardware/bom/bom-v0.csv` via `hardware/bom/tools/bom_totals.py`
(run on builder.mi, `python:3.12-slim`, 2026-12-11):

| Variant | Qty | Parts | of which estimate | Parts + 5 % attrition | Fab + assembly (model) | **Per unit** |
|---|---|---|---|---|---|---|
| S3 (placeholder panel) | 10 | 120.88 | 20.35 | 126.93 | 40.02 | **166.95** |
| S3 (placeholder panel) | 100 | 96.55 | 15.00 | 101.38 | 8.74 | **110.12** |
| **P4 + C6, 4" 720×720** | 10 | 135.83 | 29.70 | 142.62 | 41.65 | **184.27** |
| **P4 + C6, 4" 720×720** | 100 | 108.03 | 21.95 | 113.43 | 9.29 | **122.72** |

**Fab/assembly model assumptions [estimate; no quote requested]:**
JLCPCB; main board 4-layer ≈ 80×80 mm, plate board 2-layer ≈ 70×70 mm;
two PCBA jobs ($50 setup), stencils $16; $3 per unique extended part per
order (57–61 parts); SMT $0.0017/joint (650 S3 / 900 P4 joints); THT
hand-solder 30 joints at $0.0173; global sourcing for TI parts not stocked
at LCSC $2/unit at 10, $0.50 at 100; shipping and duty $70 (10) / $220
(100). **Excluded:** enclosure (#4), the low-limit (a site item), labour,
tax. Display fitting and cell fitting are by hand.

**Correction.** Stefan was told $55–80 parts and $80–130 per unit at qty 10.
The priced BOM gives **≈ $136 parts and ≈ $184 per unit at qty 10** for the
recommended variant; ≈ $123 per unit at qty 100. The earlier range was low
because it did not price the four isolated drivers, eight switch FETs, 24
precision string resistors and the panel at their real cost.

### 7.2 Largest contributors (qty 10, P4 + C6)

| $ | Part | Cost-down option (each needs a ruling) |
|---|---|---|
| 20.00 | panel (estimate) | 480×480 MIPI panel may be cheaper [unverified] |
| 16.04 | 4 × TPSI3050 | none without a Gate 1 change |
| 10.64 | 8 × CSD19538Q3A | TI direct pricing may be lower; not retrieved |
| 8.27 | WAGO 2601-3107 | a generic 3.5 mm pluggable/push-in terminal (≈ $1–2) [unverified] |
| 8.16 | 24 × 5 MΩ 0.1 % | ± 0.5 % thick film (KOA RS73, 0 stock today) |
| 7.85 | ADS7953 | — |
| 7.50 | 2 × OPA4388 | needs a ± 1 mV-class quad; few cheaper |
| 5.83 | PIR | drop if UX accepts touch/ALS wake |
| 5.60 | 7 spring pins (estimate) | depends on Q-M1 |

## 8. Questions for the lead

Electrical (mine to raise, not to decide):

- **Q-E1 (blocker): display/MCU.** 480×480 QSPI frame-memory panels do not
  exist at 3.5–4". Recommend P4 + C6 + 4" MIPI-DSI (§3.4). That needs
  a ruling on the 4.5 VA budget (≈ 4.9 VA estimated without a TX cap)
  and acceptance of a chip-down P4 whose availability is unverified.
  Alternatively UX accepts a smaller QSPI panel on the S3.
- **Q-E2 (blocker): ADC reference.** Gate 1 says VREF 3.0 V ± 0.5 %. The
  ADS7953's REFP maximum is 3.0 V [SLAS605C]; a 3.0 V ± 0.2 % reference
  can reach 3.006 V. Options: (a) REF3025 (2.5 V) with the string ratio
  rescaled so the 2.57 V worst-case tap fits under ≈ 2.45 V (≈ 1/23–1/25;
  recompute the e error bound and δ),
  (b) REF3030 and accept up to 0.2 % above the recommended-operating
  maximum (not recommended), (c) a different ADC whose reference range covers 3.0 V
  (ADI parts not retrievable today).
- **Q-E3: PTC1 trip.** No 1812 60 V PTC found that holds ≥ 0.40 A at 40 °C
  and trips ≤ 0.9 A. MF-MSMF050/60X: hold 0.44 A at 40 °C, trip 1.00 A.
  Accept trip ≤ 1.0 A or relax hold?
- **Q-E4: availability.** CSD19538Q3A (no authorized US stock),
  SN74LVC2G74 (LCSC only), OPT3001 (LCSC 3), ESP32-P4NRW32X (no stock),
  TPS3430 (LCSC 5). None is ordered; re-check before any build.
- **Q-E5: TS buffer.** TLV9064 fails the ± 1 mV offset; OPA4388 chosen
  (+$5.6/unit for two). Confirm.
- **Q-E6: MISO buffer.** SN74LVC1G126 added so the 74HC165 does not
  contend with the ADC on MISO. Confirm as a design detail.

Cross-discipline (for hw-mechanical via the lead):

- **Q-M1:** plate-to-body contacts: spring pins vs a board-to-board
  connector; ≥ 2.35 A on R/C; arcing if the body is pulled off with a call
  on (the switch is solid state, so the contact breaks load current).
- **Q-M2:** PIR lens window and field of view in the front face.
- **Q-M3:** interface-contract items in `docs/interface-contract.md` §9.

## 9. Datasheet index (all accessed 2026-12-11)

TI: CSD19538Q3A SLPS583B; CSD19537Q3 SLPS549B; TPSI3050 SLVSGO9C; TPS3430
SBVS366A; TPS61094 SLVSFH6C; LMR38010 SNVSC73B; LMR38020 SNVSC40E; LMR36015
SNVSB49D; TPS3890 SLVSD65A; TPS3840 SNVSB03E; TPS3839 SBVS193D; TPS22918
SLVSD76C; TLV7034 SLVSE13J; TLV9064 SBOS839N; OPA4388 SBOS777D; ADS7953
SLAS605C; TLV3012 SBOS300C; SN74LVC2G74 SCES203Q; SN74LVC1G74 SCES794G;
SN74LVC1G08 SCES217AA; SN74LVC1G11 SCES487J; SN74LVC1G123 SCES586E;
SN74HC165 SCLS116H; OPT3001 SBOS681C; TPS61169 SNVSA40B; TPS61160A
SLVS937C. Espressif: ESP32-S3-WROOM-1 v1.8; ESP32-S3 v2.2; ESP32-P4 v0.7
(pre-release); ESP32-C6-MINI-1 v1.5. Bourns MF-MSMF Rev BE 09/26. Diodes
DMG2305UX, AZ23C2V7–C51. Vishay VEML7700. Display controllers: Sitronix
ST77903 P0.5, ST77916 V1.0, ST77922 V0.1, ST7701S V1.4; Solomon SPD2010
L-WEA2010 rev 0.50.

**Not retrieved:** Analog Devices AD7490/MAX11131 (site timeout), TVS
(SMAJ/SMBJ), WAGO, Mill-Max, Littelfuse 454, Panasonic EEUFR and PIR,
Sensirion SHT4x, Eaton SCCT (Gate 1 values used), Vishay MCA/TNPW/AC03,
all low-limit thermostats, the panels.
