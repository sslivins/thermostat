# Gate 2a rework calculations (rework.py)

Calculations, not measurements. 400 steps per cycle, 60 Hz only. Python 3.12.8. F1 = FST T 0.25 A (0034.3111), FUSE env. Cap set point P_CAP 1.232 W, PCAP env.

## 1. VA at the R/C terminals, true RMS, sliding 200 ms windows from 1 s (#6-1, #6-2)

Model: bridge as envelope.py, 400 steps/cycle, 60 Hz, C_bulk 330 uF x 0.8/1.2, R_S 8.2 ohm x 0.95/1.05, eta 0.8. Terminal current = bridge + PFB divider (2 x 15 k + 2 k per arm). F1 resistance taken as 0 here (lowest series R gives the highest VA). 20-33 VAC: 0.5 ohm source; 17.5 VAC: 4.0 ohm external (PTC1 removed). VA = V_t,rms x I_rms over the same 200 ms window, maximised over every window start (one step resolution) from 1 s to the end. Burst phase swept over 4 points of the line cycle. The EMF-based figure (V_EMF x I_rms) is given as the conservative column.

Rail terms: cap set point max 1.232 W; REST_MAX 0.855 W; 21 dBm burst rail 1.369 W (replaces TXAVG 0.027 W); continuous RX 0.394 W; TPS2553 I_OS max 392 mA -> 1.375 W; boot base (branch off by SHED, CHG_INH asserted, panel logic on, RX on) 1.044 W.

| Scenario | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst terminal VA | Worst EMF VA | Limit (contract) | Margin | Pass? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A: Cap, steady, branch demanding, REST_MAX (hold-up recharge on) | 2.501 | 2.651 | 2.734 | 2.788 | 2.870 | 2.939 | **2.939** | 2.941 | 3.25 | +311 mVA | yes |
| B10: A + one 10 ms TX burst per 200 ms (5 %), recharge on | 2.606 | 2.757 | 2.839 | 2.893 | 2.976 | 3.046 | **3.046** | 3.048 | 3.25 | +204 mVA | yes |
| B1: A + 1 ms TX every 20 ms (5 %, fragmented) | 2.596 | 2.747 | 2.831 | 2.886 | 2.970 | 3.040 | **3.040** | 3.043 | 3.25 | +210 mVA | yes |
| BRX: B10 with continuous RX between bursts | 2.606 | 2.757 | 2.839 | 2.893 | 2.976 | 3.046 | **3.046** | 3.048 | 3.25 | +204 mVA | yes |
| D: B10 + TPS2553 enable inrush (I_OS max for 3 ms) coincident with a burst | 2.647 | 2.799 | 2.880 | 2.934 | 3.018 | 3.088 | **3.088** | 3.091 | 3.25 | +162 mVA | yes |
| E: Boot/prejoin: branch off, CHG_INH, RX on, 10 ms TX per 200 ms | 2.252 | 2.395 | 2.473 | 2.523 | 2.599 | 2.662 | **2.662** | 2.663 | 3.25 | +588 mVA | yes |
| E2: E with the hold-up recharge released (cell below ready) | 2.585 | 2.735 | 2.817 | 2.871 | 2.953 | 3.022 | **3.022** | 3.025 | 3.25 | +228 mVA | yes |
| G: Single fault: Q90 short / loop open, branch at I_OS max, + B10 bursts | 5.502 | 5.422 | 5.450 | 5.506 | 5.614 | 5.714 | **5.714** | 5.888 | 5.1 | -614 mVA | **NO** |

Lowest bus in B10/BRX at 17.5 VAC (4.0 ohm, fuse 0): 16.20 V (P1(g) uses the fuse at its bound, section 4).

**Scenario G is superseded (H-VA-FAULT plan rev 9 onwards).** G is the pre-CR-3 single fault with the display branch held at I_OS max indefinitely (no over-current trip). Since rev 9 the branch has the hardware averaged trip (U118 / U119 / U124) with a guaranteed minimum off-time (U152), so the 5.1 VA single-fault limit is shown by the trip / retry duty-cycle analysis (va_rev10.py section B, va_rev11.py / va_rev11a.py), not by this row. The **NO** above is the untripped reference, kept for traceability; it is not a contract result.

### 1b. AC return after a dropout (bulk recharge; branch off until firmware re-enables)

Steady at the cap, source to 0 V for t_out, load REST_MAX after AC_FAIL. Window VA is the maximum over windows starting from 0.1 s before the dropout (includes the recharge), and separately from 1 s after the return.

| t_out | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst incl. recharge | Worst from 1 s after return |
|---|---|---|---|---|---|---|---|---|
| 20 ms | 2.46 | 2.56 | 2.59 | 2.62 | 2.68 | 2.73 | **2.73** | 2.153 |
| 50 ms | 3.12 | 3.42 | 3.14 | 3.12 | 3.13 | 3.16 | **3.42** | 2.153 |
| 100 ms | 3.28 | 4.71 | 5.40 | 4.81 | 4.48 | 4.39 | **5.40** | 2.153 |
| 300 ms | 3.28 | 4.71 | 6.69 | 8.09 | 10.49 | 10.50 | **10.50** | 2.153 |

## 2. TX airtime limit and set-point sensitivity

Largest contiguous TX burst per 200 ms window (any placement) that keeps the worst terminal VA <= 3.0, at the worst corners (33 and 30 VAC, all C/R_S corners, 4 phases). Bisection on burst length.

| State | Set point W | Burst ms per 200 ms for 3.0 VA | Airtime % | VA at 10 ms (5 %) |
|---|---|---|---|---|
| awake + recharge | 1.232 | 5.86 | 2.93 | 3.046 |
| awake + recharge + continuous RX | 1.232 | 5.86 | 2.93 | 3.046 |
| boot/prejoin | 1.232 | 30.00 | 15.00 | 2.662 |
| boot + recharge | 1.232 | 7.91 | 3.96 | 3.022 |

- D (TPS2553 enable inrush coincident with a burst) at 4 ms per 200 ms (2.0 % airtime): **3.024 VA**; E2 at the same airtime: 2.956 VA.

- D (TPS2553 enable inrush coincident with a burst) at 5 ms per 200 ms (2.5 % airtime): **3.034 VA**; E2 at the same airtime: 2.966 VA.

Raised set points (option for design point A, section 9), 5 % airtime, worst of all corners:

| Set point W | A | B10 | BRX | D | E2 |
|---|---|---|---|---|---|
| 1.232 | 2.939 | 3.046 | 3.046 | 3.088 | 3.022 |
| 1.260 | 2.996 | 3.099 | 3.099 | 3.142 | 3.022 |
| 1.280 | 3.036 | 3.137 | 3.137 | 3.179 | 3.022 |
| 1.300 | 3.076 | 3.175 | 3.175 | 3.217 | 3.022 |

Set point that keeps B10 (5 % airtime, recharge on) at <= 3.0 VA. BRX is not set-point limited: with continuous RX the unthrottled load REST_MAX - TXAVG + RX = 1.222 W already sits at the cap, so lowering the set point below it does not lower BRX:

- BRX at any set point <= 1.222 W: **3.026 VA** (floor set by REST + RX + bursts).
- **P_set max = 1.208 W** (I_CAP max 0.3444 A, min 0.3267 A, guaranteed line 1.108 W vs REST_MAX 0.855 W, margin +0.253 W).

## 3. Q-B4: throttle equilibrium at 17.5 VAC, store depleted (#6-4)

Fixed point solved, not the zero-current threshold: rail P such that I_CAP_min x ramp(valley(P)) x VBUCK_min = P, ramp zero at V_FB0 = 1.02 x V_LL top x 1.003, full at 1.08 x V_LL top x 1.003, valley from the 60 Hz bridge model (C -20 %, R_S +5 %). Branch W = P - REST; LED input at V_BR 3.30 V; LED mA = branch W x 0.83 / 6.8 V (Vf max). cd/m2 = mA x 80/21 [E: linear from the UX 21 mA ~ 80 cd/m2 point]. UX floor for this case: 45 cd/m2 (~11.8 mA). Store empty: boost off (BUF_LOW), charger gated off (U95), LED fed from the line only.

TX bursts are not averaged: during a 21 dBm burst REST rises by 1.341 W, which exceeds any branch allowance, so the branch is starved for the burst (section 3b).

| V_LL nom | Series path | REST state | V_FB0 V | Eq. rail W | Valley V | Branch W | LED mA | cd/m2 [E] | >= 45? | Valley - P1(g) 14.31 |
|---|---|---|---|---|---|---|---|---|---|---|
| 18.0 | F1 typ 0.84 ohm | awake, recharge inhibited | 18.55 | 0.826 | 19.35 | 0.174 | 20.0 | 76 | yes | +5.04 |
| 18.0 | F1 typ 0.84 ohm | awake + hold-up recharge | 18.55 | REST alone puts the valley below V_FB0 (19.34 V) | | 0 | 0 | 0 | NO | +5.03 |
| 18.0 | F1 bound 5.20 ohm | awake, recharge inhibited | 18.55 | 0.688 | 19.21 | 0.036 | 4.1 | 16 | **NO** | +4.90 |
| 18.0 | F1 bound 5.20 ohm | awake + hold-up recharge | 18.55 | REST alone puts the valley below V_FB0 (18.59 V) | | 0 | 0 | 0 | NO | +4.28 |
| 17.0 | F1 typ 0.84 ohm | awake, recharge inhibited | 17.52 | 1.067 | 18.49 | 0.415 | 47.6 | 181 | yes | +4.18 |
| 17.0 | F1 typ 0.84 ohm | awake + hold-up recharge | 17.52 | 1.067 | 18.49 | 0.239 | 27.4 | 104 | yes | +4.18 |
| 17.0 | F1 bound 5.20 ohm | awake, recharge inhibited | 17.52 | 0.889 | 18.33 | 0.237 | 27.2 | 103 | yes | +4.02 |
| 17.0 | F1 bound 5.20 ohm | awake + hold-up recharge | 17.52 | 0.889 | 18.33 | 0.061 | 7.0 | 27 | **NO** | +4.02 |
| 16.5 | F1 typ 0.84 ohm | awake, recharge inhibited | 17.00 | 1.130 | 18.27 | 0.478 | 54.9 | 209 | yes | +3.96 |
| 16.5 | F1 typ 0.84 ohm | awake + hold-up recharge | 17.00 | 1.130 | 18.27 | 0.302 | 34.7 | 132 | yes | +3.96 |
| 16.5 | F1 bound 5.20 ohm | awake, recharge inhibited | 17.00 | 0.991 | 17.88 | 0.339 | 39.0 | 148 | yes | +3.57 |
| 16.5 | F1 bound 5.20 ohm | awake + hold-up recharge | 17.00 | 0.991 | 17.88 | 0.163 | 18.8 | 71 | yes | +3.57 |
| 16.0 | F1 typ 0.84 ohm | awake, recharge inhibited | 16.49 | 1.130 | 18.27 | 0.478 | 54.9 | 209 | yes | +3.96 |
| 16.0 | F1 typ 0.84 ohm | awake + hold-up recharge | 16.49 | 1.130 | 18.27 | 0.302 | 34.7 | 132 | yes | +3.96 |
| 16.0 | F1 bound 5.20 ohm | awake, recharge inhibited | 16.49 | 1.095 | 17.43 | 0.443 | 50.9 | 194 | yes | +3.12 |
| 16.0 | F1 bound 5.20 ohm | awake + hold-up recharge | 16.49 | 1.095 | 17.43 | 0.267 | 30.7 | 117 | yes | +3.12 |

### 3b. TX burst while depleted (17.5 VAC, F1 bound): bus valley and LED starvation

Equilibrium rail held, a 10 ms 21 dBm burst every 200 ms (REST + burst > I_CAP, branch starved for the burst). Lowest bus during the burst vs the V_LL falling band bottom and P1(g).

| V_LL nom | Base rail W | Bus min V | V_LL falling bottom | Shed during burst? | Bus min - 14.31 |
|---|---|---|---|---|---|
| 18.0 | 0.828 | 15.62 | 17.82 | yes | +1.31 |
| 17.0 | 0.889 | 15.46 | 16.83 | yes | +1.15 |
| 16.5 | 0.991 | 15.20 | 16.33 | yes | +0.89 |
| 16.0 | 1.095 | 14.94 | 15.84 | yes | +0.63 |

## 4. P1(g) and LOWPK at 17.5 VAC with the v0.7 series path

P1(g) restated (lead #3 7634817587): bus valley >= PF max 13.91 + 0.4 = **14.31 V** in every legal state. LOWPK (Q-E23 band max 14.94 V rms-equivalent) is sensed at the terminals, ahead of F1, so only the 4.0 ohm external source drops the terminal peak. States at the cap, with 5 % TX bursts and recharge, C -20 %, R_S +5 %.

| State | F1 R | Bus min V | Margin to 14.31 | Lowest terminal peak (rms-eq) | Margin to LOWPK max 14.94 |
|---|---|---|---|---|---|
| cap, steady | typ 0.84 | 17.91 | +3.60 | 16.62 | +1.68 |
| cap, steady | bound 5.20 | 16.83 | +2.52 | 16.65 | +1.71 |
| cap + 5 % TX (B10) | typ 0.84 | 15.94 | +1.63 | 16.36 | +1.42 |
| cap + 5 % TX (B10) | bound 5.20 | 14.61 | +0.30 | 16.41 | +1.47 |
| single fault + bursts (G) [not a legal state: informational; PF/PFB trip to hold-up] | typ 0.84 | 10.08 | -4.23 | 15.46 | +0.52 |
| single fault + bursts (G) [not a legal state: informational; PF/PFB trip to hold-up] | bound 5.20 | 4.87 | -9.44 | 14.69 | -0.25 |

### 4b. Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (4.0 ohm) with the shed at the V_LL band bottom

Load before the sag: the cap (branch demanding). Shed on the instantaneous bus at the band bottom (no foldback credit); after the shed REST_MAX with a 21 dBm burst at 5 % placed anywhere (5 offsets). 12 sag phases, C -20 %/+20 %, R_S +/-5 %, F1 typ and bound. Pass = bus min >= 14.31 V (P1(g)).

| V_LL nom | Band bottom V | F1 R | Bus min V | Margin to 14.31 |
|---|---|---|---|---|
| 18.0 | 17.82 | typ 0.84 | 15.87 | +1.56 |
| 18.0 | 17.82 | bound 5.20 | 15.30 | +0.99 |
| 17.0 | 16.83 | typ 0.84 | 15.87 | +1.56 |
| 17.0 | 16.83 | bound 5.20 | 14.66 | +0.35 |
| 16.5 | 16.33 | typ 0.84 | 15.87 | +1.56 |
| 16.5 | 16.33 | bound 5.20 | 14.54 | +0.23 |

## 5. Fault currents and protection coordination (#3-2)

F1 = Schurter FST 5x20 T 0.25 A, 0034.3111.PT, R <= 5.20 ohm (drop at In), typ 0.84 ohm (IEC 60127-2 sheet 3 gates, datasheet 16.11.2026): 1.5 In >= 60 min, 2.1 In <= 120 s, 2.75 In 0.6-10 s, 4 In 0.15-3 s, 10 In 20-300 ms; melting I^2t 0.238 A^2s typ at 10 In. R_S = Vishay AC05-CS 8.2 ohm (doc 28909 Rev 05-Dec-2024; P40 5 W (AC03-CS 3 W), 8.1 short-time overload 10 x P40 for 5 s = 50 W / 250 J (AC03-CS 30 W / 150 J) with dR <= 2 % + 0.1 ohm; UL 1412 fusing 4.7-100 ohm: ~45 W -> 3-22 s, 120 W -> 0.5-7 s). PTC1 removed from the series path. Currents are the initial values from the bridge model with a resistive short; the fuse warms as it pre-arcs, which lowers the current [E, bench P-FUSE].

| Fault | Supply | Series R ohm | I rms A | x In | F1 rated clearing | R_S W | R_S energy to the F1 bound | vs AC05-CS 8.1 (50 W, 250 J) | Bridge avg A per diode |
|---|---|---|---|---|---|---|---|---|---|
| Bolted DC-side short (C_bulk, TVS, buck input) | 17.5 VAC, 4.0 ohm, R_S +5 %, F1 bound (min) | 17.81 | 0.902 | 3.61 | <= 10 s (2.75 In) | 7.0 | 70 J | within | 0.40 |
| Bolted DC-side short (C_bulk, TVS, buck input) | 17.5 VAC, 4.0 ohm, R_S -5 %, F1 0 | 11.79 | 1.363 | 5.45 | <= 3 s (4 In) | 14.5 | 43 J | within | 0.60 |
| Bolted DC-side short (C_bulk, TVS, buck input) | 24 VAC, 0.5 ohm | 8.29 | 2.723 | 10.89 | <= 0.300 s (10 In) | 57.7 | 17 J | UL 1412 safe fusing (>= 45 W) | 1.21 |
| Bolted DC-side short (C_bulk, TVS, buck input) | 33 VAC, 0.5 ohm (max) | 8.29 | 3.808 | 15.23 | <= 0.300 s (10 In) | 113.0 | 34 J | UL 1412 safe fusing (>= 45 W) | 1.70 |
| One bridge diode shorted (half-wave) | 17.5 VAC, 4.0 ohm, R_S +5 %, F1 bound (min) | 17.81 | 0.666 | 2.67 | <= 120 s (2.1 In) | 3.8 | 459 J | within P40 (continuous) | 0.42 |
| One bridge diode shorted (half-wave) | 17.5 VAC, 4.0 ohm, R_S -5 %, F1 0 | 11.79 | 1.007 | 4.03 | <= 3 s (4 In) | 7.9 | 24 J | within | 0.63 |
| One bridge diode shorted (half-wave) | 24 VAC, 0.5 ohm | 8.29 | 1.986 | 7.94 | <= 3 s (4 In) | 30.7 | 92 J | within | 1.26 |
| One bridge diode shorted (half-wave) | 33 VAC, 0.5 ohm (max) | 8.29 | 2.754 | 11.01 | <= 0.300 s (10 In) | 59.1 | 18 J | UL 1412 safe fusing (>= 45 W) | 1.74 |

Partial (resistive) faults below the bolted current, R_S at the 17.5 VAC corner:

| Band | Current A | F1 rated behaviour | R_S W (8.61 ohm) | AC03-CS P40 3 W | AC05-CS P40 5 W |
|---|---|---|---|---|---|
| 0.0-1.5 In | 0.000-0.375 | no opening required (< 1.5 In) | 0.00-1.21 | ok | ok |
| 1.5-2.1 In | 0.375-0.525 | undefined (may run > 1 h) | 1.21-2.37 | ok | ok |
| 2.1-2.75 In | 0.525-0.688 | opens <= 120 s | 2.37-4.07 | exceeds above 0.59 A | ok |
| 2.75-4.0 In | 0.688-1.000 | opens <= 10 s | 4.07-8.61 | exceeds above 0.59 A | exceeds above 0.76 A |

Inrush: I^2t 0.0485 A^2s (33 VAC, C +20 %, Gate 2a) = 20 % of F1 melting I^2t (typ, 10 In). Normal: <= 0.171 A rms (3.0 VA at 17.5 VAC) = 0.68 In; single fault 0.291 A = 1.16 In (< 1.5 In: no opening required, F1 is not a VA limiter).

## 6. PFB backup AC-loss detector (#3-1)

- Sense: |v_RC| via 2 x 15.0 k + 2.00 k per arm (R and C), BAT54C diode-OR, ratio 1/16; TLV7011 threshold 0.500 V from V_SYS (independent of REF3125 and of the ACS/LOWPK chain), band 0.476-0.524 V.
- Terminal-peak threshold: **8.4-9.8 V** peak (rms-equivalent 5.9-6.9 V).
- Lowest supported terminal peak: 17.5 VAC EMF behind 4.0 ohm, worst half-cycle at the cap: section 4 gives the rms-equivalent; the margin to the PFB top (9.8 V pk) is > 8 V.
- One-shot SN74LVC1G123, R_T 182 k 1 %, C_T 0.22 uF C0G 5 %: t_w nom 40 ms, band 30-55 ms [E: K from the SCES586 curve family; bench P-PFB measures]. Retriggered every half-cycle (8.33 ms) while AC is present.
- **Detection bound: last qualifying half-cycle peak + t_w max = 63 ms**, independent of C_bulk (330 or 560 uF), bus decay, rail draw and the ACS path. ~Q drives the HOLD_TRIP start through a diode-OR with PF (it does not pass through AC_FAIL/ACS logic), so an ACS stuck 'present' does not mask it.
- **Backup bound (P7(b) replacement): 0.063 + HOLD_TRIP 1.600 + EN off 10 us + decay 0.003 = 1.666 s** from the loss to load de-energised, at every draw and both cap fits (was 2.603 s, fails at low draw at 33 VAC).
- Burden at 33 VAC: I ~ 1.03 mA rms, P ~ 34 mW, included in section 1 (terminal current).
- Residual/ghost bound at 24 VAC with C open: the divider sees V x Z/(Z + X_c); no false 'present' if X_c >= 98 k, i.e. coupling <= **27.1 nF** [E: bridge off, worst threshold]. Bench P-PFB at 10 nF and 22 nF.
- Residual/ghost bound at 33 VAC with C open: the divider sees V x Z/(Z + X_c); no false 'present' if X_c >= 147 k, i.e. coupling <= **18.1 nF** [E: bridge off, worst threshold]. Bench P-PFB at 10 nF and 22 nF.
- Power-up: ~Q is high until the first qualifying peak (one-shot cleared at reset), so HOLD_TRIP sees 'loss' at power-up as today with AC_FAIL.

## 7. BQ25173 empty-store thermal (#6-6)

- Store at 0 V, V_BR 3.509 V (unthrottled max), I_CHG max 165 mA: P = 0.580 W; RthJA 75.2 C/W (SLUSDY6, JEDEC board) -> dT 43.6 C; local ambient 25 C -> T_J 69 C (TREG 125 C: not reached).
- Store at 0 V, V_BR 3.509 V (unthrottled max), I_CHG max 165 mA: P = 0.580 W; RthJA 75.2 C/W (SLUSDY6, JEDEC board) -> dT 43.6 C; local ambient 45 C -> T_J 89 C (TREG 125 C: not reached).
- Store at 0 V, V_BR 3.509 V (unthrottled max), I_CHG max 165 mA: P = 0.580 W; RthJA 75.2 C/W (SLUSDY6, JEDEC board) -> dT 43.6 C; local ambient 55 C -> T_J 99 C (TREG 125 C: not reached).
- Local ambient basis: 25 C room max (#6 7635318110) + enclosure rise; 45 C is the planning value [E], 55 C the sensitivity. TH2 measures it (charge-step test). Throttle FET Q90 worst 0.207 W; boost/charger never run together (U95).

## 8. Hold-up sensitivity: BT1 C and path resistance (#3-3)

holdup_e2 model (guaranteed ride 1.2 s + flash 0.6 s + persist 0.3 s at 2.019 W, eta 0.85, Eq. 4 at I_LIM min 1.7 A). R_path = BT1 ESR + Q_CELL R_DS(on). V0 = 2.37 V = ready threshold 2.39 V - ADS7953 path error 0.02 V [E], and the old Gate 1 floor 2.2725 V. Cells give the true reserve after persist (>= 25 % required) / minimum Eq. 4 margin.


V0 = 2.37 V

| C eff F \ R_path ohm | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 |
|---|---|---|---|---|---|
| 9.45 | 54 % / +396 mV | 52 % / +304 mV | 50 % / +198 mV | 47 % / +66 mV | 43 % / -127 mV **x** |
| 8.98 | 51 % / +378 mV | 49 % / +285 mV | 47 % / +175 mV | 44 % / +37 mV | 40 % / -175 mV **x** |
| 8.2 | 47 % / +344 mV | 44 % / +246 mV | 42 % / +129 mV | 39 % / -23 mV **x** | 33 % / -296 mV **x** |
| 7.6 | 42 % / +313 mV | 40 % / +210 mV | 37 % / +86 mV | 33 % / -82 mV **x** | collapse |
| 7.0 | 37 % / +274 mV | 35 % / +166 mV | 31 % / +32 mV | 27 % / -161 mV **x** | collapse |

V0 = 2.2725 V

| C eff F \ R_path ohm | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 |
|---|---|---|---|---|---|
| 9.45 | 43 % / +261 mV | 40 % / +156 mV | 37 % / +26 mV | 33 % / -159 mV **x** | collapse |
| 8.98 | 40 % / +242 mV | 37 % / +133 mV | 34 % / -2 mV **x** | 29 % / -204 mV **x** | collapse |
| 8.2 | 34 % / +204 mV | 31 % / +89 mV | 27 % / -60 mV **x** | 21 % / -309 mV **x** | collapse |
| 7.6 | 29 % / +168 mV | 25 % / +46 mV | 21 % / -116 mV **x** | 13 % / -490 mV **x** | collapse |
| 7.0 | 22 % / +125 mV **x** | 18 % / -6 mV **x** | 13 % / -191 mV **x** | collapse | collapse |

Basis: C_eff 8.2 F = 15 F x 0.9 (tolerance) x 0.7 (end of life) x 0.87 (cold) [Gate 1 derating; the Kyocera AVX SCC datasheet could not be retrieved this session, so the factors are not re-verified]. R_path 0.25 = ESR 0.15 (Gate 1: end of life x 2, cold x 1.5) + Q_CELL 0.10 (DMG2305UX max at -2.5 V). Cells marked x fail a criterion; the frontier becomes the bench acceptance limit for BT1 (P-MODE/P8: measured C and DC ESR at 0 C after aging).

## 9. Design point A at end of life with tolerances (#6-6)

Store S5 Eaton HV1840-2R7606-R 60 F: C new min 54 F (-10 %), end of life x 0.7 -> 37.8 F [E: EDLC EOL criterion]. Float min 2.470 V (BQ25173 FB -1 %, 0.1 % divider). Cut-off max 1.02 V (BUF_LOW 1.00 V + TLV7011 VIO + divider) [E]. ESR 18 mOhm x 2 (EOL) on the store current. Boost efficiency 0.85 (curves not read) and 0.80 sensitivity. A = 310 s at the 78 mA floor (180 s session + 120 s Low band + 10 s UI floor; ux-wake-buffer 4.2/5.1), awake REST, TX airtime as listed, counted in REST (no branch share while a burst is on). Floor time = usable J / net drain.

| Set point W | TX airtime | Store C F | Boost eta | Branch line W | Net drain W | Need J (310 s) | Usable J | Margin J | Floor time s |
|---|---|---|---|---|---|---|---|---|---|
| 1.232 | 5 % | 37.8 | 0.85 | 0.352 | 0.287 | 89 | 81 | -8 | 282 |
| 1.232 | 5 % | 37.8 | 0.8 | 0.352 | 0.287 | 89 | 76 | -13 | 265 |
| 1.232 | 5 % | 54.0 | 0.85 | 0.352 | 0.287 | 89 | 116 | +27 | 404 |
| 1.232 | 5 % | 54.0 | 0.8 | 0.352 | 0.287 | 89 | 109 | +20 | 380 |
| 1.232 | 2 % | 37.8 | 0.85 | 0.388 | 0.251 | 78 | 81 | +3 | 322 |
| 1.232 | 2 % | 37.8 | 0.8 | 0.388 | 0.251 | 78 | 76 | -2 | 303 |
| 1.232 | 2 % | 54.0 | 0.85 | 0.388 | 0.251 | 78 | 116 | +38 | 461 |
| 1.232 | 2 % | 54.0 | 0.8 | 0.388 | 0.251 | 78 | 109 | +31 | 434 |
| 1.208 | 5 % | 37.8 | 0.85 | 0.334 | 0.305 | 95 | 81 | -14 | 265 |
| 1.208 | 5 % | 37.8 | 0.8 | 0.334 | 0.305 | 95 | 76 | -19 | 249 |
| 1.208 | 5 % | 54.0 | 0.85 | 0.334 | 0.305 | 95 | 116 | +21 | 379 |
| 1.208 | 5 % | 54.0 | 0.8 | 0.334 | 0.305 | 95 | 109 | +14 | 356 |
| 1.208 | 2 % | 37.8 | 0.85 | 0.369 | 0.270 | 84 | 81 | -3 | 300 |
| 1.208 | 2 % | 37.8 | 0.8 | 0.369 | 0.270 | 84 | 76 | -8 | 282 |
| 1.208 | 2 % | 54.0 | 0.85 | 0.369 | 0.270 | 84 | 116 | +32 | 429 |
| 1.208 | 2 % | 54.0 | 0.8 | 0.369 | 0.270 | 84 | 109 | +25 | 403 |
| 1.260 | 5 % | 37.8 | 0.85 | 0.375 | 0.264 | 82 | 81 | -1 | 306 |
| 1.260 | 5 % | 37.8 | 0.8 | 0.375 | 0.264 | 82 | 76 | -6 | 288 |
| 1.260 | 5 % | 54.0 | 0.85 | 0.375 | 0.264 | 82 | 116 | +34 | 438 |
| 1.260 | 5 % | 54.0 | 0.8 | 0.375 | 0.264 | 82 | 109 | +27 | 412 |
| 1.260 | 2 % | 37.8 | 0.85 | 0.410 | 0.229 | 71 | 81 | +10 | 354 |
| 1.260 | 2 % | 37.8 | 0.8 | 0.410 | 0.229 | 71 | 76 | +5 | 333 |
| 1.260 | 2 % | 54.0 | 0.85 | 0.410 | 0.229 | 71 | 116 | +45 | 506 |
| 1.260 | 2 % | 54.0 | 0.8 | 0.410 | 0.229 | 71 | 109 | +38 | 476 |
| 1.280 | 5 % | 37.8 | 0.85 | 0.391 | 0.248 | 77 | 81 | +4 | 326 |
| 1.280 | 5 % | 37.8 | 0.8 | 0.391 | 0.248 | 77 | 76 | -1 | 307 |
| 1.280 | 5 % | 54.0 | 0.85 | 0.391 | 0.248 | 77 | 116 | +39 | 467 |
| 1.280 | 5 % | 54.0 | 0.8 | 0.391 | 0.248 | 77 | 109 | +32 | 439 |
| 1.280 | 2 % | 37.8 | 0.85 | 0.426 | 0.213 | 66 | 81 | +15 | 381 |
| 1.280 | 2 % | 37.8 | 0.8 | 0.426 | 0.213 | 66 | 76 | +10 | 358 |
| 1.280 | 2 % | 54.0 | 0.85 | 0.426 | 0.213 | 66 | 116 | +50 | 545 |
| 1.280 | 2 % | 54.0 | 0.8 | 0.426 | 0.213 | 66 | 109 | +43 | 512 |
| 1.300 | 5 % | 37.8 | 0.85 | 0.407 | 0.232 | 72 | 81 | +9 | 349 |
| 1.300 | 5 % | 37.8 | 0.8 | 0.407 | 0.232 | 72 | 76 | +4 | 328 |
| 1.300 | 5 % | 54.0 | 0.85 | 0.407 | 0.232 | 72 | 116 | +44 | 499 |
| 1.300 | 5 % | 54.0 | 0.8 | 0.407 | 0.232 | 72 | 109 | +37 | 470 |
| 1.300 | 2 % | 37.8 | 0.85 | 0.442 | 0.197 | 61 | 81 | +20 | 412 |
| 1.300 | 2 % | 37.8 | 0.8 | 0.442 | 0.197 | 61 | 76 | +15 | 388 |
| 1.300 | 2 % | 54.0 | 0.85 | 0.442 | 0.197 | 61 | 116 | +55 | 589 |
| 1.300 | 2 % | 54.0 | 0.8 | 0.442 | 0.197 | 61 | 109 | +48 | 554 |

_job 02-rework: 78 s on 4 cores, commit fe6348a, run https://github.com/sslivins/thermostat/actions/runs/49469581867_
