#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11c models (docs/cr3-va-fault-plan.md rev 11c). CALCULATIONS, NOT MEASUREMENTS.

Rev 11c answers the lead rulings on rev 11b (#8 7731256059):
 1. FET voltage headroom >= 20 V over the worst TVS_in clamp (77.4 V): Q150a / Q150b -> SUM90P10-19L-E3 (-100 V,
    D2PAK), Q158 / Q162 -> DMP10H400SE-13 (-100 V, SOT-223). Bypass R and the losses re-run (S2 / S3 / SD).
 2. Nuisance headroom >= 5 % over S1 with the DP margin >= 250 mVA: (a) lower the normal peak by design: the radar
    step is excluded while the U90 branch is off and through WIN after the enable (U117 CLR = ISL_OK, D = WIN_N, rev
    11b hardware), so the S1 radar step cannot coincide with the enable inrush; (b) tighten the trip spread: R96 ->
    PCSR2512BR020M6 (0.1 %, 15 ppm/K) and U142 -> REF3425IDBVR (0.05 %, 6 ppm/K); (c) the divider is the E192 0.1 %
    pair that meets trip min (widened) >= 1.05 x S1 with the lowest trip max (E96 has a ratio gap at this threshold).
 3. Z150 / Z150B / Z153 / Z154 BZX84C12-7-F -> MMBZ5242BLT1G (drop-in check, section Z); TPS3808G01 in sourcing_risk.
It also corrects a rev 11b citation: the SUD50P06-15 data sheet is Vishay doc 68940 (not 68986), Q_g max 165 nC at
-10 V (rev 11b billed 60 nC); section SD recomputes the bypass turn-on bound for both parts.

Sections (env R11C, default "H S3 SD R F RA G2 D2 W V Z N E C"); "BL" runs the DP (rev 10 section B) with the rev 11c
trip, "BLX" with I_th from env R11C_ITH (mA; trade-off row), "D" runs rev 10 section D. Run on Linux (fork pools)."""
import os
import math
import sys
from multiprocessing import Pool

os.environ.setdefault("PCAP", "1.28")
os.environ.setdefault("R10ONSET", "0.007")
os.environ.setdefault("R11B", "-")             # rev 11b module: no section selection at import
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = sys.argv[:1]
import va_rev11b as B        # noqa: E402
A, R11, R10, VF, RW, VS, R9 = B.A, B.R11, B.R10, B.VF, B.RW, B.VS, B.R9
SECT = set(os.environ.get("R11C", "H S3 SD R F RA G2 D2 W V Z N E C").split())
K = {}
VMAXL = B.VMAXL

# ================================================================ rev 11c constants ([verify] = pre-freeze hold)
# Q150a / Q150b Vishay SUM90P10-19L-E3 (doc 73474 Rev E): -100 V; R_DS(on) <= 19 mOhm at -10 V / 20 A, <= 21 mOhm at
# -4.5 V / 15 A; Q_g typ 97 / max 146 nC at -4.5 V (V_DS -50 V, I_D -90 A), 217 / 326 nC at -10 V; V_GS +/-20 V.
# Rev 11a convention kept: R_BP = 2 x R(-10 V) x 1.6 (hot) x 1.25 (gate at the lowest re-arm bus ~9 V) = 76 mOhm, which
# also covers 2 x 21 mOhm (-4.5 V) x 1.6 = 67 mOhm, i.e. any V_GS >= 4.5 V.
R_Q150_C = 0.019 * 1.6
R11.R_Q150 = R_Q150_C
A.R_Q150_HOT = R_Q150_C
A.R_BP = 2 * R_Q150_C * 1.25
R_BP_C = A.R_BP
R_BP_45 = 2 * 0.021 * 1.6
# Bypass turn-on: the gate is pulled from the bulk (>= V_RA fall min) through 47 k 1 % by the BSS123 chain, against the
# 100 k 1 % G-S resistor. Billed to V_GS = 4.5 V (where R_DS(on) is specified): Q_g max at -4.5 V = 146 nC, charging
# current at V_GS = 4.5 V (the minimum over 0..4.5 V) = (V_bulk - 4.5) / 47.47 k - 4.5 / 99 k.
V_GS_ON = 4.5
Q_G150_C = 146e-9
I_G150_C = (B.V_RA_FALL[0] - V_GS_ON) / (47e3 * 1.01) - V_GS_ON / (100e3 * 0.99)
B.Q_G150, B.I_G150_MIN = Q_G150_C, I_G150_C
B.T_BP_ON = Q_G150_C / I_G150_C
T_BP_ON = B.T_BP_ON
# SUD50P06-15 correction (rev 11b part; Vishay doc 68940 Rev C): Q_g max 165 nC at -10 V (billed 60 nC in rev 11b)
Q_SUD50_MAX = 165e-9
# Q158 / Q162 Diodes DMP10H400SE-13 (DS37841 Rev 3): -100 V; R_DS(on) <= 250 mOhm at -10 V, <= 300 mOhm at -4.5 V;
# Q_g 17.5 nC at -10 V; V_GS +/-20 V; V_GS(th) -1 to -3 V; AEC-Q101. Hot x 1.6 at -4.5 V = 0.48 ohm <= 0.6 ohm billed
# (rev 11b R_QPC_MAX / R_Q162 unchanged).
R_DMP_45_HOT = 0.300 * 1.6
# Zener: MMBZ5242BLT1G (onsemi MMBZ5221BLT1/D): V_Z 11.40-12.60 V at I_ZT 20 mA, Z_ZT 30 ohm, Z_ZK 600 ohm at 0.25 mA,
# I_R 1 uA at 9.1 V, SOT-23 pin 1 anode / pin 3 cathode / pin 2 NC [verify symbol at schematic].
VZ_MMBZ = (11.40, 12.60)
# Trip chain: R96 RESI PCSR2512BR020M6 20 mOhm 0.1 % (B), TCR code M = 15 ppm/K [verify RESI sheet; LCSC listing]; U142
# TI REF3425IDBVR (SBOS392): +/-0.05 % initial, 6 ppm/K max, line 15 ppm/V and load 30 ppm/mA over temperature (billed
# as the rev 10 0.019 % allowance); SOT-23-6 with an EN pin (tie EN to IN).
R96_TOL_C = 0.001 + 15e-6 * 65
REF_TOL_C = 0.0005 + 6e-6 * 65 + 0.00019
R96_TOL_B, REF_TOL_B = R10.R96_TOL10, R10.REF_TOL10
R10.R96_TOL10 = R96_TOL_C
R10.REF_TOL10 = REF_TOL_C
NUIS_K = 1.05                          # lead ruling: trip min (widened) >= 1.05 x the worst normal filtered peak incl. S1
DP_LIMIT, DP_MARGIN = 5.1, 0.250
S1_LEAD = 0.5471                       # A, lead's S1 figure (rev 11 value at 1.30 W, ungated)
TVS_VC = 77.4                          # V, SMBJ48CA-class clamp at I_PP [verify maker] (rev 11b section Q2)
TVS_VBR_MIN_NEED = math.sqrt(2) * 33.0 * 1.1      # a lower-clamp TVS must not conduct at the 33 VAC crest + 10 %


# ================================================================ V. FET voltage headroom (ruling 1)
def sec_V():
    print("## V. Voltage headroom on the transient path vs the TVS_in clamp (ruling 1)\n")
    vb = TVS_VC - 2 * A.VD_MIN
    vcrest = math.sqrt(2) * VMAXL - 2 * A.VD_MIN
    print(f"Worst bridge (+) / bulk at the TVS_in clamp: V_C {TVS_VC} V (SMBJ48CA class at I_PP [verify maker]) − 2 V_D = "
          f"**{vb:.1f} V**; static 33 VAC crest {vcrest:.1f} V. Every part that sees bridge (+) or the bulk needs ≥ 20 V "
          "over the clamp (the BSS123 rule, rev 11b).\n")
    print(f"**Lower-clamp TVS rejected:** to stay off at the 33 VAC crest + 10 % its V_BR min must exceed "
          f"{TVS_VBR_MIN_NEED:.1f} V; the next standard bidirectional class up (SMBJ48CA, V_BR min 53.3 V) clamps at "
          f"77.4 V, and SMBJ45CA (V_BR min 50.0 V < {TVS_VBR_MIN_NEED:.1f} V) would conduct at the crest. A clamp ≤ 40 V "
          "(for 60 V parts + 20 V) is impossible with this line range, so the parts move to −100 V.\n")
    rows = [("Q150a / Q150b", "SUD50P06-15-GE3 −60 V", "**SUM90P10-19L-E3 −100 V** (D2PAK)", 60, 100),
            ("Q158 (R_PC switch)", "SI2309CDS −60 V", "**DMP10H400SE-13 −100 V** (SOT-223)", 60, 100),
            ("Q162 (LMR38020 VIN switch)", "SI2309CDS −60 V", "**DMP10H400SE-13 −100 V** (SOT-223)", 60, 100),
            ("Q151 Q156 Q157 Q159 Q160 Q163 (chain / drivers)", "BSS123 100 V (rev 11b)", "unchanged", 100, 100),
            ("Q154 (SD sensor)", "MMBT5401 150 V", "unchanged", 150, 150)]
    print("| Part | Rev 11b | Rev 11c | V rating 11b → 11c | Headroom over the clamp (11b → **11c**) |\n|---|---|---|---|---|")
    for p, o, n, v0, v1 in rows:
        print(f"| {p} | {o} | {n} | {v0} → {v1} V | {v0 - vb:+.1f} → **{v1 - vb:+.1f} V** |")
        K[f"R11C-V-{p.split()[0]}"] = f"{v1 - vb:+.1f}"
    vgs = (VZ_MMBZ[1] + 1.4e-3 * 30)
    print(f"\nGate–source: every P-FET gate is clamped by its MMBZ5242B (§Z): V_GS ≤ {VZ_MMBZ[1]:.2f} V + I_Z × Z_ZT "
          f"(≤ 1.4 mA × 30 Ω) = {vgs:.2f} V vs V_GS max ±20 V (both parts): **{20 - vgs:+.1f} V**. Drain–gate at the clamp "
          f"≤ {vb:.1f} V on −100 V parts (V_DGR not separately rated; V_DS + V_GS bound).\n")
    print("| Item | SUM90P10-19L (11c) | SUD50P06-15 (11b) | Note |\n|---|---|---|---|")
    print("| R_DS(on) max −10 V / −4.5 V | 19 / 21 mΩ | 15 / — mΩ | Vishay 73474 Rev E vs 68940 Rev C |")
    print(f"| R_BP billed (2 × R × 1.6 hot × 1.25) | **{R_BP_C * 1e3:.0f} mΩ** (−4.5 V hot: {R_BP_45 * 1e3:.0f} mΩ) | 60 mΩ "
          "| S2 / S3 / SD re-run below |")
    print("| Q_g max −10 V / −4.5 V | 326 / 146 nC | 165 / — nC (**rev 11b billed 60 nC from the wrong doc**) | §SD turn-on |")
    print("| Package | D2PAK (TO-263) | DPAK (TO-252) | footprint change: layout / mech |")
    print(f"| DMP10H400SE R_DS(on) max −10 / −4.5 V | 250 / 300 mΩ; hot at −4.5 V {R_DMP_45_HOT:.2f} Ω | SI2309CDS 345 / 450 mΩ "
          "| billed 0.6 Ω unchanged (Q158, Q162) |\n")


# ================================================================ Z. zener swap (ruling 3)
def sec_Z():
    print("## Z. Z150 / Z150B / Z153 / Z154: BZX84C12-7-F → MMBZ5242BLT1G (ruling 3)\n")
    vb = TVS_VC - 2 * A.VD_MIN
    iz = (vb - VZ_MMBZ[0]) / (47e3 * 0.99)
    idiv = VZ_MMBZ[0] / (100e3 * 1.01)
    print("| Item | BZX84C12-7-F (Diodes DS18001 Rev 34) | MMBZ5242BLT1G (onsemi MMBZ5221BLT1/D) | Drop-in? |\n|---|---|---|---|")
    print("| Package / pins | SOT-23, 1 A / 2 NC / 3 K | SOT-23, 1 A / 2 NC / 3 K [verify both at the symbol] | yes |")
    print("| V_Z | 11.4–12.7 V at 5 mA | 11.40–12.60 V at 20 mA (Z_ZT 30 Ω) | yes (tighter top) |")
    print(f"| Worst clamp current (bridge {vb:.1f} V at the TVS clamp, 47 k) | — | ≤ {iz * 1e3:.2f} mA: V_GS ≤ "
          f"{VZ_MMBZ[1] + iz * 30:.2f} V vs ±20 V | yes |")
    print(f"| Leakage below the knee | 0.1 µA at 8 V | 1 µA at 9.1 V vs ≥ {idiv * 1e6:.0f} µA in the 100 k G–S resistor at the "
          f"knee | yes ({1e-6 / idiv * 100:.1f} % of the G–S current) |")
    print("| Role | clamp only; normal V_GS = bulk × 100 / 147 ≤ 12 V | same | yes |")
    print("| P_D | 300 mW | 225 mW (≤ 12.6 V × 1.4 mA = 18 mW worst) | yes |")
    print("| LCSC (2026-12-15 02:38 PST) | C85186, 233 | **C236184, 6,592** | — |\n")
    K["R11C-ZENER"] = "MMBZ5242BLT1G drop-in"


# ================================================================ N. nuisance with the radar gated by the branch state
def _case(nm):
    return [c for c in VS.CASES if c[0] == nm][0]


def _gwave(nm, d, g, ibr, gated, wmin):
    """Normal waveform with the U90 enable at t_en = 1.0 + d after an off gap g (EN low from t_en - g).
    While EN is low U117 is cleared (CLR = ISL_OK) and through WIN (wmin) after the enable it cannot be clocked
    (D = WIN_N): the radar step is absent from t_en - g to t_en + wmin (gated runs).
    ibr None  = cold enable: the branch load is kept in the waveform through the gap (no credit) and the full billed
                inrush (I_OS max for 3 ms) follows. A full refill with no VBUCK-visible load drop needs C_OUT to have
                discharged through leakage / bleed only, i.e. a long gap (g = 360 ms billed; > 10 tau).
    ibr float = warm gap: the branch draws ibr from C_OUT while U90 is off, so VBUCK loses ibr during the gap, and the
                refill after the enable is that charge, min(ibr x g, I_OS max x 3 ms), at I_OS max (TPS2553 limit)."""
    _, pat, txs, rs, inr, rc = _case(nm)
    w0 = VF.normal_wave(pat, txs, rs, False, rc)
    t_en = 1.0 + d
    qf = VF.I_OS_MAX * 0.003
    tin = 0.003 if ibr is None else min(ibr * g, qf) / VF.I_OS_MAX
    step = VF.P_RAD_PK / VF.VMIN

    def w(t):
        i = w0(t)
        if gated and rs > 0 and not rc and t_en - g <= t < t_en + wmin:
            x = t % 0.2
            for off, wd in pat:
                if off <= x < off + rs:
                    i -= step
        if ibr is not None and t_en - g <= t < t_en:
            i -= ibr
        if t_en <= t < t_en + tin:
            i += VF.I_OS_MAX
        return i
    return w


def _gn_job(a):
    nm, d, g, ibr, gated, tau, wmin = a
    VS.init()
    if d is None:
        c = _case(nm)
        return a, VS.filt_peak_ss(VF.normal_wave(c[1], c[2], c[3], False, c[5]), tau)
    return a, VS.filt_peak_ss(_gwave(nm, d, g, ibr, gated, wmin), tau)


G_COLD = 0.360
GAPS_W = (0.0005, 0.001, 0.003, 0.010, 0.030)
IBR_W = (0.5, 1.0)                      # x I_OS max


def nuisance():
    tau = R10.TAU10[0]
    wmin = R9.win_window()[0]
    jobs = []
    for nm in ("N1", "N2", "N3", "N4", "N5", "S1"):
        for d in range(0, 200):
            jobs.append((nm, d / 1000, G_COLD, None, True, tau, wmin))
            for g in GAPS_W:
                for k in IBR_W:
                    jobs.append((nm, d / 1000, g, k * VF.I_OS_MAX, True, tau, wmin))
            if nm in ("S1", "N3"):
                jobs.append((nm, d / 1000, 0.003, None, False, tau, wmin))     # rev 11b style: radar free, load kept
        jobs.append((nm, None, 0.0, None, True, tau, wmin))
    best = {}
    with Pool() as pool:
        for a, pk in pool.imap_unordered(_gn_job, jobs, chunksize=8):
            nm, d, g, ibr, gated = a[:5]
            cls = "steady" if d is None else ("ungated" if not gated else ("cold" if ibr is None else "warm"))
            if (nm, cls) not in best or pk > best[(nm, cls)][3]:
                best[(nm, cls)] = (d, g, ibr, pk)
    return best, tau, wmin

# E192 (IEC 60063; 0.1 % thin film is stocked in E192). A two-resistor E96 grid has no ratio between
# 1.1193 V and 1.1271 V at the 2.5 V reference: the E96 pick overshoots the target trip min by ~3.5 mA and costs
# ~23 mVA of DP margin. E192 closes the gap.
E192 = [9.20 if v == 9.19 else v for v in (round(10 ** (i / 192), 2) for i in range(192))]


def pick_divider_min(target, grid=E192):
    """E192 0.1 % pair with trip min (widened) >= target and the lowest trip max."""
    best = None
    for dt in (10e3, 100e3):
        for mt in grid:
            for db in (10e3, 100e3):
                for mb in grid:
                    rt, rb = mt * dt, mb * db
                    if not (20e3 <= rt + rb <= 400e3):
                        continue
                    v = R10.V_REF * rb / (rt + rb)
                    rth = rt * rb / (rt + rb)
                    w = R10.t2_window(v, rth)
                    if w[0] - R11.DI_T2X >= target and (best is None or w[2] < best[4][2]):
                        best = (rt, rb, v, rth, w)
    return best


def ith_of(w):
    return w[2] + R11.DI_T2X + 1.5e-3


S1_GATED_DESIGN = float(os.environ.get("R11C_S1", "0.5233"))   # BL jobs: design S1 (section N computes and checks it)


def trip_c(s1=None):
    rt, rb, v, rth, w = pick_divider_min(NUIS_K * (S1_GATED_DESIGN if s1 is None else s1))
    return rt, rb, v, rth, w


def sec_N():
    best, tau, wmin = nuisance()
    print("## N. Nuisance headroom with the radar gated by the branch state (ruling 2)\n")
    print("```\nRadar gating (rev 11b hardware, no change): ISL_OK = U90_EN ∧ BR_RDY; U117 (radar enable FF) CLR̅ = ISL_OK, "
          "D = WIN̅\n → the radar step is absent while the branch is off and for WIN after every enable: it cannot add to "
          "the U90 enable inrush.\n```\n")
    print(f"Model: τ min {tau * 1e3:.3f} ms; U90 enable at 1.0 s + d, d = 0…199 ms (1 ms grid, no FW-TX1 separation "
          f"credit); radar step absent from EN fall (g before the enable) to W min {wmin * 1e3:.0f} ms after it (R9 WIN "
          "bound with the D22 residual; the Q161 reset makes it a floor).\n")
    print(f"- **Cold enable**: branch load kept in the waveform through the gap (no credit), full billed inrush I_OS max "
          f"{VF.I_OS_MAX * 1e3:.1f} mA × 3 ms; EN low ≥ {G_COLD * 1e3:.0f} ms before (a full C_OUT refill with no "
          "VBUCK-visible load drop needs C_OUT to discharge by leakage / bleed: seconds, > 10 τ).\n"
          f"- **Warm gap** g ∈ {{{', '.join(f'{g * 1e3:g}' for g in GAPS_W)}}} ms: while U90 is off the branch draws "
          f"I_br from C_OUT, not VBUCK, so VBUCK loses I_br for g and the refill after the enable is the same charge, "
          f"min(I_br × g, I_OS max × 3 ms), at I_OS max. I_br ∈ {{{', '.join(f'{k:g}' for k in IBR_W)}}} × I_OS max (the "
          "TPS2553 limit bounds the branch draw).\n- Rev 11b style reference (ungated): radar step free, load kept, "
          "3 ms inrush.\n")
    print("| Case | Steady (no inrush) | Cold enable, gated (d) | Warm gap, gated (d, g, I_br) | Ungated (rev 11b style) |\n"
          "|---|---|---|---|---|")
    NS = ("N1", "N2", "N3", "N4", "N5", "S1")
    for nm in NS:
        st = best[(nm, "steady")][3]
        c = best[(nm, "cold")]
        wm = best[(nm, "warm")]
        ug = best.get((nm, "ungated"))
        print(f"| {nm} | {st * 1e3:.1f} mA | **{c[3] * 1e3:.1f} mA** ({c[0] * 1e3:.0f} ms) | {wm[3] * 1e3:.1f} mA "
              f"({wm[0] * 1e3:.0f} ms, {wm[1] * 1e3:g} ms, {wm[2] * 1e3:.0f} mA) | "
              f"{'—' if ug is None else f'{ug[3] * 1e3:.1f} mA ({ug[0] * 1e3:.0f} ms)'} |")
    worst = max(best[(nm, cl)][3] for nm in NS for cl in ("steady", "cold", "warm"))
    s1u = best[("S1", "ungated")][3]
    K["R11C-S1-WARM"] = f"{best[('S1', 'warm')][3] * 1e3:.1f}"
    rt, rb, v, rth, w = trip_c(worst)
    tmin = w[0] - R11.DI_T2X
    ith = ith_of(w)
    print(f"\n**Design worst (gated, incl. S1) {worst * 1e3:.1f} mA** (BL jobs bill S1 = {S1_GATED_DESIGN * 1e3:.1f} mA: "
          f"{'consistent' if abs(worst - S1_GATED_DESIGN) < 0.05e-3 else '**MISMATCH: update R11C_S1**'}). "
          f"Target trip min (widened) ≥ {NUIS_K:.2f} × {worst * 1e3:.1f} = {NUIS_K * worst * 1e3:.1f} mA.\n")
    print("### Trip window (tightened chain)\n")
    print("| Term | Rev 11b | **Rev 11c** |\n|---|---|---|")
    print(f"| R96 | WSLP1206R0200DEA ±{R96_TOL_B:.3%} (0.5 % + 75 ppm/K × 65 K) | **PCSR2512BR020M6 ±{R96_TOL_C:.4%}** "
          "(0.1 % + 15 ppm/K × 65 K) |")
    print(f"| U142 trip reference | REF3125 ±{REF_TOL_B:.3%} (0.2 % + 20 ppm/K × 65 K + reg.) | **REF3425 ±{REF_TOL_C:.3%}** "
          "(0.05 % + 6 ppm/K × 65 K + reg.) |")
    print(f"| Divider, INA190A3 gain, comparator, widening ±{R11.DI_T2X * 1e3:.3f} mA | unchanged | unchanged |")
    e96 = pick_divider_min(NUIS_K * worst, R10.BF.E96)
    print(f"| Divider (0.1 % thin film, lowest trip max meeting the target) | 115 k / 90.9 k (E96) | **R97 {rt / 1e3:g} k / R98 "
          f"{rb / 1e3:g} k** (E192, V_TH {v:.5f} V); E96-only best {e96[0] / 1e3:g} k / {e96[1] / 1e3:g} k → I_th "
          f"{ith_of(e96[4]) * 1e3:.2f} mA |")
    print(f"| Trip min / nom / max | 537.5 / 551.8 / 566.5 mA | **{w[0] * 1e3:.1f} / {w[1] * 1e3:.1f} / {w[2] * 1e3:.1f} mA** |")
    print(f"| Trip min widened | 535.8 mA | **{tmin * 1e3:.1f} mA** |")
    print(f"| DP I_th billed (max + widening + 1.5 mA latency) | 569.74 mA | **{ith * 1e3:.2f} mA** |\n")
    print(f"**Headroom: trip min (widened) {tmin * 1e3:.1f} mA vs design worst {worst * 1e3:.1f} mA = "
          f"{(tmin / worst - 1) * 100:+.2f} %** (target ≥ +5 %). DP margin at this I_th: §BL (CI jobs 03–06).\n")
    print("### Trade-off: the lead's S1 figure read literally (ungated)\n")
    print("| S1 basis | S1 | Trip min needed | Divider | I_th | DP (CI) |\n|---|---|---|---|---|---|")
    for k, (lab, s) in enumerate((("gated by design (this rev)", worst), ("ungated, this model (P_CAP 1.28 W, 1 ms grid)", s1u),
                                  ("lead figure (rev 11 at 1.30 W)", S1_LEAD))):
        t = trip_c(s)
        print(f"| {lab} | {s * 1e3:.1f} mA | {NUIS_K * s * 1e3:.1f} mA | {t[0] / 1e3:g} k / {t[1] / 1e3:g} k | "
              f"{ith_of(t[4]) * 1e3:.2f} mA | {('§BL (jobs 03–06)', '≈ lead row', '§BLX (jobs 13–14)')[k]} |")
    print()
    K["R11C-S1-GATED"] = f"{best[('S1', 'cold')][3] * 1e3:.1f}"
    K["R11C-S1-UNGATED"] = f"{s1u * 1e3:.1f}"
    K["R11C-NUIS-WORST"] = f"{worst * 1e3:.1f}"
    K["R11C-TRIP"] = f"{w[0] * 1e3:.1f}/{w[1] * 1e3:.1f}/{w[2] * 1e3:.1f}"
    K["R11C-DIV"] = f"{rt / 1e3:g}k/{rb / 1e3:g}k"
    K["R11C-ITH"] = f"{ith * 1e3:.2f}"
    K["R11C-NUIS-HEADROOM"] = f"{(tmin / worst - 1) * 100:+.2f}"
    K["R11C-ITH-LITERAL"] = f"{ith_of(trip_c(S1_LEAD)[4]) * 1e3:.2f}"


# ================================================================ SD addendum: bypass turn-on and healthy drop
def sec_SD_c():
    print("## SD-c. Rev 11c bypass numbers (SUM90P10-19L) and the rev 11b Q_g correction\n")
    i_old = (B.V_RA_FALL[0] - 8.8) / 47e3
    print("| Item | Value | Bound | Margin |\n|---|---|---|---|")
    print(f"| Gate current at V_GS 4.5 V (bulk ≥ V_RA fall min {B.V_RA_FALL[0]:.2f} V, 47 k − 100 k G–S, 1 %) | "
          f"≥ {I_G150_C * 1e6:.0f} µA | — | — |")
    print(f"| **SUM90P10 turn-on to V_GS 4.5 V** (Q_g max 146 nC at −4.5 V) | ≤ {T_BP_ON * 1e3:.2f} ms | BP_DLY min "
          f"{B.T_DLY[0] * 1e3:.1f} ms | **×{B.T_DLY[0] / T_BP_ON:.1f}** |")
    print(f"| Same, billed to the full 10 V swing (Q_g max 326 nC at the rev 11b {i_old * 1e6:.0f} µA, not needed: 4.5 V "
          f"already meets R_BP) | ≤ {326e-9 / i_old * 1e3:.2f} ms | BP_DLY min {B.T_DLY[0] * 1e3:.1f} ms | ×{B.T_DLY[0] / (326e-9 / i_old):.1f} |")
    print(f"| Rev 11b SUD50P06-15 corrected (doc 68940: Q_g max 165 nC at −10 V, rev 11b method) | ≤ "
          f"{Q_SUD50_MAX / i_old * 1e3:.2f} ms (rev 11b printed 0.63 ms from 60 nC) | BP_DLY min {B.T_DLY[0] * 1e3:.1f} ms | "
          f"×{B.T_DLY[0] / (Q_SUD50_MAX / i_old):.1f}: rev 11b conclusion held |")
    ipk = A.vprime(VMAXL) / A.r_bypass_min(VMAXL)
    print(f"| Healthy closed bypass drop (I_pk {ipk:.2f} A × R_BP {R_BP_C * 1e3:.0f} mΩ) | ≤ {ipk * R_BP_C:.3f} V | V_SD min "
          f"{B.V_SD[0]:.3f} V | **{B.V_SD[0] - ipk * R_BP_C:+.3f} V** (11b {B.V_SD[0] - ipk * 0.060:+.3f} V) |")
    print()
    K["R11C-BP-ON"] = f"{T_BP_ON * 1e3:.2f}"
    K["R11C-SD-CLOSED"] = f"{B.V_SD[0] - ipk * R_BP_C:+.3f}"


# ================================================================ C. cost
_r = R9._r


def rev11c_bom():
    rows, add, _ = B.rev11b_bom()
    out = []
    seen_oc1 = False
    for r in rows:
        ln = r[0]
        if ln == "R11-2":
            r = _r("R11-2", "Q150A,Q150B", "SUM90P10-19L-E3", "Vishay", "IR bypass P-FETs in series, -100 V 19 mOhm (LCSC "
                   "C468007 1,909)", "D2PAK", 3.6685, 2.8957, "jlc", 3)
        elif ln == "R11-4":
            r = _r("R11-4", "Z150,Z150B,Z153,Z154", "MMBZ5242BLT1G", "onsemi", "Q150a / Q150b / Q158 / Q162 V_GS clamps 12 V "
                   "(LCSC C236184 6,592)", "SOT-23", 0.0516, 0.0411, "jlc", 3)
        elif ln == "R11B-2":
            r = _r("R11B-2", "Q158,Q162", "DMP10H400SE-13", "Diodes", "Q158 R_PC series switch; Q162 LMR38020 VIN series "
                   "switch (-100 V; LCSC C156277 8,622)", "SOT-223", 0.4077, 0.3017, "jlc", 4)
        elif ln == "OC1":
            seen_oc1 = True
            r = _r("OC1", "R96", "PCSR2512BR020M6", "RESI", "O2 shunt 20 mohm 0.1 % 15 ppm/K (VBUCK total) (LCSC C19690158 "
                   "3,328)", "2512", 2.0707, 1.8376, "jlc", 2)
        out.append(r)
    out.append(_r("R11C-1", "U142", "REF3425IDBVR", "TI", "dedicated trip reference 2.5 V 0.05 % 6 ppm/K (EN tied to IN) "
                  "(LCSC C187836 20,057)", "SOT-23-6", 0.8316, 0.6343, "jlc", 6))
    add = dict(add)
    add["REF3125AIDBZR"] = add.get("REF3125AIDBZR", 0) - 1        # U142 moves to REF3425
    add = {k: v for k, v in add.items() if v}
    j = sum(dict(VS.J, SN74LVC1G17DBVR=5, REF3125AIDBZR=3, TPS3808G01DBVR=6)[k] * v for k, v in add.items())
    return out, add, j, seen_oc1


def sec_C():
    print("## C. Cost and parts delta (frozen estimator, live bom-v0.csv)\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, p8, Q = VS.cost_delta(nr, aq, aj)
    r1a, a1a, j1a_ = A.rev11a_bom()
    d1a, _, n1a, j1a, p1a, _ = VS.cost_delta(r1a, a1a, j1a_)
    r1b, a1b, j1b_ = B.rev11b_bom()
    d1b, _, n1b, j1b, p1b, _ = VS.cost_delta(r1b, a1b, j1b_)
    r1c, a1c, j1c_, oc1 = rev11c_bom()
    d1c, _, n1c, j1c, p1c, _ = VS.cost_delta(r1c, a1c, j1c_)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints | added parts |\n|---|"
          + "---|" * (len(Q) + 3))
    for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("rev 11a", d1a, n1a, j1a, p1a), ("rev 11b", d1b, n1b, j1b, p1b),
                           ("**rev 11c**", d1c, n1c, j1c, p1c)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
    print("\n| Rev 11c vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    for nm, d in (("rev 8", d8), ("rev 11a", d1a), ("rev 11b", d1b)):
        print(f"| {nm} | " + " | ".join(f"{d1c[q] - d[q]:+.2f}" for q in Q) + " |")
    print()
    K["R11C-COST-VS-R8"] = " / ".join(f"{d1c[q] - d8[q]:+.2f}" for q in Q)
    K["R11C-COST-VS-R11A"] = " / ".join(f"{d1c[q] - d1a[q]:+.2f}" for q in Q)
    K["R11C-COST-VS-R11B"] = " / ".join(f"{d1c[q] - d1b[q]:+.2f}" for q in Q)
    K["R11C-UNIQUE"] = f"{n1c} (rev 11b {n1b}, rev 11a {n1a})"
    K["R11C-PARTS"] = f"{p1c} (rev 11b {p1b})"
    print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
    for r in r1c:
        if r[0] in ("R11-2", "R11-4", "R11B-2", "OC1", "R11C-1"):
            print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
    print(f"\nOC1 (R96) row {'replaced' if oc1 else '**not found in the rev 11b row set: R96 billed via bom-v0.csv**'}. "
          f"Added to existing lines (vs base): {a1c}. Stock / price: LCSC public library, hardware/bom/evidence/"
          "jlc-r11c-*.json (2026-12-15 02:25–02:52 PST; reference price, not a purchase path). R97 / R98 (OC7, "
          "RT0603BRD07 series): Yageo RT0603BRD0714K9L C861133 3,384 / RT0603BRD0712K1L C705723 10,949 "
          "(jlc-r11c-5).\n")
    print("| Sourcing risk (rev 11c) | LCSC 2026-12-15 PST | Note |\n|---|---|---|")
    print("| TPS3808G01DBVR (U152A / U152B / U156a / U156b) | C19653: **0** | TI-direct / DigiKey / Mouser path [verify]; "
          "no drop-in second source with the CT = VDD 180–420 ms limits |")
    print("| PCSR2512BR020M6 (R96, RESI) | C19690158: 3,328 | single LCSC path; RESI data sheet in Chinese (TCR code M "
          "= 15 ppm/K from the listing) [verify]; alternates must be ≤ 0.1 % and ≤ 15 ppm/K or §N re-runs |")
    print("| SUM90P10-19L-E3 (Q150a / Q150b) | C468007: 1,909 | Vishay; SQM90P10-19L (AEC) is the same die class "
          "[verify] |")
    print("| WSLP1206R0200DEA (rev 11b R96) | C4123527: 0 | removed in 11c |\n")


def sec_BL(ith_override=None):
    rt, rb, v, rth, w = trip_c()
    ith = ith_of(w) if ith_override is None else ith_override
    tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
    lab = "rev 11c trip" if ith_override is None else f"trade-off I_th {ith * 1e3:.2f} mA (lead S1 547.1 read ungated)"
    print(f"## BL{'X' if ith_override else ''}. Persistent single fault from 1 s: DP with the {lab}\n")
    print(f"Divider R97 {rt / 1e3:g} k / R98 {rb / 1e3:g} k (S1 design {S1_GATED_DESIGN * 1e3:.1f} mA × {NUIS_K}); "
          f"trip max {w[2] * 1e3:.2f} mA; I_th billed **{ith * 1e3:.2f} mA**; τ {tau * 1e3:.3f} ms (R10TAUIDX "
          f"{os.environ.get('R10TAUIDX', '2')}); P_CAP {VF.P_CAP:.2f} W; OFF absorbing (≥ 360 ms, §H). Margin target "
          f"≥ {DP_MARGIN * 1e3:.0f} mVA under {DP_LIMIT} VA (worst VA ≤ {DP_LIMIT - DP_MARGIN:.3f}).\n")
    R10.sec_B(ith, tau)


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11c numbers (va_rev11c.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, RILIM {r_new} k, I_OS "
          f"max {VF.I_OS_MAX * 1e3:.1f} mA, ceiling onset {R10.ONSET * 1e3:.1f} ms. Sections: {' '.join(sorted(SECT))}. "
          f"Rev 11b sections (H S3 SD R F RA G2 D2 W) are re-run through va_rev11b with the rev 11c constants: R_BP "
          f"{R_BP_C * 1e3:.0f} mΩ (SUM90P10-19L), bypass turn-on {T_BP_ON * 1e3:.2f} ms, R96 ±{R96_TOL_C:.4%}, REF "
          f"±{REF_TOL_C:.3%}. Rev 11b prose that names SUD50P06 / SI2309CDS / BZX84C12 refers to the 11c parts of §V / §Z.\n")
    if "H" in SECT:
        B.sec_H()
    if "S2" in SECT:
        A.sec_S2()
    if "S3" in SECT:
        B.sec_S3()
    if "SD" in SECT:
        B.sec_SD()
        sec_SD_c()
    if "R" in SECT:
        B.sec_R()
    if "F" in SECT:
        B.sec_F()
    if "RA" in SECT:
        B.sec_RA()
    if "G2" in SECT:
        A.sec_G2()
    if "D2" in SECT:
        A.sec_D2()
    if "W" in SECT:
        B.sec_W()
    if "V" in SECT:
        sec_V()
    if "Z" in SECT:
        sec_Z()
    if "N" in SECT:
        sec_N()
    if "E" in SECT:
        B.sec_E()
    if "C" in SECT:
        sec_C()
    if "BL" in SECT:
        sec_BL()
    if "BLX" in SECT:
        sec_BL(ith_of(trip_c(S1_LEAD)[4]))
    if "D" in SECT:
        R10.sec_D()
    print("## Keys\n")
    for k, v in K.items():
        print(f"- {k}: {v}")
    for k, v in B.K.items():
        if not k.startswith("_"):
            print(f"- (11b fn) {k}: {v}")
    for k, v in A.K.items():
        if not k.startswith("_"):
            print(f"- (11a fn) {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
