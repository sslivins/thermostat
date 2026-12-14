# consistency.py output (Gate 2a delta rounds 5-11, contract v0.8m CR-1/CR-2, r1 retry scope, r2 backlight deadline, r3 fail-dark status, CR-3 radar proposal; CR-3 applied as contract v0.9: PIR checks 6n/6o/6p retired, radar checks 6o'/6p' live; apply review r1 checks 6t)

Coverage (honest): exact-copy checks for the Gate 2b register and the DU/HU tables; per-ID semantic number+unit checks between the contract row, the parts copy and the tagged bench clause (curated required values plus a bench-subset-of-contract rule with a named allow-list); the DU3 legal set parsed and compared; envelope (round-8 O18 analytic residual and joint bound, round-10 per-cycle cumulative band-change bound with its arithmetic (incl. the partial-cycle term) tied to the model output, round-11 kernel-class direct bound (worst r, E_dir arithmetic tied to round11.out.md, r ≤ 1.25 and E_dir ≤ 87.0 J), fallback (C) ratio 0.379, FR-PC HDT 138 °C, H-RS-ST), fallback (C) geometry and CH1 numbers matched in the contract, power delta, bench, parts §21–§27 and the model outputs; DU5 late-ready and HU12 deadlines including the off-grid resume and the Q-FW-54 missed-poll rule; the F6 ±31 coordinates (A121 radar at +31, −45.1; ALS, ALS window, SW1/pinhole at −31/−32) in the contract F-table and §6 rows, parts §1 and §30, with no live superseded coordinate; CR-3 applied (contract v0.9): RADAR_EN/RADAR_WAKE pin and bit, the §11 radar limits, the §6 B17 radome and height keys, GPIO maps, BOM radar rows and no U36/EKMB/PIR, the bench v9.0 rows, parts §31 cost equal to cr3_radar.out.md (live BOM through the frozen estimator), the five new holds, and no live PIR text in operative scopes; CH1 arithmetic; withdrawn values as live text. **Not covered:** prose outside these rows and sections, values written in words, whether any number is physically right (that is the model and the review), and documents not listed in F. A PASS is not an engineering review.

| # | Check | Result | Detail |
|---|---|---|---|
| 1 | 1a register keys equal (contract §12a vs parts §18.11) | PASS | 31 rows |
| 2 | 1b register rows byte-identical | PASS | differing: [] |
| 3 | 1c register contains H-RS | PASS |  |
| 4 | 1c register contains H-RS-ST | PASS |  |
| 5 | 1c register contains H-RS-PULSE | PASS |  |
| 6 | 1c register contains H-L5a | PASS |  |
| 7 | 1c register contains H-L5b | PASS |  |
| 8 | 1c register contains H-L5c | PASS |  |
| 9 | 1c register contains H-PFBIO | PASS |  |
| 10 | 1c register contains O16 | PASS |  |
| 11 | 1c register contains O17 | PASS |  |
| 12 | 1c register contains O19 | PASS |  |
| 13 | 1c register contains O21 | PASS |  |
| 14 | 1c register contains O22 | PASS |  |
| 15 | 1c register contains H-RAD | PASS |  |
| 16 | 1c register contains H-RAD-REG | PASS |  |
| 17 | 1c register contains H-CR3-ISO | PASS |  |
| 18 | 1c register contains H-CR3-FS | PASS |  |
| 19 | 1c register contains H-CR3-ABS | PASS |  |
| 20 | 2a DU IDs unique and complete (contract) | PASS | ids ['DU1', 'DU2', 'DU3', 'DU4', 'DU5', 'DU6', 'DU7', 'DU8', 'DU9', 'DU10'] |
| 21 | 2b DU rows identical (contract vs parts) | PASS | contract 10, parts 10 |
| 22 | 2a HU IDs unique and complete (contract) | PASS | ids ['HU1', 'HU2', 'HU3', 'HU4', 'HU5', 'HU6', 'HU7', 'HU8', 'HU9', 'HU10', 'HU11', 'HU12', 'HU13', 'HU14'] |
| 23 | 2b HU rows identical (contract vs parts) | PASS | contract 14, parts 14 |
| 24 | 3 P-QB4 has a tagged clause for DU1 | PASS |  |
| 25 | 3 P-QB4 has a tagged clause for DU2 | PASS |  |
| 26 | 3 P-QB4 has a tagged clause for DU3 | PASS |  |
| 27 | 3 P-QB4 has a tagged clause for DU4 | PASS |  |
| 28 | 3 P-QB4 has a tagged clause for DU5 | PASS |  |
| 29 | 3 P-QB4 has a tagged clause for DU6 | PASS |  |
| 30 | 3 P-QB4 has a tagged clause for DU7 | PASS |  |
| 31 | 3 P-QB4 has a tagged clause for DU8 | PASS |  |
| 32 | 3 P-QB4 has a tagged clause for DU9 | PASS |  |
| 33 | 3 P-QB4 has a tagged clause for DU10 | PASS |  |
| 34 | 3 P-VCELL2 has a tagged clause for HU1 | PASS |  |
| 35 | 3 P-VCELL2 has a tagged clause for HU2 | PASS |  |
| 36 | 3 P-VCELL2 has a tagged clause for HU3 | PASS |  |
| 37 | 3 P-VCELL2 has a tagged clause for HU4 | PASS |  |
| 38 | 3 P-VCELL2 has a tagged clause for HU5 | PASS |  |
| 39 | 3 P-VCELL2 has a tagged clause for HU6 | PASS |  |
| 40 | 3 P-VCELL2 has a tagged clause for HU7 | PASS |  |
| 41 | 3 P-VCELL2 has a tagged clause for HU8 | PASS |  |
| 42 | 3 P-VCELL2 has a tagged clause for HU9 | PASS |  |
| 43 | 3 P-VCELL2 has a tagged clause for HU10 | PASS |  |
| 44 | 3 P-VCELL2 has a tagged clause for HU11 | PASS |  |
| 45 | 3 P-VCELL2 has a tagged clause for HU12 | PASS |  |
| 46 | 3 P-VCELL2 has a tagged clause for HU13 | PASS |  |
| 47 | 3 P-VCELL2 has a tagged clause for HU14 | PASS |  |
| 48 | 3 P-QB4 DU1 tagged in both the procedure and the pass cell | PASS |  |
| 49 | 3 P-QB4 DU2 tagged in both the procedure and the pass cell | PASS |  |
| 50 | 3 P-QB4 DU3 tagged in both the procedure and the pass cell | PASS |  |
| 51 | 3 P-QB4 DU4 tagged in both the procedure and the pass cell | PASS |  |
| 52 | 3 P-QB4 DU5 tagged in both the procedure and the pass cell | PASS |  |
| 53 | 3 P-QB4 DU6 tagged in both the procedure and the pass cell | PASS |  |
| 54 | 3 P-QB4 DU7 tagged in both the procedure and the pass cell | PASS |  |
| 55 | 3 P-QB4 DU8 tagged in both the procedure and the pass cell | PASS |  |
| 56 | 3 P-QB4 DU9 tagged in both the procedure and the pass cell | PASS |  |
| 57 | 3 P-QB4 DU10 tagged in both the procedure and the pass cell | PASS |  |
| 58 | 3 P-VCELL2 HU1 tagged in both the procedure and the pass cell | PASS |  |
| 59 | 3 P-VCELL2 HU2 tagged in both the procedure and the pass cell | PASS |  |
| 60 | 3 P-VCELL2 HU3 tagged in both the procedure and the pass cell | PASS |  |
| 61 | 3 P-VCELL2 HU4 tagged in both the procedure and the pass cell | PASS |  |
| 62 | 3 P-VCELL2 HU5 tagged in both the procedure and the pass cell | PASS |  |
| 63 | 3 P-VCELL2 HU6 tagged in both the procedure and the pass cell | PASS |  |
| 64 | 3 P-VCELL2 HU7 tagged in both the procedure and the pass cell | PASS |  |
| 65 | 3 P-VCELL2 HU8 tagged in both the procedure and the pass cell | PASS |  |
| 66 | 3 P-VCELL2 HU9 tagged in both the procedure and the pass cell | PASS |  |
| 67 | 3 P-VCELL2 HU10 tagged in both the procedure and the pass cell | PASS |  |
| 68 | 3 P-VCELL2 HU13 tagged in both the procedure and the pass cell | PASS |  |
| 69 | 3 P-VCELL2 HU14 tagged in both the procedure and the pass cell | PASS |  |
| 70 | 3 P-PFB (f) carries HU12 | PASS |  |
| 71 | 4a DU1 required values in contract, parts and bench | PASS | ['1.06 V', '45 cd/m²', '90 %'] |
| 72 | 4b DU1 bench values all stated in the contract row | PASS | bench-only [] |
| 73 | 4a DU2 required values in contract, parts and bench | PASS | [] |
| 74 | 4b DU2 bench values all stated in the contract row | PASS | bench-only [] |
| 75 | 4a DU3 required values in contract, parts and bench | PASS | ['10 ms', '2.70 V', '200 ms', '5 ms', '50 ms', '6 ms', '95 ms'] |
| 76 | 4b DU3 bench values all stated in the contract row | PASS | bench-only [] |
| 77 | 4a DU4 required values in contract, parts and bench | PASS | ['340 mA'] |
| 78 | 4b DU4 bench values all stated in the contract row | PASS | bench-only [] |
| 79 | 4a DU5 required values in contract, parts and bench | PASS | ['100 ms', '110 ms', '120 ms', '130 ms', '150 ms', '2.929 V', '20 ms'] |
| 80 | 4c DU5 phrase '≤ 110 ms' in contract, parts and bench | PASS | missing in [] |
| 81 | 4c DU5 phrase '≤ 150 ms' in contract, parts and bench | PASS | missing in [] |
| 82 | 4c DU5 phrase 'late-ready' in contract, parts and bench | PASS | missing in [] |
| 83 | 4b DU5 bench values all stated in the contract row | PASS | bench-only [] |
| 84 | 4a DU6 required values in contract, parts and bench | PASS | ['1.02 V'] |
| 85 | 4b DU6 bench values all stated in the contract row | PASS | bench-only [] |
| 86 | 4a DU7 required values in contract, parts and bench | PASS | [] |
| 87 | 4b DU7 bench values all stated in the contract row | PASS | bench-only [] |
| 88 | 4a DU8 required values in contract, parts and bench | PASS | ['1 ms', '100 ms', '16.90 V', '2.70 V', '2.798 V', '373 ms', '713 ms', '800 ms', '816 ms'] |
| 89 | 4c DU8 phrase '≤ 1 ms' in contract, parts and bench | PASS | missing in [] |
| 90 | 4b DU8 bench values all stated in the contract row | PASS | bench-only [] |
| 91 | 4a DU9 required values in contract, parts and bench | PASS | ['400 ms', '5 ms'] |
| 92 | 4b DU9 bench values all stated in the contract row | PASS | bench-only [] |
| 93 | 4a DU10 required values in contract, parts and bench | PASS | [] |
| 94 | 4b DU10 bench values all stated in the contract row | PASS | bench-only [] |
| 95 | 4a HU1 required values in contract, parts and bench | PASS | [] |
| 96 | 4b HU1 bench values all stated in the contract row | PASS | bench-only [] |
| 97 | 4a HU2 required values in contract, parts and bench | PASS | ['100 ms'] |
| 98 | 4b HU2 bench values all stated in the contract row | PASS | bench-only [] |
| 99 | 4a HU3 required values in contract, parts and bench | PASS | ['400 ms'] |
| 100 | 4b HU3 bench values all stated in the contract row | PASS | bench-only [] |
| 101 | 4a HU4 required values in contract, parts and bench | PASS | [] |
| 102 | 4b HU4 bench values all stated in the contract row | PASS | bench-only [] |
| 103 | 4a HU5 required values in contract, parts and bench | PASS | ['1 ms', '100 ms', '60 mV', '600 s'] |
| 104 | 4b HU5 bench values all stated in the contract row | PASS | bench-only [] |
| 105 | 4a HU6 required values in contract, parts and bench | PASS | ['10 s'] |
| 106 | 4b HU6 bench values all stated in the contract row | PASS | bench-only [] |
| 107 | 4a HU7 required values in contract, parts and bench | PASS | ['1.60 s'] |
| 108 | 4c HU7 phrase '1.30–1.60 s' in contract, parts and bench | PASS | missing in [] |
| 109 | 4b HU7 bench values all stated in the contract row | PASS | bench-only [] |
| 110 | 4a HU8 required values in contract, parts and bench | PASS | ['10 s'] |
| 111 | 4b HU8 bench values all stated in the contract row | PASS | bench-only [] |
| 112 | 4a HU9 required values in contract, parts and bench | PASS | [] |
| 113 | 4b HU9 bench values all stated in the contract row | PASS | bench-only [] |
| 114 | 4a HU10 required values in contract, parts and bench | PASS | ['10 s'] |
| 115 | 4b HU10 bench values all stated in the contract row | PASS | bench-only [] |
| 116 | 4a HU11 required values in contract, parts and bench | PASS | ['1 s', '10 s', '17.0 V', '17.4 V'] |
| 117 | 4b HU11 bench values all stated in the contract row | PASS | bench-only [] |
| 118 | 4a HU12 required values in contract, parts and bench | PASS | ['0.53 V', '10 ms', '10.31 V', '100 ms', '15 ms', '1666 ms', '175 ms', '1786 ms', '183 ms', '1841 ms', '63 ms'] |
| 119 | 4b HU12 bench values all stated in the contract row | PASS | bench-only [] |
| 120 | 4a HU13 required values in contract, parts and bench | PASS | ['10 s', '60 mV'] |
| 121 | 4c HU13 phrase 'origin + 10 s' in contract, parts and bench | PASS | missing in [] |
| 122 | 4b HU13 bench values all stated in the contract row | PASS | bench-only [] |
| 123 | 4a HU14 required values in contract, parts and bench | PASS | ['10 s', '2.3 s'] |
| 124 | 4b HU14 bench values all stated in the contract row | PASS | bench-only [] |
| 125 | 5a DU3 legal set: bench == contract | PASS | contract ['1 × 5', '1 × 6', '2 × 5', '4 + 6', '6 + 4'], bench ['1 × 5', '1 × 6', '2 × 5', '4 + 6', '6 + 4'] |
| 126 | 5b 2 × 6 not in the legal set | PASS |  |
| 127 | 5c every 2 × 6 mention is marked stress / not legal | PASS |  |
| 128 | 6a envelope values in contract §11 fault row | PASS | missing [] |
| 129 | 6a envelope values in power R13 | PASS | missing [] |
| 130 | 6a envelope values in parts §21 + §22 + §23 + §24 | PASS | missing [] |
| 131 | 6a envelope values in model round8.out.md | PASS | missing [] |
| 132 | 6a envelope values in model round7.out.md | PASS | missing [] |
| 133 | 6a envelope values in model round6.out.md | PASS | missing [] |
| 134 | 6a envelope values in bench P-FUSE | PASS | missing [] |
| 135 | 6a envelope values in bench P-RS | PASS | missing [] |
| 136 | 6a envelope values in model round5.out.md | PASS | missing [] |
| 137 | 6b CH1 values in contract §11a | PASS | missing [] |
| 138 | 6b CH1 values in power R19 | PASS | missing [] |
| 139 | 6b CH1 values in bench P-CHGINH | PASS | missing [] |
| 140 | 6b CH1 values in parts §21 | PASS | missing [] |
| 141 | 6g HU12 off-grid resume in contract HU12 | PASS | missing [] |
| 142 | 6g HU12 off-grid resume in bench P-PFB (i) | PASS | missing [] |
| 143 | 6g HU12 off-grid resume in power R20 | PASS | missing [] |
| 144 | 6g Q-FW-54 missed-poll rule in contract HU12 | PASS | missing [] |
| 145 | 6g Q-FW-54 missed-poll rule in parts HU12 | PASS | missing [] |
| 146 | 6g Q-FW-54 missed-poll rule in bench P-PFB (i) | PASS | missing [] |
| 147 | 6h fallback (C) geometry in contract §6/§7 | PASS | missing [] |
| 148 | 6i bound condition PL1/rise ≤ 0.379 (no live 0.4xx ratio) | PASS | wrong in [] |
| 149 | 6j round-9 cumulative bound keys in contract §11 fault row | PASS | missing [] |
| 150 | 6j round-9 cumulative bound keys in power R13 | PASS | missing [] |
| 151 | 6j round-9 cumulative bound keys in parts §26 | PASS | missing [] |
| 152 | 6j round-9 cumulative bound keys in model round10.out.md | PASS | missing [] |
| 153 | 6j round-9 cumulative bound keys in parts §25 | PASS | missing [] |
| 154 | 6j round-9 cumulative bound keys in bench P-RS | PASS | missing [] |
| 155 | 6j round-9 cumulative bound keys in model round9.out.md | PASS | missing [] |
| 156 | 6k round-10 arithmetic: R_S,max × k_F·Q + partial cycles + arc = E_cum = model value ≤ carried 87.0 J | PASS | E_RS ≤ 8.61 Ω × 5.908 A²s + 2 × 2 × 16.67 ms × 8.61 Ω × (3.318 A)² + 139.79 W × 0.1 s = 50.9 + 6.3 + 14.0 = 71.2 J / model 71.2 J |
| 157 | 6l round-11 kernel-class bound keys in contract §11 fault row | PASS | missing [] |
| 158 | 6l round-11 kernel-class bound keys in power R13 | PASS | missing [] |
| 159 | 6l round-11 kernel-class bound keys in parts §27 | PASS | missing [] |
| 160 | 6l round-11 kernel-class bound keys in bench rev 11 note | PASS | missing [] |
| 161 | 6l round-11 kernel-class bound keys in model round11.out.md | PASS | missing [] |
| 162 | 6m round-11 arithmetic: R_S,max × k_F × r × Q + arc = E_dir = model value; r ≤ 1.25 and E_dir ≤ carried 87.0 J | PASS | E_RS ≤ 8.61 Ω × 1.25 × 1.056 × 4.727 A²s + 14.0 J = 67.7 J / model r 1.0560 |
| 163 | 6o' F6 ±31 coordinates (radar at +31) in contract F-table B3 | PASS | missing []; live old coordinate [] |
| 164 | 6o' F6 ±31 coordinates (radar at +31) in contract F-table B17 | PASS | missing []; live old coordinate [] |
| 165 | 6o' F6 ±31 coordinates (radar at +31) in contract §6 B3 | PASS | missing []; live old coordinate [] |
| 166 | 6o' F6 ±31 coordinates (radar at +31) in contract §6 B17 | PASS | missing []; live old coordinate [] |
| 167 | 6o' F6 ±31 coordinates (radar at +31) in contract §6 B18 | PASS | missing []; live old coordinate [] |
| 168 | 6o' F6 ±31 coordinates (radar at +31) in parts §30 ALS | PASS | missing []; live old coordinate [] |
| 169 | 6o' F6 ±31 coordinates (radar at +31) in parts §30 window | PASS | missing []; live old coordinate [] |
| 170 | 6o' F6 ±31 coordinates (radar at +31) in parts §30 SW1 | PASS | missing []; live old coordinate [] |
| 171 | 6o' F6 ±31 coordinates (radar at +31) in parts §1 ALS row | PASS | missing []; live old coordinate [] |
| 172 | 6o' F6 ±31 coordinates (radar at +31) in parts §1 radar row | PASS | missing []; live old coordinate [] |
| 173 | 6p' CR-3 signal and limits in contract §11a RADAR_EN | PASS | missing [] |
| 174 | 6p' CR-3 signal and limits in contract §11a RADAR_WAKE | PASS | missing [] |
| 175 | 6p' CR-3 signal and limits in contract §12 status bits | PASS | missing [] |
| 176 | 6p' CR-3 signal and limits in contract §11 radar row | PASS | missing [] |
| 177 | 6p' CR-3 signal and limits in parts §3.9.3 / §14.7 GPIO56 | PASS | missing [] |
| 178 | 6p' CR-3 signal and limits in parts §4 D fallback | PASS | missing [] |
| 179 | 6p' contract header v0.9 (CR-3 applied) | PASS |  |
| 180 | 6p' parts header v0.9n with §31 | PASS |  |
| 181 | 6p' BOM radar rows U110–U115, Y110, MISC30/31; U116 on line 30 (qty 10), U117 on line 28 (qty 7); no U36/EKMB/PIR | PASS | missing []; shared True; live [] |
| 182 | 6p' bench v9.0 delta carries P-RAD1–6, TH-RAD, RAD4-S1…S8, QB4-R1…R3, BUF5-R1…R4; replaces P-PIR1; H-RAD-REG first | PASS | missing [] |
| 183 | 6p' bench v8.8 P-PIR1 row superseded by CR-3 | PASS | / P-PIR1 / (removed by CR-3) / **Superseded by CR-3 (contract v0.9): the PIR is  |
| 184 | 6p' parts §31 all-in and delta equal cr3_radar.out.md (live BOM, frozen estimator, CR3-APPLY-SELFCHECK = PASS) | PASS | ALLIN 1048.47 / 617.00 / 400.24 / 301.74; DELTA +27.61 / +13.81 / +6.21 / +6.35; SELFCHECK PASS |
| 185 | 6p' no live PIR / EKMB / option S in contract body | PASS |  |
| 186 | 6p' no live PIR / EKMB / option S in parts §1 | PASS |  |
| 187 | 6p' no live PIR / EKMB / option S in parts GPIO maps | PASS |  |
| 188 | 6p' no live PIR / EKMB / option S in parts §10 | PASS |  |
| 189 | 6p' no live PIR / EKMB / option S in parts §18.11 | PASS |  |
| 190 | 6p' no live PIR / EKMB / option S in parts §31 | PASS |  |
| 191 | 6p' no live PIR / EKMB / option S in bench v9.0 | PASS |  |
| 192 | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in contract changelog | PASS | missing [] |
| 193 | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in contract §11a RADAR_EN | PASS | missing [] |
| 194 | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in parts §31 U117 | PASS | missing [] |
| 195 | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in BOM line 28 | PASS | missing [] |
| 196 | 6t no other flip-flop named for U117 (contract, parts, BOM, CR-3 record) | PASS | substitutes [] |
| 197 | 6t contract §12a H-RAD closure matches the lead ruling | PASS | missing []; forbidden [] |
| 198 | 6t contract §12a H-RAD-REG closure matches the lead ruling | PASS | missing []; forbidden [] |
| 199 | 6t contract §12a H-CR3-ISO closure matches the lead ruling | PASS | missing []; forbidden [] |
| 200 | 6t contract §12a H-VA-FAULT closure matches the lead ruling | PASS | missing []; forbidden [] |
| 201 | 6t contract §12a H-CR3-FS closure matches the lead ruling | PASS | missing []; forbidden [] |
| 202 | 6t contract §12a H-CR3-ABS closure matches the lead ruling | PASS | missing []; forbidden [] |
| 203 | 6t CR-3 record Q-R10/11/12 marked ruled (#8 7677786378); no 'required at apply' | PASS | {'Q-R10': ' m and/or approach + dwell), no hardware change; H-CR3-ISO /', 'Q-R11': '*ruled (#8 7677786378):** Gate 2b schematic item; H-CR3-FS /', 'Q-R12': 'rgument; UL, price and ordering code at Gate 2b; H-CR3-ABS /'} |
| 204 | 6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, own stop) are separate rows; H-RAD needs both | PASS | missing []; fault limit in normal pass [] |
| 205 | 6t A121 package datum: 5.20 along x, 5.50 along y, body extents = centre ± (2.60, 2.75), ABS-P stack and coverage (contract §6 B17 = CR-3 §2.4) | PASS | missing []; swapped 0; ext x +28.40 … +33.60, y −42.35 … −47.85 |
| 206 | 6t no non-V-0 absorber alternate (MMI) in the BOM or parts §31 | PASS | [] |
| 207 | 6t no live PIR in parts (outside the head and §28–§30) (each mention marked history/superseded/CR-3) | PASS |  |
| 208 | 6t no live PIR in energy-buffer (outside §9) (each mention marked history/superseded/CR-3) | PASS |  |
| 209 | 6t no live PIR in ux-direction §3.3 (each mention marked history/superseded/CR-3) | PASS |  |
| 210 | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | PASS | missing [] |
| 211 | 6u Path F entry text identical in bench P-RAD2 and both H-CR3-ISO copies ((b)-only miss enters Path F) | PASS | {'bench P-RAD2': 'does not enter Path F: it fails P-RAD2 and goes to the lead.', 'contract H-CR3-ISO': 'does not enter Path F: it fails P-RAD2 and goes to the lead.', 'parts H-CR3-ISO': 'does not enter Path F: it fails P-RAD2 and goes to the lead.'} |
| 212 | 6u ABS-P: no coverage exception (Q-R14) in contract B17 and CR-3 §2.3/§2.4; 53° E-plane stays [verify] in both | PASS | exception text in [] |
| 213 | 6u bench v9.0 RAD-VA1…VA5 (FW-RADAR-VA through missed ACK, companion reset, recovery, commanded reboot, going dark) | PASS | missing [] |
| 214 | 6u single-fault VA corrected (continuous RX): 5.712 VA from 1 s reported as not met under H-VA-FAULT; no live 4.996 / 5.003 claim | PASS | missing []; stale [] |
| 215 | 6u Q-R15 anchors at (±41.5, −37) in both F5 rows; no live (±38, −37) | PASS | f5 2; old [] |
| 216 | 6t fallback D: radar rows priced in all variants, D not buildable, revival held until supply/off-path/power review | PASS |  |
| 217 | 6e PFB band / CH0 dead-band values in contract §11a | PASS | missing [] |
| 218 | 6e PFB band / CH0 dead-band values in contract HU12 | PASS | missing [] |
| 219 | 6e PFB band / CH0 dead-band values in power R20 | PASS | missing [] |
| 220 | 6e PFB band / CH0 dead-band values in bench P-PFB (h) | PASS | missing [] |
| 221 | 6e PFB band / CH0 dead-band values in parts §21 | PASS | missing [] |
| 222 | 6e PFB band / CH0 dead-band values in model round5.out.md | PASS | missing [] |
| 223 | 6f dead band = PFB band ± E_VAC (model arithmetic) | PASS | PFB band 8.37-9.78 V widened by E_VAC 0.53 V / dead band on the measured V_AC_pk: 7.84-10.31 V |
| 224 | 6c CH1 arithmetic V_LL band top + E_VBUS = CC_V_BUS_ABOVE_LL | PASS | CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V |
| 225 | 6d CH1 budget terms sum to the stated linear sum and E_VBUS | PASS | sum 229.4 mV over 12 terms vs 230 |
| 226 | 6q CR-1 CC_V_BUS_REARM single value, at or above the cr1 proven minimum, cr1 PASS | PASS | cr1 minimum 16.8610; stated ['16.90'] |
| 227 | 6q CR-1 DU8 restated on CH1 with the LL_SHED read-back | PASS | missing [] |
| 228 | 6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed | PASS | cr1 ('1', '340', '713', '0.0861'); missing [] |
| 229 | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | PASS | cr1 ('800', '816', '0.0986', '7.9') ('16', '1840', '0.2223', '5.6'); missing [] |
| 230 | 6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery | PASS | missing {} |
| 231 | 6q contract header v0.9 (from v0.8m) with the CR-1 and CR-2 changelog kept | PASS |  |
| 232 | 6s CR-3 cr3_radar.out.md summary keys present | PASS | missing [] |
| 233 | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | PASS | out keys {'CR3-DARK-MW': '17.18', 'CR3-AWAKE-MW': '2.96', 'CR3-TAB-MW': '8.57', 'CR3-PEAK-W': '0.311', 'CR3-HOLDOFF-S': '1.24', 'CR3-ACFAIL-MJ': '7.18 / 19.90', 'CR3-LR-DB': '4.9', 'CR3-FB-DB': '27.1', 'CR3-FB-NOWALL-DB': '36.9', 'CR3-D1-MM': '7.90 (7.34-8.43)', 'CR3-DELTA': '+27.61 / +13.81 / +6.21 / +6.35', 'CR3-BASE': '1020.86 / 603.19 / 394.03 / 295.39', 'CR3-XFER-MS': '3.49', 'CR3-VMODE-V': '12.83', 'CR3-CBULK-MIN-UF': '73', 'CR3-HOLDOFF-MAX-S': '4.75', 'CR3-ACK-S': '5.00', 'CR3-VMODE-BENCH-V': '12.69', 'CR3-TRIG': 'PF 0.10 ms / 12.83 V; LOWPK 22.08 ms / 15.25 V; PFB 63.00 ms / 18.63 V', 'CR3-RECOVERY': 'low 10 ms, deadline 5.00 s, max 3 per rolling hour', 'CR3-VA-AWAKE': '3.174 / 5.737', 'CR3-VA-DARK': '3.171 / 5.691', 'CR3-VA-OVERLAP': '3.649 / 6.301', 'CR3-VA-OK': 'PASS', 'CR3-VA-FAULT-OK': 'FAIL', 'CR3-VA-FAULT-SHORT': '0.637'}; doc missing [] |
| 234 | 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour | PASS | trig {'PF': ('0.10', '12.83'), 'LOWPK': ('22.08', '15.25'), 'PFB': ('63.00', '18.63')}; recovery low 10 ms, deadline 5.00 s, max 3 per rolling hour; doc missing [] |
| 235 | 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | PASS | recomputed L_R 4.9, no-wall 36.86, ACF 7.18/19.90 mJ, headroom 3.49 ms, V_MODE 12.83 V, C_min 73.5 uF, hold-off 1.237–4.750 s, ACK 5.000 s, bench V_MODE 12.69 V (headroom 2.83 ms at 220 uF), VA [3.174, 5.737]/[3.171, 5.691]/[3.649, 6.301], base_ok True; out {'CR3-DARK-MW': '17.18', 'CR3-AWAKE-MW': '2.96', 'CR3-TAB-MW': '8.57', 'CR3-PEAK-W': '0.311', 'CR3-HOLDOFF-S': '1.24', 'CR3-ACFAIL-MJ': '7.18 / 19.90', 'CR3-LR-DB': '4.9', 'CR3-FB-DB': '27.1', 'CR3-FB-NOWALL-DB': '36.9', 'CR3-D1-MM': '7.90 (7.34-8.43)', 'CR3-DELTA': '+27.61 / +13.81 / +6.21 / +6.35', 'CR3-BASE': '1020.86 / 603.19 / 394.03 / 295.39', 'CR3-XFER-MS': '3.49', 'CR3-VMODE-V': '12.83', 'CR3-CBULK-MIN-UF': '73', 'CR3-HOLDOFF-MAX-S': '4.75', 'CR3-ACK-S': '5.00', 'CR3-VMODE-BENCH-V': '12.69', 'CR3-TRIG': 'PF 0.10 ms / 12.83 V; LOWPK 22.08 ms / 15.25 V; PFB 63.00 ms / 18.63 V', 'CR3-RECOVERY': 'low 10 ms, deadline 5.00 s, max 3 per rolling hour', 'CR3-VA-AWAKE': '3.174 / 5.737', 'CR3-VA-DARK': '3.171 / 5.691', 'CR3-VA-OVERLAP': '3.649 / 6.301', 'CR3-VA-OK': 'PASS', 'CR3-VA-FAULT-OK': 'FAIL', 'CR3-VA-FAULT-SHORT': '0.637'} |
| 236 | 6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ (no reuse of U100–U106, Y100, MISC20/21) | PASS | missing []; reused [] |
| 237 | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | PASS | missing []; superseded text (level enable, 50 ms ACK, brownout clear, PF-at-MODE) [] |
| 238 | 6s CR-3 radar-only scope (no PIR fallback), two-output rule, Stefan's clarification, L5 off, DU6 nominal 0 J, no front-only claim before P-RAD2 | PASS | missing []; live PIR fallback [] |
| 239 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | PASS |  |
| 240 | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | PASS | missing []; applied early []; RAD-VA3 '/ RAD-VA3 companion reset, panel on / AWAKE with the panel on; companion NRST pu' |
| 241 | 7 no live withdrawn values in contract | PASS |  |
| 242 | 7 no live withdrawn values in power | PASS |  |
| 243 | 7 no live withdrawn values in bench | PASS |  |
| 244 | 7 no live withdrawn values in buffer | PASS |  |
| 245 | 7 no live withdrawn values in parts §18.11 | PASS |  |
| 246 | 7 no live withdrawn values in parts §20 | PASS |  |
| 247 | 7 no live withdrawn values in parts §21 | PASS |  |
| 248 | 7 no live withdrawn values in parts §22 | PASS |  |
| 249 | 7 no live withdrawn values in parts §23 | PASS |  |
| 250 | 7 no live withdrawn values in parts §24 | PASS |  |
| 251 | 7 no live withdrawn values in parts §25 | PASS |  |
| 252 | 7 no live withdrawn values in parts §26 | PASS |  |
| 253 | 7 no live withdrawn values in parts §27 | PASS |  |
| 254 | 7 no live withdrawn values in parts §28 | PASS |  |
| 255 | 7 no live withdrawn values in parts §29 | PASS |  |
| 256 | 7 no live withdrawn values in parts §30 | PASS |  |
| 257 | 7 no live withdrawn values in bom | PASS |  |

**257 PASS, 0 FAIL.**

## Negative controls (planted contradictions; each must FAIL)

| Control | Checks failing | Caught |
|---|---|---|
| DU3-style: bench runs 2 × 6 ms as legal | 5a DU3 legal set: bench == contract; 5b 2 × 6 not in the legal set | yes |
| bench DU8 gap 3 ms vs contract 1 ms | 4a DU8 required values in contract, parts and bench; 4c DU8 phrase '≤ 1 ms' in contract, parts and bench | yes |
| bench DU5 service bound 150 ms | 4c DU5 phrase '≤ 110 ms' in contract, parts and bench; 4b DU5 bench values all stated in the contract row | yes |
| DU7 tag removed from bench | 3 P-QB4 DU7 tagged in both the procedure and the pass cell; 4b DU6 bench values all stated in the contract row | yes |
| duplicate HU3 row in the contract | 2a HU IDs unique and complete (contract); 2b HU rows identical (contract vs parts) | yes |
| DU10 present but DU1 missing | 2a DU IDs unique and complete (contract); 2b DU rows identical (contract vs parts); 4a DU1 required values in contract, parts and bench | yes |
| contract HU13 deadline 20 s | 2b HU rows identical (contract vs parts) | yes |
| live 45.7 J in the contract §11 residual clause (row also carries a withdrawn note) | 6a envelope values in contract §11 fault row; 7 no live withdrawn values in contract | yes |
| live T_m ≥ 190 °C in the contract H-RS register row | 1b register rows byte-identical; 7 no live withdrawn values in contract | yes |
| live T_m ≥ 200 °C in the contract H-RS register row | 1b register rows byte-identical; 7 no live withdrawn values in contract | yes |
| CH1 16.72 V in contract §11a | 6c CH1 arithmetic V_LL band top + E_VBUS = CC_V_BUS_ABOVE_LL; 7 no live withdrawn values in contract | yes |
| HU12 dead band 8.37–9.78 V without E_VAC | 2b HU rows identical (contract vs parts); 6e PFB band / CH0 dead-band values in contract HU12 | yes |
| HU13 deadline 20 s in contract and parts (bench left at 10 s) | 4c HU13 phrase 'origin + 10 s' in contract, parts and bench | yes |
| parts register copy drifts | 1b register rows byte-identical | yes |
| HU12 resume 2666 ms in contract | 2b HU rows identical (contract vs parts) | yes |
| bench DU5 timeout cap 200 ms | 4b DU5 bench values all stated in the contract row | yes |
| power R13 PL1 114.6 °C | 6a envelope values in power R13 | yes |
| bench P-RS (g) reverted to T2 + half-wave | 6a envelope values in bench P-RS | yes |
| contract HU12 off-grid deadline 1776 ms | 2b HU rows identical (contract vs parts); 4a HU12 required values in contract, parts and bench; 6g HU12 off-grid resume in contract HU12 | yes |
| contract fault row shield ratio 0.446 | 6i bound condition PL1/rise ≤ 0.379 (no live 0.4xx ratio) | yes |
| contract §6 C_bulk back at y +20.5 … +30.5 | 6h fallback (C) geometry in contract §6/§7 | yes |
| live 68.5 J bound in power R13 | 7 no live withdrawn values in power | yes |
| late-ready case dropped from bench P-QB4 | 4c DU5 phrase 'late-ready' in contract, parts and bench | yes |
| bench P-PFB HU12 deadline 1766 ms | 4a HU12 required values in contract, parts and bench | yes |
| contract fault row HDT 130 °C | 6a envelope values in contract §11 fault row | yes |
| bench P-RS (g) blocker 125 °C | 6a envelope values in bench P-RS; 6j round-9 cumulative bound keys in bench P-RS | yes |
| live τ_T ≤ 20 s in the contract fault row | 6a envelope values in contract §11 fault row; 7 no live withdrawn values in contract | yes |
| H-RS-PULSE register key renamed in contract §12a | 1a register keys equal (contract §12a vs parts §18.11); 1b register rows byte-identical; 1c register contains H-RS-PULSE | yes |
| P-RS pulse-train release blocker dropped | 6j round-9 cumulative bound keys in bench P-RS | yes |
| contract partial-cycle term dropped (64.8 J) | 6k round-10 arithmetic: R_S,max × k_F·Q + partial cycles + arc = E_cum = model value ≤ carried 87.0 J | yes |
| model round10 per-cycle bound 61.2 J (docs say 71.2 J) | 6k round-10 arithmetic: R_S,max × k_F·Q + partial cycles + arc = E_cum = model value ≤ carried 87.0 J | yes |
| instantaneous floor reinstated in the contract fault row | 7 no live withdrawn values in contract | yes |
| model round9 cumulative 94.8 J (docs say 64.8 J) | 6j round-9 cumulative bound keys in model round9.out.md | yes |
| live 'proven maximum' fixed-band claim back in the contract fault row | 7 no live withdrawn values in contract | yes |
| power R13 floor 2.37 In | 6j round-9 cumulative bound keys in power R13 | yes |
| bench P-RS F1 ∫i² limit dropped | 6j round-9 cumulative bound keys in bench P-RS | yes |
| contract k_F 1.25 applied wrongly (5.000 A²s) | 6k round-10 arithmetic: R_S,max × k_F·Q + partial cycles + arc = E_cum = model value ≤ carried 87.0 J | yes |
| contract HU12 missed-poll gap > 25 ms | 2b HU rows identical (contract vs parts); 4a HU12 required values in contract, parts and bench; 6g Q-FW-54 missed-poll rule in contract HU12 | yes |
| model round11 worst r 1.3560 (docs say 1.056) | 6l round-11 kernel-class bound keys in model round11.out.md; 6m round-11 arithmetic: R_S,max × k_F × r × Q + arc = E_dir = model value; r ≤ 1.25 and E_dir ≤ carried 87.0 J | yes |
| contract fault row direct residual 61.7 J | 6l round-11 kernel-class bound keys in contract §11 fault row; 6m round-11 arithmetic: R_S,max × k_F × r × Q + arc = E_dir = model value; r ≤ 1.25 and E_dir ≤ carried 87.0 J | yes |
| bench Q-FW-54 14 ms case dropped | 6g Q-FW-54 missed-poll rule in bench P-PFB (i) | yes |
| parts §27 claims r closes at ≤ 1.0 | 6l round-11 kernel-class bound keys in parts §27 | yes |
| contract F-table ALS at x −32 | 6o' F6 ±31 coordinates (radar at +31) in contract F-table B3 | yes |
| contract ALS window centred on the pinhole x −32 | 6o' F6 ±31 coordinates (radar at +31) in contract §6 B18 | yes |
| CR-1 re-arm level 16.85 V in contract and parts DU8 (below the cr1 minimum) | 6q CR-1 CC_V_BUS_REARM single value, at or above the cr1 proven minimum, cr1 PASS; 6q CR-1 DU8 restated on CH1 with the LL_SHED read-back | yes |
| CR-1 backlight deadline extended by restarts (both copies) | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 stalled-qualification bench case dropped | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 stale read-back treated as clear (both copies) | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 missed-poll bench cases dropped | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 retry cap removed from DU8 (both copies) | 6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed | yes |
| CR-1 DU6 17 sheds unscoped (both copies) | 6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed | yes |
| CR-1 LL_SHED read-back dropped from DU8 (both copies) | 6q CR-1 DU8 restated on CH1 with the LL_SHED read-back | yes |
| CR-3 r1: contract names U117 as 74LVC2G74 | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in contract changelog; 6t no other flip-flop named for U117 (contract, parts, BOM, CR-3 record) | yes |
| CR-3 r1: contract §11a U117 clear on RUN_ON_AC | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in contract §11a RADAR_EN | yes |
| CR-3 r1: BOM line 28 U117 wiring dropped | 6t U117 is SN74LVC1G74DCUR with D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON in BOM line 28 | yes |
| CR-3 r1: H-CR3-ISO allows a hardware fallback (both copies) | 6t contract §12a H-CR3-ISO closure matches the lead ruling | yes |
| CR-3 r1: H-CR3-ABS V-1 fallback (both copies) | 6t contract §12a H-CR3-ABS closure matches the lead ruling | yes |
| CR-3 r1: H-CR3-FS required at apply (both copies) | 6t contract §12a H-CR3-FS closure matches the lead ruling | yes |
| CR-3 r1: H-RAD closes without P-CAP3-R (both copies) | 6t contract §12a H-RAD closure matches the lead ruling | yes |
| CR-3 r1: bench P-CAP4-R settling 50 ms | 6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, own stop) are separate rows; H-RAD needs both | yes |
| CR-3 r2: P-CAP4-R normal pass allows the fault 17 VA | 6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, own stop) are separate rows; H-RAD needs both | yes |
| CR-3 r2: P-CAP3-R from-1 s limit 5.5 VA | 6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, own stop) are separate rows; H-RAD needs both | yes |
| CR-3 r2: P-CAP3-R row dropped | 6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, own stop) are separate rows; H-RAD needs both | yes |
| CR-3 r2: H-RAD fault limit 5.5 VA (both copies) | 6t contract §12a H-RAD closure matches the lead ruling | yes |
| CR-3 r2: P-RAD2 Path F accepts a rear wake | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r2: P-RAD2 Path F re-scores the dB miss | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r2: P-RAD2 Path F front 2.0 s approach | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r2: cr3doc P-RAD2 row differs from the bench | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r2: H-CR3-ISO Path F missing (both copies) | 6t contract §12a H-CR3-ISO closure matches the lead ruling | yes |
| CR-3 r2: H-CR3-ISO forbids through-wall presence (both copies) | 6t contract §12a H-CR3-ISO closure matches the lead ruling | yes |
| CR-3 r2: H-RAD-REG keeps a team FCC determination (both copies) | 6t contract §12a H-RAD-REG closure matches the lead ruling | yes |
| CR-3 r2: H-RAD-REG not an owner sign-off (both copies) | 6t contract §12a H-RAD-REG closure matches the lead ruling | yes |
| CR-3 r2: P-RAD1 bevel coupon dropped | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r2: contract radar row VA DARK edited | 6p' CR-3 signal and limits in contract §11 radar row | yes |
| CR-3 r2: A121 package axes swapped in the contract | 6t A121 package datum: 5.20 along x, 5.50 along y, body extents = centre ± (2.60, 2.75), ABS-P stack and coverage (contract §6 B17 = CR-3 §2.4) | yes |
| CR-3 r2: A121 body extent edited in the CR-3 record | 6t A121 package datum: 5.20 along x, 5.50 along y, body extents = centre ± (2.60, 2.75), ABS-P stack and coverage (contract §6 B17 = CR-3 §2.4) | yes |
| CR-3 r2: FW-RADAR-VA dropped from the record | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 r3: Path F entry drops the (b)-only case in the parts copy | 1b register rows byte-identical; 6u Path F entry text identical in bench P-RAD2 and both H-CR3-ISO copies ((b)-only miss enters Path F) | yes |
| CR-3 r3: ABS-P coverage exception restored in the contract | 6u ABS-P: no coverage exception (Q-R14) in contract B17 and CR-3 §2.3/§2.4; 53° E-plane stays [verify] in both | yes |
| CR-3 r3: E-plane [verify] dropped from the CR-3 record | 6u ABS-P: no coverage exception (Q-R14) in contract B17 and CR-3 §2.3/§2.4; 53° E-plane stays [verify] in both | yes |
| CR-3 r3: P-RAD1 E/H cut dropped (bench) | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r3: contract line cap back to 4.996 VA | 6u single-fault VA corrected (continuous RX): 5.712 VA from 1 s reported as not met under H-VA-FAULT; no live 4.996 / 5.003 claim | yes |
| CR-3 r3: energy-buffer 5.003 VA claim live again | 6u single-fault VA corrected (continuous RX): 5.712 VA from 1 s reported as not met under H-VA-FAULT; no live 4.996 / 5.003 claim | yes |
| O2 plan: status changed to applied | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan: trip max 653 mA (out says 623) | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan: interlock needs a new S31 pin | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out: VA from 1 s 5.212 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan: qty-10 cost +5.36 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r3: IL3 drops the 17 VA first-second limit | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r3: ARMING timeout counted as a trip | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r7: DU6 STARVE back to the rev 6 13.41 mJ (out says 11.92) | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r7: DU6 margin back to +2.9 mJ | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r6: level clear restored (CLR̅ = ¬(T_UP ∧ PRE̅)) | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r6: P-OC4 polls-stopped back to ≤ 1 | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r6: IL9 radar off back to 46 ms | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r6: U133 swapped to a plain 1G04 | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out r7: IL9 rev 7 family A fresh enables 12 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r7: state D margin 28.5 mVA | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r8: state D rev 8 margin negative | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r8: IL5 F4d rev 8 under-books 12 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r8: IL9 A2 min from release 300.0 ms | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r8: SUPPLY_SEEN witness dropped | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r8: low_line STUCK_OFF cause dropped | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out r6: IL5 3 cases over the DU6 term | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r6: T_ARM need 1.312 s | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r6: budget decision dropped | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r5: FORCE back on UI_ALLOW | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out r5: enable opportunities back to 4 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r5: PANEL_RST pull-down back to 10 k | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r7: §3.2 bound back to 4.992 | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r5: RAD-VA6 boot-quiet criterion dropped | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out r5: IL5 ledger lost a case | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r5: in-zone counterexample passes | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r4: T_off max back to 1.188 s | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 out r5: state D reachable 3.2595 | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r4: FORCE back on WDO | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r4: no-nuisance IL5 row dropped | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out r3: G origins lost in the unlock trial | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r7: state D 3.2635 in the summary | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan r7: supply preset dropped (SUP_AC_OK without RUN_ON_AC) | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan r7: armed clear dropped (T_UPA = T_UP) | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 out r7: DU6 margin 8.9 % | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| O2 plan: G vs baseline 2 corners worse | 6v H-VA-FAULT O2 plan rev 8 numbers equal va_fault_plan.out.md (trip, τ, normal peak/margin, closed-loop VA from 1 s (extremal 5.081, hold target swept), late set and double fault, first second, live normal and with frames, IL3, D no-frame and with causality + boot quiet (forbidden and in-zone counterexample > 3.25, legal ≤ 3.25), replica, DU6 ledgers and margin (rev 7 at 40 cd/m², ≥ 10 %), IL5 0 lost and 0 over bound, IL5 F4c 0 under-booked, state D rev 7 TX-cap sweep and rev 8 late-start bound margin ≥ 32 mVA (lift, rule broken, under the bound), IL5 F4d rev 8 0 under-booked, IL9 A2 ≥ T_off min from the release, IL9 rev 7 0 fresh enables (A/B/C/A0), radar off 49 ms, T_ARM margin ≥ 50 ms, enable opportunities 5, R96/V_SYS, T_off and T_ARM, force at the clear, cost, G vs baseline through unlock by phase, RILIM) | yes |
| RAD-VA3: AWAKE re-command restored | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan: UI_ALLOW applied early in the contract | 2b DU rows identical (contract vs parts); 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 plan: interlock VA credit claimed | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| O2 applied early: OC_OK in the contract | 6v O2 plan rev 8 status not applied, poll-clocked clear, F-R6 flags, 0 new gates / no new S31 pin, zero VA credit, Q-R18/Q-R19, FW-UI-LOCK, bench rows; contract and parts untouched; RAD-VA3 aligned (no AWAKE re-command) | yes |
| CR-3 r3: H-VA-FAULT dropped from the contract register | 1a register keys equal (contract §12a vs parts §18.11); 1b register rows byte-identical; 6t contract §12a H-VA-FAULT closure matches the lead ruling | yes |
| CR-3 r3: H-VA-FAULT claims closed (both copies) | 6t contract §12a H-VA-FAULT closure matches the lead ruling | yes |
| CR-3 r3: FW-RADAR-VA companion safe start dropped | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 r3: bench RAD-VA2 row dropped | 6u bench v9.0 RAD-VA1…VA5 (FW-RADAR-VA through missed ACK, companion reset, recovery, commanded reboot, going dark) | yes |
| CR-3 r3: P-CAP3-R loses the H-VA-FAULT note | 6t bench v9.0 P-CAP4-R (normal only: ≤ 19 ms settling, 16 / 3.25 VA, own stop 17 / 3.4) and P-CAP3-R (UI-branch faults: 17 / 5.1 VA, own stop) are separate rows; H-RAD needs both | yes |
| CR-3 r3 Q-R15: contract §7 anchors back at (±38, −37) | 6u Q-R15 anchors at (±41.5, −37) in both F5 rows; no live (±38, −37) | yes |
| CR-3 r3 Q-R15: contract F5 table anchors back at (±38, −37) | 6u Q-R15 anchors at (±41.5, −37) in both F5 rows; no live (±38, −37) | yes |
| CR-3 r3: cr3 out fault reported PASS at 5.737 | 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 r1: CR-3 record Q-R11 back to required at apply | 6t CR-3 record Q-R10/11/12 marked ruled (#8 7677786378); no 'required at apply' | yes |
| CR-3 r1: BOM MISC31 alternate back to MMI | 6t no non-V-0 absorber alternate (MMI) in the BOM or parts §31 | yes |
| CR-3 r1: parts §7 PIR cost row live | 6t no live PIR in parts (outside the head and §28–§30) (each mention marked history/superseded/CR-3) | yes |
| CR-3 r1: parts §3 expander carries a live PIR | 6t no live PIR in parts (outside the head and §28–§30) (each mention marked history/superseded/CR-3) | yes |
| CR-3 r1: ux §3.3 approach rule unmarked | 6t no live PIR in ux-direction §3.3 (each mention marked history/superseded/CR-3) | yes |
| CR-3 r1: P-RAD1 dye-black coupon dropped | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r1: P-RAD2 T7 side approach dropped | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height | yes |
| CR-3 r1: BOM U117 named SN74LVC2G74 | 6t no other flip-flop named for U117 (contract, parts, BOM, CR-3 record) | yes |
| CR-3 r1: fallback D revival not held | 6t fallback D: radar rows priced in all variants, D not buildable, revival held until supply/off-path/power review | yes |
| CR-3 applied: contract §6 B17 radar centre back at (+31, −46.05) | 6o' F6 ±31 coordinates (radar at +31) in contract §6 B17 | yes |
| CR-3 applied: contract F-table B17 back at x +24 … +36 | 6o' F6 ±31 coordinates (radar at +31) in contract F-table B17 | yes |
| CR-3 applied: contract W1F window 1.20 mm | 6o' F6 ±31 coordinates (radar at +31) in contract §6 B17 | yes |
| CR-3 applied: contract §11a RADAR_EN on GPIO57 | 6p' CR-3 signal and limits in contract §11a RADAR_EN | yes |
| CR-3 applied: contract §11a RADAR_WAKE on bit 5 | 6p' CR-3 signal and limits in contract §11a RADAR_WAKE | yes |
| CR-3 applied: contract §11 radar DARK 15.18 mW | 6p' CR-3 signal and limits in contract §11 radar row | yes |
| CR-3 applied: H-RAD-REG missing from the parts register copy | 1a register keys equal (contract §12a vs parts §18.11); 1b register rows byte-identical | yes |
| CR-3 applied: H-CR3-ABS dropped from both registers | 1c register contains H-CR3-ABS; 6t contract §12a H-CR3-ABS closure matches the lead ruling | yes |
| CR-3 applied: parts §14.7 GPIO56 back to PIR_OUT | 6p' CR-3 signal and limits in parts §3.9.3 / §14.7 GPIO56 | yes |
| CR-3 applied: BOM U36 PIR row reinstated | 6p' BOM radar rows U110–U115, Y110, MISC30/31; U116 on line 30 (qty 10), U117 on line 28 (qty 7); no U36/EKMB/PIR | yes |
| CR-3 applied: BOM U111 MPN drift to STM32L431KBU6 | 6p' BOM radar rows U110–U115, Y110, MISC30/31; U116 on line 30 (qty 10), U117 on line 28 (qty 7); no U36/EKMB/PIR | yes |
| CR-3 applied: BOM U116 not on the AND3 line (qty 9) | 6p' BOM radar rows U110–U115, Y110, MISC30/31; U116 on line 30 (qty 10), U117 on line 28 (qty 7); no U36/EKMB/PIR | yes |
| CR-3 applied: bench v9.0 BUF5-R3 row dropped | 6p' bench v9.0 delta carries P-RAD1–6, TH-RAD, RAD4-S1…S8, QB4-R1…R3, BUF5-R1…R4; replaces P-PIR1; H-RAD-REG first | yes |
| CR-3 applied: bench v8.8 P-PIR1 live again | 6p' bench v8.8 P-PIR1 row superseded by CR-3 | yes |
| CR-3 applied: parts §31 qty-10 all-in 398.24 (out says 400.24) | 6p' parts §31 all-in and delta equal cr3_radar.out.md (live BOM, frozen estimator, CR3-APPLY-SELFCHECK = PASS) | yes |
| CR-3 applied: cr3 out self-check FAIL | 6p' parts §31 all-in and delta equal cr3_radar.out.md (live BOM, frozen estimator, CR3-APPLY-SELFCHECK = PASS) | yes |
| CR-3 applied: live PIR text in contract §8 | 6p' no live PIR / EKMB / option S in contract body | yes |
| CR-3 applied: contract header back to v0.8m | 6p' contract header v0.9 (CR-3 applied); 6q contract header v0.9 (from v0.8m) with the CR-1 and CR-2 changelog kept | yes |
| CR-3 doc DARK power 15.18 mW (out says 17.18) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 radar enable on GPIO57 | 6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ (no reuse of U100–U106, Y100, MISC20/21) | yes |
| CR-3 PIR fallback reinstated | 6s CR-3 radar-only scope (no PIR fallback), two-output rule, Stefan's clarification, L5 off, DU6 nominal 0 J, no front-only claim before P-RAD2 | yes |
| CR-3 out radome loss back to 1.0 dB (not the worst-phase 4.9) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 A121 reuses U100 (UI charger inhibit) | 6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ (no reuse of U100–U106, Y100, MISC20/21) | yes |
| CR-3 P-RAD2 no-wall limit dropped | 6t bench v9.0 UX additions (#8 7678734022): P-RAD1 dye-black carbon-free coupon first; P-RAD2 informative T7 side approach and T8 pet height; 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 regulatory gate only before sale | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 A121 left at y −46.05 | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out hold-off 0.84 s (under the 1 s first second) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 doc ACS-stuck AC-fail path without the 1 ms tail | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 enable back to a level gate on BRANCH_ON (no latch) | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 P-QB4 stuck-high case loses the no-further-shed criterion | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out transfer headroom 0.49 ms (below the 1.0 ms requirement) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 doc C_bulk minimum 37 uF | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 Q-R9 still open on the 103.6 mJ allowance | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out ACK deadline 0.80 s (inside the max hold-off) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 FW-RADAR-EN back to a 50 ms ACK from the edge | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 brownout claimed to clear U117 | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 BUF5-R1 back to PF trip at MODE | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 BUF5-R1 PF -> MODE 0.1 ms applied to every trigger (PFB limit dropped) | 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour | yes |
| CR-3 out PFB trigger at 33.00 ms | 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour | yes |
| CR-3 radar recovery limit 5 per hour | 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour | yes |
| CR-3 commanded reboot without a boot-count baseline | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 PF timing origin back to the PF_OK edge | 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour; 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 BUF5-R1 PF interval measured from PF_OK (RC excluded) | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 commanded reboot wait unbounded | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 RAD4-S7 without polling through the outage | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 RAD4-S6 NRST released before the injection (ACK not pending) | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 RAD4-S6 S31-reset trials scored from the lost deadline | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out bench V_bus at MODE 12.97 V (the PF trip) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, line VA per screen state (firstsec model) ≤ 3.25 / 5.1 with the overlap row illegal, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-2 HU13 (e) without hardware LL_SHED (both copies) | 6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery | yes |
| CR-2 HU5 reverted to valid while Q_CELL stays open (both copies) | 6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery; 7 no live withdrawn values in contract; 7 no live withdrawn values in parts §20 | yes |

**Negative controls: all caught.**
