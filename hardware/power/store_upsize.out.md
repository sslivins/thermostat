`store_upsize.py` round 5, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

## 1. Active-touch load envelope

LED driver input at V_BR: 300 cd/m² store cap (78 mA) 0.639 W; 400 cd/m² (104 mA) 0.852 W; 40 cd/m² degraded ceiling (10.4 mA) 0.085 W [C]. Radio: RX 0.394 W, TX burst 1.369 W, FW-TX1 5% → 0.4427 W. Radar on VBUCK, never on the store. Burst step at the store 1.146 W for ≤ 10 ms.

| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W (converter input), 300 cd/m², η 0.85 | at 400 cd/m² | J for 15 min (300) |
|---|---|---|---|---|---|---|
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | L1 1.30 W | 0.4491 | 0.2234 | 0.4740 | 201 |
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | contingency 1.232 W | 0.3939 | 0.2884 | 0.5390 | 260 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope) | 1.0977 | L1 1.30 W | 0.0835 | 0.6536 | 0.9042 | 588 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope) | 1.0977 | contingency 1.232 W | 0.0282 | 0.7186 | 0.9692 | 647 |
| ACT+H: ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state) | 1.2737 | L1 1.30 W | 0.0000 | 0.7518 | 1.0024 | 677 |
| ACT+H: ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state) | 1.2737 | contingency 1.232 W | 0.0000 | 0.7518 | 1.0024 | 677 |

**FW-5 (round 5):** the BT1 recharge never runs while the store discharges (gated by ¬DISCH in hardware and firmware). If BT1 is NOT_READY when the screen wakes, the session runs line-only (dimmed, 'Saving power') until BT1 is READY; ACT+H is therefore not a Must state and is shown only as the FW-5-failure case.

## 2. Protection IC thresholds and firmware levels (F1, F2)

S-82A1ABT-I6T1U [S ABLIC S-82A1A Rev.2.4_00 Tables 2, 4, 6 (−20…+60 °C, design-guaranteed), 13]; R3 33 mΩ ±1.3% (1 % + TCR) [S/E]. Currents = VINI threshold / R3 (min over max R3, max over min R3).

| Item | Nominal | Range | Requirement | Result |
|---|---|---|---|---|
| Float (BQ25173 VREG) | 3.350 V | 3.310–3.390 V | < VCL min (no OV release cycling in normal charge) | OK (+145 mV to VCL min, +325 mV to VCU min) |
| VCU overcharge detect (CO off after tCU 0.55–2.0 s) | 3.750 V | 3.715–3.777 V | max < 3.8 V rated | OK (23 mV) |
| VCL overcharge release | 3.600 V | 3.535–3.657 V | > float max | OK |
| VDL overdischarge detect (DO off after tDL 35–128 ms, then power-down) | 2.400 V | 2.340–2.455 V | min ≥ 2.2 V allowed; max < firmware V_END true min 2.500 V | OK (+140 mV / +45 mV) |
| VDU overdischarge release (without charger) | 2.600 V | 2.490–2.705 V | with a charger (VM ≤ 0) release is at VDL | info |
| VDIOV1 discharge OC (tDIOV1 35–128 ms) | 40 mV | 1.107–1.320 A | > normal maximum (below) | see below |
| VSHORT load short (tSHORT 154–560 µs) | 60 mV | 1.197–2.456 A | — | info |
| VCIOV charge OC (tCIOV 4.4–16 ms) | −40 mV | 1.107–1.320 A | > charger max 192 mA | OK (×5.8) |
| 0 V charge inhibit | — | 0.7–1.7 V | below this the IC refuses charge (hardware) | info |
| FET VGS(th) (CSD83325L) | 1.0 V | 0.7–1.4 V | ≤ VDL (Table 13 note) | OK |

Firmware (FW-LOW, burst-min ADC reading on the cell terminal, Kelvin; ADC ±0.65%):

- **V_END** (end of the degraded reserve) set 2.516 V → true terminal **≥ 2.500 V including TX bursts**, ≤ 2.533 V. In normal service the cell never goes below the 2.5 V rated working voltage, and the IC (VDL max 2.455 V) never pre-empts firmware: margin 45 mV, with no dependence on the tDL filter or a delay-reset rule.
- **V_RES** (end of the counted session) set **2.56 V**: the lowest 10 mV step whose reserve (lowest V_RES stop → latest V_END stop, 40 cd/m², EOL, cells 25, 15, 5 °C without rise credit) is ≥ 60 s and ≥ 0.779 J.
- **NTC window B (selected, conditional on Eaton E-3):** can ≥ 0 °C + offset 1 K + lag 2 K = 3 °C; nominal cold **4.3 °C**, edges 3.01–5.57 °C (T rising 3.44–5.57); hot nominal **50.2 °C**, edges 48.53–51.94 °C [C]. Window A (can ≥ 5 °C) for comparison: nominal 9.3 °C, edges 8.09–10.49 °C.
- NTC divider worst 3V3 draw at 70 °C 0.93 mW [C].

## 3. Runtime at EOL (F4 margin ruling)

EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min terminal), ACT at 1.232 W, η 0.85, 300 cd/m², path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no rise credit** (cell = room). Rise column: cell = room + 2 K (information until TH2).

| Store, float | Room °C | C F (EOL) | ESR Ω | **min, no rise** | margin s | reserve s | min, +2 K | 400 cd/m² min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η | ACT+H min (FW-5 failed) | path R mΩ at V_RES |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.35 V (candidate) | 25 | 476 | 0.140 | **19.8** ✓ | +290 | 185 | 19.8 | 14.2 | 18.4 | 21.2 | 22.0 | 0.675 | 18.9 | 264 |
| HSH1840 @3.35 V (candidate) | 15 | 428 | 0.222 | **16.2** ✓ | +75 | 166 | 17.0 | 11.4 | 15.0 | 17.5 | 18.1 | 0.799 | 15.4 | 264 |
| HSH1840 @3.35 V (candidate) | 5 | 381 | 0.352 | **12.2** ✓ | +135 | 148 | 13.1 | 8.3 | 11.2 | 13.3 | 13.8 | 0.976 | 11.6 | 264 |
| HSH1840 @3.35 V (candidate) | 0 | 357 | 0.443 | **10.1** | -296 | 138 | 11.0 | 6.6 | 9.1 | 11.1 | 11.4 | 1.000 | 9.5 | 264 |
| HSH1840 @3.30 V | 25 | 476 | 0.140 | **18.1** ✓ | +185 | 185 | 18.1 | 12.9 | 16.8 | 19.4 | 20.1 | 0.729 | 17.2 | 264 |
| HSH1840 @3.30 V | 15 | 428 | 0.222 | **14.7** ✗ | -18 | 166 | 15.4 | 10.3 | 13.6 | 15.8 | 16.4 | 0.863 | 13.9 | 264 |
| HSH1840 @3.30 V | 5 | 381 | 0.352 | **10.9** ✓ | +53 | 148 | 11.7 | 7.3 | 9.9 | 11.9 | 12.3 | 1.000 | 10.3 | 264 |
| HSH1840 @3.30 V | 0 | 357 | 0.443 | **8.8** | -372 | 138 | 9.6 | 5.7 | 7.9 | 9.7 | 10.0 | 1.000 | 8.3 | 264 |
| HSH1840 @3.40 V | 25 | 476 | 0.140 | **21.6** ✓ | +396 | 185 | 21.6 | 15.5 | 20.1 | 23.1 | 23.9 | 0.628 | 20.6 | 264 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | **17.8** ✓ | +170 | 166 | 18.6 | 12.6 | 16.5 | 19.2 | 19.8 | 0.744 | 16.9 | 264 |
| HSH1840 @3.40 V | 5 | 381 | 0.352 | **13.6** ✓ | +218 | 148 | 14.5 | 9.3 | 12.5 | 14.8 | 15.3 | 0.908 | 12.9 | 264 |
| HSH1840 @3.40 V | 0 | 357 | 0.443 | **11.4** | -218 | 138 | 12.3 | 7.5 | 10.3 | 12.5 | 12.8 | 1.000 | 10.7 | 264 |

Must: ≥ 15 min **+ 60 s** at a 15–25 °C room (✓/✗). Should: ≥ 10 min at a 5 °C room (margin column vs 600 s). 0 °C is information. Above 25 °C the cell model is flat.

**Candidate at the Must corner (15 °C room, EOL, no rise credit):** ACT **16.2 min (+75 s)**; with +2 K 17.0 min (+120 s); η 0.80 15.0 min (+1 s); 400 cd/m² 11.4 min; ACT+H (FW-5 failed) 15.4 min (+26 s).

**Declared-full runtime:** the rest OCV of the slowest-reading unit at float min reads 3.252 V (ADC and RELAX included), so a fast-reading unit can reach that estimate at a true OCV of 3.252 V: runtime from there at the Must corner 14.7 min (-15 s) [C]. Firmware therefore declares V15 either when the estimate reaches V15_fw, or **180 s of further charging after** the estimate first reaches 3.252 V:

| Room / cell °C | D | min guaranteed I mA (BT1 top-off, RX at D) | OCV after top-off | runtime min | margin s |
|---|---|---|---|---|---|
| 15 | 0% | 112 | 3.285 | 15.8 | +47 |
| 15 | 20% | 96 | 3.285 | 15.8 | +46 |
| 25 | 0% | 112 | 3.286 | 19.3 | +260 |
| 25 | 20% | 96 | 3.285 | 19.3 | +257 |

**Cold-inhibited discharge (CO held off by the NTC override, discharge through the FET2 body diode, 0.8 V [E]):** occurs only while the NTC reads below the window-B cold edge (≤ 5.57 °C), i.e. a 0 °C room or a 5 °C room with no self-heating.

| Room / cell °C | min (CO on) | min (body diode) |
|---|---|---|
| 5 / 5 | 12.2 | 7.0 |
| 0 / 0 | 10.1 | 5.2 |

**Self-heating checks:** cell max = room 25 + 12 K = 37 °C; NTC hot edge min 48.53 °C (+11.5 K); Eaton 70 °C (+33 K); IC accuracy table −20…+60 °C covers it.

## 4. Life (sensitivity only; hold H-STORE-LIFE)

| Float | k | 19 °C | 29 °C (life case) | 37 °C (bound) |
|---|---|---|---|---|
| 3.30 V | central 0.212 V/doubling | 17.6 | 8.8 | 5.1 |
| 3.30 V | weak 0.33 V/doubling [E] | 10.3 | 5.1 | 3.0 |
| 3.30 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |
| 3.35 V | central 0.212 V/doubling | 14.9 | 7.5 | 4.3 |
| 3.35 V | weak 0.33 V/doubling [E] | 9.3 | 4.6 | 2.7 |
| 3.35 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |
| 3.40 V | central 0.212 V/doubling | 12.7 | 6.3 | 3.6 |
| 3.40 V | weak 0.33 V/doubling [E] | 8.3 | 4.2 | 2.4 |
| 3.40 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |

## 5. Charger and recharge (F4)

V_BR → TPS61023 (V_PRE 3.659–3.901 V) → BQ25173 (/CE pulled up to V_BR, firmware GPIO enables) → fuse → cell+; return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path 256 mΩ. Headroom at the float: V_PRE min − float max = 0.268 V ≥ 0.255 V (OK). Overdischarge restart (DO off, charge through the FET1 body diode): V_PRE min − (VDL max + 0.8 V) = 0.404 V ≥ BQ25173 dropout (RON × I) 0.278 V (OK); body-diode dissipation ≤ 153 mW until VDL.
R_ISET 1.74 kΩ → I_CHG 154/172/192 mA [C]. Branch draw at the maximum, V_BR 3.30 V: 0.2671 A vs 0.2228 A available (DK, 1.232 W); the V_BR loop limits it where needed. Charge duty 58/60 (2 s rest per minute for the rest-OCV reading).

| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |
|---|---|---|---|---|
| DK (contract, 2 % TX) | 0.3746 | no | 154 | 154 |
| DK (contract, 2 % TX) | 0.3746 | yes | 121 | 134 |
| DK-RX D=0% | 0.4156 | no | 149 | 154 |
| DK-RX D=0% | 0.4156 | yes | 112 | 125 |
| DK-RX D=20% | 0.4905 | no | 133 | 146 |
| DK-RX D=20% | 0.4905 | yes | 96 | 110 |
| DK-RX D=100% | 0.7899 | no | 71 | 84 |
| DK-RX D=100% | 0.7899 | yes | 34 | 47 |

### 5b. Declarations

Firmware declares from a **rest OCV** (charge paused 2 s, /CE high, only while the estimate is within 50 mV of a pending threshold): est = reading/(1 + tol) − RELAX ≤ true OCV. Thresholds are the lower of the fixed table (max over EOL and new-max, which bounds every cell in between) and the in-situ value (C estimate −10 %); both are guaranteed, so the lower one is. V15 is declared at V15_fw, or where V15_fw is above what the slowest unit can read at float (3.252 V) after 180 s of further charging once the estimate reaches 3.252 V (§3 shows that top-off restores ≥ 15 min). No current threshold is used, so a line-limited low current cannot declare V15.

| Cell °C | table: V5 / V15 | EOL in-situ | new-max in-situ | V15 rule |
|---|---|---|---|---|
| 25 | 2.849 / 3.160 | 2.849 / 3.160 | 2.768 / 2.939 | 3.160 |
| 15 | 2.922 / 3.260 | 2.922 / 3.260 | 2.834 / 3.020 | 3.252 + 180 s |
| 7 | 3.003 / 3.366 | 3.003 / 3.366 | 2.909 / 3.109 | 3.252 + 180 s |
| 5 | 3.028 / 3.397 | 3.028 / 3.397 | 2.931 / 3.135 | 3.252 + 180 s |

### 5c. Recharge sequences

Targets: (a) end of a 15 min session → V5 ≤ 10 min; (b) → V15 ≤ 60 min; (c) **cut-off → V5 ≤ 45 min** (ruling; line-only dimmed UI and 'Saving power' meanwhile). Cut-off start points: firmware V_END (OCV ≥ 2.500 V, rebound ignored) and the IC UV trip (OCV = VDL min 2.340 V, the fault path; DO off until VDL, body-diode charge). Scored at cell = room (no rise) and room + 2 K, EOL and new-max; window B.

| Room °C | Cell °C | Life | D (dark RX until V15) | session-end OCV | (a) min | (b) min | (c) FW cut-off → V5 | IC trip → V5 (fault path, info) | BT1 empty + cut-off → V5 (info) | pass |
|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 0% | 2.843 | 2.9 | 25.4 | 21.2 | 29.8 | 25.0 | ✓ |
| 25 | 25 | new-max | 0% | 3.097 | 0.0 | 0.0 | 36.2 | 54.5 | 39.9 | ✓ |
| 25 | 27.0 | eol | 0% | 2.843 | 2.9 | 25.4 | 21.2 | 29.8 | 25.0 | ✓ |
| 25 | 27.0 | new-max | 0% | 3.097 | 0.0 | 0.0 | 36.2 | 54.5 | 39.9 | ✓ |
| 15 | 15 | eol | 0% | 2.783 | 9.1 | 38.6 | 22.7 | 30.4 | 26.4 | ✓ |
| 15 | 15 | new-max | 0% | 3.073 | 0.0 | 0.0 | 39.4 | 55.9 | 43.1 | ✓ |
| 15 | 17.0 | eol | 0% | 2.797 | 7.8 | 31.0 | 22.3 | 30.2 | 26.1 | ✓ |
| 15 | 17.0 | new-max | 0% | 3.078 | 0.0 | 0.0 | 38.6 | 55.5 | 42.4 | ✓ |
| 25 | 25 | eol | 10% | 2.843 | 3.1 | 27.3 | 22.4 | 31.4 | 26.4 | ✓ |
| 25 | 25 | new-max | 10% | 3.097 | 0.0 | 0.0 | 38.2 | 57.5 | 42.1 | ✓ |
| 25 | 27.0 | eol | 10% | 2.843 | 3.1 | 27.3 | 22.4 | 31.4 | 26.4 | ✓ |
| 25 | 27.0 | new-max | 10% | 3.097 | 0.0 | 0.0 | 38.2 | 57.5 | 42.1 | ✓ |
| 15 | 15 | eol | 10% | 2.783 | 9.6 | 40.5 | 23.9 | 32.0 | 27.9 | ✓ |
| 15 | 15 | new-max | 10% | 3.073 | 0.0 | 0.0 | 41.6 | 59.0 | 45.5 | ✓ |
| 15 | 17.0 | eol | 10% | 2.797 | 8.2 | 33.0 | 23.6 | 31.9 | 27.5 | ✓ |
| 15 | 17.0 | new-max | 10% | 3.078 | 0.0 | 0.0 | 40.8 | 58.5 | 44.7 | ✓ |
| 25 | 25 | eol | 20% | 2.843 | 3.3 | 29.4 | 23.7 | 33.3 | 27.9 | ✓ |
| 25 | 25 | new-max | 20% | 3.097 | 0.0 | 0.0 | 40.4 | 60.9 | 44.6 | ✓ |
| 25 | 27.0 | eol | 20% | 2.843 | 3.3 | 29.4 | 23.7 | 33.3 | 27.9 | ✓ |
| 25 | 27.0 | new-max | 20% | 3.097 | 0.0 | 0.0 | 40.4 | 60.9 | 44.6 | ✓ |
| 15 | 15 | eol | 20% | 2.783 | 10.1 | 42.7 | 25.3 | 33.9 | 29.5 | ✗ |
| 15 | 15 | new-max | 20% | 3.073 | 0.0 | 0.0 | 44.0 | 62.4 | 48.2 | ✓ |
| 15 | 17.0 | eol | 20% | 2.797 | 8.7 | 35.2 | 24.9 | 33.7 | 29.1 | ✓ |
| 15 | 17.0 | new-max | 20% | 3.078 | 0.0 | 0.0 | 43.2 | 62.0 | 47.4 | ✓ |
| 25 | 25 | eol | 30% | 2.843 | 3.5 | 31.9 | 25.2 | 35.4 | 29.6 | ✓ |
| 25 | 25 | new-max | 30% | 3.097 | 0.0 | 0.0 | 43.0 | 64.7 | 47.4 | ✓ |
| 25 | 27.0 | eol | 30% | 2.843 | 3.5 | 31.9 | 25.2 | 35.4 | 29.6 | ✓ |
| 25 | 27.0 | new-max | 30% | 3.097 | 0.0 | 0.0 | 43.0 | 64.7 | 47.4 | ✓ |
| 15 | 15 | eol | 30% | 2.783 | 10.8 | 45.2 | 26.9 | 36.0 | 31.4 | ✗ |
| 15 | 15 | new-max | 30% | 3.073 | 0.0 | 0.0 | 46.8 | 66.3 | 51.2 | ✗ |
| 15 | 17.0 | eol | 30% | 2.797 | 9.2 | 37.9 | 26.5 | 35.8 | 30.9 | ✓ |
| 15 | 17.0 | new-max | 30% | 3.078 | 0.0 | 0.0 | 45.9 | 65.9 | 50.3 | ✗ |

**Bounded-RX rule:** all targets pass at 15 and 25 °C rooms, with and without rise, EOL and new-max, for dark RX duty up to **D = 10%** until V15 is declared.

**Option B at 5 °C (ruling question):**

| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min | Window A charging |
|---|---|---|---|---|---|
| 5 | 0 | 5 | blocked | ∞ | blocked |
| 5 | 2 | 7 | enabled | 25.6 | blocked |
| 5 | 4 | 9 | enabled | 25.1 | blocked |
| 0 | 2 | 2 | blocked | ∞ | blocked |
| 0 | 4 | 4 | blocked | ∞ | blocked |

Window B charges only where the cell is above its worst rising edge **5.57 °C**. In a steady 5 °C room that needs ≥ 0.57 K of powered self-heating: inside the ruled 2 K minimum, but the rise is an estimate until TH2. **So Option B does not guarantee charging at 5 °C by tolerance alone; with no rise credit the 10 min Should is met on carried-over charge** (self-discharge below).

## 6. Protection numbers (F1, F2, F3)

### 6a. Charge side (F1): every source, every converter mode

- Any current into the cell passes FET2 (CO) and R3. The IC stops it at VCU max 3.777 V after ≤ tCU 2.0 s; at any current ≤ the charge-OC max 1.320 A the overshoot is ≤ 1.320 A × 2.0 s / 476 F (EOL) = 5.5 mV → **OCV ≤ 3.783 V < 3.8 V** [C]. Above 1.320 A the charge-OC trip opens FET2 in ≤ 16 ms (≤ 21 mC more, < 0.1 mV) — sub-trip and supra-trip reverse charge are both bounded without knowing which converter drives it, including pre-bias and supply loss.
- With the fault still present the IC releases at VCL (3.535–3.657 V) or, while discharging, at ≤ VCU; each re-trip is bounded the same way, so the bound holds for repeated cycles.
- **Cold/hot block:** the NTC override holds FET2's gate at EB− whenever the NTC is outside window B or 3V3 is missing while V_BR is up — every charge source needs V_BR. No charge at a cell below ≤ 5.57 °C, independent of firmware, the BQ25173 /CE or converter mode (Eaton E-3 is the condition on the window, not on the blocking).
- Double fault (BQ25173 pass short + FET2 short): V_PRE max 3.901 V < 4.35 V surge [S ELX1491]; FET1 still blocks nothing in charge direction, so this is the residual bound.
- Normal charger max 192 mA vs charge-OC min 1.107 A: no nuisance trip.

### 6b. Discharge side (F2)

- Normal maximum store current: ACT, 300 cd/m², η 0.80, at the 2.50 V terminal less 0.3 V path: 0.347 A + burst 0.554 A = **0.901 A**. Discharge-OC min 1.107 A → margin +23%. 400 cd/m² is not a store state (300 cd/m² cap).
- Normal path: firmware V_END keeps the burst-min terminal ≥ 2.500 V; the IC never acts (+0.045 V).
- **Fault path (firmware failed): terminal excursion before the IC opens DO**, ≤ tDL max 128 ms. Worst case: OCV just above VDL min 2.340 V when the full load steps on:

| Load | Cell | ESR Ω | Terminal min V | vs 2.2 V | Duration |
|---|---|---|---|---|---|
| normal max (above) | EOL 25 °C | 0.140 | 2.214 | +0.014 | ≤ 128 ms (≤ 128 ms if OC) |
| normal max (above) | EOL 15 °C | 0.222 | 2.140 | -0.060 | ≤ 128 ms (≤ 128 ms if OC) |
| normal max (above) | EOL 5 °C | 0.352 | 2.023 | -0.177 | ≤ 128 ms (≤ 128 ms if OC) |
| sub-trip fault ≤ OC max 1.320 A | EOL 25 °C | 0.140 | 2.155 | -0.045 | ≤ 128 ms (≤ 128 ms if OC) |
| sub-trip fault ≤ OC max 1.320 A | EOL 15 °C | 0.222 | 2.047 | -0.153 | ≤ 128 ms (≤ 128 ms if OC) |
| sub-trip fault ≤ OC max 1.320 A | EOL 5 °C | 0.352 | 1.876 | -0.324 | ≤ 128 ms (≤ 128 ms if OC) |

The OCV stays ≥ VDL min − (I × t / C) ≈ 2.340 V. Whether Eaton's 2.2 V minimum is an OCV or a terminal limit, and whether sub-100 ms loaded excursions below it are acceptable, is Eaton question **E-8**.

### 6c. Short circuit and the IC's own supply (F3)

Every board-side short (cell+ net to GND/EB−) returns through R3, so the IC sees it. Loop outside the cell, minimum: R3 min 32.6 + FET pair 7 [E] + fuse cold 39 [E] + copper 5 = 84 mΩ. **Available-current bound** (cell ESR 0, fuse and FET 0, VCU max): 3.777 / 32.6 mΩ = **116 A** < fuse breaking 200 A @ 63 VDC (UL) / 100 A @ 125 VDC (IEC) [S].

The cell terminal collapses to I × R_ext during a short, and the IC's VDD follows it through R1·C1 (τ ≥ 0.69 ms: R1 1 kΩ, C1 1 µF at ≥ 70%, both at the datasheet maxima). The IC must stay ≥ VDSOP1 min 1.5 V until it has driven DO low (≤ tSHORT max 560 µs); after that the FET1 turn-off is self-reinforcing (falling current raises the terminal). Gate discharge bound: Qg max / (VGS(th) min / RDOL max) = 467 µs [C, conservative].

| Cell state | Cell V at the short | ESR Ω | I short A | Terminal (VDD floor) V | VDD at tSHORT max V | IC alive? | BST trips above A | BST trips? | protected? | I²t to clear (≤ 1.03 ms) A²s | vs fuse melt 5.89 A²s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.390 | 0.035 | 28.6 | 2.39 | 2.84 | yes | 6.11 | yes | ✓ | 0.84 | below |
| new, ESR min [E] | 2.500 | 0.035 | 21.1 | 1.76 | 2.09 | yes | 4.51 | yes | ✓ | 0.46 | below |
| new, ESR min [E] | 2.340 | 0.035 | 19.7 | 1.65 | 1.96 | yes | 4.23 | yes | ✓ | 0.40 | below |
| new, ESR max | 3.390 | 0.070 | 22.1 | 1.84 | 2.53 | yes | 6.11 | yes | ✓ | 0.50 | below |
| new, ESR max | 2.500 | 0.070 | 16.3 | 1.36 | 1.87 | yes | 4.51 | yes | ✓ | 0.27 | below |
| new, ESR max | 2.340 | 0.070 | 15.2 | 1.27 | 1.75 | yes | 4.23 | yes | ✓ | 0.24 | below |
| EOL 25 °C | 3.390 | 0.140 | 15.2 | 1.27 | 2.21 | yes | 6.11 | yes | ✓ | 0.24 | below |
| EOL 25 °C | 2.500 | 0.140 | 11.2 | 0.93 | 1.63 | yes | 4.51 | yes | ✓ | 0.13 | below |
| EOL 25 °C | 2.340 | 0.140 | 10.5 | 0.87 | 1.53 | yes | 4.23 | yes | ✓ | 0.11 | below |
| EOL 15 °C | 3.390 | 0.222 | 11.1 | 0.93 | 2.03 | yes | 6.11 | yes | ✓ | 0.13 | below |
| EOL 15 °C | 2.500 | 0.222 | 8.2 | 0.68 | 1.49 | **no** | 4.51 | yes | ✓ | 0.07 | below |
| EOL 15 °C | 2.340 | 0.222 | 7.7 | 0.64 | 1.40 | **no** | 4.23 | yes | ✓ | 0.06 | below |
| EOL 5 °C | 3.390 | 0.352 | 7.8 | 0.65 | 1.87 | yes | 6.11 | yes | ✓ | 0.06 | below |
| EOL 5 °C | 2.500 | 0.352 | 5.7 | 0.48 | 1.38 | **no** | 4.51 | yes | ✓ | 0.03 | below |
| EOL 5 °C | 2.340 | 0.352 | 5.4 | 0.45 | 1.29 | **no** | 4.23 | yes | ✓ | 0.03 | below |
| EOL 0 °C | 3.390 | 0.443 | 6.4 | 0.54 | 1.81 | yes | 6.11 | yes | ✓ | 0.04 | below |
| EOL 0 °C | 2.500 | 0.443 | 4.8 | 0.40 | 1.33 | **no** | 4.51 | yes | ✓ | 0.02 | below |
| EOL 0 °C | 2.340 | 0.443 | 4.4 | 0.37 | 1.25 | **no** | 4.23 | yes | ✓ | 0.02 | below |

**The IC supply alone does not hold in every case**; with the backup short trip (BST) every case 0–25 °C is protected. No-ESR bound let-through: 116² × 1.03 ms = 13.8 A²s (may melt the fuse; safe direction). FET pulse: ISM 52 A [S] vs the ESR-min case; above ISM is [U] (TI question TI-2): a FET failing short leaves the fuse (below), failing open loses the store (safe).

**BST (backup short trip) margins [C]:** threshold k × V_B, k = 0.0685–0.0711 (10 MΩ / 750 kΩ, 1 %), V_B = cell − D_B 0.1–0.35 V [E], TLV7031 VIO ±8 mV [S]. Lowest threshold (cell at VDL min, V_B low) **128 mV** vs VM at the normal maximum 0.901 A 75 mV (FET pair at VGS 1.9 V, hot) and at the discharge-OC max 1.320 A 110 mV: no nuisance trip (OK, +19 mV). Trip currents use the minimum loop (R3 min + FET pair 7 mΩ); a collapsing gate drive raises the FET resistance and only lowers the trip current. Response: VM filter 10 µs + TLV7031 tPHL 3 µs typ [S; no max published, U] + Q_K gate pull ≤ 1 µs [E] ≈ ≤ 30 µs [E].

**Fuse coverage of the second fault (FET1 shorted, IC cannot open DO):**

| Fault current | Multiple of In | Pre-arc (UMT 250 T) [S] | Cell rating [S] |
|---|---|---|---|
| 1.3 A | 0.81 | ≥ 60 min hold at 1.25 In; none guaranteed | ≤ 4.25 A continuous |
| 2.0 A | 1.25 | ≥ 60 min hold at 1.25 In; none guaranteed | ≤ 4.25 A continuous |
| 3.2 A | 2.00 | ≤ 120 s | ≤ 4.25 A continuous |
| 6.4 A | 4.00 | ≤ 120 s | 28 A for 3 s |
| 16.0 A | 10.00 | ≤ 100 ms | 28 A for 3 s |

Uncleared band with FET1 shorted: 1.6–3.2 A, inside the cell's 4.25 A continuous rating; the cell then drains to empty (Eaton question E-8). Second fault only.

**Sub-trip faults (below the discharge-OC min 1.107 A):** current ≤ 1.320 A (worst trip), power into the fault ≤ 4.48 W, energy ≤ one discharge to VDL ≤ 3069 J over ≥ 14 min (C max) [C]. The IC then opens DO and powers down; it releases only when a charger is connected **and** the load is gone (VM ≤ 0.8 × VDD), so a persistent fault does not retry. Firmware FW-OC2 refuses to charge (/CE high) after an unexplained discharge (OCV falling with DISCH off by > 20 mV/h) and flags 'store service'.

### 6d. Storage, unpowered (F3 / storage)

Cell leakage bound 70 µA [S, 72 h value used as a bound]; board 11.0 µA above VDL (IC 5 + BQ25173 IQ_OUT 0.8 + TPS63802 ISD 0.6 [S] + sense dividers 3.4 [E] + BST 1.2 [S/C]); 3.9 µA after a UV trip.

| Start | → VDL min (IC opens DO) days, new C min | EOL | then → 2.2 V days, new C min | EOL |
|---|---|---|---|---|
| float min 3.310 V | 94 | 66 | +15 | +10 |
| ship at 3.0 V 3.000 V | 64 | 45 | +15 | +10 |
| firmware cut-off 2.500 V | 16 | 11 | +15 | +10 |

Below 2.2 V: firmware FW-LOW refuses charge and flags 'store service' (Eaton E-7b: may a cell that self-discharged below 2.2 V be recharged, at what current?). Below the IC's 0 V inhibit (0.7–1.7 V) hardware refuses too.

## 7. Rev 10 VA inputs (F5 handoff; owner: H-VA-FAULT agent)

Baseline rev 9 @ 0253714: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA (limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. Inputs, not a pass/fail call.

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (owner nets out U94) | +54 µF nominal, +65 µF max | [E] |
| V2-min | U90 enable: extra charge time at I_OS min, V_BR to VBUCK max, C max | +0.63 ms | [C] |
| V2-nom | U90 enable: extra charge time at I_OS nom, V_BR to VBUCK max, C max | +0.56 ms | [C] |
| V2-max | U90 enable: extra charge time at I_OS max, V_BR to VBUCK max, C max | +0.50 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2671 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2937 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta vs the S5 baseline charger (135–165 mA direct on V_BR) | +129 mA max | [C] |
| V6 | Charger sequencing | TPS61023 EN and BQ25173 /CE never overlap WIN or the U90 inrush (firmware + /CE pull-up to V_BR: disabled until firmware runs); V_PRE capacitor charge ≈ 83 µC per enable [E] | design |
| V7 | Always-on 3V3 load added (REST side) | **1.10 mW** (0.333 mA); round 4 had INA186, REF35, 4 × TLV704x, latch (≈ 0.40 mW more): **delta vs round 4 negative** | TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max 0.006 mW [S SLVSE13J]; NTC divider, worst at 70 C (10 k + NTC) 0.928 mW [C]; NTC threshold string 200 k 0.054 mW [E design]; NTC_OK pull-up 100 k (worst: output low, out of window) 0.109 mW [E design] |
| V7b | V_BR pull-ups (behind U90) | 0.120 mW max | BLOCK pull-up 1 M to V_BR (pulled low by Q_INV when in window) 0.011 mW [E design]; BQ25173 /CE pull-up 100 k to V_BR (GPIO low = charge enabled) 0.109 mW [E design] |
| V8 | Cell-side draw (not line) | 11.0 µA; 3.9 µA after a UV trip | [S/E] |
| V9 | Store thresholds | V_RES 2.56 V, V_END 2.516 V set (firmware, burst-min); IC VDL 2.340–2.455 V backstop; STORE_OK = firmware state (no hardware V_OK) | [C] |
| V10 | U94 TPS61021A → TPS63802 (buck-boost, VIN 1.3–5.5 V) directly on cell+ (no LM66100) | input range | [S SLVSEU9D] |
| V11 | Store debit per TPS63802 enable (max-based) | ½ × COUT max (44 µF × 1.2) × V_BR max² = 0.25 mJ + IQ × t_on (11 µA typ; no max published [U]) — replaces the round-4 '≤ 20 mJ' derived from a minimum | [C/S] |
| V12 | Backfeed into the cell | **bounded, not removed:** any source, any mode: OCV ≤ 3.783 V, current ≤ 1.320 A or trip ≤ 16 ms; zero outside the NTC window. Line-side: a TPS63802 reverse current is a V_BR load billed at I_OS max like every other V_BR load | [C] |

## 8. Exact-MPN availability, executable quantities

From store_prices.json (fetched 2026-12-14T22:30:49+00:00 UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of exact-MPN stock at authorised distributors, one figure per distributor (largest; Onlinecomponents.com counted as Master Electronics; Verical is Arrow's marketplace and may overlap Arrow). 'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.

| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |
|---|---|---|---|---|---|---|
| HS1625-3R8227-R | 39 | TME 6, Mouser 33 | MOQ 1296 | $13.01 (TME) | $11.32 (Mouser) | **no** |
| HS1225-3R8127-R | 24 | Newark 19, Master 5 | MOQ 1200; MOQ 100 | $21.81 (Newark) | $15.81 (Newark) | **no** |
| HSL1625-3R8227-R | 480 | Newark 30, Future 150, Verical 150, Master 150 | MOQ 1296, 27 Weeks, 5 Days; MOQ 1296 | $12.62 (Newark) | $10.00 (Master) | $6.99 (Future) |
| HSL1225-3R8127-R | 0 | — | MOQ 1200; MOQ 600 | **no** | **no** | **no** |
| HSH1630-3R8457-R | 40 | TTI 40 | MOQ 960; MOQ 240 | **no** | **no** | **no** |
| HSH1235-3R8307-R | 644 | Newark 594, TTI 50 | MOQ 1200, 27 Weeks, 5 Days; MOQ 1200 | $7.92 (Newark) | $7.92 (Newark) | $5.99 (Newark) |
| HSH1840-3R8857-R | 414 | TTI 40, Mouser 374 | MOQ 480, 27 Weeks, 5 Days; MOQ 480 | $26.32 (Mouser) | $17.68 (Mouser) | $17.67 (Mouser) |
| VEL13353R8257G | 5 | Newark 5 | — | $5.03 (Newark) | **no** | **no** |
| LIC1840RS3R8107 | 20 | Verical 20 | — | **no** | $31.29 (Verical) | **no** |
| LIC1840RH3R8107 | 0 | — | — | **no** | **no** | **no** |
| HV1840-2R7606-R | 37829 | Newark 200, Master 19354, Verical 18005, Arrow 270 | — | $9.15 (Newark) | $6.27 (Verical) | $5.02 (Verical) |
| TPS63802DLAR | 21984 | Mouser 9654, DigiKey 12330 | — | $3.40 (DigiKey) | $2.55 (DigiKey) | $2.10 (DigiKey) |
| TPS61023DRLR | 22347 | Arrow 34, Verical 34, Mouser 19104, DigiKey 3175 | — | $1.07 (Arrow) | $0.67 (Verical) | $0.80 (DigiKey) |
| BQ25173DSGR | 0 | — | — | **no** | **no** | **no** |
| TPS3840PL26DBVR | 1654 | Mouser 1654 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840DL26DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| TPS3840PH26DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| TPS3840PL34DBVR | 1387 | Mouser 1387 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840PL33DBVR | 2279 | Mouser 1008, DigiKey 1271 | — | $0.93 (DigiKey) | $0.67 (DigiKey) | $0.53 (DigiKey) |
| TLV7042DDFR | 18142 | Mouser 12081, DigiKey 6061 | MOQ 3000 | $1.86 (DigiKey) | $1.36 (DigiKey) | $1.11 (DigiKey) |
| TLV7041DBVR | 9740 | Arrow 2360, Verical 2360, Mouser 130, DigiKey 4890 | — | $0.67 (Arrow) | $0.41 (Verical) | $0.36 (Verical) |
| REF35250QDBVR | 2 | Maritex 2 | — | $3.27 (Maritex) | **no** | **no** |
| REF3325AIDBZR | 6436 | TME 1, Mouser 92, Maritex 6343 | — | $0.52 (Maritex) | $0.52 (Maritex) | $0.52 (Maritex) |
| DMG2305UX-7 | 123247 | Newark 24247, Future 72000, Arrow 27000 | — | $0.08 (Arrow) | $0.08 (Arrow) | $0.08 (Arrow) |
| TPS22918DBVR | 17994 | Verical 1727, Arrow 1727, Mouser 14540 | — | $0.50 (Arrow) | $0.35 (Arrow) | $0.24 (Verical) |
| PMV27UPEAR | 0 | — | MOQ 6000, 53 Weeks, 1 Days; MOQ 100 | **no** | **no** | **no** |
| TPS22917DBVR | 2134 | TME 2134 | — | $0.43 (TME) | $0.32 (TME) | $0.27 (TME) |
| SF-1206F150-2 | 21906 | Avnet 5000, Newark 5000, Mouser 11906 | — | $0.57 (Newark) | $0.54 (Avnet) | $0.34 (Newark) |
| NXFT15XH103FA2B050 | 0 | — | — | **no** | **no** | **no** |
| B57861S0103F040 | 253741 | Avnet 541, Arrow 119336, Verical 103831, TME 4088, Newark 25945 | — | $1.40 (TME) | $0.92 (TME) | $0.76 (TME) |
| VEL10303R8107G | 220 | Newark 220 | — | $4.52 (Newark) | $4.52 (Newark) | $3.82 (Newark) |
| LM66100DCKR | 61984 | Maritex 31384, Mouser 30600 | MOQ 3000 | $0.42 (Mouser) | $0.29 (Mouser) | $0.22 (Mouser) |
| DMP1022UFDF-7 | 847 | Mouser 847 | — | $1.03 (Mouser) | $0.51 (Mouser) | $0.45 (Mouser) |
| 3403.0171.11 | 7314 | Sager 1600, Arrow 2600, TME 3114 | MOQ 100 | $0.74 (Sager) | $0.65 (TME) | $0.57 (TME) |
| 3403.0171.24 | 223880 | Sager 6000, TME 5319, Newark 210500, Mouser 2061 | — | $0.74 (Sager) | $0.74 (Sager) | $0.70 (TME) |
| INA186A3IDDFR | 7847 | Mouser 2887, DigiKey 4960 | — | $1.20 (DigiKey) | $0.87 (DigiKey) | $0.70 (DigiKey) |
| TPS3840PL25DBVR | 25689 | Mouser 21379, DigiKey 4310 | — | $0.82 (DigiKey) | $0.58 (DigiKey) | $0.46 (DigiKey) |
| TPS3840PL24DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| SN74LVC1G74DCUR | 2358 | Arrow 1179, Verical 1179 | — | $0.50 (Arrow) | $0.30 (Verical) | $0.26 (Verical) |
| GPVOUS-0.040-01-0816 | 540 | Mouser 372, Sager 16, DigiKey 152 | — | $25.57 (DigiKey) | $24.40 (Mouser) | $20.16 (Mouser) |
| TFLEX-340 | 0 | — | — | **no** | **no** | **no** |
| S-82A1ABT-I6T1U | 87 | Verical 87 | MOQ 1250 | **no** | **no** | **no** |
| CSD83325L | 365325 | Rochester 361750, Mouser 3575 | — | $1.01 (Mouser) | $0.46 (Mouser) | $0.24 (Rochester) |
| WSL2512R0330FEA | 83514 | Avnet 12000, Newark 3166, Future 62000, Arrow 348, Verical 6000 | — | $0.34 (Verical) | $0.34 (Verical) | $0.34 (Verical) |
| 3403.0168.11 | 2762 | TME 688, Newark 1300, Mouser 774 | MOQ 500 | $1.10 (TME) | $1.02 (TME) | $0.72 (TME) |
| 3403.0168.24 | 7192 | Sager 4000, Master 1320, TME 1872 | — | $0.74 (Sager) | $0.74 (Sager) | $0.49 (Master) |
| DMN2041L-7 | 3523 | Avnet 3000, Arrow 107, Mouser 416 | — | $0.04 (Avnet) | $0.04 (Avnet) | $0.04 (Arrow) |
| TLV7031DBVR | 6417 | Arrow 37, Verical 37, DigiKey 6343 | — | $0.66 (Arrow) | $0.41 (Verical) | $0.66 (DigiKey) |
| RB751S40T1G | 75063 | Newark 6000, Rochester 12721, TME 256, Master 56000, Mouser 86 | MOQ 50000; MOQ 12000 | $0.04 (Master) | $0.04 (Master) | $0.04 (Master) |

