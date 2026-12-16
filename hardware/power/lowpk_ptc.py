"""Gate 2a review-1 follow-up (lead ruling 7634817587): Q-E23 LOWPK retune and G4/PTC coordination.
Stdlib only. Calculations, not measurements. Same bridge model as envelope.py / lowline_dyn.py.
Terminal voltage = source EMF - i * R_src (R_src = 5 ohm at low line: PTC1 + wiring + transformer)."""
import math, itertools
from envelope import run, P, TX_mA
SQ2 = math.sqrt(2); VD = 0.8
FULL = P(); SHED = P(LED=0, CHG=0); DARK15 = P(LED=0, CHG=0, TX=TX_mA(0.265)); CAL = 1.946
BOOT = P(LED=0, CHG=0, TX=0.0) + 0.394
OLD = (16.0*0.97, 16.0, 16.0*1.03)
CORN = list(itertools.product((50, 60), (0.8, 1.0, 1.2), (0.95, 1.05)))

def steady(vrms, Pw, C, src=5.0, eta=0.80):
    pk = 1e9; vb = 1e9; ir = 0.0
    for f, cm, rm in CORN:
        o = run(vrms, f, C*cm, 8.2*rm, src, Pw, eta)
        pk = min(pk, o['vterm_pk']/SQ2); vb = min(vb, o['vmin']); ir = max(ir, o['va']/vrms)
    return pk, vb, ir

def sag(C, V_LL, f, ph, cm, v1=24.0, v2=17.5, src1=0.5, src2=5.0, Rs=8.2*1.05, eta=0.80, n=2000, T=1.6, t_sag=0.6):
    w = 2*math.pi*f; dt = 1/(f*n); t_s = t_sag + ph/(360*f)
    vc = SQ2*v1 - 2*VD - 1.0; shed = False; hp = 0.0; last = 1; pks = []; vmin = 1e9
    for k in range(int(T*f*n)):
        t = k*dt; after = t >= t_s
        v = v2 if after else v1; rsrc = src2 if after else src1
        vs = SQ2*v*math.sin(w*t)
        i = max(0.0, (abs(vs) - 2*VD - vc)/(Rs + rsrc))
        if not shed and vc < V_LL: shed = True
        il = ((SHED if shed else FULL)/eta)/vc if vc > 5.0 else 0.0
        vc += (i - il)*dt/(C*cm)
        if after: vmin = min(vmin, vc)
        vt = abs(vs) - i*rsrc
        s = 1 if vs >= 0 else -1
        if s != last:
            if t > t_s: pks.append(hp)
            hp = 0.0; last = s
        hp = max(hp, vt)
    return min(pks)/SQ2, vmin

def settle(vrms, src, C, Pw, thr, f=60, cm=1.2, Rs=8.2*0.95, n=2000, T=0.5):
    """From C_bulk = 0 (cold start / AC return): time of the last half-cycle whose terminal peak is below thr (rms-eq)."""
    w = 2*math.pi*f; dt = 1/(f*n); vc = 0.0; hp = 0.0; last = 1; t_last = 0.0
    for k in range(int(T*f*n)):
        t = k*dt; vs = SQ2*vrms*math.sin(w*t)
        i = max(0.0, (abs(vs) - 2*VD - vc)/(Rs + src))
        il = (Pw/0.80)/vc if vc > 5.0 else 0.0
        vc += (i - il)*dt/(C*cm)
        s = 1 if vs >= 0 else -1
        if s != last:
            if k > 0 and hp/SQ2 < thr: t_last = t
            hp = 0.0; last = s
        hp = max(hp, abs(vs) - i*src)
    return t_last

if __name__ == "__main__":
    print("# Q-E23 LOWPK retune and G4/PTC coordination (calculated)\n")
    print("## A. Lowest terminal half-cycle peak (rms-equivalent) at 17.5 VAC EMF behind 5 ohm\n")
    print("Corners: 50/60 Hz, C_bulk -20/0/+20 %, R_S +-5 %, eta 0.80; steady = last 10 of 40 cycles.\n")
    print("| State (rail W) | C fit | Lowest terminal peak | V_bus min | Margin to old LOWPK max 16.48 |")
    print("|---|---|---|---|---|")
    worst = 1e9
    for name, Pw in (("hardware shed, TX 21 dBm (2.019; worst state the hardware holds)", SHED),
                     ("Gate 1 calibration load (1.946)", CAL),
                     ("shed + TX_CAP 15, screen dark (1.612)", DARK15),
                     ("reset defaults (1.044)", BOOT)):
        for C in (330e-6, 560e-6):
            pk, vb, _ = steady(17.5, Pw, C)
            if Pw == SHED: worst = min(worst, pk)
            print(f"| {name} | {C*1e6:.0f} uF | {pk:.2f} V | {vb:.2f} V | {pk-OLD[2]:+.2f} V |", flush=True)
    print("\n## B. Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (5 ohm), full envelope until the shed, 12 phases\n")
    print("| C fit | V_LL | Lowest terminal peak after the sag | V_bus min |")
    print("|---|---|---|---|")
    for C in (330e-6, 560e-6):
        for V_LL in (16.95, 19.05):
            pk = 1e9; vb = 1e9
            for f in (50, 60):
                for cm in (0.8, 1.2):
                    for ph in range(0, 360, 30):
                        a, b = sag(C, V_LL, f, ph, cm)
                        pk = min(pk, a); vb = min(vb, b)
            worst = min(worst, pk)
            print(f"| {C*1e6:.0f} uF | {V_LL:.2f} V | {pk:.2f} V | {vb:.2f} V |", flush=True)
    print(f"\n**Worst terminal peak at 17.5 VAC (steady + sag), all corners: {worst:.2f} V rms-eq.**\n")
    print("## C. Candidate LOWPK thresholds (+-3 %, timer 12.5 ms +-10 % unchanged)\n")
    print("DEAD natural window at the lowest EMF LOWPK leaves quiet (= threshold minimum, light load), DEAD threshold max 6.72 V:\n")
    print("| LOWPK nominal | band | margin worst peak - band max | DEAD window at band min, 60 / 50 Hz | vs DEAD min 2.70 ms / fallback 1.98 ms |")
    print("|---|---|---|---|---|")
    for X in (14.0, 14.5, 15.0):
        lo, hi = X*0.97, X*1.03
        win = [2*math.asin(6.72/(lo*SQ2))/(2*math.pi*f)*1e3 for f in (60, 50)]
        print(f"| {X:.1f} VAC | {lo:.2f}-{hi:.2f} | {worst-hi:+.2f} V | {win[0]:.2f} / {win[1]:.2f} ms | {2.70-win[0]:+.2f}/{2.70-win[1]:+.2f}; {1.98-win[0]:+.2f}/{1.98-win[1]:+.2f} ms |")
    print("\n## D. Option (b): lowest supported EMF that keeps the old LOWPK (max 16.48) with the same margin as (a) at 14.5 VAC\n")
    m = worst - 14.5*1.03
    lo, hi = 17.5, 24.0
    for _ in range(14):
        mid = (lo+hi)/2
        pk = min(steady(mid, SHED, C)[0] for C in (330e-6, 560e-6))
        if pk - OLD[2] >= m: hi = mid
        else: lo = mid
    print(f"- target margin {m:+.2f} V; shed-state steady only (the sag adds more): supported minimum would be **>= {hi:.1f} VAC**\n")
    print("## E. AC return / cold start: time until every half-cycle terminal peak stays above the band max (reset-default load)\n")
    print("| Supply | source | C fit (+20 %) | old 16.48 | new 14.94 (14.5 nominal) |")
    print("|---|---|---|---|---|")
    for v, src in ((17.5, 5.0), (24.0, 5.0), (24.0, 0.5), (30.0, 0.5)):
        for C in (330e-6, 560e-6):
            a = settle(v, src, C, BOOT, OLD[2]); b = settle(v, src, C, BOOT, 14.5*1.03)
            print(f"| {v} VAC | {src} ohm | {C*1e6:.0f} uF | {a*1e3:.0f} ms | {b*1e3:.0f} ms |")
    print("\n## F. PTC1: steady input current (hardware-reachable state) and downstream-short current\n")
    print("Steady state per corner: full envelope if its V_bus min >= 16.95 V (V_LL band bottom, the shed may not act), else the hardware shed state.\n")
    print("| Source | C fit | Max steady I_rms | at VAC | state | R_S dissipation (8.61 ohm) |")
    print("|---|---|---|---|---|---|")
    imax_all = 0.0
    for src in (0.5, 5.0):
        for C in (330e-6, 560e-6):
            best = (0, 0, "")
            for v in [17.5 + 0.5*k for k in range(32)]:
                for f, cm, rm in CORN:
                    of = run(v, f, C*cm, 8.2*rm, src, FULL, 0.80)
                    if of['vmin'] >= 16.95: i, st = of['va']/v, "full"
                    else:
                        os_ = run(v, f, C*cm, 8.2*rm, src, SHED, 0.80); i, st = os_['va']/v, "shed"
                    if i > best[0]: best = (i, v, st)
            imax_all = max(imax_all, best[0])
            print(f"| {src} ohm | {C*1e6:.0f} uF | {best[0]:.3f} A | {best[1]:.1f} | {best[2]} | {best[0]**2*8.61:.2f} W |", flush=True)
    print(f"\n**Max steady supply-path current: {imax_all:.3f} A rms.**\n")
    print("Downstream short (bulk/bridge/buck shorted): I = (V - 1.6) / (R_S + R_src + R_PTC).\n")
    print("| PTC | hold 40 C | trip 0 / 23 / 40 C | I_short min (17.5 VAC, 5 ohm, R_S +5 %, R1max) | I_short max (30 VAC, 0.5 ohm, R_S -5 %, Rmin) | trips at min? 0 / 23 / 40 C | R_S at I_short min |")
    print("|---|---|---|---|---|---|---|")
    for name, h40, tr, r1, rmn in (("MF-R040", 0.32, (0.96, 0.80, 0.64), 1.29, 0.52),
                                   ("MF-R050", 0.41, (1.20, 1.00, 0.82), 1.17, 0.41),
                                   ("MF-MSMF050/60X-2", 0.44, (None, 1.00, 0.88), None, None),
                                   ("MF-R065", 0.53, (1.54, 1.30, 1.06), 0.72, 0.27)):
        if r1 is None:
            print(f"| {name} | {h40} | - / 1.00 / ~0.88 | not in MF-R table | | | |"); continue
        imin = (17.5-1.6)/(8.2*1.05 + 5.0 + r1); imx = (30-1.6)/(8.2*0.95 + 0.5 + rmn)
        tt = " / ".join("yes" if imin > x else "NO" for x in tr)
        print(f"| {name} | {h40} A | {tr[0]} / {tr[1]} / {tr[2]} A | {imin:.2f} A | {imx:.2f} A | {tt} | {imin**2*8.61:.1f} W |")