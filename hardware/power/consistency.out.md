# consistency.py output (Gate 2a delta round 4, finding 6)

String/key checks only; a PASS is not an engineering review.

| # | Check | Result | Detail |
|---|---|---|---|
| 1 | 1a register keys equal (contract §12a vs parts §18.11) | PASS | 23 rows; only-contract=[] only-parts=[] |
| 2 | 1b register rows byte-identical | PASS | differing rows: [] |
| 3 | 1c register contains H-RS | PASS |  |
| 4 | 1c register contains H-L5a | PASS |  |
| 5 | 1c register contains H-L5b | PASS |  |
| 6 | 1c register contains H-L5c | PASS |  |
| 7 | 1c register contains H-PFBIO | PASS |  |
| 8 | 1c register contains O16 | PASS |  |
| 9 | 1c register contains O17 | PASS |  |
| 10 | 1c register contains O19 | PASS |  |
| 11 | 1c register contains O21 | PASS |  |
| 12 | 1c register contains O22 | PASS |  |
| 13 | 2 DU rows identical (contract vs parts) | PASS | contract 10 rows, parts 10 rows, ids ['DU1', 'DU2', 'DU3', 'DU4', 'DU5', 'DU6', 'DU7', 'DU8', 'DU9', 'DU10'] |
| 14 | 2 HU rows identical (contract vs parts) | PASS | contract 12 rows, parts 12 rows, ids ['HU1', 'HU2', 'HU3', 'HU4', 'HU5', 'HU6', 'HU7', 'HU8', 'HU9', 'HU10', 'HU11', 'HU12'] |
| 15 | 3a P-QB4 cites DU1–DU10 and the DU cases | PASS |  |
| 16 | 3b P-VCELL2 cites HU1–HU12 and the HU cases | PASS |  |
| 17 | 3c contract §11 points to §11b and §11c | PASS |  |
| 18 | 3d power delta points to DU and HU tables | PASS |  |
| 19 | 3e energy-buffer points to DU1–DU10 and HU1–HU12 | PASS |  |
| 20 | 3f P-PFB (f) tests HU12 (PFB_OK MCU read) | PASS |  |
| 21 | 4 key values present in contract | PASS | missing [] |
| 22 | 4 key values present in power | PASS | missing [] |
| 23 | 4 key values present in bench | PASS | missing [] |
| 24 | 4 key values present in parts20 | PASS | missing [] |
| 25 | 4 key values present in bom | PASS | missing [] |
| 26 | 5 no live stale strings in contract | PASS |  |
| 27 | 5 no live stale strings in power | PASS |  |
| 28 | 5 no live stale strings in bench | PASS |  |
| 29 | 5 no live stale strings in buffer | PASS |  |
| 30 | 5 no live stale strings in bom | PASS |  |
| 31 | 5 no live stale strings in parts §18.11 | PASS |  |
| 32 | 5 no live stale strings in parts §20 | PASS |  |

**32 PASS, 0 FAIL.**
