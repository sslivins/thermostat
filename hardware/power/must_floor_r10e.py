#!/usr/bin/env python3
"""Round 10e: Must vs the firmware/usable-window bottom (V_WORK) [C, calculation only]."""
import contextlib
import io
import os

with contextlib.redirect_stdout(io.StringIO()):
    import store_r10d as D

C, S = D.C, D.S
print(f"B_REL_MAX10B {C.B_REL_MAX10B:.3f}  UV_A {D.BA['uv']}  UV_B {D.BB['uv']}  rel_A {D.BA['uv_rel']}  rel_B {D.BB['uv_rel']}")
print(f"V_WORK {S.V_WORK}  V_END_SET {S.V_END_SET}  V_END_LATE {S.V_END_LATE:.4f}  T_REQ {S.T_REQ}  LED {S.LED_STORE_W:.4f} W @ {S.LED_STORE_CD}")
for vw in [float(x) for x in os.environ.get("VW", "2.50,2.55,2.60,2.65,2.70,2.75,2.80,2.85,2.90").split(",")]:
    S.V_WORK = vw
    S.V_END_SET = S.ceil_mv((vw + S.DRIFT_END)*(1 + S.ADC_REL) + S.ADC_ABS)
    S.V_END_LATE = S.stop_hi(S.V_END_SET)
    for c_ in (S._MUST, S._VRES, S._LOT_MEMO):
        c_.clear()
    vres = S.v_res(["HSH1840"])
    m = {(room, eta): S.must_t(room, eta)[0] - S.T_REQ for room in S.ROOM_MUST for eta in (0.80, 0.85)}
    print(f"V_WORK {vw:.2f}  V_END_SET {S.V_END_SET:.3f}  V_RES {vres:.2f}  Must-T_REQ eta0.80 15C {m[(15, 0.80)]:+.1f} 25C "
          f"{m[(25, 0.80)]:+.1f} | eta0.85 15C {m[(15, 0.85)]:+.1f} 25C {m[(25, 0.85)]:+.1f}", flush=True)
