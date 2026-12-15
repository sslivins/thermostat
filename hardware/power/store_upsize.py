"""Energy-store upsizing study, round 9 (issue #9). Calculated, not measured.

Round 9 (review #9 7722001151 F1-F8; lead ruling #9 7722009409; final challenge round):
  - F1 (ruling 1): fail-off by topology. Every consumer enable has a pull to OFF and is gated by a supervisor-held reset
    on V_SYS, the only rail that powers any enable gate: one TPS3831G33 per direction (VIT- 3.003-3.126 V, valid output
    from 0.6 V), PE2_X = RESET_X AND WDO_rx, and every grant G_X = Q_X AND P_X AND PE2_X (AUP1G11). The request
    comparator is a TLV3011B (open drain, POR Hi-Z = idle) with a 100 k pull-up; a Q_SR clamp empties C_s while PE2_X
    is low, so a grant after any reset/WDO needs >= n_rej + 1 new heartbeat edges (fresh request in hardware). C_c blocks
    DC (stuck-high HB bounded by C0G insulation, no BAT54 leakage assumption). /CE: 4.7 k pull-up to V_PRE, pulled low
    only through Q_CE1 (G_C) in series with Q_CE2 (PE2_C).
  - F2 (ruling 2): no package holds logic for both grants. Hardware interlock at the /CE gate: Q_IL1 (gate G_D) clamps
    Q_CE1's gate and Q_IL2 (gate P_D, the discharge request) clamps Q_CE2's gate.
  - F3 (ruling 3): kill chain fails to TRIP on supply loss. Comparators are 'OK = high' and drive a series chain of
    N-FETs; two reservoirs V_B1 / V_B2 (1 k + 22 uF each) each carry a TLV3012B (POR output LOW below 1.65-1.8 V), so
    losing either reservoir opens the chain, and the other reservoir's 1 M pull-up (T1 or T2) turns on Q_K1 or Q_K2.
    D_Q, U_T (LVC1G123), the TLV7034 quad and the diode-OR are removed. Hold-off: AUP1G74 edge capture from FET1's gate
    + R_H C_H + TLV3012B (min/max tw computed). LOT-I bypass by Q_BY (no AUP gate).
  - F4 (ruling 4): readback on TCA6416A U150 P0.3-P0.6 through 10 k (input only); store ADC ADS1115 at 0x49 (PACK+,
    I_PACK, STAT, /PG); stale or failed = unknown (no permit effect, HA diagnostic). PACK+ credit removed.
  - F5: BT1 READY floor 2.292 V, target 2.55 V; one refill at the max charger current placed anywhere in the session
    (30 s scan, upper-bound trajectory); ramp debit at admission; B-E1 floor 0.80 only.
  - F6: rest = stop HB -> observe G_C low (T_OBS) -> 2 s -> read -> restart (T_REGRANT = t_on max + 50 ms); STAT and
    /PG sampled through the ADS1115; READY-loss overlap <= T_OFF routed to #8; one epoch per target.
  - F7/F8: limits 16 VA normal / 17 VA fault; rev 9 figures historical; E2 valley and V_PRE timing to #8; 'zero BT1
    modelling delta'; VDL max = earliest trip; split-rail ADC leakage in V8 and the install-by.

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
BT1_I_MAX = 0.050*1.2                    # round 9 (F5): ICHG 50 mA +20 % for the refill power bound [S same]
BT1_V_MAX = 2.55                         # round 9 (F5): BT1 charger target upper limit [S power-architecture.md:580, review 7722001151]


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
# TI TLV3011B (open drain) has the same B-grade REF/VOS/hysteresis tables; POR (SBOS300C 9.4.5): during tON (<= 1.9 ms) and
#   whenever the supply is below its minimum (1.65-1.8 V) the TLV3012B output is LOW and the TLV3011B output is Hi-Z [S].
# Round 9 (ruling 3): kill chain fails to TRIP on supply loss. Cell domain (VSS = cell-):
#   Reservoirs: V_B1 = cell+ Kelvin -> R_B1 1.0 k -> C_B1 22 uF; V_B2 = cell+ Kelvin -> R_B2 1.0 k -> C_B2 22 uF (separate
#     resistors, capacitors and copper). V_B1 powers BST2 (TLV3012B), LOT-S (TLV7031), U_A (LPV821), the hold block
#     (AUP1G74 + hold TLV3012B) and the T1 pull-up. V_B2 powers UVK (its own TLV3012B, own REF), LOT-I (TLV7031), IDLE_SEL
#     and BYP pull-ups and the T2 pull-up. Each reservoir carries a TLV3012B whose output goes LOW below 1.65-1.8 V.
#   Comparators are 'OK = high' push-pull and each drives the gate of one series N-FET (DMG1012T, 10 M gate pull-down):
#     node S -> Q_H (hold) -> Q_BST2 -> Q_UVK -> Q_LOTS -> Q_LOTI (|| Q_BY, session bypass) -> VSS.
#     BST2: IN- = VINI via 1 k / 1 nF, IN+ = REF via 1.37 M / 100 k (OK while VINI < trip). UVK: IN+ = cell+ Kelvin via
#     866 k / 1.00 M (0.1 %) + 220 pF, IN- = REF (OK while the divided terminal > REF). LOT-S / LOT-I: IN+ = string tap,
#     IN- = U_A out (OK while k V > G I R3).
#   Trip nodes: T1 (R_T1 1.00 M to V_B1) and T2 (R_T2 1.00 M to V_B2) -> BAT54C anodes, common cathode = S. Chain closed:
#     T1, T2 = VF(BAT54C at ~3.4 uA) <= 0.25 V [E] < Q_K Vth min 0.5 V. Any chain FET off (trip, or its comparator
#     unpowered -> output <= its supply -> gate low) -> T1 and T2 rise through 1 M -> Q_K1 (gate T1) and Q_K2 (gate T2),
#     DMG1012T, drains on FET1's gate, pull it to VSS against DO through R_DO 2.2 k. Either Q_K alone suffices.
#   Hold-off (retry timer, edge capture): AUP1G74 on V_B1; CLR = 1 nF from FET1's gate G1 with 100 k to V_B1 and a BAT54S
#     clamp: any G1 falling edge clears Q. Q drives Q_H (chain open -> T1/T2 high). Q-bar charges C_H 10 uF X7R through
#     R_H 1.00 M 1 %; hold TLV3012B (IN+ = C_H, IN- = REF) clocks the flip-flop (D = V_B1) -> Q = 1 -> Q_H on -> retry.
#     BAT54 (anode C_H, cathode Q-bar) empties C_H when Q-bar falls.
# DMG1012T (Diodes, Feb 2022): VGS(th) 0.5-1.0 V at 250 uA; RDS(on) <= 0.7 Ohm at VGS 1.8 V, 350 mA; Ciss 60.7 pF typ;
#   IDSS <= 100 nA at 20 V [S].
BST2 = dict(ref=(1.223, 1.242, 1.260), vos=0.009, hys=(0.002, 0.008), tpd_s=4e-6, tpd_e=20e-6, iq25=3.1e-6, iqt=3.6e-6,
            vs_min=1.8, rt=1.37e6, rb=100e3, rtol=0.01, r_in=1e3, c_f=1e-9, r_bs=1.0e3, c_b=22e-6, r_do=2.2e3,
            t_gate=1e-6, qk_rds=0.7, qk_idss=0.1e-6)
UVK = dict(r_t=866e3, r_b=1.00e6, rtol=0.001, c=220e-12, ctol=0.10)
# KC: trip-node network. c_t = Q_K Ciss 60.7 pF typ + BAT54C Cj + stray, bounded at 100 pF [E]; vgs_k = 1.8 V, the VGS at which
# DMG1012T RDS(on) is specified (Q_K then sinks the DO contention current with VDS of mV) [S]; t_open = comparator output
# falling into a chain-FET gate (no gate resistor) [E]; r_pd = chain-FET gate pull-downs (only for an unpowered driver).
KC = dict(r_t=1.00e6, r_ttol=0.01, c_t=100e-12, vgs_k=1.8, t_open=1e-6, r_pd=10e6, vf_t=0.25)
# Hold: R_H 1.00 M 1 %; C_H 10 uF X7R 16 V 0805: -10 % tol, -15 % temp, -25 % DC bias (min) / +10 %, +5 % (max) [E];
# C_H insulation >= 500 Ohm.F -> 50 MOhm [S class]; Q-bar high = V_B1 - 0.1 V at <= 20 uA (AUP VOH) [S].
HOLD = dict(r=1.00e6, rtol=0.01, c=(10e-6*0.9*0.85*0.75, 10e-6*1.1*1.05), r_ir=50e6, voh_drop=0.10, icc_ff=0.9e-6)
# TLV7031 (SLVSE13J) for LOT-S and LOT-I: VIO +-8 mV; VHYS 3-25 mV over temperature (bound); ICC 900 nA max; tPD typical only
# -> 20 us bound [E]; VS >= 1.6 V; tON 200 us [S].
CMP7 = dict(vos=0.008, hys=(0.003, 0.025), tpd=20e-6, icc=0.9e-6, icc_typ=0.335e-6, vs_min=1.6)


def bst2_trip():
    """(min, nom, max) rising trip voltage on R3 (VINI - VSS), V [C]."""
    b = BST2
    lo = b["ref"][0]*b["rb"]*(1 - b["rtol"])/(b["rt"]*(1 + b["rtol"]) + b["rb"]*(1 - b["rtol"]))
    hi = b["ref"][2]*b["rb"]*(1 + b["rtol"])/(b["rt"]*(1 - b["rtol"]) + b["rb"]*(1 + b["rtol"]))
    nom = b["ref"][1]*b["rb"]/(b["rt"] + b["rb"])
    return lo - b["vos"], nom, hi + b["vos"] + b["hys"][1]/2


def uvk_band():
    """UVK falling trip (min, nom, max) and rising release max at the cell terminal, V [C]. Round 9: own TLV3012B."""
    b, u = BST2, UVK
    k_lo = 1 + u["r_t"]*(1 - u["rtol"])/(u["r_b"]*(1 + u["rtol"]))
    k_hi = 1 + u["r_t"]*(1 + u["rtol"])/(u["r_b"]*(1 - u["rtol"]))
    k = 1 + u["r_t"]/u["r_b"]
    fall_lo = (b["ref"][0] - b["vos"] - b["hys"][1]/2)*k_lo
    fall_hi = (b["ref"][2] + b["vos"] - b["hys"][0]/2)*k_hi
    rel_hi = (b["ref"][2] + b["vos"] + b["hys"][1]/2)*k_hi
    return fall_lo, b["ref"][1]*k, fall_hi, rel_hi, k


def uvk_tau():
    u = UVK
    r = u["r_t"]*u["r_b"]/(u["r_t"] + u["r_b"])
    return r*u["c"]*(1 - u["ctol"]), r*u["c"]*(1 + u["ctol"])


def vb_min():
    """Lowest reservoir voltage while the IC can still hold FET1 on (cell at VDL min) less the reservoir's own draw
    (<= 25 uA x 1 k) [C/E]."""
    return IC["vdl"][0] - 25e-6*BST2["r_bs"]


def chain_t(vb=None):
    """Round 9: comparator output falls -> chain FET off (t_open) -> T rises through R_T to vgs_k (Q_K specified on) ->
    FET1 gate discharged (t_gate) [C/S/E]. vb = the reservoir voltage (default: the lowest, vb_min)."""
    k = KC
    vb = vb_min() if vb is None else vb
    tau = k["r_t"]*(1 + k["r_ttol"])*k["c_t"]
    v0 = k["vf_t"]
    return k["t_open"] + tau*math.log((vb - v0)/(vb - k["vgs_k"])) + BST2["t_gate"]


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
    tpd = BST2["tpd_s"] if od >= 0.100 else BST2["tpd_e"]
    return t_f + tpd + chain_t()


def ut_tw():
    """Round 9 hold-off tw (min, max), s: Q-bar (V_B1 - 0.1 .. V_B1) charges C_H through R_H to the hold comparator's rising
    threshold; C_H insulation (50 MOhm) as a Thevenin load; V_B1 from vb_min to VCU max [C/S/E]."""
    h, b = HOLD, BST2
    thr_lo = b["ref"][0] - b["vos"] + b["hys"][0]/2
    thr_hi = b["ref"][2] + b["vos"] + b["hys"][1]/2
    out = []
    for r, c, v, thr in ((h["r"]*(1 - h["rtol"]), h["c"][0], IC["vcu"][2], thr_lo),
                         (h["r"]*(1 + h["rtol"]), h["c"][1], vb_min() - h["voh_drop"], thr_hi)):
        cases = []
        for rir in (INF, h["r_ir"]):
            vv = v if rir == INF else v*rir/(r + rir)
            rr = r if rir == INF else r*rir/(r + rir)
            cases.append(rr*c*math.log(vv/(vv - thr)) if vv > thr else INF)
        out.append(cases)
    return min(out[0]), max(out[1])


def hold_capture():
    """Edge-capture margin [C/E]: G1 falls by >= the cell voltage minus Q_K VDS; coupled through 1 nF into 100 k || clamp
    (tau 100 us); with a fall time <= 2 us (R_DO 2.2 k x FET1 Ciss <= 1 nF [E]) the CLR node falls by >= 98 % of the swing.
    Returns (min CLR undershoot below V_B1 needed, min swing available) at the lowest V_B1."""
    vb = vb_min()
    need = vb - 0.7                   # AUP1G74 CLR VIL 0.7 V (VCC 2.3-2.7 V row, used down to vb_min) [S/E]
    tau, tf = 100e3*1e-9, 2.2e3*1e-9
    att = (tau/tf)*(1 - math.exp(-tf/tau))
    have = IC["vdl"][0]*att
    return need, have


# --------------------------------------------------------------- LOT (round 8): low-trip channel on R3, same kill chain.
# Lead Q-L2 ruling (7b): the 1.5-5 Ohm pack-region band must be held off in a bounded time. LOT compares the filtered pack
# current against the cell terminal voltage (a resistance threshold R_th = G R3 / k), with a lower-R_th (session) channel
# that is always armed and a high-R_th (idle) channel that is gated off only while a discharge is granted.
# Round 9 (ruling 3): the TLV7034 quad is replaced by two TLV7031 (LOT-S on V_B1, LOT-I on V_B2) so no package or supply is
# shared with BST2 or UVK, and the AUP1G08 idle gate and diode-OR are replaced by a bypass FET across LOT-I's chain FET:
#   VINI -> R_D 100 k 1 % -> C_D 1.0 uF X7R (tau_D) -> LPV821 U_A (V_B1; non-inverting, G = 1 + R_F 1.00 M / R_G 10.0 k).
#   String from cell+ Kelvin to VSS: R_T (top) / R_M / R_B 100 k, 0.1 % 25 ppm/K, total ~3.0 M; C_K 100 nF C0G at the
#   session tap. LOT-S (V_B1): IN+ = session tap, IN- = U_A out; LOT-I (V_B2): IN+ = idle tap, IN- = U_A out. 'OK = high'.
#   IDLE_SEL: R_G2 470 k (round 9: was 220 k; re-arm >= 2 x decay) to V_B2, C_G 22 uF X7R; Q_INV DMN2041L-7 (gate = G_D via 10 k / 100 k) dumps it through 22 Ohm
#   while a discharge is granted. Q_INV2 DMG1012T (gate = IDLE_SEL) holds BYP low; BYP has 10 M to V_B2 and drives Q_BY
#   (DMG1012T, across Q_LOTI). Idle: IDLE_SEL high -> BYP low -> Q_BY off -> LOT-I armed. Discharge granted: IDLE_SEL low ->
#   BYP high -> LOT-I bypassed. G_D missing / low -> idle armed (most sensitive). Q_BY stuck on = idle channel lost (latent,
#   session channel remains; covered by bench/production test B-S2).
#   U_A out also -> 10 k / 100 nF -> ADS1115 AIN1 as I_PACK (firmware FW-LOT only, never a permit or a trip).# LPV821 SNOSD36A (Dec 2017) [S]: VS 1.7-3.6 V (abs max 4.0 V); VOS +-10 uV max; IQ 650 nA typ / 790 nA max (25 C); GBW 8 kHz;
#   SR 3.3 V/ms; RRIO; differential input abs max +-0.3 V. Over-temperature IQ not published: x1.5 [E]. Second source: H-LOT-SRC.
# SN74AUP1G08 (SCES502) [S]: VCC 0.8-3.6 V (abs 4.6 V); VIH 1.6 V / VIL 0.7 V (VCC 2.3-2.7 V), 2.0 / 0.9 V (3.0-3.6 V);
#   ICC 0.9 uA max (-40..85 C); II +-0.5 uA max. Between 2.7 and 3.0 V the model uses VIH 2.0 V and VIL 0.7 V (outer rows);
#   below 2.3 V (only under UVK) VIH 1.6 V is kept as the bound [E].
# Resistor tolerance: 0.1 % + 25 ppm/K x 25 K = 0.1625 % per resistor (string and gain) [S class / C].
LOT = dict(g=1 + 1.00e6/10.0e3, gtol=2*0.001625*(1.00e6/10.0e3)/(1 + 1.00e6/10.0e3), vos_a=10e-6, iq_a=0.79e-6*1.5,
           iq_a_typ=0.65e-6, r_d=100e3, rdtol=0.01, c_d=1.0e-6, cdtol=(0.75, 1.25), rtol=0.001625, t_amp=2.0e-3,
           margin_ft=1.15, r_b=100e3, r_tot=3.0e6, c_k=100e-9, rth_idle=100.0, ib_c=10e-12, od=1.05,
           r_g2=470e3, c_g=(22e-6*0.9*0.85*0.60, 22e-6*1.1*1.05), r_s=22.0, rds_inv=0.10, vil_lo=0.7,
           i_sel_leak=1e-6 + 1e-6,       # Q_INV IDSS (1 uA at 20 V) + Q_INV2 IGSS (1 uA bound) [S class]; + C_G leakage below
           vth_lo=0.5, vth_hi=1.0, r_byp=10e6, c_byp=100e-12)   # DMG1012T VGS(th) [S]; BYP node C (Q_BY Ciss + stray) [E]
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
    """IDLE_SEL / BYP timing (round 9) [C/E]: t_dis = G_D high -> IDLE_SEL below Q_INV2 Vth min -> BYP above Q_BY Vth max
    (LOT-I bypassed); re-arm (min, max) after G_D falls = IDLE_SEL rising to Q_INV2 Vth (min 0.5 V earliest, 1.0 V latest);
    the static IDLE_SEL level at the lowest V_B2 and its margin over Vth max."""
    l = LOT
    vb_hi = VF*FB_HI
    vb_lo = vb_min()
    leak = l["i_sel_leak"] + vb_hi/(500.0/l["c_g"][1])
    t_dump = (l["r_s"] + l["rds_inv"])*l["c_g"][1]*math.log(vb_hi/l["vth_lo"])
    t_byp = l["r_byp"]*l["c_byp"]*math.log(vb_lo/(vb_lo - l["vth_hi"]))
    t_min = l["r_g2"]*0.99*l["c_g"][0]*math.log(vb_hi/(vb_hi - l["vth_lo"]))
    t_max, vmarg = 0.0, INF
    for j in range(0, 101):
        vb = vb_lo + j*(vb_hi - vb_lo)/100
        vf = vb - leak*l["r_g2"]*1.01
        vmarg = min(vmarg, vf - l["vth_hi"])
        t_max = max(t_max, l["r_g2"]*1.01*l["c_g"][1]*math.log(vf/(vf - l["vth_hi"])) if vf > l["vth_hi"] else INF)
    return dict(t_dis=t_dump + t_byp, t_dump=t_dump, t_byp=t_byp, t_min=t_min, t_max=t_max, vmarg=vmarg, leak=leak)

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
    """Cell-side standing draw added by LOT in the idle state, A [S/C]: U_A IQ + string + Q_INV IDSS + Q_INV2 IGSS + C_G
    insulation (R_G2 carries only those leakages when idle) + BYP 10 M (Q_INV2 on in idle). The two TLV7031 are in prot_leak."""
    l = LOT
    if typ:
        return l["iq_a_typ"] + 3.41/l["r_tot"] + 3.41/l["r_byp"] + 0.1e-6
    return l["iq_a"] + 3.8/(l["r_tot"]*0.99) + l["i_sel_leak"] + 3.8/(500.0/l["c_g"][1]) + 3.8/(l["r_byp"]*0.99)


def prot_leak(typ=False):
    """Cell-side standing draw of the round-9 kill chain + LOT, A, at <= 3.8 V [S/C]: BST2, UVK and hold TLV3012B; LOT-S and
    LOT-I TLV7031; BST2 REF and UVK dividers; R_T1/R_T2 (chain closed, T at VF(BAT54C)); five chain-FET gate pull-downs (10 M);
    AUP1G74; Q_K1/Q_K2 IDSS; LOT front end."""
    b, u, k = BST2, UVK, KC
    iq = 3*(b["iq25"] if typ else b["iqt"]) + 2*(CMP7["icc_typ"] if typ else CMP7["icc"])
    div = b["ref"][1]/(b["rt"] + b["rb"]) + 3.8/(u["r_t"] + u["r_b"])
    rt = 2*(3.8 - (0.15 if typ else 0.0))/(k["r_t"]*(1 - k["r_ttol"]))
    pd = 5*3.8/(k["r_pd"]*0.99)
    ff = 0.1e-6 if typ else HOLD["icc_ff"]
    return iq + div + rt + pd + ff + (0.0 if typ else 2*b["qk_idss"]) + lot_leak(typ)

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
T_REGRANT = 0.250                           # s: placeholder; reassigned after the permit model = t_on max (perm_bounds) + consumer restart 50 ms [C/E/U]
T_OBS = 0.100                               # s: round 9 (F6): stop CHG_CMD -> G_C low observed on U150 P0.5 (t_off + one I2C read) before the 2 s rest [E design]
DUTY_CHG = (T_REST - T_RESTLEN - T_OBS - T_REGRANT)/T_REST
N_SETTLE = 3                                # 'full': N consecutive qualified rest readings spanning (N-1) x T_REST >= 60 s [ruling F6]
SETTLE_RES = 2*LSB                          # V: one-sided rise read error (CELL+ and CELL- each +-1 LSB local DNL/INL) [S/C]
SETTLE_DV = 0.0030                          # V: accepted rise over the N-reading span [E design]
T_SLIP = T_REST                             # s: one missed rest (wake-free block: urgent RX, error) delays any declaration <= one cadence [E rule]
T_HANDOFF = 2.0                             # s: discharge-end / BT1-READY -> store /CE low, break-before-make [E rule]
D_PRE = 0.02                                # dark RX allowance below V5 (urgent RX), FW-4 split [E rule]
T_DWELL, T_XC = 2.3, 10.0                   # contract HU14 admission <= 2.3 s, HU retry cadence <= 10 s [S contract]


def settle_gap(c, r):
    """Largest (float - OCV) at which the CV taper can still pass the settled test with the read error against us [C]."""
    span = (N_SETTLE - 1)*(T_REST - T_RESTLEN - T_OBS - T_REGRANT)
    return (SETTLE_DV + SETTLE_RES)*c*(r + R_PATH_CHG)/span


def i_settle(c):
    """Charge current that would raise the OCV by DV + RES over the qualified span [C]."""
    return (SETTLE_DV + SETTLE_RES)*c/((N_SETTLE - 1)*(T_REST - T_RESTLEN - T_OBS - T_REGRANT))

def discharge(c, esr, v0, v_stop, p, dt=0.25, tmax=7200, eta=ETA_SB, burst=True, xv=0.0, pfun=None):
    """Constant-power discharge: ideal C + cell ESR + path R(V) + an optional series diode drop xv. p is the converter
    input power. Firmware senses the cell terminal (Kelvin, ahead of the fuse) and stops on the burst minimum
    (ADC min-hold over each 200 ms window [E FW-LOW]): v - i*esr - (burst step)*esr <= v_stop.
    pfun(t), if given, overrides p over time (round 9: BT1 refill trajectory).
    Returns (t_s, ocv_end, i_end, collapsed)."""
    v, t, i = v0, 0.0, 0.0
    if p <= 0:
        return tmax, v, 0.0, False
    while t < tmax:
        if pfun is not None:
            p = pfun(t)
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


# Round 9 (F5): full BT1 debit per session at the true limits. BT1 is outside the store permits and may refill from its true
# READY floor (2.292 V, power-architecture.md) to the charger target upper limit 2.55 V during a session; that energy is drawn
# through the throttled line branch, i.e. from the store, with no line credit [C]. Refill count: at most ONE per session --
# a second READY loss inside one session ends the store session (FW-5, unchanged), so a second refill cannot be drawn from the
# store. The refill is applied as a power trajectory (TPS61094 ICHG max at 2.55 V) placed anywhere in the session (30 s scan),
# not as a time debit, and the minimum runtime is taken.
BT1_V_LO_READY = 2.292
T_RAMP, N_RAMP = 1.0, 2                    # s backlight ramp to the store cap at admission, transitions per session [UX >= 1 s ramp]


def bt1_debit_j(eta=ETA_SB):
    """Cell energy (J) for one full BT1 refill 2.292 -> 2.55 V at C max, through eta_BT1 and the store converter [C]."""
    return 0.5*BT1_F*(BT1_V_MAX**2 - BT1_V_LO_READY**2)/ETA_BT1/eta


def p_bt1(eta=ETA_SB):
    """Cell-side power of a BT1 refill at ICHG max and 2.55 V [C]."""
    return BT1_V_MAX*BT1_I_MAX/ETA_BT1/eta


def ramp_j(led, eta=ETA_SB):
    """Cell energy of N_RAMP backlight ramps from 400 cd/m2 down to the store cap, each <= T_RAMP (upper bound: full 400 for
    the whole ramp) [C]."""
    return N_RAMP*max(0.0, LED_400_W - led)*T_RAMP/eta


_MUST = {}


def must_t(room, eta=ETA_SB, led=None, vf=VF, step=30.0):
    """Must seconds at a room (EOL, no rise credit) [C]: minimum over refill start times t0 (step s) of the discharge with the
    BT1 refill power added for t_b, minus the admission/transition ramp debit. Returns (t, score, worst t0)."""
    led = LED_STORE_W if led is None else led
    key = (room, eta, led, vf, step)
    if key in _MUST:
        return _MUST[key]
    s = score(["HSH1840"], vf, room, "eol", ACT, 1.232, led=led, eta=eta)
    pb = p_bt1(eta)
    t_b = bt1_debit_j(eta)/pb
    v0 = vf*FB_LO - RELAX - settle_gap(s["c"], s["r"])
    vstop = stop_hi(v_res(["HSH1840"], vf))
    worst, w0 = INF, None
    t0 = 0.0
    while t0 <= s["t"]:
        tt, _, _, _ = discharge(s["c"], s["r"], v0, vstop, s["p"], eta=eta,
                                pfun=lambda t, t0=t0: s["p"] + (pb if t0 <= t < t0 + t_b else 0.0))
        if tt < worst:
            worst, w0 = tt, t0
        t0 += step
    out = (worst - ramp_j(led, eta)/s["p"], s, w0)
    _MUST[key] = out
    return out


def must_t_debit(room, eta=ETA_SB, led=None, vf=VF):
    """Round-8 method (time debit at the session's mean power), kept for comparison [C]."""
    s = score(["HSH1840"], vf, room, "eol", ACT, 1.232, led=led, eta=eta)
    return s["t"] - bt1_debit_j(eta)/s["p"]


def store_cap(eta=0.80, step=5):
    """Highest store backlight cap (from 300 cd/m2 in 5 cd/m2 steps) that keeps the Must >= 15 min + 60 s at 15 and 25 C
    rooms at eta (F5 smallest fix: UX allows a lower ceiling on store power; UX pre-accepted down to 250) [C]."""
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


R_CE = 4.7e3*0.99                             # round 9: /CE pull-up to V_PRE, 1 % (sinks through Q_CE1 + Q_CE2 while charging) [E design]
I_CE = V_PRE_HI/R_CE


def i_branch(i_chg, vbr):
    return V_PRE_HI*(i_chg + I_CE)/(ETA_PRE*vbr) + IQ_IN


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
    return min(I_SET[0], max(0.0, (ia - IQ_IN)*ETA_PRE*V_BR_DPM/V_PRE_HI - I_CE))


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
T_REENTRY = BT1_F*(2.420 - BT1_V_LO_READY)/BT1_I + T_DWELL + T_XC   # round 9 (F5/F6): one BT1 READY loss from the true floor 2.292 V and re-admission (HU4 -> HU3) [C/S]
T_BT1_TAIL = BT1_F*(BT1_V_MAX - BT1_V_LO_READY)/BT1_I   # round 9: 2.292 -> 2.55 V; round 8 (F7): BT1 keeps charging after READY (or after a session) up to 2.500 V: worst 2.338 -> 2.500 V at ICHG min, C max; the store charge sees HOLDCHG for this long [C]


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
        f_on = (dt - _ov(t, t + dt, -1e9, T_HANDOFF + T_REGRANT) - _ov(t, t + dt, next_rest - T_RESTLEN - T_OBS, next_rest)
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
# --------------------------------------------------------------- 3V3 / V_BR / cell-side adds (rev 10; round 9 permits)
P_3V3_ITEMS = [
    ("TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max", 3.3*2*0.9e-6, "S SLVSE13J"),
    ("NTC divider, worst at 70 C (10 k + NTC)", None, "C"),
    ("NTC threshold string 200 k", 3.3**2/200e3, "E design"),
    ("NTC_OK pull-up 100 k (worst: output low, out of window)", 3.3**2/100e3, "E design"),
    ("G_C / G_D grant pull-down 10 k (one grant high at a time; the other is low)", 3.3**2/10e3, "E design"),
    ("Permit logic quiescent (round 9): 2 x TLV3011B 5 uA + 2 x TPS3831G33 0.5 uA + 12 x AUP 0.9 uA + 2 x REF divider 12.6 uA",
     3.3*(2*5e-6 + 2*0.5e-6 + 12*0.9e-6 + 2*12.6e-6), "S/C"),
    ("N_X pull-ups 1 M x 2 (N low while PE2_X high)", 2*3.3**2/1e6, "E design"),
    ("NP_X pull-up 100 k, requesting direction (TLV3011B output low)", 3.3**2/100e3, "E design"),
    ("Dead-time R_d 100 k from V_SYS into the requesting NP_X (Dn clamped by BAT54)", 3.3**2/100e3, "E design"),
    ("Q_CE1 / Q_CE2 gate networks 10 k + 100 k, while charging (G_C and PE2_C high)", 2*3.3**2/110e3, "E design"),
    ("Q_INV gate network 10 k + 100 k, in a session (G_D high; exclusive with charging)", 3.3**2/110e3, "E design"),
    ("WDO_rx pull-down 1 M at stub B (WDO high = not asserted)", 3.3**2/1e6, "E design"),
    ("Permit pumps while toggling: 2 x (C_c 47 nF x 3.3 V x 50 Hz + HB filter 10 nF x 3.3 V x 100 Hz)", 3.3*2*(47e-9*3.3*50 + 10e-9*3.3*100), "C"),
    ("BQ25173 STAT pull-up 330 k (STAT low at float), read on ADS1115 AIN2", 3.3**2/330e3, "E design; STAT leakage 1 uA max -> 0.33 V drop [S]"),
    ("BQ25173 /PG pull-up 100 k (/PG low = input good), read on ADS1115 AIN3", 3.3**2/100e3, "E design"),
    ("ADS1115 (0x49), single-shot at 4 Hz x 4 channels, average", 3.3*5e-6, "E: 150 uA x ~1.3 % active; 2 uA power-down max [S SBAS444]"),
]
P_VBR_ITEMS = [
    ("BLOCK pull-up 100 k to V_BR (pulled low by Q_EN1 + (Q_EN2 || Q_EN3) while a grant is high)", 3.3**2/100e3, "E design"),
    ("BQ25173 /CE pull-up 4.7 k to V_PRE (Q_CE1 + Q_CE2 low while charging), at V_BR via eta_PRE", V_PRE_HI**2/R_CE/ETA_PRE, "E design"),
]
BST2_LEAK = prot_leak(typ=False)   # incl. LOT (round 7b)
SPLIT_LEAK = 3.4e-6   # round 9 (F8): unpowered 3V3 -> PACK+ (ADS1115 AIN0, 1 M/1 M) and CELL+_S dividers each up to 1.7 uA into the input clamps [C/E]
LEAK_ON = IC["i_ope"] + 0.8e-6 + PORT["isd25"] + 0.6e-6 + 3*1.7e-6 + SPLIT_LEAK + BST2_LEAK   # round 9: + split-rail clamp leakage; IC + BQ25173 IQ_OUT max + port ISD max 25 C + TPS63802 ISD [S] + 3 sense dividers (CELL+, CELL-, PACK+ round 8) [E] + kill chain + LOT
LEAK_OD = IC["i_od"] + 1.7e-6 + BST2_LEAK              # after a UV trip (DO off): IC + the cell- sense divider + BST2 (across the cell) [S/E]


def prices():
    try:
        return json.load(open(os.path.join(HERE, "store_prices.json")))
    except Exception:
        return None


# =============================================================== output
def fm(s):
    return "∞" if s == INF else f"{s/60:.1f}"


# --------------------------------------------------------------- Store permits (round 9: fail-off by topology, ruling 1/2).
# The store owns the charge (C) and discharge (D) permits. Each direction X in {C, D} is built from its OWN packages
# (no package holds logic for both grants); V_SYS (3V3) is the only rail that powers any permit or consumer-enable gate.
#   RESET_X: TPS3831G33 (push-pull, valid output from VDD 0.6 V, VIT- 3.003/3.08/3.126 V, td 120-350 ms, MR to V_SYS) on V_SYS.
#   PE2_X = RESET_X AND WDO_rx (SN74AUP1G08). WDO_rx = TPS3430 WDO (#10 stub B; TPS3430 VDD and its WDO pull-up on V_SYS),
#     1 M pull-down at the receiver (shared, 1 part).
#   HB_X (GPIO55 = CHG_CMD, GPIO54 = DISCH_CMD; 100 k pad pull-down) -> R_s 10 k / C_f 10 nF C0G -> SN74AUP2G17 gate A
#     (Schmitt) -> R_p 1 k -> C_c 47 nF C0G (blocks DC) -> BAT54S (clamp to GND, transfer) -> V_s = C_s 470 nF C0G || R_b 470 k.
#   U_PX TLV3011B (open drain, POR/undervoltage output Hi-Z = idle): IN- = V_s, IN+ = REF x 0.606 (39.2 k / 60.4 k 0.1 %),
#     R_h 2.0 M from NP_X to IN+; NP_X 100 k pull-up to V_SYS (high = idle). SN74AUP1G14 -> P_X (high = requesting).
#   Clear on reset: DMN63D8LDW (dual) Q_PEI (gate PE2_X) pulls N_X low; N_X 1 M to V_SYS drives Q_SR, which empties C_s
#     through R_SR 1 k. PE2_X low -> C_s held at 0 V for the whole reset (>= 120 ms): every grant after a reset, brownout or
#     WDO needs >= n_rej + 1 NEW heartbeat edges after release (fresh request in hardware, independent of firmware).
#   Dead time: R_d 100 k 1 % from V_SYS to Dn_X, C_d 470 nF X7R to GND, BAT54 (anode Dn_X, cathode NP_X) empties it while X
#     requests -> SN74AUP2G17 gate B -> DD_X (high = X idle for >= t_dead).
#   Arm latch SN74AUP1G74: CLK = P_X (rising), D = DD_Y, PRE = V_SYS, CLR = CL_X = PE2_X AND NP_Y (SN74AUP1G08).
#   Grant G_X = Q_X AND P_X AND PE2_X (SN74AUP1G11), 10 k pull-down.
# Consumers (each with a pull to OFF; each gate driven only from V_SYS logic that RESET_X holds low):
#   /CE: R_CU 4.7 k to V_PRE (OFF = high); low only through Q_CE1 (gate G_C via 10 k, 100 k pull-down) in series with Q_CE2
#     (gate PE2_C via 10 k, 100 k pull-down). Interlock: Q_IL1 (gate G_D) clamps Q_CE1's gate; Q_IL2 (gate P_D) clamps
#     Q_CE2's gate. Packages (DMN63D8LDW): A = {Q_CE1, Q_IL1}, B = {Q_CE2, Q_IL2}.
#   BLOCK (Q_OV gate, OFF = high): 100 k to V_BR; low only through Q_EN1 (NTC_OK) in series with (Q_EN2 (G_C) || Q_EN3 (G_D)).
#   U_P TPS22950 ON = G_D (10 k pull-down); TPS63802 EN = G_D (same net).
# Sources: TI SN74AUP1G17/2G17 SCES579J; SN74AUP1G74 SCES601; SN74AUP1G08 SCES502; SN74AUP1G11 SCES581; SN74AUP1G14 SCES570;
#   TLV3011B/3012B SBOS300C (Apr 2023) 9.4.5; TPS3831 SBVS193D (Jul 2015) 7.5/7.6; TPS3430 SBVS366A (Oct 2021) 6.5/6.6;
#   TPS22950 SLVSFJ2B; TPS63802 SLVSEU9D; BQ25173 SLUSDY6 /CE, STAT, /PG; Diodes DMN63D8LDW (VGS(th) 0.8-1.5 V at 250 uA,
#   Ciss 22 pF, IDSS 1 uA); onsemi BAT54 Rev. 3 (Sep 2017).
PERM = dict(
    vsys=(3.003, 3.6),            # V_SYS while PE2 can be high: TPS3831G33 VIT- min [S] .. AUP 3.6 V row limit [design]
    voh_drop=0.10,                # AUP VOH >= VCC - 0.1 V at |IOH| <= 20 uA [S]
    vf=(0.0, 0.37),               # BAT54 VF: 0 (conservative for the high case) .. 320 mV at 1 mA, 25 C + 2 mV/K to 0 C [S/E]
    cc=47e-9, cs=470e-9, ctol=0.05,   # C0G +-5 % [S class]
    rb=470e3, rtol=0.01,
    r1=39.2e3, r2=60.4e3, r_tol=0.001, rh=2.0e6, rpu=100e3,
    period=(0.016, 0.020),        # HB full period (two toggles) [firmware rule FW-HB1]
    rs=10e3, cf=10e-9, cf_tol=0.05,
    vtp_ratio=(1.88/3.6, 2.29/3.0),   # AUP Schmitt VT+ / VCC over the 3 V row (VCC 3.0-3.6; V_SYS >= 3.003 V while PE2 high) [S]
    vtm_ratio=(0.88/3.6, 1.24/3.0),   # VT- / VCC [S]
    rd=100e3, cd=470e-9, cd_tol=(0.75, 1.10),   # X7R incl. DC bias and ageing [E]
    tpd_cmp=13.5e-6,              # TLV3011 tPD at 10 mV overdrive (typ, 25 C) [S typ] -- bounded as [E] x 2
    t_pu=5e-6,                    # NP_X rise through 100 k into <= 20 pF to the AUP1G14 VT+ (100 k x 20 pF x ln 4) [C/E]
    tpd_log=6.2e-9*4,             # AUP gate tpd max at 3.3 V x 4 stages [S]
    ioff=0.6e-6, r_pd=10e3,       # AUP Ioff max (-40..85) [S]; grant pull-down
    sv_vit=(3.003, 3.126), sv_hys=0.031, sv_td=(0.120, 0.350), sv_tr=50e-6, sv_vpor=0.6,
    wd_twdu=(1.36, 1.84), wd_trst=(0.170, 0.230), wd_vpor=0.8,
    r_ins=10e9,                   # C0G C_c insulation resistance bound (>= 10 GOhm) [S class]
    t_stale=0.2,                  # firmware input-freshness bound [FW-HB3]
    vsys_undef=0.8,               # AUP specified from VCC 0.8 V; below it the output may follow V_SYS [S]
    r_n=1e6, c_n=27e-12, vth_sr=(0.8, 1.5), r_sr=1e3, rds_sr=10.0,   # N_X pull-up, N node C (Ciss 22 pF + stray), DMN63D8LDW
    fet_vth=(0.8, 1.5), fet_i_vth=250e-6,                              # DMN63D8LDW VGS(th) at 250 uA [S]
    r_cu=4.7e3, ce_vih=1.3, ce_vil=0.4, ce_rpd=1e6,                    # /CE: pull-up, BQ25173 VIH/VIL, internal pull-down (>= 1 M [E])
)
# Consumers: (name, stop time after its enable falls, label, VIL, VIH, pull to OFF and gating)
PERM_CONS = [
    ("BQ25173 /CE (Q_CE1 = G_C in series with Q_CE2 = PE2_C; 4.7 k pull-up to V_PRE)", 1e-3 + 5e-6,
     "FET gate 10 k x 22 pF (0.5 us); /CE rise 4.7 k x 40 pF x ln 10 = 0.4 us [C]; charge stop after /CE high not specified [U]: 1 ms [E; B-PM]",
     0.4, 1.3, "4.7 k pull-up to V_PRE = OFF; both gates 100 k to GND; RESET_C via G_C and PE2_C"),
    ("Q_EN2 / Q_EN3 in the BLOCK chain (G_C / G_D)", 1e-3, "BLOCK rises via 100 k x Q_OV Ciss <= 2 nF, ln 10 = 0.46 ms [C]; bound 1 ms [E]",
     0.5, 2.5, "100 k pull-up to V_BR = OFF; gates from G_C / G_D (10 k pull-downs)"),
    ("U_P TPS22950 ON = G_D (10 k pull-down)", 1e-3, "tOFF 15 us + tFALL 120 us typ at 3.3 V [S typ]; bound 1 ms [E; B-PM]",
     0.35, 1.0, "10 k pull-down = OFF; RESET_D via G_D"),
    ("TPS63802 EN = G_D (same net)", 1e-3, "EN falling 0.97-1.03 V [S SLVSEU9D]; shutdown delay not specified [U]: 1 ms [E; B-PM]",
     0.97, 1.13, "10 k pull-down = OFF; RESET_D via G_D"),
]


def perm_thr():
    """TLV3011B thresholds on V_s: (rise_min, rise_max, fall_min, fall_max), V [S/C]. Output high (idle) = V_SYS via the
    100 k pull-up, so the feedback source is R_h + R_pu; output low ~ 0 V."""
    p = PERM
    out = {}
    for case in ("lo", "hi"):
        ref = BST2["ref"][0] if case == "lo" else BST2["ref"][2]
        f = -1 if case == "lo" else 1
        r1 = p["r1"]*(1 - f*p["r_tol"]); r2 = p["r2"]*(1 + f*p["r_tol"])
        vth0 = ref*r2/(r1 + r2); rth = r1*r2/(r1 + r2)
        vs = p["vsys"][0] if case == "lo" else p["vsys"][1]
        rf = p["rh"] + p["rpu"]
        up = (vth0/rth + vs/rf)/(1/rth + 1/rf)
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
    n_rej = 0                                   # edges with no bleed at all (worst) that stay below the lowest rising threshold
    while va*(1 - (1 - a)**(n_rej + 1)) < rmin:
        n_rej += 1
    _, _, tau_n, per_s = perm_pump("slow")
    t_cmp = 2*p["tpd_cmp"] + p["t_pu"]
    t_on = n_on*per_s + t_cmp + p["tpd_log"]
    t_off = tau_x*math.log(vss_max/fmin) + 2*p["tpd_cmp"] + p["tpd_log"]
    gap_ok = tau_n*math.log(vss_min/fmax)       # longest gap after an edge with no fall, at the steady minimum
    v_stuck = p["vsys"][1]*p["rb"]*(1 + p["rtol"])/p["r_ins"]     # HB stuck high: only C_c insulation feeds V_s
    t_pass = p["rs"]*(1 - p["rtol"])*p["cf"]*(1 - p["cf_tol"])*math.log(1/(1 - p["vtp_ratio"][0]))
    # dead time: Dn from v0 (0 .. VF BAT54) toward V_SYS through R_d to the Schmitt VT+ [C]
    t_dead_min = min(p["rd"]*(1 - p["rtol"])*p["cd"]*p["cd_tol"][0]*math.log((v - p["vf"][1])/(v - p["vtp_ratio"][0]*v))
                     for v in p["vsys"])
    t_dead_max = max(p["rd"]*(1 + p["rtol"])*p["cd"]*p["cd_tol"][1]*math.log(v/(v - p["vtp_ratio"][1]*v)) for v in p["vsys"])
    # clear on reset: N rises to Q_SR Vth max, then C_s from vss_max to 1 % through R_SR + RDS [C/E]
    vlo = p["vsys"][0]
    t_n = p["r_n"]*p["c_n"]*math.log(vlo/(vlo - p["vth_sr"][1]))
    t_clear = t_n + (p["r_sr"]*1.01 + p["rds_sr"])*p["cs"]*(1 + p["ctol"])*math.log(100.0)
    v_clear = vss_max*0.01
    n_fresh = 0                                 # edges after release needed from v_clear (fast corner, no bleed)
    v = v_clear
    while v <= rmin:
        v = v*(1 - a) + a*va
        n_fresh += 1
    pe2_low_min = min(p["sv_td"][0], p["wd_trst"][0])
    cons_max = max(c[1] for c in PERM_CONS)
    bbm = t_dead_min - p["tpd_log"] - cons_max
    # /CE with V_SYS collapsed below the FET Vth min: each FET passes <= fet_i_vth, so /CE >= V_PRE_LO - I x R_CU [C]
    ce_unpowered = V_PRE_LO - p["fet_i_vth"]*p["r_cu"]*1.01
    ce_rpd = V_PRE_LO*p["ce_rpd"]/(p["ce_rpd"] + p["r_cu"]*1.01)
    return dict(thr=(rmin, rmax, fmin, fmax), n_on=n_on, vss=(vss_min, vss_max), n_rej=n_rej, t_on=t_on, t_off=t_off,
                gap_ok=gap_ok, v_stuck=v_stuck, t_pass=t_pass, t_dead=(t_dead_min, t_dead_max), cons_max=cons_max, bbm=bbm,
                v_rej=va*(1 - (1 - a)**n_rej), t_clear=t_clear, v_clear=v_clear, n_fresh=n_fresh, pe2_low_min=pe2_low_min,
                t_n=t_n, ce_unpowered=ce_unpowered, ce_rpd=ce_rpd, t_cmp=t_cmp)


# Round 9 (F6): the re-grant after each rest is the permit's own t_on max + consumer restart (TPS61023 start + BQ25173 soft
# start, 50 ms [E/U]).
T_REGRANT = perm_bounds()["t_on"] + 0.050
DUTY_CHG = (T_REST - T_RESTLEN - T_OBS - T_REGRANT)/T_REST
# Round 9 (F5): the store backlight cap is the largest 5 cd/m2 step <= 300 that passes the Must (trajectory method, ramps)
# at eta 0.80 [C]. UX pre-accepted a re-derivation down to 250 cd/m2.
_cap = store_cap(0.80)
if _cap[0] is not None:
    LED_STORE_CD, LED_STORE_W = _cap
_MUST.clear()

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
       "(2.292 V, round 9) to 2.55 V can still run during a session and is debited in full from the Must (§3, round 8). ACT+H is the FW-5-failure case.\n")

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
       f"terminal), ACT at 1.232 W, η 0.85, the store backlight cap (round 9: {LED_STORE_CD} cd/m², below), path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no "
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
    pr(f"**BT1 debit (round 9, F5: true limits, trajectory):** BT1 is outside the permits and may refill from its true READY floor "
       f"{BT1_V_LO_READY:.3f} V to the charger target upper limit {BT1_V_MAX:.2f} V during a session: {BT1_F:.1f} F × "
       f"({BT1_V_MAX:.2f}² − {BT1_V_LO_READY:.3f}²)/2 / η_BT1 {ETA_BT1} = {0.5*BT1_F*(BT1_V_MAX**2 - BT1_V_LO_READY**2)/ETA_BT1:.2f} J at "
       f"BT1's charger input, / η = **{bt1_debit_j(0.80):.2f} J at η 0.80, {bt1_debit_j(0.85):.2f} J at η 0.85** of cell energy, no line "
       "credit [C]. **Refill count: one.** A second READY loss inside one session ends the store discharge (FW-5), so a second refill "
       f"is never drawn from the store. **Trajectory, not a time debit:** the refill is applied as added cell power p_BT1 = "
       f"{BT1_V_MAX:.2f} V × ICHG max {BT1_I_MAX*1e3:.0f} mA / η_BT1 / η ({p_bt1(0.80):.3f} W at η 0.80) for t_b = debit / p_BT1 "
       f"({bt1_debit_j(0.80)/p_bt1(0.80):.0f} s), starting at every 30 s step through the session; the **minimum** runtime is scored "
       "(the worst start is late in the session, where the current and the ESR loss are highest). **Admission/transition ramp:** the "
       f"cap is applied at admission and at each transition with a ≥ {T_RAMP:.0f} s ramp; the debit counts {N_RAMP} ramps at full "
       f"400 cd/m² for {T_RAMP:.0f} s each ({ramp_j(LED_STORE_W, 0.80):.2f} J at the cap, η 0.80) [C].\n")
    pr(f"**Must with the full debit, η 0.85 and 0.80 (round 9, F5):** rooms 15 and 25 °C, EOL, no rise credit; pass = ≥ 15 min + 60 s. "
       "'Round 8 method' = the same refill as a time debit at the mean session power, for comparison.\n")
    pr("| Backlight on store power | η | Room °C | min, no refill | **min, refill trajectory + ramps** | worst refill start s | margin s | over +60 s | round 8 method min | pass |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    f6 = {}
    cds = [(300, LED_300_W), (275, led_w_cd(275))]
    if LED_STORE_CD not in (300, 275):
        cds.append((LED_STORE_CD, LED_STORE_W))
    cds.append((250, led_w_cd(250)))
    for cd_, led_ in cds:
        for eta_ in (0.85, 0.80):
            for room in ROOM_MUST:
                tm, s_, w0 = must_t(room, eta_, led_)
                f6[(cd_, eta_, room)] = tm
                pr(f"| {cd_} cd/m² ({led_:.3f} W){' **cap**' if cd_ == LED_STORE_CD else ''} | {eta_:.2f} | {room} | {fm(s_['t'])} | "
                   f"**{fm(tm)}** | {w0:.0f} | {tm - T_REQ:+.0f} | {tm - T_REQ - 60:+.1f} | {fm(must_t_debit(room, eta_, led_))} | "
                   f"{'✓' if tm >= T_REQ + 60 else '✗'} |")
    FW4["f6"] = f6
    m80 = min(f6[(LED_STORE_CD, 0.80, r)] for r in ROOM_MUST) - T_REQ
    m85 = min(f6[(LED_STORE_CD, 0.85, r)] for r in ROOM_MUST) - T_REQ
    FW4["m80"], FW4["m85"] = m80, m85
    pr(f"\n**Store backlight cap (F5 smallest fix):** with the trajectory, the ramps and the true BT1 limits, 275 cd/m² "
       f"{'passes' if min(f6[(275, 0.80, r)] for r in ROOM_MUST) >= T_REQ + 60 else '**misses**'} at η 0.80 "
       f"({min(f6[(275, 0.80, r)] for r in ROOM_MUST) - T_REQ:+.1f} s). `store_cap()` re-derives the cap: **{LED_STORE_CD} cd/m²** "
       f"(the largest 5 cd/m² step that passes at η 0.80 in both rooms), inside UX's pre-accepted range (≥ 250, #9 7721980025; panel "
       f"spec stays ≥ 300). Must at the cap, 15 °C worst room: **η 0.80 {m80:+.1f} s ({m80 - 60:+.1f} s over the +60 s line); "
       f"η 0.85 {m85:+.1f} s**. {'**Flag: the cap is below 250 cd/m².**' if LED_STORE_CD < 250 else 'No flag: the cap is ≥ 250.'} "
       "No 300 cd/m² credit is taken. **B-E1 (release-blocking) has one floor: η ≥ 0.80** over the measured converter-input window; "
       "every runtime and recharge row that depends on η is scored at 0.80 (0.85 is shown as information). If the bench shows η < 0.80, "
       "`store_cap()` is re-run with the measured η before release.\n")
    # settled-float declaration (round 7, F6)
    span = (N_SETTLE - 1)*(T_REST - T_RESTLEN - T_OBS - T_REGRANT)
    pr(f"**'Full' = settled float (round 7, F6):** firmware declares '15 min restored' only when **{N_SETTLE} consecutive qualified rest "
       f"readings** at the {T_REST:.0f} s cadence (spanning {(N_SETTLE - 1)*T_REST:.0f} s ≥ 60 s, {span:.0f} s of charge between the first "
       f"and the last) rose in total ≤ {SETTLE_DV*1e3:.1f} mV, the slowest estimate is ≥ {V_DECL_FULL:.3f} V, **and** BQ25173 STAT reports "
       "VOUT > 98 % VREG (round 8, F7: BQ25173 STAT is open drain: **LOW = VOUT > 98 % VREG**, HIGH (pulled up) = charging, 1 Hz "
       "blink = fault [S SLUSE15]); STAT must read a **steady LOW** over the 1 s before each rest (sampled with /CE low), never blinking. "
       "Read error on the rise: "       f"{SETTLE_RES*1e3:.2f} mV (± 1 LSB per channel, CELL+ and CELL−) [S/C]. A reading is **qualified** only if, over the whole interval "
       "since the previous one (round 9, F4/F6: every bit from a named, fresh source): G_C high on U150 P0.5 and PE2_C high on P0.3 "
       "(charge granted) except the rest itself; /PG LOW (input good) and STAT read on the store ADS1115 (0x49) AIN3/AIN2 at ≥ 4 Hz with "
       "no sample older than 1 s; NTC_OK high (readback bit); no MODE = 1 event; BT1 READY held; G_D low on P0.6 (U_P off). An ADS1115 "
       "or U150 read that fails or is stale is **unknown**: it never grants or credits anything, the reading is unqualified and the run "
       "resets, and a Home Assistant diagnostic is raised. An inhibited charger therefore cannot produce a 'settled' run: a flat reading "
       "with charge blocked is not qualified. A missed or unqualified rest **resets the run** (N readings needed again).\n")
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
    tr_ = be1_trace(c, r, fmin - RELAX - settle_gap(c, r), stop_hi(v_res(H)), p_cell(LED_STORE_W, ACT, 1.232, 0.80), eta=0.80)
    pr(f"**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power {tr_['p_in']:.3f} W constant, output "
       f"{tr_['p_out']:.3f} W at η 0.80 (round 9: the single B-E1 floor; V_BR side: LED {LED_STORE_CD} cd/m² store cap {LED_STORE_W:.3f} W less the throttled line branch); VIN at the pin "
       f"{tr_['vpin_max']:.3f} V at the start → **{tr_['vpin_min']:.3f} V** at the V_RES stop (burst minimum **{tr_['vpin_burst']:.3f} V**); "
       f"input current {tr_['i_min']:.3f}–{tr_['i_max']:.3f} A (+ burst {tr_['i_burst']:.3f} A). B-E1 must show η ≥ 0.80 at "
       f"VIN {tr_['vpin_burst']:.2f}–{tr_['vpin_max']:.2f} V, VOUT {VBR_REG[1]:.2f} V, POUT {tr_['p_out']:.3f}–{tr_['p_out'] + p_step(0.80)*0.80:.3f} W "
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
    pr(f"V_BR → TPS61023 (V_PRE {V_PRE_LO:.3f}–{V_PRE_HI:.3f} V; EN = VBR_OK) → BQ25173 (/CE: 4.7 k pull-up to V_PRE, low only through Q_CE1(G_C) in series with Q_CE2(PE2_C), interlocked off by G_D and P_D: charge only under the §6e grant; no separate /CE GPIO; /CE pull-up current {I_CE*1e3:.2f} mA is in the branch draw) → fuse → cell+; "
       f"return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path {R_PATH_CHG*1e3:.0f} mΩ. Headroom at the float: V_PRE min − float max "
       f"= {V_PRE_LO - fmax:.3f} V ≥ {VSLEEP:.3f} V ({'OK' if V_PRE_LO - fmax >= VSLEEP else 'FAIL'}). Overdischarge restart (DO off, charge "
       f"through the FET1 body diode): V_PRE min − (VDL max + {VF_BODY} V) = {V_PRE_LO - IC['vdl'][2] - VF_BODY:.3f} V ≥ BQ25173 dropout "
       f"(RON × I) {B.RON_CHG*I_SET[2]:.3f} V ({'OK' if V_PRE_LO - IC['vdl'][2] - VF_BODY > B.RON_CHG*I_SET[2] else 'FAIL'}); body-diode "
       f"dissipation ≤ {VF_BODY*I_SET[2]*1e3:.0f} mW until VDL.")
    pr(f"R_ISET {R_ISET/1e3:.2f} kΩ → I_CHG {I_SET[0]*1e3:.0f}/{I_SET[1]*1e3:.0f}/{I_SET[2]*1e3:.0f} mA [C]. Branch draw at the maximum, V_BR "
       f"{V_BR_FREE:.2f} V: {i_branch(I_SET[2], V_BR_FREE):.4f} A vs {i_avail(1.232, rest_dark()):.4f} A available (DK, 1.232 W); the V_BR loop "
       f"limits it where needed. Charge duty {DUTY_CHG*60:.2f}/60 (2 s rest + {T_OBS*1e3:.0f} ms observe per minute for the rest-OCV reading + {T_REGRANT*1e3:.0f} ms permit re-grant).\n")
    pr("| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |\n|---|---|---|---|---|")
    for lab, d in [("DK (contract, 2 % TX)", None)] + [(f"DK-RX D={d:.0%}", d) for d in (0.0, 0.2, 1.0)]:
        for hold in (False, True):
            pr(f"| {lab} | {rest_dark(d):.4f} | {'yes' if hold else 'no'} | {i_chg_guar(1.232, rest_dark(d), hold)*1e3:.0f} | "
               f"{i_chg_guar(1.30, rest_dark(d), hold)*1e3:.0f} |")
    pr("")
    pr("### 5b. Declarations and firmware rules (round 7, F5/F6)\n")
    pb_ = perm_bounds()
    pr(f"- **Rest protocol (round 9, F6):** the charger stops only through the permit (/CE = Q_CE1(G_C) in series with Q_CE2(PE2_C)), "
       f"so a rest is: (1) sample STAT on AIN2 (must be steady LOW over the last 1 s for a 'full' candidate); (2) stop CHG_CMD; (3) "
       f"**observe the consumer off**: G_C low on U150 P0.5 (≤ t_off {pb_['t_off']*1e3:.0f} ms after the last edge; charge continues "
       f"meanwhile and is modelled as charging, not rest) plus one I²C read, budget T_OBS {T_OBS*1e3:.0f} ms after the stop is scheduled "
       f"(the stop is scheduled t_off early, so the observed-off instant starts the rest); (4) rest {T_RESTLEN:.0f} s; (5) read CELL±; "
       f"(6) restart CHG_CMD: the grant needs n_on = {pb_['n_on']} fresh edges (≤ t_on {pb_['t_on']*1e3:.0f} ms), + consumer restart "
       f"50 ms [E/U] = T_REGRANT {T_REGRANT*1e3:.0f} ms. If G_C is not seen low within {pb_['t_off']*1e3 + 100:.0f} ms the rest is "
       f"unqualified (run reset) and a diagnostic is raised. Modelled as charge off for the last {T_RESTLEN + T_OBS:.1f} s of every "
       f"{T_REST:.0f} s interval plus {T_REGRANT*1e3:.0f} ms after it (and {T_REGRANT*1e3:.0f} ms after the handoff): duty "
       f"{DUTY_CHG*60:.2f}/60, integrated exactly; declarations happen only at a reading. The stop ≥ t_off also satisfies FW-HB4, so the "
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
       f"**READY lost** (MODE = 1 or HU13 expiry) → firmware stops CHG_CMD at once (store /CE high ≤ T_OFF, so BT1 and the store may overlap for ≤ T_OFF → #8), BT1 priority, the (c) clock pauses; re-entry (BT1 2.292 → "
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
       "Rev-10 overlap assumption (round 9): after a READY loss BT1 and the store can both charge for ≤ T_OFF (§6f); outside that "
       "window store /CE is high while BT1 charges below READY. The overlap bound goes to #8.\n")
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
    pr("Architecture (round 9): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = DISCH, RILIM "
       f"{PORT['rilim']:.0f} Ω, FLT diagnostic) → TPS63802 VIN; BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO, via R_DO "
       "2.2 kΩ; Q_K override) → FET2 (CO, via R_G 100 kΩ; Q_OV override) → EB− = GND. Cell-domain kill chain: **BST2** (TLV3012B on R3), "
       "**UVK** (TLV3012B), **LOT-S/LOT-I** (2 × TLV7031) on two reservoirs → series chain FETs → trip nodes T1/T2 → **Q_K1/Q_K2**, with an "
       "AUP1G74 + RC hold holding the chain open for tw, then retry; any comparator or reservoir loss trips (§6c). "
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
       "BLOCK is high; BLOCK has a 100 kΩ pull-up to V_BR (round 9). BLOCK is pulled low only through **Q_EN1 in series with (Q_EN2 ∥ Q_EN3)** "
       "(DMN2041L-7 each): Q_EN1 gate = NTC_OK (TLV7042 open-drain, 100 kΩ to 3V3: high = in window), Q_EN2 gate = G_C (the store charge "
       "grant, §6e, 10 kΩ pull-down), **Q_EN3 gate = G_D** (the discharge grant; round 8, F1: in 7b FET2 stayed off during a permitted "
       "discharge, so the session ran through the FET2 body diode; now FET2 follows CO in a session and the Must uses the FET-on path). "
       "Reverse feed during a session is still stopped by the IC VCU (CO off), OCV ≤ the bound above; the store charger is off in a "
       "session (break-before-make, §6e). A permit needs NTC_OK and a grant actively high; high-Z, reset, a missing pull-up or a lost 3V3 all read as "
       "blocked. Firmware reads NTC_OK back on a U150 expander bit [#10] and checks it against its own NTC reading.\n")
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
       "re-enables only. The hardware keeps retrying every tw (the C_H/R_H hold timer) whatever firmware does; that hiccup is bounded in §6c, not by the latch.")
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
       f"max {uv[3]:.3f} V: {(V_WORK - uv[3])*1e3:.0f} mV. **Bench E-8:** dip the terminal to {uv[0] - ilim[2]*r_up:.3f} V (the ILIM-max VIN floor) for the "
       "UVK response time and confirm U_P either stays on or turns off and **recovers** (re-enables cleanly on the next G_D grant with no "
       "latch-up); a fail is a hold on U_P, not a protection gap. **PACK+ observation:** PACK+ → 1 MΩ / 1 MΩ divider → ADS1115 (0x49) AIN0 "
       "[#10 handoff]; firmware compares PACK+ with CELL+_S − I·R_path to see a fuse/FET drop. Diagnostic only, **not credited** in any "
       "bound (round 9).\n")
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
    kc = KC
    cap_need, cap_have = hold_capture()
    vbl = vb_min()
    pr("**Kill chain (round 9, ruling 3: fails to TRIP on supply loss).** Two reservoirs from cell+ Kelvin: **V_B1** (R_B1 1.0 kΩ, "
       "C_B1 22 µF) powers BST2 (TLV3012B), LOT-S (TLV7031), U_A (LPV821), the hold block (AUP1G74 + hold TLV3012B) and the T1 pull-up; "
       "**V_B2** (R_B2 1.0 kΩ, C_B2 22 µF) powers UVK (its own TLV3012B with its own internal REF), LOT-I (TLV7031), IDLE_SEL/BYP and "
       "the T2 pull-up. No package and no supply is shared between BST2 and UVK, or between the two LOT channels. Every comparator is "
       "**'OK = high'** (push-pull) and drives the gate of one N-FET in a **series chain** S → Q_H → Q_BST2 → Q_UVK → Q_LOTS → Q_LOTI "
       "(∥ Q_BY) → VSS (DMG1012T, 10 MΩ gate pull-downs). Trip nodes **T1** (1.00 MΩ to V_B1) and **T2** (1.00 MΩ to V_B2) join S "
       "through a BAT54C (anodes T1/T2, common cathode S); T1 drives **Q_K1**, T2 drives **Q_K2** (DMG1012T), each able alone to pull "
       "FET1's gate to VSS against DO through R_DO 2.2 kΩ. Chain closed: T1, T2 ≤ VF(BAT54C at ~3.4 µA) ≤ 0.25 V [E] < Q_K VGS(th) min "
       "0.5 V [S]. **Any** chain FET off (a trip, or its comparator output low) lets T1 and T2 rise.\n")
    pr("**Supply loss trips (ruling 3).** TLV3012B: during tON and whenever its supply is below 1.65–1.8 V the push-pull output is "
       "**LOW** [S SBOS300C §9.4.5]; TLV7031 output ≤ its own supply. So: V_B1 lost (open R_B1, shorted C_B1, package short on V_B1) → "
       "BST2's output low → Q_BST2 off → T2 (powered from V_B2) rises → **Q_K2 kills**. V_B2 lost → UVK low → Q_UVK off → T1 rises "
       "→ **Q_K1 kills**. A shorted output or an unpowered comparator therefore opens the chain instead of masking it; there is no "
       "diode-OR and no node that one short can hold low. D_Q, U_T (LVC1G123), the TLV7034 quad and D_OR1–4 are removed.\n")
    pr(f"**Timing (no VOH assumption).** Comparator output falls → chain FET off (≤ {kc['t_open']*1e6:.0f} µs [E]) → T rises through "
       f"R_T {kc['r_t']/1e6:.2f} MΩ (+1 %) into C_T ≤ {kc['c_t']*1e12:.0f} pF (Q_K Ciss 60.7 pF typ + BAT54C + stray [E]) from "
       f"{kc['vf_t']:.2f} V to **{kc['vgs_k']:.1f} V, the VGS at which DMG1012T RDS(on) ≤ 0.7 Ω is specified** [S] (not just VGS(th)) "
       f"→ FET1 gate discharged (≤ 1 µs [E]). chain_t = **{chain_t()*1e6:.0f} µs** at the lowest reservoir {vbl:.3f} V (VDL min − "
       f"25 µA × 1 k), {chain_t(3.4)*1e6:.0f} µs at 3.4 V [C]. Round 8 claimed 1.6 µs from a TLV7034 VOH that SLVSE13J does not specify "
       "at low V_B; round 9 uses only the passive R_T·C_T rise. The slower chain is carried into every response and the fuse I²t below.\n")
    i_do = v_ocv_max/(IC["r_out"][0] + b["r_do"])
    pr(f"**DO contention:** with Q_K at VGS ≥ {kc['vgs_k']:.1f} V, DO sources ≤ {v_ocv_max:.3f} V / (RDOH min {IC['r_out'][0]/1e3:.1f} k + "
       f"R_DO {b['r_do']/1e3:.1f} k) = **{i_do*1e3:.2f} mA**; Q_K VDS ≤ {i_do*b['qk_rds']*1e3:.2f} mV (RDS(on) ≤ {b['qk_rds']} Ω at VGS "
       f"1.8 V [S DMG1012T]) ≪ FET1 VGS(th) min {FET_VTH[0]} V: FET1 is held fully off by a FET that is specified on, not merely past "
       "its threshold.\n")
    pr(f"**Hold-off (retry timer).** AUP1G74 on V_B1: CLR = 1 nF from FET1's gate G1 into 100 kΩ to V_B1 with a BAT54S clamp; any G1 "
       f"falling edge (Q_K, or the IC's own DO) clears Q → Q_H off → chain open → T1/T2 stay high → FET1 held off. Q̄ charges C_H "
       f"(10 µF X7R) through R_H 1.00 MΩ 1 %; the hold TLV3012B (IN+ = C_H, IN− = REF) clocks the flip-flop (D = V_B1) → Q = 1 → retry; "
       f"a BAT54 empties C_H when Q̄ falls. **tw = {tw[0]:.2f}–{tw[1]:.2f} s** (min: R −1 %, C_H −10 % tol −15 % temp −25 % DC bias, "
       f"Q̄ at VCU max, threshold REF min − VOS + hys min/2; max: R +1 %, C_H +15.5 %, Q̄ = V_B1 min − 0.1 V, threshold REF max + VOS + "
       f"hys max/2, C_H insulation 50 MΩ as a Thevenin load) [C/S/E]. Edge capture: CLR needs ≥ {cap_need:.2f} V below V_B1 (VIL 0.7 V); "
       f"G1 falls by ≥ VDL min and the 1 nF/100 k differentiator (τ 100 µs) against a ≤ 2.2 µs fall passes ≥ {cap_have:.2f} V "
       f"({'✓' if cap_have > cap_need else '✗'}) [C/E; EL-2, B-S3]. Q stuck 0 = permanent hold (safe, visible); Q stuck 1 = no hold-off "
       "(hiccup at chain speed; latent, B-S3 at production; IC and fuse remain). The hold timer is hardware only; no diagnostic or NVS "
       "state is needed for the retry.\n")
    i_res = 25e-6
    pr(f"**Reservoirs.** τ = 1 kΩ × 22 µF = {b['r_bs']*b['c_b']*1e3:.0f} ms. Draw per reservoir ≤ 25 µA (V_B1: TLV3012B ×2 7.2 µA + "
       f"TLV7031 0.9 + LPV821 1.2 + AUP1G74 0.9 + T1 3.8 + LOT string/gain ≤ 5; V_B2: TLV3012B 3.6 + TLV7031 0.9 + T2 3.8 + R_G2/BYP ≤ 2.5) "
       f"[S/C] → drop ≤ {i_res*b['r_bs']*1e3:.0f} mV; V_B ≥ {vbl:.3f} V ≥ 1.8 V (TLV3012B) during any hold (FET1 off, terminal = OCV ≥ "
       f"VDL min). During a fault pulse (terminal collapsed for ≤ chain + response ≤ 200 µs) each C_B loses ≤ "
       f"{vbl*(1 - math.exp(-200e-6/(b['r_bs']*b['c_b'])))*1e3:.0f} mV ✓. A collapse long enough to drain a reservoir is itself a trip "
       "(supply-loss rule above).\n")
    pr("**Remaining latent single point:** a PCB short from node S to VSS holds both T1 and T2 low and masks every comparator trip "
       "(a T1 or T2 short masks one side only; the other Q_K still kills). Mitigation: layout rule **L-T** for #10 (S, T1, T2 on an inner "
       "keep-out with no VSS copper within 0.5 mm, guard to V_B, conformal-coat exclusion noted) and production test **B-S1** (each "
       "comparator forced through its input, FET1-off observed). The protection IC (VSHORT/VDIOV1/VDL) and the fuse remain independent.\n")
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
    pr("**Proof obligations (F3):** EL-2 SPICE of BST2/UVK/LOT → chain FET → T1/T2 → Q_K1/Q_K2 → FET1, and the hold edge capture (AUP1G74 CLR from G1), with the TI TLV3012 model, at 2.2 V and 3.4 V reservoirs, with each reservoir collapsed in turn, "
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
    i_hold = IC["vcu"][2]/(HOLD["r"]*(1 - HOLD["rtol"]))     # R_H charging C_H during the hold [C]
    drain = i_avg + i_do + i_hold + BST2_LEAK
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
    pr(f"| Cell drain in hiccup: pulses + DO contention + hold R_H + standing | {i_avg*1e3:.2f} + {i_do*1e3:.2f} + {i_hold*1e3:.4f} + "
       f"{BST2_LEAK*1e3:.3f} = **{drain*1e3:.2f} mA** | — | [C/S] |")
    pr(f"| End state | OCV falls to VDL in ≈ {c_new*(VF*FB_HI - IC['vdl'][0])/drain/3600:.0f} h (C new min, from float) → IC power-down "
       "(DO off), BST2 sees no current; UVK edges cannot recur without a load path | — | [C] |")
    pr(f"| Charger feed into a PACK+ short (firmware alive) | ≤ {I_SET[2]*1e3:.0f} mA (BQ25173 CC; OCP 0.9–1.1 A not reached), ≤ {V_PRE_HI*I_SET[2]:.2f} W; "
       "firmware stopping on a PACK+/CELL± signature is diagnostic only and **not credited** (round 9, F4: §5.4 PACK+ credit removed) | "
       "**residual → rev 10 (V19)** | [S/C] |")
    pr(f"| Charger feed, firmware defect keeps CHG_CMD toggling (§6e P5; a hung MCU stops HB → /CE high ≤ t_off + 1 ms, §6e) | ≤ {I_SET[2]*1e3:.0f} mA continuous, ≤ {V_PRE_HI*I_SET[2]:.2f} W at the fault site, line "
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
    pr("### 6c-L. LOT: low-trip channel on R3 (round 9: two TLV7031, series chain, Q_BY bypass)\n")
    i_cur = max(x[1] for x in nm)*LOT["margin_ft"]
    _, r0e = cell(H, 0, "eol")
    i5 = IC["vdl"][2]/(r0e + R3[2] + r_fet(IC["vdl"][2] - VGS_DROP) + R_FUSE[2] + R_TRACE_DIS + 5.0)
    pr(f"**Why not a plain current threshold.** The worst legitimate filtered session current is {max(x[1] for x in nm):.3f} A (η 0.80, "
       f"the {LED_STORE_CD} cd/m² store cap, ACT + BT1 top-off, TX bursts through τ_D); with the 15 % margin a current-only threshold sits at "
       f"≥ {i_cur:.3f} A. A 5 Ω fault at VDL max, EOL 0 °C draws only {i5:.3f} A. The session load is constant-power and the fault is "
       "resistive, so LOT compares **current against the cell voltage** (R_th = V/I at every state of charge).\n")
    pr("**Round 9 changes (ruling 2, F2: no common cause).** Round 8 put UVK and both LOT channels in one TLV7034 and gated the idle "
       "channel with an AUP1G08 into a diode-OR node; one package or one stuck output could take out several channels. Round 9: "
       "**LOT-S and LOT-I are two separate TLV7031** on different reservoirs (LOT-S on V_B1, LOT-I on V_B2), UVK has its own "
       "TLV3012B on V_B2, and each comparator drives its own series chain FET (§6c). The idle channel is no longer gated by logic: "
       "during a permitted session **Q_BY** (DMG1012T) is switched on across Q_LOTI, so a LOT-I trip cannot open the chain. "
       "The bypass is driven through two inversions from G_D: Q_INV (gate = G_D, permit domain) pulls IDLE_SEL low → Q_INV2 off → BYP "
       "rises through 10 MΩ to V_B2 → Q_BY on. Every failure of that path either leaves LOT-I armed (most sensitive) or is the "
       "Q_BY-short row in the FMEA. The 0.1 % string, the full tolerance stack and the 5 % detection overdrive are unchanged from round 8.\n")
    pr("**Circuit (cell domain, VSS = cell−; supply V_B1 or V_B2 as stated):**\n")
    pr("| Ref | Part | Function | Key values |\n|---|---|---|---|")
    pr(f"| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R 0603 | delay on VINI | τ_D {tdl*1e3:.0f}–{tdh*1e3:.0f} ms [C/E] |")
    pr(f"| U_A (V_B1) | TI LPV821DBVR (SNOSD36A) | zero-drift gain, G = 1 + 1.00 MΩ/10.0 kΩ (0.1 %) = {LOT['g']:.0f} (±{LOT['gtol']:.2%}) | "
       "VOS ≤ 10 µV, IQ ≤ 0.79 µA (25 °C) [S], VS 1.7–3.6 V (abs 4.0 V) [S] |")
    pr(f"| R_T / R_M / R_B, C_K | {ln_['r_t']/1e6:.3f} MΩ / {ln_['r_m']/1e6:.3f} MΩ / {ln_['r_b']/1e3:.0f} kΩ, 0.1 % 25 ppm/K; 100 nF C0G at the session tap | "
       f"session tap (R_M + R_B) and idle tap (R_B) of cell+ Kelvin | k_s {ln_['kr_s'][0]:.4f}–{ln_['kr_s'][2]:.4f}; "
       f"k_i {ln_['kr_i'][0]:.5f}–{ln_['kr_i'][2]:.5f}; τ_V {tvl*1e3:.0f}–{tvh*1e3:.0f} ms |")
    pr("| U_LS (V_B1), U_LI (V_B2) | 2 × TI TLV7031DBVR (SLVSE13J) | LOT-S / LOT-I; IN+ = taps, IN− = U_A out (output high = OK) | "
       f"VIO ≤ {CMP7['vos']*1e3:.0f} mV, hys {CMP7['hys'][0]*1e3:.0f}–{CMP7['hys'][1]*1e3:.0f} mV (bound [E]), ICC ≤ {CMP7['icc']*1e6:.2f} µA, "
       "push-pull; tPD typical only → 20 µs bound [E] |")
    pr("| Q_LOTS, Q_LOTI | DMG1012T, 10 MΩ gate pull-downs | series chain FETs (§6c) | off when the comparator output is low or unpowered |")
    pr(f"| Q_INV, R_S, R_G2, C_G | DMN2041L-7 (gate = G_D) / 22 Ω / 470 kΩ to V_B2 / 22 µF X7R 0805 | IDLE_SEL | dump + bypass ≤ {sel['t_dis']*1e3:.2f} ms "
       f"after a grant; re-arms {sel['t_min']:.2f}–{sel['t_max']:.2f} s after G_D falls (Q_INV2 Vth 0.5–1.0 V) | static high margin ≥ "
       f"{sel['vmarg']*1e3:.0f} mV over Q_INV2 Vth max at the lowest V_B2 [C/E] |")
    pr("| Q_INV2, R_BYP, C_BYP, Q_BY | DMG1012T / 10 MΩ to V_B2 / ≤ 100 pF [E] / DMG1012T across Q_LOTI | BYP: Q_BY on only while IDLE_SEL is low | "
       f"BYP rise ≤ {sel['t_byp']*1e3:.2f} ms to Vth max 1.0 V [C/E] |")
    pr(f"| C_H, R_H, U_H | 10 µF X7R / 1.00 MΩ / TLV3012B + AUP1G74 on V_B1 | hold-off for every kill-chain trip (§6c) | tw {tw[0]:.2f}–{tw[1]:.2f} s [C/S/E; B-S3] |")
    pr("")
    pr("Fail-safe direction: G_D low, missing, or V_SYS off → Q_INV off (gate pull-down) → IDLE_SEL high → Q_INV2 on → BYP low → "
       "Q_BY off → **LOT-I armed (most sensitive)**. Q_INV open, or Q_INV2 short → LOT-I armed in sessions too → trips on the first session "
       "(store lost, safe, visible). Q_INV short, C_G short, Q_INV2 open or Q_BY short → LOT-I bypassed always → session channel only "
       "(latent; B-L1 idle case at production). LPV821 is inside 1.7–3.6 V from UVK to the float max "
       f"{VF*FB_HI:.3f} V; above 3.6 V only in the overcharge-fault rows (≤ {v_ocv_max:.3f} V < 4.0 V abs max), where LOT is not credited. "
       "Charge current makes VINI negative: U_A sits at its low rail, LOT is discharge-only by construction.\n")
    pr("**A stuck LOT output cannot mask BST2 or UVK (F4).** Each comparator drives only its own series FET. Stuck **low** (or "
       "unpowered) → its FET off → chain open → T1/T2 high → Q_K kills: FET1 held off (store lost; safe; firmware sees DO-off with "
       "the IC normal). Stuck **high** → its own FET stays on; the other series FETs still open the chain on their own trips. There is "
       "no shared node a LOT output can hold, so neither case masks BST2 or UVK.\n")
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
    pr(f"| Session start, idle channel (armed until Q_BY is on: ≤ {st_d['t_dis']*1e3:.2f} ms after the grant); filtered current then "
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
       f"FET1 is held off for tw ≥ {tw[0]:.2f} s by the hold timer and retried. A persistent fault conducts ≤ {t_l*1e3:.0f} ms per ≥ {tw[0]:.2f} s: duty "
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
    pr(f"**Standing drain:** the LOT front end adds ≤ **{lk_lot*1e6:.2f} µA** (typ {lk_lot_t*1e6:.2f}) on the cell in the idle mode "
       f"(U_A {LOT['iq_a']*1e6:.2f} [E: 25 °C max × 1.5], string {3.8/(ln_['r_tot']*0.99)*1e6:.2f}, IDLE_SEL leakage {sel['leak']*1e6:.2f}, "
       f"BYP 10 MΩ {3.8/(LOT['r_byp']*0.99)*1e6:.2f} [S/E]; the two TLV7031 are in prot_leak). In a session add R_G2 ≤ "
       f"{VF*FB_HI/LOT['r_g2']*1e6:.1f} µA and the gain network ≤ {VF*FB_HI/1.01e6*1e6:.1f} µA. The whole round-9 protection block "
       f"(prot_leak) is ≤ {prot_leak()*1e6:.1f} µA max, typ {prot_leak(True)*1e6:.1f} µA; round 8's U_T (20 µA max) is gone. "
       f"Install-by in §6d.\n")
    pr("**Proof obligations (LOT):** EL-6 SPICE (TI LPV821 + TLV7031 models) of the start/end transients and TX bursts at 2.5 V and "
       "3.41 V, and the Q_BY bypass timing; B-L1 bench: resistive faults 1.5–100 Ω on PACK+ in both modes, EOL-equivalent ESR, cold, "
       f"record trip time; B-L2 bench: {LED_STORE_CD} cd/m² (store cap) session with forced TX at the FW-TX1 cap and BT1 top-off at 2.5 V, "
       "no trip over 30 min; B-S3 bench: hold tw with the 10 µF C_H at 2.3 V and 3.4 V.\n")
    pr("**Single-point residuals:** an S-to-VSS short masks every comparator (L-T, B-S1; §6c); a Q_K1 **and** Q_K2 open is a double "
       "fault. The IC's DO path (VSHORT/VDIOV1/VDL) is independent and remains, with the fuse behind it. Q_K shorted → FET1 held off "
       "(store lost, safe). FET1 shorted → no switch acts on the cell; U_P (downstream) and the fuse (pack region, ≥ 2 In) remain. "
       "R3 open → cell disconnected (safe). R3/VINI sense trace open → BST2 and IC OC blind; UVK still acts on the terminal; fuse.\n")
    pr("**L-I (fused bypass, accepted) → #10 layout/insulation requirements:** **L-I-1** phase-2 DRC: net classes for unfused cell+ and "
       "the cell−/R3 island with custom clearance rules for C-2/C-3/C-6, checked in CI; **L-I-2** a pack-region short trigger fixture "
       "(B-S1); **L-I-3** cell tab sleeving (heat-shrink on the + lead) and Kapton under the can, inspected at assembly; **L-I-4** B-F2 "
       "fuse clearing bench test of the fused bypass at 0 °C EOL-equivalent. Pre-fuse cell+ shorts get **no fuse credit**: they are "
       "controlled only by C-1/C-2/L-I-3.\n")
    pr("**FMEA (protection elements):**\n")
    pr("| Element | Failure | Effect | Detection | Remaining protection |\n|---|---|---|---|---|")
    for row in (("BST2 (U_B, V_B1)", "no trip / output stuck high", "bolted short not cut fast", "none (latent; B-S1)", "IC VSHORT where VDD holds; UVK; fuse"),
                ("BST2", "output stuck low or unpowered", "Q_BST2 off → T1/T2 high → FET1 held off", "firmware: DO-off with the IC normal", "safe (store lost)"),
                ("UVK (U_U, V_B2)", "no trip / output stuck high", "IC VDD may collapse in a cold soft short", "none (latent; B-S1)", "BST2; LOT; IC; fuse"),
                ("UVK", "output stuck low or unpowered", "Q_UVK off → FET1 held off", "firmware", "safe"),
                ("V_B1 reservoir (R_B1 open, C_B1 short)", "lost", "BST2, LOT-S, hold outputs low → Q_BST2 off → T2 (V_B2) high → **Q_K2 kills**", "firmware: DO-off", "safe (ruling 3: supply loss trips)"),
                ("V_B2 reservoir (R_B2 open, C_B2 short)", "lost", "UVK, LOT-I low → Q_UVK off → T1 (V_B1) high → **Q_K1 kills**", "firmware: DO-off", "safe (ruling 3)"),
                ("Any chain FET (Q_BST2/Q_UVK/Q_LOTS/Q_LOTI)", "open", "chain open → FET1 held off", "firmware", "safe"),
                ("Any chain FET", "short", "that channel cannot open the chain (latent); others still can", "none (latent; B-S1 per channel)", "the other channels; IC; fuse"),
                ("Node S / T1 / T2", "S shorted to VSS", "T1 and T2 held low: every comparator masked", "none (latent; **L-T** layout rule, B-S1)", "IC; fuse"),
                ("Node T1 or T2", "shorted to VSS", "one Q_K lost; the other still kills on any chain open", "none (latent; B-S1 checks each Q_K)", "the other Q_K; IC; fuse"),
                ("BAT54C", "one diode open", "that T node floats high → its Q_K on → FET1 held off", "firmware", "safe"),
                ("Q_K1 or Q_K2", "open", "the other Q_K still kills", "none (latent; B-S1)", "other Q_K; IC; fuse"),
                ("Q_K1 or Q_K2", "short", "FET1 held off", "firmware", "safe"),
                ("R_DO", "open", "FET1 gate floats to the 10 MΩ pull-down: off", "firmware", "safe"),
                ("R_DO", "short", "Q_K fights DO directly: DO current ≤ VDD/RDOH min ≈ 1.5 mA; FET1 still off", "—", "safe"),
                ("Hold (AUP1G74 / U_H / C_H)", "Q stuck low or C_H short", "Q_H off → chain open → FET1 held off permanently", "firmware", "safe"),
                ("Hold", "Q stuck high, or CLR edge missed", "no hold-off: hiccup at chain speed (retry every response + recovery)", "CELL−_S trip rate (B-S3 at production)", "BST2/UVK/LOT still kill; IC; fuse"),
                ("Q_H", "short", "as hold Q stuck high", "as above", "as above"),
                ("LOT U_A or a TLV7031", "no trip / stuck high", "that LOT channel lost; the band returns to the round-7 residual in that mode", "none (latent; B-L1 at production)", "the other LOT channel (session); BST2; UVK; IC; fuse"),
                ("LOT TLV7031", "stuck low / unpowered", "its chain FET off → FET1 held off", "firmware", "safe (store lost)"),
                ("Q_INV / Q_INV2 / Q_BY", "Q_INV open or Q_INV2 short", "LOT-I armed in sessions → trips on the first session", "firmware: store never discharges", "safe (store lost)"),
                ("Q_INV / Q_INV2 / Q_BY", "Q_INV short, C_G short, Q_INV2 open or Q_BY short", "LOT-I bypassed always → session channel only", "none (latent; B-L1 idle case)", "session coverage; BST2; UVK; IC; fuse"),
                ("Permit package A (Q_CE1 + Q_IL1)", "both short", "/CE path loses G_C; Q_CE2 (PE2_C) still stops charge on reset/WDO; interlock still has Q_IL2 (P_D)", "readback U150 P0.3/P0.5", "Q_CE2; IC VCU; BST2"),
                ("Permit package B (Q_CE2 + Q_IL2)", "both short", "/CE path loses PE2_C; Q_CE1 (G_C) still fails off on a stale heartbeat; interlock keeps Q_IL1 (G_D)", "readback", "Q_CE1; IC VCU"),
                ("/CE pull-up 4.7 k", "open", "/CE floats to the BQ25173 internal pull-down → charge enabled whenever V_PRE is up (not fail-off)", "firmware: STAT while CHG_CMD idle → service", "IC VCU; BST2; charger limits (residual, B-PM test)"),
                ("Charger pass short during a discharge", "short", "IC VCU turns CO off; line bounded by the throttle", "STAT/ /PG", "TPS61023 ILIM; fuse"),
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
       f"{LEAK_ON*1e6:.1f} µA (max values incl. the round-9 protection block {BST2_LEAK*1e6:.1f} µA: 3 × TLV3012B, 2 × TLV7031, dividers, "
       f"R_T1/R_T2, gate pull-downs, AUP1G74, Q_K IDSS, LOT front end) [S/C]. Typical board {leak_typ*1e6:.1f} µA [E]. Endpoints: VDL max {IC['vdl'][2]:.3f} V (the **earliest** the IC "
       "can power down: first charge then needs the body-diode restart, still automatic) and 2.2 V (FW-LOW: refuse charge → service).\n")
    pr("| Start | Leakage case | I µA | days → VDL max | days → 2.2 V |\n|---|---|---|---|---|")
    for v0 in (ship[0], ship[1]):
        for lab, il in (("max (cell bound + board max)", leak_cell + LEAK_ON), ("cell bound + board typical", leak_cell + leak_typ)):
            d1 = c_cold*(v0 - IC["vdl"][2])/il/86400
            d2 = c_cold*(v0 - 2.2)/il/86400
            pr(f"| {v0:.2f} V | {lab} | {il*1e6:.1f} | {d1:.1f} | {d2:.1f} |")
    d_cond = c_cold*(ship[0] - IC["vdl"][2])/(leak_cell + LEAK_ON)/86400
    FW4["install_by"] = d_cond
    pr(f"\n**Install-by (stated, round 9): 21 days** from the ship charge, conditional on all the conditions above (calculated {d_cond:.1f} days ≥ 21 [C]) to VDL max, the earliest the IC can power down; to 2.2 V "
       f"{c_cold*(ship[0] - 2.2)/(leak_cell + LEAK_ON)/86400:.0f} days. The round-6b '43 days' used VDL nominal-class values and is "
       "withdrawn. A unit past install-by still restarts automatically down to 2.2 V; below that it needs service (FW-LOW, E-7b).\n")

    # ---------------- 6e
    pb = perm_bounds()
    rmin, rmax, fmin, fmax = pb["thr"]
    FW4["perm"] = pb
    pr("### 6e. Store permits: charge and discharge (round 9: fail-off by topology, ruling 1/2)\n")
    pr("Round 8's permits shared packages between the directions (one SN74LVC08A quad for CL_C, CL_D, G_C and G_D; one AUP2G08 for "
       "PE2 and G2_D; one TPS3831) and relied on a NAND on V_BR for /CE. A single package fault could then hold a grant or defeat the "
       "interlock (review F1/F2). Round 9 builds **each direction from its own packages**, makes every consumer **pulled to OFF** by a "
       "passive part, and gates every consumer with that direction's reset/WDO signal PE2_X in **series** with the grant, so a "
       "single stuck output can no longer hold a consumer on through a reset or a WDO.\n")
    pr("**Per direction X (C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD), all on V_SYS:**\n")
    pr("1. **RESET_X:** TPS3831G33 (push-pull, valid from V_SYS 0.6 V, VIT− 3.003–3.126 V, td 120–350 ms, MR tied to V_SYS) [S SBVS193D]. "
       "**PE2_X = RESET_X ∧ WDO_rx** (SN74AUP1G08). WDO_rx = TPS3430 WDO with a 1 MΩ pull-down at the receiver (open or unpowered = asserted).\n"
       "2. **Request:** HB_X → R_s 10 k / C_f 10 nF C0G → SN74AUP2G17 (Schmitt) → R_p 1 k → C_c 47 nF C0G → BAT54S pump → C_s 470 nF C0G ∥ "
       "R_b 470 k → **TLV3011B** (open drain: Hi-Z = idle during its own POR and below its supply range [S SBOS300C]) with R_h 2.0 M "
       "hysteresis and a 100 k pull-up → **NP_X** (high = idle) → SN74AUP1G14 → **P_X**.\n"
       "3. **Fresh request after reset (hardware):** Q_PEI (gate PE2_X) holds N_X low while PE2_X is high; when PE2_X falls, N_X rises "
       "through 1 M and Q_SR empties C_s through 1 k. So every reset, brownout or WDO wipes the request store, and a grant needs "
       f"≥ {pb['n_fresh']} new heartbeat edges after release (no edge count survives a reset).\n"
       "4. **Dead time:** R_d 100 k / C_d 470 nF X7R with a BAT54 reset diode → SN74AUP2G17 → **DD_X** (high = X idle ≥ t_dead).\n"
       "5. **Arm latch:** SN74AUP1G74, CLK = P_X↑, D = DD_Y, PRE = V_SYS, **CLR = PE2_X ∧ NP_Y** (its own AUP1G08). A CLR release cannot set Q.\n"
       "6. **Grant:** **G_X = Q_X ∧ P_X ∧ PE2_X** (SN74AUP1G11, 3-input AND), 10 k pull-down.\n")
    pr("**Consumers (each pulled to OFF; each gated by G_X and PE2_X in series):**\n")
    pr("- **/CE (charge):** 4.7 k pull-up to V_PRE = OFF. /CE goes low only through **Q_CE1 (gate G_C) in series with Q_CE2 (gate "
       "PE2_C)**, each gate with a 100 k pull-down. **Hardware interlock:** Q_IL1 (gate G_D) clamps Q_CE1's gate and Q_IL2 (gate P_D) "
       "clamps Q_CE2's gate, so a discharge grant **or** a discharge request blocks charge regardless of the charge logic. Packages "
       "(DMN63D8LDW dual): A = {Q_CE1, Q_IL1}, B = {Q_CE2, Q_IL2}; one package fault removes one series element or one clamp, never both of a pair.\n"
       "- **BLOCK (FET2 gate driver Q_OV):** 100 k pull-up to V_BR = OFF; low only through Q_EN1 (NTC_OK) in series with "
       "(Q_EN2 (G_C) ∥ Q_EN3 (G_D)).\n"
       "- **U_P TPS22950 ON and TPS63802 EN = G_D** (one net, 10 k pull-down). G_D already contains PE2_D (stage 6), so the converter "
       "and the port switch fall with RESET_D or WDO.\n")
    pr("| Bound (worst case over tolerances) | Value | Basis |\n|---|---|---|")
    pr(f"| Comparator threshold on V_s, rising (idle → request) | {rmin:.3f}–{rmax:.3f} V | REF 1.223–1.260 V, VOS 9 mV, hys, 0.1 % divider, R_h + R_pu at V_SYS 3.003–3.6 V [S/C] |")
    pr(f"| Comparator threshold, falling (request → idle) | {fmin:.3f}–{fmax:.3f} V | same [S/C] |")
    pr(f"| V_s steady after an edge, slow / fast corner | {pb['vss'][0]:.3f} / {pb['vss'][1]:.3f} V | pump a = C_c/(C_c+C_s) ±5 %, period 16–20 ms [C/S] |")
    pr(f"| Edges needed to grant (slow corner) | {pb['n_on']} | [C] |")
    pr(f"| **t_on max** (HB start → P_X) | **{pb['t_on']*1e3:.0f} ms** | n × 20 ms + 2 tPD (TLV3011 [E ×2]) + pull-up + logic [C/S] |")
    pr(f"| Edges rejected with no bleed (fast corner) | {pb['n_rej']} (V_s ≤ {pb['v_rej']:.3f} V < {rmin:.3f} V) | [C] |")
    pr(f"| **t_off max** (last HB edge, stuck high/low, pad released → P_X low) | **{pb['t_off']*1e3:.0f} ms** | τ max × ln(V_ss max / fall min) + tPD [C] |")
    pr(f"| Longest HB gap with no nuisance drop | {pb['gap_ok']*1e3:.0f} ms | firmware jitter allowance [C] |")
    pr(f"| V_s with HB stuck high (C_c C0G insulation ≥ 10 GΩ into R_b) | ≤ {pb['v_stuck']*1e3:.2f} mV < {fmin:.3f} V | [S class/C] |")
    pr(f"| Fast-toggle rejection: shortest half-period reaching VT+ | {pb['t_pass']*1e6:.0f} µs (> {1/(2*pb['t_pass'])/1e3:.1f} kHz never pumps) | [S/C] |")
    pr(f"| **t_dead** (X idle → DD_X high) | **{pb['t_dead'][0]*1e3:.1f}–{pb['t_dead'][1]*1e3:.1f} ms** | R_d C_d (X7R 0.75–1.10), VT+/VCC 0.522–0.763 [S/C/E] |")
    pr(f"| Slowest consumer turn-off | {pb['cons_max']*1e3:.1f} ms | table below [S/E/U] |")
    pr(f"| **Break-before-make margin** (t_dead min − logic − slowest consumer) | **{pb['bbm']*1e3:.1f} ms** (≥ 0 ✓) | [C] |")
    pr(f"| C_s clear after PE2_X falls (N_X rise to Q_SR Vth max + 1 % residue) | {pb['t_clear']*1e3:.2f} ms ≪ PE2 low ≥ {pb['pe2_low_min']*1e3:.0f} ms (TPS3831 td min / TPS3430 tRST min) | [S/C] |")
    pr(f"| Fresh edges after any reset (from {pb['v_clear']*1e3:.1f} mV, fast corner) | ≥ {pb['n_fresh']} | [C] |")
    pr(f"| /CE with V_SYS collapsed (each series FET ≤ 250 µA at Vth) | ≥ {pb['ce_unpowered']:.2f} V ≥ VIH 1.3 V ✓; with the BQ25173 internal pull-down (≥ 1 M [E]) {pb['ce_rpd']:.2f} V ✓ | [S/C/E] |")
    pr("")
    pr("| Consumer | Turn-off after its driving signal falls | VIL / VIH | Pull to OFF and gating |\n|---|---|---|---|")
    for nm_, toff, lab, vil, vih, stg in PERM_CONS:
        pr(f"| {nm_} | ≤ {toff*1e3:.1f} ms ({lab}) | {vil:.2f} / {vih:.2f} V | {stg} |")
    pr("")
    cm = pb["cons_max"]
    t_off_c = pb["t_off"] + cm
    t_fo = PERM["t_stale"] + t_off_c
    pr("**Required properties, with bounds at the consumer (lead ruling: fail-off ≤ 500 ms at the consumer):**\n")
    pr("| # | Event | Mechanism | Bound at the consumer |\n|---|---|---|---|")
    pr(f"| P1 | HB stuck high, stuck low, pad released (reset, ROM, download) or missing | pump decays → P_X low → G_X low → consumer pulled OFF | ≤ {t_off_c*1e3:.0f} ms ✓ |")
    pr(f"| P2 | **Stale command** (inputs older than T_stale) | FW-HB2 stops HB and withholds WDI | ≤ T_stale {PERM['t_stale']*1e3:.0f} ms + {t_off_c*1e3:.0f} ms = **{t_fo*1e3:.0f} ms {'≤ 500 ms ✓' if t_fo <= 0.5 else '✗'}**; backstop WDO ≤ {PERM['wd_twdu'][1]:.2f} s |")
    pr(f"| P3 | MCU hang (HB and WDI stop) | P1 | ≤ {t_off_c*1e3:.0f} ms ✓ |")
    pr(f"| P4 | Fast toggling above {1/(2*pb['t_pass'])/1e3:.1f} kHz | input RC + Schmitt | never grants |")
    pr("| P5 | Slow autonomous toggling by a firmware defect | FW-HB1/HB5, WDI tied to fresh inputs | **residual**, stated; the cell's hardware protection still applies |")
    pr(f"| P6 | Power-up | RESET_X low from V_SYS 0.6 V until VIT+ + td ≥ {PERM['sv_td'][0]*1e3:.0f} ms → PE2_X low → C_s held empty, latch cleared, G_X low (3-input AND), Q_CE2 off | no grant before PE2 + ≥ {pb['n_fresh']} fresh edges (≥ t_on) |")
    pr(f"| P7 | Power-down, brownout (V_SYS < {PERM['sv_vit'][1]:.3f} V max) | RESET_X low (≤ {PERM['sv_tr']*1e6:.0f} µs typ [E]) → G_X low, Q_CE2 off, C_s cleared | ≤ {PERM['sv_tr']*1e6:.0f} µs + {cm*1e3:.0f} ms; below 0.6 V see P13 |")
    pr(f"| P8 | **WDO assert (dominant)** | WDO_rx low → PE2_X low → G_X low (AND input), Q_CE2 off (series), CLR, C_s cleared | ≤ 1 µs + {cm*1e3:.0f} ms ✓ |")
    pr(f"| P8r | WDO release | C_s was emptied; the request must be rebuilt from ≥ {pb['n_fresh']} new edges; CLR release cannot set Q | **no re-grant without fresh re-arm (hardware)** |")
    pr("| P9 | Brief brownout the MCU survives | as P8r | no re-grant without fresh edges |")
    pr("| P10 | Both requested | CLR_C = NP_D low and CLR_D = NP_C low clear both latches; **and** Q_IL2 (P_D) blocks /CE in hardware | both off |")
    pr("| P11 | 11 → 10 | both latches stay cleared; the survivor has no edge | no grant until the survivor restarts with the other idle ≥ t_dead |")
    pr(f"| P12 | **Break-before-make** X → Y | Y arms only if DD_X high; plus the /CE interlock (G_D, P_D) | ≥ **{pb['bbm']*1e3:.1f} ms** at the consumer ✓ |")
    pr(f"| P13 | V_SYS below 0.6–0.8 V (logic undefined) | /CE: both series FETs below Vth → /CE ≥ {pb['ce_unpowered']:.2f} V (OFF) ✓. G_D net: 10 k pull-down, AUP Ioff ≤ 0.6 µA → ≤ 6 mV < TPS63802 EN 0.97 V and U_P VIL 0.35 V ✓. BLOCK: Q_EN2/Q_EN3 gates ≤ 6 mV → FET2 off ✓ | charge **and** discharge **off** |")
    pr("| P14 | V_SYS off with V_BR / V_PRE up | as P13 | **off** ✓ |")
    pr("| P15 | Single stuck output (any one part) | G_C stuck high → Q_CE2 (PE2_C) still opens /CE on reset/WDO, and P1 cannot fail off → **residual**: charge continues until reset/WDO (≤ TPS3430 tWD 1.84 s) or IC VCU; G_D stuck high → U_P/TPS63802 on until IC limits (residual, as round 8, B-PM); RESET_X or AUP1G08 stuck high → G_X still follows Q and P_X (P1 holds); latch stuck → P_X and PE2 still gate (P1 holds) | no single fault defeats both P1 and P8 for the same consumer; every residual is inside the cell's hardware limits |")
    pr("")
    pr("**Firmware rules (handed to firmware via #10):**\n")
    pr(f"- **FW-HB0.** Start HB only after reading PE2_C/PE2_D high (U150 P0.3/P0.4) so a WDO release always sees a fresh request.")
    pr(f"- **FW-HB1.** HB_X toggled only by direct GPIO writes in the control loop, period {PERM['period'][0]*1e3:.0f}–{PERM['period'][1]*1e3:.0f} ms; "
       f"a late edge is tolerated up to {pb['gap_ok']*1e3:.0f} ms. No LEDC/RMT/PCNT/MCPWM/timer ISR/ETM/DMA may own GPIO54/55.")
    pr(f"- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, only when every input the store decision uses is fresh (≤ T_stale {PERM['t_stale']*1e3:.0f} ms).")
    pr(f"- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = {(pb['t_off'] + pb['t_dead'][1] + 0.010)*1e3:.0f} ms, then start HB_Y.")
    pr("- **FW-HB4.** Re-arm after any reset, brownout or WDO: the hardware already requires fresh edges; firmware also stops HB ≥ t_off max before restarting.")
    pr(f"- **FW-HB5.** Self-test at each start and every 60 s while active: G_X high (U150 P0.5/P0.6) within t_on max ({pb['t_on']*1e3:.0f} ms) and low within t_off max on each stop.")
    pr("- **FW-HB6.** Production: burn DIS_PAD_JTAG; freeze test (#10 BR-P8) with the MCU halted: both grants low.")
    pr("")
    pr("**Stub B boundary ports (store permit block, round 9):**\n")
    pr("| Port | Dir (stub B) | Domain | Meaning | Default / fail state |\n|---|---|---|---|---|")
    pr("| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | 100 k pad pull-down; static = no request |")
    pr("| DISCH_CMD | in | 3V3 | GPIO54, dynamic discharge request | 100 k pad pull-down; static = no request |")
    pr("| WDO_N | in | 3V3, open drain | TPS3430 WDO; **TPS3430 VDD and its WDO pull-up on V_SYS** (#10), pull-up ≤ 100 kΩ | 1 MΩ pull-down in stub B: open/unpowered = asserted |")
    pr("| V_SYS, GND | power | 3V3 | permit logic supply, monitored by the two TPS3831G33 | V_SYS < 3.126 V max = clear |")
    pr("| V_PRE | power | V_PRE | /CE 4.7 k pull-up supply (TPS61023 out; TPS61023 EN = VBR_OK, #8 timing) | — |")
    pr("| V_BR | power | V_BR | BLOCK 100 k pull-up | — |")
    pr("| NTC_OK | in | 3V3 | hardware cold/hot window (Q_EN1) | low = no charge |")
    pr("| CE_N | out | V_PRE, open drain | BQ25173 /CE | high (charge off) unless G_C ∧ PE2_C ∧ ¬G_D ∧ ¬P_D |")
    pr("| BLOCK chain gates | out | cell | Q_EN2 = G_C ∥ Q_EN3 = G_D, in series with Q_EN1 = NTC_OK | FET2 blocked unless a grant |")
    pr("| G_D (CONV_EN / DISCH_P) | out | 3V3 | TPS63802 EN and U_P ON, 10 k pull-down | low |")
    pr("| PE2_C, PE2_D, G_C, G_D readback | out | 3V3 | 10 k series into U150 P0.3, P0.4, P0.5, P0.6 | — |")
    pr("| STAT, /PG, PACK+, I_PACK | out | 3V3 | ADS1115 (0x49) AIN2, AIN3, AIN0 (1 M/1 M), AIN1 (10 k/100 nF) | diagnostic, not credited |")
    pr("")
    pr("**Acceptance matrix (bench, #10 test plan; scope at each consumer pin):** WDO asserted during a charge and during a discharge with "
       "HB running (consumer off ≤ 1 µs + consumer bound); WDO_N open; WDO release with HB running (no re-grant until ≥ n_fresh new edges); "
       "V_SYS forced to 0, 0.5, 0.8 and 2.9 V with V_PRE/V_BR up (/CE high, G_D < 0.35 V); each permit FET lifted in turn (P15 rows). "
       "Pass: every bound in P1–P15 at the pins.\n")
    pr("**Parts (round 9, per direction ×2 unless noted):** TPS3831G33DQNR, SN74AUP1G08 ×2 (PE2_X, CL_X), SN74AUP2G17, SN74AUP1G14, "
       "TLV3011BIDBVR, SN74AUP1G74, SN74AUP1G11, DMN63D8LDW (Q_PEI/Q_SR), BAT54S, BAT54, C0G 47 nF, C0G 470 nF, X7R 470 nF, C0G 10 nF, "
       "resistors; shared: WDO_rx 1 M, DMN63D8LDW ×2 (packages A and B), 4.7 k /CE pull-up, 4 × 100 k gate pull-downs, BLOCK 100 k; "
       "DMN2041L-7 (Q_EN3). TLV3011B, TPS3831G33 and AUP1G11 stock: [U] at freeze.\n")

    t_off_e2e = pb["t_off"] + pb["cons_max"]
    FW4["t_off_e2e"] = t_off_e2e
    pr("### 6f. #10 rev 7 alignment and BT1 outside the permits (round 9 wording, F7/F8)\n")
    pr("| #10 item | Store answer | Bound |\n|---|---|---|")
    pr(f"| T_OFF (BR-P1/P7/P9) | command stops or goes stuck/stale/missing → grant low → slowest consumer off | **T_OFF ≤ {t_off_e2e*1e3:.0f} ms**; with staleness **≤ {t_fo*1e3:.0f} ms ≤ 500 ms** [C/S/E] |")
    pr(f"| BR-P7: I²C stall > 5 s → withdraw | during the stall the cell stays inside bus-free hardware limits (IC VCU/VDL/OC, BST2, UVK, LOT, NTC window, U_P ILIM, fuse); FW-HB2 withdraws earlier | store rule ≤ {t_fo:.2f} s |")
    pr(f"| BR-P9: unknown ID → withdraw | firmware stops both commands | ≤ 50 ms + {t_off_e2e*1e3:.0f} ms = {(0.050 + t_off_e2e)*1e3:.0f} ms |")
    pr("| BR-P8: freeze test | FW-HB6 | bench (#10 test plan) |")
    pr("| BR-P6: per-rail safe state | V_SYS < 0.6 V: P13; 0.6 V–VIT−: RESET_X low → PE2_X low (P6/P7); V_SYS up, MCU in reset/ROM/download: P1; V_SYS off, V_PRE/V_BR up: P14; V_BR off: no charge source | §6e P1–P15 |")
    pr("| TPS61023 EN | **not credited** as a charge block; = VBR_OK (V_PRE timing → #8) | — |")
    pr("")
    pr("**BT1 (lead ruling on #10 rev 7):** BT1 is outside the store permits; CHG_INH defaults to charge-allowed; B-I1 and the reset "
       "inhibit are withdrawn. Kept on the store side: **BT1-first** — no store charging until BT1 READY + T_HANDOFF. **Epoch:** "
       "a store charge epoch starts at the first G_C grant after BT1 READY and ends when CHG_CMD stops. **READY loss:** firmware stops "
       f"CHG_CMD at once; the grant falls ≤ t_off + consumer = {t_off_e2e*1e3:.0f} ms, so **BT1 and the store can overlap for ≤ "
       f"{t_off_e2e*1e3:.0f} ms** after a READY loss (no longer 'never at once'). That overlap is a line-side transient handed to #8 "
       "(V18) with the bound; the store's own margins already include it (§5c).\n")
    pr("**DISCH OR: not needed for the line budget (dropped).** The binding limit is 3.25 VA sliding 200 ms from 1 s; the #8 recheck "
       "with BT1 charging from reset (bt1_reset_recheck.out.md) gives E2 = 3.022 VA ≤ 3.25 VA [C]. A store discharge adds no line draw.\n")
    pr("**First second and fault limits (F7 wording):** the limits are **16 VA in the first second (normal)** and **17 VA under a "
       "fault**; the rev-9 figures (16.94 VA, 5.085 VA) are historical baselines, not the current limits. Store side: **zero BT1 "
       "modelling delta** in the first second (REST_MAX already includes HOLDCHG; store charger and U_P off until fresh re-arm). The "
       "low-line statement covers the boot state only: E2 valley **16.22 V at 17.5 VAC / 4 Ω**, below V_LL min 16.33 V → **#8 handoff**.\n")
    # ---------------- 6g round-8 summary
    f6_ = FW4["f6"]
    w5 = FW4["worst"]
    lot_ = FW4["lot"]
    pr("### 6g. Round 9 summary (review #9 7722001151, findings 1–8; ruling #9 7722009409)\n")
    pr("| Finding | Round 9 resolution | Evidence |\n|---|---|---|")
    pr(f"| 1 Fail-off by topology | every consumer pulled to OFF (/CE 4.7 k to V_PRE, BLOCK 100 k to V_BR, G_D 10 k to GND); each direction "
       f"its own TPS3831G33 + AUP1G08 PE2_X gating the grant (3-input AND) and /CE (series Q_CE2); C_s cleared on PE2 low → fresh "
       f"edges after every reset; fail-off ≤ {t_fo*1e3:.0f} ms at the consumer | §6e P1–P15 |")
    pr("| 2 Common cause + interlock | no package shared between directions or between BST2/UVK/LOT-S/LOT-I; UVK and LOT back on separate "
       "comparators (TLV3012B + 2 × TLV7031); hardware charge/discharge interlock Q_IL1 (G_D) + Q_IL2 (P_D) on /CE | §6c, §6c-L, §6e P10/P15 |")
    pr(f"| 3 Supply loss → TRIP; D_Q; retry tolerance | series chain of OK-high comparators into FETs; two reservoirs, two trip nodes, "
       f"Q_K1/Q_K2: losing either reservoir trips via the other; D_Q and the LVC1G123 removed; hold tw {tw[0]:.2f}–{tw[1]:.2f} s over full "
       f"tolerance; chain ≤ {chain_t()*1e6:.0f} µs at the lowest V_B | §6c, FMEA |")
    pr("| 4 Q-10A | per the ruling: firmware PACK+ stop not credited; charger feed into a PACK+ short stated as a residual for rev 10 (V19) | §6c, §7 |")
    pr(f"| 5 Must trajectory | BT1 refill as a power trajectory at the true BT1 limits ({BT1_V_MAX} V, {BT1_I_MAX*1e3:.0f} mA), worst start "
       f"scanned, {N_RAMP} admission ramps; store cap re-derived to **{LED_STORE_CD} cd/m²** (UX pre-accepted ≥ 250) | §3 |")
    pr(f"| 6 Charge timing | re-grant = t_on + consumer restart ({T_REGRANT*1e3:.0f} ms); observation window {T_OBS*1e3:.0f} ms; /CE pull-up "
       f"current in the branch; BT1 READY at the 2.292 V low edge | §5 |")
    pr("| 7 Wording | 16 VA normal / 17 VA fault; rev-9 figures historical; 'zero BT1 modelling delta'; low-line covers the boot state only | §6f, §7 |")
    pr(f"| 8 Install-by and holds | VDL max is the **earliest** IC power-down; install-by **21 days** conditional (calculated "
       f"{FW4['install_by']:.1f} days); H-LOT-SRC, fallback IC and EL-4 kept as distinct holds | §6d |")
    pr(f"\n**Must at the {LED_STORE_CD} cd/m² cap (worst of 15/25 °C, EOL, full BT1 debit):** η 0.80 **{FW4['m80']:+.1f} s**, "
       f"η 0.85 **{FW4['m85']:+.1f} s** over 15 min (pass ≥ +60 s). B-E1 (efficiency bench gate, floor η 0.80) stays release-blocking.\n")
    pr(f"Recharge with BT1 READY worst case {T_BT1_READY/60:.2f} min: worst margins (a) {w5['a']:.0f} s, (b) {w5['b']:.0f} s, (c) {w5['c']:.0f} s.\n")
    pr("**Part count (protection + permit blocks; decoupling excluded) [C, hand count from §6a, §6c, §6c-L, §6e]:**\n")
    pr("| Block | Round 8 | Round 9 | Change |\n|---|---|---|---|")
    for blk, a_, b_, ch in (
            ("Permits (§6e)", 43, 60, "per-direction packages: 2 × TPS3831G33, 4 × AUP1G08, 2 × AUP1G11, 2 × TLV3011B, 2 × DMN63D8LDW clear; − SN74LVC08A, − AUP2G08, − LVC1G38 NAND"),
            ("Charge permit / interlock (§6a)", 7, 7, "/CE series Q_CE1/Q_CE2 + interlock Q_IL1/Q_IL2 in 2 duals replace the NAND path"),
            ("Kill chain (§6c)", 20, 33, "− TLV7034, − LVC1G123, − D_OR/D_Q; + UVK TLV3012B, + hold TLV3012B + AUP1G74, + 4 chain FETs + Q_H, + 2 reservoirs, + BAT54C, + Q_K2"),
            ("LOT (§6c-L)", 14, 22, "+ 2 × TLV7031, + Q_INV2/Q_BY bypass with 10 M/C_BYP; − AUP1G08"),
    ):
        pr(f"| {blk} | {a_} | {b_} | {ch} |")
    pr("| **Total** | **84** | **122** | +38: the price of no shared package and fail-to-trip on supply loss (rulings 2 and 3) |")
    pr("| Readback (counted separately) | — | 10 | 4 × 10 k into U150 P0.3–P0.6, ADS1115 at 0x49, PACK+ 1 M/1 M, I_PACK 10 k/100 nF, STAT 330 k, /PG 100 k |\n")
    pr("**Simplifications considered and rejected:** merging comparators (round 8) created the common-cause faults ruling 2 forbids; "
       "dropping BST2, UVK, LOT or U_P each loses a stated bound (round 8 list stands); an integrated load switch with an edge-armed, "
       "reset-cleared permit was not found.\n")
    pr("**Holds carried (distinct):** H-LOT-SRC (LPV821 second source, pre-freeze); fallback protection IC (pre-freeze); **EL-4**; "
       "H-STORE-SRC; H-STORE-LIFE; Eaton items as conservative assumptions plus sample inspection (vent at either end).\n")
    pr("**[E]/[U] items to close:** hold edge capture (EL-2/B-S3); consumer stop times (B-PM); C_T ≤ 100 pF; TLV7031 tPD bound "
       "(typical only); DMN63D8LDW RDS; TPS3831 transient response (typical); TLV3011B/TPS3831G33/AUP1G11 stock.\n")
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
    pr("| V6 | Charger sequencing | BQ25173 /CE off by default (4.7 k pull-up to V_PRE; low only via Q_CE1 ∧ Q_CE2, round 9); TPS61023 EN = VBR_OK (V_PRE timing → #8); never overlap WIN or the U90 inrush; V_PRE "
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
    pr("| V15 | Readback (round 9) | U150 P0.3 PE2_C, P0.4 PE2_D, P0.5 G_C, P0.6 G_D (10 k series); ADS1115 at 0x49: AIN0 PACK+ (1 M/1 M), AIN1 I_PACK (10 k/100 nF), AIN2 STAT (330 k), AIN3 /PG (100 k) | delta request (#10) |")
    pr("| V16 | Permit inputs: CHG_CMD = GPIO55, DISCH_CMD = GPIO54 (dynamic, §6e); WDO_N 1 MΩ pull-down in stub B; TPS3430 VDD and WDO pull-up (≤ 100 kΩ) on V_SYS (#10) | 0 extra GPIO | design |")
    pr(f"| V17 | Cell-side direct draw of the round-9 protection (3 × TLV3012B, 2 × TLV7031, chain, hold, LOT) | standing ≤ {BST2_LEAK*1e6:.1f} µA (typ "
       f"{prot_leak(True)*1e6:.1f}) (in V8); after a trip, for tw: R_H ≤ {IC['vcu'][2]/HOLD['r']/0.99*1e6:.1f} µA + DO contention ≤ {i_do*1e3:.2f} mA | [S/C] |")
    pr(f"| V17b | Replenishment of V8 by the charger (line side, dark) | ≤ {(leak_cell + LEAK_ON)*VF/0.7*1e3:.3f} mW average "
       f"(I × {VF} V / η 0.7), inside the existing dark-charge allowance | [C] |")
    pr(f"| V18 | BT1 order / interlock | BT1 outside the store permits (CHG_INH default charge-allowed, #10); store: no charge until "
       f"BT1 READY + {T_HANDOFF:.0f} s; READY loss → CHG_CMD stopped, **BT1 + store charge overlap ≤ {FW4['t_off_e2e']*1e3:.0f} ms** "
       f"(→ #8 line transient); BT1 tail ≤ {T_BT1_TAIL:.0f} s; B-I1 and the DISCH OR withdrawn (E2 3.022 VA ≤ 3.25 VA) | design |")
    pr(f"| V19 | Line, first second, faults | limits **16 VA first second (normal), 17 VA fault**; rev-9 16.94 / 5.085 VA are historical "
       "baselines; first second: **zero BT1 modelling delta**; low-line (boot state only): E2 valley 16.22 V at 17.5 VAC / 4 Ω < V_LL min "
       f"16.33 V → #8; V_PRE timing (TPS61023 EN = VBR_OK) → #8; fault: charger into a PACK+ short ≤ the V3 branch "
       f"(≤ {V_PRE_HI*I_SET[2]:.2f} W at the site) while the charge heartbeat runs — firmware PACK+ stop **not credited**; a hung "
       f"MCU drops the grant ≤ {FW4['t_off_e2e']*1e3:.0f} ms; pass short ≤ I_OS max. **Inputs only; no pass claim.** | [C] |")
    pr("| V20 | New cell-domain parts (round 9) | TLV3012BIDBVR ×3 (BST2, UVK, hold), TLV7031DBVR ×2 (LOT-S, LOT-I), LPV821DBVR (U_A), "
       "SN74AUP1G74 (hold), DMG1012T ×9 (Q_BST2, Q_UVK, Q_LOTS, Q_LOTI, Q_H, Q_K1, Q_K2, Q_INV2, Q_BY), DMN2041L-7 ×4 (Q_OV, Q_EN1–3) "
       "+ Q_INV, BAT54C (T1/T2), BAT54S + BAT54 (hold), R_B1/R_B2 1 k + C_B1/C_B2 22 µF, R_T1/R_T2 1.00 M, 10 M gate pull-downs ×5, "
       f"R_H 1.00 M + C_H 10 µF X7R, UVK 866 k / 1.00 M 0.1 % + 220 pF; LOT string {lot_net()['r_t']/1e6:.3f} M / "
       f"{lot_net()['r_m']/1e6:.3f} M / {lot_net()['r_b']/1e3:.0f} k 0.1 %, gain 1.00 M / 10.0 k, τ_D 100 k + 1.0 µF, IDLE_SEL "
       "470 k + 22 µF + 22 Ω, BYP 10 M. **Removed:** TLV7034, SN74LVC1G123, RB751S40 ×5, AUP1G08 (U_G) | design |")
    pr("| V21 | Permit block (§6e) | per direction: TPS3831G33, AUP1G08 ×2, AUP2G17, AUP1G14, TLV3011B, AUP1G74, AUP1G11, DMN63D8LDW, "
       "BAT54S, BAT54, C0G/X7R as §6e; shared: DMN63D8LDW ×2 (/CE packages A, B), 1 M WDO_rx, 4.7 k /CE, 100 k BLOCK; **removed:** "
       "SN74LVC08A, AUP2G08, LVC1G38; 3V3 load in V7 | design |")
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
