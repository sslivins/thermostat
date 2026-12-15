<!-- Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49457690430 (power-models.yml, job rev11, 12 matrix jobs, all green) at commit c6071083a388d565f85db247ef04beaae53e7b9f. Each job's artifact r11-<id> is reproduced verbatim below, in job order. Calculations, not measurements. Note: the B-section header line in jobs 09/10 prints 'τ = τ max' for the τ min run (29.761 ms, R10TAUIDX 0); label only, the value used is the one shown. -->

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: C E G I L S U.

## I. First second: analytic bound under the limiter (U150)

I_OL = 12 / R_ILIM(kΩ), R_ILIM 33.2 k 1 %: nominal 361.4 mA; datasheet ±15 % (the 120 k spec point; 12 k is ±5 %) and R_ILIM 1.65 % → **I_OL 302.2 / 422.6 mA** (min / max).

| Term at the terminals (all at their peaks at once) | Bound |
|---|---|
| U150 output (active current limit) | 422.6 mA |
| C_IN ≤ 1.0 µF on the bridge (+) node × max dv/dt 17.59 kV/s | 17.59 mA |
| PFB divider (32 k per arm) at the 33 VAC crest | 1.45 mA |
| U151 crest detector (divider + C_PK charge at max dv/dt) | 1.03 mA |
| **Peak line current bound** | **442.7 mA** |
| Fast-trip excursions: 120 × (0.805 A)² × 2 µs per 200 ms (added in quadrature) | 778.3 mA² |

Current-limit bound (any load, any logic state, every window that ends before the bypass closes): 33 × 0.4436 = **14.64 VA**. This is the fallback if the D150 EN hold fails (single fault).

**Charge bound (rev 11 design: BP_OK = 0 holds the buck EN low, D150).** Before the bypass closes U150 only charges the bulk: over any 200 ms window ∫i ≤ C_max V′ + I_LEAK × 0.2 s = 396 µF × 45.67 V + 1.5 mA × 0.2 s = 18.38 mC, and i ≤ I_OL max, so ∫i² ≤ I_OL max × ∫i → I_rms,a ≤ √(38.85 + 0.78) mA·A + I_UP 20.07 mA = **219.1 mA**.

- After the bypass closes (T_bp ≥ 0.193 s) the bulk is full (section L: precharge ≤ the limiter-phase time) and the loads start from it. Comparison (as I2): that trajectory's current is ≤ the same-load steady one, ≤ 5.1 VA (single fault, worst) → I_rms,b ≤ 154.5 mA at 33 VAC.
- A window that straddles the closure splits into two disjoint intervals, so ∫i² adds: I_rms ≤ √(I_a² + I_b²) = 268.2 mA.

- 17.5 VAC: VA ≤ 17.5 × 0.2682 = **4.69 VA**
- 24.0 VAC: VA ≤ 24.0 × 0.2682 = **6.44 VA**
- 33.0 VAC: VA ≤ 33.0 × 0.2682 = **8.85 VA**

**First-second bound 8.85 VA ≤ 16.5 (margin +7.65 VA; to 17: +8.15; to the normal 16: +7.15).** Holds for every window starting in the first second, whatever the load, enable timing or logic state after the closure. A 2× error in the post-closure term gives 12.50 VA; the current-limit bound alone (EN hold failed) gives 14.64 VA for windows that end before the closure.

### I2. Dropouts shorter than the bypass release (U151 holds Q150 on)

Release time after the last crest: decay 24.6 ms (section U) + gate turn-off 2.0 ms = **t_rst ≤ 26.6 ms**. Bulk sag at the largest billed bulk load 4.46 W (G burst / η), C min 264 µF, from V′ = 45.67 V: v_lo ≥ 34.43 V.

- Recharge term (comparison: the dropout trajectory stays below the no-dropout one; the excess current is ≤ e/R and its i²R integral ≤ ½ C_max e₀²): ½ × 396 µF × (11.23 V)² / R_min 8.29 Ω → I_rms,rec ≤ 0.1228 A over 200 ms.
- Same-load no-dropout trajectory (≥ 1.2 s after power-up, so from-1 s territory): ≤ 5.1 VA → 0.1545 A.
- Minkowski: I_rms ≤ 0.2773 A → **≤ 9.15 VA** at 33 VAC (limit 17; margin +7.85 VA). Assumption stated in the plan: the excess-current term is bounded with the load-feedback term dropped (constant-power load draws more at the lower bulk); the margin to 16.5 is +7.35 VA, so a 2x error in the recharge term still passes (13.20 VA).

## L. Limiter simulations (sampled; cross-checks, the first-second claim is the section I bound)

Cold start (bulk 0 V) at every supply and the 4 C / R_S corners; U150 at I_OL min 302 mA and max 423 mA (R_ON 0.25 Ω), bypass closing at T_bp min 0.193 s and max 0.354 s; buck held off until the closure, then the state's loads. At 17.5 VAC the fuse is at its bound. "No lim" is the rev 10b topology (no limiter, loads from t = 0). Windows to 2.6 s.

| Scenario | Limit | VA from 1 s, rev 11 (worst) | same, no limiter | Δ | Margin (rev 11) | First-second sampled max: rev 11 / no limiter | Precharge to 98 % (max) | Bus min from 1 s at 17.5 VAC (rev 11 / no lim) |
|---|---|---|---|---|---|---|---|---|
| E2 | 3.25 | 3.0204 | 3.0204 | -0.0 mVA | +229.6 mVA | 6.19 / 14.48 | 150 ms | 14.64 / 14.64 V |
| B10 | 3.25 | 3.1351 | 3.1351 | -0.0 mVA | +114.9 mVA | 6.19 / 14.51 | 150 ms | 14.48 / 14.48 V |
| D | 3.25 | 3.1771 | 3.1771 | -0.0 mVA | +72.9 mVA | 6.19 / 14.51 | 150 ms | 14.48 / 14.48 V |
| G | 5.1 | 9.1408 | 9.3928 | -252.0 mVA | -4040.8 mVA | 9.14 / 15.65 | 150 ms | 4.86 / 4.87 V |

Precharge (no load) reaches 98 % by 150 ms worst case vs T_bp min 193 ms: **margin +43 ms**.
Lowest terminal crest at 17.5 VAC (any scenario): 20.59 V.

Q150 R_DS(on) bound 24 mΩ (15 mΩ × 1.6 hot) is in the bypass path for every run after T_bp; section S reports the 17.5 VAC bus with and without it.

## U. Timers: U151 bypass delay and loss detect, U152 minimum off-time

t_D = C_CT × V_CT / I_CT + 25 µs, V_CT 1.17–1.29 V, I_CT 0.90–1.35 µA (TPS3890 SBVS339A 7.5).

| Timer | C_CT | C range used | t_D min | t_D max | Requirement |
|---|---|---|---|---|---|
| U151 bypass close (T_bp) | 2 × 470 nF C0G 5 % in series | 0.2228–0.2472 µF | **0.193 s** | 0.354 s | min > bulk precharge (section L); max ≤ 0.6 s (first light ≤ 2.0 s) |
| U152 min off after a trip | 2 × 470 nF C0G 5 % | 0.891–0.989 µF | **0.772 s** | 1.417 s | ≥ 0.3 s (DP OFF horizon) |

Crest detector: τ 13.30–14.84 ms; threshold at the PK node falling 8.83–9.14 V, rising ≤ 9.22 V (hysteresis 0.825 % max).

- Hold at 17.5 VAC: lowest terminal crest 20.59 V (section L) − BAV70 1.0 V, decay 8.33 ms at τ min → PK ≥ 10.47 V vs threshold max 9.14 V: **margin +1.32 V** (no release between crests).
- Loss at 33 VAC: decay from 46.37 V to 8.83 V at τ max = **24.6 ms**, + 2.0 ms turn-off.
- Terminal crest equivalent of the threshold: ≤ 10.22 V (≈ 7.2 VAC). Any sag below it for longer than t_rst re-inserts the limiter; PFB declares AC loss only below 8.37 V, so every contract return event re-inserts it.

## S. Low-line shed vs BT1 charging at 17.5 VAC (#9 store owner item 1)

Per unit (each C / R_S corner and burst phase at each line voltage, 17.5–21.0 VAC in 0.25 V steps, 4.0 Ω source, fuse at its bound, Q150 in path): cycling needs the charging valley < V_LL top and the paused valley > the re-arm.

| Line VAC | E2 valley charging (min) | E2 paused (max) | B10 charging (min) | B10 paused (max) | units that can cycle |
|---|---|---|---|---|---|
| 17.50 | 14.64 | 16.60 | 14.48 | 16.44 | 0 / 16 |
| 17.75 | 15.12 | 17.03 | 14.97 | 16.88 | 2 / 16 |
| 18.00 | 15.59 | 17.47 | 15.44 | 17.31 | 6 / 16 |
| 18.25 | 16.06 | 17.89 | 15.91 | 17.74 | 4 / 16 |
| 18.50 | 16.52 | 18.32 | 16.38 | 18.17 | 6 / 16 |
| 18.75 | 16.98 | 18.74 | 16.84 | 18.59 | 0 / 16 |
| 19.00 | 17.43 | 19.16 | 17.29 | 19.02 | 0 / 16 |
| 19.25 | 17.88 | 19.58 | 17.74 | 19.43 | 0 / 16 |
| 19.50 | 18.32 | 20.00 | 18.19 | 19.85 | 0 / 16 |
| 19.75 | 18.76 | 20.41 | 18.63 | 20.27 | 0 / 16 |
| 20.00 | 19.20 | 20.82 | 19.07 | 20.68 | 0 / 16 |
| 20.25 | 19.63 | 21.23 | 19.50 | 21.09 | 0 / 16 |
| 20.50 | 20.06 | 21.64 | 19.94 | 21.50 | 0 / 16 |
| 20.75 | 20.49 | 22.04 | 20.37 | 21.90 | 0 / 16 |
| 21.00 | 20.92 | 22.45 | 20.79 | 22.31 | 0 / 16 |

Largest charging-induced valley drop ΔV_chg = 0.86 V vs the band hysteresis 0.28 V (re-arm − band top). **Cycling possible: yes, 17.75–18.50 VAC** without a rule. FW-LL-CHG (plan §2.10) holds CHG_INH after a low-line SHED until the bus valley has been > V_REARM + ΔV_chg + 0.25 V = 18.01 V for 10 s, with a 60 s minimum dwell.

At exactly 17.5 VAC:

Bus valley minimum (17.5 VAC, 4.0 Ω, fuse at its bound, 4 C / R_S corners, 4 burst phases). V_LL band 16.33–16.62 V (contract), DU8 re-arm > 16.9 V for 100 ms.

| State | BT1 charging (0.176 W) | BT1 paused | Q150 in path (charging / paused) |
|---|---|---|---|
| E2 | 14.64 V | 15.50 V | 14.64 / 15.49 V |
| B10 | 14.49 V | 15.35 V | 14.48 / 15.34 V |

E2 charging valley 14.64 V vs band top 16.62 V; paused 15.49 V vs re-arm 16.9 V: **no cycling at 17.5 VAC** (the SHED persists with BT1 paused). The cycling window, if any, is higher in the band (table above).

## E. Boot state E2 (BT1 charging at reset, radar off) and the ≥ 50 mVA sweep

| State | Worst terminal VA from 1 s | Limit | Margin |
|---|---|---|---|
| E | 2.6616 | 3.25 | +588.4 mVA |
| E2 (BT1 charging, radar off: RADAR_ARM held by U115 at boot) | 3.0223 | 3.25 | +227.7 mVA |

## G. WIN ceiling step network at the rev 11 ceiling

R_C 8.06 k (E96, 1 %, 100 ppm/K), Q98 bound 1.0 Ω (DMG1012T-7 at V_GS 1.8 V [verify]), U92 divider Thevenin 703 Ω: step 101.1 / 102.7 / 104.4 mW (min / nom / max) from P_CAP 1.28 W; required ≥ 100 mW. Ceiling onset billed 2.0 ms after the enable (U92 settle; WIN through LVC1G17).

## C. Cost and parts delta (frozen estimator, live bom-v0.csv)

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints | added parts |
|---|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 | 26 |
| rev 10b | +67.66 | +33.83 | +19.15 | +12.33 | 90 → 101 | 170 | 29 |
| **rev 11** | +118.24 | +59.12 | +33.69 | +21.29 | 90 → 109 | 246 | 40 |

| Rev 11 vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +55.55 | +27.77 | +21.09 | +14.34 |
| rev 10b | +50.58 | +25.29 | +14.54 | +8.96 |

| Line | Ref | MPN | Block | p10 | p100 | src |
|---|---|---|---|---|---|---|
| R9-3 | C99,C102,C103,C104,C105 | GRM31C5C1E474JE01L | WIN timing C; U152 C_CT 2 x 470 nF; U151 C_CT 2 x 470 nF in series (C0G 5 %) | 0.925 | 0.43 | newark |
| R11-1 | U150 | TPS26600PWPR | IR inrush limiter eFuse, active current limit 0.36 A, auto-retry (LCSC C544399 8,161) | 1.2636 | 0.9539 | jlc |
| R11-2 | Q150 | SUD50P06-15-GE3 | IR bypass P-FET -60 V 15 mOhm (LCSC C141584 3,159) | 2.943 | 2.3593 | jlc |
| R11-3 | Q151,Q152 | BSS123-7-F | Q151 IR bypass gate driver 100 V; Q152 turns U150 off once BP_OK = 1 (LCSC Diodes stock 0: thin [verify]; alt 2N7002) | 0.0697 | 0.0684 | jlc |
| R11-4 | Z150 | BZX84C12-7-F | Q150 V_GS clamp 12 V (LCSC 233) | 0.2803 | 0.2221 | jlc |
| R11-5 | Z151 | BZX84C5V1-7-F | U151 V_DD rail 5.1 V from the bulk (LCSC 5,366) | 0.1476 | 0.1179 | jlc |
| R11-6 | D25 | BAV70,215 | U151 crest detector diode-OR (100 V; LCSC 645,497) | 0.0105 | 0.0105 | jlc |
| R11-7 | U151,U152 | TPS389001DSER | U151 bypass delay / AC crest supervisor; U152 min-off one-shot (LCSC 115 thin [verify]) | 2.6512 | 2.2175 | jlc |
| R11-9 | Q98 | DMG1012T-7 | WIN ceiling switch (R_DS at V_GS 1.8 V; replaces BSS138; LCSC 41,501) | 0.0731 | 0.0586 | jlc |
| R11-10 | MISC37 | C_PK 47 nF C0G 100 V 1206 [est], R_PK 261 k / 38.3 k 0.1 %, R_ILIM 33.2 k 1 %, UVLO/OVP dividers (4 x 1 %), C_IN 0.1 uF 100 V, dVdT open, Q150 G-S 100 k, Q151 47 k drain, 47 k + 1 uF V_DD rail, 2 x 100 k RESET pull-ups, 10 k U90 EN series, 2 x 100 nF decap, Q152 gate 100 k + 100 nF (U150 off ~10 ms after BP_OK) | rev 11 passives | 0.21 | 0.13 | est |

Removed vs rev 10b: U143 (TLV1821), U144 + U146 (2 × LVC1G08), C101, R103/R104, D24, MISC36. Logic added to existing lines: {'SN74LVC1G74DCUR': 3, 'SN74LVC1G08DBVR': 3, 'SN74LVC1G11DBVR': 1, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 2, 'REF3125AIDBZR': 1}. Stock/price: JLC/LCSC public library, hardware/bom/evidence/jlc-r11b.json (reference price, not a purchase path; franchised stock not verified this round).

## Keys

- R11-IR-BOUND: 8.85
- R11-IR-CURBOUND: 14.64
- R11-IR-IOLMAX: 422.6
- R11-SD-BOUND: 9.15
- R11-TRST: 26.6
- R11-L-E2: 3.0204
- R11-L-E2-F1: 6.19
- R11-L-E2-tch: 150
- R11-L-B10: 3.1351
- R11-L-B10-F1: 6.19
- R11-L-B10-tch: 150
- R11-L-D: 3.1771
- R11-L-D-F1: 6.19
- R11-L-D-tch: 150
- R11-L-G: 9.1408
- R11-L-G-F1: 9.14
- R11-L-G-tch: 150
- R11-PRECH: 150
- R11-TBP: 0.193–0.354
- R11-TOFF: 0.772–1.417
- R11-PK-HOLD: +1.32
- R11-S-DMAX: 0.86
- R11-S-CYC: 17.75–18.50
- R11-S-EXIT: 18.01
- R11-S-E2: 14.64/15.49
- R11-S-B10: 14.48/15.34
- R11-E-E: 2.6616
- R11-E-E2: 3.0223
- R11-RC: 8.06
- R11-STEP: 101.1/104.4
- R11-COST-VS-R8: +55.55 / +27.77 / +21.09 / +14.34
- R11-COST-VS-R10B: +50.58 / +25.29 / +14.54 / +8.96

_job 01-calc: 37 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| p: **retry enable: ceiling −100 mW, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s** | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| o: retry enable, ceiling −20 mW (rev 9 step, reference) | 794 ms | 3.19412 | +55.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| q: retry enable, no ceiling (WIN hold) | 794 ms | 3.22919 | +20.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| a: reference: no ceiling, no hold | 794 ms | 3.22919 | +20.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| k: retry enable, W = 100 ms (UX floor) | 100 ms | 3.19802 | +52.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-p: 3.17151
- R10-D-o: 3.19412
- R10-D-q: 3.22919
- R10-D-a: 3.22919
- R10-D-k: 3.19802

_job 03-D-ref: 862 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 27370 runs at (33.0, 0.5, 0.8, 0.95), stage B 1512 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| h: **boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms** | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| l: boot / DU8, island POR at t_en + 3.0 s | 794 ms | 3.17093 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |
| m: boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| g: sensitivity: island POR at t_en + 0.10 s | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ 0 ms |
| n: S3 broken: island POR at the enable (b = 0) | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| i: boot / DU8, island POR at t_en + 1.5 s | 794 ms | 3.17077 | +79.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 4.0 ms, τ 132.0 ms, ψ -1 ms |
| j: boot / DU8, island POR at t_en + 2.0 s | 794 ms | 3.17081 | +79.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |

## Keys

- R10-D-h: 3.17069
- R10-D-l: 3.17093
- R10-D-m: 3.17069
- R10-D-g: 3.17151
- R10-D-n: 3.17151
- R10-D-i: 3.17077
- R10-D-j: 3.17081

_job 04-D-por: 2140 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| A: rev 11 gap 0.2 ms, island ON, W 0 ms, inrush 0.2 ms | 0 ms | 3.17452 | +75.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -8 ms |
| B: rev 11 gap 0.5 ms, island ON, W 347 ms, inrush 0.5 ms | 347 ms | 3.17487 | +75.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 168.0 ms, ψ -30 ms |
| C: rev 11 gap 1 ms, island ON, W 656 ms, inrush 1 ms | 656 ms | 3.18334 | +66.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| D: rev 11 gap 3 ms, island ON, W 792 ms, inrush 3 ms | 792 ms | 3.22289 | +27.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| E: rev 11 gap 10 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22011 | +29.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-A: 3.17452
- R10-D-B: 3.17487
- R10-D-C: 3.18334
- R10-D-D: 3.22289
- R10-D-E: 3.22011

_job 05-D-on-a: 792 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| F: rev 11 gap 30 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.21314 | +36.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| G: rev 11 gap 60 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.20321 | +46.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| I: rev 11 gap 100 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.19000 | +60.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| M: rev 11 gap 200 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| z: RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off) | 0 ms | 3.18073 | +69.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |

## Keys

- R10-D-F: 3.21314
- R10-D-G: 3.20321
- R10-D-I: 3.19000
- R10-D-M: 3.17151
- R10-D-z: 3.18073

_job 06-D-on-b: 1125 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| J: rev 11 gap 0.2 ms, island off, W 0 ms, inrush 0.2 ms | 0 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| K: rev 11 gap 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| L: rev 11 gap 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| N: rev 11 gap 3 ms, island off, W 792 ms, inrush 3 ms | 792 ms | 3.19088 | +59.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| O: rev 11 gap 10 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18872 | +61.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |

## Keys

- R10-D-J: 3.17069
- R10-D-K: 3.17069
- R10-D-L: 3.17069
- R10-D-N: 3.19088
- R10-D-O: 3.18872

_job 07-D-off-a: 1723 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| P: rev 11 gap 30 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18167 | +68.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |
| Q: rev 11 gap 60 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17164 | +78.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |
| R: rev 11 gap 100 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| S: rev 11 gap 200 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |

## Keys

- R10-D-P: 3.18167
- R10-D-Q: 3.17164
- R10-D-R: 3.17069
- R10-D-S: 3.17069

_job 08-D-off-b: 868 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: B.

DP at τ = 29.761 ms (R10TAUIDX 0), I_th max 598.54 mA (rev 10 T2 max + 1.71 mA rev 11 envelope widening, plan §2.1), grazing action included.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 598.5 mA, τ = τ max 29.761 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.9474 | PRE v 3.0 y 0 mA (19 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.9474 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.9598 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.9778 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.9882 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.9971 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.9999 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 5.0010 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.9910 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.9474 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.9474 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.9571 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.9570 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.9719 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.9897 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0000 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0049 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0130 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 5.0097 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.9977 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.9571 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.9571 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.9499 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.9495 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.9701 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.9857 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.9954 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.9973 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 5.0060 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.9982 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.9893 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.9495 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.9495 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.9414 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.9411 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.9665 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.9790 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.9905 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.9904 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.9954 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.9884 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.9778 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.9411 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.9411 | PRE v 3.0 y 0 mA (15 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **5.0130 VA**.

## Keys

- R10-B-PHASE: 5.0130

_job 09-B-tmin-a: 674 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: B.

DP at τ = 29.761 ms (R10TAUIDX 0), I_th max 598.54 mA (rev 10 T2 max + 1.71 mA rev 11 envelope widening, plan §2.1), grazing action included.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 598.5 mA, τ = τ max 29.761 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.9327 | PRE v 3.0 y 0 mA (39 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.9328 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.9485 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.9619 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.9789 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.9844 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.9891 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.9877 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.9831 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.9327 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.9328 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.9568 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.9568 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.9577 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.9748 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.9911 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 5.0014 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 5.0034 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 5.0147 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 5.0064 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.9569 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.9569 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.9492 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.9493 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.9566 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.9721 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.9867 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.9969 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.9986 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 5.0044 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.9950 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.9493 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.9493 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.9405 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.9405 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.9528 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.9682 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.9790 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.9921 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.9915 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.9946 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.9857 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.9405 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.9406 | PRE v 3.0 y 0 mA (35 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **5.0147 VA**.

## Keys

- R10-B-PHASE: 5.0147

_job 10-B-tmin-b: 1527 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: B.

DP at τ = 30.641 ms (R10TAUIDX 2), I_th max 598.54 mA (rev 10 T2 max + 1.71 mA rev 11 envelope widening, plan §2.1), grazing action included.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 598.5 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.9591 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.9591 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.9714 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.9894 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.9997 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 5.0086 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 5.0113 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 5.0123 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 5.0030 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.9591 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.9591 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.9684 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.9684 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.9832 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 5.0010 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0113 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0163 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0243 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 5.0210 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 5.0104 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.9684 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.9684 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.9610 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.9606 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.9812 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.9967 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 5.0066 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 5.0085 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 5.0175 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 5.0102 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 5.0019 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.9606 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.9606 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.9529 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.9526 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.9779 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.9904 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 5.0020 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 5.0019 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 5.0069 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 5.0003 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.9904 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.9526 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.9526 | PRE v 3.0 y 0 mA (35 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **5.0243 VA**.

## Keys

- R10-B-PHASE: 5.0243

_job 11-B-tmax-a: 1534 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_

---

# H-VA-FAULT plan rev 11 numbers (va_rev11.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, ceiling step 100 mW, onset 2.0 ms, RILIM 66.5 k, I_OS max 448.7 mA. Sections: B.

DP at τ = 30.641 ms (R10TAUIDX 2), I_th max 598.54 mA (rev 10 T2 max + 1.71 mA rev 11 envelope widening, plan §2.1), grazing action included.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 598.5 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.9439 | PRE v 3.0 y 0 mA (39 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.9439 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.9596 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.9729 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.9898 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.9950 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.9997 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.9997 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.9957 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.9438 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.9439 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.9681 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.9682 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.9690 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.9861 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 5.0024 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 5.0127 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 5.0148 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 5.0259 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 5.0178 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.9683 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.9683 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.9603 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.9604 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.9676 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.9831 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.9977 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 5.0080 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 5.0099 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 5.0160 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 5.0070 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.9604 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.9604 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.9520 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.9520 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.9643 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.9797 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.9905 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 5.0035 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 5.0030 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 5.0059 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.9976 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.9520 | PRE v 3.0 y 0 mA (34 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.9521 | PRE v 3.0 y 0 mA (34 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **5.0259 VA**.

## Keys

- R10-B-PHASE: 5.0259

_job 12-B-tmax-b: 1515 s on 4 cores, commit c607108, run https://github.com/sslivins/thermostat/actions/runs/49457690430_
