"""Round 10 (reviewer #3 7645557900, blocker; lead's suggested approach).

Finding: the round-9 floor 2.773 In is a full-cycle RMS value, but the round-9 F1 lemma assumed an INSTANTANEOUS
floor (i^2 >= I_min^2 at every instant). The instantaneous current is zero near every zero crossing.

Fix: apply the lemma to the per-cycle RMS history and justify cycle averaging.
  (a) IEC 60127 time-current gates (2.75 In -> <= 10 s) are stated for an AC test current in RMS, so the reference
      point already contains the zero crossings (lead premise; IEC 60127-1 test-current clause to be confirmed against
      the standard text under H-RS, it was not accessed here).
  (b) Per-cycle form. Every whole line cycle k of one fired event has I_rms,k >= I_min = 2.773 In (the floor is the
      pointwise envelope max(|e| - 12 V, 0)/10.9 ohm, whose RMS over ANY one-period window is the same, independent
      of the window phase). The lemma applied to the cycle-mean heating history q_k = I_rms,k^2 gives
      sum_k I_rms,k^2 T <= I_min^2 t_m(I_min) <= (2.75 In)^2 x 10 s = 4.727 A^2 s (x k_F 1.25).
      The leftover partial cycles at the start and at the end are bounded on the R_S side directly: each <= one
      cycle at the peak R_S current, x2 margin. Peak |i_RS| <= max(a, b + c |i_F1,pk|) with |i_F1,pk| <= 44.7 A.
      (Using F1 peak current instead would be 44.7^2 x T = 33 A^2 s per cycle, but R_S energy only needs i_RS.)
  (c) Validity of cycle averaging: the element thermal time constant at multi-second pre-arc times. No tau is
      published for 0034.3111. Estimate [E]: first-order K = Q_ad (adiabatic melting I^2t) and I_inf^2 = K/tau, so
      tau = Q_ad / I_inf^2. Datasheet melting I^2t 0.238 A^2s (typical; taken x0.5 = 0.119 A^2s as a floor) and
      I_inf <= 2.1 In (IEC: 2.1 In operates <= 120 s) give tau >= 0.119 / (2.1 x 0.25)^2 = 0.43 s = 26 line cycles.
      Ripple: at equal cycle-mean heating a waveform with a higher crest of the within-cycle temperature excursion
      melts no later; the floor waveform (zero dwell, then peaks) has a larger excursion than the sine of the IEC
      reference, so it melts no later than the sine at the same RMS. Checked numerically below with instantaneous
      (not cycle-averaged) kernels calibrated so a 2.75 In SINE melts at exactly 10 s.
"""
import math, random
import round6 as r6
import round7 as r7
import round8 as r8
import round9 as r9

IN, RS_HI, RS_LO = r8.IN, r8.RS_HI, r8.RS_LO
EM, LINE = r6.EM, r8.LINE
RATIO = 0.379
P_E, T_ARC, K_F = r9.P_E, r9.T_ARC, r9.K_F
F_LINE = 60.0
T_CYC = 1.0 / F_LINE
I_PK = 44.7                       # peak I_F1 (round5 section 1b)
Q_AD_TYP, Q_AD = 0.238, 0.119     # FST T 0.25 A melting I2t typ (datasheet 16.11.2026) and x0.5 floor [E]
I_INF = 2.1 * IN                  # upper bound on the minimum fusing current (IEC 2.1 In <= 120 s)


def bound():
    a = r8.VF_MAX / RS_LO
    b = r8.V0 / RS_LO
    c = r8.R_CB / RS_LO
    irs_pk = max(a, b + c * I_PK)
    q = (r9.G_C * IN) ** 2 * r9.T_C
    e_cyc = RS_HI * K_F * q
    e_part = 2 * 2 * T_CYC * RS_HI * irs_pk ** 2          # start + end partial cycle, each one cycle at peak, x2
    e_arc = P_E * T_ARC
    return dict(a=a, b=b, c=c, irs_pk=irs_pk, q=q, e_cyc=e_cyc, e_part=e_part, e_arc=e_arc,
                e=e_cyc + e_part + e_arc)


# ---- numerical check with instantaneous waveforms ------------------------------------------------------------
DT = 2.0e-4
W = 2 * math.pi * F_LINE


def kernels():
    tau_min = Q_AD / I_INF ** 2
    return [("1st order tau %.2f s" % tau_min, ((1.0, tau_min),)),
            ("1st order tau 0.86 s", ((1.0, 0.86),)),
            ("1st order tau 1.7 s", ((1.0, 1.7),)),
            ("1st order tau 5 s", ((1.0, 5.0),)),
            ("2-pole 0.7/%.2f s + 0.3/20 s" % tau_min, ((0.7, tau_min), (0.3, 20.0)))]


def run(poles, wave, K, tmax, pre=0.0):
    st = [pre * K * a / sum(p[0] for p in poles) for a, _ in poles]
    dec = [math.exp(-DT / t) for _, t in poles]
    gain = [a * t * (1 - math.exp(-DT / t)) for a, t in poles]
    q = t = 0.0
    while t < tmax:
        i = wave(t)
        i2 = i * i
        for j in range(len(st)):
            st[j] = st[j] * dec[j] + gain[j] * i2
        q += i2 * DT
        t += DT
        if sum(st) >= K:
            return t, q
    return None, q


def sine(irms, ph=0.0):
    return lambda t: math.sqrt(2) * irms * abs(math.sin(W * t + ph))


def env(v, vf, rth, ph=0.0):
    return lambda t: max(abs(math.sqrt(2) * v * math.sin(W * t + ph)) - vf, 0.0) / rth


def calibrate(poles):
    """K such that a 2.75 In sine melts at exactly 10 s (instantaneous model)."""
    st = [0.0] * len(poles)
    dec = [math.exp(-DT / t) for _, t in poles]
    gain = [a * t * (1 - math.exp(-DT / t)) for a, t in poles]
    f = sine(r9.G_C * IN)
    t, hi = 0.0, 0.0
    while t < r9.T_C:
        i2 = f(t) ** 2
        for j in range(len(st)):
            st[j] = st[j] * dec[j] + gain[j] * i2
        hi = max(hi, sum(st))
        t += DT
    return hi


def check(seed=10, n=24):
    rnd = random.Random(seed)
    q_ref = (r9.G_C * IN) ** 2 * r9.T_C
    rows = []
    for name, poles in kernels():
        K = calibrate(poles)
        tf, qf = run(poles, env(17.5, 12.0, 10.9), K, 60.0)
        worst = 0.0
        for _ in range(n):
            ph = rnd.uniform(0, math.pi)
            base = env(17.5, 12.0, 10.9, ph)
            segs, t0 = [], 0.0
            while t0 < 30.0:
                d = rnd.uniform(0.02, 3.0)
                kind = rnd.random()
                if kind < 0.4:
                    ex = None
                else:
                    ex = env(rnd.uniform(17.5, 33.0), rnd.uniform(0.0, 12.0), rnd.uniform(3.0, 40.0), rnd.uniform(0, math.pi))
                segs.append((t0, t0 + d, ex))
                t0 += d

            def wave(t, segs=segs, base=base):
                for s0, s1, ex in segs:
                    if s0 <= t < s1:
                        return base(t) + (ex(t) if ex else 0.0)
                return base(t)
            _, q = run(poles, wave, K, 30.0, pre=rnd.random() * 0.5)
            worst = max(worst, q / q_ref)
        rows.append((name, tf, qf / q_ref, worst))
    return rows


def main():
    print("## Round 10: per-cycle form of the round-9 cumulative bound\n")
    B = bound()
    tau_min = Q_AD / I_INF ** 2
    print(f"**Floor (per cycle).** Every whole line cycle of one fired event: I_rms,k >= {r9.floor():.3f} A = "
          f"{r9.floor() / IN:.3f} In (window-phase independent).\n")
    print(f"**Whole cycles (lemma on the per-cycle heating history).** sum I_rms,k^2 T <= (2.75 In)^2 x 10 s = "
          f"{B['q']:.3f} A^2 s; x k_F {K_F} -> R_S,max {RS_HI:.2f} ohm x {K_F * B['q']:.3f} A^2 s = {B['e_cyc']:.1f} J.\n")
    print(f"**Partial cycles (start and end).** Peak |i_RS| <= max(a {B['a']:.3f}, b {B['b']:.4f} + c {B['c']:.4f} x "
          f"{I_PK} A) = {B['irs_pk']:.3f} A; each partial cycle <= one cycle at that peak, x2: 2 x 2 x {T_CYC * 1e3:.2f} ms x "
          f"{RS_HI:.2f} ohm x {B['irs_pk']:.3f}^2 A^2 = {B['e_part']:.1f} J.\n")
    print(f"**Arc.** {P_E} W x {T_ARC} s = {B['e_arc']:.1f} J (kept; overlaps the end partial cycle, not credited).\n")
    print(f"**Cumulative bound (per-cycle form): {B['e_cyc']:.1f} + {B['e_part']:.1f} + {B['e_arc']:.1f} = "
          f"{B['e']:.1f} J** <= carried 87.0 J: {'yes' if B['e'] <= 87.0 else 'NO - STOP'}.\n")
    print(f"**Element time constant (c) [E].** tau >= Q_ad / I_inf^2 = {Q_AD} A^2 s (0.5 x typ {Q_AD_TYP}) / "
          f"({I_INF:.4f} A)^2 = {tau_min:.2f} s = {tau_min / T_CYC:.0f} line cycles ({T_CYC * 1e3:.1f} ms); one cycle "
          f"changes a first-order state by <= T/tau = {T_CYC / tau_min * 100:.1f} %.\n")
    pres = r7.pre_states()
    hmax = max(h for h, _ in pres.values()); dmax = max(d for _, d in pres.values())
    print(f"Joint with the hottest prehistory ({hmax:.1f} J), residual x{EM}, ratio {RATIO}:\n")
    print("| Residual carried | x1.25 | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.379 | vs 118 / 123 degC |")
    print("|---|---|---|---|---|---|---|")
    for nm, ee in (("per-cycle cumulative bound", B["e"]), ("operative (carried)", 87.0)):
        j = r7.row(hmax, dmax, P_E, ee)
        pl = r6.TA + RATIO * (j["ts"] - r6.TA)
        print(f"| {nm} {ee:.1f} J | {EM * ee:.1f} J | {j['tc']:.1f} | {j['ts']:.1f} | {j['tco']:.1f} | {pl:.1f} | "
              f"{LINE - pl:+.1f} / {123 - pl:+.1f} K |")
    print("\nEnvelope (operative, unchanged): T_core <= 383 degC, T_S <= 219 degC, T_TCO1 <= 210 degC, PL1 <= 110.6 "
          "degC at 0.379.\n")
    print("**Instantaneous-waveform check (not the bound).** Kernels calibrated so a 2.75 In SINE melts at exactly "
          "10 s; waveforms are the real envelope max(|e| - V, 0)/R with zero crossings (no cycle averaging), random "
          "phase, random mixed-band additions, random pre-heat up to 0.5 K:\n")
    print("| Kernel | floor waveform alone: melt (s) | its integral(i^2) / 4.727 | worst mixed history / 4.727 |")
    print("|---|---|---|---|")
    ok = True
    for name, tf, qf, w in check():
        ok &= (qf <= 1.0 and w <= 1.0)
        print(f"| {name} | {tf:.2f} | {qf:.3f} | {w:.3f} |")
    print(f"\nAll ratios <= 1 (before k_F {K_F}): {'yes' if ok else 'NO'}.")


if __name__ == "__main__":
    main()
