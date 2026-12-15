#!/usr/bin/env python3
"""Round 10f checks (issue #9) [C, calculation only]:
  1. layer B: smallest C_VDD_B multiplier per SC_B guaranteed-trip current (hold >= 2 x clearing time);
  2. layer A normal with UV_A +0.066 V (10d chain, no boost);
  3. layer A override with R_VDD_A 1 k -> 220 ohm and the BAT54 VF at the override current (R_OD starvation fix by values);
  4. install-by with UV_A +0.066 V.
"""
import contextlib
import io
import math
import os

os.environ.setdefault("RUNS", "none")
with contextlib.redirect_stdout(io.StringIO()):
    import explore_r10f as X
D, C, S, INF = X.D, X.C, X.S, X.INF
esrs = [D.ESR_EOL0*j/8 for j in range(9)]
DU_A = 0.066

# ---- 1. layer B
uvb = D.BB["uv"][0]
vs_b = [uvb + 0.02*k for k in range(36)] + [3.0, 3.2, 3.4, 3.6, 3.8]
for g in (2.0, 1.8):
    for k in (1.0, 2.0, 3.0, 4.0, 6.0, 10.0):
        X.apply(K_CVDD_B=k, SCB_G=g, HOLD_K=2.0)
        f, w = X.floor_scan(esrs, vs_b)
        print(f"B SC_B guaranteed {g:.1f} A, C_VDD_B x{k:g}: fails {len(f)}; highest {X.fmt(w)}", flush=True)
        if not f:
            break
X.apply()


def a_scan(vs, ovr):
    fails, worst = [], None
    for v0 in vs:
        for e in esrs:
            p = D.point("A", v0, e, ovr)
            if p["how"] == "pre-off" or p["ok"]:
                continue
            a, b, ri = p["w"]["fail"]
            fails.append(v0)
            if worst is None or v0 >= worst[0]:
                worst = (v0, e, a, b, ri)
    D.hold_load(False)
    return fails, worst


# ---- 2. layer A normal, UV_A shifted
uva0 = tuple(D.BA["uv"])
D.BA["uv"] = tuple(x + DU_A for x in uva0)
vs_a = [D.BA["uv"][0] + 0.02*k for k in range(30)] + [3.0, 3.2, 3.4, 3.6, 3.8]
f, w = a_scan(vs_a, False)
print(f"A normal, UV_A {D.BA['uv'][0]:.4f}-{D.BA['uv'][2]:.4f}: fails {len(f)}; highest {X.fmt(w)}", flush=True)

# ---- 3. layer A override, R_VDD 220 ohm, VF at the override current
VF_BAT54 = lambda i: 0.24 + 0.08*math.log10(max(i, 1e-4)/1e-4)   # [S] Nexperia BAT54: <= 240 mV @ 0.1 mA, <= 320 mV @ 1 mA
for rfeed in (1000.0, 330.0, 220.0, 150.0):
    C.R_FEED = rfeed
    vf = VF_BAT54(D.I_HOLD10D["A"])
    C.VF_FEED = vf
    D._FC.clear(); D._ILO.clear()
    v_starve = C.V_FUNC + C.LDO33["drop"] + vf + rfeed*D.I_HOLD10D["A"]
    D.hold_load(True)
    holds = {v: C.vdd_hold("A", v)*1e3 for v in (2.20, 2.25, 2.30, 2.35)}
    D.hold_load(False)
    vs_o = [2.20 + 0.02*k for k in range(36)] + [3.0, 3.4, 3.8]
    f, w = a_scan(vs_o, True)
    print(f"A override R_VDD {rfeed:.0f} ohm, VF {vf:.3f} V at {D.I_HOLD10D['A']*1e6:.0f} uA: VDDF_A >= V_FUNC + drop down to "
          f"v0 {v_starve:.3f} V; override hold ms {', '.join(f'{v:.2f}: {h:.2f}' for v, h in holds.items())}; "
          f"fails {len(f)} (v0 {min(f) if f else 0:.2f}-{max(f) if f else 0:.2f}); highest {X.fmt(w)}", flush=True)
C.R_FEED, C.VF_FEED = 1000.0, 0.24
D._FC.clear(); D._ILO.clear()

# ---- 4. install-by
c_cold = S.combo(D.H)[0]*S.cold(0)[0]
for du in (0.0, DU_A):
    d_uv = c_cold*(2.90 - (uva0[2] + du + D.DA["w"]))/D.LEAK/86400
    print(f"install-by, UV_A +{du:.3f}: UV_A max {uva0[2] + du:.4f} V -> {d_uv:.1f} days (floor {math.floor(d_uv)} d)", flush=True)
