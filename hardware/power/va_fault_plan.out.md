# H-VA-FAULT plan numbers (va_fault_plan.py): option O2 + interlock, PLAN ONLY

Calculations, not measurements. 400 steps/cycle, 60 Hz, Python 3.12.16. Set point 1.30 W (L1), I_CAP max 370.5 mA at VBUCK 3.509 V. Rest (screen on, hold-up recharge, radar AWAKE window 12.93 mW) 0.8683 W; with continuous RX 1.2349 W. Lead ruling #8 7679578140.

## 1. Trip comparator: tolerance stack

| Term | Value | Source |
|---|---|---|
| R96 20 mΩ (WSLP1206R0200FEA) | ±1.5 % (1 % + TCR 75 ppm/K × 65 K) | Vishay WSLP datasheet [verify TCR]; E |
| U118 INA186A3 gain 100 V/V | ±1.0 % | SBOS318B §7.5 (C) |
| U118 V_OS | ±50 µV (±2.5 mA at R96) | SBOS318B §7.5 (C) |
| Divider Rt/Rb 0.1 % | ratio ±0.2 % | E96 0.1 % thin film |
| U119 TLV4041R5 V_IT+ | 0.490–0.510 V (−40…125 °C) | SNVSB04C §6.5 (C) |
| U119 V_IT− | 0.4704–0.4896 V | SNVSB04C §6.5 (C) |
| U119 input bias | 10 pA (×Rpar 0.3 MΩ = 3 µV, neglected) | SNVSB04C (C) |
| C_F GRM31C5C1H104JA01L | 100 nF C0G ±5 % | Murata (C) |

Divider (E96 0.1 %): **Rt 715 kΩ / Rb 523 kΩ** → k = 0.4225, R_par 302.1 kΩ; with C_F 100 nF: **τ 28.7 / 30.2 / 31.7 ms** (min/nom/max). Trip current **562 / 592 / 623 mA** (min/nom/max; stack −5.01 / +5.24 %); release ≤ 598 mA. INA output at the trip max 1.25 V (rail V_SYS ≥ 3.20 V).

## 2. U90 RILIM resize (backstop minimum above the normal branch need)

Normal branch need at 1.30 W (buffer.py rule, I_CAP,max − 0.5 × dark rest): **320 mA**; required I_OS,min ≥ 1.10 × need = 352 mA.

| RILIM | I_OS min / nom / max mA (R ±1 %) | min ≥ 1.10 × need? |
|---|---|---|
| 76.8 k (now) | 303 / 345 / 392 | **no** (-16 mA to the need) |
| **64.9 k (plan)** | **360 / 406 / 459** | yes (1.127 × need) |

Largest E96 value that passes (buffer.py pick_backstop). The higher I_OS max raises the U90 enable inrush (state D) from 1.375 W to 1.611 W for 3 ms; sections 3 and 6 use the new value. With O2 the backstop is no longer the in-scope fault bound; it stays as the short-circuit limit of the branch switch.

## 3. No nuisance trip: normal filtered peak at τ min against the trip minimum

Filter y' = (i − y)/τ on the total buck current. Between bursts the throttle holds I_CAP max; during a burst the branch is throttled to 0 after ≤ 3 ms (throttle τ max), so the first 3 ms carry I_CAP + TX on top; FW-TX1 allows ≤ 10 ms TX in any sliding 200 ms window, so no two bursts are contiguous.

| Case | Filtered peak mA | Trip min mA | Margin |
|---|---|---|---|
| B10: cap + 10 ms 21 dBm burst per 200 ms, radar AWAKE window (throttle overshoot 3 ms) | 462.9 | 562 | +21.4 % |
| D: B10 + U90 enable inrush I_OS max (new RILIM) 3 ms coincident with a burst | 498.6 | 562 | +12.7 % |
| Stress: D + radar island at peak (0.311 W) through the whole burst | 525.7 | 562 | +6.9 % |

Worst normal filtered peak **525.7 mA** vs trip min **562 mA** (**+6.9 %**). Steady screen-on load with continuous RX is 364 mA (< I_CAP); the throttle bounds everything else.

## 4. Untripped worst shapes at the trip maximum (τ max)

Constant rail power for 5.1 VA (bisect, worst of 17.5–33 VAC × C ±20 % × R_S ±5 %, F1 0 Ω): **2.327 W** = **663 mA** at 3.509 V; trip max 623 mA (+6.5 %).

| Shape | Worst VA from 1 s | ≤ 5.1? |
|---|---|---|
| U1 constant at I_trip,max | 4.825 | yes |
| U2 base + 10 ms 21 dBm burst / 200 ms (no throttle) | 4.400 | yes |
| U3 base + 1 ms burst / 20 ms | 4.797 | yes |
| U4 50 ms on / 150 ms off over the rest | 3.643 | yes |

## 5. Trip time, minimum off-time, fault cycling from 1 s

Timer: C_HOLD 10 µF X7R (−30/+25 %), R_H 453 kΩ 1 % from V_SYS 3.200–3.533 V, U120 TLV4041R5 at 0.49–0.51 V, leakage ≤ 1 µA: **T_off 0.47–1.18 s** after the trip releases. Discharge through Q96 + R_D 10 Ω: ≤ 0.34 ms to V_IT− (the trip output stays high until the branch current has gone, so the discharge always completes). Power-up: C_HOLD starts at 0 V, so OC_OK = 0 for T_off after V_SYS; U90 is already held off by the SHED preset (§17.8), so this only delays the first branch enable to ≥ 0.47 s (≤ 1.18 s) after V_SYS.

Trip time t_trip = τ_max · ln((I_F − I0)/(I_F − I_trip,max)) + 1 ms, from I0 = dark rest 102 mA (slowest start). Fault current I_F up to rest + I_OS max = **811 mA** (2.846 W). Cycle: fault for t_trip, then the shed rest (continuous RX, TX bursts) for T_off min; TX bursts on top throughout.

| I_F / I_trip,max | I_F mA | t_trip ms | Worst VA from 1 s, timer (ii) | ≤ 5.1? | Worst VA, DU8 spacing 100 ms (i) | ≤ 5.1? |
|---|---|---|---|---|---|---|
| 1.05 | 654 | 92 | 4.182 | yes | 4.221 | yes |
| 1.10 | 685 | 72 | 4.078 | yes | 4.349 | yes |
| 1.20 | 747 | 53 | 3.985 | yes | 4.547 | yes |
| 1.30 (I_OS max) | 811 | 43 | 3.942 | yes | 4.587 | yes |
| 1.50 | 934 | 32 | 3.928 | yes | 4.560 | yes |

Worst single-fault VA from 1 s with O2 (untripped shapes and cycling, timer variant): **4.825 VA ≤ 5.1** (was 5.737 with the radar AWAKE). The DU8-spacing column is the literal (i) variant (OC_OK into LL_SHED PRE̅, firmware re-arm after ≥ 100 ms CH1 qualification): 4.825 VA.

## 6. First second: fault ≤ 17 VA, normal ≤ 16 VA and D / from-1 s with the new I_OS

- Fault from the event (cold start and 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases; the fault is applied at the event, ignoring the power-up timer, which is conservative): first second **16.52 VA ≤ 17.0**, from 1 s **3.860 VA ≤ 5.1**.
- Normal with the new I_OS max inrush (1.611 W, 3 ms at 0.25 s; cold and 0.3–5 s dropouts, same corners): first second **15.84 VA ≤ 16.0**, from 1 s **3.172 VA ≤ 3.25**.
- State D (B10 + U90 inrush at the new I_OS max, coincident with a burst), from 1 s: **3.225 VA ≤ 3.25** (was 3.217 at 76.8 k).

## 7. R_S thermal replica (round2 §3, τ 10 s, trip min 1.0 W): 40 s from the event

| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |
|---|---|---|---|---|
| pre-O2 fault (G, corrected loads, I_OS 76.8 k) | 0.967 | 0.436 | 0.250 | +0.033 W |
| O2 fault cycling (I_OS max, T_off min) | 0.272 | 0.147 | 0.088 | +0.728 W |
| O2 untripped U1 | 0.594 | 0.301 | 0.176 | +0.406 W |
| O2 untripped U2 | 0.471 | 0.248 | 0.146 | +0.529 W |

Corrected pre-O2 replica peak 0.967 W (round2.out 0.952 W predates the r3 fault-load fix); with O2 the worst is **0.594 W**, margin **+0.406 W** to the 1.0 W trip minimum.

## 8. Rework §4 state G at 17.5 VAC (4.0 Ω source, R_S +5 %, C −20 %): reachability with O2

From 1.0 s at the cap (1.3 W), the load changes at 1.0 s. 'LL' = the branch train is removed when V_bus falls below the V_LL band bottom 17.82 V (LL_SHED, instantaneous comparator, no foldback credit). LOWPK run = longest run of consecutive half-cycles whose terminal peak is below 14.94 V rms-eq (AC_OK falls after 22.08 ms without a qualifying peak, i.e. a run of ≥ 3).

| Load | F1 | LL shed modelled | Bus min V | Min terminal peak rms-eq | LOWPK run (half-cycles) | LL shed at (ms after onset) |
|---|---|---|---|---|---|---|
| G pre-O2 (I_OS 76.8 k, sustained) | typ | no | 10.00 | 15.45 | 0 | — |
| G pre-O2 (I_OS 76.8 k, sustained) | typ | yes | 15.69 | 16.33 | 0 | 0.8 |
| G pre-O2 (I_OS 76.8 k, sustained) | bound | no | 4.87 | 14.69 | 1 | — |
| G pre-O2 (I_OS 76.8 k, sustained) | bound | yes | 14.43 | 16.39 | 0 | 0.0 |
| O2 untripped U1 (constant I_trip,max) | typ | no | 14.50 | 16.08 | 0 | — |
| O2 untripped U1 (constant I_trip,max) | typ | yes | 17.42 | 16.55 | 0 | 1.2 |
| O2 untripped U1 (constant I_trip,max) | bound | no | 12.09 | 16.04 | 0 | — |
| O2 untripped U1 (constant I_trip,max) | bound | yes | 16.57 | 16.61 | 0 | 0.0 |
| O2 untripped U2 (base + bursts) | typ | no | 13.27 | 15.96 | 0 | — |
| O2 untripped U2 (base + bursts) | typ | yes | 15.75 | 16.34 | 0 | 1.0 |
| O2 untripped U2 (base + bursts) | bound | no | 10.82 | 15.93 | 0 | — |
| O2 untripped U2 (base + bursts) | bound | yes | 14.43 | 16.39 | 0 | 0.0 |
| O2 fault cycling (I_OS max) | typ | no | 11.70 | 15.64 | 0 | — |
| O2 fault cycling (I_OS max) | typ | yes | 15.67 | 16.33 | 0 | 0.8 |
| O2 fault cycling (I_OS max) | bound | no | 4.93 | 15.10 | 0 | — |
| O2 fault cycling (I_OS max) | bound | yes | 14.43 | 16.39 | 0 | 0.0 |

Result: with O2 and the LL shed, a LOWPK run of ≥ 3 half-cycles under a UI-branch fault is **not reached in any case (state G unreachable)**.

## 9. DU6 / DU8 interaction

- OC_OK is in the LED permit (CTRL), so after a trip the LED draws nothing from the store; per event the store carries the LED at most for t_trip + one 15 ms poll-watchdog bound: ≤ 7.1 mJ (121 mW × 59 ms). FW-OC stops BL_EN after 3 events in 10 min: ≤ 21.4 mJ per session against the 0.779 J DU6 reserve, which is unchanged.
- U90 off by OC_OK does not set SHED, so DU8 re-arm, HU5 and Q_CELL are untouched in variant (ii).

## 10. Cost delta (frozen estimator bom_totals.py, variant e)

Added rows: 9 (R96, U118, U119/U120, Q96, C96, C97, R97/R98, D96, passives); quantity +1 on SN74LVC1G08 (BRANCH_ON third input), SN74LVC1G11 (LED CTRL = BL_EN ∧ PWM ∧ BL_PERMIT, replacing the uncounted AND2 of pin row 48) and SN74HC165 (status byte 2); RILIM is a value change only. SMT joints +72; unique extended parts 90 → 98.

| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |
|---|---|---|---|
| 1 | 1048.47 | 1083.30 | +34.83 |
| 2 | 617.00 | 634.41 | +17.42 |
| 10 | 400.24 | 407.59 | +7.36 |
| 100 | 301.74 | 305.94 | +4.21 |

## Summary keys

- OCP-DIV: 715 k / 523 k
- OCP-TAU-MS: 28.7 / 30.2 / 31.7
- OCP-TRIP-MA: 562 / 592 / 623
- OCP-RILIM: 64.9 k: 360 / 406 / 459 mA (need 320 mA)
- OCP-NORM-PK-MA: 525.7
- OCP-NORM-MARGIN: +6.9 %
- OCP-VA-CONST: 2.327 W / 663 mA
- OCP-UNTRIPPED-VA: 4.825
- OCP-TOFF-S: 0.47–1.18
- OCP-TTRIP-MS: 43 (I_OS max) / 92 (1.05 x trip max)
- OCP-VA-1S: 4.825
- OCP-VA-1S-I: 4.825
- OCP-FS-FAULT-VA: 16.52
- OCP-FS-NORM-VA: 15.84 / 3.172
- OCP-D-VA: 3.225
- OCP-REP-PRE: 0.967
- OCP-REP-O2: 0.594
- OCP-G: unreachable
- OCP-DU6-MJ: 21.4
- OCP-COST: 1: +34.83 / 2: +17.42 / 10: +7.36 / 100: +4.21
- OCP-BASE: 1048.47 / 617.00 / 400.24 / 301.74
