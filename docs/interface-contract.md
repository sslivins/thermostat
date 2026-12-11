# Interface contract v0.4-draft (board side)

v0.4-draft (issue #6, `docs/energy-buffer.md` v0.1, proposed): PIR is
EKMB1303111K (§6); UI store and the buffer heat sources (§6, §7); 3.0 VA cap,
single fault and branch rows (§11); new test points (§10); Q-B1 depth (§12).

v0.3.1 (parts-selection v0.5 §15): low-line row only (LOWPK 14.5 VAC ± 3 %, CHG_INH pull-up).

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

**v0.3 changes from v0.2** (review-1 fixes, parts-selection v0.4 §14):
- §4 body detect re-drawn non-inverting; fail-off budget ≤ 3.19 ms; no
  break-current credit.
- §5 exact FFC pin map with DCX (4-line init), LSBs tied low, 4.7 kΩ
  touch pull-ups; D delta updated.
- §7 a DNP 560 µF second footprint in the tall zone.
- §10 test points for LL_OK, LL_SHED, MODE, DET_A/DET_B.
- §11 VA envelope 6.87 VA; low-line shed and the revised guarantee.
- §12 board revision ID on ADS7953 CH12 (no spare GPIO).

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

- **Body-detect loop (v0.3, non-inverting).** Main board: V_SYS →
  10 kΩ → DET_A → plate loop → DET_B → 10 kΩ → node (330 kΩ to GND,
  100 pF, ESD clamp) → SN74LVC1G17 → BODY_OK = 1 when the body is on.
  BODY_OK is in the ARM clear term: an open loop clears ARM in hardware
  with no firmware in the path. Gates off ≤ 0.065 ms after the loop
  opens; load current zero ≤ **3.19 ms** (worst 33 VAC 50 Hz inductive
  decay), against the 5 ms target. Fail-off truth table: parts-selection
  §14.1. Firmware re-arms only after BODY_OK has been 1 for ≥ 1 s.
- **Make/break order.** The detect pins must break first (and make last).
  Mechanical guarantees this with pin length or plate relief (Q-M6).
- **Current broken on pull-off.** **No reduced-break-current credit** until
  the bench body-removal test (P-BODY) shows the detect pins break first
  and the load current is zero before a power pin breaks. Until then the
  pins are treated as breaking up to 2.35 A at 33 VAC. A maker break
  statement is outstanding (Q-E10).

## 5. Panel interface (option E baseline)

| Item | Board side |
|---|---|
| Display | Newhaven 40-pin 0.5 mm FFC. Connector: **Molex 5051104091**, bottom contact, on the main-board front at the panel FFC exit. **RGB565 on the 24-bit bus MSBs, HV mode** (PCLK 25 MHz, HS, VS; DE pin 34 to GND via 10 kΩ) from the S31 through 33 Ω series arrays. Pin map below. Init is the panel's **4-line serial** (CSX, DCX, SCL, SDA; Newhaven p. 7), write-only. RESETX = PANEL_RST (GPIO24) ∧ WDO. |
| Touch | 6-pin 1.0 mm FFC, **Molex 522710679**. The FT5426G is on the **MCU I²C** (GPIO20/21, 0x38, **4.7 kΩ pull-ups** per Newhaven p. 4; 100 kHz guaranteed, 400 kHz only after a bench rise-time check), with TOUCH_RST on GPIO54 and TOUCH_INT on GPIO55. |
| Backlight | 6.1 V typ / 6.8 V max at 140 mA LED string, driven by a TPS61169 on VBUCK. Off at reset, when WDO asserts and while the low-line shed latch is set (BL_EN_out = BL_EN ∧ WDO ∧ SHED̅). |
| Second footprint | Crystalfontz CFAF480480A0-040TC (45-pin FPC; LED 15 V / 40 mA) |
| Fallback panel | Crystalfontz CFAF480272H0-043SC (40-pin FPC); connector and pinout per its datasheet at layout |
| Clearance | Front components under the panel ≤ **2.5 mm** (mechanical B5). The S31 module (3.2 mm) is outside the panel footprint [layout to confirm]. |

**Panel FFC pin map (TFT 40-pin; Newhaven rev "-" p. 4).**

| FFC pin | Signal | Board net / S31 GPIO |
|---|---|---|
| 1 / 2 | LED_K / LED_A | TPS61169 string |
| 3, 29, 36 | GND | GND |
| 4 | VDD 3.3 V | V_SYS |
| 5–7 | R0–R2 | GND |
| 8–12 | R3–R7 | GPIO 19, 35, 38, 39, 3 |
| 13–14 | G0–G1 | GND |
| 15–20 | G2–G7 | GPIO 13–18 |
| 21–23 | B0–B2 | GND |
| 24–28 | B3–B7 | GPIO 8–12 |
| 30 / 32 / 33 | PCLK / HS / VS | GPIO 40 / 44 / 45 |
| 31 | RESETX | PANEL_RST ∧ WDO |
| 34 | DE | 10 kΩ to GND (HV mode) |
| 35 | NC | — |
| 37 / 38 | CSX / DCX | GPIO 25 / **GPIO 43** |
| 39 / 40 | SCL / SDA | SPI3 SCK GPIO4 / MOSI GPIO5 via 1 kΩ |

Touch FFC: 1 VDD, 2 GND, 3 SCL (GPIO21), 4 SDA (GPIO20), 5 INT (GPIO55),
6 RST (GPIO54). Pin 1 orientation and contact side are checked against
the Molex drawing at layout [unverified].

**Option D fallback delta (parts-selection §3.6, §4).** If the design
falls back to D, only these items change:
- **Module and display chip.** ESP32-S3-WROOM-1U-N16R2, 18 × 19.2 ×
  3.2 mm. A Bridgetek BT817Q-T (VQFN-64) and its 12 MHz crystal are added.
- **Display.** 24-bit RGB comes from the BT817.
- **Touch.** The FT5426G moves to the BT817 touch host.
- **Pins.** No spare GPIO; the board revision ID stays on ADS7953 CH12.
  D also needs a DCX line (BT817 GPIO or a freed pin; Q-E25).
- **Test pad.** FX-RST gains EVE_PD_N.

## 6. Tabs, sensors and thermal

| Tab (mechanical ref) | Position | Carries | Rule |
|---|---|---|---|
| Sensor tab B2 | 12 mm wide, x ±6, down to y −45.8; sensor centre (0, −41.55) | SHT45-AD1B-R2 | Isolation slots on both sides of the neck. No pours across the neck; minimum traces. **≥ 25 mm from every heat source** (sensor-to-heat, lead ruling). |
| Button tab B3 | 8 mm wide, centred at x −32, down to y −43.8 | SW1 **Alps SKRTLAE010**, side-actuated, actuator facing −y at the tab tip (second footprint Panasonic EVQP7C01P); ALS on the front face | Aligned with the Ø 2 mm underside pinhole |
| PIR tab B17 | 12 mm wide, centred at x +30, into the chin | Panasonic **EKMB1303111K** (v0.4-draft; was EKMC1603111, same TO-5 drawing) on the front face, lens axis +z. Wide-angle room coverage (12 m, 102° [unverified]); always on; occupancy sensor (#6) | Lens height ≈ 10.2 mm **[unverified]**; datasheet not retrieved |
| ALS B18 | front of the button tab, behind a Ø 3 mm chin window | TI OPT3001DNPR (VEML7700 second footprint, DNP) | outside the panel footprint |

Heat sources to keep ≥ 25 mm from the sensor: the S31 module,
LMR38020 + inductor, the four TPSI3050, R_S, the TPS61169 and the
TPS61094. (D fallback: also the BT817.) **v0.4-draft:** also the BQ25173
UI charger (≤ 0.40 W) and the throttle FET Q90 (≤ 0.21 W).

## 7. Height zones [mechanical B5/B7/B16]

| Zone | Limit | Parts |
|---|---|---|
| Front, under the panel (72 × 72 at (0, +0.5) for P35) | ≤ 2.5 mm | SMT only |
| Front, outside the panel | ≤ 3.2 mm | S31 module, 18.0 × 20.5 × 3.2 mm (right side, outside the panel footprint; 1.3 mm longer than the S3-1U) |
| Back, right tall zone x +27 … +47.3, y −19 … +25 | ≤ 13.5 mm | 15 F cell (laid flat, along y), C_bulk (Ø 10 × 20, laid flat), R_S; **DNP second footprint** for 560 µF Ø 12.5 × 25 (laid flat: 12.5 mm high, 25 mm + leads long; hw-mechanical to confirm the zone length) |
| Back, left tall zone | **removed** (antenna route B) | — |
| Back, UI store (v0.4-draft, #6) | Ø 18 × 42 mm laid flat + leads, 7.5 mm pitch (S5 Eaton HV1840-2R7606-R); second footprint 8 mm pitch for S4 (Ø 18 × 40) | Needs **≈ 18.5 mm** of height: **+5.5 mm** over the 13.5 mm tall zone, or a re-plan of the zone (Q-B1, mechanical/UX). Keep it ≥ 25 mm from the sensor and away from the BQ25173. |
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
| General | GND (several), V_SYS, 3.3 V, VREF, V_bus, AC_FAIL, STAT_LD, ADC_CS, VBUCK |
| FX-LL (new) | LL_OK (TLV7011 out), LL_SHED Q, BL_EN_out, Q_CELL gate, MODE, RUN_ON_AC, DET_A and DET_B (main-board side) |
| FX-BUF (v0.4-draft, #6) | V_BR, UI store +, R90 Kelvin pair, INA186 out, Q90 D/S link pad, BUF_LOW, U95 (charge enable) out |

**Grounding note:** logic ground is the bridge negative (bench-plan §3.3).
Every probe must be differential or isolated.

## 11. Electrical limits at the interface

| Item | Value | Source |
|---|---|---|
| Field voltage | 24 VAC nominal, ≤ 30 VAC + 10 % (33 VAC) | power-arch §2 |
| Current R/C | ≤ 2.35 A rms at the 2 A master corner | bench-plan FX-2A |
| Per output | ≤ 1 A rms, PF ≥ 0.35 | bench-plan FX-1A |
| Input VA | **The 4.5 VA limit is reopened** (Stefan, #3 7632669609) until the MI and SP transformer ratings are known. E's computed envelope (rated 140 mA backlight, 21 dBm TX, charging; estimates tagged): **6.87 VA steady**, 13.91 VA over a 200 ms return window, 7.07 VA over 10 s (330 µF). Not a bound until P1/P3 measure it. | parts-selection §14.6 |
| SP site budget | Caleffi ZSR106, 20 VA maximum transformer load. **(20 VA − panel load) / 5 ≤ 4.0 VA per thermostat** is an equal-allocation planning ceiling (open input, Q-E18). The VA controls are on by default at SP; **SP is not qualified** and no installation is implied. | Caleffi 01285/16 NA; #3 7632968885 |
| Low line | Hardware shed below V_bus 18.0 V (±5.8 % band): backlight off, charge paused, latched until firmware re-enables; reset default = shed. **Proposed (v0.5):** at 17.5 VAC (5 Ω source) no PF (+0.43 V to PF max 13.91 V), no LOWPK (+0.85 V, LOWPK retuned to 14.5 VAC ± 3 %), hence no AC_FAIL, at start-up, reset, abrupt or slow sag, with the screen dark. CHG_INH has a 10 kΩ pull-up (charging inhibited through reset/boot). Lead ruling 7634817587; power delta D11–D12. | parts-selection §14.4, §15 |
| Self-heating at the tab | baseline 0.5–1.0 W board + panel/backlight 0.73 W worst at 300 cd/m² + S31 RGB stream ≈ 0.08 W [estimate] | power-arch §9; parts-selection §3.7, §3.9.4 |
| **Line cap (v0.4-draft, #6, proposed)** | **≤ 3.0 VA steady state**, 17.5–33 VAC, enforced in hardware (total-current throttle, I_CAP 0.3439–0.3622 A). Boot/return exempt (11.92 VA / 200 ms, 3.36 VA / 10 s). **Single fault ≤ 5.1 VA** (TPS2553 backstop). Replaces the 6.87 VA envelope as the normal-operation figure once accepted. 2.0 VA is not achievable. | energy-buffer §3; power delta B1 |
| UI buffer (v0.4-draft) | Backlight runs from a separate 60 F store via V_BR; the shed stops charging only (Q-W5); AC fail turns the backlight off as before. At 17.5 VAC the UI is degraded (throttle foldback). | energy-buffer §2, §7 |
| Body-detect | loop open → gates off ≤ 0.065 ms; load current zero ≤ 3.19 ms | parts-selection §14.1 |

## 12. Open items

- **Q-M4 / Q-M8:** face size for the ruled panel (4" 101–109 mm; 4.3"
  ≈ 115–120 mm). The board outline follows.
- **Q-M5:** antenna-to-panel-frame distance. **Q-M6:** detect pins break
  first. **Q-M7:** PIR lens height.
- **Q-B1 (v0.4-draft):** +5.5 mm depth (or a zone re-plan) for the 60 F UI
  store; ADS7953 CH13 (store) and CH14 (throttle current) to be confirmed
  spare by hw-firmware (Q-B7).
- **Q-E10:** spring-pin length/stroke and break statement.
- **VA:** the limit is reopened pending transformer ratings (Q-E7
  superseded). Low line: hardware shed and revised guarantee (Q-E22).
- **Firmware board revision ID (v0.3):** a 0.1 % divider on ADS7953
  **CH12**; `board_rev = round(code × 8 / 4096)` gives 8 codes. GPIO43 is
  now DCX and GPIO37 is a reserved strap (NC). Same in D. hw-firmware to
  confirm.
- **Status bits (165 byte 1):** bit 0 WDT_RST, bit 1 ACF_SEEN, bit 2
  BODY_OK, bit 3 LL_SHED, bit 4 MODE; bits 5–7 spare.
