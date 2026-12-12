# Gate 2a delta round 2 models (round2.py)

Calculations, not measurements. Python 3.12.16, 100 steps/cycle for section 3, 60 Hz, set point 1.300 W, F1 FST T 0.25 A (0034.3111).

## 1. Hold-up thresholds on true OCV (#3-3)

holdup_e2 model: ride 1.2 s + flash 0.6 s + persist 0.3 s at FULL 2.019 W (includes 21 dBm TX continuously, so optional traffic is inside), eta 0.85, Eq. 4 at I_LIM min 1.7 A, cut-off 1.75 V. Reserve = usable energy left after persist / usable energy at V0 (>= 25 % required).

Measured-to-true margin (measured reads high, worst case): sense 20.0 + charge I.R 12.5 + relaxation 10.0 [E] + latency 1.0 = **43.5 mV**. The 84 mJ UI-branch draw before MODE is bulk-only (UI branch on VBUCK upstream of the TPS61094; forced-buck mode does not discharge the cell), so no cell debit is added.

Old point for reference (v0.7): V0 2.2725 V true, 7.6 F / 0.25 ohm: reserve 25.26 %, Eq. 4 +46 mV, energy over the 25 % floor +20.6 mJ.

### 1a. Minimum true V0 (off / continue floor) by criterion

| C_eff F / R_path ohm | bare: reserve >= 25 %, Eq. 4 >= 0 | margin M1: reserve >= 30 %, Eq. 4 >= +50 mV | margin M2: reserve >= 25 % + 1.0 J, Eq. 4 >= +50 mV |
|---|---|---|---|
| 8.2 / 0.20 | 2.2199 V | 2.2474 V | 2.2870 V |
| 8.2 / 0.25 | 2.2392 V | 2.2666 V | 2.3035 V |
| 8.2 / 0.30 | 2.3013 V | 2.3268 V | 2.3268 V |
| 7.6 / 0.20 | 2.2513 V | 2.2804 V | 2.3226 V |
| 7.6 / 0.25 | 2.2711 V | 2.3000 V | 2.3394 V |
| 7.6 / 0.30 | 2.3259 V | 2.3511 V | 2.3589 V |
| 7.0 / 0.20 | 2.2874 V | 2.3183 V | 2.3634 V |
| 7.0 / 0.25 | 2.3077 V | 2.3384 V | 2.3805 V |
| 7.0 / 0.30 | 2.3543 V | 2.3790 V | 2.4002 V |

### 1b. Thresholds (measured) for the chosen floor

Ready must be reachable from the worst float: VCHG min 2.450 V true; a correct-but-low reading (-20 mV) of a floated cell is 2.430 V, so **measured ready <= 2.430 V**. Hysteresis (admit - off) >= 90 mV (v0.7 chatter bound: 32.5 mV + margin).

- true floor 2.300 V -> measured off 2.3435 V, admission/ready >= 2.4335 V: **exceeds the reachable ready**
- true floor 2.310 V -> measured off 2.3535 V, admission/ready >= 2.4435 V: **exceeds the reachable ready**
- true floor 2.320 V -> measured off 2.3635 V, admission/ready >= 2.4535 V: **exceeds the reachable ready**

| Chosen | True floor V | Measured off (existing outputs open) | Measured admission (= ready) | Hysteresis | Minimum C_eff at 0.25 ohm for M1 | for M2 | for bare |
|---|---|---|---|---|---|---|---|
| v0.8 | 2.2915 | 2.335 V | 2.425 V | 90 mV | 7.75 F | 8.42 F | 7.25 F |

Check at the chosen floor (true V0 = floor, i.e. the worst cell a running output can still have):

| C_eff F / R_path ohm | reserve | Eq. 4 min margin | energy over 25 % floor | M1 | M2 |
|---|---|---|---|---|---|
| 8.2 / 0.20 | 36.9 % | +232 mV | +1067 mJ | ok | ok |
| 8.2 / 0.25 | 34.1 % | +121 mV | +812 mJ | ok | x |
| 8.2 / 0.30 | 30.4 % | -20 mV | +484 mJ | x | x |
| 7.8 / 0.20 | 33.6 % | +209 mV | +731 mJ | ok | x |
| 7.8 / 0.25 | 30.5 % | +94 mV | +470 mJ | ok | x |
| 7.8 / 0.30 | 26.5 % | -54 mV | +131 mJ | x | x |
| 7.6 / 0.20 | 31.8 % | +197 mV | +562 mJ | ok | x |
| 7.6 / 0.25 | 28.6 % | +80 mV | +298 mJ | x | x |
| 7.6 / 0.30 | 24.4 % | -73 mV | -48 mJ | x | x |
| 7.3 / 0.20 | 28.9 % | +177 mV | +308 mJ | x | x |
| 7.3 / 0.25 | 25.5 % | +56 mV | +39 mJ | x | x |
| 7.3 / 0.30 | 21.0 % | -105 mV | -318 mJ | x | x |

Admission check (a new output closes at measured >= admission, i.e. true >= admission - margin):
true 2.3815 V at 7.6 F / 0.25 ohm: reserve 41.3 %, Eq. 4 +228 mV, +1620 mJ over the floor.

## 2. PFB C-open residual, series-RC magnitude (#3-1)

Lowest detection threshold at the terminals: 0.476 V x 16 + bridge 0.60 + BAT54C 0.15 = **8.37 V peak** (v0.7 rework.out section 6, unchanged). Sense arm R_PFB 32 k.

Coupled source behind a stray C_c into the R_PFB arm (C wire open): |v_arm| = V_pk x wRC / sqrt(1 + (wRC)^2) (series-RC magnitude; v0.7 used R/(R + X_c), which is not the phasor magnitude).

| Supply | V_pk | k = threshold / V_pk | C_c limit (series-RC magnitude) | v0.7 value (R/(R+Xc)) |
|---|---|---|---|---|
| 17.5 VAC | 24.7 V | 0.3380 | **29.8 nF** | 42.3 nF |
| 24.0 VAC | 33.9 V | 0.2465 | **21.1 nF** | 27.1 nF |
| 26.4 VAC | 37.3 V | 0.2241 | **19.1 nF** | 23.9 nF |
| 30.0 VAC | 42.4 V | 0.1972 | **16.7 nF** | 20.4 nF |
| 33.0 VAC | 46.7 V | 0.1793 | **15.1 nF** | 18.1 nF |

The series-RC magnitude gives a slightly *smaller* allowable coupling than v0.7 (k is small, so wRC ~ k(1 + k^2/2) vs k/(1 - k)); the governing limit is at 33 VAC. Rectifier/clamp effects and the admissible residual envelope with exact pin connections are Gate 2b hold H-PFB. Bench P-PFB injects 10 nF (pass, no false 'present') and 22 nF (above the limit: record only).

## 3. R_S partial-fault bound (O18): thermal replica + SCR crowbar

Replica: filtered R_S power P_rep = LPF(i_RS^2 x R_S), first order, tau 10 s (sensed across R_S, AC side; pin level Gate 2b). Trip band 1.0-1.4 W (nom 1.2). Trip fires a latching SCR crowbar (ST TS820-600B, DS2118 Rev 9) across C_bulk, which turns any partial fault into the bolted short that F1 is coordinated for. R_S = AC05-CS 8.2 ohm (+5 % hot).

### 3a. No false trip: replica peak in normal and in-scope fault operation (40 s from the event)

| Supply | Mode | Worst replica peak W | Worst first-second R_S energy J | Replica at 40 s W | Margin to trip min |
|---|---|---|---|---|---|
| 17.5 VAC | normal | 0.216 | 0.29 | 0.215 | +0.784 W |
| 17.5 VAC | in-scope UI fault (TPS2553 I_OS) | 0.659 | 0.76 | 0.658 | +0.341 W |
| 24.0 VAC | normal | 0.127 | 0.29 | 0.126 | +0.873 W |
| 24.0 VAC | in-scope UI fault (TPS2553 I_OS) | 0.329 | 0.51 | 0.328 | +0.671 W |
| 33.0 VAC | normal | 0.076 | 0.38 | 0.076 | +0.924 W |
| 33.0 VAC | in-scope UI fault (TPS2553 I_OS) | 0.191 | 0.51 | 0.191 | +0.809 W |

Worst normal 0.216 W, worst in-scope fault 0.659 W, against trip min 1.0 W.

### 3b. Partial faults: time to trip and R_S energy (trip at the band top, worst)

| Fault R_S power P_f (W) | t_trip (s) at 1.4 W | R_S energy to trip (J) | then crowbar |
|---|---|---|---|
| 1.39 | none (bounded at <= 1.4 W continuous) | - | - |
| 1.5 | 27.1 | 41 | yes |
| 2.0 | 12.0 | 24 | yes |
| 2.26 | 9.7 | 22 | yes |
| 3.0 | 6.3 | 19 | yes |
| 3.88 | 4.5 | 17 | yes |
| 4.07 | 4.2 | 17 | yes |
| 5.0 | 3.3 | 16 | yes |
| 7.0 | 2.2 | 16 | yes |

Worst continuous R_S power without a trip: **1.4 W** = 28 % of P40 5 W. Vishay 28909 publishes no surface/hot-spot temperature; derating 100 % at 40 C to 0 at 200 C implies a hot-spot rise of about 32 K/W at rating [E, inference from the derating line only], i.e. ~45 K at 1.4 W. Surface/nearest-plastic temperature is bench P-RS.

### 3c. Crowbar: bolted short through the SCR, F1 coordination and SCR stress

| Supply | Source R | F1 R | I rms A | x In | F1 gate (IEC 60127-2 sheet 3) | R_S W | R_S energy to the gate J | I_pk A | I^2t to the gate A^2s | TS820 I_TSM 73 A / I^2t 24.5 |
|---|---|---|---|---|---|---|---|---|---|---|
| 17.5 VAC | 4.0 | 5.20 | 0.863 | 3.45 | <= 10 s (2.75 In) | 6.4 | 64 | 1.26 | 7.44 | ok |
| 17.5 VAC | 4.0 | 0.00 | 1.220 | 4.88 | <= 3 s (4 In) | 12.8 | 38 | 1.77 | 4.46 | ok |
| 24.0 VAC | 0.5 | 0.00 | 2.647 | 10.59 | <= 0.300 s (10 In) | 54.6 | 16 | 3.82 | 2.10 | ok |
| 33.0 VAC | 0.5 | 0.00 | 3.737 | 14.95 | <= 0.300 s (10 In) | 108.8 | 33 | 5.36 | 4.19 | ok |

The TS820 I^2t 24.5 A^2s is the 8.3 ms fusing value; the steady SCR current here (<= 3.9 A rms) is inside the 8 A rms on-state rating, so the I^2t column is a conservative cross-check, not the governing limit. Half-wave (one bridge diode short) + crowbar: the healthy half conducts through the SCR, the shorted half line-to-line through R_S, so the bolted row bounds it.

Total R_S energy bound, worst partial fault at 17.5 VAC (F1 bound): fault just above the band top, then crowbar to the 10 s gate:
- P_f 4.07 W (2.75 In, the v0.7 unbounded case): trip 4.2 s, 17 J; crowbar 6.4 W for <= 10 s, 64 J; **total <= 81 J in <= 14 s**, then F1 open.
- Slowest trip just above the band: P_f 1.45 W trips in 34 s; below the band R_S stays <= 1.4 W indefinitely (bounded by power, not time).

## 4. PFB one-shot polarity (SN74LVC1G123, Q only on pin 5; TI SCES586E Table 4-1)

| Condition | CLR | B (TLV7011 out) | Q (pin 5) = PFB_OK | RUN_ON_AC = AC_OK & PF_OK & PFB_OK | MODE = not RUN_ON_AC | HOLD_TRIP start |
|---|---|---|---|---|---|---|
| Power-up / reset (CLR from SUP_OK low) | 0 | x | 0 | 0 | 1 (buck-forced, hold-up) | yes |
| AC present, peaks every 8.33 ms | 1 | pulses | 1 | AC_OK & PF_OK | not RUN_ON_AC | when RUN_ON_AC falls |
| AC lost: no qualifying peak for t_w (30-55 ms) | 1 | 0 | 0 | 0 | 1 (buck-forced, hold-up) | yes |
| Comparator output stuck low | 1 | 0 | 0 | 0 | 1 (buck-forced, hold-up) | yes |
| Comparator output stuck high (no edges) | 1 | 1 | 0 | 0 | 1 (buck-forced, hold-up) | yes |
| One-shot unpowered / Q stuck low | x | x | 0 | 0 | 1 (buck-forced, hold-up) | yes |

Fail-off: every PFB default and every stuck state except 'Q stuck high' gives loss. Q stuck high leaves the primary AC_FAIL/PF path (single fault, not masked). B is rising-edge triggered with A tied low, so a stuck-high comparator does not retrigger and Q times out to 0.

## 5. L5: degraded UI that urgent TX cannot interrupt (17.5 VAC EMF / 4.0 ohm, F1 bound, C -20 %, R_S +5 %)

Hardware sheds the branch (LL_SHED) on the instantaneous bus below V_LL; worst (highest) threshold 16.62 V. With the UI store empty the LED is then dark until the firmware re-arm, which is the blanking L5 forbids. The LED is held at a fixed degraded level (branch W from the UX 21 mA ~ 80 cd/m2 point [E]); a 21 dBm burst adds 1.341 W rail for 10 ms every 200 ms (5 %). The table gives the bus minimum with the burst and the largest burst increment that keeps the bus above the shed threshold.

| F1 | REST state | LED level | Branch W | Base rail W | Bus min, 21 dBm burst | Shed? | Max burst increment without shed (W rail) | as % of the 21 dBm increment |
|---|---|---|---|---|---|---|---|---|
| bound 5.20 | hold-up recharge inhibited (CHG_INH) | 45 cd/m2 (11.8 mA) | 0.103 | 0.755 | 16.04 | yes | 1.088 | 81 % |
| bound 5.20 | hold-up recharge inhibited (CHG_INH) | 71 cd/m2 (18.6 mA) | 0.162 | 0.814 | 15.75 | yes | 0.962 | 72 % |
| bound 5.20 | hold-up recharging | 45 cd/m2 (11.8 mA) | 0.103 | 0.931 | 15.17 | yes | 0.716 | 53 % |
| bound 5.20 | hold-up recharging | 71 cd/m2 (18.6 mA) | 0.162 | 0.990 | 14.88 | yes | 0.592 | 44 % |
| typ 0.84 | hold-up recharge inhibited (CHG_INH) | 45 cd/m2 (11.8 mA) | 0.103 | 0.755 | 16.96 | no | 1.504 | 112 % |
| typ 0.84 | hold-up recharge inhibited (CHG_INH) | 71 cd/m2 (18.6 mA) | 0.162 | 0.814 | 16.73 | no | 1.394 | 104 % |
| typ 0.84 | hold-up recharging | 45 cd/m2 (11.8 mA) | 0.103 | 0.931 | 16.28 | yes | 1.182 | 88 % |
| typ 0.84 | hold-up recharging | 71 cd/m2 (18.6 mA) | 0.162 | 0.990 | 16.05 | yes | 1.074 | 80 % |

Read-out: where the 21 dBm burst sheds, the ruled L5 (no blanking during urgent TX at >= 45 cd/m2) is not met by the hardware alone at this corner; the max-increment column is the attainable urgent-TX burst.

## 6. L5 ruling (a) + (d): urgent-TX cap constant and the UI-store reserve

Corner as section 5 (17.5 VAC EMF / 4.0 ohm, F1 bound 5.20 ohm, C -20 %, R_S +5 %, shed at the band top 16.62 V). Degraded session: hold-up recharge inhibited (CHG_INH held, ruling (a)), LED fixed at 45 cd/m2 (11.8 mA, branch 0.103 W). The burst increment is the FULL TX rail power TX_mA(I) = I x 3.3 x 1.10 (section 5 subtracted TXAVG once more; this section does not). Bursts repeat every 200 ms.

### 6a. Largest TX current with no shed vs burst length

| Burst length | Duty | LED level | Max increment W | Max TX current mA (3.3 V, typ, +10 % in the W) |
|---|---|---|---|---|
| 2.5 ms | 1.2 % | 45 cd/m2 | >= 1.600 | >= 441 |
| 5 ms | 2.5 % | 45 cd/m2 | >= 1.600 | >= 441 |
| 10 ms | 5.0 % | 45 cd/m2 | 1.088 | 300 |
| 20 ms | 10.0 % | 45 cd/m2 | 0.709 | 195 |
| 50 ms | 25.0 % | 45 cd/m2 | 0.548 | 151 |
| continuous | 100.0 % | 45 cd/m2 | 0.524 | 144 |
| 2.5 ms | 1.2 % | 71 cd/m2 | >= 1.600 | >= 441 |
| 5 ms | 2.5 % | 71 cd/m2 | >= 1.600 | >= 441 |
| 10 ms | 5.0 % | 71 cd/m2 | 0.962 | 265 |
| 20 ms | 10.0 % | 71 cd/m2 | 0.627 | 173 |
| 50 ms | 25.0 % | 71 cd/m2 | 0.485 | 134 |
| continuous | 100.0 % | 71 cd/m2 | 0.465 | 128 |

### 6b. ESP32-S31 datasheet rows against the 10 ms and continuous limits (45 cd/m2, CHG_INH)

| Radio | Mode | dBm | Peak mA (DS v0.6) | Increment W | Bus min 10 ms V | No shed 10 ms? | Bus min continuous V | No shed continuous? |
|---|---|---|---|---|---|---|---|---|
| Wi-Fi | 802.11b 1 Mbps DSSS | 21 | 377 | 1.369 | 15.98 | **NO** | 12.47 | **NO** |
| Wi-Fi | 802.11g 54 Mbps OFDM | 18 | 297 | 1.078 | 16.64 | yes | 14.04 | **NO** |
| Wi-Fi | 802.11n HT20 MCS7 | 18 | 299 | 1.085 | 16.63 | yes | 14.00 | **NO** |
| Wi-Fi | 802.11n HT40 MCS7 | 17 | 300 | 1.089 | 16.62 | **NO** | 13.98 | **NO** |
| Wi-Fi | 802.11ax MCS9 | 15 | 265 | 0.962 | 16.90 | yes | 14.61 | **NO** |
| BLE | LE | 20 | 340 | 1.234 | 16.29 | **NO** | 13.23 | **NO** |
| BLE | LE | 11 | 225 | 0.817 | 17.22 | yes | 15.30 | **NO** |
| BLE | LE | 0 | 160 | 0.581 | 17.72 | yes | 16.37 | **NO** |
| 802.15.4 |  | 19 | 310 | 1.125 | 16.54 | **NO** | 13.80 | **NO** |
| 802.15.4 |  | 13 | 230 | 0.835 | 17.18 | yes | 15.21 | **NO** |
| 802.15.4 |  | 1 | 170 | 0.617 | 17.65 | yes | 16.21 | **NO** |

### 6c. Highest level with no shed (linear interpolation between datasheet rows [E])

| Radio | 10 ms bursts | Continuous |
|---|---|---|
| Wi-Fi (OFDM rows; 802.11b excluded) | 18.0 dBm | none (below the lowest row) |
| BLE | 16.9 dBm | none (below the lowest row) |
| 802.15.4 | 18.2 dBm | none (below the lowest row) |

Max current: 300 mA (10 ms) and 144 mA (continuous). 802.11b at 21 dBm (1.369 W) has no datasheet row below 21 dBm, so its current at a capped level is unknown.

### 6d. UI-store reserve through the worst-case shed and re-arm

- LED at 45 cd/m2: 11.8 mA x 6.8 V / 0.83 = 0.0968 W at V_BR; from the store through the boost at eta 0.8: **0.1210 W** (119 mA at 1.02 V; ESR loss 0.51 mW at 36 mOhm).
- Shed timeline: LL_OK low <= 43 ms (burst + 2 cycles [E]), firmware qualify 100 ms, re-arm within 150 ms -> **293 ms** (FW-L5-REARM); sizing basis 1.0 s.
- Store energy per shed: 0.035 J (firmware bound), 0.121 J (1 s basis).
- Reserve floor: 0.5 J above the cut-off at EOL C 37.8 F needs V_true >= 1.0329 V. Firmware entry threshold on CH13 (measured, +20 mV error): **V_RES = 1.06 V**.
- Reserve held at V_RES: **0.779 J** min (EOL C, reads 20 mV high) to 6.490 J max (new C max, reads low). Delivered at V_BR >= 0.623 J. Covers **6.4 sheds** at the 1 s basis, 21.9 at the firmware bound, with no recharge between them.
- Boost input at the floor 119 mA << TPS61021A switch limit; input range 0.5-4.4 V (SLVSDM0) covers 1.02 V.
- Reserve recharge between sheds (store at the floor, F1 bound, CHG_INH): equilibrium branch 0.348 W, LED 0.103 W, surplus 0.246 W -> charger 70 mA (linear; I_CHG min 135 mA), x 50 % pulse duty [E] -> 0.036 W into the store: one 1 s-basis shed refilled in **3.3 s**.
- Design point A at 1.232 W, 5 % TX, EOL C, eta 0.80: net drain 0.287 W; the session now ends at V_RES (worst, reads low: 2.381 J held back) -> A shorter by **6.6 s**.
- Design point A at 1.300 W, 5 % TX, EOL C, eta 0.80: net drain 0.232 W; the session now ends at V_RES (worst, reads low: 2.381 J held back) -> A shorter by **8.2 s**.

### 6e. Ruled constants (lead, #3, option 1) checked at the corner, 10 ms bursts, 45 cd/m2, CHG_INH

| Constant | dBm | Current at the cap mA [E: interpolated between DS rows] | Increment W | Bus min V | Margin to 16.62 V | Current margin to the 10 ms limit |
|---|---|---|---|---|---|---|
| TX_URGENT_MAX_DBM_WIFI (OFDM, HT20, 11b off) | 17 | 286 | 1.039 | 16.73 | +0.110 V | +4.5 % |
| TX_URGENT_MAX_DBM_154 | 17 | 283 | 1.028 | 16.75 | +0.134 V | +5.5 % |
| TX_URGENT_MAX_DBM_BLE | 16 | 289 | 1.049 | 16.71 | +0.089 V | +3.6 % |
| fallback option 2 (all radios), BLE row | 16 | 289 | 1.049 | 16.71 | +0.089 V | +3.6 % |
| Wi-Fi HT20 at 18 (datasheet row, upper check) | 18 | 299 | 1.085 | 16.63 | +0.007 V | +0.3 % |

Wi-Fi at 17 dBm interpolates between the 802.11ax MCS9 @ 15 and 802.11g @ 18 rows (mixed modes) [E]; P-QB4 measures the real peak current at each cap.

Stop rule (cap below 17 dBm on the 10 ms basis): **TRIGGERED** (Wi-Fi 18.0, BLE 16.9, 802.15.4 18.2 dBm). Lead ruling on #3 after 7640528565: option 1, BLE 16 dBm exception accepted; fallback option 2 (16 dBm all radios) if the IDF APIs are missing.
