# H-VA-FAULT plan rev 2 numbers (va_fault_plan.py): O2 + interlock + UI lock, PLAN ONLY

Calculations, not measurements. 400 steps/cycle, 60 Hz, Python 3.12.16. Set point 1.30 W, I_CAP max 370.5 mA at VBUCK 3.509 V. Rest (screen on, hold-up recharge, radar AWAKE window 12.93 mW) 0.8683 W; with continuous RX 1.2349 W; radar island peak 0.311 W. Review return #8 7680493133.

## 1. Trip comparator: tolerance stack, divider, filter

| Term | Value | Source |
|---|---|---|
| R96 20 mΩ (WSLP1206R0200FEA) | ±1.5 % (1 % + TCR 75 ppm/K × 65 K) | Vishay WSLP [verify TCR]; E |
| U118 INA186A3 gain 100 V/V | ±1.0 %; V_OS ±50 µV | TI SBOS318B §7.5 (C) |
| Divider 715 k / 523 k 0.1 % | ratio ±0.2 % | E96 0.1 % thin film |
| U119 TLV4041R5 V_IT+ / V_IT− | 0.490–0.510 / 0.4704–0.4896 V (−40…125 °C) | TI SNVSB04C §6.5 (C) |
| U119 hysteresis (spec bound) | 19.6…20.4 mV; typ 20 mV not credited | SNVSB04C (C) |
| C_F GRM31C5C1H104JA01L | 100 nF C0G ±5 % | Murata (C) |

k = 0.4225, R_par 302.1 kΩ: **τ 28.7 / 30.2 / 31.7 ms**. Trip **562 / 592 / 623 mA**; release window 540–598 mA. The model uses a trip and release pair from the same part: trip max 623 with release max 598 mA for VA (latest trip, earliest release); trip min 562 for nuisance. Spec hysteresis can be ≈ 0: the latch, not the hysteresis, makes the trip one event.

## 2. U90 RILIM resize

Normal branch need 320 mA; required I_OS,min ≥ 352 mA.

| RILIM | I_OS min / nom / max mA | min ≥ 1.10 × need? |
|---|---|---|
| 76.8 k (now) | 303 / 345 / 392 | **no** |
| **64.9 k (plan)** | **360 / 406 / 459** | yes (1.127 × need) |

Largest sensed current with a branch fault I_abs = rest with a 21 dBm burst and the radar island at peak + I_OS max = **1177 mA** (4.131 W).

## 3. Latch and minimum off-time

| Quantity | Value | Basis |
|---|---|---|
| T_off min | **0.462 s** | R_T −1 %, C_T −30 %, V_Q = V_SYS max 3.533 V, leakage +0.10 µA (charging), U120 V_IT+ min 0.490 V, C_T from 0 V |
| T_off max | **1.188 s** | R_T +1 %, C_T +25 %, V_Q = V_SYS min 3.200 V, leakage −1.05 µA (discharging; V∞ 2.720 V), V_IT+ max 0.510 V |
| Discharge to 1 mV | ≤ 2.06 ms | R_D 10 Ω + R_DS(on) ≤ 10 Ω [E], C_T +25 %, from V_SYS max + 0.3 V |
| Discharge below V_IT− (U120 output low, clear released) | ≤ 0.52 ms | same |
| Fastest re-trip after a clear | ≥ **4.8 ms** | τ min, from the highest rest 449 mA, at I_abs 1177 mA, trip min |
| TRIP release after the branch goes off | ≤ 20 ms ≪ T_off min | τ max, from the trip max to the release min 540 mA; filtered rest with the branch off (RX + 21 dBm bursts, radar AWAKE) peaks at 442 mA (stress, radar at peak continuously: 534 mA) |
| Fastest re-trip, stress (radar island at peak continuously) | ≥ 0.99 ms | from 541 mA; C_T residual ≤ 9.89 mV (from V_IT+ max, τ_d 0.25 ms), next T_off ≥ 0.454 s |

At the clear C_T sits at V_IT+ (≤ 0.510 V), not at V_SYS. The legal re-trip spacing (4.8 ms) is 19 discharge time constants, so the next T_off starts from ≈ 0 V; even the stress re-trip (0.99 ms) leaves ≤ 9.89 mV and T_off ≥ 0.454 s. The rest with the branch off (filtered peak 442 mA) is below the release minimum (540 mA), so TRIP always falls and the clear is never blocked. A residual start voltage v0 shortens T_off: T_off(v0) at v0 = 0.1 / 0.2 / 0.3 V = 0.373 / 0.282 / 0.187 s; any v0 (down to T_off = 0, e.g. U120 stuck high) is covered by the retry cases of §5, which use T_off = 0 as a fault variant.

## 4. No nuisance trip: filtered peak at τ min against the trip minimum

| Case | Filtered peak mA | Trip min mA | Margin |
|---|---|---|---|
| N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms | 462.9 | 562 | +21.4 % |
| N2 N1 + U90 enable inrush I_OS max 3 ms coincident | 498.6 | 562 | +12.7 % |
| N3 N2 + radar step 88 mA unthrottled 19 ms at each block | 525.7 | 562 | +6.9 % |
| N4 DU3 6 + 4 ms at 95 ms + radar 19 ms + inrush | 496.0 | 562 | +13.3 % |
| N5 DU3 2 × 5 ms at 50 ms + radar 19 ms + inrush | 484.9 | 562 | +15.9 % |
| S1 sensitivity: N3 with every throttle settle 19 ms | 552.3 | 562 | +1.8 % |
| S2 stress: radar at peak continuously (illegal overlap) + N2 | 518.5 | 562 | +8.4 % |
| S3 stress: S2 with every throttle settle 19 ms | 525.2 | 562 | +7.0 % |

Worst legal normal peak **525.7 mA**, margin **+6.9 %**; worst including the sensitivity and stress rows 552.3 mA (+1.8 %).

## 5. Closed-loop single-fault envelope from 1 s

Closed loop (§ model): filter τ max 31.7 ms, trip max 623 mA, release max 598 mA, latch, T_off min 0.462 s from the set, clear only with TRIP low, branch off 3 ms after the set (TPS2553 t_off max), on at once after the clear (t_on 0, earliest). The radar island stays on through trips (the U117 clear is not credited). Bridge at the 24 corners (17.5–33 VAC × C ±20 % × R_S ±5 %) × 4 fault-onset phases; VA = max sliding 200 ms window from 1 s. 4800 runs.

| Shape | Variant | Trips in 2.2 s | Worst VA from 1 s | ≤ 5.1? |
|---|---|---|---|---|
| near: constant just under the trip max, rest RX | T_off min | 0 | 4.825 | yes |
| near: constant just under the trip max, rest TX | T_off min | 2 | 4.415 | yes |
| near: constant just under the trip max, rest TX+RAD | T_off min | 2 | 4.415 | yes |
| slow: 1.002 × trip max, rest RX | T_off min | 4 | 4.610 | yes |
| slow: 1.002 × trip max, rest RX | T_off = 0 (U120 stuck high / C_T open / residual) | 20 | 4.806 | yes |
| slow: 1.005 × trip max, rest RX | T_off min | 4 | 4.389 | yes |
| slow: 1.010 × trip max, rest RX | T_off min | 4 | 4.217 | yes |
| slow: 1.020 × trip max, rest RX | T_off min | 4 | 4.049 | yes |
| slow: 1.020 × trip max, rest RX | T_off = 0 (U120 stuck high / C_T open / residual) | 52 | 4.814 | yes |
| slow: 1.050 × trip max, rest RX | T_off min | 4 | 3.842 | yes |
| slow: 1.100 × trip max, rest RX | T_off min | 5 | 3.708 | yes |
| slow: 1.200 × trip max, rest RX | T_off min | 5 | 3.607 | yes |
| hard: I_OS max, rest RX | T_off min | 5 | 3.568 | yes |
| hard: I_OS max, rest RX | T_off = 0 (U120 stuck high / C_T open / residual) | 182 | 4.942 | yes |
| slow: 1.002 × trip max, rest TX | T_off min | 4 | 4.796 | yes |
| slow: 1.002 × trip max, rest TX | T_off = 0 (U120 stuck high / C_T open / residual) | 10 | 4.796 | yes |
| slow: 1.005 × trip max, rest TX | T_off min | 4 | 4.808 | yes |
| slow: 1.010 × trip max, rest TX | T_off min | 4 | 4.828 | yes |
| slow: 1.020 × trip max, rest TX | T_off min | 4 | 4.865 | yes |
| slow: 1.020 × trip max, rest TX | T_off = 0 (U120 stuck high / C_T open / residual) | 10 | 4.865 | yes |
| slow: 1.050 × trip max, rest TX | T_off min | 4 | 4.038 | yes |
| slow: 1.100 × trip max, rest TX | T_off min | 5 | 3.835 | yes |
| slow: 1.200 × trip max, rest TX | T_off min | 5 | 3.704 | yes |
| hard: I_OS max, rest TX | T_off min | 5 | 3.676 | yes |
| hard: I_OS max, rest TX | T_off = 0 (U120 stuck high / C_T open / residual) | 175 | 4.992 | yes |
| slow: 1.002 × trip max, rest TX+RAD | T_off min | 4 | 4.812 | yes |
| slow: 1.002 × trip max, rest TX+RAD | T_off = 0 (U120 stuck high / C_T open / residual) | 10 | 4.812 | yes |
| slow: 1.005 × trip max, rest TX+RAD | T_off min | 4 | 4.824 | yes |
| slow: 1.010 × trip max, rest TX+RAD | T_off min | 4 | 4.843 | yes |
| slow: 1.020 × trip max, rest TX+RAD | T_off min | 4 | 4.882 | yes |
| slow: 1.020 × trip max, rest TX+RAD | T_off = 0 (U120 stuck high / C_T open / residual) | 10 | 4.882 | yes |
| slow: 1.050 × trip max, rest TX+RAD | T_off min | 5 | 4.264 | yes |
| slow: 1.100 × trip max, rest TX+RAD | T_off min | 5 | 4.123 | yes |
| slow: 1.200 × trip max, rest TX+RAD | T_off min | 5 | 4.059 | yes |
| hard: I_OS max, rest TX+RAD | T_off min | 5 | 4.026 | yes |
| hard: I_OS max, rest TX+RAD | T_off = 0 (U120 stuck high / C_T open / residual) | 143 | 4.990 | yes |
| pulsed: I_OS max for 0.58 ms every 1 ms, rest RX | T_off min | 0 | 4.741 | yes |
| pulsed: I_OS max for 0.21 ms every 1 ms, rest TX+RAD | T_off min | 0 | 4.272 | yes |
| pulsed: I_OS max for 2.83 ms every 5 ms, rest RX | T_off min | 0 | 4.742 | yes |
| pulsed: I_OS max for 1.08 ms every 5 ms, rest TX+RAD | T_off min | 0 | 4.350 | yes |
| pulsed: I_OS max for 10.21 ms every 20 ms, rest RX | T_off min | 0 | 4.596 | yes |
| pulsed: I_OS max for 4.42 ms every 20 ms, rest TX+RAD | T_off min | 1 | 4.386 | yes |
| pulsed: I_OS max for 20.00 ms every 50 ms, rest RX | T_off min | 0 | 4.310 | yes |
| pulsed: I_OS max for 7.12 ms every 50 ms, rest TX+RAD | T_off min | 0 | 4.166 | yes |
| pulsed: I_OS max for 26.37 ms every 100 ms, rest RX | T_off min | 0 | 3.922 | yes |
| pulsed: I_OS max for 8.46 ms every 100 ms, rest TX+RAD | T_off min | 2 | 3.995 | yes |
| pulsed: I_OS max for 28.17 ms every 200 ms, rest RX | T_off min | 0 | 3.502 | yes |
| pulsed: I_OS max for 8.75 ms every 200 ms, rest TX+RAD | T_off min | 0 | 3.858 | yes |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest RX | T_off min | 5 | 3.703 | yes |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD | T_off min | 5 | 4.139 | yes |

Worst single-fault VA from 1 s: **4.992 VA** (hard: I_OS max, rest TX (T_off = 0 (U120 stuck high / C_T open / residual))); by family: near 4.825; slow 4.882; hard 4.992; pulsed 4.742; extremal 4.139.

## 6. First second with the closed-loop fault; normal first second and state D with the new I_OS

| Fault from the event (cold, 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases) | First second | From 1 s |
|---|---|---|
| hard (closed loop, power-up force ignored) | 16.66 | 4.003 |
| near (closed loop, power-up force ignored) | 16.31 | 4.412 |
| extremal (closed loop, power-up force ignored) | 16.65 | 3.974 |

Fault: first second **16.66 VA ≤ 17.0**, from 1 s 4.412 ≤ 5.1. Normal with the new I_OS max inrush: **15.84 ≤ 16** and **3.172 ≤ 3.25**.
State D from 1 s with the new I_OS max: **3.225 VA ≤ 3.25**.

## 7. R_S thermal replica (τ 10 s, trip min 1.0 W), 40 s

| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |
|---|---|---|---|---|
| pre-O2 fault (I_OS 76.8 k, sustained) | 0.967 | 0.436 | 0.250 | +0.033 W |
| near: constant just under the trip max, rest TX+RAD | 0.474 | 0.250 | 0.147 | +0.526 W |
| slow: 1.002 × trip max, rest TX+RAD | 0.372 | 0.202 | 0.119 | +0.628 W |
| hard: I_OS max, rest TX+RAD | 0.338 | 0.185 | 0.110 | +0.662 W |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD | 0.335 | 0.184 | 0.109 | +0.665 W |
| pulsed: I_OS max for 4.42 ms every 20 ms, rest TX+RAD | 0.467 | 0.246 | 0.145 | +0.533 W |

With O2 the worst replica peak is **0.474 W** (margin +0.526 W).

## 8. State G and the heating path (display-branch fault at low line)

Rework §4 state G (Q90 short or loop open, branch held at I_OS max) needs a sustained branch current above the trip; §5 shows O2 turns every such load into a latched retry, so the sustained G load is unreachable. This section covers the residual low-line effect: a branch fault that drags the bus into the LL band.

Bus model as rework.sim with the LL latch on V_bus at the band ends 16.33 / 16.62 V (preset while V_bus < V_LL), U90 off 3 ms after SHED or OC (t_off max), DU8 re-arm with the worst delays (poll 10 ms, first CH1 burst 80 ms, 16.9 V held 100 ms on every step (stricter than the burst samples), pulse 150 ms after qualification, read-back at the next poll, one retry, then the persistent path: one pulse per 1 s). Fault from 1.0 s: the branch draws I_F whenever U90 conducts; rest = continuous RX + 21 dBm bursts (the rest is not reduced while shed: conservative for every row). **Baseline** = the same corner with no fault and today's firmware. **Lock** = FW-UI-LOCK rev 2: UI_ALLOW low at the first of (a) a failed retry read-back, (b) the second recurrence of a shed starting ≤ 1 s after the previous clean read-back, (c) the first valid poll with OC_OK = 0; the re-arm then continues with the branch off. Q_CELL can close only while SHED = 0 (HU13 case e); HU5 needs ≥ 100 ms closed; HU13 opens the outputs at origin + 10 s without it. 'Below PF' = accumulated time with V_bus below the PF max 13.905 V after onset (an upper bound on MODE = 1 time; HU7 HOLD_TRIP accumulates 1.30–1.60 s). 12 s runs, 2 AC phases.

| Line | C | F1 | V_LL | Firmware | I_F | Bus min V | Below PF s | Min terminal peak rms-eq | LOWPK run | Sheds | SHED duty | Longest Q_CELL-closed s | HU5 window by origin + 10 s | Lock at s (rule) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 17.5 | 0.8 | bound | 16.33 | today | I_OS max | 12.16 | 0.01 | 16.04 | 0 | 1 | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.33 | today | none (baseline) | 14.43 | 0.00 | 16.36 | 0 | 1 | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.33 | today | ½ I_OS max | 13.44 | 0.00 | 16.19 | 0 | 1 | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.33 | lock rev 2 | I_OS max | 12.16 | 0.01 | 16.04 | 0 | 1 | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.33 | lock rev 2 | ½ I_OS max | 13.44 | 0.00 | 16.19 | 0 | 1 | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.62 | today | I_OS max | 14.43 | 0.00 | 16.36 | 0 | 1 (pre-onset shed) | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.62 | today | none (baseline) | 14.43 | 0.00 | 16.36 | 0 | 1 (pre-onset shed) | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.62 | today | ½ I_OS max | 14.43 | 0.00 | 16.36 | 0 | 1 (pre-onset shed) | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.62 | lock rev 2 | I_OS max | 14.43 | 0.00 | 16.36 | 0 | 1 (pre-onset shed) | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | bound | 16.62 | lock rev 2 | ½ I_OS max | 14.43 | 0.00 | 16.36 | 0 | 1 (pre-onset shed) | 100.0 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | typ | 16.33 | today | I_OS max | 13.22 | 0.00 | 15.90 | 0 | 13 | 99.3 % | 0.01 | **NO** | – |
| 17.5 | 0.8 | typ | 16.33 | today | none (baseline) | 15.83 | 0.00 | 16.30 | 0 | 28 | 84.0 % | 0.07 | **NO** | – |
| 17.5 | 0.8 | typ | 16.33 | today | ½ I_OS max | 13.88 | 0.00 | 16.07 | 0 | 28 | 96.5 % | 0.01 | **NO** | – |
| 17.5 | 0.8 | typ | 16.33 | lock rev 2 | I_OS max | 13.22 | 0.00 | 15.90 | 0 | 28 | 85.0 % | 0.14 | yes | 0.69 (a) |
| 17.5 | 0.8 | typ | 16.33 | lock rev 2 | ½ I_OS max | 13.88 | 0.00 | 16.07 | 0 | 28 | 84.8 % | 0.14 | yes | 0.71 (b) |
| 17.5 | 0.8 | typ | 16.62 | today | I_OS max | 13.23 | 0.00 | 15.92 | 0 | 13 | 99.6 % | 0.00 | **NO** | – |
| 17.5 | 0.8 | typ | 16.62 | today | none (baseline) | 15.83 | 0.00 | 16.30 | 0 | 28 | 84.1 % | 0.07 | **NO** | – |
| 17.5 | 0.8 | typ | 16.62 | today | ½ I_OS max | 14.73 | 0.00 | 16.08 | 0 | 20 | 99.2 % | 0.01 | **NO** | – |
| 17.5 | 0.8 | typ | 16.62 | lock rev 2 | I_OS max | 13.23 | 0.00 | 15.92 | 0 | 28 | 84.3 % | 0.14 | yes | 0.69 (a) |
| 17.5 | 0.8 | typ | 16.62 | lock rev 2 | ½ I_OS max | 14.73 | 0.00 | 16.08 | 0 | 28 | 84.2 % | 0.14 | yes | 0.71 (a,b) |
| 17.5 | 1.2 | bound | 16.33 | today | I_OS max | 13.84 | 0.00 | 16.17 | 0 | 13 | 99.5 % | 0.01 | **NO** | – |
| 17.5 | 1.2 | bound | 16.33 | today | none (baseline) | 15.39 | 0.00 | 16.42 | 0 | 28 | 84.2 % | 0.06 | **NO** | – |
| 17.5 | 1.2 | bound | 16.33 | today | ½ I_OS max | 14.73 | 0.00 | 16.28 | 0 | 13 | 99.3 % | 0.01 | **NO** | – |
| 17.5 | 1.2 | bound | 16.33 | lock rev 2 | I_OS max | 13.84 | 0.00 | 16.17 | 0 | 28 | 85.0 % | 0.11 | yes | 0.71 (a) |
| 17.5 | 1.2 | bound | 16.33 | lock rev 2 | ½ I_OS max | 14.73 | 0.00 | 16.28 | 0 | 28 | 84.9 % | 0.11 | yes | 0.71 (a) |
| 17.5 | 1.2 | bound | 16.62 | today | I_OS max | 13.97 | 0.00 | 16.19 | 0 | 13 | 99.6 % | 0.00 | **NO** | – |
| 17.5 | 1.2 | bound | 16.62 | today | none (baseline) | 15.39 | 0.00 | 16.42 | 0 | 28 | 84.3 % | 0.06 | **NO** | – |
| 17.5 | 1.2 | bound | 16.62 | today | ½ I_OS max | 14.79 | 0.00 | 16.29 | 0 | 13 | 99.4 % | 0.01 | **NO** | – |
| 17.5 | 1.2 | bound | 16.62 | lock rev 2 | I_OS max | 13.97 | 0.00 | 16.19 | 0 | 28 | 85.2 % | 0.11 | yes | 0.71 (a) |
| 17.5 | 1.2 | bound | 16.62 | lock rev 2 | ½ I_OS max | 14.79 | 0.00 | 16.29 | 0 | 28 | 85.2 % | 0.11 | yes | 0.71 (a) |
| 17.5 | 1.2 | typ | 16.33 | today | I_OS max | 13.97 | 0.00 | 15.96 | 0 | 20 | 99.2 % | 0.01 | **NO** | – |
| 17.5 | 1.2 | typ | 16.33 | today | none (baseline) | 16.70 | 0.00 | 16.35 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 17.5 | 1.2 | typ | 16.33 | today | ½ I_OS max | 15.35 | 0.00 | 16.07 | 0 | 31 | 94.2 % | 0.03 | **NO** | – |
| 17.5 | 1.2 | typ | 16.33 | lock rev 2 | I_OS max | 13.97 | 0.00 | 15.96 | 0 | 5 | 16.5 % | 9.14 | yes | 1.47 (a) |
| 17.5 | 1.2 | typ | 16.33 | lock rev 2 | ½ I_OS max | 15.35 | 0.00 | 16.13 | 0 | 3 | 9.2 % | 9.94 | yes | 0.73 (b) |
| 17.5 | 1.2 | typ | 16.62 | today | I_OS max | 14.12 | 0.00 | 15.98 | 0 | 14 | 99.2 % | 0.01 | **NO** | – |
| 17.5 | 1.2 | typ | 16.62 | today | none (baseline) | 16.70 | 0.00 | 16.35 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 17.5 | 1.2 | typ | 16.62 | today | ½ I_OS max | 15.35 | 0.00 | 16.08 | 0 | 32 | 96.0 % | 0.02 | **NO** | – |
| 17.5 | 1.2 | typ | 16.62 | lock rev 2 | I_OS max | 14.12 | 0.00 | 15.98 | 0 | 5 | 16.6 % | 9.14 | yes | 1.47 (a) |
| 17.5 | 1.2 | typ | 16.62 | lock rev 2 | ½ I_OS max | 15.35 | 0.00 | 16.14 | 0 | 3 | 9.2 % | 9.94 | yes | 0.71 (b) |
| 20.0 | 0.8 | bound | 16.33 | today | I_OS max | 16.20 | 0.00 | 19.80 | 0 | 3 | 9.2 % | 4.06 | yes | – |
| 20.0 | 0.8 | bound | 16.33 | today | none (baseline) | 19.95 | 0.00 | 19.87 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | bound | 16.33 | today | ½ I_OS max | 17.68 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | bound | 16.33 | lock rev 2 | I_OS max | 16.51 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 0.8 | bound | 16.33 | lock rev 2 | ½ I_OS max | 17.69 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 0.8 | bound | 16.62 | today | I_OS max | 15.46 | 0.00 | 19.80 | 0 | 4 | 12.2 % | 2.46 | yes | – |
| 20.0 | 0.8 | bound | 16.62 | today | none (baseline) | 19.95 | 0.00 | 19.87 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | bound | 16.62 | today | ½ I_OS max | 17.68 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | bound | 16.62 | lock rev 2 | I_OS max | 16.51 | 0.00 | 19.80 | 0 | 1 | 3.1 % | 10.65 | yes | 0.38 (c) |
| 20.0 | 0.8 | bound | 16.62 | lock rev 2 | ½ I_OS max | 17.69 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 0.8 | typ | 16.33 | today | I_OS max | 18.08 | 0.00 | 19.78 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | typ | 16.33 | today | none (baseline) | 21.12 | 0.00 | 19.85 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | typ | 16.33 | today | ½ I_OS max | 19.31 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | typ | 16.33 | lock rev 2 | I_OS max | 18.19 | 0.00 | 19.78 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 0.8 | typ | 16.33 | lock rev 2 | ½ I_OS max | 19.32 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 0.8 | typ | 16.62 | today | I_OS max | 18.08 | 0.00 | 19.78 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | typ | 16.62 | today | none (baseline) | 21.12 | 0.00 | 19.85 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | typ | 16.62 | today | ½ I_OS max | 19.31 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 0.8 | typ | 16.62 | lock rev 2 | I_OS max | 18.19 | 0.00 | 19.78 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 0.8 | typ | 16.62 | lock rev 2 | ½ I_OS max | 19.32 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 1.2 | bound | 16.33 | today | I_OS max | 17.50 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | bound | 16.33 | today | none (baseline) | 20.68 | 0.00 | 19.87 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | bound | 16.33 | today | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | bound | 16.33 | lock rev 2 | I_OS max | 17.88 | 0.00 | 19.81 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 1.2 | bound | 16.33 | lock rev 2 | ½ I_OS max | 18.61 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 1.2 | bound | 16.62 | today | I_OS max | 17.50 | 0.00 | 19.80 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | bound | 16.62 | today | none (baseline) | 20.68 | 0.00 | 19.87 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | bound | 16.62 | today | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | bound | 16.62 | lock rev 2 | I_OS max | 17.88 | 0.00 | 19.81 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 1.2 | bound | 16.62 | lock rev 2 | ½ I_OS max | 18.61 | 0.00 | 19.82 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 1.2 | typ | 16.33 | today | I_OS max | 19.29 | 0.00 | 19.79 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | typ | 16.33 | today | none (baseline) | 21.81 | 0.00 | 19.86 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | typ | 16.33 | today | ½ I_OS max | 20.22 | 0.00 | 19.81 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | typ | 16.33 | lock rev 2 | I_OS max | 19.55 | 0.00 | 19.79 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 1.2 | typ | 16.33 | lock rev 2 | ½ I_OS max | 20.23 | 0.00 | 19.81 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |
| 20.0 | 1.2 | typ | 16.62 | today | I_OS max | 19.29 | 0.00 | 19.79 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | typ | 16.62 | today | none (baseline) | 21.81 | 0.00 | 19.86 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | typ | 16.62 | today | ½ I_OS max | 20.22 | 0.00 | 19.81 | 0 | 0 | 0.0 % | 11.00 | yes | – |
| 20.0 | 1.2 | typ | 16.62 | lock rev 2 | I_OS max | 19.55 | 0.00 | 19.79 | 0 | 0 | 0.0 % | 11.00 | yes | 0.02 (c) |
| 20.0 | 1.2 | typ | 16.62 | lock rev 2 | ½ I_OS max | 20.23 | 0.00 | 19.81 | 0 | 0 | 0.0 % | 11.00 | yes | 0.21 (c) |

With FW-UI-LOCK rev 2, a fault row is scored against the baseline of the same corner (HU5 window lost, below-PF time ≥ 1.0 s and longer than the baseline, LOWPK run ≥ 3 and longer, or terminal peak newly below PFB): **0 corners worse** (none). Lock ≤ 1.47 s after onset; extra time below PF max ≤ 0.01 s; LOWPK run ≤ 0 (AC_OK needs ≥ 3 to drop); terminal peak ≥ 15.90 V (PFB 8.37 V). Without the lock: **4 corners worse** ((17.5, 1.2, 'typ', 16.33, False, 'I_OS max'), (17.5, 1.2, 'typ', 16.33, False, '½ I_OS max'), (17.5, 1.2, 'typ', 16.62, False, 'I_OS max'), (17.5, 1.2, 'typ', 16.62, False, '½ I_OS max')), which is why the lock is needed. Corners where the baseline itself has no HU5 window are the existing low-line state (HU13 case e, XC_BLOCKED_INH), not caused by the display.

## 9. DU6 per-session store bound

| Interval | Store draw | Bound |
|---|---|---|
| Branch over-current until the trip (any trip time) | 0 J: U90 conducts and supplies V_BR above the boost set point; the store's boost delivers only when V_BR < 3.106 V | power path |
| Trip → branch off (≤ 3 ms) | 0 J: OC_OK falls at the latch set and D96 pulls BL_PERMIT low → BL_EN_out low → CTRL low before U90 opens | gate order |
| Each hardware re-enable (LED up at OC_OK = 1, U90 t_on ≤ 3 ms) | ≤ 0.36 mJ | P_LED 121 mW × 3 ms |
| Re-enables per session, firmware alive | 0 (FW-UI-LOCK rule c: UI_ALLOW low at the first valid poll with OC_OK = 0, ≤ 15 ms ≪ T_off min, in any session; unlock only by the rate-limited trial at a later wake) | cap |
| Re-enables per session, firmware hung | ≤ 4 before WDO (≤ 1.84 s / T_off min + 1); the hang allowance 0.2223 J already assumes the LED on the store for the whole WDO interval, and OC off-times only remove load | inside the hang allowance |
| Non-branch over-current (throttle starves the branch; the slowest trip is unbounded near the threshold) | ≤ 8.0 mJ once per session | FW-UI-STARVE: VBR_OK = 0 with SHED = 0 for ≥ 50 ms of valid polls in a DU1 session → BL_EN low (+15 ms poll watchdog + 1 ms) |
| Radar re-edges after a trip | 0 J: the island is on VBUCK, not the store | power path |

Per-session O2 debit (firmware alive, DU1): ≤ **8.7 mJ**; existing DU6 allocation worst 0.7153 J of 0.779 J leaves 63.7 mJ, margin after O2 **+55.0 mJ**.

## 10. R96 drop against the downstream rail

R96 sits between the LMR38020 output node (FB sense, regulated 3.391–3.509 V) and every VBUCK load, outside the loop. Drop ≤ 23.9 mV at I_abs 1177 mA (R96 +1.5 %); at the rail_e V_SYS-min case (0.698 A) 14.2 mV. V_SYS min 3.200 V → **3.176 V** (bounding with I_abs): +26 mV to P8 3.15 V and +39 mV to the supervisor max (3.137 V = 3.200 − 0.063). Downstream VBUCK minimum 3.367 V for U90/U112/TPS61169 inputs (all ≤ 3.0 V minimum input) [verify each at apply].

## 11. Cost delta (frozen estimator bom_totals.py, variant e)

Added rows: 11; quantity +1 on SN74LVC1G74 (U124 OC latch), SN74LVC1G08 (U121 BRANCH_ON′ third input), SN74LVC1G11 (U126 FORCE̅ = SUP_OK ∧ WDO ∧ UI_ALLOW) and SN74HC165 (U123 status byte 2). The interlock uses the spare input of the existing BL_EN_out AND3 (0 gates). RILIM is a value change. SMT joints +108; unique extended parts 90 → 100.

| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |
|---|---|---|---|
| 1 | 1048.47 | 1091.66 | +43.19 |
| 2 | 617.00 | 638.59 | +21.59 |
| 10 | 400.24 | 409.28 | +9.04 |
| 100 | 301.74 | 306.87 | +5.14 |

## Summary keys

- OCP-DIV: 715 k / 523 k
- OCP-TAU-MS: 28.7 / 30.2 / 31.7
- OCP-TRIP-MA: 562 / 592 / 623
- OCP-RILIM: 64.9 k: 360 / 406 / 459 mA (need 320 mA)
- OCP-IABS-MA: 1177
- OCP-TOFF-S: 0.46–1.19
- OCP-TDIS-MS: 2.06
- OCP-TRE-MS: 4.8 (stress 0.99, residual ≤ 9.89 mV, T_off ≥ 0.454 s)
- OCP-NORM-PK-MA: 525.7
- OCP-NORM-MARGIN: +6.9 %
- OCP-STRESS-PK-MA: 552.3
- OCP-VA-1S: 4.992
- OCP-VA-1S-SHAPE: hard: I_OS max, rest TX (T_off = 0 (U120 stuck high / C_T open / residual))
- OCP-FS-FAULT-VA: 16.66
- OCP-FS-NORM-VA: 15.84 / 3.172
- OCP-D-VA: 3.225
- OCP-REP-PRE: 0.967
- OCP-REP-O2: 0.474
- OCP-G: unreachable (sustained G load); low-line effect no worse than baseline
- OCP-G-LOCK: lock ≤ 1.47 s after onset; extra below-PF time ≤ 0.01 s; LOWPK run ≤ 0; terminal peak ≥ 15.90 V; corners worse than baseline 0
- OCP-G-NOLOCK: corners worse than baseline without the lock: 4
- OCP-G-WORSE: 0
- OCP-DU6-MJ: 8.7
- OCP-R96-MV: 23.9
- OCP-VSYS-MIN: 3.176
- OCP-COST: 1: +43.19 / 2: +21.59 / 10: +9.04 / 100: +5.14
- OCP-BASE: 1048.47 / 617.00 / 400.24 / 301.74
