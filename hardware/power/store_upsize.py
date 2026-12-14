"""Energy-store upsizing study, round 6 (issue #9). Calculated, not measured.

Round 6 (review #9 7716581305 F1-F8, lead rulings #9 7716590124: fix F1-F4 by design with standard parts that carry over
to a Li-ion pouch):
  - Discharge port: TI TPS22950CDDCR current-limited load switch with reverse-current blocking between the pack and the
    TPS63802 (ILIM 1.09-1.81 A via RILIM 825 Ohm, tLIM 5 us, RCB 44 mV / 3 us, FLT to firmware). It bounds every
    downstream fault current, keeps the IC's VDD up during a limited short, and is an independent hardware reverse block.
  - The round-5 backup short trip (BST: TLV7031, D_B, C_B, Q_K, R_DO) is retired; footprints DNP.
  - TPS63802 MODE strapped to GND (power-save; no negative inductor current, SLVSEU9D 8.4.3).
  - VINI Kelvin to R3 drawn; ADC reads both cell terminals (Kelvin, pre-fuse cell+, cell- tab) on two channels.
  - '15 min restored' is declared only at a settled float (rest-OCV rise <= 1 mV per minute at >= V_DECL_FULL).
  - Store priority over BT1 when both are empty (BT1 charge held until V5); readiness checked only at the 1-per-minute rest.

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


# --------------------------------------------------------------- discharge port (round 6)
# TI TPS22950 SLVSFJ2B (Feb 2023): TPS22950C = SOT-23-6 (DDC), auto-retry current limit, reverse-current blocking, FLT.
# RON max at IOUT 200 mA: VIN 3.3 V 51 mOhm (25 C) / 62 (-40..85 C); VIN 1.8 V 90 / 105 [S 7.5]. Board <= 45 C: linear in T
# between the 25 C and 85 C columns, linear in VIN between 1.8 and 3.3 V [E].
# ILIM rows [S 7.5]: 610 Ohm 1.54/2.00/2.46 A; 1.15 k 0.75/1.00/1.25 A; eq. 1 ILIM = 1.18 x R(k)^-1.072. RILIM 825 Ohm 1 %:
# nominal from eq. 1, band +-25 % (the 1.15 k row's band, the wider of the two published rows) [C/E; TI question TI-4].
PORT = dict(mpn="TPS22950CDDCR", rilim=825.0, tlim=5e-6, vrcb=0.044, vrcb_rel=0.016, trcb=3e-6, irev_trip=0.9,
            isd25=0.4e-6, isd85=9e-6, iq=60e-6, rthja=104.8, tsd=170.0, tsd_hys=150.0, vin_min=1.8, tdflt=10e-6, ton=0.55e-3)
PORT["ilim"] = tuple(f*1.18*(PORT["rilim"]/1e3)**-1.072 for f in (0.75, 1.0, 1.25))
PORT_RON_PTS = {1.8: (0.090, 0.105), 3.3: (0.051, 0.062)}   # VIN: (25 C max, 85 C max)
PORT_T = 45.0


def r_port(vin):
    lo, hi = PORT_RON_PTS[1.8], PORT_RON_PTS[3.3]
    w = (PORT_T - 25.0)/60.0
    r18, r33 = lo[0] + w*(lo[1] - lo[0]), hi[0] + w*(hi[1] - hi[0])
    x = min(max((vin - 1.8)/1.5, 0.0), 1.0)
    return r18 + x*(r33 - r18)


def r_path(vt):
    """Discharge path outside the cell at terminal vt: R3 max + FET pair + fuse max (hot) + port RON max + copper [C/E]."""
    return R3[2] + r_fet(vt - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS + r_port(vt - 0.25)


def i_band(v):
    """(min, max) current for a VINI threshold triple [C]."""
    return v[0]/R3[2], v[2]/R3[0]


# --------------------------------------------------------------- BST retired (round 6): the discharge port bounds every
# downstream fault current so the IC's own VINI/VSHORT detection keeps its supply; footprints for TLV7031/D_B/C_B/Q_K DNP.
VM_RES_LOAD = 3.4e-6          # residual pack load with the port off: sense dividers (2 x 1.7 uA) [E design] + port ISD (below)

R_PATH_CHG = R3[2] + r_fet(3.0) + R_FUSE[2] + R_TRACE_DIS    # charge path [C/E]

# =============================================================== 4. firmware thresholds
FB_LO, FB_HI = 0.99*0.998, 1.01*1.002       # BQ25173 FB 0.8 V +-1 % [S SLUSDY6 6.5], 0.1 % divider
VF = 3.37                                   # design float [E design, round 6: 3.35 -> 3.37 V to keep +60 s after the port RON, settle gap and 2-channel ADC]
ADC_TOL = 0.0077                            # cell sense (two single-ended channels, offset dividers, differenced): ADS7953 offset + gain + INL 0.23 % [S SLAS605C 7.5]
                                            # + REF3125 0.2 % initial + 20 ppm/C x 50 K [U] + divider pair 0.1 % [E] + two-channel offset 0.12 % [E, round 6]
RELAX = 0.010                               # rest-OCV relaxation after charging, 2 s rest [E]; Must is scored from float min - RELAX
V_WORK = 2.50                               # Eaton minimum rated working voltage [S ELX1491]
V_END_SET = V_WORK*(1 + ADC_TOL)            # firmware: reserve ends when the burst-min reading <= this -> true >= 2.500 V [C]
V_END_LATE = V_END_SET/(1 - ADC_TOL)        # the highest true terminal at which it can end (ADC reads low) [C]
DEG_S, RES_FLOOR_J = 60.0, 0.779            # UX reserve s at 40 cd/m2 [UX #9 7711679764]; contract L5 reserve J [S]
RISE_MIN, RISE_NOM, RISE_MAX = 2.0, 4.0, 12.0   # K powered self-heating [E mechanical-concept s7; ruled 2/4/12 until TH2]
ROOM_MUST, ROOM_SHOULD, ROOM_MIN, ROOM_MAX = (15, 25), 5, 0, 25
T_RES = (25, 15, 5)                         # cell C at which the reserve is enforced (EOL), no rise credit
DUTY_CHG = 58.0/60.0                        # charge paused 2 s per minute for the rest-OCV reading [E design]
SETTLE_RES = 0.0005                          # V: rise read error (same channel, 64-sample average, gain/offset cancel) [E]
SETTLE_DV = 0.0010                           # V: settled float = rest-OCV rise <= this between two 1-per-minute rest readings [E design; 64-sample average]
T_REST = 60.0                               # s: firmware rest/readiness cadence (2 s rest, reading, declarations) [E design, FW-RDY]


def settle_gap(c, r):
    """Largest (float - OCV) at which a CV taper still raises the rest OCV by <= SETTLE_DV per minute [C]."""
    return (SETTLE_DV + SETTLE_RES)*c*(r + R_PATH_CHG)/(T_REST*DUTY_CHG)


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


def be1_trace(c, esr, v0, v_stop, p, eta=ETA_SB):
    """Converter-pin (TPS63802 VIN) voltage and current over a Must discharge, for bench gate B-E1 (F5) [C]."""
    v, i, out = v0, 0.0, dict(p_in=p, p_out=p*eta, vpin_max=0.0, vpin_min=9.0, vpin_burst=9.0, i_min=9.0, i_max=0.0)
    while True:
        vt = v - i*esr
        rt = esr + r_path(vt)
        disc = v*v - 4*rt*p
        if disc <= 0:
            break
        i = (v - math.sqrt(disc))/(2*rt)
        vt = v - i*esr
        vpin = vt - i*r_path(vt)
        ib = p_step(eta)/max(vpin, 0.5)
        dip = ib*(esr + r_path(vt))
        out.update(vpin_max=max(out["vpin_max"], vpin), vpin_min=min(out["vpin_min"], vpin),
                   vpin_burst=min(out["vpin_burst"], vpin - dip), i_min=min(out["i_min"], i), i_max=max(out["i_max"], i), i_burst=ib)
        if vt - ib*esr <= v_stop:
            break
        v -= i*0.25/c
    return out


def score(keys, vf, t_amb, life, rest, p_set, led=None, eta=ETA_SB, ures=None, start=None, xv=0.0):
    """Seconds of active screen from float min - RELAX to the earliest firmware V_RES stop, and the reserve after it:
    from the lowest V_RES stop (ADC reads high) to the latest V_END stop (ADC reads low) at 40 cd/m2 [C]."""
    c, r = cell(keys, t_amb, life)
    led = LED_300_W if led is None else led
    p = p_cell(led, rest, p_set, eta)
    vres = ures if ures is not None else v_res(keys, vf)
    v0 = vf*FB_LO - RELAX - settle_gap(c, r) if start is None else start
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
V_PRE = 3.78                                  # TPS61023 output (BQ25173 input) [E design, round 6: 3.76 -> 3.78 V for float 3.37 V headroom]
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


def fw_est(v):
    """Slowest firmware rest-OCV estimate: reading low by ADC_TOL, divided by (1 + tol), minus RELAX -> <= true OCV [C]."""
    return v*(1 - ADC_TOL)/(1 + ADC_TOL) - RELAX


def charge_seq(c, r, v0, t_amb, d_cap, bt1_empty=False, t_end=None, tmax=4*3600, dt=1.0, p_set=1.232, life=None,
               cold_can=COLD_CAN_B):
    """Dark charging from OCV v0 (round 6). NTC window blocks below its worst rising edge (cell = t_amb). Store priority:
    BT1 charging (READY charge or top-off) is held off until V5 is declared, whether or not BT1 is empty; after V5 the
    BT1 charge bound HOLD_W comes off the line budget. Dark RX duty <= d_cap until 'full' is declared. Below VDL max the
    IC is in overdischarge and the charge flows through the FET1 body diode (VF_BODY in the headroom). Charge always
    pauses 2 s per minute (DUTY_CHG); the firmware reads the rest OCV and makes declarations only at those rest instants
    (T_REST cadence). V5: slowest estimate >= V5_fw. 'Full' (= '15 min restored'): slowest estimate >= V_DECL_FULL and the
    rest-OCV rise since the previous rest <= SETTLE_DV (read error SETTLE_RES -> true rise <= SETTLE_DV - SETTLE_RES).
    Returns dict(t5, t15, t_bt1, v_end, v15, blocked)."""
    v5f, _ = fw_thresholds(t_amb, life)
    vreg = VF*FB_LO
    tc_nom = pick_ntc(cold_can)[0]
    if t_amb < ntc_edges(tc_nom)[1]:
        return dict(t5=INF, t15=INF, t_bt1=INF, v_end=v0, v15=None, blocked=True)
    v, t, t5, t15, v_prev, next_rest = v0, 0.0, None, None, None, T_REST
    while t < tmax:
        if t_end is not None and t >= t_end:
            break
        hold = t5 is not None
        rest = rest_dark(1.0 if t15 is not None else d_cap)
        xv = VF_BODY if v < IC["vdl"][2] else 0.0
        i = min(i_chg_guar(p_set, rest, hold), max(0.0, (vreg - v)/(r + R_PATH_CHG)),
                max(0.0, (V_PRE_LO - v - xv)/(B.RON_CHG + r + R_PATH_CHG)))*DUTY_CHG
        if t >= next_rest:
            est = fw_est(v)
            if t5 is None and est >= v5f:
                t5 = t
            if t15 is None and v_prev is not None and est >= V_DECL_FULL and v - v_prev <= SETTLE_DV - SETTLE_RES:
                t15 = t
                v15 = v
            v_prev = v
            next_rest += T_REST
        if i <= 1e-6 and t5 is None:
            break
        if t5 is not None and t15 is not None and t_end is None:
            break
        v += i*dt/c
        t += dt
    t_bt1 = (t5 + T_BT1_READY) if (bt1_empty and t5 is not None) else (0.0 if not bt1_empty else INF)
    return dict(t5=INF if t5 is None else t5, t15=INF if t15 is None else t15, t_bt1=t_bt1, v_end=v,
                v15=v15 if t15 is not None else None, blocked=False)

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
LEAK_ON = IC["i_ope"] + 0.8e-6 + PORT["isd25"] + 0.6e-6 + 2*1.7e-6   # IC + BQ25173 IQ_OUT max + port ISD max 25 C + TPS63802 ISD [S] + 2 sense dividers [E]
LEAK_OD = IC["i_od"] + 1.7e-6                          # after a UV trip (DO off): IC + the cell- sense divider (the only return) [S/E]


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
    pr("`store_upsize.py` round 6, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, "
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
    rows = [(f"HSH1840 @{VF:.2f} V (candidate)", H, VF), ("HSH1840 @3.35 V (round 5)", H, 3.35), ("HSH1840 @3.40 V", H, 3.40)]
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
    # settled-float declaration (F5)
    pr(f"**'Full' = settled float (F5):** the Must is scored from **float min − RELAX − settle gap**. Firmware declares '15 min restored' "
       f"only at a rest instant (every {T_REST:.0f} s) where the slowest estimate ≥ {V_DECL_FULL:.3f} V **and** the rest OCV rose ≤ "
       f"{SETTLE_DV*1e3:.1f} mV since the previous rest (read error ±{SETTLE_RES*1e3:.1f} mV [E]). A rise that small with the charger in CC "
       "would need a charge current below I_settle; the guaranteed dark charge current is far above it, so a settled reading implies "
       "the CV taper, i.e. OCV ≥ float min − gap [C]. No top-off timer (removed).\n")
    pr("| Room / cell °C | Life | C F | ESR Ω | settle gap mV | I_settle mA | min guaranteed I_CHG mA (BT1 charging, RX 30 %) | "
       "CV implied? | settled OCV V | Must min from settled | margin s | from V_DECL_FULL only (info) |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|")
    settle_ok = True
    for room in (15, 25):
        for life in ("eol", "new-max"):
            c, r = cell(H, room, life)
            gap = settle_gap(c, r)
            i_set = (SETTLE_DV + SETTLE_RES)*c/(T_REST*DUTY_CHG)
            i_g = i_chg_guar(1.232, rest_dark(0.3), True)
            st = score(H, VF, room, life, ACT, 1.232)
            sd = score(H, VF, room, "eol", ACT, 1.232, start=V_DECL_FULL)
            ok = i_g > 2*i_set
            settle_ok &= ok
            pr(f"| {room} | {life} | {c:.0f} | {r:.3f} | {gap*1e3:.1f} | {i_set*1e3:.1f} | {i_g*1e3:.0f} | {'yes' if ok else '**no**'} | "
               f"{fmin - RELAX - gap:.3f} | {fm(st['t'])} | {st['t'] - T_REQ:+.0f} | {fm(sd['t'])} ({sd['t'] - T_REQ:+.0f} s) |")
    pr(f"\n{'Settled ⇒ CV in every case (guaranteed current ≥ 2 × I_settle).' if settle_ok else '**Settled does not imply CV in every case.**'} "
       "The 'new-max' rows use the as-new C max, which gives the largest gap; the Must margin is the EOL row.\n")
    # B-E1 (F5): converter-pin voltage and output power over the Must discharge
    c, r = cell(H, 15, "eol")
    tr_ = be1_trace(c, r, fmin - RELAX - settle_gap(c, r), v_res(H)/(1 - ADC_TOL), p_cell(LED_300_W, ACT, 1.232))
    pr(f"**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power {tr_['p_in']:.3f} W constant, output "
       f"{tr_['p_out']:.3f} W at η {ETA_SB} (V_BR side: LED 300 cd/m² {LED_300_W:.3f} W less the throttled line branch); VIN at the pin "
       f"{tr_['vpin_max']:.3f} V at the start → **{tr_['vpin_min']:.3f} V** at the V_RES stop (burst minimum **{tr_['vpin_burst']:.3f} V**); "
       f"input current {tr_['i_min']:.3f}–{tr_['i_max']:.3f} A (+ burst {tr_['i_burst']:.3f} A). B-E1 must show η ≥ {ETA_SB} at "
       f"VIN {tr_['vpin_burst']:.2f}–{tr_['vpin_max']:.2f} V, VOUT {VBR_REG[1]:.2f} V, POUT {tr_['p_out']:.3f}–{tr_['p_out'] + p_step()*ETA_SB:.3f} W "
       "(bench gate; datasheet Fig 10-9 typical only).\n")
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
    for vf in (3.35, VF, 3.40):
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
    pr(f"Charge always pauses 2 s per minute (/CE high, duty {DUTY_CHG*60:.0f}/60); the firmware reads the rest OCV and makes every "
       f"declaration only at those rest instants (cadence {T_REST:.0f} s, modelled exactly). est = reading/(1 + tol) − RELAX ≤ true OCV. V5 "
       "uses the lower of the fixed table (max over EOL and new-max) and the in-situ value (C estimate −10 %). 'Full' (15 min "
       f"restored) is only the settled-float rule of §3 (est ≥ {V_DECL_FULL:.3f} V and rise ≤ {SETTLE_DV*1e3:.1f} mV/min); no current "
       "threshold and no top-off timer.\n")
    pr("| Cell °C | table: V5 / V15 (info) | EOL in-situ | new-max in-situ |")
    pr("|---|---|---|---|")
    for ta in (25, 15, 7, 5):
        a0, a1, a2 = fw_thresholds(ta), fw_thresholds(ta, "eol"), fw_thresholds(ta, "new-max")
        pr(f"| {ta} | {a0[0]:.3f} / {a0[1]:.3f} | {a1[0]:.3f} / {a1[1]:.3f} | {a2[0]:.3f} / {a2[1]:.3f} |")
    pr("")
    pr("### 5c. Recharge sequences (F6)\n")
    pr(f"Targets: (a) end of a 15 min session → V5 ≤ 10 min; (b) → 'full' (settled) ≤ 60 min; (c) **cut-off → V5 ≤ 45 min, also with BT1 "
       "empty** (ruling). **Store priority:** BT1 charging (READY charge and top-off) is held off until V5 is declared, so the store's "
       f"sequence is the same whether BT1 is full or empty; BT1 then reaches READY ≤ {T_BT1_READY/60:.1f} min after V5 (15 F × 2.420 V / "
       f"{BT1_I*1e3:.0f} mA). Cut-off start points: firmware V_END (OCV ≥ 2.500 V) and the IC UV trip (OCV = VDL min "
       f"{IC['vdl'][0]:.3f} V, body-diode charge). Scored at cell = room and room + 2 K, EOL and new-max; window B.\n")
    pr("| Room °C | Cell °C | Life | D (dark RX until full) | session-end OCV | (a) min | (b) min | (c) cut-off → V5 (BT1 full or empty) | BT1 READY after cut-off (BT1 empty) | IC trip → V5 (fault path, info) | pass |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|")
    vstop = vres/(1 - ADC_TOL)
    d_ok = {}
    for d in (0.0, 0.05, 0.1, 0.2):
        allp = True
        for room in (25, 15):
            for ta in (room, room + RISE_MIN):
                for life in ("eol", "new-max"):
                    c, r = cell(H, ta, life)
                    pe = p_cell(LED_300_W, ACT, 1.232)
                    v_end = discharge(c, r, fmin - RELAX - settle_gap(c, r), vstop, pe, tmax=T_REQ)[1]
                    sa = charge_seq(c, r, v_end, ta, d, life=life)
                    sc = charge_seq(c, r, V_WORK, ta, d, life=life)
                    s4 = charge_seq(c, r, V_WORK, ta, d, bt1_empty=True, life=life)
                    sh = charge_seq(c, r, IC["vdl"][0], ta, d, life=life)
                    ok = sa["t5"] <= 600 and sa["t15"] <= 3600 and sc["t5"] <= T_CUT and s4["t5"] <= T_CUT
                    allp &= ok
                    pr(f"| {room} | {ta} | {life} | {d:.0%} | {v_end:.3f} | {fm(sa['t5'])} | {fm(sa['t15'])} | {fm(max(sc['t5'], s4['t5']))} | "
                       f"{fm(s4['t_bt1'])} | {fm(sh['t5'])} | {'✓' if ok else '✗'} |")
        d_ok[d] = allp
    good = [d for d, v in d_ok.items() if v]
    dmax = max(good) if good else None
    pr(f"\n**Bounded-RX rule:** all targets pass at 15 and 25 °C rooms, with and without rise, EOL and new-max, BT1 full or empty, for "
       f"dark RX duty up to **D = {dmax:.0%}** until 'full' is declared.\n" if dmax is not None else "\n**No RX duty on the grid passes every target.**\n")
    pr(f"**BT1 delay (flag for the lead):** after a double-empty start BT1 stays NOT_READY for V5 time + ≤ {T_BT1_READY/60:.1f} min instead "
       f"of ≤ {T_BT1_READY/60:.1f} min; the store reaches V5 first. Under FW-5 a wake in that window runs "
       "line-only (dimmed, 'Saving power') until BT1 is READY.\n")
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
    pr("## 6. Protection numbers (F1–F4)\n")
    c_new, cmax, r0 = combo(H)
    c_eol = c_new*EOL_C
    ilim = PORT["ilim"]
    i_src = B.VBUCK_MAX*I_OS[2]/2.2          # every charge source is V_BR-fed through U90: power <= VBUCK max x I_OS max, at 2.2 V
    i_coc = i_band(IC["vciov"])
    v_ocv_max = IC["vcu"][2] + R1_IC*IC["i_ope"] + i_src*IC["tcu"][2]/c_eol
    pr("Architecture (round 6): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = firmware DISCH, RILIM "
       f"{PORT['rilim']:.0f} Ω, FLT → 74HC165) → TPS63802 VIN (MODE = GND); BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO) "
       "→ FET2 (CO, NTC/firmware override) → EB− = GND. BST retired (DNP). Every element is a catalogue part; the same chain carries to a "
       "Li-ion pouch with a different IC threshold variant, RILIM, fuse, NTC window and charger.\n")
    pr(f"Port ILIM at {PORT['rilim']:.0f} Ω: **{ilim[0]:.2f}–{ilim[2]:.2f} A** (eq. 1 nominal {ilim[1]:.2f} A, ±25 % band from the 1.15 kΩ row) "
       "[C/E; TI-4].\n")
    pr("### 6a. Charge side (F1): bounds by state\n")
    pr(f"Charge sources: only V_BR (U90 TPS2553 from VBUCK, I_OS ≤ {I_OS[2]:.3f} A; BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1]). "
       f"Any source-limited current into the cell ≤ VBUCK max × I_OS max / 2.2 V = **{i_src:.2f} A** (η = 1 bound) < charge-OC min "
       f"{i_coc[0]:.3f} A, so a charger fault is stopped by VCU, not by the charge-OC trip, in every state. Interrupted pulses cannot "
       "reset tCU above VCU: once the OCV is above VCU the terminal is above it between pulses too, so the timer runs; the OCV bound "
       f"is VCU max + R1·I_OPE + I·tCU max/C(EOL) = **{v_ocv_max:.3f} V**. Peak terminal ≤ V_PRE max {V_PRE_HI:.3f} V (no source "
       "above it), < 4.35 V surge [S].\n")
    pr("| State | Path | Current bound A | Charge / duration bound | OCV bound V | Peak terminal V | Independent stops |")
    pr("|---|---|---|---|---|---|---|")
    pr(f"| Normal (CO, DO on) | BQ25173 CC/CV | {I_SET[2]:.3f} | to float | {VF*FB_HI:.3f} | {VF*FB_HI:.3f} | BQ25173 CV; IC VCU; FW /CE |")
    pr(f"| Charger fault (pass short / ISET open), CO on | V_PRE → cell | {i_src:.2f} | ≤ tCU max {IC['tcu'][2]:.0f} s above VCU | {v_ocv_max:.3f} | "
       f"{V_PRE_HI:.3f} | IC VCU (CO off); NTC/FW override on CO |")
    pr(f"| Depleted (IC in OD, DO off; charge-OC not monitored) | FET1 body diode | {I_SET[2]:.3f} normal / {i_src:.2f} fault | "
       f"until VDL release; body diode ≤ {VF_BODY*I_SET[2]*1e3:.0f} mW normal, ≤ {VF_BODY*i_src:.2f} W fault [E; TI-2] | "
       f"VDL max {IC['vdl'][2]:.3f} then as above | {V_PRE_HI:.3f} | FW_CHG_OK low (cell < 2.2 V or OD with no charge rise) holds CO off; NTC |")
    pr(f"| Reverse feed (TPS63802 back from V_BR) | VOUT → port | 0 in PFM (MODE = GND, SLVSEU9D) | port RCB: VOUT > VIN + "
       f"{PORT['vrcb']*1e3:.0f} mV → off in {PORT['trcb']*1e6:.0f} µs; ≤ {PORT['irev_trip']*PORT['trcb']*1e6:.1f} µC per event | unchanged | "
       f"VBR max {VBR_REG[2]:.3f} | MODE strap (hard), port RCB (hard), IC VCU |")
    pr(f"| Power loss | V_BR caps | C_VBR {C_VBR_ADD*1.2*1e6:.0f} µF × ≤ 1 V | ≤ {C_VBR_ADD*1.2*1e6:.0f} µC → {C_VBR_ADD*1.2/c_eol*1e6:.2f} µV | unchanged | — | none needed |")
    pr(f"| Cold/hot (any state) | CO held off | 0 | — | — | — | NTC window B, hardwired; FW_CHG_OK |")
    pr("")
    pr("**FW_CHG_OK** (round 6): a firmware GPIO wired-AND with NTC_OK at the CO-override gate (open-drain, pull-down at the GPIO: "
       "reset/high-Z = blocked). It gives a firmware stop in the OD state, where the IC's charge-OC is not active, independent of the "
       "BQ25173 /CE.\n")

    pr("### 6b. Discharge side and sensing (F2)\n")
    pe80 = p_cell(LED_300_W, ACT, 1.232, 0.80)
    vt = V_WORK
    i_base = pe80/(vt - 0.3)
    i_burst = p_step(0.80)/(vt - 0.3)
    i_nmax = i_base + i_burst
    ioc = i_band(IC["vdiov1"])
    pr(f"- Normal maximum store current: ACT, 300 cd/m², η 0.80, {V_WORK:.2f} V terminal less 0.3 V path: {i_base:.3f} + burst {i_burst:.3f} "
       f"= **{i_nmax:.3f} A**. Port ILIM min {ilim[0]:.3f} A ({ilim[0]/i_nmax - 1:+.0%}); discharge-OC min {ioc[0]:.3f} A ({ioc[0]/i_nmax - 1:+.0%}).")
    pr(f"- Sensing: two ADS7953 channels, **CELL+_S** (Kelvin at the cell + tab, ahead of the fuse) and **CELL−_S** (Kelvin at the cell − tab, "
       "new CH11), each through an offset divider referenced to REF3125 so −4…+1 V wrt GND is in range. Cell V = difference: correct "
       f"whether DO is on or off (cell− floats when DO is open). ADC_TOL {ADC_TOL:.2%}. V_M = CELL−_S shows the IC state (table below).")
    t_act = 0.200 + 0.010
    pr(f"- Timing: ≥ 1 kHz sampling with a min-hold per 200 ms window; firmware acts (port OFF, DISCH low) ≤ {t_act*1e3:.0f} ms after the "
       f"crossing; OCV fall in that time ≤ {i_nmax*t_act/c_eol*1e3:.2f} mV (I max, C EOL); rebound after the load stops ≤ I × ESR "
       f"(≤ {i_nmax*cell(H, 0, 'eol')[1]:.2f} V at 0 °C EOL) and is ignored: the cut-off state latches and restart needs V5 declared.\n")
    pr("| IC state | DO / CO | CELL−_S wrt GND | Firmware reads it as | Release |")
    pr("|---|---|---|---|---|")
    pr(f"| Normal | on / on | 0 to −{i_nmax*(R3[2] + 2*r_fet(2.5))*1e3:.0f} mV | normal | — |")
    pr("| Overcharge (VCU) | on / off | +V_F body (FET2) when discharging, else ≈ 0 | overcharge: /CE high, FW_CHG_OK low | VCL, or discharge |")
    pr("| Discharge OC (VDIOV1/VSHORT) | off / on | between −V_cell and 0, set by load vs RVMS | OC: port OFF at once | load gone: VM ≤ VRIOV (0.77–0.83 × VDD) |")
    pr("| Overdischarge (VDL, power-down) | off / on | ≈ −V_cell (VM pulled to VDD) | UV: port OFF, latched | charger connected (VM < 0) at ≥ VDL |")
    pr(f"| OD + charging | off / on | ≈ −{VF_BODY:.1f} V (body diode) | UV-charging | VDL |\n")
    pr(f"**Guarded restart:** OC → firmware turns the port OFF; residual pack load ≤ {(VM_RES_LOAD + PORT['isd25'])*1e6:.1f} µA "
       f"× (RVMS max + R2) = {(VM_RES_LOAD + PORT['isd25'])*(20e3 + R2_IC)*1e3:.0f} mV < 0.77 × VDD → IC releases. "
       "Port stays OFF until a rest reading confirms the cell and V5 is declared. **FW-OC2:** a second OC/FLT event inside one charge "
       "cycle latches 'store service' in NVS (port OFF, FW_CHG_OK low, /CE high) until service: no recharge after a persistent fault. "
       "UV → restart only with the charger running (IC needs VM < 0) and only after V5.\n")
    pr("**Fault-path excursion (firmware failed):** OCV just above VDL min when the load steps on; the IC opens DO ≤ tDL max "
       f"{IC['tdl'][2]*1e3:.0f} ms (≤ tDIOV1 max {IC['tdiov1'][2]*1e3:.0f} ms if OC):\n")
    pr("| Load | Cell | ESR Ω | Terminal min V | vs 2.2 V | VDD ≥ 1.5 V? |\n|---|---|---|---|---|---|")
    for lab, i_ in (("normal max", i_nmax), (f"sub-trip ≤ OC max {ioc[1]:.3f} A", ioc[1]), (f"port-limited ≤ ILIM max {ilim[2]:.2f} A", ilim[2])):
        for ta in (25, 15, 5, 0):
            _, r = cell(H, ta, "eol")
            vmin_ = IC["vdl"][0] - i_*r
            pr(f"| {lab} | EOL {ta} °C | {r:.3f} | {vmin_:.3f} | {vmin_ - 2.2:+.3f} | {'yes' if vmin_ >= IC['vdd_min'] else '**no**'} |")
    pr(f"\nOCV stays ≥ VDL min − I·t/C ≈ {IC['vdl'][0] - ilim[2]*IC['tdl'][2]/c_eol:.3f} V. Sub-100 ms loaded excursions below 2.2 V are Eaton "
       "question **E-8**.\n")

    pr("### 6c. Fault paths, clearing and containment (F3, F4)\n")
    tau = R1_IC*0.99*C1_IC*C1_EFF
    r_ext = R3[0] + R_FET_MIN + R_FUSE[0] + R_TRACE_MIN
    t_gate = FET_QG/(FET_VTH[0]/IC["r_out"][2])
    t_clr = IC["tshort"][2] + t_gate
    i_bound = IC["vcu"][2]/R3[0]
    p_tsd = (PORT["tsd"] - PORT_T)/PORT["rthja"]
    e_cell = 0.5*cmax*((VF*FB_HI)**2 - IC["vdl"][0]**2)
    pr(f"**(1) Downstream of the port (TPS63802, V_BR side, any converter failure):** U_P limits to {ilim[0]:.2f}–{ilim[2]:.2f} A in "
       f"tLIM {PORT['tlim']*1e6:.0f} µs [S]. The IC's VDD stays ≥ VDL min − ILIM max × ESR(0 °C EOL) = "
       f"{IC['vdl'][0] - ilim[2]*cell(H, 0, 'eol')[1]:.3f} V ≥ {IC['vdd_min']} V ✓ (the reason for RILIM {PORT['rilim']:.0f} Ω instead of 610 Ω, "
       f"whose 2.46 A gives {IC['vdl'][0] - 2.46*cell(H, 0, 'eol')[1]:.2f} V). Above OC max {ioc[1]:.2f} A the IC opens DO in ≤ "
       f"{IC['tdiov1'][2]*1e3:.0f} ms; at {ilim[0]:.2f}–{ioc[1]:.2f} A (overlap) the port heats to TSD {PORT['tsd']:.0f} °C, asserts FLT "
       f"({PORT['tdflt']*1e6:.0f} µs) and firmware turns it OFF (FW-OC2 counts it). Firmware dead: the port cycles on TSD (20 K hysteresis), "
       f"average port dissipation ≤ (TSD − {PORT_T:.0f} °C)/RθJA = {p_tsd:.2f} W [C], fault power ≤ V × ILIM max = "
       f"{VF*FB_HI*ilim[2]:.1f} W peak, until the IC UV trip; total energy ≤ the cell's float→VDL energy {e_cell/1e3:.1f} kJ (C max). "
       f"Fuse: {ilim[2]:.2f}² A² × 128 ms = {ilim[2]**2*0.128:.2f} A²s ≪ {FUSE['i2t_melt']} A²s melt; ILIM max/In = {ilim[2]/FUSE['i_n']:.2f} "
       "→ the fuse is not the clearing element here (by design).\n")
    pr("**(2) Pack region (PACK+ net to GND before the port: port VIN, BQ25173 OUT, sense dividers):** sensed by R3, cleared by the IC's "
       f"VSHORT in ≤ tSHORT max {IC['tshort'][2]*1e6:.0f} µs + gate {t_gate*1e6:.0f} µs if its VDD holds (R1·C1 τ ≥ {tau*1e3:.2f} ms). "
       f"Loop outside the cell min {r_ext*1e3:.0f} mΩ.\n")
    pr(f"| Cell state | V0 | ESR Ω | I A | Terminal V | VDD at tSHORT max | IC clears? | I²t (≤ {t_clr*1e3:.2f} ms) A²s | Fuse class if IC fails | Cell rating |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    bound_t = {}
    for lab, ta, life, esrf in (("new, ESR min [E]", 25, "nom", ESR_MIN_F), ("new, ESR max", 25, "nom", 1.0),
                                ("EOL 25 °C", 25, "eol", 1.0), ("EOL 15 °C", 15, "eol", 1.0), ("EOL 5 °C", 5, "eol", 1.0),
                                ("EOL 0 °C", 0, "eol", 1.0)):
        _, r = cell(H, ta, life)
        r = r*esrf
        for v0 in (VF*FB_HI, V_WORK, IC["vdl"][0]):
            i_ = v0/(r + r_ext)
            vf_ = i_*r_ext
            vdd = vf_ + (v0 - vf_)*math.exp(-IC["tshort"][2]/tau)
            ok = vdd >= IC["vdd_min"] and i_*R3[0] >= IC["vshort"][2]
            n = i_/FUSE["i_n"]
            fc = "≤ 100 ms (≥ 10 In)" if n >= 10 else "≤ 120 s (≥ 2 In)" if n >= 2 else "not guaranteed"
            pr(f"| {lab} | {v0:.3f} | {r:.3f} | {i_:.1f} | {vf_:.2f} | {vdd:.2f} | {'yes' if ok else '**no**'} | {i_**2*t_clr:.2f} | {fc} | "
               f"{'≤ 4.25 A cont.' if i_ <= 4.25 else '28 A 3 s' if i_ <= 28 else 'Isc 54.3 A'} |")
    for life in ("eol", "nom"):
        tb = None
        for ta in range(25, -1, -1):
            _, r = cell(H, ta, life)
            v0 = IC["vdl"][0]
            i_ = v0/(r + r_ext)
            vf_ = i_*r_ext
            if vf_ + (v0 - vf_)*math.exp(-IC["tshort"][2]/tau) >= IC["vdd_min"]:
                tb = ta
            else:
                break
        bound_t[life] = tb
    pr(f"\n**Boundary:** at V0 = VDL min the IC clears a bolted pack-region short down to a cell at **{bound_t['eol']} °C (EOL)** and "
       f"{bound_t['nom']} °C (new, ESR max). Below that the residual is a **single component failure inside the pack region** (port VIN or "
       "BQ25173 OUT die short; cracked ceramic). Mitigation by construction: C-6 (only ≥ 1 kΩ-series elements bridge PACK+ to the "
       "cell−/R3 island; ≥ 0.5 mm spacing, solder-mask dam), pack-region capacitors as series pairs (open-mode), minimal net; then the "
       "fuse at the class above with containment ≤ V × I for ≤ 120 s and ≤ the cell energy; bench gate B-S1. Breaking capacity: "
       f"≤ {i_bound:.0f} A (VCU max / R3 min, every other R = 0) < {FUSE['ir']:.0f} A UL [S].\n")
    pr("**(3) Bypass (current that does not pass R3):** no populated element bridges cell+ / PACK+ to the cell− island (BST and C_B "
       "removed; C-6). The only paths are the cell's own tabs (Eaton construction; Isc 54.3 A rated [S]) and the post-fuse tab-to-tab "
       f"strip, which the fuse clears: I = V/(ESR + fuse + copper) ≥ {IC['vdl'][0]/(cell(H, 0, 'eol')[1] + R_FUSE[2] + R_TRACE_DIS):.1f} A at 0 °C EOL "
       f"= {IC['vdl'][0]/(cell(H, 0, 'eol')[1] + R_FUSE[2] + R_TRACE_DIS)/FUSE['i_n']:.1f} In → ≤ 120 s. Layout keeps that strip ≥ 2 mm with "
       "Kapton under the cell (C-7).\n")
    pr("**(4) Failed switch (double faults):**\n")
    pr("| First failure | Second | Stopped by | Bound |\n|---|---|---|---|")
    pr(f"| FET1 short (DO cannot open) | downstream fault | port ILIM + TSD/FLT → firmware | ≤ {ilim[2]:.2f} A, ≤ {p_tsd:.2f} W avg in U_P |")
    pr(f"| FET1 short | pack-region short | fuse | class above |")
    pr(f"| U_P short (no limit) | downstream fault | IC VDIOV1/VSHORT (VDD holds: fault is behind the converter's own limit or R ≥ path) | as round 5 |")
    pr(f"| U_P open / stuck off | — | store lost (safe) | FLT/firmware reports |")
    pr(f"| FET2 short | charger fault | IC cannot stop charge; V_PRE max {V_PRE_HI:.3f} V < 4.35 V surge; FW_CHG_OK cannot act (CO) → /CE + TPS61023 EN | ≤ {V_PRE_HI:.3f} V |")
    pr(f"| IC dead | any | port ILIM (discharge), BQ25173 CV + FW (charge), fuse | as above |")
    pr(f"\n**Pulse / thermal stress:** FET pair in a pack-region short: ≤ {min(i_bound, IC['vcu'][2]/(r0*ESR_MIN_F + r_ext)):.0f} A for ≤ "
       f"{t_clr*1e3:.2f} ms vs ISM {FET_ISM:.0f} A [S] (pulse-width basis is TI-2). U_P in limit: designed behaviour (TSD) [S]. Fuse I²t in "
       f"an IC-cleared short ≤ {(IC['vcu'][2]/(r0*ESR_MIN_F + r_ext))**2*t_clr:.2f} A²s < {FUSE['i2t_melt']} A²s (no nuisance opening) [C].\n")
    pr("### 6d. Storage, unpowered (F3 / storage)\n")
    tot = PARTS["HSH1840"]["leak"] + LEAK_ON
    tot_od = PARTS["HSH1840"]["leak"] + LEAK_OD
    pr(f"Cell leakage bound {PARTS['HSH1840']['leak']*1e6:.0f} µA [S, 72 h value used as a bound]; board {LEAK_ON*1e6:.1f} µA above VDL "
       f"(IC 5 + BQ25173 IQ_OUT 0.8 + U_P ISD {PORT['isd25']*1e6:.1f} (25 °C; unpowered storage ≤ 25 °C room) + TPS63802 ISD 0.6 [S] + sense dividers 3.4 [E]); {LEAK_OD*1e6:.1f} µA after a UV trip.\n")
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
    pr(f"| V12 | Backfeed into the cell | **blocked in hardware, bounded by the IC:** TPS63802 MODE = GND (PFM, no negative inductor "
       f"current) + U_P reverse-current block (VOUT > VIN + {PORT['vrcb']*1e3:.0f} mV, {PORT['trcb']*1e6:.0f} µs); IC VCU bound OCV ≤ "
       f"{v_ocv_max:.3f} V behind both | [S/C] |")
    pr(f"| V13 | Discharge port U_P TPS22950CDDCR between PACK+ and TPS63802 VIN, RILIM {PORT['rilim']:.0f} Ω 1 %, ON = DISCH GPIO | "
       f"ILIM {ilim[0]:.2f}–{ilim[2]:.2f} A; IQ {PORT['iq']*1e6:.0f} µA while ON (store side, not line); RON ≤ {r_port(2.5)*1e3:.0f} mΩ at 2.5 V | [S/C] |")
    pr("| V14 | ADC CH11 = CELL−_S (cell − tab, offset divider to REF3125); CELL+_S Kelvin moves ahead of the fuse | was v2-reserved | design |")
    pr("| V15 | 74HC165 spare bit = U_P FLT (open-drain, 100 k pull-up to 3V3: 0.109 mW only while asserted) | delta request | design |")
    pr("| V16 | FW_CHG_OK GPIO (open-drain wired-AND with NTC_OK; default blocked) | one GPIO | design |")
    pr("| V17 | BST (TLV7031, D_B, C_B, Q_K) DNP; L-D re-ruling requested | no line or 3V3 effect (cell-powered) | design |")
    pr("| V18 | Line budget, first second, H-VA-FAULT | **no change from round 5**: U_P, CH11, FLT and FW_CHG_OK are store-side or "
       "3V3 µW-level; V1–V7 unchanged | [C] |")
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
