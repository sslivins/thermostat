# CR-3 H-VA-FAULT plan: O2 averaged over-current trip + panel/radar interlock

**Status: plan — not applied; awaiting parts review.** Nothing in the
interface contract, parts-selection, the BOM or the bench deltas changes until the
lead approves this plan. Source of every number: `hardware/power/va_fault_plan.py`,
output `hardware/power/va_fault_plan.out.md` (calculations, not measurements).
Ruling: #8 7679578140 (O2 direction; O1 and O3 rejected; the interlock is adopted
if it costs one gate and no new S31 pin; T_c ≤ 0.30 s and 0.8 s accepted).

Baseline: branch `hw/cr3-radar` at 7f5af3c (CR-3 apply r3, contract v0.9-draft).
The hold this closes: **H-VA-FAULT** (single fault + Wi-Fi RX + backstop =
5.737 VA with the radar AWAKE, over the 5.1 VA limit).

## 1. Summary

| Item | Plan result | Requirement |
|---|---|---|
| Trip current (min / nom / max) | **562 / 592 / 623 mA** (stack −5.01 / +5.24 %) | above the normal peak, below the 5.1 VA constant point |
| Filter τ (min / nom / max) | **28.7 / 30.2 / 31.7 ms** | averages TX bursts and inrush |
| Worst normal filtered peak (τ min) | **525.7 mA**, margin **+6.9 %** to the trip min | no nuisance trip |
| Constant 5.1 VA point | **2.327 W = 663 mA** (+6.5 % over the trip max) | trip max below it |
| Worst single fault from 1 s | **4.825 VA** (was 5.737) | ≤ 5.1 VA |
| First second, single fault | **16.52 VA** | ≤ 17 VA |
| First second, normal (new I_OS) | **15.84 VA**; from 1 s **3.172 VA** | ≤ 16 / ≤ 3.25 VA |
| State D from 1 s (new I_OS) | **3.225 VA** (was 3.217; margin 0.025) | ≤ 3.25 VA |
| U90 backstop minimum | RILIM 76.8 k → **64.9 k**: I_OS **360 / 406 / 459 mA** (1.127 × the 320 mA need) | ≥ 1.10 × 320 mA |
| R_S replica, corrected pre-O2 / with O2 | **0.967 W** / **0.594 W** (margin +0.406 W) | < 1.0 W trip min |
| Rework §4 state G | **unreachable** (no LOWPK run ≥ 3 half-cycles in any case) | unreachable or fixed |
| Trip time | **43 ms** at I_F max 811 mA; **92 ms** at 1.05 × trip max | — |
| Off-time T_off | **0.47–1.18 s** | — |
| DU6 debit | ≤ 7.1 mJ per event, **≤ 21.4 mJ** per session | 0.779 J reserve unchanged |
| New S31 pins | **none** | none |
| Interlock | **one gate** (AND2 → AND3 on the LED CTRL), **no new S31 pin** | one gate, no new S31 pin |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **+34.83 / +17.42 / +7.36 / +4.21** | — |

## 2. Circuit

### 2.1 Sense and trip (independent of the throttle loop)

```
VBUCK ──R96 20 mΩ──┬── R90 ── TPS2553 (U90) ── Q90/Q90B ── V_BR   (UI branch)
                   └── radar island, other VBUCK loads on the sensed side
R96 ──U118 INA186A3 (100 V/V)──Rt 715 k──┬──Rb 523 k── GND
                                          C96 100 nF C0G
                                          └── U119 TLV4041R5 IN (0.5 V ref) → TRIP (high on trip)
TRIP ──Q96 BSS138 gate; drain ──R_D 10 Ω── C97 C_HOLD 10 µF ──R_H 453 k── V_SYS
C_HOLD ── U120 TLV4041R5 IN → OC_OK (high when C_HOLD > 0.5 V)
```

- R96 senses the **total** VBUCK current: the UI branch, the radar island and the
  rest of the rail. It sits in series ahead of R90 and is outside the LMR38020
  regulation path (the buck FB still regulates VBUCK at its own node; 20 mΩ ×
  0.81 A = 16 mV drop, within the VBUCK budget 3.391 V min [verify against power
  §5 at apply]).
- **Independence from the §17.2 single-fault list.** O2 shares no part with any
  listed fault: Q90/Q90B short, OPA388 (U91) stuck low or throttle stuck on, R90
  short, VREF tap high, TPS2553 RILIM drift. R96, U118, U119, U120, C96, C97 and
  Q96 are new and dedicated; the only shared nodes are VBUCK, V_SYS and GND. A
  single fault in O2 itself either trips early (fail-safe: branch off, panel dark,
  thermostat unaffected) or leaves the circuit as it is today (the pre-O2 state),
  which is the second fault.
- **OC_OK destination, variant (ii), recommended:** BRANCH_ON′ = BRANCH_ON ∧ OC_OK
  = ¬SHED ∧ RUN_ON_AC ∧ OC_OK (+1 SN74LVC1G08, U121). BRANCH_ON′ replaces
  BRANCH_ON at U90 EN, at the throttle zero (Q90/Q90B off) and at the U117 radar
  latch clear. SHED, HU5, Q_CELL and DU8 are untouched.
- **Variant (i), the literal form of the ruling ("feeding SHED"):** OC_OK into the
  LL_SHED latch PRE̅ (needs A ∧ ¬B, SN74LVC1G97 C128411), no timer (the latch plus
  the DU8 firmware re-arm gives the off-time). Under a **persistent** UI fault SHED
  then stays 1 → Q_CELL inhibit → HU5 refresh blocked → HU13(e) opens the outputs
  with XC_BLOCKED_INH. **A display fault would stop heating.** VA closes either
  way ((i) 4.587 VA vs (ii) 3.942 VA in cycling at I_OS max). **Question for the
  lead: rule (ii).** This plan is written for (ii).

### 2.2 Tolerance stack (out §1)

| Term | Value | Source |
|---|---|---|
| R96 WSLP1206R0200FEA | ±1.5 % (1 % + 75 ppm/K × 65 K) | Vishay WSLP datasheet [verify TCR] |
| U118 INA186A3 gain | ±1.0 %; V_OS ±50 µV (±2.5 mA) | TI SBOS318B §7.5 |
| Rt/Rb 0.1 % | ratio ±0.2 % | Yageo RT0603BRD07 |
| U119 V_IT+ / V_IT− | 0.490–0.510 / 0.4704–0.4896 V | TI SNVSB04C §6.5 |
| C96 | 100 nF C0G ±5 % | Murata GRM31C5C1H104JA01L |

Trip **562 / 592 / 623 mA**, release ≤ 598 mA; INA output at the trip max 1.25 V
(rail V_SYS ≥ 3.20 V).

### 2.3 Backstop minimum (U90 RILIM)

Normal branch need 320 mA (buffer.py rule). RILIM 76.8 k gives I_OS 303 / 345 /
392 mA, **below the need**. **RILIM → 64.9 k:** 360 / 406 / 459 mA (1.127 ×
need). The U90 enable inrush (state D) rises 1.375 → 1.611 W for 3 ms; out §3 and
§6 use the new value. With O2 the backstop is the branch short-circuit limit only.

### 2.4 Panel/radar interlock (one gate, no new S31 pin)

The TPS61169 CTRL gate is today BL_EN ∧ BT817 PWM (an AND2 named in pin row 48
but not counted on BOM line 29). It becomes an SN74LVC1G11 (BOM line 30, +1,
U122): **CTRL = BL_EN ∧ PWM ∧ BL_PERMIT**.

- **BL_PERMIT** node: 100 k pull-up to V_SYS; pulled low by a companion STM32
  open-drain FT pin, **asserted while the radar is not in the screen-on low-power
  schedule**; diode-ANDed with OC_OK via D96 BAT54WS (cathode at OC_OK).
- This is "RADAR_EN low OR companion LP": RADAR_EN low → EN_LDO low → island
  unpowered → pin high-Z → permit 1. Companion in reset → pin high-Z → permit 1;
  the A121 ENABLE needs a pull-down so the A121 cannot run while the companion is
  in reset [verify A121 ENABLE default]. Companion firmware asserts BL_PERMIT low
  **before** it enables the A121 and releases it only after the A121 is in the LP
  schedule.
- The boost EN and the SHED clear path (BL_EN↑ at the latch CLK) are unchanged;
  the ≤ 20 µs BL_EN pulse is shorter than the CTRL shutdown delay (H-L5b).

| Failure | BL_PERMIT | Panel | Recovery |
|---|---|---|---|
| S31 raises BL_EN with the radar not in LP (FW-RADAR-VA ordering error) | 0 | dark | firmware drops RADAR_EN or the companion reaches LP |
| Companion unpowered / in reset | 1 (pull-up) | as BL_EN | — (A121 off by ENABLE pull-down) |
| Companion hung with the pin low | 0 | **dark (fail-dark)** | FW-RADAR-EN recovery: RADAR_EN low ≥ 10 ms removes the island supply |
| OC trip (OC_OK 0) | 0 via D96 | dark | OC_OK returns after T_off |
| D96 open | ignores OC_OK | as permit | second fault; U90 still off by BRANCH_ON′ |
| Pull-up open | floats low via D96 leakage → 0 | dark | fail-dark |

Residual: the interlock removes the S31-firmware dependency of FW-RADAR-VA; the
companion's own ordering (assert before A121 enable) remains a companion
firmware invariant, tested by IL2.

### 2.5 Status (byte 2, no new pin)

Third SN74HC165 (U123, BOM line 33 qty 2 → 3), cascaded on the existing chain:
byte 2 bit0 **OC_OK**, bit1 **BL_PERMIT**, bit2 TRIP (optional), bit6 = 1 and
bit7 = 0 as fixed reference bits (H-L5b). The poll reads one more byte.

## 3. Behaviour

### 3.1 No nuisance trip (out §3)

| Case | Filtered peak | Margin to 562 mA |
|---|---|---|
| B10: cap + 10 ms 21 dBm burst / 200 ms, radar AWAKE | 462.9 mA | +21.4 % |
| D: B10 + U90 enable inrush at the new I_OS max, coincident | 498.6 mA | +12.7 % |
| Stress: D + radar island at peak 0.311 W through the burst | **525.7 mA** | **+6.9 %** |

### 3.2 Untripped worst shapes at the trip max (out §4)

U1 constant **4.825 VA**; U2 TX bursts 4.400; U3 1 ms / 20 ms 4.797; U4 50/150 ms
3.643 — all ≤ 5.1 VA from 1 s.

### 3.3 Trip time, off-time, cycling (out §5)

t_trip = τ_max · ln((I_F − I0)/(I_F − I_trip,max)) + 1 ms from I0 = dark rest
102 mA: **43 ms** at I_F 811 mA (rest + I_OS max), **92 ms** at 1.05 × trip max.
T_off **0.47–1.18 s** (C_HOLD 10 µF −30/+25 %, R_H 453 k, V_SYS 3.200–3.533 V,
≤ 1 µA leakage); discharge ≤ 0.34 ms. Worst cycling VA from 1 s: (ii) 4.182 VA;
(i) 4.587 VA.

**Power-up:** C_HOLD starts at 0 V, so OC_OK = 0 for T_off after V_SYS. U90 is
already off by the SHED preset, so this is harmless to VA, but **the first branch
enable and backlight move to ≥ 0.47 s (≤ 1.18 s) after V_SYS** (flag to firmware
and UX: boot splash timing).

### 3.4 Shed recovery, DU6 and DU8

- (ii): OC_OK returns high after T_off; BRANCH_ON′ re-enables U90; the throttle
  restarts from 0. The U117 radar latch was cleared by BRANCH_ON′, so the radar
  needs a **fresh RADAR_EN edge** after OC_OK = 1; firmware gives it and it is
  **not counted** as a FW-RADAR-EN recovery.
- DU6: the LED is gated off by BL_PERMIT on a trip, so the store carries it for at
  most t_trip + one 15 ms poll-watchdog bound: **≤ 7.1 mJ per event**;
  **≤ 21.4 mJ per session** (3 events) against the unchanged 0.779 J reserve.
- DU8, HU5 and Q_CELL are untouched in (ii) (no SHED).
- **FW-OC (new firmware rule):** count OC events from status bit OC_OK; after 3
  in a rolling 10 min, raise **UI_OC_FAULT** to HA and hold BL_EN low. Hardware
  auto-retries every t_trip + T_off regardless. Thermostat control is unaffected.

### 3.5 First second (out §6)

Fault from the event (cold and 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %,
R_S −5 %, 8 phases, power-up timer ignored, conservative): **16.52 VA ≤ 17**,
from 1 s 3.860 VA. Normal with the new I_OS: **15.84 ≤ 16** and **3.172 ≤ 3.25**.
State D: **3.225 ≤ 3.25** (thin: 0.025 VA; bench P-OC7 measures it).

### 3.6 R_S replica (out §7) and state G (out §8)

- Replica (τ 10 s, trip min 1.0 W): corrected pre-O2 **0.967 W** (+0.033 W; the
  round2 value 0.952 W predates the r3 fault-load fix); O2 worst **0.594 W**
  (U1 at 17.5 VAC, **+0.406 W**); cycling 0.272 W.
- State G at 17.5 VAC (4.0 Ω, R_S +5 %, C −20 %, F1 typ and bound): with O2 and
  the LL shed no case reaches a LOWPK run of ≥ 3 half-cycles; the LL shed fires
  0–1.2 ms after onset; minimum terminal peak ≥ 16.33 V rms-eq. **G is
  unreachable.**

## 4. Pins, parts, stock and cost

**Pins:** no new S31 pin. One companion STM32 FT open-drain pin (BL_PERMIT) from
the spare set [verify at apply against the companion pin map]. Status uses the
existing 165 chain.

| Ref | Part | LCSC / stock (JLC 2026-12-13T20:41Z) | Price 10 / 100 | Alternate |
|---|---|---|---|---|
| R96 | Vishay WSLP1206R0200FEA 20 mΩ 1 % | C441558 / 5517 | 0.3426 / 0.2686 | any 1206 20 mΩ 1 % ≤ 75 ppm/K [verify] |
| U118 | TI INA186A3IDCKR | C2058245 / **429 (thin)** | 0.62 / 0.55 | INA186A3IDDFR C2873306 / 302 (SOT-23-8 second footprint); INA180A3IDBVR C122882 / 39474 [verify specs] |
| U119, U120 | TI TLV4041R5DBVR | C2873273 / 1860 | 1.33 / 1.04 | TLV3011AIDBVR C2870632 / 5717 (SOT-23-6 second footprint, 1.242 V ref, divider re-pick) [verify] |
| Q96 | onsemi BSS138 | C52895 | 0.071 / 0.059 | MDD BSS138 C427380 |
| C96 | Murata GRM31C5C1H104JA01L | C97946 / 147201 | 0.207 / 0.155 | — |
| C97 | Samsung CL21B106KOQNNNE | C95841 | 0.040 / 0.031 | — |
| R97, R98 | Yageo RT0603BRD07 715 k / 523 k 0.1 % | JLC | ~0.04 | — |
| D96 | BAT54WS | C3040452 | 0.0127 | BAS416 (lower leakage) |
| U121 | SN74LVC1G08DBVR (+1, line 29) | C7666 | — | Nexperia 74LVC1G08GV |
| U122 | SN74LVC1G11DBVR (+1, line 30) | C22046 | — | — |
| U123 | SN74HC165PWR (+1, line 33) | C43420 / **15 (thin)** | — | SN74LV165APWR C201716 / 6057 (pin-compatible) |
| MISC32 | R_H 453 k 1 %, R_D 10 Ω, 100 k pull-up, 3 × 100 nF | basic | ~0.05 | — |
| R (RILIM) | 76.8 k → 64.9 k 1 % | value change | — | — |

Cost (frozen estimator bom_totals.py, variant e; baseline 1048.47 / 617.00 /
400.24 / 301.74): **+34.83 / +17.42 / +7.36 / +4.21** per unit at qty 1 / 2 / 10 /
100. Qty 1 is dominated by 8 new extended-part fees (unique extended 90 → 98).

## 5. Bench rows (to add to the bench delta at apply)

| Row | Setup | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | electronic load on VBUCK after R96, ramp 1 mA/s from 450 mA, 25 °C and the chamber corners | trip 562–623 mA; release ≤ 598 mA | VBUCK < 3.30 V |
| P-OC2 trip time | load step from 102 mA to 654 / 811 mA | ≤ 92 / ≤ 43 ms (+10 %) | trip > 150 ms |
| P-OC3 no nuisance | B10, D (U90 enable + burst), stress (D + radar peak); 1000 cycles each at τ min-equivalent (C96 −5 % part) | 0 trips | any trip |
| P-OC4 T_off and power-up | trip, then measure OC_OK low time; V_SYS ramp | 0.47–1.18 s; OC_OK 0 for T_off after V_SYS | — |
| P-OC5 single-fault VA | §17.2 faults (Q90 short, U91 stuck), radar running, Wi-Fi RX, 17.5–33 VAC | ≤ 5.1 VA sliding 200 ms from 1 s; ≤ 17 VA first second | > 5.6 VA |
| P-OC6 replica and G | 17.5 VAC through 4.0 Ω, U1 constant at trip max for 40 s; and the fault cycling | replica (computed from the I_RS trace) ≤ 0.65 W; AC_OK stays 1 | AC_OK falls |
| P-OC7 U90 RILIM and D | I_OS at 64.9 k; state D from 1 s | I_OS 360–459 mA; D ≤ 3.25 VA | — |
| IL1 companion unpowered / in reset | RADAR_EN low; then NRST held low | BL_PERMIT 1; panel follows BL_EN; A121 ENABLE low | — |
| IL2 companion ordering | companion firmware enable sequence, scope BL_PERMIT, A121 ENABLE | BL_PERMIT low before A121 ENABLE high, high only in LP | A121 on with permit 1 outside LP |
| IL3 S31 ordering error | firmware test build raises BL_EN with the radar active | CTRL stays low; VA ≤ 3.25 from 1 s | CTRL high |
| IL4 hung companion | companion halted (debugger) with the pin low | panel dark; RADAR_EN low ≥ 10 ms restores permit | — |
| IL5 OC trip gates the LED | P-OC2 fault with BL_EN high | CTRL low within t_trip + 1 ms; store debit ≤ 7.1 mJ | — |

## 6. Apply touch list (after approval)

- Contract: §11 radar/VA rows, §12 BRANCH_ON′ and CTRL, §11a status byte 2,
  DU6/DU8 rows (FW-OC), H-VA-FAULT closed with the O2 numbers.
- Parts: §14.2 gate list (U121, U122, U123), §17.2 single-fault table (O2
  column), §17.8 truth table (BRANCH_ON′, CTRL), §18.11, §31 cost.
- BOM: lines 29, 30, 33 quantities; RILIM value; new rows R96, U118, U119/U120,
  Q96, C96, C97, R97/R98, D96, MISC32.
- Bench delta v9.0: P-OC1…7, IL1…5; P-CAP3-R note removed.
- cr3-radar.md: FW-RADAR-VA cites the interlock; FW-RADAR-EN fresh edge after
  OC_OK, not counted.

## 7. Open items and [verify]

- **Lead ruling: OC_OK destination (ii) vs (i).**
- Parts review of this plan.
- [verify]: STM32 FT pin with VDD = 0 under the 100 k pull-up (back-feed);
  A121 ENABLE default; BSS138 leakage into C_HOLD; INA180 specs; TLV4041 output
  state at power-on; TPS61169 CTRL timing; WSLP TCR; TLV3011 specs; X7R C_HOLD
  tolerance budget (E); 20 mΩ drop against the VBUCK budget.
- Thin stock: U118 (429), U123 SN74HC165PWR (15); alternates listed above.
- Power-up backlight delay ≤ 1.18 s (firmware/UX).
- State D margin 0.025 VA.
- Qty-1 cost +34.83 (extended-part fees).
