# Energy-store upsizing study (issue #9)

Status: **planning study, calculated, not measured.** No contract or plan changes. The baseline is `docs/energy-buffer.md` (S5 store) and the interface contract v0.9-draft.
Author: hw-electronics (claude-opus-5.5). Written 2026-12-14 at about 10:30 Pacific.
Base branch: `study/store-upsize` was branched from **`origin/hw/cr3-radar` @ 22e04ba**, not `origin/main`, because `main` (0befcca) does not have `docs/energy-buffer.md`, `buffer.py` or `va-fault-simplify.md`. Mechanical sources are quoted from **`mech/cr3-radar` @ e9716f2** (`docs/mechanical-concept.md` §9.1 F1/F2/F6/F7/F8/F13 and §14.8) and **`mech/id-futuristic` @ c4ea7d3** (`docs/mechanical-id-futuristic.md`; body depth stays 29.4 mm). They are not merged.
Model: `hardware/power/store_upsize.py`. Its output is `hardware/power/store_upsize.out.md`. The price and stock snapshot is `hardware/power/store_prices.py`, which writes `store_prices.json` and `store_prices.out.md` (findchips, fetched 2026-12-14 10:18 Pacific).
Runs: **provisional.** Both scripts ran in local Docker `python:3.12-slim` (Python 3.12.16) on the laptop, in containers `elec-store-prices` and `elec-store-model`. builder.mi (192.168.1.199:22) was unreachable from the laptop's network at 10:20 Pacific. Both scripts are stdlib-only and must be re-run on builder.mi before this study is cited. To reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md`. The model is offline; it reads `buffer.out.md` and `store_prices.json`.

Tags: **[C]** calculated (this model or `buffer.py`); **[S]** sourced (distributor listing, or a TI datasheet already cited in `energy-buffer.md`); **[U]** unverified (no primary datasheet retrieved for this study); **[E]** engineering estimate.

**Lithium.** The lead's "no lithium" ruling (#6) is reopened **for this study only**. Options 3 and 4 are evaluated as a comparison. Adopting any of them still needs the lead to set up specialist lithium review (hardware-design skill, "Physical safety and authority").

## 1. Basis

| Item | Value | Tag |
|---|---|---|
| Floor net drain at V_BR, 3.0 VA cap | 0.251 W (read from `buffer.out.md` §5; cross-check: 78 J for A at 310 s and 151 J for E at 600 s both reproduce) | C |
| Need at V_BR for 10 / 20 / 30 min of screen at the floor | 151 / 301 / 452 J | C |
| Usable energy | η 0.85 × ½ C (V_top,min² − V_cut²); V_top,min = float × 0.99 × 0.998 (FB −1 %, divider 0.1 %) | C (η is E) |
| EDLC capacitance | new 0.9 C, end of life (EOL) 0.9 × 0.7 C; C_max 1.3 C for recharge (as `buffer.py`) | E |
| LIC capacitance | new 0.8 C (−20 % tolerance [U]), EOL 0.8 × 0.7 C, C_max 1.2 C | E/U |
| Cut-off | EDLC 1.00 V (BUF_LOW; V_RES 1.06 V as a sensitivity). LIC 2.40 V (cell minimum 2.2 V [U] plus margin) | S/E |
| Charger | BQ25173, R_ISET 2.00 kΩ, 135 / 150 / 165 mA, R_ON 1.45 Ω max, FB 0.8 V ±1 % [SLUSDY6]. The charger runs from V_BR, which is unthrottled and at least 3.335 V in the dark; U95 enables it at 3.22 V and disables it at 3.17 V | S/C |
| Charge current with a pre-regulator (LIC / LFP float above about 3.05 V) | I_store = I_in × 3.335 V × 0.90 / 3.9 V = 0.104 A at I_in 135 mA | E |
| Free can diameter in the S5 slot at body depth 29.4 mm | 21.05 mm. The space runs from the pocket floor at z 1.0 to the panel back at z 24.05, with 1.0 mm air each side; can diameter tolerance +0.5 mm | S/E |
| Free can length | ≤ 44 mm today; ≤ 52.8 mm with the O17 boss move to (+24, −35) | S, mech check |
| Store temperature | about 30–35 °C in normal use, 45 °C in a warm wall box. Sun Peaks unheated and unpowered: below 0 °C, possibly below −15 °C | E |
| Life rule | L = L_rated × 2^((T_r − T)/10) × 2^((V_r − V)/ΔV), with ΔV = 0.2 V (pessimistic) or 0.1 V | E |

Recharge time from the cut-off to full in this study is the same metric as requirement C in `energy-buffer.md`: **UI floor → Full ≤ 30 min dark**.

## 2. Options evaluated

Options were grouped as in #9:

| Group | Key | Option |
|---|---|---|
| 1 Larger / more EDLCs at 2.50 V | 1a | S5 baseline, 1 × Eaton HV1840-2R7606-R 60 F, Ø18 × 42 |
| | 1b | 1 × Knowles CDE DGH107Q2R7 100 F 2.7 V, Ø22 × 45, snap-in |
| | 1c | 1 × Kyocera AVX SCCX50B207SSB 200 F 2.7 V, Ø30 × 50 |
| | 1d | 2 × HV1840 (120 F) |
| | 1e | 1 × Eaton HV1860-2R7107-R 100 F, Ø18 × 60.5 |
| 2 Higher float | 2a | HV1840 at 2.70 V (its rated voltage) |
| | 2b | Eaton TV1840-3R0606-R 60 F 3.0 V at 2.85 V |
| | 2c / 2d | Vinatech VEC3R0107QG 100 F 3.0 V, Ø22 × 45, at 2.70 / 2.85 V |
| 3 Lithium-ion capacitor (LIC) | 3a | Eaton HS1625-3R8227-R 220 F, Ø16.5 × 27, window 3.00 → 2.40 V (charged directly by BQ25173) |
| | 3b / 3b-L | HS1625 or HSL1625 (low-temperature variant [U]), window 3.60 → 2.40 V (needs a pre-regulator) |
| | 3c | HS1625 + HS1225-3R8127-R (120 F, Ø12.9 × 27), 340 F, 3.60 → 2.40 V |
| | 3d | 2 × HS1625 (440 F), 3.60 → 2.40 V |
| | 3e | Taiyo Yuden LIC1840Q3R8507 500 F, Ø18 × 40 [U], 3.60 → 2.40 V |
| 4 Battery (comparison only) | 4a | LiFePO4 14500 600 mAh (representative [U]) |
| | 4b | LTO 18650 1.3 Ah (representative [U]) |

## 3. Ranked table (end of life, 3.0 VA floor)

Ranked by screen-on minutes at end of life. Figures come from `store_upsize.out.md` §2–§6 and are [C] unless tagged. Prices are [S] from the findchips snapshot 2026-12-14 10:18 Pacific: the cheapest authorised in-stock price at that quantity. "LT" means an authorised listing with 0 stock (lead time); "broker" means not an authorised distributor. The circuit delta is [E].

| Rank | Key | J EOL (new) | **min EOL** | Recharge cut→full @135 mA | Fit / extra depth | Store USD @1 / 10 / 100 [S] | Circuit Δ USD [E] | Authorised stock [S] | Temp range [U] | Life @35 °C, y (ΔV 0.2 / 0.1) [E] | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 4b LTO | 6874 (8592) | 456 | n/a: restoring a 30 min session takes 27 min | Ø18 × 65: **does not fit** | no authorised listing | 1.0 | none found | −30…60 | cycle/calendar | comparison only |
| 2 | 4a LFP | 4230 (5288) | 281 | 30 min session: 27 min | Ø14 × 50, boss move | no authorised listing | 3.5 | none found | charge 0…45 | cycle/calendar | comparison only; no charging below 0 °C |
| 3 | 3e Taiyo 500 F | 820 (1172) | 54.5 | **116 min** | Ø18 × 40 [U]: fits slot | broker only, 5.07 @ 10 | 2.5 | 0 (broker 5000) | −25…70 | 2.6 / 5.2 | broker-only; not usable until an authorised source exists |
| 4 | 3d 2 × HS1625 | 722 (1031) | 47.9 | **102 min** | needs a second slot | 24.92 / 21.50 LT / 17.60 LT | 2.5 | 8 | −15…70 [S TME] | 2.6 / 5.2 | mech check |
| 5 | **3c HS1625 + HS1225** | 558 (797) | **37.0** | **79 min** | HS1625 in the S5 slot; HS1225 lying in a back tall zone (12.9 ≤ 13.5 mm): mech check | 20.56 / 19.40 / 15.58 LT | 2.5 | 8 + 26 | −15…70 | 2.6 / 5.2 | **30 min candidate** |
| 6 | **3b HS1625, 3.6 V** | 361 (515) | **24.0** | **51 min** | Ø16.5 × 27: fits slot, no extra depth | 12.46 / 11.62 LT / 8.80 LT | 2.5 | 8 | −15…70 | 2.6 / 5.2 | **20 min candidate** |
| 7 | 3b-L HSL1625 | 361 (515) | 24.0 | 51 min | as 3b | 12.62 / 12.12 / 11.27 LT | 2.5 | 30 | low-temp [U] | 2.6 / 5.2 | same as 3b with better stock; datasheet needed |
| 8 | 1c SCCX 200 F | 273 (390) | 18.1 | 48 min | Ø30 × 50: **+9.4 mm** depth, boss move, snap-in | 10.72 / 8.61 / 7.28 | 0 | 398 | −40…65 | 1.8 / 3.7 | depth too large |
| 9 | 2d VEC 100 F @ 2.85 V | 186 (265) | 12.3 | 29.7 min | Ø22 × 45: +1.4 mm, boss move, snap-in | broker only, 9.22 | 0 | 0 | −40…65 | 1.5 / 2.6 | broker only; short life |
| 10 | **1d 2 × HV1840** | 164 (234) | **10.9** | 28.9 min | second Ø18 × 42 slot needed: mech check | 12.70 / 10.06 / 8.63 | 0 | 369 | −40…65 | 1.8 / 3.7 | **10 min candidate, no lithium** |
| 11 | 2c VEC 100 F @ 2.70 V | 164 (234) | 10.9 | 27.3 min | as 2d | broker only | 0 | 0 | −40…65 | 2.6 / 7.3 | broker only |
| 12 | **3a HS1625, 3.0 V** | 158 (226) | **10.5** | 19.6 min | fits slot | 12.46 / 11.62 LT / 8.80 LT | 1.5 | 8 | −15…70 | > 20 (outside rule) | **10 min candidate, single slot** |
| 13 | 1b DGH 100 F | 137 (195) | 9.1 | 24.1 min | Ø22 × 45: +1.4 mm, boss move, snap-in | 7.57 / 7.57 / 5.17 | 0 | 2878 | −40…65 | 1.8 / 3.7 | misses 10 min by 0.9 min |
| 14 | 1e HV1860 | 137 (195) | 9.1 | 24.1 min | L 60.5: **does not fit** | 8.67 | 0 | 273 | −40…65 | 1.8 / 3.7 | no |
| 15 | 2b TV1840 @ 2.85 V | 111 (159) | 7.4 | 17.8 min | fits slot (same can [U]) | 5.69 / 4.83 / 3.94 LT | 0 | 0 | −40…85 | 6.1 / 10.3 | best-life EDLC; no stock |
| 16 | 2a HV1840 @ 2.70 V | 98 (140) | 6.5 | 16.4 min | fits slot | as 1a | 0 | 369 | −40…65 | **0.9 / 0.9** | no: rated-voltage float halves life |
| 17 | 1a S5 baseline | 82 (117) | 5.4 | 14.4 min | fits (current design) | 6.35 / 5.03 / 4.31 | 0 | 369 | −40…65 | 1.8 / 3.7 | meets A (310 s) only |

Sensitivities (§8 of the output): moving the EDLC cut from BUF_LOW 1.00 V to V_RES 1.06 V costs 2–4 J (≤ 0.2 min). Moving the LIC cut to 2.2 V gives 3b 27.2 min; moving it to 2.5 V gives 22.3 min. A 3.70 V float for 3b gives 26.4 min, but life at 35 °C falls to 1.8–2.6 y.

## 4. Findings

1. **No EDLC that fits the current slot reaches 10 min at end of life.** The slot holds Ø ≤ 21 × L ≤ 44 at 29.4 mm depth. The best in-slot EDLC is the 60 F can: 5.4 min at 2.50 V and 7.4 min for TV1840 at 2.85 V. Ten minutes needs about 120 F at 2.5 V. That is either two S5 cans (1d) or one Ø22 can (about +1.4 mm depth plus the boss move), and the in-stock Ø22 part (DGH, 100 F 2.7 V) still falls 0.9 min short. The 3.0 V Ø22 part (VEC) is broker-only.
2. **Raising the float on a 2.7 V EDLC is a poor trade.** At 2.70 V the HV1840 gains 1.1 min. Its estimated life at 35 °C drops from 1.8–3.7 y to about 0.9 y, and halves again at 45 °C. A 3.0 V-rated part at 2.85 V (TV1840) has the best EDLC life (6–10 y) but no authorised stock today.
3. **The baseline life is itself short.** On the rule of thumb, HV1840 at 2.50 V and 35 °C reaches its end-of-life criterion in about 1.8–3.7 y. The S5 "end of life" figure (82 J) therefore applies within a few years in a warm wall box. Retrieve the Eaton HV datasheet life curve to confirm [U]. This applies to every group 1 and 2 option.
4. **LIC is the only option in a single can in the existing slot that passes 20 min.** HS1625 (Ø16.5 × 27) fits the S5 slot with no extra depth. Over the full 3.60 → 2.40 V window it gives 24.0 min at end of life and 34 min new. Drop-in use at a 3.00 V float (charged directly from V_BR) gives 10.5 min, about the same as two EDLCs, but with a much longer estimated life.
5. **Thirty minutes needs two LIC cells or a broker part.** HS1625 + HS1225 gives 37.0 min if a Ø12.9 × 27 cell can lie in a back tall zone (13.5 mm). Two HS1625 give 47.9 min but need a second Ø16.5 slot. Taiyo Yuden's 500 F part gives 54.5 min from one can, but only a broker lists it.
6. **Recharge time conflicts with requirement C for anything above about 12 min.** C requires UI floor → Full in ≤ 30 min dark. The charger's input is capped at 135–165 mA (a line-budget limit). Restoring a full store therefore scales with its size: 3b takes 51 min, 3c 79 min and 1c 48 min. This is not a part choice; it holds for every chemistry. At the 0.176 A dark headroom left after hold-up recharge, 3b would still take 39 min. Restoring **10 minutes** of screen takes 8–13 min for every option (`store_upsize.out.md` §3). If Stefan wants 20 or 30 min, the lead and UX should restate C, for example as "10 min of screen restored within 30 min dark". [Decision needed, not a contract edit.]
7. **Batteries (group 4) give hours of screen.** LFP needs a boost charger and cannot charge below 0 °C, which matters at Sun Peaks. Both need a protection IC, UN38.3 shipping and lithium review. No authorised small-cell listing was found. Neither is a recommended path.

## 5. Circuit changes, H-VA-FAULT and the first second

| Group | Charger | Boost (store → V_BR) | Hold-up (BT1) interaction | H-VA-FAULT (5.081 VA from 1 s) / first second (16.67 VA) |
|---|---|---|---|---|
| 1 | none | none (TPS61021A, 1.00 V cut) | none: BT1 recharge (about 0.052 A) still leaves 0.176 A ≥ 0.165 A | **No change.** The charger input current (135–165 mA) and C_VBR (1000 µF) are unchanged. SHED holds U90 off in the first second, so the store and charger draw nothing then. Store size does not enter either figure. |
| 2 | BQ25173 FB divider only (2.70 / 2.85 V float; the BQ25173 regulates this directly from V_BR ≥ 3.335 V with 1.45 Ω × 165 mA = 0.24 V dropout) | TPS61021A: at 2.85 V, VIN is close to VOUT (V_SUP 2.919–3.106 V). Pass-through / VIN ≥ VOUT behaviour must be checked [verify SLVSDM0] | none | **No change**, as group 1. STORE_OK / BUF_LOW thresholds are unchanged. |
| 3a | FB divider to 3.00 V float | a buck-boost (e.g. TPS63802 [E]) replaces TPS61021A, because the store window 2.40–3.00 V straddles V_SUP | none | The buck-boost input and output capacitance on V_BR adds to the U90 enable inrush (1.38 mC today), which drives the State D margin (+38.5 mVA) and the worst normal peak (+6.8 % headroom). **Re-run `va_fault_plan.py` / `firstsec.py`.** The charger current is unchanged. |
| 3b–3e | boost pre-regulator from V_BR to about 3.9 V, input limited to ≤ 165 mA, then BQ25173 at 3.60 V float | buck-boost (as 3a) | none, provided the pre-regulator input limit holds | As 3a, plus the pre-regulator's input capacitance and soft-start. The input-current limit must be guaranteed (not only typical), or the 3.0 VA branch budget and the single-fault figure change. **Re-run both.** |
| 3 (all) | plus: low-leakage disconnect (the cell must not fall below 2.2 V while unpowered: at 12–20 µA total drain, 3.0 → 2.2 V takes 136–81 days); cold-charge inhibit (−15 °C cell limit [U]); BUF_LOW / V_RES / STORE_OK comparators and DU1 ledgers moved to the LIC window | | | |
| 4 | LFP: pre-regulator + CC/CV 3.55 V + protection + NTC < 0 °C inhibit. LTO: BQ25173 at 2.70 V + protection | LFP: buck-boost. LTO: TPS61021A | none | LFP as 3b. LTO as group 2. |

The store's short-circuit energy grows with every option: 3b holds about 1.4 kJ new, compared with 0.2 kJ for S5. Whichever option is chosen should get a series fuse or PTC sized for the boost input [E]. This is a review item, not a figure from this model.

## 6. Recommendations

| Target | Recommended | min EOL | Why | Conditions |
|---|---|---|---|---|
| **10 min** | **1d: 2 × HV1840 (no lithium)** | 10.9 | Same proven part and circuit as S5, with no electrical change. Authorised stock is 369 and the store costs about USD 8.63 @ 100. The H-VA-FAULT and first-second figures do not change. | Mechanical must find a second 19.5 × 46 slot at z 1…24. Today's candidate areas are blocked by BT1's thermal zone, the antenna keepout and F1. **Fallback: 3a** (one HS1625 at 3.00 V, in today's slot, 10.5 min, long life). 3a needs the lithium review, a buck-boost and an H-VA-FAULT re-run. Its margin to 10 min is only 0.5 min, so 3a is also the first step of 3b. |
| **20 min** | **3b: one HS1625 / HSL1625 LIC, 3.60 → 2.40 V** | 24.0 | The only single-can option that fits the existing slot with no extra depth. About USD 11.30 @ 100 including the circuit delta [E]. | The lead reopens lithium with specialist review. Requirement C must be restated (a full recharge takes 51 min). A pre-regulator, buck-boost, disconnect and cold-charge inhibit are added. H-VA-FAULT / first second must be re-run. Authorised stock is thin (HS 8, HSL 30), and the Avnet/Sager listings show 1200–1300-piece factory MOQs. |
| **30 min** | **3c: HS1625 + HS1225** (alternative 3d: 2 × HS1625) | 37.0 (47.9) | The only authorised-source path to more than 30 min at end of life. | Everything in 3b, plus a mechanical check that a Ø12.9 × 27 cell can lie in a back tall zone (or a second Ø16.5 slot for 3d). A full recharge takes 79 min, so C must be restated. The Taiyo Yuden 500 F (3e) would do this from one can if an authorised source is confirmed. |

If lithium stays ruled out, **10 min (1d) is the ceiling** without extra depth. 1c reaches 18 min but needs +9.4 mm of body depth, which goes against the ID.

## 7. Open questions

1. **hw-mechanical:** is there a second Ø18 × 42 slot (19.5 × 46 footprint, z 1…24) for 1d? Can a Ø12.9 × 27 HS1225 lie in a back tall zone (13.5 mm) clear of BT1's thermal zone and the antenna keepout, for 3c? Is the O17 boss move (L ≤ 52.8) available, and what is the real cost of +1.4 mm depth for a Ø22 can?
2. **Lead / UX:** if 20 or 30 min is chosen, restate requirement C (full recharge ≤ 30 min) as a minutes-restored figure. Decide whether to reopen lithium formally and who does the specialist review.
3. **Sun Peaks:** what are the minimum storage and operating temperatures for an unpowered unit? HS1625 is listed at −15 °C [TME]; HSL is believed to be the low-temperature variant [U].
4. **Datasheets not retrieved** (403 or timeouts from Eaton, Mouser and Newark): Eaton HV, TV, HS and HSL (life curves, capacitance tolerance, leakage, minimum voltage, temperature), Taiyo Yuden LIC1840, Vinatech VEC3R0107QG. Copies may be in builder.mi `~/g2a/buf`. Every [U] figure depends on these.
5. TPS61021A behaviour at VIN ≥ VOUT (2b, 2d): pass-through or loss of regulation [verify SLVSDM0].
6. BQ25173 maximum programmable float and VSLEEPZ for a 3.0 V LIC float (3a) [verify SLUSDY6].
7. Whether the 0.7 end-of-life factor and the rule-of-thumb life model are acceptable without the manufacturer life curves.
8. Re-run both scripts on builder.mi (this run was local, see header).
9. Shipping and compliance classification for LIC cells [U].

## 8. Evidence and limits

- `hardware/power/store_upsize.out.md`: model output, [C].
- `hardware/power/store_prices.out.md` / `.json`: findchips snapshot 2026-12-14 10:18 Pacific, [S]. These are listings, not quotes. No parts were ordered.
- Nothing here has been built or measured. The fit figures depend on the mechanical concept at e9716f2 and are not a CAD check.
