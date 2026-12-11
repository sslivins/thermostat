"""Gate 2a review-1 F6: option E hold-up with explicit stage loads, cell ESR + Q_CELL loss,
TPS61094 Eq. 4 boost check at the coincident load, stop constants and B4 budget.
Stdlib only. Calculations, not measurements.

Method changes from holdup_e.py (review 7633188534 item 6):
- every stage load is listed; no software shedding is credited (panel logic, RGB and TPSI stay on;
  TX at 100 % airtime with the 10 % allowance used in envelope.py);
- the backlight LED driver is on VBUCK (parts-selection 13.5), so the cell never feeds it: hardware, not firmware;
- converter efficiency 0.85 (TI SLVSFH6C Eq. 4 guidance) is applied at the cell terminals; the I^2 R loss in
  cell ESR + Q_CELL R_DS(on) is added explicitly by solving V_t * I = P / eta with V_t = OCV - I * R_path;
- OCV falls by I dt / C (charge), so the ESR loss is drawn from the cell.
"""
import math

ETA = 0.85
R_ESR = 0.15        # ohm, Gate 1 power-arch 3.2 (end of life x2, cold x1.5)
R_QCELL = 0.10      # ohm, DMG2305UX R_DS(on) max at V_GS -2.5 V (Diodes DS31737)
R_PATH = R_ESR + R_QCELL
VMIN = 1.75
V0_READY = 2.2725   # Gate 1 ready floor
C_W, C_LOW = 8.98, 8.2
DT = 1e-3
ILIM_MIN = 1.7      # A, TPS61094 boost valley limit min (SLVSFH6C 6.5)
VOUT_T_MAX, VOUT_T_MIN = 3.3*1.02, 3.3*0.98   # OSEL 3.3 V, +-2 % PWM
L2 = 2.2e-6
F_SW = (0.5e6, 1.0e6)

# rail terms (W), same sources as envelope.py
CPU, SENS, TPSI, LOGIC = 0.198, 0.033, 0.082, 0.010
PANEL_LOGIC, RGB = 0.247, 0.080
TX = 0.377*3.3*1.10
RX = 0.394
FULL = CPU+SENS+TPSI+LOGIC+PANEL_LOGIC+RGB+TX
HA_BASE = CPU+SENS+TPSI+LOGIC+PANEL_LOGIC+RGB+RX
HA_INC = TX-RX
TX18 = 0.300*3.3*1.10
FULL_TX18 = FULL - TX + TX18

def vreq(v0): return math.sqrt(VMIN**2 + 0.25*(v0**2 - VMIN**2))

def cell_i(P_rail, ocv):
    Pc = P_rail/ETA
    d = ocv*ocv - 4*R_PATH*Pc
    if d <= 0: return None, None
    i = (ocv - math.sqrt(d))/(2*R_PATH)
    return i, ocv - i*R_PATH

def ripple(vt, f):
    d = 1 - vt/VOUT_T_MIN
    return vt*d/(L2*f)

def eq4_vt_req(P_rail, ripple_credit):
    """Minimum boost input (cell terminal) voltage for Eq. 4 to cover the rail current at VOUT target min."""
    iout = P_rail/VOUT_T_MIN
    lo, hi = 0.8, 2.6
    for _ in range(40):
        m = (lo+hi)/2
        il = ILIM_MIN + (ripple(m, F_SW[1])/2 if ripple_credit else 0.0)
        cap = m*il*ETA/VOUT_T_MAX
        if cap >= iout: hi = m
        else: lo = m
    return hi

def stage(ocv, C, P_rail, t, track):
    n = int(round(t/DT)); worst = 9.0; ipk = 0.0
    vreq_nr = eq4_vt_req(P_rail, False); vreq_r = eq4_vt_req(P_rail, True)
    for _ in range(n):
        i, vt = cell_i(P_rail, ocv)
        if i is None: return None, track
        worst = min(worst, vt); ipk = max(ipk, i)
        ocv -= i*DT/C
    track.append((P_rail, t, ocv, worst, ipk, vreq_nr, vreq_r))
    return ocv, track

def guaranteed(V0, C, full=FULL, t_ride=1.2, t_fl=0.6, t_p=0.3):
    tr = []
    o = V0
    for P_, t in ((full, t_ride), (full, t_fl), (full, t_p)):
        o, tr = stage(o, C, P_, t, tr)
        if o is None: return None, tr
    return o, tr

def reserve(o, V0): return (o*o - VMIN**2)/(V0*V0 - VMIN**2)

def e_lb(C, ocv_at):
    """OCV loss over 60 ms lookback + 30 ms latency at full TX load, from ocv_at."""
    o1, _ = stage(ocv_at, C, FULL, 0.09, [])
    return ocv_at - o1

if __name__ == "__main__":
    print("## Stage loads (rail W; no software shedding credit; LED on VBUCK)\n")
    print(f"- Full (ride-through, flash, persist): CPU {CPU} + sensors {SENS} + TPSI {TPSI} + logic {LOGIC} + panel logic {PANEL_LOGIC} + RGB {RGB} + TX {TX:.3f} = **{FULL:.3f} W**")
    print(f"- HA attempt (best effort): base {HA_BASE:.3f} W for 1.0 s + TX increment {HA_INC:.3f} W for 0.15 s")
    print(f"- R_path = cell ESR {R_ESR} + Q_CELL {R_QCELL} = {R_PATH} ohm; eta {ETA}; C_w {C_W} F, C_low {C_LOW} F\n")

    print("## Guaranteed sequence from the ready floor (V0 = 2.2725 V)\n")
    print("| C | Stage | Rail W | t s | OCV end V | min V_t V | I_cell pk A | Eq. 4 V_t needed (no ripple / 1 MHz ripple credit) | Eq. 4 margin (no ripple) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for C in (C_W, C_LOW):
        o, tr = guaranteed(V0_READY, C)
        for nm, row in zip(("ride-through 1.2 s", "flash 0.6 s", "persist 0.3 s"), tr):
            P_, t, oc, vt, ip, vr0, vr1 = row
            print(f"| {C} F | {nm} | {P_:.3f} | {t} | {oc:.4f} | {vt:.3f} | {ip:.2f} | {vr0:.3f} / {vr1:.3f} | {vt-vr0:+.3f} V |")
        res = reserve(o, V0_READY)
        print(f"| {C} F | **after persist** | | | **{o:.4f}** | | | | true reserve **{res*100:.1f} %** of usable at V0 (>= 25 % required); V_REQ(V0) = {vreq(V0_READY):.4f} V |")
    print()
    # HA after persist, with stop
    print("## HA attempt after persist (best effort; stop rule applies)\n")
    v0hi = V0_READY + 0.0275 + 0.021
    for C in (C_W,):
        o, _ = guaranteed(V0_READY, C)
        dvlb = e_lb(C_LOW, vreq(v0hi) + 0.03)
        vstop = vreq(v0hi) + 0.020 + dvlb
        i_base, _ = cell_i(HA_BASE, vstop)
        i_tx, _ = cell_i(HA_BASE + HA_INC, vstop)
        earliest = vstop + i_base*R_PATH + 0.1*(i_tx - i_base)*R_PATH + 0.020
        o2, tr = stage(o, C, HA_BASE, 1.0 - 0.15, [])
        o2, tr = stage(o2, C, HA_BASE + HA_INC, 0.15, tr)
        print(f"- V0_hi = {v0hi:.4f} V; V_REQ(V0_hi) = {vreq(v0hi):.4f} V; dV_lb (90 ms at full load, C_low, recomputed with R_path) = {dvlb*1000:.1f} mV")
        print(f"- **V_STOP = {vstop:.4f} V**; earliest stop OCV (best mean = OCV - I_base R - 10 % TX inc R - 0.020) = **{earliest:.4f} V**")
        print(f"- OCV after persist {o:.4f} V; after a full HA attempt {o2:.4f} V. Attempt {'completes before' if o2 >= earliest else '**is cut by**'} the earliest stop.")
        print(f"- True reserve after the full HA attempt (if not stopped): {reserve(o2, V0_READY)*100:.1f} %; the stop keeps it >= 25 % in all cases.\n")

    lo, hi = 2.0, 2.55
    for _ in range(40):
        m = (lo+hi)/2
        o, _ = guaranteed(m, C_W)
        if o is None: lo = m; continue
        o2, _ = stage(o, C_W, HA_BASE, 0.85, []); o2, _ = stage(o2, C_W, HA_BASE + HA_INC, 0.15, [])
        vh = m + 0.0275 + 0.021; vs = vreq(vh) + 0.020 + e_lb(C_LOW, vreq(vh) + 0.03)
        ib, _ = cell_i(HA_BASE, vs); it, _ = cell_i(HA_BASE + HA_INC, vs)
        ok = o2 >= vs + ib*R_PATH + 0.1*(it - ib)*R_PATH + 0.020
        if ok: hi = m
        else: lo = m
    print(f"- Starting OCV at which the HA attempt completes before the earliest stop (C_w): **{hi:.3f} V** (charger maximum 2.55 V; nominal VCHG 2.50 V)\n")
    print("## Ready floor and B4 budget\n")
    lo, hi = 2.0, 2.55
    for _ in range(40):
        m = (lo+hi)/2
        o, _ = guaranteed(m, C_W)
        if o is not None and reserve(o, m) >= 0.25: hi = m
        else: lo = m
    print(f"- Lowest starting OCV for which ride + flash + persist leave >= 25 % (C_w): **{hi:.4f} V** (ready floor 2.2725 V)")
    lo, hi = 0.0, 3.0
    for _ in range(40):
        m = (lo+hi)/2
        o, tr = guaranteed(V0_READY, C_W, t_fl=m*0.6/0.9, t_p=m*0.3/0.9)
        ok = o is not None and reserve(o, V0_READY) >= 0.25 and all(r[3] >= r[5] for r in tr)
        if ok: lo = m
        else: hi = m
    print(f"- Largest flash + persist time at {FULL:.3f} W that keeps >= 25 % and Eq. 4 (no ripple credit): **{lo:.3f} s** (allocated 0.9 s); B4 rail energy limit = **{lo*FULL:.3f} J** (Gate 1 B4: 1.23 J)")
    lo, hi = 1.0, 20.0
    for _ in range(40):
        m = (lo+hi)/2
        o, tr = guaranteed(V0_READY, m)
        ok = o is not None and reserve(o, V0_READY) >= 0.25
        if ok: hi = m
        else: lo = m
    print(f"- Smallest effective C for the persist guarantee: **{hi:.2f} F** (C_w 8.98 F)")
    print("\n## No RING_VALID (V0_hi = 2.55 V): nothing guaranteed; admission only\n")
    v = vreq(2.55) + 0.020 + e_lb(C_LOW, vreq(2.55) + 0.03)
    print(f"- V_STOP with V0_hi 2.55 V = {v:.4f} V; every step after flash completion is admitted against it.")
    print("\n## Sensitivity: TX capped at 18 dBm (firmware setting, not credited)\n")
    o, tr = guaranteed(V0_READY, C_W, full=FULL_TX18)
    print(f"- Full load {FULL_TX18:.3f} W: OCV after persist {o:.4f} V, reserve {reserve(o, V0_READY)*100:.1f} %")
