# H-VA-FAULT plan rev 6 numbers (va_fault_plan.py): O2 + interlock + UI lock + poll one-shot + clocked clear, PLAN ONLY

Calculations, not measurements. 400 steps/cycle, 60 Hz, Python 3.12.16. Set point 1.30 W, I_CAP max 370.5 mA at VBUCK 3.509 V. Rest (screen on, hold-up recharge, radar AWAKE window 12.93 mW) 0.8758 W; with continuous RX 1.2424 W; radar island peak 0.311 W. Review returns #8 7680493133, 7681962696, 7683241457, 7682902984, 7684593122 and 7685933074 (rev 6).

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

Largest sensed current with a branch fault I_abs = rest with a 21 dBm burst and the radar island at peak + I_OS max = **1180 mA** (4.139 W).

## 3. Latch and minimum off-time

| Quantity | Value | Basis |
|---|---|---|
| T_off min | **0.462 s** | R_T −1 %, C_T −30 %, V_Q = V_SYS max 3.533 V, leakage +0.10 µA (charging), U120 V_IT+ min 0.490 V, C_T from 0 V |
| T_off max | **1.199 s** | R_T +1 %, C_T +25 %, V_Q = V_SYS min 3.176 V (3.200 V less the R96 drop at I_abs; rev 4), leakage −1.05 µA (discharging; V∞ 2.696 V), V_IT+ max 0.510 V |
| T_ARM (ARMING timeout) | **1.30 s** ≥ 1.297 s (margin 3 ms) | T_off max + U90 t_on 3 ms + 5 polls + poll watchdog 15 ms + one poll for U132 POLL_ALLOW to rise after UI_ALLOW = 1 (rev 5) + one poll from T_UP to the clocked clear (rev 6) |
| Discharge to 1 mV | ≤ 2.06 ms | R_D 10 Ω + R_DS(on) ≤ 10 Ω [E], C_T +25 %, from V_SYS max + 0.3 V |
| Discharge below V_IT− (U120 output low, clear released) | ≤ 0.52 ms | same |
| Fastest re-trip after a clear | ≥ **4.7 ms** | τ min, from the highest rest 451 mA, at I_abs 1180 mA, trip min |
| TRIP release after the branch goes off | ≤ 20 ms ≪ T_off min | τ max, from the trip max to the release min 540 mA; filtered rest with the branch off (RX + 21 dBm bursts, radar AWAKE) peaks at 444 mA (stress, radar at peak continuously: 536 mA) |
| Fastest re-trip, stress (radar island at peak continuously) | ≥ 0.88 ms | from 543 mA; C_T residual ≤ 14.92 mV (from V_IT+ max, τ_d 0.25 ms), next T_off ≥ 0.449 s |

At the clear C_T sits at V_IT+ (≤ 0.510 V), not at V_SYS. The legal re-trip spacing (4.7 ms) is 19 discharge time constants, so the next T_off starts from ≈ 0 V; even the stress re-trip (0.88 ms) leaves ≤ 14.92 mV and T_off ≥ 0.449 s. The rest with the branch off (filtered peak 444 mA) is below the release minimum (540 mA), so TRIP always falls and the clear is never blocked. A residual start voltage v0 shortens T_off: T_off(v0) at v0 = 0.1 / 0.2 / 0.3 V = 0.373 / 0.282 / 0.187 s; any v0 (down to T_off = 0, e.g. U120 stuck high) is covered by the retry cases of §5, which use T_off = 0 as a fault variant.

**Two timing origins (rev 4, parts #8 7683241457 finding 4).** C_T only charges while Q = 1 with FORCE = 0 and is discharged by Q97 whenever OC_OK = 1 or FORCE = 1 (τ_d ≤ 250 µs). (i) **Trip origin:** while the branch runs C_T is held at ≈ 0 V, so a trip starts a full T_off from ≤ 1 mV: enable-to-enable spacing under a fault ≥ re-trip + T_off ≥ 4.7 ms + 0.462 s (stress 0.88 ms + 0.449 s). (ii) **Force-release origin:** a force pulse that starts δ after a clear meets C_T still near V_IT+ (≤ 0.510 V) and leaves v = V_IT+·e^(−(δ + t_p)/τ_d); after the release the latch is set and the branch comes back T_off(v) later, from 0 (C_T still above V_IT−) up to T_off max. This delay is **not a retry spacing**: the force only removes an enable that the clear had already granted. A full T_off needs δ + t_p ≥ the 2.06 ms discharge.

| δ after the clear | Force width t_p | C_T left (V_IT+ max, τ_d max) | Branch back after the release | From the force start |
|---|---|---|---|---|
| 0 ms | 0.01 ms | 490.0 mV | 0.000 s | 0.000 s |
| 0 ms | 0.10 ms | 341.9 mV | 0.147 s | 0.147 s |
| 0 ms | 0.19 ms | 238.5 mV | 0.246 s | 0.246 s |
| 0 ms | 0.50 ms | 69.0 mV | 0.401 s | 0.402 s |
| 0 ms | 1.00 ms | 9.3 mV | 0.454 s | 0.455 s |
| 0 ms | 2.06 ms | 0.1 mV | 0.462 s | 0.464 s |
| 5 ms | 0.10 ms | 0.0 mV | 0.462 s | 0.462 s |
| 50 ms | 0.10 ms | 0.0 mV | 0.462 s | 0.462 s |

The reviewer's case (C_T ≈ 0.240 V after a force at the clear) is the 0.19 ms row: **0.246 s** from the release. **Budgets (rev 4):** the shortest retry spacing (DU6 hardware retries, §5 retry cases) uses the trip origin, ≥ 450 ms (stress); firmware forces are ≥ 5 ms wide (UI_ALLOW locks last ≥ the 30 s hold-off; a PANEL_RST panel re-init pulse is ≥ 5 ms by FW rule), so they always start a full T_off ≥ 0.462 s; a sub-2 ms SUP_OK glitch is a hardware fault covered by the T_off = 0 variant (§5). The longest healthy off-time from any release is T_off max 1.199 s (C_T from 0 V), which sets T_ARM 1.30 s. P-OC4 tests force pulses at the clear (0.1 / 1 / ≥ 2.1 ms) and 5 / 50 ms after it against this table.

At power-up and after any S31 reset FORCE is held through the whole boot (rev 5: U132 POLL_ALLOW falls ≤ T_PW max 45 ms after the last STAT_LD edge, so FORCE rises ≤ 45 ms after reset assertion whatever GPIO24 or U127 retain; PANEL_RST_out and the UI_ALLOW 4.7 k pull-down at a PCA9536 POR are kept as second paths), ≫ the 2.06 ms discharge, so the first T_off starts from ≤ 1 mV. A missed PCA9536 POR (SCPS125H §10.1) is the U127 stuck row of plan §2.8.

**Enable opportunities before WDO (rev 5, parts finding 4).** Stress spacing re-trip 0.88 ms + T_off from the stress residual 0.449 s = 0.4501 s. In WDO max 1.84 s: the initial enable at t = 0 plus floor(1.84 / 0.4501) = 4 retries = **5 enable opportunities** (rev 4 said 4 by using the nominal spacing). With U132 (rev 5) a hung S31 stops polling, so POLL_ALLOW forces the latch ≤ 45 ms after the last poll and (rev 6, clocked clear) the hang sees no re-enable; 5 is the bound if the hang keeps the poll timer running (FW single fault).

**Clocked clear (rev 6, parts #8 7685933074 finding 2).** Rev 5 cleared U124 by level: CLR̅ = ¬(T_UP ∧ PRE̅). In ARMING a no-WDO reset can retain UI_ALLOW = 1 and PANEL_RST high; if T_UP crossed after the reset but before U132 timed out, U124 cleared and U90 newly enabled after reset assertion. Rev 6 makes the poll the only clear path: **U124 CLK = STAT_LD inverted by U133 SN74LVC1G14 (the clock edge is the falling edge that starts each poll strobe), D = U125 NOR(OC_OK, T_UP) (SN74LVC1G02, was the 1G00 NAND), CLR̅ tied high, PRE̅ = ¬(TRIP ∨ FORCE) asynchronous and dominant.** OFF ← 0 only at a poll edge with T_UP high and PRE̅ high; while the branch runs OC_OK (= Q̅) = 1 holds D = 0. After reset assertion no poll strobe exists: the pad is retained or released to its 10 k pull-up (a rising edge, which neither clocks U124 nor triggers U132), so **no clear and no fresh U90 enable is possible until the app has polled**, and the app writes UI_ALLOW = 0 and PANEL_RST = 0 before that poll (FORCE high at the first clock). This holds for every reset class and is independent of U132 timing; U132 still bounds how long an enable that existed before the reset lasts (FORCE ≤ T_PW max 45 ms after the last poll edge).

| IL9 reset-at-clear logic model (no-WDO reset at t = 0 in ARMING, UI_ALLOW and PANEL_RST retained high) | Runs | Fresh U90 enables after reset assertion | Latest FORCE from reset assertion |
|---|---|---|---|
| Rev 5 level clear | 33810 | **16836** (e.g. last poll 0.0 ms before, t_w 45 ms, T_UP at +44.5 ms: enable at 44.5 ms) | 45 ms |
| **Rev 6 clocked clear** | 33810 | **0** | 45 ms |
| Rev 6 sensitivity: ROM/bootloader toggles GPIO2 at 5 / 20 / 40 ms (must not happen; P-OC8 stop) | 33810 | 22956 | 85 ms |

Enumeration: last poll edge 0 / 0.5 / 1 / 2 / 5 / 10 / 14.5 ms before the reset; pad retained or released; U132 t_w 25 / 33 / 45 ms; T_UP crossing −20 … +60 ms in 0.5 ms steps; TRIP none or released at −5 / 2 / 10 / 20 ms; app write at 300 ms (slow boot). An enable granted by the last pre-reset poll (clock at or before reset assertion) is not fresh: it ends ≤ 45 ms (FORCE) + 1 ms (LED) / + 3 ms (U90 EN) / + 1 ms after EN (island, T_OFF_HW) = **radar off ≤ 49 ms** from reset assertion (rev 5 IL9 said 46 ms for the radar; corrected). The rev 6 result depends on the S31 ROM and bootloader not driving GPIO2 low ([verify]: P-OC8 scopes GPIO2 from reset assertion; a GPIO2 edge is a stop and the fix is to move STAT_LD to a pin the ROM provably leaves alone).

**Clock and timing details.** T_UP is asynchronous to the clock; a setup violation can only delay the clear by one poll or give a ns-scale metastable output, far shorter than the TPS2553 turn-on [verify t_on min], and after reset assertion there is no clock, so no metastable event either. The strobe stays low ≥ 1 µs (FW rule) so the 74HC165 PL̅ level load (t_w ≈ 80 ns) and U124 see it; the clear lands ≤ one poll (≤ 15 ms) after T_UP, so the branch is back 0.462–1.214 s after a trip and T_ARM 1.30 s keeps 3 ms margin (row above). Hang: with the polls stopped there is **no re-enable** (no clock); with the poll timer running the 5 opportunities stay (each one ledgered under FW-POLL-LEDGER, §9).

## 4. No nuisance trip: filtered peak at τ min against the trip minimum

| Case | Filtered peak mA | Trip min mA | Margin |
|---|---|---|---|
| N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms | 463.4 | 562 | +21.3 % |
| N2 N1 + U90 enable inrush I_OS max 3 ms coincident | 499.1 | 562 | +12.6 % |
| N3 N2 + radar step 88 mA unthrottled 19 ms at each block | 526.2 | 562 | +6.8 % |
| N4 DU3 6 + 4 ms at 95 ms + radar 19 ms + inrush | 496.3 | 562 | +13.3 % |
| N5 DU3 2 × 5 ms at 50 ms + radar 19 ms + inrush | 485.0 | 562 | +15.9 % |
| S1 sensitivity: N3 with every throttle settle 19 ms | 552.3 | 562 | +1.8 % |
| S2 stress: radar at peak continuously (illegal overlap) + N2 | 519.0 | 562 | +8.3 % |
| S3 stress: S2 with every throttle settle 19 ms | 525.2 | 562 | +7.0 % |

Worst legal normal peak **526.2 mA**, margin **+6.8 %**; worst including the sensitivity and stress rows 552.3 mA (+1.8 %).

## 5. Closed-loop single-fault envelope from 1 s

Closed loop (§ model): filter τ max 31.7 ms, trip max 623 mA, release max 598 mA, latch, T_off min 0.462 s from the set, clear only with TRIP low, branch off 3 ms after the set (TPS2553 t_off max), on at once after the clear (t_on 0, earliest). The radar island stays on through trips (the U117 clear is not credited). Bridge at the 24 corners (17.5–33 VAC × C ±20 % × R_S ±5 %) × 4 fault-onset phases; VA = max sliding 200 ms window from 1 s. 6528 runs.

| Shape | Variant | Trips in 2.2 s | Worst VA from 1 s | ≤ 5.1? |
|---|---|---|---|---|
| near: constant just under the trip max, rest RX | T_off min | 0 | 4.825 | yes |
| near: constant just under the trip max, rest TX | T_off min | 2 | 4.415 | yes |
| near: constant just under the trip max, rest TX+RAD | T_off min | 2 | 4.415 | yes |
| slow: 1.002 × trip max, rest RX | T_off min | 4 | 4.610 | yes |
| slow: 1.002 × trip max, rest RX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 20 | 4.805 | yes |
| slow: 1.002 × trip max, rest RX | late set 10 ms, T_off min | 4 | 4.683 | yes |
| slow: 1.002 × trip max, rest RX | double fault: late set 10 ms + T_off = 0 | 18 | 4.806 | not scored (double fault) |
| slow: 1.005 × trip max, rest RX | T_off min | 4 | 4.389 | yes |
| slow: 1.010 × trip max, rest RX | T_off min | 4 | 4.220 | yes |
| slow: 1.020 × trip max, rest RX | T_off min | 4 | 4.052 | yes |
| slow: 1.020 × trip max, rest RX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 52 | 4.814 | yes |
| slow: 1.020 × trip max, rest RX | late set 10 ms, T_off min | 4 | 4.146 | yes |
| slow: 1.020 × trip max, rest RX | double fault: late set 10 ms + T_off = 0 | 41 | 4.828 | not scored (double fault) |
| slow: 1.050 × trip max, rest RX | T_off min | 4 | 3.847 | yes |
| slow: 1.100 × trip max, rest RX | T_off min | 5 | 3.715 | yes |
| slow: 1.200 × trip max, rest RX | T_off min | 5 | 3.616 | yes |
| hard: I_OS max, rest RX | T_off min | 5 | 3.575 | yes |
| hard: I_OS max, rest RX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 181 | 4.942 | yes |
| hard: I_OS max, rest RX | late set 10 ms, T_off min | 5 | 3.771 | yes |
| hard: I_OS max, rest RX | double fault: late set 10 ms + T_off = 0 | 81 | 5.149 | not scored (double fault) |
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
| slow: 1.050 × trip max, rest TX | T_off min | 4 | 4.042 | yes |
| slow: 1.100 × trip max, rest TX | T_off min | 5 | 3.842 | yes |
| slow: 1.200 × trip max, rest TX | T_off min | 5 | 3.712 | yes |
| hard: I_OS max, rest TX | T_off min | 5 | 3.694 | yes |
| hard: I_OS max, rest TX | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 175 | 4.992 | yes |
| hard: I_OS max, rest TX | late set 10 ms, T_off min | 5 | 3.848 | yes |
| hard: I_OS max, rest TX | double fault: late set 10 ms + T_off = 0 | 78 | 5.176 | not scored (double fault) |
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
| slow: 1.050 × trip max, rest TX+RAD | T_off min | 5 | 4.268 | yes |
| slow: 1.100 × trip max, rest TX+RAD | T_off min | 5 | 4.130 | yes |
| slow: 1.200 × trip max, rest TX+RAD | T_off min | 5 | 4.069 | yes |
| hard: I_OS max, rest TX+RAD | T_off min | 5 | 4.035 | yes |
| hard: I_OS max, rest TX+RAD | T_off = 0 (U120 stuck high / U125 stuck low / C_T open) | 143 | 4.980 | yes |
| hard: I_OS max, rest TX+RAD | late set 10 ms, T_off min | 5 | 4.239 | yes |
| hard: I_OS max, rest TX+RAD | double fault: late set 10 ms + T_off = 0 | 62 | 5.294 | not scored (double fault) |
| pulsed: I_OS max for 0.54 ms every 1 ms, rest RX | T_off min | 0 | 4.625 | yes |
| pulsed: I_OS max for 0.21 ms every 1 ms, rest TX+RAD | T_off min | 0 | 4.286 | yes |
| pulsed: I_OS max for 2.79 ms every 5 ms, rest RX | T_off min | 0 | 4.731 | yes |
| pulsed: I_OS max for 1.08 ms every 5 ms, rest TX+RAD | T_off min | 0 | 4.365 | yes |
| pulsed: I_OS max for 10.12 ms every 20 ms, rest RX | T_off min | 0 | 4.598 | yes |
| pulsed: I_OS max for 4.33 ms every 20 ms, rest TX+RAD | T_off min | 1 | 4.387 | yes |
| pulsed: I_OS max for 19.79 ms every 50 ms, rest RX | T_off min | 0 | 4.312 | yes |
| pulsed: I_OS max for 7.00 ms every 50 ms, rest TX+RAD | T_off min | 0 | 4.172 | yes |
| pulsed: I_OS max for 26.04 ms every 100 ms, rest RX | T_off min | 0 | 3.925 | yes |
| pulsed: I_OS max for 8.29 ms every 100 ms, rest TX+RAD | T_off min | 0 | 4.003 | yes |
| pulsed: I_OS max for 27.83 ms every 200 ms, rest RX | T_off min | 0 | 3.511 | yes |
| pulsed: I_OS max for 8.62 ms every 200 ms, rest TX+RAD | T_off min | 2 | 3.870 | yes |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest RX | T_off min | 1 | 4.955 | yes |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD | T_off min | 4 | 5.084 | yes |

Worst single-fault VA from 1 s: **5.084 VA** (extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD (T_off min)); by family: near 4.825; slow 4.904; hard 4.992; pulsed 4.731; extremal 5.084. Late set 10 ms with T_off min (the missed/late-edge model; the rev 3 level set has no edge to miss): ≤ 4.904 VA. The double fault late set + T_off = 0 reaches 5.294 VA; it is reported, not scored (two independent failures, outside the §17.2 single-fault class).

## 6. First second with the closed-loop fault; normal first second, state D and IL3 with the live loads

| Fault from the event (cold, 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases) | First second | From 1 s |
|---|---|---|
| hard (closed loop, power-up force ignored) | 16.67 | 4.012 |
| near (closed loop, power-up force ignored) | 16.31 | 4.412 |
| extremal (closed loop, power-up force ignored) | 16.65 | 4.261 |

Fault: first second **16.67 VA ≤ 17.0**, from 1 s 4.412 ≤ 5.1.

Normal (live): rest 876 mW = REST_MAX 855 + radar AWAKE average 12.9 + plan parts 8 mW; new I_OS max inrush 1611 mW for 3 ms; cold and 0.3–5 s returns, 17.5–33 VAC, 8 phases: first second **15.84 VA ≤ 16** (pass), from 1 s **3.175 VA ≤ 3.25** (pass).

Normal with the real AWAKE frame train (rev 4): the same 288 runs × frame phase ψ = 0…0.9 s (step 0.1 s) after the event, island at its full peak 311 mW for 8.02 ms once a second on top of the rest (the AWAKE average is not credited), from the event with no boot quiet (rev 5 FW-RADAR-BOOT-QUIET would hold the first frame ≥ 235 ms after the enable; not credited): first second **15.91 VA ≤ 16** (pass), from 1 s **3.203 VA ≤ 3.25** (pass).

IL3 (ordering error = single fault, Q-R18): the radar island at peak 311 mW continuously with the panel and backlight on and no second fault: first second **16.01 VA ≤ 17.0** (pass), from 1 s **3.664 VA ≤ 5.1** (pass).

**State D (rev 5, parts #8 7684593122 finding 1).** Base max(P_CAP, rest with continuous RX) = 1300 mW, 21 dBm burst 10 ms / 200 ms at offset 1.0 s + phase/(4F) + δ (δ = 0 / 50 / 100 / 150 ms), new inrush 1611 mW at U90 EN = 1.5–1.503 s, from 1 s, 24 corners × 4 phases. Frames: the island at its full peak 311 mW (the 12.9 mW average already in the rest is not credited, and not removed while EN is low) for T_FR = 8.02 ms.

**No hold, no ACK (rev 5).** FW-RADAR-EN-HOLD is withdrawn. The bound comes from the wiring and two timing rules:

- **Causality (hardware).** U117 CLR̅ = BRANCH_ON′, the same net as U90 EN (§2.1). EN low clears U117 and the island is off ≤ T_OFF_HW 1 ms later (P-RAD4); it can only power up after an EN rise and a fresh RADAR_EN edge. So no frame current exists between EN fall + 1 ms and the EN rise, and every companion POR follows an EN rise.
- **FW-RADAR-BOOT-QUIET (companion).** From its own POR the companion keeps A121 ENABLE low and starts no frame for 8000 LSI cycles (250 ms nominal, ≥ 235.3 ms at LSI 34 kHz max [verify DS11453]), in Stop 2 after a ≤ 5 ms run. First frame ≥ EN + 235.3 ms > inrush end (EN + 6 ms) + 200 ms. The boot load is modelled: C_ISL 47 µF [E] charged to 1.8 V from 3.533 V (0.30 mJ in 1 ms) plus 5 ms at I_MCU_RUN 9.6 mA from the EN rise. No state is carried across an EN low, so a stale or missed command cannot shorten it.
- **Pre-enable gap.** The last frame ends ≤ EN fall + 1 ms. Latch paths (trip, FORCE from a lock, PANEL_RST_out, POLL_ALLOW, boot, WDO) keep EN low ≥ T_off min 0.451 s; a force pulse within 2 ms of a clear re-enables while the island is still off (no POR completes). **FW-DU8-GAP (S31, new):** the DU8 SHED clear pulse is issued ≥ 211 ms after the first poll that read SHED = 1, so EN is low ≥ 208 ms (SHED → EN low ≤ 3 ms). It fits inside the existing DU8 150 ms pulse window (pulse = max(qualification end, detection + 0.211 s); qualification ends ≥ detection + 0.100 s (V_REARM held 100 ms), so the pulse moves ≤ 111 ms inside its 150 ms allowance): clean recovery stays ≤ 373 ms and T_BL_MAX 800 ms is unchanged. RUN_ON_AC enables are power-up / AC-return events (normal-with-frames row, no quiet credited). A TPS2553 thermal auto-restart of U90 happens only under a branch fault (single-fault limits).
- **Model.** EN falls at 1.292 s (the shortest legal gap), pre-fall frames at ψ + k s are cut at 1.293 s, the boot load at 1.5 s, post-quiet frames at 1.7353 s + ψ2 + k s. ψ = 0…0.975 s (25 ms, then 2.5 ms around the worst), ψ2 = 0…0.5 s; Wi-Fi bursts at any phase relative to the frames (FW-RADAR-WIFI-SEP not credited).

| Case | Worst sliding 200 ms VA from 1 s | Worst corner | Result |
|---|---|---|---|
| No frames (Wi-Fi δ sweep) | 3.2337 | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, phase 0, δ 100 ms, ψ 0.0000 s | pass |
| AWAKE frames, causality + boot quiet + DU8 gap (all ψ, ψ2, δ) | **3.2395** | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, phase 0, δ 100 ms, ψ 0.2850 s, ψ2 0 ms | pass |
| AWAKE frames ignoring the causality and the quiet (frames at any time; forbidden) | 3.2652 | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, phase 0, δ 100 ms, ψ 0.4975 s | > 3.25 (forbidden state) |
| Reviewer counterexample at legal positions (outside 1.293–1.7353 s) | 3.2269 | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, phase 3, δ 0 ms, ψ 1.0958 s | pass |
| Reviewer counterexample inside the zone (unreachable by causality / quiet) | 3.2535 | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, phase 3, δ 0 ms, ψ 1.4958 s | > 3.25 (unreachable) |

Every reachable frame/TX/inrush/boot combination stays at **3.2395 VA ≤ 3.25** (margin 10.5 mVA). A frame cannot share a 200 ms window with the inrush: before the enable the island has been off ≥ 207 ms, after it the quiet is ≥ 235 ms. A companion firmware ordering error (no quiet) is a single fault judged at ≤ 17 / 5.1 VA (Q-R18; IL3 row). RAD-VA6 logs the last frame end, the next frame start, every RF start, U90 EN and the terminal sliding VA (plan §5).

**State D enable-phase sweep (rev 6, parts #8 7685933074 finding 1).** The rev 5 grid fixed the U90 enable at 1.5 s (AC phase 0) and moved only the Wi-Fi bursts in 50 ms / quarter-cycle steps. Rev 6 sweeps three independent offsets: the **enable time e within the rectified half-cycle** (0–8.0 ms, |v| repeats every 8.33 ms), the **start τ of a 21 dBm burst after the enable** (0–198 ms; bursts every 200 ms), and the **island power-up b after the enable** (0–100 ms; U117 needs a fresh RADAR_EN edge, so any b ≥ 0 is reachable; the post-POR frames keep the boot quiet from the island POR). Stage A: 10251 runs (e 0.5 ms, τ 3 ms, b 9 values) at the rev 5 worst corner; stage B: 1339 runs on a fine grid (e 0.125 ms, τ 0.5 ms, b 0.25 ms, ±0.5 / ±3 / ±0.5 ms) around the 4 worst stage-A points; stage C: the 24 corners at the 3 worst stage-B points (72 runs), and a fine grid at the worst corner if it moved.

| Case | Worst sliding 200 ms VA from 1 s | e / τ / b | Corner |
|---|---|---|---|
| Rev 5 grid (enable at AC phase 0) | 3.23954 | 0 / per δ, phase / 0 | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, phase 0, δ 100 ms, ψ 0.2850 s, ψ2 0 ms |
| Reviewer's alignment (e 5 ms, τ 98 ms, b 1 ms) | 3.23247 | 5.000 / 98.0 / 1.00 ms | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 |
| Stage A worst | 3.24403 | 5.000 / 198.0 / 2.00 ms | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 |
| Stage B/C worst (all offsets, all corners) | **3.24437** | 5.250 / 197.0 / 2.00 ms | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 |
| Largest change between adjacent fine-grid points | 1.74 mVA | e 0.125 ms, τ 0.5 ms or b 0.25 ms | — |
| **Sampling bound (worst + adjacent change)** | **3.2461** | — | — |

State D bound **3.2461 VA ≤ 3.25**, margin **3.9 mVA** (pass); rev 5 claimed 3.2395 VA / 10.5 mVA at a fixed enable phase. RAD-VA6 carries the worst alignment (enable phase, τ, b) as a directed case.

## 7. R_S thermal replica (τ 10 s, trip min 1.0 W), 40 s

| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |
|---|---|---|---|---|
| pre-O2 fault (I_OS 76.8 k, sustained) | 0.974 | 0.438 | 0.251 | +0.026 W |
| near: constant just under the trip max, rest TX+RAD | 0.474 | 0.250 | 0.147 | +0.526 W |
| slow: 1.002 × trip max, rest TX+RAD | 0.375 | 0.203 | 0.120 | +0.625 W |
| hard: I_OS max, rest TX+RAD | 0.341 | 0.186 | 0.111 | +0.659 W |
| extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD | 0.351 | 0.191 | 0.113 | +0.649 W |
| pulsed: I_OS max for 4.33 ms every 20 ms, rest TX+RAD | 0.468 | 0.246 | 0.145 | +0.532 W |

With O2 the worst replica peak is **0.474 W** (margin +0.526 W).

## 8. State G and the heating path through lock, hold-off and unlock (display-branch fault at low line)

Rework §4 state G (Q90 short or loop open, branch held at I_OS max) needs a sustained branch current above the trip; §5 shows O2 turns every such load into a latched retry, so the sustained G load is unreachable. This section covers the residual low-line effect of a branch fault on the heating path, run from the fault onset through the lock, the 30 s hold-off, the earliest unlock trial and the re-lock, to 46 s.

Bus model as rework.sim with the LL latch on V_bus at the band ends 16.33 / 16.62 V (preset while V_bus < V_LL; PRE̅ wins), U90 off 3 ms after SHED or OC, DU8 re-arm with the worst delays (poll 10 ms, first CH1 burst 80 ms, 16.9 V held 100 ms, pulse 150 ms after qualification, read-back at the next poll, one retry, then the persistent path at 1 s). Fault from 1.0 s: the branch draws I_F whenever U90 conducts; rest = continuous RX + 21 dBm bursts (not reduced while shed). **Baseline** = the same corner and AC phase with no fault: the branch conducts and the throttle fills it to the set point (max(0, I_CAP − rest)), today's firmware. **Lock rev 3** = FW-UI-LOCK rev 3 (plan §2.6): counted locks (a) failed retry read-back, (b) second recurrence ≤ 1 s, (c) a valid READY poll with OC_OK = 0; the ARMING state (T_off running after a release) is never counted and times out at 1.3 s as STUCK_OFF (not counted). The UI_ALLOW write takes effect 12 ms after the deciding poll. Unlock at the earliest: 30 s of continuous SHED = 0 with valid polls, then a touch at once.

Heating-path terms (contract): **HU11** CHG_INH from the half-cycle bus valley (enter < 17.0 V for 1 s, exit > 17.4 V for 10 s); **Q_CELL closed** = SHED = 0 and CHG_INH released (HU13 case e); **MODE** = V_bus < PF max 13.905 V (upper bound on MODE = 1); **HU5 acquisition** = a 111 ms window with Q_CELL closed and MODE = 0 (100 ms + poll + scan); **HU13** = an acquisition within 10 s of each origin; **HU7** = a MODE episode that starts with no acquisition since the previous one. Origins every 0.1 s from 1.0 to 36 s. A fault row is **worse** if it loses any origin its baseline keeps, has more HU7 events, a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a terminal peak newly below PFB.

| Line | C | F1 | V_LL | AC ph | Firmware | I_F | Bus min V | Longest MODE s | Min terminal peak rms-eq | LOWPK run | Sheds | CHG_INH | HU7 events | Origins without HU5 | Locks / unlocks (s, cause) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 17.5 | 0.8 | bound | 16.33 | 0 | today | I_OS max | 13.18 | 0.00 | 16.24 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | today | I_OS max | 12.14 | 0.00 | 16.04 | 0 | 1 | yes | 1 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | today | none (baseline) | 14.41 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | today | none (baseline) | 14.88 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | today | ½ I_OS max | 13.76 | 0.00 | 16.32 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | today | ½ I_OS max | 13.43 | 0.00 | 16.19 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 13.18 | 0.00 | 16.24 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 12.14 | 0.00 | 16.04 | 0 | 1 | yes | 1 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 13.76 | 0.00 | 16.32 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 13.43 | 0.00 | 16.19 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | today | I_OS max | 14.41 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | today | I_OS max | 14.88 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | today | none (baseline) | 14.41 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | today | none (baseline) | 14.88 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | today | ½ I_OS max | 14.41 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | today | ½ I_OS max | 14.88 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 14.41 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 14.88 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 14.41 | 0.00 | 16.39 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 14.88 | 0.00 | 16.36 | 0 | 1 | yes | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | today | I_OS max | 13.99 | 0.00 | 16.10 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 90 | today | I_OS max | 13.20 | 0.00 | 15.89 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | today | none (baseline) | 15.79 | 0.00 | 16.34 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 90 | today | none (baseline) | 16.13 | 0.00 | 16.30 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | today | ½ I_OS max | 13.86 | 0.00 | 16.10 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 90 | today | ½ I_OS max | 14.72 | 0.00 | 16.07 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 13.99 | 0.00 | 16.11 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 13.20 | 0.00 | 15.89 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 13.86 | 0.00 | 16.10 | 0 | 113 | no | 0 | 340 | 1.71 Lb |
| 17.5 | 0.8 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 14.72 | 0.00 | 16.07 | 0 | 113 | no | 0 | 340 | 1.71 Lb |
| 17.5 | 0.8 | typ | 16.62 | 0 | today | I_OS max | 14.56 | 0.00 | 16.14 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 90 | today | I_OS max | 13.22 | 0.00 | 15.91 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 0 | today | none (baseline) | 15.79 | 0.00 | 16.34 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 90 | today | none (baseline) | 16.13 | 0.00 | 16.30 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 0 | today | ½ I_OS max | 15.10 | 0.00 | 16.26 | 0 | 77 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 90 | today | ½ I_OS max | 14.72 | 0.00 | 16.08 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 0.8 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 14.56 | 0.00 | 16.14 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 13.22 | 0.00 | 15.91 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 0.8 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 15.10 | 0.00 | 16.26 | 0 | 113 | no | 0 | 340 | 1.71 Lb |
| 17.5 | 0.8 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 14.72 | 0.00 | 16.08 | 0 | 113 | no | 0 | 340 | 1.69 La |
| 17.5 | 1.2 | bound | 16.33 | 0 | today | I_OS max | 14.31 | 0.00 | 16.29 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 90 | today | I_OS max | 13.83 | 0.00 | 16.17 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 0 | today | none (baseline) | 15.37 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 90 | today | none (baseline) | 15.70 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 0 | today | ½ I_OS max | 14.80 | 0.00 | 16.35 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 90 | today | ½ I_OS max | 14.72 | 0.00 | 16.28 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 14.31 | 0.00 | 16.29 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 13.83 | 0.00 | 16.17 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 14.80 | 0.00 | 16.35 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 14.72 | 0.00 | 16.28 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.62 | 0 | today | I_OS max | 14.42 | 0.00 | 16.30 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 90 | today | I_OS max | 13.96 | 0.00 | 16.19 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 0 | today | none (baseline) | 15.38 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 90 | today | none (baseline) | 15.70 | 0.00 | 16.42 | 0 | 113 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 0 | today | ½ I_OS max | 14.86 | 0.00 | 16.36 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 90 | today | ½ I_OS max | 14.78 | 0.00 | 16.29 | 0 | 47 | yes | 0 | 351 | – |
| 17.5 | 1.2 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 14.42 | 0.00 | 16.30 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 13.96 | 0.00 | 16.19 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 14.86 | 0.00 | 16.36 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 14.78 | 0.00 | 16.29 | 0 | 113 | yes | 0 | 351 | 1.71 La |
| 17.5 | 1.2 | typ | 16.33 | 0 | today | I_OS max | 13.96 | 0.00 | 15.96 | 0 | 77 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 90 | today | I_OS max | 15.03 | 0.00 | 15.97 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 0 | today | none (baseline) | 16.67 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.33 | 90 | today | none (baseline) | 16.96 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.33 | 0 | today | ½ I_OS max | 15.33 | 0.00 | 16.13 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 90 | today | ½ I_OS max | 15.08 | 0.00 | 16.03 | 0 | 127 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 13.96 | 0.00 | 15.96 | 0 | 8 | no | 0 | 0 | 2.47 La; 34.07 La; 32.88 U |
| 17.5 | 1.2 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 14.89 | 0.00 | 15.97 | 0 | 7 | no | 0 | 0 | 1.69 La; 33.56 La; 32.04 U |
| 17.5 | 1.2 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 15.33 | 0.00 | 16.13 | 0 | 6 | no | 0 | 0 | 1.71 Lb; 33.30 Lb; 32.08 U |
| 17.5 | 1.2 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 16.01 | 0.00 | 16.15 | 0 | 6 | no | 0 | 0 | 1.73 Lb; 33.30 Lb; 32.08 U |
| 17.5 | 1.2 | typ | 16.62 | 0 | today | I_OS max | 14.11 | 0.00 | 15.98 | 0 | 48 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 90 | today | I_OS max | 15.03 | 0.00 | 16.00 | 0 | 47 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 0 | today | none (baseline) | 16.67 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.62 | 90 | today | none (baseline) | 16.96 | 0.00 | 16.35 | 0 | 0 | no | 0 | 0 | – |
| 17.5 | 1.2 | typ | 16.62 | 0 | today | ½ I_OS max | 15.33 | 0.00 | 16.14 | 0 | 113 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 90 | today | ½ I_OS max | 15.37 | 0.00 | 16.07 | 0 | 129 | no | 0 | 351 | – |
| 17.5 | 1.2 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 14.11 | 0.00 | 15.98 | 0 | 8 | no | 0 | 0 | 2.47 La; 34.07 La; 32.88 U |
| 17.5 | 1.2 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 14.89 | 0.00 | 15.99 | 0 | 6 | no | 0 | 0 | 1.69 La; 33.21 La; 32.04 U |
| 17.5 | 1.2 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 15.33 | 0.00 | 16.14 | 0 | 6 | no | 0 | 0 | 1.71 Lb; 33.28 Lb; 32.08 U |
| 17.5 | 1.2 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 16.01 | 0.00 | 16.15 | 0 | 6 | no | 0 | 0 | 1.71 Lb; 33.25 Lb; 32.06 U |
| 20.0 | 0.8 | bound | 16.33 | 0 | today | I_OS max | 15.32 | 0.00 | 19.79 | 0 | 9 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 90 | today | I_OS max | 15.42 | 0.00 | 19.78 | 0 | 8 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 0 | today | none (baseline) | 19.91 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 90 | today | none (baseline) | 20.19 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 0 | today | ½ I_OS max | 17.76 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 90 | today | ½ I_OS max | 17.65 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 16.53 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 16.49 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 17.53 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 17.66 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | bound | 16.62 | 0 | today | I_OS max | 15.40 | 0.00 | 19.79 | 0 | 15 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 90 | today | I_OS max | 15.46 | 0.00 | 19.78 | 0 | 13 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 0 | today | none (baseline) | 19.91 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 90 | today | none (baseline) | 20.19 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 0 | today | ½ I_OS max | 17.76 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 90 | today | ½ I_OS max | 17.65 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 16.53 | 0.00 | 19.80 | 0 | 1 | no | 0 | 0 | 1.02 Lc; 31.87 Lc; 31.37 U |
| 20.0 | 0.8 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 16.49 | 0.00 | 19.80 | 0 | 1 | no | 0 | 0 | 1.38 Lc; 31.92 Lc; 31.41 U |
| 20.0 | 0.8 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 17.53 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 17.66 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.33 | 0 | today | I_OS max | 17.31 | 0.00 | 19.77 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 90 | today | I_OS max | 17.45 | 0.00 | 19.76 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 0 | today | none (baseline) | 21.09 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 90 | today | none (baseline) | 21.25 | 0.00 | 19.85 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 0 | today | ½ I_OS max | 19.55 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 90 | today | ½ I_OS max | 19.29 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 18.17 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 18.32 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 19.33 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 19.30 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.62 | 0 | today | I_OS max | 17.31 | 0.00 | 19.77 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 90 | today | I_OS max | 17.45 | 0.00 | 19.76 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 0 | today | none (baseline) | 21.09 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 90 | today | none (baseline) | 21.25 | 0.00 | 19.85 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 0 | today | ½ I_OS max | 19.55 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 90 | today | ½ I_OS max | 19.29 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 0.8 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 18.17 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 18.32 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 0.8 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 19.33 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 0.8 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 19.30 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.33 | 0 | today | I_OS max | 17.12 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 90 | today | I_OS max | 17.15 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 0 | today | none (baseline) | 20.66 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 90 | today | none (baseline) | 20.89 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 0 | today | ½ I_OS max | 18.60 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 90 | today | ½ I_OS max | 18.58 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.33 | 0 | lock rev 3 | I_OS max | 17.87 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.33 | 90 | lock rev 3 | I_OS max | 18.04 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.33 | 0 | lock rev 3 | ½ I_OS max | 18.46 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.33 | 90 | lock rev 3 | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.62 | 0 | today | I_OS max | 17.12 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 90 | today | I_OS max | 17.15 | 0.00 | 19.80 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 0 | today | none (baseline) | 20.66 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 90 | today | none (baseline) | 20.89 | 0.00 | 19.87 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 0 | today | ½ I_OS max | 18.60 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 90 | today | ½ I_OS max | 18.58 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | bound | 16.62 | 0 | lock rev 3 | I_OS max | 17.87 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.62 | 90 | lock rev 3 | I_OS max | 18.04 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | bound | 16.62 | 0 | lock rev 3 | ½ I_OS max | 18.46 | 0.00 | 19.83 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | bound | 16.62 | 90 | lock rev 3 | ½ I_OS max | 18.59 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.33 | 0 | today | I_OS max | 18.81 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 90 | today | I_OS max | 18.86 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 0 | today | none (baseline) | 21.78 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 90 | today | none (baseline) | 21.95 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 0 | today | ½ I_OS max | 20.32 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 90 | today | ½ I_OS max | 20.21 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.33 | 0 | lock rev 3 | I_OS max | 19.54 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.33 | 90 | lock rev 3 | I_OS max | 19.56 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.33 | 0 | lock rev 3 | ½ I_OS max | 20.18 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.33 | 90 | lock rev 3 | ½ I_OS max | 20.21 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.62 | 0 | today | I_OS max | 18.81 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 90 | today | I_OS max | 18.86 | 0.00 | 19.78 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 0 | today | none (baseline) | 21.78 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 90 | today | none (baseline) | 21.95 | 0.00 | 19.86 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 0 | today | ½ I_OS max | 20.32 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 90 | today | ½ I_OS max | 20.21 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | – |
| 20.0 | 1.2 | typ | 16.62 | 0 | lock rev 3 | I_OS max | 19.54 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.62 | 90 | lock rev 3 | I_OS max | 19.56 | 0.00 | 19.79 | 0 | 0 | no | 0 | 0 | 1.02 Lc; 31.56 Lc; 31.05 U |
| 20.0 | 1.2 | typ | 16.62 | 0 | lock rev 3 | ½ I_OS max | 20.18 | 0.00 | 19.82 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |
| 20.0 | 1.2 | typ | 16.62 | 90 | lock rev 3 | ½ I_OS max | 20.21 | 0.00 | 19.81 | 0 | 0 | no | 0 | 0 | 1.21 Lc; 31.81 Lc; 31.24 U |

With FW-UI-LOCK rev 3 every fault row is scored against its own baseline (same line, C, F1, V_LL and AC phase): **0 rows worse** (none). Origins lost by phase: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0. First lock ≤ 1.47 s after onset; the earliest unlock ≥ 30.03 s after it; longest MODE episode ≤ 0.00 s; LOWPK run ≤ 0 (AC_OK needs ≥ 3 to drop); terminal peak ≥ 15.89 V (PFB 8.37 V). Without the lock: **8 rows worse**, which is why the lock is needed. A baseline origin without HU5 is the existing low-line state (HU11 CHG_INH or HU13 case e, XC_BLOCKED_INH), not caused by the display. 2 rows ((17.5, 0.8, 'bound', 16.33, False, 'I_OS max', '90'); (17.5, 0.8, 'bound', 16.33, True, 'I_OS max', '90')) add a MODE episode at the fault onset (the bus dips below PF max before the LL shed lands, with or without the lock) in a corner whose baseline has no HU5 window at any origin, so HU13 opens the outputs there at origin + 10 s in the baseline as well. The HU7 term can bring that opening forward by ≤ 10 s (to the onset); the lock cannot change it because the LL shed, not the OC trip, ends the onset dip. Reported as moot (same outcome, earlier) and flagged to the lead, not scored worse.

## 9. DU6 per-session store bound (rev 6 ledger: both mixed-SHED boundaries, LEGAL-RF budget, reset spill, hang via U132 + clocked clear)

The store feeds V_BR only while V_BR < the boost set point (3.106 V), i.e. exactly while VBR_OK is low. **U131 VBR_LOW_SEEN** (SN74LVC1G74, PRE̅ = VBR_OK, CLR̅ = PCA9536 P1 STARVE_CLR̅, Q → status byte 2 bit 4) latches any store draw of any length.

**FW-UI-STARVE rev 5** (ledgers in RTC with CRC, per DU1 session; inactive outside DU1). Rev 5 changes are in bold.

1. **Clear only after a 1; serialised (rev 5).** STARVE_CLR̅ is pulsed only after a snapshot that read bit 4 = 1; its completion c_k (≤ 12 ms, S31 timestamp after the I²C ACK) is recorded, and **the next snapshot is not taken before c_k** (s_(k+1) = max(s_k + poll period, c_k)). The longest poll gap stays ≤ 15 ms ≤ the poll watchdog and < T_PW min 25 ms (U132). Rev 4 IL5 could apply a 12 ms clear after the next 10 ms snapshot; rev 5 IL5 processes events in time order.
2. **Charge span** as rev 4: c_k − (c_(k−1) if the previous snapshot read 1, else s_(k−1)); ≤ 27 ms. Every instant since the last effective clear is in some charged span.
3. **Ledger by class (rev 5).** Every charged span goes to exactly one ledger; the sum of the ledgers is ≥ the true draw at every snapshot (IL5 invariant).
   - **DU8 ledger of shed j** if SHED = 1 at either bounding snapshot. **Mixed spans at both boundaries** (SHED 0 → 1 and 1 → 0) are charged in full here (rev 6: the fall-side span, ≤ 27 ms after the shed end with the 2 ms recovery inside it, is now bounded too), so the per-shed bound is (0.816 + 2 × 27 ms) × P_LED = **105.12 mJ** (rev 5 102.10, rev 4 98.84). SHED is a latch held ≥ 0.211 s (FW-DU8-GAP), so every shed is seen by a poll.
   - **BL-OFF** if BL_EN is low at both snapshots and the span has no BL_EN edge (no LED, no draw).
   - **LEGAL-RF ledger (rev 5, capped)**: a span that overlaps a scheduled DU3/DU9 radio block or an S31-paced frame, each extended by T_REC_RF 20 ms [E], is charged in full to a per-session RF ledger while that ledger stays ≤ **RF_CAP 100 ms**; once full, such spans are STARVE. Recurring in-window droops are therefore bounded per session whatever their count or correlation with the schedule (≤ 12.08 mJ).
   - **RST ledger (rev 5)**: at the first poll after any warm reset with bit 4 = 1, charge T_RST_CHG = T_PW max 45 + LED off 1 + poll watchdog 15 = **61 ms** (U132 forces the latch, and Q99 drops CTRL, ≤ T_PW max after the last STAT_LD edge, whatever the reset class). The first 2 per DU1 session go to the RST ledger, later ones to STARVE. **A poll after a gap > T_GAP_CNT 20 ms without a reset (a resumed task) is charged the same way** (rev 6). An RTC CRC failure in DU1 sets the STARVE ledger to the cap (fail-dark; reported as display_fault branch_not_ready, UX nit 1).
   - **STARVE** otherwise, including spill from the RF and RST ledgers.
4. **Cap.** STARVE ≥ 50 ms → BL_EN low at that poll, display locks (cause starve).
5. **Supply recovery.** The ledgers are not reset by a supply recovery, an unlock, a lock episode reset or a warm reset; only a new DU1 session (screen asleep, then a new crossing) starts them at zero (UX to confirm the user-visible consequence: a second starve lock in the same session stays locked until the screen sleeps).

**IL5 rev 6** (discrete, time-ordered model of U131, the serialised polls and the ledgers; polls 10 ms with every third 15 ms; clear completion 0.5 / 6 / 12 ms): 6066 cases, **0 with ledgers < true draw at any snapshot**, **0 with the true draw above the DU6 term**, max poll gap 15.0 ms.

| Family | Cases | Locks | Worst true draw at the lock / end | Bound | Over bound | Notes |
|---|---|---|---|---|---|---|
| F1 single pulses | 270 | 0 | 5.0 ms | 78 ms | 0 | unexplained draw; locks at the cap; no lock |
| F1 pulse trains | 1080 | 1080 | 46.0 ms | 78 ms | 0 | unexplained draw; locks at the cap; 1080 of 1080 lock |
| F2 mixed SHED spans, pre-shed draw 1 ms (column: STARVE share) | 810 | 3 | 56.0 ms | — | 0 | DU8 ledger ≤ D_shed + 2 × 27 ms asserted in every case (post-shed draw 2 / 12 / 26 ms); draw outside the spans that SHED bounds is STARVE; 3 of 810 lock |
| F2 mixed SHED spans, pre-shed draw 5 ms (column: STARVE share) | 810 | 28 | 61.0 ms | — | 0 | DU8 ledger ≤ D_shed + 2 × 27 ms asserted in every case (post-shed draw 2 / 12 / 26 ms); draw outside the spans that SHED bounds is STARVE; 28 of 810 lock |
| F2 mixed SHED spans, pre-shed draw 14 ms (column: STARVE share) | 810 | 110 | 61.0 ms | — | 0 | DU8 ledger ≤ D_shed + 2 × 27 ms asserted in every case (post-shed draw 2 / 12 / 26 ms); draw outside the spans that SHED bounds is STARVE; 110 of 810 lock |
| F2 mixed SHED spans, pre-shed draw 26 ms (column: STARVE share) | 810 | 326 | 64.0 ms | — | 0 | DU8 ledger ≤ D_shed + 2 × 27 ms asserted in every case (post-shed draw 2 / 12 / 26 ms); draw outside the spans that SHED bounds is STARVE; 326 of 810 lock |
| F3 recurring droops in legal radio windows (to the lock) | 360 | 360 | 125.0 ms | 178 ms | 0 | RF ledger fills, then STARVE locks; 360 of 360 lock |
| F4 warm resets (1 per session) | 36 | 0 | 0.0 ms | 233 ms | 0 | reset charge inside the RST ledger; no lock |
| F4 warm resets (1 per session, draw before each) | 36 | 18 | 86.0 ms | 233 ms | 0 | reset charge inside the RST ledger; the 40 ms pre-reset draw is STARVE; 18 of 36 lock |
| F4 warm resets (2 per session) | 36 | 0 | 0.0 ms | 233 ms | 0 | reset charge inside the RST ledger; no lock |
| F4 warm resets (2 per session, draw before each) | 36 | 36 | 94.5 ms | 233 ms | 0 | reset charge inside the RST ledger; the 40 ms pre-reset draw is STARVE; 36 of 36 lock |
| F4 warm resets (3 per session) | 36 | 36 | 0.0 ms | 233 ms | 0 | RST ledger full: the third reset charges STARVE; 36 of 36 lock |
| F4 warm resets (3 per session, draw before each) | 36 | 36 | 94.5 ms | 233 ms | 0 | RST ledger full: the third reset charges STARVE; the 40 ms pre-reset draw is STARVE; 36 of 36 lock |
| F4b two no-draw resets, then pre-draw 10–60 ms before the third (reviewer probe 44.75 ms) | 900 | 900 | 90.0 ms | 233 ms | 0 | third reset charge spills to STARVE; pre-draw spans are STARVE; 900 of 900 lock |

**Bound check (rev 6):** 0 cases with the true draw above the family's DU6 term.


| Ledger | Per-session bound | Energy |
|---|---|---|
| DU8 (rev 6: 7 sheds; the hang is an RST charge, see below) | 105.12 mJ per shed | **0.7359 J** (rev 5 0.7328, rev 4 0.7165) |
| STARVE (rev 6: cap + the largest single increment, a spilled reset charge 61 ms) | 50 + 61 ms = 111 ms | 13.41 mJ |
| LEGAL-RF | 100 ms | 12.08 mJ |
| RST | 2 × 61 ms | 14.74 mJ |
| **Total vs 0.779 J** | | **0.7761 J, margin +2.9 mJ** |

Worst-case sheds covered with the O2 ledgers at their caps: 7 (DU6 premise 7).

**Hang (rev 6).** Rev 5 kept the hang allowance 0.2223 J = P_LED × 1.84 s (LED on for the whole hang). Rev 6 replaces it with the RST charge, because a hang can no longer draw unledgered for more than T_RST_CHG 61 ms: (a) **FW-POLL-LEDGER**: STAT_LD is pulsed only by the ledger task, after it has processed the previous snapshot (ledger update, lock decision, BL_EN write); no ISR, timer or DMA drives it. So while polls run, the ledger runs and charges every span. (b) If polls stop, U132 forces the latch ≤ T_PW max 45 ms after the last poll and the LED is off ≤ 61 ms after the last snapshot; (c) with the **clocked clear (U133, rev 6)** the latch can only clear at a poll edge, so a stopped-poll hang gets no re-enable at all. The hang ends in a WDO reset (or a resumed task after a gap > T_GAP_CNT); the first poll charges T_RST_CHG to the RST ledger (or STARVE once 2 are used). Enable opportunities with polls running stay ≤ 5 (P-OC4 (vi)), each one ledgered.

| Reserve option | DU8 allocation | STARVE | Total | Margin vs 0.779 J |
|---|---|---|---|---|
| **Rev 6 (recommended): hang as RST charge, reset spill budgeted in STARVE, no reset cap** | 0.7359 J | 111 ms | 0.7761 J | **+2.9 mJ** |
| Rev 6 + a per-session reset cap (lock after the 2nd abnormal warm reset; user-facing change) | 0.7359 J | 78 ms | 0.7721 J | +6.9 mJ |
| Rev 5 hang allowance kept, no reset cap | 0.7479 J | 111 ms | 0.7882 J | -9.2 mJ |
| Rev 5 hang allowance kept, reset cap | 0.7479 J | 78 ms | 0.7842 J | -5.2 mJ |

A reset cap alone cannot close the reserve while the hang allowance stays; the hang credit alone does. Firmware alive: ≤ 4 READY trips per lock episode (then retry_limit); each re-enable is BL-OFF until READY + VBR_OK, residue STARVE.

**Flags.** (i) Legal in-window store draw: rev 3 noted that legal DU3 patterns in DU1 can take V_BR to 2.81–3.11 V. If P-QB4 shows that in steady DU1, the RF ledger fills after ≈ 4–10 windows and the display starve-locks; it also means the existing DU3/DU6 allocation has no term for legal radio draw (pre-existing; lead question). (ii) P_LED assumes the LED is the only V_BR load in DU1; a V_BR-side load fault (TPS61021A switch limit 3 A typ) is outside the O2 fault set. (iii) U131 stuck-low is a latent loss of the count (P-OC8); stuck-high reaches the cap (fail-dark).

## 10. R96 drop against the downstream rail

R96 sits between the LMR38020 output node (FB sense, regulated 3.391–3.509 V) and every VBUCK load, outside the loop. Drop ≤ 23.9 mV at I_abs 1180 mA (R96 +1.5 %); at the rail_e V_SYS-min case (0.698 A) 14.2 mV. V_SYS min 3.200 V → **3.176 V** (bounding with I_abs): +26 mV to P8 3.15 V and +39 mV to the supervisor max (3.137 V = 3.200 − 0.063). Downstream VBUCK minimum 3.367 V for U90/U112/TPS61169 inputs (all ≤ 3.0 V minimum input) [verify each at apply].

## 11. Cost delta (frozen estimator bom_totals.py, variant e)

Added rows: 15; quantity +2 on SN74LVC1G74 (U124 OC latch, U131 VBR_LOW_SEEN), +1 on SN74LVC1G08 (U130 TPS61169 CTRL = BL_PWM ∧ BL_EN_out), SN74LVC1G11 (U121 BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅), SN74LVC1G32 (U129 Q97 gate = OC_OK ∨ FORCE) and SN74HC165 (U123 status byte 2). BL_EN_out uses the spare input of the existing AND3 for BL_PERMIT (0 gates). RILIM is a value change. SMT joints +157; unique extended parts 90 → 104.

| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |
|---|---|---|---|
| 1 | 1048.47 | 1106.09 | +57.62 |
| 2 | 617.00 | 645.81 | +28.81 |
| 10 | 400.24 | 411.59 | +11.35 |
| 100 | 301.74 | 307.88 | +6.14 |

## Summary keys

- OCP-DIV: 715 k / 523 k
- OCP-TAU-MS: 28.7 / 30.2 / 31.7
- OCP-TRIP-MA: 562 / 592 / 623
- OCP-RILIM: 64.9 k: 360 / 406 / 459 mA (need 320 mA)
- OCP-IABS-MA: 1180
- OCP-IL9-R5-FRESH: 16836 of 33810
- OCP-IL9-R6-FRESH: 0 of 33810
- OCP-IL9-ROM-FRESH: 22956
- OCP-IL9-RADAR-MS: 49
- OCP-TARM-NEED: 1.297
- OCP-NOPP: 5 (1 initial + 4 retries at 0.4501 s)
- OCP-TOFF-SET: 0.462
- OCP-TOFF-S: 0.46–1.20
- OCP-TOFF-MAX: 1.199 at V_SYS 3.176 V
- OCP-TARM: 1.30
- OCP-FCLR: 0.246 s at 239 mV (0.19 ms force at the clear); 0 s for t_p < 20 µs; full T_off at ≥ 2.06 ms
- OCP-TDIS-MS: 2.06
- OCP-TRE-MS: 4.7 (stress 0.88, residual ≤ 14.92 mV, T_off ≥ 0.449 s)
- OCP-NORM-PK-MA: 526.2
- OCP-NORM-MARGIN: +6.8 %
- OCP-STRESS-PK-MA: 552.3
- OCP-VA-1S: 5.084
- OCP-VA-1S-SHAPE: extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest TX+RAD (T_off min)
- OCP-VA-LATE: 4.904
- OCP-VA-DOUBLE: 5.294
- OCP-D6-WORST: 3.24437 at e 5.250 ms, tau 197.0 ms, b 2.00 ms
- OCP-D6-REV: 3.23247
- OCP-D6-ADJ-MVA: 1.74
- OCP-D6-BOUND-VA: 3.2461
- OCP-D6-MARGIN-MVA: 3.9
- OCP-FS-FAULT-VA: 16.67
- OCP-FS-NORM-VA: 15.84 / 3.175
- OCP-FS-NORMFR-VA: 15.91 / 3.203
- OCP-IL3-VA: 16.01 / 3.664
- OCP-D-VA: 3.234
- OCP-D-ENV-VA: 3.2395
- OCP-D-FORBID-VA: 3.2652
- OCP-D-CEX-VA: legal 3.2269; in-zone 3.2535
- OCP-TFR-MS: 8.02
- OCP-TBQ-MS: 235.3
- OCP-DU8GAP-MS: 211
- OCP-REP-PRE: 0.974
- OCP-REP-O2: 0.474
- OCP-G: unreachable (sustained G load); heating path no worse than baseline through unlock
- OCP-G-LOCK: first lock ≤ 1.47 s after onset; earliest unlock ≥ 30.03 s after it; longest MODE ≤ 0.00 s; LOWPK run ≤ 0; terminal peak ≥ 15.89 V; corners worse than baseline 0
- OCP-G-NOLOCK: corners worse than baseline without the lock: 8 of 64
- OCP-G-WORSE: 0
- OCP-G-MOOT: 2 rows with an extra MODE episode in a baseline with no HU5 window at any origin
- OCP-G-PHASE: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0
- OCP-DU6-MJ: 13.41
- OCP-DU6-MARGIN: +2.9
- OCP-DU8-SHED-MJ: 105.12
- OCP-DU6-ALLOC: 0.7359
- OCP-DU6-RF-MJ: 12.08
- OCP-DU6-RST-MJ: 14.74
- OCP-DU6-SHEDS: 7
- OCP-IL5: 6066 cases, 0 lost, 0 over bound, gap ≤ 15.0 ms
- OCP-DU6-MARGIN-CAP: +6.9
- OCP-DU6-MARGIN-R5H: -9.2 / -5.2
- OCP-DU6-STARVE-MS: 111
- OCP-NHW: 5
- OCP-R96-MV: 23.9
- OCP-VSYS-MIN: 3.176
- OCP-COST: 1: +57.62 / 2: +28.81 / 10: +11.35 / 100: +6.14
- OCP-BASE: 1048.47 / 617.00 / 400.24 / 301.74
