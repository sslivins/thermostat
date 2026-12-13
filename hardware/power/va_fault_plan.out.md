# H-VA-FAULT plan rev 3 numbers (va_fault_plan.py): O2 + interlock + UI lock, PLAN ONLY

Calculations, not measurements. 400 steps/cycle, 60 Hz, Python 3.12.16. Set point 1.30 W, I_CAP max 370.5 mA at VBUCK 3.509 V. Rest (screen on, hold-up recharge, radar AWAKE window 12.93 mW) 0.8733 W; with continuous RX 1.2399 W; radar island peak 0.311 W. Review returns #8 7680493133 and 7681962696.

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

Largest sensed current with a branch fault I_abs = rest with a 21 dBm burst and the radar island at peak + I_OS max = **1179 mA** (4.136 W).

## 3. Latch and minimum off-time

| Quantity | Value | Basis |
|---|---|---|
| T_off min | **0.462 s** | R_T −1 %, C_T −30 %, V_Q = V_SYS max 3.533 V, leakage +0.10 µA (charging), U120 V_IT+ min 0.490 V, C_T from 0 V |
| T_off max | **1.188 s** | R_T +1 %, C_T +25 %, V_Q = V_SYS min 3.200 V, leakage −1.05 µA (discharging; V∞ 2.720 V), V_IT+ max 0.510 V |
| Discharge to 1 mV | ≤ 2.06 ms | R_D 10 Ω + R_DS(on) ≤ 10 Ω [E], C_T +25 %, from V_SYS max + 0.3 V |
| Discharge below V_IT− (U120 output low, clear released) | ≤ 0.52 ms | same |
| Fastest re-trip after a clear | ≥ **4.8 ms** | τ min, from the highest rest 450 mA, at I_abs 1179 mA, trip min |
| TRIP release after the branch goes off | ≤ 20 ms ≪ T_off min | τ max, from the trip max to the release min 540 mA; filtered rest with the branch off (RX + 21 dBm bursts, radar AWAKE) peaks at 443 mA (stress, radar at peak continuously: 535 mA) |
| Fastest re-trip, stress (radar island at peak continuously) | ≥ 0.92 ms | from 542 mA; C_T residual ≤ 13.01 mV (from V_IT+ max, τ_d 0.25 ms), next T_off ≥ 0.451 s |

At the clear C_T sits at V_IT+ (≤ 0.510 V), not at V_SYS. The legal re-trip spacing (4.8 ms) is 19 discharge time constants, so the next T_off starts from ≈ 0 V; even the stress re-trip (0.92 ms) leaves ≤ 13.01 mV and T_off ≥ 0.451 s. The rest with the branch off (filtered peak 443 mA) is below the release minimum (540 mA), so TRIP always falls and the clear is never blocked. A residual start voltage v0 shortens T_off: T_off(v0) at v0 = 0.1 / 0.2 / 0.3 V = 0.373 / 0.282 / 0.187 s; any v0 (down to T_off = 0, e.g. U120 stuck high) is covered by the retry cases of §5, which use T_off = 0 as a fault variant.

**Off interval from the set or the first force assertion (rev 3, P-OC4 reconciliation).** C_T only charges while Q = 1 with FORCE = 0 and is discharged by Q97 whenever OC_OK = 1 or FORCE = 1. A force pulse of width t_p during a running T_off leaves C_T at v ≤ v_start·e^(−t_p/τ_d) (v_start < V_IT+ max 0.510 V while T_off runs), never above the pre-pulse value, so the remaining time can only grow: **the off interval measured from the latch set or from the first force assertion is ≥ T_off min 0.462 s for every force pulse width**. Measured from the release alone it is shorter only when the pulse hit a T_off already in progress:

| Force pulse t_p during T_off | C_T left (from V_IT+ max 0.510 V) | T_off from the release | Off interval from the set |
|---|---|---|---|
| 0.1 ms | 341.9 mV | 0.147 s | ≥ 0.462 s |
| 0.5 ms | 69.0 mV | 0.401 s | ≥ 0.462 s |
| 1.0 ms | 9.3 mV | 0.454 s | ≥ 0.462 s |
| 2.0 ms | 0.2 mV | 0.462 s | ≥ 0.462 s |
| 5.0 ms | 0.0 mV | 0.462 s | ≥ 0.462 s |

At power-up and after any S31 reset UI_ALLOW is low (4.7 k pull-down; PCA9536 POR = inputs) until firmware writes it after the first valid poll, so FORCE is held for the whole boot (≫ the 2.06 ms discharge) and the first T_off starts from ≤ 1 mV. A missed PCA9536 POR (SCPS125H §10.1) is the U127 stuck row of plan §2.8.

## 4. No nuisance trip: filtered peak at τ min against the trip minimum

| Case | Filtered peak mA | Trip min mA | Margin |
|---|---|---|---|
| N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms | 463.2 | 562 | +21.4 % |
| N2 N1 + U90 enable inrush I_OS max 3 ms coincident | 499.0 | 562 | +12.7 % |
| N3 N2 + radar step 88 mA unthrottled 19 ms at each block | 526.0 | 562 | +6.9 % |
| N4 DU3 6 + 4 ms at 95 ms + radar 19 ms + inrush | 496.2 | 562 | +13.3 % |
| N5 DU3 2 × 5 ms at 50 ms + radar 19 ms + inrush | 485.0 | 562 | +15.9 % |
| S1 sensitivity: N3 with every throttle settle 19 ms | 552.3 | 562 | +1.8 % |
| S2 stress: radar at peak continuously (illegal overlap) + N2 | 518.9 | 562 | +8.3 % |
| S3 stress: S2 with every throttle settle 19 ms | 525.2 | 562 | +7.0 % |

Worst legal normal peak **526.0 mA**, margin **+6.9 %**; worst including the sensitivity and stress rows 552.3 mA (+1.8 %).

## 5. Closed-loop single-fault envelope from 1 s

Closed loop (§ model): filter τ max 31.7 ms, trip max 623 mA, release max 598 mA, latch, T_off min 0.462 s from the set, clear only with TRIP low, branch off 3 ms after the set (TPS2553 t_off max), on at once after the clear (t_on 0, earliest). The radar island stays on through trips (the U117 clear is not credited). Bridge at the 24 corners (17.5–33 VAC × C ±20 % × R_S ±5 %) × 4 fault-onset phases; VA = max sliding 200 ms window from 1 s. 6528 runs.

| Shape | Variant | Trips in 2.2 s | Worst VA from 1 s | ≤ 5.1? |
|---|---|---|---|---|
| near: constant just under the trip max, rest RX | T_off min | 0 | 4.825 | yes |
| near: constant just under the trip max, rest TX | T_off min | 2 | 4.415 | yes |
| near: constant just under the trip max, rest TX+RAD | T_off min | 2 | 4.415 | yes |
| slow: 1.002 × trip max, rest RX | T_off min | 4 | 4.610 | yes |
| slow: 1.002 × trip max, rest RX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 20 | 4.806 | yes |
| slow: 1.002 × trip max, rest RX | late set 10 ms, T_off min | 4 | 4.683 | yes |
| slow: 1.002 × trip max, rest RX | double fault: late set 10 ms + T_off = 0 | 18 | 4.806 | not scored (double fault) |
| slow: 1.005 × trip max, rest RX | T_off min | 4 | 4.389 | yes |
| slow: 1.010 × trip max, rest RX | T_off min | 4 | 4.219 | yes |
| slow: 1.020 × trip max, rest RX | T_off min | 4 | 4.051 | yes |
| slow: 1.020 × trip max, rest RX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 52 | 4.815 | yes |
| slow: 1.020 × trip max, rest RX | late set 10 ms, T_off min | 4 | 4.145 | yes |
| slow: 1.020 × trip max, rest RX | double fault: late set 10 ms + T_off = 0 | 41 | 4.827 | not scored (double fault) |
| slow: 1.050 × trip max, rest RX | T_off min | 4 | 3.846 | yes |
| slow: 1.100 × trip max, rest RX | T_off min | 5 | 3.713 | yes |
| slow: 1.200 × trip max, rest RX | T_off min | 5 | 3.613 | yes |
| hard: I_OS max, rest RX | T_off min | 5 | 3.573 | yes |
| hard: I_OS max, rest RX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 181 | 4.942 | yes |
| hard: I_OS max, rest RX | late set 10 ms, T_off min | 5 | 3.768 | yes |
| hard: I_OS max, rest RX | double fault: late set 10 ms + T_off = 0 | 81 | 5.148 | not scored (double fault) |
| slow: 1.002 × trip max, rest TX | T_off min | 4 | 4.796 | yes |
| slow: 1.002 × trip max, rest TX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 10 | 4.796 | yes |
| slow: 1.002 × trip max, rest TX | late set 10 ms, T_off min | 4 | 4.826 | yes |
| slow: 1.002 × trip max, rest TX | double fault: late set 10 ms + T_off = 0 | 10 | 4.826 | not scored (double fault) |
| slow: 1.005 × trip max, rest TX | T_off min | 4 | 4.808 | yes |
| slow: 1.010 × trip max, rest TX | T_off min | 4 | 4.828 | yes |
| slow: 1.020 × trip max, rest TX | T_off min | 4 | 4.865 | yes |
| slow: 1.020 × trip max, rest TX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 10 | 4.865 | yes |
| slow: 1.020 × trip max, rest TX | late set 10 ms, T_off min | 4 | 4.898 | yes |
| slow: 1.020 × trip max, rest TX | double fault: late set 10 ms + T_off = 0 | 10 | 4.898 | not scored (double fault) |
| slow: 1.050 × trip max, rest TX | T_off min | 4 | 4.040 | yes |
| slow: 1.100 × trip max, rest TX | T_off min | 5 | 3.840 | yes |
| slow: 1.200 × trip max, rest TX | T_off min | 5 | 3.709 | yes |
| hard: I_OS max, rest TX | T_off min | 5 | 3.687 | yes |
| hard: I_OS max, rest TX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 175 | 4.992 | yes |
| hard: I_OS max, rest TX | late set 10 ms, T_off min | 5 | 3.845 | yes |
| hard: I_OS max, rest TX | double fault: late set 10 ms + T_off = 0 | 78 | 5.174 | not scored (double fault) |
| slow: 1.002 × trip max, rest TX+RAD | T_off min | 4 | 4.812 | yes |
| slow: 1.002 × trip max, rest TX+RAD | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 10 | 4.812 | yes |
| slow: 1.002 × trip max, rest TX+RAD | late set 10 ms, T_off min | 4 | 4.831 | yes |
| slow: 1.002 × trip max, rest TX+RAD | double fault: late set 10 ms + T_off = 0 | 10 | 4.831 | not scored (double fault) |
| slow: 1.005 × trip max, rest TX+RAD | T_off min | 4 | 4.824 | yes |
| slow: 1.010 × trip max, rest TX+RAD | T_off min | 4 | 4.844 | yes |
| slow: 1.020 × trip max, rest TX+RAD | T_off min | 4 | 4.882 | yes |
| slow: 1.020 × trip max, rest TX+RAD | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 10 | 4.882 | yes |
| slow: 1.020 × trip max, rest TX+RAD | late set 10 ms, T_off min | 4 | 4.904 | yes |
| slow: 1.020 × trip max, rest TX+RAD | double fault: late set 10 ms + T_off = 0 | 10 | 4.904 | not scored (double fault) |
| slow: 1.050 × trip max, rest TX+RAD | T_off min | 5 | 4.267 | yes |
| slow: 1.100 × trip max, rest TX+RAD | T_off min | 5 | 4.128 | yes |
| slow: 1.200 × trip max, rest TX+RAD | T_off min | 5 | 4.065 | yes |
| hard: I_OS max, rest TX+RAD | T_off min | 5 | 4.031 | yes |
| hard: I_OS max, rest TX+RAD | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 142 | 4.980 | yes |
| hard: I_OS max, rest TX+RAD | late set 10 ms, T_off min | 5 | 4.237 | yes |
| hard: I_OS max, rest TX+RAD | double fault: late set 10 ms + T_off = 0 | 62 | 5.292 | not scored (double fault) |
| pulsed: I_OS max for 0.54 ms every 1 ms, rest RX | T_off min | 0 | 4.620 | yes |
| pulsed: I_OS max for 0.21 ms every 1 ms, rest TX+RAD | T_off min | 0 | 4.282 | yes |
| pulsed: I_OS max for 2.83 ms every 5 ms, rest RX | T_off min | 0 | 4.752 | yes |
| pulsed: I_OS max for 1.08 ms every 5 ms, rest TX+RAD | T_off min | 0 | 4.360 | yes |
| pulsed: I_OS max for 10.17 ms every 20 ms, rest RX | T_off min | 0 | 4.599 | yes |
| pulsed: I_OS max for 4.33 ms every 20 ms, rest TX+RAD | T_off min | 0 | 4.382 | yes |
| pulsed: I_OS max for 19.83 ms every 50 ms, rest RX | T_off min | 0 | 4.310 | yes |
| pulsed: I_OS max for 7.04 ms every 50 ms, rest TX+RAD | T_off min | 0 | 4.170 | yes |
| pulsed: I_OS max for 26.17 ms every 100 ms, rest RX | T_off min | 0 | 3.924 | yes |
| pulsed: I_OS max for 8.33 ms every 100 ms, rest TX+RAD | T_off min | 0 | 4.000 | yes |
| pulsed: I_OS max for 27.92 ms every 200 ms, rest RX | T_off min | 0 | 3.508 | yes |
| pulsed: I_OS max for 8.67 ms every 200 ms, rest TX+RAD | T_off min | 0 | 3.866 | yes |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest RX | T_off min | 5 | 3.709 | yes |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD | T_off min | 5 | 4.783 | yes |

Worst single-fault VA from 1 s: **4.992 VA** (hard: I_OS max, rest TX (T_off = 0 (U120 stuck high / U125 stuck low / C_T open))); by family: near 4.825; slow 4.904; hard 4.992; pulsed 4.752; extremal 4.783. Late set 10 ms with T_off min (the missed/late-edge model; the rev 3 level set has no edge to miss): ≤ 4.904 VA. The double fault late set + T_off = 0 reaches 5.292 VA; it is reported, not scored (two independent failures, outside the §17.2 single-fault class).

## 6. First second with the closed-loop fault; normal first second, state D and IL3 with the live loads

| Fault from the event (cold, 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases) | First second | From 1 s |
|---|---|---|
| hard (closed loop, power-up force ignored) | 16.66 | 4.010 |
| near (closed loop, power-up force ignored) | 16.31 | 4.412 |
| extremal (closed loop, power-up force ignored) | 16.65 | 4.258 |

Fault: first second **16.66 VA ≤ 17.0**, from 1 s 4.412 ≤ 5.1.

Normal (live): rest 873 mW = REST_MAX 855 + radar AWAKE average 12.9 + plan parts 5 mW; new I_OS max inrush 1611 mW for 3 ms; cold and 0.3–5 s returns, 17.5–33 VAC, 8 phases: first second **15.84 VA ≤ 16** (pass), from 1 s **3.175 VA ≤ 3.25** (pass).

IL3 (ordering error = single fault, Q-R18): the radar island at peak 311 mW continuously with the panel and backlight on and no second fault: first second **16.01 VA ≤ 17.0** (pass), from 1 s **3.659 VA ≤ 5.1** (pass).

State D (live): base max(P_CAP, rest with continuous RX) = 1300 mW, 21 dBm burst 10 ms / 200 ms, new inrush at 1.5 s, 24 corners × 4 phases, from 1 s: **3.227 VA ≤ 3.25** (pass). Sensitivity: the radar island at peak (+298 mW) for 19 ms coinciding with each Wi-Fi burst (worst alignment): **3.292 VA** (> 3.25; **flagged**).

## 7. R_S thermal replica (τ 10 s, trip min 1.0 W), 40 s

| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |
|---|---|---|---|---|
| pre-O2 fault (I_OS 76.8 k, sustained) | 0.972 | 0.437 | 0.251 | +0.028 W |
| near: constant just under the trip max, rest TX+RAD | 0.474 | 0.250 | 0.147 | +0.526 W |
| slow: 1.002 × trip max, rest TX+RAD | 0.374 | 0.202 | 0.120 | +0.626 W |
| hard: I_OS max, rest TX+RAD | 0.340 | 0.186 | 0.110 | +0.660 W |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD | 0.350 | 0.190 | 0.113 | +0.650 W |
| pulsed: I_OS max for 4.33 ms every 20 ms, rest TX+RAD | 0.466 | 0.246 | 0.144 | +0.534 W |

With O2 the worst replica peak is **0.474 W** (margin +0.526 W).

## 8. State G and the heating path through lock, hold-off and unlock (display-branch fault at low line)

Rework §4 state G (Q90 short or loop open, branch held at I_OS max) needs a sustained branch current above the trip; §5 shows O2 turns every such load into a latched retry, so the sustained G load is unreachable. This section covers the residual low-line effect of a branch fault on the heating path, run from the fault onset through the lock, the 30 s hold-off, the earliest unlock trial and the re-lock, to 46 s.

Bus model as rework.sim with the LL latch on V_bus at the band ends 16.33 / 16.62 V (preset while V_bus < V_LL; PRE̅ wins), U90 off 3 ms after SHED or OC, DU8 re-arm with the worst delays (poll 10 ms, first CH1 burst 80 ms, 16.9 V held 100 ms, pulse 150 ms after qualification, read-back at the next poll, one retry, then the persistent path at 1 s). Fault from 1.0 s: the branch draws I_F whenever U90 conducts; rest = continuous RX + 21 dBm bursts (not reduced while shed). **Baseline** = the same corner and AC phase with no fault: the branch conducts and the throttle fills it to the set point (max(0, I_CAP − rest)), today's firmware. **Lock rev 3** = FW-UI-LOCK rev 3 (plan §2.6): counted locks (a) failed retry read-back, (b) second recurrence ≤ 1 s, (c) a valid READY poll with OC_OK = 0; the ARMING state (T_off running after a release) is never counted and times out at 1.25 s as STUCK_OFF (not counted). The UI_ALLOW write takes effect 12 ms after the deciding poll. Unlock at the earliest: 30 s of continuous SHED = 0 with valid polls, then a touch at once.

Heating-path terms (contract): **HU11** CHG_INH from the half-cycle bus valley (enter < 17.0 V for 1 s, exit > 17.4 V for 10 s); **Q_CELL closed** = SHED = 0 and CHG_INH released (HU13 case e); **MODE** = V_bus < PF max 13.905 V (upper bound on MODE = 1); **HU5 acquisition** = a 111 ms window with Q_CELL closed and MODE = 0 (100 ms + poll + scan); **HU13** = an acquisition within 10 s of each origin; **HU7** = a MODE episode that starts with no acquisition since the previous one. Origins every 0.1 s from 1.0 to 36 s. A fault row is **worse** if it loses any origin its baseline keeps, has more HU7 events, a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a terminal peak newly below PFB.

| Line | C | F1 | V_LL | AC ph | Firmware | I_F | Bus min V | Longest MODE s | Min terminal peak rms-eq | LOWPK run | Sheds | CHG_INH | HU7 events | Origins without HU5 | Locks / unlocks (s, cause) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 17.5 | 0.8 | bound | 16.33 | 0 | today | I_OS max | 13.19 | 0.00 | 16.24 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | today | I_OS max | 12.15 | 0.00 | 16.04 | 0 | 1 | yes | 1 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | today | none (baseline) | 14.42 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | today | none (baseline) | 14.89 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | today | ½ I_OS max | 13.76 | 0.00 | 16.32 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | today | ½ I_OS max | 13.43 | 0.00 | 16.19 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 13.19 | 0.00 | 16.24 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 12.15 | 0.00 | 16.04 | 0 | 1 | yes | 1 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 13.76 | 0.00 | 16.32 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 13.43 | 0.00 | 16.19 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | today | I_OS max | 14.42 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | today | I_OS max | 14.89 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | today | none (baseline) | 14.42 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | today | none (baseline) | 14.89 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | today | ½ I_OS max | 14.42 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | today | ½ I_OS max | 14.89 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 14.42 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 14.89 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 14.42 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 14.89 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | today | I_OS max | 14.00 | 0.00 | 16.11 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 90 | today | I_OS max | 13.21 | 0.00 | 15.89 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | today | none (baseline) | 15.79 | 0.00 | 16.34 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 90 | today | none (baseline) | 16.14 | 0.00 | 16.30 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | today | ½ I_OS max | 13.87 | 0.00 | 16.10 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 90 | today | ½ I_OS max | 14.72 | 0.00 | 16.07 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 14.00 | 0.00 | 16.11 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 13.21 | 0.00 | 15.89 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 13.87 | 0.00 | 16.10 | 0 | 113 | no | 0 | 340 | 1.71 Lb |
| 17.5 | 0.8 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 14.72 | 0.00 | 16.07 | 0 | 113 | no | 0 | 340 | 1.71 Lb |
| 17.5 | 0.8 | typ | 16.62 | 0 | today | I_OS max | 14.57 | 0.00 | 16.14 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 90 | today | I_OS max | 13.22 | 0.00 | 15.91 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 0 | today | none (baseline) | 15.79 | 0.00 | 16.34 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 90 | today | none (baseline) | 16.14 | 0.00 | 16.30 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 0 | today | ½ I_OS max | 15.11 | 0.00 | 16.26 | 0 | 77 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 90 | today | ½ I_OS max | 14.72 | 0.00 | 16.08 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 14.57 | 0.00 | 16.14 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 13.22 | 0.00 | 15.91 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 15.11 | 0.00 | 16.26 | 0 | 113 | no | 0 | 340 | 1.71 Lb |
| 17.5 | 0.8 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 14.72 | 0.00 | 16.08 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 1.2 | bound | 16.33 | 0 | today | I_OS max | 14.32 | 0.00 | 16.29 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 90 | today | I_OS max | 13.84 | 0.00 | 16.17 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 0 | today | none (baseline) | 15.38 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 90 | today | none (baseline) | 15.71 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 0 | today | ½ I_OS max | 14.80 | 0.00 | 16.35 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 90 | today | ½ I_OS max | 14.72 | 0.00 | 16.28 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 14.32 | 0.00 | 16.29 | 0 | 113 | yes | 0 | 351 | 1.70 La |
| 17.5 | 1.2 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 13.84 | 0.00 | 16.17 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 14.80 | 0.00 | 16.35 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 14.72 | 0.00 | 16.28 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.62 | 0 | today | I_OS max | 14.42 | 0.00 | 16.30 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 90 | today | I_OS max | 13.96 | 0.00 | 16.19 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 0 | today | none (baseline) | 15.38 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 90 | today | none (baseline) | 15.71 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 0 | today | ½ I_OS max | 14.87 | 0.00 | 16.36 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 90 | today | ½ I_OS max | 14.78 | 0.00 | 16.29 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 14.42 | 0.00 | 16.30 | 0 | 113 | yes | 0 | 351 | 1.70 La |
| 17.5 | 1.2 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 13.96 | 0.00 | 16.19 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 14.87 | 0.00 | 16.36 | 0 | 113 | yes | 0 | 351 | 1.70 La |
| 17.5 | 1.2 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 14.78 | 0.00 | 16.29 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | typ | 16.33 | 0 | today | I_OS max | 13.96 | 0.00 | 15.96 | 0 | 77 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 90 | today | I_OS max | 15.03 | 0.00 | 15.97 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 0 | today | none (baseline) | 16.68 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.33 | 90 | today | none (baseline) | 16.97 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.33 | 0 | today | ½ I_OS max | 15.34 | 0.00 | 16.13 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 90 | today | ½ I_OS max | 15.08 | 0.00 | 16.03 | 0 | 127 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 13.96 | 0.00 | 15.96 | 0 | 8 | no | 0 | 0 | 2.47 La; 34.07 La; 32.88 U |
| 17.5 | 1.2 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 14.90 | 0.00 | 15.97 | 0 | 7 | no | 0 | 0 | 1.69 La; 33.56 La; 32.04 U |
| 17.5 | 1.2 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 15.34 | 0.00 | 16.13 | 0 | 6 | no | 0 | 0 | 1.71 Lb; 33.30 Lb; 32.08 U |
| 17.5 | 1.2 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 16.02 | 0.00 | 16.15 | 0 | 6 | no | 0 | 0 | 1.73 Lb; 33.30 Lb; 32.08 U |
| 17.5 | 1.2 | typ | 16.62 | 0 | today | I_OS max | 14.11 | 0.00 | 15.98 | 0 | 48 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 90 | today | I_OS max | 15.03 | 0.00 | 16.00 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 0 | today | none (baseline) | 16.68 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.62 | 90 | today | none (baseline) | 16.97 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.62 | 0 | today | ½ I_OS max | 15.34 | 0.00 | 16.14 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 90 | today | ½ I_OS max | 15.38 | 0.00 | 16.07 | 0 | 129 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 14.11 | 0.00 | 15.98 | 0 | 8 | no | 0 | 0 | 2.47 La; 34.07 La; 32.88 U |
| 17.5 | 1.2 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 14.90 | 0.00 | 15.99 | 0 | 6 | no | 0 | 0 | 1.69 La; 33.21 La; 32.04 U |
| 17.5 | 1.2 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 15.34 | 0.00 | 16.14 | 0 | 6 | no | 0 | 0 | 1.71 Lb; 33.28 Lb; 32.08 U |
| 17.5 | 1.2 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 16.02 | 0.00 | 16.15 | 0 | 6 | no | 0 | 0 | 1.71 Lb; 33.25 Lb; 32.06 U |
| 20.0 | 0.8 | bound | 16.33 | 0 | today | I_OS max | 15.34 | 0.00 | 19.79 | 0 | 9 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 90 | today | I_OS max | 15.37 | 0.00 | 19.77 | 0 | 7 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 0 | today | none (baseline) | 19.92 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 90 | today | none (baseline) | 20.19 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 0 | today | ½ I_OS max | 17.74 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 90 | today | ½ I_OS max | 17.66 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 16.54 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 16.50 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 17.52 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 17.67 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | bound | 16.62 | 0 | today | I_OS max | 15.18 | 0.00 | 19.79 | 0 | 14 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 90 | today | I_OS max | 15.54 | 0.00 | 19.77 | 0 | 15 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 0 | today | none (baseline) | 19.92 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 90 | today | none (baseline) | 20.19 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 0 | today | ½ I_OS max | 17.74 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 90 | today | ½ I_OS max | 17.66 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 16.54 | 0.00 | 19.80 | 0 | 1 | no | 0 | 0 | 1.02 Lc; 31.87 Lc; 31.37 U |
| 20.0 | 0.8 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 16.50 | 0.00 | 19.80 | 0 | 1 | no | 0 | 0 | 1.38 Lc; 31.92 Lc; 31.41 U |
| 20.0 | 0.8 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 17.52 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 17.67 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.33 | 0 | today | I_OS max | 17.38 | 0.00 | 19.77 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 90 | today | I_OS max | 17.46 | 0.00 | 19.76 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 0 | today | none (baseline) | 21.09 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 90 | today | none (baseline) | 21.25 | 0.00 | 19.85 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 0 | today | ½ I_OS max | 19.53 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 90 | today | ½ I_OS max | 19.30 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 18.18 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 18.33 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 19.32 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 19.31 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.62 | 0 | today | I_OS max | 17.38 | 0.00 | 19.77 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 90 | today | I_OS max | 17.46 | 0.00 | 19.76 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 0 | today | none (baseline) | 21.09 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 90 | today | none (baseline) | 21.25 | 0.00 | 19.85 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 0 | today | ½ I_OS max | 19.53 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 90 | today | ½ I_OS max | 19.30 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 18.18 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 18.33 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 19.32 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 19.31 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.33 | 0 | today | I_OS max | 17.22 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 90 | today | I_OS max | 17.12 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 0 | today | none (baseline) | 20.66 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 90 | today | none (baseline) | 20.89 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 0 | today | ½ I_OS max | 18.59 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 90 | today | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 17.87 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 18.04 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 18.45 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.62 | 0 | today | I_OS max | 17.22 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 90 | today | I_OS max | 17.12 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 0 | today | none (baseline) | 20.66 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 90 | today | none (baseline) | 20.89 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 0 | today | ½ I_OS max | 18.59 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 90 | today | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 17.87 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 18.04 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 18.45 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.33 | 0 | today | I_OS max | 18.90 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 90 | today | I_OS max | 18.88 | 0.00 | 19.77 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 0 | today | none (baseline) | 21.79 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 90 | today | none (baseline) | 21.95 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 0 | today | ½ I_OS max | 20.31 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 90 | today | ½ I_OS max | 20.21 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 19.54 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 19.56 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 20.18 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 20.22 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.62 | 0 | today | I_OS max | 18.90 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 90 | today | I_OS max | 18.88 | 0.00 | 19.77 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 0 | today | none (baseline) | 21.79 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 90 | today | none (baseline) | 21.95 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 0 | today | ½ I_OS max | 20.31 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 90 | today | ½ I_OS max | 20.21 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 19.54 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 19.56 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 20.18 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 20.22 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |

With FW-UI-LOCK rev 3 every fault row is scored against its own baseline (same line, C, F1, V_LL and AC phase): **0 rows worse** (none). Origins lost by phase: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0. First lock ≤ 1.47 s after onset; the earliest unlock ≥ 30.03 s after it; longest MODE episode ≤ 0.00 s; LOWPK run ≤ 0 (AC_OK needs ≥ 3 to drop); terminal peak ≥ 15.89 V (PFB 8.37 V). Without the lock: **8 rows worse**, which is why the lock is needed. A baseline origin without HU5 is the existing low-line state (HU11 CHG_INH or HU13 case e, XC_BLOCKED_INH), not caused by the display. 2 rows ((17.5, 0.8, 'bound', 16.33, False, 'I_OS max', '90'); (17.5, 0.8, 'bound', 16.33, True, 'I_OS max', '90')) add a MODE episode at the fault onset (the bus dips below PF max before the LL shed lands, with or without the lock) in a corner whose baseline has no HU5 window at any origin, so HU13 opens the outputs there at origin + 10 s in the baseline as well. The HU7 term can bring that opening forward by ≤ 10 s (to the onset); the lock cannot change it because the LL shed, not the OC trip, ends the onset dip. Reported as moot (same outcome, earlier) and flagged to the lead, not scored worse.

## 9. DU6 per-session store bound (enforceable for intermittent draw and repeated enables)

The store feeds V_BR only while V_BR < the boost set point (3.106 V), i.e. exactly while VBR_OK is low. Rev 3 adds **U131 VBR_LOW_SEEN** (SN74LVC1G74, PRE̅ = VBR_OK, CLR̅ = PCA9536 P1 STARVE_CLR̅, Q → status byte 2 bit 4): any store draw of any length since the last poll sets it, so intermittent episodes shorter than a poll cannot be missed. **FW-UI-STARVE** (per DU1 session, counter in RTC memory, cleared at POR or a new DU1 session): each valid poll that reads bit 4 = 1 with BL_EN high and SHED = 0 adds the elapsed poll interval (≤ 15 ms, the poll watchdog) to the session total and then pulses STARVE_CLR̅; at a cumulative 50 ms BL_EN goes low and the display locks (cause starve, counted, same hold-off as §2.6). Each poll interval is charged to exactly one budget: DU8 (SHED = 1) or STARVE (SHED = 0).

| Interval | Store draw | Bound |
|---|---|---|
| Branch over-current until the trip (any trip time) | counted by STARVE only if V_BR sags below the set point | ≤ the STARVE cap |
| Trip → branch off (≤ 3 ms) | the latch set drops BL_PERMIT (Q99) → BL_EN_out → CTRL low before U90 opens | gate order; any residue is counted by STARVE |
| Each re-enable (U90 t_on ≤ 3 ms, OC retries, unlock trials, warm resets) | counted by STARVE | ≤ the STARVE cap; the number of enables does not enter the bound |
| Re-enables per session | ≤ 4 (FW-UI-LOCK cap, RTC; a warm reset counts; POR gets one immediate trial) | does not change the bound |
| Firmware hung | ≤ 4 hardware retries before WDO (≤ 1.84 s / T_off min + 1), inside the existing hang allowance 0.2223 J (LED on the store for the whole WDO interval) | existing |
| All store draw with SHED = 0, firmware alive (non-branch starvation, intermittent, near-threshold trips, re-enables) | ≤ (50 + 15 + 1) ms × P_LED 121 mW = **7.98 mJ** per session | FW-UI-STARVE cap |
| Radar re-edges | 0 J: the island is on VBUCK, not the store | power path |

Per-session O2 debit (firmware alive, DU1): ≤ **7.98 mJ**, independent of the trip deadline, the retry count and the episode pattern. Existing DU6 worst allocation 0.7153 J of 0.779 J leaves 63.7 mJ; margin after O2 **+55.7 mJ**. U131 stuck-low (never sets) is a latent loss of the count: P-OC8 inspection and the IL5 injection; with U131 stuck high the cap is reached in ≤ 4 polls (fail-dark).

## 10. R96 drop against the downstream rail

R96 sits between the LMR38020 output node (FB sense, regulated 3.391–3.509 V) and every VBUCK load, outside the loop. Drop ≤ 23.9 mV at I_abs 1179 mA (R96 +1.5 %); at the rail_e V_SYS-min case (0.698 A) 14.2 mV. V_SYS min 3.200 V → **3.176 V** (bounding with I_abs): +26 mV to P8 3.15 V and +39 mV to the supervisor max (3.137 V = 3.200 − 0.063). Downstream VBUCK minimum 3.367 V for U90/U112/TPS61169 inputs (all ≤ 3.0 V minimum input) [verify each at apply].

## 11. Cost delta (frozen estimator bom_totals.py, variant e)

Added rows: 12; quantity +2 on SN74LVC1G74 (U124 OC latch, U131 VBR_LOW_SEEN), +1 on SN74LVC1G08 (U130 TPS61169 CTRL = BL_PWM ∧ BL_EN_out), SN74LVC1G11 (U121 BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅), SN74LVC1G32 (U129 Q97 gate = OC_OK ∨ FORCE) and SN74HC165 (U123 status byte 2). BL_EN_out uses the spare input of the existing AND3 for BL_PERMIT (0 gates). RILIM is a value change. SMT joints +138; unique extended parts 90 → 101.

| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |
|---|---|---|---|
| 1 | 1048.47 | 1096.07 | +47.60 |
| 2 | 617.00 | 640.80 | +23.80 |
| 10 | 400.24 | 410.22 | +9.98 |
| 100 | 301.74 | 307.43 | +5.70 |

## Summary keys

- OCP-DIV: 715 k / 523 k
- OCP-TAU-MS: 28.7 / 30.2 / 31.7
- OCP-TRIP-MA: 562 / 592 / 623
- OCP-RILIM: 64.9 k: 360 / 406 / 459 mA (need 320 mA)
- OCP-IABS-MA: 1179
- OCP-TOFF-SET: 0.462
- OCP-TOFF-S: 0.46–1.19
- OCP-TDIS-MS: 2.06
- OCP-TRE-MS: 4.8 (stress 0.92, residual ≤ 13.01 mV, T_off ≥ 0.451 s)
- OCP-NORM-PK-MA: 526.0
- OCP-NORM-MARGIN: +6.9 %
- OCP-STRESS-PK-MA: 552.3
- OCP-VA-1S: 4.992
- OCP-VA-1S-SHAPE: hard: I_OS max, rest TX (T_off = 0 (U120 stuck high / U125 stuck low / C_T open))
- OCP-VA-LATE: 4.904
- OCP-VA-DOUBLE: 5.292
- OCP-FS-FAULT-VA: 16.66
- OCP-FS-NORM-VA: 15.84 / 3.175
- OCP-IL3-VA: 16.01 / 3.659
- OCP-D-VA: 3.227
- OCP-D-RAD-VA: 3.292
- OCP-REP-PRE: 0.972
- OCP-REP-O2: 0.474
- OCP-G: unreachable (sustained G load); heating path no worse than baseline through unlock
- OCP-G-LOCK: first lock ≤ 1.47 s after onset; earliest unlock ≥ 30.03 s after it; longest MODE ≤ 0.00 s; LOWPK run ≤ 0; terminal peak ≥ 15.89 V; corners worse than baseline 0
- OCP-G-NOLOCK: corners worse than baseline without the lock: 8 of 64
- OCP-G-WORSE: 0
- OCP-G-MOOT: 2 rows with an extra MODE episode in a baseline with no HU5 window at any origin
- OCP-G-PHASE: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0
- OCP-DU6-MJ: 7.98
- OCP-DU6-MARGIN: +55.7
- OCP-R96-MV: 23.9
- OCP-VSYS-MIN: 3.176
- OCP-COST: 1: +47.60 / 2: +23.80 / 10: +9.98 / 100: +5.70
- OCP-BASE: 1048.47 / 617.00 / 400.24 / 301.74
