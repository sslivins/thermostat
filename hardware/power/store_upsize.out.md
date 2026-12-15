`store_upsize.py` round 6, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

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
| Float (BQ25173 VREG) | 3.370 V | 3.330–3.411 V | < VCL min (no OV release cycling in normal charge) | OK (+124 mV to VCL min, +304 mV to VCU min) |
| VCU overcharge detect (CO off after tCU 0.55–2.0 s) | 3.750 V | 3.715–3.777 V | max < 3.8 V rated | OK (23 mV) |
| VCL overcharge release | 3.600 V | 3.535–3.657 V | > float max | OK |
| VDL overdischarge detect (DO off after tDL 35–128 ms, then power-down) | 2.400 V | 2.340–2.455 V | min ≥ 2.2 V allowed; max < firmware V_END true min 2.500 V | OK (+140 mV / +45 mV) |
| VDU overdischarge release (without charger) | 2.600 V | 2.490–2.705 V | with a charger (VM ≤ 0) release is at VDL | info |
| VDIOV1 discharge OC (tDIOV1 35–128 ms) | 40 mV | 1.107–1.320 A | > normal maximum (below) | see below |
| VSHORT load short (tSHORT 154–560 µs) | 60 mV | 1.197–2.456 A | — | info |
| VCIOV charge OC (tCIOV 4.4–16 ms) | −40 mV | 1.107–1.320 A | > charger max 192 mA | OK (×5.8) |
| 0 V charge inhibit | — | 0.7–1.7 V | below this the IC refuses charge (hardware) | info |
| FET VGS(th) (CSD83325L) | 1.0 V | 0.7–1.4 V | ≤ VDL (Table 13 note) | OK |

Firmware (FW-LOW, burst-min ADC reading on the cell terminal, Kelvin; ADC ±0.77%):

- **V_END** (end of the degraded reserve) set 2.519 V → true terminal **≥ 2.500 V including TX bursts**, ≤ 2.539 V. In normal service the cell never goes below the 2.5 V rated working voltage, and the IC (VDL max 2.455 V) never pre-empts firmware: margin 45 mV, with no dependence on the tDL filter or a delay-reset rule.
- **V_RES** (end of the counted session) set **2.57 V**: the lowest 10 mV step whose reserve (lowest V_RES stop → latest V_END stop, 40 cd/m², EOL, cells 25, 15, 5 °C without rise credit) is ≥ 60 s and ≥ 0.779 J.
- **NTC window B (selected, conditional on Eaton E-3):** can ≥ 0 °C + offset 1 K + lag 2 K = 3 °C; nominal cold **4.3 °C**, edges 3.01–5.57 °C (T rising 3.44–5.57); hot nominal **50.2 °C**, edges 48.53–51.94 °C [C]. Window A (can ≥ 5 °C) for comparison: nominal 9.3 °C, edges 8.09–10.49 °C.
- NTC divider worst 3V3 draw at 70 °C 0.93 mW [C].

## 3. Runtime at EOL (F4 margin ruling)

EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min terminal), ACT at 1.232 W, η 0.85, 300 cd/m², path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no rise credit** (cell = room). Rise column: cell = room + 2 K (information until TH2).

| Store, float | Room °C | C F (EOL) | ESR Ω | **min, no rise** | margin s | reserve s | min, +2 K | 400 cd/m² min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η | ACT+H min (FW-5 failed) | path R mΩ at V_RES |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.37 V (candidate) | 25 | 476 | 0.140 | **19.8** ✓ | +291 | 200 | 19.8 | 14.2 | 18.5 | 21.2 | 22.0 | 0.675 | 18.9 | 344 |
| HSH1840 @3.37 V (candidate) | 15 | 428 | 0.222 | **16.2** ✓ | +75 | 180 | 17.0 | 11.4 | 15.0 | 17.5 | 18.1 | 0.800 | 15.4 | 344 |
| HSH1840 @3.37 V (candidate) | 5 | 381 | 0.352 | **12.2** ✓ | +134 | 160 | 13.1 | 8.2 | 11.1 | 13.3 | 13.8 | 0.976 | 11.6 | 344 |
| HSH1840 @3.37 V (candidate) | 0 | 357 | 0.443 | **10.0** | -297 | 150 | 10.9 | 6.5 | 9.0 | 11.1 | 11.4 | 1.000 | 9.4 | 344 |
| HSH1840 @3.35 V (round 5) | 25 | 476 | 0.140 | **19.1** ✓ | +249 | 200 | 19.1 | 13.7 | 17.8 | 20.5 | 21.3 | 0.696 | 18.2 | 344 |
| HSH1840 @3.35 V (round 5) | 15 | 428 | 0.222 | **15.6** ✗ | +38 | 180 | 16.4 | 10.9 | 14.4 | 16.8 | 17.4 | 0.824 | 14.8 | 344 |
| HSH1840 @3.35 V (round 5) | 5 | 381 | 0.352 | **11.7** ✓ | +101 | 160 | 12.5 | 7.8 | 10.6 | 12.7 | 13.2 | 1.000 | 11.0 | 344 |
| HSH1840 @3.35 V (round 5) | 0 | 357 | 0.443 | **9.5** | -328 | 150 | 10.4 | 6.2 | 8.6 | 10.5 | 10.8 | 1.000 | 9.0 | 344 |
| HSH1840 @3.40 V | 25 | 476 | 0.140 | **20.9** ✓ | +354 | 200 | 20.9 | 14.9 | 19.4 | 22.4 | 23.2 | 0.647 | 19.9 | 344 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | **17.2** ✓ | +132 | 180 | 18.0 | 12.1 | 15.9 | 18.5 | 19.2 | 0.766 | 16.3 | 344 |
| HSH1840 @3.40 V | 5 | 381 | 0.352 | **13.1** ✓ | +184 | 160 | 13.9 | 8.8 | 11.9 | 14.2 | 14.7 | 0.934 | 12.3 | 344 |
| HSH1840 @3.40 V | 0 | 357 | 0.443 | **10.8** | -251 | 150 | 11.7 | 7.1 | 9.8 | 11.9 | 12.3 | 1.000 | 10.2 | 344 |

Must: ≥ 15 min **+ 60 s** at a 15–25 °C room (✓/✗). Should: ≥ 10 min at a 5 °C room (margin column vs 600 s). 0 °C is information. Above 25 °C the cell model is flat.

**Candidate at the Must corner (15 °C room, EOL, no rise credit):** ACT **16.2 min (+75 s)**; with +2 K 17.0 min (+120 s); η 0.80 15.0 min (+0 s); 400 cd/m² 11.4 min; ACT+H (FW-5 failed) 15.4 min (+25 s).

**'Full' = settled float (F5):** the Must is scored from **float min − RELAX − settle gap**. Firmware declares '15 min restored' only at a rest instant (every 60 s) where the slowest estimate ≥ 3.264 V **and** the rest OCV rose ≤ 1.0 mV since the previous rest (read error ±0.5 mV [E]). A rise that small with the charger in CC would need a charge current below I_settle; the guaranteed dark charge current is far above it, so a settled reading implies the CV taper, i.e. OCV ≥ float min − gap [C]. No top-off timer (removed).

| Room / cell °C | Life | C F | ESR Ω | settle gap mV | I_settle mA | min guaranteed I_CHG mA (BT1 charging, RX 30 %) | CV implied? | settled OCV V | Must min from settled | margin s | from V_DECL_FULL only (info) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 15 | eol | 428 | 0.222 | 5.3 | 11.1 | 88 | yes | 3.314 | 16.2 | +75 | 14.7 (-20 s) |
| 15 | new-max | 918 | 0.111 | 8.7 | 23.7 | 88 | yes | 3.311 | 39.2 | +1454 | 14.7 (-20 s) |
| 25 | eol | 476 | 0.140 | 4.9 | 12.3 | 88 | yes | 3.315 | 19.8 | +291 | 18.1 (+183 s) |
| 25 | new-max | 1020 | 0.070 | 8.6 | 26.4 | 88 | yes | 3.311 | 45.5 | +1833 | 18.1 (+183 s) |

Settled ⇒ CV in every case (guaranteed current ≥ 2 × I_settle). The 'new-max' rows use the as-new C max, which gives the largest gap; the Must margin is the EOL row.

**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power 0.719 W constant, output 0.611 W at η 0.85 (V_BR side: LED 300 cd/m² 0.639 W less the throttled line branch); VIN at the pin 3.193 V at the start → **2.594 V** at the V_RES stop (burst minimum **2.347 V**); input current 0.225–0.277 A (+ burst 0.442 A). B-E1 must show η ≥ 0.85 at VIN 2.35–3.19 V, VOUT 3.00 V, POUT 0.611–1.585 W (bench gate; datasheet Fig 10-9 typical only).

**Cold-inhibited discharge (CO held off by the NTC override, discharge through the FET2 body diode, 0.8 V [E]):** occurs only while the NTC reads below the window-B cold edge (≤ 5.57 °C), i.e. a 0 °C room or a 5 °C room with no self-heating.

| Room / cell °C | min (CO on) | min (body diode) |
|---|---|---|
| 5 / 5 | 12.2 | 6.9 |
| 0 / 0 | 10.0 | 5.1 |

**Self-heating checks:** cell max = room 25 + 12 K = 37 °C; NTC hot edge min 48.53 °C (+11.5 K); Eaton 70 °C (+33 K); IC accuracy table −20…+60 °C covers it.

## 4. Life (sensitivity only; hold H-STORE-LIFE)

| Float | k | 19 °C | 29 °C (life case) | 37 °C (bound) |
|---|---|---|---|---|
| 3.35 V | central 0.212 V/doubling | 14.9 | 7.5 | 4.3 |
| 3.35 V | weak 0.33 V/doubling [E] | 9.3 | 4.6 | 2.7 |
| 3.35 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |
| 3.37 V | central 0.212 V/doubling | 14.0 | 7.0 | 4.0 |
| 3.37 V | weak 0.33 V/doubling [E] | 8.9 | 4.4 | 2.5 |
| 3.37 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |
| 3.40 V | central 0.212 V/doubling | 12.7 | 6.3 | 3.6 |
| 3.40 V | weak 0.33 V/doubling [E] | 8.3 | 4.2 | 2.4 |
| 3.40 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |

## 5. Charger and recharge (F4)

V_BR → TPS61023 (V_PRE 3.678–3.921 V) → BQ25173 (/CE pulled up to V_BR, firmware GPIO enables) → fuse → cell+; return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path 256 mΩ. Headroom at the float: V_PRE min − float max = 0.268 V ≥ 0.255 V (OK). Overdischarge restart (DO off, charge through the FET1 body diode): V_PRE min − (VDL max + 0.8 V) = 0.423 V ≥ BQ25173 dropout (RON × I) 0.278 V (OK); body-diode dissipation ≤ 153 mW until VDL.
R_ISET 1.74 kΩ → I_CHG 154/172/192 mA [C]. Branch draw at the maximum, V_BR 3.30 V: 0.2685 A vs 0.2228 A available (DK, 1.232 W); the V_BR loop limits it where needed. Charge duty 58/60 (2 s rest per minute for the rest-OCV reading).

| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |
|---|---|---|---|---|
| DK (contract, 2 % TX) | 0.3746 | no | 154 | 154 |
| DK (contract, 2 % TX) | 0.3746 | yes | 120 | 133 |
| DK-RX D=0% | 0.4156 | no | 148 | 154 |
| DK-RX D=0% | 0.4156 | yes | 111 | 124 |
| DK-RX D=20% | 0.4905 | no | 132 | 146 |
| DK-RX D=20% | 0.4905 | yes | 96 | 109 |
| DK-RX D=100% | 0.7899 | no | 70 | 83 |
| DK-RX D=100% | 0.7899 | yes | 34 | 47 |

### 5b. Declarations

Charge always pauses 2 s per minute (/CE high, duty 58/60); the firmware reads the rest OCV and makes every declaration only at those rest instants (cadence 60 s, modelled exactly). est = reading/(1 + tol) − RELAX ≤ true OCV. V5 uses the lower of the fixed table (max over EOL and new-max) and the in-situ value (C estimate −10 %). 'Full' (15 min restored) is only the settled-float rule of §3 (est ≥ 3.264 V and rise ≤ 1.0 mV/min); no current threshold and no top-off timer.

| Cell °C | table: V5 / V15 (info) | EOL in-situ | new-max in-situ |
|---|---|---|---|
| 25 | 2.863 / 3.175 | 2.863 / 3.175 | 2.782 / 2.953 |
| 15 | 2.936 / 3.274 | 2.936 / 3.274 | 2.848 / 3.034 |
| 7 | 3.018 / 3.380 | 3.018 / 3.380 | 2.923 / 3.123 |
| 5 | 3.042 / 3.411 | 3.042 / 3.411 | 2.946 / 3.150 |

### 5c. Recharge sequences (F6)

Targets (round 6b, L-E/L-G): (a) end of a 15 min session → V5 **≤ 12 min**; (b) → 'full' (settled) ≤ 60 min; (c) firmware cut-off → V5 ≤ 45 min, **counted from BT1 READY** when BT1 is also empty. **BT1 first (L-E):** after a double-empty start the store charger is held (/CE high) and BT1 reaches READY in ≤ 15.1 min (15 F × 2.420 V / 40 mA), so heating/cooling control is ready first; then the store runs the same sequence as with BT1 full (BT1 top-off above READY waits for the store's V5). Cut-off start points: firmware V_END (OCV ≥ 2.500 V) and the IC UV trip (OCV = VDL min 2.340 V, body-diode charge). Scored at cell = room and room + 2 K, EOL and new-max; window B.

| Room °C | Cell °C | Life | D (dark RX until full) | session-end OCV | (a) min | (b) min | (c) cut-off → V5 (from BT1 READY if BT1 empty) | BT1 READY (double-empty start) | double-empty start → store V5 (info) | IC trip → V5 (fault path, info) | pass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 0.0% | 2.858 | 4.0 | 42.0 | 24.0 | 15.1 | 39.1 | 33.0 | ✓ |
| 25 | 25 | new-max | 0.0% | 3.108 | 1.0 | 45.0 | 40.0 | 15.1 | 55.1 | 59.0 | ✓ |
| 25 | 27.0 | eol | 0.0% | 2.858 | 4.0 | 42.0 | 24.0 | 15.1 | 39.1 | 33.0 | ✓ |
| 25 | 27.0 | new-max | 0.0% | 3.108 | 1.0 | 45.0 | 40.0 | 15.1 | 55.1 | 59.0 | ✓ |
| 15 | 15 | eol | 0.0% | 2.797 | 10.0 | 41.0 | 25.0 | 15.1 | 40.1 | 33.0 | ✓ |
| 15 | 15 | new-max | 0.0% | 3.083 | 1.0 | 45.0 | 44.0 | 15.1 | 59.1 | 61.0 | ✓ |
| 15 | 17.0 | eol | 0.0% | 2.811 | 9.0 | 41.0 | 25.0 | 15.1 | 40.1 | 33.0 | ✓ |
| 15 | 17.0 | new-max | 0.0% | 3.089 | 1.0 | 45.0 | 43.0 | 15.1 | 58.1 | 60.0 | ✓ |
| 25 | 25 | eol | 5.0% | 2.858 | 4.0 | 43.0 | 24.0 | 15.1 | 39.1 | 33.0 | ✓ |
| 25 | 25 | new-max | 5.0% | 3.108 | 1.0 | 46.0 | 41.0 | 15.1 | 56.1 | 61.0 | ✓ |
| 25 | 27.0 | eol | 5.0% | 2.858 | 4.0 | 43.0 | 24.0 | 15.1 | 39.1 | 33.0 | ✓ |
| 25 | 27.0 | new-max | 5.0% | 3.108 | 1.0 | 46.0 | 41.0 | 15.1 | 56.1 | 61.0 | ✓ |
| 15 | 15 | eol | 5.0% | 2.797 | 10.0 | 43.0 | 26.0 | 15.1 | 41.1 | 34.0 | ✓ |
| 15 | 15 | new-max | 5.0% | 3.083 | 1.0 | 46.0 | 45.0 | 15.1 | 60.1 | 62.0 | ✓ |
| 15 | 17.0 | eol | 5.0% | 2.811 | 9.0 | 42.0 | 25.0 | 15.1 | 40.1 | 34.0 | ✓ |
| 15 | 17.0 | new-max | 5.0% | 3.089 | 1.0 | 46.0 | 44.0 | 15.1 | 59.1 | 62.0 | ✓ |
| 25 | 25 | eol | 7.5% | 2.858 | 4.0 | 44.0 | 25.0 | 15.1 | 40.1 | 34.0 | ✓ |
| 25 | 25 | new-max | 7.5% | 3.108 | 1.0 | 46.0 | 42.0 | 15.1 | 57.1 | 62.0 | ✓ |
| 25 | 27.0 | eol | 7.5% | 2.858 | 4.0 | 44.0 | 25.0 | 15.1 | 40.1 | 34.0 | ✓ |
| 25 | 27.0 | new-max | 7.5% | 3.108 | 1.0 | 46.0 | 42.0 | 15.1 | 57.1 | 62.0 | ✓ |
| 15 | 15 | eol | 7.5% | 2.797 | 11.0 | 43.0 | 26.0 | 15.1 | 41.1 | 34.0 | ✓ |
| 15 | 15 | new-max | 7.5% | 3.083 | 1.0 | 47.0 | 45.0 | 15.1 | 60.1 | 63.0 | ✓ |
| 15 | 17.0 | eol | 7.5% | 2.811 | 9.0 | 43.0 | 26.0 | 15.1 | 41.1 | 34.0 | ✓ |
| 15 | 17.0 | new-max | 7.5% | 3.089 | 1.0 | 47.0 | 45.0 | 15.1 | 60.1 | 63.0 | ✓ |
| 25 | 25 | eol | 10.0% | 2.858 | 4.0 | 44.0 | 25.0 | 15.1 | 40.1 | 34.0 | ✓ |
| 25 | 25 | new-max | 10.0% | 3.108 | 1.0 | 47.0 | 43.0 | 15.1 | 58.1 | 63.0 | ✓ |
| 25 | 27.0 | eol | 10.0% | 2.858 | 4.0 | 44.0 | 25.0 | 15.1 | 40.1 | 34.0 | ✓ |
| 25 | 27.0 | new-max | 10.0% | 3.108 | 1.0 | 47.0 | 43.0 | 15.1 | 58.1 | 63.0 | ✓ |
| 15 | 15 | eol | 10.0% | 2.797 | 11.0 | 43.0 | 26.0 | 15.1 | 41.1 | 35.0 | ✓ |
| 15 | 15 | new-max | 10.0% | 3.083 | 1.0 | 47.0 | 46.0 | 15.1 | 61.1 | 64.0 | ✗ |
| 15 | 17.0 | eol | 10.0% | 2.811 | 9.0 | 44.0 | 26.0 | 15.1 | 41.1 | 35.0 | ✓ |
| 15 | 17.0 | new-max | 10.0% | 3.089 | 1.0 | 47.0 | 45.0 | 15.1 | 60.1 | 64.0 | ✓ |
| 25 | 25 | eol | 20.0% | 2.858 | 4.0 | 47.0 | 26.0 | 15.1 | 41.1 | 36.0 | ✓ |
| 25 | 25 | new-max | 20.0% | 3.108 | 1.0 | 49.0 | 45.0 | 15.1 | 60.1 | 66.0 | ✓ |
| 25 | 27.0 | eol | 20.0% | 2.858 | 4.0 | 47.0 | 26.0 | 15.1 | 41.1 | 36.0 | ✓ |
| 25 | 27.0 | new-max | 20.0% | 3.108 | 1.0 | 49.0 | 45.0 | 15.1 | 60.1 | 66.0 | ✓ |
| 15 | 15 | eol | 20.0% | 2.797 | 11.0 | 46.0 | 28.0 | 15.1 | 43.1 | 37.0 | ✓ |
| 15 | 15 | new-max | 20.0% | 3.083 | 1.0 | 50.0 | 49.0 | 15.1 | 64.1 | 68.0 | ✗ |
| 15 | 17.0 | eol | 20.0% | 2.811 | 10.0 | 46.0 | 28.0 | 15.1 | 43.1 | 37.0 | ✓ |
| 15 | 17.0 | new-max | 20.0% | 3.089 | 1.0 | 50.0 | 48.0 | 15.1 | 63.1 | 67.0 | ✗ |

**Bounded-RX rule:** all targets pass at 15 and 25 °C rooms, with and without rise, EOL and new-max, BT1 full or empty, for dark RX duty up to **D = 7.5%** until 'full' is declared (zero margin at the top value).

**FW-4 choice:** uniform 10 % fails at least one target (see ✗ rows); the highest passing uniform value is 7.5%, with zero margin (not accepted, L-G). **Superseded by the split FW-4 below.**

**Double-empty start (L-E):** HVAC control ready (BT1 READY) ≤ 15.1 min; the store (and the awake screen beyond line-only dimmed mode) is unavailable until BT1 READY + the (c) time. A wake in that window runs line-only (dimmed, 'Saving power').

**Margin (L-G: zero margin not accepted):** declarations happen only at the 60 s rest cadence, so a target is met with margin only if it passes with ≥ one rest interval to spare: (a) ≤ 11 min, (b) ≤ 59 min, (c) ≤ 44 min. On the uniform grid above the (c) worst case (15 °C, new-max) is 44 / 45 / 45 / 46 min at D = 0 / 5 / 7.5 / 10 %: only D = 0 % keeps margin. **Fix by design (firmware FW-4 split): no extra dark RX below V5 (D_pre = 0, contract dark radio only), D after V5 until 'full'.** The below-V5 phase is where every charge minute counts for (a) and (c); after V5 only (b) is affected.

| Room °C | Cell °C | Life | D after V5 | (a) min | (b) min | (c) min (from BT1 READY if BT1 empty) | margins (a)/(b)/(c) s | pass with ≥ 60 s |
|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 10% | 4.0 | 44.0 | 24.0 | 480 / 960 / 1260 | ✓ |
| 25 | 25 | new-max | 10% | 1.0 | 47.0 | 40.0 | 660 / 780 / 300 | ✓ |
| 25 | 27.0 | eol | 10% | 4.0 | 44.0 | 24.0 | 480 / 960 / 1260 | ✓ |
| 25 | 27.0 | new-max | 10% | 1.0 | 47.0 | 40.0 | 660 / 780 / 300 | ✓ |
| 15 | 15 | eol | 10% | 10.0 | 43.0 | 25.0 | 120 / 1020 / 1200 | ✓ |
| 15 | 15 | new-max | 10% | 1.0 | 47.0 | 44.0 | 660 / 780 / 60 | ✓ |
| 15 | 17.0 | eol | 10% | 9.0 | 43.0 | 25.0 | 180 / 1020 / 1200 | ✓ |
| 15 | 17.0 | new-max | 10% | 1.0 | 47.0 | 43.0 | 660 / 780 / 120 | ✓ |
| 25 | 25 | eol | 20% | 4.0 | 46.0 | 24.0 | 480 / 840 / 1260 | ✓ |
| 25 | 25 | new-max | 20% | 1.0 | 49.0 | 40.0 | 660 / 660 / 300 | ✓ |
| 25 | 27.0 | eol | 20% | 4.0 | 46.0 | 24.0 | 480 / 840 / 1260 | ✓ |
| 25 | 27.0 | new-max | 20% | 1.0 | 49.0 | 40.0 | 660 / 660 / 300 | ✓ |
| 15 | 15 | eol | 20% | 10.0 | 45.0 | 25.0 | 120 / 900 / 1200 | ✓ |
| 15 | 15 | new-max | 20% | 1.0 | 50.0 | 44.0 | 660 / 600 / 60 | ✓ |
| 15 | 17.0 | eol | 20% | 9.0 | 45.0 | 25.0 | 180 / 900 / 1200 | ✓ |
| 15 | 17.0 | new-max | 20% | 1.0 | 50.0 | 43.0 | 660 / 600 / 120 | ✓ |

**FW-4 (round 6b):** **D_pre = 0 % below V5, D = 10 % from V5 to 'full'**: every target passes with ≥ 60 s margin at 15/25 °C rooms, ± rise, EOL and new-max, BT1 full or empty (BT1 first).

**Option B at 5 °C (ruling question):**

| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min | Window A charging |
|---|---|---|---|---|---|
| 5 | 0 | 5 | blocked | ∞ | blocked |
| 5 | 2 | 7 | enabled | 28.0 | blocked |
| 5 | 4 | 9 | enabled | 27.0 | blocked |
| 0 | 2 | 2 | blocked | ∞ | blocked |
| 0 | 4 | 4 | blocked | ∞ | blocked |

Window B charges only where the cell is above its worst rising edge **5.57 °C**. In a steady 5 °C room that needs ≥ 0.57 K of powered self-heating: inside the ruled 2 K minimum, but the rise is an estimate until TH2. **So Option B does not guarantee charging at 5 °C by tolerance alone; with no rise credit the 10 min Should is met on carried-over charge** (self-discharge below).

## 6. Protection numbers (F1–F4)

Architecture (round 6): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = firmware DISCH, RILIM 825 Ω, FLT → 74HC165) → TPS63802 VIN (MODE = GND); BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO) → FET2 (CO, NTC/firmware override) → EB− = GND. **BST2 fitted (round 6b):** TLV3012B on R3 → Q_K on FET1's gate (R_DO 2.2 kΩ from DO). Every element is a catalogue part.

Port ILIM at 825 Ω: **1.09–1.81 A** (eq. 1 nominal 1.45 A, ±25 % band from the 1.15 kΩ row) [C/E; TI-4].

### 6a. Charge side (F1): bounds by state

Charge sources: only V_BR (U90 TPS2553 from VBUCK, I_OS ≤ 0.459 A; BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1]). Any source-limited current into the cell ≤ VBUCK max × I_OS max / 2.2 V = **0.73 A** (η = 1 bound) < charge-OC min 1.107 A, so a charger fault is stopped by VCU, not by the charge-OC trip, in every state. Interrupted pulses cannot reset tCU above VCU: once the OCV is above VCU the terminal is above it between pulses too, so the timer runs; the OCV bound is VCU max + R1·I_OPE + I·tCU max/C(EOL) = **3.785 V**. Peak terminal ≤ V_PRE max 3.921 V (no source above it), < 4.35 V surge [S].

| State | Path | Current bound A | Charge / duration bound | OCV bound V | Peak terminal V | Independent stops |
|---|---|---|---|---|---|---|
| Normal (CO, DO on) | BQ25173 CC/CV | 0.192 | to float | 3.411 | 3.411 | BQ25173 CV; IC VCU; FW /CE |
| Charger fault (pass short / ISET open), CO on | V_PRE → cell | 0.73 | ≤ tCU max 2 s above VCU | 3.785 | 3.921 | IC VCU (CO off); NTC/FW override on CO |
| Depleted (IC in OD, DO off; charge-OC not monitored) | FET1 body diode | 0.192 normal / 0.73 fault | until VDL release; body diode ≤ 153 mW normal, ≤ 0.59 W fault [E; TI-2] | VDL max 2.455 then as above | 3.921 | FW_CHG_OK low (cell < 2.2 V or OD with no charge rise) holds CO off; NTC |
| Reverse feed (TPS63802 back from V_BR) | VOUT → port | 0 in PFM (MODE = GND, SLVSEU9D) | port RCB: VOUT > VIN + 44 mV → off in 3 µs; ≤ 2.7 µC per event | unchanged | VBR max 3.066 | MODE strap (hard), port RCB (hard), IC VCU |
| Power loss | V_BR caps | C_VBR 65 µF × ≤ 1 V | ≤ 65 µC → 0.14 µV | unchanged | — | none needed |
| Cold/hot (any state) | CO held off | 0 | — | — | — | NTC window B, hardwired; FW_CHG_OK |

**FW_CHG_OK** (round 6): a firmware GPIO wired-AND with NTC_OK at the CO-override gate (open-drain, pull-down at the GPIO: reset/high-Z = blocked). It gives a firmware stop in the OD state, where the IC's charge-OC is not active, independent of the BQ25173 /CE.

### 6b. Discharge side and sensing (F2)

- Normal maximum store current: ACT, 300 cd/m², η 0.80, 2.50 V terminal less 0.3 V path: 0.347 + burst 0.554 = **0.901 A**. Port ILIM min 1.088 A (+21%); discharge-OC min 1.107 A (+23%).
- Sensing: two ADS7953 channels, **CELL+_S** (Kelvin at the cell + tab, ahead of the fuse) and **CELL−_S** (Kelvin at the cell − tab, new CH11), each through an offset divider referenced to REF3125 so −4…+1 V wrt GND is in range. Cell V = difference: correct whether DO is on or off (cell− floats when DO is open). ADC_TOL 0.77%. V_M = CELL−_S shows the IC state (table below).
- Timing: ≥ 1 kHz sampling with a min-hold per 200 ms window; firmware acts (port OFF, DISCH low) ≤ 210 ms after the crossing; OCV fall in that time ≤ 0.40 mV (I max, C EOL); rebound after the load stops ≤ I × ESR (≤ 0.40 V at 0 °C EOL) and is ignored: the cut-off state latches and restart needs V5 declared.

| IC state | DO / CO | CELL−_S wrt GND | Firmware reads it as | Release |
|---|---|---|---|---|
| Normal | on / on | 0 to −84 mV | normal | — |
| Overcharge (VCU) | on / off | +V_F body (FET2) when discharging, else ≈ 0 | overcharge: /CE high, FW_CHG_OK low | VCL, or discharge |
| Discharge OC (VDIOV1/VSHORT) | off / on | between −V_cell and 0, set by load vs RVMS | OC: port OFF at once | load gone: VM ≤ VRIOV (0.77–0.83 × VDD) |
| Overdischarge (VDL, power-down) | off / on | ≈ −V_cell (VM pulled to VDD) | UV: port OFF, latched | charger connected (VM < 0) at ≥ VDL |
| OD + charging | off / on | ≈ −0.8 V (body diode) | UV-charging | VDL |

**Guarded restart:** OC → firmware turns the port OFF; residual pack load ≤ 3.8 µA × (RVMS max + R2) = 78 mV < 0.77 × VDD → IC releases. Port stays OFF until a rest reading confirms the cell and V5 is declared. **FW-OC2:** a second OC/FLT event inside one charge cycle latches 'store service' in NVS (port OFF, FW_CHG_OK low, /CE high) until service: no recharge after a persistent fault. UV → restart only with the charger running (IC needs VM < 0) and only after V5.

**Fault-path excursion (firmware failed):** OCV just above VDL min when the load steps on; the IC opens DO ≤ tDL max 128 ms (≤ tDIOV1 max 128 ms if OC):

| Load | Cell | ESR Ω | Terminal min V | vs 2.2 V | VDD ≥ 1.5 V? |
|---|---|---|---|---|---|
| normal max | EOL 25 °C | 0.140 | 2.214 | +0.014 | yes |
| normal max | EOL 15 °C | 0.222 | 2.140 | -0.060 | yes |
| normal max | EOL 5 °C | 0.352 | 2.023 | -0.177 | yes |
| normal max | EOL 0 °C | 0.443 | 1.941 | -0.259 | yes |
| sub-trip ≤ OC max 1.320 A | EOL 25 °C | 0.140 | 2.155 | -0.045 | yes |
| sub-trip ≤ OC max 1.320 A | EOL 15 °C | 0.222 | 2.047 | -0.153 | yes |
| sub-trip ≤ OC max 1.320 A | EOL 5 °C | 0.352 | 1.876 | -0.324 | yes |
| sub-trip ≤ OC max 1.320 A | EOL 0 °C | 0.443 | 1.756 | -0.444 | yes |
| port-limited ≤ ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.086 | -0.114 | yes |
| port-limited ≤ ILIM max 1.81 A | EOL 15 °C | 0.222 | 1.938 | -0.262 | yes |
| port-limited ≤ ILIM max 1.81 A | EOL 5 °C | 0.352 | 1.702 | -0.498 | yes |
| port-limited ≤ ILIM max 1.81 A | EOL 0 °C | 0.443 | 1.537 | -0.663 | yes |

OCV stays ≥ VDL min − I·t/C ≈ 2.340 V. Sub-100 ms loaded excursions below 2.2 V are Eaton question **E-8**.

### 6c. Fault paths, clearing and containment (F3, F4)

**(1) Downstream of the port (TPS63802, V_BR side, any converter failure):** U_P limits to 1.09–1.81 A in tLIM 5 µs [S]. The IC's VDD stays ≥ VDL min − ILIM max × ESR(0 °C EOL) = 1.537 V ≥ 1.5 V ✓ (the reason for RILIM 825 Ω instead of 610 Ω, whose 2.46 A gives 1.25 V). Above OC max 1.32 A the IC opens DO in ≤ 128 ms; at 1.09–1.32 A (overlap) the port heats to TSD 170 °C, asserts FLT (10 µs) and firmware turns it OFF (FW-OC2 counts it). Firmware dead: the port cycles on TSD (20 K hysteresis), average port dissipation ≤ (TSD − 45 °C)/RθJA = 1.19 W [C], fault power ≤ V × ILIM max = 6.2 W peak, until the IC UV trip; total energy ≤ the cell's float→VDL energy 3.1 kJ (C max). Fuse: 1.81² A² × 128 ms = 0.42 A²s ≪ 5.89 A²s melt; ILIM max/In = 1.13 → the fuse is not the clearing element here (by design).

**(2) Pack region (PACK+ net to GND before the port: port VIN, BQ25173 OUT, sense dividers):** sensed by R3, cleared by the IC's VSHORT in ≤ tSHORT max 560 µs + gate 501 µs if its VDD holds (R1·C1 τ ≥ 0.69 ms). Loop outside the cell min 84 mΩ.

| Cell state | V0 | ESR Ω | I A | Terminal V | VDD at tSHORT max | IC clears? | BST2 interrupts (worst trip, [E] tPD)? | I²t if IC clears (≤ 1.06 ms) A²s | Fuse class if IC and BST2 fail | Cell rating |
|---|---|---|---|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | 0.035 | 28.8 | 2.40 | 2.85 | yes | **yes**, 22.4 µs | 0.88 | ≤ 100 ms (≥ 10 In) | Isc 54.3 A |
| new, ESR min [E] | 2.500 | 0.035 | 21.1 | 1.76 | 2.09 | yes | **yes**, 22.4 µs | 0.47 | ≤ 100 ms (≥ 10 In) | 28 A 3 s |
| new, ESR min [E] | 2.340 | 0.035 | 19.7 | 1.65 | 1.96 | yes | **yes**, 22.4 µs | 0.41 | ≤ 100 ms (≥ 10 In) | 28 A 3 s |
| new, ESR max | 3.411 | 0.070 | 22.2 | 1.86 | 2.55 | yes | **yes**, 22.4 µs | 0.52 | ≤ 100 ms (≥ 10 In) | 28 A 3 s |
| new, ESR max | 2.500 | 0.070 | 16.3 | 1.36 | 1.87 | yes | **yes**, 22.5 µs | 0.28 | ≤ 100 ms (≥ 10 In) | 28 A 3 s |
| new, ESR max | 2.340 | 0.070 | 15.2 | 1.27 | 1.75 | yes | **yes**, 22.5 µs | 0.25 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 25 °C | 3.411 | 0.140 | 15.3 | 1.27 | 2.23 | yes | **yes**, 22.5 µs | 0.25 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 25 °C | 2.500 | 0.140 | 11.2 | 0.93 | 1.63 | yes | **yes**, 22.6 µs | 0.13 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 25 °C | 2.340 | 0.140 | 10.5 | 0.87 | 1.53 | yes | **yes**, 22.6 µs | 0.12 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 15 °C | 3.411 | 0.222 | 11.2 | 0.93 | 2.04 | yes | **yes**, 22.6 µs | 0.13 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 15 °C | 2.500 | 0.222 | 8.2 | 0.68 | 1.49 | no | **yes**, 22.7 µs | 0.07 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 15 °C | 2.340 | 0.222 | 7.7 | 0.64 | 1.40 | no | **yes**, 22.8 µs | 0.06 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 5 °C | 3.411 | 0.352 | 7.8 | 0.65 | 1.88 | yes | **yes**, 22.8 µs | 0.07 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 5 °C | 2.500 | 0.352 | 5.7 | 0.48 | 1.38 | no | **yes**, 23.0 µs | 0.04 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 5 °C | 2.340 | 0.352 | 5.4 | 0.45 | 1.29 | no | **yes**, 23.1 µs | 0.03 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 0 °C | 3.411 | 0.443 | 6.5 | 0.54 | 1.82 | yes | **yes**, 22.9 µs | 0.04 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 0 °C | 2.500 | 0.443 | 4.8 | 0.40 | 1.33 | no | **yes**, 23.3 µs | 0.02 | ≤ 120 s (≥ 2 In) | 28 A 3 s |
| EOL 0 °C | 2.340 | 0.443 | 4.4 | 0.37 | 1.25 | no | **yes**, 23.5 µs | 0.02 | ≤ 120 s (≥ 2 In) | 28 A 3 s |

**IC boundary (info):** at V0 = VDL min the IC alone clears a bolted pack-region short down to a cell at **23 °C (EOL)** and 8 °C (new, ESR max). Below that its VDD collapses before tSHORT; **BST2 (below) covers every row.** Construction rules stay (C-6: only ≥ 1 kΩ-series elements bridge PACK+ or cell+ to the cell−/R3 island; ≥ 0.5 mm spacing, solder-mask dam; pack-region capacitors as series pairs). The fuse is now the third element in the pack region. Breaking capacity: ≤ 116 A (VCU max / R3 min, every other R = 0) < 200 A UL [S].

### 6c-2. Backup short trip BST2 (L-F prompt clearing; L-D refit)

Choice: refit the backup short trip, redesigned on standard parts, rather than a charger-output switch: a switch on the BQ25173 output cannot reach die shorts at U_P VIN or the sense dividers (they sit on PACK+), BST2 sees every pack-region current because all of it returns through R3.

Circuit: TI **TLV3012B** (push-pull comparator with integrated 1.242 V reference) between **V_B** and **VSS** (cell−). V_B = cell+ Kelvin (ahead of the fuse) → R_BS 10 kΩ → D_B RB751S40 → C_B 10 µF. IN+ = VINI (R3, FET side, Kelvin) through 1 kΩ / 1 nF; IN− = REF through 1.37 MΩ / 100 kΩ (1 %). OUT → D_S RB751S40 → C_S 4.7 nF ‖ R_S 22 MΩ → **Q_K DMN2041L-7** gate; Q_K drain on FET1's gate, source VSS. **R_DO 2.2 kΩ** between the IC's DO pin and FET1's gate lets Q_K override DO. Powered from the cell, not from PACK+ or the IC's VDD filter, so a pack-region short does not take its supply.

| Item | Value | Basis |
|---|---|---|
| Rising trip on R3 (REF band, 1 % divider, VOS ±9 mV, + hys/2 ≤ 4 mV) | 72.7 / 84.5 / 100.3 mV | [S SBOS300C 6.8–6.9 / C] |
| Trip current (R3 32.6–33.4 mΩ) | 2.17–3.08 A | [C] |
| Largest legitimate R3 voltage: port ILIM max × R3 max | 60.6 mV → **12.1 mV** below the lowest trip (no nuisance trip) | [C] |
| Charge current | VINI negative: never trips | [C] |
| Supply V_B at the lowest DO-on cell (VDL min, D_B Vf max, IQ × R_BS) | ≥ 1.93 V ≥ 1.65 V min | [S/C] |
| Supply droop during a pulse (C_B 10 µF, IQ + C_S charge 6.4 nC) | ≤ 0.65 mV | [C] |
| Response (input RC + tPD 20 µs [E, TI-5] + C_S/Q_K charge at 5 mA + FET1 gate 1 µs), worst row | ≤ **23.5 µs** | [C/E] |
| Hiccup off-time (C_S 4.7 nF × R_S 22 MΩ, from V_B − Vf down to Q_K VGS(th)) | 30–182 ms | [C] |
| Duty in a persistent short (worst) | ≤ 7.9e-04 | [C] |
| Average cell drain in a persistent pack-region short (≤ 28.8 A peak row) | ≤ 23 mA | [C] |
| Average power drawn from the cell in a persistent pack-region short (worst row, all of it: FET pair, fuse, copper and the fault site) | ≤ V·I·duty = 77 mW; time to the IC's VDL power-down of order 11 h (C max, full cell, at that drain; longer as the current falls) [E] | [C/E] |
| Fuse I²t per pulse / per second (worst row) | 0.019 A²s / 0.65 A²s·s⁻¹; ≪ 5.89 A²s melt, no cumulative opening at 0.02 A avg ≪ In | [C/S] |
| FET pair pulse | ≤ 29 A × 23 µs vs ISM 52 A [S] | [C] |
| R_DO effect on the IC's own turn-off | gate discharge 10.9 nC via ≤ 32.2 kΩ: ≤ 501 µs (was 467 µs); negligible vs tSHORT/tDL | [C] |
| DO current while Q_K holds the gate low | ≤ 0.73 mA for ≤ 182 ms per event (cell side) | [C] |
| Standing draw (cell side) | IQ 3.1 µA (25 °C) + REF divider 0.84 µA = 3.94 µA | [S/C] |

**End state in a persistent pack-region short:** BST2 hiccups (each pulse ≤ the response above). The OCV falls at the average drain; when it reaches VDL the IC opens DO for good (power-down; release needs a charger driving VM < 0, impossible with PACK+ shorted). Firmware sees the store voltage fall with no load and the hiccup on CELL−_S, and latches FW-OC2 'store service' (port OFF, /CE high, FW_CHG_OK low). **Downstream hard short:** an edge faster than U_P's tLIM (≤ 5 µs) can trip BST2 once; after the off-time U_P is in limit (≤ ILIM max, below the trip) or TSD-cycling with soft start, so it settles to the designed port behaviour of (1). Why no latch: a latch in the cell domain has no release short of removing the cell, which would make one downstream edge a service event.

**(3) Bypass (current that does not pass R3):** populated elements that bridge cell+ to the cell− island are only BST2's supply (R_BS 10 kΩ in series: ≤ 0.4 mA if C_B or the comparator shorts) and the 1 kΩ-series sense inputs (C-6). The remaining paths are the cell's own tabs (Eaton construction; Isc 54.3 A rated [S]) and a **foreign object or insulation failure from PACK+/cell+ to the cell−/R3 island**, which neither the IC nor BST2 sees; the fuse clears it: I = V/(ESR + fuse + copper) ≥ 3.7 A at 0 °C EOL = 2.3 In → ≤ 120 s, ≤ 2.6 W outside the cell. Prevented by construction: strip ≥ 2 mm, Kapton under the cell, cell− island fenced (C-7). **Residual flagged to the lead (L-I).**

**(4) Failed switch (double faults):**

| First failure | Second | Stopped by | Bound |
|---|---|---|---|
| FET1 short (DO cannot open) | downstream fault | port ILIM + TSD/FLT → firmware | ≤ 1.81 A, ≤ 1.19 W avg in U_P |
| FET1 short | pack-region short | fuse (BST2 and the IC both act on FET1 only) | class above |
| IC VDD collapse (cold pack-region short) | — | BST2 (cell-powered) | ≤ 23 µs per pulse |
| BST2 dead (no trip) | pack-region short | IC where its VDD holds (≥ 23 °C EOL), else fuse | class above |
| Q_K short (FET1 held off) | — | store lost (safe); firmware sees DO-off state with the IC normal → 'store service' | — |
| U_P short (no limit) | downstream fault | IC VDIOV1/VSHORT (VDD holds: fault is behind the converter's own limit or R ≥ path) | as round 5 |
| U_P open / stuck off | — | store lost (safe) | FLT/firmware reports |
| FET2 short | charger fault | IC cannot stop charge; V_PRE max 3.921 V < 4.35 V surge; FW_CHG_OK cannot act (CO) → /CE + TPS61023 EN | ≤ 3.921 V |
| IC dead | any | port ILIM (discharge), BQ25173 CV + FW (charge), fuse | as above |

**Pulse / thermal stress:** FET pair in a pack-region short: ≤ 32 A for ≤ 1.06 ms vs ISM 52 A [S] (pulse-width basis is TI-2). U_P in limit: designed behaviour (TSD) [S]. Fuse I²t in an IC-cleared short ≤ 1.08 A²s < 5.89 A²s (no nuisance opening) [C].

### 6d. Storage, unpowered (F3 / storage)

Cell leakage bound 70 µA [S, 72 h value used as a bound]; board 14.1 µA above VDL (IC 5 + BQ25173 IQ_OUT 0.8 + U_P ISD 0.4 (25 °C; unpowered storage ≤ 25 °C room) + TPS63802 ISD 0.6 [S] + sense dividers 3.4 [E] + BST2 3.94 [S/C]); 6.6 µA after a UV trip.

| Start | → VDL min (IC opens DO) days, new C min | EOL | then → 2.2 V days, new C min | EOL |
|---|---|---|---|---|
| float min 3.330 V | 93 | 65 | +14 | +10 |
| ship at 3.0 V 3.000 V | 62 | 43 | +14 | +10 |
| firmware cut-off 2.500 V | 15 | 10 | +14 | +10 |

Below 2.2 V: firmware FW-LOW refuses charge and flags 'store service' (Eaton E-7b: may a cell that self-discharged below 2.2 V be recharged, at what current?). Below the IC's 0 V inhibit (0.7–1.7 V) hardware refuses too.

## 7. Rev 10 VA inputs (F5 handoff; owner: H-VA-FAULT agent)

Baseline rev 9 @ 0253714: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA (limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. Inputs, not a pass/fail call.

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (owner nets out U94) | +54 µF nominal, +65 µF max | [E] |
| V2-min | U90 enable: extra charge time at I_OS min, V_BR to VBUCK max, C max | +0.63 ms | [C] |
| V2-nom | U90 enable: extra charge time at I_OS nom, V_BR to VBUCK max, C max | +0.56 ms | [C] |
| V2-max | U90 enable: extra charge time at I_OS max, V_BR to VBUCK max, C max | +0.50 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2685 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2953 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta vs the S5 baseline charger (135–165 mA direct on V_BR) | +130 mA max | [C] |
| V6 | Charger sequencing | TPS61023 EN and BQ25173 /CE never overlap WIN or the U90 inrush (firmware + /CE pull-up to V_BR: disabled until firmware runs); V_PRE capacitor charge ≈ 83 µC per enable [E] | design |
| V7 | Always-on 3V3 load added (REST side) | **1.10 mW** (0.333 mA); round 4 had INA186, REF35, 4 × TLV704x, latch (≈ 0.40 mW more): **delta vs round 4 negative** | TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max 0.006 mW [S SLVSE13J]; NTC divider, worst at 70 C (10 k + NTC) 0.928 mW [C]; NTC threshold string 200 k 0.054 mW [E design]; NTC_OK pull-up 100 k (worst: output low, out of window) 0.109 mW [E design] |
| V7b | V_BR pull-ups (behind U90) | 0.120 mW max | BLOCK pull-up 1 M to V_BR (pulled low by Q_INV when in window) 0.011 mW [E design]; BQ25173 /CE pull-up 100 k to V_BR (GPIO low = charge enabled) 0.109 mW [E design] |
| V8 | Cell-side draw (not line) | 14.1 µA; 6.6 µA after a UV trip | [S/E] |
| V9 | Store thresholds | V_RES 2.57 V, V_END 2.519 V set (firmware, burst-min); IC VDL 2.340–2.455 V backstop; STORE_OK = firmware state (no hardware V_OK) | [C] |
| V10 | U94 TPS61021A → TPS63802 (buck-boost, VIN 1.3–5.5 V) directly on cell+ (no LM66100) | input range | [S SLVSEU9D] |
| V11 | Store debit per TPS63802 enable (max-based) | ½ × COUT max (44 µF × 1.2) × V_BR max² = 0.25 mJ + IQ × t_on (11 µA typ; no max published [U]) — replaces the round-4 '≤ 20 mJ' derived from a minimum | [C/S] |
| V12 | Backfeed into the cell | **blocked in hardware, bounded by the IC:** TPS63802 MODE = GND (PFM, no negative inductor current) + U_P reverse-current block (VOUT > VIN + 44 mV, 3 µs); IC VCU bound OCV ≤ 3.785 V behind both | [S/C] |
| V13 | Discharge port U_P TPS22950CDDCR between PACK+ and TPS63802 VIN, RILIM 825 Ω 1 %, ON = DISCH GPIO | ILIM 1.09–1.81 A; IQ 60 µA while ON (store side, not line); RON ≤ 76 mΩ at 2.5 V | [S/C] |
| V14 | ADC CH11 = CELL−_S (cell − tab, offset divider to REF3125); CELL+_S Kelvin moves ahead of the fuse | was v2-reserved | design |
| V15 | 74HC165 spare bit = U_P FLT (open-drain, 100 k pull-up to 3V3: 0.109 mW only while asserted) | delta request | design |
| V16 | FW_CHG_OK GPIO (open-drain wired-AND with NTC_OK; default blocked) | one GPIO | design |
| V17 | BST2 fitted (TLV3012B, R_BS 10 k, D_B, C_B 10 µF, D_S, C_S 4.7 nF, R_S 22 M, Q_K DMN2041L-7, R_DO 2.2 k, 1 k/1 nF, 1.37 M/100 k) | cell-side only: +3.94 µA standing (in V8); no line, 3V3 or V_BR effect | design |
| V18 | Line budget, first second, H-VA-FAULT | **no change from round 6 / round 5**: BST2 is cell-powered and the BT1-first sequence (L-E) only reorders charging inside the existing dark-charge allowance (BT1 at its own 50 mA, store charger held); V1–V7 unchanged | [C] |

## 8. Exact-MPN availability, executable quantities

From store_prices.json (fetched 2026-12-14T23:05:56+00:00 UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of exact-MPN stock at authorised distributors, one figure per distributor (largest; Onlinecomponents.com counted as Master Electronics; Verical is Arrow's marketplace and may overlap Arrow). 'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.

| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |
|---|---|---|---|---|---|---|
| HS1625-3R8227-R | 41 | Newark 2, TME 6, Mouser 33 | MOQ 1296, 27 Weeks, 5 Days; MOQ 1296 | $12.46 (Newark) | $11.32 (Mouser) | **no** |
| HS1225-3R8127-R | 24 | Newark 19, Master 5 | MOQ 1200; MOQ 100 | $21.81 (Newark) | $15.81 (Newark) | **no** |
| HSL1625-3R8227-R | 450 | Future 150, Verical 150, Master 150 | — | **no** | $10.00 (Master) | $6.99 (Future) |
| HSL1225-3R8127-R | 0 | — | MOQ 1200; MOQ 600 | **no** | **no** | **no** |
| HSH1630-3R8457-R | 520 | Newark 480, TTI 40 | MOQ 960, 27 Weeks, 5 Days; MOQ 960 | $13.37 (Newark) | $8.89 (Newark) | $8.88 (Newark) |
| HSH1235-3R8307-R | 50 | TTI 50 | MOQ 1200; MOQ 300 | **no** | **no** | **no** |
| HSH1840-3R8857-R | 414 | TTI 40, Mouser 374 | MOQ 480; MOQ 120 | $26.32 (Mouser) | $17.68 (Mouser) | $17.67 (Mouser) |
| VEL13353R8257G | 5 | Newark 5 | — | $5.03 (Newark) | **no** | **no** |
| LIC1840RS3R8107 | 20 | Verical 20 | — | **no** | $31.29 (Verical) | **no** |
| LIC1840RH3R8107 | 0 | — | — | **no** | **no** | **no** |
| HV1840-2R7606-R | 37998 | Newark 215, TME 34, Richardson 120, Master 19354, Verical 18005, Arrow 270 | — | $6.39 (Newark) | $5.03 (TME) | $4.31 (Newark) |
| TPS63802DLAR | 21984 | Mouser 9654, DigiKey 12330 | — | $3.40 (DigiKey) | $2.55 (DigiKey) | $2.10 (DigiKey) |
| TPS61023DRLR | 25017 | Maritex 2670, Arrow 34, Verical 34, Mouser 19104, DigiKey 3175 | — | $0.38 (Maritex) | $0.28 (Maritex) | $0.19 (Maritex) |
| BQ25173DSGR | 0 | — | — | **no** | **no** | **no** |
| TPS3840PL26DBVR | 1654 | Mouser 1654 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840DL26DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| TPS3840PH26DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| TPS3840PL34DBVR | 1387 | Mouser 1387 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840PL33DBVR | 2279 | Mouser 1008, DigiKey 1271 | — | $0.93 (DigiKey) | $0.67 (DigiKey) | $0.53 (DigiKey) |
| TLV7042DDFR | 18142 | Mouser 12081, DigiKey 6061 | MOQ 3000 | $1.86 (DigiKey) | $1.36 (DigiKey) | $1.11 (DigiKey) |
| TLV7041DBVR | 9740 | Arrow 2360, Verical 2360, Mouser 130, DigiKey 4890 | — | $0.67 (Arrow) | $0.41 (Verical) | $0.36 (Verical) |
| REF35250QDBVR | 2 | Maritex 2 | — | $3.27 (Maritex) | **no** | **no** |
| REF3325AIDBZR | 92 | Mouser 92 | — | $2.54 (Mouser) | $1.89 (Mouser) | **no** |
| DMG2305UX-7 | 123247 | Newark 24247, Future 72000, Arrow 27000 | MOQ 3000, 40 Weeks, 0 Days; MOQ 3000 | $0.08 (Arrow) | $0.08 (Arrow) | $0.08 (Arrow) |
| TPS22918DBVR | 17994 | Verical 1727, Arrow 1727, Mouser 14540 | — | $0.50 (Arrow) | $0.35 (Arrow) | $0.24 (Verical) |
| PMV27UPEAR | 0 | — | — | **no** | **no** | **no** |
| TPS22917DBVR | 0 | — | — | **no** | **no** | **no** |
| SF-1206F150-2 | 21906 | Avnet 5000, Newark 5000, Mouser 11906 | — | $0.57 (Newark) | $0.54 (Avnet) | $0.34 (Newark) |
| NXFT15XH103FA2B050 | 0 | — | — | **no** | **no** | **no** |
| B57861S0103F040 | 253741 | Avnet 541, Arrow 119336, Verical 103831, TME 4088, Newark 25945 | — | $1.40 (TME) | $0.92 (TME) | $0.76 (TME) |
| VEL10303R8107G | 0 | — | — | **no** | **no** | **no** |
| LM66100DCKR | 48442 | Maritex 17842, Mouser 30600 | — | $0.42 (Mouser) | $0.29 (Mouser) | $0.22 (Mouser) |
| DMP1022UFDF-7 | 847 | Mouser 847 | — | $1.03 (Mouser) | $0.51 (Mouser) | $0.45 (Mouser) |
| 3403.0171.11 | 7314 | Sager 1600, Arrow 2600, TME 3114 | MOQ 100 | $0.74 (Sager) | $0.65 (TME) | $0.57 (TME) |
| 3403.0171.24 | 223880 | Sager 6000, TME 5319, Newark 210500, Mouser 2061 | — | $0.74 (Sager) | $0.74 (Sager) | $0.70 (TME) |
| INA186A3IDDFR | 7847 | Mouser 2887, DigiKey 4960 | — | $1.20 (DigiKey) | $0.87 (DigiKey) | $0.70 (DigiKey) |
| TPS3840PL25DBVR | 25689 | Mouser 21379, DigiKey 4310 | — | $0.82 (DigiKey) | $0.58 (DigiKey) | $0.46 (DigiKey) |
| TPS3840PL24DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| SN74LVC1G74DCUR | 2358 | Arrow 1179, Verical 1179 | — | $0.50 (Arrow) | $0.30 (Verical) | $0.26 (Verical) |
| GPVOUS-0.040-01-0816 | 540 | Sager 16, Mouser 372, DigiKey 152 | — | $25.57 (DigiKey) | $24.40 (Mouser) | $20.16 (Mouser) |
| TFLEX-340 | 0 | — | — | **no** | **no** | **no** |
| S-82A1ABT-I6T1U | 87 | Verical 87 | MOQ 1250 | **no** | **no** | **no** |
| CSD83325L | 365325 | Rochester 361750, Mouser 3575 | — | $1.01 (Mouser) | $0.46 (Mouser) | $0.24 (Rochester) |
| WSL2512R0330FEA | 83514 | Avnet 12000, Newark 3166, Future 62000, Arrow 348, Verical 6000 | — | $0.34 (Verical) | $0.34 (Verical) | $0.34 (Verical) |
| 3403.0168.11 | 4766 | Newark 1300, TME 692, Maritex 2000, Mouser 774 | MOQ 500, 13 Weeks, 5 Days; MOQ 500 | $0.91 (Maritex) | $0.91 (Maritex) | $0.57 (Maritex) |
| 3403.0168.24 | 7192 | Sager 4000, Master 1320, TME 1872 | — | $0.74 (Sager) | $0.74 (Sager) | $0.49 (Master) |
| DMN2041L-7 | 3523 | Avnet 3000, Arrow 107, Mouser 416 | — | $0.04 (Avnet) | $0.04 (Avnet) | $0.04 (Arrow) |
| TLV7031DBVR | 6417 | Arrow 37, Verical 37, DigiKey 6343 | — | $0.66 (Arrow) | $0.41 (Verical) | $0.66 (DigiKey) |
| RB751S40T1G | 56086 | Master 56000, Mouser 86 | — | $0.04 (Master) | $0.04 (Master) | $0.04 (Master) |
| TPS22950CDDCR | 19049 | Mouser 10575, DigiKey 8474 | — | $0.98 (DigiKey) | $0.70 (DigiKey) | $0.56 (DigiKey) |
| TPS22950LYBHR | 0 | — | — | **no** | **no** | **no** |

