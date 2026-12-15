"""Round 10g evidence (#9): option (a) top-up after option (c). Single-value trims of the layer B UV/OV string that lower the
UV_B release max (restart margin) while keeping every 10c layer B window rule and not lowering UV_B min. Calculation only [C].
Imports store_r10c (unmodified). Run: docker run --rm --name elec-store-r10g-trim -v $PWD:/w -w /w python:3.12-slim
python trim_r10g.py"""
import contextlib
import io
import sys

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10c as C
R, S = C.R, C.S

LB = C.LB
r1, r2, r3, rfb = LB["r1"], LB["r2"], LB["r3"], LB["rfb"]
bd0 = LB["bd"]
print(f"LB r1 {r1:.0f} r2 {r2:.0f} r3 {r3:.0f} rfb {rfb:.0f}")
print("bands " + "; ".join(f"{k} {v[0]:.5f}/{v[1]:.5f}/{v[2]:.5f}" for k, v in bd0.items()))
print(f"B_REL_MAX10B {C.B_REL_MAX10B:.4f}")


def e192_near(x, n=4):
    out = set()
    for k in range(-60, 61):
        out.add(S.e96(x*1.002**k))
    return sorted(v for v in out if abs(v/x - 1) < 0.03)


def ok(bd):
    return C.ok_b10b(bd) and bd["uv"][0] >= bd0["uv"][0] - 1e-6


rows = []
for lab, vals in (("rfb", sorted(set(R.RFB_SET) | {rfb})), ("r1", e192_near(r1)), ("r2", e192_near(r2)), ("r3", e192_near(r3))):
    for v in vals:
        a = dict(r1=r1, r2=r2, r3=r3, rfb=rfb)
        a[lab] = v
        if a == dict(r1=r1, r2=r2, r3=r3, rfb=rfb):
            continue
        bd = C.bands10b(a["r1"], a["r2"], a["r3"], a["rfb"], leak=C.LEAK_B)
        d_rel = bd["uv_rel"][2] - bd0["uv_rel"][2]
        if d_rel < 0:
            why = [n for n, c in (("ov_lo", bd["ov"][0] >= R.V_FLOAT_MAX + 0.15), ("ov_hi", bd["ov"][2] <= R.CELL_VMAX - 0.005),
                                  ("uv_lo", bd["uv"][0] >= R.CELL_VMIN + 0.005), ("uv_hi", bd["uv"][2] <= 2.45),
                                  ("hyst", bd["uv_rel"][0] >= bd["uv"][2] + 0.01), ("uvmin_kept", bd["uv"][0] >= bd0["uv"][0] - 1e-6))
                   if not c]
            rows.append((lab, v, d_rel, bd, why))
rows.sort(key=lambda x: -x[2])            # smallest change first
print("\n| changed | value | d rel max mV | uv min/max | uv_rel min/max | ov min/max | fails |")
for lab, v, d, bd, why in rows[:40]:
    print(f"| {lab} | {v:.0f} | {d*1e3:+.3f} | {bd['uv'][0]:.5f}/{bd['uv'][2]:.5f} | {bd['uv_rel'][0]:.5f}/{bd['uv_rel'][2]:.5f} | "
          f"{bd['ov'][0]:.5f}/{bd['ov'][2]:.5f} | {','.join(why) or 'none'} |")
sys.stdout.flush()
