## 1. PF crossing time and FM15 backup bound (t = 1/2 C (V0^2 - V_PF^2) / P_in)

Backup bound = t_PF + HOLD_TRIP 1.60 s + EN off 10 us + decay 3 ms. Approved bound 2.603 s.

| Fit | C used | V0 | V_PF | P_in | t_PF | Backup bound | vs 2.603 s |
|---|---|---|---|---|---|---|---|
| 330 uF (EEU-FR1J331) | 396 uF (+20 %) | 41.5 V (30 VAC) | 13.1 V | 0.31 W | 0.99 s | 2.59 s | ok |
| 330 uF (EEU-FR1J331) | 396 uF (+20 %) | 41.5 V (30 VAC) | 13.1 V | 0.20 W | 1.54 s | 3.14 s | **exceeds** |
| 330 uF (EEU-FR1J331) | 396 uF (+20 %) | 45.9 V (33 VAC) | 13.1 V | 0.31 W | 1.24 s | 2.84 s | **exceeds** |
| 330 uF (EEU-FR1J331) | 396 uF (+20 %) | 45.9 V (33 VAC) | 13.1 V | 0.20 W | 1.92 s | 3.52 s | **exceeds** |
| 560 uF (EKZN630ELL561MK25S) | 672 uF (+20 %) | 41.5 V (30 VAC) | 13.1 V | 0.31 W | 1.68 s | 3.28 s | **exceeds** |
| 560 uF (EKZN630ELL561MK25S) | 672 uF (+20 %) | 41.5 V (30 VAC) | 13.1 V | 0.20 W | 2.61 s | 4.21 s | **exceeds** |
| 560 uF (EKZN630ELL561MK25S) | 672 uF (+20 %) | 45.9 V (33 VAC) | 13.1 V | 0.31 W | 2.10 s | 3.70 s | **exceeds** |
| 560 uF (EKZN630ELL561MK25S) | 672 uF (+20 %) | 45.9 V (33 VAC) | 13.1 V | 0.20 W | 3.25 s | 4.85 s | **exceeds** |

**Minimum bus-side input power that keeps the approved 2.603 s bound** (t_PF <= 1.000 s, slow corner C +20 %, V_PF 13.10 V):

| Fit | P_min at 41.5 V (30 VAC) | P_min at 45.9 V (33 VAC) |
|---|---|---|
| 330 uF (EEU-FR1J331) | 0.307 W | 0.383 W |
| 560 uF (EKZN630ELL561MK25S) | 0.521 W | 0.650 W |

Fastest PF (nuisance side) is unchanged in kind: C -20 %, V0 at low line, highest load. See envelope.out.md for the low-line bus.

## 2. Inrush (cold start or return at the crest), step-charge bound

Step at the crest into an empty C through R = R_S(-5 %) + 0.5 ohm source. E_R = 1/2 C V^2 (step charge dissipates the stored energy); I2t = V^2 C / (2 R); I_pk = V/R; 5 tau.

| Fit | C (+20 %) | V_pk | R | I_pk | E in R_S | I2t | 5 tau | Repeat every 1 s: mean P in R_S |
|---|---|---|---|---|---|---|---|---|
| 330 uF (EEU-FR1J331) | 396 uF | 40.8 V (30 VAC) | 8.29 ohm | 4.92 A | 0.330 J | 0.0398 A2s | 16.4 ms | 0.33 W |
| 330 uF (EEU-FR1J331) | 396 uF | 45.1 V (33 VAC) | 8.29 ohm | 5.44 A | 0.402 J | 0.0485 A2s | 16.4 ms | 0.40 W |
| 560 uF (EKZN630ELL561MK25S) | 672 uF | 40.8 V (30 VAC) | 8.29 ohm | 4.92 A | 0.560 J | 0.0676 A2s | 27.9 ms | 0.56 W |
| 560 uF (EKZN630ELL561MK25S) | 672 uF | 45.1 V (33 VAC) | 8.29 ohm | 5.44 A | 0.682 J | 0.0823 A2s | 27.9 ms | 0.68 W |

## 3. PTC hold requirement from the E input envelope (rms input current)

I_rms = VA / V_rms from the same bridge model. Steady state, worst of 50/60 Hz, C -20 % (higher peak current), R_S -5 %.

| State | Rail W | Supply | 330 uF I_rms | 560 uF I_rms |
|---|---|---|---|---|
| ENV all max | 3.315 | 17.5 VAC, 5.0 ohm source | 0.493 A | 0.470 A |
| ENV all max | 3.315 | 24.0 VAC, 0.5 ohm source | 0.281 A | 0.280 A |
| ENV all max | 3.315 | 30.0 VAC, 0.5 ohm source | 0.229 A | 0.229 A |
| TX15 + charge paused | 2.732 | 17.5 VAC, 5.0 ohm source | 0.353 A | 0.348 A |
| TX15 + charge paused | 2.732 | 24.0 VAC, 0.5 ohm source | 0.234 A | 0.234 A |
| TX15 + charge paused | 2.732 | 30.0 VAC, 0.5 ohm source | 0.192 A | 0.192 A |

**Coordination bound.** With trip/hold ratio r at 23 C and the Bourns MF-MSMF derating factors f(40 C) = 0.88, f(0 C) = 1.18 (Rev BE table),
- hold >= 0.35 A at 40 C and trip <= 0.90 A at 0 C need r <= 1.92
- hold >= 0.40 A at 40 C and trip <= 0.90 A at 0 C need r <= 1.68
- hold >= 0.45 A at 40 C and trip <= 0.90 A at 0 C need r <= 1.49
- MF-MSMF family r = 2.00 (e.g. 050/60X 0.50/1.00 A); trip at 0 C = 1.18 A for the 050/60X.
