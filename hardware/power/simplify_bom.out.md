# simplify_bom.py output (issue #17)

| Block | Placed parts | Parts $ qty 10 | Parts $ qty 100 |
|---|---|---|---|
| plate | 8 | 17.16 | 15.46 |
| front end | 6 | 4.62 | 3.52 |
| buck | 15 | 2.99 | 2.28 |
| watchdog | 4 | 0.93 | 0.73 |
| interlock | 7 | 0.25 | 0.21 |
| outputs | 30 | 20.94 | 18.21 |
| sense | 19 | 0.55 | 0.35 |
| sensors | 7 | 5.58 | 5.14 |
| backlight | 6 | 0.66 | 0.49 |
| mcu | 25 | 60.70 | 59.49 |
| radar | 25 | 18.95 | 15.60 |
| misc | 8 | 0.16 | 0.12 |
| **placed total** | **160** | **133.49** | **121.60** |
| fuse clips (separate) | 2 | 0.40 | 0.30 |
| non-placed (absorber) | 1 | 2.00 | 1.00 |
| **unit parts cost incl. clips and absorber** | | **135.89** | **122.90** |
| DNP | 0 | | |

Options not fitted by default: TCA6416ARTWR + 3 passives - only if S31 pins run short (+4 parts); ADS7038 8-ch 12-bit ADC (orderable code at schematic) + 2 passives - only if S31 ADC channels run short (+3 parts)

## Reconciliation to the 553-part baseline

| Proposed block | Today parts (from baseline rows) | Proposed parts | Delta |
|---|---|---|---|
| plate | 8 | 8 | +0 |
| front end | 39 | 6 | -33 |
| buck | 10 | 15 | +5 |
| watchdog | 13 | 4 | -9 |
| interlock | 81 | 7 | -74 |
| outputs | 30 | 30 | +0 |
| sense | 52 | 19 | -33 |
| sensors | 7 | 7 | +0 |
| backlight | 6 | 6 | +0 |
| mcu | 25 | 25 | +0 |
| radar | 26 | 25 | -1 |
| misc | 0 | 8 | +8 |
| removed | 256 | 0 | -256 |
| **total** | **553** | **160** | **-393** |

Baseline rows sum to 553; rev 11f total is 553 [C]; reconciled. The #9 LIC store is not built and is not subtracted.

Parts cost: baseline $301.77 / $243.63 -> proposed $135.89 / $122.90 (qty 10 / qty 100); delta $-165.88 / $-120.73.
