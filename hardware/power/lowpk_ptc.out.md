# Q-E23 LOWPK retune and G4/PTC coordination (calculated)

## A. Lowest terminal half-cycle peak (rms-equivalent) at 17.5 VAC EMF behind 5 ohm

Corners: 50/60 Hz, C_bulk -20/0/+20 %, R_S +-5 %, eta 0.80; steady = last 10 of 40 cycles.

| State (rail W) | C fit | Lowest terminal peak | V_bus min | Margin to old LOWPK max 16.48 |
|---|---|---|---|---|
| hardware shed, TX 21 dBm (2.019; worst state the hardware holds) | 330 uF | 15.81 V | 14.70 V | -0.67 V |
| hardware shed, TX 21 dBm (2.019; worst state the hardware holds) | 560 uF | 15.79 V | 15.51 V | -0.69 V |
| Gate 1 calibration load (1.946) | 330 uF | 15.87 V | 14.99 V | -0.61 V |
| Gate 1 calibration load (1.946) | 560 uF | 15.84 V | 15.77 V | -0.64 V |
| shed + TX_CAP 15, screen dark (1.612) | 330 uF | 16.10 V | 16.26 V | -0.38 V |
| shed + TX_CAP 15, screen dark (1.612) | 560 uF | 16.08 V | 16.89 V | -0.40 V |
| reset defaults (1.044) | 330 uF | 16.50 V | 18.36 V | +0.02 V |
| reset defaults (1.044) | 560 uF | 16.49 V | 18.77 V | +0.01 V |

## B. Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (5 ohm), full envelope until the shed, 12 phases

| C fit | V_LL | Lowest terminal peak after the sag | V_bus min |
|---|---|---|---|
| 330 uF | 16.95 V | 15.82 V | 14.34 V |
| 330 uF | 19.05 V | 15.82 V | 14.70 V |
| 560 uF | 16.95 V | 15.80 V | 15.51 V |
| 560 uF | 19.05 V | 15.80 V | 15.51 V |

**Worst terminal peak at 17.5 VAC (steady + sag), all corners: 15.79 V rms-eq.**

## C. Candidate LOWPK thresholds (+-3 %, timer 12.5 ms +-10 % unchanged)

DEAD natural window at the lowest EMF LOWPK leaves quiet (= threshold minimum, light load), DEAD threshold max 6.72 V:

| LOWPK nominal | band | margin worst peak - band max | DEAD window at band min, 60 / 50 Hz | vs DEAD min 2.70 ms / fallback 1.98 ms |
|---|---|---|---|---|
| 14.0 VAC | 13.58-14.42 | +1.37 V | 1.90 / 2.28 ms | +0.80/+0.42; +0.08/-0.30 ms |
| 14.5 VAC | 14.06-14.94 | +0.85 V | 1.83 / 2.19 ms | +0.87/+0.51; +0.15/-0.21 ms |
| 15.0 VAC | 14.55-15.45 | +0.34 V | 1.76 / 2.12 ms | +0.94/+0.58; +0.22/-0.14 ms |

## D. Option (b): lowest supported EMF that keeps the old LOWPK (max 16.48) with the same margin as (a) at 14.5 VAC

- target margin +0.85 V; shed-state steady only (the sag adds more): supported minimum would be **>= 18.9 VAC**

## E. AC return / cold start: time until every half-cycle terminal peak stays above the band max (reset-default load)

| Supply | source | C fit (+20 %) | old 16.48 | new 14.94 (14.5 nominal) |
|---|---|---|---|---|
| 17.5 VAC | 5.0 ohm | 330 uF | 75 ms | 8 ms |
| 17.5 VAC | 5.0 ohm | 560 uF | 150 ms | 25 ms |
| 24.0 VAC | 5.0 ohm | 330 uF | 0 ms | 0 ms |
| 24.0 VAC | 5.0 ohm | 560 uF | 0 ms | 0 ms |
| 24.0 VAC | 0.5 ohm | 330 uF | 0 ms | 0 ms |
| 24.0 VAC | 0.5 ohm | 560 uF | 0 ms | 0 ms |
| 30.0 VAC | 0.5 ohm | 330 uF | 0 ms | 0 ms |
| 30.0 VAC | 0.5 ohm | 560 uF | 0 ms | 0 ms |

## F. PTC1: steady input current (hardware-reachable state) and downstream-short current

Steady state per corner: full envelope if its V_bus min >= 16.95 V (V_LL band bottom, the shed may not act), else the hardware shed state.

| Source | C fit | Max steady I_rms | at VAC | state | R_S dissipation (8.61 ohm) |
|---|---|---|---|---|---|
| 0.5 ohm | 330 uF | 0.363 A | 19.0 | full | 1.14 W |
| 0.5 ohm | 560 uF | 0.373 A | 18.5 | full | 1.19 W |
| 5.0 ohm | 330 uF | 0.347 A | 20.5 | full | 1.03 W |
| 5.0 ohm | 560 uF | 0.354 A | 20.0 | full | 1.08 W |

**Max steady supply-path current: 0.373 A rms.**

Downstream short (bulk/bridge/buck shorted): I = (V - 1.6) / (R_S + R_src + R_PTC).

| PTC | hold 40 C | trip 0 / 23 / 40 C | I_short min (17.5 VAC, 5 ohm, R_S +5 %, R1max) | I_short max (30 VAC, 0.5 ohm, R_S -5 %, Rmin) | trips at min? 0 / 23 / 40 C | R_S at I_short min |
|---|---|---|---|---|---|---|
| MF-R040 | 0.32 A | 0.96 / 0.8 / 0.64 A | 1.07 A | 3.22 A | yes / yes / yes | 9.8 W |
| MF-R050 | 0.41 A | 1.2 / 1.0 / 0.82 A | 1.08 A | 3.26 A | NO / yes / yes | 10.0 W |
| MF-MSMF050/60X-2 | 0.44 | - / 1.00 / ~0.88 | not in MF-R table | | | |
| MF-R065 | 0.53 A | 1.54 / 1.3 / 1.06 A | 1.11 A | 3.32 A | NO / NO / yes | 10.6 W |
