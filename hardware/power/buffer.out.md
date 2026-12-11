# Issue #6 line cap and UI buffer, calculation output (buffer.py)

Model: envelope.run, steps/cycle 500, C_bulk 330 uF +-20 %, R_S 8.2 ohm +-5 %, 60 Hz only (v0.2; 50 Hz unsupported), eta 0.8. 17.5 VAC with a 5 ohm source; 20-33 VAC with 0.5 ohm. VA = Vrms x Irms, steady state. Calculations, not measurements. Tags: [B] bounded by a datasheet limit or set point, [E] estimate.

## 1. Worst steady VA versus rail power (buck output W)

| Rail W | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst |
|---|---|---|---|---|---|---|---|
| 0.40 | 0.91 | 0.98 | 1.03 | 1.05 | 1.09 | 1.12 | 1.12 |
| 0.60 | 1.30 | 1.40 | 1.46 | 1.49 | 1.54 | 1.58 | 1.58 |
| 0.80 | 1.69 | 1.80 | 1.87 | 1.91 | 1.97 | 2.02 | 2.02 |
| 1.00 | 2.09 | 2.20 | 2.27 | 2.32 | 2.38 | 2.44 | 2.44 |
| 1.20 | 2.49 | 2.59 | 2.66 | 2.71 | 2.79 | 2.85 | 2.85 |
| 1.40 | 2.89 | 2.97 | 3.05 | 3.11 | 3.19 | 3.26 | 3.26 |
| 1.60 | 3.32 | 3.36 | 3.44 | 3.50 | 3.59 | 3.66 | 3.66 |

## 2. Rail power allowed by each cap

| Cap | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Allowed rail W (min) |
|---|---|---|---|---|---|---|---|
| 3.0 VA | 1.451 | 1.413 | 1.373 | 1.345 | 1.304 | 1.271 | **1.271** |
| 2.5 VA | 1.207 | 1.156 | 1.117 | 1.092 | 1.057 | 1.029 | **1.029** |
| 2.0 VA | 0.956 | 0.900 | 0.866 | 0.845 | 0.815 | 0.793 | **0.793** |

**TX reserve (v0.2, Q-B2).** The throttle cannot starve the rest of the board, so sustained Wi-Fi TX above the line share adds to the line draw. The set point keeps a reserve for a sustained TX airtime of D = 5 % (any window >= 200 ms) at 21 dBm: P_set = (P_allowed - D x P_burst) / (1 - D), P_burst = REST awake with continuous TX = 2.021 W [E: average-power approximation of the bursty line current].

| Cap | Allowed rail W | Set-point rail W after the TX reserve |
|---|---|---|
| 3.0 VA | 1.271 | **1.232** |
| 2.5 VA | 1.029 | **0.976** |
| 2.0 VA | 0.793 | **0.728** |

## 3. Throttle set point (total VBUCK current)

Error budget, worst-case linear sum:

- R_TOT 0.5 %: 0.50 %
- INA186A3 gain error 1 % max [SBOS318B 7.5]: 1.00 %
- INA186 VOS 50 uV max / (I_CAP x R_TOT) [SBOS318B 7.5]: per cap, below
- REF3125 0.2 % [parts-selection 8]: 0.20 %
- set-point divider 2 x 0.1 %: 0.20 %
- OPA388 VOS 5 uV max, negligible [SBOS777D]: 0.00 %

| Cap | I_CAP max A (= P / VBUCK_max) | nominal A | min A | total error | Guaranteed line W (I_min x VBUCK_min) | R_TOT sense mV at nominal | INA186A3 out V |
|---|---|---|---|---|---|---|---|
| 3.0 VA | 0.3510 | 0.3421 | 0.3332 | ±2.61 % | 1.130 | 6.84 | 0.684 |
| 2.5 VA | 0.2782 | 0.2707 | 0.2631 | ±2.80 % | 0.892 | 5.41 | 0.541 |
| 2.0 VA | 0.2075 | 0.2012 | 0.1950 | ±3.10 % | 0.661 | 4.02 | 0.402 |

TPS2553 backstop at the 3.0 VA cap: largest branch need in normal operation = I_CAP_max - 0.5 x dark rest current = 0.300 A [E: rest floor taken as 50 % of the estimate]. RILIM **76.8 k** (E96, 1 %): I_OS 303 / 345 / 392 mA (min/nom/max, SLVS841G eq. 1-3). Single fault (throttle FET shorted or loop open): branch <= 0.392 A.

## 4. Loads (W)

| Term | W | Tag | Source |
|---|---|---|---|
| CPU | 0.1980 | E | Gate 1 power-arch 2.2 (S31 same class, parts-selection 3.9.2) |
| SENS | 0.0330 | E | Gate 1 |
| TPSI | 0.0820 | E | Gate 1 |
| LOGIC | 0.0100 | E | Gate 1 |
| PIR | 0.0000 | B | EKMB1303111K 6 uA standby, always on (Panasonic model page, 2026-12-11) |
| DARKPN | 0.0050 | E | panel sleep-in + CTP monitor mode; datasheet figures not retrieved |
| BUFIQ | 0.0020 | E | INA186 + OPA388 + 2 x TLV7011 + BQ25173/TPS61021A quiescent, order of magnitude |
| TXAVG | 0.0274 | E | 2 % TX duty at 21 dBm; occupancy reports batched with HA updates |
| PANEL | 0.2470 | B | NHD IDD 59 mA max x 3.3 V + CTP 0.052 W |
| RGB | 0.0800 | E | estimate, RGB stream from PSRAM |
| HOLDCHG | 0.1760 | B | U2 hold-up recharge, only after an outage or at boot |
| LED at floor 78 mA (driver input at V_BR) | 0.639 | E | 78 mA x 6.8 V / 0.83 |
| LED at L_min 21 mA (driver input at V_BR) | 0.172 | E | 21 mA x 6.8 V / 0.83 |
| LED at max 140 mA (driver input at V_BR) | 1.147 | E | 140 mA x 6.8 V / 0.83 |

- Rest of board, dark: **0.357 W**; awake (panel + RGB): **0.679 W**; awake + hold-up recharge: **0.855 W**.
- 3.0 VA: REST_MAX 0.855 W vs guaranteed line 1.130 W -> cap holds with the branch fully throttled (margin +0.274 W).
- 2.5 VA: REST_MAX 0.855 W vs guaranteed line 0.892 W -> cap holds with the branch fully throttled (margin +0.037 W).
- 2.0 VA: REST_MAX 0.855 W vs guaranteed line 0.661 W -> REST alone exceeds the cap (margin -0.194 W).
- Single fault rail 2.231 W -> worst steady VA 4.90 VA.

## 5. Branch power and design points (cap = each option)

Line power into the branch while throttled = (I_CAP_min - I_rest) x V_SUP_min, with I_rest = REST / VBUCK_min. Net store drain at V_BR = LED - branch line power. Energy needed at V_BR = drain x t (compared in section 6 with store energy x ETA_BOOST, so the boost loss is counted once). A needs 180 s + the 120 s Low band + the 10 s UI floor = 310 s at the floor (ux-wake-buffer 4.2, 5.1).

| Cap | Branch line W awake | Floor net drain W | A: J needed at V_BR (310 s) | Q-W4: line W at L_min minus LED | E: J at V_BR (600 s) | Dark charge headroom A | I_CHG max A | C: headroom >= I_CHG? |
|---|---|---|---|---|---|---|---|---|
| 3.0 VA | 0.388 | 0.251 | **78** | +0.216 | 151 | 0.228 | 0.165 | yes |
| 2.5 VA | 0.183 | 0.456 | **141** | +0.011 | 274 | 0.158 | 0.165 | no: charger cycles on the V_BR comparator |
| 2.0 VA | -0.016 | 0.655 | **203** | -0.188 | 393 | 0.090 | 0.165 | no: charger cycles on the V_BR comparator |

## 6. Store options at the 3.0 VA cap

EDLC float 2.50 V (BQ25173 FB, 2.470-2.530 V), boost cut-off 1.00 V, usable at V_BR after ETA_BOOST 0.85. New = C x 0.9; end of life = C x 0.9 x 0.7 [E]. Need for A at 3.0 VA: 78 J.

| Key | Store | Fit (P40 depth 29.4 mm, zone 22 x 67 x 13.5) | J new (min C) | J end of life | Meets A at EOL? | Unit price | Stock (findchips, 2026-12-11) |
|---|---|---|---|---|---|---|---|
| S1 | 1 x Kyocera AVX SCCT30B156SRB 15 F 2.7 V, Dia 12.5 x 30 | yes, beside BT1 | 29 | 20 | no (margin -57 J) | 2.51 | Avnet $2.51 @10; Newark 84AJ1388 |
| S2 | 2 x Kyocera AVX SCCT30B156SRB (30 F) | only if BT1 leaves the zone | 59 | 41 | no (margin -37 J) | 2.51 | as S1 |
| S3 | 1 x Kyocera AVX SCCU25B256SRB 25 F 2.7 V, Dia 16 x 25 | needs +3.5 mm depth | 49 | 34 | no (margin -44 J) | n/a | Richardson RFPD 400, Vyrian 9075 (broker), TME 2 |
| S4 | 1 x Kyocera AVX SCCV40B506SRB 50 F 2.7 V, Dia 18 x 40 | needs +5.5 mm depth | 98 | 68 | new only (margin -10 J) | n/a | Avnet 150 (partner stock), Newark 0 |
| S5 | 1 x Eaton HV1840-2R7606-R 60 F 2.7 V, Dia 18 x 42, 18 mOhm | yes: board slot x 29..47, y -30..+16 + 2.0 mm plate pocket (mech #6 7636734101); +5.5 mm depth is the fallback | 117 | 82 | yes (margin +4 J) | 6.35 | Newark (authorised) 215 at CAD 9.13 @1; Richardson RFPD 120 at USD 6.35 @1; TME 34 at USD 6.62 |

Lithium-class options H1/H2: **rejected** by the lead (#6 ruling 7636666456, no lithium). Not evaluated further.

## 7. Recovery (C) and busy hour (B) for S5 and S4 at end of life, 3.0 VA

- **S4**: C recharge UI floor -> Full at C_max 65 F, I_CHG min 135 mA: **11.9 min** (limit 30). B L last: lowest level 82 s at the floor above the UI floor (Low = 120 s) -> FAIL; B L first: lowest level 82 s at the floor above the UI floor (Low = 120 s) -> FAIL
- **S5**: C recharge UI floor -> Full at C_max 78 F, I_CHG min 135 mA: **14.4 min** (limit 30). B L last: lowest level 136 s at the floor above the UI floor (Low = 120 s) -> pass; B L first: lowest level 136 s at the floor above the UI floor (Low = 120 s) -> pass
- **S2**: C recharge UI floor -> Full at C_max 39 F, I_CHG min 135 mA: **7.0 min** (limit 30). B L last: lowest level -10 s at the floor above the UI floor (Low = 120 s) -> FAIL; B L first: lowest level -10 s at the floor above the UI floor (Low = 120 s) -> FAIL

## 8. Margins on the branch nodes

- V_SUP band 2.919-3.106 V (TPS61021A VREF 775-815 mV, PFM +0.8 %).
- V_BR unthrottled, min (VBUCK_min, charger at max + L_min LED, TPS2553 1.5 x 100 mOhm + FET 100 mOhm): 3.335 V.
- Charge-enable comparator: on 3.22 V, off 3.17 V. Gap above V_SUP_max +0.064 V; gap below V_BR unthrottled +0.115 V.
- BQ25173 headroom at top of charge: V_BR 3.335 - RON 1.45 x 0.165 = 3.095 V vs V_TOP max 2.530 V + VSLEEPZ 0.175 -> ok; CC/CV finish in dropout only lengthens the last few % of charge.
- Throttle FET dissipation, worst: (3.509 - 2.919) x 0.351 = 0.207 W.
- Charger dissipation, worst (store at cut-off): (3.43 - 1.00) x 0.165 = 0.402 W; average over a recharge ~ 0.253 W.
- V_SYS: unchanged from Gate 2a (U2 still fed straight from VBUCK; R_TOT sits inside the buck FB loop).

## 9. Low line at 17.5 VAC, 60 Hz (Q-E24 condition 1, Q-B4)

Bus valley = envelope.lowline (17.5 VAC, 60 Hz, C -20 %, R_S +5 %, source 5.0 ohm; 5.7 ohm sensitivity = PTC1 R1max 1.7 ohm instead of 1.0 ohm with the wiring allowance unchanged). V_LL falling band (v0.2, computed): **17.82-18.13 V** = 18.00 V x (1 +- 0.72 %), falling edge a further -0.30 % (REF3125 0.2 %, 0.1 % divider pair, TLV7011 VIO 8 mV max and VHYS 15 mV max at the 2.5 V node; SBOS990B). This replaces the +-5.8 % allocation (16.95-19.05 V).

| Rail state | Rail W | Valley 5.0 ohm | Valley 5.7 ohm | vs V_LL top |
|---|---|---|---|---|
| Rail at the 3.0 VA cap set point (no foldback) | 1.232 | 17.87 | 17.69 | -0.44 |
| REST dark | 0.357 | 21.12 | 21.05 | +2.92 |
| REST awake (branch folded back to 0) | 0.679 | 19.85 | 19.75 | +1.62 |
| REST awake + hold-up recharge | 0.855 | 19.21 | 19.08 | +0.95 |
| REST awake, TX 21 dBm continuous | 2.021 | 15.03 | 14.73 | -3.40 |

### 9b. Q-B4: L_min carried by the line, buffer depleted, steady 17.5 VAC

Foldback ramp from the shed divider tap: zero at V_FB0 = 1.02 x V_LL, full I_CAP at 1.08 x V_LL, same VREF and 0.1 % tap as U78 so it tracks V_LL; relative error +-0.3 % [E: second TLV/OPA offset, 0.1 % resistors]. Worst case uses the top of the V_LL band, so V_FB0 = 18.55 V. The equilibrium sits on the ramp; branch line power is taken (conservatively) as the largest rail whose valley stays >= V_FB0, minus REST. Store empty: the TPS61021A is off (BUF_LOW), the BQ25173 is gated off by U95 (V_BR < 3.17 V on the ramp), so the LED driver is fed from the line only. L_min = 21 mA LED (ux-wake-buffer 5.2, ~80 cd/m2 through the cover [E]); need at the branch = 0.172 W at V_BR = 0.183 W of VBUCK power (branch current x VBUCK_max, V_BR 3.30 V).

| Source ohm | REST state | V_FB0 worst V | Largest rail W | Branch W (VBUCK side) | Need W | Margin W | L_min carried? |
|---|---|---|---|---|---|---|---|
| 5.0 | awake, hold-up recharge inhibited (CHG_INH, 9c) | 18.55 | 1.039 | 0.360 | 0.183 | +0.177 | yes |
| 5.0 | awake + hold-up recharge (cell below ready) | 18.55 | 1.039 | 0.184 | 0.183 | +0.001 | yes |
| 5.0 | awake, TX at the 5 % airtime limit, recharge inhibited | 18.55 | 1.039 | 0.319 | 0.183 | +0.136 | yes |
| 5.0 | awake + recharge + TX at the 5 % limit | 18.55 | 1.039 | 0.143 | 0.183 | -0.040 | NO (gap) |
| 5.7 | awake, hold-up recharge inhibited (CHG_INH, 9c) | 18.55 | 0.999 | 0.320 | 0.183 | +0.137 | yes |
| 5.7 | awake + hold-up recharge (cell below ready) | 18.55 | 0.999 | 0.144 | 0.183 | -0.039 | NO (gap) |
| 5.7 | awake, TX at the 5 % airtime limit, recharge inhibited | 18.55 | 0.999 | 0.279 | 0.183 | +0.096 | yes |
| 5.7 | awake + recharge + TX at the 5 % limit | 18.55 | 0.999 | 0.103 | 0.183 | -0.080 | NO (gap) |

TPS61169 constant-power collapse check: the driver draws constant power, so when the branch current is limited the driver input current rises as V_BR falls. On the ramp the throttle sets the branch current, not V_BR; the check is that the branch current at the equilibrium (Branch W / VBUCK_max) is at least the L_min input current at V_BR 3.30 V. That is the same inequality as the table, so 'yes' rows have no collapse.

### 9c. Firmware low-line hold-up charge inhibit (#6 ruling f)

CHG_INH is asserted by firmware when the V_bus valley (ADS7953 CH1, min over each 100 ms) is < 20.0 V for 1 s and released when it is > 21.0 V for 10 s. Exception: CHG_INH is released whenever V_CELL (CH10) is below 'ready' (2.39 V), so the cell has priority and the UI folds back instead. VAC at which the valley crosses each threshold, 60 Hz, C -20 %, R_S +5 %:

| Rail state | Source ohm | VAC at valley = enter | VAC at valley = exit | Hysteresis VAC |
|---|---|---|---|---|
| at the 3.0 VA cap set point | 0.5 | 18.15 | 18.79 | 0.64 |
| at the 3.0 VA cap set point | 5.0 | 18.83 | 19.46 | 0.63 |
| REST_MAX (branch folded back) | 0.5 | 17.48 | 18.14 | 0.66 |
| REST_MAX (branch folded back) | 5.0 | 18.01 | 18.66 | 0.65 |

The enter threshold 20.0 V is above the V_LL band top 18.13 V by 1.87 V, so the hold-up recharge is removed before the shed comparator and the foldback ramp act; the exit threshold leaves 1.0 V hysteresis on the measured valley (ADS7953 + divider error <= 0.1 V [E]).


## 10. Boot and return windows at the cap (bulk inrush is ahead of the throttle)

Windows start at t = 0 and include the bulk inrush (Gate 2a convention). Ruling #3 7636665849 measures the cap from 1 s after power-up with no rms window: see foldin.out.md section 1 (2.92 VA worst).

| Cap | Rail W at cap | Return VA 200 ms | Return VA 10 s |
|---|---|---|---|
| 3.0 VA | 1.232 | 11.89 | 3.29 |
| 2.0 VA | 0.728 | 11.54 | 2.43 |
