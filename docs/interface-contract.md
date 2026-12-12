# Interface contract v0.6-draft (board side)

v0.6-draft (combined-review rework, parts-selection v0.7 §17): 4.3" fallback
removed, Crystalfontz second footprint **unqualified**, slot **19.5 mm**
(§2, §5, §7); BL_EN_out = BL_EN ∧ WDO (§5); boot/strap states and FFC
orientation for flex-up (§5); PFB test points (§10); VA by 200 ms windows,
fuse/R_S, V_LL, cell-ready state (§11); S31 U.FL position and antenna
pull-back (§8). §11 values marked **[lead L1–L5]** wait for the lead
decisions in parts-selection §17.1.

v0.5-draft (fold-in of #6 into #3, parts-selection v0.6 §16, energy-buffer
v0.2): P40 outline (§2); module moved to the back top band, BT1 lower left,
UI store through a board slot (§7, §8); NHD LED-bar edge (§6); TP_VCELL
(§10); 60 Hz only, cap from 1 s, Q-B3 invariant, low-line charge inhibit
(§11); **ADS7953 CH0–CH15 map (§11a)**; open items (§12).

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
4.3" fallback panel is removed (lead #3 7637938767).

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
- **Main board outline (P40, v0.5-draft; mechanical-concept on
  `mech/g2a-concept`, #6 7636734101; hw-mechanical owns it):**
  **103.6 × 91.6 mm**, x ±51.8, y −39.8 … +51.8. Tabs extend below that
  edge (§6); sensor centre (0, −46.05).
- **Mounting holes (P40):** **4 × M2.5** at **(±44.3, +36.0)** and
  **(±44.3, −35.0)**. Keep copper and parts out of a **Ø 8 mm ring**
  around each hole on both sides; the hole is non-plated and isolated.
- **UI store slot (P40, v0.6-draft):** a routed board slot **19.5 mm wide**
  (lead ruling), **x +28.25 … +47.75, y −30 … +16** for the 60 F can (§7);
  hw-mechanical sets the final edges. Eaton length tolerance still
  unverified → lower-right boss moves to ≈ (+24, −35) (lead option 2).
- **Superseded (P35):** 94.6 × 82.6 mm, holes (±39.8, +31.5/−30.5), Ø 6 ring.
- **Panel/face size conflict (Q-M4):** the recommended 4" panel
  (77.86 × 81.84 mm outline) does not fit the P35 72 × 72 mm pocket and
  needs a P40-class face of 101–109 mm. The board follows whatever outline hw-mechanical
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
| Backlight | 6.1 V typ / 6.8 V max at 140 mA LED string, driven by a TPS61169 on VBUCK. Off at reset and when WDO asserts: **BL_EN_out = BL_EN ∧ WDO** (v0.6-draft; the SHED term is dropped, Q-W5: the shed removes the line branch and the backlight runs from the UI store until BUF_LOW). Single truth table: parts-selection §17.8. |
| Second footprint | Crystalfontz CFAF480480A0-040TC (45-pin FPC; LED 15 V / 40 mA). **Unqualified** until its pin map, init, LED drive (15 V string vs the TPS61169 range) and outline are completed; not a drop-in. |
| Orientation (v0.6-draft) | **Flex-up (rotated 180°)** baseline. Both FFCs leave the panel at its top edge and fold to J3/J4 on the top band. Preferred rotation: ST7701 MADCTL (36h) ML = 1 + SDIR (C7h) SS = 1 [ST7701S V1.4; ST7701SN equivalence unverified]; fallback LVGL rotation. Touch mapped in firmware x′ = 479 − x, y′ = 479 − y. Pin 1/contact side at layout from the Molex drawings. |
| Boot/strap states (v0.6-draft) | GPIO36 10 kΩ up (VDD_SPI 3.3 V), GPIO60/61 10 kΩ up (SPI boot), GPIO37 reserved NC; no safety line on a strap. Through reset: RESETX low (WDO), BL_EN pull-down (backlight off), SHED preset, CHG_INH pull-up (inhibit), REQ_* pull-downs (outputs off). |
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
| PIR tab B17 | 12 mm wide, centred at x +30, into the chin | Panasonic **EKMB1303111K** (v0.4-draft; was EKMC1603111, same TO-5 drawing) on the front face, lens axis +z. Wide-angle room coverage (12 m, 102° [unverified]); always on; occupancy sensor (#6) | Lens height ≈ 10.2 mm **[unverified]**. Panasonic model page (2026-12-11) confirms WL series, 12 m, 6 µA, white lens; the datasheet PDF did not download, so the 102° × 92° angle is still unverified |
| ALS B18 | front of the button tab, behind a Ø 3 mm chin window | TI OPT3001DNPR (VEML7700 second footprint, DNP) | outside the panel footprint |

Heat sources to keep ≥ 25 mm from the sensor: the S31 module,
LMR38020 + inductor, the four TPSI3050, R_S, the TPS61169 and the
TPS61094. (D fallback: also the BT817.) **v0.4-draft:** also the BQ25173
UI charger (≤ 0.40 W) and the throttle FET Q90 (≤ 0.21 W).

**v0.5-draft placement rule (#6 (a)):** heat sources sit at **x ≤ +9 or
y ≥ +36** (mechanical). Proposed [estimate, closed at layout]:
- S31 module on the **back top band**, x −20 … +0.5, y +33.8 … +51.8.
- LMR38020 + L1 on the back top band, x +10 … +25, y +38 … +50.
- TPS61094 + L2, throttle (U90–U92, Q90, R90), BQ25173 / TPS61021A / L90
  and TPS61169 on the front under the panel (≤ 2.5 mm), x ≤ +9, y ≥ −21.
- TPSI3050 ×4 (SOIC-8 wide, 2.65 mm) and R_S on the back.

**Panel LED bar (#6 (d)): unverified.** The NHD drawing (rev "-",
09/03/2025) does not show the LED bar. The FPC (40-pin, 0.5 mm, 30 mm
tail) exits the ledge edge and carries LED_A/K on pins 1–2, so the bar is
most likely on the FPC edge (top as mounted, which matches mechanical's
20 mm keep-out). The LED bar dissipates ≤ 0.95 W at 140 mA. To confirm in
writing from Newhaven, or by an IR image at TH2.

## 7. Height zones [mechanical B5/B7/B16]

| Zone | Limit | Parts |
|---|---|---|
| Front, under the panel (72 × 72 at (0, +0.5) for P35) | ≤ 2.5 mm | SMT only |
| Front, outside the panel | ≤ 3.2 mm | SMT only. **The S31 module does not fit here at P40** (the side strips are ≈ 11 mm wide; the module is 18 mm); it moves to the back (v0.5-draft). |
| Back, terminal-board region x ±26, y +1 … +31 | no parts | — |
| Back, wire bay x ±18, y −19 … +1 | ≤ 1.5 mm, flat only | SMT passives only |
| Back, top band y +33.8 … +51.8 (v0.5-draft) | ≤ 13.5 mm; ≤ 10.5 mm within Ø 9 of the box screw heads at (0, ±41.65) | **S31-WROOM-1U module** at x −20 … +0.5; LMR38020 + L1 |
| Back, right x +27 … +51.8, y +16 … +32 (v0.5-draft) | ≤ 13.5 mm | C_bulk Ø 10 × 20 laid flat along x; **DNP second footprint** for 560 µF Ø 12.5 × 25 laid flat (hw-mechanical to confirm the length) |
| **UI store slot 19.5 mm wide, x +28.25 … +47.75, y −30 … +16 (v0.6-draft)** | can through the board into the plate pocket (2.0 mm) | **S5 Eaton HV1840-2R7606-R** Ø 18 × 42, leads at the +y end, 7.5 mm pitch; second footprint 8 mm pitch for S4 (Ø 18 × 40). Retention: RTV staking to the slot edges + body-side cradle ribs; formed leads; the leads do not carry the can (#6 (e)). **Eaton tolerances unverified (Q-B10) → boss option 2.** |
| **Back, lower left x −50 … −20, y −20 … −7.5 (v0.5-draft)** | z 5.1 … 17.6 (12.5 mm) | **BT1** Kyocera AVX SCCT30B156SRB Ø 12.5 × 30 laid flat, staked; 1 mm plate pocket + rib against the wire bay (lead); **thermal keep-out: ≥ 10 mm from the LMR38020/L1, TPS61094/L2 and BQ25173**, outside the 20 mm sensor keep-out; design target ≤ 45 °C local at 25 °C room [E], logged in TH2 |
| Back, contact zone B9 | per §4 | J2 |
| Back, elsewhere | ≤ 13.5 mm (P40) | SMT, TPSI3050; **R_S Vishay AC05-CS Ø 10 × 17 mm axial** (v0.6-draft; was AC03 Ø 6 × 13), laid flat, ≥ 2 mm air gap to other parts (hot under fault); **F1 Schurter FST 5 × 20 mm** in PCB clips (≈ 22 × 6 × 8 mm [E], clip MPN at layout) |
| Back, antenna pull-back (v0.6-draft) | no copper, all layers, x < −35.4 over y 0 … +45 | — |

## 8. Radio

- **Module:** ESP32-S31-WROOM-1U-N16R16V (U.FL, "first generation"
  connector; U.FL / MHF I compatible). 18.0 × 20.5 × **3.2 ± 0.15 mm**;
  U.FL at the top-right corner, ≈ 2.49 mm in from the right edge and
  ≈ 2.4 mm down from the top edge (datasheet v0.5 preliminary, Fig.
  10-2/10-3); mated plug height not given (≈ 2.5 mm for U.FL [E]). **v0.5-draft:** it sits on the
  **back top band, x −20 … +0.5, y +33.8 … +51.8** (it does not fit on the
  front strips at P40). The U.FL faces −x, towards the flex. The S31 is 2.4 GHz only; Wi-Fi 6,
  BLE 5.4 and 802.15.4 share one RF path.
- **Antenna:** Taoglas FXP73.07.0100A flex on the left **wall face
  (x ≈ −52)** (lead ruling #6 7637913802), **y +10 … +40**, on a 100 mm
  U.FL cable. Alternate: Molex
  1461530050.
- **Copper pull-back (v0.6-draft):** no main-board copper at **x < −35.4
  over y 0 … +45, all layers** (lead ruling). The top-left board boss is a
  **plastic heat-stake or snap**: a metal screw counts inside the RF
  keep-out.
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
| FX-PFB (v0.6-draft) | **TP_PFB** (TLV7011 out), **TP_PFBQ** (LVC1G123 Q̅), PFB sense node (1/16), one-shot R_T/C_T node, HOLD_TRIP start (diode-OR) |
| FX-LL (v0.5-draft) | **TP_VCELL** (cell + at the divider top, ahead of Q_CELL), V_CELL divider tap (ADS7953 CH10), CHG_INH |

**Grounding note:** logic ground is the bridge negative (bench-plan §3.3).
Every probe must be differential or isolated.

## 11. Electrical limits at the interface

| Item | Value | Source |
|---|---|---|
| Field voltage | 24 VAC nominal, ≤ 30 VAC + 10 % (33 VAC); minimum supported 17.5 VAC | power-arch §2 |
| **Line frequency (v0.5-draft)** | **60 Hz only. 50 Hz is unsupported** (not tested or claimed). Both sites are 60 Hz. | lead ruling #3 7636665849 (5) |
| Current R/C | ≤ 2.35 A rms at the 2 A master corner | bench-plan FX-2A |
| Per output | ≤ 1 A rms, PF ≥ 0.35 | bench-plan FX-1A |
| Input VA | **Superseded for normal operation by the line cap below.** Historical: **the 4.5 VA limit is reopened** (Stefan, #3 7632669609) until the MI and SP transformer ratings are known. E's computed envelope (rated 140 mA backlight, 21 dBm TX, charging; estimates tagged): **6.87 VA steady**, 13.91 VA over a 200 ms return window, 7.07 VA over 10 s (330 µF). Not a bound until P1/P3 measure it. | parts-selection §14.6 |
| SP site budget | Caleffi ZSR106, 20 VA maximum transformer load. **(20 VA − panel load) / 5 ≤ 4.0 VA per thermostat** is an equal-allocation planning ceiling (open input, Q-E18). The VA controls are on by default at SP; **SP is not qualified** and no installation is implied. | Caleffi 01285/16 NA; #3 7632968885 |
| Low line | **v0.6-draft [lead L4/L5]: V_LL 16.5 V, band 16.33–16.62 V** with F-a (18.0 V fails Q-B4 with the cell recharging; parts-selection §17.5). P1(g) bus valley ≥ 14.31 V: worst +0.23 V (sag) / +0.30 V (5 % TX) at set point 1.232 W; +0.07 / +0.13 V at 1.30 W. v0.5 text follows. Hardware shed below V_bus 18.0 V, **computed band 17.82–18.13 V** (v0.5-draft; was a ±5.8 % allocation): UI branch off (U90) and charging paused; **the backlight stays on the UI store until BUF_LOW** (Q-W5/Q-B3, BL_EN_out has no SHED term); latched until firmware re-enables; reset default = shed. **Proposed (v0.5):** at 17.5 VAC (5 Ω source) no PF (+0.43 V to PF max 13.91 V), no LOWPK (+0.85 V, LOWPK retuned to 14.5 VAC ± 3 %), hence no AC_FAIL, at start-up, reset, abrupt or slow sag, with the screen dark. CHG_INH has a 10 kΩ pull-up (charging inhibited through reset/boot). Lead ruling 7634817587; power delta D11–D12. | parts-selection §14.4, §15 |
| Self-heating at the tab | baseline 0.5–1.0 W board + panel/backlight 0.73 W worst at 300 cd/m² + S31 RGB stream ≈ 0.08 W [estimate] | power-arch §9; parts-selection §3.7, §3.9.4 |
| **Line cap (v0.6-draft) [lead L1–L3]** | Reference: **true RMS VA at the R/C terminals over every sliding 200 ms window from 1 s** (lead #3 7637938767). **3.0 VA is not attainable** with 5 % TX and continuous RX at 33 VAC. Attainable: **3.09 VA** at set point 1.232 W, **3.22 VA** at 1.30 W (design point A passes at EOL only at 1.30 W). Single fault **5.003 VA ≤ 5.1**. AC return: from 1 s after return 2.15 VA (proposed exemption L3). Firmware **FW-TX1**: TX ≤ 5 % in every 200 ms window; U90 enable not within ±5 ms of TX; non-urgent TX deferred in degraded mode. parts-selection §17.2. v0.5 text follows: **≤ 3.0 VA steady in every operating state, boot included, from 1 s after power-up; no rms window.** 17.5–33 VAC, 60 Hz, enforced in hardware (total-current throttle, set point 1.232 W with a 5 % TX reserve, I_CAP **0.3332–0.3510 A**, TPS2553 RILIM 76.8 kΩ). Cold start, window 1–11 s: **2.55–2.92 VA**. The first second (bulk inrush) reaches 6.89 VA at 33 VAC and is excluded by the ruling. **Single fault 4.60–4.90 VA (≤ 5.1 VA bound).** Firmware limit: **TX airtime ≤ 5 % at 21 dBm in any window ≥ 200 ms**. 2.5 VA is the feasible floor; 2.0 VA is infeasible (Q-B6). | parts-selection §16.4; foldin.out §1; energy-buffer §3 |
| UI buffer (v0.5-draft; **Q-B4 superseded by parts-selection §17.5**: ≥ 71 cd/m² [E] at 17.5 VAC, store empty, cell recharging, with V_LL 16.5 and TX deferral) | Backlight runs from a separate 60 F store via V_BR; the shed stops charging only (Q-W5); the branch and boost are gated by AC presence, so AC fail turns the backlight off as before. At 17.5 VAC the UI folds back. **Minimum UI at steady 17.5 VAC, buffer depleted (Q-B4):** carried with the hold-up cell ready (+0.177 W at 5.0 Ω, +0.137 W at 5.7 Ω); **gap ≤ 0.04 W while the cell is recharging below ready** at the 5.7 Ω corner (or 5.0 Ω with TX at the 5 % limit). In that interval firmware caps the LED at ≤ 0.78 × L_min (≤ 0.56 × with TX at 5 %), because the TPS61169 would otherwise pull V_BR to UVLO. Open to lead/UX. | parts-selection §16.4; energy-buffer §7 |
| **Store isolation invariant (Q-B3)** | **The UI store never feeds the main supply (VBUCK / REST) or the hold-up cell, and the hold-up cell never feeds the UI (V_BR, backlight).** Enforced by topology (parts-selection §17.8 trace): the store C90 connects only to the BQ25173 (charge from V_BR) and the TPS61021A (boost to V_BR). **Q90 + Q90B back-to-back** block V_BR → VBUCK in both directions when off (TPS2553 reverse blocking is not relied on); V_BR max 3.106 V < VBUCK min 3.391 V. On AC fail RUN_ON_AC turns off both U90 and the boost. The hold-up cell sits behind the TPS61094, whose output is V_SYS only, and V_BR is fed only through U90. Schematic review must confirm there is no path in either direction. | lead ruling #6 7636666456 |
| **Low-line charge inhibit (v0.5-draft, #6 (f))** | Firmware on ADS7953 CH1 (V_bus), valley = min over each 100 ms. **Enter CHG_INH below 20.0 V for 1 s; exit above 21.0 V for 10 s**; released while the cell state is **NOT_READY** (v0.6-draft; not the raw 2.39 V comparison, parts-selection §17.9). Equivalent line: enter 18.15–18.83 VAC / exit 18.79–19.46 VAC at the cap (0.5–5.0 Ω). Hardware shed V_LL band **17.82–18.13 V** (TLV7011, computed) sits below it. | parts-selection §16.3, §16.5 |
| **Cell ready (v0.6-draft)** | V_CELL (CH10) state machine: NOT_READY at boot and on an invalid/stale sample; READY after ≥ 2.39 V for 3 samples (100 ms); NOT_READY on < 2.30 V. **New outputs only in READY**; existing outputs kept down to 2.2725 V. ±20 mV error + ≤ 12.5 mV charge-ESR rise < 90 mV hysteresis. BT1 acceptance: C_eff ≥ 7.6 F, R_path ≤ 0.25 Ω at 0 °C after aging. | parts-selection §16.5; power-arch §3.4 |
| Body-detect | loop open → gates off ≤ 0.065 ms; load current zero ≤ 3.19 ms. **Ordering (v0.6-draft):** last detect-pin break leads the first power-pin break by ≥ 3.25 ms at the fastest removal; no break rating credited | parts-selection §14.1, §17.11 |
| **Fault protection (v0.6-draft) [lead L4]** | PTC1 removed from the series path (0 Ω link). **F1 Schurter FST T 0.25 A (0034.3111)**, **R_S Vishay AC05-CS 8.2 Ω**, bridge MBRS2H100. Bolted short at 17.5 VAC opens ≤ 10 s (0.902 A, 3.61 In); every partial-fault band inside a Vishay rating | parts-selection §17.4 |
| **PF backup (v0.6-draft)** | PFB: terminal peak < 8.4–9.8 V for > t_w 30–55 ms → HOLD_TRIP start, independent of ACS and C_bulk. **Backup bound 1.666 s** (was 2.603 s). Burden 1.03 mA rms. Ghost coupling ≤ 18.1 nF at 33 VAC | parts-selection §17.3 |

## 11a. ADS7953 channel map (v0.5-draft, #6 (g))

U9 ADS7953 (16 ch, 12 bit, REFP = 2.5 V REF3125). CH0–CH9 follow the
order in power-architecture §9. hw-firmware owns the scan order.

| CH | Net | Source / scaling | Notes |
|---|---|---|---|
| 0 | V_AC | AC sense, divider | power-arch §9 |
| 1 | V_bus | bus divider (Q-E2 rescaled) | CHG_INH valley input |
| 2 | V_SUP | TPS61094 SUP pin | after Q_CELL; does not see the cell when Q_CELL is open |
| 3 | CELL_NTC | hold-up cell NTC | |
| 4 | TS_R | terminal sense string, R | |
| 5 | TS_C | terminal sense string, C | |
| 6 | TS_W1 | terminal sense string, W1 | |
| 7 | TS_Y1 | terminal sense string, Y1 | |
| 8 | TS_G | terminal sense string, G | |
| 9 | TS_RHSW | terminal sense, RH switch | |
| **10** | **V_CELL (new)** | cell + ahead of Q_CELL, 249 k / 750 k 0.1 %, 100 nF | cell-ready rule; TP_VCELL |
| 11 | **spare** | — | reserved for v2 by power-arch §8 |
| 12 | BOARD_ID | 0.1 % divider, 8 codes | §12 |
| 13 | V_STORE | UI store voltage divider | UI buffer level (#6) |
| 14 | I_VBUCK | INA186 output (throttle current) | cap monitor (#6) |
| 15 | **spare** | — | reserved for v2 by power-arch §8 |

**Spares: exactly 2 (CH11, CH15).** That meets the "≥ 2 truly spare"
requirement with no margin, and both are already reserved for v2 in
power-arch §8, so a v2 that uses them leaves zero. Reported per (g).

## 12. Open items

- **Q-M4 / Q-M8:** face size for the ruled panel (4" 101–109 mm). The
  board outline follows.
- **Q-M5:** antenna-to-panel-frame distance. **Q-M6:** detect pins break
  first. **Q-M7:** PIR lens height.
- **Q-B1 (closed by the slot baseline):** the 60 F store goes through the
  board slot at the current depth; +5 mm depth is the fallback. CH13/CH14
  are assigned in §11a (hw-firmware to confirm, Q-B7).
- **Q-B10:** Eaton HV1840 drawing and tolerances still not retrieved.
  Slot ruled 19.5 mm; lower-right boss to ≈ (+24, −35) (lead option 2).
- **Q-B11 (new):** NHD LED-bar edge unverified (§6).
- **Q-B12 (new):** S31 module on the back top band (§7–§8); hw-mechanical
  to confirm the box screw-head clearance and the U.FL route to the flex
  at y +10 … +40.
- **Lead L1–L5** (parts-selection §17.1): VA attainable figure and set
  point, AC-return exemption, fuse option, V_LL 16.5 and TX deferral.
- **PIR:** EKMB1303111K detection angle unverified (datasheet PDF not
  retrieved).
- **Q-E10:** spring-pin length/stroke and break statement.
- **VA:** the limit is reopened pending transformer ratings (Q-E7
  superseded). Low line: hardware shed and revised guarantee (Q-E22).
- **Firmware board revision ID (v0.3):** a 0.1 % divider on ADS7953
  **CH12**; `board_rev = round(code × 8 / 4096)` gives 8 codes. GPIO43 is
  now DCX and GPIO37 is a reserved strap (NC). Same in D. hw-firmware to
  confirm.
- **Status bits (165 byte 1):** bit 0 WDT_RST, bit 1 ACF_SEEN, bit 2
  BODY_OK, bit 3 LL_SHED, bit 4 MODE; bits 5–7 spare.
