import os, sys, math, time
sys.argv = ["p6"]
os.environ["DP"] = "0"
src = open("/w/p6.py").read().split("jobs = [")[0]
exec(src)
CS = [float(x) for x in os.environ.get("CS", "1.0 0.82 0.67").split()]
MODES = {"g100": dict(rq150=100e3, gs150=100e3), "sink": None}
def ib_sink(v):
    return 2 * 120e-6 + (v - min(VZG, v * 1e6 / 1.22e6)) / (220e3 * 0.99) + 2 * v / (1.0309e6 * 0.999) + v / (1.0232e6 * 0.998) + 330e-6 + 65e-6
def job(a):
    nm, v, s, cm, rm, ph, c0, mode = a
    global ib
    ib = (lambda x: i_bulk(x, 100e3, 100e3)) if mode == "g100" else ib_sink
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0) + A.R_BP
    va, vm = sim_aux(v, s, rb, c0 * cm * 330e-6, ld, T=2.6, vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0)
    return a + (va, vm)
jobs = [("D", v, s, cm, rm, ph, c0, md) for v, s in RW.SUP for cm, rm in RW.CORN for ph in (0, 1, 2, 3) for c0 in CS for md in ("g100", "sink")]
t0 = time.time()
with Pool() as p:
    rr = p.map(job, jobs, chunksize=2)
print("P_CAP", VF.P_CAP)
for c0 in CS:
    for md in ("g100", "sink"):
        sel = [r for r in rr if r[6] == c0 and r[7] == md]
        w = max(sel, key=lambda r: r[8])
        print(f"C0x{c0} {md}: D {w[8]:.4f} ({(3.25-w[8])*1e3:+.1f}) at {w[1]} C{w[3]} R{w[4]} ph{w[5]}; bus17.5 min {min(r[9] for r in sel if r[1]==17.5):.3f}", flush=True)
print(f"{time.time()-t0:.0f}s")
