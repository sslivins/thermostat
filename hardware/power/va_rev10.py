#!/usr/bin/env python3
"""H-VA-FAULT plan rev 10 models (docs/cr3-va-fault-plan.md rev 10). CALCULATIONS, NOT MEASUREMENTS.

Rev 10 closes the rev 9 parts-review return (#8 7712595479, F1-F7) and the UX nits (#8 7712535192):
 - F1: the retry clear is a 2-flip-flop synchroniser (U140 -> U124, both PRE_N = TRIP_N, CLR_N = SUP_OK, clocked by the
   free-running TPL5111 DRV through U139). The first clock edge after a set only loads U140 (D = GND -> Q_B low); the
   next edge, one full t_IP later, clears U124. Off time >= t_IP min after any set, independent of DONE (DONE = GND),
   of the clock phase and of firmware. The rev 9 R102/C100/D23 delay and DONE = Q are removed.
 - F2: sampled maxima are replaced by a dynamic-programming upper bound (vadp.py) over every admissible sensed-current
   waveform, every enable/disable pattern and every initial state, with a forward lower bound and grid refinement.
 - F3: INA190A3 (0.3555 % gain error), 1 % C0G C96, trip max <= 0.600 A, normal peaks at the exact tau min.
 - F4/F5/F7 and the first second: sections D, G, S, F.
Sections (env R10, default all): T W B F D G E S C.  R10B splits B (phase corners refine); R10F splits F (b1 b2).
Run on Linux (fork pools; numba for B and F)."""
import os
os.environ.setdefault("PCAP", "1.30")   # rev 11 (va_rev11.py) sets 1.28 before import
import math
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import va_fault_plan as VF   # noqa: E402
import va_simplify as VS     # noqa: E402
import va_rev9 as R9         # noqa: E402

RW, FS, BF, CR = VF.RW, VF.FS, VF.BF, VF.CR
SECT = set(os.environ.get("R10", "T W R B F D G E S C").split())
PHDIV = int(os.environ.get("R10PHDIV", "8"))      # B phase sweep: phi_AC = k pi / PHDIV
FPHDIV = int(os.environ.get("R10FPHDIV", "8"))    # F phase sweep: phi_AC = k pi / FPHDIV
FOS = os.environ.get("R10FO", "")                   # F b2 window offsets (ms, comma list); empty = default set
FEN = float(os.environ.get("R10FEN", "0.1"))       # F b2 earliest enable after the source return (s)
K = {}

# ================================================================ T. trip window (T2, rev 10 parts)
G10 = 100.0                                        # INA190A3 gain (SBOS863)
G_ERR10 = 0.003555                                 # INA190 gain error max 0.3 % + drift x 65 K [verify SBOS863 6.5 at the A3 gain]
VOS10_TERMS = {"V_OS max (V_CM 12 V, 25 C)": 15e-6, "V_OS drift 0.08 uV/K x 65 K": 5.2e-6,
               "PSRR (V_S 3.2-3.45 V)": 8.25e-6, "CMRR (V_CM 3.0-3.6 V)": 2.1e-6, "REF/RVRR": 6.6e-6}
VOS10 = sum(VOS10_TERMS.values())                  # 37.2 uV RTI [verify SBOS863 6.5]
R96_TOL10 = R9.R96_TOL9                            # WSLP1206R0200DEA 0.5 % + 75 ppm/K x 65 K
REF_TOL10 = R9.REF_TOL + 0.00019                   # REF3125 0.2 % + 20 ppm/K x 65 K + line/load regulation [verify SBOS???]
DIV_TOL = R9.DIV_TOL
VOS_CMP, IB_CMP = R9.VOS_CMP, R9.IB_CMP
R_F = R9.R_F
R_F_TOL = R9.R_F_TOL                               # 0.1 % + 25 ppm/K x 65 K
C_F = 100e-9
C_F_TOL10 = 0.01 + 30e-6 * 65                      # GCM31C5C1H104FA16L C0G 1 %, +-30 ppm/K x 65 K, no DC bias
TAU10 = (R_F * (1 - R_F_TOL) * C_F * (1 - C_F_TOL10), R_F * C_F, R_F * (1 + R_F_TOL) * C_F * (1 + C_F_TOL10))
TRIP_CAP = 0.600                                   # A, rev 10 ceiling on trip max (F2 margin)
V_REF = 2.500


def t2_window(vth, rth=0.0):
    e_v = VOS_CMP + IB_CMP * (R_F + rth)
    vhi = vth * (1 + REF_TOL10) * (1 + DIV_TOL) + e_v
    vlo = vth * (1 - REF_TOL10) * (1 - DIV_TOL) - e_v
    imax = (vhi / (G10 * (1 - G_ERR10)) + VOS10) / (VF.R96 * (1 - R96_TOL10))
    imin = (vlo / (G10 * (1 + G_ERR10)) - VOS10) / (VF.R96 * (1 + R96_TOL10))
    return imin, vth / G10 / VF.R96, imax


def pick_divider(cap=TRIP_CAP):
    best = None
    for dt in (10e3, 100e3):
        for mt in BF.E96:
            for db in (10e3, 100e3):
                for mb in BF.E96:
                    rt, rb = mt * dt, mb * db
                    if not (20e3 <= rt + rb <= 400e3):
                        continue
                    v = V_REF * rb / (rt + rb)
                    rth = rt * rb / (rt + rb)
                    if t2_window(v, rth)[2] <= cap and (best is None or v > best[2]):
                        best = (rt, rb, v, rth)
    return best


def _pk_job(a):
    nm, tau = a
    VS.init()
    _, pat, txs, rs_, inr, rc = [c for c in VS.CASES if c[0] == nm][0]
    return nm, VS.filt_peak_ss(VF.normal_wave(pat, txs, rs_, inr, rc), tau)


def _sep_job(a):
    nm, d, tau = a
    VS.init()
    _, pat, txs, rs_, inr, rc = [c for c in VS.CASES if c[0] == nm][0]
    w0 = VF.normal_wave(pat, txs, rs_, False, rc)
    t0 = 1.0 + d
    return nm, d, VS.filt_peak_ss(lambda t: w0(t) + (VF.I_OS_MAX if t0 <= t < t0 + 0.003 else 0.0), tau)


# ================================================================ W. retry clock (2-FF) and WIN
LVC74 = {"t_su": 1.2e-9, "t_h": 1.2e-9, "t_rec": 1.4e-9, "f_max_MHz": 175}   # SN74LVC1G74 at 3.3 V, -40..85 C (SCES431) [verify 125 C row]
SYNC_R, SYNC_C = 330.0, 22e-12                     # Q_B -> D_A hold-time RC (1 %, C0G 5 %)
V_IH_LVC = 2.0                                     # LVC1G74 V_IH at V_CC 2.7-3.6 V
C99_MAX = R9.WIN_C * (1 + 0.05 + 30e-6 * 65)
R_DIS = 1.0e3


def win_after_off(toff):
    """WIN width (min) after the branch was off for toff: C99 discharges through BAT54 + 1 k toward the BAT54 floor."""
    vres = R9.VF_RES + (R9.V_B[1] - R9.VF_RES) * math.exp(-toff / (R_DIS * C99_MAX))
    k = R9.WIN_RB / (R9.WIN_RT + R9.WIN_RB)
    ek = (VOS_CMP + IB_CMP * R9.WIN_R) / R9.V_B[0]
    kmin = k * (1 - DIV_TOL) - ek
    rcmin = R9.WIN_R * (1 - R9.R_EXT_TOL) * R9.WIN_C * (1 - 0.05 - 30e-6 * 65)
    v0 = min(vres / R9.V_B[0], 0.999)
    if v0 >= kmin:
        return 0.0, vres
    return rcmin * math.log((1 - v0) / (1 - kmin)), vres


# ================================================================ R. rev 10b qualified-rise delay on RUN_ON_AC (lead ruling)
# LINE_Q = RUN_ON_AC AND LL_OK (U144 SN74LVC1G08; LL_OK = U78 TLV7011 output before the SHED latch [verify net at schematic])
# charges C101 (470 nF C0G, C99 MPN) through R103 || R104 (2 x TNPW12062M00BEEA 2.00 M 0.1 %, R101 MPN) = 1.00 M;
# D24 BAT54 + R105 220 R discharge C101 into LINE_Q when it falls. U143 TLV1821 (open drain): IN+ = C101, IN- = k LINE_Q
# (100 k / 174 k 0.1 %, the WIN divider values), output pulled up to LINE_Q (100 k) = RUN_DLY. U146 SN74LVC1G08:
# RUN_Q = RUN_ON_AC AND RUN_DLY replaces RUN_ON_AC at the U121 input, so BRANCH_ON' falls with RUN_ON_AC through two
# gate delays and rises only when LINE_Q has been high for the delay. Ratiometric (charge source and divider are LINE_Q).
DLY_R = 1.00e6
DLY_C = 470e-9
DLY_CTOL = 0.05 + 30e-6 * 65
DLY_RDIS = 220.0
DLY_REQ = float(os.environ.get("R10DREQ", "0.300"))   # s, required qualified-rise delay (lead ruling)
T_LL = 1.0e-4                                          # s, LL_OK response after V_bus < V_LL (TLV7011 t_pd + input RC) [E, verify]
LVC08_TPD = 4.0e-9                                     # s, SN74LVC1G08 t_pd max at 3.3 V (SCES217) [verify]


def dly_window():
    k = R9.WIN_RB / (R9.WIN_RT + R9.WIN_RB)
    ek = (VOS_CMP + IB_CMP * DLY_R) / R9.V_B[0]
    kmin, kmax = k * (1 - DIV_TOL) - ek, k * (1 + DIV_TOL) + ek
    rcmin = DLY_R * (1 - R9.R_EXT_TOL) * DLY_C * (1 - DLY_CTOL)
    rcmax = DLY_R * (1 + R9.R_EXT_TOL) * DLY_C * (1 + DLY_CTOL)
    v0 = R9.VF_RES / R9.V_B[0]
    return (rcmin * math.log((1 - v0) / (1 - kmin)), DLY_R * DLY_C * math.log(1 / (1 - k)),
            rcmax * math.log(1 / (1 - kmax)), k)


def dly_after_off(toff):
    """Minimum delay after LINE_Q was low for toff (C101 from the LINE_Q max toward the BAT54 floor, slowest C)."""
    vres = R9.VF_RES + (R9.V_B[1] - R9.VF_RES) * math.exp(-toff / (DLY_RDIS * DLY_C * (1 + DLY_CTOL)))
    k = R9.WIN_RB / (R9.WIN_RT + R9.WIN_RB)
    kmin = k * (1 - DIV_TOL) - (VOS_CMP + IB_CMP * DLY_R) / R9.V_B[0]
    rcmin = DLY_R * (1 - R9.R_EXT_TOL) * DLY_C * (1 - DLY_CTOL)
    v0 = min(vres / R9.V_B[0], 0.999)
    if v0 >= kmin:
        return 0.0, vres
    return rcmin * math.log((1 - v0) / (1 - kmin)), vres


def dly_tfull(req=None):
    req = DLY_REQ if req is None else req
    lo, hi = 0.0, 0.05
    for _ in range(60):
        m = (lo + hi) / 2
        if dly_after_off(m)[0] >= req:
            hi = m
        else:
            lo = m
    return hi


def dip_floor(ith):
    """Lowest bulk voltage reachable while LINE_Q was low for < t_full (so the delay may be short): V_LL min minus the
    drain over t_full + T_LL at the maximum bulk draw (rail at its maximum with the branch at the trip ceiling, / eta),
    from C_bulk min (C0 x 0.8). Iterated because the drain current rises as the bulk falls."""
    t = dly_tfull() + T_LL
    p_rail = VF.REST_RX + (VF.TXB - VF.RX) + VF.P_RAD_PK + ith * 3.45
    p_bulk = p_rail / RW.ETA
    v = 16.33
    for _ in range(50):
        v = 16.33 - p_bulk * t / (RW.C0 * 0.8 * v)
    return v, t, p_bulk


# ================================================================ B. DP bound from 1 s
def dp_prob(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=100, **kw):
    import vadp
    return vadp.Prob(vrms, rext, RW.RS * rm, RW.C0 * cm, N, ith, tau, VF.I_OS_MAX, VF.VMAX, RW.ETA, RW.VD, RW.R_PFB,
                     RW.V_PFB_D, VF.REST_RX + VF.P_RAD_PK, VF.TXB - VF.RX, phi_b, kw.pop("T_hist", 0.1), 0.2,
                     phi_ac=phi_ac, **kw)


def dp_va(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=100, keep=False, **kw):
    import vadp
    p = dp_prob(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=N, **kw)
    r = vadp.run(p, keep=keep)
    lb = vadp.forward(p, r) if keep else None
    return r, lb


# ================================================================ D. state D, rev 10 frame hold
L_RD = 50e-6          # s, companion WIN read latency before a frame start [E]
GAP_RETRY = 0.5       # s, branch off before a retry enable is >= t_IP min (29 s); 0.5 s covers the 200 ms window
GAP_DU8 = R9.GAP_DU8
CEIL = float(os.environ.get("R10CEIL", "0.040"))   # W, minimum WIN ceiling step (rev 10: 40 mW; rev 9: 20 mW; rev 11: 100 mW)
ONSET = float(os.environ.get("R10ONSET", "0.0"))   # s, ceiling onset after the enable (rev 11: U92 settle, 2 ms)


def hold_frames(fr, t_en, W, L, per):
    """Frames scheduled in [t_en + L, t_en + W) start at WIN fall; every start is >= the last ACTUAL start + per."""
    out, last = [], None
    for f in sorted(fr):
        if W > 0 and t_en + L <= f < t_en + W:
            f = t_en + W
        if last is not None and f < last + per:
            f = last + per
        out.append(f)
        last = f
    return out


def _d_r10(a):
    v, s, cm, rm, e, tau, psi, W, dp, hold, b, gap, inr = a
    t_en = 1.5 + e
    T = max(2.6, t_en + W + 1.25, (t_en + b + VF.T_BQ_MIN + 1.3) if b is not None else 0.0)
    off = t_en + tau
    pk = VF.REST_RX - VF.RX + VF.TXB
    extra = [(t_en, t_en + inr, VF.P_OS_NEW)]
    if b is None:
        fr = [t_en + psi + k * VF.FR_PERIOD for k in range(-3, 4)]
    else:
        tb = t_en + b
        extra.append((tb, tb + 0.001, VF.C_ISL * CR.V_ISL * CR.V_IN / 0.001))
        extra.append((tb, tb + VF.T_BOOT_RUN, CR.mw(CR.I_MCU_RUN)))
        fr = [tb + VF.T_BQ_MIN + psi % 1.0 + k * VF.FR_PERIOD for k in range(0, 4)]
    if hold:
        fr = hold_frames(fr, t_en, W, L_RD, VF.FR_PERIOD)
    fr = [f for f in fr if 0.0 <= f < T]
    extra += [(f, f + VF.T_FR, VF.P_RAD_PK) for f in fr]
    extra = tuple(extra)
    w0, w1, g0 = t_en + ONSET, t_en + W, t_en - gap   # rev 11: ceiling onset delay (U92 settle) after the enable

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


# ================================================================ G. WIN ceiling step network
U92_RT, U92_RB, U92_TOL = 2.37e3, 1.00e3, 0.001    # U92 set-point divider from REF3125 [E: verify at schematic]
RDS_Q98 = float(os.environ.get("R10RDSQ98", "10.0"))   # BSS138 R_DS(on) bound at V_GS 3.2 V (as VF.R_DSON) [E]; rev 11 env
RC_TOL = 0.01 + 100e-6 * 65                        # R_C 1 % 100 ppm/K


def step_frac(rc):
    rth_lo = (U92_RT * (1 - U92_TOL)) * (U92_RB * (1 - U92_TOL)) / (U92_RT * (1 - U92_TOL) + U92_RB * (1 - U92_TOL))
    rth_hi = (U92_RT * (1 + U92_TOL)) * (U92_RB * (1 + U92_TOL)) / (U92_RT * (1 + U92_TOL) + U92_RB * (1 + U92_TOL))
    rth = U92_RT * U92_RB / (U92_RT + U92_RB)
    fmin = rth_lo / (rth_lo + rc * (1 + RC_TOL) + RDS_Q98)
    fnom = rth / (rth + rc)
    fmax = rth_hi / (rth_hi + rc * (1 - RC_TOL))
    return fmin, fnom, fmax, rth


def pick_rc(pmin=None):
    pmin = CEIL if pmin is None else pmin
    best = None
    for dec in (1e3, 10e3):
        for m in BF.E96:
            rc = m * dec
            fmin, fnom, fmax, _ = step_frac(rc)
            if fmin * VF.P_CAP >= pmin and (best is None or rc > best):
                best = rc
    return best


# ================================================================ C. cost
_r = R9._r


def rev10_bom(b10=False):
    rows9, add9, _ = R9.rev9_bom()
    rows = []
    for r in rows9:
        if r[0] == "OC2":
            r = _r("OC2", "U118", "INA190A3IDCKR", "TI", "O2 current-sense amplifier (gain 100, 0.3 % gain error)", "SC-70-6",
                   1.602, 1.305, "digikey", 6)
        elif r[0] == "OC5":
            r = _r("OC5", "C96", "GCM31C5C1H104FA16L", "Murata", "O2 filter C_F 100 nF C0G 1 % (TME 69 / Future 2,000 reel, "
                   "franchised stock thin)", "1206", 1.293, 0.791, "tme", 2)
        elif r[0] == "OC7":
            r = r[:4] + ("T2 reference divider from U142 REF3125 (dedicated), 2 x 0.1 % (values per section T)",) + r[5:]
        elif r[0] == "R9-1":
            r = _r("R9-1", "U137", "TPL5111DDCR", "TI", "retry clock: free-running DRV (DONE = GND), t_IP ~30 s -> U139 -> "
                   "U140/U124 CLK", "SOT-23-6", 0.874, 0.696, "digikey", 6)
        elif r[0] == "R9-3":
            r = _r("R9-3", "C99", "GRM31C5C1E474JE01L", "Murata", "WIN timing C 470 nF C0G 5 %", "1206", 0.925, 0.430, "newark", 2)
        elif r[0] == "R9-4":
            r = _r("R9-4", "R101", "TNPW12062M00BEEA", "Vishay", "WIN timing R 2.00 M 0.1 % 25 ppm/K", "1206", 0.432, 0.409, "mouser", 2)
        elif r[0] == "R9-5":
            r = _r("R9-5", "D22", "BAT54,215", "Nexperia", "WIN timing C fast discharge", "SOT-23", 0.060, 0.059, "arrow", 3)
        elif r[0] == "R9-6":
            r = _r("R9-6", "MISC34", "R_F 302 k 0.1 %, WIN divider 100 k / 174 k 0.1 %, 1 k discharge, 100 k WIN pull-up, "
                   "10 k TRIP_N pull-up, 1 x 100 k companion FT series (WIN), R_C ceiling (U92 tap, 1 %), 330 R 1 % + 22 pF C0G "
                   "(sync hold RC), 100 nF T2 divider midpoint, 5 x 100 nF decap", "various", "rev 10 passives", "0402/0603",
                   0.11, 0.07, "est", 30)
        if b10 and r[0] == "OC3":
            r = r[:1] + ("U119,U138,U143",) + r[2:4] + (r[4] + "; rev 10b U143 RUN_DLY qualified-rise comparator",) + r[5:11] + (r[11] + 5,)
        rows.append(r)
    if b10:
        rows = [(_r("R9-3", "C99,C101", "GRM31C5C1E474JE01L", "Murata", "WIN timing C; rev 10b RUN_DLY delay C (470 nF C0G 5 %)",
                    "1206", 0.925, 0.430, "newark", 4) if r[0] == "R9-3" else
                 _r("R9-4", "R101,R103,R104", "TNPW12062M00BEEA", "Vishay", "WIN timing R; rev 10b RUN_DLY R (2 x 2.00 M in parallel = "
                    "1.00 M, 0.1 %)", "1206", 0.432, 0.409, "mouser", 6) if r[0] == "R9-4" else
                 _r("R9-5", "D22,D24", "BAT54,215", "Nexperia", "WIN timing C discharge; rev 10b RUN_DLY C discharge", "SOT-23",
                    0.060, 0.059, "arrow", 6) if r[0] == "R9-5" else r) for r in rows]
        rows.append(_r("R10B-1", "MISC36", "RUN_DLY divider 100 k / 174 k 0.1 %, R105 220 R 1 %, 100 k RUN_DLY pull-up, 3 x 100 nF "
                       "decap (U143, U144, U146)", "various", "rev 10b passives", "0402/0603", 0.04, 0.03, "est", 12))
    add = dict(add9)
    if b10:
        add["SN74LVC1G08DBVR"] = add9["SN74LVC1G08DBVR"] + 2   # U144 LINE_Q, U146 RUN_Q
    add["SN74LVC1G74DCUR"] = add9["SN74LVC1G74DCUR"] + 1      # U140 synchroniser stage
    add["REF3125AIDBZR"] = 1                                   # U142 dedicated T2 reference (F3: U8 also sets U92 / U78 / ADC)
    return rows, add, sum(dict(VS.J, SN74LVC1G17DBVR=5, REF3125AIDBZR=3)[k] * v for k, v in add.items())


# ================================================================ main
def sec_T():
    rt, rb, vth, rth = pick_divider()
    lo, no, hi = t2_window(vth, rth)
    print("## T. T2 trip window (rev 10 parts)\n")
    print(f"U118 INA190A3 (G {G10:.0f}, gain error ±{G_ERR10:.4%}, V_OS RTI {VOS10 * 1e6:.1f} µV = "
          + " + ".join(f"{k} {v * 1e6:.2f}" for k, v in VOS10_TERMS.items())
          + f") → R_F {R_F / 1e3:.0f} k ±{R_F_TOL:.4%} / C96 100 nF C0G ±{C_F_TOL10:.3%} (1 % + 30 ppm/K × 65 K) → U119 TLV1821 "
          f"IN−; IN+ = **U142 REF3125 (dedicated to T2; same MPN as U8, which also sets the U92 throttle, U78 low line and the "
          f"ADC)** × {rb / 1e3:g} k / ({rt / 1e3:g} k + {rb / 1e3:g} k) = **{vth:.4f} V**, 100 nF on the "
          f"midpoint. Errors: R96 ±{R96_TOL10:.4%}, REF ±{REF_TOL10:.3%}, divider ±{DIV_TOL:.1%}, TLV1821 V_OS "
          f"{VOS_CMP * 1e3:.0f} mV + I_B·(R_F + R_div) {IB_CMP * (R_F + rth) * 1e3:.2f} mV. All at the supply / temperature "
          f"limits (25 ± 65 K, V_S 3.20–3.45 V). Divider = highest E96 0.1 % threshold with trip max ≤ {TRIP_CAP * 1e3:.0f} mA.\n")
    print(f"**τ = {TAU10[0] * 1e3:.3f} / {TAU10[1] * 1e3:.3f} / {TAU10[2] * 1e3:.3f} ms** (min / nom / max).\n")
    print(f"| | trip min | nominal | trip max | max/min |\n|---|---|---|---|---|\n| rev 10 | **{lo * 1e3:.1f} mA** | {no * 1e3:.1f} mA | "
          f"**{hi * 1e3:.1f} mA** | {hi / lo:.4f} |\n| rev 9 (INA186, 5 % C96) | 568.1 mA | 595.3 mA | 623.0 mA | 1.0966 |\n")
    tmin = TAU10[0]
    with Pool() as pool:
        pk = dict(pool.map(_pk_job, [(c[0], tmin) for c in VS.CASES]))
        ds = [x * 0.001 for x in range(200)]
        sj = [(nm, d, tmin) for nm in ("N2", "N3", "N4", "N5") for d in ds if VS.sep_ok(nm, d)]
        sr = pool.map(_sep_job, sj)
    leg = max(v for k, v in pk.items() if k.startswith("N"))
    wsep = max(sr, key=lambda r: r[2])
    wl = max(leg, wsep[2])
    print(f"Normal filtered peaks at the exact τ min {tmin * 1e3:.3f} ms (rev 9 used 28.66 ms: τ nominal 30.2 ms × 0.95 × "
          f"0.999 via va_simplify.tau_set, i.e. its 5 % C96; this run uses the rev 10 τ min directly). I_CAP = P_CAP / VMAX "
          f"(throttle set-point maximum), loads at VBUCK min, I_OS max {VF.I_OS_MAX * 1e3:.0f} mA inrush.\n")
    print("| Case | Peak (mA) | Headroom of trip min |\n|---|---|---|")
    for k, v in pk.items():
        print(f"| {k} | {v * 1e3:.1f} | {lo / v - 1:+.1%} |")
    print(f"| N2–N5 separated inrush (swept, worst {wsep[0]} d {wsep[1] * 1e3:.0f} ms) | {wsep[2] * 1e3:.1f} | {lo / wsep[2] - 1:+.1%} |\n")
    print(f"**Worst legal normal peak {wl * 1e3:.1f} mA; trip min {lo * 1e3:.1f} mA; headroom {lo / wl - 1:+.1%}** "
          f"(rev 9 reported +7.8 % at 28.66 ms against trip min 568.1 mA).\n")
    K.update({"R10-T2-VTH": f"{vth:.4f}", "R10-T2-DIV": f"{rt / 1e3:g}k/{rb / 1e3:g}k", "R10-T2": f"{lo * 1e3:.1f}/{no * 1e3:.1f}/{hi * 1e3:.1f}",
              "R10-TAU": "/".join(f"{x * 1e3:.3f}" for x in TAU10), "R10-NORM-PK": f"{wl * 1e3:.1f}", "R10-HEADROOM": f"{lo / wl - 1:+.1%}",
              "R10-S2": f"{pk['S2'] * 1e3:.1f}"})
    return hi


def sec_W():
    tmin, tnom, tmax, e = R9.tpl_window()
    wmin, wnom, wmax, k = R9.win_window()
    print("## W. Retry clock (2-FF) and WIN\n")
    print(f"TPL5111 U137 (SNAS659B) timer mode, DONE = GND (free-running: DRV rises every t_IP, low for the last 50 ms; SNAS659B "
          f"7.3.1 with no DONE pulse the interval still ends at t_IP). R_EXT {R9.R_EXT / 1e3:g} k: **t_IP {tmin:.2f} / {tnom:.2f} / "
          f"{tmax:.2f} s** (±{e:.2%} + R_EXT).\n")
    rc_min = SYNC_R * (1 - 0.01) * SYNC_C * (1 - 0.05)
    t_cross = rc_min * math.log(R9.V_B[0] / V_IH_LVC)     # D falls from V_CC (min 3.20 V) to V_IH: worst at low V_CC
    print(f"2-FF synchroniser: U140 (D = GND) Q_B → 330 Ω + 22 pF → U124 D. Both share CLK (U139 output). On an edge "
          f"Q_B changes ≥ t_pd min after CLK; the RC then delays the D fall to V_IH {V_IH_LVC:.1f} V by ≥ "
          f"{t_cross * 1e9:.2f} ns (RC min {rc_min * 1e9:.2f} ns, crossing at ln({R9.V_B[0]:.2f}/{V_IH_LVC:.1f}) RC), against U124 "
          f"t_h {LVC74['t_h'] * 1e9:.1f} ns: hold met without crediting t_pd. So U124 samples the OLD Q_B on every edge: "
          "a set → first edge loads Q_B = 0 → second edge clears U124. Off time ≥ t_IP min.\n")
    print(f"**Guaranteed branch-off before any retry ≥ {tmin:.2f} s; RETRY_CLK period t_IP {tmin:.2f}–{tmax:.2f} s, so off-time ∈ [t_IP min, 2·t_IP max] = [{tmin:.2f}, {2 * tmax:.2f}] s.**\n")
    print(f"WIN (unchanged from rev 9): **{wmin * 1e3:.0f} / {wnom * 1e3:.0f} / {wmax * 1e3:.0f} ms** (min after ≥ 10 ms off / "
          f"cold nominal / max).\n")
    print("| Branch off before the enable | C99 start (V, max) | WIN min |\n|---|---|---|")
    for toff in (0.0005, 0.001, 0.002, 0.003, 0.005, 0.010, 0.1, 1.0, 29.0):
        w, vr = win_after_off(toff)
        print(f"| {toff * 1e3:g} ms | {vr:.3f} | {w * 1e3:.0f} ms |")
        K[f"R10-WOFF-{toff * 1e3:g}ms"] = f"{w * 1e3:.0f}"
    print("\nEnable paths (every one is a BRANCH_ON′ rise): OC retry (off ≥ t_IP min 29.12 s, island stays on); SHED "
          "clears (boot / DU8 / LL / SUP_OK: off ≥ 208 ms by FW-DU8-GAP or longer, island cleared by U117 CLR̅ = "
          "BRANCH_ON); RUN_ON_AC return (AC_OK ∧ PF_OK ∧ PFB_OK: no hardware minimum off; U117 is cleared by the same "
          "BRANCH_ON fall, so the island is off and needs a fresh RADAR_EN after the confirmation). Only the RUN_ON_AC "
          "path can give a short off; its W follows this table (≥ 792 ms after ≥ 3 ms off, 347 ms after 0.5 ms, → 0 "
          "below) and section D scores it with the island off (x, y) and with the U117 clear failed (z).\n")
    K.update({"R10-TIP": f"{tmin:.2f}/{tnom:.2f}/{tmax:.2f}", "R10-WIN": f"{wmin * 1e3:.0f}/{wnom * 1e3:.0f}/{wmax * 1e3:.0f}",
              "R10-SYNC-HOLD-NS": f"{t_cross * 1e9:.2f}"})


def sec_R(ith):
    dmin, dnom, dmax, k = dly_window()
    tf = dly_tfull()
    vfl, tdip, pb = dip_floor(ith)
    print("## R. Rev 10b: qualified-rise delay on RUN_ON_AC (lead ruling on F b2)\n")
    print(f"LINE_Q = RUN_ON_AC ∧ LL_OK (U144 SN74LVC1G08; LL_OK = the U78 TLV7011 low-line output before the SHED latch). "
          f"C101 {DLY_C * 1e9:.0f} nF C0G (C99 MPN) charges from LINE_Q through R103 ∥ R104 = {DLY_R / 1e6:.2f} M (2 × R101 MPN, "
          f"0.1 %); D24 BAT54 + R105 {DLY_RDIS:.0f} Ω discharge it into LINE_Q. U143 TLV1821 (open drain, pulled up to LINE_Q by "
          f"100 k): IN+ = C101, IN− = k·LINE_Q, k = {k:.4f} (100 k / 174 k 0.1 %) → RUN_DLY. U146 SN74LVC1G08: **RUN_Q = RUN_ON_AC "
          f"∧ RUN_DLY** replaces RUN_ON_AC at U121. Ratiometric; C0G ±{DLY_CTOL:.2%} (5 % + 30 ppm/K × 65 K), R ±"
          f"{R9.R_EXT_TOL:.2%}, comparator V_OS and I_B·R, residual ≤ {R9.VF_RES:.2f} V (BAT54 floor).\n")
    print(f"**Delay {dmin * 1e3:.0f} / {dnom * 1e3:.0f} / {dmax * 1e3:.0f} ms** (min after ≥ t_full off / nominal from 0 V / "
          f"max from 0 V). Requirement ≥ {DLY_REQ * 1e3:.0f} ms: margin {(dmin - DLY_REQ) * 1e3:+.0f} ms. UX limit 0.6 s: "
          f"{'met' if dmax <= 0.6 else 'EXCEEDED, back to UX'} ({dmax * 1e3:.0f} ms).\n")
    print("| LINE_Q low for | C101 start (V, max) | delay min |\n|---|---|---|")
    for toff in (0.00005, 0.0001, 0.0002, 0.0005, 0.001, 0.002, 0.003, 0.005, 0.010):
        d, vr = dly_after_off(toff)
        print(f"| {toff * 1e3:g} ms | {vr:.3f} | {d * 1e3:.0f} ms |")
        K[f"R10B-DLY-{toff * 1e3:g}ms"] = f"{d * 1e3:.0f}"
    print(f"\n**t_full = {tf * 1e3:.3f} ms**: LINE_Q low for ≥ t_full gives a delay ≥ {DLY_REQ * 1e3:.0f} ms. Shorter lows give a "
          f"shorter (possibly zero) delay; then the bulk cannot have fallen below V_LL min − drain over t_full + T_LL "
          f"({T_LL * 1e3:.1f} ms [E]) at the maximum bulk draw {pb:.2f} W from C_bulk min {RW.C0 * 0.8 * 1e6:.0f} µF: "
          f"**floor {vfl:.2f} V**. Section F b3 bounds that case with no delay credit at all.\n")
    t_ll_rise, t_conf, t_poll, t_frame = 0.050, 1.30, 0.020, 0.050
    fl = t_ll_rise + dmax + t_conf + t_poll + t_frame
    print(f"**First light after RUN_ON_AC returns ≤ {fl:.2f} s** = LL_OK rise after RUN_ON_AC ≤ {t_ll_rise * 1e3:.0f} ms [E: bulk "
          f"recharge to V_LL max + hysteresis] + delay max {dmax * 1e3:.0f} ms + confirmation {t_conf:.2f} s (FW-BL-HOLD, OC_OK = 1 "
          f"on every poll) + one poll {t_poll * 1e3:.0f} ms + one frame {t_frame * 1e3:.0f} ms (UX figure). UX bound 2.0 s: "
          f"{'met' if fl <= 2.0 else 'NOT met'} ({(2.0 - fl) * 1e3:+.0f} ms).\n")
    print(f"**Loss path:** BRANCH_ON′ falls with RUN_ON_AC through U146 + U121: + ≤ {LVC08_TPD * 1e9:.0f} ns over rev 10 "
          "(rev 10: U121 only). RUN_ON_AC gains two LVC inputs (U144, U146: I_I ≤ ±5 µA each, ≤ 5 pF each [verify SCES217]). "
          "MODE, HOLD_TRIP, U94 EN, U115 MR, PFB / AC_OK / PF_OK and the hold-up path are not touched. RUN_DLY falls "
          f"≤ ~1 µs after LINE_Q (pull-up to LINE_Q), and C101 is below k·V_B within {tf * 1e3:.2f} ms for a full restart.\n")
    K.update({"R10B-DLY": f"{dmin * 1e3:.0f}/{dnom * 1e3:.0f}/{dmax * 1e3:.0f}", "R10B-TFULL-ms": f"{tf * 1e3:.3f}",
              "R10B-FLOOR-V": f"{vfl:.2f}", "R10B-FIRSTLIGHT-s": f"{fl:.2f}"})


def _corner_name(c):
    return f"{c[0]} VAC, {c[1]} Ω, C ×{c[2]}, R_S ×{c[3]}"


def sec_B(ith, tau):
    parts = os.environ.get("R10B", "phase corners refine").split()
    print(f"## B. Persistent single fault, DP upper bound from 1 s ({' '.join(parts)})\n")
    print(f"vadp.py, I_th = trip max {ith * 1e3:.1f} mA, τ = τ max {tau * 1e3:.3f} ms, I_OS max {VF.I_OS_MAX * 1e3:.0f} mA, "
          f"T_D {VF.T_D * 1e3:.0f} ms, rest REST_RX + P_RAD_PK {(VF.REST_RX + VF.P_RAD_PK) * 1e3:.0f} mW continuous with "
          f"21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, "
          f"OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit {VF.LIM2F} VA.\n")
    wc = (33.0, 0.5, 0.8, 0.95)
    rows = []
    best = None
    if "phase" in parts:
        print("| Corner | φ_AC | burst phase | DP bound | start state |\n|---|---|---|---|---|")
        phs = [int(x) for x in os.environ.get("R10BPH", "0,1,2,3,4,5,6,7").split(",")]
        pbs = [float(x) for x in os.environ.get("R10BPB", "0,0.04,0.08,0.12,0.16,0.19").split(",")]
        for pa in [k * math.pi / PHDIV for k in phs]:
            for pb in pbs:
                t0 = time.time()
                r, _ = dp_va(*wc, ith, tau, pb, pa)
                rows.append((wc, pa, pb, r["va_emf"]))
                print(f"| {_corner_name(wc)} | {pa / math.pi:.3f}π | {pb * 1e3:.0f} ms | {r['va_emf']:.4f} | {r['mode0']} v {r['v0']:.1f} "
                      f"y {r['y0'] * 1e3:.0f} mA ({time.time() - t0:.0f} s) |")
                sys.stdout.flush()
        best = max(rows, key=lambda x: x[3])
        print(f"\nWorst phase: φ_AC {best[1] / math.pi:.3f}π, burst {best[2] * 1e3:.0f} ms: **{best[3]:.4f} VA**.\n")
        K["R10-B-PHASE"] = f"{best[3]:.4f}"
    pa, pb = (best[1], best[2]) if best else (int(os.environ.get("R10PAK", "0")) * math.pi / 8, float(os.environ.get("R10PB", "0.10")))
    if "corners" in parts:
        print(f"24 supply / wiring / C / R_S corners at φ_AC {pa / math.pi:.3f}π, burst {pb * 1e3:.0f} ms:\n")
        print("| Corner | DP bound |\n|---|---|")
        cr = []
        for c in VF.corners():
            r, _ = dp_va(*c, ith, tau, pb, pa)
            cr.append((c, r["va_emf"]))
            print(f"| {_corner_name(c)} | {r['va_emf']:.4f} |")
            sys.stdout.flush()
        cw = max(cr, key=lambda x: x[1])
        print(f"\nWorst corner {_corner_name(cw[0])}: **{cw[1]:.4f} VA**.\n")
        K["R10-B-CORNERS"] = f"{cw[1]:.4f}"
    if "refine" in parts:
        print(f"Sandwich at {_corner_name(wc)}, φ_AC {pa / math.pi:.3f}π, burst {pb * 1e3:.0f} ms:\n")
        print("| Grid | DP upper value | forward (achievable) | gap |\n|---|---|---|---|")
        for nm, N, dv, dy, keep in (("N 100, dv 50 mV, dy 2 mA", 100, 0.05, 2e-3, True),
                                    ("N 200, dv 50 mV, dy 2 mA", 200, 0.05, 2e-3, False),
                                    ("N 100, dv 25 mV, dy 1 mA", 100, 0.025, 1e-3, False),
                                    ("N 200, dv 25 mV, dy 1 mA", 200, 0.025, 1e-3, False)):
            r, lb = dp_va(*wc, ith, tau, pb, pa, N=N, keep=keep, dv_hi=dv, dy=dy)
            lbs = "–" if lb is None else f"{lb:.4f}"
            gps = "–" if lb is None else f"{r['va_emf'] - lb:.4f}"
            print(f"| {nm} | {r['va_emf']:.4f} | {lbs} | {gps} |")
            K[f"R10-B-REF-{N}-{dv}-{dy}"] = f"{r['va_emf']:.4f}"
            sys.stdout.flush()
        print("\nSensitivity at the same point (DP bound):\n")
        print("| Case | DP bound |\n|---|---|")
        for nm, kw in (("latch failed: no set (double fault, reported)", dict(ith=10.0)),
                       ("I_th 0.62 A (rev 9 trip max, for reference)", dict(ith=0.623)),
                       ("τ 40 ms (sensitivity)", dict(tau=0.040))):
            a_ith = kw.get("ith", ith); a_tau = kw.get("tau", tau)
            dyy = 0.02 if a_ith > 1 else 2e-3
            r, _ = dp_va(*wc, a_ith, a_tau, pb, pa, dy=dyy)
            print(f"| {nm} | {r['va_emf']:.4f} |")
            K[f"R10-B-SENS-{nm.split(':')[0][:12]}"] = f"{r['va_emf']:.4f}"
        print()


def sec_F(ith, tau):
    parts = os.environ.get("R10F", "b0 b1 b2").split()
    print(f"## F. First second (limit {VF.LIM1F} VA), DP upper bound\n")
    print("b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the "
          "bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk "
          "crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the "
          "earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); "
          f"credited as no enable before return + {FEN * 1e3:.0f} ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise "
          "delay, section R). The window starts o after the source return (o = 0: the window "
                    "starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.\n")
    print("| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |\n|---|---|---|---|---|---|")
    res = []
    N = 100
    fph = [int(x) for x in os.environ.get("R10FPH", "0,1,2,3,4,5,6,7").split(",")]
    fcs = [float(x) for x in os.environ.get("R10FC", "1.2,0.8").split(",")]
    fpb = [float(x) for x in os.environ.get("R10FPB", "0.04,0.08,0.12").split(",")]
    for bn, vlo_ in (("b0", 0.0), ("b1", 16.33)):
        if bn not in parts:
            continue
        for cm in sorted(fcs):
            for pa in [k * math.pi / FPHDIV for k in fph]:
                for pb in fpb:
                    r, _ = dp_va(33.0, 0.5, cm, 0.95, ith, tau, pb, pa, vlo=vlo_)
                    res.append((bn, cm, pa, pb, 0.0, r["va_emf"]))
                    print(f"| {bn} | ×{cm} | {pa / math.pi:.3f}π | {pb * 1e3:.0f} | – | {r['va_emf']:.3f} |")
                    sys.stdout.flush()
    if "b2" in parts:
        for cm in fcs:
            for pa in [k * math.pi / FPHDIV for k in fph]:
                for pb in fpb:
                    for o in ([float(x) / 1e3 for x in FOS.split(",")] if FOS else
                              (0.0, 0.005, 0.01, 0.02, 0.05, 0.1) if cm == 1.2 else (0.0, 0.01)):
                        son = int(round((0.1 - o) * 60 * N))
                        r, _ = dp_va(33.0, 0.5, cm, 0.95, ith, tau, pb, pa, vlo=0.0, src_on_k=son,
                                     en_k0=son + int(round(FEN * 60 * N)), modes0=("PRE", "OFF"))
                        res.append(("b2", cm, pa, pb, o, r["va_emf"]))
                        print(f"| b2 | ×{cm} | {pa / math.pi:.4f}π | {pb * 1e3:.2f} | {o * 1e3:g} | {r['va_emf']:.3f} |")
                        sys.stdout.flush()
    if "b3" in parts:
        # rev 10b: LINE_Q low for < t_full, so the qualified-rise delay may be short or zero. The bulk cannot be below
        # dip_floor() (section R). Start state anywhere in [floor, peak], any mode, source on, window starts 5 ms after the
        # start (inrush inside the window), enable at any step (no delay credit).
        vfl = dip_floor(ith)[0]
        for cm in sorted(fcs):
            for pa in [k * math.pi / FPHDIV for k in fph]:
                for pb in fpb:
                    r, _ = dp_va(33.0, 0.5, cm, 0.95, ith, tau, pb, pa, vlo=vfl, T_hist=0.005)
                    res.append(("b3", cm, pa, pb, 0.0, r["va_emf"]))
                    print(f"| b3 (floor {vfl:.2f} V) | ×{cm} | {pa / math.pi:.3f}π | {pb * 1e3:.2f} | – | {r['va_emf']:.3f} |")
                    sys.stdout.flush()
    rb2 = [x for x in res if x[0] == "b2"]
    if len(rb2) > 1:
        # sampling residual: largest change between adjacent grid points (burst at fixed phase, phase at fixed burst)
        db = dp_ = 0.0
        for cm in {x[1] for x in rb2}:
            for o in {x[4] for x in rb2}:
                g = {(x[2], x[3]): x[5] for x in rb2 if x[1] == cm and x[4] == o}
                pas, pbs = sorted({a for a, _ in g}), sorted({b for _, b in g})
                for a in pas:
                    v = [g[(a, b)] for b in pbs if (a, b) in g]
                    db = max([db] + [abs(v[i + 1] - v[i]) for i in range(len(v) - 1)])
                for b in pbs:
                    v = [g[(a, b)] for a in pas if (a, b) in g]
                    dp_ = max([dp_] + [abs(v[i + 1] - v[i]) for i in range(len(v) - 1)])
        w = max(rb2, key=lambda x: x[5])
        print(f"\nb2 grid residual (this job): max adjacent Δ {db:.3f} VA per burst step, {dp_:.3f} VA per phase step; "
              f"half-step estimate {w[5]:.3f} + {(db + dp_) / 2:.3f} = **{w[5] + (db + dp_) / 2:.3f} VA**.")
        K["R10-F-b2-RESID"] = f"{(db + dp_) / 2:.3f}"
    for c in ("b0", "b1", "b2", "b3"):
        rr = [x for x in res if x[0] == c]
        if rr:
            w = max(rr, key=lambda x: x[5])
            print(f"\n{c} worst **{w[5]:.3f} VA** (C ×{w[1]}, φ_AC {w[2] / math.pi:.4f}π, burst {w[3] * 1e3:.2f} ms, "
                  f"o {w[4] * 1e3:g} ms).")
            K[f"R10-F-{c}"] = f"{w[5]:.3f}"
    print()


def sec_D():
    wmin = min(R9.win_window()[0], win_after_off(0.010)[0])
    G = GAP_RETRY
    I3 = 0.003
    w05 = win_after_off(0.0005)[0]
    c = -CEIL
    cm_ = f"−{CEIL * 1e3:.0f} mW"
    w1 = win_after_off(0.001)[0]
    w3 = win_after_off(0.003)[0]
    V = {"p": (f"**retry enable: ceiling {cm_}, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s**", c, True, wmin, None, G, I3),
         "o": ("retry enable, ceiling −20 mW (rev 9 step, reference)", -0.020, True, wmin, None, G, I3),
         "q": ("retry enable, no ceiling (WIN hold)", 0.0, True, wmin, None, G, I3),
         "a": ("reference: no ceiling, no hold", 0.0, False, wmin, None, G, I3),
         "k": ("retry enable, W = 100 ms (UX floor)", c, True, 0.100, None, G, I3),
         "h": ("**boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms**", c, True, wmin, 1.30, GAP_DU8, I3),
         "i": ("boot / DU8, island POR at t_en + 1.5 s", c, True, wmin, 1.5, GAP_DU8, I3),
         "j": ("boot / DU8, island POR at t_en + 2.0 s", c, True, wmin, 2.0, GAP_DU8, I3),
         "l": ("boot / DU8, island POR at t_en + 3.0 s", c, True, wmin, 3.0, GAP_DU8, I3),
         "m": ("boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s", c, True, wmin, 1.30, 0.100, I3),
         "g": ("sensitivity: island POR at t_en + 0.10 s", c, True, wmin, 0.10, GAP_DU8, I3),
         "n": ("S3 broken: island POR at the enable (b = 0)", c, True, wmin, 0.0, GAP_DU8, I3),
         "y": ("RUN_ON_AC glitch ≤ 0.5 ms: W = 0 (no ceiling, no hold), island off (b 1.30 s), inrush 0.5 ms at I_OS max "
               "(charge bound: the branch drew ≤ I_OS × t_off while off)", 0.0, False, 0.0, 1.30, 0.0002, 0.0005),
         "x": (f"RUN_ON_AC glitch 0.5 ms, island off, W {w05 * 1e3:.0f} ms, inrush 0.5 ms", c, True, w05, 1.30, 0.0005, 0.0005),
         "u": (f"RUN_ON_AC glitch 1 ms, island off, W {w1 * 1e3:.0f} ms, inrush 1 ms", c, True, w1, 1.30, 0.001, 0.001),
         "w": (f"RUN_ON_AC glitch 3 ms, island off, W {w3 * 1e3:.0f} ms, full 3 ms inrush", c, True, w3, 1.30, 0.003, I3),
         "v": (f"x over-billed: glitch 0.5 ms, W {w05 * 1e3:.0f} ms, full 3 ms inrush (rev 10 first run)", c, True, w05, 1.30, 0.0005, I3),
         "z": ("RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off)", 0.0, False, 0.0, None, 0.0005, 0.0005)}
    # rev 10b: with the RUN_Q delay a LINE_Q low of t_off holds the branch off for t_off + delay(t_off), which can be any
    # gap from t_off (delay 0 below ~0.05 ms) to t_off + 504 ms. Score the gap sweep with the full 3 ms inrush (charge bound:
    # the branch was off for the whole gap), W after the gap, island off (U117 cleared by the BRANCH_ON fall).
    dmin_ = dly_window()[0]
    V["H"] = (f"**rev 10b AC return: gap = delay min {dmin_ * 1e3:.0f} ms, island POR at t_en + 1.30 s**", c, True, wmin, 1.30, dmin_, I3)
    for ch, gp in (("1", 0.010), ("2", 0.030), ("3", 0.060), ("4", 0.100), ("5", 0.150), ("6", 0.200)):
        V[ch] = (f"rev 10b partial-delay gap {gp * 1e3:.0f} ms (LINE_Q low < t_full), W {win_after_off(gp)[0] * 1e3:.0f} ms, full 3 ms inrush, "
                 "island off", c, True, win_after_off(gp)[0], 1.30, gp, I3)
    # rev 11: gap sweep with the ceiling onset delayed by ONSET; inrush = min(gap, 3 ms) at I_OS max (charge bound);
    # island ON (b None: frames anywhere, U117 clear not credited) = letters A..I, island OFF (b 1.30 s) = J..R
    for ch_on, ch_off, gp in zip("ABCDEFGIM", "JKLNOPQRS", (0.0002, 0.0005, 0.001, 0.003, 0.010, 0.030, 0.060, 0.100, 0.200)):
        wg = win_after_off(gp)[0]
        V[ch_on] = (f"rev 11 gap {gp * 1e3:g} ms, island ON, W {wg * 1e3:.0f} ms, inrush {min(gp, I3) * 1e3:g} ms",
                    c if wg > 0 else 0.0, wg > 0, wg, None, gp, min(gp, I3))
        V[ch_off] = (f"rev 11 gap {gp * 1e3:g} ms, island off, W {wg * 1e3:.0f} ms, inrush {min(gp, I3) * 1e3:g} ms",
                     c if wg > 0 else 0.0, wg > 0, wg, 1.30, gp, min(gp, I3))
    pick = os.environ.get("R10D", "pqakhijlmgnyxuwvz").strip()
    wc = (33.0, 0.5, 0.8, 0.95)
    es = [x * 0.002 for x in range(5)]
    ts = [x * 0.006 for x in range(34)]
    ps = sorted({-0.500, -0.300, -0.200, -0.100, -0.030, -0.008, -0.004, -0.001, 0.0, L_RD - 1e-6, L_RD, L_RD + 1e-6,
                 0.004, 0.010, 0.030, 0.100, 0.300, 0.500, 0.700, 0.780, 0.790, 0.800, 0.900})
    jb = [wc + (e, t, p, V[k][3], V[k][1], V[k][2], V[k][4], V[k][5], V[k][6]) for k in pick for e in es for t in ts for p in ps]
    with Pool() as pool:
        ra = pool.map(_d_r10, jb, chunksize=8)
    key = lambda r: (r[7], r[8], r[9], r[10], r[11], r[12])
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
        rb = pool.map(_d_r10, jr, chunksize=8)
    for r in rb:
        if r[-1] > best[key(r)][-1]:
            best[key(r)] = r
    print("## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s\n")
    print(f"Hold rule: a frame scheduled in [t_en + {L_RD * 1e6:.0f} µs, t_en + W) starts at WIN fall; every frame start is ≥ "
          f"the last ACTUAL start + {VF.FR_PERIOD:.0f} s (later frames are pushed, never pulled in). Frames in [t_en, t_en + "
          f"{L_RD * 1e6:.0f} µs) are not held (read latency). Stage A {len(jb)} runs at {wc}, stage B {len(jr)} runs (neighbours × "
          "24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.\n")
    print("| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |\n|---|---|---|---|---|")
    for k in pick:
        nm, dp, hold, W, b, gap, inr = V[k]
        r = best[(W, dp, hold, b, gap, inr)]
        print(f"| {k}: {nm} | {W * 1e3:.0f} ms | {r[-1]:.5f} | {(3.25 - r[-1]) * 1e3:+.1f} mVA | {r[0]} VAC, {r[1]} Ω, C ×{r[2]}, "
              f"R_S ×{r[3]}, e {r[4] * 1e3:.1f} ms, τ {r[5] * 1e3:.1f} ms, ψ {r[6] * 1e3:g} ms |")
        K[f"R10-D-{k}"] = f"{r[-1]:.5f}"
    print()


def sec_G():
    rc = pick_rc()
    fmin, fnom, fmax, rth = step_frac(rc)
    print("## G. WIN ceiling step network (F5)\n")
    print(f"Q98 BSS138 (gate = WIN through 100 k) connects R_C from the U92 set-point tap to GND. Tap = REF3125 × "
          f"{U92_RB / 1e3:g} k / ({U92_RT / 1e3:g} k + {U92_RB / 1e3:g} k), Thevenin {rth:.0f} Ω [E: U92 divider values to be "
          f"fixed at schematic; the network scales with them]. R_C = largest E96 1 % with the minimum step ≥ {CEIL * 1e3:.0f} mW: "
          f"**R_C {rc / 1e3:.3g} k**. Step = R_th / (R_th + R_C + R_DS) of P_CAP: **{fmin:.3%} / {fnom:.3%} / {fmax:.3%} = "
          f"{fmin * VF.P_CAP * 1e3:.1f} / {fnom * VF.P_CAP * 1e3:.1f} / {fmax * VF.P_CAP * 1e3:.1f} mW** (R ±{RC_TOL:.2%}, "
          f"divider ±{U92_TOL:.1%}, R_DS(on) 0–{RDS_Q98:.0f} Ω).\n")
    tg = 100e3 * 50e-12
    print(f"Onset: WIN rises with BRANCH_ON′ + comparator t_pd (TLV1821 ≤ 1 µs [verify]) + gate RC 100 k × C_iss ≤ 50 pF = "
          f"{tg * 1e6:.0f} µs (×3 to V_GS(th) max 1.5 V at 3.2 V: ≤ {3 * tg * 1e6:.0f} µs) + U92 loop settle [verify at P-OC10]. "
          f"The step is in force before the U90 soft-start reaches the branch load (TPS2553 t_on, and the backlight is dark "
          f"until the confirmation). Reset: WIN falls at C99 ≥ k·BRANCH_ON′ (W) or when BRANCH_ON′ falls (the pull-up is "
          f"BRANCH_ON′), Q98 off, the set point returns to P_CAP.\n")
    print("Every enable path goes through BRANCH_ON′↑ (boot, DU8, AC return, retry), so every enable gets the window. "
          "No confirmation: firmware keeps BL_PWM = 0, the branch draws ≤ P_CAP − step during W and the panel load after; "
          "the line stays at the state-D numbers (section D, variant p) and later at the P_CAP baseline ≤ 3.25 VA. "
          f"WIN stuck high: stays at the ceiling (−{CEIL * 1e3:.0f} mW, safe, logged by the 1.3 s stuck-WIN timeout). WIN stuck low: "
          "variant q (no ceiling) plus no frame hold: reported in section D.\n")
    K.update({"R10-RC": f"{rc / 1e3:.3g}k", "R10-STEP-mW": f"{fmin * VF.P_CAP * 1e3:.1f}/{fnom * VF.P_CAP * 1e3:.1f}/{fmax * VF.P_CAP * 1e3:.1f}"})
    return fmax * VF.P_CAP


def sec_E():
    print("## E. Luminance and the 40 cd/m² rule\n")
    cpm = 595.0 / 140.0

    def inv(pw):
        lo_, hi_ = 0.0, float(BF.LED_MAX)
        if pw <= BF.led_w(0.001):
            return 0.0
        for _ in range(40):
            m = (lo_ + hi_) / 2
            if BF.led_w(m) <= pw:
                lo_ = m
            else:
                hi_ = m
        return lo_
    print(f"Min panel {cpm:.2f} cd/m² per mA. Line-only LED = I_CAP min × VBUCK min − rest.\n")
    print("| Set point | Rest | LED mA | cd/m² (min panel) | vs 300 |\n|---|---|---|---|---|")
    for pn, pc in (("P_CAP 1.30 W", VF.P_CAP), ("ceiling −20 mW (rev 9)", VF.P_CAP - 0.020), (f"ceiling −{CEIL * 1e3:.0f} mW", VF.P_CAP - CEIL)):
        for rn, rest in (("REST_AWAKE", BF.REST_AWAKE), ("REST_MAX", BF.REST_MAX)):
            pw = BF.throttle(pc)[0] * BF.VBUCK_MIN - rest
            ma = min(inv(pw), BF.LED_MAX)
            print(f"| {pn} | {rn} {rest * 1e3:.0f} mW | {ma:.1f} | {ma * cpm:.0f} | {ma * cpm - 300:+.0f} |")
            K[f"R10-E-{pn.split()[0]}{pn.split()[1] if pn.startswith('ceiling') else ''}-{rn}"] = f"{ma * cpm:.0f}"
    p45 = VF.P_LED45
    p40 = p45 * 40.0 / 45.0
    print(f"\nDU1 degraded / DU8 relight level: **min(40 cd/m², night cap)** (UX nit; rev 9 said 45). Store load at 45 cd/m² "
          f"{p45 * 1e3:.1f} mW (DU8 basis 0.0986 J / 816 ms); at 40 cd/m² ≤ {p40 * 1e3:.1f} mW (linear in luminance, "
          f"conservative for an LED whose efficacy rises at low current).\n")
    K["R10-P40-mW"] = f"{p40 * 1e3:.1f}"
    return p40


def sec_S(step_max, p40):
    wmin, wnom, wmax, _ = R9.win_window()
    eta = 0.70
    e_win = step_max * wmax / eta
    c_s5, v_res = 60.0, 1.06
    dv = e_win / (c_s5 * v_res)
    print("## S. Store energy by mode (F7)\n")
    print("| Mode | Store load | Bound | Source |\n|---|---|---|---|")
    print(f"| Branch enable above V_RES, backlight lit through WIN (DU8 already-lit path) | ceiling step ≤ {step_max * 1e3:.1f} mW from the "
          f"boost / η min {eta} | {step_max * 1e3:.1f} mW × WIN max {wmax:.3f} s / {eta} = **{e_win * 1e3:.1f} mJ** (ΔV ≈ "
          f"{dv * 1e3:.2f} mV on S5 60 F at {v_res} V) | G, W |")
    print(f"| DU8 relight at 40 cd/m² (≤ {p40 * 1e3:.0f} mW store side, boost η 0.80 included), per shed, ≤ 816 ms | P_40 × 0.816 s | "
          f"**{p40 * 0.816 * 1e3:.1f} mJ** (rev 9 0.0986 J at 45 cd/m²) | E |")
    print("| MCU hang with BL_EN stuck until TPS3430 WDO (1.84 s) cuts BL_EN_out | 0.2223 J (rev 9 DU6 term: P_LED45 × 1.84 s, "
          "explained) | also cut earlier by STORE_OK at V_RES | DU8 |")
    print("| Store below V_RES (STORE_OK = 0, U94 EN low) | 0 | **0** | U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK |")
    print(f"| Normal lit operation above V_RES | the throttle deficit, as before | unchanged | energy-buffer |\n")
    print(f"Reserve above the 1.02 V cutoff kept for DU6: 0.779 J (S5, energy-buffer); N_R = 1 relight per session. "
          f"0.2223 J = {VF.P_LED45 * 1e3:.1f} mW × 1.84 s (WDO max) — the one-hang allowance. The S5 cutoff / hysteresis / "
          "read-back tolerance stack is in section 7 of the plan and is store-specific (#9).\n")
    # cutoff / hysteresis / read-back stack (S5 values; store-specific, #9)
    # parts-selection (d): requirement 0.5 J above 1.02 V at EOL 37.8 F (1.0329 V); rev 9 / contract DU6 held >= 0.779 J
    v_cut, e_req, e_res, c_eol = 1.02, 0.5, 0.779, 37.8
    v_need = math.sqrt(v_cut ** 2 + 2 * e_req / c_eol)
    v_779 = math.sqrt(v_cut ** 2 + 2 * e_res / c_eol)
    thr_tol, vos, hyst = 0.010, 0.005, 0.020          # REF3125 0.35 % + 0.1 % divider + margin = ±1.0 % [E], TLV7011 V_OS 5 mV [verify], hysteresis 20 mV [E]
    v_fall_min = v_res * (1 - thr_tol) - vos
    v_fall_max = v_res * (1 + thr_tol) + vos
    v_rise_max = (v_res + hyst) * (1 + thr_tol) + vos
    e_avail = 0.5 * c_eol * (v_fall_min ** 2 - v_cut ** 2)
    t_resp = 10e-6
    e_resp = 1.0 * t_resp                              # ≤ 1 W boost input for the comparator + U94 EN response
    print(f"Cutoff stack (S5 at EOL {c_eol} F; every term store-specific):\n")
    print("| Term | Value |\n|---|---|")
    print(f"| Requirement: {e_req} J above the 1.02 V cutoff (parts-selection (d)) | V ≥ **{v_need:.4f} V** |")
    print(f"| Rev 9 / DU6 held figure {e_res} J | V ≥ {v_779:.4f} V |")
    print(f"| STORE_OK falling threshold (V_RES {v_res} V, ±{thr_tol:.1%} ref + divider [E], V_OS {vos * 1e3:.0f} mV [verify]) | "
          f"{v_fall_min:.4f} – {v_fall_max:.4f} V |")
    print(f"| Rising threshold (+{hyst * 1e3:.0f} mV hysteresis [E]) | ≤ {v_rise_max:.4f} V |")
    print(f"| Energy between the 1.02 V cutoff and the falling-threshold min | **{e_avail:.3f} J** (vs {e_req} J: "
          f"{e_avail - e_req:+.3f} J; vs {e_res} J: {e_avail - e_res:+.3f} J) |")
    print(f"| Store drawn after crossing, before U94 EN falls (≤ {t_resp * 1e6:.0f} µs at ≤ 1 W) | {e_resp * 1e3:.3f} mJ |")
    print("| Firmware read-back (U123 poll ≤ 20 ms) | no energy term: U94 EN is gated by STORE_OK in hardware; the poll "
          "only selects the DU1 level |\n")
    print("So every backlight store debit (WIN step, DU8 relight, hang) happens with STORE_OK = 1 and ends in hardware at "
          "the falling threshold: the reserve below it is never drawn by the backlight. The 0.2223 J hang term is no "
          "longer a reserve credit; it bounds one hang's debit above V_RES.\n")
    K.update({"R10-S-VNEED": f"{v_need:.4f}", "R10-S-VFALLMIN": f"{v_fall_min:.4f}", "R10-S-RES-J": f"{e_avail:.3f}"})
    K.update({"R10-S-WIN-mJ": f"{e_win * 1e3:.1f}", "R10-S-RELIGHT-mJ": f"{p40 * 0.816 * 1e3:.1f}"})


def sec_C():
    print("## C. Cost and parts delta (frozen estimator, live bom-v0.csv)\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, p8, Q = VS.cost_delta(nr, aq, aj)
    r9, a9, j9_ = R9.rev9_bom()
    d9, _, n9, j9, p9, _ = VS.cost_delta(r9, a9, j9_)
    rows, add, aj10 = rev10_bom()
    d10, _, n10, j10, p10, _ = VS.cost_delta(rows, add, aj10)
    rowsb, addb, ajb = rev10_bom(True)
    db_, _, nb, jb, pb_, _ = VS.cost_delta(rowsb, addb, ajb)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints | added parts |\n|---|"
          + "---|" * (len(Q) + 3))
    for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("rev 9", d9, n9, j9, p9), ("rev 10", d10, n10, j10, p10), ("**rev 10b**", db_, nb, jb, pb_)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
    print("\n| Rev 10 vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    print("| rev 8 | " + " | ".join(f"{d10[q] - d8[q]:+.2f}" for q in Q) + " |")
    print("| rev 9 | " + " | ".join(f"{d10[q] - d9[q]:+.2f}" for q in Q) + " |\n")
    print("| Rev 10b vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    print("| rev 8 | " + " | ".join(f"{db_[q] - d8[q]:+.2f}" for q in Q) + " |")
    print("| rev 10 | " + " | ".join(f"{db_[q] - d10[q]:+.2f}" for q in Q) + " |\n")
    K["R10B-COST"] = " / ".join(f"{db_[q]:+.2f}" for q in Q)
    K["R10B-COST-VS-R8"] = " / ".join(f"{db_[q] - d8[q]:+.2f}" for q in Q)
    K["R10B-COST-VS-R10"] = " / ".join(f"{db_[q] - d10[q]:+.2f}" for q in Q)
    K["R10-COST"] = " / ".join(f"{d10[q]:+.2f}" for q in Q)
    K["R10-COST-VS-R8"] = " / ".join(f"{d10[q] - d8[q]:+.2f}" for q in Q)
    K["R10-COST-VS-R9"] = " / ".join(f"{d10[q] - d9[q]:+.2f}" for q in Q)
    print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
    for r in rowsb:
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
    print(f"\nRev 10b lines above. Logic added to existing BOM lines: rev 10 {add}; rev 10b {addb}.\n")


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 10 numbers (va_rev10.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, RILIM {r_new} k, "
          f"I_OS max {VF.I_OS_MAX * 1e3:.1f} mA. Sections: {' '.join(sorted(SECT))}.\n")
    rt, rb, vth, rth = pick_divider()
    ith = t2_window(vth, rth)[2]
    tau = TAU10[int(os.environ.get("R10TAUIDX", "2"))]   # rev 11: DP at tau min (0) and tau max (2), no monotonicity claim
    if "T" in SECT:
        ith = sec_T()
    if "W" in SECT:
        sec_W()
    if "R" in SECT:
        sec_R(ith)
    if "B" in SECT:
        sec_B(ith, tau)
    if "F" in SECT:
        sec_F(ith, tau)
    if "D" in SECT:
        sec_D()
    step_max = step_frac(pick_rc())[2] * VF.P_CAP
    if "G" in SECT:
        step_max = sec_G()
    p40 = VF.P_LED45 * 40 / 45
    if "E" in SECT:
        p40 = sec_E()
    if "S" in SECT:
        sec_S(step_max, p40)
    if "C" in SECT:
        sec_C()
    print("## Keys\n")
    for k_, v_ in K.items():
        print(f"- {k_}: {v_}")


if __name__ == "__main__":
    main()
