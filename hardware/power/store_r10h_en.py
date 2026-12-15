"""Round 10h implementation check (calculation only): the accepted per-layer shutdown (10h-P) against the actual
store topology, and what a working shutdown would draw.

Lead ruling on 10h: implement 10h-P (+8 parts, 177), board share of the tripped draw <= 11 uA at datasheet maximum
(or a documented conservative bound) at the worst temperature; re-check single fault, envelopes, restart, PACK+ race.

Finding: both FET pairs are low-side (CELL-_T -> R_SH -> R_LIM -> Q_B -> M -> Q_A -> GND). F1/TCO1 tie PACK+ to CELL+
permanently, so PACK+ never collapses after a trip. The 10h-P EN hold (BAT54C OR of V_PRE and PACK+, referenced to
CELL-_x) therefore never releases. Every PACK+ load also stays on the cell, returning to CELL- through the open pairs
and through the GND <-> CELL- crossings. This script quantifies:

  E1  10h-P as accepted: EN in each state, and the tripped draw that results;
  E2  the GND float after a trip and why a GND-referenced hold cannot work (return paths clamp the float);
  E3  PACK+ loads that 10h-P set to 0 ("PACK+ collapsed"), at datasheet maxima;
  E4  a corrected command hold (option C: armed = DSG_A AND DSG_B, plus a V_PRE-GND line sense): margins, parts,
      normal-state cost (install-by) and tripped draw, with and without the crossing fixes;
  E5  what closes the 11 uA board share (bench-qualified leakage bounds), and the resulting cell share.
"""
import contextlib
import io
import math
import os

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10h as X

G, D, C, S, R = X.G, X.D, X.C, X.S, X.R
OUT = []


def pr(s=""):
    OUT.append(s)


def ua(i):
    return f"{i*1e6:.2f}"


# ------------------------------------------------------------------ constants [S datasheet / E bound / C calc / U unknown]
VEN_HI, VEN_LO = 1.1, 0.3          # TPS7A02 EN rising max / falling min [S SBVS277C 6.5]
EN_ABS = 6.0                       # TPS7A02 EN recommended max [S]
VF_BAT54_LO = 0.24                 # BAT54 VF <= 0.24 V at 0.1 mA [S]; used as the 10h-P D_EN drop
VF_BAT54_HI = 0.32                 # BAT54 VF <= 0.32 V at 1 mA [S]; D_VDD at the layer draw (conservative)
R_VDD = 220.0*1.01                 # 10f rail feed, 1 % [C]
I_LAYER = 0.30e-3                  # layer rail draw bound in the armed state (A hold incl. override 288 uA, store_r10g) [C]
VTH_N = (0.5, 1.0)                 # DMG1012T / DMG1024UV-class N-FET Vth min / max at 250 uA [S C.NFET]
VTH_P = (0.5, 1.0)                 # DMG1013T P-FET Vth [S C.PFET]
IDSS_SMALL = 1e-6                  # small-signal FET IDSS 1 uA at 20 V, 25 C, used as the bound at <= 3.8 V [E, as store_r10h]
AON_IDSS = {25: 1e-6, 55: 5e-6}    # AON5820 IDSS max at 20 V: 1 uA (TJ 25 C), 5 uA (TJ 55 C) [S AON5820 rev, p.2]
T_ROOM_HOT = 40.0                  # unpowered-house worst ambient for retention [E, assumption for the lead]
R_SER2 = 2*110e3*0.99              # R_ser2a + R_ser2b, CELL-_T readback into U_RB (GND domain) [C store_r10d]
R_CHG = 220e3*0.99                 # R_CHG_A: G_CHGA pull-up to VDD_A (Q_M_A body diode from GND) [C store_r10]
V_CLAMP = 0.30                     # clamp/body-diode drop at uA, low bound (more return current) [E]
PAIR_LEAK_25 = AON_IDSS[25]
PAIR_LEAK_HOT = AON_IDSS[25]*(AON_IDSS[55]/AON_IDSS[25])**((T_ROOM_HOT - 25)/30)   # log-interp between the two maxima [E]

V_TRIP = X.V_TRIP                  # UV_A min (tripped start)
VC_MAX = R.CELL_VMAX
D_UV10G, LEAK10G, IB10G = 13.5, 181.8e-6, 13   # store_r10g F7: install-by calc 13.5 d at 181.8 uA, accepted 13 d [C]

# 10h-P rows split by where the current returns: GND-group (PACK+ / reader loads) vs CELL--group
ROWS = [r for r in X.rows if not r[0].startswith("HSH1840")]
GND_ROWS = [r for r in ROWS if "PACK+" in r[1]]
CELLN_ROWS = [r for r in ROWS if "PACK+" not in r[1]]
I_CELLN_10HP = sum(r[3] for r in CELLN_ROWS)
I_GND_10HP = sum(r[3] for r in GND_ROWS)
assert abs(I_CELLN_10HP + I_GND_10HP - X.BOARD10HP) < 1e-12

# PACK+ (GND-referenced) loads at datasheet maxima; 10h-P set TPS22950 and TPS63802 to 0 ("PACK+ collapsed")
PACKP_LOADS = [
    # name, 25 C max, hot max, basis
    ("BQ25173 IQ_OUT (OUT 4.2 V, IN floating, CE high)", 0.6e-6, 0.8e-6, "S SLUSE48: 0.6 µA 25 °C / 0.8 µA TJ < 105 °C"),
    ("TPS22950 ISD (ON low)", 0.4e-6, 9.0e-6, "S: 0.4 µA 25 °C / 9 µA −40…85 °C (VIN 5 V)"),
    ("TPS63802 ISD into VIN (EN low)", 0.6e-6, 0.6e-6, "S: 600 nA −40…85 °C; **EN state in the tripped case is #8's [U]**"),
    ("CELL+_S and PACK+_S readback tops (10 M)", 2*VC_MAX/(10e6*0.99), 2*VC_MAX/(10e6*0.99), "C (V/10 M at 3.8 V)"),
    ("BQ FB divider R_FBT + R_FBB (PACK+ → GND)", 0.0, 0.0, "**value not in the model [U]**; ≥ 1 MΩ assumed → ≤ 3.8 µA not counted"),
]
I_PACKP_25 = sum(x[1] for x in PACKP_LOADS)
I_PACKP_HOT = sum(x[2] for x in PACKP_LOADS)


def return_capacity(vf, pair):
    """GND -> CELL- return current at a GND float vf above CELL- (crossings in parallel with the open pairs) [C]."""
    rs2 = max(vf - V_CLAMP, 0)/R_SER2           # U_RB unpowered: IN2 below V- (GND) -> input clamp conducts
    qma = max(vf - V_CLAMP, 0)/R_CHG            # Q_M_A body diode (source GND) -> G_CHGA -> R_CHG_A -> VDD_A (60 ohm)
    return rs2 + qma + pair, rs2, qma


def float_at(i_load, pair):
    lo, hi = 0.0, VC_MAX
    for _ in range(60):
        mid = (lo + hi)/2
        if return_capacity(mid, pair)[0] < i_load:
            lo = mid
        else:
            hi = mid
    return hi


def install_by(extra):
    d = D_UV10G*LEAK10G/(LEAK10G + extra)
    return d, (21 if d >= 21 else math.floor(d))


def main():
    pr("# Round 10h implementation check: shutdown topology (calculation only)\n")
    pr("No hardware was touched; nothing was ordered, built or energized. Source: store_r10h.py / store_r10g.py at 81d641d "
       "(imported). Tags: [S] datasheet, [E] estimate or bound, [C] calculation, [U] unknown.\n")
    pr("**Result: STOP.** The accepted 10h-P shutdown does not shut anything down on this topology, and no shutdown of the "
       "layers alone can bring the board share to ≤ 11 µA at datasheet maxima, because the PACK+ loads stay on the cell.\n")

    # ---------------------------------------------------------- E1
    pr("## E1. 10h-P as accepted: EN in each state\n")
    pr("Topology (store_r10d netlist): CELL+_T → F1 → TCO1 → PACK+, no switch. The pairs are on the negative side: "
       "CELL−_T → R_SH → N → R_LIM1 → L_M → R_LIM2 → P → Q_B → M → Q_A → GND. EN_x is referenced to CELL−_x "
       "(= CELL−_T through R_RET_x). So PACK+ − CELL−_x = V_cell in every state, tripped or not.\n")
    pr("| State | V_PRE − CELL−_x | PACK+ − CELL−_x | EN_x = max − V_F (BAT54C ≤ 0.24 V) | LDO |\n|---|---|---|---|---|")
    for st, vpre, vp in (("line, pairs closed", "≈ 3.78 V", f"{V_TRIP:.2f}–{VC_MAX:.2f} V"),
                         ("line, tripped", "2.2–7.6 V", f"{V_TRIP:.2f}–{VC_MAX:.2f} V"),
                         ("no line, pairs closed", "≈ GND float", f"{V_TRIP:.2f}–{VC_MAX:.2f} V"),
                         ("**no line, tripped** (the 30-day case)", "≈ GND float", f"**{V_TRIP:.2f}–{VC_MAX:.2f} V**")):
        pr(f"| {st} | {vpre} | {vp} | ≥ {V_TRIP - VF_BAT54_LO:.2f} V (≥ VEN(HI) {VEN_HI} V) | on |")
    i_en = 2*VC_MAX/(2.2e6*0.99)
    trip = X.TRIP10G + i_en
    pr(f"\nEN never falls below {V_TRIP - VF_BAT54_LO:.2f} V, so the LDOs, window ICs, amplifiers and strings stay "
       f"powered. Tripped draw = 10g {ua(X.TRIP10G)} µA + R_EN {ua(i_en)} µA = **{ua(trip)} µA → "
       f"{X.days(X.C_EOL_COLD, V_TRIP, trip):.1f} d** to 2.20 V (EOL 0 °C). The 10h STOP calculation's 10.79 µA board "
       "figure assumed PACK+ collapses; that premise is false for low-side pairs.\n")

    # ---------------------------------------------------------- E2
    pr("## E2. GND float after a trip: a GND-referenced hold cannot work\n")
    pr("With the pairs open and no line power, PACK+ loads pull GND up toward PACK+ and the return paths pull it back to "
       "CELL−. Return paths in parallel with the open pairs (all exist in the 10g netlist):\n")
    pr("| Path | Element | Current at float V_f |\n|---|---|---|")
    pr(f"| CELL−_T readback | R_ser2a + R_ser2b {R_SER2/1e3:.0f} k into U_RB IN2; U_RB unpowered, IN2 below V− (GND) → input clamp | (V_f − {V_CLAMP} V)/{R_SER2/1e3:.0f} k |")
    pr(f"| CHG_A level shift | Q_M_A body diode (source GND) → G_CHGA → R_CHG_A {R_CHG/1e3:.0f} k → VDD_A → TPS7A02 60 Ω discharge | (V_f − {V_CLAMP} V)/{R_CHG/1e3:.0f} k |")
    pr(f"| Open pairs | AON5820 off-state (DSG FET blocking) | ≤ {ua(PAIR_LEAK_25)} µA (25 °C), {ua(AON_IDSS[55])} µA (55 °C) [S] |")
    pr(f"| Override level shift | Q_LS base-collector → R_LS1 + R_LS2 → R_LG 2.0 M → VDD_A | ≤ 0.4 µA (not credited) |\n")
    vf25 = float_at(I_PACKP_25, PAIR_LEAK_25)
    vfh = float_at(I_PACKP_HOT, PAIR_LEAK_HOT)
    v_need_p = V_TRIP - 0.5*VTH_P[0]
    i_need, _, _ = return_capacity(v_need_p, PAIR_LEAK_HOT)
    pr(f"- Float with the 10g PACK+ loads: **{vf25:.2f} V** (25 °C maxima, {ua(I_PACKP_25)} µA) and **{vfh:.2f} V** "
       f"(hot maxima, {ua(I_PACKP_HOT)} µA) [C].")
    pr(f"- A GND-sensing P-FET hold (source cell+, gate GND) is off only if GND ≥ V_cell − 0.5·V_th,min = "
       f"{v_need_p:.2f} V at UV_A min. Holding the float there takes ≥ **{ua(i_need)} µA** through the return paths, "
       "all of it from the cell: more than the whole board share. An N-FET open-detector (gate GND, source CELL−) needs "
       f"≥ {VTH_N[1]:.1f} V of float; that is not guaranteed either (it is set by load leakage, not by design). "
       "**GND sensing is rejected; the hold must be command-based.**\n")

    # ---------------------------------------------------------- E3
    pr("## E3. PACK+ loads that stay on the cell (10h-P set two of them to 0)\n")
    pr("All return through the paths in E2, whose capacity at the floats above exceeds the loads, so the cell supplies "
       "their full current.\n")
    pr("| Load | 25 °C max µA | Hot max µA | Basis |\n|---|---|---|---|")
    for n, a, b, s in PACKP_LOADS:
        pr(f"| {n} | {ua(a)} | {ua(b)} | {s} |")
    pr(f"| **Total** | **{ua(I_PACKP_25)}** | **{ua(I_PACKP_HOT)}** | 10h-P counted {ua(I_GND_10HP)} |\n")
    pr("The TPS22950 hot figure alone (9 µA, only maximum published above 25 °C) nearly fills the 11 µA board share. "
       "If U_STO (TPS63802) stays enabled in the tripped state, it restarts whenever PACK+ − GND exceeds its 1.7 V UVLO "
       "rising threshold and its draw is then limited only by the return paths (≈ V_cell/110 k) [U, #8 owns U_STO EN].\n")

    # ---------------------------------------------------------- E4
    pr("## E4. Corrected hold (option C): armed = DSG_A AND DSG_B, OR line present\n")
    pr("Any trip of either layer drops both LDOs (fail-off: an unpowered layer's gates are held off by R_GS 10 M). With "
       "line power the line sense keeps both layers up, so every 10g behaviour with line present (latches, override, "
       "below-floor charging, break-before-make) is unchanged. Without line power, any trip turns the store off until "
       "line power returns (POR clears the latches: the ruled clear-on-power-loss rule).\n")
    pr("| Ref | Part | Connection |\n|---|---|---|")
    for r_, p, c in (("Q_AND", "DMG1024UV-class dual N (Vth ≤ 1.0 V) [U: MPN/stock to verify]",
                      "Q_AND1 gate G_DSGA, source CELL−_A; Q_AND2 gate G_DSGB, source = Q_AND1 drain; drain X"),
                     ("R_X", "240 k 1 %", "X → VDDF_A"),
                     ("Q_EN", "DMG1013T", "source VDDF_A, gate X, drain EN_SH (U_LDOA.EN, U_LDOB.EN)"),
                     ("R_EN", "240 k 1 %", "EN_SH → CELL−_A"),
                     ("Q_LN", "DMG1013T", "source V_PRE, gate → R_GLN → GND, drain → R_LN"),
                     ("R_GLN", "1 M", "Q_LN gate → GND"),
                     ("R_LN", "150 k 1 % (L10-4 crossing ≥ 108.9 k)", "Q_LN drain → EN_SH"),
                     ("Q_STRA, Q_STRB", "DMG1012T", "gate VDD_x, string and R_UB returns → CELL−_x (as 10h-P)")):
        pr(f"| {r_} | {p} | {c} |")
    n_c = 9
    pr(f"\n**+{n_c} parts → {X.PARTS_10G + n_c}** (10h-P's D_EN, C_EN not used: with a command hold the LDO drops only "
       "after a gate is already low, so no hold-up capacitor is needed for the PACK+ short race).\n")
    vddf_min = V_TRIP - VF_BAT54_HI - I_LAYER*R_VDD
    x_off = IDSS_SMALL*240e3*1.01
    en_off = IDSS_SMALL*240e3*1.01
    rln_lo, rln_hi, ren_lo, ren_hi = 150e3*0.99, 150e3*1.01, 240e3*0.99, 240e3*1.01
    en_line_min = 2.2*ren_lo/(ren_lo + rln_hi)
    en_line_max = (S.V_PRE_HI + VC_MAX)*ren_hi/(ren_hi + rln_lo)
    chk = [
        ("VDDF_A at UV_A min (D_VDD 0.32 V, R_VDD × 0.3 mA)", f"{vddf_min:.3f} V", "—", "C"),
        ("Q_AND1/2 V_GS armed (G_DSG ≈ VDD ≈ VDDF in dropout)", f"≥ {vddf_min:.2f} V", f"≥ V_th,max {VTH_N[1]} V ✓", "C"),
        ("Q_EN V_SG armed", f"≥ {vddf_min:.2f} V", f"≥ {VTH_P[1]} V ✓", "C"),
        ("EN_SH armed (no line)", f"≥ {vddf_min - 0.01:.2f} V", f"≥ VEN(HI) {VEN_HI} V ✓", "C"),
        ("X when disarmed: IDSS × R_X", f"≤ {x_off*1e3:.0f} mV below VDDF", f"Q_EN V_SG ≤ 0.5·V_th,min = {0.5*VTH_P[0]:.2f} V ✓", "E (IDSS bound)"),
        ("EN_SH disarmed: IDSS × R_EN", f"≤ {en_off*1e3:.0f} mV", f"≤ VEN(LOW) {VEN_LO} V ✓", "E"),
        ("EN_SH, line present, tripped (V_PRE − CELL− ≥ 2.2 V)", f"≥ {en_line_min:.2f} V", f"≥ {VEN_HI} V ✓", "C"),
        ("EN_SH, line present, max (V_PRE_HI + V_cell)", f"≤ {en_line_max:.2f} V", f"≤ {EN_ABS} V ✓", "C"),
        ("Q_LN V_SG with line (V_PRE − GND)", f"≥ {S.V_PRE_LO:.2f} V", f"≥ {VTH_P[1]} V ✓", "C"),
    ]
    pr("| Check | Value | Limit | Basis |\n|---|---|---|---|")
    for a, b, c_, d_ in chk:
        pr(f"| {a} | {b} | {c_} | {d_} |")
    arm_draw = (vddf_min + 0.6)/(240e3*0.99)*2           # R_X + R_EN at ship-level VDDF (~2.66 V)
    d_c, ib_c = install_by(arm_draw)
    pr(f"\n**Normal-state cost:** R_X and R_EN carry VDDF/240 k each while armed: {ua(arm_draw)} µA at the ship voltage → "
       f"install-by **{d_c:.1f} d → {ib_c} d** (10g {D_UV10G} → {IB10G} d accepted) ✗. The 240 k values are forced by the "
       "1 µA IDSS bound; with a bench-qualified ≤ 0.1 µA they become 2.4 M and the cost falls to "
       f"{ua(arm_draw/10)} µA ({install_by(arm_draw/10)[0]:.1f} d).\n")

    # tripped draw of option C, two variants
    i_chain = 2*IDSS_SMALL                               # Q_AND chain (VDDF_A -> R_X -> chain) + Q_EN (-> R_EN)
    pr("**Tripped draw, option C (no line, both LDOs off):**\n")
    pr("| Term | 25 °C µA | Hot µA | Basis |\n|---|---|---|---|")
    for r in CELLN_ROWS:
        if r[3] > 0:
            pr(f"| {r[0]} | {ua(r[3])} | {ua(r[3])} | 10h-P row (E bounds as 10h) |")
    pr(f"| Q_AND chain + Q_EN off (IDSS) | {ua(i_chain)} | {ua(i_chain)} | E (1 µA each) |")
    pr(f"| PACK+ loads (E3), crossings as 10g | {ua(I_PACKP_25)} | {ua(I_PACKP_HOT)} | S |")
    tot_c25 = I_CELLN_10HP + i_chain + I_PACKP_25
    tot_ch = I_CELLN_10HP + i_chain + I_PACKP_HOT
    pr(f"| **Board, option C** | **{ua(tot_c25)}** | **{ua(tot_ch)}** | vs ≤ 11 µA ✗ |")
    # C': break the crossings so PACK+ loads return only through the open pairs
    gnd25 = min(I_PACKP_25, PAIR_LEAK_25)
    gndh = min(I_PACKP_HOT, PAIR_LEAK_HOT)
    tot_p25 = I_CELLN_10HP + i_chain + gnd25
    tot_ph = I_CELLN_10HP + i_chain + gndh
    pr(f"| Option C′: crossings broken, PACK+ loads return only through the open pairs (≤ AON5820 IDSS) | "
       f"{ua(gnd25)} | {ua(gndh)} | S 1 µA 25 °C; {T_ROOM_HOT:.0f} °C log-interpolated to 5 µA at 55 °C [E] |")
    pr(f"| **Board, option C′** | **{ua(tot_p25)}** | **{ua(tot_ph)}** | vs ≤ 11 µA ✗ |\n")
    pr("C′ needs: drop the CELL−_S readback (R_ser2a/b, −2 parts; firmware loses the pair-drop reading), and block the "
       "Q_M_A body-diode path (a series diode in R_CHG_A or a reverse-blocking level shift, about +1) [C, not yet "
       "FMEA'd]. Parts ≈ " f"{X.PARTS_10G + n_c - 2 + 1} (cap 177).\n")

    # ---------------------------------------------------------- E5
    pr("## E5. What closes the 11 µA board share\n")
    q = 0.1e-6
    rows_q = [
        ("Window IC inputs at VDD = 0 (4 pins)", 4*1e-6, 4*q, "X-WIN0 bench: ≤ 0.1 µA per pin at 3.8 V, 40 °C"),
        ("TPS7A02 I_SHDN × 2", 2*1e-6, 2*q, "X-SHDN bench"),
        ("Q_STR × 2, Q_AND chain, Q_EN (IDSS at ≤ 3.8 V)", 4*1e-6, 4*q, "X-IDSS bench (or a part with a published hot maximum)"),
    ]
    pr("| Term | Bound now µA | Qualified µA | Needs |\n|---|---|---|---|")
    for a, b, c_, d_ in rows_q:
        pr(f"| {a} | {ua(b)} | {ua(c_)} | {d_} |")
    saved = sum(b - c_ for _, b, c_, _ in rows_q)
    pr(f"\nWith those three qualified, option C′ board = **{ua(tot_p25 - saved)} µA (25 °C) / {ua(tot_ph - saved)} µA "
       f"({T_ROOM_HOT:.0f} °C)** ✓ ≤ 11; R_X/R_EN become 2.4 M and install-by stays ≥ 13 d. Cell share left at "
       f"{T_ROOM_HOT:.0f} °C: {ua(X.I_BUDGET - (tot_ph - saved))} µA (budget {ua(X.I_BUDGET)} µA, EOL 0 °C); the ruled E-2x "
       "target (≤ 10 µA) fits.\n")
    pr("Without bench qualification the lowest datasheet-bound board share found is option C′ at "
       f"{ua(tot_p25)} / {ua(tot_ph)} µA, which leaves the cell ≤ {ua(X.I_BUDGET - tot_ph)} µA.\n")

    pr("## E6. Checks the ruling asked for, as they stand\n")
    pr("| Check | Status |\n|---|---|")
    pr("| Single-fault criterion | 10g ✓ unchanged (no design change committed). Option C adds only fail-off paths (an "
       "unpowered layer holds its gates off); its FMEA rows are not yet generated. |")
    pr("| Envelopes | 10g ✓ unchanged (A 6.78×, override 6.78×, B 2.12×). Option C does not touch the gate drives "
       "(gate taps only, no added gate capacitance). |")
    pr("| Restart margin | 10g 159.52 mV ✓. Q_STR in the string foot adds ≤ 12 µA × 1 Ω = 12 µV [C]. |")
    pr("| PACK+ short race | 10g ✓. With a command hold the LDOs drop only after a gate is already low; with 10h-P's "
       "PACK+ hold the race never arises because EN never falls (E1). |")
    pr(f"| Parts | option C {X.PARTS_10G + n_c} / C′ ≈ {X.PARTS_10G + n_c - 1} (cap 177) |")
    pr(f"| Board share ≤ 11 µA | ✗ at datasheet bounds (C′ {ua(tot_ph)} µA hot); ✓ only with X-WIN0/X-SHDN/X-IDSS |")
    pr(f"| Install-by ≥ 13 d | ✗ with 240 k ({ib_c} d); ✓ with 2.4 M after X-IDSS |\n")

    pr(f"<!-- summary: trip10hp_as_built {ua(trip)}; days {X.days(X.C_EOL_COLD, V_TRIP, trip):.1f}; packp25 {ua(I_PACKP_25)}; "
       f"packphot {ua(I_PACKP_HOT)}; vf25 {vf25:.2f}; vfh {vfh:.2f}; C25 {ua(tot_c25)}; Chot {ua(tot_ch)}; Cp25 {ua(tot_p25)}; "
       f"Cphot {ua(tot_ph)}; qual {ua(tot_ph - saved)}; installby_C {d_c:.1f}; parts_C {X.PARTS_10G + n_c} -->")

    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "store_r10h_en.out.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(OUT) + "\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
