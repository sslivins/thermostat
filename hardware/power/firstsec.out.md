# First-second VA envelope (firstsec.py)

Calculations, not measurements. 400 steps/cycle, 60 Hz, Python 3.12.16. Set point 1.300 W (PCAP), F1 FST T 0.25 A. Limits (lead #3 7639627513): <= 16.0 VA in any 200 ms window starting before 1 s after the event, <= 3.25 VA in every window starting from 1 s. Windows that straddle the event are included in the first-second set.

## 1. Worst 200 ms window in the first second, and from 1 s, normal loads

| Event | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst first-second (F1 0) | at t (s) | Worst first-second (F1 typ) | Worst from 1 s | Pass 16 / 3.25? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cold start (bulk 0 V) | 4.78 | 6.58 | 8.85 | 10.48 | 13.23 | 15.84 | **15.84** | +0.000 | 15.16 | 3.176 | yes |
| 300 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 11.92 | **11.92** | +0.000 | 11.40 | 3.175 | yes |
| 500 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | yes |
| 1000 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | yes |
| 2000 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | yes |
| 5000 ms dropout | 4.26 | 5.70 | 7.75 | 9.23 | 11.79 | 14.23 | **14.23** | +0.000 | 13.64 | 3.176 | yes |

Worst case: 33.0 VAC, source 0.5 ohm, C x1.2, R_S x0.95, F1 0.00 ohm, phase 1/8, cold start (bulk 0 V): **15.84 VA** (window starting +0.000 s from the event). Margin to 16 VA: +0.16 VA (+1.0 %).
Worst window starting from 1 s after any event: **3.176 VA** (limit 3.25).

## 2. In-scope single fault (UI branch at TPS2553 I_OS max) through the event

| Event | Worst first-second | Worst from 1 s | Pass 17 / 5.1? |
|---|---|---|---|
| cold start (bulk 0 V) | 16.89 | 5.712 | **NO** |
| 300 ms dropout | 13.05 | 5.712 | **NO** |
| 500 ms dropout | 15.37 | 5.712 | **NO** |
| 1000 ms dropout | 15.37 | 5.712 | **NO** |

With the in-scope UI-branch fault the first-second limit is 17 VA and the from-1 s limit 5.1 VA (lead ruling (a)).

## 3. Inrush energy and peak (cold start, worst corner)

- Bulk charge energy 0.5 C V^2 = 0.402 J at 45.1 V (C 396 uF); the series path dissipates about the same again (R-C charging), 0.402 J, mostly in R_S.
- First-peak current bound 45.1 V / 8.29 ohm = 5.44 A; I^2 t of the first charge pulse, RC-step estimate (not a clearing bound) 0.0485 A^2 s (= I_pk^2 x tau/2, tau = R C 3.28 ms) vs FST T 0.25 A melting I^2t typ 0.238 A^2 s.

## 4. Sensitivity: margin to 16 VA and the withdrawn 14 VA (cold start, R_S x0.95, 8 phases, worst of F1 0 / typ shown)

| Case | First-second worst, F1 0 | F1 typ | Pass 16? |
|---|---|---|---|
| 30.0 VAC, C x1.2 | 13.23 | 12.67 | yes |
| 31.0 VAC, C x1.2 | 14.07 | 13.47 | yes |
| 31.5 VAC, C x1.2 | 14.50 | 13.88 | yes |
| 32.0 VAC, C x1.2 | 14.94 | 14.31 | yes |
| 32.5 VAC, C x1.2 | 15.38 | 14.73 | yes |
| 33.0 VAC, C x1.2 | 15.84 | 15.16 | yes |
| 33 VAC, C x1.1 (+10 % cap) | 15.22 | 14.55 | yes |
| 33 VAC, C x1.0 | 14.59 | 13.94 | yes |
| 33 VAC, C x1.2, +0.5 ohm on-board cold inrush R | 15.42 | 14.80 | yes |
| 33 VAC, C x1.2, +1.0 ohm on-board cold inrush R | 15.05 | 14.48 | yes |
| 33 VAC, C x1.2, +1.5 ohm on-board cold inrush R | 14.69 | 14.16 | yes |
| 33 VAC, C x1.2, +2.0 ohm on-board cold inrush R | 14.36 | 13.87 | yes |
| 33 VAC, C x1.2, +3.0 ohm on-board cold inrush R | 13.78 | 13.35 | yes |
