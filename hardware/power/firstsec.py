"""First-second VA envelope after power-up or AC return (lead L3 re-ruling, #3 7639627513).

Ruling (lead #3, option (a), after the round-2 run of this script found 15.84 VA against the earlier 14 VA):
<= 16 VA in any 200 ms window for no more than 1 s after power-up or AC return (<= 17 VA with an in-scope
UI-branch fault), one event per return, then <= 3.25 VA in every sliding 200 ms window (5.1 VA with the in-scope
fault). Pass/fail over 17.5-33 VAC. The earlier <= 14 VA is withdrawn. VA = V_t,rms x I_rms at the R/C terminals over the
same window. Calculations, not measurements. Stdlib only; imports rework.py (same bridge, loads, PFB burden).

Bounds used (all chosen to maximise inrush):
- Bulk C 330 uF x 0.8 / 1.2 (x 1.2 is the worst), R_S 8.2 ohm x 0.95 / 1.05, F1 resistance 0 (lower than
  any real fuse; the typical-F1 column adds the FST typ drop resistance), capacitor ESR 0, 0.5 ohm source
  at 20-33 VAC and 4.0 ohm at 17.5 VAC, bridge 2 x 0.8 V.
- Switch-on / return phase swept over 8 points of the line cycle.
- Load from the moment the bus passes 5 V: the worst legal awake load (BRX base at the set point, 21 dBm
  bursts 10 ms / 200 ms, plus the TPS2553 enable inrush I_OS max for 3 ms at 0.25 s after the event).
  This is above the real boot load (branch held off by SHED, CHG_INH asserted), so it bounds both.
- Dropouts: steady at the cap, source to 0 V for t_out, REST_MAX load from bulk during the outage, then the
  full load above on return. Cold start = bulk at 0 V (bounds any dropout long enough to drain the bulk).

Run: python firstsec.py [steps_per_cycle]   (default 400). PCAP env as rework.py (default 1.30 W, L1).
"""
import math, os, sys
from multiprocessing import Pool
os.environ.setdefault("PCAP", "1.30")
import rework as W

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
F = 60; SQ2 = math.sqrt(2); VD = W.VD; ETA = W.ETA
LIM1, LIM2 = 16.0, 3.25
LIM1F, LIM2F = 17.0, 5.1     # in-scope UI-branch single fault
T_EV = 0.5           # event time in the run (power-up or return)


def load_factory(pcap, ev, mode):
    base = max(pcap, W.REST_MAX - W.TXAVG + W.RX)
    peak = max(pcap, W.REST_MAX - W.TXAVG + W.TXB)
    def f(t, vc):
        if t < ev:
            return W.REST_MAX if mode != "cold" else 0.0   # drop and fault: bulk drains during the outage
        x = (t - ev) % 0.2
        p = peak if x < 0.010 else base
        if ev + 0.25 <= t < ev + 0.253: p += W.P_OS
        # Fault (CR-3 r3 fix, reviewer #8 7679269420): branch at I_OS max on top of the non-throttled rest with
        # the TX average replaced by continuous RX between bursts and by the 21 dBm burst during bursts (the
        # pre-r3 line omitted RX and subtracted TXAVG twice in the burst).
        if mode == "fault": p = max(p, W.REST_MAX - W.TXAVG + W.P_OS + (W.TXB if x < 0.010 else W.RX))
        return p
    return f


def run(a):
    v, rext, cm, rm, rf, ph, tout, mode = a
    C = W.C0*cm; R = rext + W.RS*rm + rf
    w = 2*math.pi*F; dt = 1/(F*N)
    cold = tout is None
    ev = T_EV if cold else 1.0 + tout     # steady from 0, outage from 1.0 to 1.0 + tout
    T = ev + 2.0
    vc = 0.0 if cold else (SQ2*v - 2*VD - 1.0)
    ld = load_factory(W.P_CAP, ev, "fault" if mode == "fault" else ("drop" if not cold else "cold"))
    K = int(T*F*N); Wn = int(round(0.2*F*N))
    ci = [0.0]*(K+1); cv = [0.0]*(K+1)
    phi = ph*2*math.pi/8
    vmin_after = 1e9
    for k in range(K):
        t = k*dt
        on = (t >= ev) if cold else not (1.0 <= t < ev)
        # phase: the source is switched on (or returns) at angle phi
        vs = SQ2*v*math.sin(w*(t - ev) + phi) if on else 0.0
        i = (abs(vs) - 2*VD - vc)/R
        if i < 0: i = 0.0
        vt = abs(vs) - i*rext
        ip = (vt - W.V_PFB_D)/W.R_PFB if vt > W.V_PFB_D else 0.0
        it = i + ip
        pw = ld(t, vc)
        il = (pw/ETA)/vc if vc > 5.0 else 0.0
        vc += (i - il)*dt/C
        if vc < 0: vc = 0.0
        ci[k+1] = ci[k] + it*it; cv[k+1] = cv[k] + vt*vt
        if t >= ev + 1.0: vmin_after = min(vmin_after, vc)
    kev = int(ev*F*N); k1 = int((ev + 1.0)*F*N)
    va1 = 0.0; t1 = 0.0; va2 = 0.0
    for k in range(max(0, kev - Wn), K - Wn + 1):
        irms = math.sqrt((ci[k+Wn] - ci[k])/Wn); vtr = math.sqrt((cv[k+Wn] - cv[k])/Wn)
        va = irms*vtr
        if k < k1:
            if va > va1: va1, t1 = va, (k - kev)/(F*N)
        elif va > va2: va2 = va
    # count windows above LIM2 that start more than 1 s after the event (must be zero)
    return (v, rext, cm, rm, rf, ph, tout, mode, va1, t1, va2, vmin_after)


def main():
    print("# First-second VA envelope (firstsec.py)\n")
    print(f"Calculations, not measurements. {N} steps/cycle, 60 Hz, Python {sys.version.split()[0]}. "
          f"Set point {W.P_CAP:.3f} W (PCAP), F1 FST T {W.FUSE_IN} A. Limits (lead #3 7639627513): "
          f"<= {LIM1} VA in any 200 ms window starting before 1 s after the event, <= {LIM2} VA in every window "
          "starting from 1 s. Windows that straddle the event are included in the first-second set.\n")
    rf_typ = W.RF_TYP
    sup = W.SUP
    touts = [None, 0.3, 0.5, 1.0, 2.0, 5.0]
    jobs = []
    for tout in touts:
        for (v, s) in sup:
            for cm in (0.8, 1.2):
                for rm in (0.95, 1.05):
                    for rf in (0.0, rf_typ):
                        for ph in range(8):
                            jobs.append((v, s, cm, rm, rf, ph, tout, "norm"))
    # in-scope single fault (UI branch at I_OS max) through the event, every supply corner (17.5-33 VAC)
    for tout in (None, 0.3, 0.5, 1.0):
        for (v, s) in sup:
            for ph in range(8):
                jobs.append((v, s, 1.2, 0.95, 0.0, ph, tout, "fault"))
    with Pool() as p:
        rows = p.map(run, jobs, chunksize=4)

    def lab(t): return "cold start (bulk 0 V)" if t is None else f"{t*1000:.0f} ms dropout"
    print("## 1. Worst 200 ms window in the first second, and from 1 s, normal loads\n")
    print("| Event | " + " | ".join(f"{v} VAC" for v, _ in sup) + " | Worst first-second (F1 0) | at t (s) | Worst first-second (F1 typ) | Worst from 1 s | Pass 16 / 3.25? |")
    print("|---" * (len(sup) + 6) + "|")
    gw1 = 0.0; gw2 = 0.0
    for tout in touts:
        rs = [r for r in rows if r[6] == tout and r[7] == "norm"]
        per = {v: max(r[8] for r in rs if r[0] == v) for v, _ in sup}
        w0 = max((r for r in rs if r[4] == 0.0), key=lambda r: r[8])
        wt = max(r[8] for r in rs if r[4] > 0.0)
        w2 = max(r[10] for r in rs)
        gw1 = max(gw1, w0[8]); gw2 = max(gw2, w2)
        ok = "yes" if (w0[8] <= LIM1 and w2 <= LIM2) else "**NO**"
        print(f"| {lab(tout)} | " + " | ".join(f"{per[v]:.2f}" for v, _ in sup) +
              f" | **{w0[8]:.2f}** | {w0[9]:+.3f} | {wt:.2f} | {w2:.3f} | {ok} |", flush=True)
    wc = max((r for r in rows if r[7] == "norm"), key=lambda r: r[8])
    print(f"\nWorst case: {wc[0]} VAC, source {wc[1]} ohm, C x{wc[2]}, R_S x{wc[3]}, F1 {wc[4]:.2f} ohm, phase {wc[5]}/8, "
          f"{lab(wc[6])}: **{wc[8]:.2f} VA** (window starting {wc[9]:+.3f} s from the event). "
          f"Margin to {LIM1:.0f} VA: {LIM1 - wc[8]:+.2f} VA ({(LIM1 - wc[8])/LIM1*100:+.1f} %).")
    print(f"Worst window starting from 1 s after any event: **{gw2:.3f} VA** (limit {LIM2}).\n")

    print("## 2. In-scope single fault (UI branch at TPS2553 I_OS max) through the event\n")
    print("| Event | Worst first-second | Worst from 1 s | Pass 17 / 5.1? |\n|---|---|---|---|")
    for tout in (None, 0.3, 0.5, 1.0):
        rs = [r for r in rows if r[6] == tout and r[7] == "fault"]
        a = max(r[8] for r in rs); b = max(r[10] for r in rs)
        print(f"| {lab(tout)} | {a:.2f} | {b:.3f} | {'yes' if (a <= LIM1F and b <= LIM2F) else '**NO**'} |")
    print("\nWith the in-scope UI-branch fault the first-second limit is 17 VA and the from-1 s limit 5.1 VA (lead ruling (a)).")

    print("\n## 3. Inrush energy and peak (cold start, worst corner)\n")
    C = W.C0*1.2; vpk = SQ2*33.0 - 2*VD
    print(f"- Bulk charge energy 0.5 C V^2 = {0.5*C*vpk**2:.3f} J at {vpk:.1f} V (C {C*1e6:.0f} uF); the series path "
          f"dissipates about the same again (R-C charging), {0.5*C*vpk**2:.3f} J, mostly in R_S.")
    rmin = 0.5 + W.RS*0.95
    print(f"- First-peak current bound {SQ2*33.0 - 2*VD:.1f} V / {rmin:.2f} ohm = {(SQ2*33.0 - 2*VD)/rmin:.2f} A; "
          f"I^2 t of the first charge pulse, RC-step estimate (not a clearing bound) {((SQ2*33.0 - 2*VD)/rmin)**2*rmin*C/2:.4f} A^2 s "
          f"(= I_pk^2 x tau/2, tau = R C {rmin*C*1e3:.2f} ms) vs FST T 0.25 A melting I^2t typ {W.FUSE_I2T} A^2 s.")

    print("\n## 4. Sensitivity: margin to 16 VA and the withdrawn 14 VA (cold start, R_S x0.95, 8 phases, worst of F1 0 / typ shown)\n")
    cases = []
    for v in (30.0, 31.0, 31.5, 32.0, 32.5, 33.0):
        cases.append((f"{v} VAC, C x1.2", v, 0.0, 1.2))
    cases += [("33 VAC, C x1.1 (+10 % cap)", 33.0, 0.0, 1.1), ("33 VAC, C x1.0", 33.0, 0.0, 1.0)]
    for radd in (0.5, 1.0, 1.5, 2.0, 3.0):
        cases.append((f"33 VAC, C x1.2, +{radd} ohm on-board cold inrush R", 33.0, radd, 1.2))
    # 4th tuple field = added on-board series R (board side: lowers current, not the terminal voltage)
    sj = [(v, 0.5, cm, 0.95, ra + rf, ph, None, "norm") for (_, v, ra, cm) in cases for rf in (0.0, rf_typ) for ph in range(8)]
    with Pool() as p:
        sr = p.map(run, sj, chunksize=4)
    print("| Case | First-second worst, F1 0 | F1 typ | Pass 16? |\n|---|---|---|---|")
    for (nm, v, ra, cm) in cases:
        a = max(r[8] for r in sr if r[0] == v and r[2] == cm and abs(r[4] - ra) < 1e-9)
        b = max(r[8] for r in sr if r[0] == v and r[2] == cm and abs(r[4] - ra - rf_typ) < 1e-9)
        print(f"| {nm} | {a:.2f} | {b:.2f} | {'yes' if a <= LIM1 else 'no'} |", flush=True)


if __name__ == "__main__":
    main()
