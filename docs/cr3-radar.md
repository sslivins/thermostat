# CR-3: radar in v1, PIR removed (change request against contract v0.8m-r3)

Status: **applied as contract v0.9** (apply commit on hw/cr3-radar;
revision 7 approved for application at #8 7678378510), issue #8. Base:
hw/g2a-parts @ a171309 (contract v0.8m-r3). This document is the record
for the change; the operative text is now in the contract v0.9,
parts-selection v0.9n §31, bom-v0.csv and the bench v9.0 delta. Section 9
is the touch list the apply commit followed.

**Apply r3 (#8 7679269420):** §4.2 single fault corrected and returned to
the lead (H-VA-FAULT); §7 FW-RADAR-VA invariant; §2.3/§2.4 no ABS-P
coverage exception; P-RAD1 E/H cut; P-RAD2 Path F entry and deadline.

Revision 2 answers the review of revision 1 (6c7124d; #8 7677305751,
findings 1–6) and the Q-R7 radome plan (mechanical #8 7677380768, lead
ruling #8 7677389116). Revision 3 answers the review of revision 2
(8f19754; #8 7677798275, findings 1–2: the Q-R9 bulk and transfer bound,
§4.5, and the radar enable latch, §1.2). Revision 4 answers the review of
revision 3 (2165c51; #8 7678063186: PF trip vs V_bus at MODE in
BUF5-R1/R2, and the firmware ACK origin plus one brownout rule for U117).
Revision 5 applies the lead's final form for both (#8 7678173464):
per-trigger transfer timing limits in BUF5-R1/R2, and a generic bounded
radar recovery in firmware. Revision 6 closes #8 7678268007: the PF
bench interval runs from V_bus crossing the PF trip to MODE, and a
commanded companion reboot gets a bounded 5.00 s reboot wait. Revision 7
(#8 7678333052) adds the NRST pending-ACK fixture to RAD4-S6.
The resolution index is §11.

Inputs:
- radar study #7 (study/radar @ fa07e48, `docs/studies/radar-feasibility.md`,
  `radar_calc.out.md`);
- Stefan's decisions on #8, relayed by the lead:
  - radar in v1;
  - **radar only: the PIR is removed entirely, with no footprint and no fallback**;
  - the A121 runs continuously in a low-power mode;
- the two-output rule (lead, #8):
  - **presence / home-away**: as sensitive as possible; through-wall and
    pets count;
  - **screen wake**: only a person in front of the device within about 1.5 m.
    A person just behind the mounting wall must not light the screen.
- Stefan's clarification (#8): pets are real presence, not a false trigger,
  and there are no ceiling fans at either site. The remaining false-trigger
  concerns are through-wall motion (for wake only), HVAC airflow (curtains,
  plants, blinds) and the device's own vibration. Range gating is the main
  mitigation.
- Rulings already made on revision 1 (#8): Q-R3 tab cap ≤ 10 mW; Q-R5
  firmware RADAR_EN drop ≤ 22 ms on AC_FAIL plus the hardware RUN_ON_AC
  path; Q-R7 W1F radome; Q-R8 165 bit 7.

Arithmetic is in `hardware/power/cr3_radar.py` → `cr3_radar.out.md`,
run on builder.mi (Docker, Python 3.12). Tags: **[C]** cited, **[E]**
estimate, **[A]** assumption, **[verify]** not yet confirmed. Calculations
are not measurements; nothing here has been built, powered or measured.

## 1. Architecture and interface

### 1.1 Options

| Option | What | For | Against | Verdict |
|---|---|---|---|---|
| **R-A** bare A121 hosted by the S31 (SPI) | A121 + LDO + crystal; RSS runs on the S31 | cheapest (~$12 + LDO) | **no RSS build for the ESP32-S31**: Acconeer ESP32 SDK UG v1.14.0 lists ESP32, ESP32-C3 and ESP32-S3 only (IDF v5.5.5) [C]; RSS is a closed static library, so we can't port it. Also needs SPI CS + ENABLE + INTERRUPT (3 pins; spare = 0) | rejected |
| R-B XM125 module (A121 + STM32L431CBY6, I²C) | Acconeer module, I²C presence app at 0x52 | own module grant, ready firmware | 18.6 × 15 mm doesn't fit the 10.5 mm (y −39.8 … −50.3) chin tab; LCSC 84 pcs, $32.93 @1 [C, 2026-12-13] | rejected (fit) |
| **R-C** chip-down A121 + companion STM32L431CBU6 (XM125 reference circuit) | A121 on the chin tab; companion MCU runs RSS from the XM125 SDK sources; I²C to the S31 | fits; I²C reuses the existing bus; one freed GPIO and one spare 165 bit are enough; firmware sources exist (XM125 software UG: `i2c_presence_detector.c`, `i2c_application_system_stm32.c` + RSS lib) [C] | second firmware image to own; chip-down 0.5 mm fcCSP; regulatory determination needed (§6) | **recommended** |

**R-C uses UFQFPN48 (CBU6), not the XM125's 0.4 mm WLCSP49 (CBY6).** The
QFN is easier to place and inspect at 0.5 mm pitch with no via-in-pad. The
alternate is STM32L431CBT6 (LQFP48, same die) on a second footprint. The
linker script (STM32L431CBYx_FLASH.ld) carries over for the same 128 kB
flash and 64 kB RAM [verify the CBU6 memory map at the build].

### 1.2 Circuit (R-C)

New reference designators are **U110–U117, Y110, R117, R118, MISC30 and
MISC31**; all are free in bom-v0.csv and the contract (grep at a171309).
U100–U106, Y100 and MISC20/21 are **not** used: U100 is the UI charger
inhibit and U101 the PFB_OK isolation buffer.

**Island rail.**
- U112 TLV75518PDBVR (SBVS320D: 1.45–5.5 V in, 500 mA, I_Q 25 µA typ,
  I_SHDN ≤ 1 µA, EN V_IH 1.0 V / V_IL 0.3 V, t_STR 550 µs, 120 Ω active
  discharge) [C] makes **1.8 V** for the A121 (VDIG, VRX, VTX, VIO) and the
  companion VDD.
  - Everything is at 1.8 V because V_SYS max 3.533 V exceeds the A121 VIO
    range (2.97–3.45 V, DS v1.8) [C].
  - A §6.5 LC filter goes on VDIG if the ripple exceeds 25 mVpp from
    10 kHz to 4 MHz [C; bench].
- **Input: VBUCK on the sensed side of R90**, the same node as the TPS61094
  input. The energy-buffer throttle therefore sees the radar load (§4.2),
  and the radar never draws from the UI store or the hold-up cell.
- **R117** 0.5 Ω 0402 link in the LDO input and **R118** 0.2 Ω 0402 link in
  the 1.8 V feed to the tab, both with Kelvin pads. They exist so P-RAD3
  can measure island and tab power directly; 0 Ω after Gate 3 if not
  needed.

**Enable (hardware gate).**

```
EN_LDO = RADAR_EN ∧ RADAR_ARM ∧ RADAR_LATCH      (U116 SN74LVC1G11, V_SYS)
RADAR_LATCH = U117 SN74LVC1G74 Q:  D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON
RADAR_ARM = TPS3808 RESET̅ (U115):  low while MR̅ = RUN_ON_AC is low or V_SYS < 3.0 V,
                                   high t_D ≥ 1.24 s after both are good
BRANCH_ON = ¬SHED ∧ RUN_ON_AC                    (existing U90 EN net, reset default = shed)
```

- **U115 TPS3808G01DBVR** (SBVS050N) [C]:
  - VDD = V_SYS; SENSE divider for 3.0 V (0.405 V reference;
    100 kΩ / 15.6 kΩ);
  - MR̅ = RUN_ON_AC (U66 AND3 output), with a **10 kΩ pull-down** so an
    open or unpowered RUN_ON_AC holds the radar off (MR̅ has an internal
    90 kΩ pull-up; U66 fan-out checked at the schematic [verify]);
  - **C_T 470 nF X7R ±10 %:** t_D = C_T(nF)/175 = 2.69 s nominal,
    **≥ 1.24 s** worst case (datasheet spread 0.62/1.03/1.44 s at 180 nF,
    C_T −10 %, bias and temperature −15 % [E]); max 4.75 s;
  - RESET̅ is open-drain with a 100 kΩ pull-up to V_SYS: RADAR_ARM.
  - I_DD 2.4 µA typ, 6 µA max.
- **U116 SN74LVC1G11DBVR** (3-input AND, existing BOM type, row 30) on
  V_SYS; LDO EN has a 100 kΩ pull-down.
- **U117 SN74LVC1G74DCUR** (D flip-flop with PRE̅/CLR̅, existing BOM type,
  row 28; SCES794G) on V_SYS: the **radar enable latch** (review #8
  7677798275 finding 2). At 3.3 V ± 0.3 V, −40 to 85 °C [C]: CLR̅ → Q
  t_pd ≤ 5.9 ns; CLR̅-inactive set-up before CLK 1.2 ns; PRE̅/CLR̅ low pulse
  ≥ 2.7 ns.
  - **Set** only by a RADAR_EN rising edge while BRANCH_ON is high.
  - **Cleared** by BRANCH_ON low: any LL_SHED or AC loss
    (RUN_ON_AC low). A clear is held for as long as BRANCH_ON stays low,
    whatever RADAR_EN does.
  - **DU8 clearing SHED makes no edge.** BRANCH_ON rising with RADAR_EN
    already high leaves Q = 0, so a stuck-high RADAR_EN can't re-power the
    radar after a shed. Only a fresh firmware low → high edge does.
  - **Power-up:** Q is undefined at V_SYS ramp, but BRANCH_ON's reset
    default is low (shed), which clears it; RADAR_ARM is also low for
    ≥ 1.24 s, so the LDO can't start meanwhile.
  - **Brownout rule (revision 4, one rule everywhere).** CLR̅ = BRANCH_ON
    is U117's **only** clear input; a brownout does **not** clear it. A
    V_SYS dip with AC present and no shed may leave Q set or undefined.
    What holds the island off after a brownout:
    - **always:** RADAR_ARM, low below V_SYS 3.0 V and then for the full
      hold-off (1.24–4.75 s) after V_SYS recovers;
    - **if the S31 resets** (V_SYS supervisor 3.10 V ± 1.5 % = 3.054–3.137 V,
      above U115's 3.0 V point, so a dip deep enough to trip U115 normally
      resets the S31 first): RADAR_EN is low from reset (10 kΩ pull-down),
      so the island stays off until a fresh firmware edge;
    - **if the S31 does not reset** (dip between the two thresholds, or
      shorter than the S31 supervisor's response): Q may still be set, so
      the island **resumes after the hold-off on the existing firmware
      command**. That is the commanded state before the dip, not a re-arm
      after a shed (BRANCH_ON stayed high).
    Firmware therefore never assumes the latch is clear after a brownout;
    the arm sequence (low, then a rising edge) sets Q from any prior state.
    Firmware does not try to tell these cases apart: an ACK miss or an
    unexpected companion boot-count change goes through one bounded
    recovery (FW-RADAR-EN, revision 5).
  - **Read-back:** there is no spare GPIO and no readable RADAR_ARM.
    Firmware's "radar powered" indication is the companion's I²C ACK at
    0x52, with a deadline that covers the maximum hardware hold-off plus
    companion boot (**5.00 s from each edge**, §7 FW-RADAR-EN).
- **What this enforces in hardware**, independent of firmware:
  - **first-second lockout:** the island can't be on until ≥ 1.24 s after
    RUN_ON_AC rises (power-up or AC return), whatever RADAR_EN does;
  - **AC loss:** off when RUN_ON_AC falls (≤ 22.08 ms LOWPK path,
    ≤ 63 ms PFB path, or PF first), and it stays off after AC returns
    until a new edge;
  - **brownout:** off below V_SYS 3.0 V, then the full hold-off again
    (not a latch clear; see the brownout rule above);
  - **any LL_SHED** turns the radar off with the UI branch and **keeps it
    off through DU8 recovery** until firmware makes a new edge, so a
    stuck-high RADAR_EN causes at most the one shed it was enabled into
    (§4.4).
- **Edge requirement (revision 3).** Revision 2 made RADAR_EN a level;
  the review showed that lets the radar re-power when DU8 clears SHED with
  RADAR_EN stuck high. Revision 3 restores the latch, now cleared by
  BRANCH_ON. An edge while CLR̅ is low is ignored, so firmware re-toggles
  after confirming SHED clear (FW-RADAR-EN).

**Reset defaults and sequencing.**

| Net | Reset / boot | Level | Notes |
|---|---|---|---|
| RADAR_EN (GPIO56) | low, 10 kΩ pull-down | 3.3 V CMOS out | radar off through reset and boot |
| RUN_ON_AC | low until AC_OK ∧ PF_OK ∧ PFB_OK | 3.3 V (U66) | 10 kΩ pull-down at MR̅ |
| RADAR_ARM | low (RESET̅ asserted) | open-drain, 100 kΩ up to V_SYS | high ≥ 1.24 s after MR̅ and SENSE good |
| BRANCH_ON | low (shed) | 3.3 V | existing; also U117 CLR̅ |
| RADAR_LATCH (U117 Q) | low (cleared by BRANCH_ON low) | 3.3 V | set only by a RADAR_EN rising edge with BRANCH_ON high |
| EN_LDO | low, 100 kΩ pull-down | 3.3 V | TLV755P V_IH 1.0 V / V_IL 0.3 V |
| Island 1.8 V | off; 120 Ω active discharge (τ ≈ 1.2 ms with 10 µF) | — | t_STR 550 µs at turn-on |
| Companion NRST | internal pull-up on the island rail | 1.8 V | POR with the island |

**Off-path behaviour (island off, V_SYS on).**
- **I²C. U113 TCA9803DGKR** (SCPS267B): VCCA = V_SYS (main bus side),
  VCCB = island 1.8 V. Below the VCCB UVLO (1.2–1.6 V falling) the A side
  goes high-Z (§9.3.5) [C], so the main bus sees only its own pull-ups. All
  pins are back-power protected (§9.3.6) [C], so the 3.3 V bus can't power
  the island. B side: no external pull-ups (internal current source) [C].
  - EN is tied to VCCA; isolation relies on the UVLO, not on toggling EN
    during traffic (TI guidance).
  - The companion address **0x52** is free (SHT45 0x44, OPT3001 0x45–0x47,
    FT5426G 0x38); bus ≤ 400 kHz (100 kHz in use).
  - Alternates TCA9802/9801/9800 (pin-compatible family) [C].
- **RADAR_WAKE. U114 SN74LVC1T45DBVR**: VCCA = island, VCCB = V_SYS, DIR
  fixed A → B. If either supply is off, both ports are high-Z (I_off) [C],
  and the 100 kΩ pull-down holds **165 byte 1 bit 7** at 0.
  - Firmware ignores bit 7 unless RADAR_EN = 1 **and** the companion's
    READY register has been read since the latest enable.
- **SPI** to the A121 stays inside the island (both ends at 1.8 V), so it
  can't back-feed.
- **SWD pads** (SWDIO, SWCLK, NRST, BOOT0, island 1.8 V) can back-power the
  island from a debugger. Service note: connect SWD only with the island
  powered or with the debugger's target-sense supply.
- **Hung companion.** Firmware drives RADAR_EN low for ≥ 100 ms: the island
  discharges, the TCA9803 A side goes high-Z and the bus is released. A
  stuck-low SDA on the main side recovers with the normal 9-clock sequence.

**RADAR_WAKE latch.** The companion drives RADAR_WAKE high on a wake
decision and holds it **≥ 40 ms** and until the S31 writes WAKE_ACK over
I²C; it auto-clears after 2 s if never acked. At the 10 ms status poll,
40 ms spans ≥ 2 polls even with one missed poll (Q-FW-54's 15 ms gap
rule), so a wake event can't fall between polls.

**Presence (home/away).** Read over I²C at ≤ 1 Hz (register block:
PRESENCE, PRESENCE_STICKY, nearest zone, max intra/inter score). The
presence timescale is seconds, so it needs no line.

**Crystal.** Y110 ECS-240-8-36-RWN-TR, 24 MHz, 8 pF, ECX-2236 package
**2.5 × 2.0 × 0.5 ± 0.1 mm** (max 0.6), ±15 ppm / ±15 ppm, −40 … 85 °C
(ECS ECX-2236 datasheet) [C]. Revision 1 gave 2.0 × 1.6; that was wrong.
The load capacitors follow the A121 DS §6.2 equation at the schematic.
Alternate YXC X322524MOB4SI (LCSC C70590) [verify load C].

**Companion clocks.** HSI16/MSI with no crystal [A; check the XM125
schematic at the schematic stage].

**Debug and update.** SWDIO, SWCLK, NRST and BOOT0 on test pads. Field
update from the S31 over I²C through the STM32 ROM bootloader, entered by a
software jump from the companion firmware [verify AN2606: I²C bootloader
pins and address for the L431]. Recovery if the jump image is broken:
SWD at service (§7 FW-RADAR-UPD).

### 1.3 GPIO map revision (E map, parts §14.7)

| GPIO / bit | v0.8m-r3 | CR-3 | Dir / pull |
|---|---|---|---|
| **GPIO56** | PIR_OUT (in) | **RADAR_EN** (out) | out, **10 k pull-down** (radar off through reset and boot) |
| **165 byte 1 bit 7** | spare | **RADAR_WAKE** | in via U114, 100 k pull-down |
| I²C 20/21 | SHT45, OPT3001, FT5426G | + companion 0x52 via U113 | unchanged pull-ups |
| GPIO57 | RECOVERY_BTN | unchanged | |
| 165 byte 1 bit 5 | H-PFBIO (pending) | unchanged, independent of bit 7 | |
| Spare GPIO | 0 | **0** | |

No safety line moves. No strap pin is used.

## 2. Placement and radome (for mechanical, via the lead)

### 2.1 Placement and orientation (Q-R7a)

- **The A121 takes over the freed B17 tab, centred at (+31, −45.1 ± 0.1)**,
  front face, radiating +z. F6 ±31 holds: ALS at −31, SW1 pinhole at −32.
- **Package datum (#8 7679169822):** DS v1.1 Table 15, Figs. 3.1, 9.2, 9.4
  [C]: **package X = 5.20 mm** (ball columns 1 → 10, 0.35 edge margin),
  **package Y = 5.50 mm** (rows A → K, 0.50 edge margin), ball A1 top-left
  in the top view; VRX (C2/D1) on the column-1 side, VTX (C9/D10) on the
  column-10 side, so the **Rx–Tx axis is package X**.
- **Rotation:** **package Y (5.50) ∥ board y, package X (5.20) ∥ board x**,
  placed at **180°** from the datasheet top view (rows J/K, with SPI, supplies and
  XIN/XOUT, face +y toward the main board). Ball A1 sits front-view
  lower-right at (+33.25, −47.35); body pin-1 corner (+33.60, −47.85). The
  body spans **x +28.40 … +33.60, y −42.35 … −47.85** (± 0.05 body,
  ± 0.1 placement), leaving 2.45 mm to the tab tip (y −50.3). The 53°
  **E-plane is vertical** (along package Y), and the 65° H-plane is
  horizontal. [C: Acconeer HW integration guide, EBG section, Figs. 84–85,
  "E-plane only" variant, which puts the E-plane EBG rows above and below the package (along
  Y) with pin 1 top-left; inference from a figure, **verify** with Acconeer or by
  P-RAD1/P-RAD2. If the axis turns out to be package X, the package rotates
  90° and the §2.1 aperture rule is rechecked.]
- **Aperture with the E-plane vertical** (cr3_radar.out.md §6, at d1 7.90):
  13.4 mm high at 53° typ, against 14.46 mm inside height (panel pocket
  y −37.84 to floor −52.3), so the typical −3 dB cone clears. At the 64°
  E-plane maximum it is 15.4 mm and clips 0.43 / 0.49 mm at the −3 dB edge
  only. **Accepted; no floor relief cut.** P-RAD1 measures the assembled
  loss. Width is 15.3 mm at H 65° (18.0 at 78°) and x is clear.
- It sits about 31 mm from the SHT45 (≥ 25 mm rule, §6 B2).
- **On the tab:** the A121 on the front face; crystal and decaps on the
  **back face** under the sensor (HW guideline §3.3) [C].
  - Solid top-layer ground with no thermal reliefs (+1.5 dB) and openings
    ≪ λ inside the footprint.
  - Ground on every layer under and around the sensor (back-path
    attenuation, §3.3).
- **Heights** (A121 DS v1.8 Table 15) [C]: Z 0.821 typ / 0.899 max as
  shipped; seated **0.771–0.899 mm** above the board front face (ball
  collapse 0.244 ± 0.05, coplanarity 0.08).
- **Tab-back parts ≤ 0.6 mm** (Y110 ECX-2236 0.6 max; 0402 passives
  ≤ 0.55) [C], inside mechanical's ≤ 1.0 mm allowance.
- **On the main board:** companion MCU, LDO, U113–U116 in the **F8 zone**
  (y ≥ −21.05, x ≤ +9), keeping LDO and MCU heat off the chin. SPI runs
  about 40 mm to the tab at **≤ 20 MHz** (the A121 allows 50 MHz) [E].
- **Behind the display: rejected.** The LCD reflector and metal frame, plus
  the ITO and the CTP sensor, block 60 GHz.

### 2.2 Radome W1F: RF ruling

**W1F is accepted** (lead ruling Q-R7, provisional on P-RAD1):
- flush **λg/2 window 1.48 mm** thick, outer face flush with the chin at
  z 29.4, inner face z 27.92 (a local 0.28 mm inward pad on the 1.2 mm
  wall);
- **d1 = 7.90 mm (7.34–8.43)** from the A121 top to the window inner face
  (cr3_radar.out.md §6: board front z 19.2, A121 0.821 typ; mechanical
  ±0.35, board bow ±0.13 [E, IPC limit not retrieved], A121 height
  +0.078/−0.050). Mechanical's 7.84 (7.31–8.37) used a 0.88 mm A121
  height; the difference is inside both ranges.

**Why d1 outside the guideline band is acceptable.** The guideline places
the radome at 3λ0/2 (7.43 mm) or 7λ0/4 (8.67 mm) so that the radome
reflection returns in a known phase. Over 57–64 GHz the round-trip phase
at 7.90 mm moves by about 133°, and the d1 tolerance alone spans about
158°, so **no buildable d1 holds the guideline phase across the band**.
Instead the window is made reflection-poor (half-wave) and the budget
takes the **worst phase**:

- worst one-way loss = slab loss (−20 log|T|) + standing-wave term
  20 log(1 + |Γ_r|), with the sensor side taken as a full reflector;
- swept over t 1.43–1.53 mm, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz
  (cr3_radar.out.md §6, lossy complex slab);
- result **L_R = 4.9 dB two-way** worst (nominal t 1.48, εr 2.8, tanδ 0.01:
  2.0 dB). Revision 1 used 1.0 dB; L_R now carries into the front/back
  budget (§3.3) and is the P-RAD1 limit.

Worst corners are εr 3.0 at t 1.53 (|Γ_r|² −13 dB) and tanδ 0.03. Black
carbon-pigmented PC FR may have higher loss at 60 GHz [E, unknown]: that is
a **P-RAD1 risk**, measured on coupons (§8). Fallbacks if P-RAD1 fails,
in order (UX #8 7678734022): (1) the **dye-black, carbon-free PC** W1F
(its coupons run in the same P-RAD1 session; FR grade [verify]); (2) a W1
insert in the same dye-black PC (flat disc in a stepped seat, measure and
trim on the two prototypes). A natural or white PC insert would be a
visible light patch about 16 × 14 mm on the face, which UX rejects; it is
not an approved fallback and needs a lead decision.

**All windows:**
- clear aperture ≥ 15.5 (x) × 13.3 (y) mm, centred on (+31, −45.1);
- **no paint, metallic pigment, label, IMD or texture** in the aperture,
  and no marking or logo in a Ø18 mm zone round (+31, −45.1);
- FDM voids shift λ/2 by up to +0.07 mm (radar_calc Looyenga table); the
  coupons bracket it.

### 2.3 Back absorber (MISC31)

| Item | Pick |
|---|---|
| **ABS-P** (required), plate pocket ≤ 2.0 mm | **Laird Eccosorb JCS-Next, 1.5 mm, -SA (PSA)**: ≤ 1.76 mm with +10 % tolerance and the 0.11 mm PSA, inside the 2.0 mm pocket; ≥ 11.6 mm air to the tab back. **Stack 1.46 / 1.61 / 1.76 mm** (min / nom / max): the pocket must be ≥ 1.76 mm at its shallowest and ≤ 2.0 mm at its deepest (e.g. 1.90 ± 0.10). **Coverage (#8 7679169822):** the as-cut, as-placed solid covers the A121 worst-case projection (x +28.25 … +33.75, y −42.20 … −48.00) grown ≥ 2.5 mm (λ0/2) [E] on every side, i.e. **x +25.75 … +36.25, y −39.70 … −50.50**, after the die-cut and pocket position tolerance. **No coverage exception** (lead ruling Q-R14, #8 7679236047): the solid covers the whole rectangle after tolerance; a notch, cut or relief that would intrude is moved or removed in the mechanical design |
| ABS-T (optional), tab back ≤ 3.0 mm | JCS-Next 1.0 mm on the tab back, with a non-conductive face (0.05 mm polyimide film) or a keep-off from the pads: parts 0.6 + 1.21 = 1.81 mm ≤ 3.0. Fitted only if P-RAD2 needs it |
| Material data (EM-ENXL-DS-10052022) [C] | black; 30–90+ GHz; about 150 dB/cm at 60 GHz (graph read; Laird notes this is not insertion loss); **−70 … 177 °C**; **UL 94 V-0 "(pending)"** in the datasheet; thickness 0.25–3.0 mm ±10 %; PSA SS6M 0.0045"; 305 × 305 mm sheets |
| Open | UL file number [verify; if V-0 isn't granted, see fallbacks]; conductivity (JCS-Next is dielectrically loaded; classic JCS is conductive, hence the ABS-T keep-off); ordering code and price by Laird quote [verify] |
| Fallbacks | **Ruled (Q-R12, #8 7677786378):** V-0 required, or the absorber moves outside the enclosure-wall flame argument with flame-boundary evidence (H-CR3-ABS). No other fallback. History: Eccosorb MMI (UL 94 V-1) and Laird 5G HiF1 (UL pending) were considered and are not approved alternates |

The enclosure's prototype V-0 disclosure (mechanical §14.15) is unchanged
by a V-0 absorber. A non-V-0 absorber is allowed only if it moves outside
the enclosure-wall flame argument, with hw-mechanical's flame-boundary
evidence (Q-R12 ruling; H-CR3-ABS).

### 2.4 Mechanical handoff (envelope)

| Item | Value |
|---|---|
| A121 centre | (+31, −45.1 ± 0.1), 53° E-plane along y [verify: Acconeer, or the P-RAD1 E/H cut] |
| A121 package | 5.20 (X, columns 1–10, Rx–Tx) ∥ board x; 5.50 (Y, rows A–K) ∥ board y; 180°, A1 front-view lower-right; body x +28.40 … +33.60, y −42.35 … −47.85 |
| A121 seated height | 0.771–0.899 mm above board front face (z 19.2) |
| Tab-back parts | ≤ 0.6 mm |
| W1F | t 1.48 (P-RAD1 sets it), outer face flush z 29.4, inner face z 27.92, aperture ≥ 15.5 × 13.3 |
| d1 | 7.90 (7.34–8.43) electronics stack; mechanical measures boss tip to window inner face; electronics' share is A121 height + bow |
| Keep-outs | no marking/texture in Ø18 round (+31, −45.1); no back-plate openings behind the chin |
| ABS-P | pocket per mechanical §2, ≤ 2.0 mm deep and ≥ 1.76 mm at its shallowest (stack 1.46–1.76 mm), JCS-Next 1.5 mm -SA; the actual solid covers x +25.75 … +36.25, y −39.70 … −50.50 after tolerance, with **no coverage exception** (Q-R14) |
| ABS-T | envelope reserved, ≤ 3.0 mm on the tab back, insulated face; not fitted and not an H-CR3-ISO closure path (Q-R10 ruling) |

Mechanical owns the geometry; these are requirements.

## 3. Detection specification (two outputs)

### 3.1 What the A121 can and can't do

- One TX and one RX antenna, with **HPBW 53° (E) / 65° (H) on the front
  side** (DS v1.8 Table 8, simulation) [C]. It measures amplitude and phase
  per range bin, with a distance std of 2.7–3.5 mm (profiles 1–2) [C].
- **It has no angle of arrival.** It can't tell front from back by
  direction. Front/back discrimination must come from:
  1. back-path attenuation (antenna pattern, ground planes, back absorber
     and the wall itself);
  2. range gating.

  Approach velocity and dwell are **not** a direction substitute: an
  identical trajectory behind the wall produces the same range history.
- Smart presence (ref app UG a121-v1.14.0) [C] gives detection zones,
  intra-frame (fast motion) and inter-frame (slow, 0.2 Hz cutoff ≈
  breathing) scores per zone, a wake-up config that switches to a nominal
  config on detection, and per-zone outputs with a presence distance.
- Presets used (UG Table 2) [C]: **Medium** wake-up 1.5–2.5 m at 2 Hz,
  nominal 0.3–2.5 m at 12 Hz; **Long** wake-up 3–5 m at 2 Hz, nominal
  2–5 m at 12 Hz. The LP Wakeup preset range is **not published**, so the
  schedule doesn't rely on it [verify on XE125, F-RAD].

### 3.2 PRESENCE (home / away): maximum sensitivity

| Item | Spec | Basis |
|---|---|---|
| Range | 0.3 … ≥ 5 m (Long preset, profile 5); extend toward 7 m if bench shows it | Long preset 2–5 m [C]; ≥ 5 m [E] |
| Moving person | intra score, any zone | [C] |
| Still person (seated, asleep) | inter score (breathing band), presence timeout ≥ 3 s internal; published hold below | [C] |
| Through-wall and pets | **counted as presence** (Stefan) | — |
| Thresholds | lowest that stays clear in an empty room at the site; set by an install-time empty-room calibration (HA away + doors locked, 10 min) | [E] |
| Output | I²C PRESENCE + nearest zone, read ≤ 1 Hz; published to HA as `occupancy` with a hold (default 10 min off-delay, user setting) | firmware #5 |
| Schedule | DARK: Long wake-up sweep 2 Hz continuously, Long nominal confirm bursts ≤ 1 % of time; AWAKE: one Medium nominal frame per second, A121 hibernated between | §4.1 |

Continuous Long nominal (72.8 mA) is **not proposed**: about 130 mW on a
tab 31 mm from the temperature sensor.

### 3.3 WAKE (screen): only in front, ≤ about 1.5 m

All of these must hold within one decision:
1. **Range window 0.4 … 1.5 m.** Nearer than 0.4 m is excluded: that covers
   someone leaning on the far side of the wall, and touch wakes anyway.
   Medium preset (wake-up watch 1.5–2.5 m, then nominal 0.3–2.5 m).
2. **Approach or dwell.** Approach: the nearest active zone moves inward by
   ≥ 0.3 m over ≤ 2 s with range rate ≤ −0.2 m/s [E]. Dwell: a target holds
   in the window for ≥ 1.5 s ("walked up and stopped"). These are UX
   filters, not direction tests.
3. **Amplitude.** The intra score in that zone is at or above the **wake
   threshold**, set ≥ 6 dB above the response of the worst in-window back
   target after back-path loss (budget below).
4. **Not common mode.** Fewer than 50 % of the zones are active in the same
   frame (vibration rejection, §3.4).
5. UX rules still apply: at most one approach-GLANCE per 60 s, and no
   approach wake at night except for alerts (ux-direction §3.3/§3.5).

**Front/back budget** (cr3_radar.out.md §7; SNR ∝ 1/R⁴, HW guideline §3.1
[C]):

| Term | dB two-way |
|---|---|
| Geometry 40 log10(1.5/0.4): back target at the window minimum vs front at the edge | 23.0 |
| Front radome loss L_R (§2.2) | 4.9 |
| Target-strength allowance: rear person stronger than the front one [E] | 3.0 |
| Decision margin [E] | 6.0 |
| **No wall** (open doorway, glass, half-wall) | **≥ 36.9 dB two-way** |
| Characterised stud wall (verified ≥ 9.8 dB at P-RAD2) | −9.8 |
| **With wall** | **≥ 27.1 dB two-way** |

- Both are **separate P-RAD2 limits** on the installed assembly (board,
  ABS-P, back plate). Acconeer doesn't publish front-to-back for a small
  tab, so both are **unverified**. **No front-only wake claim is made
  until P-RAD2 passes.**
- The no-wall limit (about 18 dB one-way) is likely hard for a bare tab
  plus absorber [E]. **Ruled (Q-R10, #8 7677786378; hold H-CR3-ISO):** if
  P-RAD2 can't meet either limit, the wake rule tightens (minimum wake
  range 0.5 m and/or approach plus dwell, firmware) and is re-verified by
  P-RAD2; no hardware change and no acceptance of rear wake. For reference,
  a 0.5 m minimum needs 33.0 / 23.2 dB (no wall / wall).

**Back-path measures:** ground on every layer under and around the A121;
ABS-P (ABS-T envelope reserved only, §2.3); no openings in the back plate behind the
chin.

### 3.4 False-trigger mitigations (Stefan's list)

| Source | Affects | Mitigation |
|---|---|---|
| Through-wall motion | WAKE only (PRESENCE counts it) | §3.3 range window and back-path budget; P-RAD2 |
| HVAC airflow (curtains, blinds, plants) | both | range gating: a per-zone mask learned in the empty-room calibration (zones with persistent motion while unoccupied are excluded for WAKE and raised in threshold for PRESENCE); curtains sit at fixed ranges, so the mask is static; re-learned on demand |
| Own vibration (door slam, HVAC duct thump into the wall) | both | the whole scene moves at once: reject frames where ≥ 50 % of zones trip together; inter-frame filter time constant ≥ 1 s; the device has no motor or relay (SSR outputs) [A: no buzzer, check UX] |
| Pets | PRESENCE: counted (Stefan); WAKE: a pet approaching within 1.5 m may wake the screen (rate-limited by the 60 s rule) | Q-R6 |
| Ceiling fans | none at either site (Stefan) | masked by calibration if one is added |

## 4. Power

### 4.1 Realisable schedule and state power (cr3_radar.out.md §1)

The companion runs one A121 configuration per frame and **interleaves**
PRESENCE (P) and WAKE (W) frames; it never runs two presets at once.
Charge per frame is bounded by the Table 6 average current divided by the
Table 2 frame rate (smart presence UG) [C], with **I_base = 0**: each frame
is charged a full measured period of its own deep-sleep idle. A schedule
that runs each configuration no faster than its Table 2 rate is therefore
over-counted, never under-counted. Table 6 includes the XM125's MCU, which
covers the companion. Each configuration change adds a 2 ms sensor
prepare at the 88 mA peak [E].

| State | Frames | mA |
|---|---|---|
| DARK | P sweep: Long wake-up 2 Hz (1.050 mC/frame) | 2.100 |
| | W watch: Medium wake-up 2 Hz (0.350 mC/frame) | 0.700 |
| | W track after a wake-up hit: Medium nominal 12 Hz, 10 % of time [E] | 0.530 |
| | P confirm: Long nominal 12 Hz, 1 % of time [E] | 0.728 |
| | config switches ≤ 4/s × 2 ms × 88 mA [E] | 0.704 |
| | static: LDO I_Q, TPS3808, TCA9803, LVC1T45, LVC1G11 (bound) [E] | 0.100 |
| AWAKE | one Medium nominal frame/s + hibernate exit/enter 3 ms at peak [E] | 0.706 |
| | A121 hibernate 11 µA [C] + companion Stop 2 20 µA [E] + static | 0.131 |

| State | Island power at VBUCK 3.533 V | Limit | Margin |
|---|---|---|---|
| DARK | **17.18 mW** (4.862 mA) | dark headroom with charger at max 366 mW | 349 mW |
| AWAKE | **2.96 mW** (0.837 mA) | design point A awake budget 5.2 mW | 2.24 mW |
| DARK tab (all island current at 1.8 V, companion included) | **8.57 mW** | ruled tab cap 10 mW (Q-R3) | 1.43 mW |

The awake schedule doesn't need WAKE detection: the screen-awake session
is itself occupancy. The PIR removal credit is 6.6 µW, which is
negligible. Firmware checks the companion's self-reported duty
(FW-RADAR-AVG); the schedule numbers are P-RAD3 limits.

### 4.2 Peak and the sliding 200 ms VA window

- **Peak 88.0 mA** = A121 MEASURE 78.1 mA typ (DS v1.8 Table 7; no max
  published) + STM32L431 9.6 mA max at 80 MHz, 55 °C (DS11453 Rev 3
  Table 26) + 0.3 mA peripherals [E] → **0.311 W** at 3.533 V. LDO soft
  start (10 µF × 1.8 V / 550 µs ≈ 33 mA) is inside that.
- **Window bound, schedule-independent:** any 200 ms window's radar energy
  is ≤ peak × 0.2 s, so its window average is ≤ 0.311 W.
- **Line VA per screen state (apply r2; cr3_radar.out.md §2).** The
  earlier "REST max 0.855 W + 0.311 W = 1.166 W ≤ 1.232 W" argument is
  **withdrawn**: it left out the continuous-RX awake load (REST_MAX −
  TXAVG + RX = 1.222 W, already at the set point) that sets the 3.176 VA
  line-cap result. The island is not throttled, so it is now run through
  firstsec.py's own load model per state (normal / single fault, from 1 s):
  AWAKE (panel on, radar AWAKE window 12.9 mW) **3.174 / 5.737 VA**; DARK
  (panel off, radar at peak) **3.171 / 5.691 VA**. Normal is inside
  3.25 VA. Panel on with the radar at peak gives **3.649 / 6.301 VA** and
  is forbidden by **FW-RADAR-VA** (§7).
- **Single fault from 1 s is not closed (apply r3, hold H-VA-FAULT).** The
  fault load in firstsec.py and rework.py case G left out continuous RX
  (and firstsec subtracted the TX average twice in a burst). Corrected,
  the in-scope UI-branch fault gives **5.712 VA with no radar** (the
  frozen Gate 2a state, reported as 4.996) and up to 5.737 VA with the
  radar, against 5.1: shortfall 0.637 VA, of which 0.612 VA predates
  CR-3. No enforceable exclusion exists today (no branch/buck current
  measurement; Wi-Fi RX is not hardware-gated). Options with numbers are
  in cr3_radar.out.md §2b (O1 RILIM ≥ 107 k, which then limits the branch
  in normal operation; O2 an independent averaged over-current trip into
  SHED, recommended; O3 a re-ruling of the limit). Lead decision; nothing
  applied.
- **Loop latency:** a step the throttle hasn't yet absorbed adds
  ΔP × t_loop / 0.2 s to one window. Against the 0.074 VA normal margin
  (29.6 mW at 2.5 VA/W) the throttle must settle within **t_loop ≤ 19 ms**
  of a radar step. Radar steps (≤ 88 mA) are smaller than the S31 TX steps
  (≤ 340 mA) the model already carries; P-CAP4 measures it with the radar
  schedule running.

### 4.3 First second and short dropouts

- The radar at peak would add 0.78 VA (2.5 VA/W) that the first-second
  envelope doesn't carry, so it is held off in **hardware**: RADAR_ARM
  stays low for **≥ 1.24 s** after RUN_ON_AC rises, and BRANCH_ON is low
  (shed) out of reset. Firmware also waits 1 s (FW-RADAR-EN), but the
  hardware credit doesn't depend on it.
  - Firmware failure case (RADAR_EN high at once): still off until
    RADAR_ARM, so no first-second VA impact.
  - Hardware failure case (C_T open → t_D ≈ 0): firmware's 1 s wait still
    holds; this is a single fault, so the 17 VA single-fault envelope
    applies and the bound below covers it.
- **Dropouts shorter than the RUN_ON_AC drop (< 63 ms)** can leave the
  radar running into the return. Bound: the worst modelled dropout return
  (14.23 VA; single fault 15.11 VA, firstsec.out.md) + 0.78 VA =
  **15.01 VA ≤ 16** (15.89 ≤ 17 single fault). firstsec.py doesn't model
  sub-300 ms dropouts. **Ruled (Q-R11, #8 7677786378):** adding them with
  the radar load is a Gate 2b schematic item (hold H-CR3-FS), not apply
  work.

### 4.4 L5 entry and DU6

- **Radar OFF in L5 sessions.** The 88 mA peak exceeds the 10.4 mA L5
  no-shed margin, so the radar is **quiescent before L5 entry**, not just
  during it:
  - **while awake:** firmware drops RADAR_EN when CH13 ≤ **V_RL = 1.16 V**
    (V_RES + 0.10 V), reading CH13 at least every 100 ms while the radar
    is on. From 1.16 V to V_RES is 2.08 J of store energy (C_eff 18.7 F
    from DU6); at ≤ 2 W store discharge [E] that takes ≥ **1.04 s**,
    against ≤ 123 ms to detect and drop. So the island is off before any
    DU1 crossing.
  - **at wake with CH13 ≤ V_RL:** RADAR_EN goes low before U90 is enabled,
    so the radar contributes only off-state leakage (≤ 30 µA bound) to the
    10.4 mA margin before DU1/DU5.
- **Fault path:** EN_LDO includes RADAR_LATCH, which BRANCH_ON clears, so
  any LL_SHED turns the island off **and keeps it off when DU8 clears
  SHED**, even with RADAR_EN stuck high (no clock edge; §1.2). A firmware
  fault that leaves the radar on into L5 can cause **at most one**
  radar-caused LL_SHED per deliberate RADAR_EN edge, and **zero** further
  sheds from a stuck-high RADAR_EN. FW-RADAR-L5 forbids a new edge after a
  radar-attributed shed in the session. P-QB4 adds both cases.
- **DU6:** nominal direct debit **0 J** (the island is on VBUCK and off
  before L5). The fault/transition case is ≤ 1 radar-caused LL_SHED per
  session (one deliberate edge, then no edge allowed), counted inside
  DU6's existing shed budget (7 worst-case / 17 clean-recovery). After
  that shed the radar is off and stays off through every DU8 retry and
  clear, so DU8 retries carry no radar term.

### 4.5 AC fail: bulk, transfer and hold-up reserve (Q-R9)

Review #8 7677798275 finding 1 asks for a worst-case bulk and transfer
bound with the radar's hardware-only draw. Revision 2 compared 84 mJ +
radar against a combined allowance (103.6 mJ from review 7677305751;
the new review cites 104.0 mJ). Revision 3 **withdraws that comparison**
and bounds the outcome physically (cr3_radar.out.md §4).

**Model.**
- **Timing origin: the last qualifying peak.** LOWPK (≤ 22.08 ms) and
  PFB (≤ 63 ms) are specified from it; the loss itself is 0–8.3 ms later,
  and with no recharge after that peak the bus trajectory doesn't depend
  on the loss phase.
- **Start:** the bus at the source **crest** in steady state (bridge
  model of envelope.py: 2 × 0.8 V, R_S 8.2 Ω + 5 %, source 5 Ω at 17.5 VAC,
  0.5 Ω at 24 and 33 VAC, 60 Hz), with the pre-loss load at both ends:
  2.508 W rail (REST awake + TX + HOLDCHG + radar) and 0.668 W (dark +
  radar). The crest value is below the end-of-pulse maximum, so it is
  conservative.
- **Decay at the full coincident draw, all at bounds:** V_SYS 2.019 W +
  cell charge 0.180 W + UI branch at the U90 backstop 1.376 W (throttle
  failed) + radar 0.311 W = 3.886 W at the buck output, **4.857 W** from
  the bulk at η 0.80. Constant power: V² = V0² − 2Pt/C.
- **C_bulk 264 µF** (330 µF − 20 %) and 396 µF; end-of-life 211 µF
  (−36 % [E]) as a sensitivity.
- **MODE** (= ¬RUN_ON_AC) at the earliest of the path time (LOWPK normal,
  PFB with the ACS stuck) and PF + 0.1 ms. PF latest trip
  **12.97 V** (13.5 V − 3 %, less 1 % TLV7034 hysteresis/offset [E]); PF
  needs no ACS, so it bounds every path.
- **Regulation floor 6.0 V** [A]. The LMR38020 dropout at the full load is
  (3.509 + 1.146 A × 0.68 Ω) / 0.96 = 4.47 V (R_DS-ON-HS 303 mΩ typ × 2,
  t_OFF-MIN 300 ns at the 133 kHz foldback, SNVSC40E §7.5/§8.3.6 [E]); 6.0 V
  also covers a Gate 2b EN-UVLO divider.
- **Transfer requirement: ≥ 1.0 ms** of bus headroom after MODE at the
  full draw [A], for the TPS61094 forced-buck → auto change (SLVSFH6C §7.1
  gives no time). P-BUF5 measures it.
- The firmware drop (FW-RADAR-ACF) is **not credited**: in a normal loss
  LOWPK clears the latch first, and with the ACS stuck the firmware's
  loss sources (AC_FAIL = PF, the PFB_OK read, the TS cross-check) are no
  earlier than the hardware edge.

**Result (selected rows; all 24 corners are in cr3_radar.out.md §4).**

| Corner | Path | V_bus at origin | MODE at (by) | V_bus at MODE | Radar pre-off | Headroom to 6.0 V |
|---|---|---|---|---|---|---|
| 17.5 VAC / 5 Ω, 264 µF, 2.508 W | either | 15.24 V | 1.84 ms (PF) | 12.83 V | 0.88 mJ | 3.49 ms |
| 24 VAC / 0.5 Ω, 396 µF, 2.508 W | normal | 27.82 V | 22.08 ms (LOWPK) | 15.25 V | 7.18 mJ | 8.01 ms |
| 33 VAC / 0.5 Ω, 264 µF, 0.668 W | normal | 43.51 V | 22.08 ms (LOWPK) | 32.88 V | 7.18 mJ | 28.40 ms |
| 33 VAC / 0.5 Ω, 264 µF, 0.668 W | ACS stuck | 43.51 V | 46.99 ms (PF) | 12.83 V | 14.92 mJ | 3.49 ms |
| 33 VAC / 0.5 Ω, 396 µF, 2.508 W | ACS stuck | 41.17 V | 62.36 ms (PF) | 12.87 V | 19.70 mJ | 5.29 ms |

- **Transfer closes without reset.** Worst headroom from MODE to the
  6.0 V floor is **3.49 ms ≥ 1.0 ms**, with V_bus at MODE **≥ 12.83 V**.
  While V_bus ≥ the floor, VBUCK is in its 3.391–3.509 V band and
  V_SYS ≥ 3.200 V (rail_e.out.md) > the 3.137 V supervisor maximum. After
  MODE the TPS61094 is in auto mode: bypass while VIN ≥ VOUT_REG + 0.1 V,
  boost from BT1 below that (SLVSFH6C §7.1), with the bypass and high-side
  switches blocking VOUT → VIN in boost (§7.3.1) [verify at P-BUF5]; boost
  output min 3.234 V > 3.137 V (frozen §14.3).
- **Minimum usable C_bulk for the transfer: 73 µF**; the 264 µF minimum
  has 3.6×. An end-of-life 211 µF still has 2.87 ms.
- **PF trip vs V_bus at MODE (revision 4).** These are two points: the
  latest PF trip is **12.97 V** on V_bus, before propagation; V_bus at
  MODE is that less the decay over the 0.1 ms PF → MODE delay,
  **12.83 V** at 264 µF (12.80 V at a 220 µF test part). The P-BUF5 limit
  on V_bus at MODE is **≥ 12.69 V** (12.80 V less 0.10 V measurement
  uncertainty [A]); the governing criteria remain the measured
  MODE → 6.0 V headroom ≥ 1.0 ms (≥ 2.83 ms modelled even at the
  12.69 V limit with 220 µF), no reset, persist and reserve. The 6.0 V
  floor, PF delay and transfer time stay [A] until P-BUF5 measures them.
- **Per-trigger transfer limits (revision 5).** The trigger is the first of
  PF, AC_OK (LOWPK) and PFB_OK to fall before RUN_ON_AC; each has its own
  timing limit and origin; the transfer criteria are common.

| Trigger | Timing origin | Model worst time to MODE | Model min V_bus at MODE | Model min headroom | Bench timing limit |
|---|---|---|---|---|---|
| PF | V_bus crossing the PF trip | 0.10 ms | 12.83 V | 3.49 ms | full interval V_bus crossing the PF trip → MODE ≤ 0.1 ms (input RC + comparator + gates; PF_OK falling first identifies the trigger); PF trip ≥ 12.97 V; V_bus at MODE ≥ 12.69 V |
| LOWPK | last qualifying peak | 22.08 ms | 15.25 V | 8.01 ms | peak → MODE ≤ 22.08 ms; V_bus at MODE ≥ measured PF trip |
| PFB | last qualifying peak | 63.00 ms | 18.63 V | 12.67 ms | peak → MODE ≤ 63.00 ms; V_bus at MODE ≥ measured PF trip |

  Common to all: headroom MODE → 6.0 V ≥ 1.0 ms, no reset, persist, reserve.
- **Radar exposure, hardware path from the last qualifying peak:**

| Loss | Firmware | Island off by | Radar exposure (bound) |
|---|---|---|---|
| Normal (ACS working) | OK or faulted | LOWPK 22.08 ms + 1 ms | **7.18 mJ** |
| ACS stuck | OK or faulted | PFB 63 ms + 1 ms (PF earlier when it comes first) | **19.90 mJ** |

- All of it is **bulk** energy: before MODE the TPS61094 is in forced buck
  and doesn't discharge BT1, and the island is on VBUCK, which BT1 can't
  feed (TPS61094 reverse block, [verify] at P-BUF5). The UI branch
  pre-MODE draw is ≤ 30.4 mJ (normal) and ≤ 86.7 mJ (ACS stuck, 63 ms at
  1.376 W), also bulk only.
- **Hold-up reserve: BT1 debit from the radar = 0 J, conditional on
  P-BUF5** (no BT1 discharge before MODE, BUF5-R1/R2; reverse block,
  BUF5-R3). **The frozen reserve
  stands (30.6 % at C_eff 7.8 F, R_path 0.25 Ω).** The frozen BT1 sequence
  (holdup_e2.py) charges the full stage load to the cell from AC_FAIL and
  credits no bulk energy, so the bulk tail doesn't enter it.
- **No hardware change is needed** (finding 1's fallback "smallest
  hardware cut" is not used). The 104.0 vs 103.6 mJ allowance discrepancy
  is moot.
- Bench evidence: P-BUF5 CR-3 rows and P-RAD4 (§8).

### 4.6 Degraded sessions

Firmware holds RADAR_EN low in any non-normal HU state and in L5. This is a
firmware obligation, not a hardware term.

## 5. BOM, cost and stock (cr3_radar.out.md §8)

| Ref | Part | Price @1 / @10 / @100 | Stock (date) | Alternate |
|---|---|---|---|---|
| U110 | **Acconeer A121-001-T&R** | 15.66 / 11.66 / 9.70 (Mouser) | Mouser 24,427; Digi-Key 16,151; LCSC C5828704 237 (2026-12-13) | none (single source; deep stock) |
| U111 | **ST STM32L431CBU6** UFQFPN48 | 6.37 / 5.16 / 4.21 (Newark) | Newark 24,774; Avnet 1,544; LCSC C915967 39 (2026-12-13) | STM32L431CBT6 LQFP48 (LCSC C277951 1,215) on a **second footprint** if CBU6 thins |
| U112 | TI TLV75518PDBVR | 0.54 / 0.373 / 0.29 (Mouser) | Mouser 7,122; LCSC C2877863 1,779 | multi-stocked |
| U113 | TI TCA9803DGKR | 1.29 / 0.938 / 0.751 (Digi-Key) | Digi-Key 5,427; Mouser 238; LCSC 315 | **TCA9802DGKR** (same pinout; Mouser 8,364, Digi-Key 3,112; 2026-12-13) |
| U114 | TI SN74LVC1T45DBVR | 0.082 / 0.082 / 0.066 (LCSC C7843) | 175k | — |
| U115 | TI TPS3808G01DBVR | 2.35 / 1.74 / 1.25 (Mouser) | Mouser 16,212 (Octopart 2026-12-13) [verify price breaks] | TPS3808G01DBVT (same part, 250 reel) [verify stock] |
| U116 | SN74LVC1G11DBVR | existing BOM line 30, qty 9 → 10 | — | existing |
| U117 | SN74LVC1G74DCUR (radar enable latch) | existing BOM line 28, qty 6 → 7 | — | existing |
| Y110 | ECS-240-8-36-RWN-TR 24 MHz 8 pF | 0.530 / 0.421 / 0.381 (Mouser) | Mouser 1,654; Verical 16,000 | YXC X322524MOB4SI (LCSC C70590, 273k) [verify load C] |
| R117, R118 | 0.5 Ω / 0.2 Ω 0402 sense links | in MISC30 | — | — |
| MISC30 | ~24 passives (decaps, C_T 470 nF, pulls, links) | — / 0.40 / 0.25 [E] | — | — |
| MISC31 | Laird Eccosorb JCS-Next 1.5 mm -SA, die-cut (ABS-P) | — / 2.00 / 1.00 [E] | ordering code and price by quote | none approved (Q-R12: V-0 or outside the flame argument) |
| **removed** U36 | EKMB1207112 PIR | −19.34 (p10) / −12.69 (p100) | — | **no footprint, no fallback** (EKMB1107112 dropped) |
| **removed** | option S 1.25 mm TO-5 spacer | 0 (not costed) | — | — |

**Cost, same estimator as the frozen BOM.** cr3_radar.py imports
`hardware/bom/tools/bom_totals.py` and runs its own code path on a patched
copy of bom-v0.csv (variant E): U36 removed; nine rows added; U116 added
to the existing SN74LVC1G11 line and U117 to the SN74LVC1G74 line; SMT joints 660 → 850; THT 30 → 27;
unique extended parts 84 → 90. That means p10 × 1.15 on the 2-board
minimum at qty 1/2 and p10/p100 × 1.05 at qty 10/100, exactly as the
frozen totals. The script self-checks the baseline against a171309.

| Qty | Baseline all-in (a171309) | CR-3 all-in | Delta / unit |
|---|---|---|---|
| 1 | 1020.86 | 1048.47 | **+27.61** |
| 2 | 603.19 | 617.00 | **+13.81** |
| 10 | 394.03 | 400.24 | **+6.21** |
| 100 | 295.39 | 301.74 | **+6.35** |

**Separate budget scenario (not in the totals):** the absorber has no
published price. If it can only be bought as a 305 × 305 mm sheet at about
$250 [E] per build, the deltas become +277.61 / +138.81 / +31.21 / +8.85.
Revision 3 adds U117 (one SN74LVC1G74 on the existing line, 8 SMT
joints): +0.87 / +0.44 / +0.40 / +0.33 against revision 2.

- The qty-1 and qty-2 deltas are mostly per-order extended-part fees and
  the 2-board minimum.
- This doesn't change the standing qty-2 gap to Stefan's $500 target
  (parts §14.8). These are a model, not a quote.
- **Dated distributor snapshots are not procurement approval.** Before any
  order: authorised-source check on the date of order, the Laird quote,
  the RSS licence (Q-R2), and the companion build and update-recovery
  gates (§7).
- The bench kit **XE125 (≈ $121)** is not in the unit cost and needs
  Stefan's approval (Q-R1).

## 6. Regulatory: gate H-RAD-REG (owner sign-off before any RF operation)

- **Owner sign-off (Stefan's decision, #8 7678969413).** Stefan owns the
  regulatory determination for the radio (Q-R4); the team does no
  regulatory analysis. **Gate H-RAD-REG:** before **any** RF operation
  of our own boards (powered bench, prototype or installed), Stefan's
  explicit go-ahead for the identified board revision is recorded on the
  issue. The earlier team-side criteria (a third-party applicability
  determination, a test path and a permit record) are withdrawn.
- **Background for the owner (facts, not a determination):** the A121
  carries Acconeer's FCC ID **2AQ6KA1201** / IC **24388-A121** (DS v1.8
  §9) [C], granted for Acconeer's tested configuration; our chin tab,
  ground, absorber and W1F radome differ from it, and the board also
  carries the S31's Wi-Fi, BLE and 802.15.4.
- **Firmware:** RADAR_EN is compiled out (**FW-RADAR-REG**) until the gate
  closes; the board then behaves as radar-absent (RADAR_EN low, bit 7
  ignored).
- **XE125:** a separately authorised Acconeer product. Feasibility work on
  it (if Q-R1 is approved) is kept separate from chip-down acceptance, and
  runs only as authorised for that product.
- **EU:** RED 3.1(b)/3.2 applies to the host product; Japan MIC is per DS
  [C]. **Host:** Part 15B / ICES-003 unintentional emissions as before; the
  companion and 24 MHz crystal add to the scan.
- No certification or authorisation is claimed here.

## 7. Firmware obligations (for #5, hw-firmware)

| ID | Obligation |
|---|---|
| FW-RADAR-REG | RADAR_EN compiled out until H-RAD-REG closes (§6: Stefan's recorded go-ahead). |
| FW-RADAR-EN | Drive GPIO56 RADAR_EN high only when RUN_ON_AC = 1 (fresh read per Q-FW-54), ≥ 1 s after power-up or the last AC return, CH13 > V_RL, not in an L5 or degraded session. Low on MODE = 1, L5, a degraded HU state and companion faults. **Arm sequence (U117 latch):** hold RADAR_EN low ≥ 1 µs; confirm SHED clear (fresh read per Q-FW-54) and the 1 s wait; then a rising edge. **ACK deadline (revision 4):** poll 0x52 every 50 ms; NACK while the island is off is expected and not a fault. The companion must ACK within **5.00 s of the edge** = max hardware hold-off 4.75 s (U115 may still be holding off, and firmware cannot read RADAR_ARM) + companion I²C-ready 0.20 s (FW-COMP) + one poll 0.05 s. The edge is only made with RUN_ON_AC = 1 already read, so the hold-off started no later than the edge and has ended by edge + 4.75 s. If RUN_ON_AC or SHED changes during a deadline, abandon the attempt without counting it and restart the sequence when the preconditions hold again. **Bounded recovery (revision 5; the radar is non-safety, so one generic rule replaces per-case brownout handling):** any ACK miss at the 5.00 s deadline, or any companion boot-count change not caused by a commanded reboot, triggers a recovery: **RADAR_EN low ≥ 10 ms, then a fresh edge with a new 5.00 s deadline**. At most **3 recoveries per rolling hour**; the next trigger raises **RADAR_FAULT** to HA, leaves RADAR_EN low and sets presence to **unknown** (thermostat control unaffected) until the hour window allows a recovery again or the device restarts. A commanded companion reboot (FW-RADAR-UPD, config reload) first records the expected new boot-count baseline, so it does not trigger recovery. **Bounded reboot wait (revision 6):** after the reboot command, NACKs and timeouts at 0x52 are ignored for up to **5.00 s** (the same ACK deadline, from the command). Recovery triggers only if there is still no ACK at that deadline, or the first ACK reports a boot count ≠ the recorded expected value. The wait ends at the first ACK; it never extends and is not renewed by further NACKs. After an S31 boot there is no stored baseline: the boot count in the first ACK after that boot becomes the baseline. Firmware never assumes the latch is clear; the recovery edge sets it from any prior state. After any LL_SHED or AC return the latch is clear (BRANCH_ON low): re-arm only through this sequence. (Hardware enforces the first-second hold-off, AC loss, brownout hold-off and SHED regardless, and a stuck-high RADAR_EN can't re-arm after a shed.) |
| FW-RADAR-VA | **Invariant (apply r3):** the panel/UI load (panel logic, RGB and backlight enables) is never on while the island can run anything above the AWAKE window (§4.2). **Every panel-load rise** (wake, and any later increase) needs either (i) RADAR_EN read back low for ≥ 1 ms (EN_LDO low; the LDO input current stops, so the island is physically off), or (ii) a **fresh AWAKE-applied ACK**: a companion status read that reports AWAKE applied, carries the current boot count (the baseline recorded at the last edge or commanded reboot) and echoes the sequence number of the S31's latest command. On wake the S31 sends AWAKE and waits ≤ **T_VA_ACK 50 ms** [E] for (ii); without it, it drops RADAR_EN, waits 1 ms and raises the panel with the radar off (presence `unknown`; FW-RADAR-EN recovery restarts the radar later). **Invalidation:** a NACK, a boot-count change, a status other than AWAKE or a newer command voids (ii); with the panel on, the S31 re-reads the status at ≥ 5 Hz and on invalidation drops RADAR_EN within 10 ms. **Companion safe start:** after any reset or brownout the companion boots in **IDLE** (A121 off or hibernated, no frames, ≤ the AWAKE window) and leaves IDLE only on command; with the panel on the S31 commands only AWAKE, so a companion restart, a recovery edge or a commanded reboot with the panel on can't produce a DARK frame. **Going dark:** every panel-load enable off, wait ≥ **20 ms** [E] (panel rail and backlight discharge; P-CAP4-R measures it), then command DARK. **Scoring:** the AWAKE schedule's one frame per second is inside the AWAKE window (12.9 mW), not a DARK overlap; an overlap is a DARK-schedule frame (companion frame log) while any panel-load enable is high. Tested in P-CAP4-R, P-CAP3-R and RAD-VA1…VA5. A hardware interlock (backlight enable gated by ¬EN_LDO ∨ a companion LP pin) is offered to the lead, not applied. |
| FW-RADAR-ACF | RADAR_EN low ≤ 22 ms after AC_FAIL (Q-R5), tested in P-RAD4. Defence in depth only: the AC-fail bound (§4.5) credits the hardware path, not this drop. |
| FW-RADAR-L5 | While the radar is on, read CH13 at least every 100 ms; drop RADAR_EN at CH13 ≤ 1.16 V. At wake with CH13 ≤ 1.16 V, keep it low before enabling U90. No RADAR_EN rising edge for the rest of an L5 session or after a radar-attributed LL_SHED in the session. |
| FW-RADAR-AVG | Read the companion's self-reported duty and frame counts at ≤ 1 Hz. If the schedule exceeds the §4.1 rates for > 60 s, reload the config or power-cycle. |
| FW-RADAR-WAKE | Treat 165 bit 7 RADAR_WAKE as an approach event under the UX rules (60 s cap, night rule, alert override), only when RADAR_EN = 1 and READY has been read since the enable. Write WAKE_ACK after acting on it. A stale 165 read (Q-FW-54) ignores RADAR_WAKE; it never wakes. |
| FW-RADAR-PRES | Read the presence block at ≤ 1 Hz and publish `occupancy` to HA with the hold; publish `unknown` while RADAR_FAULT is set or the radar is off by rule (L5, degraded session, AC loss). It replaces the PIR occupancy entity: same entity ID, source radar. |
| FW-RADAR-CAL | Empty-room calibration (zone mask and thresholds) from HA, stored on the S31 and pushed to the companion at each enable. |
| FW-RADAR-I2C | Companion at 0x52. A NACK or timeout once armed and ACKed, outside a bounded reboot wait (≤ 5.00 s after a commanded reboot, FW-RADAR-EN), is an ACK miss: it goes through the FW-RADAR-EN bounded recovery (RADAR_EN low ≥ 10 ms, fresh edge, 5.00 s deadline, ≤ 3 per rolling hour, then RADAR_FAULT). |
| FW-RADAR-UPD | The companion image is versioned with the S31 image. Before any commanded companion reboot (update, config reload), record the expected boot count (current + 1) as the new baseline, so the reboot is not counted as a recovery trigger; then the bounded reboot wait applies (NACKs ignored ≤ 5.00 s from the command; recovery only on no ACK at 5.00 s or boot count ≠ expected). For an update the wait starts at the bootloader's final jump/reset to the application, not at the start of the write. Update over I²C through the STM32 ROM bootloader [verify AN2606]; a failed update leaves the bootloader reachable (the ROM can't be overwritten); SWD at service. |
| FW-COMP | Companion firmware (new; #5 or a new issue): built from the XM125 SDK sources plus RSS, pinned toolchain, reproducible CI build. Smart presence with the interleaved PRESENCE/WAKE schedule of §4.1, register map, RADAR_WAKE latch (≥ 40 ms, WAKE_ACK, 2 s auto-clear), READY register, a boot-count register (incremented at every companion POR), **I²C slave answering at 0x52 within 0.20 s of island power-up** (before A121 calibration; FW-RADAR-EN deadline), A121 hibernate in AWAKE, and the §3.4 rejection. RSS licence to check (Q-R2). |
| FW-PIR-MIGRATE | Remove the PIR_OUT input on GPIO56 and the PIR occupancy source; any fixture or test that toggles PIR_OUT is replaced by the radar register-level fixture. |

## 8. Bench additions (proposed; Gate 2b)

Two classes, kept separate:
- **F-RAD (feasibility, XE125, optional):** preset ranges, LP Wakeup range
  and current, coupon pre-screen. Only if Q-R1 is approved, and only as
  authorised for the XE125. **Not acceptance.**
- **P-RAD (acceptance, chip-down assembly):** on our boards with the W1F
  face, ABS-P and back plate, **only after H-RAD-REG closes**.

| ID | Test | Fixture and method | Pass |
|---|---|---|---|
| P-RAD1 | radome loss and coupons | coupons printed on the X1C in the actual black PC FR spool: **W1F at t 1.40 / 1.48 / 1.56 / 1.64 mm**, W0 flat-chin control, W2 optional; **plus a dye-black, carbon-free PC coupon set** (FR grade [verify], same four t; UX #8 7678734022), run in the same session so it is the first fallback if the carbon-black spool fails, tried before any natural or white insert; jig holds the coupon over the A121 at precision spacers d1 7.34 / 7.90 / 8.43 mm (the §2.2 range); trihedral corner reflector at 1.0 m on axis in an absorber-lined bay; 20 frames × 5 repositionings per coupon; loss vs no coupon | the selected t has two-way loss **≤ L_R 4.9 dB** at all three d1; report εr and tanδ fitted for both materials. If the carbon-black spool fails, the dye-black carbon-free coupon is the fallback; a natural or white insert (a visible light patch on the face, rejected by UX) is not an approved fallback and needs a lead decision. **Bevel coupon (Q-ID-R1):** W1F at the selected t with the 1.2 mm bottom bevel of option C, in the spool that passed, same jig, d1 and reflector; it must meet the same ≤ L_R limit at all three d1 before the 1.2 mm bevel is adopted, otherwise the bevel stays out of the Ø18 zone. **E/H axis cut (apply r3; H-RAD; closes the E-plane [verify] unless Acconeer confirms it first):** no coupon, same absorber-lined bay, corner reflector at 1.0 m, device on a rotary stage turned about the A121 centre in two orthogonal cuts (the board-y, vertical, cut and the board-x, horizontal, cut), −45° … +45° in 5° steps, 20 frames per point; report both two-way −3 dB widths. The axis is identified only if the cuts differ by ≥ 6° [E] (Acconeer 53° vs 65°): the narrower cut is the E-plane. If it is horizontal, the §2.1 aperture check is rerun with the 65° plane vertical and mechanical is told before H-RAD closes; if the cuts differ by < 6°, the axis stays [verify] and goes to the lead |
| P-RAD2 | front/back isolation and wake boundary | **(a) controlled two-way:** reflector at 0.4 / 0.7 / 1.0 / 1.5 m in front, then the device rotated 180° on the wall-plate fixture and the same reflector behind it, **no-wall and with a stud-wall section** (wall two-way loss measured separately with the same reflector); **(b) strong-rear / weak-front:** rear reflector +3 dB stronger at 0.4 m vs front at 1.5 m; **(c) behavioural:** trajectories T1 front straight approach, T2 front oblique 45°, T3 front walk-up-and-stop, T4 rear straight toward the wall, T5 rear walk-along the wall at 0.4 m, T6 rear walk-up-and-stop; **informative (reported, not scored; UX #8 7678734022):** T7 side approach along the wall 0.5 m out, front side (report the cone-entry point, time to WAKE by approach or dwell after stopping, or no WAKE), and T8 pet-height trajectory (front straight approach with a pet or a pet-sized phantom, body centre ≤ 0.3 m above the floor; report the WAKE rate per 50 trials; input to Q-R6); start history ≥ 3 m away and ≥ 10 s still; timer origin a light gate at 1.5 m; approach and dwell branches scored separately | **Path N (nominal acceptance):** (a) **no-wall ≥ 36.9 dB** and **with-wall ≥ 27.1 dB** two-way isolation, separately; (b) no WAKE; (c) per branch ≥ 50 trials: front WAKE ≥ 48/50 within 0.5 s (approach) or 2.0 s (dwell) of the origin; rear **0/50** per wall condition (≤ 6 % at 95 % confidence, rule of 3). **Path F (ruled wake-rule fallback, H-CR3-ISO):** **Path F entry (apply r3):** any Path N rear-side miss enters Path F: an (a) isolation shortfall in either wall condition, a WAKE in (b) (a (b)-only miss with (a) met included), or a rear WAKE in T4–T6. Each missed item is **recorded on the issue as a miss** with its measured value ((a) dB shortfall per wall condition; (b) WAKE count and range; rear WAKE count per set) and stays a miss. A front-only miss in (c) (front WAKE late or missing) does not enter Path F: it fails P-RAD2 and goes to the lead. The fixture, board revision and coupon are recorded with it (Path F does not re-score (a)). The tighter wake rule (minimum wake range 0.5 m and/or approach plus dwell) is applied in firmware: **Path F wake rule (firmware; parameters recorded):** F-R raises the §3.3 range-window floor from 0.4 m to 0.5 m, so detections nearer than 0.5 m are rejected; it does not wait for the person to reach 0.5 m, so it adds no latency to a front approach entering at 1.5 m. F-C adds, after the §3.3 approach criterion, a confirmation dwell **T_c ≤ 0.30 s** in the window (≥ 3 frames at 12 Hz). Front approach deadline = the Path N 0.5 s + T_c: **0.5 s with F-R alone, ≤ 0.8 s with F-C** (the 0.8 s in the lead's ruling #8 7678888921 is 0.5 s + T_c max); the dwell branch stays 2.0 s (its 1.5 s hold already exceeds T_c). Then (b) and T1–T6 are rerun at the same trial counts (≥ 50 per branch per wall condition). Path F passes only with **0 rear or through-wall screen wakes** in (b) and in every T4–T6 set per wall condition, and front WAKE ≥ 48/50 within **0.5 s + T_c (≤ 0.8 s)** (approach) or 2.0 s (dwell) of the 1.5 m origin. On both paths PRESENCE through the wall stays allowed and is not scored; there is no hardware change and rear wake is never accepted. No front-only claim before Path N or Path F passes. T7 and T8 are reported, with no pass limit |
| P-RAD3 | state power and tab power | island current at R117 and tab current at R118 (Kelvin, ≤ 3 % uncertainty); VBUCK 3.391 and 3.533 V; 0 / 25 / 40 °C; DARK and AWAKE schedules as §4.1 (duty logged by the companion); 10 s and 60 s averages; peaks in 10 µs and 1 ms windows | 60 s averages DARK **≤ 17.18 mW**, AWAKE **≤ 2.96 mW**; **tab ≤ 10 mW** (R118 × 1.8 V); 1 ms peak ≤ 88 mA; report the 10 µs peak |
| P-RAD4 | gating | distinguish *commanded* (RADAR_EN), *armed* (RADAR_ARM), *latched* (U117 Q) and *actual island off* (1.8 V < 0.1 V): first second with RADAR_EN forced high from reset; RUN_ON_AC low; LL_SHED; V_SYS brownout and return (both S31-reset and no-S31-reset cases, see RAD4-S5/S6); AC_FAIL with the firmware drop disabled (hardware path) and enabled; AC loss with the ACS forced stuck; hung companion (SDA held low); I²C and RADAR_WAKE pin currents while off; WAKE latch with one missed 165 poll. Timing origin for AC loss: the last qualifying peak (scope trigger on the bus crest before the loss). Island energy integrated across R117 | island off for ≥ 1.0 s after RUN_ON_AC rises with RADAR_EN high; island off ≤ 1 ms after EN_LDO low; **island off ≤ 23.1 ms (normal) / ≤ 64 ms (ACS stuck) after the last qualifying peak with the firmware drop disabled, energy ≤ 7.18 / 19.90 mJ**; firmware drop ≤ 22 ms after AC_FAIL; after AC return with RADAR_EN held high the island stays off until a new edge; bus released and recovered after a hung companion; off-state pin current ≤ 10 µA each; bit 7 reads 0 while off; a WAKE is seen after a missed poll; the healthy sequences below pass |
| P-RAD5 | false triggers | empty room 3 × 24 h after calibration, HVAC cycling with a curtain in the supply airflow; door slam and duct thump 20× each | false WAKE 0 in 72 h and 0/40 thumps; false PRESENCE ≤ 1 episode and ≤ 10 min per 24 h |
| P-RAD6 | presence sensitivity | seated still person at 2 / 3 / 5 m, 10 min each; sleeping person (bedroom geometry); pet; person behind a stud wall at 1 m; each 5 trials | PRESENCE held for the whole dwell in ≥ 4/5 trials at 2 and 3 m; 5 m and through-wall reported; hold drops within 10 min + 30 s of leaving |
| TH-RAD | heat on the temperature reading | TH2 chamber, paired 2 h radar-on (DARK schedule) / 2 h radar-off dwells × 3 pairs; tab power measured in the same run (P-RAD3 method) | mean SHT45 offset difference ≤ 0.05 °C [E] |

**P-RAD4 healthy sequences at the hold-off corners (revision 4).** U115
C_T fitted so the **measured** t_D is at the low corner (1.24–1.30 s) on
one board and at or above the high corner (≥ 4.75 s) on another;
companion firmware build with its I²C-ready time padded to 0.20 s.
Production firmware (FW-RADAR-EN rule, 5.00 s ACK deadline), logged
RADAR_EN, RADAR_ARM, U117 Q, island 1.8 V, ACK time and recovery/RADAR_FAULT
counters. 20 trials per case per corner.

| Case | Sequence | Pass |
|---|---|---|
| RAD4-S1 cold power-up | AC applied from off; firmware arms at its 1 s point | island off until RADAR_ARM high; ACK on the **first** attempt within 5.00 s of the edge; 0 recoveries, no RADAR_FAULT |
| RAD4-S2 AC return | AC removed ≥ 2 s (persist), then restored; firmware re-arms | as S1, edge to ACK ≤ 5.00 s; island off from AC loss until RADAR_ARM high after return |
| RAD4-S3 DU8 recovery | LL_SHED induced, DU8 clears SHED, firmware re-arms | island off from the shed; ACK on the first attempt; 0 faults (hold-off not restarted, so ACK ≤ 0.25 s after the edge) |
| RAD4-S4 edge late in hold-off | firmware edge made at RADAR_ARM low corner − 10 ms and at high corner − 10 ms | ACK within 5.00 s of the edge; 0 recoveries |
| RAD4-S5 brownout while running | radar armed and ACKed; V_SYS dipped to 2.9 V for 50 ms with AC present, no shed; repeat with only U115 SENSE pulled low (V_SYS above the S31 supervisor) | island off for the measured hold-off; afterwards the radar is running again, either through the boot after an S31 reset or through **one** bounded recovery (boot-count change), ACK ≤ 5.00 s after the recovery edge; no LL_SHED; ≤ 1 recovery counted; no RADAR_FAULT |
| RAD4-S6 brownout during a pending ACK | **Pending-ACK fixture (revision 7):** without it the ACK arrives by about 1.55 s, so the 4.5 s point can't be reached. An open-drain pull-down on the companion NRST test pad (fixture-side 2N7002 or equivalent, drain to the pad, source to GND, gate from a delay generator triggered on the RADAR_EN rising edge; or a jumper to GND for the manual run). It only sinks; it never drives the pad high and supplies no current, so it can't back-power the island (§1.2 SWD note; a debugger halt is allowed instead only with the debugger on target-sense supply, not powering the target). NRST is asserted before the edge and **held low through the injection; released ≥ 10 ms after the dip ends** (V_SYS or U115 SENSE back above its threshold). The companion can't ACK while NRST is low, so the ACK is pending by construction. Scope RADAR_EN, NRST, V_SYS, U115 SENSE, the S31 reset, island 1.8 V and SDA; log every 0x52 poll. Inject the V_SYS dip (S31 resets) and the U115-SENSE-only dip (no S31 reset) as in S5, at 0.5 s and at 4.5 s after the edge | NRST low and a 0x52 NACK on the last poll before the injection are both on the record, or the trial is void. **S31 reset trials:** the original edge and its deadline are lost with the reset and are not scored; scoring starts at the new boot: firmware holds RADAR_EN low through the first second, makes a new edge, and ACK arrives ≤ 5.00 s after that new edge; the boot-count baseline is the first ACK after the S31 boot; 0 recoveries counted; no RADAR_FAULT. **No S31 reset trials (SENSE only):** hold-off restarts; ACK by the original 5.00 s deadline, or else exactly one recovery (RADAR_EN low ≥ 10 ms measured, fresh edge, new 5.00 s deadline) and then ACK; ≤ 1 recovery counted; no RADAR_FAULT. ≥ 3 trials per injection point and dip type |
| RAD4-S7 commanded reboot | firmware commands a companion reboot (config reload and FW-RADAR-UPD update) 10 times in an hour; 0x52 polled every 50 ms through each outage (log every poll result); repeat once with the companion held in reset for 6 s after the command, and once with the companion boot count forced to expected + 1 | baseline recorded before each command; NACKs during the outage logged but ignored; **0 recoveries counted**, no RADAR_FAULT, ACK ≤ 5.00 s from each command; presence resumes after each reboot. Held 6 s: exactly one recovery at the 5.00 s deadline. Boot count ≠ expected: exactly one recovery |
| RAD4-S8 recovery limit | companion held in reset (NRST low) after ACK | recoveries 1–3 each with RADAR_EN low ≥ 10 ms and a 5.00 s deadline; the 4th trigger within the rolling hour raises RADAR_FAULT to HA, RADAR_EN stays low, `occupancy` = unknown; thermostat control and the UI unaffected; recovery resumes after the window allows |

QB4-R2 / QB4-R3 (stuck-high RADAR_EN through DU8; edge while shed) are
unchanged and still required.

These replace **P-PIR1**. P-CAP4 adds the radar schedule and
t_loop ≤ 19 ms (applied as row **P-CAP4-R**, normal runs, in the bench
v9.0 delta) and P-CAP3 adds the UI-branch faults with the radar running
(row **P-CAP3-R**); both are required for H-RAD.

**P-QB4 additions (radar cases).**

| Case | Setup | Pass |
|---|---|---|
| QB4-R1 radar on into L5 | firmware fault: radar left on (deliberate edge) as CH13 falls into L5 | ≤ 1 LL_SHED attributed to the radar; island off within 1 ms of BRANCH_ON low; no further RADAR_EN edge in the session |
| **QB4-R2 stuck-high through DU8** | RADAR_EN forced high (GPIO overridden) through the shed: LL_SHED, then DU8 clears SHED (BRANCH_ON high), then ≥ 10 s more with RADAR_EN still high; log BRANCH_ON, U117 Q, EN_LDO, island 1.8 V and LL_SHED | island stays off (1.8 V < 0.1 V) from the shed through DU8 clear and the following ≥ 10 s; U117 Q stays low; **no further LL_SHED**; then RADAR_EN low ≥ 1 µs and high again turns the island on (deliberate re-arm works) |
| QB4-R3 edge while shed | RADAR_EN toggled low → high while SHED is set (BRANCH_ON low), then SHED cleared with RADAR_EN high | island stays off; Q low after SHED clears (the edge during CLR̅ is ignored) |

**P-BUF5 additions (CR-3 rows; Q-R9).**

| Case | Setup | Pass |
|---|---|---|
| BUF5-R1 transfer, low line | 17.5 VAC through 5 Ω, C_bulk a measured 264 µF or less (a 220 µF test part allowed), V_SYS at max load, UI branch held at the U90 backstop (throttle loop open), RADAR_EN forced high with the radar at its peak schedule; AC removed at a crest; ACS normal, then forced stuck. Scope PF, AC_OK, PFB_OK, RUN_ON_AC/MODE, V_bus, VBUCK, V_SYS, BT1 current; trigger = the first of PF / AC_OK / PFB_OK to fall before RUN_ON_AC | **Trigger-specific timing (revision 5, per the per-trigger table in §4.5):** **PF-triggered** (PF_OK falls first; that only identifies the trigger, it is not the timing origin): PF trip ≥ 12.97 V on V_bus (slow falling ramp ≤ 1 V/s, before propagation), measured first on the same board; then on the transfer trace **full interval from V_bus crossing that measured PF trip to MODE ≤ 0.1 ms**, read between the V_bus and RUN_ON_AC/MODE channels so the input RC, the TLV7034 delay and the gates are all inside it (modelled full value 0.1 ms = 3 µs comparator + ≤ 100 µs RC [A] + ns gates; the limit stays 0.1 ms), V_bus at MODE ≥ 12.69 V. **LOWPK-triggered:** last qualifying peak → MODE ≤ 22.08 ms, V_bus at MODE ≥ the measured PF trip. **PFB-triggered:** last qualifying peak → MODE ≤ 63.00 ms, V_bus at MODE ≥ the measured PF trip. **Common to every trigger:** VBUCK ≥ 3.391 V at MODE; bus headroom MODE → 6.0 V **≥ 1.0 ms** measured; no RESET̅ and V_SYS ≥ 3.15 V throughout; no BT1 discharge current before MODE (condition for the 0 J cell-debit claim); persist then completes and reserve per BUF5-R4. At 17.5 VAC every modelled corner is PF-triggered |
| BUF5-R2 transfer, high line | as R1 at 33 VAC through 0.5 Ω, 396 µF (or the largest part), ACS normal then forced stuck, at the high (0.668 W) and low (2.508 W) pre-loss loads | as R1, applying the limit of whichever trigger the trace shows first: the model has LOWPK with the ACS working, **PFB at 63.00 ms (V_bus 18.63 V at MODE, headroom 12.67 ms)** with the ACS stuck at the high pre-loss load, and PF (V_bus PF-trip crossing → MODE ≤ 0.1 ms, 12.87 V) with the ACS stuck at the low pre-loss load; island energy ≤ 19.90 mJ; common criteria as R1 |
| BUF5-R3 reverse block | MODE = 1, VBUCK collapsed (buck disabled), BT1 charged, V_SYS loaded | VBUCK reverse current from V_SYS ≤ 10 µA (TPS61094 §7.3.1 [verify]) |
| BUF5-R4 reserve | after R1 and R2, run the persist sequence | persist completes; measured true reserve ≥ 25 % (M1 bench criterion) |

## 9. PIR removal: touch list (apply commit only, after approval)

Inventory by case-sensitive grep for `PIR`, `EKMB` and `option S` at
a171309. **Operative** rows change behaviour or numbers; **history** rows
keep the text and add a "superseded by CR-3" note.

| File | Section / ID | Kind | Change |
|---|---|---|---|
| interface-contract.md | header and changelog (v0.8i–v0.8l PIR entries) | history | keep; add a v0.9 CR-3 entry |
| interface-contract.md | §1 assemblies "PIR and ALS are on tabs" | operative | → "radar (A121) and ALS" |
| interface-contract.md | §2 F-table **B17** "PIR tab" | operative | → radar tab: same outline x +25 … +37, down to y −50.3; A121 centre (+31, −45.1), E-plane vertical |
| interface-contract.md | §2 **B3** / §6 **B18** ALS "mirror of the PIR" | operative | → "mirror of the radar"; x unchanged (F6 ±31); ALS y stays −46.05 unless UX/mechanical move it |
| interface-contract.md | §2 **F6** ±31 note; **F10** PIR exposure | operative | PIR → radar at +31; F10 → W1F radome (§2.4) |
| interface-contract.md | §2 **F8** / §6 heat-source list | operative | add the radar island (LDO, MCU) in F8; tab ≤ 10 mW |
| interface-contract.md | §6 **PIR tab B17** row (lens envelope, exposure, option S/M, opening Ø 15.6) | operative | **delete**; A121 row, W1F and ABS-P |
| interface-contract.md | §7 height zones | operative | tab front height 10.9 mm PIR apex → 0.899 mm |
| interface-contract.md | §8 radio | operative | A121 60 GHz intentional radiator; H-RAD-REG |
| interface-contract.md | §11 electrical limits; line cap; DU6; AC-fail rows | operative | radar island limits (§4), V_RL rule, FW-RADAR-ACF |
| interface-contract.md | §12 status bits | operative | **bit 7 spare → RADAR_WAKE** |
| interface-contract.md | §12 open items: Q-M7 PIR depth, PIR apex, **option S handoff**, PIR pattern / pin order | operative | delete; add the W1F and ABS-P handoff |
| interface-contract.md | §12a holds | operative | add H-RAD (P-RAD1–6, TH-RAD) and **H-RAD-REG** |
| parts-selection.md | §1 "Proximity / occupancy \| PIR" row; Q-E4 EKMB1207112 row | operative | → A121 + STM32L431 (alternates §5) |
| parts-selection.md | §14.7 E pin map **GPIO56 PIR_OUT** (line 2193) and **§3.9.3 map** (line 727 "56 / 57 PIR_OUT / RECOVERY_BTN") | operative | GPIO56 → RADAR_EN (out, 10 k down) |
| parts-selection.md | §4 option D map (line 1208 "39 PIR_OUT") | operative (fallback) | **D fallback policy:** if option D is ever revived, its GPIO39 becomes RADAR_EN and RADAR_WAKE uses a 165 spare; no PIR in any variant |
| parts-selection.md | §14.8 cost | operative | + CR-3 delta (§5) |
| parts-selection.md | §28, §29, §30 (PIR black lens, re-selection, exposure, option S) | history | mark **superseded by CR-3** |
| bom-v0.csv | line 45 **U36** (incl. the option S spacer assembly note) | operative | delete; add U110–U115, Y110, MISC30, MISC31; line 30 qty 9 → 10 (U116); line 28 qty 6 → 7 (U117) |
| bom_totals.py | THT_JOINTS_PER_UNIT comment "PIR"; SMT_JOINTS_PER_UNIT e | operative | 30 → 27; 660 → 850 |
| bench plan P-BUF5, P-QB4 | AC-fail transfer; DU8 recovery | operative | add BUF5-R1…R4 and QB4-R1…R3 (§8) |
| bom/evidence pir-*.md, findchips/jlc json | PIR evidence | history | keep as dated evidence |
| deltas/bench-plan-v8.8-buffer-delta.md | **live P-PIR1 row** (line 30, consistency key bench88) | operative | replace with P-RAD1…6, TH-RAD; retire the bench88 P-PIR1 check |
| deltas/bench-plan-v8.9-rework-delta.md | P-PIR1 (lines 79–82, 130) | operative | → P-RAD references |
| energy-buffer.md | §9 **Q-W6 PIR**, rows 113/124/139/280/459–479/500, wake sources (524), 555–556 | operative | → radar; DARK load 17.18 mW on VBUCK |
| buffer.py / buffer.out.md | `"PIR"` load (6 µA) in DARK | operative | → `"RADAR"` 4.862 mA at VBUCK (not on the store) |
| round5.py / round5.out.md | PIR mentions (lines 863/896/915; 401/405) | operative | re-run with the radar load or note it as off-store |
| consistency.py / .out.md | checks 6n, 6o, 6p (PIR MPN, envelope, F6 PIR coordinates, option S) and their plants | operative | retire; make the 6s CR-3 checks live |
| firstsec.py | dropout cases | Gate 2b (H-CR3-FS) | add sub-63 ms dropouts with the radar load (Q-R11, ruled a Gate 2b schematic item) |
| ux-direction.md | §3.3 "Approach at 1–2 m (far-field, PIR class)" (line 396) | operative (hw-ux owns) | marked superseded by CR-3 at the apply; hw-ux rewrites it → "≤ 1.5 m, in front only (radar WAKE)" |
| power-architecture delta v7.8 (line 20) | PIR standby mention | history | superseded note |
| mechanical-concept.md, `mechanical/` (hw-mechanical owns) | B17 PIR boss, Ø 15.6 countersink, option S, F10 exposure stack, `pir_*` params, `section_CC_PIR` | operative (mechanical) | mechanical replaces with `rad_*`, W1F, ABS-P, bevel 1.2 |
| v1.9 chin renders and front 3/4s | PIR visible | history | superseded for the chin; re-render after the CAD update |
| firmware (#5) and fixtures | PIR_OUT input, PIR occupancy entity, PIR walk fixture | operative | FW-PIR-MIGRATE (§7) |

## 10. Questions (Stefan / lead)

| ID | Question | Status / proposed answer |
|---|---|---|
| **Q-R1** (Stefan) | Approve an XE125 bench kit (~$121) for F-RAD feasibility (ranges, LP Wakeup, coupons) before layout? | open; yes proposed; no purchase until approved |
| **Q-R2** (Stefan) | Accept a second firmware image (STM32 companion) and Acconeer's closed RSS library in an open-source project? | **accepted** (Stefan, recorded at #8 7678969413); RSS licence terms still to read [verify] |
| Q-R3 | Tab heat cap | **ruled:** ≤ 10 mW, measured by P-RAD3 (R118) and TH-RAD |
| **Q-R4** (Stefan) | Radio approval (FCC/ISED) before any RF operation of our boards | **decided (#8 7678969413):** Stefan owns the regulatory determination; H-RAD-REG is an owner sign-off (his recorded go-ahead before the first RF operation of our boards); no team-side regulatory analysis |
| Q-R5 | AC-fail exposure | **ruled:** firmware drop ≤ 22 ms + RUN_ON_AC hardware path |
| **Q-R6** (Stefan / UX) | A pet approaching within 1.5 m can wake the screen (rate-limited). OK? | **decided (#8 7678969413):** pets count as presence, no pet classification; an occasional pet screen wake is acceptable; P-RAD2 T8 stays report-only |
| Q-R7 | Radome | **ruled:** W1F; electronics accepts d1 outside the band with L_R 4.9 dB worst (§2.2) |
| Q-R8 | 165 bit 7 | **ruled:** yes; bit 5 stays with H-PFBIO |
| Q-R9 | AC-fail bulk and transfer with the hardware-only radar draw | **closed by analysis (revision 3, §4.5):** headroom ≥ 3.49 ms vs 1.0 ms at the worst corner, no reset, BT1 debit 0 J (conditional on BUF5-R1…R3), reserve 30.6 % unchanged; no hardware change. The 103.6 / 104.0 mJ allowance comparison is withdrawn. Bench: BUF5-R1…R4 (PF trip ≥ 12.97 V and V_bus at MODE ≥ 12.69 V as separate limits), P-RAD4 |
| **Q-R10** (lead) | If P-RAD2 can't reach the no-wall 36.9 dB (likely hard), which option: larger window minimum, ABS-T, or accept wake through an open doorway/glass? | **ruled (#8 7677786378):** tighten the wake rule (min 0.5 m and/or approach + dwell), no hardware change; H-CR3-ISO |
| **Q-R11** (lead) | firstsec.py extension for sub-63 ms dropouts with the radar; the bound here uses the worst modelled return (15.01 / 15.89 VA) | **ruled (#8 7677786378):** Gate 2b schematic item; H-CR3-FS |
| **Q-R12** (lead) | Absorber: accept JCS-Next with UL 94 V-0 "pending" until the UL file is found, fallback MMI (V-1)? Price/ordering code need a Laird quote | **ruled (#8 7677786378):** V-0, or the absorber moves outside the enclosure-wall flame argument; UL, price and ordering code at Gate 2b; H-CR3-ABS |

## 11. Resolution index (review #8 7677305751, Q-R7, review #8 7677798275, 7678063186, 7678173464, 7678268007 and 7678333052)

| Item | Where | Resolution |
|---|---|---|
| F1 rail/state arithmetic | §4.1–4.5 | interleaved per-frame schedule with I_base = 0; schedule-independent 200 ms window bound and t_loop ≤ 19 ms; L5 entry with the radar quiescent (V_RL 1.16 V, ≥ 1.04 s slew vs ≤ 123 ms); FW-RADAR-ACF operative; AC fail superseded by R3-F1 (hardware path 7.18 / 19.90 mJ, bulk only); DU6 nominal 0 J vs ≤ 1 shed fault case (latch per R3-F2) |
| F2 first-second lockout and off paths | §1.2, §4.3, P-RAD4 | TPS3808 hold-off ≥ 1.24 s in hardware; reset defaults and levels table; TCA9803/LVC1T45 off-path; hung companion; WAKE latch ≥ 40 ms with WAKE_ACK; P-RAD4 commanded/armed/actual |
| F3 P-RAD2 boundary | §3.3, P-RAD2 | separate no-wall 36.9 / with-wall 27.1 dB limits; controlled two-way and strong-rear cases; trajectories, origin, start history and per-branch scoring; no front-only claim before pass; Q-R10 |
| F4 bench criteria | §8 | windows, corners, uncertainty; tab power via R118; paired TH-RAD; coupon, empty-room and presence protocols; F-RAD vs P-RAD |
| F5 ref-des, touch list, cost | §1.2, §5, §9 | U110–U117, Y110, R117/R118, MISC30/31; live P-PIR1 (bench88), §3.9.3 and §4 maps, D fallback policy, firmware/fixture migration, history rows; bom_totals code path with baseline self-check |
| F6 regulatory | §6 | H-RAD-REG before any RF operation, now an owner sign-off (#8 7678969413); FW-RADAR-REG; XE125 separate |
| Q-R7 1 rotation and centre | §2.1 | E-plane vertical, (+31, −45.1 ± 0.1); no floor relief [verify E-plane axis] |
| Q-R7 2 W1F | §2.2 | accepted; worst-phase L_R 4.9 dB |
| Q-R7 3 absorber | §2.3 | JCS-Next 1.5 mm -SA; −70 … 177 °C; UL 94 V-0 pending; ABS-T optional |
| Q-R7 4 heights | §2.1 | A121 seated 0.771–0.899; tab-back ≤ 0.6 |
| Q-R7 5 black PC risk | §2.2, P-RAD1 | coupons 1.40/1.48/1.56/1.64 + W0 control in the black PC FR spool |
| **R3-F1** Q-R9 bulk margin (#8 7677798275) | §4.5, §8 P-BUF5 / P-RAD4 | crest-start bulk decay at the full coincident draw (4.857 W), 264/396 µF and 211 µF EOL, three line corners, both pre-loss loads, LOWPK / PFB / PF timing from the last qualifying peak; worst headroom 3.49 ms ≥ 1.0 ms, V_bus at MODE ≥ 12.83 V, C_bulk min 73 µF; radar 7.18 / 19.90 mJ, BT1 debit 0 J, reserve 30.6 % unchanged; firmware drop not credited; no hardware change; BUF5-R1…R4 |
| **R3-F2** stuck-high RADAR_EN after a shed (#8 7677798275) | §1.2, §4.4, §7, §8 P-QB4 | U117 SN74LVC1G74 enable latch, CLK = RADAR_EN, CLR̅ = BRANCH_ON; DU8 clear makes no edge, so the radar stays off; re-arm only by a deliberate edge (FW-RADAR-EN sequence); DU6 ≤ 1 radar shed per edge, 0 from stuck-high; QB4-R2 and QB4-R3 |
| **R4-F1** PF trip vs V_bus at MODE (#8 7678063186) | §4.5, §8 BUF5-R1/R2, cr3_radar.out.md §4 | PF trip ≥ 12.97 V (before propagation) and V_bus at MODE ≥ 12.69 V (model 12.83 / 12.80 V less 0.10 V uncertainty) are separate limits; headroom ≥ 1.0 ms, no reset, persist and reserve govern; 0 J cell debit conditional on BUF5-R1…R3; key CR3-VMODE-BENCH-V |
| **R4-F2** ACK origin and brownout rule (#8 7678063186) | §1.2, §7 FW-RADAR-EN / FW-RADAR-I2C / FW-COMP, §8 P-RAD4 | ACK deadline 5.00 s from each edge = max hold-off 4.75 s + companion I²C-ready 0.20 s [A] + one poll; no RADAR_ARM read needed; NACK while off is not a fault; brownout is not a latch clear (CLR̅ = BRANCH_ON only): S31 reset → RADAR_EN low from reset, no S31 reset → may resume on the existing command and firmware re-arms on the companion boot count (superseded by R5-F2: one bounded recovery); RAD4-S1…S6 at both hold-off corners; QB4-R2/R3 and the hardware lockout unchanged; keys CR3-HOLDOFF-MAX-S, CR3-ACK-S |
| **R5-F1** per-trigger transfer timing (#8 7678173464) | §4.5 per-trigger table, §8 BUF5-R1/R2 | PF → MODE ≤ 0.1 ms applies to PF-triggered transfers only; LOWPK peak → MODE ≤ 22.08 ms and PFB peak → MODE ≤ 63.00 ms (model worst, V_bus at MODE 15.25 / 18.63 V) verified on the trace; headroom ≥ 1.0 ms, no reset, persist and reserve common to all; key CR3-TRIG |
| **R5-F2** bounded radar recovery (#8 7678173464) | §1.2, §7 FW-RADAR-EN / I2C / PRES / UPD, §8 P-RAD4 | ACK miss at 5.00 s or an uncommanded boot-count change → RADAR_EN low ≥ 10 ms, fresh edge, new 5.00 s deadline; ≤ 3 per rolling hour, then RADAR_FAULT to HA and presence unknown (control unaffected); commanded reboot records the new baseline first; RAD4-S5 (brownout), S6 (brownout during a pending ACK), S7 (commanded reboot), S8 (limit); key CR3-RECOVERY |
| **R6-F1** PF interval origin (#8 7678268007) | §4.5 per-trigger table, §8 BUF5-R1/R2 | PF_OK only identifies the trigger; the measured interval is V_bus crossing the measured PF trip → MODE, so the input RC, comparator delay and gates are inside it; limit stays 0.1 ms (= the modelled full value) |
| **R6-F2** bounded reboot wait (#8 7678268007) | §7 FW-RADAR-EN / I2C / UPD, §8 RAD4-S6/S7 | after a commanded reboot NACKs are ignored ≤ 5.00 s; recovery only on no ACK at the deadline or boot count ≠ expected; S7 polls through the outage (0 recoveries) plus held-in-reset and wrong-boot-count variants; S6 injects only with the ACK verifiably pending |
| **R7-F1** RAD4-S6 runnable (#8 7678333052) | §8 RAD4-S6 | open-drain pull-down fixture on the companion NRST test pad (or a debugger halt on target-sense supply) holds the ACK pending through the injection, released ≥ 10 ms after the dip; S31-reset trials are scored from the new boot (new edge, new 5.00 s deadline, baseline from the first ACK), not from the deadline lost on reset; SENSE-only trials keep the original deadline |
