## Round 11: direct phase-resolved bound on F1 clearing integral(i^2) over the admitted kernel class

Lemma bound: (2.75 In)^2 x 10 s = 4.727 A^2 s. Floor: pointwise (max(|e| - 12 V, 0)/10.9 ohm)^2 at 17.5 VAC, 60 Hz (per-cycle RMS 2.773 In). Step T/64 = 260 us. Kernel (a1, tau1, a2, tau2, gamma).

**Screen.** 1945 kernels (444 first order, 1501 two-body; gamma 0-4.2; structured grid + 1500 log-uniform random). Admitted by the FST/IEC gates: **29**. Coarse bound (4 start phases, adjoint nodes every 4 cycles):

| Subclass | admitted | worst coarse r |
|---|---|---|
| first order, gamma = 0 | 0 | nan |
| first order, gamma > 0 | 0 | nan |
| two-body, gamma = 0 | 11 | 0.9979 |
| two-body, gamma > 0 | 18 | 1.0450 |

Rejections (a kernel can fail several): {'2.1 In > 120 s': 523, '4 In outside 0.15-3 s': 1347, '10 In outside 20-300 ms': 1444, '1.5 In melts': 1146}. Admitted tau1 range 0.43-3.34 s.

**Refinement.** Batched coordinate search (tau1, tau2, a, gamma) from the 3 worst admitted kernels, 4 shrinking rounds; 360 admitted kernels evaluated in total.

| Kernel (a1, tau1, a2, tau2, gamma) | coarse r | fine r (16 phases, nodes each cycle) | phase spread | node-only r | floor melt s |
|---|---|---|---|---|---|
| (0.950, 0.430 s, 0.050, 42.40 s, 1.28) | 1.0599 | 0.9881 | 0.0007 | 0.9807 | 9.58 |
| (0.950, 0.430 s, 0.050, 40.32 s, 1.97) | 1.0591 | 0.9863 | 0.0007 | 0.9786 | 9.56 |
| (0.950, 0.430 s, 0.050, 39.31 s, 1.43) | 1.0574 | 0.9870 | 0.0007 | 0.9798 | 9.57 |
| (0.950, 0.430 s, 0.050, 39.31 s, 1.28) | 1.0564 | 0.9873 | 0.0007 | 0.9803 | 9.58 |
| (0.950, 0.430 s, 0.050, 37.38 s, 2.52) | 1.0561 | 0.9847 | 0.0008 | 0.9771 | 9.55 |
| (0.950, 0.430 s, 0.050, 37.38 s, 2.37) | 1.0561 | 0.9849 | 0.0007 | 0.9773 | 9.55 |
| (0.950, 0.430 s, 0.050, 37.38 s, 2.27) | 1.0561 | 0.9850 | 0.0007 | 0.9775 | 9.55 |
| (0.950, 0.430 s, 0.050, 37.38 s, 2.22) | 1.0560 | 0.9851 | 0.0007 | 0.9776 | 9.55 |

**Worst admitted r = 1.0560** at (0.950, 0.430 s, 0.050, 37.38 s, 2.12) (max over every admitted kernel evaluated: fine bound for the top 8, coarse bound, which is also a bound, for the rest).

Checks on the worst kernel: impulse-then-floor family attains 0.9728; worst of 96 random mixed-band histories with pre-heat 0.9466; both <= the bound 0.9852: yes.

Outside the class (tau1 0.1-0.3 s, 18 kernels): admitted by the gates 1, worst r 1.0011.

**Result: worst r = 1.0560 -> covered by the carried 87.0 J (1.0 < r <= 1.25).** Margin left inside k_F 1.25: 1.184 (= k_F / r).

Direct residual (the bound covers the whole event, start and end phases included, so the round-10 partial-cycle term is not needed): E_RS <= 8.61 ohm x 1.25 x 1.0560 x 4.727 A^2 s + arc 14.0 J = **67.7 J** (round-10 figure 71.2 J; carried 87.0 J: covered). The carried 87.0 J covers r <= 1.435 with k_F 1.25 kept, r <= 1.794 with k_F spent.

Joint with the hottest prehistory (272.3 J), residual x1.25, ratio 0.379:

| Residual carried | x1.25 | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.379 | vs 118 / 123 degC |
|---|---|---|---|---|---|---|
| direct bound (round 11) 67.7 J | 84.6 J | 348.7 | 207.2 | 199.1 | 106.5 | +11.5 / +16.5 K |
| round-10 figure 71.2 J | 89.0 J | 355.0 | 209.2 | 201.0 | 107.2 | +10.8 / +15.8 K |
| operative (carried) 87.0 J | 108.8 J | 382.1 | 218.2 | 209.5 | 110.6 | +7.4 / +12.4 K |

Held under H-RS: IEC 60127 AC test-current premise; FST 0034.3111 curve and thermal memory; element tau >= 0.43 s and a first-order or two-body element with R rising with temperature (gamma 0-4.2); 60 Hz line; one continuous event (interrupted clearing: H-RS-PULSE). The kernel parameters and start phase are swept (grid + random + local search), not proven over the continuum.
