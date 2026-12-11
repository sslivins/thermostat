"""Gate 2a review-1 F5: option E V_SYS rail budget (LMR38020 buck -> TPS61094 forced-buck bypass -> S31 module).
Stdlib only. Calculations, not measurements. Tags: [DS] datasheet limit, [A] assumption, [C] calculated.

Topology (parts-selection 13.5): buck VBUCK -> TPS61094 VIN; TPS61094 VOUT = V_SYS.
EN as Gate 1; MODE = AC_FAIL OR PF  ->  AC present: EN=1, MODE=0 forced buck (bypass always on, cell charging,
VOUT = VIN, no OSEL-window dependence) [DS SLVSFH6C Table 7-4]; AC lost: MODE=1 auto (boost to OSEL 3.3 V).
Backlight LED driver on VBUCK (cell never feeds it)."""
import math

ABS_MAX = 3.60      # S31-WROOM VDD33 absolute maximum [DS]
P8_MIN = 3.15       # Gate 1 P8 rail minimum
SUP_MAX = 3.137     # TPS389001 trip upper bound (3.10 V setting, VIT +-1 %, 0.1 % divider) [C, Gate 1]
VREF = (0.985, 1.015)   # LMR38020 FB, FPWM, -40..125 C [DS SNVSC40E 6.5]
DIV_TOL = 0.002     # 0.1 % top and bottom, worst ratio error ~ +-0.2 % [C]
R_BYP_TYP = 0.150   # TPS61094 R_DS(on)_BYP typ at VOUT 3.6 V [DS 6.5; no maximum given]
R_BYP_A = 0.225     # [A] 1.5 x typ (no datasheet max); bench Q-E16 measures it
R_TRACE = 0.010     # V, [A] copper + connector drop to the module
C_OUT = 44e-6       # buck output ceramic after DC bias [A] (2 x 47 uF 10 V X7R 1210 at 3.45 V)
F_C = 50e3          # buck crossover [A] (~fsw/10 at 500 kHz)
DI_STEP = 0.34      # A, TX burst step: 0.415 A TX (377 mA x 1.10) minus ~0.075 A idle [C]

# coincident V_SYS load (W) at max: all rail terms except LED (on VBUCK) and CHG (separate below)
CPU, SENS, TPSI, LOGIC, PANEL, RGB, TX = 0.198, 0.033, 0.082, 0.010, 0.247, 0.080, 0.377*3.3*1.10
P_SYS = CPU+SENS+TPSI+LOGIC+PANEL+RGB+TX
I_CHG = 0.050*1.20       # ICHG +20 % [DS ICHG accuracy]
V_CHG = 2.55             # VCHG 2.5 V + 2 % [Gate 1 S23 assumption]
ETA_CHG = 0.85
I_LED, VF_LED, ETA_LED = 0.140, 6.8, 0.85   # Newhaven rev - LED rating, Vf max; TPS61169 eff [A]

def dv_step(di): return di/(2*math.pi*F_C*C_OUT)

def band(vnom):
    vmax_dc = VREF[1]*vnom*(1+DIV_TOL)
    vmin_dc = VREF[0]*vnom*(1-DIV_TOL)
    tr = dv_step(DI_STEP)
    v_sys_hi = vmax_dc + tr                 # light load, bypass drop ~0, load-release overshoot
    i_byp = P_SYS/3.15 + I_CHG*V_CHG/ETA_CHG/3.15
    v_sys_lo = vmin_dc - tr - i_byp*R_BYP_A - R_TRACE
    v_sys_lo_typ = vmin_dc - tr - i_byp*R_BYP_TYP - R_TRACE
    return vmax_dc, vmin_dc, tr, v_sys_hi, v_sys_lo, v_sys_lo_typ, i_byp

if __name__ == "__main__":
    print("## V_SYS band vs buck set point (AC present, forced buck, bypass on)\n")
    print(f"Coincident V_SYS load {P_SYS:.3f} W (TX 21 dBm 100 % + 10 %, panel logic, RGB, TPSI 2 x typ); charge input {I_CHG*V_CHG/ETA_CHG:.3f} W.")
    print(f"Load step {DI_STEP} A into {C_OUT*1e6:.0f} uF at {F_C/1e3:.0f} kHz crossover: +-{dv_step(DI_STEP)*1000:.0f} mV [C, A].\n")
    print("| VBUCK set | VBUCK DC band | V_SYS max (light load + step) | margin to 3.60 V | I_bypass | V_SYS min (R_byp 1.5 x typ) | margin to P8 3.15 V | margin to supervisor max 3.137 V | V_SYS min at R_byp typ |")
    print("|---|---|---|---|---|---|---|---|---|")
    for vn in (3.40, 3.42, 3.45, 3.47, 3.50):
        a, b, tr, hi, lo, lot, ib = band(vn)
        print(f"| {vn:.2f} | {b:.3f}-{a:.3f} | {hi:.3f} | {ABS_MAX-hi:+.3f} | {ib:.3f} A | {lo:.3f} | {lo-P8_MIN:+.3f} | {lo-SUP_MAX:+.3f} | {lot:.3f} |")
    print("\nR_byp that still meets P8 at 3.45 V:", end=" ")
    a, b, tr, hi, lo, lot, ib = band(3.45)
    print(f"{(b - tr - R_TRACE - P8_MIN)/ib*1000:.0f} mohm (typ 150).")

    print("\n## Why auto mode cannot be used with AC present (the Gate 1 / v0.3 arrangement)\n")
    for osel in (3.3, 3.0):
        tmax = osel*1.03   # +2 % PWM, +1 % PFM
        need = tmax + 0.150
        print(f"- OSEL {osel} V: guaranteed bypass needs VIN >= {tmax:.3f} + 0.150 = **{need:.3f} V**; boost output min {osel*0.98:.3f} V vs supervisor max {SUP_MAX} V.")
    print("- OSEL 3.3 V needs VBUCK min >= 3.55 V, i.e. VBUCK max >= 3.66 V: breaks 3.60 V. OSEL 3.0 V puts the hold-up rail (2.94 V) under the supervisor. No OSEL works in auto mode; forced buck with AC present does.")

    print("\n## Buck output current and thermal (LMR38020, 2 A)\n")
    i_sys = P_SYS/3.15
    i_chg = I_CHG*V_CHG/ETA_CHG/3.15
    i_led = I_LED*VF_LED/ETA_LED/3.39
    tot = i_sys + i_chg + i_led
    print(f"- I_VBUCK = V_SYS {i_sys:.3f} + charge {i_chg:.3f} + LED driver {i_led:.3f} = **{tot:.3f} A** (rating 2 A; LS limit min 1.8 A, HS min 2.6 A [DS]).")
    print("- Start-up: TPS61094 ISS is 300 mA typ at VOUT < 0.4 V, >= 500 mA at VOUT 1.8 V, **no maximum** [DS]. The buck limit (ILS >= 1.8 A) bounds it; the S31 asks for >= 0.6 A supply [S31 HW guide]. Start-up droop and hiccup behaviour are a bench item (B-new).")
    for vin in (13.1, 41.5, 46.7):
        pout = tot*3.45
        eff = 0.80 if vin > 30 else 0.85
        loss = pout*(1/eff - 1)
        print(f"- VIN {vin} V: P_out {pout:.2f} W, eta {eff} [A], loss {loss:.2f} W, rise at RthJA 42.9 C/W = {loss*42.9*0.7:.0f} C (70 % of loss in the IC [A])")
    print("- LMR38020**F** (FPWM): fixed frequency at light load; light-load loss not given numerically in SNVSC40E -> bench (adds to steady VA).")

    print("\n## L2 (TPS61094 boost inductor) peak current\n")
    for L in (1.0e-6, 2.2e-6):
        for f in (0.5e6, 1.0e6):
            vt = 1.30; vo = 3.3*0.98
            d = 1 - vt/vo; rip = vt*d/(L*f)
            print(f"- L {L*1e6:.1f} uH, f {f/1e6:.1f} MHz, V_in 1.30 V: ripple {rip:.2f} A; peak = valley max 2.6 + ripple = **{2.6+rip:.2f} A**")
    print("- XGL4020-222MEC: Isat 4.4 A, DCR 21.5 mohm (TI SLVSFH6C Table 8-2): worst peak 3.31 A (0.5 MHz) leaves 25 % margin. The 1 uH placeholder reaches 4.15 A, under the 1 uH XGL4020-102 Isat only if that part is checked; **L2 = 2.2 uH XGL4020-222MEC** (TI-listed value).")
