"""Round 10e: lowest v0 at which each layer alone contains a bolted short at every ESR, per FET [C]."""
import contextlib, io, os
os.environ.setdefault("NAMES", "AON5820"); os.environ.setdefault("GRID", "2,2")
with contextlib.redirect_stdout(io.StringIO()):
    import explore_r10e as X
D, C = X.D, X.C
X.CANDS["IDEAL"] = dict(ao=dict(pts=[(0.6, 0.010), (4.5, 0.010)], hot=1.0, vth=(0.2, 0.3, 0.4)),
                        fet=dict(mpn="ideal", idm=1e4, rjc=1.0, hot125=1.0, vgs_max=8.0), rja=1.0, cc=1.0)
esrs = [D.ESR_EOL0*j/8 for j in range(9)]
for n in ("AON5820", "DMN1019USN", "SIA414DJ", "IDEAL"):
    X.apply(n)
    for lay, ovr in (("A", False), ("A", True), ("B", False)):
        first_ok, last_bad, why = None, None, ""
        for k in range(0, 41):
            v0 = 2.20 + 0.02*k
            bad = [D.point(lay, v0, e, ovr) for e in esrs]
            bad = [b for b in bad if b["how"] != "pre-off" and not b["ok"]]
            if bad:
                last_bad = v0
                a, b_, ri = bad[0]["w"]["fail"]
                why = f"{ri['how']} i[{a:.2f},{b_:.2f}] lin {ri['lin']} t {ri['t']*1e3 if ri['t'] < X.INF else -1:.2f}ms hold {ri['hold']*1e3 if ri['hold'] < X.INF else -1:.2f}ms dTj {ri['dtj']:.0f}"
        D.hold_load(False)
        print(f"{n:11s} {lay}{'o' if ovr else ' '}: highest failing v0 {last_bad if last_bad is None else f'{last_bad:.2f}'} ({why})", flush=True)
