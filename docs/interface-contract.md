# Interface contract v0.7-draft (board side)

v0.7-draft (delta round 2, parts-selection v0.8 §18): **§11 is now the
single operative baseline (L1–L5 + first-second envelope; parts-selection
§18.1)**; all superseded 18.0 / 20.0 / 21.0 V, 5.40 VA and 3.09/3.22 VA
limit text removed. Outline, datum, holes and slot per mechanical concept
v1.2 §9.1 F1–F13 (§2); J3/J4 under the panel at (0, +23 ± 3) (§5);
LMR38020 + L1 to the front under the panel, R_S in the back top band
(§6, §7); PFB uses Q, RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK (§10, §11); R_S
thermal replica + crowbar (§10, §11); cell thresholds on true OCV
(§11, §11a); **L5 ruled (a) + (d)**: degraded session, urgent-TX caps,
V_RES reserve, re-arm (§11, CH13 in §11a, H-L5a/H-L5b); **Gate 2b holds (§12a)**.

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
owns the enclosure side (issue #4, `docs/mechanical-concept.md` v1.2 on
`mech/g2a-concept` @ 5facc26, and `mechanical/`). Nothing here is agreed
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
- **Main board outline (v0.7-draft; mechanical concept v1.2 §9.1 F1,
  `mech/g2a-concept` @ 5facc26; hw-mechanical owns it):**
  **103.6 × 91.6 mm**, x ±51.8, y −39.8 … +51.8, plus the tabs below that
  edge (§6); sensor centre (0, −46.05).
- **Fabrication datum (F1):** board lower-left corner. X_fab = x + 51.8,
  Y_fab = y + 39.8. Placement files use this origin.
- **Mounting holes (F2):** **M2.5, Ø 2.7 mm** at **(±44.3, +36.0)** and
  **(±44.3, −35.0)**, keep-out **Ø 8 mm** on both sides, non-plated and
  isolated. The **top-left position (−44.3, +36.0) is an NPTH with no
  copper**, for a plastic pin plus edge snap: a metal screw would sit in
  the RF keep-out (§8). Fallback lower-right boss at **(+24, −35)** only
  if the Eaton length exceeds 44.0 mm (O17).
- **UI store slot (F1/F7):** routed slot **19.5 mm wide, x +28.25 …
  +47.75, y −31 … +15**. Can body y −28 … +14, leads at y ≈ +17,
  z 3 … 21 (§7).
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
| Backlight | 6.1 V typ / 6.8 V max at 140 mA LED string, driven by a TPS61169 on VBUCK. Off at reset and when WDO asserts: **BL_EN_out = BL_EN ∧ WDO** (v0.6-draft; the SHED term is dropped, Q-W5: the shed removes the line branch and the backlight runs from the UI store until BUF_LOW). Single truth table: parts-selection §17.8 as corrected by §18.4 (no-WDO reset keeps ARM; charger/boost overlap by thermal bound). |
| Second footprint | Crystalfontz CFAF480480A0-040TC (45-pin FPC; LED 15 V / 40 mA). **Unqualified** until its pin map, init, LED drive (15 V string vs the TPS61169 range) and outline are completed; not a drop-in. |
| Orientation (v0.7-draft) | **Flex-up (rotated 180°)** baseline. Both FFCs leave the panel at its top edge and fold back to **J3 at ≈ (0, +23 ± 3) on the front under the panel, J4 beside it** (concept F3; was the top band). Preferred rotation: ST7701 MADCTL (36h) ML = 1 + SDIR (C7h) SS = 1 [ST7701S V1.4; ST7701SN equivalence unverified]; fallback LVGL rotation. Touch mapped in firmware x′ = 479 − x, y′ = 479 − y. Pin 1/contact side at layout from the Molex drawings. |
| Boot/strap states (v0.6-draft) | GPIO36 10 kΩ up (VDD_SPI 3.3 V), GPIO60/61 10 kΩ up (SPI boot), GPIO37 reserved NC; no safety line on a strap. Through reset: RESETX low (WDO), BL_EN pull-down (backlight off), SHED preset, CHG_INH pull-up (inhibit), REQ_* pull-downs (outputs off). |
| Clearance (v0.7-draft) | Front components under the panel (77.86 × 81.84 at (0, +3.38)) ≤ **3.85 mm** (concept F3); **no front parts at x ±13, y +42 … +48**. Front outside the panel ≤ 8 mm (F4). The S31 module is on the back (§7). |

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
- S31 module on the **back top band**, x −20 … +0.5, y +33.8 … +51.8
  (F10).
- **v0.7-draft: LMR38020 + L1 on the front under the panel, x +13 … +28,
  y +35 … +43, ≤ 3.85 mm**, and outside x ±13 / y +42 … +48 (x ≥ +14 or
  y ≤ +42). Loss ~0.2–0.23 W steady [E] (+10 K), 0.63 W transient
  (+27 K). It sits over R_S on the back; T_J ≈ 72 °C at the R_S bounded
  1.4 W case [E] (parts-selection §18.9).
- **v0.7-draft: R_S on the back top band, x +6 … +23, y +38 … +48**,
  standoff 1.5 mm (z 6.1 … 16.1), pads ≈ x +2 / +27, ≥ 3 mm air to
  plastic (F11). Rise [E]: 0.22 W normal +7 K; 0.66 W in-scope fault
  +21 K; 1.4 W bounded by the crowbar +45 K.
- **F1** back, x −33.5 … −26.5, y +4 … +30, ≤ 11.5 mm (F12).
- TPS61094 + L2, throttle (U90–U92, Q90/Q90B, R90), BQ25173 / TPS61021A
  / L90 and TPS61169 on the front under the panel (≤ 3.85 mm), and every
  heat source at **y ≥ −21.05 and (x ≤ +9 or y ≥ +34)** (F8).
- No heat source in x −51.8 … −10, y −30 … +2.5 (BT1 zone, F6).
- TPSI3050 ×4 (SOIC-8 wide, 2.65 mm) on the back.

**Panel LED bar (#6 (d)): unverified.** The NHD drawing (rev "-",
09/03/2025) does not show the LED bar. The FPC (40-pin, 0.5 mm, 30 mm
tail) exits the ledge edge and carries LED_A/K on pins 1–2, so the bar is
most likely on the FPC edge (top as mounted, which matches mechanical's
20 mm keep-out). The LED bar dissipates ≤ 0.95 W at 140 mA. To confirm in
writing from Newhaven, or by an IR image at TH2.

## 7. Height zones (v0.7-draft; mechanical concept v1.2 §9.1 F3–F13)

z stack (F13): board back face z 17.6, front face 19.2, panel back 24.05,
panel front 28.2, total depth 29.4 mm.

| Zone | Limit | Parts |
|---|---|---|
| Front, under the panel (77.86 × 81.84 at (0, +3.38)) (F3) | ≤ **3.85 mm**; **no front parts x ±13, y +42 … +48** | SMT only: J3/J4 at (0, +23 ± 3), LMR38020 + L1 (x +13 … +28, y +35 … +43), TPS61094 + L2, throttle, BQ25173 / TPS61021A / L90, TPS61169 |
| Front, outside the panel (F4) | ≤ 8 mm | SMT only |
| Back, general (F5) | ≤ 13.5 mm; **≤ 10.5 mm within Ø 9 of the box screws (0, ±41.65) and the anchors (±38, −37)** | SMT, TPSI3050 |
| Back, terminal-board region x ±26, y +1 … +31 | no parts | — |
| Back, wire bay x ±18, y −19 … +1 | ≤ 1.5 mm, flat only | SMT passives only |
| Back, top band: S31 (F10) | x −20 … +0.5, y +33.8 … +51.8 | **S31-WROOM-1U**, U.FL at ≈ (−17.6, +49.3); coax zone x −35.4 … −21, y +34 … +51.5, ≤ 5 mm |
| Back, top band: R_S (F11) | x +6 … +23, y +38 … +48; standoff 1.5 mm (z 6.1 … 16.1) | **R_S Vishay AC05-CS Ø 10 × 17 axial**, pads ≈ x +2 / +27, ≥ 3 mm air to plastic and other parts |
| Back, F1 (F12) | x −33.5 … −26.5, y +4 … +30, ≤ 11.5 mm | **F1 Schurter FST 5 × 20** in PCB clips (clip MPN at layout; clips vs pigtail is O19) |
| Back, right x +27 … +51.8, y +16 … +32 | ≤ 13.5 mm | C_bulk Ø 10 × 20 laid flat along x; **DNP second footprint** 560 µF Ø 12.5 × 25 |
| **UI store slot 19.5 mm, x +28.25 … +47.75, y −31 … +15 (F7)** | can through the board into the plate pocket; body y −28 … +14, leads y ≈ +17, z 3 … 21 | **Eaton HV1840-2R7606-R** Ø 18 × 42, 7.5 mm lead pitch; second footprint 8 mm pitch (S4). Retention: RTV staking to the slot edges + body-side cradle ribs; formed leads carry no load. Length tolerance: hold O17 |
| **Back, lower left: BT1 (F6)** | x −50 … −20, y −20 … −7.5, z 5.1 … 17.6 | **BT1** Kyocera AVX SCCT30B156SRB Ø 12.5 × 30 laid flat, staked. **No heat source in x −51.8 … −10, y −30 … +2.5.** Target ≤ 45 °C local at 25 °C room [E], TH2 |
| Back, contact zone B9 | per §4 | J2 |
| Antenna pull-back (F9) | **no copper, all layers, x < −35.4 over y 0 … +45**; no metal within 17.5 mm of the flex | — |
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
  (x ≈ −52)** (lead ruling #6 7637913802), **y +11 … +40** (F9), on a
  100 mm U.FL cable; dimensions to confirm from the Taoglas drawing (O21).
  U.FL at ≈ (−17.6, +49.3), coax in x −35.4 … −21, y +34 … +51.5, ≤ 5 mm
  (F10); mirror and mated height O22. Alternate: Molex
  1461530050.
- **Copper pull-back (v0.6-draft):** no main-board copper at **x < −35.4
  over y 0 … +45, all layers** (lead ruling); no metal within 17.5 mm
  of the flex (F9). The top-left hole is an **NPTH with no copper, for a
  plastic pin and edge snap**: a metal screw counts inside the RF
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
| FX-PFB (v0.7-draft) | **TP_PFB** (TLV7011 out), **TP_PFBQ** (LVC1G123 **Q = PFB_OK**), ¬PFB_OK (U99 out), RUN_ON_AC (AND3 out), PFB sense node (1/16), one-shot R_T/C_T node, HOLD_TRIP start (diode-OR) |
| FX-RS (v0.7-draft, new) | R_S Kelvin pair (both ends, AC side), replica filter output (filtered R_S power), trip comparator output, latch Q, SCR gate (Q95), aux gate supply, C_bulk + / − at the SCR, F1 both ends; a gate-disable link for P-FUSE/P-RS |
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
| **Low line (operative, L4)** | **V_LL 16.5 V, band 16.33–16.62 V** (TLV7011, F-a). Below the band: hardware SHED (UI branch U90 off, Q_CELL charging inhibited), latched until firmware re-enables; reset default = shed. **The backlight stays on the UI store until BUF_LOW** (BL_EN_out has no SHED term). P1(g): bus valley ≥ PF max + 0.4 V in every legal state; margin at 1.30 W **+0.07 V** (sag) / +0.13 V (5 % TX). Bench P1 at 17.5 VAC is a release gate; below +0.4 V measured, the set point drops to 1.232 W (L1-C). No PF, LOWPK or AC_FAIL at steady 17.5 VAC. CHG_INH has a 10 kΩ pull-up (inhibited through reset/boot) | parts-selection §18.1, §17.5 |
| Self-heating at the tab | baseline 0.5–1.0 W board + panel/backlight 0.73 W worst at 300 cd/m² + S31 RGB stream ≈ 0.08 W [estimate] | power-arch §9; parts-selection §3.7, §3.9.4 |
| **Line cap (operative, L1–L3)** | True RMS VA at the R/C terminals, V_t,rms × I_rms over the same sliding 200 ms window, 17.5–33 VAC, 60 Hz. **From 1 s after power-up and from 1 s after AC return: ≤ 3.25 VA** in every window (modelled 3.176 VA worst, 33 VAC, 5 % TX, continuous RX). **First second after power-up or return: ≤ 16 VA** in any 200 ms window (modelled 15.84 VA, cold start at 33 VAC; ≥ 300 ms dropouts ≤ 14.23), once per return event. **In-scope UI cap/branch single fault: ≤ 5.1 VA from 1 s (4.996), ≤ 17 VA in the first second (16.65).** Set point **1.30 W** (L1; only contingency 1.232 W, design point A then 265 s). Hardware throttle on VBUCK, TPS2553 RILIM 76.8 kΩ. Firmware **FW-TX1**: TX airtime ≤ 5 % in every 200 ms window; U90 enable not within ±5 ms of TX. 3.0 VA is not attainable. Pass/fail in P-CAP4 / P-CAP3 | parts-selection §18.1, §18.10; firstsec.out |
| **Degraded UI (operative, L5; ruled (a) + (d))** | **Session:** screen awake and CH13 V_STORE ≤ **V_RES 1.06 V** (measured); ends when the screen sleeps (one level per session). **Backlight fixed at 45 cd/m²** (11.8 mA, `BL_DEG_MA`), **no blanking during urgent TX**; alerts and HA reports are never deferred. **CHG_INH held for the whole session** (overrides the NOT_READY release while awake; Q-W8 grows by the degraded-awake time). **Urgent-TX caps:** `TX_URGENT_MAX_DBM_WIFI` 17 (HT20 only, 802.11b off), `TX_URGENT_MAX_DBM_154` 17, `TX_URGENT_MAX_DBM_BLE` 16; fallback 16 dBm all radios if the IDF APIs are missing (H-L5a). FW-TX1 unchanged. **Reserve:** ≥ 0.779 J above the 1.02 V cut-off (6.4 sheds of 1 s). **Re-arm (FW-L5-REARM):** LL_OK high 100 ms, then BL_EN low ≤ 20 µs and high, within 150 ms (≤ 293 ms per shed). P-QB4 with the real F1 is a release blocker | parts-selection §18.1, §18.7; round2 §6 |
| **Store isolation invariant (Q-B3)** | **The UI store never feeds the main supply (VBUCK / REST) or the hold-up cell, and the hold-up cell never feeds the UI (V_BR, backlight).** Enforced by topology (parts-selection §17.8 trace): the store C90 connects only to the BQ25173 (charge from V_BR) and the TPS61021A (boost to V_BR). **Q90 + Q90B back-to-back** block V_BR → VBUCK in both directions when off (TPS2553 reverse blocking is not relied on); V_BR max 3.106 V < VBUCK min 3.391 V. On AC fail RUN_ON_AC turns off both U90 and the boost. The hold-up cell sits behind the TPS61094, whose output is V_SYS only, and V_BR is fed only through U90. Schematic review must confirm there is no path in either direction. | lead ruling #6 7636666456 |
| **Low-line charge inhibit (operative)** | Firmware on ADS7953 CH1 (V_bus), valley = min over each 100 ms. **Enter CHG_INH below 17.0 V for 1 s; exit above 17.4 V for 10 s**; released while the cell state is NOT_READY, except while the screen is awake in a degraded session (L5: held). Hardware SHED at the V_LL band (16.33–16.62 V) sits below and dominates | parts-selection §18.5 |
| **Cell ready (operative)** | V_CELL (CH10), thresholds on true OCV with a 43.5 mV measured-to-true margin. NOT_READY at boot, on INVALID/stale samples and on 0 V. **READY at ≥ 2.425 V measured for 3 samples (100 ms); NOT_READY and existing outputs opened below 2.335 V** (true floor 2.2915 V). New outputs only in READY. Valid range 0–2.63 V; open 750 kΩ caught by the range bound and the CH2 V_SUP cross-check (§11a). **BT1 acceptance: C_eff ≥ 7.8 F, R_path ≤ 0.25 Ω at 0 °C after aging** (reserve 30.5 %, Eq. 4 +94 mV). The 84 mJ pre-MODE UI draw is bulk-only | parts-selection §18.3, §18.5 |
| Body-detect | loop open → gates off ≤ 0.065 ms; load current zero ≤ 3.19 ms. **Ordering (v0.6-draft):** last detect-pin break leads the first power-pin break by ≥ 3.25 ms at the fastest removal; no break rating credited | parts-selection §14.1, §17.11 |
| **Fault protection (operative, L4 + O18)** | PTC1 removed (0 Ω link). **F1 Schurter FST T 0.25 A (0034.3111)**, **R_S Vishay AC05-CS 8.2 Ω**, bridge MBRS2H100. **R_S thermal replica** (true RMS², τ 10 s, trip 1.0–1.4 W) fires the **ST TS820-600B crowbar** across C_bulk so F1 clears. Worst total R_S energy ≤ 81 J within ≤ 14 s; below trip R_S ≤ 1.4 W continuous. Detector pin level: Gate 2b H-RS | parts-selection §18.8 |
| **PF backup (operative)** | PFB: terminal peak < 8.37 V min for > t_w 30–55 ms → **PFB_OK (LVC1G123 Q) low**. **RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK** (MODE = ¬RUN_ON_AC) and **HOLD_TRIP charge = AC_FAIL ∨ ¬PFB_OK**; fail-off on reset, loss, comparator stuck and unpowered parts. **Backup bound 1.666 s.** Burden 1.03 mA rms. C-open ghost limit (series RC) **15.1 nF at 33 VAC** | parts-selection §18.2 |

## 11a. ADS7953 channel map (v0.5-draft, #6 (g))

U9 ADS7953 (16 ch, 12 bit, REFP = 2.5 V REF3125). CH0–CH9 follow the
order in power-architecture §9. hw-firmware owns the scan order.

| CH | Net | Source / scaling | Notes |
|---|---|---|---|
| 0 | V_AC | AC sense, divider | power-arch §9 |
| 1 | V_bus | bus divider (Q-E2 rescaled) | CHG_INH valley input |
| 2 | V_SUP | TPS61094 SUP pin | after Q_CELL; does not see the cell when Q_CELL is open. **v0.7-draft: cross-check for CH10** (\|V_CELL − V_SUP\| ≤ 60 mV while Q_CELL is closed) |
| 3 | CELL_NTC | hold-up cell NTC | |
| 4 | TS_R | terminal sense string, R | |
| 5 | TS_C | terminal sense string, C | |
| 6 | TS_W1 | terminal sense string, W1 | |
| 7 | TS_Y1 | terminal sense string, Y1 | |
| 8 | TS_G | terminal sense string, G | |
| 9 | TS_RHSW | terminal sense, RH switch | |
| **10** | **V_CELL** | cell + ahead of Q_CELL, 249 k / 750 k 0.1 %, 100 nF | cell-ready rule (§11); valid 0–2.63 V at the cell; open lead or open 249 k reads 0 V (NOT_READY); open 750 k caught by the range bound and the CH2 cross-check; TP_VCELL |
| 11 | **spare** | — | reserved for v2 by power-arch §8 |
| 12 | BOARD_ID | 0.1 % divider, 8 codes | §12 |
| 13 | V_STORE | UI store voltage divider | UI buffer level (#6); **L5 degraded entry V_RES = 1.06 V measured** (error budget ±20 mV [E], Gate 2b #6-5) |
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
- **Q-B10 / O17:** Eaton HV1840 drawing and tolerances still not
  retrieved. Slot 19.5 mm, y −31 … +15; fallback boss (+24, −35) only if
  L > 44.0 mm.
- **Q-B11 (new):** NHD LED-bar edge unverified (§6).
- **Q-B12:** S31 module on the back top band (§7–§8); U.FL at
  ≈ (−17.6, +49.3), coax zone per F10; mirror and mated height O22.
- **O20 closed:** J3/J4 under the panel at (0, +23 ± 3) (§5).
- **L1–L5 ruled** (lead #3 7639530099, 7639627513 and the option (a)
  first-second ruling); §11 is the operative baseline. **Open: L5 under
  urgent TX at the F1-bound corner** (parts-selection §18.7), lead
  decision.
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

## 12a. Gate 2b holds (v0.7-draft)

These block any fabrication request. The Gate 2b schematic review closes
each one against the reviewer's Accept-when text, which is copied
unchanged in parts-selection §18.11:

| Hold | Subject |
|---|---|
| #3-1 | PFB pin-level diagram, C-open residual envelope, one-shot timing; P-PFB/P2/P3/P3b/P7 with ACS stuck present; 560 µF DNP |
| #3-2 | F-a temperature-aware clearing and partial-fault coordination (maker-backed); P-FUSE stop limits; Q-E21 |
| #3-4 | contact/assembly geometry and removal envelope; P-BODY/W5; no-WDO reset/ARM/witness (§18.4 gives ARM stays 1) |
| #3-6 | Eaton length/diameter/retention, moved boss, AC05-CS, screw/tool access, antenna route, thermal/sensor distances; FFC orientation, NHD LED edge, ST7701SN flip/touch, module boot/flash |
| #6-1 | legal load/phase enumeration and FW-TX1 enforceability (with firmware) |
| #6-3 | pin-level isolation default and transition paths, charger/boost; P-BUF5 numeric criteria; BT1 debit |
| #6-4 | floor and no-flicker at the cover with mandatory traffic; 0 V recovery bound |
| #6-5 | ADC acquisition/error, CH2 cross-check budget, no chatter under charger/TX/reset/return |
| #6-6 | as-built thermal/energy against geometry and test conditions |
| H-RS | R_S replica and crowbar pin level, true-RMS² sensing, aux gate supply, verified MPNs; P-RS surface and plastic temperatures |
| H-L5a | IDF S31 APIs for the urgent-TX caps (Wi-Fi max power, 11b off, HT20, BLE and 802.15.4 power); fallback 16 dBm all radios |
| H-L5b | Re-arm path: TPS61169 CTRL shutdown delay > 20 µs pulse; TPS61021A / TPS2553 restart; C_VBR hold-up (≈ 220 µF at 1.5 ms [E]); P-QB4 photodiode, no blank |
| O16 / O17 / O19 / O21 / O22 | NHD LED-bar edge; Eaton length tolerance; F1 local derating and clips; Taoglas FXP73 dimensions; U.FL mirror and mated height |