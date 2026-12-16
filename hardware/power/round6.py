"""Round 6 #1 (O18): conservative closed-form adiabatic envelope for R_S / TCO1 / plastic.

Model: the round-4/5 R_S two-node network (core C_c 0.4 J/K -- 3 K/W -- surface C_s 1.8 J/K -- 40 K/W -- ambient).
Bound: removing the surface->ambient conductance can only raise every node temperature (positive linear RC
network, comparison principle), so each residual burst is applied ADIABATICALLY (R_SA = inf), in closed form:
  H  = C_c*(Tc-Ta) + C_s*(Ts-Ta)   (enthalpy above ambient, H += P*t)
  D  = Tc - Ts                      (dD/dt = P/C_c - D/tau_D, tau_D = R_CS*C_c*C_s/(C_c+C_s))
  Tc = Ta + H/C_t + D*C_s/C_t ;  Ts = Ta + H/C_t - D*C_c/C_t ;  after the burst Ts -> Ta + H/C_t (never decays).
Prehistory: steady state (with loss) at the largest sub-trip dissipation. Energy margin x1.25 on every residual
(time stretched at the band power bound). TCO1 and plastic: worst steady coupling ratio applied to the adiabatic
surface plateau (lag and the PL observer time constant can only lower the peak of a monotone plateau).
"""
import math

TA = 45.0
CC, CS = 0.4, 1.8
CT = CC + CS
RCS, RSA = 3.0, 40.0
TAU_D = RCS * CC * CS / CT
EM = 1.25                       # energy margin on every residual
PL_SHIELD, PL_NOSHIELD, PL_NOAIR = (74 - 45) / (110 - 45), 0.615, 1.0
F_MAX = 0.95
PL_PEAK_LIM, PL_SUST_LIM = 115.0, 110.0
AC05_CAT = 200.0                # AC05-CS operating range upper limit, doc 28909 Rev 05-Dec-2024 p1


def steady(p):
    ts = p * RSA
    d = p * RCS
    return CC * (ts + d) + CS * ts, d


def burst(h, d, p, t):
    dinf = p * TAU_D / CC
    d2 = dinf + (d - dinf) * math.exp(-t / TAU_D)
    return h + p * t, d2


def temps(h, d):
    return TA + h / CT + d * CS / CT, TA + h / CT


def run(pre_p, segs, label, margin=EM):
    h, d = steady(pre_p)
    tc_max = temps(h, d)[0]
    for p, e in segs:
        h, d = burst(h, d, p, margin * e / p)
        tc_max = max(tc_max, temps(h, d)[0])
    ts_plat = TA + h / CT
    rise = ts_plat - TA
    row = dict(label=label, pre=pre_p, E=sum(e for _, e in segs) * margin, tc=tc_max, ts=ts_plat,
               tco=TA + F_MAX * rise, pl1=TA + PL_SHIELD * rise, pl1n=TA + PL_NOSHIELD * rise, pl1a=TA + PL_NOAIR * rise)
    return row


def main():
    PA = 2.37
    # pre-states: band A steady (no TCO credit) and TCO1-capped steady (Tf 98/110 +5, f 0.80, k_T = f*R_SA)
    pres = {"replica cap 1.4 W (healthy detector)": 1.4, "A 2.37 W": PA, "TCO cap Tf110 f0.80": min(PA, (115 - 0.5 - TA) / (0.80 * RSA)),
            "TCO cap Tf98 f0.80": min(PA, (103 - 0.5 - TA) / (0.80 * RSA))}
    hw = (3.55 * 0.25) ** 2 * 8.61
    cases = [
        ("R1 fired residual 49.5 J @ 139.8 W", [(139.79, 49.5)]),
        ("R1' fired residual 49.5 J @ 53.81 W", [(53.81, 49.5)]),
        ("R2 half-wave fired 3.55 In x 10.1 s (gate, not interp.)", [(hw, hw * 10.1)]),
        ("R3 crowbar fails: band C 87 J", [(8.61, 87.0)]),
        ("R3 crowbar fails: band D 167 J", [(53.81, 167.0)]),
        ("R3 crowbar fails: band E 56 J", [(139.79, 56.0)]),
        ("R4 transition C -> D (reviewer class)", [(8.61, 87.0), (53.81, 167.0)]),
        ("R4 transition C -> D -> E", [(8.61, 87.0), (53.81, 167.0), (139.79, 56.0)]),
        ("R5 fired -> failed: residual then band D", [(139.79, 49.5), (53.81, 167.0)]),
    ]
    print("## Round 6 section 1: closed-form adiabatic envelope (O18)\n")
    print(f"C_t {CT} J/K, tau_D {TAU_D:.3f} s, energy margin x{EM}, T_a {TA} degC. Ratios: PL1 shield {PL_SHIELD:.3f}, "
          f"no shield {PL_NOSHIELD}, no air {PL_NOAIR}; TCO1 f_max {F_MAX}.\n")
    print("| Pre-state | Residual path | E (with margin) J | T_core peak | T_S plateau | T_TCO1 | PL1 shield | PL1 no shield | PL1 no air |")
    print("|---|---|---|---|---|---|---|---|---|")
    worst = {}
    for pk, pp in pres.items():
        for lab, segs in cases:
            r = run(pp, segs, lab)
            print(f"| {pk} ({pp:.2f} W) | {lab} | {r['E']:.1f} | {r['tc']:.1f} | {r['ts']:.1f} | {r['tco']:.1f} | "
                  f"{r['pl1']:.1f} | {r['pl1n']:.1f} | {r['pl1a']:.1f} |")
            for k in ("tc", "ts", "tco", "pl1"):
                worst[k] = max(worst.get(k, (0.0, "")), (r[k], f"{pk} / {lab}"))
    # reviewer case: 1 W pre, 8.50 W x 9 s then 53.40 W x 3.1 s, no margin and with the 1.10 rise margin
    h, d = steady(1.0)
    h, d = burst(h, d, 8.50, 9.0)
    h, d = burst(h, d, 53.40, 3.1)
    tc = temps(h, d)[0]
    print(f"\nReviewer case (1 W pre, 8.50 W x 9 s -> 53.40 W x 3.1 s): adiabatic closed-form T_core {tc:.1f} degC "
          f"(x1.10 on rise: {TA + 1.10 * (tc - TA):.1f}) vs reviewer lossy 290.58 / 315.14 degC -> "
          f"{'dominates' if tc >= 290.58 and TA + 1.10 * (tc - TA) >= 315.14 else 'DOES NOT dominate'}.")
    # rated reference: AC05-CS IEC 60115-1 8.1, 10 x P40 = 50 W for 5 s from room temperature (25 degC)
    h, d = burst(0.0, 0.0, 50.0, 5.0)
    tref = 25 + h / CT + d * CS / CT
    print(f"Rated reference (8.1 short-time overload, 50 W x 5 s from 25 degC) in the same closed form: "
          f"T_core {tref:.1f} degC, T_S plateau {25 + h / CT:.1f} degC.")
    print("\nWorst bounds:")
    for k, (v, where) in worst.items():
        print(f"- {k}: {v:.1f} degC at {where}")
    print(f"\nLimits: AC05-CS operating upper limit {AC05_CAT} degC; PL peak {PL_PEAK_LIM} degC (FR-PC HDT 130 - 15 K); "
          f"PL sustained {PL_SUST_LIM} degC.")
    print("\n**Scope (lead ruling Q-R6-1, #3 7644626225).** Fault-path pass = PL1-4 within limits, no flame, unit ends "
          "safe; R_S may exceed 200 degC or fail open. In scope: the 1.4 W pre-state rows R1, R1', R2, R3 C, R3 D (ruled "
          "rows 1-4; R3 D PL1 is measured in P-RS (g), > 115 degC is a release blocker) and R3 E; the TCO-cap pre-state "
          "rows R1, R1', R2 (healthy crowbar after a commanded-not-fired steady state). Out of scope as an undetected "
          "double fault under the H-RS-ST self-test: every 2.37 W pre-state row (needs a failed detector), every "
          "crowbar-failed transition (R4, R5) and the TCO-cap crowbar-failed rows. Sustained no-fire power is TCO-"
          "governed: section 2.")


# ---------------------------------------------------------------- section 2: TCO-governed closed form
P_CNF = 9.24          # W, max R_S power with a healthy crowbar that is commanded but not fired (round5 section 1)
E_FIRED = 49.5        # J, worst fired residual (round5 section 1)
RISE_M = 1.10         # margin on the TCO-governed rise
PL_BUDGET = (PL_PEAK_LIM - TA) / PL_SHIELD


def x_open(tf, f, tau):
    """Bound on the R_S surface rise when TCO1 opens, any P(t) <= P_CNF, any start state.
    Ts' <= a - b*X with a = P/C_s (D <= P*R_CS invariant), b = 1/(R_SA*C_s); backwards Ts(s) >= Ts(t) - a(t-s);
    lag of the first-order TCO1 node (target Ta + f*X, time constant tau) <= f*[(a - bX)tau + a*b*tau^2];
    opening needs f*X - lag <= Tth - Ta  ->  X <= A/(1 + b*tau) + a*tau,  A = (Tf + 5 - Ta)/f."""
    a, b = P_CNF / CS, 1.0 / (RSA * CS)
    A = (tf + 5 - TA) / f
    return A / (1 + b * tau) + a * tau


def tco_case(tf, f, tau):
    x = x_open(tf, f, tau)
    d0 = P_CNF * RCS
    after = CC * d0 / CT
    t1 = RISE_M * (x + after)                               # T1: sustained no-fire until TCO1 opens, plus afterheat
    h0 = CT * (x * RISE_M) + CC * d0
    h, d = burst(h0, d0, 139.79, EM * E_FIRED / 139.79)    # T2: then escalation to a fired residual (adiabatic)
    t2 = h / CT
    tc2 = TA + h / CT + d * CS / CT
    return x, t1, t2, tc2


def section2():
    print("\n## Round 6 section 2: TCO-governed paths, closed form (O18)\n")
    print(f"Sustained no-fire with a healthy crowbar (commanded-not-fired, half-wave or band A-C with no F1 credit) is "
          f"bounded only by TCO1. Power bound P_CNF {P_CNF} W (every band <= 4 In and the commanded-not-fired maximum). "
          f"Bound: X_open <= A/(1 + tau_T/(R_SA*C_S)) + P_CNF*tau_T/C_S, A = (Tf + 5 - T_a)/f (derivation in "
          f"x_open). Afterheat C_c*P*R_CS/C_t. T1 = x{RISE_M} on that rise; T2 = T1 state, then escalation to the fired "
          f"residual {E_FIRED} J x{EM} adiabatic. PL1 shield budget: rise <= {PL_BUDGET:.1f} K.\n")
    print("| Tf | f | tau_T s | X_open K | T1 T_S peak | T1 PL1 shield | T2 T_S plateau | T2 PL1 shield | T2 T_TCO1 (f) | T2 T_core |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    req = {}
    for tf in (98, 110):
        for f in (0.80, 0.90, 0.95):
            for tau in (5, 8, 10, 12, 15, 20):
                x, t1, t2, tc2 = tco_case(tf, f, tau)
                print(f"| {tf} | {f:.2f} | {tau} | {x:.1f} | {TA + t1:.1f} | {TA + PL_SHIELD * t1:.1f} | {TA + t2:.1f} | "
                      f"{TA + PL_SHIELD * t2:.1f} | {TA + f * t2:.1f} | {tc2:.1f} |")
            lo, hi = 0.0, 60.0
            for _ in range(60):
                mid = (lo + hi) / 2
                if max(tco_case(tf, f, mid)[1:3]) <= PL_BUDGET:
                    lo = mid
                else:
                    hi = mid
            req[(tf, f)] = lo
    print("\n**Required TCO1 lag (PL1 <= 115 degC with the shield, T1 and T2, margins included):**\n")
    print("| Tf | f | max tau_T s |")
    print("|---|---|---|")
    for (tf, f), v in req.items():
        print(f"| {tf} | {f:.2f} | {v:.1f} |")
    tf, f, tau = 98, 0.90, 10
    x, t1, t2, tc2 = tco_case(tf, f, tau)
    print(f"\n**Operative H-RS condition:** Tf <= {tf} degC (+5 K tolerance), f >= {f:.2f}, tau_T <= {tau} s, shield fitted. "
          f"At that corner: T1 T_S {TA + t1:.1f} degC / PL1 {TA + PL_SHIELD * t1:.1f} degC; T2 T_S {TA + t2:.1f} degC / "
          f"PL1 {TA + PL_SHIELD * t2:.1f} degC / T_TCO1 <= {TA + 0.95 * t2:.1f} degC (f 0.95, T_m requirement) / "
          f"T_core {tc2:.1f} degC.")


def section3():
    """Operative in-scope envelope (lead ruling Q-R6-1) and domination checks."""
    print("\n## Round 6 section 3: operative envelope (lead ruling Q-R6-1)\n")
    hw = (3.55 * 0.25) ** 2 * 8.61
    tcap = min(2.37, (103 - 0.5 - TA) / (0.90 * RSA))      # TCO-capped commanded-not-fired steady at the operative corner
    rows = [("1 fired residual, 1.4 W pre", run(1.4, [(139.79, 49.5)], "")),
            ("2 half-wave fired 3.55 In x 10.1 s, 1.4 W pre", run(1.4, [(hw, hw * 10.1)], "")),
            ("3 crowbar fails, band C, 1.4 W pre", run(1.4, [(8.61, 87.0)], "")),
            ("4 crowbar fails, band D, 1.4 W pre (P-RS (g) measured; > 115 degC = release blocker)", run(1.4, [(53.81, 167.0)], "")),
            ("4b crowbar fails, band E (incl. 81.48 W half-wave), 1.4 W pre", run(1.4, [(139.79, 56.0)], "")),
            (f"5 fired residual from the TCO-capped commanded-not-fired steady ({tcap:.2f} W)", run(tcap, [(139.79, 49.5)], "")),
            (f"5b half-wave fired from the TCO-capped steady ({tcap:.2f} W)", run(tcap, [(hw, hw * 10.1)], ""))]
    x, t1, t2, tc2 = tco_case(98, 0.90, 10)
    print("| Row | T_core | T_S | T_TCO1 (f 0.95) | PL1 shield |")
    print("|---|---|---|---|---|")
    env = dict(tc=0.0, ts=0.0, tco=0.0, pl1=0.0)
    for nm, r in rows:
        print(f"| {nm} | {r['tc']:.1f} | {r['ts']:.1f} | {r['tco']:.1f} | {r['pl1']:.1f} |")
        for k in env:
            env[k] = max(env[k], r[k])
    for nm, ts, tc in (("T1 sustained no-fire <= 9.24 W to TCO1 opening (Tf 98, f 0.90, tau_T 10 s)", TA + t1, TA + t1 + 9.24 * RCS),
                       ("T2 T1 state, then escalation to the fired residual", TA + t2, tc2)):
        r = dict(tc=tc, ts=ts, tco=TA + F_MAX * (ts - TA), pl1=TA + PL_SHIELD * (ts - TA))
        print(f"| {nm} | {r['tc']:.1f} | {r['ts']:.1f} | {r['tco']:.1f} | {r['pl1']:.1f} |")
        for k in env:
            env[k] = max(env[k], r[k])
    print(f"\n**Operative envelope (in scope, conditions: shield fitted, TCO1 Tf <= 98 degC, f >= 0.90, tau_T <= 10 s, "
          f"H-RS-ST self-test):** T_core <= {math.ceil(env['tc'])} degC (fault criterion: R_S may exceed 200 degC or open), "
          f"T_S <= {math.ceil(env['ts'])} degC, T_TCO1 <= {math.ceil(env['tco'])} degC (T_m requirement), "
          f"PL1 <= {math.ceil(env['pl1'])} degC with the shield vs 115 degC.")
    r5 = dict(ts=192, tc=303, tco=162, pl1=104)
    dom = all(env[k] >= v for k, v in r5.items())
    print(f"Dominates the round-5 case outputs (T_S 192, T_core 303, T_TCO 162, PL1 104 degC): {'yes' if dom else 'NO'}.")
    print("Reviewer 315.14 degC case (8.50 W x 9 s -> 53.40 W x 3.1 s, no fire at 10.4 In): a healthy crowbar fires above "
          "4.32 In, so it is a crowbar-failed transition (out of scope under H-RS-ST); its own closed form (section 1) "
          "is 299.0 / 324.4 degC with margin, which dominates 290.58 / 315.14 degC.")
    # prospective / conducting current correction (reviewer round 6 #1)
    print("F1 fired current: the round5 section 1b conducting maximum 31.00 A rms (33 VAC, R_src 0.5, R_F1 0, V_FIRE 9 V) "
          "is the prospective fired value for the breaking rating; the 29.5 A figure (fixed ~3.5 V crowbar drop) is "
          "withdrawn. Hard short ahead of R_CB 66 A rms [E].")


if __name__ == "__main__":
    import os
    sec = os.environ.get("R6ONLY", "")
    if sec in ("", "1"):
        main()
    if sec in ("", "2"):
        section2()
    if sec in ("", "3"):
        section3()
