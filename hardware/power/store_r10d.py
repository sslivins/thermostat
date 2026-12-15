#!/usr/bin/env python3
"""Store upsizing study, round 10d (issue #9) -- calculation only [C]; no bench data, no purchases, no fabrication.

Round 10d answers the round 10c delta review (#9 RETURN 7734487845) as dispositioned by the lead:
  1. One raw net per cell terminal (CELL+_T, CELL-_T) with a pin whitelist and listed joins; <= 1.78 W single-short bound
     without crediting the shorted part; #10 fixtures.
  2. Conservative clearing envelope: intact-loop i_hi for the whole delay, guaranteed-only mechanisms (never "SC not
     guaranteed = SC did not trip", no current clipping), latch acquisition and the retry bound, sampled vs continuous bound,
     58.2 vs 204 mJ reconciled.
  3. SC_A weighted sense reverted: each layer has its own independent current sense (A: R_LIM pair via TLV3011B, B: R_SH via
     TLV7041 + OC). D-RLIM corrected.
  4. L10-4 minimum includes tolerance (110 k parts, 108.9 k min); series element at the HB/Q_FN crossing (R_QFD); FMEA net
     rows generated from a netlist table, one row per physical net; FEED2 = PACK+; BQ FB tap listed.
  5. Latches (SN74AUP1G74 per layer) clear only by a rate-limited firmware grant edge after the fault is gone, never by voltage
     or current; TMP_A is never bypassed; R7 rewritten.
Model runs on builder.mi in Docker (python:3.12-slim). Tags: [S] datasheet, [C] calculated, [E] engineering estimate,
[U] unverified, [X-*] bench check that confirms the estimate.
"""
import contextlib
import io
import itertools
import math
import os

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10c as C

Q, R, S, B, INF, H, pr, fm, AO, AUP = C.Q, C.R, C.S, C.B, C.INF, C.H, C.pr, C.fm, C.AO, C.AUP
BA, BB, LA, LB = C.BA, C.BB, C.LA, C.LB
CAP_CD, CAP_W = C.CAP_CD, C.CAP_W
VDD_LO, VDD_HI = C.VDD_LO, C.VDD_HI
R_SH_MIN, R_SH_MAX = C.R_SH_MIN, C.R_SH_MAX
R_LIM_MIN, R_LIM_MAX = C.R_LIM_MIN, C.R_LIM_MAX
I_PEAK_8 = C.I_PEAK_8
ESR_EOL0 = C.ESR_EOL0
R_EXT_MAX, R_LOOP_GMIN = C.R_EXT_MAX, C.R_LOOP_GMIN
V_SHORT_MAX = C.V_SHORT_MAX
C.R_OD = 15e3        # 10d: R_OD 100 k -> 15 k so the CLK RC loads cannot hold OVR_A above VIL with >= 0.15 V margin at every VDD_A (section 4); 22 k failed (0.601 vs 0.70 V)
T_LATCH = 1.0e-6          # AUP1G74 /CLR -> Q, CL 30 pF, all VCC: tens of ns [S SCES601D 6.8-6.11]; 1 us bound [C]
T_GATE = 20e-6            # AUP output -> DSG gate below V_th (as Q.trip_time) [E, X-SOA]


def yn(c):
    return "✓" if c else "✗"


# =============================================================== 1. store-negative chain (10d order) and gate drive
# CELL-_T -R_SH- N -R_LIM1- L_M -R_LIM2- P -DSG_B- D_B -CHG_B- M -DSG_A- D_A -CHG_A- GND
# D_SB SS14: anode P, cathode D_B (charge bypass of DSG_B). Pair B: S1 = P, S2 = M. Pair A: S1 = M, S2 = GND.
NEG_NODES = ["CELL-_T", "N", "L_M", "P", "D_B", "M", "D_A", "GND"]
NEG_ELEM = ["R_SH", "R_LIM1", "R_LIM2", "DSG_B", "CHG_B", "DSG_A", "CHG_A"]
R_SRC_OFF = 0.02 + 0.5*(R_SH_MAX + 2*R_LIM_MAX + 0.026)   # worst static source offset of the gate reference at the load max [E]


def vgs_dsg10d(vt):
    """Worst running DSG/CHG gate drive [C]: AUP VOH = VDD - 0.10; the gate reference (CELL-_x) sits below the FET source by
    the shunt + limiters at the load current (bounded by R_SRC_OFF at <= 0.5 A peak sessions) [E]."""
    return min(VDD_LO, vt - C.VF_FEED - C.R_FEED*C.I_FEED_RUN - C.LDO33["drop"]) - 0.10 - R_SRC_OFF


def r_path10d(vt):
    return (4*R.r_fet1(vgs_dsg10d(vt)) + R.R_FUSE[2] + R.R_TCO + S.R_TRACE_DIS + S.r_port(vt - 0.25) + R_SH_MAX
            + 2*R_LIM_MAX)


S.r_path = r_path10d
Q.r_path10a = r_path10d
S.R_PATH_CHG = C.r_chg10b(3.0)
for c_ in (S._MUST, S._VRES, S._LOT_MEMO):
    c_.clear()


def r_fet_lo(vgs):
    """Conservative (high) R_DS(on) [E, X-RON]: max(sheet curve extrapolation, triode scaling R(1.8) (1.8 - Vth max)/(Vgs - Vth
    max)), hot. Infinite at or below V_th max."""
    vth = AO["vth"][-1]
    if vgs <= vth + 1e-3:
        return INF
    r_tri = AO["pts"][0][1]*(AO["pts"][0][0] - vth)/(vgs - vth)*AO["hot"]
    return max(R.r_fet1(vgs), r_tri if vgs < AO["pts"][0][0] else 0.0)


R_SRC = dict(DSG_B=R_SH_MAX + 2*R_LIM_MAX)          # each FET gate is driven against CELL-_x; its source sits higher
R_SRC["CHG_B"] = R_SRC["DSG_B"]
R_SRC["DSG_A"] = R_SRC["DSG_B"]                      # + the B pair (added per iteration below)
R_SRC["CHG_A"] = R_SRC["DSG_B"]


def fet_chain(v0, i):
    """Conservative (high) R_DS(on) of the four FETs carrying current i, gates degraded by i x source offset [C].
    Returns (rb1, rb2, ra1, ra2, min V_GS); INF where a FET is at or below V_th max."""
    vd = C.vdd(v0) - 0.01 - 0.12

    def fp(base, i):
        g1 = vd - i*base
        r1 = r_fet_lo(g1)
        if r1 == INF:
            return INF, INF, g1
        r2 = r1
        for _ in range(60):
            g2 = vd - i*(base + r1 + r2)
            r2n = r_fet_lo(g2)
            if r2n == INF or abs(r2n - r2) < 1e-7:
                r2 = r2n
                break
            r2 = r2n
        else:
            r2 = INF
        return r1, r2, min(g1, vd - i*(base + r1 + r2) if r2 < INF else -1.0)

    rb, rb2, gb = fp(R_SRC["DSG_B"], i)
    if INF in (rb, rb2):
        return rb, rb2, INF, INF, gb
    ra, ra2, ga = fp(R_SRC["DSG_B"] + rb + rb2, i)
    return rb, rb2, ra, ra2, min(gb, ga)


_FC = {}
_fet_chain = fet_chain


def fet_chain(v0, i):
    k = (round(v0, 9), round(i, 9))
    if k not in _FC:
        _FC[k] = _fet_chain(v0, i)
    return _FC[k]


def i_lo_deg(v0, esr):
    """Lowest bolted-short current at (v0, ESR) [C]: everything at its maximum (F1, TCO1, copper, shunt, R_LIM), FET gates
    degraded by I x source resistance. Returns (I, min V_GS)."""
    vd = C.vdd(v0) - 0.01 - 0.12
    r_fix = esr + R_EXT_MAX + R_SH_MAX + 2*R_LIM_MAX

    def fp(base, i):
        """Common-drain pair: S1 at base above CELL-_x, S2 at base + r1 + r2 (implicit; fixed point, monotone) [C]."""
        g1 = vd - i*base
        r1 = r_fet_lo(g1)
        r2 = r1
        for _ in range(60):
            g2 = vd - i*(base + r1 + r2)
            r2n = r_fet_lo(g2)
            if r2n == INF or abs(r2n - r2) < 1e-7:
                r2 = r2n
                break
            r2 = r2n
        else:
            r2 = INF            # not converged: treat as off (lowers i_lo: conservative)
        return r1, r2, min(g1, vd - i*(base + r1 + r2) if r2 < INF else -1.0)

    def resid(i):
        rb, rb2, gb = fp(R_SRC["DSG_B"], i)
        if rb2 == INF or rb == INF:
            return INF, gb
        ra, ra2, ga = fp(R_SRC["DSG_B"] + rb + rb2, i)
        if ra2 == INF or ra == INF:
            return INF, ga
        return i*(r_fix + rb + rb2 + ra + ra2) - v0, min(gb, ga)

    lo, hi = 0.0, v0/r_fix
    for _ in range(48):
        mid = 0.5*(lo + hi)
        if resid(mid)[0] < 0:
            lo = mid
        else:
            hi = mid
    return lo, resid(lo)[1]


def i_hi_loop(v0, esr):
    return v0/(esr + R_LOOP_GMIN)


# =============================================================== 2. R_RET (per-layer return) and the reference offset delta
R_RET = dict(nom=15.0, tol=0.01, p=1.0)
R_RET_MAX = R_RET["nom"]*(1 + R_RET["tol"])
R_RET_MIN = R_RET["nom"]*(1 - R_RET["tol"])
P_RET_BRIDGE = R.CELL_VMAX**2/R_RET_MIN        # a CELL+_x -> CELL-_x short (cell-sourced) dissipates in R_RET only
P_FAULT_LIM = 1.78                             # lead bound for any single short off a raw cell net [W]
# =============================================================== 3. SC_A: TLV3011B on VDD_A, internal REF_A, senses the R_LIM pair
TLV3011 = dict(ref=Q.CMP["ref"], vio=Q.CMP["vos"], vhys=5e-3, tpd=30e-6, iq=5e-6)   # vhys/tpd at small overdrive [E, X-SCA]
SCA = dict(r_p=49.9e3, r_pd=200e3, r_n=49.9e3, tol=1e-3, tol_ref=1e-2, c=100e-12, c_tol=0.05)
E96 = [100, 102, 105, 107, 110, 113, 115, 118, 121, 124, 127, 130, 133, 137, 140, 143, 147, 150, 154, 158, 162, 165, 169, 174,
       178, 182, 187, 191, 196, 200, 205, 210, 215, 221, 226, 232, 237, 243, 249, 255, 261, 267, 274, 280, 287, 294, 301, 309,
       316, 324, 332, 340, 348, 357, 365, 374, 383, 392, 402, 412, 422, 432, 442, 453, 464, 475, 487, 499, 511, 523, 536, 549,
       562, 576, 590, 604, 619, 634, 649, 665, 681, 698, 715, 732, 750, 768, 787, 806, 825, 845, 866, 887, 909, 931, 953, 976]


def e96_near(x):
    dec = 10**math.floor(math.log10(x))
    return min((v*dec/100 for v in E96 + [1000]), key=lambda r: abs(r - x))


def e96_desc(hi, lo):
    out = []
    for d in range(7, 3, -1):
        for v in reversed(E96):
            r = v*10**(d - 2)
            if lo <= r <= hi:
                out.append(r)
    return out


def sca_corners(x, a, net=None):
    """All tolerance corners of the SC_A front end [C]: yields (kn, ks, rr). net overrides nominal values (fault rows)."""
    n = {**SCA, "x": x, "a": a, **(net or {})}
    t, tr = n["tol"], n["tol_ref"]
    for s in itertools.product((-1, 1), repeat=5):
        rp, rpd, rn, ra = (n["r_p"]*(1 + s[0]*t), n["r_pd"]*(1 + s[1]*t), n["r_n"]*(1 + s[2]*t), n["a"]*(1 + s[3]*t))
        rx = n["x"]*(1 + s[4]*tr)
        kn = rpd/(rp + rpd) if rp < 1e14 else 0.0
        g = 1/rn + 1/ra + 1/rx
        yield kn, (1/rn)/g, (1/rx)/g


def sca_band(x, a, dmax, net=None):
    """Trip minimum (never trips below) and guaranteed trip I_gA (always trips above, x 1.1) [C].
    pin = I (kn (Rsh + 2 Rl) - ks Rsh) + (ks - kn) delta; IN+ - IN- threshold = rr REF + VIO."""
    tmin, tmax = INF, 0.0
    for kn, ks, rr in sca_corners(x, a, net):
        for rsh, rl in ((R_SH_MIN, R_LIM_MIN), (R_SH_MIN, R_LIM_MAX), (R_SH_MAX, R_LIM_MIN), (R_SH_MAX, R_LIM_MAX)):
            den = kn*(rsh + 2*rl) - ks*rsh
            if den <= 0:
                return INF, INF          # IN- never exceeds IN+ on current: blind
            lo = (rr*TLV3011["ref"][0] - TLV3011["vio"] - max(0.0, ks - kn)*dmax)/den
            hi = (rr*TLV3011["ref"][2] + TLV3011["vio"] + TLV3011["vhys"] + max(0.0, kn - ks)*dmax)/den
            tmin, tmax = min(tmin, lo), max(tmax, hi)
    return tmin, 1.1*tmax


def sca_pick(dmax):
    for x in e96_desc(10e6, 100e3):
        a_ideal = 1/(1/SCA["r_pd"] - 1/x) if x > SCA["r_pd"] else None
        if a_ideal is None:
            continue
        a = e96_near(a_ideal)
        tmin, ig = sca_band(x, a, dmax)
        if tmin >= I_PEAK_8:
            return x, a, tmin, ig
    raise RuntimeError("no SC_A reference")


def sca_tau(x, a):
    rp = 1/(1/SCA["r_p"] + 1/SCA["r_pd"])
    rn = 1/(1/SCA["r_n"] + 1/a + 1/x)
    return SCA["c"]*(1 + SCA["c_tol"])*1.01*(rp + rn)


def sc_resp(i, ig, tau, tpd):
    """Response bound to a current step i >= I_g [C]: filter to the threshold max (r = 1.1 i / I_g), tpd, latch, AUP/gate."""
    r = 1.1*i/ig
    if r <= 1.0:
        return INF
    return tau*math.log(r/(r - 1)) + tpd + T_LATCH + T_GATE


# =============================================================== 4. SC_B: TLV7041 on VDD_B, R_SH sense, REF from U_CMP
SCB = dict(r1=1.0e6, c=100e-12, c_tol=0.05, rt=1.0e6, tol=0.01, vio=C.SC["vio"] + 3e-3, vhys=C.SC["vhys"], tpd=C.SC["tpd"])


def scb_band(rb, dmax):
    k_lo = rb*(1 - SCB["tol"])/(rb*(1 - SCB["tol"]) + SCB["rt"]*(1 + SCB["tol"]))
    k_hi = rb*(1 + SCB["tol"])/(rb*(1 + SCB["tol"]) + SCB["rt"]*(1 - SCB["tol"]))
    tmin = (k_lo*Q.CMP["ref"][0] - SCB["vio"])/R_SH_MAX
    ig = 1.1*(k_hi*Q.CMP["ref"][2] + SCB["vio"] + SCB["vhys"] + dmax)/R_SH_MIN
    return tmin, ig, (k_lo, k_hi)


def scb_pick(dmax):
    for rb in reversed(e96_desc(1e6, 10e3)):
        tmin, ig, k = scb_band(rb, dmax)
        if tmin >= I_PEAK_8:
            return rb, tmin, ig, k
    raise RuntimeError("no SC_B reference")


SCB_TAU = SCB["r1"]*1.01*SCB["c"]*(1 + SCB["c_tol"])

# =============================================================== 5. latches, POR and CLK (blocker 5)
AUP74 = dict(icc=0.9e-6, tw=2e-9)                       # SN74AUP1G74 ICC max, /CLR pulse width min [S SCES601D]
AUP17 = {1.65: ((0.91, 1.29), (0.47, 0.84), 0.27), 2.3: ((1.37, 1.77), (0.69, 1.04), 0.53),
         3.0: ((1.88, 2.29), (0.88, 1.24), 0.79)}       # VT+, VT-, dVT min, -40..85 C [S SCES579J 6.5]
AUP17_ICC = 0.9e-6
POR = dict(r=2.2e6, c=10e-6, c_eff_min=10e-6*0.9*0.50*0.95, c_eff_max=10e-6*1.1, vf_min=0.24)   # 10d: 4.7 -> 10 uF (ratio >= 2); DC bias 0.50 as C_CK
CK = dict(r=220e3, c=10e-6, c_min=10e-6*0.9*0.50*0.95, c_max=10e-6*1.1, rtol=0.01)


def por_hold(vdd_):
    """/CLR_A held below VIL at power-up [C]: POR_A charged by R_PORA and R_puT_A (via D_PORA) in parallel; TRIP_A <= POR_A +
    VF; hold until POR_A = VIL(1.8 V) - VF min."""
    rp = 1/(1/(POR["r"]*0.99) + 1/(C.R_PU_T*0.99))
    tau = rp*POR["c_eff_min"]
    vt = C.aup_vil(1.8) - POR["vf_min"]
    return tau*math.log(vdd_/(vdd_ - vt)), tau


def vdd_ramp(v_cell):
    """VDD_A ramp at first connection: R_VDD 1 k +1 % into C_VDD 10 uF + C_LDO 1 uF (+10 %) to 1.8 V [C]."""
    tau = 1.01e3*12.1e-6
    vf = v_cell - C.VF_FEED
    return tau*math.log(vf/(vf - 1.8)) if vf > 1.8 else INF


def ck_tmin():
    """Shortest interval between two registered CLK rising edges [C]: CK_RC must fall from >= VT+ to <= VT- through
    (R_CK + R_OD) and rise back through R_CK; thresholds constrained by the guaranteed hysteresis min. Rows of the sheet;
    VCC between rows [E]."""
    out = []
    for vcc, (vtp, vtn, dvt) in AUP17.items():
        for v in ([vcc, VDD_HI] if vcc == 3.0 else [vcc]):
            best = INF
            for k in range(101):
                tp = vtp[0] + (vtp[1] - vtp[0])*k/100
                tn = min(vtn[1], tp - dvt)
                if tn < vtn[0]:
                    continue
                dv = 0.5e-6*CK["r"]*1.01          # AUP II 0.5 uA through R_CK narrows the seen hysteresis
                tp, tn = tp - dv, tn + dv
                tf = (CK["r"] + C.R_OD)*(1 - CK["rtol"])*CK["c_min"]*math.log(tp/tn)
                tr = CK["r"]*(1 - CK["rtol"])*CK["c_min"]*math.log((v - tn)/(v - tp))
                best = min(best, tf + tr)
            first = CK["r"]*(1 + CK["rtol"])*CK["c_max"]*math.log(v/(v - vtp[1]))
            out.append((vcc, v, best, first))
    return out


CKT = ck_tmin()
T_MIN_RESET = min(x[2] for x in CKT)
T_FIRST_MAX = max(x[3] for x in CKT)

# =============================================================== 6. hold-up load, quiescent and the return offset delta
X_SCA = A_SCA = None


def i_hold10d(x, a, rb):
    va = C._base + TLV3011["iq"] + TLV3011["ref"][2]/((x + 1/(1/SCA["r_n"] + 1/a))*0.99) \
        + VDD_HI/((C.R_LG + 220e3)*0.99) + VDD_HI/(1e6*0.99) + VDD_HI/(C.R_OD*0.99) + VDD_HI/(CK["r"]*0.99) \
        + AUP74["icc"] + AUP17_ICC + VDD_HI/(POR["r"]*0.99)
    vb = C._base + 0.79e-6 + 5e-6 + 1.3e-6 + C.SC["icc"] + Q.CMP["ref"][2]/((SCB["rt"] + rb)*0.99) + AUP74["icc"] \
        + AUP17_ICC + VDD_HI/(CK["r"]*0.99)
    return {"A": va, "B": vb}


def delta(layer, ih):
    """Highest CELL-_x above CELL-_T [C]: hold-state draw x R_RET max + one TMP390 conversion (135 uA, 0.65 ms) filtered by the
    sense node (window: INA RC; OC: TAU min) -- static part exact, pulse part as average over the filter."""
    stat = ih[layer]*R_RET_MAX
    tau_w = R.r_thev_a(LA if layer == "A" else LB)*0.99*C.C_INA*0.95
    pulse_w = 135e-6*R_RET_MAX*min(1.0, 0.65e-3/tau_w)
    pulse_oc = 135e-6*R_RET_MAX*min(1.0, 0.65e-3/Q.TAU[0])
    return dict(w=stat + pulse_w, oc=stat + pulse_oc, sc=stat + 135e-6*R_RET_MAX)


def setup():
    """Pick SC_A / SC_B references with the delta they see; iterate once (delta depends on the reference current)."""
    g = globals()
    ih = i_hold10d(800e3, 266e3, 100e3)
    for _ in range(3):
        da, db = delta("A", ih), delta("B", ih)
        x, a, tmin_a, ig_a = sca_pick(da["sc"])
        rb, tmin_b, ig_b, k_b = scb_pick(db["sc"])
        ih = i_hold10d(x, a, rb)
    g.update(X_SCA=x, A_SCA=a, TMIN_A=tmin_a, IG_A=ig_a, RB_SCB=rb, TMIN_B=tmin_b, IG_B=ig_b, K_SCB=k_b, I_HOLD10D=ih,
             DA=delta("A", ih), DB=delta("B", ih), TAU_A=sca_tau(x, a))
    # Normal (no grant) hold-state draw: the override chain (Q_LP drive into R_LG + R_LS, R_OD, the CK RC charge) draws
    # nothing while OVR is low. delta keeps the worst (override) draw.
    g["I_HOLD_N"] = {"A": ih["A"] - VDD_HI/((C.R_LG + 220e3)*0.99) - VDD_HI/(C.R_OD*0.99) - VDD_HI/(CK["r"]*0.99),
                     "B": ih["B"] - VDD_HI/(CK["r"]*0.99)}
    C.I_HOLD = ih                      # C.vdd_hold / vdd_hold_short read the module global


setup()
SC_TRIP_MIN = min(TMIN_A, TMIN_B)

LEAK_DROP = ("TLV7041 SC_A ICC", "SC_A reference divider at VDD_A max", "SC_B reference divider at VDD_B max (10c)")
LEAK_ADD10D = [
    ("TLV3011B SC_A IQ (replaces TLV7041 SC_A)", TLV3011["iq"], "S TLV3011B IQ max (as U_CMP, store_r10a CMP)"),
    ("SC_A IN+ reference current REF_A / (X + a || r_n)", TLV3011["ref"][2]/((X_SCA + 1/(1/SCA["r_n"] + 1/A_SCA))*0.99), "C"),
    ("SC_B reference divider from REF_B (1 M + R_REFbB)", Q.CMP["ref"][2]/((SCB["rt"] + RB_SCB)*0.99), "C"),
    ("SN74AUP1G74 x 2 ICC", 2*AUP74["icc"], "S SCES601D"),
    ("SN74AUP1G17 x 2 ICC", 2*AUP17_ICC, "S SCES579J"),
    ("R_PORA 2.2 M (POR_A at VDD_A)", 0.0, "C: no current once C_PORA is charged"),
    ("R_CKA / R_CKB + R_OD at rest (OVR_A low)", 0.0, "C: CK_RC at 0 with no grant"),
]
C_FB_OLD = Q.C_FB_LEAK
LEAK = C.LEAK - sum(v for n, v, s in C.LEAK_ADD if n in LEAK_DROP) - C_FB_OLD + sum(x[1] for x in LEAK_ADD10D)

# =============================================================== 7. OC (layer B), now latched: band with delta, trip time
Q.C_FB_LEAK = 0.0                      # C_FB removed: no coupling leak onto IN+
Q.OC = Q.oc_band()
_oc_lo, _oc_hi = Q.OC["i_trip"]
Q.OC["i_trip"] = (_oc_lo, _oc_hi + DB["oc"]/R_SH_MIN)


def oc_fault_latched(rf, c, esr, v0, t_end=1800.0, uv=None):
    """Session fault at PACK+ through R_f with the OC latch [C]: on for trip_time(I), off until the next registered grant edge
    (>= T_MIN_RESET; firmware may re-grant at most that often). Below the trip max the fault conducts until the terminal
    reaches UV_B min (then UV_B latches B)."""
    uv = BB["uv"][0] if uv is None else uv
    v, t, e, n, e_pulse_max, p_sub_max = v0, 0.0, 0.0, 0, 0.0, 0.0
    toff = T_MIN_RESET
    while t < t_end:
        rt = esr + r_path10d(max(v, 2.0)) + rf
        i = v/rt
        tt = Q.trip_time(i)
        if tt < INF:
            if v < uv:
                break
            ep = i*i*rf*tt
            e += ep
            e_pulse_max = max(e_pulse_max, ep)
            v -= i*tt/c
            t += tt + toff
            n += 1
        else:
            if v - i*esr < uv:
                break
            p_sub_max = max(p_sub_max, i*i*rf)
            e += i*i*rf
            v -= i/c
            t += 1.0
    p_pulse_mean = e_pulse_max/(Q.trip_time(v0/(esr + r_path10d(max(v0, 2.0)) + rf)) + toff) if n else 0.0
    return dict(e=e, n=n, p_sub=p_sub_max, p_pulse_mean=p_pulse_mean, p_mean=e/max(t, 1e-9))

# =============================================================== 8. conservative clearing envelope (blocker 2)
DTJ_LIM = C.DTJ_LIM
_ILO = {}


def ilo(v0, esr):
    k = (round(v0, 9), round(esr, 9))
    if k not in _ILO:
        _ILO[k] = i_lo_deg(v0, esr)
    return _ILO[k]


RJA_SS = 75.0             # AON5820 R_thJA steady max, per package [S datasheet; board copper below the sheet's pad: X-THERM]
K_HOT_SS = C.FET["hot125"]/AO["hot"]   # r_fet_lo is at 50 C (x1.15); a sustained state is bounded at 125 C (x1.47) [S Fig. 4]
K_SPLIT = (1.05, 1.1, 1.2, 1.35, 1.5, 2.0, 3.0, 5.0)


def layer_sense(layer):
    return (IG_A, TAU_A, TLV3011["tpd"], "SC_A") if layer == "A" else (IG_B, SCB_TAU, SCB["tpd"], "SC_B")


def hold_load(ovr):
    C.I_HOLD = I_HOLD10D if ovr else I_HOLD_N


# Current boundaries for the sub-interval split: one global log grid (shared by every point so fet_chain caches), plus the
# guaranteed-trip currents so an interval never straddles one.
I_GRID = sorted([0.2*(400.0/0.2)**(k/159) for k in range(160)])


def i_bounds(i_lo, i_hi, layer):
    th = [IG_A/1.1] if layer == "A" else [IG_B/1.1, Q.OC["i_trip"][1]]
    pts = {i_lo, i_hi} | {x for x in I_GRID + th if i_lo < x < i_hi}
    return sorted(pts)


def t_mech(layer, a):
    """Guaranteed latched clearing time of one layer acting alone for any actual current >= a [C]: a mechanism counts only if
    its guaranteed-trip current is below a; its time is evaluated at a (slowest current of the interval). INF = none."""
    ts = []
    if layer == "A":
        if a >= IG_A/1.1*(1 - 1e-9):
            ts.append(("SC_A", sc_resp(a, IG_A, TAU_A, TLV3011["tpd"])))
    else:
        if a >= IG_B/1.1*(1 - 1e-9):
            ts.append(("SC_B", sc_resp(a, IG_B, SCB_TAU, SCB["tpd"])))
        if a >= Q.OC["i_trip"][1]*(1 - 1e-9):
            ts.append(("OC", Q.trip_time(a) + T_LATCH))
    return min(ts, key=lambda x: x[1]) if ts else ("sustained", INF)


def p_pkg(v0, esr, b, sustained):
    """Highest power in one FET package for any actual current <= b [C]: b^2 x (r1 + r2) with every gate degraded at b (hot:
    x1.47/1.15 if sustained); if a FET can be at or below V_th max at b (linear), the package drop is bounded only by the
    terminal: v0 x b. Never above max-power-transfer v0^2/(4(ESR + R_loop,gmin))."""
    rb1, rb2, ra1, ra2, g = fet_chain(v0, b)
    if INF in (rb1, rb2, ra1, ra2):
        p, lin = v0*b, True
    else:
        p, lin = b*b*max(rb1 + rb2, ra1 + ra2)*(K_HOT_SS if sustained else 1.0), False
    return min(p, v0*v0/(4*(esr + R_LOOP_GMIN))), lin


def hold_at(layer, v0, esr, b):
    """VDD_x hold for any actual current <= b [C]: the terminal stays >= max(v0 - b ESR, the loop-min divider floor)."""
    term = max(v0 - b*esr, v0*R_LOOP_GMIN/(esr + R_LOOP_GMIN))
    if term - C.VF_FEED - C.R_FEED*C.I_HOLD[layer] >= C.V_FUNC + C.LDO33["drop"]:
        return INF
    return C.vdd_hold(layer, v0)


def interval_eval(layer, a, b, vps, esrs):
    """One current sub-interval [a, b] at a set of (v0, ESR) corners [C]: time at a, power/energy at b, hold at the worst."""
    how, t = t_mech(layer, a)
    sus = t == INF
    p, lin = 0.0, False
    for v0 in vps:
        for esr in esrs:
            p_, l_ = p_pkg(v0, esr, b, sus)
            if p_ > p:
                p, lin = p_, l_
    if sus:
        return dict(how=how, t=INF, p=p, lin=lin, hold=INF, dtj=p*RJA_SS, e=0.0,
                    ok=p*RJA_SS <= DTJ_LIM)
    hold = min(hold_at(layer, v0, esr, b) for v0 in vps for esr in esrs)
    dtj = min(C.fet_dtj10c(p, t + C.T_SW), p*RJA_SS)
    e = b*b*R_LIM_MAX*t
    return dict(how=how, t=t, p=p, lin=lin, hold=hold, dtj=dtj, e=e, ok=hold >= t and dtj <= DTJ_LIM)


def sweep(layer, i_lo, i_hi, vps, esrs):
    bs = i_bounds(i_lo, i_hi, layer)
    worst = dict(ok=True, dtj=0.0, t=0.0, e=0.0, slack=INF, how=set(), fail=None, sus_p=0.0, sus_i=0.0, lin=False)
    for a, b in zip(bs[:-1], bs[1:]):
        r = interval_eval(layer, a, b, vps, esrs)
        worst["how"].add(r["how"])
        worst["dtj"] = max(worst["dtj"], r["dtj"])
        worst["e"] = max(worst["e"], r["e"])
        worst["lin"] |= r["lin"]
        if r["t"] < INF:
            worst["t"] = max(worst["t"], r["t"])
            worst["slack"] = min(worst["slack"], r["hold"] - r["t"])
        else:
            worst["sus_p"] = max(worst["sus_p"], r["p"])
            worst["sus_i"] = max(worst["sus_i"], b)
        if not r["ok"] and worst["fail"] is None:
            worst["ok"] = False
            worst["fail"] = (a, b, r)
        elif not r["ok"]:
            worst["ok"] = False
            if r["dtj"] > worst["fail"][2]["dtj"]:
                worst["fail"] = (a, b, r)
    return worst


def point(layer, v0, esr, ovr=False):
    uv_min = BA["uv"][0] if layer == "A" else BB["uv"][0]
    if not ovr and v0 < uv_min:
        return dict(how="pre-off", ok=True, i_lo=0.0, i_hi=0.0, g=INF, w=None)
    hold_load(ovr)
    i_lo, g = ilo(v0, esr)
    i_hi = i_hi_loop(v0, esr)
    w = sweep(layer, i_lo, i_hi, (v0,), (esr,))
    return dict(how=" + ".join(sorted(w["how"])), ok=w["ok"], i_lo=i_lo, i_hi=i_hi, g=g, w=w)


def scan(layer, n_esr, n_v, ovr=False):
    """Sampled grid and the continuous cell bound [C]. The actual current is unknown inside [i_lo, i_hi]; it is split into
    sub-intervals [a, b] (global log grid + every guaranteed-trip current); in each, the clearing time is the guaranteed time
    at a (lowest current: the lead's rule applied per interval), the package power the bound at b (highest current, linear
    FET -> v0 x b, capped by max-power-transfer), held for the whole time. Cell bound: [min i_lo, max i_hi] over the 4
    corners, power at the worst corner, hold at the worst corner (monotone in v0, ESR)."""
    v_lo = 2.20 if ovr else (BA["uv"][0] if layer == "A" else BB["uv"][0])
    vs = [v_lo + (V_SHORT_MAX - v_lo)*k/(n_v - 1) for k in range(n_v)]
    es = [ESR_EOL0*k/(n_esr - 1) for k in range(n_esr)]
    grid = {(i, j): point(layer, vs[j], es[i], ovr) for i in range(n_esr) for j in range(n_v)}
    res = dict(n=len(grid), fail=[], how=set(), dtj=0.0, t=0.0, e=0.0, slack=INF, cell_fail=[], cell_n=0, gmin=INF,
               sus=0, p_sus=0.0, i_sus=0.0, lin=0, v_fail=(INF, 0.0))
    for (i, j), r in grid.items():
        res["how"].add(r["how"])
        if r["how"] == "pre-off":
            continue
        w = r["w"]
        res["gmin"] = min(res["gmin"], r["g"])
        for kk in ("dtj", "t", "e"):
            res[kk] = max(res[kk], w[kk])
        res["slack"] = min(res["slack"], w["slack"])
        res["lin"] += 1 if w["lin"] else 0
        if w["sus_i"] > 0:
            res["sus"] += 1
            res["p_sus"] = max(res["p_sus"], w["sus_p"])
            res["i_sus"] = max(res["i_sus"], w["sus_i"])
        if not r["ok"]:
            a, b, ri = w["fail"]
            res["fail"].append((es[i], vs[j], a, b, ri))
            res["v_fail"] = (min(res["v_fail"][0], vs[j]), max(res["v_fail"][1], vs[j]))
    hold_load(ovr)
    for i in range(n_esr - 1):
        for j in range(n_v - 1):
            res["cell_n"] += 1
            cs = [grid[(i + a_, j + b_)] for a_ in (0, 1) for b_ in (0, 1)]
            act = [c for c in cs if c["how"] != "pre-off"]
            if not act:
                continue
            vps = (vs[j], vs[j + 1])
            esrs = (es[i], es[i + 1])
            w = sweep(layer, min(c["i_lo"] for c in act), max(c["i_hi"] for c in act), vps, esrs)
            res["cell_dtj"] = max(res.get("cell_dtj", 0.0), w["dtj"])
            res["cell_e"] = max(res.get("cell_e", 0.0), w["e"])
            if not w["ok"]:
                a, b, ri = w["fail"]
                res["cell_fail"].append((es[i], vs[j], a, b, ri))
    hold_load(False)
    return res


def reconcile_10c(n_esr=41, n_v=31):
    """The 10c 58.2 mJ figure clipped the current at 1.1 x the SC no-trip limit when SC was not guaranteed. Same 10c grid and
    10c times, current unclipped (intact loop) [C]."""
    e_clip, e_full, at = 0.0, 0.0, None
    for layer in ("A", "B"):
        uv_min = BA["uv"][0] if layer == "A" else BB["uv"][0]
        for ie in range(n_esr):
            esr = ESR_EOL0*ie/(n_esr - 1)
            for iv in range(n_v):
                v0 = uv_min + (V_SHORT_MAX - uv_min)*iv/(n_v - 1)
                how, t, hold, i_f, dtj, e_lim = C.layer_alone(layer, v0, esr)
                if t <= 0 or t == INF:
                    continue
                i_full = v0/(esr + R_LOOP_GMIN)
                e_clip = max(e_clip, e_lim)
                ef = i_full*i_full*R_LIM_MAX*t
                if ef > e_full:
                    e_full, at = ef, (layer, esr, v0, how, t)
    return e_clip, e_full, at


# =============================================================== 9. store-negative bridges (8 nodes, 10d order)
def bridge(i, j):
    byp = set(NEG_ELEM[i:j])
    lost = []
    if "DSG_A" in byp:
        lost.append("A discharge cut")
    if {"R_LIM1", "R_LIM2"} <= byp:
        lost.append("SC_A (sense)")
    elif byp & {"R_LIM1", "R_LIM2"}:
        lost.append("SC_A degraded (one R_LIM)")
    if "DSG_B" in byp:
        lost.append("B discharge cut")
    if "R_SH" in byp:
        lost.append("OC + SC_B (sense)")
    if "CHG_A" in byp:
        lost.append("A charge cut")
    if "CHG_B" in byp:
        lost.append("B charge cut")
    both = ({"DSG_A", "DSG_B"} <= byp) or ({"CHG_A", "CHG_B"} <= byp) or ({"R_LIM1", "R_LIM2"} <= byp)
    adj = j - i == 1
    return dict(a=NEG_NODES[i], b=NEG_NODES[j], byp=[e for e in NEG_ELEM if e in byp], lost=lost, both=both, adj=adj)


BRIDGES = [bridge(i, j) for i in range(len(NEG_NODES)) for j in range(i + 1, len(NEG_NODES))]

# =============================================================== 10. raw cell-terminal nets: pin whitelist and bounds (blocker 1)
V_OFF = 1.6        # worst GND / domain offset added to the cell for a cross-domain short [C, C.GND_OFF]
R_RB = 110e3       # readback / cross-domain series resistors, 1 %
R_RB_MIN = R_RB*0.99
R_FBG = 1.0e6      # Q_FB gate-source pull-up to V_PRE, 1 %
CELLP_PINS = [
    # pin, element, next element if this one is shorted (not credited), worst current path, W
    ("BT1.+", "cell", "—", "—", None),
    ("F1.1", "F1 (power path)", "TCO1 → PACK+ → both layers", "PACK+ short: §6 envelope, F1 not credited", None),
    ("R1_A.1", f"R1_A {LA['r1']/1e3:.0f} k", f"R2_A + R3_A ≥ {(LA['r2'] + LA['r3'])*0.999/1e3:.0f} k to CELL−_A",
     "CELL+ → CELL−_A", R.CELL_VMAX**2/((LA['r2'] + LA['r3'])*0.999)),
    ("R_UT_A1.1", "R_UT_A1 59.0 k", "R_UT_A2 59.0 k (−0.1 %) to NODE_UV_A, OUTA sink", "CELL+ → CELL−_A", R.CELL_VMAX**2/(59e3*0.999)),
    ("R1_B.1", f"R1_B {LB['r1']/1e3:.0f} k", f"R2_B + R3_B ≥ {(LB['r2'] + LB['r3'])*0.999/1e3:.0f} k to CELL−_B",
     "CELL+ → CELL−_B", R.CELL_VMAX**2/((LB['r2'] + LB['r3'])*0.999)),
    ("R_UT_B1.1", "R_UT_B1 59.0 k", "R_UT_B2 59.0 k to UVOC_B", "CELL+ → CELL−_B", R.CELL_VMAX**2/(59e3*0.999)),
    ("R_VDD_A.1", "R_VDD_A 1 k", "D_VDD_A → C_VDD_A / U_LDOA (no fault current without a second fault)", "LDO draw",
     R.CELL_VMAX*0.2e-3),
    ("R_VDD_B.1", "R_VDD_B 1 k", "D_VDD_B → C_VDD_B / U_LDOB", "LDO draw", R.CELL_VMAX*0.2e-3),
    ("R_Ct.1", "R_Ct 10 M readback top", "R_ser1 110 k into the reader clamp", "CELL+ → reader", (R.CELL_VMAX + V_OFF)**2/R_RB_MIN),
]
CELLN_PINS = [
    ("BT1.−", "cell", "—", "—", None),
    ("R_SH.1", "R_SH (power path)", "R_LIM1 + R_LIM2 + both pairs", "§6 (R_SH short row: SC_A intact)", None),
    ("R_RET_A.1", "R_RET_A 15 Ω 2512 1 W", "none needed: a CELL−_A ↔ CELL−_T path carries only layer A's draw", "copper CELL+ → CELL−_A (L10-5 excluded, bounded anyway)", P_RET_BRIDGE),
    ("R_RET_B.1", "R_RET_B 15 Ω 2512 1 W", "as R_RET_A", "copper CELL+ → CELL−_B", P_RET_BRIDGE),
    ("R_ser2a.1", "R_ser2a 110 k readback", "R_ser2b 110 k", "CELL−_T → reader (GND domain)", (R.CELL_VMAX + V_OFF)**2/R_RB_MIN),
]
JOINS = [
    ("CELL+_T → PACK+", "F1 + TCO1", "power path; PACK+ shorts per §6"),
    ("CELL−_T → GND", "R_SH, R_LIM1, R_LIM2, pair B, pair A", "power path"),
    ("CELL−_T → CELL−_A", "R_RET_A 15 Ω", "layer A reference; δ_A"),
    ("CELL−_T → CELL−_B", "R_RET_B 15 Ω", "layer B reference; δ_B"),
    ("CELL−_T → RB_IN2", "R_ser2a + R_ser2b 2 × 110 k", "readback (reader domain)"),
    ("OVR_A (A) → CK_RC_B (B)", "R_CKB 220 k", "the only A → B signal join (reset edge)"),
    ("OVR (GND) → OVR_A (A)", "R_BLS + Q_LS + R_LS1 + R_LS2 + Q_LP", "L10-4 crossing (override)"),
    ("HB (B) → QFN_G… Q_FB (V_PRE)", "Q_FN gate + R_QFD 110 k", "L10-4 crossing (TMP_B charger cut)"),
    ("P (store) → P_S → RB_IN3", "R_Pt 10 M / R_Pb, R_ser3 110 k", "readback"),
]


def qfn_margins():
    """Q_FN (source CELL-_B) / Q_FB (source V_PRE) [C]. V_SG(Q_FB) = (V_PRE - V(CELL-_B above GND)) x R_FBG/(R_FBG + R_QFD)."""
    off_rst = Q.VF_SCH + I_CHG_MAX*(R_SH_MAX + 2*R_LIM_MAX + 3*R.r_fet1(1.8) + R_RET_MAX*0.0) + DB["w"]
    rows = []
    for lab, off in (("normal charge (I_SET max × path)", I_CHG_MAX*C.r_chg10b(3.0)), ("restart (SS14 + 3 FETs)", off_rst),
                     ("override failed: two diodes (fault case)", -C.GND_OFF[0])):
        v_sg = (S.V_PRE_LO - I_CHG_MAX*Q.R_QFB - off)*R_FBG*0.99/(R_FBG*0.99 + R_RB*1.01)
        rows.append((lab, off, v_sg))
    return rows


I_CHG_MAX = C.I_CHG_MAX

# =============================================================== 11. FMEA parts (one row per part): 10c rows edited for 10d
KEPT = C.KEPT
DROP10D = {"U_SC", "R_SCN", "R_SCG1", "R_SCG2", "R_SCC", "C_SC", "R_REFt", "R_REFb", "R_SCB2", "C_FB", "R_FBS", "R_ser2",
           "R_Mt", "R_Mb"}
REPL10D, NEW10D = {}, []


def RP(block, refs, part, fault, a, b, out, new=False):
    for ref in refs.split(","):
        row = (ref.strip(), part, block, fault, a, b, out)
        (NEW10D.append(row) if new else REPL10D.__setitem__(ref.strip(), row))


LATCH_A = "U_LA latched off until a registered grant edge with /CLR_A high"
# ---- layer A: replaced text
RP("Layer A", "U_GA", "SN74AUP1G3208: DSG_A = (NODE_UV_A OR OVR_A) AND QL_A", "out stuck high / low / VCC open",
   "UV_A, TMP_A, SC_A discharge cut lost / A off / VDD 0: gates via 10 M → off", "intact", "H2/H3/H4 by layer B; safe")
RP("Layer A", "Q_T_A", "DMG1013T charge block (source VDD_A, gate QL_A, drain QMA_G)", "D-S short / open",
   "Q_M_A always on: CHG_A off (charge lost) / U_LA low no longer blocks charge: TMP_A/SC_A charge cut lost (OV_A kept)",
   "intact", "safe / hot charge by TMP_B → Q_FB, TCO2, NTC hot (/CE)")
RP("Layer A", "R_puT_A", "220 k TRIP_A pull-up (/CLR_A)", "open / short",
   "TRIP_A floats: the open-drain pulls still clear U_LA; a floating-low /CLR_A keeps A off / TRIP_A tied to VDD_A: TMP_A and "
   "SC_A cannot clear U_LA: TMP_A, SC_A lost", "intact", "safe / H3, H4 by layer B")
RP("Layer A", "Q_M_A", "DMG1012T CHG_A clamp (source GND)", "D-S short / open",
   "CHG_A off (charge lost) / OV_A and the latch charge block lost", "intact", "safe / H1 by OV_B; hot charge by TMP_B → Q_FB, TCO2")
RP("Layer A", "R_gM_A", "1 M Q_M_A gate pull-down (to GND, power-path gate drive)", "open / short",
   "Q_M_A gate floats / Q_M_A never on: OV_A and the latch charge block lost", "intact", "H1 by OV_B; TMP_B, TCO2")
RP("Layer A", "R_OD", "15 k OVR_A pull-down (10d: was 100 k)", "open / short",
   "OVR_A floats when Q_LP off (CK loads pull it down slowly; override may linger, ANDed with QL_A) / override never",
   "intact", "H2 by UV_B / safe")
RP("Layer A", "R_LS1, R_LS2", "110 k level-shift series pair QLS_C → RLS_M → QLP_G (L10-4)", "open / short",
   "override never / the other 110 k keeps ≥ 108.9 k between the domains", "intact", "safe / none")
RP("Layer A", "Q_A", "AON5820 dual common-drain DFN 2×5 (DSG_A S1 = M, CHG_A S2 = GND)", "D-S short / G-S short / open / pin bridge (§2)",
   "that cut lost / FET off / open", "intact", "H1/H2/H3 by layer B (OC, SC_B, UV_B, OV_B, TMP_B); open = store lost")
# ---- layer A: new
RP("Layer A", "U_SC", "TLV3011BIDBVR SC_A (R_LIM pair sense, internal REF_A, open-drain → TRIP_A)", "out stuck Hi-Z / low / VCC open",
   "SC_A lost (A keeps TMP_A; UV_A not credited) / A latched off / Hi-Z: SC_A lost", "intact", "H3 by layer B (OC, SC_B, UV_B); safe", new=True)
RP("Layer A", "R_SAP", "49.9 k 0.1 % SC_A IN− top from P", "open / short", "IN− = 0: SC_A blind / IN− = V_P': trip min ×0.8 "
   "(≈ 0.9 A: nuisance A-off on #8 peaks, safe)", "intact", "H3 by layer B / safe", new=True)
RP("Layer A", "R_SAPD", "200 k 0.1 % SC_A IN− bottom", "open / short", "IN− = V_P' (as R_SAP short) / IN− = 0: SC_A blind",
   "intact", "safe / H3 by layer B", new=True)
RP("Layer A", "R_SAN", "49.9 k 0.1 % SC_A IN+ from N", "open / short", "IN+ loses V_N: SC_A degraded (guaranteed only above "
   "the §3 fault-table I_g) / IN+ = V_N: REF term lost, trips at ≈ any current (A off)", "intact",
   "H3 by layer B / safe", new=True)
RP("Layer A", "R_SAND", f"E96 0.1 % SC_A IN+ bottom", "open / short", "ks rises: trip min rises (SC_A slower; §3 fault table) / "
   "IN+ = 0: trips on any current (A off)", "intact", "H3 by layer B / safe", new=True)
RP("Layer A", "R_SREF", f"E96 1 % SC_A reference from REF_A", "open / short", "rr = 0: trips at VIO (A off) / IN+ = REF: SC_A blind",
   "intact", "safe / H3 by layer B", new=True)
RP("Layer A", "C_SCA", "100 pF C0G across SC_A inputs", "short / open", "SC_A blind / unfiltered: nuisance trips (A off)",
   "intact", "H3 by layer B / safe", new=True)
RP("Layer A", "U_LA", "SN74AUP1G74 latch A (D = /PRE = VDD_A, /CLR = TRIP_A, CLK = CLK_A)", "Q stuck high / low / VCC open",
   "TMP_A, SC_A discharge and charge cuts lost (UV_A, OV_A kept) / A off / VDD 0 → A off", "intact",
   "H3, H4 by layer B / safe / safe", new=True)
RP("Layer A", "R_PORA", "2.2 M POR_A charge", "open / short", "POR via R_puT_A only (hold shorter, ≥ ramp: §5) / POR lost: "
   "power-up state random = one reset", "intact", "safe / safe (one reset)", new=True)
RP("Layer A", "C_PORA", "10 µF X7R 0805 POR_A (10d: 4.7 → 10 µF for the ≥ 2 POR ratio)", "short / open", "TRIP_A clamped at VF: A latched off / POR lost (one reset)",
   "intact", "safe / safe", new=True)
RP("Layer A", "D_PORA", "BAT54 TRIP_A → POR_A", "short / open", "TRIP_A tied to C_PORA: TMP_A/SC_A pull-down slowed (sink "
   "discharges 10 µF: SC_A response slowed by ms [E]) / POR lost (one reset)", "intact", "H3 by layer B (slower A) / safe", new=True)
RP("Layer A", "U_CKA", "SN74AUP1G17 Schmitt (CLK_A)", "out stuck / VCC open / oscillating (not credible without feedback)",
   "no reset: A stays latched (safe) / no reset", "intact", "safe; restart by layer B path + service", new=True)
RP("Layer A", "R_CKA", "220 k CLK_A rate limit", "open / short", "no reset (A latched) / rate limit lost: resets follow OVR_A "
   "(firmware rate limit only)", "intact", "safe / H3 retry by layer B latch (own RC)", new=True)
RP("Layer A", "C_CKA", "10 µF X7R CLK_A rate limit", "short / open", "no reset / rate limit lost (as R_CKA short)", "intact",
   "safe / H3 retry by layer B", new=True)
RP("Layer A", "R_RET_A", "15 Ω 1 % 2512 1 W CELL−_T → CELL−_A", "open / short", "A reference floats: A rail collapses → A off / δ_A = 0 (better)",
   "intact", "safe / none", new=True)
# ---- layer B: replaced text
RP("Layer B", "U_GB", "SN74AUP1G08: DSG_B = QL_B AND HB", "out stuck high / low / VCC open", "intact",
   "UV_B, OC, SC_B, TMP_B lost / B off / gates via 10 M → off", "H2, H3, H4 by layer A (SC_A, TMP_A; UV_A uncredited for shorts); safe")
RP("Layer B", "D_SB", "SS14 across DSG_B (anode P, cathode D_B)", "short / open", "intact",
   "DSG_B bypassed in discharge: B discharge cut lost / restart via DSG_B body diode (VSD ≤ 1.0 V)", "H2, H3, H4 by layer A; restart degraded")
RP("Layer B", "Q_B", "AON5820 dual common-drain DFN 2×5 (DSG_B S1 = P, CHG_B S2 = M)", "D-S short / G-S short / open / pin bridge (§2)",
   "intact", "that cut lost / off / open", "H1/H2/H3 by layer A; open = store lost")
RP("Layer B", "R_LIM1, R_LIM2", "WSL2512R0300FEA 30 mΩ 1 % 1 W, N → L_M → P: SC_A sense element and pulse limiter",
   "short / open / drift", "one short: SC_A trip rises ≈ 2× (still ≤ I_gA degraded, §3 fault table; D-RLIM) / open: store lost",
   "intact", "degraded SC_A (layer B intact) / safe / ±1 %")
RP("Layer B", "Q_FN", "DMG1012T TMP_B charger cut (gate HB, source CELL−_B, drain QFN_D)", "D-S short / open / G-S short",
   "intact", "Q_FB always on (TMP_B charger cut lost) / Q_FB never on (charge lost) / as open",
   "hot charge by TCO2, NTC (/CE), TMP_A → U_LA → CHG_A / safe")
RP("Layer B", "U_SCB", "TLV7041DCKR SC_B (R_SH sense, REF from U_CMP, open-drain → UVOC_B = /CLR_B)", "out stuck Hi-Z / low / VCC open",
   "intact", "SC_B lost (OC, UV_B kept) / B latched off / SC_B lost", "H3 by SC_A; safe")
RP("Layer B", "R_SCB1", "1 M SC_B IN− from N", "open / short", "intact", "IN− floats (C_SCB holds 0): SC_B blind / unfiltered "
   "(τ → 0): faster, nuisance on ns edges (B off)", "H3 by SC_A / safe")
RP("Layer B", "R_REFtB", "1 M SC_B reference top from REF_B", "open / short", "intact",
   "IN+ = 0: trips at any current (B off) / IN+ = REF: SC_B blind", "safe / H3 by SC_A")
RP("Layer B", "R_REFbB", "E96 1 % SC_B reference bottom", "open / short", "intact", "IN+ = REF: SC_B blind / IN+ = 0: B off",
   "H3 by SC_A / safe")
RP("Layer B", "C_SCB", "100 pF C0G SC_B filter to CELL−_B", "short / open", "intact", "SC_B blind / unfiltered (nuisance: B off)",
   "H3 by SC_A / safe")
# ---- layer B: new
RP("Layer B", "U_LB", "SN74AUP1G74 latch B (D = /PRE = VDD_B, /CLR = UVOC_B, CLK = CLK_B)", "Q stuck high / low / VCC open",
   "intact", "UV_B, OC, SC_B cuts lost (TMP_B kept) / B off / B off", "H2, H3 by layer A / safe", new=True)
RP("Layer B", "U_CKB", "SN74AUP1G17 Schmitt (CLK_B)", "out stuck / VCC open", "intact", "no reset: B stays latched", "safe", new=True)
RP("Layer B", "R_CKB", "220 k CLK_B rate limit from OVR_A (the A → B join)", "open / short", "OVR_A loaded by C_CKB (override "
   "rise slowed; A intact)", "no reset (B latched) / rate limit lost", "safe / H3 retry by layer A latch", new=True)
RP("Layer B", "C_CKB", "10 µF X7R CLK_B rate limit", "short / open", "intact", "no reset / rate limit lost", "safe / H3 by layer A", new=True)
RP("Layer B", "R_RET_B", "15 Ω 1 % 2512 1 W CELL−_T → CELL−_B", "open / short", "intact", "B reference floats → B off / δ_B = 0",
   "safe / none", new=True)
RP("Layer B", "R_QFD", "110 k HB-domain → QFB_G series element (L10-4)", "open / short", "intact",
   "Q_FB never on (charge lost) / Q_FN drain on QFB_G: Q_FN channel + R_FBG 1 M keep ≥ 1 M across the crossing",
   "safe / none", new=True)
# ---- OC (B)
RP("OC (B)", "R_SH", "WSL1206R0200FEA 20 mΩ shunt (CELL−_T → N), layer B sense only", "open / short / drift",
   "SC_A does not use it: intact (trip ×(1 + ≤ 0.4 %) via ks)", "short: OC and SC_B blind (UV_B, TMP_B kept)",
   "open: store lost / short: H3 by SC_A, D-RLIM / band in §3")
RP("OC (B)", "U_CMP", "TLV3011B OC comparator; REF_B also feeds SC_B", "out stuck / REF wrong", "intact",
   "OC lost or B off; REF fault also moves SC_B (same part): OC + SC_B lost together, UV_B sag kept", "H3 by SC_A")
RP("OC (B)", "R_REF", "1 M IN+ from REF_B (C_FB removed: OC is latched, no monostable)", "open / short", "intact",
   "IN+ floats / IN+ = REF (no change)", "H3 by SC_A / none")
# ---- readback
RP("Readback", "R_ser1, R_ser3, R_ser4", "110 k follower input", "open / short", "intact", "intact",
   "readback lost / tap ≥ 10 M top: clamp ≤ 0.6 µA")
RP("Readback", "R_ser2a, R_ser2b", "110 k CELL−_T readback series pair", "open / short", "intact", "intact",
   "readback lost / the other 110 k: clamp ≤ 52 µA", new=True)
RP("Readback", "R_Pt", "10 M P_S divider top", "short / open", "intact", "intact", "P on R_ser3 110 k: ≤ 52 µA / readback lost", new=True)
RP("Readback", "R_Pb", "P_S divider bottom", "short / open", "intact", "intact", "P_S = 0 (readback lost) / tap = P via 10 M", new=True)


def build_parts10d():
    out = [REPL10D.get(r_[0], r_) for r_ in C.FM_PARTS if r_[0] not in DROP10D]
    for nr in NEW10D:
        idx = max(i for i, r_ in enumerate(out) if r_[2] == nr[2])
        out.insert(idx + 1, nr)
    return out


FM_PARTS = build_parts10d()
_refs = [r_[0] for r_ in FM_PARTS]
assert len(_refs) == len(set(_refs)), [r for r in _refs if _refs.count(r) > 1]
assert all(k in _refs for k in REPL10D), [k for k in REPL10D if k not in _refs]
COUNTED = [r_ for r_ in FM_PARTS if r_[2] != KEPT]

# =============================================================== 12. netlist table -> FMEA net rows (one row per physical net)
NETS = []


def N(net, cls, pins, faults, a, b, out):
    NETS.append(dict(net=net, cls=cls, pins=pins.split(), faults=faults, a=a, b=b, out=out))


XL1, XL5, XL4 = "**excl. L10-1**", "**excl. L10-5**", "L10-4 (≥ 108.9 k)"
# ---- raw cell nets (L10-5 CELLP_RAW / L10-1 STORE_NEG), whitelist in §1
N("CELL+_T", "CELLP_RAW", "BT1.+ F1.1 R1_A.1 R_UT_A1.1 R1_B.1 R_UT_B1.1 R_VDD_A.1 R_VDD_B.1 R_Ct.1",
  "open (one pin) / short to any net", "pin open: that element's function lost (part-open row) / short " + XL5,
  "as A", "per part-open rows; copper shorts bounded ≤ 1.78 W anyway (§1)")
N("CELL-_T", "STORE_NEG", "BT1.- R_SH.1 R_RET_A.1 R_RET_B.1 R_ser2a.1", "open (one pin) / bridge",
  "R_RET_A pin open: A off / bridge " + XL1, "R_RET_B pin open: B off", "safe / excluded")
for nm, pins, a, b in (("N", "R_SH.2 R_LIM1.1 R_SAN.1 R_SCB1.1 R_D.1", "SC_A IN+ input (ks term)", "OC + SC_B sense"),
                       ("L_M", "R_LIM1.2 R_LIM2.1", "SC_A element midpoint", "—"),
                       ("P", "R_LIM2.2 Q_B.S1 D_SB.A R_GS_B1.2 R_SAP.1 R_Pt.1", "SC_A IN− input", "DSG_B source"),
                       ("D_B", "Q_B.D D_SB.K", "—", "pair B drain"),
                       ("M", "Q_B.S2 Q_A.S1 R_GS_B2.2 R_GS_A1.2 Q_M_B.S R_gM_B.2", "DSG_A source", "CHG_B source"),
                       ("D_A", "Q_A.D", "pair A drain", "—")):
    N(nm, "STORE_NEG", pins, "bridge to another STORE_NEG net / open", a + "; bridge per §2 matrix", b,
      "adjacent = that element's short row; non-adjacent " + XL1)
N("GND", "STORE_NEG/GND", "Q_A.S2 R_GS_A2.2 Q_M_A.S R_gM_A.2 Q_OVR.S Q_LS.E U_CHG.GND R_FBB.2 R_Cb.2 R_Pb.2 R_PKb.2 R_CEb.2 "
  "U_RB.V- C_decRB.2 U_CER.GND", "bridge / open", "CHG_A source; bridge per §2", "—", "non-adjacent " + XL1)
# ---- power side
N("F1_T", "PACKP_ZONE", "F1.2 TCO1.1", "short to GND / to CELL+", "PACK+ short (§6)", "PACK+ short (§6)", "both layers; F1 short "
  "= welded F1 row")
N("PACK+", "PACKP_ZONE", "TCO1.2 TCO2.2 R_FBT.1 U_STO.IN U_PORT.IN R_PKt.1", "bolted / resistive short to GND",
  "SC_A latched (§6)", "OC / SC_B / UV_B latched (§6)", "contained by each layer alone; B-OC1 for 0.5–5 Ω")
N("FEED1", "PACKP_ZONE", "U_CHG.OUT TCO2.1", "short to GND", "intact (cell side: discharge cut)", "TMP_B → Q_FB; TCO2",
  "charger CC ≤ 192 mA, hot-spot bound §4")
N("BQ_FB", "PACKP_ZONE", "U_CHG.FB R_FBT.2 R_FBB.1", "short to GND / to PACK+ / open", "OV_A cuts CHG_A", "OV_B cuts CHG_B",
  "FB low: charger drives to its OVP; FB high or open: charge stops (BQ25173 FB behaviour [U]); H1 by OV_A + OV_B")
N("BQIN", "V_PRE", "Q_FB.D U_CHG.IN", "short to GND", "intact", "intact", "#8 current limit; Q_FB off by TMP_B")
N("V_PRE", "V_PRE", "U_PRE.OUT Q_FB.S R_FBG.1 R_OVR.1 R_CE.1", "short to GND / open", "override off", "charger off",
  "safe (no charge)")
N("/CE", "V_PRE", "Q_CE.D R_CE.2 U_CHG.CE Q_OVR.G U_NTC.OUT R_CEr.1", "short to GND / to V_PRE",
  "override follows: GND = grant always (OVR high), V_PRE = never", "charger on/off",
  "stuck grant: latches still clear only on registered edges (≤ 1 per T_min); TMP/OV/SC/OC/UV_B act; FW diag")
N("STAT", "V_PRE", "U_CHG.STAT", "short", "intact", "intact", "status lost (FW diag)")
N("QFB_G", "V_PRE", "Q_FB.G R_FBG.2 R_QFD.2", "short to V_PRE / to GND", "intact",
  "Q_FB never on (charge lost) / Q_FB always on (TMP_B charger cut lost)", "safe / TCO2, NTC, TMP_A latch")
# ---- layer A
for nm, pins, f, a, o in (
        ("VFA_A", "R_VDD_A.2 D_VDD_A.A", "short to CELL−_A", "R_VDD_A 1 k: 3.8 mA, A off", "safe"),
        ("VDDF_A", "D_VDD_A.K C_VDD_A.1 U_LDOA.IN U_LDOA.EN", "short to CELL−_A", "A off (≤ 3.8 mA)", "safe"),
        ("VDD_A", "U_LDOA.OUT C_LDOA.1 U_A.VDD U_TA.VDD U_GA.VCC R_puT_A.1 R_pu_OB_A.1 Q_P_A.S Q_T_A.S R_CHG_A.1 Q_LP.S R_LG.1 "
                  "U_SC.VCC U_LA.VCC U_LA.D U_LA.PRE R_PORA.1 U_CKA.VCC", "short to CELL−_A / open",
         "A off (gates 0)", "safe"),
        ("CELL-_A", "R_RET_A.2 R3_A.2 C_INA_A.2 C_VDD_A.2 U_LDOA.GND C_LDOA.2 U_A.GND U_TA.GND R_SETA_A.2 R_SETB_A.2 U_GA.GND "
                    "R_UB_A.2 R_OD.2 U_SC.GND R_SAPD.2 R_SAND.2 U_LA.GND C_PORA.2 C_CKA.2 U_CKA.GND", "open / bridge to GND",
         "open: A rail floats → A off / bridge to GND: ≤ 0.25 A load current bypasses R_RET_A (δ_A ≫): " + XL1, "safe / excluded"),
        ("INB_A", "R1_A.2 R2_A.1 U_A.INB", "short to CELL−_A / to VDD_A", "OV_A or UV_A forced", "safe / H1 by OV_B"),
        ("INA_A", "R2_A.2 R3_A.1 C_INA_A.1 U_A.INA R_fb_A.2", "short to CELL−_A / to VDD_A", "UV_A forced / lost", "safe / H2 by UV_B"),
        ("NODE_UV_A", "U_A.OUTA R_UT_A2.2 R_UB_A.1 R_fb_A.1 U_GA.A", "short to VDD_A / to CELL−_A",
         "UV_A lost (not credited for shorts) / A off", "H2 by UV_B / safe"),
        ("RUT_A_M", "R_UT_A1.2 R_UT_A2.1", "short to CELL+_T / to CELL−_A", "as R_UT_A1 short / NODE_UV low (A off)", "safe"),
        ("TRIP_A", "U_TA.OUTA U_SC.OUT R_puT_A.2 U_LA.CLR D_PORA.A", "short to VDD_A / to CELL−_A",
         "TMP_A, SC_A lost / A latched off", "H3, H4 by layer B / safe"),
        ("POR_A", "D_PORA.K R_PORA.2 C_PORA.1", "short to CELL−_A / to VDD_A", "TRIP_A clamped: A off / POR lost", "safe"),
        ("QL_A", "U_LA.Q U_GA.C Q_T_A.G", "short to VDD_A / to CELL−_A",
         "latch bypassed: TMP_A, SC_A lost (discharge and charge) / A off", "H3, H4 by layer B / safe"),
        ("OUTB_A", "U_A.OUTB R_pu_OB_A.2 Q_P_A.G", "short to VDD_A / to CELL−_A", "OV_A lost / CHG_A off", "H1 by OV_B / safe"),
        ("QMA_G", "Q_P_A.D Q_T_A.D R_gM_A.1 Q_M_A.G", "short to VDD_A / to GND", "CHG_A off / OV_A and latch charge cut lost",
         "safe / H1 by OV_B, TMP_B"),
        ("G_DSGA", "U_GA.Y Q_A.G1 R_GS_A1.1", "short to M / to VDD_A", "DSG_A off / DSG_A on always", "safe / H2–H4 by layer B"),
        ("G_CHGA", "R_CHG_A.2 Q_M_A.D Q_A.G2 R_GS_A2.1", "short to GND / to VDD_A", "CHG_A off / on always", "safe / H1 by OV_B"),
        ("OVR_A", "Q_LP.D R_OD.1 U_GA.B R_CKA.1 R_CKB.1", "short to VDD_A / to CELL−_A",
         "UV_A lifted always (latch, TMP_A, SC_A kept) / override and resets lost (A, B stay latched after a trip)",
         "H2 by UV_B / safe"),
        ("CK_RC_A", "R_CKA.2 C_CKA.1 U_CKA.A", "short to CELL−_A / to VDD_A", "no A reset (latched)", "safe"),
        ("CLK_A", "U_CKA.Y U_LA.CLK", "short to CELL−_A / to VDD_A", "no A reset (latched)", "safe"),
        ("QLP_G", "Q_LP.G R_LG.2 R_LS2.2", "short to VDD_A / to RLS_M", "override never / R_LS1 alone (110 k)", "safe / none"),
        ("RLS_M", "R_LS1.2 R_LS2.1", "short to GND / to QLP_G", "Q_LP on via R_LS2: override always (latch kept) / as R_LS2 short",
         "H2 by UV_B / none"),
        ("QLS_C", "Q_LS.C R_LS1.1", "short to GND / to RLS_M", "Q_LP gate pulled through R_LS1 + R_LS2 (220 k): override always (latch, TMP_A, SC_A kept)",
         "H2 by UV_B"),
        ("SCA_INM", "R_SAP.2 R_SAPD.1 U_SC.INM C_SCA.1", "short to CELL−_A / to P", "SC_A blind / IN− = V_P' (nuisance A-off)",
         "H3 by layer B / safe"),
        ("SCA_INP", "R_SAN.2 R_SAND.1 R_SREF.2 U_SC.INP C_SCA.2", "short to CELL−_A / to REF_A", "SC_A trips on any current / blind",
         "safe / H3 by layer B"),
        ("REF_A", "U_SC.REF R_SREF.1", "short to CELL−_A / open", "trips at VIO (A off) / as R_SREF open", "safe"),
        ("SETA_A", "U_TA.SETA R_SETA_A.1", "short / open", "TMP_A trip shifted", "H4 by TMP_B"),
        ("SETB_A", "U_TA.SETB R_SETB_A.1", "short / open", "TMP_A trip shifted", "H4 by TMP_B")):
    N(nm, "LAYER_A", pins, f, a, "intact", o)
N("OVR", "GND", "Q_OVR.D R_OVR.2 R_BLS.1", "short to V_PRE / to GND", "override always (latch, TMP_A, SC_A kept) / never",
  "intact", "H2 by UV_B / safe")
N("QLS_B", "GND", "R_BLS.2 Q_LS.B", "short to GND / to OVR", "override never / R_BLS short row", "intact", "safe / none")
# ---- layer B
for nm, pins, f, b, o in (
        ("VFB_B", "R_VDD_B.2 D_VDD_B.A", "short to CELL−_B", "B off", "safe"),
        ("VDDF_B", "D_VDD_B.K C_VDD_B.1 U_LDOB.IN U_LDOB.EN", "short to CELL−_B", "B off", "safe"),
        ("VDD_B", "U_LDOB.OUT C_LDOB.1 U_B.VDD U_TB.VDD U_GB.VCC R_HB.1 R_pu_OB_B.1 Q_P_B.S R_CHG_B.1 U_AMP.VP U_CMP.VCC "
                  "U_SCB.VCC U_LB.VCC U_LB.D U_LB.PRE U_CKB.VCC", "short to CELL−_B / open", "B off", "safe"),
        ("CELL-_B", "R_RET_B.2 R3_B.2 C_INA_B.2 C_VDD_B.2 U_LDOB.GND C_LDOB.2 U_B.GND U_TB.GND R_SETA_B.2 R_SETB_B.2 U_GB.GND "
                    "R_UB_B.2 C_D.2 U_AMP.VN R_G.2 D_CL.A U_CMP.GND C_SCB.2 R_REFbB.2 U_SCB.GND U_LB.GND C_CKB.2 U_CKB.GND Q_FN.S",
         "open / bridge to GND", "open: B off / bridge: " + XL1, "safe / excluded"),
        ("INB_B", "R1_B.2 R2_B.1 U_B.INB", "short to CELL−_B / to VDD_B", "OV_B or UV_B forced", "safe / H1 by OV_A"),
        ("INA_B", "R2_B.2 R3_B.1 C_INA_B.1 U_B.INA R_fb_B.2", "short to CELL−_B / to VDD_B", "UV_B forced / lost", "safe / H2 by SC_A"),
        ("UVOC_B", "U_B.OUTA U_CMP.OUT U_SCB.OUT R_UT_B2.2 R_UB_B.1 R_fb_B.1 U_LB.CLR", "short to VDD_B / to CELL−_B",
         "UV_B, OC, SC_B lost / B latched off", "H2, H3 by layer A / safe"),
        ("RUT_B_M", "R_UT_B1.2 R_UT_B2.1", "short to CELL+_T / to CELL−_B", "as R_UT_B1 short / B off", "safe"),
        ("QL_B", "U_LB.Q U_GB.A", "short to VDD_B / to CELL−_B", "latch bypassed: UV_B, OC, SC_B lost / B off", "H2, H3 by layer A / safe"),
        ("CK_RC_B", "R_CKB.2 C_CKB.1 U_CKB.A", "short to CELL−_B / to VDD_B", "no B reset", "safe"),
        ("CLK_B", "U_CKB.Y U_LB.CLK", "short to CELL−_B / to VDD_B", "no B reset", "safe"),
        ("HB", "U_TB.OUTA R_HB.2 U_GB.B Q_FN.G", "short to VDD_B / to CELL−_B", "TMP_B lost (discharge and charger) / B off, Q_FB off",
         "H4 by TMP_A latch / safe"),
        ("QFN_D", "Q_FN.D R_QFD.1", "short to CELL−_B / to QFB_G", "Q_FB always on (TMP_B charger cut lost) / R_QFD short row",
         "TCO2, NTC, TMP_A / none"),
        ("OUTB_B", "U_B.OUTB R_pu_OB_B.2 Q_P_B.G", "short to VDD_B / to CELL−_B", "OV_B lost / CHG_B off", "H1 by OV_A / safe"),
        ("QMB_G", "Q_P_B.D R_gM_B.1 Q_M_B.G", "short to VDD_B / to M", "CHG_B off / OV_B lost", "safe / H1 by OV_A"),
        ("G_DSGB", "U_GB.Y Q_B.G1 R_GS_B1.1", "short to P / to VDD_B", "DSG_B off / on always", "safe / H2–H4 by layer A"),
        ("G_CHGB", "R_CHG_B.2 Q_M_B.D Q_B.G2 R_GS_B2.1", "short to M / to VDD_B", "CHG_B off / on always", "safe / H1 by OV_A"),
        ("SH_F", "R_D.2 C_D.1 U_AMP.INP D_CL.K", "short to CELL−_B / to VDD_B", "OC blind / OC trips (B off)", "H3 by SC_A / safe"),
        ("AMP_INM", "U_AMP.INM R_F.2 R_G.1", "short to CELL−_B / to AMP_OUT", "gain open-loop (B off) / G = 1 (OC blind)", "safe / H3 by SC_A"),
        ("AMP_OUT", "U_AMP.OUT R_F.1 R_PB.1", "short to CELL−_B / to VDD_B", "OC blind / B off", "H3 by SC_A / safe"),
        ("CMP_INP", "U_CMP.INP R_REF.2", "short to CELL−_B / to REF_B", "OC trips (B off) / no change", "safe"),
        ("CMP_INM", "U_CMP.INM R_PA.2 R_PB.2", "short to CELL−_B / to VDD_B", "OC blind / B off", "H3 by SC_A / safe"),
        ("REF_B", "U_CMP.REF R_REF.1 R_PA.1 R_REFtB.1", "short to CELL−_B / to VDD_B", "OC and SC_B move together (B off or blind)",
         "safe / H3 by SC_A"),
        ("SCB_INM", "R_SCB1.2 C_SCB.1 U_SCB.INM", "short to CELL−_B / to VDD_B", "SC_B blind / B off", "H3 by SC_A / safe"),
        ("SCB_INP", "R_REFtB.2 R_REFbB.1 U_SCB.INP", "short to CELL−_B / to REF_B", "B off / SC_B blind", "safe / H3 by SC_A"),
        ("SETA_B", "U_TB.SETA R_SETA_B.1", "short / open", "TMP_B trip shifted", "H4 by TMP_A"),
        ("SETB_B", "U_TB.SETB R_SETB_B.1", "short / open", "TMP_B trip shifted", "H4 by TMP_A")):
    N(nm, "LAYER_B", pins, f, "intact", b, o)
# ---- readback (reader domain: 3V3 / GND)
for nm, pins in (("CP_S", "R_Ct.2 R_Cb.1 R_ser1.1"), ("RS2_M", "R_ser2a.2 R_ser2b.1"), ("P_S", "R_Pt.2 R_Pb.1 R_ser3.1"),
                 ("PACK+_S", "R_PKt.2 R_PKb.1 R_ser4.1"), ("RB_IN1", "R_ser1.2 U_RB.IN1"), ("RB_IN2", "R_ser2b.2 U_RB.IN2"),
                 ("RB_IN3", "R_ser3.2 U_RB.IN3"), ("RB_IN4", "R_ser4.2 U_RB.IN4"), ("RB_OUT1", "U_RB.OUT1"), ("RB_OUT2", "U_RB.OUT2"),
                 ("RB_OUT3", "U_RB.OUT3"), ("RB_OUT4", "U_RB.OUT4"), ("3V3", "U_RB.VP C_decRB.1 U_CER.VCC"),
                 ("CE_RB", "R_CEr.2 R_CEb.1 U_CER.A"), ("CE_RB_OUT", "U_CER.Y")):
    N(nm, "READBACK", pins, "short to 3V3 / to GND", "intact", "intact",
      "readback lost; clamp current ≤ 52 µA (§7); input-only: cannot drive a layer control")
EXTRA_REFS = {"BT1", "R_Ct", "R_Cb", "R_PKt", "R_PKb", "U_STO", "U_PORT"}
_pins = [p for n in NETS for p in n["pins"]]
assert len(_pins) == len(set(_pins)), sorted({p for p in _pins if _pins.count(p) > 1})
_pin_refs = {p.split(".")[0] for p in _pins}
assert _pin_refs <= set(_refs) | EXTRA_REFS, sorted(_pin_refs - set(_refs) - EXTRA_REFS)
_need = {r_[0] for r_ in FM_PARTS if r_[2] in ("Layer A", "Layer B", "OC (B)", "Readback")}
assert _need <= _pin_refs, sorted(_need - _pin_refs)
_names = [n["net"] for n in NETS]
assert len(_names) == len(set(_names))
PERMIT_NETS = [r_ for r_ in C.FM_NETS if r_[0].split(" ")[0] not in set(_names) and r_[0].split(" ")[0] in
               {"GPIO55", "PUMP_C", "HOLD_C", "C_dig", "nC_dig", "C_st", "nC_str", "RST_C", "EN_C", "EN_CF", "GPIO54", "PUMP_D",
                "HOLD_D", "D_dig", "nD_dig", "D_st", "nD_str", "RST_D", "EN_D", "EN_DF", "WDO_N", "V25", "V_SYS"}]


# =============================================================== 13. report
def qta10d(vdd_a):
    """Q_T_A (gate QL_A, push-pull AUP1G74 Q) and Q_M_A margins [C]."""
    rows = []
    voh_drop = 0.10                                    # AUP VOH >= VCC - 0.1 V at -20 uA [S SCES601D]
    rows.append(("Q_T_A V_SG off (QL_A high: VCC − VOH)", voh_drop, C.PFET["vth"][0], C.PFET["vth"][0] - voh_drop))
    rows.append(("Q_T_A V_SG on (QL_A low ≤ 0.1 V)", vdd_a - 0.10, C.PFET["vth"][1], vdd_a - 0.10 - C.PFET["vth"][1]))
    vg_qm = vdd_a - C.PFET["ron"]*vdd_a/(1.0e6*0.99)
    rows.append(("Q_M_A V_GS on (source GND; GND ≥ CELL−_A − 0.1 V)", vg_qm - 0.1, C.NFET["vth"][1], vg_qm - 0.1 - C.NFET["vth"][1]))
    return rows


def ovr_back(vdd_a):
    """OVR_A when Q_LP turns off with both C_CK charged to VDD_A: they discharge through R_CK into R_OD [C]."""
    r_ck = CK["r"]*(1 - CK["rtol"])/2
    v = vdd_a*C.R_OD*1.01/(C.R_OD*1.01 + r_ck) + (C.PFET["idss"] + AUP["ii"])*C.R_OD*1.01
    return v, C.aup_vil(vdd_a)


def main():
    g = globals()
    pr("# Round 10d: store protection, blockers 1–5 of the 10c delta review fixed by design (#9 RETURN 7734487845)\n")
    pr("Generated by `hardware/power/store_r10d.py` (imports store_r10c → store_r10a → store_r10 → store_upsize). **Calculation "
       "only: not measured, nothing built, ordered or energized.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, "
       "[U] unverified, [X-*] bench check.\n")

    # ---- 1. raw cell nets
    pr("## 1. One raw net per cell terminal: pin whitelist, joins and the 1.78 W bound (blocker 1)\n")
    pr("Each cell terminal is **one** net: CELL+_T (class CELLP_RAW) and CELL−_T (class STORE_NEG). Only the pins below may sit on "
       "them (netlist whitelist check, L10-5). The bound column is the worst single short **beyond** that pin with the first element "
       "itself shorted (not credited): the next element in the column limits it [C].\n")
    pr("| Net | Pin | First element | Next element (first element shorted) | Worst path | P max W | ≤ 1.78 W |\n|---|---|---|---|---|---|---|")
    wmax = 0.0
    for net, pins in (("CELL+_T", CELLP_PINS), ("CELL−_T", CELLN_PINS)):
        for pin, el, nxt, path, w in pins:
            if w is None:
                pr(f"| {net} | {pin} | {el} | {nxt} | {path} | — | — |")
            else:
                wmax = max(wmax, w)
                pr(f"| {net} | {pin} | {el} | {nxt} | {path} | {w:.3f} | {yn(w <= P_FAULT_LIM)} |")
    pr(f"\nRail feeds: with R_VDD_x shorted, a VDDF_x/VDD_x short to CELL−_x closes through R_RET_x: ≤ 3.8² / {R_RET_MIN:.2f} Ω = "
       f"**{P_RET_BRIDGE:.2f} W** in R_RET_x (2512, 1 W rated [E: Vishay CRCW2512 / Yageo RC2512 1 W] {yn(P_RET_BRIDGE <= R_RET['p'])}) "
       f"≤ 1.78 W {yn(P_RET_BRIDGE <= P_FAULT_LIM)}. Worst listed bound **{max(wmax, P_RET_BRIDGE):.3f} W** "
       f"{yn(max(wmax, P_RET_BRIDGE) <= P_FAULT_LIM)}. Power-path pins (F1.1, R_SH.1) are the §6 envelope.\n")
    pr("**Listed joins** (every connection between a cell net and any other domain):\n")
    pr("| Join | Through | Purpose |\n|---|---|---|")
    for j in JOINS:
        pr("| " + " | ".join(j) + " |")
    pr("\n**#10 fixtures (must FAIL the netlist check):** `l10-5-extra-pin.kicad_sch` (a 100 nF from CELL+_T to CELL−_A); "
       "`l10-5-cellm-gnd.kicad_sch` (R_RET_A moved to GND); `l10-5-second-net.kicad_sch` (a second CELL+ net from the tab, the "
       "10c CELL+_KA style); `l10-5-track.kicad_pcb` (NODE_UV_A track 0.3 mm from CELL+_T).\n")

    # ---- 2. chain and bridges
    pr("## 2. Store-negative chain and the bridge matrix\n")
    pr("Order: **CELL−_T –R_SH– N –R_LIM1– L_M –R_LIM2– P –DSG_B– D_B –CHG_B– M –DSG_A– D_A –CHG_A– GND**. SS14 D_SB anode P, "
       "cathode D_B. Pair B: S1 = P, S2 = M; pair A: S1 = M, S2 = GND. Layer A references CELL−_A, layer B CELL−_B, each through "
       f"its own R_RET_x {R_RET['nom']:.0f} Ω ±1 % from CELL−_T. All {len(BRIDGES)} node pairs [C]:\n")
    pr("| Bridge | Bypassed | Lost | Defeats both layers / both limiters | Disposition |\n|---|---|---|---|---|")
    for b in BRIDGES:
        disp = "part-short row (FMEA)" if b["adj"] else "**excluded: L10-1**"
        pr(f"| {b['a']} ↔ {b['b']} | {', '.join(b['byp'])} | {'; '.join(b['lost']) or '—'} | {'**yes**' if b['both'] else 'no'} | {disp} |")
    n_adj_both = sum(1 for b in BRIDGES if b["adj"] and b["both"])
    pr(f"\nAdjacent bridges that defeat both layers: **{n_adj_both}** {yn(n_adj_both == 0)}.\n")

    # ---- 3. current senses
    pr("## 3. Independent current sense per layer (blocker 3)\n")
    pr("The 10c weighted SC_A (α V_N + β V_GND) is **reverted**. Layer A senses **only the R_LIM pair** (N → P, 60 mΩ nominal, "
       "1 %); layer B senses **only R_SH** (CELL−_T → N, 20 mΩ, 1 %). No sense resistor is shared; R_SH sits in A's loop only as a "
       "common-mode term that the matched dividers cancel.\n")
    pr(f"**SC_A** (U_SC TLV3011BIDBVR on VDD_A, internal REF_A 1.242 V ±1 % [S], open-drain → TRIP_A → U_LA /CLR): IN− = V(P) × "
       f"R_SAPD/(R_SAP + R_SAPD) (49.9 k / 200 k 0.1 %); IN+ = V(N) ∥ REF_A ∥ CELL−_A through R_SAN 49.9 k, R_SREF "
       f"**{X_SCA/1e3:.0f} k** (1 %), R_SAND **{A_SCA/1e3:.1f} k** (0.1 %) — chosen so a ∥ X ≈ R_SAPD and the R_SH term cancels "
       f"(k_n ≈ k_s). C_SCA 100 pF C0G across the inputs, τ ≤ {TAU_A*1e6:.1f} µs. All 32 tolerance corners × R_SH/R_LIM corners × "
       f"δ_A {DA['sc']*1e3:.2f} mV [C]:\n")
    pr("| Channel | Trip min A (never trips below) | ≥ 1.11 | I_g A (always trips above) | τ µs | tpd µs |\n|---|---|---|---|---|---|")
    pr(f"| SC_A | **{TMIN_A:.3f}** | {yn(TMIN_A >= I_PEAK_8)} | {IG_A:.2f} | {TAU_A*1e6:.1f} | {TLV3011['tpd']*1e6:.0f} [E] |")
    pr(f"| SC_B (R_REFbB {RB_SCB/1e3:.1f} k, REF_B from U_CMP) | **{TMIN_B:.3f}** | {yn(TMIN_B >= I_PEAK_8)} | {IG_B:.2f} | "
       f"{SCB_TAU*1e6:.1f} | {SCB['tpd']*1e6:.0f} |")
    pr(f"| OC (U_AMP + U_CMP, latched) | {Q.OC['i_trip'][0]:.3f} | — (filtered) | {Q.OC['i_trip'][1]:.3f} | τ {Q.TAU[0]*1e3:.1f}–{Q.TAU[1]*1e3:.1f} ms | — |")
    pr("\n**SC_A sense single faults** (other layer intact in every row) [C]:\n")
    pr("| Fault | Trip min A | I_g A | Outcome |\n|---|---|---|---|")
    for lab, net, out in (("none", None, "design"), ("R_SAP open", dict(r_p=1e15), "IN− = 0: nuisance A-off (safe)"),
                          ("R_SAP short", dict(r_p=1e-3), "IN− = V_P: see row"),
                          ("R_SAPD open", dict(r_pd=1e15), "as R_SAP short"),
                          ("R_SAN open", dict(r_n=1e15), "IN+ loses V_N"),
                          ("R_SAND open", dict(a=1e15), "IN+ ratio rises"),
                          ("R_SREF open", dict(x=1e15), "no reference: trips at VIO (A off)")):
        tm, ig = sca_band(X_SCA, A_SCA, DA["sc"], net)
        tms = "never (blind)" if tm == INF else ("0 (always trips)" if tm <= 0 else f"{tm:.3f}")
        igs = "∞ (blind)" if ig == INF else f"{ig:.2f}"
        flag = "safe (A off)" if tm < I_PEAK_8 else ("A protects ≥ I_g" if ig < INF else "SC_A lost → layer B")
        pr(f"| {lab} | {tms} | {igs} | {out}; {flag} |")
    g_ = g
    rl0 = (g_["R_LIM_MIN"], g_["R_LIM_MAX"])
    g_["R_LIM_MIN"], g_["R_LIM_MAX"] = rl0[0]/2, rl0[1]/2          # one R_LIM shorted: 2 x (R/2) = one element
    tm1, ig1 = sca_band(X_SCA, A_SCA, DA["sc"])
    g_["R_LIM_MIN"], g_["R_LIM_MAX"] = rl0
    rs0 = (C.R_SH_MIN, C.R_SH_MAX)
    g_["R_SH_MIN"], g_["R_SH_MAX"] = 1e-6, 1e-6
    tm2, ig2 = sca_band(X_SCA, A_SCA, DA["sc"])
    g_["R_SH_MIN"], g_["R_SH_MAX"] = rs0
    pr(f"| R_LIM1 or R_LIM2 short | {tm1:.3f} | {ig1:.2f} | SC_A guaranteed above {ig1:.2f} A (degraded); layer B intact; D-RLIM |")
    pr(f"| R_SH short | {tm2:.3f} | {ig2:.2f} | SC_A unaffected (cancelled term); OC/SC_B blind; D-RLIM |")
    pr(f"\n**D-RLIM (corrected).** Firmware reads (RB_IN2 = CELL−_T, RB_IN3 = P) at a known store current: the drop is R_SH + 2 R_LIM "
       f"= 80 mΩ nominal. One R_LIM shorted → −37.5 %; R_SH shorted → −25 %; tolerance + readback error budget ±20 % [E]. Detects "
       "each single short; coverage [E], not credited in §6.\n")
    pr(f"**SC_B** (U_SCB TLV7041 on VDD_B): IN− = V(N) via R_SCB1 1 M + C_SCB 100 pF to CELL−_B; IN+ = REF_B (U_CMP 1.242 V) × "
       f"R_REFbB/(1 M + R_REFbB). R_SCB2 removed (no divider on the sense).\n")
    pr(f"**Reference offset δ** (layer draw × R_RET max {R_RET_MAX:.2f} Ω + TMP390 conversion averaged by the sense filter): "
       f"A: window {DA['w']*1e3:.2f} mV, SC {DA['sc']*1e3:.2f} mV; B: window {DB['w']*1e3:.2f} mV, OC {DB['oc']*1e3:.2f} mV, SC "
       f"{DB['sc']*1e3:.2f} mV. Hold-state draw A {I_HOLD10D['A']*1e6:.0f} µA (incl. VDD/R_OD {VDD_HI/C.R_OD*1e6:.0f} µA in the "
       f"override state), B {I_HOLD10D['B']*1e6:.0f} µA. Window bands shift up by δ (UV/OV trip at cell + δ); included in install-by "
       "and the restart margin.\n")

    # ---- 4. latches
    pr("## 4. Latches: clear only by a rate-limited firmware reset after the fault is gone (blocker 5)\n")
    pr("Per layer one **SN74AUP1G74** (D = /PRE = VDD_x). /CLR_A = TRIP_A (wired-OR open-drain: TMP_A TMP390 OUTA, SC_A; 220 k "
       "pull-up); /CLR_B = UVOC_B (TLV6700 OUTA, OC U_CMP, SC_B; Kelvin divider). Q_A → U_GA: **DSG_A = (NODE_UV_A OR OVR_A) AND "
       "QL_A**; Q_A → Q_T_A gate: QL_A low → Q_M_A on → **CHG_A off** (charge blocked while TMP_A/SC_A is active and until a reset). "
       "Q_B → U_GB: **DSG_B = QL_B AND HB** (TMP_B stays non-latching on HB, and also cuts Q_FB via Q_FN). A latch sets (Q = 1) "
       "**only** on a rising CLK edge while /CLR is high: no voltage or current, charge or discharge, can set it. A fault holds /CLR "
       "low, so a clock edge during the fault is ignored (D-flip-flop /CLR dominates [S SCES601D function table]).\n")
    pr("**CLK per layer.** OVR_A → R_CKA 220 k → CK_RC_A (C_CKA 10 µF X7R) → U_CKA SN74AUP1G17 → CLK_A; OVR_A → R_CKB 220 k (the "
       "only A → B signal join) → CK_RC_B → U_CKB → CLK_B. The AUP1G74 CLK input has no specified hysteresis, so the Schmitt is "
       "what guarantees the rate limit. OVR_A rises only on a firmware CHG grant (/CE low, V_PRE present) via the override level "
       "shift; so **line power and a firmware grant are both needed to reset**; loss of line power never sets a latch.\n")
    pr("| AUP1G17 row VCC | VDD V | min reset interval s (fall + rise, ΔVT min, C eff min, R −1 %, II × R_CK) | first-edge delay max s |\n|---|---|---|---|")
    for vcc, v, tmin, first in CKT:
        pr(f"| {vcc} | {v:.2f} | {tmin:.2f} | {first:.2f} |")
    pr(f"\n**T_MIN_RESET = {T_MIN_RESET:.2f} s** (hardware: a stuck or toggling /CE cannot reset faster). Firmware rules: hold a "
       f"grant ≥ {T_FIRST_MAX:.2f} s for an edge to register; reset only after readback shows the fault gone (PACK+ ≈ cell, P − N "
       "drop normal, TMP below trip − 5 K); ≤ 3 resets per hour, then latch-off until service (FW-RST).\n")
    holds = [por_hold(v)[0] for v in (1.8, VDD_LO, VDD_HI)]
    ramp = max(vdd_ramp(v) for v in (2.20, 2.30, R.CELL_VMAX))
    pr(f"**POR_A.** R_PORA 2.2 M, C_PORA 10 µF X7R (eff min {POR['c_eff_min']*1e6:.2f} µF), D_PORA BAT54 TRIP_A → POR_A: at "
       f"first connection TRIP_A is held below VIL for ≥ {min(holds)*1e3:.0f} ms vs the VDD_A ramp to 1.8 V ≤ {ramp*1e3:.1f} ms "
       f"(ratio {min(holds)/ramp:.1f} {yn(min(holds)/ramp >= 2)} ≥ 2): U_LA powers up cleared (A off) until the first registered "
       "grant. Layer B: UVOC_B is driven low by the TLV6700 below its UVLO and until INA is valid [S], so U_LB also powers up "
       "cleared [E, X-POR]. A brief brown-out that leaves VDD_x in the 0.8–1.8 V band can leave a latch in a random state: "
       "**open item** — both random states are bounded (set = normal protection; clear = layer off).\n")
    obk = [(v_,) + ovr_back(v_) for v_ in (1.8, 1.95, 2.3, 2.7, 3.0, VDD_HI)]
    v_w, vb, vil = min(obk, key=lambda x: x[2] - x[1])
    g["OVR_BACK_M"] = vil - vb
    pr(f"**R_OD 100 k → 15 k.** When Q_LP turns off, the two charged C_CK discharge through R_CK into R_OD: worst OVR_A {vb:.3f} V vs "
       f"VIL {vil:.2f} V at VDD {v_w:.2f} V (margin {vil - vb:.3f} V {yn(vb <= vil - 0.15)} 150 mV; checked at VDD 1.8–{VDD_HI:.2f} V "
       f"against the AUP VIL rows), so the override ends at once; with 100 k it sat ≈ 1–1.6 V "
       f"(override lingering). Cost: {VDD_HI/C.R_OD*1e6:.0f} µA from VDD_A only while the override is on (grant present).\n")

    # ---- 5. envelope
    pr("## 5. Conservative clearing envelope, each layer acting alone (blocker 2)\n")
    pr("Rules. A bolted short's actual current i is unknown inside [i_lo, i_hi]: i_lo with every series part at its maximum and "
       "the FET gates degraded by I × source offset (fixed-point R_DS(on), V_GS ≤ V_th max = off); i_hi = v0/(ESR + R_loop,gmin). "
       "The range is cut into sub-intervals [a, b] (a 160-point log grid shared by all points, plus every guaranteed-trip current) "
       "and **the lead's rule is applied to each sub-interval**: the clearing time is the guaranteed time at the interval's "
       "**lowest** current a, and the FET package power the bound at its **highest** current b, held for the whole time, "
       "unclipped. A mechanism counts only above its guaranteed-trip current ('not guaranteed' = absent, never 'did not trip').\n")
    pr("- Package power at b: b² × (r1 + r2), every gate degraded at b; if any FET can reach V_th max at b (**linear**), the "
       "package drop is bounded only by the terminal: v0 × b; never above max-power-transfer v0²/(4(ESR + R_loop,gmin)).\n"
       "- Latched mechanisms: layer A **SC_A only** (UV_A is non-latching and lifted by the override); layer B **SC_B and OC** "
       "(UV_B sag is no longer credited). Each adds T_LATCH 1 µs and the gate 20 µs. ΔTj = min(Z_th pulse + adiabatic case, "
       "P × R_thJA 75 K/W steady) ≤ 60 K; the layer's VDD must hold for the time.\n"
       "- No latched mechanism at a (below SC_A for A; below the OC trip max for B): **sustained**, P at 125 °C × R_thJA ≤ 60 K.\n"
       "- Hold-state draw: normal scans the no-grant draw; the override scan the override draw (R_OD, R_LG, CK RC). Retries: none "
       f"while the fault persists (/CLR low); after removal at most one closure per T_MIN_RESET {T_MIN_RESET:.2f} s.\n")
    runs = (("A", 41, 31, False), ("A", 41, 31, True), ("B", 41, 31, False))
    if os.environ.get("FAST"):
        runs = (("A", 9, 7, False), ("A", 9, 7, True), ("B", 9, 7, False))
    pr("| Layer / state | Grid | Points | Outcomes seen | Point fails | Cell-bound fails | Failing v0 V | Worst ΔTj K (grid / cell) | Longest latched t ms | Min hold − t ms | R_LIM energy max mJ (grid / cell) | Min gate V | Points with a linear-FET interval | Sustained: max I A, P W/pkg |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    env = {}
    for lay, ne, nv, ovr in runs:
        r_ = scan(lay, ne, nv, ovr)
        env[(lay, ne, ovr)] = r_
        lab = f"{lay}{' override on' if ovr else ''}"
        vf = f"{r_['v_fail'][0]:.3f}–{r_['v_fail'][1]:.3f}" if r_["fail"] else "—"
        pr(f"| {lab} | {ne}×{nv} | {r_['n']} | {', '.join(sorted(r_['how']))} | **{len(r_['fail'])}** {yn(not r_['fail'])} | "
           f"**{len(r_['cell_fail'])}** {yn(not r_['cell_fail'])} | {vf} | {r_['dtj']:.1f} / {r_.get('cell_dtj', 0.0):.1f} | "
           f"{r_['t']*1e3:.3f} | {r_['slack']*1e3 if r_['slack'] < INF else INF:.2f} | {r_['e']*1e3:.1f} / {r_.get('cell_e', 0.0)*1e3:.1f} | "
           f"{r_['gmin']:.2f} | {r_['lin']} | {r_['i_sus']:.2f}, {r_['p_sus']:.3f} |")
        for e_, v_, a_, b_, ri in sorted(r_["fail"], key=lambda x: -x[4]["dtj"])[:4]:
            pr(f"| ↳ point fail | ESR {e_*1e3:.0f} mΩ, v0 {v_:.3f} V | i {a_:.2f}–{b_:.2f} A: {ri['how']}{' (linear FET)' if ri['lin'] else ''} | "
               f"t {ri['t']*1e3 if ri['t'] < INF else INF:.3f} ms | P {ri['p']:.2f} W | ΔTj {ri['dtj']:.0f} K | | | | | | | | |")
        for e_, v_, a_, b_, ri in r_["cell_fail"][:2]:
            pr(f"| ↳ cell fail | ESR {e_*1e3:.0f} mΩ, v0 {v_:.3f} V | i {a_:.2f}–{b_:.2f} A: {ri['how']} | P {ri['p']:.2f} W | ΔTj {ri['dtj']:.0f} K | | | | | | | | | |")
    g["ENV"] = env
    ok_env = all(not r_["fail"] and not r_["cell_fail"] for r_ in env.values())
    g["ENV_OK"] = ok_env
    e_cell = max(r_.get("cell_e", 0.0) for r_ in env.values())
    g["E_CELL"] = e_cell
    pr(f"\n**Envelope: {yn(ok_env)}** (every sampled point and every grid cell contained by each layer alone).\n")
    # gate self-limit (why A fails) and what would close it
    pr("**Gate self-limit (root cause).** Every DSG/CHG gate is driven from VDD_x (≈ cell − 0.28 V) against CELL−_x, and each "
       "FET's source sits above CELL−_x by the shunt, the R_LIM pair and the FETs below it. Near the bottom of the window the "
       "gate drive is ≈ 1.8 V vs AON5820 V_th max 1.0 V, so above a current I_sl the top FET (CHG_A) can reach V_th and the string "
       "self-limits in its linear region: P = v0 × I in one package. I_sl (lowest, worst R_DS(on) [E, X-RON]) vs the guaranteed "
       "trips:\n")
    pr("| v0 V | I_sl, 10d chain A | I_sl if the gate saw no sense offset | SC_A guaranteed (tmax) A | SC_B tmax A | OC max A |\n|---|---|---|---|---|---|")
    base0 = R_SRC["DSG_B"]

    def isl(v0, base):
        R_SRC["DSG_B"] = base
        lo, hi = 0.05, 40.0
        for _ in range(40):
            m = 0.5*(lo + hi)
            if INF in _fet_chain(v0, m)[:4]:
                hi = m
            else:
                lo = m
        R_SRC["DSG_B"] = base0
        return lo
    for v0 in (2.20, BB["uv"][0], BA["uv"][0], 2.40, 2.50, 2.70, 3.00):
        pr(f"| {v0:.3f} | {isl(v0, base0):.2f} | {isl(v0, 0.0):.2f} | {IG_A/1.1:.2f} | {IG_B/1.1:.2f} | {Q.OC['i_trip'][1]:.3f} |")
    vth0 = AO["vth"]
    need = None
    for vth_max in (1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7):
        AO["vth"] = (vth0[0], min(vth0[1], vth_max), vth_max)
        ok_ = isl(2.20, base0) >= 1.1*IG_A/1.1
        if ok_ and need is None:
            need = vth_max
    AO["vth"] = vth0
    g["VTH_NEED"] = need
    pr(f"\nWith the AON5820 R_DS(on)(1.8 V) curve, a FET with **V_th max ≤ {need if need else '< 0.7'} V** would keep I_sl ≥ 1.1 × "
       f"SC_A tmax at v0 2.20 V (override) — the condition under which layer A's linear band disappears [C, sensitivity only].\n")
    pr(f"**R_LIM pulse energy per event ≤ {e_cell*1e3:.1f} mJ per resistor** (i_hi² × R_LIM max × t, unclipped). WSL2512 short-time "
       "overload 5 × P for 5 s = 25 J [S]; ms single-pulse rating [U] (X-RLIM).\n")
    ec, ef, at = reconcile_10c()
    pr(f"**58.2 vs 204 mJ reconciled.** Re-running the 10c layer_alone grid (41 × 31, 10c times): with the 10c clipping (current "
       f"held at 1.1 × the SC no-trip limit where SC was not guaranteed) the worst is {ec*1e3:.1f} mJ; with the intact-loop current "
       f"for the same time it is **{ef*1e3:.1f} mJ** (layer {at[0]}, ESR {at[1]*1e3:.0f} mΩ, v0 {at[2]:.2f} V, {at[3]}, "
       f"{at[4]*1e3:.2f} ms). The reviewer's 204 mJ is the unclipped figure; 10c understated it. 10d reports only unclipped values.\n")
    pr(f"Pulse margin (unchanged chain resistance): I_pk guaranteed max {C.I_PK_G:.1f} A, AON5820 I_DM {C.FET['idm']:.0f} A [S] → "
       f"{C.FET['idm']/C.I_PK_G:.2f}× {yn(C.FET['idm']/C.I_PK_G >= C.PULSE_MARGIN)}; one R_LIM shorted {C.FET['idm']/C.I_PK_RLIM_SHORT:.2f}×, "
       f"R_SH shorted {C.FET['idm']/C.I_PK_RSH_SHORT:.2f}× (dormant + bolted = two faults; D-RLIM).\n")

    # ---- 6. bolted PACK+ / supply collapse
    pr("## 6. Bolted PACK+ short: F1 not credited, detector supplies\n")
    pr("Every point above includes the detector-supply check (hold ≥ t, `vdd_hold_short`): the layer's VDD_x either stays fed "
       "(terminal floor above the LDO dropout) or the C_VDD hold-up outlasts the clearing time. F1 is the third barrier and is not "
       f"credited. F1 breaking capacity {C.F1G['ir']:.0f} A ≥ I_pk {C.I_PK_G:.1f} A {yn(C.F1G['ir'] >= C.I_PK_G)}.\n")

    # ---- 7. override, Q_T_A, Q_FN
    pr("## 7. Override level shift, TMP_A charge block and the HB/Q_FN crossing\n")
    pr("Level shift: OVR (GND domain) → R_BLS 100 k → Q_LS (NPN) → QLS_C → **R_LS1 110 k → RLS_M → R_LS2 110 k** → QLP_G (R_LG 2.0 M "
       "to VDD_A) → Q_LP → OVR_A (R_OD **15 k** to CELL−_A). L10-4 minimum with tolerance: 110 k × 0.99 = **108.9 k ≥ 100 k** ✓.\n")
    pr("| Cell V | VDD_A V | Item | Value V | Threshold V | Margin V | ≥ 0.15 |\n|---|---|---|---|---|---|---|")
    m_ovr = INF
    for vc in (2.00, 2.20, BA["uv"][0], 2.60):
        vda = C.vdd(vc, vf=C.VF_FEED, ldo=VDD_LO)
        rows = C.override_margins(vda, r_ls=220e3) + [("OVR_A after Q_LP off (C_CK back-drive into R_OD)",) +
                                                      (ovr_back(vda)[0], ovr_back(vda)[1], ovr_back(vda)[1] - ovr_back(vda)[0])]
        for it, val, thr, mg in rows:
            m_ovr = min(m_ovr, mg)
            pr(f"| {vc:.2f} | {vda:.2f} | {it} | {val:.3f} | {thr:.2f} | {mg:.3f} | {yn(mg >= 0.15)} |")
    m_qta = INF
    pr("\n**Element that blocks charge while TMP_A (or SC_A) is active or latched: Q_T_A** (DMG1013T, source VDD_A, gate **QL_A**, "
       "drain QMA_G) → Q_M_A (source GND) clamps CHG_A off; CHG_A's body diode blocks charge. TMP_A holds /CLR_A low → QL_A low, and "
       "the override cannot touch QL_A: **TMP_A is never bypassed** [C]:\n")
    pr("| Cell V | VDD_A V | Item | Value V | Threshold V | Margin V | ≥ 0.15 |\n|---|---|---|---|---|---|---|")
    for vc in (2.20, BA["uv"][0], 3.00, R.CELL_VMAX):
        vda = C.vdd(vc, vf=C.VF_FEED, ldo=VDD_LO)
        for it, val, thr, mg in qta10d(vda):
            m_qta = min(m_qta, mg)
            pr(f"| {vc:.2f} | {vda:.2f} | {it} | {val:.3f} | {thr:.2f} | {mg:.3f} | {yn(mg >= 0.15)} |")
    g["M_OVR"], g["M_QTA"] = m_ovr, m_qta
    pr("\n**HB/Q_FN crossing (blocker 4).** Q_FN (DMG1012T, gate HB, source CELL−_B: layer B) → drain QFN_D → **R_QFD 110 k** → "
       "QFB_G (R_FBG 1 M to V_PRE, Q_FB DMG2305UX gate). Any one part shorted leaves ≥ 108.9 k (R_QFD) or the Q_FN channel + 1 M "
       "between the domains (L10-4 ✓). Q_FB V_SG with Q_FN on (R_QFB 0.10 Ω needs V_SG ≥ 2.5 V [S DMG2305UX: 100 mΩ max at "
       "−2.5 V], target ≥ 2.65 V):\n")
    pr("| State | CELL−_B above GND V | V_SG(Q_FB) V | ≥ 2.65 |\n|---|---|---|---|")
    qf = qfn_margins()
    for lab, off, vsg in qf:
        pr(f"| {lab} | {off:.3f} | {vsg:.3f} | {yn(vsg >= 2.65)} |")
    pr(f"\nThe override-failed row (two diodes, a fault state) gives ≥ {qf[2][2]:.2f} V: R_DS(on) ≤ 200 mΩ at −1.8 V [S], degraded "
       f"charge only. Q_FN off: HB VOL 0.25 V vs V_th min {C.NFET['vth'][0]:.1f} V ✓.\n")

    # ---- 8. restart
    hr = C.b_headroom(BB["uv_rel"][2] + DB["w"])
    g["HR"] = hr
    pr("## 8. Restart margin and histories\n")
    pr(f"Layer B restart margin: V_PRE min {S.V_PRE_LO:.3f} − I_SET max × R_QFB − [UV_B rel max {BB['uv_rel'][2]:.3f} + δ_B "
       f"{DB['w']*1e3:.2f} mV + VF_SS14 + I_SET × (ESR EOL + 3 FETs + R_SH + 2 R_LIM)] = **{hr:.3f} V** vs need "
       f"{C.NEED_HR:.3f} V → margin **{hr - C.NEED_HR:.3f} V** {yn(hr - C.NEED_HR >= 0.150)} (≥ 0.150).\n")
    pr("| # | Start | Event | Layer A | Layer B | Result |\n|---|---|---|---|---|---|")
    for h in (
        ("R1", "cell below UV_A, B latched by UV_B, A not latched", "fresh CHG grant", "override lifts UV_A (QL_A high): DSG_A on, CHG_A on", "DSG_B off; charge through the SS14 and CHG_B", "CC; when UVOC_B is high (above UV_B release + δ) the next registered grant edge sets U_LB → DSG_B closes"),
        ("R2", "R1", "grant held", "unchanged", "edge registers ≥ T_FIRST_MAX after OVR_A rises", "firmware re-grants every ≥ T_MIN_RESET until B closes (rate limited by hardware)"),
        ("R3", "R1", "NTC inhibit / permit lost / WDO", "/CE high → OVR_A low (R_OD 15 k): override off at once", "off", "no charge, no discharge"),
        ("R4", "R1", "V_PRE lost", "override off; latches keep their state", "latch keeps state", "no reset without line power + grant"),
        ("R5", "A latched by TMP_A", "grant edges while hot", "/CLR_A low: edges ignored; Q_T_A keeps CHG_A off; DSG_A off", "per its own state", "no charge, no discharge through A until cool **and** a new edge"),
        ("R6", "TMP_A hot during charge", "—", "TRIP_A low → U_LA clears → DSG_A off, CHG_A off (Q_T_A)", "TMP_B (if hot) → DSG_B, Q_FB off", "charge stops; override cannot bypass"),
        ("R7", "SC_A latched after a short", "fault removed", "U_LA stays clear (no voltage/current path sets it); firmware confirms by readback that PACK+ ≈ cell and the P − N drop is 0, waits ≥ T_MIN_RESET, then grants: the edge sets U_LA", "per its own latch (same rule)", "no deadlock; at most one closure per T_MIN_RESET; FW-RST limits 3 per hour"),
        ("R8", "cell < ~2.08 V (VDD below the comparator minimum)", "CHG grant", "TRIP_A/QL_A undefined; QL_A low keeps CHG_A off (charge via the override cannot pass CHG_A); QL_A high: as R1", "SS14", "service case below the 2.20 V rating; the TMP_A block is not credited — hot charge bounded by TCO2, NTC hot (/CE) and CC ≤ 192 mA"),
        ("R9", "B latched by OC", "fault removed", "on", "stays off until a registered grant edge with UVOC_B high", "no automatic retry (10c monostable removed)"),
        ("R10", "B opened by TMP_B", "cools", "per A", "HB non-latching: DSG_B recloses when TMP_B releases (QL_B still set)", "TMP_B is a thermal limit, not a fault latch; TMP_A is the latched thermal cut"),
    ):
        pr("| " + " | ".join(h) + " |")
    pr("")

    # ---- 9. permits (unchanged from 10b/10c)
    p, PM = C.PB, C.PM
    pr("## 9. Permits (unchanged from 10c)\n")
    pr("| Quantity | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| Stale DC input: hold to VT− min + consumer 1 ms | **{p['t_dc']*1e3:.0f} ms** | ≤ 500 ms | {yn(p['t_dc'] <= 0.5)} |")
    pr(f"| Stale command with bursts still running | **{p['t_off']*1e3:.0f} ms** | ≤ 500 ms | {yn(p['t_off'] <= 0.5)} |")
    pr(f"| Slow-corner trough | {p['trough']:.2f} V | > VT+ max {p['vtp_max']:.2f} + 0.15 | {yn(p['trough'] >= p['vtp_max'] + 0.15)} |")
    pr(f"| Fresh grant, slow corner | ≤ {p['n_late']} ticks | ≥ 2 | {yn(p['n_late'] >= 2)} |")
    pr(f"| Dead time | {p['dead_min']*1e3:.0f}–{p['dead_max']*1e3:.0f} ms | > 1 ms | {yn(p['dead_min'] > 1e-3)} |")
    pr("")

    # ---- 10. readback
    i_cl = (R.CELL_VMAX + 1.6 + 0.3)/R_RB_MIN
    g["I_CL"] = i_cl
    pr("## 10. Readback\n")
    pr("TLV9004 followers on 3V3 (reader domain), input-only. Taps: CP_S (10 M / R_Cb from CELL+_T), CELL−_T via R_ser2a + R_ser2b "
       "(2 × 110 k: no divider, the node is ≈ 0 V), P_S (R_Pt 10 M / R_Pb from P; replaces the 10c M tap so D-RLIM sees R_SH + "
       "2 R_LIM), PACK+_S. Series resistors 110 k ±1 % (L10-4 minimum 108.9 k).\n")
    pr(f"| Fault | Clamp current | ≤ 1 mA |\n|---|---|---|\n| one series resistor shorted, node 3.8 V, GND offset 1.6 V, reader 0 V | ≤ "
       f"{i_cl*1e6:.0f} µA | {yn(i_cl <= 1e-3)} |\n| divider top shorted (P_S on P) | ≤ {i_cl*1e6:.0f} µA via R_ser3 | ✓ |\n")

    # ---- 11. quiescent / install-by
    pr("## 11. Quiescent draw and install-by\n")
    pr("| Item | µA | Basis |\n|---|---|---|")
    pr(f"| Round 10c total | {C.LEAK*1e6:.2f} | store_r10c §8 |")
    for n_, v_, s_ in C.LEAK_ADD:
        if n_ in LEAK_DROP:
            pr(f"| − {n_} | −{v_*1e6:.2f} | removed |")
    pr(f"| − C_FB coupling leak (C_FB removed) | −{C_FB_OLD*1e6:.2f} | removed |")
    for n_, v_, s_ in LEAK_ADD10D:
        pr(f"| + {n_} | {v_*1e6:.2f} | {s_} |")
    pr(f"| **Total** | **{LEAK*1e6:.1f}** | |")
    c_cold = S.combo(H)[0]*S.cold(0)[0]
    d_uv = c_cold*(2.90 - (BA["uv"][2] + DA["w"]))/LEAK/86400
    install_by = 21 if d_uv >= 21 else math.floor(d_uv)
    g["INSTALL_BY"], g["D_UV"] = install_by, d_uv
    pr(f"\nShip 2.90 V worst → UV_A max {BA['uv'][2]:.3f} V + δ_A {DA['w']*1e3:.2f} mV: **{d_uv:.1f} days → install-by "
       f"{install_by} d**.\n")
    trip = LEAK + C.I_UVA + C.I_UVB + C.I_SCA
    d_tr = c_cold*(BA["uv"][0] - 2.20)/trip/86400
    pr(f"Tripped draw {trip*1e6:.0f} µA: UV_A min → 2.20 V in {d_tr:.1f} days.\n")

    # ---- 12. Must
    pr(f"## 12. Must at {CAP_CD} cd/m² (discharge path unchanged in content: 4 FETs, R_SH, 2 R_LIM, reordered)\n")
    pr(f"Discharge path at 2.5 V: {r_path10d(2.5)*1e3:.0f} mΩ; charge path {S.R_PATH_CHG*1e3:.0f} mΩ.\n")
    pr("| η | Room °C | min | margin s | over +60 s |\n|---|---|---|---|---|")
    res = {}
    for eta in (0.80, 0.85):
        for room in S.ROOM_MUST:
            tm = S.must_t(room, eta, CAP_W, step=1.0)[0]
            res[(eta, room)] = tm
            pr(f"| {eta:.2f} | {room} | {fm(tm)} | {tm - S.T_REQ:+.1f} | {tm - S.T_REQ - 60:+.1f} |")
    m80 = min(res[(0.80, r)] for r in S.ROOM_MUST) - S.T_REQ
    m85 = min(res[(0.85, r)] for r in S.ROOM_MUST) - S.T_REQ
    g["M80"], g["M85"] = m80, m85
    pr(f"\n**Must at {CAP_CD} cd/m²: η 0.80 {m80:+.1f} s (over the +60 s line {m80 - 60:+.1f} s, need ≥ +30 {yn(m80 - 60 >= 30)}); "
       f"η 0.85 {m85:+.1f} s.**\n")
    el7 = {eta: S.must_t(5, eta, CAP_W, step=10.0)[0] for eta in (0.80, 0.85)}
    g["EL7"] = el7
    pr(f"EL-7 (steady 5 °C cell, both pairs on): η 0.80 {fm(el7[0.80])} min, η 0.85 {fm(el7[0.85])} min.\n")
    ln = S.lot_normal(0.80)
    i_norm = max(x[1] for x in ln)
    g["I_NORM"] = i_norm
    pr(f"Worst filtered session current {i_norm*1e3:.0f} mA; store discharge peaks must stay < {I_PEAK_8:.2f} A (#8), "
       f"trip minima SC_A {TMIN_A:.2f} A / SC_B {TMIN_B:.2f} A.\n")
    fmin = S.VF*S.FB_LO
    vstop = S.stop_hi(S.v_res(H))
    worst = dict(a=INF, b=INF, c=INF)
    fast = False
    for attempt in (False, True):
        worst = dict(a=INF, b=INF, c=INF)
        for room in (25, 15):
            for ta in (room, room + S.RISE_MIN):
                for life in ("eol", "new-max"):
                    c, r = S.cell(H, ta, life)
                    pe = S.p_cell(S.LED_STORE_W, S.ACT, 1.232)
                    v_end = S.discharge(c, r, fmin - S.RELAX - S.settle_gap(c, r), vstop, pe, tmax=S.T_REQ)[1]
                    sa = S.charge_seq(c, r, v_end, ta, 0.10, life=life, fast=attempt)
                    sc = S.charge_seq(c, r, S.V_WORK, ta, 0.10, life=life, fast=attempt)
                    worst = dict(a=min(worst["a"], S.T_A - sa["t5s"]), b=min(worst["b"], 3600 - sa["t15s"]),
                                 c=min(worst["c"], S.T_CUT - sc["t5s"]))
        fast = attempt
        if min(worst.values()) >= 60:
            break
    g["RECH"] = (worst, fast)
    pr(f"Recharge (cadence {'adaptive 15 s' if fast else '60 s'}): worst margins (a) {worst['a']:.0f} s, (b) {worst['b']:.0f} s, "
       f"(c) {worst['c']:.0f} s.\n")

    # ---- 13. OC latched, B-OC1
    pr("## 13. OC channel (now latched) and B-OC1\n")
    i_lo, i_hi = Q.OC["i_trip"]
    pr(f"Trip {i_lo*1e3:.0f}–{i_hi*1e3:.0f} mA (incl. δ_B); normal max {i_norm*1e3:.0f} mA → margin {i_lo/i_norm:.2f} "
       f"{yn(i_lo/i_norm >= 1.25)}. C_FB/R_FBS removed: after a trip B stays off until a registered grant edge (≥ "
       f"{T_MIN_RESET:.2f} s apart). **B-OC1 stays release-blocking.** Predicted (firmware re-grants at the hardware maximum rate) [C]:\n")
    cmax = S.combo(H)[1]
    esr_new = S.combo(H)[2]*S.ESR_MIN_F
    c_eol, esr_eol = S.cell(H, 15, "eol")
    pr("| R_f Ω | Corner | pulses | mean W | sub-trip W | session kJ |\n|---|---|---|---|---|---|")
    wp, we = 0.0, 0.0
    for rf in (0.5, 1.0, 2.0, 3.0, 5.0):
        for lab, c, esr in (("new", cmax, esr_new), ("EOL 15 °C", c_eol, esr_eol)):
            r_ = oc_fault_latched(rf, c, esr, R.V_FLOAT_MAX)
            pm = max(r_["p_mean"], r_["p_pulse_mean"], r_["p_sub"])
            wp, we = max(wp, pm), max(we, r_["e"])
            pr(f"| {rf:g} | {lab} | {r_['n']} | {pm:.3f} | {r_['p_sub']:.3f} | {r_['e']/1e3:.3f} |")
    g["OCW"] = (wp, we)
    pr(f"\nPredicted worst {wp:.3f} W / {we/1e3:.3f} kJ (limits 2.2 W / 2.7 kJ {yn(wp <= 2.2 and we <= 2700)}).\n")

    # ---- 14. part count
    pr("## 14. Part count\n")
    blocks_ = []
    for r_ in COUNTED:
        if r_[2] not in blocks_:
            blocks_.append(r_[2])
    tot = len(COUNTED)
    g["TOT"] = tot
    pr("| Block | Parts | Count |\n|---|---|---|")
    for bl in blocks_:
        refs = [r_[0] for r_ in COUNTED if r_[2] == bl]
        pr(f"| {bl} | {', '.join(refs)} | {len(refs)} |")
    pr(f"| **Total** | | **{tot}** (10c 148; stop line ≈ 160 {yn(tot <= 160)}) |")
    pr(f"\nRemoved: {', '.join(sorted(DROP10D))}. Added: {', '.join(r_[0] for r_ in NEW10D)}.\n")

    # ---- 15. FMEA
    pr("## 15. FMEA\n")
    pr("### 15a. Parts (one row per part)\n")
    pr("| Ref | Part | Block | Fault(s) | Layer A after | Layer B after | Outcome |\n|---|---|---|---|---|---|---|")
    for r_ in FM_PARTS:
        pr("| " + " | ".join(r_) + " |")
    pr("\n### 15b. Nets (generated from the §15c netlist table, one row per physical net)\n")
    pr("| Net | Class | Pins | Fault(s) | Layer A after | Layer B after | Outcome |\n|---|---|---|---|---|---|---|")
    for n_ in NETS:
        pr(f"| {n_['net']} | {n_['cls']} | {' '.join(n_['pins'])} | {n_['faults']} | {n_['a']} | {n_['b']} | {n_['out']} |")
    for r_ in PERMIT_NETS:
        pr(f"| {r_[0]} | PERMIT (10c table) | (10c) | {r_[1]} | {r_[2]} | {r_[3]} | {r_[4]} |")
    pr(f"\n{len(FM_PARTS)} part rows ({len(COUNTED)} counted + {len(FM_PARTS) - len(COUNTED)} kept); {len(NETS)} netlist nets "
       f"({len(_pins)} pins, each on exactly one net: asserted) + {len(PERMIT_NETS)} permit/V_SYS nets carried from 10c. Every "
       "Layer A, Layer B, OC and readback part has at least one pin in the table (asserted). The same table is the source for the "
       "#10 netlist checks (L10-1, L10-4, L10-5).\n")
    pr("**Single faults that defeat both layers:** none among the part rows; among nets only the non-adjacent STORE_NEG bridges "
       "(L10-1) and CELL+_T ↔ PACK+ (L10-2, defeats F1/TCO1 only).\n")

    # ---- 16. DRC
    pr("## 16. DRC-enforced #10 requirements, each with a must-FAIL fixture\n")
    pr("| Rule | Requirement | Enforcement | Fixture (must FAIL) |\n|---|---|---|---|")
    pr("| L10-1 | STORE_NEG = {CELL−_T, N, L_M, P, D_B, M, D_A, GND} plus CELL−_A, CELL−_B: ≥ 0.5 mm between different nets, no via of one within 0.5 mm of another; exception only pad-to-pad inside one footprint of Q_A, Q_B, R_SH, R_LIM1, R_LIM2, R_RET_A, R_RET_B | custom rules (10c form, class updated) | `l10-1-n-gnd`, `l10-1-p-m`, `l10-1-lm-d_b`, `l10-1-cellm_a-gnd`, `l10-1-qa-track`, `l10-1-qb-qa` |")
    pr("| L10-2 | PACKP_ZONE holds PACK+, FEED1, F1_T, BQ_FB, BQ25173, TCO2, TMP_B; ≥ 1 mm PACK+ ↔ CELL+_T | rule area | `l10-2.kicad_pcb` |")
    pr("| L10-3 | R_VDD_x, R1_x, R_UT_x1, R_Ct pads ≤ 1 mm from the CELL+ tab | `tools/check_tab_feed.py` | `l10-3.kicad_pcb` |")
    pr("| L10-4 | every link between domains (CELL−_A, CELL−_B, GND, V_PRE, reader 3V3) outside the power path has ≥ 100 kΩ **minimum including tolerance** with any one part shorted (two series resistors each ≥ 100 k min, or a FET gate / BJT base behind one); 110 k 1 % → 108.9 k | `tools/check_cross_domain.py` over the §15 netlist table | `l10-4-ls.kicad_sch` (single 220 k QLS_C → QLP_G); `l10-4-qfd.kicad_sch` (Q_FN drain direct to QFB_G); `l10-4-100k.kicad_sch` (R_LS 100 k 1 % = 99 k min) |")
    pr("| L10-5 | exactly one net per cell terminal (CELL+_T, CELL−_T); only the §1 whitelisted pins; no capacitor; ≥ 0.5 mm to every other net | `tools/check_cell_raw.py` + clearance | `l10-5-extra-pin`, `l10-5-cellm-gnd`, `l10-5-second-net`, `l10-5-track` |")
    pr("| MLCC | MLCC from a low-impedance store net to CELL−/GND are series pairs; none on CELL+_T/CELL−_T; singles only behind ≥ 1 kΩ or 15 Ω R_RET (C_VDD, C_LDO, C_PORA, C_CK) | `tools/check_mlcc_pairs.py` | `l10-mlcc.kicad_sch` |")
    pr("| RB-attach | readback parts share no net with a protection string or comparator input; every reader-domain pin behind ≥ 108.9 k | netlist | `l10-rb.kicad_sch` |")
    pr("")

    # ---- 17. bench
    pr("## 17. Bench list (inputs to the prototype test plan; nothing run)\n")
    pr("| ID | What | Pass | Gate |\n|---|---|---|---|")
    for b in (("B-OC1", "0.5–5 Ω at PACK+, session state, both cell corners, latched OC, firmware re-grant at the max rate", "≤ 2.2 W at the site, ≤ 2.7 kJ, or trip", "**release-blocking**"),
              ("X-LATCH", "U_LA/U_LB: /CLR held by each source, edges ignored during the fault, set only on a CLK edge", "§4", "pre-freeze"),
              ("X-POR", "first connection at cell 2.2/3.0/3.8 V: both latches power up clear; brown-out to 1.0 V", "§4", "pre-freeze"),
              ("X-CLK", "toggle /CE at 10 Hz and hold low: reset interval and first-edge delay", f"≥ {T_MIN_RESET:.2f} s / ≤ {T_FIRST_MAX:.2f} s", "pre-freeze"),
              ("X-SCA", "SC_A trip band with R_LIM pair sense at UV min and 3.8 V; no trip at 1.11 A; τ, tpd", f"trip min ≥ 1.11 A, I_g ≤ {IG_A:.2f} A", "pre-freeze"),
              ("X-SCB", "SC_B trip band", f"≥ 1.11 A, I_g ≤ {IG_B:.2f} A", "pre-freeze"),
              ("X-REF", "TLV3011B REF_A/REF_B and VHYS, tpd at 5 mV overdrive", "≤ model [E]", "pre-freeze"),
              ("X-RRET", "R_RET_A/B drop in each state (δ)", f"≤ {max(DA['sc'], DB['oc'])*1e3:.1f} mV", "pre-freeze"),
              ("X-QFB", "Q_FB V_SG and drop at I_SET max, restart state", "≥ 2.65 V, ≤ 19 mV", "pre-freeze"),
              ("X-SAG", "UV_B sag response at the cells credited by UV_B sag only", "≤ hold", "pre-freeze"),
              ("X-RON", "AON5820 R_DS(on) at V_GS 1.5–2.5 V hot; pin map", "≤ model", "pre-freeze"),
              ("X-RLIM", "WSL2512 single pulse at the §5 energy", "drift ≤ 0.5 %", "pre-freeze"),
              ("X-SOA", "AON5820 single pulse at I_pk for the §5 times", "ΔTj ≤ 60 K", "pre-freeze"),
              ("D-RLIM", "firmware R_SH + 2 R_LIM check via RB_IN2/RB_IN3", "detects one short", "pre-freeze"),
              ("X-PDN / X-RAMP", "gate levels during VDD power-down / slow ramp", "V_GS ≤ 0.2 V", "pre-freeze"),
              ("X-OVR", "override chain and OVR_A release with R_OD 15 k", "§7", "pre-freeze"),
              ("B-T10 / B-T11", "sensor gradients; charger-fed PACK+ fault hot-spot", "10c limits", "pre-freeze"),
              ("X-F1, X-SS14, X-CVDD, X-ICES, X-IOFF, X-TCO, X-RSH", "as 10c", "as 10c", "as 10c")):
        pr("| " + " | ".join(b) + " |")
    pr("")

    # ---- 18. boundaries
    pr("## 18. #10 boundary and #8 handoff changes (10c → 10d)\n")
    pr("| Item | 10c | 10d |\n|---|---|---|")
    pr("| #10 cell nets | CELL+, CELL+_KA/KB/FA/FB/S; CELL− + CELL−_KA/KB | **one net per terminal (CELL+_T, CELL−_T) with a pin whitelist (L10-5 rewritten)**; layer references CELL−_A/CELL−_B via R_RET_x 15 Ω 2512 |")
    pr("| #10 chain | … –CHG_A– S_A –R_LIM1– L_M –R_LIM2– GND | **CELL−_T –R_SH– N –R_LIM1– L_M –R_LIM2– P –pair B– M –pair A– GND**; S_A removed, P added (L10-1 class) |")
    pr("| #10 L10-4 | ≥ 100 k nominal | **≥ 100 k minimum incl. tolerance (110 k 1 %)**; R_QFD added at HB/Q_FN; 2 new fixtures |")
    pr("| #10 netlist | hand-written net rows | **§15 netlist table is the source for the FMEA and the netlist checks** |")
    pr("| #10 placement | — | U_LA/U_CKA with layer A, U_LB/U_CKB with layer B; R_CKB is the only A → B trace; SC_A dividers Kelvin at the R_LIM N/P pads; C_CK 10 µF 0805 X7R ×2, C_PORA 10 µF 0805 X7R |")
    pr(f"| #8 handoff | peaks < 1.11 A; OC auto-retry | **peaks < {I_PEAK_8:.2f} A (SC_A {TMIN_A:.2f} / SC_B {TMIN_B:.2f} A min)**; cap {CAP_CD} cd/m²; install-by {install_by} d |")
    pr("| #8 firmware (FW-RST) | — | **new:** latched trips (SC_A, TMP_A, SC_B, OC, UV_B) need a grant edge after the fault is gone; hold a grant ≥ "
       f"{T_FIRST_MAX:.2f} s; re-grant to restart B after UV_B; ≤ 3 resets/h then service; D-RLIM readback check |")
    pr("")

    # ---- 19. sourcing
    pr("## 19. Sourcing alternates and sourcing_risk\n")
    pr("| Part | Selected | Alternate(s) | Status |\n|---|---|---|---|")
    for r_ in (("SN74AUP1G74 ×2 (new)", "TI SN74AUP1G74DCKR", "Nexperia 74AUP1G74GW [U pin/threshold]", "sourcing_risk"),
               ("SN74AUP1G17 ×2 (new)", "TI SN74AUP1G17DCKR", "Nexperia 74AUP1G17GW [U]", "sourcing_risk"),
               ("TLV3011B ×2 (U_SC new, U_CMP)", "TI TLV3011BIDBVR", "TLV3012B (push-pull: not for the wired-OR) — none OD [U]", "sourcing_risk"),
               ("15 Ω 1 % 2512 1 W ×2 (R_RET)", "Yageo RC2512FK-0715RL [U stock]", "Vishay CRCW251215R0FKEG [U]", "sourcing_risk"),
               ("110 k 1 % 0603 (R_LS, R_ser, R_QFD)", "any", "—", "low"),
               ("10 µF X7R 0805 6.3 V (C_CK ×2, C_PORA)", "Murata GRM21 [U]", "Samsung CL21 [U]", "sourcing_risk"),
               ("TLV7042 (NTC)", "0 stock", "TLV7042DGKR; MCP6542 [U]", "sourcing_risk"),
               ("F1", "Schurter 3403.0168 (0 stock)", "same pre-arc gates and ≥ 100 A breaking [U]", "sourcing_risk"),
               ("BQ25173", "thin", "none pin-compatible", "sourcing_risk"),
               ("AON5820 ×2", "C115839 (lifecycle [U])", "WSD2012DN25 [U]", "sourcing_risk"),
               ("WSL2512R0300FEA ×2", "Vishay", "RALEC LR2512-22R030F4; FH MFL12HR030FT [U pulse]", "sourcing_risk"),
               ("TPS7A0233P ×2, SN74AUP1G3208, 1G08, 2G02, TLV7041, DMG1013T/1012T, DMG2305UX, MMBT3904", "as 10c", "as 10c", "sourcing_risk")):
        pr("| " + " | ".join(r_) + " |")
    pr("")

    # ---- 20. summary
    pr("## 20. Summary line\n")
    pr(f"Round 10d: cap {CAP_CD} cd/m²; Must η 0.80 {m80:+.1f} s (+60 line {m80 - 60:+.1f} s), η 0.85 {m85:+.1f} s; recharge (a) "
       f"{worst['a']:.0f} / (b) {worst['b']:.0f} / (c) {worst['c']:.0f} s; parts {tot} (10c 148); install-by {install_by} d "
       f"(calc {d_uv:.1f}); quiescent {LEAK*1e6:.1f} µA; trip min SC_A {TMIN_A:.2f} A / SC_B {TMIN_B:.2f} A; envelope "
       f"{yn(ok_env)} (R_LIM ≤ {e_cell*1e3:.1f} mJ unclipped; 10c reconcile {ec*1e3:.1f} → {ef*1e3:.1f} mJ); B restart margin "
       f"{hr - C.NEED_HR:.3f} V; override margin {m_ovr:.3f} V; Q_T_A margin {m_qta:.3f} V; T_MIN_RESET {T_MIN_RESET:.2f} s; "
       f"POR ratio {min(holds)/ramp:.1f}; readback clamp ≤ {i_cl*1e6:.0f} µA; max raw-net short {max(wmax, P_RET_BRIDGE):.2f} W; "
       f"EL-7 η 0.80 {fm(el7[0.80])} min; OC predicted {wp:.3f} W / {we/1e3:.3f} kJ (B-OC1).")


if __name__ == "__main__":
    main()
