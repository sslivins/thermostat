"""Energy-store upsizing study, round 5 (issue #9). Calculated, not measured.

Round 5 (review #9 7714070377 F1-F6, lead rulings #9 7714082773):
  - Protection is a standard single-cell protection IC driving a back-to-back N-FET pair, low side:
    ABLIC S-82A1ABT-I6T1U (VCU 3.750, VDL 2.400 V, discharge OC 40 mV, short 60 mV, charge OC -40 mV on a
    33 mOhm R3) + TI CSD83325L common-drain dual N-FET. The IC replaces the round-4 discrete chain (INA186,
    TLV7041 reverse trip, REF35250, LM66100, DMP1022 pairs, TPS3840 UV1/UV2/OV2/PL24, LVC1G74 latch, V_OK).
  - Fuse: Schurter UMT 250 T 1.6 A (3403.0168.xx, UL 200 A @ 63 VDC), sized against the IC short response.
  - Hardwired NTC window kept as an override on the IC's charge FET gate (CO), window B (can >= 0 C).
  - Firmware ends every session at a burst-minimum terminal >= 2.50 V (ADC tolerance included); the IC's
    VDL (2.340-2.455 V) is the single-fault backstop above the 2.2 V minimum allowed.
  - FW-5: no BT1 recharge while the store discharges (ACT+H removed from the Must).
  - V5/V15 declared from a rest OCV (charge paused 2 s); no current-taper rule.
  - Recharge from a cut-off to 5 min restored <= 45 min (ruling); (a) and (b) scored at 15 and 25 C rooms.

Environment (Stefan, #9, round 4): room 0-25 C powered or unpowered; Must >= 15 min at a 15-25 C room, Should
>= 10 min at 5 C; cell = room + self-heating rise (credited only where stated).

Imports buffer.py (throttle, VBUCK, loads, LED driver) and envelope.py; reads store_prices.json.
stdlib only:  python store_upsize.py > store_upsize.out.md

Tags on every input:
  [S] sourced: manufacturer datasheet (document, revision, section) or a dated distributor listing
  [C] calculated here or in an imported model
  [E] engineering estimate or design choice, to be confirmed
  [U] unverified: no primary source for this part; a proxy or assumption is used
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = sys.argv[:1]                 # buffer.py reads argv[1] as its step count
import buffer as B                      # noqa: E402
from envelope import TX_mA, LED_mA      # noqa: E402

INF = float("inf")

# =============================================================== 1. load envelope
RX_W = 0.394            # continuous Wi-Fi RX, rail W [C holdup_e2.py / rework.py RX]
TX_W = TX_mA(0.377)     # 21 dBm TX burst, rail W (377 mA + 10 %) [S S31 DS v0.6 Tab 5-5 via envelope.py]
TXAVG = B.L["TXAVG"][0] # 2 % TX already inside REST_AWAKE / REST_DARK [C buffer.py]
D_TX = 0.05             # FW-TX1: TX airtime <= 5 % in every 200 ms window [S contract line-cap row]
T_BURST = 0.010         # TX burst length bound inside a 200 ms window [E, FW-TX1 5 % of 200 ms]
RADAR_AWAKE, RADAR_DARK = 2.96e-3, 17.18e-3   # W at VBUCK max, radar island on VBUCK [C cr3_radar.out.md s4]
P_SET = {"L1 1.30 W": 1.30, "contingency 1.232 W": 1.232}   # throttle set points [S contract L1]
ETA_SB = 0.85           # TPS63802 store -> V_BR [E: SLVSEU9D Fig 10-9 reads 0.90-0.93 typ; no published minimum; bench gate]
VBR_REG = (3.00*0.99*0.998, 3.00, 3.00*1.01*1.002*1.01)   # TPS63802 V_BR set: FB +-1 %, 0.1 % divider, +1 % PFM [E]
CD_PER_MA = 300/78      # 78 mA = the 300 cd/m2 floor on the minimum panel; linear in current [E, buffer.py / UX]
HOLD_W = B.L["HOLDCHG"][0]


def led_w_cd(cd):
    """Driver input W at V_BR for a luminance, linear in LED current [E]."""
    return LED_mA(cd/CD_PER_MA)*0.85/0.83          # same driver basis as buffer.led_w [C buffer.py]


LED_300_W = B.led_w(B.LED_FLOOR)     # 78 mA, the store backlight cap (UX: min(user, ALS, night cap, 300))
LED_400_W = led_w_cd(400)            # UX: state the EOL runtime at 400 cd/m2
LED_DEG_W = led_w_cd(40)             # UX ruled degraded ceiling 40 cd/m2 (~10.4 mA)
T_REQ, T_SHOULD, T_CUT = 900.0, 600.0, 2700.0


def radio(rx_frac=1.0):
    """Average radio rail W: TX for D_TX of the time, RX for rx_frac of the rest."""
    return (1 - D_TX)*rx_frac*RX_W + D_TX*TX_W


ACT = B.REST_AWAKE - TXAVG + radio() + RADAR_AWAKE
ENVELOPES = [  # key, label, rest W (VBUCK side, includes radar)
    ("LEG", "round 1 legacy: REST awake (2 % TX, no RX), no radar", B.REST_AWAKE),
    ("ACT", "active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope)", ACT),
    ("ACT+H", "ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state)", ACT + HOLD_W),
]
BT1_F, BT1_V, BT1_VLO = 15.0, 2.5, 0.0   # hold-up cell F, TPS61094 charge target V, empty (bound) [S buffer.py / envelope.py CHG]
BT1_I = 0.050*0.8                        # TPS61094 ICHG 50 mA -20 % [S SLVSFH6C ICHG_ACY via envelope.py]


def branch_w(rest, p_set):
    """Line power into V_BR while throttled: (I_CAP min - I_rest) x V_BR min; >= 0 [C buffer.py s5 method]."""
    imin = B.throttle(p_set)[0]
    return max(0.0, imin - rest/B.VBUCK_MIN)*VBR_REG[0]


def p_cell(led_w, rest, p_set, eta=ETA_SB):
    """Converter input power (store side) for a backlight load at V_BR."""
    return max(0.0, led_w - branch_w(rest, p_set))/eta


def p_step(eta=ETA_SB):
    """Converter input power step during a TX burst (the throttle gives the burst to the rest; the store makes up) [C]."""
    return (TX_W - RX_W)/eta


# =============================================================== 2. store
PARTS = {
 "HSH1840": dict(mpn="HSH1840-3R8857-R", c=850, tol=0.20, esr=0.070, leak=70e-6, tmax=70, tmin=-25, vmin=2.2, vrated=2.5,
                 wh=0.967, isc=54.3, icont=4.25, i3s=28.0, vsurge=4.35, src="Eaton ELX1491 (01/2025)"),
 "HS1225": dict(mpn="HS1225-3R8127-R", c=120, tol=0.20, esr=0.200, leak=7e-6, tmax=70, tmin=-15, vmin=2.2, vrated=None,
                wh=0.160, isc=19, icont=0.6, i3s=None, vsurge=4.0, src="Eaton TD 11043 (11/2021)"),
}
EOL_C, EOL_ESR = 0.70, 2.0      # endurance end criteria dC <= 30 %, ESR <= 200 % [S ELX1491 life row]
ESR_MIN_F = 0.5                 # no published minimum ESR; fault-current basis 0.5 x initial DC max [E]


def cold(t):
    """C and ESR factors below 25 C, anchored on the HSH -25 C row (dC <= 50 %, ESR <= 1000 %) [S ELX1491];
    linear in T for C, log-linear for ESR [E shape]. 1.0 at or above 25 C."""
    if t >= 25:
        return 1.0, 1.0
    f = (25 - t)/50.0
    return 1 - 0.5*f, 10**f


def combo(keys):
    ps = [PARTS[k] for k in keys]
    c = sum(p["c"]*(1 - p["tol"]) for p in ps)
    cmax = sum(p["c"]*(1 + p["tol"]) for p in ps)
    g = sum(1/p["esr"] for p in ps)
    return c, cmax, 1/g


def cell(keys, t_amb, life):
    c0, cmax, r0 = combo(keys)
    cf, rf = cold(t_amb)
    if life == "eol":
        return c0*cf*EOL_C, r0*rf*EOL_ESR
    if life == "new-max":
        return cmax*cf, r0*rf
    return c0*cf, r0*rf


# =============================================================== 3. protection IC, FETs, sense resistor, fuse
# ABLIC S-82A1A Series Rev.2.4_00, S-82A1ABT-I6T1U (SNT-6A): Table 2 thresholds; Table 6 (-20..+60 C, design-guaranteed)
# accuracies; delays x0.55..x2.0 of nominal (Table 4 combination 14) [S]. Low-side: cell- -> R3 -> FET1 (DO) -> FET2 (CO) -> EB-.
IC = dict(
    vcu=(3.715, 3.750, 3.777), vcl=(3.535, 3.600, 3.657),       # overcharge detect / release, V
    vdl=(2.340, 2.400, 2.455), vdu=(2.490, 2.600, 2.705),       # overdischarge detect / release, V
    vdiov1=(0.037, 0.040, 0.043), vshort=(0.040, 0.060, 0.080), # discharge OC / load short on VINI, V
    vciov=(0.037, 0.040, 0.043),                                # charge OC magnitude (VINI <= -VCIOV), V
    tcu=(0.55, 1.0, 2.0), tdl=(0.035, 0.064, 0.128), tdiov1=(0.035, 0.064, 0.128),
    tshort=(154e-6, 280e-6, 560e-6), tciov=(4.4e-3, 8e-3, 16e-3),
    v0inh=(0.7, 1.7),            # 0 V battery charge inhibition voltage, V
    vdd_min=1.5,                 # VDSOP1 min operating VDD-VSS, V
    r_out=(2.5e3, 10e3, 30e3),   # RCOH/RCOL/RDOH/RDOL, Ohm
    i_ope=5e-6, i_od=1e-6, i_pdn=0.1e-6,   # operating max, overdischarge (power-down) bounds, A [S Table 6 / summary]
)
R1_IC, C1_IC, C1_EFF = 1.0e3, 1.0e-6, 0.70   # VDD filter at the datasheet maxima (R1 <= 1 k, C1 <= 1.0 uF, Table 13) [S];
                                             # C1 X7R 0805 25 V: tolerance, 3.8 V bias, temperature -> >= 70 % [E]
R2_IC = 470.0                                # VM series R, Table 13 typ [S]
R3_NOM, R3_TOL = 0.033, 0.013                # WSL2512R0330FEA 1 % + TCR 75 ppm/K x 40 K [S Vishay WSL / E]
R3 = (R3_NOM*(1 - R3_TOL), R3_NOM, R3_NOM*(1 + R3_TOL))
# TI CSD83325L (SLPS652): RS1S2(on) of the pair at IS 5 A, 25 C, max: VGS 2.5 V 23 mOhm, 3.8 V 13, 4.5 V 11.9 [S];
# VGS(th) 0.7-1.4 V [S]; Qg(4.5 V) max 10.9 nC [S]; ISM 52 A pulsed [S]; VS1S2 12 V [S].
RFET_PTS = [(2.5, 0.023), (3.8, 0.013), (4.5, 0.0119)]
FET_HOT = 1.30            # RDS(on) at the board's warmest session (<= 45 C junction) [E: typical 1.3 per 100 K slope is lower]
FET_VTH = (0.7, 1.0, 1.4)
FET_QG, FET_ISM = 10.9e-9, 52.0
R_FET_MIN = 0.007         # pair at VGS 3.8 V, cold, typical-low [E] (fault-current basis)
VGS_DROP = 0.15           # gate-to-cell drop: CO through 100 k R_G (IGSS [U]) and the VINI/R3 offset [E]
VF_BODY = 0.80            # FET body diode at 0.15-0.6 A, cold [E: datasheet VSD 0.8 V typ class]
FUSE = dict(mpn="3403.0168.11 / .24", fam="Schurter UMT 250 T 1.6 A", i_n=1.6, i2t_melt=5.89, ir=200.0, v=63, ir_iec=100.0,
            src="Schurter UMT 250 data sheet (UL 248-14: 200 A @ 63 VAC/DC; IEC 60127-4: 100 A @ 125 VDC; I2t at 10 In)")
R_FUSE = (0.039, 0.0775, 0.1875)   # cold min [E: 0.5 x typ, Schurter S-1], typ 124 mV/1.6 A, max 300 mV/1.6 A at In [S]
R_TRACE_DIS, R_TRACE_MIN = 0.010, 0.005


def r_fet(vgs, hot=True):
    """Max RS1S2(on) of the pair vs VGS; linear between datasheet points; below 2.5 V +110 %/V [E]."""
    if vgs <= RFET_PTS[0][0]:
        r = RFET_PTS[0][1]*(1 + 1.1*(RFET_PTS[0][0] - vgs))
    else:
        r = RFET_PTS[-1][1]
        for (v0, r0), (v1, r1) in zip(RFET_PTS, RFET_PTS[1:]):
            if v0 <= vgs <= v1:
                r = r0 + (vgs - v0)*(r1 - r0)/(v1 - v0)
                break
    return r*(FET_HOT if hot else 1.0)


def r_path(vt):
    """Discharge path outside the cell at terminal vt: R3 max + FET pair + fuse max (hot) + copper [C/E]."""
    return R3[2] + r_fet(vt - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS


def i_band(v):
    """(min, max) current for a VINI threshold triple [C]."""
    return v[0]/R3[2], v[2]/R3[0]


# --------------------------------------------------------------- BST: backup short trip on the cell-side island (round 5)
# TLV7031 (push-pull, SOT-23-5 / X2SON) powered from the cell through a Schottky D_B with a 10 uF hold cap C_B, referenced to
# VSS (cell-). IN+ = VM node (EB-) via 10 k / 1 nF; IN- = k x V_B (10 M / 750 k). OUT drives Q_K (N-FET, source VSS, drain on
# the FET1 gate behind R_DO 2.2 k from the IC DO pin). Latches while VM is high (load/short holds EB- up); releases when the
# charger pulls VM negative (body-diode charge) or the load goes away -- the same release rule as the IC.
BST_K = (750e3*0.99/(10e6*1.01 + 750e3*0.99), 750e3*1.01/(10e6*0.99 + 750e3*1.01))
BST_VF = (0.10, 0.35)        # D_B Schottky at <= 2 uA, 0-40 C [E; part-specific curve to be cited at schematic]
BST_VIO = 0.008              # TLV7031 VIO max [S SLVSE13J 5.7]
BST_VCC_MIN = 1.6            # TLV7031 minimum supply [S SLVSE13J]
BST_ICC = 0.9e-6             # TLV7031 ICC max [S SLVSE13J 5.7]
BST_TAU = 10e-6              # VM input filter 10 k x 1 nF [E design]
BST_VGS_LOW = 1.9            # FET gate drive at the deepest normal excursion (fault-path table) for the nuisance check [C]


def bst_trip_max(v0):
    """Highest load current needed to trip the BST at cell OCV v0 (min loop R, highest threshold) [C]."""
    thr = BST_K[1]*(v0 - BST_VF[0]) + BST_VIO
    return thr/(R3[0] + R_FET_MIN)


def bst_thr_min(v0):
    return BST_K[0]*(v0 - BST_VF[1]) - BST_VIO


BST_LEAK = BST_ICC + 3.65/(10e6*0.99 + 750e3*0.99)   # comparator + threshold divider at float max [C]


R_PATH_CHG = R3[2] + r_fet(3.0) + R_FUSE[2] + R_TRACE_DIS    # charge path [C/E]

# =============================================================== 4. firmware thresholds
FB_LO, FB_HI = 0.99*0.998, 1.01*1.002       # BQ25173 FB 0.8 V +-1 % [S SLUSDY6 6.5], 0.1 % divider
VF = 3.35                                   # design float [E design, round 3]
ADC_TOL = 0.0065                            # cell sense (differential, both terminals): ADS7953 offset + gain + INL 0.23 % [S SLAS605C 7.5]
                                            # + REF3125 0.2 % initial + 20 ppm/C x 50 K [U] + divider pair 0.1 % [E]
RELAX = 0.010                               # rest-OCV relaxation after charging, 2 s rest [E]; Must is scored from float min - RELAX
V_WORK = 2.50                               # Eaton minimum rated working voltage [S ELX1491]
V_END_SET = V_WORK*(1 + ADC_TOL)            # firmware: reserve ends when the burst-min reading <= this -> true >= 2.500 V [C]
V_END_LATE = V_END_SET/(1 - ADC_TOL)        # the highest true terminal at which it can end (ADC reads low) [C]
DEG_S, RES_FLOOR_J = 60.0, 0.779            # UX reserve s at 40 cd/m2 [UX #9 7711679764]; contract L5 reserve J [S]
RISE_MIN, RISE_NOM, RISE_MAX = 2.0, 4.0, 12.0   # K powered self-heating [E mechanical-concept s7; ruled 2/4/12 until TH2]
ROOM_MUST, ROOM_SHOULD, ROOM_MIN, ROOM_MAX = (15, 25), 5, 0, 25
T_RES = (25, 15, 5)                         # cell C at which the reserve is enforced (EOL), no rise credit
DUTY_CHG = 58.0/60.0                        # charge paused 2 s per minute for the rest-OCV reading [E design]


def discharge(c, esr, v0, v_stop, p, dt=0.25, tmax=7200, eta=ETA_SB, burst=True, xv=0.0):
    """Constant-power discharge: ideal C + cell ESR + path R(V) + an optional series diode drop xv. p is the converter
    input power. Firmware senses the cell terminal (Kelvin, ahead of the fuse) and stops on the burst minimum
    (ADC min-hold over each 200 ms window [E FW-LOW]): v - i*esr - (burst step)*esr <= v_stop.
    Returns (t_s, ocv_end, i_end, collapsed)."""
    v, t, i = v0, 0.0, 0.0
    if p <= 0:
        return tmax, v, 0.0, False
    while t < tmax:
        vt = v - i*esr
        rt = esr + r_path(vt)
        ve = v - xv
        disc = ve*ve - 4*rt*p
        if disc <= 0:
            return t, v, i, True
        i = (ve - math.sqrt(disc))/(2*rt)
        vt = v - i*esr
        dip = (p_step(eta)/max(vt - i*r_path(vt) - xv, 0.5))*esr if burst else 0.0
        if vt - dip <= v_stop:
            return t, v, i, False
        v -= i*dt/c
        t += dt
    return t, v, i, False


def score(keys, vf, t_amb, life, rest, p_set, led=None, eta=ETA_SB, ures=None, start=None, xv=0.0):
    """Seconds of active screen from float min - RELAX to the earliest firmware V_RES stop, and the reserve after it:
    from the lowest V_RES stop (ADC reads high) to the latest V_END stop (ADC reads low) at 40 cd/m2 [C]."""
    c, r = cell(keys, t_amb, life)
    led = LED_300_W if led is None else led
    p = p_cell(led, rest, p_set, eta)
    vres = ures if ures is not None else v_res(keys, vf)
    v0 = vf*FB_LO - RELAX if start is None else start
    t, ocv, i, col = discharge(c, r, v0, vres/(1 - ADC_TOL), p, eta=eta, xv=xv)
    p_deg = p_cell(LED_DEG_W, rest, p_set, eta)
    # reserve start: OCV when the burst-min terminal equals vres/(1 + tol)
    vt_lo = vres/(1 + ADC_TOL)
    step_i = p_step(eta)/max(vt_lo - xv - 0.1, 0.5)
    ocv_r = vt_lo + (i + step_i)*r
    tr, ocv_e, _, _ = discharge(c, r, ocv_r, V_END_LATE, p_deg, eta=eta, xv=xv)
    tr0, _, _, _ = discharge(c, 1e-3, vt_lo, V_END_LATE, p_deg, eta=eta, xv=xv)    # ESR -> 0 corner
    return dict(t=t, ocv=ocv, i=i, collapsed=col, c=c, r=r, p=p, tres=min(tr, tr0), p_deg=p_deg,
                e_res=0.5*c*(ocv_r**2 - ocv_e**2))


_VRES = {}


def v_res(keys, vf=VF):
    """Lowest V_RES set point (10 mV grid) whose reserve meets DEG_S and RES_FLOOR_J at EOL for every T_RES cell
    (no rise credit), worst set point (1.232 W) and the ACT envelope."""
    k = (tuple(keys), vf)
    if k in _VRES:
        return _VRES[k]
    v = round(V_END_LATE + 0.01, 2)
    while v < 3.3:
        if all((lambda s: s["tres"] >= DEG_S and s["e_res"] >= RES_FLOOR_J)(score(keys, vf, tc, "eol", ACT, 1.232, ures=v))
               for tc in T_RES):
            break
        v = round(v + 0.01, 2)
    _VRES[k] = v
    return v


def eta_breakeven(keys, vf, t_amb, rest, p_set, target=T_REQ):
    lo, hi = 0.5, 1.0
    for _ in range(30):
        m = (lo + hi)/2
        if score(keys, vf, t_amb, "eol", rest, p_set, eta=m)["t"] >= target:
            hi = m
        else:
            lo = m
    return hi


# =============================================================== 5. life (sensitivity only: hold H-STORE-LIFE)
K_V = {"central 0.212 V/doubling": 0.212, "weak 0.33 V/doubling [E]": 0.33, "no voltage benefit (floor)": None}
SUP_H = 1000.0          # h at 3.8 V and 70 C to dC <= 30 %, ESR <= 200 % [S ELX1491]


def life_y(part, vf, t, k):
    h = SUP_H*2**((PARTS[part]["tmax"] - t)/10.0)
    if k:
        h *= 2**((3.8 - vf*FB_HI)/k)
    return h/8766.0


# =============================================================== 6. charger
V_PRE = 3.76                                  # TPS61023 output (BQ25173 input) [E design]
V_PRE_LO = V_PRE*0.975*0.998                  # VREF 580 mV min (-2.5 %) [S SLVSF14B 6.5], 0.1 % divider
V_PRE_HI = V_PRE*1.025*1.002*(601/595)        # VREF 610 mV max, + the PFM typ offset 601/595 as a bound [S typ / E bound]
ETA_PRE = 0.85                                # TPS61023 3.25-3.5 V -> 3.72 V, 0.1-0.2 A [E lower bound]
V_BR_DPM = 3.25                               # V_BR regulation point of the charge-current loop [E design]
V_BR_FREE = B.V_BR_LMIN                       # 3.30 V: V_BR with the throttle out of limit [S buffer.py]
IQ_IN = 0.6e-3 + 0.1e-3                       # BQ25173 IQ_IN max charging [S SLUSDY6] + TPS61023 [E]
VSLEEP = 0.175 + 0.080                        # BQ25173 VSLEEPZ max + hysteresis [S SLUSDY6 6.5]
R_ISET = 1.74e3                               # 154/172/192 mA (K_ISET 270/300/330) [C, round 5; line loop limits it]
I_SET = tuple(k/r for k, r in zip(B.KISET, (R_ISET*1.01, R_ISET, R_ISET*0.99)))
C_VBR_ADD = 54e-6        # raw V_BR capacitance added: TPS63802 COUT ~44 uF + TPS61023 CIN 10 uF [E]
I_OS = (0.360, 0.406, 0.459)   # TPS2553 RILIM 64.9 k, rev 9 baseline [S hw/cr3-radar @ 0253714 va_rev9.out.md]
I_CHG_S5 = (0.135, 0.165)      # S5 baseline BQ25173 charge current band on V_BR [S energy-buffer.md]


def i_branch(i_chg, vbr):
    return V_PRE_HI*i_chg/(ETA_PRE*vbr) + IQ_IN


def i_avail(p_set, rest_dark, hold=False):
    i = B.throttle(p_set)[0] - rest_dark/B.VBUCK_MIN
    if hold:
        i -= HOLD_W/B.VBUCK_MIN
    return i


def rest_dark(d_rx=None):
    """Dark REST (VBUCK side, incl. radar). None = contract REST_DARK (2 % TX). d_rx = RX duty under the
    bounded-RX FW rule, with TX at the FW-TX1 5 % cap."""
    if d_rx is None:
        return B.REST_DARK + RADAR_DARK
    return B.REST_DARK - TXAVG + radio(d_rx) + RADAR_DARK


def i_chg_guar(p_set, rest, hold):
    ia = i_avail(p_set, rest, hold)
    return min(I_SET[0], max(0.0, (ia - IQ_IN)*ETA_PRE*V_BR_DPM/V_PRE_HI))


def v_for(c, r, p, v_stop, secs):
    """OCV from which a constant-power discharge lasts `secs` to the burst-min v_stop."""
    lo, hi = v_stop, 3.8
    for _ in range(40):
        m = (lo + hi)/2
        if discharge(c, r, m, v_stop, p, dt=0.5, tmax=secs + 5)[0] >= secs:
            hi = m
        else:
            lo = m
    return hi


# --------------------------------------------------------------- NTC charge window (override on the CO gate)
NTC_R25, NTC_B, NTC_RTOL, NTC_BTOL = 10e3, 3988.0, 0.01, 0.01   # B57861S0103F040 [S TDK S861]; Beta model [E]
NTC_RPU, NTC_RPU_TOL, NTC_STR_TOL = 10e3, 0.01, 0.001          # pull-up 1 %, threshold string 0.1 % ratio [E design]
CMP_VIO, CMP_HYS = 0.008, (0.003, 0.025)                       # TLV7042 VIO max, VHYS min/max [S SLVSE13J 5.9]
V33_MIN = 3.2
COLD_CAN_B, COLD_CAN_A, HOT_CAN = 0.0, 5.0, 55.0   # window B (selected, conditional on Eaton E-3), A (comparison), hot [E]
NTC_OFFSET, NTC_LAG = 1.0, 2.0        # K: attachment offset and lag [E; bench gate]


def ntc_x(t, rf=1.0, bf=1.0, pf=1.0):
    r = NTC_R25*rf*math.exp(NTC_B*bf*(1/(t + 273.15) - 1/298.15))
    return r/(r + NTC_RPU*pf)


def ntc_t(x, rf=1.0, bf=1.0, pf=1.0):
    lo, hi = -60.0, 150.0
    for _ in range(60):
        m = (lo + hi)/2
        if ntc_x(m, rf, bf, pf) > x:
            lo = m
        else:
            hi = m
    return (lo + hi)/2


def ntc_edges(t_nom):
    x0 = ntc_x(t_nom)
    edges = {"T rising": [], "T falling": []}
    for rf in (1 - NTC_RTOL, 1 + NTC_RTOL):
        for bf in (1 - NTC_BTOL, 1 + NTC_BTOL):
            for pf in (1 - NTC_RPU_TOL, 1 + NTC_RPU_TOL):
                for sf in (1 - NTC_STR_TOL, 1 + NTC_STR_TOL):
                    for vio in (-CMP_VIO, CMP_VIO):
                        for hy in CMP_HYS:
                            xt = x0*sf + vio/V33_MIN
                            edges["T rising"].append(ntc_t(xt - hy/2/V33_MIN, rf, bf, pf))
                            edges["T falling"].append(ntc_t(xt + hy/2/V33_MIN, rf, bf, pf))
    rng = {k: (min(v), max(v)) for k, v in edges.items()}
    allv = edges["T rising"] + edges["T falling"]
    return min(allv), max(allv), rng


def pick_ntc(cold_can=COLD_CAN_B):
    lim_cold = cold_can + NTC_OFFSET + NTC_LAG
    lim_hot = HOT_CAN - NTC_OFFSET - NTC_LAG
    tc = lim_cold
    while ntc_edges(tc)[0] < lim_cold:
        tc = round(tc + 0.1, 1)
    th = lim_hot
    while ntc_edges(th)[1] > lim_hot:
        th = round(th - 0.1, 1)
    return tc, th, lim_cold, lim_hot


# --------------------------------------------------------------- firmware declarations and sequences
T_BT1_READY = BT1_F*2.420/BT1_I        # empty -> READY (OCV 2.420 V) at ICHG min [C, contract BT1 READY]
V_DECL_FULL = VF*FB_LO*(1 - ADC_TOL)/(1 + ADC_TOL) - RELAX - 0.005   # highest rest-OCV threshold the slowest unit reaches [C]


def fw_thresholds(t_amb, life=None):
    """Firmware V5/V15 (true OCV) at the can temperature: max over EOL and new-max (life=None) of the OCV giving 5 / 15
    min of ACT to the earliest V_RES stop; life given: in-situ C estimate -10 % [E]. ESR = EOL max at T [C]."""
    vstop = v_res(["HSH1840"])/(1 - ADC_TOL)
    esr = combo(["HSH1840"])[2]*cold(t_amb)[1]*EOL_ESR
    out = []
    for secs in (300, 900):
        vv = []
        for lf in (("eol", "new-max") if life is None else (life,)):
            c, r = cell(["HSH1840"], t_amb, lf)
            c = c if life is None else c*0.9
            vv.append(v_for(c, max(r, esr), p_cell(LED_300_W, ACT, 1.232), vstop, secs))
        out.append(max(vv))
    if life is not None:
        # firmware uses the lower of the fixed table (max over EOL and new-max, a bound for every cell in between) and the
        # in-situ estimate: both are guaranteed, so the lower one is too [C]
        tab = fw_thresholds(t_amb)
        out = [min(a, b) for a, b in zip(out, tab)]
    return tuple(out)


T_TOP = 180.0       # s of further charging after the rest OCV first reaches V_DECL_FULL before 'full' (V15) is declared [E design]
DUTY_NEAR = 0.050   # V: the 2 s rest pause runs only when the estimate is within this of a pending threshold [E design]


def topoff_v(c, r, v0, d_cap, tsec=T_TOP):
    """OCV after tsec of the minimum guaranteed charge (BT1 top-off allowed, dark RX at d_cap) from v0, CV taper at float min."""
    v, vreg, t = v0, VF*FB_LO, 0.0
    i_g = i_chg_guar(1.232, rest_dark(d_cap), True)
    while t < tsec:
        v += min(i_g, max(0.0, (vreg - v)/(r + R_PATH_CHG)))*DUTY_CHG*1.0/c
        t += 1.0
    return v


def fw_est(v):
    """Slowest firmware rest-OCV estimate: reading low by ADC_TOL, divided by (1 + tol), minus RELAX -> <= true OCV [C]."""
    return v*(1 - ADC_TOL)/(1 + ADC_TOL) - RELAX


def charge_seq(c, r, v0, t_amb, d_cap, t0_bt1=None, t_end=None, tmax=4*3600, dt=1.0, p_set=1.232, life=None,
               cold_can=COLD_CAN_B):
    """Dark charging from OCV v0. NTC window blocks below its worst rising edge (cell = t_amb). BT1 priority while
    NOT_READY; BT1 top-off deferred until V5 is declared; dark RX duty <= d_cap until V15 is declared. Below VDL max the
    IC is in overdischarge and the charge flows through the FET1 body diode (VF_BODY in the headroom). Charge is paused
    2 s per minute (DUTY_CHG) for the rest-OCV reading. Returns dict(t5, t15, v_end, blocked)."""
    v5f, v15f = fw_thresholds(t_amb, life)
    v15d = min(v15f, V_DECL_FULL)
    vreg = VF*FB_LO
    tc_nom = pick_ntc(cold_can)[0]
    if t_amb < ntc_edges(tc_nom)[1]:
        return dict(t5=INF, t15=INF, v_end=v0, blocked=True)
    v, t, t5, t15, t_full = v0, 0.0, None, None, None
    while t < tmax:
        if t_end is not None and t >= t_end:
            break
        bt1_pri = t0_bt1 is not None and t < t0_bt1
        hold = True if bt1_pri else (t5 is not None)
        rest = rest_dark(1.0 if t15 is not None else d_cap)
        xv = VF_BODY if v < IC["vdl"][2] else 0.0
        est = fw_est(v)
        pend = [x for x, done in ((v5f, t5), (v15d, t15)) if done is None]
        duty = DUTY_CHG if (pend and est >= min(pend) - DUTY_NEAR) else 1.0
        i = min(i_chg_guar(p_set, rest, hold), max(0.0, (vreg - v)/(r + R_PATH_CHG)),
                max(0.0, (V_PRE_LO - v - xv)/(B.RON_CHG + r + R_PATH_CHG)))*duty
        if i <= 1e-6 and t5 is None:
            break
        if t5 is None and est >= v5f:
            t5 = t
        if t15 is None:
            if est >= v15f:
                t15 = t
            elif est >= V_DECL_FULL:
                t_full = t if t_full is None else t_full
                if t - t_full >= T_TOP:
                    t15 = t
        if t5 is not None and t15 is not None and t_end is None:
            break
        v += i*dt/c
        t += dt
    return dict(t5=INF if t5 is None else t5, t15=INF if t15 is None else t15, v_end=v, blocked=False)


# --------------------------------------------------------------- 3V3 / V_BR / cell-side adds (rev 10)
P_3V3_ITEMS = [
    ("TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max", 3.3*2*0.9e-6, "S SLVSE13J"),
    ("NTC divider, worst at 70 C (10 k + NTC)", None, "C"),
    ("NTC threshold string 200 k", 3.3**2/200e3, "E design"),
    ("NTC_OK pull-up 100 k (worst: output low, out of window)", 3.3**2/100e3, "E design"),
]
P_VBR_ITEMS = [
    ("BLOCK pull-up 1 M to V_BR (pulled low by Q_INV when in window)", 3.3**2/1e6, "E design"),
    ("BQ25173 /CE pull-up 100 k to V_BR (GPIO low = charge enabled)", 3.3**2/100e3, "E design"),
]
LEAK_ON = IC["i_ope"] + 0.8e-6 + 0.6e-6 + 2*1.7e-6 + BST_LEAK   # + BST; IC + BQ25173 IQ_OUT max + TPS63802 ISD max [S] + 2 sense dividers to an unpowered 3V3 [E]
LEAK_OD = IC["i_od"] + 1.7e-6 + BST_LEAK               # + BST; after a UV trip (DO off): IC + the cell- sense divider (the only return) [S/E]


def prices():
    try:
        return json.load(open(os.path.join(HERE, "store_prices.json")))
    except Exception:
        return None


# =============================================================== output
def fm(s):
    return "∞" if s == INF else f"{s/60:.1f}"


def main():
    pr = print
    H = ["HSH1840"]
    pr("`store_upsize.py` round 5, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, "
       "[C] calculated, [E] estimate/design choice, [U] unverified proxy.\n")

    # ---------------- 1
    pr("## 1. Active-touch load envelope\n")
    pr(f"LED driver input at V_BR: 300 cd/m² store cap (78 mA) {LED_300_W:.3f} W; 400 cd/m² ({400/CD_PER_MA:.0f} mA) {LED_400_W:.3f} W; "
       f"40 cd/m² degraded ceiling ({40/CD_PER_MA:.1f} mA) {LED_DEG_W:.3f} W [C]. Radio: RX {RX_W} W, TX burst {TX_W:.3f} W, FW-TX1 "
       f"{D_TX:.0%} → {radio():.4f} W. Radar on VBUCK, never on the store. Burst step at the store {p_step():.3f} W for ≤ {T_BURST*1e3:.0f} ms.\n")
    pr("| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W (converter input), 300 cd/m², η 0.85 | at 400 cd/m² | J for 15 min (300) |")
    pr("|---|---|---|---|---|---|---|")
    for key, lab, rest in ENVELOPES:
        for pn, ps in P_SET.items():
            pr(f"| {key}: {lab} | {rest:.4f} | {pn} | {branch_w(rest, ps):.4f} | {p_cell(LED_300_W, rest, ps):.4f} | "
               f"{p_cell(LED_400_W, rest, ps):.4f} | {p_cell(LED_300_W, rest, ps)*T_REQ:.0f} |")
    pr(f"\n**FW-5 (round 5):** the BT1 recharge never runs while the store discharges (gated by ¬DISCH in hardware and firmware). If BT1 "
       "is NOT_READY when the screen wakes, the session runs line-only (dimmed, 'Saving power') until BT1 is READY; ACT+H is therefore "
       "not a Must state and is shown only as the FW-5-failure case.\n")

    # ---------------- 2
    fmin, fmax = VF*FB_LO, VF*FB_HI
    vres = v_res(H)
    pr("## 2. Protection IC thresholds and firmware levels (F1, F2)\n")
    pr("S-82A1ABT-I6T1U [S ABLIC S-82A1A Rev.2.4_00 Tables 2, 4, 6 (−20…+60 °C, design-guaranteed), 13]; R3 "
       f"{R3_NOM*1e3:.0f} mΩ ±{R3_TOL:.1%} (1 % + TCR) [S/E]. Currents = VINI threshold / R3 (min over max R3, max over min R3).\n")
    pr("| Item | Nominal | Range | Requirement | Result |\n|---|---|---|---|---|")
    pr(f"| Float (BQ25173 VREG) | {VF:.3f} V | {fmin:.3f}–{fmax:.3f} V | < VCL min (no OV release cycling in normal charge) | "
       f"{'OK' if fmax < IC['vcl'][0] else 'FAIL'} (+{(IC['vcl'][0] - fmax)*1e3:.0f} mV to VCL min, +{(IC['vcu'][0] - fmax)*1e3:.0f} mV to VCU min) |")
    pr(f"| VCU overcharge detect (CO off after tCU {IC['tcu'][0]}–{IC['tcu'][2]} s) | {IC['vcu'][1]:.3f} V | {IC['vcu'][0]:.3f}–{IC['vcu'][2]:.3f} V | "
       f"max < 3.8 V rated | {'OK' if IC['vcu'][2] < 3.8 else 'FAIL'} ({(3.8 - IC['vcu'][2])*1e3:.0f} mV) |")
    pr(f"| VCL overcharge release | {IC['vcl'][1]:.3f} V | {IC['vcl'][0]:.3f}–{IC['vcl'][2]:.3f} V | > float max | "
       f"{'OK' if IC['vcl'][0] > fmax else 'FAIL'} |")
    pr(f"| VDL overdischarge detect (DO off after tDL {IC['tdl'][0]*1e3:.0f}–{IC['tdl'][2]*1e3:.0f} ms, then power-down) | {IC['vdl'][1]:.3f} V | "
       f"{IC['vdl'][0]:.3f}–{IC['vdl'][2]:.3f} V | min ≥ 2.2 V allowed; max < firmware V_END true min {V_WORK:.3f} V | "
       f"{'OK' if IC['vdl'][0] >= 2.2 and IC['vdl'][2] < V_WORK else 'FAIL'} (+{(IC['vdl'][0] - 2.2)*1e3:.0f} mV / +{(V_WORK - IC['vdl'][2])*1e3:.0f} mV) |")
    pr(f"| VDU overdischarge release (without charger) | {IC['vdu'][1]:.3f} V | {IC['vdu'][0]:.3f}–{IC['vdu'][2]:.3f} V | with a charger (VM ≤ 0) release is at VDL | info |")
    pr(f"| VDIOV1 discharge OC (tDIOV1 {IC['tdiov1'][0]*1e3:.0f}–{IC['tdiov1'][2]*1e3:.0f} ms) | {IC['vdiov1'][1]*1e3:.0f} mV | "
       f"{i_band(IC['vdiov1'])[0]:.3f}–{i_band(IC['vdiov1'])[1]:.3f} A | > normal maximum (below) | see below |")
    pr(f"| VSHORT load short (tSHORT {IC['tshort'][0]*1e6:.0f}–{IC['tshort'][2]*1e6:.0f} µs) | {IC['vshort'][1]*1e3:.0f} mV | "
       f"{i_band(IC['vshort'])[0]:.3f}–{i_band(IC['vshort'])[1]:.3f} A | — | info |")
    pr(f"| VCIOV charge OC (tCIOV {IC['tciov'][0]*1e3:.1f}–{IC['tciov'][2]*1e3:.0f} ms) | −{IC['vciov'][1]*1e3:.0f} mV | "
       f"{i_band(IC['vciov'])[0]:.3f}–{i_band(IC['vciov'])[1]:.3f} A | > charger max {I_SET[2]*1e3:.0f} mA | "
       f"{'OK' if i_band(IC['vciov'])[0] > I_SET[2] else 'FAIL'} (×{i_band(IC['vciov'])[0]/I_SET[2]:.1f}) |")
    pr(f"| 0 V charge inhibit | — | {IC['v0inh'][0]}–{IC['v0inh'][1]} V | below this the IC refuses charge (hardware) | info |")
    pr(f"| FET VGS(th) (CSD83325L) | 1.0 V | {FET_VTH[0]}–{FET_VTH[2]} V | ≤ VDL (Table 13 note) | {'OK' if FET_VTH[2] <= IC['vdl'][0] else 'FAIL'} |")
    pr("")
    pr(f"Firmware (FW-LOW, burst-min ADC reading on the cell terminal, Kelvin; ADC ±{ADC_TOL:.2%}):\n")
    pr(f"- **V_END** (end of the degraded reserve) set {V_END_SET:.3f} V → true terminal **≥ {V_WORK:.3f} V including TX bursts**, "
       f"≤ {V_END_LATE:.3f} V. In normal service the cell never goes below the 2.5 V rated working voltage, and the IC (VDL max "
       f"{IC['vdl'][2]:.3f} V) never pre-empts firmware: margin {(V_WORK - IC['vdl'][2])*1e3:.0f} mV, with no dependence on the tDL "
       "filter or a delay-reset rule.")
    pr(f"- **V_RES** (end of the counted session) set **{vres:.2f} V**: the lowest 10 mV step whose reserve (lowest V_RES stop → latest "
       f"V_END stop, 40 cd/m², EOL, cells {', '.join(str(t) for t in T_RES)} °C without rise credit) is ≥ {DEG_S:.0f} s and ≥ {RES_FLOOR_J} J.")
    tcb, thb, lcb, lhb = pick_ntc(COLD_CAN_B)
    ecb, ehb = ntc_edges(tcb), ntc_edges(thb)
    tca = pick_ntc(COLD_CAN_A)[0]
    eca = ntc_edges(tca)
    pr(f"- **NTC window B (selected, conditional on Eaton E-3):** can ≥ {COLD_CAN_B:.0f} °C + offset {NTC_OFFSET:.0f} K + lag {NTC_LAG:.0f} K = "
       f"{lcb:.0f} °C; nominal cold **{tcb:.1f} °C**, edges {ecb[0]:.2f}–{ecb[1]:.2f} °C (T rising {ecb[2]['T rising'][0]:.2f}–"
       f"{ecb[2]['T rising'][1]:.2f}); hot nominal **{thb:.1f} °C**, edges {ehb[0]:.2f}–{ehb[1]:.2f} °C [C]. Window A (can ≥ "
       f"{COLD_CAN_A:.0f} °C) for comparison: nominal {tca:.1f} °C, edges {eca[0]:.2f}–{eca[1]:.2f} °C.")
    pr(f"- NTC divider worst 3V3 draw at 70 °C {3.3**2/(NTC_RPU + NTC_R25*math.exp(NTC_B*(1/343.15 - 1/298.15)))*1e3:.2f} mW [C].\n")

    # ---------------- 3
    pr("## 3. Runtime at EOL (F4 margin ruling)\n")
    pr("EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min "
       "terminal), ACT at 1.232 W, η 0.85, 300 cd/m², path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no "
       f"rise credit** (cell = room). Rise column: cell = room + {RISE_MIN:.0f} K (information until TH2).\n")
    pr("| Store, float | Room °C | C F (EOL) | ESR Ω | **min, no rise** | margin s | reserve s | min, +2 K | 400 cd/m² min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η | ACT+H min (FW-5 failed) | path R mΩ at V_RES |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = [(f"HSH1840 @{VF:.2f} V (candidate)", H, VF), ("HSH1840 @3.30 V", H, 3.30), ("HSH1840 @3.40 V", H, 3.40)]
    must = {}
    for lab, keys, vf in rows:
        for room in (25, 15, 5, 0):
            s = score(keys, vf, room, "eol", ACT, 1.232)
            sr = score(keys, vf, room + RISE_MIN, "eol", ACT, 1.232)
            s4 = score(keys, vf, room, "eol", ACT, 1.232, led=LED_400_W)
            e80 = score(keys, vf, room, "eol", ACT, 1.232, eta=0.80)
            e90 = score(keys, vf, room, "eol", ACT, 1.232, eta=0.90)
            s13 = score(keys, vf, room, "eol", ACT, 1.30)
            sh = score(keys, vf, room, "eol", ACT + HOLD_W, 1.232)
            be = eta_breakeven(keys, vf, room, ACT, 1.232)
            must[(lab, room)] = (s, sr, s4, sh, e80)
            req = T_REQ if ROOM_MUST[0] <= room <= ROOM_MUST[1] else T_SHOULD if room == ROOM_SHOULD else None
            tag = "" if req is None else (" ✓" if s["t"] >= req + (60 if req == T_REQ else 0) else " ✗")
            pr(f"| {lab} | {room} | {s['c']:.0f} | {s['r']:.3f} | **{fm(s['t'])}**{tag} | {s['t'] - (req or T_REQ):+.0f} | {s['tres']:.0f} | "
               f"{fm(sr['t'])} | {fm(s4['t'])} | {fm(e80['t'])} | {fm(e90['t'])} | {fm(s13['t'])} | {be:.3f} | {fm(sh['t'])} | "
               f"{r_path(vres)*1e3:.0f} |")
    pr("\nMust: ≥ 15 min **+ 60 s** at a 15–25 °C room (✓/✗). Should: ≥ 10 min at a 5 °C room (margin column vs 600 s). 0 °C is information. "
       "Above 25 °C the cell model is flat.\n")
    s15 = must[(f"HSH1840 @{VF:.2f} V (candidate)", 15)]
    pr(f"**Candidate at the Must corner (15 °C room, EOL, no rise credit):** ACT **{fm(s15[0]['t'])} min ({s15[0]['t'] - T_REQ:+.0f} s)**; with "
       f"+2 K {fm(s15[1]['t'])} min ({s15[1]['t'] - T_REQ:+.0f} s); η 0.80 {fm(s15[4]['t'])} min ({s15[4]['t'] - T_REQ:+.0f} s); 400 cd/m² "
       f"{fm(s15[2]['t'])} min; ACT+H (FW-5 failed) {fm(s15[3]['t'])} min ({s15[3]['t'] - T_REQ:+.0f} s).\n")
    # declared-full guarantee
    sd = score(H, VF, 15, "eol", ACT, 1.232, start=V_DECL_FULL)
    pr(f"**Declared-full runtime:** the rest OCV of the slowest-reading unit at float min reads {V_DECL_FULL:.3f} V (ADC and RELAX "
       f"included), so a fast-reading unit can reach that estimate at a true OCV of {V_DECL_FULL:.3f} V: runtime from there at the Must "
       f"corner {fm(sd['t'])} min ({sd['t'] - T_REQ:+.0f} s) [C]. Firmware therefore declares V15 either when the estimate reaches V15_fw, "
       f"or **{T_TOP:.0f} s of further charging after** the estimate first reaches {V_DECL_FULL:.3f} V:\n")
    pr("| Room / cell °C | D | min guaranteed I mA (BT1 top-off, RX at D) | OCV after top-off | runtime min | margin s |\n|---|---|---|---|---|---|")
    for room in (15, 25):
        for d in (0.0, 0.2):
            c, r = cell(H, room, "eol")
            vt = topoff_v(c, r, V_DECL_FULL, d)
            st = score(H, VF, room, "eol", ACT, 1.232, start=vt)
            pr(f"| {room} | {d:.0%} | {i_chg_guar(1.232, rest_dark(d), True)*1e3:.0f} | {vt:.3f} | {fm(st['t'])} | {st['t'] - T_REQ:+.0f} |")
    pr("")
    # cold-inhibit body diode case
    pr("**Cold-inhibited discharge (CO held off by the NTC override, discharge through the FET2 body diode, "
       f"{VF_BODY} V [E]):** occurs only while the NTC reads below the window-B cold edge (≤ {ecb[1]:.2f} °C), i.e. a 0 °C room or a "
       "5 °C room with no self-heating.\n")
    pr("| Room / cell °C | min (CO on) | min (body diode) |\n|---|---|---|")
    for room in (5, 0):
        a = score(H, VF, room, "eol", ACT, 1.232)
        b = score(H, VF, room, "eol", ACT, 1.232, xv=VF_BODY)
        pr(f"| {room} / {room} | {fm(a['t'])} | {fm(b['t'])}{' (collapsed)' if b['collapsed'] else ''} |")
    pr("")
    eh = ehb
    tcell_max = ROOM_MAX + RISE_MAX
    pr(f"**Self-heating checks:** cell max = room 25 + {RISE_MAX:.0f} K = {tcell_max:.0f} °C; NTC hot edge min {eh[0]:.2f} °C ({eh[0] - tcell_max:+.1f} K); "
       f"Eaton 70 °C ({70 - tcell_max:+.0f} K); IC accuracy table −20…+60 °C covers it.\n")

    # ---------------- 4
    pr("## 4. Life (sensitivity only; hold H-STORE-LIFE)\n")
    tl = (ROOM_MUST[0] + RISE_NOM, ROOM_MAX + RISE_NOM, ROOM_MAX + RISE_MAX)
    pr(f"| Float | k | {tl[0]:.0f} °C | {tl[1]:.0f} °C (life case) | {tl[2]:.0f} °C (bound) |\n|---|---|---|---|---|")
    for vf in (3.30, VF, 3.40):
        for kn, k in K_V.items():
            pr(f"| {vf:.2f} V | {kn} | {life_y('HSH1840', vf, tl[0], k):.1f} | {life_y('HSH1840', vf, tl[1], k):.1f} | {life_y('HSH1840', vf, tl[2], k):.1f} |")
    pr("")

    # ---------------- 5
    pr("## 5. Charger and recharge (F4)\n")
    pr(f"V_BR → TPS61023 (V_PRE {V_PRE_LO:.3f}–{V_PRE_HI:.3f} V) → BQ25173 (/CE pulled up to V_BR, firmware GPIO enables) → fuse → cell+; "
       f"return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path {R_PATH_CHG*1e3:.0f} mΩ. Headroom at the float: V_PRE min − float max "
       f"= {V_PRE_LO - fmax:.3f} V ≥ {VSLEEP:.3f} V ({'OK' if V_PRE_LO - fmax >= VSLEEP else 'FAIL'}). Overdischarge restart (DO off, charge "
       f"through the FET1 body diode): V_PRE min − (VDL max + {VF_BODY} V) = {V_PRE_LO - IC['vdl'][2] - VF_BODY:.3f} V ≥ BQ25173 dropout "
       f"(RON × I) {B.RON_CHG*I_SET[2]:.3f} V ({'OK' if V_PRE_LO - IC['vdl'][2] - VF_BODY > B.RON_CHG*I_SET[2] else 'FAIL'}); body-diode "
       f"dissipation ≤ {VF_BODY*I_SET[2]*1e3:.0f} mW until VDL.")
    pr(f"R_ISET {R_ISET/1e3:.2f} kΩ → I_CHG {I_SET[0]*1e3:.0f}/{I_SET[1]*1e3:.0f}/{I_SET[2]*1e3:.0f} mA [C]. Branch draw at the maximum, V_BR "
       f"{V_BR_FREE:.2f} V: {i_branch(I_SET[2], V_BR_FREE):.4f} A vs {i_avail(1.232, rest_dark()):.4f} A available (DK, 1.232 W); the V_BR loop "
       "limits it where needed. Charge duty 58/60 (2 s rest per minute for the rest-OCV reading).\n")
    pr("| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |\n|---|---|---|---|---|")
    for lab, d in [("DK (contract, 2 % TX)", None)] + [(f"DK-RX D={d:.0%}", d) for d in (0.0, 0.2, 1.0)]:
        for hold in (False, True):
            pr(f"| {lab} | {rest_dark(d):.4f} | {'yes' if hold else 'no'} | {i_chg_guar(1.232, rest_dark(d), hold)*1e3:.0f} | "
               f"{i_chg_guar(1.30, rest_dark(d), hold)*1e3:.0f} |")
    pr("")
    pr("### 5b. Declarations\n")
    pr(f"Firmware declares from a **rest OCV** (charge paused 2 s, /CE high, only while the estimate is within {DUTY_NEAR*1e3:.0f} mV of a "
       "pending threshold): est = reading/(1 + tol) − RELAX ≤ true OCV. Thresholds are the lower of the fixed table (max over EOL and "
       "new-max, which bounds every cell in between) and the in-situ value (C estimate −10 %); both are guaranteed, so the lower one is. "
       f"V15 is declared at V15_fw, or where V15_fw is above what the slowest unit can read at float ({V_DECL_FULL:.3f} V) after "
       f"{T_TOP:.0f} s of further charging once the estimate reaches {V_DECL_FULL:.3f} V (§3 shows that top-off restores ≥ 15 min). No "
       "current threshold is used, so a line-limited low current cannot declare V15.\n")
    pr("| Cell °C | table: V5 / V15 | EOL in-situ | new-max in-situ | V15 rule |")
    pr("|---|---|---|---|---|")
    for ta in (25, 15, 7, 5):
        a0, a1, a2 = fw_thresholds(ta), fw_thresholds(ta, "eol"), fw_thresholds(ta, "new-max")
        rule = f"{a0[1]:.3f}" if a0[1] <= V_DECL_FULL else f"{V_DECL_FULL:.3f} + {T_TOP:.0f} s"
        pr(f"| {ta} | {a0[0]:.3f} / {a0[1]:.3f} | {a1[0]:.3f} / {a1[1]:.3f} | {a2[0]:.3f} / {a2[1]:.3f} | {rule} |")
    pr("")
    pr("### 5c. Recharge sequences\n")
    pr(f"Targets: (a) end of a 15 min session → V5 ≤ 10 min; (b) → V15 ≤ 60 min; (c) **cut-off → V5 ≤ 45 min** (ruling; line-only dimmed UI "
       "and 'Saving power' meanwhile). Cut-off start points: firmware V_END (OCV ≥ 2.500 V, rebound ignored) and the IC UV trip "
       f"(OCV = VDL min {IC['vdl'][0]:.3f} V, the fault path; DO off until VDL, body-diode charge). Scored at cell = room (no rise) "
       "and room + 2 K, EOL and new-max; window B.\n")
    pr("| Room °C | Cell °C | Life | D (dark RX until V15) | session-end OCV | (a) min | (b) min | (c) FW cut-off → V5 | IC trip → V5 (fault path, info) | BT1 empty + cut-off → V5 (info) | pass |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|")
    vstop = vres/(1 - ADC_TOL)
    d_ok = {}
    for d in (0.0, 0.1, 0.2, 0.3):
        allp = True
        for room in (25, 15):
            for ta in (room, room + RISE_MIN):
                for life in ("eol", "new-max"):
                    c, r = cell(H, ta, life)
                    pe = p_cell(LED_300_W, ACT, 1.232)
                    v_end = discharge(c, r, fmin - RELAX, vstop, pe, tmax=T_REQ)[1]
                    sa = charge_seq(c, r, v_end, ta, d, life=life)
                    sc = charge_seq(c, r, V_WORK, ta, d, life=life)
                    sh = charge_seq(c, r, IC["vdl"][0], ta, d, life=life)
                    s4 = charge_seq(c, r, V_WORK, ta, d, t0_bt1=T_BT1_READY, life=life)
                    ok = sa["t5"] <= 600 and sa["t15"] <= 3600 and sc["t5"] <= T_CUT
                    allp &= ok
                    pr(f"| {room} | {ta} | {life} | {d:.0%} | {v_end:.3f} | {fm(sa['t5'])} | {fm(sa['t15'])} | {fm(sc['t5'])} | {fm(sh['t5'])} | "
                       f"{fm(s4['t5'])} | {'✓' if ok else '✗'} |")
        d_ok[d] = allp
    good = [d for d, v in d_ok.items() if v]
    dmax = max(good) if good else None
    pr(f"\n**Bounded-RX rule:** all targets pass at 15 and 25 °C rooms, with and without rise, EOL and new-max, for dark RX duty up to "
       f"**D = {dmax:.0%}** until V15 is declared.\n" if dmax is not None else "\n**No RX duty on the grid passes every target.**\n")
    pr("**Option B at 5 °C (ruling question):**\n")
    pr("| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min | Window A charging |\n|---|---|---|---|---|---|")
    for room, rise in ((5, 0.0), (5, RISE_MIN), (5, RISE_NOM), (0, RISE_MIN), (0, RISE_NOM)):
        ta = room + rise
        c, r = cell(H, ta, "eol")
        sb = charge_seq(c, r, V_WORK, ta, dmax or 0.0, life="eol")
        sa_ = charge_seq(c, r, V_WORK, ta, dmax or 0.0, life="eol", cold_can=COLD_CAN_A)
        pr(f"| {room} | {rise:.0f} | {ta:.0f} | {'blocked' if sb['blocked'] else 'enabled'} | {fm(sb['t5'])} | {'blocked' if sa_['blocked'] else 'enabled'} |")
    pr(f"\nWindow B charges only where the cell is above its worst rising edge **{ecb[2]['T rising'][1]:.2f} °C**. In a steady 5 °C room "
       f"that needs ≥ {ecb[2]['T rising'][1] - 5:.2f} K of powered self-heating: inside the ruled {RISE_MIN:.0f} K minimum, but the rise is "
       "an estimate until TH2. **So Option B does not guarantee charging at 5 °C by tolerance alone; with no rise credit the 10 min "
       "Should is met on carried-over charge** (self-discharge below).\n")

    # ---------------- 6
    pr("## 6. Protection numbers (F1, F2, F3)\n")
    c_new, cmax, r0 = combo(H)
    c_eol = c_new*EOL_C
    i_coc = i_band(IC["vciov"])[1]
    dv_ov = i_coc*IC["tcu"][2]/c_eol
    pr("### 6a. Charge side (F1): every source, every converter mode\n")
    pr(f"- Any current into the cell passes FET2 (CO) and R3. The IC stops it at VCU max {IC['vcu'][2]:.3f} V after ≤ tCU {IC['tcu'][2]} s; at "
       f"any current ≤ the charge-OC max {i_coc:.3f} A the overshoot is ≤ {i_coc:.3f} A × {IC['tcu'][2]} s / {c_eol:.0f} F (EOL) = "
       f"{dv_ov*1e3:.1f} mV → **OCV ≤ {IC['vcu'][2] + dv_ov:.3f} V < 3.8 V** [C]. Above {i_coc:.3f} A the charge-OC trip opens FET2 in ≤ "
       f"{IC['tciov'][2]*1e3:.0f} ms (≤ {i_coc*IC['tciov'][2]*1e3:.0f} mC more, < 0.1 mV) — sub-trip and supra-trip reverse charge are both bounded "
       "without knowing which converter drives it, including pre-bias and supply loss.")
    pr(f"- With the fault still present the IC releases at VCL ({IC['vcl'][0]:.3f}–{IC['vcl'][2]:.3f} V) or, while discharging, at ≤ VCU; each "
       "re-trip is bounded the same way, so the bound holds for repeated cycles.")
    pr(f"- **Cold/hot block:** the NTC override holds FET2's gate at EB− whenever the NTC is outside window B or 3V3 is missing while V_BR "
       f"is up — every charge source needs V_BR. No charge at a cell below ≤ {ecb[1]:.2f} °C, independent of firmware, the BQ25173 /CE or "
       "converter mode (Eaton E-3 is the condition on the window, not on the blocking).")
    pr(f"- Double fault (BQ25173 pass short + FET2 short): V_PRE max {V_PRE_HI:.3f} V < 4.35 V surge [S ELX1491]; FET1 still blocks "
       "nothing in charge direction, so this is the residual bound.")
    pr(f"- Normal charger max {I_SET[2]*1e3:.0f} mA vs charge-OC min {i_band(IC['vciov'])[0]:.3f} A: no nuisance trip.\n")

    pr("### 6b. Discharge side (F2)\n")
    pe80 = p_cell(LED_300_W, ACT, 1.232, 0.80)
    vt = V_WORK
    i_base = pe80/(vt - 0.3)
    i_burst = p_step(0.80)/(vt - 0.3)
    i_nmax = i_base + i_burst
    ioc = i_band(IC["vdiov1"])
    pr(f"- Normal maximum store current: ACT, 300 cd/m², η 0.80, at the {V_WORK:.2f} V terminal less 0.3 V path: {i_base:.3f} A + burst "
       f"{i_burst:.3f} A = **{i_nmax:.3f} A**. Discharge-OC min {ioc[0]:.3f} A → margin {ioc[0]/i_nmax - 1:+.0%}. 400 cd/m² is not a store "
       f"state (300 cd/m² cap).")
    pr(f"- Normal path: firmware V_END keeps the burst-min terminal ≥ {V_WORK:.3f} V; the IC never acts ({V_WORK - IC['vdl'][2]:+.3f} V).")
    pr(f"- **Fault path (firmware failed): terminal excursion before the IC opens DO**, ≤ tDL max {IC['tdl'][2]*1e3:.0f} ms. Worst case: OCV "
       f"just above VDL min {IC['vdl'][0]:.3f} V when the full load steps on:\n")
    pr("| Load | Cell | ESR Ω | Terminal min V | vs 2.2 V | Duration |\n|---|---|---|---|---|---|")
    for lab, i_ in (("normal max (above)", i_nmax), (f"sub-trip fault ≤ OC max {ioc[1]:.3f} A", ioc[1])):
        for ta in (25, 15, 5):
            _, r = cell(H, ta, "eol")
            vmin_ = IC["vdl"][0] - i_*r
            pr(f"| {lab} | EOL {ta} °C | {r:.3f} | {vmin_:.3f} | {vmin_ - 2.2:+.3f} | ≤ {IC['tdl'][2]*1e3:.0f} ms (≤ {IC['tdiov1'][2]*1e3:.0f} ms if OC) |")
    pr("\nThe OCV stays ≥ VDL min − (I × t / C) ≈ " f"{IC['vdl'][0] - ioc[1]*IC['tdl'][2]/c_eol*1e3/1e3:.3f} V. Whether Eaton's 2.2 V minimum is an OCV or a "
       "terminal limit, and whether sub-100 ms loaded excursions below it are acceptable, is Eaton question **E-8**.\n")

    pr("### 6c. Short circuit and the IC's own supply (F3)\n")
    tau = R1_IC*0.99*C1_IC*C1_EFF
    r_ext = R3[0] + R_FET_MIN + R_FUSE[0] + R_TRACE_MIN
    i_bound = IC["vcu"][2]/R3[0]
    pr(f"Every board-side short (cell+ net to GND/EB−) returns through R3, so the IC sees it. Loop outside the cell, minimum: R3 min "
       f"{R3[0]*1e3:.1f} + FET pair {R_FET_MIN*1e3:.0f} [E] + fuse cold {R_FUSE[0]*1e3:.0f} [E] + copper {R_TRACE_MIN*1e3:.0f} = {r_ext*1e3:.0f} mΩ. "
       f"**Available-current bound** (cell ESR 0, fuse and FET 0, VCU max): {IC['vcu'][2]:.3f} / {R3[0]*1e3:.1f} mΩ = **{i_bound:.0f} A** "
       f"< fuse breaking {FUSE['ir']:.0f} A @ {FUSE['v']} VDC (UL) / {FUSE['ir_iec']:.0f} A @ 125 VDC (IEC) [S].")
    pr(f"\nThe cell terminal collapses to I × R_ext during a short, and the IC's VDD follows it through R1·C1 (τ ≥ {tau*1e3:.2f} ms: "
       f"R1 1 kΩ, C1 1 µF at ≥ {C1_EFF:.0%}, both at the datasheet maxima). The IC must stay ≥ VDSOP1 min {IC['vdd_min']} V until it has "
       f"driven DO low (≤ tSHORT max {IC['tshort'][2]*1e6:.0f} µs); after that the FET1 turn-off is self-reinforcing (falling current "
       "raises the terminal). Gate discharge bound: Qg max / (VGS(th) min / RDOL max) = "
       f"{FET_QG/(FET_VTH[0]/IC['r_out'][2])*1e6:.0f} µs [C, conservative].\n")
    t_gate = FET_QG/(FET_VTH[0]/IC["r_out"][2])
    t_clr = IC["tshort"][2] + t_gate
    pr("| Cell state | Cell V at the short | ESR Ω | I short A | Terminal (VDD floor) V | VDD at tSHORT max V | IC alive? | BST trips above A | "
       f"BST trips? | protected? | I²t to clear (≤ {t_clr*1e3:.2f} ms) A²s | vs fuse melt {FUSE['i2t_melt']} A²s |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|")
    vdd_ok_all, prot_all = True, True
    for lab, ta, life, esrf in (("new, ESR min [E]", 25, "nom", ESR_MIN_F), ("new, ESR max", 25, "nom", 1.0),
                                ("EOL 25 °C", 25, "eol", 1.0), ("EOL 15 °C", 15, "eol", 1.0), ("EOL 5 °C", 5, "eol", 1.0),
                                ("EOL 0 °C", 0, "eol", 1.0)):
        _, r = cell(H, ta, life)
        r = r*esrf
        for v0 in (fmax, V_WORK, IC["vdl"][0]):
            i_ = v0/(r + r_ext)
            vf_ = i_*r_ext
            vdd = vf_ + (v0 - vf_)*math.exp(-IC["tshort"][2]/tau)
            ok = vdd >= IC["vdd_min"] and i_*R3[0] >= IC["vshort"][2]
            it = bst_trip_max(v0)
            bt = i_ >= it and v0 - BST_VF[1] >= BST_VCC_MIN
            vdd_ok_all &= ok
            prot_all &= (ok or bt)
            pr(f"| {lab} | {v0:.3f} | {r:.3f} | {i_:.1f} | {vf_:.2f} | {vdd:.2f} | {'yes' if ok else '**no**'} | {it:.2f} | "
               f"{'yes' if bt else 'no'} | {'✓' if ok or bt else '**✗**'} | {i_**2*t_clr:.2f} | "
               f"{'below' if i_**2*t_clr < FUSE['i2t_melt'] else 'may melt (safe)'} |")
    pr(f"\n{'IC supply holds in every case.' if vdd_ok_all else '**The IC supply alone does not hold in every case**'}; "
       f"{'with the backup short trip (BST) every case 0–25 °C is protected.' if prot_all else '**not every case is protected even with BST.**'} "
       f"No-ESR bound let-through: {i_bound:.0f}² × {t_clr*1e3:.2f} ms = {i_bound**2*t_clr:.1f} A²s (may melt the fuse; safe direction). "
       f"FET pulse: ISM {FET_ISM:.0f} A [S] vs the ESR-min case; above ISM is [U] (TI question TI-2): a FET failing short leaves the fuse "
       "(below), failing open loses the store (safe).\n")
    vm_norm = i_nmax*(R3[2] + r_fet(BST_VGS_LOW))
    vm_oc = ioc[1]*(R3[2] + r_fet(BST_VGS_LOW))
    thr_min = bst_thr_min(IC["vdl"][0])
    pr(f"**BST (backup short trip) margins [C]:** threshold k × V_B, k = {BST_K[0]:.4f}–{BST_K[1]:.4f} (10 MΩ / 750 kΩ, 1 %), V_B = cell − "
       f"D_B {BST_VF[0]}–{BST_VF[1]} V [E], TLV7031 VIO ±{BST_VIO*1e3:.0f} mV [S]. Lowest threshold (cell at VDL min, V_B low) "
       f"**{thr_min*1e3:.0f} mV** vs VM at the normal maximum {i_nmax:.3f} A {vm_norm*1e3:.0f} mV (FET pair at VGS {BST_VGS_LOW} V, hot) "
       f"and at the discharge-OC max {ioc[1]:.3f} A {vm_oc*1e3:.0f} mV: no nuisance trip "
       f"({'OK' if thr_min > vm_oc else 'FAIL'}, +{(thr_min - vm_oc)*1e3:.0f} mV). Trip currents use the minimum loop (R3 min + FET pair "
       f"{R_FET_MIN*1e3:.0f} mΩ); a collapsing gate drive raises the FET resistance and only lowers the trip current. Response: VM filter "
       f"{BST_TAU*1e6:.0f} µs + TLV7031 tPHL 3 µs typ [S; no max published, U] + Q_K gate pull ≤ 1 µs [E] ≈ ≤ 30 µs [E].\n")
    pr("**Fuse coverage of the second fault (FET1 shorted, IC cannot open DO):**\n")
    pr("| Fault current | Multiple of In | Pre-arc (UMT 250 T) [S] | Cell rating [S] |\n|---|---|---|---|")
    for i_ in (1.3, 2.0, 3.2, 6.4, 16.0):
        n = i_/FUSE["i_n"]
        pa = "≤ 100 ms" if n >= 10 else "≤ 120 s" if n >= 2 else "≥ 60 min hold at 1.25 In; none guaranteed"
        pr(f"| {i_:.1f} A | {n:.2f} | {pa} | {'≤ 4.25 A continuous' if i_ <= 4.25 else '28 A for 3 s' if i_ <= 28 else 'Isc 54.3 A'} |")
    pr("\nUncleared band with FET1 shorted: 1.6–3.2 A, inside the cell's 4.25 A continuous rating; the cell then drains to empty "
       "(Eaton question E-8). Second fault only.\n")
    e_one = 0.5*cmax*(fmax**2 - IC["vdl"][0]**2)
    t_one = cmax*(fmax - IC["vdl"][0])/ioc[1]
    pr(f"**Sub-trip faults (below the discharge-OC min {ioc[0]:.3f} A):** current ≤ {ioc[1]:.3f} A (worst trip), power into the fault ≤ "
       f"{fmax*ioc[1]:.2f} W, energy ≤ one discharge to VDL ≤ {e_one:.0f} J over ≥ {t_one/60:.0f} min (C max) [C]. The IC then opens DO "
       "and powers down; it releases only when a charger is connected **and** the load is gone (VM ≤ 0.8 × VDD), so a persistent "
       "fault does not retry. Firmware FW-OC2 refuses to charge (/CE high) after an unexplained discharge (OCV falling with DISCH "
       "off by > 20 mV/h) and flags 'store service'.\n")

    pr("### 6d. Storage, unpowered (F3 / storage)\n")
    tot = PARTS["HSH1840"]["leak"] + LEAK_ON
    tot_od = PARTS["HSH1840"]["leak"] + LEAK_OD
    pr(f"Cell leakage bound {PARTS['HSH1840']['leak']*1e6:.0f} µA [S, 72 h value used as a bound]; board {LEAK_ON*1e6:.1f} µA above VDL "
       f"(IC 5 + BQ25173 IQ_OUT 0.8 + TPS63802 ISD 0.6 [S] + sense dividers 3.4 [E] + BST {BST_LEAK*1e6:.1f} [S/C]); {LEAK_OD*1e6:.1f} µA after a UV trip.\n")
    pr("| Start | → VDL min (IC opens DO) days, new C min | EOL | then → 2.2 V days, new C min | EOL |\n|---|---|---|---|---|")
    for lab, v0 in (("float min", fmin), ("ship at 3.0 V", 3.0), ("firmware cut-off", V_WORK)):
        a = c_new*(v0 - IC["vdl"][0])/tot/86400
        b = c_new*(IC["vdl"][0] - 2.2)/tot_od/86400
        pr(f"| {lab} {v0:.3f} V | {a:.0f} | {a*EOL_C:.0f} | +{b:.0f} | +{b*EOL_C:.0f} |")
    pr("\nBelow 2.2 V: firmware FW-LOW refuses charge and flags 'store service' (Eaton E-7b: may a cell that self-discharged below "
       f"2.2 V be recharged, at what current?). Below the IC's 0 V inhibit ({IC['v0inh'][0]}–{IC['v0inh'][1]} V) hardware refuses too.\n")

    # ---------------- 7
    pr("## 7. Rev 10 VA inputs (F5 handoff; owner: H-VA-FAULT agent)\n")
    pr("Baseline rev 9 @ 0253714: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA "
       "(limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. Inputs, not a pass/fail call.\n")
    pr("| # | Input | Value | Basis |\n|---|---|---|---|")
    pr(f"| V1 | Raw V_BR capacitance added (owner nets out U94) | +{C_VBR_ADD*1e6:.0f} µF nominal, +{C_VBR_ADD*1.2*1e6:.0f} µF max | [E] |")
    for nm, io in zip(("min", "nom", "max"), I_OS):
        pr(f"| V2-{nm} | U90 enable: extra charge time at I_OS {nm}, V_BR to VBUCK max, C max | +{C_VBR_ADD*1.2*B.VBUCK_MAX/io*1e3:.2f} ms | [C] |")
    pr(f"| V3 | Charger branch draw, loop active, V_BR {V_BR_FREE:.2f} V, I_CHG max | {i_branch(I_SET[2], V_BR_FREE):.4f} A | [C] |")
    pr(f"| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | {i_branch(I_SET[2], 3.0):.4f} A (≤ I_OS max {I_OS[2]:.3f}) | [C] |")
    pr(f"| V5 | Delta vs the S5 baseline charger ({I_CHG_S5[0]*1e3:.0f}–{I_CHG_S5[1]*1e3:.0f} mA direct on V_BR) | "
       f"+{(i_branch(I_SET[2], 3.0) - I_CHG_S5[1])*1e3:.0f} mA max | [C] |")
    pr("| V6 | Charger sequencing | TPS61023 EN and BQ25173 /CE never overlap WIN or the U90 inrush (firmware + /CE pull-up to V_BR: "
       "disabled until firmware runs); V_PRE capacitor charge ≈ 83 µC per enable [E] | design |")
    tot33, rows33 = 0.0, []
    for lab, w, src in P_3V3_ITEMS:
        if w is None:
            w = 3.3**2/(NTC_RPU + NTC_R25*math.exp(NTC_B*(1/343.15 - 1/298.15)))
        tot33 += w
        rows33.append(f"{lab} {w*1e3:.3f} mW [{src}]")
    pr(f"| V7 | Always-on 3V3 load added (REST side) | **{tot33*1e3:.2f} mW** ({tot33/3.3*1e3:.3f} mA); round 4 had INA186, REF35, "
       f"4 × TLV704x, latch (≈ 0.40 mW more): **delta vs round 4 negative** | {'; '.join(rows33)} |")
    totbr = sum(w for _, w, _ in P_VBR_ITEMS)
    pr(f"| V7b | V_BR pull-ups (behind U90) | {totbr*1e3:.3f} mW max | {'; '.join(f'{l} {w*1e3:.3f} mW [{s}]' for l, w, s in P_VBR_ITEMS)} |")
    pr(f"| V8 | Cell-side draw (not line) | {LEAK_ON*1e6:.1f} µA; {LEAK_OD*1e6:.1f} µA after a UV trip | [S/E] |")
    pr(f"| V9 | Store thresholds | V_RES {vres:.2f} V, V_END {V_END_SET:.3f} V set (firmware, burst-min); IC VDL {IC['vdl'][0]:.3f}–{IC['vdl'][2]:.3f} V "
       "backstop; STORE_OK = firmware state (no hardware V_OK) | [C] |")
    pr("| V10 | U94 TPS61021A → TPS63802 (buck-boost, VIN 1.3–5.5 V) directly on cell+ (no LM66100) | input range | [S SLVSEU9D] |")
    pr(f"| V11 | Store debit per TPS63802 enable (max-based) | ½ × COUT max (44 µF × 1.2) × V_BR max² = {0.5*44e-6*1.2*VBR_REG[2]**2*1e3:.2f} mJ + "
       f"IQ × t_on (11 µA typ; no max published [U]) — replaces the round-4 '≤ 20 mJ' derived from a minimum | [C/S] |")
    pr(f"| V12 | Backfeed into the cell | **bounded, not removed:** any source, any mode: OCV ≤ {IC['vcu'][2] + dv_ov:.3f} V, current ≤ {i_coc:.3f} A "
       f"or trip ≤ {IC['tciov'][2]*1e3:.0f} ms; zero outside the NTC window. Line-side: a TPS63802 reverse current is a V_BR load billed at "
       "I_OS max like every other V_BR load | [C] |")
    pr("")

    # ---------------- 8
    snap = prices()
    pr("## 8. Exact-MPN availability, executable quantities\n")
    if not snap:
        pr("store_prices.json missing; run store_prices.py.\n")
        return
    pr(f"From store_prices.json (fetched {snap['fetched_utc']} UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of "
       "exact-MPN stock at authorised distributors, one figure per distributor (largest; Onlinecomponents.com counted as Master "
       "Electronics; Verical is Arrow's marketplace and may overlap Arrow). 'Executable @ q' = lowest unit price at a distributor whose "
       "stock ≥ q and MOQ ≤ q.\n")
    pr("| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |")
    pr("|---|---|---|---|---|---|---|")

    def dist(n):
        n = n.split()[0]
        return "Master" if n.startswith("Onlinecomponents") else n
    for mpn, d in snap["parts"].items():
        best = {}
        for r_ in d.get("findchips", []):
            if not r_["authorised"]:
                continue
            br = dict((q, p) for q, p in r_["breaks"])
            moq = int(r_["moq"]) if str(r_["moq"]).isdigit() else 1
            best.setdefault(dist(r_["distributor"]), []).append((r_["stock"], moq, br, r_.get("lead", "")))
        for r_ in d.get("octopart", []):
            p = r_["qty1_10_100_1k_10k"]
            br = {q: v for q, v in zip((1, 10, 100, 1000, 10000), p)}
            best.setdefault(dist(r_["distributor"]), []).append((r_["stock"] or 0, r_["moq"] or 1, br, ""))
        stock = {k: max(x[0] for x in v) for k, v in best.items()}
        tot_s = sum(stock.values())
        withs = ", ".join(f"{k} {v}" for k, v in stock.items() if v)
        fac = sorted({(x[1], x[3]) for v in best.values() for x in v if x[1] >= 100}, reverse=True)
        fac_s = "; ".join(f"MOQ {m}" + (f", {l}" if l else "") for m, l in fac[:2]) or "—"

        def ex(q):
            cands = []
            for k, v in best.items():
                for s_, moq, br, _ in v:
                    if s_ >= q and moq <= q:
                        ps = [pp for qq, pp in sorted(br.items()) if qq <= q and pp]
                        if ps:
                            cands.append((ps[-1], k))
            return f"${min(cands)[0]:.2f} ({min(cands)[1]})" if cands else "**no**"
        pr(f"| {mpn} | {tot_s} | {withs or '—'} | {fac_s} | {ex(1)} | {ex(10)} | {ex(100)} |")
    pr("")


if __name__ == "__main__":
    main()
