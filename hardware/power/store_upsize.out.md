`store_upsize.py` round 8, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

## 1. Active-touch load envelope

LED driver input at V_BR: store cap 265 cd/m² (round 8, F6; 69 mA) 0.564 W; 300 cd/m² (78 mA) 0.639 W; 400 cd/m² (104 mA) 0.852 W; 40 cd/m² degraded ceiling (10.4 mA) 0.085 W [C]. Radio: RX 0.394 W, TX burst 1.369 W, FW-TX1 5% → 0.4427 W. Radar on VBUCK, never on the store. Burst step at the store 1.146 W for ≤ 10 ms.

| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W (converter input), store cap, η 0.85 | at 300 cd/m² | at 400 cd/m² | J for 15 min (cap) |
|---|---|---|---|---|---|---|---|
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | L1 1.30 W | 0.4491 | 0.1357 | 0.2234 | 0.4740 | 122 |
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | contingency 1.232 W | 0.3939 | 0.2007 | 0.2884 | 0.5390 | 181 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope) | 1.0977 | L1 1.30 W | 0.0835 | 0.5659 | 0.6536 | 0.9042 | 509 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope) | 1.0977 | contingency 1.232 W | 0.0282 | 0.6309 | 0.7186 | 0.9692 | 568 |
| ACT+H: ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state) | 1.2737 | L1 1.30 W | 0.0000 | 0.6641 | 0.7518 | 1.0024 | 598 |
| ACT+H: ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state) | 1.2737 | contingency 1.232 W | 0.0000 | 0.6641 | 0.7518 | 1.0024 | 598 |

**FW-5 (round 7, store side only):** BT1 is outside the store permits (lead ruling; #10 rev 7 R7-1): it may charge at any time under its own charger and protection, and nothing on the store side inhibits it. The store side instead withholds its own discharge: DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY, so a full BT1 recharge (ACT+H) is not drawn from the store; that session runs line-only (dimmed, 'Saving power') until READY. A BT1 refill from the bottom of the READY band (2.292 V, round 9) to 2.55 V can still run during a session and is debited in full from the Must (§3, round 8). ACT+H is the FW-5-failure case.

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

EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min terminal), ACT at 1.232 W, η 0.85, the store backlight cap (round 9: 265 cd/m², below), path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no rise credit** (cell = room). Rise column: cell = room + 2 K (information until TH2).

| Store, float | Room °C | C F (EOL) | ESR Ω | **min, no rise** | margin s | reserve s | min, +2 K | 400 cd/m² min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η | ACT+H min (FW-5 failed) | path R mΩ at V_RES |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.37 V (candidate) | 25 | 476 | 0.140 | **22.8** ✓ | +466 | 209 | 22.8 | 14.1 | 21.2 | 24.3 | 25.6 | 0.603 | 21.5 | 344 |
| HSH1840 @3.37 V (candidate) | 15 | 428 | 0.222 | **18.7** ✓ | +224 | 188 | 19.6 | 11.3 | 17.3 | 20.1 | 21.2 | 0.717 | 17.7 | 344 |
| HSH1840 @3.37 V (candidate) | 5 | 381 | 0.352 | **14.2** ✓ | +254 | 168 | 15.2 | 8.2 | 13.0 | 15.5 | 16.2 | 0.880 | 13.4 | 344 |
| HSH1840 @3.37 V (candidate) | 0 | 357 | 0.443 | **11.8** | -192 | 157 | 12.8 | 6.4 | 10.7 | 13.0 | 13.6 | 0.988 | 11.0 | 344 |
| HSH1840 @3.35 V (round 5) | 25 | 476 | 0.140 | **22.0** ✓ | +418 | 209 | 22.0 | 13.6 | 20.4 | 23.5 | 24.7 | 0.622 | 20.8 | 344 |
| HSH1840 @3.35 V (round 5) | 15 | 428 | 0.222 | **18.0** ✓ | +181 | 188 | 18.8 | 10.8 | 16.7 | 19.4 | 20.4 | 0.739 | 17.0 | 344 |
| HSH1840 @3.35 V (round 5) | 5 | 381 | 0.352 | **13.6** ✓ | +217 | 168 | 14.5 | 7.8 | 12.4 | 14.8 | 15.5 | 0.907 | 12.8 | 344 |
| HSH1840 @3.35 V (round 5) | 0 | 357 | 0.443 | **11.2** | -227 | 157 | 12.2 | 6.1 | 10.1 | 12.3 | 12.9 | 1.000 | 10.5 | 344 |
| HSH1840 @3.40 V | 25 | 476 | 0.140 | **24.0** ✓ | +538 | 209 | 24.0 | 14.9 | 22.3 | 25.6 | 27.0 | 0.578 | 22.7 | 344 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | **19.8** ✓ | +289 | 188 | 20.7 | 12.0 | 18.3 | 21.3 | 22.4 | 0.687 | 18.7 | 344 |
| HSH1840 @3.40 V | 5 | 381 | 0.352 | **15.2** ✓ | +312 | 168 | 16.2 | 8.8 | 13.9 | 16.5 | 17.3 | 0.842 | 14.3 | 344 |
| HSH1840 @3.40 V | 0 | 357 | 0.443 | **12.7** | -138 | 157 | 13.7 | 7.0 | 11.5 | 13.9 | 14.6 | 0.945 | 11.9 | 344 |

Must: ≥ 15 min **+ 60 s** at a 15–25 °C room (✓/✗). Should: ≥ 10 min at a 5 °C room (margin column vs 600 s). 0 °C is information. Above 25 °C the cell model is flat.

**Candidate at the Must corner (15 °C room, EOL, no rise credit):** ACT **18.7 min (+224 s)**; with +2 K 19.6 min (+274 s); η 0.80 17.3 min (+140 s); 400 cd/m² 11.3 min; ACT+H (FW-5 failed) 17.7 min (+160 s).

**BT1 debit (round 9, F5: true limits, trajectory):** BT1 is outside the permits and may refill from its true READY floor 2.292 V to the charger target upper limit 2.55 V during a session: 19.5 F × (2.55² − 2.292²)/2 / η_BT1 0.85 = 14.33 J at BT1's charger input, / η = **17.91 J at η 0.80, 16.86 J at η 0.85** of cell energy, no line credit [C]. **Refill count: one.** A second READY loss inside one session ends the store discharge (FW-5), so a second refill is never drawn from the store. **Trajectory, not a time debit:** the refill is applied as added cell power p_BT1 = 2.55 V × ICHG max 60 mA / η_BT1 / η (0.225 W at η 0.80) for t_b = debit / p_BT1 (80 s), starting at every 30 s step through the session; the **minimum** runtime is scored (the worst start is late in the session, where the current and the ESR loss are highest). **Admission/transition ramp:** the cap is applied at admission and at each transition with a ≥ 1 s ramp; the debit counts 2 ramps at full 400 cd/m² for 1 s each (0.72 J at the cap, η 0.80) [C].

**Must with the full debit, η 0.85 and 0.80 (round 9, F5):** rooms 15 and 25 °C, EOL, no rise credit; pass = ≥ 15 min + 60 s. 'Round 8 method' = the same refill as a time debit at the mean session power, for comparison.

| Backlight on store power | η | Room °C | min, no refill | **min, refill trajectory + ramps** | worst refill start s | margin s | over +60 s | round 8 method min | pass |
|---|---|---|---|---|---|---|---|---|---|
| 300 cd/m² (0.639 W) | 0.85 | 15 | 16.1 | **15.2** | 840 | +13 | -46.9 | 15.7 | ✗ |
| 300 cd/m² (0.639 W) | 0.85 | 25 | 19.7 | **19.0** | 1080 | +242 | +181.6 | 19.3 | ✓ |
| 300 cd/m² (0.639 W) | 0.80 | 15 | 14.9 | **14.0** | 780 | -58 | -117.9 | 14.5 | ✗ |
| 300 cd/m² (0.639 W) | 0.80 | 25 | 18.4 | **17.6** | 990 | +157 | +96.8 | 18.0 | ✓ |
| 275 cd/m² (0.586 W) | 0.85 | 15 | 17.9 | **17.0** | 960 | +119 | +59.3 | 17.5 | ✓ |
| 275 cd/m² (0.586 W) | 0.85 | 25 | 21.8 | **21.0** | 1200 | +362 | +302.0 | 21.4 | ✓ |
| 275 cd/m² (0.586 W) | 0.80 | 15 | 16.6 | **15.6** | 870 | +36 | -24.5 | 16.1 | ✗ |
| 275 cd/m² (0.586 W) | 0.80 | 25 | 20.3 | **19.5** | 1110 | +271 | +211.3 | 19.9 | ✓ |
| 265 cd/m² (0.564 W) **cap** | 0.85 | 15 | 18.7 | **17.7** | 990 | +162 | +101.7 | 18.3 | ✓ |
| 265 cd/m² (0.564 W) **cap** | 0.85 | 25 | 22.8 | **22.0** | 1260 | +418 | +358.4 | 22.3 | ✓ |
| 265 cd/m² (0.564 W) **cap** | 0.80 | 15 | 17.3 | **16.3** | 900 | +75 | +15.2 | 16.9 | ✓ |
| 265 cd/m² (0.564 W) **cap** | 0.80 | 25 | 21.2 | **20.3** | 1140 | +317 | +257.2 | 20.7 | ✓ |
| 250 cd/m² (0.533 W) | 0.85 | 15 | 20.1 | **19.0** | 1080 | +242 | +182.0 | 19.6 | ✓ |
| 250 cd/m² (0.533 W) | 0.85 | 25 | 24.3 | **23.5** | 1350 | +509 | +449.2 | 23.9 | ✓ |
| 250 cd/m² (0.533 W) | 0.80 | 15 | 18.6 | **17.5** | 990 | +152 | +91.7 | 18.1 | ✓ |
| 250 cd/m² (0.533 W) | 0.80 | 25 | 22.7 | **21.7** | 1230 | +403 | +343.5 | 22.2 | ✓ |

**Store backlight cap (F5 smallest fix):** with the trajectory, the ramps and the true BT1 limits, 275 cd/m² **misses** at η 0.80 (+35.5 s). `store_cap()` re-derives the cap: **265 cd/m²** (the largest 5 cd/m² step that passes at η 0.80 in both rooms), inside UX's pre-accepted range (≥ 250, #9 7721980025; panel spec stays ≥ 300). Must at the cap, 15 °C worst room: **η 0.80 +75.2 s (+15.2 s over the +60 s line); η 0.85 +161.7 s**. No flag: the cap is ≥ 250. No 300 cd/m² credit is taken. **B-E1 (release-blocking) has one floor: η ≥ 0.80** over the measured converter-input window; every runtime and recharge row that depends on η is scored at 0.80 (0.85 is shown as information). If the bench shows η < 0.80, `store_cap()` is re-run with the measured η before release.

**'Full' = settled float (round 7, F6):** firmware declares '15 min restored' only when **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s, 115 s of charge between the first and the last) rose in total ≤ 3.0 mV, the slowest estimate is ≥ 3.270 V, **and** BQ25173 STAT reports VOUT > 98 % VREG (round 8, F7: BQ25173 STAT is open drain: **LOW = VOUT > 98 % VREG**, HIGH (pulled up) = charging, 1 Hz blink = fault [S SLUSE15]); STAT must read a **steady LOW** over the 1 s before each rest (sampled with /CE low), never blinking. Read error on the rise: 2.32 mV (± 1 LSB per channel, CELL+ and CELL−) [S/C]. A reading is **qualified** only if, over the whole interval since the previous one (round 9, F4/F6: every bit from a named, fresh source): G_C high on U150 P0.5 and PE2_C high on P0.3 (charge granted) except the rest itself; /PG LOW (input good) and STAT read on the store ADS1115 (0x49) AIN3/AIN2 at ≥ 4 Hz with no sample older than 1 s; NTC_OK high (readback bit); no MODE = 1 event; BT1 READY held; G_D low on P0.6 (U_P off). An ADS1115 or U150 read that fails or is stale is **unknown**: it never grants or credits anything, the reading is unqualified and the run resets, and a Home Assistant diagnostic is raised. An inhibited charger therefore cannot produce a 'settled' run: a flat reading with charge blocked is not qualified. A missed or unqualified rest **resets the run** (N readings needed again).

Earliest declaration (fastest unit): the true rise over the 115 s of charge is ≤ DV + RES = 5.32 mV, so the charge current is ≤ I_settle = (DV + RES) × C / 115 s; if the guaranteed charge current is ≥ 2 × I_settle that is CV taper, and the OCV ≥ float min − settle gap, gap = I_settle × (ESR + path). The Must is scored from there.

| Room / cell °C | Life | C F | ESR Ω | settle gap mV | I_settle mA | min guaranteed I_CHG mA (BT1 top-off, RX 10 %) | CV implied? | settled OCV V | Must min from settled | margin s |
|---|---|---|---|---|---|---|---|---|---|---|
| 15 | eol | 428 | 0.222 | 9.4 | 19.8 | 103 | yes | 3.310 | 18.7 | +224 |
| 15 | new-max | 918 | 0.111 | 15.5 | 42.3 | 103 | yes | 3.304 | 44.7 | +1781 |
| 25 | eol | 476 | 0.140 | 8.7 | 21.9 | 103 | yes | 3.311 | 22.8 | +466 |
| 25 | new-max | 1020 | 0.070 | 15.3 | 47.0 | 103 | yes | 3.304 | 51.8 | +2206 |

Settled ⇒ CV in every case (guaranteed current ≥ 2 × I_settle). The Must margin is the EOL row. STAT steady LOW is a necessary condition only and is not credited in the bound (the BQ25173 has no current termination; STAT LOW only says VOUT > 98 % VREG).

**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power 0.670 W constant, output 0.536 W at η 0.80 (round 9: the single B-E1 floor; V_BR side: LED 265 cd/m² store cap 0.564 W less the throttled line branch); VIN at the pin 3.197 V at the start → **2.606 V** at the V_RES stop (burst minimum **2.344 V**); input current 0.210–0.257 A (+ burst 0.467 A). B-E1 must show η ≥ 0.80 at VIN 2.34–3.20 V, VOUT 3.00 V, POUT 0.536–1.511 W (bench gate; datasheet Fig 10-9 typical only).

**Cold-inhibited discharge (CO held off by the NTC override, discharge through the FET2 body diode, 0.8 V [E]):** occurs only while the NTC reads below the window-B cold edge (≤ 5.57 °C), i.e. a 0 °C room or a 5 °C room with no self-heating.

| Room / cell °C | min (CO on) | min (body diode) |
|---|---|---|
| 5 / 5 | 14.2 | 8.3 |
| 0 / 0 | 11.8 | 6.3 |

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

V_BR → TPS61023 (V_PRE 3.678–3.921 V; EN = VBR_OK) → BQ25173 (/CE: 4.7 k pull-up to V_PRE, low only through Q_CE1(G_C) in series with Q_CE2(PE2_C), interlocked off by G_D and P_D: charge only under the §6e grant; no separate /CE GPIO; /CE pull-up current 0.84 mA is in the branch draw) → fuse → cell+; return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path 256 mΩ. Headroom at the float: V_PRE min − float max = 0.268 V ≥ 0.255 V (OK). Overdischarge restart (DO off, charge through the FET1 body diode): V_PRE min − (VDL max + 0.8 V) = 0.423 V ≥ BQ25173 dropout (RON × I) 0.278 V (OK); body-diode dissipation ≤ 153 mW until VDL.
R_ISET 1.74 kΩ → I_CHG 154/172/192 mA [C]. Branch draw at the maximum, V_BR 3.30 V: 0.2697 A vs 0.2228 A available (DK, 1.232 W); the V_BR loop limits it where needed. Charge duty 57.69/60 (2 s rest + 100 ms observe per minute for the rest-OCV reading + 210 ms permit re-grant).

| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |
|---|---|---|---|---|
| DK (contract, 2 % TX) | 0.3746 | no | 154 | 154 |
| DK (contract, 2 % TX) | 0.3746 | yes | 119 | 132 |
| DK-RX D=0% | 0.4156 | no | 147 | 154 |
| DK-RX D=0% | 0.4156 | yes | 111 | 124 |
| DK-RX D=20% | 0.4905 | no | 132 | 145 |
| DK-RX D=20% | 0.4905 | yes | 95 | 108 |
| DK-RX D=100% | 0.7899 | no | 69 | 82 |
| DK-RX D=100% | 0.7899 | yes | 33 | 46 |

### 5b. Declarations and firmware rules (round 7, F5/F6)

- **Rest protocol (round 9, F6):** the charger stops only through the permit (/CE = Q_CE1(G_C) in series with Q_CE2(PE2_C)), so a rest is: (1) sample STAT on AIN2 (must be steady LOW over the last 1 s for a 'full' candidate); (2) stop CHG_CMD; (3) **observe the consumer off**: G_C low on U150 P0.5 (≤ t_off 268 ms after the last edge; charge continues meanwhile and is modelled as charging, not rest) plus one I²C read, budget T_OBS 100 ms after the stop is scheduled (the stop is scheduled t_off early, so the observed-off instant starts the rest); (4) rest 2 s; (5) read CELL±; (6) restart CHG_CMD: the grant needs n_on = 8 fresh edges (≤ t_on 160 ms), + consumer restart 50 ms [E/U] = T_REGRANT 210 ms. If G_C is not seen low within 368 ms the rest is unqualified (run reset) and a diagnostic is raised. Modelled as charge off for the last 2.1 s of every 60 s interval plus 210 ms after it (and 210 ms after the handoff): duty 57.69/60, integrated exactly; declarations happen only at a reading. The stop ≥ t_off also satisfies FW-HB4, so the restart re-arms the latch. est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.
- **V5** at a reading with the slowest estimate ≥ V5_fw (lower of the fixed table, max over EOL and new-max, and the in-situ C estimate −10 %). **Full** per §3.
- **Dark RX (FW-4 split):** D_pre = 2% below V5 (urgent-RX allowance: wake-word-free OTA/command fetches, bounded), D = 10 % from V5 to full, unrestricted after full.
- **Missed rest:** a rest that cannot run (urgent RX in the slot, ADC error, a wake) is rescheduled ≤ 5 s after the blocking event; it resets the settled run. Every declaration is scored **+ one missed rest** (V5: + one cadence; full: + 3 × 60 s) and + the 2 s break-before-make handoff (in the sequence: CHG_CMD starts 2 s after the session end or BT1 READY, charge from + 210 ms).
- **Wakes** restart every target by definition (a wake is a new session).
- **BT1 first (L-E, F5):** BT1 empty → store /CE high until BT1 READY. BT1 READY worst case = 19.5 F (15 F + 30 %) × 2.420 V / 40 mA = 1179.7 s + HU14 admission 2.3 s + one HU cadence 10 s = **1192 s (19.87 min)** [C/S]. Handshake: firmware sees HU READY (HU3), waits 2 s, then sets store /CE low. **READY lost** (MODE = 1 or HU13 expiry) → firmware stops CHG_CMD at once (store /CE high ≤ T_OFF, so BT1 and the store may overlap for ≤ T_OFF → #8), BT1 priority, the (c) clock pauses; re-entry (BT1 2.292 → 2.420 V + dwell + cadence) ≤ 75 s per event [C]. **Reset:** the store charger is off until a fresh CHG_CMD re-arm (§6e); BT1 charges by default (CHG_INH defaults to charge-allowed, #10 rev 7).

| Cell °C | table: V5 / V15 (info) | EOL in-situ | new-max in-situ |
|---|---|---|---|
| 25 | 2.836 / 3.113 | 2.836 / 3.113 | 2.765 / 2.916 |
| 15 | 2.904 / 3.205 | 2.904 / 3.205 | 2.827 / 2.991 |
| 7 | 2.981 / 3.304 | 2.981 / 3.304 | 2.897 / 3.074 |
| 5 | 3.004 / 3.332 | 3.004 / 3.332 | 2.919 / 3.099 |

### 5c. Recharge sequences (F5, F6)

Targets: (a) end of a 15 min session → V5 ≤ 12 min; (b) → full ≤ 60 min; (c) firmware cut-off (V_END, OCV ≥ 2.500 V) → V5 ≤ 45 min, counted from BT1 READY when BT1 is also empty. **Each needs ≥ 60 s margin on the scored time** (raw declaration + one missed rest). Cell = room and room + 2 K, EOL and new-max, window B, FW-4 split.

| Room °C | Cell °C | Life | session-end OCV | (a) raw / scored min | (b) raw / scored min | (c) raw / scored min | margins (a)/(b)/(c) s | IC trip → V5 (info) | pass ≥ 60 s |
|---|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 2.915 | 1.0 / 2.0 | 43.0 / 46.0 | 23.0 / 24.0 | 598 / 838 / 1258 | 32.0 | ✓ |
| 25 | 25 | new-max | 3.127 | 1.0 / 2.0 | 47.0 / 50.0 | 39.0 / 40.0 | 598 / 598 / 298 | 59.0 | ✓ |
| 25 | 27.0 | eol | 2.915 | 1.0 / 2.0 | 43.0 / 46.0 | 23.0 / 24.0 | 598 / 838 / 1258 | 32.0 | ✓ |
| 25 | 27.0 | new-max | 3.127 | 1.0 / 2.0 | 47.0 / 50.0 | 39.0 / 40.0 | 598 / 598 / 298 | 59.0 | ✓ |
| 15 | 15 | eol | 2.864 | 6.0 / 7.0 | 43.0 / 46.0 | 24.0 / 25.0 | 298 / 838 / 1198 | 32.0 | ✓ |
| 15 | 15 | new-max | 3.106 | 1.0 / 2.0 | 47.0 / 50.0 | 42.0 / 43.0 | 598 / 598 / 118 | 60.0 | ✓ |
| 15 | 17.0 | eol | 2.875 | 4.0 / 5.0 | 43.0 / 46.0 | 24.0 / 25.0 | 418 / 838 / 1198 | 32.0 | ✓ |
| 15 | 17.0 | new-max | 3.110 | 1.0 / 2.0 | 47.0 / 50.0 | 41.0 / 42.0 | 598 / 598 / 178 | 59.0 | ✓ |

Worst margins at the 60 s cadence: (a) 298 s, (b) 598 s, (c) 118 s → **all ≥ 60 s**.

**Double-empty start (F5):** BT1 READY ≤ 19.87 min (worst), then (c) as above from READY. Store V5 from the start ≤ 19.87 + 43.03 = 62.9 min (info). UX: in that window a wake runs line-only (dimmed, 'Saving power'); HVAC control is ready at BT1 READY.

**Re-entry sensitivity (F5):** one BT1 READY loss during (c) pauses it and adds ≤ 75 s: worst (c) margin +43 s (below 60 s: a READY loss is a wake-class event and restarts (c), recorded as a rev-10 assumption). Rev-10 overlap assumption (round 9): after a READY loss BT1 and the store can both charge for ≤ T_OFF (§6f); outside that window store /CE is high while BT1 charges below READY. The overlap bound goes to #8.

**Option B at 5 °C:**

| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min (raw) |
|---|---|---|---|---|
| 5 | 0 | 5 | blocked | ∞ |
| 5 | 2 | 7 | enabled | 26.0 |
| 5 | 4 | 9 | enabled | 25.0 |
| 0 | 2 | 2 | blocked | ∞ |
| 0 | 4 | 4 | blocked | ∞ |

Window B charges only above its worst rising edge **5.57 °C** (cell). **No-charge floor (F8):** charging is guaranteed blocked below **3.01 °C** (the lowest edge over all tolerances, falling) and guaranteed allowed above 5.57 °C; between them it depends on the unit and the direction. In a steady 5 °C room charging needs ≥ 0.57 K of powered rise (inside the ruled 2 K minimum, an estimate until TH2); with no rise the 10 min Should is met on carried-over charge.

## 6. Protection numbers (F1–F4)

Architecture (round 9): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = DISCH, RILIM 825 Ω, FLT diagnostic) → TPS63802 VIN; BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO, via R_DO 2.2 kΩ; Q_K override) → FET2 (CO, via R_G 100 kΩ; Q_OV override) → EB− = GND. Cell-domain kill chain: **BST2** (TLV3012B on R3), **UVK** (TLV3012B), **LOT-S/LOT-I** (2 × TLV7031) on two reservoirs → series chain FETs → trip nodes T1/T2 → **Q_K1/Q_K2**, with an AUP1G74 + RC hold holding the chain open for tw, then retry; any comparator or reservoir loss trips (§6c). FET2 permit: **Q_OV** held off only while **Q_EN1** (NTC_OK) is on **and** (**Q_EN2** (G_C, charge) **or Q_EN3** (G_D, discharge, round 8 F1)) is on.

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

**Charge permit (F1): series enables, not a wired-AND.** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever its gate node BLOCK is high; BLOCK has a 100 kΩ pull-up to V_BR (round 9). BLOCK is pulled low only through **Q_EN1 in series with (Q_EN2 ∥ Q_EN3)** (DMN2041L-7 each): Q_EN1 gate = NTC_OK (TLV7042 open-drain, 100 kΩ to 3V3: high = in window), Q_EN2 gate = G_C (the store charge grant, §6e, 10 kΩ pull-down), **Q_EN3 gate = G_D** (the discharge grant; round 8, F1: in 7b FET2 stayed off during a permitted discharge, so the session ran through the FET2 body diode; now FET2 follows CO in a session and the Must uses the FET-on path). Reverse feed during a session is still stopped by the IC VCU (CO off), OCV ≤ the bound above; the store charger is off in a session (break-before-make, §6e). A permit needs NTC_OK and a grant actively high; high-Z, reset, a missing pull-up or a lost 3V3 all read as blocked. Firmware reads NTC_OK back on a U150 expander bit [#10] and checks it against its own NTC reading.

| Condition | NTC_OK | CHG_P | BLOCK | FET2 (charge) | Note |
|---|---|---|---|---|---|
| Normal charge, in window, charge granted | high | G_C high | low | follows IC CO | — |
| **Discharge granted, in window (round 8, F1)** | high | G_D high (Q_EN3) | low | **on (follows IC CO)** | Must path: FET pair on, no body-diode drop |
| Discharge granted, out of window (cold) | low | G_D high | high | off: discharge through the FET2 body diode | L-C exception (§3 cold table); hardwired cold-charge inhibit kept |
| Out of window | low | any | high (V_BR) | off | hardwired |
| Firmware off / reset / GPIO high-Z | any | low (pull-down) | high | off | — |
| 3V3 lost, V_BR up | low (no pull-up) | low | high | off | — |
| V_BR lost | — | — | no pull-up | follows IC CO | no charge source exists (all V_BR-derived) |
| Q_EN1 or Q_EN2 shorted | — | — | needs the other | single enable left; /CE and IC VCU remain | readback catches Q_EN1 vs NTC |
| Q_EN3 shorted | — | — | low whenever NTC_OK | FET2 allowed in window at any time; /CE (charge off unless granted) and IC VCU remain | latent; production test |
| Q_EN3 open | — | — | high in sessions | session through the body diode (round-7 behaviour); ends early at the firmware cut-off | firmware sees runtime short; safe |
| Q_OV open | — | — | — | follows IC CO | IC VCU/VCIOV + /CE remain (TPS61023 EN not credited); FW detects charge with CHG_P low |
| Q_OV shorted | — | — | — | always off | charge lost (safe); FW sees no rise → service |

### 6b. Discharge side and sensing (F2)

- Normal maximum store current: 0.305 + burst 0.554 = **0.858 A** (η 0.80, 2.50 V − 0.3 V). Port ILIM min 1.088 A (+27%); discharge-OC min 1.107 A (+29%).
- **ADC ranges (corrected):** CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V wrt GND, offset dividers with the offset taken ratiometrically from the ADS7953 REF; 1.16 mV per LSB referred. Error: relative 0.45% (REF3125 0.2 % [U] + drift 0.1 % [U] + divider 0.1 % [E] + gain 0.05 % [S]); absolute 7.5 mV (CELL+ offset + INL 5 LSB [S] + 0.2 mV; CELL− auto-zeroed at each dark rest, drift since the zero 1.0 mV [E] + gain on ≤ 84 mV). Cell V = CELL+_S − CELL−_S.
- **Thresholds:** V_END set 2.520 V (ceil to mV; true ≥ 2.5002 V); V_DECL_FULL 3.270 V; V_RES 2.57 V (stop band 2.551–2.589 V).
- **The dip vs the drift:** the 210 ms response bounds only the OCV drift (≤ 1 mV). The TX-burst dip is covered by evaluating V_END on the predicted burst minimum (steady reading − 1.20 A × (ESR(EOL, NTC T) + path max)) and by the 1 kHz min-hold; the cell never sees a burst-min below 2.500 V in normal service.
- **CELL−_S is a fail-safe input, not a classifier.** Normal band: −(I_max × (R3 + FETs) + abs) … +abs. **Any** reading outside it → fail-safe at once: U_P OFF, /CE high, CHG_P low. Diagnosis afterwards uses rest readings only (U_P OFF, chargers off): CELL−_S back to 0 within tw max → a kill-chain or OC event; held at ≈ −V_cell → UV / IC power-down; positive → overcharge. The ambiguous OC vs UV indications are therefore never acted on differently in the first 210 ms.
- **Observability:** CELL−_S is scanned at ≥ 100 Hz in every state. A BST2/UVK trip holds FET1 off for tw ≥ 2205 ms, i.e. ≥ 220 consecutive samples: every hardware trip is seen (the 23 µs pulse no longer needs to be).
- **Latch policy:** a trip with U_P OFF (pack-region signature: current with no legitimate load path) → NVS latch at once. A trip with U_P ON (downstream) → one retry after a confirming rest reading and V5, then NVS latch. The latch is read at boot before any enable; if the NVS write fails, a RAM latch blocks every enable for that boot. **Honest limit:** the NVS latch stops firmware re-enables only. The hardware keeps retrying every tw (the C_H/R_H hold timer) whatever firmware does; that hiccup is bounded in §6c, not by the latch.
- **U_P minimum VIN (round 8, F5).** U_P (TPS22950) has no UVLO and VIN min 1.8 V [S]. Floor = UVK fall min 2.256 V − I × (fuse max + R3 max + FET pair + 0.020 Ω copper out and back = 284 mΩ) [C]:

| Current | Basis | VIN floor | vs 1.8 V | Duration |
|---|---|---|---|---|
| ILIM max 1.81 A | [S/C] | 1.741 V | ✗ (not credited) | ≤ tDIOV1 max 128 ms: ILIM max > VDIOV1 max current, the IC opens |
| VDIOV1 max current 1.32 A | [S/C] | 1.881 V | ✓ | sustained (highest current the IC lets persist) |
| normal max 0.86 A | [S/C] | 2.012 V | ✓ | sustained |

Below 1.8 V U_P's behaviour is not credited; BST2, the IC OC and UVK act on current or terminal independently of U_P. **Transient floor:** the lowest legitimate burst-min is V_WORK 2.500 V (firmware ends the session there) vs the UVK release max 2.378 V: 122 mV. **Bench E-8:** dip the terminal to 1.741 V (the ILIM-max VIN floor) for the UVK response time and confirm U_P either stays on or turns off and **recovers** (re-enables cleanly on the next G_D grant with no latch-up); a fail is a hold on U_P, not a protection gap. **PACK+ observation:** PACK+ → 1 MΩ / 1 MΩ divider → ADS1115 (0x49) AIN0 [#10 handoff]; firmware compares PACK+ with CELL+_S − I·R_path to see a fuse/FET drop. Diagnostic only, **not credited** in any bound (round 9).

**Excursion table (firmware failed), terminal before UVK acts and the UVK response:**

| Load | Cell | ESR Ω | OCV V | Terminal (no UVK) V | UVK trips? | Response µs | Terminal after | VDD ≥ 1.5 V |
|---|---|---|---|---|---|---|---|---|
| normal max | EOL 25 °C | 0.140 | 2.500 | 2.380 | no (≥ fall min) | — | 2.380 | yes |
| normal max | EOL 25 °C | 0.140 | 2.455 | 2.335 | no (≥ fall min) | — | 2.335 | yes |
| normal max | EOL 5 °C | 0.352 | 2.500 | 2.198 | yes | 348 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 5 °C | 0.352 | 2.455 | 2.153 | yes | 283 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 0 °C | 0.443 | 2.500 | 2.120 | yes | 278 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 0 °C | 0.443 | 2.455 | 2.075 | yes | 246 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 25 °C | 0.140 | 2.500 | 2.315 | no (≥ fall min) | — | 2.315 | yes |
| OC max 1.32 A | EOL 25 °C | 0.140 | 2.455 | 2.270 | no (≥ fall min) | — | 2.270 | yes |
| OC max 1.32 A | EOL 5 °C | 0.352 | 2.500 | 2.036 | yes | 230 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 5 °C | 0.352 | 2.455 | 1.991 | yes | 209 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 0 °C | 0.443 | 2.500 | 1.916 | yes | 207 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 0 °C | 0.443 | 2.455 | 1.871 | yes | 193 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.500 | 2.246 | yes | 531 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.455 | 2.201 | yes | 335 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 5 °C | 0.352 | 2.500 | 1.862 | yes | 201 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 5 °C | 0.352 | 2.455 | 1.817 | yes | 188 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 0 °C | 0.443 | 2.500 | 1.697 | yes | 187 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 0 °C | 0.443 | 2.455 | 1.652 | yes | 178 | OCV (FET1 off 2205 ms) | yes (C1 holds, τ 0.7 ms) |

Residual (E-8, conservative): during the UVK response (≤ the times above) the terminal may sit below 2.2 V; with FET1 off it returns to the OCV. The cell is never held below the UVK band.

### 6c. Fault coverage, clearing and containment (F3, F4)

**Kill chain (round 9, ruling 3: fails to TRIP on supply loss).** Two reservoirs from cell+ Kelvin: **V_B1** (R_B1 1.0 kΩ, C_B1 22 µF) powers BST2 (TLV3012B), LOT-S (TLV7031), U_A (LPV821), the hold block (AUP1G74 + hold TLV3012B) and the T1 pull-up; **V_B2** (R_B2 1.0 kΩ, C_B2 22 µF) powers UVK (its own TLV3012B with its own internal REF), LOT-I (TLV7031), IDLE_SEL/BYP and the T2 pull-up. No package and no supply is shared between BST2 and UVK, or between the two LOT channels. Every comparator is **'OK = high'** (push-pull) and drives the gate of one N-FET in a **series chain** S → Q_H → Q_BST2 → Q_UVK → Q_LOTS → Q_LOTI (∥ Q_BY) → VSS (DMG1012T, 10 MΩ gate pull-downs). Trip nodes **T1** (1.00 MΩ to V_B1) and **T2** (1.00 MΩ to V_B2) join S through a BAT54C (anodes T1/T2, common cathode S); T1 drives **Q_K1**, T2 drives **Q_K2** (DMG1012T), each able alone to pull FET1's gate to VSS against DO through R_DO 2.2 kΩ. Chain closed: T1, T2 ≤ VF(BAT54C at ~3.4 µA) ≤ 0.25 V [E] < Q_K VGS(th) min 0.5 V [S]. **Any** chain FET off (a trip, or its comparator output low) lets T1 and T2 rise.

**Supply loss trips (ruling 3).** TLV3012B: during tON and whenever its supply is below 1.65–1.8 V the push-pull output is **LOW** [S SBOS300C §9.4.5]; TLV7031 output ≤ its own supply. So: V_B1 lost (open R_B1, shorted C_B1, package short on V_B1) → BST2's output low → Q_BST2 off → T2 (powered from V_B2) rises → **Q_K2 kills**. V_B2 lost → UVK low → Q_UVK off → T1 rises → **Q_K1 kills**. A shorted output or an unpowered comparator therefore opens the chain instead of masking it; there is no diode-OR and no node that one short can hold low. D_Q, U_T (LVC1G123), the TLV7034 quad and D_OR1–4 are removed.

**Timing (no VOH assumption).** Comparator output falls → chain FET off (≤ 1 µs [E]) → T rises through R_T 1.00 MΩ (+1 %) into C_T ≤ 100 pF (Q_K Ciss 60.7 pF typ + BAT54C + stray [E]) from 0.25 V to **1.8 V, the VGS at which DMG1012T RDS(on) ≤ 0.7 Ω is specified** [S] (not just VGS(th)) → FET1 gate discharged (≤ 1 µs [E]). chain_t = **142 µs** at the lowest reservoir 2.315 V (VDL min − 25 µA × 1 k), 70 µs at 3.4 V [C]. Round 8 claimed 1.6 µs from a TLV7034 VOH that SLVSE13J does not specify at low V_B; round 9 uses only the passive R_T·C_T rise. The slower chain is carried into every response and the fuse I²t below.

**DO contention:** with Q_K at VGS ≥ 1.8 V, DO sources ≤ 3.784 V / (RDOH min 2.5 k + R_DO 2.2 k) = **0.81 mA**; Q_K VDS ≤ 0.56 mV (RDS(on) ≤ 0.7 Ω at VGS 1.8 V [S DMG1012T]) ≪ FET1 VGS(th) min 0.7 V: FET1 is held fully off by a FET that is specified on, not merely past its threshold.

**Hold-off (retry timer).** AUP1G74 on V_B1: CLR = 1 nF from FET1's gate G1 into 100 kΩ to V_B1 with a BAT54S clamp; any G1 falling edge (Q_K, or the IC's own DO) clears Q → Q_H off → chain open → T1/T2 stay high → FET1 held off. Q̄ charges C_H (10 µF X7R) through R_H 1.00 MΩ 1 %; the hold TLV3012B (IN+ = C_H, IN− = REF) clocks the flip-flop (D = V_B1) → Q = 1 → retry; a BAT54 empties C_H when Q̄ falls. **tw = 2.20–10.09 s** (min: R −1 %, C_H −10 % tol −15 % temp −25 % DC bias, Q̄ at VCU max, threshold REF min − VOS + hys min/2; max: R +1 %, C_H +15.5 %, Q̄ = V_B1 min − 0.1 V, threshold REF max + VOS + hys max/2, C_H insulation 50 MΩ as a Thevenin load) [C/S/E]. Edge capture: CLR needs ≥ 1.61 V below V_B1 (VIL 0.7 V); G1 falls by ≥ VDL min and the 1 nF/100 k differentiator (τ 100 µs) against a ≤ 2.2 µs fall passes ≥ 2.31 V (✓) [C/E; EL-2, B-S3]. Q stuck 0 = permanent hold (safe, visible); Q stuck 1 = no hold-off (hiccup at chain speed; latent, B-S3 at production; IC and fuse remain). The hold timer is hardware only; no diagnostic or NVS state is needed for the retry.

**Reservoirs.** τ = 1 kΩ × 22 µF = 22 ms. Draw per reservoir ≤ 25 µA (V_B1: TLV3012B ×2 7.2 µA + TLV7031 0.9 + LPV821 1.2 + AUP1G74 0.9 + T1 3.8 + LOT string/gain ≤ 5; V_B2: TLV3012B 3.6 + TLV7031 0.9 + T2 3.8 + R_G2/BYP ≤ 2.5) [S/C] → drop ≤ 25 mV; V_B ≥ 2.315 V ≥ 1.8 V (TLV3012B) during any hold (FET1 off, terminal = OCV ≥ VDL min). During a fault pulse (terminal collapsed for ≤ chain + response ≤ 200 µs) each C_B loses ≤ 21 mV ✓. A collapse long enough to drain a reservoir is itself a trip (supply-loss rule above).

**Remaining latent single point:** a PCB short from node S to VSS holds both T1 and T2 low and masks every comparator trip (a T1 or T2 short masks one side only; the other Q_K still kills). Mitigation: layout rule **L-T** for #10 (S, T1, T2 on an inner keep-out with no VSS copper within 0.5 mm, guard to V_B, conformal-coat exclusion noted) and production test **B-S1** (each comparator forced through its input, FET1-off observed). The protection IC (VSHORT/VDIOV1/VDL) and the fuse remain independent.

**Coverage sweep (F3).** Pack-region fault of resistance R_f from PACK+ (or the converter input) to GND, every cell state, V0 at float max / V_END / VDL max. Detection uses the **least favourable** values (R3, FETs, fuse at max; trips at their max): I = V0/(ESR + R_ext,max + R_f), terminal = V0 − I·ESR. Covered if: **B** I·R3 min ≥ BST2 trip max; **U** terminal < UVK fall min 2.256 V; **S** terminal ≥ UVK fall min (IC VDD ok) and I·R3 min ≥ VSHORT max (≤ 560 µs); **O** … ≥ VDIOV1 max (≤ 128 ms). Else **R** = residual.

Key (round 7b): **L** = LOT catches it in both modes (idle threshold and session threshold), time = the slower; **Li** = LOT idle threshold only (U_P OFF; during a granted session this point is a session residual until DISCH_P falls, §6c-L). LOT times are fault onset → FET1 off (τ_D max, amplifier, tPD, chain).

| Cell | V0 | R_f 0 Ω | R_f 0.03 Ω | R_f 0.1 Ω | R_f 0.3 Ω | R_f 0.5 Ω | R_f 0.75 Ω | R_f 1 Ω | R_f 1.5 Ω | R_f 2 Ω | R_f 3 Ω | R_f 5 Ω |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | B 147 µs | B 147 µs | B 147 µs | B 163 µs | B 164 µs | B 165 µs | S 560 µs | O 128 ms | O 128 ms | L 105 ms | L 294 ms |
| new, ESR min [E] | 2.500 | B 147 µs | B 147 µs | B 147 µs | B 164 µs | B 167 µs | O 128 ms | O 128 ms | O 128 ms | L 65 ms | L 106 ms | L 302 ms |
| new, ESR min [E] | 2.455 | B 147 µs | B 147 µs | B 163 µs | B 164 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 65 ms | L 107 ms | L 302 ms |
| new, ESR max | 3.411 | B 147 µs | B 147 µs | B 147 µs | B 163 µs | B 164 µs | B 166 µs | S 560 µs | O 128 ms | O 128 ms | L 105 ms | L 294 ms |
| new, ESR max | 2.500 | B 147 µs | B 147 µs | B 163 µs | B 164 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 65 ms | L 107 ms | L 302 ms |
| new, ESR max | 2.455 | B 147 µs | B 147 µs | B 163 µs | B 164 µs | U 559 µs | O 128 ms | O 128 ms | O 128 ms | L 65 ms | L 107 ms | L 303 ms |
| EOL 25 °C | 3.411 | B 147 µs | B 147 µs | B 147 µs | B 163 µs | B 164 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 105 ms | L 294 ms |
| EOL 25 °C | 2.500 | B 147 µs | B 163 µs | B 163 µs | B 164 µs | U 275 µs | U 347 µs | U 607 µs | L 48 ms | L 65 ms | L 107 ms | L 302 ms |
| EOL 25 °C | 2.455 | B 163 µs | B 163 µs | B 163 µs | B 164 µs | U 246 µs | U 287 µs | U 352 µs | L 48 ms | L 65 ms | L 107 ms | L 303 ms |
| EOL 15 °C | 3.411 | B 147 µs | B 147 µs | B 163 µs | B 163 µs | B 164 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 105 ms | L 294 ms |
| EOL 15 °C | 2.500 | B 163 µs | B 163 µs | B 164 µs | B 166 µs | U 210 µs | U 235 µs | U 282 µs | U 396 µs | L 65 ms | L 107 ms | L 302 ms |
| EOL 15 °C | 2.455 | B 163 µs | B 163 µs | B 164 µs | B 167 µs | U 197 µs | U 214 µs | U 251 µs | U 308 µs | U 433 µs | L 107 ms | L 303 ms |
| EOL 5 °C | 3.411 | B 163 µs | B 163 µs | B 163 µs | B 164 µs | B 168 µs | S 560 µs | O 128 ms | O 128 ms | L 64 ms | L 105 ms | L 295 ms |
| EOL 5 °C | 2.500 | B 164 µs | B 164 µs | B 164 µs | U 179 µs | U 188 µs | U 200 µs | U 213 µs | U 262 µs | U 308 µs | L 107 ms | L 303 ms |
| EOL 5 °C | 2.455 | B 164 µs | B 164 µs | B 165 µs | U 173 µs | U 180 µs | U 189 µs | U 199 µs | U 222 µs | U 266 µs | U 365 µs | L 304 ms |
| EOL 0 °C | 3.411 | B 163 µs | B 163 µs | B 164 µs | B 165 µs | U 439 µs | O 128 ms | O 128 ms | O 128 ms | L 64 ms | L 105 ms | L 295 ms |
| EOL 0 °C | 2.500 | B 164 µs | B 165 µs | B 168 µs | U 175 µs | U 181 µs | U 190 µs | U 199 µs | U 221 µs | U 265 µs | U 354 µs | L 303 ms |
| EOL 0 °C | 2.455 | B 164 µs | B 165 µs | U 164 µs | U 169 µs | U 174 µs | U 181 µs | U 188 µs | U 205 µs | U 223 µs | U 290 µs | L 304 ms |

**No residual on the 0–5 Ω grid in the idle mode or in a session** (44 former residual points now LOT-covered). The round-7 residual (1.5–5 Ω, ≤ 1.31 A, ≤ 3.43 W) is closed by LOT; the remaining bands are in §6c-L.

**Nuisance immunity:**

| Check | Legitimate worst | Trip min | Margin |
|---|---|---|---|
| BST2 vs U_P limit (ILIM max × R3 max) | 60.6 mV | 72.7 mV | 12.1 mV |
| BST2 vs U_P turn-on inrush (C_IN 53 µF / tON 0.55 ms, + normal max) | 39.6 mV | 72.7 mV | 33.0 mV |
| BST2 vs a U_P limit overshoot faster than tLIM 5 µs | [U] TI-4 | input RC 1 µs + tPD 20 µs ≥ 21 µs | proof obligation B-S2 / EL-2 |
| BST2 in charge (VINI negative) | < 0 | — | never trips |
| UVK vs the lowest legitimate terminal (V_END burst-min true) | 2.500 V | release ≤ 2.378 V | 122 mV |

**Proof obligations (F3):** EL-2 SPICE of BST2/UVK/LOT → chain FET → T1/T2 → Q_K1/Q_K2 → FET1, and the hold edge capture (AUP1G74 CLR from G1), with the TI TLV3012 model, at 2.2 V and 3.4 V reservoirs, with each reservoir collapsed in turn, low overdrive; TI-5 tPD at 20–100 mV overdrive; TI-2 CSD83325L ISM pulse width vs the response; B-S1 bench: bolted and soft pack-region shorts at EOL-equivalent ESR (added series R), cold; B-S2 bench: U_P turn-on into max C, TX bursts, no trip; X-ESR incoming ESR ≥ 0.5 × DC max. **Fallback** if TI-5 or EL-2 fails: a faster comparator with integrated reference (TLV4041-class [U]) in the same footprint position.

**Repetitive retry stress (F4)** — persistent pack-region short, hardware retries every tw min:

| Item | Value | Limit | Basis |
|---|---|---|---|
| Peak current (ESR min 0.5 × DC max [E], R_ext min, OCV bound) | 31.9 A | FET ISM 52 A [S] (pulse width TI-2) | [C/E; X-ESR] |
| Guaranteed interrupt bound, no ESR assumption (VCU max / R3 min) | 116 A | fuse breaking 200 A UL [S] | [C/S] |
| Response at the peak (overdrive ≫ 100 mV) | 146.4 µs | — | [S/C] |
| Longest covered response (B or U rows) | 607 µs | tw min 2205 ms | [C/E] |
| Duty | ≤ 2.8e-04 | — | [C] |
| Fuse I²t per pulse (worst row) | 0.1213 A²s | 22 % × 5.89 = 1.30 A²s (repetitive pulse derating [E]) | [C] |
| Fuse RMS | 0.235 A | In 1.6 A | [C] |
| FET pair average dissipation | ≤ 1.64 mW | — | [C] |
| Cell drain in hiccup: pulses + DO contention + hold R_H + standing | 1.91 + 0.81 + 0.0038 + 0.031 = **2.75 mA** | — | [C/S] |
| End state | OCV falls to VDL in ≈ 73 h (C new min, from float) → IC power-down (DO off), BST2 sees no current; UVK edges cannot recur without a load path | — | [C] |
| Charger feed into a PACK+ short (firmware alive) | ≤ 192 mA (BQ25173 CC; OCP 0.9–1.1 A not reached), ≤ 0.75 W; firmware stopping on a PACK+/CELL± signature is diagnostic only and **not credited** (round 9, F4: §5.4 PACK+ credit removed) | **residual → rev 10 (V19)** | [S/C] |
| Charger feed, firmware defect keeps CHG_CMD toggling (§6e P5; a hung MCU stops HB → /CE high ≤ t_off + 1 ms, §6e) | ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = the normal charger branch (V3) | **residual → rev 10 (V19)** | [C] |
| Charger feed, BQ25173 pass shorted | ≤ I_OS max 0.459 A at V_BR (≤ 1.61 W) until U90 OS / firmware | rev-9 bound | [S] |

### 6c-L. LOT: low-trip channel on R3 (round 9: two TLV7031, series chain, Q_BY bypass)

**Why not a plain current threshold.** The worst legitimate filtered session current is 0.356 A (η 0.80, the 265 cd/m² store cap, ACT + BT1 top-off, TX bursts through τ_D); with the 15 % margin a current-only threshold sits at ≥ 0.410 A. A 5 Ω fault at VDL max, EOL 0 °C draws only 0.430 A. The session load is constant-power and the fault is resistive, so LOT compares **current against the cell voltage** (R_th = V/I at every state of charge).

**Round 9 changes (ruling 2, F2: no common cause).** Round 8 put UVK and both LOT channels in one TLV7034 and gated the idle channel with an AUP1G08 into a diode-OR node; one package or one stuck output could take out several channels. Round 9: **LOT-S and LOT-I are two separate TLV7031** on different reservoirs (LOT-S on V_B1, LOT-I on V_B2), UVK has its own TLV3012B on V_B2, and each comparator drives its own series chain FET (§6c). The idle channel is no longer gated by logic: during a permitted session **Q_BY** (DMG1012T) is switched on across Q_LOTI, so a LOT-I trip cannot open the chain. The bypass is driven through two inversions from G_D: Q_INV (gate = G_D, permit domain) pulls IDLE_SEL low → Q_INV2 off → BYP rises through 10 MΩ to V_B2 → Q_BY on. Every failure of that path either leaves LOT-I armed (most sensitive) or is the Q_BY-short row in the FMEA. The 0.1 % string, the full tolerance stack and the 5 % detection overdrive are unchanged from round 8.

**Circuit (cell domain, VSS = cell−; supply V_B1 or V_B2 as stated):**

| Ref | Part | Function | Key values |
|---|---|---|---|
| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R 0603 | delay on VINI | τ_D 74–126 ms [C/E] |
| U_A (V_B1) | TI LPV821DBVR (SNOSD36A) | zero-drift gain, G = 1 + 1.00 MΩ/10.0 kΩ (0.1 %) = 101 (±0.32%) | VOS ≤ 10 µV, IQ ≤ 0.79 µA (25 °C) [S], VS 1.7–3.6 V (abs 4.0 V) [S] |
| R_T / R_M / R_B, C_K | 1.330 MΩ / 1.560 MΩ / 100 kΩ, 0.1 % 25 ppm/K; 100 nF C0G at the session tap | session tap (R_M + R_B) and idle tap (R_B) of cell+ Kelvin | k_s 0.5544–0.5560; k_i 0.03334–0.03355; τ_V 69–79 ms |
| U_LS (V_B1), U_LI (V_B2) | 2 × TI TLV7031DBVR (SLVSE13J) | LOT-S / LOT-I; IN+ = taps, IN− = U_A out (output high = OK) | VIO ≤ 8 mV, hys 3–25 mV (bound [E]), ICC ≤ 0.90 µA, push-pull; tPD typical only → 20 µs bound [E] |
| Q_LOTS, Q_LOTI | DMG1012T, 10 MΩ gate pull-downs | series chain FETs (§6c) | off when the comparator output is low or unpowered |
| Q_INV, R_S, R_G2, C_G | DMN2041L-7 (gate = G_D) / 22 Ω / 470 kΩ to V_B2 / 22 µF X7R 0805 | IDLE_SEL | dump + bypass ≤ 1.64 ms after a grant; re-arms 0.74–18.22 s after G_D falls (Q_INV2 Vth 0.5–1.0 V) | static high margin ≥ 283 mV over Q_INV2 Vth max at the lowest V_B2 [C/E] |
| Q_INV2, R_BYP, C_BYP, Q_BY | DMG1012T / 10 MΩ to V_B2 / ≤ 100 pF [E] / DMG1012T across Q_LOTI | BYP: Q_BY on only while IDLE_SEL is low | BYP rise ≤ 0.57 ms to Vth max 1.0 V [C/E] |
| C_H, R_H, U_H | 10 µF X7R / 1.00 MΩ / TLV3012B + AUP1G74 on V_B1 | hold-off for every kill-chain trip (§6c) | tw 2.20–10.09 s [C/S/E; B-S3] |

Fail-safe direction: G_D low, missing, or V_SYS off → Q_INV off (gate pull-down) → IDLE_SEL high → Q_INV2 on → BYP low → Q_BY off → **LOT-I armed (most sensitive)**. Q_INV open, or Q_INV2 short → LOT-I armed in sessions too → trips on the first session (store lost, safe, visible). Q_INV short, C_G short, Q_INV2 open or Q_BY short → LOT-I bypassed always → session channel only (latent; B-L1 idle case at production). LPV821 is inside 1.7–3.6 V from UVK to the float max 3.411 V; above 3.6 V only in the overcharge-fault rows (≤ 3.784 V < 4.0 V abs max), where LOT is not credited. Charge current makes VINI negative: U_A sits at its low rail, LOT is discharge-only by construction.

**A stuck LOT output cannot mask BST2 or UVK (F4).** Each comparator drives only its own series FET. Stuck **low** (or unpowered) → its FET off → chain open → T1/T2 high → Q_K kills: FET1 held off (store lost; safe; firmware sees DO-off with the IC normal). Stuck **high** → its own FET stays on; the other series FETs still open the chain on their own trips. There is no shared node a LOT output can hold, so neither case masks BST2 or UVK.

**Thresholds (fault current that trips the LOT channel, A; earliest = false-trip side, latest = detection side) [C]:**

| Terminal V | Session earliest | Session latest | Session R_th Ω (latest) | Idle earliest | Idle latest | Idle R_th Ω (latest) | Worst normal filtered I at this V |
|---|---|---|---|---|---|---|---|
| 2.256 | 0.367 | 0.408 | 5.52 | 19.5 mA | 31.1 mA | 72 | — (below the normal domain) |
| 2.500 | 0.407 | 0.452 | 5.53 | 21.9 mA | 33.7 mA | 74 | — (below the normal domain) |
| 2.800 | 0.456 | 0.505 | 5.54 | 24.9 mA | 37.0 mA | 76 | 0.322 A |
| 3.100 | 0.505 | 0.559 | 5.55 | 27.8 mA | 40.2 mA | 77 | 0.289 A |
| 3.411 | 0.556 | 0.614 | 5.55 | 30.9 mA | 43.5 mA | 78 | 0.262 A |

**False-trip analysis:**

| Case | Legitimate worst | Earliest trip | Margin | Basis |
|---|---|---|---|---|
| Session, steady + TX bursts (FW-TX1 10 ms / 200 ms through τ_D min 74 ms, 13.5% of the step); IN− dip through τ_V min (14.3%); 0/5/15/25 °C, new and EOL; η 0.80; burst-min ≥ 2.50 V | worst at 2.543 V, 25 °C: 0.356 A | 0.413 A | ×1.159 (≥ ×1.15) | [C] |
| Session start, idle channel (armed until Q_BY is on: ≤ 1.64 ms after the grant); filtered current then ≤ 10.2 mA incl. U_P/TPS63802 C_IN charge 180 µC over τ_D min; at 2.543 V | 10.2 mA | 22.4 mA | ×2.19 | [C/E] |
| Session start, session channel (always armed): rising load + inrush through τ_D min, max over 0–400 ms | — | — | ×1.17 | [C] |
| Session end: filtered current decays (τ_D max) below the idle earliest trip at 2.50 V before IDLE_SEL re-arms | decay ≤ 0.35 s | re-arm ≥ 0.74 s | ×2.1 | [C/E] |
| Charge → discharge switch (U_A leaves its low rail; no overshoot credit taken) | — | — | proof obligation EL-6 | [U] |
| Idle (U_P OFF): board standing draw + U_P ISD at 85 °C | 56 µA | 19.5 mA | ×352 | [S/C] |
| Charging (any mode) | VINI ≤ 0 | — | never trips | [C] |
| Below V_END (firmware failed to stop) | — | — | a trip here is a wanted second UV stop, not a false trip | design |
| Firmware defects: continuous TX, backlight above the 265 cd/m² store cap | may trip | — | trip = store off, line-only (safe direction) | design |

**Coverage edges (largest pack-region R_f that LOT still trips on, least-favourable values) and the hold-off:**

| Cell | V0 | Session edge Ω | Idle edge Ω | Fault-site W just above the idle edge | Response at 5 Ω (idle) |
|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | 5.30 | 78 | 0.149 | 11 ms |
| new, ESR min [E] | 2.500 | 5.26 | 74 | 0.084 | 11 ms |
| new, ESR min [E] | 2.455 | 5.26 | 74 | 0.082 | 11 ms |
| new, ESR max | 3.411 | 5.30 | 78 | 0.148 | 11 ms |
| new, ESR max | 2.500 | 5.26 | 74 | 0.084 | 11 ms |
| new, ESR max | 2.455 | 5.26 | 74 | 0.082 | 11 ms |
| EOL 25 °C | 3.411 | 5.30 | 78 | 0.148 | 11 ms |
| EOL 25 °C | 2.500 | 5.26 | 74 | 0.084 | 11 ms |
| EOL 25 °C | 2.455 | 5.26 | 74 | 0.082 | 11 ms |
| EOL 15 °C | 3.411 | 5.30 | 78 | 0.148 | 11 ms |
| EOL 15 °C | 2.500 | 5.26 | 74 | 0.084 | 11 ms |
| EOL 15 °C | 2.455 | 5.26 | 73 | 0.081 | 11 ms |
| EOL 5 °C | 3.411 | 5.30 | 78 | 0.147 | 11 ms |
| EOL 5 °C | 2.500 | 5.26 | 74 | 0.084 | 11 ms |
| EOL 5 °C | 2.455 | 5.26 | 73 | 0.081 | 11 ms |
| EOL 0 °C | 3.411 | 5.30 | 78 | 0.147 | 11 ms |
| EOL 0 °C | 2.500 | 5.26 | 74 | 0.084 | 11 ms |
| EOL 0 °C | 2.455 | 5.26 | 73 | 0.081 | 11 ms |

**Hold-off (bounded):** onset → FET1 off ≤ **304 ms** over every former-residual grid point (the slower of the two modes; idle mode alone ≤ 11 ms); then FET1 is held off for tw ≥ 2.20 s by the hold timer and retried. A persistent fault conducts ≤ 304 ms per ≥ 2.20 s: duty ≤ 12.1%; fault-site average, worst grid point (its own response × its own power) ≤ 0.245 W in a session, ≤ 0.0106 W idle (peak 3.43 W at 1.5 Ω), against the round-7 3.43 W continuous. Firmware sees every trip (CELL−_S ≥ 220 samples) and NVS-latches on the pack-region signature (U_P OFF); the hardware hiccup continues regardless, bounded as above, until the IC powers down at VDL.

**New residual bands (stated, not hidden):**

| Band | Mode | Bound | Ends | Basis |
|---|---|---|---|---|
| R_f > idle edge ≥ 73 Ω | any | fault-site ≤ 0.149 W (V0 max, ESR min) | cell discharge to VDL; firmware latch (CELL−_S) | [C] |
| session edge ≥ 5.26 Ω < R_f ≤ idle edge | **only while DISCH_P is granted** | fault-site ≤ 2.10 W (at the session edge, V0 max, least resistance; falls as 1/R_f above it); energy ≤ the session's store energy 2.7 kJ (C max, float → V_END) | DISCH_P falls (firmware V_END / session end, or permit fail-off ≤ 500 ms on a stale heartbeat) → idle threshold after ≤ 18 s → trip ≤ 304 ms | [C/E] |
| Fault masked by charge current (store charger feeding PACK+) | idle or session | cell supplies < the trip current; the charger supplies ≤ 192 mA (the existing charger-feed row, V19) | charge permit (fresh requests, fail-off), firmware charge-progress check (not credited) | [C] |

**FW-LOT (firmware, not credited):** during a session, if the measured cell current exceeds 1.3 × the expected P/V for > 1 s, end the session (DISCH_CMD stops) so the idle threshold applies; NVS-latch and report.

**Standing drain:** the LOT front end adds ≤ **5.04 µA** (typ 2.23) on the cell in the idle mode (U_A 1.18 [E: 25 °C max × 1.5], string 1.28, IDLE_SEL leakage 2.17, BYP 10 MΩ 0.38 [S/E]; the two TLV7031 are in prot_leak). In a session add R_G2 ≤ 7.3 µA and the gain network ≤ 3.4 µA. The whole round-9 protection block (prot_leak) is ≤ 31.2 µA max, typ 24.5 µA; round 8's U_T (20 µA max) is gone. Install-by in §6d.

**Proof obligations (LOT):** EL-6 SPICE (TI LPV821 + TLV7031 models) of the start/end transients and TX bursts at 2.5 V and 3.41 V, and the Q_BY bypass timing; B-L1 bench: resistive faults 1.5–100 Ω on PACK+ in both modes, EOL-equivalent ESR, cold, record trip time; B-L2 bench: 265 cd/m² (store cap) session with forced TX at the FW-TX1 cap and BT1 top-off at 2.5 V, no trip over 30 min; B-S3 bench: hold tw with the 10 µF C_H at 2.3 V and 3.4 V.

**Single-point residuals:** an S-to-VSS short masks every comparator (L-T, B-S1; §6c); a Q_K1 **and** Q_K2 open is a double fault. The IC's DO path (VSHORT/VDIOV1/VDL) is independent and remains, with the fuse behind it. Q_K shorted → FET1 held off (store lost, safe). FET1 shorted → no switch acts on the cell; U_P (downstream) and the fuse (pack region, ≥ 2 In) remain. R3 open → cell disconnected (safe). R3/VINI sense trace open → BST2 and IC OC blind; UVK still acts on the terminal; fuse.

**L-I (fused bypass, accepted) → #10 layout/insulation requirements:** **L-I-1** phase-2 DRC: net classes for unfused cell+ and the cell−/R3 island with custom clearance rules for C-2/C-3/C-6, checked in CI; **L-I-2** a pack-region short trigger fixture (B-S1); **L-I-3** cell tab sleeving (heat-shrink on the + lead) and Kapton under the can, inspected at assembly; **L-I-4** B-F2 fuse clearing bench test of the fused bypass at 0 °C EOL-equivalent. Pre-fuse cell+ shorts get **no fuse credit**: they are controlled only by C-1/C-2/L-I-3.

**FMEA (protection elements):**

| Element | Failure | Effect | Detection | Remaining protection |
|---|---|---|---|---|
| BST2 (U_B, V_B1) | no trip / output stuck high | bolted short not cut fast | none (latent; B-S1) | IC VSHORT where VDD holds; UVK; fuse |
| BST2 | output stuck low or unpowered | Q_BST2 off → T1/T2 high → FET1 held off | firmware: DO-off with the IC normal | safe (store lost) |
| UVK (U_U, V_B2) | no trip / output stuck high | IC VDD may collapse in a cold soft short | none (latent; B-S1) | BST2; LOT; IC; fuse |
| UVK | output stuck low or unpowered | Q_UVK off → FET1 held off | firmware | safe |
| V_B1 reservoir (R_B1 open, C_B1 short) | lost | BST2, LOT-S, hold outputs low → Q_BST2 off → T2 (V_B2) high → **Q_K2 kills** | firmware: DO-off | safe (ruling 3: supply loss trips) |
| V_B2 reservoir (R_B2 open, C_B2 short) | lost | UVK, LOT-I low → Q_UVK off → T1 (V_B1) high → **Q_K1 kills** | firmware: DO-off | safe (ruling 3) |
| Any chain FET (Q_BST2/Q_UVK/Q_LOTS/Q_LOTI) | open | chain open → FET1 held off | firmware | safe |
| Any chain FET | short | that channel cannot open the chain (latent); others still can | none (latent; B-S1 per channel) | the other channels; IC; fuse |
| Node S / T1 / T2 | S shorted to VSS | T1 and T2 held low: every comparator masked | none (latent; **L-T** layout rule, B-S1) | IC; fuse |
| Node T1 or T2 | shorted to VSS | one Q_K lost; the other still kills on any chain open | none (latent; B-S1 checks each Q_K) | the other Q_K; IC; fuse |
| BAT54C | one diode open | that T node floats high → its Q_K on → FET1 held off | firmware | safe |
| Q_K1 or Q_K2 | open | the other Q_K still kills | none (latent; B-S1) | other Q_K; IC; fuse |
| Q_K1 or Q_K2 | short | FET1 held off | firmware | safe |
| R_DO | open | FET1 gate floats to the 10 MΩ pull-down: off | firmware | safe |
| R_DO | short | Q_K fights DO directly: DO current ≤ VDD/RDOH min ≈ 1.5 mA; FET1 still off | — | safe |
| Hold (AUP1G74 / U_H / C_H) | Q stuck low or C_H short | Q_H off → chain open → FET1 held off permanently | firmware | safe |
| Hold | Q stuck high, or CLR edge missed | no hold-off: hiccup at chain speed (retry every response + recovery) | CELL−_S trip rate (B-S3 at production) | BST2/UVK/LOT still kill; IC; fuse |
| Q_H | short | as hold Q stuck high | as above | as above |
| LOT U_A or a TLV7031 | no trip / stuck high | that LOT channel lost; the band returns to the round-7 residual in that mode | none (latent; B-L1 at production) | the other LOT channel (session); BST2; UVK; IC; fuse |
| LOT TLV7031 | stuck low / unpowered | its chain FET off → FET1 held off | firmware | safe (store lost) |
| Q_INV / Q_INV2 / Q_BY | Q_INV open or Q_INV2 short | LOT-I armed in sessions → trips on the first session | firmware: store never discharges | safe (store lost) |
| Q_INV / Q_INV2 / Q_BY | Q_INV short, C_G short, Q_INV2 open or Q_BY short | LOT-I bypassed always → session channel only | none (latent; B-L1 idle case) | session coverage; BST2; UVK; IC; fuse |
| Permit package A (Q_CE1 + Q_IL1) | both short | /CE path loses G_C; Q_CE2 (PE2_C) still stops charge on reset/WDO; interlock still has Q_IL2 (P_D) | readback U150 P0.3/P0.5 | Q_CE2; IC VCU; BST2 |
| Permit package B (Q_CE2 + Q_IL2) | both short | /CE path loses PE2_C; Q_CE1 (G_C) still fails off on a stale heartbeat; interlock keeps Q_IL1 (G_D) | readback | Q_CE1; IC VCU |
| /CE pull-up 4.7 k | open | /CE floats to the BQ25173 internal pull-down → charge enabled whenever V_PRE is up (not fail-off) | firmware: STAT while CHG_CMD idle → service | IC VCU; BST2; charger limits (residual, B-PM test) |
| Charger pass short during a discharge | short | IC VCU turns CO off; line bounded by the throttle | STAT/ /PG | TPS61023 ILIM; fuse |
| C_D | open | no delay: TX bursts trip LOT in sessions | firmware: session trips | safe (store lost) |
| Fuse | open | store lost | firmware | safe |

### 6d. Storage, unpowered (F7): conditional install-by

Conditions (all must hold): stored at 0–25 °C (Stefan: room never below 0 °C or above 25 °C, powered or not); shipped at 2.95 ± 0.05 V (worst 2.90 V); new cell (C ≥ new min 680 F, × 0.75 at 0 °C = 510 F as the bound); cell leakage ≤ 70 µA (the 72 h datasheet value, used as a bound [S]); board draw ≤ LEAK_ON 46.5 µA (max values incl. the round-9 protection block 31.2 µA: 3 × TLV3012B, 2 × TLV7031, dividers, R_T1/R_T2, gate pull-downs, AUP1G74, Q_K IDSS, LOT front end) [S/C]. Typical board 29.7 µA [E]. Endpoints: VDL max 2.455 V (the **earliest** the IC can power down: first charge then needs the body-diode restart, still automatic) and 2.2 V (FW-LOW: refuse charge → service).

| Start | Leakage case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max (cell bound + board max) | 116.5 | 22.5 | 35.5 |
| 2.90 V | cell bound + board typical | 99.7 | 26.4 | 41.5 |
| 2.95 V | max (cell bound + board max) | 116.5 | 25.1 | 38.0 |
| 2.95 V | cell bound + board typical | 99.7 | 29.3 | 44.4 |

**Install-by (stated, round 9): 21 days** from the ship charge, conditional on all the conditions above (calculated 22.5 days ≥ 21 [C]) to VDL max, the earliest the IC can power down; to 2.2 V 35 days. The round-6b '43 days' used VDL nominal-class values and is withdrawn. A unit past install-by still restarts automatically down to 2.2 V; below that it needs service (FW-LOW, E-7b).

### 6e. Store permits: charge and discharge (round 9: fail-off by topology, ruling 1/2)

Round 8's permits shared packages between the directions (one SN74LVC08A quad for CL_C, CL_D, G_C and G_D; one AUP2G08 for PE2 and G2_D; one TPS3831) and relied on a NAND on V_BR for /CE. A single package fault could then hold a grant or defeat the interlock (review F1/F2). Round 9 builds **each direction from its own packages**, makes every consumer **pulled to OFF** by a passive part, and gates every consumer with that direction's reset/WDO signal PE2_X in **series** with the grant, so a single stuck output can no longer hold a consumer on through a reset or a WDO.

**Per direction X (C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD), all on V_SYS:**

1. **RESET_X:** TPS3831G33 (push-pull, valid from V_SYS 0.6 V, VIT− 3.003–3.126 V, td 120–350 ms, MR tied to V_SYS) [S SBVS193D]. **PE2_X = RESET_X ∧ WDO_rx** (SN74AUP1G08). WDO_rx = TPS3430 WDO with a 1 MΩ pull-down at the receiver (open or unpowered = asserted).
2. **Request:** HB_X → R_s 10 k / C_f 10 nF C0G → SN74AUP2G17 (Schmitt) → R_p 1 k → C_c 47 nF C0G → BAT54S pump → C_s 470 nF C0G ∥ R_b 470 k → **TLV3011B** (open drain: Hi-Z = idle during its own POR and below its supply range [S SBOS300C]) with R_h 2.0 M hysteresis and a 100 k pull-up → **NP_X** (high = idle) → SN74AUP1G14 → **P_X**.
3. **Fresh request after reset (hardware):** Q_PEI (gate PE2_X) holds N_X low while PE2_X is high; when PE2_X falls, N_X rises through 1 M and Q_SR empties C_s through 1 k. So every reset, brownout or WDO wipes the request store, and a grant needs ≥ 3 new heartbeat edges after release (no edge count survives a reset).
4. **Dead time:** R_d 100 k / C_d 470 nF X7R with a BAT54 reset diode → SN74AUP2G17 → **DD_X** (high = X idle ≥ t_dead).
5. **Arm latch:** SN74AUP1G74, CLK = P_X↑, D = DD_Y, PRE = V_SYS, **CLR = PE2_X ∧ NP_Y** (its own AUP1G08). A CLR release cannot set Q.
6. **Grant:** **G_X = Q_X ∧ P_X ∧ PE2_X** (SN74AUP1G11, 3-input AND), 10 k pull-down.

**Consumers (each pulled to OFF; each gated by G_X and PE2_X in series):**

- **/CE (charge):** 4.7 k pull-up to V_PRE = OFF. /CE goes low only through **Q_CE1 (gate G_C) in series with Q_CE2 (gate PE2_C)**, each gate with a 100 k pull-down. **Hardware interlock:** Q_IL1 (gate G_D) clamps Q_CE1's gate and Q_IL2 (gate P_D) clamps Q_CE2's gate, so a discharge grant **or** a discharge request blocks charge regardless of the charge logic. Packages (DMN63D8LDW dual): A = {Q_CE1, Q_IL1}, B = {Q_CE2, Q_IL2}; one package fault removes one series element or one clamp, never both of a pair.
- **BLOCK (FET2 gate driver Q_OV):** 100 k pull-up to V_BR = OFF; low only through Q_EN1 (NTC_OK) in series with (Q_EN2 (G_C) ∥ Q_EN3 (G_D)).
- **U_P TPS22950 ON and TPS63802 EN = G_D** (one net, 10 k pull-down). G_D already contains PE2_D (stage 6), so the converter and the port switch fall with RESET_D or WDO.

| Bound (worst case over tolerances) | Value | Basis |
|---|---|---|
| Comparator threshold on V_s, rising (idle → request) | 0.753–0.809 V | REF 1.223–1.260 V, VOS 9 mV, hys, 0.1 % divider, R_h + R_pu at V_SYS 3.003–3.6 V [S/C] |
| Comparator threshold, falling (request → idle) | 0.719–0.769 V | same [S/C] |
| V_s steady after an edge, slow / fast corner | 1.074 / 2.254 V | pump a = C_c/(C_c+C_s) ±5 %, period 16–20 ms [C/S] |
| Edges needed to grant (slow corner) | 8 | [C] |
| **t_on max** (HB start → P_X) | **160 ms** | n × 20 ms + 2 tPD (TLV3011 [E ×2]) + pull-up + logic [C/S] |
| Edges rejected with no bleed (fast corner) | 2 (V_s ≤ 0.681 V < 0.753 V) | [C] |
| **t_off max** (last HB edge, stuck high/low, pad released → P_X low) | **268 ms** | τ max × ln(V_ss max / fall min) + tPD [C] |
| Longest HB gap with no nuisance drop | 69 ms | firmware jitter allowance [C] |
| V_s with HB stuck high (C_c C0G insulation ≥ 10 GΩ into R_b) | ≤ 0.17 mV < 0.719 V | [S class/C] |
| Fast-toggle rejection: shortest half-period reaching VT+ | 69 µs (> 7.2 kHz never pumps) | [S/C] |
| **t_dead** (X idle → DD_X high) | **21.2–75.3 ms** | R_d C_d (X7R 0.75–1.10), VT+/VCC 0.522–0.763 [S/C/E] |
| Slowest consumer turn-off | 1.0 ms | table below [S/E/U] |
| **Break-before-make margin** (t_dead min − logic − slowest consumer) | **20.2 ms** (≥ 0 ✓) | [C] |
| C_s clear after PE2_X falls (N_X rise to Q_SR Vth max + 1 % residue) | 2.34 ms ≪ PE2 low ≥ 120 ms (TPS3831 td min / TPS3430 tRST min) | [S/C] |
| Fresh edges after any reset (from 22.5 mV, fast corner) | ≥ 3 | [C] |
| /CE with V_SYS collapsed (each series FET ≤ 250 µA at Vth) | ≥ 2.49 V ≥ VIH 1.3 V ✓; with the BQ25173 internal pull-down (≥ 1 M [E]) 3.66 V ✓ | [S/C/E] |

| Consumer | Turn-off after its driving signal falls | VIL / VIH | Pull to OFF and gating |
|---|---|---|---|
| BQ25173 /CE (Q_CE1 = G_C in series with Q_CE2 = PE2_C; 4.7 k pull-up to V_PRE) | ≤ 1.0 ms (FET gate 10 k x 22 pF (0.5 us); /CE rise 4.7 k x 40 pF x ln 10 = 0.4 us [C]; charge stop after /CE high not specified [U]: 1 ms [E; B-PM]) | 0.40 / 1.30 V | 4.7 k pull-up to V_PRE = OFF; both gates 100 k to GND; RESET_C via G_C and PE2_C |
| Q_EN2 / Q_EN3 in the BLOCK chain (G_C / G_D) | ≤ 1.0 ms (BLOCK rises via 100 k x Q_OV Ciss <= 2 nF, ln 10 = 0.46 ms [C]; bound 1 ms [E]) | 0.50 / 2.50 V | 100 k pull-up to V_BR = OFF; gates from G_C / G_D (10 k pull-downs) |
| U_P TPS22950 ON = G_D (10 k pull-down) | ≤ 1.0 ms (tOFF 15 us + tFALL 120 us typ at 3.3 V [S typ]; bound 1 ms [E; B-PM]) | 0.35 / 1.00 V | 10 k pull-down = OFF; RESET_D via G_D |
| TPS63802 EN = G_D (same net) | ≤ 1.0 ms (EN falling 0.97-1.03 V [S SLVSEU9D]; shutdown delay not specified [U]: 1 ms [E; B-PM]) | 0.97 / 1.13 V | 10 k pull-down = OFF; RESET_D via G_D |

**Required properties, with bounds at the consumer (lead ruling: fail-off ≤ 500 ms at the consumer):**

| # | Event | Mechanism | Bound at the consumer |
|---|---|---|---|
| P1 | HB stuck high, stuck low, pad released (reset, ROM, download) or missing | pump decays → P_X low → G_X low → consumer pulled OFF | ≤ 269 ms ✓ |
| P2 | **Stale command** (inputs older than T_stale) | FW-HB2 stops HB and withholds WDI | ≤ T_stale 200 ms + 269 ms = **469 ms ≤ 500 ms ✓**; backstop WDO ≤ 1.84 s |
| P3 | MCU hang (HB and WDI stop) | P1 | ≤ 269 ms ✓ |
| P4 | Fast toggling above 7.2 kHz | input RC + Schmitt | never grants |
| P5 | Slow autonomous toggling by a firmware defect | FW-HB1/HB5, WDI tied to fresh inputs | **residual**, stated; the cell's hardware protection still applies |
| P6 | Power-up | RESET_X low from V_SYS 0.6 V until VIT+ + td ≥ 120 ms → PE2_X low → C_s held empty, latch cleared, G_X low (3-input AND), Q_CE2 off | no grant before PE2 + ≥ 3 fresh edges (≥ t_on) |
| P7 | Power-down, brownout (V_SYS < 3.126 V max) | RESET_X low (≤ 50 µs typ [E]) → G_X low, Q_CE2 off, C_s cleared | ≤ 50 µs + 1 ms; below 0.6 V see P13 |
| P8 | **WDO assert (dominant)** | WDO_rx low → PE2_X low → G_X low (AND input), Q_CE2 off (series), CLR, C_s cleared | ≤ 1 µs + 1 ms ✓ |
| P8r | WDO release | C_s was emptied; the request must be rebuilt from ≥ 3 new edges; CLR release cannot set Q | **no re-grant without fresh re-arm (hardware)** |
| P9 | Brief brownout the MCU survives | as P8r | no re-grant without fresh edges |
| P10 | Both requested | CLR_C = NP_D low and CLR_D = NP_C low clear both latches; **and** Q_IL2 (P_D) blocks /CE in hardware | both off |
| P11 | 11 → 10 | both latches stay cleared; the survivor has no edge | no grant until the survivor restarts with the other idle ≥ t_dead |
| P12 | **Break-before-make** X → Y | Y arms only if DD_X high; plus the /CE interlock (G_D, P_D) | ≥ **20.2 ms** at the consumer ✓ |
| P13 | V_SYS below 0.6–0.8 V (logic undefined) | /CE: both series FETs below Vth → /CE ≥ 2.49 V (OFF) ✓. G_D net: 10 k pull-down, AUP Ioff ≤ 0.6 µA → ≤ 6 mV < TPS63802 EN 0.97 V and U_P VIL 0.35 V ✓. BLOCK: Q_EN2/Q_EN3 gates ≤ 6 mV → FET2 off ✓ | charge **and** discharge **off** |
| P14 | V_SYS off with V_BR / V_PRE up | as P13 | **off** ✓ |
| P15 | Single stuck output (any one part) | G_C stuck high → Q_CE2 (PE2_C) still opens /CE on reset/WDO, and P1 cannot fail off → **residual**: charge continues until reset/WDO (≤ TPS3430 tWD 1.84 s) or IC VCU; G_D stuck high → U_P/TPS63802 on until IC limits (residual, as round 8, B-PM); RESET_X or AUP1G08 stuck high → G_X still follows Q and P_X (P1 holds); latch stuck → P_X and PE2 still gate (P1 holds) | no single fault defeats both P1 and P8 for the same consumer; every residual is inside the cell's hardware limits |

**Firmware rules (handed to firmware via #10):**

- **FW-HB0.** Start HB only after reading PE2_C/PE2_D high (U150 P0.3/P0.4) so a WDO release always sees a fresh request.
- **FW-HB1.** HB_X toggled only by direct GPIO writes in the control loop, period 16–20 ms; a late edge is tolerated up to 69 ms. No LEDC/RMT/PCNT/MCPWM/timer ISR/ETM/DMA may own GPIO54/55.
- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, only when every input the store decision uses is fresh (≤ T_stale 200 ms).
- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = 353 ms, then start HB_Y.
- **FW-HB4.** Re-arm after any reset, brownout or WDO: the hardware already requires fresh edges; firmware also stops HB ≥ t_off max before restarting.
- **FW-HB5.** Self-test at each start and every 60 s while active: G_X high (U150 P0.5/P0.6) within t_on max (160 ms) and low within t_off max on each stop.
- **FW-HB6.** Production: burn DIS_PAD_JTAG; freeze test (#10 BR-P8) with the MCU halted: both grants low.

**Stub B boundary ports (store permit block, round 9):**

| Port | Dir (stub B) | Domain | Meaning | Default / fail state |
|---|---|---|---|---|
| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | 100 k pad pull-down; static = no request |
| DISCH_CMD | in | 3V3 | GPIO54, dynamic discharge request | 100 k pad pull-down; static = no request |
| WDO_N | in | 3V3, open drain | TPS3430 WDO; **TPS3430 VDD and its WDO pull-up on V_SYS** (#10), pull-up ≤ 100 kΩ | 1 MΩ pull-down in stub B: open/unpowered = asserted |
| V_SYS, GND | power | 3V3 | permit logic supply, monitored by the two TPS3831G33 | V_SYS < 3.126 V max = clear |
| V_PRE | power | V_PRE | /CE 4.7 k pull-up supply (TPS61023 out; TPS61023 EN = VBR_OK, #8 timing) | — |
| V_BR | power | V_BR | BLOCK 100 k pull-up | — |
| NTC_OK | in | 3V3 | hardware cold/hot window (Q_EN1) | low = no charge |
| CE_N | out | V_PRE, open drain | BQ25173 /CE | high (charge off) unless G_C ∧ PE2_C ∧ ¬G_D ∧ ¬P_D |
| BLOCK chain gates | out | cell | Q_EN2 = G_C ∥ Q_EN3 = G_D, in series with Q_EN1 = NTC_OK | FET2 blocked unless a grant |
| G_D (CONV_EN / DISCH_P) | out | 3V3 | TPS63802 EN and U_P ON, 10 k pull-down | low |
| PE2_C, PE2_D, G_C, G_D readback | out | 3V3 | 10 k series into U150 P0.3, P0.4, P0.5, P0.6 | — |
| STAT, /PG, PACK+, I_PACK | out | 3V3 | ADS1115 (0x49) AIN2, AIN3, AIN0 (1 M/1 M), AIN1 (10 k/100 nF) | diagnostic, not credited |

**Acceptance matrix (bench, #10 test plan; scope at each consumer pin):** WDO asserted during a charge and during a discharge with HB running (consumer off ≤ 1 µs + consumer bound); WDO_N open; WDO release with HB running (no re-grant until ≥ n_fresh new edges); V_SYS forced to 0, 0.5, 0.8 and 2.9 V with V_PRE/V_BR up (/CE high, G_D < 0.35 V); each permit FET lifted in turn (P15 rows). Pass: every bound in P1–P15 at the pins.

**Parts (round 9, per direction ×2 unless noted):** TPS3831G33DQNR, SN74AUP1G08 ×2 (PE2_X, CL_X), SN74AUP2G17, SN74AUP1G14, TLV3011BIDBVR, SN74AUP1G74, SN74AUP1G11, DMN63D8LDW (Q_PEI/Q_SR), BAT54S, BAT54, C0G 47 nF, C0G 470 nF, X7R 470 nF, C0G 10 nF, resistors; shared: WDO_rx 1 M, DMN63D8LDW ×2 (packages A and B), 4.7 k /CE pull-up, 4 × 100 k gate pull-downs, BLOCK 100 k; DMN2041L-7 (Q_EN3). TLV3011B, TPS3831G33 and AUP1G11 stock: [U] at freeze.

### 6f. #10 rev 7 alignment and BT1 outside the permits (round 9 wording, F7/F8)

| #10 item | Store answer | Bound |
|---|---|---|
| T_OFF (BR-P1/P7/P9) | command stops or goes stuck/stale/missing → grant low → slowest consumer off | **T_OFF ≤ 269 ms**; with staleness **≤ 469 ms ≤ 500 ms** [C/S/E] |
| BR-P7: I²C stall > 5 s → withdraw | during the stall the cell stays inside bus-free hardware limits (IC VCU/VDL/OC, BST2, UVK, LOT, NTC window, U_P ILIM, fuse); FW-HB2 withdraws earlier | store rule ≤ 0.47 s |
| BR-P9: unknown ID → withdraw | firmware stops both commands | ≤ 50 ms + 269 ms = 319 ms |
| BR-P8: freeze test | FW-HB6 | bench (#10 test plan) |
| BR-P6: per-rail safe state | V_SYS < 0.6 V: P13; 0.6 V–VIT−: RESET_X low → PE2_X low (P6/P7); V_SYS up, MCU in reset/ROM/download: P1; V_SYS off, V_PRE/V_BR up: P14; V_BR off: no charge source | §6e P1–P15 |
| TPS61023 EN | **not credited** as a charge block; = VBR_OK (V_PRE timing → #8) | — |

**BT1 (lead ruling on #10 rev 7):** BT1 is outside the store permits; CHG_INH defaults to charge-allowed; B-I1 and the reset inhibit are withdrawn. Kept on the store side: **BT1-first** — no store charging until BT1 READY + T_HANDOFF. **Epoch:** a store charge epoch starts at the first G_C grant after BT1 READY and ends when CHG_CMD stops. **READY loss:** firmware stops CHG_CMD at once; the grant falls ≤ t_off + consumer = 269 ms, so **BT1 and the store can overlap for ≤ 269 ms** after a READY loss (no longer 'never at once'). That overlap is a line-side transient handed to #8 (V18) with the bound; the store's own margins already include it (§5c).

**DISCH OR: not needed for the line budget (dropped).** The binding limit is 3.25 VA sliding 200 ms from 1 s; the #8 recheck with BT1 charging from reset (bt1_reset_recheck.out.md) gives E2 = 3.022 VA ≤ 3.25 VA [C]. A store discharge adds no line draw.

**First second and fault limits (F7 wording):** the limits are **16 VA in the first second (normal)** and **17 VA under a fault**; the rev-9 figures (16.94 VA, 5.085 VA) are historical baselines, not the current limits. Store side: **zero BT1 modelling delta** in the first second (REST_MAX already includes HOLDCHG; store charger and U_P off until fresh re-arm). The low-line statement covers the boot state only: E2 valley **16.22 V at 17.5 VAC / 4 Ω**, below V_LL min 16.33 V → **#8 handoff**.

### 6g. Round 9 summary (review #9 7722001151, findings 1–8; ruling #9 7722009409)

| Finding | Round 9 resolution | Evidence |
|---|---|---|
| 1 Fail-off by topology | every consumer pulled to OFF (/CE 4.7 k to V_PRE, BLOCK 100 k to V_BR, G_D 10 k to GND); each direction its own TPS3831G33 + AUP1G08 PE2_X gating the grant (3-input AND) and /CE (series Q_CE2); C_s cleared on PE2 low → fresh edges after every reset; fail-off ≤ 469 ms at the consumer | §6e P1–P15 |
| 2 Common cause + interlock | no package shared between directions or between BST2/UVK/LOT-S/LOT-I; UVK and LOT back on separate comparators (TLV3012B + 2 × TLV7031); hardware charge/discharge interlock Q_IL1 (G_D) + Q_IL2 (P_D) on /CE | §6c, §6c-L, §6e P10/P15 |
| 3 Supply loss → TRIP; D_Q; retry tolerance | series chain of OK-high comparators into FETs; two reservoirs, two trip nodes, Q_K1/Q_K2: losing either reservoir trips via the other; D_Q and the LVC1G123 removed; hold tw 2.20–10.09 s over full tolerance; chain ≤ 142 µs at the lowest V_B | §6c, FMEA |
| 4 Q-10A | per the ruling: firmware PACK+ stop not credited; charger feed into a PACK+ short stated as a residual for rev 10 (V19) | §6c, §7 |
| 5 Must trajectory | BT1 refill as a power trajectory at the true BT1 limits (2.55 V, 60 mA), worst start scanned, 2 admission ramps; store cap re-derived to **265 cd/m²** (UX pre-accepted ≥ 250) | §3 |
| 6 Charge timing | re-grant = t_on + consumer restart (210 ms); observation window 100 ms; /CE pull-up current in the branch; BT1 READY at the 2.292 V low edge | §5 |
| 7 Wording | 16 VA normal / 17 VA fault; rev-9 figures historical; 'zero BT1 modelling delta'; low-line covers the boot state only | §6f, §7 |
| 8 Install-by and holds | VDL max is the **earliest** IC power-down; install-by **21 days** conditional (calculated 22.5 days); H-LOT-SRC, fallback IC and EL-4 kept as distinct holds | §6d |

**Must at the 265 cd/m² cap (worst of 15/25 °C, EOL, full BT1 debit):** η 0.80 **+75.2 s**, η 0.85 **+161.7 s** over 15 min (pass ≥ +60 s). B-E1 (efficiency bench gate, floor η 0.80) stays release-blocking.

Recharge with BT1 READY worst case 19.87 min: worst margins (a) 298 s, (b) 598 s, (c) 118 s.

**Part count (protection + permit blocks; decoupling excluded) [C, hand count from §6a, §6c, §6c-L, §6e]:**

| Block | Round 8 | Round 9 | Change |
|---|---|---|---|
| Permits (§6e) | 43 | 60 | per-direction packages: 2 × TPS3831G33, 4 × AUP1G08, 2 × AUP1G11, 2 × TLV3011B, 2 × DMN63D8LDW clear; − SN74LVC08A, − AUP2G08, − LVC1G38 NAND |
| Charge permit / interlock (§6a) | 7 | 7 | /CE series Q_CE1/Q_CE2 + interlock Q_IL1/Q_IL2 in 2 duals replace the NAND path |
| Kill chain (§6c) | 20 | 33 | − TLV7034, − LVC1G123, − D_OR/D_Q; + UVK TLV3012B, + hold TLV3012B + AUP1G74, + 4 chain FETs + Q_H, + 2 reservoirs, + BAT54C, + Q_K2 |
| LOT (§6c-L) | 14 | 22 | + 2 × TLV7031, + Q_INV2/Q_BY bypass with 10 M/C_BYP; − AUP1G08 |
| **Total** | **84** | **122** | +38: the price of no shared package and fail-to-trip on supply loss (rulings 2 and 3) |
| Readback (counted separately) | — | 10 | 4 × 10 k into U150 P0.3–P0.6, ADS1115 at 0x49, PACK+ 1 M/1 M, I_PACK 10 k/100 nF, STAT 330 k, /PG 100 k |

**Simplifications considered and rejected:** merging comparators (round 8) created the common-cause faults ruling 2 forbids; dropping BST2, UVK, LOT or U_P each loses a stated bound (round 8 list stands); an integrated load switch with an edge-armed, reset-cleared permit was not found.

**Holds carried (distinct):** H-LOT-SRC (LPV821 second source, pre-freeze); fallback protection IC (pre-freeze); **EL-4**; H-STORE-SRC; H-STORE-LIFE; Eaton items as conservative assumptions plus sample inspection (vent at either end).

**[E]/[U] items to close:** hold edge capture (EL-2/B-S3); consumer stop times (B-PM); C_T ≤ 100 pF; TLV7031 tPD bound (typical only); DMN63D8LDW RDS; TPS3831 transient response (typical); TLV3011B/TPS3831G33/AUP1G11 stock.

## 7. Rev 10 VA inputs (F5 handoff; owner: H-VA-FAULT agent)

Baseline rev 9 @ 0253714: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA (limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. **Inputs only, no pass/fail claim.**

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (owner nets out U94) | +54 µF nominal, +65 µF max | [E] |
| V2-min | U90 enable: extra charge time at I_OS min, V_BR to VBUCK max, C max | +0.63 ms | [C] |
| V2-nom | U90 enable: extra charge time at I_OS nom, V_BR to VBUCK max, C max | +0.56 ms | [C] |
| V2-max | U90 enable: extra charge time at I_OS max, V_BR to VBUCK max, C max | +0.50 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2697 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2966 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta vs the S5 baseline charger (135–165 mA direct on V_BR) | +132 mA max | [C] |
| V6 | Charger sequencing | BQ25173 /CE off by default (4.7 k pull-up to V_PRE; low only via Q_CE1 ∧ Q_CE2, round 9); TPS61023 EN = VBR_OK (V_PRE timing → #8); never overlap WIN or the U90 inrush; V_PRE capacitor charge ≈ 83 µC per enable [E] | design |
| V7 | Always-on 3V3 load added (REST side) | **3.12 mW** (0.946 mA) | TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max 0.006 mW [S SLVSE13J]; NTC divider, worst at 70 C (10 k + NTC) 0.928 mW [C]; NTC threshold string 200 k 0.054 mW [E design]; NTC_OK pull-up 100 k (worst: output low, out of window) 0.109 mW [E design]; G_C / G_D grant pull-down 10 k (one grant high at a time; the other is low) 1.089 mW [E design]; Permit logic quiescent (round 9): 2 x TLV3011B 5 uA + 2 x TPS3831G33 0.5 uA + 12 x AUP 0.9 uA + 2 x REF divider 12.6 uA 0.155 mW [S/C]; N_X pull-ups 1 M x 2 (N low while PE2_X high) 0.022 mW [E design]; NP_X pull-up 100 k, requesting direction (TLV3011B output low) 0.109 mW [E design]; Dead-time R_d 100 k from V_SYS into the requesting NP_X (Dn clamped by BAT54) 0.109 mW [E design]; Q_CE1 / Q_CE2 gate networks 10 k + 100 k, while charging (G_C and PE2_C high) 0.198 mW [E design]; Q_INV gate network 10 k + 100 k, in a session (G_D high; exclusive with charging) 0.099 mW [E design]; WDO_rx pull-down 1 M at stub B (WDO high = not asserted) 0.011 mW [E design]; Permit pumps while toggling: 2 x (C_c 47 nF x 3.3 V x 50 Hz + HB filter 10 nF x 3.3 V x 100 Hz) 0.073 mW [C]; BQ25173 STAT pull-up 330 k (STAT low at float), read on ADS1115 AIN2 0.033 mW [E design; STAT leakage 1 uA max -> 0.33 V drop [S]]; BQ25173 /PG pull-up 100 k (/PG low = input good), read on ADS1115 AIN3 0.109 mW [E design]; ADS1115 (0x49), single-shot at 4 Hz x 4 channels, average 0.017 mW [E: 150 uA x ~1.3 % active; 2 uA power-down max [S SBAS444]] |
| V7b | V_BR pull-ups (behind U90) | 3.997 mW max | BLOCK pull-up 100 k to V_BR (pulled low by Q_EN1 + (Q_EN2 || Q_EN3) while a grant is high) 0.109 mW [E design]; BQ25173 /CE pull-up 4.7 k to V_PRE (Q_CE1 + Q_CE2 low while charging), at V_BR via eta_PRE 3.888 mW [E design] |
| V8 | Cell-side standing draw (not line) | 46.5 µA; 33.9 µA after a UV trip | [S/E] |
| V9 | Store thresholds | V_RES 2.57 V, V_END 2.520 V (burst-min prediction); UVK 2.256–2.368 V; IC VDL 2.340–2.455 V | [C] |
| V10 | TPS63802 (VIN 1.3–5.5 V) behind U_P | unchanged | [S SLVSEU9D] |
| V11 | Store debit per TPS63802 enable | ½ × 44 µF × 1.2 × V_BR max² = 0.25 mJ + IQ × t_on [U] | [C/S] |
| V12 | Backfeed into the cell | U_P OFF blocks; with U_P ON counted as a V_BR-derived source ≤ 0.434 A, stopped by IC VCU (FET2), OCV ≤ 3.784 V, peak ≤ 3.976 V; RCB/PFM not credited | [C] |
| V13 | U_P TPS22950CDDCR, RILIM 825 Ω | ILIM 1.09–1.81 A; IQ 60 µA ON (store side) | [S/C] |
| V14 | ADC CH11 = CELL−_S; ranges CELL+_S −0.25…4.50 V, CELL−_S −4.50…0.25 V; ≥ 100 Hz scan in every state | design |
| V15 | Readback (round 9) | U150 P0.3 PE2_C, P0.4 PE2_D, P0.5 G_C, P0.6 G_D (10 k series); ADS1115 at 0x49: AIN0 PACK+ (1 M/1 M), AIN1 I_PACK (10 k/100 nF), AIN2 STAT (330 k), AIN3 /PG (100 k) | delta request (#10) |
| V16 | Permit inputs: CHG_CMD = GPIO55, DISCH_CMD = GPIO54 (dynamic, §6e); WDO_N 1 MΩ pull-down in stub B; TPS3430 VDD and WDO pull-up (≤ 100 kΩ) on V_SYS (#10) | 0 extra GPIO | design |
| V17 | Cell-side direct draw of the round-9 protection (3 × TLV3012B, 2 × TLV7031, chain, hold, LOT) | standing ≤ 31.2 µA (typ 24.5) (in V8); after a trip, for tw: R_H ≤ 3.8 µA + DO contention ≤ 0.81 mA | [S/C] |
| V17b | Replenishment of V8 by the charger (line side, dark) | ≤ 0.561 mW average (I × 3.37 V / η 0.7), inside the existing dark-charge allowance | [C] |
| V18 | BT1 order / interlock | BT1 outside the store permits (CHG_INH default charge-allowed, #10); store: no charge until BT1 READY + 2 s; READY loss → CHG_CMD stopped, **BT1 + store charge overlap ≤ 269 ms** (→ #8 line transient); BT1 tail ≤ 126 s; B-I1 and the DISCH OR withdrawn (E2 3.022 VA ≤ 3.25 VA) | design |
| V19 | Line, first second, faults | limits **16 VA first second (normal), 17 VA fault**; rev-9 16.94 / 5.085 VA are historical baselines; first second: **zero BT1 modelling delta**; low-line (boot state only): E2 valley 16.22 V at 17.5 VAC / 4 Ω < V_LL min 16.33 V → #8; V_PRE timing (TPS61023 EN = VBR_OK) → #8; fault: charger into a PACK+ short ≤ the V3 branch (≤ 0.75 W at the site) while the charge heartbeat runs — firmware PACK+ stop **not credited**; a hung MCU drops the grant ≤ 269 ms; pass short ≤ I_OS max. **Inputs only; no pass claim.** | [C] |
| V20 | New cell-domain parts (round 9) | TLV3012BIDBVR ×3 (BST2, UVK, hold), TLV7031DBVR ×2 (LOT-S, LOT-I), LPV821DBVR (U_A), SN74AUP1G74 (hold), DMG1012T ×9 (Q_BST2, Q_UVK, Q_LOTS, Q_LOTI, Q_H, Q_K1, Q_K2, Q_INV2, Q_BY), DMN2041L-7 ×4 (Q_OV, Q_EN1–3) + Q_INV, BAT54C (T1/T2), BAT54S + BAT54 (hold), R_B1/R_B2 1 k + C_B1/C_B2 22 µF, R_T1/R_T2 1.00 M, 10 M gate pull-downs ×5, R_H 1.00 M + C_H 10 µF X7R, UVK 866 k / 1.00 M 0.1 % + 220 pF; LOT string 1.330 M / 1.560 M / 100 k 0.1 %, gain 1.00 M / 10.0 k, τ_D 100 k + 1.0 µF, IDLE_SEL 470 k + 22 µF + 22 Ω, BYP 10 M. **Removed:** TLV7034, SN74LVC1G123, RB751S40 ×5, AUP1G08 (U_G) | design |
| V21 | Permit block (§6e) | per direction: TPS3831G33, AUP1G08 ×2, AUP2G17, AUP1G14, TLV3011B, AUP1G74, AUP1G11, DMN63D8LDW, BAT54S, BAT54, C0G/X7R as §6e; shared: DMN63D8LDW ×2 (/CE packages A, B), 1 M WDO_rx, 4.7 k /CE, 100 k BLOCK; **removed:** SN74LVC08A, AUP2G08, LVC1G38; 3V3 load in V7 | design |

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

