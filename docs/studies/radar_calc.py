#!/usr/bin/env python3
"""Radar feasibility study (issue #7): power fit and radome transmission.

Paper study only. Inputs are datasheet figures (tagged C = cited) or
estimates (tagged E). Budget numbers come from the Gate 2a documents on
origin/hw/g2a-parts @ f62f5a9 (parts-selection v0.9l §18.1/§18.10,
energy-buffer v0.6 §3-§5, interface-contract v0.8l §11b).

Run:  docker run --rm -v "$PWD":/w -w /w python:3.12-slim \
          python docs/studies/radar_calc.py > docs/studies/radar_calc.out.md
Standard library only.
"""

import cmath
import math

# ---------------------------------------------------------------------------
# 1. Budget (rail = VBUCK watts, the quantity the throttle caps)
# ---------------------------------------------------------------------------
SET_POINT_W = 1.30          # L1, parts-selection §18.1 (C)
SET_POINT_CONT_W = 1.232    # L1-C contingency (C)
REST_DARK_W = 0.357         # energy-buffer §4 (C)
REST_AWAKE_W = 0.679        # (C)
REST_MAX_W = 0.855          # awake + hold-up recharge (C)
A_MARGIN_J = 1.6            # L5-A: 310 s at 1.30 W with +1.6 J (C)
A_SESSION_S = 310.0         # (C)
CHG_I_MAX_A = 0.165         # BQ25173 I_CHG max (C, energy-buffer §2.1)
VBUCK_V = 3.50              # power-architecture §(BUCK 3.50 V) (C)
FIRST_SEC_MARGIN_VA = 16.0 - 15.84  # §18.10 normal cold start (C)
K_VA_PER_RAIL_W = 3.25 / SET_POINT_W  # linearised at the cap point (E)
L5_TX_I_A = 0.289           # BLE row current in the L5 margin case (C)
L5_MARGIN_FRAC = 0.036      # no-shed margin 3.6 % (C, §19 / round3)

A_BUDGET_W = A_MARGIN_J / A_SESSION_S                # extra awake load that eats +1.6 J
REST_HEADROOM_W = SET_POINT_W - REST_MAX_W           # before REST alone exceeds the cap
REST_HEADROOM_CONT_W = SET_POINT_CONT_W - REST_MAX_W
DARK_CHG_W = CHG_I_MAX_A * VBUCK_V                   # (E) charger draw at VBUCK
DARK_HEADROOM_W = SET_POINT_W - REST_DARK_W - DARK_CHG_W
FIRST_SEC_W = FIRST_SEC_MARGIN_VA / K_VA_PER_RAIL_W  # rail W that eats the 1 % margin
L5_PEAK_A = L5_TX_I_A * L5_MARGIN_FRAC               # extra peak current that eats the margin

ETA_BOOST_5V = 0.85   # 3.3 -> 5 V boost for the 5 V modules (E)
ETA_DCDC = 0.85       # IWRL6432 power-optimised rails from bucks (E)


def rail_from_ldo(i_ma):
    """Part fed through an LDO from V_SYS: VBUCK power = I x VBUCK (TPS61094 in bypass)."""
    return i_ma / 1000.0 * VBUCK_V


def rail_from_5v(i_ma):
    return i_ma / 1000.0 * 5.0 / ETA_BOOST_5V


def rail_from_dcdc(p_mw):
    return p_mw / 1000.0 / ETA_DCDC


# PIR-triggered mode: radar asleep until the PIR fires, then runs an
# approach (ranging) mode for T_ON seconds.
PIR_EVENTS_PER_H = 30.0   # (E) busy-hour hallway traffic
T_ON_S = 10.0             # (E) window to see approach to <= 1.5 m
DUTY_C = PIR_EVENTS_PER_H * T_ON_S / 3600.0

# name, (a) continuous W, (b) ~1 Hz W, (c) PIR-triggered W, peak A at V_SYS,
# stationary?, notes
C = []


def add(name, a_w, b_w, sleep_w, on_w, peak_a, still, tag):
    c_w = sleep_w + (on_w - sleep_w) * DUTY_C
    C.append((name, a_w, b_w, c_w, peak_a, still, tag))


# Acconeer A121 on XM125 (A121 + STM32L431, 1.8 V supply), figures include the MCU.
add("Acconeer A121 (XM125-class, own MCU)",
    a_w=rail_from_ldo(5.3),     # presence 'Medium' 0.3-2.5 m @12 Hz, 5.3 mA (C, presence UG §3.4)
    b_w=rail_from_ldo(0.33 / 1.8),  # 2.75 m @1 Hz 0.33 mW @1.8 V (C, XM125 DS v1.2 Table 4)
    sleep_w=rail_from_ldo(0.0177),  # hibernate 17.7 uA (C, XM125 Table 4)
    on_w=rail_from_ldo(3.2),    # smart presence Short nominal 3.2 mA (C, smart presence UG Table 6)
    peak_a=0.078 + 0.010,       # A121 MEASURE ~78 mA (C, A121 DS) + MCU ~10 mA (E)
    still="yes (inter-frame / breathing)", tag="C; MCU 10 mA peak E")
add("Acconeer A121 LP-wakeup preset (smart presence)",
    a_w=rail_from_ldo(0.72),    # LP wakeup nominal 0.72 mA (C)
    b_w=rail_from_ldo(0.064),   # LP wakeup 'wakeup' 0.064 mA (C)
    sleep_w=rail_from_ldo(0.0177),
    on_w=rail_from_ldo(0.72),
    peak_a=0.088, still="yes, short range", tag="C")
add("Infineon BGT60LTR11AIP (autonomous)",
    a_w=rail_from_ldo(5.6 / 1.5),   # 5 us / 500 us: 5.6 mW @1.5 V (C, DS V2.61)
    b_w=rail_from_ldo(2.3 / 1.5),   # 5 us / 2000 us: 2.3 mW (lowest listed) (C)
    sleep_w=0.0,                    # LDO off (E)
    on_w=rail_from_ldo(10.3 / 1.5), # 5 us / 250 us: 10.3 mW (C)
    peak_a=0.128,                   # pulse-on 128 mA (C)
    still="no (Doppler motion only)", tag="C")
add("TI IWRL6432AOP",
    a_w=rail_from_dcdc(10.0),       # minor-motion presence ~10 mW (E, not in DS)
    b_w=rail_from_dcdc(1.2),        # 1.2 mW @1 Hz major motion (C, SWRS298B)
    sleep_w=rail_from_dcdc(0.66),   # deep sleep 0.66 mW (C)
    on_w=rail_from_dcdc(10.0),      # (E)
    peak_a=(1.2 * 1.100 + 1.8 * 0.270 + 3.3 * 0.090) / ETA_DCDC / VBUCK_V,  # rail peaks (C) -> VBUCK A (E)
    still="yes (minor-motion mode)", tag="avg (a) E; (b) C; peak C/E")
add("TI IWR6843AOP",
    a_w=1.19 / ETA_DCDC, b_w=1.19 / ETA_DCDC,   # 1.19 W min avg listed (C, SWRS237C)
    sleep_w=0.0, on_w=1.19 / ETA_DCDC,
    peak_a=(1.2 * 1.0 + 1.3 * 2.0 + 1.8 * 0.85) / ETA_DCDC / VBUCK_V,
    still="yes", tag="C/E")
add("DFRobot C1001 (SEN0623, 5 V)",
    a_w=rail_from_5v(100), b_w=rail_from_5v(100),   # <= 100 mA @5 V (C, DFRobot wiki)
    sleep_w=0.0, on_w=rail_from_5v(100),
    peak_a=0.100 * 5.0 / ETA_BOOST_5V / 3.3, still="yes", tag="C (max)")
add("Seeed MR60BHA2 kit (incl. XIAO ESP32-C6)",
    a_w=0.5 / ETA_BOOST_5V, b_w=0.5 / ETA_BOOST_5V,  # 0.5 W standby kit (C, Seeed wiki)
    sleep_w=0.0, on_w=0.8 / ETA_BOOST_5V,
    peak_a=1.4 / 5.0 * 5.0 / ETA_BOOST_5V / 3.3,      # 1.4 W listed max (C)
    still="yes (static to 6 m)", tag="C (kit, not module)")
add("Hi-Link LD2410 (24 GHz, 5 V)",
    a_w=rail_from_5v(79), b_w=rail_from_5v(79),       # 79 mA avg (E: Hi-Link manual, not re-read)
    sleep_w=0.0, on_w=rail_from_5v(79),
    peak_a=0.079 * 5.0 / ETA_BOOST_5V / 3.3, still="yes", tag="E")
add("Hi-Link LD2450 (24 GHz, 5 V)",
    a_w=rail_from_5v(120), b_w=rail_from_5v(120),     # 120 mA @5 V (listing)
    sleep_w=0.0, on_w=rail_from_5v(120),
    peak_a=0.120 * 5.0 / ETA_BOOST_5V / 3.3, still="moving targets only", tag="listing")
# Non-radar "wake when close" alternatives
add("ST VL53L4CD ULP (ToF)",
    a_w=0.055e-3 * VBUCK_V, b_w=0.055e-3 * VBUCK_V,   # ULP 55 uA (C, DS13812 r8)
    sleep_w=0.0, on_w=0.024 * VBUCK_V,                # ranging 24 mA max (C)
    peak_a=0.040, still="n/a (distance only)", tag="C")
add("ST VL53L1X 1 Hz (ToF)",
    a_w=0.018 * VBUCK_V,                              # continuous ranging 18 mA max (C, DS12385 r8)
    b_w=0.9e-3 * VBUCK_V / 2.8,                       # 0.9 mW @1 Hz no target, 2.8 V (C)
    sleep_w=0.0, on_w=0.018 * VBUCK_V,                # ranging 18 mA max (C)
    peak_a=0.018, still="n/a (distance only)", tag="C")
add("Vishay VCNL4040 (IR prox + ALS)",
    a_w=(0.300 + 100.0 / 320.0) * 1e-3 * 3.3,         # IDD 300 uA + 100 mA/320 (C, DS 84274 r2.0)
    b_w=(0.300 + 100.0 / 320.0) * 1e-3 * 3.3,
    sleep_w=0.0002e-3 * 3.3, on_w=(0.300 + 100.0 / 40.0) * 1e-3 * 3.3,
    peak_a=0.100, still="n/a (proximity <= 0.2 m)", tag="C")


def yn(ok):
    return "ok" if ok else "**no**"


print("# radar_calc output\n")
print("Generated by `docs/studies/radar_calc.py`. W = VBUCK (rail) watts. "
      "C = cited, E = estimate (see script comments).\n")
print("## Budget limits used\n")
print("| Limit | Value | Basis |")
print("|---|---|---|")
print(f"| Awake extra load that consumes design point A's +1.6 J | {A_BUDGET_W*1000:.1f} mW | 1.6 J / 310 s |")
print(f"| REST headroom before REST alone exceeds the set point | {REST_HEADROOM_W*1000:.0f} mW (contingency {REST_HEADROOM_CONT_W*1000:.0f} mW) | 1.30 (1.232) − 0.855 W |")
print(f"| Dark headroom with the store charger at I_CHG max | {DARK_HEADROOM_W*1000:.0f} mW | 1.30 − 0.357 − 0.165 A × 3.5 V |")
print(f"| First-second envelope margin | {FIRST_SEC_MARGIN_VA:.2f} VA ≈ {FIRST_SEC_W*1000:.0f} mW rail | 16 − 15.84 VA, k = {K_VA_PER_RAIL_W:.2f} VA/W (E) |")
print(f"| L5 degraded no-shed margin | {L5_PEAK_A*1000:.1f} mA extra peak | 3.6 % of 289 mA |")
print(f"| PIR-triggered duty (c) | {DUTY_C*100:.1f} % | {PIR_EVENTS_PER_H:.0f} events/h × {T_ON_S:.0f} s (E) |\n")

print("## Candidates: average rail power by mode and checks\n")
print("Checks: **A** = fits the 5.2 mW awake budget if left running while the screen is awake; "
      "**REST** = fits the REST headroom (line stays ≤ 3.25 VA without relying on the branch); "
      "**Dark** = does not slow store recharge; **1 s** = could run inside the first-second margin; "
      "**L5** = peak below the L5 no-shed margin.\n")
print("| Candidate | (a) cont. mW | (b) ~1 Hz mW | (c) PIR-trig. mW | Peak at V_SYS mA | A (a/b/c) | REST (a) | Dark (a) | 1 s (a) | L5 peak | Still person | Tag |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for name, a, b, c, pk, still, tag in C:
    a_chk = "/".join("ok" if x <= A_BUDGET_W else "no" for x in (a, b, c))
    print(f"| {name} | {a*1000:.2f} | {b*1000:.2f} | {c*1000:.2f} | {pk*1000:.0f} | {a_chk} | "
          f"{yn(a <= REST_HEADROOM_CONT_W)} | {yn(a <= DARK_HEADROOM_W)} | {yn(a <= FIRST_SEC_W)} | "
          f"{yn(pk <= L5_PEAK_A)} | {still} | {tag} |")

print("\n## Line VA if the radar load exceeded the REST headroom\n")
print("Above the headroom the throttle can't absorb the load (it starves only the branch), "
      "so the excess adds to the line at ≈ k VA/W (E).\n")
print("| Candidate | Excess rail W (awake + recharge, contingency set point) | ΔVA (E) | Steady VA vs 3.25 |")
print("|---|---|---|---|")
for name, a, b, c, pk, still, tag in C:
    excess = max(0.0, a - REST_HEADROOM_CONT_W)
    print(f"| {name} | {excess:.3f} | {excess*K_VA_PER_RAIL_W:.2f} | {3.176 + excess*K_VA_PER_RAIL_W:.2f} |")

# ---------------------------------------------------------------------------
# 2. Radome transmission at 60 GHz (single slab, normal incidence)
# ---------------------------------------------------------------------------
C0 = 299_792_458.0


def slab_t(f_hz, d_m, er, tand):
    """Power transmission |t|^2 through a lossy dielectric slab in air."""
    eps = complex(er, -er * tand)
    n = cmath.sqrt(eps)
    k0 = 2 * math.pi * f_hz / C0
    r = (1 - n) / (1 + n)
    ph = cmath.exp(-1j * n * k0 * d_m)
    t = (1 - r * r) * ph / (1 - r * r * ph * ph)
    return abs(t) ** 2


def db(x):
    return -10 * math.log10(x)


def looyenga(er, void):
    return ((1 - void) * er ** (1 / 3) + void) ** 3


print("\n## Radome: one-way loss (dB) through a flat PC wall, normal incidence\n")
print("Two-way (radar loop gain) loss is twice the one-way figure. "
      "εr 2.7–3.0 and tanδ 0.005–0.03 are estimates for FR-PC at 60 GHz (E); "
      "0.03 stands in for carbon-black pigment / FR filler loss (E). "
      "Thickness 1.2 mm is the current `front_t`.\n")
F = 60.5e9
thick = [0.8, 1.0, 1.2, 1.46, 1.6, 2.0, 2.2, 2.9, 3.0]
print("| εr | tanδ | λ/2 in material (mm) | " + " | ".join(f"{t:.2f} mm" for t in thick) + " |")
print("|---|---|---|" + "---|" * len(thick))
for er in (2.7, 2.8, 3.0):
    for tand in (0.005, 0.01, 0.03):
        half = C0 / F / math.sqrt(er) / 2 * 1000
        row = [db(slab_t(F, t / 1000, er, tand)) for t in thick]
        print(f"| {er} | {tand} | {half:.2f} | " + " | ".join(f"{x:.2f}" for x in row) + " |")

print("\n## Radome: worst one-way loss across 58–63 GHz for the chosen thickness\n")
print("| εr | tanδ | d (mm) | worst dB 58–63 GHz | at 60.5 GHz |")
print("|---|---|---|---|---|")
for er in (2.7, 2.8, 3.0):
    half = C0 / F / math.sqrt(er) / 2 * 1000
    for tand in (0.01, 0.03):
        for d in (1.2, round(half, 2), round(2 * half, 2)):
            worst = max(db(slab_t(f * 1e9, d / 1000, er, tand)) for f in [58 + 0.25 * i for i in range(21)])
            print(f"| {er} | {tand} | {d:.2f} | {worst:.2f} | {db(slab_t(F, d/1000, er, tand)):.2f} |")

print("\n## FDM voids: effective εr (Looyenga) and λ/2 thickness\n")
print("| Bulk εr | void fraction | εr eff | λ/2 at 60.5 GHz (mm) |")
print("|---|---|---|---|")
for er in (2.8, 3.0):
    for v in (0.0, 0.03, 0.05, 0.10):
        e = looyenga(er, v)
        print(f"| {er} | {v:.2f} | {e:.3f} | {C0/F/math.sqrt(e)/2*1000:.3f} |")

print("\n## Sensor-to-radome spacing (Acconeer HW integration guideline v1.9 §3.7.2)\n")
lam0 = C0 / F * 1000
print(f"λ0 at 60.5 GHz = {lam0:.2f} mm. Optimum spacing d1 = m·λ0/2: "
      + ", ".join(f"{m*lam0/2:.2f}" for m in (1, 2, 3, 4)) + " mm. "
      "If the wall is not λ/2, use d1 within m·λ0/4 ± 0.5 mm, m odd: "
      + ", ".join(f"{m*lam0/4:.2f}" for m in (1, 3, 5, 7)) + " mm.")

print("\n## Drywall (gypsum) one-way loss at 60.5 GHz, low-loss approximation (E)\n")
print("Gypsum εr 2.5-2.9 and tanδ 0.02-0.05 are estimates (E). A stud wall has two 12.7 mm sheets.\n")
print("| εr | tanδ | one sheet 12.7 mm dB | stud wall (2 sheets) one-way dB | stud wall two-way dB |")
print("|---|---|---|---|---|")
for er in (2.5, 2.9):
    for tand in (0.02, 0.05):
        one = db(slab_t(F, 0.0127, er, tand))
        print(f"| {er} | {tand} | {one:.1f} | {2*one:.1f} | {4*one:.1f} |")
