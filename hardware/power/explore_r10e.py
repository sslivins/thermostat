#!/usr/bin/env python3
"""Round 10e exploration (issue #9): FET candidates x UV floor shifts vs the 10d clearing envelope [C, calculation only]."""
import contextlib
import io
import os
import sys

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10d as D

C, R, AO, INF = D.C, D.R, D.AO, D.INF
FET = C.FET
BASE = dict(ao=dict(AO), fet=dict(FET), rja=D.RJA_SS, cc=C.C_CASE)
ZN_AON = FET["zn"]

CANDS = {
    "AON5820": None,
    "AON5820_vth0.7": dict(ao=dict(vth=(0.3, 0.55, 0.7))),
    "9926A": dict(ao=dict(pts=[(1.8, 0.042), (2.5, 0.033), (4.5, 0.026)], hot=1.15, vth=(0.3, 0.5, 0.8)),
                  fet=dict(mpn="9926A", idm=40.0, rjc=40.0, hot125=1.40, vgs_max=8.0), rja=110.0, cc=0.008),
    "DMN1019USN": dict(ao=dict(pts=[(1.2, 0.041), (1.5, 0.018), (1.8, 0.014), (2.5, 0.012), (4.5, 0.010)], hot=1.15,
                               vth=(0.35, 0.53, 0.8)),
                       fet=dict(mpn="DMN1019USN", idm=70.0, rjc=18.0, hot125=1.5, vgs_max=8.0), rja=96.0, cc=0.004),
    "SIA414DJ": dict(ao=dict(pts=[(1.2, 0.041), (1.5, 0.022), (1.8, 0.016), (2.5, 0.013), (4.5, 0.011)], hot=1.15,
                             vth=(0.35, 0.55, 0.8)),
                     fet=dict(mpn="SIA414DJ", idm=40.0, rjc=6.5, hot125=1.5, vgs_max=8.0), rja=80.0, cc=0.006),
}


def apply(name):
    AO.clear(); AO.update(BASE["ao"])
    FET.clear(); FET.update(BASE["fet"])
    D.RJA_SS, C.C_CASE = BASE["rja"], BASE["cc"]
    c = CANDS[name]
    if c:
        AO.update(c.get("ao", {}))
        FET.update(c.get("fet", {}))
        D.RJA_SS = c.get("rja", D.RJA_SS)
        C.C_CASE = c.get("cc", C.C_CASE)
    D.K_HOT_SS = FET["hot125"]/AO["hot"]
    D._FC.clear(); D._ILO.clear()


def isl(v0):
    lo, hi = 0.05, 60.0
    for _ in range(40):
        m = 0.5*(lo + hi)
        if INF in D._fet_chain(v0, m)[:4]:
            hi = m
        else:
            lo = m
    return lo


UVA0, UVB0 = tuple(D.BA["uv"]), tuple(D.BB["uv"])


def shift(da, db):
    D.BA["uv"] = tuple(x + da for x in UVA0)
    D.BB["uv"] = tuple(x + db for x in UVB0)


import inspect
D.OVR_FLOOR = float(os.environ.get("OVR_FLOOR", "2.20"))
exec(inspect.getsource(D.scan).replace("2.20 if ovr", "OVR_FLOOR if ovr"), D.__dict__)


def diag(lay, ovr, v0, esr):
    D.hold_load(ovr)
    i_lo, g = D.ilo(v0, esr)
    i_hi = D.i_hi_loop(v0, esr)
    w = D.sweep(lay, i_lo, i_hi, (v0,), (esr,))
    D.hold_load(False)
    if w["fail"]:
        a, b, r = w["fail"]
        print(f"    diag {lay}{'o' if ovr else ''} v0 {v0:.3f} esr {esr*1e3:.0f}m: i {i_lo:.2f}-{i_hi:.2f}; fail [{a:.2f},{b:.2f}] {r['how']} "
              f"t {r['t']*1e3 if r['t'] < INF else -1:.3f}ms p {r['p']:.2f} lin {r['lin']} hold {r['hold']*1e3 if r['hold'] < INF else -1:.3f}ms dtj {r['dtj']:.0f}", flush=True)
    else:
        print(f"    diag {lay}{'o' if ovr else ''} v0 {v0:.3f} esr {esr*1e3:.0f}m ok", flush=True)


ne, nv = (int(x) for x in os.environ.get("GRID", "9,7").split(","))
print(f"IG_A/1.1 {D.IG_A/1.1:.3f}  IG_B/1.1 {D.IG_B/1.1:.3f}  OC max {D.Q.OC['i_trip'][1]:.3f}  UVA {UVA0}  UVB {UVB0}  "
      f"I_PK_G {C.I_PK_G:.1f}", flush=True)
names = os.environ["NAMES"].split(",") if os.environ.get("NAMES") else list(CANDS)
shifts = [tuple(float(y) for y in x.split(":")) for x in (os.environ.get("SHIFTS", "0:0").split(","))]
for n in names:
    apply(n)
    print(f"\n== {n}: I_sl " + " ".join(f"{v:.2f}:{isl(v):.2f}" for v in (2.20, 2.25, 2.30, 2.35, 2.40, 2.45, 2.50, 2.60, 2.70, 2.80))
          + f"  pulse {FET['idm']/C.I_PK_G:.2f}x", flush=True)
    if os.environ.get("DIAG"):
        for lay, ovr, v0 in (("A", True, 2.20), ("A", True, 2.25), ("A", False, UVA0[0]), ("B", False, UVB0[0]), ("B", False, 2.40)):
            for esr in (0.0, D.ESR_EOL0/2, D.ESR_EOL0):
                diag(lay, ovr, v0, esr)
    for da, db in shifts:
        shift(da, db)
        out = []
        for lay, ovr in (("A", False), ("A", True), ("B", False)):
            r = D.scan(lay, ne, nv, ovr)
            vf = f"{r['v_fail'][0]:.3f}-{r['v_fail'][1]:.3f}" if r["fail"] else "-"
            out.append(f"{lay}{'o' if ovr else ''}: {len(r['fail'])}/{len(r['cell_fail'])} v {vf} dTj {r['dtj']:.0f}/{r.get('cell_dtj', 0):.0f}")
        print(f"  dUV_A {da:+.2f} dUV_B {db:+.2f} | " + " | ".join(out), flush=True)
    shift(0, 0)
