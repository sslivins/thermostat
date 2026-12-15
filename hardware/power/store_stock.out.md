# store_stock.out.md: LCSC / JLC snapshot, 2026-12-14 20:53 Pacific (2026-12-15 04:53 UTC)

Listings, not quotes. LCSC = LCSC warehouse (product page stockNumber); JLC = JLCPCB assembly stock (parts API). Prices in USD, first tiers.

| LCSC | MPN | Role | LCSC stock | JLC stock | LCSC price (qty: USD) | Fit note |
|---|---|---|---|---|---|---|
| C3682295 | S-82A1ABT-I6T1U | integrated protector (cand. 1) | 0 | 0 | 1: 0.378, 200: 0.146, 500: 0.141 | VCU 3.715-3.777 / VDL 2.340-2.455: fits; no stock |
| C22375648 | HY2112-HB | integrated protector (cand. 2) | 0 | 0 | 1: 10.383, 10: 8.968, 30: 8.106 | VCU 3.625-3.675 / VDL 2.45-2.55: fits OV; VDL truncates reserve; no stock |
| C2876297 | BQ29706DSER | integrated protector (cand. 3) | 5102 | 5102 | 1: 0.521, 10: 0.430, 30: 0.385 | OVP 3.85 V > 3.80 V rated: fails |
| C168763 | HY2112-AB | LFP protector (ref.) | 4185 | 4188 | 5: 0.128, 50: 0.100, 150: 0.087 | VDL 2.05-2.15 V < 2.20 V: fails |
| C168764 | HY2112-CB | LFP protector (ref.) | 15505 | 17534 | 5: 0.131, 50: 0.104, 150: 0.091 | VDL 2.05-2.15 V < 2.20 V: fails |
| C47326420 | HT2122ARTZ | LFP protector (ref.) | 405 | 406 | 5: 0.188, 50: 0.147, 150: 0.129 | OV 3.65 / UV 2.0 V < 2.20 V: fails |
| C33002 | TPS3700DDCR | layer A window (selected) | 10485 | 10483 | 1: 1.526, 10: 1.279, 30: 1.143 | resistor-set; VIT+ 396-404 mV; fits by design |
| C2868382 | TLV6700DDCR | layer B window (selected) | 819 | 819 | 1: 1.949, 10: 1.753, 30: 1.632 | resistor-set; VIT+ 396-404 mV; fits by design |
| C21426 | AO8810 | FET pair A and B (selected) | 11290 | 11290 | 5: 0.273, 50: 0.214, 150: 0.189 | 20 V common-drain dual N, 20 mOhm @ 4.5 V |
| C2830320 | FS8205A | FET pair alternate | 127780 | 127774 | 10: 0.050, 100: 0.038, 300: 0.032 | 20 V common-drain dual N |
| C96676 | DMG1013T-7 | CHG level shift P-FET | 314700 | 319743 | 10: 0.069, 100: 0.056, 300: 0.050 | VGS(th) -0.5..-1.0 V |
| C20512 | DMG1012T-7 | CHG level shift N / Q_CE / interlock | 32710 | 41501 | 10: 0.074, 100: 0.059, 300: 0.052 | VGS(th) 0.5..1.0 V |
| C2942216 | BQ25173DSGR | charger (kept) | 55 | 118 | 1: 7.943, 10: 6.876, 30: 6.225 | CV <= 3.411 V by FB; OCP 0.9-1.1 A latched |
| C7587833 | TPS22950CDDCR | discharge port (kept) | 4623 | 4824 | 1: 0.721, 10: 0.579, 30: 0.508 |  |
| C2845237 | TPS63802DLAR | store converter (kept) | 30350 | 30683 | 1: 0.969, 10: 0.818, 30: 0.711 |  |
| C2867856 | TLV7042DDFR | NTC window (kept) | 0 | 0 | 1: 0.869, 10: 0.849, 30: 0.838 |  |
| C255493 | RS8907XF | NTC window, LCSC-stocked alternate [U] | 510 | 512 | 5: 0.282, 50: 0.200, 150: 0.164 | not datasheet-checked |
| C209896 | B57861S0103F040 | NTC (kept) | 10532 | 10532 | 1: 0.484, 10: 0.375, 30: 0.329 |  |
| C37593 | ADS1115IDGSR | readback ADC (kept) | 58504 | 59293 | 1: 1.195, 10: 1.048, 30: 0.911 |  |
| C47546 | BAT54S,215 | permit pump | 454440 | 456985 | 20: 0.018, 200: 0.014, 600: 0.012 |  |
| C37704 | BAT54C,215 | WDO clamp | 331450 | 376776 | 50: 0.014, 500: 0.011, 3000: 0.009 |  |
| C3166327 | 3403.0168.11 | F1 pack fuse (selected) | 0 | 0 | 1: 1.012, 200: 0.392, 500: 0.377 | 1.6 A T, 200 A @ 63 V |
| C2692009 | S6125-H-1.6A | F1 LCSC-stocked alternate [U] | 1000 | 1004 | 5: 0.160, 50: 0.129, 150: 0.113 | 50 A @ 125 V; I2t not checked |
| C22396318 | SETfuse B0 | TCO1/TCO2 (selected) | 625 | 625 | 5: 0.073, 50: 0.072, 200: 0.070 | opens 73 +-2 C, Th 53 C, 3 A |
| C3032532 | SETfuse B18 | TCO alternate | 2415 | 2415 | 5: 0.133, 50: 0.104, 200: 0.089 | opens 81 +-2 C: above the 70 C cell rating |
