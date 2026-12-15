#!/usr/bin/env python3
"""Round 10 of the #9 store study: two independent protection layers (ruling #9 7723315562).

Imports the round-9 model (store_upsize.py: load, cell, Must, recharge, NTC, firmware rules) unchanged and replaces the
protection, permit and leakage parts with the round-10 circuit:

  Layer A (cell domain, own VDD RC and own Kelvin traces): BQ25173 CV/OCP/TSHUT + NTC window on /CE (charge OV, OC, OT,
    cold/hot) + TPS3700DDCR window comparator (UV -> DSG_A, OV -> CHG_A through a level shift to node M) + AO8810 pair A
    + TPS22950 ILIM (discharge OC behind the port).
  Layer B (own VDD RC, own Kelvin traces, own package): TLV6700DDCR window comparator (UV -> DSG_B, OV -> CHG_B through a
    level shift to GND) + AO8810 pair B + F1 (Schurter 3403.0168 1.6 A T) + TCO1 (SETfuse B0 on the can, cell+ path)
    + TCO2 (SETfuse B0, charger OUT -> PACK+ feed, in the PACK+ zone).
  Series string: cell- -> pair A -> M -> pair B -> GND;  cell+ -> F1 -> TCO1 -> PACK+.
  Permits (functional, not a protection layer): one AC-coupled pump per direction (GPIO55 CHG, GPIO54 DISCH), WDO clamp,
    "both requested -> neither" consumer interlock.

Stdlib only. Run on builder.mi:
  docker run --rm --name elec-store-model10 -v $PWD:/w -w /w python:3.12-slim python store_r10.py > store_r10.out.md
Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy. Calculated, not measured.
"""
import itertools
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store_upsize as S  # noqa: E402  (round-9 model; its import-time cap search uses the round-9 path, replaced below)

B = S.B
INF = S.INF
H = ["HSH1840"]
HERE = os.path.dirname(os.path.abspath(__file__))
pr = print

# =============================================================== 1. window comparators (layer A TPS3700, layer B TLV6700)
# TI TPS3700 SBVS190 7.5 / TLV6700 SBVS238 7.5 (-40..125 C, VDD 1.8-18 V): VIT+ 396/400/404 mV, VIT- 387/394.5/400 mV,
# hysteresis 5.5-12 mV, I(INA+) +-25 nA, I(INB-) +-15 nA, IDD <= 13 uA (VDD 5 V; 11 uA at 1.8 V), UVLO 1.3-1.7 V falling,
# V(POR) 0.8 V, open-drain leakage <= 300 nA. Below UVLO OUTA is driven low and OUTB is Hi-Z; below V(POR) undefined [S].
# OUTA low when INA+ < VIT- (UV); OUTB low when INB- > VIT+ (OV) [S 8.3 tables].
WIN = dict(vitp=(0.396, 0.400, 0.404), vitn=(0.387, 0.3945, 0.400), ia=25e-9, ib=15e-9, idd=13e-6, idd_typ=6e-6,
           uvlo=(1.3, 1.7), vpor=0.8, ilkg=0.3e-6)
RTOL = 0.001            # 0.1 % thin film string [E design]
R_PU = 220e3            # gate / OUTA pull-up from the layer's own VDD node, 1 % [E design]
R_PU_TOL = 0.01
R_VDD, C_VDD = 1.0e3, 100e-9   # VDD filter from the cell+ Kelvin trace [E design]
C_INA = 47e-9           # INA+ noise filter, C0G [E design]
TARGET = {"A": dict(uv=2.355, ov=3.635, hys=0.25), "B": dict(uv=2.33, ov=3.68, hys=0.10)}
CELL_VMIN, CELL_VMAX = 2.20, 3.80        # HSH1840 rated min working / max [S ELX1491]


def taps(v, r1, r2, r3, rf, vx, ia, ib):
    """INA+ (a) and INB- (b) node voltages of the string cell+ -R1- a -R2- b -R3- cell-, with a feedback branch rf from a to
    vx (OUTA high: R_fb + R_pu to VDD ~ cell+; OUTA low: R_fb to cell-), pin currents ia, ib flowing into the pins [C]."""
    g1, g2, g3, gf = 1/r1, 1/r2, 1/r3, 1/rf
    a11, a12, b1 = -(g1 + gf + g2), g2, -g1*v - gf*vx + ia
    a21, a22, b2 = g2, -(g2 + g3), ib
    det = a11*a22 - a12*a21
    return (b1*a22 - a12*b2)/det, (a11*b2 - a21*b1)/det


def solve_v(node, thr, r1, r2, r3, rfb, outa_hi, ia, ib, rpu=R_PU):
    """Cell voltage at which `node` ('a' or 'b') equals thr [C] (the taps are affine in the cell voltage)."""
    def f(v):
        rf, vx = (rfb + rpu, v) if outa_hi else (rfb, 0.0)
        a, b = taps(v, r1, r2, r3, rf, vx, ia, ib)
        return a if node == "a" else b
    y0, y1 = f(2.0), f(4.0)
    return 2.0 + (thr - y0)*2.0/(y1 - y0)


def bands(r1, r2, r3, rfb):
    """(min, max) cell voltage of: UV trip (falling, OUTA high before), UV release (rising, OUTA low), OV trip (rising),
    OV release (falling), over all resistor / pin-current / threshold corners [C]."""
    out = {k: [INF, -INF] for k in ("uv", "uv_rel", "ov", "ov_rel")}
    for s1, s2, s3, sf, sp, sa, sb in itertools.product((-1, 1), repeat=7):
        a = (r1*(1 + s1*RTOL), r2*(1 + s2*RTOL), r3*(1 + s3*RTOL), rfb*(1 + sf*0.01))
        ia, ib, rpu = sa*WIN["ia"], sb*WIN["ib"], R_PU*(1 + sp*R_PU_TOL)
        for k, node, thr_t, hi in (("uv", "a", WIN["vitn"], True), ("uv_rel", "a", WIN["vitp"], False),
                                   ("ov", "b", WIN["vitp"], True), ("ov_rel", "b", WIN["vitn"], True)):
            for thr in (thr_t[0], thr_t[2]):
                v = solve_v(node, thr, *a, hi, ia, ib, rpu)
                out[k][0], out[k][1] = min(out[k][0], v), max(out[k][1], v)
    nom = dict(uv=solve_v("a", WIN["vitn"][1], r1, r2, r3, rfb, True, 0, 0),
               uv_rel=solve_v("a", WIN["vitp"][1], r1, r2, r3, rfb, False, 0, 0),
               ov=solve_v("b", WIN["vitp"][1], r1, r2, r3, rfb, True, 0, 0),
               ov_rel=solve_v("b", WIN["vitn"][1], r1, r2, r3, rfb, True, 0, 0))
    return {k: (out[k][0], nom[k], out[k][1]) for k in out}


RFB_SET = [x*10**d for d in (6, 7) for x in (1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3,
                                             4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1) if x*10**d <= 2.2e7]


def design(layer, ok):
    """Pick E192 string values (R3 50-150 k, ~5 uA) and an E24 R_fb that meet `ok(bands)`, closest to the targets [C]."""
    t = TARGET[layer]
    best = None
    for r3, kk in itertools.product(sorted({S.e96(50e3*1.02**k) for k in range(56)}), [1 + 0.004*j for j in range(-8, 9)]):
        rt = t["ov"]*r3/WIN["vitp"][1]
        r23 = WIN["vitn"][1]*rt/t["uv"]*kk
        r2 = S.e96(r23 - r3)
        for rfb in RFB_SET:
            # with OUTA high the R_fb + R_pu branch parallels R1 (to VDD ~ cell+): size R1 so R1 || branch = rt - r23
            g = 1/(rt - r23) - 1/(rfb + R_PU)
            if g <= 0:
                continue
            r1 = S.e96(1/g)
            uvn = solve_v("a", WIN["vitn"][1], r1, r2, r3, rfb, True, 0, 0)
            urn = solve_v("a", WIN["vitp"][1], r1, r2, r3, rfb, False, 0, 0)
            if abs(uvn - t["uv"]) > 0.03 or not 0.18 <= urn - uvn <= 0.45:
                continue
            bd = bands(r1, r2, r3, rfb)
            if not ok(bd):
                continue
            err = abs(bd["uv"][1] - t["uv"]) + abs(bd["ov"][1] - t["ov"]) + 0.2*abs(bd["uv_rel"][1] - bd["uv"][1] - t["hys"])
            if best is None or err < best[0]:
                best = (err, dict(r1=r1, r2=r2, r3=r3, rfb=rfb, bd=bd))
    return best[1] if best else None


V_FLOAT_MAX = S.VF*S.FB_HI
V_END_TRUE_MIN = S.V_WORK            # lowest legitimate burst-min terminal at the firmware cut-off (V_END) [C, round 6b]


def ok_a(bd):
    return (bd["ov"][0] >= V_FLOAT_MAX + 0.15 and bd["ov"][2] <= 3.70 and bd["uv"][0] >= 2.30 and bd["uv"][2] <= 2.42
            and bd["uv_rel"][0] >= bd["uv"][2] + 0.20 and bd["uv_rel"][2] <= 2.80)


LAYER_A = design("A", ok_a)


def ok_b(bd):
    # Layer B is an independent backup, not a second rung: its bands may overlap layer A's. The requirement is only that
    # every corner stays inside the cell rating and clear of normal operation (float max + 0.15 V; V_END burst-min 2.50 V).
    # Strict A-inside-B ordering was tested and is infeasible with two +-1.5 % references (A spans 122 mV at OV) [C].
    return (bd["ov"][0] >= V_FLOAT_MAX + 0.15 and bd["ov"][2] <= CELL_VMAX - 0.005 and bd["uv"][0] >= CELL_VMIN + 0.005
            and bd["uv"][2] <= 2.45 and bd["uv_rel"][0] >= bd["uv"][2] + 0.01 and bd["uv_rel"][2] <= B_REL_MAX)


# Restart rule (round 10): layer A's UV latch is overridden while the CHG permit is granted (Q_OA/Q_PA force DSG_A on, see
# §1), so a dead cell charges through ONE body diode (DSG_B) until layer B releases. B's release max is therefore bounded by
# V_PRE min - VSD max (1.0 V at 1 A, conservative at <= 0.2 A) - 50 mA x (BQ25173 RON + charge path + ESR) [C/E].
I_RESTART_MIN, R_RESTART = 0.050, 2.5     # 2.5 ohm bounds BQ25173 RON (1.45) + charge path (0.32) + ESR (0.5) [C/E]
B_REL_MAX = S.V_PRE_LO - 1.0 - I_RESTART_MIN*R_RESTART


LAYER_B = design("B", ok_b)


def r_string(L):
    return L["r1"] + L["r2"] + L["r3"]


def r_thev_a(L):
    return 1/(1/L["r1"] + 1/(L["r2"] + L["r3"]))


# =============================================================== 2. FET pairs, path resistance
# AOS AO8810 (Rev 3, 2013), per FET, 25 C max: RDS(on) 20 mOhm @ 4.5 V, 20.5 @ 4.0, 21.5 @ 3.1, 23 @ 2.5, 28 @ 1.8 [S];
# VGS(th) 0.4-1.1 V at 250 uA [S]; VSD <= 1 V at IS 1 A [S]; IGSS +-10 uA at VGS +-8 V (ESD-protected gate) [S];
# normalised RDS(on) 1.5 at 125 C (Fig. 4) -> 45 C junction x 1.10; 1.15 used [E].
AO = dict(pts=[(1.8, 0.028), (2.5, 0.023), (3.1, 0.0215), (4.0, 0.0205), (4.5, 0.020)], hot=1.15, vth=(0.4, 0.7, 1.1),
          vsd=1.0, igss_bound=1.0e-6, igss_spec=10e-6, rmin=0.012)
VGS_LOSS = R_PU*AO["igss_bound"] + 0.02      # pull-up drop at the IGSS bound + node offset (M vs cell-) [E]


def r_fet1(vgs, hot=True):
    p = AO["pts"]
    if vgs <= p[0][0]:
        r = p[0][1]*(1 + 1.1*(p[0][0] - vgs))
    else:
        r = p[-1][1]
        for (v0, r0), (v1, r1) in zip(p, p[1:]):
            if v0 <= vgs <= v1:
                r = r0 + (vgs - v0)*(r1 - r0)/(v1 - v0)
                break
    return r*(AO["hot"] if hot else 1.0)


R_TCO = 0.010            # SETfuse B0 contact resistance bound [U: not in the B-series sheet; incoming check X-TCO]
FUSE = S.FUSE
R_FUSE = S.R_FUSE


def r_path10(vt):
    """Discharge path outside the cell at terminal vt: 4 FETs (2 pairs, VGS = vt - loss) + F1 max + TCO1 + copper + port
    RON max [C/E]. R3 (33 mOhm) and the CSD83325L pair are gone."""
    return 4*r_fet1(vt - VGS_LOSS) + R_FUSE[2] + R_TCO + S.R_TRACE_DIS + S.r_port(vt - 0.25)


R_PATH_CHG10 = 4*r_fet1(3.0 - VGS_LOSS) + R_FUSE[2] + 2*R_TCO + S.R_TRACE_DIS     # charge: + TCO2 in the charger feed


# =============================================================== 3. permits (functional; fail-off <= 500 ms at the consumer)
# Per direction X: GPIO (software-toggled, 100 Hz +-20 %: period 8.3-12.5 ms) -> 100 k pad pull-down -> C_c 47 nF C0G ->
# BAT54S (clamp to GND / transfer) -> hold C_h 100 nF C0G, bled by R_b 1.5 M AND by the consumer feed R_s 100 k + R_pd 2.2 M
# (either bleed alone keeps fail-off <= 0.5 s for R_pd/R_b open; see table). Consumer gate = hold x R_pd/(R_s + R_pd).
# WDO (TPS3430, stub B, active low) clamps both holds through BAT54C (common cathode on WDO).
# Interlock: Q_ILD (DMG1012T, gate = CHG hold) shorts the DISCH consumer gate; Q_ILC (DMG1012T, gate = DISCH hold) shorts the
# Q_CE gate: both requested -> neither.
PM = dict(cc=47e-9, ch=100e-9, ctol=0.05, rb=1.5e6, rs=100e3, rpd=2.2e6, rtol=0.01, per=(1/120.0, 1/80.0),
          vsys=(3.0, 3.6), voh_drop=0.10, vf=(0.0, 0.37), vf_wdo=0.20, wdo_vol=0.01,
          cons=[("BQ25173 /CE via Q_CE (DMG1012T, VGS(th) 0.5-1.0 V)", 0.5, 1.0, 1e-3 + 5e-6),
                ("TPS22950 ON (VIL 0.35 / VIH 1.0 V)", 0.35, 1.0, 1e-3),
                ("TPS63802 EN (falling 0.97 min / rising 1.13 max)", 0.97, 1.13, 1e-3)])


def pump(case, rb_open=False, rpd_open=False):
    p, t = PM, PM["ctol"]
    lo = case == "slow"
    cc = p["cc"]*(1 - t if lo else 1 + t)
    ch = p["ch"]*(1 + t if lo else 1 - t)
    a = cc/(cc + ch)
    va = (p["vsys"][0] - p["voh_drop"] - 2*p["vf"][1]) if lo else p["vsys"][1]
    rf = 1 + (-p["rtol"] if lo else p["rtol"])
    gs = []
    if not rb_open:
        gs.append(1/(p["rb"]*rf))
    if not rpd_open:
        gs.append(1/((p["rs"] + p["rpd"])*rf))
    rbl = 1/sum(gs)
    tau = rbl*(ch if lo else p["ch"]*(1 + t))
    per = p["per"][1] if lo else p["per"][0]
    d = math.exp(-per/tau)
    vss = a*va/(1 - d*(1 - a))
    return dict(a=a, va=va, tau=tau, per=per, vss=vss, trough=vss*d)


def perm10():
    p = PM
    ratio = p["rpd"]/(p["rs"] + p["rpd"])
    sl, fa = pump("slow"), pump("fast")
    tau_off = pump("fast")["tau"]
    gate_max = fa["vss"]*ratio
    rows = []
    for name, vil, vih, t_c in p["cons"]:
        t_off = tau_off*math.log(gate_max/vil) + t_c
        rows.append((name, vil, vih, t_c, t_off))
    t_off = max(r[4] for r in rows)
    # n_on: edges from 0 V until the slow trough (ratio) exceeds the highest VIH + 0.2 V margin [C]
    vih_max = max(r[2] for r in rows) + 0.2
    v, n_on = 0.0, 0
    d = math.exp(-sl["per"]/sl["tau"])
    while v*d*ratio < vih_max and n_on < 200:
        v = v*d*(1 - sl["a"]) + sl["a"]*sl["va"]
        n_on += 1
    t_on = n_on*sl["per"]
    # single-fault bleeds
    t_rb = pump("fast", rb_open=True)["tau"]*math.log(gate_max/min(r[1] for r in rows)) + 1e-3
    t_rpd = pump("fast", rpd_open=True)["tau"]*math.log(fa["vss"]/min(r[1] for r in rows)) + 1e-3
    i_pump = p["cc"]*(1 + p["ctol"])*p["vsys"][1]/p["per"][0]
    wdo_clamp = p["vf_wdo"] + p["wdo_vol"]
    one_edge = fa["a"]*fa["va"]*ratio
    return dict(sl=sl, fa=fa, ratio=ratio, rows=rows, t_off=t_off, n_on=n_on, t_on=t_on, t_rb=t_rb, t_rpd=t_rpd,
                i_pump=i_pump, wdo_clamp=wdo_clamp, one_edge=one_edge, trough_gate=sl["trough"]*ratio,
                t_glitch=tau_off*math.log(one_edge/0.35) if one_edge > 0.35 else 0.0)


PB = perm10()

# =============================================================== 4. patch the round-9 model
S.r_path = r_path10
S.R_PATH_CHG = R_PATH_CHG10
S.VF_BODY = AO["vsd"]
S.IC = dict(S.IC)
# Body-diode charging only after a layer-B UV trip (A is overridden by the CHG permit): applied below UV_B trip max, which
# a normal session never reaches (cut-off OCV >= V_WORK 2.50 V) [C].
S.IC["vdl"] = (LAYER_B["bd"]["uv"][0], LAYER_B["bd"]["uv"][1], LAYER_B["bd"]["uv"][2])
# Override (layer A): Q_OA (DMG1012T, gate = Q_CE gate node = CHG consumer gate) pulls Q_PA (DMG1013T, source VDD_A, 1 M gate
# pull-up) on; Q_PA drives the DSG_A gate to VDD_A; OUTA reaches the gate through R_SA so the override wins [E design].
R_SA = 22e3
OVR = dict(off_level=lambda v: v*R_SA/(R_SA + R_PU*(1 - R_PU_TOL)), i_ovr=lambda v: v/R_SA)
S.T_OBS = PB["t_off"] + 0.010            # stop CHG_CMD -> consumer off (t_off max) + one I2C read of the /CE bit [C/E]
S.T_REGRANT = PB["t_on"] + 0.050         # n_on edges + consumer restart 50 ms [C/E/U]
S.DUTY_CHG = (S.T_REST - S.T_RESTLEN - S.T_OBS - S.T_REGRANT)/S.T_REST

# Quiescent (cell side), A [S/E]
LEAK_ITEMS = [
    ("HSH1840 leakage bound (72 h value)", S.PARTS["HSH1840"]["leak"], "S ELX1491"),
    ("U_A TPS3700 IDD max", WIN["idd"], "S SBVS190 7.5"),
    ("U_B TLV6700 IDD max", WIN["idd"], "S SBVS238 7.5"),
    ("String A at 3.0 V (+ R_fb/R_pu branch)", 3.0/r_string(LAYER_A) + 3.0/(LAYER_A["rfb"] + R_PU), "C"),
    ("String B at 3.0 V (+ R_fb/R_pu branch)", 3.0/r_string(LAYER_B) + 3.0/(LAYER_B["rfb"] + R_PU), "C"),
    ("4 AO8810 gates, IGSS at 3 V through 220 k pull-ups", 4*AO["igss_bound"], "E (spec 10 uA at 8 V: X-IGSS)"),
    ("Level shifts: DMG1013T + DMG1012T IDSS x 2", 2*2*0.1e-6, "S/E"),
    ("BQ25173 IQ_OUT max (charger off)", 0.8e-6, "S SLUSDY6"),
    ("TPS22950 ISD max 25 C", S.PORT["isd25"], "S SLVSFJ2B"),
    ("TPS63802 ISD", 0.6e-6, "S SLVSEU9D"),
    ("Sense dividers CELL+_S, CELL-_S, PACK+ (3 x 1.7 uA)", 3*1.7e-6, "E design"),
    ("M_S divider (new, node M on a spare ADS7953 channel)", 1.7e-6, "E design"),
    ("Split-rail clamp leakage (unpowered 3V3)", S.SPLIT_LEAK, "C/E round 9"),
]
LEAK10 = sum(x[1] for x in LEAK_ITEMS)
LEAK_BOARD10 = LEAK10 - S.PARTS["HSH1840"]["leak"]
S.LEAK_ON = LEAK_BOARD10
# after a layer-A UV trip: + OUTA sinking the DSG_A pull-up and R_fb (from VDD_A)
I_UVA = 2.35/R_PU + 2.35/LAYER_A["rfb"]
I_UVB = 2.25/R_PU + 2.25/LAYER_B["rfb"]

# recompute the store backlight cap and caches with the round-10 path
S._MUST.clear()
S._VRES.clear()
CAP = S.store_cap(0.80)
if CAP[0] is not None:
    S.LED_STORE_CD, S.LED_STORE_W = CAP


def fm(s):
    return S.fm(s)


# =============================================================== 5. FMEA rows (part / net -> layer A, layer B, outcome)
# Hazards: H1 overcharge (> 3.80 V), H2 over-discharge (< 2.20 V), H3 overcurrent / short, H4 over-temperature,
# H5 charge outside the temperature window. "Both" = the single fault defeats both layers for some hazard -> blocker.
FMEA = [
    # net / part, fault, effect on layer A, effect on layer B, hazard coverage after the fault, blocker
    ("cell+ tab -> F1 -> TCO1 -> PACK+", "F1 short (wrong part / bridged)", "intact", "fuse lost; TCO1 + OV/UV intact", "H1/H2 A+B; H3 A UV-sag + TCO1/TCO2; H4 TCO1", "no"),
    ("F1", "open", "—", "—", "store lost (safe); firmware FW-LOW", "no"),
    ("TCO1 (B0 on the can)", "short / welded", "intact", "TCO lost; fuse + OV/UV intact", "H4: A NTC window (charge) + BQ25173 TSHUT; H3 fuse", "no"),
    ("TCO1", "open / nuisance", "—", "—", "store lost (safe)", "no"),
    ("TCO2 (B0, charger feed, PACK+ zone)", "short", "intact", "zone TCO lost", "F6 band: BQ25173 CC <= 192 mA, OCP; TCO1", "no"),
    ("cell- Kelvin trace A (U_A GND)", "open", "U_A floats: outputs undefined -> A may stay ON", "intact (own trace)", "B OV/UV; fuse", "no"),
    ("cell- Kelvin trace B (U_B GND)", "open", "intact", "U_B undefined -> B may stay ON", "A OV/UV; fuse", "no"),
    ("cell+ / VDD_A trace or R_VDD_A", "open", "VDD_A lost -> pull-ups (from VDD_A) lost -> DSG_A, CHG_A gates fall: A trips OFF", "intact", "fail-to-trip (store off)", "no"),
    ("C_VDD_A", "short", "VDD_A = 0 -> A trips OFF; R_VDD_A 1 k limits 3.8 mA", "intact", "fail-to-trip", "no"),
    ("U_A TPS3700", "OUTA stuck Hi-Z (UV lost)", "UV_A lost", "UV_B intact", "H2 by B", "no"),
    ("Override Q_OA (DMG1012T) / Q_PA (DMG1013T)", "D-S short (DSG_A forced on)", "UV_A lost", "UV_B intact", "H2 by B", "no"),
    ("Override Q_OA / Q_PA / R_gPA", "open", "no override: restart needs A release via two diodes (store may not recharge: FW diag)", "intact", "safe (store off)", "no"),
    ("R_SA", "short", "override fights OUTA directly; OUTA sink wins only if Q_PA off -> override lost or UV_A lost", "intact", "H2 by B", "no"),
    ("CHG permit stuck on + interlock fault (two faults)", "—", "UV_A overridden, port on", "UV_B intact", "H2 by B (double fault, info)", "no"),
    ("U_A TPS3700", "OUTB stuck Hi-Z (OV lost)", "OV_A cut lost; BQ25173 CV intact", "OV_B intact", "H1 by BQ25173 CV (A) + B", "no"),
    ("U_A TPS3700", "an output stuck low", "A off (store lost)", "—", "safe", "no"),
    ("String A R1/R2/R3, R_fb_A, C_INA_A", "open / short / drift", "UV_A or OV_A shifted, possibly lost", "intact", "B + BQ25173 CV", "no"),
    ("Q_P_A (DMG1013T) / Q_M_A (DMG1012T)", "D-S short (Q_M_A)", "CHG_A held off (charge lost)", "—", "safe; store does not charge (FW diag)", "no"),
    ("Q_P_A / Q_M_A", "open", "OV_A cut lost; BQ25173 CV intact", "OV_B intact", "H1 by CV + B", "no"),
    ("AO8810 pair A", "D-S short (either FET)", "that cut lost", "pair B intact", "H1/H2 by B; H3 fuse", "no"),
    ("AO8810 pair A", "G-S short / open", "FET off (store lost) or stays per pull-up", "intact", "safe / B", "no"),
    ("node M (between pairs)", "short to cell-", "pair A bypassed", "pair B intact", "B", "no"),
    ("node M", "short to GND", "intact", "pair B bypassed", "A", "no"),
    ("cell- to GND (both pairs bypassed)", "bridge", "pair A bypassed", "pair B bypassed", "**both cuts lost**; H1 still by BQ25173 CV, H3 by F1/TCO1; H2 by firmware only", "**excluded by layout rule L10-1** (cell- and GND never adjacent: M island between, >= 0.5 mm, no shared via field) -> lead ruling Q10-4"),
    ("U_B TLV6700 / string B / Q_P_B / Q_M_B / pair B / VDD_B", "as the A rows", "intact", "as A rows", "A covers", "no"),
    ("BQ25173", "pass FET short (OUT = V_PRE)", "CV lost; OV_A trips CHG_A", "OV_B trips CHG_B", "H1 by both comparators; V_PRE <= 3.90 V", "no"),
    ("BQ25173 FB divider", "open / short", "CV wrong (high) -> OV_A cut", "OV_B cut", "H1 by A comparator + B", "no"),
    ("BQ25173 ISET", "short", "OCP 0.9-1.1 A latched", "fuse (In 1.6 A) not needed", "H3 by A", "no"),
    ("TPS61023 (V_PRE)", "FB open: output high", "BQ25173 VIN OVP / CV; OV_A", "OV_B", "H1", "no"),
    ("NTC / TLV7042 window", "stuck 'OK'", "cold/hot charge inhibit lost", "no cold block in B", "H5: room >= 0 C (Stefan), 0.43 C charge rate [E]; hot: TCO1 (73 C)", "no (Q10-5)"),
    ("Q_CE (DMG1012T)", "D-S short", "/CE low: charger ON (permit lost)", "intact", "A CV/OV + B (permit is not a protection layer)", "no"),
    ("Permit pump C_c", "short", "permit follows GPIO DC: stuck command no longer fails off; WDO clamp still acts", "intact", "functional only", "no"),
    ("Permit hold R_b / R_pd", "open", "fail-off slower (table)", "intact", "functional only", "no"),
    ("TPS22950 (port)", "short / ILIM lost", "downstream OC lost", "fuse", "H3 by B fuse (>= 2 In) and UV-A sag", "no"),
    ("PACK+ to GND (zone short)", "initiating fault", "UV_A if the sag reaches it", "F1 clears (I >= 2 In), TCO1/TCO2", "H3 (see fault table)", "no (Q10-2 residual band)"),
    ("Readback (CELL+_S, CELL-_S, M_S, PACK+)", "divider short", "1 M dividers: <= 3.8 uA, no control path", "same", "none (input-only)", "no"),
]


# =============================================================== output
def main():
    a, b = LAYER_A, LAYER_B
    pr("`store_r10.py` round 10, imports `store_upsize.py` (round 9) and replaces the protection, permits, leakage and path. "
       "**Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified.\n")

    # ---- 0. stock
    pr("## 0. Candidate parts: LCSC / JLC stock snapshot\n")
    try:
        snap = json.load(open(os.path.join(HERE, "store_stock.json")))
        pr(f"From `store_stock.json` (fetched {snap['fetched_pt']} Pacific, {snap['fetched_utc']} UTC; listings, not quotes).\n")
        pr("| LCSC | MPN | Role | LCSC stock | JLC stock | Price (qty: USD) | Fit |\n|---|---|---|---|---|---|---|")
        for r in snap["rows"]:
            pz = ", ".join(f"{q}: {p:.3f}" for q, p in (r.get("lcsc_prices") or r.get("jlc_prices") or [])[:2]) or "—"
            pr(f"| {r['code']} | {r['mpn']} | {r['role']} | {r.get('lcsc_stock', '?')} | {r.get('jlc_stock', '?')} | {pz} | {r['fit']} |")
        pr("")
    except Exception as e:  # noqa: BLE001
        pr(f"store_stock.json missing ({e}); run store_stock.py.\n")

    # ---- 1. thresholds
    pr("## 1. Layer A and layer B thresholds (TPS3700 / TLV6700, 0.1 % strings)\n")
    pr(f"String cell+ −R1− INA+ −R2− INB− −R3− cell−; UV latch R_fb from OUTA to INA+ (OUTA pull-up {R_PU/1e3:.0f} k 1 % from the "
       f"layer's VDD node). Corners: R ±{RTOL*100:.1f} %, R_fb ±1 %, R_pu ±1 %, I(INA+) ±25 nA, I(INB−) ±15 nA, VIT+ 396–404 mV, "
       "VIT− 387–400 mV (−40…125 °C) [S/C]. UV trips on VIT− with OUTA high; it releases on VIT+ with OUTA low (R_fb to cell−).\n")
    pr("| Layer | R1 | R2 | R3 | R_fb | string µA @3.0 V | UV trip V (min/nom/max) | UV release V | OV trip V | OV release V |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    for lab, L in (("A (TPS3700)", a), ("B (TLV6700)", b)):
        bd = L["bd"]
        pr(f"| {lab} | {L['r1']/1e3:.0f} k | {L['r2']/1e3:.1f} k | {L['r3']/1e3:.1f} k | {L['rfb']/1e6:.1f} M | "
           f"{3.0/r_string(L)*1e6:.2f} | {bd['uv'][0]:.3f} / {bd['uv'][1]:.3f} / {bd['uv'][2]:.3f} | "
           f"{bd['uv_rel'][0]:.3f}–{bd['uv_rel'][2]:.3f} | {bd['ov'][0]:.3f} / {bd['ov'][1]:.3f} / {bd['ov'][2]:.3f} | "
           f"{bd['ov_rel'][0]:.3f}–{bd['ov_rel'][2]:.3f} |")
    ba, bb = a["bd"], b["bd"]
    pr("")
    pr("| Check (HSH1840 window 2.20–3.80 V) | Value | Limit | Pass |\n|---|---|---|---|")
    chk = [
        ("OV_B max ≤ rated max", bb["ov"][2], f"≤ {CELL_VMAX:.2f}", bb["ov"][2] <= CELL_VMAX),
        ("OV_A max ≤ 3.70 (A, with BQ25173 CV, normally acts first)", ba["ov"][2], "≤ 3.70", ba["ov"][2] <= 3.70),
        ("OV_A min − float max (no nuisance at float)", ba["ov"][0] - V_FLOAT_MAX, "≥ 0.15 V", ba["ov"][0] - V_FLOAT_MAX >= 0.15),
        ("OV_B min − float max (no nuisance at float)", bb["ov"][0] - V_FLOAT_MAX, "≥ 0.15 V", bb["ov"][0] - V_FLOAT_MAX >= 0.15),
        ("UV_A min ≥ rated min", ba["uv"][0], f"≥ {CELL_VMIN:.2f}", ba["uv"][0] >= CELL_VMIN),
        ("UV_B min ≥ rated min", bb["uv"][0], f"≥ {CELL_VMIN:.2f}", bb["uv"][0] >= CELL_VMIN),
        ("V_END burst-min terminal − UV_A max (no nuisance)", V_END_TRUE_MIN - ba["uv"][2], "> 0.05 V", V_END_TRUE_MIN - ba["uv"][2] > 0.05),
        ("V_END burst-min terminal − UV_B max (no nuisance)", V_END_TRUE_MIN - bb["uv"][2], "> 0.05 V", V_END_TRUE_MIN - bb["uv"][2] > 0.05),
        ("UV_A hysteresis min (release min − trip max)", ba["uv_rel"][0] - ba["uv"][2], "≥ 0.20 V (ESR rebound ≤ 0.14 V)", ba["uv_rel"][0] - ba["uv"][2] >= 0.20),
        ("UV_B hysteresis min (backup: a hiccup is bounded, see text)", bb["uv_rel"][0] - bb["uv"][2], "> 0 V", bb["uv_rel"][0] - bb["uv"][2] > 0),
        ("Restart: UV_B release max (one body diode, A overridden)", bb["uv_rel"][2], f"≤ {B_REL_MAX:.3f}", bb["uv_rel"][2] <= B_REL_MAX),
        ("Override off-level: DSG_A gate with OUTA low at UV_A release max", OVR["off_level"](ba["uv_rel"][2]), f"< VGS(th) min {AO['vth'][0]}", OVR["off_level"](ba["uv_rel"][2]) < AO["vth"][0]),
        ("Restart: UV_A release max below float min", ba["uv_rel"][2], f"< {S.VF*S.FB_LO:.3f}", ba["uv_rel"][2] < S.VF*S.FB_LO),
    ]
    for n, v, lim, ok in chk:
        pr(f"| {n} | {v:.3f} V | {lim} | {'✓' if ok else '✗'} |")
    pr(f"\nINA+ filter: C {C_INA*1e9:.0f} nF C0G with R_th A {r_thev_a(a)/1e3:.0f} k → τ {C_INA*r_thev_a(a)*1e3:.1f} ms (noise only; "
       "the firmware cut-off keeps legitimate bursts above UV_A max, row above). Comparator propagation is µs-class [S Fig.]; no "
       "timing proof is needed inside a layer (ruling).\n")
    pr("**Fail-to-trip on supply loss (each layer).** Gate pull-ups come from the layer's own filtered VDD node: VDD trace or R_VDD "
       f"open, or C_VDD short → pull-ups dead → DSG and CHG gates fall to their sources → layer OFF. VDD below UVLO "
       f"({WIN['uvlo'][0]}–{WIN['uvlo'][1]} V): OUTA driven low → DSG OFF [S]; OUTB Hi-Z → CHG left ON (only reachable with the cell "
       "below 1.7 V, i.e. already below the rated window; charging a dead cell is then allowed through the DSG body diode — "
       "service condition FW-LOW, unchanged). GND (Kelvin cell−) trace open: outputs undefined → that layer may stay ON; the other "
       "layer is intact (FMEA).\n")
    pr("**Gate references (why the level shift).** Pairs are common-drain (sources at the ends). DSG_A source = cell−, "
       "DSG_B source = M: both driven directly from OUTA (pull-up to VDD, sink to cell−); when a DSG FET is commanded off, the node "
       "on its far side can only rise (discharge-direction block), so VGS ≤ 0 holds. CHG_A source = M and CHG_B source = GND sit "
       "**below** cell− while a charger pushes current, so OUTB cannot turn them off directly (VGS = cell− − M > 0). Each CHG gate "
       "therefore has a 220 k pull-up to VDD and a level shift: OUTB low → Q_P (DMG1013T, source VDD) on → Q_M (DMG1012T, source = "
       "M for A, GND for B; 1 M gate pull-down to its source) on → CHG gate = its source → off. Q_M VGS ≥ the cell voltage "
       "(≥ 2.2 V) ≫ VGS(th) max 1.0 V.\n")

    # ---- 2. path, Must
    pr("## 2. Path resistance and the Must\n")
    vres = S.v_res(H)
    pr(f"Discharge path = 4 × AO8810 (VGS = terminal − {VGS_LOSS:.2f} V, ×{AO['hot']} at 45 °C) + F1 max {R_FUSE[2]*1e3:.1f} mΩ + "
       f"TCO1 {R_TCO*1e3:.0f} mΩ [U] + copper {S.R_TRACE_DIS*1e3:.0f} mΩ + TPS22950 RON max. Round 9 had R3 33 mΩ + CSD83325L pair.\n")
    pr("| Terminal V | 4 FETs mΩ | path mΩ (round 10) | path mΩ (round 9) |\n|---|---|---|---|")
    r9 = lambda vt: S.R3[2] + S.r_fet(vt - S.VGS_DROP) + R_FUSE[2] + S.R_TRACE_DIS + S.r_port(vt - 0.25)  # noqa: E731
    for vt in (3.40, 3.0, 2.6, vres):
        pr(f"| {vt:.2f} | {4*r_fet1(vt - VGS_LOSS)*1e3:.1f} | {r_path10(vt)*1e3:.1f} | {r9(vt)*1e3:.1f} |")
    pr(f"\nCharge path (4 FETs at VGS 3.0 V − loss + F1 + TCO1 + TCO2 + copper): **{R_PATH_CHG10*1e3:.1f} mΩ** (round 9 "
       f"{(S.R3[2] + S.r_fet(3.0) + R_FUSE[2] + S.R_TRACE_DIS)*1e3:.1f} mΩ).\n")
    pr(f"**Store backlight cap re-derived (`store_cap(0.80)`, 30 s refill scan): {S.LED_STORE_CD} cd/m²** "
       f"({'≥ 250: inside the UX pre-accepted range' if S.LED_STORE_CD and S.LED_STORE_CD >= 250 else '**below 250: flag**'}).\n")
    pr("Must, EOL, no rise credit, ACT at 1.232 W, BT1 refill trajectory (**1 s scan**) + ramps; pass = ≥ 15 min + 60 s.\n")
    pr("| Backlight | η | Room °C | min | margin s | over +60 s | pass |\n|---|---|---|---|---|---|---|")
    res = {}
    cds = sorted({300, 275, 250, S.LED_STORE_CD}, reverse=True)
    for cd in cds:
        led = S.LED_300_W if cd == 300 else S.led_w_cd(cd)
        for eta in (0.85, 0.80):
            for room in S.ROOM_MUST:
                step = 1.0 if cd == S.LED_STORE_CD else 30.0
                tm, _, _ = S.must_t(room, eta, led, step=step)
                res[(cd, eta, room)] = tm
                pr(f"| {cd} cd/m²{' **cap**' if cd == S.LED_STORE_CD else ''}{' (1 s scan)' if step == 1.0 else ''} | {eta:.2f} | "
                   f"{room} | {fm(tm)} | {tm - S.T_REQ:+.1f} | {tm - S.T_REQ - 60:+.1f} | {'✓' if tm >= S.T_REQ + 60 else '✗'} |")
    m80 = min(res[(S.LED_STORE_CD, 0.80, r)] for r in S.ROOM_MUST) - S.T_REQ
    m85 = min(res[(S.LED_STORE_CD, 0.85, r)] for r in S.ROOM_MUST) - S.T_REQ
    pr(f"\n**Must at the cap ({S.LED_STORE_CD} cd/m²), worst room, 1 s scan: η 0.80 {m80:+.1f} s; η 0.85 {m85:+.1f} s** "
       "(round 9 at 265 cd/m²: +74.2 / +159.2 s, 1 s scan, review point 7).\n")
    pr("**Should (5 °C room, 10 min), at the cap, η 0.80 / 0.85:**\n")
    pr("| η | min | margin s |\n|---|---|---|")
    for eta in (0.80, 0.85):
        s5 = S.score(H, S.VF, S.ROOM_SHOULD, "eol", S.ACT, 1.232, eta=eta)
        pr(f"| {eta:.2f} | {fm(s5['t'])} | {s5['t'] - S.T_SHOULD:+.0f} |")
    pr("")

    # ---- 3. recharge
    pr("## 3. Recharge (a)/(b)/(c) with the round-10 path and permit timing\n")
    pr(f"Permit timing in the rest protocol: T_OBS = t_off max {PB['t_off']*1e3:.0f} ms + 10 ms read = {S.T_OBS*1e3:.0f} ms; "
       f"T_REGRANT = n_on {PB['n_on']} × {PM['per'][1]*1e3:.1f} ms + 50 ms = {S.T_REGRANT*1e3:.0f} ms; duty "
       f"{S.DUTY_CHG*60:.2f}/60. Body-diode charging (VSD ≤ {AO['vsd']} V) up to UV_A release max {S.IC['vdl'][2]:.3f} V.\n")
    fmin = S.VF*S.FB_LO
    vstop = S.stop_hi(vres)

    def grid(fast):
        rows, worst, allp = [], dict(a=INF, b=INF, c=INF), True
        for room in (25, 15):
            for ta in (room, room + S.RISE_MIN):
                for life in ("eol", "new-max"):
                    c, r = S.cell(H, ta, life)
                    pe = S.p_cell(S.LED_STORE_W, S.ACT, 1.232)
                    v_end = S.discharge(c, r, fmin - S.RELAX - S.settle_gap(c, r), vstop, pe, tmax=S.T_REQ)[1]
                    sa = S.charge_seq(c, r, v_end, ta, 0.10, life=life, fast=fast)
                    sc = S.charge_seq(c, r, S.V_WORK, ta, 0.10, life=life, fast=fast)
                    ma, mb, mc = S.T_A - sa["t5s"], 3600 - sa["t15s"], S.T_CUT - sc["t5s"]
                    worst = dict(a=min(worst["a"], ma), b=min(worst["b"], mb), c=min(worst["c"], mc))
                    ok = min(ma, mb, mc) >= 60
                    allp &= ok
                    rows.append((room, ta, life, v_end, sa, sc, ma, mb, mc, ok))
        return rows, worst, allp
    rows, worst, allp = grid(False)
    fast = not allp
    if fast:
        rows, worst, allp = grid(True)
    pr(f"Cadence: {'adaptive 15 s near V5 (round 8 smallest fix, still needed)' if fast else '60 s'}.\n")
    pr("| Room °C | Cell °C | Life | session-end OCV | (a) raw / scored min | (b) raw / scored | (c) raw / scored | margins s | pass |")
    pr("|---|---|---|---|---|---|---|---|---|")
    for room, ta, life, v_end, sa, sc, ma, mb, mc, ok in rows:
        pr(f"| {room} | {ta} | {life} | {v_end:.3f} | {fm(sa['t5'])} / {fm(sa['t5s'])} | {fm(sa['t15'])} / {fm(sa['t15s'])} | "
           f"{fm(sc['t5'])} / {fm(sc['t5s'])} | {ma:.0f} / {mb:.0f} / {mc:.0f} | {'✓' if ok else '✗'} |")
    pr(f"\nWorst margins: (a) {worst['a']:.0f} s, (b) {worst['b']:.0f} s, (c) {worst['c']:.0f} s "
       f"({'all ≥ 60 s' if allp else '**not all ≥ 60 s**'}). (c) counts from BT1 READY; BT1 READY worst "
       f"{S.T_BT1_READY/60:.2f} min (unchanged). Double-empty start → store V5 ≤ {(S.T_BT1_READY + S.T_CUT - worst['c'])/60:.1f} min "
       f"(info). One READY loss adds ≤ {S.T_REENTRY:.0f} s → (c) {worst['c'] - S.T_REENTRY:+.0f} s.\n")
    for room in (5,):
        c, r = S.cell(H, room + S.RISE_MIN, "eol")
        sb = S.charge_seq(c, r, S.V_WORK, room + S.RISE_MIN, 0.10, life="eol")
        pr(f"5 °C room + {S.RISE_MIN:.0f} K: window B {'blocked' if sb['blocked'] else 'enabled'}, cut-off → V5 {fm(sb['t5'])} min "
           "(NTC window unchanged: 3.01 °C guaranteed off, 5.57 °C guaranteed on, Q-L1).\n")
    # restart from a UV trip
    bb_, ba_ = LAYER_B["bd"], LAYER_A["bd"]
    uvr = bb_["uv_rel"][2]
    head = S.V_PRE_LO - uvr - AO["vsd"]
    i_r = min(S.I_SET[0], head/(B.RON_CHG + R_PATH_CHG10 + 0.5))
    pr(f"**Restart after a UV trip (round 10 fix).** Layer A: while the CHG permit is granted, Q_OA (gate = Q_CE gate node) turns "
       f"Q_PA on and Q_PA drives DSG_A to VDD_A; OUTA reaches the gate through R_SA {R_SA/1e3:.0f} k, so the override wins "
       f"(≤ {OVR['i_ovr'](ba_['uv_rel'][2])*1e6:.0f} µA from VDD_A, only while charging). With OUTA low and no override the gate "
       f"sits at ≤ {OVR['off_level'](ba_['uv_rel'][2]):.2f} V (< VGS(th) min {AO['vth'][0]} V). The override cannot discharge the "
       "cell: the CHG and DISCH consumer gates are cross-clamped (interlock), so with the CHG permit up the port and the store "
       "converter are off; a fault that defeats the interlock is covered by layer B's UV. Layer B: no override; a dead cell "
       f"charges through the DSG_B body diode until UV_B release (max {uvr:.3f} V): V_PRE min {S.V_PRE_LO:.3f} − {uvr:.3f} − VSD "
       f"{AO['vsd']:.1f} (1 A rating, conservative) = {head:.3f} V across BQ25173 RON + path + ESR → ≥ {i_r*1e3:.0f} mA at the "
       f"release point ({'OK' if i_r >= I_RESTART_MIN else 'FAIL'} vs {I_RESTART_MIN*1e3:.0f} mA); diode loss ≤ "
       f"{AO['vsd']*S.I_SET[2]*1e3:.0f} mW. The first round-10 draft (R_fb latch on both layers, release {ba_['uv_rel'][2]:.3f} V "
       "through two body diodes) could not restart; this is the fix. UV_B hysteresis is small (backup only): a stuck load after an "
       "A failure gives a bounded hiccup — each on-period ends when the loaded terminal reaches UV_B trip, so the OCV stays ≥ UV_B "
       "min ≥ 2.20 V (self-discharge aside). No retry timer. "
       f"Float headroom V_PRE min − float max = {S.V_PRE_LO - V_FLOAT_MAX:.3f} V ≥ VSLEEP {S.VSLEEP:.3f} V.\n")

    # ---- 4. faults
    pr("## 4. Short-circuit and soft faults in the PACK+ zone (layer B fuse/TCO; layer A UV sag)\n")
    pr(f"PACK+ zone = F1/TCO1 output → TPS22950 IN and the TCO2 → PACK+ charger feed (copper only, kept small: L10-2). Faults "
       f"behind the port are limited by TPS22950 ILIM {S.PORT['ilim'][0]:.2f}–{S.PORT['ilim'][2]:.2f} A (A). F1 "
       f"{FUSE['fam']}, I²t melt {FUSE['i2t_melt']} A²s at 10 In, breaking {FUSE['ir']:.0f} A @ {FUSE['v']} V [S]. Clearing: "
       "I ≥ 10 In → t ≤ I²t/I² [S/C]; 2 In ≤ I < 10 In → ≤ 120 s (UL 248-14 200 % rating) [S]; I < 2 In → not credited.\n")
    rfs = (0.0, 0.05, 0.1, 0.3, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0)
    states = (("new, ESR 0.5×max [E]", 25, "nom", S.ESR_MIN_F), ("new, ESR max", 25, "nom", 1.0), ("EOL 25 °C", 25, "eol", 1.0),
              ("EOL 15 °C", 15, "eol", 1.0), ("EOL 5 °C", 5, "eol", 1.0))
    pr("Key: **U** terminal < UV_A min → pair A off at once; **F** fuse clears (time); **E** energy-bounded: cell drains to UV_A "
       "(time at constant I, C new max) with I²R_f at the fault site; TCO2/TCO1 bound temperature.\n")
    pr("| Cell | V0 | " + " | ".join(f"R_f {x:g} Ω" for x in rfs) + " |")
    pr("|---|---|" + "---|"*len(rfs))
    resid = []
    cmax = S.combo(H)[1]
    for lab, ta, life, ef in states:
        _, r = S.cell(H, ta, life)
        r *= ef
        for v0 in (V_FLOAT_MAX, S.V_WORK):
            cells = []
            for rf in rfs:
                rx = (4*AO["rmin"] + R_FUSE[0] + 0.005) if rf == 0 else (4*r_fet1(v0 - VGS_LOSS) + R_FUSE[2] + R_TCO + S.R_TRACE_DIS)
                i = v0/(r + rx + rf)
                term = v0 - i*r
                if term < ba["uv"][0]:
                    cells.append("U")
                elif i >= 10*FUSE["i_n"]:
                    cells.append(f"F {FUSE['i2t_melt']/i**2*1e3:.0f} ms")
                elif i >= 2*FUSE["i_n"]:
                    cells.append("F ≤ 120 s")
                else:
                    t = cmax*(v0 - ba["uv"][2])/max(i, 1e-6)
                    resid.append((lab, v0, rf, i, i*i*rf, t))
                    cells.append(f"E {t/60:.0f} min, {i*i*rf:.2f} W")
            pr(f"| {lab} | {v0:.3f} | " + " | ".join(cells) + " |")
    if resid:
        pr(f"\n**Residual (E) band:** R_f {min(x[2] for x in resid):g}–{max(x[2] for x in resid):g} Ω, I ≤ {max(x[3] for x in resid):.2f} A, "
           f"≤ {max(x[4] for x in resid):.2f} W at the site, ≤ {max(x[5] for x in resid)/60:.0f} min to UV_A (C new max). Inside the "
           "PACK+ zone the site sits next to TCO1/TCO2 (B0 opens 71–75 °C): temperature bound = TCO open + gradient [E; bench B-T10]. "
           "Same class as the ruling's F6 band; lead question Q10-2.\n")
    i_hard = V_FLOAT_MAX/(S.combo(H)[2]*S.ESR_MIN_F + 4*AO["rmin"] + R_FUSE[0] + 0.005)
    pr(f"Hard short peak (new cell, ESR 0.5 × DC max [E], cold FETs/fuse min): **{i_hard:.0f} A** ≤ F1 breaking {FUSE['ir']:.0f} A ✓; "
       f"≤ AO8810 IDM [S 30 A class pulsed: check X-IDM] for ≤ {FUSE['i2t_melt']/i_hard**2*1e3:.0f} ms; cell Isc {S.PARTS['HSH1840']['isc']} A [S].\n")
    pr(f"**Charger into a PACK+ short (F6):** BQ25173 CC ≤ {S.I_SET[2]*1e3:.0f} mA (OCP 0.9–1.1 A latched not reached), "
       f"≤ {S.V_PRE_HI*S.I_SET[2]:.2f} W at the site; bounded by TCO2 (in the feed, inside the zone, opens 71–75 °C) [E temperature "
       "gradient: B-T10]; the permit drops /CE within t_off on a hang; firmware PACK+ stop not credited.\n")

    # ---- 5. permits
    p = PB
    pr("## 5. Permits (functional; fail-off ≤ 500 ms at the consumer)\n")
    pr(f"Per direction: GPIO (software toggled, period {PM['per'][0]*1e3:.1f}–{PM['per'][1]*1e3:.1f} ms) → C_c {PM['cc']*1e9:.0f} nF C0G "
       f"→ BAT54S → hold C_h {PM['ch']*1e9:.0f} nF C0G ∥ R_b {PM['rb']/1e6:.1f} M ∥ (R_s {PM['rs']/1e3:.0f} k + R_pd {PM['rpd']/1e6:.1f} M) "
       f"→ consumer gate = hold × {p['ratio']:.3f}. GPIO55 = CHG, GPIO54 = DISCH.\n")
    pr("| Quantity | Value | Basis |\n|---|---|---|")
    pr(f"| Steady hold, slow corner (V_SYS 3.0 V, VOH −0.1, 2 × VF 0.37) | {p['sl']['vss']:.2f} V peak, {p['sl']['trough']:.2f} V trough → gate {p['trough_gate']:.2f} V | [C] |")
    pr(f"| Steady hold, fast corner | {p['fa']['vss']:.2f} V | [C] |")
    pr(f"| n_on (gate trough > highest VIH + 0.2 V) | {p['n_on']} edges, t_on ≤ {p['t_on']*1e3:.0f} ms | [C] |")
    for name, vil, vih, tc, toff in p["rows"]:
        pr(f"| Fail-off to {name} (gate < {vil} V) | {toff*1e3:.0f} ms | [C/S] |")
    pr(f"| **Fail-off bound (stuck, stale or missing command)** | **{p['t_off']*1e3:.0f} ms ≤ 500 ms** | [C] |")
    pr(f"| Single fault: R_b open / R_pd open | {p['t_rb']*1e3:.0f} / {p['t_rpd']*1e3:.0f} ms | [C] functional |")
    pr(f"| GPIO stuck high or low (DC) | C_c blocks DC → hold decays as above | topology |")
    pr(f"| Boot glitch: one edge at the fast corner | gate +{p['one_edge']:.2f} V → enable ≤ {p['t_glitch']*1e3:.0f} ms | [C] harmless (layers independent) |")
    pr(f"| WDO asserted (TPS3430, stub B) | holds clamped ≤ {p['wdo_clamp']:.2f} V (BAT54C at ≤ {p['i_pump']*1e6:.0f} µA pump current) < 0.35 V | [E: BAT54 VF at 20 µA; B-P1] |")
    pr("| Power-up, brownout, power-down | ESP32 GPIOs Hi-Z with 100 k pad pull-downs → no edges → holds 0 / decaying; any hold charge expires ≤ t_off | topology |")
    pr("| Fresh request after reset / WDO release | only new edges charge the hold; no DC path can hold a grant | topology |")
    pr("| Interlock (both requested) | Q_ILD (gate = CHG hold) clamps the DISCH consumer gate; Q_ILC (gate = DISCH hold) clamps Q_CE: both off once either hold ≥ 1.0 V | [S DMG1012T VGS(th) ≤ 1.0 V] |")
    pr(f"| Break-before-make | firmware T_HANDOFF {S.T_HANDOFF:.0f} s ≥ t_off; a firmware fault can overlap ≤ the 1.0 → 0.35 V decay ({p['fa']['tau']*math.log(1/0.35)*1e3:.0f} ms) | [C] functional |")
    pr("")

    # ---- 6. FMEA
    pr("## 6. FMEA (per part / net; single fault across the layers)\n")
    pr("| Part / net | Fault | Layer A | Layer B | Coverage after the fault | Blocker |\n|---|---|---|---|---|---|")
    for row in FMEA:
        pr("| " + " | ".join(row) + " |")
    nb = sum(1 for r_ in FMEA if r_[5].startswith("**"))
    pr(f"\n{len(FMEA)} rows; single faults that defeat both layers: **{nb}** (the cell−/GND bridge, excluded by layout rule L10-1 "
       "pending the lead's ruling Q10-4). Common elements reviewed: cell tabs (separate Kelvin traces per layer), packages "
       "(none shared), supplies (separate RC from separate traces), references (two parts; same TI 400 mV architecture — "
       "systematic diversity limited, stated), readback (input-only dividers, no control path).\n")

    # ---- 7. quiescent, install-by
    pr("## 7. Quiescent draw and install-by\n")
    pr("| Item | µA | Basis |\n|---|---|---|")
    for n, v, src in LEAK_ITEMS:
        pr(f"| {n} | {v*1e6:.2f} | {src} |")
    pr(f"| **Total (cell + board)** | **{LEAK10*1e6:.1f}** | round 9: 116.5 |")
    c_new = S.combo(H)[0]
    c_cold = c_new*S.cold(0)[0]
    d_uv = c_cold*(2.90 - ba["uv"][2])/LEAK10/86400
    i_post = LEAK10 + I_UVA
    d_22 = d_uv + c_cold*(ba["uv"][2] - 2.20)/(i_post + I_UVB)/86400
    pr(f"\nShip 2.95 ± 0.05 V (worst 2.90), C new min × cold(0 °C) = {c_cold:.0f} F, stored 0–25 °C. To UV_A max "
       f"{ba['uv'][2]:.3f} V: **{d_uv:.1f} days**. After the trip OUTA sinks the pull-up + R_fb (+{I_UVA*1e6:.1f} µA; B adds "
       f"{I_UVB*1e6:.1f} µA when it trips): to 2.20 V ≥ **{d_22:.1f} days** total (bound, both trip currents from UV_A). "
       f"**Install-by stays 21 days** (conditional, unchanged conditions; calculated {d_uv:.1f} ≥ 21). A unit past UV_A restarts "
       "when the firmware grants CHG (A overridden; B charges through one body diode, §3) down to 2.20 V; below that FW-LOW → "
       "service.\n")

    # ---- 8. part count
    pr("## 8. Part count (protection + permits + readback, same scope as round 9's 122 + 7 core + 10 readback = 139)\n")
    blocks = [
        ("Layer A", ["U_A TPS3700", "R1_A", "R2_A", "R3_A", "R_fb_A", "C_INA_A", "R_VDD_A", "C_VDD_A", "R_pu OUTA_A (DSG_A gate)",
                     "R_pu OUTB_A (Q_P_A gate)", "Q_P_A DMG1013T", "Q_M_A DMG1012T", "R_gM_A 1 M", "R_pu CHG_A 220 k", "Q_A AO8810",
                     "Q_OA DMG1012T (override)", "Q_PA DMG1013T (override)", "R_gPA 1 M", "R_SA 22 k"]),
        ("Layer B", ["U_B TLV6700", "R1_B", "R2_B", "R3_B", "R_fb_B", "C_INA_B", "R_VDD_B", "C_VDD_B", "R_pu OUTA_B",
                     "R_pu OUTB_B", "Q_P_B DMG1013T", "Q_M_B DMG1012T", "R_gM_B 1 M", "R_pu CHG_B 220 k", "Q_B AO8810",
                     "F1 3403.0168", "TCO1 B0", "TCO2 B0"]),
        ("Permits", ["R_pad C 100 k", "C_c C", "D_C BAT54S", "C_h C", "R_b C", "R_s C", "R_pd C", "R_pad D 100 k", "C_c D", "D_D BAT54S",
                     "C_h D", "R_b D", "R_s D", "R_pd D", "D_W BAT54C (WDO clamp)", "Q_ILC DMG1012T", "Q_ILD DMG1012T",
                     "Q_CE DMG1012T", "R_CE 4.7 k"]),
        ("Readback", ["R_M top 1 M", "R_M bottom (M_S divider)", "R_CEr 100 k (/CE → U150 bit)"]),
    ]
    tot = 0
    pr("| Block | Parts | Count |\n|---|---|---|")
    for n, lst in blocks:
        tot += len(lst)
        pr(f"| {n} | {', '.join(lst)} | {len(lst)} |")
    pr(f"| **Total** | | **{tot}** (round 9 same scope 139; round 8 basis 84) |")
    pr("\nRemoved: S-82A1ABT + R1/C1/R2, R3 33 mΩ, CSD83325L, BST2/UVK/LOT-S/LOT-I comparators and strings, kill chain "
       "(Q_K1/Q_K2, T1/T2, reservoirs), hold/retry (AUP1G74, R_H/C_H), TPS3831 ×2, AUP logic ×12, TLV3011B ×2, DMN63D8LDW ×4, "
       "U150/ADS1115 gate-node readback series parts. Kept and not counted (same as round 9): BQ25173, TPS61023, TPS22950, "
       "TPS63802, NTC + TLV7042 window, Q_NTC, ADS1115, ADS7953.\n")
    FW = dict(m80=m80, m85=m85, cap=S.LED_STORE_CD, worst=worst, d_uv=d_uv, leak=LEAK10, parts=tot)
    pr("## 9. Summary line\n")
    pr(f"cap {FW['cap']} cd/m²; Must η 0.80 {m80:+.1f} s, η 0.85 {m85:+.1f} s; recharge worst (a) {worst['a']:.0f} s, (b) "
       f"{worst['b']:.0f} s, (c) {worst['c']:.0f} s; quiescent {LEAK10*1e6:.1f} µA; install-by calc {d_uv:.1f} d (stated 21); parts {tot}.")


if __name__ == "__main__":
    if LAYER_A is None or LAYER_B is None:
        print("threshold design failed", LAYER_A, LAYER_B)
        sys.exit(1)
    main()
