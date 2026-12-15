#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11b models (docs/cr3-va-fault-plan.md rev 11b). CALCULATIONS, NOT MEASUREMENTS.

Rev 11b answers the rev 11a parts-review RETURN (#8 7724990187) with simpler circuits (lead direction: replace tight
timing proofs with structural circuits):
 - Hold-off: U152 TPS389001 + CT caps + MR stretcher replaced by U152A / U152B TPS3808G01 with CT = VDD (internal
   delay 180-420 ms, no capacitor), cascaded (RESET_A -> MR_B). A handshake latch L (LVC1G74, PRE = TRIP_N, CLR =
   HOLD_OK) holds MR_A low until HOLD_OK (buffered RESET_B) has asserted, so capture does not rest on any pulse width.
   U90 EN = BRANCH_ON' AND HOLD_OK AND /Q_L (U157 LVC1G11). OFF >= 2 x 180 ms after MR_A release.
 - Fail-dark: Q158 P-FET in series with R_PC, ON only while PERM is clear; after closure the bulk is fed only by the
   bypass, so a failed-open bypass makes the bulk fall at any load until SD fires at a crest. BPF clocks on SD_HI AND
   BP_DLYs (Schmitt-buffered BP_CMD delay). Q154 -> MMBT5401 (150 V) with E-B clamp, R_B = R_BE = 10 k (V_SD = 2 V_EB),
   collector 47 k into the SD node clamped to the Z152 rail (BZX84C4V7, SD <= 5.5 V).
 - First second: CHAIN split (CHAIN_A = BP_OK AND PERM for Q150a, CHAIN_B = VRA_B AND PERM for Q150b); the LMR38020 EN
   pull-up is sourced from BP_DLYs, so an open EN-hold diode cannot release the buck. Chain drivers BSS123 (100 V).
 - Re-arm: TPS3808G01 limits (+/-2 %, hysteresis 3 % max, I_SENSE +/-25 nA), no credit for the typical SENSE delay.
 - Persistent fault: trip cap 0.5668 A (R97 115 k / R98 90.9 k) buys DP margin; P_CAP stays 1.28 W (UX luminance floor).
 - State D: WIN RC supplied from ISL_OK and reset by Q161 on ISL_OK low; ceiling onset billed 7 ms after the enable;
   U117 D = WIN_N so the island cannot be armed during WIN.
Sections (env R11B, default "H SD R F RA S2 G2 D2 W Q2 N C"); "BL" runs the DP (rev 10 section B) with the rev 11b trip;
"D" runs rev 10 section D (state D) at the rev 11b P_CAP and onset. Run on Linux (fork pools)."""
import os
import math
import sys
from multiprocessing import Pool

os.environ.setdefault("PCAP", "1.28")          # rev 11a set point kept: 1.20 W would cut rest-awake luminance to 218 cd/m2 (< 250 UX floor)
os.environ.setdefault("R10ONSET", "0.007")     # rev 11b ceiling onset after the enable (section W)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import va_rev11a as A        # noqa: E402
R11, R10, VF, RW, VS, R9 = A.R11, A.R10, A.VF, A.RW, A.VS, A.R9
SECT = set(os.environ.get("R11B", "H S3 SD R F RA G2 D2 W Q2 N E C").split())
K = {}
VMAXL = A.VMAXL

# ================================================================ rev 11b constants ([verify] = pre-freeze hold)
TRIP_CAP_B = 0.5668                    # A, trip max cap (R97 115 k / R98 90.9 k 0.1 %)
# U156a / U156b TPS3808G01 (SBVS050N 6.5): V_IT 0.405 V +/-2 %, hysteresis 3 % max, I_SENSE +/-25 nA; divider 1 M / 30.9 k 0.1 %
R_RA_T, R_RA_B = 1.0e6, 30.9e3
R_RA_TH = R_RA_T * R_RA_B / (R_RA_T + R_RA_B)
V_RA_TOL_B = 0.02 + 0.002 + 25e-9 * R_RA_TH / 0.405
A.V_RA_TOL = V_RA_TOL_B
A.V_RA_FALL = (A.V_RA_NOM * (1 - V_RA_TOL_B), A.V_RA_NOM * (1 + V_RA_TOL_B))
A.V_RA_RISE_MAX = A.V_RA_FALL[1] * 1.03
V_RA_FALL, V_RA_RISE_MAX = A.V_RA_FALL, A.V_RA_RISE_MAX
T_D_CTOPEN = (0.012, 0.028)            # TPS3808 t_d, CT open (SBVS050N 6.6)
T_D_CTVDD = (0.180, 0.420)             # TPS3808 t_d, CT = VDD
# Q154 MMBT5401LT1G: R_B (base to bulk) 10 k / R_BE 10 k 1 %; V_EB(on) billed 0.45-0.90 V over temperature and the
# SD current range [verify onsemi MMBT5401 fig. V_BE(on)]; threshold across the bypass = V_EB (R_B + R_BE) / R_BE
A.V_EB = (0.45, 0.90)
A.DIV_SD = 2.0
A.V_SD = (A.V_EB[0] * A.DIV_SD * 0.98, A.V_EB[1] * A.DIV_SD * 1.02)
V_SD = A.V_SD
DELTA_DET = 0.25                       # V, SD overdrive billed for a guaranteed fire at a crest (needs ~0.02 V, h_FE >= 20)
# Z152 rail: BZX84C4V7LT1G (4.4-5.0 V at 5 mA [verify onsemi]); BAT54 V_F <= 0.32 V at 1 mA (Nexperia)
VZ152 = (4.4, 5.0)
VF_BAT54_1MA = 0.32
VZ152_IN = 5.5                         # SN74LVC14A recommended V_I max
# SN74LVC14A / 74LVC2G14 Schmitt thresholds, envelope of the 3.0 V and 4.5 V / 5.5 V columns (V_CC 4.4-5.0 V lies between
# the 3.0-3.6 and 4.5-5.5 V bands: [verify] interpolation) : V_T+ 1.3-3.6 V, V_T- 0.6-2.0 V
VTP = (1.3, 3.6)
VTN = (0.6, 2.0)
# SD_OK stretch: 220 k 1 % + 100 nF X7R 10 %, charged through BAT54 (diode-OR of SD_HI, CLR_ALL) to Z152 - V_F
A.C_ST, A.R_ST = 100e-9, 220e3
A.T_ST = (A.R_ST * 0.99 * 100e-9 * 0.9 * math.log((VZ152[0] - 0.4) / VTN[1]),
          A.R_ST * 1.01 * 100e-9 * 1.1 * math.log(VZ152[1] / VTN[0]))
T_ST = A.T_ST
# BP_DLY: 22 k 1 % + 1 uF X7R 10 % from BP_CMD (V_OH Z152 - 0.1 V), fast fall through D158 BAT54, U167 Schmitt
R_DLY = 22e3
T_DLY = (R_DLY * 0.99 * 1e-6 * 0.9 * math.log(VZ152[1] / (VZ152[1] - VTP[0])),
         R_DLY * 1.01 * 1e-6 * 1.1 * math.log((VZ152[0] - 0.1) / (VZ152[0] - 0.1 - VTP[1])))
# Q158 SI2309CDS-T1-GE3 (-60 V P-FET, SOT-23) in series with R_PC: R_DS(on) <= 0.345 ohm at -10 V, 0.45 at -4.5 V
# [verify Vishay SI2309CDS], billed 0-0.6 ohm hot; gate 100 k G-S || Z153 12 V, 47 k to the Q160 BSS123 drain
R_QPC_MAX = 0.6
I_QPC = (math.sqrt(2) * VMAXL - 12.0) / (47e3 * 0.99)       # line-side gate-network current while Q158 is on (precharge)
_rpm0 = A.r_pc_path_max


def r_pc_path_max_b(vrms, n_pc=2):
    return _rpm0(vrms, n_pc) + R_QPC_MAX


A.r_pc_path_max = r_pc_path_max_b
A.I_UP = A.I_UP + I_QPC
I_UP = A.I_UP
# bypass turn-on bound: SUD50P06-15 Q_g <= 60 nC [verify Vishay 68986] from >= 96 uA gate current (bulk >= 13.3 V, 47 k)
Q_G150, I_G150_MIN = 60e-9, (V_RA_FALL[0] - 8.8) / 47e3
T_BP_ON = Q_G150 / I_G150_MIN
# rev 11b: U151 V_DD and the RESET151 pull-up move from the bulk-fed Z151 rail (47 k from the bulk; Z151 removed) to the
# line-fed Z152 rail, so the bulk-side leak is the two U156 dividers + an allowance (LMR38020 shutdown current, bulk
# electrolytic leakage <= 0.01 CV class, board leakage) [verify bulk C type and LMR38020 I_SD at schematic].
# i_leak_sd (upper bound) sets the SD clear time; i_floor (lower bound, dividers only) the zero-load latch time; the
# race and phase (a) keep the rev 11a 2 mA bill (larger = conservative there).
LEAK_ALLOW = 0.25e-3
T_HOLD_PU = 2 * T_D_CTVDD[1]           # U152A then U152B after V_SYS valid
CEIL_ONSET = float(os.environ["R10ONSET"])


def i_floor(v):
    return 2 * v / ((R_RA_T + R_RA_B) * 1.001)


def i_leak_sd(v):
    return 2 * v / ((R_RA_T + R_RA_B) * 0.999) + LEAK_ALLOW


def crest_min(vrms):
    return math.sqrt(2) * vrms - 2 * A.VD_MAX


def p_half_energy():
    """Largest bulk energy drawn in one half-cycle in any normal state: the TX-burst level (10 ms bursts cover a whole
    half-cycle) billed continuous, plus the branch inrush I_OS max x VBUCK for 3 ms, plus the bulk-side leak."""
    rb = max(RW.scen(n, VF.P_CAP)[1] for n in ("B10", "D", "E2", "BRX")) / RW.ETA
    pos = RW.P_OS / RW.ETA
    return rb, pos


# ================================================================ H. hold-off at the pins (brief item 1, finding F1)
def sec_H():
    print("## H. Minimum OFF: U152A / U152B TPS3808G01 (CT = VDD) with the handshake latch L (F1, item 1)\n")
    print("```\nU153 LVC1G11 (V_SYS):  MR̅_A = OC_OK ∧ TRIP̅ ∧ Q̅_L\nU152A TPS3808G01: VDD = V_SYS, SENSE = V_SYS divider, "
          "CT = VDD, MR̅ = MR̅_A, RESET (OD) = RESET_A\nU152B TPS3808G01: VDD = V_SYS, SENSE = V_SYS divider, CT = VDD, MR̅ = "
          "RESET_A (direct; MR̅ internal 70–90 k pull-up), RESET (OD, 100 k) = RESET_B\nU166 74LVC2G14 (two inverters in "
          "series): HOLD_OK = RESET_B buffered (Schmitt input)\nU168 LVC1G74 (L): PRE̅ = TRIP̅, CLR̅ = HOLD_OK, D = GND, CLK = "
          "GND; Q̅_L\nU157 LVC1G11: U90 EN = BRANCH_ON′ ∧ HOLD_OK ∧ Q̅_L  (100 k EN pull-down)\n```\n")
    vdd = 3.0
    print("| Pin / level | Worst value | Threshold | Margin |\n|---|---|---|---|")
    print(f"| MR̅_A low (LVC1G11 V_OL ≤ 0.10 V at ≤ 100 µA; MR̅ pull-up ≤ {3.6 / 70e3 * 1e6:.0f} µA) | 0.10 V | "
          f"V_IL 0.3 V_DD = {0.3 * vdd:.2f} V at V_SYS 3.0 V | **{0.3 * vdd - 0.10:+.2f} V** |")
    print(f"| MR̅_A high (V_OH ≥ V_CC − 0.1 V) | {vdd - 0.1:.2f} V | V_IH 0.7 V_DD = {0.7 * vdd:.2f} V | {vdd - 0.1 - 0.7 * vdd:+.2f} V |")
    print(f"| MR̅_B low = RESET_A V_OL ≤ 0.4 V at 1 mA (actual ≤ {3.6 / 70e3 * 1e3:.3f} mA) | 0.40 V | V_IL {0.3 * vdd:.2f} V | "
          f"{0.3 * vdd - 0.4:+.2f} V |")
    print(f"| RESET_B into U166 (Schmitt, no slew limit): low ≤ 0.40 V; high = V_SYS through 100 k | 0.40 V / {vdd:.1f} V | "
          f"V_T− min 0.6 V / V_T+ max 2.2 V (3 V column) | {0.6 - 0.4:+.2f} V / {vdd - 2.2:+.2f} V |")
    print(f"| U90 EN with HOLD_OK or Q̅_L low (U157 V_OL at ≤ 1 µA) | ≤ 0.10 V | TPS2553 V_IL 0.66 V | **+0.56 V** |\n")
    print("**Capture sequence (no pulse-width premise).** TRIP̅ low ≥ the LVC1G74 PRE̅ minimum width sets L (and the 2-FF "
          "retry). Q̅_L = 0 drops U90 EN through U157 at once, and holds MR̅_A low **until HOLD_OK is low**, i.e. until "
          "RESET_B has asserted at its pin. RESET_B can only assert after MR̅_B = RESET_A is low, i.e. after RESET_A has "
          "asserted at its pin. Only then does L clear (CLR̅ = HOLD_OK); MR̅_A stays low while OC_OK = 0 (2-FF retry). "
          "Each MR̅ input is therefore held low until the downstream RESET pin has answered; neither the TPS3808 t_w "
          "(typical only) nor its MR̅→RESET delay (typical only) is credited. The CT pins are tied to VDD: the delay is "
          "internal, with no capacitor state to discharge.\n")
    off = 2 * T_D_CTVDD[0]
    print("| Interval | Bound | Source |\n|---|---|---|")
    print(f"| MR̅_A release → RESET_A release | {T_D_CTVDD[0] * 1e3:.0f}–{T_D_CTVDD[1] * 1e3:.0f} ms | t_d, CT = VDD (SBVS050N 6.6) |")
    print(f"| RESET_A release (= MR̅_B release) → RESET_B release | {T_D_CTVDD[0] * 1e3:.0f}–{T_D_CTVDD[1] * 1e3:.0f} ms | same |")
    print(f"| **OFF after MR̅_A release (OC_OK rise)** | **≥ {off * 1e3:.0f} ms** (vs DP horizon 300 ms: {(off - 0.3) * 1e3:+.0f} ms) "
          "| datasheet minimum × 2 |")
    print(f"| OFF after the trip | ≥ (TRIP̅ release → OC_OK rise, ≥ 1 DRV period) + {off * 1e3:.0f} ms | 2-FF retry + timer |")
    print(f"| Power-up hold after V_SYS valid | ≤ {T_HOLD_PU * 1e3:.0f} ms (A then B) | t_d max × 2 |\n")
    print("| # | Case / single fault | Outcome |\n|---|---|---|")
    rows = [
        ("E5", "SUP_OK low with TRIP̅ low (either release order)", "L set or both outputs high: MR̅_A low until HOLD_OK low; "
         f"OFF ≥ {off * 1e3:.0f} ms after the last of OC_OK / TRIP̅ / L releases"),
        ("E10", "OC_OK stuck 1 (U124 failed)", f"L captures every TRIP̅: OFF ≥ {off * 1e3:.0f} ms after each trip (DP holds)"),
        ("E15", "Partial V_SYS ramp", "U90 is in UVLO (IN rising 2.35–2.45 V) below 2.35 V; at V_SYS ≥ 2.35 V all LVC parts "
         "(1.65 V min) and both TPS3808 (1.7 V min) are specified and RESET_A / RESET_B are asserted while SENSE is below "
         "threshold and for t_d after; HOLD_OK low → EN low. **Premise:** U90 IN (VBUCK) ≤ V_SYS + 0.3 V [verify at "
         "schematic]; below 1.65 V the 100 k pull-down holds EN ≤ 0.10 V (no I_off credit is needed: U90 is in UVLO)"),
        ("E16a", "U152A stuck released (RESET_A never asserts)", "MR̅_B never low → HOLD_OK never falls → L never clears → "
         "EN low for good: **fail-dark** (`min_off_stuck`)"),
        ("E16b", "U152B stuck released / U166 stuck high", "L never clears: **fail-dark**"),
        ("E16c", "U152A or U152B stuck asserted / U166 stuck low", "EN low: fail-dark"),
        ("E16d", "L stuck clear (Q̅_L = 1)", "MR̅_A follows OC_OK ∧ TRIP̅: OFF rests on the 2-FF retry (≥ 1 DRV period "
         "≫ 0.3 s) plus the TPS3808 chain once MR̅_A is seen; latent → P-OC8"),
        ("E16e", "L stuck set", "EN low: fail-dark"),
        ("E17", "Minimum-width TRIP̅ pulse", "captured by L (PRE̅ width, ns) → handshake as above: OFF ≥ "
         f"{off * 1e3:.0f} ms"),
        ("E18", "U157 stuck high", "latent, no VA effect alone; `en_gate` diagnostic (as rev 11a)"),
    ]
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")
    print()
    K["R11B-OFF-MIN"] = f"{off * 1e3:.0f}"
    K["R11B-HOLD-PU"] = f"{T_HOLD_PU * 1e3:.0f}"


# ================================================================ SD. fail-dark (brief item 2, finding F2)
def _race(a):
    """Failed-open bypass, Q158 off: bulk starts at a crest just below the SD threshold (gap = vsd) and is fed by
    nothing. Load = constant bulk power p, plus the branch inrush pos for 3 ms starting at t_inr, plus leak. Returns the
    bulk at the first instant the gap exceeds vsd + DELTA_DET, and the minimum bulk before it."""
    vrms, vsd, vd, C, p, pos, t_inr, leak = a
    w = 2 * math.pi * RW.F
    n = 4000
    dt = 1 / (RW.F * n)
    t = 0.25 / RW.F                            # a crest of |sin|
    vpk = math.sqrt(2) * vrms - 2 * vd
    vc = vpk - vsd
    vmin = vc
    for k in range(int(3.0 / dt)):
        tt = t + k * dt
        pl = p + (pos if t_inr <= k * dt < t_inr + 0.003 else 0.0)
        vc -= (pl / max(vc, 1.0) + leak) * dt / C
        vmin = min(vmin, vc)
        vb = abs(math.sqrt(2) * vrms * math.sin(w * tt)) - 2 * vd
        if vb - vc >= vsd + DELTA_DET:
            return a + (vc, vmin, k * dt)
        if vc < 1.0:
            break
    return a + (vc, vmin, None)


def sec_SD():
    print("## SD. Bypass-fail detection and the fail-dark latch (F2, item 2)\n")
    print("```\nQ158 SI2309CDS (P, −60 V): S = bridge (+), D → R_PC → bulk; G–S 100 k ‖ Z153 12 V; G → 47 k → Q160 BSS123 "
          "(gate = PERM̅, Z152 logic)\n      Q158 is ON only while PERM is clear (precharge); after the closure the bulk is "
          "fed only by the bypass.\nQ154 MMBT5401: E = bridge (+), B → R_B 10 k → bulk, B–E R_BE 10 k ‖ D159 BAT54 (E-B "
          "reverse clamp); C → 47 k → SD node (100 k to GND, D157 BAT54 to Z152)\nU164 SN74LVC14A (Z152): SD → SD̅ → SD_HI; "
          "SD_HI and CLR_ALL → D160 / D161 → 100 nF ‖ 220 k → SD_OK;\n      PERM CLR̅ wired-AND (VRA_A, D154 VRA_B, D155 BP_OK,"
          " D156 BPF̅) → CLR_ALL → CLR̅s → U161a CLR̅\nU161a PERM: CLK = SD_OK, D = 1, CLR̅ = CLR̅s   U162b: BP_CMD = BP_OK ∧ PERM"
          "\nBP_CMD → 22 k ‖ D158 → 1 µF → U167 (2 × Schmitt) → BP_DLYs → 100 k → LMR38020 EN (holds D150 BP_OK, D152 VRA_B, "
          "Q153 BPF)\nU162a: BPF_CLK = SD_HI ∧ BP_DLYs → U161b BPF (CLR̅ = Z152 POR only) → Q153 (buck EN), D156 (PERM clear)\n```\n")
    vpk_max = math.sqrt(2) * VMAXL - 2 * A.VD_MIN
    sd_max = VZ152[1] + VF_BAT54_1MA
    i_clamp = (vpk_max - VZ152[0]) / (47e3 * 0.99)
    i_rb = (vpk_max - 0.0) / (10e3 * 0.99)
    print(f"V_SD = V_EB × 2 = **{V_SD[0]:.3f}–{V_SD[1]:.3f} V** across the bypass. Stretch T_ST {T_ST[0] * 1e3:.1f}–"
          f"{T_ST[1] * 1e3:.1f} ms; BP_DLY {T_DLY[0] * 1e3:.1f}–{T_DLY[1] * 1e3:.1f} ms; bypass turn-on ≤ {T_BP_ON * 1e3:.2f} ms "
          f"(Q_g {Q_G150 * 1e9:.0f} nC at ≥ {I_G150_MIN * 1e6:.0f} µA).\n")
    print("| Stress / level | Worst | Rating / threshold | Margin |\n|---|---|---|---|")
    print(f"| Q154 V_CE (collector ≥ 0 V, emitter ≤ bridge crest {vpk_max:.1f} V; TVS residual see §Q2) | ≤ {vpk_max:.1f} V "
          f"(≤ 77.4 V at a TVS clamp) | V_CEO 150 V | {150 - vpk_max:+.1f} V ({150 - 77.4:+.1f} V) |")
    print(f"| Q154 V_EB reverse (bulk above bridge (+)), D159 clamp | ≤ 0.8 V | V_EBO 5 V | +4.2 V |")
    print(f"| D159 / R_B current (bulk {vpk_max:.1f} V, bridge 0 V: double fault only; healthy ≤ 2 body diodes) | ≤ "
          f"{i_rb * 1e3:.2f} mA, R_B ≤ {vpk_max ** 2 / 9.9e3:.2f} W pulse | BAT54 200 mA; R_B 0805 0.125 W (pulse) | flag: "
          "continuous only with both bypass body diodes open |")
    print(f"| SD node into U164 (clamped to Z152 max {VZ152[1]} V + BAT54 {VF_BAT54_1MA} V) | ≤ {sd_max:.2f} V | V_I max 5.5 V "
          f"(SN74LVC14A recommended) | **{VZ152_IN - sd_max:+.2f} V** |")
    print(f"| Clamp current into Z152 | ≤ {i_clamp * 1e3:.2f} mA | Z152 zener (absorbs; rail rises ≤ r_z × I) | — |")
    hi_min = min(VZ152[0], (V_RA_FALL[0]) * 100 / 147)
    print(f"| SD node high at a fire (bridge ≥ V_RA min {V_RA_FALL[0]:.2f} V) | ≥ {hi_min:.2f} V | V_T+ max {VTP[1]} V | "
          f"{hi_min - VTP[1]:+.2f} V |")
    rbp = A.R_BP
    ipk = A.vprime(VMAXL) / A.r_bypass_min(VMAXL)
    print(f"| Healthy closed bypass: drop ≤ I_pk {ipk:.2f} A × R_BP {rbp * 1e3:.0f} mΩ | ≤ {ipk * rbp:.3f} V | V_SD min "
          f"{V_SD[0]:.3f} V | **{V_SD[0] - ipk * rbp:+.3f} V** |")
    print(f"| Bypass on before BPF can clock | t_on ≤ {T_BP_ON * 1e3:.2f} ms | BP_DLY min {T_DLY[0] * 1e3:.1f} ms | "
          f"×{T_DLY[0] / T_BP_ON:.0f} |\n")
    K["R11B-SD-VI"] = f"{VZ152_IN - sd_max:+.2f}"
    K["R11B-SD-CLOSED"] = f"{V_SD[0] - ipk * rbp:+.3f}"
    # ---- structural race condition
    rb, pos = p_half_energy()
    th = 0.5 / RW.F
    e_hc = rb * th + pos * 0.003 + A.I_LEAK * 50.0 * th
    print("**Temporal invariant (failed-open bypass after a closure).** With Q158 off and the bypass open, nothing feeds "
          "the bulk, so it falls monotonically and the bypass gap at each crest grows. SD fires at the first crest where "
          "the gap exceeds V_SD + δ (δ = "
          f"{DELTA_DET} V overdrive billed). The preceding crest had gap < V_SD max + δ, so at the firing crest the bulk is ≥ "
          "crest − V_SD max − δ − Δ_hc, where Δ_hc is the largest one-half-cycle droop. If that exceeds V_RA max, U156 cannot "
          "have cleared PERM, BP_CMD and BP_DLYs are still high, and BPF_CLK = SD_HI ∧ BP_DLYs latches. Δ_hc: TX-burst level "
          f"{rb:.3f} W (bulk) for the whole half-cycle + branch inrush {pos:.3f} W for 3 ms + leak 2.0 mA → ≤ "
          f"**{e_hc * 1e3:.1f} mJ** per half-cycle, C min {A.C_MIN * 1e6:.0f} µF.\n")
    print("| Line VAC | Crest min | Start (crest − V_SD max − δ) | Bulk after Δ_hc | V_RA max | Margin |\n|---|---|---|---|---|---|")
    worst = 1e9
    for v, _ in RW.SUP:
        c = crest_min(v)
        v1 = c - V_SD[1] - DELTA_DET
        v2 = math.sqrt(max(v1 ** 2 - 2 * e_hc / A.C_MIN, 0.0))
        m = v2 - V_RA_FALL[1]
        worst = min(worst, m)
        print(f"| {v} | {c:.2f} V | {v1:.2f} V | {v2:.2f} V | {V_RA_FALL[1]:.2f} V | **{m:+.2f} V** |")
    K["R11B-RACE-MARGIN"] = f"{worst:+.2f}"
    print(f"\nWith the rev 11a divider (×4, V_SD max {0.85 * 4 * 1.02:.2f} V) the 17.5 VAC row would be "
          f"{math.sqrt(max((crest_min(17.5) - 0.85 * 4 * 1.02 - DELTA_DET) ** 2 - 2 * e_hc / A.C_MIN, 0)) - V_RA_FALL[1]:+.2f} V; "
          "the ×2 divider is what closes the race at the lowest line.\n")
    # ---- sampled cross-check
    jobs = []
    for v, _ in RW.SUP:
        for vsd in V_SD:
            for vd in (A.VD_MIN, A.VD_MAX):
                for C in (A.C_MIN, A.C_MAX):
                    for p in (0.1, 0.5, 1.0, 1.5, 2.0, 2.5, rb):
                        for ti in (None, 0.0, 0.004):
                            jobs.append((v, vsd, vd, C, p, pos if ti is not None else 0.0, ti if ti is not None else 9.0,
                                         A.I_LEAK))
    with Pool() as pool:
        rr = pool.map(_race, jobs, chunksize=4)
    print(f"Sampled cross-check ({len(jobs)} runs: 6 lines × V_SD min/max × V_D min/max × C min/max × 7 bulk powers 0.1 … "
          f"{rb:.2f} W × inrush none / at 0 / at 4 ms; 4000 steps per cycle; fire = gap ≥ V_SD + δ at any instant):\n")
    print("| Line VAC | Lowest bulk at fire | Margin to V_RA max | Longest time to fire | Runs not fired in 3 s |\n|---|---|---|---|---|")
    for v, _ in RW.SUP:
        sub = [r for r in rr if r[0] == v]
        fired = [r for r in sub if r[-1] is not None]
        lo = min(r[-3] for r in fired)
        print(f"| {v} | {lo:.2f} V | {lo - V_RA_FALL[1]:+.2f} V | {max(r[-1] for r in fired) * 1e3:.1f} ms | "
              f"{len(sub) - len(fired)} |")
    K["R11B-RACE-SAMPLED"] = f"{min(r[-3] for r in rr if r[-1] is not None) - V_RA_FALL[1]:+.2f}"
    tz = A.C_MAX * (V_SD[1] + DELTA_DET) / i_floor(V_RA_FALL[1])
    pmin = RW.REST_DARK / RW.ETA
    tdk = A.C_MAX * ((crest_min(VMAXL) + 2 * A.VD_MAX) ** 2 - (crest_min(VMAXL) - V_SD[1] - DELTA_DET) ** 2) / 2 / pmin
    print(f"\n**Zero load.** The bulk-side floor (U156 dividers alone) is ≥ {i_floor(V_RA_FALL[1]) * 1e6:.1f} µA at "
          f"V_RA max, so SD fires within ≤ {tz:.0f} s even with the buck unloaded (at the lowest real rail load, REST_DARK "
          f"{RW.REST_DARK:.3f} W, ≤ {tdk * 1e3:.0f} ms); the line VA meanwhile is I_UP only (nothing is fed through the "
          "bypass). **The failed-open bypass therefore goes dark at any load, including zero**, and the latch holds until AC "
          "is removed (Z152 POR).\n")
    K["R11B-ZERO-LOAD-T"] = f"{tz:.0f}"
    print("**Normal closure cannot clock BPF.** BPF_CLK needs BP_DLYs, which rises ≥ "
          f"{T_DLY[0] * 1e3:.1f} ms after BP_CMD; the bypass conducts within {T_BP_ON * 1e3:.2f} ms, after which the gap is "
          "the bypass drop (≤ "
          f"{ipk * rbp:.3f} V < V_SD min). The buck EN pull-up is BP_DLYs itself, so the bulk carries no buck load until the "
          "bypass has conducted. Every path that opens the bypass (BP_OK, VRA_A, VRA_B, BPF) clears PERM, which drops "
          "BP_CMD and, through D158, BP_DLYs in ≤ 1 µs.\n")
    print("**Below 17.5 VAC** (a sag outside the line range) the invariant needs crest > V_RA max + V_SD max + δ + Δ_hc ≈ "
          f"{V_RA_FALL[1] + V_SD[1] + DELTA_DET + 3.0:.1f} V; a failed-open bypass may cycle there and latches at the first "
          "closure after the line returns to ≥ 17.5 VAC.\n")


# ================================================================ R. precharge, closure and first light
def sec_R():
    print("## R. Precharge, SD-qualified closure and first light\n")
    rpc = 2 * A.R_PC1 * (1 + A.R_PC_TOL) + R_QPC_MAX
    print(f"Path R max = source + fuse (17.5 VAC) + R_S + R_PC + Q158 {R_QPC_MAX} Ω; slow-corner ODE (R max, C max, V_D "
          f"max; larger R and C both lengthen the clear) with the bulk-side leak bounded above by the two U156 dividers + "
          f"{LEAK_ALLOW * 1e3:.2f} mA allowance at V′ ({i_leak_sd(A.vprime(VMAXL)) * 1e3:.3f} mA at 33 VAC; U151 now on the "
          "line-fed Z152 rail, Z151 and its 47 k bulk feed removed). A larger leak holds the crest current above V_SD longer "
          f"(the rev 11a 2 mA bill never clears at 33 VAC with the ×2 divider). SD threshold V_SD min {V_SD[0]:.3f} V across "
          f"R_PC + Q158; stretch T_ST {T_ST[0] * 1e3:.1f}–{T_ST[1] * 1e3:.1f} ms (220 k); BP_DLY {T_DLY[0] * 1e3:.1f}–"
          f"{T_DLY[1] * 1e3:.1f} ms (22 k).\n")
    print("| Line VAC | Leak bound | SD last above V_SD min | + stretch max = SD_OK | vs T_bp max |\n|---|---|---|---|---|")
    worst = 0.0
    for v, s in RW.SUP:
        R = A.r_pc_path_max(v)
        lk = i_leak_sd(A.vprime(v))
        _, _, last = A.pre_ode(v, R, A.C_MAX, A.VD_MAX, lk, 1.5, rpc=(rpc, (V_SD[0],)))
        ls = last.get(V_SD[0], 0.0)
        assert ls < 1.4, f"SD does not clear at {v} VAC"
        tsd = ls + T_ST[1]
        worst = max(worst, tsd)
        print(f"| {v} | {lk * 1e3:.3f} mA | {ls * 1e3:.0f} ms | {tsd * 1e3:.0f} ms | {(A.T_BP[1] - tsd) * 1e3:+.0f} ms |")
    tcl = max(A.T_BP[1], worst)
    t_run = tcl + T_DLY[1]
    held = t_run + 0.020 + 0.020 + 1.30 + 0.050
    rail = t_run + 0.020 + T_HOLD_PU + 0.020 + 1.30 + 0.050
    print(f"\nClosure ≤ max(T_bp max {A.T_BP[1]:.3f}, SD_OK {worst:.3f}) = **{tcl:.3f} s**; buck enabled ≤ BP_DLY max later: "
          f"{t_run:.3f} s.\n")
    print("| First light after an AC return | Sum | Limit |\n|---|---|---|")
    print(f"| V_SYS held up by the store | {t_run:.3f} + SHED poll 0.020 + EN_LOST poll 0.020 + epoch 1.30 + BL_EN 0.050 = "
          f"**{held:.2f} s** | ≤ 2.0 s: {'pass' if held <= 2.0 else 'FLAG'} |")
    print(f"| V_SYS restarted (store empty) | {t_run:.3f} + soft start 0.020 + U152A/B power-up {T_HOLD_PU:.3f} + 0.020 + 1.30 + "
          f"0.050 = **{rail:.2f} s** | ≤ 3.3 s (UX P-IR): {'pass' if rail <= 3.3 else 'FLAG'} |\n")
    K["R11B-CLOSURE"] = f"{tcl:.3f}"
    K["R11B-FL-HELD"] = f"{held:.2f}"
    K["R11B-FL-RAIL"] = f"{rail:.2f}"


# ================================================================ F. first second single-fault table (item 3, F3)
def _lp_job(a):
    """Loaded precharge: buck runs from the bulk whatever EN says (LMR38020 EN ignored / EN-VIN bridge), bulk fed only
    through R_PC + Q158 (PERM never sets under load), from 0 V. Load: state D (TX bursts + 3 ms inrush) or B10 burst level
    continuous. Window mode (nm ending in 'w'): the load is on only for W_LP after BP_OK and VRA_B both allow it (t >=
    T_bp min and bulk >= V_RA min), i.e. BP_DLYs stuck high with Q162 + EN released, until BPF latches on SD_HI."""
    nm, v, s, cm, rm, T, tm = a
    rb = RW.RS * rm + 2 * A.R_PC1 * (1 - A.R_PC_TOL)
    if nm.startswith("D"):
        base, peak, per, blen, extra, _ = RW.scen("D", VF.P_CAP)
        ld0 = RW.bursts(base, peak, per, blen, 0.0, ((0.0, 0.003, RW.P_OS),))
    else:
        pk = RW.scen("B10", VF.P_CAP)[1]
        ld0 = lambda t, vc: pk          # noqa: E731
    if nm.endswith("w"):
        st = {"t1": None}

        def ld(t, vc):
            if st["t1"] is None:
                if t >= A.T_BP[0] and vc >= V_RA_FALL[0]:
                    st["t1"] = t
                else:
                    return 0.0
            return ld0(t - st["t1"], vc) if t - st["t1"] < W_LP else 0.0
    else:
        ld = lambda t, vc: ld0(t - 0.5, vc)     # noqa: E731
    r = RW.sim(v, s, rb, RW.C0 * cm, ld, T=T, vc0=0.0, t_meas=tm)
    return a + (r["va"], r["vmin"])


W_LP = 0.025          # s, BP_DLYs stuck high: load from the enable until BPF latches (first crest with SD_HI + 2 half-cycles)
# Q162 SI2309CDS in series with the LMR38020 VIN (S = bulk, D = VIN), G-S 100 k || Z154 12 V, 47 k to Q163 BSS123 (gate =
# BP_DLYs). R_DS(on) billed 0.6 ohm hot as Q158 [verify]
R_Q162 = 0.6


def sec_F():
    print("## F. First second: single-fault table incl. loaded precharge and CHAIN shorts (F3, item 3)\n")
    print("Method as rev 11a §F: phase (a) ≤ ½ C_max V′² + V′ I_LEAK 0.6 s on the smallest precharge R; phase (b) after "
          "an SD-qualified closure with error e_c; I_UP at its peak (now incl. the Q158 gate network "
          f"{I_QPC * 1e3:.2f} mA: I_UP {I_UP * 1e3:.2f} mA). e_c (SD-gated) = V_SD max × R_path max / R_PC min + 2 (V_D max − "
          f"V_D min) = **{A.e_sd(17.5):.2f} V** (rev 11a 6.37 V).\n")
    ec_sd, ec_sd1 = A.e_sd(17.5), A.e_sd(17.5, n_pc=1)
    ode = {v: A.vprime(v) - A.v_at(v, A.T_BP[0]) for v, _ in RW.SUP}
    rows = [
        ("Intact", 2, lambda v: ec_sd, "closure = PERM (SD_OK) ∧ BP_OK (CHAIN_A) ∧ VRA_B (CHAIN_B)"),
        ("One R_PC shorted", 1, lambda v: ec_sd1, "SD-gated, one R_PC"),
        ("Q150a or Q150b shorted; Z150 / Z150b open", 2, lambda v: ec_sd, "other FET on its own chain, needs PERM"),
        ("**CHAIN_A or CHAIN_B shorted to GND** (one P-FET on)", 2, lambda v: ec_sd, "other chain still needs PERM (split "
         "gate drive)"),
        ("**CHAIN_A bridged to CHAIN_B**", 2, lambda v: ec_sd, "both FETs follow (BP_OK ∨ VRA_B) ∧ PERM: PERM in both"),
        ("Q151 / Q157 shorted; U151 RESET or U156b stuck released", 2, lambda v: ec_sd, "PERM still SD-gated"),
        ("Q156 or Q159 shorted (PERM switch of one chain)", 2, lambda v: ec_sd, "other chain needs PERM"),
        ("U156a stuck released", 2, lambda v: ec_sd, "PERM clocked only by SD_OK; cleared by D154 / D155"),
        ("**D150 or D152 open** (rev 11a D151 removed)", 2, lambda v: ec_sd, "buck EN pull-up and Q162 both from "
         "BP_DLYs: no buck load before BP_CMD"),
        ("**LMR38020 EN ignored / EN–VIN bridge**", 2, lambda v: ec_sd, "Q162 (series, gate = BP_DLYs) blocks VIN until "
         "the SD-qualified closure"),
        ("**Q162 or Q163 shorted**", 2, lambda v: ec_sd, "EN still held by D150 / D152 / BP_DLYs pull-up / Q153"),
        ("SD stuck low (SD_OK clocks once after CLR̅ releases)", 2, lambda v: ode[v], "closure ≥ T_bp min, e_c from the ODE"),
    ]
    print("| Single fault | Rule | worst e_c | **VA (worst line)** | vs 16.5 / 17 |\n|---|---|---|---|---|")
    worst = 0.0
    for nm, npc, ecf, rule in rows:
        best = None
        for v, _ in RW.SUP:
            va = A.bound(v, A.r_pc_path_min(v, npc), ecf(v))[0]
            if best is None or va > best[0]:
                best = (va, v, ecf(v))
        va, v, ec = best
        worst = max(worst, va)
        print(f"| {nm} | {rule} | {ec:.2f} V | **{va:.2f}** ({v} VAC) | {16.5 - va:+.2f} / {17 - va:+.2f} |")
        if nm == "Intact":
            K["R11B-F-INTACT"] = f"{va:.2f}"
    # ---- loaded precharge (sampled, no closure credit)
    jobs = [(nm, v, s, cm, rm, T, tm) for nm in ("D", "B10", "Dw", "B10w") for v, s in RW.SUP for cm, rm in RW.CORN
            for T, tm in ((1.2, 0.0), (2.6, 1.0))]
    with Pool() as pool:
        rr = pool.map(_lp_job, jobs, chunksize=2)
    lp = {}
    for nm in ("D", "B10", "Dw", "B10w"):
        f1 = max((r for r in rr if r[0] == nm and r[6] == 0.0), key=lambda r: r[7])
        f2 = max((r for r in rr if r[0] == nm and r[6] == 1.0), key=lambda r: r[7])
        lp[nm] = (f1, f2)
    bw = max(lp["Dw"][0][7], lp["B10w"][0][7])
    worst = max(worst, bw)
    print(f"| **BP_DLYs stuck high** (U167 out, D158 short) | Q162 on and EN pull-up live once BP_OK ∧ VRA_B; the bulk "
          f"is then loaded through R_PC and SD_HI ∧ BP_DLYs latches BPF at the first crest; billed {W_LP * 1e3:.0f} ms of "
          f"load (sampled below) | — | **{bw:.2f}** | {16.5 - bw:+.2f} / {17 - bw:+.2f} |")
    print("| PERM stuck set / Q160 or Q158 open / R_PC open / Z153 short | Q158 never on: no precharge path | — | **dark** "
          "(precharge never starts) | fail-dark |")
    print("| Q158 / Q160 shorted (R_PC stays in parallel after closure) | no VA effect; a later failed-open bypass is "
          "then detected on load current only (two faults) | — | ≤ intact | latent → P-IR |")
    print("| BPF stuck set / Q153 short / SD stuck high / PERM stuck clear / U156a/b stuck asserted / U151 RESET stuck low / "
          "Q162 or Q163 open | never commanded or held | — | precharge only | fail-dark |\n")
    print("**Loaded precharge, sampled** (bulk from 0 V through R_PC min, buck load whenever the bulk > 5 V in the model, "
          "every supply × C / R_S corner, 200 ms sliding true-RMS at the terminals). Rows 1–2: the mode **without Q162** "
          "(LMR38020 EN ignored, the buck runs during precharge): this is why Q162 is added. Rows 3–4: BP_DLYs stuck high "
          f"with Q162, load on for {W_LP * 1e3:.0f} ms from the first instant BP_OK ∧ VRA_B allow it (t ≥ T_bp min, bulk ≥ "
          "V_RA min), then BPF.\n")
    print("| Case | Load | First second (0–1.2 s) worst | vs 16.5 | From 1 s (1.0–2.6 s) worst | vs 5.1 |\n"
          "|---|---|---|---|---|---|")
    for nm, case, lab in (("D", "no Q162, EN ignored", "state D (bursts + inrush)"),
                          ("B10", "no Q162, EN ignored", "B10 burst level continuous"),
                          ("Dw", f"BP_DLYs stuck high, {W_LP * 1e3:.0f} ms", "state D (inrush at the enable)"),
                          ("B10w", f"BP_DLYs stuck high, {W_LP * 1e3:.0f} ms", "B10 burst level continuous")):
        f1, f2 = lp[nm]
        print(f"| {case} | {lab} | {f1[7]:.2f} VA ({f1[1]} VAC, C ×{f1[3]}) | {16.5 - f1[7]:+.2f} | {f2[7]:.3f} VA "
              f"({f2[1]} VAC, C ×{f2[3]}) | {5.1 - f2[7]:+.3f} |")
    K["R11B-LP-NOQ162-F1"] = f"{max(lp['D'][0][7], lp['B10'][0][7]):.2f}"
    K["R11B-LP-NOQ162-FROM1"] = f"{max(lp['D'][1][7], lp['B10'][1][7]):.3f}"
    K["R11B-LP-BPDLY-F1"] = f"{bw:.2f}"
    print(f"\n**Worst single fault with Q162, first second: {worst:.2f} VA** (vs 16.5: {16.5 - worst:+.2f}).\n")
    K["R11B-F-WORST"] = f"{worst:.2f}"


# ================================================================ S3. normal states from 1 s with the Q162 loss
def _s3_job(a):
    nm, v, s, cm, rm, ph, rq = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld0 = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)

    def ld(t, vc):
        p = ld0(t, vc)
        i = p / RW.ETA / max(vc, 5.0)
        return p + RW.ETA * i * i * rq              # Q162 I^2 R at the buck input, expressed in rail W
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0)
    r = R11.sim_il(v, s, rb, RW.C0 * cm, ld, T=2.6, ilim=9.9, t_bp=0.0, rbp=A.R_BP,
                   vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0)
    return a + (r["va"], r["vmin"])


def sec_S3():
    jobs = [(nm, v, s, cm, rm, ph, rq) for nm in ("E2", "B10", "D") for v, s in RW.SUP for cm, rm in RW.CORN
            for ph in (0, 2) for rq in (0.0, R_Q162)]
    with Pool() as pool:
        rr = pool.map(_s3_job, jobs, chunksize=2)
    print(f"## S3. Normal states from 1 s at P_CAP {VF.P_CAP:.2f} W with the Q162 conduction loss (sampled)\n")
    print(f"As §S2 (R_BP {A.R_BP * 1e3:.0f} mΩ, every supply × C / R_S corner × 2 burst phases), with Q162 billed {R_Q162} Ω "
          "at the buck input (I² R added to the bulk load).\n")
    print("| State | VA from 1 s without / **with Q162** | Margin to 3.25 | Bus min 17.5 VAC | vs V_RA fall max |\n"
          "|---|---|---|---|---|")
    for nm in ("E2", "B10", "D"):
        a0 = max(r[7] for r in rr if r[0] == nm and r[6] == 0.0)
        a1 = max(r[7] for r in rr if r[0] == nm and r[6] == R_Q162)
        b1 = min(r[8] for r in rr if r[0] == nm and r[6] == R_Q162 and r[1] == 17.5)
        print(f"| {nm} | {a0:.4f} / **{a1:.4f}** | {(3.25 - a1) * 1e3:+.1f} mVA | {b1:.2f} V | {b1 - V_RA_FALL[1]:+.2f} V |")
        K[f"R11B-S3-{nm}"] = f"{a1:.4f}"
        K[f"_bus-{nm}"] = b1
    K["_bus175"] = min(K[f"_bus-{nm}"] for nm in ("E2", "B10", "D"))
    print()


# ================================================================ RA. re-arm thresholds and timing (item 4)
def sec_RA():
    print("## RA. Bulk re-arm with TPS3808G01 data-sheet limits (item 4)\n")
    tb = 25e-9 * R_RA_TH / 0.405
    print(f"V_RA nominal {A.V_RA_NOM:.2f} V (1 M / 30.9 k 0.1 %, V_IT 0.405 V). Tolerance: V_IT ±2 % + divider ±0.2 % + "
          f"I_SENSE ±25 nA × {R_RA_TH / 1e3:.2f} k / 0.405 V ±{tb * 100:.3f} % = **±{V_RA_TOL_B * 100:.3f} %**.\n")
    print("| Quantity | Value | Source |\n|---|---|---|")
    print(f"| V_RA falling | **{V_RA_FALL[0]:.2f}–{V_RA_FALL[1]:.2f} V** | SBVS050N 6.5 (G01 ±2 %) |")
    print(f"| V_RA rising (hysteresis 3 % max) | ≤ **{V_RA_RISE_MAX:.2f} V** | SBVS050N 6.5 |")
    print("| SENSE → RESET assertion | typical 20 µs only: **no credit**; bound below as a function t_assert | SBVS050N 6.6 |")
    print(f"| Release delay (CT open) | {T_D_CTOPEN[0] * 1e3:.0f}–{T_D_CTOPEN[1] * 1e3:.0f} ms | SBVS050N 6.6 |")
    print(f"| Re-admission after the bulk passes V_RA rising | ≤ t_d {T_D_CTOPEN[1] * 1e3:.0f} ms + SD_OK stretch "
          f"{T_ST[1] * 1e3:.0f} ms + BP_DLY {T_DLY[1] * 1e3:.0f} ms = {(T_D_CTOPEN[1] + T_ST[1] + T_DLY[1]) * 1e3:.0f} ms, "
          "and only once SD has been low for the stretch (SD-qualified) | — |\n")
    K["R11B-VRA"] = f"{V_RA_FALL[0]:.2f}-{V_RA_FALL[1]:.2f}/{V_RA_RISE_MAX:.2f}"
    print("| Channel state | Opens the bypass | Clears PERM | Stops the buck | Re-admission |\n|---|---|---|---|---|")
    print("| Both healthy | Q157 (CHAIN_B) and Q156 / Q159 via PERM | U156a (CLR̅) and D154 | D152 and BP_DLYs | SD-qualified, "
          "after both release |")
    print("| U156a stuck released | Q157 (CHAIN_B) + PERM via D154 | D154 | D152 + BP_DLYs | SD-qualified (U156b t_d) |")
    print("| U156b stuck released | PERM via U156a (both chains) | U156a | BP_DLYs | SD-qualified (U156a t_d) |")
    print("| Either stuck asserted | always open | always | always | never: fail-dark |\n")
    print("**Chatter.** Each assertion clears PERM, which (through CLR_ALL) re-charges the SD_OK stretch; PERM can set again "
          "only on a fresh SD_OK edge, i.e. with the bypass gap below V_SD for ≥ T_ST min. Every re-admission is therefore "
          "SD-qualified, whatever the toggle rate, and is bounded by the §F intact row.\n")
    # G2 vs t_assert
    vp = A.vprime(VMAXL)
    rmin = A.r_bypass_min(VMAXL)
    pd = max(RW.scen("D", VF.P_CAP)[:2]) / RW.ETA
    print(f"**Just-above-threshold recovery vs the assertion delay** (bulk falls through V_RA min at P_max {A.P_MAX:.2f} W, C "
          "min, during t_assert; then the line returns to 33 VAC with the bypass still closed). Terms as §G2.\n")
    print("| t_assert | Bulk at assertion | e₀ | Bound | vs 16.5 |\n|---|---|---|---|---|")
    tstar = None
    for ta in (20e-6, 100e-6, 500e-6, 1e-3, 2e-3, 3e-3, 5e-3, 8e-3, 12e-3):
        vlo = math.sqrt(max(V_RA_FALL[0] ** 2 - 2 * A.P_MAX * ta / A.C_MIN, 1.0))
        e0 = vp - vlo
        irec = math.sqrt(0.5 * A.C_MAX * e0 ** 2 / rmin / 0.2)
        ifb = A.fb_rms(VMAXL, vlo, pd)
        va = VMAXL * (irec + 3.25 / VMAXL + ifb + I_UP)
        if tstar is None and va > 16.5:
            tstar = ta
        print(f"| {ta * 1e3:g} ms | {vlo:.2f} V | {e0:.2f} V | {va:.2f} VA | {16.5 - va:+.2f} |")
    K["R11B-G2-TASSERT-LIMIT"] = "none ≤ 12 ms" if tstar is None else f"{tstar * 1e3:g} ms"
    print(f"\nThe 16.5 VA target holds for t_assert below the first failing row ({K['R11B-G2-TASSERT-LIMIT']}). The "
          "TPS3808 gives the SENSE delay only as typical (20 µs at 5 % overdrive): **[verify] hold, P-IR measures t_assert "
          "at a 1 V/ms bulk ramp with 0.5 % overdrive**. With one channel failed the other channel's t_assert applies (no "
          "credit for the faster of two).\n")
    print(f"**No nuisance re-arm at 17.5 VAC.** Bus minimum ≥ {K.get('_bus175', 14.47):.2f} V (§S2) vs V_RA falling max "
          f"{V_RA_FALL[1]:.2f} V.\n")


# ================================================================ W. WIN epoch and reset (item 6)
def sec_W():
    print("## W. WIN from the actual branch-ready edge; reset on any loss (F5, item 6)\n")
    print("```\nU158 LVC1G08: ISL_OK = U90_EN ∧ BR_RDY        (BR_RDY = U90 OUT through two U159 Schmitt inverters)\n"
          "U138 TLV1821 (supply = ISL_OK): IN+ = 0.635 × ISL_OK, IN− = C99 via R101 2.00 M from ISL_OK; OD, 100 k to ISL_OK "
          "= WIN_OD\nQ161 DMG1012T-7: C99 → 10 Ω → GND, gate = ISL_OK̅ (U159)   U159 SN74LVC14A (V_SYS): BR_RDY̅, BR_RDY, "
          "ISL_OK̅, WIN̅, WIN, spare\nWIN → Q98 (ceiling), U123, companion FT input (100 k)   U117 LVC1G74: CLK = RADAR_EN, "
          "D = WIN̅, CLR̅ = ISL_OK\n```\n")
    iosr = VF.I_OS_MAX / max(getattr(VF, "I_OS_MIN", VF.I_OS_MAX * 0.75), 1e-3)
    need = 0.002 + 0.003 * iosr
    tau = 470e-9 * (10.0 + 1.0)
    print("| Item | Bound | Requirement / effect |\n|---|---|---|")
    print(f"| WIN epoch | ISL_OK rise = BR_RDY rise (OUT up) or EN rise with a retained OUT | the window starts when the branch "
          "is actually powered |")
    print(f"| Ceiling onset after the inrush starts | OUT reaches V_T+ within the billed inrush charge (I_OS max × 3 ms at ≥ "
          f"I_OS min: ≤ {3 * iosr:.1f} ms) + U92 settle 2 ms = {need * 1e3:.1f} ms | billed **{CEIL_ONSET * 1e3:.1f} ms** "
          f"(R10ONSET) {'≥' if CEIL_ONSET >= need else '<'} need |")
    print(f"| C99 reset on ISL_OK low | τ = 470 nF × (10 Ω + R_DS 1.0 Ω) = {tau * 1e6:.1f} µs; < 1 % in {4.6 * tau * 1e6:.0f} µs; "
          f"peak {2.1 / 11:.2f} A | full W after any gap ≥ {4.6 * tau * 1e6:.0f} µs |")
    print(f"| Gap < {4.6 * tau * 1e6:.0f} µs (partial reset) | re-inrush ≤ I_OS max × {4.6 * tau * 1e6:.0f} µs = "
          f"{VF.I_OS_MAX * 4.6 * tau * 1e6:.1f} µC | inside row y (0.5 ms inrush, W = 0) |")
    print("| Retained OUT (EN low, OUT held by C_OUT) | ISL_OK falls with EN → C99 reset, U117 cleared; EN rise restarts WIN "
          "at once | WIN cannot be consumed or shortened by a retained output |")
    print("| Radar during WIN | U117 D = WIN̅: a RADAR_EN edge during WIN clocks 0 | the radar-on 3 ms / glitch waveforms "
          "need U117, U158, U159 or Q161 to fail (single fault) |\n")
    K["R11B-ONSET-NEED"] = f"{need * 1e3:.1f}"
    K["R11B-ONSET-BILLED"] = f"{CEIL_ONSET * 1e3:.1f}"


# ================================================================ Q2. chain driver and transient path (item 7)
def sec_Q2():
    print("## Q2. CHAIN / Q160 drain stress and the line-transient path (item 7)\n")
    vb = math.sqrt(2) * VMAXL - 2 * A.VD_MIN
    tvs = {"SMBJ45CA-class": (50.0, 72.7), "SMBJ48CA-class": (53.3, 77.4)}
    print("CHAIN_A, CHAIN_B and the Q160 drain are fed from bridge (+) only through the P-FET G–S network (100 k ‖ 12 V zener) "
          "and a 47 k leg; the off driver's C_oss forms a divider with that network, so the node cannot exceed bridge (+) "
          "(no gain path). Bridge (+) ≤ TVS_in clamp − 2 V_D.\n")
    print("| Case | Bridge (+) / V_DS | 2N7002 60 V | **BSS123 100 V (rev 11b)** |\n|---|---|---|---|")
    print(f"| Static, 33 VAC crest | {vb:.1f} V | {60 - vb:+.1f} V | **{100 - vb:+.1f} V** |")
    for nm, (vbr, vc) in tvs.items():
        print(f"| TVS_in {nm}: V_BR min {vbr} V / V_C at I_PP {vc} V [verify maker] | ≤ {vc - 2 * A.VD_MIN:.1f} V | "
              f"{60 - (vc - 2 * A.VD_MIN):+.1f} V | **{100 - (vc - 2 * A.VD_MIN):+.1f} V** |")
    print("\nThe existing clamp does **not** bound the 60 V parts at its rated pulse current, so the six chain / switch "
          "drivers (Q151, Q156, Q157, Q159, Q160, Q163) move to **BSS123,215 (100 V)**, same SOT-23 footprint (Q163, the "
          "Q162 driver, sits on the bulk-side gate network: bulk ≤ bridge (+)). Q153 (buck EN, "
          "≤ 5 V) stays 2N7002. The −60 V power parts on bridge (+) / bulk (Q150a, Q150b, Q158, Q162) rest on power-architecture §5 "
          "'bridge, bulk, buck ≥ 60 V, margin over the clamp': **open item for the lead** (TVS_in selection with clamp ≤ 60 V "
          "at the specified surge, or −100 V P-FETs); the contract does not state the surge level.\n")
    vgs = (VZ152[0], 2.0)
    print(f"BSS123 drive from the Z152 rail: V_GS ≥ {vgs[0]} V vs V_GS(th) max {vgs[1]} V [verify Nexperia BSS123] → "
          f"{vgs[0] - vgs[1]:+.1f} V; R_DS(on) ≤ 10 Ω at 4.5 V billed: chain drop ≤ {2 * 10 * 2 * 0.74e-3 * 1e3:.0f} mV.\n")
    K["R11B-CHAIN-VDS"] = f"{100 - (77.4 - 2 * A.VD_MIN):+.1f}"


# ================================================================ N. nuisance at P_CAP 1.28 with the rev 11b trip
def _n_job(a):
    nm, d, tau = a
    VS.init()
    if d is None:
        return nm, d, VS.filt_peak_ss(VF.normal_wave(*[c for c in VS.CASES if c[0] == nm][0][1:]), tau)
    return R10._sep_job((nm, d, tau))


def trip_b():
    rt, rb_, vth, rth = R10.pick_divider(TRIP_CAP_B)
    w = R10.t2_window(vth, rth)
    return rt, rb_, vth, w


def sec_N():
    rt, rb_, vth, w = trip_b()
    tau = R10.TAU10[0]
    jobs = [(nm, None, tau) for nm in ("N1", "N2", "N3", "N4", "N5")]
    for nm in ("N2", "N3", "N4", "N5"):
        for d in range(0, 200, 2):
            if VS.sep_ok(nm, d / 1000):
                jobs.append((nm, d / 1000, tau))
    best = {}
    with Pool() as pool:
        for nm, d, pk in pool.imap_unordered(_n_job, jobs):
            if nm not in best or pk > best[nm][1]:
                best[nm] = (d, pk)
    tmin = w[0] - R11.DI_T2X
    print("## N. Trip window and nuisance headroom (item 5)\n")
    print(f"Divider R97 {rt / 1e3:g} k / R98 {rb_ / 1e3:g} k 0.1 % (cap {TRIP_CAP_B * 1e3:.1f} mA): V_TH {vth:.5f} V, trip "
          f"**{w[0] * 1e3:.1f} / {w[1] * 1e3:.1f} / {w[2] * 1e3:.1f} mA** (min / nom / max); with the rev 11 widening ±"
          f"{R11.DI_T2X * 1e3:.3f} mA: {tmin * 1e3:.1f} … {(w[2] + R11.DI_T2X) * 1e3:.1f} mA. P_CAP {VF.P_CAP:.2f} W, I_CAP "
          f"{VF.I_CAP * 1e3:.1f} mA, I_OS max {VF.I_OS_MAX * 1e3:.1f} mA, τ min {tau * 1e3:.3f} ms.\n")
    print("| Case | Worst separation | Filtered peak |\n|---|---|---|")
    for nm in sorted(best):
        d, pk = best[nm]
        print(f"| {nm} | {'steady' if d is None else f'{d * 1e3:.0f} ms'} | {pk * 1e3:.1f} mA |")
    wp = max(v[1] for v in best.values())
    print(f"\n**Worst {wp * 1e3:.1f} mA vs trip min {tmin * 1e3:.1f} mA (widened): headroom {(tmin / wp - 1) * 100:+.1f} %** "
          "(rev 11 / 11a +7.1 %).\n")
    K["R11B-TRIP"] = f"{w[0] * 1e3:.1f}/{w[1] * 1e3:.1f}/{w[2] * 1e3:.1f}"
    K["R11B-NUIS-PEAK"] = f"{wp * 1e3:.1f}"
    K["R11B-NUIS-HEADROOM"] = f"{(tmin / wp - 1) * 100:+.1f}"


# ================================================================ C. cost
_r = R9._r


def rev11b_bom():
    rows, add, _ = A.rev11a_bom()
    out = []
    for r in rows:
        ln = r[0]
        if ln == "R9-3":
            r = _r("R9-3", "C99,C104,C105", "GRM31C5C1E474JE01L", "Murata", "WIN timing C; U151 C_CT 2 x 470 nF in series "
                   "(U152 C_CT removed: TPS3808 CT = VDD)", "1206", 0.925, 0.430, "newark", 6)
        elif ln == "R11-3":
            r = _r("R11-3", "Q153", "2N7002,215", "Nexperia", "BPF holds LMR38020 EN (<= 5 V node)", "SOT-23", 0.0155, 0.0155,
                   "jlc", 3)
        elif ln == "R11-4":
            r = _r("R11-4", "Z150,Z150B,Z153,Z154", "BZX84C12-7-F", "Diodes", "Q150a / Q150b / Q158 / Q162 V_GS clamps 12 V (LCSC 233, "
                   "thin; alt MMBZ5242BLT1G 7,592 [verify])", "SOT-23", 0.2803, 0.2221, "jlc", 3)
        elif ln == "R11-5":
            continue                     # Z151 removed: U151 on the line-fed Z152 rail
        elif ln == "R11-7":
            r = _r("R11-7", "U151", "TPS389001DSER", "TI", "U151 bypass delay / AC crest supervisor (LCSC 91, thin)", "WSON-6",
                   2.6512, 2.2175, "jlc", 6)
        elif ln == "R11-9":
            r = _r("R11-9", "Q98,Q161", "DMG1012T-7", "Diodes", "WIN ceiling switch; Q161 C99 reset on ISL_OK low (LCSC "
                   "41,501)", "SOT-523", 0.0731, 0.0586, "jlc", 3)
        elif ln == "R11-10":
            r = _r("R11-10", "MISC37", "R_PK 261 k / 32.4 k 0.1 %, C_IN 0.22 uF 100 V, Q150a/b + Q158 + Q162 G-S 4 x 100 k + "
                   "gate 4 x "
                   "47 k, U151 V_DD decap 1 uF, Z152 22 k + 4.7 uF 10 V, pull-ups 100 k (RESET151, RESET_B, VRA_A, VRA_B), "
                   "U156 dividers 2 x (1 M / 30.9 k 0.1 %), U152A/B SENSE dividers 2 x 2 resistors, Q154 R_B 10 k 0805 + R_BE "
                   "10 k, SD 47 k + 100 k, stretch 220 k + 100 nF, BP_DLY 22 k + 1 uF, LMR38020 EN 100 k, U90 EN 100 k, Q161 "
                   "10 ohm, U159 input 1 k, 10 x 100 nF decap", "various", "rev 11b passives", "0402/0603/0805", 0.42, 0.26,
                   "est", 88)
        elif ln == "R11A-2":
            r = _r("R11A-2", "Q154", "MMBT5401LT1G", "onsemi", "bypass-gap sensor (SD) PNP 150 V (LCSC C21488 72,620)",
                   "SOT-23", 0.0372, 0.0372, "jlc", 3)
        elif ln == "R11A-4":
            r = _r("R11A-4", "U162", "SN74LVC2G08DCUR", "TI", "BPF_CLK = SD_HI AND BP_DLYs; BP_CMD = BP_OK AND PERM (LCSC "
                   "C91875 6,179)", "VSSOP-8", 0.4088, 0.3191, "jlc", 8)
        elif ln == "R11A-5":
            r = _r("R11A-5", "U166,U167", "74LVC2G14GW,125", "Nexperia", "U166 HOLD_OK (RESET_B Schmitt buffer); U167 "
                   "BP_DLYs (LCSC C6085 23,404)", "SOT-363", 0.1241, 0.0976, "jlc", 6)
        elif ln == "R11A-6":
            r = _r("R11A-6", "D152,D154,D155,D156,D157,D158,D159,D160,D161", "BAT54,215", "Nexperia", "D152 VRA_B buck hold; "
                   "D154/D155/D156 PERM CLR wired-AND (VRA_B, BP_OK, BPF); D157 SD clamp; D158 BP_DLY fast fall; D159 Q154 "
                   "E-B clamp; D160/D161 stretch diode-OR (LCSC C85084 18,689)", "SOT-23", 0.0177, 0.0177, "jlc", 3)
        out.append(r)
    out += [
        _r("R11B-1", "Q151,Q156,Q157,Q159,Q160,Q163", "BSS123,215", "Nexperia", "CHAIN_A (BP_OK, PERM), CHAIN_B (VRA_B, "
           "PERM), Q158 / Q162 drivers; 100 V (LCSC C78962 168,249)", "SOT-23", 0.0389, 0.0389, "jlc", 3),
        _r("R11B-2", "Q158,Q162", "SI2309CDS-T1-GE3", "Vishay", "Q158 R_PC series switch, on only while PERM clear; "
           "Q162 LMR38020 VIN series switch, on only with BP_DLYs (-60 V; LCSC C10493 49,569)", "SOT-23", 0.2052, 0.1561, "jlc", 3),
        _r("R11B-3", "U159,U164", "SN74LVC14APWR", "TI", "U159 BR_RDY / ISL_OK_N / WIN (V_SYS); U164 SD / stretch / CLR "
           "buffers (Z152) (LCSC C7663 179,284)", "TSSOP-14", 0.2167, 0.1723, "jlc", 14),
        _r("R11B-4", "Z152", "BZX84C4V7LT1G", "onsemi", "Z152 logic rail 4.7 V (SD clamp <= 5.5 V) (LCSC C82472 30,127)",
           "SOT-23", 0.0341, 0.0341, "jlc", 3)]
    out = [r for r in out if r[0] != "R11A-3" or True]
    add = dict(add)
    add["SN74LVC1G08DBVR"] = add.get("SN74LVC1G08DBVR", 0) - 3      # U153, U157 -> LVC1G11; U163 removed
    add["SN74LVC1G11DBVR"] = add.get("SN74LVC1G11DBVR", 0) + 2      # U153 MR_A AND3, U157 EN AND3
    add["SN74LVC1G17DBVR"] = add.get("SN74LVC1G17DBVR", 0) - 1      # U154 WIN buffer removed (U159)
    add["SN74LVC1G74DCUR"] = add.get("SN74LVC1G74DCUR", 0) + 1      # U168 handshake latch L
    add["TPS3808G01DBVR"] = add.get("TPS3808G01DBVR", 0) + 2        # U152A / U152B
    add = {k: v for k, v in add.items() if v}
    j = sum(dict(VS.J, SN74LVC1G17DBVR=5, REF3125AIDBZR=3, TPS3808G01DBVR=6)[k] * v for k, v in add.items())
    return out, add, j


def sec_C():
    print("## C. Cost and parts delta (frozen estimator, live bom-v0.csv)\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, p8, Q = VS.cost_delta(nr, aq, aj)
    r1a, a1a, j1a_ = A.rev11a_bom()
    d1a, _, n1a, j1a, p1a, _ = VS.cost_delta(r1a, a1a, j1a_)
    r1b, a1b, j1b_ = rev11b_bom()
    d1b, _, n1b, j1b, p1b, _ = VS.cost_delta(r1b, a1b, j1b_)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints | added parts |\n|---|"
          + "---|" * (len(Q) + 3))
    for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("rev 11a", d1a, n1a, j1a, p1a), ("**rev 11b**", d1b, n1b, j1b, p1b)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
    print("\n| Rev 11b vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    for nm, d in (("rev 8", d8), ("rev 11a", d1a)):
        print(f"| {nm} | " + " | ".join(f"{d1b[q] - d[q]:+.2f}" for q in Q) + " |")
    print()
    K["R11B-COST-VS-R8"] = " / ".join(f"{d1b[q] - d8[q]:+.2f}" for q in Q)
    K["R11B-COST-VS-R11A"] = " / ".join(f"{d1b[q] - d1a[q]:+.2f}" for q in Q)
    K["R11B-UNIQUE"] = f"{n1b} (rev 11a {n1a})"
    K["R11B-PARTS"] = f"{p1b} (rev 11a {p1a})"
    print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
    for r in r1b:
        if r[0].startswith("R11") or r[0] == "R9-3":
            print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
    print(f"\nAdded to existing lines (vs base): {a1b}. Stock / price: LCSC public library, "
          "hardware/bom/evidence/jlc-r11b-plan*.json (2026-12-14 22:47–22:58 PST; reference price, not a purchase path).\n")


def sec_E():
    print("## E. Luminance at the kept P_CAP (UX floor 250 cd/m², rest awake, line only)\n")
    print("Rev 10 section E at the rev 11b P_CAP (its row label 'P_CAP 1.30 W' is rev 10 text; the row is computed at "
          f"VF.P_CAP = {VF.P_CAP:.2f} W).\n")
    R10.sec_E()
    print("\n_P_CAP sensitivity (calculation, builder.mi probe, recorded for the plan): at 1.20 W the same row gives "
          "**218 cd/m²** rest awake (< 250 floor), while the DP at one phase moved only 4.8150 → 4.8020 VA (−13 mVA). "
          "The DP margin therefore comes from the trip cap, and P_CAP stays 1.28 W._\n")


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, RILIM {r_new} k, I_OS "
          f"max {VF.I_OS_MAX * 1e3:.1f} mA, ceiling onset {R10.ONSET * 1e3:.1f} ms. Sections: {' '.join(sorted(SECT))}. "
          "Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).\n")
    if "H" in SECT:
        sec_H()
    if "S2" in SECT:
        vt = A.sec_S2()
        K["_vt"] = vt
        K["_bus175"] = min(float(A.K.get(f"R11A-S2-BUS-{nm}", "99")) for nm in ("E2", "B10", "D"))
    if "S3" in SECT:
        sec_S3()
    if "SD" in SECT:
        sec_SD()
    if "R" in SECT:
        sec_R()
    if "F" in SECT:
        sec_F()
    if "RA" in SECT:
        sec_RA()
    if "G2" in SECT:
        A.sec_G2()
        print("_Rev 11b note on the G2 prose (rev 11a function text): VRA_DLY is removed and PERM re-sets on SD_OK alone; "
              "BPF clocks on SD_HI ∧ BP_DLYs (not on a 10 ms R_PC current). The bounds use the rev 11b V_RA band, V_SD and "
              "I_UP._\n")
    if "D2" in SECT:
        A.sec_D2()
    if "W" in SECT:
        sec_W()
    if "Q2" in SECT:
        sec_Q2()
    if "N" in SECT:
        sec_N()
    if "E" in SECT:
        sec_E()
    if "C" in SECT:
        sec_C()
    if "BL" in SECT:
        rt, rb_, vth, w = trip_b()
        ith = w[2] + R11.DI_T2X + 1.5e-3
        tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
        print(f"## BL. Persistent single fault from 1 s: DP with the rev 11b trip (item 5)\n\nTrip cap {TRIP_CAP_B * 1e3:.1f} mA "
              f"(R97 {rt / 1e3:g} k / R98 {rb_ / 1e3:g} k): I_th billed = trip max {w[2] * 1e3:.2f} + widening "
              f"{R11.DI_T2X * 1e3:.3f} + 100 µs latency 1.5 = **{ith * 1e3:.2f} mA**; τ {tau * 1e3:.3f} ms (R10TAUIDX "
              f"{os.environ.get('R10TAUIDX', '2')}); P_CAP {VF.P_CAP:.2f} W; OFF absorbing (≥ 360 ms, §H).\n")
        R10.sec_B(ith, tau)
    if "D" in SECT:
        R10.sec_D()
    print("## Keys\n")
    for k, v in K.items():
        if not k.startswith("_"):
            print(f"- {k}: {v}")
    for k, v in A.K.items():
        if not k.startswith("_"):
            print(f"- (11a fn) {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
