## Round 7 section 1: joint prehistory x residual bound, in-scope O18 paths

Limits (lead Q-R7-1): FR-PC HDT(0.45 MPa) >= 138 degC -> plastic peak limit 123 degC; every in-scope row <= 118 degC (5 K margin). TCO1 corner Tf <= 98 degC (+5 K), f >= 0.9, tau_T <= 10 s (unchanged). Energy margin x1.25; T_a 45.0 degC.

**Conditions of the bound** (upper coupling assumptions, each verified at the bench or a named hold): PL1/surface-rise ratio <= 0.446 with the R_S shield (mechanical v1.4 shield; measured rho_pl at P-RS (f)); TCO1 body/surface-rise ratio <= 0.95 (sets the T_m requirement) and >= 0.9 (sets opening); TCO1 lag tau_T <= 10 s; R_S network C_c 0.4 / C_s 1.8 J/K, R_cs 3 K/W, R_sa 40 K/W [E] (removing R_sa is the adiabatic upper bound, so R_sa only enters X_open, where a larger R_sa lowers the bound's b-term and is covered by measured k_T at P-RS (f)); P_CNF 9.24 W and the residual energies from round5 section 1 (optimiser + vertex + firing-threshold seeding).

| Prehistory | Residual | T_core | T_S plateau | T_TCO1 (f 0.95) | PL1 shield | <= 118? |
|---|---|---|---|---|---|---|
| (a) detector-governed steady at the 1.4 W trip ceiling | full-wave fired residual 49.5 J @ 139.79 W | 234.0 | 129.9 | 125.6 | 82.9 | yes |
| (a) detector-governed steady at the 1.4 W trip ceiling | full-wave fired residual 49.5 J @ 53.81 W | 205.5 | 129.9 | 125.6 | 82.9 | yes |
| (a) detector-governed steady at the 1.4 W trip ceiling | half-wave fired clearing 6.782 W x 10.1 s | 154.3 | 140.7 | 135.9 | 87.7 | yes |
| (a) detector-governed steady at the 1.4 W trip ceiling | none (state alone) | 105.2 | 101.8 | 98.9 | 70.3 | yes |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | full-wave fired residual 49.5 J @ 139.79 W | 242.3 | 137.9 | 133.2 | 86.4 | yes |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | full-wave fired residual 49.5 J @ 53.81 W | 213.7 | 137.9 | 133.2 | 86.4 | yes |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | half-wave fired clearing 6.782 W x 10.1 s | 162.3 | 148.7 | 143.5 | 91.3 | yes |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | none (state alone) | 113.7 | 109.8 | 106.5 | 73.9 | yes |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | full-wave fired residual 49.5 J @ 139.79 W | 313.2 | 196.9 | 189.3 | 112.8 | yes |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | full-wave fired residual 49.5 J @ 53.81 W | 278.5 | 196.9 | 189.3 | 112.8 | yes |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | half-wave fired clearing 6.782 W x 10.1 s | 221.3 | 207.7 | 199.5 | 117.6 | yes |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | none (state alone) | 191.4 | 168.8 | 162.6 | 100.2 | yes |
| **JOINT: max prehistory enthalpy 272.3 J + max residual 68.5 J x1.25 = 85.6 J at 139.79 W** | (dominates every row above) | 350.1 | 207.7 | 199.5 | 117.6 | yes |

**Operative in-scope envelope (round 7):** T_core <= 351 degC (R_S sacrificial in fault paths), T_S <= 208 degC, T_TCO1 <= 200 degC (T_m requirement), PL1 <= 117.6 degC with the shield vs the 123 degC limit (margin 5.4 K; required >= 5 K).
Bench release rows (P-RS (g), > 118 degC = release blocker): T2 (b2 + full-wave residual) PL1 112.8 degC; T2 + half-wave (b2 + half-wave clearing; reviewer 117.58 degC) PL1 117.6 degC.
Detector trip ceiling: rows from (a) are not the maximum; lowering the ceiling does not change the commanded-not-fired rows (detector already tripped, crowbar unable to fire below V_FIRE), so the 1.4 W ceiling and its +0.265 W no-false-trip margin are unchanged.

**Out of the analytic envelope (independent double faults, lead round-7 #2):** every crowbar-failed transition combined with an R_S fault, from either pre-state (round6 rows 3, 4, 4b, R4, R5; the reviewer 1.4 W + 8.50 W x 9 s + 53.40 W x 3.1 s history, 131.68 degC). With a healthy crowbar, a non-firing state is commanded-not-fired and bounded by P_CNF 9.24 W; 4.32 In is the full-wave fired minimum, not a guaranteed firing threshold, and is not used as one. Exposure is limited by H-RS-ST (<= 24 h). The round6 row 4 (band D, crowbar held off) PL1 112.7 degC stays a P-RS (g) bench release check (> 115 degC blocks release, as ruled); no closed-form bound is claimed for those paths.

## Round 7 section 2: DU5 late readiness and HU12 deadline (arithmetic)

Poll period assumed by firmware: 10 ms (74HC165 / VBR_OK and the PFB_OK GPIO + V_AC_pk evaluation).

DU5 cases (t from branch enable; VBR_OK sample valid = completed poll <= 20 ms old):
- normal: first valid VBR_OK = 1 in [100, 110] ms -> BL_EN and radio at that poll (<= 110 ms).
- late-ready: first valid VBR_OK = 1 in (110, 150] ms -> radio released by the 110 ms timer (cap 150 ms); BL_EN at the first poll with a fresh valid VBR_OK = 1 (e.g. ready at 120 ms -> BL_EN <= 130 ms); no UI_BR_NOT_READY. Electrical state at BL_EN is the round5 section 3b timeout-path state (V_BR >= 3.22 V, DU3 traffic): margin +0.893 V.
- timeout: no valid VBR_OK = 1 by 150 ms -> radio already released (<= 110 ms timer, <= 150 ms cap); BL_EN waits for a fresh valid sample; UI_BR_NOT_READY raised at 150 ms.

HU12 deadline = t_ref + qualification allowance + 100 ms + one poll (10 ms).
- qualification allowance: window + one poll (expectation recognised at a poll): return 55 + 10 = 65 ms; loss 63 + 10 = 73 ms. Qualification runs during suspension, so the allowance is an upper bound (0 if the window completed before resume).
- dwell: strictly > 100 ms counted on the 10 ms grid from the first enabled disagreeing poll -> fault at the poll 110 ms after dwell start.
- return, AC_OK never re-qualifies: t_ref = AC return + 1666 ms -> fault <= 1666 + 65 + 100 + 10 = 1841 ms after AC return.
- return, AC_OK re-qualifies at t_q < 1666 ms: fault <= t_q + 175 ms.
- loss (comparison not suspended): t_ref = first poll with V_AC_pk < 7.84 V -> fault <= t_ref + 183 ms.
