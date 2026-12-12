# consistency.py output (Gate 2a delta rounds 5-6)

Coverage (honest): exact-copy checks for the Gate 2b register and the DU/HU tables; per-ID semantic number+unit checks between the contract row, the parts copy and the tagged bench clause (curated required values plus a bench-subset-of-contract rule with a named allow-list); the DU3 legal set parsed and compared; envelope (round-6 O18 closed form, H-RS-ST) and CH1 numbers matched in the contract, power delta, bench, parts §21/§22 and the model outputs; CH1 arithmetic; withdrawn values as live text. **Not covered:** prose outside these rows and sections, values written in words, whether any number is physically right (that is the model and the review), and documents not listed in F. A PASS is not an engineering review.

| # | Check | Result | Detail |
|---|---|---|---|
| 1 | 1a register keys equal (contract §12a vs parts §18.11) | PASS | 24 rows |
| 2 | 1b register rows byte-identical | PASS | differing: [] |
| 3 | 1c register contains H-RS | PASS |  |
| 4 | 1c register contains H-RS-ST | PASS |  |
| 5 | 1c register contains H-L5a | PASS |  |
| 6 | 1c register contains H-L5b | PASS |  |
| 7 | 1c register contains H-L5c | PASS |  |
| 8 | 1c register contains H-PFBIO | PASS |  |
| 9 | 1c register contains O16 | PASS |  |
| 10 | 1c register contains O17 | PASS |  |
| 11 | 1c register contains O19 | PASS |  |
| 12 | 1c register contains O21 | PASS |  |
| 13 | 1c register contains O22 | PASS |  |
| 14 | 2a DU IDs unique and complete (contract) | PASS | ids ['DU1', 'DU2', 'DU3', 'DU4', 'DU5', 'DU6', 'DU7', 'DU8', 'DU9', 'DU10'] |
| 15 | 2b DU rows identical (contract vs parts) | PASS | contract 10, parts 10 |
| 16 | 2a HU IDs unique and complete (contract) | PASS | ids ['HU1', 'HU2', 'HU3', 'HU4', 'HU5', 'HU6', 'HU7', 'HU8', 'HU9', 'HU10', 'HU11', 'HU12', 'HU13', 'HU14'] |
| 17 | 2b HU rows identical (contract vs parts) | PASS | contract 14, parts 14 |
| 18 | 3 P-QB4 has a tagged clause for DU1 | PASS |  |
| 19 | 3 P-QB4 has a tagged clause for DU2 | PASS |  |
| 20 | 3 P-QB4 has a tagged clause for DU3 | PASS |  |
| 21 | 3 P-QB4 has a tagged clause for DU4 | PASS |  |
| 22 | 3 P-QB4 has a tagged clause for DU5 | PASS |  |
| 23 | 3 P-QB4 has a tagged clause for DU6 | PASS |  |
| 24 | 3 P-QB4 has a tagged clause for DU7 | PASS |  |
| 25 | 3 P-QB4 has a tagged clause for DU8 | PASS |  |
| 26 | 3 P-QB4 has a tagged clause for DU9 | PASS |  |
| 27 | 3 P-QB4 has a tagged clause for DU10 | PASS |  |
| 28 | 3 P-VCELL2 has a tagged clause for HU1 | PASS |  |
| 29 | 3 P-VCELL2 has a tagged clause for HU2 | PASS |  |
| 30 | 3 P-VCELL2 has a tagged clause for HU3 | PASS |  |
| 31 | 3 P-VCELL2 has a tagged clause for HU4 | PASS |  |
| 32 | 3 P-VCELL2 has a tagged clause for HU5 | PASS |  |
| 33 | 3 P-VCELL2 has a tagged clause for HU6 | PASS |  |
| 34 | 3 P-VCELL2 has a tagged clause for HU7 | PASS |  |
| 35 | 3 P-VCELL2 has a tagged clause for HU8 | PASS |  |
| 36 | 3 P-VCELL2 has a tagged clause for HU9 | PASS |  |
| 37 | 3 P-VCELL2 has a tagged clause for HU10 | PASS |  |
| 38 | 3 P-VCELL2 has a tagged clause for HU11 | PASS |  |
| 39 | 3 P-VCELL2 has a tagged clause for HU12 | PASS |  |
| 40 | 3 P-VCELL2 has a tagged clause for HU13 | PASS |  |
| 41 | 3 P-VCELL2 has a tagged clause for HU14 | PASS |  |
| 42 | 3 P-QB4 DU1 tagged in both the procedure and the pass cell | PASS |  |
| 43 | 3 P-QB4 DU2 tagged in both the procedure and the pass cell | PASS |  |
| 44 | 3 P-QB4 DU3 tagged in both the procedure and the pass cell | PASS |  |
| 45 | 3 P-QB4 DU4 tagged in both the procedure and the pass cell | PASS |  |
| 46 | 3 P-QB4 DU5 tagged in both the procedure and the pass cell | PASS |  |
| 47 | 3 P-QB4 DU6 tagged in both the procedure and the pass cell | PASS |  |
| 48 | 3 P-QB4 DU7 tagged in both the procedure and the pass cell | PASS |  |
| 49 | 3 P-QB4 DU8 tagged in both the procedure and the pass cell | PASS |  |
| 50 | 3 P-QB4 DU9 tagged in both the procedure and the pass cell | PASS |  |
| 51 | 3 P-QB4 DU10 tagged in both the procedure and the pass cell | PASS |  |
| 52 | 3 P-VCELL2 HU1 tagged in both the procedure and the pass cell | PASS |  |
| 53 | 3 P-VCELL2 HU2 tagged in both the procedure and the pass cell | PASS |  |
| 54 | 3 P-VCELL2 HU3 tagged in both the procedure and the pass cell | PASS |  |
| 55 | 3 P-VCELL2 HU4 tagged in both the procedure and the pass cell | PASS |  |
| 56 | 3 P-VCELL2 HU5 tagged in both the procedure and the pass cell | PASS |  |
| 57 | 3 P-VCELL2 HU6 tagged in both the procedure and the pass cell | PASS |  |
| 58 | 3 P-VCELL2 HU7 tagged in both the procedure and the pass cell | PASS |  |
| 59 | 3 P-VCELL2 HU8 tagged in both the procedure and the pass cell | PASS |  |
| 60 | 3 P-VCELL2 HU9 tagged in both the procedure and the pass cell | PASS |  |
| 61 | 3 P-VCELL2 HU10 tagged in both the procedure and the pass cell | PASS |  |
| 62 | 3 P-VCELL2 HU13 tagged in both the procedure and the pass cell | PASS |  |
| 63 | 3 P-VCELL2 HU14 tagged in both the procedure and the pass cell | PASS |  |
| 64 | 3 P-PFB (f) carries HU12 | PASS |  |
| 65 | 4a DU1 required values in contract, parts and bench | PASS | ['1.06 V', '45 cd/m²', '90 %'] |
| 66 | 4b DU1 bench values all stated in the contract row | PASS | bench-only [] |
| 67 | 4a DU2 required values in contract, parts and bench | PASS | [] |
| 68 | 4b DU2 bench values all stated in the contract row | PASS | bench-only [] |
| 69 | 4a DU3 required values in contract, parts and bench | PASS | ['10 ms', '2.70 V', '200 ms', '5 ms', '50 ms', '6 ms', '95 ms'] |
| 70 | 4b DU3 bench values all stated in the contract row | PASS | bench-only [] |
| 71 | 4a DU4 required values in contract, parts and bench | PASS | ['340 mA'] |
| 72 | 4b DU4 bench values all stated in the contract row | PASS | bench-only [] |
| 73 | 4a DU5 required values in contract, parts and bench | PASS | ['100 ms', '110 ms', '150 ms', '2.929 V', '20 ms'] |
| 74 | 4c DU5 phrase '≤ 110 ms' in contract, parts and bench | PASS | missing in [] |
| 75 | 4c DU5 phrase '≤ 150 ms' in contract, parts and bench | PASS | missing in [] |
| 76 | 4b DU5 bench values all stated in the contract row | PASS | bench-only [] |
| 77 | 4a DU6 required values in contract, parts and bench | PASS | ['1.02 V'] |
| 78 | 4b DU6 bench values all stated in the contract row | PASS | bench-only [] |
| 79 | 4a DU7 required values in contract, parts and bench | PASS | [] |
| 80 | 4b DU7 bench values all stated in the contract row | PASS | bench-only [] |
| 81 | 4a DU8 required values in contract, parts and bench | PASS | ['1 ms', '2.70 V', '2.798 V'] |
| 82 | 4c DU8 phrase '≤ 1 ms' in contract, parts and bench | PASS | missing in [] |
| 83 | 4b DU8 bench values all stated in the contract row | PASS | bench-only [] |
| 84 | 4a DU9 required values in contract, parts and bench | PASS | ['400 ms', '5 ms'] |
| 85 | 4b DU9 bench values all stated in the contract row | PASS | bench-only [] |
| 86 | 4a DU10 required values in contract, parts and bench | PASS | [] |
| 87 | 4b DU10 bench values all stated in the contract row | PASS | bench-only [] |
| 88 | 4a HU1 required values in contract, parts and bench | PASS | [] |
| 89 | 4b HU1 bench values all stated in the contract row | PASS | bench-only [] |
| 90 | 4a HU2 required values in contract, parts and bench | PASS | ['100 ms'] |
| 91 | 4b HU2 bench values all stated in the contract row | PASS | bench-only [] |
| 92 | 4a HU3 required values in contract, parts and bench | PASS | ['400 ms'] |
| 93 | 4b HU3 bench values all stated in the contract row | PASS | bench-only [] |
| 94 | 4a HU4 required values in contract, parts and bench | PASS | [] |
| 95 | 4b HU4 bench values all stated in the contract row | PASS | bench-only [] |
| 96 | 4a HU5 required values in contract, parts and bench | PASS | ['1 ms', '100 ms', '60 mV', '600 s'] |
| 97 | 4b HU5 bench values all stated in the contract row | PASS | bench-only [] |
| 98 | 4a HU6 required values in contract, parts and bench | PASS | ['10 s'] |
| 99 | 4b HU6 bench values all stated in the contract row | PASS | bench-only [] |
| 100 | 4a HU7 required values in contract, parts and bench | PASS | ['1.60 s'] |
| 101 | 4c HU7 phrase '1.30–1.60 s' in contract, parts and bench | PASS | missing in [] |
| 102 | 4b HU7 bench values all stated in the contract row | PASS | bench-only [] |
| 103 | 4a HU8 required values in contract, parts and bench | PASS | ['10 s'] |
| 104 | 4b HU8 bench values all stated in the contract row | PASS | bench-only [] |
| 105 | 4a HU9 required values in contract, parts and bench | PASS | [] |
| 106 | 4b HU9 bench values all stated in the contract row | PASS | bench-only [] |
| 107 | 4a HU10 required values in contract, parts and bench | PASS | ['10 s'] |
| 108 | 4b HU10 bench values all stated in the contract row | PASS | bench-only [] |
| 109 | 4a HU11 required values in contract, parts and bench | PASS | ['1 s', '10 s', '17.0 V', '17.4 V'] |
| 110 | 4b HU11 bench values all stated in the contract row | PASS | bench-only [] |
| 111 | 4a HU12 required values in contract, parts and bench | PASS | ['0.53 V', '10.31 V', '100 ms', '1666 ms', '63 ms'] |
| 112 | 4b HU12 bench values all stated in the contract row | PASS | bench-only [] |
| 113 | 4a HU13 required values in contract, parts and bench | PASS | ['10 s', '60 mV'] |
| 114 | 4c HU13 phrase 'origin + 10 s' in contract, parts and bench | PASS | missing in [] |
| 115 | 4b HU13 bench values all stated in the contract row | PASS | bench-only [] |
| 116 | 4a HU14 required values in contract, parts and bench | PASS | ['10 s', '2.3 s'] |
| 117 | 4b HU14 bench values all stated in the contract row | PASS | bench-only [] |
| 118 | 5a DU3 legal set: bench == contract | PASS | contract ['1 × 5', '1 × 6', '2 × 5', '4 + 6', '6 + 4'], bench ['1 × 5', '1 × 6', '2 × 5', '4 + 6', '6 + 4'] |
| 119 | 5b 2 × 6 not in the legal set | PASS |  |
| 120 | 5c every 2 × 6 mention is marked stress / not legal | PASS |  |
| 121 | 6a envelope values in contract §11 fault row | PASS | missing [] |
| 122 | 6a envelope values in power R13 | PASS | missing [] |
| 123 | 6a envelope values in parts §21 + §22 | PASS | missing [] |
| 124 | 6a envelope values in model round6.out.md | PASS | missing [] |
| 125 | 6a envelope values in bench P-FUSE | PASS | missing [] |
| 126 | 6a envelope values in bench P-RS | PASS | missing [] |
| 127 | 6a envelope values in model round5.out.md | PASS | missing [] |
| 128 | 6b CH1 values in contract §11a | PASS | missing [] |
| 129 | 6b CH1 values in power R19 | PASS | missing [] |
| 130 | 6b CH1 values in bench P-CHGINH | PASS | missing [] |
| 131 | 6b CH1 values in parts §21 | PASS | missing [] |
| 132 | 6e PFB band / CH0 dead-band values in contract §11a | PASS | missing [] |
| 133 | 6e PFB band / CH0 dead-band values in contract HU12 | PASS | missing [] |
| 134 | 6e PFB band / CH0 dead-band values in power R20 | PASS | missing [] |
| 135 | 6e PFB band / CH0 dead-band values in bench P-PFB (h) | PASS | missing [] |
| 136 | 6e PFB band / CH0 dead-band values in parts §21 | PASS | missing [] |
| 137 | 6e PFB band / CH0 dead-band values in model round5.out.md | PASS | missing [] |
| 138 | 6f dead band = PFB band ± E_VAC (model arithmetic) | PASS | PFB band 8.37-9.78 V widened by E_VAC 0.53 V / dead band on the measured V_AC_pk: 7.84-10.31 V |
| 139 | 6c CH1 arithmetic V_LL band top + E_VBUS = CC_V_BUS_ABOVE_LL | PASS | CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V |
| 140 | 6d CH1 budget terms sum to the stated linear sum and E_VBUS | PASS | sum 229.4 mV over 12 terms vs 230 |
| 141 | 7 no live withdrawn values in contract | PASS |  |
| 142 | 7 no live withdrawn values in power | PASS |  |
| 143 | 7 no live withdrawn values in bench | PASS |  |
| 144 | 7 no live withdrawn values in buffer | PASS |  |
| 145 | 7 no live withdrawn values in parts §18.11 | PASS |  |
| 146 | 7 no live withdrawn values in parts §20 | PASS |  |
| 147 | 7 no live withdrawn values in parts §21 | PASS |  |
| 148 | 7 no live withdrawn values in parts §22 | PASS |  |
| 149 | 7 no live withdrawn values in bom | PASS |  |

**149 PASS, 0 FAIL.**

## Negative controls (planted contradictions; each must FAIL)

| Control | Checks failing | Caught |
|---|---|---|
| DU3-style: bench runs 2 × 6 ms as legal | 5a DU3 legal set: bench == contract; 5b 2 × 6 not in the legal set | yes |
| bench DU8 gap 3 ms vs contract 1 ms | 4a DU8 required values in contract, parts and bench; 4c DU8 phrase '≤ 1 ms' in contract, parts and bench | yes |
| bench DU5 service bound 150 ms | 4a DU5 required values in contract, parts and bench; 4c DU5 phrase '≤ 110 ms' in contract, parts and bench; 4b DU5 bench values all stated in the contract row | yes |
| DU7 tag removed from bench | 3 P-QB4 DU7 tagged in both the procedure and the pass cell; 4b DU6 bench values all stated in the contract row | yes |
| duplicate HU3 row in the contract | 2a HU IDs unique and complete (contract); 2b HU rows identical (contract vs parts) | yes |
| DU10 present but DU1 missing | 2a DU IDs unique and complete (contract); 2b DU rows identical (contract vs parts); 4a DU1 required values in contract, parts and bench | yes |
| contract HU13 deadline 20 s | 2b HU rows identical (contract vs parts) | yes |
| live 45.7 J in contract §11 | 6a envelope values in contract §11 fault row | yes |
| CH1 16.72 V in contract §11a | 6c CH1 arithmetic V_LL band top + E_VBUS = CC_V_BUS_ABOVE_LL; 7 no live withdrawn values in contract | yes |
| HU12 dead band 8.37–9.78 V without E_VAC | 2b HU rows identical (contract vs parts); 6e PFB band / CH0 dead-band values in contract HU12 | yes |
| HU13 deadline 20 s in contract and parts (bench left at 10 s) | 4c HU13 phrase 'origin + 10 s' in contract, parts and bench | yes |
| parts register copy drifts | 1b register rows byte-identical | yes |
| HU12 resume 2666 ms in contract | 2b HU rows identical (contract vs parts) | yes |
| bench DU5 timeout 200 ms | 4b DU5 bench values all stated in the contract row | yes |
| power R13 PL1 118 °C | 6a envelope values in power R13 | yes |
| live τ_T ≤ 20 s in the contract fault row | 6a envelope values in contract §11 fault row | yes |

**Negative controls: all caught.**
