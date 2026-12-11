# Issue #6 line cap and UI buffer, calculation output (buffer.py)

Model: envelope.run, steps/cycle 500, C_bulk 330 uF +-20 %, R_S 8.2 ohm +-5 %, 50/60 Hz, eta 0.8. 17.5 VAC with a 5 ohm source; 20-33 VAC with 0.5 ohm. VA = Vrms x Irms, steady state. Calculations, not measurements. Tags: [B] bounded by a datasheet limit or set point, [E] estimate.

## 1. Worst steady VA versus rail power (buck output W)

| Rail W | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst |
|---|---|---|---|---|---|---|---|
| 0.40 | 0.91 | 0.99 | 1.03 | 1.05 | 1.09 | 1.12 | 1.12 |
| 0.60 | 1.30 | 1.40 | 1.46 | 1.49 | 1.54 | 1.58 | 1.58 |
| 0.80 | 1.69 | 1.80 | 1.87 | 1.91 | 1.97 | 2.02 | 2.02 |
| 1.00 | 2.09 | 2.20 | 2.27 | 2.32 | 2.38 | 2.44 | 2.44 |
| 1.20 | 2.49 | 2.59 | 2.66 | 2.71 | 2.79 | 2.85 | 2.85 |
| 1.40 | 2.90 | 2.98 | 3.05 | 3.11 | 3.19 | 3.26 | 3.26 |
| 1.60 | 3.33 | 3.36 | 3.44 | 3.50 | 3.59 | 3.66 | 3.66 |

## 2. Rail power allowed by each cap

| Cap | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Allowed rail W (min) |
|---|---|---|---|---|---|---|---|
| 3.0 VA | 1.449 | 1.412 | 1.372 | 1.345 | 1.304 | 1.271 | **1.271** |
| 2.5 VA | 1.206 | 1.156 | 1.117 | 1.092 | 1.057 | 1.028 | **1.028** |
| 2.0 VA | 0.955 | 0.900 | 0.865 | 0.845 | 0.815 | 0.793 | **0.793** |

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
| 3.0 VA | 0.3622 | 0.3531 | 0.3439 | ±2.59 % | 1.166 | 7.06 | 0.706 |
| 2.5 VA | 0.2931 | 0.2852 | 0.2774 | ±2.75 % | 0.941 | 5.70 | 0.570 |
| 2.0 VA | 0.2259 | 0.2193 | 0.2127 | ±3.01 % | 0.721 | 4.39 | 0.439 |

TPS2553 backstop at the 3.0 VA cap: largest branch need in normal operation = I_CAP_max - 0.5 x dark rest current = 0.311 A [E: rest floor taken as 50 % of the estimate]. RILIM **73.2 k** (E96, 1 %): I_OS 319 / 361 / 410 mA (min/nom/max, SLVS841G eq. 1-3). Single fault (throttle FET shorted or loop open): branch <= 0.410 A.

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
- 3.0 VA: REST_MAX 0.855 W vs guaranteed line 1.166 W -> cap holds with the branch fully throttled (margin +0.311 W).
- 2.5 VA: REST_MAX 0.855 W vs guaranteed line 0.941 W -> cap holds with the branch fully throttled (margin +0.085 W).
- 2.0 VA: REST_MAX 0.855 W vs guaranteed line 0.721 W -> REST alone exceeds the cap (margin -0.134 W).
- Single fault rail 2.294 W -> worst steady VA 5.02 VA.

## 5. Branch power and design points (cap = each option)

Line power into the branch while throttled = (I_CAP_min - I_rest) x V_SUP_min, with I_rest = REST / VBUCK_min. Net store drain at V_BR = LED - branch line power. Energy needed at V_BR = drain x t (compared in section 6 with store energy x ETA_BOOST, so the boost loss is counted once). A needs 180 s + the 120 s Low band + the 10 s UI floor = 310 s at the floor (ux-wake-buffer 4.2, 5.1).

| Cap | Branch line W awake | Floor net drain W | A: J needed at V_BR (310 s) | Q-W4: line W at L_min minus LED | E: J at V_BR (600 s) | Dark charge headroom A | I_CHG max A | C: headroom >= I_CHG? |
|---|---|---|---|---|---|---|---|---|
| 3.0 VA | 0.419 | 0.220 | **68** | +0.247 | 132 | 0.239 | 0.165 | yes |
| 2.5 VA | 0.225 | 0.414 | **128** | +0.053 | 249 | 0.172 | 0.165 | yes |
| 2.0 VA | 0.036 | 0.603 | **187** | -0.136 | 362 | 0.107 | 0.165 | no: charger cycles on the V_BR comparator |

## 6. Store options at the 3.0 VA cap

EDLC float 2.50 V (BQ25173 FB, 2.470-2.530 V), boost cut-off 1.00 V, usable at V_BR after ETA_BOOST 0.85. New = C x 0.9; end of life = C x 0.9 x 0.7 [E]. Need for A at 3.0 VA: 68 J.

| Key | Store | Fit (P40 depth 29.4 mm, zone 22 x 67 x 13.5) | J new (min C) | J end of life | Meets A at EOL? | Unit price | Stock (findchips, 2026-12-11) |
|---|---|---|---|---|---|---|---|
| S1 | 1 x Kyocera AVX SCCT30B156SRB 15 F 2.7 V, Dia 12.5 x 30 | yes, beside BT1 | 29 | 20 | no (margin -48 J) | 2.51 | Avnet $2.51 @10; Newark 84AJ1388 |
| S2 | 2 x Kyocera AVX SCCT30B156SRB (30 F) | only if BT1 leaves the zone | 59 | 41 | no (margin -27 J) | 2.51 | as S1 |
| S3 | 1 x Kyocera AVX SCCU25B256SRB 25 F 2.7 V, Dia 16 x 25 | needs +3.5 mm depth | 49 | 34 | no (margin -34 J) | n/a | Richardson RFPD 400, Vyrian 9075 (broker), TME 2 |
| S4 | 1 x Kyocera AVX SCCV40B506SRB 50 F 2.7 V, Dia 18 x 40 | needs +5.5 mm depth | 98 | 68 | yes (margin +0 J) | n/a | Avnet 150 (partner stock), Newark 0 |
| S5 | 1 x Eaton HV1840-2R7606-R 60 F 2.7 V, Dia 18 x 42, 18 mOhm | needs +5.5 mm depth | 117 | 82 | yes (margin +14 J) | 6.35 | Newark (authorised) 215 at CAD 9.13 @1; Richardson RFPD 120 at USD 6.35 @1; TME 34 at USD 6.62 |

Lithium-class options (specialist review required before any use; hardware-design skill):

| Key | Store | Fit | Window V | J new (nominal C) | J at C x 0.8 [E] | Notes |
|---|---|---|---|---|---|---|
| H1 | 2 x Eaton HS1016-3R8306-R hybrid 30 F 3.8 V, Dia 10 x 16 | yes (2 x Dia 10 side by side) | 2.2-3.0 | 106 | 85 | lead time 27-28 wk, MOQ 1200 at some listings; max top 3.0 V because V_BR 3.33 V - RON drop |
| H2 | 1 x Taiyo Yuden LIC1235RS3R8406 40 F 3.8 V, Dia 12.5 x 35 | no, with BT1 (35 + 30 > 60 mm) | 2.2-3.0 | 71 | 57 | no authorised USD offer found; max top 3.0 V because V_BR 3.33 V - RON drop |

## 7. Recovery (C) and busy hour (B) for S5 and S4 at end of life, 3.0 VA

- **S4**: C recharge UI floor -> Full at C_max 65 F, I_CHG min 135 mA: **12.0 min** (limit 30). B L last: lowest level 120 s at the floor above the UI floor (Low = 120 s) -> pass; B L first: lowest level 120 s at the floor above the UI floor (Low = 120 s) -> pass
- **S5**: C recharge UI floor -> Full at C_max 78 F, I_CHG min 135 mA: **14.4 min** (limit 30). B L last: lowest level 182 s at the floor above the UI floor (Low = 120 s) -> pass; B L first: lowest level 182 s at the floor above the UI floor (Low = 120 s) -> pass
- **S2**: C recharge UI floor -> Full at C_max 39 F, I_CHG min 135 mA: **7.1 min** (limit 30). B L last: lowest level -4 s at the floor above the UI floor (Low = 120 s) -> FAIL; B L first: lowest level -4 s at the floor above the UI floor (Low = 120 s) -> FAIL

## 8. Margins on the branch nodes

- V_SUP band 2.919-3.106 V (TPS61021A VREF 775-815 mV, PFM +0.8 %).
- V_BR unthrottled, min (VBUCK_min, charger at max + L_min LED, TPS2553 1.5 x 100 mOhm + FET 100 mOhm): 3.335 V.
- Charge-enable comparator: on 3.22 V, off 3.17 V. Gap above V_SUP_max +0.064 V; gap below V_BR unthrottled +0.115 V.
- BQ25173 headroom at top of charge: V_BR 3.335 - RON 1.45 x 0.165 = 3.095 V vs V_TOP max 2.530 V + VSLEEPZ 0.175 -> ok; CC/CV finish in dropout only lengthens the last few % of charge.
- Throttle FET dissipation, worst: (3.509 - 2.919) x 0.362 = 0.214 W.
- Charger dissipation, worst (store at cut-off): (3.43 - 1.00) x 0.165 = 0.402 W; average over a recharge ~ 0.253 W.
- V_SYS: unchanged from Gate 2a (U2 still fed straight from VBUCK; R_TOT sits inside the buck FB loop).

## 9. Low line (Q-E24 condition 1): bus valley at 17.5 VAC

Bus valley = envelope.lowline (17.5 VAC, C -20 %, R_S +5 %, 5 ohm source, worst of 50/60 Hz). The shed comparator (U78) sees the valley; its threshold band is 16.95-19.05 V (parts-selection 14.4.2). Foldback target: valley >= 19.05 + 1.0 V.

| Rail state | Rail W | V_bus valley V | vs 19.05 V | vs 20.05 V |
|---|---|---|---|---|
| Rail at the 3.0 VA cap (no foldback) | 1.271 | 17.52 | -1.53 | -2.53 |
| Rail at the 2.0 VA cap | 0.793 | 19.31 | +0.26 | -0.74 |
| REST dark | 0.357 | 21.06 | +2.01 | +1.01 |
| REST awake (branch folded back to 0) | 0.679 | 19.74 | +0.69 | -0.31 |
| REST awake + hold-up recharge | 0.855 | 19.07 | +0.02 | -0.98 |
| REST awake, TX 21 dBm continuous (Gate 2a convention) | 2.021 | 14.70 | -4.35 | -5.35 |
| REST awake, TX_CAP 15 continuous | 1.614 | 16.25 | -2.80 | -3.80 |

Largest rail at 17.5 VAC with valley >= 20.05 V: **0.601 W**; branch share after REST awake: -0.078 W; after REST awake + hold-up recharge: -0.254 W.

### 9b. Foldback from the shed divider tap (proposal)

Foldback zero point V_FB0 = 1.05 x V_LL, from the same 0.1 % divider tap and VREF as U78, so the two thresholds track. V_LL band 16.95-19.05 V -> V_FB0 17.80-20.00 V (relative error between them taken as +-0.5 % [E: comparator offsets, second divider]). Branch line power at 17.5 VAC, 5 ohm source = largest rail with valley >= V_FB0, minus REST.

| V_LL corner | V_FB0 V | Largest rail W | Branch W awake | Branch W dark | L_min carried? | Floor seconds on S5 at EOL (from Full) | Dark recharge S5 (C_max) min |
|---|---|---|---|---|---|---|---|
| bottom 16.95 | 17.89 | 1.173 | 0.493 | 0.815 | yes | 372 | 13.8 |
| nominal 18.0 | 18.99 | 0.875 | 0.196 | 0.518 | no | 164 | 13.8 |
| top 19.05 | 20.10 | 0.588 | 0.000 | 0.231 | no | 118 | 27.3 |

## 10. Boot and return windows at the cap (bulk inrush is ahead of the throttle)

| Cap | Rail W at cap | Return VA 200 ms | Return VA 10 s |
|---|---|---|---|
| 3.0 VA | 1.271 | 11.92 | 3.36 |
| 2.0 VA | 0.793 | 11.58 | 2.53 |
