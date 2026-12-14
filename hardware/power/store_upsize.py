"""Energy-store upsizing study, round 4 (issue #9). Calculated, not measured.

Round 4 (review #9 7712802201, rulings 7712748808, mechanical 7713123966): independent reverse blocking
(LM66100) in the discharge path with its RON(V) in the runtime; low-R DMP1022 switches; Schurter UMT 250
3.15 A fuse (200 A interrupt) plus an INA186 + TLV7042 electronic over-current trip into a retained latch;
second independent UV supervisor; both comparator edges (symmetric hysteresis); NTC window with tolerance,
attachment offset and lag; UV burst-dip residual in the reserve; firmware V5/V15 declaration with ADC and
ESR tolerance; sequence-based recharge (RX cap until V15, BT1 priority); rev 10 VA inputs against the
rev 9 baseline (I_OS 360/406/459 mA).

Earlier scope (round 3: #9 7711635215, 7711782989; UX #9 7711679764):
  - 1 x Eaton HSH1840-3R8857-R lithium-ion capacitor (LIC) at a 3.35 V float in the HV1840 slot.
  - Must: >= 15 min of active-touch screen at EOL over 15-35 C ambient, hold-up overlap bounded.
    Should: >= 10 min at 5 C. Below 5 C: best effort (DU7 line-only).
  - Reserve >= 60 s at the 40 cd/m2 degraded ceiling; runtime also stated at 400 cd/m2.
  - Recharge (UX-2): >= 5 min restored in <= 10 min dark in every dark state; full <= 60 min from the
    end of a 15 min session; from the cut-off, >= 5 min restored in <= 30 min. FW-2 defers the hold-up
    (BT1) recharge while the store is below its 5-minute point; dark continuous RX is bounded by a FW rule.
  - Protection: independent charge isolation, hardwired NTC inhibit, guarded restart, storage policy,
    fuse clearing, reverse-current isolation; VA deltas against contract rev 9.
Closes review #9 7711768605 findings F1-F7 as far as a calculation can (F2 and F6 are holds).

Imports buffer.py (throttle, VBUCK, loads, LED driver) and envelope.py; reads store_prices.json
(exact-MPN availability snapshot from store_prices.py). stdlib only:
  python store_upsize.py > store_upsize.out.md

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

# =============================================================== 1. load envelope
RX_W = 0.394            # continuous Wi-Fi RX, rail W [C holdup_e2.py / rework.py RX]
TX_W = TX_mA(0.377)     # 21 dBm TX burst, rail W (377 mA + 10 %) [S S31 DS v0.6 Tab 5-5 via envelope.py]
TXAVG = B.L["TXAVG"][0] # 2 % TX already inside REST_AWAKE / REST_DARK [C buffer.py]
D_TX = 0.05             # FW-TX1: TX airtime <= 5 % in every 200 ms window [S contract line-cap row]
RADAR_AWAKE, RADAR_DARK = 2.96e-3, 17.18e-3   # W at VBUCK max, radar island on VBUCK [C cr3_radar.out.md s4]
P_SET = {"L1 1.30 W": 1.30, "contingency 1.232 W": 1.232}   # throttle set points [S contract L1]
ETA_SB = 0.85           # TPS63802 store -> V_BR bound [E: SLVSEU9D Fig 10-9 reads 0.90-0.93 typ; no published minimum]
ETA_SENS = (0.80, 0.85, 0.90)
VBR_REG = (3.00*0.99*0.998, 3.00, 3.00*1.01*1.002*1.01)   # TPS63802 V_BR set: FB +-1 %, 0.1 % divider, +1 % PFM [E]
CD_PER_MA = 300/78      # 78 mA = the 300 cd/m2 floor on the minimum panel; linear in current [E, buffer.py / UX]


def led_w_cd(cd):
    """Driver input W at V_BR for a luminance, linear in LED current [E]."""
    return LED_mA(cd/CD_PER_MA)*0.85/0.83          # same driver basis as buffer.led_w [C buffer.py]


LED_300_W = B.led_w(B.LED_FLOOR)     # 78 mA, the store backlight cap (UX: min(user, ALS, night cap, 300))
LED_400_W = led_w_cd(400)            # UX: state the EOL runtime at 400 cd/m2
LED_DEG_W = led_w_cd(40)             # UX ruled degraded ceiling 40 cd/m2 (~10.4 mA)
T_REQ, T_SHOULD = 900.0, 600.0


def radio(rx_frac=1.0):
    """Average radio rail W: TX for D_TX of the time, RX for rx_frac of the rest."""
    return (1 - D_TX)*rx_frac*RX_W + D_TX*TX_W


ACT = B.REST_AWAKE - TXAVG + radio() + RADAR_AWAKE
ENVELOPES = [  # key, label, rest W (VBUCK side, includes radar)
    ("LEG", "round 1 legacy: REST awake (2 % TX, no RX), no radar", B.REST_AWAKE),
    ("ACT", "active touch: contract radio (continuous RX + 5 % TX), radar AWAKE", ACT),
    ("ACT+H", "ACT + hold-up (BT1) recharge 0.176 W for the whole session (overlap bound)", ACT + B.L["HOLDCHG"][0]),
]
BT1_F, BT1_V, BT1_VLO = 15.0, 2.5, 0.0   # hold-up cell F, TPS61094 charge target V, empty (bound) [S buffer.py / envelope.py CHG]
BT1_I = 0.050*0.8                        # TPS61094 ICHG 50 mA -20 % [S SLVSFH6C ICHG_ACY via envelope.py]


def branch_w(rest, p_set):
    """Line power into V_BR while throttled: (I_CAP min - I_rest) x V_BR min; >= 0 [C buffer.py s5 method]."""
    imin = B.throttle(p_set)[0]
    return max(0.0, imin - rest/B.VBUCK_MIN)*VBR_REG[0]


def p_cell(led_w, rest, p_set, eta=ETA_SB):
    """Store terminal power (into the TPS63802) for a backlight load at V_BR."""
    return max(0.0, led_w - branch_w(rest, p_set))/eta


# =============================================================== 2. stores
PARTS = {
 "HSH1840": dict(mpn="HSH1840-3R8857-R", c=850, tol=0.20, esr=0.070, leak=70e-6, tmax=70, tmin=-25, vmin=2.2, vrated=2.5,
                 wh=0.967, isc=54.3, icont=4.25, vsurge=4.35, src="Eaton ELX1491 (01/2025)"),
 "HS1225": dict(mpn="HS1225-3R8127-R", c=120, tol=0.20, esr=0.200, leak=7e-6, tmax=70, tmin=-15, vmin=2.2, vrated=None,
                wh=0.160, isc=19, icont=0.6, vsurge=4.0, src="Eaton TD 11043 (11/2021)"),
 "HS1625": dict(mpn="HS1625-3R8227-R", c=220, tol=0.20, esr=0.100, leak=12e-6, tmax=70, tmin=-15, vmin=2.2, vrated=None,
                wh=0.293, isc=38, icont=1.1, vsurge=4.0, src="Eaton TD 11043 (11/2021)"),
}
EOL_C, EOL_ESR = 0.70, 2.0      # endurance end criteria dC <= 30 %, ESR <= 200 % [S ELX1491 life row]
ESR_MIN_F = 0.5                 # no published minimum ESR; fault-current basis 0.5 x initial max [E]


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


# =============================================================== 3. thresholds
FB_LO, FB_HI = 0.99*0.998, 1.01*1.002       # BQ25173 FB 0.8 V +-1 % [S SLUSDY6 6.5], 0.1 % divider
VF = 3.35                                   # design float, round 3 [E design: smallest 50 mV step meeting the Must at 15 C]
UV_NOM, UV_TOL, UV_HYS = 2.60, 0.015, (0.075, 0.125)   # TPS3840PL26: VIT- +-1.5 %, VHYS 75-125 mV (1.6-3.0 V) [S SNVSB03E 6.5]
OV2_NOM, OV2_HYS = 3.40, (0.175, 0.225)     # TPS3840PL34 on the cell: VHYS 175-225 mV (3.1-4.9 V) [S SNVSB03E 6.5]
REF_V = 2.500                               # REF35250QDBVR [S SNAS809C]
REF_ERR = 0.0005 + 12e-6*50 + 40e-6         # +-0.05 % initial, 12 ppm/C over 25 +-50 C, 40 ppm / 1000 h [S SNAS809C]
CMP_VIO, CMP_HYS = 0.008, (0.003, 0.025)    # TLV7042 VIO max, VHYS min/max, -40..125 C [S SLVSE13J 5.9]
DIV_ERR = 0.001                             # 0.05 % resistor pair (e.g. 0.05 % thin film), worst ratio [E design]
OV1_NOM = 3.50                              # comparator OV on the cell [E design]
ADC_TOL = 0.0065                            # cell sensing: ADS7953 (offset 3.5 + gain 2 + INL 1 LSB of 4096, at 68 % FS) 0.23 % [S SLAS605C 7.5]
                                            # + REF3125 0.2 % initial + 20 ppm/C x 50 K [U: datasheet fetch failed] + 0.05 % divider pair 0.1 % [E]
DEG_S, RES_FLOOR_J = 60.0, 0.779            # UX reserve s at 40 cd/m2 [UX #9 7711679764]; contract L5 reserve J [S]
# Environment (Stefan, #9, round 4 change): room 0-25 C powered or unpowered, never below freezing, never above 25 C.
# Cell (can) temperature = room + self-heating rise. Mechanical-concept s7 [C, order of magnitude]: mean internal rise ~4 K at
# 0.8 W, ~9 K at 1.7 W (h ~9 W/m2K, ~5.3 K/W). Dark idle ~0.8 W -> 4 K; worst steady 1.7 W + charger BQ25173 0.40 W + Q90 0.21 W
# (power-arch B7) ~2.3 W -> 12 K. Runtime credit uses half the idle rise (the screen-on session itself dissipates more) [E].
RISE_MIN, RISE_NOM, RISE_MAX = 2.0, 4.0, 12.0   # K [E from mechanical s7]; bench TH2 / P-BUF7 replaces them
ROOM_MUST, ROOM_SHOULD, ROOM_MIN, ROOM_MAX = (15, 25), 5, 0, 25
T_RES = (ROOM_MAX + RISE_MIN, ROOM_MUST[0] + RISE_MIN, ROOM_SHOULD + RISE_MIN)   # cell C at which the reserve is enforced (EOL)
# UV sense filter (round 4, F4): 4.7 k (1 %) + 47 uF X5R into each TPS3840 VDD (the monitored input); tau min with -50 % C
# (tolerance + DC bias) [E design]. The series R adds IDD x R to the cell-referred trip (conservative direction).
UV_RF = 4.7e3
UV_TAU_MIN = UV_RF*0.99*47e-6*0.5
UV_RDROP = UV_RF*1.01*0.7e-6               # TPS3840 IDD max 0.7 uA [S SNVSB03E] x R -> cell-referred trip raised by <= this
T_BURST = 0.010                             # TX burst length bound inside a 200 ms window [E, FW-TX1 5 % of 200 ms]
UV_PASS = 1 - math.exp(-T_BURST/UV_TAU_MIN) # fraction of a burst dip that reaches the UV comparator [C]
C_MEAS_TOL = 0.10                           # firmware in-situ capacitance estimate (INA186 coulomb count / dV), used -10 % [E]
I_TAPER = 0.010                             # firmware 'full' = CV taper: store charge current < 10 mA (INA186) [E design]


def cmp_edges(vnom, div_err=None):
    """Cell-referred edges of a TLV7042 channel comparing a cell divider (ratio REF/vnom) with REF35250.
    TLV704x hysteresis is symmetric about the offset threshold: VTH + VOS +- VHYS/2 [S SLVSE13J 6.4.2].
    Returns dict(rise=(lo, hi), fall=(lo, hi))."""
    de = DIV_ERR if div_err is None else div_err
    k = REF_V/vnom
    lo = lambda x: x/(k*(1 + de))
    hi = lambda x: x/(k*(1 - de))
    rmin, rmax = REF_V*(1 - REF_ERR) - CMP_VIO, REF_V*(1 + REF_ERR) + CMP_VIO
    return dict(rise=(lo(rmin + CMP_HYS[0]/2), hi(rmax + CMP_HYS[1]/2)),
                fall=(lo(rmin - CMP_HYS[1]/2), hi(rmax - CMP_HYS[0]/2)))


def cmp_rise(vnom):
    return cmp_edges(vnom)["rise"]


def pick_vok():
    """Lowest nominal V_OK (1 mV grid) whose falling AND rising edges are >= 2.500 V (HSH minimum rated working)."""
    v = 2.50
    while cmp_edges(v)["fall"][0] < 2.500:
        v = round(v + 0.001, 3)
    return v


V_OK = pick_vok()
UV_LO, UV_HI = UV_NOM*(1 - UV_TOL), UV_NOM*(1 + UV_TOL)


def lm_ron(v):
    """LM66100 RON max (-40..85 C, 200 mA) vs VIN, linear between (1.8 V, 210 mOhm) and (3.6 V, 125 mOhm),
    flat outside [S SLVSEZ8A 6.5; interpolation E]."""
    v = min(max(v, 1.8), 3.6)
    return 0.210 + (v - 1.8)*(0.125 - 0.210)/1.8


def discharge(c, esr, v0, v_stop, p, dt=0.25, tmax=7200, rp=None):
    """Constant-power discharge of an ideal C + cell ESR + discharge-path R. p is the converter input power.
    Path (round 4): fuse + R_SENSE + Q_D + LM66100 RON(V) + traces; RON is evaluated at the loaded voltage of the
    previous step (rp=None), or a fixed rp is used. The UV supervisors sense the cell terminal (ahead of the fuse),
    so the stop test is on v - i*esr. Returns (t_s, ocv_end, i_end, collapsed)."""
    v, t, i = v0, 0.0, 0.0
    if p <= 0:
        return tmax, v, 0.0, False
    while t < tmax:
        rt = esr + (R_DIS_FIX + lm_ron(v - i*(esr + R_DIS_FIX + 0.2)) if rp is None else rp)
        disc = v*v - 4*rt*p
        if disc <= 0:
            return t, v, i, True
        i = (v - math.sqrt(disc))/(2*rt)
        if v - i*esr <= v_stop:
            return t, v, i, False
        v -= i*dt/c
        t += dt
    return t, v, i, False


def cell(keys, t_amb, life):
    c0, cmax, r0 = combo(keys)
    cf, rf = cold(t_amb)
    if life == "eol":
        return c0*cf*EOL_C, r0*rf*EOL_ESR
    if life == "new-max":
        return cmax*cf, r0*rf
    return c0*cf, r0*rf


def uv_dip(r, v):
    """Residual TX-burst dip at the UV comparator: burst step (TX - RX)/eta at the cell, x cell ESR, x UV_PASS [C]."""
    return (TX_W - RX_W)/ETA_SB/v*r*UV_PASS


def score(keys, vf, t_amb, life, rest, p_set, led=None, eta=ETA_SB, ures=None):
    """Seconds of active screen from float (min) to V_RES (max, loaded), and the reserve after it. The reserve ends at
    the UV trip max plus the filtered TX-burst dip (the trip can fire on a burst) [C]."""
    c, r = cell(keys, t_amb, life)
    led = LED_300_W if led is None else led
    p = p_cell(led, rest, p_set, eta)
    vres = ures if ures is not None else v_res(keys, vf)
    t, ocv, i, col = discharge(c, r, vf*FB_LO, vres*(1 + ADC_TOL), p)
    ocv_r = vres*(1 - ADC_TOL) + i*r
    p_deg = p_cell(LED_DEG_W, rest, p_set, eta)
    uv_stop = UV_HI + UV_RDROP + uv_dip(r, UV_HI)
    tr, _, _, _ = discharge(c, r, ocv_r, uv_stop, p_deg)
    tr0, _, _, _ = discharge(c, 1e-3, vres*(1 - ADC_TOL), UV_HI, p_deg)    # ESR -> 0 corner
    v0 = min(ocv_r, vres*(1 - ADC_TOL))
    return dict(t=t, ocv=ocv, i=i, collapsed=col, c=c, r=r, p=p, tres=min(tr, tr0), p_deg=p_deg,
                e_res=0.5*c*(v0**2 - uv_stop**2), uv_stop=uv_stop)


_VRES = {}


def v_res(keys, vf=VF):
    """Lowest V_RES (10 mV grid) whose reserve meets DEG_S and RES_FLOOR_J at EOL for every T_RES ambient,
    worst set point (1.232 W) and the ACT envelope."""
    k = (tuple(keys), vf)
    if k in _VRES:
        return _VRES[k]
    v = round(UV_HI + 0.01, 2)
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


# =============================================================== 4. life (sensitivity only: hold H-STORE-LIFE)
K_V = {"central 0.212 V/doubling": 0.212, "weak 0.33 V/doubling [E]": 0.33, "no voltage benefit (floor)": None}
SUP_H = 1000.0          # h at 3.8 V and 70 C to dC <= 30 %, ESR <= 200 % [S ELX1491]


def life_y(part, vf, t, k):
    h = SUP_H*2**((PARTS[part]["tmax"] - t)/10.0)
    if k:
        h *= 2**((3.8 - vf*FB_HI)/k)
    return h/8766.0


# =============================================================== 5. charger
V_PRE = 3.76                                  # TPS61023 output (BQ25173 input), round 3 [E design: min >= float max + VSLEEP]
V_PRE_LO = V_PRE*0.975*0.998                  # VREF 580 mV min (-2.5 %) [S SLVSF14B 6.5], 0.1 % divider
V_PRE_HI = V_PRE*1.025*1.002*(601/595)        # VREF 610 mV max, + the PFM typ offset 601/595 as a bound [S typ / E bound]
ETA_PRE = 0.85                                # TPS61023 3.25-3.5 V -> 3.72 V, 0.1-0.2 A [E lower bound]
V_BR_DPM = 3.25                               # V_BR regulation point of the charge-current loop [E design]
V_BR_FREE = B.V_BR_LMIN                       # 3.30 V: V_BR with the throttle out of limit [S buffer.py]
IQ_IN = 0.6e-3 + 0.1e-3                       # BQ25173 IQ_IN max charging [S SLUSDY6] + TPS61023 [E]
VSLEEP = 0.175 + 0.080                        # BQ25173 VSLEEPZ max + hysteresis [S SLUSDY6 6.5]
R_FUSE = (0.015, 0.030, 0.095)                # Schurter UMT 250 3.15 A: min [E: 0.5 x typ, ask S-1], typ 95 mV / max 300 mV at In
                                              # -> 30 / 95 mOhm hot [S Schurter typ_UMT_250 voltage drop]
R_QSW = 0.022                                 # DMP1022UFDF RDS(on) max 19 mOhm at VGS -2.5 V (25 C) [S DS36624 Rev 6] x 1.15 for <= 45 C [E];
                                              # gates pulled to 0 V, so |VGS| >= the UV trip min 2.56 V while conducting
R_QCI = 2*R_QSW                               # Q_CI back-to-back pair
R_PATH = R_FUSE[2] + R_QCI + 0.010            # charge path: fuse max + Q_CI + traces [E]
E96 = B.E96


def i_branch(i_chg, vbr):
    return V_PRE_HI*i_chg/(ETA_PRE*vbr) + IQ_IN


def i_avail(p_set, rest_dark, hold=False):
    i = B.throttle(p_set)[0] - rest_dark/B.VBUCK_MIN
    if hold:
        i -= B.L["HOLDCHG"][0]/B.VBUCK_MIN
    return i


def rest_dark(d_rx=None):
    """Dark REST (VBUCK side, incl. radar). None = contract REST_DARK (2 % TX). d_rx = RX duty under the
    bounded-RX FW rule, with TX at the FW-TX1 5 % cap."""
    if d_rx is None:
        return B.REST_DARK + RADAR_DARK
    return B.REST_DARK - TXAVG + radio(d_rx) + RADAR_DARK


def pick_riset(i_min_req):
    """Largest E96 R_ISET (lowest current) whose minimum current (K 270, R +1 %) is >= i_min_req. At the
    high-K corner the charger may ask for more than the branch has; the V_BR loop then limits it (by design)."""
    best = None
    for dec in (1e3, 10e3):
        for m in E96:
            r = m*dec
            if r < 375 or r > 30e3:
                continue
            if 270/(r*1.01) >= i_min_req and (best is None or r > best):
                best = r
    return best


def i_needed_cutoff(margin=1.05):
    """Charge current that restores 5 min from the UV trip min in 30 min for a new max-C cell at 25 C."""
    c, r = cell(["HSH1840"], 25, "new-max")
    v5 = v_for(c, r, p_cell(LED_300_W, ACT, 1.232), v_res(["HSH1840"])*(1 + ADC_TOL), 300)
    return margin*c*(v5 - UV_LO)/1800.0


R_ISET = None
I_SET = None


def set_riset():
    """Round 4: R_ISET held at the round-3 1.91 k (140/157/175 mA) so the rev 10 charger draw stays bounded; the
    sequences in s5b score it. i_needed_cutoff() is reported for reference only."""
    global R_ISET, I_SET
    R_ISET = 1.91e3
    I_SET = tuple(k/r for k, r in zip(B.KISET, (R_ISET*1.01, R_ISET, R_ISET*0.99)))


def i_chg_guar(p_set, rest, hold):
    ia = i_avail(p_set, rest, hold)
    return min(I_SET[0], max(0.0, (ia - IQ_IN)*ETA_PRE*V_BR_DPM/V_PRE_HI))


def recharge(c, r, v0, vreg, rest, v5, p_set=1.232, fw2=True, dt=1.0, t_end=None, v_target=None, tmax=4*3600):
    """CC/CV charge at the guaranteed current. FW-2: the hold-up recharge is deferred while OCV < v5 and
    assumed to run (bound) from then on. Returns (t, ocv)."""
    v, t = v0, 0.0
    while t < tmax:
        if t_end is not None and t >= t_end:
            break
        if v_target is not None and v >= v_target:
            break
        hold = (v >= v5) if fw2 else True
        i = min(i_chg_guar(p_set, rest, hold), max(0.0, (vreg - v)/(r + R_PATH)),
                max(0.0, (V_PRE_LO - v)/(B.RON_CHG + r + R_PATH)))
        if i <= 1e-6:
            return float("inf"), v
        v += i*dt/c
        t += dt
    return t, v


def v_for(c, r, p, v_stop, secs):
    """OCV from which a constant-power discharge lasts `secs` to the loaded v_stop."""
    lo, hi = v_stop, 3.8
    for _ in range(40):
        m = (lo + hi)/2
        if discharge(c, r, m, v_stop, p, dt=0.5, tmax=secs + 5)[0] >= secs:
            hi = m
        else:
            lo = m
    return hi


# =============================================================== 6. protection / VA
C_VBR_ADD = 54e-6        # raw V_BR capacitance added: TPS63802 COUT ~44 uF + TPS61023 CIN 10 uF [E]; owner subtracts removed U94 C
I_OS = (0.360, 0.406, 0.459)   # TPS2553 RILIM 64.9 k, rev 9 baseline [S hw/cr3-radar @ 0253714 va_rev9.out.md]
I_CHG_S5 = (0.135, 0.165)      # S5 baseline BQ25173 charge current band on V_BR [S energy-buffer.md]
TPS3840_IDD = 0.7e-6           # per supervisor max [S SNVSB03E]
LEAK_BOARD = 4*TPS3840_IDD + 0.3e-6 + 1.0e-6 + 0.5e-6   # UV1, UV2, OV2, PL24 [S]; LM66100 IQ [S]; cell-powered gate [E]; FET off [E]
P_3V3_ITEMS = [  # always-on 3V3 adds (REST side, outside U90)
    ("3 x TLV7042 + 1 x TLV7041 (V_OK/OV1, OC fast/slow, NTC cold/hot, reverse), 7 ch x 0.9 uA max", 3.3*7*0.9e-6, "S SLVSE13J"),
    ("REF35250 IQ max", 3.3*1.3e-6, "S SNAS809C"),
    ("INA186A3 IQ max -40..125 C 90 uA", 3.3*90e-6, "S SBOS318B 6.5"),
    ("SN74LVC1G74 latch + 1G11 gate, ICC bound 10 uA each", 3.3*20e-6, "S/E: LVC ICC max 10 uA"),
    ("NTC divider, worst at 70 C (10 k + NTC)", None, "C"),
    ("NTC threshold string 200 k", 3.3**2/200e3, "E design"),
]
P_CELL_DIV = 2*3.35**2/1e6   # V_OK + OV1 dividers on the cell, 2 x 1 M, bottom switched on by 3V3 (only while 3V3 is up) [E design]
FUSE = dict(mpn="3403.0171.11", fam="Schurter UMT 250 T 3.15 A", i_n=3.15, i2t_melt=11.6, ir=200.0, v=63, ir_iec=100.0,
            src="Schurter typ_UMT_250 (UL 200 A @ 63 VAC/DC; IEC 100 A @ 125 VDC; I2t at 10 In)")
R_QD = 2*R_QSW           # Q_DA + Q_DB back-to-back (common source): blocks both directions when off [design]
R_SENSE = 0.010          # INA186 shunt, 1 % [E design]
R_TRACE_DIS = 0.010      # discharge-path copper [E]
R_DIS_FIX = R_FUSE[2] + R_QD + R_SENSE + R_TRACE_DIS    # + LM66100 RON(V) in discharge() [C/E]
R_DIS = R_DIS_FIX + lm_ron(2.6)                          # bound at the cut-off, for fault tables
R_TRACE = 0.005          # cell pad to fuse to the short, minimum [E]
CT_DELAY = 0.35          # TPS3840 CT release delay (UV2) [E design]
# electronic OC trip: INA186A3 (gain 100) on R_SENSE, two TLV7042 channels vs REF35 taps
INA_G, INA_GERR, INA_VOS = 100.0, 0.01, 50e-6    # INA186A3: gain 100, EG +-1 % max, VOS +-50 uV max [S SBOS318B 6.5]
INA_REF = 0.300                                   # INA186 REF pin from a REF35 tap: bidirectional, 0 A -> 0.30 V [E design]
OC_REV = -0.100                                   # reverse-current trip, A nominal [E design]
OC_FAST, OC_SLOW = 2.0, 0.5                      # A nominal [E design]
OC_TAU = (0.050*0.8, 0.050*1.2)                  # slow-trip RC 50 ms +-20 % [E]
T_REACT_FAST = 25e-6                             # INA186 step + TLV7042 tPD + latch + gate turn-off bound [E]

# --------------------------------------------------------------- NTC charge window (F4)
NTC_R25, NTC_B, NTC_RTOL, NTC_BTOL = 10e3, 3988.0, 0.01, 0.01   # B57861S0103F040 [S TDK S861]; Beta model [E: R/T 8016 not tabled]
NTC_RPU, NTC_RPU_TOL, NTC_STR_TOL = 10e3, 0.01, 0.001          # pull-up 1 %, threshold string 0.1 % ratio [E design]
V33_MIN = 3.2                                                   # VIO/VHYS referred to the ratio at the lowest 3V3 [E]
COLD_CAN, HOT_CAN = 5.0, 55.0         # can limits for charging [E: lead F1 5 C Should; hot 55 C chosen under 70 C max]
COLD_CAN_ALT = 0.0                    # option for the lead: cold edge for a 0 C can (Eaton rates operation -25..+70 C with no separate
                                      # charge-temperature limit [S ELX1491]; low-current cold charge acceptability is E-3 [U])
NTC_OFFSET, NTC_LAG = 1.0, 2.0        # K: attachment offset (gap pad, clip) and lag at the slowest can ramp [E; bench gate]


def ntc_x(t, rf=1.0, bf=1.0, pf=1.0):
    r = NTC_R25*rf*math.exp(NTC_B*bf*(1/(t + 273.15) - 1/298.15))
    return r/(r + NTC_RPU*pf)


def ntc_t(x, rf=1.0, bf=1.0, pf=1.0):
    lo, hi = -60.0, 150.0
    for _ in range(60):
        m = (lo + hi)/2
        if ntc_x(m, rf, bf, pf) > x:     # x falls with T
            lo = m
        else:
            hi = m
    return (lo + hi)/2


def ntc_edges(t_nom):
    """Both comparator edges (T rising and T falling) of a ratiometric threshold set at t_nom, over R25, B, pull-up,
    string, VIO and VHYS corners. Returns (min, max) over all corners and both edges, plus per-edge ranges."""
    x0 = ntc_x(t_nom)
    edges = {"T rising": [], "T falling": []}
    for rf in (1 - NTC_RTOL, 1 + NTC_RTOL):
        for bf in (1 - NTC_BTOL, 1 + NTC_BTOL):
            for pf in (1 - NTC_RPU_TOL, 1 + NTC_RPU_TOL):
                for sf in (1 - NTC_STR_TOL, 1 + NTC_STR_TOL):
                    for vio in (-CMP_VIO, CMP_VIO):
                        for hy in CMP_HYS:
                            xt = x0*sf + vio/V33_MIN
                            edges["T rising"].append(ntc_t(xt - hy/2/V33_MIN, rf, bf, pf))   # x falling through lower edge
                            edges["T falling"].append(ntc_t(xt + hy/2/V33_MIN, rf, bf, pf))
    rng = {k: (min(v), max(v)) for k, v in edges.items()}
    allv = edges["T rising"] + edges["T falling"]
    return min(allv), max(allv), rng


def pick_ntc(cold_can=COLD_CAN):
    lim_cold = cold_can + NTC_OFFSET + NTC_LAG
    lim_hot = HOT_CAN - NTC_OFFSET - NTC_LAG
    tc = lim_cold
    while ntc_edges(tc)[0] < lim_cold:
        tc = round(tc + 0.1, 1)
    th = lim_hot
    while ntc_edges(th)[1] > lim_hot:
        th = round(th - 0.1, 1)
    return tc, th, lim_cold, lim_hot


# --------------------------------------------------------------- over-current trip window (F5)
def oc_window(i_nom, rising=True):
    """Trip-current window of an INA186A3 (gain 100, REF pin at INA_REF) + TLV7042 channel set for i_nom; both the INA REF
    and the threshold are REF35 taps (REF_ERR + DIV_ERR each). rising=True: trips as current rises through it (+VHYS/2);
    False: as it falls (reverse channel, -VHYS/2). Returns (lo, hi) in A."""
    e = REF_ERR + DIV_ERR
    vt = INA_REF + i_nom*INA_G*R_SENSE
    sgn = 1 if rising else -1
    n_hi = vt*(1 + e) - INA_REF*(1 - e) + CMP_VIO + sgn*(CMP_HYS[1] if rising else CMP_HYS[0])/2
    n_lo = vt*(1 - e) - INA_REF*(1 + e) - CMP_VIO + sgn*(CMP_HYS[0] if rising else CMP_HYS[1])/2
    g = [INA_G*(1 + x)*R_SENSE*(1 + y) for x in (-INA_GERR, INA_GERR) for y in (-0.01, 0.01)]
    vals = [n/gg + o for n in (n_lo, n_hi) for gg in g for o in (-INA_VOS/(R_SENSE*0.99), INA_VOS/(R_SENSE*0.99))]
    return min(vals), max(vals)


def i_normal(eta=ETA_SB, led=None):
    """Normal store current at the UV trip minimum (loaded terminal), ACT+H, 1.232 W: (base, burst step, V)."""
    led = LED_300_W if led is None else led
    p = p_cell(led, ACT + B.L["HOLDCHG"][0], 1.232, eta)
    v = UV_LO - p/UV_LO*R_DIS
    return p/v, (TX_W - RX_W)/eta/v, v


def filt_peak(base, step, tau, t_on=T_BURST, period=0.200):
    """Steady-state peak of a first-order filter driven by base + periodic burst steps."""
    return base + step*(1 - math.exp(-t_on/tau))/(1 - math.exp(-period/tau))


# --------------------------------------------------------------- firmware telemetry thresholds and sequences (F3)
T_BT1_READY = BT1_F*2.420/BT1_I        # empty -> READY (OCV 2.420 V) at ICHG min [C, contract BT1 READY]


def fw_thresholds(t_amb, life=None):
    """Firmware V5/V15 at the can temperature. life=None: the max over EOL and new-max (no capacitance knowledge, first
    charge). life given: firmware uses its in-situ capacitance estimate, taken C_MEAS_TOL low, and the EOL-max ESR at
    T, so the declaration is never optimistic for that cell [C/E]."""
    vres = v_res(["HSH1840"])*(1 + ADC_TOL)
    esr = combo(["HSH1840"])[2]*cold(t_amb)[1]*EOL_ESR
    out = []
    for secs in (300, 900):
        vv = []
        for lf in (("eol", "new-max") if life is None else (life,)):
            c, r = cell(["HSH1840"], t_amb, lf)
            c = c if life is None else c*(1 - C_MEAS_TOL)
            vv.append(v_for(c, max(r, esr), p_cell(LED_300_W, ACT, 1.232), vres, secs))
        out.append(max(vv))
    return tuple(out)


def fw_est(v, i, r_true, esr_fw):
    """Worst-low firmware OCV estimate while charging at i: ADC reads low by ADC_TOL, firmware divides by (1 + ADC_TOL)
    and subtracts i x ESR_fw (EOL max) -> always <= true OCV, and slowest to declare [C]."""
    return (v + i*r_true)*(1 - ADC_TOL)/(1 + ADC_TOL) - i*esr_fw


def charge_seq(c, r, v0, t_amb, d_cap, rx_until="V15", t0_bt1=None, t_end=None, tmax=4*3600, dt=1.0, p_set=1.232, life=None, cold_can=COLD_CAN):
    """Dark charging from OCV v0. Rules: no charge if the NTC window blocks; BT1 has priority while NOT_READY
    (t < t0_bt1, hold=True); BT1 top-off deferred until firmware declares V5, then bounded as running; dark RX duty
    <= d_cap until firmware declares rx_until ('V15' round 4, 'V5' the old FW-4), then continuous RX.
    Returns dict(t5, t15, v_end) with declaration times (s) from the start."""
    v5f, v15f = fw_thresholds(t_amb, life)
    esr_fw = combo(["HSH1840"])[2]*cold(t_amb)[1]*EOL_ESR
    r_tmin = combo(["HSH1840"])[2]*ESR_MIN_F*cold(t_amb)[1]
    vreg = VF*FB_LO
    tc_nom = pick_ntc(cold_can)[0]
    if t_amb < ntc_edges(tc_nom)[1]:
        return dict(t5=float("inf"), t15=float("inf"), v_end=v0, blocked=True)
    v, t, t5, t15 = v0, 0.0, None, None
    while t < tmax:
        if t_end is not None and t >= t_end:
            break
        bt1_pri = t0_bt1 is not None and t < t0_bt1
        hold = True if bt1_pri else (t5 is not None)
        rx_free = (t15 if rx_until == "V15" else t5) is not None
        rest = rest_dark(1.0 if rx_free else d_cap)
        i = min(i_chg_guar(p_set, rest, hold), max(0.0, (vreg - v)/(r + R_PATH)),
                max(0.0, (V_PRE_LO - v)/(B.RON_CHG + r + R_PATH)))
        if i <= 1e-6 and t5 is None:
            break
        est = fw_est(v, i, r_tmin, esr_fw)
        if t5 is None and est >= v5f:
            t5 = t
        if t15 is None and (est >= v15f or (i < I_TAPER and v > vreg - 0.05)):   # V15 or CV taper (full)
            t15 = t
        if t5 is not None and t15 is not None and t_end is None:
            break
        v += i*dt/c
        t += dt
    inf = float("inf")
    return dict(t5=inf if t5 is None else t5, t15=inf if t15 is None else t15, v_end=v, blocked=False)


def prices():
    try:
        return json.load(open(os.path.join(HERE, "store_prices.json")))
    except Exception:
        return None


# =============================================================== output
def fm(s):
    return "∞" if s == float("inf") else f"{s/60:.1f}"


def main():
    pr = print
    H = ["HSH1840"]
    set_riset()
    pr("`store_upsize.py`, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, "
       "[C] calculated, [E] estimate/design choice, [U] unverified proxy.\n")

    # ---------------- 1
    pr("## 1. Active-touch load envelope (F1)\n")
    pr(f"LED driver input at V_BR: 300 cd/m² store cap (78 mA) {LED_300_W:.3f} W; 400 cd/m² ({400/CD_PER_MA:.0f} mA) {LED_400_W:.3f} W; "
       f"40 cd/m² degraded ceiling ({40/CD_PER_MA:.1f} mA) {LED_DEG_W:.3f} W [C, linear {CD_PER_MA:.2f} cd/m² per mA, E]. Radio: RX {RX_W} W, "
       f"TX burst {TX_W:.3f} W, FW-TX1 {D_TX:.0%} → {radio():.4f} W. REST_AWAKE {B.REST_AWAKE:.4f} W minus its 2 % TX {TXAVG:.4f} W, plus "
       f"the radio term and the radar AWAKE share {RADAR_AWAKE*1e3:.2f} mW (radar on VBUCK, never on the store).\n")
    pr("| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W at cell, 300 cd/m², η 0.85 | at 400 cd/m² | J for 15 min (300) |")
    pr("|---|---|---|---|---|---|---|")
    for key, lab, rest in ENVELOPES:
        for pn, ps in P_SET.items():
            pr(f"| {key}: {lab} | {rest:.4f} | {pn} | {branch_w(rest, ps):.4f} | {p_cell(LED_300_W, rest, ps):.4f} | "
               f"{p_cell(LED_400_W, rest, ps):.4f} | {p_cell(LED_300_W, rest, ps)*T_REQ:.0f} |")
    t_bt1 = BT1_F*(BT1_V - BT1_VLO)/BT1_I
    pr(f"\nACT+H bound: the BT1 recharge (0.176 W) is assumed to run for the whole session. Physically it lasts ≤ 15 F × {BT1_V} V / "
       f"{BT1_I*1e3:.0f} mA = **{t_bt1/60:.1f} min** from empty at the minimum ICHG [C], and only after an outage or at boot.\n")

    # ---------------- 2
    pr("## 2. Thresholds, both edges (F1, F4)\n")
    e_vok = cmp_edges(V_OK)
    e_ov1 = cmp_edges(OV1_NOM)
    vok_lo, vok_hi = min(e_vok["fall"][0], e_vok["rise"][0]), max(e_vok["fall"][1], e_vok["rise"][1])
    ov1_lo, ov1_hi = e_ov1["rise"]
    ov2 = (OV2_NOM*(1 - UV_TOL) + OV2_HYS[0], OV2_NOM*(1 + UV_TOL) + OV2_HYS[1])
    fmin, fmax = VF*FB_LO, VF*FB_HI
    uvr = (UV_LO + UV_HYS[0], UV_HI + UV_HYS[1])
    pr(f"Comparators: TLV7042, VIO ±{CMP_VIO*1e3:.0f} mV, VHYS {CMP_HYS[0]*1e3:.0f}–{CMP_HYS[1]*1e3:.0f} mV, hysteresis symmetric about "
       f"VTH + VOS (edges at ± VHYS/2) [S SLVSE13J 5.9, 6.4.2]; REF35250 ±{REF_ERR:.3%} (initial + 12 ppm/°C over ±50 K + 1000 h drift) "
       f"[S SNAS809C]; divider ratio ±{DIV_ERR:.2%} (0.05 % pair) [E]. Supervisors TPS3840: VIT− ±1.5 %, VHYS 75–125 mV "
       f"(1.6–3.0 V), 175–225 mV (3.1–4.9 V) [S SNVSB03E 6.5].\n")
    pr("| Threshold | Function | Nominal V | Falling edge V (min–max) | Rising edge V (min–max) | Requirement | Result |")
    pr("|---|---|---|---|---|---|---|")
    pr(f"| Float | BQ25173 VREG | {VF:.3f} | — | {fmin:.3f}–{fmax:.3f} | < OV1 rise min, < OV2 trip min | "
       f"{'OK' if fmax < ov1_lo and fmax < ov2[0] else 'FAIL'} |")
    pr(f"| V_OK | charge permitted above (TLV7042 ch A) | {V_OK:.3f} | {e_vok['fall'][0]:.3f}–{e_vok['fall'][1]:.3f} | "
       f"{e_vok['rise'][0]:.3f}–{e_vok['rise'][1]:.3f} | both edges in [2.500, UV trip min {UV_LO:.3f}) | "
       f"{'OK' if vok_lo >= 2.5 and vok_hi < UV_LO else 'FAIL'} ({(vok_lo - 2.5)*1e3:+.0f} / {(UV_LO - vok_hi)*1e3:+.0f} mV) |")
    pr(f"| PL25 backstop (rejected) | cell-powered TPS3840PL25 in the Q_CI gate stack | 2.500 | {2.5*(1 - UV_TOL):.3f}–{2.5*(1 + UV_TOL):.3f} | "
       f"{2.5*(1 - UV_TOL) + 0.075:.3f}–{2.5*(1 + UV_TOL) + 0.125:.3f} | release max < UV trip min (recharge after a cut-off) | "
       f"{'OK' if 2.5*(1 + UV_TOL) + 0.125 < UV_LO else 'FAIL: blocks recharge after a cut-off; use PL24'} |")
    pl24 = (2.4*(1 - UV_TOL), 2.4*(1 + UV_TOL), 2.4*(1 - UV_TOL) + 0.075, 2.4*(1 + UV_TOL) + 0.125)
    pr(f"| PL24 backstop (alternative) | same | 2.400 | {pl24[0]:.3f}–{pl24[1]:.3f} | {pl24[2]:.3f}–{pl24[3]:.3f} | release max < UV trip min | "
       f"{'OK' if pl24[3] < UV_LO else 'FAIL'} ({(UV_LO - pl24[3])*1e3:+.0f} mV); trips ≤ {pl24[1]:.3f} V, i.e. below the 2.5 V rating "
       f"by ≤ {(2.5 - pl24[0])*1e3:.0f} mV, only after V_OK and firmware have both failed |")
    pr(f"| UV1 / UV2 | discharge cut-off, two independent TPS3840PL26 | {UV_NOM:.3f} | {UV_LO:.3f}–{UV_HI:.3f} | {uvr[0]:.3f}–{uvr[1]:.3f} | "
       f"trip min ≥ 2.500 (rating) | {'OK' if UV_LO >= 2.5 else 'FAIL'} ({(UV_LO - 2.5)*1e3:+.0f} mV) |")
    pr(f"| OV1 | charge stop (TLV7042 ch B) | {OV1_NOM:.3f} | {e_ov1['fall'][0]:.3f}–{e_ov1['fall'][1]:.3f} | {ov1_lo:.3f}–{ov1_hi:.3f} | "
       f"rise min > float max; fall min > float max (no latch-up below float) | {'OK' if ov1_lo > fmax else 'FAIL'} "
       f"(+{(ov1_lo - fmax)*1e3:.0f} mV rise; fall min {'>' if e_ov1['fall'][0] > fmax else '≤'} float max) |")
    pr(f"| OV2 | independent: cell-powered TPS3840PL34, disables TPS61023 | {OV2_NOM:.3f} | release {OV2_NOM*(1 - UV_TOL):.3f}–{OV2_NOM*(1 + UV_TOL):.3f} | "
       f"fires {ov2[0]:.3f}–{ov2[1]:.3f} | fire min > float max; fire max < 3.8 V rated | "
       f"{'OK' if ov2[0] > fmax and ov2[1] < 3.8 else 'FAIL'} (+{(ov2[0] - fmax)*1e3:.0f} / {(3.8 - ov2[1])*1e3:.0f} mV) |")
    pr("")
    pr(f"- V_RES (firmware ADC ±{ADC_TOL:.2%}, budget in the ADC_TOL comment): end of the counted session; the reserve to the UV trip max **plus the filtered TX-burst "
       f"dip** must carry ≥ {DEG_S:.0f} s at 40 cd/m² and ≥ {RES_FLOOR_J} J at EOL at cells {', '.join(f'{t:.0f}' for t in T_RES)} °C. "
       f"**HSH1840: {v_res(H):.2f} V**.")
    c5_, r5_ = cell(H, 5, "eol")
    pr(f"- UV sense filter (F4): 1 kΩ + 47 µF on each UV sense, τ ≥ {UV_TAU_MIN*1e3:.1f} ms (C −50 % for tolerance and DC bias) [E]. A "
       f"{T_BURST*1e3:.0f} ms TX burst reaches the comparator at {UV_PASS:.1%} of its dip. Burst dip at the cell, EOL, 5 °C (largest ESR), "
       f"at the trip: {(TX_W - RX_W)/ETA_SB/UV_HI*r5_*1e3:.1f} mV raw → **{uv_dip(r5_, UV_HI)*1e3:.1f} mV** at the comparator; this is "
       f"added to the reserve stop. Droop during the 47 µF settling is the cell's {p_cell(LED_DEG_W, ACT, 1.232)/UV_LO/c5_*1e3:.2f} mV/s at "
       f"40 cd/m² [C], negligible. A real cut-off therefore happens at a filtered terminal voltage {UV_LO:.3f}–{UV_HI:.3f} V; the "
       f"filter delays it by ≤ 5 τ_max = {5*1e3*1.01*47e-6*1.2*1e3:.0f} ms [C, C +20 %].")
    tc, th, lc, lh = pick_ntc()
    ec, eh = ntc_edges(tc), ntc_edges(th)
    pr(f"- **NTC charge window (F4):** B57861S0103F040 (10 k ±1 %, B ±1 %) [S], 10 k ±1 % pull-up from 3V3, ratiometric threshold string "
       f"±0.1 %, TLV7042 VIO and VHYS referred at 3V3 min {V33_MIN} V. Required at the NTC: both edges ≥ can {COLD_CAN:.0f} °C + "
       f"attachment offset {NTC_OFFSET:.0f} K + lag {NTC_LAG:.0f} K = **{lc:.0f} °C** (cold); ≤ {HOT_CAN:.0f} − {NTC_OFFSET + NTC_LAG:.0f} = "
       f"**{lh:.0f} °C** (hot). Chosen nominal cold **{tc:.1f} °C** → edges {ec[0]:.2f}–{ec[1]:.2f} °C (T rising "
       f"{ec[2]['T rising'][0]:.2f}–{ec[2]['T rising'][1]:.2f}, T falling {ec[2]['T falling'][0]:.2f}–{ec[2]['T falling'][1]:.2f}); "
       f"hot **{th:.1f} °C** → edges {eh[0]:.2f}–{eh[1]:.2f} °C [C]. Charging is enabled only between them (AND with V_OK, ¬OV1, "
       f"¬OV2, PL24, SUP_OK, ¬DISCH, BRANCH_ON′, ¬WIN). Open NTC → ratio 1 → reads below −50 °C → blocks; shorted NTC → ratio 0 → "
       f"reads above 150 °C → blocks; pull-up open → ratio 0 → blocks; NTC detached in air → reads room air (lag only); retention "
       f"by the CL1 saddle (mechanical M-3) and the bench ΔT gate. **Consequence:** no charging while the NTC reads below "
       f"{ec[1]:.1f} °C (worst unit).")
    pr(f"- Worst-case 3V3 draw of the NTC divider at 70 °C: {3.3**2/(NTC_RPU + NTC_R25*math.exp(NTC_B*(1/343.15 - 1/298.15)))*1e3:.2f} mW [C].\n")
    # ---------------- 3
    pr("## 3. Runtime envelope at EOL (F1)\n")
    pr("EOL = C min × 0.7, ESR max × 2 [S]; cold factors from §2 of the study (proxy). Room 0–25 °C (Stefan); cell = room + "
       f"self-heating rise, credited at RISE_MIN {RISE_MIN:.0f} K (nominal {RISE_NOM:.0f} K, max {RISE_MAX:.0f} K [E, mechanical-concept §7]); "
       "the last column gives no credit (cell = room). Minutes from float min to V_RES max, loaded, ACT at 1.232 W, η 0.85, 300 cd/m² unless stated.\n")
    pr("| Store, float | Room °C | Cell °C | C F | ESR Ω | min | margin vs 15 min s | reserve s (40 cd/m²) | 400 cd/m² min | ACT+H min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η for 15 min | min, no rise credit |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = [(f"HSH1840 @{VF:.2f} V (candidate)", H, VF), ("HSH1840 @3.30 V (round 2)", H, 3.30), ("HSH1840 @3.40 V", H, 3.40),
            (f"HSH1840 + HS1225 @{VF:.2f} V", ["HSH1840", "HS1225"], VF), ("HSH1840 + HS1225 @3.30 V", ["HSH1840", "HS1225"], 3.30)]
    must = {}
    for lab, keys, vf in rows:
        for room in (25, 15, 5, 0):
            ta = room + RISE_MIN
            s0 = score(keys, vf, room, "eol", ACT, 1.232)
            s = score(keys, vf, ta, "eol", ACT, 1.232)
            s4 = score(keys, vf, ta, "eol", ACT, 1.232, led=LED_400_W)
            sh = score(keys, vf, ta, "eol", ENVELOPES[2][2], 1.232)
            e80 = score(keys, vf, ta, "eol", ACT, 1.232, eta=0.80)
            e90 = score(keys, vf, ta, "eol", ACT, 1.232, eta=0.90)
            s13 = score(keys, vf, ta, "eol", ACT, 1.30)
            be = eta_breakeven(keys, vf, ta, ACT, 1.232)
            must[(lab, room)] = (s, sh, s4, s0)
            req = T_REQ if ROOM_MUST[0] <= room <= ROOM_MUST[1] else T_SHOULD if room == ROOM_SHOULD else None
            tag = "" if req is None else (" ✓" if s["t"] >= req else " ✗")
            tag0 = "" if req is None else (" ✓" if s0["t"] >= req else " ✗")
            pr(f"| {lab} | {room} | {ta:.0f} | {s['c']:.0f} | {s['r']:.3f} | **{fm(s['t'])}**{tag} | {s['t'] - T_REQ:+.0f} | {s['tres']:.0f} | "
               f"{fm(s4['t'])} | {fm(sh['t'])} | {fm(e80['t'])} | {fm(e90['t'])} | {fm(s13['t'])} | {be:.3f} | {fm(s0['t'])}{tag0} |")
    pr("\nMust: ≥ 15 min at a 15–25 °C room (✓/✗ on the ACT column). Should: ≥ 10 min at a 5 °C room. 0 °C room is information "
       "(nothing below freezing). The reserve column must be ≥ 60 s. Above 25 °C the cell model is flat (no warm credit), so "
       "the 25 °C row also covers the warm cell.\n")
    s15 = must[(f"HSH1840 @{VF:.2f} V (candidate)", 15)]
    pr(f"**Candidate at the Must corner (15 °C room, cell {15 + RISE_MIN:.0f} °C, EOL):** ACT {fm(s15[0]['t'])} min ({s15[0]['t'] - T_REQ:+.0f} s), "
       f"ACT+H bound {fm(s15[1]['t'])} min ({s15[1]['t'] - T_REQ:+.0f} s), 400 cd/m² {fm(s15[2]['t'])} min; with no rise credit "
       f"{fm(s15[3]['t'])} min ({s15[3]['t'] - T_REQ:+.0f} s).\n")
    eh = ntc_edges(pick_ntc()[1])
    tcell_max = ROOM_MAX + RISE_MAX
    pr(f"**Self-heating checks (replace the old 35/45 °C cases):** cell max = room 25 + {RISE_MAX:.0f} K = **{tcell_max:.0f} °C**. "
       f"NTC hot edge min {eh[0]:.2f} °C → {eh[0] - tcell_max:+.1f} K (charging is never hot-inhibited in service); Eaton T max 70 °C → "
       f"{70 - tcell_max:+.0f} K; bench TH2 limit cell ≤ 60 °C → {60 - tcell_max:+.0f} K. Cell I²R during a session at the 15 °C EOL corner: "
       f"{(p_cell(LED_300_W, ACT, 1.232)/UV_LO)**2*cell(H, 15, 'eol')[1]*1e3:.0f} mW max (negligible next to the board).\n")

    # ---------------- 4
    pr("## 4. Life (F2: sensitivity only; hold H-STORE-LIFE)\n")
    pr("Eaton supports 1000 h at 3.8 V and 70 °C to ΔC ≤ 30 %, ESR ≤ 200 % [S]. Below is an extrapolation, not an assurance: ×2 per 10 °C, "
       "×2 per k volts below 3.8 V at the float maximum.\n")
    tl = (ROOM_MUST[0] + RISE_NOM, ROOM_MAX + RISE_NOM, ROOM_MAX + RISE_MAX)
    pr(f"Cell temperatures: {tl[0]:.0f} °C (15 °C room + nominal rise), **{tl[1]:.0f} °C (25 °C room + nominal {RISE_NOM:.0f} K: the life case)**, "
       f"{tl[2]:.0f} °C (25 °C room + max {RISE_MAX:.0f} K held all year: bound).\n")
    pr(f"| Float | k | {tl[0]:.0f} °C | {tl[1]:.0f} °C | {tl[2]:.0f} °C |\n|---|---|---|---|---|")
    for vf in (3.30, VF, 3.40):
        for kn, k in K_V.items():
            pr(f"| {vf:.2f} V | {kn} | {life_y('HSH1840', vf, tl[0], k):.1f} | {life_y('HSH1840', vf, tl[1], k):.1f} | {life_y('HSH1840', vf, tl[2], k):.1f} |")
    pr("")

    # ---------------- 5
    pr("## 5. Charger and recharge (F3)\n")
    pr(f"V_BR → TPS61023 (V_PRE {V_PRE:.2f} V: {V_PRE_LO:.3f}–{V_PRE_HI:.3f} V) → BQ25173 → Q_CI → fuse → cell. Headroom at the float: "
       f"V_PRE min − float max = {V_PRE_LO - fmax:.3f} V ≥ VSLEEPZ max + hysteresis {VSLEEP:.3f} V "
       f"({'OK' if V_PRE_LO - fmax >= VSLEEP else 'FAIL'}). Double-fault ceiling at the cell (BQ25173 pass short + Q_CI short, TPS61023 "
       f"regulating): V_PRE max {V_PRE_HI:.3f} V < 4.35 V surge [S ELX1491], and OV2 still disables the TPS61023.")
    pr(f"R_ISET **{R_ISET/1e3:.2f} kΩ** (E96, 1 %) → I_CHG {I_SET[0]*1e3:.0f} / {I_SET[1]*1e3:.0f} / {I_SET[2]*1e3:.0f} mA [C, K_ISET "
       f"270/300/330 S SLUSDY6]. Branch draw at the maximum, V_BR {V_BR_FREE:.2f} V: {i_branch(I_SET[2], V_BR_FREE):.4f} A against "
       f"{i_avail(1.232, rest_dark()):.4f} A available (DK, 1.232 W); line power {i_branch(I_SET[2], V_BR_FREE)*B.VBUCK_MAX:.3f} W at VBUCK max. "
       f"Chosen as the lowest current whose minimum meets the cut-off target (§5b (c)): need {i_needed_cutoff()*1e3:.0f} mA. "
       f"{'The high-K corner asks for more than DK provides, so the V_BR loop is active in DK at that corner (by design). ' if i_branch(I_SET[2], V_BR_FREE) > i_avail(1.232, rest_dark()) else 'The loop is idle in DK at every K corner. '}"
       "The V_BR loop (op-amp at 3.25 V driving a FET in series with R_ISET) lowers I_CHG when the throttle limits; its stability is a later gate (SPICE, bench).\n")
    pr("| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |\n|---|---|---|---|---|")
    dstates = [("DK (contract, 2 % TX)", None)] + [(f"DK-RX D={d:.0%} (RX duty, 5 % TX)", d) for d in (0.0, 0.1, 0.2, 0.3, 0.5, 1.0)]
    for lab, d in dstates:
        for hold in (False, True):
            pr(f"| {lab} | {rest_dark(d):.4f} | {'yes' if hold else 'no (FW-2)'} | {i_chg_guar(1.232, rest_dark(d), hold)*1e3:.0f} | "
               f"{i_chg_guar(1.30, rest_dark(d), hold)*1e3:.0f} |")
    pr("")
    pr("### 5b. Recharge sequences (F3: firmware declarations, RX cap until V15, BT1 priority)\n")
    pr("Rules scored (all hardware-gated by CHG_ALLOW = V_OK ∧ ¬OV1 ∧ NTC window ∧ SUP_OK ∧ ¬DISCH ∧ BRANCH_ON′ ∧ ¬WIN, plus the "
       "cell-powered PL24 and OV2): no charging while the screen is on (DISCH = TPS63802 EN); dark RX duty ≤ D until firmware "
       "**declares V15** (round 4; round 3 lifted it at V5); BT1 has priority while NOT_READY (contract: OCV < 2.420 V; the full "
       f"recharge from empty at ICHG min is {T_BT1_READY/60:.1f} min) and only its top-off is deferred until firmware declares V5. "
       "Firmware OCV estimate while charging = V_meas/(1 + ADC tol) − I × ESR_EOL,max(T); scored with the ADC reading low by its "
       "tolerance and the true ESR at 0.5 × initial max, so the estimate is never above the true OCV and is slowest to declare. "
       "V5_fw / V15_fw = max over EOL and new-max of the true OCV giving 5 / 15 min of ACT to V_RES max at that can temperature "
       "(firmware reads the NTC). Times are to the firmware declaration (what UX shows).\n")
    pr("| T °C | first charge (no C estimate): V5_fw / V15_fw | EOL cell, C est −10 %: V5_fw / V15_fw | new-max cell, C est −10 %: V5_fw / V15_fw |")
    pr("|---|---|---|---|")
    for ta in (25, 15 + RISE_MIN, 8):
        a0 = fw_thresholds(ta)
        a1 = fw_thresholds(ta, "eol")
        a2 = fw_thresholds(ta, "new-max")
        pr(f"| {ta} | {a0[0]:.3f} / {a0[1]:.3f} | {a1[0]:.3f} / {a1[1]:.3f} | {a2[0]:.3f} / {a2[1]:.3f} |")
    pr(f"\nV15_fw above the float minimum ({VF*FB_LO:.3f} V) cannot be declared from voltage; firmware then declares UX-full at the CV "
       f"taper (store charge current < {I_TAPER*1e3:.0f} mA on the INA186 while the charger is in CV). The Must runtime (§3) is "
       "from float min, so 'full' = 'charged to float'.\n")
    pr("")
    vreg = VF*FB_LO
    vres = v_res(H)
    pr("| T °C | Life | D (dark RX until V15) | Session-end OCV | (a) session end → V5 declared, min (≤ 10) | "
       "(b) session end → V15 declared, min (≤ 60) | (c) FW cut-off (session end + 60 s at 40 cd/m²) → V5 declared, min (≤ 30) | hardware UV trip min → V5, min (info) | S3 cut-off → 10 min dark → 3 min wake → V5, min from cut-off "
       "(screen-on s in the wake) | S4 outage: BT1 empty + cut-off → V5, min | old FW-4 (cap ends at V5): (b) min | pass a/b/c |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|")
    d_ok = {}
    for d in (0.0, 0.1, 0.2, 0.3, 0.5):
        allp = True
        for ta in (25, 15 + RISE_MIN):
            for life in ("eol", "new-max"):
                c, r = cell(H, ta, life)
                pe = p_cell(LED_300_W, ACT, 1.232)
                sd = discharge(c, r, vreg, vres*(1 + ADC_TOL), pe, tmax=T_REQ)
                v_end = sd[1]
                sa = charge_seq(c, r, v_end, ta, d, life=life)
                v_fw = discharge(c, r, v_end, 0.0, p_cell(LED_DEG_W, ACT, 1.232), tmax=DEG_S)[1]   # FW cut-off after DEG_S at 40 cd/m2
                sc = charge_seq(c, r, v_fw, ta, d, life=life)
                sh = charge_seq(c, r, UV_LO, ta, d, life=life)
                s3a = charge_seq(c, r, UV_LO, ta, d, t_end=600, life=life)
                tw, v2, _, _ = discharge(c, r, s3a["v_end"], vres*(1 + ADC_TOL), pe, tmax=180)
                s3b = charge_seq(c, r, v2, ta, d, life=life)
                s4 = charge_seq(c, r, UV_LO, ta, d, t0_bt1=T_BT1_READY, life=life)
                so = charge_seq(c, r, v_end, ta, d, rx_until="V5", life=life)
                ok = sa["t5"] <= 600 and sa["t15"] <= 3600 and sc["t5"] <= 1800
                if ta == 25:
                    allp &= ok
                pr(f"| {ta} | {life} | {d:.0%} | {v_end:.3f} | {fm(sa['t5'])} | {fm(sa['t15'])} | {fm(sc['t5'])} (from {v_fw:.3f}) | {fm(sh['t5'])} | "
                   f"{fm(600 + 180 + s3b['t5']) if s3b['t5'] < float('inf') else '∞'} ({min(tw, 180):.0f}) | {fm(s4['t5'])} | "
                   f"{fm(so['t15'])} | {('✓' if ok else '✗') if ta == 25 else ('(info) ✓' if ok else '(info) ✗')} |")
        d_ok[d] = allp
    good = [d for d, v in d_ok.items() if v]
    dmax = max(good) if good else None
    pr(f"\n**Bounded-RX rule:** (a), (b) and (c) pass at the UX-2 scoring condition (25 °C), EOL and new-max, for dark RX duty up to **D = "
       f"{dmax:.0%}** held until firmware declares V15.\n" if dmax is not None else "\n**No RX duty on the grid passes (a), (b) and (c).**\n")
    pr("(c) is scored from the **firmware** cut-off: the counted session ends at V_RES, the degraded 40 cd/m² reserve runs "
       f"{DEG_S:.0f} s and firmware then turns the screen off, so the cell is near V_RES, not at the hardware UV. A hardware UV trip "
       "is a fault path (firmware failed to end the session or the reserve was mis-estimated); its recharge is shown for information "
       "and is limited by refilling the large C through the reserve band at ≈ 0.14 A (physical: ΔV × C / I). 15 °C rows are "
       "information: (a) is line-limited there (open question to UX whether the 10 min target applies below 25 °C).\n")
    pr("S3 counts the time from the cut-off including the 10 min dark and the 3 min wake; S4 (after an outage) is not a UX-2 target, "
       f"it shows the cost of BT1 priority. BT1 reaches READY in ≤ {T_BT1_READY/60:.1f} min regardless of the store, and its "
       "top-off is deferred only while BT1 is READY; if BT1 falls to NOT_READY (2.338 V) priority returns, so the essential "
       "hold-up is never traded for store charge.\n")
    tcn = pick_ntc()[0]
    cold_hi = ntc_edges(tcn)[1]
    pr("**S5, cold policy (D = " + (f"{dmax:.0%}" if dmax is not None else "0 %") + "):**\n")
    tca = pick_ntc(COLD_CAN_ALT)[0]
    ea = ntc_edges(tca)
    pr(f"Window A (chosen): cold nominal {tcn:.1f} °C, edges ≤ {cold_hi:.2f} °C (can ≥ {COLD_CAN:.0f} °C). Window B (option, can ≥ "
       f"{COLD_CAN_ALT:.0f} °C): cold nominal {tca:.1f} °C, edges {ea[0]:.2f}–{ea[1]:.2f} °C. Both are hardwired; B needs Eaton E-3.\n")
    pr("| Room °C | Rise K | Can °C | A: charging | A: cut-off → V5, min | A: session end → V15, min | B: charging | B: cut-off → V5, min | B: session end → V15, min |")
    pr("|---|---|---|---|---|---|---|---|---|")
    for room, rise in ((0, RISE_MIN), (0, RISE_NOM), (5, RISE_MIN), (5, RISE_NOM), (10, RISE_MIN), (15, RISE_MIN)):
        ta = room + rise
        c, r = cell(H, ta, "eol")
        pe = p_cell(LED_300_W, ACT, 1.232)
        v_end = discharge(c, r, vreg, vres*(1 + ADC_TOL), pe, tmax=T_REQ)[1]
        row = f"| {room} | {rise:.0f} | {ta:.0f} |"
        for cc in (COLD_CAN, COLD_CAN_ALT):
            s1 = charge_seq(c, r, UV_LO, ta, dmax or 0.0, life="eol", cold_can=cc)
            s2 = charge_seq(c, r, v_end, ta, dmax or 0.0, life="eol", cold_can=cc)
            row += f" {'blocked' if s1['blocked'] else 'enabled'} | {fm(s1['t5'])} | {fm(s2['t15'])} |"
        pr(row)
    pr(f"\n**Steady 5 °C room:** with window A the worst unit never charges (can {5 + RISE_MIN:.0f}–{5 + RISE_NOM:.0f} °C < {cold_hi:.1f} °C), so "
       "the 10 min Should holds only for charge stored while the cell was warmer (self-discharge is slow, §6). With window B it charges. "
       "Lead ruling needed (L-B).")
    pr("")
    v5_25 = fw_thresholds(25)[0]
    uvr_max = UV_HI + UV_HYS[1]
    pr(f"**Re-arm needs real charge (F4):** firmware sets STORE_ARM only at a declared V5 (≥ {min(fw_thresholds(t, lf)[0] for t in (25, 15 + RISE_MIN, 8) for lf in (None, 'eol', 'new-max')):.3f} V "
       f"OCV at any T) with RESET_UV high. The highest rebound after a cut-off is bounded by the UV release max {uvr_max:.3f} V (UV "
       f"stays tripped below it) and, physically, by the pre-trip OCV ≤ trip max + I × ESR; V5_fw exceeds the release max by "
       f"{(min(fw_thresholds(t, lf)[0] for t in (25, 15 + RISE_MIN, 8) for lf in (None, 'eol', 'new-max')) - uvr_max)*1e3:+.0f} mV, so a rebound alone never re-arms the store.\n")

    # ---------------- 6
    pr("## 6. Protection numbers (F4, F5)\n")
    _, cmax, r0 = combo(H)
    p_ = PARTS["HSH1840"]
    esr_min = r0*ESR_MIN_F
    pr(f"- Stored energy at the float max {fmax:.3f} V, C max {cmax:.0f} F: {0.5*cmax*fmax**2:.0f} J (rated {p_['wh']} Wh = "
       f"{p_['wh']*3600:.0f} J) [C/S]. At OV2 max {ov2[1]:.3f} V: {0.5*cmax*ov2[1]**2:.0f} J. Usable above the UV trip min: "
       f"{0.5*cmax*(fmax**2 - UV_LO**2):.0f} J.")
    pr(f"- Discharge path R (round 4): fuse {R_FUSE[2]*1e3:.0f} + R_SENSE {R_SENSE*1e3:.0f} + Q_DA+Q_DB {R_QD*1e3:.0f} + LM66100 RON(V) "
       f"{lm_ron(3.3)*1e3:.0f}–{lm_ron(2.56)*1e3:.0f} + traces {R_TRACE_DIS*1e3:.0f} = **{(R_DIS_FIX + lm_ron(3.3))*1e3:.0f}–"
       f"{(R_DIS_FIX + lm_ron(2.56))*1e3:.0f} mΩ** (round 3: 255 mΩ without reverse blocking). Charge path: fuse + 2 × Q_CI + traces "
       f"= {R_PATH*1e3:.0f} mΩ.")
    pr(f"\n**Fuse** ({FUSE['fam']}, {FUSE['mpn']}; melting I²t {FUSE['i2t_melt']} A²s at 10 In; breaking capacity UL "
       f"{FUSE['ir']:.0f} A @ {FUSE['v']} VAC/DC, IEC {FUSE['ir_iec']:.0f} A @ 125 VDC; pre-arcing 1.25 In ≥ 60 min, 2 In ≤ 120 s, "
       f"10 In 10–100 ms; voltage drop at In typ 95 / max 300 mV [S {FUSE['src']}]). Fault loops use the fuse cold minimum "
       f"{R_FUSE[0]*1e3:.0f} mΩ [E, S-1 to Schurter].\n")
    pr("| Case | V source | R loop mΩ | Prospective A | vs breaking 200 A | Pre-arc bound (table) | Adiabatic melt I²t/I² | Who clears |")
    pr("|---|---|---|---|---|---|---|---|")

    def prearc(i):
        n = i/FUSE["i_n"]
        return "≤ 100 ms" if n >= 10 else "≤ 120 s" if n >= 2 else "**none guaranteed**"
    cases = (
        ("No-ESR bound: short after the fuse, OV2 max, ESR 0", ov2[1], R_FUSE[0] + R_TRACE, "fuse (backstop)"),
        ("Short after the fuse, OV2 max, ESR min (0.5 × DC max) [E]", ov2[1], esr_min + R_FUSE[0] + R_TRACE, "fuse"),
        ("Eaton short-circuit current (safety information) [S]", None, None, "reference"),
        ("Short after the fuse, float min, EOL ESR, fuse hot", fmin, r0*EOL_ESR + R_FUSE[2] + R_TRACE, "fuse"),
        ("Short after the fuse, 5 °C EOL, cell 2.7 V", 2.7, r0*EOL_ESR*cold(5)[1] + R_FUSE[2] + R_TRACE, "fuse"),
        ("Short at the TPS63802 input, Q_D good", ov2[1], esr_min + R_FUSE[0] + R_SENSE + 0.5*R_QD + 0.5*lm_ron(3.6) + R_TRACE,
         f"OC fast trip ≤ {T_REACT_FAST*1e6:.0f} µs [E]"),
        ("Same with Q_DB shorted (double fault; current through the Q_DA body diode, 0.7 V [E])", ov2[1] - 0.7,
         esr_min + R_FUSE[0] + R_SENSE + 0.5*lm_ron(3.6) + R_TRACE,
         "fuse (the OC trip cannot open a shorted Q_DB; EN off does not stop a VIN short)"),
        ("Short ahead of the fuse (cell pad to pad, protected zone)", ov2[1], esr_min + R_TRACE, "**none: construction rules C-1…C-5**"))
    for lab, v, rl, who in cases:
        if v is None:
            pr(f"| {lab} | — | — | {p_['isc']} | OK | — | — | — |")
            continue
        ia_ = v/rl
        prot = "ahead" not in lab
        pr(f"| {lab} | {v:.3f} | {rl*1e3:.0f} | {ia_:.1f} | {'OK' if ia_ <= FUSE['ir'] else 'EXCEEDS'} "
           f"({(FUSE['ir']/ia_ - 1)*100:+.0f} %) | {prearc(ia_) if prot else '—'} | "
           f"{(f'{FUSE['i2t_melt']/ia_**2*1e3:.0f} ms' if prot else '—')} | {who} |")
    pr("\nTotal clearing = pre-arcing + arcing. The circuit is ≤ 3.68 V, below the minimum arc voltage of a silver/copper element "
       "(≈ 10–15 V class) [E], so no sustained arc forms and clearing ≈ pre-arcing; Schurter states no arcing time at this voltage [U, S-1]. "
       "Bench row B-F1 measures it. The adiabatic column is indicative only (I²t is given at 10 In).\n")
    ib, step, vt = i_normal()
    ib80, step80, _ = i_normal(eta=0.80)
    fw_lo, fw_hi = oc_window(OC_FAST)
    sw_lo, sw_hi = oc_window(OC_SLOW)
    pk_slow = filt_peak(ib, step, OC_TAU[0])
    pk_slow80 = filt_peak(ib80, step80, OC_TAU[0])
    pk_fast = (ib + step)*1.2 + 0.1
    pr(f"**Electronic over-current trip** (INA186A3, gain 100, on {R_SENSE*1e3:.0f} mΩ 1 %; TLV7042 vs REF35 taps; gain error ±{INA_GERR:.0%} "
       f"and VOS ±{INA_VOS*1e6:.0f} µV max [S SBOS318B 6.5]):\n")
    pr("| Channel | Nominal A | Trip window A | Worst normal A | Margin | Action |\n|---|---|---|---|---|---|")
    pr(f"| Fast (unfiltered) | {OC_FAST} | {fw_lo:.3f}–{fw_hi:.3f} | {pk_fast:.3f} (ACT+H at the UV trip min, η 0.85, burst, +20 % ripple, "
       f"+0.1 A Q_D soft-start inrush [E]) | {fw_lo/pk_fast - 1:+.0%} | clears the latch: Q_D off and TPS63802 EN off ≤ "
       f"{T_REACT_FAST*1e6:.0f} µs [E] |")
    pr(f"| Slow (RC 50 ms ±20 %) | {OC_SLOW} | {sw_lo:.3f}–{sw_hi:.3f} | {pk_slow:.3f} (base {ib:.3f} + burst {step:.3f} A filtered at τ min); "
       f"η 0.80: {pk_slow80:.3f} | {sw_lo/pk_slow - 1:+.0%} | clears the latch |")
    rv_lo, rv_hi = oc_window(OC_REV, rising=False)
    pr(f"| Reverse (unfiltered, TLV7041) | {OC_REV} | {rv_lo:.3f}–{rv_hi:.3f} | 0 (normal flow is forward only; LM66100 IRCB "
       f"0.5–1 A is the independent bound above this) | trips at ≤ {-rv_hi*1e3:.0f} mA reverse | clears the latch: Q_DA/Q_DB off (blocks both directions) |")
    pr(f"\nINA186A3 output = {INA_REF:.2f} V + {INA_G*R_SENSE:.1f} V/A: fast trip at ≈ {INA_REF + OC_FAST*INA_G*R_SENSE:.2f} V, "
       f"below VS − 40 mV at 3V3 min [S SBOS318B swing]; reverse at ≈ {INA_REF + OC_REV*INA_G*R_SENSE:.2f} V. (Round-4 draft had "
       "33 mΩ × 100, which saturates at ≈ 1 A; corrected.)")
    i_hs = ov2[1]/(esr_min + R_FUSE[0] + R_SENSE + 0.5*R_QD + 0.5*lm_ron(3.6) + R_TRACE)   # Q_D and LM66100 at 0.5 x max [E]
    pr(f"\n- Hard short downstream, Q_D good: ≤ {i_hs:.0f} A for ≤ {T_REACT_FAST*1e6:.0f} µs → {ov2[1]*i_hs*T_REACT_FAST*1e3:.1f} mJ, "
       f"I²t {i_hs**2*T_REACT_FAST:.3f} A²s ≪ the fuse's {FUSE['i2t_melt']} A²s (no nuisance blow). DMP1022 IDM 90 A (10 µs) [S]; "
       "LM66100 has no published pulse rating [U, TI-1]: if it fails open the store is lost (safe); if it fails short, reverse "
       "blocking is lost but Q_D, the latch and the TPS63802 EN gate remain (FMEA).")
    e_one = 0.5*cmax*(fmax**2 - UV_LO**2)
    pr(f"- Sustained sub-trip fault (below the slow window, ≤ {sw_hi:.3f} A, ≤ {sw_hi*fmax:.2f} W): bounded **without firmware** to one "
       f"store discharge (≤ {e_one:.0f} J) by UV1/UV2 → latch cleared; no automatic retry (the latch is set only by firmware at a "
       "declared V5). Firmware may re-arm once after an OC trip; a second trip disables the store until service (FW-OC1).")
    pr(f"- UV2 independence (FMEA 15, Q_D shorted): UV2 drives TPS63802 EN low directly (cell-powered gate) and clears the latch. "
       f"If the latch has also failed, UV2 hiccups with a CT release delay ≈ {CT_DELAY} s [E]; it stops for good once the "
       f"OCV is below its release, so the cell ends at {UV_LO:.3f}–{UV_HI + UV_HYS[1]:.3f} V OCV, ≥ 2.5 V.")
    pr(f"- Normal maximum fuse current {ib + step:.3f} A ({(ib + step)/FUSE['i_n']:.0%} of In; 1.25 In holds ≥ 60 min) [C].")
    tot = p_["leak"] + LEAK_BOARD
    c_new = combo(H)[0]
    pr(f"\n**Storage** (cell leakage bound 70 µA at 72 h [S]; board {LEAK_BOARD*1e6:.1f} µA: 4 × TPS3840 + LM66100 IQ + cell-powered "
       "gate + FET off [S/E]; the V_OK/OV1 dividers are switched off without 3V3):\n")
    pr("| Start | to V_OK max V (charge blocked) | new C min days | EOL days | to 2.5 V rating, new C min days |\n|---|---|---|---|---|")
    for lab, v0 in (("float min", fmin), ("ship at 3.0 V", 3.0), ("ship at 2.9 V", 2.9), ("after a UV cut-off (trip min OCV)", UV_LO)):
        pr(f"| {lab} {v0:.3f} V | {vok_hi:.3f} | {c_new*(v0 - vok_hi)/tot/86400:.1f} | {c_new*EOL_C*(v0 - vok_hi)/tot/86400:.1f} | "
           f"{c_new*(v0 - 2.5)/tot/86400:.1f} |")
    pr("")

    pr("## 7. Rev 10 VA inputs against the rev 9 baseline @ 0253714 (F5 handoff; owner: H-VA-FAULT agent)\n")
    pr("Baseline: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA (limit 5.1); "
       "state D 3.20803 VA [S va_rev9.out.md]. These are inputs, not a pass/fail call.\n")
    pr("| # | Input | Value | Basis |\n|---|---|---|---|")
    pr(f"| V1 | Raw V_BR capacitance added (before subtracting the removed U94/TPS61021A capacitance) | +{C_VBR_ADD*1e6:.0f} µF nominal | "
       "TPS63802 COUT ~44 µF + TPS61023 CIN 10 µF [E]; owner nets out U94 |")
    for nm, io in zip(("min", "nom", "max"), I_OS):
        pr(f"| V2-{nm} | U90 enable: extra charge time at I_OS {nm} {io*1e3:.0f} mA, V_BR to VBUCK max | +{C_VBR_ADD*B.VBUCK_MAX/io*1e3:.2f} ms | [C] |")
    pr(f"| V3 | Charger branch draw, loop active, V_BR {V_BR_FREE:.2f} V, I_CHG max | {i_branch(I_SET[2], V_BR_FREE):.4f} A | [C] |")
    pr(f"| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | {i_branch(I_SET[2], 3.0):.4f} A (≤ I_OS max {I_OS[2]:.3f}) | [C] |")
    pr(f"| V5 | Delta vs the S5 baseline charger (BQ25173 direct on V_BR, {I_CHG_S5[0]*1e3:.0f}–{I_CHG_S5[1]*1e3:.0f} mA) | "
       f"+{(i_branch(I_SET[2], 3.0) - I_CHG_S5[1])*1e3:.0f} mA max | [C] |")
    pr("| V6 | Charger sequencing | TPS61023 EN = CHG_ALLOW, which includes ¬WIN and BRANCH_ON′: charging never overlaps WIN (796/947/1006 ms) "
       "or the U90 inrush; V_PRE output capacitor charge ≈ 83 µC at each enable (22 µF × 3.76 V) [E] | design |")
    tot33 = 0.0
    rows33 = []
    for lab, w, src in P_3V3_ITEMS:
        if w is None:
            w = 3.3**2/(NTC_RPU + NTC_R25*math.exp(NTC_B*(1/343.15 - 1/298.15)))
        tot33 += w
        rows33.append(f"{lab} {w*1e3:.3f} mW [{src}]")
    pr(f"| V7 | New always-on 3V3 load (REST side, outside U90; present in the first second and every dark state) | **{tot33*1e3:.2f} mW** "
       f"({tot33/3.3*1e3:.3f} mA) | {'; '.join(rows33)} |")
    pr(f"| V8 | Cell-side draw (not line) | {LEAK_BOARD*1e6:.1f} µA always; + {P_CELL_DIV/3.35*1e6:.1f} µA dividers while 3V3 is up | [S/E] |")
    pr(f"| V9 | Store reserve threshold | V_RES 1.06 V (S5 EDLC) → **{v_res(H):.2f} V** (cell); STORE_OK/BUF_LOW → UV1 TPS3840PL26 "
       f"{UV_LO:.3f}–{UV_HI:.3f} V; DU1 keyed to the latch Q (STORE_ON) | [C] |")
    pr("| V10 | U94 TPS61021A → TPS63802 (buck-boost, VIN 1.3–5.5 V) behind LM66100 | input range change for §7 | [S SLVSEU9D] |")
    pr("| V11 | Store debit per enable (rev 9 §7: ≤ 20 mW × WIN max ≈ 20 mJ) | unchanged rule; the DU6 hang term 0.2223 J to be re-derived "
       "by the owner with the TPS63802 IQ | owner |")
    pr("| V12 | Fault classes | all new V_BR loads are behind U90 and billed at I_OS max; TPS61023/TPS63802 input short = V_BR short; "
       "the round-3 'TPS63802 reverse into the cell' path is now blocked by the LM66100 (removed, not added) | [C] |")
    pr("")

    # ---------------- 8
    snap = prices()
    pr("## 8. Exact-MPN availability, executable quantities (F7)\n")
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
