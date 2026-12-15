#!/usr/bin/env python3
"""H-VA-FAULT plan rev 9 models (docs/cr3-va-fault-plan.md rev 9). Basis (lead ruling #8 7708897687): S1r hardware
auto-retry + S2a + S3 + the -20 mW enable ceiling. CALCULATIONS, NOT MEASUREMENTS.

Reuses the rev 8 models in va_fault_plan.py (bridge, mk_oc, firstsec, RW.sim) and the study helpers in va_simplify.py.
The only model change is the latch: OCL9 replaces the rev 3-8 timed/poll-clocked clear with the rev 9 clock: U124
(SN74LVC1G74) D = GND, CLK = TPL5111 DRV (rising edge every t_IP), PRE_N = TRIP_N (level, dominant), CLR_N = SUP_OK.
A clock edge clears the latch only while TRIP is low; nothing in firmware can clear it.

Sections (env R9, default all):
 T   T2 trip window: REF3125 divider pick, trip min / nom / max, headroom over the worst legal normal peak
 W   retry timer (TPL5111 t_IP window) and the WIN quiet window (RC timing, worst case)
 A   persistent-fault retry proof, VA from 1 s, 24 corners x 2 onset phases (env R9A = base v1 v2 v3 v4 to split)
 F   first second with the retry clock (fault from the event)
 D   state D with the WIN ceiling and the frame hold (env R9D = variant letters to split)
 E   luminance at the ceiling (UX question 2)
 C   cost and parts delta against rev 8 (frozen estimator, live bom-v0.csv)
 S   what depends on the store S5
Run: python va_rev9.py  (stdlib only; Linux fork for the pools)."""
import os
os.environ.setdefault("PCAP", "1.30")   # rev 11 (va_rev11.py) sets 1.28 before import
import math
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import va_fault_plan as VF   # noqa: E402
import va_simplify as VS     # noqa: E402

RW, FS, BF, CR = VF.RW, VF.FS, VF.BF, VF.CR
SECT = set(os.environ.get("R9", "T W A F D E C S").split())
K = {}


# ================================================================ latch with the rev 9 hardware retry clock
class OCL9(VF.OCL):
    """toff = ("clk", t0, P): U124 CLK edges at t0 + kP (k >= 0); an edge clears Q only while the set term is not
    active (TRIP low; with a late set dset, conservatively 'not yet armed'). PRE_N (TRIP) is level-dominant.
    q0 = True starts the run tripped (retry-from-rest variant). A numeric toff falls back to the rev 3-8 OCL."""
    def __init__(self, thr, rel, tau, toff, dset=0.0, q0=False):
        self.clk = toff if isinstance(toff, tuple) else None
        super().__init__(thr, rel, tau, 1e9 if self.clk else toff, dset)
        self.Q = bool(q0); self.tq = 0.0; self.ncl = 0

    def step(self, t, i):
        if self.clk is None:
            return super().step(t, i)
        tl = self.tl
        dt = 0.0 if tl is None else t - tl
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
        if armed and not self.Q:
            self.Q = True; self.tq = t; self.n += 1
            if self.t1 is None:
                self.t1 = t
        _, t0, per = self.clk
        if self.Q and not armed and tl is not None and t >= t0:
            if math.floor((t - t0) / per) > math.floor((tl - t0) / per) or (tl < t0 <= t):
                self.Q = False; self.ncl += 1


VF.OCL = OCL9          # mk_oc() resolves the module global at call time; pool workers fork after this


# ================================================================ T. trip window (T2)
R96_TOL9 = 0.005 + 75e-6 * 65       # WSLP1206R0200DEA 0.5 % + TCR 75 ppm/K x 65 K (octopart listing 2026-12-14) [verify Vishay sheet]
REF_TOL = 0.002 + 20e-6 * 65        # REF3125AIDBZR 0.2 % initial + 20 ppm/K max x 65 K (BOM U8 row)
DIV_TOL = 0.002                     # 2 x 0.1 % divider ratio
VOS_CMP = 0.004                     # TLV1821 V_OS max -40..125 C (SNOSDC8E 6.5: +-4 mV)
IB_CMP = 1.2e-9                     # TLV1821 I_B max -40..125 C (SNOSDC8E)
R_F, C_F, C_F_TOL, R_F_TOL = 302e3, 100e-9, 0.05, 0.001 + 25e-6 * 65
V_REF = 2.500
E96 = BF.E96
TAU9 = (R_F * (1 - R_F_TOL) * C_F * (1 - C_F_TOL), R_F * C_F, R_F * (1 + R_F_TOL) * C_F * (1 + C_F_TOL))


def t2_window(vth):
    e_v = VOS_CMP + IB_CMP * R_F
    vhi = vth * (1 + REF_TOL) * (1 + DIV_TOL) + e_v
    vlo = vth * (1 - REF_TOL) * (1 - DIV_TOL) - e_v
    imax = (vhi / (VF.G * (1 - VF.G_ERR)) + VF.VOS) / (VF.R96 * (1 - R96_TOL9))
    imin = (vlo / (VF.G * (1 + VF.G_ERR)) - VF.VOS) / (VF.R96 * (1 + R96_TOL9))
    return imin, vth / VF.G / VF.R96, imax


def pick_divider(cap):
    best = None
    for dt in (10e3, 100e3):
        for mt in E96:
            for db in (10e3, 100e3):
                for mb in E96:
                    rt, rb = mt * dt, mb * db
                    if not (20e3 <= rt + rb <= 400e3):
                        continue
                    v = V_REF * rb / (rt + rb)
                    if t2_window(v)[2] <= cap and (best is None or v > best[2]):
                        best = (rt, rb, v)
    return best


# ================================================================ W. retry timer and WIN window
TPL_ABC = (0.1972, -19.3450, 692.1201)          # SNAS659B Table 1 set 3 (10 s < T <= 100 s)
R_EXT, R_EXT_TOL = 16.9e3, 0.001 + 25e-6 * 65    # RT0603BRD0716K9L 0.1 % 25 ppm/K
TPL_ERR = {"setting (SNAS659B 6.5, excl. R_EXT)": 0.006, "oscillator": 0.005,
           "temperature 400 ppm/K max x 65 K": 400e-6 * 65, "supply 0.4 %/V x 0.2 V": 0.0008, "life": 0.0024}


def tpl_t(r):
    a, b, c = TPL_ABC
    x = r / 100.0
    return (a * x * x + b * x + c) / 100.0


def tpl_window():
    e = sum(TPL_ERR.values())
    return (tpl_t(R_EXT * (1 - R_EXT_TOL)) * (1 - e), tpl_t(R_EXT), tpl_t(R_EXT * (1 + R_EXT_TOL)) * (1 + e), e)


WIN_RT, WIN_RB = 100e3, 174e3                    # 0.1 % divider on BRANCH_ON' -> TLV1821 IN+ (k nominal)
WIN_R, WIN_C = 2.00e6, 470e-9                    # TNPW12062M00BEEA 0.1 % 25 ppm; GRM31C5C1E474JE01L C0G 5 %
V_B = (3.20, 3.45)                               # BRANCH_ON' high level (V_SYS 3.20 V min after the 1G11 drop .. max) [E]
VF_RES = 0.32                                    # residual on the timing C after >= 10 ms off: BAT54 V_F max at 1 mA (BAT54 sheet) [verify]


def win_window():
    k = WIN_RB / (WIN_RT + WIN_RB)
    ek = (VOS_CMP + IB_CMP * WIN_R) / V_B[0]
    kmin = k * (1 - DIV_TOL) - ek; kmax = k * (1 + DIV_TOL) + ek
    rcmin = WIN_R * (1 - R_EXT_TOL) * WIN_C * (1 - 0.05)
    rcmax = WIN_R * (1 + R_EXT_TOL) * WIN_C * (1 + 0.05)
    v0 = VF_RES / V_B[0]
    wmin = rcmin * math.log((1 - v0) / (1 - kmin))
    wnom = WIN_R * WIN_C * math.log(1 / (1 - k))
    wmax = rcmax * math.log(1 / (1 - kmax))
    return wmin, wnom, wmax, k


# Retry clock delay: TPL5111 DRV -> R102 2.00 M 0.1 % (TNPW12062M00BEEA, = R101) -> C100 470 nF C0G (GRM31C5C1E474JE01L, = C99), D23 BAT54
# across R102 (fast reset while DRV is low) -> U139 SN74LVC1G17 Schmitt -> U124 CLK. The clear and the branch enable
# happen D_EN after the DRV rise. TPL5111 DONE = U124 Q (rises at every set; SNAS659B 7.3.2: a DONE low-to-high
# transition asserts DRV low for the rest of the interval, the interval itself is unchanged), so a trip resets C100 and
# no clock edge can follow a set by less than D_EN min: the branch is off >= D_EN min before every retry enable, and the
# companion (OC_OK = 0 and DRV = 1 -> no frame start) gets >= D_EN min of pre-hold.
DEN_R, DEN_R_TOL = 2.00e6, 0.001 + 25e-6 * 65
DEN_C, DEN_C_LO, DEN_C_HI = 470e-9, 1 - 0.05 - 30e-6 * 65, 1 + 0.05 + 30e-6 * 65   # C0G 5 % initial, 30 ppm/K, no DC bias; same MPNs as R101/C99 (no new unique parts)
VT_P = (1.40, 2.10)        # SN74LVC1G17 VT+ at V_CC 3.2-3.45 V (BOM U38 row: 1.48-1.92 V at 3.0 V; widened) [verify SCES351 at 3.3 V]


def den_window():
    dmin = DEN_R * (1 - DEN_R_TOL) * DEN_C * DEN_C_LO * math.log((V_B[1] - VF_RES) / (V_B[1] - VT_P[0]))
    dnom = DEN_R * DEN_C * math.log(3.3 / (3.3 - 1.70))
    dmax = DEN_R * (1 + DEN_R_TOL) * DEN_C * DEN_C_HI * math.log(V_B[0] / (V_B[0] - VT_P[1]))
    return dmin, dnom, dmax


PRE9 = round(den_window()[0], 3)       # credited frame pre-hold and branch-off gap before a retry enable (= D_EN min)
GAP_DU8 = 0.208                        # s, FW-DU8-GAP (kept from rev 5): EN low >= T_DU8_GAP 211 ms - T_D 3 ms before a DU8 re-arm


# ================================================================ A. persistent-fault retry proof
def _dc_t1(p):
    """Open-loop OC trajectory (mk_oc ignores the bus voltage), so the first set time is corner-independent."""
    f, st = VF.mk_oc(p)
    dt = 1 / (VF.F * VF.N); t = 0.0
    while t < 3.2:
        f(t, 20.0); t += dt
        if st.get("t1") is not None:
            return st["t1"]
    return None


def retry_jobs(thr, rel, tau, parts):
    sh, rest_spec = VS.shapes_for(thr, tau)
    jobs = []
    meta = {"shapes": len(sh)}
    for nm, key, fa, pre in sh:
        for ph_i in (0, 2):
            t_f = 1.0 + ph_i * 0.25 / VF.F
            base = dict(rest=rest_spec(key, t_f, pre), fault=fa, t_f=t_f, ton=0.0, ios=VF.I_OS_MAX)
            never = ("clk", 1e9, 1e9)
            t1 = _dc_t1(dict(base, oc=(thr, rel, tau, never, 0.0)))
            vs = []
            if "base" in parts:
                vs.append(("base: no retry edge in the run (S1 latch)", dict(base, oc=(thr, rel, tau, never, 0.0)), 3.2))
            v1 = [p_ for p_ in parts if p_.startswith("v1")]
            phis = []
            for p_ in v1:
                phis += [float(x) for x in p_.split(":")[1].split(",")] if ":" in p_ else [0.0005, 0.002, 0.005, 0.020, 0.100, 0.300]
            if t1 is not None:
                for phi in phis:
                    vs.append((f"V1 retry edge {phi * 1e3:g} ms after the first set (P >= 28 s: one edge)",
                               dict(base, oc=(thr, rel, tau, ("clk", t1 + phi, 28.0), 0.0)), max(3.2, t1 + phi + 1.0)))
            if "v2" in parts and t1 is not None:
                for phi in (0.0, 0.005, 0.100):
                    b2 = dict(base, rest=rest_spec(key, 0.0, None), t_f=0.0)
                    vs.append((f"V2 retry from rest: tripped for >= 1.2 s, edge at 1.2 s + {phi * 1e3:g} ms",
                               dict(b2, oc=(thr, rel, tau, ("clk", 1.2 + phi, 28.0), 0.0, True)), 1.2 + phi + 2.0))
            if "v3" in parts and t1 is not None:
                vs.append(("V3 edge every 1 ms (TPL5111 or SUP_OK fault: clear as soon as TRIP falls)",
                           dict(base, oc=(thr, rel, tau, ("clk", 0.0, 0.001), 0.0)), 3.2))
            if "v4" in parts and t1 is not None:
                vs.append(("V4 late set 10 ms, retry edge 20 ms after the set",
                           dict(base, oc=(thr, rel, tau, ("clk", t1 + 0.010 + 0.020, 28.0), 0.010)), max(3.2, t1 + 1.05)))
                vs.append(("V4d double fault: late set 10 ms + edge every 1 ms (reported, not scored)",
                           dict(base, oc=(thr, rel, tau, ("clk", 0.0, 0.001), 0.010)), 3.2))
            for vn, p, T in vs:
                for v, s, cm, rm in VF.corners():
                    jobs.append(((nm, vn), v, s, RW.RS * rm, RW.C0 * cm, ("oc", p), T, 1.0, None, None, VF.PH4[ph_i]))
    return jobs, meta


# ================================================================ D. state D with the WIN ceiling and frame hold
def _d_r9(a):
    """U90 EN at t_en = 1.5 + e (I_OS max inrush 3 ms on top). Load P_CAP before and after (conservative: the branch
    is billed at the cap outside the branch-off gap), P_CAP + dp during WIN [t_en, t_en + W); 21 dBm 10 ms bursts
    every 200 ms from t_en + tau (no TX cap); island decoupled (on VBUCK, not cleared by a trip), AWAKE frames at the
    island peak for T_FR once a second at t_en + psi + k. hold: frames that would start inside WIN are deferred to
    WIN fall (a frame already running at t_en completes). b: S3 broken (island POR at t_en + b; no frames before).
    pre: retry pre-hold (companion: OC_OK = 0 and DRV = 1 -> no frame start; DRV rises >= D_EN min before the
    enable): frames that would start in [t_en - pre, t_en) are also deferred to WIN fall. gap: the branch is off for
    [t_en - gap, t_en), so the line load there is the rest load (REST_RX, bursts on top) instead of P_CAP; gap 0 is the
    rev 9 first-run billing (P_CAP right up to the enable)."""
    v, s, cm, rm, e, tau, psi, W, dp, hold, b, pre, gap = a
    t_en = 1.5 + e
    T = max(2.6, t_en + W + 1.25, (t_en + b + VF.T_BQ_MIN + 1.3) if b is not None else 0.0)
    off = t_en + tau
    pk = VF.REST_RX - VF.RX + VF.TXB
    extra = [(t_en, t_en + 0.003, VF.P_OS_NEW)]
    if b is None:
        fr = [t_en + psi + k * VF.FR_PERIOD for k in range(-3, 4)]
    else:
        tb = t_en + b
        extra.append((tb, tb + 0.001, VF.C_ISL * CR.V_ISL * CR.V_IN / 0.001))
        extra.append((tb, tb + VF.T_BOOT_RUN, CR.mw(CR.I_MCU_RUN)))
        fr = [tb + VF.T_BQ_MIN + psi % 1.0 + k * VF.FR_PERIOD for k in range(0, 4)]
    fr = [f for f in fr if 0.0 <= f < T]
    if hold and W > 0:
        h0 = t_en - pre
        inside = [f for f in fr if h0 <= f < t_en + W]
        if inside:
            # FW-FR-SPACING: a deferred frame starts at WIN fall and re-phases the schedule (frame starts >= FR_PERIOD
            # apart), so the next scheduled frame cannot follow the deferred one by less than a period.
            fr = [f for f in fr if f < h0] + [t_en + W + k * VF.FR_PERIOD for k in range(0, 4)]
    extra += [(f, f + VF.T_FR, VF.P_RAD_PK) for f in fr]
    extra = tuple(extra)
    w0, w1 = t_en, t_en + W
    g0 = t_en - gap

    def f(t, vc):
        pc = 0.0 if g0 <= t < t_en else VF.P_CAP + (dp if w0 <= t < w1 else 0.0)
        x = (t - off) % 0.2
        p = max(pc, pk) if 0 <= x < 0.010 else max(pc, VF.REST_RX)
        for (t0, t1, add) in extra:
            if t0 <= t < t1:
                p += add
        return p
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, f, T=T)
    return a + (r["va"],)


# ================================================================ C. cost
def _r(line, ref, mpn, mfr, blk, pkg, p10, p100, src, joints):
    return (line, ref, mpn, mfr, blk, pkg, p10, src, p100, src, "e", joints)


def rev9_bom():
    keep = {r[0]: r for r in VF.NEW}
    rows = [
        _r("OC1", "R96", "WSLP1206R0200DEA", "Vishay", "O2 shunt 20 mohm 0.5 % 75 ppm/K (VBUCK total)", "1206", 1.66, 1.33, "mouser", 2),
        keep["OC2"],
        _r("OC3", "U119,U138", "TLV1821DBVR", "TI", "T2 trip comparator (TRIP_N, open drain) and WIN comparator (open drain, "
           "pulled up to BRANCH_ON')", "SOT-23-5", 0.968, 0.777, "digikey", 10),
        keep["OC4"][:1] + ("Q98,Q99", "BSS138", "onsemi", "WIN ceiling step (U92 set-point tap); BL_PERMIT pull-down from BL_HOLD")
        + keep["OC4"][5:],
        keep["OC5"],
        keep["OC7"][:4] + ("T2 reference divider from REF3125 (U8), 2 x 0.1 % (values per section T)",) + keep["OC7"][5:],
        _r("R9-1", "U137", "TPL5111DDCR", "TI", "retry timer: DRV = U124 CLK, t_IP ~30 s (timer mode, DONE = U124 Q)",
           "SOT-23-6", 0.874, 0.696, "digikey", 6),
        _r("R9-2", "R100", "RT0603BRD0716K9L", "Yageo", "TPL5111 R_EXT 16.9 k 0.1 % 25 ppm/K", "0603", 0.078, 0.073, "mouser", 2),
        _r("R9-3", "C99,C100", "GRM31C5C1E474JE01L", "Murata", "WIN timing C; retry clock delay C (470 nF C0G 5 % 25 V)", "1206", 0.925, 0.430, "newark", 4),
        _r("R9-4", "R101,R102", "TNPW12062M00BEEA", "Vishay", "WIN timing R; retry clock delay R (2.00 M 0.1 % 25 ppm/K)", "1206", 0.432, 0.409, "mouser", 4),
        _r("R9-5", "D22,D23", "BAT54,215", "Nexperia", "WIN timing C fast discharge; retry-delay C reset", "SOT-23", 0.060, 0.059, "arrow", 6),
        _r("R9-6", "MISC34", "R_F 302 k 0.1 %, WIN divider 100 k / 174 k 0.1 %, 1 k discharge series, 100 k WIN pull-up, "
           "10 k TRIP_N pull-up, 3 x 100 k companion FT series (WIN, DRV, OC_OK), R_C ceiling (U92 tap, 1 %), 4 x 100 nF decap", "various",
           "rev 9 passives", "0402/0603", 0.11, 0.07, "est", 30),
    ]
    add = {"SN74LVC1G74DCUR": 2, "SN74LVC1G08DBVR": 1, "SN74LVC1G11DBVR": 1, "SN74HC165PWR": 1, "SN74LVC1G17DBVR": 1}
    return rows, add, sum(dict(VS.J, SN74LVC1G17DBVR=5)[k] * v for k, v in add.items())


def s2a_alt_rows():
    return [_r("S2-ALT", "U140", "TLV1821DBVR", "TI", "S2a alternative: separate STORE_OK comparator", "SOT-23-5", 0.968, 0.777, "digikey", 5),
            _r("S2-ALT2", "MISC35", "STORE_OK divider 2 x 0.1 %, hysteresis R, pull-up, 100 nF", "various", "S2a alternative passives",
               "0402", 0.07, 0.06, "est", 10)]


# ================================================================ main
def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 9 numbers (va_rev9.py)\n")
    print(f"Calculations, not measurements. Reuses va_fault_plan.py (bridge {VF.N} steps/cycle) and va_simplify.py; "
          f"Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, RILIM {r_new} k, I_OS max {VF.I_OS_MAX * 1e3:.0f} mA. "
          f"Sections: {' '.join(sorted(SECT))}.\n")
    thr = VF.ITR[2]
    if "T" in SECT or "A" in SECT or "F" in SECT:
        rt, rb, vth = pick_divider(VF.ITR[2])
        lo, no, hi = t2_window(vth)
        thr = hi
    if "T" in SECT:
        print("## T. T2 trip window\n")
        print(f"U118 INA186A3 (G 100, ±{VF.G_ERR:.1%}, V_OS {VF.VOS * 1e6:.0f} µV) → R_F {R_F / 1e3:.0f} k 0.1 % / C96 100 nF C0G 5 % "
              f"(τ {TAU9[0] * 1e3:.2f} / {TAU9[1] * 1e3:.2f} / {TAU9[2] * 1e3:.2f} ms) → U119 TLV1821 IN− ; IN+ = REF3125 × "
              f"{rb / 1e3:g} k / ({rt / 1e3:g} k + {rb / 1e3:g} k) = **{vth:.4f} V**. Errors: R96 ±{R96_TOL9:.3%}, REF ±{REF_TOL:.2%}, "
              f"divider ±{DIV_TOL:.1%}, comparator V_OS {VOS_CMP * 1e3:.0f} mV + I_B·R_F {IB_CMP * R_F * 1e3:.2f} mV. Divider "
              f"picked (E96 0.1 %) as the highest threshold with trip max ≤ rev 8 trip max {VF.ITR[2] * 1e3:.1f} mA.\n")
        print(f"| | trip min | nominal | trip max | max/min |\n|---|---|---|---|---|\n| rev 9 T2 | **{lo * 1e3:.1f} mA** | {no * 1e3:.1f} mA | "
              f"**{hi * 1e3:.1f} mA** | {hi / lo:.4f} |\n| rev 8 | {VF.ITR[0] * 1e3:.1f} mA | {VF.ITR[1] * 1e3:.1f} mA | {VF.ITR[2] * 1e3:.1f} mA | "
              f"{VF.ITR[2] / VF.ITR[0]:.4f} |\n")
        with Pool() as pool:
            pk = pool.map(VS._peaks_job, [0.0302])[0][1]
            ds = [x * 0.001 for x in range(200)]
            sj = [(nm, d, 0.0302) for nm in ("N2", "N3", "N4", "N5") for d in ds if VS.sep_ok(nm, d)]
            sr = pool.map(VS._sep_job, sj)
        leg = max(v for k, v in pk.items() if k.startswith("N"))
        sep = max(r[2] for r in sr)
        wl = max(leg, sep)
        print(f"Worst legal normal filtered peak at τ min (va_simplify A2 / A2b methods, recomputed): inrush on a block start "
              f"{leg * 1e3:.1f} mA; inrush separated (swept) {sep * 1e3:.1f} mA. **Headroom of trip min over the worst legal "
              f"peak {wl * 1e3:.1f} mA: {lo / wl - 1:+.1%}** (rev 8 {VF.ITR[0] / wl - 1:+.1%}). Sensitivity row S1 "
              f"{pk['S1'] * 1e3:.1f} mA ({lo / pk['S1'] - 1:+.1%}); stress S2 {pk['S2'] * 1e3:.1f} mA ({lo / pk['S2'] - 1:+.1%}).\n")
        K.update({"R9-T2-VTH": f"{vth:.4f}", "R9-T2-DIV": f"{rt / 1e3:g}k/{rb / 1e3:g}k", "R9-T2-MIN": f"{lo * 1e3:.1f}",
                  "R9-T2-NOM": f"{no * 1e3:.1f}", "R9-T2-MAX": f"{hi * 1e3:.1f}", "R9-T2-TAU": f"{TAU9[0] * 1e3:.2f}/{TAU9[1] * 1e3:.2f}/{TAU9[2] * 1e3:.2f}",
                  "R9-NORM-PK": f"{wl * 1e3:.1f}", "R9-HEADROOM": f"{lo / wl - 1:+.1%}"})
    if "W" in SECT:
        tmin, tnom, tmax, e = tpl_window()
        wmin, wnom, wmax, k = win_window()
        print("## W. Retry timer and WIN window\n")
        print(f"TPL5111 (SNAS659B) timer mode, R_EXT {R_EXT / 1e3:g} k 0.1 % 25 ppm/K: Eq. 1 / Table 1 set 3 gives t_IP "
              f"{tnom:.2f} s nominal; R_EXT ±{R_EXT_TOL:.2%} plus " + ", ".join(f"{k_} ±{v:.2%}" for k_, v in TPL_ERR.items())
              + f" (linear sum ±{e:.2%}): **t_IP {tmin:.2f} – {tmax:.2f} s**. DRV is high for t_IP − 50 ms and low for the "
              "last 50 ms; U124 clocks on the rising edge. First edge ≤ 120 ms after the TPL5111 power-up (R_EXT read), "
              "while SUP_OK still holds U124 clear (≥ 300 ms delay) and SHED is asserted.\n")
        print(f"WIN (U138 TLV1821, open drain, pulled up to BRANCH_ON'): IN+ = k·BRANCH_ON', k = {k:.4f} ({WIN_RT / 1e3:g} k / "
              f"{WIN_RB / 1e3:g} k 0.1 %); IN− = C99 {WIN_C * 1e9:.0f} nF C0G charged from BRANCH_ON' through R101 "
              f"{WIN_R / 1e6:.2f} M 0.1 %, discharged through BAT54 + 1 k when BRANCH_ON' falls. Residual after ≥ 10 ms off "
              f"≤ {VF_RES:.2f} V (BAT54 V_F max at 1 mA). Comparator V_OS ±{VOS_CMP * 1e3:.0f} mV and I_B·R "
              f"±{IB_CMP * WIN_R * 1e3:.1f} mV at BRANCH_ON' ≥ {V_B[0]:.2f} V. **WIN width {wmin * 1e3:.0f} ms min "
              f"(re-enable after ≥ 10 ms off), {wnom * 1e3:.0f} ms nominal (from cold), {wmax * 1e3:.0f} ms max.** "
              "The UX floor is ≥ 100 ms; the firmware confirmation (1.3 s) is longer than WIN max, so WIN never extends it.\n")
        dmin, dnom, dmax = den_window()
        print(f"Retry clock delay (DRV → R102 {DEN_R / 1e6:.2f} M 0.1 % → C100 470 nF C0G, BAT54 reset → U139 SN74LVC1G17 → U124 CLK): "
              f"VT+ {VT_P[0]:.2f}–{VT_P[1]:.2f} V, C ×{DEN_C_LO:.2f}–×{DEN_C_HI:.2f}, residual {VF_RES:.2f} V after the 50 ms DRV low: "
              f"**D_EN {dmin * 1e3:.0f} ms min, {dnom * 1e3:.0f} ms nominal, {dmax * 1e3:.0f} ms max** after the DRV rise. TPL5111 DONE = U124 Q: "
              "a set drives DRV low for the rest of the interval (SNAS659B 7.3.2) and resets C100, so every retry enable follows the "
              f"set by ≥ D_EN min and the branch is off for ≥ **{PRE9 * 1e3:.0f} ms** before it; the companion holds frames while "
              "OC_OK = 0 and DRV = 1, which also starts ≥ D_EN min before the enable (≥ 200 ms window + 8.02 ms frame). "
              "Retry period = t_IP (DONE does not change the interval).\n")
        K.update({"R9-DEN": f"{dmin * 1e3:.0f}/{dnom * 1e3:.0f}/{dmax * 1e3:.0f}", "R9-PRE": f"{PRE9 * 1e3:.0f}"})
        K.update({"R9-TIP": f"{tmin:.2f}/{tnom:.2f}/{tmax:.2f}", "R9-WIN": f"{wmin * 1e3:.0f}/{wnom * 1e3:.0f}/{wmax * 1e3:.0f}"})
    if "A" in SECT:
        parts = os.environ.get("R9A", "base v1 v2 v3 v4").split()
        rel = thr                    # TLV1821 has no hysteresis: release = trip (conservative earliest release)
        tau = TAU9[2]
        jobs, meta = retry_jobs(thr, rel, tau, parts)
        with Pool() as pool:
            res = pool.map(VF.bridge, jobs, chunksize=4)
        print(f"## A. Persistent single fault with the hardware retry, VA from 1 s ({' '.join(parts)})\n")
        print(f"Trip {thr * 1e3:.1f} mA (rev 9 max), release = trip (no hysteresis; earliest release), τ max {tau * 1e3:.2f} ms, "
              f"branch off {VF.T_D * 1e3:.0f} ms after the set, on at once after a clear. The branch enable is credited "
              "only through Q (the direct TRIP_N input of U121 is not credited). Radar island on VBUCK through trips. "
              f"{meta['shapes']} fault shapes (va_simplify shapes_for at the rev 9 trip) × 2 onset phases × 24 corners × "
              f"variants: {len(jobs)} runs. Fault current is any branch load up to I_OS max: BL_HOLD and the dark "
              "backlight are not credited.\n")
        print("| Variant | Sets (max per run) | Worst VA from 1 s | Worst shape | ≤ 5.1? |\n|---|---|---|---|---|")
        vn_all = []
        for r in res:
            if r["tag"][1] not in vn_all:
                vn_all.append(r["tag"][1])
        worst = 0.0
        for vn in vn_all:
            rr = [r for r in res if r["tag"][1] == vn]
            m = max(rr, key=lambda r: r["va"])
            nt = max(r["st"].get("n", 0) for r in rr)
            scored = not vn.startswith("V4d")
            if scored:
                worst = max(worst, m["va"])
            print(f"| {vn} | {nt} | {m['va']:.3f} | {m['tag'][0]} | "
                  f"{('yes' if m['va'] <= VF.LIM2F else '**NO**') if scored else 'not scored (double fault)'} |")
            K["R9-A-" + vn.split()[0] + "".join("_" + x.replace(" ", "") for x in __import__("re").findall(r"[\d.]+ ms", vn))] = f"{m['va']:.3f}"
        print(f"\nWorst scored single-fault VA from 1 s in this run: **{worst:.3f} VA** (limit {VF.LIM2F}).\n")
        K["R9-A-WORST-" + "-".join(parts)] = f"{worst:.3f}"
        if "v1" in " ".join(parts):
            print("V1 retry edges are placed relative to the first set, which is corner-independent (the OC trajectory is "
                  "open loop in mk_oc); with P ≥ 28 s only one edge falls inside the run.\n")
    if "F" in SECT:
        print("## F. First second with the retry clock (fault from the event, power-up hold not credited)\n")
        tau = TAU9[2]
        rows = []
        for kind in ("hard", "extremal"):
            for cn, clk in (("edge every 1 ms (V3)", ("clk", 0.0, 0.001)), ("edges at 0.3 s + 28 k", ("clk", 0.3, 28.0)),
                            ("edges at 0.6 s + 28 k", ("clk", 0.6, 28.0))):
                fsp = dict(kind=kind, b=0.0, ios=VF.I_OS_MAX, oc=(thr, thr, tau, clk))
                with Pool() as pool:
                    rr = pool.map(VS._fs_run, [(fsp, j) for j in VS.fs_jobs()], chunksize=4)
                rows.append((kind, cn, max(r[8] for r in rr), max(r[10] for r in rr)))
        print("| Shape | Clock | First second | From 1 s |\n|---|---|---|---|")
        for kind, cn, a1, a2 in rows:
            print(f"| {kind} | {cn} | {a1:.2f} | {a2:.3f} |")
        fs = max(r[2] for r in rows)
        print(f"\nFirst second worst **{fs:.2f} VA** (limit {VF.LIM1F}).\n")
        K["R9-FS"] = f"{fs:.2f}"
    if "D" in SECT:
        wmin = win_window()[0]
        P = PRE9
        V = {"a": ("reference: island decoupled, no ceiling, no hold, gap 0", 0.0, False, wmin, None, 0.0, 0.0),
             "p": (f"**rev 9 retry enable: ceiling −20 mW, WIN hold, pre-hold and branch-off gap {P * 1e3:.0f} ms (D_EN min, DONE = Q), W min**", -0.020, True, wmin, None, P, P),
             "q": (f"rev 9 retry enable without the ceiling (WIN hold, pre-hold and gap {P * 1e3:.0f} ms)", 0.0, True, wmin, None, P, P),
             "s": (f"retry enable, DONE path failed (gap 0; ceiling, WIN hold, pre-hold {P * 1e3:.0f} ms)", -0.020, True, wmin, None, P, 0.0),
             "r": ("retry enable, pre-hold and gap 210 ms (sensitivity: 200 ms window + frame)", -0.020, True, wmin, None, 0.210, 0.210),
             "k": (f"retry enable, W = 100 ms (UX floor), pre-hold and gap {P * 1e3:.0f} ms", -0.020, True, 0.100, None, P, P),
             "h": (f"**rev 9 boot / DU8 / AC-return enable: island off (U117 cleared by the shed), RADAR_EN after the 1.3 s confirmation (island POR at t_en + 1.30 s), gap {GAP_DU8 * 1e3:.0f} ms (FW-DU8-GAP)**", -0.020, True, wmin, 1.30, 0.0, GAP_DU8),
             "m": ("boot / DU8 / AC-return, FW-DU8-GAP broken: gap 100 ms (CR-1 qualification only), island POR at t_en + 1.30 s", -0.020, True, wmin, 1.30, 0.0, 0.100),
             "g": (f"boot / DU8 / AC-return, sensitivity: RADAR_EN early, island POR at t_en + 0.10 s, gap {GAP_DU8 * 1e3:.0f} ms", -0.020, True, wmin, 0.10, 0.0, GAP_DU8),
             "n": (f"island off, S3 broken: island POR at the enable (b = 0), gap {GAP_DU8 * 1e3:.0f} ms", -0.020, True, wmin, 0.0, 0.0, GAP_DU8)}
        pick = os.environ.get("R9D", "".join(V)).strip()
        pick = "".join(V) if pick == "-" else pick
        wc = (33.0, 0.5, 0.8, 0.95)
        es = [x * 0.002 for x in range(5)]
        ts = [x * 0.006 for x in range(34)]
        ps = sorted({-0.500, -0.400, -PRE9 - 0.001, -PRE9, -PRE9 + 0.001, -0.300, -0.250, -0.211, -0.210, -0.209, -0.200,
                     -0.150, -0.100, -0.060, -0.030, -0.008, -0.004, -0.001, 0.0, 0.004, 0.010, 0.030, 0.100, 0.500})
        jb = [wc + (e, t, p, V[k][3], V[k][1], V[k][2], V[k][4], V[k][5], V[k][6]) for k in pick for e in es for t in ts for p in ps]
        with Pool() as pool:
            ra = pool.map(_d_r9, jb, chunksize=8)
        key = lambda r: (r[7], r[8], r[9], r[10], r[11], r[12])     # W, dp, hold, b, pre, gap
        best = {}
        for r in ra:
            if key(r) not in best or r[-1] > best[key(r)][-1]:
                best[key(r)] = r
        jr = []
        for r in best.values():
            for de in (-0.001, 0.0, 0.001):
                for dt_ in (-0.003, 0.0, 0.003):
                    e = min(max(r[4] + de, 0.0), 0.008); t = (r[5] + dt_) % 0.2
                    for v, s, cm, rm in VF.corners():
                        jr.append((v, s, cm, rm, e, t) + r[6:13])
        with Pool() as pool:
            rb = pool.map(_d_r9, jr, chunksize=8)
        for r in rb:
            if r[-1] > best[key(r)][-1]:
                best[key(r)] = r
        print("## D. State D (U90 enable) with the WIN ceiling and the frame hold, VA from 1 s\n")
        print(f"Stage A {len(jb)} runs at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (e 0–8 ms step 2, burst τ 0–198 ms step 6, frame ψ "
              f"{', '.join(f'{p * 1e3:g}' for p in ps)} ms); stage B {len(jr)} runs (neighbours × 24 corners). 21 dBm bursts, no "
              f"TX cap. Island peak {VF.P_RAD_PK * 1e3:.0f} mW for {VF.T_FR * 1e3:.2f} ms per frame on top (throttle not "
              "credited). Load billed at P_CAP outside the branch-off gap before the enable; inside it, the rest load REST_RX "
              f"({VF.REST_RX * 1e3:.0f} mW) with the bursts on top.\n")
        print("| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |\n|---|---|---|---|---|")
        for k in pick:
            nm, dp, hold, W, b, pre, gap = V[k]
            r = best[(W, dp, hold, b, pre, gap)]
            print(f"| {k}: {nm} | {W * 1e3:.0f} ms | {r[-1]:.5f} | {(3.25 - r[-1]) * 1e3:+.1f} mVA | {r[0]} VAC, {r[1]} Ω, C ×{r[2]}, "
                  f"R_S ×{r[3]}, e {r[4] * 1e3:.1f} ms, τ {r[5] * 1e3:.1f} ms, ψ {r[6] * 1e3:g} ms |")
            K[f"R9-D-{k}"] = f"{r[-1]:.5f}"
        print()
    if "E" in SECT:
        print("## E. Luminance at the ceiling (UX question 2)\n")
        cpm = 595.0 / 140.0
        def inv(pw):
            lo_, hi_ = 0.0, float(BF.LED_MAX)
            if pw <= BF.led_w(0.001):
                return 0.0
            for _ in range(40):
                m = (lo_ + hi_) / 2
                if BF.led_w(m) <= pw: lo_ = m
                else: hi_ = m
            return lo_
        print(f"Line-only LED (store below V_RES under S2a, or no store): LED power = I_CAP min × VBUCK min − rest. Min panel "
              f"{cpm:.2f} cd/m² per mA (595 cd/m² at 140 mA, parts-selection §3.9); 300 cd/m² needs {300 / cpm:.1f} mA.\n")
        print("| Set point | Rest | LED mA | cd/m² (min panel) | vs 300 cd/m² |\n|---|---|---|---|---|")
        for pn, pc in (("P_CAP 1.30 W", VF.P_CAP), ("ceiling −20 mW", VF.P_CAP - 0.020), ("ceiling −22.75 mW (nominal 1.75 %)", VF.P_CAP * (1 - 0.0175))):
            for rn, rest in (("REST_AWAKE", BF.REST_AWAKE), ("REST_MAX", BF.REST_MAX)):
                pw = BF.throttle(pc)[0] * BF.VBUCK_MIN - rest
                ma = min(inv(pw), BF.LED_MAX)
                print(f"| {pn} | {rn} {rest * 1e3:.0f} mW | {ma:.1f} | {ma * cpm:.0f} | {ma * cpm - 300:+.0f} |")
                K[f"R9-E-{pn.split()[0]}-{pn.split()[1] if len(pn.split()) > 1 else ''}-{rn}"] = f"{ma * cpm:.0f}"
        print(f"\nWith the store above V_RES the boost supplies the deficit, so the ceiling costs the store ≤ 20 mW × WIN max, "
              f"not luminance. Normal sequencing keeps the backlight dark through WIN (confirmation ≥ 1.3 s > WIN max).\n")
    if "C" in SECT:
        print("## C. Cost and parts delta (frozen estimator bom_totals.py variant e, live bom-v0.csv)\n")
        nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
        d8, n0, n8, j8, p8, Q = VS.cost_delta(nr, aq, aj)
        rows, add, aj9 = rev9_bom()
        d9, _, n9, j9, p9, _ = VS.cost_delta(rows, add, aj9)
        dA, _, nA, jA, pA, _ = VS.cost_delta(rows + s2a_alt_rows(), add, aj9)
        print("| Build | Δ qty " + " | Δ qty ".join(str(q) for q in Q) + " | unique ext. parts | added SMT joints | added parts |\n|---|"
              + "---|" * (len(Q) + 3))
        for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("**rev 9**", d9, n9, j9, p9), ("rev 9 with the separate STORE_OK comparator", dA, nA, jA, pA)):
            print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
        print("\n| Rev 9 vs rev 8 | " + " | ".join(f"{d9[q] - d8[q]:+.2f}" for q in Q) + " |\n|---|" + "---|" * len(Q) + "\n")
        K["R9-COST"] = " / ".join(f"{d9[q]:+.2f}" for q in Q)
        K["R9-COST-VS-R8"] = " / ".join(f"{d9[q] - d8[q]:+.2f}" for q in Q)
        print("Rev 9 new / changed rows:\n")
        print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
        for r in rows:
            print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
        print(f"\nLogic added to existing BOM lines: {add}.\n")
    if "S" in SECT:
        print("## S. Items that depend on the store S5 (#9 may change it)\n")
        for s_ in ("V_RES 1.06 V and the U96 STORE_OK threshold (S2a); DU1 entry keyed to STORE_OK",
                   "S2a blank length (DU8 re-arm 373 / 816 ms) only matters below V_RES; frequency depends on how often a store is below V_RES",
                   "luminance during WIN with BL_EN high above V_RES (boost covers the 20 mW ceiling step)",
                   "store debit per enable ≤ 20 mW × WIN max",
                   "U94 TPS61021A input range versus the new STORE_OK threshold",
                   "nothing in the retry proof, T2 window, WIN or state D depends on the store (P_CAP billing, store not credited)"):
            print(f"- {s_}")
        print()
    print("## Keys\n")
    for k_, v_ in K.items():
        print(f"- {k_}: {v_}")


if __name__ == "__main__":
    main()
