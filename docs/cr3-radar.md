# CR-3: radar in v1, PIR removed (change request against contract v0.8m-r3)

Status: **plan_review proposal**, issue #8. Base: hw/g2a-parts @ a171309
(contract v0.8m-r3, FROZEN). Nothing here is applied to the frozen
contract, parts record, BOM or bench plan. Section 9 lists every place a
later apply commit must touch.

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

Arithmetic is in `hardware/power/cr3_radar.py` → `cr3_radar.out.md`,
run on builder.mi. Tags: **[C]** cited, **[E]** estimate,
**[A]** assumption, **[verify]** not yet confirmed.

## 1. Architecture and interface

### 1.1 Options

| Option | What | For | Against | Verdict |
|---|---|---|---|---|
| **R-A** bare A121 hosted by the S31 (SPI) | A121 + LDO + crystal; RSS runs on the S31 | cheapest (~$12 + LDO) | **no RSS build for the ESP32-S31**: Acconeer ESP32 SDK UG v1.14.0 lists ESP32, ESP32-C3 and ESP32-S3 only (IDF v5.5.5) [C]; RSS is a closed static library, so we can't port it. Also needs SPI CS + ENABLE + INTERRUPT (3 pins; spare = 0) | rejected |
| R-B XM125 module (A121 + STM32L431CBY6, I²C) | Acconeer module, I²C presence app at 0x52 | modular grant, ready firmware | 18.6 × 15 mm doesn't fit the 10.5 mm (y −39.8 … −50.3) chin tab band; LCSC 84 pcs, $32.93 @1 [C, 2026-12-13]; −40 … 85 °C | rejected (fit) |
| **R-C** chip-down A121 + companion STM32L431CBU6 (XM125 reference circuit) | A121 on the chin tab; companion MCU runs RSS from the XM125 SDK sources; I²C to the S31 | fits; I²C reuses the existing bus; one freed GPIO and one spare 165 bit are enough; firmware sources exist (XM125 software UG: `i2c_presence_detector.c`, `i2c_application_system_stm32.c` + RSS lib) [C] | second firmware image to own; chip-down 0.5 mm fcCSP; modular-grant conditions (§6) | **recommended** |

**R-C uses UFQFPN48 (CBU6), not the XM125's 0.4 mm WLCSP49 (CBY6).** The
QFN is easier to place and inspect at 0.5 mm pitch with no via-in-pad. The
alternate is STM32L431CBT6 (LQFP48, same die). The linker script
(STM32L431CBYx_FLASH.ld) carries over for the same 128 kB flash and 64 kB
RAM [verify the CBU6 memory map at the build].

### 1.2 Circuit (R-C)

- **Island rail 1.8 V.** U102 TLV75518PDBVR (SBVS320D: 1.45–5.5 V in,
  500 mA, active discharge) runs from **VBUCK** (3.391–3.533 V). It feeds:
  - A121 VDIG, VRX, VTX and VIO;
  - STM32 VDD.

  Everything is at 1.8 V because V_SYS max 3.533 V exceeds the A121 3.3 V
  VIO range (2.97–3.45 V, DS v1.8) [C].
  - A §6.5 LC filter goes on VDIG if the ripple exceeds 25 mVpp from
    10 kHz to 4 MHz [C; bench].
  - The LDO is sized for the 3 → 75 mA load step (HW guideline §2.3) [C].
- **Enable (hardware gate).** EN_RADAR = RADAR_EN ∧ Q:
  - U105 SN74LVC1G74 has D = 1, CLK = RADAR_EN and CLR̄ = RUN_ON_AC.
  - U106 SN74LVC1G08 ANDs RADAR_EN with Q to drive the LDO EN.
  - At power-up and on every AC loss, Q is cleared and stays clear while
    RUN_ON_AC is low. The radar restarts only on a fresh firmware RADAR_EN
    rising edge with AC present.
  - Both are existing BOM types.
- **Power-down back-feed (HW guideline §2.2).** When the island is off, its
  I/O must be at 0 V:
  - U103 TCA9803DGKR puts its A side in high-Z when V_CCB is below its UVLO
    (SCPS267B §9.3.5) [C], so the B side sees no bus voltage.
  - U104 SN74LVC1T45 (VCCA = island) has I_off partial-power-down
    isolation [C].
- **I²C.** U103 TCA9803:
  - A side on the main 3.3 V bus, with the existing 4.7 kΩ pull-ups;
  - B side on the island 1.8 V, with **no B-side pull-ups** (internal current
    source) [C];
  - companion address **0x52**, free (SHT45 0x44, OPT3001 0x45–0x47,
    FT5426G 0x38);
  - 100 kHz guaranteed, matching the bus;
  - alternates TCA9802/9801/9800 (pin-compatible family) [C];
  - **hung-companion recovery:** the firmware drops RADAR_EN, which isolates
    the bus.
- **RADAR_WAKE (the screen-wake output).** It runs from a companion GPIO
  through U104 SN74LVC1T45 (DIR fixed A→B, VCCB = V_SYS) into **165 byte 1
  bit 7**, with a 100 kΩ pull-down. It is polled every 10 ms with the other
  status bits, which bounds wake latency at 10 ms plus the radar decision.
- **Presence (home/away).** Read over I²C at ≤ 1 Hz (register block:
  PRESENCE, PRESENCE_STICKY, nearest zone, max intra/inter score). The
  presence timescale is seconds, so it needs no line.
- **Crystal.** Y100 ECS-240-8-36-RWN-TR, 24 MHz, 8 pF [C, Octopart
  2026-12-13]. The load capacitors follow the A121 DS §6.2 equation at the
  schematic. Alternate YXC X322524MOB4SI (LCSC C70590) [verify load C].
- **Companion clocks.** HSI16/MSI with no crystal [A; check the XM125
  schematic at the schematic stage].
- **Debug and update.** SWDIO, SWCLK, NRST and BOOT0 on test pads.
  - Field update is from the S31 over I²C using the STM32 ROM bootloader,
    entered by a software jump from the companion firmware [verify AN2606:
    I²C bootloader pins and address for the L431].
  - Fallback: SWD at service.

### 1.3 GPIO map revision (E map, parts §14.7)

| GPIO / bit | v0.8m-r3 | CR-3 | Dir / pull |
|---|---|---|---|
| **GPIO56** | PIR_OUT (in) | **RADAR_EN** (out) | out, **10 k pull-down** (radar off through reset and boot) |
| **165 byte 1 bit 7** | spare | **RADAR_WAKE** | in via U104, 100 k pull-down |
| I²C 20/21 | SHT45, OPT3001, FT5426G | + companion 0x52 via U103 | unchanged pull-ups |
| GPIO57 | RECOVERY_BTN | unchanged | |
| Spare GPIO | 0 | **0** | |

No safety line moves. No strap pin is used.

## 2. Placement and radome (for mechanical, via the lead)

### 2.1 Placement

- **The A121 takes over the freed B17 tab at (+31, −46.05)**, front face,
  radiating +z. This keeps F6 ±31: ALS at −31, SW1 pinhole at −32.
  - The tab is 12 × 10.5 mm. The A121 (5.5 × 5.2 mm) spans y −48.65 …
    −43.45, which leaves 1.65 mm to the tab tip.
  - It sits 31 mm from the SHT45, so it meets the ≥ 25 mm rule (§6 B2).
- **On the tab:** A121, crystal and decaps on the **back face** under the
  sensor (HW guideline §3.3) [C].
  - Solid top-layer ground with no thermal reliefs (+1.5 dB) and openings
    ≪ λ inside the footprint.
  - Ground on every layer under the sensor (also the back shield, §5).
- **On the main board:** companion MCU, LDO, U103, U104 and gate logic sit
  **in the F8 zone** (y ≥ −21.05, x ≤ +9). That keeps LDO and MCU heat off
  the chin.
  - SPI runs about 40 mm to the tab at **≤ 20 MHz** (the A121 allows 50 MHz)
    [E].
  - The F8 placement is a choice, not a rule: the island isn't on the F8
    heat-source list. See §4.3.
- **Behind the display: rejected.** The LCD reflector and metal frame, plus
  the ITO and the CTP sensor, block 60 GHz.

### 2.2 Radome window (chin)

Datum: board front face z 19.2; A121 top z 20.08; flat chin inner face
z 28.2, outer face z 29.4 (1.2 mm wall). Distance d1 = 8.12 mm.

| Option | Window | d1 rule (HW guideline §3.7.2) [C] | Status |
|---|---|---|---|
| **W1 (recommended)** | local window λ/2 thick: **1.48 mm at εr 2.8** (1.43–1.51 mm for εr 3.0–2.7); inner face z **27.51** (local 0.69 mm inward boss), outer face **z 28.99** (local 0.41 mm recess) | d1 = 3·λ0/2 = **7.43 mm ± 0.25** | loss ≤ 0.18 dB one-way over 58–63 GHz at tanδ 0.01 [radar_calc, E] |
| W2 | keep the 1.2 mm wall, locally thinned to 0.65 mm so the inner face is at z 28.75 | d1 = 7·λ0/4 = **8.67 mm ± 0.5** | the flat chin as-is has d1 = 8.12: **0.05 mm outside** the ±0.5 band, so stack-up fails it |
| W0 | flat chin unchanged | — | not compliant with the guideline; bench only as a control |

All options:
- clear aperture ≥ **Ø 15 mm** on the A121 axis (HPBW 65° H-plane [C]:
  7.4·tan 32.5° + 2.75 ≈ 7.5 mm radius), inside the 19.4 mm chin band;
- **no paint, metallic pigment, label, IMD or texture** in the aperture;
- material εr and tanδ at 60 GHz stated by mechanical (FR-PC tanδ
  0.01–0.03 [E]);
- FDM voids shift λ/2 by up to +0.07 mm (radar_calc Looyenga table), so
  printed coupons are measured (P-RAD1).

Mechanical owns the geometry; these are requirements.

## 3. Detection specification (two outputs)

### 3.1 What the A121 can and can't do

- One TX and one RX folded dipole, with **HPBW 53° (E) / 65° (H) on the
  front side** (DS v1.8 Table 8, simulation) [C]. It measures amplitude and
  phase per range bin, with a distance std of 2.7–3.5 mm (profiles 1–2) [C].
- **It has no angle of arrival.** It can't tell front from back by
  direction. Front/back discrimination must come from:
  1. back-path attenuation (antenna pattern, ground planes, back shield and
     the wall itself);
  2. range gating;
  3. approach velocity (range rate) and dwell.
- Smart presence (ref app UG a121-v1.14.0) [C] gives:
  - detection zones;
  - intra-frame (fast motion) and inter-frame (slow, 0.2 Hz cutoff ≈
    breathing) scores per zone;
  - a wake-up config that switches to a nominal config on detection;
  - per-zone outputs and a presence distance.
- The LP Wakeup preset range is **not published** [verify on XE125].

### 3.2 PRESENCE (home / away): maximum sensitivity

| Item | Spec | Basis |
|---|---|---|
| Range | 0.3 … ≥ 5 m (Long preset class, profile 5); extend toward 7 m if bench shows it | Long preset 2–5 m nominal [C]; ≥ 5 m [E] |
| Moving person | intra score, any zone | [C] |
| Still person (seated, asleep) | inter score (breathing band), presence timeout ≥ 3 s internal; published hold below | [C] |
| Through-wall and pets | **counted as presence** (Stefan) | — |
| Thresholds | lowest that stays clear in an empty room at the site; set by an install-time empty-room calibration (HA away + doors locked, 10 min) | [E] |
| Output | I²C PRESENCE + nearest zone, read ≤ 1 Hz; published to HA as `occupancy` with a hold (default 10 min off-delay, user setting) | firmware #5 |
| Schedule | dark: Long wake-up class sweep continuously plus Long nominal confirm bursts at 2 % duty; awake: the sweep at half rate | §4 |

"As sensitive as possible" is bounded by two limits:
- the awake 5.2 mW design-point-A budget;
- the chin-tab heat limit (§4.3).

Continuous Long nominal (72.8 mA, 0.255 W) would fit the line VA, but it
is **not proposed**: it puts about 130 mW on a tab 31 mm from the
temperature sensor.

### 3.3 WAKE (screen): only in front, ≤ about 1.5 m

All of these must hold within one decision (target latency ≤ 0.5 s from
entering 1.5 m):
1. **Range window 0.4 … 1.5 m.** Targets nearer than 0.4 m are excluded:
   that covers someone leaning on the far side of the wall, and touch wakes
   anyway. Short preset class, profile 1–2.
2. **Approach.** The nearest active zone has moved inward by ≥ 0.3 m over
   ≤ 2 s, with range rate ≤ −0.2 m/s [E]. Alternatively, a still target
   holds in the window for ≥ 1.5 s, for the "walked up and stopped" case.
3. **Amplitude.** The intra score in that zone must be at or above the
   **wake threshold**. That threshold is set ≥ 6 dB above the response of
   the worst in-window back target after back-path loss (budget below).
4. **Not common mode.** Fewer than 50 % of the zones are active in the same
   frame (vibration rejection, §3.4).
5. UX rules still apply: at most one approach-GLANCE per 60 s, and no
   approach wake at night except for alerts (ux-direction §3.3/§3.5).

**Front/back budget** (cr3_radar.out.md §3; radar equation SNR ∝ 1/R⁴,
HW guideline §3.1 [C]):

- A back target at 0.4 m is **23.0 dB** stronger than a front target at
  1.5 m. Add the 1.0 dB two-way radome loss and a 6 dB margin, and the back
  path must lose **30.0 dB two-way**.
- A stud wall gives 9.8–26.3 dB two-way [E]. With the thinnest wall, the
  board and back shield must give **≥ 20.2 dB two-way (10.1 dB one-way)
  front-to-back** (CR3-FB-DB).
- With a 0.3 m window minimum it would be 25.2 dB; with 0.2 m, 32.2 dB.
- Acconeer doesn't publish front-to-back for a small tab, so it is
  **unverified**. It is measured as P-RAD2.

**Back-path measures:**
- ground on every layer under and around the A121 on the tab;
- **back shield MISC21:** a 60 GHz absorber sheet (or a grounded metal
  foil) on the back of the tab and the inside of the back plate behind the
  chin [E; MPN at Gate 2b]. It cuts diffraction round the tab edges and the
  back-plate multipath;
- no openings in the back plate behind the chin.

**If P-RAD2 falls short:**
- raise the window minimum to 0.5 m (16.3 dB needed);
- or require approach plus dwell, i.e. rules 2 and 3 together and never
  dwell alone.

Range rate alone does **not** reject someone walking toward the wall from
behind, so the attenuation budget stays a requirement.

### 3.4 False-trigger mitigations (Stefan's list)

| Source | Affects | Mitigation |
|---|---|---|
| Through-wall motion | WAKE only (PRESENCE counts it) | §3.3 range window, back-path budget, approach rule; P-RAD2 |
| HVAC airflow (curtains, blinds, plants) | both | range gating: a per-zone mask learned in the empty-room calibration (zones with persistent motion while unoccupied are excluded for WAKE and raised in threshold for PRESENCE); curtains sit at fixed ranges, so the mask is static; re-learned on demand |
| Own vibration (door slam, HVAC duct thump into the wall) | both | the whole scene moves at once: reject frames where ≥ 50 % of zones trip together; inter-frame filter time constant ≥ 1 s; the device has no motor or relay (SSR outputs) [A: no buzzer, check UX] |
| Pets | PRESENCE: counted (Stefan); WAKE: a pet within 1.5 m approaching may wake the screen (accepted, rate-limited by the 60 s rule) [ask Stefan] | — |
| Ceiling fans | none at either site (Stefan) | no mitigation needed; masked by calibration if one is added |

## 4. Power

### 4.1 Average by state (cr3_radar.out.md §1; Table 6 currents include the XM125 MCU [C]; duties [E])

| State | Radar average | Limit | Margin |
|---|---|---|---|
| DARK | **14.97 mW** (4.276 mA) | dark headroom with charger 366 mW; REST contingency 377 mW | 351 mW |
| AWAKE | **3.68 mW** (1.050 mA) | design point A awake budget 5.2 mW | 1.52 mW |
| LP Wakeup nominal (lead's example) | 2.52 mW | 5.2 mW | 2.68 mW |
| Fault: peak sustained (88 mA) | **0.308 W** | REST contingency 377 mW | 69 mW; line ≤ 3.25 VA holds. It consumes design point A's +1.6 J surplus while awake, so firmware FW-RADAR-AVG checks it (not a safety path) |

The PIR removal credit is 6.6 µW, which is negligible.

### 4.2 Peak, L5, first second, AC fail, DU6

| Item | Rule | Result |
|---|---|---|
| Peak 88 mA (A121 MEASURE 78 mA [C] + MCU 10 mA [E]) | L5 degraded no-shed margin 10.4 mA | exceeds, so **radar OFF in L5 sessions** (FW-RADAR-L5). A firmware fault there leads to LL_SHED, which is the safe hardware response |
| First second | hardware: Q held clear by RUN_ON_AC; firmware gives the RADAR_EN edge only after ≥ 1 s | off |
| AC fail | hardware off at RUN_ON_AC low (≤ 63 ms PFB path) | exposure ≤ **19.6 mJ**, bulk only (VBUCK is upstream of the TPS61094), no cell debit; **adds to the 84 mJ UI pre-MODE objective → 103.6 mJ: reviewer to rule** |
| Degraded sessions (any non-normal HU state) | firmware RADAR_EN low | off |
| DU6 reserve | the store isn't used | **0 J impact** |

### 4.3 Heat on the chin tab

- Worst average tab dissipation in DARK is about **7.7 mW**, if all of the
  4.276 mA is at 1.8 V on the tab [E]. The LDO drop (≈ 7.1 mW) and the MCU
  are in the F8 zone.
- **Proposed cap: ≤ 10 mW average on the B17 tab** [E]. Measured under TH2
  as TH-RAD (the SHT45 offset with the radar on versus off).
- The F8 list doesn't define a heat-source threshold. Ruling needed (Q-R3).

## 5. BOM, cost and stock (cr3_radar.out.md §4)

| Ref | Part | Price @1 / @10 / @100 | Stock (date) | Alternate |
|---|---|---|---|---|
| U100 | **Acconeer A121-001-T&R** | 15.66 / 11.66 / 9.70 (Mouser) | Mouser 24,427; Digi-Key 16,151; LCSC C5828704 237 (2026-12-13) | none (single source; deep stock) |
| U101 | **ST STM32L431CBU6** UFQFPN48 | 6.37 / 5.16 / 4.21 (Newark) | Newark 24,774; Avnet 1,544; LCSC C915967 39 (2026-12-13) | STM32L431CBT6 LQFP48 (LCSC C277951 1,215; Newark/TME 0) on a **second footprint** if CBU6 thins |
| U102 | TI TLV75518PDBVR | 0.54 / 0.373 / 0.29 (Mouser) | Mouser 7,122; LCSC C2877863 1,779 | TLV75518PDBVR is multi-stocked |
| U103 | TI TCA9803DGKR | 1.29 / 0.938 / 0.751 (Digi-Key) | Digi-Key 5,427; Mouser 238; LCSC 315 | **TCA9802DGKR** (same pinout; Mouser 8,364, Digi-Key 3,112; 2026-12-13) |
| U104 | TI SN74LVC1T45DBVR | 0.082 / 0.082 / 0.066 (LCSC C7843) | 175k | — |
| U105 / U106 | SN74LVC1G74DCUR / SN74LVC1G08DBVR | existing BOM types | — | existing |
| Y100 | ECS-240-8-36-RWN-TR 24 MHz 8 pF | 0.530 / 0.421 / 0.381 (Mouser) | Mouser 1,654; Verical 16,000 | YXC X322524MOB4SI (LCSC C70590, 273k) [verify load C] |
| MISC20 | ~22 passives | 0.60 / 0.40 / 0.25 [E] | — | — |
| MISC21 | 60 GHz absorber / back shield | 1.00 / 0.80 / 0.50 [E] | MPN at Gate 2b | — |
| **removed** U36 | EKMB1207112 PIR | −19.34 / −19.34 / −12.69 | — | **no footprint, no fallback** (EKMB1107112 dropped) |
| **removed** | option S 1.25 mm TO-5 spacer | 0 (not costed) | — | — |

**Delta per unit, variant E** (attrition 5 %, 7 new extended parts at $3
per order, +179 SMT joints, −3 THT joints):

| Qty | Delta | Baseline all-in (bom_totals on a171309) | New all-in |
|---|---|---|---|
| 1 | **+$28.76** | $1020.86 | **$1049.62** |
| 2 | **+$18.26** | $603.19 | **$621.45** |
| 10 | **+$3.31** | $394.03 | **$397.34** |
| 100 | **+$4.45** | $295.39 | **$299.84** |

The radar's parts cost is about the same as the PIR it replaces. The qty-1
and qty-2 deltas are mostly per-order extended-part fees. This doesn't
change the standing qty-2 gap to Stefan's $500 target (parts §14.8). These
are a model, not a quote.

The bench kit **XE125 (≈ $121)** is not in the unit cost and needs Stefan's
approval (Q-R1).

## 6. Certification

- **FCC:** the A121 holds a *limited* single-modular grant, **FCC ID
  2AQ6KA1201** (§15.255(c)(3)), and **IC 24388-A121** (DS v1.8 §9) [C].
  The grant is kept only if:
  - the host follows Acconeer's integration conditions and the reference
    layout;
  - the host label reads "Contains FCC ID: 2AQ6KA1201" / "Contains IC:
    24388-A121";
  - the integrator does limited transmitter verification, including
    radiated spurious emissions;
  - any lens or radome has the same or lower EIRP ("any changes could
    invalidate").

  A chip-down layout that departs from the guideline (tab ground, radome)
  risks losing modular status. The fallback is a full §15.255 / RSS-210
  certification (cost and lead time **unknown**, Q-R4).
- **Co-location:** the A121 transmits at the same time as the S31's Wi-Fi,
  BLE and 802.15.4. The grant requires an evaluation under the FCC
  multi-transmitter procedures (KDB 447498 / 996369 class) and the ISED
  20 cm RF-exposure statement [C]. The S31 module grant has its own
  co-location limits [verify the S31 grant notes].
- **EU:** ETSI RED 3.1(b)/3.2 applies to the host product; Japan MIC is
  per DS [C].
- **Host:** Part 15B / ICES-003 unintentional emissions as before; the
  companion MCU and 24 MHz crystal add to the scan.
- No certification is claimed here; this is applicability only.

## 7. Firmware obligations (for #5, hw-firmware)

| ID | Obligation |
|---|---|
| FW-RADAR-EN | Drive GPIO56 RADAR_EN high only when RUN_ON_AC = 1, ≥ 1 s after power-up or the last AC return, not in an L5 or degraded session, and after a fresh low→high edge (the hardware Q requires it). Drive it low on MODE = 1, L5, a degraded HU state and companion faults. |
| FW-RADAR-L5 | Radar off for the whole L5 degraded session (peak 88 mA > 10.4 mA margin). |
| FW-RADAR-AVG | Read the companion's self-reported average current/duty at ≤ 1 Hz. If AWAKE > 5.2 mW or DARK > 20 mW for > 60 s, reload the config or power-cycle. |
| FW-RADAR-WAKE | Treat 165 bit 7 RADAR_WAKE as an approach event under the UX rules (60 s cap, night rule, alert override). A stale 165 read (Q-FW-54) ignores RADAR_WAKE; it never wakes. |
| FW-RADAR-PRES | Read the presence block at ≤ 1 Hz and publish `occupancy` to HA with the hold. Replace the PIR occupancy entity: same entity ID, source radar. |
| FW-RADAR-CAL | Empty-room calibration (zone mask and thresholds) from HA, stored on the S31 and pushed to the companion at each enable. |
| FW-RADAR-I2C | Companion at 0x52. On NACK or timeout, set RADAR_EN low for ≥ 100 ms and re-enable, at most 3 times an hour, then report a fault. The I²C bus must never hang: TCA9803 isolates it when the island is off. |
| FW-RADAR-UPD | The companion firmware image is versioned with the S31 image. Update over I²C through the STM32 ROM bootloader [verify AN2606]; SWD at service. |
| FW-COMP | Companion firmware (new, in #5 or a new issue): built from the XM125 SDK sources plus RSS. Smart presence with two time-multiplexed configs (PRESENCE, WAKE), a register map, RADAR_WAKE drive, and the vibration and common-mode rejection of §3.4. RSS licence terms to check (Q-R2). |

## 8. Bench additions (proposed; Gate 2b)

| ID | Test | Pass |
|---|---|---|
| P-RAD1 | radome coupons W0/W1/W2, printed and moulded, measured RLG vs no cover (XE125) | W1 loss ≤ 1 dB two-way vs free space |
| P-RAD2 | front/back: a person at 0.4–1.5 m behind a stud wall (and an open doorway) vs a person in front at 1.5 m; board + MISC21 on the wall plate | back-path isolation ≥ 20.2 dB two-way; no WAKE from behind in 50 walk-bys; WAKE ≥ 95 % for front approaches at ≤ 1.5 m within 0.5 s |
| P-RAD3 | state power (DARK, AWAKE) at VBUCK | ≤ 15 mW / ≤ 3.7 mW (± 20 %) |
| P-RAD4 | gating: first second, AC fail (RUN_ON_AC low → island off ≤ 1 ms), L5, degraded, fresh-edge rule | as §4.2 |
| P-RAD5 | false triggers: curtains in HVAC airflow, door slam, duct thump | no WAKE; PRESENCE false-on ≤ 1 per 24 h empty room after calibration |
| P-RAD6 | PRESENCE sensitivity: still seated person at 5 m, sleeping person, pet, through-wall | detected; hold behaviour |
| TH-RAD | SHT45 offset, radar on vs off (DARK schedule) | ≤ 0.05 °C [E], within the TH2 budget |

These replace **P-PIR1**.

## 9. PIR removal: touch list (apply commit only, after approval)

| File | Section / ID | Change |
|---|---|---|
| interface-contract.md | header and changelog (v0.8i–v0.8l PIR entries) | keep as history; add a v0.9 CR-3 entry |
| interface-contract.md | §1 assemblies "PIR and ALS are on tabs" | → "radar (A121) and ALS" |
| interface-contract.md | §2 F-table **B17** "PIR tab" | → radar tab: same outline x +25 … +37, down to y −50.3; A121 centre (+31, −46.05); ground rules §2.1 |
| interface-contract.md | §2 F-table **B3** / §6 **B18** ALS "mirror of the PIR" | wording → "mirror of the radar"; coordinates unchanged (F6 ±31) |
| interface-contract.md | §2 **F6** ±31 note | PIR → radar at +31; ALS −31; SW1 −32 unchanged |
| interface-contract.md | §2 **F8** / §6 heat-source list | add the radar island (LDO, MCU) in the F8 zone; the tab cap ≤ 10 mW (Q-R3) |
| interface-contract.md | §6 **PIR tab B17** row (lens envelope, exposure E, option S/M, opening Ø 15.6) | **delete**; replace with the A121 row and the radome window W1 (§2.2) |
| interface-contract.md | §7 height zones | the tab front height drops from the 10.9 mm PIR apex to 0.88 mm |
| interface-contract.md | §8 radio | add the A121 as a 60 GHz intentional radiator; co-location |
| interface-contract.md | §11 electrical limits | add the radar island limits (§4) |
| interface-contract.md | §12 status bits | **bit 7 spare → RADAR_WAKE** |
| interface-contract.md | §12 open items: Q-M7 PIR depth, PIR apex, **option S handoff**, PIR pattern / pin order | delete; add the radome W1 handoff |
| interface-contract.md | §12a holds | add H-RAD (front/back P-RAD2, radome P-RAD1, TH-RAD, certification path) |
| parts-selection.md | §1 "Proximity / occupancy \| PIR" row; Q-E4 EKMB1207112 row | → A121 + STM32L431 (alternates as §5) |
| parts-selection.md | §14.7 E pin map **GPIO56 PIR_OUT**; §3.9 / S3 maps (lines 727, 1208, record only) | GPIO56 → RADAR_EN (out, 10 k down) |
| parts-selection.md | §14.8 cost | + CR-3 delta (§5) |
| parts-selection.md | §28, §29, §30 (PIR black lens, re-selection, exposure, option S) | mark **superseded by CR-3** (record only) |
| bom-v0.csv | row 45 **U36** (incl. the option S spacer assembly note) | delete; add U100–U106, Y100, MISC20, MISC21 |
| bom_totals.py | THT_JOINTS_PER_UNIT comment "PIR"; SMT_JOINTS_PER_UNIT e | 30 → 27; 660 → 839 |
| bench-plan-v8.9-rework-delta.md | **P-PIR1** (lines 79–82, 130) | replace with P-RAD1…6, TH-RAD |
| bench-plan-v8.8-buffer-delta.md | PIR standby line (30) | → radar DARK average |
| energy-buffer.md | §9 **Q-W6 PIR**, rows 113/124/139/280/500, wake sources (524) | → radar; DARK load 14.97 mW |
| buffer.py | `"PIR"` load (6 µA) in DARK | → `"RADAR"` 4.276 mA at VBUCK (not on the store; see §4.2) |
| consistency.py | checks 6n, 6o, 6p (PIR MPN, envelope, F6 PIR coordinates, option S) and their plants | retire; replace with CR-3 checks (6s here, made live at apply) |
| ux-direction.md | §3.3 "Approach at 1–2 m (far-field, PIR class)" | → "≤ 1.5 m, in front only (radar WAKE)" (hw-ux owns) |
| power-architecture delta v7.8 / v7.9 | PIR standby mentions | → radar |
| mechanical-concept.md (hw-mechanical owns) | B17 PIR boss, lens opening Ø 15.6, option S, "lens within ±0.5 mm of the face" (F10 note) | mechanical replaces them with the W1 radome window |

## 10. Questions (Stefan / lead)

| ID | Question | Proposed answer |
|---|---|---|
| **Q-R1** (Stefan) | Approve an XE125 bench kit (~$121) to validate ranges, LP Wakeup, front/back and radome coupons before layout? | yes; no purchase until approved |
| **Q-R2** (Stefan) | Accept a second firmware image (STM32 companion) and Acconeer's closed RSS library (licence terms to read) in an open-source project? | yes; RSS ships as a binary, as Acconeer's licence allows [verify] |
| **Q-R3** (lead / reviewer) | Heat-source threshold for the chin tab: accept ≤ 10 mW average on B17 with TH-RAD? | yes |
| **Q-R4** (Stefan) | Accept the risk that chip-down loses the modular grant (full §15.255 cert) for a product with no certification plan today? | note only, since the devices are for personal use; decide before any sale |
| **Q-R5** (reviewer) | Accept 19.6 mJ radar exposure on top of the 84 mJ pre-MODE objective (103.6 mJ), or require RADAR_EN low on AC_FAIL as well (firmware, ≤ 22 ms)? | add the firmware drop on AC_FAIL; keep the hardware RUN_ON_AC gate |
| **Q-R6** (Stefan / UX) | A pet approaching within 1.5 m can wake the screen (rate-limited). OK? | yes |
| **Q-R7** (mechanical, via lead) | Radome window W1 (local λ/2 window, d1 7.43 ± 0.25) or W2; absorber on the back plate behind the chin | W1 |
| **Q-R8** (lead) | Is the 165 bit 7 assignment acceptable, given bit 5 RECOVERY_BTN is pending H-PFBIO? | yes; bit 7 was spare |
