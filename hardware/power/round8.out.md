## Round 8 section 1: in-scope fired topology, proven residual maximum, full in-scope table

**Topology.** In scope (one fault): the R_S/line fault is downstream of TCO1/R_S with the crowbar healthy. The round-5/round-7 'half-wave' rows used the round-5 'half' solver mode, which models **one crowbar diode open** (a crowbar failure); with an R_S fault that is a double fault and out of scope. The in-scope half-wave path is a **main-bridge diode short with a healthy crowbar**: the downstream load is polarity-asymmetric (R_f+ and R_f- independent, each 0 ... open). Both polarities can fire.

**Analytic residual bound.** a = V_FIRE,max/R_S,min = 1.5404 A, b = V0/R_S,min = 0.4493 A (V0 3.50 V), c = R_CB/R_S,min = 0.0642. mean(i_RS^2) <= min(I^2, a^2 + (b + c I)^2).

| Band (I_F1/In) | sup mean(i_RS^2) x R_S,max W | t_clear,max s | E bound J | old band bound J |
|---|---|---|---|---|
| C 2.75-4.0 | 8.61 | 10.10 | **87.0** | 87.0 |
| D 4.0-10.0 | 23.63 | 3.10 | **73.3** | 166.8 |
| E 10.0- | 139.79 | 0.40 | **55.9** | 55.9 |

Band C cannot be excluded analytically: below a = 1.54 A rms an unlatched R_S can carry the whole F1 current, so the refinement gives nothing there and the band-C allowance stands. **Proven in-scope residual maximum = 87.0 J (band C, 8.61 W x 10.1 s)**; the round-5/7 figures 49.5 J and 68.5 J were search results, not bounds, and are withdrawn as bounds.

**Search check (not the bound).** 12960 points (grid over V, R_th, V_FIRE, R_f+ x R_f-, R_S; random; knife-edge seeds). Fired: 12895. Max residual found 50.4 J at 4.99 W, I_F1 3.92 In (17.5 VAC, R_th 10.90, V_FIRE 12.0, R_f+ 1.65, R_f- 0.624, R_S 8.61). Min fired I_F1 found 3.85 In (17.5 VAC, R_th 10.90, V_FIRE 12.0, R_f+ 2.47, R_f- 2.46, R_S 7.79). Points above the analytic band bound: 0.

Every in-scope row (residual x1.25 energy margin, adiabatic; T_a 45.0 degC; PL1 limit 123 degC, required <= 118 degC):

| Prehistory | Residual | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.446 | PL1 @0.379 | PL1 @0.30 |
|---|---|---|---|---|---|---|---|
| (a) detector-governed steady at the 1.4 W trip ceiling | band C bound 87.0 J @ 8.61 W | 168.5 | 151.2 | 145.9 | 92.4 | 85.2 | 76.9 |
| (a) detector-governed steady at the 1.4 W trip ceiling | band D bound 73.3 J @ 23.63 W | 190.0 | 143.4 | 138.5 | 88.9 | 82.3 | 74.5 |
| (a) detector-governed steady at the 1.4 W trip ceiling | band E bound 55.9 J @ 139.79 W | 247.6 | 133.5 | 129.1 | 84.5 | 78.6 | 71.6 |
| (a) detector-governed steady at the 1.4 W trip ceiling | none (state alone) | 105.2 | 101.8 | 98.9 | 70.3 | 66.5 | 62.0 |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | band C bound 87.0 J @ 8.61 W | 176.5 | 159.2 | 153.5 | 95.9 | 88.3 | 79.3 |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | band D bound 73.3 J @ 23.63 W | 198.0 | 151.4 | 146.1 | 92.5 | 85.3 | 76.9 |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | band E bound 55.9 J @ 139.79 W | 255.9 | 141.5 | 136.7 | 88.1 | 81.6 | 74.0 |
| (b1) TCO1-capped commanded-not-fired steady (1.60 W) | none (state alone) | 113.7 | 109.8 | 106.5 | 73.9 | 69.5 | 64.4 |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | band C bound 87.0 J @ 8.61 W | 235.5 | 218.2 | 209.5 | **122.3** | 110.6 | 96.9 |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | band D bound 73.3 J @ 23.63 W | 257.4 | 210.4 | 202.1 | **118.8** | 107.7 | 94.6 |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | band E bound 55.9 J @ 139.79 W | 326.2 | 200.5 | 192.7 | 114.4 | 103.9 | 91.7 |
| (b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W) | none (state alone) | 191.4 | 168.8 | 162.6 | 100.2 | 91.9 | 82.1 |
| **JOINT: max prehistory 272.3 J + max residual 87.0 J x1.25 = 108.7 J at 139.79 W** | (dominates every row) | 382.0 | 218.2 | 209.5 | **122.3** | 110.6 | 96.9 |

Envelope: T_core <= 383 degC, T_S <= 219 degC, T_TCO1 <= 210 degC (T_m requirement). PL1 worst: ratio 0.446: 122.3 degC (EXCEEDS 118 by 4.3 K), ratio 0.379: 110.6 degC (OK), ratio 0.300: 96.9 degC (OK).
Residual budget at ratio 0.446 for PL1 <= 118 degC after the (b2) prehistory: 70.17 J before the x1.25 margin (needs 87.0 J). Shield ratio needed for the proven joint bound: <= 0.422.
Lead ruling #3 7645182839: fallback C (ratio <= 0.379) is the baseline -> worst in-scope PL1 110.6 degC (margin 12.4 K to 123 degC, 7.4 K to the 118 degC line). Round6 row 4 (bench check, > 115 degC blocks release): 112.7 degC at 0.446 -> 102.5 degC at 0.379. P-RS (g) calc values at 0.379: T2 + main-bridge diode short (b2 + band C) 110.6 degC; T2 (b2 + band D/E) <= 107.7 degC.

## Round 8 section 2: HU12 resume alignment (arithmetic)

Resume deadline R = AC return + 1666 ms (off the 10 ms grid in general). The comparison is first evaluated at the first poll at or after R: wait w in [0, 10) ms. The dwell starts at the first enabled disagreeing poll and the fault is raised 110 ms after it.
- AC return at 0.0 ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = 1666.0 ms, first enabled poll 1670 ms (w 4.0 ms), fault 1780 ms = 1780.0 ms after AC return (<= 1666 + 10 + 110 = 1786 <= 1841).
- AC return at 0.5 ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = 1666.5 ms, first enabled poll 1670 ms (w 3.5 ms), fault 1780 ms = 1779.5 ms after AC return (<= 1666 + 10 + 110 = 1786 <= 1841).
- AC return at 4.0 ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = 1670.0 ms, first enabled poll 1670 ms (w 0.0 ms), fault 1780 ms = 1776.0 ms after AC return (<= 1666 + 10 + 110 = 1786 <= 1841).
- AC return at 5.9 ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = 1671.9 ms, first enabled poll 1680 ms (w 8.1 ms), fault 1790 ms = 1784.1 ms after AC return (<= 1666 + 10 + 110 = 1786 <= 1841).
- AC return at 6.0 ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = 1672.0 ms, first enabled poll 1680 ms (w 8.0 ms), fault 1790 ms = 1784.0 ms after AC return (<= 1666 + 10 + 110 = 1786 <= 1841).
- AC return at 9.9 ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = 1675.9 ms, first enabled poll 1680 ms (w 4.1 ms), fault 1790 ms = 1780.1 ms after AC return (<= 1666 + 10 + 110 = 1786 <= 1841).
Rule: allowance = max(one poll for alignment, window + one poll if the expectation is not yet formed). Deadlines unchanged: never re-qualifies <= 1666 + max(10, 65) + 110 = 1841 ms; re-qualifies at t_q <= t_q + 175 ms; loss <= t_ref + 183 ms. Zero allowance is withdrawn.
