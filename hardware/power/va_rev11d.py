#!/usr/bin/env python3
"""H-VA-FAULT plan rev 11d models (docs/cr3-va-fault-plan.md rev 11d). CALCULATIONS, NOT MEASUREMENTS.

Rev 11d answers the reviewer RETURN on rev 11c (#8 7734299796) as disposed by the lead (#8 7734374511):
 1. Transient envelope: every part exposed in any switching state has >= 20 V over the worst residual of the selected
    terminal TVS (D5 -> SMBJ48CA; SMBJ45CA rejected). C_BULK -> 100 V (Panasonic EEVFK2A331M); the 80 V buck input is
    held <= 56 V by a linear OV clamp on Q162 (Z160 BZX84-B51 senses VIN, Q165 / Q164 pull the Q162 gate to its
    source); 0603 resistors that see the bulk -> 0805 150 V. Section V2 / OV.
 2. Fail-dark one-attempt invariant made structural: Q160 gate = PERM_N AND BPF_N (U169), so a latched BPF holds the only
    bulk feed (Q158 / R_PC) off whatever PERM, VRA or BP_DLYs do, until Z152 POR (AC removed). U170 (abort latch) sets
    BPF when a closure is aborted within T_ok of BP_DLYs rising. Section AT (incl. the trough-onset race and the
    BP_DLYs-stuck-high row).
 3. Rev 11c losses carried into BL (DP) and State D: Q162 -> Vishay SQD40P10-40L_GE3 billed 0.08 ohm hot in the DP
    kernel (vadp_rs.RS_SER) and in rework.sim (patched here, quadratic series-R load current); R_BP left out of the
    State D / DP series path (adding it lowers VA: conservative corner, shown in the rev 11d evidence).
Sections (env R11D, default "S3 SD R F RA W V2 OV AT C"); "BL" runs the DP (rev 10 section B) with the rev 11c trip,
"D" runs rev 10 section D. Run on Linux (fork pools)."""
import os
import math
import sys

os.environ.setdefault("R11C", "-")              # rev 11c module: no section selection at import
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = sys.argv[:1]
import vadp_rs                # noqa: E402
sys.modules["vadp"] = vadp_rs                   # va_rev10 dp_prob imports vadp lazily: route it to the series-R kernel
import va_rev11c as Cc        # noqa: E402
B, A, R11, R10, VF, RW, VS, R9 = Cc.B, Cc.A, Cc.R11, Cc.R10, Cc.VF, Cc.RW, Cc.VS, Cc.R9
SECT = set(os.environ.get("R11D", "S3 SD R F RA W V2 OV AT C").split())
K = {}
VMAXL = B.VMAXL

# ================================================================ rev 11d constants ([verify] = pre-freeze hold)
# Q162 Vishay SQD40P10-40L_GE3 (TO-252, AEC-Q101; LCSC C141570 listing 2026-12-15): -100 V, 38 A, R_DS(on) 48 mOhm at
# -4.5 V [verify max in the Vishay sheet], V_GS +/-20 V, V_th 2.5 V, Q_g 96 nC at -10 V. Billed hot: 0.048 x 1.6 = 0.077
# -> 0.08 ohm. (Rev 11c DMP10H400SE billed 0.6 ohm left 2.1 mVA of DP margin: replaced.)
R_Q162_D = 0.08
vadp_rs.RS_SER = R_Q162_D                       # BL (DP): series R between bulk and buck input
B.R_Q162 = R_Q162_D                             # S3: Q162 I^2 R rows
_sim0 = RW.sim


def sim_rs(vrms, rext, rb, C, load, T, n=RW.N, vc0=None, outage=None, pfb=True, t_meas=1.0, win=0.2, rs=None):
    """rework.sim with a series resistance rs (Q162) between the bulk and the buck input: the buck input power
    P/eta = i (vc - i rs) gives i = (vc - sqrt(vc^2 - 4 rs P/eta)) / (2 rs). Otherwise identical to rework.sim."""
    rs = R_Q162_D if rs is None else rs
    w = 2 * math.pi * RW.F
    dt = 1 / (RW.F * n)
    R = rext + rb
    vc = (RW.SQ2 * vrms - 2 * RW.VD - 1.0) if vc0 is None else vc0
    Kk = int(T * RW.F * n)
    W = int(round(win * RW.F * n))
    k0 = int(t_meas * RW.F * n)
    ci = [0.0] * (Kk + 1)
    cv = [0.0] * (Kk + 1)
    vmin = 1e9
    hp = 0.0
    hpmin = 1e9
    last = 1
    ipk = 0.0
    for k in range(Kk):
        t = k * dt
        vs = RW.SQ2 * vrms * math.sin(w * t)
        if outage and outage[0] <= t < outage[1]:
            vs = 0.0
        i = (abs(vs) - 2 * RW.VD - vc) / R
        if i < 0:
            i = 0.0
        vt = abs(vs) - i * rext
        ip = (vt - RW.V_PFB_D) / RW.R_PFB if (pfb and vt > RW.V_PFB_D) else 0.0
        it = i + ip
        pw = load(t, vc)
        if vc > 5.0:
            pin = pw / RW.ETA
            if rs > 0:
                d = vc * vc - 4 * rs * pin
                il = (vc - math.sqrt(d)) / (2 * rs) if d > 0 else vc / (2 * rs)
            else:
                il = pin / vc
        else:
            il = 0.0
        vc += (i - il) * dt / C
        ci[k + 1] = ci[k] + it * it
        cv[k + 1] = cv[k] + vt * vt
        if k >= k0:
            vmin = min(vmin, vc)
            ipk = max(ipk, it)
        sg = 1 if vs >= 0 else -1
        if sg != last:
            if k >= k0 and hp > 0:
                hpmin = min(hpmin, hp)
            hp = 0.0
            last = sg
        hp = max(hp, vt)
    va = 0.0
    vae = 0.0
    for k in range(k0, Kk - W + 1):
        irms = math.sqrt((ci[k + W] - ci[k]) / W)
        vtr = math.sqrt((cv[k + W] - cv[k]) / W)
        if irms * vtr > va:
            va = irms * vtr
        if irms * vrms > vae:
            vae = irms * vrms
    return dict(va=va, va_emf=vae, vmin=vmin, vtpk=hpmin, ipk=ipk)


RW.sim = sim_rs                                 # State D (_d_r10) and section F (_lp_job) pick this up (fork pools)

# ---- transient envelope (item 1)
TVS_VC = Cc.TVS_VC                              # 77.4 V: SMBJ48CA V_C at I_PP (Littelfuse SMBJ series; D5 and D6)
TVS_VBR = (53.3, 58.9)
V_TERM = TVS_VC                                 # at the R/C terminals (C_IN, bridge reverse)
V_BUS = TVS_VC - 2 * A.VD_MIN                   # bridge (+) / bulk
HEAD = 20.0
# Z160 Nexperia BZX84-B51,215 (BZX84 series Rev. 7, 1 Jan 2023, table 9): V_Z 50.00-52.00 V at I_Z 2 mA (Tj 25 C),
# r_dif <= 400 ohm at 0.5 mA, S_Z 46.6-57.2 mV/K, I_R <= 0.05 uA at 35.7 V. Q165 MMBT5551LT1G (160 V), R_B 1 k, R_BE 10 k.
VZ160 = (50.00, 52.00)
SZ160 = (46.6e-3, 57.2e-3)
DT_HOT, DT_COLD = 45.0, 45.0                   # K from 25 C: board -20 ... +70 C
VZ_KNEE = 1.0                                   # V, V_Z drop at 45-85 uA vs the 2 mA test point [verify bench P-OV1]
VBE165 = (0.40, 0.75)                           # MMBT5551 V_BE at 45-200 uA over -20...+70 C [verify onsemi fig.]
R_B165, R_BE165 = 1.0e3, 10.0e3
HFE165_MIN = 80                                 # MMBT5551 h_FE min at 1 mA (onsemi)
OVS_ALLOW = 0.5                                 # V, loop / turn-off overshoot allowance (estimate below)
V_BUCK_REC = 80.0                               # LMR38020 operating VIN max (SNVSC40E 7.3); abs max VIN-PGND 85 V
# C_BULK Panasonic EEVFK2A331M: 330 uF +/-20 % 100 V, SMD 18 x 16.5 mm (LCSC C178734)
C_BULK_V = 100.0
# U170 abort latch timing: BP_DLYs -> 100 k 1 % -> 1 uF X7R 10 % node, U164 Schmitt inverter -> D_OK_N; fast reset via
# BAT54 + 1 k into BP_DLYs low
R_OK, C_OK, R_OKD = 100e3, 1e-6, 1e3


# ================================================================ V2. transient envelope (item 1)
def ov_clamp():
    vmax = VZ160[1] + DT_HOT * SZ160[1] + VBE165[1] + R_B165 * (VBE165[1] / (R_BE165 * 0.99) + 3.5e-3 / HFE165_MIN) \
        + OVS_ALLOW
    vmin = VZ160[0] - DT_COLD * SZ160[1] - VZ_KNEE + VBE165[0]
    return vmin, vmax


def sec_V2():
    vmin_c, vmax_c = ov_clamp()
    print("## V2. Transient envelope: every part exposed in any switching state vs the selected TVS (item 1)\n")
    print(f"**D5 (terminal TVS) → Littelfuse SMBJ48CA** (the same part as D6): V_BR {TVS_VBR[0]}–{TVS_VBR[1]} V, V_C "
          f"{TVS_VC} V at I_PP 7.8 A. Off at the 33 VAC + 10 % crest: V_BR min {TVS_VBR[0]} V vs "
          f"{Cc.TVS_VBR_MIN_NEED:.1f} V ({TVS_VBR[0] - Cc.TVS_VBR_MIN_NEED:+.1f} V). SMBJ45CA (V_BR min 50.0 V) would "
          "conduct at that crest: rejected. Worst residuals: terminals (C_IN, bridge reverse) **"
          f"{V_TERM:.1f} V**; bridge (+) / bulk V_C − 2 V_D min = **{V_BUS:.1f} V**. Rule: rating − worst ≥ {HEAD:.0f} V "
          "for every part in any switching state (bypass open or closed, precharge on or off, buck on or off, BPF "
          "latched).\n")
    rows = [
        ("D5 / D6 SMBJ48CA", "terminals", "clamp (V_BR min 53.3 V)", None, None, "the clamp itself; stand-off checked above"),
        ("C_IN 0.22 µF X7R", "terminals", "100 V", 100, V_TERM, "MISC37 (rev 11b)"),
        ("Bridge MBRS2H100 (reverse)", "terminals", "100 V V_RRM", 100, V_TERM, "unchanged"),
        ("Q150a / Q150b SUM90P10-19L", "bridge (+) – bulk", "−100 V", 100, V_BUS, "bypass open: full V_DS (rev 11c)"),
        ("Q158 DMP10H400SE", "bridge (+) – R_PC", "−100 V", 100, V_BUS, "precharge off (BPF or PERM)"),
        ("**Q162 SQD40P10-40L_GE3**", "bulk – buck VIN", "−100 V", 100, V_BUS, "**rev 11d** (was DMP10H400SE); V_DS ≤ "
         f"bulk − clamp min ≤ {V_BUS - vmin_c:.1f} V in the clamp"),
        ("Q151 Q156 Q157 Q159 Q160 Q163 BSS123", "bulk / gate nets", "100 V", 100, V_BUS, "unchanged"),
        ("Q154 / **Q164** MMBT5401", "bridge (+) / bulk", "150 V V_CEO", 150, V_BUS, "Q164 new (OV clamp)"),
        ("**Q165** MMBT5551", "Q164 base net", "160 V V_CEO", 160, V_BUS, "new (OV clamp)"),
        ("D150–D161 BAT54 (Z152 side)", "≤ Z152 + V_F", "30 V", 30, B.VZ152[1] + B.VF_BAT54_1MA, "logic side only"),
        ("C150 GRM3195C2A683 (bypass snubber / gate)", "bulk", "100 V", 100, V_BUS, "unchanged"),
        ("**C_BULK EEVFK2A331M**", "bulk", "100 V (surge 125 V)", C_BULK_V, V_BUS, "**rev 11d** (was EEUFR1J331 63 V: "
         f"{63 - V_BUS:+.1f} V)"),
        ("**LMR38020 VIN** (behind the Q162 OV clamp)", "buck VIN ≤ clamp max", "80 V operating (85 V abs)", V_BUCK_REC,
         vmax_c, f"**rev 11d** (unclamped: {V_BUCK_REC - V_BUS:+.1f} V)"),
        ("Buck input ceramics (MISC2) 100 V X7R 1206", "buck VIN", "100 V", 100, vmax_c, "unchanged"),
        ("Z160 BZX84-B51 + 1 k + 10 k", "buck VIN", "zener; I ≤ 0.2 mA", None, None, "sense only"),
        ("**Resistors on bulk / bridge nets → 0805 150 V** (U156 1 M tops, Q150/Q158/Q162 47 k gate, Z152 22 k feed, "
         "R_PK 261 k, Q154 R_B 10 k, Q164 22 k / 47 k, SD 47 k)", "bulk / bridge (+)", "150 V (0805 Yageo RC)", 150, V_BUS,
         f"0603 (75 V) would be {75 - V_BUS:+.1f} V"),
        ("R_PC 2 × 22 Ω 2512", "bridge (+) – bulk", "200 V (2512)", 200, V_BUS, "unchanged"),
        ("U156a / U156b SENSE (1 M / 30.9 k)", "divided bulk", "TPS3808 SENSE 6.5 V abs", 6.5,
         V_BUS * 30.9 / 1030.9, "unchanged"),
        ("Z152 logic rail (BZX84C4V7, 22 k feed)", "≤ 5.32 V", "SN74LVC 6.5 V abs / 5.5 V rec.", 5.5,
         B.VZ152[1] + B.VF_BAT54_1MA, "≥ 20 V rule not applicable (clamped logic; rec. max shown)"),
    ]
    print("| Part | Node | Rating | Worst (V) | Headroom | Note |\n|---|---|---|---|---|---|")
    worst = 1e9
    for p, n, r, vr, vw, note in rows:
        if vr is None:
            print(f"| {p} | {n} | {r} | — | — | {note} |")
            continue
        h = vr - vw
        flag = "" if (h >= HEAD or vr < 10) else " **FAIL**"
        if vr >= 10 and "SENSE" not in p:
            worst = min(worst, h)
        print(f"| {p} | {n} | {r} | {vw:.1f} | **{h:+.1f} V**{flag} | {note} |")
    print(f"\n**Smallest headroom on the ≥ 20 V rule: {worst:+.1f} V.** SENSE and Z152 rows are clamped low-voltage nets "
          "(rated against their own abs max).\n")
    K["R11D-ENV-MIN"] = f"{worst:+.1f}"
    K["R11D-V-BUS"] = f"{V_BUS:.1f}"
    # C_BULK ripple bound
    rb, pos = B.p_half_energy()
    i_in = Cc.DP_LIMIT / 17.5
    i_ld = rb / B.V_RA_FALL[0]
    print(f"C_BULK ripple bound: I_C,rms ≤ I_in,rms + I_load ≤ {Cc.DP_LIMIT} VA / 17.5 V ({i_in * 1e3:.0f} mA, the "
          f"persistent-fault ceiling) + {rb:.2f} W / {B.V_RA_FALL[0]:.2f} V ({i_ld * 1e3:.0f} mA) = **{(i_in + i_ld) * 1e3:.0f} "
          "mA** vs EEVFK2A331M rated ripple 120 Hz (LCSC listing 687.8 mA [verify Panasonic FK table at 105 °C]). "
          "Footprint 18 × 16.5 mm SMD (was radial 10 × 20): mech / #10 to place.\n")
    K["R11D-CBULK-RIPPLE"] = f"{(i_in + i_ld) * 1e3:.0f}"


# ================================================================ OV. Q162 linear OV clamp
def sec_OV():
    vmin_c, vmax_c = ov_clamp()
    vbulk_33 = math.sqrt(2) * VMAXL - 2 * A.VD_MIN
    print("## OV. Q162 linear over-voltage clamp for the 80 V buck input (item 1)\n")
    print("```\nQ162 SQD40P10-40L (P): S = bulk, D = LMR38020 VIN; G–S 100 k ‖ Z154 MMBZ5242B; G → 47 k → Q163 BSS123 (gate = "
          "BP_DLYs)  [rev 11b]\nZ160 BZX84-B51: K = VIN, A → R_B 1 k → Q165 base; R_BE 10 k (Q165 B–E)\nQ165 MMBT5551 (NPN "
          "160 V): E = GND, C → 22 k → Q164 base\nQ164 MMBT5401 (PNP 150 V): E = bulk (= Q162 S), B–E 47 k, C → Q162 G\n"
          "VIN > V_Z + V_BE → Q165 → Q164 pulls the Q162 gate to its source → VIN regulated (linear); off below the threshold\n```\n")
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| Clamp max (VIN) | **{vmax_c:.2f} V** | V_Z max {VZ160[1]} V + {DT_HOT:.0f} K × S_Z max {SZ160[1] * 1e3:.1f} mV/K + "
          f"V_BE max {VBE165[1]} V + R_B drop + overshoot {OVS_ALLOW} V (stacked, not temperature-consistent: conservative) |")
    print(f"| Clamp min (VIN) | **{vmin_c:.2f} V** | V_Z min {VZ160[0]} V − {DT_COLD:.0f} K × {SZ160[1] * 1e3:.1f} mV/K − knee "
          f"{VZ_KNEE} V [verify] + V_BE min {VBE165[0]} V |")
    print(f"| Buck VIN headroom | **{V_BUCK_REC - vmax_c:+.1f} V** vs 80 V | ≥ {HEAD:.0f} V rule |")
    print(f"| Inactive at the highest line | bulk ≤ {vbulk_33:.2f} V at 33 VAC (V_D min) vs clamp min {vmin_c:.2f} V: "
          f"**{vmin_c - vbulk_33:+.2f} V** | the DP / State D corners see no clamp loss |")
    print(f"| 33 VAC + 10 % (36.3 VAC, outside the VA corners) | bulk ≤ {math.sqrt(2) * 36.3 - 2 * A.VD_MIN:.1f} V | may "
          "regulate: Q162 drops the excess (≤ 1 W class, below) — a loss, not a hazard |")
    zc = (vmax_c - VZ160[0]) / R_B165 if False else (VBE165[1] / (R_BE165 * 0.99) + 3.5e-3 / HFE165_MIN)
    print(f"| Zener current at the clamp | ≤ {zc * 1e6:.0f} µA (R_BE {R_BE165 / 1e3:.0f} k + Q165 base for ≤ 3.5 mA "
          f"collector, h_FE ≥ {HFE165_MIN}) | below the 2 mA test point: V_Z ≤ spec max |")
    # overshoot estimate: bulk dV/dt into the clamp
    rs_min = RW.RS * 0.95
    dvdt = (V_BUS - VZ160[0]) / rs_min / A.C_MIN
    t_off = 96e-9 / 10e-3
    print(f"| Overshoot estimate | bulk dV/dt ≤ ({V_BUS:.1f} − {VZ160[0]}) / R_S min {rs_min:.2f} Ω / C min "
          f"{A.C_MIN * 1e6:.0f} µF = {dvdt / 1e3:.1f} V/ms × Q162 gate slew ≤ Q_g 96 nC / 10 mA = {t_off * 1e6:.1f} µs → "
          f"{dvdt * t_off:.2f} V | billed {OVS_ALLOW} V |")
    # Q162 energy in the clamp
    p_in = RW.scen("B10", VF.P_CAP)[1] / RW.ETA
    i_in = p_in / vmin_c
    pq = (V_BUS - vmin_c) * i_in
    rb, pos = B.p_half_energy()
    t_dec = A.C_MAX * (V_BUS ** 2 - vmin_c ** 2) / 2 / (rb + 0.05)
    print(f"| Q162 dissipation in the clamp | ≤ ({V_BUS:.1f} − {vmin_c:.1f}) V × {i_in * 1e3:.0f} mA = **{pq:.2f} W** for ≤ "
          f"{t_dec * 1e3:.0f} ms (bulk C max decaying from the residual under the load) → ≤ {pq * t_dec:.2f} J | "
          "TO-252 SOA at 30 V / 0.1 A / 0.3 s [verify Vishay SOA]; sustained over-voltage beyond the TVS is out of scope |")
    print("| Single faults | Z160 / Q165 / Q164 open → clamp absent (latent; P-OV1 bench); Q164 C–E short or Q165 short → Q162 "
          "held off → buck off → **dark**; Z160 short → Q165 on → dark | fail-dark or latent |\n")
    print("Loop stability (Q162 C_iss 4.4 nF with 47 k / Q164 drive) is a bench / SPICE item (P-OV1); no credit is taken "
          "for regulation accuracy, only for the max above.\n")
    K["R11D-OV-CLAMP"] = f"{vmin_c:.2f}-{vmax_c:.2f}"
    K["R11D-OV-BUCK-HEADROOM"] = f"{V_BUCK_REC - vmax_c:+.1f}"
    K["R11D-OV-INACTIVE-33"] = f"{vmin_c - vbulk_33:+.2f}"


# ================================================================ AT. one-attempt invariant (item 2)
V_TROUGH_REV = 14.42                             # V, reviewer's loaded trough at 17.5 VAC (rev 11c §S3 class)
T_CHAIN = 50e-6                                  # s, SD -> U164 -> U162a -> U161b PRE/CLK chain + Q154 storage (billed)


def _race_tr(a):
    """In-service bypass failure with the bulk at its loaded trough vt0: the bridge meets the bulk and rises; the bulk is
    unfed and loaded. Returns the bulk at the SD fire + T_CHAIN (the instant BPF clocks)."""
    vrms, vt0, vsd, vd, C, p, t_inr, pos, rs = a
    w = 2 * math.pi * RW.F
    vpk = math.sqrt(2) * vrms
    x = (vt0 + 2 * vd) / vpk
    if x >= 1.0:
        return a + (None, None)
    th0 = math.asin(x)
    n = 20000
    dt = 1 / (RW.F * n)
    vc = vt0
    fire = None
    for k in range(int(0.02 / dt)):
        t = th0 / w + k * dt
        pl = p + (pos if (t_inr is not None and t_inr <= k * dt < t_inr + 0.003) else 0.0)
        d = vc * vc - 4 * rs * pl
        il = (vc - math.sqrt(d)) / (2 * rs) if (rs > 0 and d > 0) else pl / vc
        vc -= (il + A.I_LEAK) * dt / C
        if fire is None:
            vb = abs(vpk * math.sin(w * t)) - 2 * vd
            if vb - vc >= vsd + B.DELTA_DET:
                fire = k * dt
        elif k * dt >= fire + T_CHAIN:
            return a + (vc, fire)
    return a + (None, None)


def race_worst(vt0, vrms=17.5):
    rb, pos = B.p_half_energy()
    pq = rb + (rb / B.V_RA_FALL[0]) ** 2 * R_Q162_D
    jobs = [(vrms, vt0, vsd, vd, C, p, ti, pos, R_Q162_D) for vsd in B.V_SD for vd in (A.VD_MIN, A.VD_MAX)
            for C in (A.C_MIN, A.C_MAX) for p in (0.5, 1.0, 2.0, pq) for ti in (None, 0.0, 0.0005, 0.001, 0.002)]
    rr = [_race_tr(j) for j in jobs]
    ok = [r for r in rr if r[-2] is not None]
    w = min(ok, key=lambda r: r[-2])
    return w, len(rr) - len(ok), pq


def t_ok():
    vohmax, vohmin = B.VZ152[1], B.VZ152[0] - 0.1
    tmin = R_OK * 0.99 * C_OK * 0.9 * math.log(vohmax / (vohmax - B.VTP[0]))
    tmax = R_OK * 1.01 * C_OK * 1.1 * math.log(vohmin / (vohmin - B.VTP[1]))
    trst = R_OKD * 1.01 * C_OK * 1.1 * math.log(vohmax / (B.VTN[0] - B.VF_BAT54_1MA)) + 1e-4
    thold = R_OKD * 0.99 * C_OK * 0.9 * math.log((vohmin - B.VF_BAT54_1MA) / (B.VTN[1] - 0.0))
    return tmin, tmax, trst, thold


def sec_AT():
    print("## AT. Fail-dark one-attempt invariant, made structural (item 2)\n")
    print("```\nFix A  U169 SN74LVC1G08 (Z152): Q160 gate = PERM̅ ∧ BPF̅   (U161a Q̅, U161b Q̅; 100 k pull-down on the BPF̅ input)\n"
          "       Q158 (the only bulk feed while the bypass is open) is on only while PERM is clear AND BPF is clear.\n"
          "U170   SN74LVC1G74 (Z152) abort latch: D = D_OK̅, CLK = BP_DLYs̅ (U167a), CLR̅ = Z152 POR, PRE̅ = 1; Q̅ → U161b PRE̅\n"
          "       D_OK̅ = U164 spare Schmitt inverter of BP_DLYs → 100 k → 1 µF (reset: BAT54 D162 + 1 k into BP_DLYs low)\n"
          "       → a closure that is aborted (BP_DLYs falls) within T_ok of its rise sets BPF.\n```\n")
    print("**Structural statement.** With BPF latched: (1) Q160 gate = 0 → Q158 off regardless of PERM; (2) D156 holds "
          "PERM clear → CHAIN_A / CHAIN_B off → bypass open; (3) BP_CMD = BP_OK ∧ PERM = 0 → BP_DLYs = 0 → Q162 off and "
          "the buck EN pulled low (also by Q153). The bulk has no feed path: the bypass P-FETs are back-to-back (no body-"
          "diode path) and the Q158 body diode points bulk → bridge. A VRA clear, a VRA release, a PERM clock, a BP_DLYs "
          "edge or any onset phase changes none of (1)–(3). BPF clears only on Z152 POR (AC removed: the line-fed Z152 "
          "rail below its POR threshold for longer than its hold-up).\n")
    tmin, tmax, trst, thold = t_ok()
    print("| U170 timing | Value | Basis |\n|---|---|---|")
    print(f"| T_ok (closure → D_OK̅ low) | **{tmin * 1e3:.1f}–{tmax * 1e3:.1f} ms** | 100 k 1 % × 1 µF ±10 %, V_T+ "
          f"{B.VTP[0]}–{B.VTP[1]} V, V_OH {B.VZ152[0] - 0.1:.1f}–{B.VZ152[1]} V |")
    print(f"| D_OK̅ stable after the BP_DLYs fall (hold at the CLK edge) | ≥ {thold * 1e3:.2f} ms | node from ≥ V_T+ max "
          "through 1 k + BAT54 to V_T− max; LVC1G74 t_h is ns |")
    print(f"| Node reset after the fall | ≤ {trst * 1e3:.1f} ms | vs re-arm ≥ U156 t_d min 12 ms + T_ST min "
          f"{B.T_ST[0] * 1e3:.1f} ms |")
    print(f"| U156 → PERM clear → BP_DLYs fall | ≤ 1 µs after VRA asserts (D158 fast fall) | rev 11b |\n")
    K["R11D-TOK"] = f"{tmin * 1e3:.1f}-{tmax * 1e3:.1f}"
    # ---- trough-onset race
    w, nf, pq = race_worst(V_TROUGH_REV)
    m = w[-2] - B.V_RA_FALL[1]
    bus = B.K.get("_bus175")
    print("### In-service failure at the loaded trough (reviewer's case)\n")
    print(f"The bypass fails open at the worst onset phase: the bulk at its loaded trough **{V_TROUGH_REV} V** at 17.5 VAC "
          "(any earlier onset in the decay follows the same trajectory to this trough; an onset while the bypass conducts "
          "fires SD at once). The bridge then rises past the unfed bulk; SD fires at bridge − bulk ≥ V_SD + δ; BPF clocks "
          f"{T_CHAIN * 1e6:.0f} µs later (billed). Load on the unfed bulk up to {pq:.3f} W (TX-burst level + Q162 "
          f"{R_Q162_D} Ω) + branch inrush {RW.P_OS / RW.ETA:.3f} W for 3 ms at any of 5 offsets + leak 2 mA; V_SD min/max, "
          f"V_D min/max, C min/max (160 runs, 20,000 steps per cycle).\n")
    print("| Quantity | Value |\n|---|---|")
    print(f"| Lowest bulk when BPF clocks | **{w[-2]:.3f} V** (V_SD {w[2]:.3f}, V_D {w[3]}, C {w[4] * 1e6:.0f} µF, p "
          f"{w[5]:.2f} W, inrush {'none' if w[6] is None else f'{w[6] * 1e3:g} ms'}) |")
    print(f"| V_RA fall max (U156 could clear PERM first below this) | {B.V_RA_FALL[1]:.2f} V |")
    print(f"| **Margin** | **{m:+.3f} V** ({'SD latches BPF before VRA' if m > 0 else 'VRA can win'}) |")
    print(f"| SD fires after the onset | ≤ {w[-1] * 1e3:.2f} ms |")
    if bus is not None:
        print(f"| Model loaded trough at 17.5 VAC with the rev 11d Q162 (§S3 bus min) | {bus:.2f} V |")
    K["R11D-RACE-TROUGH"] = f"{m:+.3f}"
    # critical trough
    lo, hi = 12.0, V_TROUGH_REV + 3.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        ww = race_worst(mid)[0]
        if ww[-2] - B.V_RA_FALL[1] > 0:
            hi = mid
        else:
            lo = mid
    print(f"| Critical trough (margin 0) | {hi:.2f} V: a lower trough can let VRA win once |\n")
    K["R11D-RACE-CRIT"] = f"{hi:.2f}"
    if bus is not None:
        inr = bus >= hi
        print(f"Model loaded trough at 17.5 VAC {bus:.2f} V vs critical {hi:.2f} V: "
              f"{'**in range the in-service failure latches BPF directly (no re-attempt)**' if inr else '**in range VRA can win once at the lowest-trough corner: one re-attempt, then latch (below)**'}"
              ".\n")
        K["R11D-RACE-INRANGE"] = "direct latch" if inr else "one re-attempt"
    print("If VRA wins (a trough below the critical value: a sag, or the lowest in-range corner if flagged above), PERM "
          "clears with BPF clear: **one** precharge attempt follows (an "
          "admitted re-arm event, bounded by the §F first-second envelope). Its closure then hits a failed-open bypass "
          "from the start: SD fires before VRA by the rev 11b temporal invariant (§SD, in range), or U170 sets BPF if the "
          f"abort comes within T_ok min {tmin * 1e3:.1f} ms. Either way BPF latches and Fix A holds it.\n")
    # ---- residual attempts below the range
    rb, pos = B.p_half_energy()
    th = 0.5 / RW.F
    e_hc = rb * th + pos * 0.003 + A.I_LEAK * 50.0 * th

    def inv_margin(v):
        v1 = B.crest_min(v) - B.V_SD[1] - B.DELTA_DET
        return math.sqrt(max(v1 ** 2 - 2 * e_hc / A.C_MIN, 0.0)) - B.V_RA_FALL[1]
    lo, hi = 8.0, 17.5
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if inv_margin(mid) > 0:
            hi = mid
        else:
            lo = mid
    v_att = hi
    rmin = RW.RS * 0.95 + 2 * A.R_PC1 * (1 - A.R_PC_TOL)
    crest = math.sqrt(2) * v_att - 2 * A.VD_MIN
    va_att = v_att * (crest / rmin + A.I_UP)
    print("### Residual repeated attempts (only with a failed-open bypass AND a line below the range)\n")
    print(f"The after-closure invariant (§SD) needs crest min > V_RA max + V_SD max + δ + Δ_hc: it holds for every line ≥ "
          f"**{v_att:.2f} VAC** (17.5 VAC margin {inv_margin(17.5):+.2f} V). Below that, with a failed-open bypass, a "
          f"closure whose abort comes later than T_ok can re-arm. Bound per attempt and for any number of attempts: the only "
          f"line current is the precharge through R_PC min path {rmin:.1f} Ω (source 0 Ω) from a bulk ≥ 0 V plus I_UP, "
          f"so I_rms ≤ crest / R + I_UP and **VA ≤ {v_att:.2f} VAC × ({crest:.2f} V / {rmin:.1f} Ω + "
          f"{A.I_UP * 1e3:.2f} mA) = {va_att:.2f} VA** in any window, at any attempt rate, onset phase or sag shape. "
          f"Vs the 16.5 VA event envelope: {16.5 - va_att:+.2f} VA. It is not a persistent-fault state in the line range "
          f"(≥ 17.5 VAC the first closure latches). Spacing for the record: ≥ T_ok min + U156 t_d min + T_ST min + T_DLY min = "
          f"{(tmin + B.T_D_CTOPEN[0] + B.T_ST[0] + B.T_DLY[0]) * 1e3:.0f} ms per attempt.\n")
    K["R11D-ATT-VLINE"] = f"{v_att:.2f}"
    K["R11D-ATT-VA"] = f"{va_att:.2f}"
    # ---- single-fault table
    print("### Single faults on the new parts and the BP_DLYs rows\n")
    iup = VMAXL * A.I_UP
    print("| Fault | Outcome | From 1 s |\n|---|---|---|")
    rows = [
        ("**BP_DLYs stuck high** (U167 out, D158 short)", "Q162 on and buck EN pull-up live from POR; bulk loaded "
         "through R_PC; BPF_CLK = SD_HI ∧ BP_DLYs latches at the first SD (§F, rs-patched sim). **Fix A then holds Q158 "
         "off**: rev 11c re-enabled precharge through PERM clear (D156), now nothing feeds the bulk",
         f"I_UP only: ≤ {iup:.3f} VA (33 VAC)"),
        ("BP_DLYs stuck low", "Q162 off, buck EN low: never runs", "dark (precharge then I_UP)"),
        ("U169 out stuck low / BPF̅ input open (100 k → 0)", "Q158 never on: no precharge", "dark"),
        ("U169 out stuck high", "= Q160 / Q158 shorted (rev 11b row): R_PC stays in parallel; latent; with a second fault "
         "(failed-open bypass) precharge continues behind BPF", "latent → bench P-ATT (Q158 off with BPF set)"),
        ("U170 Q̅ stuck low / D_OK̅ stuck high / C_OK short", "BPF set at POR or at any abort after a closure → dark until AC "
         "removed (nuisance-dark, safe)", "dark"),
        ("U170 Q̅ stuck high / D_OK̅ stuck low / C_OK open / U170 CLR̅ stuck low", "U170 inert: falls back to the SD "
         "path (§SD invariant in range) + Fix A", "latent → bench P-ATT"),
        ("Z152 POR stuck released (never clears)", "BPF / U170 may power up set → dark", "dark"),
    ]
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]} |")
    print()
    K["R11D-BPDLY-HI-FROM1"] = f"{iup:.3f}"
    print("**Trade-off (lead ruling requested).** U170 also latches on a *legitimate* abort within T_ok max "
          f"{tmax * 1e3:.0f} ms of a closure: a sag below V_RA (bulk < {B.V_RA_FALL[0]:.2f} V) or an AC dropout shorter than "
          "the Z152 hold-up. The unit then stays dark until AC is removed (user power-cycle; at Sun Peaks body-off-plate). "
          "Without U170 the invariant still holds structurally after BPF (Fix A) and in range (SD before VRA); U170 only "
          "removes the below-range re-attempts, which are already bounded above.\n")


# ================================================================ C. cost
_r = R9._r


def cost_delta_d(new_rows, add_qty, add_joints):
    """VS.cost_delta, but an existing line whose quantity reaches 0 is removed (not counted as a unique part)."""
    CR = VF.CR
    bt = CR._load_bt()
    rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    base, n0 = CR.allin(bt, rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    pat = [dict(r) for r in rows]
    found = {r["mpn"] for r in pat}
    assert all(k in found for k in add_qty), [k for k in add_qty if k not in found]
    done = set()
    for r in pat:
        if r["mpn"] in add_qty and r["mpn"] not in done:
            r["qty"] = str(int(r["qty"]) + add_qty[r["mpn"]])
            done.add(r["mpn"])
    pat = [r for r in pat if int(r["qty"]) > 0]
    tmpl = {k: "" for k in rows[0].keys()}
    joints = add_joints
    for line, ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, var, j in new_rows:
        r = dict(tmpl)
        r.update({"line": line, "ref": ref, "qty": str(len(ref.split(","))), "variant": var, "block": blk, "mfr": mfr,
                  "mpn": mpn, "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100),
                  "src100": s100})
        pat.append(r)
        joints += j
    new, n1 = CR.allin(bt, pat, "e", bt.SMT_JOINTS_PER_UNIT["e"] + joints, bt.THT_JOINTS_PER_UNIT)
    nparts = sum(len(r[1].split(",")) for r in new_rows if not r[1].startswith("MISC")) + sum(add_qty.values())
    return {q: new[q] - base[q] for q in bt.QTYS}, n0, n1, joints, nparts, bt.QTYS


def rev11d_bom():
    rows, add, j, _ = Cc.rev11c_bom()
    out = []
    for r in rows:
        ln = r[0]
        if ln == "R11B-2":
            r = _r("R11B-2", "Q158", "DMP10H400SE-13", "Diodes", "Q158 R_PC series switch (-100 V; LCSC C156277 8,622)",
                   "SOT-223", 0.4077, 0.3017, "jlc", 4)
        elif ln == "R11A-2":
            r = _r("R11A-2", "Q154,Q164", "MMBT5401LT1G", "onsemi", "Q154 bypass-gap sensor; Q164 Q162 OV-clamp gate pull "
                   "(PNP 150 V; LCSC C21488 72,466)", "SOT-23", 0.0372, 0.0372, "jlc", 3)
        elif ln == "R11A-6":
            r = _r("R11A-6", r[1] + ",D162", "BAT54,215", "Nexperia", r[4].split(" (LCSC")[0] + "; D162 U170 D_OK RC fast "
                   "reset (LCSC C85084 18,512)", "SOT-23", 0.0177, 0.0177, "jlc", 3)
        out.append(r)
    out += [
        _r("R11D-1", "Q162", "SQD40P10-40L_GE3", "Vishay", "LMR38020 VIN series switch + OV clamp pass element (-100 V, "
           "48 mOhm at -4.5 V; LCSC C141570 1,865)", "TO-252", 1.2588, 0.9327, "jlc", 3),
        _r("R11D-2", "C_BULK", "EEVFK2A331M", "Panasonic", "bulk 330 uF 100 V SMD 18 x 16.5 (LCSC C178734 620)", "SMD 18x16.5",
           2.524, 1.981, "jlc", 2),
        _r("R11D-3", "D5", "SMBJ48CA", "Littelfuse", "terminal TVS (V_BR 53.3-58.9, V_C 77.4 V; LCSC C151264 3,503)", "SMB",
           0.1559, 0.1315, "jlc", 2),
        _r("R11D-4", "Z160", "BZX84-B51,215", "Nexperia", "Q162 OV-clamp reference 51 V 2 % (LCSC C550925 2,968)", "SOT-23",
           0.0239, 0.0239, "jlc", 3),
        _r("R11D-5", "Q165", "MMBT5551LT1G", "onsemi", "OV-clamp NPN 160 V (LCSC C41095 872,701)", "SOT-23", 0.0185, 0.0185,
           "jlc", 3),
        _r("R11D-6", "MISC38", "rev 11d passives", "various", "OV clamp 1 k + 10 k + 22 k + 47 k; U170 RC 100 k + 1 uF + 1 k; "
           "U169 BPF_N 100 k pull-down; U169 / U170 decap 2 x 100 nF; ~14 bulk-side resistors 0603 -> 0805 150 V (delta)",
           "0603/0805", 0.06, 0.04, "est", 20),
    ]
    add = dict(add)
    add["EEUFR1J331"] = add.get("EEUFR1J331", 0) - 1           # C_BULK moves to EEVFK2A331M (line R11D-2)
    add["SMBJ45CA"] = add.get("SMBJ45CA", 0) - 1               # D5 moves to SMBJ48CA (line R11D-3)
    add["SN74LVC1G08DBVR"] = add.get("SN74LVC1G08DBVR", 0) + 1  # U169 Fix A
    add["SN74LVC1G74DCUR"] = add.get("SN74LVC1G74DCUR", 0) + 1  # U170 abort latch
    add = {k: v for k, v in add.items() if v}
    j = j + 5 + 8                                               # U169 SOT-23-5, U170 VSSOP-8 (radial C_BULK THT joints not credited)
    return out, add, j


def sec_C():
    print("## C. Cost and parts delta (frozen estimator, live bom-v0.csv)\n")
    nr, aq, aj = VS.OPTIONS["Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)"]
    d8, n0, n8, j8, p8, Q = cost_delta_d(nr, aq, aj)
    r1c, a1c, j1c_, _ = Cc.rev11c_bom()
    d1c, _, n1c, j1c, p1c, _ = cost_delta_d(r1c, a1c, j1c_)
    c1c_ref, _, n1c_ref, _, _, _ = VS.cost_delta(r1c, a1c, j1c_)
    r1d, a1d, j1d_ = rev11d_bom()
    d1d, _, n1d, j1d, p1d, _ = cost_delta_d(r1d, a1d, j1d_)
    print("| Build | " + " | ".join(f"Δ qty {q}" for q in Q) + " | unique ext. parts | added joints | added parts |\n|---|"
          + "---|" * (len(Q) + 3))
    for nm, d, n, j, p in (("rev 8", d8, n8, j8, p8), ("rev 11c", d1c, n1c, j1c, p1c), ("**rev 11d**", d1d, n1d, j1d, p1d)):
        print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {n0} → {n} | {j} | {p} |")
    print(f"\n(Rev 11c check against the rev 11c estimator: {' / '.join(f'{c1c_ref[q]:+.2f}' for q in Q)}, unique {n1c_ref}.)\n")
    print("| Rev 11d vs | " + " | ".join(str(q) for q in Q) + " |\n|---|" + "---|" * len(Q))
    for nm, d in (("rev 8", d8), ("rev 11c", d1c)):
        print(f"| {nm} | " + " | ".join(f"{d1d[q] - d[q]:+.2f}" for q in Q) + " |")
    print()
    K["R11D-COST"] = " / ".join(f"{d1d[q]:+.2f}" for q in Q)
    K["R11D-COST-VS-R8"] = " / ".join(f"{d1d[q] - d8[q]:+.2f}" for q in Q)
    K["R11D-COST-VS-R11C"] = " / ".join(f"{d1d[q] - d1c[q]:+.2f}" for q in Q)
    K["R11D-UNIQUE"] = f"{n1d} (rev 11c {n1c}, rev 8 {n8})"
    K["R11D-PARTS"] = f"{p1d} (rev 11c {p1c}, rev 8 {p8})"
    print("| Line | Ref | MPN | Block | p10 | p100 | src |\n|---|---|---|---|---|---|---|")
    for r in r1d:
        if r[0].startswith("R11D") or r[0] in ("R11B-2", "R11A-2", "R11A-6"):
            print(f"| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[6]} | {r[8]} | {r[7]} |")
    print(f"\nQuantity changes on existing lines (vs base): {a1d}. Stock / price: LCSC public library, hardware/bom/evidence/"
          "jlc-r11d-*.json (2026-12-15 05:04–05:08 PST; reference price, not a purchase path).\n")
    print("| Sourcing (rev 11d) | LCSC 2026-12-15 PST | Note |\n|---|---|---|")
    print("| LMR38020FSDDAR (U1, FPWM + spread spectrum) | C5219334: **0** | **hold (unchanged)**. FPWM alternates: "
          "LMR38020FDDAR (FPWM, no spread spectrum) C5149193: 17 (thin); LMR38020SDDAR (PFM, not FPWM) C3192337: 15,672 "
          "is NOT a drop-in for the FPWM requirement. No 100 V FPWM buck adopted (the OV clamp fixes the voltage) |")
    print("| EEVFK2A331M (C_BULK) | C178734: 620 | alternates 100 V 330 µF: Rubycon 100ZLH330MEFC12.5X35 C1498065: 1,152 "
          "(radial 12.5 × 35: height!) |")
    print("| SQD40P10-40L_GE3 (Q162) | C141570: 1,865 | alt SUD50P10-43L / DMP10H400SK3 (re-bill R) |")
    print("| BZX84-B51,215 (Z160) | C550925: 2,968 | alt BZX84-C51,215 C503567: 3,003 (wider: re-run §OV) |")
    print("| TPS3808G01DBVR | C19653: 0 | unchanged hold (rev 11c) |\n")


# ================================================================ BL with the series-R kernel
def sec_BL():
    rt, rb, v, rth, w = Cc.trip_c()
    ith = Cc.ith_of(w)
    tau = R10.TAU10[int(os.environ.get("R10TAUIDX", "2"))]
    print("## BL. Persistent single fault from 1 s: DP with the rev 11c trip and the Q162 series loss (item 3)\n")
    print(f"Divider R97 {rt / 1e3:g} k / R98 {rb / 1e3:g} k; I_th billed **{ith * 1e3:.2f} mA**; τ {tau * 1e3:.3f} ms "
          f"(R10TAUIDX {os.environ.get('R10TAUIDX', '2')}); P_CAP {VF.P_CAP:.2f} W. **DP kernel vadp_rs: Q162 "
          f"{vadp_rs.RS_SER} Ω between the bulk and the buck input** (buck input current solves i (v − i R) = P / η); "
          "R_BP not added to the bulk path (adding it lowers VA by ~5 mVA at the controlling points: conservative). "
          f"Margin target ≥ {Cc.DP_MARGIN * 1e3:.0f} mVA under {Cc.DP_LIMIT} VA (worst ≤ {Cc.DP_LIMIT - Cc.DP_MARGIN:.3f}).\n")
    R10.sec_B(ith, tau)


def main():
    r_new = VS.init()
    print("# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)\n")
    print(f"Calculations, not measurements. Python {sys.version.split()[0]}. P_CAP {VF.P_CAP:.2f} W, RILIM {r_new} k, I_OS "
          f"max {VF.I_OS_MAX * 1e3:.1f} mA. Sections: {' '.join(sorted(SECT))}. Rev 11b / 11c sections are re-run through "
          f"va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed {R_Q162_D} Ω (S3 rows; rework.sim patched with "
          f"the series-R load for §F and State D; DP kernel vadp_rs), R_BP {A.R_BP * 1e3:.0f} mΩ. Rev 11b / 11c prose "
          "that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.\n")
    if "S3" in SECT:
        B.sec_S3()
    if "SD" in SECT:
        B.sec_SD()
        Cc.sec_SD_c()
    if "R" in SECT:
        B.sec_R()
    if "F" in SECT:
        B.sec_F()
    if "RA" in SECT:
        B.sec_RA()
    if "W" in SECT:
        B.sec_W()
    if "V2" in SECT:
        sec_V2()
    if "OV" in SECT:
        sec_OV()
    if "AT" in SECT:
        sec_AT()
    if "C" in SECT:
        sec_C()
    if "BL" in SECT:
        sec_BL()
    if "D" in SECT:
        R10.sec_D()
    print("## Keys\n")
    for k, v in K.items():
        print(f"- {k}: {v}")
    for k, v in B.K.items():
        if not k.startswith("_"):
            print(f"- (11b fn) {k}: {v}")
    for k, v in Cc.K.items():
        print(f"- (11c fn) {k}: {v}")
    for k, v in R10.K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
