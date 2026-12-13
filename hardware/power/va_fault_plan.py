#!/usr/bin/env python3
"""H-VA-FAULT plan rev 2 (issue #8; ruling #8 7679578140, review return #8 7680493133). PLAN ONLY, nothing applied.

O2 = an independent averaged over-current trip on the total VBUCK current (R96 shunt outside the LMR38020 FB loop,
U118 amplifier, C_F filter, U119 comparator), a latched trip with a minimum off-time (U124 flip-flop, C_T timer, U120,
Q97 discharge, Q98 TRIP-qualified clear), OC_OK into BRANCH_ON' and the LED permit; the RILIM resize of U90; the
adopted backlight interlock on the option E BL_EN_out AND3 spare input; and the UI lock (UI_ALLOW) that keeps a
display-branch fault from holding SHED. Calculations, not measurements. Stdlib only. Imports buffer, rework, firstsec,
cr3_radar (same bridge, loads, PFB burden, estimator). Run with no arguments.

Sections:
 1 Tolerance stack, divider, filter, trip/release window
 2 RILIM resize (backstop minimum above the normal branch need)
 3 Latch and off-time timer: T_off with signed leakage, discharge, re-trip spacing, power-up/brown-out/force
 4 Normal no-trip: filtered peak of legal overlaps at tau min (19 ms radar settling, TX, inrush), sensitivity
 5 Closed-loop fault envelope from 1 s: near-threshold sustained, slow trips, pulsed faults, extremal, retries,
   all 24 corners x 4 AC phases through the bridge
 6 First second with the closed-loop fault; normal first second, state D with the new I_OS
 7 R_S thermal replica
 8 State G and the heating path at 17.5 / 20 VAC: LL 16.33-16.62 V, DU8 re-arm, U90 t_off, with and without UI lock
 9 DU6 per-session bound
10 R96 drop against the downstream rail
11 Cost delta with the frozen estimator
"""
import os
os.environ["PCAP"] = "1.30"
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
I_CAP = P_CAP / VMAX
AW = CR.mw((CR.q_frame("Medium nominal") + CR.PEAK_MA * CR.T_HIB) / 0.2 + CR.I_HIB_A121 + CR.I_MCU_STOP + CR.I_STATIC)
P_RAD_PK = CR.mw(CR.PEAK_MA)               # radar island at peak (W)
REST = RW.REST_MAX + AW                    # non-branch rest, screen on, radar AWAKE window (W)
REST_RX = REST - RW.TXAVG + RW.RX          # continuous RX between bursts (W)
TXB, RX, TXAVG = RW.TXB, RW.RX, RW.TXAVG
LIM1F, LIM2F, LIM2 = 17.0, 5.1, 3.25
LOWPK = 14.94                              # V rms-eq, LOWPK band max (contract HU12)
V_PF_LO = CR.V_PF_LO
V_PF_MAX = 13.5 * 1.03                     # V, PF threshold max (13.5 V +3 %): the bus must stay above it
V_PFB = 8.37                               # V, PFB terminal-peak threshold min (contract PF backup)
V_LL = (16.33, 16.62)                      # V, operative LL band (contract low line; TLV7011 U78, REF3125)
V_REARM = 16.90                            # V, CC_V_BUS_REARM (DU8)
P_LED = 0.0986 / 0.816                     # W, store load with the backlight on (DU8 basis: 0.0986 J per 816 ms)

# ---------------------------------------------------------------- parts (C = cited, E = estimate)
R96 = 0.020;  R96_TOL = 0.010 + 0.005      # WSLP1206R0200FEA 1 % + TCR 75 ppm/K x 65 K (E)
G = 100.0;    G_ERR = 0.010                # INA186A3 gain 100, gain error 1 % max (SBOS318B 7.5) (C)
VOS = 50e-6                                # INA186 VOS 50 uV max (C)
VIT = (0.490, 0.500, 0.510)                # TLV4041R5 VIT+ (SNVSB04C 6.5) (C)
VITN = (0.4704, 0.4896)                    # TLV4041R5 VIT- (C)
R_DIV_TOL = 0.001
RT_DIV, RB_DIV = 715e3, 523e3              # rev-1 divider (E96 0.1 %), kept
C_F = 100e-9; C_F_TOL = 0.05               # C0G
T_D = 3.0e-3                               # s, trip to branch off: TLV4041 0.36 us + LVC gates + TPS2553 t_off <= 3 ms (SLVS841G)
T_ON = (0.0, 3.0e-3)                       # s, TPS2553 t_on 0..3 ms (0 used for VA: earliest re-enable)
# timer: C_T charged from U124 Q through R_T, discharged by Q97 + R_D while Q = 0 or forced
C_T = 10e-6;  C_T_LO, C_T_HI = 0.70, 1.25  # X7R +-10 %, temperature +-15 %, aging -5 % (E)
R_T = 453e3;  R_T_TOL = 0.01
I_LK_CHG = +0.10e-6                        # A, charge-aiding leakage bound (PCB surface from V_SYS) (E)
I_LK_DIS = -1.05e-6                        # A, discharge-aiding: BSS138 off (<= 1 uA at V_DS <= 0.6 V, <= 55 C) + MLCC (E)
V_SYS = (3.200, 3.533)                     # V (rail_e.out)
R_D = 10.0; R_DSON = 10.0                  # ohm; BSS138 R_DS(on) bound at V_GS 3.2 V (E [verify onsemi curve])
V_ZERO = 1e-3                              # V, "discharged" level
WDO_MAX = 1.84                             # s, TPS3430 WDO after the last kick (DU8)
POLL = 0.010; POLL_WD = 0.015              # s, 165 poll period; poll watchdog (DU8)


def trip_window(k):
    lo = (VIT[0] / (k * (1 + 2 * R_DIV_TOL) * G * (1 + G_ERR)) - VOS) / (R96 * (1 + R96_TOL))
    no = (VIT[1] / (k * G)) / R96
    hi = (VIT[2] / (k * (1 - 2 * R_DIV_TOL) * G * (1 - G_ERR)) + VOS) / (R96 * (1 - R96_TOL))
    return lo, no, hi


def release_window(k):
    lo = (VITN[0] / (k * (1 + 2 * R_DIV_TOL) * G * (1 + G_ERR)) - VOS) / (R96 * (1 + R96_TOL))
    hi = (VITN[1] / (k * (1 - 2 * R_DIV_TOL) * G * (1 - G_ERR)) + VOS) / (R96 * (1 - R96_TOL))
    return lo, hi


K_DIV = RB_DIV / (RT_DIV + RB_DIV)
RPAR = RT_DIV * RB_DIV / (RT_DIV + RB_DIV)
TAU = (RPAR * C_F * (1 - C_F_TOL) * (1 - R_DIV_TOL), RPAR * C_F, RPAR * C_F * (1 + C_F_TOL) * (1 + R_DIV_TOL))
ITR = trip_window(K_DIV)
IREL = release_window(K_DIV)
I_OS_MAX = None                            # set in main (RILIM)


# ---------------------------------------------------------------- closed-loop OC model (DC rail current)
class U90:
    """Branch switch: off T_D after EN falls, on T_ON after EN rises."""
    def __init__(self, ton=0.0):
        self.en = True; self.t = -1e9; self.on = True; self.ton = ton

    def update(self, t, en):
        if en != self.en:
            self.en = en; self.t = t
        self.on = ((t - self.t) < T_D) if not self.en else ((t - self.t) >= self.ton)


class OCL:
    """Filter y' = (i - y)/tau; comparator with hysteresis (trip / release as currents); latch Q set by TRIP or
    force; Q clears T_off after the latest set or force release, only while TRIP is low (Q98 source = TRIP)."""
    def __init__(self, thr, rel, tau, toff):
        self.thr, self.rel, self.tau, self.toff = thr, rel, tau, toff
        self.y = None; self.trip = False; self.Q = False; self.tq = 0.0; self.force = False
        self.n = 0; self.t1 = None; self.tl = None; self.ymax = 0.0

    def step(self, t, i):
        dt = 0.0 if self.tl is None else t - self.tl
        self.tl = t
        if self.y is None:
            self.y = i
        self.y += (i - self.y) * dt / self.tau
        self.ymax = max(self.ymax, self.y)
        if self.y >= self.thr:
            if not self.trip and not self.Q:
                self.n += 1
                if self.t1 is None: self.t1 = t
            self.trip = True
        elif self.y < self.rel:
            self.trip = False
        if (self.trip or self.force) and not self.Q:
            self.Q = True; self.tq = t
        if self.force:
            self.tq = t                    # timer held at 0 while forced
        elif self.Q and (t - self.tq) >= self.toff and not self.trip:
            self.Q = False


def rest_fn(spec):
    """spec = (pre_W, t_f, base_W, trains); trains = [(amp_W, period, width, offset)]"""
    pre, t_f, base, trains = spec

    def f(t):
        if t < t_f:
            return pre
        p = base
        for a, per, w, off in trains:
            if t >= off and ((t - off) % per) < w:
                p += a
        return p
    return f


def mk_oc(p):
    """Rail-power load with the closed-loop OC. p: rest (spec), fault (kind, args), t_f, oc (thr, rel, tau, toff),
    ton. Power = VMAX x current (largest power for a given sensed current)."""
    rf = rest_fn(p["rest"])
    oc = OCL(*p["oc"]); u = U90(p.get("ton", 0.0))
    kind, a = p["fault"]
    t_f = p["t_f"]; ios = p["ios"]
    st = {}

    def fault(t, ir):
        if t < t_f:
            return 0.0
        if kind == "const":
            return min(a, ios)
        if kind == "pwm":
            amp, per, w = a
            return min(amp, ios) if ((t - t_f) % per) < w else 0.0
        if kind == "bang":                 # extremal: full until the filter reaches the target, then hold
            tg = a
            return ios if (oc.y or 0.0) < tg else max(0.0, min(ios, tg - ir))
        return 0.0

    def f(t, vc):
        ir = rf(t) / VMAX
        ib = fault(t, ir)
        u.update(t, not oc.Q)
        i = ir + (ib if u.on else 0.0)
        oc.step(t, i)
        st["n"] = oc.n; st["t1"] = oc.t1; st["ymax"] = oc.ymax
        return i * VMAX
    return f, st


def mk_g(p):
    """Heating path under a display-branch fault: LL latch on the bus (V_LL), DU8 firmware re-arm (FW-L5-REARM) with
    the worst delays, the OC loop and, optionally, FW-UI-LOCK rev 2. Load: P_CAP before t_f, then rest + branch
    fault I_F whenever U90 conducts. FW-UI-LOCK rev 2 locks (UI_ALLOW low: latch forced, U90 off independent of
    SHED) at the first of: (a) a failed retry read-back (any cause); (b) a shed that starts <= 1 s after the
    previous shed's clean read-back, for the second time in a chain (recurrence); (c) the first valid poll with
    OC_OK = 0. The re-arm then continues with the branch off. The unlock trial (>= 30 s hold-off) is beyond the run."""
    rf = rest_fn(p["rest"])
    oc = OCL(*p["oc"]); u = U90(0.0)
    vll = p["vll"]; t_f = p["t_f"]; ib = p["ib"]; lock_en = p["lock"]
    st = dict(sheds=[], lock=None, why=None, pre_shed=False, rearm_fail=0, tpf=0.0, trips=0, open=None)
    s = dict(shed=False, ts=None, fw="run", tp=0.0, tch=0.0, qs=None, tpl=0.0, retry=0, tnext=0.0, locked=False,
             tclr=-1e9, chain=0, tl=None)

    def lock(t, why):
        if lock_en and not s["locked"]:
            s["locked"] = True; oc.force = True; st["lock"] = t; st["why"] = why

    def set_shed(t):
        if not s["shed"]:
            s["shed"] = True; s["ts"] = t
            if t < t_f: st["pre_shed"] = True

    def clear_shed(t, vc):
        if s["shed"] and vc >= vll:
            s["shed"] = False
            st["sheds"].append((s["ts"], t))

    def f(t, vc):
        dt = 0.0 if s["tl"] is None else t - s["tl"]
        s["tl"] = t
        if t >= t_f and vc < V_PF_MAX:
            st["tpf"] += dt
        if t >= 0.3 and vc < vll:          # LL_OK low presets the latch (PRE̅ wins over the clear)
            set_shed(t)
        # firmware
        if s["fw"] == "ch1" and t >= s["tch"]:
            if vc > V_REARM:
                if s["qs"] is None: s["qs"] = t
                elif t - s["qs"] >= 0.100:
                    s["fw"] = "pw"; s["tpl"] = t + 0.150
            else:
                s["qs"] = None
        if s["fw"] == "pw" and t >= s["tpl"]:
            clear_shed(t, vc); s["fw"] = "rb"; s["tp"] = t   # read back at the next poll
        if s["fw"] == "persist" and t >= s["tnext"]:
            clear_shed(t, vc); s["fw"] = "prb"; s["tpl"] = t; s["tp"] = t
        if t >= s["tp"] + POLL:
            s["tp"] = t
            if t >= t_f and oc.Q and not oc.force:
                lock(t, "c")
            if s["fw"] == "run" and s["shed"]:
                s["chain"] = s["chain"] + 1 if (t - s["tclr"]) <= 1.0 else 0
                if s["chain"] >= 2:
                    lock(t, "b")
                s["fw"] = "ch1"; s["tch"] = t + 0.080; s["qs"] = None; s["retry"] = 0
            elif s["fw"] == "rb":
                if not s["shed"]:
                    s["fw"] = "run"; s["tclr"] = t
                elif s["retry"] == 0:
                    s["retry"] = 1; s["fw"] = "ch1"; s["tch"] = t + 0.080; s["qs"] = None
                elif lock_en and not s["locked"]:
                    lock(t, "a")
                    s["retry"] = 0; s["fw"] = "ch1"; s["tch"] = t + 0.080; s["qs"] = None
                else:
                    st["rearm_fail"] += 1
                    s["fw"] = "persist"; s["tnext"] = t + 1.0
            elif s["fw"] == "prb":
                if not s["shed"]:
                    s["fw"] = "run"; s["tclr"] = t
                else:
                    s["fw"] = "persist"; s["tnext"] = s["tpl"] + 1.0
        if t < t_f:
            p_ = P_CAP
            u.update(t, not s["shed"])
            oc.step(t, p_ / VMAX)
            return p_
        ir = rf(t) / VMAX
        u.update(t, (not s["shed"]) and (not oc.Q))
        i = ir + (ib if u.on else 0.0)
        oc.step(t, i)
        st["trips"] = oc.n
        st["open"] = (s["ts"] if s["shed"] else None)
        return i * VMAX
    return f, st

# ---------------------------------------------------------------- bridge (same model as rework.sim)
def mk_tuple(spec):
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


def build(spec):
    if isinstance(spec, tuple) and spec and spec[0] == "oc":
        return mk_oc(spec[1])
    if isinstance(spec, tuple) and spec and spec[0] == "g":
        return mk_g(spec[1])
    return mk_tuple(spec)


def bridge(a):
    """a = (tag, vrms, rext, rb, C, spec, T, t_meas, vc0, outage, phase). Max 200 ms terminal VA from t_meas, min
    bus, min half-cycle terminal peak, longest run below LOWPK, R_S replica peak (tau 10 s) and the load state."""
    tag, vrms, rext, rb, C, spec, T, t_meas, vc0, outage = a[:10]
    phi = a[10] if len(a) > 10 else 0.0
    ld, st = build(spec)
    w = 2 * math.pi * F; dt = 1 / (F * N); R = rext + rb
    vc = (SQ2 * vrms - 2 * RW.VD - 1.0) if vc0 is None else vc0
    K = int(T * F * N); Wn = int(round(0.2 * F * N)); k0 = int(t_meas * F * N)
    ci = [0.0] * (K + 1); cv = [0.0] * (K + 1)
    vmin = 1e9; hp = 0.0; hpmin = 1e9; last = 1; run = 0; runmax = 0; rep = 0.0; repmax = 0.0
    rs = RW.RS * 1.05
    for k in range(K):
        t = k * dt
        vs = SQ2 * vrms * math.sin(w * t + phi)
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
    return dict(tag=tag, va=va, vmin=vmin, vtpk=hpmin / SQ2, run=runmax, rep=repmax, st=dict(st))


def corners():
    for (v, s) in RW.SUP:
        for cm, rm in RW.CORN:
            yield v, s, cm, rm


PH4 = [k * math.pi / 4 for k in range(4)]   # 4 AC phases over a half-cycle (the bridge is |v|)


# ---------------------------------------------------------------- sections helpers
def filt_peak(wave, tau, T=2.2, dt=2e-5, t0=0.6):
    y = wave(0.0); m = 0.0; t = 0.0
    while t < T:
        y += (wave(t) - y) * dt / tau
        if t > t0 and y > m: m = y
        t += dt
    return m


def normal_wave(pattern, tx_settle, rad_settle, inrush, rad_cont):
    """Total VBUCK current (A, at VMIN) in normal operation: the throttle holds I_CAP; during a TX block the first
    tx_settle carries the whole burst on top of I_CAP, then max(I_CAP, rest with the burst); a radar step of the
    island peak, unthrottled for rad_settle (P-CAP4-R <= 19 ms), coincident with each block start; the U90 enable
    inrush at I_OS max for 3 ms at t = 1.0 s coincident with a block (FW-TX1 forbids it; conservative)."""
    rad = P_RAD_PK if rad_cont else 0.0
    i_hold = (REST - TXAVG + TXB + rad) / VMIN
    i_idle = max(I_CAP, (REST + rad) / VMIN)

    def wv(t):
        x = t % 0.2
        i = i_idle
        for off, w in pattern:
            if off <= x < off + w:
                i = (I_CAP + TXB / VMIN) if (x - off) < tx_settle else max(I_CAP, i_hold)
            if off <= x < off + rad_settle and not rad_cont:
                i += P_RAD_PK / VMIN
        if inrush and 1.0 <= t < 1.003:
            i += I_OS_MAX
        return i
    return wv


def normal_rest(rad_cont):
    """Rest current (A, VMIN) with the branch off: continuous RX, a 10 ms 21 dBm burst per 200 ms, radar AWAKE
    window (or the island at peak continuously, stress)."""
    base = (REST_RX + (P_RAD_PK if rad_cont else 0.0)) / VMIN

    def wv(t):
        return base + ((TXB - RX) / VMIN if (t % 0.2) < 0.010 else 0.0)
    return wv


def t_off_bounds():
    """Minimum and maximum off-time from the latch set (C_T starts at 0 V)."""
    vq_hi = V_SYS[1]; vq_lo = V_SYS[0]
    rmin = R_T * (1 - R_T_TOL); rmax = R_T * (1 + R_T_TOL)
    cmin = C_T * C_T_LO; cmax = C_T * C_T_HI
    vinf_min = vq_hi + I_LK_CHG * rmin
    tmin = rmin * cmin * math.log(vinf_min / (vinf_min - VIT[0]))
    vinf_max = vq_lo + I_LK_DIS * rmax
    tmax = rmax * cmax * math.log(vinf_max / (vinf_max - VIT[2]))
    return tmin, tmax, vinf_min, vinf_max


def t_off_from(v0):
    rmin = R_T * (1 - R_T_TOL); cmin = C_T * C_T_LO
    vinf = V_SYS[1] + I_LK_CHG * rmin
    if v0 >= VIT[0]:
        return 0.0
    return rmin * cmin * math.log((vinf - v0) / (vinf - VIT[0]))


# ---------------------------------------------------------------- main
def main():
    global I_OS_MAX
    print("# H-VA-FAULT plan rev 2 numbers (va_fault_plan.py): O2 + interlock + UI lock, PLAN ONLY\n")
    print(f"Calculations, not measurements. {N} steps/cycle, 60 Hz, Python {sys.version.split()[0]}. Set point "
          f"{P_CAP:.2f} W, I_CAP max {I_CAP * 1e3:.1f} mA at VBUCK {VMAX} V. Rest (screen on, hold-up recharge, radar "
          f"AWAKE window {AW * 1e3:.2f} mW) {REST:.4f} W; with continuous RX {REST_RX:.4f} W; radar island peak "
          f"{P_RAD_PK:.3f} W. Review return #8 7680493133.\n")
    S = {}

    # ---- 2 first (I_OS max feeds everything)
    i_need = P_CAP / VMAX - 0.5 * BF.REST_DARK / VMAX
    r_new = BF.pick_backstop(1.10 * i_need)
    ios_old = (BF.ios(76.8 * 1.01)[0], BF.ios(76.8)[1], BF.ios(76.8 * 0.99)[2])
    ios_new = (BF.ios(r_new * 1.01)[0], BF.ios(r_new)[1], BF.ios(r_new * 0.99)[2])
    I_OS_MAX = ios_new[2] / 1000
    P_OS_NEW = I_OS_MAX * VMAX
    I_ABS = (REST_RX + (TXB - RX) + P_RAD_PK) / VMAX + I_OS_MAX     # largest sensed current with the fault

    print("## 1. Trip comparator: tolerance stack, divider, filter\n")
    print("| Term | Value | Source |\n|---|---|---|")
    for t, v, s in (("R96 20 mΩ (WSLP1206R0200FEA)", f"±{R96_TOL * 100:.1f} % (1 % + TCR 75 ppm/K × 65 K)", "Vishay WSLP [verify TCR]; E"),
                    ("U118 INA186A3 gain 100 V/V", f"±{G_ERR * 100:.1f} %; V_OS ±50 µV", "TI SBOS318B §7.5 (C)"),
                    ("Divider 715 k / 523 k 0.1 %", f"ratio ±{2 * R_DIV_TOL * 100:.1f} %", "E96 0.1 % thin film"),
                    ("U119 TLV4041R5 V_IT+ / V_IT−", "0.490–0.510 / 0.4704–0.4896 V (−40…125 °C)", "TI SNVSB04C §6.5 (C)"),
                    ("U119 hysteresis (spec bound)", f"{(VITN[0] - VIT[0]) * -1e3:.1f}…{(VIT[2] - VITN[1]) * 1e3:.1f} mV; typ 20 mV not credited", "SNVSB04C (C)"),
                    ("C_F GRM31C5C1H104JA01L", "100 nF C0G ±5 %", "Murata (C)")):
        print(f"| {t} | {v} | {s} |")
    print(f"\nk = {K_DIV:.4f}, R_par {RPAR / 1e3:.1f} kΩ: **τ {TAU[0] * 1e3:.1f} / {TAU[1] * 1e3:.1f} / {TAU[2] * 1e3:.1f} ms**. "
          f"Trip **{ITR[0] * 1e3:.0f} / {ITR[1] * 1e3:.0f} / {ITR[2] * 1e3:.0f} mA**; release window "
          f"{IREL[0] * 1e3:.0f}–{IREL[1] * 1e3:.0f} mA. The model uses a trip and release pair from the same part: trip max "
          f"{ITR[2] * 1e3:.0f} with release max {IREL[1] * 1e3:.0f} mA for VA (latest trip, earliest release); trip min "
          f"{ITR[0] * 1e3:.0f} for nuisance. Spec hysteresis can be ≈ 0: the latch, not the hysteresis, makes the trip "
          "one event.\n")
    S["OCP-DIV"] = "715 k / 523 k"
    S["OCP-TAU-MS"] = f"{TAU[0] * 1e3:.1f} / {TAU[1] * 1e3:.1f} / {TAU[2] * 1e3:.1f}"
    S["OCP-TRIP-MA"] = f"{ITR[0] * 1e3:.0f} / {ITR[1] * 1e3:.0f} / {ITR[2] * 1e3:.0f}"

    print("## 2. U90 RILIM resize\n")
    print(f"Normal branch need {i_need * 1e3:.0f} mA; required I_OS,min ≥ {1.1 * i_need * 1e3:.0f} mA.\n")
    print("| RILIM | I_OS min / nom / max mA | min ≥ 1.10 × need? |\n|---|---|---|")
    print(f"| 76.8 k (now) | {ios_old[0]:.0f} / {ios_old[1]:.0f} / {ios_old[2]:.0f} | **no** |")
    print(f"| **{r_new} k (plan)** | **{ios_new[0]:.0f} / {ios_new[1]:.0f} / {ios_new[2]:.0f}** | yes ({ios_new[0] / (i_need * 1e3):.3f} × need) |\n")
    print(f"Largest sensed current with a branch fault I_abs = rest with a 21 dBm burst and the radar island at peak + "
          f"I_OS max = **{I_ABS * 1e3:.0f} mA** ({I_ABS * VMAX:.3f} W).\n")
    S["OCP-RILIM"] = f"{r_new} k: {ios_new[0]:.0f} / {ios_new[1]:.0f} / {ios_new[2]:.0f} mA (need {i_need * 1e3:.0f} mA)"
    S["OCP-IABS-MA"] = f"{I_ABS * 1e3:.0f}"

    # ---- 3 timer
    print("## 3. Latch and minimum off-time\n")
    tmin, tmax, vi1, vi2 = t_off_bounds()
    rdis = R_D + R_DSON
    t_dis = rdis * C_T * C_T_HI * math.log((V_SYS[1] + 0.3) / V_ZERO)
    t_dis_vit = rdis * C_T * C_T_HI * math.log((V_SYS[1] + 0.3) / VITN[0])
    y0 = filt_peak(normal_rest(True), TAU[0])                            # highest filtered rest at the clear (branch off, stress)
    y0 = filt_peak(normal_rest(False), TAU[0])                           # legal: highest filtered rest at the clear
    y0s = filt_peak(normal_rest(True), TAU[0])                           # stress: radar island at peak continuously
    t_re = TAU[0] * math.log((I_ABS - y0) / (I_ABS - ITR[0]))
    t_res = TAU[0] * math.log((I_ABS - y0s) / (I_ABS - ITR[0])) if y0s < ITR[0] else 0.0
    tau_d = rdis * C_T * C_T_HI
    v_res = VIT[2] * math.exp(-t_res / tau_d)                            # C_T starts the clear at V_IT+ max
    t_off_res = t_off_from(v_res)
    i_rest_off = filt_peak(normal_rest(False), TAU[2]); i_rest_st = filt_peak(normal_rest(True), TAU[2])
    t_rel = TAU[2] * math.log((ITR[2] - i_rest_off) / (IREL[0] - i_rest_off)) if IREL[0] > i_rest_off else float("inf")
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| T_off min | **{tmin:.3f} s** | R_T −1 %, C_T −30 %, V_Q = V_SYS max 3.533 V, leakage +0.10 µA (charging), U120 V_IT+ min 0.490 V, C_T from 0 V |")
    print(f"| T_off max | **{tmax:.3f} s** | R_T +1 %, C_T +25 %, V_Q = V_SYS min 3.200 V, leakage −1.05 µA (discharging; V∞ {vi2:.3f} V), V_IT+ max 0.510 V |")
    print(f"| Discharge to 1 mV | ≤ {t_dis * 1e3:.2f} ms | R_D {R_D:.0f} Ω + R_DS(on) ≤ {R_DSON:.0f} Ω [E], C_T +25 %, from V_SYS max + 0.3 V |")
    print(f"| Discharge below V_IT− (U120 output low, clear released) | ≤ {t_dis_vit * 1e3:.2f} ms | same |")
    print(f"| Fastest re-trip after a clear | ≥ **{t_re * 1e3:.1f} ms** | τ min, from the highest rest {y0 * 1e3:.0f} mA, at I_abs {I_ABS * 1e3:.0f} mA, trip min |")
    print(f"| TRIP release after the branch goes off | ≤ {t_rel * 1e3:.0f} ms ≪ T_off min | τ max, from the trip max to the release min {IREL[0] * 1e3:.0f} mA; filtered rest with the branch off (RX + 21 dBm bursts, radar AWAKE) peaks at {i_rest_off * 1e3:.0f} mA (stress, radar at peak continuously: {i_rest_st * 1e3:.0f} mA) |")
    print(f"| Fastest re-trip, stress (radar island at peak continuously) | ≥ {t_res * 1e3:.2f} ms | from {y0s * 1e3:.0f} mA; C_T residual ≤ {v_res * 1e3:.2f} mV (from V_IT+ max, τ_d {tau_d * 1e3:.2f} ms), next T_off ≥ {t_off_res:.3f} s |")
    print(f"\nAt the clear C_T sits at V_IT+ (≤ 0.510 V), not at V_SYS. The legal re-trip spacing ({t_re * 1e3:.1f} ms) is "
          f"{t_re / tau_d:.0f} discharge time constants, so the next T_off starts from ≈ 0 V; even the stress re-trip "
          f"({t_res * 1e3:.2f} ms) leaves ≤ {v_res * 1e3:.2f} mV and T_off ≥ {t_off_res:.3f} s. The rest with the branch off "
          f"(filtered peak {i_rest_off * 1e3:.0f} mA) is below the release minimum ({IREL[0] * 1e3:.0f} mA), so TRIP always falls and "
          "the clear is never blocked. A residual start voltage v0 shortens T_off: T_off(v0) at v0 = 0.1 / 0.2 / 0.3 V = "
          + " / ".join(f"{t_off_from(v):.3f}" for v in (0.1, 0.2, 0.3)) + " s; any v0 (down to T_off = 0, e.g. U120 stuck "
          "high) is covered by the retry cases of §5, which use T_off = 0 as a fault variant.\n")
    S["OCP-TOFF-S"] = f"{tmin:.2f}–{tmax:.2f}"
    S["OCP-TDIS-MS"] = f"{t_dis * 1e3:.2f}"
    S["OCP-TRE-MS"] = f"{t_re * 1e3:.1f} (stress {t_res * 1e3:.2f}, residual ≤ {v_res * 1e3:.2f} mV, T_off ≥ {t_off_res:.3f} s)"

    # ---- 4 normal no-trip
    print("## 4. No nuisance trip: filtered peak at τ min against the trip minimum\n")
    cases = [
        ("N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms", [(0.0, 0.010)], 0.003, 0.0, False, False),
        ("N2 N1 + U90 enable inrush I_OS max 3 ms coincident", [(0.0, 0.010)], 0.003, 0.0, True, False),
        ("N3 N2 + radar step 88 mA unthrottled 19 ms at each block", [(0.0, 0.010)], 0.003, 0.019, True, False),
        ("N4 DU3 6 + 4 ms at 95 ms + radar 19 ms + inrush", [(0.0, 0.006), (0.095, 0.004)], 0.003, 0.019, True, False),
        ("N5 DU3 2 × 5 ms at 50 ms + radar 19 ms + inrush", [(0.0, 0.005), (0.050, 0.005)], 0.003, 0.019, True, False),
        ("S1 sensitivity: N3 with every throttle settle 19 ms", [(0.0, 0.010)], 0.019, 0.019, True, False),
        ("S2 stress: radar at peak continuously (illegal overlap) + N2", [(0.0, 0.010)], 0.003, 0.0, True, True),
        ("S3 stress: S2 with every throttle settle 19 ms", [(0.0, 0.010)], 0.019, 0.0, True, True)]
    print("| Case | Filtered peak mA | Trip min mA | Margin |\n|---|---|---|---|")
    pk_leg = 0.0; pk_all = 0.0
    for nm, pat, txs, rs_, inr, rc in cases:
        pk = filt_peak(normal_wave(pat, txs, rs_, inr, rc), TAU[0])
        if nm.startswith("N"): pk_leg = max(pk_leg, pk)
        pk_all = max(pk_all, pk)
        print(f"| {nm} | {pk * 1e3:.1f} | {ITR[0] * 1e3:.0f} | {(ITR[0] / pk - 1) * 100:+.1f} % |")
    S["OCP-NORM-PK-MA"] = f"{pk_leg * 1e3:.1f}"
    S["OCP-NORM-MARGIN"] = f"{(ITR[0] / pk_leg - 1) * 100:+.1f} %"
    S["OCP-STRESS-PK-MA"] = f"{pk_all * 1e3:.1f}"
    print(f"\nWorst legal normal peak **{pk_leg * 1e3:.1f} mA**, margin **{(ITR[0] / pk_leg - 1) * 100:+.1f} %**; worst "
          f"including the sensitivity and stress rows {pk_all * 1e3:.1f} mA ({(ITR[0] / pk_all - 1) * 100:+.1f} %).\n")

    # ---- 5 closed-loop fault envelope
    print("## 5. Closed-loop single-fault envelope from 1 s\n")
    toff_min = tmin
    ocp = (ITR[2], IREL[1], TAU[2], toff_min)        # latest trip, earliest release, slowest filter, shortest off
    burst = (TXB - RX, 0.2, 0.010)
    rests = {"RX": (REST_RX, []), "TX": (REST_RX, [burst]), "TX+RAD": (REST_RX + P_RAD_PK, [burst])}

    def rest_spec(key, t_f, pre=None):
        b, tr = rests[key]
        return (b if pre is None else pre, t_f, b, [(a, per, w, t_f) for a, per, w in tr])

    def dc_run(p, T=3.2, dt=1 / (F * N)):
        f, st = mk_oc(p)
        t = 0.0
        while t < T:
            f(t, 20.0); t += dt
        return st

    def bis_const(key, target, kind="const", pwm=None):
        lo, hi = 0.0, (I_OS_MAX if kind == "const" else pwm)
        for _ in range(22):
            m = (lo + hi) / 2
            fa = ("const", m) if kind == "const" else ("pwm", (I_OS_MAX, pwm, m))
            p = dict(rest=rest_spec(key, 1.0), fault=fa, t_f=1.0, oc=(target, -1.0, TAU[2], 1e9), ios=I_OS_MAX)
            st = dc_run(p)
            if st["n"] == 0: lo = m
            else: hi = m
        return lo
    shapes = []
    for key in rests:
        b = bis_const(key, ITR[2])
        shapes.append((f"near: constant just under the trip max, rest {key}", key, ("const", b * 0.9999)))
    lvl = [1.002, 1.005, 1.01, 1.02, 1.05, 1.10, 1.20, 1.50]
    for key in rests:
        ir_mean = (rests[key][0] + sum(a * w / per for a, per, w in rests[key][1])) / VMAX
        for fl in lvl:
            ib = fl * ITR[2] - ir_mean
            if 0 < ib < I_OS_MAX:
                shapes.append((f"slow: {fl:.3f} × trip max, rest {key}", key, ("const", ib)))
        shapes.append((f"hard: I_OS max, rest {key}", key, ("const", I_OS_MAX)))
    for per in (0.001, 0.005, 0.020, 0.050, 0.100, 0.200):
        for key in ("RX", "TX+RAD"):
            w = bis_const(key, ITR[2], "pwm", per)
            shapes.append((f"pulsed: I_OS max for {w * 1e3:.2f} ms every {per * 1e3:.0f} ms, rest {key}", key, ("pwm", (I_OS_MAX, per, w * 0.9999))))
    for key in ("RX", "TX+RAD"):
        shapes.append((f"extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest {key}", key,
                       ("bang", ITR[2] * 0.9999), BF.REST_DARK))
    variants = [("T_off min", toff_min, 0.0), ("T_off = 0 (U120 stuck high / C_T open / residual)", 0.0, 0.0)]
    jobs = []
    for sh in shapes:
        nm, key, fa = sh[0], sh[1], sh[2]
        pre = sh[3] if len(sh) > 3 else None
        for vn, toff, ton in variants:
            if vn != "T_off min" and not (nm.startswith("hard") or nm.startswith("slow: 1.002") or nm.startswith("slow: 1.020")):
                continue
            for ph_i, ph in enumerate(PH4):
                t_f = 1.0 + ph_i * 0.25 / F
                p = dict(rest=rest_spec(key, t_f, pre), fault=fa, t_f=t_f, oc=(ITR[2], IREL[1], TAU[2], toff),
                         ton=ton, ios=I_OS_MAX)
                for v, s, cm, rm in corners():
                    jobs.append(((nm, vn), v, s, RW.RS * rm, RW.C0 * cm, ("oc", p), 3.2, 1.0, None, None, ph))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=8)
    print(f"Closed loop (§ model): filter τ max {TAU[2] * 1e3:.1f} ms, trip max {ITR[2] * 1e3:.0f} mA, release max "
          f"{IREL[1] * 1e3:.0f} mA, latch, T_off min {toff_min:.3f} s from the set, clear only with TRIP low, branch off "
          f"{T_D * 1e3:.0f} ms after the set (TPS2553 t_off max), on at once after the clear (t_on 0, earliest). The radar "
          "island stays on through trips (the U117 clear is not credited). Bridge at the 24 corners (17.5–33 VAC × "
          "C ±20 % × R_S ±5 %) × 4 fault-onset phases; VA = max sliding 200 ms window from 1 s. "
          f"{len(jobs)} runs.\n")
    print("| Shape | Variant | Trips in 2.2 s | Worst VA from 1 s | ≤ 5.1? |\n|---|---|---|---|---|")
    worst = 0.0; worst_nm = ""
    seen = []
    for r in res:
        if r["tag"] not in seen: seen.append(r["tag"])
    fam = {}
    for tg in seen:
        rr = [r for r in res if r["tag"] == tg]
        va = max(r["va"] for r in rr); nt = max(r["st"].get("n", 0) for r in rr)
        if va > worst: worst, worst_nm = va, f"{tg[0]} ({tg[1]})"
        fam_k = tg[0].split(":")[0]
        fam[fam_k] = max(fam.get(fam_k, 0.0), va)
        print(f"| {tg[0]} | {tg[1]} | {nt} | {va:.3f} | {'yes' if va <= LIM2F else '**NO**'} |")
    S["OCP-VA-1S"] = f"{worst:.3f}"
    S["OCP-VA-1S-SHAPE"] = worst_nm
    print(f"\nWorst single-fault VA from 1 s: **{worst:.3f} VA** ({worst_nm}); by family: "
          + "; ".join(f"{k} {v:.3f}" for k, v in fam.items()) + ".\n")

    # ---- 6 first second
    print("## 6. First second with the closed-loop fault; normal first second and state D with the new I_OS\n")
    RW.P_OS = P_OS_NEW
    global _FSP
    orig = FS.load_factory
    FS.load_factory = _oc_factory
    rows = []
    for fsk in ("hard", "near", "extremal"):
        _FSP = dict(kind=fsk, b=[s_ for s_ in shapes if s_[0].startswith("near") and s_[1] == "TX+RAD"][0][2][1],
                    ios=I_OS_MAX, oc=ocp)
        jobs = [(v, s, 1.2, 0.95, 0.0, ph, tout, "fault") for tout in (None, 0.3, 0.5, 1.0) for (v, s) in RW.SUP for ph in range(8)]
        with Pool() as pool:
            rr = pool.map(FS.run, jobs, chunksize=4)
        rows.append((fsk, max(r[8] for r in rr), max(r[10] for r in rr)))
    FS.load_factory = orig
    jobs = [(v, s, 1.2, 0.95, 0.0, ph, tout, "norm") for tout in (None, 0.3, 0.5, 1.0, 2.0, 5.0) for (v, s) in RW.SUP for ph in range(8)]
    with Pool() as pool:
        nr = pool.map(FS.run, jobs, chunksize=4)
    n1 = max(r[8] for r in nr); n2 = max(r[10] for r in nr)
    print("| Fault from the event (cold, 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases) | First second | From 1 s |\n|---|---|---|")
    for fsk, a, b in rows:
        print(f"| {fsk} (closed loop, power-up force ignored) | {a:.2f} | {b:.3f} |")
    f1 = max(r[1] for r in rows); f2 = max(r[2] for r in rows)
    print(f"\nFault: first second **{f1:.2f} VA ≤ {LIM1F}**, from 1 s {f2:.3f} ≤ {LIM2F}. Normal with the new I_OS max "
          f"inrush: **{n1:.2f} ≤ 16** and **{n2:.3f} ≤ {LIM2}**.")
    jobs = [("D", P_CAP, v, s, cm, rm, ph, None) for v, s, cm, rm in corners() for ph in range(4)]
    with Pool() as pool:
        d = max(r[8] for r in pool.map(RW.job, jobs))
    print(f"State D from 1 s with the new I_OS max: **{d:.3f} VA ≤ {LIM2}**.\n")
    S["OCP-FS-FAULT-VA"] = f"{f1:.2f}"
    S["OCP-FS-NORM-VA"] = f"{n1:.2f} / {n2:.3f}"
    S["OCP-D-VA"] = f"{d:.3f}"

    # ---- 7 replica
    print("## 7. R_S thermal replica (τ 10 s, trip min 1.0 W), 40 s\n")
    pick = [s_ for s_ in shapes if s_[1] == "TX+RAD" and (s_[0].startswith("near") or s_[0].startswith("hard")
                                                          or s_[0].startswith("slow: 1.002") or s_[0].startswith("extremal"))]
    pick += [s_ for s_ in shapes if s_[0].startswith("pulsed") and "every 20 ms" in s_[0] and s_[1] == "TX+RAD"]
    g_old = (P_CAP, 0.0, REST_RX + ios_old[2] / 1000 * VMAX, [(TXB - RX, 0.2, 0.010, 0.0)], None)
    jobs = []
    for (v, s) in ((17.5, RW.R_EXT_LOW), (24.0, 0.5), (33.0, 0.5)):
        for cm in (0.8, 1.2):
            for st_, vc0, out in (("steady", None, None), ("cold", 0.0, None), ("0.3 s dropout", None, (0.5, 0.8))):
                jobs.append((("pre-O2 fault (I_OS 76.8 k, sustained)", v), v, s, RW.RS * 1.05, RW.C0 * cm, g_old, 40.0, 0.0, vc0, out))
                for sh in pick:
                    pre = sh[3] if len(sh) > 3 else None
                    p = dict(rest=rest_spec(sh[1], 0.0, pre), fault=sh[2], t_f=0.0, oc=ocp, ios=I_OS_MAX)
                    jobs.append(((sh[0], v), v, s, RW.RS * 1.05, RW.C0 * cm, ("oc", p), 40.0, 0.0, vc0, out))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=1)
    print("| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |\n|---|---|---|---|---|")
    rep = {}
    for nm in ["pre-O2 fault (I_OS 76.8 k, sustained)"] + [s_[0] for s_ in pick]:
        vals = [max(r["rep"] for r in res if r["tag"] == (nm, v)) for v in (17.5, 24.0, 33.0)]
        rep[nm] = max(vals)
        print(f"| {nm} | " + " | ".join(f"{x:.3f}" for x in vals) + f" | {1.0 - max(vals):+.3f} W |")
    o2rep = max(v for k, v in rep.items() if not k.startswith("pre-O2"))
    S["OCP-REP-PRE"] = f"{rep['pre-O2 fault (I_OS 76.8 k, sustained)']:.3f}"
    S["OCP-REP-O2"] = f"{o2rep:.3f}"
    print(f"\nWith O2 the worst replica peak is **{o2rep:.3f} W** (margin {1.0 - o2rep:+.3f} W).\n")

    # ---- 8 state G and heating path
    print("## 8. State G and the heating path (display-branch fault at low line)\n")
    print("Rework §4 state G (Q90 short or loop open, branch held at I_OS max) needs a sustained branch current above the "
          "trip; §5 shows O2 turns every such load into a latched retry, so the sustained G load is unreachable. This "
          "section covers the residual low-line effect: a branch fault that drags the bus into the LL band.\n")
    print(f"Bus model as rework.sim with the LL latch on V_bus at the band ends {V_LL[0]} / {V_LL[1]} V (preset while "
          f"V_bus < V_LL), U90 off {T_D * 1e3:.0f} ms after SHED or OC (t_off max), DU8 re-arm with the worst delays "
          f"(poll {POLL * 1e3:.0f} ms, first CH1 burst 80 ms, {V_REARM} V held 100 ms on every step (stricter than the "
          "burst samples), pulse 150 ms after qualification, read-back at the next poll, one retry, then the persistent "
          "path: one pulse per 1 s). Fault from 1.0 s: the branch draws I_F whenever U90 conducts; rest = continuous RX + "
          "21 dBm bursts (the rest is not reduced while shed: conservative for every row). **Baseline** = the same corner "
          "with no fault and today's firmware. **Lock** = FW-UI-LOCK rev 2: UI_ALLOW low at the first of (a) a failed "
          "retry read-back, (b) the second recurrence of a shed starting ≤ 1 s after the previous clean read-back, (c) "
          "the first valid poll with OC_OK = 0; the re-arm then continues with the branch off. Q_CELL can close only "
          "while SHED = 0 (HU13 case e); HU5 needs ≥ 100 ms closed; HU13 opens the outputs at origin + 10 s "
          "without it. 'Below PF' = accumulated time with V_bus below the PF max 13.905 V after onset (an upper bound "
          "on MODE = 1 time; HU7 HOLD_TRIP accumulates 1.30–1.60 s). 12 s runs, 2 AC phases.\n")
    jobs = []
    for v, s in ((17.5, RW.R_EXT_LOW), (20.0, 0.5)):
        for cm in (0.8, 1.2):
            for rfn, rf in (("typ", RW.RF_TYP), ("bound", RW.RF_MAX)):
                for vll in V_LL:
                    for lock, fl, ibv in ((False, "none (baseline)", 0.0), (False, "I_OS max", I_OS_MAX),
                                          (False, "½ I_OS max", 0.5 * I_OS_MAX), (True, "I_OS max", I_OS_MAX),
                                          (True, "½ I_OS max", 0.5 * I_OS_MAX)):
                        for ph in (0.0, math.pi / 2):
                            p = dict(rest=rest_spec("TX", 1.0, P_CAP), t_f=1.0, ib=ibv, vll=vll, lock=lock, oc=ocp)
                            jobs.append(((v, cm, rfn, vll, lock, fl), v, s, RW.RS * 1.05 + rf, RW.C0 * cm,
                                         ("g", p), 12.0, 1.0, None, None, ph))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=1)

    def gstats(r):
        sh = list(r["st"]["sheds"])
        if r["st"].get("open") is not None:
            sh.append((r["st"]["open"], 12.0))
        sh = [(a, b) for a, b in sh if b > 1.0]
        tot = sum(b - max(a, 1.0) for a, b in sh)
        cl = []; t = 1.0
        for a, b in sorted(sh):
            if max(a, 1.0) > t: cl.append((t, max(a, 1.0)))
            t = max(t, b)
        if t < 12.0: cl.append((t, 12.0))
        ok = any((min(b, 11.0) - a) >= 0.101 for a, b in cl if a < 11.0)
        return tot / 11.0, len(sh), max([b - a for a, b in cl] or [0.0]), ok

    print("| Line | C | F1 | V_LL | Firmware | I_F | Bus min V | Below PF s | Min terminal peak rms-eq | LOWPK run | "
          "Sheds | SHED duty | Longest Q_CELL-closed s | HU5 window by origin + 10 s | Lock at s (rule) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = {}
    for tg in sorted(set(r["tag"] for r in res), key=str):
        rr = [r for r in res if r["tag"] == tg]
        stt = [gstats(r) for r in rr]
        d = dict(vmin=min(r["vmin"] for r in rr), vt=min(r["vtpk"] for r in rr), run=max(r["run"] for r in rr),
                 tpf=max(r["st"]["tpf"] for r in rr), duty=max(x[0] for x in stt), ns=max(x[1] for x in stt),
                 lc=min(x[2] for x in stt), ok=all(x[3] for x in stt),
                 lk=[(r["st"]["lock"] - 1.0, r["st"]["why"]) for r in rr if r["st"]["lock"] is not None],
                 pre=any(r["st"]["pre_shed"] for r in rr))
        rows[tg] = d
        v, cm, rfn, vll, lock, fl = tg
        lks = (f"{max(x[0] for x in d['lk']):.2f} ({','.join(sorted(set(x[1] for x in d['lk'])))})" if d["lk"] else "–")
        fw = "lock rev 2" if lock else "today"
        print(f"| {v} | {cm} | {rfn} | {vll} | {fw} | {fl} | {d['vmin']:.2f} | {d['tpf']:.2f} | {d['vt']:.2f} | {d['run']} | "
              f"{d['ns']}{' (pre-onset shed)' if d['pre'] else ''} | {d['duty'] * 100:.1f} % | {d['lc']:.2f} | "
              f"{'yes' if d['ok'] else '**NO**'} | {lks} |")
    # no-worse-than-baseline comparison per corner
    worse = []; nolock_bad = []; lk_max = 0.0; tpf_lock = 0.0; run_lock = 0; vt_lock = 1e9
    for tg, d in rows.items():
        v, cm, rfn, vll, lock, fl = tg
        if fl.startswith("none"):
            continue
        b = rows[(v, cm, rfn, vll, False, "none (baseline)")]
        hu5_worse = (b["ok"] and not d["ok"])
        pf_worse = d["tpf"] > b["tpf"] + 0.05 and d["tpf"] >= 1.0      # MODE time approaching HU7
        run_worse = d["run"] >= 3 and d["run"] > b["run"]
        pfb_worse = d["vt"] < V_PFB <= b["vt"]
        bad = hu5_worse or pf_worse or run_worse or pfb_worse
        if lock:
            if bad: worse.append(tg)
            if d["lk"]: lk_max = max(lk_max, max(x[0] for x in d["lk"]))
            tpf_lock = max(tpf_lock, d["tpf"] - b["tpf"]); run_lock = max(run_lock, d["run"]); vt_lock = min(vt_lock, d["vt"])
        elif bad:
            nolock_bad.append(tg)
    S["OCP-G"] = "unreachable (sustained G load); low-line effect no worse than baseline" if not worse else "WORSE THAN BASELINE"
    S["OCP-G-LOCK"] = (f"lock ≤ {lk_max:.2f} s after onset; extra below-PF time ≤ {tpf_lock:.2f} s; LOWPK run ≤ {run_lock}; "
                       f"terminal peak ≥ {vt_lock:.2f} V; corners worse than baseline {len(worse)}")
    S["OCP-G-NOLOCK"] = f"corners worse than baseline without the lock: {len(nolock_bad)}"
    S["OCP-G-WORSE"] = str(len(worse))
    print(f"\nWith FW-UI-LOCK rev 2, a fault row is scored against the baseline of the same corner (HU5 window lost, "
          f"below-PF time ≥ 1.0 s and longer than the baseline, LOWPK run ≥ 3 and longer, or terminal peak newly below "
          f"PFB): **{len(worse)} corners worse** "
          f"({', '.join(str(x) for x in worse) or 'none'}). Lock ≤ {lk_max:.2f} s after onset; extra time below PF max "
          f"≤ {tpf_lock:.2f} s; LOWPK run ≤ {run_lock} (AC_OK needs ≥ 3 to drop); terminal peak ≥ {vt_lock:.2f} V "
          f"(PFB {V_PFB} V). Without the lock: **{len(nolock_bad)} corners worse** "
          f"({', '.join(str(x) for x in nolock_bad) or 'none'}), which is why the lock is needed. Corners where the "
          "baseline itself has no HU5 window are the existing low-line state (HU13 case e, XC_BLOCKED_INH), not "
          "caused by the display.\n")
    # ---- 9 DU6
    print("## 9. DU6 per-session store bound\n")
    ton_max = T_ON[1]
    n_hw = math.floor(WDO_MAX / toff_min) + 1
    e_ret = ton_max * P_LED
    t_starve = 0.050 + POLL_WD + 0.001
    e_starve = t_starve * P_LED
    margin = 0.779 - max(7 * 0.0986, 0.2223 + 5 * 0.0986)
    print("| Interval | Store draw | Bound |\n|---|---|---|")
    print("| Branch over-current until the trip (any trip time) | 0 J: U90 conducts and supplies V_BR above the boost set point; the store's boost delivers only when V_BR < 3.106 V | power path |")
    print("| Trip → branch off (≤ 3 ms) | 0 J: OC_OK falls at the latch set and D96 pulls BL_PERMIT low → BL_EN_out low → CTRL low before U90 opens | gate order |")
    print(f"| Each hardware re-enable (LED up at OC_OK = 1, U90 t_on ≤ 3 ms) | ≤ {e_ret * 1e3:.2f} mJ | P_LED {P_LED * 1e3:.0f} mW × 3 ms |")
    print(f"| Re-enables per session, firmware alive | 0 (FW-UI-LOCK rule c: UI_ALLOW low at the first valid poll with OC_OK = 0, ≤ 15 ms ≪ T_off min, in any session; unlock only by the rate-limited trial at a later wake) | cap |")
    print(f"| Re-enables per session, firmware hung | ≤ {n_hw} before WDO (≤ {WDO_MAX} s / T_off min + 1); the hang allowance 0.2223 J already assumes the LED on the store for the whole WDO interval, and OC off-times only remove load | inside the hang allowance |")
    print(f"| Non-branch over-current (throttle starves the branch; the slowest trip is unbounded near the threshold) | ≤ {e_starve * 1e3:.1f} mJ once per session | FW-UI-STARVE: VBR_OK = 0 with SHED = 0 for ≥ 50 ms of valid polls in a DU1 session → BL_EN low (+15 ms poll watchdog + 1 ms) |")
    print(f"| Radar re-edges after a trip | 0 J: the island is on VBUCK, not the store | power path |")
    tot = e_starve + 2 * e_ret
    print(f"\nPer-session O2 debit (firmware alive, DU1): ≤ **{tot * 1e3:.1f} mJ**; existing DU6 allocation worst "
          f"{max(7 * 0.0986, 0.2223 + 5 * 0.0986):.4f} J of 0.779 J leaves {margin * 1e3:.1f} mJ, margin after O2 "
          f"**{(margin - tot) * 1e3:+.1f} mJ**.\n")
    S["OCP-DU6-MJ"] = f"{tot * 1e3:.1f}"

    # ---- 10 R96 drop
    print("## 10. R96 drop against the downstream rail\n")
    drop = R96 * (1 + R96_TOL) * I_ABS
    drop_n = R96 * (1 + R96_TOL) * 0.698
    print(f"R96 sits between the LMR38020 output node (FB sense, regulated 3.391–3.509 V) and every VBUCK load, outside "
          f"the loop. Drop ≤ {drop * 1e3:.1f} mV at I_abs {I_ABS * 1e3:.0f} mA (R96 +1.5 %); at the rail_e V_SYS-min case "
          f"(0.698 A) {drop_n * 1e3:.1f} mV. V_SYS min 3.200 V → **{3.200 - drop:.3f} V** (bounding with I_abs): "
          f"{(3.200 - drop - 3.15) * 1e3:+.0f} mV to P8 3.15 V and {(3.200 - drop - 3.137) * 1e3:+.0f} mV to the supervisor "
          f"max (3.137 V = 3.200 − 0.063). Downstream VBUCK minimum {3.391 - drop:.3f} V for U90/U112/TPS61169 inputs "
          "(all ≤ 3.0 V minimum input) [verify each at apply].\n")
    S["OCP-R96-MV"] = f"{drop * 1e3:.1f}"
    S["OCP-VSYS-MIN"] = f"{3.200 - drop:.3f}"

    # ---- 11 cost
    section_cost(S)

    print("\n## Summary keys\n")
    for k_, v_ in S.items():
        print(f"- {k_}: {v_}")


_FSP = None


def _oc_factory(pcap, ev, mode):
    """firstsec load with the closed-loop O2 fault from the event (power-up force ignored: conservative)."""
    p = _FSP
    burst = (TXB - RX, 0.2, 0.010, ev)
    if p["kind"] == "hard":
        fa = ("const", p["ios"])
    elif p["kind"] == "near":
        fa = ("const", p["b"])
    else:
        fa = ("bang", p["oc"][0] * 0.9999)
    q = dict(rest=(RW.REST_MAX if mode != "cold" else 0.0, ev, REST_RX + P_RAD_PK, [burst]), fault=fa, t_f=ev,
             oc=p["oc"], ios=p["ios"])
    f, _ = mk_oc(q)
    return f


NEW = [  # line, ref, mpn, mfr, block, package, p10, src10, p100, src100, variant, joints
    ("OC1", "R96", "WSLP1206R0200FEA", "Vishay", "O2 shunt 20 mohm 1 % (VBUCK total)", "1206", 0.3426, "jlc", 0.2686, "jlc", "e", 2),
    ("OC2", "U118", "INA186A3IDCKR", "TI", "O2 current-sense amplifier", "SC-70-6", 0.6192, "jlc", 0.5457, "jlc", "e", 6),
    ("OC3", "U119,U120", "TLV4041R5DBVR", "TI", "O2 trip and off-time comparators", "SOT-23-5", 1.3314, "jlc", 1.0358, "jlc", "e", 10),
    ("OC4", "Q97,Q98", "BSS138", "onsemi", "O2 C_T discharge; TRIP-qualified clear", "SOT-23", 0.0713, "jlc", 0.0587, "jlc", "e", 6),
    ("OC5", "C96", "GRM31C5C1H104JA01L", "Murata", "O2 filter C_F 100 nF C0G 5 %", "1206", 0.2069, "jlc", 0.1552, "jlc", "e", 2),
    ("OC6", "C97", "CL21B106KOQNNNE", "Samsung", "O2 C_T 10 uF X7R", "0805", 0.0399, "jlc", 0.0313, "jlc", "e", 2),
    ("OC7", "R97,R98", "RT0603BRD07 (E96 0.1 %)", "Yageo", "O2 divider 715 k / 523 k 0.1 %", "0603", 0.0389, "jlc", 0.0389, "jlc", "e", 4),
    ("OC8", "D96", "BAT54WS", "various", "OC_OK onto BL_PERMIT", "SOD-323", 0.0127, "jlc", 0.0127, "jlc", "e", 2),
    ("OC9", "U125", "SN74LVC1G00DBVR", "TI", "O2 discharge gate NAND(Q, FORCE)", "SOT-23-5", 0.06, "est", 0.05, "est", "e", 5),
    ("OC10", "MISC32", "R_T 453k 1 %, R_D 10R, 10k + 1M + 470R permit, 100k CLR pull-up, 100k ENABLE pull-down, "
     "100k UI_ALLOW pull-up, 6 x 100 nF decap", "various", "O2 / interlock / lock passives", "0402/0603", 0.07, "est", 0.04, "est", "e", 26),
    ("OC11", "U127", "PCA9536DGKR", "TI", "UI_ALLOW output on the MCU I2C (addr 0x41; no spare S31 GPIO; power-on all inputs)",
     "VSSOP-8", 0.45, "est", 0.35, "est", "e", 8),
]
ADD_QTY = {"SN74LVC1G74DCUR": 1, "SN74LVC1G08DBVR": 1, "SN74LVC1G11DBVR": 1, "SN74HC165PWR": 1}
ADD_JOINTS = 8 + 5 + 6 + 16


def section_cost(S):
    print("## 11. Cost delta (frozen estimator bom_totals.py, variant e)\n")
    bt = CR._load_bt()
    rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    base, n0 = CR.allin(bt, rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    pat = [dict(r) for r in rows]
    found = {r["mpn"] for r in pat}
    assert all(k in found for k in ADD_QTY), [k for k in ADD_QTY if k not in found]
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
    print(f"Added rows: {len(NEW)}; quantity +1 on SN74LVC1G74 (U124 OC latch), SN74LVC1G08 (U121 BRANCH_ON′ third "
          f"input), SN74LVC1G11 (U126 FORCE̅ = SUP_OK ∧ WDO ∧ UI_ALLOW) and SN74HC165 (U123 status byte 2). The interlock "
          f"uses the spare input of the existing BL_EN_out AND3 (0 gates). RILIM is a value change. SMT joints +{joints}; "
          f"unique extended parts {n0} → {n1}.\n")
    print("| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |\n|---|---|---|---|")
    for q in bt.QTYS:
        print(f"| {q} | {base[q]:.2f} | {new[q]:.2f} | {new[q] - base[q]:+.2f} |")
    S["OCP-COST"] = " / ".join(f"{q}: {new[q] - base[q]:+.2f}" for q in bt.QTYS)
    S["OCP-BASE"] = " / ".join(f"{base[q]:.2f}" for q in bt.QTYS)


if __name__ == "__main__":
    main()
