"""Round 8 (reviewer #3 7645089388; lead instruction on round 8).

Section 1, finding 1: in-scope fired topology and a PROVEN residual-energy maximum, then the full in-scope table.
  Scope (lead #3 7644865675): one fault. With an R_S/line partial fault the crowbar is healthy. The round-5 "half"
  mode (one CROWBAR diode open) is a crowbar failure: combined with an R_S fault it is a double fault, out of scope.
  The in-scope half-wave path is a MAIN-BRIDGE diode short (downstream of TCO1/R_S) with a healthy crowbar: the
  downstream load is polarity-asymmetric, R_b+ = R_S + R_f+ on one polarity and R_b- = R_S + R_f- on the other.
  This model takes R_f+ and R_f- independently over 0 ... open, which contains the symmetric downstream faults and the
  single main-bridge diode short (shorted polarity: R_f ~ 0 plus one diode drop taken as 0; other polarity: any load).
  Residual-energy bound (analytic, every point of the space, every firing angle):
    healthy crowbar, commanded. Unlatched instant: |v_N| < V_FIRE  ->  |i_RS| = |i_F1| < a = V_FIRE,max / R_S,min.
    Latched instant: |v_N| = V0 + R_CB |i_CB| <= V0 + R_CB |i_F1|  ->  |i_RS| <= b + c |i_F1|  (b = V0/R_S,min,
    c = R_CB/R_S,min). Always |i_RS| <= |i_F1|. Hence mean(i_RS^2) <= min(I^2, a^2 + (b + c I)^2), I = I_F1,rms,
    and E_res <= R_S,max * sup_band min(I^2, a^2 + (b + c I)^2) * t_clear,max(band).
  Then every in-scope prehistory x residual row, the joint bound, and PL1 at shield ratios 0.446 / 0.379 / 0.30.
  A search over the asymmetric space is run as a CHECK of the bound (it is not the bound).
Section 2, finding 2: HU12 alignment to the first enabled poll at the off-grid 1666 ms resume (arithmetic).
"""
import math, os, random
from multiprocessing import Pool
import round6 as r6
import round7 as r7
import round4 as R4

R3, W = R4.R3, R4.W
IN = W.FUSE_IN
RS_LO, RS_HI = R4.RS_LO, R4.RS_HI
V0, R_CB = R4.V0, R3.R_CB
VF_MAX = 12.0
VMAX = 33.0
T_ARC = 0.100
GATES = ((10.0, 0.300), (4.0, 3.0), (2.75, 10.0), (2.1, 120.0))
RATIOS = (r6.PL_SHIELD, 0.379, 0.30)
TA, CT, CC = r6.TA, r6.CT, r6.CC
LINE = r7.PL_MARGIN_LINE     # 118 degC
EM = r6.EM


def t_clear(i):
    m = i / IN
    for g, t in GATES:
        if m >= g:
            return t + T_ARC
    return float("inf")


def run_asym(arg):
    """One line cycle, healthy crowbar commanded, R_b per polarity (memoryless across half-cycles)."""
    v, rth, vf, rfp, rfm, rs, n = arg
    rbp, rbm = rs + rfp, rs + rfm
    s_f = s_rs = 0.0
    lat = False; fired = False
    for k in range(n):
        th = 2 * math.pi * k / n
        if k == n // 2:
            lat = False
        e = math.sqrt(2) * v * math.sin(th); sg = 1.0 if e >= 0 else -1.0
        rb = rbp if sg > 0 else rbm
        vn = e * rb / (rth + rb)
        if not lat and abs(vn) >= vf:
            lat = True; fired = True
        if lat:
            vx = (e / rth + sg * V0 / R_CB) / (1 / rth + 1 / R_CB + 1 / rb)
            if (abs(vx) - V0) / R_CB > 0:
                vn = vx
            else:
                lat = False
        irs = vn / rb; i1 = (e - vn) / rth
        s_f += i1 * i1; s_rs += irs * irs
    i_f = math.sqrt(s_f / n); p = s_rs / n * rs
    return arg, i_f, p, fired


def bound():
    a, b, c = VF_MAX / RS_LO, V0 / RS_LO, R_CB / RS_LO
    out = []
    for nm, lo, hi, t in (("C", 2.75, 4.0, 10.0), ("D", 4.0, 10.0, 3.0)):
        best = (0.0, 0.0)
        for k in range(2001):
            i = (lo + (hi - lo) * k / 2000) * IN
            m = min(i * i, a * a + (b + c * i) ** 2)
            best = max(best, (m, i))
        p = RS_HI * best[0]
        out.append((nm, lo, hi, p, t + T_ARC, p * (t + T_ARC), RS_HI * (hi * IN) ** 2 * (t + T_ARC)))
    pE = VMAX ** 2 / RS_LO
    out.append(("E", 10.0, None, pE, 0.300 + T_ARC, pE * (0.300 + T_ARC), pE * (0.300 + T_ARC)))
    return (a, b, c), out


def search(pool):
    rnd = random.Random(8)
    n = int(os.environ.get("R8STEPS", "1200"))
    rf = [0.0, 0.01, 0.1, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 100.0, 1e9]
    pts = []
    for v in (17.5, 24.0, 33.0):
        for rth in (0.5, 2.0, 5.7, 10.9):
            for vf in (9.0, 12.0):
                for rp in rf:
                    for rm in rf:
                        for rs in (RS_LO, RS_HI):
                            pts.append((v, rth, vf, rp, rm, rs, n))
    for _ in range(int(os.environ.get("R8N", "6000"))):
        u = lambda: 10 ** rnd.uniform(-2, 3) if rnd.random() < 0.9 else (0.0 if rnd.random() < 0.5 else 1e9)
        pts.append((rnd.uniform(17.5, 33), rnd.uniform(0.5, 10.9), rnd.uniform(9, 12), u(), u(), rnd.choice((RS_LO, RS_HI)), n))
    # knife-edge seeds: one polarity fires at its peak (R_b just above R_b*), the other just below firing
    for v in (17.5, 24.0, 33.0):
        for rth in (0.5, 2.0, 5.7, 10.9):
            for vf in (9.0, 12.0):
                rbs = vf * rth / (math.sqrt(2) * v - vf)
                for d1 in (1e-4, 1e-3, 0.01, 0.1):
                    for d2 in (-1e-3, -0.01, -0.1, -0.3, 1e-3, 3.0, 1e6):
                        for rs in (RS_LO, RS_HI):
                            rp, rm = rbs * (1 + d1) - rs, rbs * (1 + d2) - rs
                            if rp >= 0 and rm >= 0:
                                pts.append((v, rth, vf, rp, rm, rs, n))
    res = pool.map(run_asym, pts, chunksize=64)
    fired = [r for r in res if r[3]]
    emax = max(fired, key=lambda r: r[2] * t_clear(r[1]))
    imin = min(fired, key=lambda r: r[1])
    return len(pts), emax, imin, fired


def fmt(a):
    v, rth, vf, rp, rm, rs, _ = a
    f = lambda x: "open" if x > 1e8 else f"{x:.3g}"
    return f"{v:.1f} VAC, R_th {rth:.2f}, V_FIRE {vf:.1f}, R_f+ {f(rp)}, R_f- {f(rm)}, R_S {rs:.2f}"


def section1(pool):
    print("## Round 8 section 1: in-scope fired topology, proven residual maximum, full in-scope table\n")
    print("**Topology.** In scope (one fault): the R_S/line fault is downstream of TCO1/R_S with the crowbar healthy. "
          "The round-5/round-7 'half-wave' rows used the round-5 'half' solver mode, which models **one crowbar diode "
          "open** (a crowbar failure); with an R_S fault that is a double fault and out of scope. The in-scope "
          "half-wave path is a **main-bridge diode short with a healthy crowbar**: the downstream load is "
          "polarity-asymmetric (R_f+ and R_f- independent, each 0 ... open). Both polarities can fire.\n")
    (a, b, c), rows = bound()
    print(f"**Analytic residual bound.** a = V_FIRE,max/R_S,min = {a:.4f} A, b = V0/R_S,min = {b:.4f} A "
          f"(V0 {V0:.2f} V), c = R_CB/R_S,min = {c:.4f}. mean(i_RS^2) <= min(I^2, a^2 + (b + c I)^2).\n")
    print("| Band (I_F1/In) | sup mean(i_RS^2) x R_S,max W | t_clear,max s | E bound J | old band bound J |")
    print("|---|---|---|---|---|")
    for nm, lo, hi, p, t, e, eold in rows:
        print(f"| {nm} {lo}-{hi if hi else ''} | {p:.2f} | {t:.2f} | **{e:.1f}** | {eold:.1f} |")
    e_c = rows[0][5]
    print(f"\nBand C cannot be excluded analytically: below a = {a:.2f} A rms an unlatched R_S can carry the whole F1 "
          "current, so the refinement gives nothing there and the band-C allowance stands. **Proven in-scope "
          f"residual maximum = {max(r[5] for r in rows):.1f} J (band C, {rows[0][3]:.2f} W x {rows[0][4]:.1f} s)**; the "
          "round-5/7 figures 49.5 J and 68.5 J were search results, not bounds, and are withdrawn as bounds.\n")
    npts, emax, imin, fired = search(pool)
    print(f"**Search check (not the bound).** {npts} points (grid over V, R_th, V_FIRE, R_f+ x R_f-, R_S; random; "
          f"knife-edge seeds). Fired: {len(fired)}. Max residual found {emax[2] * t_clear(emax[1]):.1f} J at "
          f"{emax[2]:.2f} W, I_F1 {emax[1] / IN:.2f} In ({fmt(emax[0])}). Min fired I_F1 found {imin[1] / IN:.2f} In "
          f"({fmt(imin[0])}). Points above the analytic band bound: "
          f"{sum(1 for r in fired if r[2] * t_clear(r[1]) > max(x[5] for x in rows) + 1e-6)}.\n")

    pres = r7.pre_states()
    resid = [(f"band C bound {rows[0][5]:.1f} J @ {rows[0][3]:.2f} W", rows[0][3], rows[0][5]),
             (f"band D bound {rows[1][5]:.1f} J @ {rows[1][3]:.2f} W", rows[1][3], rows[1][5]),
             (f"band E bound {rows[2][5]:.1f} J @ {rows[2][3]:.2f} W", rows[2][3], rows[2][5]),
             ("none (state alone)", None, 0.0)]
    print(f"Every in-scope row (residual x{EM} energy margin, adiabatic; T_a {TA} degC; PL1 limit 123 degC, required "
          f"<= {LINE:.0f} degC):\n")
    print("| Prehistory | Residual | T_core | T_S | T_TCO1 (f 0.95) | PL1 @0.446 | PL1 @0.379 | PL1 @0.30 |")
    print("|---|---|---|---|---|---|---|---|")
    worst = {rt: 0.0 for rt in RATIOS}
    env = dict(tc=0.0, ts=0.0, tco=0.0)
    for pk, (h, d) in pres.items():
        for rk, p, e in resid:
            rr = r7.row(h, d, p, e)
            if p is None:
                rr["tc"] = TA + h / CT + d * r6.CS / CT
            rise = rr["ts"] - TA
            pls = [TA + rt * rise for rt in RATIOS]
            for rt, pl in zip(RATIOS, pls):
                worst[rt] = max(worst[rt], pl)
            for k in env:
                env[k] = max(env[k], rr[k])
            cell = lambda pl: f"**{pl:.1f}**" if pl > LINE else f"{pl:.1f}"
            print(f"| {pk} | {rk} | {rr['tc']:.1f} | {rr['ts']:.1f} | {rr['tco']:.1f} | "
                  + " | ".join(cell(pl) for pl in pls) + " |")
    hmax = max(h for h, _ in pres.values()); dmax = max(d for _, d in pres.values())
    emx = max(e for _, _, e in resid)
    j = r7.row(hmax, dmax, 139.79, emx)
    rise = j["ts"] - TA
    pls = [TA + rt * rise for rt in RATIOS]
    for rt, pl in zip(RATIOS, pls):
        worst[rt] = max(worst[rt], pl)
    for k in env:
        env[k] = max(env[k], j[k])
    print(f"| **JOINT: max prehistory {hmax:.1f} J + max residual {emx:.1f} J x{EM} = {EM * emx:.1f} J at 139.79 W** | "
          f"(dominates every row) | {j['tc']:.1f} | {j['ts']:.1f} | {j['tco']:.1f} | "
          + " | ".join((f"**{pl:.1f}**" if pl > LINE else f"{pl:.1f}") for pl in pls) + " |")
    print(f"\nEnvelope: T_core <= {math.ceil(env['tc'])} degC, T_S <= {math.ceil(env['ts'])} degC, T_TCO1 <= "
          f"{math.ceil(env['tco'])} degC (T_m requirement). PL1 worst: "
          + ", ".join(f"ratio {rt:.3f}: {worst[rt]:.1f} degC ({'OK' if worst[rt] <= LINE else 'EXCEEDS 118 by ' + format(worst[rt] - LINE, '.1f') + ' K'})"
                      for rt in RATIOS) + ".")
    h2, d2 = pres["(b2) commanded-not-fired to TCO1 opening (X_open x1.10 + afterheat, any P(t) <= 9.24 W)"]
    budget = (CT * (LINE - TA) / r6.PL_SHIELD - h2) / EM
    rmax = (LINE - TA) / ((h2 + EM * emx) / CT)
    print(f"Residual budget at ratio 0.446 for PL1 <= 118 degC after the (b2) prehistory: {budget:.2f} J before the "
          f"x{EM} margin (needs {emx:.1f} J). Shield ratio needed for the proven joint bound: <= {rmax:.3f}.")
    r4 = 112.7                      # round6 row 4 (crowbar held off, out-of-scope bench check), PL1 at 0.446
    print(f"Lead ruling #3 7645182839: fallback C (ratio <= 0.379) is the baseline -> worst in-scope PL1 "
          f"{worst[0.379]:.1f} degC (margin {123 - worst[0.379]:.1f} K to 123 degC, {LINE - worst[0.379]:.1f} K to the 118 degC "
          f"line). Round6 row 4 (bench check, > 115 degC blocks release): {r4} degC at 0.446 -> "
          f"{TA + 0.379 * (r4 - TA) / r6.PL_SHIELD:.1f} degC at 0.379. P-RS (g) calc values at 0.379: T2 + main-bridge "
          f"diode short (b2 + band C) {TA + 0.379 * (r7.row(h2, d2, rows[0][3], rows[0][5])['ts'] - TA):.1f} degC; T2 "
          f"(b2 + band D/E) <= {TA + 0.379 * (r7.row(h2, d2, rows[1][3], rows[1][5])['ts'] - TA):.1f} degC.")
    return worst, rmax


def section2():
    print("\n## Round 8 section 2: HU12 resume alignment (arithmetic)\n")
    poll, res, dwell = 10, 1666, 100
    print(f"Resume deadline R = AC return + {res} ms (off the {poll} ms grid in general). The comparison is first "
          f"evaluated at the first poll at or after R: wait w in [0, {poll}) ms. The dwell starts at the first enabled "
          f"disagreeing poll and the fault is raised {dwell + poll} ms after it.")
    for t0 in (0.0, 0.5, 4.0, 5.9, 6.0, 9.9):
        r_abs = t0 + res
        first = math.ceil(r_abs / poll - 1e-9) * poll
        f = first + dwell + poll
        print(f"- AC return at {t0} ms (poll grid at 0, 10, ...), prequalified mismatch, AC_OK held unqualified: R = "
              f"{r_abs:.1f} ms, first enabled poll {first:.0f} ms (w {first - r_abs:.1f} ms), fault {f:.0f} ms = "
              f"{f - t0:.1f} ms after AC return (<= {res} + {poll} + {dwell + poll} = {res + poll + dwell + poll} <= 1841).")
    print(f"Rule: allowance = max(one poll for alignment, window + one poll if the expectation is not yet formed). "
          f"Deadlines unchanged: never re-qualifies <= {res} + max({poll}, 65) + {dwell + poll} = 1841 ms; "
          "re-qualifies at t_q <= t_q + 175 ms; loss <= t_ref + 183 ms. Zero allowance is withdrawn.")


if __name__ == "__main__":
    with Pool() as pool:
        section1(pool)
    section2()
