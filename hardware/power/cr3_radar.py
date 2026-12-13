#!/usr/bin/env python3
"""CR-3 (issue #8): radar-only occupancy (Acconeer A121 chip-down + STM32L431 companion), PIR removed.

Proposal arithmetic for docs/cr3-radar.md. Not applied to the frozen contract v0.8m-r3.
Tags: C = cited (source in the comment), E = estimate (bench on XE125 / first boards), A = assumption.

Sections:
1. Average rail power per operating state vs the Gate 1 / buffer limits (radar study fa07e48 radar_calc.out.md).
2. Peak, L5 degraded session, first second and AC-fail exposure.
3. Front/back discrimination budget for screen wake (person behind the mounting wall must not wake the screen).
4. BOM and cost delta at qty 1 / 10 / 100 (PIR U36 removed).
"""
import math

V_RAIL = 3.50          # V, study rail-power convention (I x 3.50 V), radar_calc.py
V_SYS_MAX = 3.533      # V, contract V_SYS max (AC-fail exposure)
# Limits (radar_calc.out.md @ fa07e48, "Budget limits used")
LIM_AWAKE_A = 5.2e-3   # W, awake extra load that consumes design point A's +1.6 J (1.6 J / 310 s)
LIM_REST_CONT = 0.377  # W, REST headroom at the contingency set point (1.232 - 0.855)
LIM_DARK = 0.366       # W, dark headroom with the store charger at I_CHG max
LIM_FIRST_S = 64e-3    # W, first-second envelope margin (0.16 VA at k 2.50 VA/W, E)
LIM_L5_MA = 10.4       # mA, L5 degraded no-shed margin (3.6 % of 289 mA)
T_PFB = 63e-3          # s, AC loss to RUN_ON_AC low, worst (PFB path)
PRE_MODE_OBJ = 84e-3   # J, UI pre-MODE draw objective (parts §17.7)
PEAK_MA = 88.0         # mA, A121 MEASURE 78 (DS v1.8 Table 7, VDIG+VRX+VTX, C) + companion MCU 10 (E)
PIR_STANDBY_W = 2e-6 * 3.3   # W, EKMB1207112 2 uA (BOM U36)

# Acconeer smart-presence reference app UG a121-v1.14.0 Table 6 average current (C; XM125 measured incl. MCU)
TAB6 = {"Short wake-up": 0.4, "Short nominal": 3.2, "Medium wake-up": 0.7, "Medium nominal": 5.3,
        "Long wake-up": 2.1, "Long nominal": 72.8, "LP Wakeup wake-up": 0.064, "LP Wakeup nominal": 0.72}

# Proposed schedules: two A121 configurations time-multiplexed by the companion (sum of averages is the upper bound
# because the configurations interleave in separate frames). Duties are E.
STATES = {
    "DARK (screen off, AC ok, not L5)": [
        ("PRESENCE sweep, Long wake-up class (3-5 m+, max sensitivity)", "Long wake-up", 1.0),
        ("WAKE watch, Short wake-up class (0.4-1.5 m)", "Short wake-up", 1.0),
        ("WAKE confirm, Short nominal, 10 % duty (E)", "Short nominal", 0.10),
        ("PRESENCE confirm, Long nominal bursts, 2 % duty (E)", "Long nominal", 0.02),
    ],
    "AWAKE (screen on)": [
        ("PRESENCE sweep at half rate (E)", "Long wake-up", 0.5),
        ("WAKE / keep-awake zone from the same frames", "Short wake-up", 0.0),
    ],
}


def mw(ma):
    return ma * 1e-3 * V_RAIL   # W


def section1():
    print("## 1. Average rail power by state (W at 3.50 V; Table 6 currents include the XM125 MCU, C; duties E)\n")
    print("| State | Component | Table 6 basis | mA | duty | avg mA |\n|---|---|---|---|---|---|")
    tot = {}
    for st, rows in STATES.items():
        s = 0.0
        for name, key, d in rows:
            s += TAB6[key] * d
            print(f"| {st} | {name} | {key} {TAB6[key]} mA | {TAB6[key]} | {d:.2f} | {TAB6[key] * d:.3f} |")
        tot[st] = s
    print()
    dark, awake = tot["DARK (screen off, AC ok, not L5)"], tot["AWAKE (screen on)"]
    lp = TAB6["LP Wakeup nominal"]
    print("| Check | Load | Limit | Result |\n|---|---|---|---|")
    rows = [
        ("DARK average vs dark headroom (store charger at max)", mw(dark), LIM_DARK),
        ("DARK average vs REST contingency headroom", mw(dark), LIM_REST_CONT),
        ("AWAKE average vs design point A awake budget", mw(awake), LIM_AWAKE_A),
        ("LP Wakeup nominal (lead's example, 0.72 mA) vs awake budget", mw(lp), LIM_AWAKE_A),
        ("Fault: peak sustained (88 mA) vs REST contingency headroom", mw(PEAK_MA), LIM_REST_CONT),
        ("Fault: peak sustained (88 mA) vs dark headroom", mw(PEAK_MA), LIM_DARK),
    ]
    for n, load, lim in rows:
        print(f"| {n} | {load * 1e3:.2f} mW | {lim * 1e3:.1f} mW | {'ok' if load <= lim else '**exceeds**'} "
              f"(margin {(lim - load) * 1e3:.2f} mW) |")
    fa = mw(PEAK_MA) - LIM_AWAKE_A
    print(f"\n- DARK radar average **{mw(dark) * 1e3:.2f} mW** ({dark:.3f} mA); AWAKE **{mw(awake) * 1e3:.2f} mW** "
          f"({awake:.3f} mA), margin {(LIM_AWAKE_A - mw(awake)) * 1e3:.2f} mW to the 5.2 mW design-point-A budget.")
    print(f"- A firmware fault that holds the A121 at peak ({mw(PEAK_MA):.3f} W) stays inside the REST contingency "
          f"headroom, so the line stays <= 3.25 VA; it only consumes design point A's +1.6 J surplus "
          f"(over by {fa * 1e3:.0f} mW while awake). Not a safety path; caught by FW-RADAR-AVG (firmware obligation).")
    print(f"- PIR removal credit: {PIR_STANDBY_W * 1e6:.1f} uW (EKMB1207112 2 uA standby), negligible.")
    return dark, awake


def section2():
    print("\n## 2. Peak, L5, first second and AC fail\n")
    e_ac = PEAK_MA * 1e-3 * V_SYS_MAX * T_PFB
    burst = 5e-3 / 0.200 * mw(PEAK_MA)
    print("| Item | Value | Limit / rule | Result |\n|---|---|---|---|")
    print(f"| Peak current (A121 MEASURE 78 mA C + MCU 10 mA E) | {PEAK_MA:.0f} mA | L5 no-shed margin {LIM_L5_MA} mA | "
          f"**exceeds** -> radar OFF in L5 (FW-RADAR-L5) |")
    print(f"| First second | hardware off (U-RQ CLR held by RUN_ON_AC; restart needs a fresh RADAR_EN edge) | "
          f"{LIM_FIRST_S * 1e3:.0f} mW margin | off; a 5 ms / 200 ms burst would be {burst * 1e3:.1f} mW (ok, not used) |")
    print(f"| AC fail: radar at peak until RUN_ON_AC low ({T_PFB * 1e3:.0f} ms) | **{e_ac * 1e3:.1f} mJ** | "
          f"bulk only (VBUCK upstream of TPS61094), no cell debit | adds to the {PRE_MODE_OBJ * 1e3:.0f} mJ pre-MODE "
          f"objective -> {(PRE_MODE_OBJ + e_ac) * 1e3:.1f} mJ (flag to reviewer) |")
    print("| DU6 reserve | 0 J | store not used (radar on VBUCK, off at RUN_ON_AC low) | unchanged |")
    return e_ac


def section3():
    print("\n## 3. Screen-wake front/back discrimination budget (E)\n")
    print("The A121 has one TX and one RX antenna (folded dipoles, HPBW 53 deg E / 65 deg H, front side; DS v1.8 "
          "Table 8, C): it measures range, amplitude and phase per range bin, **not angle**. Front/back must come from "
          "(i) attenuation of the back path and (ii) range/velocity rules.\n")
    print("Radar equation SNR ~ 1/R^4 (HW integration guideline §3.1, C). A back target at range R_b inside the wake "
          "window is stronger than a front target at the window edge R_f by 40 log10(R_f / R_b) dB; the back path must "
          "lose that plus a margin M = 6 dB (E) so the wake threshold set for a front person at R_f rejects it.\n")
    R_F = 1.5
    RADOME_2W = 1.0   # dB, two-way front radome loss at lambda/2 (radar_calc worst 0.5 one-way), front path penalty
    DRY_MIN, DRY_MAX = 9.8, 26.3  # dB two-way stud wall (radar_calc, E)
    M = 6.0
    print("| Wake window min range R_min | Worst in-window back range | Geometric advantage dB | + radome 1.0 + margin 6 "
          "| Drywall two-way (min / max, E) | Required board+shield F/B, two-way (one-way) |\n|---|---|---|---|---|---|")
    out = {}
    for rmin in (0.2, 0.3, 0.4, 0.5):
        g = 40 * math.log10(R_F / rmin)
        need = g + RADOME_2W + M
        fb = max(0.0, need - DRY_MIN)
        out[rmin] = fb
        print(f"| {rmin:.1f} m | {rmin:.1f} m | {g:.1f} | {need:.1f} | {DRY_MIN} / {DRY_MAX} | "
              f"**{fb:.1f} dB ({fb / 2:.1f} dB one-way)** |")
    print(f"\n- Proposed wake window **0.4 … 1.5 m**: required board + back-shield front-to-back isolation "
          f"**>= {out[0.4]:.1f} dB two-way ({out[0.4] / 2:.1f} dB one-way)** with the thinnest stud wall (E). "
          "With no wall loss (open doorway, glass), the requirement is the full "
          f"{40 * math.log10(R_F / 0.4) + RADOME_2W + M:.1f} dB two-way; range/velocity rules carry the rest.")
    print("- Targets nearer than R_min (someone touching the device, or leaning on the far side of the wall) are "
          "excluded from wake by range; touch wakes the screen anyway.")
    print("- The F/B of a 12 mm tab is not published by Acconeer; with a solid ground on all layers under the A121 and "
          "a grounded back shield/absorber it is expected but **unverified** -> bench P-RAD2 measures it.")
    return out[0.4]


# Section 4: BOM delta. (ref, MPN, qty, [p1, p10, p100], source/date, new unique extended part?)
BOM = [
    ("U100", "Acconeer A121-001-T&R", 1, (15.66, 11.66, 9.70), "Mouser 2026-12-13, stock 24,427", True),
    ("U101", "ST STM32L431CBU6 (UFQFPN48)", 1, (6.37, 5.16, 4.21), "Newark via Octopart 2026-12-13, stock 24,774", True),
    ("U102", "TI TLV75518PDBVR", 1, (0.54, 0.373, 0.29), "Mouser 2026-12-13, stock 7,122", True),
    ("U103", "TI TCA9803DGKR", 1, (1.29, 0.938, 0.751), "Digi-Key 2026-12-13, stock 5,427", True),
    ("U104", "TI SN74LVC1T45DBVR", 1, (0.082, 0.082, 0.066), "LCSC C7843 2026-12-13, stock 175k", True),
    ("U105", "TI SN74LVC1G74DCUR (existing type)", 1, (0.37, 0.37, 0.30), "BOM row 28 (oct)", False),
    ("U106", "TI SN74LVC1G08DBVR (existing type)", 1, (0.05, 0.05, 0.04), "BOM row 29 (LCSC C7666)", False),
    ("Y100", "ECS ECS-240-8-36-RWN-TR 24 MHz 8 pF", 1, (0.530, 0.421, 0.381), "Mouser 2026-12-13, stock 1,654", True),
    ("MISC20", "~22 passives (decaps, LC filter, pulls) [E]", 1, (0.60, 0.40, 0.25), "estimate", False),
    ("MISC21", "60 GHz back shield / absorber behind the tab [E; MPN Gate 2b]", 1, (1.00, 0.80, 0.50), "estimate", True),
]
REMOVED = [("U36", "Panasonic EKMB1207112 PIR", 1, (19.34, 19.34, 12.69), "BOM row 45 (Newark CAD, @1 = @10 A)"),
           ("-", "option S 1.25 mm TO-5 spacer (not costed in BOM)", 1, (0.0, 0.0, 0.0), "BOM row 45 note")]
ATTR = 0.05            # bom_totals ATTRITION
EXT_FEE = 3.0          # bom_totals EXT_PART_FEE per unique extended part per order
SMT_JOINT, THT_JOINT = 0.0017, 0.0173   # bom_totals
SMT_ADD = 50 + 49 + 5 + 8 + 6 + 8 + 5 + 4 + 44   # A121 balls, QFN48+EP, LDO, TCA, 1T45, 1G74, 1G08, Y, 22 x 2
THT_SUB = 3            # PIR leads
BASE_ALLIN = {1: 1020.86, 2: 603.19, 10: 394.03, 100: 295.39}  # bom_totals variant E on a171309 (run 2026-12-13)


def section4():
    print("\n## 4. BOM and cost delta (variant E)\n")
    print("| Ref | Part | Qty | @1 | @10 | @100 | Source / stock |\n|---|---|---|---|---|---|---|")
    for r, p, q, pr, src, _ in BOM:
        print(f"| {r} | {p} | +{q} | {pr[0]:.3f} | {pr[1]:.3f} | {pr[2]:.3f} | {src} |")
    for r, p, q, pr, src in REMOVED:
        print(f"| {r} | {p} | -{q} | {-pr[0]:.3f} | {-pr[1]:.3f} | {-pr[2]:.3f} | {src} |")
    n_ext = sum(1 for b in BOM if b[5])
    asm = SMT_ADD * SMT_JOINT - THT_SUB * THT_JOINT
    print(f"\nNew unique extended parts: {n_ext} (EXT_PART_FEE ${EXT_FEE:.0f} per order); SMT joints +{SMT_ADD}, "
          f"THT joints -{THT_SUB}; attrition {ATTR * 100:.0f} %. Global sourcing order count unchanged (A121 Mouser, "
          "STM32 Newark join existing non-JLC orders) (A).\n")
    print("| Qty | Parts added | Parts removed | Net parts x1.05 | Ext fees / unit | Assembly / unit | **Delta / unit** | "
          "Baseline all-in | **New all-in** |\n|---|---|---|---|---|---|---|---|---|")
    res = {}
    for qn, i in ((1, 0), (2, 0), (10, 1), (100, 2)):
        add = sum(b[2] * b[3][i] for b in BOM)
        rem = sum(b[2] * b[3][i] for b in REMOVED)
        net = (add - rem) * (1 + ATTR)
        fee = n_ext * EXT_FEE / qn
        d = net + fee + asm
        res[qn] = d
        print(f"| {qn} | {add:.2f} | {rem:.2f} | {net:+.2f} | {fee:.2f} | {asm:.2f} | **{d:+.2f}** | "
              f"{BASE_ALLIN[qn]:.2f} | **{BASE_ALLIN[qn] + d:.2f}** |")
    print("\nPrices are distributor snapshots, not quotes. Stefan's one-unit target (<= $500 all-in) is compared at "
          "qty 2 in parts §14.8 (qty-2 rows use the @1 prices); the qty-1 figure carries the fab/assembly minimums.")
    return res


def main():
    print("# cr3_radar.py output (CR-3 radar-only proposal, issue #8)\n")
    print("Generated by `hardware/power/cr3_radar.py`. C = cited, E = estimate, A = assumption. Proposal only; "
          "the frozen contract v0.8m-r3 is unchanged.\n")
    dark, awake = section1()
    e_ac = section2()
    fb = section3()
    d = section4()
    print("\n## Summary keys\n")
    print(f"- CR3-DARK-MW = {mw(dark) * 1e3:.2f}")
    print(f"- CR3-AWAKE-MW = {mw(awake) * 1e3:.2f}")
    print(f"- CR3-PEAK-W = {mw(PEAK_MA):.3f}")
    print(f"- CR3-ACFAIL-MJ = {e_ac * 1e3:.1f}")
    print(f"- CR3-FB-DB = {fb:.1f}")
    print(f"- CR3-DELTA = {d[1]:+.2f} / {d[2]:+.2f} / {d[10]:+.2f} / {d[100]:+.2f}")


if __name__ == "__main__":
    main()
