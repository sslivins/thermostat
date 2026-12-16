# simplify.py output (issue #17, round 2)

Calculation only, not measured. Steady-state corners: 24 and 33 VAC x 50/60 Hz x R_src 0.5/2.0 ohm x C_bulk 330 uF x0.8/x1.2 x bridge drop MB2S max / low-drop 0.35 V [E] x fuse R 0.5/0.84 ohm; R_S 8.2 ohm -5 %; buck eta 0.75 [E floor]; EN on/off 15.0/14.0 V; dt 20 us.

## A. Backlight hardware cap (finding 1)

Max non-LED rail load 0.903 W = awake with worst TX averaged 0.855 W [C] + 3 x TPSI3050 VDDP 48 mW. LED rail power = I_LED x 6.8 V / 0.78.

- Largest LED current with worst VA <= 3.25: 48.8 mA.
- R_SET >= 220 mV / (48.8 mA x 0.99) = 4.557 ohm -> E96 1 % 4.64 ohm.
- I_LED: max 47.9 mA (220 mV, R -1 %), nominal 44.0 mA, min 40.1 mA (188 mV, R +1 %).
- Full backlight + max non-LED load = 1.321 W rail -> worst steady VA 3.234 (33 VAC 60 Hz, R_src 0.5, fuse 0.5, C x0.8, MB2S max).
- Guaranteed luminance 170 cd/m2 (min panel, min current); typical 267 cd/m2. Shortfall vs 250 cd/m2 guaranteed: 32 %.

| Line | Hz | Worst VA at full backlight + max load |
|---|---|---|
| 24 VAC | 50 | 3.038 |
| 24 VAC | 60 | 3.038 |
| 33 VAC | 50 | 3.233 |
| 33 VAC | 60 | 3.234 |

## B. No UI store (U0): what the line gives the screen, with TX (finding 2)

Rail power at 2.0 VA: guaranteed 0.754 W (33 VAC 60 Hz, R_src 0.5, fuse 0.5, C x0.8, MB2S max); nominal 0.962 W (24 VAC 60 Hz, 2 ohm, typ fuse, eta 0.85).

| Case | Sustained cd/m2 at 2.0 VA, no TX | with worst TX averaged |
|---|---|---|
| guaranteed (worst corner, min panel) | 13 | 0 |
| nominal (typ panel, LED 6.2 V, eta_bl 0.85) | 196 | 49 |

Burst = backlight at the hardware cap from a settled idle-dark average until the firmware VA^2 average (tau 30 s) reaches 2.0 VA. Idle dark 0.25 W [E].

| Case | VA idle | VA at cap | Burst from idle, s |
|---|---|---|---|
| worst corner, with TX | 0.79 | 3.23 | 12.6 |
| worst corner, no TX | 0.79 | 2.86 | 17.8 |
| nominal, no TX | 0.63 | 2.16 | 56.6 |

## C. Packaged bridge vs 4 x STPS3150U (finding 8)

| Bridge | Rail W at 2.0 VA, guaranteed | Rail W at 3.25 VA, guaranteed |
|---|---|---|
| 4 x STPS3150U (VF max) | 0.748 | 1.319 |
| MB2S class (VF 1.0 V at 0.4 A max + [E] slope) | 0.754 | 1.328 |

At the 3.25 VA cap the packaged bridge leaves -0.009 W less rail power, about -4 cd/m2 of guaranteed backlight (negative = more: the extra drop acts as series R).

| Bridge | 17.5 VAC full load: bulk valley V (EN stop 14 V) | 24 VAC soft fault: bridge loss W, rise at RthJA 85 C/W (MB2S [S]) |
|---|---|---|
| STPS3150U max | 16.8 | 0.47 W, +40 C |
| MB2S max | 16.3 | 0.73 W, +62 C |

## D. Switch-on (inrush) and fuse I2t

Switch-on at the crest, 33 VAC 60 Hz, R_src 0.5 ohm, fuse 0.5 ohm, R_S -5 %, C x1.2, low-drop diodes. Buck starts at the EN threshold with full backlight + max load.

- Peak 5.20 A; I2t in the first 20 ms 0.0404 A2s = 17 % of the fuse melting I2t 0.238 A2s [C].
- VA over first 200 ms 15.32; over first 1 s 7.42 (33 VAC x I_rms, upper bound).
- STPS3150U and MB2S surge ratings (IFSM 35 A for MB2S [S]) are far above the peak.

## E. AC loss: how long the rail holds (bulk only, H0)

From the loaded valley to the EN stop 14.0 V, C x0.8, eta 0.75.

| Line | Load | Valley V | Hold, ms |
|---|---|---|---|
| 17.5 VAC, 2 ohm, fuse max | full backlight + max | 16.2 | 5 |
| 17.5 VAC, 2 ohm, fuse max | awake, backlight off | 18.9 | 22 |
| 24 VAC, 2 ohm, fuse max | full backlight + max | 26.8 | 39 |
| 24 VAC, 2 ohm, fuse max | awake, backlight off | 28.8 | 86 |

The rows above are examples. Bounds (round 3, review 7757144486 item 7):

- Lower bound (guaranteed-operation line 17.5 VAC, full load, C x0.8, eta 0.75): 5 ms.
- Upper bound: bulk charged to the 33 VAC + 10 % crest 51.3 V with no bridge drop, C x1.2, eta 1.0, rail load 0.25 W idle [E] + 0.005 W aux: 0.483 J / 0.255 W = **1.89 s**.
- General form: t_hold <= 0.483 J / P_rail; a lower idle load gives a longer hold.

## F. LM5164 rail design vs the TX peak (finding 3)

- Vout nominal 3.386 V; static band 3.290-3.482 V (VREF +/-1.5 %, 1 % divider); f_sw 295 kHz.

| Vin V | t_on ns | ripple dI_L A | FB ripple mV |
|---|---|---|---|
| 15 | 765 | 0.269 | 18.0 |
| 22 | 522 | 0.294 | 19.6 |
| 33 | 348 | 0.312 | 20.8 |
| 45 | 255 | 0.322 | 21.4 |
| 69.2 | 166 | 0.331 | 22.1 |

- t_on at 100 V 115 ns > 50 ns min [S]; CA >= 1.05 nF (3.3 nF used); FB ripple >= 12 mV at min Vin holds.
- DC offset from ripple ~ 31 mV at the output -> band 3.290-3.513 V.
- Peak load: 221 mA awake + 377 mA TX + 127 mA backlight at cap = 0.725 A. LM5169 (0.65 A rated, peak limit min 0.71 A) fails; LM5164 deliverable >= valley min 0.95 + dI_L/2 = 1.08 A (50 % margin). LM5164 uses a valley limit, no hiccup [S].
- TX step 0 -> 0.377 A: droop ~ 36 mV (one period of charge / 36 uF), release overshoot ~ 19 mV; inductor slew at 15 V in 0.35 A/us.
- Dynamic band 3.254-3.532 V vs S31 module 3.0-3.6 V [S].
- Inductor Isat must exceed peak limit max 1.75 A: specify >= 2.0 A.

## G. Fuse / R_S coordination through clearing (finding 6)

Soft rail fault holding the LM5164 at its current limit: (valley max 1.4 A + dI_L/2) x 3.45 V = 5.40 W rail, eta 0.75. Gates: IEC 60127-2 sheet 3 [C]. R_S limits [C]: P40 5 W continuous; 50 W for 5 s (250 J); UL 1412 fusing type opens ~45 W in 3-22 s, 120 W in 0.5-7 s.

| Fault | Line corner | I_rms A | x In | Fuse | P in R_S W | Energy in R_S to max clear |
|---|---|---|---|---|---|---|
| rail soft fault | 17.5 VAC, 2 ohm, fuse 5.2 | 0.264 | 1.06 | < 1.5 In: does not clear (holds >= 60 min) | 0.60 | continuous |
| rail soft fault | 24 VAC, 2 ohm, fuse 5.2 | 0.535 | 2.14 | >= 2.1 In: clears <= 120 s | 2.46 | 295 J |
| rail soft fault | 24 VAC, 0.5 ohm, fuse 0.5 | 0.502 | 2.01 | 1.5-2.1 In: not guaranteed to clear (may run indefinitely) | 1.97 | continuous |
| rail soft fault | 33 VAC, 0.5 ohm, fuse 0.5 | 0.350 | 1.40 | < 1.5 In: does not clear (holds >= 60 min) | 0.95 | continuous |
| rail soft fault | 33 VAC, 2 ohm, fuse 5.2 | 0.352 | 1.41 | < 1.5 In: does not clear (holds >= 60 min) | 1.06 | continuous |
| bulk/bridge short | 17.5 VAC, 2 ohm, fuse 5.2 | 0.954 | 3.82 | >= 2.75 In: clears <= 10 s | 7.84 | 78 J |
| bulk/bridge short | 33 VAC, 0.5 ohm, fuse 0.5 | 3.281 | 13.12 | >= 10.0 In: clears <= 0.3 s | 83.86 | 25 J |

Line VA while a soft fault persists: 17.5 VAC, 2 ohm, fuse 5.2: 4.5 VA, 24 VAC, 2 ohm, fuse 5.2: 12.3 VA, 24 VAC, 0.5 ohm, fuse 0.5: 12.0 VA, 33 VAC, 0.5 ohm, fuse 0.5: 11.5 VA, 33 VAC, 2 ohm, fuse 5.2: 11.4 VA.

