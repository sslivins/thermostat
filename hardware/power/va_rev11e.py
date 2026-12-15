#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11e models (docs/cr3-va-fault-plan.md §R11e). CALCULATIONS, NOT MEASUREMENTS.

Rev 11e answers the reviewer RETURN on rev 11d as disposed by the lead (#8 7737859032, rulings 7737791764, 7739664011,
nuisance-latch ruling 7739719581; UX 7739705688):
 1. Switching OV cutoff on Q162 (TLV3012B comparator with hysteresis, no linear loop; Z160 removed). Overshoot bounded
    by response x dV/dt into C_IN; SMBJ48CA residual tied to the accepted surge spec (I_PP <= 7.8 A, 10/1000 us,
    <= 70 C). Section OV2 (part-by-part envelope table).
 2. Count-based BPF capture, N = 2: U170 / U172 (LVC1G74) count PERM rising edges; the count clears on a detected line
    sag (SAG timer U174) or on a confirmed 67.6 s run (CONF, 74HC4060 Q14 on the 120 Hz crest clock). Sag-aborted
    attempts are bounded separately (section SAG: a control-free DP over every precharge / drain / idle sequence).
    The rev 11d SD path (BPF_CLK = SD_HI and BP_DLYs) stays as the independent direct path; BPF, PC_EN and OV force
    Q162 off through Q165 (independent BP_DLYs-stuck-high path). No U164 / U167 section is reused; the rev 11d D_OK RC
    is dropped. Section CNT.
 3. Aux currents billed at datasheet maximum in every normal-state model: bulk-side currents added to the bulk load
    (rework.sim patched: State D, S3, section F) and to the DP rest (dp_va wrapped: BL, section F1); line-side currents
    added to the terminal current (sim) or by the rms triangle inequality (DP). Margin bought by design: Q150 gate
    feeds -> current sinks, Q162 gate 470 k / 1 M, larger rail pull-downs, then the line-only P_CAP lowered (U92 RT) to
    the +25 mVA State D point (lead ruling 7739664011). Sections AUX, Z, PC.
 4. One operative apply package (plan §R11e), cost from a pinned BOM (hardware/bom/pinned/bom-v0@349b910.csv).
 5. H2 bleeder (Q166 + R_BL 4.53 k on BPF); LMR38020FDDAR (FPWM) as the stocked prototype buck. Section H2.
Sections (env R11E, default "AUX Z PC OV2 CNT SAG H2 S3 SD R F RA W C"); "N" runs the nuisance / trip pick at the rev
11e P_CAP and tau; "BL" the DP from 1 s; "F1" the DP first second (rev 10 section F, b2 / b3); "D" State D. Linux (fork).
"""
import hashlib
import math
import os
import sys

# ---- U92 set point (line-only P_CAP): REF3125 -> RT / RB 1.00 k 0.1 %. Rev 11d RT 2.37 k -> 1.28 W.
U92_RB_E = 1.00e3
U92_RT_E = float(os.environ.get("R11E_RT", "2.49e3"))
P_CAP_E = 1.28 * (2.37e3 + U92_RB_E) / (U92_RT_E + U92_RB_E)
os.environ.setdefault("PCAP", f"{P_CAP_E:.6f}")
os.environ.setdefault("R11C_S1", "0.4622")            # BL / F1 jobs: design S1 at the rev 11e P_CAP and tau (section N checks)
os.environ.setdefault("R11D", "-")                    # rev 11d module: no section selection at import
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = sys.argv[:1]
import va_rev11d as Dd        # noqa: E402
import vadp_rs                # noqa: E402
Cc, B, A, R11, R10, VF, RW, VS, R9 = Dd.Cc, Dd.B, Dd.A, Dd.R11, Dd.R10, Dd.VF, Dd.RW, Dd.VS, Dd.R9
BF = R10.BF

# ---- Trip divider R97 / R98: the E192 search can land on values with no LCSC stock (18.4 k 0.1 %: not listed /
# TNPW 0, jlc-r11e-6). Rev 11e restricts the search to values with verified LCSC stock (jlc-r11e-5 / -7, 2026-12-15
# 09:02-09:36 PST). At RT 2.49 k the search gives 29.4 k / 19.3 k (19.3 k 0.1 %: not listed, jlc-r11e-10); rev 11e uses
# R97 36.1 k RT0603BRD0736K1L C861351 26,002 / R98 23.7 k RT0603BRD0723K7L C861245 9,173 (ratio 0.396321 vs 0.396304:
# +0.02 mA trip). Override with env R11E_DIV="rt,rb" ("-" =
# unconstrained search). The pair must still meet the widened-trip-min target or the search result is used.
_PICK_ORIG = Cc.pick_divider_min
_DIV = os.environ.get("R11E_DIV", "36.1e3,23.7e3")


def _pick_divider_stock(target, grid=Cc.E192):
    if _DIV.strip() == "-" or grid is not Cc.E192:
        return _PICK_ORIG(target, grid)
    rt, rb = (float(x) for x in _DIV.split(","))
    v = R10.V_REF * rb / (rt + rb)
    rth = rt * rb / (rt + rb)
    w = R10.t2_window(v, rth)
    if w[0] - R11.DI_T2X >= target:
        return (rt, rb, v, rth, w)
    # the stocked pair is the design-basis choice; other S1 bases (trade-off rows) use the unconstrained search
    return _PICK_ORIG(target, grid)


Cc.pick_divider_min = _pick_divider_stock
SECT = set(os.environ.get("R11E", "AUX Z PC OV2 CNT SAG H2 S3 SD R F RA W C").split())
K = {}
VMAXL = B.VMAXL
SQ2 = math.sqrt(2)
VB33 = SQ2 * VMAXL - 2 * A.VD_MIN                    # 45.67 V, highest bulk in the VA corners

# ================================================================ rev 11e design constants
# R_F 302 k -> 453 k (tau x1.5; lead ruling 7739664011 item 5). RT0805BRD07453KL 0.1 % 25 ppm/K.
R_F_E = 453e3
R10.R_F = R_F_E
R10.TAU10 = (R_F_E * (1 - R10.R_F_TOL) * R10.C_F * (1 - R10.C_F_TOL10), R_F_E * R10.C_F,
             R_F_E * (1 + R10.R_F_TOL) * R10.C_F * (1 + R10.C_F_TOL10))
R10.U92_RT = U92_RT_E                                  # WIN ceiling step network follows the set-point divider
# Rail pull-downs (rev 3 / 5 / 7 plan parts): UI_ALLOW 4.7 k -> 47 k, CLR_ARM 4.7 k -> 47 k, BL_PERMIT 10 k -> 100 k
# (PANEL_RST 4.7 k kept: panel reset timing). P_ADD 10.2 -> 4.3 mW [verify with firmware: pull-down strength only].
P_ADD_D = VF.P_ADD
P_ADD_E = VF.P_ADD - (2 * (3.533 ** 2 / 4.7e3 - 3.533 ** 2 / 47e3) + (3.533 ** 2 / 10e3 - 3.533 ** 2 / 100e3))
VF.REST -= P_ADD_D - P_ADD_E
VF.REST_RX -= P_ADD_D - P_ADD_E
# Q150a / Q150b gate drive: 47 k feeds -> MMBT5551 current sinks (base from the CHAIN logic, V_OH 3.20-3.509 V; R_E
# 27.0 k 1 % (rev 11e State D margin: was 20.0 k); V_BE 0.45-0.65 V over -20...+70 C [verify onsemi fig.]); G-S 100 k +
# Z150 clamp unchanged. Q168 = MMDT5551 dual (both sinks in one SOT-363).
V_BCH = (3.20, BF.VBUCK_MAX)
V_BE_S = (0.45, 0.65)
R_E_S = 27.0e3
I_SINK = ((V_BCH[0] - V_BE_S[1]) / (R_E_S * 1.01), (V_BCH[1] - V_BE_S[0]) / (R_E_S * 0.99))
I_GS150 = 4.5 / (100e3 * 0.99)                         # G-S 100 k at V_GS 4.5 V (the Q_g billing point)
B.I_G150_MIN = I_SINK[0] - I_GS150
B.T_BP_ON = B.Q_G150 / B.I_G150_MIN
Cc.T_BP_ON = B.T_BP_ON
# Rev 11c latent error (found in rev 11e): bypass turn-off is the SUM90P10 gate discharge through G-S 100 k, not 2 ms.
C_ISS150 = 8.6e-9                                      # (unused: a C_iss estimate ignores the Miller charge)
# Charge-based: Q_g max 146 nC removed through G-S 100 k (+1 %) at the Miller plateau >= 2.3 V [verify Vishay Q_g curve]
T_BP_OFF_E = 100e3 * 1.01 * 146e-9 / 2.3 + 0.1e-3       # = 6.5 ms
R11.T_BP_OFF = T_BP_OFF_E
# Q162 gate: 47 k / 100 k -> 470 k / 1 M G-S (Z154 11.4 V min clamp); fast turn-off by Q164 (OV / BPF / PC_EN)
R_G162, R_GS162, VZ154 = 470e3, 1.0e6, 11.4
# Z152 feed: rev 11d 22 k resistor -> two-transistor current limiter (section Z): Q176 MMDT5551 dual (Q176a pass, base
# from the rectified line via R_ZB 220 k; Q176b senses V_BE across R_ZS 820 Ohm 1 % and steals Q176a base current).
# Line current = min(h_FE x I_RB, V_BE(Q176b) / R_ZS) + I_RB, conducting once |v_t| > V_Z152 + V_D + 2 V_BE.
R_ZS, R_ZB = 820.0, 220e3
V_ZON = 4.4 + 0.3 + 0.45 + 0.45                        # lowest |v_t| at which the limiter conducts (V_Z min, V_D min, 2 V_BE min)
I_ZLIM = (V_BE_S[0] / (R_ZS * 1.01), V_BE_S[1] / (R_ZS * 0.99))
HFE_Z = (50.0, 300.0)                                    # MMDT5551 h_FE at 0.1-1 mA, -20...+70 C [verify Diodes DS30237 fig.]


def i_zfeed(a, hi=True):
    """Z152 feed current (A) at |v_t| = a. hi = datasheet-maximum corner (VA billing); lo = minimum (rail supply)."""
    if hi:
        irb = max(0.0, (a - V_ZON) / (R_ZB * 0.99))
        return min(HFE_Z[1] * irb, I_ZLIM[1]) + irb if a > V_ZON else 0.0
    irb = max(0.0, (a - 5.0 - 1.0 - 0.75 - 0.65) / (R_ZB * 1.01))
    return min(HFE_Z[0] * irb, I_ZLIM[0]) + irb


I_Z152_E = i_zfeed(SQ2 * VMAXL - 0.3)
I_UP_E = A.I_UP - A.I_Z152 + I_Z152_E

# ---- aux currents at datasheet maximum
R_RA = 1.0309e6                                         # U156 divider (1 M + 30.9 k), two of them
R_OVT, R_OVB, R_OVH = 3.32e6, 78.7e3, 7.32e6            # OV cutoff divider (section OV2); 78.7 k (76.8 k LCSC 5: thin)
I_CLEAK = 0.01 * 330 * 100 * 1e-6                      # EEVFK2A331M: I <= 0.01 CV uA at rated V, 2 min -> 330 uA
I_TVS_Q166 = 15e-6                                      # D5 SMBJ48CA I_R at 48 V (<= 5 uA, 70 C est.) + Q166 BSS123 I_DSS
I_PF_ALLOW = 50e-6                                      # PF divider allowance (#9 handoff: >= 1 Mohm)
R_PK_E = 261e3 + 32.4e3                                 # crest detector (line side)
R_SAGT, R_SAGB = 1.00e6, 57.6e3                         # sag detector divider (line side, section SAG)


def i_bulk_11e(v):
    """Rev 11e bulk-side aux current (A) at bulk voltage v, datasheet maximum."""
    sink = 2 * I_SINK[1] * min(1.0, v / 5.0)
    q162 = max(0.0, v - min(VZ154, v * R_GS162 / (R_GS162 + R_G162))) / (R_G162 * 0.99)
    return (sink + q162 + 2 * v / (R_RA * 0.999) + v / ((R_OVT + R_OVB) * 0.99) + I_CLEAK + I_TVS_Q166 + I_PF_ALLOW)


def i_bulk_11d(v):
    """Rev 11d as drawn: 47 k gate feeds on Q150a / Q150b / Q162 (G-S 100 k, 11.4 V clamp), no OV divider."""
    feed = 3 * max(0.0, v - min(VZ154, v * 100e3 / 147e3)) / (47e3 * 0.99)
    return feed + 2 * v / (R_RA * 0.999) + I_CLEAK + I_TVS_Q166 + I_PF_ALLOW


def i_line(vt):
    """Rev 11e line-side aux (A) at instantaneous terminal voltage vt: Z152 feed, crest detector, sag divider."""
    a = abs(vt)
    return i_zfeed(a) + a / (R_PK_E * 0.999) + a / ((R_SAGT + R_SAGB) * 0.99)


def irms_line(vrms, n=2000, f=i_line):
    s = 0.0
    for k in range(n):
        s += f(SQ2 * vrms * math.sin(math.pi * (k + 0.5) / n)) ** 2
    return math.sqrt(s / n)


P_AUX_BULK = VB33 * i_bulk_11e(VB33)                   # W at the 33 VAC bulk (DP billing: constant, conservative)


def sim_aux(vrms, rext, rb, C, load, T, n=RW.N, vc0=None, outage=None, pfb=True, t_meas=1.0, win=0.2, rs=None):
    """va_rev11d.sim_rs + rev 11e aux: line-side current added to the terminal current, bulk-side current added to the
    bulk load. Same signature and return dict as rework.sim."""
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
    vmin = 1e9
    hp = 0.0
    hpmin = 1e9
    last = 1
    ipk = 0.0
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
        it = i + ip + i_line(vt)
        pw = load(t, vc)
        if vc > 5.0:
            pin = pw / RW.ETA
            if rs > 0:
                d = vc * vc - 4 * rs * pin
                il = (vc - math.sqrt(d)) / (2 * rs) if d > 0 else vc / (2 * rs)
            else:
                il = pin / vc
            il += i_bulk_11e(vc)
        else:
            il = 0.0
        vc += (i - il) * dt / C
        ci[k + 1] = ci[k] + it * it
        cv[k + 1] = cv[k] + vt * vt
        if k >= k0:
            vmin = min(vmin, vc)
            ipk = max(ipk, it)
        sg = 1 if vs >= 0 else -1
        if sg != last:
            if k >= k0 and hp > 0:
                hpmin = min(hpmin, hp)
            hp = 0.0
            last = sg
        hp = max(hp, vt)
    va = 0.0
    vae = 0.0
    for k in range(k0, Kk - W + 1):
        irms = math.sqrt((ci[k + W] - ci[k]) / W)
        vtr = math.sqrt((cv[k + W] - cv[k]) / W)
        if irms * vtr > va:
            va = irms * vtr
        if irms * vrms > vae:
            vae = irms * vrms
    return dict(va=va, va_emf=vae, vmin=vmin, vtpk=hpmin, ipk=ipk)


RW.sim = sim_aux                                        # State D (_d_r10) and B.sec_F pick this up (fork pools)


def _s3_job_e(a):
    """va_rev11b._s3_job on sim_aux (rev 11e aux billed; R_BP in the bulk path; rq = Q162 series R, 0 = without)."""
    nm, v, s, cm, rm, ph, rq = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0) + A.R_BP
    r = sim_aux(v, s, rb, RW.C0 * cm, ld, T=2.6, vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0, rs=rq)
    return a + (r["va"], r["vmin"])


B._s3_job = _s3_job_e                                   # S3: the rev 11b sim_il path did not carry the aux currents
_dp0 = R10.dp_va


def dp_va_aux(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=100, keep=False, **kw):
    """R10.dp_va with the rev 11e aux: bulk aux billed as rest at the 33 VAC bulk; line aux by the rms triangle
    inequality (VA_emf + V_rms x I_rms,line)."""
    rest0 = VF.REST_RX
    VF.REST_RX = rest0 + RW.ETA * P_AUX_BULK
    try:
        r, lb = _dp0(vrms, rext, cm, rm, ith, tau, phi_b, phi_ac, N=N, keep=keep, **kw)
    finally:
        VF.REST_RX = rest0
    r = dict(r)
    r["va_emf"] = r["va_emf"] + vrms * irms_line(vrms)
    return r, lb


R10.dp_va = dp_va_aux
B.I_UP = I_UP_E
A.I_UP = I_UP_E
A.I_Z152 = I_Z152_E


# ================================================================ AUX. aux ledger
def sec_AUX():
    print("## AUX. Aux currents at datasheet maximum (item 3)\n")
    v = VB33
    rows = [
        ("Q150a / Q150b gate drive", f"2 × 47 k feed (rev 11d) = {3 * 0 + 2 * max(0, v - 11.4) / (47e3 * 0.99) * 1e3:.3f} mA",
         f"MMDT5551 dual sink, R_E 27.0 k 1 %, V_B ≤ {V_BCH[1]} V: {2 * I_SINK[1] * 1e3:.3f} mA"),
        ("Q162 gate drive", f"47 k / G–S 100 k ‖ 11.4 V: {max(0, v - 11.4) / (47e3 * 0.99) * 1e3:.3f} mA",
         f"470 k / G–S 1 M ‖ 11.4 V: {max(0, v - 11.4) / (R_G162 * 0.99) * 1e3:.3f} mA"),
        ("U156a / U156b dividers (2 × 1.0309 M)", f"{2 * v / (R_RA * 0.999) * 1e3:.3f} mA", "same"),
        ("OV cutoff divider 3.32 M + 78.7 k (rev 11e)", "— (rev 11d linear clamp: Z160 off below 46.8 V)",
         f"{v / ((R_OVT + R_OVB) * 0.99) * 1e3:.4f} mA"),
        ("C_BULK leakage EEVFK2A331M (0.01 CV at rated V)", f"{I_CLEAK * 1e3:.3f} mA", "same"),
        ("D5 I_R + Q166 I_DSS (bleeder off)", f"{I_TVS_Q166 * 1e3:.3f} mA (TVS)", f"{I_TVS_Q166 * 1e3:.3f} mA"),
        ("PF divider allowance (#9: ≥ 1 MΩ)", f"{I_PF_ALLOW * 1e3:.3f} mA", "same"),
    ]
    print(f"Bulk side at {v:.2f} V (33 VAC, V_D min):\n")
    print("| Load | Rev 11d as drawn | Rev 11e |\n|---|---|---|")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")
    p_d, p_e = v * i_bulk_11d(v), v * i_bulk_11e(v)
    print(f"| **Total** | **{i_bulk_11d(v) * 1e3:.3f} mA = {p_d * 1e3:.1f} mW** | **{i_bulk_11e(v) * 1e3:.3f} mA = "
          f"{p_e * 1e3:.1f} mW** |\n")
    print(f"Saved on the bulk: **{(p_d - p_e) * 1e3:.1f} mW**; rail pull-downs (UI_ALLOW, CLR_ARM 4.7 k → 47 k; BL_PERMIT 10 k → "
          f"100 k): P_ADD {P_ADD_D * 1e3:.1f} → {P_ADD_E * 1e3:.1f} mW, **{(P_ADD_D - P_ADD_E) * 1e3:.1f} mW** (rail). Total "
          f"(C) found: {(p_d - p_e + (P_ADD_D - P_ADD_E) / RW.ETA) * 1e3:.1f} mW at the bulk vs the rev 11d as-drawn "
          "design. Measured against the escalation design (7739639887, already 100 k gates), the extra (C) found in this "
          "pass is ≈ 8 mW on the bulk; the line side (below) adds the Z152 feed limiter. State D does not respond to P_CAP below "
          f"REST_RX ({VF.REST_RX * 1e3:.1f} mW; section PC), so the margin is bought on the aux currents.\n")
    print("Line side (instantaneous terminal current, added in the sim; rms triangle inequality in the DP):\n")
    print("| Load | Rev 11e |\n|---|---|")
    print(f"| Z152 feed BAV70 → **Q176 current limiter** (R_ZS {R_ZS:g} Ω, R_ZB {R_ZB / 1e3:g} k; was 22 k) → BZX84C4V7 | "
          f"min(h_FE I_RB, {I_ZLIM[1] * 1e3:.3f} mA) + I_RB, I_RB = (|v_t| − {V_ZON:.1f}) / {R_ZB * 0.99 / 1e3:.1f} k |")
    print(f"| Crest detector 261 k + 32.4 k | |v_t| / 293.1 k |")
    print(f"| Sag detector divider 1.00 M + 57.6 k (new; the rev 11e escalation's separate 1 M clock feed is dropped) | "
          f"|v_t| / 1.047 M |")
    for vr in (17.5, 24.0, 33.0):
        print(f"| I_rms at {vr} VAC | {irms_line(vr) * 1e3:.3f} mA ({vr * irms_line(vr) * 1e3:.1f} mVA) |")
    print(f"\nDP billing: rest + η × {P_AUX_BULK * 1e3:.1f} mW (bulk aux at {VB33:.2f} V, constant) and + V_rms × I_rms,line. "
          f"I_UP (precharge-state line current bound) with the limiter feed: **{I_UP_E * 1e3:.2f} mA** (rev 11d "
          f"{(I_UP_E - I_Z152_E + (SQ2 * VMAXL - 0.3 - 4.8) / (22e3 * 0.99)) * 1e3:.2f}).\n")
    K["R11E-AUX-BULK-mW"] = f"{p_e * 1e3:.1f} (11d as drawn {p_d * 1e3:.1f})"
    K["R11E-AUX-LINE-33"] = f"{irms_line(33.0) * 1e3:.3f} mA"
    K["R11E-PADD"] = f"{P_ADD_E * 1e3:.1f}"
    K["R11E-IUP"] = f"{I_UP_E * 1e3:.2f}"


# ================================================================ Z. Z152 rail budget
# Inherited Z152 load [verify at schematic freeze]: U156 2 x 2.4 uA, LVC1G/LVC14 I_CC 6 x 10 uA, four pull-ups low, gate
# drives (no DC), SD_OK / BP_DLY RCs (no DC). Rev 11e: the four Z152-domain pull-ups 100 k -> 330 k (each drives a
# level / Schmitt input [verify at schematic: no edge-rate-limited input on a 330 k node]).
R_PU_Z = 330e3
Z152_INH = 0.35e-3 - 4 * 50e-6 + 4 * 5.32 / R_PU_Z
Z152_NEW = [("U171 TLV3012B (OV)", 3.6e-6), ("U173 TLV3012B (sag pulse)", 3.6e-6), ("U174 TLV3011B (SAG timer)", 3.6e-6),
            ("U170 + U172 SN74LVC1G74 (count)", 2 * 10e-6), ("U175 74HC4060 (CONF), I_CC max 85 C 6 V", 80e-6),
            ("CNT_CLR̅ 330 k pull-up (low while CONF / SAG)", 5.32 / R_PU_Z), ("C_T recharge (47 nF to 4.9 V per crest)",
                                                                                47e-9 * 4.9 * 120),
            ("R_T 200 k (C_T at ≤ 4.9 V)", 4.9 / 200e3 * 0.5), ("Q150 sink bases 2 × 154 µA / h_FE 80 (CHAIN logic)", 0.0)]


def vt_loaded_min_175():
    rr = []
    base, peak, per, blen, extra, _ = RW.scen("D", VF.P_CAP)
    for cm in (0.8, 1.2):
        for ph in (0, 2):
            ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
            r = sim_aux(17.5, RW.R_EXT_LOW, RW.RS * 1.05 + RW.RF_MAX + A.R_BP, RW.C0 * cm, ld, T=2.0)
            rr.append(r["vtpk"])
    return min(rr)


def sec_Z():
    print("## Z. Z152 logic rail budget with the rev 11e logic\n")
    vt = vt_loaded_min_175()
    VZ, VD = 5.0, 1.0
    n = 4000
    tot = sum(Z152_INH for _ in [0]) + sum(x[1] for x in Z152_NEW)
    print("| Load | Current |\n|---|---|")
    print(f"| Inherited (rev 11b–11d logic, pull-ups) [verify at schematic freeze] | {Z152_INH * 1e3:.3f} mA |")
    for nm, i in Z152_NEW:
        if i > 0:
            print(f"| {nm} | {i * 1e6:.1f} µA |")
    print(f"| **Total** | **{tot * 1e3:.3f} mA** |\n")
    print("| Feed | Average into Z152 at the lowest loaded terminal crest | vs load |\n|---|---|---|")
    for r in (22e3, 13e3):
        avg = sum(max(0.0, vt * math.sin(math.pi * (k + 0.5) / n) - VZ - VD) for k in range(n)) / n / (r * 1.01)
        print(f"| {r / 1e3:g} k resistor (reference) | {avg * 1e3:.3f} mA | {'OK' if avg >= tot else 'short'} "
              f"({(avg / tot - 1) * 100:+.0f} %) |")
    avg = sum(i_zfeed(vt * math.sin(math.pi * (k + 0.5) / n), hi=False) for k in range(n)) / n
    print(f"| **Q176 limiter** (R_ZS {R_ZS:g} Ω 1 %, R_ZB {R_ZB / 1e3:g} k; h_FE ≥ {HFE_Z[0]:g}, V_BE ≥ {V_BE_S[0]} V, rail "
          f"{VZ} V + V_D {VD} V) | **{avg * 1e3:.3f} mA** | {'OK' if avg >= tot else 'short'} ({(avg / tot - 1) * 100:+.0f} %) |")
    K["R11E-Z152"] = f"{avg * 1e3:.3f} mA vs {tot * 1e3:.3f} mA ({(avg / tot - 1) * 100:+.0f} %)"
    print(f"\nLowest loaded terminal crest at 17.5 VAC (R_ext {RW.R_EXT_LOW} Ω, F1 + R_S max, state D load with aux, C "
          f"×0.8 / ×1.2): **{vt:.2f} V**; V_Z max {VZ} V + BAV70 {VD} V. **Z152 feed 22 k → Q176 current limiter**: the line "
          f"current no longer rises with the line (≤ {I_ZLIM[1] * 1e3:.3f} mA + I_RB; a 13 k resistor would draw "
          f"{(SQ2 * 33.0 - 0.3 - 4.4) / 12.87e3 * 1e3:.2f} mA at the 33 VAC crest), billed at h_FE max / V_BE max in every model (section AUX). "
          "Q176a V_CE ≤ terminal 80.9 V vs 160 V. Pull-ups 100 k → 330 k (four inherited + CNT_CLR̅). Hold-up with the feed absent (AC removed) "
          "is unchanged: the rail is fed from the terminals only, so BPF / count clear on AC removal as in rev 11d.\n")


# ================================================================ PC. line-only P_CAP, luminance, store cap
def lum(pc, rest):
    cpm = 595.0 / 140.0
    pw = BF.throttle(pc)[0] * BF.VBUCK_MIN - rest
    lo_, hi_ = 0.0, float(BF.LED_MAX)
    if pw <= BF.led_w(0.001):
        return 0.0
    for _ in range(40):
        m = (lo_ + hi_) / 2
        if BF.led_w(m) <= pw:
            lo_ = m
        else:
            hi_ = m
    return min(lo_, BF.LED_MAX) * cpm


def sec_PC():
    print("## PC. Line-only P_CAP (U92 set point), luminance and the store cap (ruling 1)\n")
    print(f"P_CAP = 1.28 W × (2.37 k + 1 k) / (RT + 1 k) (REF3125 → RT / RB 1.00 k 0.1 %; the WIN step network follows). "
          f"**Rev 11e: RT {U92_RT_E / 1e3:g} k → P_CAP {VF.P_CAP:.4f} W** (env R11E_RT; the State D rows in CI decide it, "
          "section D).\n")
    print("| RT (E192 0.1 %) | P_CAP (W) | Rest-awake (cd/m², basis rev 10 §E) | with P_ADD billed | Rest-max | vs 245 / 225 |\n"
          "|---|---|---|---|---|---|")
    for rt in (2.37e3, 2.43e3, 2.46e3, 2.49e3, 2.52e3, 2.55e3):
        pc = 1.28 * 3.37e3 / (rt + 1e3)
        la, lp, lm = lum(pc, BF.REST_AWAKE), lum(pc, BF.REST_AWAKE + P_ADD_E), lum(pc, BF.REST_MAX)
        mark = "**" if abs(rt - U92_RT_E) < 1 else ""
        print(f"| {mark}{rt / 1e3:g} k{mark} | {pc:.4f} | {mark}{la:.0f}{mark} | {lp:.0f} | {lm:.0f} | "
              f"{la - 245:+.0f} / {la - 225:+.0f} |")
    la = lum(VF.P_CAP, BF.REST_AWAKE)
    K["R11E-PCAP"] = f"{VF.P_CAP:.4f} W (RT {U92_RT_E / 1e3:g} k)"
    K["R11E-LUM"] = f"{la:.0f} cd/m2 rest-awake ({lum(VF.P_CAP, BF.REST_AWAKE + P_ADD_E):.0f} with P_ADD billed)"
    print(f"\n**Line-only rest-awake luminance at the rev 11e P_CAP: {la:.0f} cd/m²** "
          f"({'≥ 245: inside the UX pre-acceptance' if la >= 245 else ('< 245 but ≥ 225: report to UX (lowest acceptable 225)' if la >= 225 else 'BELOW 225: not acceptable')}). "
          f"Rev 11d (1.28 W): {lum(1.28, BF.REST_AWAKE):.0f}.\n")
    print("**Store cap.** The store-supplied (degraded / DU8) session is capped at **275 cd/m²** by the boost and the "
          "store budget (docs/ux-wake-buffer.md, store cap), not by U92: on the store the buck input is the boost, and U92 "
          "limits only the line-fed rail. **The store cap does not share P_CAP**; lowering the line-only P_CAP leaves it "
          "unchanged. On a C-wire unit the rail is fed from the C-wire supply and P_CAP does not bind the luminance "
          "(UX condition 3a): the U92 loop is a VA guard for power-stealing only [verify with #9 at the C-wire power path].\n")


# ================================================================ OV2. switching OV cutoff + envelope
VREF_TLV = (1.223, 1.260)                                 # TLV3011B / TLV3012B internal reference, 25 C (SBOS... B grade)
REF_DRIFT, DT_REF = 100e-6, 45.0
VOS_TLV, VHYS_TLV = 9e-3, 8e-3
T_RESP = 50e-6 + 5e-6 + 5e-6                               # TLV3012B t_pd (100 mV overdrive) + Q165 / Q164 + Q162 gate slew
TVS = dict(VBR=(53.3, 58.9), VC=77.4, IPP=7.8)


def ov_thresholds():
    tb = 0.001 + 25e-6 * DT_REF                            # R_OVB 78.7 k 0.1 % thin film
    tr = 0.01 + 100e-6 * DT_REF                            # R_OVT 3.32 M 1 % thick film 0805 (no 0.1 % 3.32 M in stock)
    trh = 0.01 + 100e-6 * DT_REF
    xmax = VREF_TLV[1] * (1 + REF_DRIFT * DT_REF) + VOS_TLV + VHYS_TLV / 2
    xmin = VREF_TLV[0] * (1 - REF_DRIFT * DT_REF) - VOS_TLV - VHYS_TLV / 2

    def rising(x, rt, rb, rh):
        rp = rb * rh / (rb + rh)
        return x * (rt + rp) / rp

    def falling(x, rt, rb, rh, voh):
        return rt * (x / rb + (x - voh) / rh) + x
    rmax = rising(xmax, R_OVT * (1 + tr), R_OVB * (1 - tb), R_OVH * (1 - trh))
    rmin = rising(xmin, R_OVT * (1 - tr), R_OVB * (1 + tb), R_OVH * (1 + trh))
    fmin = falling(xmin, R_OVT * (1 - tr), R_OVB * (1 + tb), R_OVH * (1 - trh), B.VZ152[1] + 0.32)
    fmax = falling(xmax, R_OVT * (1 + tr), R_OVB * (1 - tb), R_OVH * (1 + trh), B.VZ152[0] - 0.2)
    return rmin, rmax, fmin, fmax


def sec_OV2():
    rmin, rmax, fmin, fmax = ov_thresholds()
    print("## OV2. Switching OV cutoff on Q162 (item 1)\n")
    print("```\nU171 TLV3012B (Z152; push-pull, internal 1.242 V reference): IN+ = bulk × 78.7 k / (3.32 M + 78.7 k), R_H 7.32 M "
          "OUT → IN+ (hysteresis), IN− = REF\nOV = U171 OUT → 47 k ─┐\nBPF (U161b Q) → 47 k ─┼─ Q165 MMBT5551 base (100 k B–E); "
          "E = GND; C → 100 k → Q164 base\nPC_EN̅ (precharge) → 47 k ─┘\nQ164 MMBT5401: E = bulk (= Q162 S), 100 k B–E, C → "
          "Q162 G  → Q162 fully OFF (no linear region)\nQ162 SQD40P10-40L: G–S 1 M ‖ Z154 (11.4 V); G → 470 k → Q163 "
          "(BP_DLYs)   [Z160 BZX84-B51 and its 1 k / 10 k / 22 k / 47 k removed]\n```\n")
    tr_max = 22.0e-3                                    # bulk 10-90 % rise is slower than 1 ms: no extra latency credit
    rs_min = RW.RS * 0.95
    v_bus = TVS["VC"] - 2 * A.VD_MIN
    dvdt = (v_bus - rmin) / rs_min / A.C_MIN
    ovs = dvdt * T_RESP
    vin_max = rmax + ovs
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| Rising threshold (OV asserts) | **{rmin:.2f}–{rmax:.2f} V** | V_REF {VREF_TLV[0]}–{VREF_TLV[1]} V (25 °C) ± "
          f"{REF_DRIFT * 1e6:.0f} ppm/K × {DT_REF:.0f} K, V_OS ±{VOS_TLV * 1e3:.0f} mV, internal hysteresis "
          f"≤ {VHYS_TLV * 1e3:.0f} mV, R_OVT 3.32 M 1 % + 100 ppm/K (thick film), R_OVB 0.1 % + 25 ppm/K, R_H 1 % + 100 ppm/K |")
    print(f"| Falling threshold (OV releases) | **{fmin:.2f}–{fmax:.2f} V** | V_OH {B.VZ152[0] - 0.2:.1f}–"
          f"{B.VZ152[1] + 0.32:.2f} V through R_H |")
    hyst = R_OVT * (1 - 0.01 - 100e-6 * DT_REF) * (B.VZ152[0] - 0.2) / (R_OVH * (1 + 0.01 + 100e-6 * DT_REF))
    print(f"| Hysteresis (per part, min) | **{hyst:.2f} V** | R_OVT × V_OH min / R_H; no linear loop: the comparator switches "
          "Q162 fully off / on (the rising / falling spans overlap only across parts) |")
    print(f"| Inactive in the VA corners | bulk ≤ {VB33:.2f} V at 33 VAC vs falling min {fmin:.2f} V: "
          f"**{fmin - VB33:+.2f} V** | OV never asserts at ≤ 33 VAC |")
    print(f"| Bulk dV/dt into C_IN / C_BULK during a surge | ≤ ({v_bus:.1f} − {rmin:.1f}) V / R_S min {rs_min:.2f} Ω / C min "
          f"{A.C_MIN * 1e6:.0f} µF = **{dvdt / 1e3:.2f} V/ms** | the bulk can only rise through R_S into C_BULK |")
    print(f"| Response | ≤ {T_RESP * 1e6:.0f} µs | TLV3012B t_pd ≤ 50 µs at 10 mV overdrive [verify SBOS... fig.], Q165 / "
          "Q164 5 µs, Q162 gate (Q_g 96 nC at ≥ 25 mA Q164 drive) 5 µs |")
    print(f"| Overshoot | **{ovs:.2f} V** | response × dV/dt |")
    print(f"| **Buck VIN max** | **{vin_max:.2f} V** vs LMR38020 80 V operating: **{80 - vin_max:+.1f} V** | ≥ 20 V rule |")
    print(f"| Restart | Q162 back on below {fmin:.1f} V (and BP_DLYs) | buck VIN steps from 0: LMR38020 soft start |\n")
    K["R11E-OV-RISE"] = f"{rmin:.2f}-{rmax:.2f}"
    K["R11E-OV-FALL"] = f"{fmin:.2f}-{fmax:.2f}"
    K["R11E-OV-VINMAX"] = f"{vin_max:.2f} ({80 - vin_max:+.1f})"
    print("**SMBJ48CA residual vs the accepted surge spec (I_PP ≤ 7.8 A, 10/1000 µs, ≤ 70 °C; lead ruling 7739664011).** "
          f"V_BR {TVS['VBR'][0]}–{TVS['VBR'][1]} V, V_C {TVS['VC']} V at 7.8 A (25 °C); V_C rises with V_BR at ≈ +0.1 %/K "
          "[verify Littelfuse α(V_BR)]:\n")
    print("| T_j | V_C at 7.8 A | Bulk (− 2 V_D min) | 100 V parts headroom |\n|---|---|---|---|")
    worst_bus = 0
    for T in (25, 50, 70):
        vc = TVS["VC"] * (1 + 0.001 * (T - 25))
        worst_bus = max(worst_bus, vc - 2 * A.VD_MIN)
        print(f"| {T} °C | {vc:.1f} V | {vc - 2 * A.VD_MIN:.1f} V | {100 - (vc - 2 * A.VD_MIN):+.1f} V |")
    vterm = TVS["VC"] * (1 + 0.001 * 45)
    print()
    rows = [
        ("D5 / D6 SMBJ48CA", "terminals", None, None, "the clamp; V_BR min 53.3 V vs 51.3 V crest (+2.0 V)"),
        ("**C_IN 0.22 µF X7R 250 V 1206** (TDK C3216X7R2E224K160AA; was 100 V)", "terminals", 250, vterm,
         "rev 11e: 100 V left +19.1 V at 70 °C [LCSC stock not found by MPN: verify]"),
        ("**Bridge D1–D4, crowbar bridge D22–D25 STPS3150U** (150 V 3 A SMB; was MBRS2H100 100 V)", "terminals", 150,
         vterm, "rev 11e: reverse ≈ terminal − V_F; V_F ≤ 1.0 V at the billed currents [verify ST DS]; LCSC C40041 1,818"),
        ("Q150a / Q150b SUM90P10-19L", "bridge (+) – bulk", 100, worst_bus, "bypass open"),
        ("Q158 DMP10H400SE", "bridge (+) – R_PC", 100, worst_bus, "precharge off"),
        ("Q162 SQD40P10-40L", "bulk – buck VIN", 100, worst_bus, "OV cutoff open: V_DS = bulk"),
        ("Q151 Q156 Q157 Q159 Q160 Q163 **Q166** BSS123", "bulk / gate nets", 100, worst_bus, "Q166 new (H2 bleeder)"),
        ("C150; **C_BULK EEVFK2A331M**", "bulk", 100, worst_bus, ""),
        ("Q154 / Q164 MMBT5401", "bridge (+) / bulk", 150, worst_bus, ""),
        ("Q165 MMBT5551; **Q168 / Q176 MMDT5551**", "Q164 base; Q150 gates; Z152 feed", 160, worst_bus, "Q168 sinks, "
         "Q176 limiter (V_CE ≤ bulk / terminal) new"),
        ("Bulk / bridge-net resistors 0805 150 V (incl. **3.32 M**, **470 k / 1 M**, **R_ZB 220 k**, sag **1.00 M**)", "bulk / "
         "terminals", 150, vterm, ""),
        ("**R_BL 4.53 k 2512** (H2 bleeder)", "bulk", 200, worst_bus, "new"),
        ("R_PC 2 × 22 Ω 2512", "bridge (+) – bulk", 200, worst_bus, ""),
        ("**LMR38020 VIN** (behind the OV cutoff)", "buck VIN", 80, vin_max, "rev 11d clamp 55.94 V"),
        ("Buck input ceramics 100 V X7R", "buck VIN", 100, vin_max, ""),
        ("U171 IN+ (OV divider)", "divided bulk", None, None, f"≤ {worst_bus * R_OVB / (R_OVT + R_OVB):.2f} V < Z152 min"),
        ("U173 IN+ (sag divider)", "divided terminal", None, None, f"≤ {vterm * R_SAGB / (R_SAGT + R_SAGB):.2f} V; input "
         "current ≤ 80 µA through 1 M if Z152 is low"),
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
    print(f"\n**Smallest headroom: {hmin:+.1f} V** (rule ≥ 20 V, at 70 °C T_j).\n")
    K["R11E-ENV-MIN"] = f"{hmin:+.1f}"


# ================================================================ CNT. count-based BPF capture
F_LINE_MAX = 60.6
N_CONF = 8192


def t_decay_sd():
    """Unfed bulk after a failed-open closure at a steady line, U156 dividers only (the only guaranteed bulk load), C max,
    from the highest steady bulk (crest - 2 V_D min) to the SD point (crest - 2 V_D max - V_SD max - delta). Worst line
    over 17.5-33 VAC."""
    rp = R_RA * 1.001 / 2
    best = (0.0, 0.0, 0.0, 0.0)
    for k in range(0, 156):
        vr = 17.5 + 0.1 * k
        v0 = SQ2 * vr - 2 * A.VD_MIN
        v1 = SQ2 * vr - 2 * A.VD_MAX - B.V_SD[1] - B.DELTA_DET
        t = rp * A.C_MAX * math.log(v0 / v1)
        if t > best[0]:
            best = (t, vr, v0, v1)
    return best[0], rp, best


def sec_CNT():
    print("## CNT. Count-based BPF capture, N = 2 (item 2; ruling 7739719581)\n")
    print("```\nU170 SN74LVC1G74 (FF_A, redefined; the rev 11d D_OK̅ RC / 1 k / D162 are removed): D = 1, CLK = PERM, "
          "CLR̅ = CNT_CLR̅, PRE̅ = 1\nU172 SN74LVC1G74 (FF_B, new):  D = Q_A, CLK = PERM, CLR̅ = CNT_CLR̅, PRE̅ = 1;  Q̅_B → U161b "
          "PRE̅  (BPF sets on the 2nd counted PERM↑)\nCNT_CLR̅ = 330 k pull-up to Z152, wired-AND (open drain) of:\n  CONF: "
          "Q167 BSS123, gate = U175 74HC4060 Q14 (8192 clocks); U175 MR = PERM̅ (counts only while PERM is set);\n        "
          "U175 CLK = U173 sag-pulse output (one pulse per crest above the sag threshold, 120 Hz)\n  SAG:  U174 TLV3011B "
          "open-drain, low while C_T < 1.242 V (≥ 1 missing crest at an abort-capable line)\nZ152 POR: C_T = 0 → SAG "
          "low → count cleared at power-up (built-in POR); U161 / BPF unchanged (CLR̅ = Z152 POR)\n```\n")
    tc = N_CONF / (2 * F_LINE_MAX)
    td, rp, (_, vr_w, v0, v1) = t_decay_sd()
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| T_conf (count clear after a confirmed run) | **≥ {tc:.1f} s** ({N_CONF / 120:.2f} s at 60 Hz) | 8192 crests at "
          f"2 × {F_LINE_MAX} Hz; = the accepted 67.6 s (Q13 at 60.6 Hz) |")
    print(f"| Unfed-bulk decay to SD at a steady line (dividers only, C max) | **≤ {td:.1f} s** | worst line {vr_w:.1f} VAC: "
          f"{v0:.2f} → {v1:.2f} V on U156 a ‖ b = {rp / 1e3:.0f} k (rev 11e removed the 47 k gate feeds, so no other "
          "load is credited) |")
    print(f"| **Reconcile** | {td:.1f} s < {tc:.1f} s | the escalation's 54.9 s used one U156 divider where two are on the "
          "bulk (an arithmetic error: half the load). Rev 11b's ≤ 31 s bills the same two dividers but as a constant "
          "current floor (27.0 µA, their current at V_RA max), which is valid and looser. "
          f"**The right number is {td:.1f} s** (exact RC decay on the same load); both are < T_conf, so SD fires (and latches "
          "BPF directly through BPF_CLK = SD_HI AND BP_DLYs) before CONF can clear a count |")
    print("| Line step during the run | a step down large enough to make the decay longer is itself a sag (SAG clears the "
          "count, the attempt is uncounted and bounded in section SAG); a step that stays above the sag threshold leaves "
          "SD armed, and SD latches BPF without the count | count clearing never re-enables precharge while SD can fire |")
    print(f"| Attempts allowed | **2 precharges, 1 counted failure** | the 2nd PERM↑ sets BPF; Fix A (U169) then holds "
          "Q158 off |\n")
    K["R11E-TCONF"] = f"{tc:.1f}"
    K["R11E-DECAY"] = f"{td:.1f}"
    print("**What counts.** A PERM↑ increments the count. A detected sag (SAG asserted at any time between two PERM↑) or a "
          "confirmed run (PERM held for T_conf with crests present) clears it. So the count reaches 2 only when an attempt "
          "ended (PERM cleared) **without a sag and without a confirmed run**: the line stayed above the sag threshold the "
          "whole time. The counter is independent of the onset phase, the trough, SD edges and BP_DLYs.\n")
    print("**Independent BP_DLYs-stuck-high path.** BPF and PC_EN̅ drive Q165 directly: with BPF set (count or SD), Q164 "
          "holds Q162 off and Q153 holds the buck EN low whatever BP_DLYs does. Fix A holds Q158 off. With BP_DLYs stuck "
          "high and the bypass healthy, PERM sets once and the unit runs (no count); with the bypass also failed, the "
          "rev 11d SD path latches at the first SD, else the count latches at the 2nd PERM↑.\n")
    print("| Single fault | Outcome | VA class |\n|---|---|---|")
    rows = [
        ("U170 / U172 Q stuck high / CNT_CLR̅ stuck high", "count can reach 2 without a 2nd attempt → BPF at the next PERM↑ "
         "after a restart (nuisance-dark)", "dark (safe)"),
        ("U170 / U172 inert (Q stuck low, CLK open) / CNT_CLR̅ stuck low", "count never reaches 2: falls back to the SD "
         "path in range + section SAG bound below range", "latent → P-ATT"),
        ("U175 stuck (no CONF)", "the count is cleared only by sags: a 2nd PERM↑ ≥ T_conf later without a sag latches "
         "(e.g. a brief < 1-crest dropout); nuisance-dark", "dark (safe) → P-ATT2 (CONF case)"),
        ("U175 / Q167 CONF stuck on", "count held clear: SD path + section SAG bound", "latent → P-ATT"),
        ("SAG stuck asserted (U174 out low, C_T short, U173 out low, sag divider top open)", "every attempt uncounted "
         "(and no CONF clock): **section SAG independent bound**; in range the SD path still latches", "bounded (SAG)"),
        ("SAG stuck released (U174 out open, R_T open)", "sags no longer clear the count: an outage-return sag sequence "
         "can latch (nuisance-dark)", "dark (safe) → P-ATT2"),
        ("U173 sag comparator stuck high (no pulses)", "C_T held high (no SAG) and no CONF clock → count clears only at "
         "POR: second restart without POR latches", "dark (safe)"),
        ("U161b PRE̅ path open (Q̅_B)", "counter inert → as 'U170 / U172 inert'", "latent → P-ATT"),
    ]
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")
    print()


# ================================================================ SAG. sag detector timing + attempt bound
V_F_BAV70 = (0.3, 1.0)
V_F_BAV199 = (0.45, 0.9)
I_R_BAV199 = 80e-9                                        # BAV199 I_R max at 75 V, 150 C (Nexperia): low-leakage peak hold
R_T, C_T = 200e3, 47e-9                                   # R_T RT0603BRD07200KL (LCSC 216,635); 196 k was thin (16)
R_T_TOL, C_T_TOL = 0.001 + 25e-6 * 65, 0.01 + 30e-6 * 65
VZ152_SAG = (4.2, 5.32)


def sag_threshold():
    tr = 0.001 + 25e-6 * 65
    k_lo = R_SAGB * (1 - tr) / (R_SAGB * (1 - tr) + R_SAGT * (1 + tr))
    k_hi = R_SAGB * (1 + tr) / (R_SAGB * (1 + tr) + R_SAGT * (1 - tr))
    x_lo = VREF_TLV[0] * (1 - REF_DRIFT * DT_REF) - VOS_TLV
    x_hi = VREF_TLV[1] * (1 + REF_DRIFT * DT_REF) + VOS_TLV + VHYS_TLV
    return V_F_BAV70[0] + x_lo / k_hi, V_F_BAV70[1] + x_hi / k_lo


def t_mc():
    vr_lo = VREF_TLV[0] * (1 - REF_DRIFT * DT_REF) - VOS_TLV - VHYS_TLV
    vr_hi = VREF_TLV[1] * (1 + REF_DRIFT * DT_REF) + VOS_TLV + VHYS_TLV
    vh_lo = VZ152_SAG[0] - V_F_BAV199[1]
    vh_hi = VZ152_SAG[1] - V_F_BAV199[0]
    rc_lo = R_T * (1 - R_T_TOL) * C_T * (1 - C_T_TOL)
    rc_hi = R_T * (1 + R_T_TOL) * C_T * (1 + C_T_TOL)
    # BAV199 leakage discharges C_T in parallel with R_T: equivalent shunt at the threshold
    lk = I_R_BAV199 / (vr_lo / (R_T * (1 + R_T_TOL)))
    return rc_lo * math.log(vh_lo / vr_hi) * (1 - lk), rc_hi * math.log(vh_hi / vr_lo)


def c_star():
    """Largest steady terminal crest at which ONE missing crest can pull the loaded bulk below V_RA max (abort-capable)."""
    rb, pos = B.p_half_energy()
    p = rb + P_AUX_BULK
    gap = 1 / RW.F + 1 / (2 * RW.F) * 0.0
    v_ra = B.V_RA_FALL[1]
    v0 = math.sqrt(v_ra ** 2 + 2 * p * gap / A.C_MIN)
    return v0 + 2 * A.VD_MAX, p


def sec_SAG_timing():
    th_lo, th_hi = sag_threshold()
    tlo, thi = t_mc()
    cs, p = c_star()
    w_c = 2 * math.acos(min(1.0, th_lo / cs)) / (2 * math.pi * RW.F)
    gap1 = 1 / RW.F - w_c
    v_need = B.V_RA_FALL[1] + 2 * A.VD_MAX + 1.0
    print("## SAG. Sag detector and the uncounted-attempt bound (ruling 7739719581)\n")
    print("```\nD164 BAV70 (R / C terminals, full wave) → 1.00 M 0.1 % (0805 150 V) / 57.6 k 0.1 % → U173 TLV3012B IN+ (IN− = "
          "REF 1.242 V): one push-pull pulse per crest above the threshold\nU173 OUT → D163 BAV199 (low leakage) → C_T 47 nF "
          "C0G 1 % ‖ R_T 200 k 0.1 % → U174 TLV3011B IN+ (IN− = REF); U174 open-drain OUT = SAG̅ → CNT_CLR̅\nU173 OUT also "
          "clocks U175 (CONF)\n```\n")
    print("| Quantity | Value | Requirement |\n|---|---|---|")
    print(f"| Sag threshold (terminal crest) | **{th_lo:.2f}–{th_hi:.2f} V** | min ≥ {v_need:.2f} V (V_RA max "
          f"{B.V_RA_FALL[1]:.2f} + 2 V_D max + 1 V ripple): any line that can abort a closure is flagged as a sag |")
    print(f"| T_mc (last crest → SAG) | **{tlo * 1e3:.2f}–{thi * 1e3:.2f} ms** | > 8.33 ms (no false SAG at 120 Hz "
          f"crests): **{(tlo - 1 / (2 * RW.F)) * 1e3:+.2f} ms** |")
    print(f"| c* (largest crest where one missing crest can abort) | {cs:.2f} V | bulk ≥ V_RA max after 16.7 ms at "
          f"{p:.2f} W from C min |")
    print(f"| One missing crest at c* is flagged | pulse width at c* {w_c * 1e3:.2f} ms → gap {gap1 * 1e3:.2f} ms vs T_mc "
          f"max {thi * 1e3:.2f} ms: **{(gap1 - thi) * 1e3:+.2f} ms** | T_mc max < 16.67 ms − w(c*) |")
    print(f"| BAV199 leakage | ≤ {I_R_BAV199 * 1e9:.0f} nA (150 °C) vs {VREF_TLV[0] / R_T * 1e6:.1f} µA in R_T: billed in "
          "T_mc min | BAT54 (µA-class leakage) rejected for this node |\n")
    K["R11E-SAG-TH"] = f"{th_lo:.2f}-{th_hi:.2f}"
    K["R11E-TMC"] = f"{tlo * 1e3:.2f}-{thi * 1e3:.2f}"
    ok = th_lo >= v_need and tlo > 1 / (2 * RW.F) and thi < gap1
    print(f"Timing {'meets' if ok else '**FAILS**'} both requirements. Residuals: (i) a crest that grazes the threshold "
          "gives a short pulse that only part-charges C_T → an early SAG (safe: the attempt is uncounted and bounded "
          "below); (ii) at 17.5–≈18 VAC with the heaviest load the loaded crest is below the threshold max, so a real "
          "failure there is uncounted (bounded below; in range the SD path still latches); (iii) a sag shallower than "
          "the threshold cannot abort a closure (threshold min > V_RA max + 2 V_D + ripple).\n")


def att_dp(vrms, cm, T, ph, nstep=200, dv=0.05, rext=0.0):
    """Control-free bound on the precharge current with a failed-open bypass. Every step the adversary picks one of:
    precharge (Q158 on: i = (|v_s| - 2 V_D min - v) / R_min), drain (buck on, Q158 off by Fix A: bulk load <= P_max +
    aux, only while v >= V_RA fall min) or idle (aux only). Any sag / return, attempt rate, abort time or count state is
    one of these sequences. Value iteration maximises int i^2 dt over the window from any initial bulk voltage."""
    import numpy as np
    rmin = RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL) + rext
    C = RW.C0 * cm
    rb, pos = B.p_half_energy()
    pmax = rb + (rb / B.V_RA_FALL[0]) ** 2 * Dd.R_Q162_D
    vmax = SQ2 * vrms - 2 * A.VD_MIN + 0.5
    vg = np.arange(0.0, vmax + dv, dv)
    iaux = np.array([i_bulk_11e(x) for x in vg])
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * nstep)
    n = int(round(T * RW.F * nstep))
    Vf = np.zeros_like(vg)
    pin = pmax / RW.ETA
    idr = np.where(vg >= B.V_RA_FALL[0], pin / np.maximum(vg, 1.0), 0.0)
    for k in reversed(range(n)):
        vs = SQ2 * vrms * abs(math.sin(w * k * dt + ph))
        ip = np.maximum(0.0, vs - 2 * A.VD_MIN - vg) / rmin
        r1 = ip * ip * dt + np.interp(vg + (ip - iaux) * dt / C, vg, Vf)
        r0 = np.interp(np.maximum(vg - iaux * dt / C, 0.0), vg, Vf)
        r2 = np.where(idr > 0, np.interp(np.maximum(vg - (idr + iaux) * dt / C, 0.0), vg, Vf), -1.0)
        Vf = np.maximum(np.maximum(r1, r0), r2)
    return float(Vf.max())


def att_va(vrms, cm, T, rext=0.0):
    best = 0.0
    for k in range(8):
        best = max(best, att_dp(vrms, cm, T, k * math.pi / 8, rext=rext))
    irms = math.sqrt(best / T)
    isag = irms_line(vrms, f=lambda a: abs(a) / ((R_SAGT + R_SAGB) * 0.99))
    return vrms * (irms + I_UP_E + isag), irms


def att_single(vrms, v0, cm, T=0.2, nstep=400, rext=0.0):
    """One counted re-precharge (the 2nd attempt) from bulk v0: Q158 on for the whole window (a single monotone charge;
    idling only lowers int i^2). Worst of 16 window phases. Line VA by the triangle inequality as att_va."""
    rmin = RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL) + rext
    C = RW.C0 * cm
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * nstep)
    n = int(round(T * RW.F * nstep))
    best = 0.0
    for k in range(16):
        ph = k * math.pi / 16
        v, s = v0, 0.0
        for j in range(n):
            vs = SQ2 * vrms * abs(math.sin(w * j * dt + ph))
            i = max(0.0, vs - 2 * A.VD_MIN - v) / rmin
            v += (i - i_bulk_11e(v)) * dt / C
            s += i * i * dt
        best = max(best, s)
    isag = irms_line(vrms, f=lambda a: abs(a) / ((R_SAGT + R_SAGB) * 0.99))
    return vrms * (math.sqrt(best / T) + I_UP_E + isag)


def sec_SAG():
    sec_SAG_timing()
    print("### Uncounted (sag-aborted) attempts with a failed-open bypass: control-free DP bound\n")
    print(f"Line current = precharge through R_PC min path ({RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL):.1f} Ω, source "
          f"0 Ω) + I_UP {I_UP_E * 1e3:.2f} mA + sag divider; rms by the triangle inequality. The adversary chooses "
          "precharge / drain / idle at every step (Fix A forbids precharge and drain together), from any initial bulk "
          "voltage, 8 window phases; a sag is the 'idle' or 'drain' choice. This bounds every sequence of sag-aborted "
          "attempts, any count state, any onset phase and any sag / return shape.\n")
    print("| Line | C | Window | Bound (VA) | Limit (target) | Margin |\n|---|---|---|---|---|---|")
    res = {}
    for vr, rext, cl in ((33.0, 0.5, "event"), (24.0, 0.5, "event"), (17.25, 0.5, "persistent"), (17.5, RW.R_EXT_LOW, "persistent")):
        for cm in (0.8, 1.2):
            for T in (0.2, 1.0):
                if cl == "persistent" and T == 1.0:
                    continue
                va, _ = att_va(vr, cm, T, rext=rext)
                lim, tgt = ((Cc.DP_LIMIT, Cc.DP_LIMIT - 0.300) if cl == "persistent" else (17.0, 16.5))
                res[(vr, cm, T)] = va
                print(f"| {vr} VAC{' (R_ext 4 Ω)' if rext > 1 else ''} | ×{cm} | {T * 1e3:.0f} ms | **{va:.2f}** | "
                      f"{lim} ({tgt:.2f}) | {(tgt - va) * 1e3:+.0f} mVA |")
                sys.stdout.flush()
    ev = max(v for (vr, cm, T), v in res.items() if vr >= 24.0)
    pe = max(v for (vr, cm, T), v in res.items() if vr < 18.0)
    K["R11E-SAG-EVENT"] = f"{ev:.2f}"
    K["R11E-SAG-PERSIST"] = f"{pe:.3f}"
    print(f"\n- **Alternating sag / return, line up to 33 VAC** (each return is an AC-return event): any 200 ms or 1 s "
          f"window ≤ **{ev:.2f} VA** vs the 16.5 VA target. A sustained alternation at 33 VAC is a line disturbance, not a "
          "steady fault; when the line becomes steady and in range, the next closure onto the failed bypass latches (SD "
          "path, or the count once no sag intervenes).\n"
          f"- **Steady line below the sag threshold** (the only steady state in which attempts stay uncounted; ≤ 17.25 VAC "
          f"where the SD path is not guaranteed): any 200 ms window ≤ **{pe:.3f} VA** vs 4.80 (5.1 − 300 mVA), from 1 s, "
          "for any number of attempts. This is also the **independent bound for a sag-detector fault** (SAG stuck "
          "asserted): in range the SD path latches; below range the attempts repeat and stay inside this bound.\n"
          "- Rev 11d's analytic ≤ 8.35 VA (17.25 VAC, bulk ≥ 0) is superseded by the DP numbers above for the persistent "
          "case; it remains a valid coarse event bound below 17.25 VAC.\n")
    print("### Counted attempts (N = 2): the second precharge\n")
    print("In range the SD path latches the first failed closure (rev 11b temporal invariant, section SD), so a second "
          "precharge needs the SD path to miss (the case the count exists for). PERM then clears on U156 (bulk ≤ V_RA) "
          "and Q158 re-precharges once; the 2nd PERM↑ sets BPF. The bulk at the restart is ≥ V_RA fall min less the "
          "t_assert droop (section RA: 11.93 V at t_assert 1 ms, [verify] hold P-IR); 0 V is shown as the coarse bound. "
          "One re-precharge, C ×1.2, R_PC path min, worst of 16 phases, 200 ms window, + I_UP + sag divider:\n")
    print("| Line | Start bulk | Window VA | vs 16.5 (event) | vs 5.1 (from 1 s) | margin to 4.80 |\n|---|---|---|---|---|---|")
    worst = 0.0
    for vr in (33.0, 26.4, 24.0, 20.0, 17.5):
        for v0 in (11.93, 0.0):
            va = att_single(vr, v0, 1.2)
            if v0 > 0:
                worst = max(worst, va)
            print(f"| {vr} VAC | {v0:.2f} V | **{va:.2f}** | {16.5 - va:+.2f} | {5.1 - va:+.2f} | "
                  f"{(4.80 - va) * 1e3:+.0f} mVA |")
    K["R11E-ATT2-VA"] = f"{worst:.2f}"
    print(f"\n**Second attempt: ≤ {worst:.2f} VA in any 200 ms window from the billed restart point** (33 VAC). It is a "
          "single transient, then BPF holds the unit dark (I_UP only). First second: inside 16.5 VA with N = 2 (and inside "
          "the control-free DP above for any number of attempts). From 1 s: inside 5.1 VA at every line. **Margin:** at "
          "≥ 20 VAC the section SD temporal invariant has ≥ +5.2 V (analytic) / +6.4 V (sampled) of margin, so the SD path "
          "cannot miss a failed closure there without a second fault (SD-path component) on top of the open bypass; the "
          f"33 VAC row is therefore a double-fault transient, inside 5.1 VA and **{(4.80 - float(K['R11E-ATT2-VA'])) * 1e3:+.0f} mVA** "
          "to the +300 mVA persistent target (the Q176 limiter lowered I_UP; the rev 11e escalation had −56 mVA). The 0 V "
          "start rows are the coarse bound only (the restart is at ≥ V_RA fall min less the t_assert droop). Where the SD "
          "race is tight (17.5–20 VAC, the reviewer's loaded trough) the second attempt is ≤ 1.5 VA (+3.3 VA).\n")


# ================================================================ H2. bleeder
R_BL = 4.53e3
V_PF_LO = 13.10


def sec_H2():
    print("## H2. BPF bleeder and the buck (item 5; ruling 7737791764)\n")
    print("```\nQ166 BSS123 (100 V): D → R_BL 4.53 k 1 % 2512 (RC2512FK-074K53L) → bulk; S = GND; G = BPF (U161b Q), 100 k "
          "G–S\n```\n")
    rbl = R_BL * 1.01
    t1 = rbl * A.C_MAX * math.log(VB33 / V_PF_LO)
    print("| Quantity | Value |\n|---|---|")
    print(f"| Bulk 45.67 V → {V_PF_LO} V (PF low, store takes over) after BPF | ≤ **{t1:.2f} s** (R_BL +1 %, C max) |")
    print(f"| R_BL peak dissipation | {VB33 ** 2 / (R_BL * 0.99):.3f} W (2512 1 W; pulse energy ≤ "
          f"{0.5 * A.C_MAX * VB33 ** 2:.2f} J, decaying with τ {rbl * A.C_MAX:.2f} s) |")
    print(f"| Q166 short (bleeder always on) | {(SQ2 * VMAXL - 2 * A.VD_MIN) ** 2 / (R_BL * 0.99):.3f} W continuous in R_BL "
          f"(≤ 1 W); line {(SQ2 * VMAXL - 2 * A.VD_MIN) / (R_BL * 0.99) * 1e3:.1f} mA — billed as a single-fault load "
          "(≈ 0.49 W at the bulk < the 5.1 VA envelope's load allowance; nuisance: the buck still runs) |")
    print("| Q166 open | no bleed: the bulk decays on the dividers (≤ 27.5 s), store takeover later; VA-safe |\n")
    print("**Buck.** **LMR38020FDDAR** (FPWM, no spread spectrum; SNVSC40E: same SO-8 PowerPAD pinout as FSDDAR — pin 1 "
          "BOOT, 2 VIN, 3 EN, 4 RT / SYNC, 5 PG, 6 FB, 7 VCC, 8 SW, PowerPAD GND [verify on the SNVSC40E pin table at "
          "schematic]) is the prototype buck; **LMR38020FSDDAR** (FPWM + spread spectrum) stays the production target. "
          "The non-FPWM LMR38020SDDAR alternate is removed from the BOM (PFM at light load breaks the FPWM requirement). "
          "LCSC 2026-12-15 07:33 PST: FDDAR C5149193 **7**, FSDDAR C5219334 **0** — **sourcing risk flagged**.\n")
    K["R11E-H2-T"] = f"{t1:.2f}"


# ================================================================ C. cost (pinned base)
PIN = os.path.join(HERE, "..", "bom", "pinned", "bom-v0@349b910.csv")
_r = R9._r


def cost_delta_pin(new_rows, add_qty, add_joints, replace=None):
    CR = VF.CR
    bt = CR._load_bt()
    rows = bt.load(PIN)
    base, n0 = CR.allin(bt, rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    pat = [dict(r) for r in rows]
    found = {r["mpn"] for r in pat}
    assert all(k in found for k in add_qty), [k for k in add_qty if k not in found]
    done = set()
    for r in pat:
        if r["mpn"] in add_qty and r["mpn"] not in done:
            r["qty"] = str(int(r["qty"]) + add_qty[r["mpn"]])
            done.add(r["mpn"])
    pat = [r for r in pat if int(r["qty"]) > 0]
    for r in pat:
        if replace and r["mpn"] in replace:
            mfr, mpn, p10, p100, src = replace[r["mpn"]]
            r.update({"mfr": mfr, "mpn": mpn, "p10_usd": str(p10), "src10": src, "p100_usd": str(p100), "src100": src})
    tmpl = {k: "" for k in rows[0].keys()}
    joints = add_joints
    for line, ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, var, j in new_rows:
        r = dict(tmpl)
        r.update({"line": line, "ref": ref, "qty": str(len(ref.split(","))), "variant": var, "block": blk, "mfr": mfr,
                  "mpn": mpn, "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100),
                  "src100": s100})
        pat.append(r)
        joints += j
    new, n1 = CR.allin(bt, pat, "e", bt.SMT_JOINTS_PER_UNIT["e"] + joints, bt.THT_JOINTS_PER_UNIT)
    return {q: new[q] - base[q] for q in bt.QTYS}, n0, n1, joints, bt.QTYS


# Rev 11e parts vs rev 11d (explicit list: the part-count report)
ADDED = [("U171", "TLV3012BIDBVR", "OV cutoff comparator"), ("U173", "TLV3012BIDBVR", "sag pulse comparator"),
         ("U174", "TLV3011BIDBVR", "SAG timer comparator"), ("U172", "SN74LVC1G74DCUR", "count FF_B"),
         ("U175", "74HC4060PW,118", "CONF timer"), ("Q166", "BSS123", "H2 bleeder switch"),
         ("Q167", "BSS123", "CONF open-drain"), ("Q168", "MMDT5551 (dual)", "Q150a / Q150b gate sinks"),
         ("Q176", "MMDT5551 (dual)", "Z152 feed current limiter"),
         ("R_ZS / R_ZB", "820 Ω 1 % 0603 + 220 k 1 % 0805", "limiter sense, base feed (2)"), ("D163", "BAV199,215", "sag peak-hold (low leakage)"),
         ("D164", "BAV70,215", "sag full-wave pick-off"), ("R_BL", "RC2512FK-074K53L", "bleeder 4.53 k 2512"),
         ("C_T", "47 nF C0G 1 % 0603", "SAG timer"), ("R_T", "200 k 0.1 % 0603", "SAG timer"),
         ("R sag top / bottom", "1.00 M 0.1 % 0805 + 57.6 k 0.1 % 0603", "sag divider (2)"),
         ("R_OVT / R_OVB / R_H", "3.32 M 0805 + 78.7 k 0.1 % + 7.32 M", "OV divider + hysteresis (3)"),
         ("R_E ×2", "27.0 k 1 % 0603", "sink emitters (2)"), ("Q165 OR inputs", "47 k ×3, 100 k B–E, 100 k → Q164, "
                                                                        "100 k Q164 B–E", "OV / BPF / PC_EN drive (6)"),
         ("CNT_CLR̅ / Q166 G–S", "330 k + 100 k", "pull-up, pull-down (2)"),
         ("decaps", "100 nF ×3 (U171; U173 + U174 shared; U172 + U175 shared)", "(3)")]
REMOVED = [("Z160", "BZX84-B51,215"), ("R (Z160 1 k, Q165 10 k B–E, 22 k, Q164 47 k B–E)", "4 resistors"),
           ("D162", "BAT54,215"), ("U170 D_OK̅ RC 100 k + 1 µF + 1 k", "3 passives"),
           ("Q150a / Q150b 47 k gate feeds", "2 resistors"), ("Z152 feed 22 k 0805", "1 resistor (replaced by Q176 limiter)")]


def part_count():
    add = 0
    for ref, mpn, _ in ADDED:
        m = [int(x) for x in "".join(c if c.isdigit() else " " for c in _.split("(")[-1]).split()] if "(" in _ else []
        add += m[-1] if m else 1
    rem = 0
    for ref, note in REMOVED:
        m = [int(x) for x in "".join(c if c.isdigit() else " " for c in note).split()]
        rem += m[0] if m and ("resistor" in note or "passive" in note) else 1
    return add, rem


REPLACE_E = {"MBRS2H100T3G": ("STMicroelectronics", "STPS3150U", 0.2343, 0.1885, "jlc")}   # D1-D4, D22-D25 (OV2)


def rev11e_bom():
    rows, add, j = Dd.rev11d_bom()
    out = []
    for r in rows:
        ln = r[0]
        if ln == "R11D-4":                                  # Z160 removed
            continue
        if ln == "R11A-6":                                  # D162 removed (U170 RC)
            r = list(r)
            r[1] = ",".join(x for x in r[1].split(",") if x != "D162")
            r = tuple(r)
        if ln == "R11B-1":                                  # BSS123,215: + Q166 bleeder, Q167 CONF
            r = list(r)
            r[1] = r[1] + ",Q166,Q167"
            r[11] = r[11] + 6
            r = tuple(r)
        if ln == "R11-6":                                   # BAV70,215: + D164 sag pick-off
            r = list(r)
            r[1] = r[1] + ",D164"
            r[11] = r[11] + 3
            r = tuple(r)
        if ln == "R11D-5":
            r = _r("R11D-5", "Q165", "MMBT5551LT1G", "onsemi", "Q165 OV / BPF / PC_EN driver (NPN 160 V; LCSC "
                   "C41095 872,681)", "SOT-23", 0.0185, 0.0185, "jlc", 3)
        if ln == "R11D-6":
            r = _r("R11D-6", "MISC38", "rev 11d/11e passives", "various", "rev 11d bulk-net 0603 -> 0805 150 V (delta) + U169 "
                   "100 k + decap; rev 11e: OV divider 3.32 M / 78.7 k / 7.32 M, Q165 47 k x3 + 100 k x3, sag "
                   "1.00 M / 57.6 k, C_T 47 nF C0G + R_T 200 k, CNT_CLR 330 k, Q166 100 k, decaps 100 nF x3, sinks 27 k x2 (was "
                   "20 k), Z152 limiter R_ZS 820 + R_ZB 220 k (replaces the 22 k feed: net +1)",
                   "0603/0805", 0.11, 0.07, "est", 47)
        out.append(r)
    out += [
        _r("R11E-1", "U171,U173", "TLV3012BIDBVR", "TI", "OV cutoff and sag-pulse comparators, 1.242 V ref, push-pull "
           "(LCSC C20345924 324)", "SOT-23-6", 1.7756, 1.45, "jlc", 12),
        _r("R11E-2", "U174", "TLV3011BIDBVR", "TI", "SAG timer comparator, open drain (LCSC C20345920 905)", "SOT-23-6",
           1.7707, 1.45, "jlc", 6),
        _r("R11E-3", "U175", "74HC4060PW,118", "Nexperia", "CONF timer, 14-stage, Q14 (LCSC C547023 2,209)", "TSSOP-16",
           0.437, 0.3327, "jlc", 16),
        _r("R11E-5", "D163", "BAV199,215", "Nexperia", "sag peak-hold, low leakage [LCSC stock: jlc-r11e-2]", "SOT-23",
           0.05, 0.04, "est", 3),
        _r("R11E-7", "Q168,Q176", "MMDT5551-7-F", "Diodes", "dual NPN 160 V: Q168 Q150a / Q150b gate sinks; Q176 Z152 "
           "feed limiter (LCSC C500783 4 [thin]; alt C41375116 26,179, C6562213 2,963 [verify DS]: jlc-r11e-8)", "SOT-363",
           0.05, 0.04, "est", 12),
        _r("R11E-6", "R_BL", "RC2512FK-074K53L", "Yageo", "H2 bleeder 4.53 k 1 % 1 W (LCSC C878078 3,880)", "2512",
           0.02, 0.015, "jlc", 2),
    ]
    add = dict(add)
    add["SN74LVC1G74DCUR"] = add.get("SN74LVC1G74DCUR", 0) + 1     # U172
    return out, add, j + 8


def sec_C():
    print("## C. Cost and part count (pinned base BOM)\n")
    h = hashlib.sha256(open(PIN, "rb").read()).hexdigest()
    print(f"Base: `hardware/bom/pinned/bom-v0@349b910.csv` (the bom-v0.csv every rev 8–11d cost ran on; sha256 "
          f"`{h[:16]}…`). Live bom-v0.csv edits (row text, alternates) no longer move the numbers.\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, Q = cost_delta_pin(nr, aq, aj)
    r1c, a1c, j1c_, _ = Cc.rev11c_bom()
    d1c, _, n1c, j1c, _ = cost_delta_pin(r1c, a1c, j1c_)
    r1d, a1d, j1d_ = Dd.rev11d_bom()
    d1d, _, n1d, j1d, _ = cost_delta_pin(r1d, a1d, j1d_)
    r1e, a1e, j1e_ = rev11e_bom()
    d1e, _, n1e, j1e, _ = cost_delta_pin(r1e, a1e, j1e_, replace=REPLACE_E)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints |\n|---|" + "---|" * (len(Q) + 2))
    for nm, d, n, j in (("rev 8", d8, n8, j8), ("rev 11c", d1c, n1c, j1c), ("rev 11d", d1d, n1d, j1d),
                        ("**rev 11e**", d1e, n1e, j1e)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} |")
    print("\n| Rev 11e vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    for nm, d in (("rev 8", d8), ("rev 11c", d1c), ("rev 11d", d1d)):
        print(f"| {nm} | " + " | ".join(f"{d1e[q] - d[q]:+.2f}" for q in Q) + " |")
    add, rem = part_count()
    print(f"\n**Part count vs rev 11d: +{add} added, −{rem} removed, net **+{add - rem}**** (lead acceptance: about 21 "
          "for the prototype).\n")
    print("| Added | MPN / value | Function |\n|---|---|---|")
    for a in ADDED:
        print(f"| {a[0]} | {a[1]} | {a[2]} |")
    print("\n| Removed | Note |\n|---|---|")
    for a in REMOVED:
        print(f"| {a[0]} | {a[1]} |")
    print("\nValue-only changes (no count): R_F 302 k → 453 k; U92 RT 2.37 k → "
          f"{U92_RT_E / 1e3:g} k; R97 / R98 (section N); Z152 / CNT_CLR̅ pull-ups 100 k → 330 k (×5); Q162 gate 47 k / 100 k → 470 k / 1 M; "
          "UI_ALLOW / CLR_ARM 4.7 k → 47 k; BL_PERMIT 10 k → 100 k.\n")
    K["R11E-COST"] = " / ".join(f"{d1e[q]:+.2f}" for q in Q)
    K["R11E-COST-VS-R11D"] = " / ".join(f"{d1e[q] - d1d[q]:+.2f}" for q in Q)
    K["R11E-COST-VS-R11C"] = " / ".join(f"{d1e[q] - d1c[q]:+.2f}" for q in Q)
    K["R11E-COST-VS-R8"] = " / ".join(f"{d1e[q] - d8[q]:+.2f}" for q in Q)
    K["R11E-UNIQUE"] = f"{n1e} (rev 11d {n1d}, rev 11c {n1c}, rev 8 {n8})"
    K["R11E-PARTS-VS-11D"] = f"+{add} -{rem} = +{add - rem}"


# ================================================================ N / BL
def sec_N():
    print(f"## N. Nuisance and trip at the rev 11e P_CAP {VF.P_CAP:.4f} W and τ (R_F {R_F_E / 1e3:g} k: "
          f"{R10.TAU10[0] * 1e3:.2f} / {R10.TAU10[1] * 1e3:.2f} / {R10.TAU10[2] * 1e3:.2f} ms)\n")
    Cc.sec_N()


def sec_BL():
    rt, rb, v, rth, w = Cc.trip_c()
    ith = Cc.ith_of(w)
    tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
    print("## BL. Persistent single fault from 1 s: DP with the rev 11e trip, τ, P_CAP and aux\n")
    print(f"R97 {rt / 1e3:g} k / R98 {rb / 1e3:g} k; trip {w[0] * 1e3:.2f} / {w[1] * 1e3:.2f} / {w[2] * 1e3:.2f} mA; I_th "
          f"billed **{ith * 1e3:.2f} mA**; τ {tau * 1e3:.3f} ms (R10TAUIDX {os.environ.get('R10TAUIDX', '2')}); P_CAP "
          f"{VF.P_CAP:.4f} W; Q162 {vadp_rs.RS_SER} Ω in the kernel; **aux: rest + η × {P_AUX_BULK * 1e3:.1f} mW, + V_rms × "
          f"I_rms,line** (dp_va wrapped). Target ≥ +300 mVA under {Cc.DP_LIMIT} VA (worst ≤ {Cc.DP_LIMIT - 0.300:.3f}).\n")
    R10.sec_B(ith, tau)


def sec_F1():
    rt, rb, v, rth, w = Cc.trip_c()
    ith = Cc.ith_of(w)
    tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
    print("## F1. First second, DP (rev 10 section F re-run at the rev 11e τ / I_th / P_CAP with aux; ruling 7739664011 "
          "item 5)\n")
    print(f"I_th {ith * 1e3:.2f} mA, τ {tau * 1e3:.3f} ms. The operative first-second bound is the τ-independent precharge "
          "method (rev 11d §3.3, re-run in section F of the calc job); this DP re-run checks the R_F change.\n")
    R10.sec_F(ith, tau)


# ================================================================ F2. first second: DP on the rev 11e sequence
# Lead ruling #8 7747049033 item 1: the rev 10 DP (F1) models the superseded LL_SHED / burst enable sequence. F2 is a
# control-free value-iteration bound on the rev 11e sequence: PRE (bypass open, bulk fed only through Q158 + R_PC,
# Q162 off) -> CL (SD-qualified closure: bulk >= V_RA min and >= V' - e_c) -> EN (Q162 / buck on). Superset choices:
# closure at any instant the gate allows, enable any time after closure (T_DLY >= 0), buck input power 0 or P_max
# (TX-burst level + branch inrush, both billed continuous, + Q162 loss) at every step, window starting from any
# reachable state (PRE: any bulk 0 ... V'; CL / EN: any bulk >= the loaded floor). Charging steps are integrated exactly
# (constant source over the step: exponential approach, int i^2 closed form); drains are forward Euler.
F2_ROWS = (("intact", "Intact (2 × R_PC, SD-qualified closure)"),
           ("rpc1", "One R_PC shorted (closure error e_c with one R_PC)"),
           ("sd", "SD stuck low: closure at any bulk ≥ v_lb(T_bp min) (ODE lower bound)"),
           ("bpdly", "**Double fault (reported; not a single fault in rev 11e)**: BP_DLYs stuck high **and** the Q165 / PC_EN force-off failed, so the buck loads the bulk during precharge once bulk ≥ V_RA min"),
           ("reopen", "Bypass fails open after closure (any number of re-precharges; superset of the N = 2 count)"))


def f2_params(vrms, rext, cm, row):
    npc = 1 if row == "rpc1" else 2
    vp = A.vprime(vrms)
    r_pre = rext + RW.RS * 0.95 + npc * A.R_PC1 * (1 - A.R_PC_TOL)
    r_cl = rext + RW.RS * 0.95                                  # Q150a / b and R_BP 0 Ohm (more current)
    rb, pos = B.p_half_energy()
    pin = rb + pos
    pin += (pin / B.V_RA_FALL[0]) ** 2 * Dd.R_Q162_D
    if row == "sd":
        vgate = max(B.V_RA_FALL[0], A.v_at(vrms, A.T_BP[0], npc))
    else:
        vgate = max(B.V_RA_FALL[0], vp - A.e_sd(17.5, npc))
    # loaded floor of a closed, enabled bulk: slowest bypass path, C min, V_D max, P_max from the closure level
    rmax = rext + (RW.RF_MAX if vrms == 17.5 else 0.0) + RW.RS * 1.05 + A.R_BP + Dd.R_Q162_D
    C = RW.C0 * 0.8
    w = 2 * math.pi * RW.F
    n = 2000
    dt = 1 / (RW.F * n)
    v, vfl = vgate, vgate
    for k in range(int(0.6 * RW.F * n)):
        vs = abs(SQ2 * vrms * math.sin(w * k * dt)) - 2 * A.VD_MAX
        i = max(0.0, (vs - v) / rmax)
        v += (i - pin / max(v, 5.0) - i_bulk_11e(v)) * dt / C
        vfl = min(vfl, v)
    return dict(vp=vp, r_pre=r_pre, r_cl=r_cl, pin=pin, vgate=vgate, vfloor=max(0.0, vfl), C=RW.C0 * cm, npc=npc)


def f2_dp(vrms, rext, cm, row, ph, nstep=800, dv=0.01, T=0.2):
    import numpy as np
    p = f2_params(vrms, rext, cm, row)
    C = p["C"]
    vmax = SQ2 * vrms - 2 * A.VD_MIN + 0.5
    vg = np.arange(0.0, vmax + dv, dv)
    iaux = np.array([i_bulk_11e(x) for x in vg])
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * nstep)
    n = int(round(T * RW.F * nstep))
    idr = np.where(vg >= 5.0, p["pin"] / np.maximum(vg, 5.0), 0.0)
    gate = vg >= p["vgate"]
    vra = vg >= B.V_RA_FALL[0]
    NEG = -1.0
    Vp = np.zeros_like(vg)
    Vc = np.zeros_like(vg)
    Ve = np.zeros_like(vg)

    def charge(vsrc, r):
        tau = r * C
        d = np.maximum(0.0, vsrc - vg)
        e1 = math.exp(-dt / tau)
        v1 = vsrc - d * e1
        v1 = np.where(d > 0, v1, vg)
        s = (d / r) ** 2 * tau / 2 * (1 - e1 * e1)
        return v1, s

    for k in reversed(range(n)):
        vsrc = abs(SQ2 * vrms * math.sin(w * k * dt + ph)) - 2 * A.VD_MIN
        # PRE
        v1, s = charge(vsrc, p["r_pre"])
        vp_ = s + np.interp(np.maximum(v1 - iaux * dt / C, 0.0), vg, Vp)
        if row == "bpdly":
            vd_ = s + np.interp(np.maximum(v1 - (iaux + idr) * dt / C, 0.0), vg, Vp)
            vp_ = np.where(vra, np.maximum(vp_, vd_), vp_)
        # CL, EN
        v1, s = charge(vsrc, p["r_cl"])
        vc_ = s + np.interp(np.maximum(v1 - iaux * dt / C, 0.0), vg, Vc)
        ve0 = s + np.interp(np.maximum(v1 - iaux * dt / C, 0.0), vg, Ve)
        ve1 = s + np.interp(np.maximum(v1 - (iaux + idr) * dt / C, 0.0), vg, Ve)
        ve_ = np.maximum(ve0, ve1)
        # instantaneous transitions (taken before the step): EN any time after closure; closure where the gate allows;
        # reopen (fault row) back to PRE
        for _ in range(2):
            vc_ = np.maximum(vc_, ve_)
            vp_ = np.where(gate, np.maximum(vp_, vc_), vp_)
            if row == "reopen":
                vc_ = np.maximum(vc_, vp_)
                ve_ = np.maximum(ve_, vp_)
        Vp, Vc, Ve = vp_, vc_, ve_
    ok_cl = vg >= min(p["vfloor"], p["vgate"])
    best = max(float(Vp[vg <= p["vp"] + 1e-9].max()), float(np.where(ok_cl, np.maximum(Vc, Ve), NEG).max()))
    return best, p


def f2_va(vrms, S, T=0.2):
    isag = irms_line(vrms, f=lambda a: abs(a) / ((R_SAGT + R_SAGB) * 0.99))
    return vrms * (math.sqrt(S / T) + I_UP_E + isag)


def _f2_job(a):
    vrms, rext, cm, row, k, nph, nstep, dv = a
    S, p = f2_dp(vrms, rext, cm, row, k * math.pi / nph, nstep=nstep, dv=dv)
    return a + (S, f2_va(vrms, S))


def sec_F2():
    from multiprocessing import Pool
    nph = int(os.environ.get("R11E_F2PH", "64"))
    nstep = int(os.environ.get("R11E_F2N", "800"))
    dv = float(os.environ.get("R11E_F2DV", "0.01"))
    rows = os.environ.get("R11E_F2ROWS", " ".join(r for r, _ in F2_ROWS)).split()
    sups = [float(x) for x in os.environ.get("R11E_F2V", "17.5,24,33").split(",")]
    src = dict(RW.SUP)
    print("## F2. First second on the rev 11e precharge / closure / enable sequence: control-free DP (ruling 7747049033 "
          "item 1)\n")
    print("Value iteration over the bulk voltage and the mode (PRE: bypass open, bulk fed only through Q158 + R_PC, Q162 "
          "off; CL: bypass closed; EN: Q162 / buck on). The adversary chooses the window start state (PRE at any bulk "
          "0 … V′; CL / EN at any bulk ≥ the loaded floor), the closure instant (any time the SD / V_RA gate allows: "
          "bulk ≥ max(V_RA min, V′ − e_c)), the enable instant (any time after closure: T_DLY ≥ 0) and the buck input "
          "power at every step (0 or P_max = TX-burst level + branch inrush billed continuous + Q162 loss). Path "
          "resistances at their minimum (R_S × 0.95, R_PC min, Q150 / Q158 / R_BP 0 Ω), V_D min; bulk aux at datasheet "
          "maximum. At 17.5 VAC the billed P_max exceeds what the line can carry through the slowest bypass path, so the loaded floor is 0 V and the CL / EN start set is every bulk voltage (a superset). Line VA = V_rms × (√(max ∫i² / 0.2 s) + I_UP + sag divider) (rms triangle inequality). 200 ms "
          f"window; {nph} AC phases over π; {nstep} steps per cycle; bulk grid {dv * 1e3:.0f} mV. **Calculation.**\n")
    jobs = [(v, src[v], cm, row, k, nph, nstep, dv) for row in rows for v in sups for cm in (0.8, 1.2)
            for k in range(nph)]
    with Pool() as pool:
        rr = pool.map(_f2_job, jobs, chunksize=1)
    print("| Row | Worst VA | Line | C | φ_AC | P_max (W) | closure gate (V) | loaded floor (V) | vs 16.5 |\n"
          "|---|---|---|---|---|---|---|---|---|")
    worst = {}
    for row, lab in F2_ROWS:
        if row not in rows:
            continue
        r = max((x for x in rr if x[3] == row), key=lambda x: x[9])
        p = f2_params(r[0], r[1], r[2], row)
        worst[row] = r
        print(f"| {lab} | **{r[9]:.3f}** | {r[0]:g} VAC | ×{r[2]} | {r[4]}π/{nph} | {p['pin']:.2f} | {p['vgate']:.2f} | "
              f"{p['vfloor']:.2f} | {16.5 - r[9]:+.3f} |")
        K[f"R11E-F2-{row}"] = f"{r[9]:.3f}"
    # per-line / C maxima for the record
    print("\n| Row | " + " | ".join(f"{v:g} VAC C×{cm}" for v in sups for cm in (0.8, 1.2)) + " |\n|---|" +
          "---|" * (2 * len(sups)))
    for row, lab in F2_ROWS:
        if row not in rows:
            continue
        cells = [max(x[9] for x in rr if x[3] == row and x[0] == v and x[2] == cm) for v in sups for cm in (0.8, 1.2)]
        print(f"| {row} | " + " | ".join(f"{c:.3f}" for c in cells) + " |")
    # phase-grid residual and grid-refinement check at the overall worst
    wr = max(worst.values(), key=lambda x: x[9])
    ph_res = 0.0
    for row in worst:
        for v in sups:
            for cm in (0.8, 1.2):
                seq = [x[9] for x in sorted((x for x in rr if x[3] == row and x[0] == v and x[2] == cm),
                                            key=lambda x: x[4])]
                ph_res = max(ph_res, max(abs(seq[i] - seq[(i + 1) % len(seq)]) for i in range(len(seq))))
    S2, _ = f2_dp(wr[0], wr[1], wr[2], wr[3], wr[4] * math.pi / nph, nstep=2 * nstep, dv=dv / 2)
    va2 = f2_va(wr[0], S2)
    est = wr[9] + ph_res / 2 + max(0.0, va2 - wr[9])
    print(f"\nPhase-grid residual: max adjacent Δ {ph_res:.3f} VA per π/{nph} step. Grid refinement at the worst point "
          f"({wr[3]}, {wr[0]:g} VAC, C ×{wr[2]}): {nstep} → {2 * nstep} steps / cycle, {dv * 1e3:.0f} → {dv * 500:.0f} mV: "
          f"{wr[9]:.3f} → {va2:.3f} VA. **Bound with residuals: {wr[9]:.3f} + {ph_res / 2:.3f} + "
          f"{max(0.0, va2 - wr[9]):.3f} = {est:.3f} VA** (vs 16.5: {16.5 - est:+.3f}).\n")
    K["R11E-F2-WORST"] = f"{wr[9]:.3f} ({wr[3]})"
    K["R11E-F2-BOUND"] = f"{est:.3f}"
    K["R11E-F2-REFINE"] = f"{va2:.3f}"


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. **P_CAP {VF.P_CAP:.4f} W** (U92 RT "
          f"{U92_RT_E / 1e3:g} k), R_F {R_F_E / 1e3:g} k (τ {R10.TAU10[0] * 1e3:.2f}–{R10.TAU10[2] * 1e3:.2f} ms), RILIM "
          f"{r_new} k, I_OS max {VF.I_OS_MAX * 1e3:.1f} mA, REST_RX {VF.REST_RX * 1e3:.1f} mW (P_ADD {P_ADD_E * 1e3:.1f}), "
          f"bulk aux {P_AUX_BULK * 1e3:.1f} mW at {VB33:.2f} V, line aux {irms_line(33.0) * 1e3:.2f} mA rms at 33 VAC, "
          f"bypass turn-on ≤ {B.T_BP_ON * 1e3:.2f} ms (sinks ≥ {B.I_G150_MIN * 1e6:.0f} µA net), turn-off "
          f"{R11.T_BP_OFF * 1e3:.1f} ms. Sections: {' '.join(sorted(SECT))}. Rev 11b–11d sections re-run through "
          "va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).\n")
    if "AUX" in SECT:
        sec_AUX()
    if "Z" in SECT:
        sec_Z()
    if "PC" in SECT:
        sec_PC()
    if "OV2" in SECT:
        sec_OV2()
    if "CNT" in SECT:
        sec_CNT()
    if "SAG" in SECT:
        sec_SAG()
    if "H2" in SECT:
        sec_H2()
    if "S3" in SECT:
        B.sec_S3()
    if "SD" in SECT:
        B.sec_SD()
        Cc.sec_SD_c()
    if "R" in SECT:
        B.sec_R()
    if "F" in SECT:
        B.sec_F()
    if "RA" in SECT:
        B.sec_RA()
    if "W" in SECT:
        B.sec_W()
    if "C" in SECT:
        sec_C()
    if "N" in SECT:
        sec_N()
    if "BL" in SECT:
        sec_BL()
    if "F1" in SECT:
        sec_F1()
    if "F2" in SECT:
        sec_F2()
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
    for k, v in Dd.K.items():
        print(f"- (11d fn) {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
