#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11a models (docs/cr3-va-fault-plan.md rev 11a). CALCULATIONS, NOT MEASUREMENTS.

Rev 11a fixes the rev 11 parts-review return (#8 7723459893) by design (lead ruling #8 7723398513):
 - IR block: U150 TPS26600 eFuse removed. Precharge through R_PC (2 x 22 ohm 2512 in series); bypass Q150a + Q150b
   (two P-FETs in series) driven by a series 2N7002 chain Q151 (BP_OK) - Q156 (PERM) - Q157 (VRA_B), so no single
   stuck element closes the bypass. PERM (LVC74 half, Z152 rail fed from the AC terminals) is set only when the bulk is
   above V_RA (U156a, TPS3808) and the R_PC current sensor (Q154) reads low (SD_OK); it is cleared by U156a and by the
   Z152 POR. U156b independently opens the bypass through Q157 (VRA_B). BPF (other LVC74 half) latches a failed-open
   bypass dark until AC is removed. Buck EN is held low by any of BP_OK (D150), PERM (D151), VRA_B (D152) or BPF (Q153).
 - Crest detector divider 261 k / 32.4 k (U151 SENSE <= 5.5 V at 33 VAC), C_PK 68 nF.
 - U90 EN = BRANCH_ON' AND HOLD_OK (U157 LVC1G08) with a 100 k pull-down (hard low, no divider).
Sections (env R11A, default "A P R F D2 G2 Q S2 C"): A EN pin; P crest detector; R precharge ODE / SD / first light;
F first-second single-fault table (analytic); D2 short dip; G2 sag recovery; Q 2N7002 / Q150 drive; S2 17.5 VAC bus
and from-1 s VA with the doubled bypass resistance (sampled); C cost. "BL" runs the rev 10 DP (section B) with a
100 us set-chain latency billed on I_th (F4 sensitivity; numba). Run on Linux (fork pools)."""
import os
import math
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import va_rev11 as R11       # noqa: E402  (sets the rev 11 PCAP / ceiling environment)
R10, VF, RW, VS, R9 = R11.R10, R11.VF, R11.RW, R11.VS, R11.R9
SECT = set(os.environ.get("R11A", "A P R F D2 G2 Q S2 C").split())
K = {}
VMAXL = R11.VMAXL

# ================================================================ parts (see plan section 5; [verify] = pre-freeze hold P-OC10)
# R_PC: 2 x UNI-ROYAL 25121WF220JT4E (22 ohm 5 % 2512 1 W, LCSC C118189); tolerance + TCR 100 ppm/K over 65 K
R_PC1, R_PC_TOL = 22.0, 0.05 + 100e-6 * 65
# Q150a / Q150b SUD50P06-15-GE3: 15 mOhm max at V_GS -10 V; hot x 1.6 (rev 11); gate at the lowest re-arm bus ~9 V:
# billed x 1.25 more [verify Vishay 68986 fig. R_DS(on) vs V_GS]
R_Q150_HOT = R11.R_Q150
R_BP = 2 * R_Q150_HOT * 1.25
# U156a / U156b TPS3808G01DBVR (SBVS050): SENSE 0.405 V, threshold accuracy billed 1.5 % + divider 0.1 % x 2;
# hysteresis billed 2 % max [verify SBVS050 7.5]; t_PD billed 20 us; LVC74 CLR -> Q, D151 diode, LMR38020 EN: 30 us [E]
V_RA_NOM = 13.60
V_RA_TOL = 0.015 + 0.002
V_RA_FALL = (V_RA_NOM * (1 - V_RA_TOL), V_RA_NOM * (1 + V_RA_TOL))
V_RA_RISE_MAX = V_RA_FALL[1] * 1.02
T_RA_LAT = 50e-6
# Q154 MMBT3906 R_PC current sensor: R2 (E-B) 10 k / R1 30 k 1 %, V_EB(on) billed 0.45-0.85 V over -40..85 C [verify
# onsemi MMBT3906LT1G fig. V_BE(on)]; threshold across R_PC = V_EB x (R1 + R2) / R2
V_EB = (0.45, 0.85)
DIV_SD = 4.0
V_SD = (V_EB[0] * DIV_SD * 0.98, V_EB[1] * DIV_SD * 1.02)
# stretch: 100 nF X7R 10 % + 470 k 1 %, charged to the Z152 rail (5.1 V), 74LVC2G14 V_T- 1.16-2.0 V at V_CC 4.5 V [verify]
C_ST, R_ST = 100e-9, 470e3
T_ST = (R_ST * 0.99 * C_ST * 0.9 * math.log(4.6 / 2.0), R_ST * 1.01 * C_ST * 1.1 * math.log(5.4 / 1.16))
# bulk-side leak while the buck is held off: U151 V_DD feed, LMR38020 shutdown + EN divider, 2 x U156 divider,
# Q150 G-S 100 k (gates off), U151 PK divider is line-side [E, verify at schematic]
I_LEAK = 2.0e-3
VD_MIN, VD_MAX = 0.5, 1.0                          # bridge diode drop per diode, bounds used [E]
C_MIN, C_MAX = R11.C_BULK
P_MAX = R11.p_bulk_max()
# new crest-detector values
R_PKT, R_PKB_NEW, C_PK_NEW = R11.R_PKT, 32.4e3, 68e-9
R11.R_PKB = R_PKB_NEW
R11.C_PK = C_PK_NEW
I_PK = (math.sqrt(2) * VMAXL) / (R_PKT + R_PKB_NEW) + C_PK_NEW * (1 + R11.C_PK_TOL) * R11.DVDT
# Z152 rail from the AC terminals: BAV70 diode-OR -> 22 k -> 4.7 uF + BZX84C5V1 (peak line current bounded by
# (V_crest - 5.1) / 22 k)
I_Z152 = (math.sqrt(2) * VMAXL - 0.3 - 4.8) / (22e3 * 0.99)
# bridge (+) node capacitance with U150 removed: 0.1 uF 100 V X7R decoupling + Q150a C_oss + Q154, billed 0.22 uF
C_IN = 0.22e-6
I_CIN = C_IN * R11.DVDT
I_UP = I_CIN + R11.I_PFB + I_PK + I_Z152
T_BP = R11.t_ct(R11.C_CT151_RANGE)
T152 = R11.t_ct(R11.C_CT152_RANGE)
SRC = dict(RW.SUP)


def vprime(vrms):
    return math.sqrt(2) * vrms - 2 * VD_MIN


def r_bypass_min(vrms):
    return SRC[vrms] + RW.RS * 0.95                 # Q150 counted as 0 ohm, fuse 0


def r_pc_path_min(vrms, n_pc=2):
    return SRC[vrms] + RW.RS * 0.95 + n_pc * R_PC1 * (1 - R_PC_TOL)


def r_pc_path_max(vrms, n_pc=2):
    return SRC[vrms] + RW.RF_MAX + RW.RS * 1.05 + n_pc * R_PC1 * (1 + R_PC_TOL)


# ================================================================ A. U90 EN pin
def sec_A():
    print("## A. U90 EN pin with the hold-off asserted (F1)\n")
    vol_and = 0.10        # SN74LVC1G08 V_OL max at I_OL 100 uA, V_CC 1.65-5.5 V (SCES217) [verify]
    i_en = 1e-6           # TPS2553 EN input leakage billed [verify SLVS841]
    vil_2553 = 0.66       # TPS2553 EN V_IL (rev 11 plan) [verify SLVS841 7.5]
    vol_rst = 0.25        # TPS389001 RESET V_OL at 2 mA (actual sink 35 uA from the 100 k pull-up)
    vil_lvc = 0.70        # LVC1G08 V_IL max at V_CC 2.3-2.7 V (0.8 V at 3.0-3.6 V)
    print("| Condition | EN pin (worst) | Threshold | Margin |\n|---|---|---|---|")
    print(f"| U157 output low (V_SYS ≥ 1.65 V) | ≤ {vol_and:.2f} V (V_OL at 100 µA; the EN load is ≤ {i_en * 1e6:.0f} µA) | "
          f"V_IL {vil_2553} V | **{vil_2553 - vol_and:+.2f} V** |")
    print(f"| U152 RESET asserted → U157 input B | ≤ {vol_rst:.2f} V | LVC V_IL {vil_lvc} V | {vil_lvc - vol_rst:+.2f} V |")
    print(f"| V_SYS < 1.65 V (U157 unpowered, I_off high-Z) | ≤ {i_en * 100e3:.2f} V (EN leakage × 100 kΩ pull-down) | "
          f"V_IL {vil_2553} V; also TPS2553 UVLO | {vil_2553 - i_en * 100e3:+.2f} V |\n")
    K["R11A-EN-MARGIN"] = f"{vil_2553 - vol_and:+.2f}"


# ================================================================ P. crest detector
def sec_P(vtpk175=20.59):
    print("## P. U151 crest detector with the new divider (F2b)\n")
    tol = R11.R_PK_TOL
    smax = (math.sqrt(2) * VMAXL - R11.VF_BAV70[0]) * R_PKB_NEW * (1 + tol) / (R_PKT * (1 - tol) + R_PKB_NEW * (1 + tol))
    lo, hi, hirise = R11.pk_threshold()
    tp = R11.tau_pk()
    tl = R11.t_loss()
    trst = tl + R11.T_BP_OFF
    pk_min = (vtpk175 - R11.VF_BAV70[1]) * math.exp(-(1 / 120) / tp[0])
    print(f"R_T {R_PKT / 1e3:.0f} k / R_B {R_PKB_NEW / 1e3:.1f} k 0.1 %, C_PK {C_PK_NEW * 1e9:.0f} nF C0G 5 % "
          f"(GRM3195C2A683JA01D, 100 V).\n")
    print("| Quantity | Value | Requirement |\n|---|---|---|")
    print(f"| SENSE max at 33 VAC (crest − BAV70 min 0.3 V) | **{smax:.2f} V** | ≤ 5.5 V (TPS389001 SENSE recommended) |")
    print(f"| PK threshold falling min / max, rising max | {lo:.2f} / {hi:.2f} / {hirise:.2f} V | — |")
    print(f"| τ min / max | {tp[0] * 1e3:.2f} / {tp[1] * 1e3:.2f} ms | — |")
    print(f"| Hold at 17.5 VAC (lowest terminal crest {vtpk175:.2f} V − 1.0 V, 8.33 ms at τ min) | PK ≥ {pk_min:.2f} V, "
          f"**margin {pk_min - hi:+.2f} V** | > 0 |")
    print(f"| Loss detect at 33 VAC | t_loss {tl * 1e3:.1f} ms, t_rst {trst * 1e3:.1f} ms | — |")
    print(f"| Line current of the detector at 33 VAC (divider + C_PK dv/dt) | {I_PK * 1e3:.2f} mA | in I_UP |\n")
    K["R11A-SENSE-MAX"] = f"{smax:.2f}"
    K["R11A-PK-HOLD"] = f"{pk_min - hi:+.2f}"
    K["R11A-TRST"] = f"{trst * 1e3:.1f}"
    K["_trst"] = trst


# ================================================================ R. precharge ODE, SD, first light
def pre_ode(vrms, R, C, vd, leak, T, n=2000, rpc=None):
    """Precharge from 0 V through R (bypass open, buck held off). Returns the bulk voltage at each 1 ms and, if rpc is
    given, the last time the R_PC voltage exceeded each listed threshold."""
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * n)
    vc, out, last = 0.0, {}, {}
    for k in range(int(T / dt)):
        t = k * dt
        vs = abs(math.sqrt(2) * vrms * math.sin(w * t)) - 2 * vd
        i = max((vs - vc) / R, 0.0)
        vc += (i - leak) * dt / C
        vc = max(vc, 0.0)
        if rpc is not None:
            for th in rpc[1]:
                if i * rpc[0] > th:
                    last[th] = t
        if k % (n // 60 // 1 or 1) == 0:
            out[round(t, 4)] = vc
    return vc, out, last


def v_at(vrms, t, n_pc=2):
    """Lower bound of the bulk at time t (largest R, C max, diode drop max, leak), from 0 V."""
    vc, _, _ = pre_ode(vrms, r_pc_path_max(vrms, n_pc), C_MAX, VD_MAX, I_LEAK, t)
    return vc


def sec_R():
    print("## R. Precharge through R_PC: worst-case ODE, SD clear time, first light (F3, F7)\n")
    print(f"R_PC 2 × {R_PC1:.0f} Ω ±{R_PC_TOL * 100:.2f} % (incl. TCR); path R = source + fuse (17.5 VAC) + R_S + R_PC. "
          f"Lower-bound ODE: R max, C max {C_MAX * 1e6:.0f} µF, bridge drop {VD_MAX} V per diode, leak {I_LEAK * 1e3:.1f} mA. "
          f"SD threshold across R_PC: V_EB {V_EB[0]}–{V_EB[1]} V × {DIV_SD:.0f} → **{V_SD[0]:.2f}–{V_SD[1]:.2f} V**; stretch "
          f"{T_ST[0] * 1e3:.0f}–{T_ST[1] * 1e3:.0f} ms. T_bp (U151) {T_BP[0]:.3f}–{T_BP[1]:.3f} s.\n")
    print("| Line VAC | R path max | v_lb(T_bp min) | e_c = V′ − v_lb | SD last above V_SD min (slow corner) | SD_OK by (+ stretch max) | vs T_bp min |")
    print("|---|---|---|---|---|---|---|")
    worst_sd = 0.0
    K["_ec_ode"] = {}
    for v, s in RW.SUP:
        R = r_pc_path_max(v)
        vc, _, last = pre_ode(v, R, C_MAX, VD_MAX, I_LEAK, 0.7, rpc=(2 * R_PC1 * (1 + R_PC_TOL), (V_SD[0],)))
        vlb = v_at(v, T_BP[0])
        ec = vprime(v) - vlb
        K["_ec_ode"][v] = ec
        tsd = last.get(V_SD[0], 0.0) + T_ST[1]
        worst_sd = max(worst_sd, tsd)
        print(f"| {v} | {R:.1f} Ω | {vlb:.2f} V | {ec:.2f} V | {last.get(V_SD[0], 0.0) * 1e3:.0f} ms | {tsd * 1e3:.0f} ms | "
              f"{(T_BP[0] - tsd) * 1e3:+.0f} ms |")
    K["R11A-SD-CLEAR"] = f"{worst_sd * 1e3:.0f}"
    K["R11A-EC-ODE"] = f"{max(K['_ec_ode'].values()):.2f}"
    tcl = max(T_BP[1], worst_sd)
    held = tcl + 0.020 + 0.020 + 1.30 + 0.050
    rail = tcl + 0.020 + T152[1] + 0.020 + 1.30 + 0.050
    print(f"\nClosure ≤ max(T_bp max, SD_OK) = {tcl:.3f} s.\n")
    print("| First light after AC return | Sum | UX ≤ 2.0 s |\n|---|---|---|")
    print(f"| V_SYS held up by the store | closure {tcl:.3f} + SHED clear poll 0.020 + first U90_EN poll 0.020 + epoch 1.30 + "
          f"BL_EN / frame 0.050 = **{held:.2f} s** | {'pass' if held <= 2.0 else 'FLAG'} |")
    print(f"| V_SYS restarted (store empty) | closure {tcl:.3f} + buck soft start 0.020 + U152 power-up t_D max {T152[1]:.3f} + "
          f"0.020 + 1.30 + 0.050 = **{rail:.2f} s** | {'pass' if rail <= 2.0 else 'FLAG to UX'} |\n")
    K["R11A-FL-HELD"] = f"{held:.2f}"
    K["R11A-FL-RAIL"] = f"{rail:.2f}"


# ================================================================ F. first-second single-fault table
def phase_a2(vrms, r_a):
    """Precharge phase: int i^2 R <= 1/2 C V'^2 + V' I_LEAK T (source never exceeds V'), per 200 ms."""
    vp = vprime(vrms)
    return (0.5 * C_MAX * vp ** 2 + vp * I_LEAK * 0.6) / r_a / 0.2


def fb_rms(vrms, v0, p, T=0.2, n=2000):
    """Load-feedback term: rms over T of P/v1 - P/v2, v1 from v0 and v2 from the steady state, both on the slowest
    bypass path (R max incl. R_BP, C max, V_D max) with the same constant-power bulk load p."""
    rmax = SRC[vrms] + (RW.RF_MAX if vrms == 17.5 else 0.0) + RW.RS * 1.05 + R_BP
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * n)

    def step(vc, t):
        vs = abs(math.sqrt(2) * vrms * math.sin(w * t)) - 2 * VD_MAX
        pl = p if vc >= V_RA_FALL[0] else 0.0         # below V_RA U156 holds the buck EN low (D151 / D152)
        return vc + (max((vs - vc) / rmax, 0.0) - pl / max(vc, 1.0)) * dt / C_MAX

    def ld(vc):
        return p / vc if vc >= V_RA_FALL[0] else 0.0

    v2 = vprime(vrms)
    for k in range(int(0.3 / dt)):
        v2 = step(v2, k * dt)
    v1, s2 = v0, 0.0
    for k in range(int(T / dt)):
        t = k * dt
        v1, v2 = step(v1, t), step(v2, t)
        s2 += max(ld(v1) - ld(v2), 0.0) ** 2 * dt
    return math.sqrt(s2 / T)


def phase_b(vrms, e_c, va_ss=5.1, p=P_MAX):
    """After the bypass closes at error e_c (Minkowski, comparison with the same-load steady trajectory): excess
    recharge sqrt(1/2 C_max e_c^2 / R_min / 0.2) + steady <= va_ss / V + load feedback."""
    iexc = math.sqrt(0.5 * C_MAX * e_c ** 2 / r_bypass_min(vrms) / 0.2)
    iss = va_ss / vrms
    ifb = fb_rms(vrms, vprime(vrms) - e_c, p)
    return iexc + iss + ifb, iexc, iss, ifb


def bound(vrms, r_a, e_c):
    a2 = phase_a2(vrms, r_a)
    ib, iexc, iss, ifb = phase_b(vrms, e_c)
    i = math.sqrt(a2 + ib ** 2) + I_UP
    return vrms * i, math.sqrt(a2), ib, ifb


def e_sd(vrms, n_pc=2):
    """Closure error when the bypass waits for SD_OK: crest current below V_SD max / R_PC min."""
    return V_SD[1] * r_pc_path_max(17.5, n_pc) / (n_pc * R_PC1 * (1 - R_PC_TOL)) + 2 * (VD_MAX - VD_MIN)


def sec_F():
    print("## F. First second: analytic bound and single-fault table (F3)\n")
    print("Line current = precharge phase (a) + post-closure phase (b), disjoint intervals in any 200 ms window, so "
          "∫i² adds; I_UP (C_IN dv/dt, PFB, crest detector, Z152 rail) added at its peak (Minkowski).\n")
    print(f"- (a) Source never exceeds V′ = √2 V − 2 × {VD_MIN} V, so ∫i²R ≤ ∫i (V′ − v_c) ≤ ½ C_max V′² + V′ I_LEAK × 0.6 s "
          "with R the smallest resistance of the precharge path.")
    print(f"- (b) After closure with error e_c (comparison with the same-load trajectory started full, Minkowski): excess "
          f"recharge √(½ C_max e_c² / R_min / 0.2) (R_min = source + R_S × 0.95, Q150 0 Ω) + steady ≤ 5.1 VA / V (G single "
          f"fault billed in every row) + load feedback (rms of P/v₁ − P/v₂ over 200 ms, slow-corner ODE, P_max {P_MAX:.2f} W "
          "= G burst / η billed continuous). Assumption stated in the plan: the excess line current of the trajectory that "
          "starts e_c low is bounded by its i²R energy ½ C e_c² (the trajectory stays below the full one).")
    print(f"- I_UP {I_UP * 1e3:.2f} mA (C_IN {C_IN * 1e6:.2f} µF: {I_CIN * 1e3:.2f}, PFB {R11.I_PFB * 1e3:.2f}, PK {I_PK * 1e3:.2f}, Z152 "
          f"{I_Z152 * 1e3:.2f}).\n")
    ec_sd = e_sd(17.5)
    ec_sd1 = e_sd(17.5, n_pc=1)
    ode = K.get("_ec_ode") or {v: vprime(v) - v_at(v, T_BP[0]) for v, _ in RW.SUP}
    rows = [
        ("Intact (closure = BP_OK ∧ PERM ∧ VRA_B; PERM needs SD_OK)", 2, lambda v: ec_sd, "SD-gated"),
        ("One R_PC shorted", 1, lambda v: ec_sd1, "SD-gated (one R_PC)"),
        ("Q150a or Q150b shorted", 2, lambda v: ec_sd, "other FET still switches"),
        ("Q151 shorted, or U151 RESET stuck released / C_CT151 open or shorted", 2, lambda v: ec_sd,
         "PERM ∧ VRA_B still SD-gated"),
        ("Q157 shorted, or U156b stuck released", 2, lambda v: ec_sd, "PERM still SD-gated"),
        ("Q156 shorted, or PERM stuck set, or SD stuck low (SD_OK = 1)", 2, lambda v: ode[v],
         "closure at T_bp min, e_c from the ODE"),
        ("U156a stuck released (PERM CLR̅ never asserted)", 2, lambda v: ec_sd, "PERM still clocked only by SD_OK"),
        ("D150, D151 or D152 open", 2, lambda v: ec_sd, "buck still held by the other two"),
    ]
    print("| Single fault | e_c rule | worst e_c | I_a | I_b | of which feedback | **VA (worst line)** | vs 16.5 / 17 |\n|---|---|---|---|---|---|---|---|")
    worst = 0.0
    for nm, npc, ecf, rule in rows:
        best = None
        for v, _ in RW.SUP:
            va, ia, ib, dv = bound(v, r_pc_path_min(v, npc), ecf(v))
            if best is None or va > best[0]:
                best = (va, ia, ib, dv, v, ecf(v))
        va, ia, ib, dv, v, ec = best
        worst = max(worst, va)
        print(f"| {nm} | {rule} | {ec:.2f} V | {ia:.3f} A | {ib:.3f} A | {dv * 1e3:.1f} mA | **{va:.2f}** ({v} VAC) | "
              f"{16.5 - va:+.2f} / {17 - va:+.2f} |")
        if nm.startswith("Intact"):
            K["R11A-F1-INTACT"] = f"{va:.2f}"
    print("| SD stuck high (SD_OK = 0), PERM stuck clear, U156a/b stuck asserted, Q151/Q156/Q157 open, R_PC open, Z150 "
          "short, Z151 or Z152 short, U151 RESET stuck low | — | — | — | — | — | precharge only (≤ phase a), then dark | fail-dark |")
    print("| BPF stuck set | — | — | — | — | — | buck held off (Q153): precharge only | fail-dark |")
    print("| BPF stuck clear / Q153 open | — | — | — | — | — | no VA effect (latent: a failed-open bypass is not latched) | latent |\n")
    print(f"**Worst single fault {worst:.2f} VA ≤ 16.5 (margin {16.5 - worst:+.2f} VA).** e_c (SD-gated) = V_SD max × R_path max "
          f"(17.5 VAC, 4 Ω, fuse) / R_PC min + 2 (V_D max − V_D min) = {ec_sd:.2f} V (one R_PC: {ec_sd1:.2f} V).\n")
    K["R11A-F1-WORST"] = f"{worst:.2f}"
    K["R11A-EC-SD"] = f"{ec_sd:.2f}"


# ================================================================ D2. short dip, G2. sag recovery
def sec_D2():
    trst = K.get("_trst") or (R11.t_loss() + R11.T_BP_OFF)
    vp = vprime(VMAXL)
    vlo = math.sqrt(max(vp ** 2 - 2 * P_MAX * trst / C_MIN, 0.0))
    rmin = r_bypass_min(VMAXL)
    irec = math.sqrt(0.5 * C_MAX * (vp - vlo) ** 2 / rmin / 0.2)
    iss = 5.1 / VMAXL
    ifb = P_MAX / max(vlo, V_RA_FALL[0]) - P_MAX / vp
    i = irec + iss + ifb + I_UP
    print("## D2. Dropouts shorter than t_rst (bypass held)\n")
    print(f"t_rst {trst * 1e3:.1f} ms; bulk at P_max {P_MAX:.2f} W, C_min: v_lo ≥ {vlo:.2f} V "
          f"({'above' if vlo > V_RA_FALL[1] else 'BELOW'} V_RA max {V_RA_FALL[1]:.2f} V, so U156 does not re-arm). "
          f"Recharge ½ C_max (V′ − v_lo)² / R_min → {irec:.4f} A; same-load trajectory ≤ 5.1 VA → {iss:.4f} A; load "
          f"feedback P/v_lo − P/V′ → {ifb:.4f} A; I_UP {I_UP:.4f} A. **≤ {VMAXL * i:.2f} VA** (vs 16.5: "
          f"{16.5 - VMAXL * i:+.2f}).\n")
    K["R11A-DIP"] = f"{VMAXL * i:.2f}"


def sec_G2():
    print("## G2. Sag recovery with the bulk re-arm (F8)\n")
    vp = vprime(VMAXL)
    rmin = r_bypass_min(VMAXL)
    dvl = P_MAX * T_RA_LAT / (V_RA_FALL[0] * C_MIN)
    e0 = vp - (V_RA_FALL[0] - dvl)
    print(f"V_RA falling {V_RA_FALL[0]:.2f}–{V_RA_FALL[1]:.2f} V, rising ≤ {V_RA_RISE_MAX:.2f} V (U156a / U156b, separate "
          f"nodes). Latency to buck off {T_RA_LAT * 1e6:.0f} µs → extra droop {dvl * 1e3:.0f} mV at P_max.\n")
    print("Any sag (any depth, any duration) ends in one of two states when the line returns to 33 VAC:\n")
    print(f"1. Bulk ≥ V_RA (no re-arm): bypass still closed, error e₀ ≤ V′ − V_RA min + droop = {e0:.2f} V.")
    print("2. Bulk < V_RA, or the crest was lost > t_rst: re-armed (bypass open, buck off); recovery is the precharge "
          "phase (a) then an SD-gated closure (b), as the first second.\n")
    irec = math.sqrt(0.5 * C_MAX * e0 ** 2 / rmin / 0.2)
    iss = 3.25 / VMAXL
    # load feedback: rms over 200 ms of P/v(t) - P/V' along the slowest recovery (R max, C max, V_D max) from V_RA min,
    # P = the state D bulk peak billed continuous: SHED is set (bulk < V_LL), so the display branch and any G fault on it
    # are off; a stuck U78 (single fault) leaves at most state D
    pd = max(RW.scen("D", VF.P_CAP)[:2]) / RW.ETA
    ifb = fb_rms(VMAXL, V_RA_FALL[0] - dvl, pd)
    i1 = irec + iss + ifb + I_UP
    va2 = max(bound(v, r_pc_path_min(v), e_sd(17.5))[0] for v, _ in RW.SUP)
    print("| Case | Terms | Bound | vs 16.5 |\n|---|---|---|---|")
    print(f"| 1. No re-arm needed (bulk ≥ V_RA) | recharge √(½ C_max e₀² / R_min / 0.2) = {irec:.4f} A + steady "
          f"(SHED set below V_LL; a stuck U78 gives the normal ≤ 3.25 VA) {iss:.4f} A + load feedback {ifb:.4f} A + I_UP "
          f"{I_UP:.4f} A | **{VMAXL * i1:.2f} VA** | {16.5 - VMAXL * i1:+.2f} |")
    print(f"| 2. Re-armed | as section F intact | **{va2:.2f} VA** | {16.5 - va2:+.2f} |")
    e0f = vp - V_RA_RISE_MAX
    print(f"| Single fault in the re-arm (PERM stuck set, U156a dead, Q156 short) | U156b / Q157 still opens the bypass "
          f"and D152 stops the buck: case 1 bound applies; re-closure by VRA_B at ≥ V_RA rise (e ≤ {e0f:.2f} V < e₀), or "
          f"BPF latches dark if R_PC current persists ≥ 10 ms with BP_CMD high (VA-safe, reported) | "
          f"≤ {VMAXL * i1:.2f} VA | {16.5 - VMAXL * i1:+.2f} |")
    print("| Single fault on the other path (U156b, Q157, D154) | U156a clears PERM: case 2 | as case 2 | — |\n")
    print("Re-engagement: after a re-arm PERM sets again only on VRA_DLY ∧ SD_OK, i.e. bulk back above V_RA and R_PC "
          "current low; the bypass then closes with BP_OK still high (crest present). PERM CLR̅ is a wired-AND of U156a, "
          "VRA_B (D154) and BP_OK (D155), so either re-arm path or a crest loss > t_rst clears PERM and BP_CMD (no false BPF "
          "on a sag between the two U156 thresholds). Double faults (both U156 paths) fall "
          "back to the crest-only release (t_rst) and are outside the bound.\n")
    K["R11A-SAG-NORA"] = f"{VMAXL * i1:.2f}"
    K["R11A-SAG-RA"] = f"{va2:.2f}"


# ================================================================ Q. 2N7002 / Q150 drive
def sec_Q():
    print("## Q. Driver chain and Q150 gate (F9 / ruling)\n")
    vb = (V_RA_FALL[0], vprime(VMAXL) + 2 * VD_MIN)
    rg, rgs, vz = 47e3, 100e3, 12.0
    vgs_lo = vb[0] * rgs / (rgs + rg)
    ig = (vb[1] - vz) / rg
    print("| Item | Value | Limit / requirement | Margin |\n|---|---|---|---|")
    print(f"| 2N7002 V_GS (gate from the Z151 / Z152 rail ≥ 4.8 V; BP_OK V_OL ≤ 0.25 V off) | ≥ 4.7 V on, ≤ 0.25 V off | "
          f"V_GS(th) 1.0–2.5 V (Nexperia 2N7002,215) | +2.2 V / +0.75 V |")
    print(f"| 2N7002 V_DS (open chain, gate-node clamp is Z150) | ≤ {vb[1]:.1f} V (33 VAC crest) | 60 V | {60 - vb[1]:+.1f} V "
          "(flag: no surge margin beyond the line TVS) |")
    print(f"| Chain current per Q150 gate (47 k) at the 33 VAC crest | {ig * 1e3:.2f} mA ×2 | 2N7002 I_D 300 mA | — |")
    print(f"| Chain drop (3 × R_DS(on) ≤ 5.3 Ω at V_GS 4.5 V [verify]) | {3 * 5.3 * 2 * ig * 1e3:.0f} mV | — | — |")
    print(f"| Q150 V_GS at the lowest bus that keeps the bypass (V_RA min {vb[0]:.2f} V) | {vgs_lo:.1f} V | SUD50P06-15 spec at "
          "4.5 and 10 V; R_DS(on) billed ×1.25 → path R_BP |" f" {R_BP * 1e3:.0f} mΩ |")
    print(f"| Q150 V_GS at 33 VAC | clamped {vz:.0f} V (Z150, Z150b) | ±20 V | +8 V |\n")
    K["R11A-RBP"] = f"{R_BP * 1e3:.0f}"


# ================================================================ S2. 17.5 VAC bus and from-1 s VA with the doubled bypass
def _s2_job(a):
    nm, v, s, cm, rm, ph, rbp = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0)
    r = R11.sim_il(v, s, rb, RW.C0 * cm, ld, T=2.6, ilim=9.9, t_bp=0.0, rbp=rbp,
                   vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0)
    return a + (r["va"], r["vmin"], r["vtpk"])


def sec_S2():
    print("## S2. Doubled bypass resistance: from-1 s VA and the 17.5 VAC bus (sampled cross-check)\n")
    jobs = [(nm, v, s, cm, rm, ph, rbp) for nm in ("E2", "B10", "D", "G") for v, s in RW.SUP for cm, rm in RW.CORN
            for ph in (0, 2) for rbp in (R_Q150_HOT, R_BP)]
    with Pool() as pool:
        rr = pool.map(_s2_job, jobs, chunksize=2)
    print(f"Precharged start, loads from t = 0, every supply × C / R_S corner × 2 burst phases; rev 11 single Q150 "
          f"({R_Q150_HOT * 1e3:.0f} mΩ) vs rev 11a Q150a + Q150b ({R_BP * 1e3:.0f} mΩ).\n")
    print("| State | Limit | VA from 1 s rev 11 / **11a** | Margin 11a | Bus min at 17.5 VAC rev 11 / **11a** | vs V_RA fall max |\n"
          "|---|---|---|---|---|---|")
    for nm in ("E2", "B10", "D", "G"):
        lim = 5.1 if nm == "G" else 3.25
        g = lambda rbp, k: [r[k] for r in rr if r[0] == nm and r[6] == rbp]
        va0, va1 = max(g(R_Q150_HOT, 7)), max(g(R_BP, 7))
        b0 = min(r[8] for r in rr if r[0] == nm and r[6] == R_Q150_HOT and r[1] == 17.5)
        b1 = min(r[8] for r in rr if r[0] == nm and r[6] == R_BP and r[1] == 17.5)
        print(f"| {nm} | {lim} | {va0:.4f} / **{va1:.4f}** | {(lim - va1) * 1e3:+.1f} mVA | {b0:.2f} / **{b1:.2f} V** | "
              f"{b1 - V_RA_FALL[1]:+.2f} V |")
        K[f"R11A-S2-{nm}"] = f"{va1:.4f}"
        K[f"R11A-S2-BUS-{nm}"] = f"{b1:.2f}"
    vt = min(r[9] for r in rr if r[1] == 17.5)
    print("\nG is the untripped I_OS-max reference (rework.py note: superseded; the 5.1 VA single fault is the DP / retry "
          "analysis); only its Δ between the two bypass resistances is read here.\n")
    K["R11A-VTPK175"] = f"{vt:.2f}"
    print(f"\nLowest terminal crest at 17.5 VAC: {vt:.2f} V (section P hold uses it).\n")
    return vt


# ================================================================ C. cost
_r = R9._r


def rev11a_bom():
    rows, add, _ = R11.rev11_bom()
    out = []
    for r in rows:
        if r[0] == "R11-1":
            continue                                   # U150 TPS26600 removed
        if r[0] == "R11-2":
            r = _r("R11-2", "Q150A,Q150B", "SUD50P06-15-GE3", "Vishay", "IR bypass P-FETs in series, -60 V 15 mOhm (LCSC "
                   "C141584 3,159)", "DPAK", 2.943, 2.3593, "jlc", 3)
        elif r[0] == "R11-3":
            r = _r("R11-3", "Q151,Q153,Q156,Q157", "2N7002,215", "Nexperia", "bypass driver chain BP_OK / PERM / VRA_B in "
                   "series; Q153 BPF holds buck EN (LCSC C65189 920,887; replaces BSS123, Q152 removed)", "SOT-23", 0.0155,
                   0.0155, "jlc", 3)
        elif r[0] == "R11-4":
            r = _r("R11-4", "Z150,Z150B", "BZX84C12-7-F", "Diodes", "Q150a / Q150b V_GS clamps 12 V (LCSC 233, thin)",
                   "SOT-23", 0.2803, 0.2221, "jlc", 3)
        elif r[0] == "R11-5":
            r = _r("R11-5", "Z151,Z152", "BZX84C5V1-7-F", "Diodes", "U151 V_DD rail (bulk); Z152 PERM/BPF logic rail from "
                   "the AC terminals (LCSC C124209 5,341)", "SOT-23", 0.1476, 0.1179, "jlc", 3)
        elif r[0] == "R11-6":
            r = _r("R11-6", "D25,D26", "BAV70,215", "Nexperia", "crest detector diode-OR; Z152 rail diode-OR (LCSC C2501 "
                   "645,447)", "SOT-23", 0.0105, 0.0105, "jlc", 3)
        elif r[0] == "R11-10":
            r = _r("R11-10", "MISC37", "R_PK 261 k / 32.4 k 0.1 %, C_IN 0.22 uF 100 V, Q150a/b G-S 2 x 100 k + gate 2 x 47 k, "
                   "U151 V_DD 47 k + 1 uF, Z152 22 k + 4.7 uF 10 V, 4 x 100 k pull-ups (RESET151, RESET152, VRA_A, VRA_B), "
                   "U156 dividers 2 x (1 M / 30.9 k 0.1 %), Q154 10 k / 30 k 1 %, stretch 100 nF + 470 k, VRA_DLY and BP_DLY "
                   "RC (2 x 10 k + 2 x 100 nF / 1 uF), PERM CLR wired-AND 2 x 10 k (D154 / D155), MR152 stretch 100 k + "
                   "100 pF, U90 EN 100 k pull-down, U159 input 1 k, 6 x 100 nF decap",
                   "various", "rev 11a passives", "0402/0603/0805", 0.35, 0.22, "est", 76)
        out.append(r)
    out += [
        _r("R11A-1", "R150,R151", "25121WF220JT4E", "UNI-ROYAL", "R_PC precharge 2 x 22 ohm 5 % 2512 1 W (LCSC C118189 "
           "47,206; pulse rating [verify])", "2512", 0.0328, 0.0263, "jlc", 2),
        _r("R11A-2", "Q154", "MMBT3906LT1G", "onsemi", "R_PC current sensor (SD) PNP (LCSC C53444 388,379)", "SOT-23", 0.0175,
           0.0175, "jlc", 3),
        _r("R11A-3", "U161", "SN74LVC74APWR", "TI", "PERM and BPF latches on the Z152 rail (LCSC C350561 2,227)",
           "TSSOP-14", 0.3066, 0.2299, "jlc", 14),
        _r("R11A-4", "U162", "SN74LVC2G08DCUR", "TI", "PERM clock = VRA_DLY AND SD_OK; BP_CMD = BP_OK AND PERM (LCSC "
           "C91875 6,260)", "VSSOP-8", 0.4088, 0.3191, "jlc", 8),
        _r("R11A-5", "U159,U164", "74LVC2G14GW,125", "Nexperia", "U159 BR_RDY Schmitt (2 inverters on U90 OUT); U164 SD_OK / "
           "SD_HI (LCSC C6085 23,404)", "SOT-363", 0.1241, 0.0976, "jlc", 6),
        _r("R11A-6", "D151,D152,D153,D154,D155", "BAT54,215", "Nexperia", "D151 PERM / D152 VRA_B hold LMR38020 EN; D153 "
           "MR152 stretcher; D154 / D155 PERM CLR wired-AND from VRA_B / BP_OK (LCSC C85084 18,689)", "SOT-23", 0.0177,
           0.0177, "jlc", 3),
        _r("R11A-7", "C150", "GRM3195C2A683JA01D", "Murata", "C_PK 68 nF C0G 5 % 100 V (LCSC C20879544 5,549)", "1206", 0.3653,
           0.2821, "jlc", 2)]
    add = dict(add)
    add["SN74LVC1G08DBVR"] = add.get("SN74LVC1G08DBVR", 0) + 3      # U157 U90 EN; U158 ISL_OK (U117 CLR); U163 BPF clock
    add["SN74LVC1G74DCUR"] = add.get("SN74LVC1G74DCUR", 0) + 1      # U160 sticky disable bit
    add["TPS3808G01DBVR"] = add.get("TPS3808G01DBVR", 0) + 2        # U156a / U156b bulk re-arm
    j = sum(dict(VS.J, SN74LVC1G17DBVR=5, REF3125AIDBZR=3, TPS3808G01DBVR=6)[k] * v for k, v in add.items())
    return out, add, j


def sec_C():
    print("## C. Cost and parts delta (frozen estimator, live bom-v0.csv)\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, p8, Q = VS.cost_delta(nr, aq, aj)
    rb_, ab_, jb_ = R10.rev10_bom(True)
    db, _, nb, jb, pb, _ = VS.cost_delta(rb_, ab_, jb_)
    r11, a11, j11_ = R11.rev11_bom()
    d11, _, n11, j11, p11, _ = VS.cost_delta(r11, a11, j11_)
    r1a, a1a, j1a_ = rev11a_bom()
    d1a, _, n1a, j1a, p1a, _ = VS.cost_delta(r1a, a1a, j1a_)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints | added parts |\n|---|"
          + "---|" * (len(Q) + 3))
    for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("rev 10b", db, nb, jb, pb), ("rev 11", d11, n11, j11, p11),
                           ("**rev 11a**", d1a, n1a, j1a, p1a)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
    print("\n| Rev 11a vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    for nm, d in (("rev 8", d8), ("rev 10b", db), ("rev 11", d11)):
        print(f"| {nm} | " + " | ".join(f"{d1a[q] - d[q]:+.2f}" for q in Q) + " |")
    print()
    K["R11A-COST-VS-R8"] = " / ".join(f"{d1a[q] - d8[q]:+.2f}" for q in Q)
    K["R11A-COST-VS-R11"] = " / ".join(f"{d1a[q] - d11[q]:+.2f}" for q in Q)
    K["R11A-PARTS"] = f"{p1a} (rev 11 {p11})"
    print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
    for r in r1a:
        if r[0].startswith("R11"):
            print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
    print(f"\nAdded to existing lines: {a1a}. Stock / price: LCSC public library, hardware/bom/evidence/jlc-r11a.json and "
          "jlc-r11a2.json (2026-12-14 PST; reference price, not a purchase path).\n")


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11a numbers (va_rev11a.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, RILIM {r_new} k. "
          f"Sections: {' '.join(sorted(SECT))}.\n")
    vt = 20.59
    if "S2" in SECT:
        vt = sec_S2()
    if "A" in SECT:
        sec_A()
    if "P" in SECT:
        sec_P(vt)
    if "R" in SECT:
        sec_R()
    if "F" in SECT:
        sec_F()
    if "D2" in SECT:
        sec_D2()
    if "G2" in SECT:
        sec_G2()
    if "Q" in SECT:
        sec_Q()
    if "C" in SECT:
        sec_C()
    if "BL" in SECT:
        rt, rb, vth, rth = R10.pick_divider()
        ith = R10.t2_window(vth, rth)[2] + R11.DI_T2X + 1.5e-3
        tau = R10.TAU10[2]
        print(f"## BL. DP sensitivity: 100 µs set-chain latency (15 A/s × 100 µs = 1.5 mA on I_th)\n\nI_th max "
              f"{ith * 1e3:.2f} mA, τ {tau * 1e3:.3f} ms.\n")
        R10.sec_B(ith, tau)
    print("## Keys\n")
    for k, v in K.items():
        if not k.startswith("_"):
            print(f"- {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
