"""Issue #17 simplification study: line VA versus rail power for a plain
consumer-style front end, and what the line budget alone gives the screen.

Calculation only. Nothing here is a measurement. Inputs tagged [S] come from
a datasheet, [C] from an earlier project calculation (cited), [E] are
estimates to be replaced by bench data.

Front end modelled (one per row):
  source (Vrms, R_src) -> fuse (R_fuse) -> optional series R -> bridge
  (full wave) or one diode (half wave, logic ground = C) -> C_bulk ->
  100 V buck (LM5164 class) as a constant-power load P_rail / eta + P_aux.

VA is V_rms x I_rms at the thermostat terminals over whole cycles in steady
state, the same definition as power-architecture section 2.2.

Run (builder.mi):
  docker run --rm -v "$PWD":/w -w /w/hardware/power --name elec-simplify-model \
      python:3.12-slim python simplify.py > simplify.out.md
Stdlib only.
"""
import functools
import math

F = 60.0                  # Hz (50 Hz checked in section F)
DT = 20e-6                # s
VF0, RD = 0.40, 0.12      # Schottky bridge diode, V and ohm per diode [E] (MBRS2H100 class)
R_FUSE = 0.84             # Schurter FST T 0.25 A typical cold resistance [S] (bom-v0 row 3)
P_AUX = 0.005             # W on the bulk: buck IQ, dividers, TVS leakage [E]
V_UVLO = 6.0              # V, LM5164/LM5169 operate down to 6 V [S SNVSAU4D, SNVSBS7B]

# Loads at the 3.3 V rail [C] cr3-va-fault-plan section 3.5 / rev 11 out section E
P_AWAKE = 0.679           # W, screen awake, backlight off, radio power-save, radar on
P_AWAKE_TX = 0.855        # W, same with worst Wi-Fi TX bursts averaged
P_IDLE = 0.25             # W, screen dark, Wi-Fi associated, radar DARK [E] power-arch 2.2 row 1
K_LED = (1.28 - 0.679) / 257.0  # W per cd/m2 at the rail, line path [C] (257 cd/m2 at P_CAP 1.28 W)
TAU = 30.0                # s, firmware VA^2 average (requirements Functional 7)


def run(vrms, r_src, r_ser, c, p_rail, eta, half=False, f=F, cycles_settle=8,
        cycles_meas=2, v0=None, t_on_phase=None, t_total=None, record=False):
    """Integrate the rectifier. Returns (VA, Vt_rms, I_rms, P_in_avg, vmin, vmax)
    in steady state, or the current trace when record=True."""
    w = 2 * math.pi * f
    vpk = vrms * math.sqrt(2)
    p_in = p_rail / eta + P_AUX
    r_tot = r_src + R_FUSE + r_ser + (1 if half else 2) * RD
    nvf = (1 if half else 2) * VF0
    vc = (vpk - nvf - 1.0) if v0 is None else v0
    period = 1.0 / f
    n_settle = int(cycles_settle * period / DT)
    n_meas = int(cycles_meas * period / DT)
    if t_total is not None:
        n_settle, n_meas = 0, int(t_total / DT)
    ph = 0.0 if t_on_phase is None else t_on_phase
    s_v2 = s_i2 = s_p = 0.0
    vmin, vmax = 1e9, -1e9
    trace = [] if record else None
    for k in range(n_settle + n_meas):
        t = k * DT
        vs = vpk * math.sin(w * t + ph)
        drive = (vs if half else abs(vs)) - nvf - vc
        i = drive / r_tot if drive > 0 else 0.0
        load = p_in / vc if vc > V_UVLO else 0.0
        vc += (i - load) * DT / c
        if k >= n_settle:
            i_term = i if (half or vs >= 0) else -i
            vt = vs - i_term * r_src
            s_v2 += vt * vt
            s_i2 += i * i
            s_p += vt * i_term
            vmin, vmax = min(vmin, vc), max(vmax, vc)
            if record:
                trace.append(i)
    if record:
        return trace
    n = n_meas
    vt_rms = math.sqrt(s_v2 / n)
    i_rms = math.sqrt(s_i2 / n)
    return vt_rms * i_rms, vt_rms, i_rms, s_p / n, vmin, vmax


@functools.lru_cache(maxsize=None)
def p_at_va(target, vrms, r_src, r_ser, c, eta, half=False, f=F):
    lo, hi = 0.0, 4.0
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        va = run(vrms, r_src, r_ser, c, mid, eta, half, f)[0]
        if va > target:
            hi = mid
        else:
            lo = mid
    return lo


CORNERS = [(v, rs, cm, 0.80) for v in (17.5, 24.0, 30.0, 33.0)
           for rs in (0.5, 2.0) for cm in (0.8, 1.2)]
NOMINAL = (24.0, 2.0, 1.0, 0.85)


@functools.lru_cache(maxsize=None)
def guaranteed(target, r_ser, c_nom, half=False, f=F):
    """Smallest rail power that reaches `target` VA over every corner."""
    best = None
    for v, rs, cm, eta in CORNERS:
        p = p_at_va(target, v, rs, r_ser, c_nom * cm, eta, half, f)
        if best is None or p < best[0]:
            best = (p, v, rs, cm, eta)
    return best


def lum(p_rail, base=P_AWAKE):
    return (p_rail - base) / K_LED


def burst_time(va_b, va_idle, limit=2.0, tau=TAU):
    """Seconds at va_b, from a settled idle average, before the firmware
    VA^2 average reaches limit^2."""
    a0, b2, l2 = va_idle ** 2, va_b ** 2, limit ** 2
    if b2 <= l2:
        return math.inf
    return tau * math.log((b2 - a0) / (b2 - l2))


FRONTS = [("bridge, no series R", 0.0, False), ("bridge + 4.7 ohm", 4.7, False),
          ("bridge + 10 ohm", 10.0, False), ("half wave (GND = C), no series R", 0.0, True)]


def main():
    print("# simplify.py output (issue #17)\n")
    print("Calculation only, not measured. Guaranteed = minimum over 17.5/24/30/33 VAC, R_src 0.5/2.0 ohm, "
          "C_bulk x0.8/x1.2, buck eta 0.80. Nominal = 24 VAC, 2.0 ohm, C nominal, eta 0.85. "
          f"Fuse {R_FUSE} ohm, diode {VF0} V + {RD} ohm, P_aux {P_AUX*1e3:.0f} mW, 60 Hz, dt {DT*1e6:.0f} us.\n")

    print("## A. Rail power available at 2.0 VA and 3.25 VA\n")
    print("| Front end | C_bulk | Rail W at 2.0 VA, guaranteed (corner) | at 2.0 VA, nominal | "
          "Rail W at 3.25 VA, guaranteed (corner) | at 3.25 VA, nominal |")
    print("|---|---|---|---|---|---|")
    res = {}
    for name, rser, half in FRONTS:
        for c in (100e-6, 220e-6):
            g2 = guaranteed(2.0, rser, c, half)
            g3 = guaranteed(3.25, rser, c, half)
            v, rs, cm, eta = NOMINAL
            n2 = p_at_va(2.0, v, rs, rser, c * cm, eta, half)
            n3 = p_at_va(3.25, v, rs, rser, c * cm, eta, half)
            res[(name, c)] = (g2, n2, g3, n3)
            print(f"| {name} | {c*1e6:.0f} uF | {g2[0]:.3f} ({g2[1]} VAC, {g2[2]} ohm, C x{g2[3]}) | {n2:.3f} | "
                  f"{g3[0]:.3f} ({g3[1]} VAC, {g3[2]} ohm, C x{g3[3]}) | {n3:.3f} |")
    print()

    print("## B. What the line alone gives the screen (no UI store)\n")
    print(f"Loads [C]: awake without backlight {P_AWAKE} W, with worst TX bursts {P_AWAKE_TX} W, "
          f"idle dark {P_IDLE} W [E]; backlight {K_LED*1e3:.3f} W per 1000 cd/m2 at the rail. "
          f"Firmware VA^2 average, tau {TAU:.0f} s. Burst = screen at the 3.25 VA ceiling until the average "
          "reaches 2.0 VA, starting from a settled idle average.\n")
    print("| Front end | C_bulk | Case | Sustained cd/m2 at 2.0 VA | Burst cd/m2 at 3.25 VA (rest) | "
          "Burst at 3.25 VA, worst TX | Burst length from idle, s | VA idle |")
    print("|---|---|---|---|---|---|---|---|")
    for name, rser, half in FRONTS:
        for c in (100e-6, 220e-6):
            g2, n2, g3, n3 = res[(name, c)]
            for case, p2, p3, corner in (("guaranteed", g2[0], g3[0], g2[1:]), ("nominal", n2, n3, NOMINAL)):
                v, rs, cm, eta = corner
                va_idle = run(v, rs, rser, c * cm, P_IDLE, eta, half)[0]
                tb = burst_time(3.25, va_idle)
                print(f"| {name} | {c*1e6:.0f} uF | {case} | {lum(p2):.0f} | {lum(p3):.0f} | "
                      f"{lum(p3, P_AWAKE_TX):.0f} | {tb:.1f} | {va_idle:.2f} |")
    print()

    print("## C. VA of each operating state (bridge + 10 ohm, 220 uF, the proposed front end)\n")
    print("Max long-run share = fraction of time the state can be held, alternating with idle dark, under the "
          "2.0 VA VA^2 average: d = (4 - VA_idle^2) / (VA^2 - VA_idle^2), worst corner.\n")
    print("| State | Rail W | VA nominal | VA worst corner | Max long-run share (worst) |")
    print("|---|---|---|---|---|")
    va_idle_w = max(run(cv, crs, 10.0, 220e-6 * ccm, P_IDLE, ceta)[0] for cv, crs, ccm, ceta in CORNERS)
    states = [("idle, screen dark", P_IDLE), ("awake, backlight off", P_AWAKE),
              ("awake + 40 cd/m2", P_AWAKE + 40 * K_LED), ("awake + 100 cd/m2", P_AWAKE + 100 * K_LED),
              ("awake + 150 cd/m2", P_AWAKE + 150 * K_LED), ("awake + 250 cd/m2", P_AWAKE + 250 * K_LED),
              ("awake + 250 cd/m2 + worst TX", P_AWAKE_TX + 250 * K_LED),
              ("awake + 270 cd/m2 + worst TX (proposed LED hardware cap)", P_AWAKE_TX + 270 * K_LED)]
    for sname, p in states:
        v, rs, cm, eta = NOMINAL
        vn = run(v, rs, 10.0, 220e-6 * cm, p, eta)[0]
        vw = max(run(cv, crs, 10.0, 220e-6 * ccm, p, ceta)[0] for cv, crs, ccm, ceta in CORNERS)
        d = 1.0 if vw <= 2.0 else (4 - va_idle_w ** 2) / (vw ** 2 - va_idle_w ** 2)
        print(f"| {sname} | {p:.3f} | {vn:.2f} | {vw:.2f} | {min(d, 1.0)*100:.0f} % |")
    print()

    print("## D. First second (inrush) and the first 200 ms\n")
    print("Switch-on at the crest, 33 VAC, R_src 0.5 ohm, C x1.2, buck runs above 6 V at awake + 250 cd/m2, "
          "eta 0.80. VA uses 33 VAC x I_rms (upper bound on the terminal voltage).\n")
    print("| Front end | C_bulk | Peak A | VA over first 1 s | VA over first 200 ms |")
    print("|---|---|---|---|---|")
    for name, rser, half in FRONTS[:3]:
        for c in (100e-6, 220e-6):
            p = P_AWAKE + 250 * K_LED
            tr = run(33.0, 0.5, rser, c * 1.2, p, 0.80, half, v0=0.0,
                     t_on_phase=math.pi / 2, t_total=1.0, record=True)
            n200 = int(0.2 / DT)
            i1 = math.sqrt(sum(x * x for x in tr) / len(tr))
            i02 = math.sqrt(sum(x * x for x in tr[:n200]) / n200)
            print(f"| {name} | {c*1e6:.0f} uF | {max(tr):.2f} | {33.0*i1:.2f} | {33.0*i02:.2f} |")
    print()

    print("## E. Last gasp from the bulk capacitor alone (no hold-up cell)\n")
    print("Energy from the loaded crest (Vpk - 2 VF - 1 V ripple) down to the buck's 6 V floor, at a 0.40 W rail "
          "(backlight off at AC-fail detect, MCU and radio awake), eta 0.80, C x0.8.\n")
    print("| C_bulk | 17.5 VAC: J / ms | 24 VAC: J / ms |")
    print("|---|---|---|")
    for c in (100e-6, 220e-6, 330e-6):
        row = []
        for v in (17.5, 24.0):
            vpk = v * math.sqrt(2) - 2 * VF0 - 1.0
            e = 0.5 * c * 0.8 * (vpk ** 2 - V_UVLO ** 2)
            row.append(f"{e:.3f} / {e / (0.40 / 0.80 + P_AUX) * 1e3:.0f}")
        print(f"| {c*1e6:.0f} uF | {row[0]} | {row[1]} |")
    print()

    print("## F. 50 Hz check (bridge + 10 ohm, 220 uF)\n")
    w2 = guaranteed(2.0, 10.0, 220e-6, False, 50.0)
    w3 = guaranteed(3.25, 10.0, 220e-6, False, 50.0)
    print(f"Guaranteed rail W at 2.0 VA: {w2[0]:.3f}; at 3.25 VA: {w3[0]:.3f}\n")

    print("## G. UI store options on top of the guaranteed 2.0 VA line (bridge + 10 ohm, 220 uF)\n")
    g2 = res[("bridge + 10 ohm", 220e-6)][0][0]
    n2 = res[("bridge + 10 ohm", 220e-6)][1]
    for label, farad, vtop, vbot, eta_s in (("EDLC 60 F 2.7 V (Eaton HV1840-2R7606-R, the #6 part)", 60.0, 2.6, 1.0, 0.80),
                                            ("EDLC 25 F 2.7 V", 25.0, 2.6, 1.0, 0.80),
                                            ("EDLC 10 F 2.7 V", 10.0, 2.6, 1.0, 0.80)):
        e = 0.5 * farad * (vtop ** 2 - vbot ** 2) * eta_s
        print(f"- {label}: usable at the rail {e:.0f} J (charged to {vtop} V, used to {vbot} V, path eta {eta_s}).")
        for L in (150, 200, 250):
            for tag, base in (("guaranteed", g2), ("nominal", n2)):
                extra = P_AWAKE + L * K_LED - base
                mins = (e / extra / 60.0) if extra > 0 else math.inf
                print(f"  - {L} cd/m2, {tag} line: store supplies {extra*1e3:.0f} mW, lasts {mins:.1f} min from full")
    print()

    print("## H. Internal fault draw bounded only by the buck current limit (bridge + 10 ohm, 220 uF)\n")
    print("Soft fault on the 3.45 V rail that holds the buck at its average current limit [S]: "
          "LM5164 valley max 1.40 A / peak max 1.75 A (SNVSAU4D 5.5) -> about 1.6 A, 5.5 W; "
          "LM5169 valley max 0.775 A / peak max 0.94 A (SNVSBS7B 6.5) -> about 0.86 A, 3.0 W. eta 0.80. "
          "Fuse: Schurter FST T 0.25 A. A hard short of the rail draws less (V_out falls).\n")
    print("| Buck | Line corner | VA | I_rms A (x In) | P in 10 ohm W |")
    print("|---|---|---|---|---|")
    for bname, prail in (("LM5164", 5.5), ("LM5169", 3.0)):
        for v, rs in ((17.5, 2.0), (24.0, 2.0), (33.0, 0.5)):
            va, vt, irms, *_ = run(v, rs, 10.0, 220e-6, prail, 0.80)
            print(f"| {bname} | {v} VAC, {rs} ohm | {va:.1f} | {irms:.3f} ({irms/0.25:.1f}x) | {irms*irms*10:.2f} |")
    print()
    print("Bulk capacitor or bridge short (ahead of the buck), 24 VAC, 2 ohm source: "
          f"I = {24.0/(2.0+R_FUSE+10.0+2*RD):.2f} A rms, "
          f"{24.0/(2.0+R_FUSE+10.0+2*RD)/0.25:.1f}x In, "
          f"{(24.0/(2.0+R_FUSE+10.0+2*RD))**2*10:.0f} W in the 10 ohm resistor until the fuse opens.\n")


if __name__ == "__main__":
    main()
