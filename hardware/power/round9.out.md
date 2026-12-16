## Round 9: cumulative residual bound for one healthy-crowbar event through band changes

**Floor.** I_F1 >= 0.693 A rms = 2.773 In (17.5 VAC, R_th 10.9 ohm, V_FIRE 12 V), above the 2.75 In gate, for either latch state (round 9 reviewer check).

**F1 lemma.** Q_pa <= (2.75 In)^2 x 10 s = 4.727 A^2 s for ANY history with I >= I_min (proof in the docstring); x k_F 1.25 = 5.908 A^2 s.

**Cumulative bound.** E_RS <= R_S,max 8.61 ohm x 5.908 A^2 s = 50.9 J (pre-arc) + 139.79 W x 0.1 s = 14.0 J (arc) = **64.8 J** for any band sequence of one event. It is below the round-8 carried residual 87.0 J, so the **operative envelope keeps 87.0 J** (now proven for band changes, not only fixed bands).

**Reviewer illustration (3.1 s at the band-D power bound, then 7.0 s at the band-C bound, 133.52 J).** Its F1 integral is at least 3.1 s x (4 In)^2 + 7.0 s x (2.75 In)^2 = 6.409 A^2 s > 4.727 A^2 s (x1.36): F1 has melted before that history completes, so it cannot occur in one event.

Hottest prehistory carried (max over (a), (b1), (b2): 272.3 J), residual x1.25, adiabatic, core at 139.79 W, ratio 0.379:

| Residual carried | x1.25 | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.379 | vs 118 / 123 degC |
|---|---|---|---|---|---|---|
| cumulative bound 64.8 J | 81.1 J | 343.4 | 205.6 | 197.6 | 105.9 | +12.1 / +17.1 K |
| operative (round 8, retained) 87.0 J | 108.8 J | 382.1 | 218.2 | 209.5 | 110.6 | +7.4 / +12.4 K |

Envelope (operative, unchanged): T_core <= 383 degC, T_S <= 219 degC, T_TCO1 <= 210 degC -> T_m >= 210 degC holds; PL1 <= 110.6 degC at 0.379.
Headroom on the fuse lemma: the 87.0 J carry allows Q_pa up to 1.79 x (2.75 In)^2 x 10 s (k_F used 1.25); PL1 <= 118 degC at 0.379 allows 121.2 J before margin, i.e. Q_pa up to 2.63 x.

**Model check (not the bound).** Five two-pole fuse models, random mixed-band histories with random pre-heat, I >= I_min: max integral(i^2) at melt / lemma bound = 0.9837 (<= 1 expected; worst model/history (0.7, 0.3, 1.0, 60.0, 8.39, 0.02)).

**Condition.** One continuous event with AC present (the pointwise floor holds throughout). A line interruption during clearing ends the event (i = 0 breaks the floor); a sequence of interrupted events is not covered by this bound and is listed as an open item (Q-R9-1).
