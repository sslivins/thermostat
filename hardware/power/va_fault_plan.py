#!/usr/bin/env python3
"""H-VA-FAULT plan (issue #8, lead ruling #8 7679578140): option O2 numbers. PLAN ONLY, nothing here is applied.

O2 = an independent averaged over-current trip on the total buck current (own shunt R96 in series with R90 inside the
LMR38020 FB loop, own amplifier U118, own comparator U119 with an internal reference), a minimum off-time timer
(Q96 / C_HOLD / U120) and OC_OK into BRANCH_ON; plus the RILIM resize of U90 and the adopted panel/radar interlock.
Calculations, not measurements. Stdlib only. Imports buffer, rework, firstsec, cr3_radar (same bridge, loads,
PFB burden, estimator). Run with no arguments (the imported modules read sys.argv[1] as steps per cycle).

Sections:
 1 Parts, tolerance stack, trip window, divider and filter (E96)
 2 RILIM resize (backstop minimum above the normal branch need)
 3 Normal filtered peak (no nuisance trip): B10, radar AWAKE, D inrush, radar-peak stress
 4 Constant rail power for 5.1 VA (bisect) and untripped worst shapes at I_trip,max
 5 Trip time and off-time timer; fault cycling VA from 1 s (sweep of fault level)
 6 First second <= 17 VA with the fault (and the normal first second / D with the new I_OS)
 7 R_S replica: corrected pre-O2 value and with O2
 8 Rework section 4 state G at 17.5 VAC: reachability with O2 and the LL shed
 9 DU6 store draw per OC event
10 Cost delta with the frozen estimator
"""
import os
os.environ["PCAP"] = "1.30"
import csv
import math
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import buffer as BF          # noqa: E402
import rework as RW          # noqa: E402
import firstsec as FS        # noqa: E402
import cr3_radar as CR       # noqa: E402

N = RW.N
F = 60
SQ2 = math.sqrt(2)
VMIN, VMAX = BF.VBUCK_MIN, BF.VBUCK_MAX
P_CAP = RW.P_CAP
I_CAP = P_CAP / VMAX                       # throttle set point upper bound (A)
AW = CR.mw((CR.q_frame("Medium nominal") + CR.PEAK_MA * CR.T_HIB) / 0.2 + CR.I_HIB_A121 + CR.I_MCU_STOP + CR.I_STATIC)
P_RAD_PK = CR.mw(CR.PEAK_MA)               # radar island at peak (W)
REST = RW.REST_MAX + AW                    # non-branch rest, screen on, radar AWAKE window (W)
REST_RX = REST - RW.TXAVG + RW.RX          # continuous RX between bursts (W)
TXB, RX = RW.TXB, RW.RX
LIM1F, LIM2F, LIM2 = 17.0, 5.1, 3.25
LOWPK = 14.94                              # V rms-eq, LOWPK band max (contract HU12)
V_PF_LO = CR.V_PF_LO                       # V, latest PF trip 12.97 V (cr3_radar)
P_LED = 0.0986 / 0.816                     # W, store load with the backlight on (DU8: 0.0986 J per 816 ms)

# ---------------------------------------------------------------- parts (C = cited, E = estimate)
R96 = 0.020;  R96_TOL = 0.010 + 0.005      # WSLP1206R0200FEA 1 % + TCR bound 75 ppm/K x 65 K (E)
G = 100.0;    G_ERR = 0.010                # INA186A3 gain 100, gain error 1 % max (SBOS318B 7.5) (C)
VOS = 50e-6                                # INA186 VOS 50 uV max (SBOS318B 7.5) (C)
VIT = (0.490, 0.500, 0.510)                # TLV4041R5 VIT+ over -40..125 C (SNVSB04C 6.5) (C)
VITN = (0.4704, 0.4896)                    # TLV4041R5 VIT- over temperature (C)
R_DIV_TOL = 0.001                          # 0.1 % divider pair (ratio error <= 2 x 0.1 %)
C_F = 100e-9; C_F_TOL = 0.05               # GRM31C5C1H104JA01L C0G +-5 % (C0G: no bias / temperature term)
TAU_NOM = 0.030                            # s, filter target
T_D = 1.0e-3                               # s, comparator 360 ns + C_HOLD discharge <= 0.3 ms + gate + U90 off (E)
# minimum off-time timer: C_HOLD discharged on trip by Q96 (BSS138) through R_D, recharged by R_H from V_SYS
C_H = 10e-6;  C_H_LO, C_H_HI = 0.70, 1.25  # CL21B106KOQNNNE X7R +-10 %, temp +-15 %, aging -5 %; bias at <= 0.5 V small (E)
R_H = 453e3;  R_H_TOL = 0.01
I_LEAK = 1.0e-6                            # A, BSS138 off + MLCC + TLV4041 input leakage bound (E)
V_SYS = (3.200, 3.533)
R_D = 10.0; R_DSON = 3.5                   # ohm (BSS138 at VGS 3.2 V bound, E)
E96 = BF.E96


def e96(x):
    dec = 10 ** math.floor(math.log10(x))
    return min((m * d for d in (dec / 10, dec, dec * 10) for m in E96), key=lambda r: abs(r - x))


def trip_window(k):
    """(min, nom, max) of the trip current (A) for a divider ratio k at the comparator input."""
    lo = (VIT[0] / (k * (1 + 2 * R_DIV_TOL) * G * (1 + G_ERR)) - VOS) / (R96 * (1 + R96_TOL))
    no = (VIT[1] / (k * G)) / R96
    hi = (VIT[2] / (k * (1 - 2 * R_DIV_TOL) * G * (1 - G_ERR)) + VOS) / (R96 * (1 - R96_TOL))
    return lo, no, hi


def release_max(k):
    return (VITN[1] / (k * (1 - 2 * R_DIV_TOL) * G * (1 - G_ERR)) + VOS) / (R96 * (1 - R96_TOL))


# ---------------------------------------------------------------- generic bridge (same model as rework.sim)
def mk_load(spec):
    """spec = (pre_W, t_start, base_W, trains, ll) ; trains = [(amp_W, period, width, offset), ...]; train 0 is the
    branch (fault) train when ll is set: after V_bus < ll[0] it is removed (LL_SHED takes the branch off)."""
    pre, t0, base, trains, ll = spec
    state = {"shed": None}

    def f(t, vc):
        if t < t0:
            return pre
        if ll and state["shed"] is None and vc < ll:
            state["shed"] = t
        p = base
        for i, (a, per, w, off) in enumerate(trains):
            if i == 0 and state["shed"] is not None:
                continue
            if t >= off and ((t - off) % per) < w:
                p += a
        return p
    return f, state


def bridge(a):
    """a = (tag, vrms, rext, rb, C, spec, T, t_meas, vc0, outage). Returns the max 200 ms terminal VA from t_meas,
    min bus, min half-cycle terminal peak (rms-eq), longest run of half-cycles below LOWPK, R_S replica peak (tau
    10 s) and the LL shed time."""
    tag, vrms, rext, rb, C, spec, T, t_meas, vc0, outage = a
    ld, st = mk_load(spec)
    w = 2 * math.pi * F; dt = 1 / (F * N); R = rext + rb
    vc = (SQ2 * vrms - 2 * RW.VD - 1.0) if vc0 is None else vc0
    K = int(T * F * N); Wn = int(round(0.2 * F * N)); k0 = int(t_meas * F * N)
    ci = [0.0] * (K + 1); cv = [0.0] * (K + 1)
    vmin = 1e9; hp = 0.0; hpmin = 1e9; last = 1; run = 0; runmax = 0; rep = 0.0; repmax = 0.0; tpf = 0.0; npf = 0; below = False
    rs = RW.RS * 1.05                      # replica on R_S hot (round2 RS_HOT)
    for k in range(K):
        t = k * dt
        vs = SQ2 * vrms * math.sin(w * t)
        if outage and outage[0] <= t < outage[1]:
            vs = 0.0
        i = (abs(vs) - 2 * RW.VD - vc) / R
        if i < 0: i = 0.0
        vt = abs(vs) - i * rext
        ip = (vt - RW.V_PFB_D) / RW.R_PFB if vt > RW.V_PFB_D else 0.0
        it = i + ip
        pw = ld(t, vc)
        il = (pw / RW.ETA) / vc if vc > 5.0 else 0.0
        vc += (i - il) * dt / C
        if vc < 0: vc = 0.0
        ci[k + 1] = ci[k] + it * it; cv[k + 1] = cv[k] + vt * vt
        rep += (i * i * rs - rep) * dt / 10.0
        if rep > repmax: repmax = rep
        if k >= k0 and vc < vmin: vmin = vc
        if k >= k0:
            if vc < V_PF_LO:
                tpf += dt
                if not below: npf += 1
            below = vc < V_PF_LO
        sg = 1 if vs >= 0 else -1
        if sg != last:
            if k >= k0 and hp > 0:
                hpmin = min(hpmin, hp)
                if hp / SQ2 < LOWPK:
                    run += 1; runmax = max(runmax, run)
                else:
                    run = 0
            hp = 0.0; last = sg
        hp = max(hp, vt)
    va = 0.0
    for k in range(k0, K - Wn + 1):
        irms = math.sqrt((ci[k + Wn] - ci[k]) / Wn); vtr = math.sqrt((cv[k + Wn] - cv[k]) / Wn)
        if irms * vtr > va: va = irms * vtr
    return dict(tag=tag, va=va, vmin=vmin, vtpk=hpmin / SQ2, run=runmax, rep=repmax, shed=st["shed"], tpf=tpf, npf=npf)


def corners():
    for (v, s) in RW.SUP:
        for cm, rm in RW.CORN:
            yield v, s, cm, rm


def tx(off=1.0):
    return (TXB - RX, 0.2, 0.010, off)


# ---------------------------------------------------------------- 1. trip window
def filt_peak(wave, tau, T=2.0, dt=2e-5, t0=0.6):
    y = wave(0.0); m = 0.0; t = 0.0
    while t < T:
        y += (wave(t) - y) * dt / tau
        if t > t0 and y > m: m = y
        t += dt
    return m


def normal_waves(i_os_max):
    i_hold = (REST - RW.TXAVG + TXB) / VMIN              # burst, branch throttled to 0
    i_over = I_CAP + TXB / VMIN                           # first 3 ms of a burst, throttle not yet acting (tau max 3 ms)

    def mk(extra_rad, inrush):
        def wv(t):
            x = t % 0.2
            if x >= 0.010:
                return I_CAP
            r = extra_rad / VMIN
            v = (i_over if x < 0.003 else max(I_CAP, i_hold)) + r
            if inrush and x < 0.003 and 1.0 <= t < 1.2:
                v += i_os_max
            return v
        return wv
    return [("B10: cap + 10 ms 21 dBm burst per 200 ms, radar AWAKE window (throttle overshoot 3 ms)", mk(0.0, False)),
            ("D: B10 + U90 enable inrush I_OS max (new RILIM) 3 ms coincident with a burst", mk(0.0, True)),
            ("Stress: D + radar island at peak (0.311 W) through the whole burst", mk(P_RAD_PK, True))]


def main():
    print("# H-VA-FAULT plan numbers (va_fault_plan.py): option O2 + interlock, PLAN ONLY\n")
    print(f"Calculations, not measurements. {N} steps/cycle, 60 Hz, Python {sys.version.split()[0]}. Set point "
          f"{P_CAP:.2f} W (L1), I_CAP max {I_CAP * 1e3:.1f} mA at VBUCK {VMAX} V. Rest (screen on, hold-up recharge, radar "
          f"AWAKE window {AW * 1e3:.2f} mW) {REST:.4f} W; with continuous RX {REST_RX:.4f} W. Lead ruling #8 7679578140.\n")
    S = {}

    # ---- 2. RILIM first (I_OS max feeds the normal peak)
    i_need = P_CAP / VMAX - 0.5 * BF.REST_DARK / VMAX
    r_old = 76.8
    r_new = BF.pick_backstop(1.10 * i_need)
    ios_old = (BF.ios(r_old * 1.01)[0], BF.ios(r_old)[1], BF.ios(r_old * 0.99)[2])
    ios_new = (BF.ios(r_new * 1.01)[0], BF.ios(r_new)[1], BF.ios(r_new * 0.99)[2])
    I_OS_MAX = ios_new[2] / 1000
    P_OS_OLD, P_OS_NEW = RW.P_OS, I_OS_MAX * VMAX

    # ---- 1. trip window: choose k from the normal peak and the 5.1 VA constant
    print("## 1. Trip comparator: tolerance stack\n")
    print("| Term | Value | Source |\n|---|---|---|")
    for t, v, s in (("R96 20 mΩ (WSLP1206R0200FEA)", f"±{R96_TOL * 100:.1f} % (1 % + TCR 75 ppm/K × 65 K)", "Vishay WSLP datasheet [verify TCR]; E"),
                    ("U118 INA186A3 gain 100 V/V", f"±{G_ERR * 100:.1f} %", "SBOS318B §7.5 (C)"),
                    ("U118 V_OS", "±50 µV (±2.5 mA at R96)", "SBOS318B §7.5 (C)"),
                    ("Divider Rt/Rb 0.1 %", f"ratio ±{2 * R_DIV_TOL * 100:.1f} %", "E96 0.1 % thin film"),
                    ("U119 TLV4041R5 V_IT+", "0.490–0.510 V (−40…125 °C)", "SNVSB04C §6.5 (C)"),
                    ("U119 V_IT−", "0.4704–0.4896 V", "SNVSB04C §6.5 (C)"),
                    ("U119 input bias", "10 pA (×Rpar 0.3 MΩ = 3 µV, neglected)", "SNVSB04C (C)"),
                    ("C_F GRM31C5C1H104JA01L", "100 nF C0G ±5 %", "Murata (C)")):
        print(f"| {t} | {v} | {s} |")

    # normal peak with the nominal tau first (tau_min after the divider is chosen)
    waves = normal_waves(I_OS_MAX)

    # 4a. constant rail power for 5.1 VA
    with Pool() as p:
        pva = min(p.map(_bisect_corner, [(v, s, cm, rm) for v, s, cm, rm in corners()]))
    i_va = pva / VMAX

    # choose k: centre the stack between the stress peak (at tau_min) and the constant 5.1 VA current
    tau_min_guess = TAU_NOM * (1 - C_F_TOL) * 0.98
    pk_stress = filt_peak(waves[2][1], tau_min_guess)
    k_c = None
    best = None
    for k in [x / 10000 for x in range(3000, 6000)]:
        lo, no, hi = trip_window(k)
        m = min(lo / pk_stress, i_va / hi)
        if best is None or m > best:
            best, k_c = m, k
    rpar = TAU_NOM / C_F
    rt, rb = e96(rpar / k_c), e96(rpar / (1 - k_c))
    k = rb / (rt + rb)
    rpar = rt * rb / (rt + rb)
    tau = (rpar * C_F * (1 - C_F_TOL) * (1 - R_DIV_TOL), rpar * C_F, rpar * C_F * (1 + C_F_TOL) * (1 + R_DIV_TOL))
    itr = trip_window(k)
    irel = release_max(k)
    print(f"\nDivider (E96 0.1 %): **Rt {rt / 1e3:.0f} kΩ / Rb {rb / 1e3:.0f} kΩ** → k = {k:.4f}, R_par {rpar / 1e3:.1f} kΩ; "
          f"with C_F 100 nF: **τ {tau[0] * 1e3:.1f} / {tau[1] * 1e3:.1f} / {tau[2] * 1e3:.1f} ms** (min/nom/max). "
          f"Trip current **{itr[0] * 1e3:.0f} / {itr[1] * 1e3:.0f} / {itr[2] * 1e3:.0f} mA** (min/nom/max; stack "
          f"−{(1 - itr[0] / itr[1]) * 100:.2f} / +{(itr[2] / itr[1] - 1) * 100:.2f} %); release ≤ {irel * 1e3:.0f} mA. "
          f"INA output at the trip max {itr[2] * R96 * G:.2f} V (rail V_SYS ≥ 3.20 V).\n")
    S["OCP-DIV"] = f"{rt / 1e3:.0f} k / {rb / 1e3:.0f} k"
    S["OCP-TAU-MS"] = f"{tau[0] * 1e3:.1f} / {tau[1] * 1e3:.1f} / {tau[2] * 1e3:.1f}"
    S["OCP-TRIP-MA"] = f"{itr[0] * 1e3:.0f} / {itr[1] * 1e3:.0f} / {itr[2] * 1e3:.0f}"

    print("## 2. U90 RILIM resize (backstop minimum above the normal branch need)\n")
    print(f"Normal branch need at {P_CAP:.2f} W (buffer.py rule, I_CAP,max − 0.5 × dark rest): **{i_need * 1e3:.0f} mA**; "
          f"required I_OS,min ≥ 1.10 × need = {1.1 * i_need * 1e3:.0f} mA.\n")
    print("| RILIM | I_OS min / nom / max mA (R ±1 %) | min ≥ 1.10 × need? |\n|---|---|---|")
    print(f"| 76.8 k (now) | {ios_old[0]:.0f} / {ios_old[1]:.0f} / {ios_old[2]:.0f} | **no** ({ios_old[0] - i_need * 1e3:+.0f} mA to the need) |")
    print(f"| **{r_new} k (plan)** | **{ios_new[0]:.0f} / {ios_new[1]:.0f} / {ios_new[2]:.0f}** | yes ({ios_new[0] / (i_need * 1e3):.3f} × need) |")
    print(f"\nLargest E96 value that passes (buffer.py pick_backstop). The higher I_OS max raises the U90 enable inrush "
          f"(state D) from {P_OS_OLD:.3f} W to {P_OS_NEW:.3f} W for 3 ms; sections 3 and 6 use the new value. With O2 the "
          "backstop is no longer the in-scope fault bound; it stays as the short-circuit limit of the branch switch.\n")
    S["OCP-RILIM"] = f"{r_new} k: {ios_new[0]:.0f} / {ios_new[1]:.0f} / {ios_new[2]:.0f} mA (need {i_need * 1e3:.0f} mA)"

    print("## 3. No nuisance trip: normal filtered peak at τ min against the trip minimum\n")
    print("Filter y' = (i − y)/τ on the total buck current. Between bursts the throttle holds I_CAP max; during a burst "
          "the branch is throttled to 0 after ≤ 3 ms (throttle τ max), so the first 3 ms carry I_CAP + TX on top; FW-TX1 "
          "allows ≤ 10 ms TX in any sliding 200 ms window, so no two bursts are contiguous.\n")
    print("| Case | Filtered peak mA | Trip min mA | Margin |\n|---|---|---|---|")
    pk_all = 0.0
    for nm, wv in waves:
        pk = filt_peak(wv, tau[0])
        pk_all = max(pk_all, pk)
        print(f"| {nm} | {pk * 1e3:.1f} | {itr[0] * 1e3:.0f} | {(itr[0] / pk - 1) * 100:+.1f} % |")
    S["OCP-NORM-PK-MA"] = f"{pk_all * 1e3:.1f}"
    S["OCP-NORM-MARGIN"] = f"{(itr[0] / pk_all - 1) * 100:+.1f} %"
    print(f"\nWorst normal filtered peak **{pk_all * 1e3:.1f} mA** vs trip min **{itr[0] * 1e3:.0f} mA** "
          f"(**{(itr[0] / pk_all - 1) * 100:+.1f} %**). Steady screen-on load with continuous RX is "
          f"{REST_RX / VMIN * 1e3:.0f} mA (< I_CAP); the throttle bounds everything else.\n")

    # ---- 4. untripped shapes at I_trip,max (tau max lets the largest pulses through)
    print("## 4. Untripped worst shapes at the trip maximum (τ max)\n")
    print(f"Constant rail power for 5.1 VA (bisect, worst of 17.5–33 VAC × C ±20 % × R_S ±5 %, F1 0 Ω): **{pva:.3f} W** = "
          f"**{i_va * 1e3:.0f} mA** at {VMAX} V; trip max {itr[2] * 1e3:.0f} mA ({(i_va / itr[2] - 1) * 100:+.1f} %).\n")
    it = itr[2]; tmax = tau[2]
    dI = (TXB - RX) / VMIN

    def base_for(amp, per, w):
        return it - amp * (1 - math.exp(-w / tmax)) / (1 - math.exp(-per / tmax))
    shapes = []
    shapes.append(("U1 constant at I_trip,max", (it * VMAX, 0.0, it * VMAX, [], None)))
    b = base_for(dI, 0.2, 0.010)
    shapes.append(("U2 base + 10 ms 21 dBm burst / 200 ms (no throttle)", (b * VMAX, 0.0, b * VMAX, [(dI * VMAX, 0.2, 0.010, 1.0)], None)))
    b = base_for(dI, 0.020, 0.001)
    shapes.append(("U3 base + 1 ms burst / 20 ms", (b * VMAX, 0.0, b * VMAX, [(dI * VMAX, 0.020, 0.001, 1.0)], None)))
    lo_i = REST_RX / VMAX
    amp = (it - lo_i) * (1 - math.exp(-0.2 / tmax)) / (1 - math.exp(-0.05 / tmax))
    shapes.append(("U4 50 ms on / 150 ms off over the rest", (lo_i * VMAX, 0.0, lo_i * VMAX, [(amp * VMAX, 0.2, 0.050, 1.0)], None)))
    jobs = [(nm, v, s, RW.RS * rm, RW.C0 * cm, sp, 2.6, 1.0, None, None) for nm, sp in shapes for v, s, cm, rm in corners()]
    with Pool() as p:
        res = p.map(bridge, jobs, chunksize=2)
    print("| Shape | Worst VA from 1 s | ≤ 5.1? |\n|---|---|---|")
    u_worst = 0.0
    for nm, _ in shapes:
        va = max(r["va"] for r in res if r["tag"] == nm)
        u_worst = max(u_worst, va)
        print(f"| {nm} | {va:.3f} | {'yes' if va <= 5.1 else '**NO**'} |")
    S["OCP-VA-CONST"] = f"{pva:.3f} W / {i_va * 1e3:.0f} mA"
    S["OCP-UNTRIPPED-VA"] = f"{u_worst:.3f}"

    # ---- 5. trip time, timer, fault cycling
    print("\n## 5. Trip time, minimum off-time, fault cycling from 1 s\n")
    toff_min = R_H * (1 - R_H_TOL) * C_H * C_H_LO * math.log(V_SYS[1] / (V_SYS[1] - 0.490))
    vinf = V_SYS[0] - I_LEAK * R_H * (1 + R_H_TOL)
    toff_max = R_H * (1 + R_H_TOL) * C_H * C_H_HI * math.log(vinf / (vinf - 0.510))
    t_dis = (R_D + R_DSON) * C_H * C_H_HI * math.log(V_SYS[1] / VITN[0])
    print(f"Timer: C_HOLD 10 µF X7R (−30/+25 %), R_H {R_H / 1e3:.0f} kΩ 1 % from V_SYS 3.200–3.533 V, U120 TLV4041R5 at "
          f"0.49–0.51 V, leakage ≤ {I_LEAK * 1e6:.0f} µA: **T_off {toff_min:.2f}–{toff_max:.2f} s** after the trip releases. "
          f"Discharge through Q96 + R_D {R_D:.0f} Ω: ≤ {t_dis * 1e3:.2f} ms to V_IT− (the trip output stays high until the "
          "branch current has gone, so the discharge always completes). Power-up: C_HOLD starts at 0 V, so OC_OK = 0 for "
          f"T_off after V_SYS; U90 is already held off by the SHED preset (§17.8), so this only delays the first branch "
          f"enable to ≥ {toff_min:.2f} s (≤ {toff_max:.2f} s) after V_SYS.\n")
    S["OCP-TOFF-S"] = f"{toff_min:.2f}–{toff_max:.2f}"
    i0 = BF.REST_DARK / VMAX
    i_fmax = REST_RX / VMAX + I_OS_MAX
    print(f"Trip time t_trip = τ_max · ln((I_F − I0)/(I_F − I_trip,max)) + {T_D * 1e3:.0f} ms, from I0 = dark rest "
          f"{i0 * 1e3:.0f} mA (slowest start). Fault current I_F up to rest + I_OS max = **{i_fmax * 1e3:.0f} mA** "
          f"({i_fmax * VMAX:.3f} W). Cycle: fault for t_trip, then the shed rest (continuous RX, TX bursts) for T_off min; "
          "TX bursts on top throughout.\n")

    def ttrip(i_f):
        return tmax * math.log((i_f - i0) / (i_f - it)) + T_D
    levels = sorted([1.05, 1.10, 1.20, 1.50, i_fmax / it])
    cyc = []
    for f_ in levels:
        i_f = it * f_
        tt = ttrip(i_f)
        for var, toff in (("ii", toff_min), ("i-DU8", 0.100)):
            per = tt + toff
            for ph in (0.0, 0.05):
                st = 1.10 + ph
                sp = (P_CAP, st, REST_RX, [(i_f * VMAX - REST_RX, per, tt, st), tx(1.0)], None)
                cyc.append(((f_, var), tt, sp))
    jobs = [((f_v, tt), v, s, RW.RS * rm, RW.C0 * cm, sp, 2.6, 1.0, None, None)
            for f_v, tt, sp in cyc for v, s, cm, rm in corners()]
    with Pool() as p:
        res = p.map(bridge, jobs, chunksize=4)
    print("| I_F / I_trip,max | I_F mA | t_trip ms | Worst VA from 1 s, timer (ii) | ≤ 5.1? | Worst VA, DU8 spacing 100 ms (i) | ≤ 5.1? |")
    print("|---|---|---|---|---|---|---|")
    va_ii = 0.0; va_i = 0.0
    for f_ in levels:
        tt = ttrip(it * f_)
        a = max(r["va"] for r in res if r["tag"][0] == (f_, "ii"))
        b = max(r["va"] for r in res if r["tag"][0] == (f_, "i-DU8"))
        va_ii = max(va_ii, a); va_i = max(va_i, b)
        print(f"| {f_:.2f}{' (I_OS max)' if abs(f_ - i_fmax / it) < 1e-9 else ''} | {it * f_ * 1e3:.0f} | {tt * 1e3:.0f} | {a:.3f} | "
              f"{'yes' if a <= 5.1 else '**NO**'} | {b:.3f} | {'yes' if b <= 5.1 else '**NO**'} |")
    S["OCP-TTRIP-MS"] = f"{ttrip(i_fmax) * 1e3:.0f} (I_OS max) / {ttrip(it * 1.05) * 1e3:.0f} (1.05 x trip max)"
    S["OCP-VA-1S"] = f"{max(va_ii, u_worst):.3f}"
    S["OCP-VA-1S-I"] = f"{max(va_i, u_worst):.3f}"
    print(f"\nWorst single-fault VA from 1 s with O2 (untripped shapes and cycling, timer variant): **{max(va_ii, u_worst):.3f} VA ≤ 5.1**"
          f" (was 5.737 with the radar AWAKE). The DU8-spacing column is the literal (i) variant (OC_OK into LL_SHED PRE̅, "
          f"firmware re-arm after ≥ 100 ms CH1 qualification): {max(va_i, u_worst):.3f} VA.\n")

    # ---- 6. first second
    print("## 6. First second: fault ≤ 17 VA, normal ≤ 16 VA and D / from-1 s with the new I_OS\n")
    RW.P_OS = P_OS_NEW
    global _OC
    _OC = (i_fmax * VMAX, ttrip(i_fmax), toff_min)
    orig = FS.load_factory
    FS.load_factory = _oc_factory
    jobs = [(v, s, 1.2, 0.95, 0.0, ph, tout, "fault") for tout in (None, 0.3, 0.5, 1.0) for (v, s) in RW.SUP for ph in range(8)]
    jobs += [(v, s, 1.2, 0.95, 0.0, ph, tout, "norm") for tout in (None, 0.3, 0.5, 1.0, 2.0, 5.0) for (v, s) in RW.SUP for ph in range(8)]
    with Pool() as p:
        rows = p.map(FS.run, jobs, chunksize=4)
    FS.load_factory = orig
    f1 = max(r[8] for r in rows if r[7] == "fault"); f2 = max(r[10] for r in rows if r[7] == "fault")
    n1 = max(r[8] for r in rows if r[7] == "norm"); n2 = max(r[10] for r in rows if r[7] == "norm")
    print(f"- Fault from the event (cold start and 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases; "
          f"the fault is applied at the event, ignoring the power-up timer, which is conservative): first second "
          f"**{f1:.2f} VA ≤ {LIM1F}**, from 1 s **{f2:.3f} VA ≤ {LIM2F}**.")
    print(f"- Normal with the new I_OS max inrush ({P_OS_NEW:.3f} W, 3 ms at 0.25 s; cold and 0.3–5 s dropouts, same corners): "
          f"first second **{n1:.2f} VA ≤ {16.0}**, from 1 s **{n2:.3f} VA ≤ {LIM2}**.")
    jobs = [("D", P_CAP, v, s, cm, rm, ph, None) for v, s, cm, rm in corners() for ph in range(4)]
    with Pool() as p:
        d = max(r[8] for r in p.map(RW.job, jobs))
    print(f"- State D (B10 + U90 inrush at the new I_OS max, coincident with a burst), from 1 s: **{d:.3f} VA ≤ {LIM2}** "
          f"(was 3.217 at 76.8 k).\n")
    S["OCP-FS-FAULT-VA"] = f"{f1:.2f}"
    S["OCP-FS-NORM-VA"] = f"{n1:.2f} / {n2:.3f}"
    S["OCP-D-VA"] = f"{d:.3f}"

    # ---- 7. replica
    print("## 7. R_S thermal replica (round2 §3, τ 10 s, trip min 1.0 W): 40 s from the event\n")
    g_old = (P_CAP, 0.0, REST_RX + P_OS_OLD, [(TXB - RX, 0.2, 0.010, 0.0)], None)
    oc = (P_CAP, 0.0, REST_RX, [(i_fmax * VMAX - REST_RX, ttrip(i_fmax) + toff_min, ttrip(i_fmax), 0.0), (TXB - RX, 0.2, 0.010, 0.0)], None)
    u_sh = dict(shapes)
    jobs = []
    for (v, s) in ((17.5, RW.R_EXT_LOW), (24.0, 0.5), (33.0, 0.5)):
        for cm in (0.8, 1.2):
            for start, vc0, out in (("steady", None, None), ("cold", 0.0, None), ("0.3 s dropout", None, (0.5, 0.8))):
                for nm, sp in (("pre-O2 fault (G, corrected loads, I_OS 76.8 k)", g_old), ("O2 fault cycling (I_OS max, T_off min)", oc),
                               ("O2 untripped U1", u_sh["U1 constant at I_trip,max"]), ("O2 untripped U2", u_sh["U2 base + 10 ms 21 dBm burst / 200 ms (no throttle)"])):
                    jobs.append(((nm, v), v, s, RW.RS * 1.05, RW.C0 * cm, (sp[0], sp[1], sp[2], [(a, pe, w_, 0.0) for a, pe, w_, _ in sp[3]], None),
                                 40.0, 0.0, vc0, out))
    with Pool() as p:
        res = p.map(bridge, jobs, chunksize=1)
    print("| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |\n|---|---|---|---|---|")
    rep = {}
    for nm in ("pre-O2 fault (G, corrected loads, I_OS 76.8 k)", "O2 fault cycling (I_OS max, T_off min)", "O2 untripped U1", "O2 untripped U2"):
        vals = [max(r["rep"] for r in res if r["tag"] == (nm, v)) for v in (17.5, 24.0, 33.0)]
        rep[nm] = max(vals)
        print(f"| {nm} | " + " | ".join(f"{x:.3f}" for x in vals) + f" | {1.0 - max(vals):+.3f} W |")
    o2rep = max(rep[k] for k in rep if k.startswith("O2"))
    S["OCP-REP-PRE"] = f"{rep['pre-O2 fault (G, corrected loads, I_OS 76.8 k)']:.3f}"
    S["OCP-REP-O2"] = f"{o2rep:.3f}"
    print(f"\nCorrected pre-O2 replica peak {rep['pre-O2 fault (G, corrected loads, I_OS 76.8 k)']:.3f} W (round2.out 0.952 W "
          f"predates the r3 fault-load fix); with O2 the worst is **{o2rep:.3f} W**, margin **{1.0 - o2rep:+.3f} W** to the "
          "1.0 W trip minimum.\n")

    # ---- 8. state G
    print("## 8. Rework §4 state G at 17.5 VAC (4.0 Ω source, R_S +5 %, C −20 %): reachability with O2\n")
    print(f"From 1.0 s at the cap ({P_CAP} W), the load changes at 1.0 s. 'LL' = the branch train is removed when V_bus falls "
          f"below the V_LL band bottom {BF.VLL_LO:.2f} V (LL_SHED, instantaneous comparator, no foldback credit). LOWPK run = "
          "longest run of consecutive half-cycles whose terminal peak is below 14.94 V rms-eq (AC_OK falls after "
          f"{CR.T_LOWPK * 1e3:.2f} ms without a qualifying peak, i.e. a run of ≥ 3).\n")
    gl = [("G pre-O2 (I_OS 76.8 k, sustained)", (P_CAP, 1.0, REST_RX, [(P_OS_OLD, 1e9, 1e9, 1.0), tx(1.0)], None)),
          ("O2 untripped U1 (constant I_trip,max)", (P_CAP, 1.0, REST_RX, [(it * VMAX - REST_RX, 1e9, 1e9, 1.0)], None)),
          ("O2 untripped U2 (base + bursts)", (P_CAP, 1.0, REST_RX, [(u_sh["U2 base + 10 ms 21 dBm burst / 200 ms (no throttle)"][2] - REST_RX, 1e9, 1e9, 1.0), tx(1.0)], None)),
          ("O2 fault cycling (I_OS max)", (P_CAP, 1.0, REST_RX, [(i_fmax * VMAX - REST_RX, ttrip(i_fmax) + toff_min, ttrip(i_fmax), 1.0), tx(1.0)], None))]
    jobs = []
    for nm, sp in gl:
        for rfn, rf in (("typ", RW.RF_TYP), ("bound", RW.RF_MAX)):
            for ll in (None, BF.VLL_LO):
                jobs.append(((nm, rfn, ll is not None), 17.5, RW.R_EXT_LOW, RW.RS * 1.05 + rf, RW.C0 * 0.8,
                             (sp[0], sp[1], sp[2], sp[3], ll), 3.0, 1.0, None, None))
    with Pool() as p:
        res = p.map(bridge, jobs)
    print("| Load | F1 | LL shed modelled | Bus min V | Min terminal peak rms-eq | LOWPK run (half-cycles) | LL shed at (ms after onset) |")
    print("|---|---|---|---|---|---|---|")
    g_reach = []
    for r in res:
        nm, rfn, ll = r["tag"]
        sh = f"{(r['shed'] - 1.0) * 1e3:.1f}" if r["shed"] else "—"
        print(f"| {nm} | {rfn} | {'yes' if ll else 'no'} | {r['vmin']:.2f} | {r['vtpk']:.2f} | {r['run']} | {sh} |")
        if nm.startswith("O2") and ll and r["run"] >= 3:
            g_reach.append((nm, rfn))
    S["OCP-G"] = "unreachable" if not g_reach else "REACHABLE: " + "; ".join(f"{a} F1 {b}" for a, b in g_reach)
    print(f"\nResult: with O2 and the LL shed, a LOWPK run of ≥ 3 half-cycles under a UI-branch fault is "
          f"**{'not reached in any case (state G unreachable)' if not g_reach else 'reached: ' + S['OCP-G']}**.\n")

    # ---- 9. DU6
    print("## 9. DU6 / DU8 interaction\n")
    e_ev = (ttrip(i_fmax) + 0.016) * P_LED
    print(f"- OC_OK is in the LED permit (CTRL), so after a trip the LED draws nothing from the store; per event the store "
          f"carries the LED at most for t_trip + one 15 ms poll-watchdog bound: ≤ {e_ev * 1e3:.1f} mJ "
          f"({P_LED * 1e3:.0f} mW × {(ttrip(i_fmax) + 0.016) * 1e3:.0f} ms). FW-OC stops BL_EN after 3 events in 10 min: "
          f"≤ {3 * e_ev * 1e3:.1f} mJ per session against the 0.779 J DU6 reserve, which is unchanged.")
    print("- U90 off by OC_OK does not set SHED, so DU8 re-arm, HU5 and Q_CELL are untouched in variant (ii).\n")
    S["OCP-DU6-MJ"] = f"{3 * e_ev * 1e3:.1f}"

    # ---- 10. cost
    section_cost(S)

    print("\n## Summary keys\n")
    for k_, v_ in S.items():
        print(f"- {k_}: {v_}")


_OC = None


def _bisect_corner(a):
    v, s, cm, rm = a
    lo, hi = 1.2, 3.2
    for _ in range(12):
        m = (lo + hi) / 2
        r = bridge(("b", v, s, RW.RS * rm, RW.C0 * cm, (m, 0.0, m, [], None), 2.0, 1.0, None, None))
        if r["va"] <= 5.1: lo = m
        else: hi = m
    return lo


def _oc_factory(pcap, ev, mode):
    """firstsec load with the O2 fault: from the event the branch fault (rest + I_OS max, continuous RX, TX bursts)
    for t_trip, then the shed rest for T_off min, repeating."""
    p_f, tt, toff = _OC
    base = max(pcap, RW.REST_MAX - RW.TXAVG + RW.RX)
    peak = max(pcap, RW.REST_MAX - RW.TXAVG + RW.TXB)

    def f(t, vc):
        if t < ev:
            return RW.REST_MAX if mode != "cold" else 0.0
        x = (t - ev) % 0.2
        p = peak if x < 0.010 else base
        if ev + 0.25 <= t < ev + 0.253: p += RW.P_OS
        if mode == "fault":
            y = (t - ev) % (tt + toff)
            burst = (TXB - RX) if x < 0.010 else 0.0
            p = (p_f + burst) if y < tt else max(REST_RX + burst, 0.0)
        return p
    return f


NEW = [  # ref, mpn, mfr, block, package, p10, src10, p100, src100, variant, joints
    ("OC1", "R96", "WSLP1206R0200FEA", "Vishay", "O2 trip shunt 20 mohm 1 % (series with R90)", "1206", 0.3426, "jlc", 0.2686, "jlc", "e", 2),
    ("OC2", "U118", "INA186A3IDCKR", "TI", "O2 trip current-sense amplifier", "SC-70-6", 0.6192, "jlc", 0.5457, "jlc", "e", 6),
    ("OC3", "U119,U120", "TLV4041R5DBVR", "TI", "O2 trip comparator and off-time comparator (0.5 V internal ref)", "SOT-23-5", 1.3314, "jlc", 1.0358, "jlc", "e", 10),
    ("OC4", "Q96", "BSS138", "onsemi", "O2 C_HOLD discharge", "SOT-23", 0.0713, "jlc", 0.0587, "jlc", "e", 3),
    ("OC5", "C96", "GRM31C5C1H104JA01L", "Murata", "O2 filter C_F 100 nF C0G 5 %", "1206", 0.2069, "jlc", 0.1552, "jlc", "e", 2),
    ("OC6", "C97", "CL21B106KOQNNNE", "Samsung", "O2 C_HOLD 10 uF X7R", "0805", 0.0399, "jlc", 0.0313, "jlc", "e", 2),
    ("OC7", "R97,R98", "RT0603BRD07 (E96 0.1 %)", "Yageo", "O2 divider Rt/Rb 0.1 %", "0603", 0.0389, "jlc", 0.0389, "jlc", "e", 4),
    ("OC8", "D96", "BAT54WS", "various", "interlock diode-AND OC_OK onto BL_PERMIT", "SOD-323", 0.0127, "jlc", 0.0127, "jlc", "all", 2),
    ("OC9", "MISC32", "R_H 453k 1 %, R_D 10R, BL_PERMIT 100k pull-up, 3 x 100 nF decap", "various", "O2/interlock passives", "0402/0603", 0.05, "est", 0.03, "est", "all", 12),
]
ADD_QTY = {"SN74LVC1G08DBVR": 1, "SN74LVC1G11DBVR": 1, "SN74HC165PWR": 1}
ADD_JOINTS = 5 + 6 + 16 + 2


def section_cost(S):
    print("## 10. Cost delta (frozen estimator bom_totals.py, variant e)\n")
    bt = CR._load_bt()
    rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    base, n0 = CR.allin(bt, rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    pat = [dict(r) for r in rows]
    for r in pat:
        if r["mpn"] in ADD_QTY:
            r["qty"] = str(int(r["qty"]) + ADD_QTY[r["mpn"]])
    tmpl = {k: "" for k in rows[0].keys()}
    joints = ADD_JOINTS
    for line, ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, var, j in NEW:
        r = dict(tmpl)
        q = len(ref.split(","))
        r.update({"line": line, "ref": ref, "qty": str(q), "variant": var, "block": blk, "mfr": mfr, "mpn": mpn,
                  "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100), "src100": s100})
        pat.append(r)
        joints += j
    new, n1 = CR.allin(bt, pat, "e", bt.SMT_JOINTS_PER_UNIT["e"] + joints, bt.THT_JOINTS_PER_UNIT)
    print(f"Added rows: {len(NEW)} (R96, U118, U119/U120, Q96, C96, C97, R97/R98, D96, passives); quantity +1 on SN74LVC1G08 "
          f"(BRANCH_ON third input), SN74LVC1G11 (LED CTRL = BL_EN ∧ PWM ∧ BL_PERMIT, replacing the uncounted AND2 of pin row 48) "
          f"and SN74HC165 (status byte 2); RILIM is a value change only. SMT joints +{joints}; unique extended parts "
          f"{n0} → {n1}.\n")
    print("| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |\n|---|---|---|---|")
    for q in bt.QTYS:
        print(f"| {q} | {base[q]:.2f} | {new[q]:.2f} | {new[q] - base[q]:+.2f} |")
    S["OCP-COST"] = " / ".join(f"{q}: {new[q] - base[q]:+.2f}" for q in bt.QTYS)
    S["OCP-BASE"] = " / ".join(f"{base[q]:.2f}" for q in bt.QTYS)


if __name__ == "__main__":
    main()
