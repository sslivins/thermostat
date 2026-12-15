`store_upsize.py` round 7, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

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

**FW-5 (round 7, store side only):** BT1 is outside the store permits (lead ruling; #10 rev 7 R7-1): it may charge at any time under its own charger and protection, and nothing on the store side inhibits it. The store side instead withholds its own discharge: DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY, so a full BT1 recharge (ACT+H) is not drawn from the store; that session runs line-only (dimmed, 'Saving power') until READY. A BT1 top-off inside the READY band (2.338 → 2.420 V) can still run during a session and is debited from the Must (§2). ACT+H is the FW-5-failure case.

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

Firmware (FW-LOW). Cell sense error (round 7, F2): reading ∈ [v(1 − 0.45%) − 7.5 mV, v(1 + 0.45%) + 7.5 mV] [S/E, §6b]. A 'reading ≤ set' test fires at a true value in [stop_lo, stop_hi] = [(set − abs)/(1 + rel), (set + abs)/(1 − rel)].

- **V_END** (end of the degraded reserve), evaluated on the **predicted burst minimum** (steady reading − I_BURST_MAX × (ESR(EOL, NTC T) + path max), so the next TX burst is covered before it happens): set = ceil_mV((2.500 + 1 mV drift in the 210 ms response)(1 + rel) + abs) = **2.520 V** → true burst-min terminal ≥ 2.5002 V (≥ 2.500 V ✓ ), ≤ 2.539 V. The IC (VDL max 2.455 V) never pre-empts firmware: margin 45 mV. UVK (§6c-2) falls at 2.256–2.368 V, releases ≤ 2.378 V: 122 mV below the lowest legitimate terminal, so it never acts in normal service.
- **V_RES** (end of the counted session) set **2.57 V**: the lowest 10 mV step whose reserve (lowest V_RES stop → latest V_END stop, 40 cd/m², EOL, cells 25, 15, 5 °C without rise credit) is ≥ 60 s and ≥ 0.779 J.
- **NTC window B (selected; Eaton E-3 cold-charge limit taken conservatively as can ≥ 0 °C, checked on the bench, no supplier answer needed):** can ≥ 0 °C + offset 1 K + lag 2 K = 3 °C; nominal cold **4.3 °C**, edges 3.01–5.57 °C (T rising 3.44–5.57); hot nominal **50.2 °C**, edges 48.53–51.94 °C [C]. Window A (can ≥ 5 °C) for comparison: nominal 9.3 °C, edges 8.09–10.49 °C.
- NTC divider worst 3V3 draw at 70 °C 0.93 mW [C].

## 3. Runtime at EOL (F4 margin ruling)

EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min terminal), ACT at 1.232 W, η 0.85, 300 cd/m², path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no rise credit** (cell = room). Rise column: cell = room + 2 K (information until TH2).

| Store, float | Room °C | C F (EOL) | ESR Ω | **min, no rise** | margin s | reserve s | min, +2 K | 400 cd/m² min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η | ACT+H min (FW-5 failed) | path R mΩ at V_RES |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.37 V (candidate) | 25 | 476 | 0.140 | **19.7** ✓ | +284 | 209 | 19.7 | 14.1 | 18.4 | 21.1 | 21.9 | 0.679 | 18.8 | 344 |
| HSH1840 @3.37 V (candidate) | 15 | 428 | 0.222 | **16.1** ✓ | +68 | 188 | 16.9 | 11.3 | 14.9 | 17.4 | 18.0 | 0.804 | 15.3 | 344 |
| HSH1840 @3.37 V (candidate) | 5 | 381 | 0.352 | **12.1** ✓ | +127 | 168 | 13.0 | 8.2 | 11.0 | 13.2 | 13.6 | 0.982 | 11.4 | 344 |
| HSH1840 @3.37 V (candidate) | 0 | 357 | 0.443 | **9.9** | -304 | 157 | 10.8 | 6.4 | 8.9 | 10.9 | 11.3 | 1.000 | 9.3 | 344 |
| HSH1840 @3.35 V (round 5) | 25 | 476 | 0.140 | **19.0** ✓ | +242 | 209 | 19.0 | 13.6 | 17.7 | 20.4 | 21.1 | 0.699 | 18.1 | 344 |
| HSH1840 @3.35 V (round 5) | 15 | 428 | 0.222 | **15.5** ✗ | +31 | 188 | 16.2 | 10.8 | 14.3 | 16.7 | 17.3 | 0.828 | 14.7 | 344 |
| HSH1840 @3.35 V (round 5) | 5 | 381 | 0.352 | **11.6** ✓ | +94 | 168 | 12.4 | 7.8 | 10.5 | 12.6 | 13.0 | 1.000 | 10.9 | 344 |
| HSH1840 @3.35 V (round 5) | 0 | 357 | 0.443 | **9.4** | -335 | 157 | 10.3 | 6.1 | 8.4 | 10.4 | 10.7 | 1.000 | 8.8 | 344 |
| HSH1840 @3.40 V | 25 | 476 | 0.140 | **20.8** ✓ | +347 | 209 | 20.8 | 14.9 | 19.3 | 22.2 | 23.1 | 0.650 | 19.8 | 344 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | **17.1** ✓ | +125 | 188 | 17.9 | 12.0 | 15.8 | 18.4 | 19.0 | 0.770 | 16.2 | 344 |
| HSH1840 @3.40 V | 5 | 381 | 0.352 | **12.9** ✓ | +177 | 168 | 13.8 | 8.8 | 11.8 | 14.1 | 14.6 | 0.940 | 12.2 | 344 |
| HSH1840 @3.40 V | 0 | 357 | 0.443 | **10.7** | -258 | 157 | 11.6 | 7.0 | 9.6 | 11.8 | 12.1 | 1.000 | 10.1 | 344 |

Must: ≥ 15 min **+ 60 s** at a 15–25 °C room (✓/✗). Should: ≥ 10 min at a 5 °C room (margin column vs 600 s). 0 °C is information. Above 25 °C the cell model is flat.

**Candidate at the Must corner (15 °C room, EOL, no rise credit):** ACT **16.1 min (+68 s)**; with +2 K 16.9 min (+113 s); η 0.80 14.9 min (-6 s); 400 cd/m² 11.3 min; ACT+H (FW-5 failed) 15.3 min (+19 s).

**BT1 top-off during a session (round 7; BT1 outside the permits):** at most one READY-band refill per session, 19.5 F × (2.420² − 2.338²)/2 / η_BT1 0.85 / η_SB 0.85 = 5.3 J of cell energy, with no line credit, at the session's converter input 0.719 W: −7 s → **Must margin +61 s** (≥ 60 s) [C]. A second READY loss inside one session ends the store discharge (FW-5).

**'Full' = settled float (round 7, F6):** firmware declares '15 min restored' only when **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s, 116 s of charge between the first and the last) rose in total ≤ 3.0 mV, the slowest estimate is ≥ 3.270 V, **and** BQ25173 STAT reports charge done (STAT high-Z = done, read as a steady level, not blinking) at the last reading. Read error on the rise: 2.32 mV (± 1 LSB per channel, CELL+ and CELL−) [S/C]. A reading is **qualified** only if, over the whole interval since the previous one: /CE was low except the rest itself, PG low (input good), NTC_OK high (readback bit), CHG_P high, no MODE = 1 event, BT1 READY held, U_P OFF. An inhibited charger therefore cannot produce a 'settled' run: a flat reading with charge blocked is not qualified. A missed or unqualified rest **resets the run** (N readings needed again).

Earliest declaration (fastest unit): the true rise over the 116 s of charge is ≤ DV + RES = 5.32 mV, so the charge current is ≤ I_settle = (DV + RES) × C / 116 s; if the guaranteed charge current is ≥ 2 × I_settle that is CV taper, and the OCV ≥ float min − settle gap, gap = I_settle × (ESR + path). The Must is scored from there.

| Room / cell °C | Life | C F | ESR Ω | settle gap mV | I_settle mA | min guaranteed I_CHG mA (BT1 top-off, RX 10 %) | CV implied? | settled OCV V | Must min from settled | margin s |
|---|---|---|---|---|---|---|---|---|---|---|
| 15 | eol | 428 | 0.222 | 9.4 | 19.7 | 104 | yes | 3.310 | 16.1 | +68 |
| 15 | new-max | 918 | 0.111 | 15.5 | 42.3 | 104 | yes | 3.304 | 38.8 | +1429 |
| 25 | eol | 476 | 0.140 | 8.7 | 21.9 | 104 | yes | 3.311 | 19.7 | +284 |
| 25 | new-max | 1020 | 0.070 | 15.3 | 47.0 | 104 | yes | 3.304 | 45.1 | +1805 |

Settled ⇒ CV in every case (guaranteed current ≥ 2 × I_settle). The Must margin is the EOL row. STAT 'done' (BQ25173 termination at 10 % ICHG [S]) is a second, independent condition; it is not relied on for the bound.

**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power 0.719 W constant, output 0.611 W at η 0.85 (V_BR side: LED 300 cd/m² 0.639 W less the throttled line branch); VIN at the pin 3.189 V at the start → **2.593 V** at the V_RES stop (burst minimum **2.346 V**); input current 0.225–0.277 A (+ burst 0.442 A). B-E1 must show η ≥ 0.85 at VIN 2.35–3.19 V, VOUT 3.00 V, POUT 0.611–1.585 W (bench gate; datasheet Fig 10-9 typical only).

**Cold-inhibited discharge (CO held off by the NTC override, discharge through the FET2 body diode, 0.8 V [E]):** occurs only while the NTC reads below the window-B cold edge (≤ 5.57 °C), i.e. a 0 °C room or a 5 °C room with no self-heating.

| Room / cell °C | min (CO on) | min (body diode) |
|---|---|---|
| 5 / 5 | 12.1 | 6.8 |
| 0 / 0 | 9.9 | 5.1 |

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

V_BR → TPS61023 (V_PRE 3.678–3.921 V) → BQ25173 (/CE = U100 NAND(VBR_OK, CHG_P): charge only under the §6e grant; no separate /CE GPIO) → fuse → cell+; return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path 256 mΩ. Headroom at the float: V_PRE min − float max = 0.268 V ≥ 0.255 V (OK). Overdischarge restart (DO off, charge through the FET1 body diode): V_PRE min − (VDL max + 0.8 V) = 0.423 V ≥ BQ25173 dropout (RON × I) 0.278 V (OK); body-diode dissipation ≤ 153 mW until VDL.
R_ISET 1.74 kΩ → I_CHG 154/172/192 mA [C]. Branch draw at the maximum, V_BR 3.30 V: 0.2685 A vs 0.2228 A available (DK, 1.232 W); the V_BR loop limits it where needed. Charge duty 57.75/60 (2 s rest per minute for the rest-OCV reading + 250 ms permit re-grant).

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

### 5b. Declarations and firmware rules (round 7, F5/F6)

- **Exact rests through the permit:** /CE = U100 NAND(VBR_OK, CHG_P), so a rest is: stop CHG_CMD; wait for RB_CHG_P low (≤ 268 ms; charge continues meanwhile and is not counted as rest); charge is then off for 2 s; read; restart CHG_CMD; charge resumes ≤ 250 ms later (t_on max 200 ms + consumer restart 50 ms [E/U]). Modelled as charge off for the last 2 s of every 60 s interval plus 250 ms after it (and 250 ms after the handoff), integrated exactly; declarations happen only at a reading. A stopped CHG_CMD ≥ 268 ms also satisfies FW-HB4, so the restart re-arms the latch. est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.
- **V5** at a reading with the slowest estimate ≥ V5_fw (lower of the fixed table, max over EOL and new-max, and the in-situ C estimate −10 %). **Full** per §3.
- **Dark RX (FW-4 split):** D_pre = 2% below V5 (urgent-RX allowance: wake-word-free OTA/command fetches, bounded), D = 10 % from V5 to full, unrestricted after full.
- **Missed rest:** a rest that cannot run (urgent RX in the slot, ADC error, a wake) is rescheduled ≤ 5 s after the blocking event; it resets the settled run. Every declaration is scored **+ one missed rest** (V5: + one cadence; full: + 3 × 60 s) and + the 2 s break-before-make handoff (in the sequence: CHG_CMD starts 2 s after the session end or BT1 READY, charge from + 250 ms).
- **Wakes** restart every target by definition (a wake is a new session).
- **BT1 first (L-E, F5):** BT1 empty → store /CE high until BT1 READY. BT1 READY worst case = 19.5 F (15 F + 30 %) × 2.420 V / 40 mA = 1179.7 s + HU14 admission 2.3 s + one HU cadence 10 s = **1192 s (19.87 min)** [C/S]. Handshake: firmware sees HU READY (HU3), waits 2 s, then sets store /CE low. **READY lost** (MODE = 1 or HU13 expiry) → store /CE high at once, BT1 priority, the (c) clock pauses; re-entry (BT1 2.338 → 2.420 V + dwell + cadence) ≤ 52 s per event [C]. **Reset:** the store charger is off until a fresh CHG_CMD re-arm (§6e); BT1 charges by default (CHG_INH defaults to charge-allowed, #10 rev 7).

| Cell °C | table: V5 / V15 (info) | EOL in-situ | new-max in-situ |
|---|---|---|---|
| 25 | 2.862 / 3.174 | 2.862 / 3.174 | 2.781 / 2.953 |
| 15 | 2.935 / 3.274 | 2.935 / 3.274 | 2.847 / 3.034 |
| 7 | 3.017 / 3.379 | 3.017 / 3.379 | 2.922 / 3.122 |
| 5 | 3.041 / 3.410 | 3.041 / 3.410 | 2.945 / 3.149 |

### 5c. Recharge sequences (F5, F6)

Targets: (a) end of a 15 min session → V5 ≤ 12 min; (b) → full ≤ 60 min; (c) firmware cut-off (V_END, OCV ≥ 2.500 V) → V5 ≤ 45 min, counted from BT1 READY when BT1 is also empty. **Each needs ≥ 60 s margin on the scored time** (raw declaration + one missed rest). Cell = room and room + 2 K, EOL and new-max, window B, FW-4 split.

| Room °C | Cell °C | Life | session-end OCV | (a) raw / scored min | (b) raw / scored min | (c) raw / scored min | margins (a)/(b)/(c) s | IC trip → V5 (info) | pass ≥ 60 s |
|---|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 2.853 | 4.0 / 5.0 | 46.0 / 49.0 | 24.0 / 25.0 | 418 / 658 / 1198 | 33.0 | ✓ |
| 25 | 25 | new-max | 3.101 | 1.0 / 2.0 | 51.0 / 54.0 | 40.0 / 41.0 | 598 / 358 / 238 | 60.0 | ✓ |
| 25 | 27.0 | eol | 2.853 | 4.0 / 5.0 | 46.0 / 49.0 | 24.0 / 25.0 | 418 / 658 / 1198 | 33.0 | ✓ |
| 25 | 27.0 | new-max | 3.101 | 1.0 / 2.0 | 51.0 / 54.0 | 40.0 / 41.0 | 598 / 358 / 238 | 60.0 | ✓ |
| 15 | 15 | eol | 2.792 | 10.0 / 11.0 | 45.0 / 48.0 | 25.0 / 26.0 | 58 / 718 / 1138 | 33.0 | ✗ |
| 15 | 15 | new-max | 3.076 | 1.0 / 2.0 | 51.0 / 54.0 | 44.0 / 45.0 | 598 / 358 / -2 | 61.0 | ✗ |
| 15 | 17.0 | eol | 2.806 | 9.0 / 10.0 | 45.0 / 48.0 | 25.0 / 26.0 | 118 / 718 / 1138 | 33.0 | ✓ |
| 15 | 17.0 | new-max | 3.082 | 1.0 / 2.0 | 51.0 / 54.0 | 43.0 / 44.0 | 598 / 358 / 58 | 60.0 | ✗ |

Worst margins at the 60 s cadence: (a) 58 s, (b) 358 s, (c) -2 s → **not all ≥ 60 s**.

**Smallest fix (F6): adaptive cadence.** While the slowest estimate is within 30 mV below V5, rests run every 15 s (still 2 s each; settled-run readings stay at the 60 s grid). A missed rest then costs ≤ 15 s at V5.

| Room °C | Cell °C | Life | (a) raw / scored | (b) raw / scored | (c) raw / scored | margins (a)/(b)/(c) s | pass |
|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 3.8 / 4.0 | 46.8 / 49.8 | 23.5 / 23.8 | 478 / 613 / 1273 | ✓ |
| 25 | 25 | new-max | 1.0 / 2.0 | 51.0 / 54.0 | 40.3 / 40.5 | 598 / 358 / 268 | ✓ |
| 25 | 27.0 | eol | 3.8 / 4.0 | 46.8 / 49.8 | 23.5 / 23.8 | 478 / 613 / 1273 | ✓ |
| 25 | 27.0 | new-max | 1.0 / 2.0 | 51.0 / 54.0 | 40.3 / 40.5 | 598 / 358 / 268 | ✓ |
| 15 | 15 | eol | 10.0 / 10.3 | 45.0 / 48.0 | 24.8 / 25.0 | 103 / 718 / 1198 | ✓ |
| 15 | 15 | new-max | 1.0 / 2.0 | 51.0 / 54.0 | 43.5 / 43.8 | 598 / 358 / 73 | ✓ |
| 15 | 17.0 | eol | 8.8 / 9.0 | 45.8 / 48.8 | 24.5 / 24.8 | 178 / 673 / 1213 | ✓ |
| 15 | 17.0 | new-max | 1.0 / 2.0 | 51.0 / 54.0 | 42.8 / 43.0 | 598 / 358 / 118 | ✓ |

Worst margins with the adaptive cadence: (a) 103 s, (b) 358 s, (c) 73 s → **all ≥ 60 s**.

**Double-empty start (F5):** BT1 READY ≤ 19.87 min (worst), then (c) as above from READY. Store V5 from the start ≤ 19.87 + 43.78 = 63.7 min (info). UX: in that window a wake runs line-only (dimmed, 'Saving power'); HVAC control is ready at BT1 READY.

**Re-entry sensitivity (F5):** one BT1 READY loss during (c) pauses it and adds ≤ 52 s: worst (c) margin +21 s (below 60 s: a READY loss is a wake-class event and restarts (c), recorded as a rev-10 assumption). Rev-10 overlap assumption: BT1 and the store never charge at once (store /CE high while BT1 charges below READY), so the dark line draw is unchanged.

**Option B at 5 °C:**

| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min (raw) |
|---|---|---|---|---|
| 5 | 0 | 5 | blocked | ∞ |
| 5 | 2 | 7 | enabled | 27.0 |
| 5 | 4 | 9 | enabled | 26.0 |
| 0 | 2 | 2 | blocked | ∞ |
| 0 | 4 | 4 | blocked | ∞ |

Window B charges only above its worst rising edge **5.57 °C** (cell). **No-charge floor (F8):** charging is guaranteed blocked below **3.01 °C** (the lowest edge over all tolerances, falling) and guaranteed allowed above 5.57 °C; between them it depends on the unit and the direction. In a steady 5 °C room charging needs ≥ 0.57 K of powered rise (inside the ruled 2 K minimum, an estimate until TH2); with no rise the 10 min Should is met on carried-over charge.

## 6. Protection numbers (F1–F4)

Architecture (round 7): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = DISCH, RILIM 825 Ω, FLT → 74HC165) → TPS63802 VIN; BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO, via R_DO 2.2 kΩ; Q_K override) → FET2 (CO, via R_G 100 kΩ; Q_OV override) → EB− = GND. Cell-domain kill chain: **BST2** (TLV3012B on R3) and **UVK** (TLV3012B on the cell terminal) → diode-OR → **U_T** SN74LVC1G123 one-shot → **Q_K** → FET1 off for tw, then retry. Charge permit: **Q_OV** held off only while **Q_EN1** (NTC_OK) **and Q_EN2** (CHG_P) are both driven on.

Port ILIM at 825 Ω: **1.09–1.81 A** [C/E; TI-4].

### 6a. Charge side (F1): signed bounds by state

Sign convention: + = into the cell. **Source bound:** every charge source is V_BR-derived (U90 TPS2553 from VBUCK, I_OS ≤ 0.459 A; BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1]), so with η = 1 the current into a cell at ≥ VCU min is ≤ VBUCK max × I_OS max / VCU min = **0.434 A**, and into a cell at ≥ 2.2 V ≤ **0.732 A** [C]. Both are below the charge-OC minimum 1.107 A, so the guaranteed stop for an overcharge is VCU (CO off ≤ tCU max 2 s), not the charge-OC trip. **Guaranteed peaks are bounded without V_PRE:** terminal ≤ OCV bound + I × ESR (EOL 0 °C, 0.443 Ω, the largest). Typical-only figures (U_P RCB 44 mV / 3 µs, MODE = GND PFM behaviour, the V_PRE PFM offset) are **not credited**; they appear only in the surge rows tagged [E].

| State | Path | I into cell, guaranteed (A) | Duration / charge | OCV bound V | Peak terminal V (guaranteed) | Stops (independent) |
|---|---|---|---|---|---|---|
| Normal (CO, DO on) | BQ25173 CC/CV | 0 … +0.192 | to float | 3.411 | 3.411 (CV regulates OUT) | BQ25173 CV; IC VCU; /CE |
| Charger fault (pass short / ISET open), CO on | V_PRE → cell | 0 … +0.434 | ≤ tCU max 2 s above VCU | 3.784 | 3.976 | IC VCU (FET2 off); Q_OV permit; /CE |
| Depleted (IC in OD, DO off; charge OC not monitored [S]) | FET1 body diode | 0 … +0.192 normal / +0.732 fault | until VDL release; ≤ 153 mW / ≤ 0.59 W in FET1 [E; TI-2] | VDL max 2.455, then as above | 2.779 | Q_OV permit (CHG_P low: cell < 2.2 V or OD without rise); NTC |
| Reverse feed, U_P OFF | V_BR → TPS63802 → U_P | 0 | U_P OFF blocks both directions [S SLVSFJ2B] | unchanged | unchanged | U_P OFF state |
| Reverse feed, U_P ON (session; counted as a source) | V_BR → TPS63802 → U_P → PACK+ | 0 … +0.434 (V_BR-derived, same bound) | ≤ tCU max above VCU | 3.784 | 3.976 | IC VCU (FET2 off); firmware ends the session; not credited: RCB, PFM |
| Power loss | V_BR caps | ≤ +65 µC total | → 0.14 µV | unchanged | — | none needed |
| Cold/hot (any state) | FET2 held off by Q_OV | 0 (charge); discharge via FET2 body diode | — | — | — | NTC window B, hardwired |
| Surge [E]: charger input step | BQ25173 OUT | ≤ +1.1 A for ≤ 100 µs, then latched off (IOUT_OCP 0.9–1.1 A, 100 µs deglitch [S SLUSDY6]) | ≤ 110 µC | unchanged | 3.897 | BQ25173 OCP |
| Surge [E]: V_PRE capacitor dump at EN | TPS61023 COUT → BQ25173 | ≈ 13 µC [E] | ≪ 1 mV | unchanged | ≤ V_PRE | BQ25173 CV |
| Surge [U]: TPS61023 FB open (OVP) | V_PRE high; BQ25173 still regulates OUT | BQ25173 CC | — | float | ≤ BQ25173 VREG | BQ25173 CV; on a double fault the source-bound row applies |

All guaranteed peaks ≤ 3.976 V < 4.35 V surge [S ELX1491]; OCV ≤ 3.784 V < 3.8 V rated (OK).

**Charge permit (F1): series enables, not a wired-AND.** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever its gate node BLOCK is high; BLOCK has a 1 MΩ pull-up to V_BR. BLOCK is pulled low only through **Q_EN1 and Q_EN2 in series** (DMN2041L-7 each): Q_EN1 gate = NTC_OK (TLV7042 open-drain, 100 kΩ to 3V3: high = in window), Q_EN2 gate = CHG_P (the store charge grant, §6e, 10 kΩ pull-down). A permit therefore needs both signals actively high; high-Z, reset, a missing pull-up or a lost 3V3 all read as blocked. Firmware reads NTC_OK back on a 74HC165 bit and checks it against its own NTC reading.

| Condition | NTC_OK | CHG_P | BLOCK | FET2 (charge) | Note |
|---|---|---|---|---|---|
| Normal, in window, firmware permits | high | high | low | follows IC CO | — |
| Out of window | low | any | high (V_BR) | off | hardwired |
| Firmware off / reset / GPIO high-Z | any | low (pull-down) | high | off | — |
| 3V3 lost, V_BR up | low (no pull-up) | low | high | off | — |
| V_BR lost | — | — | no pull-up | follows IC CO | no charge source exists (all V_BR-derived) |
| Q_EN1 or Q_EN2 shorted | — | — | needs the other | single enable left; /CE and IC VCU remain | readback catches Q_EN1 vs NTC |
| Q_OV open | — | — | — | follows IC CO | IC VCU/VCIOV + /CE remain (TPS61023 EN not credited); FW detects charge with CHG_P low |
| Q_OV shorted | — | — | — | always off | charge lost (safe); FW sees no rise → service |

### 6b. Discharge side and sensing (F2)

- Normal maximum store current: 0.347 + burst 0.554 = **0.901 A** (η 0.80, 2.50 V − 0.3 V). Port ILIM min 1.088 A (+21%); discharge-OC min 1.107 A (+23%).
- **ADC ranges (corrected):** CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V wrt GND, offset dividers with the offset taken ratiometrically from the ADS7953 REF; 1.16 mV per LSB referred. Error: relative 0.45% (REF3125 0.2 % [U] + drift 0.1 % [U] + divider 0.1 % [E] + gain 0.05 % [S]); absolute 7.5 mV (CELL+ offset + INL 5 LSB [S] + 0.2 mV; CELL− auto-zeroed at each dark rest, drift since the zero 1.0 mV [E] + gain on ≤ 84 mV). Cell V = CELL+_S − CELL−_S.
- **Thresholds:** V_END set 2.520 V (ceil to mV; true ≥ 2.5002 V); V_DECL_FULL 3.270 V; V_RES 2.57 V (stop band 2.551–2.589 V).
- **The dip vs the drift:** the 210 ms response bounds only the OCV drift (≤ 1 mV). The TX-burst dip is covered by evaluating V_END on the predicted burst minimum (steady reading − 1.20 A × (ESR(EOL, NTC T) + path max)) and by the 1 kHz min-hold; the cell never sees a burst-min below 2.500 V in normal service.
- **CELL−_S is a fail-safe input, not a classifier.** Normal band: −(I_max × (R3 + FETs) + abs) … +abs. **Any** reading outside it → fail-safe at once: U_P OFF, /CE high, CHG_P low. Diagnosis afterwards uses rest readings only (U_P OFF, chargers off): CELL−_S back to 0 within tw max → a kill-chain or OC event; held at ≈ −V_cell → UV / IC power-down; positive → overcharge. The ambiguous OC vs UV indications are therefore never acted on differently in the first 210 ms.
- **Observability:** CELL−_S is scanned at ≥ 100 Hz in every state. A BST2/UVK trip holds FET1 off for tw ≥ 2636 ms, i.e. ≥ 263 consecutive samples: every hardware trip is seen (the 23 µs pulse no longer needs to be).
- **Latch policy:** a trip with U_P OFF (pack-region signature: current with no legitimate load path) → NVS latch at once. A trip with U_P ON (downstream) → one retry after a confirming rest reading and V5, then NVS latch. The latch is read at boot before any enable; if the NVS write fails, a RAM latch blocks every enable for that boot. **Honest limit:** the NVS latch stops firmware re-enables only. The hardware keeps retrying every tw (U_T) whatever firmware does; that hiccup is bounded in §6c, not by the latch.
- **U_P minimum VIN (1.8 V):** UVK holds the terminal ≥ 2.256 V except during its own response; U_P VIN at ILIM max ≥ 2.256 − 1.81 × (fuse max + copper) = **1.898 V** (≥ 1.8 V ✓). The IC's VDD ≥ 2.26 V ≥ 1.5 V on the same basis (the round-6b 1.537 V case can no longer persist: UVK opens FET1 first).

**Excursion table (firmware failed), terminal before UVK acts and the UVK response:**

| Load | Cell | ESR Ω | OCV V | Terminal (no UVK) V | UVK trips? | Response µs | Terminal after | VDD ≥ 1.5 V |
|---|---|---|---|---|---|---|---|---|
| normal max | EOL 25 °C | 0.140 | 2.500 | 2.374 | no (≥ fall min) | — | 2.374 | yes |
| normal max | EOL 25 °C | 0.140 | 2.455 | 2.329 | no (≥ fall min) | — | 2.329 | yes |
| normal max | EOL 5 °C | 0.352 | 2.500 | 2.183 | yes | 187 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 5 °C | 0.352 | 2.455 | 2.138 | yes | 133 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 0 °C | 0.443 | 2.500 | 2.101 | yes | 128 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 0 °C | 0.443 | 2.455 | 2.056 | yes | 83 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 25 °C | 0.140 | 2.500 | 2.315 | no (≥ fall min) | — | 2.315 | yes |
| OC max 1.32 A | EOL 25 °C | 0.140 | 2.455 | 2.270 | no (≥ fall min) | — | 2.270 | yes |
| OC max 1.32 A | EOL 5 °C | 0.352 | 2.500 | 2.036 | yes | 89 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 5 °C | 0.352 | 2.455 | 1.991 | yes | 68 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 0 °C | 0.443 | 2.500 | 1.916 | yes | 66 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 0 °C | 0.443 | 2.455 | 1.871 | yes | 52 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.500 | 2.246 | yes | 390 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.455 | 2.201 | yes | 194 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 5 °C | 0.352 | 2.500 | 1.862 | yes | 60 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 5 °C | 0.352 | 2.455 | 1.817 | yes | 47 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 0 °C | 0.443 | 2.500 | 1.697 | yes | 46 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 0 °C | 0.443 | 2.455 | 1.652 | yes | 37 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |

Residual (E-8, conservative): during the UVK response (≤ the times above) the terminal may sit below 2.2 V; with FET1 off it returns to the OCV. The cell is never held below the UVK band.

### 6c. Fault coverage, clearing and containment (F3, F4)

**Kill chain timing:** BST2/UVK output → diode-OR (RB751S40, ≤ 50 ns) → U_T B (tpd ≤ 57 ns at 1.8 V [S]) → Q_K gate (Ciss 0.6 nF at IOH 4 mA → 270 ns) → FET1 gate (≤ 1 µs [E]) = **1.38 µs**. Comparator tPD 4 µs [S] where the overdrive is ≥ 100 mV, else 20 µs [E; TI-5]. U_T pulse tw = K·R·C = **2636–6851 ms** [S/E]; Q_K driven rail-to-rail, never linear.

**DO contention:** while Q_K holds FET1's gate low, DO sources ≤ 3.784 V / (RDOH min 2.5 k + R_DO 2.2 k) = **0.81 mA**; Q_K V_DS ≤ 81 µV (RDS(on) 0.1 Ω at VGS 1.8 V [U]) ≪ FET1 VGS(th) min 0.7 V: FET1 is fully off, not partially enhanced.

**Supply V_B** (cell+ Kelvin → R_BS 1.0 k → C_B 22 µF, τ 22 ms, no diode): during tw (FET1 off, terminal = OCV ≥ VDL min) V_B ≥ 2.340 − 280 µA × 1 k = **2.06 V** ≥ 1.8 V (TLV3012B) and ≥ 1.65 V (LVC1G123) ✓. During a fault pulse (terminal collapsed for ≤ 200 µs) C_B loses ≤ 19 mV ✓.

**Coverage sweep (F3).** Pack-region fault of resistance R_f from PACK+ (or the converter input) to GND, every cell state, V0 at float max / V_END / VDL max. Detection uses the **least favourable** values (R3, FETs, fuse at max; trips at their max): I = V0/(ESR + R_ext,max + R_f), terminal = V0 − I·ESR. Covered if: **B** I·R3 min ≥ BST2 trip max; **U** terminal < UVK fall min 2.256 V; **S** terminal ≥ UVK fall min (IC VDD ok) and I·R3 min ≥ VSHORT max (≤ 560 µs); **O** … ≥ VDIOV1 max (≤ 128 ms). Else **R** = residual.

Key (round 7b): **L** = LOT catches it in both modes (idle threshold and session threshold), time = the slower; **Li** = LOT idle threshold only (U_P OFF; during a granted session this point is a session residual until DISCH_P falls, §6c-L). LOT times are fault onset → FET1 off (τ_D max, amplifier, tPD, chain).

| Cell | V0 | R_f 0 Ω | R_f 0.03 Ω | R_f 0.1 Ω | R_f 0.3 Ω | R_f 0.5 Ω | R_f 0.75 Ω | R_f 1 Ω | R_f 1.5 Ω | R_f 2 Ω | R_f 3 Ω | R_f 5 Ω |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | B 6 µs | B 6 µs | B 6 µs | B 22 µs | B 23 µs | B 24 µs | S 560 µs | O 128 ms | O 128 ms | L 122 ms | L 612 ms |
| new, ESR min [E] | 2.500 | B 6 µs | B 6 µs | B 6 µs | B 23 µs | B 26 µs | O 128 ms | O 128 ms | O 128 ms | L 73 ms | L 124 ms | L 729 ms |
| new, ESR min [E] | 2.455 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 73 ms | L 124 ms | L 748 ms |
| new, ESR max | 3.411 | B 6 µs | B 6 µs | B 6 µs | B 22 µs | B 23 µs | B 25 µs | S 560 µs | O 128 ms | O 128 ms | L 122 ms | L 613 ms |
| new, ESR max | 2.500 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 73 ms | L 124 ms | L 731 ms |
| new, ESR max | 2.455 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | U 418 µs | O 128 ms | O 128 ms | O 128 ms | L 73 ms | L 124 ms | L 751 ms |
| EOL 25 °C | 3.411 | B 6 µs | B 6 µs | B 6 µs | B 22 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 122 ms | L 614 ms |
| EOL 25 °C | 2.500 | B 6 µs | B 22 µs | B 22 µs | B 23 µs | U 134 µs | U 206 µs | U 466 µs | L 53 ms | L 73 ms | L 124 ms | L 736 ms |
| EOL 25 °C | 2.455 | B 22 µs | B 22 µs | B 22 µs | B 24 µs | U 105 µs | U 146 µs | U 211 µs | L 53 ms | L 73 ms | L 124 ms | L 757 ms |
| EOL 15 °C | 3.411 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | B 24 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 122 ms | L 616 ms |
| EOL 15 °C | 2.500 | B 22 µs | B 22 µs | B 23 µs | B 25 µs | U 69 µs | U 94 µs | U 141 µs | U 255 µs | L 73 ms | L 124 ms | L 742 ms |
| EOL 15 °C | 2.455 | B 22 µs | B 22 µs | B 23 µs | B 26 µs | U 56 µs | U 73 µs | U 110 µs | U 167 µs | U 292 µs | L 124 ms | L 764 ms |
| EOL 5 °C | 3.411 | B 22 µs | B 22 µs | B 22 µs | B 23 µs | B 28 µs | S 560 µs | O 128 ms | O 128 ms | L 72 ms | L 122 ms | L 619 ms |
| EOL 5 °C | 2.500 | B 23 µs | B 23 µs | B 24 µs | U 38 µs | U 47 µs | U 59 µs | U 72 µs | U 121 µs | U 167 µs | L 124 ms | L 752 ms |
| EOL 5 °C | 2.455 | B 23 µs | B 23 µs | B 24 µs | U 32 µs | U 39 µs | U 48 µs | U 58 µs | U 81 µs | U 126 µs | U 224 µs | L 776 ms |
| EOL 0 °C | 3.411 | B 22 µs | B 22 µs | B 23 µs | B 24 µs | U 298 µs | O 128 ms | O 128 ms | O 128 ms | L 72 ms | L 122 ms | L 621 ms |
| EOL 0 °C | 2.500 | B 23 µs | B 24 µs | B 27 µs | U 34 µs | U 40 µs | U 49 µs | U 59 µs | U 80 µs | U 124 µs | U 213 µs | L 760 ms |
| EOL 0 °C | 2.455 | B 24 µs | B 24 µs | U 23 µs | U 28 µs | U 34 µs | U 40 µs | U 48 µs | U 64 µs | U 82 µs | U 149 µs | L 786 ms |

**No residual on the 0–5 Ω grid in the idle mode or in a session** (44 former residual points now LOT-covered). The round-7 residual (1.5–5 Ω, ≤ 1.31 A, ≤ 3.43 W) is closed by LOT; the remaining bands are in §6c-L.

**Nuisance immunity:**

| Check | Legitimate worst | Trip min | Margin |
|---|---|---|---|
| BST2 vs U_P limit (ILIM max × R3 max) | 60.6 mV | 72.7 mV | 12.1 mV |
| BST2 vs U_P turn-on inrush (C_IN 53 µF / tON 0.55 ms, + normal max) | 41.1 mV | 72.7 mV | 31.6 mV |
| BST2 vs a U_P limit overshoot faster than tLIM 5 µs | [U] TI-4 | input RC 1 µs + tPD 20 µs ≥ 21 µs | proof obligation B-S2 / EL-2 |
| BST2 in charge (VINI negative) | < 0 | — | never trips |
| UVK vs the lowest legitimate terminal (V_END burst-min true) | 2.500 V | release ≤ 2.378 V | 122 mV |

**Proof obligations (F3):** EL-2 SPICE of BST2/UVK → U_T → Q_K → FET1 with the TI TLV3012 and LVC1G123 models, at 1.8 V and 3.4 V, low overdrive; TI-5 tPD at 20–100 mV overdrive; TI-2 CSD83325L ISM pulse width vs the response; B-S1 bench: bolted and soft pack-region shorts at EOL-equivalent ESR (added series R), cold; B-S2 bench: U_P turn-on into max C, TX bursts, no trip; X-ESR incoming ESR ≥ 0.5 × DC max. **Fallback** if TI-5 or EL-2 fails: a faster comparator with integrated reference (TLV4041-class [U]) in the same footprint position.

**Repetitive retry stress (F4)** — persistent pack-region short, hardware retries every tw min:

| Item | Value | Limit | Basis |
|---|---|---|---|
| Peak current (ESR min 0.5 × DC max [E], R_ext min, OCV bound) | 31.9 A | FET ISM 52 A [S] (pulse width TI-2) | [C/E; X-ESR] |
| Guaranteed interrupt bound, no ESR assumption (VCU max / R3 min) | 116 A | fuse breaking 200 A UL [S] | [C/S] |
| Response at the peak (overdrive ≫ 100 mV) | 5.5 µs | — | [S/C] |
| Longest covered response (B or U rows) | 466 µs | tw min 2636 ms | [C/E] |
| Duty | ≤ 1.8e-04 | — | [C] |
| Fuse I²t per pulse (worst row) | 0.0059 A²s | 22 % × 5.89 = 1.30 A²s (repetitive pulse derating [E]) | [C] |
| Fuse RMS | 0.047 A | In 1.6 A | [C] |
| FET pair average dissipation | ≤ 0.07 mW | — | [C] |
| Cell drain in hiccup: pulses + DO contention + U_T active + standing | 0.60 + 0.81 + 0.28 + 0.040 = **1.72 mA** | — | [C/S] |
| End state | OCV falls to VDL in ≈ 118 h (C new min, from float) → IC power-down (DO off), BST2 sees no current; UVK edges cannot recur without a load path | — | [C] |
| Charger feed into a PACK+ short (firmware alive) | ≤ 192 mA (BQ25173 CC; OCP 0.9–1.1 A not reached) until firmware sets /CE high on the CELL+_S/PACK+ signature (≤ 210 ms) | — | [S/C] |
| Charger feed, firmware hung with /CE low | ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = the normal charger branch (V3) | **residual → rev 10 (V19)** | [C] |
| Charger feed, BQ25173 pass shorted | ≤ I_OS max 0.459 A at V_BR (≤ 1.61 W) until U90 OS / firmware | rev-9 bound | [S] |

### 6c-L. LOT: low-trip channel on R3 (round 7b, lead Q-L2 ruling)

**Why not a plain current threshold.** The worst legitimate filtered session current is 0.397 A (η 0.80, 300 cd/m², ACT + BT1 top-off, TX bursts through τ_D); with the 15 % margin a current-only threshold sits at ≥ 0.456 A. A 5 Ω fault at VDL max, EOL 0 °C draws only 0.430 A, so a current threshold cannot reach the top of the band. The session load is constant-power and the fault is resistive, so LOT compares **current against the cell voltage** (a resistance threshold R_th = V/I, valid at every state of charge), and uses a lower R_th only while a discharge is granted.

**Circuit (cell domain, VSS = cell−, supply V_B):**

| Ref | Part | Function | Key values |
|---|---|---|---|
| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R 0603 | delay on VINI | τ_D 74–126 ms [C/E] |
| U_A | TI LPV821DBVR (SNOSD36A) | zero-drift gain, G = 1 + 1.00 MΩ/10.0 kΩ (0.1 %) = 101 | VOS ≤ 10 µV, IQ ≤ 0.79 µA (25 °C) [S], VS 1.7–3.6 V (abs 4.0 V) [S] |
| R_KT, R_KB, C_K | 1.00 MΩ / 1.60 MΩ 0.1 % 25 ppm/K / 100 nF C0G | IN− = k × cell+ Kelvin (session) | k 0.6149–0.6159; τ_V 57–66 ms |
| R_KI, Q_G | 35.2 kΩ 0.1 % / DMN2041L-7 | idle leg ∥ R_KB (Q_G on = idle) | k 0.0332–0.0334 |
| Q_INV, R_G2, C_G | DMN2041L-7 (gate = DISCH_P via 100 k / 1 M) / 2.2 MΩ / 4.7 µF X7R | Q_G gate: pulled low at once on a grant; re-enhanced by R_G2·C_G after the grant ends | idle re-engages 0.93–15.0 s after DISCH_P falls [C/E] |
| U_L | TI TLV3012BIDBVR | comparator, IN+ = U_A out, IN− = k·V | VOS ≤ 9 mV, hys 2–8 mV, IQ ≤ 3.6 µA [S] |
| D_OR3 | RB751S40 | into node T (diode-OR with BST2, UVK) | — |
| U_T (changed) | SN74LVC1G123, R 499 kΩ 1 %, C 10 µF X7R 0805 16 V | hold-off for every kill-chain trip | tw 2.64–6.85 s (was 65–121 ms) [C/E; B-S3] |

Fail-safe direction: DISCH_P low, missing, or V_SYS off → Q_INV off → Q_G on → **idle threshold (most sensitive)**. Q_G open → session threshold always (the round-7 behaviour minus the 1.5–5 Ω band). U_A or U_L dead → LOT lost, BST2/UVK/IC unaffected (latent; production test B-L1). LPV821 is inside its 1.7–3.6 V range from UVK (2.26 V) to the float max 3.411 V; above 3.6 V only in the overcharge-fault rows (≤ 3.784 V < 4.0 V abs max), where LOT is not credited. Differential input stays < 0.1 V (the BST2 pulses are µs and τ_D-filtered; a sustained VINI ≤ BST2 trip max ≈ 90 mV gives ≤ 70 mV with the output at the rail) vs ±0.3 V abs max [S]. Charge current makes VINI negative (≥ −6 mV), U_A sits at its low rail: LOT is discharge-only by construction.

**Thresholds (fault current that trips U_L, A; earliest = false-trip side, latest = detection side) [C]:**

| Terminal V | Session earliest | Session latest | Session R_th Ω (latest) | Idle earliest | Idle latest | Idle R_th Ω (latest) | Worst normal filtered I at this V |
|---|---|---|---|---|---|---|---|
| 2.256 | 0.407 | 0.427 | 5.28 | 19.2 mA | 27.2 mA | 83 | — (below the normal domain) |
| 2.500 | 0.451 | 0.473 | 5.28 | 21.6 mA | 29.7 mA | 84 | — (below the normal domain) |
| 2.800 | 0.506 | 0.530 | 5.29 | 24.5 mA | 32.7 mA | 86 | 0.358 A |
| 3.100 | 0.560 | 0.586 | 5.29 | 27.5 mA | 35.8 mA | 87 | 0.322 A |
| 3.411 | 0.617 | 0.644 | 5.30 | 30.5 mA | 38.9 mA | 88 | 0.290 A |

**False-trip analysis:**

| Case | Legitimate worst | Earliest trip | Margin | Basis |
|---|---|---|---|---|
| Session, steady + TX bursts (FW-TX1 10 ms / 200 ms through τ_D min 74 ms, 13.5% of the step); IN− dip through τ_V min (16.5%); 0/5/15/25 °C, new and EOL; η 0.80; burst-min ≥ 2.50 V | worst at 2.543 V, 25 °C: 0.397 A | 0.458 A | ×1.155 (≥ ×1.15) | [C] |
| Session start: IN− rises idle → session (τ_V max 66 ms) while the current rises (τ_D min); U_P inrush 180 µC added | — | — | ×1.161 | [C] |
| Session end: filtered current decays (τ_D max) below the idle earliest trip before Q_G conducts | decay ≤ 0.37 s | Q_G ≥ 0.93 s | ×2.5 | [C/E] |
| Idle (U_P OFF): board standing draw + U_P ISD at 85 °C | 59 µA | 19.2 mA | ×327 | [S/C] |
| Charging (any mode) | VINI ≤ 0 | — | never trips | [C] |
| Below V_END (firmware failed to stop) | — | — | a trip here is a wanted second UV stop, not a false trip | design |
| Firmware defects: continuous TX, backlight above the 300 cd/m² store cap | may trip | — | trip = store off, line-only (safe direction) | design |

**Coverage edges (largest pack-region R_f that LOT still trips on, least-favourable values) and the hold-off:**

| Cell | V0 | Session edge Ω | Idle edge Ω | Fault-site W just above the idle edge | Response at 5 Ω (idle) |
|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | 5.04 | 87 | 0.133 | 10 ms |
| new, ESR min [E] | 2.500 | 5.02 | 84 | 0.074 | 10 ms |
| new, ESR min [E] | 2.455 | 5.01 | 84 | 0.072 | 10 ms |
| new, ESR max | 3.411 | 5.04 | 87 | 0.133 | 10 ms |
| new, ESR max | 2.500 | 5.02 | 84 | 0.074 | 10 ms |
| new, ESR max | 2.455 | 5.01 | 84 | 0.072 | 10 ms |
| EOL 25 °C | 3.411 | 5.04 | 87 | 0.132 | 10 ms |
| EOL 25 °C | 2.500 | 5.02 | 84 | 0.074 | 10 ms |
| EOL 25 °C | 2.455 | 5.01 | 84 | 0.072 | 10 ms |
| EOL 15 °C | 3.411 | 5.04 | 87 | 0.132 | 10 ms |
| EOL 15 °C | 2.500 | 5.02 | 84 | 0.074 | 10 ms |
| EOL 15 °C | 2.455 | 5.01 | 84 | 0.071 | 10 ms |
| EOL 5 °C | 3.411 | 5.04 | 87 | 0.132 | 10 ms |
| EOL 5 °C | 2.500 | 5.01 | 84 | 0.074 | 10 ms |
| EOL 5 °C | 2.455 | 5.01 | 84 | 0.071 | 10 ms |
| EOL 0 °C | 3.411 | 5.04 | 87 | 0.132 | 10 ms |
| EOL 0 °C | 2.500 | 5.01 | 84 | 0.074 | 10 ms |
| EOL 0 °C | 2.455 | 5.01 | 84 | 0.071 | 10 ms |

**Hold-off (bounded):** onset → FET1 off ≤ **786 ms** over every former-residual grid point (the slower of the two modes; idle mode alone ≤ 10 ms); then FET1 is held off for tw ≥ 2.64 s by U_T and retried. A persistent fault conducts ≤ 786 ms per ≥ 2.64 s: duty ≤ 23.0%; fault-site average, worst grid point (its own response × its own power) ≤ 0.392 W in a session, ≤ 0.0083 W idle (peak 3.43 W at 1.5 Ω), against the round-7 3.43 W continuous. Firmware sees every trip (CELL−_S ≥ 263 samples) and NVS-latches on the pack-region signature (U_P OFF); the hardware hiccup continues regardless, bounded as above, until the IC powers down at VDL.

**New residual bands (stated, not hidden):**

| Band | Mode | Bound | Ends | Basis |
|---|---|---|---|---|
| R_f > idle edge ≥ 84 Ω | any | fault-site ≤ 0.133 W (V0 max, ESR min) | cell discharge to VDL; firmware latch (CELL−_S) | [C] |
| session edge ≥ 5.01 Ω < R_f ≤ idle edge | **only while DISCH_P is granted** | fault-site ≤ 2.20 W (at the session edge, V0 max, least resistance; falls as 1/R_f above it); energy ≤ the session's store energy 2.7 kJ (C max, float → V_END) | DISCH_P falls (firmware V_END / session end, or permit fail-off ≤ 273 ms on a stale heartbeat) → idle threshold after ≤ 15 s → trip ≤ 786 ms | [C/E] |
| Fault masked by charge current (store charger feeding PACK+) | idle or session | cell supplies < the trip current; the charger supplies ≤ 192 mA (the existing charger-feed row, V19) | charge permit (fresh requests, fail-off), firmware charge-progress check (not credited) | [C] |

**FW-LOT (firmware, not credited):** during a session, if the measured cell current exceeds 1.3 × the expected P/V for > 1 s, end the session (DISCH_CMD stops) so the idle threshold applies; NVS-latch and report.

**Standing drain and install-by:** LOT adds ≤ **8.46 µA** (typ 7.42) on the cell in the idle mode (U_A 1.18 [E: 25 °C max × 1.5], U_L 3.6 [S], divider 3.67); in a session add R_G2 ≤ 1.6 µA and the gain network ≤ 3.4 µA. U_T's ICC (20 µA max) is unchanged by the longer tw. Install-by: **23.6 → 21.9 days** (worst start 2.90 V → VDL max; §6d carries the new value).

**Proof obligations (LOT):** EL-6 SPICE (TI LPV821 + TLV3012 models) of the start/end transients and TX bursts at 2.5 V and 3.41 V; B-L1 bench: resistive faults 1.5–100 Ω on PACK+ in both modes, EOL-equivalent ESR, cold, record trip time; B-L2 bench: 300 cd/m² session with forced TX at the FW-TX1 cap and BT1 top-off at 2.5 V, no trip over 30 min; B-S3 bench: U_T tw with the 10 µF timing capacitor (K at large C_ext is not tabulated [U]).

**Single-point residuals:** U_T or Q_K failed (open) loses BST2 and UVK together; the IC's DO path (VSHORT/VDIOV1/VDL) is independent and remains, with the fuse behind it. Q_K shorted → FET1 held off (store lost, safe; firmware sees DO-off with the IC normal → service). FET1 shorted → no switch acts on the cell; U_P (downstream) and the fuse (pack region, ≥ 2 In) remain. R3 open → cell disconnected (safe). R3/VINI sense trace open → BST2 and IC OC blind; UVK still acts on the terminal; fuse.

**L-I (fused bypass, accepted) → #10 layout/insulation requirements:** **L-I-1** phase-2 DRC: net classes for unfused cell+ and the cell−/R3 island with custom clearance rules for C-2/C-3/C-6, checked in CI; **L-I-2** a pack-region short trigger fixture (B-S1); **L-I-3** cell tab sleeving (heat-shrink on the + lead) and Kapton under the can, inspected at assembly; **L-I-4** B-F2 fuse clearing bench test of the fused bypass at 0 °C EOL-equivalent. Pre-fuse cell+ shorts get **no fuse credit**: they are controlled only by C-1/C-2/L-I-3.

**FMEA (protection elements):**

| Element | Failure | Effect | Detection | Remaining protection |
|---|---|---|---|---|
| BST2 (U_B) | no trip | bolted short not cut fast | none (latent) | IC VSHORT where VDD holds; UVK; fuse |
| BST2 | stuck high | U_T retriggers each edge: FET1 off, hiccup | CELL−_S signature → service | safe (store lost) |
| UVK (U_U) | no trip | IC VDD may collapse in a cold soft short | none (latent) | BST2; IC; fuse |
| U_T | Q stuck low / open | BST2 and UVK lost | none (latent; B-S1 at production) | IC; fuse |
| U_T | Q stuck high | FET1 held off | firmware: DO-off with the IC normal | safe |
| Q_K | open | as U_T stuck low | none (latent) | IC; fuse |
| Q_K | short | FET1 held off | firmware | safe |
| R_DO | open | FET1 gate floats to the 10 MΩ pull-down: off | firmware | safe |
| R_DO | short | Q_K fights DO directly: DO current ≤ VDD/RDOH min ≈ 1.5 mA; FET1 still off | — | safe |
| C_B | short | R_BS 1 k limits ≤ 3.8 mA; kill chain dead | CELL+_S unaffected; none (latent) | IC; fuse |
| Q_OV/Q_EN | see permit table | — | readback | IC VCU; /CE |
| LOT U_A / U_L | no trip | the 1.5–≈80 Ω band returns to the round-7 residual | none (latent; B-L1 at production) | BST2; UVK; IC; fuse |
| LOT U_L | stuck high | one tw (U_T triggers on edges only), then FET1 back on; node T held high masks later BST2/UVK edges | one unexplained trip seen on CELL−_S → firmware latch + service (B-L1 at production) | IC; fuse |
| Q_G | open | session threshold in every mode | none (latent; B-L1 idle case) | session coverage only |
| Q_G / Q_INV | Q_G short or Q_INV open | idle threshold during sessions → LOT trips on the first session | firmware: store never discharges | safe (store lost) |
| C_D | open | no delay: TX bursts trip LOT in sessions | firmware: session trips | safe (store lost) |
| Fuse | open | store lost | firmware | safe |

### 6d. Storage, unpowered (F7): conditional install-by

Conditions (all must hold): stored at 0–25 °C (Stefan: room never below 0 °C or above 25 °C, powered or not); shipped at 2.95 ± 0.05 V (worst 2.90 V); new cell (C ≥ new min 680 F, × 0.75 at 0 °C = 510 F as the bound); cell leakage ≤ 70 µA (the 72 h datasheet value, used as a bound [S]); board draw ≤ LEAK_ON 49.7 µA (max values incl. BST2/UVK/U_T/Q_K/LOT 39.5 µA; U_T ICC 20 µA max is the dominant term, its typical is 0.1 µA) [S/C]. Typical board 21.8 µA [E]. Endpoints: VDL max 2.455 V (the latest the IC can power down: first charge then needs the body-diode restart, still automatic) and 2.2 V (FW-LOW: refuse charge → service).

| Start | Leakage case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max (cell bound + board max) | 119.7 | 21.9 | 34.5 |
| 2.90 V | cell bound + board typical | 91.8 | 28.6 | 45.0 |
| 2.95 V | max (cell bound + board max) | 119.7 | 24.4 | 37.0 |
| 2.95 V | cell bound + board typical | 91.8 | 31.8 | 48.2 |

**Install-by (conditional): 22 days** from the ship charge to the latest VDL, at all the conditions above; to 2.2 V 35 days. The round-6b '43 days' used VDL nominal-class values and is withdrawn. A unit past install-by still restarts automatically down to 2.2 V; below that it needs service (FW-LOW, E-7b).

### 6e. Store permits: charge and discharge (lead addition, #10 scope ruling)

The store owns CHG_P and DISCH_P. The rev-4 candidate (SN74LVC1G123 one-shots, CLR = WDO, 2G08 interlock) is replaced: its pulse constant K is not guaranteed at the chosen R/C, it triggers on CLR rising with B high, it has no Q-bar, and 11 → 10 auto-granted the survivor (#10 review F1–F3). Here every time bound comes from passive tolerances and specified Schmitt or comparator thresholds, and every arm is an edge-clocked D flip-flop that a CLR release cannot set.

**Per direction X (C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD):** HB_X → R_s 10 k / C_f 10 nF C0G → SN74AUP2G17 Schmitt buffer → R_p 1 k → C_c 47 nF C0G → BAT54S pump (clamp to GND, transfer) → C_s 470 nF C0G ∥ R_b 470 k 1 % (V_s) → TLV3012B (IN− = V_s, IN+ = its REF × 0.606 via 39.2 k / 60.4 k 0.1 %, R_h 2.0 M output feedback) → **NP_X** (high = idle) → SN74AUP2G14 → **P_X**. Dead time: R_d 100 k 1 % from NP_X, C_d 470 nF X7R, BAT54 reset diode (Dn → NP_X) → SN74AUP2G17 → **DD_X** (high = X idle ≥ t_dead). Arm latch SN74AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, **CLR = PERM_EN ∧ NP_Y** (SN74AUP2G08). Grant **G_X = Q_X ∧ P_X** (SN74AUP2G08), 10 k pull-down. **PERM_EN** = TPS3831K33 RESET (push-pull, valid from V_SYS 0.6 V; VIT− 2.857–2.974 V; td 120–350 ms) with MR = WDO.

| Bound (worst case over tolerances) | Value | Basis |
|---|---|---|
| Comparator threshold on V_s, rising (idle → request) | 0.753–0.811 V | REF 1.223–1.260 V, VOS 9 mV, hys ±4 mV, 0.1 % divider, R_h at V_SYS 2.857–3.6 V [S/C] |
| Comparator threshold, falling (request → idle) | 0.719–0.769 V | same [S/C] |
| V_s steady after an edge, slow / fast corner | 1.001 / 2.254 V | pump a = C_c/(C_c+C_s) ±5 %, VA = V_SYS − 0.1 − 2 V_F, period 16–20 ms [C/S] |
| Rising-threshold margin at the slow corner | 1.23 × | [C] |
| Edges needed to grant (slow corner) | 10 | [C] |
| **t_on max** (HB start → P_X) | **200 ms** | n × 20 ms + tPD [C/S] |
| Edges rejected with no bleed at all (fast corner) | 2 (V_s ≤ 0.681 V < 0.753 V) | a single glitch, a boot-time pin toggle or a 2-edge reconfiguration cannot request [C] |
| **t_off max** (last HB edge, stuck high, stuck low or pad released → P_X low) | **268 ms** | τ max × ln(V_ss max / fall min) + tPD [C] |
| Longest HB gap with no nuisance drop (slow corner) | 55 ms (= 2.7 periods) | firmware jitter allowance [C] |
| V_s with HB stuck high (D2 leak ≤ 0.2 µA × R_b) | ≤ 0.095 V < 0.719 V | [E] |
| Fast-toggle rejection: shortest half-period that reaches the buffer VT+ | 69 µs (toggling above 7.2 kHz never pumps) | R_s C_f min × ln(1/(1 − VT+/VCC min)) [S/C] |
| **t_dead** (X idle → DD_X high) | **25.8–75.3 ms** | R_d C_d (X7R 0.75–1.10) × ln(1/(1 − VT+/VCC)), VT+/VCC 0.522–0.763 [S/C/E] |
| Slowest consumer turn-off | 5.0 ms | table below [S/E/U] |
| **Break-before-make margin** (t_dead min − logic − slowest consumer) | **20.8 ms** (≥ 0 ✓) | [C] |

**Consumers (grant levels vs input thresholds).** Grant high ≥ 2.55 V (AUP VOH at −4 mA, 3 V row) whenever PERM_EN can be high; grant low ≤ 0.10 V; V_SYS off: ≤ Ioff 0.6 µA × 10 k = 6 mV [S].

| Consumer | Turn-off after the grant falls | VIL max / VIH min | High ≥ VIH? | Low and unpowered ≤ VIL? |
|---|---|---|---|---|
| U_P TPS22950 ON (DISCH_P) (via the divider) | ≤ 1 ms (tOFF 15 us + tFALL 120 us typ at 3.3 V [S typ]; bound 1 ms [E]) | 0.35 / 1.00 V | ✓ (1.043 V) | ✓ |
| TPS61023 EN (CHG_P) | ≤ 1 ms (shutdown on EN low: no max in SLVSF19 [U]; bound 1 ms [E]) | 0.35 / 1.20 V | ✓ (2.550 V) | ✓ |
| BQ25173 /CE via U100 NAND (CHG_P) | ≤ 1 ms (/CE VIH 1.3 V [S]; charge-stop time not specified [U]; bound 1 ms [E]) | 0.80 / 2.00 V | ✓ (2.550 V) | ✓ |
| Q_EN2 gate in the BLOCK series pair (CHG_P) | ≤ 5 ms (BLOCK rises via 1 M x Q_OV Ciss <= 2 nF, ln 10 = 4.6 ms [E]) | 0.50 / 2.50 V | ✓ (2.550 V) | ✓ |

**U_P ON divider (round 7, closes the P13 discharge residual):** DISCH_P → 47 k → ON, ON → 33.2 k → GND, 1 %: k = 0.4091–0.4188. Granted: ON ≥ 2.55 V × 0.4091 = **1.043 V ≥ VIH 1.0 V** (43 mV). Below the AUP supply spec (V_SYS < 0.8 V, where the AND may follow V_SYS): ON ≤ 0.8 V × 0.4188 = **0.335 V < VIL 0.35 V** (15 mV) [S/C]. Above 0.8 V the logic is specified and PERM_EN (valid from 0.6 V) holds CLR, so U_P is off in every V_SYS state. The divider loads DISCH_P with ≤ 45 µA.

**Required properties, with bounds (end to end = grant low plus the slowest consumer):**

| # | Event | Mechanism | Bound |
|---|---|---|---|
| P1 | HB stuck high, stuck low, pad released (reset, ROM, download) or missing | pump decays, P_X low, G_X low | ≤ 273 ms |
| P2 | Stale command: control task alive but inputs (I²C, ADC) older than T_stale | FW-HB2 stops HB and withholds WDI kicks | ≤ T_stale 0.5 s + 273 ms; backstop WDO ≤ 1.84 s after the last kick |
| P3 | MCU hang (HB and WDI both stop) | P1, then WDO clears the latches | ≤ 273 ms |
| P4 | Fast toggling (pad JTAG TDO, a stray peripheral) above 7.2 kHz | input RC + Schmitt reject it | never grants |
| P5 | Slow autonomous toggling by a firmware defect (a timer or LEDC on the pad) | not separable in hardware from a real request: FW-HB1 (direct writes only, build check), FW-HB5 self-test, WDI tied to fresh inputs | **residual**, stated; the cell's hardware protection (BST2, UVK, IC, VCU, NTC inhibit) still applies |
| P6 | Power-up | PERM_EN low (valid from V_SYS 0.6 V) until V_SYS > VIT+ and td ≥ 120 ms; latches cleared; a grant needs a P_X↑ after that | no grant before PERM_EN + a fresh request (≥ t_on) |
| P7 | Power-down, brownout (V_SYS < 2.974 V max) | RESET low ≤ 20 µs → CLR → Q low | ≤ 20 µs + 5 ms |
| P8 | WDO assert / release | MR low → RESET low (46 ns); after release RESET stays low 120–350 ms; a CLR release never clocks the D flip-flop | off ≤ 1 µs + 5 ms; re-grant only on a fresh P_X↑ after PERM_EN |
| P9 | Brief brownout that the MCU survives (HB keeps running) | latch cleared; P_X stays high so there is no edge | **no re-grant** until firmware stops HB ≥ t_off max and restarts it (FW-HB4) |
| P10 | Both requested (any order or skew, including simultaneous edges) | CLR_C = NP_D low and CLR_D = NP_C low clear both latches; CLR dominates a coincident clock | **both off** within tPD of the later comparator edge |
| P11 | 11 → 10 (one request stops) | both latches stay cleared; the survivor's P stays high with no edge | **no grant** until the survivor stops ≥ t_off max and restarts with the other idle ≥ t_dead |
| P12 | Hand-over X → Y | Y's latch arms only if DD_X is high (X idle ≥ t_dead); otherwise Y is refused until restarted | gap ≥ 25.8 ms; consumers off ≤ 5 ms; margin 20.8 ms |
| P13 | V_SYS below 0.8 V (below the AUP supply spec) | grant outputs ≤ V_SYS; /CE via U100 (VIL 0.8 V) is guaranteed high; TPS61023 EN may be undefined and is not credited as a charge block (#10 BR-P6) | charge **and** discharge **off** guaranteed: /CE via U100 (VIL 0.8 V) high; U_P ON ≤ 0.8 V × k_max < 0.35 V through the 47 k / 33.2 k divider (round 7) |
| P14 | V_SYS off with V_BR up (partial power) | pull-downs; Ioff ≤ 0.6 µA × 10 k = 6 mV; /CE pulled up to V_BR; BLOCK pulled up | **off** |
| P15 | Comparator, flip-flop or AND output stuck high after a grant (single point) | not cleared by P1; FW-HB5 sees G_X with HB stopped; firmware withholds kicks → WDO → CLR | ≤ FW-HB5 period (60 s) + 1.84 s. Round 7: each grant passes a second AND with PERM_EN in a separate package (G2_X = G_X ∧ PERM_EN, SN74AUP2G08 ×1 added), so a stuck first-stage output is cleared by WDO through the second, and a stuck second stage by the first; a single stuck output no longer holds a grant. Two independent stuck outputs are a double fault |

**Firmware rules (handed to firmware via #10):**

- **FW-HB1.** HB_X is toggled only by direct GPIO writes in the control loop, half-period 8–10 ms (period 16–20 ms); a late edge is tolerated up to 55 ms. No LEDC, RMT, PCNT, MCPWM, timer ISR, ETM or DMA may own GPIO54/55 (build-time check on the pin map).
- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, and only when every input the store decision uses is fresh (≤ T_stale = 0.5 s). Otherwise HB stops low and kicks are withheld. Moving a bus to another task does not revoke a request; stopping HB does.
- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = 353 ms, then start HB_Y.
- **FW-HB4.** Re-arm after any reset, brownout, WDO or a read-back of P_X without G_X: stop HB_X for ≥ t_off max, then restart.
- **FW-HB5.** Self-test at each charge or discharge start and every 60 s while active: G_X (74HC165) high within t_on max (200 ms) and, on each stop, low within t_off max (268 ms). A failure latches a store fault, stops both HB lines and withholds kicks if a grant persists.
- **FW-HB6.** Production: burn DIS_PAD_JTAG (USB-JTAG stays available) so GPIO54 cannot carry TDO. Freeze test (#10 BR-P8): pad JTAG active, debugger shifting at 1 kHz–20 MHz TCK, MCU halted at a breakpoint and in each boot/download state; DISCH_P and CHG_P must stay low and every consumer off. P4 covers toggling above the rejection frequency; slower TCK is what the test proves. No argument that a stray discharge is harmless is used.

**Stub B boundary ports (store permit block):**

| Port | Dir (stub B) | Domain | Meaning | Default / fail state |
|---|---|---|---|---|
| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | 100 k pad pull-down; static = no request |
| DISCH_CMD | in | 3V3 | GPIO54 (MTDO), dynamic discharge request | 100 k pad pull-down; static = no request |
| WDO_N | in | 3V3, open drain | TPS3430 watchdog output (existing pull-up); undefined below its V_POR 0.8 V, which the TPS3831 covers | low = clear both latches |
| V_SYS, GND | power | 3V3 | permit logic supply, monitored by the TPS3831K33 in the block | V_SYS < 2.974 V = clear |
| NTC_OK | in | 3V3 | hardware cold/hot window (existing, series with CHG_P in the BLOCK pair) | low = no charge |
| VBR_OK | in | V_BR | existing; U100 /CE = NAND(VBR_OK, CHG_P) | unchanged |
| CHG_P | out | 3V3 | charge grant (second-stage AND G2_C): U100 input, Q_EN2 gate, TPS61023 EN (EN not credited as a block) | 10 k pull-down; low on every fault in P1–P15 |
| DISCH_P | out | 3V3 | discharge grant (G2_D): U_P ON through 47 k / 33.2 k; no BT1 term (§6f) | 10 k pull-down |
| RB_CHG_P, RB_DISCH_P | out | 3V3 | read-back of the grants to 74HC165 spare bits | — |
| RB_P_C, RB_P_D (optional) | out | 3V3 | read-back of the requests (P_X) for FW-HB4/5 diagnosis | — |
| PERM_EN (test point) | out | 3V3 | supervisor + WDO clear state | — |

Removed against rev 4: U153/U154 SN74LVC1G123, U151 2G08 interlock, FW_CHG_OK GPIO (CHG_P drives Q_EN2 instead). No VREF_2V5 is used (each TLV3012B has its own reference). Spare native GPIO stays 0.

**Acceptance matrix (bench, #10 test plan; scope on HB, P_X, PERM_EN, CHG_P, DISCH_P and each consumer pin):** HB stuck high, stuck low, released; HB period 14, 16, 20, 24, 32 ms; 1 and 2 edges; bursts at 1 kHz, 7 kHz, 100 kHz and 10 MHz; C and D started together and 10 µs, 1 ms, 30 ms and 300 ms apart in both orders; 11 → 10 in both orders; hand-over at FW-HB3 − 50 ms and + 0; WDO during a grant; WDO release with HB still running; V_SYS ramps at 1 V/s and 1 V/ms up and down; brownout dips to 2.80 V for 100 µs and 10 ms with the MCU running; V_SYS forced to 0 and 0.7 V with V_BR up; pad JTAG active with a debugger (FW-HB6). Pass: every bound in P1–P15 and the BBM margin, measured at the consumer pins.

**Parts:** SN74AUP2G17DCKR ×2, SN74AUP2G14DCKR ×1, SN74AUP1G74DCUR ×2, SN74AUP2G08DCUR ×3, TLV3012BIDBVR ×2, TPS3831K33DQNR ×1, BAT54S ×2, BAT54 ×2, C0G 47 nF ×2, C0G 470 nF ×2 (1206/1210 C0G at this value: availability [U]), X7R 470 nF ×2, 10 nF C0G ×2, 47 k / 33.2 k 1 % (U_P ON divider), resistors as above. Stock: [U] except TLV3012BIDBVR (Mouser 3,019 at 2026-12-14 15:56 PT).

### 6f. #10 rev 7 alignment and BT1 outside the permits (round 7)

| #10 item | Store answer | Bound |
|---|---|---|
| T_OFF (BR-P7, BR-P9) | command stops (or goes stuck/stale/missing) → grant low → slowest consumer off | **T_OFF ≤ 273 ms** (268 ms permit + 5 ms consumer) [C/S/E] |
| BR-P7: I²C stall > 5 s → withdraw | acceptable for the store: during the stall the cell stays inside hardware limits that use no bus (IC VCU/VDL/OC, BST2, UVK, NTC window, U_P ILIM, the fuse). FW-HB2 (T_stale 0.5 s) withdraws earlier anyway | ≤ 5.15 s + 273 ms = 5.42 s (#10 bound); store rule ≤ 0.77 s |
| BR-P9: unknown ID → withdraw | firmware stops both commands | ≤ 50 ms + 273 ms = 323 ms |
| BR-P8: freeze test | FW-HB6; no 'benign discharge' argument is used (P13 is now closed by the divider, P15 by the second AND) | bench (#10 test plan) |
| BR-P6: per-rail safe state | V_SYS < 0.8 V: P13 (both off); 0.8 V–VIT−: PERM_EN low → CLR (P6/P7); V_SYS up, MCU in reset/ROM/download: P1 (pads released, pump decays); V_SYS off, V_BR up: P14; V_BR off: no charge source exists (every source is V_BR-derived) | §6e P1–P15 |
| TPS61023 EN | **not credited** as a charge block (a disabled boost is not a disconnect, BR-P6); the charge blocks counted are /CE (U100) and FET2 via Q_EN2 | — |

**BT1 (lead ruling on #10 rev 7):** BT1 is outside the store permits. Its charger (U2 TPS61094, fed from VBUCK ahead of U90) may charge with an invalid board ID or with the bus lost, and CHG_INH defaults to charge-allowed. Withdrawn from this study: **B-I1**, the CHG_INH pull-up inhibit at reset, the FW_CHG_INH leg and the 'BT1 top-off waits for store V5' rule. Kept on the store side: **BT1-first** — the store /CE stays high (no store charging) until BT1 READY + T_HANDOFF, and READY loss raises /CE at once (V18).

**DISCH OR (BT1 charge inhibited while the store discharges): not needed for the line budget, dropped.** The line cap is set by the V_LL throttle and foldback on the branch, which sees total line draw: with BT1 charging (REST_MAX 0.855 W, awake + hold-up recharge) the 3.0 VA cap still holds with the branch fully throttled, margin +0.274 W (buffer.out.md §4, 'REST_MAX vs guaranteed line') [C]. A store discharge adds no line draw (the store is behind U90 and only feeds V_BR). So BT1 charging during a session cannot raise the line VA; it only shifts branch power from line to store, which is the top-off debit in §2 and FW-5 (store side). The low-line CHG_INH (buffer §9c) is a #10 firmware function and is unaffected.

**First second (input for the H-VA-FAULT owner):** with CHG_INH default charge-allowed, the TPS61094 may charge BT1 inside the first second after reset (HOLDCHG 0.176 W). If the rev-9 first-second figure (16.94 VA, limit 17) assumed U2 inhibited at reset, this is a delta for rev 10 owned by #10/H-VA-FAULT; the store side adds nothing (store charger and U_P are off until a fresh re-arm).

## 7. Rev 10 VA inputs (F5 handoff; owner: H-VA-FAULT agent)

Baseline rev 9 @ 0253714: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA (limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. **Inputs only, no pass/fail claim.**

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (owner nets out U94) | +54 µF nominal, +65 µF max | [E] |
| V2-min | U90 enable: extra charge time at I_OS min, V_BR to VBUCK max, C max | +0.63 ms | [C] |
| V2-nom | U90 enable: extra charge time at I_OS nom, V_BR to VBUCK max, C max | +0.56 ms | [C] |
| V2-max | U90 enable: extra charge time at I_OS max, V_BR to VBUCK max, C max | +0.50 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2685 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2953 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta vs the S5 baseline charger (135–165 mA direct on V_BR) | +130 mA max | [C] |
| V6 | Charger sequencing | TPS61023 EN and BQ25173 /CE off by default (pull-ups), never overlap WIN or the U90 inrush; V_PRE capacitor charge ≈ 83 µC per enable [E] | design |
| V7 | Always-on 3V3 load added (REST side) | **2.42 mW** (0.734 mA) | TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max 0.006 mW [S SLVSE13J]; NTC divider, worst at 70 C (10 k + NTC) 0.928 mW [C]; NTC threshold string 200 k 0.054 mW [E design]; NTC_OK pull-up 100 k (worst: output low, out of window) 0.109 mW [E design]; CHG_P / DISCH_P grant pull-down 10 k (one grant high at a time; the other is low) 1.089 mW [E design]; Permit logic quiescent: 2 x TLV3012B 3.6 uA + TPS3831 0.5 uA + 7 x AUP 0.9 uA + 2 x REF divider 12.6 uA 0.129 mW [S/C]; Permit pumps while toggling: 2 x (C_c 47 nF x 3.3 V x 50 Hz + HB filter 10 nF x 3.3 V x 100 Hz) 0.073 mW [C]; Dead-time RC 100 k from NP_X (idle high) to C_d: no DC after charge; Schmitt input only 0.000 mW [C]; BQ25173 STAT pull-up 330 k (STAT low at float) 0.033 mW [E design; STAT leakage 1 uA max -> 0.33 V drop [S]] |
| V7b | V_BR pull-ups (behind U90) | 0.120 mW max | Q_OV gate pull-up 1 M to V_BR (pulled low by the Q_EN1/Q_EN2 permit pair) 0.011 mW [E design]; BQ25173 /CE pull-up 100 k to V_BR (GPIO low = charge enabled) 0.109 mW [E design] |
| V8 | Cell-side standing draw (not line) | 49.7 µA; 42.2 µA after a UV trip | [S/E] |
| V9 | Store thresholds | V_RES 2.57 V, V_END 2.520 V (burst-min prediction); UVK 2.256–2.368 V; IC VDL 2.340–2.455 V | [C] |
| V10 | TPS63802 (VIN 1.3–5.5 V) behind U_P | unchanged | [S SLVSEU9D] |
| V11 | Store debit per TPS63802 enable | ½ × 44 µF × 1.2 × V_BR max² = 0.25 mJ + IQ × t_on [U] | [C/S] |
| V12 | Backfeed into the cell | U_P OFF blocks; with U_P ON counted as a V_BR-derived source ≤ 0.434 A, stopped by IC VCU (FET2), OCV ≤ 3.784 V, peak ≤ 3.976 V; RCB/PFM not credited | [C] |
| V13 | U_P TPS22950CDDCR, RILIM 825 Ω | ILIM 1.09–1.81 A; IQ 60 µA ON (store side) | [S/C] |
| V14 | ADC CH11 = CELL−_S; ranges CELL+_S −0.25…4.50 V, CELL−_S −4.50…0.25 V; ≥ 100 Hz scan in every state | design |
| V15 | 74HC165 bits: U_P FLT, **BQ25173 STAT, NTC_OK, CHG_P, DISCH_P readback** (5 bits; + P_C, P_D optional; spare-bit availability to confirm on rev 10) | delta request |
| V16 | Permit inputs: CHG_CMD = GPIO55, DISCH_CMD = GPIO54 (dynamic, §6e); FW_CHG_OK GPIO removed (CHG_P drives Q_EN2) | 0 extra GPIO | design |
| V17 | Cell-side direct draw of the new protection (BST2 + UVK + U_T + Q_K + LOT) | standing ≤ 39.5 µA (typ 16.6) (in V8); after a trip, for tw: U_T ≤ 280 µA + DO contention ≤ 0.81 mA | [S/C] |
| V17b | Replenishment of V8 by the charger (line side, dark) | ≤ 0.576 mW average (I × 3.37 V / η 0.7), inside the existing dark-charge allowance | [C] |
| V18 | BT1 order / interlock | BT1 outside the store permits (CHG_INH default charge-allowed, owned by #10); store side: /CE high until BT1 READY + 2 s; READY loss → store /CE high and DISCH_CMD stopped; B-I1 and the DISCH OR withdrawn (§6f) | design |
| V19 | Line, first second, H-VA-FAULT | first second: store side no change (store charger and U_P off until a fresh re-arm); BT1 may charge at reset (§6f delta for the owner); new V_BR/3V3 pull-ups in V7/V7b; fault: charger into a PACK+ short ≤ the V3 branch continuously if firmware hangs with /CE low; pass short ≤ I_OS max (rev-9 bound). **Inputs for the owner; no pass claim here.** | [C] |
| V20 | New parts | TLV3012BIDBVR ×2 (BST2, UVK), SN74LVC1G123DCUR (U_T), DMN2041L-7 ×4 (Q_K, Q_OV, Q_EN1, Q_EN2), RB751S40 ×2, R_BS 1 k, C_B 22 µF, UVK 866 k / 1.00 M 0.1 % + 220 pF, U_T 499 k 1 % + 10 µF X7R (round 7b, tw 2.6–6.9 s). **LOT (round 7b):** LPV821DBVR, TLV3012BIDBVR, RB751S40, DMN2041L-7 ×2 (Q_G, Q_INV), 100 k 1 % + 1.0 µF X7R (τ_D), 1.00 M / 10.0 k 0.1 % (gain), 1.00 M / 1.60 M / 35.2 k 0.1 % 25 ppm/K + 100 nF C0G (k), 2.2 M + 4.7 µF X7R (Q_G delay), 100 k / 1 M (Q_INV gate) | design |
| V21 | Permit block (§6e) | SN74AUP2G17 ×2, SN74AUP2G14, SN74AUP1G74 ×2, SN74AUP2G08 ×3, 47 k / 33.2 k ON divider, TLV3012B ×2, TPS3831K33, BAT54S ×2, BAT54 ×2; replaces U151/U153/U154; 3V3 load in V7 | design |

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

