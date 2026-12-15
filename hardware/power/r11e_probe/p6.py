import os, sys, time, math
os.environ["R11D"] = "-"
sys.path.insert(0, "/w/hardware/power")
import va_rev11d as D
from multiprocessing import Pool
Cc, R10, RW, VF, A, B, R11 = D.Cc, D.R10, D.RW, D.VF, D.A, D.B, D.R11
import vadp_rs
D.VS.init()
print("P_CAP", VF.P_CAP, "RW", RW.P_CAP, flush=True)
VZG = 11.4
def i_bulk(v, rq150=100e3, gs150=100e3, rq162=220e3, gs162=1e6):
    q150 = 2 * (v - min(VZG, v * gs150 / (gs150 + rq150))) / (rq150 * 0.99)
    q162 = (v - min(VZG, v * gs162 / (gs162 + rq162))) / (rq162 * 0.99)
    return q150 + q162 + 2 * v / (1.0309e6 * 0.999) + v / (1.0232e6 * 0.998) + 330e-6 + 5e-6 + 10e-6 + 50e-6
def i_line(vt):
    a = abs(vt)
    return max(0.0, (a - 4.4) / (22e3 * 0.99)) + a / ((261e3 + 32.4e3) * 0.999) + a / 0.99e6
def irms_line(vrms, n=2000):
    s = 0.0
    for k in range(n):
        s += i_line(math.sqrt(2) * vrms * math.sin(math.pi * (k + 0.5) / n)) ** 2
    return math.sqrt(s / n)
GATE = dict(rq150=float(os.environ.get("RQ150", "100e3")), gs150=float(os.environ.get("GS150", "100e3")))
def ib(v): return i_bulk(v, **GATE)
def sim_aux(vrms, rext, rb, C, load, T, n=RW.N, vc0=None, t_meas=1.0, win=0.2, rs=0.08):
    w = 2 * math.pi * RW.F; dt = 1 / (RW.F * n); R = rext + rb
    vc = (RW.SQ2 * vrms - 2 * RW.VD - 1.0) if vc0 is None else vc0
    Kk = int(T * RW.F * n); W = int(round(win * RW.F * n)); k0 = int(t_meas * RW.F * n)
    ci = [0.0] * (Kk + 1); cv = [0.0] * (Kk + 1); vmin = 1e9
    for k in range(Kk):
        t = k * dt
        vs = RW.SQ2 * vrms * math.sin(w * t)
        i = max((abs(vs) - 2 * RW.VD - vc) / R, 0.0)
        vt = abs(vs) - i * rext
        ip = (vt - RW.V_PFB_D) / RW.R_PFB if vt > RW.V_PFB_D else 0.0
        it = i + ip + i_line(vt)
        pw = load(t, vc)
        if vc > 5.0:
            pin = pw / RW.ETA; d = vc * vc - 4 * rs * pin
            il = (vc - math.sqrt(d)) / (2 * rs) if d > 0 else vc / (2 * rs)
            il += ib(vc)
        else:
            il = 0.0
        vc += (i - il) * dt / C
        ci[k + 1] = ci[k] + it * it; cv[k + 1] = cv[k] + vt * vt
        if k >= k0: vmin = min(vmin, vc)
    va = 0.0
    for k in range(k0, Kk - W + 1):
        va = max(va, math.sqrt((ci[k + W] - ci[k]) / W) * math.sqrt((cv[k + W] - cv[k]) / W))
    return va, vmin
def s3job(a):
    nm, v, s, cm, rm, ph, aux = a
    base, peak, per, blen, extra, _ = RW.scen(nm, VF.P_CAP)
    ld = RW.bursts(base, peak, per, blen, 1.0 + ph / (4 * RW.F), extra)
    rb = RW.RS * rm + (RW.RF_MAX if v == 17.5 else 0.0) + A.R_BP
    if aux:
        va, vm = sim_aux(v, s, rb, RW.C0 * cm, ld, T=2.6, vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0)
    else:
        r = D.sim_rs(v, s, rb, RW.C0 * cm, ld, T=2.6, vc0=math.sqrt(2) * v - 2 * RW.VD - 1.0); va, vm = r["va"], r["vmin"]
    return a + (va, vm)
jobs = [(nm, v, s, cm, rm, ph, ax) for nm in ("D", "B10", "E2") for v, s in RW.SUP for cm, rm in RW.CORN for ph in (0, 2) for ax in (False, True)]
t0 = time.time()
with Pool() as p:
    rr = p.map(s3job, jobs, chunksize=2)
for nm in ("D", "B10", "E2"):
    for ax in (False, True):
        sel = [r for r in rr if r[0] == nm and r[6] == ax]
        w = max(sel, key=lambda r: r[7])
        print(f"S3 {nm} aux={ax}: {w[7]:.4f} ({(3.25 - w[7]) * 1e3:+.1f}) at {w[1]} VAC C{w[3]} R{w[4]}; bus17.5 {min(r[8] for r in sel if r[1] == 17.5):.3f}", flush=True)
print("pbulk@46.67 mW", 46.67 * ib(46.67) * 1e3, "@23", 23 * ib(23) * 1e3, "irms_line33", irms_line(33) * 1e3, "17.5", irms_line(17.5) * 1e3, f"({time.time() - t0:.0f}s)", flush=True)
if os.environ.get("DP", "1") == "1":
    best, tau, wmin = Cc.nuisance()
    s1 = max(v[3] for (nm, cls), v in best.items() if nm == "S1" and cls in ("cold", "warm", "steady"))
    rt, rb, v, rth, w = Cc.trip_c(s1)
    ith = Cc.ith_of(w)
    wc = (33.0, 0.5, 0.8, 0.95); pa, pb = 0.625 * math.pi, 0.095
    r, _ = R10.dp_va(*wc, ith, R10.TAU10[2], pb, pa)
    vb = math.sqrt(2) * 33 - 2 * A.VD_MIN
    paux = vb * ib(vb)
    rest0 = VF.REST_RX
    VF.REST_RX = rest0 + RW.ETA * paux
    r2, _ = R10.dp_va(*wc, ith, R10.TAU10[2], pb, pa)
    VF.REST_RX = rest0
    dl = 33.0 * irms_line(33.0)
    print(f"S1g {s1*1e3:.2f} div {rt:.0f}/{rb:.0f} trip {w[0]*1e3:.2f}/{w[2]*1e3:.2f} ith {ith*1e3:.2f} DP {r['va_emf']:.4f} +bulkaux {r2['va_emf']:.4f} +line {dl*1e3:.1f} mVA -> {r2['va_emf']+dl:.4f} ({time.time()-t0:.0f}s)", flush=True)
