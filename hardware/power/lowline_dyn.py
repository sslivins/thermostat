"""Gate 2a review-1 F3: abrupt sag to 17.5 VAC from the released (full-load) state, with and without the
proposed hardware low-line shed (comparator LL on V_bus -> backlight off + charge pause, in hardware).
Also the startup case (reset defaults) and the steady TX-full + shed state.
Stdlib only. Calculations, not measurements. Same bridge model as envelope.py."""
import math
from envelope import P, TX_mA

SQ2 = math.sqrt(2)
PF_MAX = 13.91

def sim(v1, v2, f, C, Rs, P_full, P_shed, V_LL, eta=0.80, t_sag=0.5, phase=0.0, T=1.5, n=2000,
        vd=0.8, on_v=5.0, src1=0.5, src2=5.0, shed_enabled=True, vc0=None):
    w = 2*math.pi*f; dt = 1/(f*n)
    t_s = t_sag + phase/(360*f)
    vc = (SQ2*v1 - 2*vd - 1.0) if vc0 is None else vc0
    shed = False; vmin_after = 1e9; t_shed = None
    for k in range(int(T*f*n)):
        t = k*dt
        after = t >= t_s
        v = v2 if after else v1
        R = Rs + (src2 if after else src1)
        vs = SQ2*v*math.sin(w*t)
        i = max(0.0, (abs(vs) - 2*vd - vc)/R)
        if shed_enabled and not shed and vc < V_LL:
            shed = True; t_shed = t
        Pl = (P_shed if shed else P_full)/eta
        il = Pl/vc if vc > on_v else 0.0
        vc += (i - il)*dt/C
        if after and t > t_s + 0.02: vmin_after = min(vmin_after, vc)
        elif after: vmin_after = min(vmin_after, vc)
    return vmin_after, (t_shed - t_s if t_shed is not None else None)

if __name__ == "__main__":
    FULL = P()
    SHED = P(LED=0, CHG=0)                    # hardware shed only: TX stays at the 21 dBm envelope
    SHED_TX15 = P(LED=0, CHG=0, TX=TX_mA(0.265))
    print(f"Loads: full envelope {FULL:.3f} W; after hardware shed (backlight off, charge paused, TX unchanged) {SHED:.3f} W; shed + TX15 {SHED_TX15:.3f} W.\n")
    print("## Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (5 ohm source), worst of 12 sag phases, 50/60 Hz, C -20 %, R_S +5 %\n")
    print("| C fit | V_LL | Shed | V_bus min after sag | margin to PF max 13.91 V |")
    print("|---|---|---|---|---|")
    for C in (330e-6, 560e-6):
        for V_LL, en in ((None, False), (16.0, True), (17.0, True), (18.0, True)):
            worst = 1e9
            for f in (50, 60):
                for ph in range(0, 360, 30):
                    vm, _ = sim(24.0, 17.5, f, C*0.8, 8.2*1.05, FULL, SHED, V_LL or 0.0, phase=ph, shed_enabled=en)
                    worst = min(worst, vm)
            lab = "none (firmware only)" if not en else f"{V_LL:.1f} V"
            print(f"| {C*1e6:.0f} uF | {lab} | {'backlight + charge' if en else '-'} | {worst:.2f} V | {worst-PF_MAX:+.2f} V |", flush=True)
    print("\n## Steady state at 17.5 VAC (5 ohm), hardware shed held, TX at the 21 dBm envelope\n")
    from envelope import run
    for C in (330e-6, 560e-6):
        vm = min(run(17.5, f, C*0.8, 8.2*1.05, 5.0, SHED, 0.80)['vmin'] for f in (50, 60))
        vm2 = min(run(17.5, f, C*0.8, 8.2*1.05, 5.0, SHED_TX15, 0.80)['vmin'] for f in (50, 60))
        print(f"- {C*1e6:.0f} uF: V_bus min {vm:.2f} V (TX 21 dBm), {vm2:.2f} V (TX15)")
    print("\n## Start-up at 17.5 VAC from 0 V with reset defaults (backlight off, charge paused, radio off)\n")
    BOOT = P(LED=0, CHG=0, TX=0.0) + 0.394   # RX-class allowance for radio init
    for C in (330e-6, 560e-6):
        vm = min(run(17.5, f, C*0.8, 8.2*1.05, 5.0, BOOT, 0.80)['vmin'] for f in (50, 60))
        print(f"- {C*1e6:.0f} uF: rail {BOOT:.3f} W, settled V_bus min {vm:.2f} V")

    print("\n## Supply at which the full-load state reaches the top of the V_LL band (19.05 V): below this the hardware shed may act\n")
    from envelope import solve_vg
    def vg_src(Pw, C, target, src):
        lo, hi = 15.0, 33.0
        for _ in range(18):
            m = (lo+hi)/2
            v = min(run(m, f, C*0.8, 8.2*1.05, src, Pw, 0.80)['vmin'] for f in (50, 60))
            if v >= target: hi = m
            else: lo = m
        return hi
    for C in (330e-6, 560e-6):
        print(f"- {C*1e6:.0f} uF: full envelope needs >= {vg_src(FULL, C, 19.05, 5.0):.1f} VAC (5 ohm source) / {vg_src(FULL, C, 19.05, 0.5):.1f} VAC (0.5 ohm); TX15 + charge on + backlight 140 mA: {vg_src(P(TX=TX_mA(0.265)), C, 19.05, 5.0):.1f} VAC (5 ohm)")