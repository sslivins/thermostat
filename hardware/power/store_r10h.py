"""Round 10h (issue #9): 30-day tripped-state retention. CALCULATION ONLY, no hardware touched.

Lead ruling on 10g: after a UV trip with no line power the cell must stay >= 2.20 V for >= 30 days at worst-case temperature
and end of life; cut the 10g tripped draw (264 uA) by putting cell-fed loads behind the disconnects or into shutdown;
detectors budgeted at datasheet maximum; report the draw per net and the days to 2.20 V; part cap 175 for this item.

This script:
  H0  re-derives the 10g tripped draw item by item, grouped per supplying net, from the live 10g model objects;
  H1  states the retention budget (EOL capacitance at the cold basis, UV_A min);
  H2  shows that the HSH1840 leakage bound the model has always used (70 uA, the 72 h datasheet value [S ELX1491])
      by itself exceeds the 30-day budget at end of life, so no board change can close the rule on the current cell data;
  H3  sizes the proposed board shutdown (10h-P: LDO EN hold = V_PRE OR PACK+, per layer; string returns switched off with
      VDD_x) and its per-net tripped draw at datasheet maxima;
  H4  gives the cell self-discharge bound that would close the rule, and the UV_A that the 70 uA bound would need;
  H5  corrects the 10g t_220 figure (BOL-min capacitance was used instead of EOL).
Run on builder.mi in Docker (imports store_r10g, about 5-15 min).
"""
import contextlib
import io
import math
import os

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10g as G

D, C, Q, S, R = G.D, G.C, G.Q, G.S, G.R
OUT = []


def pr(s=""):
    OUT.append(s)


DAY = 86400.0
T_RET = 30*DAY
V_END = 2.20
T_COLD = 0.0                           # model cold basis (store_r10g recovery(), cold-charge window) [E]
H = D.H

# ------------------------------------------------------------------ H0. 10g tripped draw, item by item
items = []
for n, v, s in Q.LEAK_ITEMS:
    items.append(("Q", n, v, s))
for n, v, s in C.LEAK_ADD:
    if n in D.LEAK_DROP:
        continue
    items.append(("C", n, v, s))
items = [x for x in items if not x[1].startswith("C_FB leakage")]
for n, v, s in D.LEAK_ADD10D:
    items.append(("D", n, v, s))
items += [("trip", "I_UVA: NODE_UV_A sunk by OUTA (R_UT_A from CELL+_KA) + R_fb_A from VDD_A", C.I_UVA, "C store_r10c"),
          ("trip", "I_UVB: UVOC_B sunk (R_UT_B from CELL+_KB) + R_fb_B from VDD_B", C.I_UVB, "C store_r10c"),
          ("trip", "I_SCA: TRIP_A pull-up R_puT_A 220 k sunk", C.I_SCA, "C store_r10c")]
TRIP10G = sum(x[2] for x in items)
assert abs(TRIP10G - (D.LEAK + C.I_UVA + C.I_UVB + C.I_SCA)) < 1e-9, "item list does not reproduce the 10g trip draw"

# per-net mapping and the 10h-P tripped value (A). Keys are name prefixes. Each value: (net, value_10hP, basis)
VCELL_T = D.BA["uv"][0]                 # cell at the UV_A trip (min) -> the draw while drifting down from there
MAP = [
    ("HSH1840", "cell (internal)", None, "kept at the 72 h bound: see H2"),
    ("U_A TPS3700", "VDD_A", 0.0, "LDO_A off: VDD_A = 0 (60 Ω active discharge [S SBVS277C 6.5])"),
    ("U_B TLV6700", "VDD_B", 0.0, "LDO_B off"),
    ("String A", "CELL+_KA → STR_RTN_A", "win_in", "Q_STRA off: string floats at CELL+; IC input current only"),
    ("String B", "CELL+_KB → STR_RTN_B", "win_in", "Q_STRB off"),
    ("Level shifts", "VDD_x / V_SYS", 0.0, "unpowered (no drain-source voltage)"),
    ("BQ25173 IQ_OUT", "PACK+ / CELL+ (BAT)", 0.8e-6, "kept [S SLUSDY6, charger off, max]"),
    ("TPS22950 ISD", "PACK+", 0.0, "PACK+ collapsed (both pairs cannot close unpowered)"),
    ("TPS63802 ISD", "PACK+", 0.0, "PACK+ collapsed"),
    ("Split-rail clamp", "CELL+_S / PACK+ → ADC clamps", "rb_split", "PACK+ term 0; CELL+_S term ≤ V/10 M (10a tops)"),
    ("4 AO8810 gates", "VDD_x (AUP outputs)", 0.0, "gates at 0 V"),
    ("4 x 10 M gate-source", "gates", 0.0, "gates at 0 V"),
    ("TMP390 x 2", "VDD_A / VDD_B", 0.0, "LDO off"),
    ("SN74AUP1G97", "VDD_A / VDD_B", 0.0, "VCC = 0; input I_off counted in the NODE_UV_A / UVOC_B row"),
    ("TLV7041 SC_B", "VDD_B", 0.0, "LDO_B off"),
    ("LPV821", "VDD_B", 0.0, "LDO_B off"),
    ("TLV3011B IQ (OC", "VDD_B", 0.0, "LDO_B off"),
    ("OC pedestal", "VDD_B", 0.0, "LDO_B off"),
    ("Readback dividers", "CELL+_S, CELL−_S, M_S, PACK+", "rb", "only CELL+_S (and M_S ≤ cell) carry V/10 M"),
    ("TPS7A0233P x 2", "VDDF_A / VDDF_B", "ldo_shdn", "I_SHDN instead of I_GND"),
    ("SC_A / SC_B sense", "—", 0.0, "0 at rest"),
    ("Q_LP off", "VDD_A", 0.0, "unpowered"),
    ("Q_T_A off", "VDD_A", 0.0, "unpowered"),
    ("Q_RSTC/D", "V_SYS", 0.0, "V_SYS side"),
    ("NODE_UV_A / UVOC_B dividers", "CELL+_KA / CELL+_KB → STR_RTN_x", "aup_ioff_in",
     "R_UB bottoms moved to STR_RTN_x; NODE_UV_A / UVOC_B float to CELL+ into U_GA / U_LB inputs at VCC = 0 (I_off)"),
    ("TLV3011B SC_A IQ", "VDD_A", 0.0, "LDO_A off"),
    ("SC_A IN+ reference", "VDD_A", 0.0, "LDO_A off"),
    ("SN74AUP1G74 x 2", "VDD_A / VDD_B", 0.0, "VCC = 0 (inputs from the same rail)"),
    ("SN74AUP1G17 x 2", "VDD_A / VDD_B", 0.0, "VCC = 0"),
    ("R_PORA", "VDD_A", 0.0, "—"),
    ("R_CKA / R_CKB", "VDD_x", 0.0, "—"),
    ("SC_B reference divider", "VDD_B", 0.0, "LDO_B off"),
    ("OPA333 U_SAB", "VDD_B", 0.0, "LDO_B off"),
    ("U_SAB feedback", "VDD_B", 0.0, "—"),
    ("I_UVA", "CELL+_KA (R_UT_A) / VDD_A", 0.0, "OUTA unpowered (open drain off below 0.8 V [S SBVS190]); R_UB path open"),
    ("I_UVB", "CELL+_KB (R_UT_B) / VDD_B", 0.0, "as I_UVA"),
    ("I_SCA", "VDD_A", 0.0, "LDO_A off"),
]

# 10h-P datasheet-max terms [S where sourced; E bounds flagged]
WIN_IN_VDD0 = 1.0e-6        # TPS3700/TLV6700 INA/INB current with VDD = 0 and VIN <= 3.8 V: not specified; 1 uA per pin bound [E, X-WIN0]
AUP_IOFF = 0.5e-6           # SN74AUP1G I_off <= 0.5 uA (VCC = 0, VI 0..3.6 V; -40..85 C) [S SCES601D / SCES579J]
LDO_SHDN = 1.0e-6           # TPS7A02 I_SHDN <= 10 nA at 25 C [S SBVS277C 6.5]; no hot max: 1 uA bound per LDO [E, X-SHDN]
RB_TOP = 10e6*0.99          # readback divider tops (10a) [C]
C_VDDB_IR = 500.0           # MLCC insulation >= 500 MOhm.uF class bound [S class / E] (C_VDD_B 100 uF X5R, VDDF_B stays charged)
DMG_IDSS = 1e-6             # DMG1012T IDSS <= 1 uA at 20 V, 25 C [S]; used as the hot bound at <= 3.8 V [E]


def val10hp(key, v, vc):
    if key is None:
        return v
    if isinstance(key, float):
        return key
    if key == "win_in":                 # INA + INB of one window IC, floating to CELL+ through the string top
        return 2*WIN_IN_VDD0
    if key == "aup_ioff":
        return 2*AUP_IOFF
    if key == "aup_ioff_in":            # NODE_UV_A / UVOC_B into the U_GA / U_LB inputs, both layers
        return 2*AUP_IOFF
    if key == "rb":                     # CELL+_S and M_S
        return 2*vc/RB_TOP
    if key == "rb_split":
        return 0.0                      # the CELL+_S term is already in "rb"
    if key == "ldo_shdn":
        return 2*LDO_SHDN
    raise KeyError(key)


rows = []
unmapped = []
for src, n, v, s in items:
    m = next((x for x in MAP if n.startswith(x[0])), None)
    if m is None:
        unmapped.append(n)
        rows.append((n, "?", v, v, "unmapped: kept at the 10g value"))
        continue
    rows.append((n, m[1], v, val10hp(m[2], v, VCELL_T), m[3]))

NEW_ROWS = [
    ("Q_STRA, Q_STRB DMG1012T off (IDSS, V_DS ≤ cell)", "STR_RTN_A / STR_RTN_B", 0.0, 2*DMG_IDSS, "S 1 µA at 20 V, used as the bound [E]"),
    ("C_VDD_B 100 µF X5R insulation (VDDF_B stays charged)", "VDDF_B", 0.0, VCELL_T/(C_VDDB_IR/100.0*1e6), "S class ≥ 500 MΩ·µF"),
    ("C_VDD_A 10 µF X7R insulation", "VDDF_A", 0.0, VCELL_T/(C_VDDB_IR/10.0*1e6), "S class"),
    ("D_ENA/B BAT54C, R_ENA/B 2.2 M, C_ENA/B (EN at 0 V, anodes at 0 V)", "EN_A / EN_B", 0.0, 0.0, "C: no bias"),
]
rows += NEW_ROWS

PARTS_10G = 169                 # store_r10g full run at f09556a (F7); D.COUNTED is only rebuilt inside store_r10g.main()
N_NEW = 8
CELL_LEAK = S.PARTS["HSH1840"]["leak"]
BOARD10G = TRIP10G - CELL_LEAK
BOARD10HP = sum(r[3] for r in rows if not r[0].startswith("HSH1840"))

# ------------------------------------------------------------------ H1. budget
C_EOL_COLD = S.cell(H, T_COLD, "eol")[0]
C_EOL_25 = S.cell(H, 25.0, "eol")[0]
C_BOL_COLD = S.cell(H, T_COLD, "new")[0]
C_10G_T220 = S.combo(H)[0]*S.cold(0)[0]      # what store_r10g recovery() used
V_TRIP = D.BA["uv"][0]                        # UV_A min (earliest-low trip)
V_TRIP_B = C.BB["uv"][0]                      # UV_B min (A failed: single-fault case, info)
I_BUDGET = C_EOL_COLD*(V_TRIP - V_END)/T_RET


def days(c, v0, i):
    return c*(v0 - V_END)/i/DAY


def v_needed(c, i):
    return V_END + i*T_RET/c


# Must cost of raising UV_A (rough energy model) [C rough]: runtime at 15 C EOL scales with the usable energy above the trip.
MUST80_10G = 103.3                            # s over the 15-min line at eta 0.80, store_r10g full run (f09556a)
T_LINE = 900.0
C_MUST = S.cell(H, 15.0, "eol")[0]
E_USE = 0.5*C_MUST*(R.CELL_VMAX**2 - V_TRIP**2)


def must_after(v_new):
    de = 0.5*C_MUST*(v_new**2 - V_TRIP**2)
    p = E_USE/(T_LINE + MUST80_10G)
    return MUST80_10G - de/p


def main():
    pr("# Round 10h: 30-day tripped retention (calculation only)\n")
    pr("No hardware was touched; nothing was ordered or energised. Source: store_r10g.py at f09556a (imported, 10g state).\n")

    pr("## H0. Tripped draw in 10g, per item and supplying net (UV_A tripped, no line power)\n")
    pr("| Item | Net (10g supply) | 10g µA | 10h-P µA | 10h-P basis |")
    pr("|---|---|---:|---:|---|")
    for n, net, v, v2, b in rows:
        pr(f"| {n} | {net} | {v*1e6:.2f} | {v2*1e6:.2f} | {b} |")
    pr(f"| **Total incl. cell** | | **{TRIP10G*1e6:.1f}** | **{(BOARD10HP + CELL_LEAK)*1e6:.1f}** | |")
    pr(f"| **Board only** | | **{BOARD10G*1e6:.1f}** | **{BOARD10HP*1e6:.2f}** | |")
    pr(f"\nUnmapped items: {', '.join(unmapped) if unmapped else 'none'}.\n")

    nets = {}
    for n, net, v, v2, b in rows:
        if n.startswith("HSH1840"):
            continue
        k = net
        a, bb = nets.get(k, (0.0, 0.0))
        nets[k] = (a + v, bb + v2)
    pr("### Per supplying net (board)\n")
    pr("| Net | 10g µA | 10h-P µA |")
    pr("|---|---:|---:|")
    for k, (a, bb) in sorted(nets.items(), key=lambda x: -x[1][0]):
        if a == 0 and bb == 0:
            continue
        pr(f"| {k} | {a*1e6:.2f} | {bb*1e6:.2f} |")
    pr(f"| cell (HSH1840 72 h bound) | {CELL_LEAK*1e6:.2f} | {CELL_LEAK*1e6:.2f} |\n")

    pr("## H1. Budget\n")
    pr(f"- Capacitance at end of life, cold basis {T_COLD:.0f} °C: C = 850 F × 0.8 (tol) × {S.cold(T_COLD)[0]:.2f} (cold) × "
       f"{S.EOL_C:.2f} (EOL) = **{C_EOL_COLD:.0f} F** [S ELX1491 / E cold shape]. 25 °C EOL: {C_EOL_25:.0f} F.")
    pr(f"- Start: UV_A min {V_TRIP:.4f} V (10f +0.066 V). ΔV to 2.20 V = {(V_TRIP - V_END)*1e3:.1f} mV.")
    pr(f"- 30 d budget, everything included (cell + board): I ≤ C·ΔV/30 d = **{I_BUDGET*1e6:.2f} µA**.\n")

    pr("## H2. Days to 2.20 V\n")
    pr("| Case | C (F) | Draw µA | Days | ≥ 30 d |")
    pr("|---|---:|---:|---:|---|")
    cases = [
        ("10g as reported (BOL-min C at 0 °C, 10g draw)", C_10G_T220, TRIP10G),
        ("10g corrected to EOL (0 °C)", C_EOL_COLD, TRIP10G),
        ("10h-P board + cell 72 h bound, EOL 0 °C", C_EOL_COLD, BOARD10HP + CELL_LEAK),
        ("10h-P board + cell 72 h bound, EOL 25 °C", C_EOL_25, BOARD10HP + CELL_LEAK),
        ("10h-P board + cell 72 h bound, BOL-min 0 °C", C_BOL_COLD, BOARD10HP + CELL_LEAK),
        ("cell bound alone (board 0), EOL 0 °C", C_EOL_COLD, CELL_LEAK),
        ("10h-P board alone (cell 0), EOL 0 °C", C_EOL_COLD, BOARD10HP),
    ]
    for lab, c, i in cases:
        d = days(c, V_TRIP, i)
        pr(f"| {lab} | {c:.0f} | {i*1e6:.1f} | {d:.1f} | {G.yn(d >= 30)} |")
    d_b = days(C_EOL_COLD, V_TRIP_B, BOARD10HP + CELL_LEAK)
    pr(f"| info: layer A failed, UV_B min {V_TRIP_B:.4f} V, 10h-P + cell, EOL 0 °C | {C_EOL_COLD:.0f} | "
       f"{(BOARD10HP + CELL_LEAK)*1e6:.1f} | {d_b:.2f} | single-fault case |\n")

    i_cell_max = I_BUDGET - BOARD10HP
    v70 = v_needed(C_EOL_COLD, BOARD10HP + CELL_LEAK)
    pr("## H3. What closes the rule\n")
    pr(f"- With the 10h-P board ({BOARD10HP*1e6:.2f} µA), the cell's own self-discharge must be ≤ **{i_cell_max*1e6:.1f} µA** "
       f"equivalent between {V_TRIP:.2f} V and 2.20 V, at the worst temperature, at end of life. The only cell figure the "
       f"model holds is the 72 h leakage {CELL_LEAK*1e6:.0f} µA [S ELX1491], measured at rated voltage. That figure alone is "
       f"{CELL_LEAK/I_BUDGET:.1f}× the whole budget.")
    pr(f"- Keeping the 70 µA bound instead would need UV_A min ≥ **{v70:.3f} V**. Rough energy model at 15 °C EOL "
       f"(C {C_MUST:.0f} F, usable {E_USE:.0f} J over {T_LINE + MUST80_10G:.0f} s): Must at η 0.80 ≈ "
       f"**{must_after(v70):+.0f} s** [C rough]. Not viable.")
    pr(f"- Even a perfect board (0 µA) gives {days(C_EOL_COLD, V_TRIP, CELL_LEAK):.1f} d on the 70 µA bound.\n")

    pr("## H4. Proposed board shutdown 10h-P (not implemented; for the ruling)\n")
    pr("Per layer x ∈ {A, B}; nothing shared between layers except the two signal sources, each through its own diode:")
    pr("- **D_ENx** BAT54C (common cathode): anodes V_PRE (line) and PACK+; cathode EN_x → U_LDOx EN (today EN = IN). "
       "V_PRE 3.78 V − VF ≥ 1.1 V VEN(HI) ✓; PACK+ in a session ≥ 2.2 V − VF ✓; EN ≤ 3.8 V < 6.5 V abs ✓ [S SBVS277C 6.5].")
    pr("- **R_ENx** 2.2 M to CELL−_x (the TPS7A02 smart pull-down disconnects while EN > VEN(HI) [S 7.3.4], so it cannot "
       "discharge a held EN) and **C_ENx** 100 nF X7R: after PACK+ collapses, EN stays ≥ 1.1 V for ≥ "
       f"{0.22*math.log(2.0/1.1)*1e3:.0f} ms (≫ every layer's clearing time), so a bolted PACK+ short is cleared by the "
       "layers' own detection before the LDO can drop out.")
    pr("- **Q_STRx** DMG1012T, gate = VDD_x: the bottom of the window string and of R_UB_x returns to CELL−_x through it. "
       "Off with VDD_x = 0, so the strings and the NODE_UV/UVOC_B dividers carry no current. On-state error ≤ "
       "12 µA × 1 Ω = 12 µV at the string foot [E, X-RDS].")
    pr("- Sequence: a trip with no line power opens a pair → PACK+ collapses → EN_x falls → U_LDOx off (60 Ω active "
       "discharge) → VDD_x = 0 → Q_STRx off. The latches lose state; they power up cleared (POR_A, UVOC_B low below UVLO "
       "[store_r10d §5]), so the store stays off until line power returns and firmware grants. Ship state is the same "
       "(dark until first line power).")
    pr("- Fail modes for the FMEA: Q_STRx open → taps float high → that layer's UV lost and OV asserted (charge blocked, "
       "detectable), other layer intact; Q_STRx short / D_ENx short / EN stuck high → 10g draw (retention lost, not a "
       "hazard); EN stuck low / LDO off → that layer off (safe).")
    pr(f"- Parts: +{N_NEW} (D_EN, R_EN, C_EN, Q_STR per layer) → **{PARTS_10G + N_NEW}** vs cap 175 "
       f"({PARTS_10G + N_NEW - 175:+d} over). Dropping C_ENx (→ {PARTS_10G + N_NEW - 2}) needs the "
       "PACK+-short race analysed instead; sharing any of these across layers breaks independence.\n")

    pr("## H5. Correction to 10g\n")
    pr(f"store_r10g recovery() used C = {C_10G_T220:.0f} F (BOL tolerance-min at 0 °C) for t_220, not EOL. The 10g "
       f"'2.20 V at ≈ {days(C_10G_T220, V_TRIP, TRIP10G):.1f} d' is {days(C_EOL_COLD, V_TRIP, TRIP10G):.1f} d at EOL. "
       "Recovery times in 10g are unaffected (a larger C is the conservative side for charging time).\n")

    ok = days(C_EOL_COLD, V_TRIP, BOARD10HP + CELL_LEAK) >= 30
    pr(f"<!-- r10h: trip10g {TRIP10G*1e6:.1f} uA; board10g {BOARD10G*1e6:.1f}; board10hP {BOARD10HP*1e6:.2f}; "
       f"budget {I_BUDGET*1e6:.2f}; C_eol_cold {C_EOL_COLD:.0f}; d10hP {days(C_EOL_COLD, V_TRIP, BOARD10HP + CELL_LEAK):.1f}; "
       f"cell_max {i_cell_max*1e6:.1f}; v70 {v70:.3f}; must70 {must_after(v70):+.0f}; parts {PARTS_10G + N_NEW}; pass {ok} -->")


if __name__ == "__main__":
    main()
    print("\n".join(OUT))
