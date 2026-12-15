# Round 10h-C′: implementation check of the store shutdown (calculation only)

No hardware was touched; nothing was ordered, built or energized. Imports store_r10h.py / store_r10g.py. Tags: [S] datasheet, [E] estimate or bound, [C] calculation, [U] unknown.

## H1. C′ as proposed (10h_en E4): EN_SH with the line present ✗

E4 fed EN_SH from the line through R_LN 150 k with R_EN 240 k to CELL−_A. It left out the TPS7A02 smart-enable pull-down: 500 kΩ typical (no min or max), connected while the LDO is disabled and released only once EN > V_EN(HI) 1.1 V [S SBVS277C §6.5, §7.3.4]. Two EN pins share EN_SH. Lowest line-present V_PRE − CELL−: below-floor charging through the DSG_A body diode and D_SB puts GND below CELL− by up to 1.0 + 0.5 V, so V_PRE − CELL− ≥ 3.678 − 1.5 = 2.18 V. Without EN in that state the CHG FETs stay off and the cell cannot recover (10g requirement).

| R_EN-pull-down case | R_EN ∥ pull-downs | EN_SH at the lowest line state | ≥ 1.1 V |
|---|---|---|---|
| typical (500 k each) | 122 k | 0.97 V | ✗ |
| −50 % bound (250 k each) | 82 k | 0.76 V | ✗ |

It fails at typical values. A resistor divider cannot serve both ends anyway: the line-present range of V_PRE − CELL− is 2.18–7.72 V (GND can sit at CELL+ − 1.2 V when U_STO loads PACK+ with the pairs open), so ≥ 1.1 V at the bottom with the pull-downs and ≤ 6 V at the top without them need a ratio the unpublished pull-down tolerance cannot guarantee. **Fix: the line sense switches an in-domain transistor, and EN_SH is driven from VDDF_A (≤ 3.8 V), never through a divider.**

## H2. Corrected circuit C′-F

Function as ruled: EN_SH = (DSG_A AND DSG_B) OR line. Any trip with no line power drops both LDOs; with the line present both layers stay powered (10g behaviour unchanged). EN_SH is driven by Q_EN from VDDF_A, so its level is VDDF_A whatever GND does.

| Ref | Part | Connection |
|---|---|---|
| Q_AND | Diodes DMG1024UV-7 dual N (SOT-563), layer A area | Q_AND1: G G_DSGA, S CELL−_A, D AND_M; Q_AND2: G B_OK, S AND_M, D X |
| U_HB | TI SN74AUP1G34DCKR buffer on VDD_B / CELL−_B, layer B area | A G_DSGB, Y B_OK (B_OK is the only B net that leaves the B area; no A part touches G_DSGB) |
| R_X | 390 k 1 % | X → VDDF_A |
| C_X | 1 µF X7R 10 V 0603 | X → CELL−_A (EN hold-up after ARM falls) |
| Q_EN | DMG1013T-7 P | S VDDF_A, G X, D EN_SH (U_LDOA.EN, U_LDOB.EN) |
| R_EN | 680 k 1 % | EN_SH → CELL−_A |
| Q_LN | DMG1013T-7 P (GND domain) | S V_PRE, G QLN_G, D LN_D |
| R_GLN | 1 M | QLN_G → GND |
| R_LN | 110 k 1 % (L10-4 crossing, ≥ 108.9 k) | LN_D → LN_K |
| R_XG | 150 k 1 % | LN_K → CELL−_A |
| Q_X | DMG1012T-7 N | G LN_K, S CELL−_A, D X |
| Q_STRA, Q_STRB | DMG1012T-7 N ×2 | G VDD_x, S CELL−_x, D STR_RTN_x (R3_x.2, R_UB_x.2) |
| (removed) | R_ser2a, R_ser2b | CELL−_T readback: GND → CELL− return path; U_RB.IN2 to GND (firmware loses the pair-drop reading) |
| (moved) | R_CHG_A top VDD_A → VDDF_A | blocks the Q_M_A body-diode return (GND → G_CHGA → VDD_A); CHG_A stays on while A is unpowered (DSG_A still blocks discharge; OV with A dead is layer B's, H1 by OV_B) |
| (value) | R_GS_A1, R_GS_B1 (DSG gates) 10 M → 1 M | passive turn-off of an unpowered layer (H4) |

**Parts 169 + 13 − 2 = 180** (ruling: about 177) ✗. Against E4's count: E4 had no hold-up (C_X), no line switch (Q_X, R_XG), and tapped G_DSGB directly from the A area (U_HB). Variant C′-FN (178) drops Q_X / R_XG (H3, limitation stated).

## H3. Logic margins of C′-F [C]

| Check | Value | Limit | Pass |
|---|---|---|---|
| VDDF_A at UV_A min (D_VDD 0.32 V, 0.3 mA × R_VDD) | 1.965 V | — | ✓ |
| Q_AND1 / Q_AND2 V_GS armed (AUP V_OH ≈ VDD ≥ VDDF in dropout) | ≥ 1.87 V | ≥ V_th,max 1.0 V | ✓ |
| Q_EN V_SG armed (X ≈ CELL−_A) | ≥ 1.97 V | ≥ 1.0 V | ✓ |
| EN_SH armed = VDDF_A − µA × R_on | ≥ 1.96 V, ≤ 3.80 V | 1.1–6 V | ✓ |
| Q_EN V_SG disarmed: (Q_AND + Q_X I_DSS) × R_X | 223 mV | ≤ 0.5 V_th,min = 250 mV | ✓ |
| EN_SH disarmed: Q_EN I_DSS × R_EN (pull-downs only help) | 194 mV | ≤ V_EN(LOW) 0.3 V | ✓ |
| Q_LN V_SG, line present (V_PRE − GND) | ≥ 3.68 V | ≥ 1.0 V | ✓ |
| Q_X V_GS, lowest line state (V_PRE − CELL− ≥ 2.18 V) | ≥ 1.25 V | ≥ 1.0 V | ✓ |
| Q_X V_GS, highest line state (V_PRE_HI + V_cell) | ≤ 4.49 V | ≤ V_GSS 6 V | ✓ |
| Q_X V_GS, no line: max(Q_LN I_DSS, BQ25173 IQ_OUT into V_PRE 0.8 µA) × R_XG | 121 mV | ≤ 0.5 V_th,min = 250 mV | ✓ |
| Q_STRx V_GS armed (VDD_x) | ≥ 1.92 V | ≥ 1.0 V | ✓ |
| Q_STRx R_on × string current (threshold shift) | ≤ 6.6 µV | negligible | ✓ |
| EN hold after ARM falls: R_X C_X ln(VDDF / V_th,max) | ≥ 223 ms (τ 330 ms) | ≥ 1.5 × the slowest single-layer clearing time (store_r10g F5: ms scale) — re-check in the full run | ✓ |

**Variant C′-FN (178 parts):** Q_LN becomes an N-FET in the GND domain (S GND, G from V_PRE via R_GLN) sinking X through R_LN; Q_X and R_XG go. Q_EN then sees (VDDF_A − GND) × 0.777. With the pairs open and U_STO loading PACK+, PACK+ − GND falls to its UVLO (1.2 V) and VDDF_A − GND to 0.88 V → V_SG 0.68 V < V_th,max 1.0 V ✗: the line term can drop with line present, the layers lose power and the latches clear (against the latch-clear rule) unless #8 holds U_STO off whenever the store is not armed. C′-F has no such state (it senses V_PRE − CELL−, ≥ 2.18 V with the line present).

## H4. Passive gate decay of an unpowered layer [C]

AUP outputs are high-Z at V_CC = 0 (I_off), so when a layer loses its LDO the DSG gate falls only through R_GS_x1. That happens (a) after a normal trip with no line (no current: the tripping layer is already open), (b) when C_X runs out with the tripping layer's FET shorted and the healthy layer still below its own trip, and (c) on a spurious EN_SH low (EN_SH, R_EN, C_X, Q_EN, Q_AND faults) with the session running. Worst power: the U_STO constant-power load down to its UVLO, P ≤ (V_cell − 1.2) × P_in / 1.2 at V_cell 3.8 V. Decay from V_DD max 3.35 V to V_th,min 0.3 V (AON5820), C_iss max 1.51 nF.

| R_GS_x1 | τ ms | Decay ms | ΔTj K at 11.0 W (full power for the whole decay) | ≤ 60 K | Armed draw per layer µA |
|---|---|---|---|---|---|
| 10.0 M | 15.25 | 36.80 | 100.7 | ✗ | 0.34 |
| 3.3 M | 5.03 | 12.14 | 69.3 | ✗ | 1.03 |
| 2.2 M | 3.36 | 8.10 | 57.2 | ✓ | 1.54 |
| 1.0 M | 1.53 | 3.68 | 35.2 | ✓ | 3.38 |

Largest passing value: **2.2 M** (used below). The same decay applies to the 10g rows "VDD_x short → that layer off" (latent in 10g: there the unpowered layer's gate also decays through 10 M).

## H5. Tripped draw per net, no line, both LDOs off, 40 °C [S/E/C]

Scaling for 25 °C-only maxima: ×2.83 (×2 per 10 K) [E]. V_cell = UV_A min 2.3517 V.

**CELL− group** (current that leaves CELL+/VDDF and returns inside the layer domains):

| Net | Element | µA | Basis |
|---|---|---|---|
| NODE_UV_A, UVOC_B, INA/INB (strings and R_UT float to CELL+ with Q_STR off) | U_A, U_B INA + INB, 4 pins at VDD = 0 | 4.00 | E (no spec; X-WIN0 margin only) |
| NODE_UV_A, UVOC_B | U_GA.A, U_LB.CLR AUP I_off | 1.20 | S |
| NODE_UV_A, UVOC_B | U_A.OUTA, U_B.OUTA open drain | 0.60 | S (powered spec) / E |
| UVOC_B | U_CMP.OUT (TLV3011B), U_SCB.OUT (TLV7041) open drain | 2.00 | E (typical only) |
| STR_RTN_A, STR_RTN_B | Q_STRA, Q_STRB I_DSS | 0.57 | S×E |
| VDDF_A, VDDF_B | U_LDOA, U_LDOB I_SHDN | 0.06 | S×E |
| VDDF_A → X | Q_AND chain (series, one I_DSS) + Q_X I_DSS | 0.57 | S×E |
| VDDF_A → EN_SH | Q_EN I_DSS (through R_EN) | 0.28 | S×E |
| VDDF_B | C_VDD_B GRM32ER61A107ME20L insulation | 0.47 | S class, 25 °C |
| VDDF_A | C_VDD_A 10 µF insulation | 0.05 | S class |
| X | C_X 1 µF insulation | 0.00 | S class |
| G_DSGA/B, G_CHGB, EN_SH, ARM chain, LN_K | gates and EN at 0 V | 0.00 | C |
| **Subtotal** | | **9.79** | |

**GND group.** PACK+ loads (10h_en E3: BQ25173 IQ_OUT, TPS22950 I_SD 9 µA hot, TPS63802 I_SD, readback tops; 11.2 µA hot) and VDDF_A → R_CHG_A → R_GS_A2 return to CELL− only through these paths, so the cell supplies at most their capacity at a GND float ≤ V_cell (2.35 V):

| Path | Element | µA | Basis |
|---|---|---|---|
| M / GND | pair A DSG off (AON5820 I_DSS); pair B behind it in series | 2.24 | S, log-interp. 25/55 °C |
| GND → QMA_G → VDD_A | R_gM_A 1 M → Q_P_A/Q_T_A drain-body diodes → VDD_A (60 Ω off-LDO) | 2.07 | C |
| GND → QLS_C → VDD_A | Q_LS B-C → R_LS1 + R_LS2 → R_LG | 0.85 | C |
| GND → P_S → P | R_Pb + R_Pt readback (10 M top) | 0.24 | C |
| V_PRE ≈ GND → QFB_G → QFN_D → CELL−_B | Q_FN I_DSS | 0.28 | S×E |
| V_PRE ≈ GND → LN_D → LN_K → CELL−_A | Q_LN I_DSS through R_LN + R_XG | 0.28 | S×E |
| **Subtotal** | | **5.96** | |

| Retention | Value | Requirement | Pass |
|---|---|---|---|
| Board share | **15.75 µA** (of which 6.00 µA are [E] bounds with no datasheet figure) | ≤ 13.85 µA (29.9 − E-2x 16) | ✗ |
| Total with E-2x 16 µA | 31.75 µA | ≤ 29.85 µA | ✗ |
| Days to 2.20 V, 357 F (ruling basis) | **19.7 d** | ≥ 21 d | ✗ |
| Days to 2.20 V, 476 F (EOL at 40 °C, info) | 26.3 d | — | ✓ |

## H6. Install-by [C]

| Ship state | Draw added to / replacing the 10g 181.8 µA | Install-by | ≥ 13 d |
|---|---|---|---|
| Armed (firmware leaves the permits running at line removal) | + 15.30 µA (R_X, R_EN, 2 × R_GS_x1 gate drive) | 12.5 d → 12 d | ✗ |
| Dark (firmware stops the permits before line removal: store trips, EN drops) | 31.75 µA total | 77 d | ✓ |

Dark ship needs a factory step (#8 / firmware): stop the permit pulses, confirm the store reads tripped, then remove line power. Armed ship misses 13 d by the hold resistors and the stronger gate pull-downs.

## H7. What would close retention (for the lead)

| Lever | Effect | Cost |
|---|---|---|
| (i) E-2x cell target ≤ 14.10 µA | closes 21 d at 357 F | bench target tighter than 16 µA |
| (ii) UV_A +9.7 mV (values only, R1_A/R2_A/R3_A) | trip ≥ 2.3614 V → 21 d with board 15.75 + 16 µA | Must η 0.80 ≈ +98.2 s (rough energy model; ≥ +90 s needed) ✓; envelopes re-run |
| (iii) Credit the powered datasheet maxima at VDD = 0 (window inputs 25 nA, comparator OD 300 nA) | board ≈ 10.45 µA | an [E] the ruling treats as bench-only (X-WIN0) |
| (iv) Retention capacitance at 40 °C EOL (476 F) instead of 357 F | see H5 info row | ruling basis change |

## H8. Sourcing of the new parts (JLCPCB API, 2026-12-16 Pacific; listings, not quotes)

| Ref | Selected (LCSC, JLC stock) | Alternates (stock) | Datasheet check | Status |
|---|---|---|---|---|
| Q_AND | Diodes DMG1024UV-7 (C2759893, **7**) | onsemi NTZD3154NT1G (C145189, 10); Diodes DMN2004DMK-7 SOT-26 (C5245267, 133); TECH PUBLIC NTZD3154NT1G (C2940619, 4 367) [U datasheet] | DS31974 Rev. 5-2: V_GS(th) 0.5–1.0 V, I_DSS ≤ 100 nA (25 °C), I_GSS ±1 µA at 4.5 V, V_GSS ±6 V [S] | **sourcing_risk** (brand-name stock ≤ 133) |
| U_HB | TI SN74AUP1G34DCKR (C2675656, 469) | — (TI AUP family) | I_off ≤ 0.6 µA [S] | sourcing_risk (thin) |
| Q_EN, Q_LN | Diodes DMG1013T-7 (C96676, 319 693) | — | DS31784 [S] | low |
| Q_X, Q_STRA/B | Diodes DMG1012T-7 (C20512, 41 021) | — | DS31783 [S] | low |
| R_X, R_EN, R_LN, R_XG, R_GLN, C_X | 0402/0603 1 % thick film, X7R | any | — | low |

## H9. Not re-run in this check

FMEA from the netlist, single-fault criterion, envelopes, restart margin, PACK+ short race and the Must are the 10g values (f09556a) until the circuit and the cap are ruled. Expected effects: restart margin unchanged (gate drive returns through P/M → R_SH, not R_RET; Q_STR adds µV); Must −≈1 s (armed draw); envelopes unchanged (Q_AND adds 61 pF to a 1.5 nF gate); PACK+ race: EN can fall only after a DSG gate is low, and C_X holds both layers ≥ 223 ms.

**Result: STOP.** C′-F works as a shutdown, but it needs 180 parts (cap about 177), the board share is 15.75 µA against ≤ 13.85 µA (19.7 d to 2.20 V against 21 d), and armed ship gives 12 d install-by against 13 d.

<!-- summary: parts 180 (FN 178); board 15.75 (cellneg 9.79 gnd 5.96 E 6.00); days_cold 19.74; days_hot 26.32; C_hot 476; install_armed 12.45; install_dark 77; rgs 2200000; uv_raise_mV 9.7; must80_after 98.2; board_pow 10.45; t_hold_ms 223 -->
