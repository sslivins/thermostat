# First-second VA envelope (firstsec.py)

Calculations, not measurements. 400 steps/cycle, 60 Hz, Python 3.12.16. Set point 1.300 W (PCAP), F1 FST T 0.25 A. Limits (lead #3 7639627513): <= 14.0 VA in any 200 ms window starting before 1 s after the event, <= 3.25 VA in every window starting from 1 s. Windows that straddle the event are included in the first-second set.

## 1. Worst 200 ms window in the first second, and from 1 s, normal loads

| Event | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst first-second (F1 0) | at t (s) | Worst first-second (F1 typ) | Worst from 1 s | Pass 14 / 3.25? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cold start (bulk 0 V) | 4.78 | 6.58 | 8.85 | 10.48 | 13.23 | 15.84 | **15.84** | +0.000 | 15.16 | 3.176 | **NO** |
| 300 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 11.92 | **11.92** | +0.000 | 11.40 | 3.175 | yes |
| 500 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | **NO** |
| 1000 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | **NO** |
| 2000 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | **NO** |
| 5000 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | **NO** |

Worst case: 33.0 VAC, source 0.5 ohm, C x1.2, R_S x0.95, F1 0.00 ohm, phase 1/8, cold start (bulk 0 V): **15.84 VA** (window starting +0.000 s from the event). Margin to 14 VA: -1.84 VA (-13.1 %).
Worst window starting from 1 s after any event: **3.176 VA** (limit 3.25).

## 2. In-scope single fault (UI branch at TPS2553 I_OS max) through the event

| Event | Worst first-second | Worst from 1 s | 5.1 VA single-fault from 1 s? |
|---|---|---|---|
| cold start (bulk 0 V) | 16.65 | 4.996 | yes |
| 300 ms dropout | 5.01 | 4.996 | yes |

The first-second limit (14 VA) applies in the fault case too; the 5.1 VA single-fault limit applies from 1 s.

## 3. Inrush energy and peak (cold start, worst corner)

- Bulk charge energy 0.5 C V^2 = 0.402 J at 45.1 V (C 396 uF); the series path dissipates about the same again (R-C charging), 0.402 J, mostly in R_S.
- First-peak current bound 45.1 V / 8.29 ohm = 5.44 A; I^2 t of the first half-cycle charge (bound) 0.0059 A^2 s (= I_pk^2 x tau/2, tau = R C 3.28 ms) vs FST T 0.25 A melting I^2t typ 0.238 A^2 s.

## 4. Sensitivity: what closes 14 VA (cold start, R_S x0.95, 8 phases, worst of F1 0 / typ shown)

| Case | First-second worst, F1 0 | F1 typ | Pass 14? |
|---|---|---|---|
| 30.0 VAC, C x1.2 | 13.23 | 12.67 | yes |
| 31.0 VAC, C x1.2 | 14.07 | 13.47 | no |
| 31.5 VAC, C x1.2 | 14.50 | 13.88 | no |
| 32.0 VAC, C x1.2 | 14.94 | 14.31 | no |
| 32.5 VAC, C x1.2 | 15.38 | 14.73 | no |
| 33.0 VAC, C x1.2 | 15.84 | 15.16 | no |
| 33 VAC, C x1.1 (+10 % cap) | 15.22 | 14.55 | no |
| 33 VAC, C x1.0 | 14.59 | 13.94 | no |
| 33 VAC, C x1.2, +0.5 ohm on-board cold inrush R | 15.42 | 14.80 | no |
| 33 VAC, C x1.2, +1.0 ohm on-board cold inrush R | 15.05 | 14.48 | no |
| 33 VAC, C x1.2, +1.5 ohm on-board cold inrush R | 14.69 | 14.16 | no |
| 33 VAC, C x1.2, +2.0 ohm on-board cold inrush R | 14.36 | 13.87 | no |
| 33 VAC, C x1.2, +3.0 ohm on-board cold inrush R | 13.78 | 13.35 | yes |
