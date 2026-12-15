# H-VA-FAULT rev 11a model output (va_rev11a.py)

Calculated, not measured. Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49469581867 (green) at commit fe6348a: jobs 01-calc (sections A P R F D2 G2 Q S2 C), 03-BL-a and 04-BL-b (section BL, burst phases 0–3 and 4–7; worst = max of both = 5.0363 VA). Generated 2026-12-14 (Pacific).

---

# H-VA-FAULT plan rev 11a numbers (va_rev11a.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k. Sections: A C D2 F G2 P Q R S2.

## S2. Doubled bypass resistance: from-1 s VA and the 17.5 VAC bus (sampled cross-check)

Precharged start, loads from t = 0, every supply × C / R_S corner × 2 burst phases; rev 11 single Q150 (24 mΩ) vs rev 11a Q150a + Q150b (60 mΩ).

| State | Limit | VA from 1 s rev 11 / **11a** | Margin 11a | Bus min at 17.5 VAC rev 11 / **11a** | vs V_RA fall max |
|---|---|---|---|---|---|
| E2 | 3.25 | 3.0204 / **3.0188** | +231.2 mVA | 14.64 / **14.62 V** | +0.79 V |
| B10 | 3.25 | 3.1351 / **3.1332** | +116.8 mVA | 14.48 / **14.47 V** | +0.64 V |
| D | 3.25 | 3.1771 / **3.1752** | +74.8 mVA | 14.48 / **14.47 V** | +0.64 V |
| G | 5.1 | 9.1407 / **9.1283** | -4028.3 mVA | 4.86 / **4.87 V** | -8.97 V |

G is the untripped I_OS-max reference (rework.py note: superseded; the 5.1 VA single fault is the DP / retry analysis); only its Δ between the two bypass resistances is read here.


Lowest terminal crest at 17.5 VAC: 20.74 V (section P hold uses it).

## A. U90 EN pin with the hold-off asserted (F1)

| Condition | EN pin (worst) | Threshold | Margin |
|---|---|---|---|
| U157 output low (V_SYS ≥ 1.65 V) | ≤ 0.10 V (V_OL at 100 µA; the EN load is ≤ 1 µA) | V_IL 0.66 V | **+0.56 V** |
| U152 RESET asserted → U157 input B | ≤ 0.25 V | LVC V_IL 0.7 V | +0.45 V |
| V_SYS < 1.65 V (U157 unpowered, I_off high-Z) | ≤ 0.10 V (EN leakage × 100 kΩ pull-down) | V_IL 0.66 V; also TPS2553 UVLO | +0.56 V |

## P. U151 crest detector with the new divider (F2b)

R_T 261 k / R_B 32.4 k 0.1 %, C_PK 68 nF C0G 5 % (GRM3195C2A683JA01D, 100 V).

| Quantity | Value | Requirement |
|---|---|---|
| SENSE max at 33 VAC (crest − BAV70 min 0.3 V) | **5.14 V** | ≤ 5.5 V (TPS389001 SENSE recommended) |
| PK threshold falling min / max, rising max | 10.24 / 10.59 / 10.68 V | — |
| τ min / max | 18.87 / 21.04 ms | — |
| Hold at 17.5 VAC (lowest terminal crest 20.74 V − 1.0 V, 8.33 ms at τ min) | PK ≥ 12.69 V, **margin +2.10 V** | > 0 |
| Loss detect at 33 VAC | t_loss 31.8 ms, t_rst 33.8 ms | — |
| Line current of the detector at 33 VAC (divider + C_PK dv/dt) | 1.42 mA | in I_UP |

## R. Precharge through R_PC: worst-case ODE, SD clear time, first light (F3, F7)

R_PC 2 × 22 Ω ±5.65 % (incl. TCR); path R = source + fuse (17.5 VAC) + R_S + R_PC. Lower-bound ODE: R max, C max 396 µF, bridge drop 1.0 V per diode, leak 2.0 mA. SD threshold across R_PC: V_EB 0.45–0.85 V × 4 → **1.76–3.47 V**; stretch 35–80 ms. T_bp (U151) 0.193–0.354 s.

| Line VAC | R path max | v_lb(T_bp min) | e_c = V′ − v_lb | SD last above V_SD min (slow corner) | SD_OK by (+ stretch max) | vs T_bp min |
|---|---|---|---|---|---|---|
| 17.5 | 64.3 Ω | 20.18 V | 3.57 V | 196 ms | 276 ms | -83 ms |
| 20.0 | 60.8 Ω | 23.58 V | 3.70 V | 213 ms | 293 ms | -100 ms |
| 24.0 | 60.8 Ω | 28.75 V | 4.19 V | 246 ms | 326 ms | -133 ms |
| 26.4 | 60.8 Ω | 31.86 V | 4.48 V | 271 ms | 351 ms | -158 ms |
| 30.0 | 60.8 Ω | 36.52 V | 4.91 V | 296 ms | 376 ms | -183 ms |
| 33.0 | 60.8 Ω | 40.40 V | 5.27 V | 321 ms | 401 ms | -208 ms |

Closure ≤ max(T_bp max, SD_OK) = 0.401 s.

| First light after AC return | Sum | UX ≤ 2.0 s |
|---|---|---|
| V_SYS held up by the store | closure 0.401 + SHED clear poll 0.020 + first U90_EN poll 0.020 + epoch 1.30 + BL_EN / frame 0.050 = **1.79 s** | pass |
| V_SYS restarted (store empty) | closure 0.401 + buck soft start 0.020 + U152 power-up t_D max 1.417 + 0.020 + 1.30 + 0.050 = **3.21 s** | FLAG to UX |

## F. First second: analytic bound and single-fault table (F3)

Line current = precharge phase (a) + post-closure phase (b), disjoint intervals in any 200 ms window, so ∫i² adds; I_UP (C_IN dv/dt, PFB, crest detector, Z152 rail) added at its peak (Minkowski).

- (a) Source never exceeds V′ = √2 V − 2 × 0.5 V, so ∫i²R ≤ ∫i (V′ − v_c) ≤ ½ C_max V′² + V′ I_LEAK × 0.6 s with R the smallest resistance of the precharge path.
- (b) After closure with error e_c (comparison with the same-load trajectory started full, Minkowski): excess recharge √(½ C_max e_c² / R_min / 0.2) (R_min = source + R_S × 0.95, Q150 0 Ω) + steady ≤ 5.1 VA / V (G single fault billed in every row) + load feedback (rms of P/v₁ − P/v₂ over 200 ms, slow-corner ODE, P_max 4.46 W = G burst / η billed continuous). Assumption stated in the plan: the excess line current of the trajectory that starts e_c low is bounded by its i²R energy ½ C e_c² (the trajectory stays below the full one).
- I_UP 8.65 mA (C_IN 0.22 µF: 3.87, PFB 1.45, PK 1.42, Z152 1.91).

| Single fault | e_c rule | worst e_c | I_a | I_b | of which feedback | **VA (worst line)** | vs 16.5 / 17 |
|---|---|---|---|---|---|---|---|
| Intact (closure = BP_OK ∧ PERM ∧ VRA_B; PERM needs SD_OK) | SD-gated | 6.37 V | 0.217 A | 0.224 A | 0.1 mA | **10.58** (33.0 VAC) | +5.92 / +6.42 |
| One R_PC shorted | SD-gated (one R_PC) | 7.86 V | 0.284 A | 0.241 A | 0.9 mA | **12.58** (33.0 VAC) | +3.92 / +4.42 |
| Q150a or Q150b shorted | other FET still switches | 6.37 V | 0.217 A | 0.224 A | 0.1 mA | **10.58** (33.0 VAC) | +5.92 / +6.42 |
| Q151 shorted, or U151 RESET stuck released / C_CT151 open or shorted | PERM ∧ VRA_B still SD-gated | 6.37 V | 0.217 A | 0.224 A | 0.1 mA | **10.58** (33.0 VAC) | +5.92 / +6.42 |
| Q157 shorted, or U156b stuck released | PERM still SD-gated | 6.37 V | 0.217 A | 0.224 A | 0.1 mA | **10.58** (33.0 VAC) | +5.92 / +6.42 |
| Q156 shorted, or PERM stuck set, or SD stuck low (SD_OK = 1) | closure at T_bp min, e_c from the ODE | 5.27 V | 0.217 A | 0.212 A | 0.0 mA | **10.29** (33.0 VAC) | +6.21 / +6.71 |
| U156a stuck released (PERM CLR̅ never asserted) | PERM still clocked only by SD_OK | 6.37 V | 0.217 A | 0.224 A | 0.1 mA | **10.58** (33.0 VAC) | +5.92 / +6.42 |
| D150, D151 or D152 open | buck still held by the other two | 6.37 V | 0.217 A | 0.224 A | 0.1 mA | **10.58** (33.0 VAC) | +5.92 / +6.42 |
| SD stuck high (SD_OK = 0), PERM stuck clear, U156a/b stuck asserted, Q151/Q156/Q157 open, R_PC open, Z150 short, Z151 or Z152 short, U151 RESET stuck low | — | — | — | — | — | precharge only (≤ phase a), then dark | fail-dark |
| BPF stuck set | — | — | — | — | — | buck held off (Q153): precharge only | fail-dark |
| BPF stuck clear / Q153 open | — | — | — | — | — | no VA effect (latent: a failed-open bypass is not latched) | latent |

**Worst single fault 12.58 VA ≤ 16.5 (margin +3.92 VA).** e_c (SD-gated) = V_SD max × R_path max (17.5 VAC, 4 Ω, fuse) / R_PC min + 2 (V_D max − V_D min) = 6.37 V (one R_PC: 7.86 V).

## D2. Dropouts shorter than t_rst (bypass held)

t_rst 33.8 ms; bulk at P_max 4.46 W, C_min: v_lo ≥ 30.70 V (above V_RA max 13.83 V, so U156 does not re-arm). Recharge ½ C_max (V′ − v_lo)² / R_min → 0.1635 A; same-load trajectory ≤ 5.1 VA → 0.1545 A; load feedback P/v_lo − P/V′ → 0.0476 A; I_UP 0.0086 A. **≤ 12.35 VA** (vs 16.5: +4.15).

## G2. Sag recovery with the bulk re-arm (F8)

V_RA falling 13.37–13.83 V, rising ≤ 14.11 V (U156a / U156b, separate nodes). Latency to buck off 50 µs → extra droop 63 mV at P_max.

Any sag (any depth, any duration) ends in one of two states when the line returns to 33 VAC:

1. Bulk ≥ V_RA (no re-arm): bypass still closed, error e₀ ≤ V′ − V_RA min + droop = 32.36 V.
2. Bulk < V_RA, or the crest was lost > t_rst: re-armed (bypass open, buck off); recovery is the precharge phase (a) then an SD-gated closure (b), as the first second.

| Case | Terms | Bound | vs 16.5 |
|---|---|---|---|
| 1. No re-arm needed (bulk ≥ V_RA) | recharge √(½ C_max e₀² / R_min / 0.2) = 0.3537 A + steady (SHED set below V_LL; a stuck U78 gives the normal ≤ 3.25 VA) 0.0985 A + load feedback 0.0127 A + I_UP 0.0086 A | **15.62 VA** | +0.88 |
| 2. Re-armed | as section F intact | **10.58 VA** | +5.92 |
| Single fault in the re-arm (PERM stuck set, U156a dead, Q156 short) | U156b / Q157 still opens the bypass and D152 stops the buck: case 1 bound applies; re-closure by VRA_B at ≥ V_RA rise (e ≤ 31.56 V < e₀), or BPF latches dark if R_PC current persists ≥ 10 ms with BP_CMD high (VA-safe, reported) | ≤ 15.62 VA | +0.88 |
| Single fault on the other path (U156b, Q157, D154) | U156a clears PERM: case 2 | as case 2 | — |

Re-engagement: after a re-arm PERM sets again only on VRA_DLY ∧ SD_OK, i.e. bulk back above V_RA and R_PC current low; the bypass then closes with BP_OK still high (crest present). PERM CLR̅ is a wired-AND of U156a, VRA_B (D154) and BP_OK (D155), so either re-arm path or a crest loss > t_rst clears PERM and BP_CMD (no false BPF on a sag between the two U156 thresholds). Double faults (both U156 paths) fall back to the crest-only release (t_rst) and are outside the bound.

## Q. Driver chain and Q150 gate (F9 / ruling)

| Item | Value | Limit / requirement | Margin |
|---|---|---|---|
| 2N7002 V_GS (gate from the Z151 / Z152 rail ≥ 4.8 V; BP_OK V_OL ≤ 0.25 V off) | ≥ 4.7 V on, ≤ 0.25 V off | V_GS(th) 1.0–2.5 V (Nexperia 2N7002,215) | +2.2 V / +0.75 V |
| 2N7002 V_DS (open chain, gate-node clamp is Z150) | ≤ 46.7 V (33 VAC crest) | 60 V | +13.3 V (flag: no surge margin beyond the line TVS) |
| Chain current per Q150 gate (47 k) at the 33 VAC crest | 0.74 mA ×2 | 2N7002 I_D 300 mA | — |
| Chain drop (3 × R_DS(on) ≤ 5.3 Ω at V_GS 4.5 V [verify]) | 23 mV | — | — |
| Q150 V_GS at the lowest bus that keeps the bypass (V_RA min 13.37 V) | 9.1 V | SUD50P06-15 spec at 4.5 and 10 V; R_DS(on) billed ×1.25 → path R_BP | 60 mΩ |
| Q150 V_GS at 33 VAC | clamped 12 V (Z150, Z150b) | ±20 V | +8 V |

## C. Cost and parts delta (frozen estimator, live bom-v0.csv)

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints | added parts |
|---|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 | 26 |
| rev 10b | +67.66 | +33.83 | +19.15 | +12.33 | 90 → 101 | 170 | 29 |
| rev 11 | +118.24 | +59.12 | +33.69 | +21.29 | 90 → 109 | 246 | 40 |
| **rev 11a** | +154.21 | +77.11 | +43.71 | +27.79 | 90 → 115 | 337 | 64 |

| Rev 11a vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +91.52 | +45.76 | +31.11 | +20.85 |
| rev 10b | +86.55 | +43.28 | +24.56 | +15.46 |
| rev 11 | +35.98 | +17.99 | +10.02 | +6.50 |

| Line | Ref | MPN | Block | p10 | p100 | src |
|---|---|---|---|---|---|---|
| R11-2 | Q150A,Q150B | SUD50P06-15-GE3 | IR bypass P-FETs in series, -60 V 15 mOhm (LCSC C141584 3,159) | 2.943 | 2.3593 | jlc |
| R11-3 | Q151,Q153,Q156,Q157 | 2N7002,215 | bypass driver chain BP_OK / PERM / VRA_B in series; Q153 BPF holds buck EN (LCSC C65189 920,887; replaces BSS123, Q152 removed) | 0.0155 | 0.0155 | jlc |
| R11-4 | Z150,Z150B | BZX84C12-7-F | Q150a / Q150b V_GS clamps 12 V (LCSC 233, thin) | 0.2803 | 0.2221 | jlc |
| R11-5 | Z151,Z152 | BZX84C5V1-7-F | U151 V_DD rail (bulk); Z152 PERM/BPF logic rail from the AC terminals (LCSC C124209 5,341) | 0.1476 | 0.1179 | jlc |
| R11-6 | D25,D26 | BAV70,215 | crest detector diode-OR; Z152 rail diode-OR (LCSC C2501 645,447) | 0.0105 | 0.0105 | jlc |
| R11-7 | U151,U152 | TPS389001DSER | U151 bypass delay / AC crest supervisor; U152 min-off one-shot (LCSC 115 thin [verify]) | 2.6512 | 2.2175 | jlc |
| R11-9 | Q98 | DMG1012T-7 | WIN ceiling switch (R_DS at V_GS 1.8 V; replaces BSS138; LCSC 41,501) | 0.0731 | 0.0586 | jlc |
| R11-10 | MISC37 | R_PK 261 k / 32.4 k 0.1 %, C_IN 0.22 uF 100 V, Q150a/b G-S 2 x 100 k + gate 2 x 47 k, U151 V_DD 47 k + 1 uF, Z152 22 k + 4.7 uF 10 V, 4 x 100 k pull-ups (RESET151, RESET152, VRA_A, VRA_B), U156 dividers 2 x (1 M / 30.9 k 0.1 %), Q154 10 k / 30 k 1 %, stretch 100 nF + 470 k, VRA_DLY and BP_DLY RC (2 x 10 k + 2 x 100 nF / 1 uF), PERM CLR wired-AND 2 x 10 k (D154 / D155), MR152 stretch 100 k + 100 pF, U90 EN 100 k pull-down, U159 input 1 k, 6 x 100 nF decap | rev 11a passives | 0.35 | 0.22 | est |
| R11A-1 | R150,R151 | 25121WF220JT4E | R_PC precharge 2 x 22 ohm 5 % 2512 1 W (LCSC C118189 47,206; pulse rating [verify]) | 0.0328 | 0.0263 | jlc |
| R11A-2 | Q154 | MMBT3906LT1G | R_PC current sensor (SD) PNP (LCSC C53444 388,379) | 0.0175 | 0.0175 | jlc |
| R11A-3 | U161 | SN74LVC74APWR | PERM and BPF latches on the Z152 rail (LCSC C350561 2,227) | 0.3066 | 0.2299 | jlc |
| R11A-4 | U162 | SN74LVC2G08DCUR | PERM clock = VRA_DLY AND SD_OK; BP_CMD = BP_OK AND PERM (LCSC C91875 6,260) | 0.4088 | 0.3191 | jlc |
| R11A-5 | U159,U164 | 74LVC2G14GW,125 | U159 BR_RDY Schmitt (2 inverters on U90 OUT); U164 SD_OK / SD_HI (LCSC C6085 23,404) | 0.1241 | 0.0976 | jlc |
| R11A-6 | D151,D152,D153,D154,D155 | BAT54,215 | D151 PERM / D152 VRA_B hold LMR38020 EN; D153 MR152 stretcher; D154 / D155 PERM CLR wired-AND from VRA_B / BP_OK (LCSC C85084 18,689) | 0.0177 | 0.0177 | jlc |
| R11A-7 | C150 | GRM3195C2A683JA01D | C_PK 68 nF C0G 5 % 100 V (LCSC C20879544 5,549) | 0.3653 | 0.2821 | jlc |

Added to existing lines: {'SN74LVC1G74DCUR': 4, 'SN74LVC1G08DBVR': 6, 'SN74LVC1G11DBVR': 1, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 2, 'REF3125AIDBZR': 1, 'TPS3808G01DBVR': 2}. Stock / price: LCSC public library, hardware/bom/evidence/jlc-r11a.json and jlc-r11a2.json (2026-12-14 PST; reference price, not a purchase path).

## Keys

- R11A-S2-E2: 3.0188
- R11A-S2-BUS-E2: 14.62
- R11A-S2-B10: 3.1332
- R11A-S2-BUS-B10: 14.47
- R11A-S2-D: 3.1752
- R11A-S2-BUS-D: 14.47
- R11A-S2-G: 9.1283
- R11A-S2-BUS-G: 4.87
- R11A-VTPK175: 20.74
- R11A-EN-MARGIN: +0.56
- R11A-SENSE-MAX: 5.14
- R11A-PK-HOLD: +2.10
- R11A-TRST: 33.8
- R11A-SD-CLEAR: 401
- R11A-EC-ODE: 5.27
- R11A-FL-HELD: 1.79
- R11A-FL-RAIL: 3.21
- R11A-F1-INTACT: 10.58
- R11A-F1-WORST: 12.58
- R11A-EC-SD: 6.37
- R11A-DIP: 12.35
- R11A-SAG-NORA: 15.62
- R11A-SAG-RA: 10.58
- R11A-RBP: 60
- R11A-COST-VS-R8: +91.52 / +45.76 / +31.11 / +20.85
- R11A-COST-VS-R11: +35.98 / +17.99 / +10.02 / +6.50
- R11A-PARTS: 64 (rev 11 40)

_job 01-calc: 23 s on 4 cores, commit fe6348a, run https://github.com/sslivins/thermostat/actions/runs/49469581867_

---

# H-VA-FAULT plan rev 11a numbers (va_rev11a.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k. Sections: BL.

## BL. DP sensitivity: 100 µs set-chain latency (15 A/s × 100 µs = 1.5 mA on I_th)

I_th max 600.04 mA, τ 30.641 ms.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 600.0 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.9692 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.9692 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.9806 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.9988 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 5.0093 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 5.0184 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 5.0213 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 5.0224 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 5.0131 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.9691 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.9692 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.9787 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.9787 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.9926 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 5.0106 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0212 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0264 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0346 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 5.0314 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 5.0208 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.9787 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.9787 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.9708 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.9704 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.9902 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 5.0059 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 5.0161 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 5.0183 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 5.0275 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 5.0202 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 5.0119 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.9705 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.9704 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.9628 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.9625 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.9871 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.9998 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 5.0116 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 5.0117 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 5.0168 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 5.0102 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 5.0005 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.9625 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.9625 | PRE v 3.0 y 0 mA (35 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **5.0346 VA**.

## Keys

- R10-B-PHASE: 5.0346

_job 03-BL-a: 1532 s on 4 cores, commit fe6348a, run https://github.com/sslivins/thermostat/actions/runs/49469581867_

---

# H-VA-FAULT plan rev 11a numbers (va_rev11a.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k. Sections: BL.

## BL. DP sensitivity: 100 µs set-chain latency (15 A/s × 100 µs = 1.5 mA on I_th)

I_th max 600.04 mA, τ 30.641 ms.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 600.0 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.9539 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.9540 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.9687 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.9822 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.9993 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 5.0047 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 5.0095 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 5.0098 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 5.0059 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.9539 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.9540 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.9784 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.9785 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.9786 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.9955 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 5.0120 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 5.0227 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 5.0250 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 5.0363 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 5.0283 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.9786 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.9786 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.9701 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.9702 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.9765 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.9922 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 5.0070 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 5.0176 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 5.0197 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 5.0259 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 5.0170 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.9702 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.9702 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.9619 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.9619 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.9733 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.9889 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.9999 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 5.0132 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 5.0128 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 5.0158 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 5.0076 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.9619 | PRE v 3.0 y 0 mA (21 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.9620 | PRE v 3.0 y 0 mA (21 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **5.0363 VA**.

## Keys

- R10-B-PHASE: 5.0363

_job 04-BL-b: 918 s on 4 cores, commit fe6348a, run https://github.com/sslivins/thermostat/actions/runs/49469581867_
