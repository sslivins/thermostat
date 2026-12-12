# PIR low-profile re-selection evidence (2026-12-12, hw-electronics)

Transcribed by hand from pages read on 2026-12-12. Findchips pages were fetched with curl and
their result rows were stripped to text. Panasonic pages were read with a web fetch, because
curl from this laptop and from builder.mi times out against industrial.panasonic.com.

## Panasonic model pages

| MPN | URL | Series / type | Standby | Output | Range | Lens | 2D drawing |
|---|---|---|---|---|---|---|---|
| EKMB1207112 | https://industrial.panasonic.com/ww/products/pt/papirs/models/EKMB1207112 | WL, Low Profile Type, standard sensitivity | 2 µA | Digital | 5 m | Black | ast-ind-250542 (DXF), ast-ind-250527 (PDF) |
| EKMB1107112 | https://industrial.panasonic.com/ww/products/pt/papirs/models/EKMB1107112 | WL, Low Profile Type, standard sensitivity | 1 µA | Digital | 5 m | Black | ast-ind-250542 (DXF), ast-ind-250527 (PDF) |

- Datasheets: `bltn_eng_ekmb129111_ast-ind-247388.pdf` (EKMB12xx) and
  `bltn_eng_ekmb119111_ast-ind-247377.pdf` (EKMB11xx). Both fetches returned an encrypted,
  mangled binary, so neither was read.
- The models list (454 models) also shows the flat square type (EKMB1110112 / EKMB1210112,
  5 m) and the ultra slight motion type (EKMB1109112, 6 m).

## DXF dimension text (`https://industrial.panasonic.com/cdbs/www-data/dxf/EWA0000/ast-ind-250542.dxf`)

Read from the MTEXT entities in the dimension blocks. Side view, with the seat line at
drawing y = 211.96 and the centre at x = 143.06.

| Block | Text | Measured between | Reading |
|---|---|---|---|
| _D_4 | 10.9 | y 211.96 → 222.88, at centre x | apex height above the seat |
| _D_6 | 9.9 | y 211.96 → 221.84, edge x 147.56 | height of the Ø 9.0 lens edge |
| _D_10 | 5.8 | y 211.96 → 217.76, edge x 148.28 | shoulder height |
| _D_8 | 5.5 | y 211.96 → 206.49 | lead length below the seat |
| _D_5 | Ø 11 | x 137.55 … 148.58, at the seat | maximum diameter |
| _D_11 | Ø 10.4 | x 137.85 … 148.28, at 5.8 mm | shoulder diameter |
| _D_12 | Ø 9.3 | x 138.42 … 147.71, at 5.8 mm | lens base diameter |
| _D_7 | Ø 9 | x 138.57 … 147.56, at 9.9 mm | lens diameter at its top edge |
| _D_9 | Ø 0.45 | — | lead diameter |
| _D_3 | 3-Ø 0.65 +0.1/0 | — | PCB holes |
| _D, _D_15 | P.C.D. Ø 5.08 ± 0.1 / ± 0.2 | — | pin circle |
| SW_NOTE | Vdd, OUT, GND | — | pin names (positions not resolved) |

## Findchips (https://www.findchips.com/search/<MPN>)

| MPN | Distributor | Stock | Price |
|---|---|---|---|
| EKMB1207112 | Newark (77AK9852, CAD) | 38 | CAD 30.11 @1, 28.06 @5, 26.86 @10, 25.49 @25, 17.96 @50, 17.63 @100, 17.37 @250 |
| EKMB1207112 | Sager | 0 | USD 12.94 @50, 12.58 @100, 12.08 @200 (MOQ 50) |
| EKMB1207112 | Unikey Electronic (independent) | 26 | USD 20.5547 |
| EKMB1107112 | Newark | 0 | USD 12.3059–14.1550 |
| EKMB1107112 | Avnet Americas | 0 | USD 11.3250–12.9429 ("90° Black Lens 1uA") |
| EKMB1107112 | RS | 0 | USD 17.32 |
| EKMB1107112 | Sager | 0 | USD 12.08–12.94 (MOQ 50) |
| EKMB1107112 | IBS Electronics | 47 | USD 20.2053–25.5492 ("10.9MM 2.3V~4V") |
| EKMB1107112 | Unikey Electronic (independent) | 47 | USD 14.08–19.932 |
| EKMB1210112 | Newark, Avnet, Sager | 0 | — |
| EKMB1210112 | Unikey Electronic (independent) | 48 | USD 20.4868–21.5456 |
| EKMB1307112, EKMB1110112, EKMB1101112 | — | no result rows retrieved | — |

- BOM conversion: 0.72 USD/CAD. This is an assumed rate, not a quote.
