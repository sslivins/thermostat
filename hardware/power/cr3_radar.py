#!/usr/bin/env python3
"""CR-3 (issue #8): radar-only occupancy (Acconeer A121 chip-down + STM32L431 companion), PIR removed.

Proposal arithmetic for docs/cr3-radar.md (revision 2: review #8 7677305751 findings 1-6 and the Q-R7
radome items of #8 7677380768 / 7677389116). Not applied to the frozen contract v0.8m-r3.
Tags: C = cited (source in the comment), E = estimate (bench on first boards), A = assumption.

Sections:
1. Realisable frame schedule and state power (per-frame charge bounds, not preset sums).
2. Sliding 200 ms VA window, first second (hardware hold-off), short dropouts.
3. L5 entry with the radar quiescent; DU6 accounting.
4. AC fail: firmware drop and hardware-only path vs the 103.6 mJ combined allowance.
5. Hold-off timer (TPS3808) and the enable logic.
6. Radome W1F (flush half-wave window, d1 outside the guideline band): slab reflection, worst-phase loss,
   d1 stack-up with the A121 height tolerance, aperture cone with the E-plane vertical.
7. Front/back budget for screen wake, with-wall and no-wall limits.
8. Cost: the frozen estimator (hardware/bom/tools/bom_totals.py) on a patched copy of bom-v0.csv.
"""
import cmath
import csv
import importlib.util
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
V_IN = 3.533           # V, VBUCK/V_SYS max (contract); island input power = I x V_IN (linear LDO)
V_ISL = 1.8            # V, island rail (TLV75518P)
# Limits (radar study fa07e48 radar_calc.out.md "Budget limits used"; contract line cap row)
LIM_AWAKE_A = 5.2e-3   # W, awake extra load that consumes design point A's +1.6 J (1.6 J / 310 s)
LIM_DARK = 0.366       # W, dark headroom with the store charger at I_CHG max
REST_MAX = 0.855       # W, main load REST max (energy-buffer; radar_calc)
SET_CONT = 1.232       # W, contingency set point (L1-C)
LIM_TAB = 10e-3        # W, ruled cap on the B17 tab (Q-R3)
K_VA = 2.50            # VA/W, first-second envelope factor (E, radar_calc)
T_PFB = 63e-3          # s, AC loss to RUN_ON_AC low, worst (PFB path, ACS stuck)
T_FW_DROP = 22e-3      # s, ruled firmware RADAR_EN drop after AC loss (Q-R5)
T_OFF_HW = 1e-3        # s, enable-low to island-off allowance (P-RAD4 limit; TLV755P turn-off not specified)
PRE_MODE_OBJ = 84e-3   # J, UI pre-MODE draw objective (parts §17.7: 0.392 A x 3.4 V x 63 ms)
ALLOW_AC = 103.6e-3    # J, accepted combined allowance (review #8 7677305751 finding 1)

# Peak island current (C unless tagged)
I_A121_MEAS = 78.1     # mA, A121 MEASURE profile 5, VDIG+VRX+VTX (DS v1.8 Table 7, typical; no max published)
I_MCU_RUN = 9.6        # mA, STM32L431 Run 80 MHz Range 1 max at 55 C, peripherals off (DS11453 Rev 3 Table 26)
I_MCU_PER = 0.3        # mA, SPI + I2C + DMA active (E)
PEAK_MA = I_A121_MEAS + I_MCU_RUN + I_MCU_PER      # 88.0 mA
I_DS_A121 = 0.922 + 0.0434 + 0.0341 + 0.0393      # mA, A121 DEEP_SLEEP (DS v1.8 Table 7)
I_HIB_A121 = 0.011     # mA, A121 HIBERNATE VDIG (Table 7)
I_MCU_STOP = 0.020     # mA, STM32L431 Stop 2 with RTC, bound over temperature (E; DS11453 typ is single-digit uA)
I_STATIC = 0.10        # mA, off-module static bound: LDO IQ 25 uA typ (SBVS320D), TPS3808 <= 6 uA,
                       # TCA9803, LVC1T45, LVC1G11 (E, bound)
I_OFF = 0.030          # mA, island off: LDO ISHDN <= 1 uA, TPS3808 <= 6 uA, TCA9803/LVC leakage (E, bound)
T_SWITCH = 2e-3        # s, config switch (sensor prepare) at peak current (E; P-RAD3 measures)
T_HIB = 3e-3           # s, hibernate exit + enter at peak current (E; sw-integration guide §7.4, 2 ms enable wait)

# Smart presence reference app UG a121-v1.14.0: Table 6 average current (mA, XM125 incl. MCU) and the Table 2
# frame rate it was measured at, with deep-sleep inter-frame idle (C).
PRESET = {  # name: (mA, Hz, range)
    "Medium wake-up": (0.7, 2.0, "1.5-2.5 m"),
    "Medium nominal": (5.3, 12.0, "0.3-2.5 m"),
    "Long wake-up": (2.1, 2.0, "3-5 m"),
    "Long nominal": (72.8, 12.0, "2-5 m"),
}


def q_frame(name):
    """Charge per frame bound (mC): the Table 6 average over one measured frame period, I_base = 0.

    Every frame is charged a full measured frame period of its own deep-sleep idle, so any interleaving that runs
    each configuration at no more than its Table 2 rate counts at least the real idle time (conservative)."""
    i, f, _ = PRESET[name]
    return i / f


def mw(ma, v=V_IN):
    return ma * 1e-3 * v


def section1():
    print("## 1. Realisable schedule and state power\n")
    print("The companion runs one A121 configuration per frame and interleaves PRESENCE (P) and WAKE (W) frames. "
          "Charge per frame is bounded by Table 6 average / Table 2 frame rate with I_base = 0 (each frame carries a "
          "full measured period of its own deep-sleep idle), so a schedule that never runs a configuration faster "
          "than its Table 2 rate is over-counted, never under-counted. Each change of configuration adds a sensor "
          f"prepare of {T_SWITCH * 1e3:.0f} ms at the {PEAK_MA:.1f} mA peak (E). Off-module static bound "
          f"{I_STATIC} mA (E).\n")
    sch = {
        "DARK": [("P sweep", "Long wake-up", 2.0, 1.0),
                 ("W watch", "Medium wake-up", 2.0, 1.0),
                 ("W track (after a wake-up hit), 10 % of time (E)", "Medium nominal", 12.0, 0.10),
                 ("P confirm, 1 % of time (E)", "Long nominal", 12.0, 0.01)],
    }
    print("| State | Frame | Config (range) | mC / frame | frames / s | time share | mA |\n|---|---|---|---|---|---|---|")
    dark = 0.0
    for name, cfg, fps, share in sch["DARK"]:
        i = q_frame(cfg) * fps * share
        dark += i
        print(f"| DARK | {name} | {cfg} ({PRESET[cfg][2]}) | {q_frame(cfg):.3f} | {fps:.0f} | {share:.2f} | {i:.3f} |")
    n_sw = 4.0   # P and W alternate: <= 4 configuration changes per second (P at 2 Hz inserted into the W stream)
    i_sw = n_sw * PEAK_MA * T_SWITCH
    dark += i_sw
    print(f"| DARK | config switches | <= {n_sw:.0f} / s x {T_SWITCH * 1e3:.0f} ms x {PEAK_MA:.1f} mA | — | — | — | {i_sw:.3f} |")
    dark_tab = dark                       # everything above runs on the island (A121 + companion); tab bound below
    dark += I_STATIC
    print(f"| DARK | static (LDO IQ, supervisor, translators) | bound | — | — | — | {I_STATIC:.3f} |")
    # AWAKE: one Medium nominal frame per second, hibernate between frames (the A121 and companion state survive)
    q_aw = q_frame("Medium nominal") + PEAK_MA * T_HIB
    awake_tab = q_aw * 1.0 + I_HIB_A121 + I_MCU_STOP
    awake = awake_tab + I_STATIC
    print(f"| AWAKE | presence hold check | Medium nominal 1 / s, hibernate idle | {q_frame('Medium nominal'):.3f} "
          f"+ hibernate exit {PEAK_MA * T_HIB:.3f} | 1 | 1.00 | {q_aw:.3f} |")
    print(f"| AWAKE | A121 hibernate + companion Stop 2 + static | 11 uA (C) + 20 uA (E) + bound | — | — | — | "
          f"{I_HIB_A121 + I_MCU_STOP + I_STATIC:.3f} |")
    print()
    tab_d = mw(dark_tab, V_ISL)
    tab_a = mw(awake_tab, V_ISL)
    print("| Check | Load | Limit | Result |\n|---|---|---|---|")
    rows = [("DARK island at VBUCK max vs dark headroom (charger at max)", mw(dark), LIM_DARK),
            ("AWAKE island at VBUCK max vs design point A awake budget", mw(awake), LIM_AWAKE_A),
            ("DARK tab bound (all island current at 1.8 V, companion share included) vs ruled tab cap", tab_d, LIM_TAB),
            ("AWAKE tab bound vs ruled tab cap", tab_a, LIM_TAB)]
    for n, load, lim in rows:
        print(f"| {n} | {load * 1e3:.2f} mW | {lim * 1e3:.1f} mW | {'ok' if load <= lim else '**exceeds**'} "
              f"(margin {(lim - load) * 1e3:.2f} mW) |")
    print(f"\n- DARK island **{dark:.3f} mA = {mw(dark) * 1e3:.2f} mW**; AWAKE **{awake:.3f} mA = "
          f"{mw(awake) * 1e3:.2f} mW**; tab bound DARK **{tab_d * 1e3:.2f} mW**.")
    print("- The AWAKE state hibernates the A121 between one presence frame per second (Q-R3 heat, design point A "
          "budget); the screen-awake session is itself occupancy, so wake detection is not needed while awake.")
    print("- Running a preset below its Table 2 rate is not bounded by this rule (the longer deep-sleep idle would be "
          "under-counted); the AWAKE row avoids that by switching the idle state to hibernate (11 uA).")
    return dark, awake, tab_d


def section2():
    print("\n## 2. Sliding 200 ms VA window, first second, short dropouts\n")
    p_pk = mw(PEAK_MA)
    tot = REST_MAX + p_pk
    print(f"- The island taps VBUCK on the **sensed side of R90** (after R_TOT, with the TPS61094 input), so the "
          f"throttle sees it. Any 200 ms window's radar energy is <= the peak power x 0.2 s, whatever the schedule: "
          f"window average <= **{p_pk:.3f} W** ({PEAK_MA:.1f} mA x {V_IN} V).")
    print(f"- REST max {REST_MAX} W + radar {p_pk:.3f} W = **{tot:.3f} W** <= contingency set point {SET_CONT} W "
          f"(margin {SET_CONT - tot:.3f} W; so also below the 1.30 W set point): the non-throttled load stays below "
          "the set point in every window, so the throttle holds the total at the set point by starving only the UI "
          "branch, and the 3.25 VA line-cap result (3.176 VA modelled, contract line cap row) is unchanged.")
    print("- Radar current steps (<= 88 mA) are smaller than the S31 TX steps (<= 340 mA) the line-cap model already "
          "carries through the same loop; P-CAP4 measures the loop.")
    m_va = 3.25 - 3.176
    t_loop = m_va / K_VA * 0.2 / p_pk
    print(f"- Loop-latency bound: a full radar step that the throttle has not yet absorbed adds <= dP x t_loop / 0.2 s "
          f"to one window. With the {m_va:.3f} VA line-cap margin ({m_va / K_VA * 1e3:.1f} mW at {K_VA} VA/W) the throttle "
          f"must settle within **t_loop <= {t_loop * 1e3:.0f} ms** of a radar step (P-CAP4 measures it with the radar "
          "schedule running).")
    hold_va = p_pk * K_VA
    print(f"- First second: the radar at peak would add {hold_va:.2f} VA (k {K_VA} VA/W) that the first-second envelope "
          "does not carry, so the island is held off in hardware (TPS3808 hold-off, section 5) until >= 1.24 s after "
          "RUN_ON_AC rises, and by the U90_EN term (reset default = shed).")
    dw, dwf = 14.23, 15.11   # firstsec.out.md: worst modelled dropout return (500-5000 ms), normal / single fault (VA)
    print(f"- Dropouts shorter than the RUN_ON_AC drop (< 63 ms) can leave the radar running into the return. "
          f"firstsec.py does not model sub-300 ms dropouts; bound used here: the worst modelled dropout return "
          f"({dw} VA; single fault {dwf} VA, firstsec.out.md) + {hold_va:.2f} VA radar at peak for the whole window = "
          f"**{dw + hold_va:.2f} VA <= 16 VA** ({dwf + hold_va:.2f} <= 17 VA single fault). firstsec.py must add "
          "sub-63 ms dropouts with the radar load at the apply commit (flag, Q-R11).")
    return p_pk, tot


def section3():
    print("\n## 3. L5 entry with the radar quiescent; DU6\n")
    v_res, v_cut, v_rl = 1.06, 1.02, 1.16
    e_res = 0.779                      # J, DU6 reserve between V_RES and the cut-off
    c_eff = 2 * e_res / (v_res ** 2 - v_cut ** 2)
    e_rl = 0.5 * c_eff * (v_rl ** 2 - v_res ** 2)
    p_store = 2.0                      # W, store discharge bound while awake (E; backlight 0.73 W worst / boost eff.)
    t_slew = e_rl / p_store
    t_act = 0.100 + T_FW_DROP + T_OFF_HW   # CH13 read cadence <= 100 ms (FW-RADAR-L5) + drop + turn-off
    print(f"- **V_RL = {v_rl:.2f} V** (V_RES + 0.10 V). C_eff from DU6 = 2 x {e_res} J / ({v_res}^2 - {v_cut}^2) = "
          f"{c_eff:.1f} F. Energy from V_RL to V_RES = {e_rl:.2f} J; at <= {p_store:.1f} W store discharge (E) that "
          f"is >= **{t_slew:.2f} s**, against <= {t_act * 1e3:.0f} ms to detect (CH13 every <= 100 ms) and drop "
          "RADAR_EN. So the island is off before any DU1 crossing while awake.")
    print("- At wake with CH13 <= V_RL: RADAR_EN low before U90 is enabled (>= 1 ms before branch enable, so >= 99 ms "
          "before the DU5 100 ms service); the radar contributes only the off-state leakage "
          f"({I_OFF * 1e3:.0f} uA bound) to the 10.4 mA L5 no-shed margin.")
    print("- In hardware, LDO EN = RADAR_EN AND RADAR_ARM AND U90_EN: any LL_SHED (U90_EN low) turns the island off. "
          "A firmware fault that leaves the radar on into L5 can therefore cause **at most one** shed per enable, and "
          "FW-RADAR-L5 forbids a re-enable in the session.")
    print("- **DU6:** nominal direct debit **0 J** (island on VBUCK, off before L5). Fault/transition: <= 1 radar-"
          "caused LL_SHED per session, counted inside the DU6 shed budget (7 worst-case / 17 clean-recovery sheds); "
          "after it the radar is off, so later DU8 retries carry no radar term. P-QB4 adds the case.")
    return v_rl, t_slew


def section4():
    print("\n## 4. AC fail (bulk only; VBUCK is upstream of the TPS61094)\n")
    p = PEAK_MA * 1e-3 * V_IN
    e_fw = p * (T_FW_DROP + T_OFF_HW)
    e_hw0 = p * T_PFB
    e_hw = p * (T_PFB + T_OFF_HW)
    print("| Path | Exposure | + 84 mJ pre-MODE objective | vs 103.6 mJ | Reserve impact (84 mJ ~ 0.5 pp, E) |\n"
          "|---|---|---|---|---|")
    for n, e in (("Firmware drop (operative, Q-R5): <= 22 ms + 1 ms turn-off", e_fw),
                 ("Hardware only (firmware fault), PFB/ACS-stuck 63 ms, zero turn-off tail", e_hw0),
                 ("Hardware only, 63 ms + 1 ms P-RAD4 turn-off allowance", e_hw)):
        tot = PRE_MODE_OBJ + e
        print(f"| {n} | {e * 1e3:.2f} mJ | {tot * 1e3:.2f} mJ | {'ok' if tot <= ALLOW_AC + 1e-9 else '**over**'} "
              f"({(ALLOW_AC - tot) * 1e3:+.2f} mJ) | +{0.5 * e / PRE_MODE_OBJ:.3f} pp |")
    print(f"\n- Operative path: **{e_fw * 1e3:.2f} mJ, total {(PRE_MODE_OBJ + e_fw) * 1e3:.1f} mJ** "
          f"(margin {(ALLOW_AC - PRE_MODE_OBJ - e_fw) * 1e3:.1f} mJ).")
    print(f"- Hardware-only path (single firmware fault): {e_hw0 * 1e3:.2f} mJ with no turn-off tail, "
          f"{e_hw * 1e3:.2f} mJ at the 1 ms P-RAD4 allowance, total **{(PRE_MODE_OBJ + e_hw) * 1e3:.1f} mJ**, "
          f"{(PRE_MODE_OBJ + e_hw - ALLOW_AC) * 1e3:.1f} mJ over the allowance. TI does not specify the TLV755P "
          "turn-off time, so the tail can't be credited: **ruling needed (Q-R9)**.")
    print("- The radar sits on VBUCK, so neither path debits the hold-up cell directly; the extra bulk draw only "
          "advances the TPS61094 hand-over (reserve impact column).")
    return e_fw, e_hw


def section5():
    print("\n## 5. Hold-off timer and enable logic\n")
    ct_nf = 470.0
    t_nom = ct_nf / 175.0                  # s, TPS3808 tD = CT(nF)/175 (SBVS050N)
    f_min, f_max = 0.62 / 1.03, 1.44 / 1.03   # spec spread at CT 180 nF: 0.62 / 1.03 / 1.44 s
    t_min = t_nom * f_min * 0.90 * 0.85    # CT -10 % tolerance, -15 % X7R bias/temperature (E)
    t_max = t_nom * f_max * 1.10 * 1.15
    print(f"- U115 TPS3808G01DBVR, CT {ct_nf:.0f} nF X7R +-10 %: tD nominal {t_nom:.2f} s; min {t_min:.2f} s "
          f"(spec spread x{f_min:.3f}, CT -10 %, bias/temperature -15 % [E]); max {t_max:.2f} s.")
    print(f"- **Hold-off min {t_min:.2f} s >= 1 s** after RUN_ON_AC rises (MR released) or V_SYS recovers above "
          "SENSE, so the first-second lockout holds even if firmware raises RADAR_EN at once.")
    return t_min, t_max


def slab(t_mm, er, tand, f_ghz):
    lam0 = 299.792458 / f_ghz             # mm
    n = cmath.sqrt(er * (1 - 1j * tand))
    r = (1 - n) / (1 + n)
    d = 2 * math.pi * n * t_mm / lam0
    e2 = cmath.exp(-2j * d)
    den = 1 - r * r * e2
    g = r * (1 - e2) / den
    tr = (1 - r * r) * cmath.exp(-1j * d) / den
    return abs(g), abs(tr)


def section6():
    print("\n## 6. Radome W1F and placement\n")
    ts = (1.43, 1.48, 1.53)
    ers = (2.7, 2.8, 3.0)
    tds = (0.005, 0.01, 0.03)
    fs = (57.0, 60.5, 64.0)
    print("Bare slab, normal incidence (lossy). Worst one-way loss with an unknown reflection phase between the "
          "window and the sensor/board plane (|Gamma_s| = 1): -20 log|T| + 20 log(1 + |Gamma_r|).\n")
    print("| t (mm) | er | tan d | worst \\|Gamma_r\\|^2 (dB) 57-64 GHz | worst one-way slab loss (dB) | worst one-way with "
          "standing wave (dB) |\n|---|---|---|---|---|---|")
    worst = 0.0
    nominal = 0.0
    for t in ts:
        for er in ers:
            for td in tds:
                gw, lw, sw = 0.0, 0.0, 0.0
                for f in fs + tuple(57.0 + 0.5 * k for k in range(15)):
                    g, tr = slab(t, er, td, f)
                    gw = max(gw, g)
                    lw = max(lw, -20 * math.log10(tr))
                    sw = max(sw, -20 * math.log10(tr) + 20 * math.log10(1 + g))
                worst = max(worst, sw)
                if t == 1.48 and er == 2.8 and td == 0.01:
                    nominal = sw
                if td in (0.01, 0.03) and er in (2.7, 3.0) or (t == 1.48 and er == 2.8):
                    print(f"| {t} | {er} | {td} | {20 * math.log10(gw):.1f} | {lw:.2f} | {sw:.2f} |")
    lr = 2 * worst
    print(f"\n- Worst one-way {worst:.2f} dB over t 1.43-1.53, er 2.7-3.0, tan d <= 0.03, 57-64 GHz, any phase; "
          f"**L_R = {lr:.1f} dB two-way** (nominal t 1.48, er 2.8, tan d 0.01: {2 * nominal:.1f} dB). L_R replaces the "
          "1.0 dB of revision 1 in the front/back budget and is the P-RAD1 limit.")
    # d1 stack-up
    z_board, z_face_in = 19.2, 27.92
    h_typ, h_max, h_min = 0.821, 0.899, 0.771   # A121 DS v1.8 Table 15 Z typ/max; min = typ - 0.05 (ball collapse)
    d1 = z_face_in - z_board - h_typ
    mech, bow = 0.35, 0.13
    d1_min = d1 - mech - bow - (h_max - h_typ)
    d1_max = d1 + mech + bow + (h_typ - h_min)
    lam0 = 299.792458 / 60.5
    print(f"- d1 nominal = {z_face_in} - {z_board} - {h_typ} = **{d1:.2f} mm** ({d1_min:.2f}-{d1_max:.2f}: mechanical "
          f"+-{mech}, board bow +-{bow} [E, IPC limit not retrieved], A121 height +{h_max - h_typ:.3f}/-{h_typ - h_min:.3f}). "
          f"The guideline points are 3 lambda0/2 = {1.5 * lam0:.2f} and 7 lambda0/4 = {1.75 * lam0:.2f} mm; the W1F range "
          f"spans {(d1_max - d1_min) / lam0 * 2 * 360:.0f} deg of round-trip phase at 60.5 GHz, and 57-64 GHz alone moves "
          f"the round-trip phase at {d1:.2f} mm by {2 * d1 * (64 - 57) / 299.792458 * 360:.0f} deg, so no d1 holds the "
          "guideline phase across the band; the budget therefore takes the worst phase.")
    # cone with the E-plane vertical
    y_c, y_top, y_bot = -45.1, -37.84, -52.3
    half = (y_top - y_bot) / 2
    ys = {}
    for hp in (53.0, 64.0):
        ys[hp] = 2 * d1 * math.tan(math.radians(hp / 2)) + 5.5
    xs = 2 * d1 * math.tan(math.radians(65.0 / 2)) + 5.2
    xs_max = 2 * d1 * math.tan(math.radians(78.0 / 2)) + 5.2
    print(f"- Aperture at the window inner face, E-plane vertical (centre y {y_c}): y extent {ys[53.0]:.1f} mm at "
          f"E 53 deg typ, {ys[64.0]:.1f} mm at 64 deg max, vs {2 * half:.2f} mm inside height (clip "
          f"{max(0.0, ys[64.0] / 2 - (y_top - y_c)):.2f} / {max(0.0, ys[64.0] / 2 - (y_c - y_bot)):.2f} mm at the -3 dB "
          f"edge, max only); x extent {xs:.1f} mm at H 65 deg, {xs_max:.1f} mm at 78 deg (x is clear).")
    return lr, d1, d1_min, d1_max


def section7(lr):
    print("\n## 7. Screen-wake front/back budget\n")
    r_f, r_min = 1.5, 0.4
    geo = 40 * math.log10(r_f / r_min)
    a_t, m, wall = 3.0, 6.0, 9.8
    nowall = geo + lr + a_t + m
    withwall = nowall - wall
    print("| Term | dB |\n|---|---|")
    for n, v in ((f"Geometry 40 log10({r_f}/{r_min}) (back target at the window minimum, front at the edge)", geo),
                 ("Front radome loss L_R (two-way, section 6)", lr),
                 ("Target-strength allowance (rear person stronger than front, E)", a_t),
                 ("Decision margin (E)", m),
                 ("**Required back-path isolation, no wall** (open doorway, glass)", nowall),
                 (f"Characterised stud wall (two-way, verified >= {wall} dB at P-RAD2)", -wall),
                 ("**Required board + assembly F/B, with wall**", withwall)):
        print(f"| {n} | {v:.1f} |")
    print(f"\n- **CR3-FB-DB (with wall) {withwall:.1f} dB two-way; no wall {nowall:.1f} dB two-way.** Both are P-RAD2 "
          "limits for the installed assembly; no front-only claim until P-RAD2 passes.")
    return withwall, nowall


# ---- section 8: cost with the frozen estimator --------------------------------------------------------------
NEW_ROWS = [  # ref, mpn, mfr, block, package, p10, src10, p100, src100, stock
    ("U110", "A121-001-T&R", "Acconeer", "60 GHz radar sensor (chin tab B17)", "fcCSP 5.2x5.5", 11.66, "mouser", 9.70,
     "mouser", "Mouser 24,427; Digi-Key 16,151 (2026-12-13)"),
    ("U111", "STM32L431CBU6", "ST", "radar companion MCU (RSS)", "UFQFPN48", 5.16, "newark", 4.21, "newark",
     "Newark 24,774; Avnet 1,544 (2026-12-13)"),
    ("U112", "TLV75518PDBVR", "TI", "radar island LDO 1.8 V", "SOT-23-5", 0.373, "mouser", 0.29, "mouser",
     "Mouser 7,122 (2026-12-13)"),
    ("U113", "TCA9803DGKR", "TI", "I2C level translator, island isolation", "VSSOP-8", 0.938, "digikey", 0.751,
     "digikey", "Digi-Key 5,427 (2026-12-13)"),
    ("U114", "SN74LVC1T45DBVR", "TI", "RADAR_WAKE translator", "SOT-23-6", 0.082, "jlc", 0.066, "jlc",
     "LCSC C7843 175k (2026-12-13)"),
    ("U115", "TPS3808G01DBVR", "TI", "radar hold-off timer (RADAR_ARM)", "SOT-23-6", 1.74, "mouser", 1.25, "mouser",
     "Mouser 16,212 (Octopart 2026-12-13; price breaks to verify)"),
    ("Y110", "ECS-240-8-36-RWN-TR", "ECS", "A121 24 MHz crystal (ECX-2236)", "2.5x2.0x0.5", 0.421, "mouser", 0.381,
     "mouser", "Mouser 1,654; Verical 16,000 (2026-12-13)"),
    ("MISC30", "~24 passives (decaps, CT 470 nF, pulls, R118 0.2 ohm tab link)", "various", "radar passives", "-",
     0.40, "est", 0.25, "est", "-"),
    ("MISC31", "Laird Eccosorb JCS-Next 1.5 mm -SA (ABS-P), ordering code by quote", "Laird",
     "60 GHz absorber, plate pocket", "die-cut", 2.00, "est", 1.00, "est", "quote needed"),
]
SMT_ADD = 50 + 49 + 5 + 8 + 6 + 6 + 6 + 4 + 24 * 2   # A121 balls, QFN48+EP, LDO, TCA, 1T45, TPS3808, 1G11, Y, passives
THT_SUB = 3            # PIR leads
SHEET_USD = 250.0      # E: one 305 x 305 mm JCS-Next sheet (no price published; quote needed)


def _load_bt():
    p = os.path.join(HERE, "..", "bom", "tools", "bom_totals.py")
    spec = importlib.util.spec_from_file_location("bom_totals", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def allin(bt, rows, v, smt_joints, tht_joints):
    out = {}
    n_ext = bt.unique_extended(rows, v)
    smt = bt.SMT_JOINT * smt_joints
    tht = bt.THT_JOINT * tht_joints
    for qty in bt.QTYS:
        fab = bt.FAB[qty]
        order_level = sum(fab.values()) + bt.EXT_PART_FEE * n_ext + bt.GLOBAL_SOURCING_ORDER[qty]
        if qty in (1, 2):
            parts, _ = bt.parts_cost_small(rows, v, qty)
            parts_att = parts / qty
            fab_unit = (order_level + (smt + tht) * bt.QTY1_ASSEMBLED_MIN) / qty
        else:
            col, src = ("p10_usd", "src10") if qty == 10 else ("p100_usd", "src100")
            parts, _ = bt.parts_cost(rows, v, col, src)
            parts_att = parts * (1 + bt.ATTRITION)
            fab_unit = order_level / qty + smt + tht
        out[qty] = parts_att + fab_unit + bt.ALL_IN["enclosure_print"][qty] + bt.ALL_IN["low_limit_thermostat"][qty]
    return out, n_ext


def section8():
    print("\n## 8. Cost with the frozen estimator (bom_totals.py on a patched copy of bom-v0.csv, variant E)\n")
    bt = _load_bt()
    rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    e_smt = bt.SMT_JOINTS_PER_UNIT["e"]
    base, n0 = allin(bt, rows, "e", e_smt, bt.THT_JOINTS_PER_UNIT)
    patched = [dict(r) for r in rows if r["ref"] != "U36"]
    for r in patched:
        if r["mpn"] == "SN74LVC1G11DBVR":
            r["qty"] = str(int(r["qty"]) + 1)        # U116 joins the existing AND3 line
            r["ref"] = r["ref"] + ",U116"
    tmpl = {k: "" for k in rows[0].keys()}
    for ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, stock in NEW_ROWS:
        r = dict(tmpl)
        r.update({"line": "CR3", "ref": ref, "qty": "1", "variant": "all", "block": blk, "mfr": mfr, "mpn": mpn,
                  "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100),
                  "src100": s100})
        patched.append(r)
    new, n1 = allin(bt, patched, "e", e_smt + SMT_ADD, bt.THT_JOINTS_PER_UNIT - THT_SUB)
    print(f"Removed U36 (EKMB1207112, p10 19.34 / p100 12.69); added {len(NEW_ROWS)} rows and U116 into the existing "
          f"SN74LVC1G11 line; SMT joints e {e_smt} -> {e_smt + SMT_ADD}; THT {bt.THT_JOINTS_PER_UNIT} -> "
          f"{bt.THT_JOINTS_PER_UNIT - THT_SUB}; unique extended parts {n0} -> {n1}. Same code path as bom_totals.py "
          "(p10 x 1.15 on the 2-board minimum at qty 1/2; p10/p100 x 1.05 at qty 10/100).\n")
    print("| Qty | Baseline all-in (a171309) | CR-3 all-in | **Delta / unit** | + absorber sheet scenario (E) |\n"
          "|---|---|---|---|---|")
    d = {}
    for q in bt.QTYS:
        d[q] = new[q] - base[q]
        sheet = SHEET_USD / q if q <= 10 else SHEET_USD * math.ceil(q / 100) / q
        print(f"| {q} | {base[q]:.2f} | {new[q]:.2f} | **{d[q]:+.2f}** | {d[q] + sheet:+.2f} (one sheet ${SHEET_USD:.0f} "
              f"per build) |")
    print("\nThe absorber has no published price; the model line is $2.00 / $1.00 [E] and the sheet scenario adds one "
          "305 x 305 mm sheet per build. Distributor snapshots are not procurement approval.")
    return base, d


def main():
    print("# cr3_radar.py output (CR-3 radar-only proposal, issue #8, revision 2)\n")
    print("Generated by `hardware/power/cr3_radar.py`. C = cited, E = estimate, A = assumption. Proposal only; "
          "the frozen contract v0.8m-r3 is unchanged.\n")
    dark, awake, tab = section1()
    p_pk, tot = section2()
    v_rl, t_slew = section3()
    e_fw, e_hw = section4()
    t_min, t_max = section5()
    lr, d1, d1n, d1x = section6()
    fb, fbn = section7(lr)
    base, d = section8()
    print("\n## Summary keys\n")
    print(f"- CR3-DARK-MW = {mw(dark) * 1e3:.2f}")
    print(f"- CR3-AWAKE-MW = {mw(awake) * 1e3:.2f}")
    print(f"- CR3-TAB-MW = {tab * 1e3:.2f}")
    print(f"- CR3-PEAK-W = {mw(PEAK_MA):.3f}")
    print(f"- CR3-REST-PEAK-W = {tot:.3f}")
    print(f"- CR3-HOLDOFF-S = {t_min:.2f}")
    print(f"- CR3-L5-SLEW-S = {t_slew:.2f}")
    print(f"- CR3-ACFAIL-MJ = {e_fw * 1e3:.2f} / {e_hw * 1e3:.2f}")
    print(f"- CR3-LR-DB = {lr:.1f}")
    print(f"- CR3-FB-DB = {fb:.1f}")
    print(f"- CR3-FB-NOWALL-DB = {fbn:.1f}")
    print(f"- CR3-D1-MM = {d1:.2f} ({d1n:.2f}-{d1x:.2f})")
    print(f"- CR3-DELTA = {d[1]:+.2f} / {d[2]:+.2f} / {d[10]:+.2f} / {d[100]:+.2f}")
    print(f"- CR3-BASE = {base[1]:.2f} / {base[2]:.2f} / {base[10]:.2f} / {base[100]:.2f}")


if __name__ == "__main__":
    main()
