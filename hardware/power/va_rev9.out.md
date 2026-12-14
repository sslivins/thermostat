# va_rev9.py output (H-VA-FAULT plan rev 9)

Calculations, not measurements. Concatenated job outputs of run https://github.com/sslivins/thermostat/actions/runs/49377517905 at commit 75aa7ac (workflow power-models, Python 3.12.8, ubuntu-24.04). Regenerate: push to hw/cr3-radar or run the workflow, then concatenate the r9-* artifacts in this order: r9-1-calc, r9-2-A-base-v3-v4, r9-3-A-v1a, r9-4-A-v1b, r9-5-A-v1c, r9-6-A-v2, r9-7-F, r9-8-D-apqs, r9-9-D-rkgn, r9-10-D-hm.

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: C E S T W.

## T. T2 trip window

U118 INA186A3 (G 100, ±1.0%, V_OS 50 µV) → R_F 302 k 0.1 % / C96 100 nF C0G 5 % (τ 28.61 / 30.20 / 31.79 ms) → U119 TLV1821 IN− ; IN+ = REF3125 × 51.1 k / (54.9 k + 51.1 k) = **1.2052 V**. Errors: R96 ±0.988%, REF ±0.33%, divider ±0.2%, comparator V_OS 4 mV + I_B·R_F 0.36 mV. Divider picked (E96 0.1 %) as the highest threshold with trip max ≤ rev 8 trip max 622.8 mA.

| | trip min | nominal | trip max | max/min |
|---|---|---|---|---|
| rev 9 T2 | **583.1 mA** | 602.6 mA | **622.8 mA** | 1.0681 |
| rev 8 | 562.1 mA | 591.8 mA | 622.8 mA | 1.1079 |

Worst legal normal filtered peak at τ min (va_simplify A2 / A2b methods, recomputed): inrush on a block start 526.6 mA; inrush separated (swept) 531.9 mA. **Headroom of trip min over the worst legal peak 531.9 mA: +9.6%** (rev 8 +5.7%). Sensitivity row S1 552.5 mA (+5.5%); stress S2 519.4 mA (+12.3%).

## W. Retry timer and WIN window

TPL5111 (SNAS659B) timer mode, R_EXT 16.9 k 0.1 % 25 ppm/K: Eq. 1 / Table 1 set 3 gives t_IP 30.55 s nominal; R_EXT ±0.26% plus setting (SNAS659B 6.5, excl. R_EXT) ±0.60%, oscillator ±0.50%, temperature 400 ppm/K max x 65 K ±2.60%, supply 0.4 %/V x 0.2 V ±0.08%, life ±0.24% (linear sum ±4.02%): **t_IP 29.12 – 32.00 s**. DRV is high for t_IP − 50 ms and low for the last 50 ms; U124 clocks on the rising edge. First edge ≤ 120 ms after the TPL5111 power-up (R_EXT read), while SUP_OK still holds U124 clear (≥ 300 ms delay) and SHED is asserted.

WIN (U138 TLV1821, open drain, pulled up to BRANCH_ON'): IN+ = k·BRANCH_ON', k = 0.6350 (100 k / 174 k 0.1 %); IN− = C99 470 nF C0G charged from BRANCH_ON' through R101 2.00 M 0.1 %, discharged through BAT54 + 1 k when BRANCH_ON' falls. Residual after ≥ 10 ms off ≤ 0.32 V (BAT54 V_F max at 1 mA). Comparator V_OS ±4 mV and I_B·R ±2.4 mV at BRANCH_ON' ≥ 3.20 V. **WIN width 796 ms min (re-enable after ≥ 10 ms off), 947 ms nominal (from cold), 1006 ms max.** The UX floor is ≥ 100 ms; the firmware confirmation (1.3 s) is longer than WIN max, so WIN never extends it.

Retry clock delay (DRV → R102 2.00 M 0.1 % → C100 470 nF C0G, BAT54 reset → U139 SN74LVC1G17 → U124 CLK): VT+ 1.40–2.10 V, C ×0.95–×1.05, residual 0.32 V after the 50 ms DRV low: **D_EN 376 ms min, 680 ms nominal, 1059 ms max** after the DRV rise. TPL5111 DONE = U124 Q: a set drives DRV low for the rest of the interval (SNAS659B 7.3.2) and resets C100, so every retry enable follows the set by ≥ D_EN min and the branch is off for ≥ **376 ms** before it; the companion holds frames while OC_OK = 0 and DRV = 1, which also starts ≥ D_EN min before the enable (≥ 200 ms window + 8.02 ms frame). Retry period = t_IP (DONE does not change the interval).

## E. Luminance at the ceiling (UX question 2)

Line-only LED (store below V_RES under S2a, or no store): LED power = I_CAP min × VBUCK min − rest. Min panel 4.25 cd/m² per mA (595 cd/m² at 140 mA, parts-selection §3.9); 300 cd/m² needs 70.6 mA.

| Set point | Rest | LED mA | cd/m² (min panel) | vs 300 cd/m² |
|---|---|---|---|---|
| P_CAP 1.30 W | REST_AWAKE 679 mW | 62.7 | 267 | -33 |
| P_CAP 1.30 W | REST_MAX 855 mW | 41.2 | 175 | -125 |
| ceiling −20 mW | REST_AWAKE 679 mW | 60.4 | 257 | -43 |
| ceiling −20 mW | REST_MAX 855 mW | 39.0 | 166 | -134 |
| ceiling −22.75 mW (nominal 1.75 %) | REST_AWAKE 679 mW | 60.1 | 256 | -44 |
| ceiling −22.75 mW (nominal 1.75 %) | REST_MAX 855 mW | 38.7 | 164 | -136 |

With the store above V_RES the boost supplies the deficit, so the ceiling costs the store ≤ 20 mW × WIN max, not luminance. Normal sequencing keeps the backlight dark through WIN (confirmation ≥ 1.3 s > WIN max).

## C. Cost and parts delta (frozen estimator bom_totals.py variant e, live bom-v0.csv)

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added SMT joints | added parts |
|---|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 | 26 |
| **rev 9** | +56.37 | +28.18 | +13.99 | +8.44 | 90 → 101 | 130 | 23 |
| rev 9 with the separate STORE_OK comparator | +61.81 | +30.90 | +15.40 | +9.38 | 90 → 102 | 145 | 24 |

| Rev 9 vs rev 8 | -6.32 | -3.16 | +1.38 | +1.49 |
|---|---|---|---|---|

Rev 9 new / changed rows:

| Line | Ref | MPN | Block | p10 | p100 | src |
|---|---|---|---|---|---|---|
| OC1 | R96 | WSLP1206R0200DEA | O2 shunt 20 mohm 0.5 % 75 ppm/K (VBUCK total) | 1.66 | 1.33 | mouser |
| OC2 | U118 | INA186A3IDCKR | O2 current-sense amplifier | 0.6192 | 0.5457 | jlc |
| OC3 | U119,U138 | TLV1821DBVR | T2 trip comparator (TRIP_N, open drain) and WIN comparator (open drain, pulled up to BRANCH_ON') | 0.968 | 0.777 | digikey |
| OC4 | Q98,Q99 | BSS138 | WIN ceiling step (U92 set-point tap); BL_PERMIT pull-down from BL_HOLD | 0.0713 | 0.0587 | jlc |
| OC5 | C96 | GRM31C5C1H104JA01L | O2 filter C_F 100 nF C0G 5 % | 0.2069 | 0.1552 | jlc |
| OC7 | R97,R98 | RT0603BRD07 (E96 0.1 %) | T2 reference divider from REF3125 (U8), 2 x 0.1 % (values per section T) | 0.0389 | 0.0389 | jlc |
| R9-1 | U137 | TPL5111DDCR | retry timer: DRV = U124 CLK, t_IP ~30 s (timer mode, DONE = U124 Q) | 0.874 | 0.696 | digikey |
| R9-2 | R100 | RT0603BRD0716K9L | TPL5111 R_EXT 16.9 k 0.1 % 25 ppm/K | 0.078 | 0.073 | mouser |
| R9-3 | C99,C100 | GRM31C5C1E474JE01L | WIN timing C; retry clock delay C (470 nF C0G 5 % 25 V) | 0.925 | 0.43 | newark |
| R9-4 | R101,R102 | TNPW12062M00BEEA | WIN timing R; retry clock delay R (2.00 M 0.1 % 25 ppm/K) | 0.432 | 0.409 | mouser |
| R9-5 | D22,D23 | BAT54,215 | WIN timing C fast discharge; retry-delay C reset | 0.06 | 0.059 | arrow |
| R9-6 | MISC34 | R_F 302 k 0.1 %, WIN divider 100 k / 174 k 0.1 %, 1 k discharge series, 100 k WIN pull-up, 10 k TRIP_N pull-up, 3 x 100 k companion FT series (WIN, DRV, OC_OK), R_C ceiling (U92 tap, 1 %), 4 x 100 nF decap | rev 9 passives | 0.11 | 0.07 | est |

Logic added to existing BOM lines: {'SN74LVC1G74DCUR': 2, 'SN74LVC1G08DBVR': 1, 'SN74LVC1G11DBVR': 1, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 1}.

## S. Items that depend on the store S5 (#9 may change it)

- V_RES 1.06 V and the U96 STORE_OK threshold (S2a); DU1 entry keyed to STORE_OK
- S2a blank length (DU8 re-arm 373 / 816 ms) only matters below V_RES; frequency depends on how often a store is below V_RES
- luminance during WIN with BL_EN high above V_RES (boost covers the 20 mW ceiling step)
- store debit per enable ≤ 20 mW × WIN max
- U94 TPS61021A input range versus the new STORE_OK threshold
- nothing in the retry proof, T2 window, WIN or state D depends on the store (P_CAP billing, store not credited)

## Keys

- R9-T2-VTH: 1.2052
- R9-T2-DIV: 54.9k/51.1k
- R9-T2-MIN: 583.1
- R9-T2-NOM: 602.6
- R9-T2-MAX: 622.8
- R9-T2-TAU: 28.61/30.20/31.79
- R9-NORM-PK: 531.9
- R9-HEADROOM: +9.6%
- R9-DEN: 376/680/1059
- R9-PRE: 376
- R9-TIP: 29.12/30.55/32.00
- R9-WIN: 796/947/1006
- R9-E-P_CAP-1.30-REST_AWAKE: 267
- R9-E-P_CAP-1.30-REST_MAX: 175
- R9-E-ceiling-−20-REST_AWAKE: 257
- R9-E-ceiling-−20-REST_MAX: 166
- R9-E-ceiling-−22.75-REST_AWAKE: 256
- R9-E-ceiling-−22.75-REST_MAX: 164
- R9-COST: +56.37 / +28.18 / +13.99 / +8.44
- R9-COST-VS-R8: -6.32 / -3.16 / +1.38 / +1.49

_job 1-calc: 32 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: A.

## A. Persistent single fault with the hardware retry, VA from 1 s (base v3 v4)

Trip 622.8 mA (rev 9 max), release = trip (no hysteresis; earliest release), τ max 31.79 ms, branch off 3 ms after the set, on at once after a clear. The branch enable is credited only through Q (the direct TRIP_N input of U121 is not credited). Radar island on VBUCK through trips. 28 fault shapes (va_simplify shapes_for at the rev 9 trip) × 2 onset phases × 24 corners × variants: 3216 runs. Fault current is any branch load up to I_OS max: BL_HOLD and the dark backlight are not credited.

| Variant | Sets (max per run) | Worst VA from 1 s | Worst shape | ≤ 5.1? |
|---|---|---|---|---|
| base: no retry edge in the run (S1 latch) | 1 | 5.085 | extremal 0.9999 TX+RAD | yes |
| V3 edge every 1 ms (TPL5111 or SUP_OK fault: clear as soon as TRIP falls) | 349 | 5.085 | extremal 0.9999 TX+RAD | yes |
| V4 late set 10 ms, retry edge 20 ms after the set | 2 | 5.085 | extremal 0.9999 TX+RAD | yes |
| V4d double fault: late set 10 ms + edge every 1 ms (reported, not scored) | 119 | 5.341 | hard TX+RAD | not scored (double fault) |

Worst scored single-fault VA from 1 s in this run: **5.085 VA** (limit 5.1).

## Keys

- R9-A-base:: 5.085
- R9-A-V3_1ms: 5.085
- R9-A-V4_10ms_20ms: 5.085
- R9-A-V4d_10ms_1ms: 5.341
- R9-A-WORST-base-v3-v4: 5.085

_job 2-A-base-v3-v4: 294 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: A.

## A. Persistent single fault with the hardware retry, VA from 1 s (v1:0.0005,0.002)

Trip 622.8 mA (rev 9 max), release = trip (no hysteresis; earliest release), τ max 31.79 ms, branch off 3 ms after the set, on at once after a clear. The branch enable is credited only through Q (the direct TRIP_N input of U121 is not credited). Radar island on VBUCK through trips. 28 fault shapes (va_simplify shapes_for at the rev 9 trip) × 2 onset phases × 24 corners × variants: 1248 runs. Fault current is any branch load up to I_OS max: BL_HOLD and the dark backlight are not credited.

| Variant | Sets (max per run) | Worst VA from 1 s | Worst shape | ≤ 5.1? |
|---|---|---|---|---|
| V1 retry edge 0.5 ms after the first set (P >= 28 s: one edge) | 1 | 5.085 | extremal 0.9999 TX+RAD | yes |
| V1 retry edge 2 ms after the first set (P >= 28 s: one edge) | 1 | 5.085 | extremal 0.9999 TX+RAD | yes |

Worst scored single-fault VA from 1 s in this run: **5.085 VA** (limit 5.1).

V1 retry edges are placed relative to the first set, which is corner-independent (the OC trajectory is open loop in mk_oc); with P ≥ 28 s only one edge falls inside the run.

## Keys

- R9-A-V1_0.5ms: 5.085
- R9-A-V1_2ms: 5.085
- R9-A-WORST-v1:0.0005,0.002: 5.085

_job 3-A-v1a: 77 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: A.

## A. Persistent single fault with the hardware retry, VA from 1 s (v1:0.005,0.02)

Trip 622.8 mA (rev 9 max), release = trip (no hysteresis; earliest release), τ max 31.79 ms, branch off 3 ms after the set, on at once after a clear. The branch enable is credited only through Q (the direct TRIP_N input of U121 is not credited). Radar island on VBUCK through trips. 28 fault shapes (va_simplify shapes_for at the rev 9 trip) × 2 onset phases × 24 corners × variants: 1248 runs. Fault current is any branch load up to I_OS max: BL_HOLD and the dark backlight are not credited.

| Variant | Sets (max per run) | Worst VA from 1 s | Worst shape | ≤ 5.1? |
|---|---|---|---|---|
| V1 retry edge 5 ms after the first set (P >= 28 s: one edge) | 2 | 5.085 | extremal 0.9999 TX+RAD | yes |
| V1 retry edge 20 ms after the first set (P >= 28 s: one edge) | 2 | 5.085 | extremal 0.9999 TX+RAD | yes |

Worst scored single-fault VA from 1 s in this run: **5.085 VA** (limit 5.1).

V1 retry edges are placed relative to the first set, which is corner-independent (the OC trajectory is open loop in mk_oc); with P ≥ 28 s only one edge falls inside the run.

## Keys

- R9-A-V1_5ms: 5.085
- R9-A-V1_20ms: 5.085
- R9-A-WORST-v1:0.005,0.02: 5.085

_job 4-A-v1b: 103 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: A.

## A. Persistent single fault with the hardware retry, VA from 1 s (v1:0.1,0.3)

Trip 622.8 mA (rev 9 max), release = trip (no hysteresis; earliest release), τ max 31.79 ms, branch off 3 ms after the set, on at once after a clear. The branch enable is credited only through Q (the direct TRIP_N input of U121 is not credited). Radar island on VBUCK through trips. 28 fault shapes (va_simplify shapes_for at the rev 9 trip) × 2 onset phases × 24 corners × variants: 1248 runs. Fault current is any branch load up to I_OS max: BL_HOLD and the dark backlight are not credited.

| Variant | Sets (max per run) | Worst VA from 1 s | Worst shape | ≤ 5.1? |
|---|---|---|---|---|
| V1 retry edge 100 ms after the first set (P >= 28 s: one edge) | 2 | 5.085 | extremal 0.9999 TX+RAD | yes |
| V1 retry edge 300 ms after the first set (P >= 28 s: one edge) | 2 | 5.085 | extremal 0.9999 TX+RAD | yes |

Worst scored single-fault VA from 1 s in this run: **5.085 VA** (limit 5.1).

V1 retry edges are placed relative to the first set, which is corner-independent (the OC trajectory is open loop in mk_oc); with P ≥ 28 s only one edge falls inside the run.

## Keys

- R9-A-V1_100ms: 5.085
- R9-A-V1_300ms: 5.085
- R9-A-WORST-v1:0.1,0.3: 5.085

_job 5-A-v1c: 76 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: A.

## A. Persistent single fault with the hardware retry, VA from 1 s (v2)

Trip 622.8 mA (rev 9 max), release = trip (no hysteresis; earliest release), τ max 31.79 ms, branch off 3 ms after the set, on at once after a clear. The branch enable is credited only through Q (the direct TRIP_N input of U121 is not credited). Radar island on VBUCK through trips. 28 fault shapes (va_simplify shapes_for at the rev 9 trip) × 2 onset phases × 24 corners × variants: 1872 runs. Fault current is any branch load up to I_OS max: BL_HOLD and the dark backlight are not credited.

| Variant | Sets (max per run) | Worst VA from 1 s | Worst shape | ≤ 5.1? |
|---|---|---|---|---|
| V2 retry from rest: tripped for >= 1.2 s, edge at 1.2 s + 0 ms | 1 | 4.882 | slow 1.02 TX+RAD | yes |
| V2 retry from rest: tripped for >= 1.2 s, edge at 1.2 s + 5 ms | 1 | 4.952 | extremal 0.999 TX+RAD | yes |
| V2 retry from rest: tripped for >= 1.2 s, edge at 1.2 s + 100 ms | 1 | 4.611 | slow 1.002 RX | yes |

Worst scored single-fault VA from 1 s in this run: **4.952 VA** (limit 5.1).

## Keys

- R9-A-V2_0ms: 4.882
- R9-A-V2_5ms: 4.952
- R9-A-V2_100ms: 4.611
- R9-A-WORST-v2: 4.952

_job 6-A-v2: 103 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: F.

## F. First second with the retry clock (fault from the event, power-up hold not credited)

| Shape | Clock | First second | From 1 s |
|---|---|---|---|
| hard | edge every 1 ms (V3) | 16.94 | 4.943 |
| hard | edges at 0.3 s + 28 k | 16.67 | 3.695 |
| hard | edges at 0.6 s + 28 k | 16.74 | 3.695 |
| extremal | edge every 1 ms (V3) | 16.91 | 4.831 |
| extremal | edges at 0.3 s + 28 k | 16.65 | 3.695 |
| extremal | edges at 0.6 s + 28 k | 16.71 | 3.695 |

First second worst **16.94 VA** (limit 17.0).

## Keys

- R9-FS: 16.94

_job 7-F: 52 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: D.

## D. State D (U90 enable) with the WIN ceiling and the frame hold, VA from 1 s

Stage A 16320 runs at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (e 0–8 ms step 2, burst τ 0–198 ms step 6, frame ψ -500, -400, -377, -376, -375, -300, -250, -211, -210, -209, -200, -150, -100, -60, -30, -8, -4, -1, 0, 4, 10, 30, 100, 500 ms); stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap. Island peak 311 mW for 8.02 ms per frame on top (throttle not credited). Load billed at P_CAP outside the branch-off gap before the enable; inside it, the rest load REST_RX (1245 mW) with the bursts on top.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| a: reference: island decoupled, no ceiling, no hold, gap 0 | 796 ms | 3.27152 | -21.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| p: **rev 9 retry enable: ceiling −20 mW, WIN hold, pre-hold and branch-off gap 376 ms (D_EN min, DONE = Q), W min** | 796 ms | 3.20803 | +42.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -400 ms |
| q: rev 9 retry enable without the ceiling (WIN hold, pre-hold and gap 376 ms) | 796 ms | 3.23347 | +16.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |
| s: retry enable, DONE path failed (gap 0; ceiling, WIN hold, pre-hold 376 ms) | 796 ms | 3.23242 | +17.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -377 ms |

## Keys

- R9-D-a: 3.27152
- R9-D-p: 3.20803
- R9-D-q: 3.23347
- R9-D-s: 3.23242

_job 8-D-apqs: 1316 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: D.

## D. State D (U90 enable) with the WIN ceiling and the frame hold, VA from 1 s

Stage A 16320 runs at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (e 0–8 ms step 2, burst τ 0–198 ms step 6, frame ψ -500, -400, -377, -376, -375, -300, -250, -211, -210, -209, -200, -150, -100, -60, -30, -8, -4, -1, 0, 4, 10, 30, 100, 500 ms); stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap. Island peak 311 mW for 8.02 ms per frame on top (throttle not credited). Load billed at P_CAP outside the branch-off gap before the enable; inside it, the rest load REST_RX (1245 mW) with the bursts on top.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| r: retry enable, pre-hold and gap 210 ms (sensitivity: 200 ms window + frame) | 796 ms | 3.20817 | +41.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 4.0 ms, τ 24.0 ms, ψ -375 ms |
| k: retry enable, W = 100 ms (UX floor), pre-hold and gap 376 ms | 100 ms | 3.24015 | +9.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -376 ms |
| g: boot / DU8 / AC-return, sensitivity: RADAR_EN early, island POR at t_en + 0.10 s, gap 208 ms | 796 ms | 3.20825 | +41.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 84.0 ms, ψ -250 ms |
| n: island off, S3 broken: island POR at the enable (b = 0), gap 208 ms | 796 ms | 3.20828 | +41.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 4.0 ms, τ 174.0 ms, ψ -60 ms |

## Keys

- R9-D-r: 3.20817
- R9-D-k: 3.24015
- R9-D-g: 3.20825
- R9-D-n: 3.20828

_job 9-D-rkgn: 703 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_

---


Calculations, not measurements. Reuses va_fault_plan.py (bridge 400 steps/cycle) and va_simplify.py; Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459 mA. Sections: D.

## D. State D (U90 enable) with the WIN ceiling and the frame hold, VA from 1 s

Stage A 8160 runs at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (e 0–8 ms step 2, burst τ 0–198 ms step 6, frame ψ -500, -400, -377, -376, -375, -300, -250, -211, -210, -209, -200, -150, -100, -60, -30, -8, -4, -1, 0, 4, 10, 30, 100, 500 ms); stage B 432 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap. Island peak 311 mW for 8.02 ms per frame on top (throttle not credited). Load billed at P_CAP outside the branch-off gap before the enable; inside it, the rest load REST_RX (1245 mW) with the bursts on top.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| h: **rev 9 boot / DU8 / AC-return enable: island off (U117 cleared by the shed), RADAR_EN after the 1.3 s confirmation (island POR at t_en + 1.30 s), gap 208 ms (FW-DU8-GAP)** | 796 ms | 3.20868 | +41.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 84.0 ms, ψ -250 ms |
| m: boot / DU8 / AC-return, FW-DU8-GAP broken: gap 100 ms (CR-1 qualification only), island POR at t_en + 1.30 s | 796 ms | 3.20868 | +41.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 84.0 ms, ψ -250 ms |

## Keys

- R9-D-h: 3.20868
- R9-D-m: 3.20868

_job 10-D-hm: 460 s on 4 cores, commit 75aa7ac, run https://github.com/sslivins/thermostat/actions/runs/49377517905_
