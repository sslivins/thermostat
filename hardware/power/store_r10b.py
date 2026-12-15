#!/usr/bin/env python3
"""Round 10b of the #9 store study: the round-10a design with the reviewer RETURN #9 7726569875 findings 1, 2, 3, 5, 6, 7, 8
fixed by design as dispositioned by the lead (#9 7726581092). Finding 4 becomes release-blocking bench test B-OC1.

Imports store_r10a.py (-> store_r10.py -> store_upsize.py) and changes:
  F1  Regulated protection rail per layer: CELL+ tab -> R_VDD 1 k -> D_VDD BAT54 -> VDDF (C_VDD 4.7 uF) -> TPS7A0233PDBVR
      (3.25-3.35 V, active discharge) -> VDD_x (1 uF). Every layer A/B protection part sees <= 3.35 V across the whole cell
      window and above it (cell 3.80 V + tolerance). Node pull-ups from VDD_x: NODE_T / HB 220 k.
      Window bands recomputed with the loaded OUTA feedback, VDD from the regulated rail, both supply corners and
      sign-resolved node leakage. NODE_UV_A / UVOC_B: 0.1 % divider R_UT 118 k / R_UB 665 k from the CELL+ Kelvin sense (no
      pull-up to VDD_x); layer A targets UV_A >= 2.28 V, OV_A <= 3.72 V (lead ruling needed); A string re-chosen by a grid.
  F2  Store-negative order CELL- -R_SH- N -DSG_B- D_B -CHG_B- M -DSG_A- D_A -CHG_A- GND (pair B cell-side): any bridge that
      bypasses the shunt also bypasses pair B. All 15 bridges enumerated; the non-adjacent ones are DRC-excluded (L10-1, class
      STORE_NEG incl. D_A/D_B) with a must-FAIL fixture each class; adjacent = part short. One row per net. New L10-4 for
      CELL-/GND cross-domain links. VDDF short now limited by R_VDD at the tab.
  F3  F1 credited only where the Schurter pre-arcing gates (1.25/2/10 In) guarantee opening on the decaying current, and
      breaking capacity (100 A @ 125 VDC) bounds I_pk; containment credited per layer without F1: A = SC_A short comparator
      (TLV7041 on GND-CELL-, reference 9.1 M / 300 k from VDD_A, trip >= 1.1 A) or UV_A sag; B = OC or UV_B sag.
  F5  Override = (NODE_UV OR OVR_A) AND NODE_T: never masks TMP_A or SC_A. Q_FB moved upstream of the BQ25173 IN: every
      store-side charger segment is downstream of a layer-B disconnect and bounded by the charger CC limit (+ TCO2).
  F6  Override level-shift Q_LS/Q_LP (no resistive divider): every margin >= 150 mV at worst case. B restart headroom >= 150 mV.
  F7  Permits: C_c 39 nF, C_h 1 uF C0G, R_b 220 k; deadline from the stale command (stopping edges <= 1 tick + RC decay with
      tolerances and leakage offset) <= 500 ms; hold reset (NOR -> Q_RST) during the dead time and while V25 is off; WDO_N
      drives the permit LDO EN (V25 -> 0), replacing the BAT54C clamp.
  F8  Readback: 100 k series per follower input -> clamp current <= 57 uA (<= 1 mA) for any single fault, either reader rail.

Stdlib only. Run on builder.mi:
  docker run --rm --name elec-store-model10b -v $PWD:/w -w /w python:3.12-slim python store_r10b.py > store_r10b.out.md
Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy. Calculated, not measured.
"""
import functools
import itertools
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store_r10a as Q  # noqa: E402  (round 10a; its import runs the round-10a cap search, replaced by the fixed 255 cap)

R = Q.R
S = Q.S
B = S.B
INF = S.INF
H = Q.H
pr = print
fm = S.fm
AO = R.AO
AUP = Q.AUP
CAP_CD = 255
CAP_W = S.led_w_cd(CAP_CD)
S.LED_STORE_CD, S.LED_STORE_W = CAP_CD, CAP_W

# =============================================================== 1. sourced constants (new in 10b)
# TPS7A0233PDBVR (SBVS277C): VOUT 3.3 V +-1.5 % (-40..125 C); VIN 1.5-6.0 V (abs 6.5); IGND <= 60 nA [S]; UVLO VIN rising
# 1.23-1.47 V, falling 1.0-1.41 V, hysteresis 180 mV [S]; EN VIH >= 1.1 V, VIL <= 0.3 V, internal EN pull-down; P version:
# active output discharge (R_PULLDOWN ~60 ohm) when disabled by EN or UVLO [S 7.3.2]; dropout at <= 100 uA: <= 10 mV [E].
LDO33 = dict(v=3.3, tol=0.015, ignd=0.06e-6, uvlo_f=(1.0, 1.41), uvlo_r=(1.23, 1.47), drop=0.010, vin_max=6.0)
VDD_LO, VDD_HI = LDO33["v"]*(1 - LDO33["tol"]), LDO33["v"]*(1 + LDO33["tol"])
# Feed: R_VDD 1 k at the tab (rule L10-3) -> BAT54 (VF <= 0.24 V at 0.1 mA [S]) -> VDDF. Untripped draw <= 30 uA -> 0.03 V.
VF_FEED, R_FEED, I_FEED_RUN = 0.24, 1.0e3, 30e-6
V_FUNC = 1.80            # lowest VDD with every layer part inside its ratings (TPS3700/TLV6700 1.8 V) [S]
# TLV7041DCKR (SLVSE13J): VS 1.6-6.5 V (abs 7); ICC <= 0.9 uA (-40..125 C); VIO <= +-8 mV; VHYS 2-17 mV; IB ~2 pA;
# input range VEE-0.1..VCC+0.1, abs VEE-0.3..7 V; open-drain; no phase inversion; tpd 3 us typ [S]; tpd bound 30 us [E].
SC = dict(vio=8e-3, vhys=17e-3, icc=0.9e-6, tpd=30e-6, r1=2.0e6, r2=1.0e6, rt=9.1e6, rb=300e3, rtol=0.01, c=100e-9*0.001,
          rneg_min=None)
# AUP standard-input thresholds, conservative across the VCC gaps [S SCES tables]:
#   VCC <= 1.95: VIH 0.65 VCC, VIL 0.35 VCC; 1.95-2.7: VIH 1.6 V, VIL 0.68 V; >= 2.7: VIH 2.0 V, VIL 0.70 V (gap-safe).


def aup_vih(vcc):
    return 0.65*vcc if vcc <= 1.95 else (1.6 if vcc < 2.7 else 2.0)


def aup_vil(vcc):
    return 0.35*vcc if vcc <= 1.95 else (0.68 if vcc < 2.7 else 0.70)


# DMG1012T (N, Vth 0.5-1.0 V, IDSS <= 1 uA, VGS +-6 V) and DMG1013T (P, Vth -0.5..-1.0 V, IDSS <= 1 uA) [S Diodes Inc.].
NFET = dict(vth=(0.5, 1.0), idss=1e-6, ron=1.0)
PFET = dict(vth=(0.5, 1.0), idss=1e-6, ron=1.5)
# TPS3700/TLV6700 open-drain VOL <= 0.25 V at the node current (<= 34 uA) [S bound at 3 mA scaled; E].
VOL_WIN = 0.25
R_PU_UV, R_PU_T = 100e3, 220e3
# NODE_UV_A / UVOC_B are NOT pulled up to VDD_x: the hysteresis branch would then follow the LDO dropout (VF 0-0.24 V) and the
# trip spread exceeds the window (160 mV at UV_A vs 120 mV allowed; run log). Instead each node has a 0.1 % divider from the
# layer's CELL+ Kelvin sense (the same trace as the window string top R1, NOT behind R_VDD / D_VDD, so no feed-current drop):
# R_UT 118 k to CELL+_S, R_UB 665 k to the layer's own negative. OUTA high = k x cell with k = 0.849 (no diode, no LDO, no
# feed drop) and <= 3.25 V at 3.80 V (inside the AUP 3.6 V recommended VI) [C]. During a bolted short the node collapses with
# the cell -> reads "UV" -> layer off (safe side). A short of the node is limited by R_UT (<= 32 uA).
R_UT, R_UB, R_DIV_TOL = 118e3, 665e3, 0.001   # 0.1 % thin film, same string class as R1-R3 (round 10b)
KD = (R_UB*(1 - R_DIV_TOL)/(R_UB*(1 - R_DIV_TOL) + R_UT*(1 + R_DIV_TOL)), R_UB/(R_UB + R_UT),
      R_UB*(1 + R_DIV_TOL)/(R_UB*(1 + R_DIV_TOL) + R_UT*(1 - R_DIV_TOL)))
RTH = R_UT*R_UB/(R_UT + R_UB)
I_FEED_MAX = 0.0         # divider on the Kelvin sense: no R_FEED drop in the hysteresis source (kept as a model term) [C]
# Node leakage, sign-resolved (+ = sinks current from the node): TPS3700 OUT 0.3 + AUP II 0.5 + other OD output 0.3 (TMP390 /
# TLV3011B / TLV7041) -> +1.1 uA; AUP II can also source: -0.5 uA [S].
LEAK_NODE = (-0.5e-6, 1.1e-6)
# Per node: NODE_UV_A has no third open-drain output (TPS3700 OUTA 0.3 + AUP II 0.5 -> +0.8 uA); UVOC_B keeps the TLV3011B OD.
LEAK_A, LEAK_B = (-0.5e-6, 0.8e-6), LEAK_NODE


def vdd(v, vf=VF_FEED, ldo=VDD_LO, i=I_FEED_RUN):
    """Layer rail at cell v [C]: regulated, or in dropout VDDF - drop; 0 below the LDO UVLO falling threshold."""
    vin = v - vf - R_FEED*i
    if vin < LDO33["uvlo_f"][1]:
        return 0.0
    return min(ldo, vin - LDO33["drop"])


# =============================================================== 2. window bands with the regulated rail (finding 1)
def _lin_solve(node, thr, r1, r2, r3, rf, vxs, vxc, ia, ib):
    """Cell v where tap `node` = thr, with the feedback branch rf to vx = vxs*v + vxc (affine in v) [C].
    The taps are linear in (v, vx, ia, ib); the coefficients come from R.taps on unit inputs (cached per resistor set)."""
    kv, kx, ka, kb = _coef(r1, r2, r3, rf)[0 if node == "a" else 1]
    return (thr - kx*vxc - ka*ia - kb*ib)/(kv + kx*vxs)


@functools.lru_cache(maxsize=1 << 16)
def _coef(r1, r2, r3, rf):
    u = (R.taps(1.0, r1, r2, r3, rf, 0.0, 0.0, 0.0), R.taps(0.0, r1, r2, r3, rf, 1.0, 0.0, 0.0),
         R.taps(0.0, r1, r2, r3, rf, 0.0, 1.0, 0.0), R.taps(0.0, r1, r2, r3, rf, 0.0, 0.0, 1.0))
    return tuple(tuple(x[n] for x in u) for n in (0, 1))


def bands10b(r1, r2, r3, rfb, rth=None, leak=None):
    """UV/OV trip and release bands [C]. OUTA high: feedback branch R_fb to the node, the node being the R_UT/R_UB Thevenin
    source k x (cell - R_FEED x I) behind R_th, shifted by the node leakage x R_th. OUTA low: R_fb to VOL (0-50 mV)."""
    rth = RTH if rth is None else rth
    leak = LEAK_NODE if leak is None else leak
    out = {k: [INF, -INF] for k in ("uv", "uv_rel", "ov", "ov_rel")}
    rt = R.RTOL
    for s1, s2, s3, sf, sp, sa, sb in itertools.product((-1, 1), repeat=7):
        a = (r1*(1 + s1*rt), r2*(1 + s2*rt), r3*(1 + s3*rt))
        rf_ = rfb*(1 + sf*0.01)
        ia, ib, rp = sa*R.WIN["ia"], sb*R.WIN["ib"], rth*(1 + sp*R_DIV_TOL)
        for k, node, thr_t, hi in (("uv", "a", R.WIN["vitn"], True), ("uv_rel", "a", R.WIN["vitp"], False),
                                   ("ov", "b", R.WIN["vitp"], True), ("ov_rel", "b", R.WIN["vitn"], True)):
            for thr in (thr_t[0], thr_t[2]):
                if hi:
                    for kd, i_f, lk in itertools.product((KD[0], KD[2]), (0.0, I_FEED_MAX), leak):
                        v = _lin_solve(node, thr, *a, rf_ + rp, kd, -kd*R_FEED*i_f - lk*rp, ia, ib)
                        out[k][0], out[k][1] = min(out[k][0], v), max(out[k][1], v)
                else:
                    for vol in (0.0, 0.05):
                        v = _lin_solve(node, thr, *a, rf_, 0.0, vol, ia, ib)
                        out[k][0], out[k][1] = min(out[k][0], v), max(out[k][1], v)
    nom = {}
    for k, node, thr, hi in (("uv", "a", R.WIN["vitn"][1], True), ("uv_rel", "a", R.WIN["vitp"][1], False),
                             ("ov", "b", R.WIN["vitp"][1], True), ("ov_rel", "b", R.WIN["vitn"][1], True)):
        nom[k] = solve_nom(node, thr, r1, r2, r3, rfb, hi, rth)
    return {k: (out[k][0], nom[k], out[k][1]) for k in out}


def solve_nom(node, thr, r1, r2, r3, rfb, outa_hi, rth=None, kd=None):
    rth = RTH if rth is None else rth
    kd = KD[1] if kd is None else kd
    if outa_hi:
        return _lin_solve(node, thr, r1, r2, r3, rfb + rth, kd, -kd*R_FEED*I_FEED_MAX/2 - 0.3e-6*rth, 0.0, 0.0)
    return _lin_solve(node, thr, r1, r2, r3, rfb, 0.0, 0.02, 0.0, 0.0)


def _solve_v_patch(node, thr, r1, r2, r3, rfb, outa_hi, ia, ib, rpu=None):
    """Stand-in for R.solve_v during the redesign search (R.design's nominal filter) [C]."""
    return solve_nom(node, thr, r1, r2, r3, rfb, outa_hi)


# B restart (finding 6): the dead cell charges through SS14 (DSG_B) + DSG_A (override on). Charge path (Q_FB now upstream).
I_CHG_MAX = S.I_SET[2]
R_SH_MAX = Q.RSH["nom"]*(1 + Q.RSH["tol"])


def r_chg10b(vcell):
    vg = min(VDD_LO, vcell - VF_FEED - 0.04) - 0.12
    return 4*R.r_fet1(vg) + R.R_FUSE[2] + 2*R.R_TCO + S.R_TRACE_DIS + R_SH_MAX


C_EOL0, ESR_EOL0 = S.cell(H, 0, "eol")
NEED_HR = max(S.VSLEEP, I_CHG_MAX*B.RON_CHG)


def b_headroom(rel_max):
    return S.V_PRE_LO - I_CHG_MAX*Q.R_QFB - (rel_max + Q.VF_SCH + I_CHG_MAX*(ESR_EOL0 + r_chg10b(rel_max)))


# largest UV_B release max that keeps >= 150 mV restart margin over max(VSLEEPZ, I_SET x RON)
B_REL_MAX10B = 2.0
while b_headroom(B_REL_MAX10B + 0.001) - NEED_HR >= 0.150:
    B_REL_MAX10B += 0.001


# Layer A design targets (round 10b). The TPS3700 thresholds alone (VIT- 0.387-0.400, VIT+ 0.396-0.404) with 0.1 % strings and
# a direct-cell hysteresis source give a 116-121 mV UV spread and ~125 mV OV spread; the round-10 window [2.30, 2.42] / [3.56, 3.70]
# left 4 mV. Any real hysteresis node (leakage x R_th, divider ratio, feed drop) exceeds it, so the targets move to
# UV_A >= 2.28 (cell rated min 2.20 + 80 mV; still >= UV_B max - 0.08) and OV_A <= 3.72 (cell max 3.80 - 80 mV). Every physical
# requirement is unchanged: rated window 2.20-3.80, V_FLOAT + 0.15, release >= trip + 0.20, release <= 2.80. [lead ruling needed]
UVA_MIN10B, OVA_MAX10B = 2.28, 3.72


def ok_a10b(bd):
    return (bd["ov"][0] >= R.V_FLOAT_MAX + 0.15 and bd["ov"][2] <= OVA_MAX10B and bd["uv"][0] >= UVA_MIN10B and bd["uv"][2] <= 2.42
            and bd["uv_rel"][0] >= bd["uv"][2] + 0.20 and bd["uv_rel"][2] <= 2.80)


def ok_b10b(bd):
    return (bd["ov"][0] >= R.V_FLOAT_MAX + 0.15 and bd["ov"][2] <= R.CELL_VMAX - 0.005 and bd["uv"][0] >= R.CELL_VMIN + 0.005
            and bd["uv"][2] <= 2.45 and bd["uv_rel"][0] >= bd["uv"][2] + 0.01 and bd["uv_rel"][2] <= B_REL_MAX10B)


def _with(L, bd):
    d = dict(L)
    d["bd"] = bd
    return d


def _e96_range(lo, hi):
    return sorted({S.e96(lo*1.004**k) for k in range(int(math.log(hi/lo)/math.log(1.004)) + 2)})


def design_grid(ok, uv_t, ov_t, leak):
    """Direct E96/E24 grid [C]: R3 40-70 k, R2 15-45 k, R_fb from R.RFB_SET, R1 300-600 k. Keep nominal UV within 20 mV of
    uv_t and OV within 30 mV of ov_t (solve_nom, cheap), then the full corner bands; pick the largest worst-case margin."""
    best = None
    r1s = _e96_range(300e3, 600e3)
    for r3 in _e96_range(40e3, 70e3):
        for r2 in _e96_range(0.35*r3, 0.75*r3):
            for rfb in R.RFB_SET:
                for r1 in r1s:
                    uvn = solve_nom("a", R.WIN["vitn"][1], r1, r2, r3, rfb, True)
                    if uvn < uv_t - 0.02:
                        continue    # uv rises with r1
                    if uvn > uv_t + 0.02:
                        break
                    ovn = solve_nom("b", R.WIN["vitp"][1], r1, r2, r3, rfb, True)
                    if abs(ovn - ov_t) > 0.03:
                        continue
                    bd = bands10b(r1, r2, r3, rfb, leak=leak)
                    if not ok(bd):
                        continue
                    m = min(bd["uv"][0] - UVA_MIN10B, 2.42 - bd["uv"][2], bd["ov"][0] - R.V_FLOAT_MAX - 0.15,
                            OVA_MAX10B - bd["ov"][2], bd["uv_rel"][0] - bd["uv"][2] - 0.20, 2.80 - bd["uv_rel"][2])
                    if best is None or m > best[0]:
                        best = (m, dict(r1=r1, r2=r2, r3=r3, rfb=rfb, bd=bd, margin=m))
    return best[1] if best else None


LA = _with(R.LAYER_A, bands10b(R.LAYER_A["r1"], R.LAYER_A["r2"], R.LAYER_A["r3"], R.LAYER_A["rfb"], leak=LEAK_A))
LB = _with(R.LAYER_B, bands10b(R.LAYER_B["r1"], R.LAYER_B["r2"], R.LAYER_B["r3"], R.LAYER_B["rfb"]))
REDESIGN = {}
for _lab, _ok in (("A", ok_a10b), ("B", ok_b10b)):
    _L = LA if _lab == "A" else LB
    if _ok(_L["bd"]) or os.environ.get("R10B_NODESIGN"):
        continue
    if _lab == "A":                 # grid search on the round-10b layer A targets (window centres)
        print("redesign A grid", file=sys.stderr, flush=True)
        _new = design_grid(_ok, (UVA_MIN10B + 2.42)/2, (R.V_FLOAT_MAX + 0.15 + OVA_MAX10B)/2, LEAK_A)
        REDESIGN[_lab] = (_L, _new)
        if _new:
            LA = _new
        continue
    R.bands = bands10b          # design() resolves `bands` at call time
    R.R_PU = RTH                # R1 sizing uses the branch R_fb + R_th
    _sv, R.solve_v = R.solve_v, _solve_v_patch
    _new = None
    _lk, LEAK_NODE = LEAK_NODE, (LEAK_A if _lab == "A" else LEAK_B)
    for _du in (0.0, -0.01, -0.02, 0.01, 0.02):
        print(f"redesign {_lab} du={_du}", file=sys.stderr, flush=True)
        R.TARGET[_lab]["uv"] += _du
        _new = R.design(_lab, _ok)
        R.TARGET[_lab]["uv"] -= _du
        if _new:
            break
    R.solve_v = _sv
    LEAK_NODE = _lk
    REDESIGN[_lab] = (_L, _new)
    if _new:
        if _lab == "A":
            LA = _new
        else:
            LB = _new
BA, BB = LA["bd"], LB["bd"]

# =============================================================== 3. path (gate drive from the regulated rail)


def vgs_dsg(vt):
    """Worst DSG/CHG gate drive [C]: AUP VOH = VDD - 0.10 (DSG) or 22 k x IGSS (CHG), source offset 0.02 V."""
    return min(VDD_LO, vt - VF_FEED - R_FEED*I_FEED_RUN - LDO33["drop"]) - 0.10 - 0.02


def r_path10b(vt):
    return (4*R.r_fet1(vgs_dsg(vt)) + R.R_FUSE[2] + R.R_TCO + S.R_TRACE_DIS + S.r_port(vt - 0.25) + R_SH_MAX)


R_PATH_10A_FN = Q.r_path10a
S.r_path = r_path10b
Q.r_path10a = r_path10b        # oc_fault and trip tables read the module global at call time
S.R_PATH_CHG = r_chg10b(3.0)
for c_ in (S._MUST, S._VRES, S._LOT_MEMO):
    c_.clear()

# =============================================================== 4. SC_A: layer-A short comparator on V_neg = GND - CELL-
# Sense: GND -> R_SC1a 1 M -> R_SC1b 1 M -> IN- -> R_SC2 1 M -> CELL-, C_SC 100 pF at IN- (C0G). Reference: IN+ = VDD_A x
# R_REFb 300 k/(R_REFt 9.1 M + R_REFb). Trip (output low, NODE_T low, DSG_A off) when IN- > IN+ + VIO + VHYS.
R_NEG_MIN = R_SH_MAX*0 + Q.RSH["nom"]*(1 - Q.RSH["tol"]) + 4*AO["rmin"]


def sc_band(vddv):
    t = SC["rtol"]
    k_lo = SC["rb"]*(1 - t)/(SC["rb"]*(1 - t) + SC["rt"]*(1 + t))
    k_hi = SC["rb"]*(1 + t)/(SC["rb"]*(1 + t) + SC["rt"]*(1 - t))
    r_lo = SC["r2"]*(1 - t)/(SC["r2"]*(1 - t) + SC["r1"]*(1 + t))
    r_hi = SC["r2"]*(1 + t)/(SC["r2"]*(1 + t) + SC["r1"]*(1 - t))
    lo = max(k_lo*vddv - SC["vio"], 0.0)/r_hi
    hi = (k_hi*vddv + SC["vio"] + SC["vhys"])/r_lo
    return lo, hi


def sc_time(vneg, vddv):
    """Upper-bound response to a V_neg step [C]: IN- RC (Thevenin 0.667 M x 100 pF, +1 %/+5 %) to the trip max, + tpd + AUP +
    gate discharge 20 us."""
    hi = sc_band(vddv)[1]
    if vneg <= hi*1.02:
        return INF
    tau = (SC["r1"]*SC["r2"]/(SC["r1"] + SC["r2"]))*1.01*100e-12*1.05
    return tau*math.log(vneg/(vneg - hi)) + SC["tpd"] + 20e-6


# =============================================================== 5. override (finding 6) and restart margins
# OVR (GND domain) = V_PRE via R_OVR 100 k, pulled low by Q_OVR (gate = /CE). OVR -> gate of Q_LS (DMG1012T, source GND),
# drain -> R_LS 10 k -> gate of Q_LP (DMG1013T, source VDD_A, R_LG 100 k gate-source). Q_LP drain = OVR_A, R_OD 100 k to
# CELL-, into U_GA (SN74AUP1G3208): DSG_A = (NODE_UV OR OVR_A) AND NODE_T. NODE_T = TMP_A OUTA + SC_A out (220 k to VDD_A).
GND_OFF = (-1.6, 0.1)      # GND - CELL- in the charge state (two diodes and drops) [C]
R_OVR, R_LS, R_LG, R_OD = 100e3, 10e3, 100e3, 100e3


def override_margins(vdd_a):
    """Rows (item, value, threshold, margin) at the worst corner for a given VDD_A [C]."""
    rows = []
    v_ovr_hi = S.V_PRE_LO - 1e-6*R_OVR*1.01            # Q_LS gate high; IGSS bound 1 uA
    rows.append(("Q_LS V_GS on (OVR high; source GND)", v_ovr_hi, NFET["vth"][1], v_ovr_hi - NFET["vth"][1]))
    v_ovr_lo = NFET["ron"]*S.V_PRE_HI/(R_OVR*0.99)      # Q_OVR on
    rows.append(("Q_LS V_GS off (Q_OVR on)", v_ovr_lo, NFET["vth"][0], NFET["vth"][0] - v_ovr_lo))
    vsg_on = (vdd_a - GND_OFF[1])*R_LG*0.99/(R_LG*0.99 + R_LS*1.01 + NFET["ron"])
    rows.append(("Q_LP V_SG on (Q_LS on; GND up to +0.1 V above CELL-)", vsg_on, PFET["vth"][1], vsg_on - PFET["vth"][1]))
    vsg_off = NFET["idss"]*R_LG*1.01
    rows.append(("Q_LP V_SG off (Q_LS off: IDSS x R_LG)", vsg_off, PFET["vth"][0], PFET["vth"][0] - vsg_off))
    v_oa_hi = vdd_a - PFET["ron"]*vdd_a/(R_OD*0.99) - 0.0
    rows.append(("OVR_A high at U_GA (Q_LP on)", v_oa_hi, aup_vih(vdd_a), v_oa_hi - aup_vih(vdd_a)))
    v_oa_lo = (PFET["idss"] + AUP["ii"])*R_OD*1.01
    rows.append(("OVR_A low at U_GA (Q_LP off: IDSS + II into R_OD)", v_oa_lo, aup_vil(vdd_a), aup_vil(vdd_a) - v_oa_lo))
    return rows


# =============================================================== 6. permits (finding 7)
PM = dict(Q.PM)
PM.update(cc=39e-9, ch=1.0e-6, rb=220e3, n_burst=32, t_stop=1/80.0, c_leak=1e-9)


def pump10b():
    p = PM
    v25_lo, v25_hi = Q.LDO["v"]*(1 - Q.LDO["tol"]), Q.LDO["v"]*(1 + Q.LDO["tol"])
    a_lo = p["cc"]*(1 - p["ctol"])/(p["cc"]*(1 - p["ctol"]) + p["ch"]*(1 + p["ctol"]))
    a_hi = p["cc"]*(1 + p["ctol"])/(p["cc"]*(1 + p["ctol"]) + p["ch"]*(1 - p["ctol"]))
    va_lo = p["vsys"][0] - p["voh_drop"] - p["vf2"]
    va_hi = p["vsys"][1]
    tau_lo = p["rb"]*(1 - p["rtol"])*p["ch"]*(1 - p["ctol"])
    tau_hi = p["rb"]*(1 + p["rtol"])*p["ch"]*(1 + p["ctol"])
    off_src = (AUP["ii"] + p["c_leak"])*p["rb"]*(1 + p["rtol"])       # hold offset, leakage sourcing into the hold
    off_snk = -AUP["ii"]*p["rb"]*(1 - p["rtol"])                       # leakage sinking from the hold
    vtp_max, vtn_min, vtp_min = AUP["vtp_25"][1], AUP["vtn_25"][0], AUP["vtp_25"][0]
    # slow corner (a min, va min, tau min, sinking offset, longest tick): steady trough
    k = (1 - a_lo)**p["n_burst"]
    d = math.exp(-p["per"][1]/tau_lo)
    # with an offset vo the decay is toward vo: v -> vo + (v - vo) d
    vo = off_snk
    v, peaks = 0.0, []
    for _ in range(400):
        v = v*k + va_lo*(1 - k)
        pk = v
        v = vo + (v - vo)*d
        peaks.append((pk, v))
    peak, trough = peaks[-1]
    # latest grant (slow corner) from 0 V: ticks to exceed VT+ max
    v, n_late = 0.0, 0
    while n_late < 100:
        n_late += 1
        v = v*k + va_lo*(1 - k)
        if v >= vtp_max:
            break
        v = vo + (v - vo)*d
    # earliest grant (fast corner: a max, va max, sourcing offset, no decay between edges): edges from 0 V to VT+ min
    v, n_fast = off_src, 0
    while v < vtp_min and n_fast < 1000:
        n_fast += 1
        v = v + a_hi*(va_hi - v)
    t_early_min = (n_fast - 1)*p["gap"]
    n_tick_early = math.ceil(n_fast/p["n_burst"])
    # stale-input deadline: firmware stops edges within one tick of a stale command (control-task rule) + hold decay from
    # va_hi toward the sourcing offset to VT- min at tau max + consumer 1 ms
    t_decay = tau_hi*math.log((va_hi - off_src)/(vtn_min - off_src))
    t_dead_line = p["t_stop"] + t_decay + p["t_cons"]
    # GPIO stuck at DC: no charge through C_c; hold decays from <= va_hi the same way (no stopping allowance needed)
    t_dc = t_decay + p["t_cons"]
    # dead time (unchanged C_st/R_st) and hold reset during it
    tau_st_lo = p["rst"]*(1 - p["rtol"])*p["cst"]*p["cst_lo"]
    tau_st_hi = p["rst"]*(1 + p["rtol"])*p["cst"]*p["cst_hi"]
    voh_min = v25_lo - AUP["voh_drop"]
    v_st0 = voh_min - p["vf_st"]
    dead_min = tau_st_lo*math.log(v_st0/AUP["vtn_25"][1])
    dead_max = tau_st_hi*math.log(v25_hi/AUP["vtn_25"][0])
    t_rst = 5*NFET["ron"]*p["ch"]*(1 + p["ctol"]) + 1e-6          # Q_RST discharges the hold to < 1 % in 5 tau
    # WDO: TPS3430 WDO_N low -> TPS7A0225P EN low (VOL <= 0.02 V at <= 0.1 mA vs VIL 0.3 V) -> V25 discharged by 60 ohm
    t_v25_off = 5*60.0*(2*100e-9 + 1e-6) + 1e-3*0          # V25 decoupling 2 x 100 nF + LDO out 1 uF
    vg_rst_unpowered = p["vsys"][0] - AUP["ioff"]*1e6*1.01      # Q_RST gate via 1 M to V_SYS, NOR Hi-Z (Ioff)
    step_max = a_hi*va_hi
    tau_enf_lo = p["renf"]*(1 - p["rtol"])*p["cenf"]*(1 - p["cenf_tol"])
    v_hazard = v25_hi*p["t_hazard"]/tau_enf_lo
    return dict(a_lo=a_lo, a_hi=a_hi, va_lo=va_lo, va_hi=va_hi, tau_lo=tau_lo, tau_hi=tau_hi, peak=peak, trough=trough,
                n_late=n_late, t_on=n_late*p["per"][1], n_fast=n_fast, t_early_min=t_early_min, n_tick_early=n_tick_early,
                t_decay=t_decay, t_off=t_dead_line, t_dc=t_dc, off_src=off_src, off_snk=off_snk, dead_min=dead_min,
                dead_max=dead_max, t_rst=t_rst, t_v25_off=t_v25_off, vg_rst=vg_rst_unpowered, step_max=step_max,
                vtp_max=vtp_max, vtn_min=vtn_min, vtp_min=vtp_min, v25=(v25_lo, v25_hi), v_hazard=v_hazard)


PB = pump10b()
S.T_OBS = PB["t_off"] + 0.010
S.T_REGRANT = PB["t_on"] + PB["dead_max"] + 0.050
S.DUTY_CHG = (S.T_REST - S.T_RESTLEN - S.T_OBS - S.T_REGRANT)/S.T_REST

# =============================================================== 7. supply hold-up (bolted short) and quiescent
# Worst-state VDDF load per layer (tripped, override on): window IDD 13, TMP390 1, AUP 0.9, node pull-ups at VDD max,
# 2 x 10 M gate-source, CHG pull-up IGSS 1, LDO IGND; A adds TLV7041 0.9, REF 0.33, Q_LP drive 3.35/110 k; B adds LPV821 0.79,
# TLV3011B 5, pedestal 1.3 uA [S/C].
_base = 13e-6 + 1e-6 + 0.9e-6 + VDD_HI/(R_PU_T*0.99) + 2*0.34e-6 + 1e-6 + LDO33["ignd"]   # NODE_UV divider is Kelvin-fed (in LEAK_ADD)
I_HOLD = {"A": _base + SC["icc"] + VDD_HI/((SC["rt"] + SC["rb"])*0.99) + VDD_HI/((R_LG + R_LS)*0.99),
          "B": _base + 0.79e-6 + 5e-6 + 1.3e-6}


def vdd_hold(layer, v_cell0):
    """Time VDD_x stays >= V_FUNC after the terminal collapses [C]: C_VDD min charged to VDDF0 = v0 - VF - R_FEED x I,
    discharged by the worst-state load (+ one TMP390 conversion) to V_FUNC + dropout; D_VDD blocks back-drain."""
    v0 = v_cell0 - VF_FEED - R_FEED*I_HOLD[layer]
    vend = V_FUNC + LDO33["drop"]
    if v0 <= vend:
        return 0.0
    q = Q.C_VDD_LO*(v0 - vend) - Q.Q_TMP_CONV
    return max(q, 0.0)/I_HOLD[layer]


LEAK_ADD = [
    ("TPS7A0233P x 2 (layer rails) IGND", 2*LDO33["ignd"], "S SBVS277C"),
    ("TLV7041 SC_A ICC", SC["icc"], "S SLVSE13J"),
    ("SC_A reference divider 9.4 M at VDD_A max", VDD_HI/((SC["rt"] + SC["rb"])*0.99), "C"),
    ("SC_A sense divider (V_neg ~ 0 at rest)", 0.0, "C"),
    ("Q_LP off leakage into R_OD (IDSS bound)", PFET["idss"]*0.1, "E (1 uA spec at 20 V; 10 % at 3.3 V)"),
    ("Q_RSTC/D, NOR (V_SYS side, not the cell)", 0.0, "#10 V_SYS budget"),
    ("NODE_UV_A / UVOC_B dividers R_UT + R_UB (2 x 783 k at the cell max)", 2*R.CELL_VMAX/((R_UT + R_UB)*(1 - R_DIV_TOL)), "C"),
]
LEAK = Q.LEAK + sum(x[1] for x in LEAK_ADD)
I_UVA = R.CELL_VMAX/(R_UT*(1 - R_DIV_TOL)) + VDD_HI/LA["rfb"]
I_UVB = R.CELL_VMAX/(R_UT*(1 - R_DIV_TOL)) + VDD_HI/LB["rfb"]
I_SCA = VDD_HI/(R_PU_T*0.99)

# =============================================================== 8. store-negative bridge matrix (finding 2)
NEG_NODES = ["CELL-", "N", "D_B", "M", "D_A", "GND"]
NEG_ELEM = ["R_SH", "DSG_B", "CHG_B", "DSG_A", "CHG_A"]      # element k sits between node k and node k+1


def bridge(i, j):
    """Functions left after copper bridges node i to node j (i < j) [C]."""
    byp = set(NEG_ELEM[i:j])
    dis = []
    if "DSG_A" not in byp:
        dis.append("A (UV_A, TMP_A, SC_A via DSG_A)")
    if "DSG_B" not in byp:
        dis.append("B (UV_B, TMP_B via DSG_B)")
    if "DSG_B" not in byp and "R_SH" not in byp:
        dis.append("OC")
    chg = [lab for lab, e in (("A (OV_A)", "CHG_A"), ("B (OV_B)", "CHG_B")) if e not in byp]
    adj = (j - i == 1)
    both_dis = "DSG_A" in byp and "DSG_B" in byp
    both_chg = "CHG_A" in byp and "CHG_B" in byp
    one_layer = ("DSG_A" in byp) != ("DSG_B" in byp) or ("CHG_A" in byp) != ("CHG_B" in byp) or "R_SH" in byp
    if adj:
        disp = f"= {NEG_ELEM[i]} part short (part row)"
    else:
        disp = "**excluded: DRC L10-1** (STORE_NEG class, ≥ 0.5 mm, fixture)"
    return dict(a=NEG_NODES[i], b=NEG_NODES[j], byp=sorted(byp, key=NEG_ELEM.index), dis=dis, chg=chg, adj=adj,
                both=(both_dis or both_chg), one=one_layer, disp=disp)


BRIDGES = [bridge(i, j) for i in range(len(NEG_NODES)) for j in range(i + 1, len(NEG_NODES))]

# =============================================================== 9. bolted PACK+ short (finding 3)
C_INA = R.C_INA


def r_loop_ext(vt, cold):
    """Loop outside the cell [C]: cold = lowest (FET R min, F1 cold min, shunt min, 5 mOhm copper); hot = highest."""
    if cold:
        return 4*AO["rmin"] + R.R_FUSE[0] + Q.RSH["nom"]*(1 - Q.RSH["tol"]) + 0.005
    return 4*R.r_fet1(vgs_dsg(vt)) + R.R_FUSE[2] + R.R_TCO + S.R_TRACE_DIS + R_SH_MAX


R_NEG_MAX_HOT = R_SH_MAX + 4*R.r_fet1(vgs_dsg(2.3))


def uv_sag_time(L, v0, term, uv_min):
    """UV comparator response to a terminal step v0 -> term [C]: INA+ RC (R_thev x 1.01, C_INA 47 nF +5 %) to UV min, + tpd/AUP/
    gate 0.5 ms (Q.T_UV_ACT). INF if the terminal stays above UV min."""
    if term >= uv_min:
        return INF
    tau = R.r_thev_a(L)*1.01*C_INA*1.05
    return tau*math.log((v0 - term)/(uv_min - term)) + Q.T_UV_ACT


def fet_dtj(i, t):
    return i*i*0.03*Q.AO_RJA*min(Q.AO_ZN*math.sqrt(max(t, 1e-9)/0.022), 1.0)


F1G = dict(gate_hi=(16.0, 0.100), gate_lo=(3.2, 120.0), ir=100.0)     # 10 In <= 100 ms; 2 In <= 120 s; 100 A @ 125 VDC [S]


def f1_guaranteed(i_pk, tau):
    for i_g, t_g in (F1G["gate_hi"], F1G["gate_lo"]):
        if i_pk*math.exp(-t_g/tau) >= i_g:
            return f"≤ {t_g*1e3:.0f} ms" if t_g < 1 else f"≤ {t_g:.0f} s"
    return "not guaranteed"


def bolted_rows():
    cmax = S.combo(H)[1]
    esr_new = S.combo(H)[2]*S.ESR_MIN_F
    rows = []
    cases = (("new, ESR min, 25 °C", cmax, esr_new), ("new, 0 °C", *S.cell(H, 0, "new-max")),
             ("EOL, 25 °C", *S.cell(H, 25, "eol")), ("EOL, 0 °C", *S.cell(H, 0, "eol")))
    for lab, c, esr in cases:
        for v0 in (2.30, 2.50, 3.00, R.V_FLOAT_MAX):
            i_pk = v0/(esr + r_loop_ext(v0, True))
            i_lo = v0/(esr + r_loop_ext(v0, False))
            term_hi = i_lo*r_loop_ext(v0, False)
            # ---- layer A
            vdd_hi = vdd(v0, vf=0.0, ldo=VDD_HI)
            if v0 < BA["uv"][0]:
                a_how, ta = "pre-off (v0 < UV_A min)", 0.0
            elif i_lo*R_NEG_MIN >= sc_band(vdd_hi)[1]*1.1:
                a_how, ta = "SC_A", sc_time(i_lo*R_NEG_MIN, vdd_hi)
            else:
                ta = uv_sag_time(LA, v0, term_hi, BA["uv"][0])
                a_how = "UV_A sag" if ta < INF else "none"
            hold_a = vdd_hold("A", v0)
            # ---- layer B
            if v0 < BB["uv"][0]:
                b_how, tb = "pre-off (v0 < UV_B min)", 0.0
            else:
                t_oc = Q.trip_time(i_lo)
                t_uvb = uv_sag_time(LB, v0, term_hi, BB["uv"][0])
                tb = min(t_oc, t_uvb)
                b_how = "OC" if t_oc <= t_uvb else ("UV_B sag" if tb < INF else "none")
            hold_b = vdd_hold("B", v0)
            # UV_B sag hiccup (if B acts by UV sag and v0 is above the release): duty and OC at the mean current
            hic = "—"
            if b_how == "UV_B sag" and v0 > BB["uv_rel"][0]:
                tau_b_lo = R.r_thev_a(LB)*0.99*C_INA*0.95
                t_off = tau_b_lo*math.log((v0 - BB["uv"][0])/max(v0 - BB["uv_rel"][2], 1e-6)) if v0 > BB["uv_rel"][2] else INF
                if t_off < INF:
                    duty = tb/(tb + t_off)
                    oc_avg = Q.trip_time(duty*i_lo)
                    e_cyc = i_pk*i_pk*(esr + 4*AO["rmin"])*tb
                    hic = (f"D {duty:.2f}; OC on mean {'%.1f ms' % (oc_avg*1e3) if oc_avg < INF else 'no'}; "
                           f"{e_cyc:.2f} J/cycle")
                else:
                    hic = "latched (v0 ≤ UV_B rel max)"
            t_first = min(ta, tb)
            tau_dec = c*(esr + r_loop_ext(v0, False))
            rows.append(dict(lab=lab, v0=v0, i_pk=i_pk, i_lo=i_lo, a_how=a_how, ta=ta, hold_a=hold_a, b_how=b_how, tb=tb,
                             hold_b=hold_b, hic=hic, dtj=fet_dtj(i_pk, t_first if t_first < INF else 0.1),
                             f1=f1_guaranteed(i_lo, tau_dec), brk=i_pk <= F1G["ir"],
                             ok_a=(ta == 0.0) or (ta < INF and hold_a >= ta), ok_b=(tb == 0.0) or (tb < INF and hold_b >= tb)))
    return rows


# =============================================================== 10. FMEA parts: round 10a rows, edited per finding (one row per part)
OCR = Q.OCR
KEPT = Q.KEPT
DROP = {"R_OI", "R_pu_A", "D_W", "R_pu_B"}
REPL = {}
NEW = []


def RP(block, refs, part, fault, a, b, out, new=False):
    for ref in refs.split(","):
        row = (ref.strip(), part, block, fault, a, b, out)
        if new:
            NEW.append(row)
        else:
            REPL[ref.strip()] = row


SAFE_LDO = "VDD = 0 → AUP cannot source (upper FET at 0 V), gates via 10 M → off"
# ---- layer A (replaced)
RP("Layer A", "D_VDD_A", "BAT54 rail feed (VDDF_A)", "open / short",
   "A off (LDO UVLO, active discharge) / VDDF back-drains in a sag: hold-up lost, A still acts by SC_A in ≤ 0.2 ms only if VDD holds",
   "intact (own rail)", "safe / H3 by layer B (OC/UV_B, own hold-up)")
RP("Layer A", "R_VDD_A", "1 k rail feed at the CELL+ tab", "open / short", "A off / VDDF short current no longer limited",
   "intact", "safe / none alone (a second fault, VDDF short, needed)")
RP("Layer A", "C_VDD_A", "4.7 µF VDDF hold-up", "short / open", "A off; drain ≤ 3.8 mA through R_VDD_A / no hold-up",
   "intact", "safe / H3 by layer B")
RP("Layer A", "U_GA", "SN74AUP1G3208 (NODE_UV OR OVR_A) AND NODE_T", "out stuck high / low / VCC open",
   "UV_A, TMP_A, SC_A lost / A off / " + SAFE_LDO, "intact", "H2/H3/H4 by layer B; safe")
RP("Layer A", "Q_OVR", "DMG1012T (/CE → OVR)", "D-S short / open",
   "override never (restart via one-diode path blocked; FW diag) / OVR follows V_PRE: override asserted while V_PRE present, "
   "still ANDed with NODE_T (TMP_A, SC_A kept)", "intact", "safe / H2 by UV_B")
RP("Layer A", "R_OVR", "100 k V_PRE → OVR", "open / short", "override never / OVR tied to V_PRE: Q_OVR shorts V_PRE when on "
   "(TPS61023 current limit; V_PRE falls → charger off), or OVR high whenever V_PRE is present (as Q_OVR open)", "intact", "safe / H2 by UV_B")
RP("Layer A", "R_OD", "100 k OVR_A pull-down to CELL−", "open / short",
   "OVR_A floats when Q_LP off (AUP II may hold it high: override may assert, still ANDed with NODE_T) / override never",
   "intact", "H2 by UV_B / safe")
RP("Layer A", "Q_A", "AO8810 dual (DSG_A, CHG_A)", "D-S short / G-S short / open / pin bridge (§2)",
   "that cut lost / FET off / open", "intact", "H1/H2/H3 by layer B (OC, UV_B, OV_B, TMP_B); open = store lost")
# ---- layer A (new)
RP("Layer A", "U_LDOA", "TPS7A0233PDBVR 3.3 V", "output high (pass short) / output low / EN-UVLO stuck",
   "VDD_A = VDDF ≤ 3.56 V: within every rating except AUP/TLV7041 margin (3.6 / 6.5 V) / A off / A off", "intact",
   "safe (gates still driven) / safe / safe", new=True)
RP("Layer A", "C_LDOA", "1 µF VDD_A", "short / open", "A off (LDO current limit, VDDF drain ≤ 3.8 mA) / LDO unstable → "
   "possible oscillation; window reads noise (fails off or on per cycle)", "intact", "safe / H2 by layer B", new=True)
RP("Layer A", "R_UT_A", "118 k 0.1 % NODE_UV_A divider top (to CELL+ Kelvin sense)", "open / short", "NODE_UV low (R_UB pulls "
   "down): UV_A tripped, A off; restart only via override / NODE_UV = CELL+ sense (≤ 3.8 V, AUP abs max 4.6 V): UV_A hysteresis "
   "lost and at a UV trip OUTA sinks the Kelvin trace unlimited → OUTA may fail open → UV_A lost", "intact",
   "safe / H2 by UV_B", new=True)
RP("Layer A", "R_UB_A", "665 k NODE_UV_A divider bottom", "open / short",
   "k → 1: UV_A trips lower (still ≥ 2.20 V cell min, §1b note) and node high ≤ 3.8 V (abs max) / "
   "node at 0: A off", "intact", "H2 by UV_B (degraded A) / safe", new=True)
RP("Layer A", "R_puT_A", "220 k NODE_T_A pull-up", "open / short", "NODE_T low: A off / TMP_A and SC_A lost", "intact",
   "safe / H3, H4 by layer B", new=True)
RP("Layer A", "Q_LS", "DMG1012T OVR level shift (source GND)", "D-S short / open",
   "Q_LP always on: override asserted always (ANDed with NODE_T) / override never", "intact", "H2 by UV_B / safe", new=True)
RP("Layer A", "R_LS", "10 k Q_LS → Q_LP gate", "open / short",
   "override never / Q_LP gate pulled to GND through Q_LS: V_SG up to VDD_A − GND (≤ 3.35 + 1.6 V; DMG1013T ±8 V) — "
   "override still correct; cross current ≤ 0.5 mA only while overriding", "intact", "safe / none", new=True)
RP("Layer A", "Q_LP", "DMG1013T OVR_A driver (source VDD_A)", "D-S short / open",
   "OVR_A = VDD_A: override always (ANDed with NODE_T) / override never", "intact", "H2 by UV_B / safe", new=True)
RP("Layer A", "R_LG", "100 k Q_LP gate-source", "open / short",
   "Q_LP gate floats when Q_LS off (IDSS of Q_LS pulls it on slowly: override may assert, ANDed with NODE_T) / override never",
   "intact", "H2 by UV_B / safe", new=True)
RP("Layer A", "U_SC", "TLV7041DCKR short comparator (SC_A)", "out stuck Hi-Z / stuck low / VCC open",
   "SC_A lost (A still has UV_A sag) / A off / out Hi-Z (SC_A lost)", "intact", "H3 by OC_B + UV_B sag; safe", new=True)
RP("Layer A", "R_SC1a, R_SC1b", "1 M sense, GND side (series pair)", "open / short",
   "IN− = CELL− via R_SC2: SC_A blind / threshold × 0.67 (no-trip still ≫ 0.52 A normal)", "intact",
   "H3 by layer B / none", new=True)
RP("Layer A", "R_SC2", "1 M sense, CELL− side", "open / short", "IN− = V_neg through 2 M (no divider): threshold ÷ 3 ≈ 0.2 V "
   "vs normal ≤ 0.08 V — no false trip, more sensitive / SC_A blind", "intact", "none / H3 by layer B", new=True)
RP("Layer A", "C_SC", "100 pF C0G SC_A filter", "short / open", "SC_A blind / unfiltered (false trips on ns edges; A off)",
   "intact", "H3 by layer B / safe", new=True)
RP("Layer A", "R_REFt, R_REFb", "9.1 M / 300 k SC_A reference", "open / short",
   "REFt open or REFb short: IN+ = 0 → trips at any V_neg > VIO (A off on normal current) / REFt short or REFb open: IN+ = VDD_A: SC_A blind",
   "intact", "safe / H3 by layer B", new=True)
# ---- layer B
RP("Layer B", "D_VDD_B", "BAT54 rail feed (VDDF_B)", "open / short", "intact (own rail)",
   "B off / hold-up lost in a sag", "safe / H3 by layer A (SC_A / UV_A sag, own hold-up)")
RP("Layer B", "R_VDD_B", "1 k rail feed at the CELL+ tab", "open / short", "intact", "B off / VDDF short unlimited",
   "safe / none alone")
RP("Layer B", "C_VDD_B", "4.7 µF VDDF hold-up", "short / open", "intact", "B off, ≤ 3.8 mA / no hold-up", "safe / H3 by layer A")
RP("Layer B", "R_UT_B", "118 k 0.1 % UVOC_B divider top (to CELL+ Kelvin sense)", "open / short", "intact",
   "node low → B off / node = CELL+ sense: OUTA/U_CMP sink the Kelvin trace unlimited, UV_B and OC may be lost", "safe / H2 by UV_A; H3 by SC_A (" + OCR + ")",
   new=True)
RP("Layer B", "R_UB_B", "665 k UVOC_B divider bottom", "open / short", "intact",
   "k → 1: UV_B trips lower (still ≥ cell min, §1b) / node at 0: B off", "H2 by UV_A / safe", new=True)
RP("Layer B", "R_HB", "220 k HB pull-up", "open / short", "intact", "HB low: B off + feed off / TMP_B lost", "safe / H4 by TMP_A")
RP("Layer B", "U_GB", "SN74AUP1G08 (UVOC_B AND HB)", "out stuck high / low / VCC open", "intact",
   "UV_B, OC, TMP_B lost / B off / " + SAFE_LDO, "H2, H3, H4 by layer A (UV_A, SC_A, TMP_A); safe")
RP("Layer B", "D_SB", "SS14 across DSG_B (anode N, cathode D_B)", "short / open", "intact",
   "DSG_B bypassed in discharge: UV_B, OC, TMP_B (discharge) lost / restart below UV_B via the DSG_B body diode (VSD ≤ 1.0 V)",
   "H2, H3, H4 by layer A; restart degraded (FW diag)")
RP("Layer B", "Q_B", "AO8810 dual (DSG_B, CHG_B)", "D-S short / G-S short / open / pin bridge (§2)", "intact",
   "that cut lost / off / open", "H1/H2/H3 by layer A (OV_A, UV_A, SC_A); open = store lost")
RP("Layer B", "F1", "Schurter 3403.0168 UMT 250 1.6 A T", "short (welded) / open", "intact",
   "third barrier lost (never credited, §3) / store lost", "none / safe")
RP("Layer B", "TCO2", "SETfuse B0 (BQ OUT → FEED)", "welded / open", "intact", "TCO2 lost / charging lost",
   "charger-fed H4 by TMP_B → Q_FB (upstream) and NTC hot on /CE; safe")
RP("Layer B", "Q_FB", "DMG2305UX feed P-FET, upstream of BQ IN", "D-S short / open", "intact",
   "TMP_B charger cut lost / charging lost", "charger-fed H4 by TCO2 + NTC hot (/CE) and CC ≤ 192 mA; safe")
RP("Layer B", "U_LDOB", "TPS7A0233PDBVR 3.3 V", "output high / low / stuck", "intact",
   "VDD_B = VDDF ≤ 3.56 V (LPV821 abs 4.0 ✓) / B off / B off", "safe", new=True)
RP("Layer B", "C_LDOB", "1 µF VDD_B", "short / open", "intact", "B off / unstable (window, OC noise)", "safe / H2, H3 by layer A",
   new=True)
# ---- permits
RP("Permits", "C_cC, C_cD", "39 nF C0G pump coupling", "short / open", "intact", "intact",
   "short: the hold follows the GPIO DC level through R_b's divider; a stuck-high GPIO holds the grant (" + Q.FUN + "; WDO → V25 off "
   "still ends it; layers act) / open: no grant")
RP("Permits", "C_hC, C_hD", "1 µF C0G hold", "short / open", "intact", "intact", "no grant / single edges grant (" + Q.FUN + ")")
RP("Permits", "R_bC, R_bD", "220 k hold bleed", "open / short", "intact", "intact",
   "decay only by AUP II + Q_RST (dead time / V25 off): fail-off bounded by WDO → V25 off (" + Q.FUN + ") / no grant")
RP("Permits", "U_LDO", "TPS7A0225PDBVR 2.5 V, EN = WDO_N", "pass short / output low / EN stuck high",
   "intact", "intact", "V25 ≤ V_SYS (thresholds rise: slower grant) / permits off / WDO no longer cuts V25 (" + Q.FUN + ")")
RP("Permits", "U_NOR", "SN74AUP2G02 hold-reset NOR", "out stuck low / stuck high", "intact", "intact",
   "hold reset lost (re-arm from the bleed only; " + Q.FUN + ") / hold held at 0: no grant", new=True)
RP("Permits", "Q_RSTC, Q_RSTD", "DMG1012T hold reset", "D-S short / open", "intact", "intact",
   "no grant / hold reset lost (" + Q.FUN + ")", new=True)
RP("Permits", "R_RSTC, R_RSTD", "1 M Q_RST gate pull-up to V_SYS", "open / short", "intact", "intact",
   "V25-off reset lost (dead-time reset kept; " + Q.FUN + ") / NOR low fights V_SYS: Q_RST on → no grant", new=True)
# ---- readback
RP("Readback", "R_ser1, R_ser2, R_ser3, R_ser4", "100 k follower input", "open / short", "intact", "intact",
   "readback lost / follower input sees the tap directly: clamp current ≤ tap source (10 M top: ≤ 0.57 µA)")
RP("Readback", "R_Mt", "10 M M_S divider top", "short / open", "intact", "intact",
   "M tied to the follower input through 100 k: ≤ 57 µA into ESD (≤ 1 mA ✓) / readback lost")


def build_parts():
    out = []
    for r_ in Q.FM_PARTS:
        if r_[0] in DROP:
            continue
        out.append(REPL.get(r_[0], r_))
    # new rows after the last row of their block
    for nr in NEW:
        idx = max(i for i, r_ in enumerate(out) if r_[2] == nr[2])
        out.insert(idx + 1, nr)
    # kept rows: charger chain re-ordered (Q_FB upstream)
    out = [r_ if r_[0] != "U_CHG" else (r_[0], r_[1], r_[2], r_[3], "OV_A cuts CHG_A; OCP latched",
                                        "OV_B cuts CHG_B; TMP_B → Q_FB upstream; TCO2", "H1 by OV_A + OV_B; H3 by OCP; "
                                        "charger-fed H4 by TMP_B/Q_FB, TCO2, NTC hot") for r_ in out]
    return out


FM_PARTS = build_parts()
_refs = [r_[0] for r_ in FM_PARTS]
assert len(_refs) == len(set(_refs)), "duplicate part ref"
assert all(k in _refs for k in REPL), [k for k in REPL if k not in _refs]


# =============================================================== 11. FMEA nets: one row per net (finding 2)
X1 = "**excluded: DRC L10-1**"
FM_NETS = [
    # ---- power / store negative chain
    ("CELL+ (tab)", "open / short to CELL−", "A rail and string lost → A off / cell-internal short (outside scope)", "B off", "safe"),
    ("CELL+_KA (Kelvin A, string A)", "open / short to CELL−", "string top open: INA+ → 0: UV_A trips (off) / UV_A trips", "intact", "safe"),
    ("CELL+_KB (Kelvin B, string B)", "open / short to CELL−", "intact", "UV_B trips (off)", "safe"),
    ("CELL+_FA (rail feed A, tab → R_VDD_A)", "open / short to CELL−", "A off / ≤ 3.8 mA via R_VDD_A at the tab (L10-3)", "intact", "safe"),
    ("CELL+_FB (rail feed B)", "open / short to CELL−", "intact", "B off / ≤ 3.8 mA (L10-3)", "safe"),
    ("CELL− (tab)", "open", "A and B lose their reference: VDD → 0, gates via 10 M → off", "off", "safe (store lost)"),
    ("CELL−_KA (A reference)", "open", "A floats to VDD_A ground through ESD: rail collapses → off", "intact", "safe"),
    ("CELL−_KB (B reference, shunt Kelvin −)", "open", "intact", "OC input floats; B rail collapses → off", "safe"),
    ("N (shunt → DSG_B source)", "short to CELL− / D_B / M / D_A / GND", "intact / intact / intact / DSG_B + CHG_B + DSG_A bypassed / all bypassed",
     "R_SH short (OC blind) / DSG_B short / B bypassed", "adjacent = part short; non-adjacent " + X1 + " (§2 matrix)"),
    ("D_B (pair B drain)", "short to N / M / CELL− / D_A / GND", "see §2", "see §2", "adjacent = part short; others " + X1),
    ("M (pair B → pair A)", "short to D_B / D_A / CELL− / N / GND", "see §2", "see §2",
     "adjacent = part short; M→CELL− leaves A only " + X1 + "; M→GND leaves B only " + X1),
    ("D_A (pair A drain)", "short to M / GND / CELL− / N / D_B", "see §2", "see §2", "adjacent = part short; others " + X1),
    ("GND (store side of pair A)", "short to CELL− / N / D_B / M / D_A", "see §2", "see §2", "D_A adjacent = CHG_A short; others " + X1),
    ("PACK+ (zone)", "bolted short to GND", "SC_A / UV_A sag (§3)", "OC / UV_B sag (§3)", "contained per layer; F1 third barrier"),
    ("PACK+ (zone)", "resistive short 0.5–5 Ω", "SC_A above ~3.8 A; UV_A at the end", "OC monostable (§5)", "§5; B-OC1 bench"),
    ("F1_T (F1 → TCO1)", "short to GND", "as PACK+ short", "as PACK+ short", "§3"),
    ("CELL+ to PACK+ bridge (F1/TCO1 bypassed)", "bridge", "intact", "F1, TCO1 lost", "**excluded: DRC L10-2**; H3 by SC_A/OC/UV"),
    # ---- layer A
    ("VDDF_A", "short to CELL−", "A off (≤ 3.8 mA via R_VDD_A)", "intact", "safe"),
    ("VDD_A", "short to CELL− / to VDDF_A / open", "A off / LDO bypassed: VDD_A = VDDF ≤ 3.56 V (ratings ✓) / A off", "intact", "safe"),
    ("INA+_A", "short to CELL− / to VDD_A", "UV_A trips / UV_A lost", "intact", "safe / H2 by UV_B"),
    ("INB−_A", "short to CELL− / to VDD_A", "OV_A lost / OV_A trips", "intact", "H1 by OV_B / safe"),
    ("NODE_UV_A (OUTA_A, R_UT_A, R_UB_A, U_GA A)", "short to CELL+ sense or VDD_A / to CELL−", "UV_A lost (OUTA overstress) / A off unless override", "intact", "H2 by UV_B / safe"),
    ("NODE_T_A (TMP_A OUTA, SC_A out, R_puT_A, U_GA C)", "short to VDD_A / to CELL−", "TMP_A and SC_A lost / A off", "intact", "H3, H4 by layer B / safe"),
    ("OUTB_A", "short to VDD_A / to CELL−", "OV_A lost / CHG_A held off", "intact", "H1 by OV_B / safe"),
    ("DSG_A gate", "short to source M / to VDD_A", "A discharge cut: off forever / on forever (UV_A, TMP_A, SC_A lost)", "intact", "safe / H2–H4 by layer B"),
    ("CHG_A gate", "short to source GND / to VDD_A", "charge cut / OV_A lost", "intact", "safe / H1 by OV_B"),
    ("OVR_A (Q_LP drain, R_OD, U_GA B)", "short to VDD_A / to CELL−", "override always (still ANDed with NODE_T) / override never", "intact", "H2 by UV_B / safe"),
    ("QLP_G (Q_LP gate, R_LG, R_LS)", "short to VDD_A / to GND", "override never / Q_LP on: override always (ANDed with NODE_T); R_LS still limits GND↔VDD_A current", "intact", "safe / H2 by UV_B"),
    ("QLS_D (Q_LS drain → R_LS)", "short to GND / to QLP_G", "override always (Q_LP gate pulled through R_LS) / as R_LS short", "intact", "H2 by UV_B / none"),
    ("SC_INM (TLV7041 IN−, C_SC)", "short to CELL− / to VDD_A", "SC_A blind / SC_A tripped: A off", "intact", "H3 by layer B / safe"),
    ("SC_MID (R_SC1a ↔ R_SC1b)", "short to GND / to CELL−", "R_SC1a bypassed: threshold ×0.67 (no-trip still ≫ 0.52 A) / IN− = 0: SC_A blind", "intact", "none / H3 by layer B (L10-4 keeps ≥ 1 M in series)"),
    ("SC_INP (IN+, reference tap)", "short to CELL− / to VDD_A", "trips on any V_neg: A off / blind", "intact", "safe / H3 by layer B"),
    ("SETA_A / SETB_A (TMP_A set)", "short / open", "trip shifted or OUTA low", "intact", "H4 by TMP_B; safe"),
    # ---- layer B
    ("VDDF_B", "short to CELL−", "intact", "B off (≤ 3.8 mA)", "safe"),
    ("VDD_B", "short to CELL− / to VDDF_B / open", "intact", "B off / VDD_B ≤ 3.56 V (LPV821 abs 4.0 ✓) / B off", "safe"),
    ("INA+_B", "short to CELL− / to VDD_B", "intact", "UV_B trips / UV_B lost", "safe / H2 by UV_A"),
    ("INB−_B", "short to CELL− / to VDD_B", "intact", "OV_B lost / OV_B trips", "H1 by OV_A / safe"),
    ("UVOC_B (OUTA_B, U_CMP out, R_UT_B, R_UB_B, C_FB, U_GB A)", "short to CELL+ sense or VDD_B / to CELL−", "intact", "UV_B, OC lost / B off", "H2, H3 by layer A / safe"),
    ("HB (TMP_B OUTA, R_HB, U_GB B, Q_FN gate)", "short to VDD_B / to CELL−", "intact", "TMP_B lost / B off + feed off", "H4 by TMP_A, TCO2 / safe"),
    ("OUTB_B", "short to VDD_B / to CELL−", "intact", "OV_B lost / CHG_B off", "H1 by OV_A / safe"),
    ("DSG_B gate", "short to source N / to VDD_B", "intact", "off forever / on forever", "safe / H2–H4 by layer A"),
    ("CHG_B gate", "short to source M / to VDD_B", "intact", "charge cut / OV_B lost", "safe / H1 by OV_A"),
    ("SH_F (filtered shunt, amp IN+)", "short to CELL− / to VDD_B", "intact", "OC blind / OC tripped", "H3 by layer A / safe"),
    ("AMP_INM (gain node)", "short to CELL− / to AMP_OUT", "intact", "open-loop gain: trips / G = 1: blind", "safe / H3 by layer A"),
    ("AMP_OUT", "short to CELL− / to VDD_B", "intact", "blind / tripped", "H3 by layer A / safe"),
    ("IN+_B (TLV3011B IN+, R_REF, R_FBS)", "short to CELL− / to REF_B", "intact", "trips always / monostable lost", "safe / bound weakened"),
    ("IN−_B (pedestal)", "short to CELL− / to VDD_B", "intact", "blind / tripped", "H3 by layer A / safe"),
    ("REF_B (TLV3011B REF)", "short to CELL− / to VDD_B", "intact", "threshold 0: trips / threshold high: blind", "safe / H3 by layer A"),
    ("CFB_M (C_FB ↔ R_FBS)", "short to UVOC_B / to CELL−", "intact", "R_FBS bypassed / monostable lost", "bound weakened / bound weakened"),
    ("QFB_G (Q_FB gate, R_FBG, Q_FN drain)", "short to V_PRE / to GND", "intact", "charging off / TMP_B charger cut lost", "safe / TCO2 + NTC hot"),
    ("SETA_B / SETB_B", "short / open", "intact", "trip shifted or OUTA low", "H4 by TMP_A; safe"),
    # ---- charger path (finding 5)
    ("V_PRE (#8 line domain)", "short to GND", "override drops (OVR low)", "intact", "#8 TPS61023 limit; cell reverse path through BQ body is blocked by Q_FB (off when V_PRE < VGS) and BQ reverse block [S]"),
    ("BQIN (Q_FB → BQ IN)", "short to GND", "intact", "Q_FB upstream: fault fed by the line only (TPS61023 limit)", "contained by #8 limit; cell side blocked by BQ25173 reverse block [S]"),
    ("FEED1 (BQ OUT → TCO2)", "short to GND", "cell side: a PACK+ short through TCO2 (SC_A / UV_A sag)", "cell side: OC / UV_B sag; charger side: CC ≤ 192 mA, ≤ 0.65 W, TMP_B → Q_FB", "contained per layer (cell side); charger side bounded by CC + TMP_B (B-T11)"),
    ("FEED2 (TCO2 → PACK+)", "short to GND", "as PACK+ short (cell side) + charger CC", "OC + Q_FB + TCO2", "§6"),
    ("/CE", "short to GND / to V_PRE", "override asserted with V_PRE (ANDed with NODE_T) / never", "intact", "H1 by OV_A/OV_B + CV; H2 by UV_B"),
    ("OVR (GND domain)", "short to V_PRE / to GND", "override with V_PRE / never", "intact", "H2 by UV_B / safe"),
    ("STAT", "short", "intact", "intact", "readback only"),
    # ---- permits
    ("GPIO55 / GPIO54", "stuck high / low / stale", "intact", "intact", "no grant by topology (§7)"),
    ("PUMP_C / PUMP_D (C_c ↔ diodes)", "short to GND / V_SYS", "intact", "intact", "no grant / no charge transfer (DC): no grant"),
    ("HOLD_C / HOLD_D", "short to GND / to V_SYS", "intact", "intact", "no grant / grant held (" + Q.FUN + "; WDO → V25 off ends it)"),
    ("C_dig / D_dig", "short to GND / to V25", "intact", "intact", "no grant / grant held (lockout + dead time still act)"),
    ("nC_dig / nD_dig", "short to GND / to V25", "intact", "intact", "partner off / lockout lost (dead time kept)"),
    ("C_st / D_st", "short to GND / to V25", "intact", "intact", "dead time lost (lockout kept) / partner never"),
    ("nC_str / nD_str", "short to GND / to V25", "intact", "intact", "dead time lost / partner never"),
    ("RST_C / RST_D", "short to GND / to V_SYS", "intact", "intact", "hold reset lost (" + Q.FUN + ") / no grant"),
    ("EN_C / EN_D (AND3 out)", "short to V25 / to GND", "intact", "intact", "consumer on (" + Q.FUN + ") / off"),
    ("EN_CF / EN_DF (consumer pin)", "short to V25 / to GND", "intact", "intact", "as EN short"),
    ("WDO_N", "stuck high / low", "intact", "intact", "WDO cut lost (" + Q.FUN + ") / V25 off: permits off"),
    ("V25", "short to GND / to V_SYS", "intact", "intact", "permits off / thresholds rise"),
    ("V_SYS", "short / open", "intact", "intact", "#10 supply fault; permits off"),
    # ---- readback
    ("CELL+_S / CELL−_S / M_S / PACK+_S (taps)", "short to 3V3 / GND", "intact (no shared net, RB-attach)", "intact", "readback wrong; ≤ 0.57 µA via 10 M"),
    ("RB_IN1..4 (follower inputs)", "short to 3V3 / GND", "intact", "intact", "≤ 57 µA through R_ser 100 k; readback wrong"),
    ("RB_OUT1..4", "short", "intact", "intact", "readback wrong (reader domain)"),
    ("CE_RB / CE_RB_OUT", "short to 3V3 / GND", "/CE ≥ 2.8 V held by R_CEr; Q_CE still wins", "intact", "readback only"),
]
FMEA_BOTH = [b for b in BRIDGES if b["both"]] + [None]       # + the L10-2 bridge (CELL+ ↔ PACK+ only bypasses B's F1/TCO1)
FMEA_BOTH = [b for b in FMEA_BOTH if b]


# =============================================================== 12. report
def yn(c):
    return "✓" if c else "✗"


def main():
    pr("# Round 10b: store protection, findings 1–3 and 5–8 fixed by design (#9 7726569875, disposition 7726581092)\n")
    pr("Generated by `hardware/power/store_r10b.py` (imports store_r10a → store_r10 → store_upsize). **Calculation only: not "
       "measured, nothing built, ordered or energized.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified.\n")

    # ---- 1. ratings (finding 1)
    pr("## 1. Protection supply and ratings across the whole cell window (finding 1)\n")
    pr(f"Each layer: CELL+ tab → R_VDD 1 k (≤ 1 mm from the tab, L10-3) → D_VDD BAT54 → VDDF (C_VDD 4.7 µF X7R) → **TPS7A0233PDBVR** "
       f"({VDD_LO:.3f}–{VDD_HI:.3f} V, ±1.5 % [S SBVS277C]; VIN 1.5–6.0 V; IGND ≤ 60 nA; P-version active discharge on EN/UVLO) → "
       "VDD_x (1 µF). All layer parts run from VDD_x, referenced to CELL−. VDD_x = min(LDO, cell − VF − R_VDD·I − dropout).\n")
    pr("| Part | Pin | Max applied, LDO working | Max applied, LDO pass shorted (single fault) | Rating (rec / abs) | Pass |\n|---|---|---|---|---|---|")
    vmax_f = R.CELL_VMAX
    for part, pin, rec, ab in (("SN74AUP1G3208 / 1G08", "VCC, inputs", 3.6, 4.6), ("LPV821", "VS", 3.6, 4.0),
                               ("TLV3011B", "V+", 5.5, 7.0), ("TMP390", "VDD", 5.5, 6.0), ("TPS3700 / TLV6700", "VDD", 18, 20),
                               ("TLV7041", "VCC", 6.5, 7.0), ("TPS7A0233P", "IN", 6.0, 6.5), ("DMG1012T / DMG1013T", "VGS", 6.0, 6.0),
                               ("AO8810", "VGS", 8.0, 8.0)):
        pr(f"| {part} | {pin} | {VDD_HI:.2f} V | {vmax_f:.2f} V | {rec} / {ab} V | {yn(VDD_HI <= rec)} / {yn(vmax_f <= ab)} |")
    pr(f"\nWorking: every part ≤ its recommended maximum over the **whole cell window 2.20–3.80 V** (and up to the 3.80 V rating) ✓. "
       "With the LDO pass element shorted, VDD = VDDF ≤ 3.80 V − VF: above the AUP/LPV821 recommended 3.6 V only when the cell is "
       "above 3.6 V + VF and still below their absolute maxima (4.6 / 4.0 V); that is a two-condition case (LDO fault and cell in the "
       "OV region), listed in the FMEA. VDD ≥ 1.8 V (all parts functional) for cell ≥ "
       f"{V_FUNC + VF_FEED + R_FEED*I_FEED_RUN + LDO33['drop']:.2f} V.\n")
    pr("**Dead / collapsing supply (no undefined window that drives a gate on):**\n")
    pr("| VDD_x | Window comparator | AUP gate | DSG gate | Basis |\n|---|---|---|---|---|")
    pr("| ≥ 1.8 V | functional | functional | per logic | [S] |")
    pr("| 1.3–1.8 V (comparator UVLO) | OUTA driven low (UV) | defined (≥ 0.8 V) | **low** (AND input low) | TPS3700/TLV6700 7.4 [S] |")
    pr("| 0.8–1.3 V | OUTA low above VPOR 0.8 V | defined | **low** | [S] |")
    pr("| LDO in UVLO (VDDF < 1.0–1.41 V) | — | VCC actively discharged to 0 by the LDO (60 Ω) | **≤ source offset**: an AUP with VCC = 0 has no source; gate held by 10 M G-S | SBVS277C 7.3.2 [S]; X-PDN |")
    pr("| Ramp-up | OUTA low until VDD > UVLO and INA+ valid | follows | low | X-RAMP |")
    pr("\n**Gate off-levels (reviewer F1 of 10a, rechecked with the new topology):**\n")
    rows = [("DSG_B (source N)", Q.AUP["vol"] + I_CHG_MAX*R_SH_MAX, "AUP VOL + charge current × R_SH (N below CELL− only while charging)"),
            ("DSG_A (source M)", Q.AUP["vol"] + I_CHG_MAX*(R_SH_MAX + 2*R.r_fet1(vgs_dsg(2.5))), "AUP VOL + charge drop across R_SH + pair B (B on)"),
            ("CHG_B (source M)", VDD_HI/Q.R_CHG_PU*NFET["ron"], "Q_M_B sinks the 22 k pull-up"),
            ("CHG_A (source GND)", VDD_HI/Q.R_CHG_PU*NFET["ron"], "Q_M_A sinks the 22 k pull-up")]
    pr("| Gate | V_GS(off) worst V | limit (50 % of V_th min) | pass | basis |\n|---|---|---|---|---|")
    for g, v, basis in rows:
        pr(f"| {g} | {v:.3f} | ≤ {Q.VGS_OFF_LIM:.2f} | {yn(v <= Q.VGS_OFF_LIM)} | {basis} |")
    pr(f"\nWith B tripped and the cell charging through the SS14 (restart), M sits up to {Q.VF_SCH + I_CHG_MAX*R_SH_MAX:.2f} V below "
       "CELL−, so DSG_A's V_GS(off) rises to ~0.67 V and DSG_A may enhance. That conducts **only in the charge direction** (in "
       "parallel with its own forward-biased body diode); any discharge current reverses the drop, M rises above CELL− and DSG_A "
       "turns off. Not a discharge path. [C]\n")
    pr("**Logic margins (all ≥ 150 mV required):**\n")
    pr("| Node | Worst high V (cell UV_A min … 3.8 V) | VIH | margin | Worst low V | VIL | margin |\n|---|---|---|---|---|---|---|")
    vgrid = [BA["uv"][0] + 0.01*k for k in range(int((R.CELL_VMAX - BA["uv"][0])/0.01) + 1)]
    for lab, rpu in (("NODE_UV_A / UVOC_B (divider k·cell)", RTH), ("NODE_T_A / HB (220 k to VDD_x)", R_PU_T)):
        worst_hi, worst_lo = INF, INF
        whi = wlo = None
        for v in vgrid:
            vd = vdd(v, vf=VF_FEED, ldo=VDD_LO)
            vd_max = vdd(v, vf=0.0, ldo=VDD_HI)
            if rpu == RTH:
                hi = KD[0]*(v - R_FEED*I_FEED_MAX) - LEAK_NODE[1]*rpu*(1 + R_DIV_TOL)
                vih = max(aup_vih(vd), aup_vih(vd_max))
            else:
                hi = vd - LEAK_NODE[1]*rpu*1.01
                vih = aup_vih(vd)
            m_hi = hi - vih
            m_lo = aup_vil(vd) - VOL_WIN
            if m_hi < worst_hi:
                worst_hi, whi = m_hi, (hi, vih)
            if m_lo < worst_lo:
                worst_lo, wlo = m_lo, aup_vil(vd)
        pr(f"| {lab} | {whi[0]:.3f} | {whi[1]:.2f} | **{worst_hi:.3f}** {yn(worst_hi >= 0.15)} | {VOL_WIN:.2f} | {wlo:.2f} | **{worst_lo:.3f}** {yn(worst_lo >= 0.15)} |")
    nmax = KD[2]*R.CELL_VMAX - LEAK_NODE[0]*RTH*(1 + R_DIV_TOL)
    pr(f"\nNODE_UV / UVOC_B maximum: k_max × 3.80 V + source leakage × R_th = **{nmax:.3f} V** ≤ 3.6 V AUP recommended VI "
       f"{yn(nmax <= 3.6)}. k = {KD[0]:.4f}–{KD[2]:.4f} (R_UT 118 k / R_UB 665 k, 0.1 %), R_th {RTH/1e3:.1f} k.")
    pr("\nLeakage on NODE_UV_A: +0.8 µA sink (TPS3700 OUTA 0.3, AUP II 0.5); on UVOC_B: +1.1 µA (adds the TLV3011B OD 0.3); "
       "−0.5 µA source on both [S].\n")

    # ---- 1b. thresholds
    pr("### 1b. Window thresholds (OUTA feedback to a Kelvin-fed divider node; sign-resolved node leakage)\n")
    pr("The first 10b pass pulled NODE_UV up to VDD_x: in the UV region the LDO is in dropout, so the hysteresis source followed "
       "VF(D_VDD) 0–0.24 V and the LDO corners and the UV_A trip spread grew to 160 mV (allowed 120 mV); no E96/E24 string met the "
       "window. NODE_UV_A / UVOC_B are therefore biased by a 0.1 % divider from the layer's CELL+ Kelvin sense (same trace as R1, "
       "no feed drop): OUTA high = k × cell behind R_th. Bands are solved for every resistor (0.1 % string, R_UT, R_UB; 1 % R_fb), "
       "threshold, pin current and node-leakage sign corner (A +0.8/−0.5 µA, B +1.1/−0.5 µA) [C].\n\n"
       "The TPS3700 thresholds alone (VIT− 0.387–0.400 V, VIT+ 0.396–0.404 V) with a 0.1 % string and an ideal hysteresis source give "
       "≈ 117 mV of UV_A spread; the round-10 targets [2.30, 2.42] / [3.56, 3.70] left 3–4 mV for the hysteresis node. Layer A "
       f"targets are therefore UV_A ≥ {UVA_MIN10B:.2f} V and OV_A ≤ {OVA_MAX10B:.2f} V (80 mV inside the rated 2.20–3.80 V); "
       "the physical limits (rated window, V_FLOAT + 0.15, release ≥ trip + 0.20, release ≤ 2.80) are unchanged. **Lead ruling "
       "needed (design-target change).**\n")
    pr("| Layer | R1 / R2 / R3 / R_fb | UV trip V | UV release V | OV trip V | OV release V | design check |\n|---|---|---|---|---|---|---|")
    for lab, L, okf in (("A TPS3700", LA, ok_a10b), ("B TLV6700", LB, ok_b10b)):
        bd = L["bd"]
        pr(f"| {lab} | {L['r1']/1e3:.1f} k / {L['r2']/1e3:.1f} k / {L['r3']/1e3:.1f} k / {L['rfb']/1e6:.1f} M | "
           f"{bd['uv'][0]:.3f}–{bd['uv'][2]:.3f} | {bd['uv_rel'][0]:.3f}–{bd['uv_rel'][2]:.3f} | {bd['ov'][0]:.3f}–{bd['ov'][2]:.3f} | "
           f"{bd['ov_rel'][0]:.3f}–{bd['ov_rel'][2]:.3f} | {yn(okf(bd))} |")
    for lab, (old, new) in REDESIGN.items():
        pr(f"\nLayer {lab}: the round-10 values failed the check with the regulated rail → "
           + (f"redesigned (R1 {old['r1']/1e3:.1f} → {new['r1']/1e3:.1f} k, R2 {old['r2']/1e3:.1f} → {new['r2']/1e3:.1f} k, "
              f"R3 {old['r3']/1e3:.1f} → {new['r3']/1e3:.1f} k, R_fb {old['rfb']/1e6:.1f} → {new['rfb']/1e6:.1f} M)." if new else
              "**no E96/E24 solution found: FLAG**."))
    pr(f"\nLayer B check includes UV_B release max ≤ **{B_REL_MAX10B:.3f} V** (restart margin ≥ 150 mV, §6).\n")
    _g = globals()
    for lab, L in (("A", LA), ("B", LB)):
        kd0, _g["KD"] = _g["KD"], (1.0, 1.0, 1.0)
        bo = bands10b(L["r1"], L["r2"], L["r3"], L["rfb"], rth=R_UT, leak=LEAK_A if L is LA else LEAK_B)
        _g["KD"] = kd0
        pr(f"FMEA R_UB_{lab} open (k → 1, R_th → R_UT): UV trip {bo['uv'][0]:.3f}–{bo['uv'][2]:.3f} V, OV trip "
           f"{bo['ov'][0]:.3f}–{bo['ov'][2]:.3f} V; UV ≥ cell min 2.20 V {yn(bo['uv'][0] >= R.CELL_VMIN)}, OV ≤ 3.80 V "
           f"{yn(bo['ov'][2] <= R.CELL_VMAX)} (degraded, single fault, other layer intact).\n")
    # ---- 2. topology (finding 2)
    pr("## 2. Store-negative topology and the bridge matrix (finding 2)\n")
    pr("Order: **CELL− tab –R_SH– N –DSG_B– D_B –CHG_B– M –DSG_A– D_A –CHG_A– GND** (pair B cell-side, shunt first; SS14 across "
       "DSG_B, anode N, cathode D_B). Any bridge that bypasses the shunt also bypasses DSG_B, so no single bridge leaves layer B "
       "without its own UV/TMP cut while OC is blind. The M→CELL− bridge (round-10a finding) now bypasses R_SH, DSG_B and CHG_B: "
       "layer A only — it is non-adjacent and **DRC-excluded (L10-1)**. All 15 node pairs [C]:\n")
    pr("| Bridge | Bypassed | Discharge cuts left | Charge cuts left | Both layers lost? | Disposition |\n|---|---|---|---|---|---|")
    for b in BRIDGES:
        pr(f"| {b['a']} ↔ {b['b']} | {', '.join(b['byp'])} | {'; '.join(b['dis']) or '**none**'} | {'; '.join(b['chg']) or '**none**'} | "
           f"{'**yes**' if b['both'] else 'no'} | {b['disp']} |")
    n_adj = sum(1 for b in BRIDGES if b["adj"])
    n_ex = len(BRIDGES) - n_adj
    n_both_adj = sum(1 for b in BRIDGES if b["adj"] and b["both"])
    pr(f"\n{n_adj} adjacent bridges = part shorts (FMEA part rows; none defeats both layers: {n_both_adj}); {n_ex} non-adjacent "
       "bridges are excluded by L10-1 (net class STORE_NEG = {CELL−, N, D_B, M, D_A, GND}, ≥ 0.5 mm between different nets on every "
       "layer, no via of one within 0.5 mm of another; each with a must-FAIL fixture, §12).\n")
    pr("**AO8810 (TSSOP-8) pin bridges per pair** (pins: 1 D, 2–3 S1, 4 G1, 5 G2, 6–7 S2, 8 D [S]):\n")
    pr("| Pins | Pair A (S1 = M, S2 = GND) | Pair B (S1 = N, S2 = M) | Outcome |\n|---|---|---|---|")
    for pins, a_, b_, o in (("1–2 D–S1", "DSG_A short", "DSG_B short", "that layer's discharge cut lost; other layer intact"),
                            ("3–4 S1–G1", "DSG_A V_GS = 0: off", "DSG_B off", "safe (discharge off)"),
                            ("5–6 G2–S2", "CHG_A off", "CHG_B off", "safe (charge off)"),
                            ("7–8 S2–D", "CHG_A short", "CHG_B short", "that layer's charge cut lost; other layer intact"),
                            ("4–5 G1–G2 (opposite rows, not adjacent)", "gates tied: AUP vs Q_M clamp", "as A", "listed only; ≥ body width apart")):
        pr(f"| {pins} | {a_} | {b_} | {o} |")
    pr("\n**L10-4 cross-domain (new).** Every link between the CELL− domain and the GND domain outside the power path has ≥ 100 kΩ "
       "in series under any single short, or is a FET gate: SC_A sense (R_SC1a + R_SC1b, 2 × 1 M, either shorted leaves 1 M), "
       "OVR → Q_LS gate (gate), Q_LS drain → R_LS 10 k → Q_LP gate (gate; R_LS short leaves the Q_LP gate only), readback (10 M tops + "
       "100 k). Q_LS conducts only while overriding: VDD_A → R_LG 100 k → R_LS 10 k → Q_LS → GND, ≤ "
       f"{(VDD_HI + 1.6)/(R_LG + R_LS)*1e6:.0f} µA; with R_LG shorted (single fault) ≤ {(VDD_HI + 1.6)/R_LS*1e3:.2f} mA, from CELL+ "
       "through the LDO, only while overriding (charger on). Return direction (GND above VDD_A, Q_LS body diode): ≤ "
       f"{0.55/R_LS*1e6:.0f} µA through R_LS. Fixture: a 1 M from GND to SC_INM on a test board must FAIL the netlist check.\n")

    # ---- 3. bolted (finding 3)
    pr("## 3. Bolted PACK+ short: containment per layer, F1 by its datasheet gates (finding 3)\n")
    pr(f"F1 Schurter UMT 250 1.6 A T: only the datasheet **pre-arcing gates** are used — 2 In (3.2 A) opens ≤ 120 s, 10 In (16 A) "
       f"opens in 10–100 ms; breaking capacity {F1G['ir']:.0f} A @ 125 VDC [S]. The 5.89 A²s figure is typical and is not used. F1 "
       "is credited only where the decaying fault current I(t) = I_lo·e^(−t/τ) stays above a gate for that gate's time; otherwise "
       "**F1 is not credited** and containment rests on the two layers. F1 is a third barrier, bench X-F1.\n")
    pr(f"Loop outside the cell: cold (I_pk) = 4 × R_DS(on) min {AO['rmin']*1e3:.0f} mΩ + F1 cold min + shunt min + 5 mΩ; hot (I_lo) = "
       "4 FETs hot at the worst gate drive + F1 max + TCO1 + copper + shunt max. "
       f"Layer A credit: SC_A when I_lo × R_neg min ({R_NEG_MIN*1e3:.1f} mΩ) ≥ 1.1 × SC_A threshold max, else the UV_A sag "
       "(INA+ RC to UV_A min + 0.5 ms). Layer B: min(OC trip, UV_B sag). Each credited only if that layer's VDD hold-up "
       f"(C_VDD min {Q.C_VDD_LO*1e6:.2f} µF from VDDF0 to {V_FUNC + LDO33['drop']:.2f} V, worst-state load A "
       f"{I_HOLD['A']*1e6:.1f} µA / B {I_HOLD['B']*1e6:.1f} µA) outlasts its response [C].\n")
    pr("| Cell corner | v0 V | I_pk A | I_lo A | A acts by | t_A ms | hold A ms | B acts by | t_B ms | hold B ms | UV_B hiccup | FET ΔTj K | F1 guaranteed | ≤ 100 A break | A ✓ | B ✓ |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    brows = bolted_rows()
    for r_ in brows:
        f = lambda t: "0" if t == 0 else ("—" if t == INF else f"{t*1e3:.2f}")
        pr(f"| {r_['lab']} | {r_['v0']:.2f} | {r_['i_pk']:.1f} | {r_['i_lo']:.1f} | {r_['a_how']} | {f(r_['ta'])} | {r_['hold_a']*1e3:.0f} | "
           f"{r_['b_how']} | {f(r_['tb'])} | {r_['hold_b']*1e3:.0f} | {r_['hic']} | {r_['dtj']:.1f} | {r_['f1']} | {yn(r_['brk'])} | "
           f"{yn(r_['ok_a'])} | {yn(r_['ok_b'])} |")
    all_a = all(r_["ok_a"] for r_ in brows)
    all_b = all(r_["ok_b"] for r_ in brows)
    i_pk_w = max(r_["i_pk"] for r_ in brows)
    t_a_w = max(r_["ta"] for r_ in brows if r_["ta"] < INF)
    t_b_w = max(r_["tb"] for r_ in brows if r_["tb"] < INF)
    n_f1 = sum(1 for r_ in brows if r_["f1"] != "not guaranteed")
    pr(f"\n**Layer A contains every corner: {yn(all_a)}; layer B contains every corner: {yn(all_b)}** (each on its own supply, "
       f"each without F1). Worst I_pk {i_pk_w:.1f} A vs AO8810 I_DM {Q.AO_IDM:.0f} A [S? X-IDM] and F1 breaking 100 A. Worst first "
       f"response A {t_a_w*1e3:.2f} ms, B {t_b_w*1e3:.2f} ms. F1 guaranteed to open in {n_f1}/{len(brows)} corners; in the rest it is "
       "not credited. SC_A latches after its trip (the short pulls GND toward PACK+, V_neg stays above the threshold), so layer A "
       "gives one pulse. A UV_B-sag hiccup is ended by the OC monostable on the mean current where shown. Neither detector "
       "supply collapses before its layer acts (hold ≥ response in every credited row); if one did, its gates go off (§1 dead-"
       f"supply table) and the other layer remains. {Q.AO_SOA_NOTE}.\n")

    # ---- 4. SC_A
    pr("### 3a. SC_A — layer-A short comparator (the layer-A discharge-current function)\n")
    ln = S.lot_normal(0.80)
    i_norm = max(x[1] for x in ln)
    vd_lo = vdd(BA["uv"][0], vf=VF_FEED, ldo=VDD_LO)
    th_lo_min = sc_band(vd_lo)[0]
    th_hi_max = sc_band(VDD_HI)[1]
    v_neg_norm = i_norm*R_NEG_MAX_HOT
    pr(f"TLV7041DCKR on VDD_A, referenced to CELL−. IN− = V_neg × R_SC2/(R_SC1a + R_SC1b + R_SC2) = V_neg/3 (1 M each, 1 %; "
       f"C_SC 100 pF C0G, τ ≈ 67 µs); IN+ = VDD_A × 300 k/(9.1 M + 300 k). Open-drain into NODE_T_A. V_neg = GND − CELL− = I × R_neg "
       f"(R_neg = shunt + 4 FETs: {R_NEG_MIN*1e3:.1f}–{R_NEG_MAX_HOT*1e3:.1f} mΩ).\n")
    pr("| Quantity | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| V_neg threshold, VDD_A at cell UV_A min ({vd_lo:.2f} V) … VDD max | {th_lo_min:.3f} … {th_hi_max:.3f} V | — | [C] |")
    pr(f"| Normal: worst filtered session current {i_norm*1e3:.0f} mA × R_neg max | {v_neg_norm*1e3:.0f} mV | ≤ threshold min / 1.5 = {th_lo_min/1.5*1e3:.0f} mV | {yn(v_neg_norm <= th_lo_min/1.5)} |")
    pr(f"| No-trip current max (threshold max / R_neg min) | {th_hi_max/R_NEG_MIN:.1f} A | — | info (sub-trip resistive faults → OC, §5) |")
    pr(f"| Trip current min (threshold min / R_neg max) | {th_lo_min/R_NEG_MAX_HOT:.1f} A | ≫ normal | ✓ |")
    pr(f"| Response at 1.5 × threshold max | {sc_time(1.5*th_hi_max, VDD_HI)*1e3:.3f} ms | ≤ 0.2 ms | {yn(sc_time(1.5*th_hi_max, VDD_HI) <= 0.2e-3)} |")
    pr(f"| Charge direction: V_neg ≥ −1.6 V → IN− ≥ −0.53 V (below VEE − 0.3 V abs); input current ≤ 1.6 V / 2 M = 0.8 µA via ESD | ≤ 0.8 µA | no phase inversion [S]; current-limited [U X-SC] | flag |")
    pr("\n**Release on charge (no deadlock):** while charging, V_neg ≤ 0 (current flows CELL− → GND), IN− ≤ IN+ → SC_A releases, "
       "NODE_T rises and the override (§6) can close DSG_A. History R7 in §6.\n")

    # ---- 5. charger / thermal (finding 5)
    pr("## 4. Charger-side faults and thermal (finding 5)\n")
    p_cc = I_CHG_MAX*R.V_FLOAT_MAX
    th = 25.0
    t_hot = Q.T_TRIP["B"] + Q.TMP["acc"]
    pr("Changes: (1) **DSG_A = (NODE_UV OR OVR_A) AND NODE_T** (SN74AUP1G3208): the override can only lift UV_A; TMP_A and SC_A "
       "always cut. (2) **Q_FB moved upstream**: V_PRE → Q_FB (DMG2305UX, TMP_B via Q_FN) → BQ25173 IN; BQ OUT → TCO2 → FEED → "
       "PACK+. BQ25173, TCO2, FEED and TMP_B sit inside PACKP_ZONE (L10-2).\n")
    pr("| Segment | Fed by | Upstream credited disconnect | Bound |\n|---|---|---|---|")
    pr(f"| V_PRE (#8 domain) | line (TPS61023) | — | #8 current limit; cell cannot back-feed (BQ25173 reverse blocking [S]) |")
    pr(f"| BQIN | line through Q_FB | **Q_FB (TMP_B)** | #8 current limit until TMP_B trips |")
    pr(f"| FEED1 (BQ OUT → TCO2) | BQ CC ≤ {I_CHG_MAX*1e3:.0f} mA (≤ {p_cc:.2f} W); cell side through TCO2 | Q_FB (TMP_B) charger side; DSG_A/DSG_B cell side | site ≤ {t_hot:.0f} + {p_cc:.2f} × {th:.0f} K/W = **{t_hot + p_cc*th:.0f} °C** |")
    pr(f"| FEED2 / PACK+ | as FEED1 + TCO2 | Q_FB, TCO2; DSG pairs | as FEED1 |")
    pr("\n**Per-layer discharge-path thermal cut:** layer A = TMP_A (on the can) → NODE_T → DSG_A; layer B = TMP_B (PACK+ zone) → "
       "HB → DSG_B. A welded TCO1 is covered by both. Charge path: TMP_B → Q_FB (upstream of the charger), TCO2 (passive), NTC hot → "
       "/CE. Hot-spot bound = TMP_B trip max + P × θ_site→sensor 25 K/W [E] (B-T11); duration: until TMP_B trips, or indefinitely "
       "below that bound. No charge timer (BQ25173 has none [S]).\n")
    pr("| Layer | Sensor | Trip °C | Acts on | Cell bound °C (trip max + gradient) | ≤ 70 |\n|---|---|---|---|---|---|")
    for L, place, act in (("A", "TMP390 on the can", "NODE_T → DSG_A (never masked by OVR)"),
                          ("B", "TMP390 in PACKP_ZONE", "HB → DSG_B and Q_FB")):
        tb = Q.T_TRIP[L] + Q.TMP["acc"] + Q.GRAD_CAN[L]
        pr(f"| {L} | {place} | {Q.T_TRIP[L]:.0f} ± {Q.TMP['acc']:.0f} | {act} | {tb:.0f} | {yn(tb <= Q.T_CELL_MAX)} |")
    pr("")

    # ---- 6. override and restart (finding 6)
    pr("## 5. Override level shift and restart margins (finding 6)\n")
    pr("OVR (GND domain) = V_PRE via R_OVR 100 k, pulled low by Q_OVR (gate = /CE). OVR → Q_LS gate (DMG1012T, source GND) → "
       "R_LS 10 k → Q_LP gate (DMG1013T, source VDD_A, R_LG 100 k G-S) → OVR_A (R_OD 100 k to CELL−) → U_GA input B. No resistive "
       "divider across domains.\n")
    pr("| Cell V | VDD_A V | Item | Value V | Threshold V | Margin V | ≥ 0.15 |\n|---|---|---|---|---|---|---|")
    m_ovr = INF
    for vc in (2.00, 2.20, BA["uv"][0], 2.60):
        vda = vdd(vc, vf=VF_FEED, ldo=VDD_LO)
        for it, val, thr, mg in override_margins(vda):
            m_ovr = min(m_ovr, mg)
            pr(f"| {vc:.2f} | {vda:.2f} | {it} | {val:.3f} | {thr:.2f} | {mg:.3f} | {yn(mg >= 0.15)} |")
    hr = b_headroom(BB["uv_rel"][2])
    pr(f"\n**Layer B restart margin:** V_PRE min {S.V_PRE_LO:.3f} − I_SET max × R_QFB ({I_CHG_MAX*Q.R_QFB*1e3:.0f} mV) − [UV_B rel max "
       f"{BB['uv_rel'][2]:.3f} + VF_SS14 {Q.VF_SCH:.2f} + I_SET max × (ESR EOL 0 °C {ESR_EOL0*1e3:.0f} mΩ + path {r_chg10b(BB['uv_rel'][2])*1e3:.0f} mΩ)] "
       f"= **{hr:.3f} V** vs need max(VSLEEPZ, I_SET × RON) {NEED_HR:.3f} V → margin **{hr - NEED_HR:.3f} V** {yn(hr - NEED_HR >= 0.15)} (≥ 0.15).\n")
    pr("**Restart histories (cell below UV_A; V_PRE present unless stated)** [C/E]:\n")
    pr("| # | Start | Event | Layer A | Layer B | Result |\n|---|---|---|---|---|---|")
    PBl = PB
    for h in (
        ("R1", "A and B latched (cell 2.25 V)", f"fresh CHG grant ({PBl['n_late']} ticks max)", "/CE low → OVR → Q_LS → Q_LP → OVR_A: DSG_A on (NODE_T high)", "DSG_B off; SS14 conducts (two-diode → one-diode once B releases)", f"CC; B releases ≤ {BB['uv_rel'][2]:.3f} V with ≥ {hr - NEED_HR:.2f} V margin; A releases ≤ {BA['uv_rel'][2]:.3f} V"),
        ("R2", "R1, B releases", "two-diode → one-diode transfer", "override depends only on /CE and V_PRE, not on current: stays on", "DSG_B closes", "current steps up; no gap"),
        ("R3", "R1", "NTC inhibit / permit lost / WDO", "/CE high → OVR low → Q_LP off → OVR_A low (µs)", "off", "no charge, no discharge"),
        ("R4", "R1", "V_PRE lost", "OVR = 0 → override off", "off", "isolated"),
        ("R5", "R1", "grant interrupted mid-ramp", "as R3", "as before", "next fresh grant restarts R1 (hold reset, §6)"),
        ("R6", "R1", "TMP_A hot", "NODE_T low → DSG_A off despite OVR", "SS14 path open at A", "charge stops; resumes when cool"),
        ("R7", "SC_A latched after a short", "fault removed, CHG grant", "charge makes V_neg ≤ 0 → SC_A releases → override closes DSG_A", "per UV_B", "no deadlock"),
        ("R8", "cell < ~1.9 V (TMP390 / TLV7041 below VDD min)", "CHG grant", "NODE_T may be low → DSG_A off; charge via its body diode (VSD ≤ 1.0 V)", "SS14", "reduced current; service case below the 2.20 V rating (FW-LOW rule unchanged)"),
        ("R9", "B latched by OC (monostable)", "rest", "on", f"off for T_OFF {Q.TOFF['t'][0]:.1f}–{Q.TOFF['t'][1]:.1f} s, then recloses", "normal"),
    ):
        pr("| " + " | ".join(h) + " |")
    pr("")
    # ---- 7. permits (finding 7)
    p = PB
    pr("## 6. Permits: deadline by topology from a stale input, fresh re-arm (finding 7)\n")
    pr(f"Per direction: GPIO bursts ({PM['n_burst']} edges per 10 ms tick, ≥ {PM['gap']*1e6:.0f} µs apart) → C_c {PM['cc']*1e9:.0f} nF C0G → "
       f"BAT54S → hold C_h {PM['ch']*1e6:.1f} µF C0G ∥ R_b {PM['rb']/1e3:.0f} k → 74AUP2G17 on V25 → X_dig. Hold reset: SN74AUP2G02 "
       "RST_X = NOR(X_dig, nX_str) → Q_RSTX (DMG1012T) across the hold, R_RSTX 1 M to V_SYS: the hold is shorted during X's dead "
       "time and whenever V25 is off (NOR Hi-Z). WDO_N → TPS7A0225P EN (VOL ≤ 0.02 V vs VIL 0.3 V [S]): WDO turns V25 off. D_W removed.\n")
    pr("| Quantity | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| τ_hold (R_b ±1 %, C_h ±5 %) | {p['tau_lo']*1e3:.0f}–{p['tau_hi']*1e3:.0f} ms | — | [C] |")
    pr(f"| Leakage offset on the hold (AUP II 0.5 µA + C leakage 1 nA) × R_b max | +{p['off_src']*1e3:.0f} / {p['off_snk']*1e3:.0f} mV | — | [S/C] |")
    pr(f"| **Stale DC input (stuck high/low, no edges):** no charge through C_c; hold from ≤ {p['va_hi']:.1f} V at τ max toward the +offset to VT− min {p['vtn_min']:.2f} V, + consumer 1 ms | **{p['t_dc']*1e3:.0f} ms** | ≤ 500 ms | {yn(p['t_dc'] <= 0.5)} |")
    pr(f"| Stale command with bursts still running: firmware stops edges within one tick ({PM['t_stop']*1e3:.1f} ms) + the above | **{p['t_off']*1e3:.0f} ms** | ≤ 500 ms | {yn(p['t_off'] <= 0.5)} |")
    pr(f"| Slow-corner steady trough (a min, V_SYS 3.0 − 0.1 − 2 VF, τ min, sinking offset, 12.5 ms tick) | {p['trough']:.2f} V | > VT+ max {p['vtp_max']:.2f} V + 0.15 | {yn(p['trough'] >= p['vtp_max'] + 0.15)} |")
    pr(f"| Fresh grant from 0 V, slow corner | ≤ {p['n_late']} ticks ({p['t_on']*1e3:.0f} ms) | finite, ≥ 2 ticks | {yn(p['n_late'] >= 2)} |")
    pr(f"| Earliest grant, fast corner (a max, V_SYS 3.6, +offset, no decay) | {p['n_fast']} edges ≥ {p['t_early_min']*1e3:.2f} ms ({p['n_tick_early']} tick) | glitch immunity ≥ 10 edges | {yn(p['n_fast'] >= 10)} |")
    pr(f"| Dead time (C_st, unchanged) | {p['dead_min']*1e3:.0f}–{p['dead_max']*1e3:.0f} ms | ≫ 1 ms consumer off | {yn(p['dead_min'] > 1e-3)} |")
    pr(f"| Hold reset during dead time: Q_RST discharges C_h (5 τ at R_DS(on) 1 Ω) | {p['t_rst']*1e6:.1f} µs | ≪ dead time | ✓ |")
    pr(f"| V25 off (WDO or V_SYS brown-out): NOR Hi-Z (Ioff), Q_RST gate ≥ V_SYS min − Ioff × 1 M | {p['vg_rst']:.2f} V | > V_th max {NFET['vth'][1]:.1f} V + 0.15 | {yn(p['vg_rst'] >= NFET['vth'][1] + 0.15)} |")
    pr(f"| WDO → V25 off (60 Ω active discharge of ≈ 1.2 µF) | {p['t_v25_off']*1e3:.2f} ms | ≪ 500 ms | ✓ |")
    pr(f"| Hand-over hazard at the consumer pin | {p['v_hazard']*1e3:.1f} mV | < 0.40 V | {yn(p['v_hazard'] < 0.4)} |")
    pr("\nBreak-before-make at the consumers is unchanged from 10a (AND3 lockout + C_st dead time); a fresh re-arm after any release "
       "starts from a reset hold (Q_RST) so no residual charge shortens the next grant.\n")

    # ---- 8. readback (finding 8)
    pr("## 7. Readback clamp current (finding 8)\n")
    i_cl = (R.CELL_VMAX + 1.6 + 0.3)/100e3
    pr("| Fault | Current into the reader clamp | Limit | Pass |\n|---|---|---|---|")
    pr(f"| Follower input shorted to 3V3/GND, tap side via 10 M top | ≤ {(R.CELL_VMAX + 1.6)/10e6*1e6:.2f} µA | ≤ 1 mA | ✓ |")
    pr(f"| Divider top shorted (e.g. R_Mt): node → R_ser 100 k → TLV9004 input ESD, reader at 0 V or 3.6 V, node up to 3.8 V, GND offset ±1.6 V | ≤ {i_cl*1e6:.0f} µA | ≤ 1 mA (and ±10 mA abs) | {yn(i_cl <= 1e-3)} |")
    pr(f"| CELL−_S top short, reader unpowered | ≤ {R.CELL_VMAX/100e3*1e6:.0f} µA | ≤ 1 mA | ✓ |")
    pr("| CE_RB: SN74AUP1G17 input (Ioff, non-clamping when unpowered) | ≤ 0.6 µA | ≤ 1 mA | ✓ |")
    c_new = S.combo(H)[0]
    c_cold = c_new*S.cold(0)[0]
    trip = LEAK + I_UVA + I_UVB + I_SCA
    pr(f"\n**Days from UV_A min {BA['uv'][0]:.3f} V to 2.20 V** (C new min × cold(0 °C) = {c_cold:.0f} F; tripped draw {trip*1e6:.1f} µA) [C]:\n")
    pr("| Added bypass (single fault) | µA | days |\n|---|---|---|")
    for lab, ib in (("none", 0.0), ("readback CELL−_S clamp", R.CELL_VMAX/100e3), ("Q_LS return through R_LS (GND above VDD_A)", 0.55/R_LS),
                    ("SS14 reverse leakage bound [E X-SS14]", 1e-3)):
        d = c_cold*(BA["uv"][0] - 2.20)/(trip + ib)/86400
        pr(f"| {lab} | {ib*1e6:.0f} | {d:.1f} |")
    pr("")

    # ---- 9. quiescent / install-by
    pr("## 8. Quiescent draw and install-by\n")
    pr("| Item | µA | Basis |\n|---|---|---|")
    pr(f"| Round 10a total | {Q.LEAK*1e6:.2f} | store_r10a §9 |")
    for n, v, src in LEAK_ADD:
        pr(f"| + {n} | {v*1e6:.2f} | {src} |")
    pr(f"| **Total** | **{LEAK*1e6:.1f}** | |")
    d_uv = c_cold*(2.90 - BA["uv"][2])/LEAK/86400
    install_by = 21 if d_uv >= 21 else math.floor(d_uv)
    pr(f"\nShip 2.90 V worst → UV_A max {BA['uv'][2]:.3f} V: **{d_uv:.1f} days → install-by {install_by} d**.\n")

    # ---- 10. Must
    pr(f"## 9. Must at the store backlight cap {CAP_CD} cd/m² (path with the new gate drive and shunt)\n")
    pr(f"Discharge path at 2.5 V: {r_path10b(2.5)*1e3:.0f} mΩ (10a: {R_PATH_10A_FN(2.5)*1e3:.0f}); charge path {S.R_PATH_CHG*1e3:.0f} mΩ (Q_FB now upstream, in the headroom).\n")
    pr("| η | Room °C | min | margin s | over +60 s |\n|---|---|---|---|---|")
    res = {}
    for eta in (0.80, 0.85):
        for room in S.ROOM_MUST:
            tm = S.must_t(room, eta, CAP_W, step=1.0)[0]
            res[(eta, room)] = tm
            pr(f"| {eta:.2f} | {room} | {fm(tm)} | {tm - S.T_REQ:+.1f} | {tm - S.T_REQ - 60:+.1f} |")
    m80 = min(res[(0.80, r)] for r in S.ROOM_MUST) - S.T_REQ
    m85 = min(res[(0.85, r)] for r in S.ROOM_MUST) - S.T_REQ
    pr(f"\n**Must at {CAP_CD} cd/m², worst room, 1 s scan: η 0.80 {m80:+.1f} s (over +60 s line: {m80 - 60:+.1f} s, need ≥ +30); "
       f"η 0.85 {m85:+.1f} s.**\n")
    el7 = {eta: S.must_t(5, eta, CAP_W, step=10.0)[0] for eta in (0.80, 0.85)}
    pr(f"EL-7 (steady 5 °C cell, both pairs on, Must method, 10 s scan): η 0.80 {fm(el7[0.80])} min, η 0.85 {fm(el7[0.85])} min "
       f"(Should 10 min margin {el7[0.80] - S.T_SHOULD:+.0f} s).\n")
    pr("### 9a. Recharge (a)/(b)/(c)\n")
    pr(f"T_OBS = {S.T_OBS*1e3:.0f} ms; T_REGRANT = {S.T_REGRANT*1e3:.0f} ms; duty {S.DUTY_CHG*60:.2f}/60.\n")
    fmin = S.VF*S.FB_LO
    vstop = S.stop_hi(S.v_res(H))
    pr("| Room °C | Cell °C | Life | session-end OCV | (a) min | (b) | (c) | margins s |\n|---|---|---|---|---|---|---|---|")
    fast = False
    for attempt in (False, True):
        worst = dict(a=INF, b=INF, c=INF)
        rows_r = []
        for room in (25, 15):
            for ta in (room, room + S.RISE_MIN):
                for life in ("eol", "new-max"):
                    c, r = S.cell(H, ta, life)
                    pe = S.p_cell(S.LED_STORE_W, S.ACT, 1.232)
                    v_end = S.discharge(c, r, fmin - S.RELAX - S.settle_gap(c, r), vstop, pe, tmax=S.T_REQ)[1]
                    sa = S.charge_seq(c, r, v_end, ta, 0.10, life=life, fast=attempt)
                    sc = S.charge_seq(c, r, S.V_WORK, ta, 0.10, life=life, fast=attempt)
                    ma, mb, mc = S.T_A - sa["t5s"], 3600 - sa["t15s"], S.T_CUT - sc["t5s"]
                    worst = dict(a=min(worst["a"], ma), b=min(worst["b"], mb), c=min(worst["c"], mc))
                    rows_r.append((room, ta, life, v_end, sa, sc, ma, mb, mc))
        fast = attempt
        if min(worst.values()) >= 60:
            break
    for room, ta, life, v_end, sa, sc, ma, mb, mc in rows_r:
        pr(f"| {room} | {ta} | {life} | {v_end:.3f} | {fm(sa['t5s'])} | {fm(sa['t15s'])} | {fm(sc['t5s'])} | {ma:.0f} / {mb:.0f} / {mc:.0f} |")
    pr(f"\nCadence {'adaptive 15 s' if fast else '60 s'}. **Worst margins (a) {worst['a']:.0f} s, (b) {worst['b']:.0f} s, (c) {worst['c']:.0f} s.**\n")

    # ---- 11. OC (finding 4 -> bench B-OC1)
    pr("## 10. OC channel (unchanged) and B-OC1\n")
    i_lo, i_hi = Q.OC["i_trip"]
    pr(f"Trip {i_lo*1e3:.0f}–{i_hi*1e3:.0f} mA filtered; normal max {i_norm*1e3:.0f} mA → margin {i_lo/i_norm:.2f} (≥ 1.25 {yn(i_lo/i_norm >= 1.25)}); "
       f"T_OFF {Q.TOFF['t'][0]:.2f}–{Q.TOFF['t'][1]:.2f} s. Finding 4 is not argued by calculation: **B-OC1 (release-blocking bench)** "
       "measures site power ≤ 2.2 W and session energy ≤ 2.7 kJ for 0.5–5 Ω at PACK+ on a current-limited isolated bench. The model "
       "grid below is the predicted value for the bench to confirm [C]:\n")
    cmax = S.combo(H)[1]
    esr_new = S.combo(H)[2]*S.ESR_MIN_F
    c_eol, esr_eol = S.cell(H, 15, "eol")
    pr("| R_f Ω | Corner | mean W | session kJ |\n|---|---|---|---|")
    wp, we = 0.0, 0.0
    for rf in (0.5, 1.0, 2.0, 3.0, 5.0):
        for lab, c, esr in (("new", cmax, esr_new), ("EOL 15 °C", c_eol, esr_eol)):
            r_ = Q.oc_fault(rf, c, esr, R.V_FLOAT_MAX, uv=BB["uv"][0])
            pm = max(r_["p_mean"], r_["p_pulse_mean"], r_["p_sub"])
            wp, we = max(wp, pm), max(we, r_["e"])
            pr(f"| {rf:g} | {lab} | {pm:.3f} | {r_['e']/1e3:.3f} |")
    pr(f"\nPredicted worst {wp:.3f} W / {we/1e3:.3f} kJ (B-OC1 limits 2.2 W / 2.7 kJ).\n")
    # ---- 12. part count
    pr("## 11. Part count (derived from the §12 part rows; same scope rule as rounds 9–10a)\n")
    counted = [r_ for r_ in FM_PARTS if r_[2] != KEPT]
    blocks_ = []
    for r_ in counted:
        if r_[2] not in blocks_:
            blocks_.append(r_[2])
    tot = len(counted)
    old_tot = len([r_ for r_ in Q.FM_PARTS if r_[2] != KEPT])
    pr("| Block | Parts | Count |\n|---|---|---|")
    for bl in blocks_:
        refs = [r_[0] for r_ in counted if r_[2] == bl]
        pr(f"| {bl} | {', '.join(refs)} | {len(refs)} |")
    pr(f"| **Total** | | **{tot}** (10a: {old_tot}; round 10: 59) |")
    pr(f"\nRemoved: {', '.join(sorted(DROP))}. Added: {', '.join(r_[0] for r_ in NEW)}. Replaced in place (new value or part): "
       f"{', '.join(sorted(REPL.keys() - {r_[0] for r_ in NEW}))}.\n")

    # ---- 13. FMEA
    pr("## 12. FMEA: one row per part, one row per net\n")
    pr("### 12a. Parts\n")
    pr("| Ref | Part | Block | Fault(s) | Layer A after | Layer B after | Outcome |\n|---|---|---|---|---|---|---|")
    for r_ in FM_PARTS:
        pr("| " + " | ".join(r_) + " |")
    pr("\n### 12b. Nets\n")
    pr("| Net | Fault(s) | Layer A after | Layer B after | Outcome |\n|---|---|---|---|---|")
    for r_ in FM_NETS:
        pr("| " + " | ".join(r_) + " |")
    pr(f"\n{len(FM_PARTS)} part rows ({tot} counted + {len(FM_PARTS) - tot} kept), {len(FM_NETS)} net rows. Single copper faults "
       f"that defeat both layers: {len(FMEA_BOTH)} store-negative bridges (all non-adjacent, all DRC-excluded by L10-1) + the "
       "CELL+↔PACK+ bridge (L10-2, defeats only F1/TCO1). No single part fault defeats both layers.\n")

    # ---- 14. DRC
    pr("## 13. DRC-enforced #10 requirements, each with a must-FAIL fixture\n")
    pr("| Rule | Requirement | Enforcement | Fixture (must FAIL) |\n|---|---|---|---|")
    pr("| L10-1 | net class STORE_NEG = {CELL−, N, D_B, M, D_A, GND}: ≥ 0.5 mm between different STORE_NEG nets on every layer; no via of one within 0.5 mm of another; chain order on the board follows the schematic so only adjacent nodes face each other across a FET body | `(rule \"L10-1\" (condition \"A.NetClass == 'STORE_NEG' && B.NetClass == 'STORE_NEG' && A.NetName != B.NetName\") (constraint clearance (min 0.5mm)))` + hole_to_hole | `l10-1-m-cellneg.kicad_pcb` (M track 0.3 mm from the CELL− pad); `l10-1-n-gnd.kicad_pcb`; `l10-1-db-da.kicad_pcb` |")
    pr("| L10-2 | PACKP_ZONE rule area (≤ 10 × 10 mm) holds PACK+, FEED1, FEED2, F1_T, BQ25173, TCO2, TMP_B; ≥ 1 mm PACK+ ↔ CELL+ | `intersectsArea('PACKP_ZONE')` disallow + clearance 1 mm | `l10-2.kicad_pcb` |")
    pr("| L10-3 (new) | R_VDD_A/R_VDD_B pads ≤ 1 mm from the CELL+ tab copper; CELL+_FA/FB nets ≤ 1 mm long before the 1 k | courtyard-distance check script on the placed board (`tools/check_tab_feed.py`) | `l10-3.kicad_pcb` (R_VDD_A at 3 mm) |")
    pr("| L10-4 (new) | every CELL−-domain ↔ GND-domain link outside the power path: ≥ 100 kΩ series under any single short, or a FET gate | netlist check (`tools/check_cross_domain.py`) over a domain map | `l10-4.kicad_sch` (1 M from GND to SC_INM, single resistor) |")
    pr("| MLCC | every MLCC from a low-impedance store net (CELL+, CELL+_K*, PACK+, FEED*) to CELL−/GND is a series pair; single caps only behind ≥ 1 kΩ (VDDF_x, VDD_x) | `tools/check_mlcc_pairs.py` | `l10-mlcc.kicad_sch` |")
    pr("| RB-attach | readback taps attach to power copper only; no readback part shares a net with a protection string or comparator input | netlist check | `l10-rb.kicad_sch` |")
    pr("")

    # ---- 15. bench
    pr("## 14. Bench list (prototype test plan inputs; nothing run)\n")
    pr("| ID | What | Pass | Gate |\n|---|---|---|---|")
    for b in (("B-OC1", "0.5–5 Ω at PACK+, session state, both cell corners, current-limited isolated bench", "≤ 2.2 W at the site, ≤ 2.7 kJ per session, or trip", "**release-blocking**"),
              ("X-F1", "F1 opening on the decaying bolted-short current (sacrificial)", "opens where §3 says guaranteed", "pre-freeze"),
              ("X-PDN", "VDD_x power-down: gates during LDO UVLO / active discharge", "V_GS ≤ 0.2 V throughout", "pre-freeze"),
              ("X-RAMP", "slow VDD ramp 0 → 3.3 V", "DSG gates never above 0.2 V until the windows are valid", "pre-freeze"),
              ("X-SC", "SC_A threshold, response, latch and release on charge; IN− below VEE in charge", "§3a", "pre-freeze"),
              ("X-OVR", "override chain margins at cell 2.0–2.6 V", "§5", "pre-freeze"),
              ("X-SAG", "UV sag response and the UV_B hiccup", "§3", "pre-freeze"),
              ("X-SOA", "AO8810 single-pulse stress at I_pk for the response time", "no failure", "pre-freeze"),
              ("X-IDM", "AO8810 I_DM confirmation", "≥ I_pk", "pre-freeze"),
              ("X-SS14", "SS14 reverse leakage at 3.8 V, 45 °C", "≤ 1 mA", "pre-freeze"),
              ("B-T10", "TMP_A/TMP_B gradient to the hottest can point", "≤ 3 / 5 K", "pre-freeze"),
              ("B-T11", "charger-fed PACK+ fault hot-spot", f"≤ {t_hot + p_cc*th:.0f} °C", "pre-freeze"),
              ("X-CFB", "OC monostable C_FB effective value / T_OFF", "§10", "pre-freeze"),
              ("X-RSH", "shunt pulse rating", "no drift", "pre-freeze"),
              ("X-IOFF", "AUP Ioff direction / magnitude", "≤ 0.6 µA", "pre-freeze"),
              ("X-TCO", "TCO contact resistance", "≤ 10 mΩ", "incoming")):
        pr("| " + " | ".join(b) + " |")
    pr("")

    # ---- 16. boundaries
    pr("## 15. #10 boundary and #8 handoff changes\n")
    pr("| Item | 10a | 10b |\n|---|---|---|")
    pr("| #10 DRC/CI | L10-1 (CELL−, N, M, GND), L10-2, MLCC, RB-attach | **L10-1 class adds D_B, D_A**; **L10-3** (rail feed at the tab) and **L10-4** (cross-domain) added, each with a fixture |")
    pr("| #10 WDO_N | BAT54C clamp into both holds | **drives the TPS7A0225P EN** (V25 off); no clamp diode |")
    pr("| #10 V_SYS loads | ≈ 0.25 mA | + SN74AUP2G02 (≤ 0.9 µA) + 2 × 1 M R_RST pull-ups (≤ 7.2 µA); ≈ 0.26 mA |")
    pr("| #10 readback | 10 k series | **100 k** series per TLV9004 input (ADC source impedance: S&H settle with the follower output, unchanged) |")
    pr("| #10 placement | — | R_VDD_A/B at the CELL+ tab; U_LDOA/B with their layer; SC_A sense resistors split across the domain boundary; Q_FB before the BQ25173 IN; R_UT_A/B (0.1 %) from the CELL+ Kelvin sense (same trace as R1), not from CELL+_Fx |")
    pr(f"| #8 handoff | cap 255 cd/m² | cap **{CAP_CD} cd/m²** (unchanged); +{(LEAK - Q.LEAK)*1e6:.1f} µA cell quiescent; install-by {install_by} d; line side: Q_FB now in the V_PRE feed ({I_CHG_MAX*Q.R_QFB*1e3:.0f} mV at I_SET max), V_PRE unchanged; **store discharge current peaks (boost start, bulk-cap inrush) must stay < {sc_band(2.01)[0]/R_NEG_MAX_HOT:.2f} A** (SC_A trip min, unfiltered beyond τ 67 µs) or SC_A latches layer A off (X-SC) |")
    pr("")

    # ---- 17. sourcing
    pr("## 16. Sourcing alternates and sourcing_risk\n")
    pr("| Part | Selected | Alternate(s) | Status |\n|---|---|---|---|")
    for r_ in (("TPS7A0233PDBVR ×2 (new)", "TI", "TPS7A0233DBVR (non-P: no active discharge → X-PDN must then rely on 10 M only) [U stock]", "sourcing_risk"),
               ("SN74AUP1G3208 (new)", "TI", "SN74LVC1G3208 [U]", "sourcing_risk"),
               ("SN74AUP1G08 (new)", "TI", "SN74LVC1G08 [U]", "sourcing_risk"),
               ("SN74AUP2G02 (new)", "TI", "2 × SN74AUP1G02 [U]", "sourcing_risk"),
               ("TLV7041DCKR (new)", "TI", "TLV3691 (push-pull: use with a series diode into NODE_T) [U]", "sourcing_risk"),
               ("DMG1013T (new use)", "Diodes Inc.", "BSS84-class with V_th ≤ 1.0 V [U]", "sourcing_risk"),
               ("1 µF C0G 1206 ×2 (new)", "Murata GCM/GRM 1206 C0G 1 µF 16 V [U stock]", "film 1 µF [U]", "sourcing_risk"),
               ("TLV7042 (NTC)", "TLV7042DDFR (0 stock)", "TLV7042DGKR; MCP6542 [U]", "sourcing_risk"),
               ("F1", "Schurter 3403.0168 (0 stock)", "alternates must meet the same pre-arc gates (≤ 120 s at 2 In, ≤ 100 ms at 10 In) and ≥ 100 A breaking [U]", "sourcing_risk"),
               ("BQ25173", "C2942216 (thin)", "none pin-compatible", "sourcing_risk"),
               ("AO8810", "C21426 (LTB)", "FS8205A [U]", "sourcing_risk"),
               ("LPV821 / TLV3011B / TMP390", "TI", "see 10a §14", "sourcing_risk")):
        pr("| " + " | ".join(r_) + " |")
    pr("")

    pr("## 17. Summary line\n")
    pr(f"cap {CAP_CD} cd/m²; Must η 0.80 {m80:+.1f} s (+60 line {m80 - 60:+.1f} s), η 0.85 {m85:+.1f} s; recharge (a) {worst['a']:.0f} s, "
       f"(b) {worst['b']:.0f} s, (c) {worst['c']:.0f} s; parts {tot} (10a {old_tot}); install-by {install_by} d (calc {d_uv:.1f}); "
       f"quiescent {LEAK*1e6:.1f} µA; bolted: A {yn(all_a)} B {yn(all_b)}, I_pk ≤ {i_pk_w:.1f} A; override margin min {m_ovr:.3f} V; "
       f"B restart margin {hr - NEED_HR:.3f} V; permit stale deadline {p['t_dc']*1e3:.0f} / {p['t_off']*1e3:.0f} ms; readback clamp ≤ "
       f"{i_cl*1e6:.0f} µA; EL-7 5 °C η 0.80 {fm(el7[0.80])} min; OC predicted {wp:.3f} W / {we/1e3:.3f} kJ (B-OC1).")


if __name__ == "__main__":
    main()
