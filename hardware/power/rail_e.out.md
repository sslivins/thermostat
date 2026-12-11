## V_SYS band vs buck set point (AC present, forced buck, bypass on)

Coincident V_SYS load 2.019 W (TX 21 dBm 100 % + 10 %, panel logic, RGB, TPSI 2 x typ); charge input 0.180 W.
Load step 0.34 A into 44 uF at 50 kHz crossover: +-25 mV [C, A].

| VBUCK set | VBUCK DC band | V_SYS max (light load + step) | margin to 3.60 V | I_bypass | V_SYS min (R_byp 1.5 x typ) | margin to P8 3.15 V | margin to supervisor max 3.137 V | V_SYS min at R_byp typ |
|---|---|---|---|---|---|---|---|---|
| 3.40 | 3.342-3.458 | 3.482 | +0.118 | 0.698 A | 3.151 | +0.001 | +0.014 | 3.203 |
| 3.42 | 3.362-3.478 | 3.503 | +0.097 | 0.698 A | 3.170 | +0.020 | +0.033 | 3.223 |
| 3.45 | 3.391-3.509 | 3.533 | +0.067 | 0.698 A | 3.200 | +0.050 | +0.063 | 3.252 |
| 3.47 | 3.411-3.529 | 3.554 | +0.046 | 0.698 A | 3.219 | +0.069 | +0.082 | 3.272 |
| 3.50 | 3.441-3.560 | 3.584 | +0.016 | 0.698 A | 3.249 | +0.099 | +0.112 | 3.301 |

R_byp that still meets P8 at 3.45 V: 296 mohm (typ 150).

## Why auto mode cannot be used with AC present (the Gate 1 / v0.3 arrangement)

- OSEL 3.3 V: guaranteed bypass needs VIN >= 3.399 + 0.150 = **3.549 V**; boost output min 3.234 V vs supervisor max 3.137 V.
- OSEL 3.0 V: guaranteed bypass needs VIN >= 3.090 + 0.150 = **3.240 V**; boost output min 2.940 V vs supervisor max 3.137 V.
- OSEL 3.3 V needs VBUCK min >= 3.55 V, i.e. VBUCK max >= 3.66 V: breaks 3.60 V. OSEL 3.0 V puts the hold-up rail (2.94 V) under the supervisor. No OSEL works in auto mode; forced buck with AC present does.

## Buck output current and thermal (LMR38020, 2 A)

- I_VBUCK = V_SYS 0.641 + charge 0.057 + LED driver 0.330 = **1.028 A** (rating 2 A; LS limit min 1.8 A, HS min 2.6 A [DS]).
- Start-up: TPS61094 ISS is 300 mA typ at VOUT < 0.4 V, >= 500 mA at VOUT 1.8 V, **no maximum** [DS]. The buck limit (ILS >= 1.8 A) bounds it; the S31 asks for >= 0.6 A supply [S31 HW guide]. Start-up droop and hiccup behaviour are a bench item (B-new).
- VIN 13.1 V: P_out 3.55 W, eta 0.85 [A], loss 0.63 W, rise at RthJA 42.9 C/W = 19 C (70 % of loss in the IC [A])
- VIN 41.5 V: P_out 3.55 W, eta 0.8 [A], loss 0.89 W, rise at RthJA 42.9 C/W = 27 C (70 % of loss in the IC [A])
- VIN 46.7 V: P_out 3.55 W, eta 0.8 [A], loss 0.89 W, rise at RthJA 42.9 C/W = 27 C (70 % of loss in the IC [A])
- LMR38020**F** (FPWM): fixed frequency at light load; light-load loss not given numerically in SNVSC40E -> bench (adds to steady VA).

## L2 (TPS61094 boost inductor) peak current

- L 1.0 uH, f 0.5 MHz, V_in 1.30 V: ripple 1.55 A; peak = valley max 2.6 + ripple = **4.15 A**
- L 1.0 uH, f 1.0 MHz, V_in 1.30 V: ripple 0.78 A; peak = valley max 2.6 + ripple = **3.38 A**
- L 2.2 uH, f 0.5 MHz, V_in 1.30 V: ripple 0.71 A; peak = valley max 2.6 + ripple = **3.31 A**
- L 2.2 uH, f 1.0 MHz, V_in 1.30 V: ripple 0.35 A; peak = valley max 2.6 + ripple = **2.95 A**
- XGL4020-222MEC: Isat 4.4 A, DCR 21.5 mohm (TI SLVSFH6C Table 8-2): worst peak 3.31 A (0.5 MHz) leaves 25 % margin. The 1 uH placeholder reaches 4.15 A, under the 1 uH XGL4020-102 Isat only if that part is checked; **L2 = 2.2 uH XGL4020-222MEC** (TI-listed value).
