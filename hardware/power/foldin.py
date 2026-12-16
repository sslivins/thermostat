"""Fold-in of #6 into Gate 2a (lead rulings #3 7636665849, #6 7636666456, #6 follow-ups (a)-(h)).
Stdlib only. Calculations, not measurements. Same bridge model as envelope.py.
60 Hz only (ruling 5). Run: python foldin.py [steps_per_cycle]."""
import math, itertools, sys
from envelope import run
import buffer as B
from lowline_dyn import sim
from lowpk_ptc import SQ2

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
F = 60
SUP = [(17.5, 5.0), (17.5, 5.7), (20.0, 0.5), (24.0, 0.5), (26.4, 0.5), (30.0, 0.5), (33.0, 0.5)]
CORN = list(itertools.product((0.8, 1.2), (0.95, 1.05)))
LOWPK_MAX = 14.5*1.03          # parts-selection 15.1 (Q-E23 a)

def cold(vrms, rsrc, cm, rm, Pw, t0=1.0, t1=11.0, n=N, vd=0.8, eta=0.80, on_v=5.0):
    w = 2*math.pi*F; dt = 1/(F*n); C = B.C_BULK*cm; R = 8.2*rm + rsrc
    vc = 0.0; a = [0.0, 0]; b = [0.0, 0]; ipk = 0.0
    for k in range(int(t1*F*n)):
        t = k*dt; vs = SQ2*vrms*math.sin(w*t)
        i = max(0.0, (abs(vs) - 2*vd - vc)/R)
        il = (Pw/eta)/vc if vc > on_v else 0.0
        vc += (i - il)*dt/C
        if t >= t0: a[0] += i*i; a[1] += 1; ipk = max(ipk, i)
        else: b[0] += i*i; b[1] += 1
    return vrms*math.sqrt(a[0]/a[1]), ipk, vrms*math.sqrt(b[0]/b[1])

def main():
    caps_raw = min(B.p_for_va(3.0, v, s) for v, s in B.SUPPLIES)
    pset = B.derate(caps_raw)
    imin, inom, imax, e = B.throttle(pset)
    p_cap = imax*B.VBUCK_MAX
    rb = B.pick_backstop(imax - 0.5*B.REST_DARK/B.VBUCK_MAX)
    p_sf = B.REST_MAX + B.ios(rb*0.99)[2]/1000*B.VBUCK_MAX
    print("# Fold-in calculations (foldin.py)\n")
    print(f"Model: envelope bridge model, 60 Hz only, {N} steps/cycle, C_bulk 330 uF -20/+20 %, R_S 8.2 ohm +-5 %, eta 0.80. "
          "Calculations, not measurements.\n")
    print("## 1. Q-B2: VA from 1 s after power-up, cold start (C_bulk from 0 V)\n")
    print(f"Rail = 3.0 VA set point maximum after the TX reserve ({B.TX_RES_D*100:.0f} %): I_CAP_max x VBUCK_max = **{p_cap:.3f} W**. "
          f"REST_MAX {B.REST_MAX:.3f} W < guaranteed line {imin*B.VBUCK_MIN:.3f} W, so the throttle, not REST, sets the line. "
          f"Single fault (throttle shorted, TPS2553 RILIM {rb} k at I_OS max): {p_sf:.3f} W. Reset defaults: SHED asserted (branch off), "
          "CHG_INH pulled to the inhibit state (Q-E26), so boot draws less than the cap; the table is the upper bound with the "
          "throttle at its limit from t = 0. Window = 1 s to 11 s, worst of C -20/+20 % and R_S -5/+5 %.\n")
    print("| Supply | Source ohm | VA (1-11 s) at cap | Peak A in window | VA first 1 s (inrush, not capped) | Single-fault VA (1-11 s) | <= 3.0? | SF <= 5.1? |")
    print("|---|---|---|---|---|---|---|---|")
    worst = 0; worst_sf = 0
    for v, s in SUP:
        r = [cold(v, s, cm, rm, p_cap) for cm, rm in CORN]
        va = max(x[0] for x in r); pk = max(x[1] for x in r); va0 = max(x[2] for x in r)
        vsf = max(cold(v, s, cm, rm, p_sf)[0] for cm, rm in CORN)
        worst = max(worst, va); worst_sf = max(worst_sf, vsf)
        print(f"| {v} | {s} | {va:.2f} | {pk:.2f} | {va0:.2f} | {vsf:.2f} | {'yes' if va <= 3.0 else 'NO'} | {'yes' if vsf <= 5.1 else 'NO'} |", flush=True)
    print(f"\n**Worst VA from 1 s: {worst:.2f} VA (cap 3.0); single fault {worst_sf:.2f} VA (limit 5.1).** "
          "Wi-Fi TX bursts are inside the cap up to the D = 5 % reserve; a sustained duty above 5 % in any >= 200 ms window "
          "is a firmware airtime limit (Q-B7 to firmware).\n")

    print("## 2. PTC1 coordination (ruling 1, option b): Bourns MF-MSMF 60 V, Rev BE 09/26\n")
    print("The datasheet gives I_hold versus ambient (-40/-20/0/23/40/50/60/70/85 C) and I_trip at 23 C only. Trip at 5 C below "
          "is derived as I_hold(5 C) x I_trip/I_hold at 23 C (2.0 for this series) [E: Bourns states trip and hold derate together; "
          "no datasheet trip-versus-temperature table]. Downstream-short current minimum = (17.5 - 1.6) / (R_S max 8.61 + "
          "source 5.0 + PTC R1max) [conservative: the 5 ohm corner already contains the PTC].\n")
    print("| Part | I_hold 0 / 23 / 40 C | I_trip 23 C | R1max ohm | I_hold at 5 C (interp.) | Trip at 5 C (derived) | I_short min | Margin | Hold vs normal 0.171 A / fault 0.291 A at 40 C |")
    print("|---|---|---|---|---|---|---|---|---|")
    for nm, h0, h23, h40, tr, r1 in (("MF-MSMF030/60X", 0.36, 0.30, 0.26, 0.60, 3.0),
                                     ("**MF-MSMF035/60X**", 0.40, 0.35, 0.30, 0.70, 1.7),
                                     ("MF-MSMF050/60X (v0.5)", 0.59, 0.50, 0.44, 1.00, 1.0)):
        h5 = h0 + (h23 - h0)*5/23
        t5 = h5*tr/h23
        ish = (17.5 - 1.6)/(8.2*1.05 + 5.0 + r1)
        i_fault = 5.1/17.5
        print(f"| {nm} | {h0:.2f} / {h23:.2f} / {h40:.2f} | {tr:.2f} | {r1:.1f} | {h5:.3f} | {t5:.2f} A | {ish:.2f} A | "
              f"{(ish/t5-1)*100:+.0f} % | {'ok' if h40 >= 0.171 else 'NO'} / {'ok' if h40 >= i_fault else 'NO'} ({h40-i_fault:+.3f} A) |")
    print("\nSteady supply current with the cap: <= 3.0 VA / 17.5 V = 0.171 A rms from 1 s (section 1). Single fault 5.1 VA at "
          "17.5 V = 0.291 A [upper bound; section 1 gives the modelled single-fault VA]. Bulk inrush < 1 s is below the "
          "MF-MSMF035 time-to-trip (0.15 s at 8 A; inrush I^2t well below).\n")
    print("R_S during a downstream short before the PTC trips: (I_short min)^2 x 8.61 = "
          f"{((17.5-1.6)/(8.61+6.7))**2*8.61:.1f} W at 17.5 VAC; R_S short-time overload rating is not on file [unverified, bench P-PTC].\n")

    print("## 3. LOWPK at the capped rail, 17.5 VAC (Q-E23 band max 14.94 V), 60 Hz\n")
    print("| Rail state | Rail W | Source ohm | Lowest terminal peak (rms-eq) | Margin to 14.94 |\n|---|---|---|---|---|")
    for nm, pw in (("3.0 VA cap set point max", p_cap), ("single fault", p_sf)):
        for s in (5.0, 5.7):
            pk = min(run(17.5, F, B.C_BULK*cm, 8.2*rm, s, pw, 0.80, n=N)['vterm_pk']/SQ2 for cm, rm in CORN)
            print(f"| {nm} | {pw:.3f} | {s} | {pk:.2f} | {pk-LOWPK_MAX:+.2f} |", flush=True)

    print("\n## 4. lowline_band recheck with the computed V_LL band (P1(g): V_bus >= PF max 13.91 + 0.4 V)\n")
    print("Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (5 ohm) at 60 Hz, 12 phases, full Gate 1 envelope until the shed "
          "(conservative: the cap now limits the rail well below it), shed state after.\n")
    print("| C fit | V_LL (band bottom) | V_bus min after the sag | Margin to 13.91 | >= +0.4? |\n|---|---|---|---|---|")
    from envelope import P
    FULL = P(); SHED = P(LED=0, CHG=0)
    for C in (330e-6,):
        for vll in (16.95, B.VLL_LO):
            w = min(sim(24.0, 17.5, F, C*0.8, 8.2*1.05, FULL, SHED, vll, phase=ph)[0] for ph in range(0, 360, 30))
            print(f"| {C*1e6:.0f} uF | {vll:.2f} V{' (old)' if vll == 16.95 else ' (v0.2)'} | {w:.2f} V | {w-13.91:+.2f} V | {'yes' if w-13.91 >= 0.4 else 'NO'} |", flush=True)

if __name__ == "__main__":
    main()
