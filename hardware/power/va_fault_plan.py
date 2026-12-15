#!/usr/bin/env python3
"""H-VA-FAULT plan rev 8 (issue #8; ruling #8 7679578140; review returns #8 7680493133, 7681962696, 7683241457 (parts)
and 7682902984 (UX) with lead counter ruling 7682909049; F-R3-3 ruling 7682873568; rev 5: parts return 7684593122,
UX approval 7684333837; rev 6: parts return 7685933074; rev 7: parts return 7688104373, lead rulings 7687792756, UX
7687821298; rev 8: parts return 7690896855, UX return 7690354862, lead ruling 7690907755). PLAN ONLY, nothing applied.

Rev 8: FW-WIFI-TXCAP-WIN rev 8 (RADAR_EN rises only inside a verified cap window; state D late-start sweep b to
3 s, r8 vs lift); IL9 A2 short-pulse discharge family; FW-POLL-LEDGER rev 8 atomic poll_strobe() (IL5 F4d
check-to-edge stall); U136 SN74LVC1G74 SUPPLY_SEEN (status byte 3 via U123 SER) for SUPPLY_WAIT.

Rev 7: state D with FW-WIFI-TXCAP-WIN (17 dBm from >= 210 ms before any U90 enable) and island power-up b swept to
1.1 s; FORCE gains RUN_ON_AC (U134 SN74LVC2G08: SUP_AC_OK = SUP_OK AND RUN_ON_AC; T_UPA = T_UP AND CLR_ARM) so the
latch is preset on any supply loss and only an armed clocked clear (CLR_ARM, U127 P2, 4.7 k pull-down) re-enables;
IL9 rev 7 scores the actual U90 EN from reset assertion including AC return; U135 TRIP_SEEN separates a real trip
from a supply force; FW-POLL-LEDGER rev 7 commits the resume charge before the STAT_LD edge (IL5 F4c two-stall
family); DU6 at 40 cd/m2 (degraded session); T_ARM 1.35 s; STAT_LD moves to GPIO43.

Rev 5: FW-RADAR-EN-HOLD withdrawn; state D bound from the U117/U90 EN causality, FW-RADAR-BOOT-QUIET (companion) and
FW-DU8-GAP (S31), with the island boot load modelled; U132 SN74LVC1G123 poll one-shot (POLL_ALLOW replaces UI_ALLOW at
U126) so every reset class forces the latch <= T_PW max after the last poll; enable opportunities at the stress
spacing (1 + 4); FW-UI-STARVE rev 5 ledgers (mixed SHED spans in the per-shed bound, capped LEGAL-RF ledger, RST
ledger, serialised clear/snapshot) and the time-ordered IL5 rev 5; PANEL_RST 4.7 k pull-down in P_ADD.

Rev 4 adds: the real AWAKE frame envelope in state D with FW-RADAR-EN-HOLD (no companion frame inside the hold window
around any U90 enable), the reviewer counterexample, T_off max at the R96-loaded V_SYS min, T_ARM 1.30 s, the two
off-time origins (trip vs force release, force pulse at the clear), and FW-UI-STARVE rev 4 accounting (charge spans
between clear completions, interval classes, mixed-state intervals, legal-draw excusal, DU8 post-clear recovery).

O2 = an independent averaged over-current trip on the total VBUCK current (R96 shunt outside the LMR38020 FB loop,
U118 amplifier, C_F filter, U119 comparator), a LEVEL-SET latch with a minimum off-time (rev 3: U128 NOR gives
PRE̅ = NOR(TRIP, FORCE), U125 NAND gives CLR̅ = NAND(T_UP, PRE̅), so set and clear are mutually exclusive; U124 CLK
unused; C_T timer, U120, Q97 discharge gated by OC_OK ∨ FORCE via U129), BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅ (U121
AND3), the RILIM resize of U90; the backlight interlock (BL_EN_out = BL_EN ∧ WDO ∧ BL_PERMIT, TPS61169 CTRL =
BL_PWM ∧ BL_EN_out via U130, BL_PERMIT pulled low by Q99 from U124 Q); FW-UI-LOCK rev 3 (qualified states, I²C
bounds) and FW-UI-STARVE with the U131 VBR_LOW_SEEN latch. Calculations, not measurements. Stdlib only. Imports
buffer, rework, firstsec, cr3_radar (same bridge, loads, PFB burden, estimator). Run with no arguments.

Sections:
 1 Tolerance stack, divider, filter, trip/release window
 2 RILIM resize (backstop minimum above the normal branch need)
 3 Latch and off-time timer: T_off with signed leakage, discharge, re-trip spacing, power-up/brown-out/force
 4 Normal no-trip: filtered peak of legal overlaps at tau min (19 ms radar settling, TX, inrush), sensitivity
 5 Closed-loop fault envelope from 1 s: near-threshold sustained, slow trips, pulsed faults, extremal, retries,
   all 24 corners x 4 AC phases through the bridge
 6 First second with the closed-loop fault; normal first second (with the real AWAKE frame train), IL3, state D with
   the real AWAKE frame envelope, U117/U90 causality, boot quiet and the DU8 gap (rev 5)
 7 R_S thermal replica
 8 State G and the heating path at 17.5 / 20 VAC through lock, unlock and the recurring fault: LL 16.33-16.62 V,
   DU8 re-arm, HU11 CHG_INH, MODE, HU5 acquisition per HU13 origin, HU7, with and without FW-UI-LOCK rev 3
 9 DU6 per-session ledgers and IL5 rev 5
10 R96 drop against the downstream rail
11 Cost delta with the frozen estimator
"""
import os
os.environ.setdefault("PCAP", "1.30")   # rev 11 (va_rev11.py) sets 1.28 before import
import math
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import buffer as BF          # noqa: E402
import rework as RW          # noqa: E402
import firstsec as FS        # noqa: E402
import cr3_radar as CR       # noqa: E402

N = RW.N
F = 60
SQ2 = math.sqrt(2)
VMIN, VMAX = BF.VBUCK_MIN, BF.VBUCK_MAX
P_CAP = RW.P_CAP
I_CAP = P_CAP / VMAX
AW = CR.mw((CR.q_frame("Medium nominal") + CR.PEAK_MA * CR.T_HIB) / 0.2 + CR.I_HIB_A121 + CR.I_MCU_STOP + CR.I_STATIC)
P_RAD_PK = CR.mw(CR.PEAK_MA)               # radar island at peak (W)
# rev 3 plan parts on VBUCK/V_SYS (bound, W): UI_ALLOW 4.7 k pull-down driven high 3.533^2/4.7k = 2.66 mW; BL_PERMIT
# 10 k pull-up pulled low by Q99 3.533^2/10k = 1.25 mW; INA186 I_Q 65 uA x 3.533 = 0.23 mW; 8 LVC1G I_CC 10 uA each
# 0.28 mW; HC165 #3 I_CC 40 uA 0.14 mW; PCA9536, comparators, dividers < 0.1 mW. Sum 4.6 mW. Rev 5: PANEL_RST 4.7 k
# pull-down (lead ruling) driven high 2.66 mW, not credited against the old 10 k; U132 I_CC + R_ext < 0.1 mW -> 7.5 mW.
# Rev 7: CLR_ARM (U127 P2) 4.7 k pull-down driven high during ARMING, i.e. at every latch-path enable, 2.66 mW; U134
# 2G08 and U135 1G74 I_CC 10 uA each < 0.1 mW; TRIP_SEEN_CLR 10 k pull-up idles high (no load) -> 10.2 mW.
P_ADD = 0.0102
REST = RW.REST_MAX + AW + P_ADD            # non-branch rest, screen on, radar AWAKE window, plan parts (W)
REST_RX = REST - RW.TXAVG + RW.RX          # continuous RX between bursts (W)
TXB, RX, TXAVG = RW.TXB, RW.RX, RW.TXAVG
LIM1F, LIM2F, LIM2 = 17.0, 5.1, 3.25
LOWPK = 14.94                              # V rms-eq, LOWPK band max (contract HU12)
V_PF_LO = CR.V_PF_LO
V_PF_MAX = 13.5 * 1.03                     # V, PF threshold max (13.5 V +3 %): the bus must stay above it
V_PFB = 8.37                               # V, PFB terminal-peak threshold min (contract PF backup)
V_LL = (16.33, 16.62)                      # V, operative LL band (contract low line; TLV7011 U78, REF3125)
V_REARM = 16.90                            # V, CC_V_BUS_REARM (DU8)
P_LED45 = 0.0986 / 0.816                   # W, store load with the backlight on at 45 cd/m2 (DU8 basis: 0.0986 J per 816 ms)
# rev 7 (lead ruling D2 #8 7687792756, UX #8 7687821298): degraded-session brightness 45 -> 40 cd/m2 (min(40, night
# cap) when the ALS reads dark). The store load scales with the LED current (TPS61169 reference); linear in luminance
# [E: LED V_F falls slightly at the lower current and the boost/driver efficiency is flat over 11 %; P-QB4 / L_min
# measure the store power at 40 cd/m2 against P_LED_MAX10 below].
L_DEG, L_BASE = 40.0, 45.0
P_LED = P_LED45 * L_DEG / L_BASE
TXB17 = RW.TX_mA(0.300)                    # W, 17 dBm burst (FW-WIFI-TXCAP-WIN; envelope.py TX_mA at 300 mA)
T_CAP_LEAD = 0.210                         # s, FW-WIFI-TXCAP-WIN: cap in effect >= 210 ms before any U90 enable

# ---------------------------------------------------------------- parts (C = cited, E = estimate)
R96 = 0.020;  R96_TOL = 0.010 + 0.005      # WSLP1206R0200FEA 1 % + TCR 75 ppm/K x 65 K (E)
G = 100.0;    G_ERR = 0.010                # INA186A3 gain 100, gain error 1 % max (SBOS318B 7.5) (C)
VOS = 50e-6                                # INA186 VOS 50 uV max (C)
VIT = (0.490, 0.500, 0.510)                # TLV4041R5 VIT+ (SNVSB04C 6.5) (C)
VITN = (0.4704, 0.4896)                    # TLV4041R5 VIT- (C)
R_DIV_TOL = 0.001
RT_DIV, RB_DIV = 715e3, 523e3              # rev-1 divider (E96 0.1 %), kept
C_F = 100e-9; C_F_TOL = 0.05               # C0G
T_D = 3.0e-3                               # s, trip to branch off: TLV4041 0.36 us + LVC gates + TPS2553 t_off <= 3 ms (SLVS841G)
T_ON = (0.0, 3.0e-3)                       # s, TPS2553 t_on 0..3 ms (0 used for VA: earliest re-enable)
# timer: C_T charged from U124 Q through R_T, discharged by Q97 + R_D while Q = 0 or forced
C_T = 10e-6;  C_T_LO, C_T_HI = 0.70, 1.25  # X7R +-10 %, temperature +-15 %, aging -5 % (E)
R_T = 453e3;  R_T_TOL = 0.01
I_LK_CHG = +0.10e-6                        # A, charge-aiding leakage bound (PCB surface from V_SYS) (E)
I_LK_DIS = -1.05e-6                        # A, discharge-aiding: BSS138 off (<= 1 uA at V_DS <= 0.6 V, <= 55 C) + MLCC (E)
V_SYS = (3.200, 3.533)                     # V (rail_e.out)
R_D = 10.0; R_DSON = 10.0                  # ohm; BSS138 R_DS(on) bound at V_GS 3.2 V (E [verify onsemi curve])
V_ZERO = 1e-3                              # V, "discharged" level
WDO_MAX = 1.84                             # s, TPS3430 WDO after the last kick (DU8)
POLL = 0.010; POLL_WD = 0.015              # s, 165 poll period; poll watchdog (DU8)
T_LOCK_W = 0.012                           # s, FW-UI-LOCK rev 3: UI_ALLOW write effect after the deciding poll (I2C bound)
T_ARM = 1.35                               # s, ARMING timeout (rev 7, lead ruling A1: 1.30 -> 1.35; need 1.297 s)
T_GAP_PRV = 0.015                          # s, rev 7 FW-POLL-LEDGER: a strobe after a gap > POLL_WD commits T_RST_CHG first
T_GAP_PRV8 = 0.0149                        # s, rev 8 poll_strobe(): commit if the gap measured at the edge > 14.9 ms (T_CE <= 100 us credited)
# the real AWAKE frame (cr3_radar.py §1: one Medium nominal frame per second + hibernate exit)
T_FR = (CR.q_frame("Medium nominal") + CR.PEAK_MA * CR.T_HIB) / CR.PEAK_MA   # s, frame at the island peak (8.02 ms)
FR_PERIOD = 1.0                            # s, AWAKE frame period (companion minimum spacing)
# rev 5 (parts #8 7684593122 finding 1): FW-RADAR-EN-HOLD is withdrawn. Hardware causality: U117 CLR_N = BRANCH_ON'
# = U90 EN, so the island is off <= T_OFF_HW after EN falls and powers up only after an EN rise plus a fresh RADAR_EN
# edge. FW-RADAR-BOOT-QUIET: from its own POR the companion keeps A121 ENABLE low and starts no frame for T_BQ (8000
# LSI cycles; LSI 29.5-34 kHz [verify DS11453 6.3.x]) -> >= T_BQ_MIN after the EN rise. FW-DU8-GAP: S31 pulses the
# SHED clear >= T_DU8_GAP after the first poll that read SHED = 1 (EN low >= T_DU8_GAP - T_D).
T_BQ_NOM = 0.250
T_BQ_MIN = 8000 / 34e3                     # s, 0.2353 at LSI max 34 kHz
T_DU8_GAP = 0.211                          # s, = 0.200 window + T_D 3 ms + T_OFF_HW 1 ms + 7 ms margin
T_BOOT_RUN = 0.005                         # s, companion run before Stop 2 (any clock; billed at I_MCU_RUN) [E]
C_ISL = 47e-6                              # F, island decoupling charged at each POR [E, verify at schematic]
# rev 5 (finding 2): U132 SN74LVC1G123 poll one-shot, A_N = STAT_LD (GPIO2), B = V_SYS, CLR_N = UI_ALLOW, Q = POLL_ALLOW
T_PW = (0.025, 0.033, 0.045)               # s, output pulse min / nom / max (R_ext 330 k, C_ext 100 nF C0G) [E, verify K]
T_LED_OFF = 0.001                          # s, FORCE -> latch set -> Q99 BL_PERMIT -> CTRL low (gates + BSS138) bound
T_RST_CHG = T_PW[2] + T_LED_OFF + POLL_WD  # s, rev 5 warm-reset charge (from the last STAT_LD edge; + a poll of slack)
T_GAP_CNT = 0.020                          # s, an OC_OK drop counts as a READY trip only if the previous valid poll is < 20 ms old
RF_CAP = 0.100                             # s, rev 5 per-session LEGAL-RF excusal ledger (then in-window draw is STARVE)
N_RST_SESS = 2                             # rev 5 warm-reset charges per DU1 session on the RST ledger (then STARVE)
# rev 4 FW-UI-STARVE accounting
T_CLR_MAX = 0.012                          # s, STARVE_CLR pulse completion after the snapshot (I2C bound incl. retries, as T_LOCK_W)
T_REC_ST = 0.002                           # s, store draw after a DU8 clear until U90 lifts V_BR above the boost set point (E; P-QB4 measures)
T_REC_RF = 0.020                           # s, V_BR back above VBR_OK rising after a legal radio block or paced frame (E; P-QB4 measures)
STARVE_CAP = 0.050                         # s, cumulative charged STARVE time per DU1 session
I_SW_TPS61021A = 3.0                       # A, TPS61021A switch current limit typ (ti.com product page, read 2026-12-14; max [verify SLVSDM0])
HOLD0 = 30.0                               # s, hold-off (continuous SHED = 0 with valid polls) before an unlock trial
T_ACQ = 0.111                              # s, HU5 acquisition: MODE = 0 and Q_CELL closed 100 ms + poll 10 ms + scan 1 ms
HC_IN, HC_OUT = 17.0, 17.4                 # V, HU11 CHG_INH valley enter (< 17.0 V for 1 s) / exit (> 17.4 V for 10 s)
TG = 46.0                                  # s, state-G run length (lock, 30 s hold-off, trial, re-lock, + 10 s deadline)


def trip_window(k):
    lo = (VIT[0] / (k * (1 + 2 * R_DIV_TOL) * G * (1 + G_ERR)) - VOS) / (R96 * (1 + R96_TOL))
    no = (VIT[1] / (k * G)) / R96
    hi = (VIT[2] / (k * (1 - 2 * R_DIV_TOL) * G * (1 - G_ERR)) + VOS) / (R96 * (1 - R96_TOL))
    return lo, no, hi


def release_window(k):
    lo = (VITN[0] / (k * (1 + 2 * R_DIV_TOL) * G * (1 + G_ERR)) - VOS) / (R96 * (1 + R96_TOL))
    hi = (VITN[1] / (k * (1 - 2 * R_DIV_TOL) * G * (1 - G_ERR)) + VOS) / (R96 * (1 - R96_TOL))
    return lo, hi


K_DIV = RB_DIV / (RT_DIV + RB_DIV)
RPAR = RT_DIV * RB_DIV / (RT_DIV + RB_DIV)
TAU = (RPAR * C_F * (1 - C_F_TOL) * (1 - R_DIV_TOL), RPAR * C_F, RPAR * C_F * (1 + C_F_TOL) * (1 + R_DIV_TOL))
ITR = trip_window(K_DIV)
IREL = release_window(K_DIV)
I_OS_MAX = None                            # set in main (RILIM)
P_OS_NEW = None                            # set in main


# ---------------------------------------------------------------- closed-loop OC model (DC rail current)
class U90:
    """Branch switch: off T_D after EN falls, on T_ON after EN rises."""
    def __init__(self, ton=0.0):
        self.en = True; self.t = -1e9; self.on = True; self.ton = ton

    def update(self, t, en):
        if en != self.en:
            self.en = en; self.t = t
        self.on = ((t - self.t) < T_D) if not self.en else ((t - self.t) >= self.ton)


class OCL:
    """Rev 3 level-set latch. Filter y' = (i - y)/tau; comparator with hysteresis (trip / release as currents).
    PRE̅ = NOR(TRIP, FORCE) is level-sensitive and dominant: Q (OFF) = 1 whenever TRIP or FORCE is high, and the
    BRANCH_ON′ AND3 has PRE̅ as a direct input. C_T charges from the set (Q97 off while OC_OK = 0 and FORCE = 0) and is
    held at 0 while forced, so T_off runs from the set or from the force release. CLR̅ = NAND(T_UP, PRE̅): Q clears
    only when T_off has elapsed and TRIP and FORCE are both low. 'dset' = late-set variant: the set (and the PRE̅ term)
    acts only after TRIP has been high for dset, with the branch on meanwhile (missed/late edge, conservative)."""
    def __init__(self, thr, rel, tau, toff, dset=0.0):
        self.thr, self.rel, self.tau, self.toff, self.dset = thr, rel, tau, toff, dset
        self.y = None; self.trip = False; self.Q = False; self.tq = 0.0; self.force = False; self.tr = 0.0
        self.n = 0; self.t1 = None; self.tl = None; self.ymax = 0.0

    def step(self, t, i):
        dt = 0.0 if self.tl is None else t - self.tl
        self.tl = t
        if self.y is None:
            self.y = i
        self.y += (i - self.y) * dt / self.tau
        self.ymax = max(self.ymax, self.y)
        if self.y >= self.thr:
            if not self.trip:
                self.tr = t
            self.trip = True
        elif self.y < self.rel:
            self.trip = False
        armed = self.trip and (t - self.tr) >= self.dset
        if (armed or self.force) and not self.Q:
            self.Q = True; self.tq = t
            if armed:
                self.n += 1
                if self.t1 is None: self.t1 = t
        if self.force:
            self.tq = t                    # C_T held at 0 V while forced (Q97 gate = OC_OK ∨ FORCE)
        elif self.Q and (t - self.tq) >= self.toff and not self.trip:
            self.Q = False


def rest_fn(spec):
    """spec = (pre_W, t_f, base_W, trains); trains = [(amp_W, period, width, offset)]"""
    pre, t_f, base, trains = spec

    def f(t):
        if t < t_f:
            return pre
        p = base
        for a, per, w, off in trains:
            if t >= off and ((t - off) % per) < w:
                p += a
        return p
    return f


def mk_oc(p):
    """Rail-power load with the closed-loop OC. p: rest (spec), fault (kind, args), t_f, oc (thr, rel, tau, toff),
    ton. Power = VMAX x current (largest power for a given sensed current)."""
    rf = rest_fn(p["rest"])
    oc = OCL(*p["oc"]); u = U90(p.get("ton", 0.0))
    kind, a = p["fault"]
    t_f = p["t_f"]; ios = p["ios"]
    st = {}

    def fault(t, ir):
        if t < t_f:
            return 0.0
        if kind == "const":
            return min(a, ios)
        if kind == "pwm":
            amp, per, w = a
            return min(amp, ios) if ((t - t_f) % per) < w else 0.0
        if kind == "bang":                 # extremal: full until the filter reaches the target, then hold
            tg = a
            return ios if (oc.y or 0.0) < tg else max(0.0, min(ios, tg - ir))
        return 0.0

    def f(t, vc):
        ir = rf(t) / VMAX
        ib = fault(t, ir)
        u.update(t, not oc.Q)
        i = ir + (ib if u.on else 0.0)
        oc.step(t, i)
        st["n"] = oc.n; st["t1"] = oc.t1; st["ymax"] = oc.ymax
        return i * VMAX
    return f, st


def mk_g(p):
    """Heating path under a display-branch fault (rev 3), run from the steady state through the fault onset, the lock,
    the 30 s hold-off, the unlock trial and the recurring fault. Bus: LL latch on V_bus (V_LL, PRE̅ wins), DU8 re-arm
    (FW-L5-REARM, worst delays), the OC loop (level-set latch) and, optionally, FW-UI-LOCK rev 3.

    Load: P_CAP before t_f. From t_f the rest plus, while U90 conducts, the branch: ib = 'norm' (no fault: the throttle
    fills the branch to the set point, max(0, I_CAP - rest)) or a constant fault current I_F.

    FW-UI-LOCK rev 3 (polls every 10 ms): states READY (a valid poll saw OC_OK = 1 since the last release), ARMING
    (release written, T_off running; OC_OK = 0 expected and NOT counted), LOCKED. Locks: (c) READY and a valid poll with
    OC_OK = 0 (UI_ALLOW read-back 1: the only remaining cause is a trip) -> counted; (a) failed DU8 retry; (b) recurrence;
    (t) ARMING timeout T_ARM with no OC_OK = 1 -> STUCK_OFF, not counted, no hold-off doubling. A lock or unlock write
    takes effect T_LOCK_W after the deciding poll (I2C bound incl. retries). Unlock: HOLD0 s of continuous SHED = 0
    with valid polls after the lock, then the touch at once (earliest); a counted lock within 2 s of the trial's READY
    or ARMING doubles the hold-off.

    Heating-path observables: MODE = 1 while V_bus < PF max (13.905 V, upper bound on MODE time); HU11 CHG_INH from the
    per-half-cycle bus valley (< 17.0 V for 1 s enters, > 17.4 V for 10 s exits; the state at onset is the steady
    pre-onset state); Q_CELL closed = SHED = 0 and CHG_INH released; HU5 acquisition possible at the end of any T_ACQ
    window with Q_CELL closed and MODE = 0 (the 'ok' intervals)."""
    rf = rest_fn(p["rest"])
    oc = OCL(*p["oc"]); u = U90(0.0)
    vll = p["vll"]; t_f = p["t_f"]; ib = p["ib"]; lock_en = p["lock"]
    st = dict(sheds=[], ev=[], pre_shed=False, rearm_fail=0, tpf=0.0, trips=0, open=None, ok=[], okopen=None,
              modes=[], mode_d=[], mode_open=0.0, chg_on=None, chg_any=False)
    s = dict(shed=False, ts=None, fw="run", tp=0.0, tch=0.0, qs=None, tpl=0.0, retry=0, tnext=0.0,
             tclr=-1e9, chain=0, tl=None,
             lk="READY", hold=HOLD0, tfree=None, trel=None, tready=None, pend=None,
             mode=False, okst=None, chg=False, chg_init=False, bin=-1, bmin=1e9, vlo=None, vhi=None)

    def lock(t, why):
        if lock_en and s["lk"] != "LOCKED":
            if why in ("a", "b", "c") and s["trel"] is not None and (t - s["trel"]) <= T_ARM + 2.0:
                s["hold"] = min(2 * s["hold"], 3600.0)
            s["lk"] = "LOCKED"; s["pend"] = (t + T_LOCK_W, True); s["tfree"] = None
            st["ev"].append((t, "lock", why))

    def set_shed(t):
        if not s["shed"]:
            s["shed"] = True; s["ts"] = t
            if t < t_f: st["pre_shed"] = True

    def clear_shed(t, vc):
        if s["shed"] and vc >= vll:
            s["shed"] = False
            st["sheds"].append((s["ts"], t))

    def f(t, vc):
        dt = 0.0 if s["tl"] is None else t - s["tl"]
        s["tl"] = t
        if t >= t_f and vc < V_PF_MAX:
            st["tpf"] += dt
        if t >= 0.3 and vc < vll:          # LL_OK low presets the latch (PRE̅ wins over the clear)
            set_shed(t)
        # HU11 CHG_INH from the half-cycle valley
        b = int(t * 2 * F)
        if b != s["bin"]:
            if s["bin"] >= 0 and t >= 0.3:
                v_ = s["bmin"]; tb = s["bin"] / (2 * F)
                if v_ < HC_IN:
                    s["vhi"] = None
                    if s["vlo"] is None: s["vlo"] = tb
                elif v_ > HC_OUT:
                    s["vlo"] = None
                    if s["vhi"] is None: s["vhi"] = tb
                else:
                    s["vlo"] = None; s["vhi"] = None
                if s["vlo"] is not None and t - s["vlo"] >= 1.0 and not s["chg"]:
                    s["chg"] = True; st["chg_any"] = True
                    if st["chg_on"] is None: st["chg_on"] = t
                if s["vhi"] is not None and t - s["vhi"] >= 10.0:
                    s["chg"] = False
            s["bin"] = b; s["bmin"] = vc
        elif vc < s["bmin"]:
            s["bmin"] = vc
        if t >= t_f and not s["chg_init"]:
            s["chg_init"] = True
            if s["vlo"] is not None and s["vlo"] <= 0.5:   # steady pre-onset low line: already inhibited
                s["chg"] = True; st["chg_any"] = True
                if st["chg_on"] is None: st["chg_on"] = t
        # MODE and HU5 acquisition windows
        mode = vc < V_PF_MAX
        if mode and not s["mode"] and t >= 0.5:
            st["modes"].append(t); s["mst"] = t
        elif s["mode"] and not mode and s.get("mst") is not None:
            st["mode_d"].append(t - s["mst"]); s["mst"] = None
        if mode and s.get("mst") is not None:
            st["mode_open"] = t - s["mst"]
        s["mode"] = mode
        ok = (not s["shed"]) and (not s["chg"]) and (not mode)
        if ok and s["okst"] is None:
            s["okst"] = t
        elif not ok and s["okst"] is not None:
            st["ok"].append((s["okst"], t)); s["okst"] = None
        st["okopen"] = s["okst"]
        # pending UI_ALLOW write
        if s["pend"] is not None and t >= s["pend"][0]:
            oc.force = s["pend"][1]; s["pend"] = None
        # DU8 firmware
        if s["fw"] == "ch1" and t >= s["tch"]:
            if vc > V_REARM:
                if s["qs"] is None: s["qs"] = t
                elif t - s["qs"] >= 0.100:
                    s["fw"] = "pw"; s["tpl"] = t + 0.150
            else:
                s["qs"] = None
        if s["fw"] == "pw" and t >= s["tpl"]:
            clear_shed(t, vc); s["fw"] = "rb"; s["tp"] = t   # read back at the next poll
        if s["fw"] == "persist" and t >= s["tnext"]:
            clear_shed(t, vc); s["fw"] = "prb"; s["tpl"] = t; s["tp"] = t
        if t >= s["tp"] + POLL:
            s["tp"] = t
            oc_ok = not oc.Q
            if t >= t_f:
                if s["lk"] == "READY" and not oc_ok:
                    lock(t, "c")
                elif s["lk"] == "ARMING":
                    if oc_ok and s["pend"] is None:
                        s["lk"] = "READY"; s["tready"] = t
                    elif t - s["trel"] >= T_ARM:
                        lock(t, "t")
                elif s["lk"] == "LOCKED" and s["pend"] is None:
                    if s["shed"]:
                        s["tfree"] = None
                    elif s["tfree"] is None:
                        s["tfree"] = t
                    elif t - s["tfree"] >= s["hold"]:
                        s["lk"] = "ARMING"; s["pend"] = (t + T_LOCK_W, False); s["trel"] = t + T_LOCK_W
                        st["ev"].append((t, "unlock", ""))
            if s["fw"] == "run" and s["shed"]:
                s["chain"] = s["chain"] + 1 if (t - s["tclr"]) <= 1.0 else 0
                if s["chain"] >= 2:
                    lock(t, "b")
                s["fw"] = "ch1"; s["tch"] = t + 0.080; s["qs"] = None; s["retry"] = 0
            elif s["fw"] == "rb":
                if not s["shed"]:
                    s["fw"] = "run"; s["tclr"] = t
                elif s["retry"] == 0:
                    s["retry"] = 1; s["fw"] = "ch1"; s["tch"] = t + 0.080; s["qs"] = None
                elif lock_en and s["lk"] != "LOCKED":
                    lock(t, "a")
                    s["retry"] = 0; s["fw"] = "ch1"; s["tch"] = t + 0.080; s["qs"] = None
                else:
                    st["rearm_fail"] += 1
                    s["fw"] = "persist"; s["tnext"] = t + 1.0
            elif s["fw"] == "prb":
                if not s["shed"]:
                    s["fw"] = "run"; s["tclr"] = t
                else:
                    s["fw"] = "persist"; s["tnext"] = s["tpl"] + 1.0
        if t < t_f:
            p_ = P_CAP
            u.update(t, not s["shed"])
            oc.step(t, p_ / VMAX)
            return p_
        ir = rf(t) / VMAX
        u.update(t, (not s["shed"]) and (not oc.Q))
        ibr = max(0.0, I_CAP - ir) if ib == "norm" else ib
        i = ir + (ibr if u.on else 0.0)
        oc.step(t, i)
        st["trips"] = oc.n
        st["open"] = (s["ts"] if s["shed"] else None)
        return i * VMAX
    return f, st

# ---------------------------------------------------------------- bridge (same model as rework.sim)
def mk_tuple(spec):
    pre, t0, base, trains, ll = spec
    state = {"shed": None}

    def f(t, vc):
        if t < t0:
            return pre
        if ll and state["shed"] is None and vc < ll:
            state["shed"] = t
        p = base
        for i, (a, per, w, off) in enumerate(trains):
            if i == 0 and state["shed"] is not None:
                continue
            if t >= off and ((t - off) % per) < w:
                p += a
        return p
    return f, state


def build(spec):
    if isinstance(spec, tuple) and spec and spec[0] == "oc":
        return mk_oc(spec[1])
    if isinstance(spec, tuple) and spec and spec[0] == "g":
        return mk_g(spec[1])
    return mk_tuple(spec)


def bridge(a):
    """a = (tag, vrms, rext, rb, C, spec, T, t_meas, vc0, outage, phase). Max 200 ms terminal VA from t_meas, min
    bus, min half-cycle terminal peak, longest run below LOWPK, R_S replica peak (tau 10 s) and the load state."""
    tag, vrms, rext, rb, C, spec, T, t_meas, vc0, outage = a[:10]
    phi = a[10] if len(a) > 10 else 0.0
    ld, st = build(spec)
    w = 2 * math.pi * F; dt = 1 / (F * N); R = rext + rb
    vc = (SQ2 * vrms - 2 * RW.VD - 1.0) if vc0 is None else vc0
    K = int(T * F * N); Wn = int(round(0.2 * F * N)); k0 = int(t_meas * F * N)
    ci = [0.0] * (K + 1); cv = [0.0] * (K + 1)
    vmin = 1e9; hp = 0.0; hpmin = 1e9; last = 1; run = 0; runmax = 0; rep = 0.0; repmax = 0.0
    rs = RW.RS * 1.05
    for k in range(K):
        t = k * dt
        vs = SQ2 * vrms * math.sin(w * t + phi)
        if outage and outage[0] <= t < outage[1]:
            vs = 0.0
        i = (abs(vs) - 2 * RW.VD - vc) / R
        if i < 0: i = 0.0
        vt = abs(vs) - i * rext
        ip = (vt - RW.V_PFB_D) / RW.R_PFB if vt > RW.V_PFB_D else 0.0
        it = i + ip
        pw = ld(t, vc)
        il = (pw / RW.ETA) / vc if vc > 5.0 else 0.0
        vc += (i - il) * dt / C
        if vc < 0: vc = 0.0
        ci[k + 1] = ci[k] + it * it; cv[k + 1] = cv[k] + vt * vt
        rep += (i * i * rs - rep) * dt / 10.0
        if rep > repmax: repmax = rep
        if k >= k0 and vc < vmin: vmin = vc
        sg = 1 if vs >= 0 else -1
        if sg != last:
            if k >= k0 and hp > 0:
                hpmin = min(hpmin, hp)
                if hp / SQ2 < LOWPK:
                    run += 1; runmax = max(runmax, run)
                else:
                    run = 0
            hp = 0.0; last = sg
        hp = max(hp, vt)
    va = 0.0
    for k in range(k0, K - Wn + 1):
        irms = math.sqrt((ci[k + Wn] - ci[k]) / Wn); vtr = math.sqrt((cv[k + Wn] - cv[k]) / Wn)
        if irms * vtr > va: va = irms * vtr
    return dict(tag=tag, va=va, vmin=vmin, vtpk=hpmin / SQ2, run=runmax, rep=repmax, st=dict(st))


def corners():
    for (v, s) in RW.SUP:
        for cm, rm in RW.CORN:
            yield v, s, cm, rm


PH4 = [k * math.pi / 4 for k in range(4)]   # 4 AC phases over a half-cycle (the bridge is |v|)


# ---------------------------------------------------------------- sections helpers
def filt_peak(wave, tau, T=2.2, dt=2e-5, t0=0.6):
    y = wave(0.0); m = 0.0; t = 0.0
    while t < T:
        y += (wave(t) - y) * dt / tau
        if t > t0 and y > m: m = y
        t += dt
    return m


def normal_wave(pattern, tx_settle, rad_settle, inrush, rad_cont):
    """Total VBUCK current (A, at VMIN) in normal operation: the throttle holds I_CAP; during a TX block the first
    tx_settle carries the whole burst on top of I_CAP, then max(I_CAP, rest with the burst); a radar step of the
    island peak, unthrottled for rad_settle (P-CAP4-R <= 19 ms), coincident with each block start; the U90 enable
    inrush at I_OS max for 3 ms at t = 1.0 s coincident with a block (FW-TX1 forbids it; conservative)."""
    rad = P_RAD_PK if rad_cont else 0.0
    i_hold = (REST - TXAVG + TXB + rad) / VMIN
    i_idle = max(I_CAP, (REST + rad) / VMIN)

    def wv(t):
        x = t % 0.2
        i = i_idle
        for off, w in pattern:
            if off <= x < off + w:
                i = (I_CAP + TXB / VMIN) if (x - off) < tx_settle else max(I_CAP, i_hold)
            if off <= x < off + rad_settle and not rad_cont:
                i += P_RAD_PK / VMIN
        if inrush and 1.0 <= t < 1.003:
            i += I_OS_MAX
        return i
    return wv


def normal_rest(rad_cont):
    """Rest current (A, VMIN) with the branch off: continuous RX, a 10 ms 21 dBm burst per 200 ms, radar AWAKE
    window (or the island at peak continuously, stress)."""
    base = (REST_RX + (P_RAD_PK if rad_cont else 0.0)) / VMIN

    def wv(t):
        return base + ((TXB - RX) / VMIN if (t % 0.2) < 0.010 else 0.0)
    return wv


def t_off_bounds(vq_lo=V_SYS[0]):
    """Minimum and maximum off-time from the latch set (C_T starts at 0 V). Rev 4: vq_lo = V_SYS min less the R96 drop."""
    vq_hi = V_SYS[1]
    rmin = R_T * (1 - R_T_TOL); rmax = R_T * (1 + R_T_TOL)
    cmin = C_T * C_T_LO; cmax = C_T * C_T_HI
    vinf_min = vq_hi + I_LK_CHG * rmin
    tmin = rmin * cmin * math.log(vinf_min / (vinf_min - VIT[0]))
    vinf_max = vq_lo + I_LK_DIS * rmax
    tmax = rmax * cmax * math.log(vinf_max / (vinf_max - VIT[2]))
    return tmin, tmax, vinf_min, vinf_max


def t_off_from(v0):
    rmin = R_T * (1 - R_T_TOL); cmin = C_T * C_T_LO
    vinf = V_SYS[1] + I_LK_CHG * rmin
    if v0 >= VIT[0]:
        return 0.0
    return rmin * cmin * math.log((vinf - v0) / (vinf - VIT[0]))


# ---------------------------------------------------------------- main
def main():
    global I_OS_MAX, P_OS_NEW
    print("# H-VA-FAULT plan rev 8 numbers (va_fault_plan.py): O2 + interlock + UI lock + poll one-shot + armed clocked clear + supply preset, PLAN ONLY\n")
    print(f"Calculations, not measurements. {N} steps/cycle, 60 Hz, Python {sys.version.split()[0]}. Set point "
          f"{P_CAP:.2f} W, I_CAP max {I_CAP * 1e3:.1f} mA at VBUCK {VMAX} V. Rest (screen on, hold-up recharge, radar "
          f"AWAKE window {AW * 1e3:.2f} mW) {REST:.4f} W; with continuous RX {REST_RX:.4f} W; radar island peak "
          f"{P_RAD_PK:.3f} W. Review returns #8 7680493133, 7681962696, 7683241457, 7682902984, 7684593122, 7685933074 (rev 6), 7688104373 (rev 7) and 7690896855 (rev 8).\n")
    S = {}

    # ---- 2 first (I_OS max feeds everything)
    i_need = P_CAP / VMAX - 0.5 * BF.REST_DARK / VMAX
    r_new = BF.pick_backstop(1.10 * i_need)
    ios_old = (BF.ios(76.8 * 1.01)[0], BF.ios(76.8)[1], BF.ios(76.8 * 0.99)[2])
    ios_new = (BF.ios(r_new * 1.01)[0], BF.ios(r_new)[1], BF.ios(r_new * 0.99)[2])
    I_OS_MAX = ios_new[2] / 1000
    P_OS_NEW = I_OS_MAX * VMAX
    I_ABS = (REST_RX + (TXB - RX) + P_RAD_PK) / VMAX + I_OS_MAX     # largest sensed current with the fault

    print("## 1. Trip comparator: tolerance stack, divider, filter\n")
    print("| Term | Value | Source |\n|---|---|---|")
    for t, v, s in (("R96 20 mΩ (WSLP1206R0200FEA)", f"±{R96_TOL * 100:.1f} % (1 % + TCR 75 ppm/K × 65 K)", "Vishay WSLP [verify TCR]; E"),
                    ("U118 INA186A3 gain 100 V/V", f"±{G_ERR * 100:.1f} %; V_OS ±50 µV", "TI SBOS318B §7.5 (C)"),
                    ("Divider 715 k / 523 k 0.1 %", f"ratio ±{2 * R_DIV_TOL * 100:.1f} %", "E96 0.1 % thin film"),
                    ("U119 TLV4041R5 V_IT+ / V_IT−", "0.490–0.510 / 0.4704–0.4896 V (−40…125 °C)", "TI SNVSB04C §6.5 (C)"),
                    ("U119 hysteresis (spec bound)", f"{(VITN[0] - VIT[0]) * -1e3:.1f}…{(VIT[2] - VITN[1]) * 1e3:.1f} mV; typ 20 mV not credited", "SNVSB04C (C)"),
                    ("C_F GRM31C5C1H104JA01L", "100 nF C0G ±5 %", "Murata (C)")):
        print(f"| {t} | {v} | {s} |")
    print(f"\nk = {K_DIV:.4f}, R_par {RPAR / 1e3:.1f} kΩ: **τ {TAU[0] * 1e3:.1f} / {TAU[1] * 1e3:.1f} / {TAU[2] * 1e3:.1f} ms**. "
          f"Trip **{ITR[0] * 1e3:.0f} / {ITR[1] * 1e3:.0f} / {ITR[2] * 1e3:.0f} mA**; release window "
          f"{IREL[0] * 1e3:.0f}–{IREL[1] * 1e3:.0f} mA. The model uses a trip and release pair from the same part: trip max "
          f"{ITR[2] * 1e3:.0f} with release max {IREL[1] * 1e3:.0f} mA for VA (latest trip, earliest release); trip min "
          f"{ITR[0] * 1e3:.0f} for nuisance. Spec hysteresis can be ≈ 0: the latch, not the hysteresis, makes the trip "
          "one event.\n")
    S["OCP-DIV"] = "715 k / 523 k"
    S["OCP-TAU-MS"] = f"{TAU[0] * 1e3:.1f} / {TAU[1] * 1e3:.1f} / {TAU[2] * 1e3:.1f}"
    S["OCP-TRIP-MA"] = f"{ITR[0] * 1e3:.0f} / {ITR[1] * 1e3:.0f} / {ITR[2] * 1e3:.0f}"

    print("## 2. U90 RILIM resize\n")
    print(f"Normal branch need {i_need * 1e3:.0f} mA; required I_OS,min ≥ {1.1 * i_need * 1e3:.0f} mA.\n")
    print("| RILIM | I_OS min / nom / max mA | min ≥ 1.10 × need? |\n|---|---|---|")
    print(f"| 76.8 k (now) | {ios_old[0]:.0f} / {ios_old[1]:.0f} / {ios_old[2]:.0f} | **no** |")
    print(f"| **{r_new} k (plan)** | **{ios_new[0]:.0f} / {ios_new[1]:.0f} / {ios_new[2]:.0f}** | yes ({ios_new[0] / (i_need * 1e3):.3f} × need) |\n")
    print(f"Largest sensed current with a branch fault I_abs = rest with a 21 dBm burst and the radar island at peak + "
          f"I_OS max = **{I_ABS * 1e3:.0f} mA** ({I_ABS * VMAX:.3f} W).\n")
    S["OCP-RILIM"] = f"{r_new} k: {ios_new[0]:.0f} / {ios_new[1]:.0f} / {ios_new[2]:.0f} mA (need {i_need * 1e3:.0f} mA)"
    S["OCP-IABS-MA"] = f"{I_ABS * 1e3:.0f}"

    # ---- 3 timer
    print("## 3. Latch and minimum off-time\n")
    v_tmin = V_SYS[0] - R96 * (1 + R96_TOL) * I_ABS                     # rev 4: V_SYS min at the timer (R96 drop at I_abs)
    tmin, tmax, vi1, vi2 = t_off_bounds(v_tmin)
    t_arm_need = tmax + T_ON[1] + 5 * POLL + POLL_WD
    assert T_ARM >= t_arm_need + 2 * POLL_WD, (T_ARM, t_arm_need)      # rev 5: + one poll for POLL_ALLOW; rev 6: + one poll for the clocked clear
    rdis = R_D + R_DSON
    t_dis = rdis * C_T * C_T_HI * math.log((V_SYS[1] + 0.3) / V_ZERO)
    t_dis_vit = rdis * C_T * C_T_HI * math.log((V_SYS[1] + 0.3) / VITN[0])
    y0 = filt_peak(normal_rest(True), TAU[0])                            # highest filtered rest at the clear (branch off, stress)
    y0 = filt_peak(normal_rest(False), TAU[0])                           # legal: highest filtered rest at the clear
    y0s = filt_peak(normal_rest(True), TAU[0])                           # stress: radar island at peak continuously
    t_re = TAU[0] * math.log((I_ABS - y0) / (I_ABS - ITR[0]))
    t_res = TAU[0] * math.log((I_ABS - y0s) / (I_ABS - ITR[0])) if y0s < ITR[0] else 0.0
    tau_d = rdis * C_T * C_T_HI
    v_res = VIT[2] * math.exp(-t_res / tau_d)                            # C_T starts the clear at V_IT+ max
    t_off_res = t_off_from(v_res)
    i_rest_off = filt_peak(normal_rest(False), TAU[2]); i_rest_st = filt_peak(normal_rest(True), TAU[2])
    t_rel = TAU[2] * math.log((ITR[2] - i_rest_off) / (IREL[0] - i_rest_off)) if IREL[0] > i_rest_off else float("inf")
    print("| Quantity | Value | Basis |\n|---|---|---|")
    print(f"| T_off min | **{tmin:.3f} s** | R_T −1 %, C_T −30 %, V_Q = V_SYS max 3.533 V, leakage +0.10 µA (charging), U120 V_IT+ min 0.490 V, C_T from 0 V |")
    print(f"| T_off max | **{tmax:.3f} s** | R_T +1 %, C_T +25 %, V_Q = V_SYS min {v_tmin:.3f} V (3.200 V less the R96 drop at I_abs; rev 4), leakage −1.05 µA (discharging; V∞ {vi2:.3f} V), V_IT+ max 0.510 V |")
    print(f"| T_ARM (ARMING timeout) | **{T_ARM:.2f} s** ≥ {t_arm_need + 2 * POLL_WD:.3f} s (margin {(T_ARM - t_arm_need - 2 * POLL_WD) * 1e3:.0f} ms) | T_off max + U90 t_on 3 ms + 5 polls + poll watchdog 15 ms + one poll for U132 POLL_ALLOW to rise after UI_ALLOW = 1 (rev 5) + one poll from T_UP to the clocked clear (rev 6); rev 7 T_ARM 1.35 s (lead ruling A1), CLR_ARM is written with UI_ALLOW so it adds no time |")
    print(f"| Discharge to 1 mV | ≤ {t_dis * 1e3:.2f} ms | R_D {R_D:.0f} Ω + R_DS(on) ≤ {R_DSON:.0f} Ω [E], C_T +25 %, from V_SYS max + 0.3 V |")
    print(f"| Discharge below V_IT− (U120 output low, clear released) | ≤ {t_dis_vit * 1e3:.2f} ms | same |")
    print(f"| Fastest re-trip after a clear | ≥ **{t_re * 1e3:.1f} ms** | τ min, from the highest rest {y0 * 1e3:.0f} mA, at I_abs {I_ABS * 1e3:.0f} mA, trip min |")
    print(f"| TRIP release after the branch goes off | ≤ {t_rel * 1e3:.0f} ms ≪ T_off min | τ max, from the trip max to the release min {IREL[0] * 1e3:.0f} mA; filtered rest with the branch off (RX + 21 dBm bursts, radar AWAKE) peaks at {i_rest_off * 1e3:.0f} mA (stress, radar at peak continuously: {i_rest_st * 1e3:.0f} mA) |")
    print(f"| Fastest re-trip, stress (radar island at peak continuously) | ≥ {t_res * 1e3:.2f} ms | from {y0s * 1e3:.0f} mA; C_T residual ≤ {v_res * 1e3:.2f} mV (from V_IT+ max, τ_d {tau_d * 1e3:.2f} ms), next T_off ≥ {t_off_res:.3f} s |")
    print(f"\nAt the clear C_T sits at V_IT+ (≤ 0.510 V), not at V_SYS. The legal re-trip spacing ({t_re * 1e3:.1f} ms) is "
          f"{t_re / tau_d:.0f} discharge time constants, so the next T_off starts from ≈ 0 V; even the stress re-trip "
          f"({t_res * 1e3:.2f} ms) leaves ≤ {v_res * 1e3:.2f} mV and T_off ≥ {t_off_res:.3f} s. The rest with the branch off "
          f"(filtered peak {i_rest_off * 1e3:.0f} mA) is below the release minimum ({IREL[0] * 1e3:.0f} mA), so TRIP always falls and "
          "the clear is never blocked. A residual start voltage v0 shortens T_off: T_off(v0) at v0 = 0.1 / 0.2 / 0.3 V = "
          + " / ".join(f"{t_off_from(v):.3f}" for v in (0.1, 0.2, 0.3)) + " s; any v0 (down to T_off = 0, e.g. U120 stuck "
          "high) is covered by the retry cases of §5, which use T_off = 0 as a fault variant.\n")
    tau_dd = rdis * C_T * C_T_HI
    print("**Two timing origins (rev 4, parts #8 7683241457 finding 4).** C_T only charges while Q = 1 with FORCE = 0 "
          "and is discharged by Q97 whenever OC_OK = 1 or FORCE = 1 (τ_d ≤ "
          f"{tau_dd * 1e6:.0f} µs). (i) **Trip origin:** while the branch runs C_T is held at ≈ 0 V, so a trip starts a "
          f"full T_off from ≤ 1 mV: enable-to-enable spacing under a fault ≥ re-trip + T_off ≥ {t_re * 1e3:.1f} ms + "
          f"{tmin:.3f} s (stress {t_res * 1e3:.2f} ms + {t_off_res:.3f} s). (ii) **Force-release origin:** a force pulse "
          "that starts δ after a clear meets C_T still near V_IT+ (≤ 0.510 V) and leaves v = V_IT+·e^(−(δ + t_p)/τ_d); "
          "after the release the latch is set and the branch comes back T_off(v) later, from 0 (C_T still above V_IT−) "
          "up to T_off max. This delay is **not a retry spacing**: the force only removes an enable that the clear had "
          "already granted. A full T_off needs δ + t_p ≥ the 2.06 ms discharge.\n")
    print("| δ after the clear | Force width t_p | C_T left (V_IT+ max, τ_d max) | Branch back after the release | From the force start |\n|---|---|---|---|---|")
    fclr = []
    for d_, tp_ in ((0.0, 0.00001), (0.0, 0.0001), (0.0, 0.00019), (0.0, 0.0005), (0.0, 0.001), (0.0, t_dis),
                    (0.005, 0.0001), (0.050, 0.0001)):
        v_ = VIT[2] * math.exp(-(d_ + tp_) / tau_dd)
        to_ = 0.0 if v_ >= VITN[0] else t_off_from(v_)
        fclr.append((d_, tp_, v_, to_))
        print(f"| {d_ * 1e3:.0f} ms | {tp_ * 1e3:.2f} ms | {v_ * 1e3:.1f} mV | {to_:.3f} s | {tp_ + to_:.3f} s |")
    v240 = [x for x in fclr if abs(x[1] - 0.00019) < 1e-9][0]
    print(f"\nThe reviewer's case (C_T ≈ 0.240 V after a force at the clear) is the 0.19 ms row: **{v240[3]:.3f} s** from "
          "the release. **Budgets (rev 4):** the shortest retry spacing (DU6 hardware retries, §5 retry cases) uses the "
          f"trip origin, ≥ {t_res * 1e3 + t_off_res * 1e3:.0f} ms (stress); firmware forces are ≥ 5 ms wide (UI_ALLOW "
          "locks last ≥ the 30 s hold-off; a PANEL_RST panel re-init pulse is ≥ 5 ms by FW rule), so they always start "
          f"a full T_off ≥ {tmin:.3f} s; a sub-2 ms SUP_OK glitch is a hardware fault covered by the T_off = 0 variant "
          f"(§5). The longest healthy off-time from any release is T_off max {tmax:.3f} s (C_T from 0 V), which sets "
          f"T_ARM {T_ARM:.2f} s. P-OC4 tests force pulses at the clear (0.1 / 1 / ≥ 2.1 ms) and 5 / 50 ms after it "
          "against this table.\n")
    print("At power-up and after any S31 reset FORCE is held through the whole boot (rev 5: U132 POLL_ALLOW falls ≤ "
          f"T_PW max {T_PW[2] * 1e3:.0f} ms after the last STAT_LD edge, so FORCE rises ≤ {T_PW[2] * 1e3:.0f} ms after "
          "reset assertion whatever GPIO24 or U127 retain; PANEL_RST_out and the UI_ALLOW 4.7 k pull-down at a PCA9536 "
          "POR are kept as second paths), ≫ the 2.06 ms discharge, so the first T_off starts from ≤ 1 mV. A missed "
          "PCA9536 POR (SCPS125H §10.1) is the U127 stuck row of plan §2.8.\n")
    # rev 5 finding 4: enable opportunities in a hang use the stress spacing, the initial enable counted separately
    t_space_st = t_res + t_off_res
    n_ret = math.floor(WDO_MAX / t_space_st)
    n_opp = 1 + n_ret
    print(f"**Enable opportunities before WDO (rev 5, parts finding 4).** Stress spacing re-trip {t_res * 1e3:.2f} ms + "
          f"T_off from the stress residual {t_off_res:.3f} s = {t_space_st:.4f} s. In WDO max {WDO_MAX} s: the initial "
          f"enable at t = 0 plus floor({WDO_MAX} / {t_space_st:.4f}) = {n_ret} retries = **{n_opp} enable "
          "opportunities** (rev 4 said 4 by using the nominal spacing). With U132 (rev 5) a hung S31 stops polling, so "
          f"POLL_ALLOW forces the latch ≤ {T_PW[2] * 1e3:.0f} ms after the last poll and (rev 6, clocked clear) the hang sees no re-"
          f"enable; {n_opp} is the bound if the hang keeps the poll timer running (FW single fault).\n")
    # ---- rev 6 clocked clear (parts #8 7685933074 finding 2)
    il9 = il9_reset_at_clear()
    il9_rom = il9_reset_at_clear(rom_edges=(0.005, 0.020, 0.040))
    print("**Clocked clear (rev 6, parts #8 7685933074 finding 2).** Rev 5 cleared U124 by level: CLR̅ = ¬(T_UP ∧ "
          "PRE̅). In ARMING a no-WDO reset can retain UI_ALLOW = 1 and PANEL_RST high; if T_UP crossed after the reset "
          "but before U132 timed out, U124 cleared and U90 newly enabled after reset assertion. Rev 6 makes the poll the "
          "only clear path: **U124 CLK = STAT_LD inverted by U133 SN74LVC1G14 (the clock edge is the falling edge that "
          "starts each poll strobe), D = U125 NOR(OC_OK, T_UP) (SN74LVC1G02, was the 1G00 NAND), CLR̅ tied high, "
          "PRE̅ = ¬(TRIP ∨ FORCE) asynchronous and dominant.** OFF ← 0 only at a poll edge with T_UP high and PRE̅ high; "
          "while the branch runs OC_OK (= Q̅) = 1 holds D = 0. After reset assertion no poll strobe exists: the pad is retained or released to its 10 k "
          "pull-up (a rising edge, which neither clocks U124 nor triggers U132), so **no clear and no fresh U90 enable "
          "is possible until the app has polled**, and the app writes UI_ALLOW = 0 and PANEL_RST = 0 before that poll "
          "(FORCE high at the first clock). This holds for every reset class and is independent of U132 timing; U132 "
          f"still bounds how long an enable that existed before the reset lasts (FORCE ≤ T_PW max {T_PW[2] * 1e3:.0f} ms "
          "after the last poll edge).\n")
    print("| IL9 reset-at-clear logic model (no-WDO reset at t = 0 in ARMING, UI_ALLOW and PANEL_RST retained high) | "
          "Runs | Fresh U90 enables after reset assertion | Latest FORCE from reset assertion |\n|---|---|---|---|")
    print(f"| Rev 5 level clear | {il9['rev5']['runs']} | **{il9['rev5']['fresh']}** (e.g. last poll {il9['rev5']['ex'][0] * 1e3:.1f} ms before, t_w {il9['rev5']['ex'][2] * 1e3:.0f} ms, T_UP at {il9['rev5']['ex'][3] * 1e3:+.1f} ms: enable at {il9['rev5']['ex'][5] * 1e3:.1f} ms) | {il9['rev5']['f_end'] * 1e3:.0f} ms |")
    print(f"| **Rev 6 clocked clear** | {il9['rev6']['runs']} | **{il9['rev6']['fresh']}** | {il9['rev6']['f_end'] * 1e3:.0f} ms |")
    print(f"| Rev 6 sensitivity: ROM/bootloader toggles GPIO2 at 5 / 20 / 40 ms (must not happen; P-OC8 stop) | {il9_rom['rev6']['runs']} | {il9_rom['rev6']['fresh']} | {il9_rom['rev6']['f_end'] * 1e3:.0f} ms |")
    print("\nEnumeration: last poll edge 0 / 0.5 / 1 / 2 / 5 / 10 / 14.5 ms before the reset; pad retained or released; "
          "U132 t_w 25 / 33 / 45 ms; T_UP crossing −20 … +60 ms in 0.5 ms steps; TRIP none or released at −5 / 2 / 10 / "
          "20 ms; app write at 300 ms (slow boot). An enable granted by the last pre-reset poll (clock at or before "
          f"reset assertion) is not fresh: it ends ≤ {il9['rev6']['f_end'] * 1e3:.0f} ms (FORCE) + 1 ms (LED) / + 3 ms "
          f"(U90 EN) / + 1 ms after EN (island, T_OFF_HW) = **radar off ≤ {(il9['rev6']['f_end'] + 0.003 + CR.T_OFF_HW) * 1e3:.0f} "
          "ms** from reset assertion (rev 5 IL9 said 46 ms for the radar; corrected). The rev 6 result depends on the "
          "S31 ROM and bootloader not driving GPIO2 low ([verify]: P-OC8 scopes GPIO2 from reset assertion; a GPIO2 "
          "edge is a stop and the fix is to move STAT_LD to a pin the ROM provably leaves alone).\n")
    il9r7 = il9_r7()
    def _g(a_, f_):
        return il9r7.get((a_, f_), dict(runs=0, fresh_runs=0, last=0.0, first_min=None))
    print("**Supply preset and armed clear (rev 7, parts #8 7688104373 finding 2).** Rev 6 left a path with no poll edge: "
          "U124 already clear (READY, OC_OK = 1), RUN_ON_AC drops and returns, and U90 EN = ¬SHED ∧ RUN_ON_AC ∧ OC_OK "
          "rises again on the return, including after reset assertion before U132 times out. Rev 7: **FORCE = "
          "¬(SUP_AC_OK ∧ PANEL_RST_out ∧ POLL_ALLOW) with SUP_AC_OK = SUP_OK ∧ RUN_ON_AC (U134A, SN74LVC2G08)**, so any "
          "RUN_ON_AC low presets U124 (OFF = 1) and discharges C_T; and **D = NOR(OC_OK, T_UPA), T_UPA = T_UP ∧ CLR_ARM "
          "(U134B)**, CLR_ARM = U127 P2 with a 4.7 k pull-down (inhibit at PCA9536 POR, at reset of U127 and when the "
          "pin floats). OC_OK can then only rise at a STAT_LD falling edge with T_UP ∧ CLR_ARM ∧ PRE̅, and the U90 EN "
          "inputs that can rise without a clock (PRE̅, RUN_ON_AC) both preset OC_OK = 0 while low. Firmware writes "
          "CLR_ARM = 1 only in ARMING (same PCA9536 write as UI_ALLOW) and 0 at READY entry, so in READY a supply return "
          "leaves the branch off until SUPPLY_WAIT → ARMING.\n")
    print("| IL9 rev 7 family (logic model, 0.1 ms steps; app first poll at 300 ms) | Runs per arch | Rev 6: runs with a fresh U90 EN rise / latest EN high | **Rev 7: runs with a fresh U90 EN rise / latest EN high** |\n|---|---|---|---|")
    fam_txt = (("A", "A: READY, no-WDO reset at 0, RUN_ON_AC low at t_d −50…+10 ms for 0.5–60 ms (reviewer case)"),
               ("B", "B: ARMING, no-WDO reset at 0, CLR_ARM retained 1, T_UP −20…+60 ms, TRIP none / released −5…20 ms"),
               ("C", "C: B + RUN_ON_AC low at −20 / −5 / 0 / 10 ms for 2 / 20 ms"),
               ("D1", "D1 sensitivity: B + ROM STAT_LD edges at 5 / 20 / 40 ms (must not happen; P-OC8 stop)"),
               ("D2", "D2 sensitivity: READY + reset with SHED = 1, BL_EN↑ glitch at 1…100 ms clears SHED (P-OC8 stop)"),
               ("A0", "A0: READY, no reset, polls running, RUN_ON_AC blip 0.5–200 ms (counted after the return)"),
               ("A1", "A1: A0 in ARMING (CLR_ARM = 1): intended re-enable, time from the return"))
    for f_, txt in fam_txt:
        a6, a7 = _g("rev6", f_), _g("rev7", f_)
        x6 = f"{a6['fresh_runs']} / {a6['last'] * 1e3:.1f} ms"
        x7 = f"**{a7['fresh_runs']}** / {a7['last'] * 1e3:.1f} ms"
        if f_ == "A1":
            x6 += f" (first {a6['first_min'] * 1e3:.1f} ms)" if a6["first_min"] is not None else ""
            x7 += f" (earliest {a7['first_min'] * 1e3:.1f} ms after the return)" if a7["first_min"] is not None else ""
        print(f"| {txt} | {a7['runs']} | {x6} | {x7} |")
    a7a, a7b, a7c = _g("rev7", "A"), _g("rev7", "B"), _g("rev7", "C")
    d2 = _g("rev7", "D2"); d1 = _g("rev7", "D1"); a1 = _g("rev7", "A1")
    ok7 = a7a["fresh_runs"] == 0 and a7b["fresh_runs"] == 0 and a7c["fresh_runs"] == 0 and _g("rev7", "A0")["fresh_runs"] == 0
    print(f"\nRev 7 result: **{'no' if ok7 else 'SOME'} fresh U90 enable** from reset assertion in families A–C and no "
          "re-enable after a supply return in READY (A0). Families D1/D2 depend on the S31 ROM leaving GPIO43 "
          "(STAT_LD, rev 7) and GPIO23 (BL_EN) quiet ([verify], P-OC8): a ROM STAT_LD edge with CLR_ARM retained can "
          f"still clear (D1 {d1['fresh_runs']} runs), and a BL_EN glitch with SHED = 1 can re-enable an already-clear "
          f"latch until FORCE (D2 {d2['fresh_runs']} runs, EN high at most until {d2['last'] * 1e3:.1f} ms; the radio "
          "is held in reset by the S31 reset and the island needs a fresh RADAR_EN edge, so no RF and no island load in "
          "that window). Intended path (A1): earliest re-enable "
          + (f"{a1['first_min'] * 1e3:.0f} ms" if a1["first_min"] is not None else "none")
          + " after the supply return (≥ T_off min).\n")
    S["OCP-IL9-R7-A"] = f"rev6 {_g('rev6', 'A')['fresh_runs']} / rev7 {a7a['fresh_runs']} of {a7a['runs']}"
    S["OCP-IL9-R7-B"] = f"rev6 {_g('rev6', 'B')['fresh_runs']} / rev7 {a7b['fresh_runs']} of {a7b['runs']}"
    S["OCP-IL9-R7-C"] = f"rev6 {_g('rev6', 'C')['fresh_runs']} / rev7 {a7c['fresh_runs']} of {a7c['runs']}"
    S["OCP-IL9-R7-A0"] = f"rev6 {_g('rev6', 'A0')['fresh_runs']} / rev7 {_g('rev7', 'A0')['fresh_runs']} of {_g('rev7', 'A0')['runs']}"
    S["OCP-IL9-R7-D2-MS"] = f"{d2['last'] * 1e3:.1f}"
    S["OCP-IL9-R7-OK"] = "pass" if ok7 else "FAIL"
    a2 = il9_a2()
    ma, mr = a2["min_after"], a2["min_rel"]
    print(f"**IL9 A2 (rev 8, parts #8 7690896855 finding 2): short-pulse discharge while C_T charges.** A supply dip "
          f"(RUN_ON_AC or SUP_OK low, FORCE) of width w at t_d after the ARMING release discharges C_T through Q97 "
          f"(τ_d max {a2['tau_d'] * 1e3:.3f} ms); charging resumes from the residual. Analytic, t_d 0–{a2['tmin']:.3f} s "
          f"(5 ms) × w 1 µs–200 ms ({len(a2['rows'])} cases).\n")
    print("| w | Residual left (worst t_d) | Shortest delay after the return | Shortest time from the ARMING release |\n|---|---|---|---|")
    for w in (1e-6, 1e-5, 1e-4, 5e-4, 1e-3, 2.06e-3, 5e-3, 0.02, 0.2):
        rs_ = [r for r in a2["rows"] if r[1] == w]
        r1 = min(rs_, key=lambda r: r[4]); r2 = min(rs_, key=lambda r: r[5])
        print(f"| {w * 1e3:g} ms | {r1[3] * 1e3:.1f} mV (t_d {r1[0] * 1e3:.0f} ms) | {r1[4] * 1e3:.1f} ms | {r2[5] * 1e3:.1f} ms |")
    print(f"\nShortest delay after a return {ma[4] * 1e3:.1f} ms (w {ma[1] * 1e6:.0f} µs at t_d {ma[0] * 1e3:.0f} ms): a dip "
          f"shorter than the 2.06 ms discharge does **not** restart a full T_off in ARMING. That is safe: the shortest "
          f"time from the release to T_UP is **{mr[5] * 1e3:.1f} ms ≥ T_off min {a2['tmin'] * 1e3:.1f} ms** "
          f"({'pass' if a2['ok'] else '**FAIL**'}), because C_T never exceeds the uninterrupted charge from the release, "
          "and the clear still needs CLR_ARM = 1, PRE̅ high (supply back) and a STAT_LD edge. READY: C_T is held at 0 by "
          "Q97 (OC_OK = 1), so a return starts a full T_off; SUPPLY_WAIT / LOCKED / STUCK_OFF: UI_ALLOW = 0 → FORCE "
          "holds C_T at 0. A sub-µs PRE̅ glitch with C_T at 0 gives only a ns U90 EN low pulse, never an extra enable.\n")
    S["OCP-IL9-A2"] = (f"{len(a2['rows'])} cases; min after return {ma[4] * 1e3:.1f} ms; min from release "
                       f"{mr[5] * 1e3:.1f} ms >= {a2['tmin'] * 1e3:.1f} ms: {'pass' if a2['ok'] else 'FAIL'}")
    print("**Clock and timing details.** T_UP is asynchronous to the clock; a setup violation can only delay the clear "
          "by one poll or give a ns-scale metastable output, far shorter than the TPS2553 turn-on [verify t_on min], and "
          "after reset assertion there is no clock, so no metastable event either. The strobe stays low ≥ 1 µs (FW rule) "
          "so the 74HC165 PL̅ level load (t_w ≈ 80 ns) and U124 see it; the clear lands ≤ one poll (≤ "
          f"{POLL_WD * 1e3:.0f} ms) after T_UP, so the branch is back 0.462–{tmax + POLL_WD:.3f} s after a trip and T_ARM "
          f"{T_ARM:.2f} s keeps {(T_ARM - t_arm_need - 2 * POLL_WD) * 1e3:.0f} ms margin (row above). Hang: with the polls "
          f"stopped there is **no re-enable** (no clock); with the poll timer running the {n_opp} opportunities stay "
          "(each one ledgered under FW-POLL-LEDGER, §9). Rev 7: CLR_ARM = 0 outside ARMING, so a hang in READY with "
          f"polls running gives ≤ 1 enable (the one already granted; no hardware retry); a hang in ARMING ≤ {n_opp}.\n")
    S["OCP-IL9-R5-FRESH"] = f"{il9['rev5']['fresh']} of {il9['rev5']['runs']}"
    S["OCP-IL9-R6-FRESH"] = f"{il9['rev6']['fresh']} of {il9['rev6']['runs']}"
    S["OCP-IL9-ROM-FRESH"] = f"{il9_rom['rev6']['fresh']}"
    S["OCP-IL9-RADAR-MS"] = f"{(il9['rev6']['f_end'] + 0.003 + CR.T_OFF_HW) * 1e3:.0f}"
    S["OCP-TARM-NEED"] = f"{t_arm_need + 2 * POLL_WD:.3f}"
    S["OCP-NOPP"] = f"{n_opp} (1 initial + {n_ret} retries at {t_space_st:.4f} s)"
    S["OCP-TOFF-SET"] = f"{tmin:.3f}"
    S["OCP-TOFF-S"] = f"{tmin:.2f}–{tmax:.2f}"
    S["OCP-TOFF-MAX"] = f"{tmax:.3f} at V_SYS {v_tmin:.3f} V"
    S["OCP-TARM"] = f"{T_ARM:.2f}"
    t_zero = tau_dd * math.log(VIT[2] / VITN[0])
    S["OCP-FCLR"] = f"{v240[3]:.3f} s at {v240[2] * 1e3:.0f} mV (0.19 ms force at the clear); 0 s for t_p < {t_zero * 1e6:.0f} µs; full T_off at ≥ {t_dis * 1e3:.2f} ms"
    S["OCP-TDIS-MS"] = f"{t_dis * 1e3:.2f}"
    S["OCP-TRE-MS"] = f"{t_re * 1e3:.1f} (stress {t_res * 1e3:.2f}, residual ≤ {v_res * 1e3:.2f} mV, T_off ≥ {t_off_res:.3f} s)"

    # ---- 4 normal no-trip
    print("## 4. No nuisance trip: filtered peak at τ min against the trip minimum\n")
    cases = [
        ("N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms", [(0.0, 0.010)], 0.003, 0.0, False, False),
        ("N2 N1 + U90 enable inrush I_OS max 3 ms coincident", [(0.0, 0.010)], 0.003, 0.0, True, False),
        ("N3 N2 + radar step 88 mA unthrottled 19 ms at each block", [(0.0, 0.010)], 0.003, 0.019, True, False),
        ("N4 DU3 6 + 4 ms at 95 ms + radar 19 ms + inrush", [(0.0, 0.006), (0.095, 0.004)], 0.003, 0.019, True, False),
        ("N5 DU3 2 × 5 ms at 50 ms + radar 19 ms + inrush", [(0.0, 0.005), (0.050, 0.005)], 0.003, 0.019, True, False),
        ("S1 sensitivity: N3 with every throttle settle 19 ms", [(0.0, 0.010)], 0.019, 0.019, True, False),
        ("S2 stress: radar at peak continuously (illegal overlap) + N2", [(0.0, 0.010)], 0.003, 0.0, True, True),
        ("S3 stress: S2 with every throttle settle 19 ms", [(0.0, 0.010)], 0.019, 0.0, True, True)]
    print("| Case | Filtered peak mA | Trip min mA | Margin |\n|---|---|---|---|")
    pk_leg = 0.0; pk_all = 0.0
    for nm, pat, txs, rs_, inr, rc in cases:
        pk = filt_peak(normal_wave(pat, txs, rs_, inr, rc), TAU[0])
        if nm.startswith("N"): pk_leg = max(pk_leg, pk)
        pk_all = max(pk_all, pk)
        print(f"| {nm} | {pk * 1e3:.1f} | {ITR[0] * 1e3:.0f} | {(ITR[0] / pk - 1) * 100:+.1f} % |")
    S["OCP-NORM-PK-MA"] = f"{pk_leg * 1e3:.1f}"
    S["OCP-NORM-MARGIN"] = f"{(ITR[0] / pk_leg - 1) * 100:+.1f} %"
    S["OCP-STRESS-PK-MA"] = f"{pk_all * 1e3:.1f}"
    print(f"\nWorst legal normal peak **{pk_leg * 1e3:.1f} mA**, margin **{(ITR[0] / pk_leg - 1) * 100:+.1f} %**; worst "
          f"including the sensitivity and stress rows {pk_all * 1e3:.1f} mA ({(ITR[0] / pk_all - 1) * 100:+.1f} %).\n")

    # ---- 5 closed-loop fault envelope
    print("## 5. Closed-loop single-fault envelope from 1 s\n")
    toff_min = tmin
    ocp = (ITR[2], IREL[1], TAU[2], toff_min)        # latest trip, earliest release, slowest filter, shortest off
    burst = (TXB - RX, 0.2, 0.010)
    rests = {"RX": (REST_RX, []), "TX": (REST_RX, [burst]), "TX+RAD": (REST_RX + P_RAD_PK, [burst])}

    def rest_spec(key, t_f, pre=None):
        b, tr = rests[key]
        return (b if pre is None else pre, t_f, b, [(a, per, w, t_f) for a, per, w in tr])

    def dc_run(p, T=3.2, dt=1 / (F * N)):
        f, st = mk_oc(p)
        t = 0.0
        while t < T:
            f(t, 20.0); t += dt
        return st

    def bis_const(key, target, kind="const", pwm=None):
        lo, hi = 0.0, (I_OS_MAX if kind == "const" else pwm)
        for _ in range(22):
            m = (lo + hi) / 2
            fa = ("const", m) if kind == "const" else ("pwm", (I_OS_MAX, pwm, m))
            p = dict(rest=rest_spec(key, 1.0), fault=fa, t_f=1.0, oc=(target, -1.0, TAU[2], 1e9), ios=I_OS_MAX)
            st = dc_run(p)
            if st["n"] == 0: lo = m
            else: hi = m
        return lo
    shapes = []
    for key in rests:
        b = bis_const(key, ITR[2])
        shapes.append((f"near: constant just under the trip max, rest {key}", key, ("const", b * 0.9999)))
    lvl = [1.002, 1.005, 1.01, 1.02, 1.05, 1.10, 1.20, 1.50]
    for key in rests:
        ir_mean = (rests[key][0] + sum(a * w / per for a, per, w in rests[key][1])) / VMAX
        for fl in lvl:
            ib = fl * ITR[2] - ir_mean
            if 0 < ib < I_OS_MAX:
                shapes.append((f"slow: {fl:.3f} × trip max, rest {key}", key, ("const", ib)))
        shapes.append((f"hard: I_OS max, rest {key}", key, ("const", I_OS_MAX)))
    for per in (0.001, 0.005, 0.020, 0.050, 0.100, 0.200):
        for key in ("RX", "TX+RAD"):
            w = bis_const(key, ITR[2], "pwm", per)
            shapes.append((f"pulsed: I_OS max for {w * 1e3:.2f} ms every {per * 1e3:.0f} ms, rest {key}", key, ("pwm", (I_OS_MAX, per, w * 0.9999))))
    # rev 7: the hold target is swept (0.9999 / 0.999 / 0.998 / 0.995 x trip max) because a single target is sensitive
    # to the per-step overshoot of the bang-bang hold (it can trip or not trip on a 0.01 % change of the rest load)
    for key in ("RX", "TX+RAD"):
        for hf in (0.9999, 0.999, 0.998, 0.995):
            sfx = "" if hf == 0.9999 else f" ({hf:.4g} × trip max)"
            shapes.append((f"extremal: dark rest, then I_OS max until the filter reaches the trip max, then hold, rest {key}{sfx}", key,
                           ("bang", ITR[2] * hf), BF.REST_DARK))
    variants = [("T_off min", toff_min, 0.0, 0.0), ("T_off = 0 (U120 stuck high / U125 stuck low / C_T open)", 0.0, 0.0, 0.0),
                ("late set 10 ms, T_off min", toff_min, 0.0, 0.010), ("double fault: late set 10 ms + T_off = 0", 0.0, 0.0, 0.010)]
    jobs = []
    for sh in shapes:
        nm, key, fa = sh[0], sh[1], sh[2]
        pre = sh[3] if len(sh) > 3 else None
        for vn, toff, ton, dset in variants:
            if vn != "T_off min" and not (nm.startswith("hard") or nm.startswith("slow: 1.002") or nm.startswith("slow: 1.020")):
                continue
            for ph_i, ph in enumerate(PH4):
                t_f = 1.0 + ph_i * 0.25 / F
                p = dict(rest=rest_spec(key, t_f, pre), fault=fa, t_f=t_f, oc=(ITR[2], IREL[1], TAU[2], toff, dset),
                         ton=ton, ios=I_OS_MAX)
                for v, s, cm, rm in corners():
                    jobs.append(((nm, vn), v, s, RW.RS * rm, RW.C0 * cm, ("oc", p), 3.2, 1.0, None, None, ph))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=8)
    print(f"Closed loop (§ model): filter τ max {TAU[2] * 1e3:.1f} ms, trip max {ITR[2] * 1e3:.0f} mA, release max "
          f"{IREL[1] * 1e3:.0f} mA, latch, T_off min {toff_min:.3f} s from the set, clear only with TRIP low, branch off "
          f"{T_D * 1e3:.0f} ms after the set (TPS2553 t_off max), on at once after the clear (t_on 0, earliest). The radar "
          "island stays on through trips (the U117 clear is not credited). Bridge at the 24 corners (17.5–33 VAC × "
          "C ±20 % × R_S ±5 %) × 4 fault-onset phases; VA = max sliding 200 ms window from 1 s. "
          f"{len(jobs)} runs.\n")
    print("| Shape | Variant | Trips in 2.2 s | Worst VA from 1 s | ≤ 5.1? |\n|---|---|---|---|---|")
    worst = 0.0; worst_nm = ""
    seen = []
    for r in res:
        if r["tag"] not in seen: seen.append(r["tag"])
    fam = {}; dbl = 0.0; late = 0.0
    for tg in seen:
        rr = [r for r in res if r["tag"] == tg]
        va = max(r["va"] for r in rr); nt = max(r["st"].get("n", 0) for r in rr)
        if tg[1].startswith("double"):
            dbl = max(dbl, va)
            print(f"| {tg[0]} | {tg[1]} | {nt} | {va:.3f} | not scored (double fault) |")
            continue
        if tg[1].startswith("late"):
            late = max(late, va)
        if va > worst: worst, worst_nm = va, f"{tg[0]} ({tg[1]})"
        fam_k = tg[0].split(":")[0]
        fam[fam_k] = max(fam.get(fam_k, 0.0), va)
        print(f"| {tg[0]} | {tg[1]} | {nt} | {va:.3f} | {'yes' if va <= LIM2F else '**NO**'} |")
    S["OCP-VA-1S"] = f"{worst:.3f}"
    S["OCP-VA-1S-SHAPE"] = worst_nm
    S["OCP-VA-LATE"] = f"{late:.3f}"
    S["OCP-VA-DOUBLE"] = f"{dbl:.3f}"
    print(f"\nWorst single-fault VA from 1 s: **{worst:.3f} VA** ({worst_nm}); by family: "
          + "; ".join(f"{k} {v:.3f}" for k, v in fam.items()) + f". Late set 10 ms with T_off min (the missed/late-edge "
          f"model; the rev 3 level set has no edge to miss): ≤ {late:.3f} VA. The double fault late set + T_off = 0 reaches "
          f"{dbl:.3f} VA; it is reported, not scored (two independent failures, outside the §17.2 single-fault class).\n")

    # ---- 6 first second
    print("## 6. First second with the closed-loop fault; normal first second, state D and IL3 with the live loads\n")
    global _FSP
    orig = FS.load_factory
    keep = (RW.REST_MAX, RW.P_OS)
    RW.P_OS = P_OS_NEW
    FS.load_factory = _oc_factory
    rows = []
    for fsk in ("hard", "near", "extremal"):
        _FSP = dict(kind=fsk, b=[s_ for s_ in shapes if s_[0].startswith("near") and s_[1] == "TX+RAD"][0][2][1],
                    ios=I_OS_MAX, oc=ocp)
        jobs = [(v, s, 1.2, 0.95, 0.0, ph, tout, "fault") for tout in (None, 0.3, 0.5, 1.0) for (v, s) in RW.SUP for ph in range(8)]
        with Pool() as pool:
            rr = pool.map(FS.run, jobs, chunksize=4)
        rows.append((fsk, max(r[8] for r in rr), max(r[10] for r in rr)))
    FS.load_factory = orig
    # live normal: the legacy firstsec 'norm' load with REST_MAX = the post-radar rest (REST) and P_OS = the new
    # inrush (fork start inherits the module state)
    RW.REST_MAX = REST
    jobs = [(v, s, 1.2, 0.95, 0.0, ph, tout, "norm") for tout in (None, 0.3, 0.5, 1.0, 2.0, 5.0) for (v, s) in RW.SUP for ph in range(8)]
    with Pool() as pool:
        nr = pool.map(FS.run, jobs, chunksize=4)
    n1 = max(r[8] for r in nr); n2 = max(r[10] for r in nr)
    # rev 4: the same normal runs with the real AWAKE frame train (no hold: hardware enables at power-up / AC return)
    jf = [j + (psi,) for j in jobs for psi in [x / 10 for x in range(10)]]
    with Pool() as pool:
        nf = pool.map(_fs_frames, jf, chunksize=8)
    nf1 = max(r[8] for r in nf); nf2 = max(r[10] for r in nf)
    # IL3: BL_EN raised with the radar in a forbidden / unconfirmed / high-power state, no second fault: the radar island
    # at its peak continuously on top of the live rest (its AWAKE average is replaced, not credited)
    RW.REST_MAX = REST - AW + P_RAD_PK
    with Pool() as pool:
        il = pool.map(FS.run, jobs, chunksize=4)
    RW.REST_MAX, RW.P_OS = keep
    i1 = max(r[8] for r in il); i2 = max(r[10] for r in il)
    print("| Fault from the event (cold, 0.3/0.5/1.0 s dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases) | First second | From 1 s |\n|---|---|---|")
    for fsk, a, b in rows:
        print(f"| {fsk} (closed loop, power-up force ignored) | {a:.2f} | {b:.3f} |")
    f1 = max(r[1] for r in rows); f2 = max(r[2] for r in rows)
    print(f"\nFault: first second **{f1:.2f} VA ≤ {LIM1F}**, from 1 s {f2:.3f} ≤ {LIM2F}.\n")
    print(f"Normal (live): rest {REST * 1e3:.0f} mW = REST_MAX {keep[0] * 1e3:.0f} + radar AWAKE average {AW * 1e3:.1f} + "
          f"plan parts {P_ADD * 1e3:.0f} mW; new I_OS max inrush {P_OS_NEW * 1e3:.0f} mW for 3 ms; cold and 0.3–5 s "
          f"returns, 17.5–33 VAC, 8 phases: first second **{n1:.2f} VA ≤ 16** ({'pass' if n1 <= 16.0 else '**FAIL**'}), "
          f"from 1 s **{n2:.3f} VA ≤ {LIM2}** ({'pass' if n2 <= LIM2 else '**FAIL**'}).\n")
    print(f"Normal with the real AWAKE frame train (rev 4): the same {len(jobs)} runs × frame phase ψ = 0…0.9 s "
          f"(step 0.1 s) after the event, island at its full peak {P_RAD_PK * 1e3:.0f} mW for {T_FR * 1e3:.2f} ms once "
          "a second on top of the rest (the AWAKE average is not credited), from the event with no boot quiet (rev 5 "
          f"FW-RADAR-BOOT-QUIET would hold the first frame ≥ {T_BQ_MIN * 1e3:.0f} ms after the enable; not credited): "
          f"first second **{nf1:.2f} VA ≤ 16** ({'pass' if nf1 <= 16.0 else '**FAIL**'}), "
          f"from 1 s **{nf2:.3f} VA ≤ {LIM2}** ({'pass' if nf2 <= LIM2 else '**FAIL**'}).\n")
    print(f"IL3 (ordering error = single fault, Q-R18): the radar island at peak {P_RAD_PK * 1e3:.0f} mW continuously "
          f"with the panel and backlight on and no second fault: first second **{i1:.2f} VA ≤ {LIM1F}** "
          f"({'pass' if i1 <= LIM1F else '**FAIL**'}), from 1 s **{i2:.3f} VA ≤ {LIM2F}** ({'pass' if i2 <= LIM2F else '**FAIL**'}).\n")
    # ---- state D (rev 5): hardware causality + FW-RADAR-BOOT-QUIET + FW-DU8-GAP (FW-RADAR-EN-HOLD withdrawn)
    D_DL = (0.0, 0.05, 0.10, 0.15)
    D_PSI = [x * 0.025 for x in range(40)]
    t_en = 1.5
    t_fall = t_en - (T_DU8_GAP - T_D)                                    # latest EN fall before the enable (SHED path)
    z0, z1 = t_fall + CR.T_OFF_HW, t_en + T_BQ_MIN                       # no island current possible in (z0, t_en); no frame in [t_en, z1)
    jd = [("none", v, s, cm, rm, ph, dl, 0.0, 0.0) for v, s, cm, rm in corners() for ph in range(4) for dl in D_DL]
    jd += [(k, v, s, cm, rm, ph, dl, psi, 0.0) for k in ("r5", "forbid") for v, s, cm, rm in corners() for ph in range(4)
           for dl in D_DL for psi in D_PSI]
    with Pool() as pool:
        dr = pool.map(_d_env, jd, chunksize=16)
    dmax = {k: max((r for r in dr if r[0] == k), key=lambda r: r[-1]) for k in ("none", "r5", "forbid")}
    # fine sweep around the worst r5 and forbid cases (psi step 2.5 ms over +-50 ms; r5 also the post-quiet phase psi2)
    jfine = []
    for k in ("r5", "forbid"):
        w = dmax[k]
        for dl in D_DL:
            for j in range(-20, 21):
                p_ = w[7] + j * 0.0025
                if 0.0 <= p_ < 1.0:
                    for p2 in ((0.0, 0.005, 0.02, 0.05, 0.1, 0.2, 0.5) if k == "r5" else (0.0,)):
                        jfine.append((k, w[1], w[2], w[3], w[4], w[5], dl, p_, p2))
    # reviewer counterexample (rev 4): P_RAD_PK - AW for 8 ms starting 73.3 ms after the end of any burst; rev 5 splits
    # the positions into legal (outside the causality/quiet zone) and forbidden (inside it)
    wc = dmax["none"]
    for ph in range(4):
        off = 1.0 + ph / (4 * F)
        for kb in range(-1, 6):
            p_ = off + kb * 0.2 + 0.010 + 0.0733
            if 1.0 <= p_ < 2.2:
                leg = p_ >= z1 or p_ + 0.008 <= z0
                jfine.append(("cexL" if leg else "cexF", wc[1], wc[2], wc[3], wc[4], ph, 0.0, p_, 0.0))
    with Pool() as pool:
        fr_ = pool.map(_d_env, jfine, chunksize=4)
    for r in fr_:
        k = r[0]
        if k not in dmax or r[-1] > dmax[k][-1]:
            dmax[k] = r
    dn, de, dfb = (dmax[k] for k in ("none", "r5", "forbid"))
    dcl = dmax.get("cexL"); dcf = dmax.get("cexF")
    def _dc(r):
        return (f"{r[1]:.1f} VAC, {r[2]} Ω, C ×{r[3]}, R_S ×{r[4]}, phase {r[5]}, δ {r[6] * 1e3:.0f} ms, ψ {r[7]:.4f} s"
                + (f", ψ2 {r[8] * 1e3:.0f} ms" if r[0] == "r5" else ""))
    e_boot = C_ISL * CR.V_ISL * CR.V_IN
    print(f"**State D (rev 5, parts #8 7684593122 finding 1).** Base max(P_CAP, rest with continuous RX) = "
          f"{max(P_CAP, REST_RX) * 1e3:.0f} mW, 21 dBm burst 10 ms / 200 ms at offset 1.0 s + phase/(4F) + δ "
          f"(δ = 0 / 50 / 100 / 150 ms), new inrush {P_OS_NEW * 1e3:.0f} mW at U90 EN = {t_en}–{t_en + 0.003} s, from "
          f"1 s, 24 corners × 4 phases. Frames: the island at its full peak {P_RAD_PK * 1e3:.0f} mW (the {AW * 1e3:.1f} mW "
          f"average already in the rest is not credited, and not removed while EN is low) for T_FR = {T_FR * 1e3:.2f} ms.\n")
    print("**No hold, no ACK (rev 5).** FW-RADAR-EN-HOLD is withdrawn. The bound comes from the wiring and two timing "
          "rules:\n")
    print(f"- **Causality (hardware).** U117 CLR̅ = BRANCH_ON′, the same net as U90 EN (§2.1). EN low clears U117 and "
          f"the island is off ≤ T_OFF_HW {CR.T_OFF_HW * 1e3:.0f} ms later (P-RAD4); it can only power up after an EN rise "
          "and a fresh RADAR_EN edge. So no frame current exists between EN fall + 1 ms and the EN rise, and every "
          "companion POR follows an EN rise.")
    print(f"- **FW-RADAR-BOOT-QUIET (companion).** From its own POR the companion keeps A121 ENABLE low and starts no "
          f"frame for 8000 LSI cycles ({T_BQ_NOM * 1e3:.0f} ms nominal, ≥ {T_BQ_MIN * 1e3:.1f} ms at LSI 34 kHz max "
          f"[verify DS11453]), in Stop 2 after a ≤ {T_BOOT_RUN * 1e3:.0f} ms run. First frame ≥ EN + {T_BQ_MIN * 1e3:.1f} ms "
          f"> inrush end (EN + 6 ms) + 200 ms. The boot load is modelled: C_ISL {C_ISL * 1e6:.0f} µF [E] charged to "
          f"{CR.V_ISL} V from {CR.V_IN} V ({e_boot * 1e3:.2f} mJ in 1 ms) plus {T_BOOT_RUN * 1e3:.0f} ms at I_MCU_RUN "
          f"{CR.I_MCU_RUN} mA from the EN rise. No state is carried across an EN low, so a stale or missed command "
          "cannot shorten it.")
    print(f"- **Pre-enable gap.** The last frame ends ≤ EN fall + 1 ms. Latch paths (trip, FORCE from a lock, "
          f"PANEL_RST_out, POLL_ALLOW, boot, WDO) keep EN low ≥ T_off min 0.451 s; a force pulse within 2 ms of a clear "
          "re-enables while the island is still off (no POR completes). **FW-DU8-GAP (S31, new):** the DU8 SHED clear "
          f"pulse is issued ≥ {T_DU8_GAP * 1e3:.0f} ms after the first poll that read SHED = 1, so EN is low ≥ "
          f"{(T_DU8_GAP - T_D) * 1e3:.0f} ms (SHED → EN low ≤ {T_D * 1e3:.0f} ms). It fits inside the existing DU8 "
          "150 ms pulse window (pulse = max(qualification end, detection + 0.211 s); qualification ends ≥ detection + "
          "0.100 s (V_REARM held 100 ms), so the pulse moves ≤ 111 ms inside its 150 ms allowance): clean recovery stays ≤ 373 ms and T_BL_MAX "
          "800 ms is unchanged. RUN_ON_AC enables are power-up / AC-return events (normal-with-frames row, no quiet "
          "credited). A TPS2553 thermal auto-restart of U90 happens only under a branch fault (single-fault limits).")
    print(f"- **Model.** EN falls at {t_fall:.3f} s (the shortest legal gap), pre-fall frames at ψ + k s are cut at "
          f"{z0:.3f} s, the boot load at {t_en} s, post-quiet frames at {z1:.4f} s + ψ2 + k s. ψ = 0…0.975 s (25 ms, "
          "then 2.5 ms around the worst), ψ2 = 0…0.5 s; Wi-Fi bursts at any phase relative to the frames "
          "(FW-RADAR-WIFI-SEP not credited).\n")
    print("| Case | Worst sliding 200 ms VA from 1 s | Worst corner | Result |\n|---|---|---|---|")
    print(f"| No frames (Wi-Fi δ sweep) | {dn[-1]:.4f} | {_dc(dn)} | {'pass' if dn[-1] <= LIM2 else '**FAIL**'} |")
    print(f"| AWAKE frames, causality + boot quiet + DU8 gap (all ψ, ψ2, δ) | **{de[-1]:.4f}** | {_dc(de)} | {'pass' if de[-1] <= LIM2 else '**FAIL**'} |")
    print(f"| AWAKE frames ignoring the causality and the quiet (frames at any time; forbidden) | {dfb[-1]:.4f} | {_dc(dfb)} | {'≤' if dfb[-1] <= LIM2 else '>'} {LIM2} (forbidden state) |")
    if dcl:
        print(f"| Reviewer counterexample at legal positions (outside {z0:.3f}–{z1:.4f} s) | {dcl[-1]:.4f} | {_dc(dcl)} | {'pass' if dcl[-1] <= LIM2 else '**FAIL**'} |")
    if dcf:
        print(f"| Reviewer counterexample inside the zone (unreachable by causality / quiet) | {dcf[-1]:.4f} | {_dc(dcf)} | {'≤' if dcf[-1] <= LIM2 else '>'} {LIM2} (unreachable) |")
    print(f"\nEvery reachable frame/TX/inrush/boot combination stays at **{de[-1]:.4f} VA ≤ {LIM2}** (margin "
          f"{(LIM2 - de[-1]) * 1e3:.1f} mVA). A frame cannot share a 200 ms window with the inrush: before the enable "
          "the island has been off ≥ 207 ms, after it the quiet is ≥ 235 ms. A companion firmware ordering error "
          "(no quiet) is a single fault judged at ≤ 17 / 5.1 VA (Q-R18; IL3 row). RAD-VA6 logs the last frame end, the "
          "next frame start, every RF start, U90 EN and the terminal sliding VA (plan §5).\n")
    # ---- rev 6 (parts #8 7685933074 finding 1): U90 enable AC phase, Wi-Fi offset and radar boot offset swept
    # independently. e = enable time within the rectified half-cycle (|v| repeats every 1/(2F)); tau = start of a
    # 21 dBm burst after the enable (bursts every 200 ms, so tau covers every alignment); b = island power-up after
    # the enable (U117 needs a fresh RADAR_EN edge, so any b >= 0 is reachable; post-POR frames follow the boot quiet
    # from the island POR). Stage A: coarse grid at the coarse-worst corner and psi; stage B: fine grid around the
    # four worst stage-A points; stage C: all 24 corners at the three worst stage-B points, then a fine grid at the
    # worst corner if it moved. Sampling bound = worst sample + the largest change between adjacent fine-grid points.
    wc6 = de
    E6 = [x * 0.0005 for x in range(17)]                                 # 0 ... 8.0 ms (half-cycle 8.33 ms)
    TAU6 = [x * 0.003 for x in range(67)]                                # 0 ... 198 ms
    B6 = (0.0, 0.0005, 0.001, 0.002, 0.003, 0.005, 0.010, 0.025, 0.100)
    ja = [(wc6[1], wc6[2], wc6[3], wc6[4], e_, t_, b_, wc6[7], 0.0) for e_ in E6 for t_ in TAU6 for b_ in B6]
    rev_pt = (wc6[1], wc6[2], wc6[3], wc6[4], 0.005, 0.098, 0.001, wc6[7], 0.0)   # the reviewer's alignment
    with Pool() as pool:
        ra = pool.map(_d_env6, ja + [rev_pt], chunksize=32)
    r_rev = ra[-1]; ra = ra[:-1]
    top = sorted(ra, key=lambda r: -r[-1])[:4]
    def _fine(c, pts):
        jb_ = []
        for p in pts:
            for i in range(-4, 5):
                for j in range(-6, 7):
                    for kk in range(-2, 3):
                        e_ = p[4] + i * 0.000125; t_ = (p[5] + j * 0.0005) % 0.2; b_ = p[6] + kk * 0.00025
                        if 0.0 <= e_ < 1 / (2 * F) and b_ >= 0.0:
                            jb_.append((c[0], c[1], c[2], c[3], round(e_, 7), round(t_, 6), round(b_, 6), p[7], 0.0))
        return sorted(set(jb_))
    jb = _fine(wc6[1:5], top)
    with Pool() as pool:
        rb6 = pool.map(_d_env6, jb, chunksize=16)
    top3 = sorted(rb6, key=lambda r: -r[-1])[:3]
    jc = [(v, s, cm, rm, p[4], p[5], p[6], p[7], 0.0) for v, s, cm, rm in corners() for p in top3]
    with Pool() as pool:
        rc6 = pool.map(_d_env6, jc, chunksize=4)
    wcc = max(rc6, key=lambda r: r[-1])
    if wcc[:4] != top3[0][:4]:
        with Pool() as pool:
            rb6 += pool.map(_d_env6, _fine(wcc[:4], [wcc]), chunksize=16)
    allv = ra + rb6 + rc6 + [r_rev]
    w6 = max(allv, key=lambda r: r[-1])
    # adjacent-point variation on the fine grids (same corner, psi; one coordinate one step apart)
    idx = {r[:7]: r[-1] for r in rb6}
    dmx = 0.0
    for k_, v_ in idx.items():
        for d_ in ((0.000125, 0, 0), (0, 0.0005, 0), (0, 0, 0.00025)):
            n_ = (k_[0], k_[1], k_[2], k_[3], round(k_[4] + d_[0], 7), round((k_[5] + d_[1]) % 0.2, 6), round(k_[6] + d_[2], 6))
            if n_ in idx:
                dmx = max(dmx, abs(idx[n_] - v_))
    d6b = w6[-1] + dmx
    print(f"**State D enable-phase sweep (rev 6, parts #8 7685933074 finding 1).** The rev 5 grid fixed the U90 enable at "
          f"{t_en} s (AC phase 0) and moved only the Wi-Fi bursts in 50 ms / quarter-cycle steps. Rev 6 sweeps three "
          "independent offsets: the **enable time e within the rectified half-cycle** (0–8.0 ms, |v| repeats every "
          f"{1e3 / (2 * F):.2f} ms), the **start τ of a 21 dBm burst after the enable** (0–198 ms; bursts every 200 ms), "
          "and the **island power-up b after the enable** (0–100 ms; U117 needs a fresh RADAR_EN edge, so any b ≥ 0 is "
          "reachable; the post-POR frames keep the boot quiet from the island POR). Stage A: "
          f"{len(ja)} runs (e 0.5 ms, τ 3 ms, b 9 values) at the rev 5 worst corner; stage B: {len(jb)} runs on a fine "
          "grid (e 0.125 ms, τ 0.5 ms, b 0.25 ms, ±0.5 / ±3 / ±0.5 ms) around the 4 worst stage-A points; stage C: the "
          f"24 corners at the 3 worst stage-B points ({len(jc)} runs), and a fine grid at the worst corner if it moved.\n")
    print("| Case | Worst sliding 200 ms VA from 1 s | e / τ / b | Corner |\n|---|---|---|---|")
    def _c6(r):
        return f"{r[0]:.1f} VAC, {r[1]} Ω, C ×{r[2]}, R_S ×{r[3]}"
    print(f"| Rev 5 grid (enable at AC phase 0) | {de[-1]:.5f} | 0 / per δ, phase / 0 | {_dc(de)} |")
    print(f"| Reviewer's alignment (e 5 ms, τ 98 ms, b 1 ms) | {r_rev[-1]:.5f} | 5.000 / 98.0 / 1.00 ms | {_c6(r_rev)} |")
    print(f"| Stage A worst | {max(r[-1] for r in ra):.5f} | {top[0][4] * 1e3:.3f} / {top[0][5] * 1e3:.1f} / {top[0][6] * 1e3:.2f} ms | {_c6(top[0])} |")
    print(f"| Stage B/C worst (all offsets, all corners) | **{w6[-1]:.5f}** | {w6[4] * 1e3:.3f} / {w6[5] * 1e3:.1f} / {w6[6] * 1e3:.2f} ms | {_c6(w6)} |")
    print(f"| Largest change between adjacent fine-grid points | {dmx * 1e3:.2f} mVA | e 0.125 ms, τ 0.5 ms or b 0.25 ms | — |")
    print(f"| **Sampling bound (worst + adjacent change)** | **{d6b:.4f}** | — | — |")
    print(f"\nState D bound **{d6b:.4f} VA ≤ {LIM2}**, margin **{(LIM2 - d6b) * 1e3:.1f} mVA** "
          f"({'pass' if d6b <= LIM2 else '**FAIL**'}); rev 5 claimed {de[-1]:.4f} VA / {(LIM2 - de[-1]) * 1e3:.1f} mVA at "
          "a fixed enable phase. RAD-VA6 carries the worst alignment (enable phase, τ, b) as a directed case.\n")
    S["OCP-D6-WORST"] = f"{w6[-1]:.5f} at e {w6[4] * 1e3:.3f} ms, tau {w6[5] * 1e3:.1f} ms, b {w6[6] * 1e3:.2f} ms"
    S["OCP-D6-REV"] = f"{r_rev[-1]:.5f}"
    S["OCP-D6-ADJ-MVA"] = f"{dmx * 1e3:.2f}"
    S["OCP-D6-BOUND-VA"] = f"{d6b:.4f}"
    S["OCP-D6-MARGIN-MVA"] = f"{(LIM2 - d6b) * 1e3:.1f}"
    S["OCP-FS-FAULT-VA"] = f"{f1:.2f}"
    S["OCP-FS-NORM-VA"] = f"{n1:.2f} / {n2:.3f}"
    S["OCP-FS-NORMFR-VA"] = f"{nf1:.2f} / {nf2:.3f}"
    S["OCP-IL3-VA"] = f"{i1:.2f} / {i2:.3f}"
    S["OCP-D-VA"] = f"{dn[-1]:.3f}"
    S["OCP-D-ENV-VA"] = f"{de[-1]:.4f}"
    S["OCP-D-FORBID-VA"] = f"{dfb[-1]:.4f}"
    S["OCP-D-CEX-VA"] = (f"legal {dcl[-1]:.4f}" if dcl else "legal none") + (f"; in-zone {dcf[-1]:.4f}" if dcf else "")
    S["OCP-TFR-MS"] = f"{T_FR * 1e3:.2f}"
    S["OCP-TBQ-MS"] = f"{T_BQ_MIN * 1e3:.1f}"
    S["OCP-DU8GAP-MS"] = f"{T_DU8_GAP * 1e3:.0f}"
    # ---- rev 7 (parts #8 7688104373 finding 1; lead ruling S1 #8 7687792756): FW-WIFI-TXCAP-WIN and later radar starts
    # Every burst that starts >= T_CAP_LEAD before the U90 enable (and up to 1.1 s after it) is 17 dBm; earlier bursts
    # are 21 dBm (a frame already in flight when the cap takes effect is a burst that started before t_en - 0.210 s).
    # The island power-up b is swept to 1.1 s (the post-POR frames keep the boot quiet from the POR); tau is the start
    # of a burst after the enable as in rev 6.
    E7 = E6
    TAU7 = TAU6
    B7 = (0.0, 0.001, 0.002, 0.005, 0.010, 0.025, 0.050, 0.100, 0.200, 0.300, 0.500, 0.800, 1.100)
    ja7 = [(wc6[1], wc6[2], wc6[3], wc6[4], e_, t_, b_, wc6[7], 0.0, True) for e_ in E7 for t_ in TAU7 for b_ in B7]
    rev7_pts = [(wc6[1], wc6[2], wc6[3], wc6[4], 0.005, 0.198, 0.001, wc6[7], 0.0, cap_) for cap_ in (False, True)]
    # rev 6 rules (no cap) with b extended beyond 100 ms at the rev 6 worst point: a later power-up must not exceed it
    bext = [(w6[0], w6[1], w6[2], w6[3], w6[4], w6[5], b_, w6[7], 0.0, False) for b_ in B7]
    with Pool() as pool:
        ra7 = pool.map(_d_env7, ja7 + rev7_pts + bext, chunksize=32)
    r_bext = ra7[-len(bext):]; ra7 = ra7[:-len(bext)]
    r_rev6t, r_rev7t = ra7[-2], ra7[-1]; ra7 = ra7[:-2]
    top7 = sorted(ra7, key=lambda r: -r[-1])[:4]
    def _fine7(c, pts):
        jb_ = []
        for p in pts:
            for i in range(-4, 5):
                for j in range(-6, 7):
                    for kk in range(-2, 3):
                        e_ = p[4] + i * 0.000125; t_ = (p[5] + j * 0.0005) % 0.2; b_ = p[6] + kk * 0.00025
                        if 0.0 <= e_ < 1 / (2 * F) and b_ >= 0.0:
                            jb_.append((c[0], c[1], c[2], c[3], round(e_, 7), round(t_, 6), round(b_, 6), p[7], 0.0, True))
        return sorted(set(jb_))
    jb7 = _fine7(wc6[1:5], top7)
    with Pool() as pool:
        rb7 = pool.map(_d_env7, jb7, chunksize=16)
    top37 = sorted(rb7, key=lambda r: -r[-1])[:3]
    jc7 = [(v, s, cm, rm, p[4], p[5], p[6], p[7], 0.0, True) for v, s, cm, rm in corners() for p in top37]
    with Pool() as pool:
        rc7 = pool.map(_d_env7, jc7, chunksize=4)
    wcc7 = max(rc7, key=lambda r: r[-1])
    if wcc7[:4] != top37[0][:4]:
        with Pool() as pool:
            rb7 += pool.map(_d_env7, _fine7(wcc7[:4], [wcc7]), chunksize=16)
    w7 = max(ra7 + rb7 + rc7 + [r_rev7t], key=lambda r: r[-1])
    # frame phase check at the worst point: psi 0..0.975 s x psi2
    jp7 = [(w7[0], w7[1], w7[2], w7[3], w7[4], w7[5], w7[6], k * 0.025, p2, True)
           for k in range(40) for p2 in (0.0, 0.005, 0.02, 0.05, 0.1, 0.2, 0.5)]
    with Pool() as pool:
        rp7 = pool.map(_d_env7, jp7, chunksize=8)
    wp7 = max(rp7, key=lambda r: r[-1])
    w7f = max([w7, wp7], key=lambda r: r[-1])
    idx7 = {r[:7]: r[-1] for r in rb7}
    dmx7 = 0.0
    for k_, v_ in idx7.items():
        for d_ in ((0.000125, 0, 0), (0, 0.0005, 0), (0, 0, 0.00025)):
            n_ = (k_[0], k_[1], k_[2], k_[3], round(k_[4] + d_[0], 7), round((k_[5] + d_[1]) % 0.2, 6), round(k_[6] + d_[2], 6))
            if n_ in idx7:
                dmx7 = max(dmx7, abs(idx7[n_] - v_))
    d7b = w7f[-1] + dmx7
    bmax6 = max(r_bext, key=lambda r: r[-1])
    b100 = max((r for r in r_bext if r[6] <= 0.1 + 1e-9), key=lambda r: r[-1])
    print(f"**State D rev 7 (parts #8 7688104373 finding 1; lead ruling S1).** **FW-WIFI-TXCAP-WIN:** Wi-Fi TX is capped "
          f"at 17 dBm (burst {TXB17:.3f} W vs 21 dBm {TXB:.3f} W) whenever the display branch is not READY, and the cap is in "
          f"effect ≥ {T_CAP_LEAD * 1e3:.0f} ms before any U90 enable (DU8 clear ≥ 211 ms after the first SHED = 1 poll; "
          "latch paths and AC return ≥ T_off min 0.447 s (stress) after the force or trip) until 1.1 s after the first READY poll. "
          "A 21 dBm burst already in flight when the cap takes effect ends ≥ 200 ms before the enable. The island power-up "
          f"b after the enable is now swept to **1.1 s** (13 values); Stage A: "
          f"{len(ja7)} runs (e 0.5 ms, τ 3 ms, b 13 values; the run ends 1.2 s after the island POR) at the rev 5 worst corner; stage B: {len(jb7)} runs (fine grid "
          f"around the 4 worst); stage C: 24 corners at the 3 worst ({len(jc7)} runs); frame-phase check ψ 0–0.975 s × ψ2 "
          f"({len(jp7)} runs) at the worst point.\n")
    print("| Case | Worst sliding 200 ms VA from 1 s | e / τ / b | Corner |\n|---|---|---|---|")
    print(f"| Reviewer point translated to the rev 6 grid (e 5 ms, τ 198 ms, b 1 ms), rev 6 rules (no cap) | {r_rev6t[-1]:.5f} | 5.000 / 198.0 / 1.00 ms | {_c6(r_rev6t)} |")
    print(f"| Same point, rev 7 (TX cap) | {r_rev7t[-1]:.5f} | 5.000 / 198.0 / 1.00 ms | {_c6(r_rev7t)} |")
    print(f"| Rev 6 rules, b extended to 1.1 s at the rev 6 worst (e {w6[4] * 1e3:.3f} ms, τ {w6[5] * 1e3:.1f} ms): worst b ≤ 100 ms / any b | {b100[-1]:.5f} / {bmax6[-1]:.5f} | b {b100[6] * 1e3:.0f} / {bmax6[6] * 1e3:.0f} ms | {_c6(bmax6)} |")
    print(f"| Rev 7 stage A worst | {max(r[-1] for r in ra7):.5f} | {top7[0][4] * 1e3:.3f} / {top7[0][5] * 1e3:.1f} / {top7[0][6] * 1e3:.2f} ms | {_c6(top7[0])} |")
    print(f"| Rev 7 stage B/C worst | {w7[-1]:.5f} | {w7[4] * 1e3:.3f} / {w7[5] * 1e3:.1f} / {w7[6] * 1e3:.2f} ms | {_c6(w7)} |")
    print(f"| Rev 7 frame-phase check at that point (ψ, ψ2) | {wp7[-1]:.5f} | ψ {wp7[7]:.3f} s, ψ2 {wp7[8] * 1e3:.0f} ms | {_c6(wp7)} |")
    print(f"| Largest change between adjacent fine-grid points | {dmx7 * 1e3:.2f} mVA | e 0.125 ms, τ 0.5 ms or b 0.25 ms | — |")
    print(f"| **Rev 7 sampling bound (worst + adjacent change)** | **{d7b:.4f}** | — | — |")
    print(f"\nState D rev 7 bound **{d7b:.4f} VA ≤ {LIM2}**, margin **{(LIM2 - d7b) * 1e3:.1f} mVA** (target ≥ 32 mVA: "
          f"{'met' if (LIM2 - d7b) >= 0.032 else '**NOT MET**'}; {'pass' if d7b <= LIM2 else '**FAIL**'}). The rest now carries "
          f"P_ADD {P_ADD * 1e3:.1f} mW (CLR_ARM pull-down driven during ARMING). Without the cap (rev 6 rules) the same "
          f"model gives {w6[-1]:.5f} at b ≤ 100 ms; a later power-up (b to 1.1 s) gives {bmax6[-1]:.5f}, so b ≤ 100 ms "
          f"{'was' if bmax6[-1] <= b100[-1] + 1e-9 else 'was **not**'} the worst. RAD-VA6 carries the worst alignment and "
          "logs the Wi-Fi TX power with every RF start.\n")
    S["OCP-D7-WORST"] = f"{w7f[-1]:.5f} at e {w7f[4] * 1e3:.3f} ms, tau {w7f[5] * 1e3:.1f} ms, b {w7f[6] * 1e3:.2f} ms"
    S["OCP-D7-REV6T"] = f"{r_rev6t[-1]:.5f}"
    S["OCP-D7-REV7T"] = f"{r_rev7t[-1]:.5f}"
    S["OCP-D7-BEXT6"] = f"{b100[-1]:.5f} / {bmax6[-1]:.5f} (b {bmax6[6] * 1e3:.0f} ms)"
    S["OCP-D7-ADJ-MVA"] = f"{dmx7 * 1e3:.2f}"
    S["OCP-D7-BOUND-VA"] = f"{d7b:.4f}"
    S["OCP-D7-MARGIN-MVA"] = f"{(LIM2 - d7b) * 1e3:.1f}"
    S["OCP-D7-RUNS"] = f"{len(ja7)} / {len(jb7)} / {len(jc7)} / {len(jp7)}"
    # ---- rev 8 (parts #8 7690896855 finding 1): RADAR_EN rises only inside a verified cap window; the cap is held
    # until max(first READY poll, last RADAR_EN rise) + 1.1 s. 'r8' = that rule; 'lift' = rev 7 cap only (rule broken:
    # a radar start after the cap lifted, the boundary case). b is now swept past 1.1 s.
    E8 = [x * 0.001 for x in range(9)]                                   # 0 ... 8 ms
    TAU8 = [x * 0.006 for x in range(34)]                                # 0 ... 198 ms
    B8 = (1.0, 1.09, 1.1, 1.11, 1.2, 1.3, 1.31, 1.32, 1.5, 2.0, 3.0)
    ja8 = [(wc6[1], wc6[2], wc6[3], wc6[4], e_, t_, b_, wc6[7], 0.0, m_)
           for m_ in ("r8", "lift") for e_ in E8 for t_ in TAU8 for b_ in B8]
    with Pool() as pool:
        ra8 = pool.map(_d_env8, ja8, chunksize=16)
    ra8r = [r for r in ra8 if r[9] == "r8"]; ra8l = [r for r in ra8 if r[9] == "lift"]
    top8 = sorted(ra8r, key=lambda r: -r[-1])[:4]
    def _fine8(c, pts):
        jb_ = []
        for p in pts:
            for i in range(-4, 5):
                for j in range(-6, 7):
                    for kk in (-0.0005, 0.0, 0.0005):
                        e_ = p[4] + i * 0.000125; t_ = (p[5] + j * 0.0005) % 0.2; b_ = p[6] + kk
                        if 0.0 <= e_ < 1 / (2 * F) and b_ >= 0.0:
                            jb_.append((c[0], c[1], c[2], c[3], round(e_, 7), round(t_, 6), round(b_, 6), p[7], 0.0, "r8"))
        return sorted(set(jb_))
    jb8 = _fine8(wc6[1:5], top8)
    with Pool() as pool:
        rb8 = pool.map(_d_env8, jb8, chunksize=16)
    top38 = sorted(rb8, key=lambda r: -r[-1])[:3]
    jc8 = [(v, s, cm, rm, p[4], p[5], p[6], p[7], 0.0, "r8") for v, s, cm, rm in corners() for p in top38]
    with Pool() as pool:
        rc8 = pool.map(_d_env8, jc8, chunksize=4)
    wcc8 = max(rc8, key=lambda r: r[-1])
    if wcc8[:4] != top38[0][:4]:
        with Pool() as pool:
            rb8 += pool.map(_d_env8, _fine8(wcc8[:4], [wcc8]), chunksize=16)
    w8 = max(ra8r + rb8 + rc8, key=lambda r: r[-1])
    jp8 = [(w8[0], w8[1], w8[2], w8[3], w8[4], w8[5], w8[6], k * 0.025, p2, "r8")
           for k in range(40) for p2 in (0.0, 0.005, 0.02, 0.05, 0.1, 0.2, 0.5)]
    with Pool() as pool:
        rp8 = pool.map(_d_env8, jp8, chunksize=8)
    wp8 = max(rp8, key=lambda r: r[-1])
    w8f = max([w8, wp8], key=lambda r: r[-1])
    idx8 = {r[:7]: r[-1] for r in rb8}
    dmx8 = 0.0
    for k_, v_ in idx8.items():
        for d_ in ((0.000125, 0, 0), (0, 0.0005, 0), (0, 0, 0.0005)):
            n_ = (k_[0], k_[1], k_[2], k_[3], round(k_[4] + d_[0], 7), round((k_[5] + d_[1]) % 0.2, 6), round(k_[6] + d_[2], 6))
            if n_ in idx8:
                dmx8 = max(dmx8, abs(idx8[n_] - v_))
    d8b = max(w8f[-1] + dmx8, d7b)                                      # b <= 1.1 s: the rev 8 cap contains rev 7's
    def _bw(rs, lo, hi):
        sel = [r for r in rs if lo - 1e-9 <= r[6] <= hi + 1e-9]
        return max(sel, key=lambda r: r[-1]) if sel else None
    print(f"**State D rev 8: late radar starts (parts #8 7690896855 finding 1).** Rule (FW-WIFI-TXCAP-WIN rev 8): "
          "RADAR_EN may rise only while a **verified** 17 dBm cap has been in effect ≥ 210 ms (t_cv: cap set and read "
          "back), and the cap is held until max(first READY poll, last RADAR_EN rise) + 1.1 s. Mode **r8** applies the "
          "rule (cap re-opened at [t_r − 0.21, t_r + 1.1 s] around the island POR t_r = t_en + b); mode **lift** is the "
          "rev 7 cap only, i.e. a radar start after the cap lifted (the boundary the rule forbids). Stage A: "
          f"{len(ja8)} runs (e 1 ms, τ 6 ms, b {len(B8)} values 1.0–3.0 s, both modes; the run ends 1.6 s after the POR); "
          f"stage B: {len(jb8)} runs (fine grid around the 4 worst r8 points); stage C: 24 corners at the 3 worst "
          f"({len(jc8)} runs); frame-phase check ({len(jp8)} runs).\n")
    print("| b band (island POR after the U90 enable) | r8: worst VA | lift (rule broken): worst VA |\n|---|---|---|")
    for lo, hi, lab in ((1.0, 1.1, "1.00–1.10 s (inside the rev 7 cap)"), (1.11, 1.11, "1.11 s (just after the cap lifts)"),
                        (1.2, 1.3, "1.20–1.30 s"), (1.31, 1.32, "1.31–1.32 s (r8 windows just separate)"),
                        (1.5, 3.0, "1.5–3.0 s")):
        a_, b_ = _bw(ra8r, lo, hi), _bw(ra8l, lo, hi)
        print(f"| {lab} | {a_[-1]:.5f} | {b_[-1]:.5f} |")
    l8 = max(ra8l, key=lambda r: r[-1])
    print(f"| **Rev 8 stage B/C worst (r8)** | **{w8[-1]:.5f}** (e {w8[4] * 1e3:.3f} ms, τ {w8[5] * 1e3:.1f} ms, b {w8[6]:.4f} s; {_c6(w8)}) | — |")
    print(f"| Frame-phase check at that point | {wp8[-1]:.5f} (ψ {wp8[7]:.3f} s, ψ2 {wp8[8] * 1e3:.0f} ms) | — |")
    print(f"| Largest change between adjacent fine-grid points | {dmx8 * 1e3:.2f} mVA | — |")
    print(f"| **Rev 8 bound = max(late-start bound, rev 7 bound {d7b:.4f})** | **{d8b:.4f}** | lift worst {l8[-1]:.5f} at b {l8[6]:.2f} s |")
    print(f"\nState D rev 8 bound **{d8b:.4f} VA ≤ {LIM2}**, margin **{(LIM2 - d8b) * 1e3:.1f} mVA** (target ≥ 32 mVA: "
          f"{'met' if (LIM2 - d8b) >= 0.032 else '**NOT MET**'}). For b ≤ 1.1 s the rev 8 cap is a superset of the rev 7 cap, "
          f"so the rev 7 sweep stays a valid (conservative) bound there; past 1.1 s the r8 rule keeps the island POR and "
          f"its first frames inside a 17 dBm window. Breaking the rule (lift: a radar start after the cap lifted) reaches "
          f"{l8[-1]:.5f} VA at stage-A resolution, {l8[-1] + dmx8:.4f} VA with the adjacent-point change "
          + ("(below the rev 7 bound): a late island power-up is not the state D worst case, because the U90 inrush has "
             "left the 200 ms window and the island boot load (C_ISL, 0.30 mJ) is small. The rev 8 bound therefore does "
             "not depend on the late-start rule; the rule is kept as defence in depth (no hardware) and "
             if l8[-1] + dmx8 <= d8b else "(above the rev 7 bound, so the rule is load-bearing: RADAR_EN is raised only "
             "by the cap-window code path after t_cv is valid; ")
          + "RAD-VA6 rev 8 tests RADAR_EN at the cap release ± 10 ms.\n")
    S["OCP-D8-WORST"] = f"{w8f[-1]:.5f} at e {w8f[4] * 1e3:.3f} ms, tau {w8f[5] * 1e3:.1f} ms, b {w8f[6]:.4f} s"
    S["OCP-D8-LIFT"] = f"{l8[-1]:.5f} at b {l8[6]:.2f} s"
    S["OCP-D8-ADJ-MVA"] = f"{dmx8 * 1e3:.2f}"
    S["OCP-D8-BOUND-VA"] = f"{d8b:.4f}"
    S["OCP-D8-MARGIN-MVA"] = f"{(LIM2 - d8b) * 1e3:.1f}"
    S["OCP-D8-RUNS"] = f"{len(ja8)} / {len(jb8)} / {len(jc8)} / {len(jp8)}"
    # ---- 7 replica
    print("## 7. R_S thermal replica (τ 10 s, trip min 1.0 W), 40 s\n")
    pick = [s_ for s_ in shapes if s_[1] == "TX+RAD" and (s_[0].startswith("near") or s_[0].startswith("hard")
                                                          or s_[0].startswith("slow: 1.002") or s_[0].startswith("extremal"))]
    pick += [s_ for s_ in shapes if s_[0].startswith("pulsed") and "every 20 ms" in s_[0] and s_[1] == "TX+RAD"]
    g_old = (P_CAP, 0.0, REST_RX + ios_old[2] / 1000 * VMAX, [(TXB - RX, 0.2, 0.010, 0.0)], None)
    jobs = []
    for (v, s) in ((17.5, RW.R_EXT_LOW), (24.0, 0.5), (33.0, 0.5)):
        for cm in (0.8, 1.2):
            for st_, vc0, out in (("steady", None, None), ("cold", 0.0, None), ("0.3 s dropout", None, (0.5, 0.8))):
                jobs.append((("pre-O2 fault (I_OS 76.8 k, sustained)", v), v, s, RW.RS * 1.05, RW.C0 * cm, g_old, 40.0, 0.0, vc0, out))
                for sh in pick:
                    pre = sh[3] if len(sh) > 3 else None
                    p = dict(rest=rest_spec(sh[1], 0.0, pre), fault=sh[2], t_f=0.0, oc=ocp, ios=I_OS_MAX)
                    jobs.append(((sh[0], v), v, s, RW.RS * 1.05, RW.C0 * cm, ("oc", p), 40.0, 0.0, vc0, out))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=1)
    print("| Load | 17.5 VAC | 24 VAC | 33 VAC | Margin to 1.0 W |\n|---|---|---|---|---|")
    rep = {}
    for nm in ["pre-O2 fault (I_OS 76.8 k, sustained)"] + [s_[0] for s_ in pick]:
        vals = [max(r["rep"] for r in res if r["tag"] == (nm, v)) for v in (17.5, 24.0, 33.0)]
        rep[nm] = max(vals)
        print(f"| {nm} | " + " | ".join(f"{x:.3f}" for x in vals) + f" | {1.0 - max(vals):+.3f} W |")
    o2rep = max(v for k, v in rep.items() if not k.startswith("pre-O2"))
    S["OCP-REP-PRE"] = f"{rep['pre-O2 fault (I_OS 76.8 k, sustained)']:.3f}"
    S["OCP-REP-O2"] = f"{o2rep:.3f}"
    print(f"\nWith O2 the worst replica peak is **{o2rep:.3f} W** (margin {1.0 - o2rep:+.3f} W).\n")

    # ---- 8 state G and heating path
    print("## 8. State G and the heating path through lock, hold-off and unlock (display-branch fault at low line)\n")
    print("Rework §4 state G (Q90 short or loop open, branch held at I_OS max) needs a sustained branch current above the "
          "trip; §5 shows O2 turns every such load into a latched retry, so the sustained G load is unreachable. This "
          "section covers the residual low-line effect of a branch fault on the heating path, run from the fault onset "
          f"through the lock, the {HOLD0:.0f} s hold-off, the earliest unlock trial and the re-lock, to {TG:.0f} s.\n")
    print(f"Bus model as rework.sim with the LL latch on V_bus at the band ends {V_LL[0]} / {V_LL[1]} V (preset while "
          f"V_bus < V_LL; PRE̅ wins), U90 off {T_D * 1e3:.0f} ms after SHED or OC, DU8 re-arm with the worst delays (poll "
          f"{POLL * 1e3:.0f} ms, first CH1 burst 80 ms, {V_REARM} V held 100 ms, pulse 150 ms after qualification, read-back "
          "at the next poll, one retry, then the persistent path at 1 s). Fault from 1.0 s: the branch draws I_F whenever "
          "U90 conducts; rest = continuous RX + 21 dBm bursts (not reduced while shed). **Baseline** = the same corner and "
          "AC phase with no fault: the branch conducts and the throttle fills it to the set point (max(0, I_CAP − rest)), "
          "today's firmware. **Lock rev 3** = FW-UI-LOCK rev 3 (plan §2.6): counted locks (a) failed retry read-back, "
          "(b) second recurrence ≤ 1 s, (c) a valid READY poll with OC_OK = 0; the ARMING state (T_off running after a "
          f"release) is never counted and times out at {T_ARM} s as STUCK_OFF (not counted). The UI_ALLOW write takes "
          f"effect {T_LOCK_W * 1e3:.0f} ms after the deciding poll. Unlock at the earliest: {HOLD0:.0f} s of continuous "
          "SHED = 0 with valid polls, then a touch at once.\n")
    print(f"Heating-path terms (contract): **HU11** CHG_INH from the half-cycle bus valley (enter < {HC_IN} V for 1 s, exit "
          f"> {HC_OUT} V for 10 s); **Q_CELL closed** = SHED = 0 and CHG_INH released (HU13 case e); **MODE** = V_bus < "
          f"PF max {V_PF_MAX:.3f} V (upper bound on MODE = 1); **HU5 acquisition** = a {T_ACQ * 1e3:.0f} ms window with "
          "Q_CELL closed and MODE = 0 (100 ms + poll + scan); **HU13** = an acquisition within 10 s of each origin; "
          "**HU7** = a MODE episode that starts with no acquisition since the previous one. Origins every 0.1 s from 1.0 "
          f"to {TG - 10:.0f} s. A fault row is **worse** if it loses any origin its baseline keeps, has more HU7 events, "
          "a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a terminal peak newly below PFB.\n")
    jobs = []
    for v, s in ((17.5, RW.R_EXT_LOW), (20.0, 0.5)):
        for cm in (0.8, 1.2):
            for rfn, rf in (("typ", RW.RF_TYP), ("bound", RW.RF_MAX)):
                for vll in V_LL:
                    for lock, fl, ibv in ((False, "none (baseline)", "norm"), (False, "I_OS max", I_OS_MAX),
                                          (False, "½ I_OS max", 0.5 * I_OS_MAX), (True, "I_OS max", I_OS_MAX),
                                          (True, "½ I_OS max", 0.5 * I_OS_MAX)):
                        for phn, ph in (("0", 0.0), ("90", math.pi / 2)):
                            p = dict(rest=rest_spec("TX", 1.0, P_CAP), t_f=1.0, ib=ibv, vll=vll, lock=lock, oc=ocp)
                            jobs.append(((v, cm, rfn, vll, lock, fl, phn), v, s, RW.RS * 1.05 + rf, RW.C0 * cm,
                                         ("g", p), TG, 1.0, None, None, ph))
    with Pool() as pool:
        res = pool.map(bridge, jobs, chunksize=1)
    origins = [round(1.0 + 0.1 * k, 1) for k in range(int((TG - 11.0) / 0.1) + 1)]

    def gstats(r):
        st_ = r["st"]
        oks = list(st_["ok"])
        if st_.get("okopen") is not None:
            oks.append((st_["okopen"], TG))
        good = set()
        for to in origins:
            if any(max(a, to) + T_ACQ <= min(b, to + 10.0) for a, b in oks):
                good.add(to)
        acq = sorted(a + T_ACQ for a, b in oks if b - a >= T_ACQ)
        ms = st_["modes"]; hu7 = 0
        for k in range(1, len(ms)):
            if ms[k] >= 1.0 and not any(ms[k - 1] <= x <= ms[k] for x in acq):
                hu7 += 1
        md = max(list(st_["mode_d"]) + [st_.get("mode_open", 0.0)] + [0.0])
        lk = [e for e in st_["ev"] if e[1] == "lock"]; ul = [e for e in st_["ev"] if e[1] == "unlock"]
        return dict(good=good, hu7=hu7, md=md, lk=lk, ul=ul, chg=st_["chg_any"], nsh=len(st_["sheds"]) + (1 if st_.get("open") is not None else 0))

    print("| Line | C | F1 | V_LL | AC ph | Firmware | I_F | Bus min V | Longest MODE s | Min terminal peak rms-eq | "
          "LOWPK run | Sheds | CHG_INH | HU7 events | Origins without HU5 | Locks / unlocks (s, cause) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rows = {}
    for r in sorted(res, key=lambda r: str(r["tag"])):
        g = gstats(r)
        d = dict(vmin=r["vmin"], vt=r["vtpk"], run=r["run"], **g)
        rows[r["tag"]] = d
        v, cm, rfn, vll, lock, fl, phn = r["tag"]
        ev = "; ".join(f"{e[0]:.2f} L{e[2]}" for e in g["lk"][:3])
        if g["ul"]:
            ev += "; " + "; ".join(f"{e[0]:.2f} U" for e in g["ul"][:2])
        print(f"| {v} | {cm} | {rfn} | {vll} | {phn} | {'lock rev 3' if lock else 'today'} | {fl} | {d['vmin']:.2f} | "
              f"{d['md']:.2f} | {d['vt']:.2f} | {d['run']} | {d['nsh']} | {'yes' if d['chg'] else 'no'} | {d['hu7']} | "
              f"{len(origins) - len(d['good'])} | {ev or '–'} |")
    moot = []; worse = []; nolock_bad = []; lk_first = 0.0; ul_first = 1e9; md_lock = 0.0; run_lock = 0; vt_lock = 1e9
    ph_lost = {"P1 onset→lock": 0, "P2 locked": 0, "P3 unlock trial": 0, "P4 after re-lock": 0}
    for tg, d in rows.items():
        v, cm, rfn, vll, lock, fl, phn = tg
        if fl.startswith("none"):
            continue
        b = rows[(v, cm, rfn, vll, False, "none (baseline)", phn)]
        lost = sorted(b["good"] - d["good"])
        hu7w = d["hu7"] > b["hu7"]
        if hu7w and not b["good"]:
            moot.append(tg); hu7w = False      # baseline already loses every origin: HU13 has opened the outputs
        bad = (bool(lost) or hu7w or (d["md"] >= 1.0 and d["md"] > b["md"] + 0.05)
               or (d["run"] >= 3 and d["run"] > b["run"]) or (d["vt"] < V_PFB <= b["vt"]))
        if lock:
            if bad: worse.append((tg, lost[:3], d["hu7"] - b["hu7"]))
            if d["lk"]:
                lk_first = max(lk_first, d["lk"][0][0] - 1.0)
                l1 = d["lk"][0][0]; u1 = d["ul"][0][0] if d["ul"] else TG + 10
                l2 = next((e[0] for e in d["lk"] if e[0] > u1), TG + 10)
                if d["ul"]: ul_first = min(ul_first, u1 - l1)
                for to in lost:
                    k = ("P1 onset→lock" if to <= l1 else "P2 locked" if to <= u1 - 10 else
                         "P3 unlock trial" if to <= l2 + 2 else "P4 after re-lock")
                    ph_lost[k] += 1
            md_lock = max(md_lock, d["md"]); run_lock = max(run_lock, d["run"]); vt_lock = min(vt_lock, d["vt"])
        elif bad:
            nolock_bad.append(tg)
    S["OCP-G"] = "unreachable (sustained G load); heating path no worse than baseline through unlock" if not worse else "WORSE THAN BASELINE"
    S["OCP-G-LOCK"] = (f"first lock ≤ {lk_first:.2f} s after onset; earliest unlock ≥ {ul_first:.2f} s after it; longest MODE "
                       f"≤ {md_lock:.2f} s; LOWPK run ≤ {run_lock}; terminal peak ≥ {vt_lock:.2f} V; corners worse than "
                       f"baseline {len(worse)}")
    S["OCP-G-NOLOCK"] = f"corners worse than baseline without the lock: {len(nolock_bad)} of {sum(1 for t_ in rows if not t_[4] and not t_[5].startswith('none'))}"
    S["OCP-G-WORSE"] = str(len(worse))
    moot_s = "; ".join(str(x) for x in moot) or "none"
    S["OCP-G-MOOT"] = f"{len(moot)} rows with an extra MODE episode in a baseline with no HU5 window at any origin"
    S["OCP-G-PHASE"] = "; ".join(f"{k} {v_}" for k, v_ in ph_lost.items())
    print(f"\nWith FW-UI-LOCK rev 3 every fault row is scored against its own baseline (same line, C, F1, V_LL and AC "
          f"phase): **{len(worse)} rows worse** ({'; '.join(str(x) for x in worse) or 'none'}). Origins lost by phase: "
          + "; ".join(f"{k} {v_}" for k, v_ in ph_lost.items()) + f". First lock ≤ {lk_first:.2f} s after onset; the "
          f"earliest unlock ≥ {ul_first:.2f} s after it; longest MODE episode ≤ {md_lock:.2f} s; LOWPK run ≤ {run_lock} "
          f"(AC_OK needs ≥ 3 to drop); terminal peak ≥ {vt_lock:.2f} V (PFB {V_PFB} V). Without the lock: "
          f"**{len(nolock_bad)} rows worse**, which is why the lock is needed. A baseline origin without HU5 is the "
          "existing low-line state (HU11 CHG_INH or HU13 case e, XC_BLOCKED_INH), not caused by the display. "
          f"{len(moot)} rows ({moot_s}) add a MODE episode at the fault onset (the bus "
          "dips below PF max before the LL shed lands, with or without the lock) in a corner whose baseline has no HU5 "
          "window at any origin, so HU13 opens the outputs there at origin + 10 s in the baseline as well. The HU7 term "
          "can bring that opening forward by ≤ 10 s (to the onset); the lock cannot change it because the LL shed, not "
          "the OC trip, ends the onset dip. Reported as moot (same outcome, earlier) and flagged to the lead, not scored "
          "worse.\n")

    # ---- 9 DU6
    print("## 9. DU6 per-session store bound (rev 6 ledger: both mixed-SHED boundaries, LEGAL-RF budget, reset spill, hang via U132 + clocked clear)\n")
    span_b = POLL_WD + T_CLR_MAX                                         # largest single charged span (serialised polls)
    # rev 6 (parts #8 7685933074 finding 3): both mixed-SHED boundaries. The span that crosses the SHED rise (≤ span_b
    # before it) and the span that crosses the SHED fall (≤ span_b after it, the 2 ms recovery inside it) both go to
    # the shed, so the per-shed bound is D_shed + 2 × span_b (rev 5: D_shed + 2 ms + one span).
    du8_shed = (0.816 + 2 * span_b) * P_LED
    du8_shed5 = (0.816 + T_REC_ST + span_b) * P_LED
    du8_shed4 = (0.816 + T_REC_ST) * P_LED
    alloc_old = max(7 * du8_shed4, 0.2223 + 5 * du8_shed4)
    alloc_r5h = max(7 * du8_shed, 0.2223 + 5 * du8_shed)                 # rev 5 structure with the rev 6 per-shed bound
    # rev 6: the hang allowance is replaced by the RST charge. FW-POLL-LEDGER: STAT_LD is pulsed only by the ledger
    # task after it has processed the previous snapshot, and with the clocked clear (U133) no re-enable happens
    # without a poll. Polls running => the ledger runs and charges every span; polls stopped => U132 forces the latch
    # <= T_PW max after the last poll, the LED is off <= T_RST_CHG after the last snapshot, and the first poll after
    # the hang (WDO reset or resumed task, gap > T_GAP_CNT) charges T_RST_CHG like a reset.
    alloc = 7 * du8_shed
    # rev 6: STARVE overshoot is the largest single increment: a span (+ LED off) or a spilled reset charge
    t_starve = STARVE_CAP + max(span_b + T_LED_OFF, T_RST_CHG)
    t_starve_cap = STARVE_CAP + span_b + T_LED_OFF                       # with a per-session reset cap (option)
    e_starve = t_starve * P_LED
    e_rf = RF_CAP * P_LED
    e_rst = N_RST_SESS * T_RST_CHG * P_LED
    margin = 0.779 - alloc - e_starve - e_rf - e_rst
    margin_cap = 0.779 - alloc - t_starve_cap * P_LED - e_rf - e_rst
    margin_r5h = 0.779 - alloc_r5h - e_starve - e_rf - e_rst
    margin_r5h_cap = 0.779 - alloc_r5h - t_starve_cap * P_LED - e_rf - e_rst
    n_w = math.floor((0.779 - e_starve - e_rf - e_rst) / du8_shed)
    il5 = il5_r5()
    print("The store feeds V_BR only while V_BR < the boost set point (3.106 V), i.e. exactly while VBR_OK is low. "
          "**U131 VBR_LOW_SEEN** (SN74LVC1G74, PRE̅ = VBR_OK, CLR̅ = PCA9536 P1 STARVE_CLR̅, Q → status byte 2 bit 4) "
          "latches any store draw of any length.\n")
    print("**FW-UI-STARVE rev 5** (ledgers in RTC with CRC, per DU1 session; inactive outside DU1). Rev 5 changes are "
          "in bold.\n")
    print(f"1. **Clear only after a 1; serialised (rev 5).** STARVE_CLR̅ is pulsed only after a snapshot that read bit "
          f"4 = 1; its completion c_k (≤ {T_CLR_MAX * 1e3:.0f} ms, S31 timestamp after the I²C ACK) is recorded, and **the "
          f"next snapshot is not taken before c_k** (s_(k+1) = max(s_k + poll period, c_k)). The longest poll gap stays "
          f"≤ {max(POLL_WD, T_CLR_MAX) * 1e3:.0f} ms ≤ the poll watchdog and < T_PW min {T_PW[0] * 1e3:.0f} ms (U132). "
          "Rev 4 IL5 could apply a 12 ms clear after the next 10 ms snapshot; rev 5 IL5 processes events in time order.")
    print("2. **Charge span** as rev 4: c_k − (c_(k−1) if the previous snapshot read 1, else s_(k−1)); ≤ "
          f"{span_b * 1e3:.0f} ms. Every instant since the last effective clear is in some charged span.")
    print("3. **Ledger by class (rev 5).** Every charged span goes to exactly one ledger; the sum of the ledgers is ≥ "
          "the true draw at every snapshot (IL5 invariant).")
    print(f"   - **DU8 ledger of shed j** if SHED = 1 at either bounding snapshot. **Mixed spans at both boundaries** "
          f"(SHED 0 → 1 and 1 → 0) are charged in full here (rev 6: the fall-side span, ≤ {span_b * 1e3:.0f} ms after the "
          f"shed end with the {T_REC_ST * 1e3:.0f} ms recovery inside it, is now bounded too), so the per-shed bound is "
          f"(0.816 + 2 × {span_b * 1e3:.0f} ms) × P_LED = **{du8_shed * 1e3:.2f} mJ** (rev 5 {du8_shed5 * 1e3:.2f}, "
          "rev 4 98.84). SHED is a latch held ≥ 0.211 s (FW-DU8-GAP), so every shed is seen by a poll.")
    print(f"   - **BL-OFF** if BL_EN is low at both snapshots and the span has no BL_EN edge (no LED, no draw).")
    print(f"   - **LEGAL-RF ledger (rev 5, capped)**: a span that overlaps a scheduled DU3/DU9 radio block or an S31-paced "
          f"frame, each extended by T_REC_RF {T_REC_RF * 1e3:.0f} ms [E], is charged in full to a per-session RF ledger "
          f"while that ledger stays ≤ **RF_CAP {RF_CAP * 1e3:.0f} ms**; once full, such spans are STARVE. Recurring "
          "in-window droops are therefore bounded per session whatever their count or correlation with the schedule "
          f"(≤ {e_rf * 1e3:.2f} mJ).")
    print(f"   - **RST ledger (rev 5)**: at the first poll after any warm reset with bit 4 = 1, charge T_RST_CHG = "
          f"T_PW max {T_PW[2] * 1e3:.0f} + LED off {T_LED_OFF * 1e3:.0f} + poll watchdog {POLL_WD * 1e3:.0f} = "
          f"**{T_RST_CHG * 1e3:.0f} ms** (U132 forces the latch, and Q99 drops CTRL, ≤ T_PW max after the last STAT_LD "
          f"edge, whatever the reset class). The first {N_RST_SESS} per DU1 session go to the RST ledger, later ones to "
          "STARVE. **A poll after a gap > T_GAP_CNT 20 ms without a reset (a resumed task) is charged the same way** "
          "(rev 6). An RTC CRC failure in DU1 sets the STARVE ledger to the cap (fail-dark; reported as display_fault "
          "branch_not_ready, UX nit 1).")
    print("   - **STARVE** otherwise, including spill from the RF and RST ledgers.")
    print(f"4. **Cap.** STARVE ≥ {STARVE_CAP * 1e3:.0f} ms → BL_EN low at that poll, display locks (cause starve).")
    print("5. **Supply recovery.** The ledgers are not reset by a supply recovery, an unlock, a lock episode reset or a "
          "warm reset; only a new DU1 session (screen asleep, then a new crossing) starts them at zero (UX to confirm "
          "the user-visible consequence: a second starve lock in the same session stays locked until the screen "
          "sleeps).\n")
    print(f"**IL5 rev 6** (discrete, time-ordered model of U131, the serialised polls and the ledgers; polls 10 ms with "
          f"every third 15 ms; clear completion 0.5 / 6 / 12 ms): {il5['cases']} cases, **{il5['lost']} with ledgers < "
          f"true draw at any snapshot**, **{il5['viol']} with the true draw above the DU6 term**, max poll gap "
          f"{il5['gap'] * 1e3:.1f} ms.\n")
    print("| Family | Cases | Locks | Worst true draw at the lock / end | Bound | Over bound | Notes |\n|---|---|---|---|---|---|---|")
    for fam_, d in il5["fam"].items():
        bnd = "—" if d["bound"] is None else f"{d['bound'] * 1e3:.0f} ms"
        lk = "no lock" if d["locks"] == 0 else f"{d['locks']} of {d['n']} lock"
        print(f"| {fam_} | {d['n']} | {d['locks']} | {d['true'] * 1e3:.1f} ms | {bnd} | {d['viol']} | {d['note']}; {lk} |")
    print(f"\n**Bound check (rev 6):** {il5['viol']} cases with the true draw above the family's DU6 term.\n")
    print("\n| Ledger | Per-session bound | Energy |\n|---|---|---|")
    print(f"| DU8 (rev 6: 7 sheds; the hang is an RST charge, see below) | {du8_shed * 1e3:.2f} mJ per shed | **{alloc:.4f} J** (rev 5 {max(7 * du8_shed5, 0.2223 + 5 * du8_shed5):.4f}, rev 4 {alloc_old:.4f}) |")
    print(f"| STARVE (rev 6: cap + the largest single increment, a spilled reset charge {T_RST_CHG * 1e3:.0f} ms) | {STARVE_CAP * 1e3:.0f} + {max(span_b + T_LED_OFF, T_RST_CHG) * 1e3:.0f} ms = {t_starve * 1e3:.0f} ms | {e_starve * 1e3:.2f} mJ |")
    print(f"| LEGAL-RF | {RF_CAP * 1e3:.0f} ms | {e_rf * 1e3:.2f} mJ |")
    print(f"| RST | {N_RST_SESS} × {T_RST_CHG * 1e3:.0f} ms | {e_rst * 1e3:.2f} mJ |")
    print(f"| **Total vs 0.779 J** | | **{(alloc + e_starve + e_rf + e_rst):.4f} J, margin {margin * 1e3:+.1f} mJ** |")
    print(f"\nWorst-case sheds covered with the O2 ledgers at their caps: {n_w} (DU6 premise 7).\n")
    print(f"**Hang (rev 6).** Rev 5 kept the hang allowance 0.2223 J = P_LED × {WDO_MAX} s (LED on for the whole hang). "
          "Rev 6 replaces it with the RST charge, because a hang can no longer draw unledgered for more than "
          f"T_RST_CHG {T_RST_CHG * 1e3:.0f} ms: (a) **FW-POLL-LEDGER**: STAT_LD is pulsed only by the ledger task, after "
          "it has processed the previous snapshot (ledger update, lock decision, BL_EN write); no ISR, timer or DMA "
          "drives it. So while polls run, the ledger runs and charges every span. (b) If polls stop, U132 forces the "
          f"latch ≤ T_PW max {T_PW[2] * 1e3:.0f} ms after the last poll and the LED is off ≤ {T_RST_CHG * 1e3:.0f} ms after "
          "the last snapshot; (c) with the **clocked clear (U133, rev 6)** the latch can only clear at a poll edge, so "
          "a stopped-poll hang gets no re-enable at all. The hang ends in a WDO reset (or a resumed task after a gap "
          f"> T_GAP_CNT); the first poll charges T_RST_CHG to the RST ledger (or STARVE once 2 are used). Enable "
          f"opportunities with polls running stay ≤ {n_opp} (P-OC4 (vi)), each one ledgered.\n")
    print("| Reserve option | DU8 allocation | STARVE | Total | Margin vs 0.779 J |\n|---|---|---|---|---|")
    print(f"| **Rev 6 (recommended): hang as RST charge, reset spill budgeted in STARVE, no reset cap** | {alloc:.4f} J | {t_starve * 1e3:.0f} ms | {alloc + e_starve + e_rf + e_rst:.4f} J | **{margin * 1e3:+.1f} mJ** |")
    print(f"| Rev 6 + a per-session reset cap (lock after the 2nd abnormal warm reset; user-facing change) | {alloc:.4f} J | {t_starve_cap * 1e3:.0f} ms | {alloc + t_starve_cap * P_LED + e_rf + e_rst:.4f} J | {margin_cap * 1e3:+.1f} mJ |")
    print(f"| Rev 5 hang allowance kept, no reset cap | {alloc_r5h:.4f} J | {t_starve * 1e3:.0f} ms | {alloc_r5h + e_starve + e_rf + e_rst:.4f} J | {margin_r5h * 1e3:+.1f} mJ |")
    print(f"| Rev 5 hang allowance kept, reset cap | {alloc_r5h:.4f} J | {t_starve_cap * 1e3:.0f} ms | {alloc_r5h + t_starve_cap * P_LED + e_rf + e_rst:.4f} J | {margin_r5h_cap * 1e3:+.1f} mJ |")
    print("\nA reset cap alone cannot close the reserve while the hang allowance stays; the hang credit alone does. "
          "Firmware alive: ≤ 4 READY trips per lock episode (then retry_limit); each re-enable is BL-OFF until READY + "
          "VBR_OK, residue STARVE.\n")
    print(f"**Flags.** (i) Legal in-window store draw: rev 3 noted that legal DU3 patterns in DU1 can take V_BR to "
          f"2.81–3.11 V. If P-QB4 shows that in steady DU1, the RF ledger fills after ≈ {RF_CAP / span_b:.0f}–"
          f"{RF_CAP / POLL:.0f} windows and the display starve-locks; it also means the existing DU3/DU6 allocation has "
          "no term for legal radio draw (pre-existing; lead question). (ii) P_LED assumes the LED is the only V_BR load "
          f"in DU1; a V_BR-side load fault (TPS61021A switch limit {I_SW_TPS61021A:.0f} A typ) is outside the O2 fault "
          "set. (iii) U131 stuck-low is a latent loss of the count (P-OC8); stuck-high reaches the cap (fail-dark).\n")
    # ---- rev 7: D2 40 cd/m2 in a degraded session; % of reserve; bench limit; FW-POLL-LEDGER pre-commit (F4c)
    t_eq = (alloc + e_starve + e_rf + e_rst) / P_LED                     # s of LED-on store draw the reserve must carry
    tot45 = t_eq * P_LED45
    m45 = 0.779 - tot45
    pct = margin / 0.779 * 100
    p_max10 = 0.9 * 0.779 / t_eq
    m_eta = 0.779 - t_eq * P_LED * 1.02
    f4c = il5_f4c()
    print(f"**Rev 7 DU6 at the degraded-session ceiling (lead ruling D2, UX #8 7687821298).** In a degraded session "
          f"(the display running on the store) the backlight ceiling is **40 cd/m²** (UX optional rule adopted: the lower "
          f"of 40 and the night cap when the ALS reads dark). The store load scales with LED current [E, P-QB4]: P_LED "
          f"{P_LED45 * 1e3:.1f} mW at 45 → **{P_LED * 1e3:.1f} mW at 40**. The ledgers hold {t_eq:.3f} s of LED-on "
          f"store draw in total.\n")
    print("| Ceiling | P_LED | Total vs 0.779 J | Margin | % of reserve |\n|---|---|---|---|---|")
    print(f"| 45 cd/m² (rev 6) | {P_LED45 * 1e3:.1f} mW | {tot45:.4f} J | {m45 * 1e3:+.1f} mJ | {m45 / 0.779 * 100:.1f} % |")
    print(f"| **40 cd/m² (rev 7)** | **{P_LED * 1e3:.1f} mW** | **{0.779 - margin:.4f} J** | **{margin * 1e3:+.1f} mJ** | **{pct:.1f} %** (target ≥ 10 %: {'met' if pct >= 10 else '**NOT MET**'}) |")
    print(f"| 40 cd/m², boost efficiency 2 % worse (sensitivity) | {P_LED * 1.02 * 1e3:.1f} mW | {t_eq * P_LED * 1.02:.4f} J | {m_eta * 1e3:+.1f} mJ | {m_eta / 0.779 * 100:.1f} % |")
    print(f"\n**Bench limit (P-QB4 / L_min row):** the measured store power at 40 cd/m² must be ≤ **P_LED_MAX10 = "
          f"{p_max10 * 1e3:.1f} mW** (0.9 × 0.779 J / {t_eq:.3f} s) to keep ≥ 10 % of the reserve; above it the "
          "ceiling is lowered before apply, not the reserve.\n")
    a6_, a7_ = f4c["rev6"], f4c["rev7"]
    ex6 = a6_["ex"]
    print(f"**IL5 F4c (rev 7, parts finding 3): late poll + second stall.** g1 20–60 ms (0.5 ms) × g2 0–60 ms (1 ms) × "
          "t_w 25 / 33 / 45 ms × end {resume, warm reset} × snapshot {valid, invalid} × draw {continuous, stall 1 only, "
          "stall 2 only, none}. The LED stops at the last STAT_LD edge + t_w + 1 ms once a gap exceeds t_w. Rev 6 "
          "booked the resume charge when the snapshot was processed; **rev 7 FW-POLL-LEDGER commits T_RST_CHG "
          f"{T_RST_CHG * 1e3:.0f} ms to the RTC ledger before any strobe that follows a gap > {T_GAP_PRV * 1e3:.0f} ms**, "
          "then pulses STAT_LD; a refund needs a later valid snapshot with bit 4 = 0.\n")
    print("| Ledger rule | Cases | Ledger < true draw | Worst true draw | True draw > 233 ms |\n|---|---|---|---|---|")
    print(f"| Rev 6 (book at processing) | {a6_['n']} | **{a6_['lost']}**" + (f" (e.g. g1 {ex6[0] / 1e3:.1f}, g2 {ex6[1] / 1e3:.0f} ms, t_w {ex6[2] / 1e3:.0f}, {ex6[3]}: true {ex6[6] / 1e3:.1f} ms, booked {ex6[7] / 1e3:.0f})" if ex6 else "") + f" | {a6_['worst'] * 1e3:.1f} ms | {a6_['over']} |")
    print(f"| **Rev 7 (pre-commit)** | {a7_['n']} | **{a7_['lost']}** | {a7_['worst'] * 1e3:.1f} ms | {a7_['over']} |")
    print(f"\nThe worst two-stall draw ({a7_['worst'] * 1e3:.1f} ms) is covered by two RST charges (2 × "
          f"{T_RST_CHG * 1e3:.0f} ms) and stays inside the DU6 RST + STARVE terms (2 × 61 + 50 + 61 = 233 ms); the ms "
          "terms of the reserve are unchanged.\n")
    f4d = il5_f4d()
    b7_, b8_ = f4d["rev7"], f4d["rev8"]
    ex7 = b7_["ex"]
    print(f"**IL5 F4d (rev 8, parts #8 7690896855 finding 3): check-to-edge stall.** Previous edge at 0; the ledger "
          "check runs at h 0–20 ms (0.5 ms); a stall g_ce 0–60 ms (0.5 ms, plus the 14.8–15.2 ms edge points) "
          "separates the check from the STAT_LD edge; then a second stall g2 0–60 ms (2 ms) × t_w 25 / 33 / 45 ms × end "
          "{resume with a valid snapshot, resume with an invalid snapshot, warm reset} × draw {continuous, none} × "
          f"check-to-edge latency T_CE 0 / 5 / 100 µs. **Rev 7** decides the pre-commit at the check (age h > "
          f"{T_GAP_PRV * 1e3:.0f} ms); **rev 8 `poll_strobe()`** decides at the edge, inside one critical section: it "
          f"reads the systimer, commits T_RST_CHG to RTC (sequence + CRC, barrier) if the gap since the previous edge "
          f"is > {T_GAP_PRV8 * 1e3:.1f} ms, then drives the edge (T_CE ≤ 100 µs credited; ≤ 5 µs expected [verify]).\n")
    print("| Ledger rule | Cases | Ledger < true draw | Worst true draw | True draw > 233 ms |\n|---|---|---|---|---|")
    print(f"| Rev 7 (decide at the check) | {b7_['n']} | **{b7_['lost']}**" + (f" (e.g. h {ex7[0] / 1e3:.1f}, g_ce {ex7[1] / 1e3:.1f}, g2 {ex7[2] / 1e3:.0f} ms, t_w {ex7[3] / 1e3:.0f}, {ex7[4]}: true {ex7[6] / 1e3:.1f} ms, booked {ex7[7] / 1e3:.0f})" if ex7 else "") + f" | {b7_['worst'] * 1e3:.1f} ms | {b7_['over']} |")
    print(f"| **Rev 8 (atomic strobe)** | {b8_['n']} | **{b8_['lost']}** | {b8_['worst'] * 1e3:.1f} ms | {b8_['over']} |")
    print(f"\nWith the decision at the edge, a gap ≤ {T_GAP_PRV8 * 1e3:.1f} ms + T_CE leaves at most {T_GAP_PRV * 1e3:.0f} + "
          f"{T_PW[2] * 1e3:.0f} + {T_LED_OFF * 1e3:.0f} = {T_RST_CHG * 1e3:.0f} ms of draw for the post-reset charge, and a "
          f"longer gap is pre-committed before the edge; the worst draw {b8_['worst'] * 1e3:.1f} ms is ≤ 2 × "
          f"{T_RST_CHG * 1e3:.0f} ms booked and inside the 233 ms DU6 RST + STARVE terms, so the DU6 reserve "
          "terms are unchanged.\n")
    S["OCP-IL5-F4D"] = f"rev7 {b7_['lost']} / rev8 {b8_['lost']} lost of {b8_['n']}, worst {b8_['worst'] * 1e3:.1f} ms"
    S["OCP-DU6-PLED-MW"] = f"{P_LED * 1e3:.1f} (45 cd/m2: {P_LED45 * 1e3:.1f})"
    S["OCP-DU6-PCT"] = f"{pct:.1f}"
    S["OCP-DU6-MARGIN45"] = f"{m45 * 1e3:+.1f}"
    S["OCP-DU6-PLED-MAX10"] = f"{p_max10 * 1e3:.1f}"
    S["OCP-DU6-ETA2"] = f"{m_eta * 1e3:+.1f} ({m_eta / 0.779 * 100:.1f} %)"
    S["OCP-IL5-F4C"] = f"rev6 {a6_['lost']} / rev7 {a7_['lost']} lost of {a7_['n']}, worst {a7_['worst'] * 1e3:.1f} ms"
    S["OCP-DU6-MJ"] = f"{e_starve * 1e3:.2f}"
    S["OCP-DU6-MARGIN"] = f"{margin * 1e3:+.1f}"
    S["OCP-DU8-SHED-MJ"] = f"{du8_shed * 1e3:.2f}"
    S["OCP-DU6-ALLOC"] = f"{alloc:.4f}"
    S["OCP-DU6-RF-MJ"] = f"{e_rf * 1e3:.2f}"
    S["OCP-DU6-RST-MJ"] = f"{e_rst * 1e3:.2f}"
    S["OCP-DU6-SHEDS"] = f"{n_w}"
    S["OCP-IL5"] = f"{il5['cases']} cases, {il5['lost']} lost, {il5['viol']} over bound, gap ≤ {il5['gap'] * 1e3:.1f} ms"
    S["OCP-DU6-MARGIN-CAP"] = f"{margin_cap * 1e3:+.1f}"
    S["OCP-DU6-MARGIN-R5H"] = f"{margin_r5h * 1e3:+.1f} / {margin_r5h_cap * 1e3:+.1f}"
    S["OCP-DU6-STARVE-MS"] = f"{t_starve * 1e3:.0f}"
    S["OCP-NHW"] = f"{n_opp}"
    # ---- 10 R96 drop
    print("## 10. R96 drop against the downstream rail\n")
    drop = R96 * (1 + R96_TOL) * I_ABS
    drop_n = R96 * (1 + R96_TOL) * 0.698
    print(f"R96 sits between the LMR38020 output node (FB sense, regulated 3.391–3.509 V) and every VBUCK load, outside "
          f"the loop. Drop ≤ {drop * 1e3:.1f} mV at I_abs {I_ABS * 1e3:.0f} mA (R96 +1.5 %); at the rail_e V_SYS-min case "
          f"(0.698 A) {drop_n * 1e3:.1f} mV. V_SYS min 3.200 V → **{3.200 - drop:.3f} V** (bounding with I_abs): "
          f"{(3.200 - drop - 3.15) * 1e3:+.0f} mV to P8 3.15 V and {(3.200 - drop - 3.137) * 1e3:+.0f} mV to the supervisor "
          f"max (3.137 V = 3.200 − 0.063). Downstream VBUCK minimum {3.391 - drop:.3f} V for U90/U112/TPS61169 inputs "
          "(all ≤ 3.0 V minimum input) [verify each at apply].\n")
    S["OCP-R96-MV"] = f"{drop * 1e3:.1f}"
    S["OCP-VSYS-MIN"] = f"{3.200 - drop:.3f}"

    # ---- 11 cost
    section_cost(S)

    print("\n## Summary keys\n")
    for k_, v_ in S.items():
        print(f"- {k_}: {v_}")


def _il5_run(draws, sheds, rfw, resets, tc, t_stop, n_rst=N_RST_SESS):
    """One IL5 rev 5 run (times in us). draws: store-draw intervals; sheds: SHED = 1 intervals; rfw: extended radio
    windows; resets: S31 reset instants (polls stop; the LED, and so the draw, stops <= T_PW max + T_LED_OFF after the
    last poll; boot 300 ms; first poll charges T_RST_CHG if bit 4 = 1). Returns dict(lost, lock, true, gap, led)."""
    import bisect
    starts = [a for a, b in draws]
    cap = int(STARVE_CAP * 1e6); rfcap = int(RF_CAP * 1e6); trst = int(T_RST_CHG * 1e6)
    pwmax = int((T_PW[2] + T_LED_OFF) * 1e6)
    cut = []                                   # LED-off intervals imposed by resets (no draw inside)
    def active(t):                             # draws are sorted and non-overlapping
        i = bisect.bisect_right(starts, t) - 1
        return i >= 0 and draws[i][0] <= t < draws[i][1] and not any(x <= t < y for x, y in cut)
    def true_upto(t):
        s = 0
        for a, b in draws:
            if a >= t: break
            lo, hi = a, min(b, t)
            for x, y in cut:
                if y <= lo or x >= hi: continue
                # subtract the overlap (cuts do not overlap each other)
                s -= max(0, min(hi, y) - max(lo, x))
            s += max(0, hi - lo)
        return s
    def set_in(t0, t1):
        i = bisect.bisect_right(starts, t1)
        for a, b in draws[max(0, i - 400):i]:
            if b > t0 and a <= t1:
                lo, hi = max(a, t0), min(b, t1 + 1)
                if hi - lo > sum(max(0, min(hi, y) - max(lo, x)) for x, y in cut):
                    return True
        return False
    def shed_at(t):
        return any(a <= t < b for a, b in sheds)
    def shed_idx(t):
        for j, (a, b) in enumerate(sheds):
            if a <= t < b: return j
        return None
    def in_rf(t0, t1):
        return any(a < t1 and b > t0 for a, b in rfw)
    led = dict(starve=0, rf=0, rst=0, du8={})
    s_prev = 0; c_last = 0; prev_one = False; q_from = 0; k = 0; t = 0
    gap = 0; rs = sorted(resets); nr = 0; lost = False; lock = False
    while t < t_stop and not lock:
        k += 1
        per = 15000 if k % 3 == 0 else 10000
        t_n = max(s_prev + per, c_last if prev_one else 0)
        if rs and rs[0] < t_n:
            tr = rs.pop(0)
            cut.append((s_prev + pwmax, tr + 300_000))   # LED off from <= T_PW max after the last poll until boot
            t_n = tr + 300_000
            q = True                                     # V_BR collapses with the boost off: bit 4 = 1 at the first poll
            nr += 1
            if nr <= n_rst:
                led["rst"] += trst
            else:
                led["starve"] += trst
            start = t_n; c = t_n + tc
            q_from = c; c_last = c; prev_one = True; s_prev = t_n; t = t_n
            if sum((led["starve"], led["rf"], led["rst"])) + sum(led["du8"].values()) < true_upto(c):
                lost = True; break
            if led["starve"] >= cap:
                lock = True
            continue
        gap = max(gap, t_n - s_prev)
        t = t_n
        q = set_in(q_from, t)
        if q:
            start = c_last if prev_one else s_prev
            c = t + tc
            sp = c - start
            j = shed_idx(start) if shed_at(start) else shed_idx(t)
            if j is not None:
                led["du8"][j] = led["du8"].get(j, 0) + sp
            elif in_rf(start, c) and led["rf"] + sp <= rfcap:
                led["rf"] += sp
            else:
                led["starve"] += sp
            q_from = c if not active(c) else c - 1
            c_last = c; prev_one = True
            if sum((led["starve"], led["rf"], led["rst"])) + sum(led["du8"].values()) < true_upto(c):
                lost = True; break
            if led["starve"] >= cap:
                lock = True
                cut.append((t + int(T_LED_OFF * 1e6), 10**12))
        else:
            prev_one = False
            if sum((led["starve"], led["rf"], led["rst"])) + sum(led["du8"].values()) < true_upto(t):
                lost = True; break
        s_prev = t
    return dict(lost=lost, lock=lock, true=true_upto(t + 10**7) if lock else true_upto(t), gap=gap, led=led)


def il5_r5():
    """IL5 rev 5: time-ordered model of FW-UI-STARVE rev 5 against U131 (SN74LVC1G74, PRE_N = VBR_OK). Families:
    F1 single pulses and trains (rev 4 set); F2 mixed SHED spans (draw from d_pre before the SHED rise through the
    shed and the post-clear recovery); F3 recurring droops inside legal radio windows (run to the lock); F4 warm resets
    (1 to 3 per session) with and without a continuous draw before the reset."""
    fam = {}; cases = lost = viol = 0; gap = 0
    def rec(name, r, bound, note, true_override=None):
        nonlocal cases, lost, gap, viol
        d = fam.setdefault(name, dict(n=0, locks=0, true=0.0, bound=bound, note=note, viol=0))
        d["n"] += 1; cases += 1
        lost += r["lost"]; gap = max(gap, r["gap"])
        if r["lock"]: d["locks"] += 1
        tv = (true_override if true_override is not None else r["true"]) / 1e6
        d["true"] = max(d["true"], tv)
        if bound is not None and tv > bound + 1e-9:            # rev 6: true draw must stay within the DU6 term
            d["viol"] += 1; viol += 1
    span_b = POLL_WD + T_CLR_MAX
    for tc in (500, 6000, int(T_CLR_MAX * 1e6)):
        # F1
        for per in (None, 7000, 10000, 23000, 100000):
            for w in (200, 1000, 5000):
                if per is not None and w >= per:
                    continue
                for ph in range(0, 30000, 1000):
                    draws = [(ph, ph + w)] if per is None else [(ph + k * per, ph + k * per + w) for k in range(0, 300)]
                    r = _il5_run(draws, [], [], [], tc, (ph + w + 100_000) if per is None else 4_000_000)
                    rec("F1 single pulses" if per is None else "F1 pulse trains", r, STARVE_CAP + span_b + T_LED_OFF,
                        "unexplained draw; locks at the cap")
        # F2 mixed SHED spans, both boundaries (rev 6): draw from d_pre before the SHED rise to d_post after the fall
        for d_pre in (1000, 5000, 14000, 26000):
            for d_post in (int(T_REC_ST * 1e6), 12000, 26000):
                for dsh in (211_000, 373_000, 816_000):
                    for ph in range(0, 30000, 1000):
                        tsh = 100_000 + ph
                        draws = [(tsh - d_pre, tsh + dsh + d_post)]
                        r = _il5_run(draws, [(tsh, tsh + dsh)], [], [], tc, tsh + dsh + 200_000)
                        du8 = max(r["led"]["du8"].values()) if r["led"]["du8"] else 0
                        assert du8 <= (dsh + 2 * span_b * 1e6) + 1, (du8, dsh, d_pre, d_post, ph, tc)
                        rec(f"F2 mixed SHED spans, pre-shed draw {d_pre / 1000:g} ms (column: STARVE share)", r, None,
                            "DU8 ledger ≤ D_shed + 2 × 27 ms asserted in every case (post-shed draw 2 / 12 / 26 ms); "
                            "draw outside the spans that SHED bounds is STARVE", true_override=r["led"]["starve"])
        # F3 recurring in-window droops (2 x 5 ms blocks at 50 ms per 200 ms; DU9 1 x 5 ms per 400 ms)
        for pat in ((0, 50_000, 200_000, 5000), (0, None, 400_000, 5000), (0, 95_000, 200_000, 6000)):
            a0, a1, prd, bl = pat
            for x, w in ((0, 1000), (0, bl), (2000, bl - 2000 + int(T_REC_RF * 1e6)), (0, bl + int(T_REC_RF * 1e6))):
                for ph in range(0, 10000, 1000):
                    blocks = []
                    for k in range(0, 60):
                        for o in (a0, a1):
                            if o is None: continue
                            b0 = ph + k * prd + o
                            blocks.append(b0)
                    rfw = [(b0, b0 + bl + int(T_REC_RF * 1e6)) for b0 in blocks]
                    draws = [(b0 + x, b0 + x + w) for b0 in blocks]
                    r = _il5_run(draws, [], rfw, [], tc, 60 * prd)
                    rec("F3 recurring droops in legal radio windows (to the lock)", r,
                        RF_CAP + STARVE_CAP + span_b + T_LED_OFF, "RF ledger fills, then STARVE locks")
        # F4 warm resets; rev 6 bound = the RST ledger + STARVE cap + the largest increment (a spilled reset charge)
        b4 = N_RST_SESS * T_RST_CHG + STARVE_CAP + max(span_b + T_LED_OFF, T_RST_CHG)
        for nres in (1, 2, 3):
            for pre in (False, True):
                for ph in range(0, 30000, 2500):
                    rs = [200_000 + ph + k * 700_000 for k in range(nres)]
                    draws = []
                    if pre:
                        for tr in rs:
                            draws.append((tr - 40_000, tr + 300_000))
                    r = _il5_run(draws, [], [], rs, tc, rs[-1] + 600_000)
                    rec(f"F4 warm resets ({nres} per session{', draw before each' if pre else ''})", r, b4,
                        ("RST ledger full: the third reset charges STARVE" if nres > N_RST_SESS else
                         "reset charge inside the RST ledger") + ("; the 40 ms pre-reset draw is STARVE" if pre else ""))
        # F4b the parts-review probe (#8 7685933074): two no-draw resets, then pre-draw before the third
        for dpre in (10_000, 30_000, 44_750, 49_000, 60_000):
            for ph in range(0, 30000, 500):
                rs = [200_000 + ph + k * 700_000 for k in range(3)]
                draws = [(rs[2] - dpre, rs[2] + 300_000)]
                r = _il5_run(draws, [], [], rs, tc, rs[-1] + 600_000)
                rec("F4b two no-draw resets, then pre-draw 10–60 ms before the third (reviewer probe 44.75 ms)", r,
                    b4, "third reset charge spills to STARVE; pre-draw spans are STARVE")
    return dict(cases=cases, lost=lost, gap=gap / 1e6, fam=fam, viol=viol)

def il5_f4c():
    """IL5 F4c (rev 7, parts #8 7688104373 finding 3): a late poll after stall 1 (g1) and a second stall (g2) between
    that strobe and its processing, ending in a resume or a warm reset. Integer microseconds, analytic.
    LED (and any store draw) stops at the last STAT_LD edge + t_w + T_LED_OFF once a gap exceeds t_w (U132 FORCE
    presets the latch; READY has CLR_ARM = 0, so it stays set). rev 6: spans and the T_RST_CHG resume charge are booked
    when the snapshot is processed (lost if the reset comes first); rev 7 FW-POLL-LEDGER: before a strobe that follows a
    gap > T_GAP_PRV the ledger task commits T_RST_CHG to the RTC ledger, then pulses STAT_LD; refunded only after a
    later valid snapshot reads bit 4 = 0. Both: the first poll after a warm reset with bit 4 = 1 books T_RST_CHG.
    Returns per arch: cases, cases with ledger < true draw, worst true draw, cases with true > 233 ms."""
    us = lambda s: int(round(s * 1e6))
    RST, LOFF, PRV, CNT = us(T_RST_CHG), us(T_LED_OFF), us(T_GAP_PRV), us(T_GAP_CNT)
    res = {}
    for arch in ("rev6", "rev7"):
        n = lost = over = 0; worst = 0; ex = None
        for g1 in range(20000, 60001, 500):
            for g2 in range(0, 60001, 1000):
                for tw in (us(x) for x in T_PW):
                    for end in ("resume", "reset"):
                        for valid in (True, False):
                            for draw in ("cont", "stall1", "stall2", "none"):
                                n += 1
                                H = g1 + g2
                                if g1 > tw:
                                    off = tw + LOFF
                                elif g2 > tw or end == "reset":
                                    off = g1 + tw + LOFF
                                else:
                                    off = H
                                if draw == "cont":
                                    true = min(off, H) if end == "resume" else off
                                elif draw == "stall1":
                                    true = min(off, g1)
                                elif draw == "stall2":
                                    true = max(0, (min(off, H) if end == "resume" else off) - g1)
                                else:
                                    true = 0
                                bit = true > 0
                                led = 0
                                c1 = RST if g1 > CNT else g1                        # charge for stall 1 (rev 6 rule)
                                c2 = RST if g2 > CNT else g2
                                if arch == "rev6":
                                    if end == "resume":
                                        led = (c1 + c2) if bit else 0
                                    else:
                                        led = RST if bit else 0                    # processing of S1 never happened
                                else:
                                    pre1 = RST if g1 > PRV else 0
                                    if end == "resume":
                                        pre2 = RST if g2 > PRV else 0
                                        led = pre1 + pre2 + (0 if g1 > PRV else (g1 if bit else 0)) \
                                            + (0 if g2 > PRV else (g2 if bit else 0))
                                        if valid and not bit:
                                            led = 0                                # refund after a valid bit 4 = 0
                                    else:
                                        led = pre1 + (RST if bit else 0)
                                        if valid and not bit:
                                            led = 0
                                if led < true:
                                    lost += 1
                                    if ex is None:
                                        ex = (g1, g2, tw, end, valid, draw, true, led)
                                worst = max(worst, true)
                                if true > us(2 * T_RST_CHG + STARVE_CAP) + RST:
                                    over += 1
        res[arch] = dict(n=n, lost=lost, worst=worst / 1e6, over=over, ex=ex)
    return res


def il5_f4d():
    """IL5 F4d (rev 8, parts #8 7690896855 finding 3): a stall between the ledger check and the STAT_LD edge.
    Previous edge at 0; check at h; edge at E = h + g_ce; a second gap g2 to the next edge (resume) or a warm reset.
    LED/store draw stops at the last edge + t_w + T_LED_OFF once a gap exceeds t_w (READY: CLR_ARM = 0, a late edge
    does not re-enable). rev 7: the pre-commit is decided at the check (h > T_GAP_PRV). rev 8 poll_strobe(): decided at
    the edge from the systimer read T_CE before it (E - T_CE > T_GAP_PRV8), commit before the edge. Resume: processing
    books the span (T_RST_CHG if > T_GAP_CNT else the span) when not pre-committed; an invalid snapshot is booked as bit
    4 = 1 (no refund); a valid snapshot with bit 4 = 0 refunds. Reset: the first poll after it books T_RST_CHG if bit 4
    = 1. Integer microseconds."""
    us = lambda s: int(round(s * 1e6))
    RST, LOFF, PRV, PRV8, CNT = us(T_RST_CHG), us(T_LED_OFF), us(T_GAP_PRV), us(T_GAP_PRV8), us(T_GAP_CNT)
    c = lambda g: RST if g > CNT else g
    gces = sorted(set(list(range(0, 60001, 500))))
    res = {}
    for arch in ("rev7", "rev8"):
        n = lost = over = 0; worst = 0; ex = None
        for h in range(0, 20001, 500):
            gl = sorted(set(gces + [x - h for x in range(14800, 15201, 50) if x - h >= 0]))
            for g_ce in gl:
                E = h + g_ce
                for g2 in range(0, 60001, 2000):
                    for tw in (us(x) for x in T_PW):
                        for tce in (0, 5, 100):
                            for end in ("resume_valid", "resume_invalid", "reset"):
                                for draw in ("cont", "none"):
                                    n += 1
                                    if E > tw:
                                        off = tw + LOFF
                                    elif end == "reset" or g2 > tw:
                                        off = E + tw + LOFF
                                    else:
                                        off = None
                                    if draw == "none":
                                        true = 0
                                    elif end == "reset":
                                        true = off
                                    else:
                                        true = min(off, E + g2) if off is not None else E + g2
                                    bit = true > 0
                                    if arch == "rev7":
                                        pre1 = h > PRV
                                        pre2 = g2 > PRV
                                    else:
                                        pre1 = (E - tce) > PRV8
                                        pre2 = (g2 - tce) > PRV8
                                    led = RST if pre1 else 0
                                    if end == "reset":
                                        led += RST if bit else 0
                                    else:
                                        led += (RST if pre2 else 0) + (0 if pre1 else c(E)) + (0 if pre2 else c(g2))
                                        if end == "resume_valid" and not bit:
                                            led = 0
                                    if led < true:
                                        lost += 1
                                        if ex is None or true - led > ex[6] - ex[7]:
                                            ex = (h, g_ce, g2, tw, end, tce, true, led)
                                    worst = max(worst, true)
                                    if true > us(2 * T_RST_CHG + STARVE_CAP) + RST:
                                        over += 1
        res[arch] = dict(n=n, lost=lost, worst=worst / 1e6, over=over, ex=ex)
    return res


def il9_a2():
    """IL9 A2 (rev 8, parts #8 7690896855 finding 2): short supply dips while C_T is charging in ARMING. FORCE (any
    RUN_ON_AC or SUP_OK low) discharges C_T through Q97 (tau_d max) for the dip width w, then charging resumes from the
    residual. Returns rows (t_d, w, v_before, v_after, delay after the return, time from the ARMING release) and the
    minima. Comparison principle: C_T(t) never exceeds the uninterrupted charge from 0 V at the release, so T_UP (and
    any clear) is >= T_off min after the release whatever the dips."""
    rmin = R_T * (1 - R_T_TOL); cmin = C_T * C_T_LO
    tau_c = rmin * cmin
    vinf = V_SYS[1] + I_LK_CHG * rmin
    tau_d = (R_D + R_DSON) * C_T * C_T_HI
    tmin = t_off_from(0.0)
    rows = []
    for k in range(0, int(tmin / 0.005) + 1):
        t_d = k * 0.005
        v0 = vinf * (1 - math.exp(-t_d / tau_c))
        if v0 >= VIT[0]:
            continue
        for w in (1e-6, 1e-5, 1e-4, 5e-4, 1e-3, 2.06e-3, 5e-3, 0.02, 0.2):
            v1 = v0 * math.exp(-w / tau_d)
            dly = t_off_from(v1)
            rows.append((t_d, w, v0, v1, dly, t_d + w + dly))
    mn_after = min(rows, key=lambda r: r[4])
    mn_rel = min(rows, key=lambda r: r[5])
    return dict(rows=rows, tmin=tmin, min_after=mn_after, min_rel=mn_rel, tau_d=tau_d,
                ok=mn_rel[5] >= tmin - 1e-9)


def _il9_r7_run(a):
    """One IL9 rev 7 logic run (0.1 ms steps). a = (arch, fam, ph, tw, u, r, td, dur, rom, g, t_end).
    arch 'rev6': FORCE = not(SUP_OK and PANEL_RST and POLL_ALLOW), D = NOR(OC_OK, T_UP);
    arch 'rev7': FORCE = not(SUP_OK and RUN_ON_AC and PANEL_RST and POLL_ALLOW) (U134 A), D = NOR(OC_OK, T_UP and CLR_ARM)
    (U134 B). Both: U124 Q (= OFF) preset asynchronously by TRIP or FORCE, clocked at STAT_LD falling edges, OC_OK = not Q;
    C_T charges while Q = 1 and FORCE = 0 (Q97 discharges it otherwise), T_UP after T_off min of uninterrupted charge;
    U90 EN = not SHED and RUN_ON_AC and OC_OK and PRE_N. fam: 'A' READY + no-WDO reset at 0 + RUN_ON_AC low [td, td + dur];
    'A0' READY, no reset (polls continue), CLR_ARM = 0 (rev 7 READY); 'A1' as A0 with CLR_ARM = 1 (SUPPLY_WAIT -> ARMING,
    intended re-enable); 'B' ARMING + reset (CLR_ARM retained 1), T_UP at u, TRIP until r; 'C' B + RUN_ON_AC low
    [td, td + dur]; 'D2' READY + reset with SHED = 1 and a BL_EN glitch at g (SHED cleared). rom: STAT_LD falling edges
    after the reset (sensitivity). The app's first poll is at 0.300 s (scoring stops there for reset families).
    Returns (arch, fam, fresh rising edges of U90 EN at t > 0 (A0/A1: after the RUN_ON_AC return), first such time,
    last time EN is high after 0)."""
    arch, fam, ph, tw, u, r, td, dur, rom, g, t_end = a
    dt = 1e-4
    reset = fam not in ("A0", "A1")
    if reset:
        edges = [-ph - 0.010 * k for k in range(0, 12)] + list(rom)
    else:
        edges = [-ph + 0.010 * k for k in range(-11, int(t_end / 0.010) + 2)]
    edges = sorted(edges)
    clr_arm = fam in ("B", "C", "A1")
    ready = fam in ("A", "A0", "A1", "D2")
    q = 0 if ready else 1
    shed = fam == "D2"
    toff = T_OFF_MIN_IL9
    chg = None if ready else u - toff
    ei = 0
    n = int(round((t_end + 0.060) / dt))
    en_prev = None; fresh = 0; first = None; last_hi = None
    ref = (td + dur) if fam in ("A0", "A1") else 0.0
    last_e = None
    for k in range(n + 1):
        t = round(-0.060 + k * dt, 7)                                   # integer grid (a clock at the reset instant is pre-reset)
        run = not (td <= t < td + dur)
        # clock edges in (t - dt, t] (at k = 0 every earlier edge, state initialisation)
        while ei < len(edges) and edges[ei] <= t + 1e-12:
            t_up = chg is not None and (edges[ei] - chg) >= toff
            d_up = t_up and (clr_arm or arch == "rev6")
            # the clock samples D before this step's asynchronous preset is applied below
            q = 0 if ((not q) or d_up) else 1
            last_e = edges[ei]
            ei += 1
        # POLL_ALLOW: a falling edge within (t - tw, t] (U132 retriggerable one-shot)
        pa = last_e is not None and (t - last_e) < tw
        force = not (run and pa) if arch == "rev7" else (not pa)
        trip = (fam in ("B", "C")) and (r is not None) and t < r
        pre_n = not (trip or force)
        if fam == "D2" and t >= g:
            shed = False
        if not pre_n:
            q = 1
        oc_ok = not q
        if q and not force:
            if chg is None:
                chg = t
        else:
            chg = None
        en = (not shed) and run and oc_ok and pre_n
        if en_prev is not None and en and not en_prev and t > ref + 1e-9:
            fresh += 1
            if first is None:
                first = t - ref
        if en and t > 0:
            last_hi = t
        en_prev = en
    return (arch, fam, fresh, first, last_hi)


T_OFF_MIN_IL9 = 0.447                                                    # s, T_off min (section 3)


def il9_r7():
    """IL9 rev 7 families (parts #8 7688104373 finding 2) scored for the rev 6 and rev 7 logic."""
    jobs = []
    PH = (0.0, 0.0005, 0.001, 0.002, 0.005, 0.010, 0.0145)
    for arch in ("rev6", "rev7"):
        for ph in PH:
            for tw in T_PW:
                for td in (-0.050, -0.030, -0.020, -0.010, -0.005, -0.001, 0.0, 0.002, 0.010):
                    for dur in (0.0005, 0.002, 0.005, 0.010, 0.020, 0.040, 0.060):
                        jobs.append((arch, "A", ph, tw, None, None, td, dur, (), None, 0.300))
                for u in [x * 0.004 for x in range(-5, 16)]:
                    for r_ in (None, -0.005, 0.002, 0.010, 0.020):
                        jobs.append((arch, "B", ph, tw, u, r_, 9.0, 0.0, (), None, 0.300))
                    for td in (-0.020, -0.005, 0.0, 0.010):
                        for dur in (0.002, 0.020):
                            jobs.append((arch, "C", ph, tw, u, None, td, dur, (), None, 0.300))
                    jobs.append((arch, "D1", ph, tw, u, None, 9.0, 0.0, (0.005, 0.020, 0.040), None, 0.300))
                for g in (0.001, 0.005, 0.010, 0.020, 0.030, 0.040, 0.050, 0.100):
                    jobs.append((arch, "D2", ph, tw, None, None, 9.0, 0.0, (), g, 0.300))
        for ph in (0.0, 0.005):
            for td in (0.020, 0.100):
                for dur in (0.0005, 0.005, 0.040, 0.200):
                    jobs.append((arch, "A0", ph, T_PW[1], None, None, td, dur, (), None, 1.2))
                    jobs.append((arch, "A1", ph, T_PW[1], None, None, td, dur, (), None, 1.2))
    # D1 uses family B with ROM edges
    jobs = [(j[0], "B", j[2], j[3], j[4], j[5], j[6], j[7], j[8], j[9], j[10]) + ("D1",) if j[1] == "D1" else j + (j[1],)
            for j in jobs]
    with Pool() as pool:
        res = pool.map(_il9_r7_wrap, jobs, chunksize=16)
    out = {}
    for j, (arch, fam, fresh, first, last_hi) in zip(jobs, res):
        key = (arch, j[-1])
        o = out.setdefault(key, dict(runs=0, fresh_runs=0, last=0.0, first_min=None, ex=None))
        o["runs"] += 1
        if fresh:
            o["fresh_runs"] += 1
            if o["ex"] is None:
                o["ex"] = j[:-1]
            if o["first_min"] is None or (first is not None and first < o["first_min"]):
                o["first_min"] = first
        if last_hi is not None:
            o["last"] = max(o["last"], last_hi)
    return out


def _il9_r7_wrap(a):
    return _il9_r7_run(a[:-1])


def il9_reset_at_clear(rom_edges=()):
    """IL9 rev 6 logic model (parts #8 7685933074 finding 2): a no-WDO warm reset asserted at t = 0 while the display is
    ARMING (UI_ALLOW = 1 and PANEL_RST retained high, SHED clear, the off timer running: OFF = 1). Enumerates the last
    STAT_LD falling edge before the reset (-ph), the pad behaviour (retained, or released to the 10 k pull-up: a rising
    edge only), U132 t_w, the T_UP crossing u, and TRIP (none, or released at r). The app writes UI_ALLOW = 0 and
    PANEL_RST = 0 before its first poll (FORCE high from t_app). rom_edges: hypothetical STAT_LD falling edges during
    ROM/bootloader (sensitivity: these retrigger U132 and clock U124).
    rev 5 = level clear CLR_N = not(T_UP and PRE_N); rev 6 = clocked clear (U124 CLK = STAT_LD falling edge via U133,
    D = NOR(OC_OK, T_UP), PRE_N async). Returns per architecture: runs, fresh enables at t > 0, worst EN-high end."""
    out = {}
    t_app = 0.300                                                        # app UI_ALLOW = 0 / PANEL_RST = 0 write (slow boot)
    for arch in ("rev5", "rev6"):
        runs = fresh = 0; f_end = 0.0; ex = None
        for ph in (0.0, 0.0005, 0.001, 0.002, 0.005, 0.010, 0.0145):
            for pad in ("retained", "released"):                         # released: a rising edge only, no trigger
                for tw in T_PW:
                    pa_end = -ph + tw                                    # U132 Q falls t_w after its last falling edge
                    for x in sorted(rom_edges):
                        if x <= pa_end:
                            pa_end = max(pa_end, x + tw)                 # sensitivity: a ROM edge would retrigger U132
                    off_at = min(pa_end, t_app)                          # FORCE from here on (monotone), PRE_N low
                    f_end = max(f_end, off_at)
                    for ui in range(-40, 121):
                        u = ui * 0.0005                                  # T_UP crossing, -20 ... +60 ms
                        for r in (None, -0.005, 0.002, 0.010, 0.020):
                            runs += 1
                            r_ = -1.0 if r is None else r
                            if arch == "rev5":                           # level clear: first instant with T_UP, no PRE
                                t_clr = max(-ph, u, r_)
                            else:                                        # clocked: only at STAT_LD falling edges
                                t_clr = next((tk for tk in [-ph] + sorted(rom_edges) if tk >= u and tk >= r_), None)
                            if t_clr is None or t_clr >= off_at:
                                continue
                            if t_clr > 0.0:
                                fresh += 1
                                if ex is None or t_clr > ex[-1]:
                                    ex = (ph, pad, tw, u, r, t_clr)
        out[arch] = dict(runs=runs, fresh=fresh, f_end=f_end, ex=ex)
    return out

def _frames_r5(psi, psi2, t_en=1.5, t_end=2.6, t_boot=None):
    """Rev 5 reachable island loads around a U90 enable at t_en: EN fell at t_fall = t_en - (T_DU8_GAP - T_D) (the
    shortest legal low time); frames at psi + k s before it are cut at t_fall + T_OFF_HW (U117 clears, island off);
    at t_en the island boots (C_ISL charge in 1 ms + T_BOOT_RUN at I_MCU_RUN); FW-RADAR-BOOT-QUIET puts the first
    frame at t_en + T_BQ_MIN + psi2, then 1 Hz. Returns (start, end, W) segments."""
    t_fall = t_en - (T_DU8_GAP - T_D)
    tb = t_en if t_boot is None else t_boot
    z0 = t_fall + CR.T_OFF_HW
    seg = []
    k = -3
    while psi + k * FR_PERIOD < z0:
        f0 = psi + k * FR_PERIOD
        if f0 + T_FR > 0.8:
            seg.append((f0, min(f0 + T_FR, z0), P_RAD_PK))
        k += 1
    seg.append((tb, tb + 0.001, C_ISL * CR.V_ISL * CR.V_IN / 0.001))
    seg.append((tb, tb + T_BOOT_RUN, CR.mw(CR.I_MCU_RUN)))
    f0 = tb + T_BQ_MIN + psi2
    while f0 < t_end:
        seg.append((f0, f0 + T_FR, P_RAD_PK))
        f0 += FR_PERIOD
    return seg


def _d_env(a):
    """State D (rev 5): base max(P_CAP, REST_RX), 21 dBm burst max(P_CAP, REST_RX - RX + TXB) 10 ms every 200 ms at
    off = 1.0 + ph/(4F) + dl, new I_OS max inrush 1.5-1.503 s, plus island loads at the full peak (not reduced by the
    AWAKE average already in REST_RX). kind: 'none' (no frames), 'r5' (causality + boot quiet + DU8 gap,
    _frames_r5), 'forbid' (1 Hz frames from psi at any time, no causality or quiet), 'cexL' / 'cexF' (the rev 4
    reviewer pulse P_RAD_PK - AW for 8 ms at a TX end + 73.3 ms, legal / in-zone positions; psi = pulse start)."""
    kind, v, s, cm, rm, ph, dl, psi, psi2 = a
    base = max(P_CAP, REST_RX); peak = max(P_CAP, REST_RX - RX + TXB)
    off = 1.0 + ph / (4 * F) + dl
    extra = [(1.5, 1.503, P_OS_NEW)]
    if kind.startswith("cex"):
        extra.append((psi, psi + 0.008, P_RAD_PK - AW))
    elif kind == "r5":
        extra += _frames_r5(psi, psi2)
    elif kind == "forbid":
        f0 = psi
        while f0 < 2.6:
            extra.append((f0, f0 + T_FR, P_RAD_PK)); f0 += FR_PERIOD
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, RW.bursts(base, peak, 0.2, 0.010, off, tuple(extra)), T=2.6)
    return (kind, v, s, cm, rm, ph, dl, psi, psi2, r["va"])

def _d_env6(a):
    """State D rev 6: enable at 1.5 + e (AC phase), 21 dBm bursts starting tau after the enable, island POR at
    enable + b (boot load and boot quiet from the POR), pre-fall frames at psi + k s cut at the EN fall + T_OFF_HW."""
    v, s, cm, rm, e, tau, b, psi, psi2 = a
    t_en = 1.5 + e
    base = max(P_CAP, REST_RX); peak = max(P_CAP, REST_RX - RX + TXB)
    extra = [(t_en, t_en + 0.003, P_OS_NEW)] + _frames_r5(psi, psi2, t_en=t_en, t_boot=t_en + b)
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, RW.bursts(base, peak, 0.2, 0.010, t_en + tau, tuple(extra)), T=2.6)
    return (v, s, cm, rm, e, tau, b, psi, psi2, r["va"])


def _d_env7(a):
    """State D rev 7: as _d_env6 plus FW-WIFI-TXCAP-WIN when cap is True: a burst that starts in
    [t_en - T_CAP_LEAD, t_en + 1.1 s] is 17 dBm (the cap is in effect >= 210 ms before any enable and holds until
    1.1 s after the first READY poll, which is no earlier than the enable); any other burst is 21 dBm. The run ends
    1.2 s after the island POR (b up to 1.1 s). Returns (v, s, cm, rm, e, tau, b, psi, psi2, cap, va)."""
    v, s, cm, rm, e, tau, b, psi, psi2, cap = a
    t_en = 1.5 + e
    T = max(2.6, t_en + b + 1.2)
    base = max(P_CAP, REST_RX)
    pk21 = max(P_CAP, REST_RX - RX + TXB)
    pk17 = max(P_CAP, REST_RX - RX + TXB17)
    off = t_en + tau
    c0, c1 = t_en - T_CAP_LEAD, t_en + 1.1
    extra = tuple([(t_en, t_en + 0.003, P_OS_NEW)] + _frames_r5(psi, psi2, t_en=t_en, t_end=T, t_boot=t_en + b))

    def f(t, vc):
        x = (t - off) % 0.2
        if 0 <= x < 0.010:
            st = t - x
            p = pk17 if (cap and c0 <= st <= c1) else pk21
        else:
            p = base
        for (t0, t1, add) in extra:
            if t0 <= t < t1:
                p += add
        return p
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, f, T=T)
    return (v, s, cm, rm, e, tau, b, psi, psi2, cap, r["va"])


_PSI = None


def _d_env8(a):
    """State D rev 8 (parts #8 7690896855 finding 1): as _d_env7 with the island POR at t_r = t_en + b for b up to 3 s.
    mode 'r8': FW-WIFI-TXCAP-WIN rev 8, a burst that starts in [t_en - 0.21, t_en + 1.1] or [t_r - 0.21, t_r + 1.1] is
    17 dBm (RADAR_EN rises only with a verified cap >= 210 ms old; the cap is held until the last rise + 1.1 s);
    mode 'lift': only the rev 7 window (the rule broken: radar start after the cap lifted). The run ends 1.6 s after
    the POR. Returns (v, s, cm, rm, e, tau, b, psi, psi2, mode, va)."""
    v, s, cm, rm, e, tau, b, psi, psi2, mode = a
    t_en = 1.5 + e
    t_r = t_en + b
    T = max(2.6, t_r + 1.6)
    base = max(P_CAP, REST_RX)
    pk21 = max(P_CAP, REST_RX - RX + TXB)
    pk17 = max(P_CAP, REST_RX - RX + TXB17)
    off = t_en + tau
    win = [(t_en - T_CAP_LEAD, t_en + 1.1)]
    if mode == "r8":
        win.append((t_r - T_CAP_LEAD, t_r + 1.1))
    extra = tuple([(t_en, t_en + 0.003, P_OS_NEW)] + _frames_r5(psi, psi2, t_en=t_en, t_end=T, t_boot=t_r))

    def f(t, vc):
        x = (t - off) % 0.2
        if 0 <= x < 0.010:
            st = t - x
            p = pk17 if any(c0 <= st <= c1 for c0, c1 in win) else pk21
        else:
            p = base
        for (t0, t1, add) in extra:
            if t0 <= t < t1:
                p += add
        return p
    r = RW.sim(v, s, RW.RS * rm, RW.C0 * cm, f, T=T)
    return (v, s, cm, rm, e, tau, b, psi, psi2, mode, r["va"])


def _fs_frames(a):
    """firstsec 'norm' run with the AWAKE frame train (island full peak, T_FR, 1 Hz from the event + psi) and no hold
    (hardware enables at AC return / power-up are not S31-initiated)."""
    psi = a[-1]; a = a[:-1]
    orig = FS.load_factory
    def fac(pcap, ev, mode):
        f = orig(pcap, ev, mode)
        fr = [ev + psi + k * FR_PERIOD for k in range(-2, 4)]
        def g(t, vc):
            p = f(t, vc)
            for f0 in fr:
                if f0 <= t < f0 + T_FR and t >= ev:
                    p += P_RAD_PK
            return p
        return g
    FS.load_factory = fac
    try:
        return FS.run(a) + (psi,)
    finally:
        FS.load_factory = orig

_FSP = None


def _oc_factory(pcap, ev, mode):
    """firstsec load with the closed-loop O2 fault from the event (power-up force ignored: conservative)."""
    p = _FSP
    burst = (TXB - RX, 0.2, 0.010, ev)
    if p["kind"] == "hard":
        fa = ("const", p["ios"])
    elif p["kind"] == "near":
        fa = ("const", p["b"])
    else:
        fa = ("bang", p["oc"][0] * 0.9999)
    q = dict(rest=(REST if mode != "cold" else 0.0, ev, REST_RX + P_RAD_PK, [burst]), fault=fa, t_f=ev,
             oc=p["oc"], ios=p["ios"])
    f, _ = mk_oc(q)
    return f


NEW = [  # line, ref, mpn, mfr, block, package, p10, src10, p100, src100, variant, joints
    ("OC1", "R96", "WSLP1206R0200FEA", "Vishay", "O2 shunt 20 mohm 1 % (VBUCK total)", "1206", 0.3426, "jlc", 0.2686, "jlc", "e", 2),
    ("OC2", "U118", "INA186A3IDCKR", "TI", "O2 current-sense amplifier", "SC-70-6", 0.6192, "jlc", 0.5457, "jlc", "e", 6),
    ("OC3", "U119,U120", "TLV4041R5DBVR", "TI", "O2 trip and off-time comparators", "SOT-23-5", 1.3314, "jlc", 1.0358, "jlc", "e", 10),
    ("OC4", "Q97,Q99", "BSS138", "onsemi", "O2 C_T discharge (gate OC_OK or FORCE); BL_PERMIT pull-down from latch Q", "SOT-23", 0.0713, "jlc", 0.0587, "jlc", "e", 6),
    ("OC5", "C96", "GRM31C5C1H104JA01L", "Murata", "O2 filter C_F 100 nF C0G 5 %", "1206", 0.2069, "jlc", 0.1552, "jlc", "e", 2),
    ("OC6", "C97", "CL21B106KOQNNNE", "Samsung", "O2 C_T 10 uF X7R", "0805", 0.0399, "jlc", 0.0313, "jlc", "e", 2),
    ("OC7", "R97,R98", "RT0603BRD07 (E96 0.1 %)", "Yageo", "O2 divider 715 k / 523 k 0.1 %", "0603", 0.0389, "jlc", 0.0389, "jlc", "e", 4),
    ("OC8", "U128", "SN74LVC1G02DBVR", "TI", "O2 level set: PRE_N = NOR(TRIP, FORCE)", "SOT-23-5", 0.06, "est", 0.05, "est", "e", 5),
    ("OC9", "U125", "SN74LVC1G02DBVR", "TI", "O2 clocked clear: U124 D = NOR(OC_OK, T_UP) (rev 6; was 1G00 NAND on CLR_N)", "SOT-23-5", 0.06, "est", 0.05, "est", "e", 5),
    ("OC10", "MISC32", "R_T 453k 1 %, R_D 10R, 10k + 47k BL_PERMIT, 4.7k UI_ALLOW pull-down (fail-safe locked), "
     "10k STARVE_CLR pull-up, 100k ENABLE pull-down, 100k T_UP pull-up [if open-drain], 330k 1 % U132 R_ext, 10 x 100 nF "
     "decap; PANEL_RST pull-down 10k -> 4.7k is a value change", "various",
     "O2 / interlock / lock passives", "0402/0603", 0.09, "est", 0.05, "est", "e", 38),
    ("OC11", "U127", "PCA9536DGKR", "TI", "UI_ALLOW (P0) and STARVE_CLR (P1) on the MCU I2C (addr 0x41; power-on all inputs)",
     "VSSOP-8", 0.45, "est", 0.35, "est", "e", 8),
    ("OC12", "U126", "SN74LVC1G10DBVR", "TI", "FORCE = NAND3(SUP_OK, PANEL_RST_out, POLL_ALLOW)", "SOT-23-6", 0.07, "est", 0.06, "est", "e", 6),
    ("OC13", "U132", "SN74LVC1G123DCUR", "TI", "Poll one-shot: A_N = STAT_LD, B = V_SYS, CLR_N = UI_ALLOW, Q = POLL_ALLOW (rev 5)",
     "VSSOP-8", 0.15, "est", 0.10, "est", "e", 8),
    ("OC14", "C98", "GRM31C5C1H104JA01L", "Murata", "U132 C_ext 100 nF C0G 5 %", "1206", 0.2069, "jlc", 0.1552, "jlc", "e", 2),
    ("OC15", "U133", "SN74LVC1G14DBVR", "TI", "U124 CLK = NOT(STAT_LD): clear only at a poll strobe (rev 6)", "SOT-23-5",
     0.06, "est", 0.05, "est", "e", 5),
    ("OC16", "U134", "SN74LVC2G08DCUR", "TI", "Rev 7 dual AND: SUP_AC_OK = SUP_OK AND RUN_ON_AC (FORCE input); T_UPA = T_UP AND "
     "CLR_ARM (U125 input) [stock verify]", "VSSOP-8", 0.10, "est", 0.08, "est", "e", 8),
    ("OC17", "MISC33", "4.7k CLR_ARM pull-down (U127 P2, inhibit default), 10k TRIP_SEEN_CLR pull-up (U127 P3), 3 x 100 nF "
     "decap (U134, U135, U136 rev 8)", "various", "Rev 7/8 passives", "0402", 0.01, "est", 0.006, "est", "e", 10),
]
# U124 OC latch + U131 VBR_LOW_SEEN (1G74); U130 CTRL gate (1G08); U121 BRANCH_ON' AND3 (1G11); U129 Q97 gate OR (1G32);
# U123 byte-2 165; rev 7: U135 TRIP_SEEN (1G74); rev 8: U136 SUPPLY_SEEN (1G74, Q -> U123 SER = status byte 3)
ADD_QTY = {"SN74LVC1G74DCUR": 4, "SN74LVC1G08DBVR": 1, "SN74LVC1G11DBVR": 1, "SN74LVC1G32DBVR": 1, "SN74HC165PWR": 1}
ADD_JOINTS = 32 + 5 + 6 + 5 + 16

def section_cost(S):
    print("## 11. Cost delta (frozen estimator bom_totals.py, variant e)\n")
    bt = CR._load_bt()
    rows = bt.load(os.path.join(HERE, "..", "bom", "bom-v0.csv"))
    base, n0 = CR.allin(bt, rows, "e", bt.SMT_JOINTS_PER_UNIT["e"], bt.THT_JOINTS_PER_UNIT)
    pat = [dict(r) for r in rows]
    found = {r["mpn"] for r in pat}
    assert all(k in found for k in ADD_QTY), [k for k in ADD_QTY if k not in found]
    for r in pat:
        if r["mpn"] in ADD_QTY:
            r["qty"] = str(int(r["qty"]) + ADD_QTY[r["mpn"]])
    tmpl = {k: "" for k in rows[0].keys()}
    joints = ADD_JOINTS
    for line, ref, mpn, mfr, blk, pkg, p10, s10, p100, s100, var, j in NEW:
        r = dict(tmpl)
        q = len(ref.split(","))
        r.update({"line": line, "ref": ref, "qty": str(q), "variant": var, "block": blk, "mfr": mfr, "mpn": mpn,
                  "package": pkg, "dnp": "no", "p10_usd": str(p10), "src10": s10, "p100_usd": str(p100), "src100": s100})
        pat.append(r)
        joints += j
    new, n1 = CR.allin(bt, pat, "e", bt.SMT_JOINTS_PER_UNIT["e"] + joints, bt.THT_JOINTS_PER_UNIT)
    print(f"Added rows: {len(NEW)}; quantity +4 on SN74LVC1G74 (U124 OC latch, U131 VBR_LOW_SEEN, U135 TRIP_SEEN rev 7, U136 SUPPLY_SEEN rev 8), +1 on SN74LVC1G08 "
          f"(U130 TPS61169 CTRL = BL_PWM ∧ BL_EN_out), SN74LVC1G11 (U121 BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅), "
          f"SN74LVC1G32 (U129 Q97 gate = OC_OK ∨ FORCE) and SN74HC165 (U123 status byte 2). BL_EN_out uses the spare "
          f"input of the existing AND3 for BL_PERMIT (0 gates). RILIM is a value change. SMT joints +{joints}; "
          f"unique extended parts {n0} → {n1}.\n")
    print("| Quantity | Baseline (live bom-v0.csv) | With the plan | Δ per unit |\n|---|---|---|---|")
    for q in bt.QTYS:
        print(f"| {q} | {base[q]:.2f} | {new[q]:.2f} | {new[q] - base[q]:+.2f} |")
    S["OCP-COST"] = " / ".join(f"{q}: {new[q] - base[q]:+.2f}" for q in bt.QTYS)
    S["OCP-BASE"] = " / ".join(f"{base[q]:.2f}" for q in bt.QTYS)


if __name__ == "__main__":
    main()
