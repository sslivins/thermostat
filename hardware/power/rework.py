"""Gate 2a combined-review rework (#3 7637895859, #6 7637921155; lead routing #3 7637938767).
Stdlib only. Calculations, not measurements. Same capacitor-input bridge model as envelope.py,
extended with a time-varying rail load, true-RMS VA at the R/C terminals in sliding 200 ms
windows, the PFB backup-detector burden, the new F1 fuse resistance and the PTC removed.

Run: python rework.py [steps_per_cycle]   (default 400; 60 Hz only, ruling #3 7636665849 (5))
Sections:
 1  VA, 200 ms sliding true-RMS at the terminals, scenarios A-G (#6-1, #6-2)
 2  TX airtime limit and set-point sensitivity
 3  Q-B4 throttle/foldback equilibrium at 17.5 VAC, buffer depleted (#6-4)
 4  P1(g) and LOWPK at 17.5 VAC with the new series path; 4b abrupt sag with the shed
 5  Fault currents: F1 / R_S / bridge coordination (#3-2)
 6  PFB backup AC-loss detector: timing, burden, residual/ghost bound (#3-1)
 7  BQ25173 empty-store thermal (#6-6)
 8  Hold-up sensitivity: BT1 C / ESR / Q_CELL frontier (#3-3)
 9  Design point A energy at end of life with tolerances (#6-6)
"""
import math, itertools, sys
from multiprocessing import Pool
import buffer as B
from envelope import TX_mA

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
F = 60
SQ2 = math.sqrt(2)
VD = 0.8
ETA = 0.80
C0 = 330e-6
RS = 8.2

# ---------------- series path (v0.7) ----------------
# PTC1 leaves the series path (no credit, lead #3 7637938767); the external source allowance stays 4.0 ohm
# at 17.5 VAC (Gate 1: 5.0 ohm corner = 4.0 ohm wiring/transformer + PTC 1.0 ohm). F1 = Schurter FST 5x20
# 0.315 A T: voltage drop at 1.0 In max 1100 mV, typ 170 mV (datasheet 16.11.2026) -> R_F <= 3.49 ohm, typ 0.54 ohm.
R_EXT_LOW = 4.0
# F1 rating selectable: FUSE=0.25 or 0.315 (env). Schurter FST table: (drop max V, drop typ V at In, melting I2t typ, order code)
import os
FST = {0.25: (1.300, 0.210, 0.238, "0034.3111"), 0.315: (1.100, 0.170, 0.544, "0034.3112")}
FUSE_IN = float(os.environ.get("FUSE", "0.25"))
RF_MAX = FST[FUSE_IN][0]/FUSE_IN
RF_TYP = FST[FUSE_IN][1]/FUSE_IN
FUSE_I2T = FST[FUSE_IN][2]
FUSE_PN = FST[FUSE_IN][3]
RFT = f"typ {RF_TYP:.2f}"; RFB = f"bound {RF_MAX:.2f}"
# PFB divider per arm: 2 x 15.0 k + 2.00 k bottom (ratio 1/16), diode-OR (BAT54C), so one arm conducts per half-cycle
R_PFB = 32.0e3
V_PFB_D = 0.3

# supplies for VA: (EMF V rms, external source ohm). 17.5 VAC worst VA uses the lowest board R (fuse 0).
SUP = [(17.5, R_EXT_LOW), (20.0, 0.5), (24.0, 0.5), (26.4, 0.5), (30.0, 0.5), (33.0, 0.5)]
CORN = list(itertools.product((0.8, 1.2), (0.95, 1.05)))

# ---------------- loads (rail W, buck output) ----------------
P_CAP = float(os.environ.get("PCAP", "1.232"))  # 3.0 VA set point max after the 5 % TX reserve (buffer.out section 2/3)
TXB = TX_mA(0.377)                          # 21 dBm burst, rail W, + 10 % allowance (envelope.py)
RX = 0.394                                  # continuous RX, rail W (holdup_e2.py)
TXAVG = B.L["TXAVG"][0]
REST_DARK, REST_AWAKE, REST_MAX = B.REST_DARK, B.REST_AWAKE, B.REST_MAX
HOLDCHG = B.L["HOLDCHG"][0]
I_OS_MAX = B.ios(76.8*0.99)[2]/1000         # TPS2553 backstop, RILIM 76.8 k -1 %
P_OS = I_OS_MAX*B.VBUCK_MAX
BOOT_BASE = (B.L["CPU"][0] + B.L["SENS"][0] + B.L["TPSI"][0] + B.L["LOGIC"][0] + B.L["PANEL"][0] + B.L["RGB"][0] + RX)


def sim(vrms, rext, rb, C, load, T, n=N, vc0=None, outage=None, pfb=True, t_meas=1.0, win=0.2):
    """Time-domain bridge. load(t) -> rail W. rb = board series R (R_S + fuse). Returns dict with the max
    sliding-window terminal VA (V_t,rms x I_rms over the same window, both at the R/C terminals), the
    EMF-based VA (conservative), min bus, and the min half-cycle terminal peak after t_meas."""
    w = 2*math.pi*F; dt = 1/(F*n); R = rext + rb
    vc = (SQ2*vrms - 2*VD - 1.0) if vc0 is None else vc0
    K = int(T*F*n); W = int(round(win*F*n)); k0 = int(t_meas*F*n)
    ci = [0.0]*(K+1); cv = [0.0]*(K+1)
    vmin = 1e9; hp = 0.0; hpmin = 1e9; last = 1; ipk = 0.0
    for k in range(K):
        t = k*dt
        vs = SQ2*vrms*math.sin(w*t)
        if outage and outage[0] <= t < outage[1]:
            vs = 0.0
        i = (abs(vs) - 2*VD - vc)/R
        if i < 0: i = 0.0
        vt = abs(vs) - i*rext
        ip = (vt - V_PFB_D)/R_PFB if (pfb and vt > V_PFB_D) else 0.0
        it = i + ip
        pw = load(t, vc)
        il = (pw/ETA)/vc if vc > 5.0 else 0.0
        vc += (i - il)*dt/C
        ci[k+1] = ci[k] + it*it
        cv[k+1] = cv[k] + vt*vt
        if k >= k0:
            vmin = min(vmin, vc); ipk = max(ipk, it)
        sg = 1 if vs >= 0 else -1
        if sg != last:
            if k >= k0 and hp > 0: hpmin = min(hpmin, hp)
            hp = 0.0; last = sg
        hp = max(hp, vt)
    va = 0.0; vae = 0.0
    for k in range(k0, K - W + 1):
        irms = math.sqrt((ci[k+W] - ci[k])/W); vtr = math.sqrt((cv[k+W] - cv[k])/W)
        if irms*vtr > va: va = irms*vtr
        if irms*vrms > vae: vae = irms*vrms
    return dict(va=va, va_emf=vae, vmin=vmin, vtpk=hpmin, ipk=ipk)


# ---------------- 1. scenarios ----------------
def bursts(base, peak, period, blen, off, extra=()):
    def f(t, vc):
        x = (t - off) % period
        p = peak if 0 <= x < blen else base
        for (t0, t1, add) in extra:
            if t0 <= t < t1: p += add
        return p
    return f

def scen(name, pcap):
    """Returns (base rail W, burst rail W, period s, burst length s, extra pulses, outage)."""
    cap = lambda r: max(pcap, r)
    rb = REST_MAX - TXAVG + TXB              # awake + hold-up recharge + 21 dBm TX
    if name == "A":   return cap(REST_MAX), cap(REST_MAX), 0.2, 0.0, (), None
    if name == "B10": return cap(REST_MAX - TXAVG), cap(rb), 0.2, 0.010, (), None
    if name == "B1":  return cap(REST_MAX - TXAVG), cap(rb), 0.02, 0.001, (), None
    if name == "BRX": return cap(REST_MAX - TXAVG + RX), cap(rb), 0.2, 0.010, (), None
    if name == "D":   return cap(REST_MAX - TXAVG), cap(rb), 0.2, 0.010, ((1.5, 1.503, P_OS),), None
    if name == "E":   return BOOT_BASE, BOOT_BASE - RX + TXB, 0.2, 0.010, (), None
    if name == "E2":  return BOOT_BASE + HOLDCHG, BOOT_BASE + HOLDCHG - RX + TXB, 0.2, 0.010, (), None
    if name == "G":   return REST_MAX - TXAVG + RX + P_OS, rb + P_OS, 0.2, 0.010, (), None   # CR-3 r3: + continuous RX
    raise KeyError(name)

def job(a):
    name, pcap, v, s, cm, rm, ph, blen_over = a
    base, peak, per, blen, extra, _ = scen(name, pcap)
    if blen_over is not None: blen = blen_over
    off = 1.0 + ph/(4*F)
    r = sim(v, s, RS*rm, C0*cm, bursts(base, peak, per, blen, off, extra), T=2.6)
    return (name, pcap, v, s, cm, rm, ph, blen, r['va'], r['va_emf'], r['vmin'])

def ret_job(a):
    pcap, v, s, cm, rm, tout = a
    t0 = 1.5
    def ld(t, vc):
        if t < t0: return max(pcap, REST_MAX)
        if t < t0 + 0.022: return max(pcap, REST_MAX)       # AC_FAIL within 22 ms (LOWPK)
        return REST_MAX                                     # branch off (RUN_ON_AC) until firmware re-enables
    r = sim(v, s, RS*rm, C0*cm, ld, T=t0 + tout + 1.2, outage=(t0, t0 + tout), t_meas=t0 - 0.1)
    r2 = sim(v, s, RS*rm, C0*cm, ld, T=t0 + tout + 1.2, outage=(t0, t0 + tout), t_meas=t0 + tout + 1.0 - 0.2)
    return (pcap, v, s, cm, rm, tout, r['va'], r2['va'])


def worst(rows, key=lambda r: (r[0], r[1])):
    out = {}
    for r in rows:
        k = key(r)
        if k not in out or r[8] > out[k][8]: out[k] = r
    return out


def section1(pool):
    print("## 1. VA at the R/C terminals, true RMS, sliding 200 ms windows from 1 s (#6-1, #6-2)\n")
    print(f"Model: bridge as envelope.py, {N} steps/cycle, 60 Hz, C_bulk 330 uF x 0.8/1.2, R_S 8.2 ohm x 0.95/1.05, "
          f"eta {ETA}. Terminal current = bridge + PFB divider (2 x 15 k + 2 k per arm). F1 resistance taken as 0 here "
          "(lowest series R gives the highest VA). 20-33 VAC: 0.5 ohm source; 17.5 VAC: 4.0 ohm external "
          "(PTC1 removed). VA = V_t,rms x I_rms over the same 200 ms window, maximised over every window start "
          "(one step resolution) from 1 s to the end. Burst phase swept over 4 points of the line cycle. "
          "The EMF-based figure (V_EMF x I_rms) is given as the conservative column.\n")
    print(f"Rail terms: cap set point max {P_CAP:.3f} W; REST_MAX {REST_MAX:.3f} W; 21 dBm burst rail {TXB:.3f} W "
          f"(replaces TXAVG {TXAVG:.3f} W); continuous RX {RX:.3f} W; TPS2553 I_OS max {I_OS_MAX*1000:.0f} mA "
          f"-> {P_OS:.3f} W; boot base (branch off by SHED, CHG_INH asserted, panel logic on, RX on) {BOOT_BASE:.3f} W.\n")
    names = [("A", "Cap, steady, branch demanding, REST_MAX (hold-up recharge on)"),
             ("B10", "A + one 10 ms TX burst per 200 ms (5 %), recharge on"),
             ("B1", "A + 1 ms TX every 20 ms (5 %, fragmented)"),
             ("BRX", "B10 with continuous RX between bursts"),
             ("D", "B10 + TPS2553 enable inrush (I_OS max for 3 ms) coincident with a burst"),
             ("E", "Boot/prejoin: branch off, CHG_INH, RX on, 10 ms TX per 200 ms"),
             ("E2", "E with the hold-up recharge released (cell below ready)"),
             ("G", "Single fault: Q90 short / loop open, branch at I_OS max, + B10 bursts")]
    jobs = [(nm, P_CAP, v, s, cm, rm, ph, None) for nm, _ in names for (v, s) in SUP for cm, rm in CORN for ph in range(4)]
    rows = pool.map(job, jobs, chunksize=4)
    print("| Scenario | " + " | ".join(f"{v} VAC" for v, _ in SUP) + " | Worst terminal VA | Worst EMF VA | Limit (contract) | Margin | Pass? |")
    print("|---" * (len(SUP) + 6) + "|")
    res = {}
    for nm, lab in names:
        per = {}
        for r in rows:
            if r[0] != nm: continue
            per[r[2]] = max(per.get(r[2], 0), r[8])
        wt = max(r[8] for r in rows if r[0] == nm); we = max(r[9] for r in rows if r[0] == nm)
        lim = 5.1 if nm == "G" else 3.25   # contract limits (normal 3.25 VA, single fault 5.1 VA); 3.0 is the design set point (section 2)
        res[nm] = wt
        print(f"| {nm}: {lab} | " + " | ".join(f"{per[v]:.3f}" for v, _ in SUP) + f" | **{wt:.3f}** | {we:.3f} | {lim} | {(lim - wt) * 1e3:+.0f} mVA | {'yes' if wt <= lim else '**NO**'} |", flush=True)
    vmin175 = min(r[10] for r in rows if r[2] == 17.5 and r[0] in ("B10", "BRX"))
    print(f"\nLowest bus in B10/BRX at 17.5 VAC (4.0 ohm, fuse 0): {vmin175:.2f} V (P1(g) uses the fuse at its bound, section 4).\n")
    print("**Scenario G is superseded (H-VA-FAULT plan rev 9 onwards).** G is the pre-CR-3 single fault with the display "
          "branch held at I_OS max indefinitely (no over-current trip). Since rev 9 the branch has the hardware averaged trip "
          "(U118 / U119 / U124) with a guaranteed minimum off-time (U152), so the 5.1 VA single-fault limit is shown by the "
          "trip / retry duty-cycle analysis (va_rev10.py section B, va_rev11.py / va_rev11a.py), not by this row. The "
          "**NO** above is the untripped reference, kept for traceability; it is not a contract result.\n")

    print("### 1b. AC return after a dropout (bulk recharge; branch off until firmware re-enables)\n")
    print("Steady at the cap, source to 0 V for t_out, load REST_MAX after AC_FAIL. Window VA is the maximum over windows "
          "starting from 0.1 s before the dropout (includes the recharge), and separately from 1 s after the return.\n")
    print("| t_out | " + " | ".join(f"{v} VAC" for v, _ in SUP) + " | Worst incl. recharge | Worst from 1 s after return |")
    print("|---" * (len(SUP) + 3) + "|")
    rj = [(P_CAP, v, s, cm, rm, to) for to in (0.02, 0.05, 0.1, 0.3) for (v, s) in SUP for cm, rm in CORN]
    rr = pool.map(ret_job, rj, chunksize=2)
    for to in (0.02, 0.05, 0.1, 0.3):
        per = {}
        for r in rr:
            if r[5] != to: continue
            per[r[1]] = max(per.get(r[1], 0), r[6])
        w1 = max(r[6] for r in rr if r[5] == to); w2 = max(r[7] for r in rr if r[5] == to)
        print(f"| {to*1000:.0f} ms | " + " | ".join(f"{per[v]:.2f}" for v, _ in SUP) + f" | **{w1:.2f}** | {w2:.3f} |", flush=True)
    return res


def section2(pool, res):
    print("\n## 2. TX airtime limit and set-point sensitivity\n")
    print("Largest contiguous TX burst per 200 ms window (any placement) that keeps the worst terminal VA <= 3.0, "
          "at the worst corners (33 and 30 VAC, all C/R_S corners, 4 phases). Bisection on burst length.\n")
    def worst_len(nm, pcap, blen):
        jobs = [(nm, pcap, v, s, cm, rm, ph, blen) for (v, s) in SUP[-2:] for cm, rm in CORN for ph in range(4)]
        return max(r[8] for r in pool.map(job, jobs, chunksize=2))
    print("| State | Set point W | Burst ms per 200 ms for 3.0 VA | Airtime % | VA at 10 ms (5 %) |\n|---|---|---|---|---|")
    out = {}
    for nm, lab in (("B10", "awake + recharge"), ("BRX", "awake + recharge + continuous RX"), ("E", "boot/prejoin"), ("E2", "boot + recharge")):
        lo, hi = 0.0, 0.03
        if worst_len(nm, P_CAP, hi) <= 3.0: lo = hi
        else:
            for _ in range(9):
                m = (lo + hi)/2
                if worst_len(nm, P_CAP, m) <= 3.0: lo = m
                else: hi = m
        out[nm] = lo
        print(f"| {lab} | {P_CAP:.3f} | {lo*1000:.2f} | {lo/0.2*100:.2f} | {res.get(nm, float('nan')):.3f} |", flush=True)
    for bl in (0.004, 0.005):
        print(f"\n- D (TPS2553 enable inrush coincident with a burst) at {bl*1000:.0f} ms per 200 ms ({bl/0.2*100:.1f} % airtime): "
              f"**{worst_len('D', P_CAP, bl):.3f} VA**; E2 at the same airtime: {worst_len('E2', P_CAP, bl):.3f} VA.", flush=True)
    print("\nRaised set points (option for design point A, section 9), 5 % airtime, worst of all corners:\n")
    print("| Set point W | A | B10 | BRX | D | E2 |\n|---|---|---|---|---|---|")
    for ps in (1.232, 1.26, 1.28, 1.30):
        print(f"| {ps:.3f} | " + " | ".join(f"{worst_len(nm, ps, None):.3f}" for nm in ('A', 'B10', 'BRX', 'D', 'E2')) + " |", flush=True)
    print("\nSet point that keeps B10 (5 % airtime, recharge on) at <= 3.0 VA. BRX is not set-point limited: with "
          f"continuous RX the unthrottled load REST_MAX - TXAVG + RX = {REST_MAX - TXAVG + RX:.3f} W already sits at the cap, "
          "so lowering the set point below it does not lower BRX:\n")
    lo, hi = 0.9, P_CAP
    for _ in range(10):
        m = (lo + hi)/2
        if worst_len("B10", m, 0.010) <= 3.0: lo = m
        else: hi = m
    brx = worst_len("BRX", 0.9, 0.010)
    print(f"- BRX at any set point <= {REST_MAX - TXAVG + RX:.3f} W: **{brx:.3f} VA** (floor set by REST + RX + bursts).")
    imax = lo/B.VBUCK_MAX
    e = B.throttle(lo)[3]
    imin = imax/(1 + e)*(1 - e)
    print(f"- **P_set max = {lo:.3f} W** (I_CAP max {imax:.4f} A, min {imin:.4f} A, guaranteed line {imin*B.VBUCK_MIN:.3f} W "
          f"vs REST_MAX {REST_MAX:.3f} W, margin {imin*B.VBUCK_MIN-REST_MAX:+.3f} W).", flush=True)
    return out, lo


# ---------------- 3. Q-B4 ----------------
def steady(vrms, rext, rb, C, Pw, n=N, cyc=30):
    w = 2*math.pi*F; dt = 1/(F*n); R = rext + rb
    vc = SQ2*vrms - 2*VD - 1.0; vmin = 1e9; s = 0.0; c = 0
    for k in range(cyc*n):
        vs = SQ2*vrms*math.sin(w*k*dt)
        i = max(0.0, (abs(vs) - 2*VD - vc)/R)
        il = (Pw/ETA)/vc if vc > 5.0 else 0.0
        vc += (i - il)*dt/C
        if k >= (cyc - 8)*n: vmin = min(vmin, vc); s += vc; c += 1
    return vmin, s/c

def qb4_eq(rb, vll_nom, rest, pcap=P_CAP):
    """Fixed point of the foldback ramp on the bus valley: I_lim(valley) x VBUCK = rail.
    Ramp zero at V_FB0 = 1.02 x V_LL_top x (1 + 0.3 %), full at 1.08/1.02 x V_FB0; I_CAP at its minimum."""
    err = B.VLL_ERR
    vll_hi = vll_nom*(1 + err)
    v0 = vll_hi*B.FB0_K*(1 + B.FB_REL); v1 = v0*B.FB1_K/B.FB0_K
    imax = pcap/B.VBUCK_MAX; e = B.throttle(pcap)[3]; imin = imax/(1 + e)*(1 - e)
    def g(P):
        vv, _ = steady(17.5, R_EXT_LOW, rb, C0*0.8, P)
        frac = min(1.0, max(0.0, (vv - v0)/(v1 - v0)))
        return imin*frac*B.VBUCK_MIN - P, vv
    lo, hi = rest, 2.0
    glo, vlo = g(lo)
    if glo < 0:
        return None, vlo, v0
    for _ in range(16):
        m = (lo + hi)/2
        gm, vm = g(m)
        if gm >= 0: lo, vlo = m, vm
        else: hi = m
    return lo, vlo, v0

def led_cd(mA): return mA*80.0/21.0      # ux-wake-buffer: 21 mA ~ 80 cd/m2 through the cover [E, linear]

def section3():
    print("\n## 3. Q-B4: throttle equilibrium at 17.5 VAC, store depleted (#6-4)\n")
    print("Fixed point solved, not the zero-current threshold: rail P such that I_CAP_min x ramp(valley(P)) x VBUCK_min = P, "
          "ramp zero at V_FB0 = 1.02 x V_LL top x 1.003, full at 1.08 x V_LL top x 1.003, valley from the 60 Hz bridge model "
          "(C -20 %, R_S +5 %). Branch W = P - REST; LED input at V_BR 3.30 V; LED mA = branch W x 0.83 / 6.8 V (Vf max). "
          "cd/m2 = mA x 80/21 [E: linear from the UX 21 mA ~ 80 cd/m2 point]. UX floor for this case: 45 cd/m2 (~11.8 mA). "
          "Store empty: boost off (BUF_LOW), charger gated off (U95), LED fed from the line only.\n")
    print("TX bursts are not averaged: during a 21 dBm burst REST rises by "
          f"{TXB-TXAVG:.3f} W, which exceeds any branch allowance, so the branch is starved for the burst (section 3b).\n")
    rests = [("awake, recharge inhibited", REST_AWAKE - TXAVG),
             ("awake + hold-up recharge", REST_MAX - TXAVG)]
    rbs = [("F1 " + RFT + " ohm", RS*1.05 + RF_TYP), ("F1 " + RFB + " ohm", RS*1.05 + RF_MAX)]
    print("| V_LL nom | Series path | REST state | V_FB0 V | Eq. rail W | Valley V | Branch W | LED mA | cd/m2 [E] | >= 45? | Valley - P1(g) 14.31 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    res = {}
    for vll in (18.0, 17.0, 16.5, 16.0):
        for rbn, rb in rbs:
            for rn, rest in rests:
                p, vv, v0 = qb4_eq(rb, vll, rest)
                if p is None:
                    print(f"| {vll:.1f} | {rbn} | {rn} | {v0:.2f} | REST alone puts the valley below V_FB0 ({vv:.2f} V) | | 0 | 0 | 0 | NO | {vv-14.31:+.2f} |", flush=True)
                    res[(vll, rbn, rn)] = 0.0
                    continue
                br = p - rest
                ma = max(0.0, br/B.VBUCK_MAX*3.30)*0.83/6.8*1000
                cd = led_cd(ma)
                res[(vll, rbn, rn)] = cd
                print(f"| {vll:.1f} | {rbn} | {rn} | {v0:.2f} | {p:.3f} | {vv:.2f} | {br:.3f} | {ma:.1f} | {cd:.0f} | {'yes' if cd >= 45 else '**NO**'} | {vv-14.31:+.2f} |", flush=True)
    return res

def section3b():
    print("\n### 3b. TX burst while depleted (17.5 VAC, F1 bound): bus valley and LED starvation\n")
    print("Equilibrium rail held, a 10 ms 21 dBm burst every 200 ms (REST + burst > I_CAP, branch starved for the burst). "
          "Lowest bus during the burst vs the V_LL falling band bottom and P1(g).\n")
    print("| V_LL nom | Base rail W | Bus min V | V_LL falling bottom | Shed during burst? | Bus min - 14.31 |\n|---|---|---|---|---|---|")
    rb = RS*1.05 + RF_MAX
    for vll in (18.0, 17.0, 16.5, 16.0):
        p, vv, v0 = qb4_eq(rb, vll, REST_MAX - TXAVG)
        if p is None: p = REST_MAX - TXAVG
        peak = REST_MAX - TXAVG + TXB
        r = sim(17.5, R_EXT_LOW, rb, C0*0.8, bursts(p, peak, 0.2, 0.010, 1.0), T=2.0)
        lo = vll*(1 - B.VLL_ERR - B.VLL_HYS)
        print(f"| {vll:.1f} | {p:.3f} | {r['vmin']:.2f} | {lo:.2f} | {'yes' if r['vmin'] < vll*(1 + B.VLL_ERR) else 'no'} | {r['vmin']-14.31:+.2f} |", flush=True)


# ---------------- 4. P1(g), LOWPK ----------------
def section4():
    print("\n## 4. P1(g) and LOWPK at 17.5 VAC with the v0.7 series path\n")
    print("P1(g) restated (lead #3 7634817587): bus valley >= PF max 13.91 + 0.4 = **14.31 V** in every legal state. "
          "LOWPK (Q-E23 band max 14.94 V rms-equivalent) is sensed at the terminals, ahead of F1, so only the 4.0 ohm "
          "external source drops the terminal peak. States at the cap, with 5 % TX bursts and recharge, C -20 %, R_S +5 %.\n")
    print("| State | F1 R | Bus min V | Margin to 14.31 | Lowest terminal peak (rms-eq) | Margin to LOWPK max 14.94 |\n|---|---|---|---|---|---|")
    st = [("cap, steady", lambda t, vc: P_CAP),
          ("cap + 5 % TX (B10)", bursts(P_CAP, REST_MAX - TXAVG + TXB, 0.2, 0.010, 1.0)),
          ("single fault + bursts (G) [not a legal state: informational; PF/PFB trip to hold-up]", bursts(REST_MAX - TXAVG + RX + P_OS, REST_MAX - TXAVG + TXB + P_OS, 0.2, 0.010, 1.0))]
    for nm, ld in st:
        for rfn, rf in ((RFT, RF_TYP), (RFB, RF_MAX)):
            r = sim(17.5, R_EXT_LOW, RS*1.05 + rf, C0*0.8, ld, T=2.0)
            print(f"| {nm} | {rfn} | {r['vmin']:.2f} | {r['vmin']-14.31:+.2f} | {r['vtpk']/SQ2:.2f} | {r['vtpk']/SQ2-14.94:+.2f} |", flush=True)


# ---------------- 4b. abrupt sag with the shed ----------------
def sag_job(a):
    vll_bot, cm, rm, ph, boff, rf = a
    """24 VAC behind 0.5 ohm, steady at the cap, then (at a phase) 17.5 VAC EMF behind 4.0 ohm. The shed comparator
    acts on the instantaneous bus at the V_LL band bottom (no foldback credit); after the shed the load is REST_MAX with
    a 21 dBm burst at 5 % (10 ms per 200 ms) at offset boff after the sag. Returns the bus minimum after the sag."""
    w = 2*math.pi*F; dt = 1/(F*N); C = C0*cm; rb = RS*rm + rf
    vc = SQ2*24 - 2*VD - 1.0
    ts = 1.0 + ph/(12*F); T = ts + 1.0
    shed = False; vmin = 1e9
    for k in range(int(T*F*N)):
        t = k*dt
        if t < ts: vs = SQ2*24*math.sin(w*t); rext = 0.5
        else: vs = SQ2*17.5*math.sin(w*t); rext = R_EXT_LOW
        i = max(0.0, (abs(vs) - 2*VD - vc)/(rext + rb))
        if vc < vll_bot: shed = True
        x = (t - ts - boff) % 0.2
        burst = t >= ts and 0 <= x < 0.010
        base = (REST_MAX - TXAVG) if shed else max(P_CAP, REST_MAX - TXAVG)
        pw = base + (TXB if burst else 0.0) if shed else max(P_CAP, (REST_MAX - TXAVG + TXB) if burst else base)
        vc += (i - (pw/ETA)/vc)*dt/C
        if t >= ts: vmin = min(vmin, vc)
    return (vll_bot, cm, rm, rf, vmin)


def section4b(pool):
    print("\n### 4b. Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (4.0 ohm) with the shed at the V_LL band bottom\n")
    print("Load before the sag: the cap (branch demanding). Shed on the instantaneous bus at the band bottom (no foldback "
          "credit); after the shed REST_MAX with a 21 dBm burst at 5 % placed anywhere (5 offsets). 12 sag phases, "
          "C -20 %/+20 %, R_S +/-5 %, F1 typ and bound. Pass = bus min >= 14.31 V (P1(g)).\n")
    print("| V_LL nom | Band bottom V | F1 R | Bus min V | Margin to 14.31 |\n|---|---|---|---|---|")
    out = {}
    for vll, bot in ((18.0, 17.82), (17.0, 16.83), (16.5, 16.33)):
        for rfn, rf in ((RFT, RF_TYP), (RFB, RF_MAX)):
            jobs = [(bot, cm, rm, ph, bo, rf) for cm, rm in CORN for ph in range(12) for bo in (0.0, 0.003, 0.02, 0.05, 0.1)]
            vm = min(r[4] for r in pool.map(sag_job, jobs, chunksize=4))
            out[(vll, rfn)] = vm
            print(f"| {vll:.1f} | {bot:.2f} | {rfn} | {vm:.2f} | {vm-14.31:+.2f} |", flush=True)
    return out


# ---------------- 5. fault currents ----------------
def fault_rms(vrms, rtot, half=False, n=2000):
    s = 0.0; a = 0.0
    for k in range(n):
        th = 2*math.pi*k/n
        v = SQ2*vrms*math.sin(th)
        if half and v < 0:
            i = 0.0          # the healthy half-cycle charges the (already full) bulk: ~0 extra current
        else:
            i = max(0.0, (abs(v) - (VD if half else 2*VD))/rtot)
        s += i*i; a += i
    return math.sqrt(s/n), a/n

def fst_gate(i):
    m = i/FUSE_IN
    if m >= 10: return m, "<= 0.300 s (10 In)"
    if m >= 4: return m, "<= 3 s (4 In)"
    if m >= 2.75: return m, "<= 10 s (2.75 In)"
    if m >= 2.1: return m, "<= 120 s (2.1 In)"
    if m >= 1.5: return m, "undefined (1.5-2.1 In)"
    return m, "may not open (< 1.5 In)"

def section5():
    print("\n## 5. Fault currents and protection coordination (#3-2)\n")
    print(f"F1 = Schurter FST 5x20 T {FUSE_IN} A, {FUSE_PN}.PT, R <= {RF_MAX:.2f} ohm (drop at In), typ {RF_TYP:.2f} ohm (IEC 60127-2 sheet 3 gates, datasheet 16.11.2026): 1.5 In >= 60 min, "
          f"2.1 In <= 120 s, 2.75 In 0.6-10 s, 4 In 0.15-3 s, 10 In 20-300 ms; melting I^2t {FUSE_I2T} A^2s typ at 10 In. "
          "R_S = Vishay AC05-CS 8.2 ohm (doc 28909 Rev 05-Dec-2024; P40 5 W (AC03-CS 3 W), 8.1 short-time overload 10 x P40 for 5 s = "
          "50 W / 250 J (AC03-CS 30 W / 150 J) with dR <= 2 % + 0.1 ohm; UL 1412 fusing 4.7-100 ohm: ~45 W -> 3-22 s, 120 W -> 0.5-7 s). "
          "PTC1 removed from the series path. Currents are the initial values from the bridge model with a resistive "
          "short; the fuse warms as it pre-arcs, which lowers the current [E, bench P-FUSE].\n")
    print("| Fault | Supply | Series R ohm | I rms A | x In | F1 rated clearing | R_S W | R_S energy to the F1 bound | vs AC05-CS 8.1 (50 W, 250 J) | Bridge avg A per diode |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    cases = []
    for fault, half in (("Bolted DC-side short (C_bulk, TVS, buck input)", False), ("One bridge diode shorted (half-wave)", True)):
        for v, rext, rsm, rf, lab in ((17.5, R_EXT_LOW, 1.05, RF_MAX, "17.5 VAC, 4.0 ohm, R_S +5 %, F1 bound (min)"),
                                      (17.5, R_EXT_LOW, 0.95, 0.0, "17.5 VAC, 4.0 ohm, R_S -5 %, F1 0"),
                                      (24.0, 0.5, 0.95, 0.0, "24 VAC, 0.5 ohm"),
                                      (33.0, 0.5, 0.95, 0.0, "33 VAC, 0.5 ohm (max)")):
            rt = rext + RS*rsm + rf
            i, iav = fault_rms(v, rt, half)
            m, g = fst_gate(i)
            prs = i*i*RS*rsm
            tb = {"<= 0.300 s (10 In)": 0.3, "<= 3 s (4 In)": 3.0, "<= 10 s (2.75 In)": 10.0, "<= 120 s (2.1 In)": 120.0}.get(g)
            ej = prs*tb if tb else float('inf')
            ok = ("within P40 (continuous)" if prs <= 5.0 else ("within" if (prs <= 50.0 and ej <= 250.0) else ("UL 1412 safe fusing (>= 45 W)" if prs >= 45 else ("energy within, power above test [E]" if ej <= 250 else "**outside**"))))
            print(f"| {fault} | {lab} | {rt:.2f} | {i:.3f} | {m:.2f} | {g} | {prs:.1f} | {ej:.0f} J | {ok} | {iav/(1 if half else 2):.2f} |")
    print("\nPartial (resistive) faults below the bolted current, R_S at the 17.5 VAC corner:\n")
    print("| Band | Current A | F1 rated behaviour | R_S W (8.61 ohm) | AC03-CS P40 3 W | AC05-CS P40 5 W |\n|---|---|---|---|---|---|")
    for lo, hi, beh in ((0.0, 1.5, "no opening required (< 1.5 In)"), (1.5, 2.1, "undefined (may run > 1 h)"),
                        (2.1, 2.75, "opens <= 120 s"), (2.75, 4.0, "opens <= 10 s")):
        ia, ib = lo*FUSE_IN, hi*FUSE_IN
        pa, pb = ia*ia*RS*1.05, ib*ib*RS*1.05
        f3 = "ok" if pb <= 3.0 else ("exceeds above %.2f A" % math.sqrt(3.0/(RS*1.05)))
        f5 = "ok" if pb <= 5.0 else ("exceeds above %.2f A" % math.sqrt(5.0/(RS*1.05)))
        print(f"| {lo}-{hi} In | {ia:.3f}-{ib:.3f} | {beh} | {pa:.2f}-{pb:.2f} | {f3} | {f5} |")
    print(f"\nInrush: I^2t 0.0485 A^2s (33 VAC, C +20 %, Gate 2a) = {0.0485/FUSE_I2T*100:.0f} % of F1 melting I^2t (typ, 10 In). "
          f"Normal: <= 0.171 A rms (3.0 VA at 17.5 VAC) = {0.171/FUSE_IN:.2f} In; single fault 0.291 A = {0.291/FUSE_IN:.2f} In "
          "(< 1.5 In: no opening required, F1 is not a VA limiter).")


# ---------------- 6. PFB ----------------
def section6():
    print("\n## 6. PFB backup AC-loss detector (#3-1)\n")
    vref = 3.3*0.5/3.3     # divider from V_SYS
    tol = 0.03 + 0.002 + 0.008/0.5  # V_SYS +-3 % (P8 band), 2 x 0.1 % divider, TLV7011 VIO 8 mV
    th = [vref*(1 - tol), vref, vref*(1 + tol)]
    vd_lo, vd_hi = 0.6 + 0.15, 1.0 + 0.40   # bridge diode (C side) + BAT54C, low / high current
    vt = [x*16 + vd_lo for x in th[:1]] + [th[1]*16 + 0.9] + [th[2]*16 + vd_hi]
    print(f"- Sense: |v_RC| via 2 x 15.0 k + 2.00 k per arm (R and C), BAT54C diode-OR, ratio 1/16; TLV7011 threshold "
          f"{th[1]:.3f} V from V_SYS (independent of REF3125 and of the ACS/LOWPK chain), band {th[0]:.3f}-{th[2]:.3f} V.")
    print(f"- Terminal-peak threshold: **{vt[0]:.1f}-{vt[2]:.1f} V** peak (rms-equivalent {vt[0]/SQ2:.1f}-{vt[2]/SQ2:.1f} V).")
    print(f"- Lowest supported terminal peak: 17.5 VAC EMF behind 4.0 ohm, worst half-cycle at the cap: section 4 gives the "
          f"rms-equivalent; the margin to the PFB top ({vt[2]:.1f} V pk) is > 8 V.")
    tw = (30e-3, 40e-3, 55e-3)
    print(f"- One-shot SN74LVC1G123, R_T 182 k 1 %, C_T 0.22 uF C0G 5 %: t_w nom {tw[1]*1000:.0f} ms, band {tw[0]*1000:.0f}-{tw[2]*1000:.0f} ms "
          "[E: K from the SCES586 curve family; bench P-PFB measures]. Retriggered every half-cycle (8.33 ms) while AC is present.")
    det = 8.34e-3 + tw[2] + 1e-6
    print(f"- **Detection bound: last qualifying half-cycle peak + t_w max = {det*1000:.0f} ms**, independent of C_bulk (330 or 560 uF), "
          "bus decay, rail draw and the ACS path. ~Q drives the HOLD_TRIP start through a diode-OR with PF (it does not pass "
          "through AC_FAIL/ACS logic), so an ACS stuck 'present' does not mask it.")
    print(f"- **Backup bound (P7(b) replacement): {det:.3f} + HOLD_TRIP 1.600 + EN off 10 us + decay 0.003 = {det+1.6+0.003:.3f} s** "
          "from the loss to load de-energised, at every draw and both cap fits (was 2.603 s, fails at low draw at 33 VAC).")
    i_rms = 33.0/R_PFB
    print(f"- Burden at 33 VAC: I ~ {i_rms*1000:.2f} mA rms, P ~ {33.0**2/R_PFB*1000:.0f} mW, included in section 1 (terminal current).")
    for vin in (24.0, 33.0):
        vpk = vin*SQ2
        k = (vt[0])/vpk
        xc = R_PFB*(1/k - 1)
        print(f"- Residual/ghost bound at {vin:.0f} VAC with C open: the divider sees V x Z/(Z + X_c); no false 'present' "
              f"if X_c >= {xc/1000:.0f} k, i.e. coupling <= **{1/(2*math.pi*F*xc)*1e9:.1f} nF** [E: bridge off, worst threshold]. "
              "Bench P-PFB at 10 nF and 22 nF.")
    print("- Power-up: ~Q is high until the first qualifying peak (one-shot cleared at reset), so HOLD_TRIP sees 'loss' "
          "at power-up as today with AC_FAIL.")


# ---------------- 7. BQ25173 thermal ----------------
def section7():
    print("\n## 7. BQ25173 empty-store thermal (#6-6)\n")
    vin = B.VBUCK_MAX
    i = B.I_CHG[2]
    p = vin*i + vin*0.4e-3
    for amb in (25.0, 45.0, 55.0):
        print(f"- Store at 0 V, V_BR {vin:.3f} V (unthrottled max), I_CHG max {i*1000:.0f} mA: P = {p:.3f} W; RthJA 75.2 C/W "
              f"(SLUSDY6, JEDEC board) -> dT {p*75.2:.1f} C; local ambient {amb:.0f} C -> T_J {amb+p*75.2:.0f} C "
              f"(TREG 125 C: {'not reached' if amb+p*75.2 < 125 else 'thermal regulation reduces I_CHG'}).")
    print("- Local ambient basis: 25 C room max (#6 7635318110) + enclosure rise; 45 C is the planning value [E], 55 C the "
          "sensitivity. TH2 measures it (charge-step test). Throttle FET Q90 worst 0.207 W; boost/charger never run together (U95).")


# ---------------- 8. hold-up sensitivity ----------------
def section8():
    import holdup_e2 as H
    print("\n## 8. Hold-up sensitivity: BT1 C and path resistance (#3-3)\n")
    print("holdup_e2 model (guaranteed ride 1.2 s + flash 0.6 s + persist 0.3 s at 2.019 W, eta 0.85, Eq. 4 at I_LIM min 1.7 A). "
          "R_path = BT1 ESR + Q_CELL R_DS(on). V0 = 2.37 V = ready threshold 2.39 V - ADS7953 path error 0.02 V [E], and the old "
          "Gate 1 floor 2.2725 V. Cells give the true reserve after persist (>= 25 % required) / minimum Eq. 4 margin.\n")
    Cs = (9.45, 8.98, 8.2, 7.6, 7.0)
    Rp = (0.20, 0.25, 0.30, 0.35, 0.40)
    for v0 in (2.37, 2.2725):
        print(f"\nV0 = {v0} V\n")
        print("| C eff F \\ R_path ohm | " + " | ".join(f"{r:.2f}" for r in Rp) + " |")
        print("|---" * (len(Rp) + 1) + "|")
        for C in Cs:
            cells = []
            for r in Rp:
                H.R_PATH = r
                o, tr = H.guaranteed(v0, C)
                if o is None:
                    cells.append("collapse"); continue
                res = H.reserve(o, v0)
                m = min(x[3] - x[5] for x in tr)
                tag = "" if (res >= 0.25 and m >= 0) else " **x**"
                cells.append(f"{res*100:.0f} % / {m*1000:+.0f} mV{tag}")
            print(f"| {C} | " + " | ".join(cells) + " |")
    H.R_PATH = 0.25
    print("\nBasis: C_eff 8.2 F = 15 F x 0.9 (tolerance) x 0.7 (end of life) x 0.87 (cold) [Gate 1 derating; the Kyocera AVX "
          "SCC datasheet could not be retrieved this session, so the factors are not re-verified]. R_path 0.25 = ESR 0.15 "
          "(Gate 1: end of life x 2, cold x 1.5) + Q_CELL 0.10 (DMG2305UX max at -2.5 V). Cells marked x fail a criterion; "
          "the frontier becomes the bench acceptance limit for BT1 (P-MODE/P8: measured C and DC ESR at 0 C after aging).")


# ---------------- 9. design point A ----------------
def section9(pset_list):
    print("\n## 9. Design point A at end of life with tolerances (#6-6)\n")
    print("Store S5 Eaton HV1840-2R7606-R 60 F: C new min 54 F (-10 %), end of life x 0.7 -> 37.8 F [E: EDLC EOL criterion]. "
          "Float min 2.470 V (BQ25173 FB -1 %, 0.1 % divider). Cut-off max 1.02 V (BUF_LOW 1.00 V + TLV7011 VIO + divider) [E]. "
          "ESR 18 mOhm x 2 (EOL) on the store current. Boost efficiency 0.85 (curves not read) and 0.80 sensitivity. "
          "A = 310 s at the 78 mA floor (180 s session + 120 s Low band + 10 s UI floor; ux-wake-buffer 4.2/5.1), awake REST, "
          "TX airtime as listed, counted in REST (no branch share while a burst is on). Floor time = usable J / net drain.\n")
    print("| Set point W | TX airtime | Store C F | Boost eta | Branch line W | Net drain W | Need J (310 s) | Usable J | Margin J | Floor time s |\n|---|---|---|---|---|---|---|---|---|---|")
    for ps in pset_list:
      for tx in (0.05, 0.02):
       for c in (37.8, 54.0):
        imax = ps/B.VBUCK_MAX; e = B.throttle(ps)[3]; imin = imax/(1 + e)*(1 - e)
        rest = REST_AWAKE - TXAVG + tx*TXB
        br = (imin - rest/B.VBUCK_MIN)*B.V_SUP_MIN
        nd = max(0.0, B.led_w(B.LED_FLOOR) - br)
        need = 310*nd
        for eta in (0.85, 0.80):
            eu = 0.5*c*(2.470**2 - 1.02**2)
            # ESR loss: mean store current ~ drain/eta/V_mean over the discharge
            vmean = (2.470 + 1.02)/2
            iesr = nd/eta/vmean
            loss = iesr*iesr*0.036*310
            usable = eu*eta - loss
            print(f"| {ps:.3f} | {tx*100:.0f} % | {c:.1f} | {eta} | {br:.3f} | {nd:.3f} | {need:.0f} | {usable:.0f} | {usable-need:+.0f} | {usable/nd if nd else 1e9:.0f} |")


def main():
    print("# Gate 2a rework calculations (rework.py)\n")
    print(f"Calculations, not measurements. {N} steps per cycle, 60 Hz only. Python {sys.version.split()[0]}. F1 = FST T {FUSE_IN} A ({FUSE_PN}), FUSE env. Cap set point P_CAP {P_CAP:.3f} W, PCAP env.\n")
    with Pool() as pool:
        res = section1(pool)
        d, pmax = section2(pool, res)
    section3()
    section3b()
    section4()
    with Pool() as pool:
        section4b(pool)
    section5()
    section6()
    section7()
    section8()
    section9((P_CAP, pmax, 1.26, 1.28, 1.30))

if __name__ == "__main__":
    main()
