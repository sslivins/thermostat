#!/usr/bin/env python3
"""CR-3 (issue #8): radar-only occupancy (Acconeer A121 chip-down + STM32L431 companion), PIR removed.

Proposal arithmetic for docs/cr3-radar.md (apply r2: review #8 7678888921, section 2 line VA per screen state with\nfirstsec.py's load model, replacing the withdrawn REST + peak <= 1.232 W argument; revision 7: review #8 7678333052, RAD4-S6 fixture, doc only; revision 6: review #8 7678268007 findings 1-2; revision 5: review #8 7678173464 findings 1-2; revision 4: review #8 7678063186 findings 1-2; revision 3: review #8
7677798275 findings 1-2, on top of revision 2:
review #8 7677305751 findings 1-6 and the Q-R7 radome items of #8 7677380768 / 7677389116). Approved (#8 7678378510) and applied as contract v0.9.
Tags: C = cited (source in the comment), E = estimate (bench on first boards), A = assumption.

Sections:
1. Realisable frame schedule and state power (per-frame charge bounds, not preset sums).
2. Sliding 200 ms VA window, first second (hardware hold-off), short dropouts.
3. L5 entry with the radar quiescent; DU6 accounting.
4. AC fail (Q-R9): bulk decay from the crest, MODE time per path, transfer headroom, radar exposure, cell debit.
5. Hold-off timer (TPS3808) and the enable latch (U117).
6. Radome W1F (flush half-wave window, d1 outside the guideline band): slab reflection, worst-phase loss,
   d1 stack-up with the A121 height tolerance, aperture cone with the E-plane vertical.
7. Front/back budget for screen wake, with-wall and no-wall limits.
8. Cost: the frozen estimator (hardware/bom/tools/bom_totals.py): a171309 baseline vs the applied v0.9 BOM, with self-checks.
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
T_PFB = 63e-3          # s, last qualifying peak to RUN_ON_AC low, worst (PFB path, ACS stuck; parts §18.2)
T_LOWPK = 22.08e-3     # s, last qualifying peak to AC_OK low (LOWPK, normal path; contract HU12)
T_FW_DROP = 22e-3      # s, ruled firmware RADAR_EN drop after AC_FAIL (Q-R5); defence in depth, not credited
T_OFF_HW = 1e-3        # s, enable-low to island-off allowance (P-RAD4 limit; TLV755P turn-off not specified)
# Q-R9 bulk / transfer model (revision 3)
SQ2 = math.sqrt(2.0)
ETA_BUCK = 0.80        # LMR38020 efficiency used by envelope.py (E)
C_MIN, C_MAX, C_EOL = 264e-6, 396e-6, 211e-6   # F, EEU-FR1J331 330 uF +-20 %; EOL -36 % sensitivity (E)
P_VSYS_MAX = 2.019     # W, V_SYS coincident max (REST awake + TX 21 dBm continuous; buffer.out.md) [E]
P_CHG = 0.180          # W, TPS61094 cell charging (buffer.py HOLDCHG) [B]
I_BACKSTOP = 0.392     # A, U90 TPS2553 backstop at RILIM 76.8 k (throttle failed)
VBUCK_MAX, VBUCK_MIN = 3.509, 3.391
R_HS_MAX = 0.61        # ohm, LMR38020 high side 303 mohm typ x 2 (SNVSC40E §7.5, no max published) [E]
R_L1 = 0.05            # ohm, inductor DCR bound [E]
R_TOT = 0.02           # ohm, R_TOT sense (frozen)
D_MAX = 0.96           # LMR38020 duty with t_OFF-MIN 300 ns at the 133 kHz foldback (SNVSC40E §8.3.6) [E]
V_FLOOR = 6.0          # V, bus floor for VBUCK regulation (dropout ~4.5 V; covers a Gate 2b EN-UVLO up to 6 V) [A]
V_PF_LO = 13.10 * 0.99 # V, latest PF trip: 13.5 V -3 % less 1 % TLV7034 hysteresis/offset [E]
T_PF_DLY = 0.1e-3      # s, PF comparator 3 us (SLVSE13J) + input RC <= 100 us [A] + LVC gates
T_REQ = 1.0e-3         # s, required bus headroom after MODE for the TPS61094 mode change [A]; P-BUF5 measures
P_PRE_LO = 2.021 + 0.176 + 0.311   # W rail, low-V0 pre-loss load: REST awake + TX + HOLDCHG + radar peak
P_PRE_HI = 0.357 + 0.311           # W rail, high-V0 pre-loss load: dark + radar peak
C_TEST = 220e-6        # F, smallest P-BUF5 test part allowed in BUF5-R1
V_MEAS_UNC = 0.10      # V, scope + probe uncertainty on a 13 V bus reading (0.75 %) [A]
# Firmware ACK deadline (revision 4)
T_COMP_ACK = 0.20      # s, island power-up to companion I2C slave ACK at 0x52 (FW-COMP requirement) [A]
T_ACK_MARGIN = 0.05    # s, one 50 ms poll interval
T_REC_LOW = 10e-3      # s, RADAR_EN low time per recovery (lead, #8 7678173464); >> U117/LDO response
N_REC_HR = 3           # recoveries per rolling hour before RADAR_FAULT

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


def va_runs(cases):
    """Line VA with the radar island added to firstsec.py's load model (same bridge, set point, bursts, PFB burden).

    Each case replaces firstsec's non-throttled base (rework.REST_MAX) with the state's REST plus the radar window
    average, at C x1.2, R_S x0.95, F1 0, every supply corner and 8 phases, cold start. 'norm' = throttle working;
    'fault' = the in-scope UI-branch single fault (branch at TPS2553 I_OS max, firstsec section 2). The from-1 s value
    is steady state, so it is the same for any return event."""
    import sys
    from multiprocessing import Pool
    sys.path.insert(0, HERE)
    import firstsec as FS
    import rework as RW
    r0 = RW.REST_MAX
    res = []
    for name, rest, rad in cases:
        out = {}
        for mode in ("norm", "fault"):
            RW.REST_MAX = rest + rad
            jobs = [(v, s, 1.2, 0.95, 0.0, ph, None, mode) for (v, s) in RW.SUP for ph in range(8)]
            with Pool() as p:
                rows = p.map(FS.run, jobs, chunksize=4)
            out[mode] = (max(r[8] for r in rows), max(r[10] for r in rows))
        RW.REST_MAX = r0
        res.append((name, rest, rad, out))
    return res


def section2():
    print("\n## 2. Sliding 200 ms VA window, first second, short dropouts\n")
    import sys
    sys.path.insert(0, HERE)
    import firstsec as FS   # first: it sets PCAP = 1.30 W (L1) before rework is imported
    import buffer as BF
    import rework as RW
    assert abs(RW.P_CAP - 1.30) < 1e-9, RW.P_CAP
    p_pk = mw(PEAK_MA)
    rest_dark = BF.REST_DARK + BF.L["HOLDCHG"][0]
    brx = RW.REST_MAX - RW.TXAVG + RW.RX
    # AWAKE schedule: frames 1 s apart, so a 200 ms window holds at most one frame + hibernate exit, plus the idle terms
    q_aw = q_frame("Medium nominal") + PEAK_MA * T_HIB
    aw_win = mw(q_aw / 0.2 + I_HIB_A121 + I_MCU_STOP + I_STATIC)
    print(f"- The island taps VBUCK on the **sensed side of R90** (after R_TOT, with the TPS61094 input), so the "
          f"throttle sees it, but it is **not** throttled: the throttle only starves the UI branch. Any 200 ms window's "
          f"radar energy is <= the peak power x 0.2 s, whatever the schedule: window average <= **{p_pk:.3f} W** "
          f"({PEAK_MA:.1f} mA x {V_IN} V). The AWAKE schedule (one frame per second, hibernate between) is bounded per "
          f"window by one frame + hibernate exit + idle: **{aw_win * 1e3:.1f} mW**.")
    print(f"- **Correction (apply r2, #8 7678888921 finding 1 follow-up):** the earlier argument 'REST max {REST_MAX} W + "
          f"radar {p_pk:.3f} W = {REST_MAX + p_pk:.3f} W <= {SET_CONT} W' left out the continuous-RX awake load that sets "
          f"the 3.176 VA line-cap result (firstsec/rework BRX: REST_MAX - TXAVG + RX = **{brx:.3f} W**, already at the "
          "set point). It is withdrawn. The radar is checked instead per screen state with firstsec.py's own load model "
          "(table below): DARK has no panel load, AWAKE runs the hibernating schedule.")
    cases = [("Baseline: REST_MAX (panel on), no radar (frozen Gate 2a state)", RW.REST_MAX, 0.0),
             ("AWAKE: REST_MAX (panel on, hold-up recharge) + radar AWAKE window", RW.REST_MAX, aw_win),
             ("DARK: REST_DARK + hold-up recharge (panel off) + radar at peak", rest_dark, p_pk),
             ("Overlap: panel on + radar at peak (forbidden by FW-RADAR-VA)", RW.REST_MAX, p_pk)]
    res = va_runs(cases)
    print("\n**Single-fault load corrected (apply r3, reviewer #8 7679269420 finding 1).** firstsec.py's fault line "
          "omitted continuous RX between bursts and subtracted the TX average twice in a burst; rework.py case G "
          "omitted RX. Both now carry REST_MAX - TXAVG + P_OS + (RX between bursts, TXB in a burst). The fault columns "
          "below use the corrected load.\n")
    print("| Case | REST W | radar W | Normal first s / from 1 s VA | Single fault first s / from 1 s VA | Normal 16 / 3.25 | Fault 17 / 5.1 |")
    print("|---|---|---|---|---|---|---|")
    va = {}
    for name, rest, rad, out in res:
        (n1, n2), (f1, f2) = out["norm"], out["fault"]
        nok = n1 <= 16.0 and n2 <= 3.25
        fok = f1 <= 17.0 and f2 <= 5.1
        va[name.split(":")[0]] = (n1, n2, f1, f2, nok, fok)
        print(f"| {name} | {rest:.3f} | {rad:.4f} | {n1:.2f} / **{n2:.3f}** | {f1:.2f} / **{f2:.3f}** | "
              f"{'ok' if nok else '**exceeds** (not a legal state)'} | {'ok' if fok else '**EXCEEDS**'} |")
    fb = va["Baseline"][3]
    fmax = max(va[k][3] for k in ("AWAKE", "DARK"))
    print("\n- First-second columns assume the radar runs from the event; it is held off in hardware (below), so they "
          "are bounds. The from-1 s columns are steady state.")
    print(f"- **Single fault from 1 s is NOT closed.** With the corrected load the in-scope UI-branch fault gives "
          f"**{fb:.3f} VA with no radar** (the frozen Gate 2a state; was reported 4.996) and up to **{fmax:.3f} VA** with "
          f"the radar (AWAKE), against 5.1 VA: shortfall **{fmax - 5.1:.3f} VA**, of which **{fb - 5.1:.3f} VA predates "
          f"CR-3** and {fmax - fb:.3f} VA is the radar. Neither FW-RADAR-VA nor any radar gating can close it. No "
          "enforceable exclusion exists in the current design: the S31 has no measurement of the branch or buck current "
          "and Wi-Fi RX is not hardware-gated, so 'RX cannot coincide with the fault' would be an assumption. Returned "
          "to the lead as hold **H-VA-FAULT** with the options in section 2b; nothing is applied.")
    print(f"- **FW-RADAR-VA (firmware invariant, apply r3):** the panel/UI load is never on while the island can run "
          "anything above the AWAKE window. The panel load may rise only with (i) RADAR_EN read back low for >= 1 ms "
          "(the LDO input current stops with EN_LDO; island off), or (ii) a fresh AWAKE-applied ACK carrying the "
          "current companion boot count and the sequence number of the S31's latest command. A companion reset, a boot "
          "count change, a NACK or an ACK older than the latest command invalidates (ii). The companion boots in IDLE "
          "(A121 off/hibernated, no frames) and enters DARK only on an explicit command, which the S31 sends only "
          "with the panel load off for >= 20 ms. P-CAP4-R / P-CAP3-R and RAD-VA1..VA5 test it. The overlap row shows why: "
          f"{va['Overlap'][1]:.3f} / {va['Overlap'][3]:.3f} VA.")
    print("- Radar current steps (<= 88 mA) are smaller than the S31 TX steps (<= 340 mA) the line-cap model already "
          "carries through the same loop; P-CAP4 measures the loop.")
    m_va = 3.25 - 3.176
    t_loop = m_va / K_VA * 0.2 / p_pk
    print(f"- Loop-latency bound: a full radar step that the throttle has not yet absorbed adds <= dP x t_loop / 0.2 s "
          f"to one window. With the {m_va:.3f} VA line-cap margin ({m_va / K_VA * 1e3:.1f} mW at {K_VA} VA/W) the throttle "
          f"must settle within **t_loop <= {t_loop * 1e3:.0f} ms** of a radar step (P-CAP4-R measures it with the radar "
          "schedule running).")
    hold_va = p_pk * K_VA
    print(f"- First second: the radar at peak would add {hold_va:.2f} VA (k {K_VA} VA/W) that the first-second envelope "
          "does not carry, so the island is held off in hardware (TPS3808 hold-off, section 5) until >= 1.24 s after "
          "RUN_ON_AC rises, and by the U90_EN term (reset default = shed).")
    dw, dwf = 14.23, 15.37   # firstsec.out.md: worst modelled dropout return (500-5000 ms), normal / single fault (VA; r3 corrected fault load)
    print(f"- Dropouts shorter than the RUN_ON_AC drop (< 63 ms) can leave the radar running into the return. "
          f"firstsec.py does not model sub-300 ms dropouts; bound used here: the worst modelled dropout return "
          f"({dw} VA; single fault {dwf} VA, firstsec.out.md) + {hold_va:.2f} VA radar at peak for the whole window = "
          f"**{dw + hold_va:.2f} VA <= 16 VA** ({dwf + hold_va:.2f} <= 17 VA single fault). Adding sub-63 ms dropouts "
          "with the radar load to firstsec.py is a Gate 2b schematic item (Q-R11 ruling, hold H-CR3-FS).")
    return p_pk, va

def section2b():
    """H-VA-FAULT options (apply r3): numbers for the lead; nothing here is applied to the design."""
    import sys
    from multiprocessing import Pool
    sys.path.insert(0, HERE)
    import firstsec as FS
    import buffer as BF
    import rework as RW
    print("\n## 2b. H-VA-FAULT: single-fault shortfall and options (for the lead; not applied)\n")
    q_aw = q_frame("Medium nominal") + PEAK_MA * T_HIB
    aw_win = mw(q_aw / 0.2 + I_HIB_A121 + I_MCU_STOP + I_STATIC)
    r0, p0 = RW.REST_MAX, RW.P_OS
    i_need13 = RW.P_CAP / BF.VBUCK_MAX - 0.5 * BF.REST_DARK / BF.VBUCK_MAX
    ios_min0 = BF.ios(76.8 * 1.01)[0] / 1000
    print(f"- Normal-operation branch need at the L1 set point {RW.P_CAP:.2f} W (buffer.py rule: I_CAP,max - 0.5 x dark "
          f"rest current): **{i_need13 * 1e3:.0f} mA**, against the RILIM 76.8 k I_OS min **{ios_min0 * 1e3:.0f} mA** "
          "(sized at 1.232 W). **Pre-existing:** at 1.30 W the backstop can limit the branch in normal operation at the "
          "low TPS2553 corner [E]. Reported, not changed.")
    print("\n| Option O1: RILIM (E96) | I_OS min / max mA | Fault from 1 s VA, AWAKE + radar | <= 5.1? | Backstop acts in normal operation? |")
    print("|---|---|---|---|---|")
    first_ok = None
    for rk in (76.8, 88.7, 97.6, 102, 107, 113):
        imin, imax = BF.ios(rk * 1.01)[0] / 1000, BF.ios(rk * 0.99)[2] / 1000
        RW.REST_MAX = r0 + aw_win
        RW.P_OS = imax * BF.VBUCK_MAX
        jobs = [(v, s, 1.2, 0.95, 0.0, ph, None, "fault") for (v, s) in RW.SUP for ph in range(8)]
        with Pool() as p:
            f2 = max(r[10] for r in p.map(FS.run, jobs, chunksize=4))
        ok = f2 <= 5.1
        if ok and first_ok is None:
            first_ok = (rk, imin, imax, f2)
        print(f"| {rk} k | {imin * 1e3:.0f} / {imax * 1e3:.0f} | {f2:.3f} | {'yes' if ok else 'no'} | "
              f"{'yes (min < ' + f'{i_need13 * 1e3:.0f} mA need)' if imin < i_need13 else 'no'} |")
    RW.REST_MAX, RW.P_OS = r0, p0
    # O2: independent averaged over-current trip on total buck current into SHED
    v_hi = BF.VBUCK_MAX
    i_norm = RW.P_CAP / v_hi * (1 + 0.05)                     # throttle top + tolerance allowance [E]
    i_base = (RW.REST_MAX - RW.TXAVG + RW.RX) / BF.VBUCK_MIN
    i_tx = (RW.REST_MAX - RW.TXAVG + RW.TXB) / BF.VBUCK_MIN   # 10 ms burst, before the throttle acts
    i_fault = (RW.REST_MAX - RW.TXAVG + RW.RX + p0 + aw_win) / v_hi
    tau, i_trip = 0.030, 0.52
    i_tx_f = i_norm + (i_tx - i_norm) * (1 - math.exp(-0.010 / tau))
    t_trip = -tau * math.log(1 - (i_trip - i_norm) / (i_fault - i_norm))
    f_on, n_on = 5.737, 3.25
    t_mix = 0.2 * (5.1 ** 2 - n_on ** 2) / (f_on ** 2 - n_on ** 2)
    print(f"\n- **Option O2 (recommended to the lead) [E]:** an independent averaged over-current trip on the total buck "
          f"current at R90 (own comparator, not through the OPA388; RC tau {tau * 1e3:.0f} ms) that sets SHED through the "
          f"existing LL_SHED path, so a shorted Q90 / open loop removes the branch. Normal average <= {i_norm * 1e3:.0f} mA; "
          f"a 10 ms TX burst ({i_tx * 1e3:.0f} mA) lifts the filtered value to {i_tx_f * 1e3:.0f} mA; fault "
          f"{i_fault * 1e3:.0f} mA. Trip **{i_trip * 1e3:.0f} mA**: fault trip in **{t_trip * 1e3:.0f} ms**; a window "
          f"stays <= 5.1 VA if the fault lasts <= {t_mix * 1e3:.0f} ms of it. After the trip the load is the non-branch "
          "rest (normal rows). Each DU8 re-arm re-trips within the same time. Tolerance stack, sense headroom and "
          "comparator choice are Gate 2b schematic items. About one comparator, an RC and 3 resistors.")
    print("- **Option O3:** a lead re-ruling of the in-scope fault limit (5.1 VA) to >= the corrected value plus margin. "
          "Not an electronics decision.")
    print("- Radar-only measures (FW-RADAR-VA, radar off on fault) remove at most the 0.025 VA radar share; they "
          "cannot close the no-radar baseline.")
    return {"CR3-VA-O1-RILIM": (f"{first_ok[0]} k ({first_ok[1] * 1e3:.0f}/{first_ok[2] * 1e3:.0f} mA, "
                                f"{first_ok[3]:.3f} VA)" if first_ok else "none"),
            "CR3-VA-O2-TRIP-MS": f"{t_trip * 1e3:.0f}",
            "CR3-BRANCH-NEED-MA": f"{i_need13 * 1e3:.0f} / {ios_min0 * 1e3:.0f}"}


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
    print("- In hardware, LDO EN = RADAR_EN AND RADAR_ARM AND RADAR_LATCH, where RADAR_LATCH is U117 (SN74LVC1G74, "
          "D = PRE = 1, CLK = RADAR_EN, CLR = BRANCH_ON). Any LL_SHED or AC loss (BRANCH_ON low) clears the latch and "
          "turns the island off; when DU8 clears SHED there is no clock edge, so a stuck-high RADAR_EN keeps the "
          "island **off**. Only a fresh firmware low -> high edge (with BRANCH_ON high) re-arms it.")
    print("- **DU6:** nominal direct debit **0 J** (island on VBUCK, off before L5). Fault/transition: <= 1 radar-"
          "caused LL_SHED **per deliberate RADAR_EN edge**, and **zero** further sheds from a stuck-high RADAR_EN "
          "(the latch stays clear through DU8 recovery). FW-RADAR-L5 forbids an edge after a radar-attributed shed "
          "in an L5 session, so the session total is <= 1, counted inside the DU6 shed budget (7 worst-case / 17 "
          "clean-recovery sheds); after it the radar is off, so DU8 retries carry no radar term. P-QB4 adds the "
          "stuck-high case.")
    return v_rl, t_slew


def crest_v0(vrms, rsrc, c, rs, p_rail, f=60.0, n=4000, vd=0.8, on_v=5.0):
    """Bus voltage at a source crest in steady state (envelope.py bridge model, same equations): 2 x 0.8 V diodes,
    R_S + source resistance, constant-power load P / ETA above the buck UVLO. The cap value at the crest is below
    the end-of-pulse maximum, so it is a conservative start for the decay."""
    w = 2 * math.pi * f
    dt = 1 / (f * n)
    r = rs + rsrc
    pin = p_rail / ETA_BUCK
    vc = SQ2 * vrms - 2 * vd - 1.0
    steps = 40 * n + n // 4               # 40 cycles, then a quarter cycle to the crest
    for k in range(steps):
        vs = SQ2 * vrms * math.sin(w * k * dt)
        i = max(0.0, (abs(vs) - 2 * vd - vc) / r)
        il = pin / vc if vc > on_v else 0.0
        vc += (i - il) * dt / c
    return vc


def t_to(v0, v1, c, p_bulk):
    """Time for a constant-power bulk load p_bulk (W) to take C from v0 down to v1."""
    return max(0.0, 0.5 * c * (v0 * v0 - v1 * v1) / p_bulk)


def section4():
    print("\n## 4. AC fail: bulk, transfer and hold-up reserve (Q-R9)\n")
    p_rad = PEAK_MA * 1e-3 * V_IN
    p_br = I_BACKSTOP * VBUCK_MAX
    p_rail = P_VSYS_MAX + P_CHG + p_br + p_rad          # W at the buck output, every term at its bound
    p_bulk = p_rail / ETA_BUCK
    i_out = p_rail / VBUCK_MIN
    v_drop = (VBUCK_MAX + i_out * (R_HS_MAX + R_L1 + R_TOT)) / D_MAX
    print("**Timing origin: the last qualifying peak** (LOWPK and PFB are both specified from it; the loss itself is "
          "0-8.3 ms later, and with no recharge after that peak the bus trajectory does not depend on where in the "
          "half-cycle the loss falls). The bus starts at its **crest** value (below the end-of-pulse maximum).\n")
    print("| Term | Value | Source |\n|---|---|---|")
    for n, v, s in (
            ("V_SYS coincident load (REST awake, TX 21 dBm continuous)", f"{P_VSYS_MAX:.3f} W", "buffer.out.md row 127 [E]"),
            ("Hold-up recharge (TPS61094 charging)", f"{P_CHG:.3f} W", "buffer.py HOLDCHG [B]"),
            ("UI branch at the TPS2553 backstop (throttle failed)", f"{I_BACKSTOP} A x {VBUCK_MAX} V = {p_br:.3f} W",
             "buffer.out.md (RILIM 76.8 k) [B]"),
            ("Radar island at peak (RADAR_EN stuck high)", f"{p_rad:.3f} W", "section 1 [C/E]"),
            ("**Bulk draw, all coincident** (eta 0.80)", f"**{p_bulk:.3f} W**", "envelope.py eta [E]"),
            ("Buck dropout V_IN at that load", f"({VBUCK_MAX} + {i_out:.3f} A x ({R_HS_MAX} + {R_L1} + {R_TOT}) ohm) / "
             f"{D_MAX:.3f} = {v_drop:.2f} V", "SNVSC40E §7.5 R_DS-ON-HS 303 mohm typ x 2 [E]; t_OFF-MIN 300 ns, "
             "f foldback 133 kHz (§8.3.6); V_IN once operating 3.8 V max"),
            ("**Regulation floor used**", f"**{V_FLOOR:.1f} V**", "A: covers the dropout, input ripple and a "
             "Gate 2b EN-UVLO divider up to 6 V"),
            ("PF trip, latest", f"13.10 V x 0.99 = **{V_PF_LO:.2f} V**", "PF 13.5 V +-3 % (power-arch §5); 1 % for "
             "TLV7034 hysteresis and offset [E]"),
            ("PF to MODE", f"{T_PF_DLY * 1e3:.1f} ms", "TLV7034 3 us typ (SLVSE13J) + an input RC up to 100 us [A]; "
             "LVC gates ns"),
            ("Transfer requirement", f"headroom >= **{T_REQ * 1e3:.1f} ms** at the full bulk draw after MODE",
             "A: TPS61094 forced-buck to auto change (SLVSFH6C §7.1, no time given) + margin; P-BUF5 measures"),
            ("Paths, MODE = NOT RUN_ON_AC", f"normal loss LOWPK <= {T_LOWPK * 1e3:.2f} ms; ACS stuck PFB <= "
             f"{T_PFB * 1e3:.0f} ms; PF whenever the bus reaches it", "contract HU12, parts §17.3 / §18.2")):
        print(f"| {n} | {v} | {s} |")
    print("\nThe firmware RADAR_EN drop (FW-RADAR-ACF) is **not credited**: in a normal loss RUN_ON_AC (LOWPK) already "
          "clears the latch at <= 22.08 ms, and with the ACS stuck the firmware's loss sources (AC_FAIL = PF, the "
          "PFB_OK read, the TS cross-check) are no earlier than the hardware edge. The radar exposure is the hardware "
          "path in every case: MODE time + the 1 ms P-RAD4 turn-off allowance.\n")
    print("| Corner (VAC, source, C_bulk, pre-loss rail) | Path | V_bus at origin | MODE at | by | V_bus at MODE | "
          "Radar pre-off | Branch pre-MODE | Total bulk pre-MODE | Headroom MODE -> floor | Transfer |\n"
          "|---|---|---|---|---|---|---|---|---|---|---|")
    worst_h, worst_vm = 1e9, 1e9
    trig = {}                              # trigger -> [worst time to MODE from its own origin, min V_MODE, min headroom]
    e_n = p_rad * (T_LOWPK + T_OFF_HW)     # path bounds: independent of the load and the line
    e_s = p_rad * (T_PFB + T_OFF_HW)
    corners = [(17.5, 5.0), (24.0, 0.5), (33.0, 0.5)]
    pre = (("hi", P_PRE_HI), ("lo", P_PRE_LO))
    for vrms, rsrc in corners:
        for c, cl in ((C_MIN, "264 uF (-20 %)"), (C_MAX, "396 uF (+20 %)")):
            for pl, pp in pre:
                v0 = crest_v0(vrms, rsrc, c, 8.2 * 1.05, pp)
                t_pf = t_to(v0, V_PF_LO, c, p_bulk) + T_PF_DLY
                for path, tp in (("normal (LOWPK)", T_LOWPK), ("ACS stuck (PFB)", T_PFB)):
                    if v0 <= V_PF_LO:
                        tm, by = 0.0, "PF (pre-loss)"
                    elif tp <= t_pf:
                        tm, by = tp, "LOWPK" if tp == T_LOWPK else "PFB"
                    else:
                        tm, by = t_pf, "PF"
                    vm = math.sqrt(max(0.0, v0 * v0 - 2 * p_bulk * tm / c))
                    head = t_to(vm, V_FLOOR, c, p_bulk)
                    er = p_rad * (tm + T_OFF_HW)
                    eb = p_br * tm
                    etot = p_bulk * tm
                    worst_h = min(worst_h, head)
                    worst_vm = min(worst_vm, vm)
                    t_own = T_PF_DLY if by == "PF" else tm   # PF: V_bus PF-trip crossing -> MODE (RC + comparator + gates); LOWPK / PFB: last qualifying peak -> MODE
                    w = trig.setdefault(by, [0.0, 1e9, 1e9])
                    trig[by] = [max(w[0], t_own), min(w[1], vm), min(w[2], head)]
                    if True:
                        print(f"| {vrms} VAC, {rsrc} ohm, {cl}, {pl} {pp:.3f} W | {path} | {v0:.2f} V | "
                              f"{tm * 1e3:.2f} ms | {by} | {vm:.2f} V | {er * 1e3:.2f} mJ | {eb * 1e3:.1f} mJ | "
                              f"{etot * 1e3:.0f} mJ | {head * 1e3:.2f} ms | {'ok' if head >= T_REQ else '**FAIL**'} |")
    c_req = 2 * p_bulk * T_REQ / (V_PF_LO ** 2 - V_FLOOR ** 2)
    h_eol = t_to(V_PF_LO, V_FLOOR, C_EOL, p_bulk)
    h_drop = t_to(V_PF_LO, v_drop, C_MIN, p_bulk)
    print(f"\n- **Transfer closes.** Worst headroom from MODE to the {V_FLOOR:.1f} V floor: **{worst_h * 1e3:.2f} ms** "
          f">= {T_REQ * 1e3:.1f} ms (V_bus at MODE >= **{worst_vm:.2f} V**). PF bounds every path, so the headroom "
          f"never falls below 0.5 C (V_PF^2 - V_floor^2) / P = {t_to(V_PF_LO, V_FLOOR, C_MIN, p_bulk) * 1e3:.2f} ms at "
          f"264 uF ({h_drop * 1e3:.2f} ms to the computed {v_drop:.2f} V dropout).")
    print(f"- **Minimum usable C_bulk for the transfer: {c_req * 1e6:.0f} uF** (headroom = {T_REQ * 1e3:.1f} ms at the "
          f"latest PF and the full draw); 264 uF has {C_MIN / c_req:.1f}x; an end-of-life 211 uF (-36 %, E) still has "
          f"{h_eol * 1e3:.2f} ms.")
    v_test = math.sqrt(V_PF_LO ** 2 - 2 * p_bulk * T_PF_DLY / C_TEST)
    v_lim = math.floor((v_test - V_MEAS_UNC) * 100) / 100
    print(f"- **Bench limits (review #8 7678063186 finding 1).** PF trip and V_bus at MODE are different points: the "
          f"PF trip is **>= {V_PF_LO:.2f} V** on V_bus (falling, before propagation); V_bus at MODE is that less the "
          f"decay over PF -> MODE ({T_PF_DLY * 1e3:.1f} ms), **{worst_vm:.2f} V** at 264 uF and {v_test:.2f} V at the "
          f"{C_TEST * 1e6:.0f} uF test part. Less {V_MEAS_UNC:.2f} V measurement uncertainty: bench limit V_bus at "
          f"MODE **>= {v_lim:.2f} V**. The governing criteria stay the measured MODE -> {V_FLOOR:.1f} V headroom "
          f">= {T_REQ * 1e3:.1f} ms, no reset, persist and reserve.")
    print("- While V_bus >= the floor, VBUCK is in its 3.391-3.509 V band and V_SYS >= 3.200 V (rail_e.out.md, R_byp "
          "1.5 x typ) > the 3.137 V supervisor maximum: **no reset before MODE**. After MODE the TPS61094 is in auto "
          "mode: bypass while VIN >= VOUT_REG + 100 mV, boost from BT1 below (SLVSFH6C §7.1), with the bypass and "
          "high-side switches blocking VOUT -> VIN in boost (§7.3.1) [verify at P-BUF5]. Boost output min 3.234 V "
          "> 3.137 V (frozen §14.3); the MODE transient itself is the frozen bench item (P-MODE / P-BUF5).")
    print(f"- **Radar exposure (hardware path, from the last qualifying peak): normal loss <= {e_n * 1e3:.2f} mJ "
          f"({(T_LOWPK + T_OFF_HW) * 1e3:.2f} ms); ACS stuck <= {e_s * 1e3:.2f} mJ ({(T_PFB + T_OFF_HW) * 1e3:.0f} ms), "
          "lower whenever PF comes first.** All of it is bulk energy: before MODE the TPS61094 is in forced buck and "
          "does not discharge BT1, and the island is on VBUCK, which BT1 cannot feed.")
    print(f"- **Hold-up reserve: BT1 debit from the radar = 0 J, conditional on P-BUF5** (no BT1 discharge before "
          "MODE, BUF5-R1/R2; reverse block, BUF5-R3); **the frozen reserve stands (30.6 % at C_eff 7.8 F, "
          "R_path 0.25 ohm; contract cell-ready row).** The frozen BT1 sequence (holdup_e2.py) charges the full stage "
          "load to the cell from AC_FAIL and credits no bulk energy, so a shorter bulk tail changes nothing in it.")
    print("- The rev-2 comparison of 84 mJ + radar against a combined allowance (103.6 mJ in review 7677305751, "
          "104.0 mJ in 7677798275) is **withdrawn**: the pre-MODE draw is bounded physically by the bulk energy above "
          "PF and by the path time, and the outcome that matters (no reset, no cell debit) is shown above.")
    print("\n**Per-trigger transfer limits (review #8 7678173464 finding 1).** The trigger is identified on the trace "
          "as the first of PF, AC_OK (LOWPK) and PFB_OK to fall before RUN_ON_AC. Each trigger has its own timing "
          "limit from its own origin; the transfer criteria (headroom >= 1.0 ms, no reset, persist, reserve) are "
          "common. For PF the timing origin is V_bus crossing the measured PF trip, not the PF_OK edge: PF_OK falling "
          "first only identifies the trigger, and the interval includes the input RC, comparator delay and gates "
          f"(modelled full value {T_PF_DLY * 1e3:.1f} ms; review #8 7678268007 finding 1).\n")
    print("| Trigger | Timing origin | Model worst time to MODE | Model min V_bus at MODE | Model min headroom | "
          "Bench timing limit |\n|---|---|---|---|---|---|")
    org = {"PF": "V_bus crossing the PF trip", "LOWPK": "last qualifying peak", "PFB": "last qualifying peak"}
    lim = {"PF": f"full interval V_bus crossing the PF trip -> MODE <= {T_PF_DLY * 1e3:.1f} ms (input RC + comparator + gates; PF_OK falling first identifies the trigger); PF trip >= {V_PF_LO:.2f} V; V_bus at MODE >= {v_lim:.2f} V",
           "LOWPK": f"peak -> MODE <= {T_LOWPK * 1e3:.2f} ms; V_bus at MODE >= measured PF trip (PF not yet fired)",
           "PFB": f"peak -> MODE <= {T_PFB * 1e3:.2f} ms; V_bus at MODE >= measured PF trip (PF not yet fired)"}
    for k in ("PF", "LOWPK", "PFB"):
        if k in trig:
            t, v, h = trig[k]
            print(f"| {k} | {org[k]} | {t * 1e3:.2f} ms | {v:.2f} V | {h * 1e3:.2f} ms | {lim[k]} |")
    tl = "; ".join(f"{k} {trig[k][0] * 1e3:.2f} ms / {trig[k][1]:.2f} V" for k in ("PF", "LOWPK", "PFB") if k in trig)
    return e_n, e_s, worst_h, c_req, worst_vm, v_lim, tl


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
    print("- **Enable latch U117 SN74LVC1G74DCUR** (SCES794G, 3.3 V +-0.3 V): CLR -> Q low t_pd <= 5.9 ns; "
          "CLR inactive set-up before CLK 1.2 ns; minimum pulse 2.7 ns. Q powers up undefined, but BRANCH_ON's reset "
          "default is low (shed), which clears it before the LDO can be enabled (RADAR_ARM is also low for >= 1 s). "
          "Truth table: CLR low -> Q = 0 regardless of CLK; CLR high and CLK rising -> Q = 1; CLR rising with CLK "
          "already high -> Q stays 0 (no edge).")
    print("- **Brownout:** U117 has no brownout clear (CLR = BRANCH_ON only). Below V_SYS 3.0 V the island is held "
          "off by RADAR_ARM, then for the full hold-off again. If the S31 also resets (V_SYS supervisor 3.10 V +-1.5 %, "
          "above the U115 3.0 V SENSE point), RADAR_EN is low from reset, so the island stays off until a fresh "
          "firmware edge. If the S31 does not reset, Q may still be set and the island resumes after the hold-off on "
          "the existing command. A brownout is therefore not a re-arm guarantee.")
    t_ack = t_max + T_COMP_ACK + T_ACK_MARGIN
    print(f"- **Firmware ACK deadline (review #8 7678063186 finding 2):** no RADAR_ARM read-back exists, so each "
          f"RADAR_EN edge gets max hold-off {t_max:.2f} s + companion I2C-ready {T_COMP_ACK:.2f} s [A, FW-COMP] + "
          f"poll margin {T_ACK_MARGIN:.2f} s = **{t_ack:.2f} s** to the companion ACK at 0x52 (polled every 50 ms; "
          "NACK while off is expected, not a fault). The edge is only made with RUN_ON_AC = 1 read fresh, so the "
          "hold-off started no later than the edge.")
    print(f"- **Bounded recovery (review #8 7678173464 finding 2; replaces per-case brownout handling):** an ACK miss at "
          f"the {t_ack:.2f} s deadline, or a companion boot-count change not caused by a commanded reboot, drives "
          f"RADAR_EN low >= {T_REC_LOW * 1e3:.0f} ms, then a fresh edge with a new {t_ack:.2f} s deadline; at most "
          f"{N_REC_HR} recoveries per rolling hour, then RADAR_FAULT to HA and presence = unknown (control unaffected). "
          "A commanded reboot records the expected boot count (current + 1) first, then a bounded reboot wait: NACKs are "
          f"ignored for <= {t_ack:.2f} s from the command, and recovery triggers only if there is still no ACK at that "
          "deadline or the boot count != expected (review #8 7678268007 finding 2). "
          "The radar is non-safety; the hardware lockouts (hold-off, AC loss, SHED latch) do not depend on this.")
    return t_min, t_max, t_ack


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
SMT_ADD = 50 + 49 + 5 + 8 + 6 + 6 + 6 + 8 + 4 + 24 * 2   # A121 balls, QFN48+EP, LDO, TCA, 1T45, TPS3808, 1G11, 1G74, Y, passives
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


BASE_SMT_E = 660       # v0.8m-r3 constants (a171309), the baseline the CR-3 delta is measured from
BASE_THT = 30
BASE_CSV = os.path.join(HERE, "..", "bom", "history", "bom-v0.8m-r3.csv")   # byte copy of bom-v0.csv at a171309


def patch_baseline(rows):
    """The CR-3 apply as a transform of the a171309 BOM (the review-approved revision-7 arithmetic)."""
    patched = [dict(r) for r in rows if r["ref"] != "U36"]
    for r in patched:
        if r["mpn"] == "SN74LVC1G11DBVR":
            r["qty"] = str(int(r["qty"]) + 1)        # U116 joins the existing AND3 line
            r["ref"] = r["ref"] + ",U116"
        if r["mpn"] == "SN74LVC1G74DCUR":
            r["qty"] = str(int(r["qty"]) + 1)        # U117 (radar enable latch) joins the existing D flip-flop line
            r["ref"] = r["ref"] + ",U117"
    tmpl = {k: "" for k in rows[0].keys()}
    for ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, stock in NEW_ROWS:
        r = dict(tmpl)
        r.update({"line": "CR3", "ref": ref, "qty": "1", "variant": "all", "block": blk, "mfr": mfr, "mpn": mpn,
                  "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100),
                  "src100": s100})
        patched.append(r)
    return patched


def section8():
    print("\n## 8. Cost with the frozen estimator (bom_totals.py; baseline a171309 vs the applied v0.9 BOM, variant E)\n")
    bt = _load_bt()
    base_rows = bt.load(BASE_CSV)
    live_rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    base, n0 = allin(bt, base_rows, "e", BASE_SMT_E, BASE_THT)
    model, nm = allin(bt, patch_baseline(base_rows), "e", BASE_SMT_E + SMT_ADD, BASE_THT - THT_SUB)
    new, n1 = allin(bt, live_rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    # apply self-checks: the live BOM and bom_totals.py constants reproduce the approved patched-copy arithmetic
    live_refs = {r["ref"] for r in live_rows}
    chk = {
        "U36 removed from the live BOM": not any(r["ref"] == "U36" or "EKMB" in r["mpn"] for r in live_rows),
        "all NEW_ROWS refs present in the live BOM": all(x[0] in live_refs for x in NEW_ROWS),
        "U116 on the SN74LVC1G11 line, U117 on the SN74LVC1G74 line": any("U116" in r["ref"] and r["mpn"] == "SN74LVC1G11DBVR"
                                                                         for r in live_rows)
        and any("U117" in r["ref"] and r["mpn"] == "SN74LVC1G74DCUR" for r in live_rows),
        f"bom_totals.py SMT e = {BASE_SMT_E} + {SMT_ADD}": bt.SMT_JOINTS_PER_UNIT["e"] == BASE_SMT_E + SMT_ADD,
        f"bom_totals.py THT = {BASE_THT} - {THT_SUB}": bt.THT_JOINTS_PER_UNIT == BASE_THT - THT_SUB,
        "unique extended parts: live = patched copy": n1 == nm,
        "all-in: live = patched copy (all quantities, 0.005)": all(abs(new[q] - model[q]) < 0.005 for q in bt.QTYS),
    }
    print(f"Removed U36 (EKMB1207112, p10 19.34 / p100 12.69); added {len(NEW_ROWS)} rows, U116 into the existing "
          f"SN74LVC1G11 line and U117 into the SN74LVC1G74 line; SMT joints e {BASE_SMT_E} -> {BASE_SMT_E + SMT_ADD}; THT "
          f"{BASE_THT} -> {BASE_THT - THT_SUB}; unique extended parts {n0} -> {n1}. Same code path as bom_totals.py "
          "(p10 x 1.15 on the 2-board minimum at qty 1/2; p10/p100 x 1.05 at qty 10/100). The baseline is "
          "`hardware/bom/history/bom-v0.8m-r3.csv` (byte copy of bom-v0.csv at a171309).\n")
    print("Apply self-checks (live bom-v0.csv and bom_totals.py against the approved patched-copy arithmetic):\n")
    for k, ok in chk.items():
        print(f"- {k}: **{'PASS' if ok else 'FAIL'}**")
    print(f"- CR3-APPLY-SELFCHECK = {'PASS' if all(chk.values()) else 'FAIL'}\n")
    print("| Qty | Baseline all-in (a171309) | CR-3 all-in (live v0.9 BOM) | **Delta / unit** | + absorber sheet scenario (E) |\n"
          "|---|---|---|---|---|")
    d = {}
    for q in bt.QTYS:
        d[q] = new[q] - base[q]
        sheet = SHEET_USD / q if q <= 10 else SHEET_USD * math.ceil(q / 100) / q
        print(f"| {q} | {base[q]:.2f} | {new[q]:.2f} | **{d[q]:+.2f}** | {d[q] + sheet:+.2f} (one sheet ${SHEET_USD:.0f} "
              f"per build) |")
    print("\nThe absorber has no published price; the model line is $2.00 / $1.00 [E] and the sheet scenario adds one "
          "305 x 305 mm sheet per build. Distributor snapshots are not procurement approval.")
    return base, d, new

def main():
    print("# cr3_radar.py output (CR-3 radar only, issue #8, revision 7, applied as contract v0.9)\n")
    print("Generated by `hardware/power/cr3_radar.py`. C = cited, E = estimate, A = assumption. Approved at revision 7 "
          "(#8 7678378510) and applied as contract v0.9; section 8 measures the delta from the a171309 BOM.\n")
    dark, awake, tab = section1()
    p_pk, va = section2()
    fsw = section2b()
    v_rl, t_slew = section3()
    e_n, e_s, head, c_req, v_mode, v_lim, tl = section4()
    t_min, t_max, t_ack = section5()
    lr, d1, d1n, d1x = section6()
    fb, fbn = section7(lr)
    base, d, new = section8()
    print("\n## Summary keys\n")
    print(f"- CR3-DARK-MW = {mw(dark) * 1e3:.2f}")
    print(f"- CR3-AWAKE-MW = {mw(awake) * 1e3:.2f}")
    print(f"- CR3-TAB-MW = {tab * 1e3:.2f}")
    print(f"- CR3-PEAK-W = {mw(PEAK_MA):.3f}")
    print(f"- CR3-VA-AWAKE = {va['AWAKE'][1]:.3f} / {va['AWAKE'][3]:.3f}")
    print(f"- CR3-VA-DARK = {va['DARK'][1]:.3f} / {va['DARK'][3]:.3f}")
    print(f"- CR3-VA-OVERLAP = {va['Overlap'][1]:.3f} / {va['Overlap'][3]:.3f}")
    print(f"- CR3-VA-OK = {'PASS' if va['AWAKE'][4] and va['DARK'][4] and not va['Overlap'][4] else 'FAIL'}")
    print(f"- CR3-VA-FAULT-BASE = {va['Baseline'][2]:.2f} / {va['Baseline'][3]:.3f}")
    print(f"- CR3-VA-FAULT-OK = {'PASS' if va['AWAKE'][5] and va['DARK'][5] else 'FAIL'}")
    print(f"- CR3-VA-FAULT-SHORT = {max(va['AWAKE'][3], va['DARK'][3]) - 5.1:.3f}")
    for k, v in fsw.items():
        print(f"- {k} = {v}")
    print(f"- CR3-HOLDOFF-S = {t_min:.2f}")
    print(f"- CR3-HOLDOFF-MAX-S = {t_max:.2f}")
    print(f"- CR3-ACK-S = {t_ack:.2f}")
    print(f"- CR3-RECOVERY = low {T_REC_LOW * 1e3:.0f} ms, deadline {t_ack:.2f} s, max {N_REC_HR} per rolling hour")
    print(f"- CR3-L5-SLEW-S = {t_slew:.2f}")
    print(f"- CR3-ACFAIL-MJ = {e_n * 1e3:.2f} / {e_s * 1e3:.2f}")
    print(f"- CR3-XFER-MS = {head * 1e3:.2f}")
    print(f"- CR3-VMODE-V = {v_mode:.2f}")
    print(f"- CR3-VMODE-BENCH-V = {v_lim:.2f}")
    print(f"- CR3-TRIG = {tl}")
    print(f"- CR3-CBULK-MIN-UF = {c_req * 1e6:.0f}")
    print(f"- CR3-LR-DB = {lr:.1f}")
    print(f"- CR3-FB-DB = {fb:.1f}")
    print(f"- CR3-FB-NOWALL-DB = {fbn:.1f}")
    print(f"- CR3-D1-MM = {d1:.2f} ({d1n:.2f}-{d1x:.2f})")
    print(f"- CR3-DELTA = {d[1]:+.2f} / {d[2]:+.2f} / {d[10]:+.2f} / {d[100]:+.2f}")
    print(f"- CR3-BASE = {base[1]:.2f} / {base[2]:.2f} / {base[10]:.2f} / {base[100]:.2f}")
    print(f"- CR3-ALLIN = {new[1]:.2f} / {new[2]:.2f} / {new[10]:.2f} / {new[100]:.2f}")


if __name__ == "__main__":
    main()
