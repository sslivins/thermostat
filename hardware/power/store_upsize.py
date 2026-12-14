"""Energy-store upsizing study, round 2 (issue #9). Calculated, not measured.

Scores the lead's ruling (#9 7709808448): >= 15 min of continuous active-touch screen at the 3.0 VA
floor, at end of life, with tolerances; 1 x Eaton HS1625 lithium-ion capacitor (LIC) in the current
slot, HS1225 reserved. Closes review #9 7709889198 findings 1-5 as far as a calculation can.

Imports buffer.py (throttle, VBUCK, loads, LED driver) and reads store_prices.json (exact-MPN
availability snapshot, store_prices.py). stdlib only:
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
from envelope import TX_mA              # noqa: E402

# =============================================================== 1. load envelope
RX_W = 0.394            # continuous Wi-Fi RX, rail W [C holdup_e2.py / rework.py RX]
TX_W = TX_mA(0.377)     # 21 dBm TX burst, rail W (377 mA + 10 %) [S S31 DS v0.6 Tab 5-5 via envelope.py]
TXAVG = B.L["TXAVG"][0] # 2 % TX already inside REST_AWAKE / REST_DARK [C buffer.py]
D_TX = 0.05             # FW-TX1: TX airtime <= 5 % in every 200 ms window [S contract line-cap row]
RADAR_AWAKE, RADAR_DARK = 2.96e-3, 17.18e-3   # W at VBUCK max, radar island on VBUCK [C cr3_radar.out.md s4]
RX_PS = 0.10            # sensitivity only: RX duty with Wi-Fi power save (DTIM listen) [E, needs a FW rule]
P_SET = {"L1 1.30 W": 1.30, "contingency 1.232 W": 1.232}   # throttle set points [S contract L1]
ETA_SB = 0.85           # TPS63802 store -> V_BR lower bound [E: SLVSEU9D Fig 10-9, PFM 3.3 V out 100 mA,
                        #  2.5-4.1 V in reads 0.90-0.93 typ; no guaranteed minimum is published]
ETA_SB_TYP = 0.90
VBR_REG = (3.00*0.99*0.998, 3.00, 3.00*1.01*1.002*1.01)   # TPS63802 V_BR set: FB +-1 %, 0.1 % divider,
                        # +1 % PFM offset on the top [E]; replaces TPS61021A (2.919-3.106 V)
LED_FLOOR_W = B.led_w(B.LED_FLOOR)   # 78 mA ~ 300 cd/m2 floor, driver input at V_BR 3.0 V [C buffer.py]
LED_MAX_W = B.led_w(B.LED_MAX)       # 140 mA
LED_LMIN_W = B.led_w(B.LED_LMIN)     # 21 mA ~ 45 cd/m2 (L5 / degraded)
T_REQ = 900.0                        # s, 15 min ruling


def radio(rx_frac=1.0):
    """Average radio rail W: TX for D_TX of the time, RX (or idle) the rest."""
    return (1 - D_TX)*rx_frac*RX_W + D_TX*TX_W


ENVELOPES = [  # key, label, rest W (VBUCK side, includes radar), hold-up recharge concurrent
    ("LEG", "round 1 legacy: REST awake (2 % TX, no RX), no radar", B.REST_AWAKE, False),
    ("ACT", "active touch, contract radio (continuous RX + 5 % TX), radar AWAKE",
     B.REST_AWAKE - TXAVG + radio() + RADAR_AWAKE, False),
    ("ACT+H", "ACT + hold-up cell recharge (0.176 W) concurrent", B.REST_AWAKE - TXAVG + radio() + RADAR_AWAKE + B.L["HOLDCHG"][0], True),
    ("PS", "sensitivity: ACT with Wi-Fi power save (RX duty 10 %) [needs FW rule]",
     B.REST_AWAKE - TXAVG + radio(RX_PS) + RADAR_AWAKE, False),
]


def branch_w(rest, p_set):
    """Line power into V_BR while throttled: (I_CAP min - I_rest) x V_BR min; >= 0 [C buffer.py s5 method]."""
    imin = B.throttle(p_set)[0]
    return max(0.0, imin - rest/B.VBUCK_MIN)*VBR_REG[0]


def p_cell(led_w, rest, p_set, eta=ETA_SB):
    """Store terminal power (into the TPS63802) for a backlight load at V_BR."""
    return max(0.0, led_w - branch_w(rest, p_set))/eta


# =============================================================== 2. stores
# C nominal F, C tolerance (minus), ESR max initial ohm (DC), leakage uA (72 h, 20-25 C), T_max rated
# (life anchor), T_min operating, V_min allowed, V_min rated working (None = same), Wh, short-circuit A
PARTS = {
 "HS1625": dict(mpn="HS1625-3R8227-R", c=220, tol=0.20, esr=0.100, leak=12e-6, tmax=70, tmin=-15, vmin=2.2, vrated=None,
                wh=0.293, isc=38, icont=1.1, size="Dia 16.5 x 27 max, 7.5 mm pitch", src="Eaton TD 11043 (11/2021)"),
 "HSL1625": dict(mpn="HSL1625-3R8227-R", c=220, tol=0.20, esr=0.100, leak=25e-6, tmax=60, tmin=-25, vmin=2.2, vrated=None,
                 wh=0.293, isc=38, icont=1.1, size="Dia 16.5 x 27 max", src="Eaton TD 11043 (11/2021)"),
 "HS1225": dict(mpn="HS1225-3R8127-R", c=120, tol=0.20, esr=0.200, leak=7e-6, tmax=70, tmin=-15, vmin=2.2, vrated=None,
                wh=0.160, isc=19, icont=0.6, size="Dia 12.9 x 27 max, 5 mm pitch", src="Eaton TD 11043 (11/2021)"),
 "HSH1630": dict(mpn="HSH1630-3R8457-R", c=450, tol=0.20, esr=0.060, leak=70e-6, tmax=70, tmin=-25, vmin=2.2, vrated=2.5,
                 wh=0.512, isc=63.3, icont=2.25, size="Dia 16 x 30 +-2, 7.5 mm pitch", src="Eaton ELX1491 (01/2025)"),
 "HSH1840": dict(mpn="HSH1840-3R8857-R", c=850, tol=0.20, esr=0.070, leak=70e-6, tmax=70, tmin=-25, vmin=2.2, vrated=2.5,
                 wh=0.967, isc=54.3, icont=4.25, size="Dia 18 x 40 +-2, 7.5 mm pitch", src="Eaton ELX1491 (01/2025)"),
 "VEL13353": dict(mpn="VEL13353R8257G", c=250, tol=0.10, esr=0.100, leak=10e-6, tmax=70, tmin=-25, vmin=2.2, vrated=2.5,
                  wh=None, isc=None, icont=None, size="Dia 12.5 (13.5 max) x 35 +-1.5", src="VinaTech VEL13353R8257G v1.4 (2022)"),
 "LIC1840": dict(mpn="LIC1840RS3R8107", c=100, tol=0.15, esr=0.060, leak=None, tmax=70, tmin=-30, vmin=2.2, vrated=None,
                 wh=None, isc=None, icont=None, size="Dia 18 x 40", src="Taiyo Yuden LIC1840RS3R8107 (2021), lifecycle Non-preferred"),
}
EOL_C = 0.70            # endurance end criterion dC <= 30 % [S Eaton TD 11043 / ELX1491 life row; VinaTech, Taiyo same]
EOL_ESR = 2.0           # endurance end criterion ESR <= 200 % of initial; applied to the initial maximum [S same rows]
COLD = {25: (1.00, 1.0), 35: (1.00, 1.0), 45: (1.00, 1.0)}   # (C factor, ESR factor) at or above 25 C


def cold(t):
    """C and ESR factors below 25 C. Anchor: Eaton HSH ELX1491 low-temperature row, -25 C: dC <= 50 %,
    ESR <= 1000 % [S for HSH]; used as the HS/HSL/VinaTech proxy [U]. Linear in T for C,
    log-linear for ESR."""
    if t >= 25:
        return 1.0, 1.0
    f = (25 - t)/50.0
    return 1 - 0.5*f, 10**f


def combo(keys):
    ps = [PARTS[k] for k in keys]
    c = sum(p["c"]*(1 - p["tol"]) for p in ps)                         # min new C
    cmax = sum(p["c"]*(1 + (0.30 if p is PARTS.get("VEL13353") else p["tol"])) for p in ps)
    g = sum(1/p["esr"] for p in ps)
    return c, cmax, 1/g


# =============================================================== 3. thresholds
FB_LO, FB_HI = 0.99*0.998, 1.01*1.002       # BQ25173 FB 0.8 V +-1 % [S SLUSDY6 6.5], 0.1 % divider
UV_TOL = 0.015                               # TPS3840 VIT- +-1.5 %, -40..125 C [S SNVSB03E 6.5]
UV_HYS = (0.075, 0.125)                      # TPS3840 VHYS for VIT- 1.6-3.0 V [S SNVSB03E 6.5]
ADC_TOL = 0.010                              # V_RES sensing, ADS7953 CH13 + REF3125 + divider [E]
OV_NOM, OV_TOL = 3.72, 0.012                 # TLV7031 + REF3125 + 0.1 % divider [E]
DEG_S = 60.0                                 # s of degraded UI (45 cd/m2) the reserve must carry [E, UX to confirm]
RES_FLOOR_J = 0.779                          # contract L5 reserve [S contract DU1/L5]


def uv_nom(part_keys):
    """TPS3840 fixed VIT-: 2.40 V if all cells allow 2.2 V; 2.55 V if any cell has a 2.5 V rated minimum."""
    return 2.55 if any(PARTS[k]["vrated"] for k in part_keys) else 2.40


def discharge(c, esr, v0, v_stop, p, dt=0.25, tmax=7200):
    """Constant-power discharge of an ideal C + series R. Returns (t_s, ocv_end, i_end, collapsed)."""
    v, t, i = v0, 0.0, 0.0
    while t < tmax:
        disc = v*v - 4*esr*p
        if disc <= 0:
            return t, v, i, True
        i = (v - math.sqrt(disc))/(2*esr)
        if v - i*esr <= v_stop:
            return t, v, i, False
        v -= i*dt/c
        t += dt
    return t, v, i, False


def score(keys, vf, t_can, life, env_rest, p_set, led=None, eta=ETA_SB, ures=None):
    """Seconds of active screen from float (min) to V_RES (max, loaded), and the reserve seconds after it.
    life: 'new' (C min, ESR max initial) or 'eol' (C min x 0.7, ESR max x 2)."""
    c0, _, r0 = combo(keys)
    cf, rf = cold(t_can)
    c = c0*cf*(EOL_C if life == "eol" else 1)
    r = r0*rf*(EOL_ESR if life == "eol" else 1)
    led = LED_FLOOR_W if led is None else led
    p = p_cell(led, env_rest, p_set, eta)
    uv = uv_nom(keys)
    vres = ures if ures is not None else v_res(keys)
    t, ocv, i, col = discharge(c, r, vf*FB_LO, vres*(1 + ADC_TOL), p)
    # reserve: degraded UI from the session end (V_RES min, worst), cut at the UV supervisor max
    ocv_r = vres*(1 - ADC_TOL) + i*r
    p_deg = p_cell(LED_LMIN_W, env_rest, p_set, eta)
    tr, _, _, _ = discharge(c, r, ocv_r, uv*(1 + UV_TOL), p_deg)
    # low-ESR corner (ESR -> 0, no published minimum): the session ends with OCV ~ V_RES min
    tr0, _, _, _ = discharge(c, 1e-3, vres*(1 - ADC_TOL), uv*(1 + UV_TOL), p_deg)
    v0 = min(ocv_r, vres*(1 - ADC_TOL))
    return dict(t=t, ocv=ocv, i=i, collapsed=col, c=c, r=r, p=p, tres=min(tr, tr0), p_deg=p_deg,
                e_res=0.5*c*(v0**2 - (uv*(1 + UV_TOL))**2))


_VRES = {}


def v_res(keys):
    """Lowest V_RES (10 mV grid) whose reserve meets DEG_S and RES_FLOOR_J for EOL C at 25, 35 and 5 C,
    worst set point and active envelope."""
    k = tuple(keys)
    if k in _VRES:
        return _VRES[k]
    uv = uv_nom(keys)
    rest = ENVELOPES[1][2]
    v = round(uv + 0.02, 2)
    while v < 3.3:
        ok = True
        for tc in (35, 5):
            s = score(keys, 3.6, tc, "eol", rest, 1.232, ures=v)
            if s["tres"] < DEG_S or s["e_res"] < RES_FLOOR_J:
                ok = False
                break
        if ok:
            break
        v = round(v + 0.01, 2)
    _VRES[k] = v
    return v


# =============================================================== 4. life (sensitivity, not an Eaton assurance)
K_V = {"central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same)": 0.212,
       "weak 0.33 V/doubling [E]": 0.33,
       "no voltage benefit (floor)": None}
SUP_H = 1000.0          # h at rated voltage and T_max, dC <= 30 %, ESR <= 200 % [S]


def life_y(part, vf, t, k):
    vhi = vf*FB_HI
    h = SUP_H * 2**((PARTS[part]["tmax"] - t)/10.0)
    if k:
        h *= 2**((3.8 - vhi)/k)
    return h/8766.0


# =============================================================== 5. charger
V_PRE = 4.10                                  # TPS61023 output (BQ25173 input) [E design]
V_PRE_LO, V_PRE_HI = V_PRE*0.975*0.998, V_PRE*1.025*1.002   # VREF +-2.5 % [S SLVSF14B 6.5], 0.1 % divider
ETA_PRE = 0.85                                # TPS61023 3.25-3.5 V -> 4.1 V, 0.1-0.2 A [E lower bound]
V_BR_DPM = 3.25                               # V_BR regulation point of the charge-current loop [E design]
V_BR_FREE = B.V_BR_LMIN                       # 3.30 V: V_BR with the throttle out of limit [S buffer.py]
IQ_IN = 0.6e-3 + 0.1e-3                       # BQ25173 IQ_IN max charging 0.6 mA [S SLUSDY6] + TPS61023 [E]
VSLEEP = 0.175 + 0.080                        # BQ25173 VSLEEPZ max + hysteresis [S SLUSDY6 6.5]
R_PATH = 0.10                                 # fuse + traces, ohm [E]
E96 = B.E96


def i_branch(i_chg, vbr):
    return V_PRE_HI*i_chg/(ETA_PRE*vbr) + IQ_IN


def i_avail(p_set, rest_dark, hold=False):
    i = B.throttle(p_set)[0] - rest_dark/B.VBUCK_MIN
    if hold:
        i -= B.L["HOLDCHG"][0]/B.VBUCK_MIN
    return i


DARK = [  # key, label, dark REST W (VBUCK side, incl. radar)
    ("DK", "dark, contract REST_DARK (2 % TX) + radar DARK", B.REST_DARK + RADAR_DARK),
    ("DK-RX", "dark, contract radio worst (continuous RX + 5 % TX) + radar DARK", B.REST_DARK - TXAVG + radio() + RADAR_DARK),
]


def pick_riset(margin=0.05):
    """Smallest E96 R_ISET (highest current) whose max current (K 330, R -1 %) keeps the charger branch
    draw >= margin below the available dark current at 1.232 W, contract REST_DARK, no hold-up recharge,
    with V_BR at the free (unthrottled) value."""
    ia = i_avail(1.232, DARK[0][2])
    best = None
    for dec in (1e3, 10e3):
        for m in E96:
            r = m*dec
            if r < 375 or r > 30e3:
                continue
            imax = 330/(r*0.99)
            if i_branch(imax, V_BR_FREE) <= ia*(1 - margin) and (best is None or r < best):
                best = r
    return best


def charge(c, esr, v0, vreg, i_set, i_av, dt=1.0, t_end=None, v_target=None, tmax=6*3600):
    """CC/CV charge: I = min(I_set, branch-limited I, CV (vreg - ocv)/(esr + R_PATH), dropout).
    Stops at t_end or when ocv >= v_target. Returns (t, ocv)."""
    i_lim = max(0.0, (i_av - IQ_IN)*ETA_PRE*V_BR_DPM/V_PRE_HI)
    v, t = v0, 0.0
    while t < tmax:
        if t_end is not None and t >= t_end:
            break
        if v_target is not None and v >= v_target:
            break
        i = min(i_set, i_lim, max(0.0, (vreg - v)/(esr + R_PATH)), max(0.0, (V_PRE_LO - VSLEEP*0 - v)/(B.RON_CHG + esr)))
        if i <= 1e-6:
            return float("inf"), v
        v += i*dt/c
        t += dt
    return t, v


# =============================================================== 6. protection / VA
C_VBR_ADD = 54e-6       # net V_BR capacitance added (TPS63802 out + TPS61023 in, less TPS61021A) [E]
I_OS = (0.303, 0.345, 0.392)   # TPS2553 RILIM 76.8 k [S energy-buffer.md U90]
LEAK_BOARD = 0.7e-6 + 0.8e-6 + 0.5e-6   # TPS3840 IDD max + BQ25173 IQ_OUT max + FET/NTC-off [S/S/E]


def prices():
    try:
        return json.load(open(os.path.join(HERE, "store_prices.json")))
    except Exception:
        return None


# =============================================================== output
def fm(s):
    return f"{s/60:.1f}"


def main():
    pr = print
    pr("# Store upsize, round 2 (issue #9): calculation output\n")
    pr("`store_upsize.py`, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, "
       "[C] calculated, [E] estimate/design choice, [U] unverified proxy.\n")

    # ---------------- 1
    pr("## 1. Active-touch load envelope (finding 1)\n")
    pr(f"LED at the 300 cd/m² floor (78 mA) {LED_FLOOR_W:.3f} W, at 140 mA {LED_MAX_W:.3f} W, at L_min 21 mA (45 cd/m²) "
       f"{LED_LMIN_W:.3f} W, driver input at V_BR [C buffer.py]. Radio: RX {RX_W} W, TX burst {TX_W:.3f} W, FW-TX1 D = {D_TX:.0%} "
       f"→ {radio():.4f} W average (contract basis). REST_AWAKE {B.REST_AWAKE:.4f} W already includes CPU 0.198 W [E], panel + CTP "
       f"0.247 W [S max], RGB stream 0.080 W [E] and 2 % TX {TXAVG:.4f} W, which is replaced by the radio term. "
       f"V_BR regulated by the TPS63802 at {VBR_REG[0]:.3f}–{VBR_REG[2]:.3f} V. Branch line W = (I_CAP min − REST / VBUCK min) × V_BR min.\n")
    pr("| Envelope | REST W (VBUCK) | Set point | I_CAP min A | Branch line W | Store W at V_BR (floor) | Store W at cell, η 0.85 | at η 0.90 typ | J for 15 min at cell (η 0.85) |")
    pr("|---|---|---|---|---|---|---|---|---|")
    for key, lab, rest, _ in ENVELOPES:
        for pn, ps in P_SET.items():
            bw = branch_w(rest, ps)
            pr(f"| {key}: {lab} | {rest:.4f} | {pn} | {B.throttle(ps)[0]:.4f} | {bw:.4f} | {LED_FLOOR_W - bw:.4f} | "
               f"{p_cell(LED_FLOOR_W, rest, ps):.4f} | {p_cell(LED_FLOOR_W, rest, ps, ETA_SB_TYP):.4f} | {p_cell(LED_FLOOR_W, rest, ps)*T_REQ:.0f} |")
    act = ENVELOPES[1][2]
    pr(f"\nScoring envelope: **ACT at 1.232 W** (worst set point) unless stated. Round 1 used LEG at 1.232 W: "
       f"{LED_FLOOR_W - branch_w(B.REST_AWAKE, 1.232):.3f} W at V_BR (the 0.251 W figure). ACT+H: the hold-up recharge (outside the "
       f"branch) takes the remaining line share, so the store carries the whole LED. Only time at ≥ the 300 cd/m² floor counts toward "
       f"15 min; at 140 mA the store load is {p_cell(LED_MAX_W, act, 1.232):.3f} W (sensitivity, §3c).\n")

    # ---------------- 2
    pr("## 2. Thresholds: float, loaded cut-off and the degraded-session reserve\n")
    pr(f"- Float: BQ25173 FB 0.8 V ±1 %, 0.1 % divider → V_float × {FB_LO:.4f} … × {FB_HI:.4f} [S SLUSDY6 6.5]. The 15 min "
       "count starts at the minimum float (CV holds indefinitely while dark; no termination).")
    pr(f"- Independent loaded cut-off: TPS3840PH (push-pull, active high) on the cell terminal, fixed VIT− **2.40 V** (cells with a 2.2 V "
       f"minimum) or **2.55 V** (HSH, VinaTech: 2.5 V minimum rated working), ±{UV_TOL:.1%} (−40…125 °C), hysteresis "
       f"{UV_HYS[0]*1e3:.0f}–{UV_HYS[1]*1e3:.0f} mV, IDD ≤ 0.7 µA [S SNVSB03E 6.5]. It opens the discharge P-FET; because it senses the "
       "loaded terminal, the cell OCV is always ≥ the trip (orderable 2.4 V / 2.55 V variants [U]).")
    pr(f"- V_RES (firmware, ADS7953 CH13, ±{ADC_TOL:.0%} [E]): the end of the counted 15 min and the start of the degraded "
       f"session (45 cd/m²). Chosen per store as the lowest 10 mV step for which the reserve from V_RES min to the UV trip max carries "
       f"≥ {DEG_S:.0f} s of degraded UI [E, UX] and ≥ {RES_FLOOR_J} J (contract L5) at EOL, 35 °C and 5 °C, ACT at 1.232 W. "
       "The reserve is not counted in the 15 min.")
    pr(f"- Cold/aged ESR: initial DC ESR max × 2 at EOL [S] × cold factor (×1 at ≥ 25 °C → ×10 at −25 °C, log-linear; C −50 % at −25 °C, "
       "linear) [S HSH ELX1491 low-temperature row; U as a proxy for HS/HSL/VinaTech].\n")

    # ---------------- 3
    pr("## 3. 15 min score per store (EOL unless stated)\n")
    pr("C basis: nominal × (1 − tolerance) × 0.7 (EOL); ESR: max initial × 2. Envelope ACT; 'min' = time from float min to V_RES max "
       "(loaded); margin vs 900 s. Reserve = degraded seconds after V_RES.\n")
    cand = [("HS1625 @3.6 V (ruled)", ["HS1625"], 3.6), ("HS1625 @3.5 V", ["HS1625"], 3.5), ("HS1625 @3.4 V", ["HS1625"], 3.4),
            ("HS1625 @3.7 V", ["HS1625"], 3.7), ("HSL1625 @3.6 V", ["HSL1625"], 3.6),
            ("HS1625 + HS1225 @3.6 V (reserved 2nd cell)", ["HS1625", "HS1225"], 3.6),
            ("HS1625 + HS1225 @3.5 V", ["HS1625", "HS1225"], 3.5),
            ("HSH1630 @3.5 V", ["HSH1630"], 3.5), ("HSH1630 @3.4 V", ["HSH1630"], 3.4),
            ("HSH1840 @3.4 V", ["HSH1840"], 3.4), ("HSH1840 @3.3 V", ["HSH1840"], 3.3), ("HSH1840 @3.2 V", ["HSH1840"], 3.2),
            ("VEL13353 @3.6 V", ["VEL13353"], 3.6),
            ("2 x LIC1840RS @3.6 V", ["LIC1840", "LIC1840"], 3.6)]
    pr("| Store | V_RES nom | UV trip nom | C F (EOL) | ESR Ω (EOL) | 35 °C, 1.232 W: min | margin s | reserve s | 35 °C, 1.30 W: min | "
       "25 °C new: min | 5 °C EOL: min | −15 °C EOL: min | ACT+H 35 °C: min | PS 35 °C: min | 140 mA 35 °C: min |")
    pr("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    res = {}
    for lab, keys, vf in cand:
        vr = v_res(keys)
        s = score(keys, vf, 35, "eol", act, 1.232)
        s13 = score(keys, vf, 35, "eol", act, 1.30)
        sn = score(keys, vf, 25, "new", act, 1.232)
        s5 = score(keys, vf, 5, "eol", act, 1.232)
        sm = score(keys, vf, -15, "eol", act, 1.232)
        sh = score(keys, vf, 35, "eol", ENVELOPES[2][2], 1.232)
        sp = score(keys, vf, 35, "eol", ENVELOPES[3][2], 1.232)
        sx = score(keys, vf, 35, "eol", act, 1.232, led=LED_MAX_W)
        res[lab] = (s, keys, vf)
        tmin = min(PARTS[k]["tmin"] for k in keys)
        cm = f"{fm(sm['t'])}" + (" (below rated T_min)" if tmin > -15 else "")
        pr(f"| {lab} | {vr:.2f} | {uv_nom(keys):.2f} | {s['c']:.1f} | {s['r']:.3f} | **{fm(s['t'])}** | {s['t'] - T_REQ:+.0f} | {s['tres']:.0f} | "
           f"{fm(s13['t'])} | {fm(sn['t'])} | {fm(s5['t'])} | {cm} | {fm(sh['t'])} | {fm(sp['t'])} | {fm(sx['t'])} |")
    # degraded EDLC fallback on the existing circuit
    c2 = 2*60*0.9*0.7
    pe = p_cell(LED_FLOOR_W, act, 1.232)
    t2, *_ = discharge(c2, 0.018*2/2, 2.50*0.99*0.998, 1.06*1.01, pe)
    tl, *_ = discharge(c2, 0.018*2/2, 2.50*0.99*0.998, 1.06*1.01, p_cell(LED_FLOOR_W, B.REST_AWAKE, 1.232))
    pr(f"| 2 x HV1840 EDLC @2.5 V, TPS61021A (existing circuit) | 1.06 | BUF_LOW 1.00 | {c2:.1f} | 0.018 | **{fm(t2)}** | {t2 - T_REQ:+.0f} | — | "
       f"— | — | — | — | — | — | — |")
    pr(f"\n2 x HV1840 with the round-1 legacy load (LEG): {fm(tl)} min, the 11 min the lead quoted; under ACT it is {fm(t2)} min.\n")
    s = res["HS1625 @3.6 V (ruled)"][0]
    need = s["p"]*T_REQ
    pr(f"**Result (finding 1).** 1 × HS1625 at a 3.6 V float gives **{fm(s['t'])} min** at EOL, 35 °C, ACT, 1.232 W, η 0.85: "
       f"**{s['t'] - T_REQ:+.0f} s** against 15 min. It needs {need:.0f} J at the cell for 15 min at {s['p']:.3f} W. "
       "The ruling cannot be met by HS1625 alone under the contract radio envelope; see §3b.\n")

    pr("### 3b. What closes the gap (EOL, 35 °C, ACT, 1.232 W)\n")
    pr("| Lever | Result | Cost / scope |\n|---|---|---|")
    for lab in ("HS1625 + HS1225 @3.6 V (reserved 2nd cell)", "HSH1630 @3.4 V", "HSH1630 @3.5 V", "HSH1840 @3.4 V",
                "HSH1840 @3.3 V", "HSH1840 @3.2 V", "VEL13353 @3.6 V"):
        s_ = res[lab][0]
        pr(f"| {lab} | {fm(s_['t'])} min ({s_['t'] - T_REQ:+.0f} s) | see §8 sourcing; fit in the study |")
    sp = score(["HS1625"], 3.6, 35, "eol", ENVELOPES[3][2], 1.232)
    pr(f"| HS1625 @3.6 V + FW Wi-Fi power save during store sessions | {fm(sp['t'])} min ({sp['t'] - T_REQ:+.0f} s) | firmware rule + reviewer acceptance of a new radio envelope |")
    spt = score(["HS1625"], 3.6, 35, "eol", act, 1.232, eta=ETA_SB_TYP)
    pr(f"| HS1625 @3.6 V, η 0.90 typical (not a bound) | {fm(spt['t'])} min ({spt['t'] - T_REQ:+.0f} s) | needs a measured η floor |\n")

    pr("### 3c. Brightness\n")
    pr("Only time at ≥ 300 cd/m² (78 mA) counts. A user setting above the floor drains faster: at 140 mA the ruled HS1625 gives "
       f"{fm(score(['HS1625'], 3.6, 35, 'eol', act, 1.232, led=LED_MAX_W)['t'])} min. Proposal for UX: on the store, backlight = "
       "min(user setting, floor). This conflicts with the UX 'no backlight cap' line, so it needs a UX ruling.\n")

    # ---------------- 4
    pr("## 4. Life and temperature (finding 2)\n")
    pr("**Supported by Eaton:** 1000 h at 3.8 V and T_max (HS 70 °C, HSL 60 °C, HSH 70 °C) to ΔC ≤ 30 %, ESR ≤ 200 % [S]. "
       "Everything below is an extrapolation (sensitivity, not an assurance): ×2 per 10 °C below T_max, and ×2 per k volts below 3.8 V "
       "applied at the float **maximum** (FB +1.2 %). The central k = 0.212 V comes from Eaton's own HS derating (3.8 V at 70 °C ≡ 3.5 V at "
       "85 °C, i.e. 0.3 V ≡ 15 °C) and Taiyo's identical LIC derating.\n")
    for part in ("HS1625", "HSL1625", "HSH1630", "HSH1840", "VEL13353"):
        pr(f"**{part}** (T_max {PARTS[part]['tmax']} °C), years to the EOL criterion:\n")
        pr("| Float | k | 25 °C | 35 °C | 45 °C |\n|---|---|---|---|---|")
        for vf in (3.2, 3.3, 3.4, 3.5, 3.6, 3.7):
            for kn, k in K_V.items():
                pr(f"| {vf:.1f} V | {kn} | {life_y(part, vf, 25, k):.1f} | {life_y(part, vf, 35, k):.1f} | {life_y(part, vf, 45, k):.1f} |")
        pr("")
    pr("Can temperature: 30–35 °C on the room basis (energy-buffer.md §6) → 35 °C scored; 45 °C is the warm-wall-box case. "
       "At 3.6 V the central estimate at 35 °C is "
       f"{life_y('HS1625', 3.6, 35, 0.212):.1f} y; with no voltage benefit it is {life_y('HS1625', 3.6, 35, None):.1f} y. "
       "Cycling: ~20 sessions/day × 10 y = 73k cycles vs 500k (HS) / 250k (HSL) rated [S], small next to float ageing.\n")
    pr("**Sun Peaks cold soak (unheated chalet).** HS operating −15…+70 °C, HSL −25…+60 °C, HSH/VinaTech −25…+70 °C [S]. "
       "No storage-temperature range, cold ESR curve or cold-charge limit is published for HS/HSL [U]. The model uses the HSH −25 °C "
       "row as the proxy. Design rule proposed: charge inhibited below 0 °C and above 60 °C at the can NTC [E, qualified review]; "
       "discharge (screen on the store) inhibited below the cell T_min (−15 °C HS, −25 °C HSL); below that the UI runs line-only "
       "(L_min). The 15 min is not claimed below 25 °C; §3 lists 5 °C and −15 °C as derated cases.\n")

    # ---------------- 5
    pr("## 5. Charger and recharge (finding 3)\n")
    pr(f"Topology: V_BR → **TPS61023** boost to V_PRE {V_PRE:.2f} V ({V_PRE_LO:.3f}–{V_PRE_HI:.3f} V, VREF ±2.5 % [S SLVSF14B]) → "
       f"**BQ25173** CC/CV to the float. No current-limited boost: the charge current is set by R_ISET, and a V_BR regulation loop "
       f"(op-amp on V_BR at {V_BR_DPM:.2f} V driving a FET in series with R_ISET; BQ25173 'changes in R_ISET while charging immediately "
       "translate to changes in charge current' [S SLUSDY6 7.3.1.1]) lowers the current when the throttle limits, so V_BR stays above "
       "U95's 3.22 V and the charger never hunts. FET open → R_ISET open → zero current (BQ25173 open-ISET behaviour [S]).")
    pr(f"BQ25173 headroom: V_PRE min − float max (3.6 V) = {V_PRE_LO - 3.6*FB_HI:.3f} V ≥ VSLEEPZ max + hysteresis {VSLEEP:.3f} V [S].\n")
    rsel = pick_riset()
    i_set = tuple(k/r for k, r in zip(B.KISET, (rsel*1.01, rsel, rsel*0.99)))
    pr(f"R_ISET chosen: **{rsel/1e3:.2f} kΩ** (E96, 1 %) → I_CHG {i_set[0]*1e3:.0f} / {i_set[1]*1e3:.0f} / {i_set[2]*1e3:.0f} mA. "
       f"Branch draw at I_CHG max, V_BR {V_BR_FREE:.2f} V: {i_branch(i_set[2], V_BR_FREE):.4f} A (= V_PRE max × I / (η {ETA_PRE} × V_BR) + Iq).\n")
    pr("| Dark state | Set point | Hold-up recharge | Branch available A | Max-setting draw A | Loop acts? | Guaranteed I_CHG A |")
    pr("|---|---|---|---|---|---|---|")
    for dk, dl, rest in DARK:
        for pn, ps in P_SET.items():
            for hold in (False, True):
                ia = i_avail(ps, rest, hold)
                ib = i_branch(i_set[2], V_BR_FREE)
                ig = min(i_set[0], max(0.0, (ia - IQ_IN)*ETA_PRE*V_BR_DPM/V_PRE_HI))
                pr(f"| {dk}: {dl} | {pn} | {'yes' if hold else 'no'} | {ia:.4f} | {ib:.4f} | {'yes' if ib > ia else 'no'} | {ig:.4f} |")
    pr(f"\nIn line-power terms the max-setting charger takes {i_branch(i_set[2], V_BR_FREE)*B.VBUCK_MAX:.3f} W at VBUCK max; the old "
       f"BQ25173 at 165 mA took {0.165*B.VBUCK_MAX:.3f} W. The charger is inside the throttle, so it cannot raise the line VA in any case.\n")

    pr("### 5b. Recharge trajectories (time-stepped CC/CV, ESR + 0.1 Ω path)\n")
    pr("'Full' = BQ25173 STAT, OUT ≥ 98 % of VREG [S SLUSDY6]; reported for VREG min. Start = the state at the end of a 15 min session "
       "from full (or at V_RES if the store runs out first), ACT, 1.232 W, 35 °C. Restore = screen minutes (ACT, to V_RES) available "
       "after 10 min dark. Requirement (lead, UX to confirm): restore ≥ 5 min in ≤ 10 min; full ≤ 60 min. Cut-to-full (from the UV trip) "
       "is the stress case. Charge at 25 °C (charging is blocked below 0 °C).\n")
    pr("| Store | Session envelope | Life | Dark basis | I_CHG A | Start OCV V | Restore after 10 min: min | Session-end → full: min | Cut → full: min |")
    pr("|---|---|---|---|---|---|---|---|---|")
    rows = [(lab, "ACT", act) for lab in ("HS1625 @3.6 V (ruled)", "HS1625 + HS1225 @3.6 V (reserved 2nd cell)", "HSH1630 @3.4 V",
                                          "HSH1840 @3.3 V")]
    rows.insert(1, ("HS1625 @3.6 V (ruled)", "PS (FW rule)", ENVELOPES[3][2]))
    for lab, en, erest in rows:
        keys, vf = res[lab][1], res[lab][2]
        vreg = vf*FB_LO
        c0, cmax, r0 = combo(keys)
        pe_ = p_cell(LED_FLOOR_W, erest, 1.232)
        for life in ("eol", "new-max"):
            c = c0*EOL_C if life == "eol" else cmax
            r = r0*EOL_ESR if life == "eol" else r0
            sd = discharge(c, r, vreg, v_res(keys)*(1 + ADC_TOL), pe_, tmax=T_REQ)
            v_after = sd[1]
            for dk, dl, rest in DARK:
                ia = i_avail(1.232, rest)
                ig = min(i_set[0], max(0.0, (ia - IQ_IN)*ETA_PRE*V_BR_DPM/V_PRE_HI))
                _, v10 = charge(c, r, v_after, vreg, i_set[0], ia, t_end=600)
                tr, *_ = discharge(c, r, v10, v_res(keys)*(1 + ADC_TOL), pe_)
                tf, _ = charge(c, r, v_after, vreg, i_set[0], ia, v_target=0.98*vreg)
                tc, _ = charge(c, r, uv_nom(keys)*(1 + UV_TOL), vreg, i_set[0], ia, v_target=0.98*vreg)
                pr(f"| {lab} | {en} | {life} | {dk} | {ig:.3f} | {v_after:.3f} | {fm(tr)} | {fm(tf)} | {fm(tc)} |")
    pr("")

    # ---------------- 6
    pr("## 6. Protection numbers (finding 4)\n")
    for nm, vs in (("HS1625", 4.0), ("HSH1840", 4.35)):
        _, cmax, _ = combo([nm])
        p_ = PARTS[nm]
        pr(f"- Credible fault energy, {nm}: C max {cmax:.0f} F (+20 %) at the {vs:.2f} V surge rating = **{0.5*cmax*vs**2:.0f} J**; at the "
           f"OV trip max {OV_NOM*(1 + OV_TOL):.2f} V: {0.5*cmax*(OV_NOM*(1 + OV_TOL))**2:.0f} J; rated stored energy {p_['wh']} Wh "
           f"({p_['wh']*3600:.0f} J). Short-circuit current {p_['isc']} A, continuous {p_['icont']} A [S {p_['src']}].")
    pr("- HS: 'repeated short circuit permanently damages leads' [S TD 11043]. Shipping: UN3508 asymmetric capacitors ≤ 0.3 Wh are "
       "exempt (HS1625 0.293 Wh, Eaton states no restrictions); HSH1630 (0.51 Wh) and HSH1840 (0.97 Wh) are above 0.3 Wh, so UN3508 "
       "packaging and marking apply to the cell and possibly to the finished product [U, shipping review].")
    ip = LED_MAX_W/ETA_SB/(2.40*(1 - UV_TOL))
    pr(f"- Highest normal discharge current: LED 140 mA with no line share, η 0.85, at the UV trip min: **{ip:.3f} A** (cell continuous "
       "rating 1.1 A [S]). Fuse at the cell + terminal: 1.5 A fast-acting, interrupting rating ≥ 50 A DC (> 38 A cell short-circuit "
       "current) [E, part to select]. A V_BR or board short drives the TPS63802 to its 4–5.75 A boost peak limit [S SLVSEU9D 6.5]; "
       "the fuse opens that case. A short on the cell side of the fuse is limited only by the cell (38 A): layout and spacing item.")
    pr(f"- OV: TLV7031 + REF3125 at {OV_NOM:.2f} V ±{OV_TOL:.1%} ({OV_NOM*(1 - OV_TOL):.3f}–{OV_NOM*(1 + OV_TOL):.3f} V) forces BQ25173 "
       f"/CE high. Float max at 3.6 V = {3.6*FB_HI:.3f} V → {OV_NOM*(1 - OV_TOL) - 3.6*FB_HI:+.3f} V margin; at 3.7 V float it collides "
       f"({OV_NOM*(1 - OV_TOL) - 3.7*FB_HI:+.3f} V), so 3.7 V is excluded.")
    for lab, keys, vf in (("HS1625", ["HS1625"], 3.6), ("HSL1625", ["HSL1625"], 3.6), ("HSH1630", ["HSH1630"], 3.4),
                          ("HSH1840", ["HSH1840"], 3.3)):
        c0, _, _ = combo(keys)
        lk = PARTS[keys[0]]["leak"]
        tot = lk + LEAK_BOARD
        for life, c in (("new", c0), ("EOL", c0*EOL_C)):
            d1 = c*(vf*FB_LO - 2.2)/tot/86400
            d2 = c*(uv_nom(keys) - 2.2)/tot/86400
            pr(f"- Self-discharge {lab} @{vf} V {life} ({c:.0f} F), cell {lk*1e6:.0f} µA (72 h spec, a bound) + board {LEAK_BOARD*1e6:.1f} µA behind "
               f"the disconnect: float → 2.2 V **{d1:.0f} days**; UV trip → 2.2 V **{d2:.0f} days**.")
    pr("")
    pr("## 7. VA deltas against contract rev 9 (finding 4)\n")
    for i, (nm, io) in enumerate(zip(("min", "nom", "max"), I_OS)):
        pr(f"- Added V_BR capacitance {C_VBR_ADD*1e6:.0f} µF [E]: extra inrush charge {C_VBR_ADD*B.VBUCK_MAX*1e3:.3f} mC from 0 V; at I_OS {nm} "
           f"{io*1e3:.0f} mA it adds {C_VBR_ADD*B.VBUCK_MAX/io*1e3:.2f} ms to the U90 enable.")
    pr("- First second: SHED is asserted at reset, so U90 is off and the whole store chain (behind U90) is unpowered from the line → no change.")
    pr("- H-VA-FAULT / P-CAP3: the fault branch is billed at I_OS max (≤ 392 mA) and the store is not credited (va_rev9 §S). The new "
       "charger chain draws ≤ "
       f"{i_branch(i_set[2], V_BR_FREE):.3f} A at its max setting, inside the existing branch fault; any single fault in TPS61023/BQ25173/"
       "the loop FET is the existing branch-at-I_OS case → **no change**, provided nothing of the store circuit sits upstream of U90 "
       "and no path back-feeds VBUCK (§6 of the study).")
    pr("")

    # ---------------- 8
    snap = prices()
    pr("## 8. Exact-MPN availability, executable quantities (finding 5)\n")
    if not snap:
        pr("store_prices.json missing; run store_prices.py.\n")
        return
    pr(f"From store_prices.json (fetched {snap['fetched_utc']} UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of "
       "exact-MPN stock at distributors both aggregators mark authorised, counting a distributor once (largest figure; Onlinecomponents.com counted as Master Electronics). Verical is Arrow's marketplace and may overlap Arrow. "
       "'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.\n")
    pr("| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |")
    pr("|---|---|---|---|---|---|---|")
    def dist(n):   # one company, two storefronts: Onlinecomponents.com is Master Electronics' web store
        n = n.split()[0]
        return "Master" if n.startswith("Onlinecomponents") else n
    for mpn, d in snap["parts"].items():
        best = {}
        for r in d.get("findchips", []):
            if not r["authorised"]:
                continue
            br = dict((q, p) for q, p in r["breaks"])
            moq = int(r["moq"]) if str(r["moq"]).isdigit() else 1
            best.setdefault(dist(r["distributor"]), []).append((r["stock"], moq, br, r.get("lead", "")))
        for r in d.get("octopart", []):
            p = r["qty1_10_100_1k_10k"]
            br = {q: v for q, v in zip((1, 10, 100, 1000, 10000), p)}
            best.setdefault(dist(r["distributor"]), []).append((r["stock"] or 0, r["moq"] or 1, br, ""))
        stock = {k: max(x[0] for x in v) for k, v in best.items()}
        tot = sum(stock.values())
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
        pr(f"| {mpn} | {tot} | {withs or '—'} | {fac_s} | {ex(1)} | {ex(10)} | {ex(100)} |")
    pr("")


if __name__ == "__main__":
    main()
