## Round 10: per-cycle form of the round-9 cumulative bound

**Floor (per cycle).** Every whole line cycle of one fired event: I_rms,k >= 0.693 A = 2.773 In (window-phase independent).

**Whole cycles (lemma on the per-cycle heating history).** sum I_rms,k^2 T <= (2.75 In)^2 x 10 s = 4.727 A^2 s; x k_F 1.25 -> R_S,max 8.61 ohm x 5.908 A^2 s = 50.9 J.

**Partial cycles (start and end).** Peak |i_RS| <= max(a 1.540, b 0.4493 + c 0.0642 x 44.7 A) = 3.318 A; each partial cycle <= one cycle at that peak, x2: 2 x 2 x 16.67 ms x 8.61 ohm x 3.318^2 A^2 = 6.3 J.

**Arc.** 139.79 W x 0.1 s = 14.0 J (kept; overlaps the end partial cycle, not credited).

**Cumulative bound (per-cycle form): 50.9 + 6.3 + 14.0 = 71.2 J** <= carried 87.0 J: yes.

**Element time constant (c) [E].** tau >= Q_ad / I_inf^2 = 0.119 A^2 s (0.5 x typ 0.238) / (0.5250 A)^2 = 0.43 s = 26 line cycles (16.7 ms); one cycle changes a first-order state by <= T/tau = 3.9 %.

Joint with the hottest prehistory (272.3 J), residual x1.25, ratio 0.379:

| Residual carried | x1.25 | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.379 | vs 118 / 123 degC |
|---|---|---|---|---|---|---|
| per-cycle cumulative bound 71.2 J | 89.0 J | 355.0 | 209.2 | 201.0 | 107.2 | +10.8 / +15.8 K |
| operative (carried) 87.0 J | 108.8 J | 382.1 | 218.2 | 209.5 | 110.6 | +7.4 / +12.4 K |

Envelope (operative, unchanged): T_core <= 383 degC, T_S <= 219 degC, T_TCO1 <= 210 degC, PL1 <= 110.6 degC at 0.379.

**Instantaneous-waveform check (not the bound).** Kernels calibrated so a 2.75 In SINE melts at exactly 10 s; waveforms are the real envelope max(|e| - V, 0)/R with zero crossings (no cycle averaging), random phase, random mixed-band additions, random pre-heat up to 0.5 K:

| Kernel | floor waveform alone: melt (s) | its integral(i^2) / 4.727 | worst mixed history / 4.727 |
|---|---|---|---|
| 1st order tau 0.43 s | 1.73 | 0.176 | 0.169 |
| 1st order tau 0.86 s | 3.47 | 0.353 | 0.342 |
| 1st order tau 1.7 s | 6.66 | 0.677 | 0.597 |
| 1st order tau 5 s | 9.49 | 0.965 | 0.704 |
| 2-pole 0.7/0.43 s + 0.3/20 s | 9.76 | 0.992 | 0.915 |

All ratios <= 1 (before k_F 1.25): yes.
