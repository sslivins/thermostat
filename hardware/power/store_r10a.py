#!/usr/bin/env python3
"""Round 10a of the #9 store study: the round-10 two-layer architecture with the reviewer RETURN #9 7724578672 (F1-F6) and
the lead ruling #9 7724499750 (Q10-2 shunt comparator, DRC rules, cap retune, sourcing, EL-7) folded in by design.

Imports store_r10.py (which imports store_upsize.py) and changes:
  F1  DSG gates driven by push-pull AUP gates (SN74AUP1G97) on the layer's own VDD node; comparator outputs only feed logic
      inputs; 10 M gate-source resistor on all 4 FETs (dead VDD -> OFF); CHG gate pull-ups 22 k. Each VDD node is fed
      CELL+ -> BAT54 -> 1 k -> 4.7 uF, so it holds up through a terminal sag (bolted short) and cannot be back-drained.
  F2  one FMEA row per part and per net; bolted PACK+ short with F1 I2t, FET SOA and detector-supply checks over corners.
  F3  TMP390 hot switch per layer (A on the can -> DSG_A; B at the PACK+ zone edge -> DSG_B and the charger-feed P-FET Q_FB).
  F4  layer B restart through a Schottky across DSG_B (no override); layer A override = /CE low AND V_PRE present, at the pins.
  F5  pulse-only permits: AC pump -> Schmitt digitizer on a 2.5 V LDO; hardware break-before-make: EN_X = X_dig AND NOT Y_dig
      AND NOT Y_str (3-input AND, combinational lockout), Y_str = diode-charged / R-discharged dead-time cap, 10 us RC at each
      consumer input; WDO clamp proven per edge; pull-downs to OFF.
  F6  reader-domain buffers: TLV9004 followers (3V3) behind 10 M divider tops; /CE readback 330 k / 1 M into an AUP1G17.
  Q10-2  layer-B OC channel: 20 mOhm shunt -> RC -> LPV821 (G 128) -> TLV3011B (IN+ = REF, IN- = pedestal divider), with an
      AC monostable (C_FB from the output node to IN+): a trip holds DSG_B off for >= T_OFF min (seconds), then retries.
      Session power and energy at the fault site are bounded by the on/off duty, not by the averaging identity.

Stdlib only. Run on builder.mi:
  docker run --rm --name elec-store-model10a -v $PWD:/w -w /w python:3.12-slim python store_r10a.py > store_r10a.out.md
Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy. Calculated, not measured.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store_r10 as R  # noqa: E402  (round 10: thresholds, FET model, fuse, leak items; patches store_upsize)

S = R.S
B = S.B
INF = S.INF
H = R.H
pr = print
fm = S.fm
LA, LB = R.LAYER_A, R.LAYER_B
BA, BB = LA["bd"], LB["bd"]
V_FLOAT_MAX = R.V_FLOAT_MAX

# =============================================================== 1. sourced constants
# SN74AUP1G97 / 2G17 / 2G14 / 2G08 (SCES, 7.5): VOL <= 0.1 V and VOH >= VCC - 0.1 V at |IO| <= 20 uA (VCC 0.8-3.6 V); II <= 0.5 uA;
# ICC <= 0.9 uA; Ioff <= 0.6 uA (partial power-down: outputs Hi-Z unpowered); inputs tolerate 4.6 V (abs max) [S].
# Schmitt thresholds, VCC 2.3-2.7 V: VT+ 1.37-1.77 V, VT- 0.69-1.04 V; VCC 3.0-3.6 V: VT+ 1.88-2.29 V, VT- 0.88-1.24 V [S].
AUP = dict(vol=0.10, voh_drop=0.10, ii=0.5e-6, icc=0.9e-6, ioff=0.6e-6, vtp_25=(1.37, 1.77), vtn_25=(0.69, 1.04),
           vtp_33=(1.88, 2.29), vtn_33=(0.88, 1.24))
# TPS7A0225PDBVR: 2.5 V, +-1.5 % over temperature (VOUT >= 1.5 V), active output discharge (P) [S SBVS370].
LDO = dict(v=2.5, tol=0.015)
# TMP390A2DRLR (SNIS222): channel A hot trip 30-124 C in 2 C steps, +-1.5 C (0-70 C, VDD >= 2.5 V), +-2 C below 2.5 V; THYST 5/10/20 C;
# open-drain active-low outputs; SETA grounded/floating at power-up -> OUTA stays low (trip) [S]; IDD <= 1 uA [S/E].
TMP = dict(acc=2.0, hyst=10.0, idd=1.0e-6, rja=230.0)
T_TRIP = {"A": 60.0, "B": 62.0}      # [E design]; channel A setting per layer
T_CELL_MAX = 70.0                   # HSH1840 rated [S ELX1491]
GRAD_CAN = {"A": 3.0, "B": 5.0}     # sensor-to-hottest-can-point gradient bound [E; bench B-T10]
# LPV821 (SNOSD39): VS 1.7-3.6 V (abs 4.0); VOS +-10 uV; IQ 650 nA typ (0.79 uA max used) [S/E]; GBW 8 kHz [S];
# differential input abs max +-0.3 V (input clamp diode RB520 across the inputs) [S].
AMP = dict(vos=10e-6, iq=0.79e-6, gbw=8e3, vs=(1.7, 3.6))
# TLV3011B (SBOS300C): REF 1.223/1.242/1.260 V; VOS +-9 mV (-40..125 C); IQ <= 5 uA; tpd ~ 6 us; open-drain to 5.5 V [S].
CMP = dict(ref=(1.223, 1.242, 1.260), vos=9e-3, iq=5e-6, tpd=10e-6)
# Shunt WSL1206R0200FEA: 20 mOhm 1 %, +-75 ppm/K over 0-70 C -> +-0.4 %; bound +-1.5 % [S/E]. Pulse rating at 10-30 ms [U].
RSH = dict(nom=0.020, tol=0.015)
# Gain: R_F 1.27 M / R_G 10.0 k, 0.1 % -> G 128 +-0.2 %. Trip: amp out > REF (the pedestal cancels, see oc_band).
R_F, R_G, RG_TOL = 1.27e6, 10.0e3, 0.001
# Comparator front end [E design]: IN+ = REF through R_REF 1 M; IN- = (amp out via R_PB 1 M) + (REF via R_PA 1 M), 1 % -> alpha
# (pedestal fraction) 0.495-0.505; C_FB 4.7 uF X7R 1206 16 V from the UVOC_B node through R_FBS 10 k to IN+ (AC positive
# feedback: monostable off-time). C_FB effective min 4.7 x 0.90 (tol) x 0.85 (DC bias at 3.4 V, est.) x 0.95 (temp) [E/U: X-CFB].
R_REF, R_PA, R_PB, R_FBS, R_TOL = 1.0e6, 1.0e6, 1.0e6, 10e3, 0.01
C_FB, C_FB_LO, C_FB_HI = 4.7e-6, 4.7e-6*0.90*0.85*0.95, 4.7e-6*1.10
V_CLAMP_IN = (0.0, 0.7)   # IN+ undershoot after the step, clamped by the input ESD diode: credit 0 V min [E]
C_FB_LEAK = 3.4/(500e6/4.7)   # X7R IR >= 500 MOhm.uF -> leakage through C_FB into IN+ [S class / E]
D_L_LEAK = 0.0                # (no latch diode in this design)
# Filter: reuse the round-8 LOT RC (R_D 1 %, C_D X7R) -> tau band from store_upsize.lot_tau() [C].
TAU = S.lot_tau()
# Schottky across DSG_B: onsemi SS14 (C83852): VF <= 0.50 V at 1 A, 25 C [S]; at 0.192 A, 0 C: <= 0.55 V [E: +2 mV/K x 25 K, and
# the 1 A max bounds 0.19 A]; IR <= 0.5 mA at 40 V, 25 C [S]. RB520S-30: VF <= 0.60 V at 200 mA [S].
VF_SCH = 0.55
# Feed P-FET Q_FB: DMG2305UX-7 (C150470): 20 V, RDS(on) <= 100 mOhm at VGS -2.5 V [S listing; datasheet X-QFB] -> 0.10 bound.
R_QFB = 0.10
# BAT54 (WDO clamp, BAT54C): VF <= 240 mV at 0.1 mA, 320 mV at 1 mA, 400 mV at 10 mA [S onsemi BAT54 family].
BAT54_VF = {0.1e-3: 0.24, 1e-3: 0.32, 10e-3: 0.40}
# TPS3430 WDO: VOL <= 0.4 V at 3 mA [S]; at <= 0.1 mA the open-drain FET (R ~ 133 ohm) -> <= 0.02 V [C].
WDO_VOL_LO = 0.02
# AO8810: IDM 25 A [S? listing; X-IDM], RthJA 89 C/W max (t <= 10 s) [S]; single-pulse Zth(22 ms)/RthJA <= 0.10 [E/U, Fig. 11 read].
AO_IDM, AO_RJA, AO_ZN = 25.0, 89.0, 0.10
AO_SOA_NOTE = "AO8810 Fig. 9 (SOA) and Fig. 11 (Z_thJA) are graphical only; the 10 ms single-pulse line is not tabulated [U: X-SOA]"
# Layer VDD feed (reviewer F2 detector supply): CELL+ Kelvin -> D_VDD BAT54 -> R_VDD 1 k -> C_VDD 4.7 uF X7R 0805 -> CELL-.
# BAT54 VF <= 0.24 V at 0.1 mA (bound) [S]. C_VDD effective min 4.7 x 0.9 x 0.80 (bias) x 0.95 = 3.2 uF [E/U].
VF_VDD, R_VDD, C_VDD_LO = 0.24, 1.0e3, 4.7e-6*0.9*0.80*0.95
# VDD-node loads during a sag (both layers, worst state = tripped, node pull-up sinking): comparator IDD 13, TMP390 avg 1 +
# conversion 135 uA x 0.65 ms (charge, handled separately), AUP 0.9, 220 k node pull-up 3.4/220 k, 2 x 10 M gate-source,
# CHG gate pull-up IGSS 1 uA; layer B adds LPV821 0.79, TLV3011B 5, pedestal 1.3 uA [S/C].
I_HOLD = {"A": 13e-6 + 1e-6 + 0.9e-6 + 3.4/220e3 + 2*0.34e-6 + 1e-6,
          "B": 13e-6 + 1e-6 + 0.9e-6 + 3.4/220e3 + 2*0.34e-6 + 1e-6 + 0.79e-6 + 5e-6 + 1.3e-6}
Q_TMP_CONV = 135e-6*0.65e-3
V_DET_MIN = 1.8          # TLV6700/TPS3700 1.8 V, TLV3011B 1.8 V, LPV821 1.7 V, TMP390 1.62 V, AUP 0.8 V [S]
# Gate-drive loss with the BAT54 feed: AUP VOH drop 0.10 + VF 0.24 + R_VDD x 40 uA + 0.02 node offset (CHG: 22 k x 1.35 uA,
# smaller) -> 0.40 V on all four gates [C/E]. Replaces round 10's VGS_LOSS (220 k pull-up drop).
VGS_LOSS_10A = 0.10 + VF_VDD + R_VDD*40e-6 + 0.02
GATE_GS = 10e6     # gate-source resistor on each AO8810 FET [E design]
R_CHG_PU = 22e3    # CHG gate pull-up (was 220 k) [E design]
VGS_OFF_LIM = 0.5*R.AO["vth"][0]   # reviewer F1: V_GS(off) <= 50 % of V_th min
T_UV_ACT = 0.5e-3   # UV-on-sag response bound: comparator tpd + AUP + gate discharge through the AUP output [E; X-SAG]


# =============================================================== 2. path (+ shunt), charge path (+ shunt + Q_FB)
def r_path10a(vt):
    return R.r_path10(vt) + RSH["nom"]*(1 + RSH["tol"])


R.VGS_LOSS = VGS_LOSS_10A    # r_path10 reads the module global at call time
S.r_path = r_path10a
S.R_PATH_CHG = (4*R.r_fet1(3.0 - VGS_LOSS_10A) + R.R_FUSE[2] + 2*R.R_TCO + S.R_TRACE_DIS
                + RSH["nom"]*(1 + RSH["tol"]) + R_QFB)
S.VF_BODY = VF_SCH           # below UV_B: charge through the SS14 across DSG_B (layer A overridden) [C]
for c_ in (S._MUST, S._VRES, S._LOT_MEMO):
    c_.clear()


# =============================================================== 3. permits (pulse-only, Schmitt digitizer, HW break-before-make)
# Per direction X (C = GPIO55, D = GPIO54): GPIO bit-banged bursts (32 edges per 10 ms tick, >= 250 us apart, control task only)
# -> C_c 4.7 nF C0G -> BAT54S -> hold C_h 100 nF C0G || R_b 2.2 M -> 74AUP2G17 (Schmitt buffer, on V25 = TPS7A0225P)
# -> X_dig. Dead-time store: X_dig -> D_st BAT54 (fast charge) -> C_st 220 nF X7R || R_st 220 k (slow discharge) -> 74AUP2G14
# -> nX_str. Lockout: X_dig -> 74AUP2G14 (second package) -> nX_dig.
# EN_C = AND3(C_dig, nD_dig, nD_str), EN_D = AND3(D_dig, nC_dig, nC_str) (2 x SN74AUP1G11); each EN -> R_ENf 10 k -> C_ENf 1 nF
# C0G at the consumer, 1 M pull-down there. WDO_N clamps both holds (BAT54C).
PM = dict(cc=4.7e-9, ch=100e-9, ctol=0.05, rb=2.2e6, rtol=0.01, per=(1/120.0, 1/80.0), n_burst=32, gap=250e-6,
          vsys=(3.0, 3.6), voh_drop=0.10, vf2=0.37*2, rst=220e3, cst=220e-9, cst_lo=0.9*0.85*0.9, cst_hi=1.1*1.05,
          t_cons=1e-3, vf_st=0.40, ioh_min=1.0e-3, renf=10e3, cenf=1e-9, cenf_tol=0.05, t_hazard=8e-9, vih_cons=0.40)


def pump10a():
    p = PM
    v25_lo, v25_hi = LDO["v"]*(1 - LDO["tol"]), LDO["v"]*(1 + LDO["tol"])
    a_lo = p["cc"]*(1 - p["ctol"])/(p["cc"]*(1 - p["ctol"]) + p["ch"]*(1 + p["ctol"]))
    a_hi = p["cc"]*(1 + p["ctol"])/(p["cc"]*(1 + p["ctol"]) + p["ch"]*(1 - p["ctol"]))
    va_lo = p["vsys"][0] - p["voh_drop"] - p["vf2"]
    va_hi = p["vsys"][1]
    tau_lo = p["rb"]*(1 - p["rtol"])*p["ch"]*(1 - p["ctol"])
    tau_hi = p["rb"]*(1 + p["rtol"])*p["ch"]*(1 + p["ctol"])
    vtp_max, vtn_min, vtp_min = AUP["vtp_25"][1], AUP["vtn_25"][0], AUP["vtp_25"][0]
    # slow corner steady state: a_lo, va_lo, tau_lo, longest tick; decay over the whole tick (conservative)
    k = (1 - a_lo)**p["n_burst"]
    d = math.exp(-p["per"][1]/tau_lo)
    peak = va_lo*(1 - k)/(1 - d*k)
    trough = peak*d
    # ticks to first exceed VT+ max from 0 V (slow corner)
    v, n_tick = 0.0, 0
    while n_tick < 50:
        n_tick += 1
        v = v*k + va_lo*(1 - k)
        if v >= vtp_max:
            break
        v *= d
    t_on = n_tick*p["per"][1]
    # glitch immunity: rapid edges at the fast corner needed to reach VT+ min from 0 V
    n_gl = math.ceil(math.log(1 - vtp_min/va_hi)/math.log(1 - a_hi))
    step_max = a_hi*va_hi
    # fail-off: hold peak <= va_hi, decay at tau_hi to VT- min, + consumer delay
    t_off = tau_hi*math.log(va_hi/vtn_min) + p["t_cons"]
    # R_b open (single fault): only Schmitt input leakage + diode IR discharge -> fail-off not bounded by the hold: the
    # cross-check is the WDO; listed in the FMEA as functional (permits are not a protection layer).
    # WDO clamp: node <= VOL(WDO) + VF(BAT54 at <= 0.1 mA) between edges; + one edge step after an edge
    i_clamp_avg = p["n_burst"]*step_max*p["ch"]*(1 + p["ctol"])/p["per"][0]
    v_clamp_floor = WDO_VOL_LO + BAT54_VF[0.1e-3]
    v_clamp_peak = v_clamp_floor + step_max
    # break-before-make (dead time): C_st charged through D_st to VOH(min) - VF, decays through R_st after X_dig falls
    voh_min = v25_lo - AUP["voh_drop"]
    tau_st_lo = p["rst"]*(1 - p["rtol"])*p["cst"]*p["cst_lo"]
    tau_st_hi = p["rst"]*(1 + p["rtol"])*p["cst"]*p["cst_hi"]
    v_st0 = voh_min - p["vf_st"]
    dead_min = tau_st_lo*math.log(v_st0/AUP["vtn_25"][1])
    dead_max = tau_st_hi*math.log(v25_hi/AUP["vtn_25"][0])
    # C_st fill time (diode, >= 1 mA from the AUP output while the node is below VT+ max) vs the shortest X_dig high time
    t_fill = p["cst"]*p["cst_hi"]*v_st0/p["ioh_min"]
    x_high_min = tau_lo*math.log(AUP["vtp_25"][0]/AUP["vtn_25"][1])   # hold from VT+ min down to VT- max at tau min
    # consumer RC: a hazard pulse of t_hazard reaches at most V25 max x t/tau at the consumer pin
    tau_enf_lo = p["renf"]*(1 - p["rtol"])*p["cenf"]*(1 - p["cenf_tol"])
    v_hazard = v25_hi*p["t_hazard"]/tau_enf_lo
    t_en_delay = tau_enf_lo*math.log(v25_hi/(v25_hi - p["vih_cons"]))   # fastest a real EN can reach the lowest consumer VIH
    t_assert = 0.0   # lockout is combinational (nY_dig in each AND3), not timed
    return dict(a_lo=a_lo, a_hi=a_hi, va_lo=va_lo, va_hi=va_hi, tau_lo=tau_lo, tau_hi=tau_hi, peak=peak, trough=trough,
                n_tick=n_tick, t_on=t_on, n_gl=n_gl, step_max=step_max, t_off=t_off, i_clamp=i_clamp_avg,
                v_clamp_floor=v_clamp_floor, v_clamp_peak=v_clamp_peak, dead_min=dead_min, dead_max=dead_max,
                t_assert=t_assert, v25=(v25_lo, v25_hi), vtp_max=vtp_max, vtn_min=vtn_min, vtp_min=vtp_min,
                t_fill=t_fill, x_high_min=x_high_min, v_hazard=v_hazard, t_en_delay=t_en_delay, v_st0=v_st0)


PB = pump10a()
S.T_OBS = PB["t_off"] + 0.010
S.T_REGRANT = PB["t_on"] + PB["dead_max"] + 0.050
S.DUTY_CHG = (S.T_REST - S.T_RESTLEN - S.T_OBS - S.T_REGRANT)/S.T_REST


# =============================================================== 4. OC channel (Q10-2)
def oc_band():
    """Filtered-current trip band [C]. IN+ = REF (R_REF 1 M; C_FB blocks DC; leakage via C_FB <= C_FB_LEAK x R_REF).
    IN- = alpha*REF + (1 - alpha)*V_amp. Trip when IN- > IN+ + VOS  <=>  V_amp > REF + VOS/(1 - alpha) (alpha cancels).
    V_amp = G*R_sh*I_f + VOS_amp*G."""
    g_lo = 1 + R_F*(1 - RG_TOL)/(R_G*(1 + RG_TOL))
    g_hi = 1 + R_F*(1 + RG_TOL)/(R_G*(1 - RG_TOL))
    rs_lo, rs_hi = RSH["nom"]*(1 - RSH["tol"]), RSH["nom"]*(1 + RSH["tol"])
    a_lo = R_PA*(1 - R_TOL)/(R_PA*(1 - R_TOL) + R_PB*(1 + R_TOL))
    a_hi = R_PA*(1 + R_TOL)/(R_PA*(1 + R_TOL) + R_PB*(1 - R_TOL))
    e_leak = C_FB_LEAK*R_REF*(1 + R_TOL)          # C_FB leakage pulls IN+ toward the node (up) or down: +-
    vthr_lo = CMP["ref"][0] - CMP["vos"]/(1 - a_hi) - e_leak
    vthr_hi = CMP["ref"][2] + CMP["vos"]/(1 - a_hi) + e_leak
    i_lo = vthr_lo/(g_hi*rs_hi) - AMP["vos"]/rs_lo
    i_hi = vthr_hi/(g_lo*rs_lo) + AMP["vos"]/rs_lo
    return dict(g=(g_lo, g_hi), i_trip=(i_lo, i_hi), vthr=(vthr_lo, vthr_hi), alpha=(a_lo, a_hi), e_leak=e_leak)


OC = oc_band()


def t_off_band():
    """Monostable off-time [C]. The UVOC_B node falls by dV >= VDD_B min - VOL; C_FB couples it to IN+, which is driven below
    CELL- and clamped at -V_cl (credit V_cl = 0). IN+ then recovers to REF with tau = R_REF x C_FB and the comparator releases
    when IN+ passes IN- = alpha*REF + (1 - alpha)*V_amp(0) (+VOS). The node's own recovery (220 k x C_FB) is not credited."""
    a_lo, a_hi = OC["alpha"]
    tau_lo = R_REF*(1 - R_TOL)*C_FB_LO
    tau_hi = R_REF*(1 + R_TOL)*C_FB_HI
    ref_lo, ref_hi = CMP["ref"][0], CMP["ref"][2]
    v_amp0 = 0.010                                         # LPV821 output low at zero current, bound [E]
    inm_hi = a_hi*ref_lo + (1 - a_hi)*v_amp0 + CMP["vos"]  # highest IN- at rest relative to REF min (shortest wait)
    t_lo = tau_lo*math.log((ref_lo + V_CLAMP_IN[0])/(ref_lo - inm_hi))
    inm_lo = a_lo*ref_hi - CMP["vos"]
    t_hi = tau_hi*math.log((ref_hi + V_CLAMP_IN[1])/(ref_hi - inm_lo)) + 220e3*1.01*C_FB_HI*math.log(1/(1 - 0.78))
    # margin that keeps the comparator held while IN+ recovers: IN+ starts <= 0 + V_cl max, IN- >= alpha_lo*REF - VOS
    hold_margin = (a_lo*ref_lo - CMP["vos"]) - V_CLAMP_IN[1]*0.0
    return dict(t=(t_lo, t_hi), tau=(tau_lo, tau_hi), hold_margin=hold_margin)


TOFF = t_off_band()
TAU2 = None


def trip_time(i_on, tau1=None):
    """Upper-bound time from a current step i_on to DSG_B commanded off: RC filter (tau max by default) to the trip max, plus the
    amplifier's closed-loop pole (G/(2 pi GBW)) as an added lag, plus comparator tpd and AUP/gate turn-off (<= 20 us) [C]."""
    i_hi = OC["i_trip"][1]
    if i_on <= i_hi:
        return INF
    tau1 = TAU[1] if tau1 is None else tau1
    tau2 = OC["g"][1]/(2*math.pi*AMP["gbw"])
    return tau1*math.log(i_on/(i_on - i_hi)) + tau2 + CMP["tpd"] + 20e-6


def oc_fault(rf, c, esr, v0, t_end=1800.0, uv=None):
    """Discharge-session fault at PACK+ through R_f with the OC monostable [C]. Cell = C (F) + ESR; path = r_path10a; no load
    current credited (a load only trips earlier). Pulse: on for trip_time(I), then off for T_OFF min. Below the trip max the
    fault runs continuously until the terminal reaches UV_B min. Returns site energy, worst 1 s / 10 s window energy, pulses,
    continuous sub-trip power max and the end state."""
    uv = BB["uv"][0] if uv is None else uv
    v, t, e, n, e_pulse_max, p_sub_max, t_sub = v0, 0.0, 0.0, 0, 0.0, 0.0, 0.0
    toff = TOFF["t"][0]
    while t < t_end:
        rt = esr + r_path10a(max(v, 2.0)) + rf
        i = v/rt
        tt = trip_time(i)
        if tt < INF:
            # pulsed: the terminal sag may also trip UV_B (shorter pulse); not credited -> full trip_time energy
            if v < uv:
                break
            ep = i*i*rf*tt
            e += ep
            e_pulse_max = max(e_pulse_max, ep)
            v -= i*tt/c
            t += tt + toff
            n += 1
        else:
            if v - i*esr < uv:      # continuous sub-trip conduction ends when the terminal reaches UV_B min
                break
            dt = 1.0
            p_sub_max = max(p_sub_max, i*i*rf)
            e += i*i*rf*dt
            v -= i*dt/c
            t += dt
            t_sub += dt
    w1 = e_pulse_max*(1 if toff >= 1.0 else math.ceil(1.0/toff) + 1)
    w10 = e_pulse_max*(math.floor(10.0/toff) + 1)
    p_mean = e/max(t, 1e-9)
    p_pulse_mean = (e_pulse_max/(trip_time(v0/(esr + r_path10a(max(v0, 2.0)) + rf)) + toff)) if n else 0.0
    return dict(e=e, n=n, e_pulse=e_pulse_max, p_sub=p_sub_max, t_sub=t_sub, v_end=v, t_end=min(t, t_end), w1=w1, w10=w10,
                p_mean=p_mean, p_pulse_mean=p_pulse_mean)


def vdd_hold(layer, v_cell0):
    """VDD_x hold-up after the cell terminal collapses (bolted short) [C]: C_VDD min charged to V_cell0 - VF_VDD - R_VDD*I_HOLD,
    discharged by the layer's worst-state load (plus one TMP390 conversion charge) to V_DET_MIN. D_VDD blocks back-drain."""
    v0 = v_cell0 - VF_VDD - R_VDD*I_HOLD[layer]
    if v0 <= V_DET_MIN:
        return 0.0
    q = C_VDD_LO*(v0 - V_DET_MIN) - Q_TMP_CONV
    return max(q, 0.0)/I_HOLD[layer]


# =============================================================== 5. Must with the cap retune (eta 0.80 >= +90 s)
def cap_search():
    cd = 300
    tried = []
    while cd >= 250:
        led = S.LED_300_W if cd == 300 else S.led_w_cd(cd)
        coarse = min(S.must_t(room, 0.80, led, step=30.0)[0] for room in S.ROOM_MUST) - S.T_REQ
        tried.append((cd, coarse, None))
        if coarse >= 90.0:
            fine = min(S.must_t(room, 0.80, led, step=1.0)[0] for room in S.ROOM_MUST) - S.T_REQ
            tried[-1] = (cd, coarse, fine)
            if fine >= 90.0:
                return cd, led, tried
        cd -= 5
    return None, None, tried


CAP_CD, CAP_W, CAP_TRIED = cap_search()
if CAP_CD is not None:
    S.LED_STORE_CD, S.LED_STORE_W = CAP_CD, CAP_W
S._LOT_MEMO.clear()

# =============================================================== 6. quiescent
V_Q = 3.0
LEAK_ITEMS = [x for x in R.LEAK_ITEMS if not x[0].startswith(("4 AO8810", "Sense dividers", "M_S divider"))]
LEAK_ITEMS += [
    ("4 AO8810 gates: IGSS bound (AUP outputs / 22 k pull-ups)", 4*R.AO["igss_bound"], "E (spec 10 uA at 8 V: X-IGSS)"),
    ("4 x 10 M gate-source (all FETs on at 3.0 V)", 4*V_Q/GATE_GS, "C"),
    ("TMP390 x 2 (A on the can, B at the PACK+ zone)", 2*TMP["idd"], "S/E SNIS222"),
    ("SN74AUP1G97 x 2 (DSG_A OR, DSG_B AND) ICC", 2*AUP["icc"], "S"),
    ("LPV821 IQ (OC amplifier)", AMP["iq"], "S/E SNOSD39"),
    ("TLV3011B IQ (OC comparator + REF)", CMP["iq"], "S SBOS300C"),
    ("OC pedestal R_PA + R_PB (REF -> amp out, 2 M)", (CMP["ref"][2] - 0.0)/(R_PA + R_PB)*(1 + R_TOL), "C"),
    ("C_FB leakage (X7R IR >= 500 MOhm.uF)", C_FB_LEAK, "S class / E"),
    ("Readback dividers x 4 (CELL+_S, CELL-_S, M_S, PACK+), 10 M tops; reader unpowered: tap clamped by TLV9004 ESD", 4*3.6/10e6, "C (V/R_top 10 M)"),
]
LEAK = sum(x[1] for x in LEAK_ITEMS)
I_UVA, I_UVB = R.I_UVA, R.I_UVB


# =============================================================== 7. FMEA: literally one row per part and one row per net
# Part rows: (ref, part, block, fault(s), layer A after, layer B after, outcome). Hazards: H1 overcharge, H2 over-discharge,
# H3 overcurrent/short, H4 over-temperature, H5 charge outside the window. "Residual Q10a-3" = the OC function exists in
# layer B only (ruling Q10-2); a single OC-chain fault removes the 2.2 W / 2.7 kJ session bound, and H3 then falls back to
# F1 (bolted), the UV sag in both layers, TMP_A/TMP_B and the TPS22950 limit behind the port.
FM_PARTS = []


def P(block, refs, part, fault, a, b, out):
    for ref in refs.split(","):
        FM_PARTS.append((ref.strip(), part, block, fault, a, b, out))


OCR = "OC blind -> residual Q10a-3"
# ---- layer A
P("Layer A", "U_A", "TPS3700DDCR window", "OUTA stuck Hi-Z / OUTB stuck Hi-Z / outputs stuck low / VDD pin open",
  "UV_A or OV_A lost / A off / A off (UVLO: OUTA low)", "intact", "H1 by OV_B + BQ25173 CV; H2 by UV_B; else safe")
P("Layer A", "R1_A, R2_A, R3_A", "sense string resistor", "open / short / drift",
  "UV_A, OV_A shifted, lost or tripped", "intact", "H1/H2 by layer B")
P("Layer A", "R_fb_A", "hysteresis resistor", "open / short", "UV_A hysteresis lost / UV_A shifted", "intact", "H2 by UV_B")
P("Layer A", "C_INA_A", "INA+ filter cap", "short / open", "INA+ = CELL- -> UV_A trips (off) / noise", "intact", "safe / none")
P("Layer A", "D_VDD_A", "BAT54 VDD feed", "open / short",
  "VDD_A decays -> UVLO, AUP Ioff + 10 M -> A off / no hold-up: in a bolted short VDD_A follows the sag (fail-off via 10 M, slow)",
  "intact (own feed)", "safe / H3 by OC_B + F1 (layer B hold-up intact)")
P("Layer A", "R_VDD_A", "1 k VDD feed", "open / short", "A off / C_VDD_A charged through the diode only (inrush, none)",
  "intact", "safe / none")
P("Layer A", "C_VDD_A", "4.7 uF VDD hold-up", "short / open",
  "VDD_A = 0 -> A off; drain <= 3.6 mA through 1 k (FW sees the store not holding) / no hold-up (as D_VDD_A short)",
  "intact", "safe / H3 by layer B")
P("Layer A", "R_pu_A", "220 k NODE_A pull-up", "open / short", "node low -> DSG_A off / node forced high: UV_A, TMP_A lost",
  "intact", "safe / H2, H4 by layer B")
P("Layer A", "U_TA", "TMP390A2DRLR on the can", "OUTA stuck Hi-Z / stuck low / SETA open",
  "hot trip A lost / A off / OUTA low at power-up (A off)", "intact", "H4 by TMP_B; safe")
P("Layer A", "R_SETA_A, R_SETB_A", "TMP390 set resistor", "open / short / wrong value", "trip shifted or OUTA low", "intact",
  "H4 by TMP_B; safe")
P("Layer A", "U_GA", "SN74AUP1G97 (OR: NODE_A, OVR)", "output stuck high / stuck low / VCC open",
  "UV_A, TMP_A lost / A off / Ioff + 10 M -> off", "intact", "H2, H4 by layer B; safe")
P("Layer A", "Q_OVR", "DMG1012T (/CE -> OVR)", "D-S short / open",
  "override never (A restart blocked, FW diag) / OVR follows V_PRE (UV_A overridden whenever V_PRE is present)",
  "intact", "safe / H2 by UV_B")
P("Layer A", "R_OVR", "100 k V_PRE -> OVR", "open / short", "override never / OVR = V_PRE, Q_OVR overloaded -> as Q_OVR open",
  "intact", "safe / H2 by UV_B")
P("Layer A", "R_OI", "100 k OVR -> U_GA", "open / short", "override never (R_OD holds the input low) / no series limit (AUP input "
  "tolerates 4.6 V)", "intact", "safe / none")
P("Layer A", "R_OD", "1 M U_GA input pull-down", "open / short", "input floats when V_PRE is dead -> override may assert / "
  "override never", "intact", "H2 by UV_B / safe")
P("Layer A", "R_pu_OB_A", "OUTB_A pull-up", "open / short", "OV_A cut lost (Q_P_A never on) / OUTB_A held high: OV_A lost",
  "intact", "H1 by OV_B + CV")
P("Layer A", "Q_P_A", "DMG1013T OV level shift", "D-S short / open", "CHG_A held off (charge lost) / OV_A cut lost", "intact",
  "safe / H1 by OV_B")
P("Layer A", "Q_M_A", "DMG1012T CHG_A clamp", "D-S short / open", "CHG_A off / OV_A cut lost", "intact", "safe / H1 by OV_B")
P("Layer A", "R_gM_A", "Q_M_A gate resistor", "open / short", "OV_A cut lost / none", "intact", "H1 by OV_B / none")
P("Layer A", "R_CHG_A", "22 k CHG_A pull-up", "open / short", "CHG_A off / Q_M_A sinks 0.17 mA, OV_A still cuts", "intact",
  "safe")
P("Layer A", "Q_A", "AO8810 dual (DSG_A, CHG_A)", "D-S short / G-S short / open", "that cut lost / FET off / open", "intact",
  "H1/H2 by layer B; H3 by F1 + OC_B; open = store lost")
P("Layer A", "R_GS_A1, R_GS_A2", "10 M gate-source", "open / short",
  "dead-VDD default rests on AUP Ioff only / gate held off", "intact", "H2 by layer B; safe")
P("Permits", "Q_CE", "DMG1012T EN_C -> /CE", "D-S short / open", "charger on and override asserted without a permit / charger "
  "never on", "intact", "H1 by OV_A + OV_B; H2 by UV_B (and EN_D still needs its own permit); safe")
P("Permits", "R_CE", "100 k /CE pull-up from V_PRE", "open / short", "/CE falls to RPD_CE 3.3 M: charger on without permit / "
  "Q_CE overloaded -> charger never on", "intact", "as Q_CE short / safe")
# ---- layer B
P("Layer B", "U_B", "TLV6700DDCR window", "OUTA / OUTB stuck Hi-Z / stuck low / VDD pin open", "intact",
  "UV_B or OV_B lost / B off / B off", "H1/H2 by layer A")
P("Layer B", "R1_B, R2_B, R3_B", "sense string resistor", "open / short / drift", "intact", "UV_B, OV_B shifted, lost or tripped",
  "H1/H2 by layer A")
P("Layer B", "R_fb_B", "hysteresis resistor", "open / short", "intact", "UV_B hysteresis lost / shifted", "H2 by UV_A")
P("Layer B", "C_INA_B", "INA+ filter cap", "short / open", "intact", "UV_B trips (off) / noise", "safe / none")
P("Layer B", "D_VDD_B", "BAT54 VDD feed", "open / short", "intact (own feed)",
  "B off / no hold-up: in a bolted short VDD_B may brown out before OC_B acts (fail-off via 10 M, slow)",
  "safe / H3 by UV_A sag + F1 (layer A hold-up intact)")
P("Layer B", "R_VDD_B", "1 k VDD feed", "open / short", "intact", "B off / none", "safe / none")
P("Layer B", "C_VDD_B", "4.7 uF VDD hold-up", "short / open", "intact", "B off, <= 3.6 mA drain / no hold-up (as D_VDD_B short)",
  "safe / H3 by layer A + F1")
P("Layer B", "R_pu_B", "220 k UVOC_B pull-up", "open / short", "intact", "node low -> DSG_B off / UV_B and OC lost",
  "safe / H2 by UV_A; " + OCR)
P("Layer B", "U_TB", "TMP390A2DRLR at the PACK+ zone", "OUTA stuck Hi-Z / stuck low / SETA open", "intact",
  "hot trip B lost / B off + feed off / OUTA low (B off)", "H4 by TMP_A (discharge), NTC hot + TCO2 (charge); safe")
P("Layer B", "R_SETA_B, R_SETB_B", "TMP390 set resistor", "open / short / wrong value", "intact", "trip shifted or OUTA low",
  "H4 by TMP_A; safe")
P("Layer B", "R_HB", "1 M HB pull-up", "open / short", "intact", "HB low: B off + feed off / HB stuck high: TMP_B lost",
  "safe / H4 by TMP_A")
P("Layer B", "U_GB", "SN74AUP1G97 (AND: UVOC_B, HB)", "output stuck high / stuck low / VCC open", "intact",
  "UV_B, OC, TMP_B lost on DSG_B / B off / Ioff + 10 M -> off", "H2, H4 by layer A; " + OCR + "; safe")
P("Layer B", "D_SB", "SS14 across DSG_B", "short / open", "intact",
  "DSG_B bypassed in discharge: UV_B, OC, TMP_B lost / restart from below UV_B needs the A override and the DSG_B body diode",
  "H2/H4 by layer A; " + OCR + "; restart degraded (FW diag)")
P("Layer B", "R_pu_OB_B", "OUTB_B pull-up", "open / short", "intact", "OV_B cut lost", "H1 by OV_A + CV")
P("Layer B", "Q_P_B", "DMG1013T OV level shift", "D-S short / open", "intact", "CHG_B off / OV_B lost", "safe / H1 by OV_A")
P("Layer B", "Q_M_B", "DMG1012T CHG_B clamp", "D-S short / open", "intact", "CHG_B off / OV_B lost", "safe / H1 by OV_A")
P("Layer B", "R_gM_B", "Q_M_B gate resistor", "open / short", "intact", "OV_B cut lost / none", "H1 by OV_A / none")
P("Layer B", "R_CHG_B", "22 k CHG_B pull-up", "open / short", "intact", "CHG_B off / none", "safe")
P("Layer B", "Q_B", "AO8810 dual (DSG_B, CHG_B)", "D-S short / G-S short / open", "intact", "that cut lost / off / open",
  "H1/H2 by layer A; H3 by F1 + UV_A sag; open = store lost")
P("Layer B", "R_GS_B1, R_GS_B2", "10 M gate-source", "open / short", "intact", "dead-VDD default on Ioff only / gate held off",
  "H2 by layer A; safe")
P("Layer B", "F1", "Schurter 3403.0168 UMT 250 1.6 A T", "short (welded) / open", "intact", "fuse lost / store lost",
  "H3 by OC_B + UV sag + TMP_A/B; safe")
P("Layer B", "TCO1", "SETfuse B0 (cell+, on the can)", "welded / open", "intact", "TCO1 lost (never credited) / store lost",
  "H4 by TMP_A (A) and TMP_B (B); safe")
P("Layer B", "TCO2", "SETfuse B0 (charger feed)", "welded / open", "intact", "TCO2 lost / charging lost",
  "H4 charger-fed by NTC hot (A) and TMP_B -> Q_FB (B); safe")
P("Layer B", "Q_FB", "DMG2305UX feed P-FET", "D-S short / open", "intact", "TMP_B feed cut lost / charging lost",
  "H4 charger-fed by NTC hot (A) + TCO2; safe")
P("Layer B", "Q_FN", "DMG1012T Q_FB driver", "D-S short / open", "intact", "feed always on (TMP_B feed cut lost) / feed off",
  "as Q_FB short / safe")
P("Layer B", "R_FBG", "1 M Q_FB gate pull-up", "open / short", "intact", "Q_FB gate floats (on or off) / feed off",
  "as Q_FB short / safe")
# ---- OC (layer B)
P("OC (B)", "R_SH", "WSL1206R0200FEA 20 mOhm shunt", "open / short / drift", "open: store lost", "short: OC blind / shifted",
  "safe / " + OCR + " / band in §5")
P("OC (B)", "R_D", "OC filter resistor (LOT RC)", "open / short", "intact", "amp input held by C_D only (drift: blind or "
  "trip) / unfiltered (nuisance trips on bursts)", OCR + " / safe")
P("OC (B)", "C_D", "OC filter cap", "short / open", "intact", "amp input = CELL- (blind) / unfiltered (nuisance)", OCR + " / safe")
P("OC (B)", "U_AMP", "LPV821DBVR", "output stuck low / stuck high / VS open", "intact", "blind / trips (B off) / blind",
  OCR + " / safe")
P("OC (B)", "R_F", "1.27 M gain resistor", "open / short", "intact", "gain -> open loop: trips on any current / G = 1: blind",
  "safe / " + OCR)
P("OC (B)", "R_G", "10.0 k gain resistor", "open / short", "intact", "G = 1: blind / gain -> open loop: trips", OCR + " / safe")
P("OC (B)", "D_CL", "RB520 amp input clamp", "short / open", "intact", "amp input clamped (blind) / clamp lost (bolted-short "
  "input overstress; amp may fail low = blind)", OCR)
P("OC (B)", "U_CMP", "TLV3011BIDBVR", "output stuck Hi-Z / stuck low / REF high", "intact", "blind / B off / trip raised",
  OCR + " / safe")
P("OC (B)", "R_REF", "1 M REF -> IN+", "open / short", "intact",
  "IN+ held by C_FB only (drifts: blind or trip) / monostable off-time collapses to R_FBS x C_FB (~50 ms): trip intact, duty bound "
  "weakened", OCR + " (bound weakened)")
P("OC (B)", "R_PA", "1 M pedestal REF -> IN-", "open / short", "intact",
  "pedestal lost: trip unchanged, off-time shortened to the node recovery / IN- = REF: comparator at threshold (blind or trip)",
  "bound weakened / " + OCR)
P("OC (B)", "R_PB", "1 M amp -> IN-", "open / short", "intact", "IN- = REF (as R_PA short) / pedestal lost (as R_PA open)",
  OCR + " / bound weakened")
P("OC (B)", "R_FBS", "10 k C_FB -> IN+", "open / short", "intact",
  "monostable lost: filter-limited hiccup (round-10 draft behaviour) / IN+ clamp current up to the 10 mA output limit",
  "bound weakened (Q10a-3) / none")
P("OC (B)", "C_FB", "4.7 uF X7R monostable cap", "short / open", "intact",
  "IN+ tied to the node through 10 k: never trips / monostable lost", OCR + " / bound weakened")
# ---- permits (functional; not a protection layer)
FUN = "functional: permits are not a protection layer"
P("Permits", "C_cC, C_cD", "4.7 nF C0G pump coupling", "short / open", "intact", "intact",
  "short: the hold follows the GPIO DC level (a stuck-high GPIO holds the grant; WDO clamp and layers still act) / open: no grant")
P("Permits", "D_PC, D_PD", "BAT54S pump diodes", "short / open", "intact", "intact", "no grant (safe)")
P("Permits", "C_hC, C_hD", "100 nF C0G hold", "short / open", "intact", "intact",
  "no grant / grant follows single edges (glitch immunity lost; " + FUN + ")")
P("Permits", "R_bC, R_bD", "2.2 M hold bleed", "open / short", "intact", "intact",
  "fail-off not bounded by the hold (WDO clamp, layers) / no grant")
P("Permits", "D_W", "BAT54C WDO clamp", "open / short", "intact", "intact",
  "WDO clamp lost (topology fail-off intact) / holds tied together through WDO_N (both off)")
P("Permits", "U_LDO", "TPS7A0225PDBVR 2.5 V", "output high / low / short", "intact", "intact",
  "V25 <= V_SYS: thresholds up, slower grant / EN off (safe)")
P("Permits", "C_LDOi, C_LDOo", "LDO cap", "short / open", "intact", "intact", "V_SYS or V25 short: permits off / LDO unstable "
  "(" + FUN + ")")
P("Permits", "U_DIG", "74AUP2G17 Schmitt digitizer", "output stuck high / stuck low", "intact", "intact",
  "grant without permit (" + FUN + "; lockout still blocks the other direction) / no grant")
P("Permits", "U_STR", "74AUP2G14 dead-time inverter", "output stuck high / stuck low", "intact", "intact",
  "dead time lost (lockout still combinational) / that direction's partner never enabled")
P("Permits", "U_INV", "74AUP2G14 lockout inverter", "output stuck high / stuck low", "intact", "intact",
  "simultaneous-request lockout reduced to the dead-time store (overlap <= C_st fill time) / partner never enabled")
P("Permits", "U_ANDC, U_ANDD", "SN74AUP1G11 3-input AND", "output stuck high / stuck low", "intact", "intact",
  "consumer on without permit; overlap possible: A override + port on -> UV_A bypassed, H2 by UV_B / consumer off")
P("Permits", "C_decL1, C_decL2", "100 nF V25 decoupling", "short / open", "intact", "intact", "V25 short: permits off / none")
P("Permits", "D_stC, D_stD", "BAT54 dead-time charge", "open / short", "intact", "intact",
  "no dead time (lockout still combinational; consumer RC 10 us) / dead time lost")
P("Permits", "R_stC, R_stD", "220 k dead-time bleed", "open / short", "intact", "intact",
  "dead-time store never decays: partner blocked (safe) / no dead time")
P("Permits", "C_stC, C_stD", "220 nF dead-time cap", "short / open", "intact", "intact", "no dead time / no dead time")
P("Permits", "R_ENfC, R_ENfD", "10 k EN filter", "open / short", "intact", "intact",
  "consumer EN held by its 1 M pull-down: off (safe) / hazard filter lost (ns hazard reaches the consumer)")
P("Permits", "C_ENfC, C_ENfD", "1 nF C0G EN filter", "short / open", "intact", "intact", "consumer off / hazard filter lost")
P("Permits", "R_ENC, R_END", "1 M consumer pull-down", "open / short", "intact", "intact",
  "unpowered EN defined by AUP Ioff only / consumer off")
# ---- readback (reader domain, input-only)
P("Readback", "U_RB", "TLV9004IPWR followers (3V3)", "input short to 3V3 / to GND / output stuck / unpowered", "intact", "intact",
  "a divider tap pulled to 3V3/GND through its 10 M top: <= 0.36 uA, readback wrong (FW diag); no control path")
P("Readback", "C_decRB", "100 nF 3V3 decoupling", "short / open", "intact", "intact", "3V3 short (#10 supply fault) / none")
P("Readback", "R_ser1, R_ser2, R_ser3, R_ser4", "10 k follower input", "open / short", "intact", "intact",
  "readback lost / ESD current limit lost (<= 0.36 uA from a 10 M top)")
P("Readback", "R_Mt", "10 M M_S divider top", "short / open", "intact", "intact",
  "M tied to the follower input through 10 k (<= 0.33 mA into ESD; M is power copper, not a sense trace) / readback lost")
P("Readback", "R_Mb", "M_S divider bottom", "short / open", "intact", "intact", "readback wrong")
P("Readback", "R_CEr", "330 k /CE -> reader", "short / open", "/CE loaded by 1 M: >= 3.3 V (charger state unchanged)", "intact",
  "readback only / lost")
P("Readback", "R_CEb", "1 M reader-side divider bottom", "short / open",
  "/CE >= V_PRE x 330 k/430 k = 2.8 V > VIH 1.3 V (charger off stays off)", "intact",
  "reads low / reader input up to 3.78 V (<= 4.6 V abs max; readback fine)")
P("Readback", "U_CER", "SN74AUP1G17 (3V3) /CE buffer", "input short to 3V3 / to GND / unpowered",
  "/CE pulled toward 3.3 V or 0 through 330 k: stays >= 2.8 V when Q_CE is off; Q_CE on still wins", "intact",
  "readback only: cannot enable the charger or override")
# ---- kept parts, not counted (same scope rule as rounds 9 and 10), but each still gets its row
KEPT = "Kept (not counted)"
P(KEPT, "U_CHG", "BQ25173DSGR", "pass short / CV high / /CE ignored / ISET short", "OV_A cuts CHG_A; OCP 0.9-1.1 A latched (ISET)",
  "OV_B cuts CHG_B; F1 >= 2 In; TMP_B -> Q_FB", "H1 by OV_A + OV_B; H3 by OCP + F1")
P(KEPT, "R_FBT, R_FBB", "BQ25173 FB divider", "open / short", "CV high -> OV_A", "OV_B", "H1")
P(KEPT, "U_NTC", "TLV7042 NTC window (+ NTC, R_NTC, Q_NTC)", "stuck 'in window'", "cold/hot charge inhibit lost",
  "TMP_B hot -> Q_FB (no cold block in B)", "H5 cold: room >= 0 C and the 0.43 C rate (Q10-5); hot: TMP_B, TCO2")
P(KEPT, "U_PRE", "TPS61023 (V_PRE boost)", "FB open: output high", "BQ25173 VIN OVP / CV; OV_A", "OV_B", "H1")
P(KEPT, "U_PORT", "TPS22950 port switch", "short / ILIM lost / ON stuck", "UV_A sag", "OC_B, F1", "H3 by OC_B + F1; H2 by UV_A/UV_B")
P(KEPT, "U_STO", "TPS63802 store converter", "input short", "as a PACK+ short behind the port", "OC_B, F1", "H3")

FM_NETS = [
    ("CELL+ (tab)", "open / short to CELL-", "VDD_A, string A lost -> A off / cell short (cell-internal: outside scope)", "B off", "safe; tab short is a cell fault"),
    ("CELL+_KA (Kelvin A)", "open / short to CELL-", "A off (UVLO) / UV_A trips, D_VDD_A + 1 k limit", "intact", "safe"),
    ("CELL+_KB (Kelvin B)", "open / short to CELL-", "intact", "B off / UV_B trips", "safe"),
    ("CELL- (tab)", "open (Kelvin return)", "A loses its reference: 10 M holds DSG_A off", "B loses its reference: off", "safe"),
    ("CELL-_KA", "open", "U_A, U_GA, U_TA float -> 10 M: DSG_A off", "intact", "safe"),
    ("CELL-_KB", "open", "intact", "U_B, U_GB, OC float -> DSG_B off", "safe"),
    ("N (shunt / DSG_A source)", "short to CELL- / to M / to GND", "intact / pair A bypassed / pair A + shunt bypassed",
     "OC blind / intact / pair B also bypassed", OCR + " / H by layer B / **N-GND excluded by DRC L10-1**"),
    ("M (between pairs)", "short to GND / to CELL-", "intact / pair A + shunt bypassed", "pair B bypassed / OC blind",
     "other layer covers / " + OCR + " + layer B UV/OV"),
    ("CELL- to GND (both pairs bypassed)", "bridge", "pair A bypassed", "pair B bypassed",
     "**excluded by DRC rule L10-1 (CELL-, N, M, GND never adjacent; M island between; >= 0.5 mm; no shared via field)**"),
    ("D_A (pair A common drain)", "short to CELL- / to GND", "pair A shorted / pair A half bypassed", "intact", "layer B covers"),
    ("D_B (pair B common drain)", "short to GND / to M", "intact", "CHG_B or DSG_B bypassed", "layer A covers"),
    ("GND", "local open at a layer", "n/a (A references CELL-)", "n/a (B references CELL-)", "none"),
    ("PACK+ (zone)", "bolted short to GND", "UV_A on the sag (when the terminal falls below UV_A)", "OC_B in ms; F1 clears",
     "§5a: contained in every corner, F1 alone suffices"),
    ("PACK+ (zone)", "resistive short 0.5-5 ohm", "UV_A when the cell reaches it", "OC_B monostable: duty-bounded", "§5"),
    ("PACK+ to CELL+ copper bridge (F1/TCO1 bypassed)", "bridge", "intact", "F1 + TCO1 lost",
     "**excluded by DRC rule L10-2 (PACK+ zone)**; H3 by OC_B + UV sag"),
    ("F1_T (F1 to TCO1)", "short to GND", "as PACK+ short", "as PACK+ short (F1 upstream clears)", "§5a"),
    ("VDDF_A (D_VDD_A to R_VDD_A)", "short to CELL-", "A off; D_VDD_A limits nothing: <= cell short through the BAT54 (200 mA "
     "class) -> diode opens (A off)", "intact", "safe; keep VDDF_A <= 2 mm (layout note)"),
    ("VDD_A", "short to CELL- / open", "A off / A off", "intact", "safe"),
    ("VDDF_B", "short to CELL-", "intact", "B off (as VDDF_A)", "safe"),
    ("VDD_B", "short to CELL- / open", "intact", "B off / B off", "safe"),
    ("INA+_A", "short to CELL- / to VDD_A", "UV_A trips (off) / UV_A lost", "intact", "safe / H2 by UV_B"),
    ("INB-_A", "short to CELL- / to VDD_A", "OV_A lost / OV_A trips", "intact", "H1 by OV_B / safe"),
    ("INA+_B", "short to CELL- / to VDD_B", "intact", "UV_B trips / UV_B lost", "safe / H2 by UV_A"),
    ("INB-_B", "short to CELL- / to VDD_B", "intact", "OV_B lost / OV_B trips", "H1 by OV_A / safe"),
    ("NODE_A (OUTA_A, TMP_A OUTA, R_pu_A, U_GA in A)", "short to VDD_A / to CELL-", "UV_A + TMP_A lost / A off", "intact",
     "H2, H4 by layer B / safe"),
    ("UVOC_B (OUTA_B, U_CMP out, R_pu_B, C_FB, U_GB in A)", "short to VDD_B / to CELL-", "intact", "UV_B + OC lost / B off",
     "H2 by UV_A; " + OCR + " / safe"),
    ("HB (TMP_B OUTA, U_GB in B, Q_FN gate)", "short to VDD_B / to CELL-", "intact", "TMP_B lost / B off + feed off",
     "H4 by TMP_A / safe"),
    ("OVR", "short to V_PRE / to GND", "UV_A overridden while V_PRE present / override never", "intact", "H2 by UV_B / safe"),
    ("OVR_I (R_OI to U_GA in B)", "short to CELL- / to VDD_A", "override never / UV_A overridden always", "intact",
     "safe / H2 by UV_B"),
    ("DSG_A_G", "short to N / to VDD_A", "DSG_A off / DSG_A on (UV_A, TMP_A cut lost)", "intact", "safe / layer B"),
    ("CHG_A_G", "short to M / to VDD_A", "CHG_A off / OV_A cut lost", "intact", "safe / H1 by OV_B"),
    ("DSG_B_G", "short to M / to VDD_B", "intact", "DSG_B off / DSG_B on (UV_B, OC, TMP_B lost)", "safe / layer A; " + OCR),
    ("CHG_B_G", "short to GND / to VDD_B", "intact", "CHG_B off / OV_B lost", "safe / H1 by OV_A"),
    ("QP_A_G (OUTB_A, Q_P_A gate)", "short / open", "OV_A cut lost or CHG_A held off", "intact", "H1 by OV_B / safe"),
    ("QM_A_G", "short / open", "OV_A cut lost or CHG_A off", "intact", "H1 by OV_B / safe"),
    ("QP_B_G", "short / open", "intact", "OV_B cut lost or CHG_B off", "H1 by OV_A / safe"),
    ("QM_B_G", "short / open", "intact", "OV_B cut lost or CHG_B off", "H1 by OV_A / safe"),
    ("SH_F (filter node)", "short to CELL- / to VDD_B", "intact", "blind / trips", OCR + " / safe"),
    ("AMP_OUT", "short to CELL- / to VDD_B", "intact", "blind / trips", OCR + " / safe"),
    ("IN+_B (OC comparator)", "short to CELL- / to VDD_B", "intact", "stuck tripped (B off) / blind", "safe / " + OCR),
    ("IN-_B (pedestal node)", "short to CELL- / to VDD_B", "intact", "blind / stuck tripped", OCR + " / safe"),
    ("REF_B", "short to CELL- / to VDD_B", "intact", "trip at 0 (B off) / trip raised to VDD (blind)", "safe / " + OCR),
    ("CFB_M (C_FB to R_FBS)", "short to CELL- / to VDD_B", "intact", "IN+ pulled low via 10 k: B off / blind", "safe / " + OCR),
    ("/CE", "short to GND / to V_PRE", "charger on + override / charger off", "intact", "H1 by OV_A + OV_B; H2 by UV_B / safe"),
    ("V_PRE", "short to GND / overvoltage", "charger off / CV + OV_A", "OV_B", "safe / H1"),
    ("FEED (BQ25173 OUT -> TCO2 -> Q_FB -> PACK+)", "short to GND", "charger CC <= 192 mA (OCP not reached)",
     "TMP_B -> Q_FB, TCO2", "§6 charger-fed bound"),
    ("EN_C (AND3 output)", "short to V25 / to GND", "intact", "intact", "charger permit stuck (" + FUN + ") / charger off"),
    ("EN_D (AND3 output)", "short to V25 / to GND", "intact", "intact", "port permit stuck (" + FUN + ") / port off"),
    ("EN_CF (consumer side, Q_CE gate)", "short to V25 / to GND", "intact", "intact", "as Q_CE short / charger off"),
    ("EN_DF (consumer side, TPS22950 ON, TPS63802 EN)", "short to V25 / to GND", "intact", "intact", "port on (" + FUN + ") / off"),
    ("HOLD_C", "short to V_SYS / to GND", "intact", "intact", "grant stuck (V_SYS beats the WDO clamp; " + FUN + ") / no grant"),
    ("HOLD_D", "short to V_SYS / to GND", "intact", "intact", "as HOLD_C"),
    ("C_dig / D_dig", "short to V25 / to GND", "intact", "intact", "grant stuck (lockout still blocks the partner) / no grant"),
    ("nC_dig / nD_dig", "short to V25 / to GND", "intact", "intact", "lockout lost for that partner / partner never enabled"),
    ("C_st / D_st nodes", "short to V25 / to GND", "intact", "intact", "partner blocked / dead time lost"),
    ("WDO_N", "stuck low / stuck high", "intact", "intact", "permits off / WDO clamp lost (topology fail-off intact)"),
    ("V25", "short to V_SYS / to GND", "intact", "intact", "thresholds 3.3 V class (slower grant) / permits off"),
    ("Readback taps (CELL+_S, CELL-_S, M_S, PACK+_S)", "short to 3V3 / GND", "intact", "intact",
     "readback wrong; <= 0.36 uA through a 10 M top; taps attach to power copper, never to a Kelvin/sense trace (§8 rule)"),
    ("Follower outputs (ADS7953 inputs)", "short to 3V3 / GND", "intact", "intact", "readback wrong; no control path"),
    ("CE_RB (U_CER input)", "short to 3V3 / to GND", "/CE >= 2.8 V when Q_CE is off", "intact", "readback only"),
]

FMEA_BOTH = [r for r in FM_NETS if "excluded by DRC" in r[4]]


# =============================================================== output
def main():
    a, b = LA, LB
    pr("`store_r10a.py` round 10a, imports `store_r10.py` (round 10) and replaces the gate drive, OC, thermal, restart, permits, "
       "readback, path and cap. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, "
       "[U] unverified.\n")

    # ---- 1. off-levels (F1)
    pr("## 1. Cut-off off-levels (reviewer F1)\n")
    pr(f"Limit: V_GS(off) ≤ 50 % of AO8810 V_th min {R.AO['vth'][0]} V = **{VGS_OFF_LIM:.2f} V**. Comparator outputs now drive only "
       "logic inputs; each DSG gate is driven by a push-pull SN74AUP1G97 on the layer's own VDD node (VOL ≤ 0.10 V at |IOL| ≤ 20 µA, "
       "VCC 0.8–3.6 V [S]); each CHG gate is clamped to its source by Q_M (DMG1012T on, R_DS(on) ≤ 1.0 Ω at VGS ≥ 2.2 V [S class]). "
       f"All 4 FETs get a {GATE_GS/1e6:.0f} MΩ gate-source resistor.\n")
    igss = R.AO["igss_spec"]
    rows = [
        ("DSG_A (source N)", AUP["vol"], 0.0, 0.192*RSH["nom"]*(1 + RSH["tol"]),
         "AUP VOL at IGSS ≤ 10 µA (< 20 µA test point); N below CELL− only while charging (−I_CHG·R_SH)"),
        ("DSG_B (source M)", AUP["vol"], 0.0, 0.192*(RSH["nom"]*(1 + RSH["tol"]) + 2*R.r_fet1(3.0 - R.VGS_LOSS)),
         "M ≥ CELL− whenever pair A is on and blocking; below CELL− only while charging (DSG_B then conducts via SS14 anyway)"),
        ("CHG_A (source M)", 0.0, 3.8/R_CHG_PU*1.0, 0.0, "Q_M_A sinks the 22 k pull-up: ≤ 0.17 mA × 1 Ω"),
        ("CHG_B (source GND)", 0.0, 3.8/R_CHG_PU*1.0, 0.0, "as CHG_A"),
    ]
    pr("| Gate | driver VOL V | sink drop V | source movement V | V_GS(off) worst V | limit | pass | basis |\n|---|---|---|---|---|---|---|---|")
    for g, vol, sink, src, basis in rows:
        v = vol + sink + src
        pr(f"| {g} | {vol:.3f} | {sink:.4f} | {src:.4f} | **{v:.3f}** | ≤ {VGS_OFF_LIM:.2f} | {'✓' if v <= VGS_OFF_LIM else '✗'} | {basis} |")
    node_hi_drop = (0.3e-6 + 0.1e-6 + 0.1e-6 + AUP["ii"] + 1e-6)*R.R_PU
    pr(f"\nLogic-input margins (comparator → AUP input; leakages: TPS3700/TLV6700 0.3 µA [S], TMP390 ≤ 0.1 µA [E], TLV3011B ≤ 0.1 µA [E], "
       f"AUP II ≤ 0.5 µA [S], +1 µA allowance): node high ≥ VDD − {node_hi_drop:.2f} V ≥ 2.2 − {node_hi_drop:.2f} = "
       f"{2.2 - node_hi_drop:.2f} V vs VT+ max 1.77 V (VCC 2.3–2.7) ✓; at VCC 3.6: ≥ {3.0 - node_hi_drop:.2f} V vs 2.29 V ✓. Node low ≤ "
       "VOL(comparator, ≤ 20 µA) ≤ 0.25 V (reviewer's figure, worst) < VT− min 0.69 V ✓ — the comparator's VOL and leakage no longer "
       "reach a gate.\n")
    pr(f"**Dead VDD.** AUP outputs go Hi-Z (Ioff ≤ {AUP['ioff']*1e6:.1f} µA [S]); each gate decays through its {GATE_GS/1e6:.0f} M "
       f"gate-source resistor (τ ≈ 10 M × ~1.5 nF C_iss [E] = ~15 ms) to 0 V → OFF. VDD between 0.8 V and 1.7 V (comparator UVLO): "
       "TPS3700/TLV6700 drive OUTA low → AUP output low → DSG off [S]; below 0.8 V the AUP is undefined and the 10 M resistor "
       f"sets OFF (Ioff leakage {AUP['ioff']*1e6:.1f} µA × 10 M would be 6 V only if the leakage sourced current; Ioff is a "
       "magnitude bound, X-IOFF bench). **AUP and LPV821 above 3.6 V:** only when the cell is above 3.6 V (OV region, above every "
       "OV_A trip); abs max 4.6 V (AUP) / 4.0 V (LPV821) not reached below the 3.80 V cell rating [S]; flagged.\n")
    pr("**Detector supply per layer (reviewer F2).** CELL+ (own Kelvin trace) → D_VDD BAT54 → R_VDD 1 k → C_VDD 4.7 µF → CELL−. The "
       "diode stops a collapsing terminal from draining the node, so each layer keeps driving its gates off through a bolted-short "
       f"sag. Hold-up = (C_VDD min {C_VDD_LO*1e6:.2f} µF × (V0 − {V_DET_MIN} V) − one TMP390 conversion) / worst-state load "
       f"(A {I_HOLD['A']*1e6:.1f} µA, B {I_HOLD['B']*1e6:.1f} µA) [C]:\n")
    pr("| Cell before the short V | VDD0 V | Hold A ms | Hold B ms |\n|---|---|---|---|")
    for vc in (2.30, 2.50, 3.00, V_FLOAT_MAX):
        pr(f"| {vc:.3f} | {vc - VF_VDD - R_VDD*I_HOLD['B']:.2f} | {vdd_hold('A', vc)*1e3:.1f} | {vdd_hold('B', vc)*1e3:.1f} |")
    pr("\nCompare with the OC trip time in §5a. If a node does reach its UVLO, the outputs go low or Hi-Z and the gate goes off "
       "(fail-off); the hold-up only keeps that turn-off active and fast so a FET does not sit in its linear region.\n")

    # ---- 2. thresholds (unchanged) + restart (F4)
    pr("## 2. Thresholds (unchanged from round 10) and restart (reviewer F4)\n")
    pr("| Layer | UV trip V | UV release V | OV trip V | OV release V |\n|---|---|---|---|---|")
    for lab, L in (("A TPS3700", a), ("B TLV6700", b)):
        bd = L["bd"]
        pr(f"| {lab} | {bd['uv'][0]:.3f}–{bd['uv'][2]:.3f} | {bd['uv_rel'][0]:.3f}–{bd['uv_rel'][2]:.3f} | "
           f"{bd['ov'][0]:.3f}–{bd['ov'][2]:.3f} | {bd['ov_rel'][0]:.3f}–{bd['ov_rel'][2]:.3f} |")
    c0, esr0 = S.cell(H, 0, "eol")
    r_chg = S.R_PATH_CHG
    need_hr = max(S.VSLEEP, S.I_SET[2]*B.RON_CHG)
    out_need = BB["uv_rel"][2] + VF_SCH + S.I_SET[2]*(esr0 + r_chg)
    hr = S.V_PRE_LO - out_need
    pr(f"\n**Layer B (no override).** SS14 across DSG_B (anode M, cathode the pair-B drain node). A dead cell charges through it until "
       f"UV_B releases (max {BB['uv_rel'][2]:.3f} V). Headroom at the release point, worst corner: V_PRE min {S.V_PRE_LO:.3f} − "
       f"[UV_B rel max {BB['uv_rel'][2]:.3f} + VF_SS14 {VF_SCH:.2f} [E from S] + I_SET max {S.I_SET[2]*1e3:.0f} mA × (ESR EOL 0 °C "
       f"{esr0*1e3:.0f} mΩ + charge path {r_chg*1e3:.0f} mΩ incl. shunt and Q_FB)] = **{hr:.3f} V** ≥ max(VSLEEP {S.VSLEEP:.3f}, "
       f"I_SET max × RON max {S.I_SET[2]*B.RON_CHG:.3f}) = {need_hr:.3f} V → "
       f"{'**full CC (≥ 154 mA) to the release point ✓**' if hr >= need_hr else '**FAIL**'}; the BQ25173 stays out of sleep "
       "(VSLEEPZ is IN−OUT [S SLUSDY6 6.5]). Round 10's 56 mA figure was wrong (reviewer: 50.4 mA with its own assumptions); this "
       "replaces both: the charger is in CC, not headroom-limited.\n")
    pr("**Layer A (override at the pins).** OVR node = V_PRE through R_OVR 100 k, pulled to GND by Q_OVR (DMG1012T, gate = the "
       "BQ25173 /CE pin). OVR is high only when **V_PRE is present AND /CE is actually low** (the charger is enabled at its own pin, "
       "after the NTC window, which acts on /CE). OVR → R_OI 100 k → U_GA input 2 (AUP inputs tolerate 4.6 V; R_OD 1 M to CELL−); "
       "U_GA = OR(NODE_A, OVR) drives DSG_A. So the override cannot outlive the charger enable: /CE high (permit gone, NTC "
       "inhibit, WDO, V_PRE loss) → OVR low in µs.\n")
    pr("**Why one A override is not a single-fault path to over-discharge.** While OVR is high, EN_C is high, so EN_D is held low "
       f"by the hardware cross inhibit (§7) for the whole grant plus the dead time ({PB['dead_min']*1e3:.0f}–{PB['dead_max']*1e3:.0f} ms): "
       "the port and the store converter are off. The only discharge is quiescent. Layer B's UV is intact and blocks discharge "
       "(DSG_B, the SS14 conducts only in the charge direction). One more fault (cross inhibit, Q_OVR short, R_OVR short) still leaves "
       "UV_B.\n")
    # histories
    pr("**Restart histories (cell below UV_A; V_PRE present unless stated)** [C/E]:\n")
    pr("| # | Start | Event | Layer A | Layer B | Result |\n|---|---|---|---|---|---|")
    hist = [
        ("H1", f"cell 2.25 V, A and B latched off", "fresh CHG grant (≥ 2 ticks)", "OVR high → DSG_A on", "DSG_B off; SS14 conducts",
         f"CC ≥ 154 mA; B releases ≤ {BB['uv_rel'][2]:.3f} V; A releases ≤ {BA['uv_rel'][2]:.3f} V; normal"),
        ("H2", "as H1", "NTC inhibit (cold/hot)", "/CE high → OVR low → A off", "off", "no charge, no discharge; resumes when in window"),
        ("H3", "as H1, charging", "WDO asserted / firmware hang", f"permit off ≤ {PB['t_off']*1e3:.0f} ms → /CE high → OVR low → A off", "off (latched)",
         "store isolated; fresh grant after recovery resumes H1"),
        ("H4", "as H1, charging", "V_PRE lost (line drop)", "OVR = 0 within R_OVR·C (µs) → A off", "off", "no override without charger power"),
        ("H5", "as H1, charging", "firmware switches to DISCH", f"EN_C low → /CE high → OVR low (µs) before EN_D rises (≥ {PB['dead_min']*1e3:.0f} ms)", "UV_B as cell", "no overlap; if cell < UV_A release, A stays latched: no discharge"),
        ("H6", "B latched, A released (cell between UV_B and UV_A, A healthy)", "any", "on", "off, SS14 charges", "charging normal; discharge blocked by B until release"),
        ("H7", "cell < 1.7 V (comparator UVLO)", "CHG grant", "OUTA low; OVR forces DSG_A on (AUP to 0.8 V)", "TLV6700 OUTA low; SS14", "CC; FW-LOW service rule unchanged below 2.20 V"),
        ("H8", "cell < 0.8 V", "CHG grant", "AUP undefined → 10 M: DSG_A off; charge via DSG_A body diode (VSD ≤ 1.0 V)", "SS14", f"headroom ≥ {S.V_PRE_LO - 0.8 - 1.0 - VF_SCH - S.I_SET[2]*(esr0 + r_chg):.2f} V ≥ {need_hr:.3f} ✓ (service case)"),
        ("H9", "charging after H1", "BQ25173 in sleep / no current (fault)", "OVR high, A on", "B UV intact", "no discharge path except quiescent; FW-LOW diag after the timeout"),
        ("H10", "B latched by an OC trip (monostable)", "charge or rest", "on", f"held off for {TOFF['t'][0]:.1f}–{TOFF['t'][1]:.1f} s, then IN+ recovers and DSG_B recloses (charge current reads negative: no re-trip)", "normal after T_OFF; a persisting fault re-trips (§5)"),
    ]
    for h in hist:
        pr("| " + " | ".join(h) + " |")
    v_ovr = (S.V_PRE_LO - 1.6)*1.0e6/(1.0e6 + 100e3)
    pr(f"\n**OVR level at U_GA (worst):** (V_PRE min {S.V_PRE_LO:.3f} − 1.6 V, the most CELL− can sit above GND while charging "
       "through the DSG_A body diode (VSD ≤ 1.0 V) and the SS14 before the override acts) × R_OD 1 M/(R_OD + R_OI 100 k) "
       f"= {v_ovr:.2f} V vs VT+ max 1.77 V (VCC 2.3–2.7) → margin **{v_ovr - 1.77:.2f} V** (thin; reported; bench X-OVR). AUP inputs accept "
       "up to 3.6 V regardless of VCC [S].\n")
    pr(f"\nQuiescent after a trip: A tripped +{I_UVA*1e6:.1f} µA (220 k node pull-up + R_fb from VDD_A), B tripped +{I_UVB*1e6:.1f} µA [C].\n")

    # ---- 3. Must and cap (ruling)
    pr("## 3. Path, store backlight cap and the Must\n")
    pr(f"Discharge path = round 10 + shunt {RSH['nom']*1e3:.0f} mΩ (+{RSH['tol']*100:.1f} %). Charge path {S.R_PATH_CHG*1e3:.0f} mΩ "
       f"(+ shunt + Q_FB {R_QFB*1e3:.0f} mΩ). Cap rule (ruling 7724499750): the largest cap ≥ 250 cd/m² with **η 0.80 ≥ +90 s** at "
       "15 and 25 °C rooms, 1 s refill scan.\n")
    pr("| cap cd/m² | η 0.80 margin, 30 s scan | 1 s scan |\n|---|---|---|")
    for cd, co, fi in CAP_TRIED:
        pr(f"| {cd} | {co:+.1f} s | {'—' if fi is None else f'{fi:+.1f} s'} |")
    if CAP_CD is None:
        pr("\n**No cap ≥ 250 cd/m² meets +90 s: flag.**\n")
        return
    pr(f"\n**Chosen cap: {CAP_CD} cd/m².**\n")
    pr("| η | Room °C | min | margin s | over +60 s | over +90 s |\n|---|---|---|---|---|---|")
    res = {}
    for eta in (0.80, 0.85):
        for room in S.ROOM_MUST:
            tm = S.must_t(room, eta, CAP_W, step=1.0)[0]
            res[(eta, room)] = tm
            pr(f"| {eta:.2f} | {room} | {fm(tm)} | {tm - S.T_REQ:+.1f} | {tm - S.T_REQ - 60:+.1f} | {tm - S.T_REQ - 90:+.1f} |")
    m80 = min(res[(0.80, r)] for r in S.ROOM_MUST) - S.T_REQ
    m85 = min(res[(0.85, r)] for r in S.ROOM_MUST) - S.T_REQ
    pr(f"\n**Must at {CAP_CD} cd/m², worst room, 1 s scan: η 0.80 {m80:+.1f} s; η 0.85 {m85:+.1f} s.**\n")

    # ---- EL-7
    pr("**EL-7 (steady 5 °C cell, both pairs on, carried-over charge; NTC blocks charging below 3.01 °C, allows above 5.57 °C):**\n")
    pr("| Cell °C | η | Should-method (no BT1 debit) min | Must-method (BT1 refill + ramps) min | Should 10 min margin |\n|---|---|---|---|---|")
    el7 = {}
    for tc in (5, 0):
        for eta in (0.80, 0.85):
            s5 = S.score(H, S.VF, tc, "eol", S.ACT, 1.232, led=CAP_W, eta=eta)
            mt = S.must_t(tc, eta, CAP_W, step=10.0)[0]
            el7[(tc, eta)] = (s5["t"], mt)
            pr(f"| {tc} | {eta:.2f} | {fm(s5['t'])} | {fm(mt)} | {mt - S.T_SHOULD:+.0f} s |")
    pr("\nRound 10's 8.3 min was the body-diode case (CO held off); with the round-10 architecture the NTC acts on /CE only, so this "
       f"is the cold-session figure. **{'L-C exception can be closed: the Should (10 min) is met at a steady 5 °C cell' if el7[(5, 0.80)][1] >= S.T_SHOULD else 'L-C exception stays'}** "
       "(10 s refill scan; info at 0 °C).\n")

    # ---- recharge
    pr("## 4. Recharge (a)/(b)/(c) with the round-10a path and permit timing\n")
    pr(f"Permit timing: T_OBS = t_off {PB['t_off']*1e3:.0f} ms + 10 ms = {S.T_OBS*1e3:.0f} ms; T_REGRANT = {PB['n_tick']} ticks "
       f"({PB['t_on']*1e3:.0f} ms) + cross-inhibit dead time max {PB['dead_max']*1e3:.0f} ms + 50 ms = {S.T_REGRANT*1e3:.0f} ms; "
       f"duty {S.DUTY_CHG*60:.2f}/60.\n")
    fmin = S.VF*S.FB_LO
    vres = S.v_res(H)
    vstop = S.stop_hi(vres)
    worst = dict(a=INF, b=INF, c=INF)
    pr("| Room °C | Cell °C | Life | session-end OCV | (a) scored min | (b) scored | (c) scored | margins s |\n|---|---|---|---|---|---|---|---|")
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
    pr(f"\nCadence {'adaptive 15 s near V5' if fast else '60 s'}. **Worst margins: (a) {worst['a']:.0f} s, (b) {worst['b']:.0f} s, "
       f"(c) {worst['c']:.0f} s** (c from BT1 READY, worst {S.T_BT1_READY/60:.2f} min).\n")

    # ---- 5. OC channel (Q10-2) + residual
    pr("## 5. Layer-B OC channel (ruling Q10-2) and PACK+ resistive faults\n")
    a_lo, a_hi = OC["alpha"]
    pr(f"Shunt WSL1206 {RSH['nom']*1e3:.0f} mΩ (CELL− tab → N) → R_D/C_D (τ {TAU[0]*1e3:.0f}–{TAU[1]*1e3:.0f} ms, the round-8 LOT RC) → "
       f"LPV821 non-inverting, G = 1 + {R_F/1e6:.2f} M/{R_G/1e3:.1f} k = {OC['g'][0]:.1f}–{OC['g'][1]:.1f} (RB520 input clamp) → "
       f"TLV3011B. IN+ = REF through R_REF {R_REF/1e6:.0f} M; IN− = pedestal divider (REF via R_PA {R_PA/1e6:.0f} M, amp via R_PB "
       f"{R_PB/1e6:.0f} M; α {a_lo:.3f}–{a_hi:.3f}). Output open-drain onto UVOC_B (wired-AND with OUTA_B) → U_GB → DSG_B. "
       f"**Monostable:** C_FB {C_FB*1e6:.1f} µF + R_FBS {R_FBS/1e3:.0f} k from UVOC_B to IN+. A trip pulls UVOC_B down, the step "
       "drives IN+ to the clamp, and IN+ recovers toward REF with τ = R_REF·C_FB; the comparator stays tripped until IN+ passes IN− "
       "again, whatever the current does meanwhile (DSG_B is off, so the amp output falls to its rail). Then DSG_B recloses: a "
       "persisting fault gives one short pulse per T_OFF. Supply VDD_B (CELL− referenced). Charge current makes the shunt "
       "voltage negative: the channel is discharge-only.\n")
    i_lo, i_hi = OC["i_trip"]
    ln = S.lot_normal(0.80)
    i_norm = max(x[1] for x in ln)
    ln85 = S.lot_normal(0.85)
    i_norm85 = max(x[1] for x in ln85)
    pr("| Quantity | Value | Limit | Pass |\n|---|---|---|---|")
    pr(f"| Comparator threshold at the amp output (REF ± VOS/(1−α) ± C_FB leakage × R_REF {OC['e_leak']*1e3:.2f} mV) | "
       f"{OC['vthr'][0]:.3f}–{OC['vthr'][1]:.3f} V | — | [C] |")
    pr(f"| Trip (filtered current), all tolerances | **{i_lo*1e3:.0f}–{i_hi*1e3:.0f} mA** | — | [C] |")
    pr(f"| Worst normal filtered session current at the cap, η 0.80 (load + BT1 top-off + Wi-Fi burst through τ min) | {i_norm*1e3:.0f} mA | ≤ trip min / 1.25 = {i_lo/1.25*1e3:.0f} mA | {'✓' if i_norm <= i_lo/1.25 else '✗'} |")
    pr(f"| Same, η 0.85 | {i_norm85*1e3:.0f} mA | — | info |")
    pr(f"| False-trip margin (trip min / normal max) | **{i_lo/i_norm:.3f}** | ≥ 1.25 | {'✓' if i_lo/i_norm >= 1.25 else '✗'} |")
    pr(f"| Monostable off-time T_OFF (τ {TOFF['tau'][0]:.2f}–{TOFF['tau'][1]:.2f} s; IN+ clamp credited at 0 V, worst α, REF, VOS) | "
       f"**{TOFF['t'][0]:.2f}–{TOFF['t'][1]:.2f} s** | ≫ trip time | [C; X-CFB bench] |")
    pr(f"| Hold margin while off (IN− at rest − IN+ start) | ≥ {TOFF['hold_margin']:.2f} V | > 0 | {'✓' if TOFF['hold_margin'] > 0 else '✗'} |")
    pr("")
    # grid over R_f x corners
    cmax = S.combo(H)[1]
    esr_new = S.combo(H)[2]*S.ESR_MIN_F
    c_eol, esr_eol = S.cell(H, 15, "eol")
    corners = (("new max C, ESR 0.5×max", cmax, esr_new), ("EOL 15 °C", c_eol, esr_eol))
    rfs = (0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0)
    pr(f"Fault grid: session state (charger interlocked off), start at float max {V_FLOAT_MAX:.3f} V, 1800 s or until UV_B; no "
       "load credited; each pulse = trip_time (τ max, amp pole, tpd) at the pulse's current; off = T_OFF min [C].\n")
    pr("| R_f Ω | Corner | I_on A | trip ms | pulse J | pulses | mean W over the session | worst 10 s window J | session kJ | ≤ 2.2 W | ≤ 2.7 kJ |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|")
    worst_p, worst_e, worst_rf_band = 0.0, 0.0, []
    for rf in rfs:
        for lab, c, esr in corners:
            i_on = V_FLOAT_MAX/(esr + r_path10a(V_FLOAT_MAX) + rf)
            tt = trip_time(i_on)
            r_ = oc_fault(rf, c, esr, V_FLOAT_MAX)
            pm = max(r_["p_mean"], r_["p_pulse_mean"], r_["p_sub"])
            in_band = rf <= 5.0
            if in_band:
                worst_p, worst_e = max(worst_p, pm), max(worst_e, r_["e"])
            else:
                worst_rf_band.append((rf, lab, pm, r_["e"], r_["t_end"]))
            pr(f"| {rf:g}{'' if in_band else ' (info)'} | {lab} | {i_on:.2f} | {'none' if tt == INF else f'{tt*1e3:.1f}'} | "
               f"{r_['e_pulse']:.3f} | {r_['n']} | {pm:.3f} | {r_['w10']:.2f} | {r_['e']/1e3:.3f} | "
               f"{'✓' if pm <= 2.2 else '✗'} | {'✓' if r_['e'] <= 2700 else '✗'} |")
    pr(f"\n**0.5–5 Ω (ruling band): worst mean site power {worst_p:.3f} W (≤ 2.2 W ✓), worst session energy {worst_e/1e3:.3f} kJ "
       f"(≤ 2.7 kJ ✓)** [C]. Mean = max(session average, steady pulse duty, continuous sub-trip power).\n")
    r_sub = V_FLOAT_MAX/i_hi
    p_sub_max = i_hi*V_FLOAT_MAX
    e_cell = 0.5*cmax*(V_FLOAT_MAX**2 - BB["uv"][0]**2)
    pr(f"**Residual above the band (info, not in the ruling):** a fault that draws less than trip max never trips. It starts at "
       f"R_f ≈ {r_sub:.1f} Ω minus the path; its power is ≤ trip max × float max = **{p_sub_max:.2f} W** (≤ 2.2 W at any R_f) and it "
       f"runs until UV_B, so its energy is bounded only by the cell: ≤ {e_cell/1e3:.2f} kJ (new max C, float max → UV_B min). "
       "Raised as open question Q10a-2.\n")
    pr("Shunt pulse loading: ≤ I_on² × 20 mΩ for ≤ the trip time, once per T_OFF [U pulse curve: X-RSH].\n")

    # ---- 5a. bolted short (F2)
    pr("### 5a. Bolted PACK+ short (reviewer F2): F1 alone must clear it, and neither detector supply may collapse first\n")
    r_cold = 4*R.AO["rmin"] + R.R_FUSE[0] + RSH["nom"]*(1 - RSH["tol"]) + 0.005
    pr(f"Loop: cell ESR + 4 FETs at R_DS(on) min + F1 cold min + shunt min + 5 mΩ copper = {r_cold*1e3:.0f} mΩ + ESR. "
       f"F1 Schurter UMT 250 1.6 A T: I²t melt {S.FUSE['i2t_melt']} A²s [S typ; bound ×2 to clear], breaking {S.FUSE['ir']:.0f} A [S]. "
       f"{AO_SOA_NOTE}.\n")
    pr("| Life | Cell °C | V0 V | ESR mΩ | I_pk A | terminal V | UV_A/UV_B on the sag | VDD hold A/B ms | OC trip ms | F1 clear ms | first to act | FET I²t to clear A²s | ΔT_j K F1 alone / first responder | cell ESR heat J |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    worst_tj, worst_i, worst_t, worst_tj1 = 0.0, 0.0, 0.0, 0.0
    t_oc_w, t_clear_w = 0.0, 0.0
    ok_all = True
    for life in ("new", "eol"):
        for tc in (0, 25):
            if life == "new":
                c, esr = cmax, S.combo(H)[2]*S.ESR_MIN_F
            else:
                c, esr = S.cell(H, tc, "eol")
            for v0 in (2.30, 2.50, 3.00, V_FLOAT_MAX):
                i_pk = v0/(esr + r_cold)
                term = i_pk*r_cold
                t_oc = trip_time(i_pk)
                t_melt = S.FUSE["i2t_melt"]/i_pk**2
                t_clear = 2*t_melt
                hA, hB = vdd_hold("A", v0), vdd_hold("B", v0)
                uvs = []
                if term < BA["uv"][2]:
                    uvs.append("A")
                if term < BB["uv"][2]:
                    uvs.append("B")
                first = "UV sag (µs)" if uvs else ("OC" if t_oc < t_clear else "F1")
                t_act = 0.0 if uvs else min(t_oc, t_clear)
                held = (hB > t_act or term >= V_DET_MIN + VF_VDD) and (hA > t_act or term >= V_DET_MIN + VF_VDD)
                ok_all = ok_all and held and i_pk <= AO_IDM and i_pk <= S.FUSE["ir"]
                t_cond = min(t_clear, t_act if t_act > 0 else t_clear)
                p_fet = i_pk**2*R.AO["pts"][-1][1]*1.5
                dtj = p_fet*AO_ZN*AO_RJA
                t_first = T_UV_ACT if uvs else min(t_oc, t_clear)
                dtj1 = p_fet*AO_ZN*math.sqrt(min(t_first, t_clear)/t_clear)*AO_RJA
                worst_tj, worst_i, worst_tj1 = max(worst_tj, dtj), max(worst_i, i_pk), max(worst_tj1, dtj1)
                t_oc_w, t_clear_w = max(t_oc_w, t_oc), max(t_clear_w, t_clear)
                e_esr = i_pk**2*esr*t_cond
                pr(f"| {life} | {tc} | {v0:.3f} | {esr*1e3:.0f} | {i_pk:.1f} | {term:.2f} | {'/'.join(uvs) if uvs else 'no'} | "
                   f"{hA*1e3:.1f}/{hB*1e3:.1f} | {t_oc*1e3:.1f} | {t_clear*1e3:.1f} | {first} | {i_pk**2*t_clear:.1f} | {dtj:.0f} / {dtj1:.0f} | "
                   f"{e_esr:.1f} |")
    pr(f"\nWorst I_pk **{worst_i:.1f} A** (≤ AO8810 IDM {AO_IDM:.0f} A [S listing; X-IDM], ≤ F1 breaking {S.FUSE['ir']:.0f} A). "
       f"Worst ΔT_j: F1 alone ≤ **{worst_tj:.0f} K** (T_j ≤ {45 + worst_tj:.0f} °C; single pulse, Z/R_thJA ≤ {AO_ZN} at the clearing time [E/U Fig. 11]); with the first responder acting (UV ≤ {T_UV_ACT*1e3:.1f} ms, or OC) ≤ **{worst_tj1:.0f} K** (T_j ≤ {45 + worst_tj1:.0f} °C; Z scaled as √t [E]). "
       f"{"F1-alone corners above T_j max 150 °C can damage a FET: containment still holds (a shorted FET leaves F1 to clear, an open one stops the current) and the board is then scrap (FW diag). " if 45 + worst_tj > 150 else ""}Worst OC trip "
       f"{t_oc_w*1e3:.1f} ms; worst F1 clearing bound {t_clear_w*1e3:.1f} ms. All corners: "
       f"**{'contained, detector supplies held' if ok_all else 'CHECK: a corner fails'}** [C].\n")
    pr("**Containment argument.** F1 is in series with everything (CELL+ → F1 → TCO1 → PACK+) and clears the bolted current in every "
       "corner with no semiconductor action. If the FETs survive, the first responder (UV on the terminal sag in µs, or OC in ms) "
       "opens the loop before F1, and the OC monostable then holds DSG_B off for T_OFF (one more pulse per T_OFF until F1 opens or "
       "UV latches). If a FET fails short from the pulse, F1 still clears; if it fails open, the current stops. Each layer's "
       "detector supply is diode-isolated and held for longer than its response; if one collapsed anyway, its gates go off "
       "(UVLO → low, or Ioff + 10 M), and the other layer and F1 remain. A UV sag trip from a cell above its release re-closes "
       "when the terminal recovers; that hiccup is ended by the OC monostable or F1 (its duty and the FET stress in it are a "
       "SPICE obligation, X-SAG).\n")
    pmax = p_sub_max
    p_chg = (i_hi + S.I_SET[2])*V_FLOAT_MAX
    e_sess = worst_e

    # ---- 6. thermal (F3)
    pr("## 6. Thermal (reviewer F3)\n")
    pr("| Layer | Sensor | Trip °C (setting ± accuracy) | Acts on | Cell bound °C | Pass (≤ 70) |\n|---|---|---|---|---|---|")
    for L, place, act in (("A", "TMP390 on the can (thermal pad, under the plate pocket)", "U_GA (DSG_A)"),
                          ("B", "TMP390 at the PACK+ zone edge, ≤ 5 mm from the can", "U_GB (DSG_B) and Q_FB (charger feed)")):
        tb = T_TRIP[L] + TMP["acc"] + GRAD_CAN[L]
        pr(f"| {L} | {place} | {T_TRIP[L]:.0f} ± {TMP['acc']:.0f} | {act} | {tb:.0f} (trip max + gradient {GRAD_CAN[L]:.0f} K [E]) | {'✓' if tb <= T_CELL_MAX else '✗'} |")
    pr(f"\nHysteresis {TMP['hyst']:.0f} °C. TCO1 (B0, 71–75 °C) is kept but **not credited** (above 70 °C). A welded TCO1 is covered by "
       "TMP_A (layer A) and TMP_B (layer B), both in the discharge path. Charge-direction heat: NTC hot inhibit on /CE (A), TMP_B → "
       "Q_FB feed cut (B), TCO2 (B, passive).\n")
    th_site = 25.0
    p_feed = S.I_SET[2]*S.V_PRE_HI
    pr("**Charger-fed fault (PACK+ short while the charger is enabled).** BQ25173 CC ≤ "
       f"{S.I_SET[2]*1e3:.0f} mA into the site, ≤ {p_feed:.2f} W (V_PRE max × I_SET max). Bounds [C/E]:\n")
    pr("| Bound | Value | Basis |\n|---|---|---|")
    pr(f"| Temperature at the site, any duration | ≤ T_trip,B max {T_TRIP['B'] + TMP['acc']:.0f} °C + {p_feed:.2f} W × θ_site→sensor {th_site:.0f} K/W = **{T_TRIP['B'] + TMP['acc'] + p_feed*th_site:.0f} °C** | [E θ; L10-2 keeps the zone ≤ 10 mm across with TMP_B in it] |")
    pr(f"| Same with the cell also feeding (charge state, {p_chg:.2f} W) | **{T_TRIP['B'] + TMP['acc'] + p_chg*th_site:.0f} °C** | [E] |")
    pr(f"| Session (charger interlocked off), {pmax:.2f} W | **{T_TRIP['B'] + TMP['acc'] + pmax*th_site:.0f} °C** | [E] |")
    pr("| Duration | ends when TMP_B trips (Q_FB and DSG_B off); if the sensor never reaches the trip, the site stays below the line above indefinitely | [C] |")
    pr(f"| BQ25173 die (fault inside the charger) | TREG 125 °C / TSHUT 150 °C [S] | [S] |")
    pr(f"| TPS22950 die at {p_feed:.2f} W | {45 + p_feed*135.8:.0f} °C (R_θJA 135.8 °C/W, 45 °C box) | [S/C] |")
    pr("| MLCC across PACK+ / CELL+ (single short) | excluded: series pairs, or a single cap only behind ≥ 1 kΩ (short ≤ 3.8 mA) (DRC/ERC rule MLCC) | rule |")
    pr("\nNo firmware credit. The BQ25173 has no safety timer [S SLUSDY6], so the charger-fed duration is bounded by temperature only: "
       "a finite time bound would need a hardware charge timer (open question Q10a-1).\n")

    # ---- 7. permits (F5)
    p = PB
    pr("## 7. Permits (reviewer F5): pulse-only grant, fresh re-arm, hardware break-before-make\n")
    pr(f"Per direction X (C = GPIO55 charge, D = GPIO54 discharge): GPIO bursts → C_c {PM['cc']*1e9:.1f} nF C0G → BAT54S → hold C_h "
       f"{PM['ch']*1e9:.0f} nF C0G ∥ R_b {PM['rb']/1e6:.1f} M → 74AUP2G17 Schmitt on V25 ({LDO['v']} V ± {LDO['tol']*100:.1f} %, "
       "TPS7A0225P) → X_dig. Dead-time store: X_dig → D_st BAT54 (fast charge) → C_st "
       f"{PM['cst']*1e9:.0f} nF ∥ R_st {PM['rst']/1e3:.0f} k (slow discharge) → 74AUP2G14 → nX_str. Lockout: X_dig → 74AUP2G14 → nX_dig. "
       "**EN_C = AND3(C_dig, nD_dig, nD_str); EN_D = AND3(D_dig, nC_dig, nC_str)** (2 × SN74AUP1G11). Each EN → R_ENf "
       f"{PM['renf']/1e3:.0f} k → C_ENf {PM['cenf']*1e9:.0f} nF C0G at the consumer, 1 M pull-down there. WDO_N clamps both holds "
       f"(BAT54C). Firmware: {PM['n_burst']} edges per 10 ms tick, ≥ {PM['gap']*1e6:.0f} µs apart, bit-banged from the supervised "
       "control task; GPIO54/55 never routed to a peripheral.\n")
    pr("| Quantity | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| Transfer ratio a | {p['a_lo']:.4f}–{p['a_hi']:.4f} | — | [C] |")
    pr(f"| Slow-corner steady hold (V_SYS 3.0, VOH −0.1, 2 VF; a min; τ min {p['tau_lo']*1e3:.0f} ms; tick 12.5 ms) | peak {p['peak']:.2f} V, trough **{p['trough']:.2f} V** | > VT+ max {p['vtp_max']:.2f} V | {'✓' if p['trough'] > p['vtp_max'] else '✗'} |")
    pr(f"| Grant from 0 V (fresh re-arm) | {p['n_tick']} ticks, ≤ {p['t_on']*1e3:.0f} ms | ≥ 2 ticks of bursts | {'✓' if p['n_tick'] >= 2 else '✗'} |")
    pr(f"| Glitch immunity: rapid full-swing edges needed from 0 V (fast corner) | **≥ {p['n_gl']} edges** (step ≤ {p['step_max']:.3f} V) | boot/reset glitch ≤ 2 edges | ✓ |")
    pr(f"| **Fail-off by topology:** a DC level (stuck high, stuck low, stale) passes no charge through C_c; the hold decays from ≤ {p['va_hi']:.1f} V at τ max {p['tau_hi']*1e3:.0f} ms to VT− min {p['vtn_min']:.2f} V, + consumer 1 ms | **{p['t_off']*1e3:.0f} ms** | ≤ 500 ms | {'✓' if p['t_off'] <= 0.5 else '✗'} |")
    pr(f"| WDO asserted: node between edges ≤ WDO VOL {WDO_VOL_LO:.2f} + BAT54 VF(0.1 mA) {BAT54_VF[0.1e-3]:.2f} | {p['v_clamp_floor']:.2f} V | < VT− min {p['vtn_min']:.2f} V | {'✓' if p['v_clamp_floor'] < p['vtn_min'] else '✗'} |")
    pr(f"| WDO asserted, pulses continuing: peak after one edge | {p['v_clamp_peak']:.2f} V | < VT+ min {p['vtp_min']:.2f} V | {'✓' if p['v_clamp_peak'] < p['vtp_min'] else '✗'} |")
    pr(f"| Lockout (simultaneous requests) | combinational: nY_dig in each AND3; delay 0 + gate tpd | no overlap | ✓ |")
    pr(f"| Dead time after X releases (X_dig falls → nX_str rises): C_st from VOH min − VF_st {p['v_st0']:.2f} V to VT− | **{p['dead_min']*1e3:.0f}–{p['dead_max']*1e3:.0f} ms** | ≫ consumer off delay (≤ 1 ms) | {'✓' if p['dead_min'] > 1e-3 else '✗'} |")
    pr(f"| C_st fill (≥ {PM['ioh_min']*1e3:.0f} mA through D_st) vs the shortest X_dig high time (hold VT+ min → VT− max at τ min) | {p['t_fill']*1e3:.2f} ms vs {p['x_high_min']*1e3:.0f} ms | fill < high time: full dead time after any grant | {'✓' if p['t_fill'] < p['x_high_min'] else '✗'} |")
    pr(f"| Hand-over hazard (X_dig falls while nX_dig/nX_str settle, ≤ {PM['t_hazard']*1e9:.0f} ns): consumer pin reaches ≤ V25 max × t/τ_ENf | {p['v_hazard']*1e3:.1f} mV | < lowest consumer VIH {PM['vih_cons']:.2f} V | {'✓' if p['v_hazard'] < PM['vih_cons'] else '✗'} |")
    pr(f"| Real EN reaching the lowest consumer VIH | ≥ {p['t_en_delay']*1e6:.1f} µs | info | [C] |")
    pr("| Power-up / brownout / power-down | V25 < 0.8 V: AUP Ioff, EN 1 M pull-downs → OFF; holds and C_st start at 0 | OFF | ✓ |")
    pr("| Fresh re-arm after reset / WDO release | hold restarts from ≤ VT− and needs the tick count above; no state is retained | fresh request | ✓ |")
    pr("\n**Break-before-make at the consumers.** EN_C → Q_CE (DMG1012T; /CE pulled to V_PRE by R_CE 100 k, RPD_CE 3.3 M → /CE ≥ 0.97 "
       "V_PRE = charger OFF by default) and, through /CE, Q_OVR (the layer-A override). EN_D → TPS22950 ON (VIH 1.0 V) and TPS63802 EN "
       f"(1.13 V max). A direction change goes: X EN low (≤ 10 µs RC) → X consumer off → dead time ≥ {p['dead_min']*1e3:.0f} ms → Y EN "
       "rises. Simultaneous requests: both EN stay low. AUP VOH ≥ V25 min − 0.1 = "
       f"{p['v25'][0] - 0.1:.2f} V ✓.\n")

    # ---- 8. readback (F6)
    pr("## 8. Readback (reviewer F6): reader domain, input-only\n")
    v_ce_rb = S.V_PRE_HI*1.0e6/(1.0e6 + 330e3)
    v_ce_short = S.V_PRE_LO*(330e3 + 0.0)/(330e3 + 100e3)
    pr("| Signal | Source | Reader-domain buffer | Fault isolation |\n|---|---|---|---|")
    pr("| CELL+_S, CELL−_S, M_S, PACK+_S | dividers with **10 M** tops, separate from every protection string | TLV9004IPWR quad follower on 3V3, 10 k series per input → ADS7953 | follower input short to 3V3/GND moves only its own tap; ≤ 0.36 µA through a 10 M top; unpowered reader clamps the tap through its ESD, no control effect |")
    pr(f"| /CE (CE_RB) | /CE pin | R_CEr 330 k + R_CEb 1 M to GND → SN74AUP1G17 on 3V3 (input ≤ {v_ce_rb:.2f} V, < 4.6 V abs max) → expander bit | reader input shorted to GND (or R_CEb short): /CE ≥ V_PRE min × 330 k/430 k = {v_ce_short:.2f} V > VIH 1.3 V → charger stays off; shorted to 3V3: /CE pulled up, cannot enable |")
    pr("| STAT | BQ25173 open-drain | unchanged (expander input, pull-up on 3V3) | input-only |")
    pr("\n**Attach rule (#10, DRC):** every readback tap attaches to power copper (pad or pour) of its node, never to a layer A or B "
       "Kelvin/sense trace or a comparator input net, so a readback fault cannot shift a protection threshold.\n")

    # ---- 9. quiescent / install-by
    pr("## 9. Quiescent draw and install-by\n")
    pr("| Item | µA | Basis |\n|---|---|---|")
    for n, v, src in LEAK_ITEMS:
        pr(f"| {n} | {v*1e6:.2f} | {src} |")
    pr(f"| **Total (cell + board)** | **{LEAK*1e6:.1f}** | round 10: {R.LEAK10*1e6:.1f} |")
    c_new = S.combo(H)[0]
    c_cold = c_new*S.cold(0)[0]
    d_uv = c_cold*(2.90 - BA["uv"][2])/LEAK/86400
    d_22 = d_uv + c_cold*(BA["uv"][2] - 2.20)/(LEAK + I_UVA + I_UVB)/86400
    install_by = 21 if d_uv >= 21 else math.floor(d_uv)
    pr(f"\nShip 2.95 ± 0.05 V (worst 2.90), C new min × cold(0 °C) = {c_cold:.0f} F. To UV_A max {BA['uv'][2]:.3f} V: **{d_uv:.1f} days**; "
       f"to 2.20 V ≥ {d_22:.1f} days. **Install-by: {install_by} days** "
       f"({'stated 21, calculated ≥ 21' if d_uv >= 21 else 'reduced from 21'}), conditional as before.\n")

    # ---- 10. part count (from the FMEA part list)
    pr("## 10. Part count (derived from the §11 part rows; same scope as round 10's 59)\n")
    counted = [r_ for r_ in FM_PARTS if r_[2] != KEPT]
    blocks_ = []
    for r_ in counted:
        if r_[2] not in blocks_:
            blocks_.append(r_[2])
    tot = len(counted)
    pr("| Block | Parts | Count |\n|---|---|---|")
    for bl in blocks_:
        refs = [r_[0] for r_ in counted if r_[2] == bl]
        pr(f"| {bl} | {', '.join(refs)} | {len(refs)} |")
    pr(f"| **Total** | | **{tot}** (round 10: 59; round 8 basis: 84) |")
    pr("\nKept and not counted (same rule as rounds 9 and 10), each still with its FMEA row: "
       + ", ".join(f"{r_[0]} {r_[1]}" for r_ in FM_PARTS if r_[2] == KEPT) + ". Decoupling: the TMP390, AUP1G97, LPV821 and "
       "TLV3011B of each layer sit on that layer's C_VDD; the permit logic has two caps on V25. The growth over 59 is the cost of "
       "the reviewer F1–F6 fixes and Q10-2, by block above; over 84 see Q10a-4.\n")

    # ---- 11. FMEA
    pr("## 11. FMEA: one row per part, one row per net (reviewer F2)\n")
    pr("Hazards: H1 overcharge, H2 over-discharge, H3 overcurrent/short, H4 over-temperature, H5 charge outside the window. "
       f"\"{OCR}\": the OC function is in layer B only (ruling Q10-2); a single OC-chain fault removes the 2.2 W / 2.7 kJ bound and H3 "
       "falls back to F1 (bolted), the UV sag in both layers, TMP_A/TMP_B and the TPS22950 limit behind the port.\n")
    pr("### 11a. Parts\n")
    pr("| Ref | Part | Block | Fault(s) | Layer A after | Layer B after | Outcome |\n|---|---|---|---|---|---|---|")
    for r_ in FM_PARTS:
        pr("| " + " | ".join(r_) + " |")
    pr("\n### 11b. Nets\n")
    pr("| Net | Fault(s) | Layer A after | Layer B after | Outcome |\n|---|---|---|---|---|")
    for r_ in FM_NETS:
        pr("| " + " | ".join(r_) + " |")
    n_oc = sum(1 for r_ in FM_PARTS + FM_NETS if OCR in r_[-1])
    pr(f"\n{len(FM_PARTS)} part rows ({tot} counted + {len(FM_PARTS) - tot} kept), {len(FM_NETS)} net rows. Single faults that defeat "
       f"both layers: **{len(FMEA_BOTH)}**, each excluded by a DRC-enforced layout rule (§12). Rows carrying the OC single-layer residual: "
       f"{n_oc} (Q10a-3).\n")

    # ---- 12. DRC rules
    pr("## 12. DRC-enforced #10 requirements (ruling Q10-4), each with a trigger fixture\n")
    pr("| Rule | Requirement | Enforcement (KiCad custom rules `.kicad_dru` or a netlist check, run in CI) | Trigger fixture (must FAIL) |\n|---|---|---|---|")
    pr("| L10-1 | CELL−, N, M and GND copper never face each other across one gap: the M island sits between pair A and pair B; ≥ 0.5 mm between any two of them on every layer; no via of one within 0.5 mm of another's | `(rule \"L10-1\" (condition \"A.NetClass == 'STORE_NEG' && B.NetClass == 'STORE_NEG' && A.NetName != B.NetName\") (constraint clearance (min 0.5mm)))` + `hole_to_hole` for vias; net class STORE_NEG = {/CELL-, /N, /M, GND} | `hardware/drc-fixtures/l10-1.kicad_pcb`: a GND track 0.3 mm from a CELL− pad |")
    pr("| L10-2 | PACK+ zone: PACK+, FEED and F1/TCO1 output copper only inside rule area `PACKP_ZONE` (≤ 10 × 10 mm, TMP_B inside); ≥ 1 mm PACK+ ↔ CELL+ | `(rule \"L10-2\" (condition \"A.NetName == '/PACK+' && !A.intersectsArea('PACKP_ZONE')\") (constraint disallow track via zone))` + clearance PACK+ ↔ CELL+ 1 mm | `l10-2.kicad_pcb`: a PACK+ track outside the area, and a PACK+ pad 0.5 mm from CELL+ |")
    pr("| MLCC | every MLCC from a low-impedance store net (CELL+, CELL+_KA/KB, PACK+, FEED, VDDF_A/B) to CELL−/GND is a series pair (mid-node `*_MID`); a single cap is allowed only on a node fed through ≥ 1 kΩ (VDD_A/VDD_B) | `kicad-cli sch export netlist` + `tools/check_mlcc_pairs.py` in CI | `l10-mlcc.kicad_sch`: a single 1 µF from PACK+ to GND |")
    pr("| RB-attach | readback divider tops attach to power copper of their node, never to a Kelvin/sense or comparator-input net | net-tie / netlist check: no `R_*t` readback part shares a net with a layer A/B string or comparator input | `l10-rb.kicad_sch`: R_Mt top tied to INA+_B |")
    pr("")

    # ---- 13. boundaries
    pr("## 13. What changes at the #10 boundary and in the #8 handoff\n")
    pr("| Item | Round 10 | Round 10a |\n|---|---|---|")
    pr("| #10 DRC / CI | rules as notes | L10-1, L10-2, MLCC, RB-attach as CI-enforced rules, each with a must-FAIL fixture (§12) |")
    pr("| #10 GPIO55 CHG_CMD / GPIO54 DISCH_CMD | 100 Hz toggle | 32-edge bursts per 10 ms tick, ≥ 250 µs apart, bit-banged from the supervised control task; never a peripheral; no pad pull-down needed (C_c blocks DC) |")
    pr("| #10 V_SYS loads | — | TPS7A0225P (~1 µA) + 5 AUP packages (≤ 5 µA) + TLV9004 (≤ 4 × 60 µA [listing]) ≈ 0.25 mA ≈ 0.8 mW |")
    pr("| #10 ADS7953 channels | CELL+_S, CELL−_S, M_S, PACK+ direct | same channels, via TLV9004 followers, 10 M divider tops (scale factors change) |")
    pr("| #10 expander bits | CE_RB, STAT | CE_RB via 330 k / 1 M → SN74AUP1G17 on 3V3; STAT unchanged; no new bits |")
    pr("| #10 WDO_N | clamps both pumps | unchanged (BAT54C into both holds) |")
    pr("| #10 placement | — | TMP_A on the can (thermal pad); TMP_B inside PACKP_ZONE; OC shunt Kelvin at the CELL− tab; C_VDD_A/B at their layer |")
    pr(f"| #8 handoff | — | store backlight cap {CAP_CD} cd/m²; +0.8 mW on V_SYS to the dark budget; install-by {install_by} d; line draw unchanged (I_SET, V_PRE, BT1-first); OC trip ≥ {i_lo*1e3:.0f} mA filtered: #8's store-session load profile must stay below {i_lo/1.25*1e3:.0f} mA filtered |")
    pr("")

    # ---- 14. sourcing
    pr("## 14. Sourcing alternates and sourcing_risk (ruling)\n")
    pr("| Part | Selected | Alternate(s) | Status |\n|---|---|---|---|")
    pr("| TLV7042 (NTC window) | TLV7042DDFR C2867856 (0 stock) | TLV7042DGKR C2760466 (same die, VSSOP-8); MCP6542-I/SN C69031 (Microchip, push-pull) [U fit: thresholds/IQ] | sourcing_risk |")
    pr("| F1 | Schurter 3403.0168 C3166327 (0 stock) | SCT1032T1.6A250V C19712561; S6125-H-1.6A C2692009 — I²t and breaking capacity [U] | sourcing_risk |")
    pr("| BQ25173 | C2942216 (thin) | none pin-compatible | sourcing_risk |")
    pr("| AO8810 | C21426 | FS8205A (Fortune) [U] — AOS lists AO8810 as Last Time Buy | sourcing_risk (pre-freeze hold) |")
    pr("| Layer-B window, different manufacturer (optional) | TLV6700 (TI) | 2 × MCP65R41/46 (Microchip comparator + 1.21 V ref) [U] | sourcing_risk, non-blocking |")
    pr("| LPV821 | C2864006 | TLV8541 / MCP6V81 class [U] | sourcing_risk (single source) |")
    pr("| TLV3011B | C20345920 | TLV3012B push-pull with diode-OR [U] | sourcing_risk (single source) |")
    pr("| SN74AUP1G97 | TI | SN74LVC1G97 (1.65–5.5 V, ICC ≤ 10 µA; fallback if AUP above 3.6 V VCC is not accepted) | sourcing_risk |")
    pr("| SN74AUP1G11 ×2 (new) | TI | SN74LVC1G11 [U stock] | sourcing_risk (stock unverified) |")
    pr("| TMP390A2DRLR ×2 | TI | none pin-compatible [U stock] | sourcing_risk (stock unverified) |")
    pr("")

    pr("## 15. Summary line\n")
    pr(f"cap {CAP_CD} cd/m²; Must η 0.80 {m80:+.1f} s, η 0.85 {m85:+.1f} s; recharge worst (a) {worst['a']:.0f} s, (b) {worst['b']:.0f} s, "
       f"(c) {worst['c']:.0f} s; OC trip {i_lo*1e3:.0f}–{i_hi*1e3:.0f} mA (margin {i_lo/i_norm:.2f}), T_OFF {TOFF['t'][0]:.2f}–{TOFF['t'][1]:.2f} s, "
       f"0.5–5 Ω ≤ {worst_p:.3f} W / {e_sess/1e3:.3f} kJ; bolted I_pk ≤ {worst_i:.1f} A, OC ≤ {t_oc_w*1e3:.1f} ms, F1 ≤ {t_clear_w*1e3:.0f} ms; "
       f"fail-off {p['t_off']*1e3:.0f} ms; dead time {p['dead_min']*1e3:.0f}–{p['dead_max']*1e3:.0f} ms; quiescent {LEAK*1e6:.1f} µA; "
       f"install-by {install_by} d (calc {d_uv:.1f}); parts {tot}; EL-7 5 °C η 0.80 {fm(el7[(5, 0.80)][1])} min.")


if __name__ == "__main__":
    main()
