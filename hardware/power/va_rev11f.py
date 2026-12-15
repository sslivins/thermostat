#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11f models (docs/cr3-va-fault-plan.md §R11f). CALCULATIONS, NOT MEASUREMENTS.

Rev 11f answers the reviewer RETURN on rev 11e (#8 7747204467) as disposed by the lead (7747221240): every finding is
settled by buying margin in the design, not by a tighter proof.
 1. ENV: D5 / D6 -> ST SM15T56CAY (V_CL 69.2 V at 7.8 A, 70 C, from the datasheet R_D and alpha_T); the envelope is
    billed with ZERO bridge drop, so every 100 V part sees <= 69.2 V (+30.8 V). The OV cutoff uses a shared REF3312
    reference and a lower threshold; the buck VIN bound uses the worst-case slew into C_BULK min, the 100 mV overdrive
    point and a 200 us cutoff-delay allocation (TLV3012B t_pd is specified at 25 C only; bench P-OV1). Section OV3.
 2. COUNT: the sag threshold sits below the lowest loaded admitted crest, so a loaded crest cannot hold the count clear;
    CNT_CLR = NOR(CONF, SAG) and MR = PERM_n OR SAG are push-pull gates (Q167 / 330 k removed); the draft T_W hold-off
    (U179 + C_W / R_W) is DROPPED (lead ruling 7752879917: it only limited a double fault; section ATT re-derives
    every bound without it; R11F_TW=1 restores it for comparison). U169 becomes a 3-input NOR(PERM, BPF, SAG), so a
    stuck-asserted SAG is fail-dark; count-defeat double faults are information only. D158 and U167 rows carry their
    own F2 evidence. Sections SAG, CNT, ATT, F2.
 3. AUX: every current at datasheet maximum incl. the C_IN current (signed C dv/dt in the sim; K_H x omega C V in the
    DP). Margin bought: Q150 sinks R_E 27 k -> 51.1 k with an NPN follower turn-off (G-S 100 k -> 2.2 M), Q162 gate
    1 M / 2.2 M, Q164 base 1 M, Q165 inputs 470 k, Z152 pull-ups 330 k -> 1 M, R_ZS 619. The SD-clear bulk leak is now
    billed from the precharge loads (i_bulk_sdclr), not the rev 11b allowance. Sections AUX, D (State D rows), BL.
 4. Z152: ATL431LI shunt (datasheet regulation limits) replaces BZX84C4V7; Q176 limiter re-sized for the rev 11f load
    with the rail ripple simulated. Section Z.
 5. H2 with #9's worst PF threshold; Q166-short State D run. Section H2.
 6. One apply package (plan §R11f); FDDAR pin map; cost from the pinned BOM. Section C.
Sections (env R11F, default "AUX Z PC OV3 CNT SAG ATT H2 S3 SD R F RA W C"; TW = ATT unless R11F_TW=1); "N", "BL", "F1", "F2", "D", "HS" as rev 11e
(HS = Q166 short in State D). Linux (fork).
"""
import hashlib
import math
import os
import sys

os.environ.setdefault("R11E", "-")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_argv = sys.argv[:]
import va_rev11e as E         # noqa: E402
sys.argv = _argv[:1]
Dd, Cc, B, A, R11, R10, VF, RW, VS, R9, BF = E.Dd, E.Cc, E.B, E.A, E.R11, E.R10, E.VF, E.RW, E.VS, E.R9, E.BF
R_PC1_11E = A.R_PC1
A.R_PC1 = float(os.environ.get("R11F_RPC", "22.0"))      # precharge resistors 2 x R_PC1 (call-time attribute everywhere)
SECT = set(os.environ.get("R11F", "AUX Z PC OV3 CNT SAG ATT H2 S3 SD R F RA W C").split())
K = {}
SQ2 = math.sqrt(2)
VMAXL = B.VMAXL
VB33 = E.VB33
W60 = 2 * math.pi * 60.6

# ================================================================ datasheet facts (primary; see §R11f sources)
# TLV3012B (SBOS300C 6.9 / 6.10): V_OS +-9 mV, V_HYS 2-8 mV (over temp), I_Q 3.6 uA max, t_pd 4 us max at 25 C only.
# TLV7031 (SLVSE13J): V_OS +-8 mV, V_HYS 2-17 mV (25 C), I_CC 0.9 uA max, push-pull.
# REF3312AIDBZR: 1.25 V +-0.15 %, 30 ppm/K, I_Q 8.5 uA (LCSC parametrics C183104) [verify the TI REF33xx datasheet].
# ATL431LIBQDBZR (SLVSD15): V_REF 2.487-2.512 V (25 C), V_I(dev) <= 27 mV (Q, -40...125 C), dVref/dVKA -2.7 mV/V,
#   I_ref 0.4 + I_I(dev) 0.3 uA, I_min 80 uA max, |Z_KA| 0.65 Ohm, I_KA 0.08-15 mA.
# SM15T56CAY (ST DS): V_RM 48 V, V_BR 53.3-58.9 V, V_CL 77.4 V at 20 A (25 C), R_D 0.925 Ohm, alpha_T 10.3e-4 /K.
TLV = dict(VOS=9e-3, HYS=(2e-3, 8e-3), IQ=3.6e-6, TPD25=4e-6)
T31 = dict(VOS=8e-3, HYS=(2e-3, 17e-3), IQ=0.9e-6)
REF = dict(V=1.25, TOL=0.0015, TC=30e-6, IQ=8.5e-6)
DT = 45.0                                                  # K, 25 -> 70 C
VREF = (REF["V"] * (1 - REF["TOL"] - REF["TC"] * DT), REF["V"] * (1 + REF["TOL"] + REF["TC"] * DT))
ATL = dict(VR=(2.487, 2.512), DEV=0.027, DVKA=2.7e-3, IREF=0.7e-6, IMIN=80e-6, ZKA=0.65)
SM15 = dict(VRM=48.0, VBR=(53.3, 58.9), VCL20=77.4, RD=0.925, AT=10.3e-4)
I_PP = 7.8                                                 # accepted surge spec (lead ruling 7739664011)
V_TVS = (SM15["VCL20"] - SM15["RD"] * (20.0 - I_PP)) * (1 + SM15["AT"] * DT)   # 69.18 V at 7.8 A, 70 C

# ================================================================ rev 11f design constants
# Z152 rail: ATL431LI shunt, R1 88.7 k / R2 100 k 1 % (top / bottom)
R1Z, R2Z = 88.7e3, 100e3


def vz_rail():
    klo = 1 + R1Z * 0.99 / (R2Z * 1.01)
    khi = 1 + R1Z * 1.01 / (R2Z * 0.99)
    lo = (ATL["VR"][0] - ATL["DEV"]) * klo - ATL["DVKA"] * (4.9 - 2.5) * klo
    hi = (ATL["VR"][1] + ATL["DEV"]) * khi + ATL["IREF"] * R1Z * 1.01 + ATL["ZKA"] * 2e-3
    return lo, hi


VZ = vz_rail()
C_R = (10e-6 * 0.65, 10e-6 * 1.1)                          # 10 uF 16 V X7R 0805 (C380347): min with bias / temp / tol
# Z152 feed: Q176 two-transistor limiter (rev 11e), R_ZS re-sized. MMDT5551 has no V_BE(on) limits in either datasheet
# (Diodes DS30237; C41375116): V_BE band 0.40-0.70 V is the typical curve at 1-30 uA over -20...70 C with a guard
# band [typical-curve basis: bench P-Z1]; Q176a V_BE <= V_BE(sat) max 1.0 V; h_FE 50 (cold, below the 80 min at 25 C)
# ... 300 (h_FE(2) max).
R_ZS, R_ZB = float(os.environ.get("R11F_RZS", "619")), 220e3
VBE_Z = (0.40, 0.70)
HFE_Z = (50.0, 300.0)
V_DZ = (0.3, 0.855)                                        # BAV70 V_F, 10 mA max 855 mV (Nexperia)
I_ZLIM = (VBE_Z[0] / (R_ZS * 1.01), VBE_Z[1] / (R_ZS * 0.99))


def i_zfeed_f(a, hi=True, rail=None):
    if hi:
        von = B.VZ152[0] + V_DZ[0] + 2 * VBE_Z[0]
        if a <= von:
            return 0.0
        irb = (a - von) / (R_ZB * 0.99)
        return min(HFE_Z[1] * irb, I_ZLIM[1]) + irb
    rail = VZ[1] if rail is None else rail
    irb = max(0.0, (a - rail - V_DZ[1] - 1.0 - VBE_Z[1]) / (R_ZB * 1.01))
    hr = max(0.0, (a - rail - V_DZ[1] - 0.3) / (R_ZS * 1.01))      # headroom: Q176a saturated, V_CE(sat) 0.3 V
    return min(HFE_Z[0] * irb, I_ZLIM[0], hr) + irb


# Q150 gate sinks: R_E 27 k -> 51.1 k 1 %; NPN emitter-follower turn-off (Q181 MMDT5551 + D181 / D182 BAS116), G-S 100 k
# -> R_X 2.2 M. Sink max at V_BE 0 (bound), min at V_BE(sat) max 1.0 V (datasheet).
R_E_F = 51.1e3
V_BCH = E.V_BCH
I_SINK_F = ((V_BCH[0] - 1.0) / (R_E_F * 1.01), V_BCH[1] / (R_E_F * 0.99))
R_X = 2.2e6
I_RX = (12.6 + 1.0) / (R_X * 0.99)                         # R_X at the Z150 clamp max + D181 V_F: billed as the loss
B.I_G150_MIN = I_SINK_F[0] - I_RX
B.T_BP_ON = B.Q_G150 / B.I_G150_MIN
Cc.T_BP_ON = B.T_BP_ON
# Q162 gate 1 M (to Q163) / G-S 2.2 M || Z154 11.4 V
R_G162, R_GS162, VZ154 = 1.0e6, 2.2e6, 11.4
# Q164 base 1 M to the Q165 collector (B-E 100 k); Q165 inputs 470 k x3 (B-E 1 M)
R_B164, R_IN165 = 1.0e6, 470e3
# OV divider: R_OVT = 3 x 1.00 M 0.1 % (C706228); R_OVB, R_H from the search (section OV3)
R_OVT = 3.0e6
R_OVB = float(os.environ.get("R11F_ROVB", "76.8e3"))     # Vishay TNPW060376K8BEEA 0.1 % 25 ppm 0603 (C1870357)
R_OVH = float(os.environ.get("R11F_ROVH", "15.0e6"))
# sag divider: 1.00 M 0.1 % / R_SAGB 0.1 %
R_SAGT = 1.0e6
R_SAGB = float(os.environ.get("R11F_RSAGB", "66.5e3"))
# SAG timer: C_T 22 nF C0G 5 % (1206) || R_T 0.1 %; T_W: C_W 100 nF C0G 5 % (C170182) || R_W 3.3 M 1 %
C_T, C_T_TOL = 22e-9, 0.05 + 30e-6 * 65
R_T = float(os.environ.get("R11F_RT", "422e3"))
R_T_TOL = 0.001 + 25e-6 * 65
C_W, C_W_TOL, R_W, R_W_TOL = 100e-9, 0.05 + 30e-6 * 65, 3.3e6, 0.01 + 100e-6 * 65
# T_W hold-off: DROPPED by lead ruling #8 7752879917 item 1 (it only limited a double fault). R11F_TW=1 restores the
# rev 11f draft (U179 / U180 / D_W / C_W / R_W + 2 decaps) for comparison only; the operative build is R11F_TW=0.
TW_ON = os.environ.get("R11F_TW", "0") == "1"
I_R_BAV199, I_R_BAS116 = 80e-9, 80e-9                     # 150 C datasheet maxima, billed at every temperature
V_F_BAV199, V_F_BAS116 = (0.45, 0.9), (0.45, 1.0)
V_F_BAV70 = (0.3, 0.715)                                   # 1 mA max (Nexperia); the sag pick-off carries < 25 uA
C_IN_F = 0.1e-6 * 1.10 * 1.15                              # 100 nF 100 V X7R 0805 (C106243): +10 % tol, +15 % X7R
R_PU_F = 1.0e6                                             # four Z152-domain pull-ups 330 k -> 1 M

# ---- Z152 load at datasheet maximum
Z152_INH = 0.35e-3 - 4 * 50e-6                             # rev 11b-11d logic (U156, LVC1G / LVC14), pull-ups listed below


def z152_load():
    v = VZ[1]
    rows = [("Inherited rev 11b–11d logic (U156, LVC1G / LVC14 ×6) [verify at schematic freeze]", Z152_INH),
            ("Four Z152-domain pull-ups 1 M (all low)", 4 * v / (R_PU_F * 0.99)),
            ("U171 / U173 TLV3012B I_Q max", 2 * TLV["IQ"]),
            (("U174 / U179 TLV7031 I_CC max" if TW_ON else "U174 TLV7031 I_CC max"), (2 if TW_ON else 1) * T31["IQ"]),
            ("U181 REF3312 I_Q max [verify DS]", REF["IQ"]),
            (("U170 / U172 LVC1G74, U177 LVC1G32, U178 LVC1G02, U180 LVC1G08: I_CC 10 µA max each" if TW_ON else
              "U170 / U172 LVC1G74, U177 LVC1G32, U178 LVC1G02: I_CC 10 µA max each"), (5 if TW_ON else 4) * 10e-6),
            ("U175 74HC4060 I_CC max (85 °C, 6 V)", 80e-6),
            ("C_T recharge (22 nF to V_H max at 121.2 crests / s)", C_T * (1 + C_T_TOL) * (v - V_F_BAV199[0]) * 2 * 60.6)]
    if TW_ON:
        rows += [("R_W discharge path (C_W recharge on PERM↑, averaged ≤ 1 / T_W)", v / (R_W * (1 - R_W_TOL)))]
    rows += [
            ("Q165 inputs 3 × 470 k (OV, BPF, PC_EN̅ all high)", 3 * v / (R_IN165 * 0.99)),
            ("U182 ATL431 I_min max (regulation)", ATL["IMIN"]),
            ("ATL431 divider 88.7 k + 100 k", v / ((R1Z + R2Z) * 0.99))]
    return rows, sum(r[1] for r in rows)


Z_ROWS, Z_LOAD = z152_load()

# ---- aux currents at datasheet maximum
R_RA = E.R_RA
I_CLEAK, I_PF = E.I_CLEAK, E.I_PF_ALLOW
I_TVS = 1e-6 * 2 + 10e-6                                   # SM15T56CAY I_RM <= 1 uA at 85 C (x2) + Q166 BSS123 I_DSS
R_PK = E.R_PK_E


def i_bulk_D(v):
    """Bulk aux (A), State D / normal run (Q165 off: PC_EN inactive, OV inactive below the falling threshold, BPF clear)."""
    sink = 2 * I_SINK_F[1] * min(1.0, v / 5.0) + 2 * min(v, 13.6) / (R_X * 0.99)
    q162 = max(0.0, v - min(VZ154, v * R_GS162 / (R_GS162 + R_G162))) / (R_G162 * 0.99)
    ov = v / ((R_OVT * 0.999 + R_OVB * R_OVH / (R_OVB + R_OVH)) * 0.999)
    return sink + q162 + 2 * v / (R_RA * 0.999) + ov + I_CLEAK + I_TVS + I_PF


def i_bulk_pre(v):
    """Bulk aux in precharge / fault states: + Q164 base (Q165 on) + Q162 G-S (Q164 holds G at S)."""
    return i_bulk_D(v) + max(0.0, v - 1.05) / (R_B164 * 0.99) + v / (R_GS162 * 0.99)


def i_bulk_max(v):
    return max(i_bulk_D(v), i_bulk_pre(v))


def i_line_f(vt):
    a = abs(vt)
    return i_zfeed_f(a) + a / (R_PK * 0.999) + a / ((R_SAGT + R_SAGB) * 0.998)


def irms_line_f(vrms, n=2000, f=i_line_f):
    s = 0.0
    for k in range(n):
        s += f(SQ2 * vrms * math.sin(math.pi * (k + 0.5) / n)) ** 2
    return math.sqrt(s / n)


K_H = 2.0                                                   # C_IN rms factor in the DP (checked in section AUX)


def i_cin_rms(vrms):
    return K_H * 2 * math.pi * 60.6 * C_IN_F * vrms


P_AUX_BULK_F = VB33 * i_bulk_max(VB33)
_I_LEAK_SD_11B = B.i_leak_sd


def i_bulk_sdclr(v):
    """Bulk load during a NORMAL precharge (first light / SD clear time), datasheet maxima: U156 + OV dividers, C_BULK
    leakage, TVS / Q166, PF allowance, Q164 base (Q165 on). Q150 sinks off (BP_CMD low until closure), Q163 off
    (BP_DLYs low) so no Q162 gate current, Q164 holds Q162 G = S (no G-S current)."""
    ov = v / ((R_OVT * 0.999 + R_OVB * R_OVH / (R_OVB + R_OVH)) * 0.999)
    return 2 * v / (R_RA * 0.999) + ov + I_CLEAK + I_TVS + I_PF + max(0.0, v - 1.05) / (R_B164 * 0.99)


B.i_leak_sd = i_bulk_sdclr      # SD clear time (sec R, inherited): normal-precharge bulk load at datasheet maximum
I_Z152_F = i_zfeed_f(SQ2 * VMAXL - 0.3)
I_UP_F = A.I_UP - A.I_CIN - A.I_Z152 + C_IN_F * R11.DVDT + I_Z152_F + (SQ2 * VMAXL) / ((R_SAGT + R_SAGB) * 0.998)
I_BULK_USE = [i_bulk_D]                                     # sim: State D (section HS adds R_BL)


def sim_f(vrms, rext, rb, C, load, T, n=RW.N, vc0=None, outage=None, pfb=True, t_meas=1.0, win=0.2, rs=None):
    """rework.sim + rev 11f aux: line aux and the SIGNED C_IN current on the terminal current; bulk aux on the bulk."""
    rs = Dd.R_Q162_D if rs is None else rs
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * n)
    R = rext + rb
    vc = (RW.SQ2 * vrms - 2 * RW.VD - 1.0) if vc0 is None else vc0
    Kk = int(T * RW.F * n)
    W = int(round(win * RW.F * n))
    k0 = int(t_meas * RW.F * n)
    ci = [0.0] * (Kk + 1)
    cv = [0.0] * (Kk + 1)
    vmin, hp, hpmin, last, ipk = 1e9, 0.0, 1e9, 1, 0.0
    vts_prev = None
    ib_ = I_BULK_USE[0]
    for k in range(Kk):
        t = k * dt
        vs = RW.SQ2 * vrms * math.sin(w * t)
        if outage and outage[0] <= t < outage[1]:
            vs = 0.0
        i = (abs(vs) - 2 * RW.VD - vc) / R
        if i < 0:
            i = 0.0
        vt = abs(vs) - i * rext
        ip = (vt - RW.V_PFB_D) / RW.R_PFB if (pfb and vt > RW.V_PFB_D) else 0.0
        sg = 1 if vs >= 0 else -1
        vts = sg * vt
        icap = 0.0 if vts_prev is None else C_IN_F * (vts - vts_prev) / dt
        vts_prev = vts
        it = sg * (i + ip + i_line_f(vt)) + icap
        pw = load(t, vc)
        if vc > 5.0:
            pin = pw / RW.ETA
            if rs > 0:
                d = vc * vc - 4 * rs * pin
                il = (vc - math.sqrt(d)) / (2 * rs) if d > 0 else vc / (2 * rs)
            else:
                il = pin / vc
            il += ib_(vc)
        else:
            il = 0.0
        vc += (i - il) * dt / C
        ci[k + 1] = ci[k] + it * it
        cv[k + 1] = cv[k] + vt * vt
        if k >= k0:
            vmin = min(vmin, vc)
            ipk = max(ipk, abs(it))
        if sg != last:
            if k >= k0 and hp > 0:
                hpmin = min(hpmin, hp)
            hp = 0.0
            last = sg
        hp = max(hp, vt)
    va = vae = 0.0
    for k in range(k0, Kk - W + 1):
        irms = math.sqrt((ci[k + W] - ci[k]) / W)
        vtr = math.sqrt((cv[k + W] - cv[k]) / W)
        va = max(va, irms * vtr)
        vae = max(vae, irms * vrms)
    return dict(va=va, va_emf=vae, vmin=vmin, vtpk=hpmin, ipk=ipk)


def dp_va_f(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=100, keep=False, **kw):
    """R10.dp_va with the rev 11f aux: bulk aux (max of the run / precharge states) as rest at the 33 VAC bulk; line aux
    and the C_IN current by the rms triangle inequality."""
    rest0 = VF.REST_RX
    VF.REST_RX = rest0 + RW.ETA * P_AUX_BULK_F
    try:
        r, lb = E._dp0(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=N, keep=keep, **kw)
    finally:
        VF.REST_RX = rest0
    r = dict(r)
    r["va_emf"] = r["va_emf"] + vrms * (irms_line_f(vrms) + i_cin_rms(vrms))
    return r, lb


# ---- install: every rev 11e function that reads these globals now bills the rev 11f aux
RW.sim = sim_f
E.sim_aux = sim_f
R10.dp_va = dp_va_f
E.i_bulk_11e = i_bulk_max                                   # att_dp / att_single / f2 (superset: max of states)
E.i_line = i_line_f
E.irms_line = irms_line_f
E.P_AUX_BULK = P_AUX_BULK_F
E.I_UP_E = I_UP_F
E.R_SAGT, E.R_SAGB = R_SAGT, R_SAGB
B.I_UP = I_UP_F
A.I_UP = I_UP_F
A.I_Z152 = I_Z152_F
VB_AUX_E = VB33 * E.i_bulk_11d(VB33)


# ================================================================ AUX
def cin_ratio(vrms=33.0, rext=0.5):
    """rms of the simulated C_IN current (State D, steady) / (omega C V_rms): checks K_H."""
    base, peak, per, blen, extra, _ = RW.scen("D", VF.P_CAP)
    ld = RW.bursts(base, peak, per, blen, 1.0, extra)
    n = RW.N
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * n)
    vc = SQ2 * vrms - 2 * RW.VD - 1.0
    R = rext + RW.RS * 0.95
    prev, s, m = None, 0.0, 0
    for k in range(int(1.0 * RW.F * n)):
        vs = SQ2 * vrms * math.sin(w * k * dt)
        i = max(0.0, (abs(vs) - 2 * RW.VD - vc) / R)
        vt = (abs(vs) - i * rext) * (1 if vs >= 0 else -1)
        if prev is not None and k > int(0.5 * RW.F * n):
            ic = C_IN_F * (vt - prev) / dt
            s += ic * ic
            m += 1
        prev = vt
        pw = ld(k * dt, vc)
        vc += (i - pw / RW.ETA / vc - i_bulk_D(vc)) * dt / RW.C0
    return math.sqrt(s / m) / (2 * math.pi * RW.F * C_IN_F * vrms)


def sec_AUX():
    print("## AUX. Aux currents at datasheet maximum, every state (finding 3)\n")
    v = VB33
    rows = [
        ("Q150a / Q150b gate sinks (MMDT5551, R_E)", f"27.0 k: {2 * E.I_SINK[1] * 1e3:.3f} mA (V_BE 0.45)",
         f"**{R_E_F / 1e3:g} k, V_BE 0 bound: {2 * I_SINK_F[1] * 1e3:.3f} mA**; + R_X 2 × {R_X / 1e6:g} M at the clamp {2 * I_RX * 1e3:.3f} mA"),
        ("Q162 gate (to Q163)", f"470 k / 1 M: {max(0, v - 11.4) / (470e3 * 0.99) * 1e3:.3f} mA",
         f"**1 M / 2.2 M: {max(0, v - min(VZ154, v * 2.2 / 3.2)) / 0.99e6 * 1e3:.3f} mA**"),
        ("U156a / U156b dividers 2 × 1.0309 M", f"{2 * v / (R_RA * 0.999) * 1e3:.3f} mA", "same"),
        ("OV divider", f"3.32 M + 78.7 k: {v / ((3.32e6 + 78.7e3) * 0.99) * 1e3:.4f} mA",
         f"3 × 1.00 M 0.1 % + {R_OVB / 1e3:g} k ‖ R_H: {v / ((R_OVT + R_OVB) * 0.998) * 1e3:.4f} mA"),
        ("C_BULK leakage EEVFK2A331M (0.01 CV at rated V)", f"{I_CLEAK * 1e3:.3f} mA", "same"),
        ("TVS I_R + Q166 I_DSS", "15 µA (SMBJ48CA est.)", f"{I_TVS * 1e6:.0f} µA (SM15T56CAY I_RM ≤ 1 µA at 85 °C × 2 + BSS123 10 µA)"),
        ("PF divider allowance (#9 ≥ 1 MΩ)", f"{I_PF * 1e3:.3f} mA", "same"),
        (f"**Precharge / fault states only**: Q164 base {R_B164 / 1e6:g} M (Q165 on) + Q162 G–S 2.2 M", "47 k / 100 k (rev 11e, not billed)",
         f"{(max(0, v - 1.05) / (R_B164 * 0.99) + v / (R_GS162 * 0.99)) * 1e3:.3f} mA (billed in every DP bound)"),
        ("Q164 / Q165 drive check", "—", f"Q164 base ≥ {((v - 1.05) / (R_B164 * 1.01) - 1.05 / 99e3) * 1e6:.0f} µA vs Q162 gate pull {v / 0.99e6 * 1e6:.0f} µA / h_FE min 50 = {v / 0.99e6 / 50 * 1e6:.1f} µA; Q165 base ≥ {((4.2 - 1.0) / (R_IN165 * 1.01) - 1.0 / 0.99e6) * 1e6:.1f} µA vs Q164 base {(v / (R_B164 * 0.99)) * 1e6:.0f} µA / h_FE min 30 = {v / (R_B164 * 0.99) / 30 * 1e6:.1f} µA"),
    ]
    print(f"Bulk side at {v:.2f} V (33 VAC, V_D min):\n")
    print("| Load | Rev 11e | Rev 11f |\n|---|---|---|")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")
    pe, pD, pP = v * E.i_bulk_11d(v) * 0 + v * (2 * E.I_SINK[1] + max(0, v - 11.4) / (470e3 * 0.99) + 2 * v / (R_RA * 0.999)
                                               + v / ((3.32e6 + 78.7e3) * 0.99) + I_CLEAK + 15e-6 + I_PF), \
        v * i_bulk_D(v), v * i_bulk_pre(v)
    print(f"| **Total, State D** | **{pe * 1e3:.1f} mW** | **{pD * 1e3:.1f} mW** (−{(pe - pD) * 1e3:.1f}) |")
    print(f"| **Total, precharge / fault (DP billing)** | — | **{pP * 1e3:.1f} mW** |\n")
    kr = cin_ratio()
    print("Line side (instantaneous terminal current in the sim; rms triangle inequality in the DP):\n")
    print("| Load | Rev 11f |\n|---|---|")
    print(f"| Z152 feed: BAV70 → Q176 limiter (R_ZS {R_ZS:g} Ω 1 %, R_ZB 220 k) → ATL431 shunt | min(h_FE {HFE_Z[1]:g} × I_RB, "
          f"V_BE {VBE_Z[1]} / R_ZS = {I_ZLIM[1] * 1e3:.3f} mA) + I_RB |")
    print(f"| Crest detector 261 k + 32.4 k | |v_t| / 293.1 k |")
    print(f"| Sag divider 1.00 M + {R_SAGB / 1e3:g} k (via D164) | |v_t| / {(R_SAGT + R_SAGB) / 1e6:.4f} M |")
    print(f"| **C_IN 100 nF 100 V X7R** (max {C_IN_F * 1e9:.1f} nF) | sim: signed C dv/dt of the simulated terminal voltage; DP: "
          f"K_H × ω C V_rms, K_H = {K_H} (sim ratio at 33 VAC State D: **{kr:.2f}**: {'covered' if kr <= K_H else 'NOT covered'}) |")
    for vr in (17.5, 24.0, 33.0):
        print(f"| I_rms at {vr} VAC | {irms_line_f(vr) * 1e3:.3f} mA + C_IN {i_cin_rms(vr) * 1e3:.3f} mA "
              f"({vr * (irms_line_f(vr) + i_cin_rms(vr)) * 1e3:.1f} mVA in the DP) |")
    print(f"\nDP billing: rest + η × **{P_AUX_BULK_F * 1e3:.1f} mW** (bulk aux, max of the run / precharge states, at "
          f"{VB33:.2f} V) and + V_rms × (I_rms,line + K_H ω C_IN V_rms). I_UP (precharge-state line current, peak): "
          f"**{I_UP_F * 1e3:.2f} mA** (rev 11e {E.I_UP_E if False else 8.47:.2f}; C_IN 0.22 → {C_IN_F * 1e6:.4f} µF max, "
          f"sag divider now in I_UP). State D bills the run-state bulk aux (Q165 off is structural there: PC_EN̅ "
          "inactive, BPF clear, OV below its falling threshold).\n")
    K["R11F-AUX-D-mW"] = f"{pD * 1e3:.1f} (11e {pe * 1e3:.1f})"
    K["R11F-AUX-PRE-mW"] = f"{pP * 1e3:.1f}"
    K["R11F-KH"] = f"{kr:.2f} (billed {K_H})"
    K["R11F-IUP"] = f"{I_UP_F * 1e3:.2f}"
    K["R11F-TBP-ON"] = f"{B.T_BP_ON * 1e3:.2f} ms (net {B.I_G150_MIN * 1e6:.1f} uA)"


# ================================================================ Z
def z_rail_sim(crest, load, cr, f=59.4, n=4000, cyc=6):
    dt = 1 / (f * n)
    w = 2 * math.pi * f
    rail = VZ[0]
    rmin, q, t = rail, 0.0, 0.0
    for k in range(cyc * n):
        a = abs(crest * math.sin(w * k * dt))
        i = i_zfeed_f(a, hi=False, rail=VZ[1])
        rail = min(VZ[0], rail + (i - load) * dt / cr)
        if k >= n:
            rmin = min(rmin, rail)
            q += i * dt
            t += dt
    return rmin, q / t


def crest_min_pre():
    """Lowest terminal crest with Z152 required: State D loaded (rev 11e vt_loaded_min_175) or early precharge at 17.5 VAC,
    R_ext 4 Ohm, bulk 0, R_PC path min (the precharge current drops the terminal)."""
    vd = E.vt_loaded_min_175()
    i0 = (SQ2 * 17.5 - 2 * A.VD_MIN) / (RW.R_EXT_LOW + RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL))
    vp = SQ2 * 17.5 - i0 * RW.R_EXT_LOW
    return min(vd, vp), vd, vp


def sec_Z():
    print("## Z. Z152 rail: ATL431 shunt, Q176 limiter, datasheet limits (finding 4)\n")
    cmin, vd, vp = crest_min_pre()
    print("| Load (datasheet maximum) | Current |\n|---|---|")
    for nm, i in Z_ROWS:
        print(f"| {nm} | {i * 1e6:.1f} µA |")
    print(f"| **Total** | **{Z_LOAD * 1e3:.3f} mA** |\n")
    rmin, avg = z_rail_sim(cmin, Z_LOAD, C_R[0])
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| Regulated rail (I_KA ≥ 80 µA) | **{VZ[0]:.3f}–{VZ[1]:.3f} V** | ATL431LI V_REF 2.487–2.512 V ± V_I(dev) 27 mV, "
          "R1 88.7 k / R2 100 k 1 %, I_ref ≤ 0.7 µA × R1, ΔV_ref/ΔV_KA −2.7 mV/V, Z_KA 0.65 Ω |")
    print(f"| Lowest terminal crest with Z152 required | **{cmin:.2f} V** | State D loaded {vd:.2f} V; early precharge "
          f"(17.5 VAC, R_ext 4 Ω, bulk 0) {vp:.2f} V |")
    print(f"| Limiter, delivered (min corner) | **{avg * 1e3:.3f} mA** average vs load {Z_LOAD * 1e3:.3f} mA: "
          f"**{(avg / Z_LOAD - 1) * 100:+.0f} %** | V_BE ≥ {VBE_Z[0]} V, h_FE ≥ {HFE_Z[0]:g}, Q176a V_BE ≤ 1.0 V, BAV70 "
          f"≤ {V_DZ[1]} V, rail at its max, 59.4 Hz |")
    print(f"| **Rail minimum** (ripple between crests, C_R 10 µF X7R min {C_R[0] * 1e6:.1f} µF) | **{rmin:.3f} V** | the "
          "ATL431 stops sinking below its regulation point; the load is billed in full (incl. its own I_min) |")
    marg = [(("SN74LVC1G74 / 1G32 / 1G02 / 1G08 V_CC min" if TW_ON else "SN74LVC1G74 / 1G32 / 1G02 V_CC min"), 1.65), ("TLV3012B V_S min", 1.8), ("TLV7031 V_DD min", 1.6),
            ("74HC4060 V_CC min", 2.0), ("REF3312 V_IN min [verify DS]", 1.8), ("U156 TPS3808 V_DD min", 1.7)]
    for nm, vmin in marg:
        print(f"| Reset / operating margin: {nm} | {rmin - vmin:+.2f} V | rail min − {vmin} V |")
    sub = rmin >= B.VZ152[0] and VZ[1] <= B.VZ152[1]
    print(f"| Logic-high into the 11b thresholds | rail {rmin:.2f}–{VZ[1]:.2f} V {'⊂' if sub else '**NOT ⊂**'} the billed "
          f"{B.VZ152[0]}–{B.VZ152[1]} V | inherited sections keep VZ152 = {B.VZ152[0]}–{B.VZ152[1]} "
          f"({'superset: pass' if sub else 'FAIL'}) |")
    K["R11F-Z-SUBSET"] = "pass" if sub else "FAIL"
    print(f"| **Maximum line draw** | ≤ {I_ZLIM[1] * 1e3:.3f} mA + I_RB (h_FE max {HFE_Z[1]:g}); at the 33 VAC crest "
          f"**{I_Z152_F * 1e3:.3f} mA** | V_BE {VBE_Z[1]} V bound (typical-curve guard band); datasheet-only coarse "
          f"bound V_BE ≤ V_BE(sat) 1.0 V: {1.0 / (R_ZS * 0.99) * 1e3:.3f} mA (see §R11f risk note) |")
    print(f"| C_Z / R_ZS short (single fault) | Q176 sense lost: I ≤ h_FE max × I_RB ≤ {HFE_Z[1] * (SQ2 * VMAXL) / (R_ZB * 0.99) * 1e3:.0f} mA "
          f"peak into the ATL431 (I_KA max 15 mA): **ATL431 over-current at high line** → the rail may collapse (fail-dark: "
          "BPF / count POR) | VA: ≤ 63 mA peak line-side, a single-fault load inside 5.1 VA (≤ 33 VAC × 45 mA rms = 1.5 VA "
          "worst) |")
    print(f"| Hot-plug / surge | Q176a V_CE ≤ terminal {V_TVS:.1f} V vs 160 V; R_ZB 220 k 0805 150 V: {V_TVS:.1f} V |")
    K["R11F-Z-LOAD"] = f"{Z_LOAD * 1e3:.3f} mA"
    K["R11F-Z-DELIV"] = f"{avg * 1e3:.3f} mA ({(avg / Z_LOAD - 1) * 100:+.0f} %)"
    K["R11F-Z-RAILMIN"] = f"{rmin:.3f} V (regulated {VZ[0]:.3f}-{VZ[1]:.3f})"
    K["R11F-Z-LINEMAX"] = f"{I_Z152_F * 1e3:.3f} mA"
    print()


# ================================================================ PC
def sec_PC():
    print("## PC. Line-only P_CAP, luminance, store cap (lead 7747080073 / ruling)\n")
    la = E.lum(VF.P_CAP, BF.REST_AWAKE)
    lp = E.lum(VF.P_CAP, BF.REST_AWAKE + E.P_ADD_E)
    print(f"U92 RT {E.U92_RT_E / 1e3:g} k → **P_CAP {VF.P_CAP:.4f} W** (unchanged from rev 11e). Line-only rest-awake "
          f"**{la:.0f} cd/m²** ({lp:.0f} with P_ADD billed): UX accepted 233 (floor 225). State D (section D) is set by the "
          "rest-power retry state, not by P_CAP, so the rev 11f margin is bought on the aux currents.\n")
    print("**Store cap: 255 cd/m²** (lead ruling: the #9 basis, not 275). It is a separate cap enforced by the store / boost "
          "budget (#9) and **does not share P_CAP** (U92 limits only the line-fed rail). **P-OC10:** photometer, through "
          "the cover, line-only rest-awake ≥ 225 cd/m² at the operative RT, and store session ≤ 255 cd/m².\n")
    K["R11F-LUM"] = f"{la:.0f} ({lp:.0f} with P_ADD)"


# ================================================================ OV3
def ov3_thr(rb, rh):
    tb = 0.001 + 25e-6 * DT
    tt = 0.001 + 25e-6 * DT
    th = 0.01 + 100e-6 * DT
    xmax = VREF[1] + TLV["VOS"] + TLV["HYS"][1] / 2
    xmin = VREF[0] - TLV["VOS"] - TLV["HYS"][1] / 2

    def rising(x, rt, rb_, rh_):
        rp = rb_ * rh_ / (rb_ + rh_)
        return x * (rt + rp) / rp

    def falling(x, rt, rb_, rh_, voh):
        return rt * (x / rb_ + (x - voh) / rh_) + x
    rmax = rising(xmax, R_OVT * (1 + tt), rb * (1 - tb), rh * (1 - th))
    rmin = rising(xmin, R_OVT * (1 - tt), rb * (1 + tb), rh * (1 + th))
    fmin = falling(xmin, R_OVT * (1 - tt), rb * (1 + tb), rh * (1 - th), VZ[1])
    fmax = falling(xmax, R_OVT * (1 + tt), rb * (1 - tb), rh * (1 + th), 4.2)
    return rmin, rmax, fmin, fmax


T_ALLOC = 200e-6
T_RESP_DS = TLV["TPD25"] + 5e-6 + 96e-9 / 5.9e-3


def ov3_vin(rb, rh, t=T_ALLOC):
    rmin, rmax, fmin, fmax = ov3_thr(rb, rh)
    k = rb / (R_OVT + rb)
    od = 0.100 / k
    dvdt = (V_TVS - rmin) / (RW.RS * 0.95) / A.C_MIN
    return rmax + od + dvdt * t, od, dvdt


def sec_OV3():
    rmin, rmax, fmin, fmax = ov3_thr(R_OVB, R_OVH)
    vin, od, dvdt = ov3_vin(R_OVB, R_OVH)
    vin_ds, _, _ = ov3_vin(R_OVB, R_OVH, T_RESP_DS)
    print("## OV3. OV cutoff and the transient envelope (finding 1)\n")
    print("```\nU181 REF3312 1.25 V (Z152) → REF net: U171 IN−, U173 IN−, U174 IN+" + (", U179 IN+" if TW_ON else "") + " (one reference; 100 nF out)\n"
          f"U171 TLV3012B: IN+ = bulk × {R_OVB / 1e3:g} k / (3 × 1.00 M 0.1 % + {R_OVB / 1e3:g} k 0.1 %), R_H {R_OVH / 1e6:g} M 1 % "
          f"OUT → IN+; OUT = OV → {R_IN165 / 1e3:g} k → Q165 (B–E 1 M)\nQ165 → Q164 (base {R_B164 / 1e6:g} M from the bulk, B–E 100 k) → Q162 gate "
          "to source: Q162 fully OFF (no linear region)\n```\n")
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| Rising threshold | **{rmin:.2f}–{rmax:.2f} V** | REF3312 {VREF[0]:.4f}–{VREF[1]:.4f} V (±0.15 %, 30 ppm/K × 45 K), "
          f"V_OS ±9 mV, V_HYS ≤ 8 mV (TLV3012B, over temp), dividers 0.1 % 25 ppm/K, R_H 1 % 100 ppm/K |")
    print(f"| Falling threshold | **{fmin:.2f}–{fmax:.2f} V** | V_OH = rail {4.2}–{VZ[1]:.2f} V through R_H |")
    print(f"| Inactive in the VA corners | falling min {fmin:.2f} V vs 33 VAC bulk {VB33:.2f} V: **{fmin - VB33:+.2f} V** | "
          "OV never asserts in a normal state |")
    print(f"| Worst-case slew | ({V_TVS:.1f} − {rmin:.1f}) V / (R_S × 0.95 = {RW.RS * 0.95:.2f} Ω) / C_BULK min "
          f"{A.C_MIN * 1e6:.0f} µF = **{dvdt / 1e3:.2f} V/ms** | zero bridge drop; the clamp at the terminals |")
    print(f"| Overdrive to the t_pd spec point | 100 mV at IN+ = **{od:.2f} V** on the bulk | TLV3012B t_pd is specified at "
          "100 mV overdrive |")
    print(f"| Cutoff delay | datasheet sum {T_RESP_DS * 1e6:.0f} µs (t_pd 4 µs at 25 °C + Q165 / Q164 5 µs + Q162 Q_g 96 nC "
          f"/ 5.9 mA); **design allocation {T_ALLOC * 1e6:.0f} µs** (t_pd has no over-temperature limit: bench P-OV1) | "
          "allocation is 12× the datasheet sum |")
    print(f"| **Buck VIN max** | rising max {rmax:.2f} + {od:.2f} + {dvdt / 1e3:.2f} V/ms × {T_ALLOC * 1e6:.0f} µs = "
          f"**{vin:.2f} V** (datasheet sum: {vin_ds:.2f} V) | LMR38020 80 V: **{80 - vin:+.1f} V** (rule ≥ 20 V) |\n")
    print("Search (0.1 % R_OVB × 1 % R_H). Rule (lead disposition item 1): buck VIN max ≤ 57.5 V with the 200 µs "
          "allocation and ≥ 20 V headroom; among those, keep the largest falling margin over the 33 VAC bulk. 76.8 k / 15 M "
          "qualifies (75 k gives 58.3 V; 78.7 k cuts the falling margin to ≈ +1.1 V). R_OVB is 0603 (≤ 1.7 V across it; "
          "no stocked 0805 76.8 k 0.1 % on LCSC 2026-12-15 13:57 PST).\n")
    print("| R_OVB | R_H | Rising | Falling | Falling − (V_B33 + 0.5) | VIN max | Headroom |\n|---|---|---|---|---|---|---|")
    for rb in (73.2e3, 75.0e3, 76.8e3, 78.7e3):
        for rh in (10e6, 12e6, 15e6):
            a = ov3_thr(rb, rh)
            vv, _, _ = ov3_vin(rb, rh)
            mk = "**" if (rb == R_OVB and rh == R_OVH) else ""
            print(f"| {mk}{rb / 1e3:g} k{mk} | {rh / 1e6:g} M | {a[0]:.2f}–{a[1]:.2f} | {a[2]:.2f}–{a[3]:.2f} | "
                  f"{a[2] - VB33 - 0.5:+.2f} | {vv:.2f} | {80 - vv:+.1f} |")
    print()
    print(f"**SM15T56CAY residual (accepted surge spec I_PP ≤ 7.8 A, 10/1000 µs, ≤ 70 °C).** From the ST datasheet: V_CL "
          f"{SM15['VCL20']} V at 20 A, R_D {SM15['RD']} Ω, α_T {SM15['AT'] * 1e4:.1f}e-4 /K: V_CL(7.8 A) = "
          f"({SM15['VCL20']} − {SM15['RD']} × {20 - I_PP:.1f}) × (1 + α_T × 45 K) = **{V_TVS:.2f} V** at 70 °C. V_RM 48 V ≥ 33 VAC "
          f"crest {SQ2 * 33:.2f} V; V_BR min 53.3 V.\n")
    rows = [
        ("D5 / D6 **SM15T56CAY** (SMC)", "terminals", None, None, "the clamp"),
        ("C_IN 100 nF 100 V X7R 0805 (C106243)", "terminals", 100, V_TVS, "rev 11e 250 V part dropped"),
        ("Bridge D1–D4, crowbar D22–D25 MBRS2H100T3G (pinned part)", "terminals", 100, V_TVS, "STPS3150U dropped"),
        ("Q150a / Q150b SUM90P10-19L", "bridge (+) – bulk", 100, V_TVS, "zero bridge drop billed"),
        ("Q158 DMP10H400SE", "bridge (+) – R_PC", 100, V_TVS, ""),
        ("Q162 SQD40P10-40L (V_DS = bulk when cut off)", "bulk – VIN", 100, V_TVS, ""),
        ("BSS123 (Q151 Q156 Q157 Q159 Q160 Q163 Q166)", "bulk nets", 100, V_TVS, ""),
        ("C150, C_BULK EEVFK2A331M", "bulk", 100, V_TVS, ""),
        ("MMBT5401 (Q154, Q164)", "bulk", 150, V_TVS, ""),
        ("MMBT5551 Q165; MMDT5551 Q168 / Q176 / **Q181**", "bulk / terminal", 160, V_TVS, "Q181 follower new"),
        ("BAS116 D181 / D182 / D_W, BAV70, BAV199", "gate / logic nets", 75, 13.6, "gate-clamped nodes (Z150 ≤ 12.6 V + V_F)"),
        ("Bulk / terminal resistors 0805 150 V (3 × 1 M OV, 1 M sag, 1 M Q164 base, 220 k R_ZB, 2.2 M)", "bulk / terminals", 150, V_TVS, ""),
        ("R_BL 4.53 k 2512", "bulk", 200, V_TVS, ""),
        ("LMR38020FDDAR VIN (behind the OV cutoff)", "buck VIN", 80, vin, "200 µs allocation"),
        ("Buck input ceramics 100 V", "buck VIN", 100, vin, ""),
    ]
    print("| Part | Node | Rating (V) | Worst (V) | Headroom | Note |\n|---|---|---|---|---|---|")
    hmin = 1e9
    for p, n, vr, vw, note in rows:
        if vr is None:
            print(f"| {p} | {n} | — | — | — | {note} |")
            continue
        h = vr - vw
        hmin = min(hmin, h)
        print(f"| {p} | {n} | {vr} | {vw:.1f} | **{h:+.1f}**{'' if h >= 20 else ' FAIL'} | {note} |")
    print(f"\n**Smallest headroom: {hmin:+.1f} V** (rule ≥ 20 V). U171 IN+ ≤ {V_TVS * R_OVB / (R_OVT + R_OVB):.2f} V; U173 "
          f"IN+ ≤ {V_TVS * R_SAGB / (R_SAGT + R_SAGB):.2f} V (both < the 5.5 V input limit at rail max + 0.3 only when "
          "the rail is up; with Z152 down the input current is ≤ 70 µA through ≥ 1 M, inside the ESD-diode rating "
          "[verify TLV3012B abs-max input current 10 mA]).\n")
    print("**Power-on.** Q162 can conduct only when Q163 (BP_DLYs, a Z152 logic output) pulls its gate through 1 M; with "
          "Z152 absent Q163 is off and G–S 2.2 M holds Q162 off. So the buck never sees VIN before U171 is powered. P-OV1 "
          "(bench): step the bulk through the threshold at 10 V/ms and measure VIN overshoot at −20 / 25 / 70 °C.\n")
    K["R11F-OV-RISE"] = f"{rmin:.2f}-{rmax:.2f}"
    K["R11F-OV-FALL"] = f"{fmin:.2f}-{fmax:.2f}"
    K["R11F-OV-VINMAX"] = f"{vin:.2f} ({80 - vin:+.1f}); datasheet-sum {vin_ds:.2f}"
    K["R11F-ENV-MIN"] = f"{hmin:+.1f}"
    K["R11F-TVS-VCL"] = f"{V_TVS:.2f}"


# ================================================================ SAG / CNT / TW
F_MIN, F_MAX = 59.4, 60.6


def sag_thr(rb=None):
    rb = R_SAGB if rb is None else rb
    tr = 0.001 + 25e-6 * 65
    k_lo = rb * (1 - tr) / (rb * (1 - tr) + R_SAGT * (1 + tr))
    k_hi = rb * (1 + tr) / (rb * (1 + tr) + R_SAGT * (1 - tr))
    x_lo = VREF[0] - TLV["VOS"]
    x_hi = VREF[1] + TLV["VOS"] + TLV["HYS"][1]
    return V_F_BAV70[0] + x_lo / k_hi, V_F_BAV70[1] + x_hi / k_lo


def sag_need():
    v_need = B.V_RA_FALL[1] + 2 * A.VD_MAX + 1.0
    vt = E.vt_loaded_min_175()
    return v_need, vt - 1.0 - V_F_BAV70[1], vt


def t_mc(rt=None, ct=None):
    rt = R_T if rt is None else rt
    ct = C_T if ct is None else ct
    vth_lo = VREF[0] - T31["VOS"] - T31["HYS"][1]
    vth_hi = VREF[1] + T31["VOS"] + T31["HYS"][1]
    vh_lo = VZ[0] - 0.15 - V_F_BAV199[1]
    vh_hi = VZ[1] - V_F_BAV199[0]
    rc_lo = rt * (1 - R_T_TOL) * ct * (1 - C_T_TOL)
    rc_hi = rt * (1 + R_T_TOL) * ct * (1 + C_T_TOL)
    lk = I_R_BAV199 / (vth_lo / (rt * (1 + R_T_TOL)))
    return rc_lo * math.log(vh_lo / vth_hi) * (1 - lk), rc_hi * math.log(vh_hi / vth_lo)


def t_w():
    vth_lo = VREF[0] - T31["VOS"] - T31["HYS"][1]
    vth_hi = VREF[1] + T31["VOS"] + T31["HYS"][1]
    vh_lo = VZ[0] - 0.15 - V_F_BAS116[1]
    vh_hi = VZ[1] - V_F_BAS116[0]
    rc_lo = R_W * (1 - R_W_TOL) * C_W * (1 - C_W_TOL)
    rc_hi = R_W * (1 + R_W_TOL) * C_W * (1 + C_W_TOL)
    # leakage (BAS116 I_R 80 nA billed) as a constant extra discharge current: exact for RC + I: v(t) = (v0 + IR) e^-t/RC - IR
    ir = I_R_BAS116 * R_W * (1 - R_W_TOL)
    tlo = rc_lo * math.log((vh_lo + ir) / (vth_hi + ir))
    return tlo, rc_hi * math.log(vh_hi / vth_lo)


def gap1():
    """Longest gap between pulses with exactly one missing crest at the abort-capable crest c* (rev 11e c_star)."""
    th_lo, th_hi = sag_thr()
    cs, p = E.c_star()
    w_c = 2 * math.acos(min(1.0, th_hi / max(cs, th_hi))) / (2 * math.pi * F_MAX)
    return 1 / F_MAX - w_c, cs


def sec_SAG():
    th_lo, th_hi = sag_thr()
    v_need, v_top, vt = sag_need()
    tlo, thi = t_mc()
    g1, cs = gap1()
    print("## SAG. Sag detector: no hold-clear from a loaded admitted crest (finding 2)\n")
    print("```\nD164 BAV70 (R / C terminals) → 1.00 M 0.1 % / "
          f"{R_SAGB / 1e3:g} k 0.1 % → U173 TLV3012B IN+ (IN− = REF): one pulse per crest above the threshold\n"
          f"U173 OUT → D163 BAV199 → C_T 22 nF C0G 5 % ‖ R_T {R_T / 1e3:g} k 0.1 % → U174 TLV7031 IN− (IN+ = REF): "
          "OUT = SAG (high while C_T < REF)\n```\n")
    print("| Quantity | Value | Requirement |\n|---|---|---|")
    print(f"| Sag threshold (terminal crest) | **{th_lo:.2f}–{th_hi:.2f} V** | min ≥ {v_need:.2f} V (V_RA max + 2 V_D max + "
          f"1 V: every abort-capable line is a sag) **{th_lo - v_need:+.2f} V**; max ≤ {v_top:.2f} V (lowest loaded "
          f"admitted crest {vt:.2f} − 1.0 V − D164 V_F max: **no hold-clear from a loaded admitted crest**) "
          f"**{v_top - th_hi:+.2f} V** |")
    print(f"| T_mc (last pulse → SAG) | **{tlo * 1e3:.2f}–{thi * 1e3:.2f} ms** | > 1 / (2 × {F_MIN}) = "
          f"{1e3 / (2 * F_MIN):.2f} ms: **{(tlo - 1 / (2 * F_MIN)) * 1e3:+.2f} ms**; < one-missing-crest gap at c* "
          f"({cs:.2f} V, {F_MAX} Hz) {g1 * 1e3:.2f} ms: **{(g1 - thi) * 1e3:+.2f} ms** |")
    print(f"| BAV199 leakage | ≤ 80 nA billed (150 °C max) vs ≥ {VREF[0] / (R_T * 1.003) * 1e6:.2f} µA in R_T | in T_mc min |\n")
    print("Stocked-value search (R_SAGB 0.1 %):\n\n| R_SAGB | Threshold | vs min | vs max |\n|---|---|---|---|")
    for rb in (64.9e3, 65.7e3, 66.5e3, 67.3e3, 68.1e3):
        a, b = sag_thr(rb)
        print(f"| {'**' if rb == R_SAGB else ''}{rb / 1e3:g} k{'**' if rb == R_SAGB else ''} | {a:.2f}–{b:.2f} | "
              f"{a - v_need:+.2f} | {v_top - b:+.2f} |")
    ok = th_lo >= v_need and th_hi <= v_top and tlo > 1 / (2 * F_MIN) and thi < g1
    print(f"\nTiming and window {'meet every requirement' if ok else '**FAIL**'}.\n")
    K["R11F-SAG-TH"] = f"{th_lo:.2f}-{th_hi:.2f} (need >= {v_need:.2f}, <= {v_top:.2f})"
    K["R11F-TMC"] = f"{tlo * 1e3:.2f}-{thi * 1e3:.2f}"
    K["R11F-SAG-OK"] = "pass" if ok else "FAIL"


def sec_CNT():
    print("## CNT. Count logic (finding 2)\n")
    print("```\nU170 / U172 SN74LVC1G74: CLK = PERM, D_A = 1, D_B = Q_A, CLR̅ = CNT_CLR̅; Q̅_B → U161b PRE̅ (BPF on the 2nd "
          "counted PERM↑)\nU178 SN74LVC1G02: CNT_CLR̅ = NOR(CONF, SAG)      (push-pull; Q167 and the 330 k pull-up removed)\n"
          "U177 SN74LVC1G32: U175 MR = PERM̅ OR SAG        (CONF restarts on any missing crest)\nU175 74HC4060: CLK = U173 "
          "pulse (120 Hz), Q14 = CONF (8192 consecutive admitted crests while PERM)\nZ152 POR: C_T = 0 → SAG high → count "
          "cleared and CONF reset at power-up\nU169 SN74LVC1G27 (was LVC1G08): PRE_OK = NOR(PERM, BPF, SAG)   (U161a Q, "
          "U161b Q with a 100 k pull-up: open = dark; U174 SAG)\n" + (
              "U180 SN74LVC1G08: Q160 gate = PRE_OK AND W_ok   (precharge only while PERM low, BPF clear, no sag and the "
              "hold-off over)\n" if TW_ON else
              "Q160 gate = PRE_OK (U169) directly: precharge only while PERM low, BPF clear and no sag (T_W hold-off U179 / "
              "U180 dropped, lead ruling 7752879917)\n") + "```\n")
    vsag_hi = sag_thr()[1]
    print("**SAG gates the precharge (new in rev 11f).** A stuck-asserted SAG net blocks the precharge, so it is fail-dark "
          "by structure, not a counted case. At power-up the precharge waits for the first crest above the sag threshold "
          "(≤ one half-cycle, 8.4 ms at 59.4 Hz, after Z152 is valid; the 17.5 VAC unloaded crest is 24.7 V). A healthy "
          f"precharge is never paused in range: the lowest precharge-loaded crest {crest_min_pre()[0]:.2f} V (section Z) − D164 "
          f"V_F {V_F_BAV70[1]} V = {crest_min_pre()[0] - V_F_BAV70[1]:.2f} V vs the sag threshold max {vsag_hi:.2f} V: "
          f"**{crest_min_pre()[0] - V_F_BAV70[1] - vsag_hi:+.2f} V**.\n")
    K["R11F-SAG-PRE-MARGIN"] = f"{crest_min_pre()[0] - V_F_BAV70[1] - vsag_hi:+.2f}"
    tc = E.N_CONF / (2 * F_MAX)
    td, rp, (_, vr_w, v0, v1) = E.t_decay_sd()
    print(f"T_conf ≥ **{tc:.1f} s** (8192 crests at 2 × 60.6 Hz); unfed-bulk decay to SD ≤ **{td:.1f} s** (U156 dividers only; the "
          "rev 11f gate / OV / sink loads are not credited): SD fires before CONF can clear a count.\n")
    print("| Single fault | Outcome | Bound / evidence |\n|---|---|---|")
    rows = [
        ("U170 / U172 Q stuck high, CNT_CLR̅ stuck high", "BPF at the next PERM↑ (nuisance-dark)", "dark; P-ATT"),
        ("U170 / U172 inert, CNT_CLR̅ stuck low (U178 out low)", "count never reaches 2; healthy bypass: the attempt closes (normal); in range the SD path latches a failed closure", "single fault: State D / S3; with a failed bypass (double): section ATT (information)"),
        ("U175 stuck (no CONF)", "count cleared only by sags: nuisance-dark after a later no-sag restart", "dark; P-ATT2"),
        ("U175 Q14 stuck high (CONF stuck on)", "count held clear", "single fault: State D / S3 (healthy bypass); double: section ATT"),
        ("**SAG net stuck asserted** (U174 out high, C_T short, U173 out low / stuck high, sag divider top open, D164 open)",
         "U169 NOR input high: **Q160 never on, no precharge** (structural; independent of the counter and the bypass)",
         f"**fail-dark; VA ≤ 33 VAC × I_UP {I_UP_F * 1e3:.2f} mA = {33.0 * I_UP_F:.3f} VA** (coarse bound)"),
        ("U177 / U178 SAG input stuck high (pin fault after the net)", "count held clear, CONF reset; precharge gating "
         "intact. Healthy bypass: the attempt closes → normal operation", "alone: State D / S3 envelope; with a failed-open "
         "bypass (double fault): section ATT (information)"),
        ("U169 SAG input open / stuck low", "precharge no longer paused by a sag; the counter still sees SAG", "count intact: "
         "N = 2 bounds (rev 11e) unchanged"),
        ("U169 BPF input open", "100 k pull-up to Z152 → BPF read high → Q160 off", "dark (fail-dark)"),
        ("SAG stuck released (U174 out low, R_T open)", "sags no longer clear the count (outage-return sequences can latch)",
         "dark; P-ATT2"),
        ("**D158 short** (forced immediate enable)", "enable at closure (T_DLY = 0)", "F2 row d158 (own run)"),
        ("**U167 output stuck (BP_DLYs = 1)**", "Q162 still forced off in PRE by PC_EN̅ through Q165; BPF may nuisance-latch "
         "through BPF_CLK = SD_HI", "F2 row u167 (own run)"),
    ]
    if TW_ON:
        rows += [("U179 out stuck high (W_ok always)", "no hold-off: count + SD paths unchanged", "single fault: no effect"),
                 ("U179 out stuck low / U180 out low", "Q160 never on: no precharge", "dark (fail-dark)")]
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")
    print()
    K["R11F-TCONF"] = f"{tc:.1f}"
    K["R11F-DECAY"] = f"{td:.1f}"


def att_seg(vrms, v0, cm, T=0.2, nstep=200, dv=0.05, rext=0.0, ph=0.0):
    """One precharge segment (Q158 on or the line absent, any interleaving: precharge / idle chosen per step by the
    adversary; no drain, Fix A) from any start bulk >= v0. Value iteration; returns max int i^2 dt over T."""
    import numpy as np
    rmin = RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL) + rext
    C = RW.C0 * cm
    vmax = SQ2 * vrms - 2 * A.VD_MIN + 0.5
    vg = np.arange(0.0, vmax + dv, dv)
    iaux = np.array([i_bulk_max(x) for x in vg])
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * nstep)
    n = int(round(T * RW.F * nstep))
    Vf = np.zeros_like(vg)
    for k in reversed(range(n)):
        vs = SQ2 * vrms * abs(math.sin(w * k * dt + ph))
        ip = np.maximum(0.0, vs - 2 * A.VD_MIN - vg) / rmin
        r1 = ip * ip * dt + np.interp(vg + (ip - iaux) * dt / C, vg, Vf)
        r0 = np.interp(np.maximum(vg - iaux * dt / C, 0.0), vg, Vf)
        Vf = np.maximum(r1, r0)
    return float(Vf[vg >= v0].max())


def att_seg_va(vrms, v0, cm, rext=0.0, nph=8):
    best = max(att_seg(vrms, v0, cm, rext=rext, ph=k * math.pi / nph) for k in range(nph))
    return vrms * (math.sqrt(best / 0.2) + I_UP_F)


def sec_TW():
    tlo, thi = t_w()
    vra = B.V_RA_FALL[0]
    v_r = vra - 0.0
    droop = i_bulk_max(vra) * thi / A.C_MIN
    v_restart = max(0.0, E.B.V_RA_FALL[0] - 0.5 - droop)
    print("## TW. Re-attempt hold-off T_W: one precharge segment per 200 ms window (finding 2)\n")
    print("```\nPERM → D_W BAS116 → C_W 100 nF C0G 5 % ‖ R_W 3.3 M 1 % → U179 TLV7031 IN− (IN+ = REF): OUT = W_ok\nU180 "
          "SN74LVC1G08: Q160 gate = PRE_OK (U169) AND W_ok\nPower-up: C_W = 0 → W_ok = 1 (first light unchanged)\n```\n")
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| T_W (PERM↓ → W_ok) | **{tlo:.3f}–{thi:.3f} s** | C_W charged to rail − V_F in µs while PERM is high (≥ ms); "
          f"discharge R_W with BAS116 I_R 80 nA billed; TLV7031 V_OS / V_HYS; REF |")
    print(f"| Requirement | T_W min > 0.200 s: **{(tlo - 0.2) * 1e3:+.0f} ms** | every 200 ms window holds at most ONE "
          "precharge segment (a segment ends at PERM↑; the next cannot start for T_W) |")
    print(f"| Restart bulk | ≥ V_RA fall min {vra:.2f} − 0.5 (t_assert droop, rev 11e RA) − aux × T_W max / C min "
          f"({droop:.2f} V) = **{v_restart:.2f} V** | buck off after PERM↓ (EN held); aux at the precharge-state maximum |")
    print(f"| UX / #9 note | a re-attempt after a brownout / sag waits ≤ {thi:.2f} s more | first light at power-up unchanged "
          "(C_W = 0) |\n")
    print("**Bounds (control-free DP: the adversary interleaves precharge and line-absent steps at will; no drain, Fix A).**\n")
    print("| Case | Line | Start bulk | C | Window VA | Limit (target) | Margin |\n|---|---|---|---|---|---|---|")
    res = {}
    dbl = ("Double: count defeated (U178 out low, CONF stuck high, U177 / U178 SAG pin stuck) AND bypass failed open, "
           "SD race not credited (≤ 20 VAC, rev 11d / 11e SD-race band)")
    tri = ("Triple: the double fault AND the SD path missed in range (the SD path latches BPF on the first failed "
           "in-range attempt, independent of the counter)")
    for nm, vr, v0, lim, tgt in ((dbl, 20.0, v_restart, 5.1, 4.80), ("", 17.5, v_restart, 5.1, 4.80),
                                 (tri, 33.0, v_restart, 5.1, 4.80), ("", 26.4, v_restart, 5.1, 4.80),
                                 ("", 24.0, v_restart, 5.1, 4.80),
                                 ("Mixed sag / return (event): one segment from 0 V", 33.0, 0.0, 17.0, 16.5)):
        for cm in (0.8, 1.2):
            va = att_seg_va(vr, v0, cm)
            res[(nm or ("D" if vr <= 20.0 else "T"), vr, cm)] = va
            print(f"| {nm} | {vr} VAC | {v0:.2f} V | ×{cm} | **{va:.3f}** | {lim} ({tgt}) | {(tgt - va) * 1e3:+.0f} mVA |")
            sys.stdout.flush()
    pe = max(v for (nm, vr, cm), v in res.items() if vr <= 20.0)
    pt = max(v for (nm, vr, cm), v in res.items() if not nm.startswith("Mixed") and vr > 20.0)
    ev = max(v for (nm, vr, cm), v in res.items() if nm.startswith("Mixed"))
    print(f"\n**Count-defeat double faults (counter defeated AND bypass failed open; the SD path latches BPF in range, so "
          f"repeated attempts are possible only in the ≤ 20 VAC SD-race band): ≤ {pe:.3f} VA in any 200 ms window from 1 s** vs "
          f"4.80 ({(4.80 - pe) * 1e3:+.0f} mVA). **Triple fault (also the SD path missed in range): ≤ {pt:.3f} VA** at 33 VAC, "
          f"C ×1.2 vs 5.1 ({(5.1 - pt) * 1e3:+.0f} mVA; reported, not a design case: three independent faults). **Mixed sag / return windows: ≤ {ev:.3f} VA** "
          f"(one segment from 0 V) vs 16.5. A 1 s window holds ≤ ⌈1 / T_W min⌉ = {math.ceil(1 / tlo)} segments; each 200 ms "
          "sub-window is bounded above. The rev 11e control-free att DP (unlimited segments) stays as the quadruple-fault "
          "report (T_W also fails). A stuck-asserted SAG net is fail-dark (section CNT) and "
          "needs no T_W credit; every SINGLE fault that leaves the counter defeated also leaves the bypass healthy, so the attempt "
          "closes and the State D / S3 envelope applies.\n")
    K["R11F-TW"] = f"{tlo:.3f}-{thi:.3f}"
    K["R11F-TW-PERSIST"] = f"{pe:.3f} (double, <= 20 VAC); triple {pt:.3f}"
    K["R11F-TW-EVENT"] = f"{ev:.3f}"
    K["R11F-VRESTART"] = f"{v_restart:.2f}"


def att_dp_v0(vrms, cm, T, ph, v0=0.0, nstep=200, dv=0.05, rext=0.0):
    """E.att_dp (precharge / drain / idle at every step: UNLIMITED segments, any sag / return shape, no T_W) with the
    window start restricted to bulk >= v0. v0 = 0 is E.att_dp exactly."""
    import numpy as np
    rmin = RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL) + rext
    C = RW.C0 * cm
    rb, pos = B.p_half_energy()
    pmax = rb + (rb / B.V_RA_FALL[0]) ** 2 * Dd.R_Q162_D
    vmax = SQ2 * vrms - 2 * A.VD_MIN + 0.5
    vg = np.arange(0.0, vmax + dv, dv)
    iaux = np.array([i_bulk_max(x) for x in vg])
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * nstep)
    n = int(round(T * RW.F * nstep))
    Vf = np.zeros_like(vg)
    idr = np.where(vg >= B.V_RA_FALL[0], (pmax / RW.ETA) / np.maximum(vg, 1.0), 0.0)
    for k in reversed(range(n)):
        vs = SQ2 * vrms * abs(math.sin(w * k * dt + ph))
        ip = np.maximum(0.0, vs - 2 * A.VD_MIN - vg) / rmin
        r1 = ip * ip * dt + np.interp(vg + (ip - iaux) * dt / C, vg, Vf)
        r0 = np.interp(np.maximum(vg - iaux * dt / C, 0.0), vg, Vf)
        r2 = np.where(idr > 0, np.interp(np.maximum(vg - (idr + iaux) * dt / C, 0.0), vg, Vf), -1.0)
        Vf = np.maximum(np.maximum(r1, r0), r2)
    return float(Vf[vg >= v0 - 1e-9].max())


def att_va_v0(vrms, cm, T, v0=0.0, rext=0.0, nph=8):
    best = max(att_dp_v0(vrms, cm, T, k * math.pi / nph, v0=v0, rext=rext) for k in range(nph))
    isag = irms_line_f(vrms, f=lambda a: abs(a) / ((R_SAGT + R_SAGB) * 0.99))
    return vrms * (math.sqrt(best / T) + I_UP_F + isag)


def sec_ATT():
    """T_W dropped (lead ruling 7752879917 item 1): every bound that cited T_W re-derived without it."""
    v_r = max(0.0, B.V_RA_FALL[0] - 0.5)
    print("## ATT. T_W dropped: repeated-attempt bounds without the hold-off, and the T_W dependence check (ruling item 1)\n")
    print("Lead ruling #8 7752879917 item 1 drops the T_W hold-off (U179, U180, D_W, C_W, R_W and two decaps: −7 parts) "
          "because it only limited a double fault. Q160 is now driven by PRE_OK = NOR(PERM, BPF, SAG) (U169) directly. "
          "First light is unchanged: T_W was transparent at power-up (C_W = 0). Every bound below is **control-free and "
          "has no segment limit**: at every step the adversary chooses precharge (Q158 on through the R_PC minimum path), "
          f"drain (buck on at P_max, only while bulk ≥ V_RA fall min {B.V_RA_FALL[0]:.2f} V) or idle (aux only), so any "
          "number of sag / return cycles, attempts and aborts, at any onset phase, is inside it. Source resistance 0 Ω (the "
          "reviewer's sensitivity), R_PC at minimum, aux at datasheet maximum, 8 window phases, line VA = V_rms × (√(∫i² / T) "
          "+ I_UP + sag divider). **Calculation.**\n")
    print("| Case | Class | Line | Start bulk | C | Window | Bound (VA) | Limit (target) | Margin |\n"
          "|---|---|---|---|---|---|---|---|---|")
    res = {}
    cases = [("Mixed sag / return, **bypass failed open** (single fault + admitted line disturbance)", "event", 33.0,
              0.0, (0.2, 1.0), 17.0, 16.5),
             ("same", "event", 24.0, 0.0, (0.2,), 17.0, 16.5),
             ("Mixed sag / return from 1 s, bypass failed open, bulk ≥ restart level (information: the reviewer's 4.80 "
              "question; with T_W the single-segment value was 5.139)", "info", 33.0, v_r, (0.2,), 5.1, 4.80),
             ("Double: counter defeated AND bypass failed open, ≤ 20 VAC SD-race band (information; not a design case)",
              "info", 20.0, v_r, (0.2,), 5.1, 4.80),
             ("same", "info", 17.5, v_r, (0.2,), 5.1, 4.80)]
    for nm, cl, vr, v0, Ts, lim, tgt in cases:
        for cm in (0.8, 1.2):
            for T in Ts:
                va = att_va_v0(vr, cm, T, v0=v0)
                res[(nm[:12], cl, vr, cm, T)] = va
                print(f"| {nm} | {cl} | {vr} VAC | {v0:.2f} V | ×{cm} | {T * 1e3:.0f} ms | **{va:.3f}** | {lim} ({tgt}) | "
                      f"{(tgt - va) * 1e3:+.0f} mVA |")
                sys.stdout.flush()
    ev = max(v for k, v in res.items() if k[1] == "event")
    p1 = max(v for k, v in res.items() if k[0].startswith("Mixed sag / return from") or (k[1] == "info" and k[2] == 33.0))
    dbl = max(v for k, v in res.items() if k[1] == "info" and k[2] <= 20.0)
    print(f"\n**Mixed sag / return windows with a failed-open bypass (single fault), no T_W: ≤ {ev:.3f} VA** in any 200 ms "
          f"or 1 s window vs 16.5 (**{(16.5 - ev):+.2f} VA**). With T_W the same class was 6.863 VA (one segment): the drop "
          "costs bound, not a pass. A healthy-bypass sag / return sequence is the F2 `reopen` row (any number of "
          "re-precharges and closures, job F2): it never used T_W.\n")
    print(f"**From 1 s with the bulk at the restart level (information): ≤ {p1:.3f} VA** at 33 VAC. This does not meet 4.80, "
          "and **it did not with T_W either** (single segment 5.139 VA). The class stays an AC-return event, as in rev 11e "
          "and the rev 11f draft: each return is a line disturbance; once the line is steady and in range the SD path latches "
          "the first failed closure. Open for the reviewer as before; T_W does not change the answer.\n")
    print(f"**Double fault (information only, ruling item 3 classes double / triple faults as not design cases): ≤ "
          f"{dbl:.3f} VA** at ≤ 20 VAC (was 1.504 with T_W).\n")
    print("### T_W dependence (FMEA): nothing single-fault depends on T_W\n")
    print("| Row that cited T_W in the rev 11f draft | Single fault? | T_W-free evidence | Result without T_W |\n"
          "|---|---|---|---|")
    deps = [
        ("U170 / U172 inert, CNT_CLR̅ stuck low (counter defeated)", "yes", "bypass healthy → the attempt closes; State D "
         "jobs 10–16 / S3; in range a failed closure latches through SD", "pass (no T_W credit used)"),
        ("U175 Q14 stuck high (CONF stuck on)", "yes", "as above", "pass"),
        ("U177 / U178 SAG pin stuck high", "yes", "as above; precharge gate intact", "pass"),
        ("SAG net stuck asserted", "yes", "U169 NOR blocks Q160: fail-dark, ≤ "
         f"{33.0 * I_UP_F:.3f} VA (section CNT)", "pass (structural)"),
        ("SAG stuck released / U175 stuck (no CONF)", "yes", "nuisance-dark; P-ATT2", "unchanged"),
        ("Bypass failed open + admitted mixed sag / return windows", "yes (one fault)",
         f"this section, unlimited segments: ≤ {ev:.3f} VA", f"pass vs 16.5 ({(16.5 - ev):+.2f} VA)"),
        ("Healthy bypass + mixed sag / return windows", "no fault", "F2 `reopen` row (job F2)", "pass (never used T_W)"),
        ("First second, worst corner + worst single fault", "yes", "F2 rows (job F2); T_W transparent at power-up",
         "unchanged"),
        ("First light", "—", "C_W = 0 at power-up: T_W never delayed first light", "unchanged (1.97 / 2.81 s)"),
        ("Counter defeated AND bypass failed open (≤ 20 VAC)", "**no: double**", f"this section ≤ {dbl:.3f} VA",
         "information only (ruling items 1, 3)"),
        ("Triple (also the SD path missed at 33 VAC)", "no: triple", f"this section ≤ {p1:.3f} VA",
         "information only (ruling item 3)"),
    ]
    for d in deps:
        print(f"| {' | '.join(d)} |")
    print("\n**Result: no single-fault row depends on T_W; T_W is dropped.**\n")
    K["R11F-ATT-MIXED"] = f"{ev:.3f}"
    K["R11F-ATT-FROM1S"] = f"{p1:.3f}"
    K["R11F-ATT-DOUBLE"] = f"{dbl:.3f}"
    K["R11F-TW-DEP"] = "none (dropped)"


# ================================================================ H2 / HS
R_BL = E.R_BL
V_PF9 = 12.97                                               # #9 worst PF threshold (handoff)


def sec_H2():
    rbl = R_BL * 1.01
    t1 = rbl * A.C_MAX * math.log(VB33 / V_PF9)
    rp = 1 / (2 / (R_RA * 1.001) + 1 / ((R_OVT + R_OVB) * 1.001))
    t2 = rp * A.C_MAX * math.log(VB33 / V_PF9)
    print("## H2. Bleeder timing with #9's worst PF threshold, buck pin map (finding 5)\n")
    print("| Quantity | Value | Requirement |\n|---|---|---|")
    print(f"| BPF → bulk {VB33:.2f} → {V_PF9} V (#9 worst PF threshold), R_BL 4.53 k +1 %, C max {A.C_MAX * 1e6:.0f} µF | "
          f"**{t1:.3f} s** | ≤ 3 s incl. #9 takeover: #9 allowance **{3 - t1:.3f} s** |")
    print(f"| Q166 open (no bleed): dividers only (U156 ×2 ‖ OV divider = {rp / 1e3:.0f} k) | **{t2:.0f} s** | VA-safe (no "
          "line draw beyond I_UP); dark until the store takes over: reported to UX / #9 |")
    print(f"| Q166 short (bleeder always on) | {VB33 ** 2 / (R_BL * 0.99):.3f} W in R_BL (1 W part) | State D VA with R_BL: "
          "section HS (CI job) |\n")
    print("**LMR38020FDDAR pin map (SNVSC40, Table 6-1, DDA HSOIC-8):** 1 GND, 2 EN, 3 VIN, 4 RT/SYNC, 5 FB, 6 PG, 7 BOOT, "
          "8 SW, exposed pad GND. There is no VCC pin. (The rev 11e text listed a different order: withdrawn.) FPWM: "
          "the 'F' variants are FPWM (Table 4-1); the FDDAR has no spread spectrum. The LMR38020SDDAR alternate is "
          "removed. Production target stays FSDDAR (0 stock: sourcing hold).\n")
    K["R11F-H2-T"] = f"{t1:.3f} s (#9 allowance {3 - t1:.3f} s)"
    K["R11F-H2-OPEN"] = f"{t2:.0f} s"


def sec_HS():
    print("## HS. Q166 short (bleeder always on): State D VA (single fault, fault envelope)\n")
    I_BULK_USE[0] = lambda v: i_bulk_D(v) + v / (R_BL * 0.99)
    VS.init()
    wmin = min(R10.R9.win_window()[0], R10.win_after_off(0.010)[0])
    worst = (0, None)
    for vr, rx in ((33.0, 0.5), (24.0, 0.5), (17.5, RW.R_EXT_LOW)):
        for cm in (0.8, 1.2):
            a = (vr, rx, cm, 0.95, 0.005, 0.198, -0.001, wmin, -R10.CEIL, True, None, R10.GAP_RETRY, 0.003)
            r = R10._d_r10(a)[-1]
            print(f"- {vr} VAC, C ×{cm}: {r:.4f} VA")
            sys.stdout.flush()
            if r > worst[0]:
                worst = (r, (vr, cm))
    I_BULK_USE[0] = i_bulk_D
    print(f"\n**Worst {worst[0]:.4f} VA** ({worst[1][0]} VAC, C ×{worst[1][1]}) vs 5.1 (−300 mVA target 4.80): "
          f"**{(4.80 - worst[0]) * 1e3:+.0f} mVA**. Proxy State D point (row p worst parameters); calculation.\n")
    K["R11F-HS"] = f"{worst[0]:.4f}"


# ================================================================ C. cost / part count
ADDED_F = [("U181", "REF3312AIDBZR", "shared 1.25 V reference"), ("C (U181 in / out)", "100 nF ×2", "REF decoupling (2)"),
           ("U177", "SN74LVC1G32DBVR", "MR = PERM̅ OR SAG"), ("U178", "SN74LVC1G02DCKR", "CNT_CLR̅ = NOR(CONF, SAG)"),
           ("U179", "TLV7031DBVR", "T_W comparator"), ("U180", "SN74LVC1G08DBVR", "Q160 gate AND W_ok"),
           ("decaps U177 / U178 / U179 / U180", "100 nF ×4", "one per IC (4)"),
           ("D_W, C_W, R_W", "BAS116 + 100 nF C0G + 3.3 M", "T_W timer (3)"),
           ("U182 + R1 / R2", "ATL431LIBQDBZR + 88.7 k + 100 k", "Z152 shunt (3)"),
           ("C_R", "10 µF 16 V X7R 0805", "Z152 reservoir"),
           ("Q181 + D181 / D182", "MMDT5551 + BAS116 ×2", "Q150 turn-off followers (3)"),
           ("R_OVT", "3 × 1.00 M 0.1 % (was one 3.32 M)", "OV divider (+2)")]
REMOVED_F = [("Q167", "BSS123 CONF open drain"), ("CNT_CLR̅ 330 k", "pull-up"), ("Z152 BZX84C4V7LT1G", "replaced by U182")]
if not TW_ON:                                               # T_W dropped (ruling 7752879917): -7 parts
    ADDED_F = [a for a in ADDED_F if a[0] not in ("U179", "U180", "D_W, C_W, R_W")]
    ADDED_F = [("decaps U177 / U178", "100 nF ×2", "one per IC (2)") if a[0].startswith("decaps") else a for a in ADDED_F]


def part_count_f():
    add = 0
    for _, _, f in ADDED_F:
        m = f.split("(")[-1].rstrip(")") if "(" in f else "1"
        add += int(m.replace("+", "")) if m.replace("+", "").isdigit() else 1
    return add, len(REMOVED_F)


def rev11f_bom():
    rows, add, j = E.rev11e_bom()
    out = []
    for r in rows:
        ln = r[0]
        if ln == "R11B-4":                                  # BZX84C4V7 Z152 zener -> ATL431 (R11F-5)
            continue
        if ln == "R11B-1":                                  # BSS123: - Q167
            r = list(r)
            r[1] = ",".join(x for x in r[1].split(",") if x != "Q167")
            r[11] = r[11] - 3
            r = tuple(r)
        if ln == "R11D-3":                                  # D5 SMBJ48CA -> SM15T56CAY (R11F-6)
            continue
        if ln == "R11E-2":                                  # U174 TLV3011B -> TLV7031 (R11F-7)
            continue
        if ln == "R11E-7":
            r = list(r)
            r[1] = r[1] + ",Q181"
            r[11] = r[11] + 6
            r = tuple(r)
        out.append(r)
    _r = E._r
    out += [
        _r("R11F-1", "U181", "REF3312AIDBZR", "TI", "1.25 V reference (LCSC C183104 12,842)", "SOT-23-3", 1.187, 1.0, "jlc", 3),
        _r("R11F-2", "U177", "SN74LVC1G32DBVR", "TI", "OR gate (LCSC C10096 123,011)", "SOT-23-5", 0.063, 0.05, "jlc", 5),
        _r("R11F-3", "U178", "SN74LVC1G02DCKR", "TI", "NOR gate (LCSC C113520 16,482; TI maker; was a UMW row under the TI "
           "DBV MPN, not acceptable)", "SC-70-5", 0.0653, 0.06, "jlc", 5),
    ] + ([_r("R11F-4", "U180", "SN74LVC1G08DBVR", "TI", "AND gate (LCSC C7666 194,654)", "SOT-23-5", 0.049, 0.04, "jlc", 5)] if TW_ON else []) + [
        _r("R11F-5", "U182", "ATL431LIBQDBZR", "TI", "Z152 shunt 2.5 V ref, I_min 80 uA (LCSC C701720 4,646)", "SOT-23-3",
           0.15, 0.12, "jlc", 3),
        _r("R11F-6", "D5", "SM15T56CAY", "STMicroelectronics", "terminal TVS 1500 W, V_RM 48 V (LCSC C1976813 1,092)", "SMC",
           0.5348, 0.45, "jlc", 2),
        _r("R11F-7", "U174,U179" if TW_ON else "U174", "TLV7031DBVR", "TI", "SAG / T_W comparators 0.9 uA push-pull (LCSC C2869832 81,427)" if TW_ON else "SAG timer comparator 0.9 uA push-pull (LCSC C2869832 81,427)",
           "SOT-23-5", 0.39, 0.32, "jlc", 10 if TW_ON else 5),
        _r("R11F-8", "D181,D182,D_W" if TW_ON else "D181,D182", "BAS116", "Nexperia", "low-leakage diodes (LCSC C48502)",
           "SOT-23", 0.03, 0.02, "est", 9 if TW_ON else 6),
        (_r("R11F-9", "MISC39", "rev 11f passives", "various", "REF caps 2, decaps 4, C_W 100 nF C0G + R_W 3.3 M, ATL431 "
            "88.7 k / 100 k, C_R 10 uF, OV 3 x 1 M 0.1 % (- 3.32 M), - CNT_CLR 330 k; value-only changes not counted",
            "0603/0805/1206", 0.10, 0.07, "est", 26) if TW_ON else
         _r("R11F-9", "MISC39", "rev 11f passives", "various", "REF caps 2, decaps 2 (U177 / U178), ATL431 88.7 k / 100 k, "
            "C_R 10 uF, OV 3 x 1 M 0.1 % (- 3.32 M), - CNT_CLR 330 k; T_W C_W / R_W dropped; value-only changes not counted",
            "0603/0805/1206", 0.067, 0.047, "est", 18)),
    ]
    add = dict(add)
    if add.get("SN74LVC1G08DBVR", 0) > 0:                  # U169 LVC1G08 -> LVC1G27 (R11F-10)
        add["SN74LVC1G08DBVR"] -= 1
    # U169: TI primary (lead ruling 7752879917 item 5); Nexperia 74LVC1G27GW,125 is an UNADMITTED alternate until its pin
    # map is verified from its own datasheet. TI SCES488F DCK pinout: A 1, GND 2, B 3, Y 4, VCC 5, C 6.
    out.append(_r("R11F-10", "U169", "SN74LVC1G27DCKR", "TI", "3-input NOR PRE_OK = NOR(PERM, BPF, SAG) (LCSC C2871289 326, "
                  "THIN: sourcing_risk; unadmitted alternate on the same SC-70-6 land: Nexperia 74LVC1G27GW,125 C548320 "
                  "2,572, pin map unverified)", "SC-70-6", 0.1465, 0.13, "jlc", 1))
    return out, add, j


REPLACE_F = {"SMBJ48CA": ("STMicroelectronics", "SM15T56CAY", 0.5348, 0.45, "jlc")}    # D6 (pinned line 7)


def sec_C():
    print("## C. Cost and part count (pinned base BOM)\n")
    h = hashlib.sha256(open(E.PIN, "rb").read()).hexdigest()
    print(f"Base: `hardware/bom/pinned/bom-v0@349b910.csv` (sha256 `{h[:16]}…`).\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, Q = E.cost_delta_pin(nr, aq, aj)
    r1c, a1c, j1c_, _ = Cc.rev11c_bom()
    d1c, _, n1c, j1c, _ = E.cost_delta_pin(r1c, a1c, j1c_)
    r1d, a1d, j1d_ = Dd.rev11d_bom()
    d1d, _, n1d, j1d, _ = E.cost_delta_pin(r1d, a1d, j1d_)
    r1e, a1e, j1e_ = E.rev11e_bom()
    d1e, _, n1e, j1e, _ = E.cost_delta_pin(r1e, a1e, j1e_, replace=E.REPLACE_E)
    r1f, a1f, j1f_ = rev11f_bom()
    d1f, _, n1f, j1f, _ = E.cost_delta_pin(r1f, a1f, j1f_, replace=REPLACE_F)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints |\n|---|" + "---|" * (len(Q) + 2))
    for nm, d, n, j in (("rev 8", d8, n8, j8), ("rev 11c", d1c, n1c, j1c), ("rev 11d", d1d, n1d, j1d),
                        ("rev 11e", d1e, n1e, j1e), ("**rev 11f**", d1f, n1f, j1f)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} |")
    print("\n| Rev 11f vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    for nm, d in (("rev 8", d8), ("rev 11c", d1c), ("rev 11d", d1d), ("rev 11e", d1e)):
        print(f"| {nm} | " + " | ".join(f"{d1f[q] - d[q]:+.2f}" for q in Q) + " |")
    add, rem = part_count_f()
    print(f"\n**Part count vs rev 11e: +{add} added, −{rem} removed, net +{add - rem}**" +
          (" (rev 11e was +22 vs rev 11d; the lead asked for a report above ≈ 10)" if TW_ON else
           " (T_W dropped: U179, U180, D_W, C_W, R_W and two decaps, −7 vs the rev 11f draft's +20; lead ruling 7752879917 "
           "item 2 accepts +13)") + ". The rev 11e STPS3150U bridge change is reverted (MBRS2H100, pinned).\n")
    print("| Added | MPN / value | Function |\n|---|---|---|")
    for a in ADDED_F:
        print(f"| {a[0]} | {a[1]} | {a[2]} |")
    print("\n| Removed | Note |\n|---|---|")
    for a in REMOVED_F:
        print(f"| {a[0]} | {a[1]} |")
    print("\nValue-only changes: D5 / D6 SMBJ48CA → SM15T56CAY (SMB → SMC footprint), C_IN 0.22 µF 250 V → 100 nF 100 V, "
          f"R_E 27 k → {R_E_F / 1e3:g} k, Q150 G–S 100 k → R_X {R_X / 1e6:g} M, Q162 gate 470 k / 1 M → 1 M / 2.2 M, Q165 inputs 47 k → "
          f"{R_IN165 / 1e3:g} k, Q164 base 100 k → {R_B164 / 1e6:g} M, U169 SN74LVC1G08 → SN74LVC1G27 (3-input NOR; its BPF̅ 100 k "
          f"pull-down becomes a BPF 100 k pull-up), Z152 pull-ups 330 k → 1 M, R_ZS 820 → {R_ZS:g} Ω, OV R_OVB / R_H, sag R_SAGB, C_T 47 → 22 nF, R_T "
          f"200 k → {R_T / 1e3:g} k, U174 TLV3011B → TLV7031.\n")
    K["R11F-COST"] = " / ".join(f"{d1f[q]:+.2f}" for q in Q)
    for nm, d in (("R11E", d1e), ("R11D", d1d), ("R11C", d1c), ("R8", d8)):
        K[f"R11F-COST-VS-{nm}"] = " / ".join(f"{d1f[q] - d[q]:+.2f}" for q in Q)
    K["R11F-UNIQUE"] = f"{n1f} (11e {n1e}, 11d {n1d}, 11c {n1c}, rev 8 {n8})"
    K["R11F-PARTS-VS-11E"] = f"+{add} -{rem} = +{add - rem}"
    print("### #10 `sourcing_risk` additions (rev 11f; LCSC / JLC search 2026-12-15 15:17:59–15:18:10 PST, "
          "`hardware/bom/evidence/jlc-r11f-3.search.txt`; earlier rows 13:48–13:57 PST)\n")
    print("| Ref | Part (LCSC, stock) | Alternate | Note |\n|---|---|---|---|")
    for r in SOURCING_RISK_F:
        print(f"| {' | '.join(r)} |")
    print()


SOURCING_RISK_F = [
    ("U1", "TI LMR38020FDDAR (C5149193, **2**; was 7 at 13:48)", "**none found** with FPWM: LMR38020FSDDAR C5219334 0, "
     "FSQDDARQ1 0; LMR38020SDDAR (15,660) is not FPWM (rejected)", "TI-direct / distributor path [verify]"),
    ("U169", "TI SN74LVC1G27DCKR (C2871289, **326**)", "Nexperia 74LVC1G27GW,125 C548320 2,572, same land, **unadmitted** "
     "(pin map from its own datasheet not yet verified); TI SN74LVC1G27DBVR C128410 726 (SOT-23-6, different land)",
     "TECH PUBLIC / MSKSEMI rows under TI MPNs not acceptable"),
    ("U171, U173", "TI TLV3012BIDBVR (C20345924, **317**; 2 per unit)", "TLV3012BIDCKR C20345925 81 (SC-70-6, other land); "
     "TLV3012AIDBVR C62505 122 (same land; A-grade V_OS / t_pd: OV3 and SAG re-run required)", "thin"),
    ("R_SAGB", "Vishay TNPW080566K5BEEA 66.5 k 0.1 % 0805 (C2088938, **419**)", "0603 land: Viking ARG03BTC6652 C2684569 "
     "1,430; Vishay TNPW060366K5BEEA C2075645 952; Yageo RT0603BRD0766K5L C861515 842 (0.1 % 25 ppm, 75 V: ≥ 1.3 V "
     "across it)", "footprint choice at schematic freeze"),
    ("R_F", "Yageo RT0805BRD07453KL 453 k 0.1 % 0805 (C865502, **234**)", "Viking ARG05BTC4533N C2683099 12 (0805); "
     "Yageo RT1206BRD07453KL C870746 4,969 (1206 land, 200 V)", "thin"),
    ("Q168, Q176, Q181", "Diodes MMDT5551-7-F (C500783, thin)", "JSMSEMI MMDT5551-JSM C33960091 55,768; hongjiacheng "
     "MMDT5551 C41375116 26,159; CBI MMDT5551DW C2919803 18,881: **unadmitted**, datasheets not retrieved (LCSC serves "
     "HTML to scripted fetches); admit only after h_FE 50–300 at 0.1–1 mA, V_CEO ≥ 150 V and the SOT-363 pin map are checked",
     "HFE_Z (50, 300) is the design basis"),
    ("C_T", "Yageo CC1206JRNPO9BN223 22 nF C0G 5 % 50 V 1206 (C7500389, 9,964)", "Walsin 1206N223J500CT C880899 835",
     "**not thin**: now pinned (was not fetched)"),
    ("carried", "TPS3808G01DBVR (LCSC 0), SN74LVC74APWR, TPS389001DSER, BZX84C12-7-F, C96, REF3125, BAT54", "see rev 11c / 11d "
     "lists", "unchanged"),
]


# ================================================================ F2 (rev 11e port + D158 / U167 rows)
def sec_F2():
    E.F2_ROWS = E.F2_ROWS + (("d158", "**D158 short**: forced immediate enable (T_DLY = 0): the intact DP with the enable "
                                      "instant pinned at closure (⊂ intact; own run)"),
                             ("u167", "**U167 BP_DLYs stuck 1**: Q162 forced off in PRE by PC_EN̅ / Q165 → PRE as intact; "
                                      "own run"))
    _p0 = E.f2_params

    def f2p(vrms, rext, cm, row):
        return _p0(vrms, rext, cm, "intact" if row in ("d158", "u167") else row)
    E.f2_params = f2p
    E.sec_F2()
    for k, v in E.K.items():
        if k.startswith("R11E-F2"):
            K[k.replace("R11E", "R11F")] = v
    w = float(E.K.get("R11E-F2-BOUND", "nan"))
    pm = float(B.K.get("R11B-F-WORST", "11.85")) if "R11B-F-WORST" in B.K else 11.85
    gap = (w - pm) / pm * 100
    print(f"**F2 vs the precharge method ({pm:.2f} VA, rev 11b section F re-run): {gap:+.1f} %** "
          f"({'> 10 %: reported' if abs(gap) > 10 else 'within 10 %'}). The precharge method stays operative (larger).\n")
    K["R11F-F2-GAP"] = f"{gap:+.1f} % vs {pm:.2f}"


def sec_N():
    print(f"## N. Nuisance / trip at the rev 11f aux (P_CAP {VF.P_CAP:.4f} W)\n")
    Cc.sec_N()


def sec_BL():
    rt, rb, v, rth, w = Cc.trip_c()
    ith = Cc.ith_of(w)
    tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
    print("## BL. Persistent single fault from 1 s: DP with the rev 11f aux (incl. C_IN, K_H) \n")
    print(f"I_th {ith * 1e3:.2f} mA; τ {tau * 1e3:.3f} ms; P_CAP {VF.P_CAP:.4f} W; aux rest + η × {P_AUX_BULK_F * 1e3:.1f} mW, "
          f"+ V_rms × (I_rms,line + {K_H} ω C_IN V_rms). Target ≥ +300 mVA under {Cc.DP_LIMIT} VA (worst ≤ "
          f"{Cc.DP_LIMIT - 0.300:.3f}).\n")
    R10.sec_B(ith, tau)


def sec_F1():
    rt, rb, v, rth, w = Cc.trip_c()
    ith = Cc.ith_of(w)
    tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
    print("## F1. First second, rev 10 DP re-run with the rev 11f aux\n")
    R10.sec_F(ith, tau)


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.4f} W, RILIM {r_new} k, "
          f"REST_RX {VF.REST_RX * 1e3:.1f} mW, bulk aux (State D) {VB33 * i_bulk_D(VB33) * 1e3:.1f} mW / (DP) "
          f"{P_AUX_BULK_F * 1e3:.1f} mW at {VB33:.2f} V, line aux {irms_line_f(33.0) * 1e3:.3f} mA rms + C_IN "
          f"{i_cin_rms(33.0) * 1e3:.3f} mA at 33 VAC, Z152 load {Z_LOAD * 1e3:.3f} mA, R_ZS {R_ZS:g} Ω, bypass turn-on ≤ "
          f"{B.T_BP_ON * 1e3:.2f} ms. Sections: {' '.join(sorted(SECT))}.\n")
    for s, f in (("AUX", sec_AUX), ("Z", sec_Z), ("PC", sec_PC), ("OV3", sec_OV3), ("SAG", sec_SAG), ("CNT", sec_CNT),
                 ("TW", sec_TW if TW_ON else sec_ATT), ("ATT", sec_ATT), ("H2", sec_H2)):
        if s in SECT:
            f()
            sys.stdout.flush()
    if "S3" in SECT:
        B.sec_S3()
    if "SD" in SECT:
        B.sec_SD()
        Cc.sec_SD_c()
    if "R" in SECT:
        print("Rev 11f note for section R: the SD-clear bulk leak is i_bulk_sdclr() (the rev 11f precharge-state loads at "
              "datasheet maximum), not the rev 11b `+0.25 mA` allowance named in the heading. First light adds ≤ 8.4 ms for "
              "the SAG release (the first admitted crest after Z152 POR, section CNT).\n")
        B.sec_R()
    if "F" in SECT:
        B.sec_F()
    if "RA" in SECT:
        B.sec_RA()
    if "W" in SECT:
        B.sec_W()
    for s, f in (("C", sec_C), ("N", sec_N), ("BL", sec_BL), ("F1", sec_F1), ("F2", sec_F2), ("HS", sec_HS)):
        if s in SECT:
            f()
            sys.stdout.flush()
    if "D" in SECT:
        R10.sec_D()
    print("## Keys\n")
    for k, v in K.items():
        print(f"- {k}: {v}")
    for k, v in B.K.items():
        if not k.startswith("_"):
            print(f"- (11b fn) {k}: {v}")
    for k, v in Cc.K.items():
        print(f"- (11c fn) {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
