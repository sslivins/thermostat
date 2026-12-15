#!/usr/bin/env python3
"""Round 10f exploration (issue #9): what closes layer B's clearing envelope down to UV_B min [C, calculation only].

Knobs (all layer-B-only except the 'A_IDEAL' diagnostic):
  K_CVDD_B  C_VDD_B effective capacitance multiplier (hold-up)
  TAU_S     OC filter tau multiplier (R_D x C_D), with the false-trip margin it costs
  BOOST     layer-B gate drive: B pair gates from a doubled VDD_B (2 VDD_B - 2 VF, clamped) instead of VDD_B
  ORDER     'BA' (10d: B pair next to the sense string, A pair above it) or 'AB' (A pair next to the sense string)
  SCB_G     SC_B guaranteed-trip current override (diagnostic: what SC_B band would be needed)
  HOLD_K    required hold / clearing-time ratio (lead: >= 2 for the OC)
"""
import contextlib
import io
import itertools
import math
import os

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10d as D

C, Q, S, R, INF = D.C, D.Q, D.S, D.R, D.INF
BASE_TAU = tuple(Q.TAU)
BASE_IGB = D.IG_B
CFG = dict(K_CVDD_B=1.0, TAU_S=1.0, BOOST=None, ORDER="BA", SCB_G=None, HOLD_K=1.0, A_IDEAL=False)
VF_BOOST = 0.30     # BAT54S at the pump current, per diode [E]


def vdd_hold_k(layer, v_cell0):
    v0 = v_cell0 - C.VF_FEED - C.R_FEED*C.I_HOLD[layer]
    vend = C.V_FUNC + C.LDO33["drop"]
    if v0 <= vend:
        return 0.0
    k = CFG["K_CVDD_B"] if layer == "B" else 1.0
    q = C.C_VDD_LO10C*k*(v0 - vend) - Q.Q_TMP_CONV
    return max(q, 0.0)/C.I_HOLD[layer]


C.vdd_hold = vdd_hold_k


def vd_pair(pair, v0):
    vd = C.vdd(v0) - 0.01 - 0.12
    if pair == "B" and CFG["BOOST"]:
        vb = min(CFG["BOOST"], 2*C.vdd(v0) - 2*VF_BOOST)
        vd = max(vd, vb - 0.01 - 0.12)
    return vd


def fp(vd, base, i, ideal=False):
    if ideal:
        return 0.005, 0.005, vd - i*base
    g1 = vd - i*base
    r1 = D.r_fet_lo(g1)
    if r1 == INF:
        return INF, INF, g1
    r2 = r1
    for _ in range(60):
        g2 = vd - i*(base + r1 + r2)
        r2n = D.r_fet_lo(g2)
        if r2n == INF or abs(r2n - r2) < 1e-7:
            r2 = r2n
            break
        r2 = r2n
    else:
        r2 = INF
    return r1, r2, min(g1, vd - i*(base + r1 + r2) if r2 < INF else -1.0)


def chain(v0, i):
    base = D.R_SRC["DSG_B"]
    out, gmin = {}, INF
    for pair in CFG["ORDER"]:
        r1, r2, g = fp(vd_pair(pair, v0), base, i, ideal=(pair == "A" and CFG["A_IDEAL"]))
        out[pair] = (r1, r2)
        gmin = min(gmin, g)
        if INF in (r1, r2):
            for p2 in CFG["ORDER"]:
                out.setdefault(p2, (INF, INF))
            break
        base += r1 + r2
    return out["B"][0], out["B"][1], out["A"][0], out["A"][1], gmin


def i_lo_deg(v0, esr):
    r_fix = esr + D.R_EXT_MAX + D.R_SH_MAX + 2*D.R_LIM_MAX

    def resid(i):
        rb, rb2, ra, ra2, g = chain(v0, i)
        if INF in (rb, rb2, ra, ra2):
            return INF, g
        return i*(r_fix + rb + rb2 + ra + ra2) - v0, g

    lo, hi = 0.0, v0/r_fix
    for _ in range(48):
        mid = 0.5*(lo + hi)
        if resid(mid)[0] < 0:
            lo = mid
        else:
            hi = mid
    return lo, resid(lo)[1]


D._fet_chain = chain
D.i_lo_deg = i_lo_deg

_ie = D.interval_eval


def interval_eval(layer, a, b, vps, esrs):
    r = _ie(layer, a, b, vps, esrs)
    if r["t"] < INF and r["hold"] < INF and r["hold"] < CFG["HOLD_K"]*r["t"]:
        r["ok"] = False
    return r


D.interval_eval = interval_eval


def apply(**kw):
    CFG.update(dict(K_CVDD_B=1.0, TAU_S=1.0, BOOST=None, ORDER="BA", SCB_G=None, HOLD_K=1.0, A_IDEAL=False))
    CFG.update(kw)
    Q.TAU = (BASE_TAU[0]*CFG["TAU_S"], BASE_TAU[1]*CFG["TAU_S"])
    D.IG_B = BASE_IGB if CFG["SCB_G"] is None else CFG["SCB_G"]*1.1
    D._FC.clear()
    D._ILO.clear()


def i_norm(tau_s):
    lt = S.lot_tau
    S.lot_tau = lambda: (BASE_TAU[0]*tau_s, BASE_TAU[1]*tau_s)
    S._LOT_MEMO.clear()
    v = max(x[1] for x in S.lot_normal(0.80))
    S.lot_tau = lt
    S._LOT_MEMO.clear()
    return v


def floor_scan(esrs, vs):
    fails, worst = [], None
    for v0 in vs:
        for e in esrs:
            p = D.point("B", v0, e, False)
            if p["how"] == "pre-off" or p["ok"]:
                continue
            a, b, ri = p["w"]["fail"]
            fails.append(v0)
            if worst is None or v0 >= worst[0]:
                worst = (v0, e, a, b, ri)
    return fails, worst


def fmt(w):
    if not w:
        return "none"
    v0, e, a, b, r = w
    t = r["t"]*1e3 if r["t"] < INF else -1
    h = r["hold"]*1e3 if r["hold"] < INF else -1
    return (f"v0 {v0:.3f} esr {e*1e3:.0f}m [{a:.2f},{b:.2f}] {r['how']} lin {r['lin']} t {t:.2f}ms hold {h:.2f}ms "
            f"p {r['p']:.2f}W dTj {r['dtj']:.0f}")


if __name__ == "__main__":
    uvb = D.BB["uv"][0]
    esrs = [D.ESR_EOL0*j/8 for j in range(9)]
    vs = [uvb + 0.02*k for k in range(36)] + [3.0, 3.2, 3.4, 3.6, 3.8]
    print(f"UV_B min {uvb:.4f}; OC trip {Q.OC['i_trip']}; tau {BASE_TAU}; IG_B/1.1 {BASE_IGB/1.1:.3f}; "
          f"I_HOLD_N B {D.I_HOLD_N['B']*1e6:.1f} uA", flush=True)
    for ts in (1.0, 0.8, 0.6, 0.5, 0.4):
        print(f"OC tau x{ts}: worst normal filtered {i_norm(ts)*1e3:.0f} mA vs trip min {Q.OC['i_trip'][0]*1e3:.0f} mA "
              f"(margin {Q.OC['i_trip'][0]/i_norm(ts):.3f}, need 1.25)", flush=True)
    for v0 in (uvb, 2.30, 2.40, 2.60, 2.80):
        D.hold_load(False)
        print(f"VDD_B hold at v0 {v0:.3f}: {C.vdd_hold('B', v0)*1e3:.2f} ms (x1 C)", flush=True)
    runs = [
        dict(),
        dict(HOLD_K=2.0),
        dict(K_CVDD_B=4.0, HOLD_K=2.0),
        dict(K_CVDD_B=10.0, HOLD_K=2.0),
        dict(K_CVDD_B=10.0, TAU_S=0.8, HOLD_K=2.0),
        dict(BOOST=3.6, HOLD_K=2.0),
        dict(BOOST=3.6, K_CVDD_B=10.0, HOLD_K=2.0),
        dict(BOOST=5.0, K_CVDD_B=10.0, HOLD_K=2.0),
        dict(BOOST=3.6, K_CVDD_B=10.0, ORDER="AB", HOLD_K=2.0),
        dict(BOOST=5.0, K_CVDD_B=10.0, ORDER="AB", HOLD_K=2.0),
        dict(BOOST=5.0, K_CVDD_B=10.0, A_IDEAL=True, HOLD_K=2.0),
        dict(K_CVDD_B=10.0, SCB_G=2.0, HOLD_K=2.0),
        dict(K_CVDD_B=10.0, SCB_G=1.6, HOLD_K=2.0),
        dict(BOOST=3.6, K_CVDD_B=10.0, SCB_G=2.0, HOLD_K=2.0),
        dict(BOOST=3.6, K_CVDD_B=4.0, SCB_G=1.6, HOLD_K=2.0),
        dict(K_CVDD_B=4.0, SCB_G=1.6, HOLD_K=2.0),
    ]
    sel = os.environ.get("RUNS")
    for k, kw in enumerate(runs):
        if sel and str(k) not in sel.split(","):
            continue
        apply(**kw)
        f, w = floor_scan(esrs, vs)
        print(f"run {k} {kw}: B fails {len(f)}; highest {fmt(w)}", flush=True)
