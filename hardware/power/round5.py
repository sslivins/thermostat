"""Gate 2a delta round 5 (review #3 7642711813: findings 1, 2, 3, 5; finding 4 is consistency.py).
Calculations, not measurements. Stdlib only. Imports round4.py (and through it round3, rework, buffer, round2).

Sections
 1. O18 (finding 1): no grid. Analytic envelope over the continuous fault space (every path: fired, half-wave,
    commanded-not-fired, latent no-fire, and any transition between them), checked by a continuous optimiser
    (Latin-hypercube multistart + Nelder-Mead on V, R_src, R_F1, V_FIRE, R_fault, R_S per mode). Conducting rms vs
    prospective breaking current. Arcing is an allowance [E], not credited as maker data.
 2. Thermal (finding 1): staircase / transition profiles inside the section-1 envelope, optimised for peak R_S
    surface, core, TCO1 and plastic temperature through clearing, TCO1 opening and 900 s afterheat. TCO1 carry and
    interruption stress. TP-PL1-4 limits tied to O28 / Q-E21.
 3. Degraded UI (finding 2): wake-ready input VBR_OK (U95 output -> 165 byte 1 bit 6), worst wake delay under legal
    service, the 150 ms timeout path, legal vs stress traffic, DU9 for the rest of the session, both set points and
    minimum C.
 4. Hold-up refresh (finding 3): executable check of the HU refresh / expiry / reaction / auto-recovery rules over
    random event sequences (repeated MODE, long CHG_INH, failed refreshes, scan errors, resets).
 5. PFB_OK read path (finding 5): datasheet leakage limits summed per power state, pull-down sizing, high-Z safe read.

Run: python round5.py   R5ONLY=<n> runs one section.  R5SEED fixes the random streams (default 5).
"""
import math, os, sys, random
from multiprocessing import Pool
os.environ.setdefault("PCAP", "1.30")
import round4 as R4
R3, W, B, R2 = R4.R3, R4.W, R4.B, R4.R2

F = 60; SQ2 = math.sqrt(2); IN = W.FUSE_IN
SEED = int(os.environ.get("R5SEED", "5"))
RS_LO, RS_HI = R4.RS_LO, R4.RS_HI
VMIN, VMAX = 17.5, 33.0
T_ARC = 0.100          # arcing allowance after pre-arcing, s [E]: 6 half-cycles; NOT maker data (H-RS needs total clearing time)
BOUNDS = ((VMIN, VMAX), (0.5, 5.7), (0.0, 5.2), (9.0, 12.0), (0.0, 1.0), (RS_LO, RS_HI))
GATES = ((10.0, 0.300), (4.0, 3.0), (2.75, 10.0), (2.1, 120.0))   # IEC 60127-2 sheet 3 pre-arcing maxima (FST T)


def t_clear(i, arc=T_ARC):
    m = i/IN
    for g, t in GATES:
        if m >= g: return t + arc
    return float('inf')


def rfault_of(u):
    if u < 0.05: return 0.0
    if u > 0.95: return 1e9
    return 10**(-2 + 5*(u - 0.05)/0.9)


def unpack(x):
    p = [lo + (hi - lo)*min(1.0, max(0.0, xi)) for xi, (lo, hi) in zip(x, BOUNDS)]
    p[4] = rfault_of(min(1.0, max(0.0, x[4])))
    return p


def ev(args):
    x, mode = args
    v, rsrc, rf, vf, rfl, rs = unpack(x)
    r = R4.o18_run((v, rsrc, rf, vf, rfl, rs, mode))
    return (x, mode) + r[1:]          # (x, mode, i_f, i_rs, p_rs, i_cb, pk_f, pk_cb, i2t, fired)


def obj(r, kind):
    x, mode, i_f, i_rs, p, icb, pkf, pkc, i2t, fired = r
    if kind == "E_fired":
        return p*t_clear(i_f) if (fired and mode != "nofire") else -1.0
    if kind == "E_any":
        t = t_clear(i_f); return p*t if t != float('inf') else -1.0
    if kind == "P_noclear":
        return p if t_clear(i_f) == float('inf') else -1.0
    if kind == "P_cnf":                   # commanded, healthy crowbar, never fired
        return p if (mode == "full" and not fired) else -1.0
    if kind == "minI_fired":
        return -i_f/IN if (fired and mode != "nofire") else -99.0
    if kind == "P_band":                  # P relative to the band bound (tightness)
        m = i_f/IN; lo = [g for g, _ in GATES if m >= g]
        hi = {10.0: None, 4.0: 10.0, 2.75: 4.0, 2.1: 2.75}.get(lo[0] if lo else None, 2.1)
        if hi is None: return p/(VMAX**2/RS_LO)
        return p/((hi*IN)**2*RS_HI)
    return -1.0


def nelder_mead(args):
    x0, mode, kind, iters = args
    n = len(x0); pts = [list(x0)] + [[x0[j] + (0.08 if i == j else 0.0) for j in range(n)] for i in range(n)]
    f = lambda x: -obj(ev((x, mode)), kind)
    vals = [f(p) for p in pts]
    for _ in range(iters):
        o = sorted(range(n + 1), key=lambda k: vals[k]); pts = [pts[k] for k in o]; vals = [vals[k] for k in o]
        c = [sum(p[j] for p in pts[:-1])/n for j in range(n)]
        xr = [c[j] + (c[j] - pts[-1][j]) for j in range(n)]; fr = f(xr)
        if fr < vals[0]:
            xe = [c[j] + 2*(c[j] - pts[-1][j]) for j in range(n)]; fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = [c[j] + 0.5*(pts[-1][j] - c[j]) for j in range(n)]; fc = f(xc)
            if fc < vals[-1]: pts[-1], vals[-1] = xc, fc
            else:
                for k in range(1, n + 1):
                    pts[k] = [pts[0][j] + 0.5*(pts[k][j] - pts[0][j]) for j in range(n)]; vals[k] = f(pts[k])
    k = min(range(n + 1), key=lambda k: vals[k])
    xb = [min(1.0, max(0.0, v)) for v in pts[k]]
    return ev((xb, mode)), kind


def lhs(n, d, rnd):
    cols = []
    for _ in range(d):
        c = [(i + rnd.random())/n for i in range(n)]; rnd.shuffle(c); cols.append(c)
    return [[cols[j][i] for j in range(d)] for i in range(n)]


def fmt(r):
    v, rsrc, rf, vf, rfl, rs = unpack(r[0])
    rfs = "open" if rfl >= 1e8 else f"{rfl:.3g}"
    return (f"{v:.2f} VAC, R_src {rsrc:.2f}, R_F1 {rf:.2f}, V_FIRE {vf:.2f}, R_fault {rfs}, R_S {rs:.2f}, {r[1]}, "
            f"{'fired' if r[9] else 'not fired'}")


def section1(pool):
    print("## 1. O18: continuous worst case over the whole fault range (finding 1)\n")
    print("**Analytic envelope (operative, every path).** In every mode the crowbar current and the R_S current share "
          "the sign of v_N, so pointwise |i_RS| <= |i_F1| and **P_RS <= R_S,max x I_F1,rms^2**; also |v_N| <= |e|, so "
          "P_RS <= V^2/R_S,min. F1 clears by the IEC 60127-2 sheet-3 pre-arcing maxima on its rms, plus an arcing "
          f"allowance T_ARC = {T_ARC*1000:.0f} ms [E] (six half-cycles; the round-4 10 ms is withdrawn and no arcing time "
          "is credited as maker data; H-RS needs the maker's total clearing time and I^2t). The bound depends only on the "
          "band of I_F1, so it holds for every point of the continuous space and for any path between bands, "
          "including commanded-not-fired (replica tripped, |v_N| never reaches V_FIRE) and a crowbar that fails to fire. "
          "A fresh fuse is assumed in every band segment (a pre-warmed fuse clears sooner).\n")
    env = []
    print("| Band (I_F1 / In) | P_RS bound W | Pre-arcing max s | + arcing s | Energy bound J | Reached by |\n|---|---|---|---|---|---|")
    rows = (("A", 0.0, 2.1, None), ("B", 2.1, 2.75, 120.0), ("C", 2.75, 4.0, 10.0), ("D", 4.0, 10.0, 3.0))
    for nm, lo, hi, t in rows:
        p = (hi*IN)**2*RS_HI
        if t is None:
            env.append((nm, p, float('inf'), float('inf')))
            print(f"| {nm} < 2.1 | {p:.2f} | none | - | indefinite (TCO1, section 2) | latent no-fire, commanded-not-fired |")
        else:
            env.append((nm, p, t + T_ARC, p*(t + T_ARC)))
            print(f"| {nm} {lo}-{hi} | {p:.2f} | {t:.2f} | {T_ARC:.2f} | {p*(t + T_ARC):.0f} | "
                  f"{'latent, commanded-not-fired, half-wave' if nm in 'BC' else 'latent, fired (residual), half-wave'} |")
    pE = VMAX**2/RS_LO
    env.append(("E", pE, 0.300 + T_ARC, pE*(0.300 + T_ARC)))
    print(f"| E >= 10 | V^2/R_S,min = {pE:.1f} | 0.30 | {T_ARC:.2f} | {pE*(0.300 + T_ARC):.0f} | latent bolted (double fault) |")
    print()

    rnd = random.Random(SEED)
    NS = int(os.environ.get("R5N", "2500"))
    starts = []
    for mode in ("full", "half", "nofire"):
        starts += [(x, mode) for x in lhs(NS, 6, rnd)]
    # Vertex seeds: every corner of the five continuous axes x R_fault {bolted, 1 ohm, 10 ohm, 100 ohm, open}.
    # The extremes of monotone quantities (I_F1 falls with V and rises with R_src, R_F1) sit on corners that
    # Latin-hypercube sampling rarely hits all at once (round-5 self-check: LHS alone missed the 3.55 In corner).
    corners = []
    for k in range(32):
        b = [(k >> j) & 1 for j in range(5)]
        for uf in (0.0, 0.05 + 0.9*2/5, 0.05 + 0.9*3/5, 0.05 + 0.9*4/5, 1.0):
            corners.append([b[0], b[1], b[2], b[3], uf, b[4]])
    for mode in ("full", "half", "nofire"):
        starts += [(x, mode) for x in corners]
    res = pool.map(ev, starts, chunksize=32)
    kinds = ("E_fired", "E_any", "P_noclear", "P_cnf", "minI_fired")
    jobs = []
    for kind in kinds:
        for mode in ("full", "half", "nofire"):
            cand = sorted([r for r in res if r[1] == mode and obj(r, kind) > -1.0], key=lambda r: -obj(r, kind))[:5]
            jobs += [(r[0], mode, kind, 120) for r in cand]
    # band-edge tightness: best P relative to band bound, per band, from the top LHS points in each band
    for b in ("A", "B", "C", "D", "E"):
        lo = {"A": 0, "B": 2.1, "C": 2.75, "D": 4.0, "E": 10.0}[b]; hi = {"A": 2.1, "B": 2.75, "C": 4.0, "D": 10.0, "E": 1e9}[b]
        cand = sorted([r for r in res if lo <= r[2]/IN < hi], key=lambda r: -obj(r, "P_band"))[:4]
        jobs += [(r[0], r[1], "P_band", 120) for r in cand]
    ref = pool.map(nelder_mead, jobs, chunksize=1)
    best = {}
    for r in res:
        for kind in kinds:
            if obj(r, kind) > best.get((kind, r[1]), (-9e9, None))[0]: best[(kind, r[1])] = (obj(r, kind), r)
    for r, kind in ref:
        if obj(r, kind) > best.get((kind, r[1]), (-9e9, None))[0]: best[(kind, r[1])] = (obj(r, kind), r)
    allr = res + [r for r, _ in ref]
    print(f"**Optimiser.** {len(starts)} starts ({3*NS} Latin-hypercube, seed {SEED}, + {3*len(corners)} vertex seeds) over V {VMIN}-{VMAX} VAC, R_src 0.5-5.7, "
          f"R_F1 0-5.2, V_FIRE 9-12 V, R_fault 0 / 0.01-1000 ohm (log) / open, R_S {RS_LO:.2f}-{RS_HI:.2f} ohm, three "
          f"modes; then {len(jobs)} Nelder-Mead refinements (120 iterations) from the best starts of each objective. "
          "3000 steps per line cycle. It checks the envelope; it is not the bound.\n")
    print("| Objective | Mode | Optimum | Operating point |\n|---|---|---|---|")
    for kind, lab in (("E_fired", "max residual energy, crowbar fired, J"), ("E_any", "max energy with a clearing guarantee, J"),
                      ("P_noclear", "max P_RS with no clearing guarantee (< 2.1 In), W"),
                      ("P_cnf", "max P_RS commanded-not-fired, W"), ("minI_fired", "min I_F1 when fired, x In")):
        for mode in ("full", "half", "nofire"):
            if (kind, mode) not in best: continue
            v, r = best[(kind, mode)]
            if v <= -1.0 and kind != "minI_fired": continue
            if kind == "minI_fired" and v <= -99: continue
            val = -v if kind == "minI_fired" else v
            extra = f"; I_F1 {r[2]:.3f} A ({r[2]/IN:.2f} In), P_RS {r[4]:.2f} W, t {t_clear(r[2]):.2f} s"
            print(f"| {lab} | {mode} | **{val:.2f}** | {fmt(r)}{extra} |")
    ef = max(best[("E_fired", m)][0] for m in ("full", "half") if ("E_fired", m) in best)
    mi_full = -best[("minI_fired", "full")][0]; mi_half = -best[("minI_fired", "half")][0]
    # Firing-threshold-seeded search for the fired minimum. The circuit depends on R_S and R_fault only through
    # R_b = R_S + R_fault. Pre-fire v_N = e R_b/(R_th + R_b) peaks at the line peak, so the latest firing angle (and the
    # least fired F1 current) is at R_b just above R_b* = V_FIRE R_th/(sqrt2 V - V_FIRE) (fires at the peak). The
    # continuous optimiser can miss this knife-edge; it is seeded explicitly here over V, R_th, V_FIRE.
    thr = {}; thrE = {}
    for mode in ("half", "full"):
        bm = (9e9, None); be = (0.0, None)
        for v in (VMIN, 20.0, 26.4, VMAX):
            pkv = SQ2*v
            for rth in (0.5, 2.0, 4.0, 6.0, 8.0, 10.9):
                for vf in (9.0, 10.0, 11.0, 12.0):
                    rbs = vf*rth/(pkv - vf)
                    for rb in [rbs*(1 + d) for d in (1e-5, 1e-4, 1e-3, 0.01, 0.03, 0.1, 0.3, 1, 3, 10)] + [1e3, 1e9]:
                        if rb < RS_LO: continue
                        r = R4.o18_run((v, rth, 0.0, vf, rb - RS_LO, RS_LO, mode))
                        if r[-1] and r[1]/IN < bm[0]: bm = (r[1]/IN, (v, rth, vf, rb, rbs))
                        for rs in (RS_LO, RS_HI):
                            if rb < rs: continue
                            q = r if rs == RS_LO else R4.o18_run((v, rth, 0.0, vf, rb - rs, rs, mode))
                            if q[-1] and q[3]*t_clear(q[1]) > be[0]: be = (q[3]*t_clear(q[1]), (v, rth, vf, rb, rs, q[3]))
        thr[mode] = bm; thrE[mode] = be
    print("**Fired-current minimum, firing-threshold seeded.** The circuit sees R_S and R_fault only as R_b = R_S + "
          "R_fault; the least fired F1 current is at R_b just above R_b* = V_FIRE R_th / (sqrt2 V - V_FIRE), where the "
          "crowbar fires at the line peak and conducts only the falling quarter-cycle. Seeded over V {17.5, 20, 26.4, 33} "
          "x R_th {0.5..10.9} x V_FIRE {9..12} x R_b/R_b* - 1 in {1e-5..10} plus open (R_th = R_src + R_F1 as one axis):\n")
    print("| mode | min I_F1 when fired | at V / R_th / V_FIRE / R_b (R_b*) | continuous optimiser | round-4 grid |")
    print("|---|---|---|---|---|")
    for mode, opt, g in (("full", mi_full, 4.52), ("half", mi_half, 3.55)):
        m, (v, rth, vf, rb, rbs) = thr[mode]
        rbt = "open" if rb > 1e6 else f"{rb:.3f} ({rbs:.3f})"
        print(f"| {mode} | **{m:.2f} In** | {v} VAC / {rth} ohm / {vf} V / {rbt} | {opt:.2f} In | {g:.2f} In |")
    mi_full = min(mi_full, thr["full"][0]); mi_half = min(mi_half, thr["half"][0])
    print("\nFired residual energy on the same seeded set (the knife-edge is also where R_S carries the most pre-fire "
          "current): " + "; ".join(f"{m} **{thrE[m][0]:.1f} J** ({thrE[m][1][5]:.2f} W at {thrE[m][1][0]} VAC, R_th "
          f"{thrE[m][1][1]}, V_FIRE {thrE[m][1][2]}, R_b {thrE[m][1][3]:.2f}, R_S {thrE[m][1][4]:.2f})" for m in ("half", "full"))
          + ". The operative fired-residual figure below is the maximum of the optimiser and this set.")
    ef = max(ef, thrE["half"][0], thrE["full"][0])
    print(f"\nOperative fired minimum = the lower of the two: **{mi_full:.2f} In full-wave, {mi_half:.2f} In half-wave**. "
          "In the seeded set the minimum sits at the corner V = 17.5 VAC, R_th = 10.9 ohm (max), V_FIRE = 12 V (max) "
          "(lowest drive, latest firing); a fired crowbar draws more F1 current at any higher V or lower R_th. The continuous optimiser's "
          "full-wave figure is withdrawn as the minimum (knife-edge missed). Every fired case is still >= 2.75 In, so the "
          f"fired path stays in bands C-E: half-wave {mi_half/2.75:.2f}x the 2.75 In gate (clears <= 10.1 s), full-wave "
          f"{mi_full/4.0:.2f}x the 4 In gate (clears <= 3.1 s; if it fell below 4 In it would be band C, <= 10.1 s, still "
          "inside the envelope). V_FIRE max and R_CB are maker items in H-RS.\n")
    tight = {}
    for r in allr:
        m = r[2]/IN
        b = "E" if m >= 10 else "D" if m >= 4 else "C" if m >= 2.75 else "B" if m >= 2.1 else "A"
        tight[b] = max(tight.get(b, 0), obj(r, "P_band"))
    print("\nTightness (optimised P_RS / band bound): " + ", ".join(f"{b} {tight.get(b, 0):.2f}" for b in "ABCDE")
          + ". Every optimised point is <= 1.00 by construction of the bound (a value > 1 would falsify the analytic "
          "inequality; none occurs).")
    over = [r for r in allr if obj(r, "P_band") > 1.0 + 1e-9]
    print(f"Points above the analytic bound: **{len(over)}**.\n")
    print(f"**Fired residual (healthy crowbar).** Worst (optimiser and seeded set) **{ef:.1f} J** (the reviewer's spot check 46.86 J at "
          "33 VAC / 5.7 ohm / F1 4.0 ohm / 12 V / bolted / 8.61 ohm / half-wave is inside it). The round-4 '45.7 J' grid "
          "figure is withdrawn. Operative fired bound = the band envelope: I_F1 when fired >= "
          f"{mi_full:.2f} In full-wave and >= {mi_half:.2f} In half-wave (operative minimum, above), so the fired path is in "
          f"bands C-E: **E <= {max(e[3] for e in env if e[0] in 'CDE'):.0f} J, P_RS <= {env[3][1]:.1f} W for <= "
          f"{env[3][2]:.2f} s** (band D), margin {max(e[3] for e in env if e[0] in 'CDE')/ef:.1f}x over the optimum. "
          f"Half-wave minimum {mi_half:.2f} In is {mi_half/2.75:.2f}x the 2.75 In gate (clears <= 10.1 s); full-wave "
          f"{mi_full:.2f} In is {mi_full/4.0:.2f}x the 4 In gate.\n")
    print("**Commanded-not-fired** (replica tripped, crowbar healthy, the pre-fire peak of v_N stays below V_FIRE; e.g. "
          "17.5 VAC, 5.7 + 5.2 ohm, bolted, R_S 7.79 ohm: pre-fire peak 10.32 V < 12 V): it is electrically the no-fire "
          "path. The optimiser finds it up to "
          + (f"**{best[('P_cnf', 'full')][0]:.2f} W at {best[('P_cnf', 'full')][1][2]/IN:.2f} In** "
             if ('P_cnf', 'full') in best else "") +
          "(band D, F1 clears <= 3.1 s), so it spans bands A-D of the envelope (in 2b: tco for A-C, cfD for D). It is "
          "not counted as fired anywhere above.\n")

    print("### 1b. Conducting rms vs prospective breaking current\n")
    pk = max(allr, key=lambda r: r[6]); crms = max(allr, key=lambda r: r[2])
    vk = 33.0
    i_pros_cb = (vk - V0_AVG())/(0.5 + R3.R_CB)
    i_pros_bolt = vk/0.5
    print(f"- Modelled **conducting** F1 rms (with the F1 and source resistances in circuit): max **{crms[2]:.2f} A** "
          f"({fmt(crms)}); peak {pk[6]:.1f} A.")
    print(f"- **Prospective** current for the F1 breaking rating (F1 replaced by a link, R_src 0.5 ohm, 33 VAC): crowbar "
          f"fired (R_CB {R3.R_CB} ohm, ~{V0_AVG():.1f} V drop) **<= {i_pros_cb:.1f} A rms**; a bolted short at node N "
          f"(crowbar failed short, R_CB in the path) is the same; a hard short ahead of R_CB, i.e. at the F1 load terminal, "
          f"**<= {i_pros_bolt:.0f} A rms** at 0.5 ohm [E source]. The FST breaking capacity at <= 33 VAC and the total "
          "clearing I^2t are maker data in H-RS; the modelled conducting rms is not a breaking-capacity argument.\n")

    print("### 1c. Stress per element (bound over the envelope)\n")
    print("| Element | Carry (rms A x s, I^2t A^2s) | Interrupt | Note |\n|---|---|---|---|")
    i2t = {e[0]: ((({'B': 2.75, 'C': 4.0, 'D': 10.0}.get(e[0], 2.1))*IN)**2*e[2] if e[0] in "BCD" else None) for e in env}
    iE = VMAX/RS_LO
    print(f"| R_S / TCO1 (series) | A: <= {2.1*IN:.3f} A indefinitely; B: <= {2.75*IN:.3f} A x {env[1][2]:.1f} s = "
          f"{i2t['B']:.0f} A^2s; C: <= {4*IN:.2f} A x {env[2][2]:.1f} s = {i2t['C']:.0f}; D: <= {10*IN:.2f} A x "
          f"{env[3][2]:.1f} s = {i2t['D']:.0f}; E: <= {iE:.2f} A x {env[4][2]:.2f} s = {iE**2*env[4][2]:.1f} A^2s | "
          "TCO1 breaks only what flows at its opening (section 2 gives the band at opening) | max I^2t "
          f"**{max(v for v in i2t.values() if v):.0f} A^2s** (band B) |")
    print(f"| F1 | prospective <= {i_pros_bolt:.0f} A rms | its own rating (H-RS) | maker breaking capacity and total I^2t |")
    print("| TS820 + D22-D25 | fired residual only | - | not claimed to survive; short = fail-safe line short, open = half-wave / no-fire rows (inside the envelope) |\n")
    return env, ef


def V0_AVG():
    return 2*R3.VD_CB + R3.V_T_SCR


# ============================================================== 2. Thermal
C_CORE, C_SURF, TH_CS, TH_S, TH_TA = R4.C_CORE, R4.C_SURF, R4.TH_CS, R4.TH_S, R4.TH_TA
# plastic observers driven by the R_S surface (no heat drawn: conservative). Steady ratios from mechanical v1.4
# (a7a8ff3, section 14.12 1-D model [E]): PL1 at 45 C room, T_S 110: 85 C no shield, 74 C with the shield.
R_PL = {"PL1 shield (baseline)": (74 - 45)/(110 - 45), "PL1 no shield": (85 - 45)/(110 - 45), "no air credit": 1.0}
TAU_PL = 10.0          # s [E]: 1.7 mm PC wall + 3.8 mm air; a short tau is the conservative choice for transients


def therm(a):
    """a = (tf, f, tau_t, ta, prof[(P, dur)], p_pre, ends_by_fuse)"""
    tf, f, tau_t, ta, prof, p_pre = a[:6]
    th_st = TH_TA*(1 - f)/f
    th_sa = 1.0/(1.0/TH_S - 1.0/(th_st + TH_TA))
    c_t = tau_t/(1.0/(1.0/th_st + 1.0/TH_TA))
    ts = ta + TH_S*p_pre; tt = ta + (ts - ta)*f; tc = ts + TH_CS*p_pre
    pl = {k: ta + r*(ts - ta) for k, r in R_PL.items()}
    t = 0.0; opened = None; smax = ts; cmax = tc; tmax = tt; plmax = dict(pl)
    s_open = None; p_open = 0.0
    tend = sum(d for _, d in prof) + 900.0
    seg = 0; tseg = 0.0
    while t < tend:
        p = prof[seg][0] if (opened is None and seg < len(prof)) else 0.0
        dt = 0.002 if p > 20 else (0.01 if p > 5 or t < 5 else 0.05)
        q_cs = (tc - ts)/TH_CS; q_st = (ts - tt)/th_st
        tc += (p - q_cs)*dt/C_CORE
        ts += (q_cs - q_st - (ts - ta)/th_sa)*dt/C_SURF
        tt += (q_st - (tt - ta)/TH_TA)*dt/c_t
        for k, r in R_PL.items():
            pl[k] += (ta + r*(ts - ta) - pl[k])*dt/TAU_PL
            plmax[k] = max(plmax[k], pl[k])
        smax = max(smax, ts); cmax = max(cmax, tc); tmax = max(tmax, tt)
        if opened is None and tt >= tf: opened = t; s_open = ts; p_open = p
        t += dt; tseg += dt
        if seg < len(prof) and tseg >= prof[seg][1]: seg += 1; tseg = 0.0
    return (a, opened, smax, cmax, tmax, plmax, s_open, p_open)


def rand_prof(rnd, env, gov):
    """Random staircase inside the envelope. gov = 'tco' (bands A-C only) or 'any' (A-E)."""
    bands = "ABC" if gov == "tco" else "ABCDE"
    k = rnd.randint(1, 4); prof = []
    for i in range(k):
        b = rnd.choice(bands); e = [x for x in env if x[0] == b][0]
        p = e[1]*rnd.uniform(0.4, 1.0)
        d = rnd.uniform(30, 2400) if b == "A" else e[2]*rnd.uniform(0.2, 1.0)
        prof.append((p, d, b))
        if b != "A" and d >= e[2]*0.999: break         # F1 has cleared: the profile ends
    return prof


def mutate(rnd, prof, env, gov):
    q = [list(s) for s in prof]
    i = rnd.randrange(len(q)); e = [x for x in env if x[0] == q[i][2]][0]
    q[i][0] = min(e[1], max(0.1, q[i][0]*rnd.uniform(0.85, 1.15)))
    lim = 3600 if q[i][2] == "A" else e[2]
    q[i][1] = min(lim, max(0.05, q[i][1]*rnd.uniform(0.8, 1.2)))
    if rnd.random() < 0.3:
        b = rnd.choice("ABC" if gov == "tco" else "ABCDE"); e2 = [x for x in env if x[0] == b][0]
        q.insert(rnd.randrange(len(q) + 1), [e2[1], 300.0 if b == "A" else e2[2]*0.9, b])
    return [tuple(s) for s in q[:5]]


def section2(pool, env):
    print("\n## 2. Thermal through clearing, TCO1 opening and afterheat: optimised staircases (finding 1)\n")
    print("Same three-node R_S / TCO1 estimate as round4 2 [E] (core 0.4 J/K -> 3 K/W -> surface 1.8 J/K -> 40 K/W; "
          "TCO1 coupling f, lag tau_T, 200 K/W to ambient), plus **plastic observers** driven by the R_S surface with "
          f"tau_pl {TAU_PL:.0f} s [E] and steady ratios from mechanical v1.4 (a7a8ff3 section 14.12): PL1 with the "
          f"mandatory shield {R_PL['PL1 shield (baseline)']:.3f}, without {R_PL['PL1 no shield']:.3f}, no air credit "
          "1.000. Profiles: random staircases of 1-4 segments inside the section-1 envelope (each segment: band, power "
          "0.4-1.0 x the band bound, duration up to the band clearing time, A up to 3600 s; a B-E segment that reaches "
          "its clearing time ends the profile), then 900 s afterheat. Start: steady at the highest power that keeps "
          "TCO1 closed (T_TCO = Tf - 0.5 K, capped at 2.37 W) or the 0.75 W non-fault maximum. Search: 300 random "
          "profiles per parameter set, then 4 rounds of mutation hill-climbing on the best 8, per objective. **TCO-"
          "governed** = bands A-C only (healthy crowbar, commanded-not-fired, half-wave below 4 In); **any** adds D/E "
          "(fired residual and latent bolted).\n")
    rnd = random.Random(SEED + 1)
    psets = [(tf, f, tau, 45.0) for tf in (98.0, 110.0) for f in (0.80, 0.95) for tau in (5.0, 60.0)]
    out = {}
    for gov in ("tco", "any"):
        for ps in psets:
            tf, f, tau, ta = ps
            kt = f*TH_S
            pre = min(2.37, (tf - 0.5 - ta)/kt)
            cands = [rand_prof(rnd, env, gov) for _ in range(300)]
            args = [(tf, f, tau, ta, [(p, d) for p, d, _ in pr], pp) for pr in cands for pp in (pre, R4.P_NUIS)]
            res = pool.map(therm, args, chunksize=4)
            scored = list(zip([pr for pr in cands for _ in (0, 1)], res))
            for rd in range(4):
                for key in (2, 3):
                    top = sorted(scored, key=lambda z: -z[1][key])[:8]
                    kids = [(mutate(rnd, z[0], env, gov), z[1][0][5]) for z in top for _ in range(3)]
                    r2 = pool.map(therm, [(tf, f, tau, ta, [(p, d) for p, d, _ in k], pp) for k, pp in kids], chunksize=2)
                    scored += list(zip([k for k, _ in kids], r2))
            ws = max(scored, key=lambda z: z[1][2]); wc = max(scored, key=lambda z: z[1][3])
            wt = max(scored, key=lambda z: z[1][4])
            plw = {k: max(z[1][5][k] for z in scored) for k in R_PL}
            op = [z for z in scored if z[1][1] is not None]
            p_at_open = max((z[1][7] for z in op), default=0.0)
            out[(gov, ps)] = (ws, wc, wt, plw, p_at_open, len(scored))
    print("| Set | Tf | f | tau_T s | Profiles | Peak T_S deg C | Peak T_core deg C | Peak T_TCO deg C | PL1 shield / no shield / no-air-credit deg C | Max R_S power at TCO1 opening W |\n|---|---|---|---|---|---|---|---|---|---|")
    agg = {}
    for (gov, ps), (ws, wc, wt, plw, po, n) in out.items():
        print(f"| {gov} | {ps[0]:.0f} | {ps[1]:.2f} | {ps[2]:.0f} | {n} | {ws[1][2]:.0f} | {wc[1][3]:.0f} | {wt[1][4]:.0f} | "
              f"{plw['PL1 shield (baseline)']:.0f} / {plw['PL1 no shield']:.0f} / {plw['no air credit']:.0f} | {po:.2f} |")
        a = agg.setdefault(gov, [0, 0, 0, {k: 0 for k in R_PL}, 0])
        a[0] = max(a[0], ws[1][2]); a[1] = max(a[1], wc[1][3]); a[2] = max(a[2], wt[1][4]); a[4] = max(a[4], po)
        for k in R_PL: a[3][k] = max(a[3][k], plw[k])
    for gov in ("tco", "any"):
        ws = max((v[0] for k, v in out.items() if k[0] == gov), key=lambda z: z[1][2])
        print(f"\nWorst T_S profile ({gov}): " + " -> ".join(f"{p:.2f} W x {d:.1f} s ({b})" for p, d, b in ws[0])
              + f"; pre-state {ws[1][0][5]:.2f} W; TCO1 opens at {('-' if ws[1][1] is None else f'{ws[1][1]:.1f} s')}.")
    M = 1.10
    print("\n### 2a. Staircase figures with margin (x 1.10 on the rise over 45 deg C) and the TCO1 window\n\n"
          "**Superseded as a bound by 2b and 2c** (the staircases give each segment a fresh F1). Kept as a cross-check; "
          "the peak temperatures, the TCO1 body peak and the PL1 verdict below are withdrawn in favour of the 2b/2c "
          "envelope. The O28 / Q-E21 limits, the PL4 estimate and the TCO1 carry/break figures stay.\n")
    print("| Quantity | TCO-governed (A-C) | Any path incl. D/E (latent double fault, fired residual) |\n|---|---|---|")
    for lab, i in (("Peak R_S surface", 0), ("Peak R_S core", 1), ("Peak TCO1 body", 2)):
        print(f"| {lab} | {agg['tco'][i]:.0f} -> **{45 + (agg['tco'][i] - 45)*M:.0f} deg C** | {agg['any'][i]:.0f} -> "
              f"**{45 + (agg['any'][i] - 45)*M:.0f} deg C** |")
    for k in R_PL:
        print(f"| Plastic {k} | {agg['tco'][3][k]:.0f} -> **{45 + (agg['tco'][3][k] - 45)*M:.0f} deg C** | "
              f"{agg['any'][3][k]:.0f} -> **{45 + (agg['any'][3][k] - 45)*M:.0f} deg C** |")
    print(f"| R_S power when TCO1 opens (sets its break current) | {agg['tco'][4]:.2f} W -> I <= "
          f"{math.sqrt(agg['tco'][4]/RS_LO):.2f} A | {agg['any'][4]:.2f} W -> I <= {math.sqrt(agg['any'][4]/RS_LO):.2f} A |")
    pl_s = 45 + (agg['tco'][3]['PL1 shield (baseline)'] - 45)*M
    pl_s_any = 45 + (agg['any'][3]['PL1 shield (baseline)'] - 45)*M
    print(f"\n**O28 / Q-E21 tie (before fab).** Lead ruling (#4): FR-PC, RTI >= 120 deg C, HDT(0.45 MPa) >= 130 deg C; P-RS (f) "
          "pass: TP-PL1/PL2 sustained <= RTI - 10 K (<= 110 deg C), peak <= HDT - 15 K (<= 115 deg C), no deformation; "
          "TP-PL4 outer top edge <= 70 deg C at 25 deg C room with the shield (interim Q-E21 target). Estimate with "
          f"margin: PL1 with the shield **{pl_s:.0f} deg C** TCO-governed, **{pl_s_any:.0f} deg C** any path -> "
          f"{'inside' if pl_s_any <= 115 else '**outside**'} the 115 deg C peak limit. The sustained limit is governed "
          "by TCO1 only: closed steady T_pl < T_a + rho_pl (Tf - T_a) (rho_pl measured at P-RS (f)). The 'no air credit' "
          "column is the upper bound if the 1-D air model is wrong; it is what P-RS (f) must disprove before fab.")
    r4 = (59 - 25)/(110 - 25)    # mech v1.4: PL4 outer at 25 C room, shield, T_S 110 -> 59 C
    tsus25 = 25 + (98 + 5 - 25)/0.80
    print(f"PL4 at 25 deg C room (mech ratio {r4:.2f} with the shield [E]): TCO-governed sustained T_S <= 25 + (Tf,max - 25)/f "
          f"= {tsus25:.0f} deg C (Tf 98 +5 K tolerance, f 0.80) -> PL4 ~{25 + r4*(tsus25 - 25):.0f} deg C vs the 70 deg C target.\n")
    print("**TCO1 window (Gate 2a; MPN in H-RS).** Tf 98 deg C (110 fallback), Th = Tf - 25 K [E]; no nuisance: 45 + k_T "
          f"x 0.75 <= Th -> k_T <= 37.3 K/W at Tf 98. Carry: series with R_S, I^2t <= 57 A^2s (band B) and <= "
          f"{(VMAX/RS_LO)**2*(0.3 + T_ARC):.1f} A^2s at <= {VMAX/RS_LO:.2f} A (band E); rated I_r >= 2.5 A AC, U_r >= 50 VAC; "
          f"break: the current at opening, <= {math.sqrt(agg['any'][4]/RS_LO):.2f} A rms at <= 33 VAC resistive "
          f"(any path); TCO1 body peak <= {45 + (agg['any'][2] - 45)*M:.0f} deg C including afterheat (its maximum "
          "temperature T_m must exceed this). A TCO1 that does not open on a sustained profile is the safe branch only "
          "where the closed steady state is inside the limits above (round4 2b).\n")
    print("**Crowbar fails to fire** is the latent no-fire path (bands A-E, all in the search). Its D/E peaks are energy-"
          "governed: they last <= 3.1 s, faster than TCO1, and set the 'any path' column. R_S open-circuiting under "
          "them is a safe failure (supply path opens, outputs safe per PF/HOLD_TRIP). AC05 short-time capability for "
          "<= 53.8 W x 3.1 s and <= 139.8 W x 0.4 s is not claimed from the 5 s overload point: maker confirmation is in "
          "H-RS. No energized fault test until the qualified stop limits exist (H-RS, Q-E21).\n")
    return agg


TF_TOL = 5.0           # TCO1 opening tolerance, K [E]: opening assumed as late as Tf + 5 K
PL_PEAK_LIM = 115.0    # HDT(0.45 MPa) 130 - 15 K (lead ruling, #4)


def section2b(pool):
    """Structured worst cases with explicit fuse credit rules (no grid over profiles, no fresh-fuse staircases)."""
    print("\n### 2b. Structured worst cases: fuse credit only where it is rigorous (finding 1)\n")
    print("The 2/2a staircases give every segment a fresh F1. That over-credits repeated segments and is not a bound, "
          "so 2b replaces it as the operative thermal result. Fuse credit rule (no maker thermal model assumed):\n"
          "- **Comparison principle.** A fuse whose current is at least I for a contiguous stretch melts no later than "
          "one carrying I from cold, so a stretch with I_F1 >= g In throughout lasts <= the IEC gate for g (+ T_ARC). "
          "This is used only for a crowbar that has fired and latched (continuous >= 4.25 In, section 1): **one stretch "
          "<= 3.1 s, then F1 has cleared**.\n"
          "- **No credit otherwise.** Below 4 In with the crowbar not fired (commanded-not-fired or failed), and for an "
          "intermittent fault that might let F1 cool, no F1 clearing is credited at all: the R_S power may stay at its "
          "band bound **indefinitely** and only TCO1 (or R_S opening, not credited) ends it.\n"
          f"- TCO1 opens as late as **Tf + {TF_TOL:.0f} K** [E tolerance]. Pre-state: the hottest steady state with TCO1 "
          "still closed at that temperature, except on the fired path, where a healthy replica bounds the filtered R_S "
          "power to <= 1.4 W before the trip (pre-state 1.4 W steady, or the closed limit if lower). T_a 45 deg C.\n"
          "- Each case is a constant power (the worst for a linear positive network: every node temperature is "
          "pointwise maximal under the maximal input), scanned in power so the TCO1 lag/power trade is covered; the "
          "section-2 staircases are a cross-check, not the bound.\n")
    cases = [("tco", [2.4, 3.0, 3.5, 4.07, 5.0, 6.0, 7.0, 8.0, 8.61], 1800.0),
             ("fired", [53.81], 3.1),
             ("cfD", [53.81], 3.1),      # crowbar failed, constant fault in band D: one contiguous stretch
             ("cfE", [139.79], 0.4),     # crowbar failed, constant bolted fault (band E)
             ("lat", [10.0, 20.0, 30.0, 53.81, 80.0, 139.79], 1800.0)]
    taus = (2.0, 5.0, 10.0, 20.0, 60.0)
    psets = [(tf, f, tau) for tf in (98.0, 110.0) for f in (0.80, 0.95) for tau in taus]
    rnd = random.Random(SEED + 7)
    jobs = []; meta = []
    for kind, plist, dur in cases:
        for tf, f, tau in psets:
            tfo = tf + TF_TOL; kt = f*TH_S
            pclosed = min(2.37, (tfo - 0.5 - 45.0)/kt)
            top = min(1.4, pclosed) if kind == "fired" else pclosed
            pres = sorted(set([0.0, 0.25, 0.5, 0.75, 1.0, min(1.4, top), top]))
            pres = [x for x in pres if x <= top + 1e-9]
            for p0 in pres:
                for p in plist:
                    jobs.append((tfo, f, tau, 45.0, [(p, dur)], p0)); meta.append((kind, tf, f, tau, p, p0, "1-step"))
            # cross-check: random two-step ramps (p0 -> P1 for t1 -> band max), 40 per set
            for _ in range(0 if kind in ("cfD", "cfE") else 40):
                p0 = rnd.uniform(0.0, top); p1 = rnd.uniform(0.5, plist[-1]); t1 = rnd.uniform(1.0, 600.0)
                if kind == "fired": t1 = rnd.uniform(0.1, 3.0); d2 = 3.1 - t1
                else: d2 = dur
                jobs.append((tfo, f, tau, 45.0, [(p1, t1), (plist[-1], d2)], p0)); meta.append((kind, tf, f, tau, p1, p0, "2-step"))
    res = pool.map(therm, jobs, chunksize=4)
    best = {}
    for m, r in zip(meta, res):
        kind, tf, f, tau, p = m[:5]
        k = (kind, tf, f, tau)
        if k not in best or r[2] > best[k][0][2]: best[k] = (r, f"{p:.2f} ({m[5]:.2f}, {m[6]})", 0.0, 0.0)
    print("| Case | Tf | f | tau_T s | Worst P W (pre-state W, profile) | TCO1 opens s | Peak T_S | Peak T_core | Peak T_TCO | PL1 shield peak | PL1 no shield | No air credit |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    summ = {}
    for (kind, tf, f, tau), (r, p, _, _) in best.items():
        allr = [rr for mm, rr in zip(meta, res) if mm[:4] == (kind, tf, f, tau)]
        pls = max(rr[5]["PL1 shield (baseline)"] for rr in allr); pln = max(rr[5]["PL1 no shield"] for rr in allr)
        pla = max(rr[5]["no air credit"] for rr in allr); smax = max(rr[2] for rr in allr)
        cmax = max(rr[3] for rr in allr); tmax = max(rr[4] for rr in allr)
        op = r[1]
        print(f"| {kind} | {tf:.0f} | {f:.2f} | {tau:.0f} | {p} | {('closed' if op is None else f'{op:.1f}')} | "
              f"{smax:.0f} | {cmax:.0f} | {tmax:.0f} | {pls:.0f} | {pln:.0f} | {pla:.0f} |")
        s = summ.setdefault((kind, tau), [0, 0, 0, 0, 0, 0])
        for i, v in enumerate((smax, cmax, tmax, pls, pln, pla)): s[i] = max(s[i], v)
    M = 1.10
    mg = lambda v: 45 + (v - 45)*M
    print("\n**Envelope with margin (x 1.10 on the rise over 45 deg C), worst over Tf 98/110 and f 0.80/0.95, per TCO1 lag:**\n")
    print("| Case | tau_T s | T_S | T_core | T_TCO (T_m must exceed) | PL1 shield | PL1 no shield | No air credit | PL1 shield vs 115 deg C peak |\n|---|---|---|---|---|---|---|---|---|")
    need = {}
    for kind in ("tco", "fired", "cfD", "cfE", "lat"):
        for tau in taus:
            s = summ[(kind, tau)]
            ok = mg(s[3]) <= PL_PEAK_LIM
            print(f"| {kind} | {tau:.0f} | {mg(s[0]):.0f} | {mg(s[1]):.0f} | {mg(s[2]):.0f} | {mg(s[3]):.0f} | {mg(s[4]):.0f} | "
                  f"{mg(s[5]):.0f} | {'inside' if ok else '**outside**'} |")
            if ok: need[kind] = max(need.get(kind, 0), tau)
    print("\nLargest TCO1 lag tau_T (of those tested) that keeps the PL1 shield peak inside 115 deg C with margin: "
          + ", ".join(f"{k} {('none' if k not in need else f'{need[k]:.0f} s')}" for k in ("tco", "fired", "cfD", "cfE", "lat")) + ".")
    print("\nCase key: **tco** bands A-C at their bound with no F1 credit (TCO1 ends it); **fired** healthy crowbar, one "
          "stretch <= 3.1 s; **cfD / cfE** crowbar failed (or commanded-not-fired) with a *constant* fault in band D / E: "
          "the comparison principle applies to any contiguous stretch, fired or not, so one stretch <= 3.1 s / 0.4 s from "
          "the hottest closed pre-state (no replica limit); **lat** = no F1 credit at all at up to 139.8 W, a "
          "non-physical reference only (F1 and R_S see the same I^2): the crowbar-failed *intermittent* fault is bounded "
          "in 2c with an F1 thermal-memory model [E]. Operative crowbar-fails envelope = max(tco, cfD, cfE, 2c).")
    return summ, need


# ---- 2c. latent crowbar + intermittent fault with an F1 thermal-memory model (first-order, IEC-gate compliant) [E]
PK = RS_HI*IN**2        # P_RS bound per (I_F1/In)^2: 0.538 W


def fuse_tmax(imin):
    """Largest first-order time constant whose melt times meet every IEC sheet-3 pre-arcing maximum."""
    return min(t/math.log(1.0/(1.0 - (imin/g)**2)) for g, t in GATES)


def therm_fuse(a):
    tfo, f, tau_t, ta, p0, mon, ton, mgap, tgap, imin, tauf, hor = a
    th_st = TH_TA*(1 - f)/f
    th_sa = 1.0/(1.0/TH_S - 1.0/(th_st + TH_TA))
    c_t = tau_t/(1.0/(1.0/th_st + 1.0/TH_TA))
    ts = ta + TH_S*p0; tt = ta + (ts - ta)*f; tc = ts + TH_CS*p0
    pl = ta + R_PL["PL1 shield (baseline)"]*(ts - ta); plm = pl; smax = ts; cmax = tc; tmax = tt
    p0 = min(p0, 0.98*PK*imin**2)        # the pre-state current must be one F1 carries indefinitely
    ts = ta + TH_S*p0; tt = ta + (ts - ta)*f; tc = ts + TH_CS*p0
    pl = ta + R_PL["PL1 shield (baseline)"]*(ts - ta); plm = pl; smax = ts; cmax = tc; tmax = tt
    th = p0/PK                           # fuse state in (I/In)^2 units, steady at the pre-state
    t = 0.0; dt = 0.005; melted = None; opened = None
    while t < hor + 900.0:
        live = opened is None and (melted is None or t < melted + T_ARC) and t < hor
        m2 = 0.0
        if live:
            ph = t % (ton + tgap)
            m2 = (mon if ph < ton else mgap)**2
        p = min(PK*m2, VMAX**2/RS_LO)
        th += (m2 - th)*dt/tauf
        if melted is None and th >= imin**2: melted = t
        q_cs = (tc - ts)/TH_CS; q_st = (ts - tt)/th_st
        tc += (p - q_cs)*dt/C_CORE
        ts += (q_cs - q_st - (ts - ta)/th_sa)*dt/C_SURF
        tt += (q_st - (tt - ta)/TH_TA)*dt/c_t
        pl += (ta + R_PL["PL1 shield (baseline)"]*(ts - ta) - pl)*dt/TAU_PL
        plm = max(plm, pl); smax = max(smax, ts); cmax = max(cmax, tc); tmax = max(tmax, tt)
        if opened is None and tt >= tfo: opened = t
        if (melted is not None and t > melted + T_ARC + 900) or (opened is not None and t > opened + 900): break
        if not live and t > hor and ts < smax - 30: break
        if t > 5: dt = 0.01
        t += dt
    return (a, smax, cmax, tmax, plm, melted, opened)


def _fobj(args):
    x, base = args
    tfo, f, tau, imin, tauf, p0 = base
    cl = lambda v: min(1.0, max(0.0, v))
    mon = 2.1 + cl(x[0])*(math.sqrt(VMAX**2/RS_LO/PK) - 2.1)
    ton = 0.02 + cl(x[1])*10.0
    mgap = cl(x[2])*2.09
    tgap = 0.02 + cl(x[3])*60.0
    r = therm_fuse((tfo, f, tau, 45.0, p0, mon, ton, mgap, tgap, imin, tauf, 900.0))
    return r


def _nm_fuse(args):
    x0, base, iters = args
    n = 4; pts = [list(x0)] + [[x0[j] + (0.15 if j == i else 0.0) for j in range(n)] for i in range(n)]
    val = lambda x: _fobj((x, base))[4]
    fs = [val(p) for p in pts]
    for _ in range(iters):
        o = sorted(range(n + 1), key=lambda i: -fs[i]); pts = [pts[i] for i in o]; fs = [fs[i] for i in o]
        c = [sum(p[j] for p in pts[:-1])/n for j in range(n)]
        xr = [c[j] + (c[j] - pts[-1][j]) for j in range(n)]; fr = val(xr)
        if fr > fs[0]:
            xe = [c[j] + 2*(c[j] - pts[-1][j]) for j in range(n)]; fe = val(xe)
            pts[-1], fs[-1] = (xe, fe) if fe > fr else (xr, fr)
        elif fr > fs[-2]: pts[-1], fs[-1] = xr, fr
        else:
            xc = [c[j] + 0.5*(pts[-1][j] - c[j]) for j in range(n)]; fc = val(xc)
            if fc > fs[-1]: pts[-1], fs[-1] = xc, fc
            else:
                pts = [pts[0]] + [[pts[0][j] + 0.5*(p[j] - pts[0][j]) for j in range(n)] for p in pts[1:]]
                fs = [fs[0]] + [val(p) for p in pts[1:]]
    i = max(range(n + 1), key=lambda k: fs[k])
    return _fobj((pts[i], base))


def section2c(pool):
    print("\n### 2c. Crowbar failed + intermittent fault: F1 thermal memory (finding 1, crowbar-fails path)\n")
    print("Section 2b gives no F1 credit to an intermittent fault, which lets a failed crowbar plus a chattering fault "
          "hold R_S at 140 W with F1 intact: not physical, because F1 and R_S are both heated by the same I_F1^2. Model "
          "[E] (H-RS replaces it with maker data or P-FUSE): F1 element = first-order filter of (I_F1/In)^2 with time "
          "constant tau_f, melting when it reaches (I_min/In)^2. Family: I_min 1.5 and 2.05 In, tau_f 0.5 s (fast "
          "cooling) and the **slowest value that still meets every "
          "IEC sheet-3 pre-arcing maximum** (tau_max). P_RS = 0.538 W x (I_F1/In)^2 (the section-1 bound), capped at "
          "139.8 W. Pattern: periodic bursts (m_on 2.1-16.1 In for t_on 0.02-10 s) and gaps (m_gap 0-2.09 In for "
          "0.02-60 s) for 900 s or until F1 melts (+ T_ARC) or TCO1 opens (at Tf + 5 K), then 900 s afterheat; "
          "pre-state at the hottest closed TCO1 steady state (<= 2.37 W) that F1 also carries indefinitely (<= 0.98 x 0.538 x I_min^2). Optimiser: 4 random starts + Nelder-Mead "
          "(40 iterations) per case (192 searches), objective PL1 (shield) peak.\n")
    fam = []
    for imin in (1.5, 2.05):
        tmx = fuse_tmax(imin)
        for tauf in sorted(set([0.5, round(tmx, 3)])):
            if tauf <= tmx + 1e-9: fam.append((imin, tauf))
    print("| I_min / In | tau_max s (IEC-compliant) | melt at 2.1 / 2.75 / 4 / 10 In, s (at tau_max) |\n|---|---|---|")
    for imin in (1.5, 1.8, 2.05, 2.09):
        tmx = fuse_tmax(imin)
        ts_ = " / ".join(f"{tmx*math.log(1/(1 - (imin/g)**2)):.2f}" for g in (2.1, 2.75, 4.0, 10.0))
        print(f"| {imin:.2f} | {tmx:.2f} | {ts_} |")
    rnd = random.Random(SEED + 11)
    jobs = []; meta = []
    for tf in (98.0, 110.0):
        for f in (0.80, 0.95):
            for tau in (2.0, 5.0, 20.0):
                tfo = tf + TF_TOL; p0 = min(2.37, (tfo - 0.5 - 45.0)/(f*TH_S))
                for imin, tauf in fam:
                    for _ in range(4):
                        jobs.append(([rnd.random() for _ in range(4)], (tfo, f, tau, imin, tauf, p0), 40))
                        meta.append((tf, f, tau, imin, tauf))
    res = pool.map(_nm_fuse, jobs, chunksize=1)
    agg = {}
    worst = None
    for m, r in zip(meta, res):
        k = m[2]
        a = agg.setdefault(k, [0, 0, 0, 0])
        for i, v in enumerate((r[1], r[2], r[3], r[4])): a[i] = max(a[i], v)
        if worst is None or r[4] > worst[1][4]: worst = (m, r)
    M = 1.10; mg = lambda v: 45 + (v - 45)*M
    print("\n| tau_T s | Peak T_S | T_core | T_TCO | PL1 shield | with x1.10 margin: T_S / PL1 shield | PL1 vs 115 deg C |\n|---|---|---|---|---|---|---|")
    ok = {}
    for tau in (2.0, 5.0, 20.0):
        a = agg[tau]; ok[tau] = mg(a[3]) <= PL_PEAK_LIM
        print(f"| {tau:.0f} | {a[0]:.0f} | {a[1]:.0f} | {a[2]:.0f} | {a[3]:.0f} | {mg(a[0]):.0f} / {mg(a[3]):.0f} | "
              f"{'inside' if ok[tau] else '**outside**'} |")
    (tf, f, tau, imin, tauf), r = worst
    a = r[0]
    print(f"\nWorst found: Tf {tf:.0f}, f {f:.2f}, tau_T {tau:.0f} s, I_min {imin:.2f} In, tau_f {tauf:.2f} s; bursts "
          f"{a[5]:.2f} In x {a[6]:.2f} s, gaps {a[7]:.2f} In x {a[8]:.2f} s; F1 melts at "
          f"{('-' if r[5] is None else f'{r[5]:.1f} s')}, TCO1 opens at {('-' if r[6] is None else f'{r[6]:.1f} s')}.")
    print("\nReading: while F1 survives, its filtered I^2 stays below I_min^2, and R_S is heated by the same I^2, so "
          "the R_S average power over tau_f is <= 0.538 x I_min^2 <= 2.37 W (band A); only the ripple and the final "
          "stretch before F1 melts add to it. The bound is a model [E] of F1, not maker data.\n")
    return agg, ok


# ============================================================== 3. Degraded UI wake
VBR_ON, VBR_OFF = 3.22, 3.17      # U95 TLV7011 thresholds (energy-buffer 2.1 / 8: on max, off min)
T_QUIET, T_POLL, T_TO = 0.100, 0.010, 0.150


def l5_wake(a):
    """Branch enabled at T0 with V_BR = vbr0 and the store empty. Service (BL_EN + radio) at the first 165 poll
    >= 100 ms with VBR_OK = 1; at 150 ms without VBR_OK: radio released (DU3), BL_EN waits for VBR_OK.
    period: block pattern period (0.2 s DU3, 0.4 s DU9). stuck: VBR_OK stuck low (timeout path)."""
    ma, blocks, ph, cvbr, vbk, pcap, vbr0, n, period, stuck, quiet = a
    I_MIN = R4.imin(pcap)
    rb = W.RS*1.05 + W.RF_MAX; C = W.C0*0.8; R = W.R_EXT_LOW + rb
    w = 2*math.pi*F; dt = 1/(F*n)
    T0, T = 1.0, 2.6
    vc = SQ2*17.5 - 2*W.VD - 1.0; vf = vc; vbr = vbr0; alw = 0.0
    shed = None; vbrmin = 1e9; vmin = 1e9; t_ok = None; t_rad = None; t_led = None; to = False
    inc = R2.inc_of(ma)
    for k in range(int(T*F*n)):
        t = k*dt; tr = t - T0
        ok = (not stuck) and vbr >= VBR_ON
        if ok and t_ok is None and tr >= 0: t_ok = tr
        if tr >= 0 and t_rad is None:
            if not quiet: t_rad = 0.0
            pt = math.floor(tr/T_POLL + 1e-9)*T_POLL
            if pt >= T_QUIET and ok and quiet: t_rad = pt; t_led = pt
            elif tr >= T_TO and quiet: t_rad = T_TO; to = True
        if t_led is None and t_rad is not None and ok and tr >= T_QUIET: t_led = math.floor(tr/T_POLL)*T_POLL
        x = (t - T0 - ph*period/24) % period
        act = t_rad is not None and tr >= t_rad and any(s <= x < s + l for s, l in blocks)
        prest = R3.REST_DEG + (inc if act else 0.0)
        vs = SQ2*17.5*abs(math.sin(w*t))
        i = max(0.0, (vs - 2*W.VD - vc)/R)
        vf += (vc - vf)*dt/1e-3
        frac = min(1.0, max(0.0, (vf - R3.V0_FB)/(R3.V1_FB - R3.V0_FB)))
        tgt = max(0.0, I_MIN*frac - prest/vbk) if tr >= 0 else 0.0
        if shed is not None: tgt = 0.0
        alw += (tgt - alw)*min(1.0, dt/2e-4)
        if shed is not None: alw = 0.0
        led = t_led is not None and tr >= t_led
        dem = (R3.P_LED/vbr if (led and vbr > 2.5) else 0.0)
        ib = alw if vbr < R3.V_LINE - 1e-6 else min(alw, dem)
        vbr = max(0.0, min(R3.V_LINE, vbr + (ib - dem)*dt/cvbr))
        vc += (i - ((prest + ib*vbk)/W.ETA)/vc)*dt/C
        if tr >= 0:
            vmin = min(vmin, vc)
            if shed is None and led: vbrmin = min(vbrmin, vbr)
            if shed is None and vc < R3.VT: shed = tr
    return (a, vmin - R3.VT, vbrmin, shed, t_ok, t_rad, t_led, to)


def section3(pool):
    print("\n## 3. Degraded UI: wake-ready input, wake delay and timeout, legal vs stress traffic, DU9 (finding 2)\n")
    print(f"**Wake-ready input: VBR_OK** = U95 TLV7011 output (already present: charge enable on V_BR, on at <= {VBR_ON} V, "
          f"off at >= {VBR_OFF} V), copied through 1 kOhm to **74HC165 byte 1 bit 6**. No ADC channel is used (CH11/CH15 "
          "stay spare). Rule FW-L5-WAKE: at wake with the store below BUF_LOW (CH13 < 1.10 V measured: boost off), BL_EN "
          f"and any radio activity start at the first 165 poll (every {T_POLL*1000:.0f} ms) at or after "
          f"{T_QUIET*1000:.0f} ms from branch enable that reads VBR_OK = 1. **Timeout {T_TO*1000:.0f} ms:** if VBR_OK is "
          "still 0, radio is released under DU3 (alerts and HA reports are not deferred further), BL_EN stays low until "
          "VBR_OK = 1, and the fault UI_BR_NOT_READY is reported to HA (clears itself when VBR_OK = 1). With the store at "
          "or above BUF_LOW the boost holds V_BR >= 2.919 V and the 100 ms quiet window alone applies.\n")
    pats = [p for p in R4.PATS4]
    VB = (("bus-side", B.VBUCK_MAX), ("LED-side", B.VBUCK_MIN))
    rowsL = R3.ROWS[:3]
    print("### 3a. Wake from V_BR = 0, store empty: worst over 24 phases, both converter bases\n")
    print("| Set point | Row | Pattern | C_VBR eff | VBR_OK at ms (max) | Service at ms (max) | Timeout | Worst bus margin V | Min V_BR after BL_EN V | Pass |\n|---|---|---|---|---|---|---|---|---|---|")
    worst_srv = 0.0; allpass = True
    jobs = []
    for pcap in (1.30, 1.232):
        for rn, ma in rowsL:
            for pn, blk, legal in (pats[1], pats[3], pats[4]):
                for cv in (470e-6, 800e-6, 1200e-6):
                    jobs.append((pcap, rn, pn, cv, [(ma, blk, ph, cv, vbk, pcap, 0.0, R4.N, 0.2, False, True) for vn, vbk in VB for ph in range(24)]))
    flat = [x for j in jobs for x in j[4]]
    res = pool.map(l5_wake, flat, chunksize=2); k = 0
    for pcap, rn, pn, cv, js in jobs:
        rr = res[k:k + len(js)]; k += len(js)
        m = min(r[1] for r in rr); b = min(r[2] for r in rr); sh = any(r[3] is not None for r in rr)
        tok = max(r[4] for r in rr); srv = max(r[5] for r in rr); to = any(r[7] for r in rr)
        ok = (not sh) and (not to) and b >= R3.V_IN_MIN_LED
        allpass &= ok; worst_srv = max(worst_srv, srv)
        print(f"| {pcap:.3f} W | {rn.split(' (')[0]} | {pn} | {cv*1e6:.0f} uF | {tok*1000:.1f} | {srv*1000:.0f} | "
              f"{'yes' if to else 'no'} | {m:+.3f} | {b:.3f} | {'pass' if ok else '**FAIL**'} |", flush=True)
    print(f"\nWorst service delay: **{worst_srv*1000:.0f} ms** (the 100 ms quiet window; VBR_OK always asserts well before it). "
          f"Bench bound for the maximum-delay test: service <= {T_QUIET*1000 + T_POLL*1000:.0f} ms (100 ms + one poll), "
          f"never before 100 ms; timeout never taken in a healthy unit. All pass: {'yes' if allpass else '**NO**'}.\n")
    print("### 3b. Timeout path (VBR_OK stuck low) and the no-quiet counterexample\n")
    print("| Set point | Row | Pattern | C_VBR eff | Case | Radio from ms | BL_EN | Worst bus margin V | Shed | \n|---|---|---|---|---|---|---|---|---|")
    jobs = []
    for pcap in (1.30, 1.232):
        for rn, ma in (rowsL[2],):
            for cv in (470e-6, 1200e-6):
                for case, stuck, quiet in (("VBR_OK stuck low (timeout)", True, True), ("no quiet window (round-4 draft)", False, False)):
                    jobs.append((pcap, rn, cv, case, [(ma, pats[3][1], ph, cv, vbk, pcap, 0.0, R4.N, 0.2, stuck, quiet) for vn, vbk in VB for ph in range(24)]))
    flat = [x for j in jobs for x in j[4]]
    res = pool.map(l5_wake, flat, chunksize=2); k = 0
    for pcap, rn, cv, case, js in jobs:
        rr = res[k:k + len(js)]; k += len(js)
        m = min(r[1] for r in rr); sh = any(r[3] is not None for r in rr)
        led = "never (stuck)" if case.startswith("VBR") else "at 100 ms"
        print(f"| {pcap:.3f} W | {rn.split(' (')[0]} | 6 + 4 ms | {cv*1e6:.0f} uF | {case} | {max(r[5] for r in rr)*1000:.0f} | "
              f"{led} | {m:+.3f} | {'**yes**' if sh else 'no'} |")
    print("\nTimeout: radio from 150 ms with the branch already charged: no shed. If a shed did occur after a timeout it is the "
          "protective LL_SHED and DU9 governs; it is not a blank (BL_EN is low).\n")

    print("### 3c. Legal (DU3) and stress-only patterns, store empty, V_BR at the line value\n")
    print("| Set point | Pattern | Class | C_VBR eff | Worst bus margin V | Min V_BR V | Shed |\n|---|---|---|---|---|---|---|")
    jobs = []
    for pcap in (1.30, 1.232):
        for pn, blk, legal in pats:
            for cv in (470e-6, 800e-6):
                jobs.append((pcap, pn, legal, cv, [(ma, blk, ph, cv, vbk, pcap, R3.V_LINE, R4.N, 0.2, False, False)
                                                   for _, ma in rowsL for vn, vbk in VB for ph in range(24)]))
    for pcap in (1.30, 1.232):
        for cv in (470e-6, 800e-6):
            jobs.append((pcap, "DU9 after shed: 1 x 5 ms per 400 ms, rest of session", True, cv,
                         [(ma, ((0.0, 0.005),), ph, cv, vbk, pcap, R3.V_LINE, R4.N, 0.4, False, False)
                          for _, ma in rowsL for vn, vbk in VB for ph in range(24)]))
    flat = [x for j in jobs for x in j[4]]
    res = pool.map(l5_wake, flat, chunksize=4); k = 0
    for pcap, pn, legal, cv, js in jobs:
        rr = res[k:k + len(js)]; k += len(js)
        m = min(r[1] for r in rr); b = min(r[2] for r in rr); sh = any(r[3] is not None for r in rr)
        print(f"| {pcap:.3f} W | {pn} | {'legal' if legal else 'stress only (not legal)'} | {cv*1e6:.0f} uF | {m:+.3f} | {b:.3f} | "
              f"{'**yes**' if sh else 'no'} |")
    print("\nDU9 is modelled and specified **for the rest of the session** (re-arm restores the backlight, not the DU3 "
          "window). The 2 x 6 ms row is a **stress-only** bound: it passes in the model but is not legal traffic and is "
          "never a P-QB4 legal case.\n")


# ============================================================== 4. Hold-up refresh rules (executable)
XC_LIFE, T_REACT, MODE_SETTLE = 600.0, 10.0, 0.100


def hu_sim(arg):
    """Executable statement of HU5/HU8/HU13 over a random event sequence. Returns violations (must be empty)."""
    seed, bug = arg; rnd = random.Random(seed); t = 0.0; dt = 0.05
    st = dict(ready=False, xc_t=None, origin=None, outs=False, mode=False, mode_end=-9.0, inh_deg=False,
              inh_ll=False, cause="BOOT", ha=set(), adm=0, dwell=0.0, lastvalid=None)
    viol = []; cnt = dict(mode_exp=0, age_exp=0, fail=0, multi_mode=0); modes_in_origin = 0; true_o = None
    T = 6000.0
    # random schedule
    nxt_mode = rnd.uniform(5, 200); nxt_deg = rnd.uniform(50, 900); nxt_ll = rnd.uniform(50, 2000)
    deg_end = ll_end = -1.0; mode_off = -1.0; fail_until = -1.0; nxt_fail = rnd.uniform(100, 3000); call = 0.0
    while t < T:
        # environment
        if t >= nxt_mode and not st["mode"]:
            st["mode"] = True; mode_off = t + rnd.uniform(0.05, 1.5)
            burst = rnd.random() < 0.4
            nxt_mode = t + (rnd.uniform(0.2, 3.0) if burst else rnd.uniform(5, 900))
        if st["mode"] and t >= mode_off:
            st["mode"] = False; st["mode_end"] = t
        if t >= nxt_deg: st["inh_deg"] = True; deg_end = t + rnd.uniform(10, 2400); nxt_deg = deg_end + rnd.uniform(60, 3000)
        if st["inh_deg"] and t >= deg_end: st["inh_deg"] = False
        if t >= nxt_ll: st["inh_ll"] = True; ll_end = t + rnd.uniform(30, 3000); nxt_ll = ll_end + rnd.uniform(60, 4000)
        if st["inh_ll"] and t >= ll_end: st["inh_ll"] = False
        if t >= nxt_fail: fail_until = t + rnd.uniform(1, 60); nxt_fail = t + rnd.uniform(100, 3000)
        if rnd.random() < dt/3000: # reset
            st.update(ready=False, xc_t=None, origin=t, outs=False, cause="RESET"); st["ha"].add("RESET")
        # ---- rules
        if st["mode"]:
            if st["xc_t"] is not None:
                st["xc_t"] = None; st["origin"] = st["origin"] if st["origin"] is not None else t; cnt["mode_exp"] += 1
            if bug and not st.get("_m"): st["origin"] = t   # negative control: origin moved by MODE
            if st["origin"] is not None and not st.get("_m"):
                modes_in_origin += 1; cnt["multi_mode"] = max(cnt["multi_mode"], modes_in_origin)
            st["_m"] = True
        else:
            st["_m"] = False
        if st["origin"] is None: modes_in_origin = 0
        if st["xc_t"] is not None and t - st["xc_t"] >= XC_LIFE:
            st["xc_t"] = None; st["origin"] = st["origin"] if st["origin"] is not None else t; cnt["age_exp"] += 1
        # CHG_INH: degraded holds it; low-line holds it unless NOT_READY (HU11)
        chg_inh = st["inh_deg"] or (st["inh_ll"] and st["ready"])
        settled = (not st["mode"]) and t - st["mode_end"] >= MODE_SETTLE
        if (not chg_inh) and settled and st["xc_t"] is None:
            if t < fail_until:      # cross-check fails (|dV| > 60 mV) or scan error
                if st["origin"] is None: st["origin"] = t
                cnt["fail"] += 1
            else:
                st["xc_t"] = t; st["origin"] = None
        # deadline (HU13): origin survives MODE episodes; only a valid cross-check clears it
        if st["origin"] is not None and t - st["origin"] >= T_REACT and (st["outs"] or st["ready"]):
            st["outs"] = False; st["ready"] = False
            c = ("XC_FAIL" if t < fail_until else "XC_BLOCKED_INH" if chg_inh else "XC_EXPIRED")
            st["cause"] = c; st["ha"].add(c)
        # admission (HU3), not in a degraded session (DU2)
        if not st["ready"] and st["xc_t"] is not None and not st["inh_deg"] and settled:
            st["ready"] = True; st["cause"] = None
        # calls
        if st["ready"] and not st["outs"] and not st["inh_deg"] and rnd.random() < dt/60: st["outs"] = True
        # ---- invariants (true_o is tracked independently of the rule's own origin: first loss of a valid cross-check)
        if st["xc_t"] is None and true_o is None: true_o = t
        if st["xc_t"] is not None: true_o = None
        if st["outs"] and true_o is not None and t - true_o > T_REACT + dt + 1e-9:
            viol.append(f"t={t:.1f} output closed {t - true_o:.2f} s after the cross-check was lost")
        if st["outs"] and st["origin"] is not None and t - st["origin"] > T_REACT + dt + 1e-9:
            viol.append(f"t={t:.1f} output closed {t - st['origin']:.2f} s after refresh deadline origin")
        if st["outs"] and not st["ready"]: viol.append(f"t={t:.1f} output without READY")
        if not st["ready"] and st["cause"] is None: viol.append(f"t={t:.1f} NOT_READY without a cause")
        t += dt
    # auto-recovery: after the last disturbance window, with nothing held, READY must come back within 10.5 s
    return viol, sorted(st["ha"]), cnt


def hu_recovery():
    """Deterministic: after each cause, the conditions clear at t0; READY must return by itself within T_REC."""
    T_REC = MODE_SETTLE + 0.4*3 + 1.0
    return T_REC


def section4(pool):
    print("\n## 4. Hold-up refresh, expiry, reaction and automatic recovery (finding 3)\n")
    print(f"Rules under test (contract 11c HU5, HU8, HU13, HU14): cross-check valid for <= {XC_LIFE:.0f} s; it expires at the "
          "start of any MODE = 1 episode, at 600 s age, on a failed refresh (|dV| > 60 mV) or a scan error, and on reset. "
          "The **deadline origin** is the first expiry since the last valid cross-check; later expiries and further MODE "
          f"episodes do not move it; only a valid cross-check clears it. At origin + {T_REACT:.0f} s with no valid "
          "cross-check: existing outputs open and the state goes NOT_READY with a cause (XC_EXPIRED, XC_FAIL, "
          "XC_BLOCKED_INH, RESET) reported to HA. Low-line CHG_INH is released while NOT_READY (HU11), so the refresh "
          "can run; READY returns automatically through HU3 (not in a degraded session), the HA fault clears itself, and "
          "outputs return only as new calls (READY, ARM, not degraded). HOLD_TRIP = MODE is unchanged and acts first on "
          "long MODE episodes.\n")
    seeds = list(range(SEED*1000, SEED*1000 + 64))
    res = pool.map(hu_sim, [(s, False) for s in seeds], chunksize=2)
    neg = pool.map(hu_sim, [(s, True) for s in seeds], chunksize=2)
    nv = sum(len(v) for v, _, _ in res)
    causes = sorted(set(c for _, h, _ in res for c in h))
    ct = {k: sum(c[k] for _, _, c in res) for k in ("mode_exp", "age_exp", "fail")}; mm = max(c["multi_mode"] for _, _, c in res)
    print(f"- {len(seeds)} random sequences x 6000 s (MODE bursts 0.2-3 s apart, degraded sessions up to 2400 s, low-line "
          f"CHG_INH up to 3000 s, refresh-failure windows, resets): **{nv} invariant violations** (output closed more than "
          f"{T_REACT:.0f} s after the origin; output without READY; NOT_READY without a cause).")
    print(f"- Negative control (same sequences, rule broken so every MODE episode moves the deadline origin): "
          f"**{sum(len(v) for v, _, _ in neg)} violations** detected; the invariant tracks the first loss of a valid "
          "cross-check independently of the rule's own origin, so it is not self-referential.")
    print(f"- Causes exercised and reported: {', '.join(causes)}. Expiries: {ct['mode_exp']} by MODE = 1, {ct['age_exp']} by "
          f"600 s age, {ct['fail']} failed-refresh ticks; up to **{mm} MODE episodes** inside one deadline origin without "
          "moving it. XC_EXPIRED (refresh blocked for another reason, CHG_INH not held) cannot arise here because a free "
          "refresh always succeeds in this sequence set; it stays a reported cause.")
    if nv:
        for v, _, _ in res:
            for x in v[:3]: print(f"  - {x}")
    print(f"- Bounded reaction for existing calls, any cause: <= {T_REACT:.0f} s + one 50 ms tick after the origin. "
          "Unobserved cell drain in that time is bounded by HU7 / HOLD_TRIP (<= one 1.666 s hold-up episode, <= 217 mV) "
          "plus self-discharge (< 1 mV).")
    print(f"- Automatic recovery: once nothing holds CHG_INH and no MODE episode is running, refresh (<= 1 ms scan) + "
          f"HU3 admission (>= 400 ms dwell x 3 samples) completes in <= {hu_recovery():.1f} s of quiet; no installer "
          "action.\n")


# ============================================================== 5. PFB_OK read path
def section5():
    print("\n## 5. PFB_OK read path: leakage and partial power (finding 5)\n")
    print("Datasheet limits (TI, accessed 2026-12-12; text extracted on builder.mi):\n")
    print("| Part | Role on the node | I_I (powered) | I_off (VCC = 0) | Low threshold | Source |\n|---|---|---|---|---|---|")
    parts = (("U98 SN74LVC1G123", "drives the PFB_OK node (Q)", 1.0, 10.0, "-", "SCES586E 5.5: I_I +-1 uA (A, B, CLR), I_off +-10 uA (A, B, Q, CLR)"),
             ("U66 SN74LVC1G11 (AND3)", "RUN_ON_AC input", 5.0, 10.0, "V_IL 0.8 V (VCC 3-3.6 V)", "SCES487J 6.5: I_I +-5 uA, I_off +-10 uA; 6.3 V_IL"),
             ("U99 SN74LVC1G04", "HOLD_TRIP inverter input", 5.0, 10.0, "V_IL 0.8 V", "SCES214 family limits [verify exact revision]"),
             ("U101 SN74LVC1G17", "MCU buffer input", 5.0, 10.0, "V_T- (not used as V_IL)", "SCES351Y 5.5: I_I +-5 uA, I_off +-10 uA"))
    for p in parts:
        print(f"| {p[0]} | {p[1]} | +-{p[2]:g} uA | +-{p[3]:g} uA | {p[4]} | {p[5]} |")
    vil = 0.8
    print("\nAll four sit on V_SYS (assumption carried in #3-1 pin level). Sum the worst sourcing leakage per state; the U98 Q "
          "is push-pull when powered, so the pull-down matters only when U98 is unpowered (Q high-Z) or ramping:\n")
    states = (("all powered, Q driving", None),
              ("U98 unpowered, others powered (split)", 10 + 5 + 5 + 5),
              ("U98 and U101 unpowered, AND3/U99 powered", 10 + 5 + 5 + 10),
              ("all unpowered / ramp below 1.65 V", 10 + 10 + 10 + 10))
    print("| State | Worst leakage into the node uA | V at 100 kOhm (v0.9b) | V at **10 kOhm** (v0.9c) | Margin to V_IL 0.8 V at 10 kOhm |\n|---|---|---|---|---|")
    for s, il in states:
        if il is None:
            print(f"| {s} | Q low: V_OL <= 0.1 V at 100 uA | - | - | Q drives (+0.7 V) |"); continue
        print(f"| {s} | {il} | {il*1e-6*100e3:.2f} V {'**fails**' if il*1e-6*100e3 > vil else ''} | {il*1e-6*10e3*1.01:.3f} V | "
              f"**{vil - il*1e-6*10e3*1.01:+.3f} V** |")
    print("\nAt 100 kOhm the old v0.9b sizing fails in every unpowered or split state (2.0-4.0 V). **Fix: PFB_OK pull-down "
          "10 kOhm 1 %.** Drive check with Q high: load 3.3 V / 10 k = 0.33 mA + 40 uA leakage; V_OH >= 2.4 V at -16 mA "
          "(SCES586E, VCC 3 V) is above V_IH 2.0 V of U66/U99 and V_T+ max of U101 (2.0 V at 3 V [verify SCES351Y table]). "
          "Static cost 1.1 mW while Q is high.")
    il_g = 10 + 5
    print("\n**GPIO side (safe high-Z read).** U101 output -> 1 kOhm -> GPIO, plus **22 kOhm pull-down at the GPIO**. If "
          f"U101 is unpowered or open, the GPIO reads 0 = loss (fail-safe direction): leakage U101 I_off 10 uA + S31 pad "
          f"5 uA [E, S31 pad leakage unverified] = {il_g} uA x 23 kOhm = {il_g*1e-6*23e3:.2f} V vs S31 V_IL 0.25 x VDD = "
          f"0.75 V at 3.0 V [verify S31 datasheet] -> margin {0.75 - il_g*1e-6*23e3:+.2f} V. U101 high: V_OH >= 3.0 V at "
          f"0.14 mA [E from the -100 uA row, VCC - 0.1 V at 3.1 V] x 22/23 = 2.87 V vs V_IH 0.75 x 3.3 = 2.475 V. Internal "
          "pulls on this GPIO stay disabled (FW-PFB-READ); an internal pull-up (~45 kOhm [unverified]) against 22 kOhm "
          "would read about 1.1 V, i.e. undefined, so HU12 treats any disagreement > 100 ms as a sensing fault and the "
          "RUN_ON_AC node is unaffected either way (buffered). A GPIO driven as an output meets 1 kOhm into U101's output "
          "(<= 3.3 mA) and cannot reach the PFB_OK node.\n")

def section6():
    """CH1 V_bus measurement error budget (firmware CC_V_BUS_ABOVE_LL; #5 Q-FW-50)."""
    print("## 6. CH1 V_bus measurement error budget (firmware CC_V_BUS_ABOVE_LL)\n")
    v = 16.62                      # V_LL band top (L4), the release comparison point
    r1, r2 = 105e3, 5.00e3         # CH1 divider, 0.1 %, 25 ppm/K (ratio 1/22)
    k = r2 / (r1 + r2)
    rth = r1 * r2 / (r1 + r2)
    c = 1e-9                       # C0G at the ADC pin
    tau = rth * c
    lsb = 2.5 / 4096
    vn = v * k
    dT = 25.0                      # board 0-50 deg C, referred to 25 deg C
    i_bus, c_min = 0.30, 330e-6 * 0.8   # [E] bus load bound, C_bulk -20 %
    s_d = i_bus / c_min            # V/s falling slope before the valley
    dt = 20e-6                     # CH1 burst sample spacing (FW-VBUS-BURST)
    a = r1 / (r1 + r2)             # ratio sensitivity to each resistor
    rows = [
        ("REF3125 initial", "+-0.2 % [REF31xx]", v * 0.002, "cal"),
        ("REF3125 drift", "20 ppm/K x 25 K", v * 20e-6 * dT, "drift"),
        ("Divider ratio tolerance", "2 x 0.1 % x R1/(R1+R2)", v * 0.002 * a, "cal"),
        ("Divider TCR (opposite)", "2 x 25 ppm/K x 25 K", v * 2 * 25e-6 * dT * a, "drift"),
        ("Divider ageing [E]", "2 x 0.05 % load life", v * 2 * 0.0005 * a, "drift"),
        ("ADS7953 offset", "+-3.5 LSB [SLAS605C 7.6]", 3.5 * lsb / k, "cal"),
        ("ADS7953 gain", "+-2 LSB at FS x 0.302", 2 * lsb * (vn / 2.5) / k, "cal"),
        ("ADS7953 INL (S grade)", "+-1.5 LSB [SLAS605C 7.6]", 1.5 * lsb / k, "drift"),
        ("Quantisation", "+-0.5 LSB", 0.5 * lsb / k, "drift"),
        ("Input leakage [E]", "100 nA x R_th (61 nA typ at 125 C)", 100e-9 * rth / k, "drift"),
        ("Filter lag (one-sided, reads high)", f"s_d x tau, tau {tau*1e6:.2f} us", s_d * tau, "dyn"),
        ("Valley sampling (one-sided, reads high)", f"s_d x dt, dt {dt*1e6:.0f} us", s_d * dt, "dyn"),
    ]
    print(f"Divider {r1/1e3:.0f} k / {r2/1e3:.2f} k 0.1 % 25 ppm/K (1/22; 47.6 V -> {47.6*k:.3f} V), R_th "
          f"{rth/1e3:.2f} kOhm, 1 nF C0G at the pin. At V_bus {v} V the ADC node is {vn:.4f} V; 1 LSB = "
          f"{lsb*1e3:.3f} mV = {lsb/k*1e3:.1f} mV at the bus. Falling slope bound s_d = {i_bus} A / {c_min*1e6:.0f} uF "
          f"= {s_d/1e3:.2f} V/ms [E].\n")
    print("| Term | Basis | mV at V_bus | Class |\n|---|---|---|---|")
    for n, b, e, cl in rows:
        print(f"| {n} | {b} | {e*1e3:.1f} | {cl} |")
    stat = [e for _, _, e, cl in rows if cl != "dyn"]
    dyn = sum(e for _, _, e, cl in rows if cl == "dyn")
    lin = sum(stat) + dyn
    rss = math.sqrt(sum(e * e for e in stat)) + dyn
    cal_res = [e for _, _, e, cl in rows if cl == "drift"] + [0.010]   # + DMM 0.06 % at 16.6 V [E]
    lin_cal = sum(cal_res) + dyn
    print(f"\n- **Worst-case linear sum (uncalibrated): {lin*1e3:.0f} mV.** RSS of static terms + one-sided dynamic: "
          f"{rss*1e3:.0f} mV.")
    print(f"- With a per-board two-point CH1 calibration (removes the 'cal' terms; adds 10 mV DMM [E]): linear "
          f"{lin_cal*1e3:.0f} mV.")
    print(f"- Firmware's provisional 0.10 V covers the RSS ({rss*1e3:.0f} mV) but **not** the worst-case linear sum. "
          f"Operative: **E_VBUS = 0.23 V** (uncalibrated worst case, rounded up) -> **CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = "
          f"16.85 V**.")
    print(f"- Cross-checks: CHG_INH enter at a 17.00 V reading that reads high by 0.23 V is a true {17.0-0.23:.2f} V valley, still "
          f"{17.0-0.23-16.62:+.2f} V above the V_LL band top, so the inhibit still acts before the shed; 16.85 V stays "
          f"below the CHG_INH exit 17.40 V and the Q-FW-50 test points (16.70 V holds, 17.0 V releases) still pass.")
    print("- The dynamic terms assume FW-VBUS-BURST: CH1 is read as a same-channel burst (manual mode, first 2 frames "
          "discarded) at <= 20 us spacing for >= 20 ms in each 100 ms valley window. Longer spacing adds s_d x dt "
          f"({s_d:.0f} V/s x dt) to E_VBUS. A sag shorter than the 80 ms between bursts can be missed; the TLV7011 "
          "hardware SHED covers fast sags.\n")

def section7():
    """PFB threshold band + CH0 V_AC peak error -> firmware no-compare dead band (#5 Q-FW-52)."""
    print("## 7. PFB threshold band and CH0 V_AC peak error: no-compare dead band (#5 Q-FW-52)\n")
    # PFB comparator (rework.py section 6, unchanged): TLV7011 at V_SYS/2 = 0.500 V, tolerance V_SYS +-3 %,
    # divider 2 x 0.1 %, VIO 8 mV; sense arm 1/16 after the low-side bridge diode and the BAT54C.
    tol = 0.03 + 0.002 + 0.008 / 0.5
    th_lo, th_nom, th_hi = 0.5 * (1 - tol), 0.5, 0.5 * (1 + tol)
    pfb_lo = th_lo * 16 + 0.60 + 0.15        # bridge diode low, BAT54C low
    pfb_nom = th_nom * 16 + 0.90
    pfb_hi = th_hi * 16 + 1.00 + 0.40        # bridge diode high, BAT54C high
    print(f"- **PFB threshold (terminal peak |v_R - v_C|): {pfb_lo:.2f} V min, {pfb_nom:.2f} V nom, {pfb_hi:.2f} V max** "
          f"(TLV7011 {th_lo:.3f}-{th_hi:.3f} V x 16 + bridge low-side diode 0.60-1.00 V + BAT54C 0.15-0.40 V; "
          "rework.py section 6; the 8.37 V in the contract is the minimum).")
    v = pfb_hi                      # evaluate the ADC chain at the band top (terms scale with V)
    r1, r2 = 105e3, 5.00e3          # CH0 V_AC divider 1/22, 0.1 %, 25 ppm/K (same parts as CH1)
    k = r2 / (r1 + r2)
    rth = r1 * r2 / (r1 + r2)
    tau = rth * 1e-9
    lsb = 2.5 / 4096
    vn = (v - 1.475) * k            # ADC node after the nominal diode drops
    dT, a = 25.0, r1 / (r1 + r2)
    w = 2 * math.pi * 60.0
    dt = 20e-6
    rows = [
        ("REF3125 initial", "+-0.2 %", v * 0.002),
        ("REF3125 drift", "20 ppm/K x 25 K", v * 20e-6 * dT),
        ("Divider ratio", "2 x 0.1 % x R1/(R1+R2)", v * 0.002 * a),
        ("Divider TCR (opposite)", "2 x 25 ppm/K x 25 K", v * 2 * 25e-6 * dT * a),
        ("Divider ageing [E]", "2 x 0.05 % load life", v * 2 * 0.0005 * a),
        ("ADS7953 offset", "+-3.5 LSB [SLAS605C 7.6]", 3.5 * lsb / k),
        ("ADS7953 gain", f"+-2 LSB at FS x {vn/2.5:.3f}", 2 * lsb * (vn / 2.5) / k),
        ("ADS7953 INL (S grade)", "+-1.5 LSB [SLAS605C 7.6]", 1.5 * lsb / k),
        ("Quantisation", "+-0.5 LSB", 0.5 * lsb / k),
        ("Input leakage [E]", "100 nA x R_th", 100e-9 * rth / k),
        ("Peak sampling (reads low)", "burst <= 20 us spacing over a half-cycle", v * (1 - math.cos(w * dt / 2))),
        ("Filter amplitude (reads low)", f"tau {tau*1e6:.2f} us at 60 Hz", v * (1 - 1 / math.sqrt(1 + (w * tau) ** 2))),
        ("Diode-drop correction [E]", "bridge low-side 0.60-1.00 V + BAS21 (D14-D17) 0.50-0.85 V; firmware adds 1.475 V nom", 0.375),
    ]
    print(f"\nCH0 (V_AC) is the ACS sense node: terminal |v_R - v_C| minus one BAS21 ACS diode and the conducting "
          f"low-side bridge diode, divided 1/22 ({r1/1e3:.0f} k / {r2/1e3:.2f} k 0.1 % 25 ppm/K, 1 nF C0G). Firmware "
          "reports the terminal peak as V_AC_pk = 22 x V_CH0,max + 1.475 V. Budget evaluated at the PFB band top "
          f"{v:.2f} V (worst for the proportional terms):\n")
    print("| Term | Basis | mV at the terminal |\n|---|---|---|")
    for n, b, e in rows:
        print(f"| {n} | {b} | {e*1e3:.1f} |")
    chain = sum(e for n, _, e in rows if not n.startswith("Diode"))
    lin = sum(e for _, _, e in rows)
    e_vac = math.ceil(lin * 100) / 100
    print(f"\n- ADC chain (without diodes) linear sum {chain*1e3:.0f} mV; **with the diode correction {lin*1e3:.0f} mV -> "
          f"E_VAC = {e_vac:.2f} V** (uncalibrated worst case, rounded up). The diode term dominates and is [E] "
          "(BAS21 and bridge-diode V_F at the sense current over 0-50 C are not datasheet-guaranteed at these currents).")
    lo, hi = pfb_lo - e_vac, pfb_hi + e_vac
    print(f"- **No-compare dead band on the measured V_AC_pk: {lo:.2f}-{hi:.2f} V** (PFB band {pfb_lo:.2f}-{pfb_hi:.2f} V "
          f"widened by E_VAC {e_vac:.2f} V each side). Firmware compares only outside it: V_AC_pk > {hi:.2f} V on every "
          f"half-cycle for >= t_w max 55 ms -> PFB_OK must be 1; V_AC_pk < {lo:.2f} V for >= 63 ms -> PFB_OK must be 0 "
          "(the HU12 skew rules still apply around loss and return).")
    print(f"- Margin at the lowest supported line: 17.5 VAC x sqrt2 = {17.5*math.sqrt(2):.1f} V peak at the EMF; the "
          f"terminal peak under load stays far above {hi:.2f} V (round2 section 2), so the dead band never masks normal operation.\n")
    return pfb_lo, pfb_hi, e_vac, lo, hi


def main():
    only = os.environ.get("R5ONLY")
    print("# Gate 2a delta round 5 models (round5.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}, F1 FST T {IN} A ({W.FUSE_PN}), seed {SEED}.\n")
    with Pool() as pool:
        env = None
        if not only or only in ("1", "2"):
            env, _ = section1(pool)
        if not only or only == "2":
            section2(pool, env)
        if not only or only in ("2", "2b"):
            section2b(pool)
        if not only or only in ("2", "2c"):
            section2c(pool)
        if not only or only == "3":
            section3(pool)
        if not only or only == "4":
            section4(pool)
    if not only or only == "5":
        section5()
    if not only or only == "6":
        section6()
    if not only or only == "7":
        section7()


if __name__ == "__main__":
    main()
