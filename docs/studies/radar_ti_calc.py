#!/usr/bin/env python3
"""Study (issue #8, CR-3): Acconeer A121 (applied contract v0.9) vs TI IWRL6432AOP.

Paper study for docs/studies/radar-a121-vs-ti.md. Nothing here changes the contract.
Tags: C = cited (source in the comment), E = estimate, A = assumption.

Sections:
1. TI peak power at the chip rails and at VBUCK, per supply topology.
2. Unlimited TI feed: what it does to the v0.9 non-throttled bound, VBUCK buck current and AC-fail exposure.
3. Limited TI feed (88 mA = the A121 envelope): local reservoir for one chirp burst, recharge time.
4. Average power: presence schedules at the chip, at VBUCK, and on the tab.
5. Aperture: beam cone vs the 14.46 mm chin pocket.
6. Cost: island parts delta vs the A121 island, qty 1 / 10 / 100.
Run: python3 radar_ti_calc.py > radar_ti_calc.out.md
"""
import math

# ---------- contract v0.9 / cr3_radar.py constants (C: hardware/power/cr3_radar.py at 733e0c9) ----------
V_IN = 3.533            # V, VBUCK max (island input power = I x V_IN)
V_BUCK_MIN = 3.391      # V, VBUCK min
REST_MAX = 0.855        # W, REST max
SET_CONT = 1.232        # W, contingency set point
A121_PEAK_MA = 88.0     # mA, A121 island peak (A121 78.1 + STM32 9.6 + 0.3)
A121_PEAK_W = A121_PEAK_MA * 1e-3 * V_IN
LIM_TAB = 10e-3         # W, tab cap (Q-R3)
LIM_AWAKE_A = 5.2e-3    # W, awake budget design point A
LIM_DARK = 0.366        # W, dark headroom with the charger at max
A121_DARK = 17.18e-3    # W, v0.9 DARK island power at VBUCK
A121_AWAKE = 2.96e-3    # W, v0.9 AWAKE
A121_TAB = 8.57e-3      # W, v0.9 DARK tab
T_LOWPK, T_PFB = 23.1e-3, 64e-3   # s, radar exposure windows used in cr3 §4.5 (incl. off allowance)
A121_EXP = (7.18e-3, 19.90e-3)    # J, v0.9 radar pre-off exposure normal / ACS stuck
P_BUCK_OUT_V09 = 3.886  # W, coincident VBUCK draw in the AC-fail model, radar 0.311 W included
ETA_LMR = 0.80          # LMR38020 efficiency in envelope.py (E)
I_LMR_RATED = 2.0       # A, LMR38020 rated output current (SNVSC40E title)
CR3_DELTA = {1: 27.61, 10: 6.21, 100: 6.35}   # $/unit, v0.9 all-in delta vs a171309 (cr3-radar.md §5)

# ---------- IWRL6432AOP (C: SWRS323B Apr 2024 rev Aug 2025, §7.x tables) ----------
P_ACT = {"BOM-opt 1.8 V IO": 1.064, "Power-opt 1.8 V IO": 0.803}      # W, Active 1TX3RX (Table 7-11/12)
P_PROC = {"BOM-opt 1.8 V IO": 0.120, "Power-opt 1.8 V IO": 0.080}     # W, Processing
P_IDLE = {"BOM-opt 1.8 V IO": 0.0186, "Power-opt 1.8 V IO": 0.0109}   # W, Idle
P_DSLP = 0.48e-3        # W, deep sleep with 114 KB retained
# Max peak per rail (Table 7-14): BOM-opt 1.8 V IO: 1.8 V 1450 mA; Power-opt 1.8 V IO: 1.2 V 1100 mA + 1.8 V 360 mA
P_PEAK_MAX = {"BOM-opt 1.8 V IO": 1.450 * 1.89, "Power-opt 1.8 V IO": 1.100 * 1.26 + 0.360 * 1.89}
P_MAJOR_1HZ = 1.2e-3    # W, presence major motion 1 Hz, 1TX1RX, 10 chirps, deep sleep (Table 7-13, 3.3 V power-opt)
ETA_TI_BUCK = 0.85      # TPS628502 1.8 V buck at 0.3-1 A from 3.4 V (E; SLUSDT7 curves not digitised)
ETA_TI_BUCK_LL = 0.75   # same buck in PFM at < 5 mA average (E)

# ---------- TI reference design cross-checks (C) ----------
TIDA010967_RANGE = (3.0e-3, 10.0e-3)   # W, "system power 3.0-10.0 mW average" (TIDUFE0A Table 1-1)
TIDA010967_PEAK_5V = 0.300             # A at 5 V input (TIDUFE0A Table 2-1)

out = []
p = out.append


def h(t):
    p("")
    p(f"## {t}")
    p("")


p("# radar_ti_calc.py output")
p("")
p("A121 (applied v0.9) vs TI IWRL6432AOP. C = cited, E = estimate, A = assumption.")

# ---------------- 1 ----------------
h("1. TI peak power (chip rails and VBUCK)")
p("| Topology | Active 1TX3RX typ at rails | Max peak at rails (Table 7-14) | Typ at VBUCK (/η 0.85) | Max at VBUCK | × A121 0.311 W (typ / max) |")
p("|---|---|---|---|---|---|")
for k in P_ACT:
    tv, mv = P_ACT[k] / ETA_TI_BUCK, P_PEAK_MAX[k] / ETA_TI_BUCK
    p(f"| {k} | {P_ACT[k]:.3f} W | {P_PEAK_MAX[k]:.3f} W | {tv:.3f} W ({tv / V_BUCK_MIN * 1e3:.0f} mA) | "
      f"{mv:.3f} W ({mv / V_BUCK_MIN * 1e3:.0f} mA) | {tv / A121_PEAK_W:.1f}× / {mv / A121_PEAK_W:.1f}× |")
p("")
p(f"A121 island peak: {A121_PEAK_MA:.1f} mA × {V_IN} V = {A121_PEAK_W:.3f} W (cr3-radar.md §4.2).")
p(f"Cross-check: TIDA-010967 (BOM-opt, 1.8 V LDO from 3.3 V) quotes {TIDA010967_PEAK_5V*1e3:.0f} mA peak at 5 V = "
  f"{TIDA010967_PEAK_5V*5:.2f} W at its USB input (C, TIDUFE0A Table 2-1).")

# ---------------- 2 ----------------
h("2. Unlimited TI feed against the v0.9 bounds")
k = "BOM-opt 1.8 V IO"
p_typ, p_max = P_ACT[k] / ETA_TI_BUCK, P_PEAK_MAX[k] / ETA_TI_BUCK
p("v0.9 proves the line cap with a **schedule-independent, hardware-only** bound: REST max + radar peak ≤ set point.")
p("")
p("| Check | A121 (v0.9) | TI typ | TI max | Limit |")
p("|---|---|---|---|---|")
p(f"| REST max + radar peak | {REST_MAX + A121_PEAK_W:.3f} W | {REST_MAX + p_typ:.3f} W | {REST_MAX + p_max:.3f} W | ≤ {SET_CONT} W |")
i_v09 = P_BUCK_OUT_V09 / V_BUCK_MIN
i_ti_typ = (P_BUCK_OUT_V09 - A121_PEAK_W + p_typ) / V_BUCK_MIN
i_ti_max = (P_BUCK_OUT_V09 - A121_PEAK_W + p_max) / V_BUCK_MIN
p(f"| LMR38020 output current at full coincident draw (VBUCK min) | {i_v09:.3f} A | {i_ti_typ:.3f} A | {i_ti_max:.3f} A | ≤ {I_LMR_RATED} A rated |")
p(f"| Bulk decay power in the AC-fail model (η 0.80) | {P_BUCK_OUT_V09/ETA_LMR:.3f} W | "
  f"{(P_BUCK_OUT_V09 - A121_PEAK_W + p_typ)/ETA_LMR:.3f} W | {(P_BUCK_OUT_V09 - A121_PEAK_W + p_max)/ETA_LMR:.3f} W | v0.9 used 4.857 W |")
p(f"| Radar exposure, normal / ACS stuck (peak × window) | {A121_EXP[0]*1e3:.2f} / {A121_EXP[1]*1e3:.2f} mJ | "
  f"{p_typ*T_LOWPK*1e3:.1f} / {p_typ*T_PFB*1e3:.1f} mJ | {p_max*T_LOWPK*1e3:.1f} / {p_max*T_PFB*1e3:.1f} mJ | v0.9 values |")
p("")
p("A schedule-dependent bound would fit (window energy below), but it rests on TI firmware and the chirp config, "
  "not hardware. A stuck or mis-configured chirp loop draws the full active power continuously.")
p("")
p("Schedule-dependent 200 ms window energy (one frame per window at ≤ 5 Hz):")
p("")
p("| Burst | RF-on | RF energy at VBUCK (typ) | + processing 10 ms [E] | Window average | vs 0.311 W |")
p("|---|---|---|---|---|---|")
T_CHIRP = 40e-6   # s, chirp period incl. idle for a 128-sample 5 MSps chirp (E; TIDA-010967 PresenceDetect cfg ≈ 37 µs)
for n in (8, 16, 32, 64, 128):
    t = n * T_CHIRP
    e_rf = p_typ * t
    e_pr = P_PROC[k] / ETA_TI_BUCK * 10e-3
    pw = (e_rf + e_pr) / 0.2
    p(f"| {n} chirps | {t*1e3:.2f} ms | {e_rf*1e3:.2f} mJ | {(e_rf+e_pr)*1e3:.2f} mJ | {pw*1e3:.1f} mW | {'ok' if pw <= A121_PEAK_W else 'over'} |")

# ---------------- 3 ----------------
h("3. Limited feed at 88 mA (keeps every v0.9 power bound) + local reservoir")
I_LIM = A121_PEAK_MA * 1e-3
P_LIM = I_LIM * V_BUCK_MIN          # W available at the reservoir node at worst VBUCK
V_R_HI = V_BUCK_MIN - I_LIM * 1.0   # V, reservoir full: VBUCK min less 1 ohm limiter/sense drop (E)
V_R_LO = 2.90                       # V, lowest reservoir voltage: TPS628502 VIN min 2.7 V + 0.2 V margin (A)
DERATE = 0.80 * 0.80                # capacitance tolerance -20 % and ageing/temperature -20 % (E)
p(f"Limiter {I_LIM*1e3:.0f} mA (same 0.311 W envelope as the A121 island, so §4.2–§4.5 hold unchanged).")
p(f"Reservoir after the limiter swings {V_R_HI:.2f} V → {V_R_LO:.2f} V (TPS628502 VIN min 2.7 V). "
  f"Usable ½C(V1²−V2²) per µF: {0.5*(V_R_HI**2 - V_R_LO**2):.3f} µJ. Derating ×{DERATE:.2f}.")
p("")
p("| Burst | RF-on | Cap supplies (typ) | C min typ | Cap supplies (max peak) | C min max | Nominal to fit max (derated) | Recharge of the max-peak energy at 88 mA |")
p("|---|---|---|---|---|---|---|---|")
dv2 = 0.5 * (V_R_HI ** 2 - V_R_LO ** 2)
for n in (8, 16, 32, 64, 128):
    t = n * T_CHIRP
    e_t = max(p_typ - P_LIM, 0) * t
    e_m = max(p_max - P_LIM, 0) * t
    c_t, c_m = e_t / dv2, e_m / dv2
    t_rec = e_m / (P_LIM - P_PROC[k] / ETA_TI_BUCK)
    p(f"| {n} chirps | {t*1e3:.2f} ms | {e_t*1e3:.2f} mJ | {c_t*1e6:.0f} µF | {e_m*1e3:.2f} mJ | {c_m*1e6:.0f} µF | "
      f"{c_m/DERATE*1e6:.0f} µF | {t_rec*1e3:.1f} ms |")
p("")
p("Recharge assumes processing (0.141 W at VBUCK) runs during the recharge; frames ≥ 250 ms apart recharge fully.")
C_PICK = 680e-6
n_max = int((C_PICK * DERATE * dv2) / (max(p_max - P_LIM, 0) * T_CHIRP))
n_max_typ = int((C_PICK * DERATE * dv2) / (max(p_typ - P_LIM, 0) * T_CHIRP))
p(f"With a 680 µF (nominal) reservoir: ≤ {n_max} chirps per burst at the max peak, ≤ {n_max_typ} at typ. "
  "A longer burst sags the reservoir to the buck UVLO and resets the radar; it cannot load the line.")
t_rec_typ = (n_max_typ * T_CHIRP * max(p_typ - P_LIM, 0)) / (P_LIM - P_PROC[k] / ETA_TI_BUCK)
p(f"More chirps per frame: split them into bursts of ≤ {n_max_typ} chirps with burst periodicity ≥ {t_rec_typ*1e3:.0f} ms "
  "(frameCfg burst period) so the reservoir recharges between bursts [E; Doppler across bursts to be checked in the SDK chain].")
p(f"Reservoir first charge at enable: {C_PICK*V_R_HI/I_LIM*1e3:.1f} ms at {I_LIM*1e3:.0f} mA (inside the 1.24 s hold-off sequence; "
  "the TI must not start until it is full: NRESET from a supervisor on the reservoir or the buck PG).")

# ---------------- 4 ----------------
h("4. Average power (presence modes)")
# Frame energy model at the chip (E), BOM-optimised topology
def frame_e(n_chirps, t_proc, t_wake=3e-3, top="BOM-opt 1.8 V IO"):
    """J per frame at the chip: RF + processing + idle overhead around the burst (deep-sleep exit/entry)."""
    return P_ACT[top] * n_chirps * T_CHIRP + P_PROC[top] * t_proc + P_IDLE[top] * t_wake


sched = [
    ("TI DS Table 7-13: major motion, 1 Hz, 1TX1RX, 10 chirps (C, 3.3 V power-opt)", None, None, None),
    ("DARK-equivalent: 4 Hz, 16 chirps 3RX, 8 ms processing (major + minor motion, one config) [E]", 4, 16, 8e-3),
    ("DARK heavy: 4 Hz, 32 chirps 3RX, 15 ms processing (minor motion with longer accumulation) [E]", 4, 32, 15e-3),
    ("AWAKE: 1 Hz, 16 chirps 3RX, 8 ms processing [E]", 1, 16, 8e-3),
]
FLASH_SB = 1.8 * 10e-6    # W, QSPI flash standby, MX25U1633F class ≈ 10 µA (E)
XTAL = 0.0                # crystal oscillator power is inside the chip tables
STATIC_MAIN = 3.533 * 30e-6  # W, limiter + buck IQ + supervisor + TCA9803 + LVC on the main board (E)
p("| Schedule | Chip avg | + flash standby | Tab (chip + flash) | At VBUCK (buck η LL 0.75 + static) | Limit | A121 v0.9 |")
p("|---|---|---|---|---|---|---|")
rows = {}
for name, f, n, tp in sched:
    if f is None:
        chip = P_MAJOR_1HZ
    else:
        chip = f * frame_e(n, tp) + P_DSLP
    tab = chip + FLASH_SB
    vb = tab / ETA_TI_BUCK_LL + STATIC_MAIN
    rows[name] = (chip, tab, vb)
    if name.startswith("AWAKE"):
        lim, ref = f"awake {LIM_AWAKE_A*1e3:.1f} mW", f"{A121_AWAKE*1e3:.2f} mW"
    else:
        lim, ref = f"tab {LIM_TAB*1e3:.0f} mW / dark {LIM_DARK*1e3:.0f} mW", f"{A121_DARK*1e3:.2f} mW (tab {A121_TAB*1e3:.2f})"
    p(f"| {name} | {chip*1e3:.2f} mW | {FLASH_SB*1e3:.3f} mW | {tab*1e3:.2f} mW | {vb*1e3:.2f} mW | {lim} | {ref} |")
p("")
p(f"Cross-check: TIDA-010967 system {TIDA010967_RANGE[0]*1e3:.1f}–{TIDA010967_RANGE[1]*1e3:.1f} mW average with the "
  "PresenceDetect config at 4 Hz, 3RX, minorStateCfg (C, TIDUFE0A Table 1-1 and §2.x cfg). The DARK-equivalent rows sit inside it.")
p("Tab heat: the whole TI chip is on the tab (no off-tab companion to move), so tab power = chip + flash. "
  "The 10 mW cap holds for the DARK-equivalent schedule; the heavy schedule and TI's own 10 mW upper figure leave no margin.")

# ---------------- 5 ----------------
h("5. Aperture: beam cone vs the chin pocket (inside height 14.46 mm)")
D1 = 7.90e-3
H_POCKET = 14.46e-3
p("| Beam (full angle, E-plane) | Cone height at d1 7.90 mm | Fits 14.46 mm? | Largest d1 that fits |")
p("|---|---|---|---|")
for name, ang in (("A121 HPBW 53° typ (C)", 53), ("A121 64° max (C)", 64), ("AoP 80° [E]", 80),
                  ("AoP 100° [E]", 100), ("TI FoV ±70° = 140° (C, TIDA-010967)", 140)):
    hh = 2 * D1 * math.tan(math.radians(ang / 2))
    dmax = (H_POCKET / 2) / math.tan(math.radians(ang / 2))
    p(f"| {name} | {hh*1e3:.1f} mm | {'yes' if hh <= H_POCKET else 'clips'} | {dmax*1e3:.2f} mm |")
p("")
p("The AoP's per-element pattern is only in SWRS323B Fig. 7-9/7-10 (plots, not extracted). TI sells it for a ±70° field of view, "
  "so the W1F pocket clips it unless d1 drops to ≈ 2.5–3 mm (λ0/2 at 60 GHz is 2.50 mm), i.e. the tab rises ≈ 5 mm "
  "toward the window or the pocket grows.")

# ---------------- 6 ----------------
h("6. Island cost delta (parts only), TI vs the A121 island")
# price snapshots: C = dated distributor snapshot in the original study (fa07e48, 2026-12-12) or cr3-radar.md §5; E = estimate
remove = [  # (part, qty1, qty10, qty100, tag)
    ("A121-001-T&R", 15.66, 11.66, 9.70, "C Mouser (cr3 §5)"),
    ("STM32L431CBU6", 6.37, 5.16, 4.21, "C (cr3 §5)"),
    ("TLV75518P LDO", 0.45, 0.35, 0.29, "C 0.29@100 (cr3 §5); 1/10 E"),
    ("24 MHz crystal (Y110)", 0.55, 0.45, 0.381, "C 0.381@100; 1/10 E"),
]
add = [
    ("IWRL6432BRQGAMYR (AoP)", 20.44, 20.44, 18.53, "C Digi-Key 2026-12-12 (fa07e48); qty 10 = qty 1 price [E]"),
    ("QSPI flash 16 Mbit 1.8 V (MX25U1633F class, SPRACH9 list)", 0.60, 0.50, 0.40, "E"),
    ("40 MHz crystal 2016", 0.55, 0.45, 0.35, "E"),
    ("TPS628502 1.8 V buck + 0.47 µH inductor", 1.30, 1.05, 0.85, "E"),
    ("88 mA current limiter (TPS2553-class / TPS22948) + set resistor", 0.80, 0.65, 0.50, "E"),
    ("680 µF 6.3 V polymer reservoir (main board)", 1.10, 0.90, 0.70, "E"),
    ("Extra decoupling (3 × 10 µF + 2.2 µF + 4.7 µF, 0402/0603)", 0.30, 0.25, 0.15, "E"),
    ("1.8 V supervisor for NRESET (TPS3839-class)", 0.40, 0.30, 0.25, "E"),
]
QTY = (1, 10, 100)
p("| Part | qty 1 | qty 10 | qty 100 | Source |")
p("|---|---|---|---|---|")
tot = {q: 0.0 for q in QTY}
for nm, a, b, c, src in remove:
    for q, v in zip(QTY, (a, b, c)):
        tot[q] -= v
    p(f"| − {nm} | −{a:.2f} | −{b:.2f} | −{c:.2f} | {src} |")
for nm, a, b, c, src in add:
    for q, v in zip(QTY, (a, b, c)):
        tot[q] += v
    p(f"| + {nm} | +{a:.2f} | +{b:.2f} | +{c:.2f} | {src} |")
# extended-part fee effect: -4 unique + 8 unique = +4 unique extended parts (E: $3 per unique extended part per order)
FEE = 3.0
n_uniq = len(add) - len(remove)
fee = {1: FEE * n_uniq / 2, 10: FEE * n_uniq / 10, 100: FEE * n_uniq / 100}  # qty 1 builds the 2-board minimum
p(f"| Extended-part fees: +{n_uniq} unique parts × ${FEE:.0f}/order [E] | +{fee[1]:.2f} | +{fee[10]:.2f} | +{fee[100]:.2f} | E (qty 1 = 2-board minimum) |")
for q in QTY:
    tot[q] += fee[q]
p(f"| **TI − A121 island** | **{tot[1]:+.2f}** | **{tot[10]:+.2f}** | **{tot[100]:+.2f}** | |")
p(f"| CR-3 v0.9 delta vs a171309 (C, cr3-radar.md §5) | +{CR3_DELTA[1]:.2f} | +{CR3_DELTA[10]:.2f} | +{CR3_DELTA[100]:.2f} | frozen estimator |")
p(f"| **CR-3 delta if TI** | **{CR3_DELTA[1]+tot[1]:+.2f}** | **{CR3_DELTA[10]+tot[10]:+.2f}** | **{CR3_DELTA[100]+tot[100]:+.2f}** | E |")
p("")
p("Unchanged in both: TCA9803, LVC1T45, TPS3808, LVC1G11, LVC1G74, absorber, MISC30 passives (TI needs more, counted above).")
p("Note: the brief's '+$6.21 at qty 100' is the qty-10 figure; v0.9's qty-100 delta is +$6.35.")

print("\n".join(out))
