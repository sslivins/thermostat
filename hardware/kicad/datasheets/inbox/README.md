# Datasheet inbox: documents the agents could not retrieve

Lead ruling on #10 (comment 7744387513): retry other mirrors first, then list
anything still blocked here, in one place, for Stefan. Drop the maker PDF
into this folder (any filename) and say so on #10. hw-electronics then hashes
it, records the URL, revision and SHA-256 in `lib/datasheets.yaml`, and draws
the part. Library parts are drawn only from hashed maker documents, so
nothing listed here has been drawn.

Checked from builder.mi on 2026-12-15 PT with `curl -sL -m 25` and a desktop
Chrome User-Agent. "HTTP" is the final status after redirects; "got" is what
the body actually was. Lead ruling 7746880999 asked for the exact URLs.

| Part (BOM) | Needed | Exact URL tried | HTTP / got |
|---|---|---|---|
| Molex 5051104091 (FFC) | sales drawing with PCB layout | https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/505/505110/5051104091_sd.pdf | no response (connection timeout, 25 s) |
| Molex 5051104091 (FFC) | as above (mirror) | https://www.lcsc.com/datasheet/C588009.pdf | 200, 9 kB HTML redirect script, not a PDF |
| Molex 522710679 (FFC) | sales drawing with PCB layout | https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/522/52271/522710679_sd.pdf | no response (connection timeout, 25 s) |
| WAGO 2601-3107 | datasheet with PCB hole pattern | https://www.wago.com/global/pcb-terminal-blocks-and-pluggable-connectors/pcb-terminal-block/p/2601-3107 | 200, product web page; its PDF link is script-generated and not fetchable |
| Vishay AC05 (AC05000008208JACCS) | datasheet with lead and hole dimensions | https://www.vishay.com/docs/28730/ac-at.pdf and https://www.vishay.com/docs/28730/acat.pdf | 404, "Page Not Found" HTML |
| Kyocera AVX SCCT30B156SRB (BT1) | datasheet with lead pitch and hole size | https://www.kyocera-avx.com/docs/techinfo/BatteriesSupercapacitors/scc.pdf | 404, "Page not found" HTML |
| Eaton HSH1840 | datasheet with land pattern | https://www.eaton.com/content/dam/eaton/products/electronic-components/resources/data-sheet/eaton-hsh-shielded-power-inductors-data-sheet.pdf | 403 |
| Eaton HSH1840 | as above (Mouser mirror) | https://www.mouser.com/datasheet/2/87/eaton_hsh_shielded_power_inductors_data_sheet-3239920.pdf | 200, 14 kB bot-check HTML, not the PDF |
| Schurter 0034.x fuse clips (F1) | PCB hole layout for the exact clip MPN | https://www.schurter.com/en/datasheet/typ_OGN.pdf | 200 PDF, but it has no hole pattern for the clip MPN; need the clip drawing |
| AOS AON5820 | DFN 2x5 package outline and land (the datasheet is now in hand but has none) | https://www.aosmd.com/res/packaging_information/DFN2x5_8L_EP2_S.pdf | 404, 818-byte HTML. The datasheet https://www.aosmd.com/res/datasheets/AON5820.pdf now downloads (Rev 1.0 Sep 2023, 6 pages, sha256 11b859167adc3327f30d5ff7a4a0a0b7074b63a00665a34ac4200a4856aeeb51, stable bytes) but has only a pad-function picture: no outline, land or pin numbers. Need the AOS DFN2x5 package/land drawing PDF from the product page (JavaScript-rendered here) |
| Vishay VEML7700 | unambiguous pin 1 / land drawing | https://www.vishay.com/docs/84286/veml7700.pdf | 200 PDF (in hand); pin 1 differs between the pinout and the package drawing, so needs a maker answer or the land/3D drawing |
| C&K SKRTLAE010 | current land drawing | https://www.ckswitches.com/media/1462/skrt.pdf | 200, 187 kB HTML page, not a PDF; the 2017 drawing in hand is ambiguous |

Resolved since the last list (no action needed):

- **TI REF3425IDBVR**: https://www.ti.com/lit/ds/symlink/ref34.pdf (200, Rev. G,
  29 pages) changes bytes on every download. Lead ruling 7746880999: it is
  recorded by a normalised-text hash plus the revision letter (`bytes_vary`
  in `lib/datasheets.yaml`, verified in CI by `tools/ds_text.py`). Drawn.
  (https://www.ti.com/lit/ds/symlink/ref3425.pdf returns 404.)
- **Sensirion SHT45**: https://sensirion.com/media/documents/33FD6951/6555C40E/Sensirion_Datasheet_SHT4x.pdf
  now returns the PDF (200; Version 6.4, November 2023; 24 pages; two
  downloads identical, sha256 c615676c5b1ddc7b1e389eb7c93345f20e4a88dadc36ebe2eb93074559cbc614;
  land pattern in Figure 17, p16). Drawn.
- **SUM90P10-19L-E3** (Vishay Rev. F, S25-0551) and **PCSR2512BR020M6**
  (RESI C16009 V8, Chinese-language) are drawn. An English edition of the
  RESI sheet would still help the reviewer.