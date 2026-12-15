#!/usr/bin/env python3
"""H-VA-FAULT simplification study (lead decision #8 7693671887): quick model runs for docs/studies/va-fault-simplify.md.
STUDY ONLY: calculations, not measurements, not full proofs. Reuses the rev 8 models in va_fault_plan.py unchanged.

 A  S1 hardware-only latch (cleared only by a cold power-up): trip window per tolerance option, the worst legal normal
    filtered peak versus the filter time constant, the headroom over that peak, and the single-fault VA (from 1 s and
    in the first second) with the latch never clearing, per candidate design.
 B  S3 radar held off while the U90 enable is unconfirmed: state D with no island load around the enable, Wi-Fi at
    21 dBm (no TX cap), the island POR swept after a hardware delay; and the same with the cap kept.
Run with no arguments. Stdlib only."""
import os
os.environ.setdefault("PCAP", "1.30")   # rev 11 (va_rev11.py) sets 1.28 before import
import math
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import va_fault_plan as VF   # noqa: E402

RW, FS, BF, CR = VF.RW, VF.FS, VF.BF, VF.CR


def init():
    i_need = VF.P_CAP / VF.VMAX - 0.5 * BF.REST_DARK / VF.VMAX
    r_new = BF.pick_backstop(1.10 * i_need)
    VF.I_OS_MAX = BF.ios(r_new * 0.99)[2] / 1000
    VF.P_OS_NEW = VF.I_OS_MAX * VF.VMAX
    return r_new


# ---------------------------------------------------------------- A. trip window options
# relative errors (one-sided, worst case); nominal set so that trip max equals the target
OPTS = {
    "T0 rev 8 (TLV4041R5 0.5 V ±2 %, WSLP 1 % + TCR, INA186 1 %)":
        dict(vit=0.020, r96=VF.R96_TOL, g=VF.G_ERR, div=2 * VF.R_DIV_TOL, vos_v=VF.VOS, vsig=0.500),
    "T1 REF3125-referenced comparator at the amplifier output (no divider; ref 0.2 % + divider 0.2 % + comparator V_OS 2.5 mV at 1.2 V)":
        dict(vit=0.002 + 0.002 + 0.0025 / 1.2, r96=VF.R96_TOL, g=VF.G_ERR, div=0.0, vos_v=VF.VOS, vsig=1.2),
    "T2 = T1 + 0.5 % / 50 ppm shunt (R96 ±0.83 %)":
        dict(vit=0.002 + 0.002 + 0.0025 / 1.2, r96=0.005 + 50e-6 * 65, g=VF.G_ERR, div=0.0, vos_v=VF.VOS, vsig=1.2),
}


def ratio(o, i_nom=0.6):
    """trip max / trip min for a nominal trip current i_nom (A)."""
    vs = VF.R96 * i_nom                                  # V across the shunt at the nominal trip
    vos = o["vos_v"] / vs                                # amplifier V_OS as a fraction of the signal
    hi = (1 + o["vit"]) * (1 + o["div"]) / ((1 - o["g"]) * (1 - o["r96"])) + vos
    lo = (1 - o["vit"]) * (1 - o["div"]) / ((1 + o["g"]) * (1 + o["r96"])) - vos
    return hi / lo


def tau_set(tnom):
    return (tnom * (1 - VF.C_F_TOL) * (1 - VF.R_DIV_TOL), tnom, tnom * (1 + VF.C_F_TOL) * (1 + VF.R_DIV_TOL))


CASES = [
    ("N1", [(0.0, 0.010)], 0.003, 0.0, False, False),
    ("N2", [(0.0, 0.010)], 0.003, 0.0, True, False),
    ("N3", [(0.0, 0.010)], 0.003, 0.019, True, False),
    ("N4", [(0.0, 0.006), (0.095, 0.004)], 0.003, 0.019, True, False),
    ("N5", [(0.0, 0.005), (0.050, 0.005)], 0.003, 0.019, True, False),
    ("S1", [(0.0, 0.010)], 0.019, 0.019, True, False),
    ("S2", [(0.0, 0.010)], 0.003, 0.0, True, True),
]


def filt_peak_ss(wave, tau, dt=2e-5):
    """Filtered peak in the periodic steady state. VF.filt_peak starts the filter at wave(0) (a block start), which
    at τ ≥ 200 ms has not decayed by its 0.6 s measurement start and overstates the peak. Here the filter starts at
    the 200 ms period mean (the steady-state centre), runs 12 τ (≥ 1.4 s) to settle, and the U90 inrush of
    normal_wave (at t = 1.0 s) is re-timed by shifting the time origin so it falls after the settling run."""
    n = int(round(0.2 / dt))
    y = sum(wave(k * dt) for k in range(n)) / n
    ts = 0.2 * math.ceil(max(1.4, 12 * tau) / 0.2)        # settle a whole number of periods
    t0 = -ts                                              # wave time runs from -ts; the inrush stays at +1.0 s
    m = 0.0; k = 0
    T = 2.2
    while True:
        t = t0 + k * dt
        if t >= T:
            break
        x = wave(t % 0.2) if t < 0 else wave(t)
        y += (x - y) * dt / tau
        if t > 0.0 and y > m:
            m = y
        k += 1
    return m


def peaks(tnom):
    tmin = tau_set(tnom)[0]
    out = {}
    for nm, pat, txs, rs_, inr, rc in CASES:
        out[nm] = filt_peak_ss(VF.normal_wave(pat, txs, rs_, inr, rc), tmin)
    return out


def _peaks_job(t):
    init()
    return t, peaks(t)


def _sep_job(a):
    """A2b: the U90 enable inrush (I_OS max, 3 ms) moved to 1.0 s + d, not overlapping any TX block (+ guard g)."""
    nm, d, tnom = a
    init()
    _, pat, txs, rs_, inr, rc = [c for c in CASES if c[0] == nm][0]
    w0 = VF.normal_wave(pat, txs, rs_, False, rc)
    t0 = 1.0 + d

    def w(t):
        return w0(t) + (VF.I_OS_MAX if t0 <= t < t0 + 0.003 else 0.0)
    return nm, d, filt_peak_ss(w, tau_set(tnom)[0])


def sep_ok(nm, d, g=0.001):
    pat = [c for c in CASES if c[0] == nm][0][1]
    a, b = d - g, d + 0.003 + g
    return all(b <= o or a >= o + wd for off, wd in pat for o in (off, off + 0.2))


# ---------------------------------------------------------------- A3. single fault with the latch never clearing
def dc_run(p, T=3.2):
    f, st = VF.mk_oc(p)
    dt = 1 / (VF.F * VF.N); t = 0.0
    while t < T:
        f(t, 20.0); t += dt
    return st


def shapes_for(thr, tau):
    burst = (VF.TXB - VF.RX, 0.2, 0.010)
    rests = {"RX": (VF.REST_RX, []), "TX+RAD": (VF.REST_RX + VF.P_RAD_PK, [burst])}

    def rest_spec(key, t_f, pre=None):
        b, tr = rests[key]
        return (b if pre is None else pre, t_f, b, [(a, per, w, t_f) for a, per, w in tr])

    def bis(key, kind, per=None):
        lo, hi = 0.0, (VF.I_OS_MAX if kind == "const" else per)
        for _ in range(22):
            m = (lo + hi) / 2
            fa = ("const", m) if kind == "const" else ("pwm", (VF.I_OS_MAX, per, m))
            p = dict(rest=rest_spec(key, 1.0), fault=fa, t_f=1.0, oc=(thr, -1.0, tau, 1e9), ios=VF.I_OS_MAX)
            if dc_run(p, T=1.0 + max(2.2, 15 * tau))["n"] == 0: lo = m
            else: hi = m
        return lo
    sh = []
    for key in rests:
        sh.append((f"near {key}", key, ("const", bis(key, "const") * 0.9999), None))
        ir = (rests[key][0] + sum(a * w / per for a, per, w in rests[key][1])) / VF.VMAX
        for fl in (1.002, 1.02, 1.1, 1.5):
            ib = fl * thr - ir
            if 0 < ib < VF.I_OS_MAX:
                sh.append((f"slow {fl} {key}", key, ("const", ib), None))
        sh.append((f"hard {key}", key, ("const", VF.I_OS_MAX), None))
        for hf in (0.9999, 0.999, 0.998, 0.995):
            sh.append((f"extremal {hf} {key}", key, ("bang", thr * hf), BF.REST_DARK))
    for per in (0.020, 0.100, 0.200, 0.500, 1.000):
        for key in ("RX", "TX+RAD"):
            w = bis(key, "pwm", per)
            sh.append((f"pulsed {per * 1e3:.0f} ms {key} (w {w * 1e3:.1f} ms)", key, ("pwm", (VF.I_OS_MAX, per, w * 0.9999)), None))
    return sh, rest_spec


def fault_jobs(thr, rel, tau, design):
    sh, rest_spec = shapes_for(thr, tau)
    jobs = []
    for nm, key, fa, pre in sh:
        for ph_i in (0, 2):
            t_f = 1.0 + ph_i * 0.25 / VF.F
            p = dict(rest=rest_spec(key, t_f, pre), fault=fa, t_f=t_f, oc=(thr, rel, tau, 1e9, 0.0), ton=0.0, ios=VF.I_OS_MAX)
            for v, s, cm, rm in VF.corners():
                jobs.append(((design, nm), v, s, RW.RS * rm, RW.C0 * cm, ("oc", p), 1.0 + max(2.2, 12 * tau), 1.0, None, None, VF.PH4[ph_i]))
    return jobs


def fs_jobs():
    return [(v, s, 1.2, 0.95, 0.0, ph, tout, "fault") for tout in (None, 0.3, 0.5, 1.0) for (v, s) in RW.SUP for ph in range(8)]


def _fs_run(a):
    fsp, job = a
    VF._FSP = fsp
    orig = FS.load_factory
    FS.load_factory = VF._oc_factory
    keep = RW.P_OS
    RW.P_OS = VF.P_OS_NEW
    try:
        return FS.run(job)
    finally:
        FS.load_factory = orig; RW.P_OS = keep


# ---------------------------------------------------------------- B. state D under S3
def _d_s3(a):
    """S3: U90 EN at t_en = 1.5 + e (inrush I_OS max 3 ms), 10 ms bursts every 200 ms from t_en + tau. Island: off
    until t_en + b (b = None: no island at all in the run), then the rev 5 boot load and boot quiet and 1 Hz frames.
    cap: FW-WIFI-TXCAP-WIN rev 7 window [t_en - 0.21, t_en + 1.1] at 17 dBm; otherwise 21 dBm everywhere."""
    v, s, cm, rm, e, tau, b, cap, dp = a
    t_en = 1.5 + e
    T = 2.6 if b is None else max(2.6, t_en + b + 1.3)
    pc = VF.P_CAP + dp                                   # dp < 0: throttle ceiling lowered (backlight) for the run
    base = max(pc, VF.REST_RX)
    pk21 = max(pc, VF.REST_RX - VF.RX + VF.TXB)
    pk17 = max(pc, VF.REST_RX - VF.RX + VF.TXB17)
    off = t_en + tau
    extra = [(t_en, t_en + 0.003, VF.P_OS_NEW)]
    if b is not None:
        tb = t_en + b
        extra.append((tb, tb + 0.001, VF.C_ISL * CR.V_ISL * CR.V_IN / 0.001))
        extra.append((tb, tb + VF.T_BOOT_RUN, CR.mw(CR.I_MCU_RUN)))
        f0 = tb + VF.T_BQ_MIN
        while f0 < T:
            extra.append((f0, f0 + VF.T_FR, VF.P_RAD_PK)); f0 += VF.FR_PERIOD
    extra = tuple(extra)

    def f(t, vc):
        x = (t - off) % 0.2
        if 0 <= x < 0.010:
            st = t - x
            p = pk17 if (cap and t_en - VF.T_CAP_LEAD <= st <= t_en + 1.1) else pk21
        else:
            p = base
        for (t0, t1, add) in extra:
            if t0 <= t < t1:
                p += add
        return p
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, f, T=T)
    return (v, s, cm, rm, e, tau, b, cap, dp, r["va"])


SECTIONS = set(os.environ.get("SIMP", "A A3 B C").split())


# ---------------------------------------------------------------- C. cost and parts delta per option (frozen estimator)
def _row(line, ref, mpn, blk, pkg, p10, p100, joints, mfr="various", s="est"):
    return (line, ref, mpn, mfr, blk, pkg, p10, s, p100, s, "e", joints)


def _new(drop=(), qty=None, extra=()):
    """Rev 8 NEW list minus the lines in drop, with ref lists overridden by qty {line: refs}, plus extra rows."""
    out = []
    for r in VF.NEW:
        if r[0] in drop:
            continue
        if qty and r[0] in qty:
            refs, j = qty[r[0]]
            r = (r[0], refs) + r[2:11] + (j,)
        out.append(r)
    return out + list(extra)


J = {"SN74LVC1G74DCUR": 8, "SN74LVC1G08DBVR": 5, "SN74LVC1G11DBVR": 6, "SN74LVC1G32DBVR": 5, "SN74HC165PWR": 16,
     "TLV7011DCKR": 5}


def _opt(new, add):
    return new, add, sum(J[k] * v for k, v in add.items())


POR = _row("S1-POR", "U140", "TPS3839 class supervisor or RC + Schottky on U124 CLR_N [verify part]",
           "S1 cold power-up clear of U124 (V_SYS below POR)", "SOT-23-3", 0.30, 0.20, 3)
POR_C = _row("S1-POR2", "MISC40", "100 nF decap + 100 k pull-up (CLR_N)", "S1 POR clear passives", "0402", 0.01, 0.006, 4)
S2A = _row("S2-GATE", "MISC41", "V_RES reference divider from REF3125 (2 x 0.1 %), V_STORE divider (2 x 0.1 %), hysteresis R, 100 nF",
           "S2a store-low gate passives: U94 store boost EN = BL_EN_out AND STORE_OK", "0402", 0.07, 0.06, 12)
S1_MISC = ("OC10", ("MISC32", 30))          # R_T, R_D, T_UP pull-up and UI_ALLOW pull-down gone (38 -> 30 joints)

OPTIONS = {
    "Rev 8 (check: +62.69 / +31.34 / +12.60 / +6.95)": _opt(
        VF.NEW, dict(VF.ADD_QTY)),
    # S0 fixes: SUPPLY_SEEN-gated clear (one 1G08 input), cap-crossing inhibit is firmware, dark SHED-clear is firmware
    "S0 rev 8 + sketched fixes (+1 1G08 for the SUPPLY_SEEN clear gate)": _opt(
        VF.NEW, {**VF.ADD_QTY, "SN74LVC1G08DBVR": VF.ADD_QTY["SN74LVC1G08DBVR"] + 1}),
    # S1 alone: clocked clear, T_off timer, FORCE NAND3, SUP_AC_OK/T_UPA 2G08, TRIP_SEEN and SUPPLY_SEEN latches gone;
    # U132 POLL_ALLOW kept for the DU1 store bound but routed to the LED permit (BL_PERMIT = OC_OK AND POLL_ALLOW, +1 1G08);
    # U127 kept for STARVE_CLR (P1); U131 kept
    "S1 hardware-only latch (DU1 kept)": _opt(
        _new(drop=("OC6", "OC9", "OC12", "OC15", "OC16", "OC17"),
             qty={"OC3": ("U119", 5), "OC4": ("Q99", 3), "OC10": S1_MISC[1]}, extra=(POR, POR_C)),
        {"SN74LVC1G74DCUR": 2, "SN74LVC1G08DBVR": 2, "SN74LVC1G11DBVR": 1, "SN74HC165PWR": 1}),
    # S2a alone: U131 and STARVE_CLR gone; store-low gate added (TLV7011 STORE_OK comparator + 1G08: U94 EN = BL_EN_out AND
    # STORE_OK); clear machinery kept
    "S2a no store-driven backlight below V_RES (hardware gate)": _opt(
        _new(extra=(S2A,)),
        {**VF.ADD_QTY, "SN74LVC1G74DCUR": 3, "SN74LVC1G08DBVR": 2, "TLV7011DCKR": 1}),
    # S2b alone: the store never carries the backlight (U94 EN not driven from BL_EN_out; every shed is dark): U131 gone
    "S2b store never carries the backlight (no comparator)": _opt(
        _new(), {**VF.ADD_QTY, "SN74LVC1G74DCUR": 3}),
    "S3 radar off until the enable is confirmed (firmware only)": _opt(VF.NEW, dict(VF.ADD_QTY)),
    # S1 + S2a: also U132/C98/R_ext, U127 (all four bits gone), U131 and the POLL_ALLOW permit gate gone
    "S1 + S2a (+ S3)": _opt(
        _new(drop=("OC6", "OC9", "OC11", "OC12", "OC13", "OC14", "OC15", "OC16", "OC17"),
             qty={"OC3": ("U119", 5), "OC4": ("Q99", 3), "OC10": ("MISC32", 22)}, extra=(POR, POR_C, S2A)),
        {"SN74LVC1G74DCUR": 1, "SN74LVC1G08DBVR": 2, "SN74LVC1G11DBVR": 1, "SN74HC165PWR": 1, "TLV7011DCKR": 1}),
    "S1 + S2b (+ S3)": _opt(
        _new(drop=("OC6", "OC9", "OC11", "OC12", "OC13", "OC14", "OC15", "OC16", "OC17"),
             qty={"OC3": ("U119", 5), "OC4": ("Q99", 3), "OC10": ("MISC32", 22)}, extra=(POR, POR_C)),
        {"SN74LVC1G74DCUR": 1, "SN74LVC1G08DBVR": 1, "SN74LVC1G11DBVR": 1, "SN74HC165PWR": 1}),
}


def _t2(opt):
    """T2 trip window on an S1 option: U119 TLV4041R5 -> TLV7011 from a REF3125-referenced 0.1 % divider; R96 0.5 % 50 ppm."""
    new, add, aj = opt
    new = [r for r in new if r[0] != "OC3"]
    new = [(r[0], r[1], "0.5 % 50 ppm/K 20 mohm 1206 [verify MPN, e.g. WSLP1206R0200DxA]") + r[3:6] + (0.45, "est", 0.35, "est") + r[10:]
           if r[0] == "OC1" else r for r in new]
    new.append(_row("T2-DIV", "MISC42", "trip reference divider from REF3125, 2 x 0.1 %", "T2 comparator reference", "0402",
                    0.02, 0.02, 4))
    add = dict(add); add["TLV7011DCKR"] = add.get("TLV7011DCKR", 0) + 1
    return _opt(new, add)


OPTIONS["S1 with the T2 window"] = _t2(OPTIONS["S1 hardware-only latch (DU1 kept)"])
OPTIONS["S1 + S2a (+ S3) with the T2 window"] = _t2(OPTIONS["S1 + S2a (+ S3)"])


def cost_delta(new_rows, add_qty, add_joints):
    CR = VF.CR
    bt = CR._load_bt()
    rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    base, n0 = CR.allin(bt, rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    pat = [dict(r) for r in rows]
    found = {r["mpn"] for r in pat}
    assert all(k in found for k in add_qty), [k for k in add_qty if k not in found]
    done = set()
    for r in pat:
        if r["mpn"] in add_qty and r["mpn"] not in done:
            r["qty"] = str(int(r["qty"]) + add_qty[r["mpn"]]); done.add(r["mpn"])
    tmpl = {k: "" for k in rows[0].keys()}
    joints = add_joints
    for line, ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, var, j in new_rows:
        r = dict(tmpl)
        r.update({"line": line, "ref": ref, "qty": str(len(ref.split(","))), "variant": var, "block": blk, "mfr": mfr,
                  "mpn": mpn, "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100),
                  "src100": s100})
        pat.append(r)
        joints += j
    new, n1 = CR.allin(bt, pat, "e", bt.SMT_JOINTS_PER_UNIT["e"] + joints, bt.THT_JOINTS_PER_UNIT)
    nparts = sum(len(r[1].split(",")) for r in new_rows if not r[1].startswith("MISC")) + sum(add_qty.values())
    return {q: new[q] - base[q] for q in bt.QTYS}, n0, n1, joints, nparts, bt.QTYS


def main():
    r_new = init()
    print("# H-VA-FAULT simplification study numbers (va_simplify.py), STUDY ONLY\n")
    print(f"Calculations, not measurements. Reuses va_fault_plan.py rev 8 models unchanged ({VF.N} steps/cycle, Python "
          f"{sys.version.split()[0]}). RILIM {r_new} k, I_OS max {VF.I_OS_MAX * 1e3:.0f} mA. Rev 8 trip "
          f"{VF.ITR[0] * 1e3:.0f} / {VF.ITR[2] * 1e3:.0f} mA (min / max), τ {VF.TAU[0] * 1e3:.1f}–{VF.TAU[2] * 1e3:.1f} ms.\n")
    K = {}

    tmax0 = VF.ITR[2]
    rat_ = {nm[:2]: ratio(o) for nm, o in OPTS.items()}
    if "A" in SECTIONS:
        # ---- A1 tolerance options
        print("## A1. Trip window per tolerance option (trip max held at the rev 8 value)\n")
        print("| Option | trip max / trip min | trip min at trip max 623 mA |\n|---|---|---|")
        tmax0 = VF.ITR[2]
        rat = {}
        for nm, o in OPTS.items():
            rat[nm[:2]] = ratio(o)
            print(f"| {nm} | {rat[nm[:2]]:.4f} | {tmax0 / rat[nm[:2]] * 1e3:.0f} mA |")
        print(f"\nCheck: T0 model ratio {rat['T0']:.4f} vs rev 8 window {VF.ITR[2] / VF.ITR[0]:.4f}.\n")

        # ---- A2 peaks vs tau
        taus = [0.0302, 0.050, 0.075, 0.100, 0.150, 0.200, 0.300]
        with Pool() as pool:
            pk = dict(pool.map(_peaks_job, taus))
        print("## A2. Worst legal normal filtered peak versus the filter τ (at τ min = nominal × 0.95 × 0.999)\n")
        print("| τ nominal | N1 | N2 | N3 | N4 | N5 | worst legal (N) | S1 sens. | S2 stress | headroom T0 / T1 / T2 at trip max 623 | trip max needed for +15 % (T0 / T1 / T2) |\n|---|---|---|---|---|---|---|---|---|---|---|")
        for t in taus:
            p = pk[t]
            leg = max(v for k, v in p.items() if k.startswith("N"))
            hr = [tmax0 / rat[k] / leg - 1 for k in ("T0", "T1", "T2")]
            need = [1.15 * leg * rat[k] for k in ("T0", "T1", "T2")]
            print(f"| {t * 1e3:.1f} ms | " + " | ".join(f"{p[k] * 1e3:.1f}" for k in ("N1", "N2", "N3", "N4", "N5"))
                  + f" | **{leg * 1e3:.1f}** | {p['S1'] * 1e3:.1f} | {p['S2'] * 1e3:.1f} | "
                  + " / ".join(f"{h * 100:+.1f} %" for h in hr) + " | " + " / ".join(f"{n * 1e3:.0f}" for n in need) + " mA |")
            K[f"SIM-PK-{t * 1e3:.0f}"] = f"{leg * 1e3:.1f}"
        print()

    if "A2B" in SECTIONS or "A" in SECTIONS:
        print("## A2b. Worst legal normal filtered peak with the U90 enable inrush kept out of every TX block (τ nominal 30.2 ms)\n")
        print("The rev 8 legal set (A2) puts the 3 ms I_OS max inrush on a 21 dBm block start (conservative: FW-TX1 forbids it "
              "for S31-initiated enables, but a hardware AC-return enable can land anywhere). Here the inrush start d is swept "
              "1 ms steps over the 200 ms period, keeping ≥ 1 ms from any block; N1 (no inrush) is the floor.\n")
        ds = [x * 0.001 for x in range(200)]
        jobs = [(nm, d, 0.0302) for nm in ("N2", "N3", "N4", "N5") for d in ds if sep_ok(nm, d)]
        with Pool() as pool:
            rs = pool.map(_sep_job, jobs)
        print("| Case | worst peak, inrush separated | at d | headroom T0 / T1 / T2 at trip max 623 |\n|---|---|---|---|")
        wsep = 0.0
        for nm in ("N2", "N3", "N4", "N5"):
            r = max((x for x in rs if x[0] == nm), key=lambda x: x[2])
            wsep = max(wsep, r[2])
            print(f"| {nm} | {r[2] * 1e3:.1f} mA | {r[1] * 1e3:.0f} ms | "
                  + " / ".join(f"{tmax0 / rat_[k] / r[2] - 1:+.1%}" for k in ("T0", "T1", "T2")) + " |")
        print(f"\nWorst legal with the inrush separated: **{wsep * 1e3:.1f} mA** at τ min; +15 % needs trip min ≥ "
              f"{1.15 * wsep * 1e3:.0f} mA, i.e. trip max ≥ " + " / ".join(f"{1.15 * wsep * rat_[k] * 1e3:.0f}" for k in ("T0", "T1", "T2"))
              + " mA (T0 / T1 / T2).\n")
        K["SIM-PK-SEP-30"] = f"{wsep * 1e3:.1f}"
    if "A3" in SECTIONS:
        # ---- A3 candidate designs: single fault with the latch never clearing
        designs = [("D0 rev 8 window, τ 30.2 ms (latched)", 0.0302, tmax0),
                   ("D1 T0, τ 100 ms, trip max 623", 0.100, tmax0),
                   ("D2 T0, τ 150 ms, trip max 623", 0.150, tmax0),
                   ("D3 T1, τ 100 ms, trip max 600", 0.100, 0.600),
                   ("D4 T0, τ 100 ms, trip max 580", 0.100, 0.580),
                   ("D5 T0, τ 75 ms, trip max 623", 0.075, tmax0),
                   ("D6 T2, τ 30.2 ms, trip max 641 (+15 % with T2)", 0.0302, 0.641),
                   ("D7 T0, τ 30.2 ms, trip max 671 (+15 % with T0)", 0.0302, 0.671)]
        pick = os.environ.get("SIMP_D")
        if pick:
            designs = [d for d in designs if d[0][:2] in pick.split()]
        print("## A3. Single fault with an S1 latch (never clears; T_off = ∞), 24 corners × 2 onset phases, VA from 1 s\n")
        jobs = []
        dmeta = {}
        for dn, tn, thr in designs:
            tmax = tau_set(tn)[2]
            rel = thr * VF.IREL[1] / VF.ITR[2]
            dmeta[dn] = (tn, thr, tmax, rel)
            jobs += fault_jobs(thr, rel, tmax, dn)
        with Pool() as pool:
            res = pool.map(VF.bridge, jobs, chunksize=4)
        print(f"{len(jobs)} runs.\n")
        print("| Design | Worst VA from 1 s (shape) | near / extremal | hard | slow | pulsed | ≤ 5.1? |\n|---|---|---|---|---|---|---|")
        for dn, _, _ in designs:
            rr = [r for r in res if r["tag"][0] == dn]
            fam = {}
            wv, wn = 0.0, ""
            for r in rr:
                k = r["tag"][1].split()[0]
                fam[k] = max(fam.get(k, 0.0), r["va"])
                if r["va"] > wv: wv, wn = r["va"], r["tag"][1]
            ne = max(fam.get("near", 0), fam.get("extremal", 0))
            print(f"| {dn} | **{wv:.3f}** ({wn}) | {ne:.3f} | {fam.get('hard', 0):.3f} | {fam.get('slow', 0):.3f} | {fam.get('pulsed', 0):.3f} | {'yes' if wv <= 5.1 else '**NO**'} |")
            K[f"SIM-VA1S-{dn[:2]}"] = f"{wv:.3f}"
        print()

        # ---- A4 first second
        print("## A4. First second with the fault from the event (S1 latch, power-up force ignored)\n")
        print("| Design | hard | extremal | ≤ 17? |\n|---|---|---|---|")
        for dn, _, _ in designs:
            tn, thr, tmax, rel = dmeta[dn]
            out = []
            for kind in ("hard", "extremal"):
                fsp = dict(kind=kind, b=0.0, ios=VF.I_OS_MAX, oc=(thr, rel, tmax, 1e9))
                with Pool() as pool:
                    rr = pool.map(_fs_run, [(fsp, j) for j in fs_jobs()], chunksize=4)
                out.append(max(r[8] for r in rr))
            print(f"| {dn} | {out[0]:.2f} | {out[1]:.2f} | {'yes' if max(out) <= 17.0 else '**NO**'} |")
            K[f"SIM-FS-{dn[:2]}"] = f"{max(out):.2f}"
        print()

    if "B" in SECTIONS:
        # ---- B state D under S3
        print("## B. State D under S3 (no island load until t_en + b; b = — means no island in the run)\n")
        wc = (33.0, 0.5, 0.8, 0.95)
        es = [x * 0.0005 for x in range(17)]
        ts = [x * 0.003 for x in range(67)]
        bs = [None, 0.02, 0.10, 0.30, 0.60, 1.10]
        vk = [(cap, b, 0.0) for cap in (False, True) for b in bs] + [(False, None, -0.010), (False, None, -0.020), (False, None, -0.030)]
        jb = [wc + (e, t, b, cap, dp) for (cap, b, dp) in vk for e in es for t in ts]
        with Pool() as pool:
            rb = pool.map(_d_s3, jb, chunksize=8)
        best = {}
        for r in rb:
            k = (r[7], r[6], r[8])
            if k not in best or r[-1] > best[k][-1]:
                best[k] = r
        # refine and 24 corners at the worst point of each (cap, b)
        jr = []
        for (cap, b, dp), r in best.items():
            for de in (-0.00025, 0.0, 0.00025):
                for dt_ in (-0.0015, -0.00075, 0.0, 0.00075, 0.0015):
                    e = min(max(r[4] + de, 0.0), 0.008); t = min(max(r[5] + dt_, 0.0), 0.199)
                    for v, s, cm, rm in VF.corners():
                        jr.append((v, s, cm, rm, e, t, b, cap, dp))
        with Pool() as pool:
            rr = pool.map(_d_s3, jr, chunksize=8)
        for r in rr:
            k = (r[7], r[6], r[8])
            if r[-1] > best[k][-1]:
                best[k] = r
        print(f"Stage A {len(jb)} runs at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 (e 0–8 ms step 0.5 ms, burst τ 0–198 ms step 3 ms); "
              f"stage B {len(jr)} runs (fine step around each worst point × 24 corners).\n")
        print("| TX cap | Island POR b after EN | Throttle ceiling | Worst VA from 1 s | Margin to 3.25 | Worst point |\n|---|---|---|---|---|---|")
        for (cap, b, dp) in vk:
            if True:
                r = best[(cap, b, dp)]
                K[f"SIM-D-{'CAP' if cap else 'NOCAP'}-{'none' if b is None else int(b * 1e3)}-{int(dp * 1e3)}"] = f"{r[-1]:.5f}"
                print(f"| {'17 dBm window' if cap else 'none (21 dBm)'} | {'—' if b is None else f'{b:.2f} s'} | {'P_CAP' if dp == 0 else f'P_CAP {dp * 1e3:+.0f} mW'} | {r[-1]:.5f} | "
                      f"{(3.25 - r[-1]) * 1e3:+.1f} mVA | {r[0]} VAC, {r[1]} Ω, C ×{r[2]}, R_S ×{r[3]}, e {r[4] * 1e3:.2f} ms, τ {r[5] * 1e3:.2f} ms |")
        print()
    if "C" in SECTIONS:
        print("## C. Cost and parts delta per option (frozen estimator bom_totals.py variant e, live bom-v0.csv)\n")
        print("Estimates: the rev 8 NEW list and quantities edited per option (scripted below); new rows are 'est' prices. "
              "Parts = placed non-MISC parts added versus the baseline BOM.\n")
        print("| Option | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | Δ vs rev 8 (qty 1 / 100) | unique ext. parts | added SMT joints | added parts |\n|---|---|---|---|---|---|---|---|---|")
        ref = None
        for nm, (nr, aq, aj) in OPTIONS.items():
            d, n0, n1, j, npt, Q = cost_delta(nr, aq, aj)
            if ref is None:
                ref = d
            print(f"| {nm} | " + " | ".join(f"{d[q]:+.2f}" for q in Q) + f" | {d[Q[0]] - ref[Q[0]]:+.2f} / {d[Q[-1]] - ref[Q[-1]]:+.2f} | {n0} → {n1} | {j} | {npt} |")
            K[f"SIM-COST-{nm.split(' (')[0].replace(' ', '_')}"] = " / ".join(f"{d[q]:+.2f}" for q in Q)
        print()
    print("## Keys\n")
    for k, v in K.items():
        print(f"- {k}: {v}")


if __name__ == "__main__":
    main()
