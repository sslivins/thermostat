"""Round 10f diagnostics (issue #9): what limits layer B's envelope [C, calculation only]."""
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import store_r10d as D
C, Q, S, INF = D.C, D.Q, D.S, D.INF
print("R_SH", D.R_SH_MIN, D.R_SH_MAX, "R_LIM", D.R_LIM_MIN, D.R_LIM_MAX, "R_EXT_MAX", D.R_EXT_MAX, "R_LOOP_GMIN", D.R_LOOP_GMIN,
      "ESR_EOL0", D.ESR_EOL0, "V_SHORT_MAX", D.V_SHORT_MAX)
print("TAU OC", Q.TAU, "OC i_trip", Q.OC["i_trip"], "g", Q.OC["g"], "tau2", Q.OC["g"][1]/(2*3.14159*Q.AMP["gbw"]))
print("LOT", S.LOT, "T_BURST", getattr(S, "T_BURST", None))
print("IG_A", D.IG_A, "TMIN_A", D.TMIN_A, "IG_B", D.IG_B, "TMIN_B", D.TMIN_B, "RB_SCB", D.RB_SCB)
print("I_HOLD10D", D.I_HOLD10D, "I_HOLD_N", D.I_HOLD_N, "DA", D.DA, "DB", D.DB)
print("BA", D.BA["uv"], D.BA.get("uv_rel"), "BB", D.BB["uv"], D.BB.get("uv_rel"))
print("AO", D.AO, "FET", {k: v for k, v in C.FET.items() if k != "zn"}, "DTJ_LIM", D.DTJ_LIM, "RJA_SS", D.RJA_SS)
print("VDD_LO", D.VDD_LO, "C_VDD_LO10C", C.C_VDD_LO10C, "Q_TMP", Q.Q_TMP_CONV)
for i in (0.6, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
    print(f"OC trip_time {i:.1f} A: {Q.trip_time(i)*1e3:.2f} ms")
for v0 in (2.22, 2.30, 2.40, 2.50, 2.60, 2.72, 2.80):
    for i in (1.0, 2.0, 3.0, 3.5):
        rb1, rb2, ra1, ra2, g = D._fet_chain(v0, i)
        print(f"v0 {v0:.2f} i {i:.1f}: vdd {C.vdd(v0):.3f} rb {rb1*1e3:.1f}/{rb2*1e3:.1f} ra {ra1*1e3:.1f}/{ra2*1e3:.1f} mOhm gmin {g:.3f}")
    for esr in (0.0, D.ESR_EOL0/2, D.ESR_EOL0):
        D.hold_load(False)
        lo, g = D.ilo(v0, esr)
        print(f"   esr {esr*1e3:.1f}m i_lo {lo:.2f} i_hi {D.i_hi_loop(v0, esr):.2f} holdB {C.vdd_hold('B', v0)*1e3:.2f} ms")
        w = D.sweep("B", lo, D.i_hi_loop(v0, esr), (v0,), (esr,))
        if w["fail"]:
            a, b, r = w["fail"]
            print(f"   B FAIL [{a:.2f},{b:.2f}] {r}")
