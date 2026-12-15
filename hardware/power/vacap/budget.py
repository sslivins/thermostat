"""Issue #12, option 2: universal firmware average budget under the 3.25 VA hard ceiling.
Stdlib only (multiprocessing). Calculation, not a measurement.

Decision (Stefan, #12 lead comment 2026-12-15): keep the 3.25 VA / 200 ms hard ceiling (#8 unchanged); add a
universal firmware average budget B per unit; stagger the store recharge after AC returns.
Rule: N x B + ZSR own load <= 0.8 x nameplate (ZSR106 20 VA / 6 units, ZSR104 12 VA / 4 units).

Inputs (read-only, pinned): #8 stdlib models hw/cr3-radar 8d29cda (unchanged at d744b75), via impact.py;
#9 values quoted from study/store-upsize 10f5221 (unchanged at 137c6be: Must +103.3 s, recharge margins 358/418/118 s).
PTC: Bourns MF-R series datasheet REV. AR 09/26 (Ihold, max time to trip at 5 x Ihold, thermal derating) [D].

Tags: [D] datasheet, [C] calculated here, [C#8]/[C#9] quoted model results, [E] estimate, [L] lead/brief.
Run: R11E=... python3 budget.py > budget.out.md
"""
import math
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import impact as IM                      # noqa: E402  (imports the #8 models from R11E)
import cap as CP                         # noqa: E402
import zsr_load as Z                     # noqa: E402

BF, RW, VF = IM.BF, IM.RW, IM.VF
MARGIN = IM.MARGIN_VA                    # 50 mVA design margin, applied to B as well [L #8 rule]
HARD = 3.25                              # VA, 200 ms hard ceiling, unchanged [L]
V_LINE = 24.0                            # VAC nominal, for site current [L]
X_CHG = IM.I_CHG_MIN * IM.V_BR / IM.K_BR # W at VBUCK for the UI charger at 154 mA (0.714 W) [C from C#9]
X_BT1 = 0.040 * 2.42 / 0.85              # W, BT1 hold-up charge at 40 mA (impact.py) [C from C#9]
T_FW_START = 5.0                         # s after power-up until firmware enforces the budget [E]: billed at the hard ceiling

# Bourns MF-R (REV. AR 09/26) rows near the ZSR currents: model, Ihold A at 23 C, max time to trip s at 5 x Ihold,
# Ihold at 40 / 50 C [D]
MFR = [("MF-R040", 0.40, 3.8, 0.32, 0.29), ("MF-R050", 0.50, 4.0, 0.41, 0.36), ("MF-R065", 0.65, 5.3, 0.53, 0.47),
       ("MF-R075", 0.75, 6.3, 0.61, 0.54), ("MF-R090", 0.90, 7.2, 0.73, 0.65), ("MF-R110", 1.10, 6.6, 0.91, 0.85)]
TYP_OVER_MAX = 0.5                       # typical / max time to trip [E]; the typical curves are images only
TAUS_FW = (15.0, 30.0, 60.0)             # firmware EWMA time constants evaluated, s
TAU_FW_REC = 30.0                        # recommended (equivalent mean age to a ~60 s box window)
T_STAGGER = 60.0                         # s, recommended random-delay span after AC returns
BOOT = ("E", RW.BOOT_BASE, RW.BOOT_BASE - RW.RX + RW.TXB, False, False,
        "#8 state E: boot, branch off by SHED, CHG_INH asserted (reset defaults), panel logic on, RX on")


def x_grid():
    return [round(0.025 * k, 3) for k in range(0, 41)]          # 0 .. 1.0 W added on VBUCK


def jobs():
    out = []
    for nm in ("DARK", "AWAKE"):
        st = next(s for s in IM.STATES if s[0] == nm)
        for x in x_grid():
            for v, s in RW.SUP:
                for cm, rm in RW.CORN:
                    for ph in range(4):
                        out.append(((nm, x), st[1] + x, st[2] + x, st[3], st[4], v, s, cm, rm, ph))
    for st in IM.STATES + [BOOT]:
        for v, s in RW.SUP:
            for cm, rm in RW.CORN:
                for ph in range(4):
                    out.append((("st", st[0]), st[1], st[2], st[3], st[4], v, s, cm, rm, ph))
    return out


def inv(curve, va):
    """Largest x with curve(x) <= va (curve: sorted [(x, VA)]); None if even x=0 is above."""
    if curve[0][1] > va:
        return None
    for (x0, v0), (x1, v1) in zip(curve, curve[1:]):
        if v0 <= va < v1:
            return x0 + (x1 - x0) * (va - v0) / (v1 - v0)
    return curve[-1][0]


def at(curve, x):
    for (x0, v0), (x1, v1) in zip(curve, curve[1:]):
        if x0 <= x <= x1:
            return v0 + (v1 - v0) * (x - x0) / (x1 - x0)
    raise ValueError(x)


def lum(x):
    if x is None or x <= 0:
        return 0.0
    lo, hi = 0.0, float(BF.LED_MAX)
    for _ in range(40):
        m = (lo + hi) / 2
        if BF.led_w(m) <= x:
            lo = m
        else:
            hi = m
    return lo * IM.CPM


def t_on(x_va, l_va, b_va, tau):
    """Seconds a unit can sit at x_va, starting from a steady l_va, before EWMA(VA^2) reaches b_va^2."""
    if x_va <= b_va:
        return math.inf
    if l_va >= b_va:
        return 0.0
    return tau * math.log((x_va ** 2 - l_va ** 2) / (x_va ** 2 - b_va ** 2))


def duty(x_va, l_va, b_va):
    if x_va <= b_va:
        return 1.0
    return max(0.0, min(1.0, (b_va ** 2 - l_va ** 2) / (x_va ** 2 - l_va ** 2)))


def ptc_sim(n, zsr, b, tau_fw, tau_ptc, mode, l_va, dt=0.05, t_end=900.0):
    """Site current filtered by a first-order PTC (tau_ptc); every unit idles at l_va (meter and PTC settled), then
    bursts at HARD as long as its meter allows and then regulates at b. mode 'ewma': meter = EWMA(VA^2, tau_fw) <= b^2;
    'box': 2*tau_fw box mean of VA <= b. Returns (peak sqrt(filtered VA^2) of the site, its time)."""
    a_fw = dt / tau_fw
    a_p = dt / tau_ptc
    m, hist = l_va * l_va, [l_va] * int(2 * tau_fw / dt)
    s = (n * l_va + zsr) ** 2
    box = sum(hist)
    peak, tp = 0.0, 0.0
    t = 0.0
    k = 0
    while t < t_end:
        ok = (m < b * b) if mode == "ewma" else (box / len(hist) < b)
        va = HARD if ok else b
        m += a_fw * (va * va - m)
        box += va - hist[k]
        hist[k] = va
        k = (k + 1) % len(hist)
        tot = n * va + zsr
        s += a_p * (tot * tot - s)
        if math.sqrt(s) > peak:
            peak, tp = math.sqrt(s), t
        t += dt
    return peak, tp


def ptc_sim_outage(n, zsr, b, tau_fw, tau_ptc, preset, boot_va, dt=0.05, t_end=300.0):
    """AC returns after a brief dropout: the PTC is still warm at the budget's steady state (N*b + zsr)^2. All n units
    start together: 0-1 s at the first-second worst, 1 s..T_FW_START at the boot state (reset defaults hold the branch, chargers and backlight off), then the EWMA meter, which
    starts counting at T_FW_START either preset full (b^2) or empty (0). Returns (peak, time)."""
    a_fw, a_p = dt / tau_fw, dt / tau_ptc
    m = b * b if preset else 0.0
    s = (n * b + zsr) ** 2
    peak, tp, t = 0.0, 0.0, 0.0
    while t < t_end:
        if t < 1.0:
            va = CP.FS_INTACT
        elif t < T_FW_START:
            va = boot_va
        else:
            va = HARD if m < b * b else b
            m += a_fw * (va * va - m)
        tot = n * va + zsr
        s += a_p * (tot * tot - s)
        if math.sqrt(s) > peak:
            peak, tp = math.sqrt(s), t
        t += dt
    return peak, tp


def main():
    with Pool() as pool:
        rows = pool.map(IM.job, jobs(), chunksize=8)
    cur, st = {"DARK": {}, "AWAKE": {}}, {}
    for key, va in rows:
        if key[0] == "st":
            st[key[1]] = max(st.get(key[1], 0.0), va)
        else:
            cur[key[0]][key[1]] = max(cur[key[0]].get(key[1], 0.0), va)
    aux = IM.AUX_LINE_VA
    dark = sorted((x, v + aux) for x, v in cur["DARK"].items())
    awake = sorted((x, v + aux) for x, v in cur["AWAKE"].items())
    fl = {k: v + aux for k, v in st.items()}
    L, AW, ACT = fl["DARK"], fl["AWAKE"], fl["ACT"]
    X_CHGVA = at(dark, X_CHG)
    X_BTVA = at(dark, X_BT1)

    P = print
    P("# Option 2: universal firmware average budget (issue #12)\n")
    P("Generated by `hardware/power/vacap/budget.py` (stdlib, multiprocessing; imports `impact.py`, `cap.py`, "
      "`zsr_load.py` and the #8 stdlib models at hw/cr3-radar 8d29cda). **Calculation, not a measurement.** "
      "Tags: [D] datasheet, [C] calculated, [C#8]/[C#9] quoted model result, [E] estimate, [L] lead.\n")

    # ---------------------------------------------------------------- 1
    P("## 1. Budget per site and ZSR-load case [C]\n")
    P("B = (0.8 × nameplate − ZSR own load) / N, the same arithmetic as the hard-cap study (`cap.out.md` §1). "
      "The firmware meter must hold B − 50 mVA.\n")
    P("| Site | ZSR low / likely / high VA | B low / likely / high VA | ZSR load allowed at B = 2.0 VA |\n|---|---|---|---|")
    univ = {}
    for name, np_, n in CP.SITES:
        z = [Z.zsr_load(name, c)[2] for c in Z.CASES]
        bs = [CP.cap_for(np_, n, zz) for zz in z]
        for c, v in zip(Z.CASES, bs):
            univ[c] = min(univ.get(c, 9e9), v)
        P(f"| {name} {np_:g} VA, {n} units | " + " / ".join(f"{v:.2f}" for v in z) + " | " +
          " / ".join(f"**{v:.2f}**" for v in bs) + f" | ≤ {0.8 * np_ - n * 2.0:.1f} VA |")
    P("\n**Universal B (ZSR104 binds):** " + ", ".join(f"{c} {univ[c]:.2f} VA" for c in Z.CASES) +
      f". Zero ZSR load: {CP.cap_for(12, 4, 0):.2f} VA.\n")

    # ---------------------------------------------------------------- 2
    P("## 2. Line VA of the unit's states in today's architecture (worst 200 ms window, + 49 mVA aux) [C]\n")
    P("| State | VA |\n|---|---|")
    for nm in ("D", "E2", "E", "ACT", "AWAKE", "DARK"):
        P(f"| {nm} | {fl[nm]:.3f} |")
    P(f"| DARK + UI store charger at 154 mA ({X_CHG:.3f} W on VBUCK) | {X_CHGVA:.3f} |")
    P(f"| DARK + BT1 hold-up charge at 40 mA ({X_BT1:.3f} W) | {X_BTVA:.3f} |")
    P("\nAdded VBUCK load x in DARK and in AWAKE (screen on, Wi-Fi power-save, store full):\n")
    sub = [p for p in dark if abs((p[0] / 0.1) - round(p[0] / 0.1)) < 1e-6]
    P("| x W | " + " | ".join(f"{x:.1f}" for x, _ in sub) + " |\n" + "|---" * (len(sub) + 1) + "|")
    P("| DARK + x VA | " + " | ".join(f"{v:.3f}" for _, v in sub) + " |")
    P("| AWAKE + x VA | " + " | ".join(f"{at(awake, x):.3f}" for x, _ in sub) + " |\n")
    P(f"Screen-on needs at least AWAKE = **{AW:.3f} VA** from the line even when the store carries the whole backlight "
      f"(the rest of the board is not behind the throttle). Idle needs DARK = **{L:.3f} VA**. A sustained screen-on "
      f"therefore needs B ≥ {AW + MARGIN:.3f} VA, i.e. ZSR104 own load ≤ "
      f"{12 * 0.8 - 4 * (AW + MARGIN):.2f} VA and ZSR106 ≤ {20 * 0.8 - 6 * (AW + MARGIN):.2f} VA [C].\n")

    # ---------------------------------------------------------------- 3
    P("## 3. PTC and the averaging window [C from D + E]\n")
    P("Lumped first-order PTC: trip when the filtered I² reaches I_hold², t_trip = τ·ln(I² / (I² − I_hold²)). "
      "τ is calibrated so the model meets the datasheet max time to trip at 5 × I_hold: τ_max = t5 / ln(25/24). "
      f"Typical devices trip faster; τ_typ = {TYP_OVER_MAX} × τ_max [E] (Bourns' typical curves are images and were "
      "not digitised).\n")
    P("| Bourns MF-R | I_hold 23 / 40 / 50 °C A [D] | Max t at 5 × I_hold s [D] | τ_max s [C] | τ_typ s [E] |\n|---|---|---|---|---|")
    taus = []
    for m, ih, t5, i40, i50 in MFR:
        tm = t5 / math.log(25 / 24)
        taus.append(tm * TYP_OVER_MAX)
        P(f"| {m} | {ih:.2f} / {i40:.2f} / {i50:.2f} | {t5} | {tm:.0f} | {tm * TYP_OVER_MAX:.0f} |")
    tau_min = min(taus)
    P(f"\nShortest PTC τ in the 0.4–1.1 A range: **≈ {tau_min:.0f} s** [E]. The transformer's own thermal time "
      "constant is minutes to hours and is not the limit [E].\n")
    P("**Why the meter is an EWMA of VA² with τ_fw ≤ τ_PTC.** The site RMS current is bounded by the sum of the unit "
      "RMS currents (Minkowski; the exponentially weighted L2 norm is a norm). And for τ_fw ≤ τ_PTC the slower filter "
      "is a positive, unit-mass smoothing of the faster one (1/(1+sτ₂) = [τ₁/τ₂ + (1 − τ₁/τ₂)/(1+sτ₂)]·1/(1+sτ₁)). "
      "So if every unit holds sqrt(EWMA_τfw(VA²)) ≤ B, the PTC's filtered site current never exceeds N·B + ZSR, "
      "whatever the coincidence of bursts. A box-window mean of VA has no such guarantee (VA mean ≤ RMS, and the box "
      "lets the whole window's credit out as one burst). §5 checks this numerically.\n")

    # ---------------------------------------------------------------- 4
    P("## 4. Behaviour under the budget [C]\n")
    bud = sorted(set([round(univ["low"], 2), round(univ["likely"], 2), 2.0, 1.5,
                      round(CP.cap_for(12, 4, 0), 2), round(AW + MARGIN, 3)]), reverse=True)
    P(f"Start: idle, steady at DARK {L:.3f} VA. Session states: **full** = today's session at the hard ceiling "
      f"({HARD} VA, line feeds backlight + charger); **ACT** {ACT:.3f} VA (store carries the backlight, Wi-Fi active); "
      f"**AWAKE** {AW:.3f} VA (store carries the backlight, Wi-Fi power-save). Meter: EWMA of VA², τ_fw, limit (B − 50 mVA)².\n")
    P("### 4.1 Continuous screen-on before the meter throttles (s) and long-run screen-on duty\n")
    P("| B VA | B − 50 mVA | " + " | ".join(f"full, τ {t:g} s" for t in TAUS_FW) + " | " +
      " | ".join(f"ACT, τ {t:g} s" for t in TAUS_FW) + " | " + " | ".join(f"AWAKE, τ {t:g} s" for t in TAUS_FW) +
      " | Long-run duty at AWAKE | Line-only cd/m² with screen on at B |\n" + "|---" * 13 + "|")
    fm = lambda s: "∞" if s == math.inf else f"{s:.0f}"
    for b in bud:
        bm = b - MARGIN
        if bm <= L:
            P(f"| {b:g} | {bm:.3f} | " + " | ".join(["— (below DARK: cannot idle)"] + [""] * 8) + " | 0 | 0 |")
            continue
        cells = [fm(t_on(x, L, bm, t)) for x in (HARD, ACT, AW) for t in TAUS_FW]
        xa = inv(awake, bm)
        P(f"| {b:g} | {bm:.3f} | " + " | ".join(cells) + f" | {duty(AW, L, bm) * 100:.0f} % | {lum(xa):.0f} |")
    P("\nAfter the meter throttles: with B − 50 mVA ≥ AWAKE the screen stays on, the backlight moves to the store "
      "and the line keeps whatever backlight fits; below AWAKE the screen must go dark (no line-fed or store-fed "
      "screen-on is possible, because the rest of the board alone exceeds the budget).\n")

    P("### 4.2 Store session at 255 cd/m² under the budget\n")
    e_eq = IM.P_CELL_265 * IM.L_MUST / 265 * IM.T_MUST_255
    pc255 = IM.P_CELL_265 * IM.L_MUST / 265
    P("| B VA | Line state the session can hold | Store minutes at 255 cd/m² | 15-min Must |\n|---|---|---|---|")
    for b in bud:
        bm = b - MARGIN
        if bm < AW:
            ton = t_on(AW, L, bm, TAU_FW_REC) if bm > L else 0.0
            P(f"| {b:g} | none sustained; AWAKE for {fm(ton)} s (τ {TAU_FW_REC:g} s), then dark | — | ✗ |")
            continue
        xa = inv(awake, bm) or 0.0
        pc = max(1e-6, pc255 - xa * IM.P_CELL_265 / IM.LED_265)
        tm = e_eq / pc
        P(f"| {b:g} | AWAKE + {xa:.3f} W backlight from the line | {tm / 60:.1f} | {'✓' if tm >= 960 else '✗'} |")
    P("\n(Store minutes: the #9 effective cell energy at the Must corner, 647 J, over the cell load at 255 cd/m² less "
      "the line's share of the backlight; first-order, not a #9 re-run. ACT with Wi-Fi active needs B ≥ "
      f"{ACT + MARGIN:.2f} VA.)\n")

    P("### 4.3 Recharge with the stagger [C]\n")
    P(f"Rates under the budget are set by duty-cycling the inhibits (CHG_INH for BT1, UI_CHG_INH for the store); "
      f"their on-states are DARK + BT1 = {X_BTVA:.3f} VA and DARK + charger = {X_CHGVA:.3f} VA. RMS duty "
      "d = (B_m² − DARK²) / (X² − DARK²). BT1 first (outputs wait for READY, contract HU1), then the store. "
      f"Stagger: random delay U(0, {T_STAGGER:g} s) before the first UI_CHG_INH release after AC returns, billed at "
      f"its maximum, on (c) and the outage column only ((a) and (b) follow a session, not an outage). Times scale the #9 scores (362 / 3182 / 2582 s at 154 mA) by 154 mA / mean current [C from C#9].\n")
    P("| B VA | BT1 duty | BT1 READY min | Store duty | Store mean mA | (a) ≤ 11 min | (b) ≤ 59 min | (c) ≤ 44 min "
      "| Double-empty after outage: READY + delay + (c) min |\n|---|---|---|---|---|---|---|---|---|")
    for b in bud:
        bm = b - MARGIN
        if bm <= L:
            P(f"| {b:g} | 0 | ∞ | 0 | 0 | ∞ ✗ | ∞ ✗ | ∞ ✗ | ∞ |")
            continue
        db = duty(X_BTVA, L, bm)
        tr = IM.T_BT1 / db
        ds = duty(X_CHGVA, L, bm)
        i = IM.I_CHG_MIN * ds
        tt = {k: IM.REC[k][0] * IM.I_CHG_MIN / i + (T_STAGGER if k == "c" else 0.0) if i > 0 else math.inf
              for k in IM.REC}
        ok = {k: tt[k] <= IM.REC[k][1] - 60 for k in IM.REC}
        f2 = lambda k: f"{tt[k] / 60:.1f} {'✓' if ok[k] else '✗'}"
        P(f"| {b:g} | {db * 100:.0f} % | {tr / 60:.1f} | {ds * 100:.0f} % | {i * 1e3:.0f} | {f2('a')} | {f2('b')} | "
          f"{f2('c')} | {(tr + tt['c']) / 60:.1f} |")
    P(f"\nToday (no budget, 3.25 VA): (a) 6.0, (b) 53.0, (c) 43.0 min, BT1 READY 19.9 min [C#9]. The thresholds on "
      "the mean store current are (a) ≥ 84, (b) ≥ 138, (c) ≥ 151 mA, plus the stagger.\n")

    # ---------------------------------------------------------------- 5
    P("## 5. Worst coincident cases at the site [C]\n")
    P("### 5.1 All N units at the hard ceiling (no budget), all zones calling\n")
    P("| Site | ZSR case | Site VA | × nameplate | Site A at 24 V | PTC I_hold at 0.8 × NP / 24 V A [E] | "
      "Trip time τ_typ / τ_max s |\n|---|---|---|---|---|---|---|")
    for name, np_, n in CP.SITES:
        for c in Z.CASES:
            z = Z.zsr_load(name, c)[2]
            tot = n * HARD + z
            ia = tot / V_LINE
            ih = 0.8 * np_ / V_LINE
            tm = max(t5 / math.log(25 / 24) for _, h, t5, *_ in MFR if h >= ih) if any(h >= ih for _, h, *_ in MFR) else 0
            tt = [tau * math.log(ia ** 2 / (ia ** 2 - ih ** 2)) if ia > ih else math.inf for tau in (tau_min, tm)]
            P(f"| {name} | {c} | {tot:.1f} | {tot / np_:.2f} | {ia:.3f} | {ih:.3f} | " +
              " / ".join(fm(x) for x in tt) + " |")
    P(f"\nτ_typ is the shortest typical τ ({tau_min:.0f} s, all classes); τ_max is the slowest max-time τ among the "
      "MF-R classes with I_hold at or above the needed hold. Without a budget, the coincident hard-ceiling case "
      "reaches the PTC trip threshold within these times.\n")

    P("### 5.2 With the budget: burst then regulate, every unit at once [C]\n")
    P(f"Every unit idles at DARK, then all burst at {HARD} VA together for as long as their meter allows, then hold "
      "B − 50 mVA. The PTC's filtered site current (first-order, τ_PTC) is compared with the guaranteed "
      "N·(B − 50 mVA) + ZSR. Low ZSR load with the universal low-case B (the only case where B ≥ DARK + 50 mVA). "
      "`ewma` = recommended meter; `box` = 2τ_fw sliding mean of VA (a 60 s box for τ_fw 30 s, the lead's "
      "'about 60 s window').\n")
    P("| Site | B VA | Meter | τ_fw s | τ_PTC s | Peak filtered site VA | N·B_m + ZSR | Peak / bound |\n"
      "|---|---|---|---|---|---|---|---|")
    bsel = univ["low"]
    for name, np_, n in CP.SITES:
        z = Z.zsr_load(name, "low")[2]
        bm = bsel - MARGIN
        bound = n * bm + z
        for mode in ("ewma", "box"):
            for tf in (TAU_FW_REC, 60.0):
                for tp in (tau_min, 90.0):
                    pk, _ = ptc_sim(n, z, bm, tf, tp, mode, L)
                    P(f"| {name} | {bsel:.2f} | {mode} | {tf:g} | {tp:.0f} | {pk:.2f} | {bound:.2f} | {pk / bound:.3f} |")
    P("\nPeak / bound ≤ 1.000 means the meter alone keeps the PTC inside the budget's steady state.\n")

    P("### 5.3 AC returns after an outage, all zones calling [C]\n")
    P(f"Every unit powers up at once: first second at the rev 11d intact worst {CP.FS_INTACT} VA [C#8], then #8 state "
      f"E ({fl['E']:.3f} VA: reset defaults keep the UI branch, both chargers and the backlight off) until firmware "
      f"enforces the meter at t = {T_FW_START:g} s [E], then the meter. **preset** = meter "
      "initialised full (B_m²) when it starts, so no unit has burst credit; **empty** = meter initialised at 0, so every "
      "unit bursts at the hard ceiling together. Worst case for the PTC: a brief dropout, so the PTC is still warm at "
      "the budget's steady state (N·B_m + ZSR). Low ZSR load, universal low-case B.\n")
    P("| Site | Meter start | τ_PTC s | Peak filtered site VA | at s | N·B_m + ZSR | Peak / bound | Peak / 0.8 NP |\n"
      "|---|---|---|---|---|---|---|---|")
    for name, np_, n in CP.SITES:
        z = Z.zsr_load(name, "low")[2]
        bm = bsel - MARGIN
        for pre in (True, False):
            for tp in (tau_min, 90.0):
                pk, tpk = ptc_sim_outage(n, z, bm, TAU_FW_REC, tp, pre, fl["E"])
                bound = n * bm + z
                P(f"| {name} | {'preset' if pre else 'empty'} | {tp:.0f} | {pk:.2f} | {tpk:.1f} | {bound:.2f} | "
                  f"{pk / bound:.3f} | {pk / (0.8 * np_):.3f} |")
    P("\nThe overshoot above 1.000 is the first second (hardware: bulk-capacitor charge, outside firmware control) and "
      "the boot interval, and, with an empty meter, one coincident full-credit burst from every unit. The preset removes the "
      "burst. The random delay keeps the UI chargers from releasing together, so coincident charging cannot add "
      "to that overshoot.\n")


if __name__ == "__main__":
    main()
