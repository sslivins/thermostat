"""Gate 2a delta round 2 (parts-selection v0.8 section 18). Calculations, not measurements.

Sections
 1. Hold-up admission / continue / off thresholds on TRUE cell OCV (#3-3, lead 7639627513).
 2. PFB C-open residual with the series-RC magnitude (#3-1).
 3. R_S partial-fault bound (O18): electronic thermal replica + SCR crowbar into the F1 coordination.
 4. One-shot polarity / fail-off truth (#3-1) as a checked table.
 5. L5 degraded UI under urgent TX (burst increment vs shed).
 6. L5 ruling (a) + (d): urgent-TX cap vs burst length from the ESP32-S31 v0.6 TX table, and the UI-store
    reserve through the worst-case shed and re-arm. R2ONLY=6 runs this section alone.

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


# ---------------------------------------------------------------- 6. L5 ruling (a) + (d)
# ESP32-S31 datasheet v0.6 (PRELIMINARY) section 5.5.1, Tables 5-5 / 5-6 / 5-8: peak TX current, 3.3 V, 25 C,
# 100 % duty. Rail W = mA x 3.3 V x 1.10 (envelope.py TX_mA allowance).
S31_TX = (
    ("Wi-Fi", "802.11b 1 Mbps DSSS", 21, 377),
    ("Wi-Fi", "802.11g 54 Mbps OFDM", 18, 297),
    ("Wi-Fi", "802.11n HT20 MCS7", 18, 299),
    ("Wi-Fi", "802.11n HT40 MCS7", 17, 300),
    ("Wi-Fi", "802.11ax MCS9", 15, 265),
    ("BLE", "LE", 20, 340), ("BLE", "LE", 11, 225), ("BLE", "LE", 0, 160),
    ("802.15.4", "", 19, 310), ("802.15.4", "", 13, 230), ("802.15.4", "", 1, 170),
)
CD_DEG = 45                 # L5 floor, cd/m2 through the cover (UX)
ETA_B_RES = 0.80            # TPS61021A at ~1 V in, 0.1 A (sensitivity value of rework 9) [E: curves not read]
C_EOL, C_NEWMAX = 37.8, 60*1.3   # F: rework 9 EOL; new max (buffer.py cmax)
V_CUT_MAX = 1.02            # BUF_LOW cut-off max (rework 9)
E_VS = 0.020                # CH13 V_STORE measured-to-true error, divider 0.1 % + REF3125 + ADS7953 [E, Gate 2b #6-5 style budget]
E_RES_MIN = 0.50            # J, lead ruling (d): >= 0.5 J UI-store reserve
T_LLLOW = 0.010 + 2/60      # LL_OK low: burst + two line cycles for the valley to recover (base alone is above the band) [E]
T_QUAL, T_FW = 0.100, 0.150 # firmware: LL_OK high for 100 ms, then re-arm within 150 ms (FW-L5-REARM)
T_SHED_FW = T_LLLOW + T_QUAL + T_FW
T_SHED_BASIS = 1.0          # sizing basis per shed (4 x the firmware bound; the v0.7 "<= 1 s" statement)


def inc_of(mA): return mA/1000*3.3*1.10


def max_inc(base, blen, rf=None):
    vt = 16.5*(1 + W.B.VLL_ERR)
    if burst_vmin(base, 0.0, rf=rf) < vt:
        return 0.0
    lo, hi = 0.0, 1.6
    for _ in range(14):
        m = (lo + hi)/2
        if burst_vmin(base, m, blen=blen, rf=rf) >= vt: lo = m
        else: hi = m
    return lo


def dbm_at(radio, ma):
    pts = sorted((d, m) for r, mode, d, m in S31_TX if r == radio and not mode.startswith("802.11b"))
    best = None
    for (d0, m0), (d1, m1) in zip(pts, pts[1:]):
        if m0 <= ma:
            best = d0 + (min(ma, m1) - m0)*(d1 - d0)/(m1 - m0) if m1 > m0 else d1
    return best


def section6():
    vt = 16.5*(1 + W.B.VLL_ERR)
    br, ma45 = branch_w(CD_DEG)
    print("\n## 6. L5 ruling (a) + (d): urgent-TX cap constant and the UI-store reserve\n")
    print(f"Corner as section 5 (17.5 VAC EMF / 4.0 ohm, F1 bound {W.RF_MAX:.2f} ohm, C -20 %, R_S +5 %, shed at the band "
          f"top {vt:.2f} V). Degraded session: hold-up recharge inhibited (CHG_INH held, ruling (a)), LED fixed at {CD_DEG} cd/m2 "
          f"({ma45:.1f} mA, branch {br:.3f} W). The burst increment is the FULL TX rail power TX_mA(I) = I x 3.3 x 1.10 "
          "(section 5 subtracted TXAVG once more; this section does not). Bursts repeat every 200 ms.\n")
    print("### 6a. Largest TX current with no shed vs burst length\n")
    print("| Burst length | Duty | LED level | Max increment W | Max TX current mA (3.3 V, typ, +10 % in the W) |\n|---|---|---|---|---|")
    base45 = W.REST_AWAKE - W.TXAVG + br
    res = {}
    for cd in (CD_DEG, 71):
        b = W.REST_AWAKE - W.TXAVG + branch_w(cd)[0]
        for blen in (0.0025, 0.005, 0.010, 0.020, 0.050, 0.200):
            m = max_inc(b, blen)
            res[(cd, blen)] = m
            ge = ">= " if m >= 1.599 else ""
            print(f"| {'continuous' if blen >= 0.2 else f'{blen*1000:g} ms'} | {min(1, blen/0.2)*100:.1f} % | {cd} cd/m2 | {ge}{m:.3f} | {ge}{m/3.63*1000:.0f} |", flush=True)
    i10 = res[(CD_DEG, 0.010)]/3.63*1000
    icont = res[(CD_DEG, 0.200)]/3.63*1000
    print("\n### 6b. ESP32-S31 datasheet rows against the 10 ms and continuous limits (45 cd/m2, CHG_INH)\n")
    print("| Radio | Mode | dBm | Peak mA (DS v0.6) | Increment W | Bus min 10 ms V | No shed 10 ms? | Bus min continuous V | No shed continuous? |\n|---|---|---|---|---|---|---|---|---|")
    for r, mode, d, mA in S31_TX:
        inc = inc_of(mA)
        v10 = burst_vmin(base45, inc)
        vc = burst_vmin(base45, inc, blen=0.200)
        print(f"| {r} | {mode} | {d} | {mA} | {inc:.3f} | {v10:.2f} | {'yes' if v10 >= vt else '**NO**'} | {vc:.2f} | {'yes' if vc >= vt else '**NO**'} |", flush=True)
    print("\n### 6c. Highest level with no shed (linear interpolation between datasheet rows [E])\n")
    print("| Radio | 10 ms bursts | Continuous |\n|---|---|---|")
    caps = {}
    for r in ("Wi-Fi", "BLE", "802.15.4"):
        a, c = dbm_at(r, i10), dbm_at(r, icont)
        caps[r] = (a, c)
        fmt = lambda x: "none (below the lowest row)" if x is None else f"{x:.1f} dBm"
        print(f"| {r}{' (OFDM rows; 802.11b excluded)' if r == 'Wi-Fi' else ''} | {fmt(a)} | {fmt(c)} |")
    print(f"\nMax current: {i10:.0f} mA (10 ms) and {icont:.0f} mA (continuous). 802.11b at 21 dBm ({inc_of(377):.3f} W) "
          "has no datasheet row below 21 dBm, so its current at a capped level is unknown.")

    print("\n### 6d. UI-store reserve through the worst-case shed and re-arm\n")
    p_led = ma45/1000*6.8/0.83
    p_st = p_led/ETA_B_RES
    e_shed_fw = p_st*T_SHED_FW
    e_shed = p_st*T_SHED_BASIS
    v_true = math.sqrt(V_CUT_MAX**2 + 2*E_RES_MIN/C_EOL)
    v_ent = math.ceil((v_true + E_VS)*100)/100
    e_min = 0.5*C_EOL*((v_ent - E_VS)**2 - V_CUT_MAX**2)
    e_max = 0.5*C_NEWMAX*((v_ent + E_VS)**2 - 1.00**2)
    i_st = p_st/V_CUT_MAX
    esr = i_st**2*0.036
    print(f"- LED at {CD_DEG} cd/m2: {ma45:.1f} mA x 6.8 V / 0.83 = {p_led:.4f} W at V_BR; from the store through the "
          f"boost at eta {ETA_B_RES}: **{p_st:.4f} W** ({i_st*1000:.0f} mA at {V_CUT_MAX} V; ESR loss {esr*1000:.2f} mW at 36 mOhm).")
    print(f"- Shed timeline: LL_OK low <= {T_LLLOW*1000:.0f} ms (burst + 2 cycles [E]), firmware qualify {T_QUAL*1000:.0f} ms, "
          f"re-arm within {T_FW*1000:.0f} ms -> **{T_SHED_FW*1000:.0f} ms** (FW-L5-REARM); sizing basis {T_SHED_BASIS:.1f} s.")
    print(f"- Store energy per shed: {e_shed_fw:.3f} J (firmware bound), {e_shed:.3f} J (1 s basis).")
    print(f"- Reserve floor: 0.5 J above the cut-off at EOL C {C_EOL} F needs V_true >= {v_true:.4f} V. "
          f"Firmware entry threshold on CH13 (measured, +{E_VS*1000:.0f} mV error): **V_RES = {v_ent:.2f} V**.")
    print(f"- Reserve held at V_RES: **{e_min:.3f} J** min (EOL C, reads {E_VS*1000:.0f} mV high) to {e_max:.3f} J max (new C max, "
          f"reads low). Delivered at V_BR >= {e_min*ETA_B_RES:.3f} J. Covers **{e_min/e_shed:.1f} sheds** at the 1 s basis, "
          f"{e_min/e_shed_fw:.1f} at the firmware bound, with no recharge between them.")
    print(f"- Boost input at the floor {i_st*1000:.0f} mA << TPS61021A switch limit; input range 0.5-4.4 V (SLVSDM0) covers {V_CUT_MAX} V.")
    p, vv, v0 = W.qb4_eq(W.RS*1.05 + W.RF_MAX, 16.5, W.REST_AWAKE - W.TXAVG)
    cap_br = p - (W.REST_AWAKE - W.TXAVG)
    surplus = cap_br - br
    i_x = min(surplus/W.B.VBUCK_MAX, W.B.I_CHG[0])
    p_in = i_x*(v_ent - E_VS)*0.5
    print(f"- Reserve recharge between sheds (store at the floor, F1 bound, CHG_INH): equilibrium branch {cap_br:.3f} W, "
          f"LED {br:.3f} W, surplus {surplus:.3f} W -> charger {i_x*1000:.0f} mA (linear; I_CHG min {W.B.I_CHG[0]*1000:.0f} mA), "
          f"x 50 % pulse duty [E] -> {p_in:.3f} W into the store: one 1 s-basis shed refilled in **{e_shed/p_in:.1f} s**.")
    for ps, tx in ((1.232, 0.05), (1.30, 0.05)):
        imax = ps/W.B.VBUCK_MAX; e = W.B.throttle(ps)[3]; imin = imax/(1 + e)*(1 - e)
        rest = W.REST_AWAKE - W.TXAVG + tx*W.TXB
        brl = (imin - rest/W.B.VBUCK_MIN)*W.B.V_SUP_MIN
        nd = max(0.0, W.B.led_w(W.B.LED_FLOOR) - brl)
        e_res_true = 0.5*C_EOL*((v_ent + E_VS)**2 - V_CUT_MAX**2)
        print(f"- Design point A at {ps:.3f} W, {tx*100:.0f} % TX, EOL C, eta 0.80: net drain {nd:.3f} W; the session now ends at "
              f"V_RES (worst, reads low: {e_res_true:.3f} J held back) -> A shorter by **{e_res_true*0.80/nd:.1f} s**." if nd else
              f"- Design point A at {ps:.3f} W: no net drain.")
    print("\n### 6e. Ruled constants (lead, #3, option 1) checked at the corner, 10 ms bursts, 45 cd/m2, CHG_INH\n")
    print("| Constant | dBm | Current at the cap mA [E: interpolated between DS rows] | Increment W | Bus min V | Margin to 16.62 V | Current margin to the 10 ms limit |\n|---|---|---|---|---|---|---|")
    def ma_at(radio, dbm, rows):
        pts = sorted((d, m) for r, mode, d, m in S31_TX if r == radio and mode in rows)
        for (d0, m0), (d1, m1) in zip(pts, pts[1:]):
            if d0 <= dbm <= d1:
                return m0 + (dbm - d0)*(m1 - m0)/(d1 - d0)
        return None
    for name, radio, dbm, rows in (("TX_URGENT_MAX_DBM_WIFI (OFDM, HT20, 11b off)", "Wi-Fi", 17, ("802.11ax MCS9", "802.11g 54 Mbps OFDM")),
                                   ("TX_URGENT_MAX_DBM_154", "802.15.4", 17, ("",)),
                                   ("TX_URGENT_MAX_DBM_BLE", "BLE", 16, ("LE",)),
                                   ("fallback option 2 (all radios), BLE row", "BLE", 16, ("LE",)),
                                   ("Wi-Fi HT20 at 18 (datasheet row, upper check)", "Wi-Fi", 18, ("802.11n HT20 MCS7",))):
        mA = 299.0 if name.startswith("Wi-Fi HT20") else ma_at(radio, dbm, rows)
        inc = inc_of(mA)
        vm = burst_vmin(base45, inc)
        print(f"| {name} | {dbm} | {mA:.0f} | {inc:.3f} | {vm:.2f} | {vm - vt:+.3f} V | {(i10 - mA)/i10*100:+.1f} % |", flush=True)
    print("\nWi-Fi at 17 dBm interpolates between the 802.11ax MCS9 @ 15 and 802.11g @ 18 rows (mixed modes) [E]; "
          "P-QB4 measures the real peak current at each cap.")
    ok = all(c[0] is not None and c[0] >= 17 for c in caps.values())
    print(f"\nStop rule (cap below 17 dBm on the 10 ms basis): {'not triggered' if ok else '**TRIGGERED**'} "
          f"({', '.join(f'{k} {v[0]:.1f}' for k, v in caps.items())} dBm). Lead ruling on #3 after 7640528565: option 1, "
          "BLE 16 dBm exception accepted; fallback option 2 (16 dBm all radios) if the IDF APIs are missing.")


def main():
    if os.environ.get("R2ONLY") == "6":
        section6(); return
    print("# Gate 2a delta round 2 models (round2.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}, {N} steps/cycle for section 3, 60 Hz, set "
          f"point {W.P_CAP:.3f} W, F1 FST T {W.FUSE_IN} A ({W.FUSE_PN}).\n")
    section1()
    section2()
    section3()
    section4()
    section5()
    section6()


if __name__ == "__main__":
    main()
