"""Issue #12: what a lower universal line cap does to the thermostat (H-VA-FAULT #8 and store #9 models).
Stdlib only (multiprocessing). Calculation, not a measurement.

Inputs are pinned, read-only:
  #8  hw/cr3-radar @ 8d29cda (rev 11e on fa5ceb3): hardware/power/{buffer,envelope,rework,va_fault_plan,firstsec,cr3_radar}.py
      (the stdlib part of the chain; va_rev11d/e need numpy/numba and are not imported - their published results are
      quoted as constants with the section they come from).
  #9  study/store-upsize @ 10f5221: docs/studies/store-upsize.md (round 10f) - quoted constants only.
Point R11E at an extracted copy:  git archive 8d29cda hardware/power | tar -x -C /tmp/r11e ; R11E=/tmp/r11e/hardware/power

Tags: [D] datasheet, [C] calculated here, [C#8] / [C#9] calculated by that model (quoted), [E] estimate, [L] lead/brief.
Run: R11E=... python3 impact.py > impact.out.md
"""
import os
import sys
from multiprocessing import Pool

R11E = os.environ["R11E"]
sys.path.insert(0, R11E)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_argv = sys.argv
sys.argv = [_argv[0]]                    # buffer.py / rework.py read sys.argv[1] as steps-per-cycle at import
import buffer as BF                      # noqa: E402
import rework as RW                      # noqa: E402
import va_fault_plan as VF               # noqa: E402
import cap as CP                         # noqa: E402
import zsr_load as Z                     # noqa: E402
sys.argv = _argv

# ---------------------------------------------------------------- quoted constants
PCAP_11E = 1.28 * 3.37 / 3.49            # W, rev 11e RT 2.49 k [C#8 va_rev11e.py header]
STATE_D_11D = (3.1717, 3.1983)           # VA, rev 11d State D rows [C#8 cr3-va-fault-plan.md 3.4]
AUX_LINE_VA = 0.049                      # VA, rev 11e line-side aux 1.48 mA at 33 VAC [C#8 va_rev11e.py AUX]
I_OS_MAX = 0.459                         # A, TPS2553 backstop I_OS max, rev 9 baseline [C#9 store-upsize.md 9]
P_OS = I_OS_MAX * BF.VBUCK_MAX
P_ADD_DE = 2 * (3.533 ** 2 / 4.7e3 - 3.533 ** 2 / 47e3) + (3.533 ** 2 / 10e3 - 3.533 ** 2 / 100e3)  # rev 11e pull-down saving
REST_RX_E = VF.REST_RX - P_ADD_DE        # W, State D base (screen on, continuous RX, hold-up recharge, radar AWAKE)
RAD_DARK = 0.01718                       # W, radar island DARK [C#8 buffer.py comment / cr3_radar.py 4]
ACT = 1.0977                             # W at VBUCK, session rest incl. FW-TX1 radio 0.4427 + radar AWAKE [C#9 1.1]
FW_TX1 = 0.4427                          # W [C#9 1.1]
LED_265, P_CELL_265 = 0.564, 0.670       # W, LED driver input / store converter input at 265 cd/m2 [C#9 1.1]
L_MUST = 255.0                           # cd/m2, store backlight cap now [C#9 10f]
T_MUST_255 = 900.0 + 103.3               # s, Must at 255 cd/m2, eta 0.80, EOL, 15 C room [C#9 10f]
ETA_ST = 0.80                            # store converter floor (B-E1) [C#9 1.4]
DARK9 = BF.REST_DARK + RAD_DARK + 0.0016 + 0.00389   # W, dark rest + radar + always-on 3V3 (V7) + /CE pull-up (V7b) [C#9 9]
I_CHG_MIN = 0.154                        # A, R_ISET 1.74 k min [C#9 6]
K_BR = 0.192 / 0.2697                    # cell A per V_BR A at I_SET max (0.2697 A branch at V_BR 3.30 V) [C#9 6]
V_BR = 3.30
REC = {"a": (362.0, 720.0, "end of 15 min session → 5 min"),          # scored s, limit s [C#9 10f: 358 s margin]
       "b": (3182.0, 3600.0, "→ settled full"),                          # 418 s margin
       "c": (2582.0, 2700.0, "cut-off → 5 min, from BT1 READY")}        # 118 s margin
T_BT1 = 1192.0                           # s, BT1 READY worst at 40 mA [C#9 7.2]
MARGIN_VA = 0.050                        # VA, the >= 50 mVA design margin rule [L #8]
CPM = 595.0 / 140.0                      # cd/m2 per mA [C#8 va_rev11e lum()]

STATES = [  # name, base rail W, peak rail W (10 ms per 200 ms), add TPS2553 inrush, radar frames, note
    ("D", REST_RX_E, REST_RX_E - RW.RX + RW.TXB, True, True,
     "State D: screen on, continuous RX, hold-up recharge, radar AWAKE, 21 dBm bursts, TPS2553 enable inrush"),
    ("E2", RW.BOOT_BASE + RW.HOLDCHG, RW.BOOT_BASE + RW.HOLDCHG - RW.RX + RW.TXB, False, False,
     "E2 boot: BT1 charging at reset, RX on, radar off"),
    ("ACT", ACT, ACT - FW_TX1 + RW.TXB, False, True, "#9 session rest (ACT), store carries the backlight"),
    ("AWAKE", BF.REST_AWAKE + VF.AW, BF.REST_AWAKE + VF.AW - RW.TXAVG + RW.TXB, False, True,
     "screen on, Wi-Fi power-save (2 % TX), no hold-up recharge"),
    ("DARK", DARK9, DARK9 - RW.TXAVG + RW.TXB, False, True, "screen off, Wi-Fi power-save, radar DARK"),
]


def load_fn(base, peak, inr, rad, ph):
    off = 1.0 + ph / (4 * RW.F)
    fr = [1.0 + 0.137 + k * VF.FR_PERIOD for k in range(0, 3)] if rad else []

    def f(t, vc):
        x = (t - off) % 0.2
        p = peak if 0 <= x < 0.010 else base
        if inr and 1.5 <= t < 1.503:
            p += P_OS
        for t0 in fr:
            if t0 <= t < t0 + VF.T_FR:
                p += VF.P_RAD_PK
        return p
    return f


def job(a):
    key, base, peak, inr, rad, v, s, cm, rm, ph = a
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, load_fn(base, peak, inr, rad, ph), T=2.6)
    return key, r["va"]


P_GRID = [round(0.15 + 0.05 * k, 2) for k in range(28)]   # 0.15 .. 1.50 W


def grid_jobs():
    jobs = []
    for p in P_GRID:      # throttle holds the whole board (bursts included) at p; inrush + radar frames on top
        for v, s in RW.SUP:
            for cm, rm in RW.CORN:
                for ph in (0, 2):
                    jobs.append((("flat", p), p, p, True, True, v, s, cm, rm, ph))
    for nm, b, pk, inr, rad, _ in STATES:
        for v, s in RW.SUP:
            for cm, rm in RW.CORN:
                for ph in range(4):
                    jobs.append((("st", nm), b, pk, inr, rad, v, s, cm, rm, ph))
    return jobs


def p_for_cap(curve, cap):
    """Largest throttle set point P (W at VBUCK max) with curve(P) + aux <= cap - 50 mVA (linear interpolation)."""
    tgt = cap - MARGIN_VA - AUX_LINE_VA
    if curve[0][1] > tgt:
        raise ValueError(f"cap {cap} below the grid")
    for (p0, v0), (p1, v1) in zip(curve, curve[1:]):
        if v0 <= tgt < v1:
            return p0 + (p1 - p0) * (tgt - v0) / (v1 - v0)
    raise ValueError(f"cap {cap} above the grid")


def lum_line(pset, rest):
    """#8 lum(): line-only luminance with the throttle at its guaranteed minimum (cd/m2)."""
    pw = BF.throttle(pset)[0] * BF.VBUCK_MIN - rest
    if pw <= 0:
        return 0.0
    lo, hi = 0.0, float(BF.LED_MAX)
    for _ in range(40):
        m = (lo + hi) / 2
        if BF.led_w(m) <= pw:
            lo = m
        else:
            hi = m
    return min(lo, BF.LED_MAX) * CPM


def main():
    with Pool() as pool:
        rows = pool.map(job, grid_jobs(), chunksize=4)
    flat, st = {}, {}
    for key, va in rows:
        d = flat if key[0] == "flat" else st
        d[key[1]] = max(d.get(key[1], 0.0), va)
    curve = sorted(flat.items())

    print("# Impact of a lower universal cap on the thermostat (issue #12)\n")
    print("Generated by `hardware/power/vacap/impact.py` (stdlib, multiprocessing) against the #8 stdlib models at "
          "hw/cr3-radar 8d29cda and quoted #9 round-10f results (study/store-upsize 10f5221). **Calculation, not a "
          "measurement.** Bridge model `rework.sim`: 60 Hz, 400 steps/cycle, supplies 17.5 VAC / 4 Ω and 20–33 VAC / "
          "0.5 Ω, C_bulk × 0.8 / 1.2, R_S × 0.95 / 1.05, burst phase swept, sliding 200 ms windows from 1 s.\n")

    print("## 1. Line VA of the thermostat's own states today (rest of board not throttled) [C]\n")
    print("In the #8 architecture the throttle limits only the display / store branch. The rest of the board "
          "(V_SYS, Wi-Fi, radar, BT1 hold-up charge) is fed from the line directly. These floors do not move "
          "when P_CAP is lowered (rev 11e: 'State D does not respond to P_CAP below REST_RX').\n")
    print("| State | Base rail W | Burst rail W | Worst VA [C] | + line aux 49 mVA [C] |\n|---|---|---|---|---|")
    floors = {}
    for nm, b, pk, _, _, note in STATES:
        floors[nm] = st[nm] + AUX_LINE_VA
        print(f"| {nm}: {note} | {b:.4f} | {pk:.4f} | {st[nm]:.4f} | **{floors[nm]:.3f}** |")
    print(f"\nCross-check: this simplified State D gives {floors['D']:.3f} VA; the full rev 11d model gives "
          f"{STATE_D_11D[0]}–{STATE_D_11D[1]} VA [C#8]. The difference ({(floors['D'] - STATE_D_11D[1]) * 1e3:+.0f} mVA "
          "against the higher row) is the size of the modelling error to carry on every row below.\n")

    print("## 2. Throttle set point that a cap allows if the whole board is behind the throttle [C]\n")
    print("Flat rail load P (the throttle holds the whole board, TX bursts included) + the TPS2553 enable inrush "
          f"(I_OS max {I_OS_MAX * 1e3:.0f} mA for 3 ms) + radar frames, + 49 mVA line aux, with the ≥ 50 mVA margin.\n")
    sub = curve[::3]
    print("| Rail W | " + " | ".join(f"{p:.2f}" for p, _ in sub) + " |")
    print("|---" * (len(sub) + 1) + "|")
    print("| Worst VA + aux | " + " | ".join(f"{v + AUX_LINE_VA:.3f}" for _, v in sub) + " |\n")

    caps = sorted(set([3.25, 2.5, 2.0, 1.5] + [round(CP.cap_for(np_, n, Z.zsr_load(nm, c)[2]), 2)
                                               for nm, np_, n in CP.SITES for c in ("low", "likely")
                                               if CP.cap_for(np_, n, Z.zsr_load(nm, c)[2]) > 0.9]), reverse=True)
    res = {}
    print("| Cap VA | P_CAP set W [C] | Guaranteed line W at VBUCK min [C] | States above the cap today [C] |\n|---|---|---|---|")
    for c in caps:
        p = p_for_cap(curve, c)
        pmin = BF.throttle(p)[0] * BF.VBUCK_MIN if p else 0.0
        res[c] = (p, pmin)
        over = [nm for nm in floors if floors[nm] > c - MARGIN_VA]
        print(f"| {c:g} | {p:.3f} | {pmin:.3f} | {', '.join(over) if over else 'none'} |")
    print(f"\nRev 11e P_CAP is {PCAP_11E:.3f} W [C#8]; the flat model puts 3.25 VA at {res[3.25][0]:.3f} W.\n")

    print("## 3. Display, store and charger at each cap [C]\n")
    print("Assumes the architecture change of §2 (every load behind the throttle, the store supplies the "
          "difference). Must is the #9 Must scaled first-order: same effective cell energy, cell load = "
          f"{P_CELL_265} W × L / 265 + (session deficit) / {ETA_ST}. Session deficit = ACT − guaranteed line W. "
          "Recharge scales with the guaranteed dark charge current; pass needs ≥ 60 s margin as in #9.\n")
    e_eq = P_CELL_265 * L_MUST / 265 * T_MUST_255
    print(f"Effective cell energy at the Must corner: {P_CELL_265 * L_MUST / 265:.4f} W × {T_MUST_255:.1f} s = "
          f"{e_eq:.0f} J [C from C#9].\n")
    print("| Cap VA | Line W | Line-only cd/m² (#8 REST_AWAKE basis) | Line-only cd/m² (#9 ACT basis) | Session deficit W | "
          "Must at 255 min (margin vs 15 min) | Store ×size for +60 s | Dark I_CHG mA | (a) min | (b) min | (c) min | "
          "Recharge pass |\n" + "|---" * 12 + "|")
    led_w_per_cd = LED_265 / 265.0
    for c in caps:
        p, pmin = res[c]
        la = lum_line(p, BF.REST_AWAKE)
        lb = max(0.0, (pmin - ACT) / led_w_per_cd)
        dfc = max(0.0, ACT - pmin)
        pcell = P_CELL_265 * L_MUST / 265 + dfc / ETA_ST
        t = e_eq / pcell
        k = pcell * 960.0 / e_eq
        h = pmin - DARK9
        i = max(0.0, min(I_CHG_MIN, h * K_BR / V_BR))
        tt = {x: (REC[x][0] * I_CHG_MIN / i if i > 0 else float("inf")) for x in REC}
        ok = all(tt[x] <= REC[x][1] - 60 for x in REC)
        fm = lambda s: "∞" if s == float("inf") else f"{s / 60:.1f}"
        print(f"| {c:g} | {pmin:.3f} | {la:.0f} | {lb:.0f} | {dfc:.3f} | {t / 60:.1f} ({t - 900:+.0f} s) | "
              f"{max(1.0, k):.2f} | {i * 1e3:.0f} | {fm(tt['a'])} | {fm(tt['b'])} | {fm(tt['c'])} | "
              f"{'✓' if ok else '✗'} |")
    print("\nRecharge limits: (a) ≤ 12 min, (b) ≤ 60 min, (c) ≤ 45 min, each with ≥ 60 s margin. Current #9 scores: "
          "(a) 6.0, (b) 53.0, (c) 43.0 min at 154 mA [C#9]. Thresholds on the guaranteed dark current: "
          + ", ".join(f"({x}) ≥ {I_CHG_MIN * REC[x][0] / (REC[x][1] - 60) * 1e3:.0f} mA" for x in REC) + ".\n")
    print(f"BT1 READY (19.9 min at 40 mA) needs ≈ {0.040 * 2.42 / 0.85:.3f} W from the line and is not the "
          "limit at any cap above DARK. A double-empty start adds BT1 READY to (c).\n")
    i_need = max(I_CHG_MIN * REC[x][0] / (REC[x][1] - 60) for x in REC)
    need = max(ACT, DARK9 + i_need * V_BR / K_BR)
    lo, hi = 0.2, 2.0
    for _ in range(50):
        m = (lo + hi) / 2
        if BF.throttle(m)[0] * BF.VBUCK_MIN >= need:
            hi = m
        else:
            lo = m
    va_need = None
    for (p0, v0), (p1, v1) in zip(curve, curve[1:]):
        if p0 <= hi <= p1:
            va_need = v0 + (v1 - v0) * (hi - p0) / (p1 - p0) + AUX_LINE_VA + MARGIN_VA
    print(f"**Smallest cap that keeps the #9 outcomes unchanged** (ACT on the line and dark I_CHG ≥ {i_need * 1e3:.0f} mA): "
          f"guaranteed line ≥ {need:.3f} W → P_CAP {hi:.3f} W → **{va_need:.2f} VA** with the whole board behind the "
          f"throttle [C]. With today's architecture State D sets the floor at {floors['D']:.2f} VA + 50 mVA.\n")

    print("## 4. Wi-Fi and radar budgets at each cap [C]\n")
    print("| Cap VA | Line W | Dark headroom W | Continuous RX 0.394 W from line in dark? | FW-TX1 0.443 W from line in dark? | "
          "21 dBm burst 1.369 W above the cap (store carries) W | Radar peak share of line % |\n|---|---|---|---|---|---|---|")
    for c in caps:
        p, pmin = res[c]
        h = pmin - DARK9
        print(f"| {c:g} | {pmin:.3f} | {h:.3f} | {'yes' if h >= RW.RX else 'no'} | {'yes' if h >= FW_TX1 else 'no'} | "
              f"{max(0.0, RW.TXB + DARK9 - RW.TXAVG - pmin):.3f} | {VF.P_RAD_PK / pmin * 100:.1f} |")
    rad_lo = max((c for c in caps if VF.P_RAD_PK > res[c][1] - DARK9), default=0)
    print(f"\nRadar: AWAKE {VF.AW * 1e3:.1f} mW, DARK {RAD_DARK * 1e3:.1f} mW, frame peak {VF.P_RAD_PK * 1e3:.0f} mW for "
          f"{VF.T_FR * 1e3:.1f} ms each second [C#8]. Its average is inside DARK, so it fits wherever the dark headroom "
          f"is positive. The frame peak exceeds the dark headroom at caps ≤ {rad_lo:g} VA, where it "
          "would need the store or a hold-up capacitor on the radar island. Continuous Wi-Fi RX and the FW-TX1 average "
          "stop fitting the dark headroom between 2.5 and 2.2 VA.\n")


if __name__ == "__main__":
    main()
