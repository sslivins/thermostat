#!/usr/bin/env python3
"""Study (issue #8, CR-3): Acconeer A121 (applied contract v0.9) vs Texas Instruments. Revision 2.

Paper study for docs/studies/radar-a121-vs-ti.md. Nothing here changes the contract.
Tags: C = cited (source in the comment), D = derived from cited inputs by arithmetic shown here,
E = estimate, A = assumption. Results built on D/E inputs are SENSITIVITIES, not bounds.

Sections:
1. TI peak power: cited inputs, then derived scenarios.
2. Unlimited TI feed: sensitivities against the v0.9 hardware-only bounds.
3. Current-limited feed + local reservoir: toleranced limiter corners, net energy, recharge, schedule,
   startup, shutdown, reverse feed, line-side vs island energy. Verdict: unproven.
4. Average power: profile estimates (no cross-check credited).
5. Aperture: same method, geometry, tolerances and metric for both sensors.
6. IWRL6432WMOD screen (certified module).
7. Cost: parts-and-fees subtotals only.
Run: python3 radar_ti_calc.py > radar_ti_calc.out.md
"""
import math

# ---------- contract v0.9 / cr3_radar.py constants (C: hardware/power/cr3_radar.py, docs/cr3-radar.md) ----------
V_IN = 3.533            # V, VBUCK max (island input power = I x V_IN)
V_BUCK_MIN = 3.391      # V, VBUCK min
REST_MAX = 0.855        # W, REST max
SET_CONT = 1.232        # W, contingency set point
A121_PEAK_MA = 88.0     # mA, A121 island peak (A121 78.1 typ + STM32 9.6 + 0.3); a typical figure, no max published
A121_PEAK_W = A121_PEAK_MA * 1e-3 * V_IN
LIM_TAB = 10e-3         # W, tab cap (Q-R3)
LIM_AWAKE_A = 5.2e-3    # W, awake budget design point A
LIM_DARK = 0.366        # W, dark headroom with the charger at max
A121_DARK = 17.18e-3    # W, v0.9 DARK island power at VBUCK (conservative frame bounds)
A121_AWAKE = 2.96e-3    # W, v0.9 AWAKE
A121_TAB = 8.57e-3      # W, v0.9 DARK tab
T_LOWPK, T_PFB = 23.1e-3, 64e-3   # s, radar exposure windows in cr3 §4.5 (incl. off allowance)
A121_EXP = (7.18e-3, 19.90e-3)    # J, v0.9 radar pre-off exposure normal / ACS stuck (P-RAD4 limits)
P_BUCK_OUT_V09 = 3.886  # W, coincident VBUCK draw in the AC-fail model, radar 0.311 W included
ETA_LMR = 0.80          # LMR38020 efficiency in envelope.py (E)
I_LMR_RATED = 2.0       # A, LMR38020 rated output current
HOLDOFF_MAX = 4.75      # s, CR3-HOLDOFF-MAX-S
ACK_S = 5.00            # s, CR3-ACK-S (hold-off max + companion I2C-ready 0.20 s [A] + one poll)
T_OFF_HW = 1e-3         # s, P-RAD4: island < 0.1 V within 1 ms of enable low

# ---------- IWRL6432AOP cited inputs (C: SWRS323B Apr 2024 rev Aug 2025) ----------
P_ACT = {"BOM-opt 1.8 V IO": 1.064, "Power-opt 1.8 V IO": 0.803}      # W, Active 1TX3RX typ (Table 7-12, 1.8 V IO): nominal profile
P_PROC = {"BOM-opt 1.8 V IO": 0.120, "Power-opt 1.8 V IO": 0.080}     # W, Processing typ
P_IDLE = {"BOM-opt 1.8 V IO": 0.0186, "Power-opt 1.8 V IO": 0.0109}   # W, Idle typ
P_DSLP = 0.48e-3        # W, deep sleep with 114 KB retained (typ)
I_PEAK_18 = 1.450       # A, Table 7-14 peak current, 1.8 V rail, BOM-opt 1.8 V IO (stated at typical rail voltage)
V18_NOM, V18_MAX = 1.80, 1.89   # V, 1.8 V rail nominal / ROC max (§7.4)
P_MAJOR_1HZ = 1.2e-3    # W, presence major motion 1 Hz, 1TX1RX, 10 chirps (Table 7-13, 3.3 V power-opt)
TIDA_SRC = (5.0, 0.300)  # V, A: TIDUFE0A Table 2-1 input SOURCE requirement (different topology; not a bound)
# ---------- estimates ----------
ETA_TI_BUCK = 0.85      # E: TPS628502 1.8 V buck at 0.3-1.5 A from 2.9-3.4 V (curves not digitised)
ETA_TI_BUCK_LL = 0.75   # E: same buck in PFM at < 5 mA average
T_CHIRP = 40e-6         # E: chirp period incl. idle (TIDA-010967 PresenceDetect cfg ≈ 37 µs)

out = []
p = out.append


def h(t):
    p("")
    p(f"## {t}")
    p("")


p("# radar_ti_calc.py output (revision 3)")
p("")
p("A121 (applied v0.9) vs TI. C = cited, D = derived from cited inputs, E = estimate, A = assumption. "
  "Rows built on D/E inputs are sensitivities, not bounds.")

# ---------------- 1 ----------------
h("1. TI peak power: cited inputs, then derived scenarios")
p("**Cited inputs (C, SWRS323B):**")
p("")
p("| Quantity | Value | Source | What it is |")
p("|---|---|---|---|")
p(f"| Active power 1TX3RX, BOM-opt 1.8 V IO | {P_ACT['BOM-opt 1.8 V IO']:.3f} W | Table 7-12 (1.8 V IO topologies; Table 7-11 is the 3.3 V IO table) | typical, nominal active profile (not a max) |")
p(f"| Active power 1TX3RX, power-opt 1.8 V IO | {P_ACT['Power-opt 1.8 V IO']:.3f} W | Table 7-12 | typical, nominal active profile |")
p(f"| Peak current, 1.8 V rail, BOM-opt | {I_PEAK_18*1e3:.0f} mA | Table 7-14 | peak current at typical rail voltage |")
p(f"| 1.8 V rail range | {1.71:.2f}–{V18_MAX:.2f} V | §7.4 ROC | |")
p(f"| TIDA-010967 input | {TIDA_SRC[1]*1e3:.0f} mA at {TIDA_SRC[0]:.0f} V | TIDUFE0A Table 2-1 | a source requirement for a different topology (LDO, USB); not a bound on the chip |")
p("")
p("**Derived scenarios (D/E; η is an estimate):**")
p("")
p("| Scenario | At the rails | At VBUCK, η 0.80 / **0.85** / 0.90 | × A121 0.311 W (η 0.85) |")
p("|---|---|---|---|")
scen = [
    ("S-nom: nominal active profile (BOM-opt)", P_ACT["BOM-opt 1.8 V IO"]),
    ("S-nom: nominal active profile (power-opt)", P_ACT["Power-opt 1.8 V IO"]),
    (f"S-pk: {I_PEAK_18:.2f} A × {V18_NOM:.2f} V", I_PEAK_18 * V18_NOM),
    (f"S-pk-hi: {I_PEAK_18:.2f} A × {V18_MAX:.2f} V (ROC max)", I_PEAK_18 * V18_MAX),
]
for nm, pr in scen:
    p(f"| {nm} | {pr:.3f} W | {pr/0.80:.3f} / **{pr/ETA_TI_BUCK:.3f}** / {pr/0.90:.3f} W | {pr/ETA_TI_BUCK/A121_PEAK_W:.1f}× |")
P_NOM = P_ACT["BOM-opt 1.8 V IO"] / ETA_TI_BUCK
P_PK = I_PEAK_18 * V18_NOM / ETA_TI_BUCK
P_PKHI = I_PEAK_18 * V18_MAX / ETA_TI_BUCK
p("")
p(f"The A121 island 0.311 W is {A121_PEAK_MA:.0f} mA × {V_IN} V, itself built on a typical A121 figure (cr3-radar.md §4.2).")

# ---------------- 2 ----------------
h("2. Unlimited TI feed: sensitivities against the v0.9 hardware-only bounds")
p(f"Deciding fact: the **nominal** scenario alone, {P_NOM:.3f} W [D/E: cited 1.064 W ÷ estimated buck η {ETA_TI_BUCK}], exceeds the "
  f"v0.9 radar allowance (set point {SET_CONT} − REST max {REST_MAX} = {SET_CONT-REST_MAX:.3f} W). The conclusion does not depend on "
  f"the η estimate: even a lossless buck (η 1.0) puts {P_ACT['BOM-opt 1.8 V IO']:.3f} W at VBUCK, "
  f"{P_ACT['BOM-opt 1.8 V IO']/(SET_CONT-REST_MAX):.1f}× the allowance. No worst case is needed to reject an unlimited feed of the IWRL6432AOP.")
p("")
p("| Check | A121 (v0.9) | S-nom | S-pk | S-pk-hi | v0.9 limit |")
p("|---|---|---|---|---|---|")
p(f"| REST max + radar | {REST_MAX + A121_PEAK_W:.3f} W | {REST_MAX + P_NOM:.3f} W | {REST_MAX + P_PK:.3f} W | {REST_MAX + P_PKHI:.3f} W | ≤ {SET_CONT} W |")
cells = []
for pr in (A121_PEAK_W, P_NOM, P_PK, P_PKHI):
    cells.append((P_BUCK_OUT_V09 - A121_PEAK_W + pr))
p("| LMR38020 output current at full coincident draw (VBUCK min) | " +
  " | ".join(f"{c / V_BUCK_MIN:.3f} A" for c in cells) + f" | ≤ {I_LMR_RATED} A rated |")
p("| Bulk decay power in the AC-fail model (η 0.80) | " + " | ".join(f"{c / ETA_LMR:.3f} W" for c in cells) + " | v0.9 used 4.857 W |")
p("| Radar exposure normal / ACS stuck (power × window) | " +
  " | ".join(f"{pr*T_LOWPK*1e3:.1f} / {pr*T_PFB*1e3:.1f} mJ" for pr in (A121_PEAK_W, P_NOM, P_PK, P_PKHI)) +
  f" | ≤ {A121_EXP[0]*1e3:.2f} / {A121_EXP[1]*1e3:.2f} mJ |")
p("")
p("Window energy with a well-behaved schedule (S-nom, one frame per 200 ms window, 10 ms processing [E]):")
p("")
p("| Burst | RF-on | Window average | vs 0.311 W |")
p("|---|---|---|---|")
for n in (8, 16, 32, 64, 128):
    t = n * T_CHIRP
    pw = (P_NOM * t + P_PROC["BOM-opt 1.8 V IO"] / ETA_TI_BUCK * 10e-3) / 0.2
    p(f"| {n} chirps | {t*1e3:.2f} ms | {pw*1e3:.1f} mW | {'below' if pw <= A121_PEAK_W else 'over'} |")
p("")
p("That average rests on TI firmware and the chirp config; v0.9 proves the line cap without trusting radar firmware.")

# ---------------- 3 ----------------
h("3. Current-limited feed + local reservoir (candidate topology; verdict: unproven)")
p("Topology examined: VBUCK (sensed side of R90) → current limiter → reverse block → reservoir C_R → "
  "TPS628502 1.8 V buck (EN gated) → IWRL6432AOP. Every limiter value below is the datasheet **DC output current limit** "
  "(min/typ/max over temperature). The line-side columns are therefore **DC sensitivities**, not a line-side pass: they do not "
  "bound enable/inrush transients, the limiter's response time, input-side capacitance charging, or dynamic input power. "
  "Startup, dynamic input power and exposure for the actual path are unproven.")
p("")
LIMS = [  # name, min, typ, max (A), source
    ("TPS2553 ILIM tied to IN", 0.050, 0.075, 0.100, "C SLVS841G Electrical Characteristics (row 'ILIM shorted to IN'; outside the 15–232 kΩ recommendation [verify with TI])"),
    ("TPS2553 RILIM 210 kΩ", 0.110, 0.130, 0.150, "C SLVS841G Electrical Characteristics"),
    ("TPS22948 (fixed)", 0.130, 0.240, 0.350, "C SLVSEZ7A ILIM, −40…125 °C"),
]
p("**3a. DC limiter corners → line side (DC max) and reservoir side (DC min): sensitivities**")
p("")
p("| Limiter (DC output current limit) | DC I min / typ / max | DC line power at I max × VBUCK max | REST + that, DC (vs 1.232 W) | DC exposure normal / stuck (vs 7.18 / 19.90 mJ) | Reservoir input at I min × 2.90 V | Source |")
p("|---|---|---|---|---|---|---|")
for nm, lo, ty, hi, src in LIMS:
    pl = hi * V_IN
    p(f"| {nm} | {lo*1e3:.0f} / {ty*1e3:.0f} / {hi*1e3:.0f} mA | {pl:.3f} W | {REST_MAX+pl:.3f} W {'below (DC only)' if REST_MAX+pl <= SET_CONT else 'OVER'} | "
      f"{pl*T_LOWPK*1e3:.2f} / {pl*T_PFB*1e3:.2f} mJ {'below (DC only)' if pl*T_PFB <= A121_EXP[1] else 'OVER'} | {lo*2.90:.3f} W | {src} |")
p("")
p("No catalogue limiter found has a DC limit ≤ 88 mA at its maximum. The best corner found (TPS2553, ILIM to IN) is below the line "
  "set point **as a DC sensitivity only**; it is over the v0.9 0.311 W envelope and the P-RAD4 exposure limits even at DC, so §4.5 "
  "(Q-R9 bulk headroom) and the dropout bound would need re-proof, and the transient behaviour is not analysed.")

I_MIN, I_MAX = 0.050, 0.100
V_R_HI = 3.30           # A: reservoir full (VBUCK min 3.391 − limiter and ideal-diode drop)
V_R_HI_SCH = 3.03       # E: with a Schottky reverse block (≈ 0.35 V at 0.1 A) instead of an ideal diode
V_R_LO = 2.90           # A: TPS628502 VIN min 2.7 V + 0.2 V
DERATE = 0.80 * 0.80    # E: capacitance tolerance −20 % and ageing/temperature −20 %
P_IN_MIN = I_MIN * V_R_LO        # W into the reservoir node, worst
P_PROC_R = P_PROC["BOM-opt 1.8 V IO"] / ETA_TI_BUCK
P_IDLE_R = P_IDLE["BOM-opt 1.8 V IO"] / ETA_TI_BUCK
dv2 = 0.5 * (V_R_HI ** 2 - V_R_LO ** 2)
dv2_s = 0.5 * (V_R_HI_SCH ** 2 - V_R_LO ** 2)
p("")
p(f"**3b. Net energy at the reservoir node** (limiter min {I_MIN*1e3:.0f} mA × {V_R_LO} V = {P_IN_MIN*1e3:.0f} mW in; "
  f"the earlier draft wrongly used I × VBUCK). Usable ½(V_hi² − V_lo²): {dv2:.3f} J/F at {V_R_HI} V (ideal diode), "
  f"{dv2_s:.3f} J/F at {V_R_HI_SCH} V (Schottky); derating ×{DERATE:.2f}.")
p("")
p(f"- Processing ({P_PROC_R*1e3:.0f} mW at the reservoir) vs feed {P_IN_MIN*1e3:.0f} mW: net {(P_IN_MIN-P_PROC_R)*1e3:+.1f} mW. "
  "The reservoir barely recharges while the chip processes; recharge happens in idle/deep sleep.")
p(f"- Idle ({P_IDLE_R*1e3:.1f} mW): net recharge rate {(P_IN_MIN-P_IDLE_R)*1e3:.0f} mW.")
p("")
p("| Burst | Scenario | Burst deficit | C_R needed (ideal diode, derated) | C_R needed (Schottky) | Min burst period: burst + 8 ms proc + recharge |")
p("|---|---|---|---|---|---|")
T_PROC_REF = 8e-3


def burst(n, pr):
    t = n * T_CHIRP
    e_def = max(pr - P_IN_MIN, 0) * t
    e_proc = max(P_PROC_R - P_IN_MIN, 0) * T_PROC_REF
    e_back = max(P_IN_MIN - P_PROC_R, 0) * T_PROC_REF
    e_net = e_def + e_proc - e_back
    t_rec = max(e_net, 0) / (P_IN_MIN - P_IDLE_R)
    return t, e_def + e_proc, e_net, t + T_PROC_REF + t_rec


for n in (4, 8, 14, 16, 32):
    for nm, pr in (("S-nom", P_NOM), ("S-pk-hi", P_PKHI)):
        t, e_c, e_net, per = burst(n, pr)
        p(f"| {n} chirps ({t*1e3:.2f} ms) | {nm} | {e_c*1e3:.3f} mJ | {e_c/(dv2*DERATE)*1e6:.0f} µF | "
          f"{e_c/(dv2_s*DERATE)*1e6:.0f} µF | {per*1e3:.1f} ms |")
C_PICK = 680e-6
p("")
for nm, pr in (("S-nom", P_NOM), ("S-pk", P_PK), ("S-pk-hi", P_PKHI)):
    nmax = int(C_PICK * DERATE * dv2 / ((pr - P_IN_MIN) * T_CHIRP))
    p(f"- 680 µF (ideal-diode block), {nm}: ≤ **{nmax} chirps** per burst.")
t8, e8, _, per8 = burst(8, P_PKHI)
p(f"- The 8-chirp TI PresenceDetect reference burst at S-pk-hi needs {e8/(dv2*DERATE)*1e6:.0f} µF (ideal diode) "
  f"or {e8/(dv2_s*DERATE)*1e6:.0f} µF (Schottky); 680 µF does not cover it.")
t16, e16, _, per16 = burst(16, P_NOM)
p(f"- Schedule check, DARK 4 Hz (250 ms frame), 16 chirps, S-nom: minimum period {per16*1e3:.1f} ms ≤ 250 ms if the 16 chirps "
  f"run as one burst with C_R ≥ {e16/(dv2*DERATE)*1e6:.0f} µF. With 680 µF the burst must be split; each sub-burst then needs "
  "its own recharge period (period ≥ burst + processing + recharge, not the 3 ms of the earlier draft). "
  "Whether the SDK detection chain tolerates split bursts is not shown [verify].")
p("")
p("**3c. Startup, shutdown, reverse feed**")
p("")
t_pre = C_PICK * V_R_HI / I_MIN
e_store = 0.5 * C_PICK * V_R_HI ** 2
e_use = 0.5 * C_PICK * (V_R_HI ** 2 - 2.5 ** 2)
p(f"- Precharge starts after the U115 hold-off releases: {C_PICK*1e6:.0f} µF to {V_R_HI} V at I min {I_MIN*1e3:.0f} mA = "
  f"**{t_pre*1e3:.1f} ms** (typ {C_PICK*V_R_HI/0.075*1e3:.1f} ms). Then QSPI boot ≈ 8 ms [E] and app init. "
  f"CR3-ACK-S {ACK_S:.2f} s = hold-off max {HOLDOFF_MAX} s + 0.20 s ready [A] + one poll has no room: the ACK key would grow by "
  f"≥ {t_pre+8e-3:.3f} s [E].")
p("- Inrush at enable is **not bounded** by this study. The 50–100 mA figure is a DC limit; the limiter's transient response "
  "into an empty reservoir, any capacitance on its input side, and the line-side input power during enable and burst "
  "transitions are unproven and would need datasheet transient data and a bench measurement.")
p(f"- Stored energy after disable: ½CV² = {e_store*1e3:.2f} mJ; {e_use*1e3:.2f} mJ usable down to a 2.5 V buck UVLO [E]. "
  f"That could run the radar in processing for {e_use/P_PROC_R*1e3:.0f} ms after the limiter turns off.")
c_isl = 50e-6
r_dis = T_OFF_HW / (c_isl * math.log(1.8 / 0.1))
p(f"- P-RAD4 needs the island < 0.1 V within 1 ms of enable low. The buck EN must be on the gated signal (U117 path), and the "
  f"1.8 V island (≈ {c_isl*1e6:.0f} µF decoupling [E]) needs a discharge ≤ {r_dis:.1f} Ω (TPS628502 output-discharge "
  "option [verify] or a FET). Otherwise the reservoir keeps the radar alive after the limiter is off.")
p("- Line side vs island side: after disable or AC loss, line-side energy is bounded by the limiter (3a). Energy the radar can "
  f"still use comes from the limiter **plus** up to {e_store*1e3:.2f} mJ in C_R. P-RAD4's 'island energy across R117' must be split "
  "into a line-side limit (limiter) and an island-off timing limit (buck EN + discharge).")
p("- Reverse feed: when VBUCK collapses, a charged C_R back-feeds VBUCK through the TPS2553 until its reverse comparator trips "
  "(VOUT − VIN 95–190 mV, then 3–7 ms to turn off; C SLVS841G Electrical Characteristics). That alters the VBUCK decay that P-BUF5 measures "
  f"(up to {e_store*1e3:.2f} mJ). A separate ideal-diode block (≤ 1 µs [E]) is needed, or Q-R9 re-run with the back-feed.")
p("")
p("**Verdict: unproven** for the analysed IWRL6432AOP route under the v0.9 budget. Startup (inrush), dynamic input power and "
  "exposure for the actual path are unproven; the DC rows in 3a are sensitivities only. A real topology needs: a limiter whose "
  "DC max holds the chosen envelope (none found at 88 mA) and whose transient behaviour is bounded, "
  "re-proof of §4.2/§4.5/dropout at that max, a reservoir sized for the chosen burst at the limiter min, a schedule with "
  "period ≥ burst + processing + recharge that the SDK chain accepts, a revised ACK key, gated buck + island discharge, "
  "reverse blocking, and new P-RAD4/P-BUF5 rows. None of it is bench evidence.")

# ---------------- 4 ----------------
h("4. Average power: profile estimates")
def frame_e(n_chirps, t_proc, t_wake=3e-3, top="BOM-opt 1.8 V IO"):
    """J per frame at the chip: RF + processing + idle overhead around the burst (E)."""
    return P_ACT[top] * n_chirps * T_CHIRP + P_PROC[top] * t_proc + P_IDLE[top] * t_wake


sched = [
    ("Cited point: DS Table 7-13 major motion, 1 Hz, 1TX1RX, 10 chirps (C, 3.3 V power-opt)", None, None, None),
    ("Profile E1: 4 Hz, 16 chirps 3RX, 8 ms processing [E]", 4, 16, 8e-3),
    ("Profile E2: 4 Hz, 32 chirps 3RX, 15 ms processing [E]", 4, 32, 15e-3),
    ("Profile E3 (awake): 1 Hz, 16 chirps 3RX, 8 ms processing [E]", 1, 16, 8e-3),
]
FLASH_SB = 1.8 * 10e-6       # E: QSPI flash standby ≈ 10 µA
STATIC_MAIN = 3.533 * 150e-6  # E: limiter IQ (TPS2553 ≤ 130 µA C) + buck IQ + supervisor + discharge, main board
p("| Schedule | Chip avg | Tab (chip + flash) | At VBUCK (buck η 0.75 + static) | Limit | A121 v0.9 |")
p("|---|---|---|---|---|---|")
for name, f, n, tp in sched:
    chip = P_MAJOR_1HZ if f is None else f * frame_e(n, tp) + P_DSLP
    tab = chip + FLASH_SB
    vb = tab / ETA_TI_BUCK_LL + STATIC_MAIN
    if "awake" in name:
        lim, ref = f"awake {LIM_AWAKE_A*1e3:.1f} mW", f"{A121_AWAKE*1e3:.2f} mW"
    else:
        lim, ref = f"tab {LIM_TAB*1e3:.0f} mW", f"{A121_DARK*1e3:.2f} mW (tab {A121_TAB*1e3:.2f})"
    p(f"| {name} | {chip*1e3:.2f} mW | {tab*1e3:.2f} mW | {vb*1e3:.2f} mW | {lim} | {ref} |")
p("")
p("These are profile estimates, not a like-for-like comparison: neither E1 nor E2 is shown to meet the CR-3 detection "
  "requirements (through-wall home/away, 0.4–1.5 m approach wake) that the A121 v0.9 schedule is sized for.")
p("TIDUFE0A's 3–10 mW (Table 1-1) is a system figure for its own test environment and config, and its §3.4.3 measurement is a "
  "PIR-gated doorbell workload; it is not credited as a cross-check here.")
p(f"Main-board static draw rises to ≈ {STATIC_MAIN*1e3:.2f} mW [E] with the limiter path.")

# ---------------- 5 ----------------
h("5. Aperture: one method for both sensors")
p("Method: cr3_radar.py §6 (finite radiating footprint + −3 dB cone at the window inner face), plus the geometric whole-footprint "
  "clearance per side: θ_side = atan((W/2 ∓ Δ − tol − F/2) / d1 max), the largest angle at which the whole footprint still has a "
  "line of sight through the window. The ± placement tolerance is applied against each side independently (each side at its own "
  "worst corner), not as one signed corner. "
  "Window: contract minimum clear aperture 15.5 (x) × 13.3 (y) mm and the 14.46 mm pocket inside height, centred (+31, −45.1).")
p("")
Z_FACE_IN, Z_BOARD = 27.92, 19.2
MECH, BOW = 0.35, 0.13
XY_TOL = 0.20           # E: placement tolerance applied to both sensors
sensors = {
    # name: (F_x, F_y radiating extent mm, height typ/min/max mm, HPBW x typ/max, HPBW y typ/max (deg), offsets list (dx, dy) mm, tag)
    "A121": (5.2, 5.5, (0.821, 0.771, 0.899), (65.0, 78.0), (53.0, 64.0), [("centred", 0.0, 0.0)],
             "C A121 DS v1.8 (HPBW; one-way vs two-way definition [verify]; package used as footprint, as v0.9)"),
    "IWRL6432AOP": (5.97, 5.88, (1.00, 0.90, 1.10), (75.0, 95.0), (60.0, 90.0),
                    [("short edge at a tab side edge", 1.40, 0.0), ("long edge at the tab tip (y −50.3)", 0.0, 1.70)],
                    "footprint D from Fig. 7-11 dims; HPBW E read by eye from Fig. 7-9/7-10 (57–63 GHz, one-way, "
                    "RX and TX); package height E [verify]"),
}
REQ_AZ = 45.0           # deg, T2 front oblique 45° (P-RAD2)
H_MOUNT, H_TORSO, H_HEAD = 1.52, 1.25, 1.65   # m, A: device centre, adult torso centre, head
req_el_dn = math.degrees(math.atan((H_MOUNT - H_TORSO) / 0.4))
req_el_up = math.degrees(math.atan((H_HEAD - H_MOUNT) / 0.4))
p(f"Angles [A]: azimuth ±{REQ_AZ:.0f}° is a **scenario** for the P-RAD2 T2 oblique trajectory (the fixture sets the real angle); "
  f"elevation −{req_el_dn:.0f}° (torso at 0.4 m, "
  f"device at {H_MOUNT} m, torso {H_TORSO} m) to +{req_el_up:.0f}° (head {H_HEAD} m at 0.4 m); at 1.5 m "
  f"−{math.degrees(math.atan((H_MOUNT-H_TORSO)/1.5)):.0f}°.")
p("")
p("| Sensor | Placement | d1 min / nom / max | HPBW y typ / max (RF, half-angle typ) | Cone y extent at d1 max (HPBW max) | Clip vs 13.3 / 14.46 (worst side) | "
  "Geometric clearance y, down / up (13.3 mm), each side at its own worst corner | Geometric clearance x, side A / side B (15.5 mm), each at its own worst corner | Req. el −/+ | Az scenario |")
p("|---|---|---|---|---|---|---|---|---|---|")
for sn, (fx, fy, hgt, hx, hy, offs, tag) in sensors.items():
    ht, hmin, hmax = hgt
    d1 = Z_FACE_IN - Z_BOARD - ht
    d1_lo = d1 - MECH - BOW - (hmax - ht)
    d1_hi = d1 + MECH + BOW + (ht - hmin)
    for on, dx, dy in offs:
        ext = fy + 2 * d1_hi * math.tan(math.radians(hy[1] / 2))
        clips = []
        for W in (13.3, 14.46):
            clips.append(max(0.0, ext / 2 + abs(dy) + XY_TOL - W / 2))
        def clear(W, F, off, d):
            # Per-side worst case: the ± placement error is applied against each side independently,
            # so side 1 sees (off + tol) and side 2 sees (−off + tol). Not a single signed corner.
            return (math.degrees(math.atan((W / 2 - off - XY_TOL - F / 2) / d)),
                    math.degrees(math.atan((W / 2 + off - XY_TOL - F / 2) / d)))
        cy = clear(13.3, fy, dy, d1_hi)
        cx = clear(15.5, fx, dx, d1_hi)
        p(f"| {sn} | {on} (Δ {dx:.2f}, {dy:.2f} ± {XY_TOL} per side) | {d1_lo:.2f} / {d1:.2f} / {d1_hi:.2f} mm | {hy[0]:.0f}° / {hy[1]:.0f}° (±{hy[0]/2:.1f}°) | "
          f"{ext:.1f} mm | {clips[0]:.2f} / {clips[1]:.2f} mm | {cy[0]:.0f}° / {cy[1]:.0f}° | {cx[0]:.0f}° / {cx[1]:.0f}° | −{req_el_dn:.0f}° / +{req_el_up:.0f}° | ±{REQ_AZ:.0f}° [A] |")
p("")
for sn, v in sensors.items():
    p(f"- {sn}: {v[6]}.")
p("- **Geometric clearance is not RF gain.** The clear half-angle is the largest angle at which the whole footprint has an "
  "unobstructed line of sight through the window. Beyond it, only some rays from part of the footprint clip at the window edge; "
  "it does not mean the signal lies outside the HPBW, and inside it does not guarantee gain. RF gain at any angle is set by the "
  "antenna pattern (HPBW column) together with the radome and edge diffraction, and must be measured.")
p("- Neither sensor has the 45° azimuth scenario or the −34° near-field elevation inside its whole-footprint clear angle, so "
  "partial clipping is possible there for both. The 45° line of sight is a scenario [A]: P-RAD2 specifies an oblique trajectory, "
  "not a fixed angle, unless the fixture establishes one. Loss, angle accuracy and front/back at those angles need the W1F coupon "
  "and assembly measurements (P-RAD1/P-RAD2) for whichever sensor is used.")
p("- The earlier draft compared TI's ±70° detection FoV with the A121 HPBW and treated the A121 as a point source; both errors "
  "are withdrawn. Read from the plots, the TI one-way element HPBW (≈ 60–90° [E]) is wider than the A121's (53/64° C), so more "
  "of its −3 dB cone meets the window edge (clip column). On geometric clearance, each side at its own worst corner: the "
  "centred A121 is symmetric (24°/24° y, 30°/30° x); the TI short-edge placement matches it in y but loses ≈ 9° on one x side; "
  "the long-edge placement loses ≈ 12° on the down side. That is a moderate, placement-dependent geometric penalty and a bench "
  "question, not a deciding reason.")

# ---------------- 6 ----------------
h("6. IWRL6432WMOD screen (certified module; SWRS350B Dec 2025 rev Sep 2026)")
WM = dict(L=31.0, W=15.5, H=3.8, vcc=(3.135, 3.465), i_vcc=1.000, i_vio=0.090,
          p_4m1hz=8.70e-3, p_11m4hz=36.10e-3, p_15m5hz=54.46e-3)
p("| Item | WMOD | Our constraint | Result |")
p("|---|---|---|---|")
p(f"| Size | {WM['L']} × {WM['W']} × {WM['H']} mm max (C §9) | tab 12 × 10.5 mm, tab-back ≤ 0.6 mm; pocket 14.46 mm high, aperture ≥ 15.5 × 13.3 | "
  "does not fit the tab or the pocket; needs its own chin location and a larger window [mechanical] |")
p(f"| Supply | VCC/VIO {WM['vcc'][0]}–{WM['vcc'][1]} V (C §5 ROC) | VBUCK {V_BUCK_MIN}–{V_IN} V | "
  f"VBUCK max exceeds {WM['vcc'][1]} V; an LDO would need ≤ {(V_BUCK_MIN-3.3)*1e3:.0f} mV dropout at ~1 A: needs its own 3.3 V converter [E] |")
pk = (WM['i_vcc'] + WM['i_vio']) * 3.3
pkhi = (WM['i_vcc'] + WM['i_vio']) * WM['vcc'][1]
p(f"| Peak | VCC {WM['i_vcc']*1e3:.0f} mA + VIO {WM['i_vio']*1e3:.0f} mA max (C Table 5-2) | island allowance {SET_CONT-REST_MAX:.3f} W | "
  f"{pk:.2f} W at 3.3 V, {pkhi:.2f} W at {WM['vcc'][1]} V (D): same limiter/reservoir problem as §3, unproven |")
p(f"| Average | 4 m 1 Hz {WM['p_4m1hz']*1e3:.2f} mW; 11 m 4 Hz {WM['p_11m4hz']*1e3:.2f} mW; 15 m 5 Hz {WM['p_15m5hz']*1e3:.2f} mW (C Table 5-1, typ, 25 °C, indoor) | "
  f"DARK headroom {LIM_DARK*1e3:.0f} mW (average); heat source near the chin sensor | these typical **averages** fit the average DARK headroom only; "
  "the hardware-only peak bound is not met (Peak row); the 11 m 4 Hz profile is "
  f"{WM['p_11m4hz']/A121_DARK:.1f}× the A121 DARK bound and its heat location needs a thermal check [E] |")
p("| Host interface | SPI (host is controller, mmWaveULink) + SPI_BUSY + WAKE_UP + nRESET + PRESENCE; all IO except nRESET non-fail-safe (C §5.11, §6.3.1) | "
  "S31 has 0 spare GPIO; one 74HC165 bit (RADAR_WAKE) | Autonomous mode: 1 GPIO (PRESENCE) + reset, one fixed config → one output only; "
  "we need two (home/away, wake). Secondary mode: ≥ 8 signals → needs an I²C-to-SPI bridge + GPIO [E] and isolation on non-fail-safe IO |")
p("| Firmware | TI pre-programmed presence firmware; mode fixed at load (C §6.3.1.2, §6.3.2) | — | no companion MCU; host library port to ESP-IDF [E] |")
p("| FCC | single-modular grant, FCC ID 2AXJSIWRL6432BAFCLI; MPE statement 20 cm; 'must not be collocated or operate with any other antenna or transmitter' (C §7.1) | "
  "wall thermostat touched at < 20 cm; S31 has 2.4 GHz radios | grant conditions not met as-is → host needs a TCB/lab determination (permissive change or new filing) [verify] |")
p("| ISED (Canada) | none listed (C Table 7-1: FCC, ETSI/CE, MIC) | Sun Peaks site is in Canada | separate ISED certification needed [verify] |")
p("| RF | EIRP 19 dBm max (FCC); antenna 4.4 dBi typ; FoV ±60°; 15 m boresight, 7–9 m at ±60° (C §5.7, §8.2); "
  "band 57.1–59.3 GHz in §5.7 vs 57–61.5 GHz on the product page | — | band statement inconsistent [verify] |")
p("| Price / stock (ti.com 2026-12-13) | IWRL6432BAFCLIMBBR $18.24 (1–99), $15.93 (100–249), $12.29 (250–999), $10.99 (1k); "
  "ACTIVE, out of stock, sample limit | — | BP-IWRL6432WMOD EVM $163.90, in stock |")
p("")
p("Screen result: the module removes RF layout and most §15.255 test effort for its own grant conditions, but on this host it does "
  "not fit the chin, needs a new 3.3 V rail, carries the same peak-power problem, needs ≥ 8 host signals for two outputs, and its "
  "FCC grant conditions (20 cm, no collocation) and missing ISED listing mean the host still needs a regulatory determination.")

# ---------------- 7 ----------------
h("7. Island parts-and-fees subtotals (not CR-3 totals)")
remove = [  # (part, qty1, qty10, qty100, tag)
    ("A121-001-T&R", 15.66, 11.66, 9.70, "C (cr3 §5)"),
    ("STM32L431CBU6", 6.37, 5.16, 4.21, "C (cr3 §5)"),
    ("TLV75518P LDO", 0.45, 0.35, 0.29, "C 0.29@100; 1/10 E"),
    ("24 MHz crystal (Y110)", 0.55, 0.45, 0.381, "C 0.381@100; 1/10 E"),
]
add_aop = [
    ("IWRL6432BRQGAMYR (AoP)", 20.44, 20.44, 18.53, "C Digi-Key 2026-12-12 (fa07e48); qty 10 = qty 1 [E]"),
    ("QSPI flash 16 Mbit 1.8 V (SPRACH9 list)", 0.60, 0.50, 0.40, "E"),
    ("40 MHz crystal 2016", 0.55, 0.45, 0.35, "E"),
    ("TPS628502 1.8 V buck + inductor", 1.30, 1.05, 0.85, "E"),
    ("TPS2553 limiter + resistor", 0.80, 0.65, 0.50, "E"),
    ("Ideal-diode reverse block (LM66100 class)", 0.45, 0.35, 0.25, "E"),
    ("680 µF 6.3 V polymer reservoir", 1.10, 0.90, 0.70, "E"),
    ("Island discharge FET", 0.10, 0.08, 0.05, "E"),
    ("Extra decoupling", 0.30, 0.25, 0.15, "E"),
    ("1.8 V supervisor for NRESET", 0.40, 0.30, 0.25, "E"),
]
add_wm = [
    ("IWRL6432BAFCLIMBBR (WMOD)", 18.24, 18.24, 15.93, "C ti.com 2026-12-13"),
    ("3.3 V converter for the module (buck-boost class) + L", 1.60, 1.30, 1.05, "E"),
    ("Limiter + ideal diode + reservoir (as AoP)", 2.35, 1.90, 1.45, "E"),
    ("I²C-to-SPI bridge with GPIO (SC18IS606 class)", 1.50, 1.20, 0.95, "E"),
    ("Isolation buffer for non-fail-safe SPI/GPIO", 0.30, 0.25, 0.15, "E"),
]
QTY = (1, 10, 100)
FEE = 3.0   # E: $ per unique extended part per order


def subtotal(add, label):
    tot = {q: 0.0 for q in QTY}
    p(f"**{label}**")
    p("")
    p("| Part | qty 1 | qty 10 | qty 100 | Source |")
    p("|---|---|---|---|---|")
    for nm, a, b, c, src in remove:
        for q, v in zip(QTY, (a, b, c)):
            tot[q] -= v
        p(f"| − {nm} | −{a:.2f} | −{b:.2f} | −{c:.2f} | {src} |")
    for nm, a, b, c, src in add:
        for q, v in zip(QTY, (a, b, c)):
            tot[q] += v
        p(f"| + {nm} | +{a:.2f} | +{b:.2f} | +{c:.2f} | {src} |")
    n_u = len(add) - len(remove)
    fee = {1: FEE * n_u / 2, 10: FEE * n_u / 10, 100: FEE * n_u / 100}
    for q in QTY:
        tot[q] += fee[q]
    p(f"| Extended-part fees, {n_u:+d} unique × ${FEE:.0f}/order [E] | {fee[1]:+.2f} | {fee[10]:+.2f} | {fee[100]:+.2f} | E |")
    p(f"| **Parts-and-fees subtotal vs the A121 island** | **{tot[1]:+.2f}** | **{tot[10]:+.2f}** | **{tot[100]:+.2f}** | not the frozen estimator |")
    p("")
    return tot


t_aop = subtotal(add_aop, "7a. IWRL6432AOP island")
t_wm = subtotal(add_wm, "7b. IWRL6432WMOD")
rm100 = sum(r[3] for r in remove)
rm100_3 = sum(r[3] for r in remove[:3])
p(f"- Chip-only line, qty 100: AoP $18.53 vs the four removed parts ${rm100:.2f} = **{18.53-rm100:+.2f}**; vs the three without Y110 "
  f"${rm100_3:.2f} = {18.53-rm100_3:+.2f}. At ti.com's list ($25.43 at 100–249, 2026-12-13) the AoP line is {25.43-rm100:+.2f}.")
p("- These subtotals are not comparable with the CR-3 delta (+$6.35 at qty 100, frozen estimator `hardware/bom/tools/bom_totals.py`, "
  "which includes PCB, assembly and fees on a different basis). A TI CR-3 total needs the same estimator run.")

print("\n".join(out))
