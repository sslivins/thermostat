# Gate 2a delta round 3 models (round3.py)

Calculations, not measurements. Python 3.12.16, 400 steps/cycle, 60 Hz, set point 1.300 W, F1 FST T 0.25 A (0034.3111).

## 1. L5: dynamic UI-branch model, full phase sweep, zero-store entry (finding 2)

Corner: 17.5 VAC EMF / 4.0 ohm, F1 bound 5.20 ohm, R_S +5 %, C_bulk -20 %, 400 steps/cycle, 60 Hz. LL_SHED on the instantaneous bus at the band top **16.6188 V**; a shed latches the branch off for the rest of the run (counted as a failure). Throttle: total buck-output current <= I_CAP,min 351.9 mA x foldback(bus), foldback zero 17.002 V, full 18.002 V, on the bus filtered with tau_f; the branch gets the remainder after REST + radio, following its target with tau_thr (INA186/OPA388/Q90 loop [E, H-L5b]). V_BR node: branch current-limited below 3.3 V, LED driver input 96.8 mW constant power (45 cd/m2, 11.8 mA), charger BQ25173 at I_CHG max 165 mA gated by U95 (on > 3.22 V, off < 3.17 V), boost TPS61021A holds V_BR >= V_SUP,min 2.919 V only when the store is >= V_CUT (else BUF_LOW: boost off). **UI-store charging inhibited for the whole degraded session (UI_CHG_INH, new; round-3 design)** except where a row says otherwise. REST = awake, CHG_INH held, radio idle = 0.652 W. Radio-active blocks (TX, RX or scan, any radio) at the datasheet row current x 3.3 V x 1.10, repeated every 200 ms; first block start swept over 24 points of the 16.67 ms line cycle (200 ms = 12 cycles, so each run has one fixed phase). Simulated 1.0-2.2 s.

Pass at zero store (no reserve) = no shed AND V_BR >= 2.70 V (TPS61169 V_IN min [verify SLVSB66]). With the store >= V_CUT the boost holds V_BR, so pass = no shed.

### 1a0. Counterexample: UI-store charger left active (round-2 design), zero store, C_VBR 1000 uF

| Row | Pattern | Basis | Worst bus margin V | Shed? |
|---|---|---|---|---|
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 5 ms | bus-side (VBUCK max) | -0.018 (20) | **yes** |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 5 ms | LED-side (VBUCK min) | +0.015 (8) | no |
| 802.15.4 19 dBm row (bounds 17) | 1 x 5 ms | bus-side (VBUCK max) | -0.074 (20) | **yes** |
| 802.15.4 19 dBm row (bounds 17) | 1 x 5 ms | LED-side (VBUCK min) | -0.040 (20) | **yes** |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 5 ms | bus-side (VBUCK max) | -0.226 (20) | **yes** |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 5 ms | LED-side (VBUCK min) | -0.192 (8) | **yes** |

With the charger taking the surplus, the bus sits at the foldback equilibrium (valley ~17.8 V) before each block, so even a 5 ms block at the Wi-Fi row sheds at some phases although the throttle cuts the branch to zero within the block. Hence UI_CHG_INH: in a degraded session the bus keeps its no-charger headroom.

### 1a. Radio pattern x row current, zero store, UI_CHG_INH, C_VBR 1000 uF, tau_thr 0.2 ms, tau_f 1 ms

| Row | Pattern | Converter basis | Worst bus margin to shed V (phase) | Min V_BR V (phase) | Shed? | V_BR >= 2.70? | Pass |
|---|---|---|---|---|---|---|---|
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 5 ms | bus-side (VBUCK max) | +0.965 (19) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 5 ms | LED-side (VBUCK min) | +0.981 (18) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 5 ms, gap 50 ms | bus-side (VBUCK max) | +0.920 (19) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 5 ms, gap 50 ms | LED-side (VBUCK min) | +0.933 (18) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 5 ms, gap 95 ms | bus-side (VBUCK max) | +0.953 (14) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 5 ms, gap 95 ms | LED-side (VBUCK min) | +0.974 (14) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | bus-side (VBUCK max) | +0.156 (1) | 2.906 (11) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | LED-side (VBUCK min) | +0.165 (1) | 2.904 (11) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | bus-side (VBUCK max) | +0.919 (6) | 3.163 (0) | no | yes | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | LED-side (VBUCK min) | +0.931 (6) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 5 ms | bus-side (VBUCK max) | +0.918 (19) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 5 ms | LED-side (VBUCK min) | +0.931 (18) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 5 ms, gap 50 ms | bus-side (VBUCK max) | +0.865 (18) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 5 ms, gap 50 ms | LED-side (VBUCK min) | +0.883 (18) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 5 ms, gap 95 ms | bus-side (VBUCK max) | +0.906 (14) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 5 ms, gap 95 ms | LED-side (VBUCK min) | +0.927 (14) | 3.163 (0) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | bus-side (VBUCK max) | +0.064 (1) | 2.896 (11) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | LED-side (VBUCK min) | +0.073 (1) | 2.895 (11) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | bus-side (VBUCK max) | +0.863 (6) | 3.163 (21) | no | yes | pass |
| 802.15.4 19 dBm row (bounds 17) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | LED-side (VBUCK min) | +0.881 (6) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 5 ms | bus-side (VBUCK max) | +0.780 (18) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 5 ms | LED-side (VBUCK min) | +0.796 (18) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 5 ms, gap 50 ms | bus-side (VBUCK max) | +0.723 (18) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 5 ms, gap 50 ms | LED-side (VBUCK min) | +0.741 (18) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 5 ms, gap 95 ms | bus-side (VBUCK max) | +0.776 (18) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 5 ms, gap 95 ms | LED-side (VBUCK min) | +0.795 (18) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | bus-side (VBUCK max) | -0.190 (13) | 2.869 (22) | **yes** | yes | **FAIL** |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | LED-side (VBUCK min) | -0.181 (13) | 2.868 (10) | **yes** | yes | **FAIL** |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | bus-side (VBUCK max) | +0.722 (6) | 3.163 (21) | no | yes | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | LED-side (VBUCK min) | +0.740 (6) | 3.162 (21) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 1 x 5 ms | bus-side (VBUCK max) | +0.636 (18) | 3.162 (21) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 1 x 5 ms | LED-side (VBUCK min) | +0.655 (18) | 3.162 (21) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 2 x 5 ms, gap 50 ms | bus-side (VBUCK max) | +0.596 (18) | 3.145 (20) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 2 x 5 ms, gap 50 ms | LED-side (VBUCK min) | +0.614 (18) | 3.143 (20) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 2 x 5 ms, gap 95 ms | bus-side (VBUCK max) | +0.635 (18) | 3.162 (21) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 2 x 5 ms, gap 95 ms | LED-side (VBUCK min) | +0.654 (18) | 3.162 (21) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | bus-side (VBUCK max) | -0.506 (13) | 2.839 (21) | **yes** | yes | **FAIL** |
| 802.11b 21 dBm (prohibited: 11b off) | 1 x 10 ms (round-2 FW-TX1 worst; now prohibited) | LED-side (VBUCK min) | -0.497 (1) | 2.837 (21) | **yes** | yes | **FAIL** |
| 802.11b 21 dBm (prohibited: 11b off) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | bus-side (VBUCK max) | +0.594 (6) | 3.144 (8) | no | yes | pass |
| 802.11b 21 dBm (prohibited: 11b off) | 3 x 5 ms, gap 50 ms (15 ms/200 ms; prohibited) | LED-side (VBUCK min) | +0.612 (6) | 3.142 (20) | no | yes | pass |

### 1b. C_VBR needed at zero store (legal pattern 2 x 5 ms, gap 50 ms; LED-side basis)

| C_VBR | Row 299 mA min V_BR | Row 310 | Row 340 | All >= 2.70? |
|---|---|---|---|---|
| 220 uF | 2.619 | 2.619 | 2.617 | no |
| 470 uF | 3.001 | 3.001 | 3.000 | yes |
| 680 uF | 3.096 | 3.096 | 3.096 | yes |
| 1000 uF | 3.163 | 3.163 | 3.163 | yes |
| 1500 uF | 3.209 | 3.209 | 3.209 | yes |

### 1c. Loop-speed sensitivity (2 x 5 ms gap 50, row 340 mA, zero store, C_VBR 1000 uF)

| tau_thr | tau_f | Basis | Bus margin V | Min V_BR V | Pass |
|---|---|---|---|---|---|
| 0.2 ms | 1 ms | bus-side (VBUCK max) | +0.723 | 3.163 | pass |
| 0.2 ms | 1 ms | LED-side (VBUCK min) | +0.741 | 3.163 | pass |
| 0.2 ms | 5 ms | bus-side (VBUCK max) | +0.718 | 3.163 | pass |
| 0.2 ms | 5 ms | LED-side (VBUCK min) | +0.737 | 3.163 | pass |
| 1 ms | 1 ms | bus-side (VBUCK max) | +0.732 | 3.224 | pass |
| 1 ms | 1 ms | LED-side (VBUCK min) | +0.752 | 3.222 | pass |
| 1 ms | 5 ms | bus-side (VBUCK max) | +0.730 | 3.226 | pass |
| 1 ms | 5 ms | LED-side (VBUCK min) | +0.743 | 3.225 | pass |
| 3 ms | 1 ms | bus-side (VBUCK max) | +0.685 | 3.300 | pass |
| 3 ms | 1 ms | LED-side (VBUCK min) | +0.702 | 3.300 | pass |
| 3 ms | 5 ms | bus-side (VBUCK max) | +0.685 | 3.300 | pass |
| 3 ms | 5 ms | LED-side (VBUCK min) | +0.702 | 3.300 | pass |

### 1d. RX between blocks (counterexamples for the rule), row 299 mA, 2 x 5 ms gap 50, zero store, C_VBR 1000 uF

| Continuous load between blocks | Basis | Bus margin V | Min V_BR V | Pass |
|---|---|---|---|---|
| Wi-Fi RX 117 mA (PS_NONE / listen) | bus-side (VBUCK max) | -0.229 | 2.498 | **FAIL** |
| Wi-Fi RX 117 mA (PS_NONE / listen) | LED-side (VBUCK min) | -0.175 | 2.498 | **FAIL** |
| BLE scan ~100 mA [E] | bus-side (VBUCK max) | -0.116 | 2.498 | **FAIL** |
| BLE scan ~100 mA [E] | LED-side (VBUCK min) | -0.098 | 2.498 | **FAIL** |
| none (rule) | bus-side (VBUCK max) | +0.920 | 3.163 | pass |
| none (rule) | LED-side (VBUCK min) | +0.933 | 3.163 | pass |

### 1e. Store at V_RES (boost on), UI_CHG_INH, same patterns, C_VBR 1000 uF, bus-side basis

| Row | Pattern | Bus margin V | Min V_BR V | Store power W (avg) | Charger avg mA | Pass |
|---|---|---|---|---|---|---|
| Wi-Fi HT20 MCS7 18 dBm row | 1 x 5 ms | +0.965 | 3.163 | 0.0000 | 0 | pass |
| Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, gap 50 ms | +0.920 | 3.163 | 0.0000 | 0 | pass |
| Wi-Fi HT20 MCS7 18 dBm row | 2 x 5 ms, gap 95 ms | +0.953 | 3.163 | 0.0000 | 0 | pass |
| 802.15.4 19 dBm row | 1 x 5 ms | +0.918 | 3.163 | 0.0000 | 0 | pass |
| 802.15.4 19 dBm row | 2 x 5 ms, gap 50 ms | +0.865 | 3.163 | 0.0000 | 0 | pass |
| 802.15.4 19 dBm row | 2 x 5 ms, gap 95 ms | +0.906 | 3.163 | 0.0000 | 0 | pass |
| BLE 20 dBm row | 1 x 5 ms | +0.780 | 3.163 | 0.0000 | 0 | pass |
| BLE 20 dBm row | 2 x 5 ms, gap 50 ms | +0.723 | 3.163 | 0.0000 | 0 | pass |
| BLE 20 dBm row | 2 x 5 ms, gap 95 ms | +0.776 | 3.163 | 0.0000 | 0 | pass |

### 1f. Refill (power balance, not a duty assumption) and the repetition policy

In a degraded session the store is not charged (UI_CHG_INH), so the reserve held at entry is what covers any shed. Refill runs once the session ends (screen asleep), from the surplus at the same corner:

- screen awake, LED 45 cd/m2, no radio, charger allowed (after the session; awake and dark are both >= this): average charger current **96 mA** (the hysteretic charger takes only the surplus after the LED). 0 V -> V_RES 1.06 V: 418 s at EOL C 37.8 F, 862 s at new C max 78 F (linear charger: Q = C dV).
- One 293 ms shed at the store floor costs 0.0354 J (119 mA x 0.293 s = 35 mC). Reserve >= 0.779 J at V_RES covers 22 such sheds with no refill. Repetition policy FW-L5-REP: after any shed in a degraded session the radio pattern drops to 1 x 5 ms per 400 ms for the rest of the session and the event is logged; the model shows no shed at zero store under the rule, so the reserve is margin, not the mechanism.

### 1g. Voltage / timing budget through a shed and the re-arm (store >= V_CUT)

- Shed: branch off; V_BR falls from 3.3 V to the boost set point. Boost already enabled (EN has no SHED term), in PFM. LED input 33.2 mA at 2.919 V. Takeover undershoot allowance 50 mV [E, TPS61021A load-step, H-L5b] -> V_BR >= 2.869 V, margin +0.169 V to 2.70 V.
- EN gap 20 us (boost and LED driver CTRL low together, V_BR held by C_VBR 1000 uF): droop 0.66 mV from >= 2.869 V -> margin +0.168 V.
- EN gap 1500 us (boost and LED driver CTRL low together, V_BR held by C_VBR 1000 uF): droop 49.74 mV from >= 2.869 V -> margin +0.119 V.
- EN gap 3000 us (boost and LED driver CTRL low together, V_BR held by C_VBR 1000 uF): droop 99.47 mV from >= 2.869 V -> margin +0.069 V.
- The <= 20 us BL_EN pulse turns the LED off for <= 20 us by design (TPS61169 CTRL low shorter than its shutdown delay keeps the IC enabled [verify SLVSB66, H-L5b]); a 1 ms moving average falls by <= 2 %.
- At zero store a shed is a blank (no boost): the zero-store pass in 1a is therefore the governing condition, and the V_RES reserve is margin for the model, not the only protection.

## 2. O18: whole partial-fault range, thermal-dominance bound, fail-safe crowbar (finding 1)

Architecture (Gate 2a): (i) R_S thermal replica = first-order LPF of true i^2 x R_S, tau_r = 10 s, its memory a passive RC that decays only through its own tau when unpowered (never reset by power loss). (ii) Crowbar moves **ahead of R_S**: its own 4-diode bridge D5-D8 + TS820 from the R_S line-side node (after F1) to the C terminal, floating (not tied to bus-), with R_CB 0.5 ohm in series. Fired, it shorts the line through R_CB, F1 and the source only, so R_S current stops and no main-bridge state can bypass it. (iii) **One self-contained protection domain** referenced to the crowbar bridge minus and powered from its own rectified line (aux LDO, ahead of R_S, so it survives any bus-side fault): the replica (fed by the differential voltage across R_S, which also sits ahead of the main bridge), its comparator and the gate circuit all live there; no board supply or firmware is in the loop. Gate: fires every half-cycle once the rectified line exceeds V_FIRE (Zener + R_G) unless the hold-off FET Q_H shorts it; Q_H is on only while the aux is up AND the replica comparator says OK (normally-fire, active hold-off). The aux reaches its regulation at a lower line voltage than V_FIRE, which sets the power-up ordering. Pin level and parts: Gate 2b H-RS.

### 2a. Thermal-dominance bound (any fault resistance, line voltage or time profile)

For any R_S power history P(t) >= 0 and tau_r <= tau_b: LPF_tau_b(P) = K * LPF_tau_r(P) with K(s) = (1 + s tau_r)/(1 + s tau_b), whose impulse response (tau_r/tau_b) delta + (1 - tau_r/tau_b) e^(-t/tau_b)/tau_b is non-negative with unit area. So the body-filtered power never exceeds the largest replica value reached, and the replica cannot exceed the trip point without tripping: **LPF_tau_b(P) <= P_trip,max = 1.4 W** at all times before the trip. Generalised condition for the protected point (surface / nearest plastic): its heat-pulse response u(t) satisfies d ln u / dt >= -1/tau_r (it never cools faster than the replica). P-RS measures this from the cooling curve; the estimate tau_b ~ 90 s (AC05 ~2.2 J/K x ~40 K/W [E]) is not credited.

Trip band with detector error: nominal 1.2 W x (1 +- 10%) +- 0.05 W = 1.030-1.370 W, inside the specified 1.0-1.4 W band (so 1.4 W is the bound with errors).

### 2b. Sweep: every R_S current from 0 to the bolted value, per supply (any fault topology: only I_RS rms matters to R_S, the replica and F1)

| Supply | I_RS A | x In | R_S W (hot) | Replica outcome | t_trip from cold s | Body-filtered bound W | F1 alone | After trip: crowbar I rms / x In / F1 gate | R_S after trip (residual feed) |
|---|---|---|---|---|---|---|---|---|---|
| 17.5 VAC / 4.0 ohm | 0.100 | 0.40 | 0.09 | no trip (below band) | - | 0.09 | may not open (< 1.5 In) | - | - |
| 17.5 VAC / 4.0 ohm | 0.200 | 0.80 | 0.34 | no trip (below band) | - | 0.34 | may not open (< 1.5 In) | - | - |
| 17.5 VAC / 4.0 ohm | 0.300 | 1.20 | 0.77 | no trip (below band) | - | 0.77 | may not open (< 1.5 In) | - | - |
| 17.5 VAC / 4.0 ohm | 0.341 | 1.36 | 1.00 | may trip (in band) | - | 1.00 | may not open (< 1.5 In) | 1.48 A / 5.9 / <= 3 s (4 In) | - |
| 17.5 VAC / 4.0 ohm | 0.400 | 1.60 | 1.38 | may trip (in band) | - | 1.38 | undefined (1.5-2.1 In) | 1.48 A / 5.9 / <= 3 s (4 In) | - |
| 17.5 VAC / 4.0 ohm | 0.404 | 1.61 | 1.40 | trips | 66.5 | 1.40 | undefined (1.5-2.1 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 0.450 | 1.80 | 1.74 | trips | 16.2 | 1.40 | undefined (1.5-2.1 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 0.525 | 2.10 | 2.37 | trips | 8.9 | 1.40 | <= 120 s (2.1 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 0.600 | 2.40 | 3.10 | trips | 6.0 | 1.40 | <= 120 s (2.1 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 0.688 | 2.75 | 4.07 | trips | 4.2 | 1.40 | <= 10 s (2.75 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 0.800 | 3.20 | 5.51 | trips | 2.9 | 1.40 | <= 10 s (2.75 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 1.000 | 4.00 | 8.61 | trips | 1.8 | 1.40 | <= 3 s (4 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 17.5 VAC / 4.0 ohm | 1.363 (bolted) | 5.45 | 16.00 | trips | 0.9 | 1.40 | <= 3 s (4 In) | 1.48 A / 5.9 / <= 3 s (4 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 0.100 | 0.40 | 0.09 | no trip (below band) | - | 0.09 | may not open (< 1.5 In) | - | - |
| 20.0 VAC / 0.5 ohm | 0.200 | 0.80 | 0.34 | no trip (below band) | - | 0.34 | may not open (< 1.5 In) | - | - |
| 20.0 VAC / 0.5 ohm | 0.300 | 1.20 | 0.77 | no trip (below band) | - | 0.77 | may not open (< 1.5 In) | - | - |
| 20.0 VAC / 0.5 ohm | 0.341 | 1.36 | 1.00 | may trip (in band) | - | 1.00 | may not open (< 1.5 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | - |
| 20.0 VAC / 0.5 ohm | 0.400 | 1.60 | 1.38 | may trip (in band) | - | 1.38 | undefined (1.5-2.1 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | - |
| 20.0 VAC / 0.5 ohm | 0.404 | 1.61 | 1.40 | trips | 66.5 | 1.40 | undefined (1.5-2.1 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 0.450 | 1.80 | 1.74 | trips | 16.2 | 1.40 | undefined (1.5-2.1 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 0.525 | 2.10 | 2.37 | trips | 8.9 | 1.40 | <= 120 s (2.1 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 0.600 | 2.40 | 3.10 | trips | 6.0 | 1.40 | <= 120 s (2.1 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 0.688 | 2.75 | 4.07 | trips | 4.2 | 1.40 | <= 10 s (2.75 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 0.800 | 3.20 | 5.51 | trips | 2.9 | 1.40 | <= 10 s (2.75 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 1.000 | 4.00 | 8.61 | trips | 1.8 | 1.40 | <= 3 s (4 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 1.500 | 6.00 | 19.37 | trips | 0.8 | 1.40 | <= 3 s (4 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 2.000 | 8.00 | 34.44 | trips | 0.4 | 1.40 | <= 3 s (4 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 20.0 VAC / 0.5 ohm | 2.240 (bolted) | 8.96 | 43.21 | trips | 0.3 | 1.40 | <= 3 s (4 In) | 9.15 A / 36.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 0.100 | 0.40 | 0.09 | no trip (below band) | - | 0.09 | may not open (< 1.5 In) | - | - |
| 24.0 VAC / 0.5 ohm | 0.200 | 0.80 | 0.34 | no trip (below band) | - | 0.34 | may not open (< 1.5 In) | - | - |
| 24.0 VAC / 0.5 ohm | 0.300 | 1.20 | 0.77 | no trip (below band) | - | 0.77 | may not open (< 1.5 In) | - | - |
| 24.0 VAC / 0.5 ohm | 0.341 | 1.36 | 1.00 | may trip (in band) | - | 1.00 | may not open (< 1.5 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | - |
| 24.0 VAC / 0.5 ohm | 0.400 | 1.60 | 1.38 | may trip (in band) | - | 1.38 | undefined (1.5-2.1 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | - |
| 24.0 VAC / 0.5 ohm | 0.404 | 1.61 | 1.40 | trips | 66.5 | 1.40 | undefined (1.5-2.1 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 0.450 | 1.80 | 1.74 | trips | 16.2 | 1.40 | undefined (1.5-2.1 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 0.525 | 2.10 | 2.37 | trips | 8.9 | 1.40 | <= 120 s (2.1 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 0.600 | 2.40 | 3.10 | trips | 6.0 | 1.40 | <= 120 s (2.1 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 0.688 | 2.75 | 4.07 | trips | 4.2 | 1.40 | <= 10 s (2.75 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 0.800 | 3.20 | 5.51 | trips | 2.9 | 1.40 | <= 10 s (2.75 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 1.000 | 4.00 | 8.61 | trips | 1.8 | 1.40 | <= 3 s (4 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 1.500 | 6.00 | 19.37 | trips | 0.8 | 1.40 | <= 3 s (4 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 2.000 | 8.00 | 34.44 | trips | 0.4 | 1.40 | <= 3 s (4 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 24.0 VAC / 0.5 ohm | 2.723 (bolted) | 10.89 | 63.82 | trips | 0.2 | 1.40 | <= 0.300 s (10 In) | 11.33 A / 45.3 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 0.100 | 0.40 | 0.09 | no trip (below band) | - | 0.09 | may not open (< 1.5 In) | - | - |
| 26.4 VAC / 0.5 ohm | 0.200 | 0.80 | 0.34 | no trip (below band) | - | 0.34 | may not open (< 1.5 In) | - | - |
| 26.4 VAC / 0.5 ohm | 0.300 | 1.20 | 0.77 | no trip (below band) | - | 0.77 | may not open (< 1.5 In) | - | - |
| 26.4 VAC / 0.5 ohm | 0.341 | 1.36 | 1.00 | may trip (in band) | - | 1.00 | may not open (< 1.5 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | - |
| 26.4 VAC / 0.5 ohm | 0.400 | 1.60 | 1.38 | may trip (in band) | - | 1.38 | undefined (1.5-2.1 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | - |
| 26.4 VAC / 0.5 ohm | 0.404 | 1.61 | 1.40 | trips | 66.5 | 1.40 | undefined (1.5-2.1 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 0.450 | 1.80 | 1.74 | trips | 16.2 | 1.40 | undefined (1.5-2.1 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 0.525 | 2.10 | 2.37 | trips | 8.9 | 1.40 | <= 120 s (2.1 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 0.600 | 2.40 | 3.10 | trips | 6.0 | 1.40 | <= 120 s (2.1 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 0.688 | 2.75 | 4.07 | trips | 4.2 | 1.40 | <= 10 s (2.75 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 0.800 | 3.20 | 5.51 | trips | 2.9 | 1.40 | <= 10 s (2.75 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 1.000 | 4.00 | 8.61 | trips | 1.8 | 1.40 | <= 3 s (4 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 1.500 | 6.00 | 19.37 | trips | 0.8 | 1.40 | <= 3 s (4 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 2.000 | 8.00 | 34.44 | trips | 0.4 | 1.40 | <= 3 s (4 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 26.4 VAC / 0.5 ohm | 3.012 (bolted) | 12.05 | 78.11 | trips | 0.2 | 1.40 | <= 0.300 s (10 In) | 12.64 A / 50.6 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 0.100 | 0.40 | 0.09 | no trip (below band) | - | 0.09 | may not open (< 1.5 In) | - | - |
| 30.0 VAC / 0.5 ohm | 0.200 | 0.80 | 0.34 | no trip (below band) | - | 0.34 | may not open (< 1.5 In) | - | - |
| 30.0 VAC / 0.5 ohm | 0.300 | 1.20 | 0.77 | no trip (below band) | - | 0.77 | may not open (< 1.5 In) | - | - |
| 30.0 VAC / 0.5 ohm | 0.341 | 1.36 | 1.00 | may trip (in band) | - | 1.00 | may not open (< 1.5 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | - |
| 30.0 VAC / 0.5 ohm | 0.400 | 1.60 | 1.38 | may trip (in band) | - | 1.38 | undefined (1.5-2.1 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | - |
| 30.0 VAC / 0.5 ohm | 0.404 | 1.61 | 1.40 | trips | 66.5 | 1.40 | undefined (1.5-2.1 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 0.450 | 1.80 | 1.74 | trips | 16.2 | 1.40 | undefined (1.5-2.1 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 0.525 | 2.10 | 2.37 | trips | 8.9 | 1.40 | <= 120 s (2.1 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 0.600 | 2.40 | 3.10 | trips | 6.0 | 1.40 | <= 120 s (2.1 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 0.688 | 2.75 | 4.07 | trips | 4.2 | 1.40 | <= 10 s (2.75 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 0.800 | 3.20 | 5.51 | trips | 2.9 | 1.40 | <= 10 s (2.75 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 1.000 | 4.00 | 8.61 | trips | 1.8 | 1.40 | <= 3 s (4 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 1.500 | 6.00 | 19.37 | trips | 0.8 | 1.40 | <= 3 s (4 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 2.000 | 8.00 | 34.44 | trips | 0.4 | 1.40 | <= 3 s (4 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 30.0 VAC / 0.5 ohm | 3.446 (bolted) | 13.78 | 102.25 | trips | 0.1 | 1.40 | <= 0.300 s (10 In) | 14.60 A / 58.4 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 0.100 | 0.40 | 0.09 | no trip (below band) | - | 0.09 | may not open (< 1.5 In) | - | - |
| 33.0 VAC / 0.5 ohm | 0.200 | 0.80 | 0.34 | no trip (below band) | - | 0.34 | may not open (< 1.5 In) | - | - |
| 33.0 VAC / 0.5 ohm | 0.300 | 1.20 | 0.77 | no trip (below band) | - | 0.77 | may not open (< 1.5 In) | - | - |
| 33.0 VAC / 0.5 ohm | 0.341 | 1.36 | 1.00 | may trip (in band) | - | 1.00 | may not open (< 1.5 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | - |
| 33.0 VAC / 0.5 ohm | 0.400 | 1.60 | 1.38 | may trip (in band) | - | 1.38 | undefined (1.5-2.1 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | - |
| 33.0 VAC / 0.5 ohm | 0.404 | 1.61 | 1.40 | trips | 66.5 | 1.40 | undefined (1.5-2.1 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 0.450 | 1.80 | 1.74 | trips | 16.2 | 1.40 | undefined (1.5-2.1 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 0.525 | 2.10 | 2.37 | trips | 8.9 | 1.40 | <= 120 s (2.1 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 0.600 | 2.40 | 3.10 | trips | 6.0 | 1.40 | <= 120 s (2.1 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 0.688 | 2.75 | 4.07 | trips | 4.2 | 1.40 | <= 10 s (2.75 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 0.800 | 3.20 | 5.51 | trips | 2.9 | 1.40 | <= 10 s (2.75 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 1.000 | 4.00 | 8.61 | trips | 1.8 | 1.40 | <= 3 s (4 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 1.500 | 6.00 | 19.37 | trips | 0.8 | 1.40 | <= 3 s (4 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 2.000 | 8.00 | 34.44 | trips | 0.4 | 1.40 | <= 3 s (4 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |
| 33.0 VAC / 0.5 ohm | 3.808 (bolted) | 15.23 | 124.84 | trips | 0.1 | 1.40 | <= 0.300 s (10 In) | 16.23 A / 64.9 / <= 0.300 s (10 In) | residual: round4 1a |

t_trip diverges as P_RS -> 1.4 W+ (and is undefined inside the band); no finite time or energy bound is claimed there. The bound in that region is the thermal one: body-filtered power <= 1.4 W. Above it the replica trips, the crowbar removes R_S from the loop and F1 clears at the crowbar current.

### 2c. Crowbar minimum clearing current (F1 at its 5.2 ohm cold bound at 17.5 VAC; typ elsewhere)

| Supply | Source | F1 R | V_FIRE | Full-wave I rms | x In | F1 gate | One crowbar diode open (half-wave) I rms | x In | gate | Peak A (F1 typ x 0.8, 1st half-cycle) | F1 breaking capacity |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 17.5 VAC | 4.0 | 5.20 | 9.0 V | 1.484 | 5.93 | <= 3 s (4 In) | 1.049 | 4.20 | <= 3 s (4 In) | 4.1 | 1.5 A rms vs 35 A |
| 17.5 VAC | 4.0 | 5.20 | 12.0 V | 1.476 | 5.90 | <= 3 s (4 In) | 1.044 | 4.17 | <= 3 s (4 In) | 4.1 | 1.5 A rms vs 35 A |
| 20.0 VAC | 0.5 | 0.84 | 9.0 V | 9.179 | 36.71 | <= 0.300 s (10 In) | 6.490 | 25.96 | <= 0.300 s (10 In) | 14.8 | 9.2 A rms vs 35 A |
| 20.0 VAC | 0.5 | 0.84 | 12.0 V | 9.150 | 36.60 | <= 0.300 s (10 In) | 6.470 | 25.88 | <= 0.300 s (10 In) | 14.8 | 9.1 A rms vs 35 A |
| 24.0 VAC | 0.5 | 0.84 | 9.0 V | 11.351 | 45.40 | <= 0.300 s (10 In) | 8.026 | 32.10 | <= 0.300 s (10 In) | 18.2 | 11.4 A rms vs 35 A |
| 24.0 VAC | 0.5 | 0.84 | 12.0 V | 11.331 | 45.33 | <= 0.300 s (10 In) | 8.013 | 32.05 | <= 0.300 s (10 In) | 18.2 | 11.3 A rms vs 35 A |
| 26.4 VAC | 0.5 | 0.84 | 9.0 V | 12.654 | 50.62 | <= 0.300 s (10 In) | 8.948 | 35.79 | <= 0.300 s (10 In) | 20.2 | 12.7 A rms vs 35 A |
| 26.4 VAC | 0.5 | 0.84 | 12.0 V | 12.638 | 50.55 | <= 0.300 s (10 In) | 8.937 | 35.75 | <= 0.300 s (10 In) | 20.2 | 12.6 A rms vs 35 A |
| 30.0 VAC | 0.5 | 0.84 | 9.0 V | 14.609 | 58.44 | <= 0.300 s (10 In) | 10.330 | 41.32 | <= 0.300 s (10 In) | 23.3 | 14.6 A rms vs 35 A |
| 30.0 VAC | 0.5 | 0.84 | 12.0 V | 14.597 | 58.39 | <= 0.300 s (10 In) | 10.322 | 41.29 | <= 0.300 s (10 In) | 23.3 | 14.6 A rms vs 35 A |
| 33.0 VAC | 0.5 | 0.84 | 9.0 V | 16.238 | 64.95 | <= 0.300 s (10 In) | 11.482 | 45.93 | <= 0.300 s (10 In) | 25.8 | 16.2 A rms vs 35 A |
| 33.0 VAC | 0.5 | 0.84 | 12.0 V | 16.229 | 64.91 | <= 0.300 s (10 In) | 11.475 | 45.90 | <= 0.300 s (10 In) | 25.8 | 16.2 A rms vs 35 A |

SCR / diode stress: peak <= the last column (TS820 I_TSM 73 A at 8.3 ms, DS2118 Rev 9); at >= 10 In F1 melts (I^2t 0.238 A^2s typ) within the first half-cycle, so the let-through is a fraction of TS820 I^2t 24.5 A^2s. Total clearing I^2t and the diode I_FSM are H-RS items (manufacturer data).

Local C_bulk discharge: the crowbar connects only the line-side node and the C terminal and floats from bus-. A C_bulk discharge path through it needs both a high-side and a low-side main-bridge diode short (which short C_bulk without the crowbar); with one short the path is blocked by a healthy diode, and any path via node A includes R_S: peak <= 5.8 A, <= 0.40 J. The round-2 dI/dt concern (SCR directly across C_bulk) no longer applies.

### 2d. Loss of the protective path

| Failure | Result | Class |
|---|---|---|
| Aux LDO / aux diode open, detector unpowered, comparator output stuck 'not OK' | Q_H off -> self-fire -> F1 clears | fail-safe (availability loss) |
| Replica capacitor short (reads 0) | never trips: latent | latent single fault |
| Q_H open | self-fire -> F1 clears at power-up | fail-safe |
| SCR anode-cathode short | line shorted ahead of R_S -> F1 clears at power-up | fail-safe |
| Crowbar diode short | half-wave line short -> F1 clears | fail-safe |
| Crowbar diode open | half-wave crowbar, row 2c (>= 4 In at low line) | still clears |
| SCR open / self-fire Zener or R_G open / Q_H short / sense connection open (reads 0) / comparator stuck 'OK' | no crowbar: latent | latent single fault |

Latent fault + partial fault (double fault): F1 alone (IEC 60127-2 sheet 3). R_S <= (2.1 In)^2 R_S = **2.37 W indefinitely** (1.5-2.1 In has no opening guarantee), up to 4.07 W for <= 120 s, higher powers <= 10 s; >= 45 W the AC05-CS fusing characteristic also opens R_S in 3-22 s (doc 28909). Firmware cannot see R_S power (the protection domain is self-contained); latent-fault proof-testing or a passive backstop is an open question to the lead.

### 2e. No false trip: steady + repeated warm returns (detector error inside the band)

Replica after repeated events every T s: P_ss + (E_1/tau)/(1 - e^(-T/tau)) <= trip min 1.0 W, E_1 = worst first-second R_S energy per event (round2 section 3a; includes the steady share, conservative).

| Supply | Mode | P_ss W | E_1 J | Single-event peak W | Margin W | Min event spacing T for no trip |
|---|---|---|---|---|---|---|
| 17.5 VAC | normal | 0.216 | 0.29 | 0.245 | +0.755 | 0.38 s |
| 17.5 VAC | in-scope UI fault | 0.659 | 0.76 | 0.735 | +0.265 | 2.52 s |
| 24.0 VAC | normal | 0.127 | 0.29 | 0.156 | +0.844 | 0.34 s |
| 24.0 VAC | in-scope UI fault | 0.329 | 0.51 | 0.380 | +0.620 | 0.79 s |
| 33.0 VAC | normal | 0.076 | 0.38 | 0.114 | +0.886 | 0.42 s |
| 33.0 VAC | in-scope UI fault | 0.191 | 0.51 | 0.242 | +0.758 | 0.65 s |

A supply that drops out and returns faster than the last column (with the fault present) can trip the crowbar: F1 opens, an availability loss, not a hazard. P-RS (b) repeats returns at 3 s spacing.

## 3. Hold-up thresholds with I_CHG +20 % and charging-stopped admission samples (finding 3)

- Running samples (charger may be active): sense 20 + I.R 15 (60 mA x 0.25 ohm) + relaxation 10 [E] + latency 1 = **46 mV** (round 2: 43.5).
- Admission samples (CHG_INH asserted >= 150 ms, Q_CELL open, no charge current): sense + relaxation = **30 mV**; the cell node is then independent of the charger.
- Ready reachable from the worst float: VCHG min 2.450 - relaxation 10 mV - reads low 20 mV = 2.420 V -> **READY at >= 2.420 V measured** (was 2.425).
- Off (existing outputs open) at **< 2.338 V measured** (was 2.335) -> true floor **2.2920 V** (round 2: 2.2915). Hysteresis 82 mV >= chatter bound 32.5 mV.
- True OCV at admission >= 2.390 V.
- E_LAT 1 mV holds only on valid samples: a sample is valid only with MODE = 0 (on AC) for >= 100 ms before it (cell only leaks, <= 6.6 uV/s, or charges). Samples during or < 100 ms after MODE = 1 are invalid; the cell can drain at up to ~0.13 V/s at FULL in MODE = 1.

| C_eff F / R_path ohm | reserve | Eq. 4 min margin | energy over 25 % floor | M1 (>= 30 %, >= +50 mV) |
|---|---|---|---|---|
| 8.2 / 0.20 | 37.0 % | +232 mV | +1075 mJ | ok |
| 8.2 / 0.25 | 34.1 % | +121 mV | +820 mJ | ok |
| 8.2 / 0.30 | 30.5 % | -19 mV | +492 mJ | x |
| 7.8 / 0.20 | 33.6 % | +210 mV | +738 mJ | ok |
| 7.8 / 0.25 | 30.6 % | +95 mV | +478 mJ | ok |
| 7.8 / 0.30 | 26.6 % | -53 mV | +139 mJ | x |
| 7.6 / 0.20 | 31.8 % | +198 mV | +569 mJ | ok |
| 7.6 / 0.25 | 28.7 % | +80 mV | +306 mJ | x |
| 7.6 / 0.30 | 24.5 % | -72 mV | -40 mJ | x |

Frontier (BT1 acceptance 7.8 F / 0.25 ohm) at the revised floor 2.2920 V: reserve 30.6 %, Eq. 4 +95 mV, +478 mJ over the floor -> M1 met.
- MODE = 1 episode of 0.100 s at FULL drains <= 13 mV; firmware re-decides existing outputs on the first valid sample (<= 0.3 s after MODE returns to 0).
- MODE = 1 episode of 0.500 s at FULL drains <= 65 mV; firmware re-decides existing outputs on the first valid sample (<= 0.3 s after MODE returns to 0).
- MODE = 1 episode of 1.000 s at FULL drains <= 130 mV; firmware re-decides existing outputs on the first valid sample (<= 0.3 s after MODE returns to 0).
- MODE = 1 episode of 1.666 s at FULL drains <= 217 mV; firmware re-decides existing outputs on the first valid sample (<= 0.3 s after MODE returns to 0).

## 4. PFB truth table, corrected (finding 3)

TPS61094 (SLVSFH6C Table 7-4): EN = 1 with MODE = 0 is forced buck (charging the cell on AC); MODE = 1 is auto (boost from the cell when V_IN falls). MODE = not RUN_ON_AC. The hold timer starts on HOLD_TRIP = AC_FAIL or not PFB_OK (U99 into the diode-OR). A PF-only loss of RUN_ON_AC switches MODE but does not start the timer. SN74LVC1G123 Q is high-impedance when unpowered (Ioff, SCES586E), so a **pull-down on PFB_OK** (100 k to GND) sets the default; U99 output into the HOLD_TRIP diode-OR gets a **pull-up** (default = charge HOLD_TRIP).

| Condition | CLR | B | PFB_OK (Q, pulled down) | RUN_ON_AC | MODE | TPS61094 | HOLD_TRIP timer |
|---|---|---|---|---|---|---|---|
| Power-up / reset (CLR low) | 0 | x | 0 | 0 | 1 | auto (boost on loss) | runs (not PFB_OK) |
| AC present, peaks every 8.33 ms | 1 | pulses | 1 | AC_OK & PF_OK | not RUN_ON_AC | buck (charge) when all OK | only if AC_FAIL |
| AC present, PF low only | 1 | pulses | 1 | 0 | 1 | auto | **not started** (PF is not a timer input) |
| AC lost: no peak for t_w | 1 | 0 | 0 | 0 | 1 | auto: boost | runs |
| Comparator stuck low / stuck high | 1 | 0 / 1 (no edges) | 0 | 0 | 1 | auto | runs |
| One-shot unpowered (Q high-Z) | x | x | 0 (pull-down) | 0 | 1 | auto | runs (U99 pull-up) |
| Q stuck high (single fault) | x | x | 1 | AC_OK & PF_OK | not RUN_ON_AC | primary path | AC_FAIL path |

Every default and stuck state except Q stuck high gives loss handling; Q stuck high leaves the primary AC_FAIL / PF path in force (not masked). Pin-level bias values and the residual check: Gate 2b #3-1.

## 5. First-second: I^2t arithmetic and bridge-drop sensitivity (finding 4)

- RC-step estimate of the first charge pulse: I_pk = 45.1 V / 8.29 ohm = 5.44 A, tau = 3.28 ms, I^2t = I_pk^2 x tau / 2 = **0.0485 A^2s** (round 2 printed 0.0059: R divided out). An estimate, not a total clearing bound; vs FST T 0.25 A melting I^2t typ 0.238 A^2s.

| Bridge drop per diode | Cold start 33 VAC, C x1.2, R_S x0.95, F1 0, worst of 8 phases | vs 16 VA |
|---|---|---|
| 0.8 V | 15.836 VA | +0.164 |
| 0.65 V | 15.930 VA | +0.070 |
| 0.5 V | 16.024 VA | -0.024 |

The first-second results (15.84 / 16.65 VA) are **sensitivities**, not bounds: no manufacturer lower bound on the bridge forward drop at these currents is in hand, and at 0.5 V the model exceeds 16 VA. Coverage (device, source, phase and error envelope; shorter and repeated returns; in-scope faults one at a time) is carried to #6-1 with FW-TX1 enforcement. No added inrush resistance is assumed approved.
## 6. H-L5c interim block rule: one PPDU, at most 6 ms (lead ruling Q2 on 079ce93)

Same model and corner as section 1 (17.5 VAC / 4.0 ohm, F1 5.2 ohm, zero store, UI_CHG_INH, 24 phases). A radio-active block may be one PPDU of up to 6 ms (covers the 5.48 ms HT-mixed PPDU); the other FW-L5-RADIO terms are unchanged (gap >= 50 ms, no continuous RX/scan). 2 x 6 ms per 200 ms bounds any legal 6 + <= 6 ms pair (more radio-active time at the same row current only lowers the bus). Pass = no shed AND V_BR >= 2.70 V.

| Row | Pattern | C_VBR | Basis | Worst bus margin V (phase) | Min V_BR V (phase) | Pass |
|---|---|---|---|---|---|---|
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 6 ms | 1000 uF | bus-side (VBUCK max) | +0.781 (5) | 3.132 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 6 ms | 1000 uF | LED-side (VBUCK min) | +0.801 (5) | 3.132 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 6 ms | 470 uF | bus-side (VBUCK max) | +0.781 (5) | 2.932 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 1 x 6 ms | 470 uF | LED-side (VBUCK min) | +0.801 (17) | 2.931 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 50 ms | 1000 uF | bus-side (VBUCK max) | +0.739 (5) | 3.132 (18) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 50 ms | 1000 uF | LED-side (VBUCK min) | +0.758 (17) | 3.132 (18) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 50 ms | 470 uF | bus-side (VBUCK max) | +0.739 (17) | 2.931 (18) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 50 ms | 470 uF | LED-side (VBUCK min) | +0.757 (17) | 2.931 (18) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 95 ms | 1000 uF | bus-side (VBUCK max) | +0.775 (12) | 3.132 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 95 ms | 1000 uF | LED-side (VBUCK min) | +0.796 (12) | 3.132 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 95 ms | 470 uF | bus-side (VBUCK max) | +0.775 (12) | 2.932 (15) | pass |
| Wi-Fi HT20 MCS7 18 dBm row (bounds the 17 dBm cap) | 2 x 6 ms, gap 95 ms | 470 uF | LED-side (VBUCK min) | +0.796 (12) | 2.931 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 6 ms | 1000 uF | bus-side (VBUCK max) | +0.736 (5) | 3.132 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 6 ms | 1000 uF | LED-side (VBUCK min) | +0.755 (17) | 3.132 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 6 ms | 470 uF | bus-side (VBUCK max) | +0.736 (5) | 2.932 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 1 x 6 ms | 470 uF | LED-side (VBUCK min) | +0.755 (5) | 2.931 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 50 ms | 1000 uF | bus-side (VBUCK max) | +0.688 (19) | 3.131 (19) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 50 ms | 1000 uF | LED-side (VBUCK min) | +0.699 (19) | 3.128 (19) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 50 ms | 470 uF | bus-side (VBUCK max) | +0.688 (19) | 2.923 (19) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 50 ms | 470 uF | LED-side (VBUCK min) | +0.699 (19) | 2.917 (19) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 95 ms | 1000 uF | bus-side (VBUCK max) | +0.732 (12) | 3.132 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 95 ms | 1000 uF | LED-side (VBUCK min) | +0.752 (12) | 3.132 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 95 ms | 470 uF | bus-side (VBUCK max) | +0.732 (12) | 2.932 (15) | pass |
| 802.15.4 19 dBm row (bounds 17) | 2 x 6 ms, gap 95 ms | 470 uF | LED-side (VBUCK min) | +0.752 (12) | 2.931 (15) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 6 ms | 1000 uF | bus-side (VBUCK max) | +0.581 (7) | 3.101 (7) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 6 ms | 1000 uF | LED-side (VBUCK min) | +0.593 (7) | 3.100 (7) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 6 ms | 470 uF | bus-side (VBUCK max) | +0.581 (7) | 2.859 (7) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 1 x 6 ms | 470 uF | LED-side (VBUCK min) | +0.593 (7) | 2.855 (7) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 50 ms | 1000 uF | bus-side (VBUCK max) | +0.511 (19) | 3.085 (18) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 50 ms | 1000 uF | LED-side (VBUCK min) | +0.522 (19) | 3.083 (18) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 50 ms | 470 uF | bus-side (VBUCK max) | +0.510 (19) | 2.820 (18) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 50 ms | 470 uF | LED-side (VBUCK min) | +0.521 (19) | 2.815 (18) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 95 ms | 1000 uF | bus-side (VBUCK max) | +0.579 (7) | 3.099 (14) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 95 ms | 1000 uF | LED-side (VBUCK min) | +0.591 (7) | 3.098 (14) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 95 ms | 470 uF | bus-side (VBUCK max) | +0.579 (7) | 2.854 (14) | pass |
| BLE 20 dBm row (bounds 14-16; no row between 11 and 20) | 2 x 6 ms, gap 95 ms | 470 uF | LED-side (VBUCK min) | +0.591 (7) | 2.850 (14) | pass |

Worst over the 6 ms patterns, both C_VBR values and both bases (bus margin V, min V_BR V): Wi-Fi +0.739 / 2.931; 802.15.4 +0.688 / 2.923; BLE +0.510 / 2.820.
Beacon/DTIM RX timing and the real worst PPDU are not modelled here; they close H-L5c.

## 7. Passive thermal cutoff (TCO) on R_S, independent of the crowbar (lead ruling Q3)

Architecture (Gate 2a): a one-shot thermal link TCO1 **in series with R_S, between the crowbar node (R_S line side, after F1) and R_S**, so it carries the R_S current only and never the crowbar current. Its body lies along the R_S body in contact and both are held by one high-temperature sleeve (glass-fibre/silicone, >= 200 deg C); the leads are not the coupling path. No electronics, supply or firmware. Opening removes the line from R_S and the main bridge (the board loses AC; Gate 1 safe state on power loss); the crowbar domain stays powered ahead of it and its replica decays, so the opening does not fire it. MPN: Gate 2b H-RS.

Coupling terms (all **measured** at P-RS / TH, none credited here): k_T = TCO rise per W of R_S power (steady); rho = (T_S - T_a)/(T_T - T_a) >= 1, the R_S surface rise over the TCO rise, max over any heating profile up to the F1 gate time; rho_pl = (T_pl - T_a)/(T_T - T_a), nearest plastic over the TCO.

Bound: while TCO1 is closed T_T < Tf, so **T_S < T_a + rho (Tf - T_a)** and **T_pl < T_a + rho_pl (Tf - T_a)** for every fault resistance, line voltage and profile, including the latent-crowbar double fault (F1 alone: 2.37 W indefinitely). This does not depend on R_S power or on the crowbar. No nuisance opening needs T_a,max + k_T x 0.75 W <= Th.

### 7a. Tf class vs coupling requirement and the resulting bound (Th = Tf - 25 K [E], opening >= Tf - 10 K [E])

| Tf deg C | Th deg C | k_T max for no nuisance K/W | R_S power that must open TCO1 at 45 deg C with k_T at max W | T_S bound rho 1.0 / 1.1 / 1.2 / 1.3 deg C | T_pl bound rho_pl 0.6 / 0.8 / 1.0 deg C |
|---|---|---|---|---|---|
| 98 | 73 | 37.3 | 1.42 | 98 / 107 / 117 / 126 | 77 / 87 / 98 |
| 110 | 85 | 53.3 | 1.22 | 110 / 121 / 131 / 142 | 84 / 97 / 110 |
| 121 | 96 | 68.0 | 1.12 | 121 / 133 / 144 / 156 | 91 / 106 / 121 |
| 130 | 105 | 80.0 | 1.06 | 130 / 142 / 155 / 168 | 96 / 113 / 130 |

Read: the T_S and T_pl bounds take the worse ambient end (rho > 1 is worst at 5 deg C, rho < 1 at 45 deg C). Selection rule: the **lowest Tf class whose Th clears T_a,max + k_T,measured x 0.75 W**, then Tf, rho and rho_pl must keep T_S and T_pl inside the qualified H-RS limits. The opening power is only the k_T-at-max case; a lower measured k_T raises it, which is harmless because the bound is in temperature.

### 7b. Electrical duty (series with R_S, not in the crowbar path)

- Steady: <= 0.277 A rms (in-scope UI fault, 0.659 W at R_S hot 8.61 ohm); first second <= 1.0 A rms (16-17 VA at 17.5 VAC). Required rating: I_r >= 1 A AC, U_r >= 50 VAC (most thermal links are 250 VAC).
- Bulk/bridge short downstream of R_S: <= 3.81 A rms until F1 clears (<= 0.3 s at >= 20 VAC). TCO1 must survive the F1 clearing I^2t without opening or welding (its fusing I^2t > F1 clearing I^2t): H-RS.
- Contact resistance is mOhm-class against R_S 8.2 ohm: no change to the VA, LOWPK or L5 models.
- The crowbar fire current does not pass TCO1, so TCO1 cannot be the part that clears a crowbar event.

### 7c. Single faults with TCO1 added

| Fault | Result |
|---|---|
| Any latent crowbar-path fault (2d) + partial fault | TCO1 opens before T_S, T_pl exceed the 7a bound; F1 still covers >= 2.1 In |
| TCO1 open (aged / spurious) | unit loses AC: availability loss, safe state |
| TCO1 short (welded) | latent; crowbar + replica still bound R_S <= 1.4 W body-filtered (section 2a) |
| Sleeve lost / TCO displaced | coupling loss, latent: assembly inspection item (assembly drawing), crowbar still active |

Two independent protective paths now cover the R_S hazard: the active crowbar (power bound) and TCO1 (temperature bound). A single latent fault in either leaves the other.

