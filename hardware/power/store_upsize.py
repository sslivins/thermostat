"""Energy-store upsizing study, round 3 (issue #9). Calculated, not measured.

Scores the lead's round-3 rulings (#9 7711635215, 7711782989) and the UX conditions (#9 7711679764):
  - 1 x Eaton HSH1840-3R8857-R lithium-ion capacitor (LIC) at a 3.3 V float in the HV1840 slot.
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
DIV_ERR = 0.002                             # 0.1 % resistor pair, worst ratio [E]
OV1_NOM = 3.50                              # comparator OV on the cell [E design]
ADC_TOL = 0.010                             # V_RES sensing, ADS7953 CH13 + REF3125 + divider [E]
DEG_S, RES_FLOOR_J = 60.0, 0.779            # UX reserve s at 40 cd/m2 [UX #9 7711679764]; contract L5 reserve J [S]
T_RES = (35, 15, 5)                         # ambient C at which the reserve is enforced (EOL)


def cmp_rise(vnom):
    """Cell-side rising threshold window of a TLV7042 channel comparing the cell divider (ratio REF/vnom)
    with REF35250. Rising threshold = VIO + VHYS/2 at the input [S SLVSE13J], referred to the cell."""
    k = REF_V/vnom
    lo = (REF_V*(1 - REF_ERR) - CMP_VIO + CMP_HYS[0]/2)/(k*(1 + DIV_ERR))
    hi = (REF_V*(1 + REF_ERR) + CMP_VIO + CMP_HYS[1]/2)/(k*(1 - DIV_ERR))
    return lo, hi


def pick_vok():
    """Lowest nominal V_OK (5 mV grid) whose rising threshold is >= 2.500 V (HSH minimum rated working) at its minimum."""
    v = 2.50
    while cmp_rise(v)[0] < 2.500:
        v = round(v + 0.005, 3)
    return v


V_OK = pick_vok()
UV_LO, UV_HI = UV_NOM*(1 - UV_TOL), UV_NOM*(1 + UV_TOL)


def discharge(c, esr, v0, v_stop, p, dt=0.25, tmax=7200, rp=None):
    """Constant-power discharge of an ideal C + cell ESR + discharge-path R (fuse, Q_D, OC sense, traces; R_DIS).
    p is the converter input power. The UV supervisor senses the cell terminal (ahead of the fuse), so the stop test
    is on v - i*esr. Returns (t_s, ocv_end, i_end, collapsed)."""
    rp = R_DIS if rp is None else rp
    rt = esr + rp
    v, t, i = v0, 0.0, 0.0
    if p <= 0:
        return tmax, v, 0.0, False
    while t < tmax:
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


def score(keys, vf, t_amb, life, rest, p_set, led=None, eta=ETA_SB, ures=None):
    """Seconds of active screen from float (min) to V_RES (max, loaded), and the reserve after it."""
    c, r = cell(keys, t_amb, life)
    led = LED_300_W if led is None else led
    p = p_cell(led, rest, p_set, eta)
    vres = ures if ures is not None else v_res(keys, vf)
    t, ocv, i, col = discharge(c, r, vf*FB_LO, vres*(1 + ADC_TOL), p)
    ocv_r = vres*(1 - ADC_TOL) + i*r
    p_deg = p_cell(LED_DEG_W, rest, p_set, eta)
    tr, _, _, _ = discharge(c, r, ocv_r, UV_HI, p_deg)
    tr0, _, _, _ = discharge(c, 1e-3, vres*(1 - ADC_TOL), UV_HI, p_deg)    # ESR -> 0 corner
    v0 = min(ocv_r, vres*(1 - ADC_TOL))
    return dict(t=t, ocv=ocv, i=i, collapsed=col, c=c, r=r, p=p, tres=min(tr, tr0), p_deg=p_deg,
                e_res=0.5*c*(v0**2 - UV_HI**2))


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
R_FUSE = (0.076*0.75, 0.076, 0.076*1.25)      # SF-1206F150-2 cold R typ +-25 % [S Bourns SF-1206F]
R_QCI = 2*0.100                               # 2 x DMG2305UX, RDS(on) max at VGS -2.5 V [S Diodes DS36196 Rev 8]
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
    global R_ISET, I_SET
    R_ISET = pick_riset(i_needed_cutoff())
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
C_VBR_ADD = 54e-6        # net V_BR capacitance added (TPS63802 out + TPS61023 in, less TPS61021A) [E]
I_OS = (0.303, 0.345, 0.392)   # TPS2553 RILIM 76.8 k [S energy-buffer.md U90]
LEAK_BOARD = 0.7e-6 + 0.7e-6 + 0.5e-6 + 0.1e-6   # TPS3840PL26 + PL34 IDD max [S]; Q_D/Q_CI/TPS22917 off leakage [E]; divider off
P_3V3_ADD = 3.3*(4*0.75e-6 + 0.75e-6 + 1.3e-6) + 3.3**2/(22.6e3 + 10e3)   # 2 x TLV7042 + TLV7041 + REF35 IQ max [S], NTC divider at 5 C [C]
FUSE = dict(mpn="SF-1206F150-2", i_n=1.5, r=0.076, i2t_melt=0.144, ir=50.0, v=63, src="Bourns SF-1206F (2025) [S]")
R_QD = 0.100             # DMG2305UX RDS(on) max at VGS -2.5 V [S Diodes DS36196 Rev 8]
R_SENSE = 0.050          # OC sense resistor [E design]
R_DIS = R_FUSE[2] + R_QD + R_SENSE + 0.010   # discharge path: fuse max + Q_D + sense + traces [C/E]
R_TRACE = 0.005          # cell pad to fuse to the short, minimum [E]
CT_DELAY = 0.35          # TPS3840 CT delay, set with C_CT (OC hiccup off-time) [E design]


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
    pr("## 2. Thresholds (F1, F4)\n")
    vok_lo, vok_hi = cmp_rise(V_OK)
    ov1_lo, ov1_hi = cmp_rise(OV1_NOM)
    ov2 = (OV2_NOM*(1 - UV_TOL) + OV2_HYS[0], OV2_NOM*(1 + UV_TOL) + OV2_HYS[1])
    fmin, fmax = VF*FB_LO, VF*FB_HI
    pr(f"- Float {VF:.2f} V (design): {fmin:.3f}–{fmax:.3f} V (BQ25173 FB ±1 %, 0.1 % divider) [S SLUSDY6 6.5].")
    pr(f"- UV cut-off (discharge): TPS3840PL26 on the cell, VIT− {UV_NOM:.2f} V ±1.5 % → **{UV_LO:.3f}–{UV_HI:.3f} V**; release at VIT+ "
       f"(+{UV_HYS[0]*1e3:.0f}…{UV_HYS[1]*1e3:.0f} mV) → {UV_LO + UV_HYS[0]:.3f}–{UV_HI + UV_HYS[1]:.3f} V [S SNVSB03E 6.5]. "
       f"Minimum rated working voltage 2.5 V [S ELX1491]: margin {UV_LO - 2.5:+.3f} V at the trip minimum (loaded terminal).")
    pr(f"- V_OK (charge permitted), TLV7042 + REF35250, rising threshold, cell referred: REF ±{REF_ERR:.3%}, VIO ±{CMP_VIO*1e3:.0f} mV, "
       f"VHYS {CMP_HYS[0]*1e3:.0f}–{CMP_HYS[1]*1e3:.0f} mV, divider ±{DIV_ERR:.1%} [S/S/E]. Nominal **{V_OK:.3f} V** → "
       f"**{vok_lo:.3f}–{vok_hi:.3f} V**. Guard: V_OK max {vok_hi:.3f} < UV trip min {UV_LO:.3f} V "
       f"({'OK' if vok_hi < UV_LO else 'FAIL'}, {(UV_LO - vok_hi)*1e3:.0f} mV), so a normal cut-off never blocks the recharge; V_OK min "
       f"≥ 2.500 V, so a cell that self-discharged below its rated minimum is never charged by hardware.")
    pr(f"- OV1 (comparator, opens Q_CI and sets /CE): {OV1_NOM:.2f} V nominal → **{ov1_lo:.3f}–{ov1_hi:.3f} V**; margin over float max "
       f"{ov1_lo - fmax:+.3f} V; under the 3.8 V rated voltage by {3.8 - ov1_hi:.3f} V.")
    pr(f"- OV2 (independent: TPS3840PL34 powered by the cell, output high above VIT+, disables the TPS61023): fires at "
       f"**{ov2[0]:.3f}–{ov2[1]:.3f} V** [S SNVSB03E: VIT− ±1.5 %, VHYS 175–225 mV]; margin over float max {ov2[0] - fmax:+.3f} V; under 3.8 V "
       f"by {3.8 - ov2[1]:.3f} V.")
    pr(f"- V_RES (firmware ADC ±{ADC_TOL:.0%} [E]): end of the counted session; the reserve to the UV trip max must carry ≥ {DEG_S:.0f} s at "
       f"40 cd/m² and ≥ {RES_FLOOR_J} J at EOL at {', '.join(str(t) for t in T_RES)} °C. **HSH1840: {v_res(H):.2f} V**; HSH1840 + HS1225: "
       f"{v_res(['HSH1840', 'HS1225']):.2f} V.\n")

    # ---------------- 3
    pr("## 3. Runtime envelope at EOL (F1)\n")
    pr("EOL = C min × 0.7, ESR max × 2 [S]; cold factors from §2 of the study (proxy). Ambient = can temperature (no self-heating credit). "
       "Minutes from float min to V_RES max, loaded, ACT at 1.232 W, η 0.85, 300 cd/m² unless stated.\n")
    pr("| Store, float | Ambient °C | C F | ESR Ω | min | margin vs 15 min s | reserve s (40 cd/m²) | 400 cd/m² min | ACT+H min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η for 15 min |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = [(f"HSH1840 @{VF:.2f} V (candidate)", H, VF), ("HSH1840 @3.30 V (round 2)", H, 3.30), ("HSH1840 @3.40 V", H, 3.40),
            (f"HSH1840 + HS1225 @{VF:.2f} V", ["HSH1840", "HS1225"], VF), ("HSH1840 + HS1225 @3.30 V", ["HSH1840", "HS1225"], 3.30)]
    must = {}
    for lab, keys, vf in rows:
        for ta in (35, 25, 15, 5, -15):
            s = score(keys, vf, ta, "eol", ACT, 1.232)
            s4 = score(keys, vf, ta, "eol", ACT, 1.232, led=LED_400_W)
            sh = score(keys, vf, ta, "eol", ENVELOPES[2][2], 1.232)
            e80 = score(keys, vf, ta, "eol", ACT, 1.232, eta=0.80)
            e90 = score(keys, vf, ta, "eol", ACT, 1.232, eta=0.90)
            s13 = score(keys, vf, ta, "eol", ACT, 1.30)
            be = eta_breakeven(keys, vf, ta, ACT, 1.232)
            must[(lab, ta)] = (s, sh, s4)
            req = T_REQ if 15 <= ta <= 35 else T_SHOULD if ta == 5 else None
            tag = "" if req is None else (" ✓" if s["t"] >= req else " ✗")
            pr(f"| {lab} | {ta} | {s['c']:.0f} | {s['r']:.3f} | **{fm(s['t'])}**{tag} | {s['t'] - T_REQ:+.0f} | {s['tres']:.0f} | "
               f"{fm(s4['t'])} | {fm(sh['t'])} | {fm(e80['t'])} | {fm(e90['t'])} | {fm(s13['t'])} | {be:.3f} |")
    pr("\nMust: ≥ 15 min at 15, 25 and 35 °C (✓/✗ on the ACT column). Should: ≥ 10 min at 5 °C. −15 °C is best effort (DU7 below 5 °C). "
       "The reserve column must be ≥ 60 s.\n")
    s15 = must[(f"HSH1840 @{VF:.2f} V (candidate)", 15)]
    pr(f"**Candidate at the Must corner (15 °C, EOL):** ACT {fm(s15[0]['t'])} min ({s15[0]['t'] - T_REQ:+.0f} s), ACT+H bound "
       f"{fm(s15[1]['t'])} min ({s15[1]['t'] - T_REQ:+.0f} s), 400 cd/m² {fm(s15[2]['t'])} min.\n")

    # ---------------- 4
    pr("## 4. Life (F2: sensitivity only; hold H-STORE-LIFE)\n")
    pr("Eaton supports 1000 h at 3.8 V and 70 °C to ΔC ≤ 30 %, ESR ≤ 200 % [S]. Below is an extrapolation, not an assurance: ×2 per 10 °C, "
       "×2 per k volts below 3.8 V at the float maximum.\n")
    pr("| Float | k | 25 °C | 35 °C | 45 °C |\n|---|---|---|---|---|")
    for vf in (3.30, VF, 3.40):
        for kn, k in K_V.items():
            pr(f"| {vf:.2f} V | {kn} | {life_y('HSH1840', vf, 25, k):.1f} | {life_y('HSH1840', vf, 35, k):.1f} | {life_y('HSH1840', vf, 45, k):.1f} |")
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
    pr("### 5b. UX-2 recharge targets (FW-2 deferral; charge at 25 °C; 1.232 W)\n")
    pr("Session = 15 min ACT from float min (or to V_RES if sooner). V5 / V15 = OCV from which 5 / 15 min of ACT reach V_RES max at 25 °C "
       "for that cell ('≥ 5 min restored' / UX-full). CV98 = OCV ≥ 98 % of VREG min (STAT typ only, no tolerance [S SLUSDY6]); reported, "
       "not used as the UX criterion. Cut-off start = UV trip min OCV. Targets: (a) ≥ 5 min after 10 min dark; (b) UX-full ≤ 60 min from "
       "the session end; (c) cut-off → V5 ≤ 30 min.\n")
    pr("| Life | Dark state | V5 V | V15 V | Session end OCV | (a) restored after 10 min, min | (b) session end → UX-full, min | session end → CV98, min | (c) cut-off → V5, min | pass |")
    pr("|---|---|---|---|---|---|---|---|---|---|")
    vreg = VF*FB_LO
    vres = v_res(H)
    d_ok = []
    for d in [None, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]:
        allp = True
        lines = []
        for life in ("eol", "new-max"):
            c, r = cell(H, 25, life)
            pe = p_cell(LED_300_W, ACT, 1.232)
            v5 = v_for(c, r, pe, vres*(1 + ADC_TOL), 300)
            v15 = v_for(c, r, pe, vres*(1 + ADC_TOL), 900)
            sd = discharge(c, r, vreg, vres*(1 + ADC_TOL), pe, tmax=T_REQ)
            v_end = sd[1]
            rd = rest_dark(d)
            _, v10 = recharge(c, r, v_end, vreg, rd, v5, t_end=600)
            ta_, *_ = discharge(c, r, v10, vres*(1 + ADC_TOL), pe)
            tb, _ = recharge(c, r, v_end, vreg, rd, v5, v_target=v15)
            tcv, _ = recharge(c, r, v_end, vreg, rd, v5, v_target=0.98*vreg)
            tc, _ = recharge(c, r, UV_LO, vreg, rd, v5, v_target=v5)
            ok = ta_ >= 300 and tb <= 3600 and tc <= 1800
            allp &= ok
            lines.append(f"| {life} | {'DK' if d is None else f'DK-RX D={d:.0%}'} | {v5:.3f} | {v15:.3f} | {v_end:.3f} | {fm(ta_)} | {fm(tb)} | "
                         f"{fm(tcv)} | {fm(tc)} | {'✓' if ok else '✗'} |")
        for ln in lines:
            pr(ln)
        if d is not None and allp:
            d_ok.append(d)
    dmax = max(d_ok) if d_ok else None
    pr(f"\n**Bounded-RX rule:** all three targets pass at EOL and new-max for dark RX duty up to **D = {dmax:.0%}** (grid above), with FW-2 "
       "deferral of the BT1 recharge below V5 and the hold-up recharge assumed to run from V5 onward.\n" if dmax is not None else
       "\n**No RX duty on the grid passes all three targets.**\n")
    # cut-off without FW-2
    c, r = cell(H, 25, "eol")
    pe = p_cell(LED_300_W, ACT, 1.232)
    v5 = v_for(c, r, pe, vres*(1 + ADC_TOL), 300)
    tnf, _ = recharge(c, r, UV_LO, vreg, rest_dark(1.0), v5, fw2=False, v_target=v5)
    pr(f"Without FW-2 (hold-up recharging throughout) at continuous dark RX, EOL: cut-off → V5 = {fm(tnf)} min (the round-2 F3 case).\n")
    # charging at 5 C (Should corner)
    c5, r5 = cell(H, 5, "eol")
    pe5 = p_cell(LED_300_W, ACT, 1.232)
    v5c = v_for(c5, r5, pe5, vres*(1 + ADC_TOL), 300)
    t5c, _ = recharge(c5, r5, UV_LO, vreg, rest_dark(dmax if dmax is not None else None), v5c, v_target=v5c)
    pr(f"At 5 °C (charging enabled at ≥ 5 °C at the can), EOL, D = {(dmax if dmax is not None else 0):.0%}: cut-off → 5 min restored at 5 °C = {fm(t5c)} min.\n")

    # ---------------- 6
    pr("## 6. Protection numbers (F4, F5)\n")
    _, cmax, r0 = combo(H)
    p_ = PARTS["HSH1840"]
    pr(f"- Stored energy at the float max {fmax:.3f} V, C max {cmax:.0f} F: {0.5*cmax*fmax**2:.0f} J (rated {p_['wh']} Wh = "
       f"{p_['wh']*3600:.0f} J) [C/S]. At OV2 max {ov2[1]:.3f} V: {0.5*cmax*ov2[1]**2:.0f} J.")
    pr("\n**Fault current and fuse clearing** (fuse " + FUSE["mpn"] + f": {FUSE['i_n']} A, cold R {FUSE['r']*1e3:.0f} mΩ typ ±25 %, "
       f"melting I²t {FUSE['i2t_melt']} A²s at 10 × In, interrupting rating {FUSE['ir']:.0f} A at {FUSE['v']} VDC; 200 % clears ≤ 60 s, "
       f"100 % holds ≥ 4 h; −20…+105 °C [S {FUSE['src']}]).\n")
    pr("| Case | V source | R loop mΩ | Prospective A | vs IR 50 A | Melt time (I²t_melt / I²) | Notes |\n|---|---|---|---|---|---|---|")
    esr_min = r0*ESR_MIN_F
    for lab, v, rl, note in (
            ("Hard short after the fuse (cell side of Q_D), OV2 max, ESR min [E]", ov2[1], esr_min + R_FUSE[0] + R_TRACE, "worst for IR"),
            ("Same, ESR 0.25 × initial max (stress) [E]", ov2[1], r0*0.25 + R_FUSE[0] + R_TRACE, "sensitivity"),
            ("Hard short after the fuse, float min, EOL ESR", fmin, r0*EOL_ESR*1.0 + R_FUSE[2] + R_TRACE, "slowest clear (hot cell, aged)"),
            ("Hard short after the fuse, 5 °C EOL ESR, UV-region cell 2.7 V", 2.7, r0*EOL_ESR*cold(5)[1] + R_FUSE[2] + R_TRACE, "cold, low cell"),
            ("Short after Q_D (TPS63802 VIN), ESR min", ov2[1], esr_min + R_FUSE[0] + R_QD + R_TRACE, "Q_D in the loop"),
            ("Short ahead of the fuse (cell pad to pad)", ov2[1], esr_min + R_TRACE, "**not fuse-protected: layout rule**")):
        ia_ = v/rl
        mt = FUSE["i2t_melt"]/ia_**2 if "ahead" not in lab else float("nan")
        pr(f"| {lab} | {v:.3f} | {rl*1e3:.0f} | {ia_:.1f} | {'OK' if ia_ <= FUSE['ir'] else 'EXCEEDS'} | "
           f"{'—' if mt != mt else f'{mt*1e3:.2f} ms'} | {note} |")
    i_norm = p_cell(LED_300_W, ENVELOPES[2][2], 1.232)/UV_LO
    i_norm4 = p_cell(LED_400_W, ENVELOPES[2][2], 1.232)/UV_LO
    pr(f"\n- Normal maximum fuse current: ACT+H at the store cap, η 0.85, at the UV trip min: **{i_norm:.3f} A** ({i_norm/FUSE['i_n']:.0%} of "
       f"rating); at 400 cd/m² (not permitted on the store by UX): {i_norm4:.3f} A. Charge ≤ {I_SET[2]*1e3:.0f} mA. TPS63802 start-up is "
       "soft-started (current-limit ramp 224 µs [S SLVSEU9D]); its input-capacitor charge through Q_D is bounded by I²t = C V² / 2R = "
       f"{10e-6*ov2[1]**2/(2*(esr_min + R_FUSE[0] + R_QD + R_TRACE)):.2e} A²s for 10 µF [C], ≪ the melting I²t.")
    i_nc = FUSE["i_n"]*1.0
    pr(f"- **Converter-limited faults do not clear the fuse.** TPS63802 limits the input current (peak 4–5.75 A boost, 3.8 A typ buck; "
       "'behaves similar to a current source' [S SLVSEU9D 9.4.2.1]); a soft V_BR fault can hold the cell at ≤ "
       f"{i_nc:.1f} A for hours without opening the fuse. Bounded by the **store over-current trip** (OC, §5 of the study): a 50 mΩ "
       f"sense + TLV7041 at 0.6 A nominal pulls TPS3840PL26 MR low → Q_D off, retry after the CT delay ≈ {CT_DELAY} s [E]; firmware "
       "latches STORE_ON low on the second trip. Duty-cycle energy per retry ≤ 1.5 A × 3.6 V × 50 µs ≈ 0.3 mJ [E].")
    tot = p_["leak"] + LEAK_BOARD
    c_new = combo(H)[0]
    pr("\n**Storage (cell leakage at the 72 h spec, 70 µA, a bound [S]; board " f"{LEAK_BOARD*1e6:.1f} µA behind the open switches [S/E])**\n")
    pr("| Start | to V_OK max V | new C min (680 F) days | EOL (476 F) days |\n|---|---|---|---|")
    for lab, v0 in (("float min", fmin), ("ship at 3.0 V", 3.0), ("ship at 2.9 V", 2.9), ("after a UV cut-off (trip min OCV)", UV_LO)):
        pr(f"| {lab} {v0:.3f} V | {vok_hi:.3f} | {c_new*(v0 - vok_hi)/tot/86400:.1f} | {c_new*EOL_C*(v0 - vok_hi)/tot/86400:.1f} |")
    pr("\nThe 72 h leakage figure overstates long-term self-discharge; Eaton's long-term figure is [U] (FAE question). "
       f"Nominal case (trip {UV_NOM:.2f}, V_OK {V_OK:.3f}): {c_new*(UV_NOM - V_OK)/tot/86400:.1f} days after a cut-off at the bound.\n")

    pr("## 7. VA deltas against contract rev 9 (F5)\n")
    for nm, io in zip(("min", "nom", "max"), I_OS):
        pr(f"- Added V_BR capacitance {C_VBR_ADD*1e6:.0f} µF [E]: +{C_VBR_ADD*B.VBUCK_MAX*1e3:.3f} mC; at I_OS {nm} {io*1e3:.0f} mA "
           f"+{C_VBR_ADD*B.VBUCK_MAX/io*1e3:.2f} ms on the U90 enable. V_PRE capacitance is **not** charged at the U90 enable: the TPS61023 "
           "is held in shutdown (true disconnect [S SLVSF14B]) until CHG_ALLOW." if nm == "min" else
           f"- At I_OS {nm} {io*1e3:.0f} mA: +{C_VBR_ADD*B.VBUCK_MAX/io*1e3:.2f} ms.")
    pr(f"- New always-on 3V3 load (REST side, outside U90): 2 × TLV7042 + TLV7041 + REF35 IQ max + the NTC divider at 5 °C = "
       f"**{P_3V3_ADD*1e3:.2f} mW** [C]; it is present in the first second ({P_3V3_ADD/3.3*1e3:.3f} mA at 3V3) and in every dark state.")
    pr("- First second: SHED at reset holds U90 off; the store chain behind U90 draws nothing from the line → only the 3V3 term above.")
    pr(f"- H-VA-FAULT: the branch is billed at I_OS max ({I_OS[2]*1e3:.0f} mA) and the store is not credited; every new part on V_BR is "
       f"behind U90. Charger at max with the V_BR loop failed: {i_branch(I_SET[2], 3.0):.3f} A at V_BR 3.0 V ≤ I_OS max. A TPS61023 or "
       "TPS63802 input short is a V_BR short (I_OS). TPS63802 reverse (MODE fault) draws from V_BR inside the I_OS billing, and OV2 disables it; Q90/Q90B block VBUCK. → no change "
       "to the modelled fault VA beyond the 3V3 term.\n")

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
