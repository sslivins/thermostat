"""Round 7 (reviewer #3 7644856283; lead rulings 7644865675 and Q-R7-1 7644897384).

Section 1, finding 1: JOINT closed-form bound on thermal prehistory and residual energy for every in-scope O18 path.
  In scope (lead, round 7 #2): one fault. An R_S/line partial fault with the crowbar healthy, or a crowbar/detector
  failure alone (benign without an R_S fault; caught by H-RS-ST), or a TCO1 failure alone. Every crowbar-failed
  transition combined with an R_S fault is an independent double fault, outside the analytic envelope.
  With a healthy crowbar, R_S power before the residual is either
    (a) detector-governed: replica below trip, body-filtered power <= trip ceiling (1.4 W), steady with loss; or
    (b) commanded-not-fired (node below V_FIRE): P(t) <= P_CNF 9.24 W (round5 section 1), any profile, ended
        only by TCO1 -> the surface rise is bounded by X_open (round6 x_open; any start state, any P(t) <= P_CNF).
  and the residual when the crowbar does fire is either the full-wave fired residual (<= 49.5 J, round5 section 1)
  or the half-wave fired clearing (main-bridge diode short; F1 gate 3.55 In for <= 10.1 s at 8.61 Ohm).
  Joint bound: max prehistory enthalpy (with the x1.10 rise margin and afterheat) + max residual energy (x1.25),
  applied adiabatically. PL and TCO1 follow the enthalpy plateau, so this dominates every in-scope combination
  irrespective of order or power profile. Core: the same enthalpy delivered at the highest residual power.
Section 2: DU5 late readiness and HU12 deadlines (findings 3, 4), arithmetic only.
"""
import math
import round6 as r6

TA, CT, CC, RCS = r6.TA, r6.CT, r6.CC, r6.RCS
PLR = r6.PL_SHIELD                 # PL1 / surface-rise ratio with the shield (condition, measured at P-RS (f))
F_HI = 0.95                        # TCO1 coupling upper bound (T_m requirement)
HDT = 138.0                        # FR-PC HDT 0.45 MPa (lead Q-R7-1)
PL_LIM = HDT - 15.0                # plastic peak limit
PL_MARGIN_LINE = PL_LIM - 5.0      # every in-scope row must be at or below this
P_TRIP = 1.4
P_CNF, E_FW = r6.P_CNF, r6.E_FIRED
HW_P = (3.55 * 0.25) ** 2 * 8.61   # half-wave clearing power at the F1 gate, R_S max
HW_E = HW_P * 10.1
P_MAX = 139.79                     # highest residual power (band E bound)
TF, F_OP, TAU = 98, 0.90, 10.0     # operative TCO1 corner (lead: unchanged)


def pre_states():
    out = {}
    h, d = r6.steady(P_TRIP)
    out["(a) detector-governed steady at the 1.4 W trip ceiling"] = (h, d)
    tcap = min(2.37, (TF + 5 - 0.5 - TA) / (F_OP * r6.RSA))
    h, d = r6.steady(tcap)
    out[f"(b1) TCO1-capped commanded-not-fired steady ({tcap:.2f} W)"] = (h, d)
    x = r6.x_open(TF, F_OP, TAU)
    d0 = P_CNF * RCS
    out["(b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W)"] = (CT * x * r6.RISE_M + CC * d0, d0)
    return out


RESID = [("full-wave fired residual 49.5 J @ 139.79 W", P_MAX, E_FW),
         ("full-wave fired residual 49.5 J @ 53.81 W", 53.81, E_FW),
         (f"half-wave fired clearing {HW_P:.3f} W x 10.1 s", HW_P, HW_E),
         ("none (state alone)", None, 0.0)]


def row(h, d, p, e):
    tcmax = r6.temps(h, d)[0]
    if p:
        h, d = r6.burst(h, d, p, r6.EM * e / p)
        tcmax = max(tcmax, r6.temps(h, d)[0])
    rise = h / CT
    return dict(tc=tcmax, ts=TA + rise, tco=TA + F_HI * rise, pl1=TA + PLR * rise)


def section1():
    print("## Round 7 section 1: joint prehistory x residual bound, in-scope O18 paths\n")
    print(f"Limits (lead Q-R7-1): FR-PC HDT(0.45 MPa) >= {HDT:.0f} degC -> plastic peak limit {PL_LIM:.0f} degC; every "
          f"in-scope row <= {PL_MARGIN_LINE:.0f} degC (5 K margin). TCO1 corner Tf <= {TF} degC (+5 K), f >= {F_OP}, "
          f"tau_T <= {TAU:.0f} s (unchanged). Energy margin x{r6.EM}; T_a {TA} degC.\n")
    print("**Conditions of the bound** (upper coupling assumptions, each verified at the bench or a named hold): "
          f"PL1/surface-rise ratio <= {PLR:.3f} with the R_S shield (mechanical v1.4 shield; measured rho_pl at P-RS (f)); "
          f"TCO1 body/surface-rise ratio <= {F_HI} (sets the T_m requirement) and >= {F_OP} (sets opening); TCO1 lag "
          f"tau_T <= {TAU:.0f} s; R_S network C_c 0.4 / C_s 1.8 J/K, R_cs 3 K/W, R_sa 40 K/W [E] (removing R_sa is the "
          "adiabatic upper bound, so R_sa only enters X_open, where a larger R_sa lowers the bound's b-term and is "
          "covered by measured k_T at P-RS (f)); P_CNF 9.24 W and the residual energies from round5 section 1 "
          "(optimiser + vertex + firing-threshold seeding).\n")
    print("| Prehistory | Residual | T_core | T_S plateau | T_TCO1 (f 0.95) | PL1 shield | <= 118? |")
    print("|---|---|---|---|---|---|---|")
    env = dict(tc=0.0, ts=0.0, tco=0.0, pl1=0.0)
    pres = pre_states()
    for pk, (h, d) in pres.items():
        for rk, p, e in RESID:
            rr = row(h, d, p, e)
            if rk.startswith("none"):
                rr["tc"] = TA + h / CT + d * r6.CS / CT
            for k in env:
                env[k] = max(env[k], rr[k])
            print(f"| {pk} | {rk} | {rr['tc']:.1f} | {rr['ts']:.1f} | {rr['tco']:.1f} | {rr['pl1']:.1f} | "
                  f"{'yes' if rr['pl1'] <= PL_MARGIN_LINE else '**NO**'} |")
    # joint super-bound: max prehistory enthalpy + max residual energy at the max power
    hmax = max(h for h, _ in pres.values())
    dmax = max(d for _, d in pres.values())
    emax = max(e for _, _, e in RESID)
    j = row(hmax, dmax, P_MAX, emax)
    print(f"| **JOINT: max prehistory enthalpy {hmax:.1f} J + max residual {emax:.1f} J x{r6.EM} = "
          f"{r6.EM * emax:.1f} J at {P_MAX} W** | (dominates every row above) | {j['tc']:.1f} | {j['ts']:.1f} | "
          f"{j['tco']:.1f} | {j['pl1']:.1f} | {'yes' if j['pl1'] <= PL_MARGIN_LINE else '**NO**'} |")
    for k in env:
        env[k] = max(env[k], j[k])
    print(f"\n**Operative in-scope envelope (round 7):** T_core <= {math.ceil(env['tc'])} degC (R_S sacrificial in "
          f"fault paths), T_S <= {math.ceil(env['ts'])} degC, T_TCO1 <= {math.ceil(env['tco'])} degC (T_m requirement), "
          f"PL1 <= {math.ceil(env['pl1'] * 10) / 10:.1f} degC with the shield vs the {PL_LIM:.0f} degC limit "
          f"(margin {PL_LIM - env['pl1']:.1f} K; required >= 5 K).")
    t2hw = row(*pres["(b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W)"], HW_P, HW_E)
    t2 = row(*pres["(b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W)"], P_MAX, E_FW)
    print(f"Bench release rows (P-RS (g), > {PL_MARGIN_LINE:.0f} degC = release blocker): T2 (b2 + full-wave residual) "
          f"PL1 {t2['pl1']:.1f} degC; T2 + half-wave (b2 + half-wave clearing; reviewer 117.58 degC) PL1 "
          f"{t2hw['pl1']:.1f} degC.")
    print("Detector trip ceiling: rows from (a) are not the maximum; lowering the ceiling does not change the "
          "commanded-not-fired rows (detector already tripped, crowbar unable to fire below V_FIRE), so the 1.4 W "
          "ceiling and its +0.265 W no-false-trip margin are unchanged.")
    print("\n**Out of the analytic envelope (independent double faults, lead round-7 #2):** every crowbar-failed "
          "transition combined with an R_S fault, from either pre-state (round6 rows 3, 4, 4b, R4, R5; the reviewer "
          "1.4 W + 8.50 W x 9 s + 53.40 W x 3.1 s history, 131.68 degC). With a healthy crowbar, a non-firing state is "
          "commanded-not-fired and bounded by P_CNF 9.24 W; 4.32 In is the full-wave fired minimum, not a guaranteed "
          "firing threshold, and is not used as one. Exposure is limited by H-RS-ST (<= 24 h). The round6 row 4 "
          "(band D, crowbar held off) PL1 112.7 degC stays a P-RS (g) bench release check (> 115 degC blocks release, "
          "as ruled); no closed-form bound is claimed for those paths.")
    return env


def section2():
    print("\n## Round 7 section 2: DU5 late readiness and HU12 deadline (arithmetic)\n")
    poll = 10
    print(f"Poll period assumed by firmware: {poll} ms (74HC165 / VBR_OK and the PFB_OK GPIO + V_AC_pk evaluation).\n")
    print("DU5 cases (t from branch enable; VBR_OK sample valid = completed poll <= 20 ms old):")
    print("- normal: first valid VBR_OK = 1 in [100, 110] ms -> BL_EN and radio at that poll (<= 110 ms).")
    print("- late-ready: first valid VBR_OK = 1 in (110, 150] ms -> radio released by the 110 ms timer (cap 150 ms); "
          "BL_EN at the first poll with a fresh valid VBR_OK = 1 (e.g. ready at 120 ms -> BL_EN <= 130 ms); no "
          "UI_BR_NOT_READY. Electrical state at BL_EN is the round5 section 3b timeout-path state (V_BR >= 3.22 V, "
          "DU3 traffic): margin +0.893 V.")
    print("- timeout: no valid VBR_OK = 1 by 150 ms -> radio already released (<= 110 ms timer, <= 150 ms cap); BL_EN "
          "waits for a fresh valid sample; UI_BR_NOT_READY raised at 150 ms.\n")
    q_ret, q_loss, dwell, res = 55, 63, 100, 1666
    alw_r, alw_l = q_ret + poll, q_loss + poll
    print(f"HU12 deadline = t_ref + qualification allowance + {dwell} ms + one poll ({poll} ms).")
    print(f"- qualification allowance: window + one poll (expectation recognised at a poll): return {q_ret} + {poll} = "
          f"{alw_r} ms; loss {q_loss} + {poll} = {alw_l} ms. Qualification runs during suspension, so the allowance is "
          "an upper bound (0 if the window completed before resume).")
    print(f"- dwell: strictly > {dwell} ms counted on the {poll} ms grid from the first enabled disagreeing poll -> "
          f"fault at the poll {dwell + poll} ms after dwell start.")
    print(f"- return, AC_OK never re-qualifies: t_ref = AC return + {res} ms -> fault <= {res} + {alw_r} + {dwell} + "
          f"{poll} = {res + alw_r + dwell + poll} ms after AC return.")
    print(f"- return, AC_OK re-qualifies at t_q < {res} ms: fault <= t_q + {alw_r + dwell + poll} ms.")
    print(f"- loss (comparison not suspended): t_ref = first poll with V_AC_pk < 7.84 V -> fault <= t_ref + "
          f"{alw_l + dwell + poll} ms.")


if __name__ == "__main__":
    section1()
    section2()
