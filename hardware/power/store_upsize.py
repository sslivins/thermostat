"""Energy-store upsizing study, round 8 (issue #9). Calculated, not measured.

Round 8 (review #9 7720789338 F1-F9; lead rulings in the round-8 brief):
  - F1: Q_EN3 (DMN2041L-7, gate = G_D) in parallel with Q_EN2: the BLOCK chain is Q_EN1 (NTC_OK) in series with
    (Q_EN2 || Q_EN3), so FET2 (CO) is on during a permitted discharge. Must rerun with FET2 on; body diode only below the
    NTC cold edge (L-C exception).
  - F2: fail-off <= 500 ms at the consumer (ruling). Two-stage consumers: stage 1 = G_X (latch AND request), stage 2 =
    G_X AND PE2, PE2 = TPS3831 RESET AND WDO_rx (1 M pull-down: open WDO inhibits). /CE = SN74LVC1G38 NAND(G_C, PE2) on
    V_BR; TPS63802 EN = G_D (100 k pull-down); U_P ON = G2_D. U100 and the U_P ON divider removed.
  - F3/F4: UVK, LOT-session and LOT-idle on one TLV7034 quad; kill chain is level + hold (node T drives Q_K directly,
    U_T Q feeds back through D_Q): a stuck comparator output cannot mask the others. LOT divider is a 3-resistor string
    (no switch in the divider), idle channel gated by an SN74AUP1G08 with IDLE_SEL; full tolerance (0.1 % + TCR) and
    5 % overdrive detection edges; transient bounds.
  - F5: U_P VIN floor with every return-path drop; UVK transient floor; PACK+ post-fuse sense.
  - F6: Must at eta 0.80 and 0.85 with the full BT1 debit (2.338 -> 2.500 V); store backlight cap lowered to the
    smallest value that passes at eta 0.80 (UX ceiling). B-E1 stays release-blocking.
  - F7: settled-full uses the real BQ25173 STAT polarity (LOW = VOUT > 98 % VREG); BT1 tail charge after READY modelled.
  - F8: install-by 21 days; 'earliest possible trip' wording. F9: H-LOT-SRC (LPV821 second source, pre-freeze).

Round 7 (review #9 7718373889 F1-F8; lead rulings in the round-7 brief and #9 7717874323):
  - F1: charge-side bounds are signed and split into guaranteed bounds [C/S] and estimated surges [E]. The charge permit is an
    explicit series pair (Q_EN1 gate = NTC_OK, Q_EN2 gate = CHG_P) that pulls Q_OV's gate low; Q_OV holds FET2 (CO) off
    whenever the pair is not both on. Reset, high-Z, 3V3 loss -> blocked. U_P ON passes reverse current (TPS22950 blocks only
    when OFF); that path is counted as a charge source and stopped by FET2.
  - F2: ADC error = relative 0.45 % + absolute 7.5 mV (ranges -0.25..+4.5 V and -4.5..+0.25 V); every threshold rounded
    outwards. One fail-safe rule for any abnormal CELL-_S; NVS latch read before any enable.
  - F3/F4: UVK (second TLV3012B, cell-terminal undervoltage kill, ~2.33 V) added; the BST2 hold is now a crisp latch-retry
    timer (SN74LVC1G123 monostable, 61-128 ms) driving Q_K; the C_S/R_S analogue hold is retired. Tolerance-closed fault-R
    coverage sweep; retry stress (peak, duty, RMS, per-pulse I2t, DO contention, charger feed); residuals listed.
  - F5: BT1 19.5 F -> READY 19.66 min + admission dwell 2.3 s + attempt cadence 10 s; handoff break-before-make 2 s.
  - F6: 'full' = 3 qualified rest readings spanning 120 s (rise <= 3.0 mV, read error 2.4 mV) + BQ25173 STAT low, no blink;
    exact rest timing; one missed rest scored on every declaration; urgent-RX allowance 2 % below V5.
  - F7: install-by is conditional (ship OCV 3.00 +- 0.05 V, 0 C capacitance, leakage maxima, VDL max endpoint).
  - F8: no Eaton dependency; each E-item is a conservative assumption plus a check.

Round 6b (lead rulings #9 7717583714; Stefan: C wire or adapter assumed, LIC kept, fixed R_ISET reviewed before
production):
  - L-F/L-D: backup short trip BST2 fitted (TI TLV3012B comparator + integrated reference, cell-powered via D_B/C_B,
    senses R3, drives Q_K DMN2041L on FET1's gate through R_DO 2.2 k; hiccup with ~35-190 ms off-time). Every
    pack-region short that passes R3 is interrupted within tens of microseconds at every corner.
  - L-E: BT1 charges first after a double-empty start; target (c) is counted from BT1 READY.
  - L-G: target (a) relaxed to <= 12 min; FW-4 dark RX duty chosen as the highest passing value on the grid.
  - Li-ion pouch carry-over dropped (LIC kept).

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
  - FW-5 (round 7, store side only): no store discharge while BT1 is not READY; BT1 itself is outside the store
    permits (lead ruling, #10 rev 7) and may top off during a session (debited from the Must).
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


LED_300_W = B.led_w(B.LED_FLOOR)     # 78 mA, the round-7 store backlight cap (UX: min(user, ALS, night cap, 300))
LED_STORE_CD, LED_STORE_W = 300, LED_300_W   # round 8 (F6): replaced at import by store_cap() (smallest cut that passes the Must at eta 0.80)
LED_400_W = led_w_cd(400)            # UX: state the EOL runtime at 400 cd/m2
LED_DEG_W = led_w_cd(40)             # UX ruled degraded ceiling 40 cd/m2 (~10.4 mA)
T_REQ, T_SHOULD, T_CUT = 900.0, 600.0, 2700.0
FW4 = {}
T_A = 720.0                                 # target (a): session end -> V5, round 6b L-G (was 600 s)


def radio(rx_frac=1.0):
    """Average radio rail W: TX for D_TX of the time, RX for rx_frac of the rest."""
    return (1 - D_TX)*rx_frac*RX_W + D_TX*TX_W


ACT = B.REST_AWAKE - TXAVG + radio() + RADAR_AWAKE
ENVELOPES = [  # key, label, rest W (VBUCK side, includes radar)
    ("LEG", "round 1 legacy: REST awake (2 % TX, no RX), no radar", B.REST_AWAKE),
    ("ACT", "active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope)", ACT),
    ("ACT+H", "ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state)", ACT + HOLD_W),
]
BT1_F, BT1_V, BT1_VLO = 19.5, 2.5, 0.0   # hold-up cell F (15 F +30 % tolerance max, power-architecture.md), charge target V, empty [S/E]
ETA_BT1 = 0.85                           # TPS61094 charge-path efficiency for the top-off debit [E]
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
ESR_MIN_F = 0.5                 # no published minimum ESR; stress basis 0.5 x initial DC max [E; incoming check X-ESR]
                                # (the rated Isc 54.3 A = 3.8 V / 70 mOhm is the DC max, so it is not a minimum-ESR bound)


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


# --------------------------------------------------------------- BST2 + UVK + U_T (round 7): cell-domain fast kill, latch-retry.
# TI TLV3012B (SBOS300C, Apr 2023, B-grade tables 6.9/6.10): push-pull comparator with integrated reference.
#   REF 1.223/1.242/1.260 V [S 6.9]; VOS <= 9 mV (-40..125 C) [S]; hysteresis 2-8 mV total [S]; specified VS 1.8-5.5 V [S];
#   tPD-LH <= 4 us at VOD 100 mV, VSTEP 200 mV, CL 10 pF, 25 C [S 6.10] -- used only where the overdrive is >= 100 mV;
#   below that 20 us [E; TI-5]; power-on time 1.9 ms [S]; IQ 3.1 uA (25 C) / 3.6 uA (-40..125 C) per comparator [S].
# TI SN74LVC1G123 (SCES586E, Mar 2024): retriggerable monostable, VCC 1.65-5.5 V [S]; tpd B->Q <= 57 ns at 1.8 V, CL 50 pF
#   [S 5.8]; tw = K R C with tw 1.0-1.1 ms at 0.1 uF / 10 k (K 1.0-1.1) [S 5.8]; Rext >= 5 k at 2 V [S 5.3]; Rext/Cext
#   leakage +-0.25 uA [S]; ICC 20 uA max quiescent (spec at 5.5 V, used as the bound) [S]; ICC active 165-280 uA while
#   timing (1.65-3 V) [S]; IOH -4 mA at 1.65 V [S].
# Supply V_B = cell+ Kelvin (ahead of the fuse) -> R_BS 1.0 k -> C_B 22 uF to VSS (no diode: the 22 ms time constant holds
#   V_B through any microsecond collapse; with FET1 off the terminal recovers and refills C_B).
# BST2: IN+ = VINI (R3 FET side) via 1 k / 1 nF; IN- = REF via 1.37 M / 100 k (1 %). OUT -> D_OR1 (RB751S40) -> node T.
# UVK:  IN- = cell+ Kelvin via R_UT 866 k / R_UB 1.00 M (0.1 %) with C_UV 220 pF (tau ~0.1 ms); IN+ = REF.
#       OUT high when the divided terminal < REF. OUT -> D_OR2 -> node T.
# Node T (100 k to VSS) -> Q_K DMN2041L-7 gate directly (round 8 level path) and -> U_T B input (A = VSS, CLR = V_B); U_T Q ->
#   D_Q (RB751S40) -> node T holds it high for tw after the comparator releases. Q_K drain on
#   FET1's gate, source VSS; R_DO 2.2 k between the IC's DO pin and FET1's gate. Every trip holds FET1 fully off for tw, then
#   retries (re-trips within the response time if the fault persists). Q_K is driven rail-to-rail, never in its linear region.
BST2 = dict(ref=(1.223, 1.242, 1.260), vos=0.009, hys=(0.002, 0.008), tpd_s=4e-6, tpd_e=20e-6, iq25=3.1e-6, iqt=3.6e-6,
            vs_min=1.8, rt=1.37e6, rb=100e3, rtol=0.01, r_in=1e3, c_f=1e-9, r_bs=1.0e3, c_b=22e-6, r_do=2.2e3,
            t_or=0.05e-6, t_ut=57e-9, qk_ciss=0.6e-9, qk_vth=(0.5, 1.2), i_ut=4e-3, t_gate=1e-6, qk_rds=0.10, qk_idss=1e-6)
UVK = dict(r_t=866e3, r_b=1.00e6, rtol=0.001, c=220e-12, ctol=0.10)
UT = dict(r=499e3, rtol=0.01, c=(10e-6*0.9*0.85*0.75, 10e-6*1.1*1.05), k=(1.0, 1.1), ii=0.25e-6, icc_q=20e-6, icc_q_typ=0.1e-6,
          icc_act=(165e-6, 280e-6))


def bst2_trip():
    """(min, nom, max) rising trip voltage on R3 (VINI - VSS), V [C]."""
    b = BST2
    lo = b["ref"][0]*b["rb"]*(1 - b["rtol"])/(b["rt"]*(1 + b["rtol"]) + b["rb"]*(1 - b["rtol"]))
    hi = b["ref"][2]*b["rb"]*(1 + b["rtol"])/(b["rt"]*(1 - b["rtol"]) + b["rb"]*(1 + b["rtol"]))
    nom = b["ref"][1]*b["rb"]/(b["rt"] + b["rb"])
    return lo - b["vos"], nom, hi + b["vos"] + b["hys"][1]/2


def uvk_band():
    """UVK falling trip (min, nom, max) and rising release max at the cell terminal, V [C]."""
    b, u = BST2, UVK
    k_lo = 1 + u["r_t"]*(1 - u["rtol"])/(u["r_b"]*(1 + u["rtol"]))
    k_hi = 1 + u["r_t"]*(1 + u["rtol"])/(u["r_b"]*(1 - u["rtol"]))
    k = 1 + u["r_t"]/u["r_b"]
    fall_lo = (b["ref"][0] - CMP7["vos"] - CMP7["hys"][1]/2)*k_lo
    fall_hi = (b["ref"][2] + CMP7["vos"] - CMP7["hys"][0]/2)*k_hi
    rel_hi = (b["ref"][2] + CMP7["vos"] + CMP7["hys"][1]/2)*k_hi
    return fall_lo, b["ref"][1]*k, fall_hi, rel_hi, k


def uvk_tau():
    u = UVK
    r = u["r_t"]*u["r_b"]/(u["r_t"] + u["r_b"])
    return r*u["c"]*(1 - u["ctol"]), r*u["c"]*(1 + u["ctol"])


def chain_t():
    """Round 8 level path: comparator output -> diode-OR -> node T = Q_K gate directly (U_T no longer in the path; it only
    holds node T high through D_Q for tw after the comparator releases) -> Q_K gate charge at the comparator IOH bound
    2 mA [E; TLV7034/TLV3012B output] -> FET1 gate discharge [S/C/E]."""
    b = BST2
    return b["t_or"] + b["qk_ciss"]*1.8/CMP7["ioh"] + b["t_gate"]


# Round 8 (F3/F4 simplification): UVK, LOT-session and LOT-idle share one TI TLV7034 quad (push-pull), SLVSE13J [S]:
#   VIO +-8 mV max (-40..125 C); VHYS 2/7/17 mV at 25 C, 3-25 mV over temperature (the model's CMP_HYS row) [S];
#   IB 2 pA typ (10 pA used) ; ICC per channel 315 nA typ / 750 nA max (1.8 V); VS 1.6-6.5 V; tPD 3 us TYPICAL only at
#   100 mV overdrive -> bounded at 20 us [E]; power-on: VCC > 1.6 V for 200 us. Channel D unused (IN+ = VSS, IN- = V_B,
#   output low). Supply V_B (cell domain). BST2 stays on its own TLV3012B, which also supplies REF to UVK.
CMP7 = dict(vos=0.008, hys=(0.003, 0.025), tpd=20e-6, icc=0.75e-6, icc_typ=0.315e-6, ioh=2e-3, vs_min=1.6)


def bst2_resp(v_r3, trip=None):
    """Fault-onset-to-FET1-off for a step to v_r3 on R3 at the given trip (default: max) [C/S/E]."""
    b = BST2
    vt = bst2_trip()[2] if trip is None else trip
    if v_r3 <= vt:
        return INF
    t_rc = b["r_in"]*b["c_f"]*math.log(v_r3/(v_r3 - vt))
    tpd = b["tpd_s"] if v_r3 - vt >= 0.100 else b["tpd_e"]
    return t_rc + tpd + chain_t()


def uvk_resp(v0, vt, trip):
    """Terminal step v0 -> vt (vt < trip): filter time to cross trip (slow tau) + tPD + chain [C/E]."""
    if vt >= trip:
        return INF
    tau = uvk_tau()[1]
    t_f = tau*math.log((v0 - vt)/(trip - vt)) if v0 > trip else 0.0
    od = (trip - vt)/uvk_band()[4]
    tpd = CMP7["tpd"]          # round 8: TLV7034 tPD is typical-only in SLVSE13J; 20 us bound at every overdrive [E]
    return t_f + tpd + chain_t()


def ut_tw():
    """U_T pulse (min, max), s: K x R x C with Rext/Cext leakage [S/E]."""
    u = UT
    rmin, rmax = u["r"]*(1 - u["rtol"]), u["r"]*(1 + u["rtol"])
    lk = u["ii"]/(1.8/rmax)
    return u["k"][0]*rmin*u["c"][0]*(1 - lk), u["k"][1]*rmax*u["c"][1]*(1 + lk)


# --------------------------------------------------------------- LOT (round 8): low-trip channel on R3, same kill chain.
# Lead Q-L2 ruling (7b): the 1.5-5 Ohm pack-region band must be held off in a bounded time. LOT compares the filtered pack
# current against the cell terminal voltage (a resistance threshold R_th = G R3 / k), with a lower-R_th (session) channel
# that is always armed and a high-R_th (idle) channel that is gated off only while a discharge is granted.
# Round 8 (F3, simplification): no switch inside the divider (the 7b Q_G leg had a uA x R error), and both channels sit on
# the TLV7034 quad shared with UVK:
#   VINI -> R_D 100 k 1 % -> C_D 1.0 uF X7R (tau_D) -> LPV821 U_A (non-inverting, G = 1 + R_F 1.00 M / R_G 10.0 k) -> U_A out
#   String from cell+ Kelvin to VSS: R_T (top) / R_M / R_B 100 k, 0.1 % 25 ppm/K, total ~3.0 M; C_K 100 nF C0G at the
#   session tap. Session tap (R_M + R_B) -> TLV7034 ch B IN-; idle tap (R_B) -> ch C IN-; IN+ of both = U_A out.
#   ch B out -> D_OR3 (RB751S40) -> node T (always armed).
#   ch C out -> SN74AUP1G08 A (VCC = V_B); B = IDLE_SEL -> D_OR4 -> node T.
#   IDLE_SEL: R_G2 220 k to V_B, C_G 22 uF X7R to VSS; Q_INV DMN2041L-7 (gate = DISCH_P, source VSS) pulls it low through
#   R_S 22 Ohm while a discharge is granted; after DISCH_P falls it recharges through R_G2 (idle re-arms after the filtered
#   session current has decayed). DISCH_P missing / low -> IDLE_SEL high -> idle armed (most sensitive).
#   U_A out also -> 10 k / 100 nF -> spare ADC channel as I_PACK (firmware, not credited) [U: channel, #10].
# LPV821 SNOSD36A (Dec 2017) [S]: VS 1.7-3.6 V (abs max 4.0 V); VOS +-10 uV max; IQ 650 nA typ / 790 nA max (25 C); GBW 8 kHz;
#   SR 3.3 V/ms; RRIO; differential input abs max +-0.3 V. Over-temperature IQ not published: x1.5 [E]. Second source: H-LOT-SRC.
# SN74AUP1G08 (SCES502) [S]: VCC 0.8-3.6 V (abs 4.6 V); VIH 1.6 V / VIL 0.7 V (VCC 2.3-2.7 V), 2.0 / 0.9 V (3.0-3.6 V);
#   ICC 0.9 uA max (-40..85 C); II +-0.5 uA max. Between 2.7 and 3.0 V the model uses VIH 2.0 V and VIL 0.7 V (outer rows);
#   below 2.3 V (only under UVK) VIH 1.6 V is kept as the bound [E].
# Resistor tolerance: 0.1 % + 25 ppm/K x 25 K = 0.1625 % per resistor (string and gain) [S class / C].
LOT = dict(g=1 + 1.00e6/10.0e3, gtol=2*0.001625*(1.00e6/10.0e3)/(1 + 1.00e6/10.0e3), vos_a=10e-6, iq_a=0.79e-6*1.5,
           iq_a_typ=0.65e-6, r_d=100e3, rdtol=0.01, c_d=1.0e-6, cdtol=(0.75, 1.25), rtol=0.001625, t_amp=2.0e-3,
           margin_ft=1.15, r_b=100e3, r_tot=3.0e6, c_k=100e-9, rth_idle=100.0, ib_c=10e-12, od=1.05,
           r_g2=220e3, c_g=(22e-6*0.9*0.85*0.60, 22e-6*1.1*1.05), r_s=22.0, rds_inv=0.10, vil_lo=0.7,
           i_sel_leak=1e-6 + 0.5e-6,     # Q_INV IDSS (1 uA at 20 V, used as the bound) + AUP II [S]; + C_G leakage below
           aup_icc=0.9e-6, aup_tpd=10e-9)
# tau_D band: R 1 % x C (X7R +-10 %, +-15 % temp; DC bias negligible at mV) [E]. C_G 22 uF X7R: -10 % tol, -15 % temp,
# -40 % DC bias at 3.4 V (min) / +10 %, +5 % (max) [E]; C_G insulation >= 500 ohm.F -> 22.7 Mohm [S class].

def lot_tau():
    l = LOT
    return l["r_d"]*(1 - l["rdtol"])*l["c_d"]*l["cdtol"][0], l["r_d"]*(1 + l["rdtol"])*l["c_d"]*l["cdtol"][1]


def burst_f(tau):
    """Worst filtered fraction of a step present for T_BURST every 200 ms (FW-TX1) through a first-order RC of tau [C]."""
    return (1 - math.exp(-T_BURST/tau))/(1 - math.exp(-0.200/tau))


_LOT_MEMO = {}


def lot_normal(eta=0.80):
    """Legitimate session loads seen by LOT, normal domain only (burst-min terminal >= V_WORK: firmware ends the session there;
    below it a LOT trip is a wanted second UV stop, not a false trip). Rows (vt, i_filt, i_steady, i_burst, esr, t_amb) [C].
    Load = p_cell(300 cd/m2, ACT + BT1 top-off) at eta; burst = p_step(eta)."""
    if ("normal", eta) in _LOT_MEMO:
        return _LOT_MEMO[("normal", eta)]
    p = p_cell(LED_STORE_W, ACT + HOLD_W, 1.232, eta)     # round 8: the store backlight cap (§3)
    fb = burst_f(lot_tau()[0])
    out = []
    for ta in (0, 5, 15, 25):
        for life in ("eol", "nom"):
            _, esr = cell(("HSH1840",), ta, life)
            for j in range(0, 121):
                vt = 2.40 + j*(VF*FB_HI - 2.40)/120
                i = p/vt
                for _ in range(30):
                    i = p/max(vt - i*r_path(vt), 0.5)
                vin = vt - i*r_path(vt)
                ib = p_step(eta)/vin
                if vt - ib*esr < V_WORK:
                    continue
                out.append((vt, i + ib*fb, i, ib, esr, ta))
    _LOT_MEMO[("normal", eta)] = out
    return out


def lot_kr(r_t, r_m, r_b, tap):
    """Tap ratio (min, nom, max) of the R_T/R_M/R_B string, tap 's' (session, R_M + R_B) or 'i' (idle, R_B) [C]."""
    t = LOT["rtol"]
    lo_part = r_m + r_b if tap == "s" else r_b
    hi_part = r_t if tap == "s" else r_t + r_m
    return (lo_part*(1 - t)/(hi_part*(1 + t) + lo_part*(1 - t)), lo_part/(hi_part + lo_part),
            lo_part*(1 + t)/(hi_part*(1 - t) + lo_part*(1 + t)))


def lot_itrip(kr, v, hi):
    """Filtered pack current at which a LOT channel trips for IN- = k x v [C].
    hi=False: earliest possible trip (false-trip side): k min, VIO against us, no hysteresis credit.
    hi=True: detection bound: latest trip (k max, VIO, half the maximum hysteresis, IB, amp VOS) x 1.05 overdrive, so a
    fault at or above it trips within tau_D max x ln 21 plus the fixed delays."""
    l, c = LOT, CMP7
    e_ib = l["ib_c"]*1.0e6
    if hi:
        lat = (kr[2]*v + c["vos"] + c["hys"][1]/2 + e_ib + l["g"]*(1 + l["gtol"])*l["vos_a"])/(l["g"]*(1 - l["gtol"])*R3[0])
        return lat*l["od"]
    return max(0.0, kr[0]*v - c["vos"] - e_ib - l["g"]*(1 + l["gtol"])*l["vos_a"])/(l["g"]*(1 + l["gtol"])*R3[2])

E192 = [100, 101, 102, 104, 105, 106, 107, 109, 110, 111, 113, 114, 115, 117, 118, 120, 121, 123, 124, 126, 127, 129, 130, 132,
        133, 135, 137, 138, 140, 142, 143, 145, 147, 149, 150, 152, 154, 156, 158, 160, 162, 164, 165, 167, 169, 172, 174, 176,
        178, 180, 182, 184, 187, 189, 191, 193, 196, 198, 200, 203, 205, 208, 210, 213, 215, 218, 221, 223, 226, 229, 232, 234,
        237, 240, 243, 246, 249, 252, 255, 258, 261, 264, 267, 271, 274, 277, 280, 284, 287, 291, 294, 298, 301, 305, 309, 312,
        316, 320, 324, 328, 332, 336, 340, 344, 348, 352, 357, 361, 365, 370, 374, 379, 383, 388, 392, 397, 402, 407, 412, 417,
        422, 427, 432, 437, 442, 448, 453, 459, 464, 470, 475, 481, 487, 493, 499, 505, 511, 517, 523, 530, 536, 542, 549, 556,
        562, 569, 576, 583, 590, 597, 604, 612, 619, 626, 634, 642, 649, 657, 665, 673, 681, 690, 698, 706, 715, 723, 732, 741,
        750, 759, 768, 777, 787, 796, 806, 816, 825, 835, 845, 856, 866, 876, 887, 898, 909, 920, 931, 942, 953, 965, 976, 988]


def e96(x):
    """Nearest E192 value (0.1 % series; name kept) [C]."""
    dec = 10**math.floor(math.log10(x))
    return min((v/100*dec for v in E192 + [1000]), key=lambda v: abs(v - x))

def lot_string(r_m):
    """String with R_B fixed and R_T chosen so the total stays ~r_tot (idle k ~ R_B / r_tot) [C]."""
    l = LOT
    r_t = e96(l["r_tot"] - r_m - l["r_b"])
    return r_t, r_m, l["r_b"]


def lot_tau_v(r_t, r_m, r_b):
    """Session-tap filter: (R_T || (R_M + R_B)) x C_K, (min, max) [C]."""
    rp = r_t*(r_m + r_b)/(r_t + r_m + r_b)
    return rp*0.98*LOT["c_k"]*0.95, rp*1.02*LOT["c_k"]*1.05


def lot_ft_ok(r_m):
    """Worst false-trip ratio of the session channel over the normal domain: earliest trip / filtered load current, with the
    IN- dip of a TX burst filtered by tau_V min (least filtering) [C]."""
    r_t, r_m, r_b = lot_string(r_m)
    kr = lot_kr(r_t, r_m, r_b, "s")
    fv = burst_f(lot_tau_v(r_t, r_m, r_b)[0])
    worst = (INF, None)
    for vt, i_f, i, ib, esr, ta in lot_normal():
        v_in = vt - ib*esr*fv
        m = lot_itrip(kr, v_in, False)/i_f
        if m < worst[0]:
            worst = (m, (vt, i_f, v_in, ta, esr))
    return worst


def lot_net():
    """Smallest R_M (lowest session R_th = widest coverage) whose false-trip ratio is >= margin_ft [C]."""
    if "net" in _LOT_MEMO:
        return _LOT_MEMO["net"]
    l = LOT
    cands = sorted({e96(10e3*10**(x/192.0)) for x in range(0, 3*192)} )
    cands = [r for r in cands if r <= l["r_tot"] - l["r_b"] - 300e3]     # keep R_T >= ~300 k
    r_m = next(r for r in cands if lot_ft_ok(r)[0] >= l["margin_ft"])
    r_t, r_m, r_b = lot_string(r_m)
    _LOT_MEMO["net"] = dict(r_t=r_t, r_m=r_m, r_b=r_b, r_tot=r_t + r_m + r_b, kr_s=lot_kr(r_t, r_m, r_b, "s"),
                            kr_i=lot_kr(r_t, r_m, r_b, "i"), ft=lot_ft_ok(r_m), tau_v=lot_tau_v(r_t, r_m, r_b))
    return _LOT_MEMO["net"]


def lot_resp(i_ss, i_det):
    """Fault onset to FET1 off for a step to i_ss, given the detection bound i_det (= 1.05 x latest trip). Below i_det the
    fault is not counted as covered (INF). tau_D max x ln(i/(i - latest)) <= tau_D max x ln 21, + amp + tPD + chain [C/E]."""
    if i_ss < i_det:
        return INF
    lat = i_det/LOT["od"]
    return lot_tau()[1]*math.log(i_ss/(i_ss - lat)) + LOT["t_amp"] + CMP7["tpd"] + chain_t()


def lot_sel():
    """IDLE_SEL timing [C/E]: t_dis (DISCH_P high -> IDLE_SEL guaranteed low, idle channel gated), re-arm (min, max) after
    DISCH_P falls, the static high level at the lowest V_B, and the VIH margin there."""
    l = LOT
    vb_hi = VF*FB_HI
    leak = l["i_sel_leak"] + vb_hi/(500.0/l["c_g"][1])
    t_dis = (l["r_s"] + l["rds_inv"])*l["c_g"][1]*math.log(vb_hi/l["vil_lo"]) + l["aup_tpd"]
    t_min = l["r_g2"]*0.99*l["c_g"][0]*math.log(vb_hi/(vb_hi - l["vil_lo"]))
    t_max, vmarg = 0.0, INF
    vb_lo = uvk_band()[0]
    for j in range(0, 101):
        vb = vb_lo + j*(vb_hi - vb_lo)/100
        vih = 1.6 if vb < 2.7 else 2.0
        vf = vb - leak*l["r_g2"]*1.01
        vmarg = min(vmarg, vf - vih)
        if vf > vih:
            t_max = max(t_max, l["r_g2"]*1.01*l["c_g"][1]*math.log(vf/(vf - vih)))
        else:
            t_max = INF
    return dict(t_dis=t_dis, t_min=t_min, t_max=t_max, vmarg=vmarg, leak=leak)


def lot_start(n):
    """Transient margins (earliest trip / filtered current) [C]:
      idle: session start, the idle channel is still armed until IDLE_SEL is low (t_dis); the filtered current rises from 0
            with tau_D min, plus the U_P/TPS63802 input-capacitor charge spread over tau_D min, at the lowest normal V.
      sess: session channel against the same start transient (max over time; always armed).
      end:  idle re-arm min vs the time for the filtered current to decay (tau_D max) below the idle earliest trip.
      chg:  charge -> discharge: U_A starts from its low rail (VINI <= 0 in charge); no overshoot credit is taken (EL-6)."""
    td_lo, td_hi = lot_tau()
    nm = lot_normal()
    vt_lo = min(x[0] for x in nm)
    i_max = max(x[1] for x in nm)
    q_inr = 44e-6*1.2*VF*FB_HI
    sel = lot_sel()
    t = sel["t_dis"]
    i_t = i_max*(1 - math.exp(-t/td_lo)) + (q_inr/td_lo)
    idle = lot_itrip(n["kr_i"], vt_lo, False)/i_t
    sess = INF
    for s in range(1, 4000):
        tt = s*1e-4
        i_s = i_max*(1 - math.exp(-tt/td_lo)) + (q_inr/td_lo)*math.exp(-tt/td_lo)
        sess = min(sess, lot_itrip(n["kr_s"], vt_lo, False)/i_s)
    dec = td_hi*math.log(i_max/lot_itrip(n["kr_i"], V_WORK, False))
    return dict(idle=idle, sess=sess, t_dis=t, i_t=i_t, dec=dec, end=sel["t_min"]/dec, vt=vt_lo)


def lot_leak(typ=False):
    """Cell-side standing draw added by LOT in the idle state, A [S/C]: U_A IQ + string + AUP1G08 ICC + Q_INV IDSS + AUP II +
    C_G insulation (R_G2 carries only those leakages when idle). TLV7034 channels are counted once in prot_leak."""
    l = LOT
    if typ:
        return l["iq_a_typ"] + 3.41/l["r_tot"] + 0.1e-6
    return l["iq_a"] + 3.8/(l["r_tot"]*0.99) + l["aup_icc"] + l["i_sel_leak"] + 3.8/(500.0/l["c_g"][1])

def prot_leak(typ=False):
    """Cell-side standing draw of BST2 + UVK + U_T + Q_K + LOT, A, at <= 3.8 V [S/C]."""
    b, u = BST2, UVK
    # round 8: BST2 TLV3012B + the TLV7034 quad (UVK, LOT-S, LOT-I, spare) replace three TLV3012B
    iq = (b["iq25"] if typ else b["iqt"]) + 4*(CMP7["icc_typ"] if typ else CMP7["icc"])
    div = b["ref"][1]/(b["rt"] + b["rb"]) + 3.8/(u["r_t"] + u["r_b"])
    return iq + div + (UT["icc_q_typ"] if typ else UT["icc_q"]) + (0.0 if typ else b["qk_idss"]) + lot_leak(typ)


VM_RES_LOAD = 3.4e-6          # residual pack load with the port off: sense dividers (2 x 1.7 uA) [E design] + port ISD (below)

R_PATH_CHG = R3[2] + r_fet(3.0) + R_FUSE[2] + R_TRACE_DIS    # charge path [C/E]

# =============================================================== 4. firmware thresholds
FB_LO, FB_HI = 0.99*0.998, 1.01*1.002       # BQ25173 FB 0.8 V +-1 % [S SLUSDY6 6.5], 0.1 % divider
VF = 3.37                                   # design float [E design, round 6: 3.35 -> 3.37 V to keep +60 s after the port RON, settle gap and 2-channel ADC]
# Cell sense (round 7, F2): CELL+_S range -0.25..+4.50 V and CELL-_S range -4.50..+0.25 V wrt GND, each an offset divider
# with the offset injected ratiometrically from the ADS7953 REF (REF errors scale the signal only). 12 bit over 4.75 V
# -> 1.16 mV per LSB referred.
#   relative: REF3125 0.2 % initial [U] + 20 ppm/K x 50 K drift [U] + divider ratio 0.1 % (0.05 % resistors) [E]
#             + ADS7953 gain +-2 LSB = 0.05 % [S SLAS605C] -> 0.45 %
#   absolute: CELL+ offset 3.5 + INL 1.5 LSB = 5 LSB = 5.8 mV [S] + injection mismatch 0.2 mV [E] = 6.0 mV;
#             CELL- auto-zeroed at every dark rest (U_P off, charger paused, DO/CO on: true value 0 within uV) -> drift
#             since the last zero 1.0 mV [E] + gain on <= 84 mV 0.4 mV [C]; total 7.5 mV.
ADC_REL, ADC_ABS = 0.0045, 0.0075
LSB = 4.75/4096


def stop_hi(set_v):
    """Highest true voltage at which a 'reading <= set_v' test can fire (reading low) [C]."""
    return (set_v + ADC_ABS)/(1 - ADC_REL)


def stop_lo(set_v):
    """Lowest true voltage at which a 'reading <= set_v' test has certainly fired (reading high) [C]."""
    return (set_v - ADC_ABS)/(1 + ADC_REL)


def ceil_mv(v):
    return math.ceil(v*1000 - 1e-9)/1000


RELAX = 0.010                               # rest-OCV relaxation after charging, 2 s rest [E]; Must is scored from float min - RELAX
V_WORK = 2.50                               # Eaton minimum rated working voltage [S ELX1491]
I_BURST_MAX = 1.20                          # A: steady + TX-burst store current bound used by the burst-min prediction [C, s6b]
DRIFT_END = 0.001                           # V: OCV fall in the 210 ms firmware response at I max, C EOL [C, s6b]
V_END_SET = ceil_mv((V_WORK + DRIFT_END)*(1 + ADC_REL) + ADC_ABS)   # firmware: reserve ends at burst-min reading <= this [C]
V_END_LATE = stop_hi(V_END_SET)             # the highest true terminal at which it can end (ADC reads low) [C]
DEG_S, RES_FLOOR_J = 60.0, 0.779            # UX reserve s at 40 cd/m2 [UX #9 7711679764]; contract L5 reserve J [S]
RISE_MIN, RISE_NOM, RISE_MAX = 2.0, 4.0, 12.0   # K powered self-heating [E mechanical-concept s7; ruled 2/4/12 until TH2]
ROOM_MUST, ROOM_SHOULD, ROOM_MIN, ROOM_MAX = (15, 25), 5, 0, 25
T_RES = (25, 15, 5)                         # cell C at which the reserve is enforced (EOL), no rise credit
T_RESTLEN = 2.0                             # s: charge paused for each rest reading [E design]
T_REST = 60.0                               # s: rest cadence (exact: charge off in the last 2 s of every interval) [E design]
T_REGRANT = 0.200 + 0.050                   # s: after each rest (and at handoff) charge resumes only after the permit re-grants (t_on max 200 ms, §6e) + consumer restart (TPS61023 start + BQ25173 soft start, 50 ms [E/U]); /CE = NAND(G_C, PE2) on V_BR (round 8), so every rest goes through CHG_CMD [C/E]
DUTY_CHG = (T_REST - T_RESTLEN - T_REGRANT)/T_REST
N_SETTLE = 3                                # 'full': N consecutive qualified rest readings spanning (N-1) x T_REST >= 60 s [ruling F6]
SETTLE_RES = 2*LSB                          # V: one-sided rise read error (CELL+ and CELL- each +-1 LSB local DNL/INL) [S/C]
SETTLE_DV = 0.0030                          # V: accepted rise over the N-reading span [E design]
T_SLIP = T_REST                             # s: one missed rest (wake-free block: urgent RX, error) delays any declaration <= one cadence [E rule]
T_HANDOFF = 2.0                             # s: discharge-end / BT1-READY -> store /CE low, break-before-make [E rule]
D_PRE = 0.02                                # dark RX allowance below V5 (urgent RX), FW-4 split [E rule]
T_DWELL, T_XC = 2.3, 10.0                   # contract HU14 admission <= 2.3 s, HU retry cadence <= 10 s [S contract]


def settle_gap(c, r):
    """Largest (float - OCV) at which the CV taper can still pass the settled test with the read error against us [C]."""
    span = (N_SETTLE - 1)*(T_REST - T_RESTLEN - T_REGRANT)
    return (SETTLE_DV + SETTLE_RES)*c*(r + R_PATH_CHG)/span


def i_settle(c):
    """Charge current that would raise the OCV by DV + RES over the qualified span [C]."""
    return (SETTLE_DV + SETTLE_RES)*c/((N_SETTLE - 1)*(T_REST - T_RESTLEN - T_REGRANT))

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
    led = LED_STORE_W if led is None else led
    p = p_cell(led, rest, p_set, eta)
    vres = ures if ures is not None else v_res(keys, vf)
    v0 = vf*FB_LO - RELAX - settle_gap(c, r) if start is None else start
    t, ocv, i, col = discharge(c, r, v0, stop_hi(vres), p, eta=eta, xv=xv)
    p_deg = p_cell(LED_DEG_W, rest, p_set, eta)
    # reserve start: OCV when the burst-min terminal equals vres/(1 + tol)
    vt_lo = stop_lo(vres)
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


# Round 8 (F6): full BT1 debit per session. BT1 is outside the store permits and may refill from the bottom of the READY
# band (2.338 V) to its 2.500 V target during a session; that energy is drawn through the throttled line branch, i.e.
# effectively from the store, with no line credit [C].
BT1_V_LO_READY = 2.338


def bt1_debit_j(eta=ETA_SB):
    """Cell energy (J) for one full BT1 refill 2.338 -> 2.500 V at C max, through eta_BT1 and the store converter [C]."""
    return 0.5*BT1_F*(BT1_V**2 - BT1_V_LO_READY**2)/ETA_BT1/eta


def must_t(room, eta=ETA_SB, led=None, vf=VF):
    """Must seconds at a room (EOL, no rise credit): score minus the full BT1 debit at the session's converter input [C]."""
    s = score(["HSH1840"], vf, room, "eol", ACT, 1.232, led=led, eta=eta)
    return s["t"] - bt1_debit_j(eta)/s["p"], s


def store_cap(eta=0.80, step=5):
    """Smallest backlight reduction from 300 cd/m2 (5 cd/m2 steps) that keeps the Must >= 15 min + 60 s at 15 and 25 C
    rooms at eta (F6 smallest fix: UX allows a lower ceiling on store power) [C]."""
    cd = 300
    while cd >= 100:
        led = LED_300_W if cd == 300 else led_w_cd(cd)
        if all(must_t(room, eta, led)[0] >= T_REQ + 60 for room in ROOM_MUST):
            return cd, led
        cd -= step
    return None, None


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
COLD_CAN_B, COLD_CAN_A, HOT_CAN = 0.0, 5.0, 55.0   # window B (selected; E-3 is a conservative assumption + bench check, #9 7717874323), A (comparison), hot [E]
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
T_BT1_CHG = BT1_F*2.420/BT1_I          # empty -> 2.420 V at ICHG min, C max [C]
T_BT1_READY = T_BT1_CHG + T_DWELL + T_XC   # + HU14 admission dwell + one attempt cadence [C/S]
V_DECL_FULL = round(((VF*FB_LO*(1 - ADC_REL) - 2*ADC_ABS)/(1 + ADC_REL) - RELAX - 0.005)*1000)/1000   # slowest unit reaches it [C]


def fw_thresholds(t_amb, life=None):
    """Firmware V5/V15 (true OCV) at the can temperature: max over EOL and new-max (life=None) of the OCV giving 5 / 15
    min of ACT to the earliest V_RES stop; life given: in-situ C estimate -10 % [E]. ESR = EOL max at T [C]."""
    vstop = stop_hi(v_res(["HSH1840"]))
    esr = combo(["HSH1840"])[2]*cold(t_amb)[1]*EOL_ESR
    out = []
    for secs in (300, 900):
        vv = []
        for lf in (("eol", "new-max") if life is None else (life,)):
            c, r = cell(["HSH1840"], t_amb, lf)
            c = c if life is None else c*0.9
            vv.append(v_for(c, max(r, esr), p_cell(LED_STORE_W, ACT, 1.232), vstop, secs))
        out.append(max(vv))
    if life is not None:
        # firmware uses the lower of the fixed table (max over EOL and new-max, a bound for every cell in between) and the
        # in-situ estimate: both are guaranteed, so the lower one is too [C]
        tab = fw_thresholds(t_amb)
        out = [min(a, b) for a, b in zip(out, tab)]
    return tuple(out)


def fw_est(v):
    """Slowest firmware rest-OCV estimate: reading low (rel and abs), est = (reading - ABS)/(1 + REL) - RELAX <= true [C]."""
    return (v*(1 - ADC_REL) - 2*ADC_ABS)/(1 + ADC_REL) - RELAX


T_FAST = 15.0      # s: adaptive rest cadence once the estimate is within V_NEAR of V5 (F6 smallest fix, used only if needed)
V_NEAR = 0.030     # V: > one 60 s step at the highest charge rate (0.165 A x 60 s / 357 F = 28 mV) so the window cannot be jumped over in one cadence; wider windows add rests and cost (c) time (0.050 V gave (c) +58 s)
T_REENTRY = BT1_F*(2.420 - 2.338)/BT1_I + T_DWELL + T_XC   # one BT1 READY loss and re-admission (HU4 -> HU3) [C/S]
T_BT1_TAIL = BT1_F*(BT1_V - 2.338)/BT1_I   # round 8 (F7): BT1 keeps charging after READY (or after a session) up to 2.500 V: worst 2.338 -> 2.500 V at ICHG min, C max; the store charge sees HOLDCHG for this long [C]


def charge_seq(c, r, v0, t_amb, d_cap, bt1_empty=False, t_end=None, tmax=4*3600, dt=1.0, p_set=1.232, life=None,
               cold_can=COLD_CAN_B, d_pre=None, fast=False):
    """Dark charging from OCV v0 (round 7). t = 0 is the handoff instant (session end, or BT1 READY when BT1 was empty);
    CHG_CMD starts at T_HANDOFF (break-before-make) and charge flows from T_HANDOFF + T_REGRANT. NTC window B blocks below
    its worst rising edge. BT1 is outside the permits (its top-off is debited in the Must, not here). Dark RX duty: d_pre
    below V5 (urgent-RX allowance), d_cap from V5 to 'full', then free.
    Exact rests: charge is off for the last T_RESTLEN s of each cadence interval (counted from the confirmed grant-low) and
    for T_REGRANT after the reading while the permit re-grants; the reading is taken at the end of the rest. Partial steps
    are integrated by their on-fraction.
    Cadence T_REST (fast=True: T_FAST while the slowest estimate is within V_NEAR below V5). Declarations, slowest unit:
      V5   at a rest reading with est >= V5_fw;
      full at a 60 s-cadence reading that completes N_SETTLE consecutive qualified readings whose total true rise is
           <= SETTLE_DV - SETTLE_RES (reading error against us), with est >= V_DECL_FULL.
    Below VDL max the IC is in overdischarge: charge flows through the FET1 body diode (VF_BODY in the headroom).
    Returns raw declaration times (from t = 0) and scored times (+ one missed rest: the cadence in force for V5,
    N_SETTLE x T_REST for 'full', since a missed rest resets the run)."""
    v5f, _ = fw_thresholds(t_amb, life)
    vreg = VF*FB_LO
    tc_nom = pick_ntc(cold_can)[0]
    if t_amb < ntc_edges(tc_nom)[1]:
        return dict(t5=INF, t15=INF, t5s=INF, t15s=INF, t_bt1=INF, v_end=v0, v15=None, blocked=True, cad5=T_REST)
    d_pre = D_PRE if d_pre is None else d_pre
    v, t, t5, t15, run = v0, 0.0, None, None, []
    cad = T_REST
    next_rest = T_HANDOFF + cad
    last_rest = -1e9
    cad5 = T_REST

    def _ov(a0, a1, b0, b1):
        return max(0.0, min(a1, b1) - max(a0, b0))
    while t < tmax:
        if t_end is not None and t >= t_end:
            break
        hold = t5 is not None or t < T_BT1_TAIL     # round 8 (F7): BT1 tail charge after READY / session end
        rest = rest_dark(1.0 if t15 is not None else (d_pre if t5 is None else d_cap))
        xv = VF_BODY if v < IC["vdl"][2] else 0.0
        f_on = (dt - _ov(t, t + dt, -1e9, T_HANDOFF + T_REGRANT) - _ov(t, t + dt, next_rest - T_RESTLEN, next_rest)
                - _ov(t, t + dt, last_rest, last_rest + T_REGRANT))/dt
        f_on = max(0.0, f_on)
        on = f_on > 0.0
        i = min(i_chg_guar(p_set, rest, hold), max(0.0, (vreg - v)/(r + R_PATH_CHG)),
                max(0.0, (V_PRE_LO - v - xv)/(B.RON_CHG + r + R_PATH_CHG))) if on else 0.0
        if t >= next_rest:
            est = fw_est(v)
            if t5 is None and est >= v5f:
                t5, cad5 = t, cad
            if cad == T_REST:
                run.append(v)
                run = run[-N_SETTLE:]
                if (t15 is None and len(run) == N_SETTLE and est >= V_DECL_FULL
                        and run[-1] - run[0] <= SETTLE_DV - SETTLE_RES):
                    t15, v15 = t, v
            cad = T_FAST if (fast and t5 is None and est >= v5f - V_NEAR) else T_REST
            last_rest = t
            next_rest = t + cad
        if on and i <= 1e-6 and t5 is None:
            break
        if t5 is not None and t15 is not None and t_end is None:
            break
        v += i*f_on*dt/c
        t += dt
    t_bt1 = T_BT1_READY if bt1_empty else 0.0
    t5 = INF if t5 is None else t5
    t15 = INF if t15 is None else t15
    return dict(t5=t5, t15=t15, t5s=t5 + cad5, t15s=t15 + N_SETTLE*T_REST, t_bt1=t_bt1, v_end=v,
                v15=v15 if t15 < INF else None, blocked=False, cad5=cad5)
# Round 8 (F6): the store backlight cap is the largest 5 cd/m2 step <= 300 that passes the Must at eta 0.80 [C].
_cap = store_cap(0.80)
if _cap[0] is not None:
    LED_STORE_CD, LED_STORE_W = _cap
# --------------------------------------------------------------- 3V3 / V_BR / cell-side adds (rev 10)
P_3V3_ITEMS = [
    ("TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max", 3.3*2*0.9e-6, "S SLVSE13J"),
    ("NTC divider, worst at 70 C (10 k + NTC)", None, "C"),
    ("NTC threshold string 200 k", 3.3**2/200e3, "E design"),
    ("NTC_OK pull-up 100 k (worst: output low, out of window)", 3.3**2/100e3, "E design"),
    ("CHG_P / DISCH_P grant pull-down 10 k (one grant high at a time; the other is low)", 3.3**2/10e3, "E design"),
    ("Permit logic quiescent (round 8): 2 x TLV3012B 3.6 uA + TPS3831 0.5 uA + 6 x AUP 0.9 uA + SN74LVC08A 10 uA [S class; verify SCAS283] + 2 x REF divider 12.6 uA", 3.3*(2*3.6e-6 + 0.5e-6 + 6*0.9e-6 + 10e-6 + 2*12.6e-6), "S/C"),
    ("WDO_rx pull-down 1 M at stub B (WDO high = not asserted)", 3.3**2/1e6, "E design"),
    ("TPS63802 EN pull-down 100 k (only while G_D is high, i.e. in a session)", 3.3**2/100e3, "E design"),
    ("Permit pumps while toggling: 2 x (C_c 47 nF x 3.3 V x 50 Hz + HB filter 10 nF x 3.3 V x 100 Hz)", 3.3*2*(47e-9*3.3*50 + 10e-9*3.3*100), "C"),
    ("Dead-time RC 100 k from NP_X (idle high) to C_d: no DC after charge; Schmitt input only", 0.0, "C"),
    ("BQ25173 STAT pull-up 330 k (STAT low at float)", 3.3**2/330e3, "E design; STAT leakage 1 uA max -> 0.33 V drop [S]"),
]
P_VBR_ITEMS = [
    ("Q_OV gate pull-up 1 M to V_BR (pulled low by the Q_EN1/Q_EN2 permit pair)", 3.3**2/1e6, "E design"),
    ("BQ25173 /CE pull-up 100 k to V_BR (LVC1G38 output low = charge enabled)", 3.3**2/100e3, "E design"),
    ("SN74LVC1G38 on V_BR, ICC 10 uA max", 3.3*10e-6, "S SCES482 class"),
]
BST2_LEAK = prot_leak(typ=False)   # incl. LOT (round 7b)
LEAK_ON = IC["i_ope"] + 0.8e-6 + PORT["isd25"] + 0.6e-6 + 3*1.7e-6 + BST2_LEAK   # IC + BQ25173 IQ_OUT max + port ISD max 25 C + TPS63802 ISD [S] + 3 sense dividers (CELL+, CELL-, PACK+ round 8) [E] + kill chain + LOT
LEAK_OD = IC["i_od"] + 1.7e-6 + BST2_LEAK              # after a UV trip (DO off): IC + the cell- sense divider + BST2 (across the cell) [S/E]


def prices():
    try:
        return json.load(open(os.path.join(HERE, "store_prices.json")))
    except Exception:
        return None


# =============================================================== output
def fm(s):
    return "∞" if s == INF else f"{s/60:.1f}"


# --------------------------------------------------------------- Store permits (round 7 addition, #10 scope ruling).
# The store owns the charge (CHG_P) and discharge (DISCH_P) permits. Per direction X in {C, D}:
#   HB_X (GPIO55 = CHG_CMD, GPIO54 = DISCH_CMD; 100 k pad pull-down) -> R_s 10 k / C_f 10 nF C0G (rejects fast toggling)
#   -> U_HB (SN74AUP2G17 Schmitt buffer, VCC = V_SYS) -> R_p 1 k -> C_c 47 nF C0G -> D_P (BAT54S: clamp to GND, transfer)
#   -> C_s 470 nF C0G || R_b 470 k 1 % (node V_s) -> U_PX TLV3012B IN- ; IN+ = REF x 0.606 (39.2 k / 60.4 k 0.1 %) with
#   R_h 2.0 M from the output (positive feedback) -> NP_X (high = idle, push-pull) -> U_INV SN74AUP2G14 -> P_X.
#   Dead time: R_d 100 k 1 % from NP_X to node Dn_X, C_d 470 nF X7R to GND, BAT54 (anode Dn, cathode NP_X) resets it at
#   once when a request appears -> U_DT SN74AUP2G17 -> DD_X (high = direction X idle for >= t_dead).
#   Arm latch U_LX SN74AUP1G74: CLK = P_X (rising), D = DD_Y (the other direction idle long enough), PRE = V_SYS,
#   CLR = CL_X = PE2 AND NP_Y; grant G_X = Q_X AND P_X (SN74LVC08A quad, round 8), 10 k pull-down.
#   PE2 = U_SV TPS3831K33DQNR RESET (push-pull, valid from VDD 0.6 V; MR tied to V_SYS) AND WDO_rx (1 M pull-down) (SN74AUP2G08).
# Sources: TI SN74AUP1G17 SCES579J (Sep 2017) table 6.x; SN74AUP1G74 (SCES601); SN74AUP1G08 (SCES502) VOH/VOL/Ioff;
#   TLV3012B SBOS300C (Apr 2023); TPS3831/9 SBVS193D (Jul 2015) 7.5/7.6; TPS3430 SBVS366A (Oct 2021) 6.5/6.6;
#   TPS22950 SLVSFJ2B (Feb 2023); TPS61023 (VEN_H/VEN_L); BQ25173 /CE VIH/VIL; onsemi BAT54 Rev. 3 (Sep 2017).
PERM = dict(
    vsys=(2.857, 3.6),            # V_SYS while PE2 can be high: TPS3831K33 VIT- min [S] .. AUP/LVC 3.6 V limit [design]
    voh_drop=0.10,                # AUP VOH >= VCC - 0.1 V at |IOH| <= 20 uA (0.8-3.6 V, -40..85 C) [S]
    vf=(0.0, 0.37),               # BAT54 VF: 0 (conservative for the high case) .. 320 mV at 1 mA, 25 C + 2 mV/K to 0 C [S/E]
    cc=47e-9, cs=470e-9, ctol=0.05,   # C0G +-5 % [S class]
    rb=470e3, rtol=0.01,
    r1=39.2e3, r2=60.4e3, r_tol=0.001, rh=2.0e6,
    period=(0.016, 0.020),        # HB full period (two toggles) [firmware rule FW-HB1]
    rs=10e3, cf=10e-9, cf_tol=0.05,
    vtp_ratio=(1.88/3.6, 2.29/3.0),   # AUP Schmitt VT+ / VCC over the 3 V row (VCC 3.0-3.6) [S]
    vtm_ratio=(0.88/3.6, 1.24/3.0),   # VT- / VCC [S]
    rd=100e3, cd=470e-9, cd_tol=(0.75, 1.10),   # X7R incl. DC bias and ageing [E]
    tpd_cmp=13.5e-6,              # TLV3012 tPD at 10 mV overdrive (typ, 25 C) [S typ] -- bounded below as [E] x 2
    tpd_log=6.2e-9 * 3,           # AUP gate tpd max at 3.3 V (2G08 6.2 ns) x 3 stages [S]
    ioff=0.6e-6, r_pd=10e3,       # AUP Ioff max (-40..85) [S]; grant pull-down
    sv_vit=(2.857, 2.974), sv_hys=0.029, sv_td=(0.120, 0.350), sv_tpd=20e-6, sv_vpor=0.6, sv_mr_r=(10e3, 30e3),
    wd_twdu=(1.36, 1.84), wd_trst=(0.170, 0.230), wd_vpor=0.8,
    i_leak_d2=0.2e-6,             # BAT54 D2 sub-threshold / reverse current bound at <= 3.6 V, 0-45 C [E from IR 2 uA at 25 V]
    t_stale=0.2,                  # firmware input-freshness bound [FW-HB3]; round 8: 0.2 s so stale + T_OFF <= 500 ms
    ud=(47e3, 33.2e3), ud_tol=0.01,   # DISCH_P -> U_P ON divider (top, bottom), 1 % (round 7, P13 fix) [design]
    vsys_undef=0.8,               # AUP specified from VCC 0.8 V; below it the output may follow V_SYS [S]
)
# Consumers of the grants (round 8, F2): (name, turn-off after its driving signal falls, label, VIL max, VIH min, stage).
# Stage 1 = G_X (latch AND request, SN74LVC08A quad, VCC = V_SYS). Stage 2 = G_X AND PE2, PE2 = TPS3831 RESET AND WDO_rx
# (SN74AUP2G08: one gate makes PE2, the other G2_D). /CE uses an SN74LVC1G38 open-drain NAND powered from V_BR.
PERM_CONS = [
    ("BQ25173 /CE = LVC1G38 NAND(G_C, PE2), VCC = V_BR, 100 k pull-up to V_BR", 1e-3 + 5e-6,
     "NAND tpd <= 4.5 ns [S SCES482]; /CE rise 100 k x 15 pF x ln 10 = 3.5 us [C]; charge stop after /CE high not specified [U]: 1 ms [E]",
     0.8, 2.0, 2),
    ("Q_EN2 gate in the BLOCK chain (G_C)", 5e-3, "BLOCK rises via 1 M x Q_OV Ciss <= 2 nF, ln 10 = 4.6 ms [E]", 0.5, 2.5, 1),
    ("U_P TPS22950 ON = G2_D (10 k pull-down)", 1e-3, "tOFF 15 us + tFALL 120 us typ at 3.3 V [S typ]; bound 1 ms [E]", 0.35, 1.0, 2),
    ("TPS63802 EN = G_D (100 k pull-down)", 1e-3, "EN falling 0.97-1.03 V [S SLVSEU9D]; shutdown delay not specified [U]: 1 ms [E]", 0.97, 1.13, 1),
]

def perm_thr():
    """Comparator thresholds on V_s: (rise_min, rise_max, fall_min, fall_max), V [S/C]."""
    p = PERM
    out = {}
    for case in ("lo", "hi"):
        ref = BST2["ref"][0] if case == "lo" else BST2["ref"][2]
        f = -1 if case == "lo" else 1
        r1 = p["r1"]*(1 - f*p["r_tol"]); r2 = p["r2"]*(1 + f*p["r_tol"])
        vth0 = ref*r2/(r1 + r2); rth = r1*r2/(r1 + r2)
        vs = p["vsys"][0] if case == "lo" else p["vsys"][1]
        up = (vth0/rth + vs/p["rh"])/(1/rth + 1/p["rh"])
        dn = (vth0/rth)/(1/rth + 1/p["rh"])
        out[case] = (up + f*(BST2["vos"] + BST2["hys"][1]/2), dn + f*(BST2["vos"] + BST2["hys"][1]/2))
    return out["lo"][0], out["hi"][0], out["lo"][1], out["hi"][1]


def perm_pump(case):
    """Pump parameters: (a, VA, tau, period) for case 'slow' (on, minimum) or 'fast' (maximum) [C]."""
    p = PERM
    t = p["ctol"]
    if case == "slow":
        a = p["cc"]*(1 - t)/(p["cc"]*(1 - t) + p["cs"]*(1 + t))
        va = p["vsys"][0] - p["voh_drop"] - 2*p["vf"][1]
        tau = p["rb"]*(1 - p["rtol"])*p["cs"]*(1 - t)
        per = p["period"][1]
    else:
        a = p["cc"]*(1 + t)/(p["cc"]*(1 + t) + p["cs"]*(1 - t))
        va = p["vsys"][1] - 2*p["vf"][0]
        tau = p["rb"]*(1 + p["rtol"])*p["cs"]*(1 + t)
        per = p["period"][0]
    return a, va, tau, per


def perm_seq(case, n=400):
    """V_s just after each rising edge, from 0 V [C]."""
    a, va, tau, per = perm_pump(case)
    d = math.exp(-per/tau)
    v, seq = 0.0, []
    for _ in range(n):
        v = v*d*(1 - a) + a*va
        seq.append(v)
    return seq


def perm_bounds():
    p = PERM
    rmin, rmax, fmin, fmax = perm_thr()
    slow, fast = perm_seq("slow"), perm_seq("fast")
    n_on = next(i + 1 for i, v in enumerate(slow) if v > rmax)
    vss_min, vss_max = slow[-1], fast[-1]
    a, va, tau_x, _ = perm_pump("fast")
    # rejection: edges with no bleed at all (worst) that stay below the lowest rising threshold
    n_rej = 0
    while va*(1 - (1 - a)**(n_rej + 1)) < rmin:
        n_rej += 1
    _, _, tau_n, per_s = perm_pump("slow")
    t_on = n_on*per_s + 2*p["tpd_cmp"] + p["tpd_log"]
    t_off = tau_x*math.log(vss_max/fmin) + 2*p["tpd_cmp"] + p["tpd_log"]
    gap_ok = tau_n*math.log(vss_min/fmax)       # longest gap after an edge with no fall, at the steady minimum
    v_stuck = p["i_leak_d2"]*p["rb"]*(1 + p["rtol"])
    t_pass = p["rs"]*(1 - p["rtol"])*p["cf"]*(1 - p["cf_tol"])*math.log(1/(1 - p["vtp_ratio"][0]))
    t_dead = (p["rd"]*(1 - p["rtol"])*p["cd"]*p["cd_tol"][0]*math.log(1/(1 - p["vtp_ratio"][0])),
              p["rd"]*(1 + p["rtol"])*p["cd"]*p["cd_tol"][1]*math.log(1/(1 - p["vtp_ratio"][1])))
    cons_max = max(c[1] for c in PERM_CONS)
    bbm = t_dead[0] - p["tpd_log"] - cons_max
    return dict(thr=(rmin, rmax, fmin, fmax), n_on=n_on, vss=(vss_min, vss_max), n_rej=n_rej, t_on=t_on, t_off=t_off,
                gap_ok=gap_ok, v_stuck=v_stuck, t_pass=t_pass, t_dead=t_dead, cons_max=cons_max, bbm=bbm,
                v_rej=va*(1 - (1 - a)**n_rej))


def main():
    pr = print
    H = ["HSH1840"]
    pr("`store_upsize.py` round 8, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, "
       "[C] calculated, [E] estimate/design choice, [U] unverified proxy.\n")

    # ---------------- 1
    pr("## 1. Active-touch load envelope\n")
    pr(f"LED driver input at V_BR: store cap {LED_STORE_CD} cd/m² (round 8, F6; {LED_STORE_CD/CD_PER_MA:.0f} mA) {LED_STORE_W:.3f} W; 300 cd/m² (78 mA) {LED_300_W:.3f} W; 400 cd/m² ({400/CD_PER_MA:.0f} mA) {LED_400_W:.3f} W; "
       f"40 cd/m² degraded ceiling ({40/CD_PER_MA:.1f} mA) {LED_DEG_W:.3f} W [C]. Radio: RX {RX_W} W, TX burst {TX_W:.3f} W, FW-TX1 "
       f"{D_TX:.0%} → {radio():.4f} W. Radar on VBUCK, never on the store. Burst step at the store {p_step():.3f} W for ≤ {T_BURST*1e3:.0f} ms.\n")
    pr("| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W (converter input), store cap, η 0.85 | at 300 cd/m² | at 400 cd/m² | J for 15 min (cap) |")
    pr("|---|---|---|---|---|---|---|---|")
    for key, lab, rest in ENVELOPES:
        for pn, ps in P_SET.items():
            pr(f"| {key}: {lab} | {rest:.4f} | {pn} | {branch_w(rest, ps):.4f} | {p_cell(LED_STORE_W, rest, ps):.4f} | {p_cell(LED_300_W, rest, ps):.4f} | "
               f"{p_cell(LED_400_W, rest, ps):.4f} | {p_cell(LED_STORE_W, rest, ps)*T_REQ:.0f} |")
    pr(f"\n**FW-5 (round 7, store side only):** BT1 is outside the store permits (lead ruling; #10 rev 7 R7-1): it may charge at any "
       "time under its own charger and protection, and nothing on the store side inhibits it. The store side instead withholds its own "
       "discharge: DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY, so a full BT1 recharge (ACT+H) is not drawn from "
       "the store; that session runs line-only (dimmed, 'Saving power') until READY. A BT1 refill from the bottom of the READY band "
       "(2.338 V) to its target can still run during a session and is debited in full from the Must (§3, round 8). ACT+H is the FW-5-failure case.\n")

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
    pr(f"Firmware (FW-LOW). Cell sense error (round 7, F2): reading ∈ [v(1 − {ADC_REL:.2%}) − {ADC_ABS*1e3:.1f} mV, v(1 + {ADC_REL:.2%}) + "
       f"{ADC_ABS*1e3:.1f} mV] [S/E, §6b]. A 'reading ≤ set' test fires at a true value in [stop_lo, stop_hi] = [(set − abs)/(1 + rel), "
       "(set + abs)/(1 − rel)].\n")
    pr(f"- **V_END** (end of the degraded reserve), evaluated on the **predicted burst minimum** (steady reading − I_BURST_MAX × "
       f"(ESR(EOL, NTC T) + path max), so the next TX burst is covered before it happens): set = ceil_mV((2.500 + {DRIFT_END*1e3:.0f} mV "
       f"drift in the 210 ms response)(1 + rel) + abs) = **{V_END_SET:.3f} V** → true burst-min terminal ≥ {stop_lo(V_END_SET) - DRIFT_END:.4f} V "
       f"(≥ {V_WORK:.3f} V ✓ {'' if stop_lo(V_END_SET) - DRIFT_END >= V_WORK else '✗'}), ≤ {V_END_LATE:.3f} V. The IC (VDL max "
       f"{IC['vdl'][2]:.3f} V) never pre-empts firmware: margin {(V_WORK - IC['vdl'][2])*1e3:.0f} mV. UVK (§6c-2) falls at "
       f"{uvk_band()[0]:.3f}–{uvk_band()[2]:.3f} V, releases ≤ {uvk_band()[3]:.3f} V: {(V_WORK - uvk_band()[3])*1e3:.0f} mV below the lowest "
       "legitimate terminal, so it never acts in normal service.")
    pr(f"- **V_RES** (end of the counted session) set **{vres:.2f} V**: the lowest 10 mV step whose reserve (lowest V_RES stop → latest "
       f"V_END stop, 40 cd/m², EOL, cells {', '.join(str(t) for t in T_RES)} °C without rise credit) is ≥ {DEG_S:.0f} s and ≥ {RES_FLOOR_J} J.")
    tcb, thb, lcb, lhb = pick_ntc(COLD_CAN_B)
    ecb, ehb = ntc_edges(tcb), ntc_edges(thb)
    tca = pick_ntc(COLD_CAN_A)[0]
    eca = ntc_edges(tca)
    pr(f"- **NTC window B (selected; Eaton E-3 cold-charge limit taken conservatively as can ≥ 0 °C, checked on the bench, no supplier answer needed):** can ≥ {COLD_CAN_B:.0f} °C + offset {NTC_OFFSET:.0f} K + lag {NTC_LAG:.0f} K = "
       f"{lcb:.0f} °C; nominal cold **{tcb:.1f} °C**, edges {ecb[0]:.2f}–{ecb[1]:.2f} °C (T rising {ecb[2]['T rising'][0]:.2f}–"
       f"{ecb[2]['T rising'][1]:.2f}); hot nominal **{thb:.1f} °C**, edges {ehb[0]:.2f}–{ehb[1]:.2f} °C [C]. Window A (can ≥ "
       f"{COLD_CAN_A:.0f} °C) for comparison: nominal {tca:.1f} °C, edges {eca[0]:.2f}–{eca[1]:.2f} °C.")
    pr(f"- NTC divider worst 3V3 draw at 70 °C {3.3**2/(NTC_RPU + NTC_R25*math.exp(NTC_B*(1/343.15 - 1/298.15)))*1e3:.2f} mW [C].\n")

    # ---------------- 3
    pr("## 3. Runtime at EOL (F4 margin ruling)\n")
    pr(f"EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min "
       f"terminal), ACT at 1.232 W, η 0.85, the store backlight cap (round 8: {LED_STORE_CD} cd/m², below), path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no "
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
    e_top = bt1_debit_j(ETA_SB)
    t_top = e_top/s15[0]['p']
    FW4["must_topoff"] = s15[0]['t'] - t_top - T_REQ
    pr(f"**BT1 debit (round 8, full refill):** BT1 is outside the permits and may refill from the bottom of the READY band to its target "
       f"during a session: {BT1_F:.1f} F × ({BT1_V:.3f}² − {BT1_V_LO_READY:.3f}²)/2 / η_BT1 {ETA_BT1} = "
       f"{0.5*BT1_F*(BT1_V**2 - BT1_V_LO_READY**2)/ETA_BT1:.2f} J at BT1's charger input, / η_SB = **{e_top:.1f} J of cell energy** at η "
       f"{ETA_SB} ({bt1_debit_j(0.80):.1f} J at η 0.80), no line credit [C]. A second READY loss inside one session ends the store "
       "discharge (FW-5).\n")
    pr(f"**Must with the full debit, η 0.85 and 0.80 (round 8, F6):** rooms 15 and 25 °C, EOL, no rise credit; pass = ≥ 15 min + 60 s.\n")
    pr("| Backlight on store power | η | Room °C | min before debit | debit s | **min after debit** | margin s | pass |")
    pr("|---|---|---|---|---|---|---|---|")
    f6 = {}
    for cd_, led_ in ((300, LED_300_W), (LED_STORE_CD, LED_STORE_W)):
        for eta_ in (0.85, 0.80):
            for room in ROOM_MUST:
                tm, s_ = must_t(room, eta_, led_)
                f6[(cd_, eta_, room)] = tm
                pr(f"| {cd_} cd/m² ({led_:.3f} W) | {eta_:.2f} | {room} | {fm(s_['t'])} | {s_['t'] - tm:.0f} | **{fm(tm)}** | "
                   f"{tm - T_REQ:+.0f} | {'✓' if tm >= T_REQ + 60 else '✗'} |")
    FW4["f6"] = f6
    pr(f"\n**Smallest fix (F6):** at 300 cd/m² the Must {'passes' if min(f6[(300, 0.80, r)] for r in ROOM_MUST) >= T_REQ + 60 else 'misses'} "
       f"at η 0.80. The store backlight cap becomes **{LED_STORE_CD} cd/m²** (the largest 5 cd/m² step that passes at η 0.80 in both "
       f"rooms; UX already allows a lower ceiling on store power, confirmation asked). Worst margin at the cap: η 0.80 "
       f"{min(f6[(LED_STORE_CD, 0.80, r)] for r in ROOM_MUST) - T_REQ:+.0f} s, η 0.85 {min(f6[(LED_STORE_CD, 0.85, r)] for r in ROOM_MUST) - T_REQ:+.0f} s. "
       "No hardware change. B-E1 stays release-blocking: if the bench shows η < 0.80 the cap is re-derived from the measured η.\n")
    # settled-float declaration (round 7, F6)
    span = (N_SETTLE - 1)*(T_REST - T_RESTLEN - T_REGRANT)
    pr(f"**'Full' = settled float (round 7, F6):** firmware declares '15 min restored' only when **{N_SETTLE} consecutive qualified rest "
       f"readings** at the {T_REST:.0f} s cadence (spanning {(N_SETTLE - 1)*T_REST:.0f} s ≥ 60 s, {span:.0f} s of charge between the first "
       f"and the last) rose in total ≤ {SETTLE_DV*1e3:.1f} mV, the slowest estimate is ≥ {V_DECL_FULL:.3f} V, **and** BQ25173 STAT reports "
       "VOUT > 98 % VREG (round 8, F7: BQ25173 STAT is open drain: **LOW = VOUT > 98 % VREG**, HIGH (pulled up) = charging, 1 Hz "
       "blink = fault [S SLUSE15]); STAT must read a **steady LOW** over the 1 s before each rest (sampled with /CE low), never blinking. "
       "Read error on the rise: "       f"{SETTLE_RES*1e3:.2f} mV (± 1 LSB per channel, CELL+ and CELL−) [S/C]. A reading is **qualified** only if, over the whole interval "
       "since the previous one: /CE was low except the rest itself, PG low (input good), NTC_OK high (readback bit), CHG_P high, no "
       "MODE = 1 event, BT1 READY held, U_P OFF. An inhibited charger therefore cannot produce a 'settled' run: a flat reading with "
       "charge blocked is not qualified. A missed or unqualified rest **resets the run** (N readings needed again).\n")
    pr(f"Earliest declaration (fastest unit): the true rise over the {span:.0f} s of charge is ≤ DV + RES = {(SETTLE_DV + SETTLE_RES)*1e3:.2f} mV, "
       f"so the charge current is ≤ I_settle = (DV + RES) × C / {span:.0f} s; if the guaranteed charge current is ≥ 2 × I_settle that is CV "
       "taper, and the OCV ≥ float min − settle gap, gap = I_settle × (ESR + path). The Must is scored from there.\n")
    pr("| Room / cell °C | Life | C F | ESR Ω | settle gap mV | I_settle mA | min guaranteed I_CHG mA (BT1 top-off, RX 10 %) | "
       "CV implied? | settled OCV V | Must min from settled | margin s |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|")
    settle_ok = True
    for room in (15, 25):
        for life in ("eol", "new-max"):
            c, r = cell(H, room, life)
            gap = settle_gap(c, r)
            i_set = i_settle(c)
            i_g = i_chg_guar(1.232, rest_dark(0.10), True)
            st = score(H, VF, room, life, ACT, 1.232)
            ok = i_g >= 2*i_set
            settle_ok &= ok
            pr(f"| {room} | {life} | {c:.0f} | {r:.3f} | {gap*1e3:.1f} | {i_set*1e3:.1f} | {i_g*1e3:.0f} | {'yes' if ok else '**no**'} | "
               f"{fmin - RELAX - gap:.3f} | {fm(st['t'])} | {st['t'] - T_REQ:+.0f} |")
    FW4["settle_ok"] = settle_ok
    pr(f"\n{'Settled ⇒ CV in every case (guaranteed current ≥ 2 × I_settle).' if settle_ok else '**Settled does not imply CV in every case: use N = 4 / 180 s.**'} "
       "The Must margin is the EOL row. STAT steady LOW is a necessary condition only and is not credited in the bound (the BQ25173 "
       "has no current termination; STAT LOW only says VOUT > 98 % VREG).\n")
    # B-E1 (F5): converter-pin voltage and output power over the Must discharge
    c, r = cell(H, 15, "eol")
    tr_ = be1_trace(c, r, fmin - RELAX - settle_gap(c, r), stop_hi(v_res(H)), p_cell(LED_STORE_W, ACT, 1.232))
    pr(f"**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power {tr_['p_in']:.3f} W constant, output "
       f"{tr_['p_out']:.3f} W at η {ETA_SB} (V_BR side: LED {LED_STORE_CD} cd/m² store cap {LED_STORE_W:.3f} W less the throttled line branch); VIN at the pin "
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
    pr(f"V_BR → TPS61023 (V_PRE {V_PRE_LO:.3f}–{V_PRE_HI:.3f} V) → BQ25173 (/CE = SN74LVC1G38 NAND(G_C, PE2) on V_BR: charge only under the §6e grant; no separate /CE GPIO) → fuse → cell+; "
       f"return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path {R_PATH_CHG*1e3:.0f} mΩ. Headroom at the float: V_PRE min − float max "
       f"= {V_PRE_LO - fmax:.3f} V ≥ {VSLEEP:.3f} V ({'OK' if V_PRE_LO - fmax >= VSLEEP else 'FAIL'}). Overdischarge restart (DO off, charge "
       f"through the FET1 body diode): V_PRE min − (VDL max + {VF_BODY} V) = {V_PRE_LO - IC['vdl'][2] - VF_BODY:.3f} V ≥ BQ25173 dropout "
       f"(RON × I) {B.RON_CHG*I_SET[2]:.3f} V ({'OK' if V_PRE_LO - IC['vdl'][2] - VF_BODY > B.RON_CHG*I_SET[2] else 'FAIL'}); body-diode "
       f"dissipation ≤ {VF_BODY*I_SET[2]*1e3:.0f} mW until VDL.")
    pr(f"R_ISET {R_ISET/1e3:.2f} kΩ → I_CHG {I_SET[0]*1e3:.0f}/{I_SET[1]*1e3:.0f}/{I_SET[2]*1e3:.0f} mA [C]. Branch draw at the maximum, V_BR "
       f"{V_BR_FREE:.2f} V: {i_branch(I_SET[2], V_BR_FREE):.4f} A vs {i_avail(1.232, rest_dark()):.4f} A available (DK, 1.232 W); the V_BR loop "
       f"limits it where needed. Charge duty {DUTY_CHG*60:.2f}/60 (2 s rest per minute for the rest-OCV reading + {T_REGRANT*1e3:.0f} ms permit re-grant).\n")
    pr("| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |\n|---|---|---|---|---|")
    for lab, d in [("DK (contract, 2 % TX)", None)] + [(f"DK-RX D={d:.0%}", d) for d in (0.0, 0.2, 1.0)]:
        for hold in (False, True):
            pr(f"| {lab} | {rest_dark(d):.4f} | {'yes' if hold else 'no'} | {i_chg_guar(1.232, rest_dark(d), hold)*1e3:.0f} | "
               f"{i_chg_guar(1.30, rest_dark(d), hold)*1e3:.0f} |")
    pr("")
    pr("### 5b. Declarations and firmware rules (round 7, F5/F6)\n")
    pr(f"- **Exact rests through the permit:** /CE = NAND(G_C, PE2), so a rest is: stop CHG_CMD; wait for RB_CHG_P low "
       f"(≤ 268 ms; charge continues meanwhile and is not counted as rest); charge is then off for {T_RESTLEN:.0f} s; read; restart CHG_CMD; "
       f"charge resumes ≤ {T_REGRANT*1e3:.0f} ms later (t_on max 200 ms + consumer restart 50 ms [E/U]). Modelled as charge off for the last "
       f"{T_RESTLEN:.0f} s of every {T_REST:.0f} s interval plus {T_REGRANT*1e3:.0f} ms after it (and {T_REGRANT*1e3:.0f} ms after the "
       f"handoff), integrated exactly; declarations happen only at a reading. A stopped CHG_CMD ≥ 268 ms also satisfies FW-HB4, so the "
       "restart re-arms the latch. est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.")
    pr("- **V5** at a reading with the slowest estimate ≥ V5_fw (lower of the fixed table, max over EOL and new-max, and the in-situ C "
       "estimate −10 %). **Full** per §3.")
    pr(f"- **Dark RX (FW-4 split):** D_pre = {D_PRE:.0%} below V5 (urgent-RX allowance: wake-word-free OTA/command fetches, bounded), "
       "D = 10 % from V5 to full, unrestricted after full.")
    pr(f"- **Missed rest:** a rest that cannot run (urgent RX in the slot, ADC error, a wake) is rescheduled ≤ 5 s after the blocking "
       f"event; it resets the settled run. Every declaration is scored **+ one missed rest** (V5: + one cadence; full: + {N_SETTLE} × "
       f"{T_REST:.0f} s) and + the {T_HANDOFF:.0f} s break-before-make handoff (in the sequence: CHG_CMD starts {T_HANDOFF:.0f} s after the "
       f"session end or BT1 READY, charge from + {T_REGRANT*1e3:.0f} ms).")
    pr("- **Wakes** restart every target by definition (a wake is a new session).")
    pr(f"- **BT1 first (L-E, F5):** BT1 empty → store /CE high until BT1 READY. BT1 READY worst case = {BT1_F:.1f} F (15 F + 30 %) × "
       f"2.420 V / {BT1_I*1e3:.0f} mA = {T_BT1_CHG:.1f} s + HU14 admission {T_DWELL} s + one HU cadence {T_XC:.0f} s = **{T_BT1_READY:.0f} s "
       f"({T_BT1_READY/60:.2f} min)** [C/S]. Handshake: firmware sees HU READY (HU3), waits {T_HANDOFF:.0f} s, then sets store /CE low. "
       f"**READY lost** (MODE = 1 or HU13 expiry) → store /CE high at once, BT1 priority, the (c) clock pauses; re-entry (BT1 2.338 → "
       f"2.420 V + dwell + cadence) ≤ {T_REENTRY:.0f} s per event [C]. **Reset:** the store charger is off until a fresh CHG_CMD re-arm (§6e); BT1 charges by default (CHG_INH defaults to charge-allowed, #10 rev 7).\n")
    pr("| Cell °C | table: V5 / V15 (info) | EOL in-situ | new-max in-situ |")
    pr("|---|---|---|---|")
    for ta in (25, 15, 7, 5):
        a0, a1, a2 = fw_thresholds(ta), fw_thresholds(ta, "eol"), fw_thresholds(ta, "new-max")
        pr(f"| {ta} | {a0[0]:.3f} / {a0[1]:.3f} | {a1[0]:.3f} / {a1[1]:.3f} | {a2[0]:.3f} / {a2[1]:.3f} |")
    pr("")
    pr("### 5c. Recharge sequences (F5, F6)\n")
    pr(f"Targets: (a) end of a 15 min session → V5 ≤ {T_A/60:.0f} min; (b) → full ≤ 60 min; (c) firmware cut-off (V_END, OCV ≥ 2.500 V) "
       f"→ V5 ≤ {T_CUT/60:.0f} min, counted from BT1 READY when BT1 is also empty. **Each needs ≥ 60 s margin on the scored time** (raw "
       "declaration + one missed rest). Cell = room and room + 2 K, EOL and new-max, window B, FW-4 split.\n")
    vstop = stop_hi(vres)

    def run_grid(fast):
        rows_, allp_, worst_ = [], True, dict(a=INF, b=INF, c=INF)
        for room in (25, 15):
            for ta in (room, room + RISE_MIN):
                for life in ("eol", "new-max"):
                    c, r = cell(H, ta, life)
                    pe = p_cell(LED_STORE_W, ACT, 1.232)
                    v_end = discharge(c, r, fmin - RELAX - settle_gap(c, r), vstop, pe, tmax=T_REQ)[1]
                    sa = charge_seq(c, r, v_end, ta, 0.10, life=life, fast=fast)
                    sc = charge_seq(c, r, V_WORK, ta, 0.10, life=life, fast=fast)
                    sh = charge_seq(c, r, IC["vdl"][0], ta, 0.10, life=life, fast=fast)
                    ma, mb, mc = T_A - sa["t5s"], 3600 - sa["t15s"], T_CUT - sc["t5s"]
                    worst_ = dict(a=min(worst_["a"], ma), b=min(worst_["b"], mb), c=min(worst_["c"], mc))
                    ok = min(ma, mb, mc) >= 60
                    allp_ &= ok
                    rows_.append((room, ta, life, v_end, sa, sc, sh, ma, mb, mc, ok))
        return rows_, allp_, worst_
    rows5, allp5, worst5 = run_grid(False)
    fast_used = not allp5
    if fast_used:
        rows5f, allp5f, worst5f = run_grid(True)
    pr("| Room °C | Cell °C | Life | session-end OCV | (a) raw / scored min | (b) raw / scored min | (c) raw / scored min | margins (a)/(b)/(c) s | IC trip → V5 (info) | pass ≥ 60 s |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    for room, ta, life, v_end, sa, sc, sh, ma, mb, mc, ok in rows5:
        pr(f"| {room} | {ta} | {life} | {v_end:.3f} | {fm(sa['t5'])} / {fm(sa['t5s'])} | {fm(sa['t15'])} / {fm(sa['t15s'])} | "
           f"{fm(sc['t5'])} / {fm(sc['t5s'])} | {ma:.0f} / {mb:.0f} / {mc:.0f} | {fm(sh['t5'])} | {'✓' if ok else '✗'} |")
    pr(f"\nWorst margins at the 60 s cadence: (a) {worst5['a']:.0f} s, (b) {worst5['b']:.0f} s, (c) {worst5['c']:.0f} s → "
       f"{'**all ≥ 60 s**' if allp5 else '**not all ≥ 60 s**'}.\n")
    if fast_used:
        pr(f"**Smallest fix (F6): adaptive cadence.** While the slowest estimate is within {V_NEAR*1e3:.0f} mV below V5, rests run every "
           f"{T_FAST:.0f} s (still {T_RESTLEN:.0f} s each; settled-run readings stay at the 60 s grid). A missed rest then costs ≤ {T_FAST:.0f} s "
           "at V5.\n")
        pr("| Room °C | Cell °C | Life | (a) raw / scored | (b) raw / scored | (c) raw / scored | margins (a)/(b)/(c) s | pass |")
        pr("|---|---|---|---|---|---|---|---|")
        for room, ta, life, v_end, sa, sc, sh, ma, mb, mc, ok in rows5f:
            pr(f"| {room} | {ta} | {life} | {fm(sa['t5'])} / {fm(sa['t5s'])} | {fm(sa['t15'])} / {fm(sa['t15s'])} | {fm(sc['t5'])} / "
               f"{fm(sc['t5s'])} | {ma:.0f} / {mb:.0f} / {mc:.0f} | {'✓' if ok else '✗'} |")
        pr(f"\nWorst margins with the adaptive cadence: (a) {worst5f['a']:.0f} s, (b) {worst5f['b']:.0f} s, (c) {worst5f['c']:.0f} s → "
           f"{'**all ≥ 60 s**' if allp5f else '**still short**'}.\n")
        worst5, allp5 = worst5f, allp5f
    FW4["split_ok"] = {0.1: allp5}
    FW4["fast"] = fast_used
    FW4["worst"] = worst5
    pr(f"**Double-empty start (F5):** BT1 READY ≤ {T_BT1_READY/60:.2f} min (worst), then (c) as above from READY. Store V5 from the "
       f"start ≤ {T_BT1_READY/60:.2f} + {(T_CUT - worst5['c'])/60:.2f} = {(T_BT1_READY + T_CUT - worst5['c'])/60:.1f} min (info). UX: in that "
       "window a wake runs line-only (dimmed, 'Saving power'); HVAC control is ready at BT1 READY.\n")
    pr(f"**Re-entry sensitivity (F5):** one BT1 READY loss during (c) pauses it and adds ≤ {T_REENTRY:.0f} s: worst (c) margin "
       f"{worst5['c'] - T_REENTRY:+.0f} s ({'still ≥ 60 s' if worst5['c'] - T_REENTRY >= 60 else 'below 60 s: a READY loss is a wake-class event and restarts (c), recorded as a rev-10 assumption'}). "
       "Rev-10 overlap assumption: BT1 and the store never charge at once (store /CE high while BT1 charges below READY), so the dark "
       "line draw is unchanged.\n")
    pr("**Option B at 5 °C:**\n")
    pr("| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min (raw) |\n|---|---|---|---|---|")
    for room, rise in ((5, 0.0), (5, RISE_MIN), (5, RISE_NOM), (0, RISE_MIN), (0, RISE_NOM)):
        ta = room + rise
        c, r = cell(H, ta, "eol")
        sb = charge_seq(c, r, V_WORK, ta, 0.10, life="eol")
        pr(f"| {room} | {rise:.0f} | {ta:.0f} | {'blocked' if sb['blocked'] else 'enabled'} | {fm(sb['t5'])} |")
    fl = min(ecb[2]["T falling"][0], ecb[2]["T rising"][0])
    pr(f"\nWindow B charges only above its worst rising edge **{ecb[2]['T rising'][1]:.2f} °C** (cell). **No-charge floor (F8):** charging "
       f"is guaranteed blocked below **{fl:.2f} °C** (the lowest edge over all tolerances, falling) and guaranteed allowed above "
       f"{ecb[2]['T rising'][1]:.2f} °C; between them it depends on the unit and the direction. In a steady 5 °C room charging needs ≥ "
       f"{ecb[2]['T rising'][1] - 5:.2f} K of powered rise (inside the ruled {RISE_MIN:.0f} K minimum, an estimate until TH2); with no rise the "
       "10 min Should is met on carried-over charge.\n")
    # ---------------- 6
    pr("## 6. Protection numbers (F1–F4)\n")
    c_new, cmax, r0 = combo(H)
    c_eol = c_new*EOL_C
    ilim = PORT["ilim"]
    esr0 = cell(H, 0, "eol")[1]
    i_src_ov = B.VBUCK_MAX*I_OS[2]/IC["vcu"][0]   # any V_BR-derived current into a cell at >= VCU min (eta = 1 bound)
    i_src_dep = B.VBUCK_MAX*I_OS[2]/2.2           # ... into a cell at >= 2.2 V
    i_coc = i_band(IC["vciov"])
    v_ocv_max = IC["vcu"][2] + R1_IC*IC["i_ope"] + i_src_ov*IC["tcu"][2]/c_eol
    pk_fault = v_ocv_max + i_src_ov*esr0
    i_bq_ocp = 1.1
    pk_surge = VF*FB_HI + i_bq_ocp*esr0
    uv = uvk_band()
    tr = bst2_trip()
    tw = ut_tw()
    pr("Architecture (round 8): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = DISCH, RILIM "
       f"{PORT['rilim']:.0f} Ω, FLT → 74HC165) → TPS63802 VIN; BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO, via R_DO "
       "2.2 kΩ; Q_K override) → FET2 (CO, via R_G 100 kΩ; Q_OV override) → EB− = GND. Cell-domain kill chain: **BST2** (TLV3012B on R3), "
       "**UVK** and **LOT** (TLV7034 quad) → diode-OR → node T → **Q_K** (level) with **U_T** SN74LVC1G123 holding node T for tw, then retry. "
       "FET2 permit: **Q_OV** held off only while **Q_EN1** (NTC_OK) is on **and** (**Q_EN2** (G_C, charge) **or Q_EN3** (G_D, discharge, round 8 F1)) is on.\n")
    pr(f"Port ILIM at {PORT['rilim']:.0f} Ω: **{ilim[0]:.2f}–{ilim[2]:.2f} A** [C/E; TI-4].\n")

    # ---- 6a
    pr("### 6a. Charge side (F1): signed bounds by state\n")
    pr(f"Sign convention: + = into the cell. **Source bound:** every charge source is V_BR-derived (U90 TPS2553 from VBUCK, I_OS ≤ "
       f"{I_OS[2]:.3f} A; BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1]), so with η = 1 the current into a cell at ≥ VCU "
       f"min is ≤ VBUCK max × I_OS max / VCU min = **{i_src_ov:.3f} A**, and into a cell at ≥ 2.2 V ≤ **{i_src_dep:.3f} A** [C]. Both are "
       f"below the charge-OC minimum {i_coc[0]:.3f} A, so the guaranteed stop for an overcharge is VCU (CO off ≤ tCU max "
       f"{IC['tcu'][2]:.0f} s), not the charge-OC trip. **Guaranteed peaks are bounded without V_PRE:** terminal ≤ OCV bound + I × ESR "
       f"(EOL 0 °C, {esr0:.3f} Ω, the largest). Typical-only figures (U_P RCB 44 mV / 3 µs, MODE = GND PFM behaviour, the V_PRE PFM "
       "offset) are **not credited**; they appear only in the surge rows tagged [E].\n")
    pr("| State | Path | I into cell, guaranteed (A) | Duration / charge | OCV bound V | Peak terminal V (guaranteed) | Stops (independent) |")
    pr("|---|---|---|---|---|---|---|")
    pr(f"| Normal (CO, DO on) | BQ25173 CC/CV | 0 … +{I_SET[2]:.3f} | to float | {VF*FB_HI:.3f} | {VF*FB_HI:.3f} (CV regulates OUT) | BQ25173 CV; IC VCU; /CE |")
    pr(f"| Charger fault (pass short / ISET open), CO on | V_PRE → cell | 0 … +{i_src_ov:.3f} | ≤ tCU max {IC['tcu'][2]:.0f} s above VCU | "
       f"{v_ocv_max:.3f} | {pk_fault:.3f} | IC VCU (FET2 off); Q_OV permit; /CE |")
    pr(f"| Depleted (IC in OD, DO off; charge OC not monitored [S]) | FET1 body diode | 0 … +{I_SET[2]:.3f} normal / +{i_src_dep:.3f} fault | "
       f"until VDL release; ≤ {VF_BODY*I_SET[2]*1e3:.0f} mW / ≤ {VF_BODY*i_src_dep:.2f} W in FET1 [E; TI-2] | VDL max {IC['vdl'][2]:.3f}, "
       f"then as above | {IC['vdl'][2] + i_src_dep*esr0:.3f} | Q_OV permit (CHG_P low: cell < 2.2 V or OD without rise); NTC |")
    pr(f"| Reverse feed, U_P OFF | V_BR → TPS63802 → U_P | 0 | U_P OFF blocks both directions [S SLVSFJ2B] | unchanged | unchanged | U_P OFF state |")
    pr(f"| Reverse feed, U_P ON (session; counted as a source) | V_BR → TPS63802 → U_P → PACK+ | 0 … +{i_src_ov:.3f} (V_BR-derived, same bound) | "
       f"≤ tCU max above VCU | {v_ocv_max:.3f} | {pk_fault:.3f} | IC VCU (FET2 off); firmware ends the session; not credited: RCB, PFM |")
    pr(f"| Power loss | V_BR caps | ≤ +{C_VBR_ADD*1.2*1e6:.0f} µC total | → {C_VBR_ADD*1.2/c_eol*1e6:.2f} µV | unchanged | — | none needed |")
    pr("| Cold/hot (any state) | FET2 held off by Q_OV | 0 (charge); discharge via FET2 body diode | — | — | — | NTC window B, hardwired |")
    pr(f"| Surge [E]: charger input step | BQ25173 OUT | ≤ +{i_bq_ocp:.1f} A for ≤ 100 µs, then latched off (IOUT_OCP 0.9–1.1 A, 100 µs deglitch [S SLUSDY6]) | "
       f"≤ {i_bq_ocp*100:.0f} µC | unchanged | {pk_surge:.3f} | BQ25173 OCP |")
    pr("| Surge [E]: V_PRE capacitor dump at EN | TPS61023 COUT → BQ25173 | ≈ 13 µC [E] | ≪ 1 mV | unchanged | ≤ V_PRE | BQ25173 CV |")
    pr("| Surge [U]: TPS61023 FB open (OVP) | V_PRE high; BQ25173 still regulates OUT | BQ25173 CC | — | float | ≤ BQ25173 VREG | BQ25173 CV; on a double fault the source-bound row applies |")
    pr(f"\nAll guaranteed peaks ≤ {max(pk_fault, pk_surge):.3f} V < 4.35 V surge [S ELX1491]; OCV ≤ {v_ocv_max:.3f} V < 3.8 V rated "
       f"({'OK' if v_ocv_max < 3.8 else 'FAIL'}).\n")
    pr("**Charge permit (F1): series enables, not a wired-AND.** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever its gate node "
       "BLOCK is high; BLOCK has a 1 MΩ pull-up to V_BR. BLOCK is pulled low only through **Q_EN1 in series with (Q_EN2 ∥ Q_EN3)** "
       "(DMN2041L-7 each): Q_EN1 gate = NTC_OK (TLV7042 open-drain, 100 kΩ to 3V3: high = in window), Q_EN2 gate = G_C (the store charge "
       "grant, §6e, 10 kΩ pull-down), **Q_EN3 gate = G_D** (the discharge grant; round 8, F1: in 7b FET2 stayed off during a permitted "
       "discharge, so the session ran through the FET2 body diode; now FET2 follows CO in a session and the Must uses the FET-on path). "
       "Reverse feed during a session is still stopped by the IC VCU (CO off), OCV ≤ the bound above; the store charger is off in a "
       "session (break-before-make, §6e). A permit needs NTC_OK and a grant actively high; high-Z, reset, a missing pull-up or a lost 3V3 all read as "
       "blocked. Firmware reads NTC_OK back on a 74HC165 bit and checks it against its own NTC reading.\n")
    pr("| Condition | NTC_OK | CHG_P | BLOCK | FET2 (charge) | Note |\n|---|---|---|---|---|---|")
    pr("| Normal charge, in window, charge granted | high | G_C high | low | follows IC CO | — |")
    pr("| **Discharge granted, in window (round 8, F1)** | high | G_D high (Q_EN3) | low | **on (follows IC CO)** | Must path: FET pair on, no body-diode drop |")
    pr("| Discharge granted, out of window (cold) | low | G_D high | high | off: discharge through the FET2 body diode | L-C exception (§3 cold table); hardwired cold-charge inhibit kept |")
    pr("| Out of window | low | any | high (V_BR) | off | hardwired |")
    pr("| Firmware off / reset / GPIO high-Z | any | low (pull-down) | high | off | — |")
    pr("| 3V3 lost, V_BR up | low (no pull-up) | low | high | off | — |")
    pr("| V_BR lost | — | — | no pull-up | follows IC CO | no charge source exists (all V_BR-derived) |")
    pr("| Q_EN1 or Q_EN2 shorted | — | — | needs the other | single enable left; /CE and IC VCU remain | readback catches Q_EN1 vs NTC |")
    pr("| Q_EN3 shorted | — | — | low whenever NTC_OK | FET2 allowed in window at any time; /CE (charge off unless granted) and IC VCU remain | latent; production test |")
    pr("| Q_EN3 open | — | — | high in sessions | session through the body diode (round-7 behaviour); ends early at the firmware cut-off | firmware sees runtime short; safe |")
    pr("| Q_OV open | — | — | — | follows IC CO | IC VCU/VCIOV + /CE remain (TPS61023 EN not credited); FW detects charge with CHG_P low |")
    pr("| Q_OV shorted | — | — | — | always off | charge lost (safe); FW sees no rise → service |")
    pr("")

    # ---- 6b
    pr("### 6b. Discharge side and sensing (F2)\n")
    pe80 = p_cell(LED_STORE_W, ACT, 1.232, 0.80)
    vt = V_WORK
    i_base = pe80/(vt - 0.3)
    i_burst = p_step(0.80)/(vt - 0.3)
    i_nmax = i_base + i_burst
    ioc = i_band(IC["vdiov1"])
    pr(f"- Normal maximum store current: {i_base:.3f} + burst {i_burst:.3f} = **{i_nmax:.3f} A** (η 0.80, {V_WORK:.2f} V − 0.3 V). Port ILIM "
       f"min {ilim[0]:.3f} A ({ilim[0]/i_nmax - 1:+.0%}); discharge-OC min {ioc[0]:.3f} A ({ioc[0]/i_nmax - 1:+.0%}).")
    pr(f"- **ADC ranges (corrected):** CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V wrt GND, offset dividers with the offset taken "
       f"ratiometrically from the ADS7953 REF; {LSB*1e3:.2f} mV per LSB referred. Error: relative {ADC_REL:.2%} (REF3125 0.2 % [U] + "
       f"drift 0.1 % [U] + divider 0.1 % [E] + gain 0.05 % [S]); absolute {ADC_ABS*1e3:.1f} mV (CELL+ offset + INL 5 LSB [S] + 0.2 mV; "
       "CELL− auto-zeroed at each dark rest, drift since the zero 1.0 mV [E] + gain on ≤ 84 mV). Cell V = CELL+_S − CELL−_S.")
    pr(f"- **Thresholds:** V_END set {V_END_SET:.3f} V (ceil to mV; true ≥ {stop_lo(V_END_SET) - DRIFT_END:.4f} V); V_DECL_FULL "
       f"{V_DECL_FULL:.3f} V; V_RES {vres:.2f} V (stop band {stop_lo(vres):.3f}–{stop_hi(vres):.3f} V).")
    pr("- **The dip vs the drift:** the 210 ms response bounds only the OCV drift (≤ 1 mV). The TX-burst dip is covered by evaluating "
       f"V_END on the predicted burst minimum (steady reading − {I_BURST_MAX:.2f} A × (ESR(EOL, NTC T) + path max)) and by the 1 kHz "
       "min-hold; the cell never sees a burst-min below 2.500 V in normal service.")
    pr("- **CELL−_S is a fail-safe input, not a classifier.** Normal band: −(I_max × (R3 + FETs) + abs) … +abs. **Any** reading outside "
       "it → fail-safe at once: U_P OFF, /CE high, CHG_P low. Diagnosis afterwards uses rest readings only (U_P OFF, chargers off): "
       "CELL−_S back to 0 within tw max → a kill-chain or OC event; held at ≈ −V_cell → UV / IC power-down; positive → overcharge. "
       "The ambiguous OC vs UV indications are therefore never acted on differently in the first 210 ms.")
    pr(f"- **Observability:** CELL−_S is scanned at ≥ 100 Hz in every state. A BST2/UVK trip holds FET1 off for tw ≥ {tw[0]*1e3:.0f} ms, "
       f"i.e. ≥ {int(tw[0]/0.01)} consecutive samples: every hardware trip is seen (the 23 µs pulse no longer needs to be).")
    pr("- **Latch policy:** a trip with U_P OFF (pack-region signature: current with no legitimate load path) → NVS latch at once. A trip "
       "with U_P ON (downstream) → one retry after a confirming rest reading and V5, then NVS latch. The latch is read at boot before any "
       "enable; if the NVS write fails, a RAM latch blocks every enable for that boot. **Honest limit:** the NVS latch stops firmware "
       "re-enables only. The hardware keeps retrying every tw (U_T) whatever firmware does; that hiccup is bounded in §6c, not by the latch.")
    r_up = R_FUSE[2] + R3[2] + r_fet(uv[0] - VGS_DROP) + 0.020    # fuse + R3 + FET pair + copper both ways [C/E]
    pr(f"- **U_P minimum VIN (round 8, F5).** U_P (TPS22950) has no UVLO and VIN min 1.8 V [S]. Floor = UVK fall min {uv[0]:.3f} V − I × "
       f"(fuse max + R3 max + FET pair + 0.020 Ω copper out and back = {r_up*1e3:.0f} mΩ) [C]:\n")
    pr("| Current | Basis | VIN floor | vs 1.8 V | Duration |\n|---|---|---|---|---|")
    for lab, i_, dur in ((f"ILIM max {ilim[2]:.2f} A", ilim[2], f"≤ tDIOV1 max {IC['tdiov1'][2]*1e3:.0f} ms: ILIM max > VDIOV1 max current, the IC opens"),
                         (f"VDIOV1 max current {ioc[1]:.2f} A", ioc[1], "sustained (highest current the IC lets persist)"),
                         (f"normal max {i_nmax:.2f} A", i_nmax, "sustained")):
        fl = uv[0] - i_*r_up
        pr(f"| {lab} | [S/C] | {fl:.3f} V | {'✓' if fl >= PORT['vin_min'] else '✗ (not credited)'} | {dur} |")
    pr("\nBelow 1.8 V U_P's behaviour is not credited; BST2, the IC OC and UVK act on current or terminal independently of U_P. "
       f"**Transient floor:** the lowest legitimate burst-min is V_WORK {V_WORK:.3f} V (firmware ends the session there) vs the UVK release "
       f"max {uv[3]:.3f} V: {(V_WORK - uv[3])*1e3:.0f} mV; E-8 (bench) confirms U_P stays on and recovers for terminal dips to UVK fall min "
       "for ≤ the UVK response. **PACK+ observation:** PACK+ → 1 MΩ / 1 MΩ divider → spare ADS7953 channel [U: channel, #10]; "
       "firmware compares PACK+ with CELL+_S − I·R_path to see a fuse/FET drop (diagnostic, not credited).\n")
    pr("**Excursion table (firmware failed), terminal before UVK acts and the UVK response:**\n")
    pr("| Load | Cell | ESR Ω | OCV V | Terminal (no UVK) V | UVK trips? | Response µs | Terminal after | VDD ≥ 1.5 V |\n|---|---|---|---|---|---|---|---|---|")
    for lab, i_ in (("normal max", i_nmax), (f"OC max {ioc[1]:.2f} A", ioc[1]), (f"ILIM max {ilim[2]:.2f} A", ilim[2])):
        for ta in (25, 5, 0):
            _, r = cell(H, ta, "eol")
            for v0 in (V_WORK, IC["vdl"][2]):
                vterm = v0 - i_*r
                trip = vterm < uv[0]
                t_ = uvk_resp(v0, vterm, uv[0]) if trip else INF
                pr(f"| {lab} | EOL {ta} °C | {r:.3f} | {v0:.3f} | {vterm:.3f} | {'yes' if trip else 'no (≥ fall min)'} | "
                   f"{'—' if t_ == INF else format(t_*1e6, '.0f')} | {'OCV (FET1 off ' + format(tw[0]*1e3, '.0f') + ' ms)' if trip else format(vterm, '.3f')} | "
                   f"{'yes (C1 holds, τ 0.7 ms)' if trip else ('yes' if vterm >= IC['vdd_min'] else 'no')} |")
    pr(f"\nResidual (E-8, conservative): during the UVK response (≤ the times above) the terminal may sit below 2.2 V; with FET1 off "
       "it returns to the OCV. The cell is never held below the UVK band.\n")

    # ---- 6c
    pr("### 6c. Fault coverage, clearing and containment (F3, F4)\n")
    b = BST2
    pr("**Kill chain (round 8, F4: level + hold).** Every comparator output (BST2, UVK, LOT-S, LOT-I via U_G) → its own RB751S40 → **node T** "
       "(100 kΩ to VSS) → **Q_K gate directly**. Node T also drives U_T's B input; U_T Q → D_Q (RB751S40) → node T, so after the "
       "comparator releases node T stays high for tw (hold-off) and then FET1 retries. Timing: diode ≤ 50 ns + Q_K gate "
       f"(Ciss {b['qk_ciss']*1e9:.1f} nF × 1.8 V at the TLV7034/TLV3012B IOH bound {CMP7['ioh']*1e3:.0f} mA [E] → "
       f"{b['qk_ciss']*1.8/CMP7['ioh']*1e9:.0f} ns) + FET1 gate (≤ 1 µs [E]) = **{chain_t()*1e6:.2f} µs**, no U_T delay in the path. "
       f"Comparator tPD: TLV3012B 4 µs [S] at ≥ 100 mV overdrive else 20 µs [E; TI-5]; TLV7034 typical-only, 20 µs bound [E]. Q_K gate high "
       "≥ V_B − 0.1 V (VOH) − 0.37 V (RB751 at 2 mA) ≥ 1.79 V at V_B 2.26 V vs VGS(th) max 1.2 V ✓. U_T pulse tw = K·R·C = "
       f"**{tw[0]*1e3:.0f}–{tw[1]*1e3:.0f} ms** [S/E].\n")
    pr("**Masking (F4):** a comparator output stuck high holds node T and Q_K on: FET1 stays off (safe, visible). A stuck-low output is "
       "blocked by its diode and cannot hold node T low against another source. U_T dead (Q stuck low) → the level path still kills, "
       "with no hold-off (hiccup at comparator speed; the IC and fuse remain). Common causes: the BST2 TLV3012B also provides UVK's REF "
       "(BST2 failure loses UVK; LOT and the IC remain); the TLV7034 carries UVK and both LOT channels (package failure loses them; BST2 "
       "and the IC remain).\n")
    i_do = v_ocv_max/(IC["r_out"][0] + b["r_do"])
    pr(f"**DO contention:** while Q_K holds FET1's gate low, DO sources ≤ {v_ocv_max:.3f} V / (RDOH min {IC['r_out'][0]/1e3:.1f} k + "
       f"R_DO {b['r_do']/1e3:.1f} k) = **{i_do*1e3:.2f} mA**; Q_K V_DS ≤ {i_do*b['qk_rds']*1e6:.0f} µV (RDS(on) {b['qk_rds']} Ω at VGS 1.8 V "
       f"[U]) ≪ FET1 VGS(th) min {FET_VTH[0]} V: FET1 is fully off, not partially enhanced.\n")
    vb0 = IC["vdl"][0] - UT["icc_act"][1]*b["r_bs"]
    pr(f"**Supply V_B** (cell+ Kelvin → R_BS {b['r_bs']/1e3:.1f} k → C_B {b['c_b']*1e6:.0f} µF, τ {b['r_bs']*b['c_b']*1e3:.0f} ms, no diode): "
       f"during tw (FET1 off, terminal = OCV ≥ VDL min) V_B ≥ {IC['vdl'][0]:.3f} − {UT['icc_act'][1]*1e6:.0f} µA × {b['r_bs']/1e3:.0f} k = "
       f"**{vb0:.2f} V** ≥ 1.8 V (TLV3012B) and ≥ 1.65 V (LVC1G123) ✓. During a fault pulse (terminal collapsed for ≤ 200 µs) C_B loses "
       f"≤ {vb0*(1 - math.exp(-200e-6/(b['r_bs']*b['c_b'])))*1e3:.0f} mV ✓.\n")
    # coverage sweep
    pr("**Coverage sweep (F3).** Pack-region fault of resistance R_f from PACK+ (or the converter input) to GND, every cell state, V0 at "
       "float max / V_END / VDL max. Detection uses the **least favourable** values (R3, FETs, fuse at max; trips at their max): "
       "I = V0/(ESR + R_ext,max + R_f), terminal = V0 − I·ESR. Covered if: **B** I·R3 min ≥ BST2 trip max; **U** terminal < UVK fall "
       f"min {uv[0]:.3f} V; **S** terminal ≥ UVK fall min (IC VDD ok) and I·R3 min ≥ VSHORT max (≤ 560 µs); **O** … ≥ VDIOV1 max "
       "(≤ 128 ms). Else **R** = residual.\n")
    rfs = (0.0, 0.03, 0.1, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0)
    states = (("new, ESR min [E]", 25, "nom", ESR_MIN_F), ("new, ESR max", 25, "nom", 1.0), ("EOL 25 °C", 25, "eol", 1.0),
              ("EOL 15 °C", 15, "eol", 1.0), ("EOL 5 °C", 5, "eol", 1.0), ("EOL 0 °C", 0, "eol", 1.0))
    v0s = (VF*FB_HI, V_WORK, IC["vdl"][2])
    r_ext_min = R3[0] + R_FET_MIN + R_FUSE[0] + R_TRACE_MIN
    ln_ = lot_net()
    tw_lot = ut_tw()
    pr("Key (round 7b): **L** = LOT catches it in both modes (idle threshold and session threshold), time = the slower; **Li** = LOT "
       "idle threshold only (U_P OFF; during a granted session this point is a session residual until DISCH_P falls, §6c-L). "
       "LOT times are fault onset → FET1 off (τ_D max, amplifier, tPD, chain).\n")
    pr("| Cell | V0 | " + " | ".join(f"R_f {x:g} Ω" for x in rfs) + " |")
    pr("|---|---|" + "---|"*len(rfs))
    resid, covered, resid_s, lot_pts = [], [], [], []
    for lab, ta, life, esrf in states:
        _, r = cell(H, ta, life)
        r = r*esrf
        for v0 in v0s:
            cells_ = []
            r_ext_max = R3[2] + r_fet(v0 - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS
            for rf in rfs:
                i_ = v0/(r + r_ext_max + rf)
                term = v0 - i_*r
                vin = i_*R3[0]
                i_s = v0/(r + r_ext_min + rf)       # stress current (least resistance)
                if vin >= tr[2]:
                    k, t_ = "B", bst2_resp(vin)
                elif term < uv[0]:
                    k, t_ = "U", uvk_resp(v0, term, uv[0])
                elif vin >= IC["vshort"][2]:
                    k, t_ = "S", IC["tshort"][2]
                elif vin >= IC["vdiov1"][2]:
                    k, t_ = "O", IC["tdiov1"][2]
                else:
                    ti = lot_resp(i_, lot_itrip(ln_["kr_i"], term, True))
                    ts = lot_resp(i_, lot_itrip(ln_["kr_s"], term, True))
                    if ti < INF and ts < INF:
                        k, t_ = "L", max(ti, ts)
                    elif ti < INF:
                        k, t_ = "Li", ti
                        resid_s.append((lab, v0, rf, i_, v0*i_, i_**2*rf))
                    else:
                        k, t_ = "R", INF
                    if k != "R":
                        lot_pts.append((lab, v0, rf, i_, v0*i_, i_**2*rf, t_, i_s, term))
                if k == "R":
                    resid.append((lab, v0, rf, i_, v0*i_, i_**2*rf))
                else:
                    covered.append((lab, v0, rf, k, t_, i_s))
                cells_.append(k if t_ == INF else f"{k} {t_*1e6:.0f} µs" if t_ < 1e-3 else f"{k} {t_*1e3:.0f} ms")
            pr(f"| {lab} | {v0:.3f} | " + " | ".join(cells_) + " |")
    FW4["lot_resid"] = (resid, resid_s, lot_pts)
    if resid:
        ri = max(x[3] for x in resid)
        rpf = max(x[5] for x in resid)
        pr(f"\n**Residual on the 0–5 Ω grid, all modes:** {len(resid)} points, I ≤ {ri:.2f} A, ≤ {rpf:.2f} W at the fault site.\n")
    else:
        pr(f"\n**No residual on the 0–5 Ω grid in the idle mode{'' if resid_s else ' or in a session'}** ({len(lot_pts)} former residual points now LOT-covered). "
           f"The round-7 residual (1.5–5 Ω, ≤ 1.31 A, ≤ 3.43 W) is closed by LOT; the remaining bands are in §6c-L.\n")
    if resid_s:
        pr(f"Session-only residual on the grid: {len(resid_s)} points (R_f {min(x[2] for x in resid_s):g}–{max(x[2] for x in resid_s):g} Ω), "
           f"I ≤ {max(x[3] for x in resid_s):.2f} A, ≤ {max(x[5] for x in resid_s):.2f} W at the fault site, bounded as in §6c-L.\n")
    # nuisance
    i_leg = ilim[2]*R3[2]
    pr("**Nuisance immunity:**\n")
    pr("| Check | Legitimate worst | Trip min | Margin |\n|---|---|---|---|")
    pr(f"| BST2 vs U_P limit (ILIM max × R3 max) | {i_leg*1e3:.1f} mV | {tr[0]*1e3:.1f} mV | {(tr[0] - i_leg)*1e3:.1f} mV |")
    c_in = 44e-6*1.2
    i_inr = c_in*VF*FB_HI/PORT["ton"]
    pr(f"| BST2 vs U_P turn-on inrush (C_IN {c_in*1e6:.0f} µF / tON {PORT['ton']*1e3:.2f} ms, + normal max) | "
       f"{(i_inr + i_nmax)*R3[2]*1e3:.1f} mV | {tr[0]*1e3:.1f} mV | {(tr[0] - (i_inr + i_nmax)*R3[2])*1e3:.1f} mV |")
    pr(f"| BST2 vs a U_P limit overshoot faster than tLIM 5 µs | [U] TI-4 | input RC 1 µs + tPD 20 µs ≥ 21 µs | proof obligation B-S2 / EL-2 |")
    pr(f"| BST2 in charge (VINI negative) | < 0 | — | never trips |")
    pr(f"| UVK vs the lowest legitimate terminal (V_END burst-min true) | {V_WORK:.3f} V | release ≤ {uv[3]:.3f} V | {(V_WORK - uv[3])*1e3:.0f} mV |")
    pr("")
    pr("**Proof obligations (F3):** EL-2 SPICE of BST2/UVK → U_T → Q_K → FET1 with the TI TLV3012 and LVC1G123 models, at 1.8 V and 3.4 V, "
       "low overdrive; TI-5 tPD at 20–100 mV overdrive; TI-2 CSD83325L ISM pulse width vs the response; B-S1 bench: bolted and "
       "soft pack-region shorts at EOL-equivalent ESR (added series R), cold; B-S2 bench: U_P turn-on into max C, TX bursts, no trip; "
       "X-ESR incoming ESR ≥ 0.5 × DC max. **Fallback** if TI-5 or EL-2 fails: a faster comparator with integrated reference "
       "(TLV4041-class [U]) in the same footprint position.\n")
    # retry stress
    i_pk = v_ocv_max/(r0*ESR_MIN_F + r_ext_min)
    i_g = IC["vcu"][2]/R3[0]
    t_pk = bst2_resp(i_pk*R3[0])
    st = [(x[5], x[4]) for x in covered if x[3] in "BU"]
    t_resp_max = max(t for _, t in st)
    i2t_pulse = max(i**2*t for i, t in st)
    duty = t_resp_max/tw[0]
    i_rms = math.sqrt(max(i**2*t for i, t in st)/tw[0])
    i_avg = max(i*t for i, t in st)/tw[0]
    drain = i_avg + i_do + UT["icc_act"][1] + BST2_LEAK
    pr("**Repetitive retry stress (F4)** — persistent pack-region short, hardware retries every tw min:\n")
    pr("| Item | Value | Limit | Basis |\n|---|---|---|---|")
    pr(f"| Peak current (ESR min 0.5 × DC max [E], R_ext min, OCV bound) | {i_pk:.1f} A | FET ISM {FET_ISM:.0f} A [S] (pulse width TI-2) | [C/E; X-ESR] |")
    pr(f"| Guaranteed interrupt bound, no ESR assumption (VCU max / R3 min) | {i_g:.0f} A | fuse breaking {FUSE['ir']:.0f} A UL [S] | [C/S] |")
    pr(f"| Response at the peak (overdrive ≫ 100 mV) | {t_pk*1e6:.1f} µs | — | [S/C] |")
    pr(f"| Longest covered response (B or U rows) | {t_resp_max*1e6:.0f} µs | tw min {tw[0]*1e3:.0f} ms | [C/E] |")
    pr(f"| Duty | ≤ {duty:.1e} | — | [C] |")
    pr(f"| Fuse I²t per pulse (worst row) | {i2t_pulse:.4f} A²s | 22 % × {FUSE['i2t_melt']} = {0.22*FUSE['i2t_melt']:.2f} A²s (repetitive pulse derating [E]) | [C] |")
    pr(f"| Fuse RMS | {i_rms:.3f} A | In {FUSE['i_n']} A | [C] |")
    pr(f"| FET pair average dissipation | ≤ {i_rms**2*r_fet(2.5)*1e3:.2f} mW | — | [C] |")
    pr(f"| Cell drain in hiccup: pulses + DO contention + U_T active + standing | {i_avg*1e3:.2f} + {i_do*1e3:.2f} + {UT['icc_act'][1]*1e3:.2f} + "
       f"{BST2_LEAK*1e3:.3f} = **{drain*1e3:.2f} mA** | — | [C/S] |")
    pr(f"| End state | OCV falls to VDL in ≈ {c_new*(VF*FB_HI - IC['vdl'][0])/drain/3600:.0f} h (C new min, from float) → IC power-down "
       "(DO off), BST2 sees no current; UVK edges cannot recur without a load path | — | [C] |")
    pr(f"| Charger feed into a PACK+ short (firmware alive) | ≤ {I_SET[2]*1e3:.0f} mA (BQ25173 CC; OCP 0.9–1.1 A not reached) until firmware "
       f"sets /CE high on the CELL+_S/PACK+ signature (≤ 210 ms) | — | [S/C] |")
    pr(f"| Charger feed, firmware defect keeps CHG_CMD toggling (§6e P5; a hung MCU stops HB → /CE high ≤ 273 ms) | ≤ {I_SET[2]*1e3:.0f} mA continuous, ≤ {V_PRE_HI*I_SET[2]:.2f} W at the fault site, line "
       "draw = the normal charger branch (V3) | **residual → rev 10 (V19)** | [C] |")
    pr(f"| Charger feed, BQ25173 pass shorted | ≤ I_OS max {I_OS[2]:.3f} A at V_BR (≤ {B.VBUCK_MAX*I_OS[2]:.2f} W) until U90 OS / firmware | rev-9 bound | [S] |")
    pr("")
    # ---- 6c-L LOT (round 8)
    ln_ = lot_net()
    tdl, tdh = lot_tau()
    tvl, tvh = ln_["tau_v"]
    nm = lot_normal()
    ft_m, ft_pt = ln_["ft"]
    st_d = lot_start(ln_)
    st_m = min(st_d["idle"], st_d["sess"])
    sel = lot_sel()
    lk_lot, lk_lot_t = lot_leak(), lot_leak(True)
    pr("### 6c-L. LOT: low-trip channel on R3 (round 8: rebuilt for F3, on the shared TLV7034)\n")
    i_cur = max(x[1] for x in nm)*LOT["margin_ft"]
    _, r0e = cell(H, 0, "eol")
    i5 = IC["vdl"][2]/(r0e + R3[2] + r_fet(IC["vdl"][2] - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS + 5.0)
    pr(f"**Why not a plain current threshold.** The worst legitimate filtered session current is {max(x[1] for x in nm):.3f} A (η 0.80, "
       f"the {LED_STORE_CD} cd/m² store cap, ACT + BT1 top-off, TX bursts through τ_D); with the 15 % margin a current-only threshold sits at "
       f"≥ {i_cur:.3f} A. A 5 Ω fault at VDL max, EOL 0 °C draws only {i5:.3f} A. The session load is constant-power and the fault is "
       "resistive, so LOT compares **current against the cell voltage** (R_th = V/I at every state of charge).\n")
    pr("**Round 8 changes (F3).** (1) The 7b idle leg (Q_G switching R_KI across R_KB) is gone: Q_G's leakage × 1.6 MΩ and its "
       "R_DS(on) entered k untoleranced. Now one fixed 0.1 % string with two taps feeds two comparator channels; nothing switches "
       "inside the divider. (2) Both channels and UVK share one TLV7034 quad (one package replaces three TLV3012B for UVK and U_L). "
       "(3) The idle channel is gated after the comparator by an AND (AUP1G08) whose second input is IDLE_SEL, an RC node that "
       "a grant discharges at once and that re-arms only after the session current has decayed. (4) Every threshold uses the full "
       "tolerance stack: 0.1 % + 25 ppm/K × 25 K per resistor, TLV7034 VIO 8 mV and full hysteresis, IB, LPV821 VOS × G, gain "
       "tolerance; the detection side adds a 5 % overdrive.\n")
    pr("**Circuit (cell domain, VSS = cell−, supply V_B):**\n")
    pr("| Ref | Part | Function | Key values |\n|---|---|---|---|")
    pr(f"| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R 0603 | delay on VINI | τ_D {tdl*1e3:.0f}–{tdh*1e3:.0f} ms [C/E] |")
    pr(f"| U_A | TI LPV821DBVR (SNOSD36A) | zero-drift gain, G = 1 + 1.00 MΩ/10.0 kΩ (0.1 %) = {LOT['g']:.0f} (±{LOT['gtol']:.2%}) | "
       "VOS ≤ 10 µV, IQ ≤ 0.79 µA (25 °C) [S], VS 1.7–3.6 V (abs 4.0 V) [S] |")
    pr(f"| R_T / R_M / R_B, C_K | {ln_['r_t']/1e6:.3f} MΩ / {ln_['r_m']/1e6:.3f} MΩ / {ln_['r_b']/1e3:.0f} kΩ, 0.1 % 25 ppm/K; 100 nF C0G at the session tap | "
       f"session tap (R_M + R_B) and idle tap (R_B) of cell+ Kelvin | k_s {ln_['kr_s'][0]:.4f}–{ln_['kr_s'][2]:.4f}; "
       f"k_i {ln_['kr_i'][0]:.5f}–{ln_['kr_i'][2]:.5f}; τ_V {tvl*1e3:.0f}–{tvh*1e3:.0f} ms |")
    pr("| U_C ch B / ch C | TI TLV7034 (SLVSE13J) channels B, C (A = UVK, D spare, inputs tied) | comparators, IN+ = U_A out, IN− = taps | "
       f"VIO ≤ {CMP7['vos']*1e3:.0f} mV, hys {CMP7['hys'][0]*1e3:.0f}–{CMP7['hys'][1]*1e3:.0f} mV (bound [E]), ICC ≤ {CMP7['icc']*1e6:.2f} µA/ch, "
       "push-pull out [S] |")
    pr(f"| U_G | SN74AUP1G08 (VCC = V_B) | idle out AND IDLE_SEL | VIH 1.6/2.0 V, VIL 0.7/0.9 V, ICC ≤ 0.9 µA [S] |")
    pr(f"| Q_INV, R_S, R_G2, C_G | DMN2041L-7 (gate = DISCH_P) / 22 Ω / 220 kΩ / 22 µF X7R 0805 | IDLE_SEL: low ≤ {sel['t_dis']*1e3:.2f} ms "
       f"after a grant; re-arms {sel['t_min']:.2f}–{sel['t_max']:.1f} s after DISCH_P falls | static high margin ≥ {sel['vmarg']*1e3:.0f} mV over VIH "
       "at the lowest V_B [C/E] |")
    pr("| D_OR3, D_OR4 | RB751S40 | session out and U_G out into node T (diode-OR with BST2, UVK) | — |")
    pr(f"| U_T | SN74LVC1G123, R 499 kΩ 1 %, C 10 µF X7R 0805 16 V | hold-off for every kill-chain trip (unchanged from 7b) | tw {tw[0]:.2f}–{tw[1]:.2f} s [C/E; B-S3] |")
    pr("")
    pr("Fail-safe direction: DISCH_P low, missing, or V_SYS off → Q_INV off → IDLE_SEL high → **idle channel armed (most sensitive)**. "
       "Q_INV open → idle armed in sessions too → LOT trips on the first session (store lost, safe, visible). Q_INV short or "
       "IDLE_SEL stuck low → session channel only (latent; B-L1 idle case at production). U_A or the TLV7034 dead → LOT (and UVK, "
       "same package) lost; BST2 and the IC remain (latent; B-L1). LPV821 is inside 1.7–3.6 V from UVK to the float max "
       f"{VF*FB_HI:.3f} V; above 3.6 V only in the overcharge-fault rows (≤ {v_ocv_max:.3f} V < 4.0 V abs max), where LOT is not credited. "
       "Charge current makes VINI negative: U_A sits at its low rail, LOT is discharge-only by construction.\n")
    pr("**Stuck output cannot mask BST2/UVK (F4).** Node T has a 100 kΩ pull-down and drives the Q_K gate directly; every source "
       "(BST2, UVK, LOT-S, LOT-I) enters through its own diode, and U_T's Q feeds back through D_Q. A LOT output stuck **high** "
       "holds node T high → Q_K on → FET1 held off continuously (store lost; safe; firmware sees DO-off with the IC normal). A "
       "stuck **low** output is isolated by its diode and cannot pull node T down. Neither case masks BST2 or UVK. (In 7b node T "
       "only clocked U_T on edges, so a stuck-high LOT blinded later edges.)\n")
    pr("**Thresholds (fault current that trips the LOT channel, A; earliest = false-trip side, latest = detection side) [C]:**\n")
    pr("| Terminal V | Session earliest | Session latest | Session R_th Ω (latest) | Idle earliest | Idle latest | Idle R_th Ω (latest) | Worst normal filtered I at this V |")
    pr("|---|---|---|---|---|---|---|---|")
    for vv in (uv[0], V_WORK, 2.8, 3.1, VF*FB_HI):
        a_, b_ = lot_itrip(ln_["kr_s"], vv, False), lot_itrip(ln_["kr_s"], vv, True)
        c_, d_ = lot_itrip(ln_["kr_i"], vv, False), lot_itrip(ln_["kr_i"], vv, True)
        nv = [x[1] for x in nm if abs(x[0] - vv) < 0.02]
        pr(f"| {vv:.3f} | {a_:.3f} | {b_:.3f} | {vv/b_:.2f} | {c_*1e3:.1f} mA | {d_*1e3:.1f} mA | {vv/d_:.0f} | "
           f"{(format(max(nv), '.3f') + ' A') if nv else '— (below the normal domain)'} |")
    pr("")
    pr("**False-trip analysis:**\n")
    pr("| Case | Legitimate worst | Earliest trip | Margin | Basis |\n|---|---|---|---|---|")
    pr(f"| Session, steady + TX bursts (FW-TX1 10 ms / 200 ms through τ_D min {tdl*1e3:.0f} ms, {burst_f(tdl):.1%} of the step); IN− dip "
       f"through τ_V min ({burst_f(tvl):.1%}); 0/5/15/25 °C, new and EOL; η 0.80; burst-min ≥ {V_WORK:.2f} V | worst at {ft_pt[0]:.3f} V, "
       f"{ft_pt[3]} °C: {ft_pt[1]:.3f} A | {ft_pt[1]*ft_m:.3f} A | ×{ft_m:.3f} (≥ ×{LOT['margin_ft']}) | [C] |")
    pr(f"| Session start, idle channel (armed until IDLE_SEL < VIL: ≤ {st_d['t_dis']*1e3:.2f} ms after the grant); filtered current then "
       f"≤ {st_d['i_t']*1e3:.1f} mA incl. U_P/TPS63802 C_IN charge {44e-6*1.2*VF*FB_HI*1e6:.0f} µC over τ_D min; at {st_d['vt']:.3f} V | "
       f"{st_d['i_t']*1e3:.1f} mA | {lot_itrip(ln_['kr_i'], st_d['vt'], False)*1e3:.1f} mA | ×{st_d['idle']:.2f} | [C/E] |")
    pr(f"| Session start, session channel (always armed): rising load + inrush through τ_D min, max over 0–400 ms | — | — | "
       f"×{st_d['sess']:.2f} | [C] |")
    pr(f"| Session end: filtered current decays (τ_D max) below the idle earliest trip at {V_WORK:.2f} V before IDLE_SEL re-arms | "
       f"decay ≤ {st_d['dec']:.2f} s | re-arm ≥ {sel['t_min']:.2f} s | ×{st_d['end']:.1f} | [C/E] |")
    pr("| Charge → discharge switch (U_A leaves its low rail; no overshoot credit taken) | — | — | proof obligation EL-6 | [U] |")
    i_idle = LEAK_ON + PORT["isd85"]
    pr(f"| Idle (U_P OFF): board standing draw + U_P ISD at 85 °C | {i_idle*1e6:.0f} µA | {lot_itrip(ln_['kr_i'], uv[0], False)*1e3:.1f} mA | "
       f"×{lot_itrip(ln_['kr_i'], uv[0], False)/i_idle:.0f} | [S/C] |")
    pr("| Charging (any mode) | VINI ≤ 0 | — | never trips | [C] |")
    pr(f"| Below V_END (firmware failed to stop) | — | — | a trip here is a wanted second UV stop, not a false trip | design |")
    pr(f"| Firmware defects: continuous TX, backlight above the {LED_STORE_CD} cd/m² store cap | may trip | — | trip = store off, line-only (safe direction) | design |")
    pr("")
    # coverage edges
    def edge(v0, esr, kr):
        lo_, hi_ = 0.0, 2000.0
        for _ in range(60):
            m_ = 0.5*(lo_ + hi_)
            rx = R3[2] + r_fet(v0 - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS
            i_ = v0/(esr + rx + m_)
            if i_ >= lot_itrip(kr, v0 - i_*esr, True):
                lo_ = m_
            else:
                hi_ = m_
        return lo_
    pr("**Coverage edges (largest pack-region R_f that LOT still trips on, least-favourable values) and the hold-off:**\n")
    pr("| Cell | V0 | Session edge Ω | Idle edge Ω | Fault-site W just above the idle edge | Response at 5 Ω (idle) |")
    pr("|---|---|---|---|---|---|")
    e_s, e_i, p_above, p_sess = INF, INF, 0.0, 0.0
    for lab, ta, life, esrf in states:
        _, r = cell(H, ta, life)
        r = r*esrf
        for v0 in v0s:
            es_, ei_ = edge(v0, r, ln_["kr_s"]), edge(v0, r, ln_["kr_i"])
            e_s, e_i = min(e_s, es_), min(e_i, ei_)
            rx = R3[0] + R_FET_MIN + R_FUSE[0] + R_TRACE_MIN
            pa = (v0/(r + rx + ei_))**2*ei_
            p_above = max(p_above, pa)
            p_sess = max(p_sess, (v0/(r + rx + es_))**2*es_)
            i5_ = v0/(r + R3[2] + r_fet(v0 - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS + 5.0)
            t5 = lot_resp(i5_, lot_itrip(ln_["kr_i"], v0 - i5_*r, True))
            pr(f"| {lab} | {v0:.3f} | {es_:.2f} | {ei_:.0f} | {pa:.3f} | {t5*1e3:.0f} ms |")
    t_l = max(x[6] for x in lot_pts) if lot_pts else 0.0
    t_li = max((lot_resp(x[3], lot_itrip(ln_["kr_i"], x[8], True)) for x in lot_pts), default=0.0)
    p_l = max(x[5] for x in lot_pts) if lot_pts else 0.0
    duty_l = t_l/(t_l + tw[0])
    FW4["lot"] = dict(e_s=e_s, e_i=e_i, p_above=p_above, t_l=t_l, duty=duty_l, ft=ft_m, st=st_m, leak=lk_lot)
    pr(f"\n**Hold-off (bounded):** onset → FET1 off ≤ **{t_l*1e3:.0f} ms** over every former-residual grid point (the slower of the two modes; idle mode alone ≤ {t_li*1e3:.0f} ms); then "
       f"FET1 is held off for tw ≥ {tw[0]:.2f} s by U_T and retried. A persistent fault conducts ≤ {t_l*1e3:.0f} ms per ≥ {tw[0]:.2f} s: duty "
       f"≤ {duty_l:.1%}; fault-site average, worst grid point (its own response × its own power) ≤ {max(x[5]*x[6]/(x[6] + tw[0]) for x in lot_pts):.3f} W "
       f"in a session, ≤ {max(x[5]*lot_resp(x[3], lot_itrip(ln_['kr_i'], x[8], True))/(lot_resp(x[3], lot_itrip(ln_['kr_i'], x[8], True)) + tw[0]) for x in lot_pts):.4f} W idle "
       f"(peak {p_l:.2f} W at 1.5 Ω), against the round-7 {3.43:.2f} W continuous. "
       f"Firmware sees every trip (CELL−_S ≥ {int(tw[0]/0.01)} samples) and NVS-latches on the pack-region signature (U_P OFF); "
       "the hardware hiccup continues regardless, bounded as above, until the IC powers down at VDL.\n")
    sess_e = 0.5*cmax*((VF*FB_HI)**2 - V_WORK**2)
    pr("**New residual bands (stated, not hidden):**\n")
    pr("| Band | Mode | Bound | Ends | Basis |\n|---|---|---|---|---|")
    pr(f"| R_f > idle edge ≥ {e_i:.0f} Ω | any | fault-site ≤ {p_above:.3f} W (V0 max, ESR min) | cell discharge to VDL; firmware latch (CELL−_S) | [C] |")
    pr(f"| session edge ≥ {e_s:.2f} Ω < R_f ≤ idle edge | **only while DISCH_P is granted** | fault-site ≤ "
       f"{p_sess:.2f} W (at the session edge, V0 max, least resistance; falls as 1/R_f above it); "
       f"energy ≤ the session's store energy {sess_e/1e3:.1f} kJ (C max, float → V_END) | DISCH_P falls (firmware V_END / session end, or "
       f"permit fail-off ≤ 500 ms on a stale heartbeat) → idle threshold after ≤ {sel["t_max"]:.0f} s → trip ≤ {t_l*1e3:.0f} ms | [C/E] |")
    pr(f"| Fault masked by charge current (store charger feeding PACK+) | idle or session | cell supplies < the trip current; the "
       f"charger supplies ≤ {I_SET[2]*1e3:.0f} mA (the existing charger-feed row, V19) | charge permit (fresh requests, fail-off), "
       "firmware charge-progress check (not credited) | [C] |")
    pr("")
    pr("**FW-LOT (firmware, not credited):** during a session, if the measured cell current exceeds 1.3 × the expected P/V for > 1 s, "
       "end the session (DISCH_CMD stops) so the idle threshold applies; NVS-latch and report.\n")
    c_cold_l = c_new*cold(0)[0]
    lk_base = PARTS["HSH1840"]["leak"] + LEAK_ON
    d_old = c_cold_l*(2.90 - IC["vdl"][2])/(lk_base - lk_lot)/86400
    d_new = c_cold_l*(2.90 - IC["vdl"][2])/lk_base/86400
    pr(f"**Standing drain and install-by:** LOT adds ≤ **{lk_lot*1e6:.2f} µA** (typ {lk_lot_t*1e6:.2f}) on the cell in the idle mode "
       f"(U_A {LOT['iq_a']*1e6:.2f} [E: 25 °C max × 1.5], string {3.8/(ln_['r_tot']*0.99)*1e6:.2f}, AUP1G08 {LOT['aup_icc']*1e6:.1f}, IDLE_SEL leakage {sel['leak']*1e6:.2f} [S/E]; the two TLV7034 channels are in prot_leak); "
       f"in a session add R_G2 ≤ {VF*FB_HI/LOT['r_g2']*1e6:.1f} µA and the gain network ≤ {VF*FB_HI/1.01e6*1e6:.1f} µA. U_T's ICC (20 µA max) is "
       f"unchanged by the longer tw. Install-by: **{d_old:.1f} → {d_new:.1f} days** (worst start 2.90 V → VDL max; §6d carries the new value).\n")
    pr("**Proof obligations (LOT):** EL-6 SPICE (TI LPV821 + TLV3012 models) of the start/end transients and TX bursts at 2.5 V and "
       "3.41 V; B-L1 bench: resistive faults 1.5–100 Ω on PACK+ in both modes, EOL-equivalent ESR, cold, record trip time; B-L2 bench: "
       f"{LED_STORE_CD} cd/m² (store cap) session with forced TX at the FW-TX1 cap and BT1 top-off at 2.5 V, no trip over 30 min; B-S3 bench: U_T tw with the "
       "10 µF timing capacitor (K at large C_ext is not tabulated [U]).\n")
    pr("**Single-point residuals:** U_T or Q_K failed (open) loses BST2 and UVK together; the IC's DO path (VSHORT/VDIOV1/VDL) is "
       "independent and remains, with the fuse behind it. Q_K shorted → FET1 held off (store lost, safe; firmware sees DO-off with the "
       "IC normal → service). FET1 shorted → no switch acts on the cell; U_P (downstream) and the fuse (pack region, ≥ 2 In) remain. "
       "R3 open → cell disconnected (safe). R3/VINI sense trace open → BST2 and IC OC blind; UVK still acts on the terminal; fuse.\n")
    pr("**L-I (fused bypass, accepted) → #10 layout/insulation requirements:** **L-I-1** phase-2 DRC: net classes for unfused cell+ and "
       "the cell−/R3 island with custom clearance rules for C-2/C-3/C-6, checked in CI; **L-I-2** a pack-region short trigger fixture "
       "(B-S1); **L-I-3** cell tab sleeving (heat-shrink on the + lead) and Kapton under the can, inspected at assembly; **L-I-4** B-F2 "
       "fuse clearing bench test of the fused bypass at 0 °C EOL-equivalent. Pre-fuse cell+ shorts get **no fuse credit**: they are "
       "controlled only by C-1/C-2/L-I-3.\n")
    pr("**FMEA (protection elements):**\n")
    pr("| Element | Failure | Effect | Detection | Remaining protection |\n|---|---|---|---|---|")
    for row in (("BST2 (U_B)", "no trip", "bolted short not cut fast", "none (latent)", "IC VSHORT where VDD holds; UVK; fuse"),
                ("BST2", "stuck high", "U_T retriggers each edge: FET1 off, hiccup", "CELL−_S signature → service", "safe (store lost)"),
                ("UVK (U_U)", "no trip", "IC VDD may collapse in a cold soft short", "none (latent)", "BST2; IC; fuse"),
                ("U_T", "Q stuck low / open", "BST2 and UVK lost", "none (latent; B-S1 at production)", "IC; fuse"),
                ("U_T", "Q stuck high", "FET1 held off", "firmware: DO-off with the IC normal", "safe"),
                ("Q_K", "open", "as U_T stuck low", "none (latent)", "IC; fuse"),
                ("Q_K", "short", "FET1 held off", "firmware", "safe"),
                ("R_DO", "open", "FET1 gate floats to the 10 MΩ pull-down: off", "firmware", "safe"),
                ("R_DO", "short", "Q_K fights DO directly: DO current ≤ VDD/RDOH min ≈ 1.5 mA; FET1 still off", "—", "safe"),
                ("C_B", "short", "R_BS 1 k limits ≤ 3.8 mA; kill chain dead", "CELL+_S unaffected; none (latent)", "IC; fuse"),
                ("Q_OV/Q_EN", "see permit table", "—", "readback", "IC VCU; /CE"),
                ("LOT U_A or a TLV7034 LOT channel", "no trip", "the LOT band returns to the round-7 residual", "none (latent; B-L1 at production)", "BST2; UVK; IC; fuse"),
                ("TLV7034 package (common cause)", "dead / unpowered", "UVK and both LOT channels lost together", "none (latent; B-S1/B-L1 at production)", "BST2; IC; fuse"),
                ("TLV3012B BST2 (common cause)", "dead", "BST2 lost; UVK loses its REF (REF from the BST2 TLV3012B)", "none (latent; B-S1)", "LOT; IC; fuse"),
                ("Any comparator output (BST2/UVK/LOT-S/U_G)", "stuck high", "node T high → Q_K on → FET1 held off continuously (round 8 level path)", "firmware: DO-off with the IC normal", "safe (store lost); no masking"),
                ("Any comparator output", "stuck low", "isolated by its D_OR diode; other sources still drive node T", "none (latent; B-S1/B-L1)", "the other channels; IC; fuse"),
                ("D_Q (U_T feedback)", "open", "no hold-off: hiccup at comparator speed (retry every response + recovery)", "CELL−_S trip rate", "BST2/UVK/LOT still kill; IC; fuse"),
                ("Q_INV / IDLE_SEL", "Q_INV open", "idle armed during sessions → LOT trips on the first session", "firmware: store never discharges", "safe (store lost)"),
                ("Q_INV / IDLE_SEL", "Q_INV short or C_G short", "idle channel gated always → session channel only", "none (latent; B-L1 idle case)", "session coverage; BST2; UVK; IC; fuse"),
                ("U_G AUP1G08", "output stuck low / high", "as Q_INV short / as a stuck-high comparator", "as those rows", "as those rows"),
                ("Q_EN3 (F1)", "short", "FET2 allowed whenever NTC_OK; /CE and the IC VCU still stop charge", "none (latent; production test)", "/CE; IC VCU; BST2"),
                ("Q_EN3 (F1)", "open", "FET2 off in sessions → discharge through the body diode (−0.4 to −0.7 V); session ends early at the firmware cut-off", "firmware: session runtime", "safe (store under-delivers)"),
                ("C_D", "open", "no delay: TX bursts trip LOT in sessions", "firmware: session trips", "safe (store lost)"),
                ("Fuse", "open", "store lost", "firmware", "safe")):
        pr("| " + " | ".join(row) + " |")
    pr("")

    # ---- 6d
    pr("### 6d. Storage, unpowered (F7): conditional install-by\n")
    leak_cell = PARTS["HSH1840"]["leak"]
    leak_typ = 1.5e-6 + 0.1e-6 + 0.1e-6 + 0.1e-6 + 2*1.7e-6 + prot_leak(True)
    c_cold = c_new*cold(0)[0]
    ship = (2.90, 2.95, 3.00)
    pr(f"Conditions (all must hold): stored at 0–25 °C (Stefan: room never below 0 °C or above 25 °C, powered or not); shipped at "
       f"{ship[1]:.2f} ± 0.05 V (worst {ship[0]:.2f} V); new cell (C ≥ new min {c_new:.0f} F, × {cold(0)[0]:.2f} at 0 °C = {c_cold:.0f} F as "
       f"the bound); cell leakage ≤ {leak_cell*1e6:.0f} µA (the 72 h datasheet value, used as a bound [S]); board draw ≤ LEAK_ON "
       f"{LEAK_ON*1e6:.1f} µA (max values incl. BST2 TLV3012B, TLV7034 (UVK + LOT), U_T, Q_K, LOT front end {BST2_LEAK*1e6:.1f} µA; U_T ICC 20 µA max is the dominant term, its "
       f"typical is 0.1 µA) [S/C]. Typical board {leak_typ*1e6:.1f} µA [E]. Endpoints: VDL max {IC['vdl'][2]:.3f} V (the latest the IC "
       "can power down: first charge then needs the body-diode restart, still automatic) and 2.2 V (FW-LOW: refuse charge → service).\n")
    pr("| Start | Leakage case | I µA | days → VDL max | days → 2.2 V |\n|---|---|---|---|---|")
    for v0 in (ship[0], ship[1]):
        for lab, il in (("max (cell bound + board max)", leak_cell + LEAK_ON), ("cell bound + board typical", leak_cell + leak_typ)):
            d1 = c_cold*(v0 - IC["vdl"][2])/il/86400
            d2 = c_cold*(v0 - 2.2)/il/86400
            pr(f"| {v0:.2f} V | {lab} | {il*1e6:.1f} | {d1:.1f} | {d2:.1f} |")
    d_cond = c_cold*(ship[0] - IC["vdl"][2])/(leak_cell + LEAK_ON)/86400
    FW4["install_by"] = d_cond
    pr(f"\n**Install-by (stated, round 8 F8): 21 days** from the ship charge, conditional on all the conditions above (calculated {d_cond:.1f} days ≥ 21 [C]) to the latest VDL; to 2.2 V "
       f"{c_cold*(ship[0] - 2.2)/(leak_cell + LEAK_ON)/86400:.0f} days. The round-6b '43 days' used VDL nominal-class values and is "
       "withdrawn. A unit past install-by still restarts automatically down to 2.2 V; below that it needs service (FW-LOW, E-7b).\n")

    # ---------------- 6e
    pb = perm_bounds()
    rmin, rmax, fmin, fmax = pb["thr"]
    FW4["perm"] = pb
    pr("### 6e. Store permits: charge and discharge (lead addition, #10 scope ruling)\n")
    pr("The store owns CHG_P and DISCH_P. The rev-4 candidate (SN74LVC1G123 one-shots, CLR = WDO, 2G08 interlock) is replaced: "
       "its pulse constant K is not guaranteed at the chosen R/C, it triggers on CLR rising with B high, it has no Q-bar, and "
       "11 → 10 auto-granted the survivor (#10 review F1–F3). Here every time bound comes from passive tolerances and specified "
       "Schmitt or comparator thresholds, and every arm is an edge-clocked D flip-flop that a CLR release cannot set.\n")
    pr("**Per direction X (C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD):** HB_X → R_s 10 k / C_f 10 nF C0G → "
       "SN74AUP2G17 Schmitt buffer → R_p 1 k → C_c 47 nF C0G → BAT54S pump (clamp to GND, transfer) → C_s 470 nF C0G ∥ R_b 470 k 1 % "
       "(V_s) → TLV3012B (IN− = V_s, IN+ = its REF × 0.606 via 39.2 k / 60.4 k 0.1 %, R_h 2.0 M output feedback) → **NP_X** (high = idle) "
       "→ SN74AUP2G14 → **P_X**. Dead time: R_d 100 k 1 % from NP_X, C_d 470 nF X7R, BAT54 reset diode (Dn → NP_X) → SN74AUP2G17 → "
       "**DD_X** (high = X idle ≥ t_dead). Arm latch SN74AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, **CLR = PE2 ∧ NP_Y** "
       "(SN74LVC08A quad, round 8). Stage 1 **G_X = Q_X ∧ P_X** (same quad), 10 k pull-down. **PE2** = TPS3831K33 RESET (push-pull, valid "
       "from V_SYS 0.6 V; VIT− 2.857–2.974 V; td 120–350 ms; MR tied to V_SYS) **∧ WDO_rx** (SN74AUP2G08 gate 1; WDO_rx has a 1 MΩ "
       "pull-down at stub B, so an open or unpowered WDO reads asserted). Round 8 (F2): MR is no longer driven by WDO: its 10–30 kΩ "
       "internal pull-up [S] would defeat the pull-down. Stage 2: **G2_D = G_D ∧ PE2** (AUP2G08 gate 2) → U_P ON; **/CE = NAND(G_C, PE2)** "
       "(SN74LVC1G38 open drain on V_BR) → BQ25173. Stage 1 drives TPS63802 EN (G_D) and Q_EN2 (G_C).\n")
    pr("| Bound (worst case over tolerances) | Value | Basis |\n|---|---|---|")
    pr(f"| Comparator threshold on V_s, rising (idle → request) | {rmin:.3f}–{rmax:.3f} V | REF 1.223–1.260 V, VOS 9 mV, hys ±4 mV, 0.1 % divider, R_h at V_SYS 2.857–3.6 V [S/C] |")
    pr(f"| Comparator threshold, falling (request → idle) | {fmin:.3f}–{fmax:.3f} V | same [S/C] |")
    pr(f"| V_s steady after an edge, slow / fast corner | {pb['vss'][0]:.3f} / {pb['vss'][1]:.3f} V | pump a = C_c/(C_c+C_s) ±5 %, VA = V_SYS − 0.1 − 2 V_F, period 16–20 ms [C/S] |")
    pr(f"| Rising-threshold margin at the slow corner | {pb['vss'][0]/rmax:.2f} × | [C] |")
    pr(f"| Edges needed to grant (slow corner) | {pb['n_on']} | [C] |")
    pr(f"| **t_on max** (HB start → P_X) | **{pb['t_on']*1e3:.0f} ms** | n × 20 ms + tPD [C/S] |")
    pr(f"| Edges rejected with no bleed at all (fast corner) | {pb['n_rej']} (V_s ≤ {pb['v_rej']:.3f} V < {rmin:.3f} V) | a single glitch, a boot-time pin toggle or a 2-edge reconfiguration cannot request [C] |")
    pr(f"| **t_off max** (last HB edge, stuck high, stuck low or pad released → P_X low) | **{pb['t_off']*1e3:.0f} ms** | τ max × ln(V_ss max / fall min) + tPD [C] |")
    pr(f"| Longest HB gap with no nuisance drop (slow corner) | {pb['gap_ok']*1e3:.0f} ms (= {pb['gap_ok']/PERM['period'][1]:.1f} periods) | firmware jitter allowance [C] |")
    pr(f"| V_s with HB stuck high (D2 leak ≤ {PERM['i_leak_d2']*1e6:.1f} µA × R_b) | ≤ {pb['v_stuck']:.3f} V < {fmin:.3f} V | [E] |")
    pr(f"| Fast-toggle rejection: shortest half-period that reaches the buffer VT+ | {pb['t_pass']*1e6:.0f} µs (toggling above "
       f"{1/(2*pb['t_pass'])/1e3:.1f} kHz never pumps) | R_s C_f min × ln(1/(1 − VT+/VCC min)) [S/C] |")
    pr(f"| **t_dead** (X idle → DD_X high) | **{pb['t_dead'][0]*1e3:.1f}–{pb['t_dead'][1]*1e3:.1f} ms** | R_d C_d (X7R 0.75–1.10) × ln(1/(1 − VT+/VCC)), VT+/VCC 0.522–0.763 [S/C/E] |")
    pr(f"| Slowest consumer turn-off | {pb['cons_max']*1e3:.1f} ms | table below [S/E/U] |")
    pr(f"| **Break-before-make margin** (t_dead min − logic − slowest consumer) | **{pb['bbm']*1e3:.1f} ms** (≥ 0 ✓) | [C] |")
    pr("")
    pr("**Consumers (round 8, F2: bounds at the consumer pin).** Stage-1 grants (LVC08A, VCC = V_SYS) are high ≥ 2.55 V whenever PE2 "
       "can be high (VOH at −4 mA, 3 V row, used as the bound) and low ≤ 0.10 V; stage-2 (AUP2G08) the same. V_SYS off: ≤ Ioff "
       f"{PERM['ioff']*1e6:.1f} µA × the pull-down [S]. The /CE NAND is powered from V_BR, so /CE is defined whenever the charger can run.\n")
    pr("| Consumer | Stage | Turn-off after its driving signal falls | VIL max / VIH min | Granted ≥ VIH? | Off and unpowered ≤ VIL? |")
    pr("|---|---|---|---|---|---|")
    for nm, toff, lab, vil, vih, stg in PERM_CONS:
        pd = 100e3 if "100 k" in nm and "TPS63802" in nm else PERM["r_pd"]
        v_off = max(0.10, PERM["ioff"]*pd)
        if nm.startswith("BQ25173"):
            hi_ok, lo_ok = "/CE low (NAND output on) when G_C ∧ PE2 [S]", "/CE pulled to V_BR whenever either input < VIL 0.8 V (NAND VCC = V_BR) ✓"
        else:
            hi_ok = f"{'✓' if 2.55 >= vih else '✗'} (2.55 V)"
            lo_ok = f"{'✓' if v_off <= vil else '✗'} ({v_off*1e3:.0f} mV)"
        pr(f"| {nm} | {stg} | ≤ {toff*1e3:.1f} ms ({lab}) | {vil:.2f} / {vih:.2f} V | {hi_ok} | {lo_ok} |")
    pr("\nTPS61023 EN = VBR_OK (round 8: no longer CHG_P; functional only, not credited as a charge block). U100 and the 47 k / 33.2 k "
       "U_P ON divider are removed: the open-drain NAND on V_BR replaces U100, and the 10 k pull-down on a stage-2 AUP output replaces the "
       "divider for P13 (below).\n")
    cm = pb["cons_max"]
    t_off_c = pb["t_off"] + cm
    pr("**Required properties, with bounds at the consumer (lead round-8 ruling: fail-off ≤ 500 ms at the consumer):**\n")
    pr("| # | Event | Mechanism | Bound at the consumer |\n|---|---|---|---|")
    pr(f"| P1 | HB stuck high, stuck low, pad released (reset, ROM, download) or missing | pump decays, P_X low, G_X and G2_X low | ≤ {t_off_c*1e3:.0f} ms ≤ 500 ms ✓ |")
    pr(f"| P2 | Stale command: control task alive but inputs older than T_stale | FW-HB2 stops HB and withholds WDI kicks | ≤ T_stale {PERM['t_stale']:.1f} s + {t_off_c*1e3:.0f} ms = {(PERM['t_stale'] + t_off_c)*1e3:.0f} ms {'≤ 500 ms ✓' if PERM['t_stale'] + t_off_c <= 0.5 else '✗'} (staleness counted from the last fresh input); backstop WDO ≤ {PERM['wd_twdu'][1]:.2f} s after the last kick |")
    pr(f"| P3 | MCU hang (HB and WDI both stop) | P1 | ≤ {t_off_c*1e3:.0f} ms ✓ |")
    pr(f"| P4 | Fast toggling above {1/(2*pb['t_pass'])/1e3:.1f} kHz | input RC + Schmitt reject it | never grants |")
    pr("| P5 | Slow autonomous toggling by a firmware defect | FW-HB1, FW-HB5, WDI tied to fresh inputs | **residual**, stated; the cell's hardware protection still applies |")
    pr(f"| P6 | Power-up | PE2 low (RESET valid from V_SYS 0.6 V, low until VIT+ and td ≥ {PERM['sv_td'][0]*1e3:.0f} ms; WDO_rx low until the TPS3430 drives it); latches cleared; stage 2 held off by PE2 | no grant before PE2 + a fresh request (≥ t_on) |")
    pr(f"| P7 | Power-down, brownout (V_SYS < {PERM['sv_vit'][1]:.3f} V max) | RESET low ≤ {PERM['sv_tpd']*1e6:.0f} µs → PE2 low → stage 2 off and CLR | ≤ {PERM['sv_tpd']*1e6:.0f} µs + {cm*1e3:.0f} ms |")
    pr(f"| P8 | **WDO assert (dominant)** | WDO_rx low → PE2 low (AUP ≤ 5 ns) → /CE high, U_P off directly, and CLR clears both latches → G_C, G_D low → Q_EN2 and TPS63802 off. Independent of the latches, the pump and the stage-1 gates | ≤ 1 µs + {cm*1e3:.0f} ms ✓ |")
    pr(f"| P8r | WDO release | PE2 rises; a CLR release never clocks the D flip-flop; P_X is already high, so there is no edge | **no re-grant** until firmware stops HB ≥ t_off max ({pb['t_off']*1e3:.0f} ms) and restarts it (FW-HB4: fresh re-arm) |")
    pr("| P9 | Brief brownout the MCU survives | latch cleared; P_X stays high, no edge | no re-grant until FW-HB4 |")
    pr("| P10 | Both requested (any order or skew) | CLR_C = NP_D low and CLR_D = NP_C low clear both latches; CLR dominates a coincident clock | both off |")
    pr("| P11 | 11 → 10 | both latches stay cleared; the survivor has no edge | no grant until the survivor restarts with the other idle ≥ t_dead |")
    pr(f"| P12 | **Break-before-make** X → Y | Y's latch arms only if DD_X is high (X idle ≥ t_dead) | gap ≥ {pb['t_dead'][0]*1e3:.1f} ms − logic − slowest consumer {cm*1e3:.1f} ms = **{pb['bbm']*1e3:.1f} ms ≥ 0 ✓** |")
    pr("| P13 | V_SYS below 0.8 V (below the logic supply spec) | /CE: the NAND on V_BR sees both inputs ≤ V_SYS < VIL 0.8 V → /CE high ✓. TPS63802 EN ≤ V_SYS < 0.97 V (falling threshold min) → true shutdown ✓. U_P ON ≤ V_SYS may exceed VIL 0.35 V, but U_P's input is then fed by a converter that is off (TPS63802 load-disconnect) and the BLOCK pair needs G_C | charge **and** discharge **off** ✓ |")
    pr(f"| P14 | V_SYS off with V_BR up | pull-downs: Ioff 0.6 µA × 10 k = 6 mV (grants), × 100 k = 60 mV (TPS63802 EN) < 0.97 V; /CE pulled up to V_BR | **off** ✓ |")
    pr("| P15 | Single stuck output | G_D stuck high → U_P gated by PE2 (WDO) and FW-HB5; G2_D stuck high → converter EN = G_D low → no input; G_C stuck high → /CE via PE2; NAND stuck low → BLOCK still needs G_C, FET2 stays off unless a discharge is granted (then the IC VCU applies); PE2 stuck high → latches still follow P_X and the pump (P1) | no single stuck output holds a grant through a WDO; two stuck outputs are a double fault |")
    pr("")
    pr("**Firmware rules (handed to firmware via #10):**\n")
    pr(f"- **FW-HB0 (round 8).** Start HB only after reading PE2 high (74HC165 spare bit) or after ≥ t_off max ({pb['t_off']*1e3:.0f} ms) with no HB edges since boot, so a WDO release always sees a fresh request.")
    pr(f"- **FW-HB1.** HB_X is toggled only by direct GPIO writes in the control loop, half-period 8–10 ms (period {PERM['period'][0]*1e3:.0f}–{PERM['period'][1]*1e3:.0f} ms); "
       f"a late edge is tolerated up to {pb['gap_ok']*1e3:.0f} ms. No LEDC, RMT, PCNT, MCPWM, timer ISR, ETM or DMA may own GPIO54/55 (build-time check on the pin map).")
    pr(f"- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, and only when every input the store decision uses is fresh "
       f"(≤ T_stale = {PERM['t_stale']:.1f} s). Otherwise HB stops low and kicks are withheld.")
    pr(f"- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = {(pb['t_off'] + pb['t_dead'][1] + 0.010)*1e3:.0f} ms, then start HB_Y.")
    pr("- **FW-HB4.** Re-arm after any reset, brownout, WDO or a read-back of P_X without G_X: stop HB_X for ≥ t_off max, then restart.")
    pr(f"- **FW-HB5.** Self-test at each start and every 60 s while active: G_X high within t_on max ({pb['t_on']*1e3:.0f} ms) and low within t_off max on each stop.")
    pr("- **FW-HB6.** Production: burn DIS_PAD_JTAG; freeze test (#10 BR-P8) with pad JTAG active and the MCU halted: DISCH_P and CHG_P stay low.")
    pr("")
    pr("**Stub B boundary ports (store permit block, round 8):**\n")
    pr("| Port | Dir (stub B) | Domain | Meaning | Default / fail state |\n|---|---|---|---|---|")
    pr("| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | 100 k pad pull-down; static = no request |")
    pr("| DISCH_CMD | in | 3V3 | GPIO54 (MTDO), dynamic discharge request | 100 k pad pull-down; static = no request |")
    pr("| WDO_N | in | 3V3, open drain | TPS3430 WDO; pull-up on the #10 side ≤ 100 kΩ [ask #10] (must be ≤ ~428 kΩ for VIH 2.0 V at V_SYS 2.857 V against the 1 MΩ pull-down) | **1 MΩ pull-down in stub B**: open / unpowered = asserted = clear |")
    pr("| V_SYS, GND | power | 3V3 | permit logic supply, monitored by the TPS3831K33 in the block | V_SYS < 2.974 V = clear |")
    pr("| V_BR | power | V_BR | supply of the /CE NAND (SN74LVC1G38) and the /CE pull-up | — |")
    pr("| NTC_OK | in | 3V3 | hardware cold/hot window (Q_EN1 in the BLOCK chain) | low = no charge |")
    pr("| CE_N | out | V_BR, open drain | BQ25173 /CE = NAND(G_C, PE2), 100 k pull-up to V_BR | high (charge off) unless granted |")
    pr("| BLOCK chain gates | out | cell | Q_EN2 = G_C (charge), Q_EN3 = G_D (discharge, round 8 F1) in parallel, in series with Q_EN1 = NTC_OK | FET2 blocked unless a grant |")
    pr("| CONV_EN | out | 3V3 | TPS63802 EN = G_D, 100 k pull-down | low = converter in true shutdown |")
    pr("| DISCH_P (G2_D) | out | 3V3 | U_P TPS22950 ON, 10 k pull-down | low |")
    pr("| PE2, RB_CHG_P, RB_DISCH_P | out | 3V3 | read-backs to 74HC165 spare bits (FW-HB0/HB5) | — |")
    pr("")
    pr("Removed against round 7: U100 (BQ25173 /CE NAND on the old CHG_P), the 47 k / 33.2 k U_P divider, MR = WDO, the second-stage "
       "AND on CHG_P (replaced by the V_BR NAND, which is itself the second stage). TPS61023 EN moves to VBR_OK.\n")
    pr("**Acceptance matrix (bench, #10 test plan; scope at each consumer pin):** as round 7 plus: WDO asserted during a charge and "
       "during a discharge with HB still running (consumer off ≤ 1 µs + consumer bound); WDO_N open; WDO release with HB running (no "
       "re-grant); V_SYS forced to 0, 0.5 and 0.8 V with V_BR up (/CE high, CONV_EN < 0.97 V). Pass: every bound in P1–P15 at the pins.\n")
    pr("**Parts (round 8):** SN74AUP2G17DCKR ×2, SN74AUP2G14DCKR ×1, SN74AUP1G74DCUR ×2, SN74LVC08APWR ×1 (CL_C, CL_D, G_C, G_D; datasheet "
       "SCAS283 to verify [U]; fallback 2 × SN74AUP2G08), SN74AUP2G08DCUR ×1 (PE2, G2_D), SN74LVC1G38DCKR ×1, TLV3012BIDBVR ×2, "
       "TPS3831K33DQNR ×1, DMN2041L-7 ×1 (Q_EN3), BAT54S ×2, BAT54 ×2, C0G 47 nF ×2, C0G 470 nF ×2, X7R 470 nF ×2, 10 nF C0G ×2, "
       "1 M (WDO_rx), 100 k (CONV_EN), resistors as above. Stock: [U] except TLV3012BIDBVR (Mouser 3,019 at 2026-12-14 15:56 PT).\n")

    t_off_e2e = pb["t_off"] + pb["cons_max"]
    FW4["t_off_e2e"] = t_off_e2e
    pr("### 6f. #10 rev 7 alignment and BT1 outside the permits (round 7; corrected in round 8)\n")
    pr("| #10 item | Store answer | Bound |\n|---|---|---|")
    pr(f"| T_OFF (BR-P7, BR-P9) | command stops (or goes stuck/stale/missing) → grant low → slowest consumer off | **T_OFF ≤ {t_off_e2e*1e3:.0f} ms** "
       f"({pb['t_off']*1e3:.0f} ms permit + {pb['cons_max']*1e3:.0f} ms consumer) [C/S/E] |")
    pr(f"| BR-P7: I²C stall > 5 s → withdraw | acceptable for the store: during the stall the cell stays inside hardware limits that use no bus "
       f"(IC VCU/VDL/OC, BST2, UVK, NTC window, U_P ILIM, the fuse). FW-HB2 (T_stale {PERM['t_stale']:.1f} s) withdraws earlier anyway | "
       f"≤ 5.15 s + {t_off_e2e*1e3:.0f} ms = {5.15 + t_off_e2e:.2f} s (#10 bound); store rule ≤ {PERM['t_stale'] + t_off_e2e:.2f} s |")
    pr(f"| BR-P9: unknown ID → withdraw | firmware stops both commands | ≤ 50 ms + {t_off_e2e*1e3:.0f} ms = {(0.050 + t_off_e2e)*1e3:.0f} ms |")
    pr("| BR-P8: freeze test | FW-HB6; no 'benign discharge' argument is used (round 8: P13 closed by the V_BR NAND and the TPS63802 EN threshold, P15 by stage 2 on PE2) | bench (#10 test plan) |")
    pr("| BR-P6: per-rail safe state | V_SYS < 0.8 V: P13 (both off); 0.8 V–VIT−: PE2 low → stage 2 off and CLR (P6/P7); V_SYS up, MCU in reset/ROM/download: P1 (pads released, pump decays); "
       "V_SYS off, V_BR up: P14; V_BR off: no charge source exists (every source is V_BR-derived) | §6e P1–P15 |")
    pr("| TPS61023 EN | **not credited** as a charge block (a disabled boost is not a disconnect, BR-P6); the charge blocks counted are /CE (LVC1G38 NAND on V_BR) and FET2 via Q_EN2; round 8: TPS61023 EN = VBR_OK | — |")
    pr("")
    pr("**BT1 (lead ruling on #10 rev 7):** BT1 is outside the store permits. Its charger (U2 TPS61094, fed from VBUCK ahead of U90) may charge "
       "with an invalid board ID or with the bus lost, and CHG_INH defaults to charge-allowed. Withdrawn from this study: **B-I1**, the "
       "CHG_INH pull-up inhibit at reset, the FW_CHG_INH leg and the 'BT1 top-off waits for store V5' rule. Kept on the store side: "
       "**BT1-first** — the store /CE stays high (no store charging) until BT1 READY + T_HANDOFF, and READY loss raises /CE at once (V18).\n")
    pr("**DISCH OR (BT1 charge inhibited while the store discharges): not needed for the line budget, dropped (round 8 corrected text).** "
       "The round-7 text cited a '3.0 VA cap' and '+0.274 W'; both were wrong references. The binding limit is **3.25 VA sliding 200 ms "
       "from 1 s** (16 VA in the first second). The #8 recheck with BT1 charging from reset (bt1_reset_recheck.out.md, commit a025135) gives "
       "boot state E2 = **3.022 VA ≤ 3.25 VA (margin 0.228 VA)** [C]. A store discharge adds no line draw (the store is behind U90 and only "
       "feeds V_BR), so BT1 charging during a session cannot raise the line VA; it shifts branch power from line to store, which is the "
       "full BT1 debit in §3 (round 8, F6). The low-line CHG_INH (buffer §9c) is a #10 firmware function and is unaffected.\n")
    pr("**First second (round 8 corrected): no delta.** buffer.py's first-second load already uses REST_MAX, which includes HOLDCHG "
       f"({B.L['HOLDCHG'][0]:.3f} W), i.e. BT1 charging from reset was already counted; the rev-9 16.94 VA stands for the store side "
       "(store charger and U_P are off until a fresh re-arm). **Low-line start-up (17.5 VAC, lowline_dyn):** the bus settles at "
       "**17.71 V** with BT1 charging (was 18.36 V), per bt1_reset_recheck.out.md; the #8 owner is reviewing questions 1–2 from that "
       "recheck.\n")
    # ---------------- 6g round-8 summary
    f6_ = FW4["f6"]
    w5 = FW4["worst"]
    lot_ = FW4["lot"]
    pr("### 6g. Round 8 summary (review #9 7720789338, F1–F9, and simplification)\n")
    pr("| Finding | Round 8 resolution | Evidence |\n|---|---|---|")
    pr("| F1 discharge path | Q_EN3 (gate = G_D) in parallel with Q_EN2, in series with Q_EN1 (NTC_OK): FET2 follows CO during a permitted "
       "discharge; cold (NTC out of window) stays on the body diode (L-C exception) | §6a table; Must rerun below |")
    pr(f"| F2 fail-off | T_OFF ≤ {t_off_e2e*1e3:.0f} ms at the slowest consumer (≤ 500 ms ✓); stale command ≤ T_stale "
       f"{PERM['t_stale']*1e3:.0f} ms + {t_off_e2e*1e3:.0f} ms = {(PERM['t_stale'] + t_off_e2e)*1e3:.0f} ms ✓; WDO dominant through PE2 at stage 2 "
       "and CLR (≤ 1 µs + consumer), MR tied (its internal pull-up would defeat the WDO pull-down), fresh re-arm (edge-clocked latch, "
       "FW-HB0/HB4), break-before-make at the consumer (P12) | §6e consumers table, P1–P15 |")
    pr(f"| F3 LOT tolerance and transients | fixed 0.1 % string with two taps on two TLV7034 channels (no switch inside the divider); "
       f"false-trip margin ≥ {lot_['ft']:.2f} ×; start/end transients bounded | §6c-L |")
    pr("| F4 masking | level kill chain: every source diode-ORed to node T driving Q_K directly, U_T only holds it; a stuck-high output holds "
       "FET1 off (safe), a stuck-low output is isolated by its diode; neither masks BST2 or UVK | §6c, FMEA |")
    pr("| F5 UVK floor, PACK+ | U_P VIN floor table (ILIM max, VDIOV1 max, normal max); transient floor V_WORK vs UVK release; PACK+ divider to "
       "a spare ADC channel (diagnostic) | §6b |")
    pr(f"| F6 Must at η 0.80/0.85 | at 300 cd/m²: η 0.85 {f6_[(300, 0.85, 15)]/60:.1f} min ({f6_[(300, 0.85, 15)] - T_REQ:+.0f} s), η 0.80 "
       f"{f6_[(300, 0.80, 15)]/60:.1f} min ({f6_[(300, 0.80, 15)] - T_REQ:+.0f} s) → miss. Fix: store backlight cap **{LED_STORE_CD} cd/m²**: "
       f"η 0.85 {f6_[(LED_STORE_CD, 0.85, 15)]/60:.1f} min ({f6_[(LED_STORE_CD, 0.85, 15)] - T_REQ:+.0f} s), η 0.80 "
       f"{f6_[(LED_STORE_CD, 0.80, 15)]/60:.1f} min ({f6_[(LED_STORE_CD, 0.80, 15)] - T_REQ:+.0f} s), 15 °C room, EOL, full BT1 debit. "
       "B-E1 stays release-blocking | §3 |")
    pr("| F7 settled full | STAT polarity per SLUSE15: steady LOW = VOUT > 98 % VREG, HIGH = charging, blink = fault; necessary, not credited | §3 |")
    pr(f"| F8 install-by | stated as **21 days**, conditional (calculated {FW4['install_by']:.1f} days) | §6d |")
    pr("| F9 LPV821 second source | **H-LOT-SRC** recorded as a pre-freeze hold: qualify a second zero-drift op-amp (VOS ≤ 10 µV, IQ ≤ 1 µA, "
       "1.7 V supply) or re-derive the LOT string for it | hold |")
    pr(f"\nRecharge with the BT1 tail and BT1 READY worst case {T_BT1_READY/60:.2f} min: worst margins (a) {w5['a']:.0f} s, (b) {w5['b']:.0f} s, "
       f"(c) {w5['c']:.0f} s (all ≥ 60 s); one READY loss leaves (c) ≥ 60 s (§5c).\n")
    pr("**Part count (protection + permit blocks; ICs, discretes and passives in each block; decoupling capacitors excluded) [C, hand count "
       "from the parts lists in §6a, §6c, §6c-L, §6e]:**\n")
    pr("| Block | Round 7b | Round 8 | Change |\n|---|---|---|---|")
    for blk, a_, b_, ch in (
            ("Permits (§6e)", 43, 43, "− U100, − the 47 k/33.2 k divider, − one AUP2G08; + SN74LVC08A quad, + SN74LVC1G38 /CE NAND, + WDO_rx 1 M, + CONV_EN 100 k"),
            ("Charge permit (§6a)", 6, 7, "+ Q_EN3 (F1)"),
            ("Kill chain (§6c)", 20, 20, "− UVK TLV3012B, − Q_G; + TLV7034 quad (UVK + both LOT channels), + D_Q"),
            ("LOT (§6c-L)", 17, 14, "− U_L TLV3012B (now TLV7034 ch B/C), − Q_G switch leg (R_KI); single 3-resistor string"),
    ):
        pr(f"| {blk} | {a_} | {b_} | {ch} |")
    pr("| **Total** | **86** | **84** | −2, and two fewer comparator packages (one shared TLV7034) |\n")
    pr("**Simplifications considered and rejected (each would lose a stated bound):**\n")
    for s_ in (
            "Drop BST2 (rely on the IC short detect): the IC VDD can collapse within its tshort (560 µs) in a cold bolted short; BST2 acts in ≤ 26 µs.",
            "Drop UVK: U_P (TPS22950) has no UVLO and the IC's tDL is up to 128 ms; UVK is what holds the terminal off below 2.2 V.",
            "Drop the LOT idle channel: the lead's Q-L2 ruling needs the 1.5–5 Ω band held off when no session is running.",
            "Drop U_P (port switch): its ILIM and OFF state are the discharge permit's hardware consumer and the reverse-feed block.",
            "Drop U_T (hold-off): without it the kill chain hiccups at comparator speed (FMEA D_Q open row).",
            "Merge the two permit comparators into one dual: a single package failure would then take both directions; kept as 2 × TLV3012B.",
            "Remove the dead-time network: break-before-make at the consumer (P12) would rest on firmware timing alone.",
            "Open-drain diode-clamp kill chain instead of Q_K: gate off-margin only ≈ 0.2 V at the lowest V_B.",
            "Integrated load switch with built-in permit logic: none found with an edge-armed latch and a WDO-dominant clear; U_P stays."):
        pr(f"- {s_}")
    pr("\n**Holds carried:** H-LOT-SRC (new, pre-freeze); fallback protection IC (pre-freeze); H-STORE-SRC; H-STORE-LIFE; Eaton items as "
       "conservative assumptions plus sample inspection (vent at either end).\n")
    # ---------------- 7
    pr("## 7. Rev 10 VA inputs (F5 handoff; owner: H-VA-FAULT agent)\n")
    pr("Baseline rev 9 @ 0253714: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA "
       "(limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. **Inputs only, no pass/fail claim.**\n")
    pr("| # | Input | Value | Basis |\n|---|---|---|---|")
    pr(f"| V1 | Raw V_BR capacitance added (owner nets out U94) | +{C_VBR_ADD*1e6:.0f} µF nominal, +{C_VBR_ADD*1.2*1e6:.0f} µF max | [E] |")
    for nm, io in zip(("min", "nom", "max"), I_OS):
        pr(f"| V2-{nm} | U90 enable: extra charge time at I_OS {nm}, V_BR to VBUCK max, C max | +{C_VBR_ADD*1.2*B.VBUCK_MAX/io*1e3:.2f} ms | [C] |")
    pr(f"| V3 | Charger branch draw, loop active, V_BR {V_BR_FREE:.2f} V, I_CHG max | {i_branch(I_SET[2], V_BR_FREE):.4f} A | [C] |")
    pr(f"| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | {i_branch(I_SET[2], 3.0):.4f} A (≤ I_OS max {I_OS[2]:.3f}) | [C] |")
    pr(f"| V5 | Delta vs the S5 baseline charger ({I_CHG_S5[0]*1e3:.0f}–{I_CHG_S5[1]*1e3:.0f} mA direct on V_BR) | "
       f"+{(i_branch(I_SET[2], 3.0) - I_CHG_S5[1])*1e3:.0f} mA max | [C] |")
    pr("| V6 | Charger sequencing | BQ25173 /CE off by default (100 k pull-up to V_BR, NAND output off); TPS61023 EN = VBR_OK (round 8); never overlap WIN or the U90 inrush; V_PRE "
       "capacitor charge ≈ 83 µC per enable [E] | design |")
    tot33, rows33 = 0.0, []
    for lab, w, src in P_3V3_ITEMS:
        if w is None:
            w = 3.3**2/(NTC_RPU + NTC_R25*math.exp(NTC_B*(1/343.15 - 1/298.15)))
        tot33 += w
        rows33.append(f"{lab} {w*1e3:.3f} mW [{src}]")
    pr(f"| V7 | Always-on 3V3 load added (REST side) | **{tot33*1e3:.2f} mW** ({tot33/3.3*1e3:.3f} mA) | {'; '.join(rows33)} |")
    totbr = sum(w for _, w, _ in P_VBR_ITEMS)
    pr(f"| V7b | V_BR pull-ups (behind U90) | {totbr*1e3:.3f} mW max | {'; '.join(f'{l} {w*1e3:.3f} mW [{s}]' for l, w, s in P_VBR_ITEMS)} |")
    pr(f"| V8 | Cell-side standing draw (not line) | {LEAK_ON*1e6:.1f} µA; {LEAK_OD*1e6:.1f} µA after a UV trip | [S/E] |")
    pr(f"| V9 | Store thresholds | V_RES {vres:.2f} V, V_END {V_END_SET:.3f} V (burst-min prediction); UVK {uv[0]:.3f}–{uv[2]:.3f} V; "
       f"IC VDL {IC['vdl'][0]:.3f}–{IC['vdl'][2]:.3f} V | [C] |")
    pr("| V10 | TPS63802 (VIN 1.3–5.5 V) behind U_P | unchanged | [S SLVSEU9D] |")
    pr(f"| V11 | Store debit per TPS63802 enable | ½ × 44 µF × 1.2 × V_BR max² = {0.5*44e-6*1.2*VBR_REG[2]**2*1e3:.2f} mJ + IQ × t_on [U] | [C/S] |")
    pr(f"| V12 | Backfeed into the cell | U_P OFF blocks; with U_P ON counted as a V_BR-derived source ≤ {i_src_ov:.3f} A, stopped by IC VCU "
       f"(FET2), OCV ≤ {v_ocv_max:.3f} V, peak ≤ {pk_fault:.3f} V; RCB/PFM not credited | [C] |")
    pr(f"| V13 | U_P TPS22950CDDCR, RILIM {PORT['rilim']:.0f} Ω | ILIM {ilim[0]:.2f}–{ilim[2]:.2f} A; IQ {PORT['iq']*1e6:.0f} µA ON (store side) | [S/C] |")
    pr("| V14 | ADC CH11 = CELL−_S; ranges CELL+_S −0.25…4.50 V, CELL−_S −4.50…0.25 V; ≥ 100 Hz scan in every state | design |")
    pr("| V15 | 74HC165 bits: U_P FLT, **BQ25173 STAT, NTC_OK, CHG_P, DISCH_P, PE2 readback** (6 bits, round 8 adds PE2 for FW-HB0; + 2 ADC channels PACK+ and I_PACK [U, #10]; + P_C, P_D optional; spare-bit availability to confirm on rev 10) | delta request |")
    pr("| V16 | Permit inputs: CHG_CMD = GPIO55, DISCH_CMD = GPIO54 (dynamic, §6e); FW_CHG_OK GPIO removed (G_C drives Q_EN2); WDO_N input gets a 1 MΩ pull-down in stub B (#10: WDO pull-up ≤ 100 kΩ) | 0 extra GPIO | design |")
    pr(f"| V17 | Cell-side direct draw of the new protection (BST2 + UVK + U_T + Q_K + LOT) | standing ≤ {BST2_LEAK*1e6:.1f} µA (typ "
       f"{prot_leak(True)*1e6:.1f}) (in V8); after a trip, for tw: U_T ≤ {UT['icc_act'][1]*1e6:.0f} µA + DO contention ≤ {i_do*1e3:.2f} mA | [S/C] |")
    pr(f"| V17b | Replenishment of V8 by the charger (line side, dark) | ≤ {(leak_cell + LEAK_ON)*VF/0.7*1e3:.3f} mW average "
       f"(I × {VF} V / η 0.7), inside the existing dark-charge allowance | [C] |")
    pr(f"| V18 | BT1 order / interlock | BT1 outside the store permits (CHG_INH default charge-allowed, owned by #10); store side: /CE high until "
       f"BT1 READY + {T_HANDOFF:.0f} s; READY loss → store /CE high and DISCH_CMD stopped; BT1 keeps charging after READY (tail ≤ {T_BT1_TAIL:.0f} s, store charge sees HOLDCHG) and refills in a session (full debit, §3); B-I1 and the DISCH OR withdrawn (§6f, line budget 3.25 VA: E2 3.022 VA) | design |")
    pr(f"| V19 | Line, first second, H-VA-FAULT | first second: **no delta** (REST_MAX already includes HOLDCHG; store charger and U_P off until a fresh re-arm); 3.25 VA from 1 s: E2 3.022 VA with BT1 charging; low-line start-up 17.71 V (bt1_reset_recheck.out.md); new V_BR/3V3 pull-ups in "
       f"V7/V7b; fault: charger into a PACK+ short ≤ the V3 branch continuously only if a firmware defect keeps the charge heartbeat running (§6e P5; a hung MCU stops HB, so the grant falls ≤ 273 ms); pass short ≤ I_OS max "
       "(rev-9 bound). **Inputs for the owner; no pass claim here.** | [C] |")
    pr("| V20 | New parts (round 8) | TLV3012BIDBVR ×1 (BST2), **TLV7034 ×1** (UVK, LOT-S, LOT-I, spare), SN74LVC1G123DCUR (U_T), DMN2041L-7 ×4 "
       "(Q_K, Q_OV, Q_EN1, Q_EN2) + Q_EN3 in V21, RB751S40 ×5 (D_OR1–4, D_Q), R_BS 1 k, C_B 22 µF, UVK 866 k / 1.00 M 0.1 % + 220 pF, U_T 499 k 1 % + "
       "10 µF X7R, node-T 100 k. **LOT:** LPV821DBVR, SN74AUP1G08 (U_G), DMN2041L-7 (Q_INV), 100 k 1 % + 1.0 µF X7R (τ_D), 1.00 M / 10.0 k 0.1 % (gain), "
       f"string {lot_net()['r_t']/1e6:.3f} M / {lot_net()['r_m']/1e6:.3f} M / {lot_net()['r_b']/1e3:.0f} k 0.1 % 25 ppm/K + 100 nF C0G, "
       "IDLE_SEL 220 k + 22 µF X7R + 22 Ω; PACK+ divider (2 × 1 M) and I_PACK RC (10 k / 100 nF) to spare ADC [U, #10] | design |")
    pr("| V21 | Permit block (§6e) | round 8: SN74AUP2G17 ×2, SN74AUP2G14, SN74AUP1G74 ×2, SN74LVC08A, SN74AUP2G08, SN74LVC1G38 (on V_BR), TLV3012B ×2, TPS3831K33, BAT54S ×2, BAT54 ×2, DMN2041L (Q_EN3), WDO_rx 1 M, CONV_EN 100 k; replaces U151/U153/U154, U100 and the 47 k / 33.2 k divider; 3V3 load in V7 | design |")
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
