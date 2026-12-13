#!/usr/bin/env python3
"""H-VA-FAULT plan rev 3 (issue #8; ruling #8 7679578140; review returns #8 7680493133 and 7681962696). PLAN ONLY,
nothing applied.

O2 = an independent averaged over-current trip on the total VBUCK current (R96 shunt outside the LMR38020 FB loop,
U118 amplifier, C_F filter, U119 comparator), a LEVEL-SET latch with a minimum off-time (rev 3: U128 NOR gives
PRE̅ = NOR(TRIP, FORCE), U125 NAND gives CLR̅ = NAND(T_UP, PRE̅), so set and clear are mutually exclusive; U124 CLK
unused; C_T timer, U120, Q97 discharge gated by OC_OK ∨ FORCE via U129), BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅ (U121
AND3), the RILIM resize of U90; the backlight interlock (BL_EN_out = BL_EN ∧ WDO ∧ BL_PERMIT, TPS61169 CTRL =
BL_PWM ∧ BL_EN_out via U130, BL_PERMIT pulled low by Q99 from U124 Q); FW-UI-LOCK rev 3 (qualified states, I²C
bounds) and FW-UI-STARVE with the U131 VBR_LOW_SEEN latch. Calculations, not measurements. Stdlib only. Imports
buffer, rework, firstsec, cr3_radar (same bridge, loads, PFB burden, estimator). Run with no arguments.

Sections:
 1 Tolerance stack, divider, filter, trip/release window
 2 RILIM resize (backstop minimum above the normal branch need)
 3 Latch and off-time timer: T_off with signed leakage, discharge, re-trip spacing, power-up/brown-out/force
 4 Normal no-trip: filtered peak of legal overlaps at tau min (19 ms radar settling, TX, inrush), sensitivity
 5 Closed-loop fault envelope from 1 s: near-threshold sustained, slow trips, pulsed faults, extremal, retries,
   all 24 corners x 4 AC phases through the bridge
 6 First second with the closed-loop fault; normal first second, state D and IL3 with the live E post-radar loads
 7 R_S thermal replica
 8 State G and the heating path at 17.5 / 20 VAC through lock, unlock and the recurring fault: LL 16.33-16.62 V,
   DU8 re-arm, HU11 CHG_INH, MODE, HU5 acquisition per HU13 origin, HU7, with and without FW-UI-LOCK rev 3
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
# rev 3 plan parts on VBUCK/V_SYS (bound, W): UI_ALLOW 4.7 k pull-down driven high 3.533^2/4.7k = 2.66 mW; BL_PERMIT
# 10 k pull-up pulled low by Q99 3.533^2/10k = 1.25 mW; INA186 I_Q 65 uA x 3.533 = 0.23 mW; 8 LVC1G I_CC 10 uA each
# 0.28 mW; HC165 #3 I_CC 40 uA 0.14 mW; PCA9536, comparators, dividers < 0.1 mW. Sum 4.6 mW -> 5 mW.
P_ADD = 0.005
REST = RW.REST_MAX + AW + P_ADD            # non-branch rest, screen on, radar AWAKE window, plan parts (W)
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
T_LOCK_W = 0.012                           # s, FW-UI-LOCK rev 3: UI_ALLOW write effect after the deciding poll (I2C bound)
T_ARM = 1.25                               # s, ARMING timeout after a release (T_off max 1.188 + t_on 3 ms + 5 polls)
HOLD0 = 30.0                               # s, hold-off (continuous SHED = 0 with valid polls) before an unlock trial
T_ACQ = 0.111                              # s, HU5 acquisition: MODE = 0 and Q_CELL closed 100 ms + poll 10 ms + scan 1 ms
HC_IN, HC_OUT = 17.0, 17.4                 # V, HU11 CHG_INH valley enter (< 17.0 V for 1 s) / exit (> 17.4 V for 10 s)
TG = 46.0                                  # s, state-G run length (lock, 30 s hold-off, trial, re-lock, + 10 s deadline)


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
P_OS_NEW = None                            # set in main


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
    """Rev 3 level-set latch. Filter y' = (i - y)/tau; comparator with hysteresis (trip / release as currents).
    PRE̅ = NOR(TRIP, FORCE) is level-sensitive and dominant: Q (OFF) = 1 whenever TRIP or FORCE is high, and the
    BRANCH_ON′ AND3 has PRE̅ as a direct input. C_T charges from the set (Q97 off while OC_OK = 0 and FORCE = 0) and is
    held at 0 while forced, so T_off runs from the set or from the force release. CLR̅ = NAND(T_UP, PRE̅): Q clears
    only when T_off has elapsed and TRIP and FORCE are both low. 'dset' = late-set variant: the set (and the PRE̅ term)
    acts only after TRIP has been high for dset, with the branch on meanwhile (missed/late edge, conservative)."""
    def __init__(self, thr, rel, tau, toff, dset=0.0):
        self.thr, self.rel, self.tau, self.toff, self.dset = thr, rel, tau, toff, dset
        self.y = None; self.trip = False; self.Q = False; self.tq = 0.0; self.force = False; self.tr = 0.0
        self.n = 0; self.t1 = None; self.tl = None; self.ymax = 0.0

    def step(self, t, i):
        dt = 0.0 if self.tl is None else t - self.tl
        self.tl = t
        if self.y is None:
            self.y = i
        self.y += (i - self.y) * dt / self.tau
        self.ymax = max(self.ymax, self.y)
        if self.y >= self.thr:
            if not self.trip:
                self.tr = t
            self.trip = True
        elif self.y < self.rel:
            self.trip = False
        armed = self.trip and (t - self.tr) >= self.dset
        if (armed or self.force) and not self.Q:
            self.Q = True; self.tq = t
            if armed:
                self.n += 1
                if self.t1 is None: self.t1 = t
        if self.force:
            self.tq = t                    # C_T held at 0 V while forced (Q97 gate = OC_OK ∨ FORCE)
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
    """Heating path under a display-branch fault (rev 3), run from the steady state through the fault onset, the lock,
    the 30 s hold-off, the unlock trial and the recurring fault. Bus: LL latch on V_bus (V_LL, PRE̅ wins), DU8 re-arm
    (FW-L5-REARM, worst delays), the OC loop (level-set latch) and, optionally, FW-UI-LOCK rev 3.

    Load: P_CAP before t_f. From t_f the rest plus, while U90 conducts, the branch: ib = 'norm' (no fault: the throttle
    fills the branch to the set point, max(0, I_CAP - rest)) or a constant fault current I_F.

    FW-UI-LOCK rev 3 (polls every 10 ms): states READY (a valid poll saw OC_OK = 1 since the last release), ARMING
    (release written, T_off running; OC_OK = 0 expected and NOT counted), LOCKED. Locks: (c) READY and a valid poll with
    OC_OK = 0 (UI_ALLOW read-back 1: the only remaining cause is a trip) -> counted; (a) failed DU8 retry; (b) recurrence;
    (t) ARMING timeout T_ARM with no OC_OK = 1 -> STUCK_OFF, not counted, no hold-off doubling. A lock or unlock write
    takes effect T_LOCK_W after the deciding poll (I2C bound incl. retries). Unlock: HOLD0 s of continuous SHED = 0
    with valid polls after the lock, then the touch at once (earliest); a counted lock within 2 s of the trial's READY
    or ARMING doubles the hold-off.

    Heating-path observables: MODE = 1 while V_bus < PF max (13.905 V, upper bound on MODE time); HU11 CHG_INH from the
    per-half-cycle bus valley (< 17.0 V for 1 s enters, > 17.4 V for 10 s exits; the state at onset is the steady
    pre-onset state); Q_CELL closed = SHED = 0 and CHG_INH released; HU5 acquisition possible at the end of any T_ACQ
    window with Q_CELL closed and MODE = 0 (the 'ok' intervals)."""
    rf = rest_fn(p["rest"])
    oc = OCL(*p["oc"]); u = U90(0.0)
    vll = p["vll"]; t_f = p["t_f"]; ib = p["ib"]; lock_en = p["lock"]
    st = dict(sheds=[], ev=[], pre_shed=False, rearm_fail=0, tpf=0.0, trips=0, open=None, ok=[], okopen=None,
              modes=[], mode_d=[], mode_open=0.0, chg_on=None, chg_any=False)
    s = dict(shed=False, ts=None, fw="run", tp=0.0, tch=0.0, qs=None, tpl=0.0, retry=0, tnext=0.0,
             tclr=-1e9, chain=0, tl=None,
             lk="READY", hold=HOLD0, tfree=None, trel=None, tready=None, pend=None,
             mode=False, okst=None, chg=False, chg_init=False, bin=-1, bmin=1e9, vlo=None, vhi=None)

    def lock(t, why):
        if lock_en and s["lk"] != "LOCKED":
            if why in ("a", "b", "c") and s["trel"] is not None and (t - s["trel"]) <= T_ARM + 2.0:
                s["hold"] = min(2 * s["hold"], 3600.0)
            s["lk"] = "LOCKED"; s["pend"] = (t + T_LOCK_W, True); s["tfree"] = None
            st["ev"].append((t, "lock", why))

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
        # HU11 CHG_INH from the half-cycle valley
        b = int(t * 2 * F)
        if b != s["bin"]:
            if s["bin"] >= 0 and t >= 0.3:
                v_ = s["bmin"]; tb = s["bin"] / (2 * F)
                if v_ < HC_IN:
                    s["vhi"] = None
                    if s["vlo"] is None: s["vlo"] = tb
                elif v_ > HC_OUT:
                    s["vlo"] = None
                    if s["vhi"] is None: s["vhi"] = tb
                else:
                    s["vlo"] = None; s["vhi"] = None
                if s["vlo"] is not None and t - s["vlo"] >= 1.0 and not s["chg"]:
                    s["chg"] = True; st["chg_any"] = True
                    if st["chg_on"] is None: st["chg_on"] = t
                if s["vhi"] is not None and t - s["vhi"] >= 10.0:
                    s["chg"] = False
            s["bin"] = b; s["bmin"] = vc
        elif vc < s["bmin"]:
            s["bmin"] = vc
        if t >= t_f and not s["chg_init"]:
            s["chg_init"] = True
            if s["vlo"] is not None and s["vlo"] <= 0.5:   # steady pre-onset low line: already inhibited
                s["chg"] = True; st["chg_any"] = True
                if st["chg_on"] is None: st["chg_on"] = t
        # MODE and HU5 acquisition windows
        mode = vc < V_PF_MAX
        if mode and not s["mode"] and t >= 0.5:
            st["modes"].append(t); s["mst"] = t
        elif s["mode"] and not mode and s.get("mst") is not None:
            st["mode_d"].append(t - s["mst"]); s["mst"] = None
        if mode and s.get("mst") is not None:
            st["mode_open"] = t - s["mst"]
        s["mode"] = mode
        ok = (not s["shed"]) and (not s["chg"]) and (not mode)
        if ok and s["okst"] is None:
            s["okst"] = t
        elif not ok and s["okst"] is not None:
            st["ok"].append((s["okst"], t)); s["okst"] = None
        st["okopen"] = s["okst"]
        # pending UI_ALLOW write
        if s["pend"] is not None and t >= s["pend"][0]:
            oc.force = s["pend"][1]; s["pend"] = None
        # DU8 firmware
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
            oc_ok = not oc.Q
            if t >= t_f:
                if s["lk"] == "READY" and not oc_ok:
                    lock(t, "c")
                elif s["lk"] == "ARMING":
                    if oc_ok and s["pend"] is None:
                        s["lk"] = "READY"; s["tready"] = t
                    elif t - s["trel"] >= T_ARM:
                        lock(t, "t")
                elif s["lk"] == "LOCKED" and s["pend"] is None:
                    if s["shed"]:
                        s["tfree"] = None
                    elif s["tfree"] is None:
                        s["tfree"] = t
                    elif t - s["tfree"] >= s["hold"]:
                        s["lk"] = "ARMING"; s["pend"] = (t + T_LOCK_W, False); s["trel"] = t + T_LOCK_W
                        st["ev"].append((t, "unlock", ""))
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
                elif lock_en and s["lk"] != "LOCKED":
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
        ibr = max(0.0, I_CAP - ir) if ib == "norm" else ib
        i = ir + (ibr if u.on else 0.0)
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
    global I_OS_MAX, P_OS_NEW
    print("# H-VA-FAULT plan rev 3 numbers (va_fault_plan.py): O2 + interlock + UI lock, PLAN ONLY\n")
    print(f"Calculations, not measurements. {N} steps/cycle, 60 Hz, Python {sys.version.split()[0]}. Set point "
          f"{P_CAP:.2f} W, I_CAP max {I_CAP * 1e3:.1f} mA at VBUCK {VMAX} V. Rest (screen on, hold-up recharge, radar "
          f"AWAKE window {AW * 1e3:.2f} mW) {REST:.4f} W; with continuous RX {REST_RX:.4f} W; radar island peak "
          f"{P_RAD_PK:.3f} W. Review returns #8 7680493133 and 7681962696.\n")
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
    tau_dd = rdis * C_T * C_T_HI
    print("**Off interval from the set or the first force assertion (rev 3, P-OC4 reconciliation).** C_T only charges "
          "while Q = 1 with FORCE = 0 and is discharged by Q97 whenever OC_OK = 1 or FORCE = 1. A force pulse of width "
          "t_p during a running T_off leaves C_T at v ≤ v_start·e^(−t_p/τ_d) (v_start < V_IT+ max 0.510 V while T_off runs), never above "
          "the pre-pulse value, so the remaining time can only grow: **the off interval measured from the latch set or "
          f"from the first force assertion is ≥ T_off min {tmin:.3f} s for every force pulse width**. Measured from the "
          "release alone it is shorter only when the pulse hit a T_off already in progress:\n")
    print("| Force pulse t_p during T_off | C_T left (from V_IT+ max 0.510 V) | T_off from the release | Off interval from the set |\n|---|---|---|---|")
    for tp_ in (0.0001, 0.0005, 0.001, 0.002, 0.005):
        v_ = VIT[2] * math.exp(-tp_ / tau_dd)
        print(f"| {tp_ * 1e3:.1f} ms | {v_ * 1e3:.1f} mV | {t_off_from(v_):.3f} s | ≥ {tmin:.3f} s |")
    print("\nAt power-up and after any S31 reset UI_ALLOW is low (4.7 k pull-down; PCA9536 POR = inputs) until firmware "
          "writes it after the first valid poll, so FORCE is held for the whole boot (≫ the 2.06 ms discharge) and the "
          "first T_off starts from ≤ 1 mV. A missed PCA9536 POR (SCPS125H §10.1) is the U127 stuck row of plan §2.8.\n")
    S["OCP-TOFF-SET"] = f"{tmin:.3f}"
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
    variants = [("T_off min", toff_min, 0.0, 0.0), ("T_off = 0 (U120 stuck high / U125 stuck low / C_T open)", 0.0, 0.0, 0.0),
                ("late set 10 ms, T_off min", toff_min, 0.0, 0.010), ("double fault: late set 10 ms + T_off = 0", 0.0, 0.0, 0.010)]
    jobs = []
    for sh in shapes:
        nm, key, fa = sh[0], sh[1], sh[2]
        pre = sh[3] if len(sh) > 3 else None
        for vn, toff, ton, dset in variants:
            if vn != "T_off min" and not (nm.startswith("hard") or nm.startswith("slow: 1.002") or nm.startswith("slow: 1.020")):
                continue
            for ph_i, ph in enumerate(PH4):
                t_f = 1.0 + ph_i * 0.25 / F
                p = dict(rest=rest_spec(key, t_f, pre), fault=fa, t_f=t_f, oc=(ITR[2], IREL[1], TAU[2], toff, dset),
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
    fam = {}; dbl = 0.0; late = 0.0
    for tg in seen:
        rr = [r for r in res if r["tag"] == tg]
        va = max(r["va"] for r in rr); nt = max(r["st"].get("n", 0) for r in rr)
        if tg[1].startswith("double"):
            dbl = max(dbl, va)
            print(f"| {tg[0]} | {tg[1]} | {nt} | {va:.3f} | not scored (double fault) |")
            continue
        if tg[1].startswith("late"):
            late = max(late, va)
        if va > worst: worst, worst_nm = va, f"{tg[0]} ({tg[1]})"
        fam_k = tg[0].split(":")[0]
        fam[fam_k] = max(fam.get(fam_k, 0.0), va)
        print(f"| {tg[0]} | {tg[1]} | {nt} | {va:.3f} | {'yes' if va <= LIM2F else '**NO**'} |")
    S["OCP-VA-1S"] = f"{worst:.3f}"
    S["OCP-VA-1S-SHAPE"] = worst_nm
    S["OCP-VA-LATE"] = f"{late:.3f}"
    S["OCP-VA-DOUBLE"] = f"{dbl:.3f}"
    print(f"\nWorst single-fault VA from 1 s: **{worst:.3f} VA** ({worst_nm}); by family: "
          + "; ".join(f"{k} {v:.3f}" for k, v in fam.items()) + f". Late set 10 ms with T_off min (the missed/late-edge "
          f"model; the rev 3 level set has no edge to miss): ≤ {late:.3f} VA. The double fault late set + T_off = 0 reaches "
          f"{dbl:.3f} VA; it is reported, not scored (two independent failures, outside the §17.2 single-fault class).\n")

    # ---- 6 first second
    print("## 6. First second with the closed-loop fault; normal first second, state D and IL3 with the live loads\n")
    global _FSP
    orig = FS.load_factory
    keep = (RW.REST_MAX, RW.P_OS)
    RW.P_OS = P_OS_NEW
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
    # live normal: the legacy firstsec 'norm' load with REST_MAX = the post-radar rest (REST) and P_OS = the new
    # inrush (fork start inherits the module state)
    RW.REST_MAX = REST
    jobs = [(v, s, 1.2, 0.95, 0.0, ph, tout, "norm") for tout in (None, 0.3, 0.5, 1.0, 2.0, 5.0) for (v, s) in RW.SUP for ph in range(8)]
    with Pool() as pool:
        nr = pool.map(FS.run, jobs, chunksize=4)
    n1 = max(r[8] for r in nr); n2 = max(r[10] for r in nr)
    # IL3: BL_EN raised with the radar in a forbidden / unconfirmed / high-power state, no second fault: the radar island
    # at its peak continuously on top of the live rest (its AWAKE average is replaced, not credited)
    RW.REST_MAX = REST - AW + P_RAD_PK
    with Pool() as pool:
        il = pool.map(FS.run, jobs, chunksize=4)
    RW.REST_MAX, RW.P_OS = keep
    i1 = max(r[8] for r in il); i2 = max(r[10] for r in il)
    print("| Fault from the event (cold, 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases) | First second | From 1 s |\n|---|---|---|")
    for fsk, a, b in rows:
        print(f"| {fsk} (closed loop, power-up force ignored) | {a:.2f} | {b:.3f} |")
    f1 = max(r[1] for r in rows); f2 = max(r[2] for r in rows)
    print(f"\nFault: first second **{f1:.2f} VA ≤ {LIM1F}**, from 1 s {f2:.3f} ≤ {LIM2F}.\n")
    print(f"Normal (live): rest {REST * 1e3:.0f} mW = REST_MAX {keep[0] * 1e3:.0f} + radar AWAKE average {AW * 1e3:.1f} + "
          f"plan parts {P_ADD * 1e3:.0f} mW; new I_OS max inrush {P_OS_NEW * 1e3:.0f} mW for 3 ms; cold and 0.3–5 s "
          f"returns, 17.5–33 VAC, 8 phases: first second **{n1:.2f} VA ≤ 16** ({'pass' if n1 <= 16.0 else '**FAIL**'}), "
          f"from 1 s **{n2:.3f} VA ≤ {LIM2}** ({'pass' if n2 <= LIM2 else '**FAIL**'}).\n")
    print(f"IL3 (ordering error = single fault, Q-R18): the radar island at peak {P_RAD_PK * 1e3:.0f} mW continuously "
          f"with the panel and backlight on and no second fault: first second **{i1:.2f} VA ≤ {LIM1F}** "
          f"({'pass' if i1 <= LIM1F else '**FAIL**'}), from 1 s **{i2:.3f} VA ≤ {LIM2F}** ({'pass' if i2 <= LIM2F else '**FAIL**'}).\n")
    jobs = [(False, v, s, cm, rm, ph) for v, s, cm, rm in corners() for ph in range(4)]
    jobs += [(True, v, s, cm, rm, ph) for v, s, cm, rm in corners() for ph in range(4)]
    with Pool() as pool:
        dr = pool.map(_d_live, jobs)
    d = max(r[1] for r in dr if not r[0]); ds = max(r[1] for r in dr if r[0])
    print(f"State D (live): base max(P_CAP, rest with continuous RX) = {max(P_CAP, REST_RX) * 1e3:.0f} mW, 21 dBm burst "
          f"10 ms / 200 ms, new inrush at 1.5 s, 24 corners × 4 phases, from 1 s: **{d:.3f} VA ≤ {LIM2}** "
          f"({'pass' if d <= LIM2 else '**FAIL — flagged**'}). Sensitivity: the radar island at peak "
          f"(+{(P_RAD_PK - AW) * 1e3:.0f} mW) for 19 ms coinciding with each Wi-Fi burst (worst alignment): **{ds:.3f} VA** "
          f"({'≤' if ds <= LIM2 else '>'} {LIM2}; {'pass' if ds <= LIM2 else '**flagged**'}).\n")
    S["OCP-FS-FAULT-VA"] = f"{f1:.2f}"
    S["OCP-FS-NORM-VA"] = f"{n1:.2f} / {n2:.3f}"
    S["OCP-IL3-VA"] = f"{i1:.2f} / {i2:.3f}"
    S["OCP-D-VA"] = f"{d:.3f}"
    S["OCP-D-RAD-VA"] = f"{ds:.3f}"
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
    print("## 8. State G and the heating path through lock, hold-off and unlock (display-branch fault at low line)\n")
    print("Rework §4 state G (Q90 short or loop open, branch held at I_OS max) needs a sustained branch current above the "
          "trip; §5 shows O2 turns every such load into a latched retry, so the sustained G load is unreachable. This "
          "section covers the residual low-line effect of a branch fault on the heating path, run from the fault onset "
          f"through the lock, the {HOLD0:.0f} s hold-off, the earliest unlock trial and the re-lock, to {TG:.0f} s.\n")
    print(f"Bus model as rework.sim with the LL latch on V_bus at the band ends {V_LL[0]} / {V_LL[1]} V (preset while "
          f"V_bus < V_LL; PRE̅ wins), U90 off {T_D * 1e3:.0f} ms after SHED or OC, DU8 re-arm with the worst delays (poll "
          f"{POLL * 1e3:.0f} ms, first CH1 burst 80 ms, {V_REARM} V held 100 ms, pulse 150 ms after qualification, read-back "
          "at the next poll, one retry, then the persistent path at 1 s). Fault from 1.0 s: the branch draws I_F whenever "
          "U90 conducts; rest = continuous RX + 21 dBm bursts (not reduced while shed). **Baseline** = the same corner and "
          "AC phase with no fault: the branch conducts and the throttle fills it to the set point (max(0, I_CAP − rest)), "
          "today's firmware. **Lock rev 3** = FW-UI-LOCK rev 3 (plan §2.6): counted locks (a) failed retry read-back, "
          "(b) second recurrence ≤ 1 s, (c) a valid READY poll with OC_OK = 0; the ARMING state (T_off running after a "
          f"release) is never counted and times out at {T_ARM} s as STUCK_OFF (not counted). The UI_ALLOW write takes "
          f"effect {T_LOCK_W * 1e3:.0f} ms after the deciding poll. Unlock at the earliest: {HOLD0:.0f} s of continuous "
          "SHED = 0 with valid polls, then a touch at once.\n")
    print(f"Heating-path terms (contract): **HU11** CHG_INH from the half-cycle bus valley (enter < {HC_IN} V for 1 s, exit "
          f"> {HC_OUT} V for 10 s); **Q_CELL closed** = SHED = 0 and CHG_INH released (HU13 case e); **MODE** = V_bus < "
          f"PF max {V_PF_MAX:.3f} V (upper bound on MODE = 1); **HU5 acquisition** = a {T_ACQ * 1e3:.0f} ms window with "
          "Q_CELL closed and MODE = 0 (100 ms + poll + scan); **HU13** = an acquisition within 10 s of each origin; "
          "**HU7** = a MODE episode that starts with no acquisition since the previous one. Origins every 0.1 s from 1.0 "
          f"to {TG - 10:.0f} s. A fault row is **worse** if it loses any origin its baseline keeps, has more HU7 events, "
          "a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a terminal peak newly below PFB.\n")
    jobs = []
    for v, s in ((17.5, RW.R_EXT_LOW), (20.0, 0.5)):
        for cm in (0.8, 1.2):
            for rfn, rf in (("typ", RW.RF_TYP), ("bound", RW.RF_MAX)):
                for vll in V_LL:
                    for lock, fl, ibv in ((False, "none (baseline)", "norm"), (False, "I_OS max", I_OS_MAX),
                                          (False, "½ I_OS max", 0.5 * I_OS_MAX), (True, "I_OS max", I_OS_MAX),
                                          (True, "½ I_OS max", 0.5 * I_OS_MAX)):
                        for phn, ph in (("0", 0.0), ("90", math.pi / 2)):
                            p = dict(rest=rest_spec("TX", 1.0, P_CAP), t_f=1.0, ib=ibv, vll=vll, lock=lock, oc=ocp)
                            jobs.append(((v, cm, rfn, vll, lock, fl, phn), v, s, RW.RS * 1.05 + rf, RW.C0 * cm,
                                         ("g", p), TG, 1.0, None, None, ph))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=1)
    origins = [round(1.0 + 0.1 * k, 1) for k in range(int((TG - 11.0) / 0.1) + 1)]

    def gstats(r):
        st_ = r["st"]
        oks = list(st_["ok"])
        if st_.get("okopen") is not None:
            oks.append((st_["okopen"], TG))
        good = set()
        for to in origins:
            if any(max(a, to) + T_ACQ <= min(b, to + 10.0) for a, b in oks):
                good.add(to)
        acq = sorted(a + T_ACQ for a, b in oks if b - a >= T_ACQ)
        ms = st_["modes"]; hu7 = 0
        for k in range(1, len(ms)):
            if ms[k] >= 1.0 and not any(ms[k - 1] <= x <= ms[k] for x in acq):
                hu7 += 1
        md = max(list(st_["mode_d"]) + [st_.get("mode_open", 0.0)] + [0.0])
        lk = [e for e in st_["ev"] if e[1] == "lock"]; ul = [e for e in st_["ev"] if e[1] == "unlock"]
        return dict(good=good, hu7=hu7, md=md, lk=lk, ul=ul, chg=st_["chg_any"], nsh=len(st_["sheds"]) + (1 if st_.get("open") is not None else 0))

    print("| Line | C | F1 | V_LL | AC ph | Firmware | I_F | Bus min V | Longest MODE s | Min terminal peak rms-eq | "
          "LOWPK run | Sheds | CHG_INH | HU7 events | Origins without HU5 | Locks / unlocks (s, cause) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = {}
    for r in sorted(res, key=lambda r: str(r["tag"])):
        g = gstats(r)
        d = dict(vmin=r["vmin"], vt=r["vtpk"], run=r["run"], **g)
        rows[r["tag"]] = d
        v, cm, rfn, vll, lock, fl, phn = r["tag"]
        ev = "; ".join(f"{e[0]:.2f} L{e[2]}" for e in g["lk"][:3])
        if g["ul"]:
            ev += "; " + "; ".join(f"{e[0]:.2f} U" for e in g["ul"][:2])
        print(f"| {v} | {cm} | {rfn} | {vll} | {phn} | {'lock rev 3' if lock else 'today'} | {fl} | {d['vmin']:.2f} | "
              f"{d['md']:.2f} | {d['vt']:.2f} | {d['run']} | {d['nsh']} | {'yes' if d['chg'] else 'no'} | {d['hu7']} | "
              f"{len(origins) - len(d['good'])} | {ev or '–'} |")
    moot = []; worse = []; nolock_bad = []; lk_first = 0.0; ul_first = 1e9; md_lock = 0.0; run_lock = 0; vt_lock = 1e9
    ph_lost = {"P1 onset→lock": 0, "P2 locked": 0, "P3 unlock trial": 0, "P4 after re-lock": 0}
    for tg, d in rows.items():
        v, cm, rfn, vll, lock, fl, phn = tg
        if fl.startswith("none"):
            continue
        b = rows[(v, cm, rfn, vll, False, "none (baseline)", phn)]
        lost = sorted(b["good"] - d["good"])
        hu7w = d["hu7"] > b["hu7"]
        if hu7w and not b["good"]:
            moot.append(tg); hu7w = False      # baseline already loses every origin: HU13 has opened the outputs
        bad = (bool(lost) or hu7w or (d["md"] >= 1.0 and d["md"] > b["md"] + 0.05)
               or (d["run"] >= 3 and d["run"] > b["run"]) or (d["vt"] < V_PFB <= b["vt"]))
        if lock:
            if bad: worse.append((tg, lost[:3], d["hu7"] - b["hu7"]))
            if d["lk"]:
                lk_first = max(lk_first, d["lk"][0][0] - 1.0)
                l1 = d["lk"][0][0]; u1 = d["ul"][0][0] if d["ul"] else TG + 10
                l2 = next((e[0] for e in d["lk"] if e[0] > u1), TG + 10)
                if d["ul"]: ul_first = min(ul_first, u1 - l1)
                for to in lost:
                    k = ("P1 onset→lock" if to <= l1 else "P2 locked" if to <= u1 - 10 else
                         "P3 unlock trial" if to <= l2 + 2 else "P4 after re-lock")
                    ph_lost[k] += 1
            md_lock = max(md_lock, d["md"]); run_lock = max(run_lock, d["run"]); vt_lock = min(vt_lock, d["vt"])
        elif bad:
            nolock_bad.append(tg)
    S["OCP-G"] = "unreachable (sustained G load); heating path no worse than baseline through unlock" if not worse else "WORSE THAN BASELINE"
    S["OCP-G-LOCK"] = (f"first lock ≤ {lk_first:.2f} s after onset; earliest unlock ≥ {ul_first:.2f} s after it; longest MODE "
                       f"≤ {md_lock:.2f} s; LOWPK run ≤ {run_lock}; terminal peak ≥ {vt_lock:.2f} V; corners worse than "
                       f"baseline {len(worse)}")
    S["OCP-G-NOLOCK"] = f"corners worse than baseline without the lock: {len(nolock_bad)} of {sum(1 for t_ in rows if not t_[4] and not t_[5].startswith('none'))}"
    S["OCP-G-WORSE"] = str(len(worse))
    moot_s = "; ".join(str(x) for x in moot) or "none"
    S["OCP-G-MOOT"] = f"{len(moot)} rows with an extra MODE episode in a baseline with no HU5 window at any origin"
    S["OCP-G-PHASE"] = "; ".join(f"{k} {v_}" for k, v_ in ph_lost.items())
    print(f"\nWith FW-UI-LOCK rev 3 every fault row is scored against its own baseline (same line, C, F1, V_LL and AC "
          f"phase): **{len(worse)} rows worse** ({'; '.join(str(x) for x in worse) or 'none'}). Origins lost by phase: "
          + "; ".join(f"{k} {v_}" for k, v_ in ph_lost.items()) + f". First lock ≤ {lk_first:.2f} s after onset; the "
          f"earliest unlock ≥ {ul_first:.2f} s after it; longest MODE episode ≤ {md_lock:.2f} s; LOWPK run ≤ {run_lock} "
          f"(AC_OK needs ≥ 3 to drop); terminal peak ≥ {vt_lock:.2f} V (PFB {V_PFB} V). Without the lock: "
          f"**{len(nolock_bad)} rows worse**, which is why the lock is needed. A baseline origin without HU5 is the "
          "existing low-line state (HU11 CHG_INH or HU13 case e, XC_BLOCKED_INH), not caused by the display. "
          f"{len(moot)} rows ({moot_s}) add a MODE episode at the fault onset (the bus "
          "dips below PF max before the LL shed lands, with or without the lock) in a corner whose baseline has no HU5 "
          "window at any origin, so HU13 opens the outputs there at origin + 10 s in the baseline as well. The HU7 term "
          "can bring that opening forward by ≤ 10 s (to the onset); the lock cannot change it because the LL shed, not "
          "the OC trip, ends the onset dip. Reported as moot (same outcome, earlier) and flagged to the lead, not scored "
          "worse.\n")

    # ---- 9 DU6
    print("## 9. DU6 per-session store bound (enforceable for intermittent draw and repeated enables)\n")
    n_hw = math.floor(WDO_MAX / toff_min) + 1
    t_cap = 0.050
    t_starve = t_cap + POLL_WD + 0.001
    e_starve = t_starve * P_LED
    alloc = max(7 * 0.0986, 0.2223 + 5 * 0.0986)
    margin = 0.779 - alloc
    print("The store feeds V_BR only while V_BR < the boost set point (3.106 V), i.e. exactly while VBR_OK is low. Rev 3 "
          "adds **U131 VBR_LOW_SEEN** (SN74LVC1G74, PRE̅ = VBR_OK, CLR̅ = PCA9536 P1 STARVE_CLR̅, Q → status byte 2 bit 4): "
          "any store draw of any length since the last poll sets it, so intermittent episodes shorter than a poll cannot "
          "be missed. **FW-UI-STARVE** (per DU1 session, counter in RTC memory, cleared at POR or a new DU1 session): "
          "each valid poll that reads bit 4 = 1 with BL_EN high and SHED = 0 adds the elapsed poll interval (≤ 15 ms, the "
          "poll watchdog) to the session total and then pulses STARVE_CLR̅; at a cumulative 50 ms BL_EN goes low and the "
          "display locks (cause starve, counted, same hold-off as §2.6). Each poll interval is charged to exactly one "
          "budget: DU8 (SHED = 1) or STARVE (SHED = 0).\n")
    print("| Interval | Store draw | Bound |\n|---|---|---|")
    print("| Branch over-current until the trip (any trip time) | counted by STARVE only if V_BR sags below the set point | ≤ the STARVE cap |")
    print("| Trip → branch off (≤ 3 ms) | the latch set drops BL_PERMIT (Q99) → BL_EN_out → CTRL low before U90 opens | gate order; any residue is counted by STARVE |")
    print("| Each re-enable (U90 t_on ≤ 3 ms, OC retries, unlock trials, warm resets) | counted by STARVE | ≤ the STARVE cap; the number of enables does not enter the bound |")
    print("| Re-enables per session | ≤ 4 (FW-UI-LOCK cap, RTC; a warm reset counts; POR gets one immediate trial) | does not change the bound |")
    print(f"| Firmware hung | ≤ {n_hw} hardware retries before WDO (≤ {WDO_MAX} s / T_off min + 1), inside the existing hang allowance 0.2223 J (LED on the store for the whole WDO interval) | existing |")
    print(f"| All store draw with SHED = 0, firmware alive (non-branch starvation, intermittent, near-threshold trips, re-enables) | ≤ ({t_cap * 1e3:.0f} + {POLL_WD * 1e3:.0f} + 1) ms × P_LED {P_LED * 1e3:.0f} mW = **{e_starve * 1e3:.2f} mJ** per session | FW-UI-STARVE cap |")
    print("| Radar re-edges | 0 J: the island is on VBUCK, not the store | power path |")
    print(f"\nPer-session O2 debit (firmware alive, DU1): ≤ **{e_starve * 1e3:.2f} mJ**, independent of the trip deadline, the "
          f"retry count and the episode pattern. Existing DU6 worst allocation {alloc:.4f} J of 0.779 J leaves "
          f"{margin * 1e3:.1f} mJ; margin after O2 **{(margin - e_starve) * 1e3:+.1f} mJ**. U131 stuck-low (never sets) is a "
          "latent loss of the count: P-OC8 inspection and the IL5 injection; with U131 stuck high the cap is reached in "
          "≤ 4 polls (fail-dark).\n")
    S["OCP-DU6-MJ"] = f"{e_starve * 1e3:.2f}"
    S["OCP-DU6-MARGIN"] = f"{(margin - e_starve) * 1e3:+.1f}"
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


def _d_live(a):
    """State D with the live rest: base max(P_CAP, REST_RX), 21 dBm burst max(P_CAP, REST_RX - RX + TXB) 10 ms every
    200 ms, new I_OS max inrush 1.5-1.503 s; rad = the radar island at peak for 19 ms starting with each burst."""
    rad, v, s, cm, rm, ph = a
    base = max(P_CAP, REST_RX); peak = max(P_CAP, REST_RX - RX + TXB)
    off = 1.0 + ph / (4 * F)
    extra = [(1.5, 1.503, P_OS_NEW)]
    if rad:
        k = 0
        while off + k * 0.2 < 2.6:
            extra.append((off + k * 0.2, off + k * 0.2 + 0.019, P_RAD_PK - AW)); k += 1
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, RW.bursts(base, peak, 0.2, 0.010, off, tuple(extra)), T=2.6)
    return (rad, r["va"])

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
    q = dict(rest=(REST if mode != "cold" else 0.0, ev, REST_RX + P_RAD_PK, [burst]), fault=fa, t_f=ev,
             oc=p["oc"], ios=p["ios"])
    f, _ = mk_oc(q)
    return f


NEW = [  # line, ref, mpn, mfr, block, package, p10, src10, p100, src100, variant, joints
    ("OC1", "R96", "WSLP1206R0200FEA", "Vishay", "O2 shunt 20 mohm 1 % (VBUCK total)", "1206", 0.3426, "jlc", 0.2686, "jlc", "e", 2),
    ("OC2", "U118", "INA186A3IDCKR", "TI", "O2 current-sense amplifier", "SC-70-6", 0.6192, "jlc", 0.5457, "jlc", "e", 6),
    ("OC3", "U119,U120", "TLV4041R5DBVR", "TI", "O2 trip and off-time comparators", "SOT-23-5", 1.3314, "jlc", 1.0358, "jlc", "e", 10),
    ("OC4", "Q97,Q99", "BSS138", "onsemi", "O2 C_T discharge (gate OC_OK or FORCE); BL_PERMIT pull-down from latch Q", "SOT-23", 0.0713, "jlc", 0.0587, "jlc", "e", 6),
    ("OC5", "C96", "GRM31C5C1H104JA01L", "Murata", "O2 filter C_F 100 nF C0G 5 %", "1206", 0.2069, "jlc", 0.1552, "jlc", "e", 2),
    ("OC6", "C97", "CL21B106KOQNNNE", "Samsung", "O2 C_T 10 uF X7R", "0805", 0.0399, "jlc", 0.0313, "jlc", "e", 2),
    ("OC7", "R97,R98", "RT0603BRD07 (E96 0.1 %)", "Yageo", "O2 divider 715 k / 523 k 0.1 %", "0603", 0.0389, "jlc", 0.0389, "jlc", "e", 4),
    ("OC8", "U128", "SN74LVC1G02DBVR", "TI", "O2 level set: PRE_N = NOR(TRIP, FORCE)", "SOT-23-5", 0.06, "est", 0.05, "est", "e", 5),
    ("OC9", "U125", "SN74LVC1G00DBVR", "TI", "O2 clear: CLR_N = NAND(T_UP, PRE_N)", "SOT-23-5", 0.06, "est", 0.05, "est", "e", 5),
    ("OC10", "MISC32", "R_T 453k 1 %, R_D 10R, 10k + 47k BL_PERMIT, 4.7k UI_ALLOW pull-down (fail-safe locked), "
     "10k STARVE_CLR pull-up, 100k ENABLE pull-down, 100k T_UP pull-up [if open-drain], 9 x 100 nF decap", "various",
     "O2 / interlock / lock passives", "0402/0603", 0.09, "est", 0.05, "est", "e", 34),
    ("OC11", "U127", "PCA9536DGKR", "TI", "UI_ALLOW (P0) and STARVE_CLR (P1) on the MCU I2C (addr 0x41; power-on all inputs)",
     "VSSOP-8", 0.45, "est", 0.35, "est", "e", 8),
    ("OC12", "U126", "SN74LVC1G10DBVR", "TI", "FORCE = NAND3(SUP_OK, WDO, UI_ALLOW)", "SOT-23-6", 0.07, "est", 0.06, "est", "e", 6),
]
# U124 OC latch + U131 VBR_LOW_SEEN (1G74); U130 CTRL gate (1G08); U121 BRANCH_ON' AND3 (1G11); U129 Q97 gate OR (1G32);
# U123 byte-2 165
ADD_QTY = {"SN74LVC1G74DCUR": 2, "SN74LVC1G08DBVR": 1, "SN74LVC1G11DBVR": 1, "SN74LVC1G32DBVR": 1, "SN74HC165PWR": 1}
ADD_JOINTS = 16 + 5 + 6 + 5 + 16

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
    print(f"Added rows: {len(NEW)}; quantity +2 on SN74LVC1G74 (U124 OC latch, U131 VBR_LOW_SEEN), +1 on SN74LVC1G08 "
          f"(U130 TPS61169 CTRL = BL_PWM ∧ BL_EN_out), SN74LVC1G11 (U121 BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅), "
          f"SN74LVC1G32 (U129 Q97 gate = OC_OK ∨ FORCE) and SN74HC165 (U123 status byte 2). BL_EN_out uses the spare "
          f"input of the existing AND3 for BL_PERMIT (0 gates). RILIM is a value change. SMT joints +{joints}; "
          f"unique extended parts {n0} → {n1}.\n")
    print("| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |\n|---|---|---|---|")
    for q in bt.QTYS:
        print(f"| {q} | {base[q]:.2f} | {new[q]:.2f} | {new[q] - base[q]:+.2f} |")
    S["OCP-COST"] = " / ".join(f"{q}: {new[q] - base[q]:+.2f}" for q in bt.QTYS)
    S["OCP-BASE"] = " / ".join(f"{base[q]:.2f}" for q in bt.QTYS)


if __name__ == "__main__":
    main()
