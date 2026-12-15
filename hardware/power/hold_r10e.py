"""Round 10e: VDD_A hold in the override state vs v0, and the A-override envelope per v0 (9 ESRs) [C]."""
import contextlib, io, os
os.environ.setdefault("NAMES", "AON5820"); os.environ.setdefault("GRID", "2,2")
with contextlib.redirect_stdout(io.StringIO()):
    import explore_r10e as X
D, C = X.D, X.C
print(f"I_HOLD10D A {D.I_HOLD10D['A']*1e6:.1f} uA  I_HOLD_N A {D.I_HOLD_N['A']*1e6:.1f} uA  R_FEED {C.R_FEED}  VF_FEED {C.VF_FEED}  V_FUNC {C.V_FUNC}  drop {C.LDO33['drop']}  C_VDD_LO {C.C_VDD_LO10C*1e6:.2f} uF  Q_TMP {C.Q.Q_TMP_CONV*1e9:.1f} nC  R_OD {C.R_OD}")
for n in ("AON5820", "DMN1019USN"):
    X.apply(n)
    for k in range(0, 21):
        v0 = 2.20 + 0.02*k
        D.hold_load(True); ho = C.vdd_hold("A", v0); D.hold_load(False); hn = C.vdd_hold("A", v0)
        bad = []
        for esr in [D.ESR_EOL0*j/8 for j in range(9)]:
            r = D.point("A", v0, esr, True)
            if not r["ok"]:
                a, b, ri = r["w"]["fail"]
                bad.append(f"{esr*1e3:.0f}m[{a:.2f},{b:.2f}]{ri['how']} t{ri['t']*1e3 if ri['t'] < X.INF else -1:.3f} h{ri['hold']*1e3 if ri['hold'] < X.INF else -1:.3f} dTj{ri['dtj']:.0f}")
        print(f"{n} v0 {v0:.2f} hold ovr {ho*1e3:.3f} ms / normal {hn*1e3:.3f} ms  Ao fails {len(bad)} {bad[:2]}", flush=True)
