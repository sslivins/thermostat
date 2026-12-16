# simplify.py output (issue #17)

Calculation only, not measured. Guaranteed = minimum over 17.5/24/30/33 VAC, R_src 0.5/2.0 ohm, C_bulk x0.8/x1.2, buck eta 0.80. Nominal = 24 VAC, 2.0 ohm, C nominal, eta 0.85. Fuse 0.84 ohm, diode 0.4 V + 0.12 ohm, P_aux 5 mW, 60 Hz, dt 20 us.

## A. Rail power available at 2.0 VA and 3.25 VA

| Front end | C_bulk | Rail W at 2.0 VA, guaranteed (corner) | at 2.0 VA, nominal | Rail W at 3.25 VA, guaranteed (corner) | at 3.25 VA, nominal |
|---|---|---|---|---|---|
| bridge, no series R | 100 uF | 0.604 (33.0 VAC, 0.5 ohm, C x1.2) | 0.816 | 1.094 (33.0 VAC, 0.5 ohm, C x1.2) | 1.456 |
| bridge, no series R | 220 uF | 0.593 (33.0 VAC, 0.5 ohm, C x1.2) | 0.802 | 1.063 (33.0 VAC, 0.5 ohm, C x1.2) | 1.427 |
| bridge + 4.7 ohm | 100 uF | 0.767 (33.0 VAC, 0.5 ohm, C x1.2) | 0.937 | 1.360 (33.0 VAC, 0.5 ohm, C x1.2) | 1.635 |
| bridge + 4.7 ohm | 220 uF | 0.766 (33.0 VAC, 0.5 ohm, C x1.2) | 0.935 | 1.356 (33.0 VAC, 0.5 ohm, C x1.2) | 1.635 |
| bridge + 10 ohm | 100 uF | 0.850 (33.0 VAC, 0.5 ohm, C x1.2) | 1.006 | 1.491 (33.0 VAC, 0.5 ohm, C x1.2) | 1.723 |
| bridge + 10 ohm | 220 uF | 0.850 (33.0 VAC, 0.5 ohm, C x0.8) | 1.006 | 1.491 (33.0 VAC, 0.5 ohm, C x0.8) | 1.730 |
| half wave (GND = C), no series R | 100 uF | 0.458 (33.0 VAC, 0.5 ohm, C x1.2) | 0.617 | 0.830 (33.0 VAC, 0.5 ohm, C x1.2) | 1.088 |
| half wave (GND = C), no series R | 220 uF | 0.445 (33.0 VAC, 0.5 ohm, C x1.2) | 0.605 | 0.798 (33.0 VAC, 0.5 ohm, C x1.2) | 1.070 |

## B. What the line alone gives the screen (no UI store)

Loads [C]: awake without backlight 0.679 W, with worst TX bursts 0.855 W, idle dark 0.25 W [E]; backlight 2.339 W per 1000 cd/m2 at the rail. Firmware VA^2 average, tau 30 s. Burst = screen at the 3.25 VA ceiling until the average reaches 2.0 VA, starting from a settled idle average.

| Front end | C_bulk | Case | Sustained cd/m2 at 2.0 VA | Burst cd/m2 at 3.25 VA (rest) | Burst at 3.25 VA, worst TX | Burst length from idle, s | VA idle |
|---|---|---|---|---|---|---|---|
| bridge, no series R | 100 uF | guaranteed | -32 | 177 | 102 | 11.5 | 0.97 |
| bridge, no series R | 100 uF | nominal | 59 | 332 | 257 | 12.6 | 0.75 |
| bridge, no series R | 220 uF | guaranteed | -37 | 164 | 89 | 11.4 | 0.98 |
| bridge, no series R | 220 uF | nominal | 53 | 320 | 245 | 12.6 | 0.76 |
| bridge + 4.7 ohm | 100 uF | guaranteed | 38 | 291 | 216 | 12.5 | 0.78 |
| bridge + 4.7 ohm | 100 uF | nominal | 110 | 409 | 333 | 13.0 | 0.65 |
| bridge + 4.7 ohm | 220 uF | guaranteed | 37 | 290 | 214 | 12.5 | 0.78 |
| bridge + 4.7 ohm | 220 uF | nominal | 110 | 409 | 334 | 13.0 | 0.66 |
| bridge + 10 ohm | 100 uF | guaranteed | 73 | 347 | 272 | 12.8 | 0.71 |
| bridge + 10 ohm | 100 uF | nominal | 140 | 446 | 371 | 13.2 | 0.61 |
| bridge + 10 ohm | 220 uF | guaranteed | 73 | 347 | 272 | 12.8 | 0.71 |
| bridge + 10 ohm | 220 uF | nominal | 140 | 449 | 374 | 13.2 | 0.61 |
| half wave (GND = C), no series R | 100 uF | guaranteed | -95 | 65 | -11 | 9.7 | 1.22 |
| half wave (GND = C), no series R | 100 uF | nominal | -27 | 175 | 100 | 11.6 | 0.94 |
| half wave (GND = C), no series R | 220 uF | guaranteed | -100 | 51 | -24 | 9.5 | 1.24 |
| half wave (GND = C), no series R | 220 uF | nominal | -32 | 167 | 92 | 11.6 | 0.96 |

## C. VA of each operating state (bridge + 10 ohm, 220 uF, the proposed front end)

Max long-run share = fraction of time the state can be held, alternating with idle dark, under the 2.0 VA VA^2 average: d = (4 - VA_idle^2) / (VA^2 - VA_idle^2), worst corner.

| State | Rail W | VA nominal | VA worst corner | Max long-run share (worst) |
|---|---|---|---|---|
| idle, screen dark | 0.250 | 0.61 | 0.71 | 100 % |
| awake, backlight off | 0.679 | 1.42 | 1.65 | 100 % |
| awake + 40 cd/m2 | 0.773 | 1.59 | 1.84 | 100 % |
| awake + 100 cd/m2 | 0.913 | 1.84 | 2.13 | 87 % |
| awake + 150 cd/m2 | 1.030 | 2.04 | 2.36 | 69 % |
| awake + 250 cd/m2 | 1.264 | 2.45 | 2.81 | 47 % |
| awake + 250 cd/m2 + worst TX | 1.440 | 2.75 | 3.15 | 37 % |
| awake + 270 cd/m2 + worst TX (proposed LED hardware cap) | 1.486 | 2.83 | 3.24 | 35 % |

## D. First second (inrush) and the first 200 ms

Switch-on at the crest, 33 VAC, R_src 0.5 ohm, C x1.2, buck runs above 6 V at awake + 250 cd/m2, eta 0.80. VA uses 33 VAC x I_rms (upper bound on the terminal voltage).

| Front end | C_bulk | Peak A | VA over first 1 s | VA over first 200 ms |
|---|---|---|---|---|
| bridge, no series R | 100 uF | 29.03 | 10.25 | 21.72 |
| bridge, no series R | 220 uF | 29.03 | 14.37 | 31.24 |
| bridge + 4.7 ohm | 100 uF | 7.30 | 5.55 | 10.80 |
| bridge + 4.7 ohm | 220 uF | 7.30 | 7.32 | 15.17 |
| bridge + 10 ohm | 100 uF | 3.96 | 4.39 | 8.03 |
| bridge + 10 ohm | 220 uF | 3.96 | 5.60 | 11.18 |

## E. Last gasp from the bulk capacitor alone (no hold-up cell)

Energy from the loaded crest (Vpk - 2 VF - 1 V ripple) down to the buck's 6 V floor, at a 0.40 W rail (backlight off at AC-fail detect, MCU and radio awake), eta 0.80, C x0.8.

| C_bulk | 17.5 VAC: J / ms | 24 VAC: J / ms |
|---|---|---|
| 100 uF | 0.020 / 39 | 0.040 / 79 |
| 220 uF | 0.043 / 85 | 0.088 / 174 |
| 330 uF | 0.065 / 128 | 0.132 / 261 |

## F. 50 Hz check (bridge + 10 ohm, 220 uF)

Guaranteed rail W at 2.0 VA: 0.850; at 3.25 VA: 1.491

## G. UI store options on top of the guaranteed 2.0 VA line (bridge + 10 ohm, 220 uF)

- EDLC 60 F 2.7 V (Eaton HV1840-2R7606-R, the #6 part): usable at the rail 138 J (charged to 2.6 V, used to 1.0 V, path eta 0.8).
  - 150 cd/m2, guaranteed line: store supplies 180 mW, lasts 12.8 min from full
  - 150 cd/m2, nominal line: store supplies 24 mW, lasts 97.3 min from full
  - 200 cd/m2, guaranteed line: store supplies 297 mW, lasts 7.8 min from full
  - 200 cd/m2, nominal line: store supplies 141 mW, lasts 16.4 min from full
  - 250 cd/m2, guaranteed line: store supplies 414 mW, lasts 5.6 min from full
  - 250 cd/m2, nominal line: store supplies 258 mW, lasts 8.9 min from full
- EDLC 25 F 2.7 V: usable at the rail 58 J (charged to 2.6 V, used to 1.0 V, path eta 0.8).
  - 150 cd/m2, guaranteed line: store supplies 180 mW, lasts 5.3 min from full
  - 150 cd/m2, nominal line: store supplies 24 mW, lasts 40.5 min from full
  - 200 cd/m2, guaranteed line: store supplies 297 mW, lasts 3.2 min from full
  - 200 cd/m2, nominal line: store supplies 141 mW, lasts 6.8 min from full
  - 250 cd/m2, guaranteed line: store supplies 414 mW, lasts 2.3 min from full
  - 250 cd/m2, nominal line: store supplies 258 mW, lasts 3.7 min from full
- EDLC 10 F 2.7 V: usable at the rail 23 J (charged to 2.6 V, used to 1.0 V, path eta 0.8).
  - 150 cd/m2, guaranteed line: store supplies 180 mW, lasts 2.1 min from full
  - 150 cd/m2, nominal line: store supplies 24 mW, lasts 16.2 min from full
  - 200 cd/m2, guaranteed line: store supplies 297 mW, lasts 1.3 min from full
  - 200 cd/m2, nominal line: store supplies 141 mW, lasts 2.7 min from full
  - 250 cd/m2, guaranteed line: store supplies 414 mW, lasts 0.9 min from full
  - 250 cd/m2, nominal line: store supplies 258 mW, lasts 1.5 min from full

## H. Internal fault draw bounded only by the buck current limit (bridge + 10 ohm, 220 uF)

Soft fault on the 3.45 V rail that holds the buck at its average current limit [S]: LM5164 valley max 1.40 A / peak max 1.75 A (SNVSAU4D 5.5) -> about 1.6 A, 5.5 W; LM5169 valley max 0.775 A / peak max 0.94 A (SNVSBS7B 6.5) -> about 0.86 A, 3.0 W. eta 0.80. Fuse: Schurter FST T 0.25 A. A hard short of the rail draws less (V_out falls).

| Buck | Line corner | VA | I_rms A (x In) | P in 10 ohm W |
|---|---|---|---|---|
| LM5164 | 17.5 VAC, 2.0 ohm | 12.9 | 0.813 (3.3x) | 6.61 |
| LM5164 | 24.0 VAC, 2.0 ohm | 11.3 | 0.488 (2.0x) | 2.38 |
| LM5164 | 33.0 VAC, 0.5 ohm | 10.7 | 0.325 (1.3x) | 1.06 |
| LM5169 | 17.5 VAC, 2.0 ohm | 6.3 | 0.377 (1.5x) | 1.42 |
| LM5169 | 24.0 VAC, 2.0 ohm | 5.8 | 0.245 (1.0x) | 0.60 |
| LM5169 | 33.0 VAC, 0.5 ohm | 6.1 | 0.184 (0.7x) | 0.34 |

Bulk capacitor or bridge short (ahead of the buck), 24 VAC, 2 ohm source: I = 1.83 A rms, 7.3x In, 34 W in the 10 ohm resistor until the fuse opens.

