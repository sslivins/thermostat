# Datasheet inbox: documents the agents could not retrieve

Lead ruling on #10 (comment 7744387513): retry other mirrors first, then list
anything still blocked here, in one place, for Stefan. Drop the maker PDF
into this folder (any filename) and say so on #10. hw-electronics then hashes
it, records the URL, revision and SHA-256 in `lib/datasheets.yaml`, and draws
the part. Library parts are drawn only from hashed maker documents, so
nothing listed here has been drawn.

Checked from builder.mi, 2026-12-15 PT, using curl with a browser User-Agent.

| Part (BOM) | Needed | Tried | Result |
|---|---|---|---|
| Molex 5051104091 (FFC) | datasheet + PCB layout drawing | molex.com product drawing links; LCSC C588009 | Molex links time out; LCSC returns a redirect script, not a PDF |
| Molex 522710679 (FFC) | datasheet + PCB layout drawing | molex.com; LCSC | Molex times out; the LCSC copy is not maker-hosted and has no revision |
| WAGO 2601-3107 | datasheet with PCB hole pattern | wago.com product page and PDF link; LCSC | WAGO returns HTML; the 15-page "PDF" saved is an LCSC web page, not a datasheet |
| Vishay AC05 (AC05000008208JACCS) | datasheet with lead and hole dimensions | vishay.com /docs/28730 | returns the "Page Not Found" HTML page |
| Kyocera AVX SCCT30B156SRB (BT1) | datasheet with lead pitch and hole size | kyocera-avx.com SCC series PDF | returns the "Page not found" HTML page |
| Eaton HSH1840 | datasheet with land pattern | eaton.com (403); Mouser/Digi-Key mirrors | Eaton 403; distributor pages 403 or captcha from builder.mi |
| Sensirion SHT45 | SHT4x datasheet with land pattern | sensirion.com SHT4x datasheet link | object store answers `NoSuchKey` |
| Schurter 0034.x fuse clips (F1) | recommended PCB hole layout for the exact clip MPN | schurter.com 0034 series PDFs (two in hand) | neither gives the land or hole pattern for the clip MPN; need the clip drawing |
| AOS AON5820 | package outline and land (DFN 2x5) | aosmd.com datasheet (in hand); AOS package-drawing link | the datasheet has no package page; the package PDF link returns an 818-byte non-PDF |
| Vishay VEML7700 | pin 1 / package orientation | vishay.com datasheet, application note, LCSC copy (all in hand) | pin 1 is ambiguous between the pinout and the package drawing; needs a maker answer or the 3D/land drawing |
| C&K SKRTLAE010 | current land drawing | ckswitches.com (2017 drawing in hand) | the 2017 land drawing is ambiguous; need the current revision |
| TI REF3425IDBVR | English datasheet with a stable SHA-256 | ti.com/lit/ds/symlink/ref34.pdf (= /lit/gpn/ref34), Rev. G, 29 pages | retrievable, but every download has different bytes (TI stamps each copy), so the SHA-256 is not reproducible. A checked-in copy would fix that (question on #10). ref3425.pdf returns 404 |

Retrieved but not drawn yet (no inbox action needed): SUM90P10-19L-E3
(Vishay 73474 Rev. E) and PCSR2512BR020M6 (Chinese-language maker sheet;
an English edition would help).
