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

**H-VA-FAULT rev 11d (2026-12-15 PST).** `jlc-r11d-1.json` … `jlc-r11d-3.json`
(MPN lists `jlc-r11d-N.mpns.txt`), fetched 2026-12-15 13:04:38 / 13:06:42 /
13:07:35 UTC = 05:04:38 / 05:06:42 / 05:07:35 PST with `tools/jlc_fetch.py` on
builder.mi. (1) Transient-envelope survey: SMBJ48CA (Littelfuse C151264 3,503
chosen for D5; MDD C173522 22,156), SMBJ45CA (rejected), 100 V C_BULK
(Panasonic EEVFK2A331M C178734 620 chosen; Rubycon 100ZLH330MEFC12.5X35
1,152 alt; the search key must have no hyphen), BZX84-B51,215 (2,968 chosen
for Z160; B56 rejected on tempco headroom), MMBT5551 / MMBT5401, SQD40P10-40L_GE3
(C141570 1,865 chosen for Q162), DMP10H400SE-13, LVC1G08 / 1G74 / 1G14, BAT54;
(2) buck survey: LMR38020FSDDAR stock 0 (sourcing hold continues),
LMR38020FDDAR 17 (FPWM, thin), LMR38020SDDAR 15,672 (PFM, not a drop-in);
(3) 0805 150 V bulk-side resistors (RC0805FR-07261KL stock 4: thin);
(4) `jlc-r11d-4.json` (2026-12-15 05:17:46 PST) 100 V buck survey: LM5013DDAR
17,492 / LM5012DDAR 2,445 (non-synchronous, diode emulation at light load: no
FPWM), LM5164DDAR 990 and LM5161PWPR 1,453 (1 A, below the 1.028 A I_VBUCK
worst). None adopted; the Q162 OV clamp keeps the LMR38020. Reference prices only.

**H-VA-FAULT rev 11e (2026-12-15 PST).** `jlc-r11e-1.json` … `jlc-r11e-4.json`
(MPN lists `jlc-r11e-N.mpns.txt`, PST stamps `jlc-r11e-N.stamp.txt`), fetched
2026-12-15 07:33:10 / 07:54:20 / 07:55:25 / 08:21:12 PST with
`tools/jlc_fetch.py` on builder.mi. (1) OV cutoff and counter: TLV3012BIDBVR /
TLV3011BIDBVR, 74LV4060 / SN74LV4040A, SN74LVC1G74DCUR, BSS123, BAV70, BAT54,
MMBT5551 / MMBT5401, LMR38020FDDAR (C5149193 7: thin; prototype alternate) and
LMR38020FSDDAR (C5219334 0: sourcing hold), SMBJ48CA, the R_F 453 k and
bleeder resistors, EEVFK2A331M, SQD40P10-40L_GE3; (2) 100 V-class rectifier
survey: STPS3150U (C40041 1,818 chosen for D1–D4 / D22–D25), STPS2150A,
SS3H15, BAV199, and 250 V 0.22 uF C_IN candidates (none found by MPN);
(3) 0.1 % divider values and 47 nF C0G 1 % candidates for C_T (none found by
MPN: flag); (4) R_OVT 0805W8F3321T5E (C32391 13,126), R_H 0805W8F7321T5E
(C35729 3,348), U92 RT candidates (RT0603BRD072K49L 4: thin;
TNPW06032K49BEEA 5,122; RT0603BRD072K55L C326728 8,371), and 1206 C_IN
candidates (1206B224K251CT 3; CL31B104KEHNNNE 3; others 0 or not listed).
Reference prices only; availability of C_IN (250 V 0.22 uF) and C_T (47 nF
C0G 1 %) is unverified.

Rev 11e fetches 5-10 (2026-12-15 Pacific; stamps in jlc-r11e-N.stamp.txt):
(5) 09:02 PST: E192 search values 18.4 k / 11.8 k / 71.5 k / 2.55 k and C_T /
C_IN candidates (all empty); (6) 09:03 PST: 18.4 k alternates
(TNPW060318K4BEEA 0); (7) 09:04 PST: stocked divider pairs (23.7 k C861245
9,173; 15.2 k 4,559; 12.7 k 7,821; others); (8) 09:33 PST: current-source /
limiter parts (CRDs CCLM / 1N5297 / E-102 0 or not listed; LND150K1-G 726;
MMDT5551-7-F C500783 4 (thin), alternates C41375116 26,179 and C6562213 2,963
[verify datasheet]); (9) 09:34 PST: low-leakage bulk caps (all 0);
(10) 09:36 PST: R97 36.1 k RT0603BRD0736K1L C861351 26,002, 29.4 k 4,392,
R_ZS 820 RC0603FR-07820RL C114638 100,122, R_ZB 220 k RC0805FR-07220KL
C137568 26,138, 330 k RC0603FR-07330KL C114618 330,939, 27 k RC0603FR-0727KL
C114614, U92 RT TNPW06032K49BEEA C2075951 5,122. MMDT5551 (Diodes) is thin:
the prototype alternate is the hongjiacheng / YONGYUTAI part, pending a
datasheet check.

- `jlc-r11f-3.search.txt`: rev 11f #10 `sourcing_risk` alternates, JLC smtGood
API via `jsearch.py` on builder.mi, 2026-12-15 15:17:59-15:18:10 PST (a first
console-only pass ran 15:11:37-15:11:46 PST with the same results). LMR38020FDDAR
C5149193 **2** (no FPWM alternate stocked); SN74LVC1G27DCKR C2871289 326 (TI
primary; Nexperia 74LVC1G27GW,125 C548320 2,572 unadmitted); TLV3012BIDBVR
C20345924 317; 66.5 k / 453 k 0.1 % alternates; MMDT5551 second sources
(datasheets not retrieved: unadmitted); C_T CC1206JRNPO9BN223 C7500389 9,964.
Catalogue snapshot only; no purchase.
