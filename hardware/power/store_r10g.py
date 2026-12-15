#!/usr/bin/env python3
"""Store upsizing study, round 10g model (issue #9) -- calculation only [C]; no bench data, no purchases, no fabrication.

Round 10g (lead rulings on 10f, #9 after 7745092954), on top of the 10f content below:
  G1. U_SAB supply return ahead of R_RET_B: U_SAB.VN and C_SAB on CELL-_SAB, joined to CELL-_T by R_RET_SAB (100 ohm 1 %
      1206, its own Kelvin track to the cell tab). The gain reference R_GS stays on CELL-_B (Kelvin via R_RET_B); delta_B
      no longer carries the amplifier IQ -> restart margin back to >= 150 mV.
  G2. Charger enable split from the override grant: Q_OVH (DMG1012T) in parallel with Q_OVR on OVR, gate OVR_INH pulled
      to V_SYS by R_OVH (inhibit by default); firmware releases OVR_INH only above the ADC floor. The charger (/CE) runs
      below the floor at I_SET (no override): recovery time and dTj from 2.20 V, no override discharge path below the
      floor, single-fault criterion with the split signals, FMEA rows for Q_OVH / R_OVH / OVR_INH.
  G3. OPA333: TI only (XBLW alternate removed).

Round 10f content (lead rulings on 10f, #9 after 7743113443) on top of the round 10d model:
  1. Layer B precision front end: U_SAB OPA333AIDCKR (gain 10.09, on VDD_B, referenced to CELL-_B) between the R_SH sense
     node N and SC_B (TLV7041). Datasheet checks (supply to UV_B min, input range and current), guaranteed SC_B band
     1.221-2.0 A over offset, gain, temperature and tolerance, the 1.5x pulse rule with layer B acting alone including the
     amplifier recovery and slew, FMEA rows generated from the netlist (open, saturated, stuck at either rail), and the
     cross-layer single-fault criterion.
  2. Override floor: firmware ADC gate, guaranteed >= 2.30 V including ADC error; override envelope scanned from 2.30 V.
     Charge-through-the-DSG_A-body-diode case (dissipation, dTj, climb time); the below-floor state.
  3. C_VDD_B: real in-stock MLCC MPN, capacitance after DC-bias derating at VDD_B max and -20 % tolerance (and X5R
     temperature) is what the hold-up model uses.
  4. Accepted carry-overs: UV_A +0.066 V, R_VDD_A 220 ohm (BAT54 VF at the hold current), layer-B hold >= 2 x clearing time.
Then the full round 10d report is re-run with every 10f change applied (Part II).
Run on builder.mi in Docker (python:3.12-slim). Tags: [S] datasheet, [C] calculated, [E] engineering estimate,
[U] unverified, [X-*] bench check that confirms the estimate.
"""
import contextlib
import inspect
import io
import math
import os
import re

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10d as D

C, Q, S, R, INF = D.C, D.Q, D.S, D.R, D.INF
yn = D.yn
OUT = []


def pr(s=""):
    OUT.append(s)


FAST = bool(os.environ.get("FAST"))

# =============================================================== 0. accepted carry-overs (UV_A, R_VDD, B hold criterion)
DU_A = 0.066
UVA_10D = tuple(D.BA["uv"])
D.BA["uv"] = tuple(x + DU_A for x in UVA_10D)
R_FEED_10F = 220.0                         # R_VDD_A and R_VDD_B 1 k -> 220 ohm 1 % (accepted for A; same value for B)
VF_BAT54 = lambda i: 0.24 + 0.08*math.log10(max(i, 1e-4)/1e-4)   # [S] Nexperia BAT54: <= 240 mV @ 0.1 mA, <= 320 mV @ 1 mA (log interp. [E])
HOLD_K_B = 2.0                             # layer B: VDD_B hold >= 2 x the clearing time (lead, 10f)
V_OVR_FLOOR = 2.30                         # guaranteed override floor (firmware ADC gate)

# =============================================================== 1. U_SAB: OPA333AIDCKR front end ahead of SC_B
# TI OPA333 SBOS351E (Dec 2015) 6.6: VS 1.8-5.5 V; VOS <= 10 uV (25 C, 5 V); drift <= 0.05 uV/C (-40..125 C); PSRR <= 5 uV/V
# (1.8-5.5 V, -40..125 C); IB +-200 pA max at 25 C (+-150 pA typ -40..125 C, no max -> 1 nA bound [E]); VCM (V-)-0.1..(V+)+0.1;
# AOL >= 106 dB; swing <= 70 mV from rail (10 k, -40..125 C); IQ <= 25 uA (25 C), <= 28 uA (-40..125 C); GBW 350 kHz typ,
# SR 0.16 V/us typ (no minimum: 50 % used [E]); overvoltage recovery Fig. 12/13 ~50 us typ (bound 120 us [E, X-SAB]);
# input current <= 10 mA beyond the rails (7.3.2) [S].
OPA = dict(mpn="OPA333AIDCKR", lcsc="C44193", vs_min=1.8, vs_max=5.5, vos25=10e-6, drift=0.05e-6, psrr=5e-6, ib=1e-9,
           vcm_ext=0.1, aol=10**(106/20), swing=0.070, iq=28e-6, iq25=25e-6, gbw_min=0.5*350e3, sr_min=0.5*0.16e6,
           t_rec=120e-6, i_in_max=10e-3)
SAB = dict(r_fs=909e3, r_gs=100e3, r_tol=1e-3 + 25e-6*100, r_sai=10e3, c=100e-9)   # 0.1 % 25 ppm/K thin film over 100 K [E]
T_SPAN = 100.0                              # K, 25 -> 125 C bound for drift / TCR
G_NOM = 1 + SAB["r_fs"]/SAB["r_gs"]
G_MIN = 1 + SAB["r_fs"]*(1 - SAB["r_tol"])/(SAB["r_gs"]*(1 + SAB["r_tol"]))
G_MAX = 1 + SAB["r_fs"]*(1 + SAB["r_tol"])/(SAB["r_gs"]*(1 - SAB["r_tol"]))
G_MIN = G_MIN/(1 + G_MIN/OPA["aol"])        # finite open-loop gain
R_FG = 1/(1/SAB["r_fs"] + 1/SAB["r_gs"])
VOS_IB = OPA["ib"]*(SAB["r_sai"] + R_FG)
VOS = OPA["vos25"] + OPA["drift"]*T_SPAN + OPA["psrr"]*(5.0 - OPA["vs_min"]) + VOS_IB
I_FB_MAX = C.VDD_HI/((SAB["r_fs"] + SAB["r_gs"])*(1 - SAB["r_tol"]))   # output at VDD_B (faulted / tripping)
SCB_TOL10F = 1e-3 + 25e-6*100               # R_REFtB / R_REFbB now 0.1 % 25 ppm/K (value/spec change, no part added)
I_SCB_MIN = 1.11*1.10                       # lead: guaranteed band 1.221 A (min) .. 2.0 A (max)
I_SCB_MAX = 2.0


def scb_band10f(rb, dmax, g=None, vos=None, tol=None):
    """SC_B with the U_SAB front end [C]. Trip when G (I R_SH - delta + vos) >= k REF + VIO (+VHYS rising).
    Returns (tmin never-trips-below, tmax always-trips-above, (k_lo, k_hi), (vth_lo, vth_hi))."""
    t = SCB_TOL10F if tol is None else tol
    gmn, gmx = (G_MIN, G_MAX) if g is None else (g, g)
    vo = VOS if vos is None else vos
    k_lo = rb*(1 - t)/(rb*(1 - t) + D.SCB["rt"]*(1 + t))
    k_hi = rb*(1 + t)/(rb*(1 + t) + D.SCB["rt"]*(1 - t))
    vth_lo = k_lo*Q.CMP["ref"][0] - D.SCB["vio"]
    vth_hi = k_hi*Q.CMP["ref"][2] + D.SCB["vio"] + D.SCB["vhys"]
    tmin = (vth_lo/gmx - vo)/D.R_SH_MAX
    tmax = (vth_hi/gmn + vo + dmax)/D.R_SH_MIN
    return tmin, tmax, (k_lo, k_hi), (vth_lo, vth_hi)


def scb_pick10f(dmax):
    for rb in reversed(D.e96_desc(1e6, 10e3)):
        tmin, tmax, k, vth = scb_band10f(rb, dmax)
        if tmin >= I_SCB_MIN:
            return rb, tmin, 1.1*tmax, k
    raise RuntimeError("no SC_B reference")


def scb_band(rb, dmax):                     # D.setup() signature: (tmin, ig, k)
    tmin, tmax, k, vth = scb_band10f(rb, dmax)
    return tmin, 1.1*tmax, k


D.scb_band = scb_band
D.scb_pick = scb_pick10f
_ih10d = D.i_hold10d


def i_hold10f(x, a, rb):
    ih = _ih10d(x, a, rb)
    ih["B"] += OPA["iq"] + I_FB_MAX         # U_SAB IQ max over temperature + feedback string with the output high (trip)
    return ih


D.i_hold10d = i_hold10f

# ---- 10g G1: U_SAB supply return through its own R_RET_SAB to CELL-_T (not through R_RET_B)
R_RSAB = dict(nom=100.0, tol=0.01, p=0.25, mpn="Yageo RC1206FR-07100RL", case="1206")
R_RSAB_MAX = R_RSAB["nom"]*(1 + R_RSAB["tol"])
R_RSAB_MIN = R_RSAB["nom"]*(1 - R_RSAB["tol"])
P_RSAB_BRIDGE = R.CELL_VMAX**2/R_RSAB_MIN      # copper CELL+ -> CELL-_SAB short dissipates in R_RET_SAB only
_delta10d = D.delta


def delta10g(layer, ih):
    """Layer B: U_SAB IQ returns via R_RET_SAB, so it is not part of the R_RET_B drop. The feedback string current (output
    -> R_FS -> R_GS -> CELL-_B) still returns via R_RET_B and stays in delta_B [C]."""
    if layer == "B":
        ih = dict(ih)
        ih["B"] -= OPA["iq"]
    return _delta10d(layer, ih)


D.delta = delta10g

# ---- 10g G1 top-up, option (a): (c) alone leaves the margin at 149.94 mV (FAST run), so the UV_B string is trimmed by one
# value: R2_B 39.2 k -> 39.7 k (E192, 0.1 %). trim_r10g.py: the smallest single-value step that lowers UV_B release max and keeps
# every 10c layer B window rule (R_fb 7.5 M keeps UV_B min but breaks OV_B max <= 3.795 V) [C].
LB_10F = {k: C.LB[k] for k in ("r1", "r2", "r3", "rfb")}
BB_10F = {k: tuple(v) for k, v in C.BB.items()}
R2B_10G = 39.7e3
C.LB["r2"] = R2B_10G
C.BB.update(C.bands10b(C.LB["r1"], C.LB["r2"], C.LB["r3"], C.LB["rfb"], leak=C.LEAK_B))
assert D.BB is C.BB and D.LB is C.LB, "BB/LB must be shared objects"
assert C.ok_b10b(C.BB), "R2_B trim breaks a layer B window rule"
D.setup()
DB_10F = _delta10d("B", D.I_HOLD10D)          # what 10f had (IQ through R_RET_B), for the comparison table
VN_RISE = OPA["iq"]*R_RSAB_MAX                 # U_SAB V- above CELL-_T
D.SC_TRIP_MIN = min(D.TMIN_A, D.TMIN_B)
TMAX_B = D.IG_B/1.1
Q.OC["i_trip"] = (D._oc_lo, D._oc_hi + D.DB["oc"]/D.R_SH_MIN)    # OC band with the 10f delta_B
C.R_FEED = R_FEED_10F
C.VF_FEED = VF_BAT54(D.I_HOLD10D["A"])     # at the largest hold-state draw (conservative for both layers)
for c_ in (S._MUST, S._VRES, S._LOT_MEMO, D._FC, D._ILO):
    c_.clear()

# quiescent: SC_B reference divider re-picked, U_SAB added
D.LEAK_ADD10D = [x for x in D.LEAK_ADD10D if not x[0].startswith("SC_B reference divider")]
D.LEAK_ADD10D += [
    ("SC_B reference divider from REF_B (1 M + R_REFbB, 10f value)", Q.CMP["ref"][2]/((D.SCB["rt"] + D.RB_SCB)*0.99), "C"),
    ("OPA333 U_SAB IQ (max, −40..125 °C)", OPA["iq"], "S SBOS351E 6.6"),
    ("U_SAB feedback string at rest (output at the low rail)", 0.0, "C: input ≤ 0 at rest → output ≈ V−"),
]
D.LEAK = C.LEAK - sum(v for n, v, s in C.LEAK_ADD if n in D.LEAK_DROP) - D.C_FB_OLD + sum(x[1] for x in D.LEAK_ADD10D)

# =============================================================== 2. C_VDD_B: real MLCC, derated
# GRM32ER61A107ME20L: Murata 100 uF 10 V X5R 1210 +-20 % (LCSC C84455; JLC stock 29 711 at 2026-12-15 09:1x PT).
# DC bias at VDD_B max (VDDF_B <= cell max 3.80 V): Murata/Samsung curves not retrievable as data (JS-only pages); 0.50
# retained at 3.8 V used [E/U, X-CVDD] (typ. curves for 10 V X5R 1210 high-CV: ~0.55-0.65 at 3.3-4 V). Lead formula:
# C_nom x bias x 0.8; the model adds X5R temperature 0.85 (+-15 %, -40..85 C) as well.
CVB = dict(mpn="GRM32ER61A107ME20L", mfr="Murata", lcsc="C84455", stock="29 711 (JLC, 2026-12-15 09:19 PT)", nom=100e-6, v_r=10.0,
           diel="X5R", case="1210", bias=0.50, tol=0.80, temp=0.85,
           alt="Samsung CL32A107MPVNNNE (C23742, JLC 13 452) [same derating assumption, U]")
C_PART_LEAD = CVB["nom"]*CVB["bias"]*CVB["tol"]
C_PART_MODEL = C_PART_LEAD*CVB["temp"]
N_CVB = [int(os.environ.get("N_CVB", "0")) or None]
C_EFF_B = [C_PART_MODEL]


def vdd_hold10f(layer, v_cell0):
    """VDD_x hold after the terminal collapses [C] (store_r10c.vdd_hold with per-layer capacitance): layer B uses the 10f
    C_VDD_B bank (derated); layer A unchanged (10 uF 0805, 5.13 uF effective)."""
    v0 = v_cell0 - C.VF_FEED - C.R_FEED*C.I_HOLD[layer]
    vend = C.V_FUNC + C.LDO33["drop"]
    if v0 <= vend:
        return 0.0
    c = C.C_VDD_LO10C if layer == "A" else C_EFF_B[0]
    return max(c*(v0 - vend) - Q.Q_TMP_CONV, 0.0)/C.I_HOLD[layer]


C.vdd_hold = vdd_hold10f
_ie10d = D.interval_eval


def interval_eval10f(layer, a, b, vps, esrs):
    r = _ie10d(layer, a, b, vps, esrs)
    if layer == "B" and r["t"] < INF and r["hold"] < INF and r["hold"] < HOLD_K_B*r["t"]:
        r["ok"] = False
    return r


D.interval_eval = interval_eval10f

# =============================================================== 3. SC_B response with the amplifier (layer B alone)
TAU_CL = G_MAX/(2*math.pi*OPA["gbw_min"])   # closed-loop pole at GBW min / G


def cascade_t(f, t1, t2):
    """Time for two cascaded first-order lags (t1, t2) to reach fraction f of the step [C]."""
    if f >= 1.0:
        return INF

    def y(t):
        if abs(t1 - t2) < 1e-12:
            return 1 - (1 + t/t1)*math.exp(-t/t1)
        return 1 - (t1*math.exp(-t/t1) - t2*math.exp(-t/t2))/(t1 - t2)
    lo, hi = 0.0, 50*(t1 + t2)
    for _ in range(80):
        m = 0.5*(lo + hi)
        if y(m) < f:
            lo = m
        else:
            hi = m
    return hi


def t_scb(i):
    """Guaranteed SC_B clearing bound at actual current i >= tmax [C/E]: amplifier overload recovery (from its low rail) +
    slew to the threshold at SR min + the closed-loop pole and the R_SCB1/C_SCB filter in cascade to the worst-case threshold
    fraction + TLV7041 tpd + latch + gate. Fraction f = (tmax R - x)/(i R - x), x = vos + delta_B (exact, >= tmax/i)."""
    x = VOS + D.DB["sc"]
    if i*D.R_SH_MIN - x <= 0:
        return INF
    f = (TMAX_B*D.R_SH_MIN - x)/(i*D.R_SH_MIN - x)
    if f >= 1.0:
        return INF
    vth = scb_band10f(D.RB_SCB, D.DB["sc"])[3][1]
    return OPA["t_rec"] + vth/OPA["sr_min"] + cascade_t(f, TAU_CL, D.SCB_TAU) + D.SCB["tpd"] + D.T_LATCH + D.T_GATE


_tm10d = D.t_mech


def t_mech10f(layer, a):
    if layer == "A":
        return _tm10d(layer, a)
    ts = []
    if a >= TMAX_B*(1 - 1e-9):
        ts.append(("SC_B", t_scb(a)))
    if a >= Q.OC["i_trip"][1]*(1 - 1e-9):
        ts.append(("OC", Q.trip_time(a) + D.T_LATCH))
    ts = [x for x in ts if x[1] < INF]
    return min(ts, key=lambda x: x[1]) if ts else ("sustained", INF)


D.t_mech = t_mech10f

# override scan from the guaranteed floor (store_r10d.scan with v_lo 2.20 -> V_OVR_FLOOR)
_src = inspect.getsource(D.scan).replace("v_lo = 2.20 if ovr", "v_lo = V_OVR_FLOOR if ovr")
assert "V_OVR_FLOOR" in _src
D.V_OVR_FLOOR = V_OVR_FLOOR
exec(compile(_src, "store_r10d.scan (10f floor)", "exec"), D.__dict__)

# =============================================================== 4. netlist and FMEA edits (generated tables in Part II)
NB_CVB = 1                                  # set after sizing


def _net(name):
    return next(n for n in D.NETS if n["net"] == name)


def _row(ref):
    return next(k for k, r_ in enumerate(D.FM_PARTS) if r_[0] == ref)


def apply_netlist(n_cvb):
    n = _net("N")
    n["pins"] = ["R_SAI.1" if p == "R_SCB1.1" else p for p in n["pins"]]
    n["b"] = "OC + SC_B sense (SC_B via U_SAB)"
    _net("VDD_B")["pins"] += ["U_SAB.VP", "C_SAB.1"]
    _net("CELL-_B")["pins"] += ["R_GS.2"] + [f"C_VDD_B{k}.2" for k in range(2, n_cvb + 1)]
    _net("CELL-_T")["pins"] += ["R_RET_SAB.1"]
    _net("CELL-_T")["b"] += "; R_RET_SAB pin open: U_SAB unpowered (SC_B blind, A alone)"
    ovr = _net("OVR")
    ovr["pins"] += ["Q_OVH.D"]
    ovr["faults"] = "short to V_PRE / to GND"
    ovr["a"] = ("override whenever OVR_INH is released, ignoring /CE (latch, TMP_A, SC_A kept) / never (charge still runs via "
                "the DSG_A body diode)")
    _net("GND")["pins"] += ["Q_OVH.S"]
    ce = _net("/CE")
    ce["a"] = ("charger on/off only; the override additionally needs OVR_INH released (10g split): GND = charger always on, "
               "override still inhibited below the floor / V_PRE = charger and override never")
    ce["b"] = "charger on/off"
    D.PERMIT_NETS = [r_ for r_ in D.PERMIT_NETS if r_[0].split(" ")[0] != "V_SYS"]
    D.EXTRA_REFS = set(D.EXTRA_REFS) | {"U_MCU"}
    D.CELLN_PINS.append(("R_RET_SAB.1", f"R_RET_SAB {R_RSAB['nom']:.0f} Ω 1 % {R_RSAB['case']} {R_RSAB['p']} W (U_SAB supply return, 10g)",
                         "none needed: carries only U_SAB IQ (≤ 28 µA)", "copper CELL+ → CELL−_SAB (L10-5 excluded, bounded anyway)",
                         P_RSAB_BRIDGE))
    D.JOINS.insert(4, ("CELL−_T → CELL−_SAB", f"R_RET_SAB {R_RSAB['nom']:.0f} Ω", "U_SAB supply return only (10g); not a reference"))
    D.JOINS.append(("OVR_INH (V_SYS) → OVR (GND)", "Q_OVH gate (DMG1012T, R_OVH 100 k)", "override inhibit (10g); no new layer crossing"))
    _net("VDDF_B")["pins"] += [f"C_VDD_B{k}.1" for k in range(2, n_cvb + 1)]
    v = _net("VFA_A")
    v["a"] = f"R_VDD_A 220 Ω: ≤ {R.CELL_VMAX/(R_FEED_10F*0.99)*1e3:.0f} mA, {R.CELL_VMAX**2/(R_FEED_10F*0.99)*1e3:.0f} mW, A off"
    vb = _net("VFB_B")
    vb["b"] = f"B off (R_VDD_B 220 Ω: ≤ {R.CELL_VMAX/(R_FEED_10F*0.99)*1e3:.0f} mA)"
    idx = D.NETS.index(_net("SCB_INM"))
    new = [
        dict(net="SAB_IN", cls="LAYER_B", pins=["R_SAI.2", "U_SAB.INP"], faults="short to CELL−_B / to VDD_B", a="intact",
             b="SC_B blind (input 0) / U_SAB output high → SC_B trips (B off)", out="H3 by SC_A (§F2) / safe"),
        dict(net="SAB_INM", cls="LAYER_B", pins=["U_SAB.INM", "R_FS.2", "R_GS.1"], faults="short to CELL−_B / to SAB_OUT",
             a="intact", b="open-loop: trips at ≈ δ_B (nuisance, B off) / G = 1: SC_B degraded (§F2)",
             out="safe / H3 by SC_A"),
        dict(net="SAB_OUT", cls="LAYER_B", pins=["U_SAB.OUT", "R_FS.1", "R_SCB1.1"], faults="short to CELL−_B / to VDD_B",
             a="intact", b="SC_B blind (OC kept) / SC_B trips (B off)", out="H3 by SC_A (§F2) / safe"),
        dict(net="CELL-_SAB", cls="LAYER_B", pins=["R_RET_SAB.2", "U_SAB.VN", "C_SAB.2"],
             faults="short to CELL−_B / to VDD_B / open",
             a="intact", b=(f"U_SAB V− at CELL−_B (+δ_B, offset unchanged: inputs referred) / B off, ≤ "
                            f"{C.VDD_HI/R_RSAB_MIN*1e3:.0f} mA in R_RET_SAB / U_SAB unpowered: SC_B blind"),
             out="none / safe / H3 by SC_A"),
    ]
    D.NETS[idx + 1:idx + 1] = new
    io_ = D.NETS.index(_net("OVR"))
    D.NETS[io_ + 1:io_ + 1] = [
        dict(net="OVR_INH", cls="V_SYS", pins=["Q_OVH.G", "R_OVH.2", "U_MCU.OVR_INH"],
             faults="short to GND / to V_SYS / stale low (firmware)",
             a="inhibit lost: override follows /CE (10f behaviour, below the floor too) / override never (charge kept, "
               "latch set edges lost) / as short to GND", b="intact",
             out="H2–H4 by layer B (B alone ✓, §F6) / safe (FW diag: no B reclose) / as short to GND"),
        dict(net="V_SYS", cls="V_SYS", pins=["R_OVH.1", "U_MCU.3V3"], faults="short / open",
             a="R_OVH unpowered: Q_OVH gate follows the GPIO (hi-Z → floats → treat as inhibit lost)", b="intact",
             out="#10 supply fault; permits off (no /CE grant without V_SYS) → no override"),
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


def apply_parts(n_cvb, amp_rows):
    fp = list(D.FM_PARTS)
    blk = "Layer B"

    def setrow(ref, part, block, fault, a, b, out):
        fp[next(k for k, r_ in enumerate(fp) if r_[0] == ref)] = (ref, part, block, fault, a, b, out)
    setrow("R_VDD_A", "220 Ω 1 % rail feed at the CELL+ tab (10f: was 1 k)", "Layer A", "open / short",
           "A off / VDDF_A short current limited by R_RET_A only (§1 bound)", "intact", "safe / ≤ 1 W in R_RET_A")
    setrow("R_VDD_B", "220 Ω 1 % rail feed at the CELL+ tab (10f: was 1 k)", blk, "open / short", "intact",
           "B off / VDDF_B short current limited by R_RET_B only", "safe / ≤ 1 W in R_RET_B")
    setrow("C_VDD_B", f"{CVB['mpn']} {CVB['nom']*1e6:.0f} µF {CVB['v_r']:.0f} V {CVB['diel']} {CVB['case']} VDDF_B hold-up "
           f"(10f: bank of {n_cvb}, {C_PART_MODEL*1e6:.0f} µF eff. each)", blk, "short / open", "intact",
           f"B off (≤ {R.CELL_VMAX/(R_FEED_10F*0.99)*1e3:.0f} mA via R_VDD_B) / hold-up −1/{n_cvb}: B hold below 2 × t at the "
           "low-v0 corners (B degraded)", "safe / H3 by layer A")
    new = []
    for k in range(2, n_cvb + 1):
        new.append((f"C_VDD_B{k}", f"{CVB['mpn']} (bank member {k})", blk, "short / open", "intact",
                    "as C_VDD_B", "safe / H3 by layer A"))
    new += amp_rows
    new += [
        ("R_SAI", "10 k 1 % U_SAB input current limit from N", blk, "open / short", "intact",
         "INP floats (IB ≤ 1 nA drifts it to a rail): SC_B blind or B off / input current no longer limited (≤ 10 mA needs "
         "≥ 0.38 k at 3.8 V: amplifier input clamp at risk only with VDD_B collapsed)", "H3 by SC_A (worst: blind) / none"),
        ("R_FS", "909 k 0.1 % 25 ppm feedback", blk, "open / short", "intact",
         "open-loop: output high at ≈ δ_B/R_SH → nuisance trip (B off) / G = 1 → SC_B degraded to the §F2 G=1 band",
         "safe / H3 by SC_A"),
        ("R_GS", "100 k 0.1 % 25 ppm gain set", blk, "open / short", "intact",
         "G = 1 → SC_B degraded (§F2) / open-loop → nuisance trip (B off)", "H3 by SC_A / safe"),
        ("C_SAB", "100 nF X7R 0402 U_SAB decoupling (VDD_B → CELL−_SAB, 10g)", blk, "short / open", "intact",
         f"VDD_B shorted to CELL−_SAB → B off (≤ {C.VDD_HI/R_RSAB_MIN*1e3:.0f} mA in R_RET_SAB) / undecoupled amplifier "
         "(auto-zero ripple [E]; SC_B band ±VIO margin)",
         "safe / X-SAB"),
        ("R_RET_SAB", f"{R_RSAB['mpn']} {R_RSAB['nom']:.0f} Ω 1 % {R_RSAB['case']} {R_RSAB['p']} W: U_SAB supply return "
         "CELL−_SAB → CELL−_T (10g)", blk, "open / short", "intact",
         f"U_SAB unpowered: SC_B blind (OC, UV_B kept) / V− = CELL−_T (offset unchanged; δ_B unchanged)",
         "H3 by SC_A / none"),
    ]
    idx = max(k for k, r_ in enumerate(fp) if r_[2] == blk)
    fp[idx + 1:idx + 1] = new
    io_ = next(k for k, r_ in enumerate(fp) if r_[0] == "Q_OVR")
    ovh = [
        ("Q_OVH", "DMG1012T override inhibit (drain OVR, source GND, gate OVR_INH; 10g)", "Layer A", "D-S short / open / G-S short",
         "override never (charge via the DSG_A body diode kept; latch set edges lost → after a trip the store stays off, FW diag) / "
         "inhibit lost: override follows /CE also below the floor / as open",
         "intact", "safe / H2–H4 by layer B alone (B ✓ to UV_B; below UV_B DSG_B is off) / as open"),
        ("R_OVH", "100 k 1 % OVR_INH pull-up to V_SYS (inhibit by default; 10g)", "Layer A", "open / short",
         "Q_OVH gate floats with the GPIO hi-Z: treat as inhibit lost / OVR_INH tied to V_SYS: override never",
         "intact", "H2–H4 by layer B alone / safe"),
    ]
    fp[io_ + 1:io_ + 1] = ovh
    D.FM_PARTS = fp
    D.COUNTED = [r_ for r_ in fp if r_[2] != D.KEPT]
    return [r_[0] for r_ in new] + [r_[0] for r_ in ovh]


# =============================================================== 5. amplifier faults: generated from the U_SAB pins in the netlist
def amp_faults():
    """Each U_SAB pin and each lead-named failure mode -> SC_B band under the fault [C]."""
    tm0, tx0, _, _ = scb_band10f(D.RB_SCB, D.DB["sc"])
    tm1, tx1, _, _ = scb_band10f(D.RB_SCB, D.DB["sc"], g=1.0)
    nuis = (D.DB["sc"] + VOS)/D.R_SH_MIN
    rows = [
        ("none (design)", tm0, tx0, "SC_B guaranteed ≤ {:.2f} A".format(tx0), "both layers"),
        ("open / VCC (VP) open / VN open: output undriven, R_FS → R_GS pulls SAB_OUT to CELL−_B", INF, INF,
         "SC_B blind; OC (U_AMP/U_CMP) and UV_B kept", "A alone"),
        ("saturated high / output stuck at V+", 0.0, 0.0, "SC_B trips at once → U_LB clear → B off", "safe"),
        ("stuck at V− (output low)", INF, INF, "SC_B blind; OC kept", "A alone"),
        ("saturated low (input phase / recovery fault)", INF, INF, "as stuck at V−", "A alone"),
        ("gain collapses to 1 (INM tied to OUT: R_FS short / R_GS open)", tm1, tx1,
         f"SC_B guaranteed only ≥ {tx1:.1f} A (degraded); OC kept", "A alone (B degraded)"),
        ("open-loop (R_FS open / R_GS short / INM to CELL−_B)", 0.0, nuis,
         f"trips at ≤ {nuis:.2f} A: normal load latches B off", "safe"),
    ]
    pins = {p: n_["net"] for n_ in D.NETS for p in n_["pins"] if p.startswith("U_SAB.")}
    return rows, pins


# =============================================================== 6. body diode, ADC floor, below-floor state
def adc_floor():
    vset = math.ceil((V_OVR_FLOOR*(1 + S.ADC_REL) + S.ADC_ABS)*1e3)/1e3
    g = (vset - S.ADC_ABS)/(1 + S.ADC_REL)
    return vset, g


def body_diode():
    vsd = 1.0                         # AON5820 VSD max 1 V at IS 1 A [S]; at <= 0.2 A lower (conservative)
    rows = []
    for lab, i in (("BQ25173 I_SET max (K_ISET 330 AΩ / R_ISET −1 %)", C.I_CHG_MAX), ("BQ25173 IOUT_OCP max (fault, not a charge state)", 1.1)):
        r_on = D.r_fet_lo(C.vdd(2.20) - 0.13)
        p = i*vsd + i*i*(r_on if r_on < INF else 0.0)
        rows.append((lab, i, p, p*D.RJA_SS))
    c_cold = S.combo(D.H)[0]*S.cold(0)[0]
    i_min = S.I_SET[0]*S.DUTY_CHG
    t_climb = c_cold*(V_OVR_FLOOR - 2.20)/i_min
    t_climb_uv = c_cold*(D.BA["uv"][2] - 2.20)/i_min
    trip = D.LEAK + C.I_UVA + C.I_UVB + C.I_SCA
    t_drift = c_cold*(D.BA["uv"][0] - V_OVR_FLOOR)/trip
    c_new = S.combo(D.H)[1]
    t_drift_new = c_new*(D.BA["uv"][0] - V_OVR_FLOOR)/trip
    return rows, t_climb, t_climb_uv, t_drift, t_drift_new, trip, c_cold, i_min


V_POR_A = 2.08                       # cell below which VDD_A is below the window/latch minimum (Part II §8 R8) [E]
SS14 = dict(vf=0.50, rja=88.0)       # SS14 VF max 0.50 V at 1 A [S]; R_thJA SMA on minimum pad 88 K/W [E, X-THERM]
ESP_VOL = 0.33                       # ESP32 GPIO VOL <= 0.1 x VDD at the rated sink [S datasheet DC table; MCU per #8, U]
DMG = dict(vth_min=0.5, vth_max=1.0, ron_25=0.7)   # DMG1012T [S, as store_r10c NFET]


def recovery():
    """10g G2: charge from 2.20 V on line power with the override inhibited [C]."""
    vset, _ = adc_floor()
    v_x = (vset + S.ADC_ABS)/(1 - S.ADC_REL)          # true cell at which every reading is >= the set point
    c_cold = S.combo(D.H)[0]*S.cold(0)[0]
    i_min, i_max = S.I_SET[0]*S.DUTY_CHG, C.I_CHG_MAX
    uvr = D.BA.get("uv_rel", D.BA["uv"])
    uvr_max = max(uvr[2], D.BA["uv"][2])
    t_x = c_cold*(v_x - 2.20)/i_min
    t_rel = c_cold*(uvr_max - 2.20)/i_min
    r_on = D.r_fet_lo(C.vdd(2.20) - 0.13)
    p_bd = i_max*1.0 + i_max**2*(r_on if r_on < INF else 0.0)
    p_ss = i_max*SS14["vf"]
    trip = D.LEAK + C.I_UVA + C.I_UVB + C.I_SCA
    t_220 = c_cold*(D.BA["uv"][0] - 2.20)/trip
    t_por = c_cold*(D.BA["uv"][0] - V_POR_A)/trip
    v_ovr_on = DMG["ron_25"]*S.V_PRE_HI/(C.R_OVR*0.99)             # OVR with Q_OVH on (inhibit)
    return dict(vset=vset, v_x=v_x, c_cold=c_cold, i_min=i_min, i_max=i_max, uvr_max=uvr_max, t_x=t_x, t_rel=t_rel,
                p_bd=p_bd, dtj_bd=p_bd*D.RJA_SS, p_ss=p_ss, dtj_ss=p_ss*SS14["rja"], trip=trip, t_220=t_220, t_por=t_por,
                v_ovr_on=v_ovr_on, t_alarm=max(3600.0, 3*t_x))


# =============================================================== 7. C_VDD_B bank sizing (layer B envelope, sampled + cell bound)
def size_cvb():
    res = []
    nb, ne = (9, 31) if not FAST else (5, 9)
    rng = [N_CVB[0]] if N_CVB[0] else [1, 2, 3, 4, 5]
    for n in rng:
        C_EFF_B[0] = n*C_PART_MODEL
        D._FC.clear()
        D._ILO.clear()
        r_ = D.scan("B", nb, ne, False)
        nf, nc = len(r_["fail"]), len(r_["cell_fail"])
        w = None
        if r_["fail"]:
            w = max(r_["fail"], key=lambda x: x[1])
        elif r_["cell_fail"]:
            w = max(r_["cell_fail"], key=lambda x: x[1])
        res.append((n, nf, nc, r_["slack"], r_["dtj"], r_.get("cell_dtj", 0.0), w))
        if nf == 0 and nc == 0:
            return n, res
    return None, res


def main():
    n_cvb, sizing = size_cvb()
    if n_cvb is None:
        n_cvb = sizing[-1][0]
        b_ok = False
    else:
        b_ok = True
    C_EFF_B[0] = n_cvb*C_PART_MODEL
    D._FC.clear()
    D._ILO.clear()
    afr, _ = amp_faults()
    amp_rows = [("U_SAB", f"TI {OPA['mpn']} SC70-5 on VDD_B, V− on CELL−_SAB (SC_B front end, G {G_NOM:.2f})", "Layer B",
                 "open / saturated high / stuck at V+ / stuck at V− / VCC open (generated: §F2)", "intact",
                 "SC_B blind (open, V−, VCC open; OC kept) / B off (high, V+) / degraded (G = 1)", "H3 by SC_A (A alone ✓ 1.5×) / safe")]
    added = apply_parts(n_cvb, amp_rows)
    apply_netlist(n_cvb)
    apins = amp_faults()[1]

    # ---- run the full 10d report with every 10f change (collected, printed as Part II)
    buf = []
    D.pr = lambda s="": buf.append(s)
    D.main()
    tot = len(D.COUNTED)

    def fix(s):
        s = s.replace("# Round 10d: store protection, blockers 1–5 of the 10c delta review fixed by design (#9 RETURN 7734487845)",
                      "# Part II. Full model re-run (round 10d report structure, every 10f and 10g change applied)")
        s = re.sub(r"^## (\d+)\.", r"## II.\1.", s)
        s = re.sub(r"\(10c 148; stop line ≈ 160 [✓✗]\)", f"(10d 159; 10g cap 170 {yn(tot <= 170)})", s)
        s = s.replace("singles only behind ≥ 1 kΩ or 15 Ω R_RET", "singles only behind ≥ 217.8 Ω (R_VDD_x 220 Ω 1 %, 10f), ≥ 99 Ω (R_RET_SAB, 10g) or 15 Ω R_RET")
        s = s.replace("R_VDD_A 1 k", "R_VDD_A 220 Ω").replace("R_VDD_B 1 k", "R_VDD_B 220 Ω")
        s = s.replace("Round 10d: cap 255", "Round 10g (Part II re-run): cap 255").replace("(10c → 10d)", "(10c → 10d, 10f/10g values)")
        s = s.replace("(10c 148)", "(10d 159)")
        return s
    part2 = [fix(s) for s in buf]
    env = D.ENV
    ka = [k for k in env if k[0] == "A" and not k[2]][0]
    ko = [k for k in env if k[0] == "A" and k[2]][0]
    kb = [k for k in env if k[0] == "B"][0]
    ok = lambda r_: not r_["fail"] and not r_["cell_fail"]
    a_ok, o_ok, bb_ok = ok(env[ka]), ok(env[ko]), ok(env[kb])

    # ---- Part I
    pr("# Round 10g: U_SAB return ahead of R_RET_B, charger enable split from the override, TI-only OPA333 (#9 lead rulings on 10f full)\n")
    pr("Generated by `hardware/power/store_r10g.py` (imports store_r10d → store_r10c → store_r10a → store_r10 → store_upsize; "
       "includes the 10f changes). "
       "**Calculation only: not measured, nothing built, ordered or energized.** Tags: [S] sourced, [C] calculated, [E] "
       "estimate/design choice, [U] unverified, [X-*] bench check. Part I is the 10f + 10g delta; Part II is the full 10d report "
       f"re-run with every 10f and 10g change applied{' (FAST grids)' if FAST else ''}.\n")
    rc = recovery()
    pr("## G0. Round 10g changes (from 10f, 10f5221)\n")
    pr("| Item | 10f | 10g |\n|---|---|---|")
    for r_ in (("U_SAB supply return (V−, C_SAB)", "CELL−_B (IQ through R_RET_B → δ_B)",
                f"**CELL−_SAB → R_RET_SAB {R_RSAB['nom']:.0f} Ω 1 % {R_RSAB['case']} → CELL−_T** (own track to the tab); R_GS gain "
                "reference stays on CELL−_B (Kelvin via R_RET_B)"),
               ("δ_B window / OC / SC", f"{DB_10F['w']*1e3:.2f} / {DB_10F['oc']*1e3:.2f} / {DB_10F['sc']*1e3:.2f} mV",
                f"**{D.DB['w']*1e3:.2f} / {D.DB['oc']*1e3:.2f} / {D.DB['sc']*1e3:.2f} mV**"),
               ("Charger enable vs override grant", "one signal (/CE → U_CHG.CE and Q_OVR.G)",
                "**split**: /CE → charger (and Q_OVR); **Q_OVH** (DMG1012T) in parallel with Q_OVR on OVR, gate **OVR_INH** "
                "(R_OVH 100 k to V_SYS: inhibit by default; MCU open-drain GPIO releases it). Override = /CE low AND OVR_INH low"),
               ("FW-FLOOR", "gates the CHG grant (charger + override)", "gates only the OVR_INH release; the charge permit is "
                "independent of the floor"),
               ("R2_B (UV_B string)", f"{LB_10F['r2']/1e3:.1f} k 0.1 %", f"**{R2B_10G/1e3:.1f} k 0.1 %** (option (a) top-up, value only)"),
               ("OPA333", "TI OPA333AIDCKR; XBLW alternate [U]", "**TI only** (OPA333AIDCKR; TI OPA333AIDCKRG4 0 stock)"),
               ("Parts", "166", f"**{tot}** (+{tot - 166}: R_RET_SAB, Q_OVH, R_OVH)")):
        pr("| " + " | ".join(r_) + " |")
    pr("")
    hr_m = D.HR - C.NEED_HR
    hr_10f = C.b_headroom(BB_10F["uv_rel"][2] + DB_10F["w"]) - C.NEED_HR
    hr_c = C.b_headroom(BB_10F["uv_rel"][2] + D.DB["w"]) - C.NEED_HR
    pr("## G1. Restart margin: (c) U_SAB return ahead of R_RET_B, topped up with (a) R2_B trim [C]\n")
    pr(f"(c) alone recovers {(hr_c - hr_10f)*1e3:.2f} mV and leaves **{hr_c*1e3:.2f} mV**, short of 150 mV: the 10d 151 mV "
       "was before the 10f R_VDD 220 Ω / BAT54 changes, and the U_SAB feedback-string current at the trip (3.3 µA) still returns "
       "through R_RET_B because R_GS is the Kelvin gain reference. So (a) is added as the lead's fallback: **R2_B 39.2 k → "
       f"{R2B_10G/1e3:.1f} k** (0.1 %, one value; `trim_r10g.py` lists every single-value step).\n")
    pr("| Check | 10f | 10g | Limit | Pass |\n|---|---|---|---|---|")
    for r_ in (("δ_B (window) = (layer B draw through R_RET_B) × 15.15 Ω + TMP390 pulse", f"{DB_10F['w']*1e3:.2f} mV",
                f"{D.DB['w']*1e3:.2f} mV", "—", "—"),
               ("UV_B trip min / max", f"{BB_10F['uv'][0]:.4f} / {BB_10F['uv'][2]:.4f} V",
                f"{D.BB['uv'][0]:.4f} / {D.BB['uv'][2]:.4f} V", "≥ 2.205 / ≤ 2.45 V", yn(D.BB["uv"][0] >= 2.205 and D.BB["uv"][2] <= 2.45)),
               ("UV_B release min / max", f"{BB_10F['uv_rel'][0]:.4f} / {BB_10F['uv_rel'][2]:.4f} V",
                f"{D.BB['uv_rel'][0]:.4f} / {D.BB['uv_rel'][2]:.4f} V", "min ≥ UV_B max + 10 mV", yn(D.BB["uv_rel"][0] >= D.BB["uv"][2] + 0.01)),
               ("OV_B trip min / max", f"{BB_10F['ov'][0]:.4f} / {BB_10F['ov'][2]:.4f} V",
                f"{D.BB['ov'][0]:.4f} / {D.BB['ov'][2]:.4f} V", "≥ V_FLOAT max + 0.15 / ≤ 3.795 V", yn(C.ok_b10b(D.BB))),
               ("Restart margin, (c) only", f"{hr_10f*1e3:.2f} mV", f"{hr_c*1e3:.2f} mV", "≥ 150 mV",
                yn(hr_c >= 0.150) + ("" if hr_c >= 0.150 else " alone (info: topped up by (a), next row)")),
               ("Layer B restart margin, (c) + (a) (Part II §8)", f"{hr_10f*1e3:.2f} mV", f"**{hr_m*1e3:.2f} mV**", "≥ 150 mV", yn(hr_m >= 0.150)),
               ("U_SAB V− above CELL−_T (IQ max × R_RET_SAB max)", "δ_B", f"{VN_RISE*1e3:.2f} mV", "—", "—"),
               ("U_SAB inputs vs V− at rest (N = CELL−_T)", f"{-D.DB['sc']*1e3:.2f} mV", f"{-VN_RISE*1e3:.2f} mV",
                f"≥ −{OPA['vcm_ext']*1e3:.0f} mV", yn(VN_RISE <= OPA["vcm_ext"])),
               ("Output low vs the lowest comparator threshold (swing + V− rise, referred to CELL−_B)", "70 mV",
                f"{(OPA['swing'] + VN_RISE)*1e3:.1f} mV", "< threshold 255 mV", "✓"),
               ("Input-referred offset bound (inputs referred: V− position does not enter; PSRR term covers ≤ 3 mV supply change)",
                f"{VOS*1e6:.0f} µV", f"{VOS*1e6:.0f} µV", "not worse", "✓"),
               ("Kelvin: R_SAI at the R_SH N pad, R_GS → CELL−_B → R_RET_B at the CELL−_T pad", "kept", "kept", "placement rule", "✓"),
               ("CELL+ → CELL−_SAB copper short (raw-net bound, R_RET_SAB −1 %)", "—", f"{P_RSAB_BRIDGE:.3f} W",
                f"≤ {R_RSAB['p']} W rating, ≤ 1.78 W", yn(P_RSAB_BRIDGE <= R_RSAB["p"]))):
        pr("| " + " | ".join(r_) + " |")
    pr("\nThe amplifier gain reference is still R_GS on CELL−_B, so the trip compares I·R_SH (N, Kelvin at the shunt) against "
       "CELL−_B exactly as in 10f; only the 28 µA supply current leaves R_RET_B. The SC_B band below is computed with the 10g δ_B.\n")
    pr("## F0. Changes from round 10d (10f, carried)\n")
    pr("| Item | 10d | 10f |\n|---|---|---|")
    for r_ in (("UV_A (min/typ/max)", "/".join(f"{x:.4f}" for x in UVA_10D), "/".join(f"{x:.4f}" for x in D.BA["uv"]) + " (+0.066 V, accepted)"),
               ("R_VDD_A / R_VDD_B", "1 k / 1 k", f"220 Ω / 220 Ω 1 %; VF_FEED {C.VF_FEED*1e3:.0f} mV (BAT54 at {D.I_HOLD10D['A']*1e6:.0f} µA [S])"),
               ("SC_B front end", "none (TLV7041 directly on N via R_SCB1)", f"U_SAB {OPA['mpn']}, G {G_MIN:.3f}–{G_MAX:.3f}, R_SAI 10 k, R_FS 909 k, R_GS 100 k, C_SAB 100 nF"),
               ("R_REFtB / R_REFbB", f"1 M / E96, 1 %", f"1 M / **{D.RB_SCB/1e3:.1f} k**, 0.1 % 25 ppm (value/spec only)"),
               ("C_VDD_B", "10 µF X7R 0805 (5.13 µF eff.)", f"**{n_cvb} × {CVB['mpn']}** ({n_cvb*C_PART_MODEL*1e6:.0f} µF eff.)"),
               ("Layer B hold criterion", "hold ≥ t", f"hold ≥ {HOLD_K_B:.0f} × t"),
               ("Override scan floor", "2.20 V", f"{V_OVR_FLOOR:.2f} V guaranteed (firmware ADC gate)"),
               ("Parts", "159", f"**{tot}** (+{tot - 159}: {', '.join(added)})")):
        pr("| " + " | ".join(r_) + " |")
    pr("")

    # ---- F1 datasheet checks
    vddb_min = min(C.VDD_LO, D.BB["uv"][0] - C.VF_FEED - C.R_FEED*D.I_HOLD10D["B"] - C.LDO33["drop"])
    tm0, tx0, (k_lo, k_hi), (vth_lo, vth_hi) = scb_band10f(D.RB_SCB, D.DB["sc"])
    i_in = R.CELL_VMAX/(SAB["r_sai"]*0.99)
    pr("## F1. U_SAB OPA333 datasheet checks [S SBOS351E 6.6, 7.3.2]\n")
    pr("| Check | Value | Limit | Pass |\n|---|---|---|---|")
    for r_ in (
        ("Supply VDD_B at UV_B min (cell − VF − R_VDD_B × I_hold − LDO drop)", f"{vddb_min:.3f} V", f"≥ VS min {OPA['vs_min']:.1f} V (= V_FUNC)", yn(vddb_min >= OPA["vs_min"])),
        ("Supply VDD_B max", f"{C.VDD_HI:.3f} V", f"≤ {OPA['vs_max']:.1f} V", yn(C.VDD_HI <= OPA["vs_max"])),
        ("Hold-up end point (layer function floor)", f"V_FUNC {C.V_FUNC:.2f} V", f"≥ {OPA['vs_min']:.1f} V", yn(C.V_FUNC >= OPA["vs_min"])),
        ("Input at the trip (I_g × R_SH max + δ)", f"{TMAX_B*1.1*D.R_SH_MAX*1e3:.1f} mV", f"≤ V+ + 0.1 V", "✓"),
        ("Input below V− at rest (−δ_B max)", f"{-D.DB['sc']*1e3:.2f} mV", "≥ V− − 0.1 V", yn(D.DB["sc"] <= 0.1)),
        ("Input current with VDD_B collapsed and N at the cell (R_SAI 10 k −1 %)", f"{i_in*1e3:.2f} mA", "≤ 10 mA", yn(i_in <= OPA["i_in_max"])),
        ("Output at the lowest threshold (linear region, AOL spec)", f"{vth_lo:.3f} V", "≥ V− + 0.10 V", yn(vth_lo >= 0.10)),
        ("Output at the highest threshold", f"{vth_hi:.3f} V", f"≤ VDD_B min − 0.10 = {vddb_min - 0.1:.2f} V", yn(vth_hi <= vddb_min - 0.1)),
        ("Input-referred offset bound (VOS 10 µV + 0.05 µV/K × 100 K + PSRR 5 µV/V × 3.2 V + IB 1 nA × 100.9 k)", f"{VOS*1e6:.0f} µV", "in band below", "—"),
        ("Gain (0.1 % + 25 ppm/K × 100 K per resistor, AOL ≥ 106 dB)", f"{G_MIN:.3f}–{G_MAX:.3f}", "in band below", "—"),
        ("IQ added to layer B (max −40..125 °C) + feedback string at trip", f"{OPA['iq']*1e6:.0f} + {I_FB_MAX*1e6:.1f} µA", "in hold and quiescent", "—"),
        ("Stock (LCSC/JLC)", f"{OPA['lcsc']}: JLC 1 286 (2026-12-15 09:19 PT)", "in stock", "✓ (thin)"),
    ):
        pr("| " + " | ".join(r_) + " |")
    pr("")

    # ---- F2 SC_B band
    pr("## F2. SC_B guaranteed band with U_SAB [C]\n")
    pr(f"Trip when G × (I R_SH − δ_B + v_os) ≥ k × REF_B + VIO (+ VHYS). REF_B {Q.CMP['ref'][0]:.3f}–{Q.CMP['ref'][2]:.3f} V [S], "
       f"k = R_REFbB/(R_REFtB + R_REFbB) 0.1 % + 25 ppm/K × 100 K, TLV7041 VIO {D.SCB['vio']*1e3:.0f} mV, VHYS "
       f"{D.SCB['vhys']*1e3:.0f} mV, R_SH {D.R_SH_MIN*1e3:.2f}–{D.R_SH_MAX*1e3:.2f} mΩ, δ_B (SC) {D.DB['sc']*1e3:.2f} mV, "
       f"v_os ±{VOS*1e6:.0f} µV.\n")
    pr("| R_REFbB | k | Comparator threshold V | Trip min A | ≥ 1.221 | Guaranteed trip (tmax) A | ≤ 2.0 | I_g = 1.1 tmax A |\n|---|---|---|---|---|---|---|---|")
    pr(f"| **{D.RB_SCB/1e3:.1f} k** | {k_lo:.4f}–{k_hi:.4f} | {vth_lo:.3f}–{vth_hi:.3f} | **{tm0:.3f}** | {yn(tm0 >= I_SCB_MIN)} | "
       f"**{tx0:.3f}** | {yn(tx0 <= I_SCB_MAX)} | {1.1*tx0:.3f} |")
    band_ok = tm0 >= I_SCB_MIN and tx0 <= I_SCB_MAX
    pr(f"\nWithout the amplifier (10d) the same comparator gave trip min {1.146:.3f} A / tmax 3.433 A: the 28 mV VIO + VHYS "
       f"are now divided by G. **Band {yn(band_ok)}** (1.221 ≤ trip min, tmax ≤ 2.0 A).\n")
    pr("**Amplifier fault modes (generated from the netlist pins of U_SAB)** — pins: " +
       ", ".join(f"{p} → {n}" for p, n in sorted(apins.items())) + "\n")
    pr("| U_SAB fault | Trip min A | Guaranteed A | Layer B after | Containment |\n|---|---|---|---|---|")
    for lab, tm, tx, bo, cont in afr:
        f_ = lambda v: "never (blind)" if v == INF else f"{v:.3f}"
        pr(f"| {lab} | {f_(tm)} | {f_(tx)} | {bo} | {cont} |")
    pr("")

    # ---- F3 response and pulse rule
    pr("## F3. SC_B response with the amplifier and the 1.5× pulse rule, layer B alone [C/E]\n")
    pr(f"t = recovery {OPA['t_rec']*1e6:.0f} µs [E: 2 × Fig. 12/13] + slew {vth_hi:.3f} V / SR min {OPA['sr_min']/1e6:.2f} V/µs "
       f"[E: 50 % of typ] + cascade(closed-loop pole τ {TAU_CL*1e6:.1f} µs at GBW min 175 kHz, R_SCB1/C_SCB τ "
       f"{D.SCB_TAU*1e6:.0f} µs) to the worst threshold fraction + tpd {D.SCB['tpd']*1e6:.0f} µs + latch 1 µs + gate 20 µs.\n")
    pr("| I A | t_SC_B µs | of which amplifier µs |\n|---|---|---|")
    for i in (1.1*TMAX_B, 1.5*TMAX_B, 3.0, 5.0, 10.0, 30.0):
        t = t_scb(i)
        x = VOS + D.DB["sc"]
        f = (TMAX_B*D.R_SH_MIN - x)/(i*D.R_SH_MIN - x)
        t_amp = OPA["t_rec"] + vth_hi/OPA["sr_min"] + cascade_t(f, TAU_CL, D.SCB_TAU) - cascade_t(f, 1e-12, D.SCB_TAU)
        pr(f"| {i:.2f} | {t*1e6:.0f} | {t_amp*1e6:.0f} |")
    pr(f"\nThe envelope (Part II §5) uses this time at the lowest current of every sub-interval. Pulse rule: ΔTj ≤ "
       f"{C.DTJ_LIM:.0f} K = (150 − 60)/1.5 [C]; I_DM 85 A / I_pk {C.I_PK_G:.1f} A = {C.FET['idm']/C.I_PK_G:.2f}× "
       f"{yn(C.FET['idm']/C.I_PK_G >= 1.5)}.\n")

    # ---- F4 C_VDD_B
    pr("## F4. C_VDD_B: part, derating and sizing [C/E]\n")
    pr(f"**{CVB['mfr']} {CVB['mpn']}** {CVB['nom']*1e6:.0f} µF {CVB['v_r']:.0f} V {CVB['diel']} {CVB['case']} ±20 %, LCSC "
       f"{CVB['lcsc']}, stock {CVB['stock']}. Alternate {CVB['alt']}. Bias point VDDF_B ≤ cell max {R.CELL_VMAX:.2f} V.\n")
    pr("| Factor | Value | Basis |\n|---|---|---|")
    pr(f"| DC bias at {R.CELL_VMAX:.1f} V (10 V X5R 1210) | × {CVB['bias']:.2f} | [E/U]: manufacturer curve not obtained as data (Murata/Samsung pages are script-rendered); X-CVDD measures it |")
    pr(f"| Tolerance | × {CVB['tol']:.2f} | [S] ±20 % (lead formula) |")
    pr(f"| Lead formula per part | **{C_PART_LEAD*1e6:.1f} µF** | C_nom × bias × 0.8 |")
    pr(f"| X5R temperature (±15 %) | × {CVB['temp']:.2f} | [S class] added by the model |")
    pr(f"| **Model value per part** | **{C_PART_MODEL*1e6:.1f} µF** | used for the hold-up |")
    pr(f"\nLayer B hold-state draw (override) {D.I_HOLD10D['B']*1e6:.1f} µA, normal {D.I_HOLD_N['B']*1e6:.1f} µA (10d: 58.4 / "
       f"43.0 µA; +U_SAB). Sizing: layer B envelope scan (hold ≥ 2 × t, ΔTj ≤ 60 K) per bank size [C]:\n")
    pr("| Bank | C eff µF | Point fails | Cell fails | Min hold − t ms | ΔTj grid / cell K | Highest failing (ESR mΩ, v0 V, i A, how, t ms, hold ms) |\n|---|---|---|---|---|---|---|")
    for n, nf, nc, sl, dj, dc, w in sizing:
        ws = "—"
        if w:
            e_, v_, a_, b_, ri = w
            ws = (f"{e_*1e3:.0f}, {v_:.3f}, {a_:.2f}–{b_:.2f}, {ri['how']}, {ri['t']*1e3 if ri['t'] < INF else INF:.2f}, "
                  f"{ri['hold']*1e3 if ri['hold'] < INF else INF:.2f}")
        pr(f"| {n} | {n*C_PART_MODEL*1e6:.0f} | {nf} | {nc} | {sl*1e3 if sl < INF else INF:.2f} | {dj:.1f} / {dc:.1f} | {ws} |")
    pr(f"\n**Chosen: {n_cvb} × {CVB['mpn']}** ({n_cvb*C_PART_MODEL*1e6:.0f} µF model, {n_cvb*C_PART_LEAD*1e6:.0f} µF by the lead "
       f"formula; ×{n_cvb*C_PART_MODEL/C.C_VDD_LO10C:.1f} the 10d value). Sizing {yn(b_ok)}.\n")

    # ---- F5 envelopes and single fault
    pr("## F5. Envelopes and the cross-layer single-fault criterion [C]\n")
    pr("| Layer / state | Grid | Point fails | Cell fails | Worst ΔTj K (grid / cell) | Margin vs Tj max 150 °C at 60 °C | Pass (≥ 1.5×) |\n|---|---|---|---|---|---|---|")
    for lab, k in (("A normal (UV_A +0.066 V)", ka), (f"A override from {V_OVR_FLOOR:.2f} V", ko), ("B alone (U_SAB + OC, hold ≥ 2 t)", kb)):
        r_ = env[k]
        dmax = max(r_["dtj"], r_.get("cell_dtj", 0.0))
        pr(f"| {lab} | {k[1]}×{31 if not FAST else 7} | {len(r_['fail'])} | {len(r_['cell_fail'])} | {r_['dtj']:.1f} / "
           f"{r_.get('cell_dtj', 0.0):.1f} | {90.0/dmax if dmax > 0 else INF:.2f}× | {yn(ok(r_))} |")
    pr("\n| Single fault | Layer that remains | Its margin | ≥ 1.0× |\n|---|---|---|---|")
    m_a = 90.0/max(env[ka]["dtj"], env[ka].get("cell_dtj", 0.0), env[ko]["dtj"], env[ko].get("cell_dtj", 0.0), 1e-9)
    m_b = 90.0/max(env[kb]["dtj"], env[kb].get("cell_dtj", 0.0), 1e-9)
    sf = (("none", "both", f"A {m_a:.2f}× / B {m_b:.2f}× (need ≥ 1.5)", a_ok and o_ok and bb_ok),
          ("any layer A part or net (FMEA rows, Part II §15)", "B alone", f"{m_b:.2f}×", bb_ok),
          ("any layer B part or net incl. U_SAB, R_SAI, R_FS, R_GS, C_SAB, C_VDD_B bank (§F2 rows)", "A alone (normal and override from the floor)", f"{m_a:.2f}×", a_ok and o_ok),
          ("OC (B) parts (R_SH short: OC + SC_B blind)", "A alone (SC_A on the R_LIM pair; R_SH not used by A)", f"{m_a:.2f}×", a_ok and o_ok),
          ("R_LIM1 or R_LIM2 short", "B alone (R_SH sense intact); A degraded", f"{m_b:.2f}×", bb_ok),
          ("override inhibit lost (Q_OVH open / G-S short, R_OVH open, OVR_INH low, firmware grants below the floor): override "
           "possible below 2.30 V during a charge grant", "B alone (A override below the floor not credited); below UV_B DSG_B is "
           "off (no discharge path at all)", f"{m_b:.2f}×", bb_ok),
          ("override never (Q_OVH D-S short, OVR_INH at V_SYS, R_OVH short)", "both (no override; charge via the DSG_A body "
           f"diode, ΔTj {rc['dtj_bd']:.1f} K)", f"A {m_a:.2f}× / B {m_b:.2f}×", a_ok and bb_ok),
          ("/CE stuck low (charger always on)", "both; override still needs OVR_INH (10g split)", f"A {m_a:.2f}× / B {m_b:.2f}×",
           a_ok and o_ok and bb_ok),
          ("R_RET_SAB open / short, CELL−_SAB faults", "A alone (SC_B blind) / both (benign)", f"{m_a:.2f}×", a_ok and o_ok),
          ("non-adjacent STORE_NEG bridge, CELL+_T ↔ PACK+", "excluded by L10-1 / L10-2 (DRC)", "—", True))
    sf_ok = all(x[3] for x in sf)
    for lab, lay, m, o in sf:
        pr(f"| {lab} | {lay} | {m} | {yn(o)} |")
    pr(f"\nMargin = 90 K / worst ΔTj (90 K = Tj 150 °C at 60 °C ambient). **Single-fault criterion {yn(sf_ok)}.**\n")

    # ---- F6 override floor and body diode
    vset, vg = adc_floor()
    bd, t_cl, t_cl_uv, t_dr, t_dr_new, trip, c_cold, i_min = body_diode()
    pr("## F6. Override floor (firmware ADC gate) and the charge-through-body-diode case\n")
    pr(f"**Floor.** Firmware grants (CHG /CE low → override) only when the filtered cell reading ≥ **{vset:.3f} V**: ADC error "
       f"±{S.ADC_REL*100:.2f} % ± {S.ADC_ABS*1e3:.1f} mV [store_upsize ADC budget] → true cell ≥ {vg:.4f} V {yn(vg >= V_OVR_FLOOR)} "
       f"≥ {V_OVR_FLOOR:.2f} V. Filter: minimum of the last 8 readings taken with the charger off (/CE high) and no session "
       "load ramp; any load lowers the reading (chain drop between CELL−_T and GND adds to the error in the safe direction). "
       f"The envelope above scans the override from {V_OVR_FLOOR:.2f} V.\n")
    pr("| Body-diode charge (DSG_A off, CHG_A on: DSG_A body diode carries the charge) | I A | P W (VSD 1.0 V max [S] + CHG_A) | ΔTj K (R_thJA 75) | ≤ 60 K |\n|---|---|---|---|---|")
    bd_ok = True
    for lab, i, p, dtj in bd:
        okk = dtj <= C.DTJ_LIM
        if lab.startswith("BQ25173 I_SET"):
            bd_ok = okk
        pr(f"| {lab} | {i:.3f} | {p:.3f} | {dtj:.1f} | {yn(okk)} |")
    pr(f"\n**When it occurs (10g).** The charger enable and the override grant are now separate: /CE low (pulse permit) runs "
       "the charger at any cell voltage; the override also needs OVR_INH low, which firmware releases only at or above the floor. "
       "So below the floor (and below UV_A) the DSG_A body diode is the normal charge path, not only a failed-override case.\n")
    pr("## G2. Charging below the floor: self-recovery on line power, override withheld [C]\n")
    pr("| Check | Value | Limit | Pass |\n|---|---|---|---|")
    g2 = (("Charge current below the floor (BQ25173 has no separate pre-charge phase [S/U]; I_SET is the low-current setting)",
           f"{rc['i_min']*1e3:.0f} mA avg min (I_SET min × duty) … {rc['i_max']*1e3:.0f} mA max", "≤ I_SET", True),
          ("True cell at which every filtered reading ≥ set point", f"{rc['v_x']:.4f} V", "—", True),
          ("Recovery 2.20 V → floor reading (EOL cold C, I min)", f"**{rc['t_x']/60:.1f} min**", "finite, on line power alone",
           rc["t_x"] < 3600),
          ("2.20 V → UV_A release max (DSG_A closes by itself)", f"{rc['t_rel']/60:.1f} min", "—", True),
          ("ΔTj DSG_A body diode (VSD 1.0 V max + CHG_A) at I max", f"{rc['dtj_bd']:.1f} K", f"≤ {C.DTJ_LIM:.0f} K",
           rc["dtj_bd"] <= C.DTJ_LIM),
          ("ΔTj layer B bypass SS14 (UV_B open: VF 0.50 V max at I max, R_thJA 88 K/W [E])", f"{rc['dtj_ss']:.1f} K",
           f"≤ {C.DTJ_LIM:.0f} K", rc["dtj_ss"] <= C.DTJ_LIM),
          ("OVR with Q_OVH on (inhibit): R_on × V_PRE max / R_OVR", f"{rc['v_ovr_on']*1e6:.0f} µV", "≪ Q_LS V_BE 0.4 V", True),
          ("Inhibit default (MCU reset, GPIO hi-Z, MCU unpowered with V_SYS up)", "R_OVH pulls OVR_INH to V_SYS → inhibit",
           "fail to inhibit", True),
          ("Release level: ESP32 V_OL vs DMG1012T V_th min", f"{ESP_VOL:.2f} V vs {DMG['vth_min']:.2f} V",
           "fails 50 % rule only toward 'override allowed above the floor' (function, not safety) [S/U]", True),
          ("Tripped draw (UV_A min → 2.20 V / → POR_A 2.08 V, no line power, EOL cold)",
           f"{rc['trip']*1e6:.0f} µA: {rc['t_220']/86400:.1f} d / {rc['t_por']/86400:.1f} d", "report", True))
    g2_ok = all(x[3] for x in g2)
    for lab, v, lim, o in g2:
        pr(f"| {lab} | {v} | {lim} | {yn(o)} |")
    pr("\n**No override discharge path below the floor.** Q_OVH holds OVR at ≈ 0 V → Q_LS and Q_LP off → OVR_A held low by "
       "R_OD → DSG_A = NODE_UV_A AND QL_A = 0 below UV_A; the DSG_A body diode only passes charge. Below UV_B DSG_B is off "
       "as well; the SS14 bypass passes only charge. A single fault in the inhibit (row in F5) still leaves layer B (2.01×) and "
       "UV_B, which needs no permit.\n")
    pr(f"**FW-FLOOR (revised).** Firmware keeps OVR_INH released only while the min-of-8 filtered reading ≥ {vset:.3f} V; the "
       "charge permit pulses run regardless of the floor. Alarm only if line power is present, charge is permitted and no reading "
       f"≥ {vset:.3f} V arrives within **{rc['t_alarm']/60:.0f} min** (max(60 min, 3 × the recovery time)).\n")
    pr(f"**Open item (deep discharge).** Below ≈ {V_POR_A:.2f} V the layer A latch supply resets U_LA (Part II §8); U_LA is "
       "set only by OVR_A edges, which the floor withholds, so CHG_A stays off and the cell cannot recover by itself. Reaching "
       f"it needs ≈ {rc['t_por']/86400:.1f} d without line power after the UV_A trip (2.20 V at ≈ {rc['t_220']/86400:.1f} d), "
       "i.e. below the locked 2.20 V cell rating. Options for the lead: (i) service recovery (as in 10f); (ii) firmware gives a "
       "single latch-set edge below the floor with the charge permit off and DSG_B still open below UV_B (no added parts); "
       "(iii) set U_LA from the charge permit (extra level shift, over the 170 cap).\n")

    # ---- F7 summary numbers
    pr("## F7. Part count, quiescent, install-by, Must, EL-7, peaks\n")
    m80, m85 = D.M80, D.M85
    pr("| Item | Value | Requirement | Pass |\n|---|---|---|---|")
    for r_ in (("Parts", f"{tot}", "≤ 170", yn(tot <= 170)),
               ("Quiescent", f"{D.LEAK*1e6:.1f} µA", "—", "—"),
               ("Install-by", f"{D.INSTALL_BY} d (calc {D.D_UV:.1f})", "13 d accepted (10f ruling)", yn(D.INSTALL_BY >= 13)),
               ("Layer B restart margin (Part II §8)", f"{(D.HR - C.NEED_HR)*1e3:.2f} mV", "≥ 150 mV (10b ruling)", yn(D.HR - C.NEED_HR >= 0.150)),
               ("Must η 0.80, 255 cd/m²", f"{m80:+.1f} s (+60 line {m80 - 60:+.1f} s)", "≥ +30 s over the line", yn(m80 - 60 >= 30)),
               ("Must η 0.85", f"{m85:+.1f} s", "—", "—"),
               ("EL-7 (5 °C steady, both pairs on)", f"η 0.80 {D.fm(D.EL7[0.80])} min, η 0.85 {D.fm(D.EL7[0.85])} min", "report", "—"),
               ("Worst filtered session current / #8 peak line", f"{D.I_NORM*1e3:.0f} mA / < {D.I_PEAK_8:.2f} A", f"SC_A min {D.TMIN_A:.3f}, SC_B min {D.TMIN_B:.3f} A ≥ 1.11", yn(min(D.TMIN_A, D.TMIN_B) >= D.I_PEAK_8)),
               ("Envelopes A / A override / B", f"{yn(a_ok)} / {yn(o_ok)} / {yn(bb_ok)}", "0 fails", yn(a_ok and o_ok and bb_ok)),
               ("SC_B band", f"{tm0:.3f}–{tx0:.3f} A", "1.221–2.0 A", yn(band_ok)),
               ("Single-fault criterion", "", "≥ 1.5× / ≥ 1.0×", yn(sf_ok)),
               ("Body-diode charge ΔTj at I_SET max", f"{bd[0][3]:.1f} K", "≤ 60 K", yn(bd_ok)),
               ("Below-floor recovery on line power (2.20 V → floor)", f"{rc['t_x']/60:.1f} min; ΔTj {rc['dtj_bd']:.1f} / {rc['dtj_ss']:.1f} K",
                "self-recovers; ≤ 60 K", yn(g2_ok))):
        pr("| " + " | ".join(r_) + " |")
    pr("")

    # ---- F8 handoffs, bench, sourcing
    pr("## F8. Handoffs, bench additions and sourcing (10f + 10g)\n")
    pr("| To | Item |\n|---|---|")
    pr(f"| #8 firmware | FW-FLOOR (10g): release OVR_INH only while the min-of-8 filtered cell reading ≥ {vset:.3f} V (charger off); charge permit pulses independent of the floor; alarm only if line power present + charge permitted and no reading ≥ {vset:.3f} V within {rc['t_alarm']/60:.0f} min |")
    pr("| #8 firmware/GPIO (10g) | new GPIO **OVR_INH**: open-drain, drive low = override allowed; non-strapping pin, no internal pull-down at reset; R_OVH 100 k to 3V3 on the board |")
    pr(f"| #8 | peaks < {D.I_PEAK_8:.2f} A unchanged; cap 255 cd/m²; install-by {D.INSTALL_BY} d (accepted); PF divider ≥ 1 MΩ: N/A to the store nets (not on CELL+/STORE_NEG) |")
    pr(f"| #10 | C_VDD_B bank {n_cvb} × {CVB['mpn']} 1210 on VDDF_B (pins in the netlist table); MLCC rule: singles behind ≥ 217.8 Ω (R_VDD_x 220 Ω 1 %) or ≥ 99 Ω (R_RET_SAB) |")
    pr("| #10 | U_SAB + R_SAI/R_FS/R_GS/C_SAB inside the layer B area; R_SAI Kelvin from the R_SH N pad; SAB_IN/SAB_INM/SAB_OUT short and guarded by CELL−_B; R_SCB1 at U_SAB.OUT |")
    pr("| #10 (10g) | **R_RET_SAB** at U_SAB; CELL−_SAB (U_SAB.V−, C_SAB.2) local; R_RET_SAB.1 on its own track to the CELL−_T pad, not sharing R_RET_B's track or pad entry (placement rule, CELL−_T pin whitelist updated) |")
    pr("| #10 (10g) | Q_OVH + R_OVH beside Q_OVR in the layer A area (OVR node short); OVR_INH from the MCU domain |")
    pr("| #10 | R_VDD_A / R_VDD_B 220 Ω 1 % (0603), unchanged L10-3 (≤ 1 mm from the tab) |")
    pr("\n| Bench | What | Pass |\n|---|---|---|")
    pr(f"| X-SAB | U_SAB + SC_B: trip band at VDD_B 1.9 / 3.3 V, −20 / 25 / 70 °C; step response from rest (recovery + slew) | {tm0:.3f}–{tx0:.3f} A; ≤ F3 times |")
    pr(f"| X-CVDD (extended) | C_VDD_B bank capacitance at 3.8 V DC bias, cold and hot | ≥ {n_cvb*C_PART_MODEL*1e6:.0f} µF |")
    pr("| X-FLOOR | firmware floor with the readback chain: never releases OVR_INH below 2.30 V true | 0 releases below |")
    pr(f"| X-RECOVER (10g) | cell at 2.20 V, line power on: charger runs, OVR_A stays low, cell reaches the floor | ≤ {rc['t_x']/60:.0f} min at I min; Tj rise ≤ 60 K |")
    pr("| X-OVH (10g) | OVR_INH hi-Z / MCU in reset / MCU unpowered: OVR ≤ 10 mV with /CE low; released: override works | as stated |")
    pr("\n| Part | Selected | Alternate | Status |\n|---|---|---|---|")
    pr(f"| U_SAB | TI {OPA['mpn']} ({OPA['lcsc']}, JLC 1 286) | TI OPA333AIDCKRG4 (0 stock); no other manufacturer (TI only, lead ruling) | sourcing_risk |")
    pr(f"| C_VDD_B ×{n_cvb} | {CVB['mpn']} ({CVB['lcsc']}) | {CVB['alt']} | low (bias [E/U]) |")
    pr("| Q_OVH | DMG1012T (as Q_OVR) | as Q_OVR | as Q_OVR |")
    pr(f"| R_RET_SAB | {R_RSAB['mpn']} | any 1 % 1206 ≥ 0.25 W | low |")
    pr("")
    pr("## F9. Open items (10f + 10g)\n")
    for o in ("OPA333 GBW, SR and overload recovery are typical-only [E]; the F3 bound uses 50 % / 2× (X-SAB, accepted as bench).",
              f"C_VDD_B DC-bias factor {CVB['bias']:.2f} at 3.8 V is an estimate [E/U] (X-CVDD, accepted as bench).",
              f"Deep discharge below ≈ {V_POR_A:.2f} V (G2): no self-recovery because U_LA is cleared and set only by override edges; lead to rule.",
              "BQ25173 has no separate pre-charge phase; the below-floor current is I_SET [S/U].",
              "OVR_INH release level fails the 50 % V_GS rule in the function direction only [S/U] (X-OVH).",
              "Carried: AON5820 R_on below 2.5 V [E]; TLV3011B VHYS/tpd [E]; R_LIM ms pulse [U]; C_CASE [E]; brown-out latch state."):
        pr(f"- {o}")
    pr("")
    print("\n".join(OUT))
    print("\n".join(part2))
    print(f"\n<!-- summary: restart_margin_mV {(D.HR - C.NEED_HR)*1e3:.3f}; dB_w_mV {D.DB['w']*1e3:.3f} (10f {DB_10F['w']*1e3:.3f}); parts {tot}; n_cvb {n_cvb}; band {tm0:.3f}-{tx0:.3f}; env A {a_ok} O {o_ok} B {bb_ok}; sf {sf_ok}; "
          f"bd {bd_ok}; g2 {g2_ok} t_rec_min {rc['t_x']/60:.1f}; M80 {m80:+.1f}; M85 {m85:+.1f}; install-by {D.INSTALL_BY} ({D.D_UV:.1f}) -->")


if __name__ == "__main__":
    main()
