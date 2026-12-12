"""Round 9 (reviewer #3 7645381608, finding 1; lead instruction on round 9).

Finding: the round-8 per-band products (C 87.0 J, D 73.3 J, E 55.9 J) bound fixed-band clearing only; a single
healthy-crowbar event whose current moves between bands (e.g. D then C) was not bounded.

Cumulative bound (no band enumeration):
  (1) Always |i_RS| <= |i_F1| (round8 section 1 inequalities), so the energy into R_S is
        E_RS <= R_S,max * integral(i_F1^2 dt)            (pre-arc)  +  P_E * T_ARC   (arcing, not credited)
  (2) Pointwise floor while the healthy crowbar holds the event: I_F1 >= I_min = 2.773 In (worst source
      17.5 VAC, R_th 10.9 ohm, V_FIRE 12 V; envelope max(|e| - 12 V, 0)/R_th, reviewer-confirmed in round 9).
  (3) F1 lemma. Take the fuse element temperature rise as theta(t) = integral h(t - s) i(s)^2 ds with h > 0 and
      non-increasing (any passive RC thermal network seen at the element; first order is the special case), melt
      at theta = K. Among histories with i^2 >= I_min^2 from any start state (pre-heat only lowers the budget),
      integral(i^2) up to melt is maximised by constant I_min:  integral(i^2) <= I_min^2 * t_m(I_min).
      Proof: write i^2 = I_min^2 + x(s), x >= 0. Melt at t needs I_min^2 H(t) + integral h(t-s) x ds = K
      (H = integral of h). Since h(t-s) >= h(t), integral x <= (K - I_min^2 H(t)) / h(t), so
      integral(i^2) <= f(t) = I_min^2 t + (K - I_min^2 H(t)) / h(t); f'(t) = -(K - I_min^2 H(t)) h'(t)/h(t)^2 >= 0
      for t <= t_m(I_min), so the maximum is at t = t_m(I_min), where x = 0. Also I^2 t_m(I) = K H^-1(u)/u with
      u = K/I^2; H is concave so H^-1(u)/u is non-decreasing in u: the clear-I^2t grows as current falls, so the
      low-current end of the range governs.
      IEC 60127-2 sheet 3 (time-lag) gate at 2.75 In: operating time <= 10 s, and I_min >= 2.75 In, so
        Q_pa <= (2.75 In)^2 * 10 s = 4.727 A^2 s,  applied with k_F = 1.25 (cold ambient below the 23 degC test
        ambient, element non-linearity / M-effect, tolerance). Pre-heat (thermal memory) only reduces it.
  (4) E_RS <= R_S,max * k_F * Q_pa + P_E * T_ARC, for any band sequence of one continuous event (AC present).
Then the hottest prehistory is carried with the x1.25 energy margin and PL1 / T_TCO1 rechecked at ratio 0.379.
A numerical check runs random mixed-band histories through two-pole fuse models (it is a check, not the bound).
"""
import math, random
import round6 as r6
import round7 as r7
import round8 as r8

IN = r8.IN
RS_HI = r8.RS_HI
TA, CT = r6.TA, r6.CT
EM = r6.EM
LINE = r8.LINE
RATIO = 0.379
P_E = 139.79           # round8 band-E power bound (V_max^2 / R_S,min), used for the arc interval
T_ARC = r8.T_ARC
K_F = 1.25
G_C, T_C = 2.75, 10.0  # IEC 60127-2 sheet 3 gate: 2.75 In -> <= 10 s
I_MAX = 31.0           # fired prospective rms bound (round6), A


def floor():
    v, rth, vf, n = 17.5, 10.9, 12.0, 20000
    s = sum(max(abs(math.sqrt(2) * v * math.sin(2 * math.pi * k / n)) - vf, 0.0) ** 2 for k in range(n)) / n
    return math.sqrt(s) / rth


def model_check(seed=9, n=4000):
    """Two-pole fuse models h = A1 e^-t/t1 + A2 e^-t/t2, K calibrated so a constant 2.75 In melts at exactly 10 s.
    Random piecewise histories (each segment I in [I_min, 12 In], 0.05-3 s), random pre-heat. Report max ratio of
    integral(i^2) at melt to the lemma bound (2.75 In)^2 x 10 s."""
    rnd = random.Random(seed)
    imin = floor()
    worst = (0.0, None)
    models = [(1.0, 0.0, 2.0, 1.0), (1.0, 0.0, 20.0, 1.0), (0.7, 0.3, 1.0, 60.0), (0.3, 0.7, 0.5, 15.0),
              (0.5, 0.5, 3.0, 300.0)]
    for a1, a2, t1, t2 in models:
        h = lambda t: a1 * math.exp(-t / t1) + a2 * math.exp(-t / t2)
        H = lambda t: a1 * t1 * (1 - math.exp(-t / t1)) + a2 * t2 * (1 - math.exp(-t / t2))
        K = (G_C * IN) ** 2 * H(T_C)
        bound = (G_C * IN) ** 2 * T_C
        dt = 0.005
        for _ in range(n // len(models)):
            pre = rnd.random() * 0.6     # pre-heat as a fraction of K, split over the two poles
            s1, s2 = pre * K * a1 / (a1 + a2 or 1), pre * K * a2 / (a1 + a2 or 1)
            q = t = 0.0
            seg_t, cur = 0.0, imin
            while t < 60:
                if seg_t <= 0:
                    seg_t = rnd.uniform(0.05, 3.0)
                    cur = rnd.choice((imin, imin, rnd.uniform(imin, 12 * IN), rnd.uniform(4 * IN, 10 * IN)))
                i2 = cur * cur
                s1 = s1 * math.exp(-dt / t1) + a1 * t1 * (1 - math.exp(-dt / t1)) * i2
                s2 = (s2 * math.exp(-dt / t2) + a2 * t2 * (1 - math.exp(-dt / t2)) * i2) if a2 else 0.0
                q += i2 * dt; t += dt; seg_t -= dt
                if s1 + s2 >= K:
                    break
            worst = max(worst, (q / bound, (a1, a2, t1, t2, round(t, 2), round(pre, 2))))
    return worst


def main():
    print("## Round 9: cumulative residual bound for one healthy-crowbar event through band changes\n")
    imin = floor()
    print(f"**Floor.** I_F1 >= {imin:.3f} A rms = {imin / IN:.3f} In (17.5 VAC, R_th 10.9 ohm, V_FIRE 12 V), above the "
          f"{G_C} In gate, for either latch state (round 9 reviewer check).\n")
    q = (G_C * IN) ** 2 * T_C
    e_pre = RS_HI * K_F * q
    e_arc = P_E * T_ARC
    e = e_pre + e_arc
    print(f"**F1 lemma.** Q_pa <= (2.75 In)^2 x 10 s = {q:.3f} A^2 s for ANY history with I >= I_min (proof in the "
          f"docstring); x k_F {K_F} = {K_F * q:.3f} A^2 s.\n")
    print(f"**Cumulative bound.** E_RS <= R_S,max {RS_HI:.2f} ohm x {K_F * q:.3f} A^2 s = {e_pre:.1f} J (pre-arc) + "
          f"{P_E} W x {T_ARC} s = {e_arc:.1f} J (arc) = **{e:.1f} J** for any band sequence of one event. "
          f"It is below the round-8 carried residual 87.0 J, so the **operative envelope keeps 87.0 J** "
          f"(now proven for band changes, not only fixed bands).\n")
    # reviewer's illustrative D -> C history
    i2d, i2c = (4.0 * IN) ** 2, (G_C * IN) ** 2
    qd = 3.1 * i2d + 7.0 * i2c
    print(f"**Reviewer illustration (3.1 s at the band-D power bound, then 7.0 s at the band-C bound, 133.52 J).** "
          f"Its F1 integral is at least 3.1 s x (4 In)^2 + 7.0 s x (2.75 In)^2 = {qd:.3f} A^2 s > {q:.3f} A^2 s "
          f"(x{qd / q:.2f}): F1 has melted before that history completes, so it cannot occur in one event.\n")
    pres = r7.pre_states()
    hmax = max(h for h, _ in pres.values()); dmax = max(d for _, d in pres.values())
    print(f"Hottest prehistory carried (max over (a), (b1), (b2): {hmax:.1f} J), residual x{EM}, adiabatic, core at "
          f"{P_E} W, ratio {RATIO}:\n")
    print("| Residual carried | x1.25 | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.379 | vs 118 / 123 degC |")
    print("|---|---|---|---|---|---|---|")
    res = {}
    for nm, ee in (("cumulative bound", e), ("operative (round 8, retained)", 87.0)):
        j = r7.row(hmax, dmax, P_E, ee)
        pl = TA + RATIO * (j["ts"] - TA)
        res[nm] = (j, pl)
        print(f"| {nm} {ee:.1f} J | {EM * ee:.1f} J | {j['tc']:.1f} | {j['ts']:.1f} | {j['tco']:.1f} | {pl:.1f} | "
              f"{LINE - pl:+.1f} / {123 - pl:+.1f} K |")
    jo, plo = res["operative (round 8, retained)"]
    print(f"\nEnvelope (operative, unchanged): T_core <= {math.ceil(jo['tc'])} degC, T_S <= {math.ceil(jo['ts'])} degC, "
          f"T_TCO1 <= {math.ceil(jo['tco'])} degC -> T_m >= 210 degC holds; PL1 <= {plo:.1f} degC at 0.379.")
    budget = (CT * (LINE - TA) / RATIO - hmax) / EM
    kq87 = (87.0 - e_arc) / (RS_HI * q)
    kq118 = (budget - e_arc) / (RS_HI * q)
    print(f"Headroom on the fuse lemma: the 87.0 J carry allows Q_pa up to {kq87:.2f} x (2.75 In)^2 x 10 s "
          f"(k_F used {K_F}); PL1 <= 118 degC at 0.379 allows {budget:.1f} J before margin, i.e. Q_pa up to "
          f"{kq118:.2f} x.\n")
    w = model_check()
    print(f"**Model check (not the bound).** Five two-pole fuse models, random mixed-band histories with random "
          f"pre-heat, I >= I_min: max integral(i^2) at melt / lemma bound = {w[0]:.4f} (<= 1 expected; worst "
          f"model/history {w[1]}).\n")
    print("**Condition.** One continuous event with AC present (the pointwise floor holds throughout). A line "
          "interruption during clearing ends the event (i = 0 breaks the floor); a sequence of interrupted events is "
          "not covered by this bound and is listed as an open item (Q-R9-1).")


if __name__ == "__main__":
    main()
