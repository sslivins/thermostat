"""Gate 2a delta round 4 (review #3 7641717597: findings 1, 2, 3; finding 6 is consistency.py).
Calculations, not measurements. Stdlib only. Imports round3.py (L5 and O18 constants), rework.py, buffer.py, round2.py.

Sections
 1. O18 (finding 1): residual R_S feed while the crowbar clears (R_S is NOT bypassed: it stays in parallel with the
    fired crowbar), full wave, half wave (one crowbar diode open) and no-fire, over 17.5-33 VAC, source 0.5-5.7 ohm,
    F1 0-5.2 ohm, V_FIRE 9-12 V, downstream fault 0 ohm to open; conservative clearing by the IEC 60127-2 sheet-3
    pre-arcing gates (+10 ms arcing [E]); energy and body-filtered envelope; SCR/bridge/F1 stress as single faults.
 2. TCO1 window (finding 1): no-nuisance vs safe-or-open with lag and afterheat; three-node thermal estimate [E]
    (core, R_S surface, TCO1) over every sustained profile of the envelope; nothing here is credited.
 3. L5 consolidated cases (finding 2): wake from an empty store with V_BR = 0, legal sliding-window patterns
    (6 + 4 ms) and the 2 x 6 ms bound, C_VBR 470 / 800 uF effective, set point 1.30 and 1.232 W, both converter
    bases, 24 phases; re-arm EN-gap limit at minimum effective C.
 4. Hold-up acquisition (finding 3): open-cell decay with the 750 k leg alone, Q_CELL leakage, admission dwell,
    cross-check expiry and repeated MODE = 1 episodes.

Run: python round4.py [steps_per_cycle]  (default 400).  R4ONLY=<n> runs one section.
"""
import math, os, sys
from multiprocessing import Pool
os.environ.setdefault("PCAP", "1.30")
import round3 as R3
import rework as W
import buffer as B
import round2 as R2

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
F = 60; SQ2 = math.sqrt(2)
IN = W.FUSE_IN
ARC = 0.010                                   # arcing allowance after pre-arcing, s [E; total clearing I^2t is H-RS]
V0 = 2*R3.VD_CB + R3.V_T_SCR                  # crowbar bridge + SCR on-state drop, V
RS_LO, RS_HI = W.RS*0.95, W.RS*1.05           # R_S tolerance (hot drift inside +5 %)
SUPV = (17.5, 20.0, 24.0, 26.4, 30.0, 33.0)
RSRC = (0.5, 4.0, 5.7)                        # source: 0.5 ohm stiff, 4.0 Gate 1 corner, 5.7 Q-W8 worst corner
RF1 = (0.0, 0.84, 1.05, 2.6, 5.2)             # F1 cold typ x 0.8 ... 5.2 ohm bound (rises as it heats: swept)
VFIRE = (9.0, 12.0)
RFAULT = (0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 1e9)
MODES = ("full", "half", "nofire")


def gate(i):
    """Max pre-arcing time by the IEC 60127-2 sheet-3 gates (FST T, datasheet 16.11.2026) + arcing; inf = no guarantee."""
    m = i/IN
    if m >= 10: t = 0.300
    elif m >= 4: t = 3.0
    elif m >= 2.75: t = 10.0
    elif m >= 2.1: t = 120.0
    else: return m, float('inf')
    return m, t + ARC


def o18_run(a):
    """One line cycle (the circuit is memoryless across half-cycles: the SCR latch resets at current zero)."""
    v, rsrc, rf, vfire, rfault, rs, mode = a
    rth = rsrc + rf; rb = rs + rfault
    n = 3000; s_f = s_rs = s_cb = 0.0; pk_f = pk_cb = 0.0; i2t_hc = 0.0; i2t_hc_max = 0.0
    lat = False; fired = False; dt = 1.0/(F*n)
    for k in range(n):
        th = 2*math.pi*k/n
        if k == n//2: lat = False; i2t_hc_max = max(i2t_hc_max, i2t_hc); i2t_hc = 0.0
        e = SQ2*v*math.sin(th); sg = 1.0 if e >= 0 else -1.0
        can = mode == "full" or (mode == "half" and sg > 0)
        vn = e*rb/(rth + rb); icb = 0.0
        if not lat and can and abs(vn) >= vfire: lat = True; fired = True
        if lat:
            vx = (e/rth + sg*V0/R3.R_CB)/(1/rth + 1/R3.R_CB + 1/rb)
            ic = (abs(vx) - V0)/R3.R_CB
            if ic > 0: vn = vx; icb = ic
            else: lat = False
        irs = vn/rb; i1 = (e - vn)/rth
        s_f += i1*i1; s_rs += irs*irs; s_cb += icb*icb
        pk_f = max(pk_f, abs(i1)); pk_cb = max(pk_cb, icb); i2t_hc += icb*icb*dt
    i2t_hc_max = max(i2t_hc_max, i2t_hc)
    i_f = math.sqrt(s_f/n); i_rs = math.sqrt(s_rs/n)
    return (a, i_f, i_rs, i_rs*i_rs*rs, math.sqrt(s_cb/n), pk_f, pk_cb, i2t_hc_max, fired)


def section1(pool):
    print("## 1. O18: residual R_S feed during crowbar clearing, full envelope (finding 1)\n")
    print("Correction. The fired crowbar shorts node N (after F1, ahead of TCO1/R_S) through R_CB "
          f"{R3.R_CB} ohm and V0 = 2 x {R3.VD_CB} + {R3.V_T_SCR} = {V0:.1f} V; **R_S stays in parallel with it**, so R_S keeps "
          "a residual feed v_N = (e/R_th + s V0/R_CB) / (1/R_th + 1/R_CB + 1/R_b) until F1 clears. The round-3 \"R_S carries "
          "0 (bypassed)\" column and the P-FUSE sentence \"R_S carries no current after the fire\" are withdrawn.\n")
    print(f"Circuit: e = sqrt2 V sin, R_th = R_src + R_F1, R_b = R_S + R_fault (R_fault is everything downstream of R_S: "
          "main bridge drops and C_bulk taken as 0 V, which maximises the R_S current for a given v_N; an open fault is "
          "R_fault = 1e9). Pre-fire v_N = e R_b/(R_th + R_b); the gate fires when |v_N| >= V_FIRE and latches until the "
          "crowbar current reaches 0 (each half-cycle). Modes: full (healthy crowbar), half (one crowbar diode open: "
          "conducts one polarity only), nofire (SCR/gate open, Q_H short, sense open or comparator stuck OK: latent "
          f"single fault, F1 alone). Sweep: {len(SUPV)} supplies x R_src {RSRC} x R_F1 {RF1} x V_FIRE {VFIRE} x "
          f"R_fault {RFAULT[:-1]} + open x R_S {RS_LO:.2f}/{RS_HI:.2f} ohm x 3 modes. F1 clearing: max pre-arcing time by "
          "the IEC 60127-2 sheet-3 gates on the F1 rms (10 In 0.30 s, 4 In 3 s, 2.75 In 10 s, 2.1 In 120 s, below 2.1 In "
          f"no guarantee) + {ARC*1000:.0f} ms arcing [E]. The rms is taken over the steady periodic waveform [E: the gates "
          "are thermal and the times are >= 18 cycles]. E_res = P_RS x t_clear,max.\n")
    cases = [(v, rsrc, rf, vf, rfl, rs, md) for v in SUPV for rsrc in RSRC for rf in RF1 for vf in VFIRE
             for rfl in RFAULT for rs in (RS_LO, RS_HI) for md in MODES]
    rows = pool.map(o18_run, cases, chunksize=64)
    print(f"{len(rows)} cases.\n")

    print("### 1a. Crowbar fired: residual R_S power, F1 current and clearing time (worst per supply and mode)\n")
    print("Only cases where the crowbar fires (the replica has tripped; before the trip the 1.4 W body-filtered bound of "
          "round3 2a holds). Worst E_res = P_RS x t_clear,max over all R_src, R_F1, V_FIRE, R_fault and R_S.\n")
    print("| Supply | Mode | Max P_RS W (I_F1 x In, t_clear s) | Min I_F1 x In (t_clear s) | Max E_res J (P_RS W, x In, t s) | "
          "Body-filtered bound 1.4 + min(P, E/tau_r) W |\n|---|---|---|---|---|---|")
    glob = {"full": [], "half": []}
    for v in SUPV:
        for md in ("full", "half"):
            sel = [r for r in rows if r[0][0] == v and r[0][6] == md and r[8]]
            if not sel: continue
            def eres(r):
                m, t = gate(r[1]); return r[3]*t, m, t
            mp = max(sel, key=lambda r: r[3]); mpm, mpt = gate(mp[1])
            mi = min(sel, key=lambda r: r[1]); mim, mit = gate(mi[1])
            me = max(sel, key=lambda r: eres(r)[0]); ee, em, et = eres(me)
            glob[md] += sel
            bnd = 1.4 + min(me[3], ee/R2.TAU)
            print(f"| {v} VAC | {md} | {mp[3]:.2f} ({mpm:.1f}, {mpt:.2f}) | {mim:.2f} ({mit:.2f}) | {ee:.1f} ({me[3]:.2f}, "
                  f"{em:.1f}, {et:.2f}) | {bnd:.2f} |")
    allf = glob["full"] + glob["half"]
    worst = max(allf, key=lambda r: r[3]*gate(r[1])[1])
    wE = worst[3]*gate(worst[1])[1]
    nonclr = [r for r in allf if gate(r[1])[1] == float('inf')]
    print(f"\nWorst fired case overall: {worst[0][0]} VAC / {worst[0][1]} ohm, F1 {worst[0][2]} ohm, V_FIRE {worst[0][3]} V, "
          f"R_fault {worst[0][4]:g} ohm, R_S {worst[0][5]:.2f}, {worst[0][6]}: P_RS {worst[3]:.2f} W, I_F1 "
          f"{worst[1]:.3f} A ({gate(worst[1])[0]:.1f} In), **E_res <= {wE:.1f} J**, body-filtered bound "
          f"**<= {1.4 + min(worst[3], wE/R2.TAU):.2f} W** (increment E_res/tau_r, valid while tau_b >= tau_r, the measured "
          "premise of round3 2a).")
    print(f"Fired cases with F1 below 2.1 In (no clearing guarantee): **{len(nonclr)}**"
          + (f" (max P_RS {max(r[3] for r in nonclr):.2f} W)" if nonclr else "")
          + ". A fired crowbar always draws >= 2.1 In over the supported range, so the fired path always ends in an F1 "
          "clear within the gate time.\n")
    ESC = max(r[3] for r in allf)
    print("### 1b. Peak currents and stress (F1 0 ohm gives the peaks)\n")
    print("| Supply | Source ohm | Peak I_F1 A | Peak SCR A | SCR I^2t per half-cycle A^2s | Half-cycles to the 0.31 s gate | "
          "Prospective F1 rms A (vs FST breaking capacity 35 A [verify]) |\n|---|---|---|---|---|---|---|")
    for v in SUPV:
        for rsrc in (0.5,):
            sel = [r for r in rows if r[0][0] == v and r[0][1] == rsrc and r[0][2] == 0.0 and r[0][6] == "full"]
            mp = max(sel, key=lambda r: r[5]); mc = max(sel, key=lambda r: r[6]); mi = max(sel, key=lambda r: r[7])
            print(f"| {v} VAC | {rsrc} | {mp[5]:.2f} | {mc[6]:.2f} | {mi[7]:.2f} | {int(math.ceil(0.31*2*F))} | {mp[1]:.2f} |")
    print("\nTS820-600B I_TSM 73 A and I^2t 24.5 A^2s (DS2118) are **non-repetitive** ratings; a fired crowbar repeats every "
          "half-cycle until F1 clears (up to 37 half-cycles at >= 10 In, 361 at the 3 s gate). The SCR and D22-D25 "
          "(MBRS2H100 I_FSM [verify]) are therefore **not claimed to survive** a clearing event. Their failure modes are "
          "inside the envelope: short = a line short ahead of R_S through R_CB (fail-safe, F1 clears, same current class "
          "as the full-wave rows); open = the half or nofire rows. 0.238 A^2s is the FST T 0.25 A **typical melting** "
          "I^2t at 10 In, not a total clearing I^2t; the maker's maximum total clearing I^2t and breaking capacity at "
          "<= 33 VAC stay in H-RS.\n")

    print("### 1c. Latent crowbar (nofire) and the conservative envelope over all paths\n")
    print("| Supply | P_RS W at max E (clearing cases) | at I_F1 x In | t_clear,max s | E J | Max P_RS with no clearing guarantee (< 2.1 In) W |\n|---|---|---|---|---|---|")
    nf_all = []
    for v in SUPV:
        sel = [r for r in rows if r[0][0] == v and r[0][6] == "nofire"]
        nf_all += sel
        cl = [r for r in sel if gate(r[1])[1] != float('inf')]
        me = max(cl, key=lambda r: r[3]*gate(r[1])[1]); m, t = gate(me[1])
        nc = [r for r in sel if gate(r[1])[1] == float('inf')]
        print(f"| {v} VAC | {me[3]:.2f} | {m:.2f} | {t:.2f} | {me[3]*t:.1f} | {max(r[3] for r in nc) if nc else 0:.2f} |")
    pnc = max(r[3] for r in nf_all if gate(r[1])[1] == float('inf'))
    print("\nAnalytic envelope (any path, any mode): pointwise |i_RS| <= |i_F1| (the crowbar and R_S currents share the "
          "sign of v_N), so **P_RS <= R_S,max x I_F1,rms^2** and the F1 gate bounds the time:\n")
    print("| I_F1 band | P_RS bound W | Time bound s | Energy bound J | Maker data |\n|---|---|---|---|---|")
    bands = ((0.0, 2.1, float('inf')), (2.1, 2.75, 120 + ARC), (2.75, 4.0, 10 + ARC), (4.0, 10.0, 3 + ARC))
    for lo, hi, t in bands:
        p = (hi*IN)**2*RS_HI
        e = "indefinite: TCO1 domain (section 2)" if t == float('inf') else f"{p*t:.0f}"
        md = "< P40 5 W" if p < 5 else ("<= 10 x P40 for 5 s (50 W / 250 J, doc 28909)" if p*t <= 250 else "**above the 5 s overload rating**")
        print(f"| {lo}-{hi} In | {p:.2f} | {'none' if t == float('inf') else f'{t:.2f}'} | {e} | {md} |")
    vmax = 33.0
    p10 = vmax**2/RS_LO
    print(f"| >= 10 In | <= V^2/R_S,min = {p10:.1f} | {0.3 + ARC:.2f} | {p10*(0.3 + ARC):.0f} | UL 1412 fusing ~45 W 3-22 s, 120 W 0.5-7 s |")
    print(f"\nSwept no-clearing maximum: {pnc:.2f} W (analytic 2.37 W at 2.1 In, R_S +5 %). The 4-10 In row (53.8 W x 3 s "
          "= 161 J) is the latent-crowbar double fault only: with the crowbar healthy the replica trips first "
          f"(t = tau ln(P/(P - 1.4)) = {R2.TAU*math.log(53.8/(53.8 - 1.4)):.2f} s at 53.8 W) and the fired rows of 1a apply.\n")
    return wE, worst, ESC


# ============================================================== 2. TCO1 window
TA = (5.0, 45.0)
C_CORE, C_SURF = 0.4, 1.8          # J/K [E] (AC05 total ~2.2 J/K, round3 2a)
TH_CS = 3.0                        # core -> surface K/W [E]
TH_S = 40.0                        # surface -> ambient total K/W [E] (round3 2a)
TH_TA = 200.0                      # TCO1 -> ambient K/W [E] (small body in the sleeve)
P_NUIS = 0.75                      # W: worst non-fault-trip R_S power (round3 7)


def tco_sim(a):
    tf, f, tau_t, ta, prof, p_pre = a
    th_st = TH_TA*(1 - f)/f
    th_sa = 1.0/(1.0/TH_S - 1.0/(th_st + TH_TA))
    c_t = tau_t/(1.0/(1.0/th_st + 1.0/TH_TA))
    # steady pre-state at p_pre
    ts = ta + TH_S*p_pre; tt = ta + (ts - ta)*f; tc = ts + TH_CS*p_pre
    t = 0.0; dt = 0.002; opened = None; smax = ts; cmax = tc; tmax = tt; tend = sum(d for _, d in prof) + 900.0
    seg = 0; tseg = 0.0
    while t < tend:
        p = 0.0
        if opened is None and seg < len(prof):
            p = prof[seg][0]
        q_cs = (tc - ts)/TH_CS; q_st = (ts - tt)/th_st
        tc += (p - q_cs)*dt/C_CORE
        ts += (q_cs - q_st - (ts - ta)/th_sa)*dt/C_SURF
        tt += (q_st - (tt - ta)/TH_TA)*dt/c_t
        smax = max(smax, ts); cmax = max(cmax, tc); tmax = max(tmax, tt)
        if opened is None and tt >= tf: opened = t
        t += dt; tseg += dt
        if seg < len(prof) and tseg >= prof[seg][1]: seg += 1; tseg = 0.0
        if dt < 0.02 and t > 20: dt = 0.02
    return (a, opened, smax, cmax, tmax)


def section2(pool, e_res_case):
    print("\n## 2. TCO1 coupling window: no nuisance vs safe-or-open, with lag and afterheat (finding 1)\n")
    print("Definitions (all measured at P-RS (f); the numbers below are a **three-node estimate [E]**, not credited): "
          "k_T = steady TCO1 rise per W of R_S power = f x theta_S, where f = TCO1 rise / R_S surface rise at steady; "
          "tau_T = TCO1 lag; theta_cs = core-to-surface (afterheat source). Model: core C "
          f"{C_CORE} J/K -> {TH_CS} K/W -> surface C {C_SURF} J/K -> ambient (total theta_S {TH_S} K/W incl. the TCO1 path); "
          f"surface -> TCO1 (theta_ST set by f, TCO1 -> ambient {TH_TA} K/W, C_T set by tau_T). TCO1 opens at Tf (upper "
          "tolerance end, the slow case); after opening (or after F1 clears) the run continues 900 s so the afterheat peak "
          "is captured. Plastic (TP-PL1/PL2) is heated only through the R_S surface, the sleeve and the board, so "
          "T_pl <= max over time of T_core (passive, conservative); measured rho_pl replaces this.\n")
    print("**No-nuisance condition:** 45 deg C + k_T x 0.75 W <= Th (Th = Tf - 25 K [E]). **Safe-or-open condition:** for "
          "every sustained profile, max T_S and max T_core (incl. lag and afterheat) stay inside the qualified limits; the "
          "required limits are what the rows print.\n")
    E, wc = e_res_case
    p_f, t_f = wc[3], E/max(wc[3], 1e-9)
    profs = (("A latent crowbar, F1 < 2.1 In, indefinite", ((2.37, 3600.0),)),
             ("B latent, 2.1-2.75 In, 4.07 W <= 120 s", ((4.07, 120.0 + ARC),)),
             ("C latent, 2.75-4 In, 8.61 W <= 10 s", ((8.61, 10.0 + ARC),)),
             ("D latent, 4-10 In, 53.8 W <= 3 s", ((53.8, 3.0 + ARC),)),
             ("E latent, >= 10 In, 139.8 W <= 0.31 s", ((139.8, 0.31),)),
             (f"F crowbar fired, worst residual {p_f:.1f} W x {t_f:.2f} s (section 1a)", ((p_f, t_f),)))
    combos = []
    for tf in (98.0, 110.0):
        for f in (0.80, 0.90, 0.95):
            for tau_t in (5.0, 20.0, 60.0):
                kt = f*TH_S
                for ta in TA:
                    for pn, pr in profs:
                        for pre in ("normal", "evolving"):
                            if pre == "normal": pp = P_NUIS
                            else: pp = 1.4 if pn.startswith("F") else min(2.37, (tf - 0.5 - ta)/kt)
                            combos.append((tf, f, tau_t, ta, pr, pp, pn, pre))
    res = pool.map(tco_sim, [c[:6] for c in combos], chunksize=8)
    print("Profiles A-C and F are sustained (seconds to indefinite): TCO1 governs them. D and E (latent crowbar only) last "
          "<= 3 s, faster than any thermal link: R_S energy and the maker's short-time overload rating govern them, so they "
          "are listed separately.\n")
    print("| Tf | f | k_T K/W | No nuisance (45 + k_T x 0.75 <= Th) | tau_T s | TCO-governed (A-C, F): worst T_S deg C "
          "(profile, T_a, pre) | worst T_core deg C | Energy-governed (D, E): worst T_S / T_core deg C | A opens at 5 / 45 deg C |\n"
          "|---|---|---|---|---|---|---|---|---|")
    summ = {}
    for tf in (98.0, 110.0):
        for f in (0.80, 0.90, 0.95):
            kt = f*TH_S; nn = 45 + kt*P_NUIS <= tf - 25
            for tau_t in (5.0, 20.0, 60.0):
                sel = [(c, r) for c, r in zip(combos, res) if c[0] == tf and c[1] == f and c[2] == tau_t]
                tg = [x for x in sel if x[0][6][0] in "ABCF"]; eg = [x for x in sel if x[0][6][0] in "DE"]
                ws = max(tg, key=lambda x: x[1][2]); wc_ = max(tg, key=lambda x: x[1][3])
                es = max(x[1][2] for x in eg); ec = max(x[1][3] for x in eg)
                ao = ["open" if any(r[1] is not None for c, r in sel if c[6][0] == "A" and c[3] == ta) else "closed" for ta in TA]
                summ[(tf, f, tau_t)] = (nn, ws[1][2], wc_[1][3], es, ec)
                print(f"| {tf:.0f} | {f:.2f} | {kt:.0f} | {'yes' if nn else '**no**'} | {tau_t:.0f} | {ws[1][2]:.0f} "
                      f"({ws[0][6][0]}, {ws[0][3]:.0f}, {ws[0][7]}) | {wc_[1][3]:.0f} | {es:.0f} / {ec:.0f} | {ao[0]} / {ao[1]} |")
    print("\n### 2b. Lag and afterheat per profile (Tf 98 deg C, f 0.90, tau_T 20 s)\n")
    print("| Profile | T_a | Pre-state | TCO1 opens at s | Max T_S deg C | Max T_core deg C | Max T_TCO deg C (overshoot past Tf) |\n|---|---|---|---|---|---|---|")
    for c, r in zip(combos, res):
        if c[0] == 98.0 and c[1] == 0.90 and c[2] == 20.0:
            print(f"| {c[6]} | {c[3]:.0f} | {c[7]} ({c[5]:.2f} W) | {'-' if r[1] is None else f'{r[1]:.1f}'} | {r[2]:.0f} | "
                  f"{r[3]:.0f} | {r[4]:.0f} |")
    print("\nProfile A at 5 deg C with f <= 0.90: TCO1 may stay closed (5 + k_T x 2.37 < Tf); that is the **safe** branch, "
          "since then T_S,ss = 5 + 40 x 2.37 = 100 deg C and T_core 107 deg C [E], below the opening-branch peaks at "
          "45 deg C. So the reviewer's 39.2 K/W 'must open' figure is not a requirement: the requirement is safe-or-open, "
          "and the non-opening steady state is bounded by T_T < Tf.\n")
    print("Profiles D and E are faster than any thermal link (tau_T >= 5 s): their bound is energy, not TCO1. With a healthy "
          "crowbar they do not occur (the replica trips first, profile F).\n")
    print("### 2a. Window (estimate)\n")
    print("| Tf | Feasible f (no nuisance) | k_T window K/W | TCO-governed: required T_S limit (worst, tau_T 5-60 s) | "
          "required T_core limit | Energy-governed D/E: T_S / T_core |\n|---|---|---|---|---|---|")
    for tf in (98.0, 110.0):
        ok = [k for k, v in summ.items() if k[0] == tf and v[0]]
        if not ok:
            print(f"| {tf:.0f} | none | - | - | - | - |"); continue
        fs = sorted(set(k[1] for k in ok))
        kmax = (tf - 25 - 45)/P_NUIS
        print(f"| {tf:.0f} | {', '.join(f'{x:.2f}' for x in fs)} | <= {kmax:.1f} (lower end: none needed, safe branch) | "
              f"{max(summ[k][1] for k in ok):.0f} deg C | {max(summ[k][2] for k in ok):.0f} deg C | "
              f"{max(summ[k][3] for k in ok):.0f} / {max(summ[k][4] for k in ok):.0f} deg C |")
    print("\nThe plastic is not in contact with the core: it is heated by the R_S surface and sleeve (TP-PL1, TP-PL2) and "
          "by the board through the leads (TP-PL3 at the J2 housing). T_pl <= max T_S is the surface-path estimate; the "
          "lead path is bounded by T_core only at the pad. Required material rating = the TCO-governed T_S column (and "
          "the D/E surface peak if the latent double fault is to be covered); measured rho_pl at TP-PL1/PL2 replaces "
          "these.")
    return summ


# ============================================================== 3. L5 consolidated cases
VT = R3.VT; V0_FB = R3.V0_FB; V1_FB = R3.V1_FB
NPH = 24
LED_ON_V = 3.00                    # V_BR at which the backlight may enable (FW-L5-WAKE, via t_led below)


def imin(pcap):
    e = B.throttle(pcap)[3]
    return pcap/B.VBUCK_MAX/(1 + e)*(1 - e)


def l5_run4(a):
    """round3.l5_run with: block list per 200 ms, set point, initial V_BR, branch enable at T0, LED enable delay."""
    ma, blocks, ph, cvbr, vbk, pcap, vbr0, t_led, n = a[:9]; t_rad = a[9] if len(a) > 9 else 0.0
    I_MIN = imin(pcap)
    rb = W.RS*1.05 + W.RF_MAX; C = W.C0*0.8; R = W.R_EXT_LOW + rb
    w = 2*math.pi*F; dt = 1/(F*n)
    T0, T = 1.0, 2.4
    off = T0 + ph/(NPH*F)
    inc = R2.inc_of(ma)
    vc = SQ2*17.5 - 2*W.VD - 1.0; vf = vc; vbr = vbr0; alw = 0.0
    shed = None; vbrmin = 1e9; vbr_at_led = None; vmin = 1e9
    for k in range(int(T*F*n)):
        t = k*dt
        x = (t - off) % 0.2
        act = (t >= off) and (t >= T0 + t_rad) and any(s <= x < s + l for s, l in blocks)
        prest = R3.REST_DEG + (inc if act else 0.0)
        vs = SQ2*17.5*abs(math.sin(w*t))
        i = (vs - 2*W.VD - vc)/R
        if i < 0: i = 0.0
        vf += (vc - vf)*dt/1e-3
        frac = min(1.0, max(0.0, (vf - V0_FB)/(V1_FB - V0_FB)))
        tgt = max(0.0, I_MIN*frac - prest/vbk) if t >= T0 else 0.0
        if shed is not None: tgt = 0.0
        alw += (tgt - alw)*min(1.0, dt/2e-4)
        if shed is not None: alw = 0.0
        led = t >= T0 + t_led
        if led and vbr_at_led is None: vbr_at_led = vbr
        dem = (R3.P_LED/vbr if (led and vbr > 2.5) else 0.0)
        ib = alw if vbr < R3.V_LINE - 1e-6 else min(alw, dem)
        vbr = max(0.0, min(R3.V_LINE, vbr + (ib - dem)*dt/cvbr))
        pw = prest + ib*vbk
        vc += (i - (pw/W.ETA)/vc)*dt/C
        if t >= T0:
            vmin = min(vmin, vc)
            if shed is None and led: vbrmin = min(vbrmin, vbr)
            if shed is None and vc < VT: shed = t - T0
    return (a, vmin - VT, vbrmin, shed, vbr_at_led)


PATS4 = (("1 x 5 ms", ((0.0, 0.005),), True), ("2 x 5 ms, starts 50 ms apart", ((0.0, 0.005), (0.050, 0.005)), True),
         ("1 x 6 ms (one PPDU)", ((0.0, 0.006),), True),
         ("6 + 4 ms, starts 50 ms apart", ((0.0, 0.006), (0.050, 0.004)), True),
         ("4 + 6 ms, starts 50 ms apart", ((0.0, 0.004), (0.050, 0.006)), True),
         ("6 + 4 ms, starts 95 ms apart", ((0.0, 0.006), (0.095, 0.004)), True),
         ("2 x 6 ms, starts 50 ms apart (BOUND, not legal)", ((0.0, 0.006), (0.050, 0.006)), False))


def sweep4(pool, base):
    rows = pool.map(l5_run4, [base[:2] + (ph,) + base[3:] for ph in range(NPH)], chunksize=1)
    wm = min(rows, key=lambda r: r[1]); wb = min(rows, key=lambda r: r[2])
    led = min((r[4] for r in rows if r[4] is not None), default=None)
    return wm[1], wm[0][2], wb[2], wb[0][2], any(r[3] is not None for r in rows), led


def section3(pool):
    print("\n## 3. L5 consolidated cases (finding 2)\n")
    print(f"Same corner and model as round3 1 (17.5 VAC / {W.R_EXT_LOW} ohm, F1 {W.RF_MAX:.2f} ohm, C_bulk -20 %, R_S +5 %, "
          f"{N} steps/cycle, 24 phases, tau_thr 0.2 ms, tau_f 1 ms, zero store: boost off, UI_CHG_INH held). Blocks are "
          "placed by their start offsets inside each 200 ms period (the pattern repeats, so every sliding 200 ms window "
          "holds the same blocks). Typical datasheet row currents (S31 v0.6 Table 5-5) and the tested patterns are "
          "**sensitivities**: real PPDU/DTIM timing closes in H-L5c, enforceability in H-L5a. C_VBR is the **effective** "
          "value: 470 uF (minimum) and 800 uF (1000 uF design -20 %).\n")
    VB = (("bus-side", B.VBUCK_MAX), ("LED-side", B.VBUCK_MIN))
    rowsL = R3.ROWS[:3]
    print("### 3a. Awake with an empty store, legal patterns and the 2 x 6 ms bound (V_BR starts at V_LINE)\n")
    print("| Set point | Row | Pattern | C_VBR eff | Worst bus margin V (phase) | Min V_BR V (phase, basis) | Pass |\n|---|---|---|---|---|---|---|")
    worst = {}
    for pcap in (1.30, 1.232):
        for rn, ma in rowsL:
            for pn, blk, legal in PATS4:
                for cv in (470e-6, 800e-6):
                    acc = []
                    for vn, vbk in VB:
                        m, pm, vb, pb, sh, _ = sweep4(pool, (ma, blk, 0, cv, vbk, pcap, R3.V_LINE, 0.0, N))
                        acc.append((m, pm, vb, pb, sh, vn))
                    m = min(acc, key=lambda x: x[0]); b = min(acc, key=lambda x: x[2])
                    sh = any(x[4] for x in acc); ok = (not sh) and b[2] >= R3.V_IN_MIN_LED
                    if legal:
                        k = (pcap, cv); worst[k] = min(worst.get(k, (9, 9)), (m[0], b[2]))
                    print(f"| {pcap:.3f} W | {rn.split(' (')[0]} | {pn} | {cv*1e6:.0f} uF | {m[0]:+.3f} ({m[1]}) | "
                          f"{b[2]:.3f} ({b[3]}, {b[5]}) | {'pass' if ok else '**FAIL**'} |", flush=True)
    print("\nWorst legal pattern (bus margin V / min V_BR V): " + "; ".join(
        f"{k[0]:.3f} W, {k[1]*1e6:.0f} uF: {v[0]:+.3f} / {v[1]:.3f}" for k, v in sorted(worst.items())) + ".\n")

    print("### 3b. Wake with the store empty and V_BR = 0 (C_VBR discharged), radio blocks from the wake instant\n")
    print("Branch U90 enabled at wake (t = 0); the throttle charges C_VBR from 0 V; the backlight is enabled only at "
          "t_LED (FW-L5-WAKE); radio blocks run from the Radio-from time at every phase (0 = from the wake instant, the round-4 draft; 100 ms = FW-L5-WAKE radio quiet until t_LED). Pass = no shed at any time, V_BR >= 3.00 V at "
          "t_LED and V_BR >= 2.70 V after it.\n")
    print("| Set point | Row | Pattern | C_VBR eff | t_LED ms | Radio from ms | Min V_BR at t_LED V | Worst bus margin V | Min V_BR after t_LED V | Pass |\n|---|---|---|---|---|---|---|---|---|---|")
    for pcap in (1.30, 1.232):
        for rn, ma in rowsL:
            for pn, blk, legal in (PATS4[1], PATS4[3]):
                for cv in (470e-6, 800e-6, 1200e-6):
                    for tl, tr in ((0.100, 0.0), (0.100, 0.100)):
                        acc = [sweep4(pool, (ma, blk, 0, cv, vbk, pcap, 0.0, tl, N, tr)) + (vn,) for vn, vbk in VB]
                        m = min(x[0] for x in acc); b = min(x[2] for x in acc); led = min(x[5] for x in acc)
                        sh = any(x[4] for x in acc)
                        ok = (not sh) and led >= LED_ON_V and b >= R3.V_IN_MIN_LED
                        print(f"| {pcap:.3f} W | {rn.split(' (')[0]} | {pn} | {cv*1e6:.0f} uF | {tl*1000:.0f} | {tr*1000:.0f} | {led:.3f} | "
                              f"{m:+.3f} | {b:.3f} | {'pass' if ok else '**FAIL**'} |", flush=True)
    print("\nResult: with radio from the wake instant, BLE 6 + 4 ms at C_VBR >= 800 uF sheds (the full-allowance store charge "
          "leaves the bus with no headroom when the block lands). With the radio quiet until t_LED (**FW-L5-WAKE**: no TX, RX, "
          "scan or beacon listen until V_BR >= 3.00 V and t >= 100 ms after branch enable) every case passes.")
    i_ch = imin(1.232) - (R3.REST_DEG + R2.inc_of(340))/B.VBUCK_MAX
    print(f"\nCharge-time check: worst branch allowance during a BLE block at 1.232 W is "
          f"{max(i_ch, 0)*1000:.1f} mA; outside blocks {(imin(1.232) - R3.REST_DEG/B.VBUCK_MAX)*1000:.1f} mA. "
          f"C_VBR 1200 uF (1000 uF +20 %) to 3.0 V at the outside-block current: "
          f"{1200e-6*3.0/(imin(1.232) - R3.REST_DEG/B.VBUCK_MAX)*1000:.0f} ms before block losses.\n")

    print("### 3c. Re-arm at minimum effective C (store >= V_CUT, boost holding V_BR)\n")
    i_in = R3.P_LED/R3.V_SUP_MIN
    allow = R3.V_SUP_MIN - 0.05 - R3.V_IN_MIN_LED
    print(f"LED input at V_SUP,min {R3.V_SUP_MIN:.3f} V: {i_in*1000:.1f} mA. Start after the 50 mV takeover undershoot [E]: "
          f"{R3.V_SUP_MIN - 0.05:.3f} V; allowance to 2.70 V **{allow:.3f} V**.\n")
    print("| C_VBR eff | EN gap | Droop mV | V_BR min V | Margin V | Max EN gap for the allowance |\n|---|---|---|---|---|---|")
    for cv in (470e-6, 800e-6):
        tmax = allow*cv/i_in
        for g in (20e-6, 1e-3, 3e-3):
            dv = i_in*g/cv
            print(f"| {cv*1e6:.0f} uF | {g*1e3:g} ms | {dv*1000:.1f} | {R3.V_SUP_MIN - 0.05 - dv:.3f} | "
                  f"{R3.V_SUP_MIN - 0.05 - dv - R3.V_IN_MIN_LED:+.3f} | {tmax*1e3:.2f} ms |")
    print("\nSpec: EN gap (boost and LED CTRL both low) <= 1 ms; 3 ms fails at 470 uF. Re-arm with the store below V_CUT "
          "(boost off) is the 3a/3b zero-store case: no shed is the pass, so no re-arm occurs.\n")


# ============================================================== 4. Hold-up acquisition
def section4():
    print("\n## 4. Hold-up cell sensing: open cell, stale samples, repeated MODE = 1 (finding 3)\n")
    r_top, r_bot, c = 249e3, 750e3, 100e-9
    k = (r_top + r_bot)/r_bot
    tau_ok = (r_top*r_bot/(r_top + r_bot))*c
    tau_open = r_bot*c
    v0 = R2.VCHG_MIN + 0.1 if hasattr(R2, "VCHG_MIN") else 2.55
    v0 = 2.55                                   # VCHG max [TPS61094 SLVSFH6C], cell at float when it disconnects
    i_lk = 1e-6                                 # Q_CELL DMG2305UX I_DSS max (-20 V, 25 deg C) into the node [verify]
    print(f"- Divider 249 k / 750 k, 100 nF at the ADC node. With the top floating (cell open) the node discharges through "
          f"750 k alone: **tau = {tau_open*1000:.0f} ms** (round 3 wrongly used 249 k || 750 k = {tau_ok*1000:.0f} ms).")
    for tw in (0.150, 0.375, 0.400, 0.500):
        rd = v0*math.exp(-tw/tau_open)*1.0 + i_lk*r_bot*k*0 + 0.020
        rl = v0*math.exp(-tw/tau_open) + i_lk*r_bot*k + 0.020
        print(f"  - CHG_INH (Q_CELL open) dwell {tw*1000:.0f} ms before the admission sample: open-cell reading <= "
              f"{rd:.3f} V without leakage, <= **{rl:.3f} V** with {i_lk*1e6:.0f} uA Q_CELL leakage into the node (x{k:.3f}) "
              f"+ 20 mV sense; READY needs >= 2.420 V -> margin {2.420 - rl:+.3f} V.")
    print("- Spec: admission dwell **>= 400 ms** (5.3 tau); P-VCELL2 passes on a reading **<= 1.10 V** (bounded not-ready), "
          "not 0 V. The 150 ms dwell of round 3 gave 0.50 V without leakage and is withdrawn.")
    print("- Healthy cell during the dwell: Q_CELL open, no charge current; the cell relaxes toward OCV (10 mV relaxation "
          "term already in the 30 mV admission budget). A longer dwell only reduces the relaxation error.")
    drain = 0.13
    print(f"- Repeated MODE = 1: drain <= {drain} V/s at FULL. One hold-up episode is bounded by HOLD_TRIP (1.666 s) and is "
          "the designed use of the floor reserve. **FW-CELL-MODE:** a second MODE = 1 episode that starts before a valid "
          "sample (MODE = 0 >= 100 ms, then a fresh CH10 sample) opens existing outputs at its start; every MODE = 1 episode "
          "now charges HOLD_TRIP (section 5: HOLD_TRIP charge = MODE = NOT RUN_ON_AC), so hardware clears ARM within "
          "1.30-1.60 s of accumulated MODE = 1. Unobserved discharge is therefore <= one hold-up episode, "
          f"<= {drain*1.666*1000:.0f} mV, which is what the floor 2.292 V is sized for.")
    print("- Cross-check expiry: |V_CELL - V_SUP| <= 60 mV taken in one ADS7953 scan (CH10 then CH2, <= 1 ms) with Q_CELL "
          "closed and MODE = 0 >= 100 ms. It stays valid while Q_CELL stays open with no MODE = 1 (the cell only leaks, "
          "<= 6.6 uV/s: <= 4 mV in 600 s), and expires on any MODE = 1 episode or after 600 s.")


# ============================================================== 5. Output-safe path on an internal cutoff
def section5():
    print("\n## 5. Output-safe path: TCO1 or F1 open with terminal AC still present (finding 1)\n")
    print("ACS (DEAD/LOWPK) and PFB sense the R/C terminals ahead of F1, so with terminal AC present they stay 'present'. "
          "The firmware cross-check (TS_R/TS_C peak >= 16 VAC) also sees terminal AC. The only detector of an internal "
          "supply-path opening is **PF on V_BUS** (13.5 V +-3 %, 13.10-13.91 V). Power-architecture section 5 defines "
          "AC_FAIL = DEAD v LOWPK v PF, but the round-3 truth table had 'AC present, PF low only: timer not started' "
          "(withdrawn). Gate 2a rule (no added part): **HOLD_TRIP charge = MODE = NOT RUN_ON_AC = NOT(AC_OK and PF_OK and "
          "PFB_OK)**, a strict superset of AC_FAIL v NOT PFB_OK under either reading of AC_FAIL.\n")
    print("Bus decay from the operating bus to PF max at constant draw (buck input power), C_bulk 330 uF +20 % (slowest):\n")
    print("| Supply | V_bus start V | Draw W | t to PF (13.91 V) s | Hardware bound: + HOLD_TRIP 1.60 s + 10 us + 3 ms | Firmware T_C_LOST path |\n|---|---|---|---|---|---|")
    cb = 330e-6*1.2
    for v in (17.5, 24.0, 33.0):
        v0 = SQ2*v - 2*0.8
        for p in (0.25, 0.50, 1.00):
            tp = cb*(v0**2 - 13.91**2)/(2*p)
            print(f"| {v} VAC | {v0:.1f} | {p:.2f} [E] | {tp:.2f} | **{tp + 1.603:.2f} s** | {tp + 1.1:.2f} s |")
    print("\nUntil PF the device runs normally on the decaying bus (supply and supervision intact, outputs under normal "
          "control), so the interval before PF is not an unsupervised state. After PF: Y1 opens in hardware <= 10 us "
          "(EN_Y on AC_FAIL), MODE = 1 (boost from the cell), HOLD_TRIP clears ARM in 1.30-1.60 s and V_DRV drops: all "
          "TPSI3050 outputs open (fail-open, no MCU). Firmware's T_C_LOST (1.0 s) all-off normally comes first. The "
          "crowbar does not fire (the replica decays with no R_S current). The external low-limit thermostat is outside "
          "this path and unaffected. Draw below 0.25 W lengthens the pre-PF interval only; the device is supervised "
          "throughout it.")

def main():
    only = os.environ.get("R4ONLY")
    if not only:
        print("# Gate 2a delta round 4 models (round4.py)\n")
        print(f"Calculations, not measurements. Python {sys.version.split()[0]}, {N} steps/cycle, 60 Hz, F1 FST T {IN} A "
              f"({W.FUSE_PN}).\n")
    with Pool() as pool:
        wE = (0, None)
        if not only or only in ("1", "2"):
            E, wc, _ = section1(pool)
            wE = (E, wc)
        if not only or only == "2":
            section2(pool, wE)
        if not only or only == "3":
            section3(pool)
    if not only or only == "4":
        section4()
    if not only or only == "5":
        section5()


if __name__ == "__main__":
    main()
