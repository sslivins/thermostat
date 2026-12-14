# Store upsize model (issue #9)

Calculated, not measured. Tags: [C] calculated, [S] sourced, [U] unverified, [E] estimate. Prices: findchips snapshot 2026-12-14T18:18:03+00:00 UTC (store_prices.json).

## 1. Inputs

- Floor net drain at V_BR, 3.0 VA: **0.251 W** [C buffer.out.md s5].
- Cross-check: A 310 s -> 78 J (buffer.out.md 78 J); E 600 s -> 151 J (buffer.out.md 151 J).
- Need at V_BR: 10 min 151 J, 20 min 301 J, 30 min 452 J [C].
- Usable at V_BR = 0.85 x 0.5 x C x (V_top_min^2 - V_cut^2); V_top_min = float x 0.9880; EDLC C new = 0.9 C, EOL = 0.9 x 0.7 C; LIC C new = 0.8 C, EOL = 0.8 x 0.7 C [E]; V_cut EDLC 1.00 V, LIC 2.40 V.
- Recharge = C_max x (float - cut) / I_store; I_store = I_CHG at V_BR (linear) or I_in x 3.335 x 0.9 / 3.9 via a pre-regulator [E]. I_CHG min 0.135 A; headroom case 0.176 A.
- Fit: free can diameter 21.05 mm at body depth 29.4 mm; length <= 44.0 now, <= 52.8 with the O17 boss move [S mech e9716f2; check]. Diameter + 0.5 mm tolerance [E].
- Life: L = L_rated x 2^((T_r - T)/10) x 2^((V_r - V)/dV), dV 0.2 V (left) / 0.1 V (right) [E rule of thumb]; years to the rated end-of-life criterion (typ. -30 % C [U]).

## 2. Energy and minutes at the 3.0 VA floor [C]

| Key | Option | C nom F | V_top_min | V_cut | J new | J EOL | min new | **min EOL** | A (78 J) | 10 | 20 | 30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1a | S5 baseline: 1 x HV1840 60 F @ 2.50 V | 60 | 2.470 | 1.00 | 117 | 82 | 7.8 | **5.4** | pass | fail | fail | fail |
| 1b | 1 x DGH107Q2R7 100 F @ 2.50 V | 100 | 2.470 | 1.00 | 195 | 137 | 13.0 | **9.1** | pass | fail | fail | fail |
| 1c | 1 x SCCX50B207SSB 200 F @ 2.50 V | 200 | 2.470 | 1.00 | 390 | 273 | 25.9 | **18.1** | pass | pass | fail | fail |
| 1d | 2 x HV1840 (120 F) @ 2.50 V | 120 | 2.470 | 1.00 | 234 | 164 | 15.5 | **10.9** | pass | pass | fail | fail |
| 1e | 1 x HV1860 100 F @ 2.50 V | 100 | 2.470 | 1.00 | 195 | 137 | 13.0 | **9.1** | pass | fail | fail | fail |
| 2a | 1 x HV1840 60 F @ 2.70 V (rated) | 60 | 2.668 | 1.00 | 140 | 98 | 9.3 | **6.5** | pass | fail | fail | fail |
| 2b | 1 x TV1840 3.0 V 60 F @ 2.85 V | 60 | 2.816 | 1.00 | 159 | 111 | 10.6 | **7.4** | pass | fail | fail | fail |
| 2c | 1 x VEC3R0107QG 3.0 V 100 F @ 2.70 V | 100 | 2.668 | 1.00 | 234 | 164 | 15.5 | **10.9** | pass | pass | fail | fail |
| 2d | 1 x VEC3R0107QG 3.0 V 100 F @ 2.85 V | 100 | 2.816 | 1.00 | 265 | 186 | 17.6 | **12.3** | pass | pass | fail | fail |
| 3a | 1 x HS1625 LIC 220 F, 3.00 -> 2.40 V | 220 | 2.964 | 2.40 | 226 | 158 | 15.0 | **10.5** | pass | pass | fail | fail |
| 3b | 1 x HS1625 LIC 220 F, 3.60 -> 2.40 V | 220 | 3.557 | 2.40 | 515 | 361 | 34.2 | **24.0** | pass | pass | pass | fail |
| 3b-L | 1 x HSL1625 LIC 220 F (low-temp variant [U]), 3.60 -> 2.40 V | 220 | 3.557 | 2.40 | 515 | 361 | 34.2 | **24.0** | pass | pass | pass | fail |
| 3c | HS1625 + HS1225 (340 F), 3.60 -> 2.40 V | 340 | 3.557 | 2.40 | 797 | 558 | 52.9 | **37.0** | pass | pass | pass | pass |
| 3d | 2 x HS1625 (440 F), 3.60 -> 2.40 V | 440 | 3.557 | 2.40 | 1031 | 722 | 68.5 | **47.9** | pass | pass | pass | pass |
| 3e | 1 x Taiyo Yuden LIC1840 500 F, 3.60 -> 2.40 V | 500 | 3.557 | 2.40 | 1172 | 820 | 77.8 | **54.5** | pass | pass | pass | pass |
| 4a | LFP 14500 600 mAh (comparison only) | - | 3.507 | 2.80 | 5288 | 4230 | 351.1 | **280.9** | pass | pass | pass | pass |
| 4b | LTO 18650 1.3 Ah (comparison only) | - | 2.668 | 1.80 | 8592 | 6874 | 570.5 | **456.4** | pass | pass | pass | pass |

## 3. Recharge, fit and life [C/E]

| Key | Recharge cut->full @135 mA (min) | @176 mA headroom (min) | Restore 10 min of screen @135 mA (min) | Fit | Extra depth mm | Life 35 C (y, dV .2/.1) | Life 45 C (y) |
|---|---|---|---|---|---|---|---|
| 1a | 14.4 | 11.1 | 12.6 | 1 x 18.0x42.0: length ok; +0.0 mm depth; slot width 19.5 | 0.0 | 1.8 / 3.7 | 0.9 / 1.8 |
| 1b | 24.1 | 18.5 | 12.6 | 1 x 22.0x45.0: L 45.0 needs O17 boss move (mech check); +1.4 mm depth; slot width 23.5 | 1.4 | 1.8 / 3.7 | 0.9 / 1.8 |
| 1c | 48.1 | 36.9 | 12.6 | 1 x 30.0x50.0: L 50.0 needs O17 boss move (mech check); +9.4 mm depth; slot width 31.5 | 9.4 | 1.8 / 3.7 | 0.9 / 1.8 |
| 1d | 28.9 | 22.2 | 12.6 | 2 x 18.0x42.0: length ok; +0.0 mm depth; slot width 19.5; second cell: no free slot today (BT1 zone, antenna keepout, F1); mech check | 0.0 | 1.8 / 3.7 | 0.9 / 1.8 |
| 1e | 24.1 | 18.5 | 12.6 | 1 x 18.0x60.5: L 60.5 > 52.8: does not fit; +0.0 mm depth; slot width 19.5 | 0.0 | 1.8 / 3.7 | 0.9 / 1.8 |
| 2a | 16.4 | 12.6 | 11.9 | 1 x 18.0x42.0: length ok; +0.0 mm depth; slot width 19.5 | 0.0 | 0.9 / 0.9 | 0.5 / 0.5 |
| 2b | 17.8 | 13.7 | 11.5 | 1 x 18.0x42.0: length ok; +0.0 mm depth; slot width 19.5 | 0.0 | 6.1 / 10.3 | 3.1 / 5.2 |
| 2c | 27.3 | 20.9 | 11.9 | 1 x 22.0x45.0: L 45.0 needs O17 boss move (mech check); +1.4 mm depth; slot width 23.5 | 1.4 | 2.6 / 7.3 | 1.3 / 3.7 |
| 2d | 29.7 | 22.8 | 11.5 | 1 x 22.0x45.0: L 45.0 needs O17 boss move (mech check); +1.4 mm depth; slot width 23.5 | 1.4 | 1.5 / 2.6 | 0.8 / 1.3 |
| 3a | 19.6 | 15.0 | 8.2 | 1 x 16.5x27.0: length ok; +0.0 mm depth; slot width 18.0 | 0.0 | > 20 (outside rule) / > 20 (outside rule) | 10.3 / > 20 (outside rule) |
| 3b | 50.8 | 39.0 | 9.5 | 1 x 16.5x27.0: length ok; +0.0 mm depth; slot width 18.0 | 0.0 | 2.6 / 5.2 | 1.3 / 2.6 |
| 3b-L | 50.8 | 39.0 | 9.5 | 1 x 16.5x27.0: length ok; +0.0 mm depth; slot width 18.0 | 0.0 | 2.6 / 5.2 | 1.3 / 2.6 |
| 3c | 78.5 | 60.2 | 9.5 | 1 x 16.5x27.0: length ok; +0.0 mm depth; slot width 18.0; 1 x 12.9x27.0: length ok; +0.0 mm depth; slot width 14.4; second cell: no free slot today (BT1 zone, antenna keepout, F1); mech check | 0.0 | 2.6 / 5.2 | 1.3 / 2.6 |
| 3d | 101.6 | 78.0 | 9.5 | 2 x 16.5x27.0: length ok; +0.0 mm depth; slot width 18.0; second cell: no free slot today (BT1 zone, antenna keepout, F1); mech check | 0.0 | 2.6 / 5.2 | 1.3 / 2.6 |
| 3e | 115.5 | 88.6 | 9.5 | 1 x 18.0x40.0: length ok; +0.0 mm depth; slot width 19.5 | 0.0 | 2.6 / 5.2 | 1.3 / 2.6 |
| 4a | 26.6 (restore one 30 min session) | 20.4 | 8.9 | 1 x 14.0x50.0: L 50.0 needs O17 boss move (mech check); +0.0 mm depth; slot width 15.5 | 0.0 | cycle/calendar [U] | - |
| 4b | 27.3 (restore one 30 min session) | 21.0 | 9.1 | 1 x 18.0x65.0: L 65.0 > 52.8: does not fit; +0.0 mm depth; slot width 19.5 | 0.0 | cycle/calendar [U] | - |

## 4. Cost, stock, temperature, safety [S/U/E]

Store cost = cheapest authorised in-stock unit price at the quantity x cells; if none, the authorised lead-time listing; brokers are flagged. Circuit delta is an estimate [E].

| Key | Store USD @1 | @10 | @100 | Circuit delta USD [E] | Stock | Temp range | Safety |
|---|---|---|---|---|---|---|---|
| 1a | 6.35 (Richardson RFPD stock 120) | 5.03 (TME stock 34) | 4.31 (Newark stock 215) | 0.00 | HV1840-2R7606-R: authorised 369, broker 0 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 1b | 7.57 (Newark stock 2878) | 7.57 (Newark stock 2878) | 5.17 (Newark stock 2878) | 0.00 | DGH107Q2R7: authorised 2878, broker 12229 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 1c | 10.72 (Newark stock 398) | 8.61 (Newark stock 398) | 7.28 (Newark stock 398) | 0.00 | SCCX50B207SSB: authorised 398, broker 15897 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 1d | 12.70 (Richardson RFPD stock 120) | 10.06 (TME stock 34) | 8.63 (Newark stock 215) | 0.00 | HV1840-2R7606-R: authorised 369, broker 0 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 1e | 8.67 (Newark stock 218) | 8.67 (Newark stock 218) | 8.67 (Newark stock 218) | 0.00 | HV1860-2R7107-R: authorised 273, broker 17831 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 2a | 6.35 (Richardson RFPD stock 120) | 5.03 (TME stock 34) | 4.31 (Newark stock 215) | 0.00 | HV1840-2R7606-R: authorised 369, broker 0 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 2b | 5.69 (Newark 0 stock (lead time)) | 4.83 (Newark 0 stock (lead time)) | 3.94 (Newark 0 stock (lead time)) | 0.00 | TV1840-3R0606-R: authorised 0, broker 13458 | -40..85 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 2c | 9.22 (BROKER Unikey Electronic Pte Ltd stock 88) | 9.22 (BROKER Unikey Electronic Pte Ltd stock 88) | no price | 0.00 | VEC3R0107QG: authorised 0, broker 17416 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 2d | 9.22 (BROKER Unikey Electronic Pte Ltd stock 88) | 9.22 (BROKER Unikey Electronic Pte Ltd stock 88) | no price | 0.00 | VEC3R0107QG: authorised 0, broker 17416 | -40..65 C [U] | EDLC: no thermal runaway; vents on gross overvoltage; short-circuit current kA-class into a fault [E] |
| 3a | 12.46 (Newark stock 2) | 11.62 (Richardson RFPD 0 stock (lead time)) | 8.80 (TME 0 stock (lead time)) | 1.50 | HS1625-3R8227-R: authorised 8, broker 50 | -15..70 C [S TME listing] | LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; lead's 'no lithium' ruling and specialist review apply; shipping class to check [U] |
| 3b | 12.46 (Newark stock 2) | 11.62 (Richardson RFPD 0 stock (lead time)) | 8.80 (TME 0 stock (lead time)) | 2.50 | HS1625-3R8227-R: authorised 8, broker 50 | -15..70 C [S TME listing] | LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; lead's 'no lithium' ruling and specialist review apply; shipping class to check [U] |
| 3b-L | 12.62 (Newark stock 30) | 12.12 (Newark stock 30) | 11.27 (Richardson RFPD 0 stock (lead time)) | 2.50 | HSL1625-3R8227-R: authorised 30, broker 400 | low-temp variant of HS1625 [U] | LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; lead's 'no lithium' ruling and specialist review apply; shipping class to check [U] |
| 3c | 20.56 (Newark stock 2; Newark stock 19) | 19.40 (Richardson RFPD 0 stock (lead time); Newark stock 19) | 15.58 (TME 0 stock (lead time); TME 0 stock (lead time)) | 2.50 | HS1625-3R8227-R: authorised 8, broker 50; HS1225-3R8127-R: authorised 26, broker 0 | -15..70 C [S TME listing] | LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; lead's 'no lithium' ruling and specialist review apply; shipping class to check [U] |
| 3d | 24.92 (Newark stock 2) | 21.50 (TME 0 stock (lead time)) | 17.60 (TME 0 stock (lead time)) | 2.50 | HS1625-3R8227-R: authorised 8, broker 50 | -15..70 C [S TME listing] | LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; lead's 'no lithium' ruling and specialist review apply; shipping class to check [U] |
| 3e | no price | 5.07 (BROKER Unikey Electronic Pte Ltd stock 5000) | 4.68 (BROKER Unikey Electronic Pte Ltd stock 5000) | 2.50 | LIC1840Q3R8507: authorised 0, broker 5000 | -25..70 C [U] | LIC (lithium-ion capacitor): lithium chemistry; overdischarge < 2.2 V and charge below -15 C damage it [U]; lead's 'no lithium' ruling and specialist review apply; shipping class to check [U] |
| 4a | no price | no price | no price | 3.50 | LFP 14500 600 mAh (representative): no authorised listing found [U] | charge 0..45 C, discharge -20..60 C [U] | LiFePO4: UN38.3 / shipping class, protection IC required, no charging below 0 C [U] |
| 4b | no price | no price | no price | 1.00 | LTO 18650 1.3 Ah (representative): no authorised listing found [U] | -30..60 C [U] | LTO: lithium, very robust; protection IC, UN38.3 [U] |

## 5. Circuit changes, H-VA-FAULT and first second

| Key | Circuit change | H-VA-FAULT / first-second effect |
|---|---|---|
| 1a | none (current design) | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 1b | none electrical; store thresholds unchanged | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 1c | none electrical | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 1d | none electrical; second slot needed | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 1e | none electrical | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 2a | BQ25173 FB divider only | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 2b | BQ25173 FB divider; TPS61021A VIN near VOUT [verify] | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 2c | BQ25173 FB divider only | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 2d | BQ25173 FB divider; TPS61021A VIN near VOUT [verify] | none: charger input current (135-165 mA) and C_VBR unchanged; branch OFF (SHED) in the first second; store size does not enter the 5.081 VA / 16.67 VA figures |
| 3a | BQ25173 FB to 3.00 V (direct from V_BR, dropout-limited); buck-boost replaces TPS61021A; BUF_LOW/V_RES/STORE_OK to LIC window; low-leakage disconnect; cold-charge inhibit | buck-boost input/output caps on V_BR add to the U90 enable inrush (1.38 mC today): re-run va_fault_plan.py / firstsec.py; charger current unchanged |
| 3b | boost pre-regulator (input <= 165 mA) ahead of BQ25173 set to 3.60 V; buck-boost replaces TPS61021A; thresholds to LIC window; disconnect; cold-charge inhibit | pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today) |
| 3b-L | as 3b | pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today) |
| 3c | as 3b; two cells in parallel (second in a back tall zone) | pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today) |
| 3d | as 3b; two cells in parallel | pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today) |
| 3e | as 3b; broker-only part | pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today) |
| 4a | boost pre-regulator + CC/CV 3.55 V charger, protection IC, NTC cold-charge inhibit (< 0 C), buck-boost | pre-regulator and buck-boost caps on V_BR add to the U90 enable inrush; pre-regulator input must be limited to <= 165 mA; re-run va_fault_plan.py / firstsec.py (State D margin +38.5 mVA today) |
| 4b | BQ25173 FB to 2.70 V (direct), protection IC, TPS61021A kept (1.8-2.7 V in) | as group 2 (BQ25173 direct, TPS61021A kept) plus protection IC; no V_BR change [E] |

## 6. Ranking by screen-on minutes at end of life (3.0 VA floor)

Feasible = fits today or with <= 2 mm extra depth / the O17 boss move, and an authorised listing exists.

| Rank | Key | min EOL | Fit / extra depth | Store USD @100 + circuit [E] | Feasible | Flags |
|---|---|---|---|---|---|---|
| 1 | 4b | 456.4 | +0.0 mm | n/a | comparison only | - |
| 2 | 4a | 280.9 | +0.0 mm | n/a | comparison only | - |
| 3 | 3e | 54.5 | +0.0 mm | 7.18 | broker only | recharge 115 min > 30 (req C); authorised stock 0 < 100 |
| 4 | 3d | 47.9 | +0.0 mm | 20.10 | needs second slot (mech) | recharge 102 min > 30 (req C); authorised stock 8 < 100 |
| 5 | 3c | 37.0 | +0.0 mm | 18.08 | needs second slot (mech) | recharge 79 min > 30 (req C); authorised stock 34 < 100 |
| 6 | 3b | 24.0 | +0.0 mm | 11.30 | yes | recharge 51 min > 30 (req C); authorised stock 8 < 100 |
| 7 | 3b-L | 24.0 | +0.0 mm | 13.77 | yes | recharge 51 min > 30 (req C); authorised stock 30 < 100 |
| 8 | 1c | 18.1 | +9.4 mm | 7.28 | needs +9.4 mm depth | recharge 48 min > 30 (req C) |
| 9 | 2d | 12.3 | +1.4 mm | n/a | broker only | authorised stock 0 < 100 |
| 10 | 1d | 10.9 | +0.0 mm | 8.63 | needs second slot (mech) | - |
| 11 | 2c | 10.9 | +1.4 mm | n/a | broker only | authorised stock 0 < 100 |
| 12 | 3a | 10.5 | +0.0 mm | 10.30 | yes | authorised stock 8 < 100 |
| 13 | 1b | 9.1 | +1.4 mm | 5.17 | yes (boss move) | - |
| 14 | 1e | 9.1 | +0.0 mm | 8.67 | no: length | - |
| 15 | 2b | 7.4 | +0.0 mm | 3.94 | yes | authorised stock 0 < 100 |
| 16 | 2a | 6.5 | +0.0 mm | 4.31 | yes | - |
| 17 | 1a | 5.4 | +0.0 mm | 4.31 | yes | - |

## 7. Minimum for each target among feasible options [C]

- 10 min: cheapest feasible = **3a** (1 x HS1625 LIC 220 F, 3.00 -> 2.40 V, 10.5 min EOL).
- 20 min: cheapest feasible = **3b** (1 x HS1625 LIC 220 F, 3.60 -> 2.40 V, 24.0 min EOL).
- 30 min: no option feasible today; meeting it needs: 3c (needs second slot (mech)), 3d (needs second slot (mech)), 3e (broker only), 4a (comparison only), 4b (comparison only)

## 8. Sensitivities [C]

- 1a: cut at V_RES 1.06 V instead of 1.00 V: 80 J EOL (5.3 min), vs 82 J.
- 2c: cut at V_RES 1.06 V instead of 1.00 V: 160 J EOL (10.7 min), vs 164 J.
- 2d: cut at V_RES 1.06 V instead of 1.00 V: 182 J EOL (12.1 min), vs 186 J.
- 3a: cut 2.2 V: 207 J EOL (13.7 min).
- 3a: cut 2.5 V: 133 J EOL (8.8 min).
- 3b: cut 2.2 V: 409 J EOL (27.2 min).
- 3b: cut 2.5 V: 335 J EOL (22.3 min).
- 3b at 3.70 V float: 398 J EOL (26.4 min); life at 35 C 1.8 / 2.6 y.
- HS1625 unpowered, 12 uA total drain (cell leakage [U] + circuit): 3.0 -> 2.2 V in 136 days (min C); below 2.2 V the cell is damaged [U] -> needs a disconnect.
- HS1625 unpowered, 20 uA total drain (cell leakage [U] + circuit): 3.0 -> 2.2 V in 81 days (min C); below 2.2 V the cell is damaged [U] -> needs a disconnect.
