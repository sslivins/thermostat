# H-VA-FAULT simplification study (issue #8)

Status: **planning study, calculated, not measured.** Nothing here changes the interface contract or plan rev 8. Rev 8 is the baseline.
Author: hw-electronics (claude-opus-5.5). Written 2026-12-14 at about 02:30 Pacific.
Baseline source: `hw/cr3-radar` 9f6acbc (plan rev 8). The lead decision is #8 7693671887; the rev 8 return is #8 7693656043 (F1–F4).
Model: `hardware/power/va_simplify.py`. Its output is `hardware/power/va_simplify.out.md`. It reuses `va_fault_plan.py` and the frozen BOM estimator.
Runs: builder.mi, Docker `python:3.12-slim` (Python 3.12.16), containers `hw-elec-simp-*`. Reproduce with `cd hardware/power && python va_simplify.py`; set env `SIMP` to choose sections (`A A3 B C`) and `SIMP_D` to choose designs.

Every number below is a **calculated model result**. None is a bench measurement. Datasheet-limited items are marked [verify].

## 1. Why the design keeps growing

Rev 5–8 findings fall into three families. Each family exists because of one feature:

| Family | Rev 5–8 findings | Root feature |
|---|---|---|
| **A. Firmware-cleared OC latch** | R5-2, R5-4, R6-2, R7-2, R7-4, R8-2 (F2, 1.99 ms dip gap), R8-4 (F4, SUPPLY_WAIT SHED recovery while dark); R8-1 in part | Firmware can clear OC_OK and re-enable the branch. This needs CLR_ARM, the STAT_LD poll-clocked clear, the U132 reset inhibit, the U134–U136 supply witnesses, retry counters and the ARMING / STUCK_OFF / SUPPLY_WAIT states. Every clear path then races resets, supply dips and Wi-Fi events. |
| **B. DU1 degraded-session store ledgers** | R5-3, R6-3, R7-3, R8-3 (F3, a 134 ms debit against a 111 ms STARVE term) | The store (below V_RES) may drive the backlight. DU6 must therefore bound every store draw per session: the DU8 / LEGAL-RF / RST / STARVE ledgers, IL5 and FW-POLL-LEDGER. |
| **C. State D margin** | R5-1, R6-1, R7-1, R8-1 (F1, Wi-Fi cap invalidated by a restart) | The U90 enable inrush plus the full radar and Wi-Fi TX budget leaves only +11.5 mVA with no TX cap, against the team rule of ≥ 32 mVA. The margin therefore depends on firmware holding FW-WIFI-TXCAP-WIN across every Wi-Fi state change. |

Patching the findings one by one (S0) keeps all three roots. Each patch adds a new interaction.

## 2. Options

| ID | Change |
|---|---|
| **S0** | Rev 8 plus sketched fixes for F1–F4 (§3). |
| **S1** | The OC latch U124 is **set by TRIP only** and **cleared only by a cold power-up**: CLR̅ comes from a POR supervisor on V_SYS (TPS3839-class [verify]). There is no firmware clear, and FORCE no longer sets the latch. |
| **S1-T2** | S1 with a tighter trip window. The comparator is a TLV7011, referenced from the existing REF3125 through a 0.1 % divider and fed straight from the INA output with no divider. R96 becomes a 0.5 %, 50 ppm/K part. |
| **S1r** | Fallback if UX rejects S1: a hardware-only slow auto-retry (RC, about 30–60 s, no firmware). |
| **S2a** | No store-driven backlight below V_RES. A STORE_OK comparator (TLV7011 [verify threshold and hysteresis]) and a 1G08 make U94 store-boost EN = BL_EN_out ∧ STORE_OK. Below V_RES the LED runs from the line only, which is the DU7 zero-store case. |
| **S2b** | The store never carries the backlight: every shed goes dark. |
| **S2c** | Remove DU1 entirely. Mentioned only; it overlaps S2b. |
| **S3** | Firmware rule: radar stays off (RADAR_EN low) while the U90 enable is permitted but not yet confirmed. |
| **S3+ceil** | S3 plus a backlight/throttle ceiling 20 mW lower during the enable window. The lower ceiling is the **default after any restart**, so the rule fails safe. |

## 3. S0: rev 8 plus fixes (baseline)

Fix sketches only:

- **F1, Wi-Fi restart invalidates the cap.** Serialise every Wi-Fi state change (restart, reconnect, country or PHY change) with the enable window. Firmware must not change Wi-Fi state while CLR_ARM/UI_ALLOW is open. Any cap invalidation revokes CLR_ARM and UI_ALLOW synchronously, before the driver call returns, and the restart path re-applies the cap before TX.
- **F2, 1.99 ms short-dip gap.** Gate the clear in hardware with SUPPLY_SEEN (+1 1G08) so that a dip shorter than the witness window cannot complete a clear. The alternative is a minimum FORCE discharge time longer than the witness gap.
- **F3, DU6 debit crosses the STARVE cap.** Debit before enabling and **fail dark** if the pre-debit would cross the cap. Never debit after the draw.
- **F4, SUPPLY_WAIT SHED recovery while dark.** Recover from a SHED clear with a dark BL_EN pulse and CTRL gated through BL_PERMIT, or take a fail-dark exit to READY.

Residual risk: none of the three root features is removed. A reviewer would need to re-check every new interaction, as with rev 5–8. Each of those four rounds produced 4–5 new findings.

Margins: same as rev 8. Single fault from 1 s: **5.081 VA** (limit 5.1). First second: **16.67 VA** (limit 17). State D: **3.2115 VA, +38.5 mVA** with the cap. DU6 at 40 cd/m²: +89.1 mJ (11.4 %). All per rev 8.

Cost: +0.13 / +0.05 USD at qty 1 / 100 versus rev 8.

## 4. S1: hardware-only OC latch, cleared by cold power-up

### 4.1 What it removes

- **Hardware:** U120, R_T and C97 (T_ARM timer), Q97, R_D, U129, U125, U133, U134, U126, U135, U136, and status byte 3.
- **Firmware:** the CLR_ARM / STAT_LD poll-clocked clear, ARMING, SUPPLY_WAIT, STUCK_OFF, the retry counter, the hold-off and touch unlock, T_ARM, and the P-OC8 pin-quiet requirements for GPIO43 and P2.
- **FW-UI-LOCK** shrinks to READY / LOCKED. LOCKED is terminal until power-off.

With S1 alone (DU1 kept), some parts stay:

- U132 POLL_ALLOW stays because the RST ledger bound in DU1 still needs it; it is routed to the LED permit (+1 1G08).
- U127 stays for STARVE_CLR̅, and U131 stays.

Only S1+S2a removes U132 and U127 entirely.

### 4.2 Clear condition

CLR̅ is driven by a POR supervisor on V_SYS. With live firmware, V_SYS collapses at least 4.3 s after line loss; with hung firmware it takes about 6.5 s (rev 8 hold-up model). The service text says: **"switch the thermostat off at the breaker or the furnace for at least 10 s"**. A real cold start always clears the latch, because V_SYS starts below the POR threshold. The supervisor part and its threshold are [verify].

### 4.3 Single-fault VA

With no retries, the single-fault results are:

| Fault | VA from 1 s |
|---|---|
| Hard fault | **3.939** |
| Slow ramp | 4.882 |
| Pulsed | 4.596 |
| Extremal ramp-and-hold | **5.081** (sets the limit) |

The extremal ramp-and-hold sits just under the trip and never trips, so S1 does not change it. The rev 8 T_off = 0 row (4.993 VA) shows that even a hardware auto-retry with no off time would be VA-safe, which supports S1r.

### 4.4 Can the threshold or τ give ≥ 15 % headroom? Calculated: no

**A1: trip window** (trip max fixed at 623 mA)

| Window | Trip max / trip min | Trip min |
|---|---|---|
| T0 (rev 8) | 1.1078 | 562 mA |
| T1 (REF3125-referenced comparator, no divider) | 1.0731 | 580 mA |
| T2 (T1 + 0.5 %, 50 ppm shunt) | 1.0587 | 588 mA |

**A2: worst legal normal filtered peak** (at τ min; extremal holds 0.9999 / 0.999 / 0.998 / 0.995; steady-state filter init)

| τ nominal | 30.2 ms (rev 8) | 50 ms | 75 ms | 100 ms | 150 ms | 200 ms | 300 ms |
|---|---|---|---|---|---|---|---|
| Worst peak | **526.6 mA** | 474.1 | 447.7 | 436.2 | 427.4 | 422.6 | 417.3 |
| Headroom over T0 trip min | +6.8 % | +18.6 % | | +28.9 % | | | |

At τ 30.2 ms the headroom is +10.2 % with T1 and **+11.7 % with T2**.

Further A2 points:

- **N1, no U90 inrush in the filter memory:** 463.8 mA, giving +21.2 % with T0. The worst peak is set by the U90 enable inrush (about 1.38 mC, about 48 mA after filtering) adding to the TX blocks.
- **A2b, inrush moved off the TX blocks:** worse, 531.9 mA. Separating them doesn't help. Only keeping the inrush out of the filter memory helps.
- **S1 sensitivity case** (rev 8 §2.8): 552.5 mA.

**A3/A4: does the single fault still meet the limits?**

| Design | Worst normal-peak headroom | Single fault from 1 s (≤ 5.1) | First second (≤ 17) |
|---|---|---|---|
| D0: T0, τ 30.2, 623 (rev 8) | +6.8 % | **5.081 ✓** | 16.67 ✓ |
| D0-T2: T2 window, same 623 max | **+11.7 %** | **5.081 ✓** (fault side unchanged) | 16.67 ✓ |
| D1: τ 100, 623 | +28.9 % | 5.860 ✗ | 16.98 ✓ |
| D2: τ 150, 623 | | 6.495 ✗ | 17.26 ✗ |
| D3: T1, τ 100, 600 | | 5.707 ✗ | 17.08 ✗ |
| D4: τ 100, 580 | | 5.582 ✗ | 17.03 ✗ |
| D5: τ 75, 623 | | 5.586 ✗ | 16.88 ✓ |
| D6: T2, τ 30.2, 641 (+15 %) | +15 % | 5.202 ✗ | 16.68 ✓ |
| D7: T0, τ 30.2, 671 (+15 %) | +15 % | 5.394 ✗ | 16.70 ✓ |

Why neither lever works:

- A longer τ lets the extremal ramp-and-hold fault draw I_OS (459 mA max) for longer before the filtered value reaches the trip.
- A higher trip raises the extremal hold level directly, by about 6.6 mVA per mA of trip max at τ 30.

**Conclusion.** Worst-case ≥ 15 % headroom is **not reachable within 5.1 VA** by moving the threshold or τ. The best worst-case result is **+11.7 %** with T2 at an unchanged 5.081 VA. Nominally, T2 trips at about 605 mA, which is about +15 % over the worst peak (an RSS-type argument, not worst-case).

The remaining lever is the U90 enable inrush. Pre-holding V_BR, or a slower U90 soft-start, would move the worst normal peak toward the N1 floor of 463.8 mA (+27 % with T2). That needs inrush data that is [verify] / bench.

### 4.5 Nuisance-trip risk

To trip in normal operation, the filtered current must exceed trip min. That needs all of the following at once:

- maximum legal backlight;
- the U90 enable inrush inside the filter memory;
- worst-case Wi-Fi/radar TX blocks;
- every tolerance at its adverse extreme.

With T2, even that stack sits 11.7 % below the trip. Without an enable in the window (N1) it is 27 % below. So a nuisance trip is only possible within about 100 ms of a U90 enable (boot, DU8 re-enable), and only with adverse tolerances.

The model cannot give a probability; it shows that the worst case does not reach the trip. The risk with S1 is in the **consequence**: a nuisance trip leaves the display dark until power-off. Heating is unaffected. Mitigations:

- Bench-measure the inrush charge and filtered peak, and margin against them before freezing.
- Keep S1r as a hardware fallback.

### 4.6 Residual risks

- The supervisor threshold and V_SYS decay: a brownout that drops V_SYS below POR clears the latch. This is a hardware cold start, and the hold-up model covers it in VA terms: each POR is one retry, rate-limited by the ≥ 4.3 s collapse. [verify] against the chosen part.
- State D still exists through DU8 SHED-clear re-enables, which firmware times. F1 becomes a synchronous check in the same critical section as the BL_EN pulse, plus "no Wi-Fi restart while the window is open". S3+ceil removes it completely (§6).
- R7-2's GPIO23 BL_EN quiet requirement stays for DU8.

### 4.7 Margins, cost and UX

Margins: single fault from 1 s **5.081 VA** (worst; hard fault 3.939); first second **16.67 VA**; state D as rev 8 or per S3.

Cost:

| Variant | Δ vs rev 8, qty 1 / 2 / 10 / 100 (USD) | Unique ext. parts |
|---|---|---|
| S1 | +45.46 / +22.73 / +9.01 / +4.86, i.e. **−17.23 at qty 1, −2.09 at qty 100** | 105 → 101 |
| S1-T2 | +40.51 / +20.26 / +7.82 / +4.13 | 100 |

**UX flag:** after any OC trip, real or nuisance, the display stays dark until the thermostat is powered off for at least 10 s. Heating, cooling and remote control continue. The app and HA can show the existing `retry_limit`-pattern message ("display off: power fault; switch off for 10 s to reset"). S1r would instead give "display recovers by itself after about 1 min".

## 5. S2: simplify DU1

### S2a (recommended form)

Hardware: STORE_OK comparator plus 1G08. U94 store EN = BL_EN_out ∧ STORE_OK.

Removes:

- U131 and STARVE_CLR̅;
- all DU6 ledgers (DU8 per shed, LEGAL-RF, RST, STARVE), FW-POLL-LEDGER and IL5;
- the reserve role of the 0.779 J DU6 budget.

DU2, DU3, DU5 and DU7 stay. Hang above V_RES is bounded by the existing TPS3430 WDO (0.2223 J once).

Findings eliminated: R5-3, R6-3, R7-3, R8-3 (F3).

Residual risks:

- STORE_OK threshold and hysteresis versus V_RES, and comparator chatter near the threshold [verify].
- The LED on line power only below V_RES is the DU7 zero-store case, which already passes the VA limits.

Margins: DU6 is no longer a ledger budget. Store use above V_RES is unchanged from rev 8.

Cost: +0.28 / +0.09 USD at qty 1 / 100 alone. Inside S1 it lets U132, U127 and the extra 1G08 go (see combinations).

**UX flag:** when the store is below V_RES (cold boot, or after a long outage), a SHED blanks the display until the DU8 re-arm: ≤ 373 ms clean, ≤ 816 ms worst. The DU8 "no blank" promise holds only above V_RES. This changes the UX approval of DU8.

### S2b

Every shed goes dark, and the #6 UI-buffer backlight role ends. Cost −0.88 / −0.33 USD at qty 1 / 100. **Not recommended:** the UX loss is much larger than S2a's, for almost no saving.

## 6. S3: radar off until the enable is confirmed

**B: state D, VA from 1 s** (limit 3.25; team margin rule ≥ 32 mVA)

| Variant | VA | Margin |
|---|---|---|
| Rev 8 (17 dBm window, no S3) | 3.2115 | +38.5 mVA |
| No cap, no S3 (rev 6 sweep) | 3.24437 | +5.6 |
| **S3**, no cap | 3.23847 | **+11.5 ✗** |
| S3, no cap, island at b 0.02 / 0.10 s | 3.24353 / 3.24285 | +6.5 / +7.2 |
| S3 + 17 dBm window | 3.20419 | +45.8 |
| S3 + 17 dBm window, island at any b | about 3.2085 | +41.4 |
| **S3 + ceiling −20 mW**, no cap | **3.20119** | **+48.8 ✓** |
| S3 + ceiling −10 / −30 mW | 3.21981 / 3.18261 | +30.2 / +67.4 |

**Conclusion.** S3 alone does **not** remove the TX-cap dependence: +11.5 mVA is below the 32 mVA rule. **S3 + ceiling −20 mW** removes it with +48.8 mVA.

The ceiling is safe after a restart because the reduced ceiling is the boot default. It is raised only after the enable is confirmed, so a Wi-Fi restart can no longer invalidate the margin (F1 class). The alternative is a permanent 17 dBm Wi-Fi cap, which costs about 4 dB of link budget.

Findings eliminated with the ceiling: R5-1, R6-1, R7-1, R8-1 (F1). The settle times of the real backlight and throttle are [verify]; the model assumes the rev 8 window of about 1.3 s.

Cost: 0 (firmware only).

**UX flag:** the radar is blind for about 1.3 s after each enable. The backlight is about 20 mW dimmer for about 1.3 s after each re-enable. The permanent-cap alternative costs Wi-Fi range.

## 7. Combinations

| Option | Removes families | Single fault from 1 s / first second | State D margin | DU6 | Δ vs rev 8, qty 1 / 100 (USD) | Unique ext. parts | UX change |
|---|---|---|---|---|---|---|---|
| S0 | none (patches) | 5.081 / 16.67 | +38.5 (cap) | ledgers, +89 mJ | +0.13 / +0.05 | 105 | none |
| S1 | A | 5.081 / 16.67 | per rev 8 or S3 | ledgers | −17.23 / −2.09 | 101 | dark until power-off |
| S1-T2 | A, plus +11.7 % nuisance headroom | 5.081 / 16.67 | | ledgers | −22.18 / −2.82 | 100 | as S1 |
| S2a | B | unchanged | unchanged | none | +0.28 / +0.09 | 105 | short blank at sheds below V_RES |
| S3+ceil | C | unchanged | +48.8 | unchanged | 0 | 105 | radar blind and backlight −20 mW for about 1.3 s |
| S1 + S2a (+S3) | A, B (C with ceil) | 5.081 / 16.67 | +48.8 | none | −28.03 / −2.82 | 98 | S1 + S2a + S3 |
| **S1-T2 + S2a + S3+ceil** | **A, B, C** | **5.081 / 16.67** | **+48.8** | **none** | **−32.98 / −3.55** (i.e. +29.71 / +14.86 / +6.09 / +3.39 USD) | **97** | S1 + S2a + S3 |
| S1 + S2b (+S3) | A, B, C | 5.081 / 16.67 | +48.8 | none | −29.18 / −3.24 | 98 | every shed dark (not recommended) |

Under S1+S2a, U132 and U127 are both removed. U132's two roles were the reset race on the clear (S1 removes it) and the RST ledger bound (S2a removes it).

What remains in the combined design:

- the R96 / INA186 / TLV7011 / U124 trip, cleared by POR;
- BRANCH_ON′ = ¬SHED ∧ RUN_ON_AC ∧ OC_OK;
- DU2, DU3, DU5 and DU7, plus DU8 re-arm;
- in firmware: the enable-window ceiling, RADAR_EN after the enable is confirmed, and the DU8 BL_EN pulse.

## 8. Recommendation

1. **Adopt S1-T2 + S2a + S3+ceil as the rev 9 basis**, instead of patching rev 8 (S0). It removes all three finding families (every rev 5–8 finding except the GPIO23 quiet requirement, which DU8 still needs). It keeps the 5.081 VA / 16.67 VA fault margins and raises state D to +48.8 mVA with no Wi-Fi cap. It saves about 33 USD per unit at qty 1 (3.55 USD at qty 100) and 8 unique parts.
2. **Needs UX and Stefan:**
   - S1: dark until power-off ≥ 10 s after any OC trip.
   - S2a: a short blank at sheds below V_RES.
   - S3: a −20 mW backlight ceiling for about 1.3 s after each enable.

   If UX rejects S1, use **S1r** (hardware slow auto-retry, about 30–60 s). It keeps family A removed, because no firmware clear exists. It is VA-safe per the rev 8 T_off = 0 row (4.993 VA), and because its enables are not firmware-timed it relies on S3+ceil for state D.
3. **Not recommended:** S2b (UX loss), a longer τ or a higher trip (each fails 5.1 VA), and S3 without the ceiling (+11.5 mVA).
4. Before rev 9 freezes, the nuisance headroom (+11.7 % worst-case, about +15 % nominal) should be checked against a bench measurement of the U90 inrush and the filtered peak. If pre-holding V_BR or a slower soft-start keeps the inrush out of the filter, the worst-case headroom rises toward +27 %.

## 9. Open items [verify]

- The POR supervisor part, threshold and delay; the V_SYS decay against the "off ≥ 10 s" service text.
- The TLV7011 STORE_OK threshold and hysteresis relative to V_RES; the REF3125 divider for T2; the R96 0.5 % 50 ppm MPN and its availability (prices for new rows are estimates).
- U90 enable inrush charge (model about 1.38 mC); real backlight and throttle settle times for the ceiling window.
- Availability of the new parts (TLV7011, supervisor, 0.5 % shunt) is **unverified**.
- None of this is measured. All results are model outputs from `va_simplify.py` at the commit that adds this study.
