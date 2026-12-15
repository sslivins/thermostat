# Price evidence (Gate 2a)

Raw, dated price captures behind `hardware/bom/bom-v0.csv`. All were
fetched on **2026-12-11** (Pacific). Prices are in USD per unit at the
quantity break shown. They are a snapshot, not a quote.

| File | Source | Method |
|---|---|---|
| `octopart-2026-12-11.json` | Octopart search pages, **authorized sellers only** | `tools/fetch_octopart.ps1` (plain GET from the laptop; Octopart serves a captcha to builder.mi) then `tools/octopart_parse.py` on builder.mi in Docker. After ~55 queries Octopart returned HTTP 403, so the rest came from JLC. |
| `findchips-2026-12-11.json` | findchips.com static pages, authorized distributors, USD only | same tools with `-Source findchips`. Coverage is poor: the large distributors are not in the static page. Kept for traceability; few BOM prices use it. |
| `jlc-2026-12-11a.json`, `jlc-2026-12-11b.json` | JLCPCB parts library (LCSC stock and price; `library` = `base` or `expand`) | `tools/jlc_fetch.py` on builder.mi in Docker (read-only public search; no account or cart calls). |
| `jlc-2026-12-11c.json` (+ `.mpns.txt`, the query list) | JLCPCB parts library, v0.1 additions: display/MCU options A–D, alternates for thin-stock parts (Q-E4), Rubycon C_bulk, Molex flex antenna, Hirose FFC | same public search endpoint, queried by MPN. Maker-site prices (Newhaven, Crystalfontz) and stock flags quoted in `docs/parts-selection.md` §3.8 were read from the maker product pages on 2026-12-11 and are not captured here. |
| `jlc-2026-12-11d.json` … `-g.json` | JLCPCB parts library, review-1 additions (v0.4): 1G74/1G17/1G32/1G04/TLV7011, LMR38020FSDDAR, XGL4020-222MEC, 560 µF candidates, NANO2 2.5 A codes, MF-R065/075, and a **manufacturer check** of every TI logic MPN | same tool. `-g` lists every LCSC row per MPN with the `manufacturer` field. |

Selection rule used in the CSV (`src10`/`src100`):

- `oct`: cheapest authorized Octopart offer with stock ≥ the quantity
  (if none, the cheapest priced offer, flagged in `stock_2026-12-11`).
- `jlc`: LCSC price for the exact MPN; used when it is lower or when
  Octopart had no in-stock authorized offer.
- `est`: no exact MPN or no retrievable price; an engineering estimate.
  `bom_totals.py` reports how much of each total is estimate.

Reproduce: `docker run --rm -v "$PWD":/w -w /w python:3.12-slim python
hardware/bom/tools/bom_totals.py hardware/bom/bom-v0.csv` (builder.mi).


**Manufacturer check (quality rule).** LCSC lists some TI logic MPNs from
second-source makers under the same part number (TECH PUBLIC, TWGMC). Those
rows are **not** acceptable. Every BOM LCSC code is checked against
`jlc-2026-12-11g.json` to be the named maker. v0.3 cited C19829662 for
SN74LVC1G17DBVR, which is a TECH PUBLIC part; v0.4 corrects it (TI C7836,
or Nexperia 74LVC1G17GV).

**LCSC is a reference price, not a purchase path.** `jlc` prices show
availability and a price level. Under Stefan's rule each part is bought
from the maker or an authorized distributor; the CSV column
`purchase_path` says which applies and marks the ones not yet confirmed.

**H-VA-FAULT rev 11a (2026-12-14 PST).** `jlc-r11a.json` (MPN list
`jlc-r11a.mpns.txt`, fetched 2026-12-15 04:51 UTC) and `jlc-r11a2.json`
(`jlc-r11a2.mpns.txt`, 04:52 UTC), from `tools/jlc_fetch.py` on builder.mi:
2N7002, MMBT3906, BAT54, BAV70, BZX84C5V1, SN74LVC74A, SN74LVC2G08,
74LVC2G14 (Nexperia; the SN74LVC2G14 hit is TECH PUBLIC and is not used),
SN74LVC1G08 / 1G14 / 1G17 / 1G74, TPS3808G01 (TI stock 0 at LCSC: sourcing
risk), SUD50P06-15, GRM3195C2A683JA01D and the 22 ohm 2512 resistor options
(UNI-ROYAL 25121WF220JT4E chosen). Reference prices only.

**H-VA-FAULT rev 11b (2026-12-14 PST).** `jlc-r11b-plan.json` (MPN list
`jlc-r11b-plan.mpns.txt`, fetched 2026-12-15 06:47 UTC = 2026-12-14 22:47 PST),
`jlc-r11b-plan2.json` (06:57 UTC) and `jlc-r11b-plan3.json` (06:58 UTC), from
`tools/jlc_fetch.py` on builder.mi: MMBT5401, SI2309CDS (Q158 / Q162),
BSS123 (Nexperia chosen), SN74LVC14A, SN74LVC1G11, TPS3808G01 (TI stock 0 at
LCSC: sourcing risk), BZX84C12 (233, thin; alt MMBZ5242B), BZX84C4V7LT1G,
BAT54, 74LVC2G14, SN74LVC74A (2,227), TPS389001 (91, thin). Reference prices
only.

**H-VA-FAULT rev 11c (2026-12-15 PST).** `jlc-r11c-1.json` … `jlc-r11c-5.json`
(MPN lists `jlc-r11c-N.mpns.txt`), fetched 2026-12-15 10:25 / 10:28 / 10:30 /
10:38 / 10:52 UTC = 02:25 / 02:28 / 02:30 / 02:38 / 02:52 PST with
`tools/jlc_fetch.py` on builder.mi. (1) −100 V P-FET survey for Q158 / Q162
(DMP10H400SE-13 chosen) plus MMBZ5242BLT1G and TPS3808G01 (stock 0: sourcing
risk); (2) −100 V bypass P-FET survey for Q150a/b (SUM90P10-19L-E3 chosen);
(3) trip-chain references and shunts (REF3425IDBVR chosen; WSLP1206R0200DEA
stock 0); (4) final check of the chosen parts; (5) R97 / R98 0.1 % E192
divider values (RT0603BRD0714K9L / RT0603BRD0712K1L chosen). Reference prices
only.
