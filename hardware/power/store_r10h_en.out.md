# Round 10h implementation check: shutdown topology (calculation only)

No hardware was touched; nothing was ordered, built or energized. Source: store_r10h.py / store_r10g.py at 81d641d (imported). Tags: [S] datasheet, [E] estimate or bound, [C] calculation, [U] unknown.

**Result: STOP.** The accepted 10h-P shutdown does not shut anything down on this topology, and no shutdown of the layers alone can bring the board share to ≤ 11 µA at datasheet maxima, because the PACK+ loads stay on the cell.

## E1. 10h-P as accepted: EN in each state

Topology (store_r10d netlist): CELL+_T → F1 → TCO1 → PACK+, no switch. The pairs are on the negative side: CELL−_T → R_SH → N → R_LIM1 → L_M → R_LIM2 → P → Q_B → M → Q_A → GND. EN_x is referenced to CELL−_x (= CELL−_T through R_RET_x). So PACK+ − CELL−_x = V_cell in every state, tripped or not.

| State | V_PRE − CELL−_x | PACK+ − CELL−_x | EN_x = max − V_F (BAT54C ≤ 0.24 V) | LDO |
|---|---|---|---|---|
| line, pairs closed | ≈ 3.78 V | 2.35–3.80 V | ≥ 2.11 V (≥ VEN(HI) 1.1 V) | on |
| line, tripped | 2.2–7.6 V | 2.35–3.80 V | ≥ 2.11 V (≥ VEN(HI) 1.1 V) | on |
| no line, pairs closed | ≈ GND float | 2.35–3.80 V | ≥ 2.11 V (≥ VEN(HI) 1.1 V) | on |
| **no line, tripped** (the 30-day case) | ≈ GND float | **2.35–3.80 V** | ≥ 2.11 V (≥ VEN(HI) 1.1 V) | on |

EN never falls below 2.11 V, so the LDOs, window ICs, amplifiers and strings stay powered. Tripped draw = 10g 263.52 µA + R_EN 3.49 µA = **267.01 µA → 2.3 d** to 2.20 V (EOL 0 °C). The 10h STOP calculation's 10.79 µA board figure assumed PACK+ collapses; that premise is false for low-side pairs.

## E2. GND float after a trip: a GND-referenced hold cannot work

With the pairs open and no line power, PACK+ loads pull GND up toward PACK+ and the return paths pull it back to CELL−. Return paths in parallel with the open pairs (all exist in the 10g netlist):

| Path | Element | Current at float V_f |
|---|---|---|
| CELL−_T readback | R_ser2a + R_ser2b 218 k into U_RB IN2; U_RB unpowered, IN2 below V− (GND) → input clamp | (V_f − 0.3 V)/218 k |
| CHG_A level shift | Q_M_A body diode (source GND) → G_CHGA → R_CHG_A 218 k → VDD_A → TPS7A02 60 Ω discharge | (V_f − 0.3 V)/218 k |
| Open pairs | AON5820 off-state (DSG FET blocking) | ≤ 1.00 µA (25 °C), 5.00 µA (55 °C) [S] |
| Override level shift | Q_LS base-collector → R_LS1 + R_LS2 → R_LG 2.0 M → VDD_A | ≤ 0.4 µA (not credited) |

- Float with the 10g PACK+ loads: **0.45 V** (25 °C maxima, 2.37 µA) and **1.27 V** (hot maxima, 11.17 µA) [C].
- A GND-sensing P-FET hold (source cell+, gate GND) is off only if GND ≥ V_cell − 0.5·V_th,min = 2.10 V at UV_A min. Holding the float there takes ≥ **18.78 µA** through the return paths, all of it from the cell: more than the whole board share. An N-FET open-detector (gate GND, source CELL−) needs ≥ 1.0 V of float; that is not guaranteed either (it is set by load leakage, not by design). **GND sensing is rejected; the hold must be command-based.**

## E3. PACK+ loads that stay on the cell (10h-P set two of them to 0)

All return through the paths in E2, whose capacity at the floats above exceeds the loads, so the cell supplies their full current.

| Load | 25 °C max µA | Hot max µA | Basis |
|---|---|---|---|
| BQ25173 IQ_OUT (OUT 4.2 V, IN floating, CE high) | 0.60 | 0.80 | S SLUSE48: 0.6 µA 25 °C / 0.8 µA TJ < 105 °C |
| TPS22950 ISD (ON low) | 0.40 | 9.00 | S: 0.4 µA 25 °C / 9 µA −40…85 °C (VIN 5 V) |
| TPS63802 ISD into VIN (EN low) | 0.60 | 0.60 | S: 600 nA −40…85 °C; **EN state in the tripped case is #8's [U]** |
| CELL+_S and PACK+_S readback tops (10 M) | 0.77 | 0.77 | C (V/10 M at 3.8 V) |
| BQ FB divider R_FBT + R_FBB (PACK+ → GND) | 0.00 | 0.00 | **value not in the model [U]**; ≥ 1 MΩ assumed → ≤ 3.8 µA not counted |
| **Total** | **2.37** | **11.17** | 10h-P counted 1.28 |

The TPS22950 hot figure alone (9 µA, only maximum published above 25 °C) nearly fills the 11 µA board share. If U_STO (TPS63802) stays enabled in the tripped state, it restarts whenever PACK+ − GND exceeds its 1.7 V UVLO rising threshold and its draw is then limited only by the return paths (≈ V_cell/110 k) [U, #8 owns U_STO EN].

## E4. Corrected hold (option C): armed = DSG_A AND DSG_B, OR line present

Any trip of either layer drops both LDOs (fail-off: an unpowered layer's gates are held off by R_GS 10 M). With line power the line sense keeps both layers up, so every 10g behaviour with line present (latches, override, below-floor charging, break-before-make) is unchanged. Without line power, any trip turns the store off until line power returns (POR clears the latches: the ruled clear-on-power-loss rule).

| Ref | Part | Connection |
|---|---|---|
| Q_AND | DMG1024UV-class dual N (Vth ≤ 1.0 V) [U: MPN/stock to verify] | Q_AND1 gate G_DSGA, source CELL−_A; Q_AND2 gate G_DSGB, source = Q_AND1 drain; drain X |
| R_X | 240 k 1 % | X → VDDF_A |
| Q_EN | DMG1013T | source VDDF_A, gate X, drain EN_SH (U_LDOA.EN, U_LDOB.EN) |
| R_EN | 240 k 1 % | EN_SH → CELL−_A |
| Q_LN | DMG1013T | source V_PRE, gate → R_GLN → GND, drain → R_LN |
| R_GLN | 1 M | Q_LN gate → GND |
| R_LN | 150 k 1 % (L10-4 crossing ≥ 108.9 k) | Q_LN drain → EN_SH |
| Q_STRA, Q_STRB | DMG1012T | gate VDD_x, string and R_UB returns → CELL−_x (as 10h-P) |

**+9 parts → 178** (10h-P's D_EN, C_EN not used: with a command hold the LDO drops only after a gate is already low, so no hold-up capacitor is needed for the PACK+ short race).

| Check | Value | Limit | Basis |
|---|---|---|---|
| VDDF_A at UV_A min (D_VDD 0.32 V, R_VDD × 0.3 mA) | 1.965 V | — | C |
| Q_AND1/2 V_GS armed (G_DSG ≈ VDD ≈ VDDF in dropout) | ≥ 1.97 V | ≥ V_th,max 1.0 V ✓ | C |
| Q_EN V_SG armed | ≥ 1.97 V | ≥ 1.0 V ✓ | C |
| EN_SH armed (no line) | ≥ 1.96 V | ≥ VEN(HI) 1.1 V ✓ | C |
| X when disarmed: IDSS × R_X | ≤ 242 mV below VDDF | Q_EN V_SG ≤ 0.5·V_th,min = 0.25 V ✓ | E (IDSS bound) |
| EN_SH disarmed: IDSS × R_EN | ≤ 242 mV | ≤ VEN(LOW) 0.3 V ✓ | E |
| EN_SH, line present, tripped (V_PRE − CELL− ≥ 2.2 V) | ≥ 1.34 V | ≥ 1.1 V ✓ | C |
| EN_SH, line present, max (V_PRE_HI + V_cell) | ≤ 4.79 V | ≤ 6.0 V ✓ | C |
| Q_LN V_SG with line (V_PRE − GND) | ≥ 3.68 V | ≥ 1.0 V ✓ | C |

**Normal-state cost:** R_X and R_EN carry VDDF/240 k each while armed: 21.59 µA at the ship voltage → install-by **12.1 d → 12 d** (10g 13.5 → 13 d accepted) ✗. The 240 k values are forced by the 1 µA IDSS bound; with a bench-qualified ≤ 0.1 µA they become 2.4 M and the cost falls to 2.16 µA (13.3 d).

**Tripped draw, option C (no line, both LDOs off):**

| Term | 25 °C µA | Hot µA | Basis |
|---|---|---|---|
| String A at 3.0 V (+ R_fb/R_pu branch) | 2.00 | 2.00 | 10h-P row (E bounds as 10h) |
| String B at 3.0 V (+ R_fb/R_pu branch) | 2.00 | 2.00 | 10h-P row (E bounds as 10h) |
| TPS7A0233P x 2 (layer rails) IGND | 2.00 | 2.00 | 10h-P row (E bounds as 10h) |
| NODE_UV_A / UVOC_B dividers R_UT (2 x 59.0 k) + R_UB (2 x 783 k at the cell max) | 1.00 | 1.00 | 10h-P row (E bounds as 10h) |
| Q_STRA, Q_STRB DMG1012T off (IDSS, V_DS ≤ cell) | 2.00 | 2.00 | 10h-P row (E bounds as 10h) |
| C_VDD_B 100 µF X5R insulation (VDDF_B stays charged) | 0.47 | 0.47 | 10h-P row (E bounds as 10h) |
| C_VDD_A 10 µF X7R insulation | 0.05 | 0.05 | 10h-P row (E bounds as 10h) |
| Q_AND chain + Q_EN off (IDSS) | 2.00 | 2.00 | E (1 µA each) |
| PACK+ loads (E3), crossings as 10g | 2.37 | 11.17 | S |
| **Board, option C** | **13.89** | **22.69** | vs ≤ 11 µA ✗ |
| Option C′: crossings broken, PACK+ loads return only through the open pairs (≤ AON5820 IDSS) | 1.00 | 2.24 | S 1 µA 25 °C; 40 °C log-interpolated to 5 µA at 55 °C [E] |
| **Board, option C′** | **12.52** | **13.75** | vs ≤ 11 µA ✗ |

C′ needs: drop the CELL−_S readback (R_ser2a/b, −2 parts; firmware loses the pair-drop reading), and block the Q_M_A body-diode path (a series diode in R_CHG_A or a reverse-blocking level shift, about +1) [C, not yet FMEA'd]. Parts ≈ 177 (cap 177).

## E5. What closes the 11 µA board share

| Term | Bound now µA | Qualified µA | Needs |
|---|---|---|---|
| Window IC inputs at VDD = 0 (4 pins) | 4.00 | 0.40 | X-WIN0 bench: ≤ 0.1 µA per pin at 3.8 V, 40 °C |
| TPS7A02 I_SHDN × 2 | 2.00 | 0.20 | X-SHDN bench |
| Q_STR × 2, Q_AND chain, Q_EN (IDSS at ≤ 3.8 V) | 4.00 | 0.40 | X-IDSS bench (or a part with a published hot maximum) |

With those three qualified, option C′ board = **3.52 µA (25 °C) / 4.75 µA (40 °C)** ✓ ≤ 11; R_X/R_EN become 2.4 M and install-by stays ≥ 13 d. Cell share left at 40 °C: 16.14 µA (budget 20.90 µA, EOL 0 °C); the ruled E-2x target (≤ 10 µA) fits.

Without bench qualification the lowest datasheet-bound board share found is option C′ at 12.52 / 13.75 µA, which leaves the cell ≤ 7.14 µA.

## E6. Checks the ruling asked for, as they stand

| Check | Status |
|---|---|
| Single-fault criterion | 10g ✓ unchanged (no design change committed). Option C adds only fail-off paths (an unpowered layer holds its gates off); its FMEA rows are not yet generated. |
| Envelopes | 10g ✓ unchanged (A 6.78×, override 6.78×, B 2.12×). Option C does not touch the gate drives (gate taps only, no added gate capacitance). |
| Restart margin | 10g 159.52 mV ✓. Q_STR in the string foot adds ≤ 12 µA × 1 Ω = 12 µV [C]. |
| PACK+ short race | 10g ✓. With a command hold the LDOs drop only after a gate is already low; with 10h-P's PACK+ hold the race never arises because EN never falls (E1). |
| Parts | option C 178 / C′ ≈ 177 (cap 177) |
| Board share ≤ 11 µA | ✗ at datasheet bounds (C′ 13.75 µA hot); ✓ only with X-WIN0/X-SHDN/X-IDSS |
| Install-by ≥ 13 d | ✗ with 240 k (12 d); ✓ with 2.4 M after X-IDSS |

<!-- summary: trip10hp_as_built 267.01; days 2.3; packp25 2.37; packphot 11.17; vf25 0.45; vfh 1.27; C25 13.89; Chot 22.69; Cp25 12.52; Cphot 13.75; qual 4.75; installby_C 12.1; parts_C 178 -->
