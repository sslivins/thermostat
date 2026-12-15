# va_rev10 output

**Calculated, not measured.** Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49439606051 (workflow power-models.yml, commit 037657d), 33 rev10 jobs (rev 10 rows 01–24, rev 10b rows 25–33; row 01 adds section R), artifacts r10-01 … r10-33 concatenated in order. Reproduce: see the rev10 matrix in .github/workflows/power-models.yml.

---

<!-- r10-01-calc.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: C E G R S T W.

## T. T2 trip window (rev 10 parts)

U118 INA190A3 (G 100, gain error ±0.3555%, V_OS RTI 37.1 µV = V_OS max (V_CM 12 V, 25 C) 15.00 + V_OS drift 0.08 uV/K x 65 K 5.20 + PSRR (V_S 3.2-3.45 V) 8.25 + CMRR (V_CM 3.0-3.6 V) 2.10 + REF/RVRR 6.60) → R_F 302 k ±0.2625% / C96 100 nF C0G ±1.195% (1 % + 30 ppm/K × 65 K) → U119 TLV1821 IN−; IN+ = **U142 REF3125 (dedicated to T2; same MPN as U8, which also sets the U92 throttle, U78 low line and the ADC)** × 93.1 k / (107 k + 93.1 k) = **1.1632 V**, 100 nF on the midpoint. Errors: R96 ±0.9875%, REF ±0.349%, divider ±0.2%, TLV1821 V_OS 4 mV + I_B·(R_F + R_div) 0.42 mV. All at the supply / temperature limits (25 ± 65 K, V_S 3.20–3.45 V). Divider = highest E96 0.1 % threshold with trip max ≤ 600 mA.

**τ = 29.761 / 30.200 / 30.641 ms** (min / nom / max).

| | trip min | nominal | trip max | max/min |
|---|---|---|---|---|
| rev 10 | **566.7 mA** | 581.6 mA | **596.8 mA** | 1.0532 |
| rev 9 (INA186, 5 % C96) | 568.1 mA | 595.3 mA | 623.0 mA | 1.0966 |

Normal filtered peaks at the exact τ min 29.761 ms (rev 9 used 28.66 ms: τ nominal 30.2 ms × 0.95 × 0.999 via va_simplify.tau_set, i.e. its 5 % C96; this run uses the rev 10 τ min directly). I_CAP = P_CAP / VMAX (throttle set-point maximum), loads at VBUCK min, I_OS max 459 mA inrush.

| Case | Peak (mA) | Headroom of trip min |
|---|---|---|
| N1 | 460.9 | +22.9% |
| N2 | 495.7 | +14.3% |
| N3 | 522.0 | +8.6% |
| N4 | 492.9 | +15.0% |
| N5 | 481.5 | +17.7% |
| S1 | 547.1 | +3.6% |
| S2 | 515.0 | +10.0% |
| N2–N5 separated inrush (swept, worst N3 d 12 ms) | 527.4 | +7.4% |

**Worst legal normal peak 527.4 mA; trip min 566.7 mA; headroom +7.4%** (rev 9 reported +7.8 % at 28.66 ms against trip min 568.1 mA).

## W. Retry clock (2-FF) and WIN

TPL5111 U137 (SNAS659B) timer mode, DONE = GND (free-running: DRV rises every t_IP, low for the last 50 ms; SNAS659B 7.3.1 with no DONE pulse the interval still ends at t_IP). R_EXT 16.9 k: **t_IP 29.12 / 30.55 / 32.00 s** (±4.02% + R_EXT).

2-FF synchroniser: U140 (D = GND) Q_B → 330 Ω + 22 pF → U124 D. Both share CLK (U139 output). On an edge Q_B changes ≥ t_pd min after CLK; the RC then delays the D fall to V_IH 2.0 V by ≥ 3.21 ns (RC min 6.83 ns, crossing at ln(3.20/2.0) RC), against U124 t_h 1.2 ns: hold met without crediting t_pd. So U124 samples the OLD Q_B on every edge: a set → first edge loads Q_B = 0 → second edge clears U124. Off time ≥ t_IP min.

**Guaranteed branch-off before any retry ≥ 29.12 s; RETRY_CLK period t_IP 29.12–32.00 s, so off-time ∈ [t_IP min, 2·t_IP max] = [29.12, 63.99] s.**

WIN (unchanged from rev 9): **796 / 947 / 1006 ms** (min after ≥ 10 ms off / cold nominal / max).

| Branch off before the enable | C99 start (V, max) | WIN min |
|---|---|---|
| 0.5 ms | 1.459 | 347 ms |
| 1 ms | 0.734 | 656 ms |
| 2 ms | 0.375 | 777 ms |
| 3 ms | 0.327 | 792 ms |
| 5 ms | 0.320 | 794 ms |
| 10 ms | 0.320 | 794 ms |
| 100 ms | 0.320 | 794 ms |
| 1000 ms | 0.320 | 794 ms |
| 29000 ms | 0.320 | 794 ms |

Enable paths (every one is a BRANCH_ON′ rise): OC retry (off ≥ t_IP min 29.12 s, island stays on); SHED clears (boot / DU8 / LL / SUP_OK: off ≥ 208 ms by FW-DU8-GAP or longer, island cleared by U117 CLR̅ = BRANCH_ON); RUN_ON_AC return (AC_OK ∧ PF_OK ∧ PFB_OK: no hardware minimum off; U117 is cleared by the same BRANCH_ON fall, so the island is off and needs a fresh RADAR_EN after the confirmation). Only the RUN_ON_AC path can give a short off; its W follows this table (≥ 792 ms after ≥ 3 ms off, 347 ms after 0.5 ms, → 0 below) and section D scores it with the island off (x, y) and with the U117 clear failed (z).

## R. Rev 10b: qualified-rise delay on RUN_ON_AC (lead ruling on F b2)

LINE_Q = RUN_ON_AC ∧ LL_OK (U144 SN74LVC1G08; LL_OK = the U78 TLV7011 low-line output before the SHED latch). C101 470 nF C0G (C99 MPN) charges from LINE_Q through R103 ∥ R104 = 1.00 M (2 × R101 MPN, 0.1 %); D24 BAT54 + R105 220 Ω discharge it into LINE_Q. U143 TLV1821 (open drain, pulled up to LINE_Q by 100 k): IN+ = C101, IN− = k·LINE_Q, k = 0.6350 (100 k / 174 k 0.1 %) → RUN_DLY. U146 SN74LVC1G08: **RUN_Q = RUN_ON_AC ∧ RUN_DLY** replaces RUN_ON_AC at U121. Ratiometric; C0G ±5.20% (5 % + 30 ppm/K × 65 K), R ±0.26%, comparator V_OS and I_B·R, residual ≤ 0.32 V (BAT54 floor).

**Delay 398 / 474 / 504 ms** (min after ≥ t_full off / nominal from 0 V / max from 0 V). Requirement ≥ 300 ms: margin +98 ms. UX limit 0.6 s: met (504 ms).

| LINE_Q low for | C101 start (V, max) | delay min |
|---|---|---|
| 0.05 ms | 2.297 | 0 ms |
| 0.1 ms | 1.568 | 145 ms |
| 0.2 ms | 0.818 | 313 ms |
| 0.5 ms | 0.352 | 393 ms |
| 1 ms | 0.320 | 398 ms |
| 2 ms | 0.320 | 398 ms |
| 3 ms | 0.320 | 398 ms |
| 5 ms | 0.320 | 398 ms |
| 10 ms | 0.320 | 398 ms |

**t_full = 0.186 ms**: LINE_Q low for ≥ t_full gives a delay ≥ 300 ms. Shorter lows give a shorter (possibly zero) delay; then the bulk cannot have fallen below V_LL min − drain over t_full + T_LL (0.1 ms [E]) at the maximum bulk draw 5.74 W from C_bulk min 264 µF: **floor 15.94 V**. Section F b3 bounds that case with no delay credit at all.

**First light after RUN_ON_AC returns ≤ 1.92 s** = LL_OK rise after RUN_ON_AC ≤ 50 ms [E: bulk recharge to V_LL max + hysteresis] + delay max 504 ms + confirmation 1.30 s (FW-BL-HOLD, OC_OK = 1 on every poll) + one poll 20 ms + one frame 50 ms (UX figure). UX bound 2.0 s: met (+76 ms).

**Loss path:** BRANCH_ON′ falls with RUN_ON_AC through U146 + U121: + ≤ 4 ns over rev 10 (rev 10: U121 only). RUN_ON_AC gains two LVC inputs (U144, U146: I_I ≤ ±5 µA each, ≤ 5 pF each [verify SCES217]). MODE, HOLD_TRIP, U94 EN, U115 MR, PFB / AC_OK / PF_OK and the hold-up path are not touched. RUN_DLY falls ≤ ~1 µs after LINE_Q (pull-up to LINE_Q), and C101 is below k·V_B within 0.19 ms for a full restart.

## G. WIN ceiling step network (F5)

Q98 BSS138 (gate = WIN through 100 k) connects R_C from the U92 set-point tap to GND. Tap = REF3125 × 1 k / (2.37 k + 1 k), Thevenin 703 Ω [E: U92 divider values to be fixed at schematic; the network scales with them]. R_C = largest E96 1 % with the minimum step ≥ 40 mW: **R_C 21.5 k**. Step = R_th / (R_th + R_C + R_DS) of P_CAP: **3.113% / 3.167% / 3.222% = 40.5 / 41.2 / 41.9 mW** (R ±1.65%, divider ±0.1%, R_DS(on) 0–10 Ω).

Onset: WIN rises with BRANCH_ON′ + comparator t_pd (TLV1821 ≤ 1 µs [verify]) + gate RC 100 k × C_iss ≤ 50 pF = 5 µs (×3 to V_GS(th) max 1.5 V at 3.2 V: ≤ 15 µs) + U92 loop settle [verify at P-OC10]. The step is in force before the U90 soft-start reaches the branch load (TPS2553 t_on, and the backlight is dark until the confirmation). Reset: WIN falls at C99 ≥ k·BRANCH_ON′ (W) or when BRANCH_ON′ falls (the pull-up is BRANCH_ON′), Q98 off, the set point returns to P_CAP.

Every enable path goes through BRANCH_ON′↑ (boot, DU8, AC return, retry), so every enable gets the window. No confirmation: firmware keeps BL_PWM = 0, the branch draws ≤ P_CAP − step during W and the panel load after; the line stays at the state-D numbers (section D, variant p) and later at the P_CAP baseline ≤ 3.25 VA. WIN stuck high: stays at the ceiling (−40 mW, safe, logged by the 1.3 s stuck-WIN timeout). WIN stuck low: variant q (no ceiling) plus no frame hold: reported in section D.

## E. Luminance and the 40 cd/m² rule

Min panel 4.25 cd/m² per mA. Line-only LED = I_CAP min × VBUCK min − rest.

| Set point | Rest | LED mA | cd/m² (min panel) | vs 300 |
|---|---|---|---|---|
| P_CAP 1.30 W | REST_AWAKE 679 mW | 62.7 | 267 | -33 |
| P_CAP 1.30 W | REST_MAX 855 mW | 41.2 | 175 | -125 |
| ceiling −20 mW (rev 9) | REST_AWAKE 679 mW | 60.4 | 257 | -43 |
| ceiling −20 mW (rev 9) | REST_MAX 855 mW | 39.0 | 166 | -134 |
| ceiling −40 mW | REST_AWAKE 679 mW | 58.2 | 247 | -53 |
| ceiling −40 mW | REST_MAX 855 mW | 36.7 | 156 | -144 |

DU1 degraded / DU8 relight level: **min(40 cd/m², night cap)** (UX nit; rev 9 said 45). Store load at 45 cd/m² 120.8 mW (DU8 basis 0.0986 J / 816 ms); at 40 cd/m² ≤ 107.4 mW (linear in luminance, conservative for an LED whose efficacy rises at low current).

## S. Store energy by mode (F7)

| Mode | Store load | Bound | Source |
|---|---|---|---|
| Branch enable above V_RES, backlight lit through WIN (DU8 already-lit path) | ceiling step ≤ 41.9 mW from the boost / η min 0.7 | 41.9 mW × WIN max 1.006 s / 0.7 = **60.2 mJ** (ΔV ≈ 0.95 mV on S5 60 F at 1.06 V) | G, W |
| DU8 relight at 40 cd/m² (≤ 107 mW store side, boost η 0.80 included), per shed, ≤ 816 ms | P_40 × 0.816 s | **87.6 mJ** (rev 9 0.0986 J at 45 cd/m²) | E |
| MCU hang with BL_EN stuck until TPS3430 WDO (1.84 s) cuts BL_EN_out | 0.2223 J (rev 9 DU6 term: P_LED45 × 1.84 s, explained) | also cut earlier by STORE_OK at V_RES | DU8 |
| Store below V_RES (STORE_OK = 0, U94 EN low) | 0 | **0** | U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK |
| Normal lit operation above V_RES | the throttle deficit, as before | unchanged | energy-buffer |

Reserve above the 1.02 V cutoff kept for DU6: 0.779 J (S5, energy-buffer); N_R = 1 relight per session. 0.2223 J = 120.8 mW × 1.84 s (WDO max) — the one-hang allowance. The S5 cutoff / hysteresis / read-back tolerance stack is in section 7 of the plan and is store-specific (#9).

Cutoff stack (S5 at EOL 37.8 F; every term store-specific):

| Term | Value |
|---|---|
| Requirement: 0.5 J above the 1.02 V cutoff (parts-selection (d)) | V ≥ **1.0329 V** |
| Rev 9 / DU6 held figure 0.779 J | V ≥ 1.0400 V |
| STORE_OK falling threshold (V_RES 1.06 V, ±1.0% ref + divider [E], V_OS 5 mV [verify]) | 1.0444 – 1.0756 V |
| Rising threshold (+20 mV hysteresis [E]) | ≤ 1.0958 V |
| Energy between the 1.02 V cutoff and the falling-threshold min | **0.952 J** (vs 0.5 J: +0.452 J; vs 0.779 J: +0.173 J) |
| Store drawn after crossing, before U94 EN falls (≤ 10 µs at ≤ 1 W) | 0.010 mJ |
| Firmware read-back (U123 poll ≤ 20 ms) | no energy term: U94 EN is gated by STORE_OK in hardware; the poll only selects the DU1 level |

So every backlight store debit (WIN step, DU8 relight, hang) happens with STORE_OK = 1 and ends in hardware at the falling threshold: the reserve below it is never drawn by the backlight. The 0.2223 J hang term is no longer a reserve credit; it bounds one hang's debit above V_RES.

## C. Cost and parts delta (frozen estimator, live bom-v0.csv)

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints | added parts |
|---|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 | 26 |
| rev 9 | +56.37 | +28.18 | +13.99 | +8.44 | 90 → 101 | 130 | 23 |
| rev 10 | +60.73 | +30.37 | +15.98 | +9.97 | 90 → 101 | 134 | 22 |
| **rev 10b** | +67.66 | +33.83 | +19.15 | +12.33 | 90 → 101 | 170 | 29 |

| Rev 10 vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | -1.95 | -0.98 | +3.38 | +3.02 |
| rev 9 | +4.36 | +2.18 | +1.99 | +1.53 |

| Rev 10b vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +4.97 | +2.48 | +6.54 | +5.39 |
| rev 10 | +6.92 | +3.46 | +3.17 | +2.36 |

| Line | Ref | MPN | Block | p10 | p100 | src |
|---|---|---|---|---|---|---|
| OC1 | R96 | WSLP1206R0200DEA | O2 shunt 20 mohm 0.5 % 75 ppm/K (VBUCK total) | 1.66 | 1.33 | mouser |
| OC2 | U118 | INA190A3IDCKR | O2 current-sense amplifier (gain 100, 0.3 % gain error) | 1.602 | 1.305 | digikey |
| OC3 | U119,U138,U143 | TLV1821DBVR | T2 trip comparator (TRIP_N, open drain) and WIN comparator (open drain, pulled up to BRANCH_ON'); rev 10b U143 RUN_DLY qualified-rise comparator | 0.968 | 0.777 | digikey |
| OC4 | Q98,Q99 | BSS138 | WIN ceiling step (U92 set-point tap); BL_PERMIT pull-down from BL_HOLD | 0.0713 | 0.0587 | jlc |
| OC5 | C96 | GCM31C5C1H104FA16L | O2 filter C_F 100 nF C0G 1 % (TME 69 / Future 2,000 reel, franchised stock thin) | 1.293 | 0.791 | tme |
| OC7 | R97,R98 | RT0603BRD07 (E96 0.1 %) | T2 reference divider from U142 REF3125 (dedicated), 2 x 0.1 % (values per section T) | 0.0389 | 0.0389 | jlc |
| R9-1 | U137 | TPL5111DDCR | retry clock: free-running DRV (DONE = GND), t_IP ~30 s -> U139 -> U140/U124 CLK | 0.874 | 0.696 | digikey |
| R9-2 | R100 | RT0603BRD0716K9L | TPL5111 R_EXT 16.9 k 0.1 % 25 ppm/K | 0.078 | 0.073 | mouser |
| R9-3 | C99,C101 | GRM31C5C1E474JE01L | WIN timing C; rev 10b RUN_DLY delay C (470 nF C0G 5 %) | 0.925 | 0.43 | newark |
| R9-4 | R101,R103,R104 | TNPW12062M00BEEA | WIN timing R; rev 10b RUN_DLY R (2 x 2.00 M in parallel = 1.00 M, 0.1 %) | 0.432 | 0.409 | mouser |
| R9-5 | D22,D24 | BAT54,215 | WIN timing C discharge; rev 10b RUN_DLY C discharge | 0.06 | 0.059 | arrow |
| R9-6 | MISC34 | R_F 302 k 0.1 %, WIN divider 100 k / 174 k 0.1 %, 1 k discharge, 100 k WIN pull-up, 10 k TRIP_N pull-up, 1 x 100 k companion FT series (WIN), R_C ceiling (U92 tap, 1 %), 330 R 1 % + 22 pF C0G (sync hold RC), 100 nF T2 divider midpoint, 5 x 100 nF decap | rev 10 passives | 0.11 | 0.07 | est |
| R10B-1 | MISC36 | RUN_DLY divider 100 k / 174 k 0.1 %, R105 220 R 1 %, 100 k RUN_DLY pull-up, 3 x 100 nF decap (U143, U144, U146) | rev 10b passives | 0.04 | 0.03 | est |

Rev 10b lines above. Logic added to existing BOM lines: rev 10 {'SN74LVC1G74DCUR': 3, 'SN74LVC1G08DBVR': 1, 'SN74LVC1G11DBVR': 1, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 1, 'REF3125AIDBZR': 1}; rev 10b {'SN74LVC1G74DCUR': 3, 'SN74LVC1G08DBVR': 3, 'SN74LVC1G11DBVR': 1, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 1, 'REF3125AIDBZR': 1}.

## Keys

- R10-T2-VTH: 1.1632
- R10-T2-DIV: 107k/93.1k
- R10-T2: 566.7/581.6/596.8
- R10-TAU: 29.761/30.200/30.641
- R10-NORM-PK: 527.4
- R10-HEADROOM: +7.4%
- R10-S2: 515.0
- R10-WOFF-0.5ms: 347
- R10-WOFF-1ms: 656
- R10-WOFF-2ms: 777
- R10-WOFF-3ms: 792
- R10-WOFF-5ms: 794
- R10-WOFF-10ms: 794
- R10-WOFF-100ms: 794
- R10-WOFF-1000ms: 794
- R10-WOFF-29000ms: 794
- R10-TIP: 29.12/30.55/32.00
- R10-WIN: 796/947/1006
- R10-SYNC-HOLD-NS: 3.21
- R10B-DLY-0.05ms: 0
- R10B-DLY-0.1ms: 145
- R10B-DLY-0.2ms: 313
- R10B-DLY-0.5ms: 393
- R10B-DLY-1ms: 398
- R10B-DLY-2ms: 398
- R10B-DLY-3ms: 398
- R10B-DLY-5ms: 398
- R10B-DLY-10ms: 398
- R10B-DLY: 398/474/504
- R10B-TFULL-ms: 0.186
- R10B-FLOOR-V: 15.94
- R10B-FIRSTLIGHT-s: 1.92
- R10-RC: 21.5k
- R10-STEP-mW: 40.5/41.2/41.9
- R10-E-P_CAP-REST_AWAKE: 267
- R10-E-P_CAP-REST_MAX: 175
- R10-E-ceiling−20-REST_AWAKE: 257
- R10-E-ceiling−20-REST_MAX: 166
- R10-E-ceiling−40-REST_AWAKE: 247
- R10-E-ceiling−40-REST_MAX: 156
- R10-P40-mW: 107.4
- R10-S-VNEED: 1.0329
- R10-S-VFALLMIN: 1.0444
- R10-S-RES-J: 0.952
- R10-S-WIN-mJ: 60.2
- R10-S-RELIGHT-mJ: 87.6
- R10B-COST: +67.66 / +33.83 / +19.15 / +12.33
- R10B-COST-VS-R8: +4.97 / +2.48 / +6.54 / +5.39
- R10B-COST-VS-R10: +6.92 / +3.46 / +3.17 / +2.36
- R10-COST: +60.73 / +30.37 / +15.98 / +9.97
- R10-COST-VS-R8: -1.95 / -0.98 / +3.38 / +3.02
- R10-COST-VS-R9: +4.36 / +2.18 / +1.99 / +1.53

_job 01-calc: 30 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-02-B-ph01.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.9497 | PRE v 3.0 y 0 mA (46 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.9497 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.9637 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.9814 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.9914 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.9998 | PRE v 3.0 y 0 mA (41 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 5.0018 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 5.0029 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.9931 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.9497 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.9497 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.9579 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.9579 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.9743 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.9917 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0016 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0057 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0133 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 5.0099 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.9988 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.9579 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.9579 | PRE v 3.0 y 0 mA (40 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **5.0133 VA**.

## Keys

- R10-B-PHASE: 5.0133

_job 02-B-ph01: 890 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-03-B-ph23.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.9517 | PRE v 3.0 y 0 mA (19 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.9514 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.9735 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.9885 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.9978 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.9988 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 5.0074 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 5.0001 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.9917 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.9514 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.9514 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.9442 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.9439 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.9707 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.9828 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.9937 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.9929 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.9977 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.9911 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.9812 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.9439 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.9439 | PRE v 3.0 y 0 mA (15 s) |

Worst phase: φ_AC 0.250π, burst 90 ms: **5.0074 VA**.

## Keys

- R10-B-PHASE: 5.0074

_job 03-B-ph23: 342 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-04-B-ph45.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.9343 | PRE v 3.0 y 0 mA (46 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.9343 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.9522 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.9651 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.9817 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.9866 | PRE v 3.0 y 0 mA (41 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.9912 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.9896 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.9854 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.9343 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.9343 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.9576 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.9577 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.9606 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.9772 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.9930 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 5.0029 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 5.0041 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 5.0148 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 5.0067 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.9578 | PRE v 3.0 y 0 mA (40 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.9577 | PRE v 3.0 y 0 mA (40 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **5.0148 VA**.

## Keys

- R10-B-PHASE: 5.0148

_job 04-B-ph45: 892 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-05-B-ph67.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.9510 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.9511 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.9601 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.9753 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.9894 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.9992 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 5.0001 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 5.0060 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.9970 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.9511 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.9511 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.9433 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.9433 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.9571 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.9723 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.9826 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.9950 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.9939 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.9968 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.9884 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.9433 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.9433 | PRE v 3.0 y 0 mA (30 s) |

Worst phase: φ_AC 0.750π, burst 95 ms: **5.0060 VA**.

## Keys

- R10-B-PHASE: 5.0060

_job 05-B-ph67: 662 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-06-B-corners.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase corners)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.9917 | PRE v 3.0 y 0 mA (36 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0016 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0057 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0133 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.9885 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.9978 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.9988 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 5.0074 | PRE v 3.0 y 0 mA (27 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **5.0133 VA**.

24 supply / wiring / C / R_S corners at φ_AC 0.125π, burst 90 ms:

| Corner | DP bound |
|---|---|
| 17.5 VAC, 4.0 Ω, C ×0.8, R_S ×0.95 | 4.9081 |
| 17.5 VAC, 4.0 Ω, C ×0.8, R_S ×1.05 | 4.9498 |
| 17.5 VAC, 4.0 Ω, C ×1.2, R_S ×0.95 | 4.7245 |
| 17.5 VAC, 4.0 Ω, C ×1.2, R_S ×1.05 | 4.7445 |
| 20.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 4.7833 |
| 20.0 VAC, 0.5 Ω, C ×0.8, R_S ×1.05 | 4.7462 |
| 20.0 VAC, 0.5 Ω, C ×1.2, R_S ×0.95 | 4.6606 |
| 20.0 VAC, 0.5 Ω, C ×1.2, R_S ×1.05 | 4.6319 |
| 24.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 4.7994 |
| 24.0 VAC, 0.5 Ω, C ×0.8, R_S ×1.05 | 4.7447 |
| 24.0 VAC, 0.5 Ω, C ×1.2, R_S ×0.95 | 4.6888 |
| 24.0 VAC, 0.5 Ω, C ×1.2, R_S ×1.05 | 4.6433 |
| 26.4 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 4.8390 |
| 26.4 VAC, 0.5 Ω, C ×0.8, R_S ×1.05 | 4.7828 |
| 26.4 VAC, 0.5 Ω, C ×1.2, R_S ×0.95 | 4.7456 |
| 26.4 VAC, 0.5 Ω, C ×1.2, R_S ×1.05 | 4.6828 |
| 30.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 4.9214 |
| 30.0 VAC, 0.5 Ω, C ×0.8, R_S ×1.05 | 4.8524 |
| 30.0 VAC, 0.5 Ω, C ×1.2, R_S ×0.95 | 4.8275 |
| 30.0 VAC, 0.5 Ω, C ×1.2, R_S ×1.05 | 4.7627 |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 5.0133 |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×1.05 | 4.9416 |
| 33.0 VAC, 0.5 Ω, C ×1.2, R_S ×0.95 | 4.9087 |
| 33.0 VAC, 0.5 Ω, C ×1.2, R_S ×1.05 | 4.8396 |

Worst corner 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95: **5.0133 VA**.

## Keys

- R10-B-PHASE: 5.0133
- R10-B-CORNERS: 5.0133

_job 06-B-corners: 853 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-07-B-refine.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase refine)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.9917 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0016 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0057 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0133 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.9885 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.9978 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.9988 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 5.0074 | PRE v 3.0 y 0 mA (28 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **5.0133 VA**.

Sandwich at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, φ_AC 0.125π, burst 90 ms:

| Grid | DP upper value | forward (achievable) | gap |
|---|---|---|---|
| N 100, dv 50 mV, dy 2 mA | 5.0133 | 5.0105 | 0.0028 |
| N 200, dv 50 mV, dy 2 mA | 4.9904 | – | – |
| N 100, dv 25 mV, dy 1 mA | 5.0124 | – | – |
| N 200, dv 25 mV, dy 1 mA | 4.9887 | – | – |

Sensitivity at the same point (DP bound):

| Case | DP bound |
|---|---|
| latch failed: no set (double fault, reported) | 6.8420 |
| I_th 0.62 A (rev 9 trip max, for reference) | 5.1907 |
| τ 40 ms (sensitivity) | 5.1348 |

## Keys

- R10-B-PHASE: 5.0133
- R10-B-REF-100-0.05-0.002: 5.0133
- R10-B-REF-200-0.05-0.002: 4.9904
- R10-B-REF-100-0.025-0.001: 5.0124
- R10-B-REF-200-0.025-0.001: 4.9887
- R10-B-SENS-latch failed: 6.8420
- R10-B-SENS-I_th 0.62 A : 5.1907
- R10-B-SENS-τ 40 ms (sen: 5.1348

_job 07-B-refine: 891 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-08-F-b0-C12.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b0 | ×1.2 | 0.000π | 40 | – | 4.860 |
| b0 | ×1.2 | 0.000π | 80 | – | 4.900 |
| b0 | ×1.2 | 0.000π | 120 | – | 4.860 |
| b0 | ×1.2 | 0.125π | 40 | – | 4.865 |
| b0 | ×1.2 | 0.125π | 80 | – | 4.907 |
| b0 | ×1.2 | 0.125π | 120 | – | 4.866 |
| b0 | ×1.2 | 0.250π | 40 | – | 4.875 |
| b0 | ×1.2 | 0.250π | 80 | – | 4.919 |
| b0 | ×1.2 | 0.250π | 120 | – | 4.875 |
| b0 | ×1.2 | 0.375π | 40 | – | 4.869 |
| b0 | ×1.2 | 0.375π | 80 | – | 4.915 |
| b0 | ×1.2 | 0.375π | 120 | – | 4.869 |
| b0 | ×1.2 | 0.500π | 40 | – | 4.850 |
| b0 | ×1.2 | 0.500π | 80 | – | 4.896 |
| b0 | ×1.2 | 0.500π | 120 | – | 4.850 |
| b0 | ×1.2 | 0.625π | 40 | – | 4.864 |
| b0 | ×1.2 | 0.625π | 80 | – | 4.901 |
| b0 | ×1.2 | 0.625π | 120 | – | 4.864 |
| b0 | ×1.2 | 0.750π | 40 | – | 4.874 |
| b0 | ×1.2 | 0.750π | 80 | – | 4.911 |
| b0 | ×1.2 | 0.750π | 120 | – | 4.874 |
| b0 | ×1.2 | 0.875π | 40 | – | 4.867 |
| b0 | ×1.2 | 0.875π | 80 | – | 4.905 |
| b0 | ×1.2 | 0.875π | 120 | – | 4.867 |

b0 worst **4.919 VA** (C ×1.2, φ_AC 0.2500π, burst 80.00 ms, o 0 ms).

## Keys

- R10-F-b0: 4.919

_job 08-F-b0-C12: 643 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-09-F-b0-C08.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b0 | ×0.8 | 0.000π | 40 | – | 4.950 |
| b0 | ×0.8 | 0.000π | 80 | – | 4.991 |
| b0 | ×0.8 | 0.000π | 120 | – | 4.950 |
| b0 | ×0.8 | 0.125π | 40 | – | 4.958 |
| b0 | ×0.8 | 0.125π | 80 | – | 5.002 |
| b0 | ×0.8 | 0.125π | 120 | – | 4.958 |
| b0 | ×0.8 | 0.250π | 40 | – | 4.951 |
| b0 | ×0.8 | 0.250π | 80 | – | 4.998 |
| b0 | ×0.8 | 0.250π | 120 | – | 4.951 |
| b0 | ×0.8 | 0.375π | 40 | – | 4.944 |
| b0 | ×0.8 | 0.375π | 80 | – | 4.994 |
| b0 | ×0.8 | 0.375π | 120 | – | 4.944 |
| b0 | ×0.8 | 0.500π | 40 | – | 4.934 |
| b0 | ×0.8 | 0.500π | 80 | – | 4.982 |
| b0 | ×0.8 | 0.500π | 120 | – | 4.935 |
| b0 | ×0.8 | 0.625π | 40 | – | 4.958 |
| b0 | ×0.8 | 0.625π | 80 | – | 4.993 |
| b0 | ×0.8 | 0.625π | 120 | – | 4.960 |
| b0 | ×0.8 | 0.750π | 40 | – | 4.951 |
| b0 | ×0.8 | 0.750π | 80 | – | 4.989 |
| b0 | ×0.8 | 0.750π | 120 | – | 4.953 |
| b0 | ×0.8 | 0.875π | 40 | – | 4.943 |
| b0 | ×0.8 | 0.875π | 80 | – | 4.983 |
| b0 | ×0.8 | 0.875π | 120 | – | 4.944 |

b0 worst **5.002 VA** (C ×0.8, φ_AC 0.1250π, burst 80.00 ms, o 0 ms).

## Keys

- R10-F-b0: 5.002

_job 09-F-b0-C08: 491 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-10-F-b1-C12.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b1 | ×1.2 | 0.000π | 40 | – | 4.858 |
| b1 | ×1.2 | 0.000π | 80 | – | 4.899 |
| b1 | ×1.2 | 0.000π | 120 | – | 4.858 |
| b1 | ×1.2 | 0.125π | 40 | – | 4.864 |
| b1 | ×1.2 | 0.125π | 80 | – | 4.906 |
| b1 | ×1.2 | 0.125π | 120 | – | 4.864 |
| b1 | ×1.2 | 0.250π | 40 | – | 4.873 |
| b1 | ×1.2 | 0.250π | 80 | – | 4.917 |
| b1 | ×1.2 | 0.250π | 120 | – | 4.873 |
| b1 | ×1.2 | 0.375π | 40 | – | 4.867 |
| b1 | ×1.2 | 0.375π | 80 | – | 4.913 |
| b1 | ×1.2 | 0.375π | 120 | – | 4.867 |
| b1 | ×1.2 | 0.500π | 40 | – | 4.848 |
| b1 | ×1.2 | 0.500π | 80 | – | 4.894 |
| b1 | ×1.2 | 0.500π | 120 | – | 4.848 |
| b1 | ×1.2 | 0.625π | 40 | – | 4.863 |
| b1 | ×1.2 | 0.625π | 80 | – | 4.900 |
| b1 | ×1.2 | 0.625π | 120 | – | 4.863 |
| b1 | ×1.2 | 0.750π | 40 | – | 4.873 |
| b1 | ×1.2 | 0.750π | 80 | – | 4.909 |
| b1 | ×1.2 | 0.750π | 120 | – | 4.873 |
| b1 | ×1.2 | 0.875π | 40 | – | 4.866 |
| b1 | ×1.2 | 0.875π | 80 | – | 4.903 |
| b1 | ×1.2 | 0.875π | 120 | – | 4.866 |

b1 worst **4.917 VA** (C ×1.2, φ_AC 0.2500π, burst 80.00 ms, o 0 ms).

## Keys

- R10-F-b1: 4.917

_job 10-F-b1-C12: 669 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-11-F-b1-C08.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b1 | ×0.8 | 0.000π | 40 | – | 4.949 |
| b1 | ×0.8 | 0.000π | 80 | – | 4.991 |
| b1 | ×0.8 | 0.000π | 120 | – | 4.950 |
| b1 | ×0.8 | 0.125π | 40 | – | 4.958 |
| b1 | ×0.8 | 0.125π | 80 | – | 5.001 |
| b1 | ×0.8 | 0.125π | 120 | – | 4.958 |
| b1 | ×0.8 | 0.250π | 40 | – | 4.951 |
| b1 | ×0.8 | 0.250π | 80 | – | 4.997 |
| b1 | ×0.8 | 0.250π | 120 | – | 4.951 |
| b1 | ×0.8 | 0.375π | 40 | – | 4.944 |
| b1 | ×0.8 | 0.375π | 80 | – | 4.993 |
| b1 | ×0.8 | 0.375π | 120 | – | 4.943 |
| b1 | ×0.8 | 0.500π | 40 | – | 4.934 |
| b1 | ×0.8 | 0.500π | 80 | – | 4.981 |
| b1 | ×0.8 | 0.500π | 120 | – | 4.934 |
| b1 | ×0.8 | 0.625π | 40 | – | 4.957 |
| b1 | ×0.8 | 0.625π | 80 | – | 4.993 |
| b1 | ×0.8 | 0.625π | 120 | – | 4.960 |
| b1 | ×0.8 | 0.750π | 40 | – | 4.951 |
| b1 | ×0.8 | 0.750π | 80 | – | 4.989 |
| b1 | ×0.8 | 0.750π | 120 | – | 4.952 |
| b1 | ×0.8 | 0.875π | 40 | – | 4.943 |
| b1 | ×0.8 | 0.875π | 80 | – | 4.982 |
| b1 | ×0.8 | 0.875π | 120 | – | 4.944 |

b1 worst **5.001 VA** (C ×0.8, φ_AC 0.1250π, burst 80.00 ms, o 0 ms).

## Keys

- R10-F-b1: 5.001

_job 11-F-b1-C08: 663 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-12-F-b2-C12a.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.0000π | 40.00 | 0 | 15.258 |
| b2 | ×1.2 | 0.0000π | 40.00 | 5 | 7.418 |
| b2 | ×1.2 | 0.0000π | 40.00 | 10 | 6.659 |
| b2 | ×1.2 | 0.0000π | 40.00 | 20 | 5.086 |
| b2 | ×1.2 | 0.0000π | 40.00 | 50 | 4.564 |
| b2 | ×1.2 | 0.0000π | 40.00 | 100 | 4.804 |
| b2 | ×1.2 | 0.0000π | 80.00 | 0 | 15.269 |
| b2 | ×1.2 | 0.0000π | 80.00 | 5 | 7.442 |
| b2 | ×1.2 | 0.0000π | 80.00 | 10 | 6.687 |
| b2 | ×1.2 | 0.0000π | 80.00 | 20 | 5.175 |
| b2 | ×1.2 | 0.0000π | 80.00 | 50 | 4.626 |
| b2 | ×1.2 | 0.0000π | 80.00 | 100 | 4.849 |
| b2 | ×1.2 | 0.0000π | 120.00 | 0 | 15.295 |
| b2 | ×1.2 | 0.0000π | 120.00 | 5 | 7.483 |
| b2 | ×1.2 | 0.0000π | 120.00 | 10 | 6.723 |
| b2 | ×1.2 | 0.0000π | 120.00 | 20 | 5.158 |
| b2 | ×1.2 | 0.0000π | 120.00 | 50 | 4.619 |
| b2 | ×1.2 | 0.0000π | 120.00 | 100 | 4.805 |
| b2 | ×1.2 | 0.1250π | 40.00 | 0 | 15.495 |
| b2 | ×1.2 | 0.1250π | 40.00 | 5 | 6.736 |
| b2 | ×1.2 | 0.1250π | 40.00 | 10 | 6.641 |
| b2 | ×1.2 | 0.1250π | 40.00 | 20 | 4.842 |
| b2 | ×1.2 | 0.1250π | 40.00 | 50 | 4.564 |
| b2 | ×1.2 | 0.1250π | 40.00 | 100 | 4.802 |
| b2 | ×1.2 | 0.1250π | 80.00 | 0 | 15.506 |
| b2 | ×1.2 | 0.1250π | 80.00 | 5 | 6.762 |
| b2 | ×1.2 | 0.1250π | 80.00 | 10 | 6.674 |
| b2 | ×1.2 | 0.1250π | 80.00 | 20 | 4.914 |
| b2 | ×1.2 | 0.1250π | 80.00 | 50 | 4.629 |
| b2 | ×1.2 | 0.1250π | 80.00 | 100 | 4.850 |
| b2 | ×1.2 | 0.1250π | 120.00 | 0 | 15.529 |
| b2 | ×1.2 | 0.1250π | 120.00 | 5 | 6.807 |
| b2 | ×1.2 | 0.1250π | 120.00 | 10 | 6.704 |
| b2 | ×1.2 | 0.1250π | 120.00 | 20 | 4.917 |
| b2 | ×1.2 | 0.1250π | 120.00 | 50 | 4.620 |
| b2 | ×1.2 | 0.1250π | 120.00 | 100 | 4.802 |
| b2 | ×1.2 | 0.2500π | 40.00 | 0 | 16.278 |
| b2 | ×1.2 | 0.2500π | 40.00 | 5 | 7.118 |
| b2 | ×1.2 | 0.2500π | 40.00 | 10 | 6.239 |
| b2 | ×1.2 | 0.2500π | 40.00 | 20 | 4.765 |
| b2 | ×1.2 | 0.2500π | 40.00 | 50 | 4.568 |
| b2 | ×1.2 | 0.2500π | 40.00 | 100 | 4.805 |
| b2 | ×1.2 | 0.2500π | 80.00 | 0 | 16.289 |
| b2 | ×1.2 | 0.2500π | 80.00 | 5 | 7.141 |
| b2 | ×1.2 | 0.2500π | 80.00 | 10 | 6.275 |
| b2 | ×1.2 | 0.2500π | 80.00 | 20 | 4.822 |
| b2 | ×1.2 | 0.2500π | 80.00 | 50 | 4.636 |
| b2 | ×1.2 | 0.2500π | 80.00 | 100 | 4.854 |
| b2 | ×1.2 | 0.2500π | 120.00 | 0 | 16.312 |
| b2 | ×1.2 | 0.2500π | 120.00 | 5 | 7.186 |
| b2 | ×1.2 | 0.2500π | 120.00 | 10 | 6.307 |
| b2 | ×1.2 | 0.2500π | 120.00 | 20 | 4.842 |
| b2 | ×1.2 | 0.2500π | 120.00 | 50 | 4.625 |
| b2 | ×1.2 | 0.2500π | 120.00 | 100 | 4.805 |
| b2 | ×1.2 | 0.3750π | 40.00 | 0 | 16.662 |
| b2 | ×1.2 | 0.3750π | 40.00 | 5 | 7.998 |
| b2 | ×1.2 | 0.3750π | 40.00 | 10 | 5.735 |
| b2 | ×1.2 | 0.3750π | 40.00 | 20 | 4.821 |
| b2 | ×1.2 | 0.3750π | 40.00 | 50 | 4.564 |
| b2 | ×1.2 | 0.3750π | 40.00 | 100 | 4.792 |
| b2 | ×1.2 | 0.3750π | 80.00 | 0 | 16.673 |
| b2 | ×1.2 | 0.3750π | 80.00 | 5 | 8.020 |
| b2 | ×1.2 | 0.3750π | 80.00 | 10 | 5.770 |
| b2 | ×1.2 | 0.3750π | 80.00 | 20 | 4.880 |
| b2 | ×1.2 | 0.3750π | 80.00 | 50 | 4.636 |
| b2 | ×1.2 | 0.3750π | 80.00 | 100 | 4.844 |
| b2 | ×1.2 | 0.3750π | 120.00 | 0 | 16.695 |
| b2 | ×1.2 | 0.3750π | 120.00 | 5 | 8.058 |
| b2 | ×1.2 | 0.3750π | 120.00 | 10 | 5.810 |
| b2 | ×1.2 | 0.3750π | 120.00 | 20 | 4.898 |
| b2 | ×1.2 | 0.3750π | 120.00 | 50 | 4.620 |
| b2 | ×1.2 | 0.3750π | 120.00 | 100 | 4.793 |

b2 grid residual (this job): max adjacent Δ 0.090 VA per burst step, 0.881 VA per phase step; half-step estimate 16.695 + 0.485 = **17.180 VA**.

b2 worst **16.695 VA** (C ×1.2, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.485
- R10-F-b2: 16.695

_job 12-F-b2-C12a: 2727 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-13-F-b2-C12b.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.5000π | 40.00 | 0 | 16.278 |
| b2 | ×1.2 | 0.5000π | 40.00 | 5 | 9.411 |
| b2 | ×1.2 | 0.5000π | 40.00 | 10 | 5.721 |
| b2 | ×1.2 | 0.5000π | 40.00 | 20 | 4.900 |
| b2 | ×1.2 | 0.5000π | 40.00 | 50 | 4.564 |
| b2 | ×1.2 | 0.5000π | 40.00 | 100 | 4.802 |
| b2 | ×1.2 | 0.5000π | 80.00 | 0 | 16.291 |
| b2 | ×1.2 | 0.5000π | 80.00 | 5 | 9.430 |
| b2 | ×1.2 | 0.5000π | 80.00 | 10 | 5.755 |
| b2 | ×1.2 | 0.5000π | 80.00 | 20 | 4.964 |
| b2 | ×1.2 | 0.5000π | 80.00 | 50 | 4.631 |
| b2 | ×1.2 | 0.5000π | 80.00 | 100 | 4.853 |
| b2 | ×1.2 | 0.5000π | 120.00 | 0 | 16.314 |
| b2 | ×1.2 | 0.5000π | 120.00 | 5 | 9.462 |
| b2 | ×1.2 | 0.5000π | 120.00 | 10 | 5.797 |
| b2 | ×1.2 | 0.5000π | 120.00 | 20 | 4.975 |
| b2 | ×1.2 | 0.5000π | 120.00 | 50 | 4.618 |
| b2 | ×1.2 | 0.5000π | 120.00 | 100 | 4.803 |
| b2 | ×1.2 | 0.6250π | 40.00 | 0 | 15.445 |
| b2 | ×1.2 | 0.6250π | 40.00 | 5 | 11.041 |
| b2 | ×1.2 | 0.6250π | 40.00 | 10 | 6.050 |
| b2 | ×1.2 | 0.6250π | 40.00 | 20 | 4.993 |
| b2 | ×1.2 | 0.6250π | 40.00 | 50 | 4.580 |
| b2 | ×1.2 | 0.6250π | 40.00 | 100 | 4.832 |
| b2 | ×1.2 | 0.6250π | 80.00 | 0 | 15.457 |
| b2 | ×1.2 | 0.6250π | 80.00 | 5 | 11.058 |
| b2 | ×1.2 | 0.6250π | 80.00 | 10 | 6.081 |
| b2 | ×1.2 | 0.6250π | 80.00 | 20 | 5.067 |
| b2 | ×1.2 | 0.6250π | 80.00 | 50 | 4.633 |
| b2 | ×1.2 | 0.6250π | 80.00 | 100 | 4.871 |
| b2 | ×1.2 | 0.6250π | 120.00 | 0 | 15.484 |
| b2 | ×1.2 | 0.6250π | 120.00 | 5 | 11.086 |
| b2 | ×1.2 | 0.6250π | 120.00 | 10 | 6.124 |
| b2 | ×1.2 | 0.6250π | 120.00 | 20 | 5.067 |
| b2 | ×1.2 | 0.6250π | 120.00 | 50 | 4.635 |
| b2 | ×1.2 | 0.6250π | 120.00 | 100 | 4.833 |
| b2 | ×1.2 | 0.7500π | 40.00 | 0 | 15.026 |
| b2 | ×1.2 | 0.7500π | 40.00 | 5 | 11.149 |
| b2 | ×1.2 | 0.7500π | 40.00 | 10 | 6.393 |
| b2 | ×1.2 | 0.7500π | 40.00 | 20 | 5.083 |
| b2 | ×1.2 | 0.7500π | 40.00 | 50 | 4.584 |
| b2 | ×1.2 | 0.7500π | 40.00 | 100 | 4.834 |
| b2 | ×1.2 | 0.7500π | 80.00 | 0 | 15.037 |
| b2 | ×1.2 | 0.7500π | 80.00 | 5 | 11.166 |
| b2 | ×1.2 | 0.7500π | 80.00 | 10 | 6.423 |
| b2 | ×1.2 | 0.7500π | 80.00 | 20 | 5.179 |
| b2 | ×1.2 | 0.7500π | 80.00 | 50 | 4.638 |
| b2 | ×1.2 | 0.7500π | 80.00 | 100 | 4.874 |
| b2 | ×1.2 | 0.7500π | 120.00 | 0 | 15.066 |
| b2 | ×1.2 | 0.7500π | 120.00 | 5 | 11.194 |
| b2 | ×1.2 | 0.7500π | 120.00 | 10 | 6.463 |
| b2 | ×1.2 | 0.7500π | 120.00 | 20 | 5.156 |
| b2 | ×1.2 | 0.7500π | 120.00 | 50 | 4.640 |
| b2 | ×1.2 | 0.7500π | 120.00 | 100 | 4.835 |
| b2 | ×1.2 | 0.8750π | 40.00 | 0 | 15.173 |
| b2 | ×1.2 | 0.8750π | 40.00 | 5 | 9.424 |
| b2 | ×1.2 | 0.8750π | 40.00 | 10 | 6.615 |
| b2 | ×1.2 | 0.8750π | 40.00 | 20 | 5.132 |
| b2 | ×1.2 | 0.8750π | 40.00 | 50 | 4.574 |
| b2 | ×1.2 | 0.8750π | 40.00 | 100 | 4.819 |
| b2 | ×1.2 | 0.8750π | 80.00 | 0 | 15.184 |
| b2 | ×1.2 | 0.8750π | 80.00 | 5 | 9.446 |
| b2 | ×1.2 | 0.8750π | 80.00 | 10 | 6.645 |
| b2 | ×1.2 | 0.8750π | 80.00 | 20 | 5.228 |
| b2 | ×1.2 | 0.8750π | 80.00 | 50 | 4.631 |
| b2 | ×1.2 | 0.8750π | 80.00 | 100 | 4.861 |
| b2 | ×1.2 | 0.8750π | 120.00 | 0 | 15.213 |
| b2 | ×1.2 | 0.8750π | 120.00 | 5 | 9.477 |
| b2 | ×1.2 | 0.8750π | 120.00 | 10 | 6.681 |
| b2 | ×1.2 | 0.8750π | 120.00 | 20 | 5.204 |
| b2 | ×1.2 | 0.8750π | 120.00 | 50 | 4.630 |
| b2 | ×1.2 | 0.8750π | 120.00 | 100 | 4.820 |

b2 grid residual (this job): max adjacent Δ 0.096 VA per burst step, 1.725 VA per phase step; half-step estimate 16.314 + 0.911 = **17.224 VA**.

b2 worst **16.314 VA** (C ×1.2, φ_AC 0.5000π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.911
- R10-F-b2: 16.314

_job 13-F-b2-C12b: 2004 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-14-F-b2-C08a.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×0.8 | 0.0000π | 40.00 | 0 | 12.295 |
| b2 | ×0.8 | 0.0000π | 40.00 | 10 | 5.185 |
| b2 | ×0.8 | 0.0000π | 80.00 | 0 | 12.311 |
| b2 | ×0.8 | 0.0000π | 80.00 | 10 | 5.226 |
| b2 | ×0.8 | 0.0000π | 120.00 | 0 | 12.330 |
| b2 | ×0.8 | 0.0000π | 120.00 | 10 | 5.256 |
| b2 | ×0.8 | 0.1250π | 40.00 | 0 | 12.562 |
| b2 | ×0.8 | 0.1250π | 40.00 | 10 | 5.204 |
| b2 | ×0.8 | 0.1250π | 80.00 | 0 | 12.579 |
| b2 | ×0.8 | 0.1250π | 80.00 | 10 | 5.249 |
| b2 | ×0.8 | 0.1250π | 120.00 | 0 | 12.596 |
| b2 | ×0.8 | 0.1250π | 120.00 | 10 | 5.276 |
| b2 | ×0.8 | 0.2500π | 40.00 | 0 | 13.494 |
| b2 | ×0.8 | 0.2500π | 40.00 | 10 | 5.023 |
| b2 | ×0.8 | 0.2500π | 80.00 | 0 | 13.510 |
| b2 | ×0.8 | 0.2500π | 80.00 | 10 | 5.072 |
| b2 | ×0.8 | 0.2500π | 120.00 | 0 | 13.525 |
| b2 | ×0.8 | 0.2500π | 120.00 | 10 | 5.095 |
| b2 | ×0.8 | 0.3750π | 40.00 | 0 | 14.059 |
| b2 | ×0.8 | 0.3750π | 40.00 | 10 | 4.787 |
| b2 | ×0.8 | 0.3750π | 80.00 | 0 | 14.075 |
| b2 | ×0.8 | 0.3750π | 80.00 | 10 | 4.827 |
| b2 | ×0.8 | 0.3750π | 120.00 | 0 | 14.089 |
| b2 | ×0.8 | 0.3750π | 120.00 | 10 | 4.861 |

b2 grid residual (this job): max adjacent Δ 0.049 VA per burst step, 0.932 VA per phase step; half-step estimate 14.089 + 0.490 = **14.579 VA**.

b2 worst **14.089 VA** (C ×0.8, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.490
- R10-F-b2: 14.089

_job 14-F-b2-C08a: 494 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-15-F-b2-C08b.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×0.8 | 0.5000π | 40.00 | 0 | 13.783 |
| b2 | ×0.8 | 0.5000π | 40.00 | 10 | 4.826 |
| b2 | ×0.8 | 0.5000π | 80.00 | 0 | 13.800 |
| b2 | ×0.8 | 0.5000π | 80.00 | 10 | 4.865 |
| b2 | ×0.8 | 0.5000π | 120.00 | 0 | 13.815 |
| b2 | ×0.8 | 0.5000π | 120.00 | 10 | 4.902 |
| b2 | ×0.8 | 0.6250π | 40.00 | 0 | 12.885 |
| b2 | ×0.8 | 0.6250π | 40.00 | 10 | 4.958 |
| b2 | ×0.8 | 0.6250π | 80.00 | 0 | 12.898 |
| b2 | ×0.8 | 0.6250π | 80.00 | 10 | 4.995 |
| b2 | ×0.8 | 0.6250π | 120.00 | 0 | 12.919 |
| b2 | ×0.8 | 0.6250π | 120.00 | 10 | 5.033 |
| b2 | ×0.8 | 0.7500π | 40.00 | 0 | 12.164 |
| b2 | ×0.8 | 0.7500π | 40.00 | 10 | 5.077 |
| b2 | ×0.8 | 0.7500π | 80.00 | 0 | 12.180 |
| b2 | ×0.8 | 0.7500π | 80.00 | 10 | 5.117 |
| b2 | ×0.8 | 0.7500π | 120.00 | 0 | 12.201 |
| b2 | ×0.8 | 0.7500π | 120.00 | 10 | 5.151 |
| b2 | ×0.8 | 0.8750π | 40.00 | 0 | 12.260 |
| b2 | ×0.8 | 0.8750π | 40.00 | 10 | 5.166 |
| b2 | ×0.8 | 0.8750π | 80.00 | 0 | 12.275 |
| b2 | ×0.8 | 0.8750π | 80.00 | 10 | 5.208 |
| b2 | ×0.8 | 0.8750π | 120.00 | 0 | 12.297 |
| b2 | ×0.8 | 0.8750π | 120.00 | 10 | 5.236 |

b2 grid residual (this job): max adjacent Δ 0.042 VA per burst step, 0.902 VA per phase step; half-step estimate 13.815 + 0.472 = **14.286 VA**.

b2 worst **13.815 VA** (C ×0.8, φ_AC 0.5000π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.472
- R10-F-b2: 13.815

_job 15-F-b2-C08b: 647 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-16-D-poqa.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| p: **retry enable: ceiling −40 mW, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s** | 794 ms | 3.20895 | +41.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| o: retry enable, ceiling −20 mW (rev 9 step, reference) | 794 ms | 3.23069 | +19.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| q: retry enable, no ceiling (WIN hold) | 794 ms | 3.26597 | -16.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| a: reference: no ceiling, no hold | 794 ms | 3.26597 | -16.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-p: 3.20895
- R10-D-o: 3.23069
- R10-D-q: 3.26597
- R10-D-a: 3.26597

_job 16-D-poqa: 948 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-17-D-khij.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| k: retry enable, W = 100 ms (UX floor) | 100 ms | 3.23022 | +19.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| h: **boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms** | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| i: boot / DU8, island POR at t_en + 1.5 s | 794 ms | 3.20822 | +41.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 4.0 ms, τ 132.0 ms, ψ -1 ms |
| j: boot / DU8, island POR at t_en + 2.0 s | 794 ms | 3.20825 | +41.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |

## Keys

- R10-D-k: 3.23022
- R10-D-h: 3.20813
- R10-D-i: 3.20822
- R10-D-j: 3.20825

_job 17-D-khij: 850 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-18-D-lmgn.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| l: boot / DU8, island POR at t_en + 3.0 s | 794 ms | 3.20837 | +41.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |
| m: boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| g: sensitivity: island POR at t_en + 0.10 s | 794 ms | 3.20895 | +41.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ 0 ms |
| n: S3 broken: island POR at the enable (b = 0) | 794 ms | 3.20895 | +41.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |

## Keys

- R10-D-l: 3.20837
- R10-D-m: 3.20813
- R10-D-g: 3.20895
- R10-D-n: 3.20895

_job 18-D-lmgn: 888 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-19-D-yxuw.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| y: RUN_ON_AC glitch ≤ 0.5 ms: W = 0 (no ceiling, no hold), island off (b 1.30 s), inrush 0.5 ms at I_OS max (charge bound: the branch drew ≤ I_OS × t_off while off) | 0 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| x: RUN_ON_AC glitch 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| u: RUN_ON_AC glitch 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| w: RUN_ON_AC glitch 3 ms, island off, W 792 ms, full 3 ms inrush | 792 ms | 3.22865 | +21.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-y: 3.20813
- R10-D-x: 3.20813
- R10-D-u: 3.20813
- R10-D-w: 3.22865

_job 19-D-yxuw: 832 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-20-D-vz.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 7820 runs at (33.0, 0.5, 0.8, 0.95), stage B 432 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| v: x over-billed: glitch 0.5 ms, W 347 ms, full 3 ms inrush (rev 10 first run) | 347 ms | 3.22926 | +20.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| z: RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off) | 0 ms | 3.21837 | +31.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |

## Keys

- R10-D-v: 3.22926
- R10-D-z: 3.21837

_job 20-D-vz: 305 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-21-B-fine-a.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 80 ms | 4.9983 | PRE v 3.0 y 0 mA (19 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 81 ms | 5.0006 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 82 ms | 5.0025 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 83 ms | 5.0050 | PRE v 3.0 y 0 mA (14 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 84 ms | 5.0057 | PRE v 3.0 y 0 mA (14 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 85 ms | 5.0044 | PRE v 3.0 y 0 mA (14 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 86 ms | 5.0017 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 87 ms | 5.0015 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 88 ms | 5.0052 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 89 ms | 5.0074 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 90 ms | 5.0096 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 91 ms | 5.0120 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 92 ms | 5.0132 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 93 ms | 5.0129 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 94 ms | 5.0114 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 95 ms | 5.0091 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 96 ms | 5.0078 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 97 ms | 5.0051 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 98 ms | 5.0016 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 99 ms | 4.9994 | PRE v 3.0 y 0 mA (16 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.062π | 100 ms | 4.9976 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 5.0016 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 81 ms | 5.0036 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 82 ms | 5.0055 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 83 ms | 5.0077 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 84 ms | 5.0068 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 5.0057 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 86 ms | 5.0034 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 87 ms | 5.0058 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 88 ms | 5.0090 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 89 ms | 5.0111 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 5.0133 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 91 ms | 5.0154 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 92 ms | 5.0147 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 93 ms | 5.0142 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 94 ms | 5.0116 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 5.0099 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 96 ms | 5.0077 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 97 ms | 5.0051 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 98 ms | 5.0019 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 99 ms | 5.0000 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.9988 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 80 ms | 5.0010 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 81 ms | 5.0030 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 82 ms | 5.0054 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 83 ms | 5.0057 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 84 ms | 5.0047 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 85 ms | 5.0035 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 86 ms | 5.0030 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 87 ms | 5.0055 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 88 ms | 5.0083 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 89 ms | 5.0102 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 90 ms | 5.0121 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 91 ms | 5.0123 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 92 ms | 5.0116 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 93 ms | 5.0096 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 94 ms | 5.0074 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 95 ms | 5.0063 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 96 ms | 5.0039 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 97 ms | 5.0016 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 98 ms | 4.9986 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 99 ms | 4.9971 | PRE v 3.0 y 0 mA (14 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.188π | 100 ms | 4.9967 | PRE v 3.0 y 0 mA (15 s) |

Worst phase: φ_AC 0.125π, burst 91 ms: **5.0154 VA**.

## Keys

- R10-B-PHASE: 5.0154

_job 21-B-fine-a: 951 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-22-B-fine-b.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: B.

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 596.8 mA, τ = τ max 30.641 ms, I_OS max 459 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 80 ms | 4.9888 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 81 ms | 4.9904 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 82 ms | 4.9906 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 83 ms | 4.9922 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 84 ms | 4.9952 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 85 ms | 4.9973 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 86 ms | 4.9990 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 87 ms | 5.0010 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 88 ms | 5.0019 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 89 ms | 5.0000 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 90 ms | 4.9973 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 91 ms | 4.9965 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 92 ms | 4.9997 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 93 ms | 5.0022 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 94 ms | 5.0046 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 95 ms | 5.0070 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 96 ms | 5.0087 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 97 ms | 5.0086 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 98 ms | 5.0077 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 99 ms | 5.0053 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.562π | 100 ms | 5.0036 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.9930 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 81 ms | 4.9945 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 82 ms | 4.9953 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 83 ms | 4.9987 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 84 ms | 5.0009 | PRE v 3.0 y 0 mA (29 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 5.0029 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 86 ms | 5.0048 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 87 ms | 5.0073 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 88 ms | 5.0067 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 89 ms | 5.0056 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 5.0041 | PRE v 3.0 y 0 mA (28 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 91 ms | 5.0059 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 92 ms | 5.0083 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 93 ms | 5.0104 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 94 ms | 5.0125 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 5.0148 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 96 ms | 5.0144 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 97 ms | 5.0140 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 98 ms | 5.0116 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 99 ms | 5.0091 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 5.0067 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 80 ms | 4.9928 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 81 ms | 4.9936 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 82 ms | 4.9957 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 83 ms | 4.9984 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 84 ms | 5.0004 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 85 ms | 5.0023 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 86 ms | 5.0046 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 87 ms | 5.0056 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 88 ms | 5.0045 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 89 ms | 5.0034 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 90 ms | 5.0032 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 91 ms | 5.0058 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 92 ms | 5.0077 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 93 ms | 5.0095 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 94 ms | 5.0114 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 95 ms | 5.0123 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 96 ms | 5.0113 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 97 ms | 5.0097 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 98 ms | 5.0070 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 99 ms | 5.0053 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.687π | 100 ms | 5.0029 | PRE v 3.0 y 0 mA (27 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **5.0148 VA**.

## Keys

- R10-B-PHASE: 5.0148

_job 22-B-fine-b: 1734 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-23-F-b2-C12-fine.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 100 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.3437π | 95.00 | 0 | 16.901 |
| b2 | ×1.2 | 0.3437π | 96.00 | 0 | 16.916 |
| b2 | ×1.2 | 0.3437π | 97.00 | 0 | 16.931 |
| b2 | ×1.2 | 0.3437π | 98.00 | 0 | 16.948 |
| b2 | ×1.2 | 0.3437π | 99.00 | 0 | 16.961 |
| b2 | ×1.2 | 0.3437π | 100.00 | 0 | 16.933 |
| b2 | ×1.2 | 0.3437π | 101.00 | 0 | 16.794 |
| b2 | ×1.2 | 0.3437π | 102.00 | 0 | 16.764 |
| b2 | ×1.2 | 0.3437π | 103.00 | 0 | 16.751 |
| b2 | ×1.2 | 0.3437π | 104.00 | 0 | 16.742 |
| b2 | ×1.2 | 0.3437π | 105.00 | 0 | 16.733 |
| b2 | ×1.2 | 0.3594π | 95.00 | 0 | 16.916 |
| b2 | ×1.2 | 0.3594π | 96.00 | 0 | 16.932 |
| b2 | ×1.2 | 0.3594π | 97.00 | 0 | 16.948 |
| b2 | ×1.2 | 0.3594π | 98.00 | 0 | 16.965 |
| b2 | ×1.2 | 0.3594π | 99.00 | 0 | 16.978 |
| b2 | ×1.2 | 0.3594π | 100.00 | 0 | 16.950 |
| b2 | ×1.2 | 0.3594π | 101.00 | 0 | 16.814 |
| b2 | ×1.2 | 0.3594π | 102.00 | 0 | 16.786 |
| b2 | ×1.2 | 0.3594π | 103.00 | 0 | 16.773 |
| b2 | ×1.2 | 0.3594π | 104.00 | 0 | 16.764 |
| b2 | ×1.2 | 0.3594π | 105.00 | 0 | 16.754 |
| b2 | ×1.2 | 0.3750π | 95.00 | 0 | 16.920 |
| b2 | ×1.2 | 0.3750π | 96.00 | 0 | 16.937 |
| b2 | ×1.2 | 0.3750π | 97.00 | 0 | 16.954 |
| b2 | ×1.2 | 0.3750π | 98.00 | 0 | 16.971 |
| b2 | ×1.2 | 0.3750π | 99.00 | 0 | 16.984 |
| b2 | ×1.2 | 0.3750π | 100.00 | 0 | 16.955 |
| b2 | ×1.2 | 0.3750π | 101.00 | 0 | 16.823 |
| b2 | ×1.2 | 0.3750π | 102.00 | 0 | 16.795 |
| b2 | ×1.2 | 0.3750π | 103.00 | 0 | 16.783 |
| b2 | ×1.2 | 0.3750π | 104.00 | 0 | 16.772 |
| b2 | ×1.2 | 0.3750π | 105.00 | 0 | 16.762 |
| b2 | ×1.2 | 0.3906π | 95.00 | 0 | 16.913 |
| b2 | ×1.2 | 0.3906π | 96.00 | 0 | 16.930 |
| b2 | ×1.2 | 0.3906π | 97.00 | 0 | 16.948 |
| b2 | ×1.2 | 0.3906π | 98.00 | 0 | 16.966 |
| b2 | ×1.2 | 0.3906π | 99.00 | 0 | 16.978 |
| b2 | ×1.2 | 0.3906π | 100.00 | 0 | 16.950 |
| b2 | ×1.2 | 0.3906π | 101.00 | 0 | 16.821 |
| b2 | ×1.2 | 0.3906π | 102.00 | 0 | 16.794 |
| b2 | ×1.2 | 0.3906π | 103.00 | 0 | 16.781 |
| b2 | ×1.2 | 0.3906π | 104.00 | 0 | 16.770 |
| b2 | ×1.2 | 0.3906π | 105.00 | 0 | 16.759 |
| b2 | ×1.2 | 0.4063π | 95.00 | 0 | 16.891 |
| b2 | ×1.2 | 0.4063π | 96.00 | 0 | 16.909 |
| b2 | ×1.2 | 0.4063π | 97.00 | 0 | 16.929 |
| b2 | ×1.2 | 0.4063π | 98.00 | 0 | 16.947 |
| b2 | ×1.2 | 0.4063π | 99.00 | 0 | 16.959 |
| b2 | ×1.2 | 0.4063π | 100.00 | 0 | 16.930 |
| b2 | ×1.2 | 0.4063π | 101.00 | 0 | 16.803 |
| b2 | ×1.2 | 0.4063π | 102.00 | 0 | 16.777 |
| b2 | ×1.2 | 0.4063π | 103.00 | 0 | 16.764 |
| b2 | ×1.2 | 0.4063π | 104.00 | 0 | 16.753 |
| b2 | ×1.2 | 0.4063π | 105.00 | 0 | 16.741 |

b2 grid residual (this job): max adjacent Δ 0.139 VA per burst step, 0.022 VA per phase step; half-step estimate 16.984 + 0.081 = **17.065 VA**.

b2 worst **16.984 VA** (C ×1.2, φ_AC 0.3750π, burst 99.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.081
- R10-F-b2: 16.984

_job 23-F-b2-C12-fine: 1527 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-24-F-b2-C12-noen.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 2000 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.3750π | 95.00 | 0 | 16.771 |
| b2 | ×1.2 | 0.3750π | 96.00 | 0 | 16.788 |
| b2 | ×1.2 | 0.3750π | 97.00 | 0 | 16.805 |
| b2 | ×1.2 | 0.3750π | 98.00 | 0 | 16.823 |
| b2 | ×1.2 | 0.3750π | 99.00 | 0 | 16.836 |
| b2 | ×1.2 | 0.3750π | 100.00 | 0 | 16.807 |
| b2 | ×1.2 | 0.3750π | 101.00 | 0 | 16.673 |
| b2 | ×1.2 | 0.3750π | 102.00 | 0 | 16.645 |
| b2 | ×1.2 | 0.3750π | 103.00 | 0 | 16.633 |
| b2 | ×1.2 | 0.3750π | 104.00 | 0 | 16.623 |
| b2 | ×1.2 | 0.3750π | 105.00 | 0 | 16.612 |

b2 grid residual (this job): max adjacent Δ 0.134 VA per burst step, 0.000 VA per phase step; half-step estimate 16.836 + 0.067 = **16.902 VA**.

b2 worst **16.836 VA** (C ×1.2, φ_AC 0.3750π, burst 99.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.067
- R10-F-b2: 16.836

_job 24-F-b2-C12-noen: 405 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-25-F-b2-10b-C12a.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.0000π | 40.00 | 0 | 15.113 |
| b2 | ×1.2 | 0.0000π | 40.00 | 5 | 7.091 |
| b2 | ×1.2 | 0.0000π | 40.00 | 10 | 6.292 |
| b2 | ×1.2 | 0.0000π | 40.00 | 20 | 4.555 |
| b2 | ×1.2 | 0.0000π | 40.00 | 50 | 3.775 |
| b2 | ×1.2 | 0.0000π | 40.00 | 100 | 3.722 |
| b2 | ×1.2 | 0.0000π | 40.00 | 150 | 4.025 |
| b2 | ×1.2 | 0.0000π | 40.00 | 200 | 4.257 |
| b2 | ×1.2 | 0.0000π | 80.00 | 0 | 15.104 |
| b2 | ×1.2 | 0.0000π | 80.00 | 5 | 7.077 |
| b2 | ×1.2 | 0.0000π | 80.00 | 10 | 6.268 |
| b2 | ×1.2 | 0.0000π | 80.00 | 20 | 4.580 |
| b2 | ×1.2 | 0.0000π | 80.00 | 50 | 3.777 |
| b2 | ×1.2 | 0.0000π | 80.00 | 100 | 3.723 |
| b2 | ×1.2 | 0.0000π | 80.00 | 150 | 4.068 |
| b2 | ×1.2 | 0.0000π | 80.00 | 200 | 4.328 |
| b2 | ×1.2 | 0.0000π | 120.00 | 0 | 15.128 |
| b2 | ×1.2 | 0.0000π | 120.00 | 5 | 7.112 |
| b2 | ×1.2 | 0.0000π | 120.00 | 10 | 6.309 |
| b2 | ×1.2 | 0.0000π | 120.00 | 20 | 4.567 |
| b2 | ×1.2 | 0.0000π | 120.00 | 50 | 3.779 |
| b2 | ×1.2 | 0.0000π | 120.00 | 100 | 3.723 |
| b2 | ×1.2 | 0.0000π | 120.00 | 150 | 4.078 |
| b2 | ×1.2 | 0.0000π | 120.00 | 200 | 4.336 |
| b2 | ×1.2 | 0.1250π | 40.00 | 0 | 15.353 |
| b2 | ×1.2 | 0.1250π | 40.00 | 5 | 6.374 |
| b2 | ×1.2 | 0.1250π | 40.00 | 10 | 6.273 |
| b2 | ×1.2 | 0.1250π | 40.00 | 20 | 4.256 |
| b2 | ×1.2 | 0.1250π | 40.00 | 50 | 3.774 |
| b2 | ×1.2 | 0.1250π | 40.00 | 100 | 3.720 |
| b2 | ×1.2 | 0.1250π | 40.00 | 150 | 4.019 |
| b2 | ×1.2 | 0.1250π | 40.00 | 200 | 4.254 |
| b2 | ×1.2 | 0.1250π | 80.00 | 0 | 15.344 |
| b2 | ×1.2 | 0.1250π | 80.00 | 5 | 6.358 |
| b2 | ×1.2 | 0.1250π | 80.00 | 10 | 6.253 |
| b2 | ×1.2 | 0.1250π | 80.00 | 20 | 4.267 |
| b2 | ×1.2 | 0.1250π | 80.00 | 50 | 3.776 |
| b2 | ×1.2 | 0.1250π | 80.00 | 100 | 3.721 |
| b2 | ×1.2 | 0.1250π | 80.00 | 150 | 4.065 |
| b2 | ×1.2 | 0.1250π | 80.00 | 200 | 4.329 |
| b2 | ×1.2 | 0.1250π | 120.00 | 0 | 15.366 |
| b2 | ×1.2 | 0.1250π | 120.00 | 5 | 6.398 |
| b2 | ×1.2 | 0.1250π | 120.00 | 10 | 6.289 |
| b2 | ×1.2 | 0.1250π | 120.00 | 20 | 4.268 |
| b2 | ×1.2 | 0.1250π | 120.00 | 50 | 3.778 |
| b2 | ×1.2 | 0.1250π | 120.00 | 100 | 3.720 |
| b2 | ×1.2 | 0.1250π | 120.00 | 150 | 4.072 |
| b2 | ×1.2 | 0.1250π | 120.00 | 200 | 4.333 |
| b2 | ×1.2 | 0.2500π | 40.00 | 0 | 16.142 |
| b2 | ×1.2 | 0.2500π | 40.00 | 5 | 6.774 |
| b2 | ×1.2 | 0.2500π | 40.00 | 10 | 5.839 |
| b2 | ×1.2 | 0.2500π | 40.00 | 20 | 4.146 |
| b2 | ×1.2 | 0.2500π | 40.00 | 50 | 3.770 |
| b2 | ×1.2 | 0.2500π | 40.00 | 100 | 3.711 |
| b2 | ×1.2 | 0.2500π | 40.00 | 150 | 4.009 |
| b2 | ×1.2 | 0.2500π | 40.00 | 200 | 4.249 |
| b2 | ×1.2 | 0.2500π | 80.00 | 0 | 16.133 |
| b2 | ×1.2 | 0.2500π | 80.00 | 5 | 6.757 |
| b2 | ×1.2 | 0.2500π | 80.00 | 10 | 5.817 |
| b2 | ×1.2 | 0.2500π | 80.00 | 20 | 4.150 |
| b2 | ×1.2 | 0.2500π | 80.00 | 50 | 3.773 |
| b2 | ×1.2 | 0.2500π | 80.00 | 100 | 3.712 |
| b2 | ×1.2 | 0.2500π | 80.00 | 150 | 4.055 |
| b2 | ×1.2 | 0.2500π | 80.00 | 200 | 4.326 |
| b2 | ×1.2 | 0.2500π | 120.00 | 0 | 16.156 |
| b2 | ×1.2 | 0.2500π | 120.00 | 5 | 6.797 |
| b2 | ×1.2 | 0.2500π | 120.00 | 10 | 5.856 |
| b2 | ×1.2 | 0.2500π | 120.00 | 20 | 4.160 |
| b2 | ×1.2 | 0.2500π | 120.00 | 50 | 3.775 |
| b2 | ×1.2 | 0.2500π | 120.00 | 100 | 3.712 |
| b2 | ×1.2 | 0.2500π | 120.00 | 150 | 4.060 |
| b2 | ×1.2 | 0.2500π | 120.00 | 200 | 4.328 |
| b2 | ×1.2 | 0.3750π | 40.00 | 0 | 16.532 |
| b2 | ×1.2 | 0.3750π | 40.00 | 5 | 7.700 |
| b2 | ×1.2 | 0.3750π | 40.00 | 10 | 5.280 |
| b2 | ×1.2 | 0.3750π | 40.00 | 20 | 4.222 |
| b2 | ×1.2 | 0.3750π | 40.00 | 50 | 3.779 |
| b2 | ×1.2 | 0.3750π | 40.00 | 100 | 3.713 |
| b2 | ×1.2 | 0.3750π | 40.00 | 150 | 4.003 |
| b2 | ×1.2 | 0.3750π | 40.00 | 200 | 4.241 |
| b2 | ×1.2 | 0.3750π | 80.00 | 0 | 16.522 |
| b2 | ×1.2 | 0.3750π | 80.00 | 5 | 7.683 |
| b2 | ×1.2 | 0.3750π | 80.00 | 10 | 5.264 |
| b2 | ×1.2 | 0.3750π | 80.00 | 20 | 4.226 |
| b2 | ×1.2 | 0.3750π | 80.00 | 50 | 3.783 |
| b2 | ×1.2 | 0.3750π | 80.00 | 100 | 3.713 |
| b2 | ×1.2 | 0.3750π | 80.00 | 150 | 4.055 |
| b2 | ×1.2 | 0.3750π | 80.00 | 200 | 4.322 |
| b2 | ×1.2 | 0.3750π | 120.00 | 0 | 16.545 |
| b2 | ×1.2 | 0.3750π | 120.00 | 5 | 7.720 |
| b2 | ×1.2 | 0.3750π | 120.00 | 10 | 5.299 |
| b2 | ×1.2 | 0.3750π | 120.00 | 20 | 4.235 |
| b2 | ×1.2 | 0.3750π | 120.00 | 50 | 3.784 |
| b2 | ×1.2 | 0.3750π | 120.00 | 100 | 3.713 |
| b2 | ×1.2 | 0.3750π | 120.00 | 150 | 4.054 |
| b2 | ×1.2 | 0.3750π | 120.00 | 200 | 4.319 |

b2 grid residual (this job): max adjacent Δ 0.081 VA per burst step, 0.926 VA per phase step; half-step estimate 16.545 + 0.504 = **17.048 VA**.

b2 worst **16.545 VA** (C ×1.2, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.504
- R10-F-b2: 16.545

_job 25-F-b2-10b-C12a: 2631 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-26-F-b2-10b-C12b.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.5000π | 40.00 | 0 | 16.144 |
| b2 | ×1.2 | 0.5000π | 40.00 | 5 | 9.164 |
| b2 | ×1.2 | 0.5000π | 40.00 | 10 | 5.272 |
| b2 | ×1.2 | 0.5000π | 40.00 | 20 | 4.325 |
| b2 | ×1.2 | 0.5000π | 40.00 | 50 | 3.778 |
| b2 | ×1.2 | 0.5000π | 40.00 | 100 | 3.723 |
| b2 | ×1.2 | 0.5000π | 40.00 | 150 | 4.022 |
| b2 | ×1.2 | 0.5000π | 40.00 | 200 | 4.254 |
| b2 | ×1.2 | 0.5000π | 80.00 | 0 | 16.135 |
| b2 | ×1.2 | 0.5000π | 80.00 | 5 | 9.149 |
| b2 | ×1.2 | 0.5000π | 80.00 | 10 | 5.255 |
| b2 | ×1.2 | 0.5000π | 80.00 | 20 | 4.333 |
| b2 | ×1.2 | 0.5000π | 80.00 | 50 | 3.779 |
| b2 | ×1.2 | 0.5000π | 80.00 | 100 | 3.722 |
| b2 | ×1.2 | 0.5000π | 80.00 | 150 | 4.072 |
| b2 | ×1.2 | 0.5000π | 80.00 | 200 | 4.332 |
| b2 | ×1.2 | 0.5000π | 120.00 | 0 | 16.159 |
| b2 | ×1.2 | 0.5000π | 120.00 | 5 | 9.181 |
| b2 | ×1.2 | 0.5000π | 120.00 | 10 | 5.294 |
| b2 | ×1.2 | 0.5000π | 120.00 | 20 | 4.339 |
| b2 | ×1.2 | 0.5000π | 120.00 | 50 | 3.781 |
| b2 | ×1.2 | 0.5000π | 120.00 | 100 | 3.722 |
| b2 | ×1.2 | 0.5000π | 120.00 | 150 | 4.074 |
| b2 | ×1.2 | 0.5000π | 120.00 | 200 | 4.332 |
| b2 | ×1.2 | 0.6250π | 40.00 | 0 | 15.297 |
| b2 | ×1.2 | 0.6250π | 40.00 | 5 | 10.832 |
| b2 | ×1.2 | 0.6250π | 40.00 | 10 | 5.628 |
| b2 | ×1.2 | 0.6250π | 40.00 | 20 | 4.430 |
| b2 | ×1.2 | 0.6250π | 40.00 | 50 | 3.766 |
| b2 | ×1.2 | 0.6250π | 40.00 | 100 | 3.720 |
| b2 | ×1.2 | 0.6250π | 40.00 | 150 | 4.044 |
| b2 | ×1.2 | 0.6250π | 40.00 | 200 | 4.275 |
| b2 | ×1.2 | 0.6250π | 80.00 | 0 | 15.290 |
| b2 | ×1.2 | 0.6250π | 80.00 | 5 | 10.818 |
| b2 | ×1.2 | 0.6250π | 80.00 | 10 | 5.610 |
| b2 | ×1.2 | 0.6250π | 80.00 | 20 | 4.447 |
| b2 | ×1.2 | 0.6250π | 80.00 | 50 | 3.767 |
| b2 | ×1.2 | 0.6250π | 80.00 | 100 | 3.721 |
| b2 | ×1.2 | 0.6250π | 80.00 | 150 | 4.077 |
| b2 | ×1.2 | 0.6250π | 80.00 | 200 | 4.339 |
| b2 | ×1.2 | 0.6250π | 120.00 | 0 | 15.314 |
| b2 | ×1.2 | 0.6250π | 120.00 | 5 | 10.847 |
| b2 | ×1.2 | 0.6250π | 120.00 | 10 | 5.650 |
| b2 | ×1.2 | 0.6250π | 120.00 | 20 | 4.444 |
| b2 | ×1.2 | 0.6250π | 120.00 | 50 | 3.770 |
| b2 | ×1.2 | 0.6250π | 120.00 | 100 | 3.720 |
| b2 | ×1.2 | 0.6250π | 120.00 | 150 | 4.095 |
| b2 | ×1.2 | 0.6250π | 120.00 | 200 | 4.354 |
| b2 | ×1.2 | 0.7500π | 40.00 | 0 | 14.873 |
| b2 | ×1.2 | 0.7500π | 40.00 | 5 | 10.941 |
| b2 | ×1.2 | 0.7500π | 40.00 | 10 | 5.992 |
| b2 | ×1.2 | 0.7500π | 40.00 | 20 | 4.527 |
| b2 | ×1.2 | 0.7500π | 40.00 | 50 | 3.762 |
| b2 | ×1.2 | 0.7500π | 40.00 | 100 | 3.711 |
| b2 | ×1.2 | 0.7500π | 40.00 | 150 | 4.033 |
| b2 | ×1.2 | 0.7500π | 40.00 | 200 | 4.271 |
| b2 | ×1.2 | 0.7500π | 80.00 | 0 | 14.865 |
| b2 | ×1.2 | 0.7500π | 80.00 | 5 | 10.927 |
| b2 | ×1.2 | 0.7500π | 80.00 | 10 | 5.975 |
| b2 | ×1.2 | 0.7500π | 80.00 | 20 | 4.567 |
| b2 | ×1.2 | 0.7500π | 80.00 | 50 | 3.765 |
| b2 | ×1.2 | 0.7500π | 80.00 | 100 | 3.712 |
| b2 | ×1.2 | 0.7500π | 80.00 | 150 | 4.066 |
| b2 | ×1.2 | 0.7500π | 80.00 | 200 | 4.335 |
| b2 | ×1.2 | 0.7500π | 120.00 | 0 | 14.891 |
| b2 | ×1.2 | 0.7500π | 120.00 | 5 | 10.957 |
| b2 | ×1.2 | 0.7500π | 120.00 | 10 | 6.013 |
| b2 | ×1.2 | 0.7500π | 120.00 | 20 | 4.541 |
| b2 | ×1.2 | 0.7500π | 120.00 | 50 | 3.767 |
| b2 | ×1.2 | 0.7500π | 120.00 | 100 | 3.711 |
| b2 | ×1.2 | 0.7500π | 120.00 | 150 | 4.084 |
| b2 | ×1.2 | 0.7500π | 120.00 | 200 | 4.349 |
| b2 | ×1.2 | 0.8750π | 40.00 | 0 | 15.024 |
| b2 | ×1.2 | 0.8750π | 40.00 | 5 | 9.177 |
| b2 | ×1.2 | 0.8750π | 40.00 | 10 | 6.236 |
| b2 | ×1.2 | 0.8750π | 40.00 | 20 | 4.592 |
| b2 | ×1.2 | 0.8750π | 40.00 | 50 | 3.766 |
| b2 | ×1.2 | 0.8750π | 40.00 | 100 | 3.713 |
| b2 | ×1.2 | 0.8750π | 40.00 | 150 | 4.026 |
| b2 | ×1.2 | 0.8750π | 40.00 | 200 | 4.262 |
| b2 | ×1.2 | 0.8750π | 80.00 | 0 | 15.015 |
| b2 | ×1.2 | 0.8750π | 80.00 | 5 | 9.161 |
| b2 | ×1.2 | 0.8750π | 80.00 | 10 | 6.218 |
| b2 | ×1.2 | 0.8750π | 80.00 | 20 | 4.630 |
| b2 | ×1.2 | 0.8750π | 80.00 | 50 | 3.768 |
| b2 | ×1.2 | 0.8750π | 80.00 | 100 | 3.713 |
| b2 | ×1.2 | 0.8750π | 80.00 | 150 | 4.062 |
| b2 | ×1.2 | 0.8750π | 80.00 | 200 | 4.328 |
| b2 | ×1.2 | 0.8750π | 120.00 | 0 | 15.042 |
| b2 | ×1.2 | 0.8750π | 120.00 | 5 | 9.195 |
| b2 | ×1.2 | 0.8750π | 120.00 | 10 | 6.254 |
| b2 | ×1.2 | 0.8750π | 120.00 | 20 | 4.606 |
| b2 | ×1.2 | 0.8750π | 120.00 | 50 | 3.771 |
| b2 | ×1.2 | 0.8750π | 120.00 | 100 | 3.713 |
| b2 | ×1.2 | 0.8750π | 120.00 | 150 | 4.078 |
| b2 | ×1.2 | 0.8750π | 120.00 | 200 | 4.341 |

b2 grid residual (this job): max adjacent Δ 0.078 VA per burst step, 1.765 VA per phase step; half-step estimate 16.159 + 0.922 = **17.081 VA**.

b2 worst **16.159 VA** (C ×1.2, φ_AC 0.5000π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.922
- R10-F-b2: 16.159

_job 26-F-b2-10b-C12b: 2675 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-27-F-b2-10b-C08.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×0.8 | 0.0000π | 40.00 | 0 | 12.100 |
| b2 | ×0.8 | 0.0000π | 40.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.0000π | 40.00 | 150 | 4.069 |
| b2 | ×0.8 | 0.0000π | 40.00 | 200 | 4.304 |
| b2 | ×0.8 | 0.0000π | 80.00 | 0 | 12.092 |
| b2 | ×0.8 | 0.0000π | 80.00 | 100 | 3.725 |
| b2 | ×0.8 | 0.0000π | 80.00 | 150 | 4.106 |
| b2 | ×0.8 | 0.0000π | 80.00 | 200 | 4.369 |
| b2 | ×0.8 | 0.0000π | 120.00 | 0 | 12.107 |
| b2 | ×0.8 | 0.0000π | 120.00 | 100 | 3.726 |
| b2 | ×0.8 | 0.0000π | 120.00 | 150 | 4.126 |
| b2 | ×0.8 | 0.0000π | 120.00 | 200 | 4.385 |
| b2 | ×0.8 | 0.1250π | 40.00 | 0 | 12.371 |
| b2 | ×0.8 | 0.1250π | 40.00 | 100 | 3.716 |
| b2 | ×0.8 | 0.1250π | 40.00 | 150 | 4.057 |
| b2 | ×0.8 | 0.1250π | 40.00 | 200 | 4.299 |
| b2 | ×0.8 | 0.1250π | 80.00 | 0 | 12.363 |
| b2 | ×0.8 | 0.1250π | 80.00 | 100 | 3.716 |
| b2 | ×0.8 | 0.1250π | 80.00 | 150 | 4.099 |
| b2 | ×0.8 | 0.1250π | 80.00 | 200 | 4.368 |
| b2 | ×0.8 | 0.1250π | 120.00 | 0 | 12.376 |
| b2 | ×0.8 | 0.1250π | 120.00 | 100 | 3.717 |
| b2 | ×0.8 | 0.1250π | 120.00 | 150 | 4.115 |
| b2 | ×0.8 | 0.1250π | 120.00 | 200 | 4.381 |
| b2 | ×0.8 | 0.2500π | 40.00 | 0 | 13.319 |
| b2 | ×0.8 | 0.2500π | 40.00 | 100 | 3.713 |
| b2 | ×0.8 | 0.2500π | 40.00 | 150 | 4.048 |
| b2 | ×0.8 | 0.2500π | 40.00 | 200 | 4.288 |
| b2 | ×0.8 | 0.2500π | 80.00 | 0 | 13.311 |
| b2 | ×0.8 | 0.2500π | 80.00 | 100 | 3.714 |
| b2 | ×0.8 | 0.2500π | 80.00 | 150 | 4.095 |
| b2 | ×0.8 | 0.2500π | 80.00 | 200 | 4.362 |
| b2 | ×0.8 | 0.2500π | 120.00 | 0 | 13.324 |
| b2 | ×0.8 | 0.2500π | 120.00 | 100 | 3.714 |
| b2 | ×0.8 | 0.2500π | 120.00 | 150 | 4.106 |
| b2 | ×0.8 | 0.2500π | 120.00 | 200 | 4.370 |
| b2 | ×0.8 | 0.3750π | 40.00 | 0 | 13.894 |
| b2 | ×0.8 | 0.3750π | 40.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.3750π | 40.00 | 150 | 4.050 |
| b2 | ×0.8 | 0.3750π | 40.00 | 200 | 4.286 |
| b2 | ×0.8 | 0.3750π | 80.00 | 0 | 13.885 |
| b2 | ×0.8 | 0.3750π | 80.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.3750π | 80.00 | 150 | 4.104 |
| b2 | ×0.8 | 0.3750π | 80.00 | 200 | 4.365 |
| b2 | ×0.8 | 0.3750π | 120.00 | 0 | 13.899 |
| b2 | ×0.8 | 0.3750π | 120.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.3750π | 120.00 | 150 | 4.107 |
| b2 | ×0.8 | 0.3750π | 120.00 | 200 | 4.366 |
| b2 | ×0.8 | 0.5000π | 40.00 | 0 | 13.610 |
| b2 | ×0.8 | 0.5000π | 40.00 | 100 | 3.727 |
| b2 | ×0.8 | 0.5000π | 40.00 | 150 | 4.067 |
| b2 | ×0.8 | 0.5000π | 40.00 | 200 | 4.303 |
| b2 | ×0.8 | 0.5000π | 80.00 | 0 | 13.604 |
| b2 | ×0.8 | 0.5000π | 80.00 | 100 | 3.726 |
| b2 | ×0.8 | 0.5000π | 80.00 | 150 | 4.111 |
| b2 | ×0.8 | 0.5000π | 80.00 | 200 | 4.375 |
| b2 | ×0.8 | 0.5000π | 120.00 | 0 | 13.616 |
| b2 | ×0.8 | 0.5000π | 120.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.5000π | 120.00 | 150 | 4.124 |
| b2 | ×0.8 | 0.5000π | 120.00 | 200 | 4.383 |
| b2 | ×0.8 | 0.6250π | 40.00 | 0 | 12.690 |
| b2 | ×0.8 | 0.6250π | 40.00 | 100 | 3.717 |
| b2 | ×0.8 | 0.6250π | 40.00 | 150 | 4.085 |
| b2 | ×0.8 | 0.6250π | 40.00 | 200 | 4.322 |
| b2 | ×0.8 | 0.6250π | 80.00 | 0 | 12.686 |
| b2 | ×0.8 | 0.6250π | 80.00 | 100 | 3.718 |
| b2 | ×0.8 | 0.6250π | 80.00 | 150 | 4.106 |
| b2 | ×0.8 | 0.6250π | 80.00 | 200 | 4.375 |
| b2 | ×0.8 | 0.6250π | 120.00 | 0 | 12.697 |
| b2 | ×0.8 | 0.6250π | 120.00 | 100 | 3.716 |
| b2 | ×0.8 | 0.6250π | 120.00 | 150 | 4.139 |
| b2 | ×0.8 | 0.6250π | 120.00 | 200 | 4.403 |
| b2 | ×0.8 | 0.7500π | 40.00 | 0 | 11.961 |
| b2 | ×0.8 | 0.7500π | 40.00 | 100 | 3.715 |
| b2 | ×0.8 | 0.7500π | 40.00 | 150 | 4.075 |
| b2 | ×0.8 | 0.7500π | 40.00 | 200 | 4.312 |
| b2 | ×0.8 | 0.7500π | 80.00 | 0 | 11.955 |
| b2 | ×0.8 | 0.7500π | 80.00 | 100 | 3.715 |
| b2 | ×0.8 | 0.7500π | 80.00 | 150 | 4.102 |
| b2 | ×0.8 | 0.7500π | 80.00 | 200 | 4.369 |
| b2 | ×0.8 | 0.7500π | 120.00 | 0 | 11.969 |
| b2 | ×0.8 | 0.7500π | 120.00 | 100 | 3.713 |
| b2 | ×0.8 | 0.7500π | 120.00 | 150 | 4.130 |
| b2 | ×0.8 | 0.7500π | 120.00 | 200 | 4.392 |
| b2 | ×0.8 | 0.8750π | 40.00 | 0 | 12.063 |
| b2 | ×0.8 | 0.8750π | 40.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.8750π | 40.00 | 150 | 4.073 |
| b2 | ×0.8 | 0.8750π | 40.00 | 200 | 4.306 |
| b2 | ×0.8 | 0.8750π | 80.00 | 0 | 12.057 |
| b2 | ×0.8 | 0.8750π | 80.00 | 100 | 3.724 |
| b2 | ×0.8 | 0.8750π | 80.00 | 150 | 4.105 |
| b2 | ×0.8 | 0.8750π | 80.00 | 200 | 4.367 |
| b2 | ×0.8 | 0.8750π | 120.00 | 0 | 12.071 |
| b2 | ×0.8 | 0.8750π | 120.00 | 100 | 3.725 |
| b2 | ×0.8 | 0.8750π | 120.00 | 150 | 4.131 |
| b2 | ×0.8 | 0.8750π | 120.00 | 200 | 4.387 |

b2 grid residual (this job): max adjacent Δ 0.080 VA per burst step, 0.948 VA per phase step; half-step estimate 13.899 + 0.514 = **14.413 VA**.

b2 worst **13.899 VA** (C ×0.8, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.514
- R10-F-b2: 13.899

_job 27-F-b2-10b-C08: 1939 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-28-F-b2-10b-fine-a.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.3437π | 97.00 | 0 | 16.783 |
| b2 | ×1.2 | 0.3437π | 97.25 | 0 | 16.786 |
| b2 | ×1.2 | 0.3437π | 97.50 | 0 | 16.792 |
| b2 | ×1.2 | 0.3437π | 97.75 | 0 | 16.795 |
| b2 | ×1.2 | 0.3437π | 98.00 | 0 | 16.800 |
| b2 | ×1.2 | 0.3437π | 98.25 | 0 | 16.803 |
| b2 | ×1.2 | 0.3437π | 98.50 | 0 | 16.807 |
| b2 | ×1.2 | 0.3437π | 98.75 | 0 | 16.810 |
| b2 | ×1.2 | 0.3437π | 99.00 | 0 | 16.814 |
| b2 | ×1.2 | 0.3437π | 99.25 | 0 | 16.815 |
| b2 | ×1.2 | 0.3437π | 99.50 | 0 | 16.819 |
| b2 | ×1.2 | 0.3437π | 99.75 | 0 | 16.820 |
| b2 | ×1.2 | 0.3437π | 100.00 | 0 | 16.785 |
| b2 | ×1.2 | 0.3437π | 100.25 | 0 | 16.751 |
| b2 | ×1.2 | 0.3437π | 100.50 | 0 | 16.690 |
| b2 | ×1.2 | 0.3437π | 100.75 | 0 | 16.670 |
| b2 | ×1.2 | 0.3437π | 101.00 | 0 | 16.645 |
| b2 | ×1.2 | 0.3516π | 97.00 | 0 | 16.793 |
| b2 | ×1.2 | 0.3516π | 97.25 | 0 | 16.795 |
| b2 | ×1.2 | 0.3516π | 97.50 | 0 | 16.801 |
| b2 | ×1.2 | 0.3516π | 97.75 | 0 | 16.804 |
| b2 | ×1.2 | 0.3516π | 98.00 | 0 | 16.809 |
| b2 | ×1.2 | 0.3516π | 98.25 | 0 | 16.812 |
| b2 | ×1.2 | 0.3516π | 98.50 | 0 | 16.817 |
| b2 | ×1.2 | 0.3516π | 98.75 | 0 | 16.819 |
| b2 | ×1.2 | 0.3516π | 99.00 | 0 | 16.823 |
| b2 | ×1.2 | 0.3516π | 99.25 | 0 | 16.825 |
| b2 | ×1.2 | 0.3516π | 99.50 | 0 | 16.828 |
| b2 | ×1.2 | 0.3516π | 99.75 | 0 | 16.829 |
| b2 | ×1.2 | 0.3516π | 100.00 | 0 | 16.794 |
| b2 | ×1.2 | 0.3516π | 100.25 | 0 | 16.760 |
| b2 | ×1.2 | 0.3516π | 100.50 | 0 | 16.700 |
| b2 | ×1.2 | 0.3516π | 100.75 | 0 | 16.681 |
| b2 | ×1.2 | 0.3516π | 101.00 | 0 | 16.656 |
| b2 | ×1.2 | 0.3594π | 97.00 | 0 | 16.801 |
| b2 | ×1.2 | 0.3594π | 97.25 | 0 | 16.804 |
| b2 | ×1.2 | 0.3594π | 97.50 | 0 | 16.810 |
| b2 | ×1.2 | 0.3594π | 97.75 | 0 | 16.813 |
| b2 | ×1.2 | 0.3594π | 98.00 | 0 | 16.818 |
| b2 | ×1.2 | 0.3594π | 98.25 | 0 | 16.821 |
| b2 | ×1.2 | 0.3594π | 98.50 | 0 | 16.825 |
| b2 | ×1.2 | 0.3594π | 98.75 | 0 | 16.828 |
| b2 | ×1.2 | 0.3594π | 99.00 | 0 | 16.831 |
| b2 | ×1.2 | 0.3594π | 99.25 | 0 | 16.833 |
| b2 | ×1.2 | 0.3594π | 99.50 | 0 | 16.836 |
| b2 | ×1.2 | 0.3594π | 99.75 | 0 | 16.837 |
| b2 | ×1.2 | 0.3594π | 100.00 | 0 | 16.803 |
| b2 | ×1.2 | 0.3594π | 100.25 | 0 | 16.769 |
| b2 | ×1.2 | 0.3594π | 100.50 | 0 | 16.709 |
| b2 | ×1.2 | 0.3594π | 100.75 | 0 | 16.691 |
| b2 | ×1.2 | 0.3594π | 101.00 | 0 | 16.666 |

b2 grid residual (this job): max adjacent Δ 0.061 VA per burst step, 0.011 VA per phase step; half-step estimate 16.837 + 0.036 = **16.874 VA**.

b2 worst **16.837 VA** (C ×1.2, φ_AC 0.3594π, burst 99.75 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.036
- R10-F-b2: 16.837

_job 28-F-b2-10b-fine-a: 1424 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-29-F-b2-10b-fine-b.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.3672π | 97.00 | 0 | 16.805 |
| b2 | ×1.2 | 0.3672π | 97.25 | 0 | 16.808 |
| b2 | ×1.2 | 0.3672π | 97.50 | 0 | 16.814 |
| b2 | ×1.2 | 0.3672π | 97.75 | 0 | 16.817 |
| b2 | ×1.2 | 0.3672π | 98.00 | 0 | 16.823 |
| b2 | ×1.2 | 0.3672π | 98.25 | 0 | 16.825 |
| b2 | ×1.2 | 0.3672π | 98.50 | 0 | 16.830 |
| b2 | ×1.2 | 0.3672π | 98.75 | 0 | 16.832 |
| b2 | ×1.2 | 0.3672π | 99.00 | 0 | 16.836 |
| b2 | ×1.2 | 0.3672π | 99.25 | 0 | 16.838 |
| b2 | ×1.2 | 0.3672π | 99.50 | 0 | 16.841 |
| b2 | ×1.2 | 0.3672π | 99.75 | 0 | 16.842 |
| b2 | ×1.2 | 0.3672π | 100.00 | 0 | 16.807 |
| b2 | ×1.2 | 0.3672π | 100.25 | 0 | 16.773 |
| b2 | ×1.2 | 0.3672π | 100.50 | 0 | 16.714 |
| b2 | ×1.2 | 0.3672π | 100.75 | 0 | 16.696 |
| b2 | ×1.2 | 0.3672π | 101.00 | 0 | 16.672 |
| b2 | ×1.2 | 0.3750π | 97.00 | 0 | 16.805 |
| b2 | ×1.2 | 0.3750π | 97.25 | 0 | 16.808 |
| b2 | ×1.2 | 0.3750π | 97.50 | 0 | 16.814 |
| b2 | ×1.2 | 0.3750π | 97.75 | 0 | 16.817 |
| b2 | ×1.2 | 0.3750π | 98.00 | 0 | 16.823 |
| b2 | ×1.2 | 0.3750π | 98.25 | 0 | 16.825 |
| b2 | ×1.2 | 0.3750π | 98.50 | 0 | 16.830 |
| b2 | ×1.2 | 0.3750π | 98.75 | 0 | 16.832 |
| b2 | ×1.2 | 0.3750π | 99.00 | 0 | 16.836 |
| b2 | ×1.2 | 0.3750π | 99.25 | 0 | 16.837 |
| b2 | ×1.2 | 0.3750π | 99.50 | 0 | 16.840 |
| b2 | ×1.2 | 0.3750π | 99.75 | 0 | 16.841 |
| b2 | ×1.2 | 0.3750π | 100.00 | 0 | 16.807 |
| b2 | ×1.2 | 0.3750π | 100.25 | 0 | 16.773 |
| b2 | ×1.2 | 0.3750π | 100.50 | 0 | 16.715 |
| b2 | ×1.2 | 0.3750π | 100.75 | 0 | 16.697 |
| b2 | ×1.2 | 0.3750π | 101.00 | 0 | 16.673 |
| b2 | ×1.2 | 0.3828π | 97.00 | 0 | 16.805 |
| b2 | ×1.2 | 0.3828π | 97.25 | 0 | 16.808 |
| b2 | ×1.2 | 0.3828π | 97.50 | 0 | 16.814 |
| b2 | ×1.2 | 0.3828π | 97.75 | 0 | 16.817 |
| b2 | ×1.2 | 0.3828π | 98.00 | 0 | 16.822 |
| b2 | ×1.2 | 0.3828π | 98.25 | 0 | 16.825 |
| b2 | ×1.2 | 0.3828π | 98.50 | 0 | 16.830 |
| b2 | ×1.2 | 0.3828π | 98.75 | 0 | 16.832 |
| b2 | ×1.2 | 0.3828π | 99.00 | 0 | 16.835 |
| b2 | ×1.2 | 0.3828π | 99.25 | 0 | 16.837 |
| b2 | ×1.2 | 0.3828π | 99.50 | 0 | 16.840 |
| b2 | ×1.2 | 0.3828π | 99.75 | 0 | 16.841 |
| b2 | ×1.2 | 0.3828π | 100.00 | 0 | 16.807 |
| b2 | ×1.2 | 0.3828π | 100.25 | 0 | 16.773 |
| b2 | ×1.2 | 0.3828π | 100.50 | 0 | 16.716 |
| b2 | ×1.2 | 0.3828π | 100.75 | 0 | 16.698 |
| b2 | ×1.2 | 0.3828π | 101.00 | 0 | 16.675 |

b2 grid residual (this job): max adjacent Δ 0.059 VA per burst step, 0.002 VA per phase step; half-step estimate 16.842 + 0.030 = **16.872 VA**.

b2 worst **16.842 VA** (C ×1.2, φ_AC 0.3672π, burst 99.75 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.030
- R10-F-b2: 16.842

_job 29-F-b2-10b-fine-b: 1430 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-30-F-b2-10b-fine-c.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.3906π | 97.00 | 0 | 16.798 |
| b2 | ×1.2 | 0.3906π | 97.25 | 0 | 16.802 |
| b2 | ×1.2 | 0.3906π | 97.50 | 0 | 16.808 |
| b2 | ×1.2 | 0.3906π | 97.75 | 0 | 16.811 |
| b2 | ×1.2 | 0.3906π | 98.00 | 0 | 16.816 |
| b2 | ×1.2 | 0.3906π | 98.25 | 0 | 16.819 |
| b2 | ×1.2 | 0.3906π | 98.50 | 0 | 16.823 |
| b2 | ×1.2 | 0.3906π | 98.75 | 0 | 16.825 |
| b2 | ×1.2 | 0.3906π | 99.00 | 0 | 16.829 |
| b2 | ×1.2 | 0.3906π | 99.25 | 0 | 16.831 |
| b2 | ×1.2 | 0.3906π | 99.50 | 0 | 16.833 |
| b2 | ×1.2 | 0.3906π | 99.75 | 0 | 16.835 |
| b2 | ×1.2 | 0.3906π | 100.00 | 0 | 16.801 |
| b2 | ×1.2 | 0.3906π | 100.25 | 0 | 16.767 |
| b2 | ×1.2 | 0.3906π | 100.50 | 0 | 16.710 |
| b2 | ×1.2 | 0.3906π | 100.75 | 0 | 16.693 |
| b2 | ×1.2 | 0.3906π | 101.00 | 0 | 16.670 |
| b2 | ×1.2 | 0.3984π | 97.00 | 0 | 16.792 |
| b2 | ×1.2 | 0.3984π | 97.25 | 0 | 16.795 |
| b2 | ×1.2 | 0.3984π | 97.50 | 0 | 16.801 |
| b2 | ×1.2 | 0.3984π | 97.75 | 0 | 16.804 |
| b2 | ×1.2 | 0.3984π | 98.00 | 0 | 16.810 |
| b2 | ×1.2 | 0.3984π | 98.25 | 0 | 16.812 |
| b2 | ×1.2 | 0.3984π | 98.50 | 0 | 16.817 |
| b2 | ×1.2 | 0.3984π | 98.75 | 0 | 16.819 |
| b2 | ×1.2 | 0.3984π | 99.00 | 0 | 16.822 |
| b2 | ×1.2 | 0.3984π | 99.25 | 0 | 16.824 |
| b2 | ×1.2 | 0.3984π | 99.50 | 0 | 16.826 |
| b2 | ×1.2 | 0.3984π | 99.75 | 0 | 16.828 |
| b2 | ×1.2 | 0.3984π | 100.00 | 0 | 16.794 |
| b2 | ×1.2 | 0.3984π | 100.25 | 0 | 16.760 |
| b2 | ×1.2 | 0.3984π | 100.50 | 0 | 16.703 |
| b2 | ×1.2 | 0.3984π | 100.75 | 0 | 16.686 |
| b2 | ×1.2 | 0.3984π | 101.00 | 0 | 16.664 |
| b2 | ×1.2 | 0.4063π | 97.00 | 0 | 16.780 |
| b2 | ×1.2 | 0.4063π | 97.25 | 0 | 16.783 |
| b2 | ×1.2 | 0.4063π | 97.50 | 0 | 16.790 |
| b2 | ×1.2 | 0.4063π | 97.75 | 0 | 16.793 |
| b2 | ×1.2 | 0.4063π | 98.00 | 0 | 16.798 |
| b2 | ×1.2 | 0.4063π | 98.25 | 0 | 16.801 |
| b2 | ×1.2 | 0.4063π | 98.50 | 0 | 16.805 |
| b2 | ×1.2 | 0.4063π | 98.75 | 0 | 16.807 |
| b2 | ×1.2 | 0.4063π | 99.00 | 0 | 16.810 |
| b2 | ×1.2 | 0.4063π | 99.25 | 0 | 16.812 |
| b2 | ×1.2 | 0.4063π | 99.50 | 0 | 16.815 |
| b2 | ×1.2 | 0.4063π | 99.75 | 0 | 16.816 |
| b2 | ×1.2 | 0.4063π | 100.00 | 0 | 16.782 |
| b2 | ×1.2 | 0.4063π | 100.25 | 0 | 16.748 |
| b2 | ×1.2 | 0.4063π | 100.50 | 0 | 16.692 |
| b2 | ×1.2 | 0.4063π | 100.75 | 0 | 16.676 |
| b2 | ×1.2 | 0.4063π | 101.00 | 0 | 16.654 |

b2 grid residual (this job): max adjacent Δ 0.057 VA per burst step, 0.012 VA per phase step; half-step estimate 16.835 + 0.034 = **16.869 VA**.

b2 worst **16.835 VA** (C ×1.2, φ_AC 0.3906π, burst 99.75 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.034
- R10-F-b2: 16.835

_job 30-F-b2-10b-fine-c: 1424 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-31-F-b3-10b.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: F.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b3 (floor 15.94 V) | ×0.8 | 0.000π | 40.00 | – | 5.872 |
| b3 (floor 15.94 V) | ×0.8 | 0.000π | 80.00 | – | 5.872 |
| b3 (floor 15.94 V) | ×0.8 | 0.000π | 120.00 | – | 5.872 |
| b3 (floor 15.94 V) | ×0.8 | 0.125π | 40.00 | – | 5.755 |
| b3 (floor 15.94 V) | ×0.8 | 0.125π | 80.00 | – | 5.755 |
| b3 (floor 15.94 V) | ×0.8 | 0.125π | 120.00 | – | 5.755 |
| b3 (floor 15.94 V) | ×0.8 | 0.250π | 40.00 | – | 5.818 |
| b3 (floor 15.94 V) | ×0.8 | 0.250π | 80.00 | – | 5.818 |
| b3 (floor 15.94 V) | ×0.8 | 0.250π | 120.00 | – | 5.818 |
| b3 (floor 15.94 V) | ×0.8 | 0.375π | 40.00 | – | 6.145 |
| b3 (floor 15.94 V) | ×0.8 | 0.375π | 80.00 | – | 6.145 |
| b3 (floor 15.94 V) | ×0.8 | 0.375π | 120.00 | – | 6.145 |
| b3 (floor 15.94 V) | ×0.8 | 0.500π | 40.00 | – | 6.858 |
| b3 (floor 15.94 V) | ×0.8 | 0.500π | 80.00 | – | 6.857 |
| b3 (floor 15.94 V) | ×0.8 | 0.500π | 120.00 | – | 6.857 |
| b3 (floor 15.94 V) | ×0.8 | 0.625π | 40.00 | – | 7.921 |
| b3 (floor 15.94 V) | ×0.8 | 0.625π | 80.00 | – | 7.921 |
| b3 (floor 15.94 V) | ×0.8 | 0.625π | 120.00 | – | 7.921 |
| b3 (floor 15.94 V) | ×0.8 | 0.750π | 40.00 | – | 8.076 |
| b3 (floor 15.94 V) | ×0.8 | 0.750π | 80.00 | – | 8.077 |
| b3 (floor 15.94 V) | ×0.8 | 0.750π | 120.00 | – | 8.076 |
| b3 (floor 15.94 V) | ×0.8 | 0.875π | 40.00 | – | 6.746 |
| b3 (floor 15.94 V) | ×0.8 | 0.875π | 80.00 | – | 6.746 |
| b3 (floor 15.94 V) | ×0.8 | 0.875π | 120.00 | – | 6.746 |
| b3 (floor 15.94 V) | ×1.2 | 0.000π | 40.00 | – | 7.101 |
| b3 (floor 15.94 V) | ×1.2 | 0.000π | 80.00 | – | 7.101 |
| b3 (floor 15.94 V) | ×1.2 | 0.000π | 120.00 | – | 7.101 |
| b3 (floor 15.94 V) | ×1.2 | 0.125π | 40.00 | – | 6.751 |
| b3 (floor 15.94 V) | ×1.2 | 0.125π | 80.00 | – | 6.751 |
| b3 (floor 15.94 V) | ×1.2 | 0.125π | 120.00 | – | 6.751 |
| b3 (floor 15.94 V) | ×1.2 | 0.250π | 40.00 | – | 6.879 |
| b3 (floor 15.94 V) | ×1.2 | 0.250π | 80.00 | – | 6.878 |
| b3 (floor 15.94 V) | ×1.2 | 0.250π | 120.00 | – | 6.878 |
| b3 (floor 15.94 V) | ×1.2 | 0.375π | 40.00 | – | 7.386 |
| b3 (floor 15.94 V) | ×1.2 | 0.375π | 80.00 | – | 7.386 |
| b3 (floor 15.94 V) | ×1.2 | 0.375π | 120.00 | – | 7.386 |
| b3 (floor 15.94 V) | ×1.2 | 0.500π | 40.00 | – | 8.332 |
| b3 (floor 15.94 V) | ×1.2 | 0.500π | 80.00 | – | 8.331 |
| b3 (floor 15.94 V) | ×1.2 | 0.500π | 120.00 | – | 8.331 |
| b3 (floor 15.94 V) | ×1.2 | 0.625π | 40.00 | – | 9.588 |
| b3 (floor 15.94 V) | ×1.2 | 0.625π | 80.00 | – | 9.587 |
| b3 (floor 15.94 V) | ×1.2 | 0.625π | 120.00 | – | 9.587 |
| b3 (floor 15.94 V) | ×1.2 | 0.750π | 40.00 | – | 9.865 |
| b3 (floor 15.94 V) | ×1.2 | 0.750π | 80.00 | – | 9.865 |
| b3 (floor 15.94 V) | ×1.2 | 0.750π | 120.00 | – | 9.865 |
| b3 (floor 15.94 V) | ×1.2 | 0.875π | 40.00 | – | 8.398 |
| b3 (floor 15.94 V) | ×1.2 | 0.875π | 80.00 | – | 8.398 |
| b3 (floor 15.94 V) | ×1.2 | 0.875π | 120.00 | – | 8.398 |

b3 worst **9.865 VA** (C ×1.2, φ_AC 0.7500π, burst 80.00 ms, o 0 ms).

## Keys

- R10-F-b3: 9.865

_job 31-F-b3-10b: 909 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-32-D-10b-H123.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| H: **rev 10b AC return: gap = delay min 398 ms, island POR at t_en + 1.30 s** | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| 1: rev 10b partial-delay gap 10 ms (LINE_Q low < t_full), W 794 ms, full 3 ms inrush, island off | 794 ms | 3.22629 | +23.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |
| 2: rev 10b partial-delay gap 30 ms (LINE_Q low < t_full), W 794 ms, full 3 ms inrush, island off | 794 ms | 3.21454 | +35.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |
| 3: rev 10b partial-delay gap 60 ms (LINE_Q low < t_full), W 794 ms, full 3 ms inrush, island off | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |

## Keys

- R10-D-H: 3.20813
- R10-D-1: 3.22629
- R10-D-2: 3.21454
- R10-D-3: 3.20813

_job 32-D-10b-H123: 865 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

<!-- r10-33-D-10b-456.md -->

# H-VA-FAULT plan rev 10 numbers (va_rev10.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.30 W, RILIM 64.9 k, I_OS max 459.1 mA. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 11730 runs at (33.0, 0.5, 0.8, 0.95), stage B 648 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| 4: rev 10b partial-delay gap 100 ms (LINE_Q low < t_full), W 794 ms, full 3 ms inrush, island off | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| 5: rev 10b partial-delay gap 150 ms (LINE_Q low < t_full), W 794 ms, full 3 ms inrush, island off | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |
| 6: rev 10b partial-delay gap 200 ms (LINE_Q low < t_full), W 794 ms, full 3 ms inrush, island off | 794 ms | 3.20813 | +41.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 138.0 ms, ψ 4 ms |

## Keys

- R10-D-4: 3.20813
- R10-D-5: 3.20813
- R10-D-6: 3.20813

_job 33-D-10b-456: 664 s on 4 cores, commit 037657d, run https://github.com/sslivins/thermostat/actions/runs/49439606051_

