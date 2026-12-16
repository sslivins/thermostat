# Gate 2a delta round 4 models (round4.py)

Calculations, not measurements. Python 3.12.16, 400 steps/cycle, 60 Hz, F1 FST T 0.25 A (0034.3111).

## 1. O18: residual R_S feed during crowbar clearing, full envelope (finding 1)

Correction. The fired crowbar shorts node N (after F1, ahead of TCO1/R_S) through R_CB 0.5 ohm and V0 = 2 x 0.95 + 1.6 = 3.5 V; **R_S stays in parallel with it**, so R_S keeps a residual feed v_N = (e/R_th + s V0/R_CB) / (1/R_th + 1/R_CB + 1/R_b) until F1 clears. The round-3 "R_S carries 0 (bypassed)" column and the P-FUSE sentence "R_S carries no current after the fire" are withdrawn.

Circuit: e = sqrt2 V sin, R_th = R_src + R_F1, R_b = R_S + R_fault (R_fault is everything downstream of R_S: main bridge drops and C_bulk taken as 0 V, which maximises the R_S current for a given v_N; an open fault is R_fault = 1e9). Pre-fire v_N = e R_b/(R_th + R_b); the gate fires when |v_N| >= V_FIRE and latches until the crowbar current reaches 0 (each half-cycle). Modes: full (healthy crowbar), half (one crowbar diode open: conducts one polarity only), nofire (SCR/gate open, Q_H short, sense open or comparator stuck OK: latent single fault, F1 alone). Sweep: 6 supplies x R_src (0.5, 4.0, 5.7) x R_F1 (0.0, 0.84, 1.05, 2.6, 5.2) x V_FIRE (9.0, 12.0) x R_fault (0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0) + open x R_S 7.79/8.61 ohm x 3 modes. F1 clearing: max pre-arcing time by the IEC 60127-2 sheet-3 gates on the F1 rms (10 In 0.30 s, 4 In 3 s, 2.75 In 10 s, 2.1 In 120 s, below 2.1 In no guarantee) + 10 ms arcing [E]. The rms is taken over the steady periodic waveform [E: the gates are thermal and the times are >= 18 cycles]. E_res = P_RS x t_clear,max.

8640 cases.

### 1a. Crowbar fired: residual R_S power, F1 current and clearing time (worst per supply and mode)

Only cases where the crowbar fires (the replica has tripped; before the trip the 1.4 W body-filtered bound of round3 2a holds). Worst E_res = P_RS x t_clear,max over all R_src, R_F1, V_FIRE, R_fault and R_S.

| Supply | Mode | Max P_RS W (I_F1 x In, t_clear s) | Min I_F1 x In (t_clear s) | Max E_res J (P_RS W, x In, t s) | Body-filtered bound 1.4 + min(P, E/tau_r) W |
|---|---|---|---|---|---|
| 17.5 VAC | full | 13.41 (59.7, 0.31) | 4.52 (3.01) | 12.3 (4.09, 7.5, 3.01) | 2.63 |
| 17.5 VAC | half | 24.06 (42.6, 0.31) | 3.55 (10.01) | 42.5 (4.24, 3.9, 10.01) | 5.64 |
| 20.0 VAC | full | 16.64 (70.1, 0.31) | 5.50 (3.01) | 12.5 (4.14, 6.6, 3.01) | 2.65 |
| 20.0 VAC | half | 30.99 (50.0, 0.31) | 4.18 (3.01) | 35.2 (11.70, 10.0, 3.01) | 4.92 |
| 24.0 VAC | full | 22.62 (86.7, 0.31) | 7.12 (3.01) | 11.3 (3.75, 7.1, 3.01) | 2.53 |
| 24.0 VAC | half | 43.96 (61.8, 0.31) | 5.17 (3.01) | 38.4 (12.77, 9.6, 3.01) | 5.24 |
| 26.4 VAC | full | 26.69 (96.6, 0.31) | 8.04 (3.01) | 10.7 (3.57, 8.0, 3.01) | 2.47 |
| 26.4 VAC | half | 52.84 (68.9, 0.31) | 5.77 (3.01) | 36.9 (12.27, 8.8, 3.01) | 5.09 |
| 30.0 VAC | full | 33.44 (111.5, 0.31) | 9.37 (3.01) | 10.4 (3.47, 9.4, 3.01) | 2.44 |
| 30.0 VAC | half | 67.73 (79.5, 0.31) | 6.66 (3.01) | 45.7 (15.17, 10.0, 3.01) | 5.97 |
| 33.0 VAC | full | 39.69 (123.9, 0.31) | 10.46 (0.31) | 12.3 (39.69, 123.9, 0.31) | 2.63 |
| 33.0 VAC | half | 81.56 (88.3, 0.31) | 7.41 (3.01) | 41.7 (13.87, 8.9, 3.01) | 5.57 |

Worst fired case overall: 30.0 VAC / 5.7 ohm, F1 2.6 ohm, V_FIRE 12.0 V, R_fault 0 ohm, R_S 8.61, half: P_RS 15.17 W, I_F1 2.499 A (10.0 In), **E_res <= 45.7 J**, body-filtered bound **<= 5.97 W** (increment E_res/tau_r, valid while tau_b >= tau_r, the measured premise of round3 2a).
Fired cases with F1 below 2.1 In (no clearing guarantee): **0**. A fired crowbar always draws >= 2.1 In over the supported range, so the fired path always ends in an F1 clear within the gate time.

### 1b. Peak currents and stress (F1 0 ohm gives the peaks)

| Supply | Source ohm | Peak I_F1 A | Peak SCR A | SCR I^2t per half-cycle A^2s | Half-cycles to the 0.31 s gate | Prospective F1 rms A (vs FST breaking capacity 35 A [verify]) |
|---|---|---|---|---|---|---|
| 17.5 VAC | 0.5 | 22.13 | 21.25 | 1.73 | 38 | 15.02 |
| 20.0 VAC | 0.5 | 25.77 | 24.78 | 2.38 | 38 | 17.60 |
| 24.0 VAC | 0.5 | 31.61 | 30.44 | 3.63 | 38 | 21.72 |
| 26.4 VAC | 0.5 | 35.10 | 33.84 | 4.52 | 38 | 24.19 |
| 30.0 VAC | 0.5 | 40.35 | 38.93 | 6.02 | 38 | 27.90 |
| 33.0 VAC | 0.5 | 44.73 | 43.17 | 7.44 | 38 | 31.00 |

TS820-600B I_TSM 73 A and I^2t 24.5 A^2s (DS2118) are **non-repetitive** ratings; a fired crowbar repeats every half-cycle until F1 clears (up to 37 half-cycles at >= 10 In, 361 at the 3 s gate). The SCR and D22-D25 (MBRS2H100 I_FSM [verify]) are therefore **not claimed to survive** a clearing event. Their failure modes are inside the envelope: short = a line short ahead of R_S through R_CB (fail-safe, F1 clears, same current class as the full-wave rows); open = the half or nofire rows. 0.238 A^2s is the FST T 0.25 A **typical melting** I^2t at 10 In, not a total clearing I^2t; the maker's maximum total clearing I^2t and breaking capacity at <= 33 VAC stay in H-RS.

### 1c. Latent crowbar (nofire) and the conservative envelope over all paths

| Supply | P_RS W at max E (clearing cases) | at I_F1 x In | t_clear,max s | E J | Max P_RS with no clearing guarantee (< 2.1 In) W |
|---|---|---|---|---|---|
| 17.5 VAC | 3.96 | 2.71 | 120.01 | 475.0 | 2.31 |
| 20.0 VAC | 3.97 | 2.72 | 120.01 | 476.6 | 2.04 |
| 24.0 VAC | 3.93 | 2.70 | 120.01 | 472.0 | 2.31 |
| 26.4 VAC | 3.55 | 2.57 | 120.01 | 426.1 | 2.26 |
| 30.0 VAC | 4.06 | 2.75 | 120.01 | 486.7 | 0.00 |
| 33.0 VAC | 3.92 | 2.70 | 120.01 | 470.4 | 0.00 |

Analytic envelope (any path, any mode): pointwise |i_RS| <= |i_F1| (the crowbar and R_S currents share the sign of v_N), so **P_RS <= R_S,max x I_F1,rms^2** and the F1 gate bounds the time:

| I_F1 band | P_RS bound W | Time bound s | Energy bound J | Maker data |
|---|---|---|---|---|
| 0.0-2.1 In | 2.37 | none | indefinite: TCO1 domain (section 2) | < P40 5 W |
| 2.1-2.75 In | 4.07 | 120.01 | 488 | < P40 5 W |
| 2.75-4.0 In | 8.61 | 10.01 | 86 | <= 10 x P40 for 5 s (50 W / 250 J, doc 28909) |
| 4.0-10.0 In | 53.81 | 3.01 | 162 | <= 10 x P40 for 5 s (50 W / 250 J, doc 28909) |
| >= 10 In | <= V^2/R_S,min = 139.8 | 0.31 | 43 | UL 1412 fusing ~45 W 3-22 s, 120 W 0.5-7 s |

Swept no-clearing maximum: 2.31 W (analytic 2.37 W at 2.1 In, R_S +5 %). The 4-10 In row (53.8 W x 3 s = 161 J) is the latent-crowbar double fault only: with the crowbar healthy the replica trips first (t = tau ln(P/(P - 1.4)) = 0.26 s at 53.8 W) and the fired rows of 1a apply.


## 2. TCO1 coupling window: no nuisance vs safe-or-open, with lag and afterheat (finding 1)

Definitions (all measured at P-RS (f); the numbers below are a **three-node estimate [E]**, not credited): k_T = steady TCO1 rise per W of R_S power = f x theta_S, where f = TCO1 rise / R_S surface rise at steady; tau_T = TCO1 lag; theta_cs = core-to-surface (afterheat source). Model: core C 0.4 J/K -> 3.0 K/W -> surface C 1.8 J/K -> ambient (total theta_S 40.0 K/W incl. the TCO1 path); surface -> TCO1 (theta_ST set by f, TCO1 -> ambient 200.0 K/W, C_T set by tau_T). TCO1 opens at Tf (upper tolerance end, the slow case); after opening (or after F1 clears) the run continues 900 s so the afterheat peak is captured. Plastic (TP-PL1/PL2) is heated only through the R_S surface, the sleeve and the board, so T_pl <= max over time of T_core (passive, conservative); measured rho_pl replaces this.

**No-nuisance condition:** 45 deg C + k_T x 0.75 W <= Th (Th = Tf - 25 K [E]). **Safe-or-open condition:** for every sustained profile, max T_S and max T_core (incl. lag and afterheat) stay inside the qualified limits; the required limits are what the rows print.

Profiles A-C and F are sustained (seconds to indefinite): TCO1 governs them. D and E (latent crowbar only) last <= 3 s, faster than any thermal link: R_S energy and the maker's short-time overload rating govern them, so they are listed separately.

| Tf | f | k_T K/W | No nuisance (45 + k_T x 0.75 <= Th) | tau_T s | TCO-governed (A-C, F): worst T_S deg C (profile, T_a, pre) | worst T_core deg C | Energy-governed (D, E): worst T_S / T_core deg C | A opens at 5 / 45 deg C |
|---|---|---|---|---|---|---|---|---|
| 98 | 0.80 | 32 | yes | 5 | 125 (C, 5, evolving) | 150 | 163 / 275 | closed / open |
| 98 | 0.80 | 32 | yes | 20 | 130 (B, 5, evolving) | 150 | 163 / 275 | closed / open |
| 98 | 0.80 | 32 | yes | 60 | 145 (B, 45, normal) | 156 | 165 / 275 | closed / open |
| 98 | 0.90 | 36 | yes | 5 | 119 (C, 5, evolving) | 150 | 158 / 271 | closed / open |
| 98 | 0.90 | 36 | yes | 20 | 123 (C, 5, evolving) | 150 | 161 / 275 | closed / open |
| 98 | 0.90 | 36 | yes | 60 | 131 (B, 45, normal) | 150 | 161 / 275 | closed / open |
| 98 | 0.95 | 38 | **no** | 5 | 111 (C, 5, evolving) | 132 | 137 / 250 | closed / open |
| 98 | 0.95 | 38 | **no** | 20 | 118 (C, 5, evolving) | 141 | 158 / 274 | closed / open |
| 98 | 0.95 | 38 | **no** | 60 | 121 (C, 5, evolving) | 144 | 157 / 274 | closed / open |
| 110 | 0.80 | 32 | yes | 5 | 138 (B, 5, evolving) | 150 | 163 / 275 | closed / open |
| 110 | 0.80 | 32 | yes | 20 | 142 (B, 5, evolving) | 156 | 163 / 275 | closed / open |
| 110 | 0.80 | 32 | yes | 60 | 156 (B, 45, normal) | 168 | 179 / 288 | closed / open |
| 110 | 0.90 | 36 | yes | 5 | 124 (B, 5, evolving) | 150 | 162 / 275 | closed / open |
| 110 | 0.90 | 36 | yes | 20 | 131 (B, 45, normal) | 150 | 161 / 275 | closed / open |
| 110 | 0.90 | 36 | yes | 60 | 141 (B, 45, normal) | 153 | 167 / 275 | closed / open |
| 110 | 0.95 | 38 | yes | 5 | 122 (C, 5, evolving) | 150 | 159 / 275 | closed / open |
| 110 | 0.95 | 38 | yes | 20 | 125 (B, 45, normal) | 150 | 158 / 274 | closed / open |
| 110 | 0.95 | 38 | yes | 60 | 127 (C, 45, evolving) | 150 | 160 / 274 | closed / open |

### 2b. Lag and afterheat per profile (Tf 98 deg C, f 0.90, tau_T 20 s)

| Profile | T_a | Pre-state | TCO1 opens at s | Max T_S deg C | Max T_core deg C | Max T_TCO deg C (overshoot past Tf) |
|---|---|---|---|---|---|---|
| A latent crowbar, F1 < 2.1 In, indefinite | 5 | normal (0.75 W) | - | 100 | 107 | 90 |
| A latent crowbar, F1 < 2.1 In, indefinite | 5 | evolving (2.37 W) | - | 100 | 107 | 90 |
| B latent, 2.1-2.75 In, 4.07 W <= 120 s | 5 | normal (0.75 W) | 117.5 | 118 | 129 | 100 |
| B latent, 2.1-2.75 In, 4.07 W <= 120 s | 5 | evolving (2.37 W) | 30.6 | 117 | 128 | 99 |
| C latent, 2.75-4 In, 8.61 W <= 10 s | 5 | normal (0.75 W) | - | 65 | 86 | 46 |
| C latent, 2.75-4 In, 8.61 W <= 10 s | 5 | evolving (2.37 W) | 15.4 | 123 | 145 | 99 |
| D latent, 4-10 In, 53.8 W <= 3 s | 5 | normal (0.75 W) | - | 99 | 211 | 63 |
| D latent, 4-10 In, 53.8 W <= 3 s | 5 | evolving (2.37 W) | 5.2 | 161 | 275 | 115 |
| E latent, >= 10 In, 139.8 W <= 0.31 s | 5 | normal (0.75 W) | - | 52 | 133 | 39 |
| E latent, >= 10 In, 139.8 W <= 0.31 s | 5 | evolving (2.37 W) | - | 115 | 201 | 94 |
| F crowbar fired, worst residual 15.2 W x 3.01 s (section 1a) | 5 | normal (0.75 W) | - | 52 | 84 | 39 |
| F crowbar fired, worst residual 15.2 W x 3.01 s (section 1a) | 5 | evolving (1.40 W) | - | 77 | 110 | 61 |
| A latent crowbar, F1 < 2.1 In, indefinite | 45 | normal (0.75 W) | 90.5 | 110 | 116 | 99 |
| A latent crowbar, F1 < 2.1 In, indefinite | 45 | evolving (1.46 W) | 9.1 | 106 | 113 | 98 |
| B latent, 2.1-2.75 In, 4.07 W <= 120 s | 45 | normal (0.75 W) | 46.1 | 120 | 131 | 102 |
| B latent, 2.1-2.75 In, 4.07 W <= 120 s | 45 | evolving (1.46 W) | 5.5 | 109 | 119 | 99 |
| C latent, 2.75-4 In, 8.61 W <= 10 s | 45 | normal (0.75 W) | - | 105 | 126 | 86 |
| C latent, 2.75-4 In, 8.61 W <= 10 s | 45 | evolving (1.46 W) | 3.5 | 113 | 133 | 100 |
| D latent, 4-10 In, 53.8 W <= 3 s | 45 | normal (0.75 W) | 16.5 | 139 | 251 | 103 |
| D latent, 4-10 In, 53.8 W <= 3 s | 45 | evolving (1.46 W) | 1.6 | 136 | 230 | 111 |
| E latent, >= 10 In, 139.8 W <= 0.31 s | 45 | normal (0.75 W) | - | 92 | 173 | 79 |
| E latent, >= 10 In, 139.8 W <= 0.31 s | 45 | evolving (1.46 W) | 1.5 | 119 | 202 | 103 |
| F crowbar fired, worst residual 15.2 W x 3.01 s (section 1a) | 45 | normal (0.75 W) | - | 92 | 124 | 79 |
| F crowbar fired, worst residual 15.2 W x 3.01 s (section 1a) | 45 | evolving (1.40 W) | 6.2 | 117 | 150 | 101 |

Profile A at 5 deg C with f <= 0.90: TCO1 may stay closed (5 + k_T x 2.37 < Tf); that is the **safe** branch, since then T_S,ss = 5 + 40 x 2.37 = 100 deg C and T_core 107 deg C [E], below the opening-branch peaks at 45 deg C. So the reviewer's 39.2 K/W 'must open' figure is not a requirement: the requirement is safe-or-open, and the non-opening steady state is bounded by T_T < Tf.

Profiles D and E are faster than any thermal link (tau_T >= 5 s): their bound is energy, not TCO1. With a healthy crowbar they do not occur (the replica trips first, profile F).

### 2a. Window (estimate)

| Tf | Feasible f (no nuisance) | k_T window K/W | TCO-governed: required T_S limit (worst, tau_T 5-60 s) | required T_core limit | Energy-governed D/E: T_S / T_core |
|---|---|---|---|---|---|
| 98 | 0.80, 0.90 | <= 37.3 (lower end: none needed, safe branch) | 145 deg C | 156 deg C | 165 / 275 deg C |
| 110 | 0.80, 0.90, 0.95 | <= 53.3 (lower end: none needed, safe branch) | 156 deg C | 168 deg C | 179 / 288 deg C |

The plastic is not in contact with the core: it is heated by the R_S surface and sleeve (TP-PL1, TP-PL2) and by the board through the leads (TP-PL3 at the J2 housing). T_pl <= max T_S is the surface-path estimate; the lead path is bounded by T_core only at the pad. Required material rating = the TCO-governed T_S column (and the D/E surface peak if the latent double fault is to be covered); measured rho_pl at TP-PL1/PL2 replaces these.

## 3. L5 consolidated cases (finding 2)

Same corner and model as round3 1 (17.5 VAC / 4.0 ohm, F1 5.20 ohm, C_bulk -20 %, R_S +5 %, 400 steps/cycle, 24 phases, tau_thr 0.2 ms, tau_f 1 ms, zero store: boost off, UI_CHG_INH held). Blocks are placed by their start offsets inside each 200 ms period (the pattern repeats, so every sliding 200 ms window holds the same blocks). Typical datasheet row currents (S31 v0.6 Table 5-5) and the tested patterns are **sensitivities**: real PPDU/DTIM timing closes in H-L5c, enforceability in H-L5a. C_VBR is the **effective** value: 470 uF (minimum) and 800 uF (1000 uF design -20 %).

### 3a. Awake with an empty store, legal patterns and the 2 x 6 ms bound (V_BR starts at V_LINE)

| Set point | Row | Pattern | C_VBR eff | Worst bus margin V (phase) | Min V_BR V (phase, basis) | Pass |
|---|---|---|---|---|---|---|
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 5 ms | 470 uF | +0.963 (18) | 2.969 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 5 ms | 800 uF | +0.965 (19) | 3.110 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | +0.915 (18) | 2.969 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | +0.915 (18) | 3.110 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 6 ms (one PPDU) | 470 uF | +0.781 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 6 ms (one PPDU) | 800 uF | +0.781 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | +0.781 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | +0.781 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | +0.753 (5) | 2.931 (18, LED-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | +0.753 (5) | 3.089 (18, LED-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 95 ms apart | 470 uF | +0.780 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 95 ms apart | 800 uF | +0.780 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 470 uF | +0.739 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 800 uF | +0.739 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 1 x 5 ms | 470 uF | +0.913 (18) | 2.969 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 1 x 5 ms | 800 uF | +0.913 (18) | 3.110 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | +0.860 (18) | 2.969 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | +0.865 (18) | 3.110 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 1 x 6 ms (one PPDU) | 470 uF | +0.736 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 1 x 6 ms (one PPDU) | 800 uF | +0.736 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | +0.736 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | +0.736 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | +0.709 (5) | 2.931 (18, LED-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | +0.709 (17) | 3.088 (18, LED-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 95 ms apart | 470 uF | +0.735 (5) | 2.902 (0, LED-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 95 ms apart | 800 uF | +0.735 (5) | 3.072 (0, bus-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 470 uF | +0.688 (19) | 2.902 (0, LED-side) | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 800 uF | +0.688 (7) | 3.072 (0, bus-side) | pass |
| 1.300 W | BLE 20 dBm row | 1 x 5 ms | 470 uF | +0.774 (18) | 2.969 (0, bus-side) | pass |
| 1.300 W | BLE 20 dBm row | 1 x 5 ms | 800 uF | +0.777 (18) | 3.110 (0, bus-side) | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | +0.720 (18) | 2.969 (0, bus-side) | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | +0.723 (18) | 3.110 (0, bus-side) | pass |
| 1.300 W | BLE 20 dBm row | 1 x 6 ms (one PPDU) | 470 uF | +0.581 (7) | 2.855 (7, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 1 x 6 ms (one PPDU) | 800 uF | +0.581 (7) | 3.047 (7, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | +0.581 (7) | 2.855 (7, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | +0.581 (7) | 3.047 (7, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | +0.536 (7) | 2.829 (18, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | +0.536 (7) | 3.034 (18, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 95 ms apart | 470 uF | +0.580 (7) | 2.855 (7, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 95 ms apart | 800 uF | +0.580 (7) | 3.047 (7, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 470 uF | +0.510 (19) | 2.815 (18, LED-side) | pass |
| 1.300 W | BLE 20 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 800 uF | +0.511 (7) | 3.026 (18, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 5 ms | 470 uF | +0.960 (18) | 2.969 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 5 ms | 800 uF | +0.965 (18) | 3.110 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | +0.914 (18) | 2.969 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | +0.918 (18) | 3.110 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 6 ms (one PPDU) | 470 uF | +0.800 (5) | 2.901 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 1 x 6 ms (one PPDU) | 800 uF | +0.800 (5) | 3.072 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | +0.800 (5) | 2.901 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | +0.800 (5) | 3.072 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | +0.771 (5) | 2.929 (18, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | +0.771 (17) | 3.088 (18, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 95 ms apart | 470 uF | +0.799 (5) | 2.901 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 95 ms apart | 800 uF | +0.799 (5) | 3.072 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 470 uF | +0.752 (7) | 2.901 (0, LED-side) | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 800 uF | +0.753 (7) | 3.072 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 1 x 5 ms | 470 uF | +0.912 (18) | 2.969 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 1 x 5 ms | 800 uF | +0.916 (18) | 3.110 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | +0.864 (18) | 2.969 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | +0.867 (18) | 3.110 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 1 x 6 ms (one PPDU) | 470 uF | +0.752 (7) | 2.901 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 1 x 6 ms (one PPDU) | 800 uF | +0.752 (7) | 3.072 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | +0.752 (7) | 2.901 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | +0.752 (7) | 3.072 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | +0.711 (7) | 2.906 (7, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | +0.711 (7) | 3.076 (7, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 95 ms apart | 470 uF | +0.751 (7) | 2.901 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 95 ms apart | 800 uF | +0.751 (7) | 3.072 (0, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 470 uF | +0.688 (7) | 2.888 (7, LED-side) | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 800 uF | +0.688 (7) | 3.066 (7, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 1 x 5 ms | 470 uF | +0.782 (18) | 2.969 (0, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 1 x 5 ms | 800 uF | +0.782 (18) | 3.110 (0, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | +0.741 (18) | 2.969 (0, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | +0.741 (18) | 3.110 (0, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 1 x 6 ms (one PPDU) | 470 uF | +0.582 (7) | 2.840 (7, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 1 x 6 ms (one PPDU) | 800 uF | +0.582 (7) | 3.039 (7, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | +0.582 (7) | 2.840 (7, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | +0.582 (7) | 3.039 (7, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | +0.536 (7) | 2.808 (18, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | +0.536 (19) | 3.022 (18, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 95 ms apart | 470 uF | +0.581 (7) | 2.840 (6, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 95 ms apart | 800 uF | +0.581 (7) | 3.039 (7, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 470 uF | +0.510 (7) | 2.796 (18, LED-side) | pass |
| 1.232 W | BLE 20 dBm row | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | 800 uF | +0.511 (7) | 3.016 (18, LED-side) | pass |

Worst legal pattern (bus margin V / min V_BR V): 1.232 W, 470 uF: +0.536 / 2.808; 1.232 W, 800 uF: +0.536 / 3.022; 1.300 W, 470 uF: +0.536 / 2.829; 1.300 W, 800 uF: +0.536 / 3.034.

### 3b. Wake with the store empty and V_BR = 0 (C_VBR discharged), radio blocks from the wake instant

Branch U90 enabled at wake (t = 0); the throttle charges C_VBR from 0 V; the backlight is enabled only at t_LED (FW-L5-WAKE); radio blocks run from the Radio-from time at every phase (0 = from the wake instant, the round-4 draft; 100 ms = FW-L5-WAKE radio quiet until t_LED). Pass = no shed at any time, V_BR >= 3.00 V at t_LED and V_BR >= 2.70 V after it.

| Set point | Row | Pattern | C_VBR eff | t_LED ms | Radio from ms | Min V_BR at t_LED V | Worst bus margin V | Min V_BR after t_LED V | Pass |
|---|---|---|---|---|---|---|---|---|---|
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.757 | 3.001 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.915 | 3.001 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.251 | 3.128 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.915 | 3.128 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.251 | 3.186 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.909 | 3.186 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.488 | 2.931 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.781 | 2.931 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.093 | 3.089 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.781 | 3.089 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.093 | 3.161 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.781 | 3.161 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.705 | 3.001 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.860 | 3.001 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.197 | 3.128 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.865 | 3.128 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.197 | 3.186 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.865 | 3.186 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.425 | 2.931 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.736 | 2.931 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.030 | 3.089 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.736 | 3.089 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.030 | 3.161 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.736 | 3.161 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.559 | 3.001 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.720 | 3.001 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.047 | 3.128 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.723 | 3.128 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.047 | 3.186 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.725 | 3.186 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.253 | 2.855 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.581 | 2.855 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 0 | 2.595 | -0.144 | 3.047 | **FAIL** |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.581 | 3.047 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 1.730 | -0.144 | 3.134 | **FAIL** |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.581 | 3.134 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.739 | 2.999 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.914 | 2.999 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.384 | 3.127 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.918 | 3.127 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.384 | 3.185 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.893 | 3.185 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.469 | 2.929 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.800 | 2.929 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.211 | 3.088 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.800 | 3.088 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.211 | 3.160 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.800 | 3.160 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.686 | 2.999 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.864 | 2.999 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.329 | 3.127 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.867 | 3.127 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.329 | 3.185 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.867 | 3.185 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.406 | 2.929 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.752 | 2.929 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.148 | 3.088 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.752 | 3.088 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.148 | 3.160 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.752 | 3.160 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.540 | 2.999 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.741 | 2.999 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 0 | 3.300 | +0.182 | 3.127 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.741 | 3.127 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 3.300 | +0.182 | 3.185 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.741 | 3.185 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 0 | 3.300 | +0.234 | 2.840 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 100 | 100 | 3.300 | +0.582 | 2.840 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 0 | 2.434 | -0.025 | 3.039 | **FAIL** |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 100 | 100 | 3.300 | +0.582 | 3.039 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 0 | 1.623 | -0.025 | 3.128 | **FAIL** |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 100 | 100 | 3.300 | +0.582 | 3.128 | pass |

Result: with radio from the wake instant, BLE 6 + 4 ms at C_VBR >= 800 uF sheds (the full-allowance store charge leaves the bus with no headroom when the block lands). With the radio quiet until t_LED (**FW-L5-WAKE**: no TX, RX, scan or beacon listen until V_BR >= 3.00 V and t >= 100 ms after branch enable) every case passes.

Charge-time check: worst branch allowance during a BLE block at 1.232 W is 0.0 mA; outside blocks 147.4 mA. C_VBR 1200 uF (1000 uF +20 %) to 3.0 V at the outside-block current: 24 ms before block losses.

### 3c. Re-arm at minimum effective C (store >= V_CUT, boost holding V_BR)

LED input at V_SUP,min 2.919 V: 33.2 mA. Start after the 50 mV takeover undershoot [E]: 2.869 V; allowance to 2.70 V **0.169 V**.

| C_VBR eff | EN gap | Droop mV | V_BR min V | Margin V | Max EN gap for the allowance |
|---|---|---|---|---|---|
| 470 uF | 0.02 ms | 1.4 | 2.867 | +0.167 | 2.39 ms |
| 470 uF | 1 ms | 70.5 | 2.798 | +0.098 | 2.39 ms |
| 470 uF | 3 ms | 211.6 | 2.657 | -0.043 | 2.39 ms |
| 800 uF | 0.02 ms | 0.8 | 2.868 | +0.168 | 4.07 ms |
| 800 uF | 1 ms | 41.4 | 2.827 | +0.127 | 4.07 ms |
| 800 uF | 3 ms | 124.3 | 2.744 | +0.044 | 4.07 ms |

Spec: EN gap (boost and LED CTRL both low) <= 1 ms; 3 ms fails at 470 uF. Re-arm with the store below V_CUT (boost off) is the 3a/3b zero-store case: no shed is the pass, so no re-arm occurs.


## 4. Hold-up cell sensing: open cell, stale samples, repeated MODE = 1 (finding 3)

- Divider 249 k / 750 k, 100 nF at the ADC node. With the top floating (cell open) the node discharges through 750 k alone: **tau = 75 ms** (round 3 wrongly used 249 k || 750 k = 19 ms).
  - CHG_INH (Q_CELL open) dwell 150 ms before the admission sample: open-cell reading <= 0.365 V without leakage, <= **1.364 V** with 1 uA Q_CELL leakage into the node (x1.332) + 20 mV sense; READY needs >= 2.420 V -> margin +1.056 V.
  - CHG_INH (Q_CELL open) dwell 375 ms before the admission sample: open-cell reading <= 0.037 V without leakage, <= **1.036 V** with 1 uA Q_CELL leakage into the node (x1.332) + 20 mV sense; READY needs >= 2.420 V -> margin +1.384 V.
  - CHG_INH (Q_CELL open) dwell 400 ms before the admission sample: open-cell reading <= 0.032 V without leakage, <= **1.031 V** with 1 uA Q_CELL leakage into the node (x1.332) + 20 mV sense; READY needs >= 2.420 V -> margin +1.389 V.
  - CHG_INH (Q_CELL open) dwell 500 ms before the admission sample: open-cell reading <= 0.023 V without leakage, <= **1.022 V** with 1 uA Q_CELL leakage into the node (x1.332) + 20 mV sense; READY needs >= 2.420 V -> margin +1.398 V.
- Spec: admission dwell **>= 400 ms** (5.3 tau); P-VCELL2 passes on a reading **<= 1.10 V** (bounded not-ready), not 0 V. The 150 ms dwell of round 3 gave 0.50 V without leakage and is withdrawn.
- Healthy cell during the dwell: Q_CELL open, no charge current; the cell relaxes toward OCV (10 mV relaxation term already in the 30 mV admission budget). A longer dwell only reduces the relaxation error.
- Repeated MODE = 1: drain <= 0.13 V/s at FULL. One hold-up episode is bounded by HOLD_TRIP (1.666 s) and is the designed use of the floor reserve. **FW-CELL-MODE:** a second MODE = 1 episode that starts before a valid sample (MODE = 0 >= 100 ms, then a fresh CH10 sample) opens existing outputs at its start; every MODE = 1 episode now charges HOLD_TRIP (section 5: HOLD_TRIP charge = MODE = NOT RUN_ON_AC), so hardware clears ARM within 1.30-1.60 s of accumulated MODE = 1. Unobserved discharge is therefore <= one hold-up episode, <= 217 mV, which is what the floor 2.292 V is sized for.
- Cross-check expiry: |V_CELL - V_SUP| <= 60 mV taken in one ADS7953 scan (CH10 then CH2, <= 1 ms) with Q_CELL closed and MODE = 0 >= 100 ms. It stays valid while Q_CELL stays open with no MODE = 1 (the cell only leaks, <= 6.6 uV/s: <= 4 mV in 600 s), and expires on any MODE = 1 episode or after 600 s.

## 5. Output-safe path: TCO1 or F1 open with terminal AC still present (finding 1)

ACS (DEAD/LOWPK) and PFB sense the R/C terminals ahead of F1, so with terminal AC present they stay 'present'. The firmware cross-check (TS_R/TS_C peak >= 16 VAC) also sees terminal AC. The only detector of an internal supply-path opening is **PF on V_BUS** (13.5 V +-3 %, 13.10-13.91 V). Power-architecture section 5 defines AC_FAIL = DEAD v LOWPK v PF, but the round-3 truth table had 'AC present, PF low only: timer not started' (withdrawn). Gate 2a rule (no added part): **HOLD_TRIP charge = MODE = NOT RUN_ON_AC = NOT(AC_OK and PF_OK and PFB_OK)**, a strict superset of AC_FAIL v NOT PFB_OK under either reading of AC_FAIL.

Bus decay from the operating bus to PF max at constant draw (buck input power), C_bulk 330 uF +20 % (slowest):

| Supply | V_bus start V | Draw W | t to PF (13.91 V) s | Hardware bound: + HOLD_TRIP 1.60 s + 10 us + 3 ms | Firmware T_C_LOST path |
|---|---|---|---|---|---|
| 17.5 VAC | 23.1 | 0.25 [E] | 0.27 | **1.87 s** | 1.37 s |
| 17.5 VAC | 23.1 | 0.50 [E] | 0.14 | **1.74 s** | 1.24 s |
| 17.5 VAC | 23.1 | 1.00 [E] | 0.07 | **1.67 s** | 1.17 s |
| 24.0 VAC | 32.3 | 0.25 [E] | 0.68 | **2.28 s** | 1.78 s |
| 24.0 VAC | 32.3 | 0.50 [E] | 0.34 | **1.94 s** | 1.44 s |
| 24.0 VAC | 32.3 | 1.00 [E] | 0.17 | **1.77 s** | 1.27 s |
| 33.0 VAC | 45.1 | 0.25 [E] | 1.46 | **3.06 s** | 2.56 s |
| 33.0 VAC | 45.1 | 0.50 [E] | 0.73 | **2.33 s** | 1.83 s |
| 33.0 VAC | 45.1 | 1.00 [E] | 0.36 | **1.97 s** | 1.46 s |

Until PF the device runs normally on the decaying bus (supply and supervision intact, outputs under normal control), so the interval before PF is not an unsupervised state. After PF: Y1 opens in hardware <= 10 us (EN_Y on AC_FAIL), MODE = 1 (boost from the cell), HOLD_TRIP clears ARM in 1.30-1.60 s and V_DRV drops: all TPSI3050 outputs open (fail-open, no MCU). Firmware's T_C_LOST (1.0 s) all-off normally comes first. The crowbar does not fire (the replica decays with no R_S current). The external low-limit thermostat is outside this path and unaffected. Draw below 0.25 W lengthens the pre-PF interval only; the device is supervised throughout it.
