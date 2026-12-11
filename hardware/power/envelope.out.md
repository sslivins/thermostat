## Rail terms

| Term | W | Tag | Source |
|---|---|---|---|
| CPU | 0.198 | E | Gate 1 power-arch 2.2 (S31 same class, parts-selection 3.9.2) |
| SENS | 0.033 | E | Gate 1 |
| TPSI | 0.082 | E | Gate 1 (2 x typ) |
| LOGIC | 0.010 | E | Gate 1 |
| PANEL | 0.247 | B | NHD IDD 59 mA max x 3.3 V + CTP 0.052 W |
| RGB | 0.080 | E | estimate, RGB stream from PSRAM |
| CHG | 0.176 | B | ICHG 50 mA +20 % (SLVSFH6C ICHG_ACY) x VCHG 2.5 V / 0.85 |
| TX | 1.369 | E | S31 11b 21 dBm 377 mA typ (v0.6 Table 5-5, 25 C, 3.3 V) + 10 % allowance |
| LED | 1.120 | B | 140 mA rated x Vf max 6.8 V (NHD rev -) / 0.85 driver |

Envelope rail power (all terms at max) = **3.315 W**.

## Steady (no-return) VA, 200 ms and 10 s return windows; low-line bus

Corners: steady = worst of 24/30 VAC, 50/60 Hz, C +-20 %, R_S +-5 %, eta 0.80, 0.5 ohm source. Return = C_bulk from 0 V at 30 VAC, worst of 50/60 Hz and C -20/+20 %, R_S -5 %, window from the first sample. Low line = 17.5 VAC, C -20 %, R_S +5 %, 5 ohm source, worst of 50/60 Hz.

| State | Rail W | C_bulk | Steady VA | Return VA 200 ms | Return VA 10 s | V_bus min at 17.5 VAC | Terminal peak at 17.5 VAC (rms-equiv) | Lowest VAC for V_bus >= 13.91 V (PF max) | ... for >= 14.4 V (P1(g)) |
|---|---|---|---|---|---|---|---|---|---|
| ENV: all max (LED 140 mA, TX 21 dBm, charging) | 3.315 | 330 | 6.87 | 13.91 | 7.07 | 6.73 | 14.34 | 19.6 | 19.9 |
| ENV: all max (LED 140 mA, TX 21 dBm, charging) | 3.315 | 560 | 6.86 | 17.67 | 7.24 | 9.48 | 14.50 | 19.1 | 19.3 |
| TX_CAP 18 (300 mA) | 3.035 | 330 | 6.34 | 13.59 | 6.56 | 9.87 | 14.97 | 19.1 | 19.3 |
| TX_CAP 18 (300 mA) | 3.035 | 560 | 6.33 | 17.39 | 6.73 | 11.34 | 14.91 | 18.6 | 18.8 |
| TX_CAP 15 (265 mA) | 2.908 | 330 | 6.10 | 13.45 | 6.33 | 10.65 | 15.11 | 18.9 | 19.1 |
| TX_CAP 15 (265 mA) | 2.908 | 560 | 6.09 | 17.26 | 6.51 | 11.99 | 15.05 | 18.3 | 18.6 |
| charge paused | 3.139 | 330 | 6.53 | 13.71 | 6.75 | 9.12 | 14.83 | 19.3 | 19.5 |
| charge paused | 3.139 | 560 | 6.53 | 17.49 | 6.92 | 10.75 | 14.78 | 18.8 | 19.0 |
| TX_CAP 15 + charge paused | 2.732 | 330 | 5.76 | 13.26 | 6.00 | 11.60 | 15.29 | 18.5 | 18.8 |
| TX_CAP 15 + charge paused | 2.732 | 560 | 5.76 | 17.09 | 6.19 | 12.79 | 15.23 | 18.0 | 18.2 |
| TX_CAP 15 + charge paused + backlight off (screen dark) | 1.612 | 330 | 3.61 | 12.19 | 3.97 | 16.26 | 16.15 | 17.5 | 17.5 |
| TX_CAP 15 + charge paused + backlight off (screen dark) | 1.612 | 560 | 3.61 | 16.12 | 4.24 | 16.89 | 16.11 | 17.5 | 17.5 |
| [cond.] LED 70.6 mA (needs through-cover evidence) | 2.759 | 330 | 5.81 | 13.29 | 6.05 | 11.46 | 15.26 | 18.6 | 18.8 |
| [cond.] LED 70.6 mA (needs through-cover evidence) | 2.759 | 560 | 5.81 | 17.12 | 6.24 | 12.67 | 15.20 | 18.1 | 18.3 |
| [cond.] TX15 + paused + LED 70.6 mA | 2.177 | 330 | 4.70 | 12.70 | 4.99 | 14.07 | 15.75 | 17.5 | 17.7 |
| [cond.] TX15 + paused + LED 70.6 mA | 2.177 | 560 | 4.70 | 16.58 | 5.21 | 14.96 | 15.69 | 17.5 | 17.5 |
| Gate 1 calibration load | 1.946 | 330 | 4.26 | 12.48 | 4.57 | 14.99 | 15.91 | 17.5 | 17.5 |
| Gate 1 calibration load | 1.946 | 560 | 4.26 | 16.39 | 4.81 | 15.77 | 15.87 | 17.5 | 17.5 |
