# Gate 2a delta round 5 models (round5.py)

Calculations, not measurements. Python 3.12.16, F1 FST T 0.25 A (0034.3111), seed 5.

## 1. O18: continuous worst case over the whole fault range (finding 1)

**Analytic envelope (operative, every path).** In every mode the crowbar current and the R_S current share the sign of v_N, so pointwise |i_RS| <= |i_F1| and **P_RS <= R_S,max x I_F1,rms^2**; also |v_N| <= |e|, so P_RS <= V^2/R_S,min. F1 clears by the IEC 60127-2 sheet-3 pre-arcing maxima on its rms, plus an arcing allowance T_ARC = 100 ms [E] (six half-cycles; the round-4 10 ms is withdrawn and no arcing time is credited as maker data; H-RS needs the maker's total clearing time and I^2t). The bound depends only on the band of I_F1, so it holds for every point of the continuous space and for any path between bands, including commanded-not-fired (replica tripped, |v_N| never reaches V_FIRE) and a crowbar that fails to fire. A fresh fuse is assumed in every band segment (a pre-warmed fuse clears sooner).

| Band (I_F1 / In) | P_RS bound W | Pre-arcing max s | + arcing s | Energy bound J | Reached by |
|---|---|---|---|---|---|
| A < 2.1 | 2.37 | none | - | indefinite (TCO1, section 2) | latent no-fire, commanded-not-fired |
| B 2.1-2.75 | 4.07 | 120.00 | 0.10 | 489 | latent, commanded-not-fired, half-wave |
| C 2.75-4.0 | 8.61 | 10.00 | 0.10 | 87 | latent, commanded-not-fired, half-wave |
| D 4.0-10.0 | 53.81 | 3.00 | 0.10 | 167 | latent, fired (residual), half-wave |
| E >= 10 | V^2/R_S,min = 139.8 | 0.30 | 0.10 | 56 | latent bolted (double fault) |

**Optimiser.** 7980 starts (7500 Latin-hypercube, seed 5, + 480 vertex seeds) over V 17.5-33.0 VAC, R_src 0.5-5.7, R_F1 0-5.2, V_FIRE 9-12 V, R_fault 0 / 0.01-1000 ohm (log) / open, R_S 7.79-8.61 ohm, three modes; then 54 Nelder-Mead refinements (120 iterations) from the best starts of each objective. 3000 steps per line cycle. It checks the envelope; it is not the bound.

| Objective | Mode | Optimum | Operating point |
|---|---|---|---|
| max residual energy, crowbar fired, J | full | **15.87** | 33.00 VAC, R_src 0.50, R_F1 0.00, V_FIRE 12.00, R_fault 0, R_S 7.79, full, fired; I_F1 30.972 A (123.89 In), P_RS 39.69 W, t 0.40 s |
| max residual energy, crowbar fired, J | half | **49.53** | 33.00 VAC, R_src 4.20, R_F1 5.20, V_FIRE 11.40, R_fault 0, R_S 8.61, half, fired; I_F1 2.500 A (10.00 In), P_RS 15.98 W, t 3.10 s |
| max energy with a clearing guarantee, J | full | **85.70** | 19.39 VAC, R_src 5.70, R_F1 5.20, V_FIRE 12.00, R_fault 0, R_S 8.49, full, not fired; I_F1 1.000 A (4.00 In), P_RS 8.49 W, t 10.10 s |
| max energy with a clearing guarantee, J | half | **85.64** | 19.38 VAC, R_src 5.70, R_F1 5.20, V_FIRE 12.00, R_fault 0, R_S 8.48, half, not fired; I_F1 1.000 A (4.00 In), P_RS 8.48 W, t 10.10 s |
| max energy with a clearing guarantee, J | nofire | **488.76** | 30.42 VAC, R_src 5.05, R_F1 4.71, V_FIRE 11.29, R_fault 25.9, R_S 8.61, nofire, not fired; I_F1 0.687 A (2.75 In), P_RS 4.07 W, t 120.10 s |
| max P_RS with no clearing guarantee (< 2.1 In), W | nofire | **2.37** | 25.80 VAC, R_src 0.97, R_F1 4.11, V_FIRE 10.84, R_fault 35.4, R_S 8.61, nofire, not fired; I_F1 0.525 A (2.10 In), P_RS 2.37 W, t inf s |
| max P_RS commanded-not-fired, W | full | **9.24** | 20.22 VAC, R_src 5.69, R_F1 5.09, V_FIRE 12.00, R_fault 0, R_S 7.79, full, not fired; I_F1 1.089 A (4.36 In), P_RS 9.24 W, t 3.10 s |
| min I_F1 when fired, x In | full | **4.89** | 17.50 VAC, R_src 5.70, R_F1 5.20, V_FIRE 12.00, R_fault 10, R_S 7.79, full, fired; I_F1 1.222 A (4.89 In), P_RS 0.65 W, t 3.10 s |
| min I_F1 when fired, x In | half | **3.55** | 17.50 VAC, R_src 5.70, R_F1 5.20, V_FIRE 12.00, R_fault open, R_S 7.79, half, fired; I_F1 0.888 A (3.55 In), P_RS 0.00 W, t 10.10 s |
**Fired-current minimum, firing-threshold seeded.** The circuit sees R_S and R_fault only as R_b = R_S + R_fault; the least fired F1 current is at R_b just above R_b* = V_FIRE R_th / (sqrt2 V - V_FIRE), where the crowbar fires at the line peak and conducts only the falling quarter-cycle. Seeded over V {17.5, 20, 26.4, 33} x R_th {0.5..10.9} x V_FIRE {9..12} x R_b/R_b* - 1 in {1e-5..10} plus open (R_th = R_src + R_F1 as one axis):

| mode | min I_F1 when fired | at V / R_th / V_FIRE / R_b (R_b*) | continuous optimiser | round-4 grid |
|---|---|---|---|---|
| full | **4.32 In** | 17.5 VAC / 10.9 ohm / 12.0 V / 10.260 (10.260) | 4.89 In | 4.52 In |
| half | **3.55 In** | 17.5 VAC / 10.9 ohm / 12.0 V / 1000.000 (10.260) | 3.55 In | 3.55 In |

Fired residual energy on the same seeded set (the knife-edge is also where R_S carries the most pre-fire current): half **47.4 J** (4.69 W at 17.5 VAC, R_th 10.9, V_FIRE 12.0, R_b 10.26, R_S 8.61); full **16.1 J** (5.18 W at 20.0 VAC, R_th 10.9, V_FIRE 12.0, R_b 8.03, R_S 7.79). The operative fired-residual figure below is the maximum of the optimiser and this set.

Operative fired minimum = the lower of the two: **4.32 In full-wave, 3.55 In half-wave**. In the seeded set the minimum sits at the corner V = 17.5 VAC, R_th = 10.9 ohm (max), V_FIRE = 12 V (max) (lowest drive, latest firing); a fired crowbar draws more F1 current at any higher V or lower R_th. The continuous optimiser's full-wave figure is withdrawn as the minimum (knife-edge missed). Every fired case is still >= 2.75 In, so the fired path stays in bands C-E: half-wave 1.29x the 2.75 In gate (clears <= 10.1 s), full-wave 1.08x the 4 In gate (clears <= 3.1 s; if it fell below 4 In it would be band C, <= 10.1 s, still inside the envelope). V_FIRE max and R_CB are maker items in H-RS.


Tightness (optimised P_RS / band bound): A 1.00, B 1.00, C 1.00, D 1.00, E 0.88. Every optimised point is <= 1.00 by construction of the bound (a value > 1 would falsify the analytic inequality; none occurs).
Points above the analytic bound: **0**.

**Fired residual (healthy crowbar).** Worst (optimiser and seeded set) **49.5 J** (the reviewer's spot check 46.86 J at 33 VAC / 5.7 ohm / F1 4.0 ohm / 12 V / bolted / 8.61 ohm / half-wave is inside it). The round-4 '45.7 J' grid figure is withdrawn. Operative fired bound = the band envelope: I_F1 when fired >= 4.32 In full-wave and >= 3.55 In half-wave (operative minimum, above), so the fired path is in bands C-E: **E <= 167 J, P_RS <= 53.8 W for <= 3.10 s** (band D), margin 3.4x over the optimum. Half-wave minimum 3.55 In is 1.29x the 2.75 In gate (clears <= 10.1 s); full-wave 4.32 In is 1.08x the 4 In gate.

**Commanded-not-fired** (replica tripped, crowbar healthy, the pre-fire peak of v_N stays below V_FIRE; e.g. 17.5 VAC, 5.7 + 5.2 ohm, bolted, R_S 7.79 ohm: pre-fire peak 10.32 V < 12 V): it is electrically the no-fire path. The optimiser finds it up to **9.24 W at 4.36 In** (band D, F1 clears <= 3.1 s), so it spans bands A-D of the envelope (in 2b: tco for A-C, cfD for D). It is not counted as fired anywhere above.

### 1b. Conducting rms vs prospective breaking current

- Modelled **conducting** F1 rms (with the F1 and source resistances in circuit): max **31.00 A** (33.00 VAC, R_src 0.50, R_F1 0.00, V_FIRE 9.00, R_fault 0, R_S 7.79, full, fired); peak 44.7 A.
- **Prospective** current for the F1 breaking rating (F1 replaced by a link, R_src 0.5 ohm, 33 VAC): crowbar fired (R_CB 0.5 ohm, ~3.5 V drop) **<= 29.5 A rms**; a bolted short at node N (crowbar failed short, R_CB in the path) is the same; a hard short ahead of R_CB, i.e. at the F1 load terminal, **<= 66 A rms** at 0.5 ohm [E source]. The FST breaking capacity at <= 33 VAC and the total clearing I^2t are maker data in H-RS; the modelled conducting rms is not a breaking-capacity argument.

### 1c. Stress per element (bound over the envelope)

| Element | Carry (rms A x s, I^2t A^2s) | Interrupt | Note |
|---|---|---|---|
| R_S / TCO1 (series) | A: <= 0.525 A indefinitely; B: <= 0.688 A x 120.1 s = 57 A^2s; C: <= 1.00 A x 10.1 s = 10; D: <= 2.50 A x 3.1 s = 19; E: <= 4.24 A x 0.40 s = 7.2 A^2s | TCO1 breaks only what flows at its opening (section 2 gives the band at opening) | max I^2t **57 A^2s** (band B) |
| F1 | prospective <= 66 A rms | its own rating (H-RS) | maker breaking capacity and total I^2t |
| TS820 + D22-D25 | fired residual only | - | not claimed to survive; short = fail-safe line short, open = half-wave / no-fire rows (inside the envelope) |


## 2. Thermal through clearing, TCO1 opening and afterheat: optimised staircases (finding 1)

Same three-node R_S / TCO1 estimate as round4 2 [E] (core 0.4 J/K -> 3 K/W -> surface 1.8 J/K -> 40 K/W; TCO1 coupling f, lag tau_T, 200 K/W to ambient), plus **plastic observers** driven by the R_S surface with tau_pl 10 s [E] and steady ratios from mechanical v1.4 (a7a8ff3 section 14.12): PL1 with the mandatory shield 0.446, without 0.615, no air credit 1.000. Profiles: random staircases of 1-4 segments inside the section-1 envelope (each segment: band, power 0.4-1.0 x the band bound, duration up to the band clearing time, A up to 3600 s; a B-E segment that reaches its clearing time ends the profile), then 900 s afterheat. Start: steady at the highest power that keeps TCO1 closed (T_TCO = Tf - 0.5 K, capped at 2.37 W) or the 0.75 W non-fault maximum. Search: 300 random profiles per parameter set, then 4 rounds of mutation hill-climbing on the best 8, per objective. **TCO-governed** = bands A-C only (healthy crowbar, commanded-not-fired, half-wave below 4 In); **any** adds D/E (fired residual and latent bolted).

| Set | Tf | f | tau_T s | Profiles | Peak T_S deg C | Peak T_core deg C | Peak T_TCO deg C | PL1 shield / no shield / no-air-credit deg C | Max R_S power at TCO1 opening W |
|---|---|---|---|---|---|---|---|---|---|
| tco | 98 | 0.80 | 5 | 792 | 127 | 148 | 106 | 77 / 89 / 117 | 8.61 |
| tco | 98 | 0.80 | 60 | 792 | 180 | 203 | 113 | 100 / 121 / 168 | 8.61 |
| tco | 98 | 0.95 | 5 | 792 | 115 | 136 | 106 | 72 / 82 / 105 | 8.61 |
| tco | 98 | 0.95 | 60 | 792 | 143 | 167 | 105 | 84 / 99 / 133 | 8.61 |
| tco | 110 | 0.80 | 5 | 792 | 142 | 163 | 118 | 83 / 97 / 130 | 8.61 |
| tco | 110 | 0.80 | 60 | 792 | 196 | 219 | 124 | 107 / 131 / 184 | 8.61 |
| tco | 110 | 0.95 | 5 | 792 | 126 | 148 | 117 | 77 / 89 / 117 | 8.61 |
| tco | 110 | 0.95 | 60 | 792 | 147 | 171 | 115 | 86 / 102 / 138 | 8.61 |
| any | 98 | 0.80 | 5 | 792 | 209 | 417 | 162 | 104 / 127 / 178 | 139.79 |
| any | 98 | 0.80 | 60 | 792 | 314 | 438 | 151 | 142 / 179 / 262 | 139.36 |
| any | 98 | 0.95 | 5 | 792 | 197 | 428 | 170 | 99 / 119 / 165 | 139.79 |
| any | 98 | 0.95 | 60 | 792 | 269 | 439 | 129 | 117 / 145 / 207 | 131.51 |
| any | 110 | 0.80 | 5 | 792 | 224 | 440 | 174 | 110 / 135 / 192 | 139.79 |
| any | 110 | 0.80 | 60 | 792 | 279 | 437 | 148 | 129 / 162 / 234 | 134.04 |
| any | 110 | 0.95 | 5 | 792 | 210 | 425 | 181 | 103 / 125 / 176 | 139.79 |
| any | 110 | 0.95 | 60 | 792 | 273 | 431 | 131 | 118 / 146 / 210 | 105.81 |

Worst T_S profile (tco): 3.51 W x 64.1 s (B) -> 8.61 W x 9.1 s (C) -> 8.61 W x 10.1 s (C) -> 8.61 W x 9.1 s (C) -> 8.44 W x 9.1 s (C); pre-state 0.75 W; TCO1 opens at 98.0 s.

Worst T_S profile (any): 3.74 W x 41.4 s (B) -> 47.38 W x 3.1 s (D) -> 23.64 W x 1.8 s (D) -> 53.81 W x 3.1 s (D) -> 53.81 W x 3.1 s (D); pre-state 0.75 W; TCO1 opens at 54.0 s.

### 2a. Staircase figures with margin (x 1.10 on the rise over 45 deg C) and the TCO1 window

**Superseded as a bound by 2b and 2c** (the staircases give each segment a fresh F1). Kept as a cross-check; the peak temperatures, the TCO1 body peak and the PL1 verdict below are withdrawn in favour of the 2b/2c envelope. The O28 / Q-E21 limits, the PL4 estimate and the TCO1 carry/break figures stay.

| Quantity | TCO-governed (A-C) | Any path incl. D/E (latent double fault, fired residual) |
|---|---|---|
| Peak R_S surface | 196 -> **211 deg C** | 314 -> **341 deg C** |
| Peak R_S core | 219 -> **237 deg C** | 440 -> **480 deg C** |
| Peak TCO1 body | 124 -> **132 deg C** | 181 -> **195 deg C** |
| Plastic PL1 shield (baseline) | 107 -> **113 deg C** | 142 -> **152 deg C** |
| Plastic PL1 no shield | 131 -> **139 deg C** | 179 -> **192 deg C** |
| Plastic no air credit | 184 -> **198 deg C** | 262 -> **284 deg C** |
| R_S power when TCO1 opens (sets its break current) | 8.61 W -> I <= 1.05 A | 139.79 W -> I <= 4.24 A |

**O28 / Q-E21 tie (before fab).** Lead ruling (#4): FR-PC, RTI >= 120 deg C, HDT(0.45 MPa) >= 130 deg C; P-RS (f) pass: TP-PL1/PL2 sustained <= RTI - 10 K (<= 110 deg C), peak <= HDT - 15 K (<= 115 deg C), no deformation; TP-PL4 outer top edge <= 70 deg C at 25 deg C room with the shield (interim Q-E21 target). Estimate with margin: PL1 with the shield **113 deg C** TCO-governed, **152 deg C** any path -> **outside** the 115 deg C peak limit. The sustained limit is governed by TCO1 only: closed steady T_pl < T_a + rho_pl (Tf - T_a) (rho_pl measured at P-RS (f)). The 'no air credit' column is the upper bound if the 1-D air model is wrong; it is what P-RS (f) must disprove before fab.
PL4 at 25 deg C room (mech ratio 0.40 with the shield [E]): TCO-governed sustained T_S <= 25 + (Tf,max - 25)/f = 122 deg C (Tf 98 +5 K tolerance, f 0.80) -> PL4 ~64 deg C vs the 70 deg C target.

**TCO1 window (Gate 2a; MPN in H-RS).** Tf 98 deg C (110 fallback), Th = Tf - 25 K [E]; no nuisance: 45 + k_T x 0.75 <= Th -> k_T <= 37.3 K/W at Tf 98. Carry: series with R_S, I^2t <= 57 A^2s (band B) and <= 7.2 A^2s at <= 4.24 A (band E); rated I_r >= 2.5 A AC, U_r >= 50 VAC; break: the current at opening, <= 4.24 A rms at <= 33 VAC resistive (any path); TCO1 body peak <= 195 deg C including afterheat (its maximum temperature T_m must exceed this). A TCO1 that does not open on a sustained profile is the safe branch only where the closed steady state is inside the limits above (round4 2b).

**Crowbar fails to fire** is the latent no-fire path (bands A-E, all in the search). Its D/E peaks are energy-governed: they last <= 3.1 s, faster than TCO1, and set the 'any path' column. R_S open-circuiting under them is a safe failure (supply path opens, outputs safe per PF/HOLD_TRIP). AC05 short-time capability for <= 53.8 W x 3.1 s and <= 139.8 W x 0.4 s is not claimed from the 5 s overload point: maker confirmation is in H-RS. No energized fault test until the qualified stop limits exist (H-RS, Q-E21).


### 2b. Structured worst cases: fuse credit only where it is rigorous (finding 1)

The 2/2a staircases give every segment a fresh F1. That over-credits repeated segments and is not a bound, so 2b replaces it as the operative thermal result. Fuse credit rule (no maker thermal model assumed):
- **Comparison principle.** A fuse whose current is at least I for a contiguous stretch melts no later than one carrying I from cold, so a stretch with I_F1 >= g In throughout lasts <= the IEC gate for g (+ T_ARC). This is used only for a crowbar that has fired and latched (continuous >= 4.25 In, section 1): **one stretch <= 3.1 s, then F1 has cleared**.
- **No credit otherwise.** Below 4 In with the crowbar not fired (commanded-not-fired or failed), and for an intermittent fault that might let F1 cool, no F1 clearing is credited at all: the R_S power may stay at its band bound **indefinitely** and only TCO1 (or R_S opening, not credited) ends it.
- TCO1 opens as late as **Tf + 5 K** [E tolerance]. Pre-state: the hottest steady state with TCO1 still closed at that temperature, except on the fired path, where a healthy replica bounds the filtered R_S power to <= 1.4 W before the trip (pre-state 1.4 W steady, or the closed limit if lower). T_a 45 deg C.
- Each case is a constant power (the worst for a linear positive network: every node temperature is pointwise maximal under the maximal input), scanned in power so the TCO1 lag/power trade is covered; the section-2 staircases are a cross-check, not the bound.

| Case | Tf | f | tau_T s | Worst P W (pre-state W, profile) | TCO1 opens s | Peak T_S | Peak T_core | Peak T_TCO | PL1 shield peak | PL1 no shield | No air credit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tco | 98 | 0.80 | 2 | 8.61 (0.00, 1-step) | 24.1 | 125 | 146 | 108 | 78 | 90 | 118 |
| tco | 98 | 0.80 | 5 | 8.61 (0.00, 1-step) | 27.6 | 134 | 155 | 111 | 79 | 93 | 122 |
| tco | 98 | 0.80 | 10 | 8.61 (0.00, 1-step) | 32.9 | 146 | 168 | 116 | 84 | 99 | 133 |
| tco | 98 | 0.80 | 20 | 8.61 (0.00, 1-step) | 41.8 | 165 | 187 | 120 | 92 | 110 | 151 |
| tco | 98 | 0.80 | 60 | 8.61 (0.00, 1-step) | 68.4 | 206 | 229 | 122 | 112 | 137 | 194 |
| tco | 98 | 0.95 | 2 | 8.61 (0.00, 1-step) | 21.5 | 114 | 134 | 109 | 73 | 83 | 107 |
| tco | 98 | 0.95 | 5 | 8.61 (0.00, 1-step) | 26.1 | 120 | 142 | 111 | 74 | 85 | 110 |
| tco | 98 | 0.95 | 10 | 8.61 (0.00, 1-step) | 32.9 | 129 | 151 | 113 | 77 | 89 | 117 |
| tco | 98 | 0.95 | 20 | 8.61 (0.00, 1-step) | 44.7 | 139 | 163 | 114 | 82 | 96 | 128 |
| tco | 98 | 0.95 | 60 | 8.61 (0.00, 1-step) | 84.7 | 155 | 179 | 111 | 91 | 109 | 149 |
| tco | 110 | 0.80 | 2 | 2.47 (0.48, 2-step) | 49.4 | 140 | 161 | 119 | 84 | 99 | 133 |
| tco | 110 | 0.80 | 5 | 8.61 (0.00, 1-step) | 32.8 | 148 | 169 | 122 | 86 | 101 | 136 |
| tco | 110 | 0.80 | 10 | 8.61 (0.00, 1-step) | 38.4 | 160 | 182 | 126 | 90 | 108 | 147 |
| tco | 110 | 0.80 | 20 | 8.61 (0.00, 1-step) | 48.4 | 179 | 201 | 130 | 99 | 119 | 165 |
| tco | 110 | 0.80 | 60 | 8.61 (0.00, 1-step) | 78.7 | 220 | 244 | 133 | 118 | 146 | 209 |
| tco | 110 | 0.95 | 2 | 0.90 (0.35, 2-step) | 609.8 | 126 | 147 | 120 | 78 | 91 | 119 |
| tco | 110 | 0.95 | 5 | 8.61 (0.00, 1-step) | 31.0 | 132 | 154 | 123 | 79 | 92 | 122 |
| tco | 110 | 0.95 | 10 | 8.61 (0.00, 1-step) | 38.8 | 140 | 163 | 124 | 82 | 96 | 129 |
| tco | 110 | 0.95 | 20 | 8.61 (0.00, 1-step) | 52.6 | 151 | 174 | 125 | 87 | 103 | 140 |
| tco | 110 | 0.95 | 60 | 8.61 (0.00, 1-step) | 100.7 | 165 | 190 | 122 | 96 | 115 | 160 |
| fired | 98 | 0.80 | 2 | 23.69 (1.35, 2-step) | 3.0 | 162 | 272 | 136 | 89 | 106 | 144 |
| fired | 98 | 0.80 | 5 | 53.81 (1.40, 1-step) | 3.8 | 168 | 279 | 134 | 91 | 109 | 149 |
| fired | 98 | 0.80 | 10 | 53.81 (1.40, 1-step) | 5.2 | 168 | 279 | 127 | 91 | 108 | 148 |
| fired | 98 | 0.80 | 20 | 53.81 (1.40, 1-step) | 8.1 | 168 | 279 | 119 | 91 | 108 | 147 |
| fired | 98 | 0.80 | 60 | 53.81 (1.40, 1-step) | 23.9 | 168 | 279 | 106 | 90 | 107 | 146 |
| fired | 98 | 0.95 | 2 | 53.81 (1.00, 1-step) | 3.1 | 150 | 263 | 141 | 84 | 99 | 133 |
| fired | 98 | 0.95 | 5 | 49.49 (1.30, 2-step) | 3.0 | 153 | 263 | 136 | 85 | 100 | 135 |
| fired | 98 | 0.95 | 10 | 53.81 (1.40, 1-step) | 3.0 | 160 | 275 | 133 | 86 | 102 | 138 |
| fired | 98 | 0.95 | 20 | 53.81 (1.40, 1-step) | 3.9 | 162 | 278 | 124 | 86 | 102 | 137 |
| fired | 98 | 0.95 | 60 | 53.81 (1.40, 1-step) | 7.5 | 162 | 278 | 110 | 85 | 101 | 135 |
| fired | 110 | 0.80 | 2 | 53.81 (1.40, 1-step) | 3.8 | 169 | 279 | 141 | 92 | 109 | 149 |
| fired | 110 | 0.80 | 5 | 53.81 (1.40, 1-step) | 5.6 | 168 | 279 | 134 | 91 | 109 | 149 |
| fired | 110 | 0.80 | 10 | 53.81 (1.40, 1-step) | 8.8 | 168 | 279 | 127 | 91 | 108 | 148 |
| fired | 110 | 0.80 | 20 | 53.81 (1.40, 1-step) | 17.4 | 168 | 279 | 119 | 91 | 108 | 147 |
| fired | 110 | 0.80 | 60 | 53.81 (1.40, 1-step) | closed | 168 | 279 | 106 | 90 | 107 | 146 |
| fired | 110 | 0.95 | 2 | 53.81 (1.40, 1-step) | 2.9 | 160 | 272 | 151 | 89 | 105 | 143 |
| fired | 110 | 0.95 | 5 | 53.81 (1.40, 1-step) | 4.0 | 163 | 278 | 145 | 89 | 105 | 143 |
| fired | 110 | 0.95 | 10 | 53.81 (1.40, 1-step) | 5.7 | 163 | 278 | 135 | 87 | 103 | 140 |
| fired | 110 | 0.95 | 20 | 53.81 (1.40, 1-step) | 9.5 | 162 | 278 | 124 | 86 | 102 | 137 |
| fired | 110 | 0.95 | 60 | 53.81 (1.40, 1-step) | closed | 162 | 278 | 110 | 85 | 101 | 135 |
| cfD | 98 | 0.80 | 2 | 53.81 (1.40, 1-step) | 2.7 | 161 | 269 | 135 | 89 | 106 | 143 |
| cfD | 98 | 0.80 | 5 | 53.81 (1.40, 1-step) | 3.8 | 168 | 279 | 134 | 91 | 109 | 149 |
| cfD | 98 | 0.80 | 10 | 53.81 (1.40, 1-step) | 5.2 | 168 | 279 | 127 | 91 | 108 | 148 |
| cfD | 98 | 0.80 | 20 | 53.81 (1.40, 1-step) | 8.1 | 168 | 279 | 119 | 91 | 108 | 147 |
| cfD | 98 | 0.80 | 60 | 53.81 (1.80, 1-step) | 2.5 | 171 | 279 | 114 | 93 | 111 | 152 |
| cfD | 98 | 0.95 | 2 | 53.81 (1.00, 1-step) | 3.1 | 150 | 263 | 141 | 84 | 99 | 133 |
| cfD | 98 | 0.95 | 5 | 53.81 (1.00, 1-step) | 4.4 | 148 | 263 | 132 | 83 | 98 | 131 |
| cfD | 98 | 0.95 | 10 | 53.81 (1.40, 1-step) | 3.0 | 160 | 275 | 133 | 86 | 102 | 138 |
| cfD | 98 | 0.95 | 20 | 53.81 (1.40, 1-step) | 3.9 | 162 | 278 | 124 | 86 | 102 | 137 |
| cfD | 98 | 0.95 | 60 | 53.81 (1.40, 1-step) | 7.5 | 162 | 278 | 111 | 85 | 101 | 135 |
| cfD | 110 | 0.80 | 2 | 53.81 (1.40, 1-step) | 3.8 | 169 | 279 | 141 | 92 | 109 | 149 |
| cfD | 110 | 0.80 | 5 | 53.81 (1.40, 1-step) | 5.6 | 168 | 279 | 134 | 91 | 109 | 149 |
| cfD | 110 | 0.80 | 10 | 53.81 (1.40, 1-step) | 8.8 | 168 | 279 | 127 | 91 | 108 | 148 |
| cfD | 110 | 0.80 | 20 | 53.81 (1.40, 1-step) | 17.4 | 168 | 279 | 126 | 93 | 111 | 152 |
| cfD | 110 | 0.80 | 60 | 53.81 (2.17, 1-step) | 2.5 | 185 | 294 | 125 | 99 | 119 | 165 |
| cfD | 110 | 0.95 | 2 | 53.81 (1.40, 1-step) | 2.9 | 160 | 272 | 151 | 89 | 105 | 143 |
| cfD | 110 | 0.95 | 5 | 53.81 (1.40, 1-step) | 4.0 | 163 | 278 | 145 | 89 | 105 | 143 |
| cfD | 110 | 0.95 | 10 | 53.81 (1.40, 1-step) | 5.7 | 163 | 278 | 135 | 87 | 103 | 140 |
| cfD | 110 | 0.95 | 20 | 53.81 (1.40, 1-step) | 9.5 | 162 | 278 | 125 | 86 | 102 | 137 |
| cfD | 110 | 0.95 | 60 | 53.81 (1.83, 1-step) | 2.4 | 165 | 278 | 123 | 89 | 105 | 143 |
| cfE | 98 | 0.80 | 2 | 139.79 (1.80, 1-step) | 0.5 | 138 | 240 | 118 | 82 | 97 | 129 |
| cfE | 98 | 0.80 | 5 | 139.79 (1.80, 1-step) | 0.7 | 138 | 240 | 115 | 82 | 97 | 129 |
| cfE | 98 | 0.80 | 10 | 139.79 (1.80, 1-step) | 1.0 | 138 | 240 | 112 | 82 | 97 | 129 |
| cfE | 98 | 0.80 | 20 | 139.79 (1.80, 1-step) | 1.4 | 138 | 240 | 109 | 82 | 96 | 129 |
| cfE | 98 | 0.80 | 60 | 139.79 (1.80, 1-step) | 2.7 | 138 | 240 | 106 | 82 | 96 | 129 |
| cfE | 98 | 0.95 | 2 | 139.79 (1.51, 1-step) | 0.5 | 126 | 228 | 120 | 77 | 90 | 118 |
| cfE | 98 | 0.95 | 5 | 139.79 (1.51, 1-step) | 0.7 | 126 | 228 | 116 | 77 | 89 | 117 |
| cfE | 98 | 0.95 | 10 | 139.79 (1.51, 1-step) | 0.9 | 126 | 228 | 113 | 77 | 89 | 116 |
| cfE | 98 | 0.95 | 20 | 139.79 (1.51, 1-step) | 1.3 | 126 | 228 | 109 | 77 | 88 | 116 |
| cfE | 98 | 0.95 | 60 | 139.79 (1.51, 1-step) | 2.4 | 126 | 228 | 105 | 76 | 88 | 115 |
| cfE | 110 | 0.80 | 2 | 139.79 (2.17, 1-step) | 0.5 | 153 | 256 | 129 | 89 | 105 | 143 |
| cfE | 110 | 0.80 | 5 | 139.79 (2.17, 1-step) | 0.7 | 153 | 256 | 126 | 89 | 105 | 143 |
| cfE | 110 | 0.80 | 10 | 139.79 (2.17, 1-step) | 1.0 | 153 | 256 | 123 | 89 | 105 | 143 |
| cfE | 110 | 0.80 | 20 | 139.79 (2.17, 1-step) | 1.4 | 153 | 256 | 121 | 89 | 105 | 143 |
| cfE | 110 | 0.80 | 60 | 139.79 (2.17, 1-step) | 2.7 | 153 | 256 | 117 | 89 | 105 | 143 |
| cfE | 110 | 0.95 | 2 | 139.79 (1.83, 1-step) | 0.5 | 139 | 242 | 132 | 83 | 97 | 130 |
| cfE | 110 | 0.95 | 5 | 139.79 (1.83, 1-step) | 0.7 | 138 | 242 | 128 | 82 | 97 | 129 |
| cfE | 110 | 0.95 | 10 | 139.79 (1.83, 1-step) | 0.9 | 138 | 242 | 124 | 82 | 96 | 128 |
| cfE | 110 | 0.95 | 20 | 139.79 (1.83, 1-step) | 1.3 | 138 | 242 | 121 | 82 | 96 | 128 |
| cfE | 110 | 0.95 | 60 | 139.79 (1.83, 1-step) | 2.5 | 138 | 242 | 117 | 82 | 96 | 128 |
| lat | 98 | 0.80 | 2 | 139.79 (0.00, 1-step) | 3.5 | 252 | 537 | 204 | 119 | 147 | 210 |
| lat | 98 | 0.80 | 5 | 139.79 (0.00, 1-step) | 4.7 | 323 | 620 | 242 | 144 | 181 | 266 |
| lat | 98 | 0.80 | 10 | 139.79 (0.00, 1-step) | 6.2 | 404 | 709 | 271 | 171 | 219 | 327 |
| lat | 98 | 0.80 | 20 | 139.79 (0.00, 1-step) | 8.3 | 516 | 829 | 294 | 209 | 271 | 413 |
| lat | 98 | 0.80 | 60 | 139.79 (0.00, 1-step) | 13.6 | 786 | 1114 | 302 | 306 | 405 | 630 |
| lat | 98 | 0.95 | 2 | 139.79 (0.00, 1-step) | 3.2 | 227 | 518 | 211 | 110 | 135 | 191 |
| lat | 98 | 0.95 | 5 | 139.79 (0.00, 1-step) | 4.5 | 285 | 596 | 239 | 127 | 158 | 228 |
| lat | 98 | 0.95 | 10 | 139.79 (0.00, 1-step) | 5.9 | 350 | 674 | 251 | 142 | 179 | 262 |
| lat | 98 | 0.95 | 20 | 139.79 (0.00, 1-step) | 7.9 | 439 | 777 | 250 | 164 | 209 | 312 |
| lat | 98 | 0.95 | 60 | 139.79 (0.00, 1-step) | 13.3 | 638 | 1000 | 220 | 229 | 298 | 456 |
| lat | 110 | 0.80 | 2 | 139.79 (0.00, 1-step) | 3.8 | 272 | 561 | 219 | 126 | 157 | 226 |
| lat | 110 | 0.80 | 5 | 139.79 (0.00, 1-step) | 5.2 | 349 | 649 | 260 | 153 | 194 | 287 |
| lat | 110 | 0.80 | 10 | 139.79 (0.00, 1-step) | 6.8 | 437 | 744 | 293 | 183 | 235 | 354 |
| lat | 110 | 0.80 | 20 | 139.79 (0.00, 1-step) | 9.1 | 559 | 874 | 318 | 225 | 293 | 448 |
| lat | 110 | 0.80 | 60 | 139.79 (0.00, 1-step) | 14.9 | 852 | 1183 | 328 | 331 | 440 | 686 |
| lat | 110 | 0.95 | 2 | 139.79 (0.00, 1-step) | 3.6 | 245 | 540 | 227 | 116 | 144 | 205 |
| lat | 110 | 0.95 | 5 | 139.79 (0.00, 1-step) | 4.9 | 308 | 621 | 257 | 135 | 169 | 246 |
| lat | 110 | 0.95 | 10 | 139.79 (0.00, 1-step) | 6.4 | 378 | 705 | 271 | 151 | 192 | 283 |
| lat | 110 | 0.95 | 20 | 139.79 (0.00, 1-step) | 8.7 | 473 | 814 | 271 | 176 | 225 | 338 |
| lat | 110 | 0.95 | 60 | 139.79 (0.00, 1-step) | 14.7 | 685 | 1051 | 238 | 247 | 323 | 498 |

**Envelope with margin (x 1.10 on the rise over 45 deg C), worst over Tf 98/110 and f 0.80/0.95, per TCO1 lag:**

| Case | tau_T s | T_S | T_core | T_TCO (T_m must exceed) | PL1 shield | PL1 no shield | No air credit | PL1 shield vs 115 deg C peak |
|---|---|---|---|---|---|---|---|---|
| tco | 2 | 149 | 172 | 128 | 88 | 105 | 142 | inside |
| tco | 5 | 158 | 182 | 130 | 90 | 107 | 145 | inside |
| tco | 10 | 171 | 195 | 134 | 95 | 114 | 157 | inside |
| tco | 20 | 192 | 217 | 139 | 104 | 126 | 177 | inside |
| tco | 60 | 237 | 264 | 142 | 126 | 156 | 226 | **outside** |
| fired | 2 | 181 | 303 | 162 | 96 | 116 | 160 | inside |
| fired | 5 | 181 | 303 | 155 | 96 | 115 | 159 | inside |
| fired | 10 | 180 | 303 | 144 | 95 | 115 | 158 | inside |
| fired | 20 | 180 | 303 | 132 | 95 | 114 | 157 | inside |
| fired | 60 | 180 | 303 | 117 | 95 | 114 | 156 | inside |
| cfD | 2 | 181 | 303 | 162 | 96 | 116 | 160 | inside |
| cfD | 5 | 181 | 303 | 155 | 96 | 115 | 159 | inside |
| cfD | 10 | 180 | 303 | 144 | 95 | 115 | 158 | inside |
| cfD | 20 | 180 | 303 | 134 | 98 | 118 | 163 | inside |
| cfD | 60 | 199 | 319 | 133 | 104 | 127 | 178 | inside |
| cfE | 2 | 164 | 277 | 140 | 93 | 111 | 153 | inside |
| cfE | 5 | 164 | 277 | 136 | 93 | 111 | 153 | inside |
| cfE | 10 | 164 | 277 | 132 | 93 | 111 | 153 | inside |
| cfE | 20 | 164 | 277 | 128 | 93 | 111 | 153 | inside |
| cfE | 60 | 164 | 277 | 124 | 93 | 111 | 153 | inside |
| lat | 2 | 294 | 612 | 245 | 134 | 168 | 245 | **outside** |
| lat | 5 | 380 | 709 | 282 | 164 | 209 | 312 | **outside** |
| lat | 10 | 476 | 814 | 317 | 197 | 254 | 385 | **outside** |
| lat | 20 | 611 | 957 | 346 | 243 | 318 | 488 | **outside** |
| lat | 60 | 933 | 1297 | 356 | 360 | 479 | 751 | **outside** |

Largest TCO1 lag tau_T (of those tested) that keeps the PL1 shield peak inside 115 deg C with margin: tco 20 s, fired 60 s, cfD 60 s, cfE 60 s, lat none.

Case key: **tco** bands A-C at their bound with no F1 credit (TCO1 ends it); **fired** healthy crowbar, one stretch <= 3.1 s; **cfD / cfE** crowbar failed (or commanded-not-fired) with a *constant* fault in band D / E: the comparison principle applies to any contiguous stretch, fired or not, so one stretch <= 3.1 s / 0.4 s from the hottest closed pre-state (no replica limit); **lat** = no F1 credit at all at up to 139.8 W, a non-physical reference only (F1 and R_S see the same I^2): the crowbar-failed *intermittent* fault is bounded in 2c with an F1 thermal-memory model [E]. Operative crowbar-fails envelope = max(tco, cfD, cfE, 2c).

### 2c. Crowbar failed + intermittent fault: F1 thermal memory (finding 1, crowbar-fails path)

Section 2b gives no F1 credit to an intermittent fault, which lets a failed crowbar plus a chattering fault hold R_S at 140 W with F1 intact: not physical, because F1 and R_S are both heated by the same I_F1^2. Model [E] (H-RS replaces it with maker data or P-FUSE): F1 element = first-order filter of (I_F1/In)^2 with time constant tau_f, melting when it reaches (I_min/In)^2. Family: I_min 1.5 and 2.05 In, tau_f 0.5 s (fast cooling) and the **slowest value that still meets every IEC sheet-3 pre-arcing maximum** (tau_max). P_RS = 0.538 W x (I_F1/In)^2 (the section-1 bound), capped at 139.8 W. Pattern: periodic bursts (m_on 2.1-16.1 In for t_on 0.02-10 s) and gaps (m_gap 0-2.09 In for 0.02-60 s) for 900 s or until F1 melts (+ T_ARC) or TCO1 opens (at Tf + 5 K), then 900 s afterheat; pre-state at the hottest closed TCO1 steady state (<= 2.37 W) that F1 also carries indefinitely (<= 0.98 x 0.538 x I_min^2). Optimiser: 4 random starts + Nelder-Mead (40 iterations) per case (192 searches), objective PL1 (shield) peak.

| I_min / In | tau_max s (IEC-compliant) | melt at 2.1 / 2.75 / 4 / 10 In, s (at tau_max) |
|---|---|---|
| 1.50 | 13.18 | 9.41 / 4.66 / 2.00 / 0.30 |
| 1.80 | 9.11 | 12.09 / 5.09 / 2.06 / 0.30 |
| 2.05 | 6.99 | 21.36 / 5.67 / 2.13 / 0.30 |
| 2.09 | 6.72 | 31.28 / 5.79 / 2.14 / 0.30 |

| tau_T s | Peak T_S | T_core | T_TCO | PL1 shield | with x1.10 margin: T_S / PL1 shield | PL1 vs 115 deg C |
|---|---|---|---|---|---|---|
| 2 | 136 | 171 | 118 | 84 | 145 / 88 | inside |
| 5 | 136 | 171 | 116 | 84 | 145 / 88 | inside |
| 20 | 136 | 171 | 115 | 84 | 145 / 88 | inside |

Worst found: Tf 110, f 0.80, tau_T 2 s, I_min 2.05 In, tau_f 0.50 s; bursts 16.12 In x 3.90 s, gaps 0.00 In x 0.02 s; F1 melts at 0.0 s, TCO1 opens at 0.8 s.

Reading: while F1 survives, its filtered I^2 stays below I_min^2, and R_S is heated by the same I^2, so the R_S average power over tau_f is <= 0.538 x I_min^2 <= 2.37 W (band A); only the ripple and the final stretch before F1 melts add to it. The bound is a model [E] of F1, not maker data.


## 3. Degraded UI: wake-ready input, wake delay and timeout, legal vs stress traffic, DU9 (finding 2)

**Wake-ready input: VBR_OK** = U95 TLV7011 output (already present: charge enable on V_BR, on at <= 3.22 V, off at >= 3.17 V), copied through 1 kOhm to **74HC165 byte 1 bit 6**. No ADC channel is used (CH11/CH15 stay spare). Rule FW-L5-WAKE: at wake with the store below BUF_LOW (CH13 < 1.10 V measured: boost off), BL_EN and any radio activity start at the first 165 poll (every 10 ms) at or after 100 ms from branch enable that reads VBR_OK = 1. **Timeout 150 ms:** if VBR_OK is still 0, radio is released under DU3 (alerts and HA reports are not deferred further), BL_EN stays low until VBR_OK = 1, and the fault UI_BR_NOT_READY is reported to HA (clears itself when VBR_OK = 1). With the store at or above BUF_LOW the boost holds V_BR >= 2.919 V and the 100 ms quiet window alone applies.

### 3a. Wake from V_BR = 0, store empty: worst over 24 phases, both converter bases

| Set point | Row | Pattern | C_VBR eff | VBR_OK at ms (max) | Service at ms (max) | Timeout | Worst bus margin V | Min V_BR after BL_EN V | Pass |
|---|---|---|---|---|---|---|---|---|---|
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.344 | 3.001 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.349 | 3.128 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.186 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.102 | 2.931 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.108 | 3.089 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.161 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.078 | 2.931 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.083 | 3.089 | pass |
| 1.300 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.161 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.310 | 3.001 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.315 | 3.128 | pass |
| 1.300 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.186 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.059 | 2.931 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.065 | 3.089 | pass |
| 1.300 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.161 | pass |
| 1.300 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.034 | 2.931 | pass |
| 1.300 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.039 | 3.089 | pass |
| 1.300 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.161 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +1.218 | 3.001 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +1.223 | 3.128 | pass |
| 1.300 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.186 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +0.942 | 2.931 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +0.948 | 3.089 | pass |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.161 | pass |
| 1.300 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | 9.7 | 100 | no | +0.915 | 2.931 | pass |
| 1.300 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | 16.3 | 100 | no | +0.920 | 3.089 | pass |
| 1.300 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 1200 uF | 24.8 | 100 | no | +0.909 | 3.161 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.344 | 2.999 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.266 | 3.127 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.185 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.103 | 2.929 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.108 | 3.088 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.160 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.078 | 2.929 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.083 | 3.088 | pass |
| 1.232 W | Wi-Fi HT20 MCS7 18 dBm row | 4 + 6 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.160 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.311 | 2.999 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.266 | 3.127 | pass |
| 1.232 W | 802.15.4 19 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.185 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.060 | 2.929 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.065 | 3.088 | pass |
| 1.232 W | 802.15.4 19 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.160 | pass |
| 1.232 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.035 | 2.929 | pass |
| 1.232 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.039 | 3.088 | pass |
| 1.232 W | 802.15.4 19 dBm row | 4 + 6 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.160 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +1.218 | 2.999 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +1.218 | 3.127 | pass |
| 1.232 W | BLE 20 dBm row | 2 x 5 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.185 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +0.943 | 2.929 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +0.948 | 3.088 | pass |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.160 | pass |
| 1.232 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 470 uF | 10.9 | 100 | no | +0.915 | 2.929 | pass |
| 1.232 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 800 uF | 18.5 | 100 | no | +0.920 | 3.088 | pass |
| 1.232 W | BLE 20 dBm row | 4 + 6 ms, starts 50 ms apart | 1200 uF | 27.7 | 100 | no | +0.893 | 3.160 | pass |

Worst service delay: **100 ms** (the 100 ms quiet window; VBR_OK always asserts well before it). Bench bound for the maximum-delay test: service <= 110 ms (100 ms + one poll), never before 100 ms; timeout never taken in a healthy unit. All pass: yes.

### 3b. Timeout path (VBR_OK stuck low) and the no-quiet counterexample

| Set point | Row | Pattern | C_VBR eff | Case | Radio from ms | BL_EN | Worst bus margin V | Shed | 
|---|---|---|---|---|---|---|---|---|
| 1.300 W | BLE 20 dBm row | 6 + 4 ms | 470 uF | VBR_OK stuck low (timeout) | 150 | never (stuck) | +1.473 | no |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms | 470 uF | no quiet window (round-4 draft) | 0 | at 100 ms | +0.767 | no |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms | 1200 uF | VBR_OK stuck low (timeout) | 150 | never (stuck) | +0.909 | no |
| 1.300 W | BLE 20 dBm row | 6 + 4 ms | 1200 uF | no quiet window (round-4 draft) | 0 | at 100 ms | +0.247 | no |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms | 470 uF | VBR_OK stuck low (timeout) | 150 | never (stuck) | +1.473 | no |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms | 470 uF | no quiet window (round-4 draft) | 0 | at 100 ms | +0.690 | no |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms | 1200 uF | VBR_OK stuck low (timeout) | 150 | never (stuck) | +0.893 | no |
| 1.232 W | BLE 20 dBm row | 6 + 4 ms | 1200 uF | no quiet window (round-4 draft) | 0 | at 100 ms | +0.341 | no |

Timeout: radio from 150 ms with the branch already charged: no shed. If a shed did occur after a timeout it is the protective LL_SHED and DU9 governs; it is not a blank (BL_EN is low).

### 3c. Legal (DU3) and stress-only patterns, store empty, V_BR at the line value

| Set point | Pattern | Class | C_VBR eff | Worst bus margin V | Min V_BR V | Shed |
|---|---|---|---|---|---|---|
| 1.300 W | 1 x 5 ms | legal | 470 uF | +1.255 | 3.001 | no |
| 1.300 W | 1 x 5 ms | legal | 800 uF | +1.260 | 3.128 | no |
| 1.300 W | 2 x 5 ms, starts 50 ms apart | legal | 470 uF | +1.218 | 3.001 | no |
| 1.300 W | 2 x 5 ms, starts 50 ms apart | legal | 800 uF | +1.223 | 3.128 | no |
| 1.300 W | 1 x 6 ms (one PPDU) | legal | 470 uF | +0.943 | 2.931 | no |
| 1.300 W | 1 x 6 ms (one PPDU) | legal | 800 uF | +0.948 | 3.089 | no |
| 1.300 W | 6 + 4 ms, starts 50 ms apart | legal | 470 uF | +0.942 | 2.931 | no |
| 1.300 W | 6 + 4 ms, starts 50 ms apart | legal | 800 uF | +0.948 | 3.089 | no |
| 1.300 W | 4 + 6 ms, starts 50 ms apart | legal | 470 uF | +0.915 | 2.931 | no |
| 1.300 W | 4 + 6 ms, starts 50 ms apart | legal | 800 uF | +0.920 | 3.089 | no |
| 1.300 W | 6 + 4 ms, starts 95 ms apart | legal | 470 uF | +0.942 | 2.931 | no |
| 1.300 W | 6 + 4 ms, starts 95 ms apart | legal | 800 uF | +0.947 | 3.089 | no |
| 1.300 W | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | stress only (not legal) | 470 uF | +0.895 | 2.931 | no |
| 1.300 W | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | stress only (not legal) | 800 uF | +0.901 | 3.089 | no |
| 1.232 W | 1 x 5 ms | legal | 470 uF | +1.255 | 2.999 | no |
| 1.232 W | 1 x 5 ms | legal | 800 uF | +1.255 | 3.127 | no |
| 1.232 W | 2 x 5 ms, starts 50 ms apart | legal | 470 uF | +1.218 | 2.999 | no |
| 1.232 W | 2 x 5 ms, starts 50 ms apart | legal | 800 uF | +1.218 | 3.127 | no |
| 1.232 W | 1 x 6 ms (one PPDU) | legal | 470 uF | +0.943 | 2.929 | no |
| 1.232 W | 1 x 6 ms (one PPDU) | legal | 800 uF | +0.948 | 3.088 | no |
| 1.232 W | 6 + 4 ms, starts 50 ms apart | legal | 470 uF | +0.943 | 2.929 | no |
| 1.232 W | 6 + 4 ms, starts 50 ms apart | legal | 800 uF | +0.948 | 3.088 | no |
| 1.232 W | 4 + 6 ms, starts 50 ms apart | legal | 470 uF | +0.915 | 2.929 | no |
| 1.232 W | 4 + 6 ms, starts 50 ms apart | legal | 800 uF | +0.920 | 3.088 | no |
| 1.232 W | 6 + 4 ms, starts 95 ms apart | legal | 470 uF | +0.942 | 2.929 | no |
| 1.232 W | 6 + 4 ms, starts 95 ms apart | legal | 800 uF | +0.947 | 3.088 | no |
| 1.232 W | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | stress only (not legal) | 470 uF | +0.896 | 2.929 | no |
| 1.232 W | 2 x 6 ms, starts 50 ms apart (BOUND, not legal) | stress only (not legal) | 800 uF | +0.901 | 3.088 | no |
| 1.300 W | DU9 after shed: 1 x 5 ms per 400 ms, rest of session | legal | 470 uF | +1.255 | 3.001 | no |
| 1.300 W | DU9 after shed: 1 x 5 ms per 400 ms, rest of session | legal | 800 uF | +1.260 | 3.128 | no |
| 1.232 W | DU9 after shed: 1 x 5 ms per 400 ms, rest of session | legal | 470 uF | +1.255 | 2.999 | no |
| 1.232 W | DU9 after shed: 1 x 5 ms per 400 ms, rest of session | legal | 800 uF | +1.255 | 3.127 | no |

DU9 is modelled and specified **for the rest of the session** (re-arm restores the backlight, not the DU3 window). The 2 x 6 ms row is a **stress-only** bound: it passes in the model but is not legal traffic and is never a P-QB4 legal case.


## 4. Hold-up refresh, expiry, reaction and automatic recovery (finding 3)

Rules under test (contract 11c HU5, HU8, HU13, HU14): cross-check valid for <= 600 s; it expires at the start of any MODE = 1 episode, at 600 s age, on a failed refresh (|dV| > 60 mV) or a scan error, and on reset. The **deadline origin** is the first expiry since the last valid cross-check; later expiries and further MODE episodes do not move it; only a valid cross-check clears it. At origin + 10 s with no valid cross-check: existing outputs open and the state goes NOT_READY with a cause (XC_EXPIRED, XC_FAIL, XC_BLOCKED_INH, RESET) reported to HA. Low-line CHG_INH is released while NOT_READY (HU11), so the refresh can run; READY returns automatically through HU3 (not in a degraded session), the HA fault clears itself, and outputs return only as new calls (READY, ARM, not degraded). HOLD_TRIP = MODE is unchanged and acts first on long MODE episodes.

- 64 random sequences x 6000 s (MODE bursts 0.2-3 s apart, degraded sessions up to 2400 s, low-line CHG_INH up to 3000 s, refresh-failure windows, resets): **0 invariant violations** (output closed more than 10 s after the origin; output without READY; NOT_READY without a cause).
- Negative control (same sequences, rule broken so every MODE episode moves the deadline origin): **5671 violations** detected; the invariant tracks the first loss of a valid cross-check independently of the rule's own origin, so it is not self-referential.
- Causes exercised and reported: RESET, XC_BLOCKED_INH, XC_FAIL. Expiries: 700 by MODE = 1, 129 by 600 s age, 7783 failed-refresh ticks; up to **19 MODE episodes** inside one deadline origin without moving it. XC_EXPIRED (refresh blocked for another reason, CHG_INH not held) cannot arise here because a free refresh always succeeds in this sequence set; it stays a reported cause.
- Bounded reaction for existing calls, any cause: <= 10 s + one 50 ms tick after the origin. Unobserved cell drain in that time is bounded by HU7 / HOLD_TRIP (<= one 1.666 s hold-up episode, <= 217 mV) plus self-discharge (< 1 mV).
- Automatic recovery: once nothing holds CHG_INH and no MODE episode is running, refresh (<= 1 ms scan) + HU3 admission (>= 400 ms dwell x 3 samples) completes in <= 2.3 s of quiet; no installer action.


## 5. PFB_OK read path: leakage and partial power (finding 5)

Datasheet limits (TI, accessed 2026-12-12; text extracted on builder.mi):

| Part | Role on the node | I_I (powered) | I_off (VCC = 0) | Low threshold | Source |
|---|---|---|---|---|---|
| U98 SN74LVC1G123 | drives the PFB_OK node (Q) | +-1 uA | +-10 uA | - | SCES586E 5.5: I_I +-1 uA (A, B, CLR), I_off +-10 uA (A, B, Q, CLR) |
| U66 SN74LVC1G11 (AND3) | RUN_ON_AC input | +-5 uA | +-10 uA | V_IL 0.8 V (VCC 3-3.6 V) | SCES487J 6.5: I_I +-5 uA, I_off +-10 uA; 6.3 V_IL |
| U99 SN74LVC1G04 | HOLD_TRIP inverter input | +-5 uA | +-10 uA | V_IL 0.8 V | SCES214 family limits [verify exact revision] |
| U101 SN74LVC1G17 | MCU buffer input | +-5 uA | +-10 uA | V_T- (not used as V_IL) | SCES351Y 5.5: I_I +-5 uA, I_off +-10 uA |

All four sit on V_SYS (assumption carried in #3-1 pin level). Sum the worst sourcing leakage per state; the U98 Q is push-pull when powered, so the pull-down matters only when U98 is unpowered (Q high-Z) or ramping:

| State | Worst leakage into the node uA | V at 100 kOhm (v0.9b) | V at **10 kOhm** (v0.9c) | Margin to V_IL 0.8 V at 10 kOhm |
|---|---|---|---|---|
| all powered, Q driving | Q low: V_OL <= 0.1 V at 100 uA | - | - | Q drives (+0.7 V) |
| U98 unpowered, others powered (split) | 25 | 2.50 V **fails** | 0.252 V | **+0.548 V** |
| U98 and U101 unpowered, AND3/U99 powered | 30 | 3.00 V **fails** | 0.303 V | **+0.497 V** |
| all unpowered / ramp below 1.65 V | 40 | 4.00 V **fails** | 0.404 V | **+0.396 V** |

At 100 kOhm the old v0.9b sizing fails in every unpowered or split state (2.0-4.0 V). **Fix: PFB_OK pull-down 10 kOhm 1 %.** Drive check with Q high: load 3.3 V / 10 k = 0.33 mA + 40 uA leakage; V_OH >= 2.4 V at -16 mA (SCES586E, VCC 3 V) is above V_IH 2.0 V of U66/U99 and V_T+ max of U101 (2.0 V at 3 V [verify SCES351Y table]). Static cost 1.1 mW while Q is high.

**GPIO side (safe high-Z read).** U101 output -> 1 kOhm -> GPIO, plus **22 kOhm pull-down at the GPIO**. If U101 is unpowered or open, the GPIO reads 0 = loss (fail-safe direction): leakage U101 I_off 10 uA + S31 pad 5 uA [E, S31 pad leakage unverified] = 15 uA x 23 kOhm = 0.34 V vs S31 V_IL 0.25 x VDD = 0.75 V at 3.0 V [verify S31 datasheet] -> margin +0.41 V. U101 high: V_OH >= 3.0 V at 0.14 mA [E from the -100 uA row, VCC - 0.1 V at 3.1 V] x 22/23 = 2.87 V vs V_IH 0.75 x 3.3 = 2.475 V. Internal pulls on this GPIO stay disabled (FW-PFB-READ); an internal pull-up (~45 kOhm [unverified]) against 22 kOhm would read about 1.1 V, i.e. undefined, so HU12 treats any disagreement > 100 ms as a sensing fault and the RUN_ON_AC node is unaffected either way (buffered). A GPIO driven as an output meets 1 kOhm into U101's output (<= 3.3 mA) and cannot reach the PFB_OK node.

## 6. CH1 V_bus measurement error budget (firmware CC_V_BUS_ABOVE_LL)

Divider 105 k / 5.00 k 0.1 % 25 ppm/K (1/22; 47.6 V -> 2.164 V), R_th 4.77 kOhm, 1 nF C0G at the pin. At V_bus 16.62 V the ADC node is 0.7555 V; 1 LSB = 0.610 mV = 13.4 mV at the bus. Falling slope bound s_d = 0.3 A / 264 uF = 1.14 V/ms [E].

| Term | Basis | mV at V_bus | Class |
|---|---|---|---|
| REF3125 initial | +-0.2 % [REF31xx] | 33.2 | cal |
| REF3125 drift | 20 ppm/K x 25 K | 8.3 | drift |
| Divider ratio tolerance | 2 x 0.1 % x R1/(R1+R2) | 31.7 | cal |
| Divider TCR (opposite) | 2 x 25 ppm/K x 25 K | 19.8 | drift |
| Divider ageing [E] | 2 x 0.05 % load life | 15.9 | drift |
| ADS7953 offset | +-3.5 LSB [SLAS605C 7.6] | 47.0 | cal |
| ADS7953 gain | +-2 LSB at FS x 0.302 | 8.1 | cal |
| ADS7953 INL (S grade) | +-1.5 LSB [SLAS605C 7.6] | 20.1 | drift |
| Quantisation | +-0.5 LSB | 6.7 | drift |
| Input leakage [E] | 100 nA x R_th (61 nA typ at 125 C) | 10.5 | drift |
| Filter lag (one-sided, reads high) | s_d x tau, tau 4.77 us | 5.4 | dyn |
| Valley sampling (one-sided, reads high) | s_d x dt, dt 20 us | 22.7 | dyn |

- **Worst-case linear sum (uncalibrated): 230 mV.** RSS of static terms + one-sided dynamic: 103 mV.
- With a per-board two-point CH1 calibration (removes the 'cal' terms; adds 10 mV DMM [E]): linear 120 mV.
- Firmware's provisional 0.10 V covers the RSS (103 mV) but **not** the worst-case linear sum. Operative: **E_VBUS = 0.23 V** (uncalibrated worst case, rounded up) -> **CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V**.
- Cross-checks: CHG_INH enter at a 17.00 V reading that reads high by 0.23 V is a true 16.77 V valley, still +0.15 V above the V_LL band top, so the inhibit still acts before the shed; 16.85 V stays below the CHG_INH exit 17.40 V and the Q-FW-50 test points (16.70 V holds, 17.0 V releases) still pass.
- The dynamic terms assume FW-VBUS-BURST: CH1 is read as a same-channel burst (manual mode, first 2 frames discarded) at <= 20 us spacing for >= 20 ms in each 100 ms valley window. Longer spacing adds s_d x dt (1136 V/s x dt) to E_VBUS. A sag shorter than the 80 ms between bursts can be missed; the TLV7011 hardware SHED covers fast sags.

## 7. PFB threshold band and CH0 V_AC peak error: no-compare dead band (#5 Q-FW-52)

- **PFB threshold (terminal peak |v_R - v_C|): 8.37 V min, 8.90 V nom, 9.78 V max** (TLV7011 0.476-0.524 V x 16 + bridge low-side diode 0.60-1.00 V + BAT54C 0.15-0.40 V; rework.py section 6; the 8.37 V in the contract is the minimum).

CH0 (V_AC) is the ACS sense node: terminal |v_R - v_C| minus one BAS21 ACS diode and the conducting low-side bridge diode, divided 1/22 (105 k / 5.00 k 0.1 % 25 ppm/K, 1 nF C0G). Firmware reports the terminal peak as V_AC_pk = 22 x V_CH0,max + 1.475 V. Budget evaluated at the PFB band top 9.78 V (worst for the proportional terms):

| Term | Basis | mV at the terminal |
|---|---|---|
| REF3125 initial | +-0.2 % | 19.6 |
| REF3125 drift | 20 ppm/K x 25 K | 4.9 |
| Divider ratio | 2 x 0.1 % x R1/(R1+R2) | 18.7 |
| Divider TCR (opposite) | 2 x 25 ppm/K x 25 K | 11.7 |
| Divider ageing [E] | 2 x 0.05 % load life | 9.3 |
| ADS7953 offset | +-3.5 LSB [SLAS605C 7.6] | 47.0 |
| ADS7953 gain | +-2 LSB at FS x 0.151 | 4.1 |
| ADS7953 INL (S grade) | +-1.5 LSB [SLAS605C 7.6] | 20.1 |
| Quantisation | +-0.5 LSB | 6.7 |
| Input leakage [E] | 100 nA x R_th | 10.5 |
| Peak sampling (reads low) | burst <= 20 us spacing over a half-cycle | 0.1 |
| Filter amplitude (reads low) | tau 4.77 us at 60 Hz | 0.0 |
| Diode-drop correction [E] | bridge low-side 0.60-1.00 V + BAS21 (D14-D17) 0.50-0.85 V; firmware adds 1.475 V nom | 375.0 |

- ADC chain (without diodes) linear sum 153 mV; **with the diode correction 528 mV -> E_VAC = 0.53 V** (uncalibrated worst case, rounded up). The diode term dominates and is [E] (BAS21 and bridge-diode V_F at the sense current over 0-50 C are not datasheet-guaranteed at these currents).
- **No-compare dead band on the measured V_AC_pk: 7.84-10.31 V** (PFB band 8.37-9.78 V widened by E_VAC 0.53 V each side). Firmware compares only outside it: V_AC_pk > 10.31 V on every half-cycle for >= t_w max 55 ms -> PFB_OK must be 1; V_AC_pk < 7.84 V for >= 63 ms -> PFB_OK must be 0 (the HU12 skew rules still apply around loss and return).
- Margin at the lowest supported line: 17.5 VAC x sqrt2 = 24.7 V peak at the EMF; the terminal peak under load stays far above 10.31 V (round2 section 2), so the dead band never masks normal operation.

