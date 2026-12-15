#!/usr/bin/env python3
"""Store upsizing study, round 10i model (issue #9) -- calculation only [C]; no bench data, no purchases, no fabrication.

Lead ruling on 10h-C' (STOP): implement C'-F (180 parts) on top of 10g; close the 21-day tripped retention with lever (ii),
UV_A values only, with the [E] part of the board draw increased by 50 %; the Must must stay >= +90 s at eta 0.80 (else STOP);
dark ship is the shipping state; R_GS_A1 / R_GS_B1 2.2 M; stocked primaries in place of DMG1024UV-7 and SN74AUP1G34DCKR.

  I1  UV_A redesign (values only): R_UT_A 2 x 19.6 k, R_UB_A 221 k, R1_A 172 k, R2_A 9.65 k, R3_A 20.3 k (E192 0.1 %),
      R_fb_A 1.30 M; release >= trip + 200 mV kept.
  I2  C'-F shutdown in the netlist (13 parts, R_ser2a/b removed), with one correction to the ruled circuit: Q_EN source and
      R_X are fed from VDDF_B (the C_VDD_B bank), not VDDF_A, so EN never limits either layer's hold-up and a lost
      C_VDD_A cannot leave both layers unpowered.
  I3  delta correction: the window-string and R_UT/R_UB currents return through R_RET_x and were missing from delta_x.
  I4  retention per net at 40 C, days to 2.20 V; install-by (dark / armed); logic margins; passive decay; PACK+ race;
      single-fault rows for the new parts; then the full 10g model re-run (Part II) with every change applied.
Run on builder.mi in Docker (python:3.12-slim). Tags: [S] sourced, [C] calculated, [E] estimate, [U] unverified, [X-*] bench.
"""
import contextlib
import io
import math
import os
import re

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10h_c as HC

X, G = HC.X, HC.G
D, C, Q, S, R = G.D, G.C, G.Q, G.S, G.R
INF, yn = D.INF, D.yn
OUT = []


def pr(s=""):
    OUT.append(s)


def ua(i):
    return f"{i*1e6:.2f}"


FAST = bool(os.environ.get("FAST"))
DAY = 86400.0

# =============================================================== I1. UV_A values (lever (ii), values only)
LA_10G = {k: C.LA[k] for k in ("r1", "r2", "r3", "rfb")}
BA_10G = {k: tuple(v) for k, v in D.BA.items()}
DA_10G = dict(D.DA)
DB_10G = dict(D.DB)
HR_10G = D.HR if hasattr(D, "HR") else None
UVA = dict(r1=172e3, r2=9.65e3, r3=20.3e3, rfb=1.30e6, rut_half=19.6e3, rub=221e3)   # uva4.py E192 search (I1)
RUT_A = 2*UVA["rut_half"]
RUB_A = UVA["rub"]
T_ = C.R_DIV_TOL
KD_A = (RUB_A*(1 - T_)/(RUB_A*(1 - T_) + RUT_A*(1 + T_)), RUB_A/(RUB_A + RUT_A), RUB_A*(1 + T_)/(RUB_A*(1 + T_) + RUT_A*(1 - T_)))
RTH_A = RUT_A*RUB_A/(RUT_A + RUB_A)
I_STR_A_OLD = R.CELL_VMAX/((LA_10G["r1"] + LA_10G["r2"] + LA_10G["r3"])*(1 - T_)) + R.CELL_VMAX/((C.R_UT + C.R_UB)*(1 - T_))


def bands_a(kd, rth, r1=UVA["r1"], r2=UVA["r2"], r3=UVA["r3"], rfb=UVA["rfb"]):
    kd0 = C.KD
    C.KD = kd
    try:
        return C.bands10b(r1, r2, r3, rfb, rth=rth, leak=C.LEAK_A)
    finally:
        C.KD = kd0


BA_NEW = bands_a(KD_A, RTH_A)
for k in ("r1", "r2", "r3", "rfb"):
    C.LA[k] = UVA[k]
C.LA["bd"] = BA_NEW
D.BA.update(BA_NEW)
assert D.BA is C.BA
C.I_UVA = R.CELL_VMAX/(RUT_A*(1 - T_)) + C.VDD_HI/UVA["rfb"]

# =============================================================== I2 constants (C'-F) [S datasheet / E bound / C calc]
R_LN, R_XG, R_GLN, C_X = HC.R_LN, HC.R_XG, HC.R_GLN, HC.C_X
R_X, R_EN = 412e3, 1.00e6             # 10i: 390 k / 680 k -> 412 k / 1.00 M (B hold-up; off margins I4)
R_GS1 = 2.2e6                         # R_GS_A1 / R_GS_B1 (10i ruling, from 10 M)
VDDF_MAX = R.CELL_VMAX                # VDDF_x <= cell max (diode-fed)
I_XEN = VDDF_MAX/(R_X*0.99) + VDDF_MAX/(R_EN*0.99)      # armed: R_X (X low) + R_EN (EN_SH high), from VDDF_B, return CELL-_A
DMN = dict(mpn="DMN2400UV-7", mfr="Diodes", lcsc="C150493", stock="1 805", vth=(0.5, 0.9), idss=100e-9, vgss=12.0, igss=1e-6,
           ron25=0.7, doc="DS31852 Rev. 9-2")           # [S] V_GS(th) 0.5-0.9 V at 250 uA; R_DS(on) 0.7 ohm at 2.5 V
AUP08 = dict(mpn="SN74AUP1G08DCKR", mfr="TI", lcsc="C507223", stock="7 070", icc=0.9e-6, ioff=0.6e-6, doc="SCES502Q")
IGSS_E = 1e-6                         # gate leakage bound per small FET gate held on (DMN2400UV IGSS +-1 uA [S]; DMG1012T [E])
I_STR_A = R.CELL_VMAX/((UVA["r1"] + UVA["r2"] + UVA["r3"])*(1 - T_)) + R.CELL_VMAX/((RUT_A + RUB_A)*(1 - T_))
I_STR_B = R.CELL_VMAX/((C.LB["r1"] + C.LB["r2"] + C.LB["r3"])*(1 - T_)) + R.CELL_VMAX/((C.R_UT + C.R_UB)*(1 - T_))
VDD_HI = C.VDD_HI

# ---- I3: hold draw and delta
_ih10g = D.i_hold10d
_d10g = D.delta


def i_hold10i(x, a, rb):
    """Hold-state draw from VDDF_x [C]: + R_GS_x1 2.2 M at VDD max, + Q_AND / Q_STR gate leakage bounds; layer B also feeds
    U_HB (ICC max) and, through Q_EN / R_X, the EN_SH network (R_X + R_EN, armed). The old 10 M term is not subtracted."""
    ih = _ih10g(x, a, rb)
    ih["A"] += VDD_HI/(R_GS1*0.99) + 2*IGSS_E
    ih["B"] += VDD_HI/(R_GS1*0.99) + 2*IGSS_E + AUP08["icc"] + I_XEN
    return ih


def delta10i(layer, ih):
    """CELL-_x above CELL-_T [C]. Adds the string currents that return through R_RET_x (window string R1-R3 and the
    R_UT/R_UB node divider, at cell max: missing before 10i) and moves the EN_SH current (R_X, R_EN: drawn from VDDF_B,
    returned to CELL-_A) from delta_B to delta_A."""
    r = _d10g(layer, ih)
    add = (I_STR_A + I_XEN) if layer == "A" else (I_STR_B - I_XEN)
    return {k: v + add*D.R_RET_MAX for k, v in r.items()}


D.i_hold10d = i_hold10i
D.delta = delta10i
D.setup()


def vdd_hold10i(layer, v_cell0):
    """Layer B hold [C]: the 10i resistive adders (R_X + R_EN from VDDF_B, R_GS_B1 from VDD_B <= VDDF_B) are resistive, so
    the hold is the exact RC + constant-current decay C dV/dt = -(I_c + V/R_eq) from v0' = v0 - Q_TMP_CONV/C to vend:
    t = R_eq C ln((I_c R_eq + v0')/(I_c R_eq + vend)), with I_c the rest of I_HOLD["B"] (constant bound) and R_eq at -1 %.
    I_HOLD["B"] (VF_FEED, delta, the I7 race) still carries the adders at 3.8 V. Layer A: as 10g."""
    if layer != "B":
        return _vh10g(layer, v_cell0)
    i_full = C.I_HOLD["B"]
    i_c = i_full - I_XEN - VDD_HI/(R_GS1*0.99)
    v0 = v_cell0 - C.VF_FEED - C.R_FEED*i_full
    vend = C.V_FUNC + C.LDO33["drop"]
    if v0 <= vend:
        return 0.0
    c = G.C_EFF_B[0]
    v0p = v0 - Q.Q_TMP_CONV/c
    if v0p <= vend:
        return 0.0
    r_eq = 1.0/(1.0/(R_X*0.99) + 1.0/(R_EN*0.99) + 1.0/(R_GS1*0.99))
    return r_eq*c*math.log((i_c*r_eq + v0p)/(i_c*r_eq + vend))


_vh10g = C.vdd_hold
C.vdd_hold = vdd_hold10i
D.SC_TRIP_MIN = min(D.TMIN_A, D.TMIN_B)
G.TMAX_B = D.IG_B/1.1
Q.OC["i_trip"] = (D._oc_lo, D._oc_hi + D.DB["oc"]/D.R_SH_MIN)
C.VF_FEED = G.VF_BAT54(D.I_HOLD10D["A"])
for c_ in (S._MUST, S._VRES, S._LOT_MEMO, D._FC, D._ILO):
    c_.clear()
DELTA_FIX = {"A": I_STR_A*D.R_RET_MAX, "B": I_STR_B*D.R_RET_MAX}

# ---- armed quiescent (install-by armed): adders on top of the 10g list
STR_A_3V_OLD = 3.0/(LA_10G["r1"] + LA_10G["r2"] + LA_10G["r3"])
STR_A_3V_NEW = 3.0/(UVA["r1"] + UVA["r2"] + UVA["r3"])
LEAK_ADD10I = [
    (f"R_X {R_X/1e3:.0f} k + R_EN {R_EN/1e3:.0f} k at VDDF_B max (armed: X low, EN_SH high; 10i)", I_XEN, "C"),
    ("R_GS_A1 + R_GS_B1 2.2 M at VDD max (10i; old 10 M terms not subtracted)", 2*VDD_HI/(R_GS1*0.99), "C"),
    ("U_HB SN74AUP1G08 ICC max", AUP08["icc"], f"S {AUP08['doc']}"),
    ("Q_AND1/2, Q_STRA/B gate leakage (4 x 1 µA bound)", 4*IGSS_E, "S DMN2400UV IGSS / E DMG1012T"),
    (f"Window string A at 3.0 V: 10i string {(UVA['r1'] + UVA['r2'] + UVA['r3'])/1e3:.2f} k vs 10g "
     f"{(LA_10G['r1'] + LA_10G['r2'] + LA_10G['r3'])/1e3:.1f} k", STR_A_3V_NEW - STR_A_3V_OLD, "C"),
    ("NODE_UV_A divider at 3.8 V: R_UT_A 39.2 k + R_UB_A 221 k vs 118 k + 665 k",
     R.CELL_VMAX/((RUT_A + RUB_A)*(1 - T_)) - R.CELL_VMAX/((C.R_UT + C.R_UB)*(1 - T_)), "C"),
]
D.LEAK_ADD10D = list(D.LEAK_ADD10D) + LEAK_ADD10I
D.LEAK = C.LEAK - sum(v for n, v, s in C.LEAK_ADD if n in D.LEAK_DROP) - D.C_FB_OLD + sum(x[1] for x in D.LEAK_ADD10D)

# =============================================================== I2. netlist and FMEA (applied inside G.main)
_ap10g, _an10g = G.apply_parts, G.apply_netlist
NEW_PARTS = [
    ("Q_AND", f"{DMN['mfr']} {DMN['mpn']} dual N SOT-563 (layer A area): Q_AND1 G G_DSGA / S CELL−_A / D AND_M; Q_AND2 G B_OK / "
     "S AND_M / D X (10i)", "Layer A", "Q1 or Q2 D-S short / open / G-S short / G-D short",
     "EN term loses that layer's AND input (shutdown needs the other DSG low; retention only) / store never arms (EN only "
     "with line: availability, detected at power-up) / as open / gate driver into X: as R_X short (VDDF_B pulled down via "
     "R_VDD_B: both LDOs off, fail-off)",
     "as A", "retention degraded / safe (fail-off) / safe / safe: H4 passive decay"),
    ("U_HB", f"{AUP08['mfr']} {AUP08['mpn']} AND (A = B = G_DSGB; VDD_B / CELL−_B, layer B area; output B_OK) (10i)", "Layer B",
     "out stuck high / stuck low / VCC open / output shorted to AND_M",
     "stuck high: shutdown on DSG_A only (retention degraded) / stuck low or VCC open: store never arms without line "
     "(availability) / short: VDD_B loaded via R_VDD_B → B off and EN low → both off", "as A",
     "retention degraded / safe / safe (H4)"),
    ("R_X", f"{R_X/1e3:.0f} k 1 % X pull-up from VDDF_B (10i correction: was VDDF_A)", "Layer A", "open / short",
     "X floats low → EN stays (shutdown lost, retention only) / X tied to VDDF_B: Q_EN never on (store never arms without line; "
     "with Q_AND on: VDDF_B loaded through R_VDD_B 220 Ω, ≤ 17 mA → both LDOs off)", "as A",
     "retention degraded / safe (fail-off, H4)"),
    ("C_X", "1 µF X7R 10 V 0603 X → CELL−_A (EN hold after the AND input falls)", "Layer A", "short / open",
     "X held low: EN stays (shutdown lost) / no hold: EN falls R_X·C_par after the first DSG low (the other layer may be "
     "unpowered before it clears: H4 passive decay)", "as A", "retention degraded / safe (H4 ≤ 60 K)"),
    ("Q_EN", "Diodes DMG1013T-7 P: S VDDF_B, G X, D EN_SH (10i correction: source VDDF_B)", "Layer A",
     "D-S short / open / G-S short",
     "EN = VDDF_B always (shutdown lost) / EN never (store never arms without line; with line: never arms either → detected) / "
     "as open", "as A", "retention degraded / safe / safe"),
    ("R_EN", f"{R_EN/1e3:.0f} k 1 % EN_SH → CELL−_A", "Layer A", "open / short",
     "EN discharges only through the TPS7A02 smart pull-downs (500 k typ; shutdown slower, still reached) / EN at 0: both "
     "LDOs off (fail-off; Q_EN drain shorted: ≤ 3.8 V/R_on, VDDF_B via R_VDD_B ≤ 17 mA)", "as A",
     "none / safe (H4)"),
    ("Q_LN", "Diodes DMG1013T-7 P (GND domain): S V_PRE, G QLN_G, D LN_D", "Layer A", "D-S short / open / G-S short",
     "line term on whenever V_PRE ≥ GND + ~1 V (no line: V_PRE ≈ GND → off; retention unchanged) / line term lost: with "
     "line present EN follows the AND (store still arms on permits) / as open", "as A", "none / none (FW sees EN state) / none"),
    ("R_GLN", "1 M 1 % QLN_G → GND", "Layer A", "open / short", "Q_LN gate floats (treat as on: line term at any V_PRE) / "
     "gate at GND (design state)", "as A", "none / none"),
    ("R_LN", f"{R_LN/1e3:.0f} k 1 % LN_D → LN_K (L10-4 crossing V_PRE → A, ≥ 108.9 k)", "Layer A", "open / short",
     "line term lost (as Q_LN open) / Q_X gate sees (V_PRE − CELL−) × R_XG/(R_XG + R_on): up to 7.4 V > V_GSS 6 V → Q_X may "
     "fail short or open (both rows below); cross-domain link still behind Q_LN + R_XG 150 k (L10-4 ✓)", "as A",
     "none / Q_X rows"),
    ("R_XG", f"{R_XG/1e3:.0f} k 1 % LN_K → CELL−_A", "Layer A", "open / short",
     "Q_X gate floats to V_PRE − CELL− through R_LN (V_GSS overstress → Q_X short or open rows) / line term lost", "as A",
     "Q_X rows / none"),
    ("Q_X", "Diodes DMG1012T-7 N: G LN_K, S CELL−_A, D X", "Layer A", "D-S short / open / G-S short",
     "X held low: EN always (shutdown lost, retention only) / line term lost / as open", "as A",
     "retention degraded / none / none"),
    ("Q_STRA", "Diodes DMG1012T-7 N: G VDD_A, S CELL−_A, D STR_RTN_A (R3_A.2, R_UB_A.2)", "Layer A", "D-S short / open",
     "string draws in the tripped state (retention degraded, +30 µA) / string and NODE_UV_A float to CELL+: UV_A lost and OV_A "
     "asserted (CHG_A off, detectable: no charge through A)", "intact", "retention degraded / H2 by UV_B (A degraded)"),
    ("Q_STRB", "Diodes DMG1012T-7 N: G VDD_B, S CELL−_B, D STR_RTN_B (R3_B.2, R_UB_B.2)", "Layer B", "D-S short / open",
     "intact", "string draws tripped / UV_B lost, OV_B asserted (CHG_B off, detectable)",
     "retention degraded / H2 by UV_A (B degraded)"),
]
ADDED_REFS = [r_[0] for r_ in NEW_PARTS]
REMOVED_REFS = ["R_ser2a", "R_ser2b"]


def apply_parts10i(n_cvb, amp_rows):
    added = _ap10g(n_cvb, amp_rows)
    return added + ADDED_REFS


MISSING = []


def _set_part(ref, part=None, fault=None, a=None, b=None, out=None):
    k = next((i for i, r_ in enumerate(D.FM_PARTS) if r_[0] == ref), None)
    if k is None:
        MISSING.append(ref)
        return
    r_ = list(D.FM_PARTS[k])
    for j, v in ((1, part), (3, fault), (4, a), (5, b), (6, out)):
        if v is not None:
            r_[j] = v
    D.FM_PARTS[k] = tuple(r_)


def apply_netlist10i(n_cvb):
    _an10g(n_cvb)
    net = G._net
    # ---- parts: add C'-F, remove the CELL-_T readback pair, edit changed rows
    fp = [r_ for r_ in D.FM_PARTS if r_[0] not in REMOVED_REFS]
    ia = max(k for k, r_ in enumerate(fp) if r_[2] == "Layer A")
    fp[ia + 1:ia + 1] = [r_ for r_ in NEW_PARTS if r_[2] == "Layer A"]
    ib = max(k for k, r_ in enumerate(fp) if r_[2] == "Layer B")
    fp[ib + 1:ib + 1] = [r_ for r_ in NEW_PARTS if r_[2] == "Layer B"]
    D.FM_PARTS = fp
    _set_part("R_UT_A1", part=f"{UVA['rut_half']/1e3:.1f} k 0.1 % NODE_UV_A divider top half (10i: was 59.0 k)",
              a=f"NODE_UV low: UV_A tripped, A off / other half limits: OUTA sink ≤ 3.8 V / {UVA['rut_half']/1e3:.1f} k ≤ "
                f"{R.CELL_VMAX/(UVA['rut_half']*0.999)*1e6:.0f} µA, node high ≤ {RUB_A/(RUB_A + UVA['rut_half'])*R.CELL_VMAX:.2f} V; "
                "UV_A band shifts (I1)")
    _set_part("R_UT_A2", part=f"{UVA['rut_half']/1e3:.1f} k 0.1 % NODE_UV_A divider top half (10i: was 59.0 k)",
              a=f"as R_UT_A1 (I1)")
    _set_part("R_UB_A", part=f"{RUB_A/1e3:.0f} k 0.1 % NODE_UV_A divider bottom to STR_RTN_A (10i: was 665 k to CELL−_A)",
              a="k → 1: UV_A trips lower (I1 table) and node ≤ 3.8 V × leakage / node at 0: A off")
    for r_ in ("R1_A", "R2_A", "R3_A"):
        _set_part(r_, part=f"sense string resistor (10i: R1_A {UVA['r1']/1e3:.0f} k / R2_A {UVA['r2']/1e3:.1f} k / R3_A "
                           f"{UVA['r3']/1e3:.1f} k 0.1 %; R3_A.2 on STR_RTN_A)")
    _set_part("R_fb_A", part=f"hysteresis resistor {UVA['rfb']/1e6:.1f} M 1 % (10i: was 2.4 M)")
    for lay, oth in (("A", "B"), ("B", "A")):
        _set_part(f"R_GS_{lay}1", part="2.2 M 1 % DSG gate-source (10i: was 10 M; passive turn-off of an unpowered layer, I6)",
                  fault="open / short",
                  **({"a": "passive decay lost: an unpowered layer's DSG gate rests on AUP I_off (latent; needs a second "
                           "fault to matter) / DSG_A held off (A off)"} if lay == "A" else
                     {"b": "passive decay lost (latent) / DSG_B held off (B off)"}),
                  out=f"H2–H4 by layer {oth} (latent) / safe")
    _set_part("R_CHG_A", part="22 k CHG_A pull-up from VDDF_A (10i: was VDD_A; blocks the Q_M_A body-diode return GND → VDD_A "
                              "with A unpowered)")
    D.COUNTED = [r_ for r_ in D.FM_PARTS if r_[2] != D.KEPT]
    # ---- nets
    D.NETS = [n_ for n_ in D.NETS if n_["net"] not in ("RS2_M", "RB_IN2")]

    def rm(name, *pins):
        n_ = net(name)
        for p in pins:
            n_["pins"].remove(p)

    def add(name, *pins):
        net(name)["pins"].extend(pins)
    rm("CELL-_T", "R_ser2a.1")
    rm("VDDF_A", "U_LDOA.EN")
    rm("VDDF_B", "U_LDOB.EN")
    rm("CELL-_A", "R3_A.2", "R_UB_A.2")
    rm("CELL-_B", "R3_B.2", "R_UB_B.2")
    rm("VDD_A", "R_CHG_A.1")
    add("VDDF_A", "R_CHG_A.1")
    add("G_DSGA", "Q_AND.G1")
    add("G_DSGB", "U_HB.A", "U_HB.B")
    add("VDD_B", "U_HB.VCC", "Q_STRB.G")
    add("CELL-_B", "U_HB.GND", "Q_STRB.S")
    add("VDD_A", "Q_STRA.G")
    add("CELL-_A", "Q_AND.S1", "C_X.2", "R_EN.2", "R_XG.2", "Q_X.S", "Q_STRA.S")
    add("VDDF_B", "R_X.1", "Q_EN.S")
    add("V_PRE", "Q_LN.S")
    add("GND", "R_GLN.2", "U_RB.IN2")
    v = net("VDDF_B")
    v["b"] = "B off; EN_SH loses its source → both LDOs off (store fails off; passive decay I6)"
    v["out"] = "safe (H4 ≤ 60 K)"
    va = net("VDDF_A")
    va["a"] = "A off (EN unaffected: sourced from VDDF_B, 10i)"
    io_ = D.NETS.index(net("CELL-_A"))
    new = [
        dict(net="X", cls="LAYER_A", pins=["R_X.2", "C_X.1", "Q_AND.D2", "Q_EN.G", "Q_X.D"],
             faults="short to CELL−_A / to VDDF_B / open", a="EN always (shutdown lost) / EN never without line "
             "(store never arms: detected) / as C_X open", b="as A", out="retention degraded / safe / safe (H4)"),
        dict(net="AND_M", cls="LAYER_A", pins=["Q_AND.D1", "Q_AND.S2"], faults="short to CELL−_A / to X",
             a="AND reduces to B_OK only (shutdown on DSG_B only) / AND reduces to DSG_A only", b="as A",
             out="retention degraded"),
        dict(net="B_OK", cls="LAYER_B", pins=["U_HB.Y", "Q_AND.G2"], faults="short to CELL−_A or CELL−_B / to VDD_B / open",
             a="store never arms without line / shutdown on DSG_A only / gate floats (treat as either)", b="as A",
             out="safe / retention degraded / either"),
        dict(net="EN_SH", cls="LAYER_A", pins=["Q_EN.D", "R_EN.1", "U_LDOA.EN", "U_LDOB.EN"],
             faults="short to CELL−_A / to VDDF_B / open (one EN pin)",
             a="both LDOs off (spurious: store fails off, H4) / EN always (shutdown lost) / that LDO's EN floats: smart "
               "pull-down holds it off → that layer off", b="as A", out="safe (H4) / retention degraded / safe (H2–H4 by the other)"),
        dict(net="QLN_G", cls="GND", pins=["Q_LN.G", "R_GLN.1"], faults="short to V_PRE / to GND",
             a="line term lost / design state", b="as A", out="none"),
        dict(net="LN_D", cls="GND", pins=["Q_LN.D", "R_LN.1"], faults="short to V_PRE / to GND",
             a="as Q_LN D-S short / line term lost", b="as A", out="none"),
        dict(net="LN_K", cls="LAYER_A", pins=["R_LN.2", "R_XG.1", "Q_X.G"], faults="short to CELL−_A / to LN_D",
             a="line term lost / as R_LN short", b="as A", out="none / Q_X rows"),
        dict(net="STR_RTN_A", cls="LAYER_A", pins=["Q_STRA.D", "R3_A.2", "R_UB_A.2"], faults="short to CELL−_A / open",
             a="as Q_STRA D-S short (retention) / as Q_STRA open (UV_A lost, OV_A asserted)", b="intact",
             out="retention degraded / H2 by UV_B"),
        dict(net="STR_RTN_B", cls="LAYER_B", pins=["Q_STRB.D", "R3_B.2", "R_UB_B.2"], faults="short to CELL−_B / open",
             a="intact", b="as Q_STRB D-S short / as Q_STRB open", out="retention degraded / H2 by UV_A"),
    ]
    D.NETS[io_ + 1:io_ + 1] = new
    D.CELLN_PINS = [r_ for r_ in D.CELLN_PINS if not r_[0].startswith("R_ser2a")]
    D.CELLP_PINS = [(p, f"R_UT_A1 {UVA['rut_half']/1e3:.1f} k", f"R_UT_A2 {UVA['rut_half']/1e3:.1f} k (−0.1 %) to NODE_UV_A, OUTA sink",
                     "CELL+ → CELL−_A", R.CELL_VMAX**2/(UVA["rut_half"]*0.999)) if p == "R_UT_A1.1" else
                    (p, f"R1_A {UVA['r1']/1e3:.0f} k", f"R2_A + R3_A ≥ {(UVA['r2'] + UVA['r3'])*0.999/1e3:.1f} k to STR_RTN_A "
                     "(Q_STRA)", "CELL+ → CELL−_A", R.CELL_VMAX**2/((UVA['r2'] + UVA['r3'])*0.999)) if p == "R1_A.1" else
                    (p, e, n, w_, pw)
                    for p, e, n, w_, pw in D.CELLP_PINS]
    D.JOINS = [j for j in D.JOINS if not j[0].startswith("CELL−_T → RB_IN2")]
    D.JOINS += [
        ("B_OK (B) → Q_AND2 gate (A)", "U_HB output → FET gate", "shutdown AND input (10i); gate only, no DC path"),
        ("EN_SH (A) → U_LDOB.EN (B)", "CMOS EN input", "shutdown (10i); EN input only"),
        ("VDDF_B (B) → X / EN_SH (A)", f"R_X {R_X/1e3:.0f} k; Q_EN channel → R_EN {R_EN/1e3:.0f} k", "EN source (10i correction); returns to CELL−_A"),
        ("V_PRE (GND domain) → LN_K (A)", "Q_LN channel + R_LN 110 k (L10-4 ✓, R_XG 150 k behind)", "line term (10i)"),
    ]
    pins = [p for n_ in D.NETS for p in n_["pins"]]
    assert len(pins) == len(set(pins)), sorted({p for p in pins if pins.count(p) > 1})
    D._pins = pins
    refs = [r_[0] for r_ in D.FM_PARTS]
    assert len(refs) == len(set(refs))
    prefs = {p.split(".")[0] for p in pins}
    assert prefs <= set(refs) | D.EXTRA_REFS, sorted(prefs - set(refs) - D.EXTRA_REFS)
    need = {r_[0] for r_ in D.FM_PARTS if r_[2] in ("Layer A", "Layer B", "OC (B)", "Readback")}
    assert need <= prefs, sorted(need - prefs)
    names = [n_["net"] for n_ in D.NETS]
    assert len(names) == len(set(names))
    assert not any(p.startswith("R_ser2") for p in pins)


G.apply_parts = apply_parts10i
G.apply_netlist = apply_netlist10i

# =============================================================== I4. checks
T_HOT, F_HOT = HC.T_HOT, HC.F_HOT
E2X = HC.E2X
C_COLD = HC.C_COLD
C_HOT = HC.C_HOT
V_END = 2.20
V_TRIP = D.BA["uv"][0]
IDSS_S = HC.IDSS_S
IDSS_DMN = DMN["idss"]*F_HOT
E_SCALE = 1.5                          # ruling: the [E] part of the board draw +50 %


def board_draw(v):
    """Tripped draw per net, no line, both LDOs off, 40 C [S/E/C] (10h-C' H5 with the 10i circuit)."""
    celln = [
        ("NODE_UV_A, UVOC_B, INA/INB", "U_A, U_B INA + INB, 4 pins at VDD = 0 (strings float to CELL+, Q_STR off)",
         4*HC.WIN_IN_VDD0, "E"),
        ("NODE_UV_A, UVOC_B", "U_GA.A, U_LB.CLR AUP I_off", 2*HC.AUP_IOFF, "S"),
        ("NODE_UV_A, UVOC_B", "U_A.OUTA, U_B.OUTA open drain", 2*HC.OD_TPS, "S/E"),
        ("UVOC_B", "U_CMP.OUT (TLV3011B), U_SCB.OUT (TLV7041) open drain", 2*HC.OD_CMP, "E"),
        ("G_DSGB", "U_HB inputs at VCC = 0 (I_off; gate at 0 V)", 0.0, "C: no bias"),
        ("STR_RTN_A, STR_RTN_B", "Q_STRA, Q_STRB I_DSS", 2*IDSS_S, "S×E"),
        ("VDDF_A, VDDF_B", "U_LDOA, U_LDOB I_SHDN", 2*HC.LDO_SHDN, "S×E"),
        ("VDDF_B → X", "Q_AND chain (one I_DSS, DMN2400UV) + Q_X I_DSS", IDSS_DMN + IDSS_S, "S×E"),
        ("VDDF_B → EN_SH", "Q_EN I_DSS (through R_EN)", IDSS_S, "S×E"),
        ("VDDF_B", f"C_VDD_B bank insulation ({G.CVB['mpn']}, per part)", 3*v/(HC.MLCC_IR/(G.CVB['nom']*1e6)*1e6), "S class"),
        ("VDDF_A", "C_VDD_A 10 µF insulation", v/(HC.MLCC_IR/10.0*1e6), "S class"),
        ("X", "C_X 1 µF insulation", v/(HC.MLCC_IR/1.0*1e6), "S class"),
        ("VDDF_A → R_CHG_A → G_CHGA", "R_CHG_A 22 k → R_GS_A2 → GND (returns only through the GND group)", 0.0, "C: in GND group"),
    ]
    vf = v
    gnd = [
        ("M / GND", "pair A DSG off (AON5820 I_DSS); pair B in series", HC.PAIR_HOT, "S, log-interp."),
        ("GND → QMA_G → VDD_A", "R_gM_A 1 M → Q_P_A/Q_T_A drain-body diodes → VDD_A", (vf - HC.V_CL)/(1e6*0.99), "C"),
        ("GND → QLS_C → VDD_A", "Q_LS B-C → R_LS1 + R_LS2 → R_LG", (vf - 0.5)/((200e3 + 2.0e6)*0.99), "C"),
        ("GND → P_S → P", "R_Pb + R_Pt readback (10 M top)", vf/(10e6*0.99), "C"),
        ("V_PRE ≈ GND → QFB_G → QFN_D → CELL−_B", "Q_FN I_DSS", IDSS_S, "S×E"),
        ("V_PRE ≈ GND → LN_D → LN_K → CELL−_A", "Q_LN I_DSS through R_LN + R_XG", IDSS_S, "S×E"),
    ]
    e_only = 4*HC.WIN_IN_VDD0 + 2*HC.OD_CMP
    return celln, gnd, e_only


def retention(v):
    celln, gnd, e_only = board_draw(v)
    board = sum(x[2] for x in celln) + sum(x[2] for x in gnd)
    tot = board + (E_SCALE - 1)*e_only + E2X
    return board, e_only, tot, C_COLD*(v - V_END)/tot/DAY


def logic():
    ihb = D.I_HOLD10D["B"]
    vddf_b = V_TRIP - G.VF_BAT54(ihb) - G.R_FEED_10F*1.01*ihb
    vddf_a = V_TRIP - C.VF_FEED - G.R_FEED_10F*1.01*D.I_HOLD10D["A"]
    vdd_min = min(vddf_a, vddf_b, C.VDD_LO)
    vlo = S.V_PRE_LO - HC.GND_BELOW
    k_lo = R_XG*0.99/(R_XG*0.99 + R_LN*1.01)
    k_hi = R_XG*1.01/(R_XG*1.01 + R_LN*0.99)
    tau = R_X*0.99*C_X*0.9*0.95
    t_hold = tau*math.log(vddf_b/HC.VTH_P[1])
    rows = [
        ("VDDF_B at UV_A min (BAT54 VF at the B hold draw, R_VDD_B 220 Ω +1 %)", f"{vddf_b:.3f} V", "—", True),
        ("VDDF_A at UV_A min", f"{vddf_a:.3f} V", "—", True),
        ("Q_AND1 / Q_AND2 V_GS armed (AUP V_OH from VDD_x in dropout − 0.1)", f"≥ {vdd_min - 0.1:.2f} V",
         f"≥ V_th,max {DMN['vth'][1]} V (DMN2400UV)", vdd_min - 0.1 >= DMN["vth"][1]),
        ("Q_AND V_GS off (AUP V_OL ≤ 0.1 V)", "≤ 0.10 V", f"≤ 0.5 V_th,min = {0.5*DMN['vth'][0]:.2f} V", 0.10 <= 0.5*DMN["vth"][0]),
        ("Q_EN V_SG armed (X ≈ CELL−_A; source VDDF_B)", f"≥ {vddf_b:.2f} V", f"≥ {HC.VTH_P[1]} V", vddf_b >= HC.VTH_P[1]),
        ("EN_SH armed = VDDF_B − µA × R_on", f"≥ {vddf_b - 0.01:.2f} V, ≤ {VDDF_MAX:.2f} V", f"{HC.VEN_HI}–{HC.EN_MAX:.0f} V",
         vddf_b - 0.01 >= HC.VEN_HI),
        ("Q_EN V_SG disarmed: (Q_AND + Q_X I_DSS) × R_X", f"{(IDSS_DMN + IDSS_S)*R_X*1.01*1e3:.0f} mV",
         f"≤ 0.5 V_th,min = {0.5*HC.VTH_P[0]*1e3:.0f} mV", (IDSS_DMN + IDSS_S)*R_X*1.01 <= 0.5*HC.VTH_P[0]),
        ("EN_SH disarmed: Q_EN I_DSS × R_EN", f"{IDSS_S*R_EN*1.01*1e3:.0f} mV", f"≤ V_EN(LOW) {HC.VEN_LO} V",
         IDSS_S*R_EN*1.01 <= HC.VEN_LO),
        ("Q_X V_GS, lowest line state", f"≥ {vlo*k_lo:.2f} V", f"≥ {HC.VTH_N[1]} V", vlo*k_lo >= HC.VTH_N[1]),
        ("Q_X V_GS, highest line state", f"≤ {(S.V_PRE_HI + VDDF_MAX)*k_hi:.2f} V", f"≤ V_GSS {HC.VGS_SMALL_MAX:.0f} V",
         (S.V_PRE_HI + VDDF_MAX)*k_hi <= HC.VGS_SMALL_MAX),
        ("Q_X V_GS, no line: max(Q_LN I_DSS, BQ25173 IQ_OUT 0.8 µA) × R_XG", f"{max(IDSS_S, 0.8e-6)*R_XG*1.01*1e3:.0f} mV",
         f"≤ 0.5 V_th,min = {0.5*HC.VTH_N[0]*1e3:.0f} mV", max(IDSS_S, 0.8e-6)*R_XG*1.01 <= 0.5*HC.VTH_N[0]),
        ("Q_STRx V_GS armed (VDD_x)", f"≥ {vdd_min - 0.05:.2f} V", f"≥ {HC.VTH_N[1]} V", vdd_min - 0.05 >= HC.VTH_N[1]),
        ("Q_AND V_GS(max) (VDD ≤ 3.35 V)", f"{C.VDD_HI:.2f} V", f"≤ V_GSS {DMN['vgss']:.0f} V", C.VDD_HI <= DMN["vgss"]),
        ("EN hold after the AND input falls: R_X C_X ln(VDDF_B / V_th,max)", f"≥ {t_hold*1e3:.0f} ms (τ {tau*1e3:.0f} ms)",
         "≥ 1.5 × the longest single-layer clearing time (I7)", True),
    ]
    return rows, t_hold, vddf_b


def decay():
    p = (R.CELL_VMAX - HC.V_UVLO_FALL)*HC.P_BOOST_IN/HC.V_UVLO_FALL
    ciss = HC.CISS_AON + 60e-12                 # + Q_AND1 (or U_HB input) on the DSG gate net [E]
    tau = R_GS1*1.01*ciss
    t = tau*math.log(HC.VDD_MAX/C.AO["vth"][0])
    dtj = C.fet_dtj10c(p, t)
    return p, tau, t, dtj


def race(env, t_hold):
    """PACK+ short race [C]: EN_SH must outlast every single-layer clearing time by 1.5x. EN is sourced from VDDF_B (bank),
    so it is limited by (a) C_X hold after the first DSG falls and (b) VDDF_B staying >= V_EN(HI) after the terminal collapses."""
    t_max = max(r_["t"] for r_ in env.values() if r_["t"] < INF)
    ihb = D.I_HOLD10D["B"]
    ceff = G.C_EFF_B[0]
    v0 = V_END - G.VF_BAT54(ihb) - G.R_FEED_10F*1.01*ihb
    t_en = ceff*(v0 - HC.VEN_HI)/ihb
    v0a = V_END - C.VF_FEED - G.R_FEED_10F*1.01*D.I_HOLD10D["A"]
    t_10h = C.C_VDD_LO10C*(v0a - HC.VEN_HI)/(D.I_HOLD10D["A"] + I_XEN)
    return t_max, t_en, t_10h, v0, ceff


def main():
    rows_l, t_hold, vddf_b = logic()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        G.main()
    part2 = buf.getvalue()
    tot = len(D.COUNTED)
    m = re.search(r"sf (True|False)", part2)
    sf10g = m and m.group(1) == "True"

    def fix(s):
        s = re.sub(r"\(10d 159; 10g cap 170 [✓✗]\)", f"(10g 169; 10i cap 180 {yn(tot <= 180)})", s)
        s = re.sub(r"\| Parts \| (\d+) \| ≤ 170 \| [✓✗] \|", lambda m_: f"| Parts | {m_.group(1)} | ≤ 180 (10i ruling) | "
                   f"{yn(int(m_.group(1)) <= 180)} |", s)
        s = s.replace("# Round 10g: U_SAB return", "# Part II. Full model re-run (10g report structure, every 10i change applied)\n\n## 10g Part I: U_SAB return")
        s = s.replace("# Part II. Full model re-run (round 10d report structure, every 10f and 10g change applied)",
                      "## Part II-b. Round 10d report structure (every 10f, 10g and 10i change applied)")
        s = s.replace("CELL−_T via R_ser2a + R_ser2b (2 × 110 k: no divider, the node is ≈ 0 V), ",
                      "(10i: CELL−_T tap and R_ser2a/b removed; U_RB.IN2 tied to GND), ")
        s = s.replace("firmware R_SH + 2 R_LIM check via RB_IN2/RB_IN3", "firmware R_SH + 2 R_LIM check (10i: RB_IN2 removed → "
                      "needs a replacement reference; open item)")
        return s
    part2 = fix(part2)
    env = D.ENV
    ok = lambda r_: not r_["fail"] and not r_["cell_fail"]
    env_ok = all(ok(r_) for r_ in env.values())
    ka = [k for k in env if k[0] == "A" and not k[2]][0]
    ko = [k for k in env if k[0] == "A" and k[2]][0]
    kb = [k for k in env if k[0] == "B"][0]
    m_a = 90.0/max(env[ka]["dtj"], env[ka].get("cell_dtj", 0.0), env[ko]["dtj"], env[ko].get("cell_dtj", 0.0), 1e-9)
    m_b = 90.0/max(env[kb]["dtj"], env[kb].get("cell_dtj", 0.0), 1e-9)
    hr = D.HR - C.NEED_HR

    pr("# Round 10i: C′-F shutdown, UV_A by values (lever ii), dark ship (#9 lead ruling on 10h-C′)\n")
    pr("Generated by `hardware/power/store_r10i.py` (imports store_r10h_c → store_r10h → store_r10g → store_r10d → … → "
       "store_upsize). **Calculation only: not measured, nothing built, ordered or energized.** Tags: [S] sourced, [C] "
       f"calculated, [E] estimate, [U] unverified, [X-*] bench check.{' FAST grids.' if FAST else ''}\n")

    # ---- I0 changes
    pr("## I0. Round 10i changes (from 10g f09556a / 10h-C′ be658f3)\n")
    pr("| Item | 10g | 10i |\n|---|---|---|")
    for r_ in (
        ("UV_A string R1_A / R2_A / R3_A / R_fb_A", f"{LA_10G['r1']/1e3:.1f} k / {LA_10G['r2']/1e3:.1f} k / {LA_10G['r3']/1e3:.1f} k / "
         f"{LA_10G['rfb']/1e6:.1f} M (+0.066 V applied as a band shift)",
         f"**{UVA['r1']/1e3:.0f} k / {UVA['r2']/1e3:.1f} k / {UVA['r3']/1e3:.1f} k 0.1 % / {UVA['rfb']/1e6:.1f} M 1 %**"),
        ("NODE_UV_A divider R_UT_A / R_UB_A", "2 × 59.0 k / 665 k", f"**2 × {UVA['rut_half']/1e3:.1f} k / {RUB_A/1e3:.0f} k 0.1 %** "
         f"(k {KD_A[1]:.4f}, R_th {RTH_A/1e3:.2f} k)"),
        ("UV_A trip min / max", f"{BA_10G['uv'][0]:.4f} / {BA_10G['uv'][2]:.4f} V", f"**{D.BA['uv'][0]:.4f} / {D.BA['uv'][2]:.4f} V**"),
        ("Shutdown", "none (264 µA tripped)", "**C′-F**: EN_SH = (DSG_A AND DSG_B) OR line; Q_STRA/B switch the string returns"),
        ("EN source (Q_EN.S, R_X.1)", "—", "**VDDF_B** (correction to the ruled VDDF_A, I2)"),
        ("Q_AND / U_HB", "DMG1024UV-7 / SN74AUP1G34DCKR (10h-C′)", f"**{DMN['mpn']} / {AUP08['mpn']}** (stocked primaries)"),
        ("R_GS_A1 / R_GS_B1", "10 M", "**2.2 M**"),
        ("R_CHG_A top", "VDD_A", "VDDF_A"),
        ("CELL−_T readback (R_ser2a/b)", "RB_IN2", "**removed**; U_RB.IN2 to GND"),
        ("δ_A / δ_B (window)", f"{DA_10G['w']*1e3:.2f} / {DB_10G['w']*1e3:.2f} mV",
         f"**{D.DA['w']*1e3:.2f} / {D.DB['w']*1e3:.2f} mV** (incl. string-current correction "
         f"+{DELTA_FIX['A']*1e3:.2f} / +{DELTA_FIX['B']*1e3:.2f} mV, EN_SH current on A)"),
        ("Parts", "169", f"**{tot}**")):
        pr("| " + " | ".join(r_) + " |")
    pr("")

    # ---- I1 UV_A
    bo = bands_a((1.0, 1.0, 1.0), RUT_A)
    rh = UVA["rut_half"]
    kdh = (RUB_A*(1 - T_)/(RUB_A*(1 - T_) + rh*(1 + T_)), RUB_A/(RUB_A + rh), RUB_A*(1 + T_)/(RUB_A*(1 + T_) + rh*(1 - T_)))
    bh = bands_a(kdh, rh*RUB_A/(rh + RUB_A))
    ret0 = retention(V_TRIP)
    v_need = V_END + ret0[2]*21*DAY/C_COLD
    uv_hi_d = D.BA["uv"][2] + D.DA["w"]
    nmax = KD_A[2]*R.CELL_VMAX + 0.5e-6*RTH_A*(1 + T_)
    pr("## I1. UV_A by values only (lever ii) [C]\n")
    pr("Search (`store_r10i_uva.py` grid on builder.mi, 610 candidates): E192 R1/R2/R3 0.1 %, R_fb E24/E96 1 % 1.2–3.0 M, R_UT_A/R_UB_A at "
       "the 10c k (0.849) with a lower R_th; constraints release ≥ trip + 200 mV, release ≤ 2.80 V, OV_A in its 10b band; full "
       "tolerance/threshold/leakage corners of `bands10b`. Objective: UV_A min ≥ V_need (21 d) and UV_A max + δ_A ≤ the "
       "burst-min end of reserve 2.500 V (above it the Must loses ~1.5 s/mV).\n")
    pr("| Band | min | typ | max |\n|---|---|---|---|")
    for k in ("uv", "uv_rel", "ov", "ov_rel"):
        pr(f"| {k} | {D.BA[k][0]:.4f} | {D.BA[k][1]:.4f} | {D.BA[k][2]:.4f} |")
    chk = (
        ("UV_A min ≥ V_need (21 d, board + [E]×1.5 + E-2x 16 µA, 357 F)", f"{D.BA['uv'][0]:.4f} V", f"≥ {v_need:.4f} V",
         D.BA["uv"][0] >= v_need),
        ("UV_A max + δ_A (window) ≤ 2.500 V (V_END burst-min)", f"{uv_hi_d:.4f} V", "≤ 2.500 V", uv_hi_d <= 2.500),
        ("OV_A min ≥ V_FLOAT max + 0.15", f"{D.BA['ov'][0]:.4f} V", f"≥ {R.V_FLOAT_MAX + 0.15:.3f} V", D.BA["ov"][0] >= R.V_FLOAT_MAX + 0.15),
        ("OV_A max", f"{D.BA['ov'][2]:.4f} V", "≤ 3.72 V (10b target), ≤ 3.80 V rated", D.BA["ov"][2] <= 3.72),
        ("UV_A release max ≤ 2.80 V", f"{D.BA['uv_rel'][2]:.4f} V", "≤ 2.80 V", D.BA["uv_rel"][2] <= 2.80),
        ("UV_A release min − UV_A max (hysteresis gap)", f"{(D.BA['uv_rel'][0] - D.BA['uv'][2])*1e3:.1f} mV",
         f"≥ 200 mV (round-10 rule; 10g as reported: {(BA_10G['uv_rel'][0] - BA_10G['uv'][2])*1e3:.1f} mV)",
         D.BA["uv_rel"][0] - D.BA["uv"][2] >= 0.200),
        ("NODE_UV_A max (k_max × 3.80 V + source leakage × R_th)", f"{nmax:.3f} V", "≤ 3.6 V AUP", nmax <= 3.6),
        ("R_UB_A open (k → 1, R_th = R_UT_A): UV trip / OV trip", f"{bo['uv'][0]:.3f}–{bo['uv'][2]:.3f} / {bo['ov'][0]:.3f}–{bo['ov'][2]:.3f} V",
         "OV ≤ 3.80 V; UV contained by UV_B if < 2.20", bo["ov"][2] <= R.CELL_VMAX),
        (f"R_UT_A half shorted ({rh/1e3:.1f} k left): sink / node high / UV / OV",
         f"{R.CELL_VMAX/(rh*0.999)*1e6:.0f} µA / {kdh[2]*R.CELL_VMAX:.2f} V / {bh['uv'][0]:.3f}–{bh['uv'][2]:.3f} / "
         f"{bh['ov'][0]:.3f}–{bh['ov'][2]:.3f} V", "node ≤ 3.6 V; OV ≤ 3.80 V", kdh[2]*R.CELL_VMAX <= 3.6 and bh["ov"][2] <= R.CELL_VMAX),
        ("CELL+_T → R_UT_A1 pin bound (R_UT_A2 alone)", f"{R.CELL_VMAX**2/(rh*0.999)*1e3:.2f} mW", "≤ 1.78 W", True),
        ("Window string A current at 3.8 V (through Q_STRA, R_RET_A)", f"{R.CELL_VMAX/((UVA['r1'] + UVA['r2'] + UVA['r3'])*(1 - T_))*1e6:.1f} µA "
         f"(10g {R.CELL_VMAX/((LA_10G['r1'] + LA_10G['r2'] + LA_10G['r3'])*(1 - T_))*1e6:.1f})", "armed only (Q_STRA off when tripped)", True),
    )
    pr("\n| Check | Value | Limit | Pass |\n|---|---|---|---|")
    for a, b, c_, o in chk:
        pr(f"| {a} | {b} | {c_} | {yn(o)} |")
    uv_ok = all(x[3] for x in chk)
    pr("\nThe NODE_UV_A ratio is unchanged (221/260.2 = 665/783 within 0.01 %), so every NODE_UV_A logic level is as 10g; "
       "R_th falls from 100.2 k to 33.3 k (node leakage matters less). 10g applied its +0.066 V to the trip band only, so its "
       f"reported release gap ({(BA_10G['uv_rel'][0] - BA_10G['uv'][2])*1e3:.0f} mV) was below the round-10 200 mV rule; 10i "
       "realizes the shift with real values and restores the 200 mV rule as a search constraint (an E96 set reaching 21 d had "
       "only a 158 mV gap, and the best E96 set with ≥ 200 mV missed V_need by 2 mV, so the string moved to E192 0.1 %).\n")

    # ---- I2 circuit
    pr("## I2. C′-F as implemented (13 parts, R_ser2a/b removed)\n")
    pr("| Ref | Part | Pins (netlist) |\n|---|---|---|")
    pmap = {}
    for n_ in D.NETS:
        for p in n_["pins"]:
            pmap.setdefault(p.split(".")[0], []).append(f"{p.split('.')[1]} {n_['net']}")
    for r_ in NEW_PARTS:
        pr(f"| {r_[0]} | {r_[1]} | {', '.join(pmap.get(r_[0], []))} |")
    pr("\n**Correction to the ruled circuit (deviation, for the lead).** With Q_EN's source and R_X on VDDF_A (10h-C′), "
       "U_LDOB.EN depends on layer A's hold-up (C_VDD_A 10 µF, 5.13 µF effective): (a) in a bolted PACK+ short VDDF_A falls "
       "below V_EN(HI) 1.1 V on A's draw and switches layer B's LDO off before B has cleared; (b) a single open C_VDD_A then "
       "leaves EN unsupported at the collapse → neither layer is powered → a single fault defeats both layers. 10i feeds "
       "Q_EN.S and R_X.1 from **VDDF_B** (the C_VDD_B bank): layer A's EN comes from B's long hold-up and B's from its own. "
       "Faults that remove VDDF_B (R_VDD_B open, a bank capacitor shorted, R_X shorted with Q_AND on) switch both LDOs off: "
       "the store fails off and the gates decay through R_GS 2.2 M (I6, ΔTj ≤ 60 K). Net-only change; parts unchanged.\n")
    pr("**DMN2400UV-7 pin map** (SOT-563, DS31852 p.1 top view) [S]: 1 S2, 2 G2, 3 D1, 4 S1, 5 G1, 6 D2. Netlist pins use "
       "S1/G1/D1/S2/G2/D2; #10 maps per part (the DMG1024UV alternate's pin map is [U]: its datasheet URL returned 404).\n")

    # ---- I3 delta
    pr("## I3. δ correction (string currents through R_RET_x) [C]\n")
    pr(f"The R1–R3 window string and the R_UT/R_UB node divider return to CELL−_x and so through R_RET_x; 10d–10g omitted them "
       f"from δ_x. At cell max: A {I_STR_A*1e6:.1f} µA × {D.R_RET_MAX:.2f} Ω = {DELTA_FIX['A']*1e3:.2f} mV; B "
       f"{I_STR_B*1e6:.1f} µA → {DELTA_FIX['B']*1e3:.2f} mV. The EN_SH current (R_X + R_EN, {I_XEN*1e6:.1f} µA armed) is drawn "
       f"from VDDF_B and returns to CELL−_A, so it is in δ_A and in B's hold-up draw. Result δ_A {D.DA['w']*1e3:.2f} mV "
       f"(10g {DA_10G['w']*1e3:.2f}), δ_B {D.DB['w']*1e3:.2f} mV (10g {DB_10G['w']*1e3:.2f}); every band, the restart margin "
       "and install-by below use the corrected values.\n")
    pr(f"**Layer B hold with the EN network.** R_X + R_EN ({I_XEN*1e6:.1f} µA at 3.8 V) and R_GS_B1 now load VDDF_B / VDD_B. "
       "I_HOLD[B] carries them at 3.8 V (VF_FEED, δ, the I7 race: conservative). Inside the hold-time check (`vdd_hold`, "
       "B ≥ 2 t) the resistive adders are modelled exactly as an RC discharge in parallel with B's constant-current draw: "
       "t = R_eq·C·ln((I_c·R_eq + v0′)/(I_c·R_eq + v_end)), with R_eq = R_X ∥ R_EN ∥ R_GS_B1 at −1 %, v0′ = v0 − Q_conv/C "
       "and v0 = VDDF_B at the trip. With all adders charged at 3.8 V (constant current) the 3-part C_VDD_B bank missed the "
       "2 t rule and sizing added a 4th part (181 > 180); with the exact hold and R_X 390 k → 412 k, R_EN 680 k → 820 k it still "
       "missed by 0.43 % (124.54 vs 125.07 ms at t 62.53 ms). R_EN → 1.00 M (EN_SH off level still ≤ V_EN(LOW), I4) closes it "
       "with 3 parts.\n")

    # ---- I4 logic
    pr("## I4. Logic margins of C′-F [C]\n")
    pr("| Check | Value | Limit | Pass |\n|---|---|---|---|")
    for a, b, c_, o in rows_l:
        pr(f"| {a} | {b} | {c_} | {yn(o)} |")
    lg_ok = all(x[3] for x in rows_l)
    pr("")

    # ---- I5 retention
    celln, gnd, e_only = board_draw(V_TRIP)
    board, _, tot_r, d21 = retention(V_TRIP)
    d_hot = C_HOT*(V_TRIP - V_END)/tot_r/DAY
    pr(f"## I5. Tripped draw per net and days to 2.20 V (no line, both LDOs off, {T_HOT:.0f} °C, EOL) [S/E/C]\n")
    pr(f"V_cell = UV_A min {V_TRIP:.4f} V; 25 °C-only maxima × {F_HOT:.2f}; [E] items (no datasheet figure) × {E_SCALE:.1f} "
       "in the total (ruling).\n")
    pr("**CELL− group:**\n\n| Net | Element | µA | Basis |\n|---|---|---|---|")
    for n_, e_, i_, b_ in celln:
        pr(f"| {n_} | {e_} | {ua(i_)} | {b_} |")
    pr(f"| **Subtotal** | | **{ua(sum(x[2] for x in celln))}** | |\n")
    pr("**GND group** (PACK+ loads return to CELL− only through these):\n\n| Path | Element | µA | Basis |\n|---|---|---|---|")
    for n_, e_, i_, b_ in gnd:
        pr(f"| {n_} | {e_} | {ua(i_)} | {b_} |")
    pr(f"| **Subtotal** | | **{ua(sum(x[2] for x in gnd))}** | |\n")
    r21 = d21 >= 21
    pr("| Retention | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| Board (datasheet/bound) | {ua(board)} µA (of which [E] {ua(e_only)}) | — | — |")
    pr(f"| Board with [E] × 1.5 | **{ua(board + 0.5*e_only)} µA** | ≤ {ua(C_COLD*(V_TRIP - V_END)/(21*DAY) - E2X)} µA at this UV_A | "
       f"{yn(board + 0.5*e_only + E2X <= C_COLD*(V_TRIP - V_END)/(21*DAY))} |")
    pr(f"| Total with E-2x 16 µA | {ua(tot_r)} µA | — | — |")
    pr(f"| Days to 2.20 V at {C_COLD:.0f} F (ruling basis) | **{d21:.1f} d** | ≥ 21 d | {yn(r21)} |")
    pr(f"| Days at {C_HOT:.0f} F ({T_HOT:.0f} °C EOL, info) | {d_hot:.1f} d | — | — |")
    pr(f"| Days if UV_B trips first (A failed; UV_B min {D.BB['uv'][0]:.4f} V) | {C_COLD*(D.BB['uv'][0] - V_END)/tot_r/DAY:.1f} d | "
       "single-fault info | — |\n")

    # ---- I6 install-by
    c_cold = S.combo(D.H)[0]*S.cold(0)[0]
    v_ship = 2.90
    dark_draw = retention(v_ship)[0] + E2X
    d_dark = c_cold*(v_ship - (D.BA["uv"][2] + D.DA["w"]))/dark_draw/DAY
    pr("## I6. Install-by and the passive decay [C]\n")
    pr("| Ship state | Draw | Days 2.90 V → UV_A max + δ_A | Install-by | ≥ 13 d |\n|---|---|---|---|---|")
    pr(f"| **Dark (shipping state, ruling)**: permits stopped, trip confirmed, line removed → both LDOs off | "
       f"{ua(dark_draw)} µA (board at 2.90 V + cell 16) | {d_dark:.0f} | {min(21, math.floor(d_dark))}+ d (retention to 2.20 V "
       f"then ≥ {d21:.0f} d more) | {yn(d_dark >= 13)} |")
    pr(f"| Armed (fallback only) | {D.LEAK*1e6:.1f} µA (10g list + 10i adders) | {D.D_UV:.1f} | {D.INSTALL_BY} d | "
       f"{yn(D.INSTALL_BY >= 13)} (fallback; not the shipping state) |")
    pr("\n10i armed adders: " + "; ".join(f"{n_} {v_*1e6:+.2f} µA" for n_, v_, s_ in LEAK_ADD10I) + ".\n")
    p, tau, t_d, dtj = decay()
    pr(f"**Passive decay (R_GS_x1 2.2 M).** Unpowered layer's DSG gate: τ = 2.2 M × 1.01 × (C_iss {HC.CISS_AON*1e9:.2f} nF + "
       f"60 pF Q_AND1/U_HB) = {tau*1e3:.2f} ms; from VDD max {HC.VDD_MAX:.2f} V to V_th min {C.AO['vth'][0]} V in "
       f"{t_d*1e3:.2f} ms; at {p:.1f} W for the whole decay ΔTj **{dtj:.1f} K** ≤ {C.DTJ_LIM:.0f} K {yn(dtj <= C.DTJ_LIM)}. "
       "Applies to every spurious EN low (EN_SH, R_EN, Q_EN, Q_AND, VDDF_B faults) during a session.\n")
    dec_ok = dtj <= C.DTJ_LIM

    # ---- I7 PACK+ race
    t_max, t_en, t_10h, v0, ceff = race(env, t_hold)
    race_ok = min(t_hold, t_en) >= 1.5*t_max
    pr("## I7. Bolted PACK+ short race (EN vs clearing) [C]\n")
    pr("| Quantity | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| Longest single-layer clearing time (Part II envelopes, every state) | {t_max*1e3:.2f} ms | — | — |")
    pr(f"| EN hold after the first DSG gate falls (C_X, I4) | {t_hold*1e3:.0f} ms | ≥ 1.5 × {t_max*1e3:.2f} ms | {yn(t_hold >= 1.5*t_max)} |")
    pr(f"| VDDF_B ≥ V_EN(HI) after the terminal collapses, from cell 2.20 V (VDDF_B {v0:.3f} V, C_VDD_B {ceff*1e6:.0f} µF eff., "
       f"B draw {D.I_HOLD10D['B']*1e6:.1f} µA incl. EN) | {t_en*1e3:.0f} ms | ≥ 1.5 × {t_max*1e3:.2f} ms | {yn(t_en >= 1.5*t_max)} |")
    pr(f"| (ruled VDDF_A source, for comparison: C_VDD_A 5.13 µF eff.) | {t_10h*1e3:.1f} ms | ≥ 1.5 × {t_max*1e3:.2f} ms | "
       f"{yn(t_10h >= 1.5*t_max)} |")
    pr("\nEN can fall only after a DSG gate is low (or after VDDF_B is gone, which is itself a B-off state), and it falls "
       "slower than both layers clear. Each layer's own VDD hold (A ≥ t, B ≥ 2 t) is unchanged and checked inside every "
       "envelope point (Part II §5).\n")

    # ---- I8 single fault
    pr("## I8. Single-fault criterion with C′-F [C]\n")
    pr("| Single fault | Effect | Layer(s) that remain | Margin | Pass |\n|---|---|---|---|---|")
    sf_rows = (
        ("shutdown lost (Q_AND/Q_EN/Q_X/Q_LN D-S short, R_X open, C_X short, R_EN open, X/EN_SH stuck, Q_STR short)",
         "retention degraded only; protection unchanged", "both", f"A {m_a:.2f}× / B {m_b:.2f}×", env_ok),
        ("store never arms without line (Q_AND/Q_EN/Q_X open, R_EN short, U_HB stuck low, B_OK low)",
         "availability (detected at power-up / first outage)", "both (store off)", "—", True),
        ("spurious EN low during a session (EN_SH short, VDDF_B lost, R_X short with Q_AND on, Q_AND gate shorts, U_HB output short)",
         "both LDOs off → gates decay through R_GS 2.2 M", "passive decay", f"ΔTj {dtj:.1f} K ≤ 60 K", dec_ok),
        ("Q_STRA open / STR_RTN_A open", "UV_A lost, OV_A asserted (CHG_A off)", "B alone (UV_B)", f"{m_b:.2f}×", ok(env[kb])),
        ("Q_STRB open / STR_RTN_B open", "UV_B lost, OV_B asserted", "A alone (UV_A)", f"{m_a:.2f}×", ok(env[ka]) and ok(env[ko])),
        ("C_VDD_A open", "A hold-up only (EN from VDDF_B: unaffected)", "B alone", f"{m_b:.2f}×", ok(env[kb])),
        ("R_GS_x1 open", "latent (passive decay lost)", "both", f"A {m_a:.2f}× / B {m_b:.2f}×", env_ok),
        ("R_LN short / R_XG open (Q_X V_GSS)", "Q_X fails short or open: rows above", "both", "—", True),
        ("10g single faults (Part II F5)", "unchanged", "per F5", "", bool(sf10g)),
    )
    for r_ in sf_rows:
        pr("| " + " | ".join(r_[:4]) + f" | {yn(r_[4])} |")
    sf_ok = all(r_[4] for r_ in sf_rows)
    pr(f"\n**Single-fault criterion {yn(sf_ok)}.** No C′-F part or net can keep a layer's discharge FET on; every C′-F fault "
       "either removes the shutdown (retention), keeps the store off, or powers both layers down (passive decay).\n")

    # ---- I9 summary
    must_ok = D.M80 >= 90.0
    parts_ok = tot <= 180
    pr("## I9. Summary\n")
    pr("| Item | Value | Requirement | Pass |\n|---|---|---|---|")
    summ = (
        ("Parts", f"{tot}", "≤ 180", parts_ok),
        ("Must η 0.80 at 255 cd/m²", f"{D.M80:+.1f} s", "≥ +90 s (10i ruling)", must_ok),
        ("Must η 0.85", f"{D.M85:+.1f} s", "—", True),
        ("Retention to 2.20 V (357 F, [E]×1.5, cell 16 µA)", f"{d21:.1f} d", "≥ 21 d", r21),
        ("UV_A checks (I1)", "", "all", uv_ok),
        ("Install-by, dark ship (shipping state)", f"{d_dark:.0f} d", "≥ 13 d", d_dark >= 13),
        ("Install-by, armed (fallback)", f"{D.INSTALL_BY} d ({D.D_UV:.1f})", "info", True),
        ("Restart margin (layer B)", f"{hr*1e3:.2f} mV", "≥ 150 mV", hr >= 0.150),
        ("Envelopes A / A override / B", f"{yn(ok(env[ka]))} / {yn(ok(env[ko]))} / {yn(ok(env[kb]))}", "0 fails", env_ok),
        ("Single-fault criterion (I8 + Part II F5)", "", "≥ 1.0×", sf_ok),
        ("PACK+ race", f"EN ≥ {min(t_hold, t_en)*1e3:.0f} ms vs 1.5 × {t_max*1e3:.2f} ms", "≥ 1.5×", race_ok),
        ("Logic margins (I4)", "", "all", lg_ok),
        ("Peaks / SC minima", f"{D.I_NORM*1e3:.0f} mA; SC_A {D.TMIN_A:.3f} / SC_B {D.TMIN_B:.3f} A", "< 1.11 A / ≥ 1.11 A",
         min(D.TMIN_A, D.TMIN_B) >= D.I_PEAK_8),
    )
    for a, b, c_, o in summ:
        pr(f"| {a} | {b} | {c_} | {yn(o)} |")
    all_ok = all(x[3] for x in summ)
    pr(f"\n**Result: {'PASS' if all_ok else 'STOP'}.**\n")

    # ---- I10 sourcing, handoffs, bench
    pr("## I10. Sourcing (JLCPCB listings, 2026-12-16 Pacific; not quotes)\n")
    pr("| Ref | Primary (LCSC, JLC stock) | Alternates | Status |\n|---|---|---|---|")
    pr(f"| Q_AND | {DMN['mfr']} {DMN['mpn']} ({DMN['lcsc']}, {DMN['stock']}) [S {DMN['doc']}: V_th 0.5–0.9 V, I_DSS ≤ 100 nA, "
       "V_GSS ±12 V, I_GSS ±1 µA] | DMG1024UV-7 (7) [pin map U]; DMG1024UV-TP (5 980) [U]; DMN2004VK-7B (2 725) [U] | **sourcing_risk** (1 805) |")
    pr(f"| U_HB | {AUP08['mfr']} {AUP08['mpn']} ({AUP08['lcsc']}, {AUP08['stock']}) [S {AUP08['doc']}: ICC ≤ 0.9 µA, I_off ≤ 0.6 µA] | "
       "SN74AUP1G34DCKR (469; buffer, A only) | sourcing_risk (TI AUP family) |")
    pr("| Q_EN, Q_LN | DMG1013T-7 (C96676, 319 693) | — | low |")
    pr("| Q_X, Q_STRA, Q_STRB | DMG1012T-7 (C20512, 41 021) | — | low |")
    pr("| R_UT_A1/2, R_UB_A, R1_A–R3_A | 0.1 % thin film (as 10c string class) | any 0.1 % 25 ppm | low |")
    pr("")
    pr("## I11. Handoffs and bench (10i)\n")
    pr("| To | Item |\n|---|---|")
    pr("| #8 firmware (ship mode) | **Dark ship is the shipping state**: factory step stops the permit pulses, confirms both layers read tripped (PACK+ ≈ 0, EN low), then removes line power. Armed ship (install-by "
       f"{D.INSTALL_BY} d) is a fallback only |")
    pr("| #8 firmware (service) | Deep discharge: on line-power return, if the store OCV (permits off, charger off) reads below the 2.20 V rating, raise **\"store needs service\"**, keep the store disabled (no charge permit, no override) |")
    pr("| #8 | U_STO/PACK+ loads are not on the cell when tripped (C′-F); the store wakes only on line power (line term) |")
    pr("| #8 firmware (D-RLIM) | CELL−_T readback removed (R_ser2a/b): D-RLIM (latent R_LIM-short check) loses its reference; single-fault criterion still holds (B alone), **open item** for a replacement |")
    pr("| #10 | Q_AND (DMN2400UV-7, pin map I2) and C′-F parts in the layer A area; U_HB and Q_STRB in the layer B area; B_OK is the only new B → A trace (gate only) |")
    pr("| #10 | VDDF_B → R_X / Q_EN.S: a layer B supply trace into the A area (EN source, 10i correction); EN_SH → U_LDOB.EN |")
    pr("| #10 (L10-4) | V_PRE → Q_LN → R_LN 110 k 1 % → LN_K: new cross-domain link (≥ 108.9 k with Q_LN shorted; Q_LN + R_XG 150 k with R_LN shorted); fixture `l10-4-rln.kicad_sch` (R_LN 100 k) must FAIL |")
    pr("| #10 | STR_RTN_A / STR_RTN_B nets (R3_x.2, R_UB_x.2 → Q_STRx drain); R_GS_A1/B1 2.2 M; R_CHG_A top on VDDF_A; R_ser2a/b deleted, U_RB.IN2 to GND |")
    pr(f"| #10 | UV_A values R1_A {UVA['r1']/1e3:.0f} k, R2_A {UVA['r2']/1e3:.1f} k, R3_A {UVA['r3']/1e3:.1f} k 0.1 %, R_fb_A {UVA['rfb']/1e6:.1f} M 1 %, R_UT_A1/2 {UVA['rut_half']/1e3:.1f} k, R_UB_A {RUB_A/1e3:.0f} k 0.1 %; L10-3 unchanged |")
    pr("\n| Bench | What | Pass |\n|---|---|---|")
    pr(f"| E-2x | cell held at 2.35 V ≥ 14 days, cold and 25 °C | ≤ 16 µA |")
    pr(f"| X-EN (10i) | tripped, no line: EN_SH, VDD_A/B, Q_STR; board draw from the cell at {T_HOT:.0f} °C | ≤ {ua(board + 0.5*e_only)} µA; EN ≤ 0.3 V |")
    pr(f"| X-RACE (10i) | bolted PACK+ short at cell 2.20 / 3.8 V: EN_SH stays ≥ 1.1 V until both layers have cleared | EN ≥ 1.1 V for ≥ {1.5*t_max*1e3:.0f} ms |")
    pr("| X-WIN0, X-SHDN, X-IDSS | margin only (ruling) | — |")
    pr("")
    pr(f"<!-- summary10i: parts {tot}; M80 {D.M80:+.1f}; M85 {D.M85:+.1f}; d21 {d21:.2f}; board {ua(board)} e {ua(e_only)}; "
       f"uv {D.BA['uv'][0]:.4f}-{D.BA['uv'][2]:.4f}; vneed {v_need:.4f}; dA {D.DA['w']*1e3:.3f}; dB {D.DB['w']*1e3:.3f}; "
       f"hr {hr*1e3:.2f}; env {env_ok}; sf {sf_ok}; race {t_hold*1e3:.0f}/{t_en*1e3:.0f} vs {t_max*1e3:.2f}; "
       f"dark {d_dark:.0f}; armed {D.INSTALL_BY} ({D.D_UV:.1f}); leak {D.LEAK*1e6:.1f}; dtj_decay {dtj:.1f}; pass {all_ok} -->")
    text = "\n".join(OUT) + "\n\n" + part2
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "store_r10i.out.md"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
