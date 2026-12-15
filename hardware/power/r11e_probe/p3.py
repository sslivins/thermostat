import os, sys, time, math
os.environ["R11D"] = "-"
sys.path.insert(0, "/w/hardware/power")
import va_rev11d as D
Cc, R10, RW, VF, A = D.Cc, D.R10, D.RW, D.VF, D.A
import vadp_rs
D.VS.init()
T0 = tuple(R10.TAU10)
print("TAU10", T0, "C_F", getattr(R10, "C_F", None), "NUIS_K", Cc.NUIS_K, flush=True)
wc = (33.0, 0.5, 0.8, 0.95)
pa, pb = 0.625 * math.pi, 0.095
for k in [float(x) for x in os.environ.get("KS", "1.0 0.68").split()]:
    R10.TAU10 = tuple(t * k for t in T0)
    t0 = time.time()
    best, tau, wmin = Cc.nuisance()
    s1 = max(v[3] for (nm, cls), v in best.items() if nm == "S1" and cls in ("cold", "warm", "steady"))
    allg = max(v[3] for (nm, cls), v in best.items() if cls in ("cold", "warm", "steady"))
    rt, rb, v, rth, w = Cc.trip_c(s1)
    ith = Cc.ith_of(w)
    r, _ = R10.dp_va(*wc, ith, R10.TAU10[2], pb, pa)
    print(f"k={k}: tau={R10.TAU10} S1g={s1*1e3:.2f} mA maxgated={allg*1e3:.2f} div {rt:.0f}/{rb:.0f} trip {w[0]*1e3:.2f}/{w[2]*1e3:.2f} ith {ith*1e3:.2f} DP {r['va_emf']:.4f} ({time.time()-t0:.0f}s)", flush=True)
