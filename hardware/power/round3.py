"""Gate 2a delta round 3 (review #3 7640720581, six findings; parts-selection v0.9 section 19).
Calculations, not measurements. Stdlib only. Imports rework.py (bridge, loads, F1 data), buffer.py (throttle,
charger, boost), round2.py (hold-up model, TX table) and firstsec.py (event model, diode sensitivity).

Sections
 1. L5 (finding 2): dynamic UI-branch model (total-current throttle + foldback with lag, V_BR node with C_VBR,
    hysteretic charger, boost on/off by store state, hardware shed), full line-phase sweep with RX counted as
    radio-active time at the TX bound, zero-store entry, refill and the shed/re-arm voltage budget.
 2. O18 (finding 1): whole partial-fault range x line voltage; thermal-dominance bound; pre-R_S floating crowbar
    clearing current incl. firing angle and asymmetric faults; F1-only residual for latent protective-path faults;
    no-trip margin with detector error and repeated warm returns.
 3. Hold-up thresholds (finding 3): I_CHG +20 %, admission samples with charging stopped, revised off / ready.
 4. PFB truth table corrected (finding 3): MODE = auto on loss, timer start = HOLD_TRIP, default bias.
 5. First-second (finding 4): I^2t arithmetic and the bridge-drop sensitivity.

Run: python round3.py [steps_per_cycle]  (default 400).  R3ONLY=<n> runs one section.
"""
import math, os, sys
from multiprocessing import Pool
os.environ.setdefault("PCAP", "1.30")
import rework as W
import buffer as B
import round2 as R2
import firstsec as FS

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
F = 60; SQ2 = math.sqrt(2)

# ============================================================== 1. L5 dynamic model
VT = 16.5*(1 + B.VLL_ERR)                       # LL_SHED threshold, band top (16.6188 V)
V0_FB = VT*B.FB0_K*(1 + B.FB_REL); V1_FB = V0_FB*B.FB1_K/B.FB0_K
_e = B.throttle(W.P_CAP)[3]
IMIN = W.P_CAP/B.VBUCK_MAX/(1 + _e)*(1 - _e)    # throttle total-current limit, minimum
MA45 = R2.CD_DEG*21.0/80.0                      # 11.8 mA [E: linear UX point]
P_LED = MA45/1000*6.8/0.83                      # LED driver input W at V_BR
V_LINE = B.V_BR_LMIN                            # V_BR when the branch is not current-limited (3.30 V worst)
V_CHG_ON, V_CHG_OFF = 3.22, 3.17                # U95 charger gate (energy-buffer v0.4)
I_CHG_MAX = B.I_CHG[2]                          # 165 mA
V_IN_MIN_LED = 2.70                             # TPS61169 V_IN min [verify SLVSB66, H-L5b]
V_SUP_MIN = B.V_SUP_MIN
REST_DEG = W.REST_AWAKE - W.TXAVG               # awake, CHG_INH held (ruling (a)), radio idle
ROWS = (("Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap)", 299), ("802.15.4 19 dBm row (bounds 17)", 310),
        ("BLE 20 dBm row (bounds 14-16; no row between 11 and 20)", 340), ("802.11b 21 dBm (prohibited: 11b off)", 377))
PATS = (("1 x 5 ms", 0.005, 1, 0.0), ("2 x 5 ms, gap 50 ms", 0.005, 2, 0.050), ("2 x 5 ms, gap 95 ms", 0.005, 2, 0.095),
        ("1 x 10 ms (round-2 FW-TX1 worst; now prohibited)", 0.010, 1, 0.0),
        ("3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited)", 0.005, 3, 0.050))
NPH = 24


def l5_run(a):
    ma, blk, nb, gap, ph, store_on, cvbr, vbk, tau_thr, tau_f, rx_ma, n, chg_en = a
    rb = W.RS*1.05 + W.RF_MAX; C = W.C0*0.8; R = W.R_EXT_LOW + rb
    w = 2*math.pi*F; dt = 1/(F*n)
    T0, T = 1.0, 2.2
    off = T0 + ph/(NPH*F)
    inc = R2.inc_of(ma); rx = R2.inc_of(rx_ma) if rx_ma else 0.0
    vc = SQ2*17.5 - 2*W.VD - 1.0; vf = vc; vbr = V_LINE; alw = 0.0; chg = False
    shed = None; vmin = 1e9; vbrmin = 1e9; qchg = 0.0; e_st = 0.0; tm = 0.0
    for k in range(int(T*F*n)):
        t = k*dt
        x = (t - off) % 0.2
        act = (t >= off) and any(0 <= x - j*gap < blk for j in range(nb))
        prest = REST_DEG + (inc if act else (rx if t >= off else 0.0))
        vs = SQ2*17.5*abs(math.sin(w*t))
        i = (vs - 2*W.VD - vc)/R
        if i < 0: i = 0.0
        vf += (vc - vf)*dt/tau_f
        frac = min(1.0, max(0.0, (vf - V0_FB)/(V1_FB - V0_FB)))
        tgt = max(0.0, IMIN*frac - prest/vbk)
        if shed is not None: tgt = 0.0
        alw += (tgt - alw)*min(1.0, dt/tau_thr)
        if shed is not None: alw = 0.0
        if (chg and vbr < V_CHG_OFF) or not chg_en: chg = False
        elif not chg and vbr > V_CHG_ON and chg_en: chg = True
        dem = (P_LED/vbr if vbr > 2.5 else 0.0) + (I_CHG_MAX if chg else 0.0)   # TPS61169 UVLO [E]
        ib = alw if vbr < V_LINE - 1e-6 else min(alw, dem)
        ibst = 0.0
        dv = (ib - dem)*dt/cvbr
        vn = vbr + dv
        if store_on and vn < V_SUP_MIN:
            ibst = (V_SUP_MIN - vbr)*cvbr/dt + dem - ib
            vn = V_SUP_MIN
        vbr = max(0.0, min(V_LINE, vn))
        pw = prest + ib*vbk
        il = (pw/W.ETA)/vc
        vc += (i - il)*dt/C
        if t >= T0:
            vmin = min(vmin, vc)
            if shed is None: vbrmin = min(vbrmin, vbr)
            if shed is None and vc < VT: shed = t - T0
            qchg += (I_CHG_MAX if chg else 0.0)*dt; e_st += ibst*vbr*dt; tm += dt
    return (a, vmin - VT, vbrmin, shed, qchg/tm, e_st/tm)


def sweep(base, phs=range(NPH)):
    with Pool() as p:
        rows = p.map(l5_run, [base[:4] + (ph,) + base[5:] for ph in phs], chunksize=1)
    wm = min(rows, key=lambda r: r[1]); wb = min(rows, key=lambda r: r[2])
    return wm[1], wm[0][4], wb[2], wb[0][4], any(r[3] is not None for r in rows), min(r[4] for r in rows), max(r[5] for r in rows)


def section1():
    print("## 1. L5: dynamic UI-branch model, full phase sweep, zero-store entry (finding 2)\n")
    print(f"Corner: 17.5 VAC EMF / {W.R_EXT_LOW} ohm, F1 bound {W.RF_MAX:.2f} ohm, R_S +5 %, C_bulk -20 %, {N} steps/cycle, "
          f"60 Hz. LL_SHED on the instantaneous bus at the band top **{VT:.4f} V**; a shed latches the branch off for the "
          f"rest of the run (counted as a failure). Throttle: total buck-output current <= I_CAP,min {IMIN*1000:.1f} mA x "
          f"foldback(bus), foldback zero {V0_FB:.3f} V, full {V1_FB:.3f} V, on the bus filtered with tau_f; the branch gets "
          "the remainder after REST + radio, following its target with tau_thr (INA186/OPA388/Q90 loop [E, H-L5b]). "
          f"V_BR node: branch current-limited below {V_LINE} V, LED driver input {P_LED*1000:.1f} mW constant power "
          f"({R2.CD_DEG} cd/m2, {MA45:.1f} mA), charger BQ25173 at I_CHG max {I_CHG_MAX*1000:.0f} mA gated by U95 "
          f"(on > {V_CHG_ON} V, off < {V_CHG_OFF} V), boost TPS61021A holds V_BR >= V_SUP,min {V_SUP_MIN:.3f} V only when "
          f"the store is >= V_CUT (else BUF_LOW: boost off). **UI-store charging inhibited for the whole degraded session (UI_CHG_INH, new; round-3 design)** except where a row says otherwise. REST = awake, CHG_INH held, radio idle = {REST_DEG:.3f} W. "
          "Radio-active blocks (TX, RX or scan, any radio) at the datasheet row current x 3.3 V x 1.10, repeated every "
          f"200 ms; first block start swept over {NPH} points of the 16.67 ms line cycle (200 ms = 12 cycles, so each "
          "run has one fixed phase). Simulated 1.0-2.2 s.\n")
    print("Pass at zero store (no reserve) = no shed AND V_BR >= 2.70 V (TPS61169 V_IN min [verify SLVSB66]). With the "
          "store >= V_CUT the boost holds V_BR, so pass = no shed.\n")
    VB = (("bus-side (VBUCK max)", B.VBUCK_MAX), ("LED-side (VBUCK min)", B.VBUCK_MIN))

    print("### 1a0. Counterexample: UI-store charger left active (round-2 design), zero store, C_VBR 1000 uF\n")
    print("| Row | Pattern | Basis | Worst bus margin V | Shed? |\n|---|---|---|---|---|")
    for rn, ma in ROWS[:3]:
        for vn, vbk in VB:
            m, pm, vb, pb, sh, _, _ = sweep((ma, 0.005, 1, 0.0, 0, False, 1000e-6, vbk, 2e-4, 1e-3, 0, N, True))
            print(f"| {rn} | 1 x 5 ms | {vn} | {m:+.3f} ({pm}) | {'**yes**' if sh else 'no'} |", flush=True)
    print("\nWith the charger taking the surplus, the bus sits at the foldback equilibrium (valley ~17.8 V) before each "
          "block, so even a 5 ms block at the Wi-Fi row sheds at some phases although the throttle cuts the branch to zero "
          "within the block. Hence UI_CHG_INH: in a degraded session the bus keeps its no-charger headroom.\n")
    print("### 1a. Radio pattern x row current, zero store, UI_CHG_INH, C_VBR 1000 uF, tau_thr 0.2 ms, tau_f 1 ms\n")
    print("| Row | Pattern | Converter basis | Worst bus margin to shed V (phase) | Min V_BR V (phase) | Shed? | V_BR >= 2.70? | Pass |\n|---|---|---|---|---|---|---|---|")
    res = {}
    for rn, ma in ROWS:
        for pn, blk, nb, gap in PATS:
            for vn, vbk in VB:
                m, pm, vb, pb, sh, _, _ = sweep((ma, blk, nb, gap, 0, False, 1000e-6, vbk, 2e-4, 1e-3, 0, N, False))
                ok = (not sh) and vb >= V_IN_MIN_LED
                res[(ma, pn, vn)] = (m, vb, ok)
                print(f"| {rn} | {pn} | {vn} | {m:+.3f} ({pm}) | {vb:.3f} ({pb}) | {'**yes**' if sh else 'no'} | "
                      f"{'yes' if vb >= V_IN_MIN_LED else '**no**'} | {'pass' if ok else '**FAIL**'} |", flush=True)

    print("\n### 1b. C_VBR needed at zero store (legal pattern 2 x 5 ms, gap 50 ms; LED-side basis)\n")
    print("| C_VBR | Row 299 mA min V_BR | Row 310 | Row 340 | All >= 2.70? |\n|---|---|---|---|---|")
    for cv in (220e-6, 470e-6, 680e-6, 1000e-6, 1500e-6):
        vals = []
        for _, ma in ROWS[:3]:
            vals.append(sweep((ma, 0.005, 2, 0.050, 0, False, cv, B.VBUCK_MIN, 2e-4, 1e-3, 0, N, False))[2])
        print(f"| {cv*1e6:.0f} uF | {vals[0]:.3f} | {vals[1]:.3f} | {vals[2]:.3f} | {'yes' if min(vals) >= V_IN_MIN_LED else 'no'} |", flush=True)

    print("\n### 1c. Loop-speed sensitivity (2 x 5 ms gap 50, row 340 mA, zero store, C_VBR 1000 uF)\n")
    print("| tau_thr | tau_f | Basis | Bus margin V | Min V_BR V | Pass |\n|---|---|---|---|---|---|")
    for tt in (2e-4, 1e-3, 3e-3):
        for tf in (1e-3, 5e-3):
            for vn, vbk in VB:
                m, _, vb, _, sh, _, _ = sweep((340, 0.005, 2, 0.050, 0, False, 1000e-6, vbk, tt, tf, 0, N, False))
                print(f"| {tt*1e3:g} ms | {tf*1e3:g} ms | {vn} | {m:+.3f} | {vb:.3f} | {'pass' if (not sh and vb >= V_IN_MIN_LED) else '**FAIL**'} |", flush=True)

    print("\n### 1d. RX between blocks (counterexamples for the rule), row 299 mA, 2 x 5 ms gap 50, zero store, C_VBR 1000 uF\n")
    print("| Continuous load between blocks | Basis | Bus margin V | Min V_BR V | Pass |\n|---|---|---|---|---|")
    for nm, rx in (("Wi-Fi RX 117 mA (PS_NONE / listen)", 117), ("BLE scan ~100 mA [E]", 100), ("none (rule)", 0)):
        for vn, vbk in VB:
            m, _, vb, _, sh, _, _ = sweep((299, 0.005, 2, 0.050, 0, False, 1000e-6, vbk, 2e-4, 1e-3, rx, N, False))
            print(f"| {nm} | {vn} | {m:+.3f} | {vb:.3f} | {'pass' if (not sh and vb >= V_IN_MIN_LED) else '**FAIL**'} |", flush=True)

    print("\n### 1e. Store at V_RES (boost on), UI_CHG_INH, same patterns, C_VBR 1000 uF, bus-side basis\n")
    print("| Row | Pattern | Bus margin V | Min V_BR V | Store power W (avg) | Charger avg mA | Pass |\n|---|---|---|---|---|---|---|")
    for rn, ma in ROWS[:3]:
        for pn, blk, nb, gap in PATS[:3]:
            m, _, vb, _, sh, qc, es = sweep((ma, blk, nb, gap, 0, True, 1000e-6, B.VBUCK_MAX, 2e-4, 1e-3, 0, N, False))
            print(f"| {rn.split(' (')[0]} | {pn} | {m:+.3f} | {vb:.3f} | {es:.4f} | {qc*1000:.0f} | {'pass' if not sh else '**FAIL**'} |", flush=True)

    print("\n### 1f. Refill (power balance, not a duty assumption) and the repetition policy\n")
    print("In a degraded session the store is not charged (UI_CHG_INH), so the reserve held at entry is what covers "
          "any shed. Refill runs once the session ends (screen asleep), from the surplus at the same corner:\n")
    _, _, _, _, _, qc0, _ = sweep((299, 0.0, 0, 0.0, 0, False, 1000e-6, B.VBUCK_MIN, 2e-4, 1e-3, 0, N, True))
    for nm, q in (("screen awake, LED 45 cd/m2, no radio, charger allowed (after the session; awake and dark are both >= this)", qc0),):
        t1 = R2.C_NEWMAX*1.06/q if q > 0 else float('inf')
        t2 = R2.C_EOL*1.06/q if q > 0 else float('inf')
        print(f"- {nm}: average charger current **{q*1000:.0f} mA** (the hysteretic charger takes only the surplus "
              f"after the LED). 0 V -> V_RES 1.06 V: {t2:.0f} s at EOL C {R2.C_EOL} F, {t1:.0f} s at new C max {R2.C_NEWMAX:.0f} F "
              "(linear charger: Q = C dV).")
    i_led_st = (P_LED/R2.ETA_B_RES)/R2.V_CUT_MAX
    print(f"- One 293 ms shed at the store floor costs {P_LED/R2.ETA_B_RES*0.293:.4f} J ({i_led_st*1000:.0f} mA x 0.293 s "
          f"= {i_led_st*0.293*1000:.0f} mC). Reserve >= 0.779 J at V_RES covers "
          f"{0.779/(P_LED/R2.ETA_B_RES*0.293):.0f} such sheds with no refill. Repetition policy FW-L5-REP: after any shed "
          "in a degraded session the radio pattern drops to 1 x 5 ms per 400 ms for the rest of the session and the event "
          "is logged; the model shows no shed at zero store under the rule, so the reserve is margin, not the mechanism.")

    print("\n### 1g. Voltage / timing budget through a shed and the re-arm (store >= V_CUT)\n")
    c_vbr = 1000e-6
    i_in = P_LED/V_SUP_MIN
    print(f"- Shed: branch off; V_BR falls from {V_LINE} V to the boost set point. Boost already enabled (EN has no SHED term), "
          f"in PFM. LED input {i_in*1000:.1f} mA at {V_SUP_MIN:.3f} V. Takeover undershoot allowance 50 mV [E, TPS61021A "
          f"load-step, H-L5b] -> V_BR >= {V_SUP_MIN - 0.05:.3f} V, margin {V_SUP_MIN - 0.05 - V_IN_MIN_LED:+.3f} V to 2.70 V.")
    for tg in (20e-6, 1.5e-3, 3.0e-3):
        dv = i_in*tg/c_vbr
        print(f"- EN gap {tg*1e6:.0f} us (boost and LED driver CTRL low together, V_BR held by C_VBR {c_vbr*1e6:.0f} uF): "
              f"droop {dv*1000:.2f} mV from >= {V_SUP_MIN - 0.05:.3f} V -> margin {V_SUP_MIN - 0.05 - dv - V_IN_MIN_LED:+.3f} V.")
    print("- The <= 20 us BL_EN pulse turns the LED off for <= 20 us by design (TPS61169 CTRL low shorter than its "
          "shutdown delay keeps the IC enabled [verify SLVSB66, H-L5b]); a 1 ms moving average falls by <= 2 %.")
    print("- At zero store a shed is a blank (no boost): the zero-store pass in 1a is therefore the governing condition, "
          "and the V_RES reserve is margin for the model, not the only protection.")


# ============================================================== 2. O18
RS_HOT = W.RS*1.05
P_TRIP = R2.P_TRIP; TAU = R2.TAU
DET_REL, DET_ABS = 0.10, 0.05          # detector error budget [E, Gate 2b H-RS proves]
V_FIRE = 12.0                          # crowbar self-fire on the rectified line, upper bound [E: Zener + V_GT, H-RS]
V_T_SCR = 1.6                          # TS820 V_TM at the currents here (DS2118: 1.6 V max at 16 A) 
VD_CB = 0.95                           # MBRS2H100 at 2-5 A [E]
R_CB = 0.5                             # crowbar series resistor (pulse rated, H-RS): limits prospective current and SCR dI/dt
FST_BREAK = 35.0                       # A, FST breaking capacity at 250 VAC [verify Schurter FST datasheet, H-RS]
SUP3 = ((17.5, W.R_EXT_LOW), (20.0, 0.5), (24.0, 0.5), (26.4, 0.5), (30.0, 0.5), (33.0, 0.5))


def cb_current(vrms, rsrc, rf, vfire, halfwave=False):
    """Crowbar across the line ahead of R_S (P to C): its own bridge + SCR, self-fired each half-cycle once the
    rectified line reaches vfire; current limited by the source and F1 only (R_S is not in the loop)."""
    n = 6000; s = 0.0; ipk = 0.0
    for k in range(n):
        th = math.pi*k/n
        vs = SQ2*vrms*math.sin(th)
        fired = th >= math.asin(min(1.0, vfire/(SQ2*vrms)))
        i = max(0.0, (vs - 2*VD_CB - V_T_SCR)/(rsrc + rf + R_CB)) if fired else 0.0
        s += i*i; ipk = max(ipk, i)
    return math.sqrt(s/n)/(SQ2 if halfwave else 1.0), ipk


def bolted_rs(vrms, rsrc, rf):
    return R2.bolted(vrms, rsrc + RS_HOT*0.95/1.05 + rf, 2*W.VD)[0]


def section2():
    print("\n## 2. O18: whole partial-fault range, thermal-dominance bound, fail-safe crowbar (finding 1)\n")
    print("Architecture (Gate 2a): (i) R_S thermal replica = first-order LPF of true i^2 x R_S, tau_r = 10 s, its memory a "
          "passive RC that decays only through its own tau when unpowered (never reset by power loss). (ii) Crowbar moves "
          "**ahead of R_S**: its own 4-diode bridge D5-D8 + TS820 from the R_S line-side node (after F1) to the C terminal, "
          f"floating (not tied to bus-), with R_CB {R_CB} ohm in series. Fired, it shorts the line through R_CB, F1 and the "
          "source only, so R_S current stops and no main-bridge state can bypass it. (iii) **One self-contained protection "
          "domain** referenced to the crowbar bridge minus and powered from its own rectified line (aux LDO, ahead of R_S, so "
          "it survives any bus-side fault): the replica (fed by the differential voltage across R_S, which also sits ahead of the main bridge), its comparator and the gate circuit all live there; no board supply "
          "or firmware is in the loop. Gate: fires every half-cycle once the rectified line exceeds V_FIRE (Zener + R_G) "
          "unless the hold-off FET Q_H shorts it; Q_H is on only while the aux is up AND the replica comparator says OK "
          "(normally-fire, active hold-off). The aux reaches its regulation at a lower line voltage than V_FIRE, which sets "
          "the power-up ordering. Pin level and parts: Gate 2b H-RS.\n")
    print("### 2a. Thermal-dominance bound (any fault resistance, line voltage or time profile)\n")
    print("For any R_S power history P(t) >= 0 and tau_r <= tau_b: LPF_tau_b(P) = K * LPF_tau_r(P) with "
          "K(s) = (1 + s tau_r)/(1 + s tau_b), whose impulse response (tau_r/tau_b) delta + (1 - tau_r/tau_b) e^(-t/tau_b)/tau_b "
          "is non-negative with unit area. So the body-filtered power never exceeds the largest replica value reached, and "
          f"the replica cannot exceed the trip point without tripping: **LPF_tau_b(P) <= P_trip,max = {P_TRIP[2]} W** at all "
          "times before the trip. Generalised condition for the protected point (surface / nearest plastic): its heat-pulse "
          "response u(t) satisfies d ln u / dt >= -1/tau_r (it never cools faster than the replica). P-RS measures this from "
          "the cooling curve; the estimate tau_b ~ 90 s (AC05 ~2.2 J/K x ~40 K/W [E]) is not credited.\n")
    lo = P_TRIP[1]*(1 - DET_REL) - DET_ABS; hi = P_TRIP[1]*(1 + DET_REL) + DET_ABS
    print(f"Trip band with detector error: nominal {P_TRIP[1]} W x (1 +- {DET_REL:.0%}) +- {DET_ABS} W = {lo:.3f}-{hi:.3f} W, "
          f"inside the specified {P_TRIP[0]}-{P_TRIP[2]} W band (so {P_TRIP[2]} W is the bound with errors).\n")
    print("### 2b. Sweep: every R_S current from 0 to the bolted value, per supply (any fault topology: only I_RS rms matters "
          "to R_S, the replica and F1)\n")
    print("| Supply | I_RS A | x In | R_S W (hot) | Replica outcome | t_trip from cold s | Body-filtered bound W | F1 alone | After trip: crowbar I rms / x In / F1 gate | R_S after trip (residual feed) |\n|---|---|---|---|---|---|---|---|---|---|")
    for v, rs in SUP3:
        ib = bolted_rs(v, rs, 0.0)
        icb, _ = cb_current(v, rs, W.RF_MAX if v == 17.5 else W.RF_TYP, V_FIRE)
        gm, gg = W.fst_gate(icb)
        pts = sorted(set([0.10, 0.20, 0.30, 0.341, 0.40, 0.4035, 0.45, 0.525, 0.60, 0.6875, 0.80, 1.0, 1.5, 2.0, ib]))
        for I in pts:
            if I > ib + 1e-9: continue
            p = I*I*RS_HOT
            if p < P_TRIP[0]: out, tt = "no trip (below band)", "-"
            elif p <= P_TRIP[2]: out, tt = "may trip (in band)", "-"
            else:
                out = "trips"; tt = f"{TAU*math.log(p/(p - P_TRIP[2])):.1f}"
            bound = min(p, P_TRIP[2])
            m, g = W.fst_gate(I)
            after = f"{icb:.2f} A / {gm:.1f} / {gg}" if out != "no trip (below band)" else "-"
            print(f"| {v} VAC / {rs} ohm | {I:.3f}{' (bolted)' if I == ib else ''} | {m:.2f} | {p:.2f} | {out} | {tt} | "
                  f"{bound:.2f} | {g} | {after} | {'residual: round4 1a' if out == 'trips' else '-'} |")
    print("\nt_trip diverges as P_RS -> 1.4 W+ (and is undefined inside the band); no finite time or energy bound is "
          "claimed there. The bound in that region is the thermal one: body-filtered power <= 1.4 W. Above it the "
          "replica trips, the crowbar removes R_S from the loop and F1 clears at the crowbar current.\n")
    print("### 2c. Crowbar minimum clearing current (F1 at its 5.2 ohm cold bound at 17.5 VAC; typ elsewhere)\n")
    print("| Supply | Source | F1 R | V_FIRE | Full-wave I rms | x In | F1 gate | One crowbar diode open (half-wave) I rms | x In | gate | Peak A (F1 typ x 0.8, 1st half-cycle) | F1 breaking capacity |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for v, rs in SUP3:
        rf = W.RF_MAX if v == 17.5 else W.RF_TYP
        for vfire in (9.0, V_FIRE):
            i, _ = cb_current(v, rs, rf, vfire)
            ih, _ = cb_current(v, rs, rf, vfire, halfwave=True)
            _, ipk = cb_current(v, rs, W.RF_TYP*0.8, 0.0)
            m, g = W.fst_gate(i); mh, gh = W.fst_gate(ih)
            print(f"| {v} VAC | {rs} | {rf:.2f} | {vfire} V | {i:.3f} | {m:.2f} | {g} | {ih:.3f} | {mh:.2f} | {gh} | {ipk:.1f} | {i:.1f} A rms vs {FST_BREAK:.0f} A |")
    print("\nSCR / diode stress: peak <= the last column (TS820 I_TSM 73 A at 8.3 ms, DS2118 Rev 9); at >= 10 In F1 melts "
          f"(I^2t {W.FUSE_I2T} A^2s typ) within the first half-cycle, so the let-through is a fraction of TS820 I^2t 24.5 A^2s. "
          "Total clearing I^2t and the diode I_FSM are H-RS items (manufacturer data).\n")
    print("Local C_bulk discharge: the crowbar connects only the line-side node and the C terminal and floats from bus-. A "
          "C_bulk discharge path through it needs both a high-side and a low-side main-bridge diode short (which short "
          "C_bulk without the crowbar); with one short the path is blocked by a healthy diode, and any path via node A "
          f"includes R_S: peak <= {(SQ2*33 - 2*W.VD)/(W.RS*0.95):.1f} A, <= {0.5*W.C0*1.2*(SQ2*33 - 2*W.VD)**2:.2f} J. "
          "The round-2 dI/dt concern (SCR directly across C_bulk) no longer applies.\n")
    print("### 2d. Loss of the protective path\n")
    print("| Failure | Result | Class |\n|---|---|---|")
    for a, b, c in (
        ("Aux LDO / aux diode open, detector unpowered, comparator output stuck 'not OK'", "Q_H off -> self-fire -> F1 clears", "fail-safe (availability loss)"),
        ("Replica capacitor short (reads 0)", "never trips: latent", "latent single fault"),
        ("Q_H open", "self-fire -> F1 clears at power-up", "fail-safe"),
        ("SCR anode-cathode short", "line shorted ahead of R_S -> F1 clears at power-up", "fail-safe"),
        ("Crowbar diode short", "half-wave line short -> F1 clears", "fail-safe"),
        ("Crowbar diode open", "half-wave crowbar, row 2c (>= 4 In at low line)", "still clears"),
        ("SCR open / self-fire Zener or R_G open / Q_H short / sense connection open (reads 0) / comparator stuck 'OK'", "no crowbar: latent", "latent single fault"),
    ):
        print(f"| {a} | {b} | {c} |")
    p21 = (2.1*W.FUSE_IN)**2*RS_HOT; p275 = (2.75*W.FUSE_IN)**2*RS_HOT
    print(f"\nLatent fault + partial fault (double fault): F1 alone (IEC 60127-2 sheet 3). R_S <= (2.1 In)^2 R_S = "
          f"**{p21:.2f} W indefinitely** (1.5-2.1 In has no opening guarantee), up to {p275:.2f} W for <= 120 s, higher "
          "powers <= 10 s; >= 45 W the AC05-CS fusing characteristic also opens R_S in 3-22 s (doc 28909). Firmware "
          "cannot see R_S power (the protection domain is self-contained); latent-fault proof-testing or a passive backstop is an open question to the lead.\n")
    print("### 2e. No false trip: steady + repeated warm returns (detector error inside the band)\n")
    print("Replica after repeated events every T s: P_ss + (E_1/tau)/(1 - e^(-T/tau)) <= trip min 1.0 W, E_1 = worst "
          "first-second R_S energy per event (round2 section 3a; includes the steady share, conservative).\n")
    print("| Supply | Mode | P_ss W | E_1 J | Single-event peak W | Margin W | Min event spacing T for no trip |\n|---|---|---|---|---|---|---|")
    for v, mode, pss, e1 in ((17.5, "normal", 0.216, 0.29), (17.5, "in-scope UI fault", 0.659, 0.76), (24.0, "normal", 0.127, 0.29),
                              (24.0, "in-scope UI fault", 0.329, 0.51), (33.0, "normal", 0.076, 0.38), (33.0, "in-scope UI fault", 0.191, 0.51)):
        d = e1/TAU; room = P_TRIP[0] - pss
        tmin = -TAU*math.log(1 - d/room) if d < room else float('inf')
        print(f"| {v} VAC | {mode} | {pss:.3f} | {e1:.2f} | {pss + d:.3f} | {P_TRIP[0] - pss - d:+.3f} | {tmin:.2f} s |")
    print("\nA supply that drops out and returns faster than the last column (with the fault present) can trip the "
          "crowbar: F1 opens, an availability loss, not a hazard. P-RS (b) repeats returns at 3 s spacing.")


# ============================================================== 3. Hold-up thresholds
E_SENSE, E_RELAX, E_LAT = R2.E_SENSE, R2.E_RELAX, R2.E_LAT
E_IR3 = 0.050*1.20*0.25                   # I_CHG +20 % (TPS61094 SLVSFH6C) x R_path 0.25 ohm


def section3():
    print("\n## 3. Hold-up thresholds with I_CHG +20 % and charging-stopped admission samples (finding 3)\n")
    e_run = E_SENSE + E_IR3 + E_RELAX + E_LAT
    e_adm = E_SENSE + E_RELAX
    ready_cap = R2.VCHG_MIN - E_RELAX - E_SENSE
    ready = math.floor(ready_cap*1000 + 1e-9)/1000
    off_m = 2.338
    vf = off_m - e_run
    print(f"- Running samples (charger may be active): sense {E_SENSE*1000:.0f} + I.R {E_IR3*1000:.0f} (60 mA x 0.25 ohm) + "
          f"relaxation {E_RELAX*1000:.0f} [E] + latency {E_LAT*1000:.0f} = **{e_run*1000:.0f} mV** (round 2: 43.5).")
    print(f"- Admission samples (CHG_INH asserted >= 150 ms, Q_CELL open, no charge current): sense + relaxation = "
          f"**{e_adm*1000:.0f} mV**; the cell node is then independent of the charger.")
    print(f"- Ready reachable from the worst float: VCHG min {R2.VCHG_MIN:.3f} - relaxation {E_RELAX*1000:.0f} mV - "
          f"reads low {E_SENSE*1000:.0f} mV = {ready_cap:.3f} V -> **READY at >= {ready:.3f} V measured** (was 2.425).")
    print(f"- Off (existing outputs open) at **< {off_m:.3f} V measured** (was 2.335) -> true floor **{vf:.4f} V** "
          f"(round 2: 2.2915). Hysteresis {(ready - off_m)*1000:.0f} mV >= chatter bound 32.5 mV.")
    print(f"- True OCV at admission >= {ready - e_adm:.3f} V.")
    print("- E_LAT 1 mV holds only on valid samples: a sample is valid only with MODE = 0 (on AC) for >= 100 ms before it "
          "(cell only leaks, <= 6.6 uV/s, or charges). Samples during or < 100 ms after MODE = 1 are invalid; the cell can "
          "drain at up to ~0.13 V/s at FULL in MODE = 1.\n")
    print("| C_eff F / R_path ohm | reserve | Eq. 4 min margin | energy over 25 % floor | M1 (>= 30 %, >= +50 mV) |\n|---|---|---|---|---|")
    for C in (8.2, 7.8, 7.6):
        for R in (0.20, 0.25, 0.30):
            r = R2.hold(vf, C, R)
            if r is None:
                print(f"| {C} / {R:.2f} | collapse | | | x |"); continue
            print(f"| {C} / {R:.2f} | {r[0]*100:.1f} % | {r[1]*1000:+.0f} mV | {r[2]*1000:+.0f} mJ | "
                  f"{'ok' if (r[0] >= 0.30 and r[1] >= 0.05) else 'x'} |")
    r = R2.hold(vf, 7.8, 0.25)
    print(f"\nFrontier (BT1 acceptance 7.8 F / 0.25 ohm) at the revised floor {vf:.4f} V: reserve {r[0]*100:.1f} %, "
          f"Eq. 4 {r[1]*1000:+.0f} mV, {r[2]*1000:+.0f} mJ over the floor -> M1 {'met' if (r[0] >= 0.30 and r[1] >= 0.05) else '**not met**'}.")
    for t_ep in (0.1, 0.5, 1.0, 1.666):
        print(f"- MODE = 1 episode of {t_ep:.3f} s at FULL drains <= {0.13*t_ep*1000:.0f} mV; firmware re-decides existing "
              "outputs on the first valid sample (<= 0.3 s after MODE returns to 0).")


# ============================================================== 4. PFB truth table
def section4():
    print("\n## 4. PFB truth table, corrected (finding 3)\n")
    print("TPS61094 (SLVSFH6C Table 7-4): EN = 1 with MODE = 0 is forced buck (charging the cell on AC); MODE = 1 is auto "
          "(boost from the cell when V_IN falls). MODE = not RUN_ON_AC. The hold timer starts on HOLD_TRIP = AC_FAIL or "
          "not PFB_OK (U99 into the diode-OR). A PF-only loss of RUN_ON_AC switches MODE but does not start the timer. "
          "SN74LVC1G123 Q is high-impedance when unpowered (Ioff, SCES586E), so a **pull-down on PFB_OK** (100 k to GND) "
          "sets the default; U99 output into the HOLD_TRIP diode-OR gets a **pull-up** (default = charge HOLD_TRIP).\n")
    print("| Condition | CLR | B | PFB_OK (Q, pulled down) | RUN_ON_AC | MODE | TPS61094 | HOLD_TRIP timer |\n|---|---|---|---|---|---|---|---|")
    rows = (("Power-up / reset (CLR low)", "0", "x", "0", "0", "1", "auto (boost on loss)", "runs (not PFB_OK)"),
            ("AC present, peaks every 8.33 ms", "1", "pulses", "1", "AC_OK & PF_OK", "not RUN_ON_AC", "buck (charge) when all OK", "only if AC_FAIL"),
            ("AC present, PF low only", "1", "pulses", "1", "0", "1", "auto", "**not started** (PF is not a timer input)"),
            ("AC lost: no peak for t_w", "1", "0", "0", "0", "1", "auto: boost", "runs"),
            ("Comparator stuck low / stuck high", "1", "0 / 1 (no edges)", "0", "0", "1", "auto", "runs"),
            ("One-shot unpowered (Q high-Z)", "x", "x", "0 (pull-down)", "0", "1", "auto", "runs (U99 pull-up)"),
            ("Q stuck high (single fault)", "x", "x", "1", "AC_OK & PF_OK", "not RUN_ON_AC", "primary path", "AC_FAIL path"))
    for r in rows:
        print("| " + " | ".join(r) + " |")
    print("\nEvery default and stuck state except Q stuck high gives loss handling; Q stuck high leaves the primary AC_FAIL / "
          "PF path in force (not masked). Pin-level bias values and the residual check: Gate 2b #3-1.")


# ============================================================== 5. First-second arithmetic and sensitivity
def section5():
    print("\n## 5. First-second: I^2t arithmetic and bridge-drop sensitivity (finding 4)\n")
    C = W.C0*1.2; rmin = 0.5 + W.RS*0.95; vpk = SQ2*33.0 - 2*W.VD; ipk = vpk/rmin; tau = rmin*C
    print(f"- RC-step estimate of the first charge pulse: I_pk = {vpk:.1f} V / {rmin:.2f} ohm = {ipk:.2f} A, tau = {tau*1e3:.2f} ms, "
          f"I^2t = I_pk^2 x tau / 2 = **{ipk*ipk*tau/2:.4f} A^2s** (round 2 printed 0.0059: R divided out). An estimate, "
          f"not a total clearing bound; vs FST T 0.25 A melting I^2t typ {W.FUSE_I2T} A^2s.")
    rows = []
    for vd in (0.8, 0.65, 0.5):
        FS.VD = vd
        with Pool() as p:
            rr = p.map(FS.run, [(33.0, 0.5, 1.2, 0.95, 0.0, ph, None, "norm") for ph in range(8)])
        rows.append((vd, max(r[8] for r in rr)))
    FS.VD = W.VD
    print("\n| Bridge drop per diode | Cold start 33 VAC, C x1.2, R_S x0.95, F1 0, worst of 8 phases | vs 16 VA |\n|---|---|---|")
    for vd, va in rows:
        print(f"| {vd} V | {va:.3f} VA | {16 - va:+.3f} |")
    print("\nThe first-second results (15.84 / 16.65 VA) are **sensitivities**, not bounds: no manufacturer lower bound on "
          "the bridge forward drop at these currents is in hand, and at 0.5 V the model exceeds 16 VA. Coverage (device, "
          "source, phase and error envelope; shorter and repeated returns; in-scope faults one at a time) is carried to "
          "#6-1 with FW-TX1 enforcement. No added inrush resistance is assumed approved.")


# ============================================================== 6. H-L5c interim rule (lead ruling on Q2)
def section6():
    print("## 6. H-L5c interim block rule: one PPDU, at most 6 ms (lead ruling Q2 on 079ce93)\n")
    print("Same model and corner as section 1 (17.5 VAC / 4.0 ohm, F1 5.2 ohm, zero store, UI_CHG_INH, 24 phases). "
          "A radio-active block may be one PPDU of up to 6 ms (covers the 5.48 ms HT-mixed PPDU); the other FW-L5-RADIO "
          "terms are unchanged (gap >= 50 ms, no continuous RX/scan). 2 x 6 ms per 200 ms bounds any legal 6 + <= 6 ms "
          "pair (more radio-active time at the same row current only lowers the bus). Pass = no shed AND V_BR >= 2.70 V.\n")
    VB = (("bus-side (VBUCK max)", B.VBUCK_MAX), ("LED-side (VBUCK min)", B.VBUCK_MIN))
    P6 = (("1 x 6 ms", 0.006, 1, 0.0), ("2 x 6 ms, gap 50 ms", 0.006, 2, 0.050), ("2 x 6 ms, gap 95 ms", 0.006, 2, 0.095))
    print("| Row | Pattern | C_VBR | Basis | Worst bus margin V (phase) | Min V_BR V (phase) | Pass |\n|---|---|---|---|---|---|---|")
    worst = {}
    for rn, ma in ROWS[:3]:
        for pn, blk, nb, gap in P6:
            for cv in (1000e-6, 470e-6):
                for vn, vbk in VB:
                    m, pm, vb, pb, sh, _, _ = sweep((ma, blk, nb, gap, 0, False, cv, vbk, 2e-4, 1e-3, 0, N, False))
                    ok = (not sh) and vb >= V_IN_MIN_LED
                    k = rn.split(' ')[0]
                    worst[k] = min(worst.get(k, (9, 9)), (m, vb))
                    print(f"| {rn} | {pn} | {cv*1e6:.0f} uF | {vn} | {m:+.3f} ({pm}) | {vb:.3f} ({pb}) | "
                          f"{'pass' if ok else '**FAIL**'} |", flush=True)
    print("\nWorst over the 6 ms patterns, both C_VBR values and both bases (bus margin V, min V_BR V): "
          + "; ".join(f"{k} {v[0]:+.3f} / {v[1]:.3f}" for k, v in worst.items()) + ".")
    print("Beacon/DTIM RX timing and the real worst PPDU are not modelled here; they close H-L5c.\n")


# ============================================================== 7. Passive thermal cutoff on R_S (lead ruling Q3)
T_LOC = (5.0, 45.0)        # local ambient range at R_S, deg C (5 deg C room low end; 45 deg C local, P-FUSE soak)
P_NO_OPEN = 0.75           # W: worst non-fault-trip R_S power (in-scope UI fault steady 0.659 W, single-event peak 0.735 W)
TF_TOL = 10.0              # K: opens within Tf +0 / -10 K [E: IEC 60691 Tf tolerance; verify on the chosen part, H-RS]
TH_OFF = 25.0              # K: holding temperature Th = Tf - 25 K [E: typical; use the part's rated Th, H-RS]
TF_SET = (98, 110, 121, 130)


def section7():
    print("## 7. Passive thermal cutoff (TCO) on R_S, independent of the crowbar (lead ruling Q3)\n")
    print("Architecture (Gate 2a): a one-shot thermal link TCO1 **in series with R_S, between the crowbar node "
          "(R_S line side, after F1) and R_S**, so it carries the R_S current only and never the crowbar current. Its body "
          "lies along the R_S body in contact and both are held by one high-temperature sleeve (glass-fibre/silicone, "
          ">= 200 deg C); the leads are not the coupling path. No electronics, supply or firmware. Opening removes the "
          "line from R_S and the main bridge (the board loses AC; Gate 1 safe state on power loss); the crowbar domain "
          "stays powered ahead of it and its replica decays, so the opening does not fire it. MPN: Gate 2b H-RS.\n")
    print("Coupling terms (all **measured** at P-RS / TH, none credited here): k_T = TCO rise per W of R_S power (steady); "
          "rho = (T_S - T_a)/(T_T - T_a) >= 1, the R_S surface rise over the TCO rise, max over any heating profile up to "
          "the F1 gate time; rho_pl = (T_pl - T_a)/(T_T - T_a), nearest plastic over the TCO.\n")
    print("Bound: while TCO1 is closed T_T < Tf, so **T_S < T_a + rho (Tf - T_a)** and **T_pl < T_a + rho_pl (Tf - T_a)** "
          "for every fault resistance, line voltage and profile, including the latent-crowbar double fault (F1 alone: "
          "2.37 W indefinitely). This does not depend on R_S power or on the crowbar. No nuisance opening needs "
          f"T_a,max + k_T x {P_NO_OPEN} W <= Th.\n")
    print("### 7a. Tf class vs coupling requirement and the resulting bound (Th = Tf - 25 K [E], opening >= Tf - 10 K [E])\n")
    print("| Tf deg C | Th deg C | k_T max for no nuisance K/W | R_S power that must open TCO1 at 45 deg C with k_T at max W | "
          "T_S bound rho 1.0 / 1.1 / 1.2 / 1.3 deg C | T_pl bound rho_pl 0.6 / 0.8 / 1.0 deg C |\n|---|---|---|---|---|---|")
    for tf in TF_SET:
        th = tf - TH_OFF
        kmax = (th - T_LOC[1])/P_NO_OPEN
        popen = (tf - T_LOC[1])/kmax
        ts = [max(ta + r*(tf - ta) for ta in T_LOC) for r in (1.0, 1.1, 1.2, 1.3)]
        tp = [max(ta + r*(tf - ta) for ta in T_LOC) for r in (0.6, 0.8, 1.0)]
        print(f"| {tf} | {th:.0f} | {kmax:.1f} | {popen:.2f} | " + " / ".join(f"{x:.0f}" for x in ts) + " | "
              + " / ".join(f"{x:.0f}" for x in tp) + " |")
    print("\nRead: the T_S and T_pl bounds take the worse ambient end (rho > 1 is worst at 5 deg C, rho < 1 at 45 deg C). "
          "Selection rule: the **lowest Tf class whose Th clears T_a,max + k_T,measured x 0.75 W**, then "
          "Tf, rho and rho_pl must keep T_S and T_pl inside the qualified H-RS limits. The opening power is only "
          "the k_T-at-max case; a lower measured k_T raises it, which is harmless because the bound is in temperature.\n")
    print("### 7b. Electrical duty (series with R_S, not in the crowbar path)\n")
    i_ss = math.sqrt(0.659/RS_HOT)
    print(f"- Steady: <= {i_ss:.3f} A rms (in-scope UI fault, 0.659 W at R_S hot {RS_HOT:.2f} ohm); first second <= 1.0 A rms "
          "(16-17 VA at 17.5 VAC). Required rating: I_r >= 1 A AC, U_r >= 50 VAC (most thermal links are 250 VAC).")
    ib = max(bolted_rs(v, r, 0.0) for v, r in SUP3)   # F1 resistance ignored (worst)
    print(f"- Bulk/bridge short downstream of R_S: <= {ib:.2f} A rms until F1 clears (<= 0.3 s at >= 20 VAC). "
          "TCO1 must survive the F1 clearing I^2t without opening or welding (its fusing I^2t > F1 clearing I^2t): H-RS.")
    print("- Contact resistance is mOhm-class against R_S 8.2 ohm: no change to the VA, LOWPK or L5 models.")
    print("- The crowbar fire current does not pass TCO1, so TCO1 cannot be the part that clears a crowbar event.\n")
    print("### 7c. Single faults with TCO1 added\n")
    print("| Fault | Result |\n|---|---|")
    print("| Any latent crowbar-path fault (2d) + partial fault | TCO1 opens before T_S, T_pl exceed the 7a bound; F1 still covers >= 2.1 In |")
    print("| TCO1 open (aged / spurious) | unit loses AC: availability loss, safe state |")
    print("| TCO1 short (welded) | latent; crowbar + replica still bound R_S <= 1.4 W body-filtered (section 2a) |")
    print("| Sleeve lost / TCO displaced | coupling loss, latent: assembly inspection item (assembly drawing), crowbar still active |")
    print("\nTwo independent protective paths now cover the R_S hazard: the active crowbar (power bound) and TCO1 "
          "(temperature bound). A single latent fault in either leaves the other.\n")

def main():
    only = os.environ.get("R3ONLY")
    if not only:
        print("# Gate 2a delta round 3 models (round3.py)\n")
        print(f"Calculations, not measurements. Python {sys.version.split()[0]}, {N} steps/cycle, 60 Hz, set point "
              f"{W.P_CAP:.3f} W, F1 FST T {W.FUSE_IN} A ({W.FUSE_PN}).\n")
    for k, f in (("1", section1), ("2", section2), ("3", section3), ("4", section4), ("5", section5), ("6", section6), ("7", section7)):
        if not only or only == k:
            f()


if __name__ == "__main__":
    main()
