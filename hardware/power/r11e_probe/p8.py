import os, sys, math, time
sys.argv = ["p6"]
os.environ["DP"] = "0"
src = open("/w/p6.py").read().split("jobs = [")[0]
exec(src)
def ib_e(v):
    return 2 * 120e-6 + (v - min(VZG, v * 1e6 / 1.47e6)) / (470e3 * 0.99) + 2 * v / (1.0309e6 * 0.999) + v / (1.0232e6 * 0.998) + 330e-6 + 65e-6
ib = ib_e
def job(a):
    nm, v, s, cm, rm, ph = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0) + A.R_BP
    return a + sim_aux(v, s, rb, RW.C0 * cm, ld, T=2.6, vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0)
jobs = [(nm, v, s, cm, rm, ph) for nm in ("D", "B10", "E2") for v, s in RW.SUP for cm, rm in RW.CORN for ph in (0, 1, 2, 3)]
with Pool(5) as p:
    rr = p.map(job, jobs, chunksize=2)
for nm in ("D", "B10", "E2"):
    w = max((r for r in rr if r[0] == nm), key=lambda r: r[6])
    print(f"PCAP {VF.P_CAP} {nm}: {w[6]:.4f} ({(3.25-w[6])*1e3:+.1f}) pbulk46.67 {46.67*ib_e(46.67)*1e3:.1f} mW", flush=True)
