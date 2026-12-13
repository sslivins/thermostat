# consistency.py output (Gate 2a delta rounds 5-11, PIR low-profile re-selection, round 13 PIR exposure and F6 ±31, round 14 option S baseline, contract v0.8m CR-1/CR-2, r1 retry scope, r2 backlight deadline, r3 fail-dark status, CR-3 radar proposal)

Coverage (honest): exact-copy checks for the Gate 2b register and the DU/HU tables; per-ID semantic number+unit checks between the contract row, the parts copy and the tagged bench clause (curated required values plus a bench-subset-of-contract rule with a named allow-list); the DU3 legal set parsed and compared; envelope (round-8 O18 analytic residual and joint bound, round-10 per-cycle cumulative band-change bound with its arithmetic (incl. the partial-cycle term) tied to the model output, round-11 kernel-class direct bound (worst r, E_dir arithmetic tied to round11.out.md, r ≤ 1.25 and E_dir ≤ 87.0 J), fallback (C) ratio 0.379, FR-PC HDT 138 °C, H-RS-ST), fallback (C) geometry and CH1 numbers matched in the contract, power delta, bench, parts §21–§27 and the model outputs; DU5 late-ready and HU12 deadlines including the off-grid resume and the Q-FW-54 missed-poll rule; the PIR MPN in the contract, parts, BOM and bench P-PIR1 rows (withdrawn MPNs only as a record), the lens envelope (max Ø, apex) agreeing across contract, parts §29 and BOM, and the §28/§29 cost; the F6 ±31 coordinates (PIR, ALS, ALS window, SW1/pinhole) in the contract F-table and §6 rows, parts §1 and §30, with no live superseded coordinate; the PIR exposure requirement (E ≥ 1.0 mm worst case, ≤ 3.0 mm) in the contract, parts §30, bench P-PIR1 and BOM, and the option M / S worst-case arithmetic recomputed from the §30.2 tolerance table; CH1 arithmetic; withdrawn values as live text. **Not covered:** prose outside these rows and sections, values written in words, whether any number is physically right (that is the model and the review), and documents not listed in F. A PASS is not an engineering review.

| # | Check | Result | Detail |
|---|---|---|---|
| 1 | 1a register keys equal (contract §12a vs parts §18.11) | PASS | 25 rows |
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
| 15 | 2a DU IDs unique and complete (contract) | PASS | ids ['DU1', 'DU2', 'DU3', 'DU4', 'DU5', 'DU6', 'DU7', 'DU8', 'DU9', 'DU10'] |
| 16 | 2b DU rows identical (contract vs parts) | PASS | contract 10, parts 10 |
| 17 | 2a HU IDs unique and complete (contract) | PASS | ids ['HU1', 'HU2', 'HU3', 'HU4', 'HU5', 'HU6', 'HU7', 'HU8', 'HU9', 'HU10', 'HU11', 'HU12', 'HU13', 'HU14'] |
| 18 | 2b HU rows identical (contract vs parts) | PASS | contract 14, parts 14 |
| 19 | 3 P-QB4 has a tagged clause for DU1 | PASS |  |
| 20 | 3 P-QB4 has a tagged clause for DU2 | PASS |  |
| 21 | 3 P-QB4 has a tagged clause for DU3 | PASS |  |
| 22 | 3 P-QB4 has a tagged clause for DU4 | PASS |  |
| 23 | 3 P-QB4 has a tagged clause for DU5 | PASS |  |
| 24 | 3 P-QB4 has a tagged clause for DU6 | PASS |  |
| 25 | 3 P-QB4 has a tagged clause for DU7 | PASS |  |
| 26 | 3 P-QB4 has a tagged clause for DU8 | PASS |  |
| 27 | 3 P-QB4 has a tagged clause for DU9 | PASS |  |
| 28 | 3 P-QB4 has a tagged clause for DU10 | PASS |  |
| 29 | 3 P-VCELL2 has a tagged clause for HU1 | PASS |  |
| 30 | 3 P-VCELL2 has a tagged clause for HU2 | PASS |  |
| 31 | 3 P-VCELL2 has a tagged clause for HU3 | PASS |  |
| 32 | 3 P-VCELL2 has a tagged clause for HU4 | PASS |  |
| 33 | 3 P-VCELL2 has a tagged clause for HU5 | PASS |  |
| 34 | 3 P-VCELL2 has a tagged clause for HU6 | PASS |  |
| 35 | 3 P-VCELL2 has a tagged clause for HU7 | PASS |  |
| 36 | 3 P-VCELL2 has a tagged clause for HU8 | PASS |  |
| 37 | 3 P-VCELL2 has a tagged clause for HU9 | PASS |  |
| 38 | 3 P-VCELL2 has a tagged clause for HU10 | PASS |  |
| 39 | 3 P-VCELL2 has a tagged clause for HU11 | PASS |  |
| 40 | 3 P-VCELL2 has a tagged clause for HU12 | PASS |  |
| 41 | 3 P-VCELL2 has a tagged clause for HU13 | PASS |  |
| 42 | 3 P-VCELL2 has a tagged clause for HU14 | PASS |  |
| 43 | 3 P-QB4 DU1 tagged in both the procedure and the pass cell | PASS |  |
| 44 | 3 P-QB4 DU2 tagged in both the procedure and the pass cell | PASS |  |
| 45 | 3 P-QB4 DU3 tagged in both the procedure and the pass cell | PASS |  |
| 46 | 3 P-QB4 DU4 tagged in both the procedure and the pass cell | PASS |  |
| 47 | 3 P-QB4 DU5 tagged in both the procedure and the pass cell | PASS |  |
| 48 | 3 P-QB4 DU6 tagged in both the procedure and the pass cell | PASS |  |
| 49 | 3 P-QB4 DU7 tagged in both the procedure and the pass cell | PASS |  |
| 50 | 3 P-QB4 DU8 tagged in both the procedure and the pass cell | PASS |  |
| 51 | 3 P-QB4 DU9 tagged in both the procedure and the pass cell | PASS |  |
| 52 | 3 P-QB4 DU10 tagged in both the procedure and the pass cell | PASS |  |
| 53 | 3 P-VCELL2 HU1 tagged in both the procedure and the pass cell | PASS |  |
| 54 | 3 P-VCELL2 HU2 tagged in both the procedure and the pass cell | PASS |  |
| 55 | 3 P-VCELL2 HU3 tagged in both the procedure and the pass cell | PASS |  |
| 56 | 3 P-VCELL2 HU4 tagged in both the procedure and the pass cell | PASS |  |
| 57 | 3 P-VCELL2 HU5 tagged in both the procedure and the pass cell | PASS |  |
| 58 | 3 P-VCELL2 HU6 tagged in both the procedure and the pass cell | PASS |  |
| 59 | 3 P-VCELL2 HU7 tagged in both the procedure and the pass cell | PASS |  |
| 60 | 3 P-VCELL2 HU8 tagged in both the procedure and the pass cell | PASS |  |
| 61 | 3 P-VCELL2 HU9 tagged in both the procedure and the pass cell | PASS |  |
| 62 | 3 P-VCELL2 HU10 tagged in both the procedure and the pass cell | PASS |  |
| 63 | 3 P-VCELL2 HU13 tagged in both the procedure and the pass cell | PASS |  |
| 64 | 3 P-VCELL2 HU14 tagged in both the procedure and the pass cell | PASS |  |
| 65 | 3 P-PFB (f) carries HU12 | PASS |  |
| 66 | 4a DU1 required values in contract, parts and bench | PASS | ['1.06 V', '45 cd/m²', '90 %'] |
| 67 | 4b DU1 bench values all stated in the contract row | PASS | bench-only [] |
| 68 | 4a DU2 required values in contract, parts and bench | PASS | [] |
| 69 | 4b DU2 bench values all stated in the contract row | PASS | bench-only [] |
| 70 | 4a DU3 required values in contract, parts and bench | PASS | ['10 ms', '2.70 V', '200 ms', '5 ms', '50 ms', '6 ms', '95 ms'] |
| 71 | 4b DU3 bench values all stated in the contract row | PASS | bench-only [] |
| 72 | 4a DU4 required values in contract, parts and bench | PASS | ['340 mA'] |
| 73 | 4b DU4 bench values all stated in the contract row | PASS | bench-only [] |
| 74 | 4a DU5 required values in contract, parts and bench | PASS | ['100 ms', '110 ms', '120 ms', '130 ms', '150 ms', '2.929 V', '20 ms'] |
| 75 | 4c DU5 phrase '≤ 110 ms' in contract, parts and bench | PASS | missing in [] |
| 76 | 4c DU5 phrase '≤ 150 ms' in contract, parts and bench | PASS | missing in [] |
| 77 | 4c DU5 phrase 'late-ready' in contract, parts and bench | PASS | missing in [] |
| 78 | 4b DU5 bench values all stated in the contract row | PASS | bench-only [] |
| 79 | 4a DU6 required values in contract, parts and bench | PASS | ['1.02 V'] |
| 80 | 4b DU6 bench values all stated in the contract row | PASS | bench-only [] |
| 81 | 4a DU7 required values in contract, parts and bench | PASS | [] |
| 82 | 4b DU7 bench values all stated in the contract row | PASS | bench-only [] |
| 83 | 4a DU8 required values in contract, parts and bench | PASS | ['1 ms', '100 ms', '16.90 V', '2.70 V', '2.798 V', '373 ms', '713 ms', '800 ms', '816 ms'] |
| 84 | 4c DU8 phrase '≤ 1 ms' in contract, parts and bench | PASS | missing in [] |
| 85 | 4b DU8 bench values all stated in the contract row | PASS | bench-only [] |
| 86 | 4a DU9 required values in contract, parts and bench | PASS | ['400 ms', '5 ms'] |
| 87 | 4b DU9 bench values all stated in the contract row | PASS | bench-only [] |
| 88 | 4a DU10 required values in contract, parts and bench | PASS | [] |
| 89 | 4b DU10 bench values all stated in the contract row | PASS | bench-only [] |
| 90 | 4a HU1 required values in contract, parts and bench | PASS | [] |
| 91 | 4b HU1 bench values all stated in the contract row | PASS | bench-only [] |
| 92 | 4a HU2 required values in contract, parts and bench | PASS | ['100 ms'] |
| 93 | 4b HU2 bench values all stated in the contract row | PASS | bench-only [] |
| 94 | 4a HU3 required values in contract, parts and bench | PASS | ['400 ms'] |
| 95 | 4b HU3 bench values all stated in the contract row | PASS | bench-only [] |
| 96 | 4a HU4 required values in contract, parts and bench | PASS | [] |
| 97 | 4b HU4 bench values all stated in the contract row | PASS | bench-only [] |
| 98 | 4a HU5 required values in contract, parts and bench | PASS | ['1 ms', '100 ms', '60 mV', '600 s'] |
| 99 | 4b HU5 bench values all stated in the contract row | PASS | bench-only [] |
| 100 | 4a HU6 required values in contract, parts and bench | PASS | ['10 s'] |
| 101 | 4b HU6 bench values all stated in the contract row | PASS | bench-only [] |
| 102 | 4a HU7 required values in contract, parts and bench | PASS | ['1.60 s'] |
| 103 | 4c HU7 phrase '1.30–1.60 s' in contract, parts and bench | PASS | missing in [] |
| 104 | 4b HU7 bench values all stated in the contract row | PASS | bench-only [] |
| 105 | 4a HU8 required values in contract, parts and bench | PASS | ['10 s'] |
| 106 | 4b HU8 bench values all stated in the contract row | PASS | bench-only [] |
| 107 | 4a HU9 required values in contract, parts and bench | PASS | [] |
| 108 | 4b HU9 bench values all stated in the contract row | PASS | bench-only [] |
| 109 | 4a HU10 required values in contract, parts and bench | PASS | ['10 s'] |
| 110 | 4b HU10 bench values all stated in the contract row | PASS | bench-only [] |
| 111 | 4a HU11 required values in contract, parts and bench | PASS | ['1 s', '10 s', '17.0 V', '17.4 V'] |
| 112 | 4b HU11 bench values all stated in the contract row | PASS | bench-only [] |
| 113 | 4a HU12 required values in contract, parts and bench | PASS | ['0.53 V', '10 ms', '10.31 V', '100 ms', '15 ms', '1666 ms', '175 ms', '1786 ms', '183 ms', '1841 ms', '63 ms'] |
| 114 | 4b HU12 bench values all stated in the contract row | PASS | bench-only [] |
| 115 | 4a HU13 required values in contract, parts and bench | PASS | ['10 s', '60 mV'] |
| 116 | 4c HU13 phrase 'origin + 10 s' in contract, parts and bench | PASS | missing in [] |
| 117 | 4b HU13 bench values all stated in the contract row | PASS | bench-only [] |
| 118 | 4a HU14 required values in contract, parts and bench | PASS | ['10 s', '2.3 s'] |
| 119 | 4b HU14 bench values all stated in the contract row | PASS | bench-only [] |
| 120 | 5a DU3 legal set: bench == contract | PASS | contract ['1 × 5', '1 × 6', '2 × 5', '4 + 6', '6 + 4'], bench ['1 × 5', '1 × 6', '2 × 5', '4 + 6', '6 + 4'] |
| 121 | 5b 2 × 6 not in the legal set | PASS |  |
| 122 | 5c every 2 × 6 mention is marked stress / not legal | PASS |  |
| 123 | 6a envelope values in contract §11 fault row | PASS | missing [] |
| 124 | 6a envelope values in power R13 | PASS | missing [] |
| 125 | 6a envelope values in parts §21 + §22 + §23 + §24 | PASS | missing [] |
| 126 | 6a envelope values in model round8.out.md | PASS | missing [] |
| 127 | 6a envelope values in model round7.out.md | PASS | missing [] |
| 128 | 6a envelope values in model round6.out.md | PASS | missing [] |
| 129 | 6a envelope values in bench P-FUSE | PASS | missing [] |
| 130 | 6a envelope values in bench P-RS | PASS | missing [] |
| 131 | 6a envelope values in model round5.out.md | PASS | missing [] |
| 132 | 6b CH1 values in contract §11a | PASS | missing [] |
| 133 | 6b CH1 values in power R19 | PASS | missing [] |
| 134 | 6b CH1 values in bench P-CHGINH | PASS | missing [] |
| 135 | 6b CH1 values in parts §21 | PASS | missing [] |
| 136 | 6g HU12 off-grid resume in contract HU12 | PASS | missing [] |
| 137 | 6g HU12 off-grid resume in bench P-PFB (i) | PASS | missing [] |
| 138 | 6g HU12 off-grid resume in power R20 | PASS | missing [] |
| 139 | 6g Q-FW-54 missed-poll rule in contract HU12 | PASS | missing [] |
| 140 | 6g Q-FW-54 missed-poll rule in parts HU12 | PASS | missing [] |
| 141 | 6g Q-FW-54 missed-poll rule in bench P-PFB (i) | PASS | missing [] |
| 142 | 6h fallback (C) geometry in contract §6/§7 | PASS | missing [] |
| 143 | 6i bound condition PL1/rise ≤ 0.379 (no live 0.4xx ratio) | PASS | wrong in [] |
| 144 | 6j round-9 cumulative bound keys in contract §11 fault row | PASS | missing [] |
| 145 | 6j round-9 cumulative bound keys in power R13 | PASS | missing [] |
| 146 | 6j round-9 cumulative bound keys in parts §26 | PASS | missing [] |
| 147 | 6j round-9 cumulative bound keys in model round10.out.md | PASS | missing [] |
| 148 | 6j round-9 cumulative bound keys in parts §25 | PASS | missing [] |
| 149 | 6j round-9 cumulative bound keys in bench P-RS | PASS | missing [] |
| 150 | 6j round-9 cumulative bound keys in model round9.out.md | PASS | missing [] |
| 151 | 6k round-10 arithmetic: R_S,max × k_F·Q + partial cycles + arc = E_cum = model value ≤ carried 87.0 J | PASS | E_RS ≤ 8.61 Ω × 5.908 A²s + 2 × 2 × 16.67 ms × 8.61 Ω × (3.318 A)² + 139.79 W × 0.1 s = 50.9 + 6.3 + 14.0 = 71.2 J / model 71.2 J |
| 152 | 6l round-11 kernel-class bound keys in contract §11 fault row | PASS | missing [] |
| 153 | 6l round-11 kernel-class bound keys in power R13 | PASS | missing [] |
| 154 | 6l round-11 kernel-class bound keys in parts §27 | PASS | missing [] |
| 155 | 6l round-11 kernel-class bound keys in bench rev 11 note | PASS | missing [] |
| 156 | 6l round-11 kernel-class bound keys in model round11.out.md | PASS | missing [] |
| 157 | 6m round-11 arithmetic: R_S,max × k_F × r × Q + arc = E_dir = model value; r ≤ 1.25 and E_dir ≤ carried 87.0 J | PASS | E_RS ≤ 8.61 Ω × 1.25 × 1.056 × 4.727 A²s + 14.0 J = 67.7 J / model r 1.0560 |
| 158 | 6n PIR low-profile MPN and envelope in contract §6 PIR row | PASS | missing []; live withdrawn MPN [] |
| 159 | 6n PIR low-profile MPN and envelope in parts §1 PIR row | PASS | missing []; live withdrawn MPN [] |
| 160 | 6n PIR low-profile MPN and envelope in parts Q-E4 PIR row | PASS | missing []; live withdrawn MPN [] |
| 161 | 6n PIR low-profile MPN and envelope in bom U36 | PASS | missing []; live withdrawn MPN [] |
| 162 | 6n PIR low-profile MPN and envelope in bench P-PIR1 | PASS | missing []; live withdrawn MPN [] |
| 163 | 6n PIR black-lens record and cost in parts §28 | PASS | missing [] |
| 164 | 6n PIR re-selection record, envelope, F6 and cost in parts §29 | PASS | missing [] |
| 165 | 6n PIR lens envelope (max Ø, apex) identical in contract, parts §29 and BOM | PASS | {'contract': ('11.0', '10.9'), 'parts §29': ('11.0', '10.9'), 'bom': ('11.0', '10.9')} |
| 166 | 6o F6 ±31 coordinates in contract F-table B3 | PASS | missing []; live old coordinate [] |
| 167 | 6o F6 ±31 coordinates in contract F-table B17 | PASS | missing []; live old coordinate [] |
| 168 | 6o F6 ±31 coordinates in contract §6 B3 | PASS | missing []; live old coordinate [] |
| 169 | 6o F6 ±31 coordinates in contract §6 B17 | PASS | missing []; live old coordinate [] |
| 170 | 6o F6 ±31 coordinates in contract §6 B18 | PASS | missing []; live old coordinate [] |
| 171 | 6o F6 ±31 coordinates in parts §30 PIR | PASS | missing []; live old coordinate [] |
| 172 | 6o F6 ±31 coordinates in parts §30 ALS | PASS | missing []; live old coordinate [] |
| 173 | 6o F6 ±31 coordinates in parts §30 window | PASS | missing []; live old coordinate [] |
| 174 | 6o F6 ±31 coordinates in parts §30 SW1 | PASS | missing []; live old coordinate [] |
| 175 | 6o F6 ±31 coordinates in parts §1 ALS row | PASS | missing []; live old coordinate [] |
| 176 | 6o F6 ±31 coordinates in parts §1 PIR row | PASS | missing []; live old coordinate [] |
| 177 | 6o PIR exposure tolerance table in parts §30.2 | PASS | missing [] |
| 178 | 6o PIR exposure options M / S (worst E within 1.0 … 3.0, arithmetic from the §30.2 table) in parts §30 | PASS | stated {'M': (1.85, 1.15, 2.85), 'S': (1.95, 1.2, 2.8)}; recomputed M (1.85, 1.15, 2.85), S (1.95, 1.2, 2.8) |
| 179 | 6o PIR exposure options M / S (worst E within 1.0 … 3.0, arithmetic from the §30.2 table) in contract §6 B17 | PASS | stated {'S': (1.95, 1.2, 2.8), 'M': (1.85, 1.15, 2.85)}; recomputed M (1.85, 1.15, 2.85), S (1.95, 1.2, 2.8) |
| 180 | 6o PIR exposure requirement in contract §6 B17 | PASS | missing [] |
| 181 | 6o PIR exposure requirement in parts §30 | PASS | missing [] |
| 182 | 6o PIR exposure requirement in bench P-PIR1 | PASS | missing [] |
| 183 | 6o PIR exposure requirement in bom U36 | PASS | missing [] |
| 184 | 6p option S sole operative baseline in contract §6 B17 | PASS | missing []; live choice text [] |
| 185 | 6p option S sole operative baseline in contract §12 handoff | PASS | missing []; live choice text [] |
| 186 | 6p option S sole operative baseline in parts §30.2 | PASS | missing []; live choice text [] |
| 187 | 6p option S sole operative baseline in parts §30.4 | PASS | missing []; live choice text [] |
| 188 | 6p option S sole operative baseline in bom U36 | PASS | missing []; live choice text [] |
| 189 | 6p option S sole operative baseline in bench P-PIR1 | PASS | missing []; live choice text [] |
| 190 | 6e PFB band / CH0 dead-band values in contract §11a | PASS | missing [] |
| 191 | 6e PFB band / CH0 dead-band values in contract HU12 | PASS | missing [] |
| 192 | 6e PFB band / CH0 dead-band values in power R20 | PASS | missing [] |
| 193 | 6e PFB band / CH0 dead-band values in bench P-PFB (h) | PASS | missing [] |
| 194 | 6e PFB band / CH0 dead-band values in parts §21 | PASS | missing [] |
| 195 | 6e PFB band / CH0 dead-band values in model round5.out.md | PASS | missing [] |
| 196 | 6f dead band = PFB band ± E_VAC (model arithmetic) | PASS | PFB band 8.37-9.78 V widened by E_VAC 0.53 V / dead band on the measured V_AC_pk: 7.84-10.31 V |
| 197 | 6c CH1 arithmetic V_LL band top + E_VBUS = CC_V_BUS_ABOVE_LL | PASS | CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V |
| 198 | 6d CH1 budget terms sum to the stated linear sum and E_VBUS | PASS | sum 229.4 mV over 12 terms vs 230 |
| 199 | 6q CR-1 CC_V_BUS_REARM single value, at or above the cr1 proven minimum, cr1 PASS | PASS | cr1 minimum 16.8610; stated ['16.90'] |
| 200 | 6q CR-1 DU8 restated on CH1 with the LL_SHED read-back | PASS | missing [] |
| 201 | 6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed | PASS | cr1 ('1', '340', '713', '0.0861'); missing [] |
| 202 | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | PASS | cr1 ('800', '816', '0.0986', '7.9') ('16', '1840', '0.2223', '5.6'); missing [] |
| 203 | 6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery | PASS | missing {} |
| 204 | 6q contract header v0.8m with CR-1 and CR-2 changelog | PASS |  |
| 205 | 6s CR-3 cr3_radar.out.md summary keys present | PASS | missing [] |
| 206 | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | PASS | out keys {'CR3-DARK-MW': '17.18', 'CR3-AWAKE-MW': '2.96', 'CR3-TAB-MW': '8.57', 'CR3-PEAK-W': '0.311', 'CR3-HOLDOFF-S': '1.24', 'CR3-ACFAIL-MJ': '7.18 / 19.90', 'CR3-LR-DB': '4.9', 'CR3-FB-DB': '27.1', 'CR3-FB-NOWALL-DB': '36.9', 'CR3-D1-MM': '7.90 (7.34-8.43)', 'CR3-DELTA': '+27.61 / +13.81 / +6.21 / +6.35', 'CR3-BASE': '1020.86 / 603.19 / 394.03 / 295.39', 'CR3-XFER-MS': '3.49', 'CR3-VMODE-V': '12.83', 'CR3-CBULK-MIN-UF': '73', 'CR3-HOLDOFF-MAX-S': '4.75', 'CR3-ACK-S': '5.00', 'CR3-VMODE-BENCH-V': '12.69', 'CR3-TRIG': 'PF 0.10 ms / 12.83 V; LOWPK 22.08 ms / 15.25 V; PFB 63.00 ms / 18.63 V', 'CR3-RECOVERY': 'low 10 ms, deadline 5.00 s, max 3 per rolling hour'}; doc missing [] |
| 207 | 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour | PASS | trig {'PF': ('0.10', '12.83'), 'LOWPK': ('22.08', '15.25'), 'PFB': ('63.00', '18.63')}; recovery low 10 ms, deadline 5.00 s, max 3 per rolling hour; doc missing [] |
| 208 | 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, REST + peak ≤ 1.232 W, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | PASS | recomputed L_R 4.9, no-wall 36.86, ACF 7.18/19.90 mJ, headroom 3.49 ms, V_MODE 12.83 V, C_min 73.5 uF, hold-off 1.237–4.750 s, ACK 5.000 s, bench V_MODE 12.69 V (headroom 2.83 ms at 220 uF), window 1.166 W, base_ok True; out {'CR3-DARK-MW': '17.18', 'CR3-AWAKE-MW': '2.96', 'CR3-TAB-MW': '8.57', 'CR3-PEAK-W': '0.311', 'CR3-HOLDOFF-S': '1.24', 'CR3-ACFAIL-MJ': '7.18 / 19.90', 'CR3-LR-DB': '4.9', 'CR3-FB-DB': '27.1', 'CR3-FB-NOWALL-DB': '36.9', 'CR3-D1-MM': '7.90 (7.34-8.43)', 'CR3-DELTA': '+27.61 / +13.81 / +6.21 / +6.35', 'CR3-BASE': '1020.86 / 603.19 / 394.03 / 295.39', 'CR3-XFER-MS': '3.49', 'CR3-VMODE-V': '12.83', 'CR3-CBULK-MIN-UF': '73', 'CR3-HOLDOFF-MAX-S': '4.75', 'CR3-ACK-S': '5.00', 'CR3-VMODE-BENCH-V': '12.69', 'CR3-TRIG': 'PF 0.10 ms / 12.83 V; LOWPK 22.08 ms / 15.25 V; PFB 63.00 ms / 18.63 V', 'CR3-RECOVERY': 'low 10 ms, deadline 5.00 s, max 3 per rolling hour'} |
| 209 | 6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ (no reuse of U100–U106, Y100, MISC20/21) | PASS | missing []; reused [] |
| 210 | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | PASS | missing []; superseded text (level enable, 50 ms ACK, brownout clear, PF-at-MODE) [] |
| 211 | 6s CR-3 radar-only scope (no PIR fallback), two-output rule, Stefan's clarification, L5 off, DU6 nominal 0 J, no front-only claim before P-RAD2 | PASS | missing []; live PIR fallback [] |
| 212 | 7 no live withdrawn values in contract | PASS |  |
| 213 | 7 no live withdrawn values in power | PASS |  |
| 214 | 7 no live withdrawn values in bench | PASS |  |
| 215 | 7 no live withdrawn values in buffer | PASS |  |
| 216 | 7 no live withdrawn values in parts §18.11 | PASS |  |
| 217 | 7 no live withdrawn values in parts §20 | PASS |  |
| 218 | 7 no live withdrawn values in parts §21 | PASS |  |
| 219 | 7 no live withdrawn values in parts §22 | PASS |  |
| 220 | 7 no live withdrawn values in parts §23 | PASS |  |
| 221 | 7 no live withdrawn values in parts §24 | PASS |  |
| 222 | 7 no live withdrawn values in parts §25 | PASS |  |
| 223 | 7 no live withdrawn values in parts §26 | PASS |  |
| 224 | 7 no live withdrawn values in parts §27 | PASS |  |
| 225 | 7 no live withdrawn values in parts §28 | PASS |  |
| 226 | 7 no live withdrawn values in parts §29 | PASS |  |
| 227 | 7 no live withdrawn values in parts §30 | PASS |  |
| 228 | 7 no live withdrawn values in bom | PASS |  |

**228 PASS, 0 FAIL.**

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
| BOM U36 back to long-distance EKMB1303112K | 6n PIR low-profile MPN and envelope in bom U36 | yes |
| contract PIR row names withdrawn EKMB1303112K live | 6n PIR low-profile MPN and envelope in contract §6 PIR row | yes |
| bench P-PIR1 runs the withdrawn long-distance lens | 6n PIR low-profile MPN and envelope in bench P-PIR1 | yes |
| parts §1 fallback back to EKMC1603112 | 6n PIR low-profile MPN and envelope in parts §1 PIR row | yes |
| parts §28 qty-10 cost left at $390.44 | 6n PIR black-lens record and cost in parts §28 | yes |
| parts §29 qty-10 cost left at $392.25 | 6n PIR re-selection record, envelope, F6 and cost in parts §29 | yes |
| BOM U36 apex 10.2 mm vs contract 10.9 mm | 6n PIR low-profile MPN and envelope in bom U36; 6n PIR lens envelope (max Ø, apex) identical in contract, parts §29 and BOM | yes |
| contract max lens Ø 20.7 | 6n PIR low-profile MPN and envelope in contract §6 PIR row; 6n PIR lens envelope (max Ø, apex) identical in contract, parts §29 and BOM | yes |
| contract §6 PIR centre back at (+30, −46.05) | 6n PIR low-profile MPN and envelope in contract §6 PIR row; 6o F6 ±31 coordinates in contract §6 B17 | yes |
| contract F-table B17 back at x +24 … +36 | 6o F6 ±31 coordinates in contract F-table B17 | yes |
| contract F-table ALS at x −32 | 6o F6 ±31 coordinates in contract F-table B3 | yes |
| contract ALS window centred on the pinhole x −32 | 6o F6 ±31 coordinates in contract §6 B18 | yes |
| parts §30 PIR tab x +24 … +36 | 6o F6 ±31 coordinates in parts §30 PIR | yes |
| contract option S worst E 0.95 mm | 6o PIR exposure options M / S (worst E within 1.0 … 3.0, arithmetic from the §30.2 table) in contract §6 B17 | yes |
| parts §30.2 mechanical tolerance ±0.2 (results not recomputed) | 6o PIR exposure tolerance table in parts §30.2 | yes |
| bench P-PIR1 exposure pass at 0.5 mm | 6o PIR exposure requirement in bench P-PIR1 | yes |
| contract B17 operative baseline flipped to option M | 6p option S sole operative baseline in contract §6 B17 | yes |
| BOM U36 spacer back to optional (option S adds) | 6p option S sole operative baseline in bom U36 | yes |
| CR-1 re-arm level 16.85 V in contract and parts DU8 (below the cr1 minimum) | 6q CR-1 CC_V_BUS_REARM single value, at or above the cr1 proven minimum, cr1 PASS; 6q CR-1 DU8 restated on CH1 with the LL_SHED read-back | yes |
| CR-1 backlight deadline extended by restarts (both copies) | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 stalled-qualification bench case dropped | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 stale read-back treated as clear (both copies) | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 missed-poll bench cases dropped | 6r CR-1 fail-dark status + deadline T_BL_MAX = 800 ms (not extended by restarts), worst 816 ms / 0.0986 J, hang 0.2223 J (cr1), stalled and missed-poll cases in P-QB4 | yes |
| CR-1 retry cap removed from DU8 (both copies) | 6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed | yes |
| CR-1 DU6 17 sheds unscoped (both copies) | 6q CR-1 retry path: 373 ms / 17 scoped to clean recovery, N_R = 1 retry bound 713 ms (cr1), persistent shed | yes |
| CR-1 LL_SHED read-back dropped from DU8 (both copies) | 6q CR-1 DU8 restated on CH1 with the LL_SHED read-back | yes |
| CR-3 doc DARK power 15.18 mW (out says 17.18) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 radar enable on GPIO57 | 6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ (no reuse of U100–U106, Y100, MISC20/21) | yes |
| CR-3 PIR fallback reinstated | 6s CR-3 radar-only scope (no PIR fallback), two-output rule, Stefan's clarification, L5 off, DU6 nominal 0 J, no front-only claim before P-RAD2 | yes |
| CR-3 out radome loss back to 1.0 dB (not the worst-phase 4.9) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, REST + peak ≤ 1.232 W, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 A121 reuses U100 (UI charger inhibit) | 6s CR-3 GPIO56 → RADAR_EN, 165 bit 7 → RADAR_WAKE, spare GPIO 0, companion 0x52, new ref-des U110+ (no reuse of U100–U106, Y100, MISC20/21) | yes |
| CR-3 P-RAD2 no-wall limit dropped | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 regulatory gate only before sale | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 A121 left at y −46.05 | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out hold-off 0.84 s (under the 1 s first second) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, REST + peak ≤ 1.232 W, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 doc ACS-stuck AC-fail path without the 1 ms tail | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 enable back to a level gate on BRANCH_ON (no latch) | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 P-QB4 stuck-high case loses the no-further-shed criterion | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out transfer headroom 0.49 ms (below the 1.0 ms requirement) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, REST + peak ≤ 1.232 W, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-3 doc C_bulk minimum 37 uF | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md | yes |
| CR-3 Q-R9 still open on the 103.6 mJ allowance | 6s CR-3 hardware hold-off, enable latch cleared by BRANCH_ON (no re-arm on DU8 clear), WAKE latch, A121 rotation and centre, W1F ruling, H-RAD-REG before any RF operation, firmware drop not credited, live P-PIR1 and D fallback in the touch list, F-RAD vs P-RAD, QB4-R2/R3 stuck-high cases, BUF5-R1…R4, Q-R9 closed | yes |
| CR-3 out ACK deadline 0.80 s (inside the max hold-off) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 per-trigger transfer limits (PF / LOWPK / PFB) and the bounded radar recovery in the doc equal cr3_radar.out.md (CR3-TRIG, CR3-RECOVERY); PF row = CR3-VMODE-V; recovery low ≥ 10 ms, ≤ 3 per hour; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, REST + peak ≤ 1.232 W, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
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
| CR-3 out bench V_bus at MODE 12.97 V (the PF trip) | 6s CR-3 doc power, tab, peak, hold-off, AC-fail, L_R, front/back (wall and no wall), d1 and cost values equal cr3_radar.out.md; 6s CR-3 recomputed: worst-phase slab L_R (t 1.43–1.53, εr 2.7–3.0, tanδ ≤ 0.03, 57–64 GHz), F/B = 40 log10(1.5/0.4) + L_R + 3 + 6 (− 9.8 wall), AC fail 88 mA × 3.533 V × 23.08 / 64 ms, Q-R9 transfer headroom at the latest PF (4.857 W, 264 µF, 6.0 V floor) ≥ 1.0 ms and C_bulk min, TPS3808 hold-off ≥ 1 s, REST + peak ≤ 1.232 W, tab ≤ 10 mW, AWAKE ≤ 5.2 mW, cost baseline = frozen totals, ACK deadline = max hold-off + 0.20 s companion + 0.05 s poll, bench V_bus at MODE = 220 µF model − 0.10 V (< PF trip, headroom ≥ 1 ms) | yes |
| CR-2 HU13 (e) without hardware LL_SHED (both copies) | 6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery | yes |
| CR-2 HU5 reverted to valid while Q_CELL stays open (both copies) | 6q CR-2 HU5 validity, HU13 (e) LL_SHED → XC_BLOCKED_INH, HU14 recovery; 7 no live withdrawn values in contract; 7 no live withdrawn values in parts §20 | yes |
| bench P-PIR1 lets mechanical pick M or S | 6p option S sole operative baseline in bench P-PIR1 | yes |

**Negative controls: all caught.**
