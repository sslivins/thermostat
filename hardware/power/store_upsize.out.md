`store_upsize.py` round 8, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

## 1. Active-touch load envelope

LED driver input at V_BR: store cap 275 cd/m² (round 8, F6; 72 mA) 0.586 W; 300 cd/m² (78 mA) 0.639 W; 400 cd/m² (104 mA) 0.852 W; 40 cd/m² degraded ceiling (10.4 mA) 0.085 W [C]. Radio: RX 0.394 W, TX burst 1.369 W, FW-TX1 5% → 0.4427 W. Radar on VBUCK, never on the store. Burst step at the store 1.146 W for ≤ 10 ms.

| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W (converter input), store cap, η 0.85 | at 300 cd/m² | at 400 cd/m² | J for 15 min (cap) |
|---|---|---|---|---|---|---|---|
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | L1 1.30 W | 0.4491 | 0.1607 | 0.2234 | 0.4740 | 145 |
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | contingency 1.232 W | 0.3939 | 0.2258 | 0.2884 | 0.5390 | 203 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope) | 1.0977 | L1 1.30 W | 0.0835 | 0.5909 | 0.6536 | 0.9042 | 532 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE (the Must envelope) | 1.0977 | contingency 1.232 W | 0.0282 | 0.6560 | 0.7186 | 0.9692 | 590 |
| ACT+H: ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state) | 1.2737 | L1 1.30 W | 0.0000 | 0.6892 | 0.7518 | 1.0024 | 620 |
| ACT+H: ACT + BT1 recharge 0.176 W (only if FW-5 fails; not a Must state) | 1.2737 | contingency 1.232 W | 0.0000 | 0.6892 | 0.7518 | 1.0024 | 620 |

**FW-5 (round 7, store side only):** BT1 is outside the store permits (lead ruling; #10 rev 7 R7-1): it may charge at any time under its own charger and protection, and nothing on the store side inhibits it. The store side instead withholds its own discharge: DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY, so a full BT1 recharge (ACT+H) is not drawn from the store; that session runs line-only (dimmed, 'Saving power') until READY. A BT1 refill from the bottom of the READY band (2.338 V) to its target can still run during a session and is debited in full from the Must (§3, round 8). ACT+H is the FW-5-failure case.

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

- **V_END** (end of the degraded reserve), evaluated on the **predicted burst minimum** (steady reading − I_BURST_MAX × (ESR(EOL, NTC T) + path max), so the next TX burst is covered before it happens): set = ceil_mV((2.500 + 1 mV drift in the 210 ms response)(1 + rel) + abs) = **2.520 V** → true burst-min terminal ≥ 2.5002 V (≥ 2.500 V ✓ ), ≤ 2.539 V. The IC (VDL max 2.455 V) never pre-empts firmware: margin 45 mV. UVK (§6c-2) falls at 2.242–2.365 V, releases ≤ 2.392 V: 108 mV below the lowest legitimate terminal, so it never acts in normal service.
- **V_RES** (end of the counted session) set **2.57 V**: the lowest 10 mV step whose reserve (lowest V_RES stop → latest V_END stop, 40 cd/m², EOL, cells 25, 15, 5 °C without rise credit) is ≥ 60 s and ≥ 0.779 J.
- **NTC window B (selected; Eaton E-3 cold-charge limit taken conservatively as can ≥ 0 °C, checked on the bench, no supplier answer needed):** can ≥ 0 °C + offset 1 K + lag 2 K = 3 °C; nominal cold **4.3 °C**, edges 3.01–5.57 °C (T rising 3.44–5.57); hot nominal **50.2 °C**, edges 48.53–51.94 °C [C]. Window A (can ≥ 5 °C) for comparison: nominal 9.3 °C, edges 8.09–10.49 °C.
- NTC divider worst 3V3 draw at 70 °C 0.93 mW [C].

## 3. Runtime at EOL (F4 margin ruling)

EOL = C min × 0.7, ESR max × 2 [S]; cold factors proxy. Minutes from float min − RELAX to the earliest V_RES stop (burst-min terminal), ACT at 1.232 W, η 0.85, the store backlight cap (round 8: 275 cd/m², below), path R(V) = R3 + FET pair(VGS) + fuse max + copper. Primary column: **no rise credit** (cell = room). Rise column: cell = room + 2 K (information until TH2).

| Store, float | Room °C | C F (EOL) | ESR Ω | **min, no rise** | margin s | reserve s | min, +2 K | 400 cd/m² min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η | ACT+H min (FW-5 failed) | path R mΩ at V_RES |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.37 V (candidate) | 25 | 476 | 0.140 | **21.8** ✓ | +409 | 209 | 21.8 | 14.1 | 20.3 | 23.3 | 24.4 | 0.625 | 20.7 | 344 |
| HSH1840 @3.37 V (candidate) | 15 | 428 | 0.222 | **17.9** ✓ | +175 | 188 | 18.7 | 11.3 | 16.6 | 19.3 | 20.2 | 0.742 | 16.9 | 344 |
| HSH1840 @3.37 V (candidate) | 5 | 381 | 0.352 | **13.6** ✓ | +215 | 168 | 14.5 | 8.2 | 12.4 | 14.8 | 15.4 | 0.909 | 12.8 | 344 |
| HSH1840 @3.37 V (candidate) | 0 | 357 | 0.443 | **11.2** | -227 | 157 | 12.2 | 6.4 | 10.1 | 12.3 | 12.8 | 1.000 | 10.5 | 344 |
| HSH1840 @3.35 V (round 5) | 25 | 476 | 0.140 | **21.0** ✓ | +363 | 209 | 21.0 | 13.6 | 19.6 | 22.5 | 23.6 | 0.644 | 19.9 | 344 |
| HSH1840 @3.35 V (round 5) | 15 | 428 | 0.222 | **17.2** ✓ | +134 | 188 | 18.0 | 10.8 | 15.9 | 18.6 | 19.4 | 0.765 | 16.3 | 344 |
| HSH1840 @3.35 V (round 5) | 5 | 381 | 0.352 | **13.0** ✓ | +178 | 168 | 13.9 | 7.8 | 11.8 | 14.1 | 14.8 | 0.937 | 12.2 | 344 |
| HSH1840 @3.35 V (round 5) | 0 | 357 | 0.443 | **10.7** | -260 | 157 | 11.6 | 6.1 | 9.6 | 11.7 | 12.2 | 1.000 | 10.0 | 344 |
| HSH1840 @3.40 V | 25 | 476 | 0.140 | **23.0** ✓ | +478 | 209 | 23.0 | 14.9 | 21.4 | 24.6 | 25.7 | 0.598 | 21.8 | 344 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | **19.0** ✓ | +238 | 188 | 19.8 | 12.0 | 17.5 | 20.4 | 21.3 | 0.710 | 17.9 | 344 |
| HSH1840 @3.40 V | 5 | 381 | 0.352 | **14.5** ✓ | +270 | 168 | 15.4 | 8.8 | 13.2 | 15.7 | 16.4 | 0.870 | 13.6 | 344 |
| HSH1840 @3.40 V | 0 | 357 | 0.443 | **12.1** | -176 | 157 | 13.1 | 7.0 | 10.9 | 13.2 | 13.8 | 0.976 | 11.3 | 344 |

Must: ≥ 15 min **+ 60 s** at a 15–25 °C room (✓/✗). Should: ≥ 10 min at a 5 °C room (margin column vs 600 s). 0 °C is information. Above 25 °C the cell model is flat.

**Candidate at the Must corner (15 °C room, EOL, no rise credit):** ACT **17.9 min (+175 s)**; with +2 K 18.7 min (+224 s); η 0.80 16.6 min (+94 s); 400 cd/m² 11.3 min; ACT+H (FW-5 failed) 16.9 min (+116 s).

**BT1 debit (round 8, full refill):** BT1 is outside the permits and may refill from the bottom of the READY band to its target during a session: 19.5 F × (2.500² − 2.338²)/2 / η_BT1 0.85 = 8.99 J at BT1's charger input, / η_SB = **10.6 J of cell energy** at η 0.85 (11.2 J at η 0.80), no line credit [C]. A second READY loss inside one session ends the store discharge (FW-5).

**Must with the full debit, η 0.85 and 0.80 (round 8, F6):** rooms 15 and 25 °C, EOL, no rise credit; pass = ≥ 15 min + 60 s.

| Backlight on store power | η | Room °C | min before debit | debit s | **min after debit** | margin s | pass |
|---|---|---|---|---|---|---|---|
| 300 cd/m² (0.639 W) | 0.85 | 15 | 16.1 | 15 | **15.9** | +54 | ✗ |
| 300 cd/m² (0.639 W) | 0.85 | 25 | 19.7 | 15 | **19.5** | +269 | ✓ |
| 300 cd/m² (0.639 W) | 0.80 | 15 | 14.9 | 15 | **14.7** | -21 | ✗ |
| 300 cd/m² (0.639 W) | 0.80 | 25 | 18.4 | 15 | **18.1** | +186 | ✓ |
| 275 cd/m² (0.586 W) | 0.85 | 15 | 17.9 | 16 | **17.7** | +159 | ✓ |
| 275 cd/m² (0.586 W) | 0.85 | 25 | 21.8 | 16 | **21.5** | +393 | ✓ |
| 275 cd/m² (0.586 W) | 0.80 | 15 | 16.6 | 16 | **16.3** | +78 | ✓ |
| 275 cd/m² (0.586 W) | 0.80 | 25 | 20.3 | 16 | **20.0** | +302 | ✓ |

**Smallest fix (F6):** at 300 cd/m² the Must misses at η 0.80. The store backlight cap becomes **275 cd/m²** (the largest 5 cd/m² step that passes at η 0.80 in both rooms; UX already allows a lower ceiling on store power, confirmation asked). Worst margin at the cap: η 0.80 +78 s, η 0.85 +159 s. No hardware change. B-E1 stays release-blocking: if the bench shows η < 0.80 the cap is re-derived from the measured η.

**'Full' = settled float (round 7, F6):** firmware declares '15 min restored' only when **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s, 116 s of charge between the first and the last) rose in total ≤ 3.0 mV, the slowest estimate is ≥ 3.270 V, **and** BQ25173 STAT reports VOUT > 98 % VREG (round 8, F7: BQ25173 STAT is open drain: **LOW = VOUT > 98 % VREG**, HIGH (pulled up) = charging, 1 Hz blink = fault [S SLUSE15]); STAT must read a **steady LOW** over the 1 s before each rest (sampled with /CE low), never blinking. Read error on the rise: 2.32 mV (± 1 LSB per channel, CELL+ and CELL−) [S/C]. A reading is **qualified** only if, over the whole interval since the previous one: /CE was low except the rest itself, PG low (input good), NTC_OK high (readback bit), CHG_P high, no MODE = 1 event, BT1 READY held, U_P OFF. An inhibited charger therefore cannot produce a 'settled' run: a flat reading with charge blocked is not qualified. A missed or unqualified rest **resets the run** (N readings needed again).

Earliest declaration (fastest unit): the true rise over the 116 s of charge is ≤ DV + RES = 5.32 mV, so the charge current is ≤ I_settle = (DV + RES) × C / 116 s; if the guaranteed charge current is ≥ 2 × I_settle that is CV taper, and the OCV ≥ float min − settle gap, gap = I_settle × (ESR + path). The Must is scored from there.

| Room / cell °C | Life | C F | ESR Ω | settle gap mV | I_settle mA | min guaranteed I_CHG mA (BT1 top-off, RX 10 %) | CV implied? | settled OCV V | Must min from settled | margin s |
|---|---|---|---|---|---|---|---|---|---|---|
| 15 | eol | 428 | 0.222 | 9.4 | 19.7 | 104 | yes | 3.310 | 17.9 | +175 |
| 15 | new-max | 918 | 0.111 | 15.5 | 42.3 | 104 | yes | 3.304 | 42.8 | +1671 |
| 25 | eol | 476 | 0.140 | 8.7 | 21.9 | 104 | yes | 3.311 | 21.8 | +409 |
| 25 | new-max | 1020 | 0.070 | 15.3 | 47.0 | 104 | yes | 3.304 | 49.7 | +2080 |

Settled ⇒ CV in every case (guaranteed current ≥ 2 × I_settle). The Must margin is the EOL row. STAT steady LOW is a necessary condition only and is not credited in the bound (the BQ25173 has no current termination; STAT LOW only says VOUT > 98 % VREG).

**B-E1 inputs (F5), Must corner (15 °C, EOL), TPS63802 VIN pin:** converter input power 0.656 W constant, output 0.558 W at η 0.85 (V_BR side: LED 275 cd/m² store cap 0.586 W less the throttled line branch); VIN at the pin 3.200 V at the start → **2.602 V** at the V_RES stop (burst minimum **2.355 V**); input current 0.205–0.252 A (+ burst 0.441 A). B-E1 must show η ≥ 0.85 at VIN 2.35–3.20 V, VOUT 3.00 V, POUT 0.558–1.532 W (bench gate; datasheet Fig 10-9 typical only).

**Cold-inhibited discharge (CO held off by the NTC override, discharge through the FET2 body diode, 0.8 V [E]):** occurs only while the NTC reads below the window-B cold edge (≤ 5.57 °C), i.e. a 0 °C room or a 5 °C room with no self-heating.

| Room / cell °C | min (CO on) | min (body diode) |
|---|---|---|
| 5 / 5 | 13.6 | 7.8 |
| 0 / 0 | 11.2 | 5.9 |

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

V_BR → TPS61023 (V_PRE 3.678–3.921 V) → BQ25173 (/CE = SN74LVC1G38 NAND(G_C, PE2) on V_BR: charge only under the §6e grant; no separate /CE GPIO) → fuse → cell+; return EB− → FET2 (CO) → FET1 (DO) → R3 → cell−. Charge path 256 mΩ. Headroom at the float: V_PRE min − float max = 0.268 V ≥ 0.255 V (OK). Overdischarge restart (DO off, charge through the FET1 body diode): V_PRE min − (VDL max + 0.8 V) = 0.423 V ≥ BQ25173 dropout (RON × I) 0.278 V (OK); body-diode dissipation ≤ 153 mW until VDL.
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

- **Exact rests through the permit:** /CE = NAND(G_C, PE2), so a rest is: stop CHG_CMD; wait for RB_CHG_P low (≤ 268 ms; charge continues meanwhile and is not counted as rest); charge is then off for 2 s; read; restart CHG_CMD; charge resumes ≤ 250 ms later (t_on max 200 ms + consumer restart 50 ms [E/U]). Modelled as charge off for the last 2 s of every 60 s interval plus 250 ms after it (and 250 ms after the handoff), integrated exactly; declarations happen only at a reading. A stopped CHG_CMD ≥ 268 ms also satisfies FW-HB4, so the restart re-arms the latch. est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.
- **V5** at a reading with the slowest estimate ≥ V5_fw (lower of the fixed table, max over EOL and new-max, and the in-situ C estimate −10 %). **Full** per §3.
- **Dark RX (FW-4 split):** D_pre = 2% below V5 (urgent-RX allowance: wake-word-free OTA/command fetches, bounded), D = 10 % from V5 to full, unrestricted after full.
- **Missed rest:** a rest that cannot run (urgent RX in the slot, ADC error, a wake) is rescheduled ≤ 5 s after the blocking event; it resets the settled run. Every declaration is scored **+ one missed rest** (V5: + one cadence; full: + 3 × 60 s) and + the 2 s break-before-make handoff (in the sequence: CHG_CMD starts 2 s after the session end or BT1 READY, charge from + 250 ms).
- **Wakes** restart every target by definition (a wake is a new session).
- **BT1 first (L-E, F5):** BT1 empty → store /CE high until BT1 READY. BT1 READY worst case = 19.5 F (15 F + 30 %) × 2.420 V / 40 mA = 1179.7 s + HU14 admission 2.3 s + one HU cadence 10 s = **1192 s (19.87 min)** [C/S]. Handshake: firmware sees HU READY (HU3), waits 2 s, then sets store /CE low. **READY lost** (MODE = 1 or HU13 expiry) → store /CE high at once, BT1 priority, the (c) clock pauses; re-entry (BT1 2.338 → 2.420 V + dwell + cadence) ≤ 52 s per event [C]. **Reset:** the store charger is off until a fresh CHG_CMD re-arm (§6e); BT1 charges by default (CHG_INH defaults to charge-allowed, #10 rev 7).

| Cell °C | table: V5 / V15 (info) | EOL in-situ | new-max in-situ |
|---|---|---|---|
| 25 | 2.843 / 3.131 | 2.843 / 3.131 | 2.770 / 2.926 |
| 15 | 2.913 / 3.225 | 2.913 / 3.225 | 2.833 / 3.004 |
| 7 | 2.991 / 3.325 | 2.991 / 3.325 | 2.905 / 3.088 |
| 5 | 3.015 / 3.355 | 3.015 / 3.355 | 2.926 / 3.113 |

### 5c. Recharge sequences (F5, F6)

Targets: (a) end of a 15 min session → V5 ≤ 12 min; (b) → full ≤ 60 min; (c) firmware cut-off (V_END, OCV ≥ 2.500 V) → V5 ≤ 45 min, counted from BT1 READY when BT1 is also empty. **Each needs ≥ 60 s margin on the scored time** (raw declaration + one missed rest). Cell = room and room + 2 K, EOL and new-max, window B, FW-4 split.

| Room °C | Cell °C | Life | session-end OCV | (a) raw / scored min | (b) raw / scored min | (c) raw / scored min | margins (a)/(b)/(c) s | IC trip → V5 (info) | pass ≥ 60 s |
|---|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 2.898 | 1.0 / 2.0 | 44.0 / 47.0 | 23.0 / 24.0 | 598 / 778 / 1258 | 32.0 | ✓ |
| 25 | 25 | new-max | 3.119 | 1.0 / 2.0 | 48.0 / 51.0 | 39.0 / 40.0 | 598 / 538 / 298 | 58.0 | ✓ |
| 25 | 27.0 | eol | 2.898 | 1.0 / 2.0 | 44.0 / 47.0 | 23.0 / 24.0 | 598 / 778 / 1258 | 32.0 | ✓ |
| 25 | 27.0 | new-max | 3.119 | 1.0 / 2.0 | 48.0 / 51.0 | 39.0 / 40.0 | 598 / 538 / 298 | 58.0 | ✓ |
| 15 | 15 | eol | 2.844 | 7.0 / 8.0 | 43.0 / 46.0 | 24.0 / 25.0 | 238 / 838 / 1198 | 32.0 | ✓ |
| 15 | 15 | new-max | 3.097 | 1.0 / 2.0 | 48.0 / 51.0 | 42.0 / 43.0 | 598 / 538 / 118 | 60.0 | ✓ |
| 15 | 17.0 | eol | 2.856 | 6.0 / 7.0 | 43.0 / 46.0 | 24.0 / 25.0 | 298 / 838 / 1198 | 32.0 | ✓ |
| 15 | 17.0 | new-max | 3.102 | 1.0 / 2.0 | 48.0 / 51.0 | 42.0 / 43.0 | 598 / 538 / 118 | 59.0 | ✓ |

Worst margins at the 60 s cadence: (a) 238 s, (b) 538 s, (c) 118 s → **all ≥ 60 s**.

**Double-empty start (F5):** BT1 READY ≤ 19.87 min (worst), then (c) as above from READY. Store V5 from the start ≤ 19.87 + 43.03 = 62.9 min (info). UX: in that window a wake runs line-only (dimmed, 'Saving power'); HVAC control is ready at BT1 READY.

**Re-entry sensitivity (F5):** one BT1 READY loss during (c) pauses it and adds ≤ 52 s: worst (c) margin +66 s (still ≥ 60 s). Rev-10 overlap assumption: BT1 and the store never charge at once (store /CE high while BT1 charges below READY), so the dark line draw is unchanged.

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

Architecture (round 8): cell+ → fuse F1 → **PACK+** → U_P TPS22950CDDCR (ON = DISCH, RILIM 825 Ω, FLT → 74HC165) → TPS63802 VIN; BQ25173 OUT → PACK+. Cell− → R3 (Kelvin VSS/VINI) → FET1 (DO, via R_DO 2.2 kΩ; Q_K override) → FET2 (CO, via R_G 100 kΩ; Q_OV override) → EB− = GND. Cell-domain kill chain: **BST2** (TLV3012B on R3), **UVK** and **LOT** (TLV7034 quad) → diode-OR → node T → **Q_K** (level) with **U_T** SN74LVC1G123 holding node T for tw, then retry. FET2 permit: **Q_OV** held off only while **Q_EN1** (NTC_OK) is on **and** (**Q_EN2** (G_C, charge) **or Q_EN3** (G_D, discharge, round 8 F1)) is on.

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

**Charge permit (F1): series enables, not a wired-AND.** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever its gate node BLOCK is high; BLOCK has a 1 MΩ pull-up to V_BR. BLOCK is pulled low only through **Q_EN1 in series with (Q_EN2 ∥ Q_EN3)** (DMN2041L-7 each): Q_EN1 gate = NTC_OK (TLV7042 open-drain, 100 kΩ to 3V3: high = in window), Q_EN2 gate = G_C (the store charge grant, §6e, 10 kΩ pull-down), **Q_EN3 gate = G_D** (the discharge grant; round 8, F1: in 7b FET2 stayed off during a permitted discharge, so the session ran through the FET2 body diode; now FET2 follows CO in a session and the Must uses the FET-on path). Reverse feed during a session is still stopped by the IC VCU (CO off), OCV ≤ the bound above; the store charger is off in a session (break-before-make, §6e). A permit needs NTC_OK and a grant actively high; high-Z, reset, a missing pull-up or a lost 3V3 all read as blocked. Firmware reads NTC_OK back on a 74HC165 bit and checks it against its own NTC reading.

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

- Normal maximum store current: 0.317 + burst 0.554 = **0.871 A** (η 0.80, 2.50 V − 0.3 V). Port ILIM min 1.088 A (+25%); discharge-OC min 1.107 A (+27%).
- **ADC ranges (corrected):** CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V wrt GND, offset dividers with the offset taken ratiometrically from the ADS7953 REF; 1.16 mV per LSB referred. Error: relative 0.45% (REF3125 0.2 % [U] + drift 0.1 % [U] + divider 0.1 % [E] + gain 0.05 % [S]); absolute 7.5 mV (CELL+ offset + INL 5 LSB [S] + 0.2 mV; CELL− auto-zeroed at each dark rest, drift since the zero 1.0 mV [E] + gain on ≤ 84 mV). Cell V = CELL+_S − CELL−_S.
- **Thresholds:** V_END set 2.520 V (ceil to mV; true ≥ 2.5002 V); V_DECL_FULL 3.270 V; V_RES 2.57 V (stop band 2.551–2.589 V).
- **The dip vs the drift:** the 210 ms response bounds only the OCV drift (≤ 1 mV). The TX-burst dip is covered by evaluating V_END on the predicted burst minimum (steady reading − 1.20 A × (ESR(EOL, NTC T) + path max)) and by the 1 kHz min-hold; the cell never sees a burst-min below 2.500 V in normal service.
- **CELL−_S is a fail-safe input, not a classifier.** Normal band: −(I_max × (R3 + FETs) + abs) … +abs. **Any** reading outside it → fail-safe at once: U_P OFF, /CE high, CHG_P low. Diagnosis afterwards uses rest readings only (U_P OFF, chargers off): CELL−_S back to 0 within tw max → a kill-chain or OC event; held at ≈ −V_cell → UV / IC power-down; positive → overcharge. The ambiguous OC vs UV indications are therefore never acted on differently in the first 210 ms.
- **Observability:** CELL−_S is scanned at ≥ 100 Hz in every state. A BST2/UVK trip holds FET1 off for tw ≥ 2636 ms, i.e. ≥ 263 consecutive samples: every hardware trip is seen (the 23 µs pulse no longer needs to be).
- **Latch policy:** a trip with U_P OFF (pack-region signature: current with no legitimate load path) → NVS latch at once. A trip with U_P ON (downstream) → one retry after a confirming rest reading and V5, then NVS latch. The latch is read at boot before any enable; if the NVS write fails, a RAM latch blocks every enable for that boot. **Honest limit:** the NVS latch stops firmware re-enables only. The hardware keeps retrying every tw (U_T) whatever firmware does; that hiccup is bounded in §6c, not by the latch.
- **U_P minimum VIN (round 8, F5).** U_P (TPS22950) has no UVLO and VIN min 1.8 V [S]. Floor = UVK fall min 2.242 V − I × (fuse max + R3 max + FET pair + 0.020 Ω copper out and back = 284 mΩ) [C]:

| Current | Basis | VIN floor | vs 1.8 V | Duration |
|---|---|---|---|---|
| ILIM max 1.81 A | [S/C] | 1.726 V | ✗ (not credited) | ≤ tDIOV1 max 128 ms: ILIM max > VDIOV1 max current, the IC opens |
| VDIOV1 max current 1.32 A | [S/C] | 1.867 V | ✓ | sustained (highest current the IC lets persist) |
| normal max 0.87 A | [S/C] | 1.994 V | ✓ | sustained |

Below 1.8 V U_P's behaviour is not credited; BST2, the IC OC and UVK act on current or terminal independently of U_P. **Transient floor:** the lowest legitimate burst-min is V_WORK 2.500 V (firmware ends the session there) vs the UVK release max 2.392 V: 108 mV; E-8 (bench) confirms U_P stays on and recovers for terminal dips to UVK fall min for ≤ the UVK response. **PACK+ observation:** PACK+ → 1 MΩ / 1 MΩ divider → spare ADS7953 channel [U: channel, #10]; firmware compares PACK+ with CELL+_S − I·R_path to see a fuse/FET drop (diagnostic, not credited).

**Excursion table (firmware failed), terminal before UVK acts and the UVK response:**

| Load | Cell | ESR Ω | OCV V | Terminal (no UVK) V | UVK trips? | Response µs | Terminal after | VDD ≥ 1.5 V |
|---|---|---|---|---|---|---|---|---|
| normal max | EOL 25 °C | 0.140 | 2.500 | 2.378 | no (≥ fall min) | — | 2.378 | yes |
| normal max | EOL 25 °C | 0.140 | 2.455 | 2.333 | no (≥ fall min) | — | 2.333 | yes |
| normal max | EOL 5 °C | 0.352 | 2.500 | 2.194 | yes | 230 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 5 °C | 0.352 | 2.455 | 2.149 | yes | 156 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 0 °C | 0.443 | 2.500 | 2.115 | yes | 146 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| normal max | EOL 0 °C | 0.443 | 2.455 | 2.070 | yes | 112 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 25 °C | 0.140 | 2.500 | 2.315 | no (≥ fall min) | — | 2.315 | yes |
| OC max 1.32 A | EOL 25 °C | 0.140 | 2.455 | 2.270 | no (≥ fall min) | — | 2.270 | yes |
| OC max 1.32 A | EOL 5 °C | 0.352 | 2.500 | 2.036 | yes | 113 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 5 °C | 0.352 | 2.455 | 1.991 | yes | 91 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 0 °C | 0.443 | 2.500 | 1.916 | yes | 87 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| OC max 1.32 A | EOL 0 °C | 0.443 | 2.455 | 1.871 | yes | 73 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.500 | 2.246 | no (≥ fall min) | — | 2.246 | yes |
| ILIM max 1.81 A | EOL 25 °C | 0.140 | 2.455 | 2.201 | yes | 227 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 5 °C | 0.352 | 2.500 | 1.862 | yes | 80 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 5 °C | 0.352 | 2.455 | 1.817 | yes | 67 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 0 °C | 0.443 | 2.500 | 1.697 | yes | 65 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |
| ILIM max 1.81 A | EOL 0 °C | 0.443 | 2.455 | 1.652 | yes | 56 | OCV (FET1 off 2636 ms) | yes (C1 holds, τ 0.7 ms) |

Residual (E-8, conservative): during the UVK response (≤ the times above) the terminal may sit below 2.2 V; with FET1 off it returns to the OCV. The cell is never held below the UVK band.

### 6c. Fault coverage, clearing and containment (F3, F4)

**Kill chain (round 8, F4: level + hold).** Every comparator output (BST2, UVK, LOT-S, LOT-I via U_G) → its own RB751S40 → **node T** (100 kΩ to VSS) → **Q_K gate directly**. Node T also drives U_T's B input; U_T Q → D_Q (RB751S40) → node T, so after the comparator releases node T stays high for tw (hold-off) and then FET1 retries. Timing: diode ≤ 50 ns + Q_K gate (Ciss 0.6 nF × 1.8 V at the TLV7034/TLV3012B IOH bound 2 mA [E] → 540 ns) + FET1 gate (≤ 1 µs [E]) = **1.59 µs**, no U_T delay in the path. Comparator tPD: TLV3012B 4 µs [S] at ≥ 100 mV overdrive else 20 µs [E; TI-5]; TLV7034 typical-only, 20 µs bound [E]. Q_K gate high ≥ V_B − 0.1 V (VOH) − 0.37 V (RB751 at 2 mA) ≥ 1.79 V at V_B 2.26 V vs VGS(th) max 1.2 V ✓. U_T pulse tw = K·R·C = **2636–6851 ms** [S/E].

**Masking (F4):** a comparator output stuck high holds node T and Q_K on: FET1 stays off (safe, visible). A stuck-low output is blocked by its diode and cannot hold node T low against another source. U_T dead (Q stuck low) → the level path still kills, with no hold-off (hiccup at comparator speed; the IC and fuse remain). Common causes: the BST2 TLV3012B also provides UVK's REF (BST2 failure loses UVK; LOT and the IC remain); the TLV7034 carries UVK and both LOT channels (package failure loses them; BST2 and the IC remain).

**DO contention:** while Q_K holds FET1's gate low, DO sources ≤ 3.784 V / (RDOH min 2.5 k + R_DO 2.2 k) = **0.81 mA**; Q_K V_DS ≤ 81 µV (RDS(on) 0.1 Ω at VGS 1.8 V [U]) ≪ FET1 VGS(th) min 0.7 V: FET1 is fully off, not partially enhanced.

**Supply V_B** (cell+ Kelvin → R_BS 1.0 k → C_B 22 µF, τ 22 ms, no diode): during tw (FET1 off, terminal = OCV ≥ VDL min) V_B ≥ 2.340 − 280 µA × 1 k = **2.06 V** ≥ 1.8 V (TLV3012B) and ≥ 1.65 V (LVC1G123) ✓. During a fault pulse (terminal collapsed for ≤ 200 µs) C_B loses ≤ 19 mV ✓.

**Coverage sweep (F3).** Pack-region fault of resistance R_f from PACK+ (or the converter input) to GND, every cell state, V0 at float max / V_END / VDL max. Detection uses the **least favourable** values (R3, FETs, fuse at max; trips at their max): I = V0/(ESR + R_ext,max + R_f), terminal = V0 − I·ESR. Covered if: **B** I·R3 min ≥ BST2 trip max; **U** terminal < UVK fall min 2.242 V; **S** terminal ≥ UVK fall min (IC VDD ok) and I·R3 min ≥ VSHORT max (≤ 560 µs); **O** … ≥ VDIOV1 max (≤ 128 ms). Else **R** = residual.

Key (round 7b): **L** = LOT catches it in both modes (idle threshold and session threshold), time = the slower; **Li** = LOT idle threshold only (U_P OFF; during a granted session this point is a session residual until DISCH_P falls, §6c-L). LOT times are fault onset → FET1 off (τ_D max, amplifier, tPD, chain).

| Cell | V0 | R_f 0 Ω | R_f 0.03 Ω | R_f 0.1 Ω | R_f 0.3 Ω | R_f 0.5 Ω | R_f 0.75 Ω | R_f 1 Ω | R_f 1.5 Ω | R_f 2 Ω | R_f 3 Ω | R_f 5 Ω |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | B 6 µs | B 6 µs | B 6 µs | B 22 µs | B 23 µs | B 24 µs | S 560 µs | O 128 ms | O 128 ms | L 111 ms | L 343 ms |
| new, ESR min [E] | 2.500 | B 6 µs | B 6 µs | B 6 µs | B 23 µs | B 26 µs | O 128 ms | O 128 ms | O 128 ms | L 67 ms | L 112 ms | L 355 ms |
| new, ESR min [E] | 2.455 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 67 ms | L 112 ms | L 356 ms |
| new, ESR max | 3.411 | B 6 µs | B 6 µs | B 6 µs | B 22 µs | B 23 µs | B 25 µs | S 560 µs | O 128 ms | O 128 ms | L 111 ms | L 343 ms |
| new, ESR max | 2.500 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 67 ms | L 112 ms | L 355 ms |
| new, ESR max | 2.455 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 67 ms | L 112 ms | L 356 ms |
| EOL 25 °C | 3.411 | B 6 µs | B 6 µs | B 6 µs | B 23 µs | B 23 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 111 ms | L 344 ms |
| EOL 25 °C | 2.500 | B 6 µs | B 22 µs | B 23 µs | B 24 µs | U 146 µs | U 237 µs | O 128 ms | L 50 ms | L 67 ms | L 112 ms | L 356 ms |
| EOL 25 °C | 2.455 | B 22 µs | B 22 µs | B 23 µs | B 24 µs | U 115 µs | U 164 µs | U 253 µs | L 50 ms | L 68 ms | L 112 ms | L 357 ms |
| EOL 15 °C | 3.411 | B 6 µs | B 6 µs | B 22 µs | B 23 µs | B 24 µs | S 560 µs | O 128 ms | O 128 ms | O 128 ms | L 111 ms | L 344 ms |
| EOL 15 °C | 2.500 | B 23 µs | B 23 µs | B 23 µs | B 25 µs | U 91 µs | U 118 µs | U 154 µs | U 313 µs | L 67 ms | L 112 ms | L 356 ms |
| EOL 15 °C | 2.455 | B 23 µs | B 23 µs | B 23 µs | B 26 µs | U 77 µs | U 96 µs | U 120 µs | U 191 µs | U 433 µs | L 113 ms | L 357 ms |
| EOL 5 °C | 3.411 | B 22 µs | B 22 µs | B 23 µs | B 23 µs | B 28 µs | S 560 µs | O 128 ms | O 128 ms | L 67 ms | L 111 ms | L 344 ms |
| EOL 5 °C | 2.500 | B 23 µs | B 23 µs | B 24 µs | U 57 µs | U 66 µs | U 79 µs | U 94 µs | U 131 µs | U 186 µs | L 113 ms | L 357 ms |
| EOL 5 °C | 2.455 | B 23 µs | B 23 µs | B 24 µs | U 50 µs | U 58 µs | U 68 µs | U 79 µs | U 105 µs | U 138 µs | U 273 µs | L 358 ms |
| EOL 0 °C | 3.411 | B 23 µs | B 23 µs | B 23 µs | B 24 µs | U 314 µs | O 128 ms | O 128 ms | O 128 ms | L 67 ms | L 111 ms | L 345 ms |
| EOL 0 °C | 2.500 | B 24 µs | B 24 µs | B 27 µs | U 52 µs | U 59 µs | U 68 µs | U 79 µs | U 103 µs | U 134 µs | U 247 µs | L 357 ms |
| EOL 0 °C | 2.455 | B 24 µs | B 24 µs | U 41 µs | U 46 µs | U 52 µs | U 59 µs | U 67 µs | U 85 µs | U 107 µs | U 168 µs | L 358 ms |

**No residual on the 0–5 Ω grid in the idle mode or in a session** (44 former residual points now LOT-covered). The round-7 residual (1.5–5 Ω, ≤ 1.31 A, ≤ 3.43 W) is closed by LOT; the remaining bands are in §6c-L.

**Nuisance immunity:**

| Check | Legitimate worst | Trip min | Margin |
|---|---|---|---|
| BST2 vs U_P limit (ILIM max × R3 max) | 60.6 mV | 72.7 mV | 12.1 mV |
| BST2 vs U_P turn-on inrush (C_IN 53 µF / tON 0.55 ms, + normal max) | 40.0 mV | 72.7 mV | 32.6 mV |
| BST2 vs a U_P limit overshoot faster than tLIM 5 µs | [U] TI-4 | input RC 1 µs + tPD 20 µs ≥ 21 µs | proof obligation B-S2 / EL-2 |
| BST2 in charge (VINI negative) | < 0 | — | never trips |
| UVK vs the lowest legitimate terminal (V_END burst-min true) | 2.500 V | release ≤ 2.392 V | 108 mV |

**Proof obligations (F3):** EL-2 SPICE of BST2/UVK → U_T → Q_K → FET1 with the TI TLV3012 and LVC1G123 models, at 1.8 V and 3.4 V, low overdrive; TI-5 tPD at 20–100 mV overdrive; TI-2 CSD83325L ISM pulse width vs the response; B-S1 bench: bolted and soft pack-region shorts at EOL-equivalent ESR (added series R), cold; B-S2 bench: U_P turn-on into max C, TX bursts, no trip; X-ESR incoming ESR ≥ 0.5 × DC max. **Fallback** if TI-5 or EL-2 fails: a faster comparator with integrated reference (TLV4041-class [U]) in the same footprint position.

**Repetitive retry stress (F4)** — persistent pack-region short, hardware retries every tw min:

| Item | Value | Limit | Basis |
|---|---|---|---|
| Peak current (ESR min 0.5 × DC max [E], R_ext min, OCV bound) | 31.9 A | FET ISM 52 A [S] (pulse width TI-2) | [C/E; X-ESR] |
| Guaranteed interrupt bound, no ESR assumption (VCU max / R3 min) | 116 A | fuse breaking 200 A UL [S] | [C/S] |
| Response at the peak (overdrive ≫ 100 mV) | 5.7 µs | — | [S/C] |
| Longest covered response (B or U rows) | 433 µs | tw min 2636 ms | [C/E] |
| Duty | ≤ 1.6e-04 | — | [C] |
| Fuse I²t per pulse (worst row) | 0.0049 A²s | 22 % × 5.89 = 1.30 A²s (repetitive pulse derating [E]) | [C] |
| Fuse RMS | 0.043 A | In 1.6 A | [C] |
| FET pair average dissipation | ≤ 0.06 mW | — | [C] |
| Cell drain in hiccup: pulses + DO contention + U_T active + standing | 0.40 + 0.81 + 0.28 + 0.036 = **1.52 mA** | — | [C/S] |
| End state | OCV falls to VDL in ≈ 133 h (C new min, from float) → IC power-down (DO off), BST2 sees no current; UVK edges cannot recur without a load path | — | [C] |
| Charger feed into a PACK+ short (firmware alive) | ≤ 192 mA (BQ25173 CC; OCP 0.9–1.1 A not reached) until firmware sets /CE high on the CELL+_S/PACK+ signature (≤ 210 ms) | — | [S/C] |
| Charger feed, firmware defect keeps CHG_CMD toggling (§6e P5; a hung MCU stops HB → /CE high ≤ 273 ms) | ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = the normal charger branch (V3) | **residual → rev 10 (V19)** | [C] |
| Charger feed, BQ25173 pass shorted | ≤ I_OS max 0.459 A at V_BR (≤ 1.61 W) until U90 OS / firmware | rev-9 bound | [S] |

### 6c-L. LOT: low-trip channel on R3 (round 8: rebuilt for F3, on the shared TLV7034)

**Why not a plain current threshold.** The worst legitimate filtered session current is 0.368 A (η 0.80, the 275 cd/m² store cap, ACT + BT1 top-off, TX bursts through τ_D); with the 15 % margin a current-only threshold sits at ≥ 0.423 A. A 5 Ω fault at VDL max, EOL 0 °C draws only 0.430 A. The session load is constant-power and the fault is resistive, so LOT compares **current against the cell voltage** (R_th = V/I at every state of charge).

**Round 8 changes (F3).** (1) The 7b idle leg (Q_G switching R_KI across R_KB) is gone: Q_G's leakage × 1.6 MΩ and its R_DS(on) entered k untoleranced. Now one fixed 0.1 % string with two taps feeds two comparator channels; nothing switches inside the divider. (2) Both channels and UVK share one TLV7034 quad (one package replaces three TLV3012B for UVK and U_L). (3) The idle channel is gated after the comparator by an AND (AUP1G08) whose second input is IDLE_SEL, an RC node that a grant discharges at once and that re-arms only after the session current has decayed. (4) Every threshold uses the full tolerance stack: 0.1 % + 25 ppm/K × 25 K per resistor, TLV7034 VIO 8 mV and full hysteresis, IB, LPV821 VOS × G, gain tolerance; the detection side adds a 5 % overdrive.

**Circuit (cell domain, VSS = cell−, supply V_B):**

| Ref | Part | Function | Key values |
|---|---|---|---|
| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R 0603 | delay on VINI | τ_D 74–126 ms [C/E] |
| U_A | TI LPV821DBVR (SNOSD36A) | zero-drift gain, G = 1 + 1.00 MΩ/10.0 kΩ (0.1 %) = 101 (±0.32%) | VOS ≤ 10 µV, IQ ≤ 0.79 µA (25 °C) [S], VS 1.7–3.6 V (abs 4.0 V) [S] |
| R_T / R_M / R_B, C_K | 1.270 MΩ / 1.620 MΩ / 100 kΩ, 0.1 % 25 ppm/K; 100 nF C0G at the session tap | session tap (R_M + R_B) and idle tap (R_B) of cell+ Kelvin | k_s 0.5745–0.5760; k_i 0.03334–0.03355; τ_V 68–78 ms |
| U_C ch B / ch C | TI TLV7034 (SLVSE13J) channels B, C (A = UVK, D spare, inputs tied) | comparators, IN+ = U_A out, IN− = taps | VIO ≤ 8 mV, hys 3–25 mV (bound [E]), ICC ≤ 0.75 µA/ch, push-pull out [S] |
| U_G | SN74AUP1G08 (VCC = V_B) | idle out AND IDLE_SEL | VIH 1.6/2.0 V, VIL 0.7/0.9 V, ICC ≤ 0.9 µA [S] |
| Q_INV, R_S, R_G2, C_G | DMN2041L-7 (gate = DISCH_P) / 22 Ω / 220 kΩ / 22 µF X7R 0805 | IDLE_SEL: low ≤ 0.89 ms after a grant; re-arms 0.51–10.9 s after DISCH_P falls | static high margin ≥ 270 mV over VIH at the lowest V_B [C/E] |
| D_OR3, D_OR4 | RB751S40 | session out and U_G out into node T (diode-OR with BST2, UVK) | — |
| U_T | SN74LVC1G123, R 499 kΩ 1 %, C 10 µF X7R 0805 16 V | hold-off for every kill-chain trip (unchanged from 7b) | tw 2.64–6.85 s [C/E; B-S3] |

Fail-safe direction: DISCH_P low, missing, or V_SYS off → Q_INV off → IDLE_SEL high → **idle channel armed (most sensitive)**. Q_INV open → idle armed in sessions too → LOT trips on the first session (store lost, safe, visible). Q_INV short or IDLE_SEL stuck low → session channel only (latent; B-L1 idle case at production). U_A or the TLV7034 dead → LOT (and UVK, same package) lost; BST2 and the IC remain (latent; B-L1). LPV821 is inside 1.7–3.6 V from UVK to the float max 3.411 V; above 3.6 V only in the overcharge-fault rows (≤ 3.784 V < 4.0 V abs max), where LOT is not credited. Charge current makes VINI negative: U_A sits at its low rail, LOT is discharge-only by construction.

**Stuck output cannot mask BST2/UVK (F4).** Node T has a 100 kΩ pull-down and drives the Q_K gate directly; every source (BST2, UVK, LOT-S, LOT-I) enters through its own diode, and U_T's Q feeds back through D_Q. A LOT output stuck **high** holds node T high → Q_K on → FET1 held off continuously (store lost; safe; firmware sees DO-off with the IC normal). A stuck **low** output is isolated by its diode and cannot pull node T down. Neither case masks BST2 or UVK. (In 7b node T only clocked U_T on edges, so a stuck-high LOT blinded later edges.)

**Thresholds (fault current that trips the LOT channel, A; earliest = false-trip side, latest = detection side) [C]:**

| Terminal V | Session earliest | Session latest | Session R_th Ω (latest) | Idle earliest | Idle latest | Idle R_th Ω (latest) | Worst normal filtered I at this V |
|---|---|---|---|---|---|---|---|
| 2.242 | 0.378 | 0.420 | 5.33 | 19.4 mA | 31.0 mA | 72 | — (below the normal domain) |
| 2.500 | 0.421 | 0.468 | 5.34 | 21.9 mA | 33.7 mA | 74 | — (below the normal domain) |
| 2.800 | 0.472 | 0.523 | 5.35 | 24.9 mA | 37.0 mA | 76 | 0.333 A |
| 3.100 | 0.523 | 0.579 | 5.36 | 27.8 mA | 40.2 mA | 77 | 0.299 A |
| 3.411 | 0.576 | 0.636 | 5.36 | 30.9 mA | 43.5 mA | 78 | 0.270 A |

**False-trip analysis:**

| Case | Legitimate worst | Earliest trip | Margin | Basis |
|---|---|---|---|---|
| Session, steady + TX bursts (FW-TX1 10 ms / 200 ms through τ_D min 74 ms, 13.5% of the step); IN− dip through τ_V min (14.4%); 0/5/15/25 °C, new and EOL; η 0.80; burst-min ≥ 2.50 V | worst at 2.543 V, 25 °C: 0.368 A | 0.428 A | ×1.164 (≥ ×1.15) | [C] |
| Session start, idle channel (armed until IDLE_SEL < VIL: ≤ 0.89 ms after the grant); filtered current then ≤ 6.8 mA incl. U_P/TPS63802 C_IN charge 180 µC over τ_D min; at 2.543 V | 6.8 mA | 22.4 mA | ×3.29 | [C/E] |
| Session start, session channel (always armed): rising load + inrush through τ_D min, max over 0–400 ms | — | — | ×1.17 | [C] |
| Session end: filtered current decays (τ_D max) below the idle earliest trip at 2.50 V before IDLE_SEL re-arms | decay ≤ 0.36 s | re-arm ≥ 0.51 s | ×1.4 | [C/E] |
| Charge → discharge switch (U_A leaves its low rail; no overshoot credit taken) | — | — | proof obligation EL-6 | [U] |
| Idle (U_P OFF): board standing draw + U_P ISD at 85 °C | 56 µA | 19.4 mA | ×344 | [S/C] |
| Charging (any mode) | VINI ≤ 0 | — | never trips | [C] |
| Below V_END (firmware failed to stop) | — | — | a trip here is a wanted second UV stop, not a false trip | design |
| Firmware defects: continuous TX, backlight above the 275 cd/m² store cap | may trip | — | trip = store off, line-only (safe direction) | design |

**Coverage edges (largest pack-region R_f that LOT still trips on, least-favourable values) and the hold-off:**

| Cell | V0 | Session edge Ω | Idle edge Ω | Fault-site W just above the idle edge | Response at 5 Ω (idle) |
|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | 5.11 | 78 | 0.149 | 10 ms |
| new, ESR min [E] | 2.500 | 5.08 | 74 | 0.084 | 11 ms |
| new, ESR min [E] | 2.455 | 5.07 | 74 | 0.082 | 11 ms |
| new, ESR max | 3.411 | 5.11 | 78 | 0.148 | 10 ms |
| new, ESR max | 2.500 | 5.07 | 74 | 0.084 | 11 ms |
| new, ESR max | 2.455 | 5.07 | 74 | 0.082 | 11 ms |
| EOL 25 °C | 3.411 | 5.11 | 78 | 0.148 | 10 ms |
| EOL 25 °C | 2.500 | 5.07 | 74 | 0.084 | 11 ms |
| EOL 25 °C | 2.455 | 5.07 | 74 | 0.082 | 11 ms |
| EOL 15 °C | 3.411 | 5.11 | 78 | 0.148 | 10 ms |
| EOL 15 °C | 2.500 | 5.07 | 74 | 0.084 | 11 ms |
| EOL 15 °C | 2.455 | 5.07 | 73 | 0.081 | 11 ms |
| EOL 5 °C | 3.411 | 5.11 | 78 | 0.147 | 10 ms |
| EOL 5 °C | 2.500 | 5.07 | 74 | 0.084 | 11 ms |
| EOL 5 °C | 2.455 | 5.07 | 73 | 0.081 | 11 ms |
| EOL 0 °C | 3.411 | 5.10 | 78 | 0.147 | 10 ms |
| EOL 0 °C | 2.500 | 5.07 | 74 | 0.084 | 11 ms |
| EOL 0 °C | 2.455 | 5.07 | 73 | 0.081 | 11 ms |

**Hold-off (bounded):** onset → FET1 off ≤ **358 ms** over every former-residual grid point (the slower of the two modes; idle mode alone ≤ 11 ms); then FET1 is held off for tw ≥ 2.64 s by U_T and retried. A persistent fault conducts ≤ 358 ms per ≥ 2.64 s: duty ≤ 12.0%; fault-site average, worst grid point (its own response × its own power) ≤ 0.240 W in a session, ≤ 0.0087 W idle (peak 3.43 W at 1.5 Ω), against the round-7 3.43 W continuous. Firmware sees every trip (CELL−_S ≥ 263 samples) and NVS-latches on the pack-region signature (U_P OFF); the hardware hiccup continues regardless, bounded as above, until the IC powers down at VDL.

**New residual bands (stated, not hidden):**

| Band | Mode | Bound | Ends | Basis |
|---|---|---|---|---|
| R_f > idle edge ≥ 73 Ω | any | fault-site ≤ 0.149 W (V0 max, ESR min) | cell discharge to VDL; firmware latch (CELL−_S) | [C] |
| session edge ≥ 5.07 Ω < R_f ≤ idle edge | **only while DISCH_P is granted** | fault-site ≤ 2.17 W (at the session edge, V0 max, least resistance; falls as 1/R_f above it); energy ≤ the session's store energy 2.7 kJ (C max, float → V_END) | DISCH_P falls (firmware V_END / session end, or permit fail-off ≤ 500 ms on a stale heartbeat) → idle threshold after ≤ 11 s → trip ≤ 358 ms | [C/E] |
| Fault masked by charge current (store charger feeding PACK+) | idle or session | cell supplies < the trip current; the charger supplies ≤ 192 mA (the existing charger-feed row, V19) | charge permit (fresh requests, fail-off), firmware charge-progress check (not credited) | [C] |

**FW-LOT (firmware, not credited):** during a session, if the measured cell current exceeds 1.3 × the expected P/V for > 1 s, end the session (DISCH_CMD stops) so the idle threshold applies; NVS-latch and report.

**Standing drain and install-by:** LOT adds ≤ **5.06 µA** (typ 1.89) on the cell in the idle mode (U_A 1.18 [E: 25 °C max × 1.5], string 1.28, AUP1G08 0.9, IDLE_SEL leakage 1.67 [S/E]; the two TLV7034 channels are in prot_leak); in a session add R_G2 ≤ 15.5 µA and the gain network ≤ 3.4 µA. U_T's ICC (20 µA max) is unchanged by the longer tw. Install-by: **23.4 → 22.4 days** (worst start 2.90 V → VDL max; §6d carries the new value).

**Proof obligations (LOT):** EL-6 SPICE (TI LPV821 + TLV3012 models) of the start/end transients and TX bursts at 2.5 V and 3.41 V; B-L1 bench: resistive faults 1.5–100 Ω on PACK+ in both modes, EOL-equivalent ESR, cold, record trip time; B-L2 bench: 275 cd/m² (store cap) session with forced TX at the FW-TX1 cap and BT1 top-off at 2.5 V, no trip over 30 min; B-S3 bench: U_T tw with the 10 µF timing capacitor (K at large C_ext is not tabulated [U]).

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
| LOT U_A or a TLV7034 LOT channel | no trip | the LOT band returns to the round-7 residual | none (latent; B-L1 at production) | BST2; UVK; IC; fuse |
| TLV7034 package (common cause) | dead / unpowered | UVK and both LOT channels lost together | none (latent; B-S1/B-L1 at production) | BST2; IC; fuse |
| TLV3012B BST2 (common cause) | dead | BST2 lost; UVK loses its REF (REF from the BST2 TLV3012B) | none (latent; B-S1) | LOT; IC; fuse |
| Any comparator output (BST2/UVK/LOT-S/U_G) | stuck high | node T high → Q_K on → FET1 held off continuously (round 8 level path) | firmware: DO-off with the IC normal | safe (store lost); no masking |
| Any comparator output | stuck low | isolated by its D_OR diode; other sources still drive node T | none (latent; B-S1/B-L1) | the other channels; IC; fuse |
| D_Q (U_T feedback) | open | no hold-off: hiccup at comparator speed (retry every response + recovery) | CELL−_S trip rate | BST2/UVK/LOT still kill; IC; fuse |
| Q_INV / IDLE_SEL | Q_INV open | idle armed during sessions → LOT trips on the first session | firmware: store never discharges | safe (store lost) |
| Q_INV / IDLE_SEL | Q_INV short or C_G short | idle channel gated always → session channel only | none (latent; B-L1 idle case) | session coverage; BST2; UVK; IC; fuse |
| U_G AUP1G08 | output stuck low / high | as Q_INV short / as a stuck-high comparator | as those rows | as those rows |
| Q_EN3 (F1) | short | FET2 allowed whenever NTC_OK; /CE and the IC VCU still stop charge | none (latent; production test) | /CE; IC VCU; BST2 |
| Q_EN3 (F1) | open | FET2 off in sessions → discharge through the body diode (−0.4 to −0.7 V); session ends early at the firmware cut-off | firmware: session runtime | safe (store under-delivers) |
| C_D | open | no delay: TX bursts trip LOT in sessions | firmware: session trips | safe (store lost) |
| Fuse | open | store lost | firmware | safe |

### 6d. Storage, unpowered (F7): conditional install-by

Conditions (all must hold): stored at 0–25 °C (Stefan: room never below 0 °C or above 25 °C, powered or not); shipped at 2.95 ± 0.05 V (worst 2.90 V); new cell (C ≥ new min 680 F, × 0.75 at 0 °C = 510 F as the bound); cell leakage ≤ 70 µA (the 72 h datasheet value, used as a bound [S]); board draw ≤ LEAK_ON 47.4 µA (max values incl. BST2 TLV3012B, TLV7034 (UVK + LOT), U_T, Q_K, LOT front end 35.5 µA; U_T ICC 20 µA max is the dominant term, its typical is 0.1 µA) [S/C]. Typical board 14.4 µA [E]. Endpoints: VDL max 2.455 V (the latest the IC can power down: first charge then needs the body-diode restart, still automatic) and 2.2 V (FW-LOW: refuse charge → service).

| Start | Leakage case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max (cell bound + board max) | 117.4 | 22.4 | 35.2 |
| 2.90 V | cell bound + board typical | 84.4 | 31.1 | 48.9 |
| 2.95 V | max (cell bound + board max) | 117.4 | 24.9 | 37.7 |
| 2.95 V | cell bound + board typical | 84.4 | 34.6 | 52.4 |

**Install-by (stated, round 8 F8): 21 days** from the ship charge, conditional on all the conditions above (calculated 22.4 days ≥ 21 [C]) to the latest VDL; to 2.2 V 35 days. The round-6b '43 days' used VDL nominal-class values and is withdrawn. A unit past install-by still restarts automatically down to 2.2 V; below that it needs service (FW-LOW, E-7b).

### 6e. Store permits: charge and discharge (lead addition, #10 scope ruling)

The store owns CHG_P and DISCH_P. The rev-4 candidate (SN74LVC1G123 one-shots, CLR = WDO, 2G08 interlock) is replaced: its pulse constant K is not guaranteed at the chosen R/C, it triggers on CLR rising with B high, it has no Q-bar, and 11 → 10 auto-granted the survivor (#10 review F1–F3). Here every time bound comes from passive tolerances and specified Schmitt or comparator thresholds, and every arm is an edge-clocked D flip-flop that a CLR release cannot set.

**Per direction X (C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD):** HB_X → R_s 10 k / C_f 10 nF C0G → SN74AUP2G17 Schmitt buffer → R_p 1 k → C_c 47 nF C0G → BAT54S pump (clamp to GND, transfer) → C_s 470 nF C0G ∥ R_b 470 k 1 % (V_s) → TLV3012B (IN− = V_s, IN+ = its REF × 0.606 via 39.2 k / 60.4 k 0.1 %, R_h 2.0 M output feedback) → **NP_X** (high = idle) → SN74AUP2G14 → **P_X**. Dead time: R_d 100 k 1 % from NP_X, C_d 470 nF X7R, BAT54 reset diode (Dn → NP_X) → SN74AUP2G17 → **DD_X** (high = X idle ≥ t_dead). Arm latch SN74AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, **CLR = PE2 ∧ NP_Y** (SN74LVC08A quad, round 8). Stage 1 **G_X = Q_X ∧ P_X** (same quad), 10 k pull-down. **PE2** = TPS3831K33 RESET (push-pull, valid from V_SYS 0.6 V; VIT− 2.857–2.974 V; td 120–350 ms; MR tied to V_SYS) **∧ WDO_rx** (SN74AUP2G08 gate 1; WDO_rx has a 1 MΩ pull-down at stub B, so an open or unpowered WDO reads asserted). Round 8 (F2): MR is no longer driven by WDO: its 10–30 kΩ internal pull-up [S] would defeat the pull-down. Stage 2: **G2_D = G_D ∧ PE2** (AUP2G08 gate 2) → U_P ON; **/CE = NAND(G_C, PE2)** (SN74LVC1G38 open drain on V_BR) → BQ25173. Stage 1 drives TPS63802 EN (G_D) and Q_EN2 (G_C).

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

**Consumers (round 8, F2: bounds at the consumer pin).** Stage-1 grants (LVC08A, VCC = V_SYS) are high ≥ 2.55 V whenever PE2 can be high (VOH at −4 mA, 3 V row, used as the bound) and low ≤ 0.10 V; stage-2 (AUP2G08) the same. V_SYS off: ≤ Ioff 0.6 µA × the pull-down [S]. The /CE NAND is powered from V_BR, so /CE is defined whenever the charger can run.

| Consumer | Stage | Turn-off after its driving signal falls | VIL max / VIH min | Granted ≥ VIH? | Off and unpowered ≤ VIL? |
|---|---|---|---|---|---|
| BQ25173 /CE = LVC1G38 NAND(G_C, PE2), VCC = V_BR, 100 k pull-up to V_BR | 2 | ≤ 1.0 ms (NAND tpd <= 4.5 ns [S SCES482]; /CE rise 100 k x 15 pF x ln 10 = 3.5 us [C]; charge stop after /CE high not specified [U]: 1 ms [E]) | 0.80 / 2.00 V | /CE low (NAND output on) when G_C ∧ PE2 [S] | /CE pulled to V_BR whenever either input < VIL 0.8 V (NAND VCC = V_BR) ✓ |
| Q_EN2 gate in the BLOCK chain (G_C) | 1 | ≤ 5.0 ms (BLOCK rises via 1 M x Q_OV Ciss <= 2 nF, ln 10 = 4.6 ms [E]) | 0.50 / 2.50 V | ✓ (2.55 V) | ✓ (100 mV) |
| U_P TPS22950 ON = G2_D (10 k pull-down) | 2 | ≤ 1.0 ms (tOFF 15 us + tFALL 120 us typ at 3.3 V [S typ]; bound 1 ms [E]) | 0.35 / 1.00 V | ✓ (2.55 V) | ✓ (100 mV) |
| TPS63802 EN = G_D (100 k pull-down) | 1 | ≤ 1.0 ms (EN falling 0.97-1.03 V [S SLVSEU9D]; shutdown delay not specified [U]: 1 ms [E]) | 0.97 / 1.13 V | ✓ (2.55 V) | ✓ (100 mV) |

TPS61023 EN = VBR_OK (round 8: no longer CHG_P; functional only, not credited as a charge block). U100 and the 47 k / 33.2 k U_P ON divider are removed: the open-drain NAND on V_BR replaces U100, and the 10 k pull-down on a stage-2 AUP output replaces the divider for P13 (below).

**Required properties, with bounds at the consumer (lead round-8 ruling: fail-off ≤ 500 ms at the consumer):**

| # | Event | Mechanism | Bound at the consumer |
|---|---|---|---|
| P1 | HB stuck high, stuck low, pad released (reset, ROM, download) or missing | pump decays, P_X low, G_X and G2_X low | ≤ 273 ms ≤ 500 ms ✓ |
| P2 | Stale command: control task alive but inputs older than T_stale | FW-HB2 stops HB and withholds WDI kicks | ≤ T_stale 0.2 s + 273 ms = 473 ms ≤ 500 ms ✓ (staleness counted from the last fresh input); backstop WDO ≤ 1.84 s after the last kick |
| P3 | MCU hang (HB and WDI both stop) | P1 | ≤ 273 ms ✓ |
| P4 | Fast toggling above 7.2 kHz | input RC + Schmitt reject it | never grants |
| P5 | Slow autonomous toggling by a firmware defect | FW-HB1, FW-HB5, WDI tied to fresh inputs | **residual**, stated; the cell's hardware protection still applies |
| P6 | Power-up | PE2 low (RESET valid from V_SYS 0.6 V, low until VIT+ and td ≥ 120 ms; WDO_rx low until the TPS3430 drives it); latches cleared; stage 2 held off by PE2 | no grant before PE2 + a fresh request (≥ t_on) |
| P7 | Power-down, brownout (V_SYS < 2.974 V max) | RESET low ≤ 20 µs → PE2 low → stage 2 off and CLR | ≤ 20 µs + 5 ms |
| P8 | **WDO assert (dominant)** | WDO_rx low → PE2 low (AUP ≤ 5 ns) → /CE high, U_P off directly, and CLR clears both latches → G_C, G_D low → Q_EN2 and TPS63802 off. Independent of the latches, the pump and the stage-1 gates | ≤ 1 µs + 5 ms ✓ |
| P8r | WDO release | PE2 rises; a CLR release never clocks the D flip-flop; P_X is already high, so there is no edge | **no re-grant** until firmware stops HB ≥ t_off max (268 ms) and restarts it (FW-HB4: fresh re-arm) |
| P9 | Brief brownout the MCU survives | latch cleared; P_X stays high, no edge | no re-grant until FW-HB4 |
| P10 | Both requested (any order or skew) | CLR_C = NP_D low and CLR_D = NP_C low clear both latches; CLR dominates a coincident clock | both off |
| P11 | 11 → 10 | both latches stay cleared; the survivor has no edge | no grant until the survivor restarts with the other idle ≥ t_dead |
| P12 | **Break-before-make** X → Y | Y's latch arms only if DD_X is high (X idle ≥ t_dead) | gap ≥ 25.8 ms − logic − slowest consumer 5.0 ms = **20.8 ms ≥ 0 ✓** |
| P13 | V_SYS below 0.8 V (below the logic supply spec) | /CE: the NAND on V_BR sees both inputs ≤ V_SYS < VIL 0.8 V → /CE high ✓. TPS63802 EN ≤ V_SYS < 0.97 V (falling threshold min) → true shutdown ✓. U_P ON ≤ V_SYS may exceed VIL 0.35 V, but U_P's input is then fed by a converter that is off (TPS63802 load-disconnect) and the BLOCK pair needs G_C | charge **and** discharge **off** ✓ |
| P14 | V_SYS off with V_BR up | pull-downs: Ioff 0.6 µA × 10 k = 6 mV (grants), × 100 k = 60 mV (TPS63802 EN) < 0.97 V; /CE pulled up to V_BR | **off** ✓ |
| P15 | Single stuck output | G_D stuck high → U_P gated by PE2 (WDO) and FW-HB5; G2_D stuck high → converter EN = G_D low → no input; G_C stuck high → /CE via PE2; NAND stuck low → BLOCK still needs G_C, FET2 stays off unless a discharge is granted (then the IC VCU applies); PE2 stuck high → latches still follow P_X and the pump (P1) | no single stuck output holds a grant through a WDO; two stuck outputs are a double fault |

**Firmware rules (handed to firmware via #10):**

- **FW-HB0 (round 8).** Start HB only after reading PE2 high (74HC165 spare bit) or after ≥ t_off max (268 ms) with no HB edges since boot, so a WDO release always sees a fresh request.
- **FW-HB1.** HB_X is toggled only by direct GPIO writes in the control loop, half-period 8–10 ms (period 16–20 ms); a late edge is tolerated up to 55 ms. No LEDC, RMT, PCNT, MCPWM, timer ISR, ETM or DMA may own GPIO54/55 (build-time check on the pin map).
- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, and only when every input the store decision uses is fresh (≤ T_stale = 0.2 s). Otherwise HB stops low and kicks are withheld.
- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = 353 ms, then start HB_Y.
- **FW-HB4.** Re-arm after any reset, brownout, WDO or a read-back of P_X without G_X: stop HB_X for ≥ t_off max, then restart.
- **FW-HB5.** Self-test at each start and every 60 s while active: G_X high within t_on max (200 ms) and low within t_off max on each stop.
- **FW-HB6.** Production: burn DIS_PAD_JTAG; freeze test (#10 BR-P8) with pad JTAG active and the MCU halted: DISCH_P and CHG_P stay low.

**Stub B boundary ports (store permit block, round 8):**

| Port | Dir (stub B) | Domain | Meaning | Default / fail state |
|---|---|---|---|---|
| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | 100 k pad pull-down; static = no request |
| DISCH_CMD | in | 3V3 | GPIO54 (MTDO), dynamic discharge request | 100 k pad pull-down; static = no request |
| WDO_N | in | 3V3, open drain | TPS3430 WDO; pull-up on the #10 side ≤ 100 kΩ [ask #10] (must be ≤ ~428 kΩ for VIH 2.0 V at V_SYS 2.857 V against the 1 MΩ pull-down) | **1 MΩ pull-down in stub B**: open / unpowered = asserted = clear |
| V_SYS, GND | power | 3V3 | permit logic supply, monitored by the TPS3831K33 in the block | V_SYS < 2.974 V = clear |
| V_BR | power | V_BR | supply of the /CE NAND (SN74LVC1G38) and the /CE pull-up | — |
| NTC_OK | in | 3V3 | hardware cold/hot window (Q_EN1 in the BLOCK chain) | low = no charge |
| CE_N | out | V_BR, open drain | BQ25173 /CE = NAND(G_C, PE2), 100 k pull-up to V_BR | high (charge off) unless granted |
| BLOCK chain gates | out | cell | Q_EN2 = G_C (charge), Q_EN3 = G_D (discharge, round 8 F1) in parallel, in series with Q_EN1 = NTC_OK | FET2 blocked unless a grant |
| CONV_EN | out | 3V3 | TPS63802 EN = G_D, 100 k pull-down | low = converter in true shutdown |
| DISCH_P (G2_D) | out | 3V3 | U_P TPS22950 ON, 10 k pull-down | low |
| PE2, RB_CHG_P, RB_DISCH_P | out | 3V3 | read-backs to 74HC165 spare bits (FW-HB0/HB5) | — |

Removed against round 7: U100 (BQ25173 /CE NAND on the old CHG_P), the 47 k / 33.2 k U_P divider, MR = WDO, the second-stage AND on CHG_P (replaced by the V_BR NAND, which is itself the second stage). TPS61023 EN moves to VBR_OK.

**Acceptance matrix (bench, #10 test plan; scope at each consumer pin):** as round 7 plus: WDO asserted during a charge and during a discharge with HB still running (consumer off ≤ 1 µs + consumer bound); WDO_N open; WDO release with HB running (no re-grant); V_SYS forced to 0, 0.5 and 0.8 V with V_BR up (/CE high, CONV_EN < 0.97 V). Pass: every bound in P1–P15 at the pins.

**Parts (round 8):** SN74AUP2G17DCKR ×2, SN74AUP2G14DCKR ×1, SN74AUP1G74DCUR ×2, SN74LVC08APWR ×1 (CL_C, CL_D, G_C, G_D; datasheet SCAS283 to verify [U]; fallback 2 × SN74AUP2G08), SN74AUP2G08DCUR ×1 (PE2, G2_D), SN74LVC1G38DCKR ×1, TLV3012BIDBVR ×2, TPS3831K33DQNR ×1, DMN2041L-7 ×1 (Q_EN3), BAT54S ×2, BAT54 ×2, C0G 47 nF ×2, C0G 470 nF ×2, X7R 470 nF ×2, 10 nF C0G ×2, 1 M (WDO_rx), 100 k (CONV_EN), resistors as above. Stock: [U] except TLV3012BIDBVR (Mouser 3,019 at 2026-12-14 15:56 PT).

### 6f. #10 rev 7 alignment and BT1 outside the permits (round 7; corrected in round 8)

| #10 item | Store answer | Bound |
|---|---|---|
| T_OFF (BR-P7, BR-P9) | command stops (or goes stuck/stale/missing) → grant low → slowest consumer off | **T_OFF ≤ 273 ms** (268 ms permit + 5 ms consumer) [C/S/E] |
| BR-P7: I²C stall > 5 s → withdraw | acceptable for the store: during the stall the cell stays inside hardware limits that use no bus (IC VCU/VDL/OC, BST2, UVK, NTC window, U_P ILIM, the fuse). FW-HB2 (T_stale 0.2 s) withdraws earlier anyway | ≤ 5.15 s + 273 ms = 5.42 s (#10 bound); store rule ≤ 0.47 s |
| BR-P9: unknown ID → withdraw | firmware stops both commands | ≤ 50 ms + 273 ms = 323 ms |
| BR-P8: freeze test | FW-HB6; no 'benign discharge' argument is used (round 8: P13 closed by the V_BR NAND and the TPS63802 EN threshold, P15 by stage 2 on PE2) | bench (#10 test plan) |
| BR-P6: per-rail safe state | V_SYS < 0.8 V: P13 (both off); 0.8 V–VIT−: PE2 low → stage 2 off and CLR (P6/P7); V_SYS up, MCU in reset/ROM/download: P1 (pads released, pump decays); V_SYS off, V_BR up: P14; V_BR off: no charge source exists (every source is V_BR-derived) | §6e P1–P15 |
| TPS61023 EN | **not credited** as a charge block (a disabled boost is not a disconnect, BR-P6); the charge blocks counted are /CE (LVC1G38 NAND on V_BR) and FET2 via Q_EN2; round 8: TPS61023 EN = VBR_OK | — |

**BT1 (lead ruling on #10 rev 7):** BT1 is outside the store permits. Its charger (U2 TPS61094, fed from VBUCK ahead of U90) may charge with an invalid board ID or with the bus lost, and CHG_INH defaults to charge-allowed. Withdrawn from this study: **B-I1**, the CHG_INH pull-up inhibit at reset, the FW_CHG_INH leg and the 'BT1 top-off waits for store V5' rule. Kept on the store side: **BT1-first** — the store /CE stays high (no store charging) until BT1 READY + T_HANDOFF, and READY loss raises /CE at once (V18).

**DISCH OR (BT1 charge inhibited while the store discharges): not needed for the line budget, dropped (round 8 corrected text).** The round-7 text cited a '3.0 VA cap' and '+0.274 W'; both were wrong references. The binding limit is **3.25 VA sliding 200 ms from 1 s** (16 VA in the first second). The #8 recheck with BT1 charging from reset (bt1_reset_recheck.out.md, commit a025135) gives boot state E2 = **3.022 VA ≤ 3.25 VA (margin 0.228 VA)** [C]. A store discharge adds no line draw (the store is behind U90 and only feeds V_BR), so BT1 charging during a session cannot raise the line VA; it shifts branch power from line to store, which is the full BT1 debit in §3 (round 8, F6). The low-line CHG_INH (buffer §9c) is a #10 firmware function and is unaffected.

**First second (round 8 corrected): no delta.** buffer.py's first-second load already uses REST_MAX, which includes HOLDCHG (0.176 W), i.e. BT1 charging from reset was already counted; the rev-9 16.94 VA stands for the store side (store charger and U_P are off until a fresh re-arm). **Low-line start-up (17.5 VAC, lowline_dyn):** the bus settles at **17.71 V** with BT1 charging (was 18.36 V), per bt1_reset_recheck.out.md; the #8 owner is reviewing questions 1–2 from that recheck.

### 6g. Round 8 summary (review #9 7720789338, F1–F9, and simplification)

| Finding | Round 8 resolution | Evidence |
|---|---|---|
| F1 discharge path | Q_EN3 (gate = G_D) in parallel with Q_EN2, in series with Q_EN1 (NTC_OK): FET2 follows CO during a permitted discharge; cold (NTC out of window) stays on the body diode (L-C exception) | §6a table; Must rerun below |
| F2 fail-off | T_OFF ≤ 273 ms at the slowest consumer (≤ 500 ms ✓); stale command ≤ T_stale 200 ms + 273 ms = 473 ms ✓; WDO dominant through PE2 at stage 2 and CLR (≤ 1 µs + consumer), MR tied (its internal pull-up would defeat the WDO pull-down), fresh re-arm (edge-clocked latch, FW-HB0/HB4), break-before-make at the consumer (P12) | §6e consumers table, P1–P15 |
| F3 LOT tolerance and transients | fixed 0.1 % string with two taps on two TLV7034 channels (no switch inside the divider); false-trip margin ≥ 1.16 ×; start/end transients bounded | §6c-L |
| F4 masking | level kill chain: every source diode-ORed to node T driving Q_K directly, U_T only holds it; a stuck-high output holds FET1 off (safe), a stuck-low output is isolated by its diode; neither masks BST2 or UVK | §6c, FMEA |
| F5 UVK floor, PACK+ | U_P VIN floor table (ILIM max, VDIOV1 max, normal max); transient floor V_WORK vs UVK release; PACK+ divider to a spare ADC channel (diagnostic) | §6b |
| F6 Must at η 0.80/0.85 | at 300 cd/m²: η 0.85 15.9 min (+54 s), η 0.80 14.7 min (-21 s) → miss. Fix: store backlight cap **275 cd/m²**: η 0.85 17.7 min (+159 s), η 0.80 16.3 min (+78 s), 15 °C room, EOL, full BT1 debit. B-E1 stays release-blocking | §3 |
| F7 settled full | STAT polarity per SLUSE15: steady LOW = VOUT > 98 % VREG, HIGH = charging, blink = fault; necessary, not credited | §3 |
| F8 install-by | stated as **21 days**, conditional (calculated 22.4 days) | §6d |
| F9 LPV821 second source | **H-LOT-SRC** recorded as a pre-freeze hold: qualify a second zero-drift op-amp (VOS ≤ 10 µV, IQ ≤ 1 µA, 1.7 V supply) or re-derive the LOT string for it | hold |

Recharge with the BT1 tail and BT1 READY worst case 19.87 min: worst margins (a) 238 s, (b) 538 s, (c) 118 s (all ≥ 60 s); one READY loss leaves (c) ≥ 60 s (§5c).

**Part count (protection + permit blocks; ICs, discretes and passives in each block; decoupling capacitors excluded) [C, hand count from the parts lists in §6a, §6c, §6c-L, §6e]:**

| Block | Round 7b | Round 8 | Change |
|---|---|---|---|
| Permits (§6e) | 43 | 43 | − U100, − the 47 k/33.2 k divider, − one AUP2G08; + SN74LVC08A quad, + SN74LVC1G38 /CE NAND, + WDO_rx 1 M, + CONV_EN 100 k |
| Charge permit (§6a) | 6 | 7 | + Q_EN3 (F1) |
| Kill chain (§6c) | 20 | 20 | − UVK TLV3012B, − Q_G; + TLV7034 quad (UVK + both LOT channels), + D_Q |
| LOT (§6c-L) | 17 | 14 | − U_L TLV3012B (now TLV7034 ch B/C), − Q_G switch leg (R_KI); single 3-resistor string |
| **Total** | **86** | **84** | −2, and two fewer comparator packages (one shared TLV7034) |

**Simplifications considered and rejected (each would lose a stated bound):**

- Drop BST2 (rely on the IC short detect): the IC VDD can collapse within its tshort (560 µs) in a cold bolted short; BST2 acts in ≤ 26 µs.
- Drop UVK: U_P (TPS22950) has no UVLO and the IC's tDL is up to 128 ms; UVK is what holds the terminal off below 2.2 V.
- Drop the LOT idle channel: the lead's Q-L2 ruling needs the 1.5–5 Ω band held off when no session is running.
- Drop U_P (port switch): its ILIM and OFF state are the discharge permit's hardware consumer and the reverse-feed block.
- Drop U_T (hold-off): without it the kill chain hiccups at comparator speed (FMEA D_Q open row).
- Merge the two permit comparators into one dual: a single package failure would then take both directions; kept as 2 × TLV3012B.
- Remove the dead-time network: break-before-make at the consumer (P12) would rest on firmware timing alone.
- Open-drain diode-clamp kill chain instead of Q_K: gate off-margin only ≈ 0.2 V at the lowest V_B.
- Integrated load switch with built-in permit logic: none found with an edge-armed latch and a WDO-dominant clear; U_P stays.

**Holds carried:** H-LOT-SRC (new, pre-freeze); fallback protection IC (pre-freeze); H-STORE-SRC; H-STORE-LIFE; Eaton items as conservative assumptions plus sample inspection (vent at either end).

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
| V6 | Charger sequencing | BQ25173 /CE off by default (100 k pull-up to V_BR, NAND output off); TPS61023 EN = VBR_OK (round 8); never overlap WIN or the U90 inrush; V_PRE capacitor charge ≈ 83 µC per enable [E] | design |
| V7 | Always-on 3V3 load added (REST side) | **2.57 mW** (0.779 mA) | TLV7042 (NTC cold/hot), 2 ch x 0.9 uA max 0.006 mW [S SLVSE13J]; NTC divider, worst at 70 C (10 k + NTC) 0.928 mW [C]; NTC threshold string 200 k 0.054 mW [E design]; NTC_OK pull-up 100 k (worst: output low, out of window) 0.109 mW [E design]; CHG_P / DISCH_P grant pull-down 10 k (one grant high at a time; the other is low) 1.089 mW [E design]; Permit logic quiescent (round 8): 2 x TLV3012B 3.6 uA + TPS3831 0.5 uA + 6 x AUP 0.9 uA + SN74LVC08A 10 uA [S class; verify SCAS283] + 2 x REF divider 12.6 uA 0.159 mW [S/C]; WDO_rx pull-down 1 M at stub B (WDO high = not asserted) 0.011 mW [E design]; TPS63802 EN pull-down 100 k (only while G_D is high, i.e. in a session) 0.109 mW [E design]; Permit pumps while toggling: 2 x (C_c 47 nF x 3.3 V x 50 Hz + HB filter 10 nF x 3.3 V x 100 Hz) 0.073 mW [C]; Dead-time RC 100 k from NP_X (idle high) to C_d: no DC after charge; Schmitt input only 0.000 mW [C]; BQ25173 STAT pull-up 330 k (STAT low at float) 0.033 mW [E design; STAT leakage 1 uA max -> 0.33 V drop [S]] |
| V7b | V_BR pull-ups (behind U90) | 0.153 mW max | Q_OV gate pull-up 1 M to V_BR (pulled low by the Q_EN1/Q_EN2 permit pair) 0.011 mW [E design]; BQ25173 /CE pull-up 100 k to V_BR (LVC1G38 output low = charge enabled) 0.109 mW [E design]; SN74LVC1G38 on V_BR, ICC 10 uA max 0.033 mW [S SCES482 class] |
| V8 | Cell-side standing draw (not line) | 47.4 µA; 38.2 µA after a UV trip | [S/E] |
| V9 | Store thresholds | V_RES 2.57 V, V_END 2.520 V (burst-min prediction); UVK 2.242–2.365 V; IC VDL 2.340–2.455 V | [C] |
| V10 | TPS63802 (VIN 1.3–5.5 V) behind U_P | unchanged | [S SLVSEU9D] |
| V11 | Store debit per TPS63802 enable | ½ × 44 µF × 1.2 × V_BR max² = 0.25 mJ + IQ × t_on [U] | [C/S] |
| V12 | Backfeed into the cell | U_P OFF blocks; with U_P ON counted as a V_BR-derived source ≤ 0.434 A, stopped by IC VCU (FET2), OCV ≤ 3.784 V, peak ≤ 3.976 V; RCB/PFM not credited | [C] |
| V13 | U_P TPS22950CDDCR, RILIM 825 Ω | ILIM 1.09–1.81 A; IQ 60 µA ON (store side) | [S/C] |
| V14 | ADC CH11 = CELL−_S; ranges CELL+_S −0.25…4.50 V, CELL−_S −4.50…0.25 V; ≥ 100 Hz scan in every state | design |
| V15 | 74HC165 bits: U_P FLT, **BQ25173 STAT, NTC_OK, CHG_P, DISCH_P, PE2 readback** (6 bits, round 8 adds PE2 for FW-HB0; + 2 ADC channels PACK+ and I_PACK [U, #10]; + P_C, P_D optional; spare-bit availability to confirm on rev 10) | delta request |
| V16 | Permit inputs: CHG_CMD = GPIO55, DISCH_CMD = GPIO54 (dynamic, §6e); FW_CHG_OK GPIO removed (G_C drives Q_EN2); WDO_N input gets a 1 MΩ pull-down in stub B (#10: WDO pull-up ≤ 100 kΩ) | 0 extra GPIO | design |
| V17 | Cell-side direct draw of the new protection (BST2 + UVK + U_T + Q_K + LOT) | standing ≤ 35.5 µA (typ 9.2) (in V8); after a trip, for tw: U_T ≤ 280 µA + DO contention ≤ 0.81 mA | [S/C] |
| V17b | Replenishment of V8 by the charger (line side, dark) | ≤ 0.565 mW average (I × 3.37 V / η 0.7), inside the existing dark-charge allowance | [C] |
| V18 | BT1 order / interlock | BT1 outside the store permits (CHG_INH default charge-allowed, owned by #10); store side: /CE high until BT1 READY + 2 s; READY loss → store /CE high and DISCH_CMD stopped; BT1 keeps charging after READY (tail ≤ 79 s, store charge sees HOLDCHG) and refills in a session (full debit, §3); B-I1 and the DISCH OR withdrawn (§6f, line budget 3.25 VA: E2 3.022 VA) | design |
| V19 | Line, first second, H-VA-FAULT | first second: **no delta** (REST_MAX already includes HOLDCHG; store charger and U_P off until a fresh re-arm); 3.25 VA from 1 s: E2 3.022 VA with BT1 charging; low-line start-up 17.71 V (bt1_reset_recheck.out.md); new V_BR/3V3 pull-ups in V7/V7b; fault: charger into a PACK+ short ≤ the V3 branch continuously only if a firmware defect keeps the charge heartbeat running (§6e P5; a hung MCU stops HB, so the grant falls ≤ 273 ms); pass short ≤ I_OS max (rev-9 bound). **Inputs for the owner; no pass claim here.** | [C] |
| V20 | New parts (round 8) | TLV3012BIDBVR ×1 (BST2), **TLV7034 ×1** (UVK, LOT-S, LOT-I, spare), SN74LVC1G123DCUR (U_T), DMN2041L-7 ×4 (Q_K, Q_OV, Q_EN1, Q_EN2) + Q_EN3 in V21, RB751S40 ×5 (D_OR1–4, D_Q), R_BS 1 k, C_B 22 µF, UVK 866 k / 1.00 M 0.1 % + 220 pF, U_T 499 k 1 % + 10 µF X7R, node-T 100 k. **LOT:** LPV821DBVR, SN74AUP1G08 (U_G), DMN2041L-7 (Q_INV), 100 k 1 % + 1.0 µF X7R (τ_D), 1.00 M / 10.0 k 0.1 % (gain), string 1.270 M / 1.620 M / 100 k 0.1 % 25 ppm/K + 100 nF C0G, IDLE_SEL 220 k + 22 µF X7R + 22 Ω; PACK+ divider (2 × 1 M) and I_PACK RC (10 k / 100 nF) to spare ADC [U, #10] | design |
| V21 | Permit block (§6e) | round 8: SN74AUP2G17 ×2, SN74AUP2G14, SN74AUP1G74 ×2, SN74LVC08A, SN74AUP2G08, SN74LVC1G38 (on V_BR), TLV3012B ×2, TPS3831K33, BAT54S ×2, BAT54 ×2, DMN2041L (Q_EN3), WDO_rx 1 M, CONV_EN 100 k; replaces U151/U153/U154, U100 and the 47 k / 33.2 k divider; 3V3 load in V7 | design |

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

