"""Round-8 re-check for the #8 owner: lowline_dyn.py (start-up at 17.5 VAC) and rework.py (boot state E) were
written with the BT1 hold-up charger (U2 TPS61094) inhibited at reset (CHG_INH pulled to inhibit, Q-E26).
Per the lead ruling on #10 rev 7, CHG_INH now defaults to charge-allowed, so BT1 may charge from reset.
This script reruns both cases unchanged except for adding the BT1 charge term (HOLDCHG, buffer.py) to the
boot load, and reports the delta. It edits neither source model. Calculations, not measurements. Stdlib only.

Run: python bt1_reset_recheck.py [steps_per_cycle]   (default 400, as rework.py)
"""
import os, sys, itertools
from multiprocessing import Pool
import rework as W
import lowline_dyn  # noqa: F401  (imported to pin the same envelope P() and bridge defaults)
from envelope import P, run

RAD = 0.01718      # radar island DARK upper bound, W at VBUCK (buffer.py comment, cr3-radar) - sensitivity only
LIM_NOW, LIM_OLD = 3.25, 3.0


def lowline():
    out = []
    boot0 = P(LED=0, CHG=0, TX=0.0) + 0.394          # lowline_dyn.py reset defaults (charge paused)
    for lab, pw in (("reset defaults, BT1 inhibited (lowline_dyn as written)", boot0),
                    ("BT1 charging from reset (+HOLDCHG)", boot0 + W.HOLDCHG),
                    ("BT1 charging + radar DARK bound", boot0 + W.HOLDCHG + RAD)):
        row = [lab, pw]
        for C in (330e-6, 560e-6):
            row.append(min(run(17.5, f, C*0.8, 8.2*1.05, 5.0, pw, 0.80)['vmin'] for f in (50, 60)))
        out.append(row)
    return out


def scen(name):
    b = W.BOOT_BASE
    if name == "E":    return b, b - W.RX + W.TXB
    if name == "E2":   return b + W.HOLDCHG, b + W.HOLDCHG - W.RX + W.TXB
    if name == "E2R":  return b + W.HOLDCHG + RAD, b + W.HOLDCHG + RAD - W.RX + W.TXB
    raise KeyError(name)


def job(a):
    name, v, s, cm, rm, ph = a
    base, peak = scen(name)
    r = W.sim(v, s, W.RS*rm, W.C0*cm, W.bursts(base, peak, 0.2, 0.010, 1.0 + ph/(4*W.F)), T=2.6)
    return name, v, r['va'], r['va_emf'], r['vmin']


def main():
    print("# BT1 charging from reset: re-check of lowline_dyn.py and rework.py boot state E (round 8, calculated)\n")
    print(f"HOLDCHG (U2 BT1 recharge, buffer.py) {W.HOLDCHG:.3f} W; rework BOOT_BASE {W.BOOT_BASE:.3f} W; "
          f"21 dBm burst rail {W.TXB:.3f} W; RX {W.RX:.3f} W; radar DARK bound {RAD*1e3:.2f} mW (sensitivity; the companion "
          "is held off at boot by FW-RADAR-BOOT-QUIET, so the radar column is conservative).\n")
    print("## 1. lowline_dyn.py start-up at 17.5 VAC (5 ohm source, C -20 %, R_S +5 %, eta 0.80, 50/60 Hz)\n")
    print("| Boot load | Rail W | V_bus min 330 uF | V_bus min 560 uF | margin to V_LL band top 19.05 V (330 uF) | margin to PF max 13.91 V (330 uF) |")
    print("|---|---|---|---|---|---|")
    for lab, pw, v330, v560 in lowline():
        print(f"| {lab} | {pw:.3f} | {v330:.2f} V | {v560:.2f} V | {v330-19.05:+.2f} V | {v330-13.91:+.2f} V |")
    print("\n## 2. rework.py boot state E, terminal VA, sliding 200 ms true RMS from 1 s (same corners as rework section 1)\n")
    jobs = [(nm, v, s, cm, rm, ph) for nm in ("E", "E2", "E2R") for (v, s) in W.SUP for cm, rm in W.CORN for ph in range(4)]
    with Pool() as pool:
        rows = pool.map(job, jobs, chunksize=4)
    labs = {"E": "E: boot/prejoin, BT1 inhibited (rework as written)",
            "E2": "E2: E + BT1 charging (now the reset default)",
            "E2R": "E2 + radar DARK bound"}
    print("| Case | " + " | ".join(f"{v} VAC" for v, _ in W.SUP) + f" | Worst terminal VA | Worst EMF VA | vs {LIM_NOW} VA (contract, from 1 s) | vs legacy {LIM_OLD} VA |")
    print("|---" * (len(W.SUP) + 5) + "|")
    for nm in ("E", "E2", "E2R"):
        per = {}
        for r in rows:
            if r[0] == nm: per[r[1]] = max(per.get(r[1], 0), r[2])
        wt = max(r[2] for r in rows if r[0] == nm); we = max(r[3] for r in rows if r[0] == nm)
        print(f"| {labs[nm]} | " + " | ".join(f"{per[v]:.3f}" for v, _ in W.SUP)
              + f" | **{wt:.3f}** | {we:.3f} | {LIM_NOW-wt:+.3f} | {LIM_OLD-wt:+.3f} |")
    vm = min(r[4] for r in rows if r[0] == "E2" and r[1] == 17.5)
    print(f"\nLowest bus in E2 at 17.5 VAC (4.0 ohm, fuse 0): {vm:.2f} V.")


if __name__ == "__main__":
    main()
