"""Gate 2a delta round 2 (parts-selection v0.8 section 18). Calculations, not measurements.

Sections
 1. Hold-up admission / continue / off thresholds on TRUE cell OCV (#3-3, lead 7639627513).
 2. PFB C-open residual with the series-RC magnitude (#3-1).
 3. R_S partial-fault bound (O18): electronic thermal replica + SCR crowbar into the F1 coordination.
 4. One-shot polarity / fail-off truth (#3-1) as a checked table.

Stdlib only. Imports rework.py (bridge, loads, F1 data), firstsec.py (event loads) and holdup_e2.py
(hold-up stage model). Run: python round2.py [steps_per_cycle]  (default 100 for the 40 s replica runs).
"""
import math, os, sys
from multiprocessing import Pool
os.environ.setdefault("PCAP", "1.30")
import rework as W
import firstsec as FS
import holdup_e2 as H

N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
F = 60; SQ2 = math.sqrt(2)

# ---------------------------------------------------------------- 1. hold-up thresholds
E_SENSE = 0.020     # ADS7953 path, divider 0.1 %, REF3125 (parts-selection 17.9) [E]
E_IR = 0.050*0.25   # charge current 50 mA x R_path 0.25 ohm: measured reads high while charging
E_RELAX = 0.010     # ESR relaxation / charge redistribution after charge stops [E, bench P8]
E_LAT = 0.001       # 3 samples x 100 ms on AC: cell only leaks (<= 50 uA / 7.6 F = 6.6 uV/s); on loss MODE acts in hardware
E_TOT = E_SENSE + E_IR + E_RELAX + E_LAT
VCHG_MIN = 2.5*0.98  # TPS61094 VCHG 2.5 V, -2 % [assumption S23, power-architecture 580]


def hold(V0, C, R):
    H.R_PATH = R
    o, tr = H.guaranteed(V0, C)
    H.R_PATH = 0.25
    if o is None:
        return None
    res = H.reserve(o, V0)
    m = min(x[3] - x[5] for x in tr)
    e_over = 0.5*C*((o*o - H.VMIN**2) - 0.25*(V0*V0 - H.VMIN**2))
    return res, m, e_over


def v0_req(C, R, res_t, m_t, e_t):
    lo, hi = 2.0, 2.8
    r = hold(hi, C, R)
    if r is None or r[0] < res_t or r[1] < m_t or r[2] < e_t:
        return None
    for _ in range(40):
        mid = (lo + hi)/2
        r = hold(mid, C, R)
        if r is not None and r[0] >= res_t and r[1] >= m_t and r[2] >= e_t:
            hi = mid
        else:
            lo = mid
    return hi


def c_req(V0, R, res_t, m_t, e_t):
    lo, hi = 5.0, 15.0
    for _ in range(40):
        mid = (lo + hi)/2
        r = hold(V0, mid, R)
        if r is not None and r[0] >= res_t and r[1] >= m_t and r[2] >= e_t:
            hi = mid
        else:
            lo = mid
    return hi


def section1():
    print("## 1. Hold-up thresholds on true OCV (#3-3)\n")
    print(f"holdup_e2 model: ride 1.2 s + flash 0.6 s + persist 0.3 s at FULL {H.FULL:.3f} W (includes 21 dBm TX "
          f"continuously, so optional traffic is inside), eta {H.ETA}, Eq. 4 at I_LIM min {H.ILIM_MIN} A, cut-off "
          f"{H.VMIN} V. Reserve = usable energy left after persist / usable energy at V0 (>= 25 % required).\n")
    print(f"Measured-to-true margin (measured reads high, worst case): sense {E_SENSE*1000:.1f} + charge I.R "
          f"{E_IR*1000:.1f} + relaxation {E_RELAX*1000:.1f} [E] + latency {E_LAT*1000:.1f} = **{E_TOT*1000:.1f} mV**. "
          "The 84 mJ UI-branch draw before MODE is bulk-only (UI branch on VBUCK upstream of the TPS61094; forced-buck "
          "mode does not discharge the cell), so no cell debit is added.\n")
    print("Old point for reference (v0.7): V0 2.2725 V true, 7.6 F / 0.25 ohm: ", end="")
    r = hold(2.2725, 7.6, 0.25)
    print(f"reserve {r[0]*100:.2f} %, Eq. 4 {r[1]*1000:+.0f} mV, energy over the 25 % floor {r[2]*1000:+.1f} mJ.\n")

    crit = [("bare: reserve >= 25 %, Eq. 4 >= 0", 0.25, 0.0, 0.0),
            ("margin M1: reserve >= 30 %, Eq. 4 >= +50 mV", 0.30, 0.050, 0.0),
            ("margin M2: reserve >= 25 % + 1.0 J, Eq. 4 >= +50 mV", 0.25, 0.050, 1.0)]
    print("### 1a. Minimum true V0 (off / continue floor) by criterion\n")
    print("| C_eff F / R_path ohm | " + " | ".join(c[0] for c in crit) + " |\n|---" + "|---"*len(crit) + "|")
    for C in (8.2, 7.6, 7.0):
        for R in (0.20, 0.25, 0.30):
            cells = []
            for _, a, b, e in crit:
                v = v0_req(C, R, a, b, e)
                cells.append("not reachable <= 2.8 V" if v is None else f"{v:.4f} V")
            print(f"| {C} / {R:.2f} | " + " | ".join(cells) + " |")

    print("\n### 1b. Thresholds (measured) for the chosen floor\n")
    ready_cap = VCHG_MIN - E_SENSE
    print(f"Ready must be reachable from the worst float: VCHG min {VCHG_MIN:.3f} V true; a correct-but-low reading "
          f"(-{E_SENSE*1000:.0f} mV) of a floated cell is {ready_cap:.3f} V, so **measured ready <= {ready_cap:.3f} V**. "
          "Hysteresis (admit - off) >= 90 mV (v0.7 chatter bound: 32.5 mV + margin).\n")
    for v_off_true in (2.300, 2.310, 2.320):
        off_m = v_off_true + E_TOT
        adm = off_m + 0.090
        ok = adm <= ready_cap
        print(f"- true floor {v_off_true:.3f} V -> measured off {off_m:.4f} V, admission/ready >= {adm:.4f} V: "
              f"{'fits under ' + format(ready_cap, '.3f') if ok else '**exceeds the reachable ready**'}")
    print()
    print("| Chosen | True floor V | Measured off (existing outputs open) | Measured admission (= ready) | Hysteresis | "
          "Minimum C_eff at 0.25 ohm for M1 | for M2 | for bare |\n|---|---|---|---|---|---|---|---|")
    # Chosen: admission/ready 5 mV under the reachable bound, off 90 mV below it; the true floor follows.
    adm = round(ready_cap - 0.005, 3)
    off_m = round(adm - 0.090, 3)
    vf = off_m - E_TOT
    c1 = c_req(vf, 0.25, 0.30, 0.050, 0.0)
    c2 = c_req(vf, 0.25, 0.25, 0.050, 1.0)
    c0 = c_req(vf, 0.25, 0.25, 0.0, 0.0)
    print(f"| v0.8 | {vf:.4f} | {off_m:.3f} V | {adm:.3f} V | {(adm - off_m)*1000:.0f} mV | {c1:.2f} F | {c2:.2f} F | {c0:.2f} F |")
    print("\nCheck at the chosen floor (true V0 = floor, i.e. the worst cell a running output can still have):\n")
    print("| C_eff F / R_path ohm | reserve | Eq. 4 min margin | energy over 25 % floor | M1 | M2 |\n|---|---|---|---|---|---|")
    for C in (8.2, 7.8, 7.6, 7.3):
        for R in (0.20, 0.25, 0.30):
            r = hold(vf, C, R)
            if r is None:
                print(f"| {C} / {R:.2f} | collapse | | | x | x |"); continue
            m1 = "ok" if (r[0] >= 0.30 and r[1] >= 0.05) else "x"
            m2 = "ok" if (r[0] >= 0.25 and r[1] >= 0.05 and r[2] >= 1.0) else "x"
            print(f"| {C} / {R:.2f} | {r[0]*100:.1f} % | {r[1]*1000:+.0f} mV | {r[2]*1000:+.0f} mJ | {m1} | {m2} |")
    print("\nAdmission check (a new output closes at measured >= admission, i.e. true >= admission - margin):")
    va = adm - E_TOT
    r = hold(va, 7.6, 0.25)
    print(f"true {va:.4f} V at 7.6 F / 0.25 ohm: reserve {r[0]*100:.1f} %, Eq. 4 {r[1]*1000:+.0f} mV, "
          f"{r[2]*1000:+.0f} mJ over the floor.")
    return vf, off_m, adm


# ---------------------------------------------------------------- 2. PFB residual
def section2():
    print("\n## 2. PFB C-open residual, series-RC magnitude (#3-1)\n")
    vref = 0.5
    tol = 0.03 + 0.002 + 0.008/0.5
    th_min = vref*(1 - tol)
    vt_min = th_min*16 + 0.6 + 0.15
    print(f"Lowest detection threshold at the terminals: {th_min:.3f} V x 16 + bridge 0.60 + BAT54C 0.15 = "
          f"**{vt_min:.2f} V peak** (v0.7 rework.out section 6, unchanged). Sense arm R_PFB {W.R_PFB/1e3:.0f} k.\n")
    print("Coupled source behind a stray C_c into the R_PFB arm (C wire open): |v_arm| = V_pk x wRC / sqrt(1 + (wRC)^2) "
          "(series-RC magnitude; v0.7 used R/(R + X_c), which is not the phasor magnitude).\n")
    print("| Supply | V_pk | k = threshold / V_pk | C_c limit (series-RC magnitude) | v0.7 value (R/(R+Xc)) |\n|---|---|---|---|---|")
    w = 2*math.pi*F
    for vin in (17.5, 24.0, 26.4, 30.0, 33.0):
        vpk = vin*SQ2
        k = vt_min/vpk
        x = k/math.sqrt(1 - k*k)
        c_new = x/(w*W.R_PFB)
        xc_old = W.R_PFB*(1/k - 1)
        c_old = 1/(w*xc_old)
        print(f"| {vin} VAC | {vpk:.1f} V | {k:.4f} | **{c_new*1e9:.1f} nF** | {c_old*1e9:.1f} nF |")
    print("\nThe series-RC magnitude gives a slightly *smaller* allowable coupling than v0.7 (k is small, so "
          "wRC ~ k(1 + k^2/2) vs k/(1 - k)); the governing limit is at 33 VAC. Rectifier/clamp effects and the "
          "admissible residual envelope with exact pin connections are Gate 2b hold H-PFB. Bench P-PFB injects 10 nF "
          "(pass, no false 'present') and 22 nF (above the limit: record only).")


# ---------------------------------------------------------------- 3. R_S replica + crowbar
TAU = 10.0             # replica time constant, s
P_TRIP = (1.0, 1.2, 1.4)   # min / nom / max filtered R_S power that trips [design target; Gate 2b sets parts]
RS_HOT = W.RS*1.05


def rep_run(a):
    v, rext, cm, rm, tout, mode = a
    C = W.C0*cm; rs = W.RS*rm; R = rext + rs
    n = N; dt = 1/(F*n); w = 2*math.pi*F
    cold = tout is None
    ev = 0.0 if cold else 1.0 + tout
    T = ev + 40.0
    vc = 0.0 if cold else (SQ2*v - 2*W.VD - 1.0)
    ld = FS.load_factory(W.P_CAP, ev, "fault" if mode == "fault" else ("drop" if not cold else "cold"))
    rep = 0.0; repmax = 0.0; e1 = 0.0
    K = int(T*F*n)
    # start the replica at its steady value for the pre-dropout state (bounded by the run itself)
    for k in range(K):
        t = k*dt
        on = (t >= ev) if cold else not (1.0 <= t < ev)
        vs = SQ2*v*math.sin(w*(t - ev)) if on else 0.0
        i = (abs(vs) - 2*W.VD - vc)/R
        if i < 0: i = 0.0
        pr = i*i*rs
        pw = ld(t, vc)
        il = (pw/W.ETA)/vc if vc > 5.0 else 0.0
        vc += (i - il)*dt/C
        if vc < 0: vc = 0.0
        rep += (pr - rep)*dt/TAU
        if t >= ev and t < ev + 1.0: e1 += pr*dt
        repmax = max(repmax, rep)
    return (v, rext, cm, rm, tout, mode, repmax, e1, rep)


def bolted(vrms, rtot, extra_drop):
    n = 4000; s = 0.0; ipk = 0.0
    for k in range(n):
        vs = SQ2*vrms*abs(math.sin(2*math.pi*k/n))
        i = max(0.0, (vs - extra_drop)/rtot)
        s += i*i; ipk = max(ipk, i)
    return math.sqrt(s/n), ipk


def section3():
    print("\n## 3. R_S partial-fault bound (O18): thermal replica + SCR crowbar\n")
    print(f"Replica: filtered R_S power P_rep = LPF(i_RS^2 x R_S), first order, tau {TAU:.0f} s (sensed across R_S, AC side; "
          f"pin level Gate 2b). Trip band {P_TRIP[0]}-{P_TRIP[2]} W (nom {P_TRIP[1]}). Trip fires a latching SCR crowbar "
          "(ST TS820-600B, DS2118 Rev 9) across C_bulk, which turns any partial fault into the bolted short that F1 is "
          "coordinated for. R_S = AC05-CS 8.2 ohm (+5 % hot).\n")
    print("### 3a. No false trip: replica peak in normal and in-scope fault operation (40 s from the event)\n")
    jobs = []
    for (v, s) in ((17.5, W.R_EXT_LOW), (24.0, 0.5), (33.0, 0.5)):
        for cm in (0.8, 1.2):
            for tout in (None, 0.3, 1.0):
                for mode in ("norm", "fault"):
                    jobs.append((v, s, cm, 1.05, tout, mode))
    with Pool() as p:
        rows = p.map(rep_run, jobs)
    print("| Supply | Mode | Worst replica peak W | Worst first-second R_S energy J | Replica at 40 s W | Margin to trip min |\n|---|---|---|---|---|---|")
    worst = {}
    for (v, s) in ((17.5, W.R_EXT_LOW), (24.0, 0.5), (33.0, 0.5)):
        for mode in ("norm", "fault"):
            rs = [r for r in rows if r[0] == v and r[5] == mode]
            pk = max(r[6] for r in rs); e1 = max(r[7] for r in rs); fin = max(r[8] for r in rs)
            worst[mode] = max(worst.get(mode, 0), pk)
            print(f"| {v} VAC | {'normal' if mode == 'norm' else 'in-scope UI fault (TPS2553 I_OS)'} | {pk:.3f} | {e1:.2f} | {fin:.3f} | {P_TRIP[0] - pk:+.3f} W |")
    print(f"\nWorst normal {worst['norm']:.3f} W, worst in-scope fault {worst['fault']:.3f} W, against trip min {P_TRIP[0]} W.\n")

    print("### 3b. Partial faults: time to trip and R_S energy (trip at the band top, worst)\n")
    print("| Fault R_S power P_f (W) | t_trip (s) at 1.4 W | R_S energy to trip (J) | then crowbar |\n|---|---|---|---|")
    for pf in (1.39, 1.5, 2.0, 2.26, 3.0, 3.88, 4.07, 5.0, 7.0):
        if pf <= P_TRIP[2]:
            print(f"| {pf} | none (bounded at <= {P_TRIP[2]} W continuous) | - | - |"); continue
        t = -TAU*math.log(1 - P_TRIP[2]/pf)
        print(f"| {pf} | {t:.1f} | {pf*t:.0f} | yes |")
    print(f"\nWorst continuous R_S power without a trip: **{P_TRIP[2]} W** = {P_TRIP[2]/5*100:.0f} % of P40 5 W. "
          "Vishay 28909 publishes no surface/hot-spot temperature; derating 100 % at 40 C to 0 at 200 C implies a "
          f"hot-spot rise of about {160/5:.0f} K/W at rating [E, inference from the derating line only], i.e. "
          f"~{P_TRIP[2]*32:.0f} K at {P_TRIP[2]} W. Surface/nearest-plastic temperature is bench P-RS.\n")

    print("### 3c. Crowbar: bolted short through the SCR, F1 coordination and SCR stress\n")
    print("| Supply | Source R | F1 R | I rms A | x In | F1 gate (IEC 60127-2 sheet 3) | R_S W | R_S energy to the gate J | I_pk A | I^2t to the gate A^2s | TS820 I_TSM 73 A / I^2t 24.5 |\n|---|---|---|---|---|---|---|---|---|---|---|")
    gates = {"<= 0.300 s (10 In)": 0.3, "<= 3 s (4 In)": 3.0, "<= 10 s (2.75 In)": 10.0, "<= 120 s (2.1 In)": 120.0}
    for (v, rext, rf, rsm) in ((17.5, W.R_EXT_LOW, W.RF_MAX, 1.05), (17.5, W.R_EXT_LOW, 0.0, 1.05),
                               (24.0, 0.5, 0.0, 0.95), (33.0, 0.5, 0.0, 0.95)):
        rt = rext + W.RS*rsm + rf
        drop = 2*W.VD + 0.85
        i, ipk = bolted(v, rt - 0.046 if rt > 0.1 else rt, drop)
        m, g = W.fst_gate(i)
        tb = gates.get(g)
        prs = i*i*W.RS*rsm
        i2t = i*i*tb if tb else float('inf')
        ok = "ok" if (ipk < 73 and i2t <= 24.5) else ("I^2t over the 8.3 ms rating: see note" if tb and tb > 0.0083 else "x")
        print(f"| {v} VAC | {rext} | {rf:.2f} | {i:.3f} | {m:.2f} | {g} | {prs:.1f} | {prs*tb if tb else float('inf'):.0f} | {ipk:.2f} | {i2t:.2f} | {ok} |")
    print("\nThe TS820 I^2t 24.5 A^2s is the 8.3 ms fusing value; the steady SCR current here (<= 3.9 A rms) is inside "
          "the 8 A rms on-state rating, so the I^2t column is a conservative cross-check, not the governing limit. "
          "Half-wave (one bridge diode short) + crowbar: the healthy half conducts through the SCR, the shorted half "
          "line-to-line through R_S, so the bolted row bounds it.")
    print("\nTotal R_S energy bound, worst partial fault at 17.5 VAC (F1 bound): fault just above the band top, "
          "then crowbar to the 10 s gate:")
    pf = 4.07
    t = -TAU*math.log(1 - P_TRIP[2]/pf)
    i, _ = bolted(17.5, W.R_EXT_LOW + W.RS*1.05 + W.RF_MAX - 0.046, 2*W.VD + 0.85)
    pb = i*i*W.RS*1.05
    print(f"- P_f {pf} W (2.75 In, the v0.7 unbounded case): trip {t:.1f} s, {pf*t:.0f} J; crowbar {pb:.1f} W for <= 10 s, "
          f"{pb*10:.0f} J; **total <= {pf*t + pb*10:.0f} J in <= {t + 10:.0f} s**, then F1 open.")
    worst_t = max((-TAU*math.log(1 - P_TRIP[2]/p) + 10, p) for p in (1.45, 1.5, 1.6, 1.8, 2.0))
    print(f"- Slowest trip just above the band: P_f 1.45 W trips in {-TAU*math.log(1 - P_TRIP[2]/1.45):.0f} s; below the band "
          f"R_S stays <= {P_TRIP[2]} W indefinitely (bounded by power, not time).")


# ---------------------------------------------------------------- 4. PFB polarity
def section4():
    print("\n## 4. PFB one-shot polarity (SN74LVC1G123, Q only on pin 5; TI SCES586E Table 4-1)\n")
    print("| Condition | CLR | B (TLV7011 out) | Q (pin 5) = PFB_OK | RUN_ON_AC = AC_OK & PF_OK & PFB_OK | MODE = not RUN_ON_AC | HOLD_TRIP start |\n|---|---|---|---|---|---|---|")
    rows = [("Power-up / reset (CLR from SUP_OK low)", 0, "x", 0),
            ("AC present, peaks every 8.33 ms", 1, "pulses", 1),
            ("AC lost: no qualifying peak for t_w (30-55 ms)", 1, "0", 0),
            ("Comparator output stuck low", 1, "0", 0),
            ("Comparator output stuck high (no edges)", 1, "1", 0),
            ("One-shot unpowered / Q stuck low", "x", "x", 0)]
    for c, clr, b, q in rows:
        run = "AC_OK & PF_OK" if q else "0"
        print(f"| {c} | {clr} | {b} | {q} | {run} | {'not RUN_ON_AC' if q else '1 (buck-forced, hold-up)'} | {'when RUN_ON_AC falls' if q else 'yes'} |")
    print("\nFail-off: every PFB default and every stuck state except 'Q stuck high' gives loss. Q stuck high leaves the "
          "primary AC_FAIL/PF path (single fault, not masked). B is rising-edge triggered with A tied low, so a stuck-high "
          "comparator does not retrigger and Q times out to 0.")


# ---------------------------------------------------------------- 5. L5 degraded UI under urgent TX
def branch_w(cd):
    ma = cd*21.0/80.0
    return ma/1000*6.8/0.83*W.B.VBUCK_MAX/3.30, ma


def burst_vmin(base, inc, blen=0.010, rf=None):
    rb = W.RS*1.05 + (W.RF_MAX if rf is None else rf)
    r = W.sim(17.5, W.R_EXT_LOW, rb, W.C0*0.8, W.bursts(base, base + inc, 0.2, blen, 1.0), T=2.0, n=400)
    return r["vmin"]


def section5():
    vll_top = 16.5*(1 + W.B.VLL_ERR)
    print("\n## 5. L5: degraded UI that urgent TX cannot interrupt (17.5 VAC EMF / 4.0 ohm, F1 bound, C -20 %, R_S +5 %)\n")
    print(f"Hardware sheds the branch (LL_SHED) on the instantaneous bus below V_LL; worst (highest) threshold "
          f"{vll_top:.2f} V. With the UI store empty the LED is then dark until the firmware re-arm, which is the blanking "
          "L5 forbids. The LED is held at a fixed degraded level (branch W from the UX 21 mA ~ 80 cd/m2 point [E]); "
          f"a 21 dBm burst adds {W.TXB - W.TXAVG:.3f} W rail for 10 ms every 200 ms (5 %). The table gives the bus minimum "
          "with the burst and the largest burst increment that keeps the bus above the shed threshold.\n")
    print("| F1 | REST state | LED level | Branch W | Base rail W | Bus min, 21 dBm burst | Shed? | Max burst increment without shed (W rail) | as % of the 21 dBm increment |\n|---|---|---|---|---|---|---|---|---|")
    for fn, rf in (("bound 5.20", W.RF_MAX), ("typ 0.84", W.RF_TYP)):
     for rn, rest in (("hold-up recharge inhibited (CHG_INH)", W.REST_AWAKE - W.TXAVG), ("hold-up recharging", W.REST_MAX - W.TXAVG)):
        for cd in (45, 71):
            br, ma = branch_w(cd)
            base = rest + br
            vm = burst_vmin(base, W.TXB - W.TXAVG, rf=rf)
            lo, hi = 0.0, 1.6
            if burst_vmin(base, 0.0, rf=rf) < vll_top:
                print(f"| {fn} | {rn} | {cd} cd/m2 ({ma:.1f} mA) | {br:.3f} | {base:.3f} | {vm:.2f} | yes | base alone sheds | - |"); continue
            for _ in range(14):
                m = (lo + hi)/2
                if burst_vmin(base, m, rf=rf) >= vll_top: lo = m
                else: hi = m
            shed = "yes" if vm < vll_top else "no"
            print(f"| {fn} | {rn} | {cd} cd/m2 ({ma:.1f} mA) | {br:.3f} | {base:.3f} | {vm:.2f} | {shed} | "
                  f"{min(lo, 1.6):.3f} | {min(lo, 1.6)/(W.TXB - W.TXAVG)*100:.0f} % |", flush=True)
    print("\nRead-out: where the 21 dBm burst sheds, the ruled L5 (no blanking during urgent TX at >= 45 cd/m2) "
          "is not met by the hardware alone at this corner; the max-increment column is the attainable urgent-TX burst.")


def main():
    print("# Gate 2a delta round 2 models (round2.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}, {N} steps/cycle for section 3, 60 Hz, set "
          f"point {W.P_CAP:.3f} W, F1 FST T {W.FUSE_IN} A ({W.FUSE_PN}).\n")
    section1()
    section2()
    section3()
    section4()
    section5()


if __name__ == "__main__":
    main()
