# Round 10h: 30-day tripped retention (calculation only)

No hardware was touched; nothing was ordered or energised. Source: store_r10g.py at f09556a (imported, 10g state).

## H0. Tripped draw in 10g, per item and supplying net (UV_A tripped, no line power)

| Item | Net (10g supply) | 10g µA | 10h-P µA | 10h-P basis |
|---|---|---:|---:|---|
| HSH1840 leakage bound (72 h value) | cell (internal) | 70.00 | 70.00 | kept at the 72 h bound: see H2 |
| U_A TPS3700 IDD max | VDD_A | 13.00 | 0.00 | LDO_A off: VDD_A = 0 (60 Ω active discharge [S SBVS277C 6.5]) |
| U_B TLV6700 IDD max | VDD_B | 13.00 | 0.00 | LDO_B off |
| String A at 3.0 V (+ R_fb/R_pu branch) | CELL+_KA → STR_RTN_A | 6.88 | 2.00 | Q_STRA off: string floats at CELL+; IC input current only |
| String B at 3.0 V (+ R_fb/R_pu branch) | CELL+_KB → STR_RTN_B | 6.29 | 2.00 | Q_STRB off |
| Level shifts: DMG1013T + DMG1012T IDSS x 2 | VDD_x / V_SYS | 0.40 | 0.00 | unpowered (no drain-source voltage) |
| BQ25173 IQ_OUT max (charger off) | PACK+ / CELL+ (BAT) | 0.80 | 0.80 | kept [S SLUSDY6, charger off, max] |
| TPS22950 ISD max 25 C | PACK+ | 0.40 | 0.00 | PACK+ collapsed (both pairs cannot close unpowered) |
| TPS63802 ISD | PACK+ | 0.60 | 0.00 | PACK+ collapsed |
| Split-rail clamp leakage (unpowered 3V3) | CELL+_S / PACK+ → ADC clamps | 3.40 | 0.00 | PACK+ term 0; CELL+_S term ≤ V/10 M (10a tops) |
| 4 AO8810 gates: IGSS bound (AUP outputs / 22 k pull-ups) | VDD_x (AUP outputs) | 4.00 | 0.00 | gates at 0 V |
| 4 x 10 M gate-source (all FETs on at 3.0 V) | gates | 1.20 | 0.00 | gates at 0 V |
| TMP390 x 2 (A on the can, B at the PACK+ zone) | VDD_A / VDD_B | 2.00 | 0.00 | LDO off |
| SN74AUP1G97 x 2 (DSG_A OR, DSG_B AND) ICC | VDD_A / VDD_B | 1.80 | 0.00 | VCC = 0; input I_off counted in the NODE_UV_A / UVOC_B row |
| LPV821 IQ (OC amplifier) | VDD_B | 0.79 | 0.00 | LDO_B off |
| TLV3011B IQ (OC comparator + REF) | VDD_B | 5.00 | 0.00 | LDO_B off |
| OC pedestal R_PA + R_PB (REF -> amp out, 2 M) | VDD_B | 0.64 | 0.00 | LDO_B off |
| Readback dividers x 4 (CELL+_S, CELL-_S, M_S, PACK+), 10 M tops; reader unpowered: tap clamped by TLV9004 ESD | CELL+_S, CELL−_S, M_S, PACK+ | 1.44 | 0.48 | only CELL+_S (and M_S ≤ cell) carry V/10 M |
| TPS7A0233P x 2 (layer rails) IGND | VDDF_A / VDDF_B | 0.12 | 2.00 | I_SHDN instead of I_GND |
| TLV7041 SC_B ICC (10c) | VDD_B | 0.90 | 0.00 | LDO_B off |
| SC_A / SC_B sense dividers (V ~ 0 at rest) | — | 0.00 | 0.00 | 0 at rest |
| Q_LP off leakage into R_OD (IDSS bound) | VDD_A | 0.10 | 0.00 | unpowered |
| Q_T_A off leakage into R_gM_A (IDSS bound, 10c) | VDD_A | 0.10 | 0.00 | unpowered |
| Q_RSTC/D, NOR (V_SYS side, not the cell) | V_SYS | 0.00 | 0.00 | V_SYS side |
| NODE_UV_A / UVOC_B dividers R_UT (2 x 59.0 k) + R_UB (2 x 783 k at the cell max) | CELL+_KA / CELL+_KB → STR_RTN_x | 9.72 | 1.00 | R_UB bottoms moved to STR_RTN_x; NODE_UV_A / UVOC_B float to CELL+ into U_GA / U_LB inputs at VCC = 0 (I_off) |
| TLV3011B SC_A IQ (replaces TLV7041 SC_A) | VDD_A | 5.00 | 0.00 | LDO_A off |
| SC_A IN+ reference current REF_A / (X + a || r_n) | VDD_A | 1.61 | 0.00 | LDO_A off |
| SN74AUP1G74 x 2 ICC | VDD_A / VDD_B | 1.80 | 0.00 | VCC = 0 (inputs from the same rail) |
| SN74AUP1G17 x 2 ICC | VDD_A / VDD_B | 1.80 | 0.00 | VCC = 0 |
| R_PORA 2.2 M (POR_A at VDD_A) | VDD_A | 0.00 | 0.00 | — |
| R_CKA / R_CKB + R_OD at rest (OVR_A low) | VDD_x | 0.00 | 0.00 | — |
| SC_B reference divider from REF_B (1 M + R_REFbB, 10f value) | VDD_B | 0.99 | 0.00 | LDO_B off |
| OPA333 U_SAB IQ (max, −40..125 °C) | VDD_B | 28.00 | 0.00 | LDO_B off |
| U_SAB feedback string at rest (output at the low rail) | VDD_B | 0.00 | 0.00 | — |
| I_UVA: NODE_UV_A sunk by OUTA (R_UT_A from CELL+_KA) + R_fb_A from VDD_A | CELL+_KA (R_UT_A) / VDD_A | 33.63 | 0.00 | OUTA unpowered (open drain off below 0.8 V [S SBVS190]); R_UB path open |
| I_UVB: UVOC_B sunk (R_UT_B from CELL+_KB) + R_fb_B from VDD_B | CELL+_KB (R_UT_B) / VDD_B | 32.73 | 0.00 | as I_UVA |
| I_SCA: TRIP_A pull-up R_puT_A 220 k sunk | VDD_A | 15.38 | 0.00 | LDO_A off |
| Q_STRA, Q_STRB DMG1012T off (IDSS, V_DS ≤ cell) | STR_RTN_A / STR_RTN_B | 0.00 | 2.00 | S 1 µA at 20 V, used as the bound [E] |
| C_VDD_B 100 µF X5R insulation (VDDF_B stays charged) | VDDF_B | 0.00 | 0.47 | S class ≥ 500 MΩ·µF |
| C_VDD_A 10 µF X7R insulation | VDDF_A | 0.00 | 0.05 | S class |
| D_ENA/B BAT54C, R_ENA/B 2.2 M, C_ENA/B (EN at 0 V, anodes at 0 V) | EN_A / EN_B | 0.00 | 0.00 | C: no bias |
| **Total incl. cell** | | **263.5** | **80.8** | |
| **Board only** | | **193.5** | **10.79** | |

Unmapped items: none.

### Per supplying net (board)

| Net | 10g µA | 10h-P µA |
|---|---:|---:|
| VDD_B | 49.32 | 0.00 |
| VDD_A | 35.19 | 0.00 |
| CELL+_KA (R_UT_A) / VDD_A | 33.63 | 0.00 |
| CELL+_KB (R_UT_B) / VDD_B | 32.73 | 0.00 |
| CELL+_KA / CELL+_KB → STR_RTN_x | 9.72 | 1.00 |
| VDD_A / VDD_B | 7.40 | 0.00 |
| CELL+_KA → STR_RTN_A | 6.88 | 2.00 |
| CELL+_KB → STR_RTN_B | 6.29 | 2.00 |
| VDD_x (AUP outputs) | 4.00 | 0.00 |
| CELL+_S / PACK+ → ADC clamps | 3.40 | 0.00 |
| CELL+_S, CELL−_S, M_S, PACK+ | 1.44 | 0.48 |
| gates | 1.20 | 0.00 |
| PACK+ | 1.00 | 0.00 |
| PACK+ / CELL+ (BAT) | 0.80 | 0.80 |
| VDD_x / V_SYS | 0.40 | 0.00 |
| VDDF_A / VDDF_B | 0.12 | 2.00 |
| STR_RTN_A / STR_RTN_B | 0.00 | 2.00 |
| VDDF_B | 0.00 | 0.47 |
| VDDF_A | 0.00 | 0.05 |
| cell (HSH1840 72 h bound) | 70.00 | 70.00 |

## H1. Budget

- Capacitance at end of life, cold basis 0 °C: C = 850 F × 0.8 (tol) × 0.75 (cold) × 0.70 (EOL) = **357 F** [S ELX1491 / E cold shape]. 25 °C EOL: 476 F.
- Start: UV_A min 2.3517 V (10f +0.066 V). ΔV to 2.20 V = 151.7 mV.
- 30 d budget, everything included (cell + board): I ≤ C·ΔV/30 d = **20.90 µA**.

## H2. Days to 2.20 V

| Case | C (F) | Draw µA | Days | ≥ 30 d |
|---|---:|---:|---:|---|
| 10g as reported (BOL-min C at 0 °C, 10g draw) | 510 | 263.5 | 3.4 | ✗ |
| 10g corrected to EOL (0 °C) | 357 | 263.5 | 2.4 | ✗ |
| 10h-P board + cell 72 h bound, EOL 0 °C | 357 | 80.8 | 7.8 | ✗ |
| 10h-P board + cell 72 h bound, EOL 25 °C | 476 | 80.8 | 10.3 | ✗ |
| 10h-P board + cell 72 h bound, BOL-min 0 °C | 510 | 80.8 | 11.1 | ✗ |
| cell bound alone (board 0), EOL 0 °C | 357 | 70.0 | 9.0 | ✗ |
| 10h-P board alone (cell 0), EOL 0 °C | 357 | 10.8 | 58.1 | ✓ |
| info: layer A failed, UV_B min 2.2119 V, 10h-P + cell, EOL 0 °C | 357 | 80.8 | 0.61 | single-fault case |

## H3. What closes the rule

- With the 10h-P board (10.79 µA), the cell's own self-discharge must be ≤ **10.1 µA** equivalent between 2.35 V and 2.20 V, at the worst temperature, at end of life. The only cell figure the model holds is the 72 h leakage 70 µA [S ELX1491], measured at rated voltage. That figure alone is 3.3× the whole budget.
- Keeping the 70 µA bound instead would need UV_A min ≥ **2.787 V**. Rough energy model at 15 °C EOL (C 428 F, usable 1908 J over 1003 s): Must at η 0.80 ≈ **-148 s** [C rough]. Not viable.
- Even a perfect board (0 µA) gives 9.0 d on the 70 µA bound.

## H4. Proposed board shutdown 10h-P (not implemented; for the ruling)

Per layer x ∈ {A, B}; nothing shared between layers except the two signal sources, each through its own diode:
- **D_ENx** BAT54C (common cathode): anodes V_PRE (line) and PACK+; cathode EN_x → U_LDOx EN (today EN = IN). V_PRE 3.78 V − VF ≥ 1.1 V VEN(HI) ✓; PACK+ in a session ≥ 2.2 V − VF ✓; EN ≤ 3.8 V < 6.5 V abs ✓ [S SBVS277C 6.5].
- **R_ENx** 2.2 M to CELL−_x (the TPS7A02 smart pull-down disconnects while EN > VEN(HI) [S 7.3.4], so it cannot discharge a held EN) and **C_ENx** 100 nF X7R: after PACK+ collapses, EN stays ≥ 1.1 V for ≥ 132 ms (≫ every layer's clearing time), so a bolted PACK+ short is cleared by the layers' own detection before the LDO can drop out.
- **Q_STRx** DMG1012T, gate = VDD_x: the bottom of the window string and of R_UB_x returns to CELL−_x through it. Off with VDD_x = 0, so the strings and the NODE_UV/UVOC_B dividers carry no current. On-state error ≤ 12 µA × 1 Ω = 12 µV at the string foot [E, X-RDS].
- Sequence: a trip with no line power opens a pair → PACK+ collapses → EN_x falls → U_LDOx off (60 Ω active discharge) → VDD_x = 0 → Q_STRx off. The latches lose state; they power up cleared (POR_A, UVOC_B low below UVLO [store_r10d §5]), so the store stays off until line power returns and firmware grants. Ship state is the same (dark until first line power).
- Fail modes for the FMEA: Q_STRx open → taps float high → that layer's UV lost and OV asserted (charge blocked, detectable), other layer intact; Q_STRx short / D_ENx short / EN stuck high → 10g draw (retention lost, not a hazard); EN stuck low / LDO off → that layer off (safe).
- Parts: +8 (D_EN, R_EN, C_EN, Q_STR per layer) → **177** vs cap 175 (+2 over). Dropping C_ENx (→ 175) needs the PACK+-short race analysed instead; sharing any of these across layers breaks independence.

## H5. Correction to 10g

store_r10g recovery() used C = 510 F (BOL tolerance-min at 0 °C) for t_220, not EOL. The 10g '2.20 V at ≈ 3.4 d' is 2.4 d at EOL. Recovery times in 10g are unaffected (a larger C is the conservative side for charging time).

<!-- r10h: trip10g 263.5 uA; board10g 193.5; board10hP 10.79; budget 20.90; C_eol_cold 357; d10hP 7.8; cell_max 10.1; v70 2.787; must70 -148; parts 177; pass False -->
