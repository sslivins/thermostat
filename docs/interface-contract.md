# Interface contract v0.2 (board side)

Status: **proposed** by hw-electronics (issue #3, Gate 2a). hw-mechanical
owns the enclosure side (issue #4, `docs/mechanical-concept.md` v1.1 on
`mech/g2a-concept` @ dfdf575, and `mechanical/`). Nothing here is agreed
until the lead merges both sides. Values marked [estimate] or [unverified]
are placeholders until the schematic/layout gate. Board revision: **rev A
(not yet drawn)**.

This contract assumes the **baseline, option E** (Stefan, #3 comment
7632669609): an **ESP32-S31-WROOM-1U-N16R16V** driving the Newhaven
NHD-4.0-480480AF-ASXP-CTP directly (RGB565), with the FT5426G touch on the
MCU I²C. There is no BT817 (`docs/parts-selection.md` §3.9). **Option D**
(S3 + BT817) is the documented fallback; its deltas are listed in §5. The
fallback panel (Crystalfontz CFAF480272H0-043SC, 4.3") keeps every
interface below except §5 and the face size.

**v0.2 changes from v0.1:**
- Baseline is option E: module, §5 panel interface, §6 heat sources, §7
  heights, §8 radio and §10 FX-RST.
- §11: VA is now E's computed worst case. The 4.5 VA limit is reopened,
  and the low-line PF finding is added.
- §12: the board revision ID goes on the 2 spare GPIO.

**v0.1 changes from v0:**
- MCU/panel changed from P4 + MIPI to S3 + BT817 + RGB.
- Adopted mechanical's P35 outline and holes (lead ruling).
- J2 is now 9 pins, with the body-detect loop at the row ends.
- J1 is the WAGO 2601-3107 (lead ruling).
- SW1 is a side-actuated switch at the button tab.
- PIR and ALS are on tabs.
- Antenna is a U.FL flex on the inner left wall.
- VA is updated with the real panel.



## 1. Assemblies

| Assembly | What | Boards |
|---|---|---|
| Wall plate | screwed to the wall; carries the field terminal and the plate side of the body contacts | **Plate (terminal) board**, 2-layer FR-4 1.6 mm, 52 × 30 mm |
| Body | panel, main electronics, cell, sensor tab | **Main board**, 4-layer FR-4 1.6 mm |

Only J1 sees field wiring. The plate board is passive: terminal, contact
pads and the detect bridge, with no polarised components. The power stage
is on the main board.

## 2. Coordinate system, outline and holes

- **Origin:** the plate centre, which is also the box centre. +x is right
  and +y is up, viewed from the front; +z points out of the wall. The z
  datum is the plate face (mechanical-concept v1.1 §4, §8.1).
- **Main board outline (P35, adopted):** **94.6 × 82.6 mm**, x ±47.3,
  y −35.3 … +47.3. Tabs extend below that edge (§6).
- **Mounting holes:** **4 × M2.5**, Ø 2.7 finished, at **(±39.8, +31.5)**
  and **(±39.8, −30.5)**. Keep copper and parts out of a Ø 6.0 mm ring
  around each hole on both sides; the hole is non-plated and isolated.
- **Panel/face size conflict (Q-M4):** the recommended 4" panel
  (77.86 × 81.84 mm outline) does not fit the P35 72 × 72 mm pocket and
  needs a P40-class face of 101–109 mm. The fallback 4.3" panel needs about
  115–120 mm [estimate]. The board follows whatever outline hw-mechanical
  issues for the ruled panel. Until then, P35 is the layout target and the
  panel area is reserved as in §7.

## 3. Field terminal J1 (plate board)

Part: **WAGO 2601-3107** (7 positions, 3.5 mm pitch, push-in; lead
ruling). Row along the bottom edge of the plate board, wire entries facing
−y. The terminal top must be ≤ 10.5 mm above the board; check this
against the WAGO drawing [not retrieved]. The current/voltage rating from
the WAGO datasheet is still to be confirmed [unverified]. Wire is 18–22
AWG solid thermostat cable. Labels are silkscreened and visible with the
body off.

| Pos (left → right, front view) | Name | Function | Rating needed |
|---|---|---|---|
| 1 | R | 24 VAC hot from the equipment | 30 VAC, 2.35 A |
| 2 | C | 24 VAC common | 30 VAC, 2.35 A |
| 3 | W1 | heat call | 30 VAC, 1 A |
| 4 | Y1 | cool call | 30 VAC, 1 A |
| 5 | G | fan call | 30 VAC, 1 A |
| 6 | S1 | spare (v2, power-arch §8) | 30 VAC, 1 A |
| 7 | S2 | spare (v2) | 30 VAC, 1 A |

## 4. Plate-to-body contacts J2 (9 pins)

- **Parts:** 9 × **Mill-Max 0951-0-15-20-71-14-11-0**, SMT, gold-plated,
  on the main-board back face. Ratings: 8 A at 30 °C rise, 6.4 A derated,
  100k cycles [maker web]. The free length and stroke against
  mechanical's 11.5 mm gap and ≥ 2.5 mm stroke are **[unverified]**; the
  maker drawing is not retrieved, so a custom length may be needed.
- **Plate side:** gold (ENIG) pads, Ø 2.5 mm, located by the plate pins.
- **Order:** one row in zone B9 (x ±14 requested, y +22 … +30). Pitch is
  2.54 mm, with +1.5 mm extra spacing on each side of the R and C pins.

| Pin (left → right, back view = mirrored) | Signal | Plate side |
|---|---|---|
| 1 | DET_A | bridged to pin 9 on the plate board |
| 2 | R | J1-1 |
| 3 | C | J1-2 |
| 4 | W1 | J1-3 |
| 5 | Y1 | J1-4 |
| 6 | G | J1-5 |
| 7 | S1 | J1-6 |
| 8 | S2 | J1-7 |
| 9 | DET_B | bridged to pin 1 |

- **Body-detect loop.** An open loop clears ARM in hardware, with no
  firmware in the path. The FET gates turn off ≤ 0.05 ms after the loop
  opens, and the outputs are off ≤ 3.05 ms after it opens, against the
  ≥ 5 ms target (parts-selection §11.1).
- **Make/break order.** The detect pins must break first (and make last).
  Mechanical guarantees this with pin length or plate relief (Q-M6).
- **Current broken on pull-off.** Supply current only: ≤ 0.27 A rms worst
  case. A maker break statement is outstanding (Q-E10).

## 5. Panel interface (option E baseline)

| Item | Board side |
|---|---|
| Display | Newhaven 40-pin 0.5 mm FFC. Connector: **Molex 5051104091**, bottom contact, on the main-board front at the panel FFC exit. **16-bit RGB565, HV mode** (PCLK 25 MHz, HSYNC, VSYNC; DE spare) from the S31 through 33 Ω series arrays. The panel is set to 16 bpp (ST7701S VIPF); the pin mapping of the unused panel colour LSBs is set at schematic [unverified]. The ST7701 3-wire init comes from S31 GPIO (CSX 25; SCL/SDA shared with SPI3 SCK/MOSI, write-only). PANEL_RST is GPIO24, also held low by WDO. |
| Touch | 6-pin 1.0 mm FFC, **Molex 522710679**. The FT5426G is on the **MCU I²C** (GPIO20/21, 0x38), with TOUCH_RST on GPIO54 and TOUCH_INT on GPIO55. |
| Backlight | 6.1 V / 140 mA typ LED string, driven by a TPS61169 on the main board. Off at reset (BL_EN pulled down) and when WDO asserts. |
| Second footprint | Crystalfontz CFAF480480A0-040TC (45-pin FPC; LED 15 V / 40 mA) |
| Fallback panel | Crystalfontz CFAF480272H0-043SC (40-pin FPC); connector and pinout per its datasheet at layout |
| Clearance | Front components under the panel ≤ **2.5 mm** (mechanical B5). The S31 module (3.2 mm) is outside the panel footprint [layout to confirm]. |

**Option D fallback delta (parts-selection §3.6, §4).** If the design
falls back to D, only these items change:
- **Module and display chip.** ESP32-S3-WROOM-1U-N16R2, 18 × 19.2 ×
  3.2 mm. A Bridgetek BT817Q-T (VQFN-64) and its 12 MHz crystal are added.
- **Display.** 24-bit RGB comes from the BT817.
- **Touch.** The FT5426G moves to the BT817 touch host.
- **Pins.** No spare GPIO; the board revision ID moves to 165 bits or an
  I²C EEPROM.
- **Test pad.** FX-RST gains EVE_PD_N.

## 6. Tabs, sensors and thermal

| Tab (mechanical ref) | Position | Carries | Rule |
|---|---|---|---|
| Sensor tab B2 | 12 mm wide, x ±6, down to y −45.8; sensor centre (0, −41.55) | SHT45-AD1B-R2 | Isolation slots on both sides of the neck. No pours across the neck; minimum traces. **≥ 25 mm from every heat source** (sensor-to-heat, lead ruling). |
| Button tab B3 | 8 mm wide, centred at x −32, down to y −43.8 | SW1 **Alps SKRTLAE010**, side-actuated, actuator facing −y at the tab tip (second footprint Panasonic EVQP7C01P); ALS on the front face | Aligned with the Ø 2 mm underside pinhole |
| PIR tab B17 | 12 mm wide, centred at x +30, into the chin | Panasonic EKMC1603111 on the front face, lens axis +z | Lens height ≈ 10.2 mm **[unverified]**; datasheet not retrieved |
| ALS B18 | front of the button tab, behind a Ø 3 mm chin window | TI OPT3001DNPR (VEML7700 second footprint, DNP) | outside the panel footprint |

Heat sources to keep ≥ 25 mm from the sensor: the S31 module,
LMR38020 + inductor, the four TPSI3050, R_S, the TPS61169 and the
TPS61094. (D fallback: also the BT817.)

## 7. Height zones [mechanical B5/B7/B16]

| Zone | Limit | Parts |
|---|---|---|
| Front, under the panel (72 × 72 at (0, +0.5) for P35) | ≤ 2.5 mm | SMT only |
| Front, outside the panel | ≤ 3.2 mm | S31 module, 18.0 × 20.5 × 3.2 mm (right side, outside the panel footprint; 1.3 mm longer than the S3-1U) |
| Back, right tall zone x +27 … +47.3, y −19 … +25 | ≤ 13.5 mm | 15 F cell (laid flat, along y), C_bulk (Ø 10 × 20, laid flat), R_S |
| Back, left tall zone | **removed** (antenna route B) | — |
| Back, contact zone B9 | per §4 | J2 |
| Back, elsewhere | ≤ 3 mm | SMT |

## 8. Radio

- **Module:** ESP32-S31-WROOM-1U-N16R16V (U.FL, "first generation"
  connector; U.FL / MHF I compatible). It sits **outside the panel
  area**, in the right-hand region. The S31 is 2.4 GHz only; Wi-Fi 6,
  BLE 5.4 and 802.15.4 share one RF path.
- **Antenna:** Taoglas FXP73.07.0100A flex on the inner left wall
  (mechanical route B), on a 100 mm U.FL cable. Alternate: Molex
  1461530050.
- **Copper pull-back:** board copper on **all layers at x ≥ −33**, which
  gives ≈ 15.8 mm to the flex.
- **Open (Q-M5):** the 4" panel frame is ≈ 9 mm from the flex. The RF1
  bench check decides; if it fails, move the flex to the top wall.

## 9. User access and service

| Item | Board side | Enclosure side (hw-mechanical) |
|---|---|---|
| Recovery button SW1 | button tab tip, side-actuated, actuator −y | Ø 2 mm underside pinhole with a guide bore |
| Debug | TC2030 footprint on the back face; USB D+/D− on test pads only | none: bench only |
| Test points | back face, ≥ 1.0 mm pads, labelled (§10) | none on the installed unit |

## 10. Test points (rev A, from bench-plan §3.2)

| Fixture | Pads |
|---|---|
| FX-RC | Rh_sw; W1, Y1, G (each to SRC-COM via the harness); both sides of each switch Q_M, Q_W, Q_Y, Q_G; each EN; V_DRV; V_GS of each FET pair |
| FX-FET | D and S of each FET separately (8 FETs), low-inductance link pads |
| FX-SH | ACS comparator output; each switch gate; each REQ pin; each EN; ARM latch output; WDI; ACS/PF/HOLD_TRIP comparator outputs; HOLD_TRIP disable; hold-timer R/C; across each TVS; each TS buffer output; V_DRV; R_probe; WDT_RST D/SET; **BODY_OK; DET node** |
| FX-REFX | TS_R and TS_C string break links; V_OFS; one TS buffer; VREF (2.5 V) |
| FX-WDK | WDI link (MCU side and watchdog side) |
| FX-RST | WDI, WDO, CHIP_PU / EN, PANEL_RST (D fallback: EVE_PD_N) |
| FX-ESR / FX-DC | cell + and SUP (series link); V_SYS injection |
| General | GND (several), V_SYS, 3.3 V, VREF, V_bus, AC_FAIL, STAT_LD, ADC_CS |

**Grounding note:** logic ground is the bridge negative (bench-plan §3.3).
Every probe must be differential or isolated.

## 11. Electrical limits at the interface

| Item | Value | Source |
|---|---|---|
| Field voltage | 24 VAC nominal, ≤ 30 VAC + 10 % (33 VAC) | power-arch §2 |
| Current R/C | ≤ 2.35 A rms at the 2 A master corner | bench-plan FX-2A |
| Per output | ≤ 1 A rms, PF ≥ 0.35 | bench-plan FX-1A |
| Input VA | **The 4.5 VA limit is reopened** (Stefan, #3 7632669609) until the MI and SP transformer ratings are known. E's computed worst case is **5.41 VA**, or 4.94 VA nominal, with no mitigation. Each firmware-configurable mitigation is sized in parts-selection §3.9.9. One AC return in a 10 s window gives 5.76 VA [calculated, time-domain model]. | parts-selection §3.9.9 |
| SP site budget | Caleffi ZSR106, 20 VA for the whole panel. **(20 VA − panel load) / 5 ≤ 4.0 VA per thermostat** (open input, parts-selection Q-E18). The VA controls (§3.9.9) are **required** at SP. | Caleffi 01285/16 NA; #3 7632968885 |
| Low line | At 17.5 VAC with no mitigation, V_bus min is **12.5 V**, below the PF threshold (13.10–13.91 V). The low-line guarantee needs the firmware low-line policy or a hardware change (parts-selection §3.9.10, **Q-E13**). | parts-selection §3.9.10 |
| Self-heating at the tab | baseline 0.5–1.0 W board + panel/backlight 0.73 W worst at 300 cd/m² + S31 RGB stream ≈ 0.08 W [estimate] | power-arch §9; parts-selection §3.7, §3.9.4 |
| Body-detect | loop open → outputs off ≤ 3.05 ms | parts-selection §11.1 |

## 12. Open items

- **Q-M4 / Q-M8:** face size for the ruled panel (4" 101–109 mm; 4.3"
  ≈ 115–120 mm). The board outline follows.
- **Q-M5:** antenna-to-panel-frame distance. **Q-M6:** detect pins break
  first. **Q-M7:** PIR lens height.
- **Q-E10:** spring-pin length/stroke and break statement.
- **VA:** the limit is reopened pending transformer ratings (Q-E7
  superseded). **Q-E13:** low-line PF margin.
- **Firmware board revision ID:** use GPIO37 and GPIO43, the 2 spare
  pins. They give 4 codes, set by 10 kΩ resistors to 3.3 V or GND. GPIO37
  is the JTAG-source strap pin. It is ignored with the default eFuse (S31
  datasheet v0.6 Table 3-7), and a fixed resistor also meets the 'not
  high-Z' rule in §3.4 if the eFuse is ever burnt. hw-firmware to confirm. (D fallback: no spare GPIO, so use an I²C EEPROM or 165
  bits.)
