"""Issue #17 simplification study, round 2: line VA, the LED hardware cap,
the no-UI-store (U0) screen budget, the LM5164 rail design and the
fuse / series-resistor coordination for the simplified front end.

Calculation only. Nothing here is a measurement. Tags: [S] primary
datasheet, [C] earlier project calculation or BOM row (cited in the study),
[E] estimate to be replaced by bench data.

Front end modelled:
  source (Vrms, R_src) -> F1 fuse (R_fuse) -> R_S series resistor -> C_IN
  -> bridge (one packaged Vishay MB2S, proposed; 4 x STPS3150U compared) -> C_bulk
  -> LM5164 buck, modelled as a constant-power load P_rail / eta with an
  EN undervoltage lockout.

VA = V_rms x I_rms at the thermostat terminals over whole cycles in steady
state (power-architecture section 2.2 definition).

Run (builder.mi only):
  docker run --rm -v /tmp/elec-simplify:/w -w /w --name elec-simplify-model \
      python:3.12-slim python simplify.py > simplify.out.md
Stdlib only.
"""
import functools
import math

DT = 20e-6                  # s, integration step

# ---- front end -------------------------------------------------------------
# STPS3150U max VF at 25 C: 0.82 V at 3 A, 0.89 V at 6 A [S] -> 0.75 V + 0.023 ohm.
# Low-drop corner (hot die, VA-worst direction): 0.35 V + 0.023 ohm [E].
DIODES = {
    "STPS3150U max": (0.75, 0.023),
    "STPS3150U low": (0.35, 0.023),
    # Vishay MB2S/MB6S (doc 88661 rev 31-Oct-2025): VF max 1.0 V at 0.4 A [S];
    # slope through that point is [E].
    "MB2S max": (0.85, 0.375),
}
R_FUSE = (0.5, 0.84, 5.20)  # ohm, Schurter FST T 0.25 A: min [E], typ, max cold [C]
R_S = 8.2                   # ohm, Vishay AC05 8.2 ohm, 5 % (BOM part) [C]
R_S_TOL = 0.05
C_BULK = 330e-6             # F, EEVFK2A331M (BOM part) [C]; +/-20 % [S]
C_IN = 0.22e-6              # F, C3216X7R2E224K160AA across the bridge input [C]
I_N = 0.25                  # A, fuse rating

# ---- buck (LM5164DDAR, SNVSAU4D) -------------------------------------------
VREF = (1.181, 1.2, 1.218)  # V [S]
RFB1, RFB2 = 90.9e3, 49.9e3  # ohm, 1 %
RRON = 28.7e3               # ohm -> f = Vout * 2500 / RRON(k) kHz [S eq]
L_BUCK = 33e-6              # H [E MPN at schematic], Isat >= 2 A
C_OUT_EFF = 36e-6           # F, 2 x 22 uF X7R 1210 after DC bias at 3.4 V [E]
RA, CA, CB = 150e3, 3.3e-9, 330e-12
I_VALLEY = (0.95, 1.2, 1.40)  # A [S]
I_PEAK = (1.25, 1.5, 1.75)    # A [S]
ETA_MIN, ETA_NOM = 0.75, 0.85  # buck efficiency floor [E] (no datasheet minimum), nominal [E]
V_EN_ON, V_EN_OFF = 15.0, 14.0  # V bulk, EN divider start / stop [E] (EN 1.5 V rising, 1.4 V falling [S])
P_AUX = 0.005               # W on the bulk: EN divider, V_bus sense, TVS leakage [E]
V_RAIL = 3.45               # V, used for current <-> power at the rail (upper part of the band)

# ---- loads at the 3.3 V rail ------------------------------------------------
P_AWAKE = 0.679             # W, screen awake, backlight off, radar on, Wi-Fi power-save [C]
P_AWAKE_TX = 0.855          # W, same with worst Wi-Fi TX bursts averaged [C]
P_IDLE = 0.25               # W, screen dark, Wi-Fi associated [E]
I_TX_PEAK = 0.377           # A, S31 11b 21 dBm TX, 100 % duty [S S31 v0.6 prelim]
I_VDDP = 3.1e-3 * 1.5       # A per TPSI3050, 3.1 mA typ [S] x 1.5 (no max published) [E]
P_TPSI = 3 * I_VDDP * V_RAIL
P_NONLED_MAX = P_AWAKE_TX + P_TPSI

# ---- backlight (TPS61169, SLVSxxx) --------------------------------------------
VFB = (0.188, 0.204, 0.220)  # V [S]
R_SET_TOL = 0.01
E96 = [1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37,
       1.40, 1.43, 1.47, 1.50, 1.54, 1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91,
       1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32, 2.37, 2.43, 2.49, 2.55, 2.61, 2.67,
       2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74,
       3.83, 3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23,
       5.36, 5.49, 5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32,
       7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53, 9.76]
VF_LED_MAX = 6.8            # V, panel backlight string max at full current [C]
ETA_BL_MIN = 0.78           # boost efficiency floor [E] (datasheet gives typical curves only)
ETA_BL_NOM = 0.85           # [E]
NIT_PER_MA_MIN = 595.0 / 140.0  # cd/m2 per mA, panel min luminance at 140 mA, linear [C]/[E]
NIT_PER_MA_TYP = 850.0 / 140.0  # [C]/[E]
TARGET_NITS = 250.0
TAU = 30.0                  # s, firmware VA^2 average (requirements Functional 7)

# IEC 60127-2 sheet 3 (time-lag) gates [S via C]: (multiple of In, max clear s or None)
FUSE_GATES = [(10.0, 0.3), (4.0, 3.0), (2.75, 10.0), (2.1, 120.0)]


def run(vrms, f, r_src, r_fuse, r_ser, c, p_rail, eta, diode, cycles_settle=14, cycles_meas=2,
        v0=None, phase=0.0, t_total=None, record=False):
    """Integrate the full-wave rectifier. Returns (VA, Vt_rms, I_rms, P_in, vmin, vmax)."""
    vf0, rd = DIODES[diode]
    w = 2 * math.pi * f
    vpk = vrms * math.sqrt(2)
    p_in = p_rail / eta
    r_tot = r_src + r_fuse + r_ser + 2 * rd
    vc = (vpk - 2 * vf0 - 1.0) if v0 is None else v0
    running = v0 is None
    period = 1.0 / f
    n_settle, n_meas = int(cycles_settle * period / DT), int(cycles_meas * period / DT)
    if t_total is not None:
        n_settle, n_meas = 0, int(t_total / DT)
    s_v2 = s_i2 = s_p = 0.0
    vmin, vmax = 1e9, -1e9
    trace = [] if record else None
    for k in range(n_settle + n_meas):
        t = k * DT
        vs = vpk * math.sin(w * t + phase)
        drive = abs(vs) - 2 * vf0 - vc
        i = drive / r_tot if drive > 0 else 0.0
        if running and vc < V_EN_OFF:
            running = False
        elif not running and vc > V_EN_ON:
            running = True
        load = (p_in / vc if running else 0.0) + P_AUX / max(vc, 1.0)
        vc += (i - load) * DT / c
        vc = max(vc, 0.0)
        if k >= n_settle:
            i_line = (i if vs >= 0 else -i) + C_IN * w * vpk * math.cos(w * t + phase)
            vt = vs - i_line * r_src
            s_v2 += vt * vt
            s_i2 += i_line * i_line
            s_p += vt * i_line
            vmin, vmax = min(vmin, vc), max(vmax, vc)
            if record:
                trace.append((i, vc))
    if record:
        return trace
    n = n_meas
    vt_rms, i_rms = math.sqrt(s_v2 / n), math.sqrt(s_i2 / n)
    return vt_rms * i_rms, vt_rms, i_rms, s_p / n, vmin, vmax


def corners(vlist=(24.0, 33.0), diodes=("MB2S max", "STPS3150U low")):
    out = []
    for v in vlist:
        for f in (50.0, 60.0):
            for rs in (0.5, 2.0):
                for cm in (0.8, 1.2):
                    for d in diodes:
                        for rf in (R_FUSE[0], R_FUSE[1]):
                            out.append((v, f, rs, rf, R_S * (1 - R_S_TOL), C_BULK * cm, d))
    return out


def worst_va(p_rail, eta, cs):
    best = (0.0, None)
    for c in cs:
        va = run(c[0], c[1], c[2], c[3], c[4], c[5], p_rail, eta, c[6])[0]
        if va > best[0]:
            best = (va, c)
    return best


@functools.lru_cache(maxsize=None)
def p_at_va(target, vrms, f, r_src, r_fuse, r_ser, c, eta, diode):
    lo, hi = 0.0, 4.0
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        if run(vrms, f, r_src, r_fuse, r_ser, c, mid, eta, diode)[0] > target:
            hi = mid
        else:
            lo = mid
    return lo


def guaranteed_p(target, cs, eta=ETA_MIN):
    best = None
    for c in cs:
        p = p_at_va(target, c[0], c[1], c[2], c[3], c[4], c[5], eta, c[6])
        if best is None or p < best[0]:
            best = (p, c)
    return best


def led_rail_w(i_led, eta_bl=ETA_BL_MIN, vf=VF_LED_MAX):
    return i_led * vf / eta_bl


def burst_time(va_b, va_idle, limit=2.0, tau=TAU):
    a0, b2, l2 = va_idle ** 2, va_b ** 2, limit ** 2
    if b2 <= l2:
        return math.inf
    return tau * math.log((b2 - a0) / (b2 - l2))


def fuse_class(irms):
    m = irms / I_N
    for gate, tmax in FUSE_GATES:
        if m >= gate:
            return m, tmax, f">= {gate} In: clears <= {tmax:g} s"
    if m >= 1.5:
        return m, None, "1.5-2.1 In: not guaranteed to clear (may run indefinitely)"
    return m, None, "< 1.5 In: does not clear (holds >= 60 min)"


def fmt_c(c):
    return f"{c[0]:g} VAC {c[1]:g} Hz, R_src {c[2]:g}, fuse {c[3]:g}, C x{c[5]/C_BULK:.1f}, {c[6]}"


def main():
    print("# simplify.py output (issue #17, round 2)\n")
    print("Calculation only, not measured. Steady-state corners: 24 and 33 VAC x 50/60 Hz x R_src 0.5/2.0 ohm x "
          f"C_bulk {C_BULK*1e6:.0f} uF x0.8/x1.2 x bridge drop MB2S max / low-drop 0.35 V [E] x fuse R {R_FUSE[0]}/{R_FUSE[1]} ohm; "
          f"R_S {R_S} ohm -5 %; buck eta {ETA_MIN} [E floor]; EN on/off {V_EN_ON}/{V_EN_OFF} V; dt {DT*1e6:.0f} us.\n")
    cs = corners()

    # ---- A. LED cap ----------------------------------------------------------
    print("## A. Backlight hardware cap (finding 1)\n")
    print(f"Max non-LED rail load {P_NONLED_MAX:.3f} W = awake with worst TX averaged {P_AWAKE_TX} W [C] + "
          f"3 x TPSI3050 VDDP {P_TPSI*1e3:.0f} mW. LED rail power = I_LED x {VF_LED_MAX} V / {ETA_BL_MIN}.\n")
    lo, hi = 0.0, 0.2
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        va, _ = worst_va(P_NONLED_MAX + led_rail_w(mid), ETA_MIN, cs)
        if va > 3.25:
            hi = mid
        else:
            lo = mid
    i_allow = lo
    r_need = VFB[2] / (i_allow * (1 - R_SET_TOL))
    r_set = next(x * m for m in (1.0, 10.0) for x in E96 if x * m >= r_need)
    i_max = VFB[2] / (r_set * (1 - R_SET_TOL))
    i_min = VFB[0] / (r_set * (1 + R_SET_TOL))
    i_nom = VFB[1] / r_set
    p_full = P_NONLED_MAX + led_rail_w(i_max)
    va_full, c_full = worst_va(p_full, ETA_MIN, cs)
    nits_min = i_min * 1e3 * NIT_PER_MA_MIN
    nits_typ = i_nom * 1e3 * NIT_PER_MA_TYP
    print(f"- Largest LED current with worst VA <= 3.25: {i_allow*1e3:.1f} mA.")
    print(f"- R_SET >= 220 mV / ({i_allow*1e3:.1f} mA x 0.99) = {r_need:.3f} ohm -> E96 1 % {r_set:.2f} ohm.")
    print(f"- I_LED: max {i_max*1e3:.1f} mA (220 mV, R -1 %), nominal {i_nom*1e3:.1f} mA, "
          f"min {i_min*1e3:.1f} mA (188 mV, R +1 %).")
    print(f"- Full backlight + max non-LED load = {p_full:.3f} W rail -> worst steady VA {va_full:.3f} "
          f"({fmt_c(c_full)}).")
    print(f"- Guaranteed luminance {nits_min:.0f} cd/m2 (min panel, min current); typical {nits_typ:.0f} cd/m2. "
          f"Shortfall vs {TARGET_NITS:.0f} cd/m2 guaranteed: {100*(1-nits_min/TARGET_NITS):.0f} %.\n")
    print("| Line | Hz | Worst VA at full backlight + max load |")
    print("|---|---|---|")
    for v in (24.0, 33.0):
        for f in (50.0, 60.0):
            sub = [c for c in cs if c[0] == v and c[1] == f]
            print(f"| {v:g} VAC | {f:g} | {worst_va(p_full, ETA_MIN, sub)[0]:.3f} |")
    print()

    # ---- B. U0 ------------------------------------------------------------------
    print("## B. No UI store (U0): what the line gives the screen, with TX (finding 2)\n")
    g2 = guaranteed_p(2.0, cs)
    nom = (24.0, 60.0, 2.0, R_FUSE[1], R_S, C_BULK)
    ND = "MB2S max"
    n2 = p_at_va(2.0, *nom, ETA_NOM, ND)
    print(f"Rail power at 2.0 VA: guaranteed {g2[0]:.3f} W ({fmt_c(g2[1])}); nominal {n2:.3f} W "
          f"(24 VAC 60 Hz, 2 ohm, typ fuse, eta {ETA_NOM}).\n")

    def nits(p_rail, base, typ=False):
        p_led = p_rail - base
        if p_led <= 0:
            return 0.0
        if typ:
            return min(p_led * ETA_BL_NOM / 6.2, i_nom) * 1e3 * NIT_PER_MA_TYP
        return min(p_led * ETA_BL_MIN / VF_LED_MAX, i_min) * 1e3 * NIT_PER_MA_MIN

    print("| Case | Sustained cd/m2 at 2.0 VA, no TX | with worst TX averaged |")
    print("|---|---|---|")
    print(f"| guaranteed (worst corner, min panel) | {nits(g2[0], P_AWAKE + P_TPSI):.0f} | "
          f"{nits(g2[0], P_NONLED_MAX):.0f} |")
    print(f"| nominal (typ panel, LED 6.2 V, eta_bl {ETA_BL_NOM}) | {nits(n2, P_AWAKE + P_TPSI, True):.0f} | "
          f"{nits(n2, P_NONLED_MAX, True):.0f} |\n")
    va_idle_w = worst_va(P_IDLE, ETA_MIN, cs)[0]
    va_cap_tx = va_full
    va_cap_notx = worst_va(P_AWAKE + P_TPSI + led_rail_w(i_max), ETA_MIN, cs)[0]
    va_idle_n = run(*nom, P_IDLE, ETA_NOM, ND)[0]
    va_cap_n = run(*nom, P_AWAKE + P_TPSI + led_rail_w(i_nom, ETA_BL_NOM, 6.2), ETA_NOM, ND)[0]
    print(f"Burst = backlight at the hardware cap from a settled idle-dark average until the firmware VA^2 average "
          f"(tau {TAU:.0f} s) reaches 2.0 VA. Idle dark {P_IDLE} W [E].\n")
    print("| Case | VA idle | VA at cap | Burst from idle, s |")
    print("|---|---|---|---|")
    print(f"| worst corner, with TX | {va_idle_w:.2f} | {va_cap_tx:.2f} | {burst_time(va_cap_tx, va_idle_w):.1f} |")
    print(f"| worst corner, no TX | {va_idle_w:.2f} | {va_cap_notx:.2f} | {burst_time(va_cap_notx, va_idle_w):.1f} |")
    print(f"| nominal, no TX | {va_idle_n:.2f} | {va_cap_n:.2f} | {burst_time(va_cap_n, va_idle_n):.1f} |\n")

    # ---- C. Bridge comparison ---------------------------------------------------
    print("## C. Packaged bridge vs 4 x STPS3150U (finding 8)\n")
    cs_mb = corners(diodes=("MB2S max",))
    cs_st = corners(diodes=("STPS3150U max",))
    g_mb, g_st = guaranteed_p(2.0, cs_mb), guaranteed_p(2.0, cs_st)
    g3_mb, g3_st = guaranteed_p(3.25, cs_mb), guaranteed_p(3.25, cs_st)
    print("| Bridge | Rail W at 2.0 VA, guaranteed | Rail W at 3.25 VA, guaranteed |")
    print("|---|---|---|")
    print(f"| 4 x STPS3150U (VF max) | {g_st[0]:.3f} | {g3_st[0]:.3f} |")
    print(f"| MB2S class (VF 1.0 V at 0.4 A max + [E] slope) | {g_mb[0]:.3f} | {g3_mb[0]:.3f} |")
    d_led = (g3_st[0] - g3_mb[0]) * ETA_BL_MIN / VF_LED_MAX * 1e3 * NIT_PER_MA_MIN
    print(f"\nAt the 3.25 VA cap the packaged bridge leaves {g3_st[0]-g3_mb[0]:.3f} W less rail power, "
          f"about {d_led:.0f} cd/m2 of guaranteed backlight (negative = more: the extra drop acts as series R).\n")
    print("| Bridge | 17.5 VAC full load: bulk valley V (EN stop 14 V) | 24 VAC soft fault: bridge loss W, "
          "rise at RthJA 85 C/W (MB2S [S]) |")
    print("|---|---|---|")
    p_fault_c = (I_VALLEY[2] + 0.331 / 2) * V_RAIL
    for d in ("STPS3150U max", "MB2S max"):
        vmin = run(17.5, 60.0, 2.0, R_FUSE[2], R_S * (1 + R_S_TOL), C_BULK * 0.8,
                   P_NONLED_MAX + led_rail_w(0.0468), ETA_MIN, d)[4]
        tr = run(24.0, 60.0, 0.5, R_FUSE[0], R_S * (1 - R_S_TOL), C_BULK, p_fault_c, ETA_MIN, d,
                 v0=None, t_total=None, record=True, cycles_settle=14, cycles_meas=4)
        vf0, rd = DIODES[d]
        p_br = sum(2 * (vf0 * i + rd * i * i) for i, _ in tr) / len(tr)
        print(f"| {d} | {vmin:.1f} | {p_br:.2f} W, +{p_br*85:.0f} C |")
    print()

    # ---- D. Inrush ---------------------------------------------------------------
    print("## D. Switch-on (inrush) and fuse I2t\n")
    print("Switch-on at the crest, 33 VAC 60 Hz, R_src 0.5 ohm, fuse 0.5 ohm, R_S -5 %, C x1.2, low-drop diodes. "
          "Buck starts at the EN threshold with full backlight + max load.\n")
    tr = run(33.0, 60.0, 0.5, R_FUSE[0], R_S * (1 - R_S_TOL), C_BULK * 1.2, p_full, ETA_MIN, "STPS3150U low",
             v0=0.0, phase=math.pi / 2, t_total=1.0, record=True)
    i2t_first = 0.0
    for k, (i, _) in enumerate(tr[:int(0.02 / DT)]):
        i2t_first += i * i * DT
    ipk = max(i for i, _ in tr)
    i1 = math.sqrt(sum(i * i for i, _ in tr) / len(tr))
    n200 = int(0.2 / DT)
    i02 = math.sqrt(sum(i * i for i, _ in tr[:n200]) / n200)
    print(f"- Peak {ipk:.2f} A; I2t in the first 20 ms {i2t_first:.4f} A2s = {100*i2t_first/0.238:.0f} % of the "
          f"fuse melting I2t 0.238 A2s [C].")
    print(f"- VA over first 200 ms {33.0*i02:.2f}; over first 1 s {33.0*i1:.2f} (33 VAC x I_rms, upper bound).")
    print("- STPS3150U and MB2S surge ratings (IFSM 35 A for MB2S [S]) are far above the peak.\n")

    # ---- E. Rail loss ---------------------------------------------------------------
    print("## E. AC loss: how long the rail holds (bulk only, H0)\n")
    print(f"From the loaded valley to the EN stop {V_EN_OFF} V, C x0.8, eta {ETA_MIN}.\n")
    print("| Line | Load | Valley V | Hold, ms |")
    print("|---|---|---|---|")
    for v in (17.5, 24.0):
        for lname, p in (("full backlight + max", p_full), ("awake, backlight off", P_AWAKE + P_TPSI)):
            vmin = run(v, 60.0, 2.0, R_FUSE[2], R_S * (1 + R_S_TOL), C_BULK * 0.8, p, ETA_MIN,
                       "MB2S max")[4]
            e = 0.5 * C_BULK * 0.8 * max(vmin ** 2 - V_EN_OFF ** 2, 0.0)
            print(f"| {v:g} VAC, 2 ohm, fuse max | {lname} | {vmin:.1f} | {e/(p/ETA_MIN)*1e3:.0f} |")
    print()
    print("The rows above are examples. Bounds (round 3, review 7757144486 item 7):\n")
    lo = None
    for v in (17.5,):
        vmin = run(v, 60.0, 2.0, R_FUSE[2], R_S * (1 + R_S_TOL), C_BULK * 0.8, p_full, ETA_MIN,
                   "MB2S max")[4]
        lo = 0.5 * C_BULK * 0.8 * max(vmin ** 2 - V_EN_OFF ** 2, 0.0) / (p_full / ETA_MIN)
    v_hi = 33.0 * 1.10 * math.sqrt(2)  # crest at 33 VAC + 10 %, no bridge drop (upper bound)
    e_hi = 0.5 * C_BULK * 1.2 * (v_hi ** 2 - V_EN_OFF ** 2)
    hi = e_hi / (P_IDLE + P_AUX)        # eta = 1 (upper bound), lowest rail load P_IDLE [E]
    print(f"- Lower bound (guaranteed-operation line 17.5 VAC, full load, C x0.8, eta {ETA_MIN}): "
          f"{lo*1e3:.0f} ms.")
    print(f"- Upper bound: bulk charged to the 33 VAC + 10 % crest {v_hi:.1f} V with no bridge drop, "
          f"C x1.2, eta 1.0, rail load {P_IDLE} W idle [E] + {P_AUX} W aux: {e_hi:.3f} J / "
          f"{P_IDLE + P_AUX:.3f} W = **{hi:.2f} s**.")
    print(f"- General form: t_hold <= {e_hi:.3f} J / P_rail; a lower idle load gives a longer hold.\n")

    # ---- F. LM5164 rail design ---------------------------------------------------------
    print("## F. LM5164 rail design vs the TX peak (finding 3)\n")
    vout = VREF[1] * (1 + RFB1 / RFB2)
    v_lo = VREF[0] * (1 + RFB1 * 0.99 / (RFB2 * 1.01))
    v_hi = VREF[2] * (1 + RFB1 * 1.01 / (RFB2 * 0.99))
    f_sw = vout * 2500 / (RRON / 1e3) * 1e3
    print(f"- Vout nominal {vout:.3f} V; static band {v_lo:.3f}-{v_hi:.3f} V (VREF +/-1.5 %, 1 % divider); "
          f"f_sw {f_sw/1e3:.0f} kHz.")
    rows = []
    for vin in (15.0, 22.0, 33.0, 45.0, 69.2):
        ton = vout / (vin * f_sw)
        dil = vout / (f_sw * L_BUCK) * (1 - vout / vin)
        rip = (vin - vout) * ton / (RA * CA)
        rows.append((vin, ton, dil, rip))
    print("\n| Vin V | t_on ns | ripple dI_L A | FB ripple mV |")
    print("|---|---|---|---|")
    for vin, ton, dil, rip in rows:
        print(f"| {vin:g} | {ton*1e9:.0f} | {dil:.3f} | {rip*1e3:.1f} |")
    rip_max = max(r[3] for r in rows)
    offs = rip_max / 2 * vout / VREF[1]
    dil_min = min(r[2] for r in rows)
    i_base = (P_AWAKE + P_TPSI) / v_lo
    i_led_in = led_rail_w(i_max) / v_lo
    i_peak_load = i_base + I_TX_PEAK + i_led_in
    i_deliver = I_VALLEY[0] + dil_min / 2
    q = I_TX_PEAK / f_sw
    droop = q / C_OUT_EFF
    over = L_BUCK * I_TX_PEAK ** 2 / (2 * C_OUT_EFF * vout)
    t_min = 15.0 - vout
    print(f"\n- t_on at 100 V {vout/(100*f_sw)*1e9:.0f} ns > 50 ns min [S]; CA >= {10/(f_sw*(RFB1*RFB2/(RFB1+RFB2)))*1e9:.2f} nF "
          f"(3.3 nF used); FB ripple >= 12 mV at min Vin holds.")
    print(f"- DC offset from ripple ~ {offs*1e3:.0f} mV at the output -> band {v_lo:.3f}-{v_hi+offs:.3f} V.")
    print(f"- Peak load: {i_base*1e3:.0f} mA awake + {I_TX_PEAK*1e3:.0f} mA TX + {i_led_in*1e3:.0f} mA backlight at cap "
          f"= {i_peak_load:.3f} A. LM5169 (0.65 A rated, peak limit min 0.71 A) fails; LM5164 deliverable >= "
          f"valley min {I_VALLEY[0]} + dI_L/2 = {i_deliver:.2f} A ({100*(i_deliver/i_peak_load-1):.0f} % margin). "
          "LM5164 uses a valley limit, no hiccup [S].")
    print(f"- TX step 0 -> {I_TX_PEAK} A: droop ~ {droop*1e3:.0f} mV (one period of charge / {C_OUT_EFF*1e6:.0f} uF), "
          f"release overshoot ~ {over*1e3:.0f} mV; inductor slew at 15 V in {t_min/L_BUCK/1e6:.2f} A/us.")
    print(f"- Dynamic band {v_lo-droop:.3f}-{v_hi+offs+over:.3f} V vs S31 module 3.0-3.6 V [S].")
    print(f"- Inductor Isat must exceed peak limit max {I_PEAK[2]} A: specify >= 2.0 A.\n")

    # ---- G. Fault coordination ------------------------------------------------------------
    print("## G. Fuse / R_S coordination through clearing (finding 6)\n")
    p_fault = (I_VALLEY[2] + max(r[2] for r in rows) / 2) * V_RAIL
    print(f"Soft rail fault holding the LM5164 at its current limit: (valley max {I_VALLEY[2]} A + dI_L/2) x {V_RAIL} V "
          f"= {p_fault:.2f} W rail, eta {ETA_MIN}. Gates: IEC 60127-2 sheet 3 [C]. R_S limits [C]: P40 5 W continuous; "
          "50 W for 5 s (250 J); UL 1412 fusing type opens ~45 W in 3-22 s, 120 W in 0.5-7 s.\n")
    print("| Fault | Line corner | I_rms A | x In | Fuse | P in R_S W | Energy in R_S to max clear |")
    print("|---|---|---|---|---|---|---|")
    cases = []
    for v, rs, rf, rsm in ((17.5, 2.0, R_FUSE[2], 1 + R_S_TOL), (24.0, 2.0, R_FUSE[2], 1 + R_S_TOL),
                           (24.0, 0.5, R_FUSE[0], 1 - R_S_TOL), (33.0, 0.5, R_FUSE[0], 1 - R_S_TOL),
                           (33.0, 2.0, R_FUSE[2], 1 + R_S_TOL)):
        va, vt, irms, *_ = run(v, 60.0, rs, rf, R_S * rsm, C_BULK, p_fault, ETA_MIN, "MB2S max")
        m, tmax, txt = fuse_class(irms)
        p_r = irms * irms * R_S * rsm
        e = f"{p_r*tmax:.0f} J" if tmax else "continuous"
        cases.append(("rail soft fault", f"{v:g} VAC, {rs:g} ohm, fuse {rf:g}", irms, m, txt, p_r, e, va))
    for v, rs, rf, rsm in ((17.5, 2.0, R_FUSE[2], 1 + R_S_TOL), (33.0, 0.5, R_FUSE[0], 1 - R_S_TOL)):
        vf0, rd = DIODES["MB2S max"]
        irms = (v - 2 * vf0) / (rs + rf + R_S * rsm + 2 * rd)  # VF subtracted: lower current, conservative for clearing
        m, tmax, txt = fuse_class(irms)
        p_r = irms * irms * R_S * rsm
        cases.append(("bulk/bridge short", f"{v:g} VAC, {rs:g} ohm, fuse {rf:g}", irms, m, txt, p_r,
                      f"{p_r*tmax:.0f} J" if tmax else "continuous", v * irms))
    for name, corner, irms, m, txt, p_r, e, va in cases:
        print(f"| {name} | {corner} | {irms:.3f} | {m:.2f} | {txt} | {p_r:.2f} | {e} |")
    print("\nLine VA while a soft fault persists: " +
          ", ".join(f"{c[1]}: {c[7]:.1f} VA" for c in cases if c[0] == 'rail soft fault') + ".\n")


if __name__ == "__main__":
    main()
