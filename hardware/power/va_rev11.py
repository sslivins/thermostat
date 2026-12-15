#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11 models (docs/cr3-va-fault-plan.md rev 11). CALCULATIONS, NOT MEASUREMENTS.

Rev 11 buys margin by design (lead ruling after the rev 10b parts-review return #8 7721173224):
 - IR: precharge limiter. U150 TPS26600 eFuse (active current limiting, auto-retry, I_OL 0.36 A) between the bridge (+)
   and the bulk, bypassed by Q150 (P-FET) once U151 (TPS389001, AC crest detector, C_CT delay) has seen the AC crest for
   T_bp 0.19-0.36 s. While the bypass is open, BP_OK = 0 holds the LMR38020 EN low (D150) and presets SHED (U155), so
   the bulk only charges: the limiter-phase current is bounded by charge (I_OL max x C_max V_crest), and the
   post-closure phase starts from a full bulk (no inrush through R_S). The rev 10b RUN_Q block is removed.
 - Q152 turns U150 off ~10 ms after BP_OK rises, so no state can run the loads through the limiter after the closure
   (a failed-open bypass goes fail-dark instead of drawing I_OL continuously).
 - U152: guaranteed minimum branch off-time after any trip (TPS389001, MR = OC_OK AND TRIP_N, RESET pulls U90 EN low).
 - State D: WIN ceiling step 100 mW (was 40), P_CAP set point 1.28 W (was 1.30), ceiling onset delay 2 ms, Q98 -> DMG1012T.
 - Store items (#9): shed-vs-BT1 cycling at 17.5 VAC; E2 (BT1 charging at reset) against 3.25 VA, radar off at boot.
Sections (env R11, default "I U L S E G C"): I analytic first-second bounds; U timers (U151 bypass, U151 loss detect,
U152 min-off); L limiter sims (cold start, charge time, from-1 s with the limiter in, low-line bus); S shed vs BT1;
E boot-state sweep; G WIN step network at 100 mW; C cost. D (state D) and B (DP) run va_rev10's sections with the rev 11
environment (R11="D" / "B"; R10D, R10B, R10TAUIDX as in va_rev10). Run on Linux (fork pools; numba for B)."""
import os
os.environ.setdefault("PCAP", "1.28")          # rev 11 set point (U92 divider), -20 mW from 1.30 W
os.environ.setdefault("R10CEIL", "0.100")      # rev 11 WIN ceiling step
os.environ.setdefault("R10ONSET", "0.002")     # rev 11 ceiling onset after the enable (U92 settle + LVC1G17 buffer)
os.environ.setdefault("R10RDSQ98", "1.0")      # DMG1012T-7 R_DS(on) max 0.75 ohm at V_GS 1.8 V [verify DS31783] -> 1.0 bound
import math
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import va_rev10 as R10       # noqa: E402
VF, RW, VS, R9 = R10.VF, R10.RW, R10.VS, R10.R9
SECT = set(os.environ.get("R11", "I U L S E G C").split())
K = {}

# ================================================================ parts (primary datasheets; see plan section 5)
# U150 TPS26600PWPR, SLVSDG2G (Dec 2019) 7.5: I_OL = 12 / R_ILIM(kOhm); spec points R_ILIM 120 k: 0.085/0.1/0.115 A,
# 12 k: 0.95/1/1.05 A (V_IN - V_OUT = 1 V); I_SCL same at 5 V. Rev 11 uses the wider (+-15 %) point at every R_ILIM.
R_ILIM = 33.2e3
R_ILIM_TOL = 0.01 + 100e-6 * 65
I_OL_TOL = 0.15
I_OL_NOM = 12.0 / (R_ILIM / 1e3)
I_OL_MAX = I_OL_NOM * (1 + I_OL_TOL) / (1 - R_ILIM_TOL)
I_OL_MIN = I_OL_NOM * (1 - I_OL_TOL) / (1 + R_ILIM_TOL)
R_ON_MAX = 0.250                                   # U150 IN-OUT, -40..125 C
I_FT_MAX = 1.87 * I_OL_MAX + 0.015                 # fast-trip threshold (no tolerance given [verify]) ...
T_FT = 2.0e-6                                      # ... 250 ns delay + FET off; billed 2 us per event [E]
N_FT = 120                                         # fast-trip events per 200 ms window billed (one per half-cycle x 10) [E]
# Q150 SUD50P06-15-GE3 (Vishay, -60 V, R_DS(on) 15 mOhm max at V_GS -10 V [verify datasheet 68986]), hot x 1.6
R_Q150 = 0.015 * 1.6
# upstream of U150 (all at the terminals, billed at their peaks simultaneously)
C_IN = 1.0e-6                                      # every capacitance on the bridge (+) node ahead of U150 [verify at schematic]
VMAXL = 33.0                                       # V rms, contract maximum
DVDT = 2 * math.pi * 60 * math.sqrt(2) * VMAXL     # V/s, max slope of the rectified sine
I_CIN = C_IN * DVDT
I_PFB = (math.sqrt(2) * VMAXL - RW.V_PFB_D) / RW.R_PFB
# U151 crest detector: BAV70 diode-OR from both AC terminals -> C_PK 47 nF C0G 5 % -> divider R_T 261 k / R_B 38.3 k 0.1 %
C_PK, C_PK_TOL = 47e-9, 0.05 + 30e-6 * 65
R_PKT, R_PKB, R_PK_TOL = 261e3, 38.3e3, 0.001 + 25e-6 * 65
I_PK = (math.sqrt(2) * VMAXL) / (R_PKT + R_PKB) + C_PK * (1 + C_PK_TOL) * DVDT
I_UP = I_CIN + I_PFB + I_PK
# TPS389001 (SBVS339A 7.5): V_IT 1.15 V +-1 %, hysteresis 0.325-0.825 %, I_CT 0.90/1.15/1.35 uA, V_CT 1.17/1.23/1.29 V,
# I_SENSE <= 100 nA, t_PD(f) 18 us (typ only [verify]), t_MRW 1 us, V_OL 0.25 V at 2 mA (V_DD >= 2.7 V)
V_IT, V_IT_TOL, HYS = 1.15, 0.01, (0.00325, 0.00825)
I_CT, V_CT = (0.90e-6, 1.35e-6), (1.17, 1.29)
I_SENSE = 100e-9
VF_BAV70 = (0.3, 1.0)                              # V_F at 1 uA .. 50 mA [verify BAV70 datasheet fig.]
T_BP_OFF = 2.0e-3                                  # t_PD(f) + Q151 + Q150 gate discharge (100 k x C_iss 2.9 nF x 3) [E]
C_CT151 = 0.235e-6                                 # 2 x GRM31C5C1E474JE01L C0G 5 % in series (same line as C_CT152)
C_CT151_RANGE = (C_CT151 * (1 - 0.05 - 30e-6 * 65), C_CT151 * (1 + 0.05 + 30e-6 * 65))
# bulk-side draw while the bypass is open (buck EN held low by D150): U151 V_DD zener feed 47 k from the bulk, LMR38020
# shutdown I_Q + EN divider, U150 IMON / OVP / UVLO dividers [E, verify at schematic]; billed 1.5 mA continuous
I_LEAK = 1.5e-3
# T2 envelope widening (F3 / finding 4): INA190 V_OS billed at 60 uV RTI all-in (4 x the 15 uV row at V_S 1.8 V, covering
# V_S 3.20-3.45 V PSRR and drift [verify SBOS863D 6.5]) instead of rev 10's VOS10 37.2 uV, over R96 20 mOhm; set-chain delay
# (TLV1821 t_pd typical only) billed 20 us [E]: at the largest DP slope (I_OS max + rest - I_th) / tau min ~ 15 A/s the filter output moves
# <= 0.3 mA in 20 us, billed as +0.3 mA on I_th. Divider tracking: R97 / R98 0.1 % each with 25 ppm/K in opposite directions over 65 K gives
# a ratio error (1 - k)(2 x 0.1 % + 2 x 25 ppm/K x 65 K) = 0.465 x 0.525 % = 0.244 % vs the 0.2 % rev 10 billed: +0.044 % of
# the trip max. Applied to the DP I_th max (section B) and to the nuisance headroom (plan section 3.1).
DI_T2X = (60e-6 - R10.VOS10) / 0.020 + 0.00044 * 0.5968 + 0.3e-3
C_CT152 = 0.94e-6                                  # 2 x GRM31C5C1E474JE01L C0G 5 %
C_CT152_RANGE = (C_CT152 * (1 - 0.05 - 30e-6 * 65), C_CT152 * (1 + 0.05 + 30e-6 * 65))
# bulk and series path
C_BULK = (RW.C0 * 0.8, RW.C0 * 1.2)
R_MIN = 0.5 + RW.RS * 0.95                         # 33 VAC source 0.5 ohm, R_S -5 %, fuse 0
VD_MIN = 0.5                                       # bridge diode, conservative low drop (higher crest)
V_CREST = math.sqrt(2) * VMAXL - 2 * VD_MIN


def t_ct(c_range):
    return (c_range[0] * V_CT[0] / I_CT[1] + 25e-6, c_range[1] * V_CT[1] / I_CT[0] + 25e-6)


def pk_threshold():
    """Crest-detector threshold at the PK node (falling), min / max, incl. divider, V_IT, I_SENSE x R_th."""
    rth = R_PKT * R_PKB / (R_PKT + R_PKB)
    lo = (V_IT * (1 - V_IT_TOL) - I_SENSE * rth) * (R_PKT * (1 - R_PK_TOL) + R_PKB * (1 + R_PK_TOL)) / (R_PKB * (1 + R_PK_TOL))
    hi = (V_IT * (1 + V_IT_TOL) + I_SENSE * rth) * (R_PKT * (1 + R_PK_TOL) + R_PKB * (1 - R_PK_TOL)) / (R_PKB * (1 - R_PK_TOL))
    return lo, hi, hi * (1 + HYS[1])


def tau_pk():
    r = R_PKT + R_PKB
    return r * (1 - R_PK_TOL) * C_PK * (1 - C_PK_TOL), r * (1 + R_PK_TOL) * C_PK * (1 + C_PK_TOL)


def p_bulk_max():
    """Largest bulk-side power any scenario bills (rail W / eta): G (single fault) burst."""
    base, peak, *_ = RW.scen("G", VF.P_CAP)
    return max(base, peak) / RW.ETA


# ================================================================ I. analytic first-second bounds
def sec_I():
    print("## I. First second: analytic bound under the limiter (U150)\n")
    print(f"I_OL = 12 / R_ILIM(kΩ), R_ILIM {R_ILIM / 1e3:.1f} k 1 %: nominal {I_OL_NOM * 1e3:.1f} mA; datasheet ±15 % "
          f"(the 120 k spec point; 12 k is ±5 %) and R_ILIM {R_ILIM_TOL * 100:.2f} % → **I_OL {I_OL_MIN * 1e3:.1f} / "
          f"{I_OL_MAX * 1e3:.1f} mA** (min / max).\n")
    print("| Term at the terminals (all at their peaks at once) | Bound |\n|---|---|")
    print(f"| U150 output (active current limit) | {I_OL_MAX * 1e3:.1f} mA |")
    print(f"| C_IN ≤ {C_IN * 1e6:.1f} µF on the bridge (+) node × max dv/dt {DVDT / 1e3:.2f} kV/s | {I_CIN * 1e3:.2f} mA |")
    print(f"| PFB divider (32 k per arm) at the 33 VAC crest | {I_PFB * 1e3:.2f} mA |")
    print(f"| U151 crest detector (divider + C_PK charge at max dv/dt) | {I_PK * 1e3:.2f} mA |")
    ib = I_OL_MAX + I_UP
    ft = N_FT * (I_FT_MAX ** 2) * T_FT / 0.2
    irms = math.sqrt(ib ** 2 + ft)
    print(f"| **Peak line current bound** | **{ib * 1e3:.1f} mA** |")
    print(f"| Fast-trip excursions: {N_FT} × ({I_FT_MAX:.3f} A)² × {T_FT * 1e6:.0f} µs per 200 ms (added in quadrature) | "
          f"{ft * 1e6:.1f} mA² |\n")
    va_cur = VMAXL * irms
    print(f"Current-limit bound (any load, any logic state, every window that ends before the bypass closes): "
          f"33 × {irms:.4f} = **{va_cur:.2f} VA**. This is the fallback if the D150 EN hold fails (single fault).\n")
    # charge bound: while the bypass is open the buck is held off, so U150 only charges the bulk (+ I_LEAK)
    tlo, thi = t_ct(C_CT151_RANGE)
    q = C_BULK[1] * V_CREST + I_LEAK * 0.2
    i2a = I_OL_MAX * q / 0.2                            # int i^2 <= i_max x int i, per 200 ms
    ia = math.sqrt(i2a + ft) + I_UP
    ib = 5.1 / VMAXL
    iab = math.sqrt(ia ** 2 + ib ** 2)
    va = VMAXL * iab
    print("**Charge bound (rev 11 design: BP_OK = 0 holds the buck EN low, D150).** Before the bypass closes U150 only "
          f"charges the bulk: over any 200 ms window ∫i ≤ C_max V′ + I_LEAK × 0.2 s = {C_BULK[1] * 1e6:.0f} µF × "
          f"{V_CREST:.2f} V + {I_LEAK * 1e3:.1f} mA × 0.2 s = {q * 1e3:.2f} mC, and i ≤ I_OL max, so ∫i² ≤ I_OL max × ∫i → "
          f"I_rms,a ≤ √({i2a * 1e3:.2f} + {ft * 1e3:.2f}) mA·A + I_UP {I_UP * 1e3:.2f} mA = **{ia * 1e3:.1f} mA**.\n")
    print(f"- After the bypass closes (T_bp ≥ {tlo:.3f} s) the bulk is full (section L: precharge ≤ the limiter-phase time) "
          f"and the loads start from it. Comparison (as I2): that trajectory's current is ≤ the same-load steady one, "
          f"≤ 5.1 VA (single fault, worst) → I_rms,b ≤ {ib * 1e3:.1f} mA at 33 VAC.")
    print("- A window that straddles the closure splits into two disjoint intervals, so ∫i² adds: "
          f"I_rms ≤ √(I_a² + I_b²) = {iab * 1e3:.1f} mA.\n")
    for v in (17.5, 24.0, 33.0):
        print(f"- {v} VAC: VA ≤ {v} × {iab:.4f} = **{v * iab:.2f} VA**")
    K["R11-IR-BOUND"] = f"{va:.2f}"
    K["R11-IR-CURBOUND"] = f"{va_cur:.2f}"
    ib2 = math.sqrt(ia ** 2 + (2 * ib) ** 2) * VMAXL
    print(f"\n**First-second bound {va:.2f} VA ≤ 16.5 (margin {16.5 - va:+.2f} VA; to 17: {17 - va:+.2f}; to the normal 16: "
          f"{16 - va:+.2f}).** Holds for every window starting in the first second, whatever the load, enable timing or logic "
          f"state after the closure. A 2× error in the post-closure term gives {ib2:.2f} VA; the current-limit bound alone "
          f"(EN hold failed) gives {va_cur:.2f} VA for windows that end before the closure.\n")
    K["R11-IR-IOLMAX"] = f"{I_OL_MAX * 1e3:.1f}"
    # short dropout (bypass held)
    tdec = t_loss()
    trst = tdec + T_BP_OFF
    P = p_bulk_max()
    v0 = V_CREST
    vlo2 = v0 ** 2 - 2 * P * trst / C_BULK[0]
    vlo = math.sqrt(max(vlo2, 0.0))
    e_rec = 0.5 * C_BULK[1] * (v0 - vlo) ** 2           # J: upper bound of the recharge i^2 R integral (both conducting)
    i2_rec = e_rec / R_MIN / 0.2
    i_ss = 5.1 / VMAXL
    i_sd = math.sqrt(i2_rec) + i_ss
    print("### I2. Dropouts shorter than the bypass release (U151 holds Q150 on)\n")
    print(f"Release time after the last crest: decay {tdec * 1e3:.1f} ms (section U) + gate turn-off {T_BP_OFF * 1e3:.1f} ms = "
          f"**t_rst ≤ {trst * 1e3:.1f} ms**. Bulk sag at the largest billed bulk load {P:.2f} W (G burst / η), C min "
          f"{C_BULK[0] * 1e6:.0f} µF, from V′ = {v0:.2f} V: v_lo ≥ {vlo:.2f} V.\n")
    print(f"- Recharge term (comparison: the dropout trajectory stays below the no-dropout one; the excess current is ≤ e/R and "
          f"its i²R integral ≤ ½ C_max e₀²): ½ × {C_BULK[1] * 1e6:.0f} µF × ({v0 - vlo:.2f} V)² / R_min {R_MIN:.2f} Ω → "
          f"I_rms,rec ≤ {math.sqrt(i2_rec):.4f} A over 200 ms.")
    print(f"- Same-load no-dropout trajectory (≥ 1.2 s after power-up, so from-1 s territory): ≤ 5.1 VA → {i_ss:.4f} A.")
    print(f"- Minkowski: I_rms ≤ {i_sd:.4f} A → **≤ {VMAXL * i_sd:.2f} VA** at 33 VAC (limit 17; margin "
          f"{17 - VMAXL * i_sd:+.2f} VA). Assumption stated in the plan: the excess-current term is bounded with the "
          "load-feedback term dropped (constant-power load draws more at the lower bulk); the margin to 16.5 is "
          f"{16.5 - VMAXL * i_sd:+.2f} VA, so a 2x error in the recharge term still passes "
          f"({VMAXL * (2 * math.sqrt(i2_rec) + i_ss):.2f} VA).\n")
    K["R11-SD-BOUND"] = f"{VMAXL * i_sd:.2f}"
    K["R11-TRST"] = f"{trst * 1e3:.1f}"


def t_loss():
    lo, hi, _ = pk_threshold()
    return tau_pk()[1] * math.log((math.sqrt(2) * VMAXL - VF_BAV70[0]) / lo)


# ================================================================ U. timers
def sec_U(vtpk175=None):
    print("## U. Timers: U151 bypass delay and loss detect, U152 minimum off-time\n")
    tb = t_ct(C_CT151_RANGE)
    tm = t_ct(C_CT152_RANGE)
    print(f"t_D = C_CT × V_CT / I_CT + 25 µs, V_CT {V_CT[0]}–{V_CT[1]} V, I_CT {I_CT[0] * 1e6:.2f}–{I_CT[1] * 1e6:.2f} µA "
          "(TPS3890 SBVS339A 7.5).\n")
    print("| Timer | C_CT | C range used | t_D min | t_D max | Requirement |\n|---|---|---|---|---|---|")
    print(f"| U151 bypass close (T_bp) | 2 × 470 nF C0G 5 % in series | {C_CT151_RANGE[0] * 1e6:.4f}–{C_CT151_RANGE[1] * 1e6:.4f} µF | "
          f"**{tb[0]:.3f} s** | {tb[1]:.3f} s | min > bulk precharge (section L); max ≤ 0.6 s (first light ≤ 2.0 s) |")
    print(f"| U152 min off after a trip | 2 × 470 nF C0G 5 % | {C_CT152_RANGE[0] * 1e6:.3f}–{C_CT152_RANGE[1] * 1e6:.3f} µF | "
          f"**{tm[0]:.3f} s** | {tm[1]:.3f} s | ≥ 0.3 s (DP OFF horizon) |\n")
    K["R11-TBP"] = f"{tb[0]:.3f}–{tb[1]:.3f}"
    K["R11-TOFF"] = f"{tm[0]:.3f}–{tm[1]:.3f}"
    lo, hi, hirise = pk_threshold()
    tp = tau_pk()
    print(f"Crest detector: τ {tp[0] * 1e3:.2f}–{tp[1] * 1e3:.2f} ms; threshold at the PK node falling {lo:.2f}–{hi:.2f} V, "
          f"rising ≤ {hirise:.2f} V (hysteresis 0.825 % max).\n")
    vt = vtpk175 if vtpk175 is not None else K.get("_vtpk175")
    if vt is not None:
        pk_min = (vt - VF_BAV70[1]) * math.exp(-(1 / 120) / tp[0])
        print(f"- Hold at 17.5 VAC: lowest terminal crest {vt:.2f} V (section L) − BAV70 {VF_BAV70[1]} V, decay 8.33 ms at τ min → "
              f"PK ≥ {pk_min:.2f} V vs threshold max {hi:.2f} V: **margin {pk_min - hi:+.2f} V** (no release between crests).")
        K["R11-PK-HOLD"] = f"{pk_min - hi:+.2f}"
    print(f"- Loss at 33 VAC: decay from {math.sqrt(2) * VMAXL - VF_BAV70[0]:.2f} V to {lo:.2f} V at τ max = "
          f"**{t_loss() * 1e3:.1f} ms**, + {T_BP_OFF * 1e3:.1f} ms turn-off.")
    print(f"- Terminal crest equivalent of the threshold: ≤ {hirise + VF_BAV70[1]:.2f} V (≈ {(hirise + VF_BAV70[1]) / math.sqrt(2):.1f} "
          "VAC). Any sag below it for longer than t_rst re-inserts the limiter; PFB declares AC loss only below 8.37 V, so every "
          "contract return event re-inserts it.\n")


# ================================================================ L. limiter sims
def sim_il(vrms, rext, rb, C, load, T, ilim, t_bp, n=RW.N, vc0=0.0, t_meas=1.0, win=0.2, rbp=R_Q150, t_end_meas=None):
    """rework.sim with U150: until t_bp the bridge current is min((|vs| - 2 VD - vc) / (R + R_ON), ilim); after t_bp
    Q150 bypasses (R + R_Q150). Cold start at vc0. Returns max window VA (terminal) for windows starting in
    [t_meas, t_end_meas], first-second max (windows starting at 0..1 s), min bus after t_meas, the time the bulk first
    reaches 98 % of its t_bp value, and the lowest terminal half-cycle crest after t_meas."""
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * n)
    R = rext + rb
    vc = vc0
    Kn = int(T * RW.F * n)
    W = int(round(win * RW.F * n))
    k0 = int(t_meas * RW.F * n)
    kb = int(t_bp * RW.F * n)
    ci = [0.0] * (Kn + 1)
    cv = [0.0] * (Kn + 1)
    vmin, hp, hpmin, last, trace = 1e9, 0.0, 1e9, 1, []
    for k in range(Kn):
        t = k * dt
        vs = math.sqrt(2) * vrms * math.sin(w * t)
        if k < kb:
            i = (abs(vs) - 2 * RW.VD - vc) / (R + R_ON_MAX)
            i = min(max(i, 0.0), ilim)
        else:
            i = max((abs(vs) - 2 * RW.VD - vc) / (R + rbp), 0.0)
        vt = abs(vs) - i * rext
        ip = (vt - RW.V_PFB_D) / RW.R_PFB if vt > RW.V_PFB_D else 0.0
        it = i + ip
        pw = load(t, vc)
        il = (pw / RW.ETA) / vc if vc > 5.0 else 0.0
        vc += (i - il) * dt / C
        ci[k + 1] = ci[k] + it * it
        cv[k + 1] = cv[k] + vt * vt
        if k % (n // 4) == 0:
            trace.append((t, vc))
        if k >= k0:
            vmin = min(vmin, vc)
        sg = 1 if vs >= 0 else -1
        if sg != last:
            if k >= k0 and hp > 0:
                hpmin = min(hpmin, hp)
            hp, last = 0.0, sg
        hp = max(hp, vt)
    ke = Kn - W if t_end_meas is None else min(Kn - W, int(t_end_meas * RW.F * n))
    va = va1 = 0.0
    for k in range(0, ke + 1):
        x = math.sqrt((ci[k + W] - ci[k]) / W) * math.sqrt((cv[k + W] - cv[k]) / W)
        if k < k0:
            va1 = max(va1, x)
        else:
            va = max(va, x)
    vref = [v for (t, v) in trace if t <= t_bp][-1]
    tch = next(t for (t, v) in trace if v >= 0.98 * vref)
    return dict(va=va, va1=va1, vmin=vmin, tch=tch, vtpk=hpmin)


def _l_job(a):
    nm, v, s, cm, rm, ilim, t_bp, mode = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld0 = RW.bursts(base, peak, per, blen, 1.0, extra)
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0)
    if mode == "lim":     # rev 11: buck EN held low (D150) until the bypass closes; loads start from the precharged bulk
        ld = lambda t, vc: 0.0 if t < t_bp else ld0(t, vc)
        r = sim_il(v, s, rb, RW.C0 * cm, ld, T=2.6, ilim=ilim, t_bp=t_bp)
    else:   # no limiter: bypass from t = 0, loads from t = 0 (rev 10b topology), same cold start
        r = sim_il(v, s, rb, RW.C0 * cm, ld0, T=2.6, ilim=ilim, t_bp=0.0)
    return a + (r,)


def sec_L():
    tb = t_ct(C_CT151_RANGE)
    print("## L. Limiter simulations (sampled; cross-checks, the first-second claim is the section I bound)\n")
    print(f"Cold start (bulk 0 V) at every supply and the 4 C / R_S corners; U150 at I_OL min {I_OL_MIN * 1e3:.0f} mA and max "
          f"{I_OL_MAX * 1e3:.0f} mA (R_ON 0.25 Ω), bypass closing at T_bp min {tb[0]:.3f} s and max {tb[1]:.3f} s; buck held off "
          "until the closure, then the state's loads. At 17.5 VAC the fuse is at its bound. \"No lim\" is the rev 10b topology "
          "(no limiter, loads from t = 0). Windows to 2.6 s.\n")
    jobs = []
    for nm in ("E2", "B10", "D", "G"):
        for v, s in RW.SUP:
            for cm, rm in RW.CORN:
                for il in (I_OL_MIN, I_OL_MAX):
                    for tbp in tb:
                        jobs.append((nm, v, s, cm, rm, il, tbp, "lim"))
                jobs.append((nm, v, s, cm, rm, I_OL_MAX, 0.0, "nolim"))
    with Pool() as pool:
        rr = pool.map(_l_job, jobs, chunksize=2)
    print("| Scenario | Limit | VA from 1 s, rev 11 (worst) | same, no limiter | Δ | Margin (rev 11) | "
          "First-second sampled max: rev 11 / no limiter | Precharge to 98 % (max) | Bus min from 1 s at 17.5 VAC (rev 11 / no lim) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for nm in ("E2", "B10", "D", "G"):
        lim = 5.1 if nm == "G" else 3.25
        rl = [r for r in rr if r[0] == nm and r[7] == "lim"]
        rn = [r for r in rr if r[0] == nm and r[7] == "nolim"]
        wl = max(r[-1]["va"] for r in rl)
        wn = max(r[-1]["va"] for r in rn)
        f1 = max(r[-1]["va1"] for r in rl)
        f1n = max(r[-1]["va1"] for r in rn)
        tch = max(r[-1]["tch"] for r in rl)
        b1 = min(r[-1]["vmin"] for r in rl if r[1] == 17.5)
        b2 = min(r[-1]["vmin"] for r in rn if r[1] == 17.5)
        print(f"| {nm} | {lim} | {wl:.4f} | {wn:.4f} | {(wl - wn) * 1e3:+.1f} mVA | {(lim - wl) * 1e3:+.1f} mVA | "
              f"{f1:.2f} / {f1n:.2f} | {tch * 1e3:.0f} ms | {b1:.2f} / {b2:.2f} V |")
        K[f"R11-L-{nm}"] = f"{wl:.4f}"
        K[f"R11-L-{nm}-F1"] = f"{f1:.2f}"
        K[f"R11-L-{nm}-tch"] = f"{tch * 1e3:.0f}"
    K["_vtpk175"] = min(r[-1]["vtpk"] for r in rr if r[1] == 17.5)
    tmax = max(r[-1]["tch"] for r in rr if r[7] == "lim")
    print(f"\nPrecharge (no load) reaches 98 % by {tmax * 1e3:.0f} ms worst case vs T_bp min {tb[0] * 1e3:.0f} ms: "
          f"**margin {(tb[0] - tmax) * 1e3:+.0f} ms**.")
    K["R11-PRECH"] = f"{tmax * 1e3:.0f}"
    print(f"Lowest terminal crest at 17.5 VAC (any scenario): {K['_vtpk175']:.2f} V.\n")
    # Q150 on-resistance at low line
    print(f"Q150 R_DS(on) bound {R_Q150 * 1e3:.0f} mΩ (15 mΩ × 1.6 hot) is in the bypass path for every run after T_bp; "
          "section S reports the 17.5 VAC bus with and without it.\n")


# ================================================================ S. shed vs BT1 (store owner item 1), E. boot sweep
V_LL = (16.33, 16.62)
V_REARM = 16.90


def _s_job(a):
    nm, holdchg, rbp, ph = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    if not holdchg:
        base, peak = base - RW.HOLDCHG, peak - RW.HOLDCHG
    ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
    out = []
    for cm, rm in RW.CORN:
        r = sim_il(17.5, RW.R_EXT_LOW, RW.RS * rm + RW.RF_MAX, RW.C0 * cm, ld, T=2.6, ilim=9.9, t_bp=0.0, rbp=rbp,
                   vc0=math.sqrt(2) * 17.5 - 2 * RW.VD - 1.0)
        out.append(r["vmin"])
    return a + (min(out),)


def _s2_job(a):
    """One unit (C / R_S corner, burst phase) at line v: bus valley with BT1 charging and paused (Q150 in path)."""
    nm, v, cm, rm, ph = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    res = []
    for hc in (True, False):
        b, p = (base, peak) if hc else (base - RW.HOLDCHG, peak - RW.HOLDCHG)
        ld = RW.bursts(b, p, per, blen, 1.0 + ph / (4 * RW.F), extra)
        r = sim_il(v, RW.R_EXT_LOW, RW.RS * rm + RW.RF_MAX, RW.C0 * cm, ld, T=2.6, ilim=9.9, t_bp=0.0, rbp=R_Q150,
                   vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0)
        res.append(r["vmin"])
    return a + tuple(res)


def sec_S():
    print("## S. Low-line shed vs BT1 charging at 17.5 VAC (#9 store owner item 1)\n")
    vs = [17.5 + 0.25 * k for k in range(15)]
    jobs2 = [(nm, v, cm, rm, ph) for nm in ("E2", "B10") for v in vs for cm, rm in RW.CORN for ph in (0, 2)]
    with Pool() as pool:
        r2 = pool.map(_s2_job, jobs2)
    cyc = [r for r in r2 if r[5] < V_LL[1] and r[6] > V_REARM]
    dmax = max(r[6] - r[5] for r in r2)
    print("Per unit (each C / R_S corner and burst phase at each line voltage, 17.5–21.0 VAC in 0.25 V steps, 4.0 Ω source, "
          "fuse at its bound, Q150 in path): cycling needs the charging valley < V_LL top and the paused valley > the re-arm.\n")
    print("| Line VAC | E2 valley charging (min) | E2 paused (max) | B10 charging (min) | B10 paused (max) | units that can cycle |\n"
          "|---|---|---|---|---|---|")
    for v in vs:
        g = [r for r in r2 if r[1] == v]
        e = [r for r in g if r[0] == "E2"]
        b = [r for r in g if r[0] == "B10"]
        nc = sum(1 for r in g if r in cyc)
        print(f"| {v:.2f} | {min(r[5] for r in e):.2f} | {max(r[6] for r in e):.2f} | {min(r[5] for r in b):.2f} | "
              f"{max(r[6] for r in b):.2f} | {nc} / {len(g)} |")
    vc = sorted({r[1] for r in cyc})
    K["R11-S-DMAX"] = f"{dmax:.2f}"
    K["R11-S-CYC"] = f"{vc[0]:.2f}–{vc[-1]:.2f}" if vc else "none"
    print(f"\nLargest charging-induced valley drop ΔV_chg = {dmax:.2f} V vs the band hysteresis "
          f"{V_REARM - V_LL[1]:.2f} V (re-arm − band top). **Cycling possible: {'yes, ' + K['R11-S-CYC'] + ' VAC' if vc else 'no'}** "
          f"without a rule. FW-LL-CHG (plan §2.10) holds CHG_INH after a low-line SHED until the bus valley has been "
          f"> V_REARM + ΔV_chg + 0.25 V = {V_REARM + dmax + 0.25:.2f} V for 10 s, with a 60 s minimum dwell.\n")
    K["R11-S-EXIT"] = f"{V_REARM + dmax + 0.25:.2f}"
    print("At exactly 17.5 VAC:\n")
    jobs = [(nm, hc, rbp, ph) for nm in ("E2", "B10") for hc in (True, False) for rbp in (0.0, R_Q150) for ph in (0, 1, 2, 3)]
    with Pool() as pool:
        rr = pool.map(_s_job, jobs)
    print("Bus valley minimum (17.5 VAC, 4.0 Ω, fuse at its bound, 4 C / R_S corners, 4 burst phases). V_LL band "
          f"{V_LL[0]}–{V_LL[1]} V (contract), DU8 re-arm > {V_REARM} V for 100 ms.\n")
    print("| State | BT1 charging (0.176 W) | BT1 paused | Q150 in path (charging / paused) |\n|---|---|---|---|")
    for nm in ("E2", "B10"):
        g = lambda hc, rbp: min(r[-1] for r in rr if r[0] == nm and r[1] == hc and r[2] == rbp)
        print(f"| {nm} | {g(True, 0.0):.2f} V | {g(False, 0.0):.2f} V | {g(True, R_Q150):.2f} / {g(False, R_Q150):.2f} V |")
        K[f"R11-S-{nm}"] = f"{g(True, R_Q150):.2f}/{g(False, R_Q150):.2f}"
    ec, ep = (min(r[-1] for r in rr if r[0] == "E2" and r[1] == hc and r[2] == R_Q150) for hc in (True, False))
    cyc = ec < V_LL[1] and ep > V_REARM
    print(f"\nE2 charging valley {ec:.2f} V vs band top {V_LL[1]} V; paused {ep:.2f} V vs re-arm {V_REARM} V: "
          f"**{'cycles' if cyc else 'no cycling at 17.5 VAC'}** (the SHED persists with BT1 paused). The cycling window, "
          "if any, is higher in the band (table above).\n")


def _e_job(a):
    return RW.job(a)


def sec_E():
    print("## E. Boot state E2 (BT1 charging at reset, radar off) and the ≥ 50 mVA sweep\n")
    jobs = [(nm, VF.P_CAP, v, s, cm, rm, ph, None) for nm in ("E", "E2") for (v, s) in RW.SUP for cm, rm in RW.CORN
            for ph in (0, 1, 2, 3)]
    with Pool() as pool:
        rr = pool.map(_e_job, jobs, chunksize=4)
    print("| State | Worst terminal VA from 1 s | Limit | Margin |\n|---|---|---|---|")
    for nm in ("E", "E2"):
        w = max(r[8] for r in rr if r[0] == nm)
        print(f"| {nm}{' (BT1 charging, radar off: RADAR_ARM held by U115 at boot)' if nm == 'E2' else ''} | {w:.4f} | 3.25 | "
              f"{(3.25 - w) * 1e3:+.1f} mVA |")
        K[f"R11-E-{nm}"] = f"{w:.4f}"
    print()


# ================================================================ G. WIN step at 100 mW; C. cost
def sec_G():
    rc = R10.pick_rc()
    fmin, fnom, fmax, rth = R10.step_frac(rc)
    print("## G. WIN ceiling step network at the rev 11 ceiling\n")
    print(f"R_C {rc / 1e3:.2f} k (E96, 1 %, 100 ppm/K), Q98 bound {R10.RDS_Q98:.1f} Ω (DMG1012T-7 at V_GS 1.8 V [verify]), U92 "
          f"divider Thevenin {rth:.0f} Ω: step {fmin * VF.P_CAP * 1e3:.1f} / {fnom * VF.P_CAP * 1e3:.1f} / {fmax * VF.P_CAP * 1e3:.1f} "
          f"mW (min / nom / max) from P_CAP {VF.P_CAP:.2f} W; required ≥ {R10.CEIL * 1e3:.0f} mW. Ceiling onset billed "
          f"{R10.ONSET * 1e3:.1f} ms after the enable (U92 settle; WIN through LVC1G17).\n")
    K["R11-RC"] = f"{rc / 1e3:.2f}"
    K["R11-STEP"] = f"{fmin * VF.P_CAP * 1e3:.1f}/{fmax * VF.P_CAP * 1e3:.1f}"


_r = R9._r


def rev11_bom():
    rows, add, _ = R10.rev10_bom(False)             # rev 10 without the 10b RUN_Q block
    out = []
    for r in rows:
        if r[0] == "R9-3":
            r = _r("R9-3", "C99,C102,C103,C104,C105", "GRM31C5C1E474JE01L", "Murata", "WIN timing C; U152 C_CT 2 x 470 nF; "
                   "U151 C_CT 2 x 470 nF in series (C0G 5 %)", "1206", 0.925, 0.430, "newark", 10)
        elif r[0] == "R9-5":
            r = _r("R9-5", "D22,D150", "BAT54,215", "Nexperia", "WIN timing C discharge; D150 BP_OK holds LMR38020 EN low",
                   "SOT-23", 0.060, 0.059, "arrow", 4)
        out.append(r)
    out += [
        _r("R11-1", "U150", "TPS26600PWPR", "TI", "IR inrush limiter eFuse, active current limit 0.36 A, auto-retry (LCSC C544399 "
           "8,161)", "HTSSOP-16", 1.2636, 0.9539, "jlc", 17),
        _r("R11-2", "Q150", "SUD50P06-15-GE3", "Vishay", "IR bypass P-FET -60 V 15 mOhm (LCSC C141584 3,159)", "DPAK", 2.943,
           2.3593, "jlc", 3),
        _r("R11-3", "Q151,Q152", "BSS123-7-F", "Diodes", "Q151 IR bypass gate driver 100 V; Q152 turns U150 off once BP_OK = 1 "
           "(LCSC Diodes stock 0: thin [verify]; alt 2N7002)", "SOT-23", 0.0697, 0.0684, "jlc", 6),
        _r("R11-4", "Z150", "BZX84C12-7-F", "Diodes", "Q150 V_GS clamp 12 V (LCSC 233)", "SOT-23", 0.2803, 0.2221, "jlc", 2),
        _r("R11-5", "Z151", "BZX84C5V1-7-F", "Diodes", "U151 V_DD rail 5.1 V from the bulk (LCSC 5,366)", "SOT-23", 0.1476, 0.1179,
           "jlc", 2),
        _r("R11-6", "D25", "BAV70,215", "Nexperia", "U151 crest detector diode-OR (100 V; LCSC 645,497)", "SOT-23", 0.0105,
           0.0105, "jlc", 3),
        _r("R11-7", "U151,U152", "TPS389001DSER", "TI", "U151 bypass delay / AC crest supervisor; U152 min-off one-shot "
           "(LCSC 115 thin [verify])", "WSON-6", 2.6512, 2.2175, "jlc", 12),
        _r("R11-9", "Q98", "DMG1012T-7", "Diodes", "WIN ceiling switch (R_DS at V_GS 1.8 V; replaces BSS138; LCSC 41,501)",
           "SOT-523", 0.0731, 0.0586, "jlc", 3),
        _r("R11-10", "MISC37", "C_PK 47 nF C0G 100 V 1206 [est], R_PK 261 k / 38.3 k 0.1 %, R_ILIM 33.2 k 1 %, UVLO/OVP "
           "dividers (4 x 1 %), C_IN 0.1 uF 100 V, dVdT open, Q150 G-S 100 k, Q151 47 k drain, 47 k + 1 uF V_DD rail, 2 x 100 k "
           "RESET pull-ups, 10 k U90 EN series, 2 x 100 nF decap, Q152 gate 100 k + 100 nF (U150 off ~10 ms after BP_OK)", "various", "rev 11 passives", "0402/0603/1206", 0.21, 0.13,
           "est", 40)]
    add = dict(add)
    add["SN74LVC1G08DBVR"] = add.get("SN74LVC1G08DBVR", 0) + 2     # U153 MR = OC_OK AND TRIP_N; U155 PRE_SHED = SUP_OK AND BP_OK
    add["SN74LVC1G17DBVR"] = add.get("SN74LVC1G17DBVR", 0) + 1     # U154 WIN buffer
    j = sum(dict(VS.J, SN74LVC1G17DBVR=5, REF3125AIDBZR=3)[k] * v for k, v in add.items())
    return out, add, j


def sec_C():
    print("## C. Cost and parts delta (frozen estimator, live bom-v0.csv)\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, p8, Q = VS.cost_delta(nr, aq, aj)
    rb_, ab_, jb_ = R10.rev10_bom(True)
    db, _, nb, jb, pb, _ = VS.cost_delta(rb_, ab_, jb_)
    r11, a11, j11_ = rev11_bom()
    d11, _, n11, j11, p11, _ = VS.cost_delta(r11, a11, j11_)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints | added parts |\n|---|"
          + "---|" * (len(Q) + 3))
    for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("rev 10b", db, nb, jb, pb), ("**rev 11**", d11, n11, j11, p11)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
    print("\n| Rev 11 vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    print("| rev 8 | " + " | ".join(f"{d11[q] - d8[q]:+.2f}" for q in Q) + " |")
    print("| rev 10b | " + " | ".join(f"{d11[q] - db[q]:+.2f}" for q in Q) + " |\n")
    K["R11-COST-VS-R8"] = " / ".join(f"{d11[q] - d8[q]:+.2f}" for q in Q)
    K["R11-COST-VS-R10B"] = " / ".join(f"{d11[q] - db[q]:+.2f}" for q in Q)
    print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
    for r in r11:
        if r[0].startswith("R11") or r[0] == "R9-3":
            print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
    print(f"\nRemoved vs rev 10b: U143 (TLV1821), U144 + U146 (2 × LVC1G08), C101, R103/R104, D24, MISC36. Logic added to existing "
          f"lines: {a11}. Stock/price: JLC/LCSC public library, hardware/bom/evidence/jlc-r11b.json (reference price, not a "
          "purchase path; franchised stock not verified this round).\n")


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11 numbers (va_rev11.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, ceiling step "
          f"{R10.CEIL * 1e3:.0f} mW, onset {R10.ONSET * 1e3:.1f} ms, RILIM {r_new} k, I_OS max {VF.I_OS_MAX * 1e3:.1f} mA. "
          f"Sections: {' '.join(sorted(SECT))}.\n")
    if "I" in SECT:
        sec_I()
    if "L" in SECT:
        sec_L()
    if "U" in SECT:
        sec_U()
    if "S" in SECT:
        sec_S()
    if "E" in SECT:
        sec_E()
    if "G" in SECT:
        sec_G()
    if "D" in SECT:
        R10.sec_D()
    if "B" in SECT:
        rt, rb, vth, rth = R10.pick_divider()
        ith = R10.t2_window(vth, rth)[2] + DI_T2X
        tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
        print(f"DP at τ = {tau * 1e3:.3f} ms (R10TAUIDX {os.environ.get('R10TAUIDX', '2')}), I_th max {ith * 1e3:.2f} mA "
              f"(rev 10 T2 max + {DI_T2X * 1e3:.2f} mA rev 11 envelope widening, plan §2.1), grazing action included.\n")
        R10.sec_B(ith, tau)
    if "C" in SECT:
        sec_C()
    print("## Keys\n")
    for k, v in K.items():
        if not k.startswith("_"):
            print(f"- {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
