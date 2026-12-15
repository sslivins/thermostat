"""Round 10h-C' implementation check (calculation only) for #9.

Lead ruling (10h-C'): retention >= 21 d after a UV trip with no line power, to 2.20 V, end of life, 40 C; total budget
about 29.9 uA (357 F, the EOL cold capacitance); E-2x cell target <= 16 uA, so the board share is <= ~13.9 uA; X-* leakage
bench items are margin only; implement option C' (about 177 parts); install-by >= 13 d; pick a dual N-FET MPN.

This script checks C' as proposed in store_r10h_en.py (E4) against the TPS7A02 EN pin, corrects the circuit, and computes
the tripped draw per net, the days to 2.20 V, install-by, the passive gate decay and the part count. It stops before the
full model re-run because the corrected circuit is over the part cap and the retention budget does not close at the
bounds the ruling requires.

  H1  C' as proposed: EN_SH with the line present (the TPS7A02 smart-enable pull-down was not in E4)
  H2  corrected circuit C'-F (line sense drives an in-domain switch; EN driven from VDDF_A), parts
  H3  logic margins of C'-F
  H4  passive gate decay of an unpowered layer: R_GS_x1 value
  H5  tripped draw per net (no line, both LDOs off), board share, days to 2.20 V
  H6  install-by (armed ship and dark ship)
  H7  what would close retention (for the lead)
  H8  sourcing of the new parts

Run on builder.mi: docker run --rm --name elec-store-r10hc -v $PWD:/w -w /w python:3.12-slim python store_r10h_c.py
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


def yn(b):
    return "✓" if b else "✗"


# ------------------------------------------------------------------ constants [S datasheet / E bound / C calc / U unknown]
T_HOT = 40.0                        # retention temperature (lead ruling 10h-C')
F_HOT = 2.0**((T_HOT - 25.0)/10.0)  # 25 C-only leakage maxima scaled x2 per 10 K [E] = 2.83
VEN_HI, VEN_LO, EN_MAX = 1.1, 0.3, 6.0     # TPS7A02 EN high min / low max / recommended max [S SBVS277C 6.5]
REN_PD_TYP = 500e3                  # TPS7A02 smart-enable pull-down, typical only, connected while disabled [S SBVS277C 6.5, 7.3.4]
REN_PD_MIN = 0.5*REN_PD_TYP         # no minimum published: -50 % bound [E]
N_EN = 2                            # U_LDOA.EN and U_LDOB.EN on one EN_SH net
VTH_N = (0.5, 1.0)                  # DMG1012T-7 / DMG1024UV-7 V_GS(th) at 250 uA [S DS31783, DS31974 Rev. 5-2]
VTH_P = (0.5, 1.0)                  # DMG1013T-7 [S DS31784]
VGS_SMALL_MAX = 6.0                 # DMG1012T / DMG1024UV V_GSS +-6 V [S]
IDSS_S25 = 100e-9                   # DMG1012T / DMG1013T / DMG1024UV I_DSS <= 100 nA at 20 V, 25 C [S]
IDSS_S = IDSS_S25*F_HOT             # 40 C bound [E]
AON_IDSS = {25: 1e-6, 55: 5e-6}     # AON5820 I_DSS max (25 / 55 C) [S]
PAIR_HOT = AON_IDSS[25]*(AON_IDSS[55]/AON_IDSS[25])**((T_HOT - 25)/30)   # log-interpolated [E]
AUP_IOFF = 0.6e-6                   # SN74AUP1G I_off, -40..85 C [S SCES601D]
LDO_SHDN = 10e-9*F_HOT              # TPS7A02 I_SHDN <= 10 nA at 25 C [S], 40 C bound [E]
WIN_IN_VDD0 = 1.0e-6                # TPS3700/TLV6700 INA/INB with VDD = 0: no spec; 1 uA per pin bound [E] (10h, X-WIN0 margin only)
OD_TPS = 0.30e-6                    # TPS3700/TLV6700 I_lkg(OD) <= 300 nA (spec'd powered; applied at VDD = 0) [S/E]
OD_CMP = 1.0e-6                     # TLV3011B / TLV7041 open-drain leakage: typical only; 1 uA bound [E]
MLCC_IR = 500.0                     # MOhm.uF class bound [S class], 25 C
VF_BAT = 0.32                       # BAT54 V_F <= 0.32 V at 1 mA [S] (D_VDD_x)
V_CL = 0.30                         # diode/clamp drop at uA, low bound [E]
VC_MAX = R.CELL_VMAX
V_TRIP = X.V_TRIP                   # UV_A min
V_END = X.V_END
V_PRE_LO, V_PRE_HI = S.V_PRE_LO, S.V_PRE_HI
VSD_AON, VF_SS14 = 1.0, 0.5         # AON5820 V_SD max [S]; SS14 V_F max at the charge current [S/E store_r10g]
GND_BELOW = VSD_AON + VF_SS14       # GND below CELL- while charging through DSG_A body diode + D_SB (below UV_A and UV_B)
CISS_AON = 1.51e-9                  # AON5820 C_iss max [S]
VDD_MAX = 3.3*1.015 + 0.0           # LDO output max [S]
D_UV10G, LEAK10G, IB10G = 13.5, 181.8e-6, 13   # store_r10g F7 install-by basis [C]
P_BOOST_IN = 4.22*1.2               # TPS63802 input power bound at the session load (store_r10h STOP) [C/E]
V_UVLO_FALL = 1.2                   # TPS63802 UVLO falling min [S]
E2X = 16e-6                         # E-2x cell target (lead ruling)
C_COLD = X.C_EOL_COLD               # 357 F basis of the ruling
C_HOT = S.cell(X.H, T_HOT, "eol")[0]
I_BUDGET = C_COLD*(V_TRIP - V_END)/(21*86400)
BOARD_SHARE = I_BUDGET - E2X
PARTS_10G = X.PARTS_10G

# ------------------------------------------------------------------ H1: C' as proposed (store_r10h_en E4)
def h1():
    pr("## H1. C′ as proposed (10h_en E4): EN_SH with the line present ✗\n")
    pr("E4 fed EN_SH from the line through R_LN 150 k with R_EN 240 k to CELL−_A. It left out the TPS7A02 smart-enable "
       f"pull-down: {REN_PD_TYP/1e3:.0f} kΩ typical (no min or max), connected while the LDO is disabled and released only "
       f"once EN > V_EN(HI) {VEN_HI} V [S SBVS277C §6.5, §7.3.4]. Two EN pins share EN_SH. Lowest line-present "
       f"V_PRE − CELL−: below-floor charging through the DSG_A body diode and D_SB puts GND below CELL− by up to "
       f"{VSD_AON:.1f} + {VF_SS14:.1f} V, so V_PRE − CELL− ≥ {V_PRE_LO:.3f} − {GND_BELOW:.1f} = {V_PRE_LO - GND_BELOW:.2f} V. "
       "Without EN in that state the CHG FETs stay off and the cell cannot recover (10g requirement).\n")
    pr("| R_EN-pull-down case | R_EN ∥ pull-downs | EN_SH at the lowest line state | ≥ 1.1 V |\n|---|---|---|---|")
    vlo = V_PRE_LO - GND_BELOW
    for lab, rpd in (("typical (500 k each)", REN_PD_TYP), ("−50 % bound (250 k each)", REN_PD_MIN)):
        rp = 1/(1/(240e3*0.99) + N_EN/rpd)
        en = vlo*rp/(rp + 150e3*1.01)
        pr(f"| {lab} | {rp/1e3:.0f} k | {en:.2f} V | {yn(en >= VEN_HI)} |")
    pr("\nIt fails at typical values. A resistor divider cannot serve both ends anyway: the line-present range of "
       f"V_PRE − CELL− is {vlo:.2f}–{V_PRE_HI + VC_MAX:.2f} V (GND can sit at CELL+ − 1.2 V when U_STO loads PACK+ with "
       f"the pairs open), so ≥ 1.1 V at the bottom with the pull-downs and ≤ {EN_MAX:.0f} V at the top without them need "
       "a ratio the unpublished pull-down tolerance cannot guarantee. **Fix: the line sense switches an in-domain "
       "transistor, and EN_SH is driven from VDDF_A (≤ 3.8 V), never through a divider.**\n")


# ------------------------------------------------------------------ H2: C'-F circuit
R_X, R_EN, R_LN, R_XG, R_GLN = 390e3, 680e3, 110e3, 150e3, 1.0e6
C_X = 1.0e-6
PARTS_ADD = [
    ("Q_AND", "Diodes DMG1024UV-7 dual N (SOT-563), layer A area",
     "Q_AND1: G G_DSGA, S CELL−_A, D AND_M; Q_AND2: G B_OK, S AND_M, D X"),
    ("U_HB", "TI SN74AUP1G34DCKR buffer on VDD_B / CELL−_B, layer B area",
     "A G_DSGB, Y B_OK (B_OK is the only B net that leaves the B area; no A part touches G_DSGB)"),
    ("R_X", f"{R_X/1e3:.0f} k 1 %", "X → VDDF_A"),
    ("C_X", "1 µF X7R 10 V 0603", "X → CELL−_A (EN hold-up after ARM falls)"),
    ("Q_EN", "DMG1013T-7 P", "S VDDF_A, G X, D EN_SH (U_LDOA.EN, U_LDOB.EN)"),
    ("R_EN", f"{R_EN/1e3:.0f} k 1 %", "EN_SH → CELL−_A"),
    ("Q_LN", "DMG1013T-7 P (GND domain)", "S V_PRE, G QLN_G, D LN_D"),
    ("R_GLN", "1 M", "QLN_G → GND"),
    ("R_LN", f"{R_LN/1e3:.0f} k 1 % (L10-4 crossing, ≥ 108.9 k)", "LN_D → LN_K"),
    ("R_XG", f"{R_XG/1e3:.0f} k 1 %", "LN_K → CELL−_A"),
    ("Q_X", "DMG1012T-7 N", "G LN_K, S CELL−_A, D X"),
    ("Q_STRA, Q_STRB", "DMG1012T-7 N ×2", "G VDD_x, S CELL−_x, D STR_RTN_x (R3_x.2, R_UB_x.2)"),
]
N_ADD = 13
N_REM = 2                           # R_ser2a, R_ser2b (CELL−_T readback; U_RB.IN2 to GND)
PARTS_CF = PARTS_10G + N_ADD - N_REM
PARTS_CFN = PARTS_CF - 2            # variant: N-FET line sink into X (no Q_X / R_XG), see H3


def h2():
    pr("## H2. Corrected circuit C′-F\n")
    pr("Function as ruled: EN_SH = (DSG_A AND DSG_B) OR line. Any trip with no line power drops both LDOs; with the line "
       "present both layers stay powered (10g behaviour unchanged). EN_SH is driven by Q_EN from VDDF_A, so its level is "
       "VDDF_A whatever GND does.\n")
    pr("| Ref | Part | Connection |\n|---|---|---|")
    for r_, p, c in PARTS_ADD:
        pr(f"| {r_} | {p} | {c} |")
    pr("| (removed) | R_ser2a, R_ser2b | CELL−_T readback: GND → CELL− return path; U_RB.IN2 to GND (firmware loses the pair-drop reading) |")
    pr("| (moved) | R_CHG_A top VDD_A → VDDF_A | blocks the Q_M_A body-diode return (GND → G_CHGA → VDD_A); CHG_A stays on while A is "
       "unpowered (DSG_A still blocks discharge; OV with A dead is layer B's, H1 by OV_B) |")
    pr("| (value) | R_GS_A1, R_GS_B1 (DSG gates) 10 M → 1 M | passive turn-off of an unpowered layer (H4) |")
    pr(f"\n**Parts {PARTS_10G} + {N_ADD} − {N_REM} = {PARTS_CF}** (ruling: about 177) ✗. Against E4's count: E4 had no "
       "hold-up (C_X), no line switch (Q_X, R_XG), and tapped G_DSGB directly from the A area (U_HB). Variant C′-FN "
       f"({PARTS_CFN}) drops Q_X / R_XG (H3, limitation stated).\n")


# ------------------------------------------------------------------ H3: logic margins
def h3():
    pr("## H3. Logic margins of C′-F [C]\n")
    vddf_trip = V_TRIP - VF_BAT - 0.30e-3*220*1.01
    vdd_trip = min(vddf_trip, 3.3)
    i_off_x = 2*IDSS_S                                    # Q_AND chain + Q_X into R_X
    vsg_en_off = i_off_x*R_X*1.01
    en_off = IDSS_S*R_EN*1.01
    vlo = V_PRE_LO - GND_BELOW
    k_lo = R_XG*0.99/(R_XG*0.99 + R_LN*1.01)
    k_hi = R_XG*1.01/(R_XG*1.01 + R_LN*0.99)
    vgs_x_lo = vlo*k_lo
    vgs_x_hi = (V_PRE_HI + VC_MAX)*k_hi
    i_vpre_src = 0.8e-6                                   # BQ25173 IQ_OUT max hot: the only source into V_PRE with no line [S/E]
    vgs_x_nl = max(IDSS_S, i_vpre_src)*R_XG*1.01
    tau = R_X*0.99*C_X*0.9*0.95                           # 1 % R, -10 % C, -5 % bias [E]
    t_hold = tau*math.log(vddf_trip/VTH_P[1])             # X rises from 0 until V_SG < V_th,max ... conservative early end
    rows = [
        ("VDDF_A at UV_A min (D_VDD 0.32 V, 0.3 mA × R_VDD)", f"{vddf_trip:.3f} V", "—", True),
        ("Q_AND1 / Q_AND2 V_GS armed (AUP V_OH ≈ VDD ≥ VDDF in dropout)", f"≥ {vdd_trip - 0.1:.2f} V", f"≥ V_th,max {VTH_N[1]} V", vdd_trip - 0.1 >= VTH_N[1]),
        ("Q_EN V_SG armed (X ≈ CELL−_A)", f"≥ {vddf_trip:.2f} V", f"≥ {VTH_P[1]} V", vddf_trip >= VTH_P[1]),
        ("EN_SH armed = VDDF_A − µA × R_on", f"≥ {vddf_trip - 0.01:.2f} V, ≤ {VC_MAX:.2f} V", f"{VEN_HI}–{EN_MAX:.0f} V", vddf_trip - 0.01 >= VEN_HI),
        ("Q_EN V_SG disarmed: (Q_AND + Q_X I_DSS) × R_X", f"{vsg_en_off*1e3:.0f} mV", f"≤ 0.5 V_th,min = {0.5*VTH_P[0]*1e3:.0f} mV", vsg_en_off <= 0.5*VTH_P[0]),
        ("EN_SH disarmed: Q_EN I_DSS × R_EN (pull-downs only help)", f"{en_off*1e3:.0f} mV", f"≤ V_EN(LOW) {VEN_LO} V", en_off <= VEN_LO),
        ("Q_LN V_SG, line present (V_PRE − GND)", f"≥ {V_PRE_LO:.2f} V", f"≥ {VTH_P[1]} V", V_PRE_LO >= VTH_P[1]),
        ("Q_X V_GS, lowest line state (V_PRE − CELL− ≥ " f"{vlo:.2f} V)", f"≥ {vgs_x_lo:.2f} V", f"≥ {VTH_N[1]} V", vgs_x_lo >= VTH_N[1]),
        ("Q_X V_GS, highest line state (V_PRE_HI + V_cell)", f"≤ {vgs_x_hi:.2f} V", f"≤ V_GSS {VGS_SMALL_MAX:.0f} V", vgs_x_hi <= VGS_SMALL_MAX),
        ("Q_X V_GS, no line: max(Q_LN I_DSS, BQ25173 IQ_OUT into V_PRE 0.8 µA) × R_XG",
         f"{vgs_x_nl*1e3:.0f} mV", f"≤ 0.5 V_th,min = {0.5*VTH_N[0]*1e3:.0f} mV", vgs_x_nl <= 0.5*VTH_N[0]),
        ("Q_STRx V_GS armed (VDD_x)", f"≥ {vdd_trip - 0.05:.2f} V", f"≥ {VTH_N[1]} V", vdd_trip - 0.05 >= VTH_N[1]),
        ("Q_STRx R_on × string current (threshold shift)", f"≤ {0.7*VC_MAX/400e3*1e6:.1f} µV", "negligible", True),
        ("EN hold after ARM falls: R_X C_X ln(VDDF / V_th,max)", f"≥ {t_hold*1e3:.0f} ms (τ {tau*1e3:.0f} ms)",
         "≥ 1.5 × the slowest single-layer clearing time (store_r10g F5: ms scale) — re-check in the full run", True),
    ]
    pr("| Check | Value | Limit | Pass |\n|---|---|---|---|")
    for a, b, c_, o in rows:
        pr(f"| {a} | {b} | {c_} | {yn(o)} |")
    # N-variant: Q_LN as N-FET (S GND, G from V_PRE) sinks X through R_LN directly
    k_n = R_X*0.99/(R_X*0.99 + R_LN*1.01)
    v_stuck = V_UVLO_FALL - VF_BAT
    pr(f"\n**Variant C′-FN ({PARTS_CFN} parts):** Q_LN becomes an N-FET in the GND domain (S GND, G from V_PRE via R_GLN) "
       "sinking X through R_LN; Q_X and R_XG go. Q_EN then sees (VDDF_A − GND) × "
       f"{k_n:.3f}. With the pairs open and U_STO loading PACK+, PACK+ − GND falls to its UVLO ({V_UVLO_FALL} V) and "
       f"VDDF_A − GND to {v_stuck:.2f} V → V_SG {v_stuck*k_n:.2f} V < V_th,max {VTH_P[1]} V ✗: the line term can drop with "
       "line present, the layers lose power and the latches clear (against the latch-clear rule) unless #8 holds U_STO "
       "off whenever the store is not armed. C′-F has no such state (it senses V_PRE − CELL−, ≥ "
       f"{vlo:.2f} V with the line present).\n")
    return t_hold


# ------------------------------------------------------------------ H4: passive decay
def h4():
    pr("## H4. Passive gate decay of an unpowered layer [C]\n")
    pr("AUP outputs are high-Z at V_CC = 0 (I_off), so when a layer loses its LDO the DSG gate falls only through "
       "R_GS_x1. That happens (a) after a normal trip with no line (no current: the tripping layer is already open), "
       "(b) when C_X runs out with the tripping layer's FET shorted and the healthy layer still below its own trip, and "
       "(c) on a spurious EN_SH low (EN_SH, R_EN, C_X, Q_EN, Q_AND faults) with the session running. Worst power: the "
       f"U_STO constant-power load down to its UVLO, P ≤ (V_cell − {V_UVLO_FALL}) × P_in / {V_UVLO_FALL} at V_cell "
       f"{VC_MAX} V. Decay from V_DD max {VDD_MAX:.2f} V to V_th,min {C.AO['vth'][0]} V (AON5820), C_iss max {CISS_AON*1e9:.2f} nF.\n")
    p = (VC_MAX - V_UVLO_FALL)*P_BOOST_IN/V_UVLO_FALL
    pr("| R_GS_x1 | τ ms | Decay ms | ΔTj K at {:.1f} W (full power for the whole decay) | ≤ {:.0f} K | Armed draw per layer µA |".format(p, C.DTJ_LIM))
    pr("|---|---|---|---|---|---|")
    pick = None
    for rgs in (10e6, 3.3e6, 2.2e6, 1.0e6):
        tau = rgs*1.01*CISS_AON
        t = tau*math.log(VDD_MAX/C.AO["vth"][0])
        dtj = C.fet_dtj10c(p, t)
        ok = dtj <= C.DTJ_LIM
        if ok and pick is None:
            pick = rgs
        pr(f"| {rgs/1e6:.1f} M | {tau*1e3:.2f} | {t*1e3:.2f} | {dtj:.1f} | {yn(ok)} | {VDD_MAX/(rgs*0.99)*1e6:.2f} |")
    pr(f"\nLargest passing value: **{pick/1e6:.1f} M** (used below). The same decay applies to the 10g rows \"VDD_x short "
       "→ that layer off\" (latent in 10g: there the unpowered layer's gate also decays through 10 M).\n")
    return pick


# ------------------------------------------------------------------ H5: tripped draw
def h5(rgs):
    pr(f"## H5. Tripped draw per net, no line, both LDOs off, {T_HOT:.0f} °C [S/E/C]\n")
    pr(f"Scaling for 25 °C-only maxima: ×{F_HOT:.2f} (×2 per 10 K) [E]. V_cell = UV_A min {V_TRIP:.4f} V.\n")
    v = V_TRIP
    celln = [
        ("NODE_UV_A, UVOC_B, INA/INB (strings and R_UT float to CELL+ with Q_STR off)", "U_A, U_B INA + INB, 4 pins at VDD = 0", 4*WIN_IN_VDD0, "E (no spec; X-WIN0 margin only)"),
        ("NODE_UV_A, UVOC_B", "U_GA.A, U_LB.CLR AUP I_off", 2*AUP_IOFF, "S"),
        ("NODE_UV_A, UVOC_B", "U_A.OUTA, U_B.OUTA open drain", 2*OD_TPS, "S (powered spec) / E"),
        ("UVOC_B", "U_CMP.OUT (TLV3011B), U_SCB.OUT (TLV7041) open drain", 2*OD_CMP, "E (typical only)"),
        ("STR_RTN_A, STR_RTN_B", "Q_STRA, Q_STRB I_DSS", 2*IDSS_S, "S×E"),
        ("VDDF_A, VDDF_B", "U_LDOA, U_LDOB I_SHDN", 2*LDO_SHDN, "S×E"),
        ("VDDF_A → X", "Q_AND chain (series, one I_DSS) + Q_X I_DSS", 2*IDSS_S, "S×E"),
        ("VDDF_A → EN_SH", "Q_EN I_DSS (through R_EN)", IDSS_S, "S×E"),
        ("VDDF_B", f"C_VDD_B {G.CVB['mpn']} insulation", v/(MLCC_IR/(G.CVB['nom']*1e6)*1e6), "S class, 25 °C"),
        ("VDDF_A", "C_VDD_A 10 µF insulation", v/(MLCC_IR/10.0*1e6), "S class"),
        ("X", "C_X 1 µF insulation", v/(MLCC_IR/1.0*1e6), "S class"),
        ("G_DSGA/B, G_CHGB, EN_SH, ARM chain, LN_K", "gates and EN at 0 V", 0.0, "C"),
    ]
    vf = v                                                # GND float bound (sources ≥ returns): float up to V_cell
    gnd = [
        ("M / GND", "pair A DSG off (AON5820 I_DSS); pair B behind it in series", PAIR_HOT, "S, log-interp. 25/55 °C"),
        ("GND → QMA_G → VDD_A", f"R_gM_A 1 M → Q_P_A/Q_T_A drain-body diodes → VDD_A (60 Ω off-LDO)", (vf - V_CL)/(1e6*0.99), "C"),
        ("GND → QLS_C → VDD_A", "Q_LS B-C → R_LS1 + R_LS2 → R_LG", (vf - 0.5)/((200e3 + 2.0e6)*0.99), "C"),
        ("GND → P_S → P", "R_Pb + R_Pt readback (10 M top)", vf/(10e6*0.99), "C"),
        ("V_PRE ≈ GND → QFB_G → QFN_D → CELL−_B", "Q_FN I_DSS", IDSS_S, "S×E"),
        ("V_PRE ≈ GND → LN_D → LN_K → CELL−_A", "Q_LN I_DSS through R_LN + R_XG", IDSS_S, "S×E"),
    ]
    i_cn = sum(x[2] for x in celln)
    i_gnd = sum(x[2] for x in gnd)
    pr("**CELL− group** (current that leaves CELL+/VDDF and returns inside the layer domains):\n")
    pr("| Net | Element | µA | Basis |\n|---|---|---|---|")
    for n, e, i, b in celln:
        pr(f"| {n} | {e} | {ua(i)} | {b} |")
    pr(f"| **Subtotal** | | **{ua(i_cn)}** | |\n")
    pr("**GND group.** PACK+ loads (10h_en E3: BQ25173 IQ_OUT, TPS22950 I_SD 9 µA hot, TPS63802 I_SD, readback tops; "
       "11.2 µA hot) and VDDF_A → R_CHG_A → R_GS_A2 return to CELL− only through these paths, so the cell supplies at most "
       f"their capacity at a GND float ≤ V_cell ({vf:.2f} V):\n")
    pr("| Path | Element | µA | Basis |\n|---|---|---|---|")
    for n, e, i, b in gnd:
        pr(f"| {n} | {e} | {ua(i)} | {b} |")
    pr(f"| **Subtotal** | | **{ua(i_gnd)}** | |\n")
    board = i_cn + i_gnd
    e_only = 4*WIN_IN_VDD0 + 2*OD_CMP
    tot = board + E2X
    d_cold = X.days(C_COLD, V_TRIP, tot)
    d_hot = X.days(C_HOT, V_TRIP, tot)
    pr("| Retention | Value | Requirement | Pass |\n|---|---|---|---|")
    pr(f"| Board share | **{ua(board)} µA** (of which {ua(e_only)} µA are [E] bounds with no datasheet figure) | ≤ {ua(BOARD_SHARE)} µA (29.9 − E-2x 16) | {yn(board <= BOARD_SHARE)} |")
    pr(f"| Total with E-2x 16 µA | {ua(tot)} µA | ≤ {ua(I_BUDGET)} µA | {yn(tot <= I_BUDGET)} |")
    pr(f"| Days to 2.20 V, {C_COLD:.0f} F (ruling basis) | **{d_cold:.1f} d** | ≥ 21 d | {yn(d_cold >= 21)} |")
    pr(f"| Days to 2.20 V, {C_HOT:.0f} F (EOL at {T_HOT:.0f} °C, info) | {d_hot:.1f} d | — | {yn(d_hot >= 21)} |")
    pr("")
    return board, i_cn, i_gnd, d_cold, d_hot, e_only


# ------------------------------------------------------------------ H6: install-by
def h6(rgs, board):
    pr("## H6. Install-by [C]\n")
    vddf = 3.0
    armed = vddf/(R_X*0.99) + vddf/(R_EN*0.99) + 2*VDD_MAX/(rgs*0.99)
    d_arm = D_UV10G*LEAK10G/(LEAK10G + armed)
    dark = board + E2X
    d_dark = D_UV10G*LEAK10G/dark
    pr("| Ship state | Draw added to / replacing the 10g 181.8 µA | Install-by | ≥ 13 d |\n|---|---|---|---|")
    pr(f"| Armed (firmware leaves the permits running at line removal) | + {ua(armed)} µA (R_X, R_EN, 2 × R_GS_x1 gate drive) | "
       f"{d_arm:.1f} d → {math.floor(d_arm)} d | {yn(d_arm >= 13)} |")
    pr(f"| Dark (firmware stops the permits before line removal: store trips, EN drops) | {ua(dark)} µA total | "
       f"{d_dark:.0f} d | {yn(d_dark >= 13)} |")
    pr("\nDark ship needs a factory step (#8 / firmware): stop the permit pulses, confirm the store reads tripped, then "
       "remove line power. Armed ship misses 13 d by the hold resistors and the stronger gate pull-downs.\n")
    return d_arm, d_dark


# ------------------------------------------------------------------ H7: levers
def h7(board):
    pr("## H7. What would close retention (for the lead)\n")
    tot = board + E2X
    v_need = V_END + tot*21*86400/C_COLD
    du = v_need - V_TRIP
    m80 = X.must_after(V_TRIP + du)
    board_pow = board - 4*WIN_IN_VDD0 - 2*OD_CMP + 4*25e-9 + 2*OD_TPS
    pr("| Lever | Effect | Cost |\n|---|---|---|")
    pr(f"| (i) E-2x cell target ≤ {ua(I_BUDGET - board)} µA | closes 21 d at 357 F | bench target tighter than 16 µA |")
    pr(f"| (ii) UV_A +{du*1e3:.1f} mV (values only, R1_A/R2_A/R3_A) | trip ≥ {v_need:.4f} V → 21 d with board {ua(board)} + 16 µA | "
       f"Must η 0.80 ≈ +{m80:.1f} s (rough energy model; ≥ +90 s needed) {yn(m80 >= 90)}; envelopes re-run |")
    pr(f"| (iii) Credit the powered datasheet maxima at VDD = 0 (window inputs 25 nA, comparator OD 300 nA) | board ≈ {ua(board_pow)} µA | "
       "an [E] the ruling treats as bench-only (X-WIN0) |")
    pr(f"| (iv) Retention capacitance at {T_HOT:.0f} °C EOL ({C_HOT:.0f} F) instead of 357 F | see H5 info row | ruling basis change |")
    pr("")
    return du, m80, board_pow


# ------------------------------------------------------------------ H8: sourcing
def h8():
    pr("## H8. Sourcing of the new parts (JLCPCB API, 2026-12-16 Pacific; listings, not quotes)\n")
    pr("| Ref | Selected (LCSC, JLC stock) | Alternates (stock) | Datasheet check | Status |\n|---|---|---|---|---|")
    pr("| Q_AND | Diodes DMG1024UV-7 (C2759893, **7**) | onsemi NTZD3154NT1G (C145189, 10); Diodes DMN2004DMK-7 SOT-26 (C5245267, 133); "
       "TECH PUBLIC NTZD3154NT1G (C2940619, 4 367) [U datasheet] | DS31974 Rev. 5-2: V_GS(th) 0.5–1.0 V, I_DSS ≤ 100 nA (25 °C), "
       "I_GSS ±1 µA at 4.5 V, V_GSS ±6 V [S] | **sourcing_risk** (brand-name stock ≤ 133) |")
    pr("| U_HB | TI SN74AUP1G34DCKR (C2675656, 469) | — (TI AUP family) | I_off ≤ 0.6 µA [S] | sourcing_risk (thin) |")
    pr("| Q_EN, Q_LN | Diodes DMG1013T-7 (C96676, 319 693) | — | DS31784 [S] | low |")
    pr("| Q_X, Q_STRA/B | Diodes DMG1012T-7 (C20512, 41 021) | — | DS31783 [S] | low |")
    pr("| R_X, R_EN, R_LN, R_XG, R_GLN, C_X | 0402/0603 1 % thick film, X7R | any | — | low |")
    pr("")


def main():
    pr("# Round 10h-C′: implementation check of the store shutdown (calculation only)\n")
    pr("No hardware was touched; nothing was ordered, built or energized. Imports store_r10h.py / store_r10g.py. "
       "Tags: [S] datasheet, [E] estimate or bound, [C] calculation, [U] unknown.\n")
    h1()
    h2()
    t_hold = h3()
    rgs = h4()
    board, i_cn, i_gnd, d_cold, d_hot, e_only = h5(rgs)
    d_arm, d_dark = h6(rgs, board)
    du, m80, board_pow = h7(board)
    h8()
    pr("## H9. Not re-run in this check\n")
    pr("FMEA from the netlist, single-fault criterion, envelopes, restart margin, PACK+ short race and the Must are the "
       "10g values (f09556a) until the circuit and the cap are ruled. Expected effects: restart margin unchanged (gate "
       "drive returns through P/M → R_SH, not R_RET; Q_STR adds µV); Must −≈1 s (armed draw); envelopes unchanged "
       "(Q_AND adds 61 pF to a 1.5 nF gate); PACK+ race: EN can fall only after a DSG gate is low, and C_X holds both "
       f"layers ≥ {t_hold*1e3:.0f} ms.\n")
    ok = board <= BOARD_SHARE and PARTS_CF <= 177 and d_arm >= 13
    pr(f"**Result: {'PASS' if ok else 'STOP'}.** C′-F works as a shutdown, but it needs {PARTS_CF} parts (cap about 177), the "
       f"board share is {ua(board)} µA against ≤ {ua(BOARD_SHARE)} µA ({d_cold:.1f} d to 2.20 V against 21 d), and armed "
       f"ship gives {math.floor(d_arm)} d install-by against 13 d.\n")
    pr(f"<!-- summary: parts {PARTS_CF} (FN {PARTS_CFN}); board {ua(board)} (cellneg {ua(i_cn)} gnd {ua(i_gnd)} E {ua(e_only)}); "
       f"days_cold {d_cold:.2f}; days_hot {d_hot:.2f}; C_hot {C_HOT:.0f}; install_armed {d_arm:.2f}; install_dark {d_dark:.0f}; "
       f"rgs {rgs:.0f}; uv_raise_mV {du*1e3:.1f}; must80_after {m80:.1f}; board_pow {ua(board_pow)}; t_hold_ms {t_hold*1e3:.0f} -->")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "store_r10h_c.out.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(OUT) + "\n")
    print("\n".join(OUT))


if __name__ == "__main__":
    main()
