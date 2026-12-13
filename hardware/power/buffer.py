"""Issue #6: line-draw cap and UI energy buffer. Stdlib only. Calculations, not measurements.

Architecture (docs/energy-buffer.md section 3), "branch throttle":
  VBUCK (LMR38020, 3.45 V) -> R_TOT 20 mOhm (inside the buck FB loop) -> VBUCK node
    VBUCK node -> U2 TPS61094 -> V_SYS            (unchanged from Gate 2a; margins unchanged)
    VBUCK node -> U40 TPS2553 (shed/AC gate, reverse block, single-fault backstop)
               -> Q40 P-FET throttle (U41 INA186A3 on R_TOT + U42 OPA388 vs REF3125 divider)
               -> V_BR node
    V_BR -> TPS61169 backlight driver (moved from VBUCK)
    V_BR -> U43 BQ25173 linear charger -> store (EDLC, 2.50 V float)
    store -> U44 TPS61021A boost -> V_BR, regulating V_SUP = 3.00 V (below V_BR when unthrottled)
  The throttle limits TOTAL VBUCK current to I_CAP by starving only the branch. When the branch
  current would exceed what is left, V_BR falls to V_SUP and the boost supplies the rest from the
  store. The line never sees more than VBUCK_max x I_CAP_max while the rest-of-board load is
  below I_CAP (shown in section 4), so the cap is hardware, not firmware.
Every load term is tagged [B] bounded by a datasheet maximum or set point, or [E] estimate.
"""
import math, itertools, sys
from envelope import run, T, LED_mA, TX_mA, ret, lowline as _lowline
def lowline(Pw, C, vrms=17.5, rsrc=5.0): return _lowline(Pw, C, vrms=vrms, freqs=FREQS, rsrc=rsrc)

N = int(sys.argv[1]) if len(sys.argv) > 1 else 500   # integration steps per cycle

# ---------------- 1. VA versus rail power ----------------
SUPPLIES = [(17.5, 5.0), (20.0, 0.5), (24.0, 0.5), (26.4, 0.5), (30.0, 0.5), (33.0, 0.5)]
C_BULK = 330e-6
ETA = 0.80
# v0.2 (lead ruling #3 7636665849): the supported line frequency is 60 Hz only; 50 Hz is unsupported
# (not a pass). Gate 2a scripts that took the worst of 50/60 Hz stay as they are (conservative).
FREQS = (60,)

def va_worst(Pw, vrms, rsrc):
    return max(run(vrms, f, c, rs, rsrc, Pw, ETA, n=N)['va']
               for f, c, rs in itertools.product(FREQS, (C_BULK*0.8, C_BULK*1.2), (8.2*0.95, 8.2*1.05)))

def p_for_va(target, vrms, rsrc):
    lo, hi = 0.05, 3.5
    for _ in range(16):
        m = (lo+hi)/2
        if va_worst(m, vrms, rsrc) <= target: lo = m
        else: hi = m
    return lo

# ---------------- 2. Throttle (precision total-current limit) ----------------
VBUCK_MIN, VBUCK_MAX = 3.391, 3.509      # parts-selection 14.3 (SNVSC40E, 0.1 % FB pair, load regulation)
R_TOT = 0.020                             # 0.5 % sense resistor [design]
ERR = {  # worst-case linear sum of the I_CAP set-point error, fraction
 "R_TOT 0.5 %": 0.005,
 "INA186A3 gain error 1 % max [SBOS318B 7.5]": 0.010,
 "INA186 VOS 50 uV max / (I_CAP x R_TOT) [SBOS318B 7.5]": None,   # filled per cap
 "REF3125 0.2 % [parts-selection 8]": 0.002,
 "set-point divider 2 x 0.1 %": 0.002,
 "OPA388 VOS 5 uV max, negligible [SBOS777D]": 0.0,
}
def throttle(p_allowed):
    i_max = p_allowed / VBUCK_MAX
    vos = 50e-6 / (i_max * R_TOT)
    e = sum(v for v in ERR.values() if v) + vos
    i_nom = i_max / (1 + e)
    return i_nom*(1 - e), i_nom, i_max, e

def ios(r_k):  # TPS2553 SLVS841G eq. 1-3, mA
    return (25230/r_k**1.016, 23950/r_k**0.977, 22980/r_k**0.94)
E96 = [1.00,1.02,1.05,1.07,1.10,1.13,1.15,1.18,1.21,1.24,1.27,1.30,1.33,1.37,1.40,1.43,1.47,1.50,1.54,1.58,
       1.62,1.65,1.69,1.74,1.78,1.82,1.87,1.91,1.96,2.00,2.05,2.10,2.15,2.21,2.26,2.32,2.37,2.43,2.49,2.55,
       2.61,2.67,2.74,2.80,2.87,2.94,3.01,3.09,3.16,3.24,3.32,3.40,3.48,3.57,3.65,3.74,3.83,3.92,4.02,4.12,
       4.22,4.32,4.42,4.53,4.64,4.75,4.87,4.99,5.11,5.23,5.36,5.49,5.62,5.76,5.90,6.04,6.19,6.34,6.49,6.65,
       6.81,6.98,7.15,7.32,7.50,7.68,7.87,8.06,8.25,8.45,8.66,8.87,9.09,9.31,9.53,9.76]
def pick_backstop(i_need):
    """Largest E96 RILIM (lowest limit) whose minimum limit (R +1 %) still passes i_need, so the
    backstop never acts in normal operation."""
    best = None
    for dec in (10, 100):
        for m in E96:
            r = m*dec
            if 15 <= r <= 232 and ios(r*1.01)[0]/1000 >= i_need and (best is None or r > best): best = r
    return best
R_ON_2553 = 0.100

V_SUP_NOM = 3.00                           # TPS61021A FB set point on V_BR
V_SUP_MIN = 3.00*0.775/0.795*0.998         # VREF 775 mV min PWM [SLVSDM0], 0.1 % divider
V_SUP_MAX = 3.00*0.815/0.795*1.002 * 1.008 # VREF 815 mV max + PFM offset (801/795) [SLVSDM0]
ETA_BOOST = 0.85                           # TPS61021A, 1.0-2.5 V in, 3.0 V out, 0.1-0.3 A [E: curves not read]
V_CUT = 1.00                               # BUF_LOW: boost off below 1.00 V; restart needs >= 0.9 V [SLVSDM0]

# ---------------- 3. Loads (W) ----------------
L = {
 "CPU":    (T["CPU"][0],  "E", T["CPU"][2]),
 "SENS":   (T["SENS"][0], "E", "Gate 1"),
 "TPSI":   (T["TPSI"][0], "E", "Gate 1"),
 "LOGIC":  (T["LOGIC"][0],"E", "Gate 1"),
 # v0.9 CR-3: the PIR is removed. This 6 uA term is kept (history) so the v0.2 outputs and the importers
 # (foldin, rework, round3, round4) stay reproducible; the radar island (VBUCK, DARK 17.18 mW, AWAKE 2.96 mW)
 # is budgeted in cr3_radar.py section 4 against the operative REST and headroom figures.
 "PIR":    (6e-6*3.3,     "B", "EKMB1303111K 6 uA standby, always on (Panasonic model page, 2026-12-11)"),
 "DARKPN": (0.005,        "E", "panel sleep-in + CTP monitor mode; datasheet figures not retrieved"),
 "BUFIQ":  (3.3*(150e-6+30e-6+2*10e-6+400e-6), "E", "INA186 + OPA388 + 2 x TLV7011 + BQ25173/TPS61021A quiescent, order of magnitude"),
 "TXAVG":  (0.02*TX_mA(0.377), "E", "2 % TX duty at 21 dBm; occupancy reports batched with HA updates"),
 "PANEL":  (T["PANEL"][0],"B", T["PANEL"][2]),
 "RGB":    (T["RGB"][0],  "E", T["RGB"][2]),
 "HOLDCHG":(T["CHG"][0],  "B", "U2 hold-up recharge, only after an outage or at boot"),
}
DARK = sum(L[k][0] for k in ("CPU","SENS","TPSI","LOGIC","PIR","DARKPN","BUFIQ","TXAVG"))
UI = L["PANEL"][0] + L["RGB"][0] - L["DARKPN"][0]
REST_DARK = DARK
REST_AWAKE = DARK + UI
REST_MAX = REST_AWAKE + L["HOLDCHG"][0]           # steady, outside the branch
LED_FLOOR, LED_LMIN, LED_MAX = 78, 21, 140         # mA, ux-wake-buffer 3.2 / 5.2
def led_w(mA): return LED_mA(mA) * 0.85/0.83   # driver input at V_BR 3.0 V: eta 0.83 vs 0.85 at 3.45 V [E]

# v0.2 Q-B2: TX reserve in the throttle set point (see main section 2)
TX_RES_D = 0.05
P_TXBURST = REST_AWAKE - L["TXAVG"][0] + TX_mA(0.377)
def derate(p): return (p - TX_RES_D*P_TXBURST)/(1 - TX_RES_D)

# v0.2 Q-B4: computed V_LL band (replaces the +-5.8 % allocation) and the foldback ramp
VLL_NOM = 18.0
VLL_ERR = 0.002 + 0.002 + 0.008/2.5     # REF3125 0.2 %, divider ratio 2 x 0.1 %, TLV7011 VIO 8 mV max at the 2.5 V node
VLL_HYS = 0.015/2.5/2                    # TLV7011 VHYS 15 mV max, half below the reference on the falling edge
VLL_LO, VLL_HI = VLL_NOM*(1 - VLL_ERR - VLL_HYS), VLL_NOM*(1 + VLL_ERR)
FB0_K, FB1_K, FB_REL = 1.02, 1.08, 0.003  # foldback zero / full points as multiples of V_LL; relative error [E]
V_BR_LMIN = 3.30                           # V_BR with the throttle out of limit at L_min (VBUCK_min - TPS2553 and FET drops)
def lmin_line_w(): return led_w(LED_LMIN) * VBUCK_MAX / V_BR_LMIN
# v0.2 (f): firmware low-line charge inhibit on the V_bus valley (ADS7953 CH1)
V_CI_ON, V_CI_OFF = 20.0, 21.0

# ---------------- 4. Charger ----------------
KISET = (270, 300, 330)          # A*Ohm [SLUSDY6 7.5]
R_ISET = 2.00e3                  # Ohm, 1 % -> 150 mA nominal
I_CHG = tuple(k/R_ISET for k in KISET)
V_TOP = 2.50*0.8*0.99/0.8*0.998, 2.50, 2.50*1.01*1.002   # FB 0.8 V +-1 % [SLUSDY6], 0.1 % divider
RON_CHG = 1.45                   # Ohm max, -40..125 C [SLUSDY6]

# ---------------- 5. Stores ----------------
# C tolerance -10/+30 % (all EDLCs listed); end of life taken as C -30 % from the -10 % minimum
# (common EDLC end-of-life criterion, applied as 0.9 x 0.7 [E]).
STORES = [
 # key, label, n, C per cell, depth needed (mm over P40 29.4), fits, price each (USD), source/stock (findchips 2026-12-11), class
 ("S1", "1 x Kyocera AVX SCCT30B156SRB 15 F 2.7 V, Dia 12.5 x 30", 1, 15, 0.0, "yes, beside BT1", 2.51,
  "Avnet $2.51 @10; Newark 84AJ1388", "EDLC"),
 ("S2", "2 x Kyocera AVX SCCT30B156SRB (30 F)", 2, 15, 0.0, "only if BT1 leaves the zone", 2.51,
  "as S1", "EDLC"),
 ("S3", "1 x Kyocera AVX SCCU25B256SRB 25 F 2.7 V, Dia 16 x 25", 1, 25, 3.5, "needs +3.5 mm depth", None,
  "Richardson RFPD 400, Vyrian 9075 (broker), TME 2", "EDLC"),
 ("S4", "1 x Kyocera AVX SCCV40B506SRB 50 F 2.7 V, Dia 18 x 40", 1, 50, 5.5, "needs +5.5 mm depth", None,
  "Avnet 150 (partner stock), Newark 0", "EDLC"),
 ("S5", "1 x Eaton HV1840-2R7606-R 60 F 2.7 V, Dia 18 x 42, 18 mOhm", 1, 60, 5.5, "yes: board slot x 29..47, y -30..+16 + 2.0 mm plate pocket (mech #6 7636734101); +5.5 mm depth is the fallback", 6.35,
  "Newark (authorised) 215 at CAD 9.13 @1; Richardson RFPD 120 at USD 6.35 @1; TME 34 at USD 6.62", "EDLC"),
]
HYBRIDS = [
 ("H1", "2 x Eaton HS1016-3R8306-R hybrid 30 F 3.8 V, Dia 10 x 16", 2, 30, 0.0, "yes (2 x Dia 10 side by side)",
  "lead time 27-28 wk, MOQ 1200 at some listings", 3.0, 2.2),
 ("H2", "1 x Taiyo Yuden LIC1235RS3R8406 40 F 3.8 V, Dia 12.5 x 35", 1, 40, 0.0, "no, with BT1 (35 + 30 > 60 mm)",
  "no authorised USD offer found", 3.0, 2.2),
]

def e_store(n, c, vtop, vcut, cfac):
    return n*0.5*c*cfac*(vtop**2 - vcut**2)

def main():
    print("# Issue #6 line cap and UI buffer, calculation output (buffer.py)\n")
    print(f"Model: envelope.run, steps/cycle {N}, C_bulk 330 uF +-20 %, R_S 8.2 ohm +-5 %, 60 Hz only (v0.2; 50 Hz unsupported), eta {ETA}. "
          "17.5 VAC with a 5 ohm source; 20-33 VAC with 0.5 ohm. VA = Vrms x Irms, steady state. "
          "Calculations, not measurements. Tags: [B] bounded by a datasheet limit or set point, [E] estimate.\n")

    print("## 1. Worst steady VA versus rail power (buck output W)\n")
    print("| Rail W | " + " | ".join(f"{v} VAC" for v, _ in SUPPLIES) + " | Worst |")
    print("|---" * (len(SUPPLIES)+2) + "|")
    for Pw in (0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        r = {v: va_worst(Pw, v, s) for v, s in SUPPLIES}
        print(f"| {Pw:.2f} | " + " | ".join(f"{r[v]:.2f}" for v, _ in SUPPLIES) + f" | {max(r.values()):.2f} |", flush=True)

    print("\n## 2. Rail power allowed by each cap\n")
    print("| Cap | " + " | ".join(f"{v} VAC" for v, _ in SUPPLIES) + " | Allowed rail W (min) |")
    print("|---" * (len(SUPPLIES)+2) + "|")
    caps = {}; caps_raw = {}
    for tgt in (3.0, 2.5, 2.0):
        ps = {v: p_for_va(tgt, v, s) for v, s in SUPPLIES}
        caps_raw[tgt] = min(ps.values())
        caps[tgt] = derate(caps_raw[tgt])
        print(f"| {tgt:.1f} VA | " + " | ".join(f"{ps[v]:.3f}" for v, _ in SUPPLIES) + f" | **{caps_raw[tgt]:.3f}** |", flush=True)
    print(f"\n**TX reserve (v0.2, Q-B2).** The throttle cannot starve the rest of the board, so sustained Wi-Fi TX above the line share "
          f"adds to the line draw. The set point keeps a reserve for a sustained TX airtime of D = {TX_RES_D*100:.0f} % (any window >= 200 ms) "
          f"at 21 dBm: P_set = (P_allowed - D x P_burst) / (1 - D), P_burst = REST awake with continuous TX = {P_TXBURST:.3f} W "
          f"[E: average-power approximation of the bursty line current].\n")
    print("| Cap | Allowed rail W | Set-point rail W after the TX reserve |\n|---|---|---|")
    for tgt in (3.0, 2.5, 2.0):
        print(f"| {tgt:.1f} VA | {caps_raw[tgt]:.3f} | **{caps[tgt]:.3f}** |")

    print("\n## 3. Throttle set point (total VBUCK current)\n")
    print("Error budget, worst-case linear sum:\n")
    for k, v in ERR.items():
        print(f"- {k}: " + ("per cap, below" if v is None else f"{v*100:.2f} %"))
    print("\n| Cap | I_CAP max A (= P / VBUCK_max) | nominal A | min A | total error | Guaranteed line W (I_min x VBUCK_min) | R_TOT sense mV at nominal | INA186A3 out V |")
    print("|---|---|---|---|---|---|---|---|")
    lim = {}
    for tgt in (3.0, 2.5, 2.0):
        imin, inom, imax, e = throttle(caps[tgt])
        lim[tgt] = (imin, inom, imax)
        print(f"| {tgt:.1f} VA | {imax:.4f} | {inom:.4f} | {imin:.4f} | ±{e*100:.2f} % | {imin*VBUCK_MIN:.3f} | {inom*R_TOT*1e3:.2f} | {inom*R_TOT*100:.3f} |")
    i_need = lim[3.0][2] - 0.5*REST_DARK/VBUCK_MAX
    rb = pick_backstop(i_need)
    b = (ios(rb*1.01)[0], ios(rb)[1], ios(rb*0.99)[2])
    print(f"\nTPS2553 backstop at the 3.0 VA cap: largest branch need in normal operation = I_CAP_max - 0.5 x dark rest current "
          f"= {i_need:.3f} A [E: rest floor taken as 50 % of the estimate]. RILIM **{rb} k** (E96, 1 %): I_OS {b[0]:.0f} / {b[1]:.0f} / {b[2]:.0f} mA "
          f"(min/nom/max, SLVS841G eq. 1-3). Single fault (throttle FET shorted or loop open): branch <= {b[2]/1000:.3f} A.\n")

    print("## 4. Loads (W)\n")
    print("| Term | W | Tag | Source |\n|---|---|---|---|")
    for k, (w, tg, s) in L.items(): print(f"| {k} | {w:.4f} | {tg} | {s} |")
    for nm, mA in (("floor", LED_FLOOR), ("L_min", LED_LMIN), ("max", LED_MAX)):
        print(f"| LED at {nm} {mA} mA (driver input at V_BR) | {led_w(mA):.3f} | E | {mA} mA x 6.8 V / 0.83 |")
    print(f"\n- Rest of board, dark: **{REST_DARK:.3f} W**; awake (panel + RGB): **{REST_AWAKE:.3f} W**; "
          f"awake + hold-up recharge: **{REST_MAX:.3f} W**.")
    for tgt in (3.0, 2.5, 2.0):
        imin = lim[tgt][0]
        print(f"- {tgt:.1f} VA: REST_MAX {REST_MAX:.3f} W vs guaranteed line {imin*VBUCK_MIN:.3f} W -> "
              f"{'cap holds with the branch fully throttled' if REST_MAX < imin*VBUCK_MIN else 'REST alone exceeds the cap'} "
              f"(margin {imin*VBUCK_MIN-REST_MAX:+.3f} W).")
    sf = REST_MAX + b[2]/1000*VBUCK_MAX
    print(f"- Single fault rail {sf:.3f} W -> worst steady VA {max(va_worst(sf, v, s) for v, s in SUPPLIES):.2f} VA.\n")

    print("## 5. Branch power and design points (cap = each option)\n")
    print("Line power into the branch while throttled = (I_CAP_min - I_rest) x V_SUP_min, with I_rest = REST / VBUCK_min. "
          "Net store drain at V_BR = LED - branch line power. Energy needed at V_BR = drain x t (compared in section 6 with store energy x ETA_BOOST, so the boost loss is counted once). "
          "A needs 180 s + the 120 s Low band + the 10 s UI floor = 310 s at the floor (ux-wake-buffer 4.2, 5.1).\n")
    print("| Cap | Branch line W awake | Floor net drain W | A: J needed at V_BR (310 s) | Q-W4: line W at L_min minus LED | E: J at V_BR (600 s) | Dark charge headroom A | I_CHG max A | C: headroom >= I_CHG? |")
    print("|---|---|---|---|---|---|---|---|---|")
    need = {}
    for tgt in (3.0, 2.5, 2.0):
        imin = lim[tgt][0]
        br = (imin - REST_AWAKE/VBUCK_MIN) * V_SUP_MIN
        nd = max(0.0, led_w(LED_FLOOR) - br)
        need[tgt] = (310*nd, nd, br)   # energy delivered at V_BR; section 6 stores are also quoted at V_BR (x ETA_BOOST)
        qw4 = br - led_w(LED_LMIN)
        head = imin - REST_DARK/VBUCK_MIN
        print(f"| {tgt:.1f} VA | {br:.3f} | {nd:.3f} | **{need[tgt][0]:.0f}** | {qw4:+.3f} | {600*nd:.0f} | {head:.3f} | {I_CHG[2]:.3f} | {'yes' if head >= I_CHG[2] else 'no: charger cycles on the V_BR comparator'} |")

    print("\n## 6. Store options at the 3.0 VA cap\n")
    print(f"EDLC float {V_TOP[1]:.2f} V (BQ25173 FB, {V_TOP[0]:.3f}-{V_TOP[2]:.3f} V), boost cut-off {V_CUT:.2f} V, "
          f"usable at V_BR after ETA_BOOST {ETA_BOOST}. New = C x 0.9; end of life = C x 0.9 x 0.7 [E]. "
          f"Need for A at 3.0 VA: {need[3.0][0]:.0f} J.\n")
    print("| Key | Store | Fit (P40 depth 29.4 mm, zone 22 x 67 x 13.5) | J new (min C) | J end of life | Meets A at EOL? | Unit price | Stock (findchips, 2026-12-11) |")
    print("|---|---|---|---|---|---|---|---|")
    for key, lab, n, c, dz, fit, pr, src, cl in STORES:
        e0 = e_store(n, c, V_TOP[0], V_CUT, 0.9)*ETA_BOOST
        e1 = e_store(n, c, V_TOP[0], V_CUT, 0.63)*ETA_BOOST
        ok = "yes" if e1 >= need[3.0][0] else ("new only" if e0 >= need[3.0][0] else "no")
        print(f"| {key} | {lab} | {fit} | {e0:.0f} | {e1:.0f} | {ok} (margin {e1-need[3.0][0]:+.0f} J) | {'%.2f' % pr if pr else 'n/a'} | {src} |")
    print("\nLithium-class options H1/H2: **rejected** by the lead (#6 ruling 7636666456, no lithium). Not evaluated further.")

    print("\n## 7. Recovery (C) and busy hour (B) for S5 and S4 at end of life, 3.0 VA\n")
    imin = lim[3.0][0]
    head = imin - REST_DARK/VBUCK_MIN
    ich = min(I_CHG[0], head)
    for key in ("S4", "S5", "S2"):
        st = [s for s in STORES if s[0] == key][0]
        n, c = st[2], st[3]
        cmax = n*c*1.3          # new, largest C: slowest recharge
        nd = need[3.0][1]
        # UI floor level: 10 s at the floor above V_CUT, EOL C
        ceol = n*c*0.63
        def v_of(e): return math.sqrt(V_CUT**2 + 2*e*1/ETA_BOOST/ceol) if e > 0 else V_CUT
        e_floor = 10*nd
        v_floor_new = math.sqrt(V_CUT**2 + 2*e_floor/ETA_BOOST/cmax)
        t_c = cmax*(V_TOP[2]-v_floor_new)/ich
        # busy hour, EOL C, charge-domain simulation; both orders
        res = []
        for order in ("L last", "L first"):
            sess = [17.3]*12 + [45]*4
            sess = sess + [180] if order == "L last" else [180] + sess
            gap = (3600 - sum(sess))/len(sess)
            v = V_TOP[0]; lo_s = 1e9
            for s in sess:
                e = 0.5*ceol*(v**2 - V_CUT**2) - nd*s/ETA_BOOST
                v = math.sqrt(max(0, e)*2/ceol + V_CUT**2)
                lo_s = min(lo_s, (0.5*ceol*(v**2-V_CUT**2))*ETA_BOOST/nd - 10)
                v = min(V_TOP[0], v + ich*gap/ceol)
            res.append((order, lo_s))
        print(f"- **{key}**: C recharge UI floor -> Full at C_max {cmax:.0f} F, I_CHG min {ich*1000:.0f} mA: **{t_c/60:.1f} min** (limit 30). "
              + "; ".join(f"B {o}: lowest level {s:.0f} s at the floor above the UI floor (Low = 120 s) -> {'pass' if s > 120 else 'FAIL'}" for o, s in res))

    print("\n## 8. Margins on the branch nodes\n")
    vbr_unthr = VBUCK_MIN - (I_CHG[2] + 0.06)*(R_ON_2553*1.5 + 0.10)
    print(f"- V_SUP band {V_SUP_MIN:.3f}-{V_SUP_MAX:.3f} V (TPS61021A VREF 775-815 mV, PFM +0.8 %).")
    print(f"- V_BR unthrottled, min (VBUCK_min, charger at max + L_min LED, TPS2553 1.5 x 100 mOhm + FET 100 mOhm): {vbr_unthr:.3f} V.")
    print(f"- Charge-enable comparator: on {3.22:.2f} V, off {3.17:.2f} V. Gap above V_SUP_max {3.17-V_SUP_MAX:+.3f} V; gap below V_BR unthrottled {vbr_unthr-3.22:+.3f} V.")
    print(f"- BQ25173 headroom at top of charge: V_BR {vbr_unthr:.3f} - RON {RON_CHG} x {I_CHG[2]:.3f} = {vbr_unthr-RON_CHG*I_CHG[2]:.3f} V vs V_TOP max {V_TOP[2]:.3f} V + VSLEEPZ 0.175 -> "
          f"{'ok' if vbr_unthr-RON_CHG*I_CHG[2] > V_TOP[2] else 'charger ends in dropout'}; CC/CV finish in dropout only lengthens the last few % of charge.")
    print(f"- Throttle FET dissipation, worst: ({VBUCK_MAX:.3f} - {V_SUP_MIN:.3f}) x {lim[3.0][2]:.3f} = {(VBUCK_MAX-V_SUP_MIN)*lim[3.0][2]:.3f} W.")
    print(f"- Charger dissipation, worst (store at cut-off): ({vbr_unthr+0.1:.2f} - {V_CUT:.2f}) x {I_CHG[2]:.3f} = {(vbr_unthr+0.1-V_CUT)*I_CHG[2]:.3f} W; average over a recharge ~ {(vbr_unthr+0.1-1.75)*I_CHG[1]:.3f} W.")
    print("- V_SYS: unchanged from Gate 2a (U2 still fed straight from VBUCK; R_TOT sits inside the buck FB loop).\n")

    print("## 9. Low line at 17.5 VAC, 60 Hz (Q-E24 condition 1, Q-B4)\n")
    print(f"Bus valley = envelope.lowline (17.5 VAC, 60 Hz, C -20 %, R_S +5 %, source 5.0 ohm; 5.7 ohm sensitivity = "
          f"PTC1 R1max 1.7 ohm instead of 1.0 ohm with the wiring allowance unchanged). "
          f"V_LL falling band (v0.2, computed): **{VLL_LO:.2f}-{VLL_HI:.2f} V** = 18.00 V x (1 +- {VLL_ERR*100:.2f} %), "
          f"falling edge a further -{VLL_HYS*100:.2f} % (REF3125 0.2 %, 0.1 % divider pair, TLV7011 VIO 8 mV max and "
          f"VHYS 15 mV max at the 2.5 V node; SBOS990B). This replaces the +-5.8 % allocation (16.95-19.05 V).\n")
    print("| Rail state | Rail W | Valley 5.0 ohm | Valley 5.7 ohm | vs V_LL top |\n|---|---|---|---|---|")
    cases = [("Rail at the 3.0 VA cap set point (no foldback)", caps[3.0]),
             ("REST dark", REST_DARK), ("REST awake (branch folded back to 0)", REST_AWAKE),
             ("REST awake + hold-up recharge", REST_MAX),
             ("REST awake, TX 21 dBm continuous", P_TXBURST)]
    for nm, pw in cases:
        v5 = lowline(pw, C_BULK)[0]; v57 = lowline(pw, C_BULK, rsrc=5.7)[0]
        print(f"| {nm} | {pw:.3f} | {v5:.2f} | {v57:.2f} | {min(v5, v57)-VLL_HI:+.2f} |", flush=True)

    print("\n### 9b. Q-B4: L_min carried by the line, buffer depleted, steady 17.5 VAC\n")
    print(f"Foldback ramp from the shed divider tap: zero at V_FB0 = {FB0_K} x V_LL, full I_CAP at {FB1_K} x V_LL, same VREF and "
          f"0.1 % tap as U78 so it tracks V_LL; relative error +-{FB_REL*100:.1f} % [E: second TLV/OPA offset, 0.1 % resistors]. "
          f"Worst case uses the top of the V_LL band, so V_FB0 = {VLL_HI*FB0_K*(1+FB_REL):.2f} V. The equilibrium sits on the ramp; "
          f"branch line power is taken (conservatively) as the largest rail whose valley stays >= V_FB0, minus REST. "
          f"Store empty: the TPS61021A is off (BUF_LOW), the BQ25173 is gated off by U95 (V_BR < 3.17 V on the ramp), so the "
          f"LED driver is fed from the line only. L_min = {LED_LMIN} mA LED (ux-wake-buffer 5.2, ~80 cd/m2 through the cover [E]); "
          f"need at the branch = {led_w(LED_LMIN):.3f} W at V_BR = {lmin_line_w():.3f} W of VBUCK power "
          f"(branch current x VBUCK_max, V_BR {V_BR_LMIN:.2f} V).\n")
    print("| Source ohm | REST state | V_FB0 worst V | Largest rail W | Branch W (VBUCK side) | Need W | Margin W | L_min carried? |")
    print("|---|---|---|---|---|---|---|---|")
    vfb = VLL_HI*FB0_K*(1+FB_REL)
    qb4 = {}
    for rsrc in (5.0, 5.7):
        lo, hi = 0.2, 2.0
        for _ in range(18):
            m = (lo+hi)/2
            if lowline(m, C_BULK, rsrc=rsrc)[0] >= vfb: lo = m
            else: hi = m
        lo = min(lo, caps[3.0])
        for nm, rest in (("awake, hold-up recharge inhibited (CHG_INH, 9c)", REST_AWAKE),
                         ("awake + hold-up recharge (cell below ready)", REST_MAX),
                         ("awake, TX at the 5 % airtime limit, recharge inhibited", REST_AWAKE + (TX_RES_D - 0.02)*TX_mA(0.377)),
                         ("awake + recharge + TX at the 5 % limit", REST_MAX + (TX_RES_D - 0.02)*TX_mA(0.377))):
            bw = lo - rest
            need_w = lmin_line_w()
            qb4[(rsrc, nm)] = bw - need_w
            print(f"| {rsrc:.1f} | {nm} | {vfb:.2f} | {lo:.3f} | {bw:.3f} | {need_w:.3f} | {bw-need_w:+.3f} | "
                  f"{'yes' if bw >= need_w else 'NO (gap)'} |", flush=True)
    print("\nTPS61169 constant-power collapse check: the driver draws constant power, so when the branch current is limited "
          "the driver input current rises as V_BR falls. On the ramp the throttle sets the branch current, not V_BR; the "
          "check is that the branch current at the equilibrium (Branch W / VBUCK_max) is at least the L_min input current "
          f"at V_BR {V_BR_LMIN:.2f} V. That is the same inequality as the table, so 'yes' rows have no collapse.\n")

    print("### 9c. Firmware low-line hold-up charge inhibit (#6 ruling f)\n")
    print(f"CHG_INH is asserted by firmware when the V_bus valley (ADS7953 CH1, min over each 100 ms) is < {V_CI_ON:.1f} V "
          f"for 1 s and released when it is > {V_CI_OFF:.1f} V for 10 s. Exception: CHG_INH is released whenever V_CELL "
          "(CH10) is below 'ready' (2.39 V), so the cell has priority and the UI folds back instead. "
          "VAC at which the valley crosses each threshold, 60 Hz, C -20 %, R_S +5 %:\n")
    print("| Rail state | Source ohm | VAC at valley = enter | VAC at valley = exit | Hysteresis VAC |\n|---|---|---|---|---|")
    def vac_for(pw, target, rsrc):
        lo, hi = 15.0, 33.0
        for _ in range(18):
            m = (lo+hi)/2
            if lowline(pw, C_BULK, vrms=m, rsrc=rsrc)[0] >= target: hi = m
            else: lo = m
        return hi
    for nm, pw in (("at the 3.0 VA cap set point", caps[3.0]), ("REST_MAX (branch folded back)", REST_MAX)):
        for rsrc in (0.5, 5.0):
            a = vac_for(pw, V_CI_ON, rsrc); bq = vac_for(pw, V_CI_OFF, rsrc)
            print(f"| {nm} | {rsrc} | {a:.2f} | {bq:.2f} | {bq-a:.2f} |", flush=True)
    print(f"\nThe enter threshold {V_CI_ON:.1f} V is above the V_LL band top {VLL_HI:.2f} V by {V_CI_ON-VLL_HI:.2f} V, so the "
          "hold-up recharge is removed before the shed comparator and the foldback ramp act; the exit threshold leaves "
          f"{V_CI_OFF-V_CI_ON:.1f} V hysteresis on the measured valley (ADS7953 + divider error <= 0.1 V [E]).\n")
    print("\n## 10. Boot and return windows at the cap (bulk inrush is ahead of the throttle)\n")
    print("Windows start at t = 0 and include the bulk inrush (Gate 2a convention). Ruling #3 7636665849 measures the cap "
          "from 1 s after power-up with no rms window: see foldin.out.md section 1 (2.92 VA worst).\n")
    print("| Cap | Rail W at cap | Return VA 200 ms | Return VA 10 s |\n|---|---|---|---|")
    for tgt in (3.0, 2.0):
        pw = lim[tgt][2]*VBUCK_MAX
        rr = ret(pw, C_BULK, freqs=FREQS)
        print(f"| {tgt:.1f} VA | {pw:.3f} | {rr['va_0.2']:.2f} | {rr['va_10.0']:.2f} |", flush=True)

if __name__ == "__main__":
    main()
