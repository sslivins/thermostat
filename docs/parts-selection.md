# Parts selection v0.9n (Gate 2a)
Status: **proposed** (hw-electronics, issue #3). Baseline: `main` @ 0befcca
(power-architecture v7.6, architecture, bench-plan v8.6, control-spec
v13.8.1, ux-direction v10.9). Mechanical input: `mech/g2a-concept` @ ed177e2
(mechanical-concept v1.3; v1.1 @ dfdf575 was P35). This document picks exact parts. It does
not change any Gate 1 decision itself; where a real part conflicts with
one, the conflict is listed in §12 as a question for the lead, and the
v0.4 proposed Gate 1 changes are G1–G6 in §14.

v0.9n r3 (apply review #8 7679269420): §18.6 / §18.10 single-fault VA
corrected (continuous RX): 5.712 VA from 1 s, not met; new §18.11 hold
H-VA-FAULT (lead decision). §18.11 H-RAD adds RAD-VA1…VA5; H-CR3-ISO
Path F entry and the 0.5 s + T_c deadline.

v0.9n r2 (apply review #8 7678888921; Stefan #8 7678969413): §18.11
H-RAD needs P-CAP4-R (normal, 16 / 3.25 VA, ≤ 19 ms) and P-CAP3-R
(single fault, 17 / 5.1 VA); H-CR3-ISO has Path N and Path F; H-RAD-REG
is Stefan's owner sign-off. Radar line VA re-run per screen state
(cr3_radar.out.md §2) with the new FW-RADAR-VA ordering. A121 package
datum and ABS-P stack/coverage per docs/cr3-radar.md §2.1/§2.3
(#8 7679169822).

v0.9n r1 (apply review #8 7678661179): U117 SN74LVC1G74DCUR wiring in §31.1;
§18.11 holds aligned to the lead rulings (#8 7677786378) and H-RAD needs
P-CAP4-R; MISC31 has no approved non-V-0 alternate; old PIR rows in §3,
§7 and the source list marked superseded; new §31.6 (fallback D is priced,
not buildable, revival held). Bench v9.0 (UX #8 7678734022): P-RAD1
dye-black carbon-free PC coupon first; P-RAD2 informative T7 and T8.

v0.9n changes from v0.9m (a171309): **CR-3 applied, contract v0.9 (radar
in, PIR out; issue #8, revision 7 approved at #8 7678378510).** New §31
(parts, cost, holds); the record is docs/cr3-radar.md. §1 occupancy row →
A121 + STM32L431 companion; §3.9.3 and §14.7 maps GPIO56 → RADAR_EN; §4
option D fallback policy; §10 Q-E4 radar thin-stock row; §11.4, §12 Q-M7,
§13 index; §18.11 adds H-RAD, H-RAD-REG, H-CR3-ISO, H-CR3-FS and
H-CR3-ABS (identical to contract §12a); §28–§30 are superseded history.
Cost (same estimator): all-in **1048.47 / 617.00 / 400.24 / 301.74** at
qty 1 / 2 / 10 / 100 (CR-3 delta +27.61 / +13.81 / +6.21 / +6.35).

v0.9m changes from v0.9l (f62f5a9): contract v0.8m change requests
(lead #5 7665626318). **CR-1:** DU8 re-arm on CH1 above CC_V_BUS_REARM =
16.90 V for 100 ms with an LL_SHED read-back (16.85 V does not imply LL_OK
across all tolerances; cr1.out), 373 ms per shed, DU6 17 sheds. **CR-2:**
HU5 validity wording, LL_SHED named in HU13 (e) → XC_BLOCKED_INH, HU14
recovery. L5 re-arm row, §20.2 and §20.3 copies.

v0.9l changes from v0.9k (924f04e): **round 14 (reviewer #3
7659267802), lead ruling: option S is the only operative exposure
baseline** (required 1.25 ± 0.05 mm PIR spacer, flat chin at z 29.4,
mechanical tolerance ≤ ±0.50, opening ≥ Ø 15.6). Option M is
non-operative. §30.2, §30.4 (mechanical handoff), BOM U36 assembly note.

v0.9k changes from v0.9j (0c9b477): **§30, round 13 (reviewer #3
7659126132).** PIR lens exposure is now a requirement: ≥ 1.0 mm at
worst-case stack-up and ≤ 3.0 mm protrusion. The flat chin gives 0.7 mm
nominal, so it fails. Two compliant options with stack-ups go to
mechanical: M (local face step to z 28.25) and S (1.25 mm spacer). The
F6 coordinates are ruled ±31 everywhere: PIR (+31, −46.05) on B17
x +25 … +37, ALS and its window at x −31, SW1 and the pinhole at x −32.
No part or cost change.

v0.9j changes from v0.9i (f9ac4e7): **§29, PIR re-selection (lead #4).**
EKMB1303112K is withdrawn (long-distance lens Ø 20.7 does not fit the
19.4 mm chin band). U36 is now the low-profile black **EKMB1207112**
(5 m, 2 µA; fallback EKMB1107112, same drawing). Lens envelope Ø 11.0,
apex 10.9 mm (Panasonic DXF). F6 ±31 mm mirroring: no conflict. Cost
$394.03 per unit at qty 10.

v0.9i changes from v0.9h (7ad13eb): **delta round 11 (#3 7645666647;
lead #3 7656848271), §27.** Direct phase-resolved bound over the admitted
F1 kernel class: worst r ≤ 1.056, E_RS ≤ 67.7 J, covered by the carried
87.0 J; envelope unchanged. §20.3 HU12 adds the missed-poll rule
(Q-FW-54). §18.11 H-RS adds the kernel-class premise. **§28:** PIR moves
to the black-lens EKMB1303112K (fallback EKMC1603112); cost $392.25 per
unit at qty 10.

v0.9h changes from v0.9g (158973b): **delta round 10 (#3 7645557900),
§26.** The round-9 lemma is applied to the per-cycle RMS history (the
2.773 In floor is per cycle, not instantaneous); start and end partial
cycles added: ≤ 71.2 J (64.8 J superseded), below the carried 87.0 J;
envelope unchanged.

v0.9g changes from v0.9f (6fe96ee): **delta round 9 (#3 7645381608),
§25.** Cumulative residual bound for one fired event that changes band
during clearing (F1 clear-∫i² lemma): ≤ 64.8 J, below the carried
87.0 J; the v0.9f envelope stands. Interrupted clearing (Q-R9-1) is
in scope as Gate 2b hold H-RS-PULSE (lead #3 7645523629, §25.4).

v0.9f changes from v0.9e (9ea32a5): **delta round 8 (#3 7645089388) and
lead ruling #3 7645182839, §24.** In-scope fired topology = main-bridge
diode short with a healthy crowbar; analytic residual bound 87.0 J (band
C); mechanical fallback (C) (mech/g2a-concept @ 0621723, v1.5) is the
baseline: shield ratio ≤ 0.379, R_S + TCO1 group −0.5 mm in y, C_bulk
y +20.0 … +30.0; joint PL1 ≤ 110.6 °C vs 118 °C; TCO1 T_m ≥ 210 °C; HU12
off-grid resume (≤ 1786 ms).

v0.9e changes from v0.9d (c193185): **delta round 7 (#3 7644856283) and
lead rulings #3 7644865675 and Q-R7-1 7644897384, §23.** One-fault O18
scope (crowbar-failed transitions with an R_S fault are double faults);
joint prehistory × residual bound PL1 ≤ 117.6 °C vs 123 °C with FR-PC
HDT(0.45 MPa) ≥ 138 °C; TCO1 T_m ≥ 200 °C; DU5 late-ready case; HU12
fault deadline with a 10 ms poll.

v0.9d changes from v0.9c (fa0cec0): **delta round 6 (#3 7644516756) and
lead rulings #3 7644523076 and Q-R6-1 7644626225, §22.** O18 closed-form
adiabatic envelope with the fault-path criterion (R_S sacrificial),
TCO1 Tf ≤ 98 °C / f ≥ 0.90 / τ_T ≤ 10 s / T_m ≥ 190 °C (T_m superseded in v0.9e: 200 °C), the H-RS-ST
self-test hold, fired prospective 31.0 A; DU5 valid/stale VBR_OK and the
≤ 110 / ≤ 150 ms deferral; HU12 resume ≤ 1666 ms and one mismatch clock.

v0.9c changes from v0.9b (f4cbd2a): **delta round 5 (#3 7642711813,
five findings), mechanical concept v1.4 (a7a8ff3) and firmware Q-FW-50 /
Q-FW-52, §21.** O18 worst case by optimiser plus firing-threshold seeding
(fired minimum 4.32 In full-wave / 3.55 In half-wave, fired residual
49.5 J), thermal envelope through cutoff and afterheat including the
crowbar-fails path (τ_T ≤ 20 s, superseded in v0.9d); VBR_OK wake-ready input and one DU3
traffic rule; HU13 deadline origin and HU14 cause and recovery;
semantic consistency check with planted contradictions; PFB_OK
pull-down 10 kΩ with datasheet leakage margins and the ROM recovery path
(ruling 6); CH1 E_VBUS 0.23 V (CC_V_BUS_ABOVE_LL 16.85 V); PFB band and
V_AC dead band 7.84–10.31 V; 560 µF footprint dropped.

v0.9b changes from v0.9a (2530fa1): **delta round 4 (#3 7641717597)
and mechanical concept v1.3 (ed177e2), §20.** O18 residual R_S feed
during crowbar clearing and the TCO1 safe operating window (§20.1);
HOLD_TRIP charge = MODE; one degraded-UI table DU1–DU10 (§20.2) and one
hold-up table HU1–HU12 (§20.3; v0.9c: HU1–HU14), identical in contract §11b/§11c; §18.11
is now a byte-identical copy of contract §12a with a scripted check
(§20.4); mechanical v1.3 accepted (§20.5). New firmware rule
FW-L5-WAKE radio quiet (DU5). PFB_OK becomes an MCU status input through
U101 (lead #5 Q-FW-49; §20.9, HU12, pin hold H-PFBIO).

v0.9a changes from v0.9 (079ce93): **lead rulings on the five §19.8
questions (#3 7641486846), §19.9.** UI_CHG_INH and the zero-store
criterion accepted; interim radio block of one PPDU ≤ 6 ms with its
margin (round3 §6) and new hold H-L5c; **passive thermal cutoff TCO1 on
R_S** in series with the line path, coupling concept and temperature
bound (round3 §7), mechanical envelope in contract §7 F11; H-RS gains
the lead's Accept-when for crowbar power-up and return. BOM line X5.

v0.9 changes from v0.8 (e857665): **delta round 3 rework, §19**
(reviewer #3 7640720581, six findings; lead pre-authorisation). O18
crowbar moved ahead of R_S with a self-contained fail-safe protection
domain and a thermal bound; L5 re-modelled with a full phase and RX
sweep at the datasheet row currents (UI_CHG_INH and FW-L5-RADIO added,
C_VBR ≥ 470 µF); PFB default bias and truth table; cell READY 2.420 /
off 2.338 V; first-second results relabelled as sensitivities; P40
table in the contract; verbatim holds in contract §12a. **§19
supersedes §18 where they conflict; §18.1 carries the v0.9 values.**

v0.8 changes from v0.7 (dd8908a): **delta round 2 rework, §18**
(reviewer #3 7639571754 and #6 7639578983; lead #3 7639627513 and the
option (a) ruling; mechanical concept v1.2). **§18 supersedes §14–§17
wherever they conflict; §18.1 is the single operative baseline.**
- §18.1 L1–L5 + first second ≤ 16 VA (≤ 17 VA in-scope fault); the
  only contingency is 1.232 W / 265 s; withdrawn values listed.
- §18.2 PFB uses Q (LVC1G123 has no Q̅); RUN_ON_AC = AC_OK ∧ PF_OK ∧
  PFB_OK; residual limit 15.1 nF at 33 VAC.
- §18.3 Cell thresholds on true OCV: ready 2.425 V, off 2.335 V; BT1
  ≥ 7.8 F (reserve 30.5 %).
- §18.4 Truth table: no-WDO reset keeps ARM; charger/boost overlap by
  thermal bound. §18.5 0 V / open cell. §18.6 single-fault scope.
- §18.7 **L5 ruled (a) + (d)**: degraded session, urgent-TX caps
  Wi-Fi 17 / 802.15.4 17 / BLE 16 dBm, reserve V_RES 1.06 V, re-arm
  ≤ 20 µs; A ≥ 258 s at 1.232 W. §18.8 O18: R_S thermal replica + TS820
  crowbar.
- §18.9 R_S / LMR38020 placement agreed. §18.11 Gate 2b holds.
v0.7 changes from v0.6 (776644f): **combined-review rework, §17**
(reviewer #3 7637895859 and #6 7637921155; lead #3 7637938767).
**§17 supersedes §14–§16 wherever they conflict.** Lead decisions
needed: §17.1 (L1–L5).
- §17.2 VA by true RMS over sliding 200 ms windows at the terminals:
  **3.0 VA is not attainable** with 5 % TX and continuous RX at 33 VAC.
  Attainable **3.09 VA** (set point 1.232 W) or **3.22 VA** (1.30 W, so
  design point A passes at EOL). Single fault 5.003 VA ≤ 5.1.
- §17.3 New **PFB** backup AC-loss detector (TLV7011 + LVC1G123, no
  GPIO): backup bound **1.666 s** at any draw and cap fit (was 2.603 s).
- §17.4 PTC1 out of the series path. **F1 Schurter FST T 0.25 A +
  R_S Vishay AC05-CS 8.2 Ω**, all fault bands inside manufacturer
  ratings; bridge MBRS2H100.
- §17.5 Q-B4 solved at the fixed point: ≥ 71 cd/m² [E] needs **V_LL
  16.5 V** and TX deferral in degraded mode.
- §17.7 Hold-up frontier; BT1 acceptance C ≥ 7.6 F, R_path ≤ 0.25 Ω.
- §17.8 Back-to-back Q90/Q90B, isolation trace and **one** reset/WDT/UI
  truth table (BL_EN_out = BL_EN ∧ WDO).
- §17.9 Cell-ready state machine; §17.11 body-removal ordering;
  §17.13 Q-W10, S31 U.FL, mechanical answers; §3.1 active area fixed.
- BOM: E all-in $962.80 / $574.16 / $372.87 / $286.57 at qty 1/2/10/100.

v0.6 changes from v0.5 (45afacd): **fold-in of #6, §16.** hw/g2a-buffer
(energy-buffer v0.2) is merged here, so #3 and #6 are one revision-matched
package (lead #3 7636665849, #6 7636666456 and follow-ups (a)–(h)).
- §16.1 **60 Hz only**; 50 Hz is unsupported.
- §16.2 PTC1 → **MF-MSMF035/60X** (ruling option (b), datasheet caveat).
  Options (a) and (c) assessed and not brought.
- §16.3 V_LL band computed: **17.82–18.13 V** (was 16.95–19.05 V).
- §16.4 Cap from 1 s: worst **2.92 VA**, single fault **4.90 VA**; LOWPK
  margin at the capped rail +1.29 V.
  Firmware limits: TX airtime ≤ 5 % (any ≥ 200 ms window); Q-B4 gap
  ≤ 0.04 W during cell recharge at 17.5 VAC needs an LED cap ≤ 0.78 × L_min.
- ADS7953 CH0–CH15 map: interface-contract §11a (2 spares, v2-reserved).
- BOM: PTC1 MF-MSMF035/60X-2; RILIM 76.8 k; V_CELL divider; RTV staking
  (MISC8). E all-in .62 / .19 / .09 at qty 2 / 10 / 100.
- §16.5 **V_CELL on ADS7953 CH10** and the low-line charge inhibit.
- §16.6 Layout (a)–(e): S31 module moves to the back top band.
- Superseded by §16: §2.1 PTC1 row, §9 and §15.4 PTC pick and hold
  numbers (0.373 A steady is now ≤ 0.171 A with the cap), §14.4.2 V_LL
  band, the 50 Hz corners in every v0.4/v0.5 table (still valid as
  conservative bounds).

v0.5 changes from v0.4 (dcea504): **ruling follow-up, §15** (lead #3
comment 7634817587).
- §15.1 Q-E23 (a): **LOWPK retuned 16.0 → 14.5 VAC rms-eq ± 3 %**
  (14.06–14.94). Steady and sagged 17.5 VAC then has **+0.85 V** margin
  (worst terminal peak 15.79 V); genuine-loss detection time unchanged.
  Option (b) for reference: ≥ 18.9 VAC supported minimum.
- §15.2 Q-E26: CHG_INH pull changed to **10 kΩ up (inhibit by default)**;
  the shed does not cover a software reset.
- §15.3 P1(g) restated: V_bus min ≥ PF max + 0.4 V (≥ 14.31 V); +0.43 V
  passes.
- §15.4 G4 withdrawn: the shed caps steady input at 0.373 A, so PTC1 goes
  back to MF-MSMF050/60X-2. Cut-off bounds are independent of PTC1. The
  downstream-short trip at 0 °C is a coordination gap; proposed fix is a
  bounded R_S → PTC1 thermal coupling (lead to rule; bench P-PTC).
- Superseded by §15: §8.4 LOWPK row, §12 Q-E19/Q-E23/Q-E26 text, §14.4.2
  flag, §14.4.4 "what this does not show", §14.4.6 PTC pick, §14.7 CHG_INH
  pull.

v0.4 changes from v0.3 (cdf3b13): **review-1 fixes, §14** (hw-reviewer
#3 comment 7633188534, findings 1–7, 9, 11; lead routing 7633200878).
- §14.1 body detect re-drawn **non-inverting** (v0.3 was inverted), with a
  fail-off truth table and a 3.19 ms budget.
- §14.2 one SN74LVC1G74 per latch (SN74LVC2G74 is one flip-flop); gate
  list and counts.
- §14.3 TPS61094 MODE from logic; buck LMR38020FSDDAR at 3.45 V; L2
  2.2 µH XGL4020.
- §14.4 hardware low-line shed, a **revised 17.5 VAC guarantee** for the
  lead, 560 µF as a DNP second footprint, PF bound per fit, inrush, PTC.
- §14.5 hold-up with explicit stage loads; true reserve 37.2 % / 31.0 %;
  B4 1.817 J.
- §14.6 one VA envelope model: **6.87 VA** at the rated 140 mA backlight.
- §14.7 pin/FFC map: DCX added (4-line init), 0 spare GPIO, board ID on
  the ADC, 4.7 kΩ I²C.
- §14.8 one scaling table; `purchase_path` in the BOM; a TECH PUBLIC
  clone code removed.
- §14.9 Gate 1 deltas drafted in `docs/deltas/`.
- Superseded by §14: §1 VA/low-line/hold-up/body rows, §3.9.3, §3.9.9–
  §3.9.12, §8.1 V_OFS, §9 PTC pick, §11.1. Older text kept for the record.

v0.3 changes from v0.2 (3a5fb1c). Stefan's decision (#3 comment
7632669609): **option E (ESP32-S31-WROOM-1U-N16R16V, RGB direct) is the
baseline**, D is the documented fallback, and the 4.5 VA limit is
reopened. New in v0.3:
- §1 and §3.9.13 record the decision.
- §3.9.9: VA mitigations as firmware-configurable controls, with a
  time-domain VA model that replaces the linear estimate.
- §3.9.10: **low-line PF finding** for both D and E (Q-E13).
- §3.9.11: TPS61094 check against the 0.6 A requirement.
- §3.9.12: hold-up re-run for E.
- §4: the D map is now the fallback.
- §7.1: E costs; §12: Q-E11/Q-E12 closed, Q-E13…Q-E17 added.
- **Correction:** the "half backlight ≥ 300 cd/m²" claim was wrong
  (§3.9.9, Q-E14).
- The BOM buck alternate is changed for E's 1.07 A.

Scripts and outputs: `hardware/power/`.

v0.2 changes from v0.1 (e1a02c7): **option E, ESP32-S31 driving the RGB
panel directly (§3.9)**, an E column in the trade table (§3.4), E rows and a
qty-2 column in the cost summary (§7.1), Q-E11/Q-E12 (§12), S31 documents
(§13). The D recommendation stands; E has switch conditions (§3.9.8).

v0.1 changes from v0 (cd7a6ba): display trade study A/B/C/D (§3) and the
widened panel survey (§3.8: 3.5" SPI, 4.3", 4" RGB, 4" MIPI), lead
rulings Q-E2 (2.5 V reference, §8), Q-E3 (§9), Q-E4 (§10), the quality rule
(established makers, authorized sources: §2 and §5 re-checked), the
mechanical v1.1 items (§11), a qty-1 cost column (§7). **Correction:** v0
stated the PTC hold requirement as 0.40 A at 40 °C; Gate 1 says **0.35 A**
(power-arch §2.3, line 324).

Evidence types used here: **[datasheet]** (primary manufacturer document,
revision given, all accessed 2026-12-11), **[maker web]** (manufacturer
product page, no PDF), **[distributor]** (price/stock snapshot
2026-12-11; raw files in `hardware/bom/evidence/`), **[calculated]**,
**[estimate]**, **[unverified]**. Nothing here has been built or measured.
Simulations and rule checks are not bench measurements. The v0.4
calculations are time-domain Python models (`hardware/power/`), not
SPICE; no ERC/DRC exists yet (no schematic).

**Quality rule (Stefan, #3).** Every part below is from an established
maker with a published datasheet, intended to be bought from that maker or
an authorized distributor. LCSC/JLC prices are used as the reference price
because they were the only machine-readable source available on
2026-12-11 (Octopart returned 403; Mouser/DigiKey blocked automated
retrieval); LCSC is a franchised distributor for some but not all of these
makers, so **the purchase source for each part is to be confirmed at order
time**. The v0 cost-down candidate "generic 3.5 mm terminal" is withdrawn.
No exceptions to the rule are requested.

## 1. Summary

| Item | Result |
|---|---|
| **Baseline display + MCU (Stefan, 2026-12-11)** | **Option E: ESP32-S31-WROOM-1U-N16R16V driving the Newhaven NHD-4.0-480480AF-ASXP-CTP directly** (4", 480×480 IPS, RGB565 HV mode, FT5426G touch on the MCU I²C; no BT817). Pin/FFC map **§14.7** (0 spare GPIO; 4-line init with DCX). Module stock expected at Digi-Key **Dec 21** [Stefan; price unverified]. |
| Documented fallback | **Option D: ESP32-S3-WROOM-1U-N16R2 + Bridgetek BT817Q-T + the same panel** (§3.6, map §4). BT817Q-T: Newark 80, Bridgetek direct (Q-E8). |
| Panel | **Newhaven NHD-4.0-480480AF-ASXP-CTP** [datasheet: spec rev "-" 09/03/2025]; second footprint **Crystalfontz CFAF480480A0-040TC** [datasheet rev A0 2020-09-29] |
| Fallback (widened study, §3.8) | **Same D electronics with Crystalfontz CFAF480272H0-043SC** (4.3" 480×272 IPS, 850 cd/m², 455 in stock, $32.82 at 10): a common resolution in a rectangular window, needs a ≈ 115–120 mm face (hw-ux and hw-mechanical to accept). **VA escape, not yet qualified:** a 3.5" 320×480 IPS SPI panel straight on the S3 (Winstar WF35UTYAIDNN0 class); no approved-maker part with capacitive touch, a read datasheet and stock was found. A (P4) and B (S3 RGB direct) stay behind these. C (square QSPI) fails. |
| Option E risks still open | All S31 documents are pre-release (no HW guide or errata yet); IDF preview target; no reset-glitch table; module price [estimate]. |
| Per-unit cost, option E (board, parts + fab/assembly model, v0.4 BOM) | **qty 1: $730** (first build buys 2 assembled boards); **qty 2: $398**; **qty 10: $235**; **qty 100: $176** (module $7.00 / $6.00 [estimate]) (§14.8) |
| All-in per unit, option E (+ enclosure print + low-limit thermostat) | **qty 1: $850; qty 2: $518; qty 10: $335; qty 100: $256** (D fallback: $865 / $525 / $340 / $260) |
| Against Stefan's ≤ $500 all-in for one unit | **Not met at qty 1** under the cost model: fab/assembly minimums and order fees are ≈ $370 of the board figure. Two complete units from the same order come to ≈ $518 each. Question Q-C1 (§12). |
| Earlier figure given to Stefan | $55–80 parts, $80–130 per unit at qty 10. **Corrected upward**: $178 parts, $231 board, $331 all-in at qty 10 (§7). |
| VA (limit reopened until transformer ratings are known) | **v0.4 envelope (§14.6): 6.87 VA steady** at the rated 140 mA backlight, 21 dBm TX and charging (330 µF; 6.86 at 560 µF); 200 ms return 13.91 / 17.67 VA; 10 s return 7.07 / 7.24 VA. TX_CAP 15 + charge paused: 5.76 VA; screen dark as well: 3.61 VA. v0.3's 5.41 VA assumed a 70.6 mA backlight and is superseded. **SP (Caleffi ZSR106, 20 VA per panel): ≤ 4.0 VA per thermostat minus the panel load (Q-E18); SP is not qualified.** |
| Low line | Firmware alone fails an abrupt sag (6.6 / 9.5 V). **Hardware low-line shed** (backlight off, charge paused below V_bus 18.0 V; reset default) gives **+0.43 V (330 µF) / +1.60 V (560 µF)** to PF max at 17.5 VAC, at start-up, reset, abrupt and slow sag. **Revised guarantee for the lead: no PF trip at 17.5 VAC with the screen dark**; LOWPK depends on the 17.5 VAC convention (Q-E23) (§14.4). |
| Hold-up (E worst case) | Guaranteed sequence at 2.019 W with ESR: true reserve after persist **37.2 % (8.98 F) / 31.0 % (8.2 F)** vs ≥ 25 %. HA attempt is cut by the stop rule from the ready floor (best effort only). B4 allocation 1.817 J (§14.5). |
| TPS61094 / V_SYS | MODE driven by logic (forced buck with AC present). Buck 3.45 V: V_SYS 3.200–3.533 V (+50 mV to P8 3.15 V, +67 mV to 3.6 V abs max). Bypass margin and MODE change are bench items (§14.3). |
| Body-detect → ARM | **Re-drawn non-inverting** (v0.3 was inverted). Loop open to gates off ≤ 0.065 ms; to load current zero ≤ **3.19 ms** vs the 5 ms target; no break-current credit (§14.1). |

## 2. Block-by-block selection

Ratings are checked against the Gate 1 requirement named in the
"Design" column. "Count provisional" means the schematic sets the final
quantity. Prices are qty 10 / qty 100, USD, per part. Full list with
references and DNP status: `hardware/bom/bom-v0.csv`.

### 2.1 Input, protection and power

| Block | Design (Gate 1) | Chosen MPN | Key ratings | Alternate | Price | Stock / notes |
|---|---|---|---|---|---|---|
| Wall terminal J1 (plate board) | 7 positions | **WAGO 2601-3107** (lead ruling) | 3.5 mm push-in THR [datasheet not retrieved] | WAGO 2604-3107 (LCSC 0) | 8.27 / 6.57 | LCSC 25: thin (§10) |
| Plate-to-body contacts J2 | 7 circuits + 2 detect; R/C up to 2.35 A | **Mill-Max 0951-0-15-20-71-14-11-0 ×9** | 8 A at 30 °C rise, 6.4 A derated, 100k cycles, −55…+125 °C [maker web, 0951 series] | Mill-Max 0988-0-15-20-89-14-11-0 (11 A) | 1.27 | §11.2 |
| F1 | 2.5 A time-lag | Littelfuse 454 series 2.5 A (`04542.50MR`, orderable code **unverified**) | 125 V [unverified] | Bel 0697H series | 0.32 / 0.25 (0454002.MR price as proxy) | Clearing at 10–20 A prospective is the open Gate 2 SOA item |
| PTC1 | hold ≥ 0.29 A at 40 °C (single fault under the 3.0 VA cap); trips at the 1.04 A minimum short current over 5–40 °C; ≥ 60 V | **Bourns MF-MSMF035/60X** (v0.6, §16.2) | 60 V, 10 A Imax; hold 0.40 / 0.35 / 0.30 A at 0 / 23 / 40 °C; trip 0.70 A at 23 °C; R1max 1.7 Ω [MF-MSMF Rev BE 09/26] | Bourns MF-MSMF030/60X (fails the single-fault hold at 40 °C; not admitted) | 0.37 / 0.27 [E: same series price] | **§16.2**; trip vs temperature is derived, not tabulated |
| Bridge D1–D4 | ≥ 100 V Schottky | onsemi MBRA1H100T3G | 100 V, 1 A, SMA | onsemi MBRS2H100T3G (2 A, proposed in §9) | 0.21 / 0.17 | LCSC 10 545 |
| TVS_in | ≥ 45 V | Bourns SMBJ45CA | VRWM 45 V, VC ≈ 72.7 V | Littelfuse SMBJ45CA | 0.02 | |
| Master TVS | SMBJ48CA | Littelfuse SMBJ48CA | 48 V, 600 W | Bourns | 0.05 / 0.04 | |
| Output TVS ×3 | SMAJ48CA | Littelfuse SMAJ48CA | 48 V, 400 W | Bourns | 0.04 | TVS datasheets not retrieved |
| R_S | 8.2 Ω | Vishay AC03000008208JAC00 | 3 W axial | Vishay AC05 | 0.65 / 0.46 | pulse rating at schematic |
| C_bulk | 330 µF ≥ 63 V | Panasonic EEUFR1J331 | 63 V low-ESR, 10 × 20 mm | **Rubycon 63ZLJ330M10X20** (10 × 20, 5 mm pitch, low-ESR, LCSC C437643, 7896) | 0.51 / 0.39 | Panasonic LCSC 3 (§10) |
| Buck 3.5 V | ≥ 60 V in | **TI LMR38020SDDAR** | 4.2–80 V, 2 A, 40 µA Iq [SNVSC40E] | LMR38020FSDDAR (2 A FPWM; the 1 A LMR38010 is invalid for E, §3.9.11; alternate stock not checked) | 1.84 / 1.48 | 80 V clears the SMBJ45CA clamp |
| Buck inductor | — | Sunlord SWPA4030S150MT (placeholder) | 15 µH; Isat [unverified] | Coilcraft XGL4030-153MEC | 0.30 [estimate] | final at schematic |
| Hold-up | TPS61094 | **TI TPS61094DSSR** | [SLVSFH6C] | — | 2.30 / 1.89 | |
| Hold-up inductor | — | Sunlord SWPA4020S1R0NT | 1 µH [Isat unverified] | Coilcraft XGL4020-102MEC | 0.06 | |
| Cell | 15 F Ø12.5×30 | **Kyocera AVX SCCT30B156SRB** (corrected #6: was "Eaton") | 15 F **2.7 V** (corrected #6: was 3.0 V; VCHG 2.5 V stays inside the rating) | — (12 F not admitted) | 2.51 / 1.27 | authorized 1106 |
| V_SYS supervisor | 3.10 V ± 1.5 %, ≥ 300 ms | **TI TPS389001DSER** | VIT 1.15 V ± 1 % [SLVSD65A] | — | 1.28 / 1.04 | 0.1 % divider ≈ ± 1.3 % |
| VIN_OK supervisor | 3.0 V | TI TPS3840PL30DBVR | [SNVSB03E] | — | 0.63 / 0.49 | |
| Watchdog | TPS3430 | **TI TPS3430WDRCR** | [SBVS366A] | none (§10) | 2.00 / 1.64 | single source |
| V_DRV load switch | QOD | TI TPS22918DBVR | [SLVSD76C] | — | 0.35 / 0.28 | |
| Cell OV comparator | M18 | TI TLV3012AIDBVR | own 1.242 V ref [SBOS300C] | — | 1.91 / 1.56 | unaffected by Q-E2 |
| Q_CELL | P-FET | Diodes DMG2305UX-7 | −20 V | — | 0.10 | |

### 2.2 AC switches

| Block | Chosen MPN | Ratings [datasheet] | Alternate | Price | Notes |
|---|---|---|---|---|---|
| FETs ×8 | **TI CSD19538Q3A** | 100 V, 49/59 mΩ, Coss 69/90 pF, IDSS ≤ 1 µA [SLPS583B] | none admitted (CSD19537Q3 breaks the leakage budget) | 1.33 / 1.18 (reel price) | LCSC C478471 4289 at $5.35; TI direct 128. Single source (§10). |
| Drivers ×4 | **TI TPSI3050DWZR** | [SLVSGO9C] | TPSI3050QDWZRQ1 | 4.01 / 3.48 | LCSC 1091, Mouser 426, TI 23 632 |
| G–S clamp ×4 | Diodes AZ23C12-7-F | 12 V dual | — | 0.18 / 0.12 | |

### 2.3 Sensing, logic, ADC and user parts

| Block | Design | Chosen MPN | Ratings | Alternate | Price | Notes |
|---|---|---|---|---|---|---|
| External ADC | ≥ 12 ch, 12 bit, SPI | **TI ADS7953SDBTR** | 16 ch, 1 MS/s; REFP 2.0–3.0 V, 2.5 V nominal [SLAS605C] | ADS7952 | 7.85 / 5.04 | **14 used + 2 spare** (CH11, CH15, both v2-reserved); map in interface-contract §11a |
| ADC reference | **2.5 V (Q-E2 ruling)** | **TI REF3125AIDBZR** | 2.500 V ± 0.2 %, 20 ppm/K max | REF3025AIDBZR (LCSC 6), REF3325AIDBZR (10 901) | 0.87 / 0.65 | LCSC 28 112. §8. |
| TS buffers + V_OFS | ≤ 1 nA, ± 1 mV | **TI OPA4388IPWR ×2** (Q-E5 accepted) | Vos ± 8 µV, Ib ± 500 pA [SBOS777D] | — | 3.75 / 3.18 | 7 of 8 used |
| TS strings, 6 × 25 MΩ | ± 0.5 % | **Vishay MCA1206MD5004BP500 ×5 per string (30)** | 5 MΩ ± 0.1 % 25 ppm | Susumu RG3216P-5004-B-T5 | 0.34 / 0.25 | ratio 1/26 (§8) |
| TS taps ×6 | 1.00 MΩ ± 0.1 % | Vishay TNPW12061M00BEEA | | — | 0.26 / 0.20 | |
| Tap caps ×6 | 100 pF C0G | Murata GRM1885C1H101GA01D | | — | 0.10 | |
| Comparators | push-pull | TI TLV7034PWR | [SLVSE13J] | — | 1.76 / 1.44 | thresholds §8.4 |
| Hold timer | one-shot | TI SN74LVC1G123DCUR | [SCES586E] | DCTR (LCSC 1071) | 1.06 / 1.03 | |
| WDT_RST + ACF_SEEN | 2G74 | TI SN74LVC2G74DCUR | [SCES203Q] | DCTRE6 (LCSC 252) | 0.99 / 0.76 | |
| Latches ×3, gates | | SN74LVC1G74 ×3, **1G08 ×5** (+1 body-detect), 1G11 ×2, 1G04 ×2 | | | ≤ 0.37 | count provisional |
| Body-detect buffer | — | **TI SN74LVC1G17DBVR** | VT+ 1.48–1.92 V, VT− 0.89–1.20 V at 3 V [SCES351Y] | Nexperia 74LVC1G17GV | 0.05 | §11.1 |
| Detect clamp / series R | — | Nexperia PESD5V0S1BL ×2; Panasonic ERJ-P08J103V ×2 | 0.66 W anti-surge 1206 | — | 0.03 each | §11.1 |
| MISO share buffer | — | TI SN74LVC1G126DBVR (Q-E6 accepted) | | — | 0.07 | |
| Status registers ×2 | 74HC165 | TI SN74HC165PWR | [SCLS116H] | SN74LV165APWR | 0.33 / 0.26 | BODY_OK on a spare bit |
| Temp / RH | SHT4x | **Sensirion SHT45-AD1B-R2** | [datasheet not retrieved] | SHT41-AD1B-R2 | 3.45 | 25 mm from heat (§11.5) |
| Ambient light | ALS | TI OPT3001DNPR (B3 front face, centre x −31, §30) | [SBOS681C] | **Vishay VEML7700-TT on a second footprint (DNP)** | 1.95 / 1.53 | §10 |
| Presence / occupancy and approach wake (v0.9, CR-3) | 60 GHz radar + companion | **Acconeer A121-001-T&R** (U110, chip-down on B17, centre (+31, −45.1)) with **ST STM32L431CBU6** (U111) running Acconeer RSS; §31 (the PIR was removed by CR-3, no footprint, no fallback; §28–§30 are history) | A121 DS v1.8; presence (any detection, maximum sensitivity) and in-front screen wake ≤ 1.5 m; island DARK 17.18 mW / AWAKE 2.96 mW on VBUCK; H-RAD-REG before RF operation | A121: none (single source, deep stock); U111: STM32L431CBT6 second footprint | 11.66 + 5.16 (@10) | Mouser 24,427 / Newark 24,774 (2026-12-13) |
| Backlight | boost LED driver | TI TPS61169DCKR | [SNVSA40B] | TPS61160ADRVR | 0.49 / 0.38 | Newhaven LED 6.1 V / 140 mA |
| Recovery button | side-actuated | **Alps Alpine SKRTLAE010** | side push 4.5 × 3.4 × 3.3 mm, 1.63 N, 100k cycles, −40…+90 °C [distributor listing] | Panasonic EVQP7C01P (second footprint) | 0.14 / 0.12 | §11.4 |
| Antenna | — | **Taoglas FXP73.07.0100A** (U.FL flex) | 2.4 GHz [datasheet not retrieved] | Molex 1461530050 (2.4/5 GHz flex, 34.9 × 9 mm, LCSC 43) | 6.75 | §11.3 |
| Debug | isolated | Tag-Connect TC2030 footprint | | | 0 | unchanged |

## 3. Display and MCU trade study

### 3.1 Requirement and what changed

UX (§2): square, 3.5–4", 480×480 class, capacitive touch, ≥ 300 cd/m²
(400 preferred), smooth dimming. Gate 1 baseline: S3 + QSPI 480×480 panel
with on-panel frame memory. v0 showed that panel does not exist at 3.5–4"
(Sitronix ST77903/16/22, Solomon SPD2010 datasheets; table kept in §3.5).
Per the lead (#3): design risk, availability, VA and screen quality are
weighed above cost; the ≤ $500 target is a ceiling, not a driver.

**Panels from approved makers.** No 720×720 4" panel from Newhaven, Focus
LCDs, Riverdi, Winstar, Raystar or Crystalfontz was found, so v0's 720×720
recommendation (a Waveshare-class panel) is **withdrawn under the quality
rule**. All options below use 4" 480×480 IPS glass:

| Panel | Interface | Data | Source |
|---|---|---|---|
| **Newhaven NHD-4.0-480480AF-ASXP-CTP** | 18/24-bit RGB + 3-wire SPI init, ST7701SN; CTP FT5426G on 6-pin 1.0 mm | 850 cd/m² typ (595 min) at 140 mA; LED 5.4/6.1/6.8 V at 117/140/168 mA; VDD 2.5–3.6 V, IDD 39 typ / 59 max mA; CTP 15.85 mA; 77.86 × 81.84 × 4.15 mm, active area 71.86 × 70.18 mm (CTP VA 72.86 × 71.18; v0.7 fix), EMI shield; 40-pin 0.5 mm FFC (Molex 5051104091); −20…+70 °C; $45.88 list, "Low Stock" | [datasheet: spec rev "-" 09/03/2025] |
| Newhaven NHD-4.0-480480AF-MSXP-CTP | MIPI-DSI 2-lane, same glass; 24-pin Molex 524352471 | as above | [datasheet: spec rev 1 02/18/2026] |
| **Crystalfontz CFAF480480A0-040TC** | RGB + SPI init (ST7701S), CTP; 45-pin FPC; LED 15 V 40 mA | $42.81 / 34.81 / 32.02 at qty 1/10/100; 410 in stock (Crystalfontz) | [datasheet: rev A0 2020-09-29] |

### 3.2 The four options

- **A — ESP32-P4NRW32X + ESP32-C6-MINI-1U-H4, Newhaven MSXP (MIPI).**
  P4 has 55 GPIO: no pin pressure. DSI streams from in-package PSRAM. BLE
  and Wi-Fi move to the C6 over ESP-Hosted (SDIO).
- **B — ESP32-S3-WROOM-1U-N16R8 + Newhaven ASXP RGB, MCU streams the frame.**
  Non-safety lines on a TI TCA6408A expander (lead's rules).
- **C — ESP32-S3 + smaller QSPI frame-memory panel.** Gate 1 architecture.
- **D — ESP32-S3-WROOM-1U-N16R2 + Bridgetek BT817Q + Newhaven ASXP RGB.**
  The BT817 (EVE) holds the whole 480×480 frame in its 1 MB RAM_G, drives
  the RGB timing itself and is reached over QSPI on the existing §4 pins.
  This restores the Gate 1 property "display has its own frame memory",
  keeps the S3 and its GPIO map, and removes PSRAM-bandwidth and flash-stall
  risk. Existence proof of the panel + EVE combination: Crystalfontz
  CFA480480E0-040TW (a 4" 480×480 module with an on-board EVE) [maker web].

### 3.3 Pin closure

ESP32-S3-WROOM-1/1U exposes IO0–IO21 and IO35–IO48: **36 GPIO** on N16R2;
octal PSRAM (N16R8) takes IO35–37: **33 GPIO** [datasheet: WROOM-1/1U v1.8].
Both counts include the four strapping pins (0, 3, 45, 46), USB (19, 20) and
UART0 (43, 44).

Direct pins the Gate 1 design needs on every S3 option (safety lines stay
on direct non-strapping GPIO): 9 safety (REQ_W1/Y1/G/M, ARM_SET, WDI,
CLR_GAP, RUN_HOLD, CLR_WDR) + AC_FAIL + SPI3 SCK/MOSI/MISO + ADC_CS +
STAT_LD + I²C SDA/SCL + BL_PWM + CHG_INH = **19** (18 if STAT_LD is derived
from ADC_CS in logic).

| Option | Display pins | Other pins | Total | Available | Closes? |
|---|---|---|---|---|---|
| A (P4) | DSI is dedicated PHY pins; I²C touch | 19 + touch/ALS etc. (PIR pin: history, removed by CR-3; radar pins in §31) | — | 55 | **yes**, ample |
| B, RGB565 HV (16 data + PCLK + HSYNC + VSYNC; DE unused) | 19 | 18 | 37 | 33 | **no** |
| B, RGB565 DE-only (16 + PCLK + DE), N16R8 | 18 | 18 | 36 | 33 | **no** |
| B, RGB565 DE-only, N16R2 (quad PSRAM) | 18 | 18 | 36 | 36 | yes, **0 spare**, uses all straps + USB + UART0; DE-only unverified on ST7701S |
| B, RGB444 HV (12 + PCLK + HS + VS), N16R8 | 15 | 18 | 33 | 33 | yes, **0 spare**, uses all straps + USB + UART0; 4096 colours |
| C (QSPI) | 6 | 19 + 6 non-safety | 31 | 36 | yes (v0 §4) |
| **D (BT817 QSPI)** | 6 QSPI + EVE_INT + EVE_PD_N + ST7701 CSX/RST | 19 + 4 | 36 incl. 4 strap/USB/UART test-only pins | 36 | **yes**, map in §4; 0 spare GPIO, 6 spare 165 bits |

On B the expander (TCA6408A, RESET tied to system reset, all I/O inputs at
reset with external pull-downs) carries touch INT/RST, PIR (history; superseded by CR-3, no PIR in any variant, §31), ALS INT,
backlight enable, recovery-button sense and panel reset. The ST7701 3-wire
init SPI is bit-banged on RGB data pins before the RGB peripheral starts
(Espressif's ST7701 example pattern).

**DE-only timing [datasheet: ESP-IDF v6.1.1 `esp_lcd_rgb_panel` source and
API docs, accessed 2026-12-11].** `esp_lcd_rgb_panel_config_t` accepts
`hsync_gpio_num` and `vsync_gpio_num` = −1 (the driver then emits no sync)
and `de_gpio_num` = −1 for HV mode. **Whether the ST7701S runs in DE-only
mode is not stated in its datasheet (V1.4) or the Newhaven spec: unverified.**
HV mode is confirmed by both.

### 3.4 Trade table

VA uses Gate 1 §2.2 (bound 1.946 W → 4.26 VA, slope ≈ 1.97 VA/W) with the
real Newhaven panel (§3.7). Costs: board per unit, parts + fab/assembly
model (§7); qty 1 buys two assembled boards.

| | **A** P4 + C6 + MIPI | **B** S3 RGB direct | **C** S3 small QSPI | **D** S3 + BT817 + RGB | **E** S31 RGB direct (§3.9) |
|---|---|---|---|---| ---|
| Pin closure | yes (55 GPIO) | **no** at RGB565 on N16R8; yes only as RGB444 or DE-only N16R2 with 0 spare | yes | **yes**, 0 spare GPIO | **yes, 2 spare** (§3.9.3) |
| Frame memory (Gate 1 property) | no (PSRAM streaming) | no (PSRAM streaming) | yes | **yes** (BT817 RAM_G) | no (PSRAM frame buffer) |
| PSRAM / bus load | DSI from 32 MB in-package PSRAM; P4 has DMA2D | 480×480×2 B × 30–34 Hz = **13.8–15.6 MB/s** continuous; flash writes (OTA, NVS) stall the panel unless `CONFIG_SPIRAM_XIP_FROM_PSRAM`; bounce buffers + `CONFIG_LCD_RGB_RESTART_IN_VSYNC` needed | QSPI writes only on change | QSPI writes only on change; no PSRAM framebuffer | 27.6 MB/s at 60 Hz = 5.5 % of 500 MB/s raw octal DDR; separate flash and PSRAM MSPI (no flash stall [claimed]) |
| Wi-Fi/BLE coexistence | Wi-Fi + BLE on C6; SDIO link adds latency | S3 single 2.4 GHz radio time-shares Wi-Fi/BLE (unchanged from Gate 1); PSRAM contention with Wi-Fi buffers is a known RGB-panel issue | unchanged from Gate 1 | unchanged from Gate 1 | one RF path time-shared by Wi-Fi/BLE/802.15.4 [IDF-COEX]; Wi-Fi + BLE stable |
| ΔP vs Gate 1 panel budget, worst | +0.73 W (+0.33 P4/C6 +0.40 panel) | +0.48 W (+0.08 RGB +0.40 panel) | ≈ 0 | +0.50 W (+0.10 BT817: Icc 30 mA [datasheet BRT_000302 v1.1] +0.40 panel) | +0.60 W (+0.08 RGB +0.12 radio +0.40 panel) |
| VA worst / typical | **5.70 / 5.28** | **5.21 / 4.79** | ≈ 4.26 | **5.25 / 4.83** | **5.45 / 5.03** |
| VA with backlight capped to half + CHG_INH | 4.89 (fails) | 4.40 | — | **4.45** | 4.65 (fails); 4.15 only with a TX cap (Q-E11) |
| Board cost per unit, qty 1 / 10 / 100 | $730 / $233 / $174 | $704 / $224 / $167 | $653 / $186 / $127 (placeholder panel) | **$721 / $231 / $174** | $705 / $226 / $169 (module price [estimate]) |
| Stock (2026-12-11) | **P4: 0** (LCSC + authorized); Molex 24-pin: 0 | S3 N16R8 9710; panel "Low Stock" + Crystalfontz 410 | n/a | S3 N16R2 1269 (N16R8 9710 same footprint); BT817Q-T: Newark 80, Bridgetek direct (LCSC 0); panel as B | **no S31 module seen in stock**; WROOM-1U not listed at LCSC |
| Design risk | **high**: chip-down QFN-104, P4 datasheet v0.7 pre-release, external DC-DC + 2.5 V PHY supply, 4-layer fan-out | medium-high: 0 spare pins, bandwidth and flash-stall behaviour, RGB444 banding or unverified DE-only | low electrically, but **fails UX** | **medium**: one extra VQFN-64; well-trodden (Bridgetek + Crystalfontz/Riverdi ship EVE modules); datasheet read; 0 spare GPIO | **medium-high now**: all S31 docs pre-release, no HW guide or errata, IDF preview; module (not chip-down) |
| Panel (approved maker, MPN, datasheet) | Newhaven MSXP, spec rev 1 | Newhaven ASXP, rev "-"; Crystalfontz CFAF480480A0-040TC | **none found** from an approved maker | Newhaven ASXP; Crystalfontz second footprint | Newhaven ASXP; Crystalfontz second footprint |
| Screen quality | 480×480 24-bit, 850 cd/m² | 480×480; RGB444 = 4096 colours (visible banding on gradients) or 16-bit if DE-only works | ≤ 400×400 at ≤ 3.4" | **480×480 24-bit**, 850 cd/m²; EVE does anti-aliased widgets and smooth PWM | 480×480 RGB565 (65k colours) at ≈ 60 Hz, 850 cd/m² |
| Face size | 4" panel → 101–109 mm face (P40 class) | same | 3.5" → 100 mm (P35) | same as A/B | same as A/B/D |

### 3.5 Option C: why it fails

| Controller | Frame memory | Max resolution | 3.5–4" square glass from an approved maker? |
|---|---|---|---|
| Sitronix ST77903 (P0.5) | none | 400×480 | no |
| Sitronix ST77916 (V1.0) | yes | 360×390 | no |
| Sitronix ST77922 (V0.1) | yes | ≤ 400×400 | no |
| Solomon SPD2010 (rev 0.50) | yes | 454×454 | no |

C breaks UX 480×480 and has no approved-maker MPN. Its BOM line is a
placeholder ($12 / $9 [estimate]) for cost comparison only.

### 3.6 Option D (documented fallback; was the v0.2 recommendation)

**v0.3:** Stefan made E the baseline (§3.9.13). This section is kept as
the fallback design. The VA figures in condition 1 are superseded by
§3.9.9, and the "half backlight ≥ 300 cd/m²" claim is wrong (Q-E14).

**Option D: ESP32-S3-WROOM-1U-N16R2 + Bridgetek BT817Q-R + 12 MHz crystal
(Abracon ABM8-12.000MHZ-B2-T) + Newhaven NHD-4.0-480480AF-ASXP-CTP**,
Crystalfontz CFAF480480A0-040TC on a second footprint.

Why: it is the only option that keeps Gate 1's frame-memory property and
the S3 safety pin map, closes pins without touching a safety line, gives
24-bit colour at 480×480, and carries less design risk than a chip-down
pre-release P4. It costs about the same as B.

Conditions (each is open, §12):

1. **VA.** 5.21 VA worst case with the real panel (time-domain model,
   §3.9.9; the earlier 5.25 came from the linear estimate). The earlier
   "4.45 VA with a half-backlight cap, still ≥ 300 cd/m²" was **wrong**.
   Half of the budgeted 70.6 mA is 150 min / 214 typ cd/m², below the UX
   floor (Q-E14).
2. **BT817 stock.** Datasheet now read [datasheet: Bridgetek BT817/8
   BRT_000302 v1.1, Clearance BRT#154, via Crystalfontz
   `https://www.crystalfontz.com/controllers/uploaded/DS_BT817_8.pdf`]:
   VQFN-64 9 × 9 mm; 1 MB RAM_G; RGB 565/666/888 output with programmable
   HSYNC/VSYNC timing; external 12 MHz crystal with PLL (system clock
   60 MHz); internal 1.2 V regulator (VOUT1V2 → VCC1V2, 0.1 µF + 1 µF);
   VCC 3.0–3.6 V, VCCIO 1.8/2.5/3.3 V; Icc 30 mA operating, 3.6 mA standby,
   0.2 mA power-down; −40…85 °C. **The capacitive touch host supports
   FocalTech (I²C 0x38) and Goodix controllers, so the FT5426G works on
   the EVE touch host** and the MCU needs no touch pin. PD_N is the
   power-down/reset input (drives the §4 EVE_PD_N plan). BT818 shares the
   pin-out but has a resistive touch host only, so it is **not** an
   alternate. **BT817Q stock (Q-E8, resolved 2026-12-11, lead's Octopart
   check):** BT817Q-T (tray) at Newark (authorized) has 80 in stock at
   $10.41 for one, and Bridgetek sells direct at $5.90 for 1–24. LCSC
   has 0. The BOM now lists BT817Q-T, with BT817Q-R (reel, same part) as
   the alternate.
   Alternate if BT817Q stays unavailable: the Crystalfontz
   CFA480480E0-040TW module (§3.8), which carries its own BT817.
3. **Panel stock.** Newhaven shows "Low Stock"; Crystalfontz is the
   second footprint.

**Stale-image rule (Gate 1).** Unchanged in effect: WDO drives EVE_PD_N low
(BT817 powered down, RGB outputs stop) and the backlight-enable and
BL_PWM pull-downs turn the LED off; the panel is reset through PANEL_RST.
Firmware must not light the backlight before the first frame.

### 3.7 VA calculation with the real panel [calculated]

Gate 1 budgeted the panel + backlight at 0.33 W. Newhaven ASXP at
300 cd/m² (worst case 595 cd/m² min at 140 mA → 70.6 mA needed): LED
70.6 mA × 5.8 V = 0.41 W, ÷ 0.85 driver efficiency = 0.48 W; VDD 59 mA ×
3.3 V = 0.195 W; CTP 15.85 mA × 3.3 V = 0.052 W. Total 0.73 W → **+0.40 W**
worst (+0.19 W typical; +0.56 W at 400 cd/m²).

| Option | Worst case | Typical | − CHG_INH (0.17 W) | Backlight cap ½ + CHG_INH |
|---|---|---|---|---|
| B | 5.21 VA | 4.79 VA | 4.87 VA | 4.40 VA |
| D | 5.25 VA | 4.83 VA | 4.91 VA | 4.45 VA |
| A | 5.70 VA | 5.28 VA | 5.36 VA | 4.89 VA |

### 3.8 Widened panel survey (Stefan, #3, 2026-12-11)

Stefan's scope change: the panel need not be square or 480×480, and no
premium for an unusual resolution. A square face is still the UX
preference; a rectangular panel in a square face is acceptable if hw-ux
agrees. Makers checked: Newhaven, Crystalfontz, Winstar, Riverdi, Focus
LCDs and Raystar. **Riverdi and Focus LCDs returned HTTP 403 and the
Raystar catalogue URL returned 404 to automated retrieval on 2026-12-11,
so those three are not covered** apart from the Riverdi parts listed at
LCSC (RVT43HLTNWC00, 4.3" 480×272 CTP, $142.97, stock 0).

**How the columns are computed.**
- **VA** [calculated] uses the §3.7 method: brightness held at 300 cd/m²
  against the datasheet *minimum* luminance, LED driver efficiency 0.85,
  maximum logic and touch current. ΔP is measured against the Gate 1
  panel budget of 0.33 W, and VA = 4.26 + 1.97 × ΔP. The BT817 adds
  +0.10 W and an RGB stream on the S3 adds +0.08 W. Rows marked
  [estimate] are missing a minimum luminance or a logic current in the
  datasheet that was read, and assume minimum = 0.8 × typical luminance
  and 30 mA logic current.
- **Cost** is the panel price at qty 1 / 10 from the maker, and the board
  cost per unit at qty 1 / 10. The board figure is option D's modelled
  board cost (§7) adjusted by the price difference [calculated, not
  re-run through `bom_totals.py`].
- **Face** is the smallest face that fits the panel outline plus about
  6 mm a side [estimate]. hw-mechanical owns the real number; their 4"
  figure is 101–109 mm.
- **Pins close** refers to the §3.3 count: 19 direct pins plus the
  display pins, against 36 GPIO on N16R2 or 33 on N16R8.

| # | Panel: maker, MPN, datasheet | Size, resolution, glass | Interface → S3 path | S3 pins close? | VA worst (300 cd/m²) | Stock 2026-12-11 | Panel $ qty 1 / 10 | Board $/unit qty 1 / 10 | Design risk | Face forced |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Newhaven NHD-4.0-480480AF-ASXP-CTP** (spec rev "-" 09/03/2025) | 4.0" 480×480 IPS, 595 min / 850 typ cd/m², FT5426G | RGB + 3-wire init → **BT817** (option D) | **yes** (36/36) | **5.25** [calculated] | Newhaven "Low Stock" | 45.88 / 45.88 | 718 / 230 | medium (BT817 VQFN-64) | square, 101–109 mm (mech) |
| 2 | Crystalfontz CFAF480480A0-040TC (rev A0 2020-09-29) | 4.0" 480×480 IPS, CTP | RGB → BT817 (D, second footprint) | yes | ≈ D [luminance min not read] | Crystalfontz 410 | 42.81 / 34.81 | 714 / 218 | medium | square, 101–109 mm |
| 3 | Newhaven NHD-4.0-480480AF-ASXP-CTP direct | as 1 | RGB on S3 (option B) | only RGB444, or DE-only N16R2 [unverified] | 5.21 | as 1 | as 1 | 704 / 224 | medium-high | square, 101–109 mm |
| 4 | Newhaven NHD-4.0-480480AF-MSXP-CTP (spec rev 1 02/18/2026) | as 1 | MIPI-DSI → **P4 + C6** (option A) | n/a (P4, 55 GPIO) | 5.70 | panel Low Stock; **P4 0**; Molex 24p 0 | 45.88 / 45.88 | 730 / 233 | **high** | square, 101–109 mm |
| 5 | 4" 720×720 MIPI | — | P4 | — | — | **none from an approved maker** | — | — | — | — |
| 6 | **Crystalfontz CFAF480272H0-043SC** (datasheet doc 4930, read) | 4.3" 480×272 IPS, 850 typ cd/m², CTP; LED 40 mA at 16.2–21 V | RGB → **BT817** (same D board, different FFC) | **yes** (as D) | ≈ 4.97 [estimate] | **Crystalfontz 455** | 33.85 / 32.82 | 705 / 216 | medium (as D) | rectangle in a square face ≈ 115–120 mm [estimate] |
| 7 | Crystalfontz CFAF480272H0-043SC direct | as 6 | RGB on S3 | as row 3 (same pin count at 16 bpp) | ≈ 4.93 [estimate] | as 6 | as 6 | ≈ 692 / 211 | medium-high (as B) | ≈ 115–120 mm |
| 8 | Newhaven NHD-4.3-480272EF-ASXP-CTP (spec read) | 4.3" 480×272 IPS, 656 min / 1000 typ, SC7283 (DE mode supported), FT5426G; IDD 56 mA max | RGB → BT817 | yes | 5.40 [calculated] | Newhaven (stock not retrieved) | **price not retrieved** | — | medium | ≈ 115–120 mm |
| 9 | Newhaven NHD-4.3-800480CF-ASXP-CTP (spec rev 11 05/18/2026) | 4.3" 800×480 IPS, 816 min / 1020 typ, EK79716B; **IDD 240 mA max** | RGB → BT817 (RAM_G holds 768 KB at 16 bpp) | yes | **6.37** [calculated] | "Low Stock"; LCSC non-CTP 0 | 54.10 / — | 726 / 238 | medium, fails VA badly | ≈ 115–120 mm |
| 10 | Winstar WF43XSWAGDNG0 [maker web table; datasheet PDF linked, not read] | 4.3" 800×480 IPS, 900 cd/m², PCAP, HX8264 | RGB → BT817 | yes | not computed | not retrieved | not retrieved | — | medium | ≈ 115–120 mm |
| 11 | Newhaven NHD-4.3-800480FT-CSXP-CTP / -480272FT- (FT813 EVE modules; spec rev 8 09/16/2026) | 4.3" 800×480 or 480×272, 1020 / 1000 typ; backlight 3.3 V 520 mA full | SPI/QSPI to the module's own FT813 | yes (as C) | ≈ 5.11 [estimate] | "Low Stock" | 75.14 / 74.76 (list) | 741 / 254 | **low** electrically (no chip-down EVE), but **16 mm thick** | ≥ 125–130 mm wide (120.6 mm module) + depth |
| 12 | Crystalfontz CFA480480E0-040TW (BT817 module; release 2025-01-29) | 4.0" 480×480 IPS; **300 typ cd/m² with touch** | QSPI to the module's BT817 | yes (as C) | 5.42 (full backlight needed) | **Built to Order** | 104.08 / 101.11 | 770 / 281 | low electrically; **fails ≥ 300 cd/m² min** | square, ≈ 98–101 mm (86 × 86 mm module) |
| 13 | Crystalfontz CFA800480E0-043SC / CFA480272E0-043SC (BT817 modules) | 4.3", IPS 850 typ | QSPI to module | yes | ≈ 5.23 [estimate] | **Built to Order** | 91.13 / 88.22; 69.98 / 67.74 | 763 / 266; 741 / 245 | low electrically | ≈ 115–120 mm |
| 14 | Crystalfontz CFAF320480C7-035TC (release 2023-06-30) | 3.5" 320×480, **TN**, 250 min / 300 typ cd/m², 6 o'clock, 70°/50°; FT5436 CTP | SPI (ILI9488, on-glass frame memory) direct on S3 | **yes** (as C, ≥ 5 spare) | 4.69 (at full backlight; cannot reach 300 min) | **Crystalfontz 98** | 40.35 / 39.19 | 681 / 215 | low; **fails UX** (TN, brightness) | portrait 55.5 × 85 mm → ≈ 97–100 mm square [estimate] |
| 15 | Winstar WF35UTYAIDNN0 [maker web table; datasheet not retrieved] | 3.5" 320×480 **IPS**, 600 cd/m², ILI9488; **no touch** in this MPN; a CTP variant was not identified | SPI direct on S3 (or RGB → BT817) | yes | ≈ 4.3–4.6 [estimate] | not retrieved | not retrieved | ≈ 670 / 200 [estimate] | low, **not qualified** | ≈ 97–100 mm square [estimate] |
| 16 | Winstar WF40ETWAA6DNN0 [maker web table] | 4.0" 480×480 IPS, 500 cd/m², ST7701S SPI + RGB, **no touch** | RGB → BT817 | yes | not computed | not retrieved | not retrieved | — | medium; needs a separate CTP | 101–109 mm |

**Notes on the table.**
- **3.5" SPI (rows 14–15): the only class near 4.5 VA with no cap.**
  - It closes the S3 pins with no RGB and no BT817, which is the Gate 1
    architecture, and the panel fits a face of about 100 mm.
  - Two costs:
    - **ILI9488 SPI is 18 bits per pixel only.** A full frame is 461 KB:
      about 9 fps at 40 MHz and about 4 fps at 15 MHz [calculated]. The
      ILI9488 serial-clock limit was not re-read [unverified]. Partial
      updates suit a thermostat UI, but full-screen transitions would be
      visibly slow.
    - **No approved-maker part is qualified.** The Crystalfontz part
      fails UX (TN, 250 cd/m² minimum). The Winstar IPS part has no
      capacitive-touch variant identified, and its datasheet and stock
      were not retrieved.
  - No 3.5" 320×480 IPS ST7796 panel from an approved maker was found;
    Newhaven makes no 3.5" 320×480 panel.
- **4.3" 480×272 is the common, cheap, well-stocked class.** Row 6 is
  datasheet-read, and Crystalfontz holds 455. Its VA is lower than the
  4" panel's because the glass is efficient (850 cd/m² from 40 mA), but
  it still exceeds 4.5 VA uncapped. Its width forces the largest face of
  the RGB panels.
- **800×480 (rows 9, 10, 13)** is not worth it here. Newhaven's glass
  draws 240 mA of logic current, and the pixel density gains nothing at
  thermostat viewing distance.
- **Ready EVE modules (rows 11–13)** remove the chip-down BT817 risk but
  are built to order, cost $25–70 more, and are either dimmer (row 12) or
  16 mm deep (row 11).

**Recommendation.**
1. **First choice: option D unchanged.** S3-N16R2 + BT817Q + Newhaven
   NHD-4.0-480480AF-ASXP-CTP, with the Crystalfontz CFAF480480A0-040TC as
   a second footprint.
   - It is the only path with square 480×480, 24-bit colour, frame memory
     and a closed safety pin map.
   - The BT817 datasheet is now read and confirms the FT5426 touch host.
   - BT817Q is stocked at an authorized source: Newark has 80 BT817Q-T,
     and Bridgetek sells direct at $5.90 (Q-E8 resolved; §3.6).
   - VA is 5.25 uncapped and 4.45 with the half-backlight cap plus
     CHG_INH (Q-E7).
2. **Fallback: the same D board with the Crystalfontz CFAF480272H0-043SC
   4.3" 480×272.**
   - It covers the 4" panels' "Low Stock" risk with a datasheet-read,
     in-stock, common-resolution panel.
   - Only the panel FFC footprint and the BT817 timing registers change;
     the MCU, pin map and firmware architecture stay the same.
   - It needs hw-ux to accept a rectangular window and hw-mechanical to
     accept a face of about 115–120 mm (Q-U1, Q-M8).
3. **If the lead rules that VA cannot be met with a cap:** qualify a 3.5"
   320×480 IPS SPI panel with capacitive touch from an approved maker
   (Winstar first: ask for a CTP variant of WF35UTYAIDNN0) and revert to
   the Gate 1 QSPI/SPI architecture. That gives up square 480×480 and
   smooth full-screen animation.
4. **Not recommended:**
   - A — the P4 has no stock, and the part is high-risk chip-down.
   - B — RGB444 or unverified DE-only timing.
   - 800×480 — VA.
   - EVE modules — built to order, depth or brightness.
   - 720×720 — no approved-maker part.

### 3.9 Option E: ESP32-S31 driving the RGB panel directly — **baseline** (Stefan, #3)

**v0.3: E is the baseline** (Stefan, #3 comment 7632669609; §3.9.13).
§3.9.1–3.9.8 are kept as the v0.2 assessment. Where they conflict with
§3.9.9–3.9.13, the later sections win: the VA, stock and switch
conditions are superseded.

Brief: #3 comment 7632172561. An ESP32-S31 module drives the same 4"
480×480 RGB panel itself: no BT817, touch on the MCU's I²C. IDF
preview-only support is a schedule risk, not a blocker. **D stays the
fallback until E is shown to be at least as good.** Same quality and
budget rules.

**Sources** (all accessed 2026-12-11; every Espressif S31 document is
marked PRELIMINARY):
- [S31-DS] *ESP32-S31 Series Datasheet* **pre-release v0.6**,
  `documentation.espressif.com/esp32-s31_datasheet_en.pdf`
- [S31-W1] *ESP32-S31-WROOM-1 & WROOM-1U Datasheet* **pre-release v0.5**,
  `documentation.espressif.com/esp32-s31-wroom-1_wroom-1u_datasheet_en.pdf`
- [S31-W3] *ESP32-S31-WROOM-3 & WROOM-3U Datasheet* **pre-release v0.7**
- [S31-TRM] *ESP32-S31 Technical Reference Manual* **pre-release v0.2**
- [IDF-RGB] ESP-IDF `latest` docs for esp32s31, *RGB Interfaced LCD*;
  [IDF-COEX] *RF Coexistence* — `docs.espressif.com/projects/esp-idf/en/latest/esp32s31/…`
- **Not published yet** (URL redirects): the ESP32-S31 *Hardware Design
  Guidelines* and *SoC Errata*.

#### 3.9.1 Module choice and availability (deliverable 1)

| MPN | Antenna | Flash / PSRAM | Size (mm) | Fit here | Stock / price, 2026-12-11 |
|---|---|---|---|---|---|
| **ESP32-S31-WROOM-1U-N16R16V** (recommended for E) | U.FL ("first generation"; U.FL / MHF I / AMC compatible) | 16 MB quad / 16 MB octal in package | **18.0 × 20.5 × 3.2** | same zone as the S3-1U (18 × 19.2); the only 1U variant | **Not listed** at LCSC/JLC; Digi-Key 403, Mouser and Arrow gave no machine-readable result → **unverified** |
| ESP32-S31-WROOM-1-N16R16V (footprint-compatible alternate) | PCB | as above | 18.0 × 25.5 × 3.1 | same pad pattern per [S31-W1] pin diagram; needs an antenna keepout instead of the flex | LCSC C55371224 listed, **stock 0** |
| ESP32-S31-WROOM-3U-N16R16V | U.FL | as above | 22.0 × 24 × 3.5 | larger, different footprint: **not** an alternate | LCSC C9900343060, stock 0 |
| ESP32-S31NRV16 (bare chip) | — | — | QFN-80 8 × 8 | chip-down: rejected (same reasoning as A) | LCSC C55601453 $5.80, stock 0; the lead saw the chip at Digi-Key/Mouser at about $4.4 sample |

**Availability flag (all S31 parts):** no S31 module was seen in stock
at any source we could read. LCSC lists the S31 family at stock 0; WROOM-1U
is not listed at all. **NRND/EOL status:** none shown, which is expected
for a new part. **Price:** the BOM uses **$7.00 at 10 / $6.00 at 100
[estimate]**, based on the LCSC listings for WROOM-3-N16R16V ($6.08) and
the bare NRV16 ($5.80), both at stock 0. The quality rule is met: maker
datasheet, authorized channel. But the parts can't be bought today.

#### 3.9.2 Datasheet facts (deliverable 2)

| Item | Fact | Source |
|---|---|---|
| CPU | dual-core RISC-V up to 320 MHz + LP RISC-V | [S31-DS] |
| Memory | 512 KB SRAM; PSRAM **in package only, 8-bit DDR at 250 MHz** (≈ 500 MB/s raw); flash external on dedicated SPI0/1 pins (no numbered GPIO lost); **two MSPI controllers, "concurrent access to flash and PSRAM"** | [S31-DS] §1, features |
| GPIO | **54 on the module**: IO0–25, IO33–40, IO42–61 (no IO26–32, which are flash, and no IO41) | [S31-W1] pin table |
| Straps | GPIO60/61 boot mode (both internal pull-up; 61 = 1 → SPI boot); GPIO60 also ROM log; **GPIO36 = VDD_SPI voltage** (must be 1 for 3.3 V flash with default eFuse); **GPIO37 = JTAG source, ignored with default eFuse**; strap hold 3 ms after CHIP_PU | [S31-DS] Ch. 3, Tables 3-4/3-7 |
| Restricted (P3) | 33/34 USB Serial/JTAG; 54–57 JTAG (MTDO/MTCK/MTDI/MTMS); 58/59 UART0; 36/37/60/61 straps | [S31-DS] §2.3.4, Table 2-8 |
| Reset state | **no pin has an output enabled or a pull-down at reset**; 60/61 pull-up; 33/34 USB pull-up; others IE only or floating | [S31-DS] Table 2-1 |
| Reset glitches | **v0.6 has no glitch table** (the S3 datasheet has one) → [unverified]; the safety lines keep their 10 k pull-downs and the hardware ARM gate | — |
| SDIO pins IO20–25 | separate VDDPST_SD domain from an internal LDO, **3.3 V after reset**, can be set to 1.8 V | [S31-DS] Table 2-11 |
| LCD | LCD_CAM: 8/16/24-bit parallel; RGB / i8080 / MOTO6800; GDMA-AXI from internal or external memory. Clock source XTAL, PLL_F160M or APLL. **No maximum pclk in the datasheet or TRM**; [IDF-RGB] recommends **pclk < 40 MHz at 16-bit** (< 80 MHz at 8-bit). Dedicated IOMUX pads: DATA0–15 = 8–19, 33, 34, 35, 36; PCLK 40, DE 43, HSYNC 44, VSYNC 45. **The driver falls back to the GPIO matrix if any pin differs** | [S31-DS] Table 2-2; [S31-TRM] Ch. 24; [IDF-RGB] |
| PSRAM bandwidth for 480×480 RGB565 | 60 Hz: 27.6 MB/s = **5.5 % of the 500 MB/s raw**; [IDF-RGB] says CPU and EDMA share the PSRAM bandwidth **half each**, so 11 % of the EDMA half; 30 Hz: 13.8 MB/s | [calculated] |
| ADC | two 12-bit SAR ADCs, up to 16 channels; ADC2 works alongside Wi-Fi. **Not used**: the Gate 1 external ADS7953 stays (thresholds §8 unchanged) | [S31-DS] |
| Supply | VDD33 3.0–3.6 V; **external supply ≥ 0.6 A** (S3 module: 0.5 A) | [S31-W1] Table 6-2 |
| Radio current, peak at 3.3 V | Wi-Fi TX 11b 21 dBm **377 mA**, 11g 18 dBm 297, 11n HT20 MCS7 18 dBm 299, HT40 17 dBm 300; RX 110–117 (module 119.5 HT40). BLE 20 dBm 340, 11 dBm 225. 802.15.4 19 dBm 310, 13 dBm 230. **S3 for comparison: 11b 21 dBm 340, RX 88–91** | [S31-DS] Tables 5-5…5-8; [S31-W1] Table 6-4; S3 v2.2 Table 5-7 |
| CPU current | modem-sleep, dual-core CoreMark: 91 mA at 320 MHz, 74 at 240 MHz; **S3** dual 128-bit at 240 MHz 91.7 mA → same class | [S31-DS] Table 5-9; S3 v2.2 Table 5-9 |
| Sleep | light-sleep 1 mA (GPIOs Hi-Z, supplies on); deep-sleep 12 µA | [S31-DS] Table 5-10 |

#### 3.9.3 Pin map (deliverable 3)

> **Superseded by §14.7 (v0.4):** DCX added on GPIO43, GPIO37 is a reserved strap, 0 spare GPIO, 4.7 kΩ I²C, 4-line init.

Rules: the 9 safety lines go on **P2 HP-domain pins with no strap, LCD-IOMUX,
JTAG, USB or UART function**; the RGB bus uses the LCD pads where it can.
A pure-IOMUX RGB565 bus needs 33/34 (USB) and 36 (VDD_SPI strap), so **the
bus goes through the GPIO matrix**. That works at 25 MHz, within [IDF-RGB]'s
< 40 MHz at 16-bit, and the S3 has no LCD IOMUX at all. **Panel mode: HV**
(Newhaven: HS + VS always used; DE ignored in HV mode).

| GPIO | Signal | Dir | Ext. pull | Note |
|---|---|---|---|---|
| 42 / 46 / 47 / 48 | REQ_W1 / REQ_Y1 / REQ_G / REQ_M | out | 10 k down | safety; VDDPST_3; no strap, LCD, JTAG or USB function |
| 49 / 50 / 51 / 52 / 53 | ARM_SET / WDI / CLR_GAP / RUN_HOLD / CLR_WDR | out | 10 k down | safety; VDDPST_3/4 |
| 0 | AC_FAIL | in (IRQ) | per power-arch | LP GPIO: can wake from sleep; no 32 kHz crystal fitted |
| 1 | CHG_INH | out | per power-arch | |
| 4 / 5 / 6 | SPI3 SCK / MOSI / MISO (ADC + 165) | io | — | SCK/MOSI also clock the ST7701 9-bit init, write-only (as in D) |
| 7 / 2 | ADC_CS / STAT_LD | out | 10 k up | |
| 8–19, 35, 38, 39, 3 | RGB565 DATA0–15 | out | — | GPIO matrix; 33 Ω series arrays (MISC6) |
| 40 / 44 / 45 | PCLK / HSYNC / VSYNC | out | — | the LCD pads |
| 43 | DE (optional) | out | — | **spare** in HV mode |
| 20 / 21 | I²C SDA / SCL | io | 2.2 k up | SHT45, OPT3001, **FT5426G touch (0x38)**; VDDPST_SD, 3.3 V after reset |
| 22 | BL_PWM | out | 10 k down | LEDC |
| 23 | BL_EN | out | 10 k down | ANDed with **WDO-not** (1G08): the backlight goes off on a watchdog reset |
| 24 | PANEL_RST (ST7701 RESX) | out | 10 k down | also held low by WDO |
| 25 | ST7701_CSX | out | 10 k up | |
| 54 / 55 | TOUCH_RST / TOUCH_INT | out / in | 10 k down / 10 k up | JTAG pins; JTAG stays on USB by default eFuse, so these are free |
| 56 / 57 | **RADAR_EN** (v0.9, CR-3) / RECOVERY_BTN | out / in | 10 k down / 10 k up | RADAR_EN → U117 CLK and U116 (§31) |
| 33 / 34 | USB D− / D+ | — | — | USB Serial/JTAG test pads |
| 58 / 59 | UART0 TX / RX | — | — | TC2030 |
| 61 / 60 | BOOT / ROM-log straps | strap | 10 k up | TC2030 |
| 36 | VDD_SPI strap | strap | 10 k up | must be 1 at boot (3.3 V flash); **not used** |
| 37 | spare | — | — | strap ignored with default eFuse |

**Count:** Gate 1 needs 19 direct pins. The panel takes 19 (HV mode), panel
and touch control take 4, and RADAR_EN (v0.9; was PIR), recovery and BL_EN take 3, for **45 in
total**. Available: 42 P2 pins plus the 4 JTAG pins = 46.
**Spare: GPIO43 and GPIO37 (2)**. No safety line sits on a strap or
restricted pin. Compare D: 0 spare GPIO.

#### 3.9.4 VA (deliverable 4) [calculated, §3.7 method; superseded by §3.9.9]

| Term | D | E | Basis |
|---|---|---|---|
| Panel at 300 cd/m² worst | +0.40 W | +0.40 W | §3.7 |
| Display engine | BT817 +0.10 W | RGB stream from PSRAM **+0.08 W** [estimate, as B] | BRT_000302; — |
| Radio bound (TX 100 % airtime, highest row) | S3 11b 21 dBm 340 mA (Gate 1 bound) | S31 11b 21 dBm **377 mA** → **+0.122 W** | [S31-DS] Table 5-5 |
| CPU | Gate 1 60 mA | same class → 0 | Table 5-9 both |
| **ΔP vs Gate 1** | +0.50 W | **+0.60 W** | |
| **VA worst / typical** | 5.25 / 4.83 | **5.45 / 5.03** | 4.26 + 1.97 × ΔP |
| − CHG_INH | 4.91 | 5.11 | |
| Backlight cap ½ + CHG_INH | **4.45** | **4.65 — fails 4.5** | |
| As above, with an **S31 TX cap**: no 11b, ≤ 17–18 dBm OFDM, BLE ≤ 11 dBm, 802.15.4 ≤ 13 dBm (highest row 300 mA) | — | 4.95 uncapped / **4.15** capped | firmware PHY limit |

**Finding:** E is **0.20 VA worse than D** in every row. The cause is
the S31's 11b 21 dBm row: 377 mA against the S3's 340 mA.
- With the half-backlight cap that closes D (Q-E7), **E still fails
  4.5 VA**.
- E closes only with a firmware TX-power limit. Gate 1 §2.2 treats stack
  caps as defence in depth only.
- So E needs a lead ruling (**Q-E11**): accept a PHY TX-power limit as a
  VA control, or re-run §2.2.

Hold-up energy also rises: the TX term is +0.122 W, which adds
**+0.15 J** over the 1.2 s ride-through (2.131 J) and **+0.07 J** over the
0.6 s flash completion [calculated]. Gate 1 §4 must be re-run for E. Also
unverified: the module's ≥ 0.6 A supply recommendation against the
TPS61094 boost-mode output current.

#### 3.9.5 Panel compatibility (deliverable 5)

- **Newhaven NHD-4.0-480480AF-ASXP-CTP** [spec rev "-" 09/03/2025]:
  - ST7701SN, configured over the 3-wire 9-bit SPI (CSX + SCL + SDA), then
    RGB. Both DE mode and HV mode are supported, and **"PCLK, HS and VS …
    must always be used by host controller"**.
  - So DE-only (no sync) is ruled out for this panel; E uses HV mode.
  - The ST7701S pixel format register (0x3A, VIPF) selects 16 bpp, which
    matches IDF `data_width = 16`.
  - The R/G/B-to-pin mapping for 16 bpp is set at schematic [unverified].
- **Recommended timing:** HS total 790 (HFP 150, HBP 150, HS 10), VS total
  530 (VFP 20, VBP 20, VS 10), **PCLK 25 MHz → 59.7 Hz**.
  - 25 MHz is below the IDF < 40 MHz limit.
  - Shorter porches (minimum 2) allow ≈ 16 MHz at 60 Hz if needed.
- **Crystalfontz CFAF480480A0-040TC** [rev A0 2020-09-29]: ST7701S, RGB +
  SPI init, 45-pin FPC.
  - Same path as above; the second footprint as in D.
  - LED string 15 V / 40 mA on the same TPS61169.
- **Touch:** the FT5426G (Newhaven) sits on the MCU I²C at 0x38, with INT
  and RST. In D it sat on the BT817 touch host.
- **Firmware differences from D:**
  - LVGL or `esp_lcd` with a PSRAM frame buffer replaces EVE display lists.
  - The S31's separate flash and PSRAM MSPI controllers should remove B's
    flash-write panel stall [datasheet claim; IDF behaviour unverified].
  - The panel needs continuous refresh, so the MCU cannot light-sleep
    while the screen is lit. The same was true of B.
- **Stale image:** on WDO, BL_EN is gated off in hardware and PANEL_RST is
  held low; the RGB stream stops with the MCU. Same effect as D's EVE_PD_N
  rule.

#### 3.9.6 Antenna and coexistence (deliverable 6)

- **One RF path:** [IDF-COEX] says each ESP chip "has only one RF path",
  shared by Wi-Fi, BLE and 802.15.4 with time-division arbitration.
  - Wi-Fi STA + BLE: supported and stable.
  - Wi-Fi + Thread/Zigbee end device: stable.
  - Thread/Zigbee **router** with Wi-Fi: "C1, unstable". Espressif
    recommends a two-SoC design for border routers.
  - Gate 1 needs Wi-Fi + BLE only, so 802.15.4 is a bonus, not a
    requirement.
  - Because the radio is time-shared, the VA bound is the single highest
    TX row (§3.9.4).
- **Antenna:**
  - The WROOM-1U uses ANT1 on U.FL; ANT2 needs Espressif ("contact us").
  - The **Taoglas FXP73 flex on the inner left wall, with board copper at
    x ≥ −33, is unchanged from §11.3**.
  - The module is **1.3 mm longer** than the S3-1U. It still sits outside
    the panel area in the right tall zone (20.3 mm band); hw-mechanical
    to confirm.
  - The certification antenna listed is a monopole (TFPD05H08750011).
  - Using the flex is fine for a personal prototype; for any product
    certification it is a permissive-change question [unverified].
  - RF1 bench check as for D.

#### 3.9.7 BOM delta and cost (deliverable 7)

`bom_totals.py` on builder.mi, 2026-12-11 (§7 model; qty 2 added). The E
module price is an [estimate].

| Delta E vs D | qty 10 | qty 100 |
|---|---|---|
| − U40 ESP32-S3-WROOM-1U-N16R2 | −4.56 | −3.97 |
| − U41 BT817Q-R | −4.49 | −4.34 |
| − Y2 12 MHz crystal | −0.41 | −0.32 |
| − MISC5 EVE passives | −0.40 | −0.30 |
| + U40E ESP32-S31-WROOM-1U-N16R16V [est] | +7.00 | +6.00 |
| + MISC6 RGB series arrays [est] | +0.30 | +0.20 |
| **Net parts** | **−2.56** | **−2.73** |
| Unique extended parts | 66 → 64 (−$6 per order) | |

| Per unit | qty 1 | qty 2 | qty 10 | qty 100 |
|---|---|---|---|---|
| D board / all-in | 717.52 / 837.52 | 391.52 / 511.52 | 229.59 / 329.59 | 171.96 / 251.96 |
| **E board / all-in** | **705.39 / 825.39** | **385.46 / 505.46** | **226.18 / 326.18** | **168.91 / 248.91** |

Both are below $500 all-in only from the second unit on. At qty 2, E is
$505 per unit against D's $512 (Q-C1 unchanged).

#### 3.9.8 Risk table and recommendation (deliverable 8)

| Risk | D (S3 + BT817) | E (S31 direct) |
|---|---|---|
| Document maturity | S3 v2.2 / module v1.8 released; BT817 v1.1 released | **all pre-release** (DS v0.6, module v0.5, TRM v0.2); **no HW design guidelines, no errata yet** |
| Toolchain | IDF stable for S3; EVE driver in firmware | IDF **preview** target (v6.1); RGB, Wi-Fi and coex docs exist for esp32s31 |
| MCU stock | S3-1U N16R2 LCSC 1269 (N16R8 9710, same footprint) | **none seen anywhere**; the 1U variant is not listed at LCSC |
| Display chip stock | **BT817Q LCSC 0, authorized not retrievable**; fallback is a Crystalfontz BT817 module | none needed |
| Single-source parts on the display path | BT817 (no capacitive-touch alternate) + crystal | none beyond the module; the WROOM-1 (PCB antenna) shares the footprint |
| VA | 5.25 worst / **4.45 with the cap** (Q-E7) | 5.45 worst / **4.65 with the cap: fails** unless the TX cap is ruled (Q-E11) |
| Hold-up energy | Gate 1 as approved | +0.15 J ride-through: re-run power-arch §4 |
| Pins | 0 spare GPIO; 5 spare 165 bits | **2 spare**; no strap or restricted pin on a safety line; JTAG pins used for non-safety I/O |
| Display path | frame memory in BT817 (Gate 1 property kept); EVE display-list firmware | PSRAM frame buffer (Gate 1 "own frame memory" property **not** kept, same as A/B); LVGL; 5.5 % PSRAM load; no flash stall [claimed] |
| Parts count / cost | +VQFN-64, crystal, ~12 passives | simpler board; −$2.6 per unit at qty 10 |
| Reset behaviour | S3 glitch table known | no glitch table yet; bench check |
| Design risk overall | **medium** | **medium-high now** (maturity, stock, VA); **low-medium once released** |

**v0.2 recommendation, superseded by Stefan's decision (§3.9.13):** keep D as the Gate 2 working design; do not switch to E
yet. E is the better architecture on paper:
- fewer parts and no BT817 single source;
- 2 spare pins;
- 16 MB PSRAM with separate flash and PSRAM controllers;
- the same panel and touch;
- slightly cheaper.

But today it is **not at least as good as D** on three counts, each
checkable:
1. **Stock.** No S31 module is purchasable from an authorized source we
   could read. The 1U variant is not listed at all.
2. **Maturity.** Every document is pre-release, and the HW design
   guidelines and errata are unpublished.
3. **VA.** 0.20 VA worse, and it fails 4.5 VA with the backlight cap that
   closes D (Q-E11).

**Switch to E when all three clear:**
- WROOM-1U-N16R16V is in stock at an authorized distributor;
- the HW design guidelines and errata are published, with no blocker for
  this pin map;
- the lead rules on VA (a TX-power limit as a VA control, or a re-run of
  §2.2/§4 with S31 currents).

The panel, FFC, touch, backlight and every non-MCU block are common to D
and E, so a switch changes only the MCU/display sheet. Note that D's own
BT817 stock is also unverified (Q-E8). If BT817 can't be bought and the
S31 becomes available first, E is the way out, ahead of the Crystalfontz
module.

#### 3.9.9 VA mitigations as firmware-configurable controls (v0.3)

> **Superseded by §14.6 (v0.4):** the 70.6 mA backlight ceiling below is not a bound; the envelope at 140 mA is 6.87 VA.

**Ruling (Stefan, #3 comment 7632669609):**
- E is the baseline.
- The 4.5 VA limit is **reopened** until the VA ratings of the MI and SP
  transformers are known. Nothing below has to close 4.5 VA.
- Each mitigation is a **firmware-configurable control** with a stated
  VA effect, so the limit can be set once the transformer ratings are
  known.

**Model.** This replaces the linear `4.26 + 1.97·ΔP` estimate used in
§3.4, §3.7 and §3.9.4. It is a time-domain simulation of the capacitor-input
bridge (`hardware/power/va.py`, run on builder.mi in `python:3.12-slim`,
2026-12-11; outputs in `hardware/power/*.out.md`).
- Source: sinusoidal, 0.5 Ω.
- Bridge: 2 × 0.8 V diodes into C_bulk through R_S.
- Load: constant power, rail W / η.
- Worst corner taken over 24 and 30 VAC, 50 and 60 Hz, C ±20 %, R_S ±5 %,
  η 0.80. Nominal: 24 VAC, 60 Hz, 330 µF, 8.2 Ω, η 0.85.
- **Calibration:** it reproduces the Gate 1 bound of 1.946 W → **4.26 VA**
  worst, and the Gate 1 low-line V_bus of **14.98 V** (Gate 1 says 15.0).
- The "one-return" column is the 10 s window `30 × √(I² + 0.044/10)`. It
  gives 4.70 VA for the Gate 1 bound against Gate 1's 4.63, so it is
  ≈ 0.07 VA conservative.
- It gives D 5.21 worst, where the linear estimate gave 5.25, and E
  **5.41**, where it gave 5.45.

**Rail terms (W) [calculated from §3.7 and the datasheets]:**
- CPU 0.198, sensors 0.033, TPSI3050 ×4 0.082, logic 0.010.
- Cell charging 0.170.
- Panel VDD + CTP 0.247.
- LED: mA × 5.8 V / 0.85. At 70.6 mA (300 cd/m² on a min panel) that is
  0.48 W.
- RGB stream 0.08 [estimate].
- Radio: highest permitted TX row × 3.3 V.

| Control (firmware-configurable) | Setting | Rail W | VA nominal | **VA worst** | One AC return, 10 s | Cost |
|---|---|---|---|---|---|---|
| **E0, no control** (bound: 11b 21 dBm 377 mA) | — | 2.546 | 4.94 | **5.41** | 5.76 | — |
| **TX_CAP** (PHY max power; Gate 1 control-spec already plans a 19 dBm stack cap with 11b off) | 18 dBm: 11b off, OFDM ≤ 18, BLE ≤ 11, 802.15.4 ≤ 13 → highest row 300 mA | 2.292 | 4.49 | **4.92** (−0.49) | 5.31 | ≈ −1 dB against a 19 dBm cap → ≈ −7 % range [estimate, n ≈ 3]; loses 11b DSSS sensitivity |
| | 15 dBm (11ax MCS9 row, 265 mA) | 2.176 | 4.28 | **4.70** (−0.71) | 5.10 | ≈ −4 dB → ≈ −26 % range [estimate] |
| **CHG_INH during load bursts** (Gate 1 pin; hardware still forces charge on during AC_FAIL) | on during TX bursts or permanently above a V_AC/VA threshold | 2.376 | 4.64 | **5.08** (−0.33) | 5.46 | charge time 20.3 min / (1 − duty) against the M17 30 min limit, so duty ≤ 32 % |
| **BL_MAX** (backlight current cap, LEDC duty on BL_PWM) | 49.4 mA = 300 cd/m² on a **typical** panel (≈ 210 on a min panel) | 2.401 | 4.68 | **5.13** (−0.28) | 5.50 | below UX ≥ 300 cd/m² on a min panel |
| | 35.3 mA (half of the budgeted 70.6 mA) = 150 min / 214 typ cd/m² | 2.305 | 4.51 | **4.95** (−0.46) | 5.33 | **below UX ≥ 300 cd/m² on every panel** |
| TX_CAP 18 + CHG_INH | | 2.122 | 4.18 | **4.59** | 5.01 | |
| TX_CAP 15 + CHG_INH | | 2.006 | 3.97 | **4.37** | 4.80 | |
| TX_CAP 18 + CHG_INH + BL_MAX 300 typ | | 1.977 | 3.92 | **4.32** | 4.75 | |
| TX_CAP 15 + CHG_INH + BL_MAX 300 typ | | 1.862 | 3.71 | **4.09** | 4.55 | |
| TX_CAP 15 + CHG_INH + BL_MAX half | | 1.765 | 3.54 | **3.91** | 4.38 | |
| Uncapped above the budget: 400 cd/m² min (94.1 mA) | | 2.706 | 5.23 | 5.71 | 6.05 | |
| Uncapped: full LED 140 mA | | 3.019 | 5.80 | 6.31 | 6.61 | |

**Site budgets (open inputs):**

| Site | Supply | Per-thermostat budget | Status |
|---|---|---|---|
| **Sun Peaks (SP)** | Caleffi Z-one **ZSR106**, built-in 24 VAC transformer, **20 VA maximum load for the whole panel**, thermostats plus the panel's own relays [datasheet 01285/16 NA, accessed 2026-12-11; #3 comment 7632968885]. 5 zones, heat-only (R/W/C per zone). | **(20 VA − panel load) / 5**, so **≤ 4.0 VA**, less by the panel load (unknown) | **open input:** panel relay/coil load, whether each Nest uses C, whether the zones share this transformer, label photo. Not yet confirmed as what the Nests are wired to. |
| Mercer Island (MI) | unknown | unknown | open input |

**At SP the mitigations are required, not optional** (lead, 2026-12-11):
- Against a ≤ 4.0 VA budget, the worst corner is met only by TX_CAP 15 +
  CHG_INH + BL_MAX half (3.91 VA), which breaks the UX floor (Q-E14).
- At the ZSR's fixed 24 VAC nominal, TX_CAP 15 + CHG_INH (3.97 VA) and
  TX_CAP 18 + CHG_INH + BL_MAX 300 typ (3.92 VA) fit, but with no room
  for the panel load.
- Summing per-unit VA across five units is conservative: all five draw
  near the voltage peak, so the currents add close to arithmetically.
- **The SP default configuration therefore needs every control on, and
  it may still not close until the panel load is known.**
- I have not changed any Gate 1 number. Output-stage sizing still does
  not assume a coil current; the R–W load at SP is unknown.

Reading it:
- **Under 4.5 VA worst without touching the backlight:** TX_CAP 15 +
  CHG_INH (4.37), or TX_CAP 18 + CHG_INH + BL_MAX 300 typ (4.32).
- **Under 4.5 VA with the UX brightness kept on a min panel:** TX_CAP 15
  + CHG_INH only.
- **The Gate 1 one-return figure (4.63) is not met by any combination
  that keeps the brightness.** Only TX_CAP 15 + CHG_INH + BL_MAX (4.38 to
  4.55) meets it. This matters only if the reopened limit stays at
  4.5 VA.
- **802.11ax TWT gives no credit.** It is an airtime/duty mechanism, and
  the Gate 1 bound assumes no airtime pacing. It would help only if the
  lead accepts airtime as a VA control.
- **Corrections to my earlier text:**
  - §3.6, §3.9.4 and Q-E7/Q-E11 said "half backlight ≈ 425 typ, 300 min,
    still ≥ 300 cd/m²". That was **wrong**.
  - The §3.7 budget is already the 300 cd/m² point on a min panel
    (70.6 mA). Half of it is 150 min / 214 typ cd/m², below the UX floor.
  - The D figure "4.45 VA with the half-backlight cap" therefore also
    breaks UX (Q-E14).

**Each control as firmware sees it.** Proposed for control-spec; Gate 1
docs are not edited here. Every control is a persistent NVS setting with
a compiled-in default:
- `tx_cap_dbm`: default 19 (the Gate 1 stack cap). Allowed 15 / 18 / 19.
  It applies `esp_wifi_set_max_tx_power`, BLE and 802.15.4 limits, and
  keeps 11b off.
- `chg_inh_policy`: `off` / `during_tx_burst` / `always_on_ac`.
- `bl_max_ma`: default 70.6. It caps the LEDC duty.
- `low_line_policy`: see §3.9.10.

None of these is a safety function. Gate 1 §2.2 treats stack caps as
defence in depth, so whether they count toward a VA figure is the lead's
call once the transformer ratings are known.

**Missing site data:** the AP distance and RSSI at the MI and SP
thermostat locations are not in the repo. That data sets what TX_CAP
costs (Q-E15).

#### 3.9.10 Low-line finding: PF trip margin (new, both D and E)

> **Superseded by §14.4 (v0.4):** the firmware `low_line_policy` below fails an abrupt sag; replaced by a hardware shed.

`hardware/power/va_lowline.py`. Conditions: 17.5 VAC (the Gate 1
low-line case), C_bulk −20 %, R_S +5 % plus a 5 Ω source, η 0.80, worst
of 50/60 Hz.

| State | V_bus min | vs PF trip 13.5 V ± 3 % (13.10–13.91) | vs bench P1(g) ≥ 14.4 V |
|---|---|---|---|
| Gate 1 bound (0.33 W panel) | 14.98 | ok | ok |
| D, real panel | **12.93** | **trips** | fails |
| E0 | **12.48** | **trips** | fails |
| E + TX_CAP 18 | 13.59 | inside the tolerance band | fails |
| E + TX_CAP 15 | 14.07 | ok | fails |
| E + CHG_INH | 13.23 | inside the band | fails |
| E + TX_CAP 18 + CHG_INH | 14.29 | ok | fails by 0.11 |
| E + TX_CAP 15 + CHG_INH | **14.75** | ok | **ok** |
| E + TX_CAP 18 + CHG_INH + BL_MAX 300 typ | **14.86** | ok | **ok** |

Hardware variants (E0, no firmware control):

| C_bulk / R_S | V_bus min | VA worst | Inrush energy at 42.4 V, C +20 % | Peak inrush |
|---|---|---|---|---|
| 330 µF / 8.2 Ω (Gate 1) | 12.48 | 5.41 | 0.36 J | 5.1 A |
| 470 µF / 8.2 Ω | 13.28 | 5.41 | 0.51 J | 5.1 A |
| 560 µF / 8.2 Ω | 13.56 | 5.40 | 0.60 J | 5.1 A |
| 680 µF / 8.2 Ω | 13.81 | 5.40 | 0.73 J | 5.1 A |
| 330 µF / 6.8 Ω | 13.38 | 5.51 | 0.36 J | 6.1 A |
| 470 µF / 6.8 Ω | 14.17 | 5.51 | 0.51 J | 6.1 A |
| 470 µF / 8.2 Ω + TX_CAP 15 + CHG_INH | 15.34 | 4.37 | | |
| 560 µF / 8.2 Ω + TX_CAP 18 + CHG_INH | 15.15 | 4.59 | | |

**Finding:** with the real panel, Gate 1's low-line guarantee no longer
holds for either D or E. At 17.5 VAC, V_bus dips below the PF threshold
on every cycle. The result is a spurious PF / AC_FAIL, a ride-through on
the cell, and a cut-off at low line. This is a functional problem,
separate from the VA limit. Gate 1 never re-ran it with the real panel.

Options. **Q-E13; this is the lead's call, and I have not changed the
Gate 1 numbers.**
1. **Firmware `low_line_policy`.** When the ADC reads `ac = low`
   (< 18.7 VAC, already in Gate 1), apply TX_CAP 15 + CHG_INH, or TX_CAP
   18 + CHG_INH + BL_MAX 300 typ. That gives V_bus ≥ 14.75 V with the
   Gate 1 C and R_S, so no part changes. There is a reaction delay: the
   ADC must see `ac = low` before the PF comparator trips. That is fine
   for a slow sag, but a step to 17.5 VAC under full load could still
   cause one PF event, which the ride-through absorbs.
2. **Hardware: C_bulk 470 or 560 µF** (Gate 1 withdrew 470 µF for VA
   reasons, and VA is now reopened). On its own it is not enough
   (13.3–13.6 V); combined with option 1 it gives margin.
   - It raises inrush energy to 0.51–0.60 J, so the R_S pulse rating
     must be re-checked at schematic.
   - It does not change VA (the model shows ±0.01).
3. **Move the PF threshold or the low-line guarantee.** This is a Gate 1
   change and the lead's call.

My proposal: option 1 as the baseline, with a C_bulk footprint that
accepts Ø 10 × 20 and Ø 12.5 × 20 so 560 µF can be fitted after the bench
P1(g) result. The mechanical tall-zone fit of a Ø 12.5 part is a question
for hw-mechanical via the lead.

#### 3.9.11 TPS61094 against the module's 0.6 A requirement

> **Superseded by §14.3 (v0.4):** there is no 3.2 V OSEL; MODE is now driven by logic and the buck set to 3.45 V.

Sources:
- TPS61094 [datasheet SLVSFH6C, Dec 2021]: §7.3 electrical
  characteristics and §8.3.
- S31-WROOM-1U [S31-W1 v0.5 Table 6-2]: "external supply ≥ 0.6 A".

**Bypass mode, AC present (the normal case).**
- The buck output feeds TPS61094 VIN, and V_SYS = VIN − I × R_bypass
  (150 mΩ typ at 3.6 V).
- At the E bound of 0.772 A (2.546 W / 3.3 V): drop 0.116 V, so V_SYS
  ≈ 3.38 V at a 3.50 V buck. The module needs 3.0–3.6 V, so this is ok.
- The datasheet states no bypass current limit. The FET is rated for the
  boost/buck currents (2.5 A peak), so **the ≥ 0.6 A requirement is met
  with margin** [datasheet; bypass continuous current not stated, so
  bench B-series to confirm].
- **Margin to bypass exit is thin.** The TPS61094 leaves bypass when VIN
  falls below VOUT_target + 50–150 mV. At a 3.50 V buck with −2 %
  tolerance (3.43 V) and the ROC set for 3.3 V, the margin is ≈ 30 mV.
  A TX load step could push it into pass-through/boost, which still holds
  V_SYS but cycles the cell. **Q-E16 / bench:** set the TPS61094 VOUT
  target to 3.2 V, or the buck to 3.6 V. The schematic decides; this is
  flagged, not changed.
- **Buck.** It must supply 0.772 A + 0.30 A cell pre-charge (ISS) =
  **1.07 A**. The LMR38020 (2 A) is fine. **The LMR38010 (1 A) alternate
  is not valid for E**. The BOM alternate is now **LMR38020FSDDAR**
  (2 A, FPWM + spread spectrum, same SO-8 PowerPAD pinout;
  [datasheet SNVSC40E §5]). Note: FPWM raises the no-load Iq.

**Boost mode, hold-up.** Boost output current limit:
`IOUT(CL) = (1 − D) × (ILIM_valley + ΔI/2)`, with `1 − D = Vin × η / Vout`.
The calculation uses the valley minimum of 1.7 A and gives no ripple
credit (conservative).

| Point (E (i), §3.9.12) | Cell terminal | Cell current | Load at 3.3 V | IOUT(CL), min | Result |
|---|---|---|---|---|---|
| Ride-through start, OCV 2.27 V, 2.377 W rail | 2.07 V | 1.35 A | 0.72 A | ≈ 0.96 A | ok, ≈ 33 % margin |
| Ride-through end, OCV 2.10 V | 1.88 V | 1.49 A | 0.72 A | **0.87 A** | ok, ≈ 21 % margin |
| 1.75 V floor, flash + full TX (1.485 W) | 1.58 V | 1.10 A | 0.45 A | 0.73 A | ok |
| Module "≥ 0.6 A" applied to boost at the floor | 1.58 V | — | 0.60 A | 0.73 A | ok, ≈ 22 % margin |

- Cell current stays under the 1.7 A valley minimum; the worst case,
  1.49 A, has ≈ 12 % margin.
- **L2 (SWPA4020S1R0NT) Isat must be ≥ 2.6 A valley max + ripple, about
  3.5 A.** This is [unverified]; check the Sunlord datasheet at
  schematic.
- **Result:** the TPS61094 meets the 0.6 A requirement in both modes, on
  the conservative assumptions above. The thin bypass-exit margin is the
  open item.

#### 3.9.12 Hold-up re-run for E (power-arch §3.2 / §4 method)

> **Superseded by §14.5 (v0.4):** "+44 %" below was headroom over demand, not reserve; the +8.5 % HA figure is withdrawn.

`hardware/power/holdup_e.py`. Method as Gate 1 §3.2:
- Cell: 8.98 F worst (15 F −40 %; 8.2 F cold for V_STOP), ESR 0.15 Ω,
  η 0.85.
- Start OCV 2.2725 V; floor 1.75 V.
- `V_req = √(1.75² + 0.25 (V0² − 1.75²))`.
- Phases: ride-through 1.2 s, flash completion 0.6 s, persist 0.3 s.
- HA attempt (best effort): 1.0 s at RX plus 0.15 s TX increment.

The check row reproduces Gate 1: +79 % guarantee, +5.0 % HA target.

E rail terms:
- Ride-through: CPU + panel 0.73 + RGB 0.08 + sensors + TPSI + logic +
  TX 1.244 W (377 mA) = **2.377 W**.
- Flash and persist: CPU + sensors + logic + TX = 1.485 W.
- HA base: RX 119.5 mA, 0.635 W.

| Case | Guaranteed energy, rail / cell | **Persist guarantee** (7.08 J available) | E_lb / V_STOP | **HA target** (cell need vs available) | C needed for the HA target |
|---|---|---|---|---|---|
| Gate 1 (check) | 3.359 / 3.952 J | +79 % | 0.150 J / 1.939 V | +5.0 % | 8.6 F cold |
| D, real panel | 3.957 / 4.655 J | **+52 %** | 0.150 / 1.939 | **−8.6 %** | 9.8 F |
| **E (i)**: panel + RGB stopped at AC_FAIL (Gate 1 convention) | 4.189 / 4.928 J | **+44 % — passes** | **0.157** / 1.940 | **−17.5 %** | 10.9 F |
| E (ii): panel logic + RGB stay on after ride-through (conservative) | 4.483 / 5.274 J | **+34 % — passes** | 0.192 / 1.942 | −35.4 % | 13.9 F |
| E (i) + TX_CAP 18 | 3.655 / 4.301 J | +65 % | 0.150 / 1.939 | −5.8 % | 9.5 F |
| E (i) + backlight off at the AC_FAIL edge | 3.613 / 4.250 J | +67 % | 0.157 / 1.940 | −6.6 % | 9.6 F |
| **E (i) + TX_CAP 18 + backlight off at AC_FAIL** | 3.079 / 3.623 J | **+95 %** | 0.150 / 1.939 | **+8.5 %** | 8.3 F |

**Results:**
- **The hold-up guarantee passes for E's worst case:** +44 % under the
  Gate 1 convention, and +34 % even if the panel logic and RGB stay on.
  The margin falls from Gate 1's +79 %.
- **The HA best-effort target fails for E (−17.5 %) and for D with the
  real panel (−8.6 %).** HA is best effort, not guaranteed, so this is a
  target shortfall, not a gate failure.
- Firmware recovers it without hardware: turn the backlight off at the
  AC_FAIL edge (the panel is unreadable in the dark for ≤ 1.2 s), and
  hold TX_CAP 18 during hold-up. Together these give +8.5 %, above Gate
  1's +5.0 %.
- Hardware alternative: a cell of ≥ 10.9 F cold, i.e. ≈ 18 F nominal at
  −40 %. That is not a stocked size in the Gate 1 cell family, so it is
  not proposed.
- **Firmware constant:** with E's full-TX cell power (1.747 W × 0.09 s),
  ΔV_lb's energy term rises from 0.15 J to **0.157 J**. Round it to
  0.16 J in control-spec. If TX_CAP 18 is held during hold-up, it stays at
  0.15 J. Q-E17.

#### 3.9.13 Decision record

- 2026-12-11. Stefan (#3 comment 7632669609): **E is the baseline**, D is
  the documented fallback, and the 4.5 VA limit is reopened.
- Availability (Stefan, #3): Digi-Key lists the ESP32-S31 modules, with
  stock expected **Dec 21**; Stefan is happy to wait. Digi-Key still
  returns 403 to automated fetches, so the price and lead time are
  [unverified]. The BOM keeps $7.00 / $6.00 [estimate].
- The §3.9.8 switch conditions are superseded by the decision:
  - stock is accepted as "Dec 21";
  - pre-release documents are accepted as a schedule risk;
  - VA is reopened.
- **Still open:**
  - the S31 HW design guidelines and errata (re-check before schematic
    freeze);
  - the reset-glitch behaviour (bench).
- **Gate 1 frame-memory property.** E gives up the Gate 1 "display has
  its own frame memory" property; the frame buffer is in PSRAM. Stefan's
  decision implies acceptance, and the lead to record it.
## 4. ESP32-S3 GPIO map (option D, fallback)

The baseline pin map is option E's, §3.9.3. This map applies only if the
design falls back to D.

Module ESP32-S3-WROOM-1U-N16R2 [datasheet: WROOM-1/1U v1.8, S3 v2.2
Tables 2-1/2-2]. Reset-state notes as v0: WPU at reset on 0, 43, 44; WPD on
45, 46; 18–20 glitch high at power-up; 1–14 and 17 have 60 µs low glitches.
Changes from v0 are in **bold**.

| GPIO | Signal | Dir | Ext. pull | Note |
|---|---|---|---|---|
| 4 / 5 / 6 / 7 | REQ_W1 / REQ_Y1 / REQ_G / REQ_M | out | 10 k down | safety, direct, non-strapping |
| 15 / 16 / 17 / 21 / 1 | ARM_SET / WDI / CLR_GAP / RUN_HOLD / CLR_WDR | out | 10 k down | safety, direct |
| 2 | CHG_INH | out | per power-arch | |
| 8 / 18 | I²C SDA / SCL | io | 2.2 k up | SHT45, ALS, CTP if polled |
| 10 / 12 / 11 / 13 / 14 / 9 | **BT817 QSPI** CS / CLK / IO0 / IO1 / IO2 / IO3 | io | CS 10 k up | SPI2 IO_MUX pins |
| 35 / 36 / 37 | SPI3 SCK / MOSI / MISO (ADC + 165) | io | — | **SCK/MOSI also clock the ST7701 9-bit 3-wire init, write-only** |
| 40 / 41 | ADC_CS / STAT_LD | out | 10 k up | |
| 38 | AC_FAIL | in (IRQ) | per power-arch | |
| 39 | **RADAR_EN** (v0.9 D fallback policy; was PIR) | out | 10 k down | pin reservation only: **D revival is held (§31.6)** until an equivalent radar supply and off-path (U112 supply point, U115/U116/U117 gating with D's BRANCH_ON and RUN_ON_AC) and the power evidence are reviewed; then RADAR_WAKE on a spare 165 bit; no PIR in any variant (§31) |
| 42 | **EVE_INT** (BT817 INT_N; touch events) | in | 10 k up | was TOUCH_INT |
| 46 | **EVE_PD_N** | out | 10 k down | strap; low at reset keeps EVE off; WDO also forces it low |
| 45 | PANEL_RST (ST7701 RESX) | out | 10 k down | strap: pull-down agrees |
| 3 | **ST7701_CSX** | out | 10 k up | strap only matters if the JTAG-select eFuse is burned (it is not) |
| 47 | RECOVERY_BTN | in | 10 k up | |
| 48 | **BL_EN** | out | 10 k down | ANDed (1G08) with the BT817 PWM into TPS61169 CTRL |
| 19 / 20 | USB D− / D+ | — | — | test pads only |
| 43 / 44 | UART0 TX / RX | — | — | TC2030 |
| 0 | BOOT | strap | 10 k up | TC2030 |

CTP: on the BT817 touch host (FocalTech supported, BRT_000302 v1.1), so
touch needs no MCU pin. BODY_OK goes to a
spare 74HC165 bit (no GPIO). 0 spare GPIO; 5 spare 165 bits after BODY_OK.

## 5. Panel shortlist (approved makers only)

| # | Panel | MCU option | Status |
|---|---|---|---|
| 1 (**recommended**) | Newhaven NHD-4.0-480480AF-ASXP-CTP | D (or B) | datasheet ✓, low stock |
| 2 (second footprint) | Crystalfontz CFAF480480A0-040TC | D (or B) | datasheet ✓, 410 in stock; 45-pin FPC; LED 15 V 40 mA needs the TPS61169 set for that string |
| 3 (**fallback**, widened study) | Crystalfontz CFAF480272H0-043SC 4.3" 480×272 IPS | D board, different FFC | datasheet ✓, 455 in stock; rectangular; face ≈ 115–120 mm (Q-U1, Q-M8) |
| 4 (VA escape, not qualified) | Winstar WF35UTYAIDNN0 class 3.5" 320×480 IPS SPI | C (Gate 1 SPI path) | no CTP variant identified; datasheet and stock not retrieved |
| 5 | Newhaven NHD-4.0-480480AF-MSXP-CTP | A | datasheet ✓; 24-pin Molex connector stock 0 |
| — | Crystalfontz CFAF320480C7-035TC 3.5" TN | C | **rejected**: TN, 250 cd/m² min |
| — | Ready EVE modules (Newhaven FT813 4.3", Crystalfontz BT817 4"/4.3") | SPI | not preferred: built to order / 16 mm deep / 300 cd/m² typ (§3.8) |
| — | 720×720 4" (v0 pick) | A | **withdrawn**: no approved-maker part |
| — | ≤ 3.4" QSPI square | C | none from an approved maker |

## 6. Off-board mechanical low-limit survey (provisional)

Unchanged from v0, now **provisional per the lead**: Johnson Controls A19
family SPDT room thermostat set ≈ 40 °F and locked. **Unverified**: no
low-limit datasheet was obtained (manufacturer and distributor sites blocked
automated retrieval). Before fabrication someone with browser access
confirms range, differential ≤ 3 K, contact material and minimum load at
24 VAC, and enclosure. Candidates also considered: White-Rodgers 1F56N-444
(range may not reach 40 °F), Honeywell T6031 (line-voltage, same contact
question), fixed snap discs (differential typically 10–20 °F). Priced at
$80 [unverified] in the all-in cost.

## 7. Cost

### 7.1 Summary [distributor + estimate]

From `hardware/bom/bom-v0.csv` via `hardware/bom/tools/bom_totals.py`
(builder.mi, `python:3.12-slim`, 2026-12-11). Board = parts (+ 5 %
attrition at 10/100) + fab/assembly model. All-in adds enclosure print and
the low-limit thermostat.

| Option | Qty | Parts | of which estimate | Fab + asm | **Board / unit** | Enclosure | Low-limit | **All-in / unit** |
|---|---|---|---|---|---|---|---|---|
| **D (fallback)** | 1 | 348.24 (2 boards) | 8.39 | 372.52 | **720.76** | 40 | 80 | **840.76** |
| **D** | 2 | 204.38 | 4.20 | 188.76 | **393.14** | 40 | 80 | **513.14** |
| **D** | 10 | 177.72 | 3.65 | 44.46 | **231.07** | 20 | 80 | **331.07** |
| **D** | 100 | 156.66 | 2.50 | 9.10 | **173.60** | 10 | 70 | **253.60** |
| **E (baseline)** (S31; module price [estimate]) | 1 | 339.11 (2 boards) | 24.26 | 366.28 | **705.39** | 40 | 80 | **825.39** |
| **E** | 2 | 199.82 | 12.13 | 185.64 | **385.46** | 40 | 80 | **505.46** |
| **E** | 10 | 173.75 | 10.55 | 43.74 | **226.18** | 20 | 80 | **326.18** |
| **E** | 100 | 152.37 | 8.40 | 8.92 | **168.91** | 10 | 70 | **248.91** |
| A | 1 / 2 / 10 / 100 | 350.49 / 205.51 / 178.70 / 156.32 | | | 729.59 / 397.56 / 232.99 / 173.59 | | | 849.59 / 517.56 / 332.99 / 253.59 |
| B | 1 / 2 / 10 / 100 | 334.32 / 197.42 / 171.67 / 150.42 | | | 703.74 / 384.63 / 224.37 / 166.96 | | | 823.74 / 504.63 / 324.37 / 246.96 |
| C (placeholder) | 1 / 2 / 10 / 100 | 292.33 / 156.94 / 136.47 / 112.71 | | | 652.57 / 339.57 / 186.42 / 127.19 | | | 772.57 / 459.57 / 286.42 / 207.19 |

**Qty 2** = one order of two assembled boards, both completed as units
(two panels, two antennas); all order-level fees split over two. Shipping
is $45 for that order [estimate].

**Q-E8 price update (2026-12-11):** U41 is now BT817Q-T at $5.90 from
Bridgetek direct, replacing the $4.49 LCSC price, which had 0 stock. That
raises D by $3.24 / $1.62 / $1.48 / $1.64 per unit at qty 1 / 2 / 10 / 100.
The per-panel cost column in §3.8 and the D figures in §3.9 (parked by
the lead) still use the earlier price and are low by up to that amount.

**Model assumptions [estimate; no quote requested]:** JLCPCB. Main board
4-layer ENIG 94.6 × 82.6 mm, plate board 2-layer 52 × 30 mm. Order-level:
PCBs $25 + $5 (qty 1, 5-board minimum) / $45 + $8 / $160 + $30; two PCBA
setups $50; stencil $16; shipping/duty $40 / $70 / $220; **$3 per unique
extended part per order (66 for D: $198)**; maker-direct sourcing (Newhaven,
Mill-Max, Taoglas, TI direct) $35 / $40 / $60 per order. SMT $0.0017 per
joint (730 for D); 30 THT joints hand-soldered at $0.0173. **Qty 1:** the
PCBA minimum is two assembled boards, so two sets of board parts are bought
at qty-10 price × 1.15; panel and antenna once. Enclosure print $40 / $20 /
$10 [estimate; hw-mechanical to confirm]; low-limit $80 / $80 / $70
[unverified]. Excluded: labour, tax, test equipment.

**Against ≤ $500 all-in for one unit:** the model gives **$841** for the
first unit, of which ≈ $372 is order-level fab/assembly cost and ≈ $174 is
the second board's parts (a spare). Completing the spare as a second unit
(panel, antenna, enclosure, low-limit) gives two units for
≈ $1026, **≈ $513 each** (qty-2 row above). Levers, each needing a ruling: fewer unique
extended parts (consolidate logic, −$3 each), assembling one board by hand
(labour), or accepting two units as the first build. Q-C1.

**Correction to the figure given to Stefan** ($55–80 parts, $80–130 per
unit at qty 10): the real figure is **$178 parts, $231 board, $331 all-in
at qty 10** for option D. The earlier range did not include the real panel
($45.88 vs a $20 guess), nine Mill-Max pins ($11.43), the antenna ($6.75),
four isolated drivers ($16), eight FETs, thirty 0.1 % string resistors,
order-level fees, the enclosure or the low-limit.

### 7.2 Largest contributors (qty 10, option D)

| $ | Part | Note |
|---|---|---|
| 45.88 | Newhaven panel | maker list price at qty 1; volume price not retrieved |
| 16.04 | 4 × TPSI3050 | Gate 1 |
| 11.43 | 9 × Mill-Max 0951 | quality rule |
| 10.64 | 8 × CSD19538Q3A | reel price; LCSC cut-tape is $5.35 each |
| 10.20 | 30 × 5 MΩ 0.1 % | Q-E2 adds 6 |
| 8.27 | WAGO 2601-3107 | lead ruling |
| 7.85 | ADS7953 | |
| 7.50 | 2 × OPA4388 | Q-E5 |
| 6.75 | Taoglas FXP73 | 200-pc price $2.70 |
| 5.83 | PIR (history; superseded by CR-3, no PIR in any variant; radar cost in §31.2) | |
| 4.56 / 4.49 | S3 module / BT817 | |

## 8. Q-E2: 2.5 V reference, rescaled thresholds

Ruling: 2.5 V reference with a rescaled divider. **Part:** TI REF3125AIDBZR
(2.500 V ± 0.2 %, 20 ppm/K max), alternates REF3025AIDBZR and REF3325AIDBZR
(same SOT-23-3 DBZ footprint; pinout believed 1 IN, 2 OUT, 3 GND — verify
at schematic). ADS7953 REFP 2.5 V is its nominal value [SLAS605C].

### 8.1 Terminal sense strings

> **Superseded in part by §14.8 (v0.4):** V_OFS is 0.30 V (as §8.2 and Gate 1), not 0.25 V; clips 56.55 V / −7.8 V.

Each string becomes **5 × 5 MΩ = 25 MΩ** into the existing 1.00 MΩ tap
(an 825 kΩ 0.1 % tap was out of stock): ratio **1/21 → 1/26**. 30 string
resistors instead of 24.

| Quantity | Old (3.0 V, 1/21) | New (2.5 V, 1/26) | Effect |
|---|---|---|---|
| Tap at 33 VAC (47.6 V pk) | 2.57 V | 2.12 V | fits under 2.5 V FS with offset |
| Tap at 30 VAC | 2.37 V | 1.96 V | |
| Tap minimum (V_OFS) | 0.25 V | 0.25 V | unchanged |
| Upper clip, terminal volts (99 % FS) | 56.4 V | 56.85 V | **no loss** |
| Lower clip, terminal volts | −5.4 V | −6.6 V | improves |
| Terminal LSB | 15.4 mV | 15.9 mV | +3 % |
| δ term: buffer offset + INL | 0.1035 V | 0.1155 V | +0.012 V |
| **Total δ (bound 0.9 V)** | 0.8635 V | 0.8755 V | **margin 0.0365 → 0.0245 V: FLAG** (−33 %; still inside the bound) |
| e bound offset/INL term | 0.007 | ≈ 0.008 | |
| **e at e = 1 (limit 0.03)** | 0.024 | 0.025 | **margin 0.006 → 0.005: FLAG** |
| **e at e = 0 (limit 0.04)** | 0.030 | 0.031 | **margin 0.010 → 0.009: FLAG** |
| String mismatch | ± 0.57 V | ± 0.57 V | unchanged (0.1 % parts) |
| Window rule | ≥ 8 V | ≥ 8 V | unchanged |
| Tap τ | ≈ 96 µs | ≈ 96 µs | unchanged (1 MΩ ∥ 25 MΩ × 100 pF) |

The three flagged margins shrink because the terminal-referred LSB, offset
and INL grow by 26/21 × 2.5/3.0 = 1.032. None goes negative. If the lead
wants the old margins, a 0.825 MΩ tap (ratio ≈ 1/21.6 at 25 MΩ… not
stocked) or 0.05 % string parts would restore them.

### 8.2 V_OFS

0.30 V from a 0.120 ratio of VREF (e.g. 22.0 kΩ / 3.00 kΩ, 0.1 %). The ± 1 %
requirement is met and improves (REF3125 0.2 % vs REF3030 0.2 %, smaller
absolute drift).

### 8.3 V_SUP (cell) and the hold-up stop

V_SUP (up to 3.0 V) no longer fits a 2.5 V full scale directly. Proposed
0.1 % divider at **0.75–0.80** (3.0 V → 2.25–2.40 V), with a 100 nF ADC-input
cap or the spare OPA4388 channel as a buffer. The ± 20 mV reading
requirement holds (reference drift 2.1 mV vs 5.2 mV before; divider 0.1 %
adds ≤ 3 mV), so **V_STOP, V_MAX50, E_adm and the 0.020 V reading-error term
are unchanged**; the worked example V_STOP = 1.939 V (power-arch §3.4) is
unchanged.

### 8.4 V_AC, V_bus and the comparators

| Signal | Old | New | Effect |
|---|---|---|---|
| V_AC / V_bus to ADC | ratio not fixed in Gate 1 | **1/22** (47.6 V → 2.16 V) | new value for firmware |
| LOWPK (TLV7034) | 16.0 VAC ± 3 % | 16.0 VAC ± 3 % → **14.5 VAC ± 3 % (v0.5, §15.1)** | v0.4: node kept, VREF tap scaled × 1.2; v0.5: divider retuned for 14.5 |
| PF | 13.5 V ± 3 % | 13.5 V ± 3 % | same method |
| HOLD_TRIP, DEAD / ACF | Gate 1 values | unchanged | same method |
| TLV3012 cell OV (M18, 2.65 V) | own 1.242 V ref | unchanged | not on VREF |
| TPS389001 V_SYS (3.10 V) | own ref | unchanged | not on VREF |

Assumption: the comparator references derive from VREF (Gate 1 did not
say). If they do, only the reference-tap resistors change; the thresholds
and their tolerances do not. **No threshold loses margin silently**: the
only margins that shrink are the three flagged in §8.1.

## 9. Q-E3: PTC coordination

> **Superseded by §14.4.6 (v0.4) and §15.4 (v0.5):** with the hardware shed the steady input is ≤ 0.373 A, so MF-MSMF050/60X-2 is back; G4/MF-R065 withdrawn.

Requirement (Gate 1, power-arch §2.3): **hold ≥ 0.35 A at 40 °C, trip ≤
0.9 A, ≥ 60 V.** Every polymer PTC found has Itrip/Ihold = 2.0 at a given
temperature, so hold and trip can only both pass if they are read at
different temperatures.

| Part | Package | Hold / trip at 0 °C | 23 °C | 40 °C | Source |
|---|---|---|---|---|---|
| Bourns MF-MSMF050/60X-2 | 1812 | — | 0.50 / 1.00 | 0.44 / ≈ 0.88 [trip inferred] | MF-MSMF Rev BE 09/26 |
| Bourns MF-R050 | radial 7.9 × 13.7 mm | 0.60 / 1.20 | 0.50 / 1.00 | **0.41 / 0.82** | MF-R Rev AR 09/26 |
| Bourns MF-R040 | radial | — | 0.40 / 0.80 | 0.32 / 0.64 (hold fails) | MF-R Rev AR |
| Littelfuse 1812L035/60MR | 1812 | — | 0.35 / 0.70 | < 0.35 (hold fails) | distributor listing |
| Littelfuse 1812L050/60MR | 1812 | — | 0.50 / 1.00 | ≈ 0.44 / 0.88 [unverified] | distributor listing |
| 1206/1210/2920 60 V | — | none found with hold ≥ 0.35 A at 40 °C | | | LCSC/maker search |

**Proposal (lead to rule; the requirement is not relaxed here):**

1. Read the trip limit at the same 40 °C design ambient as the hold. Then
   MF-R050 meets both (verified table) and MF-MSMF050/60X-2 meets both with
   the trip inferred.
2. Below 40 °C the trip current rises: 1.00 A at 23 °C, 1.20 A at 0 °C.
   Coordinate the downstream parts to that: upgrade bridge D1–D4 from
   MBRA1H100T3G (1 A) to **onsemi MBRS2H100T3G** (2 A, 100 V, SMB; LCSC
   C83299, 8369; +$0.6/unit; alternate Vishay SS2H10). R_S, the bulk cap
   ripple and the buck input see the same RMS current as before; only the
   fault-current path changes.
3. If trip ≤ 0.9 A must hold at 23 °C, no polymer PTC meets hold and trip
   together; the alternative is a lower hold (Gate 1 change) or an active
   current limit.

The BOM keeps MF-MSMF050/60X-2 (SMD, primary) and lists MF-R050 (radial,
13.7 mm tall: over the 13.5 mm zone, would need bending) as the alternate.

## 10. Q-E4: thin-stock parts and alternates

> **v0.4:** the LCSC SN74LVC1G17DBVR code used below (C19829662) is a TECH PUBLIC clone; see §14.8. SN74LVC2G74 is replaced by 1G74 latches (§14.2).

Stock is LCSC unless stated, 2026-12-11 (`hardware/bom/evidence/jlc-2026-12-11c.json`).

| Part | Stock | Approved alternate (pin/footprint) | Status |
|---|---|---|---|
| CSD19538Q3A | 4289 (cut tape $5.35; AT reel 6); TI direct 128 | none: CSD19537Q3 breaks leakage | **flag**: buy build quantity early |
| TPS3430WDRCR | 5 (Mouser stocked per Octopart earlier) | none with the same timing | **flag** |
| SN74LVC2G74DCUR | 6803 | SN74LVC2G74DCTRE6 (252) — different package (SM8) → second footprint, or DCUR only | ok |
| OPT3001DNPR | 3 | **VEML7700-TT second footprint** (3884), DNP | ok |
| SN74LVC1G123DCUR | 1377 | DCTR (1071), different package → second footprint | ok |
| EEUFR1J331 | 3 | **Rubycon 63ZLJ330M10X20** (7896), same 10 × 20 / 5 mm | ok |
| REF3025AIDBZR | 6 | REF3125 primary (28 112), REF3325 (10 901) | ok |
| SN74HC165PWR | stocked | SN74LV165APWR (6077), same TSSOP-16 | ok |
| SN74LVC1G17DBVR | 44 617 (C19829662) | Nexperia 74LVC1G17GV (3043) | ok |
| BT817Q-T | LCSC 0; **Newark 80** (authorized); Bridgetek direct $5.90 (2026-12-11, lead via Octopart) | BT817Q-R reel (same part); Crystalfontz BT817 module as chip fallback | ok (thin: buy build quantity early) |
| Newhaven ASXP | "Low Stock" | Crystalfontz CFAF480480A0-040TC (410), second footprint | ok |
| Molex 524352471 (option A) | 0 | Hirose FH12-24S-0.5SH(55) C202112 (2707) [contact side unverified] | flag (option A only) |
| WAGO 2601-3107 | 25 | WAGO 2604-3107 (0) | **flag**: buy build quantity early |
| Mill-Max 0951 | 0 at LCSC; Mill-Max/authorized not retrievable | Mill-Max 0988 | **flag** |
| Taoglas FXP73.07 | 0 | Molex 1461530050 (43) | **flag** |
| A121-001-T&R (U110; v0.9, CR-3) | Mouser 24,427; Digi-Key 16,151 (2026-12-13) | none (single source); deep stock | ok |
| STM32L431CBU6 (U111) | Newark 24,774; Avnet 1,544; LCSC 39 (2026-12-13) | STM32L431CBT6 LQFP48 **second footprint** (LCSC C277951 1,215) | ok (second footprint) |
| TCA9803DGKR (U113) | Digi-Key 5,427; Mouser 238 (2026-12-13) | TCA9802DGKR, same pinout (Mouser 8,364) | ok |
| ECS-240-8-36-RWN-TR (Y110) | Mouser 1,654 (2026-12-13) | YXC X322524MOB4SI (LCSC C70590, 273k) [verify load C] | ok |
| SKRTLAE010 | 9162 | Panasonic EVQP7C01P (11 530), second footprint | ok |
| ESP32-S3-WROOM-1U-N16R2 | 1269 | N16R8 (9710), same footprint | ok |

## 11. Mechanical v1.1 items

### 11.1 Body-detect loop → ARM clear in hardware

> **Superseded by §14.1 (v0.4): the circuit below is inverted** (closed loop gives BODY_OK = 0). Do not use.

Two detect pins at the ends of the J2 row, looped on the plate board.

```
DET_A pin ── 10 kΩ ERJ-P08 ── logic GND
DET_B pin ── 10 kΩ ERJ-P08 ──┬── node ── SN74LVC1G17 ── BODY_OK (high = body on plate)
                             ├── 330 kΩ to V_SYS
                             ├── 100 pF C0G to GND
                             └── PESD5V0S1BL to GND
BODY_OK ── SN74LVC1G08 input; output = existing ARM CLR term (WDO ∧ SUP_OK ∧ ¬HOLD_TRIP) ∧ BODY_OK
BODY_OK ── spare 74HC165 bit (firmware reads it; firmware is not in the path)
```

- **Loop closed:** node = 3.3 V × 20 k / 350 k = 0.19 V, below VT− min 0.89 V
  [SCES351Y]: 0.70 V margin.
- **Loop open, timing [calculated]:** τ = 330 kΩ × 1.01 × 110 pF ≈ 37 µs;
  node reaches VT+ max (1.92 V at VCC 3.0 V; ≈ 2.25 V interpolated at
  3.6 V) after ≈ 0.96 τ ≈ **35–40 µs**. Gates and latch < 20 ns.
  TPSI3050 turn-off ≤ 3 µs. All FET gates off within **≈ 0.05 ms**.
  Load current decays within ≤ 3 ms (inductive). **Loop open → outputs off
  ≤ 3.05 ms vs the ≥ 5 ms target: 1.95 ms margin.** This replaces
  mechanical's 3.1 ms estimate.
- **ARM cannot set while the loop is open**: CLR is dominant on the
  1G74 latch; ARM is 0 at power-on.
- **Faults:** detect line shorted to 30 VAC → 4.2 mA in the clamp,
  0.09 W in the 10 kΩ (ERJ-P08 is 0.66 W), ARM clears: fail-safe. Open
  pull-up or a node stuck low is latent (body-present forever) — covered by
  bench F9 (pull the body under a call); the 165 bit lets firmware detect a
  disagreement with its own state.
- **Contact order:** power pins make first and break last; detect pins
  are at the row ends and break first when the body is rocked off
  (mechanical to confirm the pin-length or plate-relief that guarantees it).

### 11.2 Spring contacts

**Mill-Max 0951-0-15-20-71-14-11-0 × 9** (7 circuits + 2 detect), SMT, gold.
Written rating [maker web, 0951 series page, accessed 2026-12-11]: **8 A at
30 °C rise, 6.4 A derated**, 100k cycles, −55…+125 °C, no discontinuity
> 1 µs at 10–2000 Hz 20 G. Alternate: Mill-Max 0988 (11 A, 8.8 A derated,
100k–1M cycles). **No break-under-load (hot-unplug) rating is published**
by Mill-Max for any series. **Unverified:** free length and stroke against
mechanical's 11.5 mm / ≥ 2.5 mm (the maker drawing needs a browser); a
custom length may be needed. Ask Mill-Max in writing for a break statement
at the current below.

**Current broken on pull-off.** Because ARM clears ≤ 0.05 ms after the
detect loop opens, the R/C pins break only the supply current, not a call:

| Case | Supply current, rms |
|---|---|
| Typical (cell charging, RX, backlight full, 24 VAC) | ≈ 0.11 A |
| Worst (real panel, TX, 17.5 VAC low line, PF ≈ 0.63) | ≈ 0.27 A (≈ 0.22 A at 24 V); peaks ≈ 3 × rms [estimate] |
| Cell charging alone adds | ≈ +0.01–0.02 A |

0.27 A at ≤ 33 VAC is near typical minimum-arc conditions for gold
contacts: **flag**; a maker statement is needed.

### 11.3 Antenna RF call

ESP32-S3-WROOM-1U (19.2 × 18 × 3.2 mm) is too tall for the 2.5 mm
under-panel zone, so it sits **outside the panel area**, in the right tall
zone (x +27…+47.3, y −19…+25; a 20.3 mm band fits). U.FL to a Taoglas
FXP73.07.0100A flex on the inner left wall (mechanical route B); board
copper pulled back to **x ≥ −33 on all layers** gives ≈ 15.8 mm clearance
to the flex. **Call: acceptable for the prototype, conditional on RF1**
(bench return-loss/RSSI check). Concern: the 4" panel's metal frame and
EMI shield edge at x ≈ −38.9 is only ≈ 9 mm from the flex at x ≈ −47.8,
with z overlap; if RF1 fails, move the flex to the top wall. FXP73
dimensions and cable route unverified (datasheet not retrieved);
mechanical to confirm.

### 11.4 Small parts

- **SW1:** Alps Alpine SKRTLAE010, side-actuated, actuator facing −y at the
  button-tab tip; pinhole per mechanical at x −32 (unchanged; the ALS
  beside it is at x −31, §30). Second footprint
  Panasonic EVQP7C01P.
- **Radar heights (v0.9, CR-3; replaces the PIR lens height, removed):**
  A121 seated 0.771–0.899 mm above the board front face; tab-back parts
  ≤ 0.6 mm; W1F window t 1.48, inner face z 27.92 (§31).
- **Supply current while the cell charges:** §11.2 table.

### 11.5 P35 outline

Adopted into `docs/interface-contract.md` v0.1: 94.6 × 82.6 mm
(x ± 47.3, y −35.3…+47.3), 4 × M2.5 (Ø 2.7) at (± 39.8, +31.5) and
(± 39.8, −30.5), sensor-to-heat 25 mm. **Note:** the 4" panel outline
(77.86 × 81.84 mm) exceeds the P35 72 × 72 mm pocket; with a 4" panel the
face is 101–109 mm (P40 class). Q-M4.

## 12. Questions for the lead

**New in v0.4 (review-1 fixes, §14):**

- **Q-E22 (Gate 1 changes G1–G6, §14):** please rule on each: G1 MODE from
  logic; G2 hardware low-line shed; G3 revised low-line guarantee; G4 PTC
  hold 0.53 A; G5 B4 1.817 J; G6 Q_CELL term with RUN_ON_AC and SHED.
- **Q-E19 (PTC, requirement change):** E needs hold ≥ 0.50 A at 40 °C at
  low line. No part meets that with trip ≤ 0.9 A (r ≤ 1.92 needed at
  0.35 A, and less at 0.5 A). MF-R065 trips at 1.30 A (23 °C) / 1.54 A
  (0 °C). Either raise the trip requirement (and show F1 and the switch
  path survive), or keep 0.9 A and accept low-line nuisance trips.
- **Q-E20 (560 µF fit and the PF bound):** 560 µF breaks the 2.603 s
  bound unless P_in ≥ 0.52–0.65 W. Choose (a) 330 µF default + 560 µF only
  with a switched bleed, (b) a new bound for 560 µF, or (c) drop the
  footprint. I recommend (a) or (c). E's minimum P_in with ACS stuck
  present is not established for 330 µF either (0.307 W needed at 30 VAC).
- **Q-E21 (inrush ratings, open):** AC03 pulse curve, bridge IFSM, F1 I²t,
  cap ripple/life still to be checked against §14.4.6 before schematic
  freeze.
- **Q-E23 (17.5 VAC convention):** EMF behind 5 Ω or terminal voltage?
  At the EMF the modelled terminal peak is below LOWPK max 16.48 V even
  at the Gate 1 calibration load (15.91 V rms-eq), so P1(g)/P3 "0 LOWPK"
  depends on this ruling; it predates E (§14.4.4).
- **Q-E24 (UX, via hw-ux):** with the shed, the screen goes dark under
  low line until firmware clears the latch; acceptable?
- **Q-E25 (D fallback DCX):** D needs a DCX line too; BT817 GPIO or the
  pin freed by the board-ID move. Only if D is revived.
- **Q-E26 (CHG_INH default):** 10 kΩ pull-down (charge allowed once
  firmware clears the shed). The shed covers reset; confirm.
  **v0.5: ruled (inhibit by default); now a 10 kΩ pull-up, §15.2.**
  **Q-E23 v0.5:** ruled (17.5 VAC is supported); LOWPK retuned, §15.1.
  **Q-E19 v0.5:** G4 withdrawn, §15.4.
- **Q-E13: superseded** by the hardware shed (§14.4). **Q-E16:** stays a
  bench check (§14.3); the "3.2 V target" option is withdrawn (no such
  OSEL). **Q-E17:** ΔV_lb is now 16.9 mV with R_path (§14.5).

**Earlier:**

- **Q-E1 (display): decided.** E is the baseline, D the fallback (Stefan,
  #3 7632669609). The 4.3" Crystalfontz panel remains the panel fallback.
- **Q-E7 (VA): superseded.** The limit is reopened until the MI and SP
  transformer ratings are known. Sized controls are in §3.9.9.
- **Q-E13 (low line, new, D and E):** at 17.5 VAC, V_bus min is
  12.48 V (E) and 12.93 V (D), below the 13.10–13.91 V PF trip and the
  P1(g) 14.4 V. Choose one, or a combination:
  - (1) a firmware `low_line_policy` on `ac = low` (14.75 V; my proposal);
  - (2) C_bulk 470–560 µF;
  - (3) move the PF threshold or the low-line guarantee (Gate 1 change).
  - hw-mechanical: does a Ø 12.5 × 20 can fit the right tall zone?
- **Q-E14 (backlight correction):** the earlier "half backlight still
  ≥ 300 cd/m²" was wrong. Half of the 70.6 mA budget is 150 min / 214 typ
  cd/m². Any BL_MAX below 70.6 mA breaks the UX ≥ 300 cd/m² floor on a
  min panel; hw-ux to note.
- **Q-E18 (SP budget, open input):** Sun Peaks is on a Caleffi ZSR106,
  20 VA for the whole panel, so the budget per thermostat is (20 − panel
  load) / 5, at most 4.0 VA. VA controls are required at SP (§3.9.9).
  Needed from the site:
  - the panel's own load;
  - whether each Nest uses C;
  - whether the zones share this transformer;
  - a label photo.
- **Q-E15 (site data):** AP RSSI at the MI and SP thermostat locations,
  to set the TX_CAP cost (Stefan).
- **Q-E16 (TPS61094 bypass margin):** ≈ 30 mV to bypass exit at a −2 %
  buck. Set VOUT target 3.2 V or the buck to 3.6 V at schematic; check on
  the bench.
- **Q-E17 (firmware constants):** ΔV_lb energy 0.15 → 0.16 J for E at
  full TX. Proposed firmware hold-up actions: backlight off at the
  AC_FAIL edge and TX_CAP 18 during hold-up, which bring the HA target
  from −17.5 % to +8.5 %. These are control-spec changes for the lead and
  hw-firmware.
- **Q-E3:** rule that trip ≤ 0.9 A is read at 40 °C, with the bridge
  upgrade to MBRS2H100T3G (§9).
- **Q-E2 follow-up:** accept the three shrunken margins in §8.1, and
  confirm the comparator references derive from VREF.
- **Q-E8: resolved** (lead, 2026-12-11). BT817Q-T is at Newark
  (authorized): 80 in stock at $10.41 for one. Bridgetek sells direct at
  $5.90 for 1–24. BOM U41 is now BT817Q-T from Bridgetek direct.
  - Still no pin-compatible capacitive-touch alternate (BT818 is
    resistive only), so the chip fallback remains a ready Crystalfontz
    BT817 module.
  - ST7701S DE-only mode is unverified (option B only).
  - Riverdi, Focus LCDs and Raystar catalogues
  were not reachable; someone with browser access should check them for
  a 3.5" 320×480 IPS CTP part.
- **Q-E9:** single-source / thin parts with no alternate: CSD19538Q3A,
  TPS3430, WAGO 2601-3107, Mill-Max 0951, Taoglas FXP73 (§10).
- **Q-E10:** spring-pin break-under-load statement and length/stroke
  variant (§11.2).
- **Q-C1 (cost):** ≤ $500 all-in for one unit is not met by the model at
  qty 1 ($841; ≈ $513 each for two). Choose: two-unit first build, fewer
  unique extended parts, or a different assembler.
- **Low-limit:** provisional A19, unverified; checked before fabrication.
- Q-E5 and Q-E6: accepted (no action).
- **Q-E11 and Q-E12: closed** by Stefan's decision (§3.9.13). The text
  below is kept for the record.
- **Q-E11 (option E VA, closed):** the S31's 11b 21 dBm row is 377 mA against the
  S3's 340 mA, so E is 5.45 VA worst and 4.65 VA with the half-backlight
  cap + CHG_INH, which fails 4.5 VA. It closes (4.15 VA) only with a
  PHY TX-power limit: no 11b, OFDM ≤ 17–18 dBm, BLE ≤ 11 dBm,
  802.15.4 ≤ 13 dBm. Gate 1 treats stack caps as defence in depth only.
  - Rule: either accept a TX-power limit as a VA control for E, or re-run
    power-arch §2.2 and §4 with S31 currents. Hold-up adds +0.15 J over
    the ride-through.
  - Also unverified: the TPS61094 boost-mode current against the
    module's ≥ 0.6 A supply recommendation.
- **Q-E12 (option E switch, closed):** keep D for the schematic. Switch to E when
  three things are true:
  - WROOM-1U-N16R16V is stocked at an authorized distributor;
  - the S31 HW design guidelines and errata are published;
  - Q-E11 is ruled.
  Someone with browser access should check Digi-Key, Mouser and Arrow for
  the S31 modules; automated retrieval failed.
  - E also gives up the Gate 1 "display has its own frame memory"
    property: the frame buffer is in PSRAM, as in A and B. Please confirm
    that is acceptable if E is adopted.

Cross-discipline (hw-mechanical via the lead):

- **Q-M4:** 4" panel needs a 101–109 mm face; the P35 pocket is 72 × 72.
- **Q-M8:** fallback 4.3" panel (105.5 × 67.2 mm class) needs a face of
  ≈ 115–120 mm [estimate]; a 3.5" 320×480 portrait panel (≈ 55 × 85 mm)
  ≈ 97–100 mm [estimate]. Please confirm.
- **Q-U1 (hw-ux via the lead):** is a rectangular 480×272 window in a
  square face acceptable for the fallback?
- **Q-M5:** antenna flex ≈ 9 mm from the panel frame (§11.3).
- **Q-M6:** detect pins must break first (§11.1); spring-pin free length.
- **Q-M7:** (v0.9, CR-3) radar envelope, W1F and ABS-P handoff (§31, contract §12); enclosure print cost estimate.

## 13. Datasheet index (all accessed 2026-12-11)

TI: CSD19538Q3A SLPS583B; CSD19537Q3 SLPS549B; TPSI3050 SLVSGO9C; TPS3430
SBVS366A; TPS61094 SLVSFH6C; LMR38010 SNVSC73B; LMR38020 SNVSC40E; TPS3890
SLVSD65A; TPS3840 SNVSB03E; TPS22918 SLVSD76C; TLV7034 SLVSE13J; TLV9064
SBOS839N; OPA4388 SBOS777D; ADS7953 SLAS605C; TLV3012 SBOS300C; SN74LVC2G74
SCES203Q; SN74LVC1G74 SCES794G; SN74LVC1G08 SCES217AA; SN74LVC1G11
SCES487J; SN74LVC1G123 SCES586E; **SN74LVC1G17 SCES351Y (Oct 2025)**;
SN74HC165 SCLS116H; OPT3001 SBOS681C; TPS61169 SNVSA40B; TPS61160A
SLVS937C. Espressif: ESP32-S3-WROOM-1/1U v1.8; ESP32-S3 v2.2; ESP32-P4 v0.7
(pre-release); ESP32-C6-MINI-1 v1.5; **ESP-IDF v6.1.1 `esp_lcd` RGB
driver source/API**. **Bourns MF-MSMF Rev BE 09/26; MF-R Rev AR 09/26.**
**Newhaven NHD-4.0-480480AF-ASXP-CTP spec rev "-" 09/03/2025;
NHD-4.0-480480AF-MSXP-CTP spec rev 1 02/18/2026. Crystalfontz
CFAF480480A0-040TC rev A0 2020-09-29.** **Mill-Max 0951/0988/0985/0914
series web pages** (ratings only). Diodes DMG2305UX, AZ23C2V7–C51. Vishay
VEML7700. Display controllers: Sitronix ST77903 P0.5, ST77916 V1.0, ST77922
V0.1, ST7701S V1.4; Solomon SPD2010 rev 0.50.

**Widened display study:** Bridgetek BT817/8 BRT_000302 v1.1 (BRT#154, via
Crystalfontz); Newhaven NHD-4.3-800480CF-ASXP-CTP spec rev 11 05/18/2026,
NHD-4.3-480272EF-ASXP-CTP spec, NHD-4.3-800480FT-CSXP-CTP spec rev 8
09/16/2026; Crystalfontz CFAF320480C7-035TC (2023-06-30),
CFA480480E0-040Tx family (2025-01-29), CFA800480E0-043SC (doc 5201),
CFAF480272H0-043SC (doc 4930). Winstar IPS TFT catalogue table (maker web
only).

**Option E (v0.2):** Espressif ESP32-S31 Series Datasheet pre-release v0.6;
ESP32-S31-WROOM-1 & WROOM-1U pre-release v0.5; ESP32-S31-WROOM-3 &
WROOM-3U pre-release v0.7; ESP32-S31 TRM pre-release v0.2; ESP-IDF `latest`
esp32s31 docs *RGB Interfaced LCD* and *RF Coexistence*. Newhaven
NHD-4.0-480480AF-ASXP-CTP spec re-read for RGB mode and recommended timing.
**Not available:** S31 Hardware Design Guidelines and SoC Errata (URLs
redirect, not published).

**v0.4 (review-1):** Newhaven NHD-4.0-480480AF-ASXP-CTP spec rev "-" re-read
for pins 5–40 and the 4-line serial mode (pp. 4, 7); TI SN74LVC2G74
SCES203Q (one flip-flop), SN74LVC1G74 SCES794G, SN74LVC1G17 SCES351Y,
TPS61094 SLVSFH6C Tables 7-1/7-4/8-2, LMR38020 SNVSC40E. **Cited but not
re-read for v0.4 (revision to record at schematic):** TLV7011,
SN74LVC1G04/1G32/1G07, Coilcraft XGL4020, Chemi-Con KZN, onsemi
MBRS2H100, Nexperia PESD5V0S1BL.

**Not retrieved:** Bridgetek site (BT817 obtained via Crystalfontz), Riverdi, Focus LCDs, Raystar catalogues, Winstar datasheets, Panasonic PIR (history; the PIR is removed by CR-3)
and EEUFR, Alps SKRT, Taoglas FXP73, Molex 1461530050, Mill-Max drawings,
WAGO, Littelfuse 454 and 1812L, TVS, Sensirion SHT4x, Eaton SCCT (Gate 1
values used), Vishay MCA/TNPW/AC03, Rubycon ZLJ, all low-limit thermostats.

## 14. Review-1 fixes (v0.4)

This section answers hw-reviewer's RETURNED review of cdf3b13 (#3 comment
7633188534), findings 1–7, 9 and 11, as routed by the lead (#3 comment
7633200878). Where it conflicts with an earlier section, this section
wins; the earlier sections carry a "superseded" note. Every number below
is **[calculated]** from the scripts in `hardware/power/` (run on
builder.mi, `python:3.12-slim`, Python 3.12.16) or cited to a datasheet.
Nothing has been built or measured.

**Gate 1 changes proposed here, for the lead's ruling** (none is made
silently):

| # | Change | Why | Section |
|---|---|---|---|
| G1 | TPS61094 MODE driven by logic (forced buck with AC present, auto on AC loss) instead of tied high | No OSEL setting gives both guaranteed bypass and a boost output above the supervisor (F5) | 14.3 |
| G2 | Hardware low-line shed (backlight off and charge paused below V_bus 18.0 V), latched until firmware re-enables | A firmware-only response cannot survive an abrupt sag (F3) | 14.4 |
| G3 | Revised low-line guarantee (no PF trip at 17.5 VAC **with the screen dark**; LOWPK per Q-E23) | The full-brightness guarantee cannot be shown (F3) | 14.4 |
| G4 | PTC hold requirement 0.35 A → 0.53 A at 40 °C (MF-R065), trip read at 23 °C | E's input current at 17.5 VAC is 0.493 A rms (F4) | 14.4.6 |
| G5 | B4 flash+persist energy gate 1.23 J → 1.817 J allocation (2.602 J limit) | E's 2.019 W stage load (F6) | 14.5 |
| G6 | Q_CELL charge-inhibit term uses RUN_ON_AC = AC_OK ∧ PF_OK instead of ¬AC_FAIL, and includes LL_SHED | Hardware hand-over to the cell on genuine AC loss (F3) | 14.4.3 |

### 14.1 Body-detect loop (finding 1, blocker)

**The v0.3 circuit was inverted** (the reviewer is right): the closed loop
pulled the node low, and the SN74LVC1G17 is non-inverting [TI SCES351Y
Oct 2025, §1 and Function Table], so BODY_OK was low with the body fitted.

**v0.4 circuit (non-inverting, fail-off).**

```
V_SYS ─ R47 10 kΩ (ERJ-P08) ─ DET_A ═ plate loop ═ DET_B ─ R48 10 kΩ ─┬─ NODE ─ U38 SN74LVC1G17 ─ BODY_OK
                                                                     ├─ R 330 kΩ to GND
                                                                     ├─ C 100 pF C0G to GND
                                                                     └─ D18 PESD5V0S1BL to GND
```

- Loop closed (body fitted): NODE = V_SYS × 330/(330 + 20) = **0.943 ×
  V_SYS** = 2.97 V at V_SYS 3.15 V, above VT+ max **1.92 V** at VCC 3.3 V
  [SCES351Y §6.5]. BODY_OK = 1.
- Loop open (body removed): NODE falls through 330 kΩ ∥ 100 pF + pin
  capacitance; τ ≈ 51 µs (330 kΩ × 155 pF incl. 50 pF stray allowance
  [estimate]). From 0.943 × 3.533 V it crosses VT− min [SCES351Y §6.5]
  within **≤ 59 µs**. BODY_OK = 0.
- **BODY_OK is an input to OK_ALL** (§14.2), which drives the ARM latch
  CLR̄. ARM clears asynchronously: 1G74 CLR̄→Q t_pd **≤ 6.2 ns**
  [SCES794G §6.6, 3.3 V]; EN_W/EN_Y/EN_G/EN_M gates (1G08/1G11) ≤ 5 ns
  each; TPSI3050 EN→gate off **≤ 3 µs** [SLVSGO9C §6.6].

**Truth table (fail-off proof).**

| Case | NODE | BODY_OK | ARM | Outputs |
|---|---|---|---|---|
| Power-up (SUP_OK low) | any | any | **held clear** (OK_ALL low via SUP_OK) | off |
| Watchdog reset (WDO low) | any | any | **held clear** (WDO in OK_ALL) | off |
| Body fitted, loop closed | 0.943 V_SYS | 1 | settable by ARM_SET | as commanded |
| Loop opens (body removed) | → 0 V | 0 within 59 µs | **cleared** | off |
| Body refitted (bounce) | toggles | toggles | stays clear: ARM is a latch, re-set only by an ARM_SET edge | off |
| NODE shorted to GND | 0 | 0 | clear | off (fail-off) |
| DET_A/DET_B shorted to each other (loop bypass on the board) | high | 1 | settable | **latent**: board fault defeats detect |
| 24 VAC on a detect line (miswire) | clamped by D18; every negative half-cycle pulls it below VT− | 0 at least once per cycle | cleared, cannot stay set | off; 34 V pk / 10 kΩ = 3.4 mA into D18; R48 58 mW |
| R47 open | → 0 V | 0 | clear | off |
| R 330 kΩ open, loop then opened | stays high (C holds) | **stuck 1** | not cleared by hardware | **latent**; firmware reads BODY_OK (165 byte 1 bit 2) and would not see the edge either → caught only by the bench / inspection |

The two latent cases need a board fault plus a body removal. They are
listed in the FMEA rows to be added to power-arch v7.7 (§14.9) with
detection by the bench P-new body test and an assembly check of R/C.

**Firmware rule:** ARM_SET only after BODY_OK has been 1 for ≥ 1 s
(debounce for refit and rocking). Firmware is not in the cut-off path.

**Time budget, loop open → outputs off (load current zero).**

| Step | Bound | Source |
|---|---|---|
| NODE falls below VT− | 59 µs | above |
| 1G17 + 1G08 (OK_ALL) + 1G74 CLR̄→Q + EN gates | < 0.03 µs | SCES351Y/794G/217AA |
| TPSI3050 gate off | 3 µs | SLVSGO9C |
| Contact bounce | none credited: the first open edge clears ARM; ARM cannot re-set without firmware | latch |
| Load current decay (TVS clamp at VBR min) | **≤ 3.12 ms** (33 VAC 50 Hz, PF 0.35, FX-1A and 2.35 A corners); 2.60 ms at 60 Hz; 1.79 ms at 24 VAC | `body_decay.out.md` |
| **Total** | **≤ 3.19 ms** vs the 5 ms lead target (mechanical: detect pins break ≥ 5 ms ahead of the power pins) | |

**No reduced-break-current credit is claimed.** The spring pins (§11.2)
are still treated as if they could break load current until the bench
test shows the sequence. New bench item **P-BODY** (§14.9): remove the
body under a simulated call at the 33 VAC 2.35 A corner and at the
FX-1A corner, scope DET_B, BODY_OK, ARM, gate and load current; pass =
load current < 10 mA before the first power pin breaks.

### 14.2 Latches and safety gates (finding 2, blocker)

> **v0.7:** the BL_EN_out row below (… ∧ SHED̅) is superseded by §17.8: BL_EN_out = BL_EN ∧ WDO.

**Correction.** SN74LVC2G74 is **one** D flip-flop with PRE̅/CLR̄ and
complementary outputs [TI SCES203Q, §1 and Functional Block Diagram], not
two latches. The v0.3 BOM line U14 is removed. The same error is in Gate 1
power-arch ("share one 74LVC2G74", ≈ line 1285); the v7.7 delta (§14.9)
corrects it. Each witness now has its own SN74LVC1G74DCUR [SCES794G].
LOCKOUT_BOTH is combinational (REQ_W1 ∧ REQ_Y1) as in Gate 1, not a latch;
the v0.3 BOM wording "LOCKOUT latch" was wrong.

**Storage elements (6 × SN74LVC1G74).** Active-low PRE̅/CLR̄. With PRE̅
and CLR̄ both low the 1G74 drives Q = Q̅ = 1 [SCES794G Function Table];
each latch below is arranged so that state is the safe one.

| Latch | PRE̅ | CLR̄ | D / CLK | Safe state | Both low → |
|---|---|---|---|---|---|
| ARM | high | **OK_ALL** = WDO ∧ SUP_OK ∧ HT_OK ∧ BODY_OK | D = OK_ALL ∧ AC_OK; CLK = ARM_SET ↑ | Q = 0 | n/a (PRE̅ tied high) |
| GAP | AC_OK ∧ WDO ∧ SUP_OK (1G11) | high | D = 0; CLK = CLR_GAP ↑ | Q = 1 (gap active, EN_Y blocked) | n/a |
| WDT_RST | **WDO** | delayed SUP_OK (power-on only) | D = 0; CLK = CLR_WDR ↑ | Q = 1 after any WDO | Q = 1 (witness reads "reset seen") |
| ACF_SEEN | AC_OK (active-low AC_FAIL line) | high | D = 0; CLK = CLR_WDR ↑ | Q = 1 after any AC_FAIL | n/a |
| LL_SHED | LL_OK ∧ SUP_OK ∧ WDO (1G11) | high | D = 0; CLK = BL_EN ↑ | Q = 1 (shed) | n/a |
| M18 cell OV | ¬CELL_OV (U7 TLV3012 output) | delayed SUP_OK (power-on only) | CLK low | Q = 1 (Q_CELL open) | Q = 1 (open) |

- WDT_RST and ACF_SEEN are cleared by the same CLR_WDR edge but are
  **separate storage elements**; each keeps its own state, so the W5
  proof cases (power-arch lines 1186–1201) carry forward unchanged: a
  stale witness alone cannot pass (both must read 0 after a CLR_WDR edge
  that follows the boot), and a reset reason alone cannot pass (it must
  agree with WDT_RST).
- **Simultaneous set and clear.** WDT_RST: if WDO falls while the
  power-on CLR̄ is still low, Q = 1 (reads "reset seen", the conservative
  answer). ARM: PRE̅ is tied high, so CLR̄ always wins.
- **165 byte 1** (status shift register U29): bit 0 WDT_RST, bit 1
  ACF_SEEN, **bit 2 BODY_OK, bit 3 LL_SHED, bit 4 MODE** (new); bits 5–7
  spare.
- **WDO** is the TPS3430 open-drain output: 10 kΩ pull-up to V_SYS
  [SBVS366A §7.3]. WDO → ESP32 CHIP_PU goes through a SN74LVC1G07
  open-drain buffer (U79) so the module's own CHIP_PU RC is not loaded by
  the logic inputs.

**Combinational gates.**

| Part | Qty | Functions |
|---|---|---|
| SN74LVC1G08 (AND2) | 7 | EN_G, EN_M, LOCKOUT_BOTH, PANEL_RST_out = PANEL_RST ∧ WDO, OK_ALL final stage, ARM D, RUN_ON_AC = AC_OK ∧ PF_OK |
| SN74LVC1G11 (AND3) | 8 | EN_W = REQ_W1 ∧ ¬REQ_Y1 ∧ ARM; EN_Y stage 1 = REQ_Y1 ∧ ¬REQ_W1 ∧ ARM; EN_Y stage 2 = (stage 1) ∧ AC_OK ∧ GAP̅; OK3 = WDO ∧ SUP_OK ∧ HT_OK; GAP PRE̅; BL_EN_out = BL_EN ∧ WDO ∧ SHED̅; LL_SHED PRE̅; Q_CELL inhibit = (CHG_INH ∨ SHED) ∧ RUN_ON_AC ∧ VIN_OK |
| SN74LVC1G04 (INV) | 3 | REQ_W1̅, REQ_Y1̅, MODE = ¬RUN_ON_AC |
| SN74LVC1G32 (OR2) | 2 | CHG_INH ∨ SHED; Q_CELL open = M18 ∨ inhibit |
| SN74LVC1G17 | 1 | BODY_OK |
| SN74LVC1G07 | 1 | WDO → CHIP_PU |
| SN74LVC1G74 | 6 | latches above |

All gates are single-gate TI LVC parts, 3.3 V on V_SYS; inputs that can
float at power-up have 10 kΩ pull-downs (MCU-driven requests) so every
enable is 0 until firmware drives it. Final gate topology is checked at
schematic by a truth-table test bench in CI (planned: a small Python
netlist evaluator over the KiCad netlist).

### 14.3 V_SYS rail, MODE and the buck (finding 5, blocker)

**Why the Gate 1/v0.3 arrangement fails.** TPS61094 [SLVSFH6C]: OSEL
gives 3.3 V or 3.0 V (no 3.2 V; v0.3's "VOUT target 3.2 V" was wrong).
In auto mode the part bypasses only when VIN ≥ VOUT target + bypass
entry threshold (50–150 mV) [Table 7-1, §7.3.1]:

- OSEL 3.3 V: guaranteed bypass needs VIN ≥ 3.399 + 0.150 = **3.549 V**,
  so the buck must sit ≥ 3.55 V min, i.e. ≥ 3.66 V max: over the S31
  module's **3.6 V absolute maximum** [S31-WROOM v0.5 Table 5-1].
- OSEL 3.0 V: bypass is easy, but on AC loss the boost output is
  **2.94 V** min, below the V_SYS supervisor max **3.137 V**: the hold-up
  would reset the MCU.

**v0.4 (Gate 1 change G1).** EN/MODE table [SLVSFH6C Table 7-4]: EN = 1,
MODE = 0 → forced buck (VOUT follows VIN through the bypass FET while
the cell is charged); EN = 1, MODE = 1 → auto. Wire
**MODE = ¬RUN_ON_AC = AC_FAIL ∨ PF** (1G04). With AC present the part is
in forced buck and V_SYS = VBUCK − I × R_byp; on AC loss MODE goes high
and the part boosts from the cell at OSEL **3.3 V**. EN = VIN_OK ∨
RUN_HOLD as Gate 1.

**Buck set point: LMR38020FSDDAR at 3.45 V** (feedback 0.1 % pair, MISC3).

| Item | Value | Margin | Source |
|---|---|---|---|
| VBUCK DC band | 3.391–3.509 V (±1.7 %) | FB reference tolerance + 0.1 % divider + load regulation, as encoded in 
ail_e.py | SNVSC40E §6.5 |
| V_SYS max (light load + 25 mV step overshoot) | **3.533 V** | **+67 mV** to 3.6 V abs max | `rail_e.out.md` |
| V_SYS min at 0.698 A, R_byp 1.5 × typ (225 mΩ) | **3.200 V** | **+50 mV** to P8 3.15 V; +63 mV to supervisor max | `rail_e.out.md` |
| R_byp that still meets P8 | 296 mΩ (typ 150 mΩ; no max in SLVSFH6C) | bench (Q-E16) | |
| I_VBUCK (V_SYS 0.641 + charge 0.057 + LED driver 0.330) | **1.028 A** | vs 2 A rating; LS limit min 1.8 A | SNVSC40E |
| Thermal rise (RθJA 42.9 °C/W, 70 % of loss in IC) | 19 °C at 13.1 V in, 27 °C at 41.5–46.7 V | | |
| L2 XGL4020-222MEC peak | **3.31 A** (valley max 2.6 A + ripple at 0.5 MHz, 1.30 V) | Isat 4.4 A (25 %) | SLVSFH6C Table 8-2 |
| Boost-mode current at the cell floor (Eq. 4, η 0.85, coincident load) | see §14.5: min V_t margin +0.089 V | | `holdup_e2.out.md` |

- **Both buck variants.** LMR38020FSDDAR (FPWM, fixed frequency) is the
  baseline because it removes light-load PFM ripple on V_SYS; its light-
  load loss is not given numerically [SNVSC40E] and is a bench item.
  LMR38020SDDAR (PFM) is the same die and pinout and is an approved
  alternate with the same set point. The 1 A LMR38010 alternate is
  dropped.
- **Start-up.** TPS61094 ISS (VOUT soft-start current) is 300 mA typ at
  VOUT < 0.4 V and ≥ 500 mA at 1.8 V, **no maximum** [SLVSFH6C §6.5];
  the buck's LS limit (≥ 1.8 A) bounds it. Start-up droop and any hiccup
  are bench item **P-START** (§14.9). The S31's ≥ 0.6 A supply
  recommendation is met with 1.8 − 1.028 A in hand at full load.
- **Not characterised by TI:** a MODE change while running. Bench item
  **P-MODE**: toggle AC at full load, scope V_SYS for droop below 3.15 V.
- **Backlight driver** (TPS61169) moves from V_SYS to **VBUCK**, so its
  0.33 A is not in the bypass path and not on the cell.

### 14.4 Low line, bulk capacitance, PF timing and PTC (findings 3 and 4, blockers)

#### 14.4.1 What firmware alone can do

Abrupt sag 24 VAC (0.5 Ω) → 17.5 VAC (5 Ω source), worst of 12 phases,
50/60 Hz, C −20 %, R_S +5 %, at the full envelope load 3.315 W
(`lowline_dyn.out.md`): V_bus min **6.60 V (330 µF) / 9.47 V (560 µF)**,
well below the PF max 13.91 V. The `ac = low` state (10 s, needs
AC_FAIL clear) cannot act in time. **A firmware-only low-line policy
fails** (the reviewer is right).

#### 14.4.2 Hardware low-line shed (Gate 1 change G2)

- **TLV7011DCKR** (U78, push-pull, 3.3 V on V_SYS) compares a 0.1 %
  divider tap of V_bus with VREF 2.5 V: **LL_OK = 0 when V_bus < V_LL =
  18.0 V**. Hysteresis set by a feedback resistor at schematic.
- LL_OK̅ presets **LL_SHED** (1G74, §14.2). SHED = 1 forces the backlight
  off (BL_EN_out = BL_EN ∧ WDO ∧ SHED̅) and pauses charging through the
  Q_CELL term. TX is not touched by hardware.
- **Reset default = shed.** SUP_OK and WDO are in the PRE̅ term, so at
  power-up and after any watchdog reset the backlight is off and charge
  is paused until firmware clears the latch by a BL_EN rising edge with
  LL_OK = 1. The latch cannot clear while LL_OK = 0 (PRE̅ wins).
- **Tolerance band** of V_LL: **±5.8 % allocated** (16.95–19.05 V):
  VREF 0.2 %, divider 0.2 %, TLV7011 offset and hysteresis to be shown
  inside it at schematic [allocation, not yet a computed stack].
- **The shed does not act at nominal supply.** The full envelope reaches
  the top of the band (19.05 V) only below **22.2 VAC** with a 5 Ω
  source (20.9 VAC at 0.5 Ω) for 330 µF, 21.6 / 20.2 VAC for 560 µF.

| Case (worst of phases, 50/60 Hz, C −20 %, R_S +5 %, 5 Ω) | 330 µF | 560 µF | vs PF max 13.91 V |
|---|---|---|---|
| Abrupt sag 24 → 17.5 VAC, V_LL nominal 18.0 V | 14.70 V | 15.51 V | +0.79 / +1.60 V |
| **Abrupt sag, V_LL at band bottom 16.95 V** | **14.34 V** | **15.51 V** | **+0.43 / +1.60 V** (`lowline_band.out.md`) |
| Steady 17.5 VAC, shed held, TX 21 dBm envelope | 14.70 V | 15.51 V | +0.79 / +1.60 V |
| Steady 17.5 VAC, shed held, TX_CAP 15 | 16.26 V | 16.89 V | +2.35 / +2.98 V |
| Start-up / reset / reconnect at 17.5 VAC with reset defaults (backlight off, charge paused, radio off: 1.044 W) | 18.36 V | 18.77 V | +4.45 / +4.86 V |
| Slow sag: same as steady (the shed acts at ≥ 16.95 V, before the bus reaches PF) | 14.70 V | 15.51 V | |

V_LL at 16.0 V would fail 330 µF (13.81 V); V_LL ≥ 17.0 V is required.
**Flag (margin lost against a Gate 1 target):** the P1(g) target is
V_bus ≥ 14.4 V. 330 µF at the V_LL band bottom gives **14.34 V, −0.06 V**
against it (still +0.43 V to PF max). Either tighten the V_LL band (a
computed stack at schematic) or re-state P1(g) as PF max + guard; lead
to rule (Q-E22, G3). **v0.5: ruled; P1(g) is now PF max + 0.4 V
(14.31 V), +0.43 V passes (§15.3).**

#### 14.4.3 Charge pause hand-over and hard faults

- Q_CELL open = M18 ∨ ((CHG_INH ∨ SHED) ∧ **RUN_ON_AC** ∧ VIN_OK)
  (Gate 1 change G6: RUN_ON_AC = AC_OK ∧ PF_OK replaces ¬AC_FAIL). On a
  genuine AC loss either AC_OK or PF_OK falls, the inhibit term goes to 0
  and **Q_CELL closes in hardware**; MODE goes to auto in the same edge.
  No firmware is in the hand-over. The cell-to-SUP reconnect step is in
  bench P-MODE.
- **Hard faults unchanged:** M18 (cell OV) still opens Q_CELL regardless;
  ACS (DEAD/LOWPK), PF, hold timer, supervisor and watchdog paths are not
  touched by the shed. A sag that does reach PF still trips; the shed
  only changes how often a true 17.5 VAC supply gets there.

#### 14.4.4 Revised low-line guarantee (Gate 1 change G3; lead ruling needed)

The Gate 1 guarantee "no false AC trip at 17.5 VAC" with full UX
**cannot be shown**: at full brightness and 21 dBm TX the bus reaches
6.6–9.5 V on an abrupt sag. The guarantee I can show:

> **At 17.5 VAC rms (source EMF, 5 Ω source), for both cap fits, the
> board does not assert PF in any of: cold start, watchdog reset,
> reconnect, abrupt sag from 24 VAC at any phase, slow sag; with no
> firmware action. In that state the screen is dark (hardware shed) and
> charging is paused; TX is unrestricted. Worst margin to PF max:
> +0.43 V (330 µF, V_LL at band bottom).**

**What this does not show: LOWPK.** LOWPK (15.52–16.48 VAC rms-
equivalent, bench-plan P3) watches the terminal peak. In the same model
the terminal peak at 17.5 VAC EMF behind 5 Ω is **16.15 V rms-eq in the
shed state** and 15.91 V at the **Gate 1 calibration load** itself
(`envelope.out.md`), both below LOWPK max 16.48 V. So under this
convention Gate 1's own P1(g) "0 LOWPK" would not hold either; this is a
convention question that predates E, not something the shed can fix
(the shed lowers the load but the 5 Ω drop at the peak remains).
**Q-E23:** is 17.5 VAC defined at the source EMF or at the terminal? If
at the terminal, the 5 Ω drop is not added and the LOWPK margin must be
recomputed from the terminal waveform (not yet done); if at the EMF, the
LOWPK threshold or the 5 Ω source assumption needs the lead's review. I
do not claim "no AC_FAIL" until this is ruled. **v0.5: ruled (EMF, 17.5 VAC
supported); LOWPK retuned to 14.5 VAC ± 3 %, §15.1.**

UX impact: below ≈ 21–22 VAC under heavy load the screen may go dark
until firmware clears the shed (it can only do so when LL_OK = 1). hw-ux
to note (Q-E24).

#### 14.4.5 Bulk cap fits and the PF backup bound

**Exact 560 µF part:** Chemi-Con **EKZN630ELL561MK25S** (63 V, 560 µF,
Ø 12.5 × 25 mm, KZN series) on a **second footprint, DNP by default**
(BOM 10b). 330 µF EEU-FR1J331 stays fitted. Fit policy: 560 µF only by
a lead decision after the P2/P7 bench rows (Q-E20).

FM15 de-energised backup bound = t_PF + HOLD_TRIP 1.60 s + EN off + 3 ms
decay; approved **2.603 s** (`pf_inrush.out.md`):

| Fit | Corner | t_PF | Bound | vs 2.603 s |
|---|---|---|---|---|
| 330 µF | 30 VAC, P_in 0.31 W (Gate 1 slow corner) | 0.99 s | 2.59 s | ok |
| 330 µF | 33 VAC, 0.31 W | 1.24 s | 2.84 s | exceeds |
| 330 µF | 30 VAC, 0.20 W | 1.54 s | 3.14 s | exceeds |
| 560 µF | 30 VAC, 0.31 W | 1.68 s | 3.28 s | exceeds |
| 560 µF | 33 VAC, 0.20 W | 3.25 s | 4.85 s | exceeds |

Minimum bus input power that keeps 2.603 s: **330 µF 0.307 W (30 VAC) /
0.383 W (33 VAC); 560 µF 0.521 / 0.650 W.** E's minimum P_in with ACS
stuck present is **not established** (the Gate 1 0.31 W slow corner was
for S3/QSPI). Result: the 330 µF fit preserves the approved bound only
at the Gate 1 corner; the 560 µF fit breaks it unless a bleed load of
≥ 0.52–0.65 W is guaranteed. I do not change the bound. Options for the
lead (Q-E20): (a) 330 µF default, 560 µF only with a hardware bleed that
switches on at AC_FAIL; (b) accept a 560 µF bound of 3.3–4.9 s; (c)
drop the 560 µF footprint. My recommendation: **(a) or (c)**; the hardware
shed already gives 330 µF positive margin.

#### 14.4.6 Inrush, stress and PTC (finding 4)

| Fit | V_pk | I_pk | E in R_S | I²t | 5τ |
|---|---|---|---|---|---|
| 330 µF (+20 %) | 40.8 V (30 VAC) / 45.1 V (33 VAC) | 4.92 / 5.44 A | 0.330 / 0.402 J | 0.040 / 0.049 A²s | 16 ms |
| 560 µF (+20 %) | same | 4.92 / 5.44 A | 0.560 / 0.682 J | 0.068 / 0.082 A²s | 28 ms |

Not yet checked against the part ratings (not retrieved): AC03 8.2 Ω
pulse energy curve, bridge IFSM (MBRA1H100: 1 A part; MBRS2H100T3G
proposed), fuse I²t (F1 code unverified), cap ripple current and life.
Repetition at 1 s gives a mean 0.33–0.68 W in R_S. These checks are
listed as open (Q-E21) and must close before schematic freeze.

**PTC.** E's envelope input current at 17.5 VAC is **0.493 A rms**
(330 µF; 0.470 A at 560 µF), so the v0.3 MF-MSMF050/60X (hold 0.44 A at
40 °C) would nuisance-trip at low line. With the Bourns derating factors
(0.88 at 40 °C, 1.18 at 0 °C), hold ≥ 0.35 A and trip ≤ 0.90 A need
trip/hold ratio r ≤ 1.92; MF-MSMF has r = 2.0. Proposal (Q-E19, Gate 1
change G4): **Bourns MF-R065** (radial): hold 0.65 A / trip 1.30 A at
23 °C; **0.53 A hold at 40 °C**; trip 1.54 A at 0 °C; 15.2 mm tall
[MF-R Rev AR 09/26]. This **raises** the trip current, so the 0.9 A trip
requirement cannot hold with it; the lead must rule whether the
requirement is about downstream wiring (then F1 and the TPSI/FET path
must be shown to survive 1.54 A for the PTC time-to-trip) or keep 0.9 A
and accept low-line nuisance trips above 0.44 A. The bridge goes to
MBRS2H100T3G (2 A) either way. **v0.5: superseded by §15.4** (0.493 A
was the full envelope at 17.5 VAC, which the shed does not allow; the
hardware-reachable maximum is 0.373 A; MF-MSMF050/60X-2 is back).

### 14.5 Hold-up (finding 6, blocker)

`holdup_e2.out.md`: explicit stage loads, cell ESR 0.15 Ω + Q_CELL
0.10 Ω, η 0.85 at the coincident current (TI Eq. 4 estimate), C_w 8.98 F
and C_low 8.2 F, no software shedding credited.

- **Stage load 2.019 W** for ride-through (1.2 s), flash (0.6 s) and
  persist (0.3 s): CPU 0.198 + sensors 0.033 + TPSI 0.082 + logic 0.010 +
  panel logic 0.247 + RGB 0.080 + TX 1.369 (21 dBm 11b + 10 %). The
  backlight is on VBUCK, not the cell. **No credit for shedding the
  panel logic or capping TX.**
- From the ready floor 2.2725 V:

| C | after persist OCV | true reserve (of usable at V0) | Eq. 4 worst margin (persist) | I_cell peak |
|---|---|---|---|---|
| 8.98 F | 1.9609 V | **37.2 %** | +0.133 V | 1.50 A |
| 8.2 F | 1.9272 V | **31.0 %** | +0.089 V | 1.54 A |

- "Reserve" is now the energy left above the boost cut-off as a share
  of the usable energy at V0, as Gate 1 defines it, **not** headroom
  over demand (the v0.3 "44 %" was headroom; the reviewer is right).
- **Lowest start OCV** that still leaves ≥ 25 %: **2.2034 V** (ready
  floor 2.2725 V, +69 mV). Smallest effective C: **7.58 F**.
- **HA attempt** (best effort, not guaranteed): V_STOP **1.9457 V**;
  the earliest stop OCV is 2.1595 V, so from the ready floor the attempt
  is **always cut** by the stop rule; it completes only from ≥ 2.55 V
  (charger maximum). HA stays best effort and non-gating. v0.3's "+8.5 %
  with mitigations" is withdrawn.
- **No RING_VALID** (no history): V0_hi = 2.55 V gives V_STOP 2.0164 V;
  nothing after flash is guaranteed; each step is admitted against the
  stop. Below the ready floor, Gate 1's admission rule (no new call
  until ready) is unchanged.
- **V_SUP measurement allowance:** 20 mV in the stop formula vs VREF
  0.2 % + divider 2 × 0.1 % + ADS7953 ±1 LSB at 2.2 V ≈ 9.4 mV.
- **B4 (Gate 1 change G5):** flash + persist at 2.019 W may take up to
  1.289 s, i.e. **2.602 J limit**; allocation 0.9 s = **1.817 J**
  (Gate 1 B4: 1.23 J).
- **Outputs off is independent of the cell** (unchanged): the AC-loss
  cut-off (§4 of power-arch) and body detect act in hardware; the cell
  only powers V_SYS.
- **Caps:** any hold-up TX cap is min(hold-up cap, site cap, low-line
  cap); a hold-up cap never relaxes a stricter one. TX18 during hold-up
  is a sensitivity only (reserve 47.8 %), not credited.
- P8 must prove completion and ≥ 25 % true reserve after persist **and**
  after optional HA traffic (§14.9).

### 14.6 VA envelope (finding 7)

One model, `envelope.py`, with every rail term tagged **B** (bounded by
a datasheet max) or **E** (estimate) (table in `hardware/power/README.md`).
Brightness at the panel's rated **140 mA × Vf max 6.8 V**; TX at the S31's
highest row (11b 21 dBm, 377 mA typ, +10 %); charging at ICHG +20 %.
Corners: 24/30 VAC, 50/60 Hz, C ±20 %, R_S ±5 %, η 0.80.

| State | Rail W | Steady VA (330/560) | 200 ms return (330/560) | 10 s return (330/560) |
|---|---|---|---|---|
| **Envelope (all max)** | 3.315 | **6.87 / 6.86** | **13.91 / 17.67** | **7.07 / 7.24** |
| TX_CAP 18 | 3.035 | 6.34 / 6.33 | 13.59 / 17.39 | 6.56 / 6.73 |
| TX_CAP 15 | 2.908 | 6.10 / 6.09 | 13.45 / 17.26 | 6.33 / 6.51 |
| charge paused | 3.139 | 6.53 / 6.53 | 13.71 / 17.49 | 6.75 / 6.92 |
| TX_CAP 15 + charge paused | 2.732 | 5.76 / 5.76 | 13.26 / 17.09 | 6.00 / 6.19 |
| TX15 + paused + backlight off | 1.612 | 3.61 / 3.61 | 12.19 / 16.12 | 3.97 / 4.24 |
| [cond.] LED 70.6 mA | 2.759 | 5.81 / 5.81 | 13.29 / 17.12 | 6.05 / 6.24 |

- **v0.3's 5.41 VA used a 70.6 mA backlight ceiling; at the rated
  140 mA E is 6.87 VA steady.** Rows at 70.6 mA are marked [cond.] and
  earn no closure credit until through-cover luminance at that current
  is measured above the UX floor (Q-E14).
- **E terms are not bounds:** the S31 v0.6 Table 5-5 gives typical
  currents at 25 °C, 3.3 V. The envelope is an envelope of the listed
  inputs; P1/P3 close it. No TWT or duty-cycle credit is taken.
- **Return windows** are simulated from an empty bulk cap at 30 VAC,
  first-sample window: the 200 ms VA is dominated by the cap charge.
- **SP:** at 6.87 VA a thermostat alone exceeds the ≤ 4.0 VA equal-
  allocation ceiling (Q-E18) unless the screen is dark; SP remains
  unqualified (finding 8 is the lead's).
- Not modelled (open): RSSI-dependent TX time, BLE/802.15.4 rows
  (lower than 11b 21 dBm in Table 5-5), cap persistence across reboots
  (firmware: defaults are the SP-safe values until a valid config is
  read; Q-E18 ruling).

### 14.7 Pin and FFC contract (finding 9)

**Init interface correction.** Newhaven NHD-4.0-480480AF-ASXP-CTP spec
rev "-" p. 4 lists pin 38 **DCX** and p. 7 specifies the **4-line**
serial write protocol ("4-Wire SPI", p. 2). v0.3 assumed 3-wire 9-bit;
corrected: CSX + DCX + SCL + SDA, 8-bit, write only.

**E pin map v0.4** (replaces §3.9.3; S31-WROOM-1U v0.5 pad names).

| GPIO | Signal | Dir | Pull | FFC pin (TFT 40p / CTP 6p) | Note |
|---|---|---|---|---|---|
| 42, 46, 47, 48 | REQ_W1, REQ_Y1, REQ_G, REQ_M | out | 10 k down | — | safety; no strap/LCD/JTAG/USB function |
| 49–53 | ARM_SET, WDI, CLR_GAP, RUN_HOLD, CLR_WDR | out | 10 k down | — | safety |
| 0 | AC_FAIL | in | per power-arch | — | |
| 1 | CHG_INH | out | **10 k up** (v0.5) | — | 1 = inhibit (default through reset/boot); firmware drives 0 to allow charging; shed still pauses in hardware (§15.2) |
| 4 / 5 / 6 | SPI3 SCK / MOSI / MISO | io | — | 39 SCL / 40 SDA (via 1 kΩ) / — | ADC + 165 + ST7701 init (write only) |
| 7 / 2 | ADC_CS / STAT_LD | out | 10 k up | — | |
| 25 | ST7701 CSX | out | 10 k up | 37 | |
| **43** | **ST7701 DCX** | out | — | **38** | was "DE spare" in v0.3 |
| 8–12 | B3–B7 (DATA0–4) | out | — | 24–28 | 33 Ω arrays |
| 13–18 | G2–G7 (DATA5–10) | out | — | 15–20 | |
| 19, 35, 38, 39, 3 | R3–R7 (DATA11–15) | out | — | 8–12 | |
| — | R0–R2, G0–G1, B0–B2 | — | GND | 5–7, 13–14, 21–23 | unused LSBs tied low: white = 248/252/248 of 255 |
| 40 / 44 / 45 | PCLK / HS / VS | out | — | 30 / 32 / 33 | |
| — | DE | — | 10 k to GND | 34 | HV mode (DE ignored, p. 9) |
| 24 | PANEL_RST → (∧ WDO) → RESETX | out | 10 k down | 31 | |
| 20 / 21 | I²C SDA / SCL | io | **4.7 kΩ** shared | CTP 4 / 3 | SHT45, OPT3001, FT5426G (0x38) |
| 54 / 55 | TOUCH_RST / TOUCH_INT | out / in | 10 k down / 10 k up | CTP 6 / 5 | |
| 22 / 23 | BL_PWM / BL_EN | out | 10 k down | — | BL_EN gated by WDO and SHED̅ |
| 56 / 57 | **RADAR_EN** (v0.9, CR-3) / RECOVERY_BTN | out / in | 10 k down / 10 k up | — | 165 byte 1 bit 7 = RADAR_WAKE (§31) |
| 33 / 34 | USB D− / D+ | — | — | — | test pads |
| 58 / 59 | UART0 TX / RX | — | — | — | TC2030 |
| 61 / 60 | BOOT / ROM-log straps | strap | 10 k up | — | TC2030 |
| 36 | VDD_SPI strap | strap | 10 k up | — | |
| 37 | **strap, reserved, NC** | — | — | — | not a spare |
| — | Power | — | — | TFT 1 LED_K, 2 LED_A, 3/29/36 GND, 4 VDD; CTP 1 VDD, 2 GND | |

- **Colour wiring:** COLMOD 24-bit (the panel's native bus) with RGB565
  on the MSBs and LSBs tied low; the ST7701 then needs no 16-bit pin
  remap. Polarities and PCLK edge are set in RGBCTRL during init
  [ST7701S V1.4; module strapping unverified → bench P-PANEL].
- **Spare GPIO: 0.** Board revision ID moves to ADS7953 **CH12** (0.1 %
  divider pair, MISC3); `board_rev = round(code × 8 / 4096)`.
- **I²C 4.7 kΩ** (Newhaven p. 4 "requires 4.7 kΩ"): t_r ≈ 0.847 × 4.7 kΩ
  × 80 pF ≈ 318 ns [estimated bus C]. 100 kHz (t_r ≤ 1000 ns) is
  guaranteed; 400 kHz (≤ 300 ns) only if the bench measures it.
- **Reset ownership:** RESETX = PANEL_RST ∧ WDO (1G08), so the panel is in
  reset whenever the watchdog fires or firmware holds it; no contention
  (single driver per net). CHIP_PU is driven only by the 1G07 open drain
  and the module RC.
- **eFuse/recovery:** no eFuse is burnt in prototypes (JTAG stays on USB;
  secure boot and flash encryption off). Recovery: TC2030 UART0 + BOOT
  (GPIO61) or USB Serial/JTAG.
- **Preview-driver stress checks (bench P-PANEL):** RGB at 25 MHz from
  PSRAM during flash writes (NVS persist), Wi-Fi TX at 21 dBm, and a
  watchdog reset mid-frame (image must blank: BL off, RESETX low).
- **D fallback delta:** D also needs DCX. Options: a BT817 GPIO via
  REG_GPIOX [unverified that it can be driven during init], or a pin
  freed by the board-ID move to the ADC. To settle if D is revived.

### 14.8 Scaling, sources and purchasing (finding 11)

**One scaling table (V_OFS 0.30 V; replaces §8.1 where it used 0.25 V).**
VREF REF3125 2.500 V ±0.2 % [TI REF31xx datasheet; revision to cite at schematic]; ADC full
scale 2.5 V (ADS7953 range 1).

| Quantity | Value |
|---|---|
| Terminal string tap at 33 VAC peak | 2.13 V (30 VAC: 1.93 V) |
| Upper clip (2.475 − 0.30) × 26 | **56.55 V** (v0.3 §8.1: 56.07 V) |
| Lower clip | **−7.8 V** (v0.3: −6.3 V) |
| Comparator threshold nodes | unchanged in absolute volts, so offset, hysteresis and dynamic behaviour are unchanged from Gate 1; only VREF 0.2 % and tap 0.1 % tolerances enter, the same as Gate 1 |

**Sources and purchasing.**

- BOM column **`purchase_path`** added: maker direct, authorized
  distributor (Octopart / findchips snapshot 2026-12-11), "TO CONFIRM:
  LCSC reference price", or PLACEHOLDER. No listed quantity is a
  purchase commitment.
- **Clone caught:** LCSC C19829662 "SN74LVC1G17DBVR" is a **TECH PUBLIC**
  part, not TI. The BOM now cites the TI part (C7836, 2 at LCSC; TME
  12 049) and Nexperia 74LVC1G17GV as alternate. Every other logic code
  was checked to be TI (`hardware/bom/evidence/jlc-2026-12-11d..g.json`).
- **F1** (Littelfuse NANO2 454 2.5 A): orderable code **unverified**;
  priced with a placeholder, purchase_path PLACEHOLDER.
- **Low-limit thermostat:** procurement and installation **on hold**
  until exact MPN, setpoint/differential, minimum load at 24 VAC,
  life/mounting and independent heat-only wiring are verified (§6).
- **Alternates are classified** in the BOM `alternate` column: pin- or
  footprint-compatible qualified alternate, "second footprint", or
  "none" (single source: CSD19538Q3A, TPS3430, TPS61094, Q-E9).
- **Cost after the v0.4 BOM** (`bom_totals.py`, model, not a quote):

| Option | Board qty 1 / 2 / 10 / 100 | All-in qty 1 / 2 / 10 / 100 |
|---|---|---|
| **E (baseline)** | $729.61 / 397.56 / 235.10 / 175.69 | **$849.61 / 517.56 / 335.10 / 255.69** |
| D (fallback) | $744.97 / 405.25 / 239.99 / 180.38 | $864.97 / 525.25 / 339.99 / 260.38 |

  +$24 at qty 1 vs v0.3 (extra logic, 2 A buck, XGL inductor, MF-R PTC,
  DNP 560 µF not counted). The $500 one-off target is still not met
  (finding 12 is the lead's). **v0.5 re-run** (PTC back to MF-MSMF050):
  E $850.20 / 517.86 / 335.37 / 255.87 all-in; D $865.57 / 525.55 /
  340.26 / 260.55.

### 14.9 Power-architecture v7.7 and bench-plan v8.7 deltas (finding 13, draft)

Drafted for the lead in `docs/deltas/power-architecture-v7.7-delta.md`
and `docs/deltas/bench-plan-v8.7-delta.md`. They are proposals: main's
Gate 1 files are not edited on this branch.

## 15. Ruling follow-up (v0.5)

Lead rulings #3 comment 7634817587. Model: `hardware/power/lowpk_ptc.py`
→ `lowpk_ptc.out.md` (builder.mi, python:3.12-slim, same bridge model as
`envelope.py`). Calculations, not measurements.

### 15.1 Q-E23 (a): LOWPK retune

Ruling: 17.5 VAC is a supported supply, so neither PF nor AC_FAIL may
assert there. Convention used: 17.5 VAC rms **source EMF behind 5 Ω**
(power-arch §2.2), terminal waveform as seen by the ACS.

**Terminal peak at 17.5 VAC** (rms-equivalent; corners 50/60 Hz, C ±20 %,
R_S ±5 %, η 0.80; `lowpk_ptc.out.md` A, B):

| Case | 330 µF | 560 µF | vs old LOWPK max 16.48 |
|---|---|---|---|
| Steady, hardware shed (2.019 W, worst state the hardware holds) | 15.81 V | 15.79 V | −0.67 / −0.69 V |
| Steady, Gate 1 calibration load (1.946 W) | 15.87 V | 15.84 V | −0.61 / −0.64 V |
| Steady, shed + TX_CAP 15 (1.612 W) | 16.10 V | 16.08 V | −0.38 / −0.40 V |
| Steady, reset defaults (1.044 W) | 16.50 V | 16.49 V | +0.02 / +0.01 V |
| Abrupt sag 24 → 17.5 VAC, 12 phases, V_LL 16.95 / 19.05 V | 15.82 V | 15.80 V | −0.66 / −0.68 V |

Worst: **15.79 V**. The old LOWPK (16.0 ± 3 %) fails at 17.5 VAC in every
loaded state, including Gate 1's own calibration load; it is not an E
effect.

**Candidates** (± 3 %, timer 12.5 ms ± 10 % unchanged; DEAD window taken
at the LOWPK band minimum with DEAD max 6.72 V):

| LOWPK nominal | Band | Margin at 17.5 VAC | DEAD window 60 / 50 Hz | vs DEAD min 2.70 ms | vs fallback 1.98 ms |
|---|---|---|---|---|---|
| 14.0 VAC | 13.58–14.42 | +1.37 V | 1.90 / 2.28 ms | +0.80 / +0.42 | +0.08 / −0.30 |
| **14.5 VAC (proposed)** | **14.06–14.94** | **+0.85 V** | 1.83 / 2.19 ms | +0.87 / +0.51 | +0.15 / −0.21 |
| 15.0 VAC | 14.55–15.45 | +0.34 V | 1.76 / 2.12 ms | +0.94 / +0.58 | +0.22 / −0.14 |

**Proposal: LOWPK 14.5 VAC rms-eq ± 3 % (14.06–14.94).** +0.85 V margin
is close to Gate 1's intended 1.0 V and is measured at the terminal (Gate
1's 1.0 V ignored the 5 Ω drop). 15.0 leaves only +0.34 V; 14.0 gives more
margin but its band reaches below the 14 VAC contactor-dropout figure.

**Genuine loss still asserts within the approved time.** LOWPK on a loss
to 0 V is limited by the timer, not the threshold: ≤ 12.5 ms + 10 % after
the last good peak (+ ≤ 8.3 ms to that peak), as v7.6. The PF → AC_FAIL →
cut-off chain (≤ 1.63 s, 2.603 s backup) is unchanged. A collapse to an
intermediate voltage now asserts in hardware only below 14.06–14.94 VAC
(terminal); light load: EMF ≈ threshold; heavy load: at a higher EMF.

**AC return / cold start** (`lowpk_ptc.out.md` E): at 17.5 VAC/5 Ω the
time until every peak clears the band max drops from 75 / 150 ms (old) to
**8 / 25 ms** (330 / 560 µF); 0 ms at 24 and 30 VAC.

**Option (b) for reference:** keeping 16.0 ± 3 % with the same +0.85 V
margin would need a supported minimum of **≥ 18.9 VAC** (shed state only;
the sag adds more). Not proposed.

**Flags (margin reduced; not silent):**
1. **Contactor dropout.** v7.6 had LOWPK ≥ 15.52 V; the new minimum is
   14.06 V, just above the 14 VAC end of the 12–14 VAC dropout range.
   Sags between ≈ 14.1 and 17.5 VAC are now handled by firmware (`low`
   state, 18.7 VAC for 10 s) instead of LOWPK. Hardware still cuts on PF.
2. **DEAD fallback at 50 Hz.** With the 1.98 ms fallback minimum the 50 Hz
   window is 0.21 ms short (was 0.4 ms margin at 60 Hz, now +0.15 ms). NA
   sites are 60 Hz; the primary 2.70 ms DEAD passes at both. At 17.5 VAC
   itself the window is 1.46 / 1.75 ms, so DEAD stays quiet.
3. **C-open residual.** With LOWPK lower, the equipment-capacitance
   residual v_RC seen with C open must stay below 14.06 V rms-eq; R_pd
   4.7 MΩ is the only drain. ACS input-impedance check at Gate 2b.

**Firmware constants that move with LOWPK** (16 → 14.5 VAC rms-eq; the
firmware sees the same terminal waveform, so at 16 it would also flag a
supported 17.5 VAC supply): control-spec lines 85, 137, 595, 695, 1098,
1113, 2528, 2565; power-arch lines 282, 752, 777, 1423, 1625, 1809,
1820, 2060, 2189. `low` (18.7 / 19.2 VAC) is unchanged. Needs a firmware
brief (lead).

**Explicit statement for power-arch v7.7:** "At 17.5 VAC rms (source EMF,
5 Ω source), both cap fits, every hardware-reachable state, at cold
start, watchdog reset, reconnect, abrupt sag at any phase and slow sag,
with no firmware action: no PF (margin +0.43 V), no LOWPK (+0.85 V), no
DEAD, hence no AC_FAIL." Delta D11.

### 15.2 Q-E26: CHG_INH default

The shed latch (LL_SHED) is preset by SUP_OK low (POR) and by WDO. It
does **not** cover an MCU software reset, panic or other internal reset
without WDO: LL_SHED keeps its pre-reset state, and if firmware had
cleared it, a pulled-down CHG_INH would let charging run through boot.
So the shed does not cover boot.

Change: **CHG_INH 10 kΩ pull-up to V_SYS (1 = inhibit)**. GPIO1 is not a
strap (S31 straps 36, 37, 60, 61, §14.7). An internal reset-state pull of
≈ 45 kΩ either way still leaves ≥ 2.8 V (V_IH of SN74LVC1G32 at 3.3 V is
2.0 V). Firmware drives 0 to allow charging. Cost when driven low:
0.35 mA.

Hand-over is unchanged: Q_CELL open = M18 ∨ ((CHG_INH ∨ SHED) ∧ RUN_ON_AC
∧ VIN_OK), so with CHG_INH = 1 during boot, an AC loss still closes
Q_CELL in hardware. A hung firmware holding CHG_INH = 0 keeps charging
(as before); M18 still caps cell voltage. VA during boot is the lower
(no-charge) state.

### 15.3 P1(g) restated

P1(g) gating: **V_bus min ≥ PF max + 0.4 V = 13.91 + 0.4 = 14.31 V**.
Prediction 14.34 V (330 µF, V_LL band bottom): **+0.43 V, passes**;
560 µF 15.51 V (+1.60 V). Bench delta updated.

### 15.4 G4 / PTC: cut-off bounds and coordination

**G4 withdrawn.** 0.493 A was the full envelope at 17.5 VAC, which the
hardware shed never lets run (V_bus < V_LL). The highest steady current
the hardware can hold is the full envelope just above the shed, at
18.5–20.5 VAC: **0.373 A rms** (0.5 Ω, 560 µF; `lowpk_ptc.out.md` F). That
is below MF-MSMF050/60X-2's 0.44 A hold at 40 °C (18 % margin) and
MF-R050's 0.41 A. **PTC1 back to MF-MSMF050/60X-2** (1812, 60 V, authorised
stock; Bourns MF-MSMF Rev BE 09/26). R_S steady ≤ 1.19 W (AC03 3 W at
40 °C, Vishay 28730 Rev 05-Dec-2024).

**Cut-off bounds do not depend on PTC1.** The ACS taps R and C upstream
of PTC1; PTC1 is in the supply branch only. A tripped PTC passes at most
V²/(4·R_tripped) ≈ 0.22 W (R ≈ 640 Ω from 24²/Pd 0.90 W), below the
≈ 0.71 W minimum input, so V_bus falls to PF: AC_FAIL → GAP / T_C_LOST /
HOLD_TRIP gives the same ≤ 2.603 s backup bound measured from the trip.
The ≤ 1.63 s AC-loss chain is untouched.

**Coordination gap (pre-existing, Q-E3).** A downstream short (bridge,
bulk, buck input) at 17.5 VAC/5 Ω draws only **≈ 1.0–1.08 A** (R_S
8.61 Ω limits it). MSMF050 trips at 1.00 A (23 °C) but ≈ 1.18 A at 0 °C
[inferred]; MF-R050 1.20 A at 0 °C. So at a cold ambient the PTC may not
trip and R_S dissipates ≈ 10 W (3.3 × its 3 W rating) indefinitely.
AC03 is inorganic and flameproof (UL94 V-0), and AC03-CS only fuses at
≥ 45 W (Vishay 28909), so neither a fusible R_S nor F1 (2.5 A) covers it.
At 30 VAC the short is 3.2–3.3 A and the PTC trips (≤ 4.0 s at 2.5 A);
the adiabatic R_S energy ≈ 215 J exceeds the AC03 10 × P40 / 5 s overload
test (150 J): add to Q-E21.

**Proposed coordination change (lead to rule):** replace "trip ≤ 0.9 A"
with "PTC1 trips on a downstream short at the 17.5 VAC/5 Ω minimum
current at 0 °C ambient", met by a bounded thermal coupling R_S → PTC1
(same copper pour, placement set at layout):

| Bound | Condition | θ(R_S → PTC1) |
|---|---|---|
| Trip on fault | PTC at ≥ 23 °C from 0 °C with R_S at 1.00 A (8.6 W) | **≥ 2.7 °C/W** |
| No nuisance trip | PTC ≤ 59 °C (hold ≥ 0.373 A) with R_S 1.19 W, enclosure internal 50 °C | **≤ 7.5 °C/W** (≤ 16 °C/W at 40 °C) |

Derating beyond the 0/23/40 °C rows is a linear extrapolation [estimate]:
check against the full MF-MSMF table at schematic. Bench **P-PTC**
(new): bulk short via a current-limited switch at 17.5 VAC/5 Ω, board
soaked at 0 °C; and steady 0.373 A at 40 °C ambient for 4 h. Pass: trip
on the fault within a time set from the AC03 overload data at schematic;
no trip in the hold run. If the lead prefers, the alternative is a
thermal cut-off on R_S (part not yet chosen).
## 16. Fold-in of #6 (v0.6)

Rulings: lead #3 comment 7636665849 and #6 comment 7636666456. Follow-ups
(a)–(e) come from mechanical (#6 7636734101) and (f)–(h) from the firmware
round (#6 after 7636769892). The buffer study (`docs/energy-buffer.md`
v0.2) is now part of this package. Calculations:
`hardware/power/buffer.py` → `buffer.out.md`, and
`hardware/power/foldin.py` → `foldin.out.md` (both 60 Hz, run on
builder.mi in `python:3.12-slim`, 2026-12-11). These are calculations,
not measurements.

### 16.1 Line frequency

**60 Hz only. 50 Hz is unsupported** (ruling 5). It is not a tested or
claimed input; both sites are 60 Hz. `envelope.py` gains a `freqs`
argument (default unchanged), and every v0.6 result uses 60 Hz. Earlier
tables that took the worst of 50/60 Hz stay valid as conservative bounds
and are not re-run. Interface-contract §11 and the bench delta record the
60 Hz-only scope.

### 16.2 PTC1: option (b), MF-MSMF035/60X

> **Superseded by §17.4 (v0.7):** PTC1 is removed from the series path; F1 (FST T 0.25 A) and R_S (AC05-CS) carry the coordination.

Ruling 1 asks for one of three options, with 5 °C as the low end of
ambient and no estimated thermal coupling.

**(a) R_S and the bridge survive 1.08 A indefinitely at 40 °C.**
Infeasible. R_S would dissipate 1.08² × 8.61 = **10.0 W** continuously,
against 3 W for AC03. A resistor rated for that (a ≥ 20 W chassis-mount
part on a heatsink) inside a thermostat would load the sensor and the
enclosure. Not brought.

**(c) A fuse or e-fuse.** Not brought. An e-fuse after the bridge
doesn't cover a bridge short. The 60 V e-fuses (TI TPS1663, TPS26600)
would also need datasheet review, and TI PDFs were not retrievable this
round. A time-lag fuse ahead of the bridge would have to hold 0.29 A
(single fault) and clear 1.04 A, a ratio of 3.6. I could not show that
from a primary datasheet: the Littelfuse and Bel pages returned 403. If
the lead prefers (c), it needs a retrieved datasheet first.

**(b) A PTC that trips at the minimum fault current over 5–40 °C.**
Proposed: **Bourns MF-MSMF035/60X** (1812, 60 V, I_max 10 A; MF-MSMF
datasheet Rev BE 09/26).

| | MF-MSMF030/60X | **MF-MSMF035/60X** | MF-MSMF050/60X (v0.5) |
|---|---|---|---|
| I_hold 0 / 23 / 40 °C | 0.36 / 0.30 / 0.26 A | **0.40 / 0.35 / 0.30 A** | 0.59 / 0.50 / 0.44 A |
| I_trip at 23 °C | 0.60 A | **0.70 A** | 1.00 A |
| R1max | 3.0 Ω | **1.7 Ω** | 1.0 Ω |
| Trip at 5 °C (derived) | 0.69 A | **0.78 A** | 1.14 A |
| Minimum short current (17.5 VAC, R_S +5 %, 5 Ω + R1max) | 0.96 A | **1.04 A** | 1.09 A |
| Trip margin at 5 °C | +38 % | **+33 %** | **−5 % (fails)** |
| Hold at 40 °C vs normal 0.171 A | ok | **ok (+75 %)** | ok |
| Hold at 40 °C vs single fault 0.291 A (5.1 VA bound) | **fails** | **ok (+0.009 A)**; +0.022 A against the modelled 4.86 VA | ok |

- **Datasheet gap (must be accepted or closed).** The MF-MSMF datasheet
  tabulates **I_hold** against ambient (−40 to 85 °C). It gives
  **I_trip only at 23 °C**. The 5 °C trip above is I_hold(5 °C) × the
  23 °C trip/hold ratio (2.0). That follows Bourns's thermal-derating
  practice, but it is **not a datasheet guarantee**. Linear
  interpolation between 0 and 23 °C gives I_hold(5 °C) = 0.389 A. Even
  at −40 °C the derived trip is 1.00 A, still below 1.04 A. The derived
  margin tolerates a trip/hold ratio up to 2.67 at 5 °C.
  **Close it with:** written confirmation from Bourns, or bench P-PTC at
  5 °C. If the lead requires a tabulated guarantee, no MF-MSMF part meets
  (b) as worded.
- **Why the hold requirement could drop.** With the 3.0 VA cap holding
  from 1 s (§16.4), the steady input is ≤ 3.0 / 17.5 = **0.171 A**,
  replacing v0.5's 0.373 A at full envelope. Single fault (throttle FET
  shorted, TPS2553 backstop at I_OS max) is ≤ 5.1 VA → **0.291 A** at
  17.5 VAC; modelled at 4.86 VA → 0.278 A. The 40 °C hold of 0.30 A covers
  both. The margin over the 5.1 VA bound is thin (+0.009 A). The board's
  internal ambient is ≤ 40 °C at the 25 °C room basis [E, TH2].
- **R1max 1.0 → 1.7 Ω.** The 5 Ω low-line source corner includes PTC1,
  so the transformer and wiring allowance falls from 4.0 to 3.3 Ω. A
  5.7 Ω sensitivity (wiring unchanged) is run throughout. LOWPK at the
  capped rail keeps **+1.29 V** at 5.7 Ω (§16.4). Q-B4 at 5.7 Ω is in
  §16.4.
- **R_S during the time to trip.** At the minimum short current R_S
  dissipates 9.3 W until PTC1 trips. Time to trip at 1.04 A is not
  tabulated (0.15 s at 8 A). The AC03 short-time overload rating for
  that duration is **not on file** (Q-E21 stays open). At 30 VAC the
  short is ≈ 3.2 A, and the trip is faster than with the MSMF050.
- **Bench P-PTC (revised).** Run with the board soaked at **5 °C**: a
  bulk short via a current-limited switch at 17.5 VAC behind 5 Ω (plus
  1.7 Ω sensitivity) must trip; record the time to trip. Soaked at
  **40 °C**: 0.29 A rms steady (single-fault rail) must not trip in
  30 min. Pass/fail limits are in the bench delta.
- **Cut-off bounds (v0.5 §15.4) are unchanged.** ACS taps R and C
  upstream of PTC1. A tripped MSMF035 (R_tripped higher than the
  MSMF050's) passes even less power.
- **Withdrawn:** the v0.5 proposal of an R_S → PTC1 thermal coupling (no
  estimated coupling, per the ruling).

### 16.3 V_LL band, computed

> **v0.7:** V_LL 16.5 V (band 16.33–16.62 V) proposed with F-a (§17.5); 18.0 V fails Q-B4 with the cell recharging.

The U78 shed comparator (TLV7011) compares the 0.1 % divider tap with
the 2.5 V REF3125. Its stack:

| Term | Value | Source |
|---|---|---|
| REF3125 initial accuracy | ±0.2 % | parts-selection §2.3 |
| Divider ratio (two 0.1 % parts) | ±0.2 % | |
| TLV7011 VIO | ±8 mV max at a 2.5 V node = ±0.32 % | TLV7011 datasheet (SBOS990B) |
| TLV7011 VHYS | 15 mV max, half below on the falling edge = −0.30 % | same |

Falling threshold: **17.82–18.13 V**, against the v0.4 allocation of
16.95–19.05 V. The foldback zero point becomes **V_FB0 = 1.02 × V_LL**
(18.55 V worst at the band top with ±0.3 % relative error [E]); it was
1.05 × V_LL. P1(g), V_bus ≥ PF max + 0.4 V after an abrupt sag at 60 Hz:
**15.04 V, +1.13 V** at either band bottom (foldin.out §4; full Gate 1
envelope until the shed, which is conservative).

### 16.4 Cap from 1 s, Q-B4 and LOWPK

- **Q-B2 (ruling 3).** The cap is 3.0 VA steady in every state from 1 s
  after power-up, with no rms window. Cold start (C_bulk from 0 V) with
  the throttle at its top tolerance from t = 0, window 1–11 s:
  **2.55–2.92 VA** over 17.5–33 VAC; single fault **4.60–4.90 VA**
  (≤ 5.1). The first second (bulk inrush, ahead of the throttle) reaches
  6.89 VA at 33 VAC; the ruling excludes it.
  - **TX reserve.** REST is never starved, so sustained TX above the
    REST allowance adds to the line. The set point now reserves
    **D = 5 % TX airtime at 21 dBm** in any window ≥ 200 ms: rail set
    point 1.271 → **1.232 W**, I_CAP max 0.3510 A, guaranteed line
    1.130 W.
  - **Firmware limit (to hw-firmware, Q-B7).** TX airtime ≤ 5 % in any
    window ≥ 200 ms. Shorter bursts are transients inside the envelope.
- **Q-B4 (ruling 2).** At a steady 17.5 VAC with the buffer depleted
  (boost off, charger gated off), L_min (21 mA LED, ≈ 80 cd/m² [E]) needs
  0.183 W of VBUCK power.

  | Source | Recharge inhibited | + hold-up recharge (cell below ready) | TX at the 5 % limit, recharge inhibited | Both |
  |---|---|---|---|---|
  | 5.0 Ω | **+0.177 W** | +0.001 W | +0.136 W | **−0.040 W (gap)** |
  | 5.7 Ω | **+0.137 W** | **−0.039 W (gap)** | +0.096 W | gap |

  **Result:** L_min is carried at 17.5 VAC with the hold-up cell ready.
  While the cell is below ready and recharging, which only happens after
  an outage or at boot, L_min can't be guaranteed at the 5.7 Ω corner.
  The gap is ≤ 0.04 W (≈ 20 % of L_min). Cell priority (§16.5) is
  deliberate, so the UI dims below L_min for that interval, which lasts
  until the cell reaches ready [E: ≤ 15 min at 50 mA charge].
  The TPS61169 regulates LED current, so it won't dim on its own: an
  unmet set point pulls V_BR to UVLO and the backlight drops out.
  **Required firmware rule:** while the cell is below ready at low line,
  cap the LED at **≤ 0.78 × L_min** (≈ 16 mA; ≤ 0.56 × L_min with TX at
  the 5 % limit) [E]. **Lead/UX to accept** the dim interval or reopen
  cell priority.
- **LOWPK (Q-E23 band max 14.94 V) at the capped rail, 17.5 VAC, 60 Hz:**
  +1.43 V (5.0 Ω) / +1.29 V (5.7 Ω); single fault +0.72 / +0.47 V.

### 16.5 V_CELL sense and the low-line charge inhibit

The existing V_SUP channel (CH2) is the TPS61094 SUP pin. It is
separated from the cell by Q_CELL, so it doesn't see the cell while
CHG_INH or SHED holds Q_CELL open. Firmware's concern is valid.

- **V_CELL → ADS7953 CH10.** Taken at the cell + terminal, ahead of
  Q_CELL.
  - Divider: 249 kΩ over 750 kΩ, 0.1 %, 25 ppm (ratio 0.7508). The drain
    on the cell is 2.5 µA.
  - Filter: 100 nF C0G/X7R at the ADC pin. τ = 18.7 ms; charge sharing
    with the ADS7953 sample capacitor is < 0.02 %.
  - Full scale: 2.5 V × 0.75 = 1.88 V at the ADC, against 2.5 V REFP;
    2.7 V cell rating = 2.03 V.
  - Error: ±0.2 % ratio, ±0.2 % REF, ±1 LSB INL, so ≈ **±12 mV** at
    the cell; ±20 mV is used.
  - Test point TP_VCELL.
- **"Cell ready" (prerequisite before closing any output; firmware
  rule).** V_CELL ≥ **2.39 V** = ready; below **2.30 V** = not ready.
  Thresholds are from power-architecture §3.4, and the 90 mV band is
  the hysteresis. Read it with the charge current ≤ 50 mA. The ESR rise
  while charging is ≤ 50 mA × ESR [ESR of SCCT30B156SRB unverified;
  ≤ 10 mV at 0.2 Ω].
- **Low-line charge inhibit (firmware, on CH1 V_bus).** The valley is
  the minimum over each 100 ms.
  - **Enter** CHG_INH when the valley is **< 20.0 V for 1 s**.
  - **Exit** when the valley is **> 21.0 V for 10 s**.
  - **Override:** CHG_INH is always released while V_CELL < 2.39 V, so
    the cell has priority and the UI folds back.

  Where the thresholds sit (60 Hz, C −20 %, R_S +5 %; buffer.out §9c):

  | Rail | Source | Enter below | Exit above |
  |---|---|---|---|
  | At the cap | 0.5 Ω | 18.15 VAC | 18.79 VAC |
  | At the cap | 5.0 Ω | 18.83 VAC | 19.46 VAC |
  | REST_MAX | 0.5 Ω | 17.48 VAC | 18.14 VAC |
  | REST_MAX | 5.0 Ω | 18.01 VAC | 18.66 VAC |

  - The enter level is **1.87 V above the V_LL band top**, so the
    inhibit acts before the foldback and the shed.
  - The 1.0 V valley hysteresis is ≈ 0.64 VAC.
  - No limit cycle in the dark at 17.5 VAC/5 Ω: the inhibited rail has a
    21.12 V valley, and charging resumes at a 20.4 V valley [E], which
    stays above enter. The 1 s / 10 s timers bound any toggling to one
    cycle per 11 s.
  - Reset default: CHG_INH pulled up (inhibit), per v0.5 §15.2.
- **Bench:** the V_CELL calibration (two-point, against a DMM at the
  cell) and the CHG_INH thresholds against a variac are added to the
  bench delta.

### 16.6 Layout follow-up (a)–(e)

Details are in energy-buffer v0.2 §14 and interface-contract §7–§8.
These are estimates on paper; layout (Gate 2b) closes them.

- **(a) Heat sources** (buck, TPS61094, throttle, module, charger/boost)
  fit at x ≤ +9 or y ≥ +36: about 13 cm² of footprints against about
  40 cm² available. **The S31 module (18 × 20.5 × 3.2 mm) does not fit on
  the front outside the panel at P40**, because the side strips are
  ≈ 11 mm wide. It moves to the **back top band, x −20…+0.5,
  y +33.8…+51.8**.
- **(b) BT1** lies flat at lower left, x −50…−20, y −20…−7.5,
  z 5.1–17.6. It is 2 mm from the wire bay and 17.5 mm from the moved
  flex antenna. It fits.
- **(c) Eaton HV1840 drawing: not retrieved** (Eaton, Mouser, TME and
  Digi-Key returned 403 or empty pages). The length and diameter
  tolerances are **unverified**. Two flags:
  - The 18.0 mm slot equals the nominal diameter.
  - A +2 mm length tolerance would put the can bottom at y −32, inside
    the lower-right boss ring (top at −31).
- **(d) NHD LED bar edge: not shown** on the NHD-4.0-480480AF-ASXP-CTP
  drawing (rev "-", 09/03/2025). The FPC exits the ledge edge, so the
  top edge is most likely (consistent with mechanical's keep-out), but
  it is **unverified**.
- **(e) Retention.** A strap does not fit: the under-panel gap is
  1.2–1.7 mm. Proposed instead:
  - RTV staking to the slot edges (DOWSIL 3145 RTV class [datasheet not
    retrieved]);
  - body-side cradle ribs (mechanical);
  - formed leads.

  The leads carry no load. BT1 is treated the same way.
## 17. Combined-review rework (v0.7)

Inputs: reviewer #3 7637895859 (findings #3-1…#3-8) and #6 7637921155
(#6-1…#6-7) on 776644f; lead routing and rulings #3 7637938767;
mechanical items #6 7637913802; UX #6 7637981601. Models:
`hardware/power/rework.py` on builder.mi (Docker python:3.12-slim,
Python 3.12.16), three runs:

| Output | Run | sha256 (first 12) |
|---|---|---|
| `rework.out.md` | FUSE=0.25, PCAP=1.232 (default) | f005dfd2f894 |
| `rework_f0315.out.md` | FUSE=0.315 | 90094fa93495 |
| `rework_p130.out.md` | FUSE=0.25, PCAP=1.30 | 4ca901f7f787 |
| `rework.py` | — | 82e12a364228 |

All figures below are **calculations** (60 Hz, 400 steps per cycle),
not measurements. [E] marks an estimate.

**Where a target does not close, the attainable figure is given and the
choice is the lead's (§17.1).** Nothing below relaxes a ruled limit.

### 17.1 Decisions needed from the lead

| # | Choice | Option 1 | Option 2 | Electronics recommends |
|---|---|---|---|---|
| L1 | VA cap (#6-1) | **Set point 1.232 W: worst 3.09 VA** (D), 3.05 VA (B10). Design point A at EOL is short: 282 s of 310 s (−8 J) | **Set point 1.30 W: worst 3.22 VA**, A passes at EOL (+9 J at η 0.85, +4 J at η 0.80) | Option 2 (inside the ≤ 3.3 VA SP share the lead accepted), firmware-configurable. P1(g) margin then drops to +0.13 V (F-a, B10) and +0.07 V (sag, V_LL 16.5). If the lead wants margin back, option 1. |
| L2 | 3.0 VA strictly | Needs TX airtime **≤ 2.9 %** per 200 ms awake (≤ 3.96 % at boot) **and** firmware never enabling the UI branch (U90) inside a TX burst, **and** BRX (continuous RX) still gives **3.026 VA** at any set point: **3.0 is not attainable with continuous RX at 33 VAC** | — | Accept the attainable figure (L1). |
| L3 | AC return (#6-1) | Treat AC return after a dropout like power-up: the cap applies from 1 s after return (from 1 s: 2.153 VA in all cases) | Otherwise bulk recharge after a ≥ 50 ms dropout reaches 3.42 VA (50 ms), 5.40 (100 ms), 10.50 (300 ms) inside the first 200 ms window; this is inrush into C_bulk and cannot be throttled downstream | Option 1 (a 1 s exemption after return) |
| L4 | Fault protection (#3-2) | **F-a: Schurter FST T 0.25 A + Vishay AC05-CS 8.2 Ω**: every fault band inside a manufacturer rating; needs V_LL 16.5 V; P1(g) margins +0.30 / +0.23 V | **F-b: FST T 0.315 A + AC05-CS**: margins +0.82 / +0.75 V, but the 2.1–2.75 In band (0.66–0.87 A, 3.8–6.5 W for up to 120 s, ≤ 775 J) has no manufacturer rating on R_S; needs bench P-FUSE/P-RS evidence | **F-a** |
| L5 | Q-B4 (#6-4) | Attainable **≥ 71 cd/m² [E]** at steady 17.5 VAC, store empty, cell recharging, 5 % TX averaged, with **V_LL 16.5 V** (F-a). But every 21 dBm burst while depleted pulls the bus below the V_LL band and latches the shed | → firmware **defers non-urgent TX in line-only degraded mode**; urgent TX causes a visible shed until firmware re-arms (BL_EN ↑) | Defer non-urgent TX (UX to rule on the urgent-TX shed) |

### 17.2 #6-1 / #6-2: VA at the terminals, 200 ms windows

**Reference (lead ruling):** true RMS VA at the R/C terminals,
V_t,rms × I_rms over the same sliding 200 ms window, every start from 1 s,
one-step resolution. The EMF-based figure is also given (≤ +0.003 VA).

Bounded states (rework.out §1; all C_bulk ±20 %, R_S ±5 %, η 0.80,
4 burst phases, 17.5–33 VAC; the PFB divider is included in the terminal
current):

| State | What is in it | Worst VA (1.232 W) | 1.30 W |
|---|---|---|---|
| A | cap demanding, REST_MAX incl. hold-up recharge | 2.939 | 3.076 |
| B10 | A + one 10 ms 21 dBm burst per 200 ms (5 %) | 3.046 | 3.175 |
| B1 | A + 1 ms bursts every 20 ms (fragmented 5 %) | 3.040 | — |
| BRX | B10 + continuous RX between bursts | 3.046 | 3.175 |
| D | B10 + TPS2553 enable inrush (I_OS max, 3 ms) coincident with a burst | **3.088** | **3.217** |
| E | boot/prejoin: branch off (SHED), CHG_INH, RX on, 10 ms TX per 200 ms | 2.662 | 2.662 |
| E2 | E with the hold-up recharge released (cell not ready) | 3.022 | 3.022 |
| G | single fault: Q90 short or loop open, branch at I_OS max, + B10 | ~~5.003 ≤ 5.1~~ **5.714, exceeds (CR-3 apply r3, continuous RX; H-VA-FAULT)** | 5.714 |

- Transients under 200 ms are inside these windows by construction (each
  window integrates the burst, the inrush and the bridge pulses).
- Retries and BLE are covered by the airtime rule: any mix of Wi-Fi/BLE
  TX at ≤ 21 dBm counts toward the same airtime budget in every 200 ms
  window (firmware requirement FW-TX1, test P-CAP5).
- **FW-TX1 (new firmware requirement):** TX airtime ≤ 5 % in every
  sliding 200 ms window (≤ 10 ms total), and the UI branch enable (U90 EN
  via SHED clear) is not asserted within ±5 ms of a scheduled TX. In
  line-only degraded mode (§17.5) non-urgent TX is deferred.
  Enforceability in ESP-IDF (coexistence scheduler, retries) is a
  firmware question (hold).
- **Single-fault scope (#6-2).** The cap has two independent limiters:
  the INA186/OPA388/Q90 loop (sense on R90) and the TPS2553 internal
  current limit (its own sense, R_ILIM 76.8 kΩ, I_OS ≤ 392 mA over
  temperature, SLVS841G §7.5). They share no sense element, reference or
  pass device.

  | Single fault | Limiter left | Bound |
  |---|---|---|
  | Q90 (or Q90B) short, OPA388 output stuck low, U91 output stuck low, R90 short, VREF divider tap high | TPS2553 | G: ~~5.003~~ 5.714 VA (apply r3; H-VA-FAULT) |
  | R90 open | — (VBUCK path open; the board browns out to hold-up) | < A |
  | TPS2553 short or R_ILIM short | loop | A/B10/D |
  | U90 EN stuck high | both (EN does not bypass either limit) | B10/D |
  | Q90 gate driver/BAT54 open | Q90/Q90B held off by the 100 kΩ G-S pull-up: branch off | < A |
  | Store/charger faults (U93, U94, C90 short) | V_BR side of both limiters | G |

  Faults outside the branch (REST loads, buck) are not limited by the
  cap; the buck current limit and F1 cover them (§17.4). Not bounded:
  G during AC return (covered by L3 if ruled) and two simultaneous
  faults.
- **Bench:** P-CAP1/P-CAP4 now record VA per sliding 200 ms window (a
  power analyser with ≥ 10 kS/s raw capture, windows computed offline),
  so 1 s bins cannot hide an overrun; P-CAP5 runs the TX-window test.

### 17.3 #3-1: PF backup that does not depend on bulk decay

**Option (a) is brought.** New backup AC-loss detector **PFB**, independent
of the ACS/LOWPK chain and of C_bulk:

```
R ─ 15.0k ─ 15.0k ─ 2.00k ─┬─ BAT54C (A) ─┐
                         GND              ├─ node (1/16) ─ TLV7011 (+)   (−) = 0.500 V from V_SYS 0.1 % divider
C ─ 15.0k ─ 15.0k ─ 2.00k ─┬─ BAT54C (B) ─┘                       │
                         GND                                    SN74LVC1G123 B (retrigger, t_w 30–55 ms)
                                                                  │ Q̅ = "no peak for t_w"
                                                       diode-OR ──┴── HOLD_TRIP start (with PF)
```

- Threshold: terminal peak **8.4–9.8 V** (rms-eq 5.9–6.9 V); the
  lowest supported terminal peak is > 8 V above it.
- One-shot R_T 182 kΩ 1 %, C_T 0.22 µF C0G: **t_w 30–55 ms** [E from the
  SCES586 curve family; bench P-PFB]. Retriggered every half cycle.
- **Detection ≤ last qualifying peak + 55 ms = 63 ms**, independent of
  draw, cap fit (330 or 560 µF) and ACS. Q̅ goes straight to the
  HOLD_TRIP start, not through AC_FAIL, so a stuck-"present" ACS does not
  mask it.
- **Backup bound (P7(b) replacement): 0.063 + 1.600 + 10 µs + 0.003 =
  1.666 s** from loss to load de-energised, at every draw and both cap
  fits (was 2.603 s, which failed at low draw).
- Burden 1.03 mA rms / 34 mW at 33 VAC (inside §17.2).
- Residual/ghost: with C open, a coupled voltage on R can look like
  "present". No false present if the coupling is ≤ **18.1 nF at 33 VAC**
  (≤ 27.1 nF at 24 VAC) [E]. Bench P-PFB injects 10 and 22 nF.
- Power-up: Q̅ is "loss" until the first qualifying peak, the same as
  AC_FAIL today.
- 560 µF stays **DNP** (not separately cleared); PFB removes the reason
  it failed, but the lead's ruling stands.
- No GPIO. Test point **TP_PFB** (TLV7011 out) and TP_PFBQ (one-shot Q̅).
  **v0.9b: superseded (lead #5 Q-FW-49): PFB_OK is MCU-readable through U101, §20.9.**
- **P2/P3/P3b/P7 bounds.** The primary path is unchanged (LOWPK ≤ 13.75 ms
  from the last qualifying peak, ≤ 22.08 ms from the initiating event).
  PFB bounds the case where that path is masked. 17.5 VAC is EMF behind
  4.0 Ω; terminal RMS is reported separately in rework.out §4.

### 17.4 #3-2: protection choice (option c)

**PTC1 is removed from the series path** (0 Ω link, footprint kept; no
credit). Coordination is F1 + R_S:

- **F1 = Schurter FST 5×20 T 0.25 A, 0034.3111** (datasheet 16.11.2026;
  IEC 60127-2 sheet 3 gates 1.5 In ≥ 60 min, 2.1 In ≤ 120 s, 2.75 In
  0.6–10 s, 4 In 0.15–3 s, 10 In 20–300 ms; cold R ≤ 5.20 Ω from the
  1300 mV maximum voltage drop, typ 0.84 Ω; melting I²t 0.238 A²s).
- **R_S = Vishay AC05-CS 8.2 Ω, AC05000008208JACCS** (doc 28909 Rev
  05-Dec-2024: P40 5 W; §8.1 short-time overload 10 × P40 for 5 s =
  50 W / 250 J with ΔR ≤ 2 % + 0.1 Ω; UL 1412 fusing type, 4.7–100 Ω:
  ≈ 45 W → 3–22 s, 120 W → 0.5–7 s).
- **Bridge MBRS2H100T3G** (2 A): worst bolted fault 1.74 A average per
  diode for ≤ 0.3 s.

Fault table (rework.out §5, initial currents from the bridge model with a
resistive short; pre-arcing heating only lowers them):

| Fault | Corner | I rms | × In | F1 rated | R_S W / J | vs AC05-CS |
|---|---|---|---|---|---|---|
| Bolted DC short | 17.5 VAC, 4.0 Ω, F1 bound | 0.902 A | 3.61 | ≤ 10 s | 7.0 W / 70 J | within 8.1 |
| Bolted DC short | 33 VAC, 0.5 Ω | 3.81 A | 15.2 | ≤ 0.3 s | 113 W / 34 J | UL 1412 safe fusing |
| Half-wave (one bridge diode short) | 17.5 VAC, F1 bound | 0.666 A | 2.67 | ≤ 120 s | 3.8 W | **within P40 continuous** |
| Half-wave | 33 VAC | 2.75 A | 11.0 | ≤ 0.3 s | 59 W / 18 J | UL 1412 |

Partial (resistive) faults at the 17.5 VAC corner: up to 2.75 In
(0.688 A) R_S ≤ 4.07 W (inside P40 continuous, any time); 2.75–4 In opens
≤ 10 s at ≤ 8.6 W, ≤ 86 J (inside 8.1). Inrush I²t 0.0485 A²s = 20 % of
melting. Normal 0.171 A = 0.68 In; single fault 0.291 A = 1.16 In
(< 1.5 In: F1 does not act as a VA limiter and must not).

**Cost of F-a:** the cold fuse adds up to 5.20 Ω, so at 17.5 VAC the
V_LL threshold must drop to **16.5 V** (band 16.33–16.62 V) for Q-B4
(§17.5), and the P1(g) margins are thin (§17.6).

**Unverified:** FST temperature-derating curve (P-FUSE at 5 and 45 °C
local), the 0.25 A pigtail code (.PT), stock, the interpolation inside
the 8.1 test (the rating is 5 s at 50 W; the 2.75–4 In band is ≤ 10 s
at ≤ 8.6 W, treated as within it on energy [E]). AC05-CS is Ø 10 × 17 mm
(AC03 was Ø 6 × 13): a height/space item for mechanical.
**Q-E21** (qualified review of the fault protection) and bench P-FUSE/
P-RS remain holds.

### 17.5 #6-4: Q-B4 equilibrium (solved, not the zero-current point)

Fixed point: rail P such that I_CAP,min × ramp(valley(P)) × VBUCK_min = P,
the ramp from zero at V_FB0 = 1.02 × V_LL,top to full at 1.08 × V_LL,top,
the valley from the 60 Hz bridge model at C −20 %, R_S +5 %. Branch =
P − REST; LED mA = branch × 0.83 / 6.8 V; cd/m² = mA × 80/21 [E, linear
from the UX 21 mA ≈ 80 cd/m² point]. Floor 45 cd/m². Store empty (boost
off, charger gated by U95). TX handled separately (below).

| V_LL | F1 | Cell recharge inhibited | Cell recharging |
|---|---|---|---|
| 18.0 (v0.6) | typ / bound | 76 / **16** | **0 / 0** |
| 17.0 | typ / bound | 181 / 103 | 104 / **27** |
| **16.5 (proposed)** | typ / bound | 209 / 148 | 132 / **71** |
| 16.5, F-b 0.315 A | bound | 179 | 102 |

- **With V_LL 18.0 the floor fails** with the cell recharging (the
  REST draw alone puts the valley below V_FB0). V_LL 16.5 V is the
  attainable fix; the valley stays ≥ +3.57 V above P1(g) in every row.
- **TX bursts (§3b).** A 21 dBm burst raises REST by 1.341 W, more than
  any branch allowance, so the branch is starved and the bus valley
  falls to 15.20 V (V_LL 16.5) — below the V_LL band — and **LL_SHED
  latches**. The backlight is then off (store empty) until firmware
  re-arms with a BL_EN ↑ edge: visible as a blank/flicker. Hence L5:
  defer non-urgent TX while line-only degraded. Bus minimum during bursts
  stays above P1(g) (+0.89 V at V_LL 16.5).
- **Recovery from maximum depletion.** From a 0 V cell the time to
  "ready" is ≤ 19.8 min (Q-W8 basis), because REST including the cell
  recharge is served in every V_LL 16.5 row; with TX deferred no shed
  interrupts it. Each urgent-TX shed adds at most the firmware re-arm
  time (≤ 1 s) to the recovery. The reviewer's 12 min (15 F × 2.39 V /
  50 mA) is the CC portion; 19.8 min includes taper and C_eff new max.
- Constant-power LED collapse: the TPS61169 regulates current, so input
  power falls with brightness; at the fixed point the ramp is between
  zero and full, and the loop is stable only if the firmware does not
  chase the brightness (firmware sets a fixed brightness cap in degraded
  mode; P-QB4 checks no flicker for 15 min). The non-flicker limit is a
  bench item; UX acceptance needed.

### 17.6 P1(g) and LOWPK with the new series path

P1(g): bus valley ≥ PF max 13.91 + 0.4 = **14.31 V** in every legal state.

| Case | F-a 1.232 W | F-a 1.30 W | F-b 1.232 W |
|---|---|---|---|
| Cap steady, F1 bound | +2.52 | +2.22 | — |
| Cap + 5 % TX (B10), F1 bound | **+0.30** | **+0.13** | +0.82 |
| Abrupt sag 24 → 17.5 VAC, shed at V_LL band bottom, V_LL 16.5 | **+0.23** | **+0.07** | +0.75 |
| Same, V_LL 18.0 | +0.99 | +0.75 | +1.38 |
| LOWPK margin (sensed ahead of F1) | ≥ +1.42 | ≥ +1.40 | ≥ +1.42 |

All pass, but F-a margins are thin. Earlier "V_LL ≥ 17 required" (v0.6)
was computed on the pre-cap 3.315 W envelope and is superseded. The
single-fault state G (not a legal state) sags the bus to 6.7 V; PF/PFB
then hand over to hold-up, which is the designed response.

### 17.7 #3-3: hold-up reserve frontier and BT1 acceptance

rework.out §8 (holdup_e2 model, ride 1.2 s + flash 0.6 s + persist 0.3 s
at 2.019 W, η 0.85). Governing start voltage **V0 = 2.2725 V** (the Gate 1 floor; it lies
below the not-ready edge less the measurement error, 2.30 − 0.02 =
2.28 V), not the ready edge.

| C_eff \ R_path | 0.20 Ω | 0.25 Ω | 0.30 Ω |
|---|---|---|---|
| 8.2 F | 34 % / +204 mV | **31 % / +89 mV** | 27 % / −60 mV ✗ |
| 7.6 F | 29 % / +168 mV | **25 % / +46 mV** (edge) | ✗ |
| 7.0 F | 22 % ✗ | ✗ | ✗ |

- **BT1 bench acceptance (P-MODE/P8):** measured C_eff ≥ **7.6 F** and
  DC path resistance (ESR + Q_CELL) ≤ **0.25 Ω** at 0 °C after the aging
  step. Reserve ≥ 25 % and Eq. 4 margin ≥ 0 are then met on paper.
- Derating factors (0.9 × 0.7 × 0.87) are Gate 1's; the Kyocera AVX
  SCC datasheet was not retrieved this round, so they are **not
  re-verified**.
- The UI branch can draw at most 0.392 A × 3.4 V × 63 ms ≈ 84 mJ from
  bulk/V_SYS before RUN_ON_AC (or PFB) removes it; ≤ 0.5 percentage point
  of reserve [E]. The hold-up cell has no path to V_BR (§17.8).
- Not closed on paper (carried as explicit bench criteria, not copied as
  "unchanged" into the contract): charge-voltage tolerance/OV, bypass
  drop at 1.07 A, MODE transient and buck/FB behaviour through
  reset/loss/return. P-MODE / P-START / P8 pass only with **outputs off
  in the bound, persist complete, and ≥ 25 % true reserve measured** with
  optional traffic on.

### 17.8 #6-3: isolation trace and the single logic table

**Change:** Q90 becomes a **back-to-back common-source pair Q90 + Q90B**
(PMV27UPEAR ×2). The OPA388 pulls the common gate low through a BAT54
(on); a 100 kΩ gate-source resistor holds both off when the amplifier
releases. Both body diodes point into the common source, so the pair
blocks both directions when off. TPS2553 reverse blocking is then not
relied on.

| Path | Mechanism | When it could conduct | Bound |
|---|---|---|---|
| V_BR → VBUCK (store backfeeds main) | Q90B body diode blocks; Q90/Q90B off when U90 EN low; U90 off | Only while the loop has Q90 on **and** V_BR > VBUCK. V_BR max = boost 3.106 V < VBUCK min 3.391 V; boost is off unless RUN_ON_AC | none in a legal state; P-BUF5: ≤ 1 mA reverse at the R90 sense, 0 V on VBUCK from the store |
| VBUCK → V_BR at AC loss (hold-up feeds UI) | U90 EN = ¬SHED ∧ RUN_ON_AC; set point forced to 0 (Q90/Q90B off) | between loss and RUN_ON_AC low: ≤ 22 ms (LOWPK) / ≤ 63 ms (PFB) | ≤ 84 mJ (§17.7) |
| Store → V_BR via the charger (U93 OUT → IN) | BQ25173 reverse blocking [SLUSDY6, to confirm] | charger disabled or V_BR collapsed | P-BUF5: V_BR stays 0 with the store full and AC off |
| Store → V_BR via the boost (U94) | boost EN = BL_EN_out ∧ RUN_ON_AC ∧ ¬BUF_LOW; TPS61021A shutdown disconnect | only when enabled, and then it is the designed path | — |
| Charger and boost at once | U95 enables the charger only at V_BR ≥ 3.22 V; boost output ≤ 3.106 V | V_BR held above 3.22 V by the line: boost then delivers no current (output above its set point) | overlap allowed and harmless; startup headroom from empty store: charger starts at V_BR 3.22 V, U95 hysteresis 50 mV may cycle it at low line (pulse charging; no SHED) |
| BT1 → V_BR | BT1 connects only through Q_CELL/TPS61094 to V_SYS; V_BR is fed only from VBUCK via the pair | — | none |

**One reset/watchdog/UI truth table** (replaces energy-buffer v0.2 §2.3,
parts-selection §14.2 BL_EN_out row and §14.4.2, interface-contract §5
backlight row, v7.8 B4):

- BL_EN_out = **BL_EN ∧ WDO** (the SHED term is dropped; Q-W5).
- U90 EN = BRANCH_ON = **¬SHED ∧ RUN_ON_AC**; BRANCH_ON also forces the
  throttle set point to 0 (Q90/Q90B off).
- U94 boost EN = **BL_EN_out ∧ RUN_ON_AC ∧ ¬BUF_LOW**.
- U93 /CE from U95 (V_BR ≥ 3.22 V).
- Q_CELL inhibit = **(CHG_INH ∨ SHED) ∧ RUN_ON_AC ∧ VIN_OK**; M18 OV
  opens Q_CELL with precedence.
- RESETX = PANEL_RST ∧ WDO.

| State | WDO | SUP_OK | SHED (LL_SHED) | CHG_INH | ARM | BL_EN_out | U90 | Boost | Q_CELL charge |
|---|---|---|---|---|---|---|---|---|---|
| Power-up / reset (any cause) | 0→1 | 0→1 | **1** (preset) | **1** (pull-up) | 0 | 0 (BL_EN pull-down) | off | off | inhibited |
| Watchdog fires | 0 | x | 1 | 1 (pin released) | 0 | **0** | off | off | inhibited |
| Software reset / panic | 1 | 1 | as before reset | **1** (pull-up) | 0 (WDT path) | 0 | as SHED | off | inhibited |
| Running, line OK | 1 | 1 | 0 after BL_EN ↑ | firmware | firmware | BL_EN | on | with BL_EN | per CHG_INH |
| Low line (LL_OK low) | 1 | 1 | **1** | x | unchanged | BL_EN | **off** | with BL_EN (store) | **inhibited** |
| AC loss (RUN_ON_AC 0) | 1 | 1 | x | x | cleared by HOLD_TRIP | BL_EN (firmware drops it) | **off** | **off** | n/a (MODE) |
| Store empty (BUF_LOW) | 1 | 1 | x | x | — | BL_EN | per SHED | **off** | per CHG_INH |

Precedence (highest first): hardware M18 OV → WDO/SUP_OK → SHED →
RUN_ON_AC → firmware CHG_INH / BL_EN / ARM_SET. Firmware cannot override
any hardware term.

### 17.9 #6-5: cell-ready state and charge arbitration

| Input | Rule |
|---|---|
| Sample validity | ADS7953 frame channel ID = 10, age ≤ 200 ms, code in 0.05–2.75 V at the cell. Otherwise **INVALID** |
| State | **NOT_READY** at boot and whenever INVALID; NOT_READY → READY when V_CELL ≥ 2.39 V for 3 consecutive 100 ms samples; READY → NOT_READY when V_CELL < 2.30 V for 1 sample |
| Admission | A **new** output closes only in READY (and ARM, BODY_OK, AC_OK as before). Existing outputs: kept in NOT_READY while V_CELL ≥ 2.2725 V (the governing hold-up V0, §17.7); below that firmware opens them in an orderly way (control-spec to define; firmware question) |
| CHG_INH | asserted at boot (pull-up). Enter < 20.0 V valley for 1 s; exit > 21.0 V for 10 s. **Override: released while state = NOT_READY** (not the raw 2.39 V comparison) |
| Hardware | SHED and M18 OV inhibit Q_CELL charging regardless of firmware |

- **No chatter:** while charging, V_CELL reads high by ≤ 50 mA × 0.25 Ω
  = 12.5 mV, plus ±20 mV error: 32.5 mV < the 90 mV hysteresis. The
  ready decision uses the state, so the override cannot toggle with ESR
  relaxation.
- **Settling:** divider RC τ 18.7 ms; 100 ms per sample = 5.3 τ (0.5 %
  of a step); the cell moves < 1 mV per 100 ms at 50 mA / 7.6 F.
  Divider drain 2.5 µA (≈ 0.1 mV/min on 15 F).
- **SHED persistent with a depleted cell:** SHED presets only while
  LL_OK is low (bus below the V_LL band). At steady 17.5 VAC with
  V_LL 16.5 the valley is ≥ 17.84 V (§17.5) > band top 16.62 V, so
  LL_OK is high and the firmware re-arm clears SHED. If the line is
  below the supported minimum, SHED persists, the cell stays inhibited
  and no output is admitted: fail-off by design.
- Recovery bound from 0 V: ≤ 19.8 min (§17.5).

### 17.10 #6-6: design point A, thermal

rework.out §9: S5 at EOL (37.8 F), float min 2.470 V, cut-off 1.02 V,
ESR × 2, A = 310 s at the 78 mA floor.

| Set point | TX | η 0.85 | η 0.80 |
|---|---|---|---|
| 1.232 W | 5 % | −8 J (282 s) | −13 J (265 s) |
| 1.232 W | 2 % | +3 J | −2 J |
| 1.28 W | 5 % | +4 J | −1 J |
| **1.30 W** | 5 % | **+9 J** | **+4 J** |

New-capacitor (54 F) margins are +20 … +55 J in every row. → L1.

- **BQ25173 at an empty store** (§7): 0.58 W, T_J 69 / 89 / 99 °C at
  25 / 45 / 55 °C local (TREG 125 °C not reached). Q90 0.207 W.
- P-BUF1 now runs the full 310 s: luminance ≥ 300 cd/m² for 180 s, the
  Low band to 300 s, the floor to 310 s; pass = store above cut-off at
  310 s. The full wake/hold/fade/dark schedule is UX's (ux-wake-buffer
  §4–§5) and is run end-to-end in P-BUF8 with the combined heat logged
  (TH2).

### 17.11 #3-4: body removal

- **Persistence:** ARM clears ≤ 59 µs after the detect contact is open
  and stays open (NODE τ 51 µs to VT−). An open shorter than 59 µs
  (bounce) may not clear, but the final separation always does; ARM is a
  latch, so later bounce cannot re-set it.
- **Ordering requirement (mechanical):** the last detect-pin break must
  lead the first power-pin break by **≥ 3.25 ms** (59 µs + 3 µs +
  3.12 ms decay + margin) at the fastest removal. Stroke difference
  Δs ≥ v_pull × 3.25 ms; at 0.3 m/s [E hand pull] Δs ≥ 1.0 mm.
- **Rated break basis:** none. Mill-Max publishes no break-under-load
  rating, so no reduced-break-current credit is taken; the guarantee is
  the ordering above, verified by P-BODY. Mill-Max written statement is
  still requested (hold).
- **P-BODY acceptance:** 20 pulls at each of three speeds (slow, normal,
  fast/rocking): load current < 10 mA before the first power pin breaks
  in 60/60; ARM stays clear on refit until ARM_SET after BODY_OK 1 s.
  W5 (witness) cases unchanged.
- The truth table in §17.8 is the single reset/watchdog table for all
  documents.

### 17.12 #3-5, #3-6, #3-7, #3-8 and #6-7

- **#3-5:** the device cap (§17.1 L1) and the site transformer
  qualification are separate constraints. SP: Caleffi ZSR106 20 VA,
  shared; per-device allowance including zone control loads is held
  (no installation approved).
- **#3-6:** interface-contract v0.6-draft: 4.3" fallback removed;
  slot **19.5 mm**; Crystalfontz second footprint **unqualified**; FFC
  orientation for flex-up 180°; boot/strap states (§17.13).
- **#3-7 / #6-7:** BOM v0.7 (§17.14). Q-B9 is with Stefan.
- **#3-8:** draft deltas `docs/deltas/power-architecture-v7.9-rework-delta.md`
  and `bench-plan-v8.9-rework-delta.md`. Per the lead, each author folds
  its approved deltas into the canonical docs at the freeze; until then
  **§17 supersedes §14–§16 wherever they conflict**, and the v7.9/v8.9
  deltas supersede v7.7/v7.8 and v8.7/v8.8 rows they name.

### 17.13 Display, module and mechanical answers

- **§3.1 active area corrected:** 71.86 × 70.18 mm (Newhaven drawing);
  CTP VA 72.86 × 71.18.
- **Q-W10, 180° scan flip.** ST7701S V1.4: MADCTL (36h) bit ML = 1
  reverses the gate (vertical) scan, and Command2 BK0 **SDIR (C7h)** bit
  SS = 1 reverses the source (horizontal) direction; together a 180°
  rotation with no frame buffer cost. Caveats: GIP timing on this glass
  may fix the gate direction (then flip in LVGL); ST7701SN equivalence
  to ST7701S V1.4 is **unverified** (bench P-PANEL). Touch: FT5426G has
  no rotation register used here; firmware maps x' = 479 − x,
  y' = 479 − y.
- **Boot/strap states (E):** GPIO36 (VDD_SPI) 10 k up = 1; GPIO60/61
  10 k up (SPI boot); GPIO37 reserved NC; no safety line on a strap.
  Panel RESETX low and backlight off until firmware (WDO and pull-downs).
- **FFC orientation (flex-up):** the 40-pin TFT FFC and the 6-pin CTP
  FFC leave the panel at the top edge and fold back to J3/J4 on the top
  band; contact side per the Molex 5051104091 bottom-contact drawing, to
  check on the devkit panel.
- **S31-WROOM-1U** (v0.5 preliminary, Fig. 10-2/10-3): 18.0 × 20.5 ×
  **3.2 ± 0.15 mm**; U.FL at the top-right corner, ≈ 2.49 mm in from the
  right edge and ≈ 2.4 mm down from the top; connector body 3.0 × 3.1 mm;
  mated plug height not given (use the cable maker's mated height,
  ≈ 2.5 mm for a U.FL [E]).
- **Eaton HV1840 length tolerance:** still **unverified** (Eaton, Mouser,
  TME, Digi-Key returned 403). Per the lead's rule, take **option 2**:
  move the lower-right boss to ≈ (+24, −35).
- **Metal screw in the RF keep-out:** yes, it counts (a metal screw in
  the antenna near-field detunes it). The top-left boss stays a plastic
  heat-stake/snap.
- **BT1 thermal keep-out:** BT1 is a heat-sensitive part (life halves per
  10 °C). Keep ≥ 10 mm from the buck, TPS61094 and the BQ25173, and
  outside the 20 mm sensor keep-out; ≤ 45 °C local at 25 °C room is the
  design target [E], logged in TH2.
- **LED-bar edge:** unverified; design to the flex-edge assumption
  (lead ruling).

### 17.14 BOM v0.7 changes and cost

- F1 → Schurter 0034.3111 (FST T 0.25 A) [price est]; F-b 0034.3112.
- PTC1 → 0 Ω link, DNP for protection (footprint kept).
- Bridge → MBRS2H100T3G (2 A).
- R_S → Vishay AC05000008208JACCS.
- New: PFB (TLV7011, SN74LVC1G123, BAT54C ×2, MISC9 passives) and
  Q90B (PMV27UPEAR).
- DS1 alternate: 4.3" fallback removed; Crystalfontz unqualified.

`bom_totals.py` on builder.mi (model, not a quote):

| Option | qty 1 | qty 2 | qty 10 | qty 100 |
|---|---|---|---|---|
| **E all-in / unit** | **$962.80** | **$574.16** | $372.87 | $286.57 |
| D all-in / unit | $900.62 | $543.07 | $354.12 | $274.46 |

E at qty 2 rises $7.54 per unit from v0.6 ($566.62). Q-B9 (cost
disposition) is Stefan's.

## 18. Delta round 2 rework (v0.8)

Inputs:
- reviewer #3 7639571754 and #6 7639578983 on 0622c46/dd8908a;
- lead rulings #3 7639627513 (gate scoping, Fix now, L3/L5 corrections,
  single-fault scope) and the option (a) first-second envelope ruling;
- mechanical concept v1.2 (`mech/g2a-concept` @ 5facc26, #4 7639741623)
  and the lead's #4 items (R_S / LMR38020 placement, O18, contract fixes).

**§18 supersedes §14–§17 wherever they conflict.** Models, run on
builder.mi in Docker (python:3.12-slim, Python 3.12.16):

| File | What | sha256 (first 8) |
|---|---|---|
| `hardware/power/firstsec.py` | first-second envelope, cold start and dropouts, normal and in-scope fault (v0.9: I²t print fixed, §19.4) | afac6c16 (v0.8: 3adaee8f) |
| `hardware/power/firstsec.out.md` | its output | ede85920 (v0.8: b58f5bc6) |
| `hardware/power/round2.py` | §1 hold-up thresholds on true OCV, §2 PFB residual, §3 R_S replica and crowbar, §4 PFB polarity, §5–§6 L5 under urgent TX (§1, §3, §4, §6 superseded by round3, §19) | ccedd868 |
| `hardware/power/round2.out.md` | its output | 281c9945 |

Everything below is a **calculation**, not a measurement. [E] marks an
estimate. **One target does not close: L5 under urgent TX at the
F1-bound corner (§18.7).** The attainable figures are given; the choice
is the lead's.

**v0.9: §19 (delta round 3) supersedes §18 where they conflict.** The
§18.1 table below carries the v0.9 values.

### 18.1 Operative baseline (single source; replaces §17.1 and every earlier value)

| ID | Quantity | Operative value | Source |
|---|---|---|---|
| L1 | UI cap set point | **1.30 W** (firmware-configurable inside the I_CAP tolerance) | lead #3 7639530099 |
| L1-C | Only allowed contingency | **1.232 W** if bench P1 at 17.5 VAC shows < +0.4 V over PF max. Design point A is then **265 s worst case** (η 0.80, EOL), not 282 s | lead #3 7639627513 |
| L2/L3 | Steady line cap | **≤ 3.25 VA** true RMS at the R/C terminals, every sliding 200 ms window, from 1 s after power-up and from 1 s after AC return. Modelled 3.22 VA (33 VAC, 5 % TX, continuous RX); 3.0 VA not attainable | lead #3 7639530099 |
| L3-1s | First second after power-up or return | **≤ 16 VA** in any 200 ms window, normal; **≤ 17 VA** with an in-scope UI-branch fault; once per return event; pass/fail in P-CAP4 / P-CAP3 over 17.5–33 VAC | lead option (a) ruling |
| L3-F | Single fault, from 1 s | **≤ 5.1 VA**, faults in the UI cap / branch circuit only. Buck, REST and feedback faults are covered by F1 + the R_S crowbar (§18.8); F1 is not a VA limiter | lead #6-2 scope |
| L4 | Fault protection / low line | **F-a:** Schurter FST T 0.25 A (0034.3111) + Vishay AC05-CS 8.2 Ω, PTC removed; **V_LL 16.5 V** (band 16.33–16.62 V); O18 crowbar added (§18.8) | lead #3 7639530099 |
| L5 | Degraded UI (screen awake, store at the reserve floor, line carries the LED) | **45 cd/m² fixed** at the cover, one level per session, **no blanking during urgent TX**. Alerts and HA reports never deferred. Met by (a) + (d), §18.7: CHG_INH held for the session; urgent-TX caps **Wi-Fi 17 dBm (HT20, 11b off), 802.15.4 17 dBm, BLE 16 dBm** (fallback 16 dBm all radios); UI-store reserve **V_RES 1.06 V (≥ 0.779 J)**; re-arm pulse ≤ 20 µs, ≤ 293 ms per shed. P-QB4 with the real F1 is a release blocker. **v0.9 (§19.2): UI_CHG_INH held for the session; FW-L5-RADIO (all radio-active time as ≤ 5 ms blocks at the datasheet row current, gap ≥ 50 ms, ≤ 10 ms per 200 ms, no continuous RX); C_VBR ≥ 470 µF (1000 µF design); zero-store pass = no shed and V_BR ≥ 2.70 V**. **v0.9a (§19.9, lead Q2): interim block rule also allows one PPDU of ≤ 6 ms (≤ 2 blocks, ≤ 12 ms per 200 ms) until H-L5c; UI_CHG_INH and the zero-store criterion accepted** | lead #3 L5 rulings; §19.2 |
| L5-A | Design point A with the reserve | **≥ 258 s** at the 1.232 W contingency (265 − 6.6 s); 1.30 W loses 8.2 s and still reaches 310 s (+1.6 J). P-BUF1 ends at degraded entry (V_RES), §19.6 | lead #3 L5 rulings |
| — | Mains frequency | 60 Hz only; 50 Hz unsupported | lead #6 ruling |
| — | Supported supply | 17.5–33 VAC EMF; 17.5 VAC behind 4.0 Ω external | v0.7 R12 |
| — | Charge inhibit at low line (CHG_INH) | enter: bus valley < **17.0 V** for 1 s; exit: valley > **17.4 V** for 10 s (firmware); hardware SHED at the V_LL band dominates | §18.5 |
| — | Cell admission / off (measured) | **2.420 V** ready (3 admission samples, CHG_INH asserted ≥ 150 ms) / **2.338 V** off; true floor 2.292 V (v0.9; I·R at I_CHG +20 %) | §19.3 |
| — | R_S protection (O18) | Crowbar **ahead of R_S**, floating, own bridge, R_CB 0.5 Ω; self-contained normally-fire protection domain; body-filtered R_S ≤ 1.4 W before any trip; no finite time/energy bound in or near the band. **v0.9a (§19.9, lead Q3): passive thermal cutoff TCO1 in series with R_S (between the crowbar node and R_S), body coupled to the R_S body under one sleeve: T_S < T_a + ρ(Tf − T_a), T_pl < T_a + ρ_pl(Tf − T_a) for any fault, independent of the crowbar; Tf class 98 °C by the §19.9 selection rule (v0.9d: Tf ≤ 98 °C, τ_T ≤ 10 s; the 110 °C fallback is withdrawn, §22.1)** | §19.1, §19.9 |
| — | PFB defaults | 100 kΩ pull-down on PFB_OK (**v0.9c: 10 kΩ, §21.5; 100 kΩ withdrawn**), pull-up on U99 out; MODE = 1 is auto; timer on AC_FAIL ∨ ¬PFB_OK only | §19.3 |
| — | BT1 acceptance | **C_eff ≥ 7.8 F, R_path ≤ 0.25 Ω** at 0 °C after aging | §18.3 |

**Withdrawn values.** Don't use any of these. Where they appear in
§14–§17, interface contract v0.6 or the v7.7–v7.9 / v8.7–v8.9 deltas,
the table above supersedes them:
- V_LL 18.0 V;
- CHG_INH 20.0 / 21.0 V;
- first-second 5.40 VA and 14 VA;
- cap 3.0 / 3.09 / 3.22 VA used as limits;
- design point A 282 s;
- ready 2.39 V / off 2.30 V / continue 2.2725 V;
- BT1 C_eff ≥ 7.6 F;
- L5 "≥ 71 cd/m² with non-urgent TX deferred", and "≥ 71 cd/m² if no TX in the session";
- the urgent-TX "≤ 81 % of 21 dBm (≈ 19–20 dBm)" estimate and "BUF_LOW raised to 1.033 V" (the reserve is a firmware floor; BUF_LOW stays);
- PFB "Q̅ diode-OR" and the 18.1 nF residual limit;
- (v0.9) ready 2.425 V / off 2.335 V / floor 2.2915 V; crowbar across C_bulk; "≤ 81 J within ≤ 14 s"; 200 °C as a stop limit; the FW-TX1 10 ms burst as the L5 basis; Wi-Fi 286 mA / BLE 289 mA / 802.15.4 283 mA interpolations; refill "3.3 s per shed"; I²t 0.0059 A²s.

### 18.2 #3-1 PFB polarity, RUN_ON_AC and residual

**Factual fix.** The SN74LVC1G123 has only a **Q** output (pin 5;
TI SCES586E, pin functions). v0.7 §17.3 wrongly used Q̅.

| Pin | Connection | Default / fail state |
|---|---|---|
| A (1) | GND | — |
| B (2) | TLV7011 output (high on each terminal peak above 8.37 V) | comparator unpowered or stuck → no edges → Q times out low |
| CLR (3) | SUP_OK | low at power-up / brown-out → Q = 0 |
| Q (5) | **PFB_OK** (1 = peaks present, retriggered each half-cycle, t_w 30–55 ms) | 0 at reset and on loss |

- **RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK.** The AND2 becomes an AND3
  (SN74LVC1G11, U66). MODE = ¬RUN_ON_AC is unchanged. An ACS-stuck loss
  therefore hands over to the hold-up exactly as a normal loss does
  (lead ruling).
- **HOLD_TRIP charge = AC_FAIL ∨ ¬PFB_OK**, with ¬PFB_OK from a new
  SN74LVC1G04 (U99) through the existing diode-OR. PF is not added to
  HOLD_TRIP, to avoid lengthening boot.
- **Fail-off.** Power-up/CLR, real loss, comparator stuck low or high,
  and an unpowered one-shot all read as loss. Only Q stuck high defers to
  the primary path (ACS/LOWPK). That is a double fault together with an
  ACS-stuck loss.
- Backup bound 1.666 s is unchanged (0.063 + 1.600 + 10 µs + 0.003 s).
- TP_PFBQ probes Q.

**Residual (C open), series-RC magnitude** (round2 §2). The terminal
peak threshold is ≥ 8.37 V. The table gives the largest stray
capacitance from R to the board that keeps the C-open residual below
threshold:

| Source | Peak | Ratio at threshold | C_c limit (series RC) | Old (shunt) |
|---|---|---|---|---|
| 17.5 VAC | 24.7 V | 0.338 | 29.8 nF | 42.3 nF |
| 24 VAC | 33.9 V | 0.247 | 21.1 nF | 27.1 nF |
| 33 VAC | 46.7 V | 0.179 | **15.1 nF** | 18.1 nF |

P-PFB: 10 nF must pass at 33 VAC; 22 nF is recorded only. The
pin-level diagram over parts, supply and temperature is Gate 2b hold
#3-1 (§18.11).

### 18.3 #3-3 hold-up thresholds on true OCV (superseded by §19.3: 2.420 / 2.338 V)

In the worst case the measured cell voltage reads high by:
- sense error 20 mV;
- charge I·R 12.5 mV (50 mA × 0.25 Ω);
- ESR relaxation 10 mV [E];
- action latency 1 mV.

The total margin is **43.5 mV**. Model: holdup_e2 at FULL 2.019 W (21 dBm
TX continuous, so optional traffic is inside), η 0.85, cut-off 1.75 V.

**Reachability.** VCHG minimum is 2.5 V − 2 % = 2.45 V true. A low
reading (−20 mV) is 2.430 V, so measured ready must be ≤ 2.430 V. A true
floor of 2.300 V or higher would need ready ≥ 2.4335 V, which can't be
reached.

| Threshold (measured) | Value | True equivalent |
|---|---|---|
| Ready / admission (3 × 100 ms samples) | **2.425 V** | ≥ 2.3815 V (41.3 % reserve at 7.6 F) |
| Off: existing outputs opened below | **2.335 V** | floor **2.2915 V** |
| Hysteresis | 90 mV | (chatter bound 32.5 mV) |

At the true floor (round2 §1b):

| C_eff / R_path | Reserve | Eq. 4 margin | Over the 25 % floor |
|---|---|---|---|
| 7.6 F / 0.25 Ω (old acceptance) | 28.6 % | +80 mV | +298 mJ |
| **7.8 F / 0.25 Ω (new acceptance)** | **30.5 %** | **+94 mV** | **+470 mJ** |
| 8.2 F / 0.25 Ω (derated nominal) | 34.1 % | +121 mV | +812 mJ |

- **BT1 acceptance is raised to C_eff ≥ 7.8 F, R_path ≤ 0.25 Ω** (0 °C,
  aged). Stated margin **M1: reserve ≥ 30 % and Eq. 4 ≥ +50 mV**
  (needs ≥ 7.75 F). v0.7 had 25.26 % and +20.6 mJ.
- The 84 mJ UI draw before MODE is **bulk-only**. The UI branch is on
  VBUCK upstream of the TPS61094, and forced-buck mode does not
  discharge the cell, so no cell debit is added.
- Q-W8 time from 0 V to ready at 2.425 V is ≈ **20.3 min** [E, scaled
  from 19.8 min to 2.39 V] at steady 17.5 VAC, which is ≤ 30 min.

### 18.4 #3-4 and #6-3: the single truth table (corrections)

Two rows of §17.8 change. The rest of §17.8 stands.

| State | WDO | SUP_OK | SHED | CHG_INH | ARM | BL_EN_out | U90 | Boost | Q_CELL charge |
|---|---|---|---|---|---|---|---|---|---|
| Software reset / panic (no WDO) | 1 | 1 | as before reset | **1** (pull-up) | **stays 1** (power-architecture §704: only WDO or HOLD_TRIP clears ARM) | 0 (BL_EN pull-down) | as SHED | off | inhibited |
| Charger and boost at once | 1 | 1 | 0 | 0 | — | BL_EN | on | **overlap allowed; 0.68 W is an estimate, not a bound (§19.6)** | per CHG_INH |

- **No-WDO reset.** ARM is not cleared. The outputs still open, because
  the REQ lines have 10 kΩ pull-downs and the AND gates need REQ.
  Firmware reads ARM at boot and treats ARM = 1 with no call as "re-arm
  pending". This matches power-architecture §704, which does not change.
- **Overlap (v0.9: estimate only, §19.6; worst overlap and transitions to #6-3 / #6-6)** (not an interlock). Overlap happens
  only when V_BR ≥ 3.22 V (U95 enables the charger), where the
  TPS61021A (set ≤ 3.106 V) is not switching. Worst combined dissipation
  is BQ25173 0.58 W + boost quiescent ~0.1 W [E] = **0.68 W**, front
  under the panel. TH2 runs with both forced on. Read the energy-buffer
  v0.3 heat table with this row. Pin-level charger reverse blocking
  stays Gate 2b hold #6-3.

### 18.5 #6-5: 0 V and disconnected cell (thresholds and the cross-check rule superseded by §19.3)

| Input | Rule |
|---|---|
| Valid code range | **0–2.63 V** at the cell. 0 V is valid and means "depleted" (NOT_READY) |
| Open cell lead / open 249 kΩ | No floating state: the 750 kΩ bottom leg pulls the CH10 node to 0 V, which reads "depleted" → **NOT_READY** (fail-off). No extra bias is needed |
| Open 750 kΩ (reads 1.332 × high: the hazardous fault) | (i) **Valid upper bound 2.63 V** (VCHG max 2.55 V + 32.5 mV): any true cell > 1.975 V then reads out of range → INVALID. (ii) **Cross-check against CH2 V_SUP** while Q_CELL is closed: \|V_CELL − V_SUP\| > 60 mV → INVALID (fault gives ≥ 450 mV at 1.82 V). A new output needs a passing cross-check in the last 10 s; firmware may release CHG_INH for one sample to get it (not under SHED) |
| INVALID or stale (age > 200 ms, wrong channel ID) | **NOT_READY**, and **existing outputs open** (fail-off for existing and new calls) |
| NOT_READY → READY | ≥ 2.425 V measured, 3 consecutive 100 ms samples |
| READY → NOT_READY | < 2.335 V measured, 1 sample; existing outputs opened in order |
| CHG_INH | asserted at boot (pull-up). Enter: valley < 17.0 V for 1 s; exit: > 17.4 V for 10 s. Override: released while NOT_READY, **except while the screen is awake in an L5 degraded session (held, §18.7)**. SHED and M18 OV inhibit regardless |

- Divider: 249 kΩ / 750 kΩ 0.1 %, 100 nF (§17.9). An open 750 kΩ is
  the only divider fault that reads high; (i) and (ii) close it.
- CHG_INH margins:
  - Enter at 17.0 V is +0.38 V above the V_LL band top (16.62 V), so
    firmware stops charging before hardware SHED.
  - Exit at 17.4 V is 0.44 V below the steady 17.5 VAC valley
    (≥ 17.84 V, §17.5), so charging runs at the supported minimum and
    Q-W8 holds.
- ADC acquisition, leakage and the CH2 cross-check tolerance budget:
  Gate 2b hold #6-5.

### 18.6 #6-2 single-fault scope

The 5.1 VA (from 1 s) and 17 VA (first second) single-fault limits apply
to **faults in the UI cap / branch circuit** (Q90/Q90B D-S short, OPA388
output stuck, TPS2553 at I_OS). P-CAP3 injects only these. F1 and the
R_S crowbar (§18.8) cover buck, REST and feedback faults.

firstsec (fault mode, all corners; **apply r3 corrected fault load**, continuous
RX added): cold start **16.89 VA ≤ 17**; 300 ms dropout 13.05; 500 / 1000 ms
15.37; from 1 s **5.712 VA > 5.1 (not met; hold H-VA-FAULT, §18.11)**. The
pre-r3 4.996 VA (and rework G 5.003 VA) omitted RX and are withdrawn.

### 18.7 L5 under urgent TX: ruled (a) + (d), (b) as the bench check

**v0.9: the model, burst basis, currents, refill and admission wording
below are superseded by §19.2 and §19.3.** The caps, 45 cd/m², V_RES and
the re-arm stand.

Lead rulings on #3 (L5 (a) + (d); then option 1 after the 17 dBm stop
rule triggered, 7640528565). Model: round2 §6 (builder.mi).

**Corner.** 17.5 VAC behind 4.0 Ω, F1 at its 5.2 Ω bound, C_bulk −20 %,
R_S +5 %, shed at the band top 16.62 V. The burst basis is FW-TX1:
≤ 10 ms TX in any sliding 200 ms window, so the worst case is one 10 ms
burst every 200 ms. TX rail power = I × 3.3 V × 1.10, with the full TX
power added. §5 subtracted TXAVG twice, which was ≈ 7 mA optimistic.

**Largest TX current with no shed** (degraded session: CHG_INH held,
LED 45 cd/m²):

| Burst | 2.5 / 5 ms | 10 ms (FW-TX1 worst) | 20 ms | 50 ms | continuous (not legal) |
|---|---|---|---|---|---|
| 45 cd/m² | ≥ 441 mA | **300 mA** | 195 | 151 | 144 |
| 71 cd/m² | ≥ 441 | 265 | 173 | 134 | 128 |

Highest no-shed level from the ESP32-S31 v0.6 table (§5.5.1, typical
peak, preliminary; BLE and 802.15.4 interpolated between rows [E]):
- Wi-Fi OFDM 18.0 dBm (HT40 MCS7 at 17 dBm, 300 mA, sheds);
- BLE **16.9 dBm**, which triggered the 17 dBm stop rule;
- 802.15.4 18.2 dBm.

802.11b at 21 dBm (377 mA) sheds, and the datasheet has no 11b row
below 21 dBm.

**Ruled constants (option 1).** They apply only in a degraded session
(below). round2 §6e checks each one:

| Constant | Value | Conditions | Current at the cap [E] | Bus min | Margin |
|---|---|---|---|---|---|
| `TX_URGENT_MAX_DBM_WIFI` | **17 dBm** | 802.11b rates off, HT20 only | 286 mA | 16.73 V | +0.110 V, 4.5 % current |
| `TX_URGENT_MAX_DBM_154` | **17 dBm** | — | 283 mA | 16.75 V | +0.134 V, 5.5 % |
| `TX_URGENT_MAX_DBM_BLE` | **16 dBm** | exception accepted by the lead | 289 mA | 16.71 V | +0.089 V, 3.6 % |

- **Fallback (option 2):** if the IDF APIs are missing on the S31,
  use 16 dBm on all radios. This is Gate 2b hold H-L5a. 11b off and
  HT20 still apply: there is no 11b current figure at 16 dBm.
- **For scale:** Wi-Fi HT20 at 18 dBm (datasheet row) has only
  +0.007 V. That is why the cap is 17.
- **Basis:** the currents are typical values from a preliminary
  datasheet. P-QB4 measures the real peak current at each cap with the
  real F1. A failure is a release blocker.

**Degraded session (firmware).** A degraded session exists while the
screen is awake and the store is at the reserve floor.

| Item | Rule |
|---|---|
| Entry | Screen awake and CH13 V_STORE (measured) ≤ **V_RES = 1.06 V**. Also applies at wake if V_STORE ≤ V_RES |
| Exit | When the screen sleeps (one level per session, L5). The next wake re-evaluates |
| Backlight | Fixed at **45 cd/m²** (11.8 mA; constant `BL_DEG_MA`). The 71 cd/m² level is withdrawn: at 71 the 10 ms limit is 265 mA (≈ 15 dBm) |
| Hold-up cell | **CHG_INH held for the whole session.** This overrides the §18.5 NOT_READY release while the screen is awake in degraded mode; the override applies again when the screen sleeps |
| TX | Urgent TX at the constants above; FW-TX1 unchanged; alerts and HA reports are never deferred |
| Re-arm (FW-L5-REARM) | **CR-1 (v0.9m):** after the CH1 reading has stayed above CC_V_BUS_REARM = 16.90 V for 100 ms (contract §11a, §11b DU8), BL_EN low pulse **≤ 20 µs**, then high, within 150 ms; LL_SHED read-back restarts the qualification if SHED is still 1 (a retry of the same shed). Clean recovery **≤ 373 ms** per shed (LL_OK low ≤ 43 ms [E] + first CH1 burst ≤ 80 ms + 100 + 150; replaces the LL_OK-based 293 ms); with the one allowed retry (N_R = 1, 340 ms) **≤ 713 ms**; backlight-on deadline **T_BL_MAX = 800 ms** from shed detection, not extended by qualification restarts; fail-dark on a missed, invalid or stale status read (15 ms poll watchdog, BL_EN low, no pulse); SHED never declared clear without a valid fresh read-back (worst ≤ 816 ms of store load, 0.0986 J); after the failed retry or the deadline, whichever is first, persistent shed: BL_EN low, UI_SHED_PERSIST, screen sleeps (contract §11b DU8) |

- **Store floor.** In a buffered session, firmware drops to the
  degraded level when V_STORE reaches V_RES, so the session ends at
  V_RES rather than at the 1.02 V cut-off. The line then carries the
  45 cd/m² LED. At the F1 bound with CHG_INH the equilibrium branch is
  0.348 W, against 0.103 W for the LED. The boost is idle while V_BR is
  above its set point.
- **Q-W8 interaction.** The time to cell-ready (≈ 20.3 min, §18.3)
  grows by any time the screen is awake in degraded mode, and no new
  call is admitted during it (the cell stays NOT_READY). Ruled
  acceptable (precedence item (i)).

**(d) UI-store reserve.** round2 §6d:
- **Load.** The LED at 45 cd/m² takes 0.0968 W at V_BR. Through the
  boost at η 0.80 the store supplies **0.121 W** (119 mA at 1.02 V;
  ESR loss 0.5 mW). TPS61021A input range 0.5–4.4 V.
- **Threshold.** 0.5 J above 1.02 V at 37.8 F (EOL) needs 1.0329 V
  true. Adding 20 mV of CH13 error [E] gives **V_RES = 1.06 V**
  measured, accepted by the lead.
- **Reserve held: ≥ 0.779 J** (EOL C, reading high), up to 6.49 J
  (new C max, reading low).
- **Coverage.** 6.4 sheds of 1 s, or 17.3 clean-recovery sheds at the 373 ms CR-1
  firmware bound, or 7.9 worst-case sheds at the DU8 backlight-on deadline (T_BL_MAX
  800 ms, ≤ 816 ms, 0.0986 J; 21.9 at the replaced 293 ms), with no recharge between them.
- **Refill.** The charger surplus at the bound is 0.246 W → ≈ 70 mA,
  at 50 % pulse duty [E]. One 1 s shed is refilled in 3.3 s.
- **Boost through the shed.** The boost EN (BL_EN_out ∧ RUN_ON_AC ∧
  ¬BUF_LOW) has no SHED term, so the boost carries the LED from the
  store until the re-arm. The 20 µs re-arm pulse also drops BL_EN_out
  at TPS61169 CTRL and at U94 EN. Through that gap V_BR must hold the
  LED until the line branch (TPS2553 turn-on) or the boost restarts.
  Requirement: **C_VBR ≥ I_LED,in × t_gap / (V_SUP,min − V_IN,min of
  the TPS61169)**, ≈ 220 µF at t_gap 1.5 ms [E]. This is Gate 2b hold
  H-L5b.
- **Cost, accepted by the lead.** Design point A is shorter by up to
  **6.6 s at 1.232 W** (265 → ≈ 258 s) and **8.2 s at 1.30 W**: up to
  2.38 J is held back when CH13 reads low.
- **Before the store first reaches V_RES** (recovery from 0 V with the
  screen awake), there is no reserve. L5 then rests on the cap's
  no-shed margin alone (≥ 3.6 % current, ≥ +0.089 V).

Don't lower V_LL: the P1(g) margin is already only +0.07 V.
### 18.8 O18: R_S partial-fault heating (superseded by §19.1: crowbar ahead of R_S, thermal bound)

The Vishay AC-CS data (doc 28909) gives no surface temperature, so the
heating is bounded in time. **Decision: an electronic thermal replica of
R_S plus an SCR crowbar that forces F1 to clear.**

- **Replica:** filtered R_S power = LPF(i²·R_S), τ 10 s, trip band
  **1.0–1.4 W** (nominal 1.2 W). It is sensed AC-side across R_S (common
  mode −1…+47 V) as **true RMS²**. A mean-absolute detector is not
  acceptable unless its crest-factor error is bounded.
- **Crowbar:** ST **TS820-600B** across C_bulk (DS2118 Rev 9: I_GT
  ≤ 200 µA, V_GT ≤ 0.8 V, I_H ≤ 5 mA, I_TSM 73 A, I²t 24.5 A²s, 8 A rms).
  The gate is held from an auxiliary supply taken from the terminal side
  ahead of R_S. The SCR commutates at zero crossings.
- **No false trip** (round2 §3): normal worst 0.216 W (17.5 VAC);
  in-scope UI fault 0.659 W; margin **+0.341 W** to the 1.0 W minimum.
  R_S energy in the first second is ≤ 0.76 J.

Partial faults (trip at the 1.4 W band top):

| R_S fault power | Time to trip | R_S energy |
|---|---|---|
| 1.5 W | 27 s | 41 J |
| 2.0 W | 12 s | — |
| 4.07 W (concept O18 case) | 4.2 s | 17 J |
| 7 W | 2.2 s | — |
| < 1.4 W | no trip | bounded at ≤ 1.4 W continuous = 28 % of the P40 5 W rating, ~45 K hot-spot rise [E, from the derating line] |

Crowbar into F1 (bolted short through the SCR):

| Case | I rms | × In | F1 gate (IEC 60127-2) | R_S | SCR I²t |
|---|---|---|---|---|---|
| 17.5 VAC, 4.0 Ω, F1 at bound | 0.863 A | 3.45 | ≤ 10 s | 6.4 W, 64 J | 7.44 A²s |
| 17.5 VAC, F1 0 Ω | 1.22 A | 4.88 | ≤ 3 s | 12.8 W, 38 J | 4.46 A²s |
| 24 VAC, 0.5 Ω | 2.65 A | 10.6 | ≤ 0.3 s | 54.6 W, 16 J | 2.10 A²s |
| 33 VAC, 0.5 Ω | 3.74 A | 15.0 | ≤ 0.3 s | 109 W, 33 J | 4.19 A²s (I_pk 5.36 A ≪ 73 A) |

- **Worst total:** 4.07 W partial fault 17 J + crowbar 64 J = **≤ 81 J
  within ≤ 14 s**, then F1 is open. A half-wave diode short is bounded
  by the bolted case once crowbarred.
- A false fire costs availability only (F1 is replaceable).
- The detector parts (INA149-class difference amp, LTC1966-class RMS
  converter, TLV7011, latch) are **unverified**. Their pin level, the
  auxiliary supply, and the P-RS surface and plastic temperatures are
  Gate 2b hold **H-RS**.

### 18.9 Placement: R_S back top band, LMR38020 + L1 front

**R_S in the back top band (x +6…+23, y +38…+48): agree.**
- Rise [E, 32 K/W from the derating line]: normal 0.22 W +7 K; in-scope
  fault 0.66 W +21 K; bounded 1.4 W +45 K.
- 24 mm from the EDLC can, 5.5 mm from the S31 module edge, standoff
  1.5 mm, ≥ 3 mm air to plastic (concept F11). Mechanical supplies the
  plastic RTI/TDS; P-RS measures surface and plastic.

**LMR38020 + L1 on the front under the panel (x +13…+28, y +35…+43,
≤ 3.85 mm): agree, with one condition.**
- Heights: LMR38020 SO-8 PowerPAD ~1.7 mm; L1 4 × 4 × 3 mm. Both are
  ≤ 3.85 mm.
- **Condition:** stay out of the concept's "no front parts x ±13,
  y +42…+48" zone. The area x +13…+28 meets that only at x ≥ +14 or
  y ≤ +42.
- Loss: steady ~0.2–0.23 W [E], +10 K at RθJA 42.9 K/W; transient
  0.63 W, +27 K.
- 4.85 mm air to the panel back. Heating of the panel back and LED bar
  is O16 / TH2.
- ≥ 20 mm from the EDLC (y ≥ +35 against can top +14), and far from the
  SHT45.
- **Stacking.** The front area x +13…+28, y +35…+43 overlaps R_S on the
  back (x +6…+23, y +38…+48), and the R_S lead pad at x ≈ +27 is inside
  it. Worst case is R_S bounded at 1.4 W (no trip) plus the buck
  transient: board local +20 K [E] + 27 K gives T_J ≈ 72 °C at a 25 °C
  room, well under 125 °C. Normal: ≈ 25 + 5 [E] + 10 = 40 °C. Gate 2b
  layout keeps the R_S pad copper isolated from the PowerPAD plane, with
  ≥ 4 PowerPAD vias to an inner ground plane. TH2 logs both.

### 18.10 First-second envelope (firstsec; P-CAP4 / P-CAP3 basis)

| Mode | Case | Worst 200 ms window | Limit |
|---|---|---|---|
| Normal | cold start, 33 VAC, 0.5 Ω, C ×1.2, R_S ×0.95, F1 0 Ω | **15.84 VA** (+0.16 VA, 1.0 %) | 16 |
| Normal | dropout ≥ 500 ms | 14.23 | 16 |
| Normal | dropout 300 ms | 11.92 | 16 |
| Normal | from 1 s | 3.176 | 3.25 |
| Fault | cold start | 16.89 (r3) | 17 |
| Fault | dropout 300 ms / 500–1000 ms | 13.05 / 15.37 (r3) | 17 |
| Fault | from 1 s | **5.712 (r3; exceeds, H-VA-FAULT)** | 5.1 |

The cold-start margin is thin (1 %). firstsec §4 shows that +0.5 Ω of
on-board inrush resistance gives 15.42 VA. That is the Gate 2b lever if
the bench shows less margin.

### 18.11 Gate 2b holds (named; Accept-when copied unchanged)

These hold fabrication. The Gate 2b schematic review must close each one.

**v0.9b:** this section is a byte-identical copy of contract §12a (both tables), checked by `hardware/power/consistency.py` (§20.4).

| Hold | Accept when (verbatim from the reviewer) | Annotation (hw-electronics; not part of the clause) |
|---|---|---|
| **#3-1** PFB pin level | "show the real output polarity/inversion and fail-off defaults in a pin-level diagram, including exact AC sense/ground/diode connections and isolation from ACS; establish an admissible C-open residual envelope and bounded one-shot timing over parts, supply and temperature. P-PFB/P2/P3/P3b/P7 must test the actual timeout/cut chain with ACS stuck present, including boot and return, and distinguish timing from the last qualifying edge versus the initiating loss. Keep 560 µF DNP." | v0.9: PFB default bias (PFB_OK pull-down, U99 pull-up) and the truth table are fixed at Gate 2a (parts-selection §19.3). v0.9b: HOLD_TRIP charge = MODE = ¬RUN_ON_AC (§20.1); hold-up states in contract §11c. Pin level stays here. |
| **#3-2** F-a coordination | "retain F-a but show temperature-aware total clearing and non-clearing partial-fault coordination for bridge, resistor, fuse and fixture over the supported source range, using maker-backed bounds or qualified evidence, and recalculate normal/fault/inrush stresses for the ruled VA envelope. Define safe time/temperature limits before P-FUSE; damage is not a stop criterion. Keep Q-E21 and authorized bench evidence as explicit holds." | v0.9: no fault test before qualified stop limits; 200 °C withdrawn (§19.1). v0.9c: R_S band envelope over the whole fault range and every crowbar state, from an optimiser plus vertex and firing-threshold seeding (A ≤ 2.37 W indefinite; B ≤ 489 J / 120.1 s; C ≤ 87 J; D ≤ 167 J; E ≤ 56 J; fired residual ≤ 49.5 J, fired ≥ 3.55 In half / 4.32 In full), the thermal envelope with afterheat and the crowbar-fails-to-fire path (T_S ≤ 192 °C, T_TCO ≤ 162 °C, PL1 ≤ 104 °C shielded) and the TCO1 window (I²t ≤ 57 A²s, break ≤ 4.24 A, τ_T ≤ 20 s, superseded in v0.9d: ≤ 10 s) (round5 §1, §2b, §2c; parts-selection §21.1). The v0.9b round-4 figures (45.7 J, 488 J, staircase peaks) are superseded. SCR and crowbar-bridge stress, FST breaking capacity and total clearing I²t join H-RS. v0.9d (round 6, lead Q-R6-1): the v0.9c thermal envelope and τ_T ≤ 20 s are superseded by the closed-form adiabatic envelope (T_core ≤ 314 °C, T_S ≤ 197 °C, T_TCO1 ≤ 190 °C, PL1 ≤ 113 °C shielded; R_S sacrificial in fault paths) with TCO1 Tf ≤ 98 °C, f ≥ 0.90, τ_T ≤ 10 s, the H-RS-ST self-test and fired prospective 31.0 A (round6 §1–§3; parts-selection §22.1). v0.9e (round 7, lead #3 7644865675 and Q-R7-1): scope = one fault, crowbar-failed transitions with an R_S fault are double faults out of the analytic envelope; joint bound (superseded in v0.9f) PL1 ≤ 117.6 °C vs 123 °C (FR-PC HDT(0.45 MPa) ≥ 138 °C − 15 K), T_core ≤ 351 °C, T_S ≤ 208 °C, T_TCO1 ≤ 200 °C (round7 §1; parts-selection §23.1); the v0.9d envelope is superseded. v0.9f (round 8, lead #3 7645182839): in-scope fired topology = main-bridge diode short with a healthy crowbar; analytic residual ≤ 87.0 J (band C); fallback (C) shield, PL1/rise ≤ 0.379 (mechanical v1.5); joint bound PL1 ≤ 110.6 °C vs the 118 °C line and 123 °C, T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C (round8 §1; parts-selection §24.1); the v0.9e envelope is superseded. v0.9g (round 9, #3 7645381608): one fired event that changes band during clearing is bounded cumulatively, E_RS ≤ R_S,max × k_F × (2.75 In)² × 10 s + arc = 64.8 J ≤ the carried 87.0 J (round9 §1; parts-selection §25.1); the round-8 envelope (T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C, PL1 ≤ 110.6 °C at 0.379) stands; interrupted-clearing sequences (Q-R9-1) are in scope as Gate 2b hold H-RS-PULSE (lead #3 7645523629) with the P-RS (g) pulse-train release blocker. v0.9h (round 10, #3 7645557900): the round-9 floor is a per-cycle RMS value, so the lemma is applied to the per-cycle RMS history and the start and end partial cycles are added (each ≤ one cycle at the peak R_S current 3.318 A, ×2): E_RS ≤ 50.9 + 6.3 + 14.0 = 71.2 J ≤ the carried 87.0 J (round10 §1; parts-selection §26.1); 64.8 J is superseded; envelope unchanged. |
| **#3-4** contacts / removal | "tie lead time to the inspectable contact/assembly geometry and specified removal envelope, hold P-BODY/W5 with no unsupported break-under-load credit, and resolve the actual no-WDO reset/ARM/witness behavior in the common truth table." | No superseded limit. |
| **#3-6** drawing fit | "inspect matching electronics/mechanical drawings for Eaton worst-case length/diameter/retention, moved boss, AC05-CS, screw/tool access, mated antenna route and thermal/sensor distances. Retain exact FFC orientation, NHD LED-edge, ST7701SN flip/touch and module boot/flash qualification holds; mark no unverified alternate as build-qualified." | P40 table in contract §2 (mechanical v1.3 @ ed177e2: F11 shift, F6, B17); fit items remain here. |
| **#6-1** load/phase, FW-TX1 | "demonstrate ≤5.40 VA across cold start and returns, including longer dropouts, or take the counterexample back to the lead for an explicit new ruling. Make the first second a pass/fail test; enforce ≤3.25 VA in each subsequent sliding 200 ms terminal window from both events. Bound the legal load/phase combinations and attach enforceability evidence for FW-TX1, including exempt-priority traffic; keep P1 measured margin and its ruled fallback separate." | Superseded limit: ≤5.40 VA is replaced by the ruled 16/17 VA first-second envelope and ≤3.25/5.1 VA from 1 s. Still open: load/phase enumeration, the bridge-drop sensitivity (16.024 VA at 0.5 V, §19.4) and FW-TX1 enforceability. |
| **#6-3** isolation transitions | "provide exact pin-level default and transition paths, show how cutoff drives isolation and MODE during normal loss and ACS-stuck loss, and bound both directions through power-down, reset, return and the specified faults, including charger/boost and gate behavior. Carry timed, numeric leakage/rail/energy criteria in P-BUF5 and prove no BT1 reserve debit beyond the recalculated allowance (#3 finding 3)." | v0.9: 0.68 W charger/boost overlap is an estimate [E], not a bound; worst overlap and transitions belong here (§19.6). The 84 mJ bulk-only draw is an objective. v0.9b: every MODE = 1 episode charges HOLD_TRIP (§20.1). |
| **#6-4** 0 V recovery | "apply the ruled floor and no-flicker criterion at the cover, including mandatory traffic, or obtain an explicit, quantified exemption for urgent-TX blanking and its recovery behavior. Bound the actual branch/LED/charger equilibrium and worst-case 0 V recovery with measured acceptance criteria and all admitted traffic; include the fallback setting if retained." | Superseded: urgent-TX blanking is designed out (UI_CHG_INH, FW-L5-RADIO, FW-L5-WAKE, C_VBR), not exempted. v0.9b: one degraded-UI table DU1–DU10 (contract §11b); v0.9c: VBR_OK wake input (DU5) and the DU3 legal set as the one traffic rule; measured acceptance stays here and in P-QB4. |
| **#6-5** ADC acquisition | "define valid depletion/disconnection handling, fail-off for existing and new calls with true-OCV/delay margins, and prove acquisition/error, bounded recovery and no chatter under charger/TX/reset/return. Reconcile P-CHGINH and the remaining 18.0 V text with L4 and the state table; keep hardware inhibits dominant." | v0.9b (historical, superseded by v0.9c): one hold-up table HU1–HU12 (contract §11c): admission dwell ≥ 400 ms (τ 75 ms), open cell ≤ 1.04 V, stale > 10 s, FW-CELL-MODE, cross-check expiry. v0.9c: HU1–HU14 (HU5 acquisition and expiry cases, HU13 deadline, HU14 HA cause and automatic recovery); CH1 error budget E_VBUS 0.23 V (§11a). The 18.0 V text is withdrawn (L4: V_LL 16.5 V). |
| **#6-6** as-built thermal/energy | "link the rated/end-of-life energy and local thermal/tolerance assumptions to the as-built geometry and test conditions, including simultaneous loads and the actual fallback envelope if used. Keep 19.5 mm slot, retention, boss/clearance and thermal separation as mechanical acceptance items, and keep full UX/TH2 traces as later evidence rather than calling the model a physical pass." | No superseded limit; the 1.232 W fallback envelope is ≥ 258 s to V_RES (§19.6). |

Other holds (no reviewer clause; a lead clause where one is given):

| Hold | Subject and Accept when |
|---|---|
| **H-RS** | Pin-level R_S protection domain: differential true-RMS² sensing across R_S with the error budget (1.03–1.37 W), passive replica memory, aux LDO from the crowbar bridge, normally-fire gate with Q_H hold-off and its power-up ordering, R_CB and crowbar bridge surge ratings (SCR and D22–D25 not claimed to survive a clearing event; failure modes inside the envelope, parts-selection §20.1), FST breaking capacity (prospective 31.0 A rms fired, the round5 §1b conducting maximum with R_F1 = 0 — the 29.5 A figure is withdrawn — / 66 A hard short [E] at 33 VAC) and total clearing I²t, F1 thermal memory (round5 §2c model [E]), AC05 short-time capability, crowbar V_FIRE max (≤ 12 V assumed) and R_CB, verified MPNs; qualified R_S / plastic stop limits before any P-FUSE or P-RS fault test (required enclosure material rating, Q-E21); P-RS cooling-curve check of d ln u/dt ≥ −1/τ_r. F1 element inside the round11 kernel class (first-order or two-body, τ ≥ 0.43 s, R_hot/R_cold ≤ 5.2; round11 §1, v0.9i). **TCO1** MPN, Tf/Th, I_r ≥ 2.5 A AC, U_r ≥ 50 VAC, fusing I²t > F1 clearing I²t, sleeve; Tf ≤ 98 °C, T_m ≥ 210 °C (v0.9f, round8 §1; was 200 °C in v0.9e and 190 °C before); measured k_T, f ≥ 0.90, ρ, ρ_pl and τ_T ≤ 10 s (P-RS (f)) inside the round6 §2 / round8 §1 window; TP-PL1–4 inside the P-RS (f) limits. **Accept when (lead, #3 7641486846, Q5): "no false fire across 17.5-33 VAC, power-up and AC return including 1-1000 ms dropouts and bounce, at both temperature extremes."** |
| **H-RS-ST** | **R_S protection self-test** (lead ruling Q-R6-1, #3 7644626225): power-on and periodic (period ≤ 24 h) test of the replica detector and the crowbar gate path up to the gate drive, **without firing into the line**; on failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL). Concept (parts-selection §22.1): MCU-driven test injection into the RMS² sense input through an isolating, fail-to-fire stage (a stuck injection can only fire the crowbar); the gate-drive node read back through an isolated status; a test-block element in the gate path that conducts unless actively driven and is itself proven to return to conduction in every test. Coverage, the test-block element's own failure modes, the period and the exposure argument are this hold; every crowbar-failed transition combined with an R_S fault is an independent double fault outside the analytic envelope (lead #3 7644865675); this hold limits its exposure to one period (≤ 24 h). **Accept when (lead, #3 7644626225, Q-R6-1): "the coverage shows every single detector or crowbar-gate failure that would prevent firing is detected within one period, and the period is chosen so the exposure is justified in writing."** |
| **H-RS-PULSE** | **TCO1 lag under pulsed heating (interrupted clearing)** (lead ruling Q-R9-1, #3 7645523629): with an R_S fault (the single fault), mains drops and brownouts are normal environment, so a crowbar event that clears, re-arms and fires again on each AC return is in scope. Gate 2a basis (accepted): each fired event adds ≤ 71.2 J (round10 §1, per-cycle form; was 64.8 J in round9 §1); average R_S power ≤ 2.37 W, TCO1-governed; F1 thermal memory only shortens later clearings. The TCO1 lag under pulsed heating is not yet bounded. Bench: P-RS (g) interrupted-clearing pulse train (repeat AC drops timed inside the clearing until F1 or TCO1 opens), a **release blocker**: PL1 ≤ 118 °C and T_TCO1 ≤ 210 °C, and the unit ends safe. **Accept when (lead, #3 7645523629, Q-R9-1): "before release, bound TCO1 lag under pulsed heating using the chosen TCO1 part's data, or show it with a bench measurement."** |
| **H-L5c** | **Accept when (lead, #3 7641486846, Q2): "the modelled margin is re-proven with the real worst PPDU and beacon/DTIM RX timing, with no shed at an empty store."** Interim rule: one PPDU ≤ 6 ms (DU3; round3 §6, round4 §3). |
| **H-L5a** | IDF on the ESP32-S31 provides, and the degraded-session code uses: Wi-Fi max TX power (`esp_wifi_set_max_tx_power`), 11b rates off (`esp_wifi_config_11b_rate`), HT20 (`esp_wifi_set_bandwidth`), BLE and 802.15.4 TX power setters. If any is missing, use option 2 (16 dBm all radios); if 11b cannot be disabled, P-QB4 measures 11b peak current at the cap before release. Enforceability of DU3 and DU5 (block and window rule, RX/scan/beacon counted, wake radio quiet; modem-sleep listen interval/DTIM). |
| **H-L5b** | Pin-level re-arm path: TPS61169 CTRL shutdown delay (SNVSA40B) > 20 µs pulse; TPS61021A EN restart and TPS2553 turn-on times (SLVSDM0, SLVS841G); EN gap (boost and LED CTRL both low) ≤ 1 ms (DU8); C_VBR ≥ 470 µF effective (1000 µF design) so V_BR stays ≥ TPS61169 V_IN min (2.70 V [verify]) at zero store (DU7); UI_CHG_INH pin level (U100 into BQ25173 /CE); P-QB4 photodiode shows no blank through a forced shed and re-arm. |
| O16 | NHD LED-bar edge confirmed from Newhaven. |
| O17 | Eaton HV1840 length tolerance; boss fallback (+24, −35) if L > 44.0 mm. |
| O19 | F1 local derating; clips vs pigtail. |
| O21 | Taoglas FXP73 drawing dimensions. |
| O22 | U.FL mirror and mated height. |
| **H-PFBIO** | PFB_OK MCU input (lead #5 7642559615, Q-FW-49): GPIO assignment. The §14.7 map has 0 spare GPIO. Proposal: move RECOVERY_BTN (GPIO57, non-safety, polled) to 165 byte 1 bit 5 and put PFB_OK on GPIO57 through U101; fallback PFB_OK on 165 bit 5 (polled, no GPIO) only if the lead accepts a non-GPIO read. Close when the S31 pin map names a non-strapping GPIO with no JTAG/USB/LCD function, hw-firmware confirms the HAL bit, and P-PFB (f) passes. **Lead ruling 6 (#3 7642678566): RECOVERY_BTN moves to 165 bit 5 only if recovery is app-level; the ROM BOOT strap (GPIO61, 10 kΩ pull-up, pulled low on the TC2030 header), the TC2030 UART0 programming path and USB Serial-JTAG download (GPIO33/34) stay unchanged, so recovery works with an unhealthy or non-booting app. Also close when P-PFB (g) shows ROM download entry and a reflash from an image whose app fails to boot.** |
| **H-RAD** | Radar bench acceptance (CR-3, lead #8 7678378510; docs/deltas/bench-plan-v9.0-cr3-radar-delta.md). Close when P-RAD1, P-RAD2 (Path N, or Path F under H-CR3-ISO), P-RAD3–P-RAD6, TH-RAD, RAD4-S1…S8, RAD-VA1…VA5, QB4-R1…R3, BUF5-R1…R4, **P-CAP4-R** (normal) **and P-CAP3-R** (single fault) all pass on the rev A board at their stated limits, with tab power ≤ 10 mW measured at R118 and the BUF5 transfer headroom ≥ 1.0 ms. **P-CAP4-R** (normal runs, no fault injected) must show the throttle settling **≤ 19 ms** from each radar load step and **first second ≤ 16 VA, ≤ 3.25 VA from 1 s** in every sliding 200 ms window, including the FW-RADAR-VA wake and dark transitions. **P-CAP3-R** (the P-CAP3 UI-branch faults injected, radar running) must show **first second ≤ 17 VA, ≤ 5.1 VA from 1 s** (not met on paper with the r3-corrected fault load; H-VA-FAULT must close first). The stop values (17 / 3.4 VA normal; P-CAP3 limits and 5.5 VA fault) abort a run and are not acceptance. None of these rows runs before H-RAD-REG closes. |
| **H-RAD-REG** | **Owner sign-off (Stefan) before first RF operation of own boards** (CR-3; Stefan's decision #8 7678969413). Stefan owns the regulatory determination; the team does no regulatory analysis. Closes when Stefan's explicit go-ahead for the first RF operation (powered bench, prototype or installed) of the identified board revision is recorded on the issue. FW-RADAR-REG keeps RADAR_EN compiled out until this closes. |
| **H-VA-FAULT** | **Single-fault line VA (apply r3, reviewer #8 7679269420 finding 1; lead decision pending).** The corrected fault load (continuous RX added; firstsec.py and rework.py case G) gives **5.712 VA from 1 s with no radar** and 5.737 VA with the radar (AWAKE), against **5.1 VA**; first second 16.89 / 16.90 ≤ 17. The 4.996 / 5.003 VA figures are withdrawn. No enforceable exclusion exists in the current design. Options (cr3_radar.out.md §2b): **O1** RILIM ≥ 107 k (I_OS 217–287 mA; 5.031 VA) limits the branch in normal operation below the 320 mA need at 1.30 W; **O2** an independent averaged over-current trip on the total buck current into SHED (trip ≈ 520 mA, τ 30 ms, ≈ 14 ms to trip) [E], recommended; **O3** a re-ruling of the limit. Also pre-existing: the 76.8 k I_OS min (303 mA) is below the 320 mA normal need at the 1.30 W set point. Closes on a lead ruling and, for O1/O2, a reviewed design change and P-CAP3-R. |
| **H-CR3-ISO** | Front/back wake isolation (Q-R10, lead ruling #8 7677786378). Two acceptance paths in P-RAD2 (bench v9.0). **Path N (nominal):** P-RAD2 meets the with-wall (27.1 dB) and no-wall (36.9 dB) limits separately, (b) gives no WAKE and the scored front/rear trials pass. **If either limit is not met, the only fallback is a tighter wake rule** (minimum wake range 0.5 m and/or approach plus dwell, firmware): **Path F.** **Path F entry (apply r3):** any Path N rear-side miss enters Path F: an (a) isolation shortfall in either wall condition, a WAKE in (b) (a (b)-only miss with (a) met included), or a rear WAKE in T4–T6. Each missed item is **recorded on the issue as a miss** with its measured value ((a) dB shortfall per wall condition; (b) WAKE count and range; rear WAKE count per set) and stays a miss. A front-only miss in (c) (front WAKE late or missing) does not enter Path F: it fails P-RAD2 and goes to the lead. With the tighter rule (F-R: floor 0.5 m, no added latency; F-C: confirmation dwell T_c ≤ 0.30 s; parameters recorded; bench v9.0 P-RAD2), (b) and T1–T6 are rerun at the same trial counts, and Path F closes this hold only with **0 rear or through-wall screen wakes** in every rear set and the front 1.5 m wake ≥ 48/50 within **0.5 s + T_c (≤ 0.8 s)** (approach) or 2.0 s (dwell). PRESENCE through walls stays allowed (Stefan accepts it). **No hardware change** (no ABS-T, window or layout change) and no acceptance of rear wake on either path. |
| **H-CR3-FS** | First-second and short-dropout VA with the radar load (Q-R11, lead ruling #8 7677786378): **a Gate 2b schematic item**, not apply work. Close at the Gate 2b schematic review when firstsec.py models dropouts shorter than 63 ms with the radar island load and the worst case stays ≤ 16 VA (≤ 17 VA single fault). Until then the bound is the worst modelled return plus the radar term (15.01 / 15.89 VA). |
| **H-CR3-ABS** | Back absorber ABS-P (Q-R12, lead ruling #8 7677786378; MISC31 Laird Eccosorb JCS-Next 1.5 mm -SA), confirmed at Gate 2b. Close when **both** hold: (1) **either** the UL file shows UL 94 **V-0** at the thickness used (≤ 1.5 mm) with a temperature rating covering the plate pocket, **or** the absorber is moved outside the enclosure-wall flame argument, with explicit flame-boundary evidence from hw-mechanical (a non-V-0 absorber is allowed only with that evidence); and (2) a Laird quote fixes the ordering code and price. No other fallback. |

The Fix-now parts of #3-1, #3-3, #3-4, #3-7, #6-3 and #6-5 are in
§18.1–§18.5. O20 is closed by the contract (J3/J4 under the panel). O18
is decided in §18.8.

### 18.12 BOM changes (bom-v0.csv)

| Row | Change |
|---|---|
| 29 | AND2 7 → 6 (RUN_ON_AC moves to an AND3) |
| 30 | AND3 8 → 9 (U66 = RUN_ON_AC) |
| 31 | inverters 3 → 4 (U99 = ¬PFB_OK) |
| P2 | U98 note: Q = PFB_OK; ¬Q via U99 |
| X1 (new) | Q95 ST TS820-600B-TR, DPAK, crowbar SCR [price est, stock unverified] |
| X2 (new) | MISC10 R_S replica detector, placeholder ~$12 at qty 1 [unverified, H-RS] |

`bom_totals.py` re-run on builder.mi (bom-v0.csv sha256 d13c3750).
Option E per unit:

| Qty | Parts | Board / unit | All-in / unit |
|---|---|---|---|
| 1 | $461.31 | $875.59 | **$995.59** |
| 2 | $260.92 | $470.56 | **$590.56** |
| 10 | $226.88 (+attrition $238.23) | $286.77 | **$386.77** |
| 100 | $197.53 (+attrition $207.41) | $216.81 | **$296.81** |

E at qty 2 rises **$16.40** per unit from v0.7 ($574.16), mostly from
the crowbar detector placeholder and its assembly setup. This goes to
Q-B9 (Stefan): $590.56 is above the ~$518 he accepted.

## 19. Delta round 3 rework (v0.9)

Fixes the six round-3 findings (#3 7640720581) under the lead's
pre-authorisation. **§19 supersedes §18 where they conflict.** Models,
run on builder.mi in Docker (python:3.12-slim, Python 3.12.16):

| File | What | sha256 (first 8) |
|---|---|---|
| `hardware/power/round3.py` | §1 L5 dynamic UI-branch model (full phase sweep, RX, zero store); §2 O18 sweep and fail-safe crowbar; §3 hold-up thresholds at I_CHG +20 %; §4 PFB truth table; §5 I²t and bridge-drop sensitivity | 55279c99 (v0.9a: + §6 H-L5c, §7 TCO1; §1–§5 output unchanged) |
| `hardware/power/round3.out.md` | its output | 73230f8e (v0.9a) |
| `hardware/power/firstsec.py` | I²t print corrected (§19.4) | afac6c16 |
| `hardware/power/firstsec.out.md` | its output | ede85920 |
| `hardware/power/round2.py` / `.out.md` | unchanged; its §1, §3, §4 and §6 are superseded by round3 §3, §2, §4 and §1 | ccedd868 / 1deead03 |

Everything below is a **calculation**, not a measurement. [E] marks an
estimate. Nothing in §19 needed a stop: Wi-Fi stays at 17 dBm, HT20,
11b off, and BLE / 802.15.4 caps are unchanged (16 / 17 dBm).

### 19.1 O18: whole partial-fault range and a fail-safe crowbar (finding 1)

**Architecture change (Gate 2a).** The round-2 crowbar across C_bulk is
withdrawn: a main-bridge diode short could bypass it, and its initial
discharge of C_bulk was not line-limited.

- **Crowbar ahead of R_S, floating.** ST TS820-600B with its own bridge
  D22–D25 (MBRS2H100T3G) and a series **R_CB 0.5 Ω** pulse resistor,
  from the R_S line-side node (after F1) to the C terminal. It is not
  tied to bus−. Fired, it shorts the line through R_CB, F1 and the
  source only. No main-bridge state can bypass it. ~~R_S current
  stops~~ (withdrawn v0.9b: R_S stays in parallel with the fired crowbar
  and keeps a residual feed until F1 clears, §20.1).
- **One self-contained protection domain.** Referenced to the crowbar
  bridge minus, powered by its own aux LDO from the crowbar bridge
  (ahead of R_S, so it survives any bus-side fault). It holds the
  replica (fed by the differential voltage across R_S), its comparator
  and the gate circuit. No board supply, ADC channel or firmware is in
  the loop. The ADS7953 spare count is unchanged (CH11, CH15).
- **Normally-fire gate.** The SCR gate fires every half-cycle once the
  rectified line exceeds V_FIRE (Zener + R_G, ≤ 12 V [E]) unless the
  hold-off FET Q_H shorts it. Q_H is on only while the aux is up **and**
  the replica comparator says OK. **Power-up ordering requirement
  (H-RS):** Q_H must be on before the line reaches V_FIRE,min on the
  first half-cycle, that is V_GS(th),max + aux headroom < V_FIRE,min, and
  the comparator output must default to "OK" below its supply minimum
  only through a pull-up that a trip overrides. A violation costs
  availability (F1 opens on power-up), never protection.
- **Replica memory.** τ_r 10 s, a passive RC that decays only through its
  own τ when unpowered, so a power cycle never resets it.

**Thermal-dominance bound (round3 §2a).** For any R_S power history and
τ_r ≤ τ_b, the body-filtered R_S power never exceeds the largest replica
value reached. The replica can't exceed the trip point without tripping,
so **body-filtered power ≤ 1.4 W at all times before a trip**, for any
fault resistance, line voltage or time profile. The condition on the
protected point (surface or nearest plastic) is that it never cools
faster than the replica: d ln u/dt ≥ −1/τ_r. P-RS measures that from a
cooling curve. The τ_b ~ 90 s estimate is not credited. Detector error
1.2 W × (1 ± 10 %) ± 0.05 W gives 1.03–1.37 W, inside the 1.0–1.4 W
band.

**Envelope (round3 §2b, every I_RS from 0 to bolted, 17.5 VAC / 4 Ω and
20–33 VAC / 0.5 Ω).** The round-2 "≤ 81 J / ≤ 14 s" is withdrawn: it
was one example. No finite energy or time bound is claimed in or near
the band.

| R_S power (hot) | Outcome | Bound |
|---|---|---|
| < 1.0 W | no trip | indefinitely ≤ 1.0 W (≤ 20 % of the 5 W rating) |
| 1.0–1.4 W | may trip | **thermal: body-filtered ≤ 1.4 W indefinitely** (28 % of rating; +45 K [E]) |
| > 1.4 W | trips (66.5 s at 1.40 W, 4.2 s at 4.07 W, 0.1 s at the 33 VAC bolted 125 W) | body-filtered ≤ 1.4 W before the trip; then F1 clears at the crowbar current with a residual R_S feed (v0.9b §20.1 figures E_res 45.7 J / 5.97 W are superseded by the v0.9c band envelope, §21.1; the round-3 zero-current claim is withdrawn) |

**Minimum clearing current with the crowbar fired (round3 §2c). Superseded by §20.1 (round4 §1, full sweep): minimum 3.55 In half-wave at 17.5 VAC / 5.7 Ω (≤ 10 s); peak 44.7 A at 33 VAC / 0.5 Ω.** Round-3 table, F1 at
its 5.2 Ω cold bound at 17.5 VAC, V_FIRE 9–12 V:

| Supply | Full wave | One crowbar diode open (half wave) | Peak (1st half-cycle) |
|---|---|---|---|
| 17.5 VAC / 4.0 Ω | 1.48 A, 5.9 In, ≤ 3 s | 1.04 A, 4.2 In at 4 Ω (5.7 Ω gives 3.55 In, §20.1) | 4.1 A |
| 20 VAC / 0.5 Ω | 9.15 A, 37 In, ≤ 0.3 s | 6.47 A, 26 In, ≤ 0.3 s | 14.8 A |
| 33 VAC / 0.5 Ω | 16.2 A, 65 In, ≤ 0.3 s | 11.5 A, ≤ 0.3 s | round-3 figure withdrawn; **44.7 A** at 33 VAC / 0.5 Ω in §20.1 (TS820 I_TSM 73 A, non-repetitive) |

All rows stay below the assumed 35 A FST breaking capacity [verify,
H-RS]. Asymmetric main-bridge faults don't change these numbers: the
crowbar current doesn't flow through the main bridge.

**Local C_bulk discharge.** The crowbar touches only the line-side node
and the C terminal. A C_bulk discharge path through it needs both a
high-side and a low-side main-bridge diode short, which short C_bulk
anyway. With one short, a healthy diode blocks the path. Any path via
node A includes R_S: ≤ 6.0 A peak, ≤ 0.43 J. The round-2 dI/dt concern
no longer applies.

**Loss of the protective path (round3 §2d).**

| Failure | Result | Class |
|---|---|---|
| Aux LDO or diode open, detector unpowered, comparator stuck "not OK", Q_H open | self-fire → F1 clears | fail-safe (availability) |
| SCR short, crowbar diode short | line shorted ahead of R_S → F1 clears | fail-safe |
| Crowbar diode open | half-wave crowbar, ≥ 3.55 In (§20.1) | still clears (≤ 10 s) |
| SCR open, Zener or R_G open, Q_H short, sense open (reads 0), replica capacitor short, comparator stuck "OK" | no crowbar | **latent single fault** |

**Latent fault plus a partial fault (a double fault).** F1 alone
protects: ≤ (2.1 In)² × R_S = **2.37 W indefinitely**, ≤ 4.07 W for
≤ 120 s, higher powers ≤ 10 s. Above ~45 W the AC05-CS fusing
characteristic also opens R_S (3–22 s, doc 28909). Whether that needs a
proof test or a passive backstop is a question for the lead (§19.8).

**No false trip (round3 §2e).** With a warm replica and repeated
returns: P_ss + (E₁/τ)/(1 − e^(−T/τ)) ≤ 1.0 W. Worst is 17.5 VAC with an
in-scope UI fault: steady 0.659 W, margin +0.265 W, minimum event
spacing **2.52 s**. Normal operation needs only 0.34–0.42 s. A faster
return train with a fault present can fire the crowbar: availability
only.

**Stop limits.** The 200 °C R_S figure is withdrawn as a stop limit. No
P-FUSE or P-RS fault test runs until qualified limits exist (Vishay
surface data or a qualified engineer). Exact parts, detector error,
thermal design, manufacturer total clearing I²t, hot SCR and bridge
stress, and measured temperatures stay in H-RS, #3-2 and Q-E21.

### 19.2 L5: full phase sweep with RX, zero-store entry (finding 2)

**Model (round3 §1).** Corner: 17.5 VAC / 4 Ω, F1 at 5.2 Ω, C_bulk
−20 %, R_S +5 %. Time-stepped bridge, bus, throttle (τ 0.2–3 ms),
foldback, LED, store, boost, charger and SHED latch, 400 steps per
cycle, 24 burst phases per case. Radio load is the **datasheet row
bound**, not an interpolation:

| Radio | Ruled cap | Row used (S31 v0.6 Table 5-5) |
|---|---|---|
| Wi-Fi | 17 dBm, HT20, 11b off | HT20 MCS7 18 dBm, **299 mA** |
| 802.15.4 | 17 dBm | 19 dBm, **310 mA** |
| BLE | 16 dBm | 20 dBm, **340 mA** (no row between 11 and 20 dBm, so lowering BLE to 14 dBm doesn't help the bound) |

**Pass criterion at zero store:** no shed **and** V_BR ≥ 2.70 V (TPS61169
V_IN min [verify SLVSB66]). At zero store a shed is a blank, so this is
the governing case and the V_RES reserve becomes margin.

**Counterexample: round-2 design (round3 §1a0).** With the UI-store
charger left on, the bus sits at the foldback equilibrium (~17.8 V
valley) and even one 5 ms block sheds: Wi-Fi −0.018 V, 802.15.4
−0.074 V, BLE −0.226 V. Round 2's +0.089 V was not a bound.

**New design element: UI_CHG_INH.** A firmware-driven net ORed into the
BQ25173 /CE (U100 SN74LVC1G32: /CE = ¬U95 ∨ UI_CHG_INH), with a pull-up
so it is inhibited at reset. **Asserted for the whole degraded session**,
together with CHG_INH for the hold-up cell.

**Firmware rule FW-L5-RADIO (degraded session only):**
- All radio-active time on any radio (TX, RX, scan, listen) counts as a
  block at the row current above.
- Blocks ≤ 5 ms, gap ≥ 50 ms, ≤ 10 ms of blocks in any 200 ms window
  (≤ 2 blocks). Bursts are **spaced**, not phase-aligned.
- No continuous RX: Wi-Fi in modem-sleep power save (never PS_NONE);
  no BLE or 802.15.4 scan or RX outside a block.
- An HT-mixed PPDU at the lowest rate can last ~5.48 ms: H-L5a confirms
  the rate floor keeps each PPDU ≤ 5 ms. **Superseded by §19.9 (lead
  Q2):** a block may also be exactly one PPDU of ≤ 6 ms (≤ 2 blocks,
  ≤ 12 ms per 200 ms); H-L5c closes it with the real PPDU and DTIM timing.
- **FW-L5-REP:** after any shed in a session, drop to 1 × 5 ms per
  400 ms for the rest of the session and log it.

**Results (zero store, UI_CHG_INH, C_VBR 1000 µF, worst of 24 phases and
both converter-loss bases):**

| Pattern | Wi-Fi 299 mA | 802.15.4 310 mA | BLE 340 mA | Min V_BR |
|---|---|---|---|---|
| 1 × 5 ms | +0.965 V | +0.918 V | +0.780 V | 3.163 V |
| **2 × 5 ms, gap 50 ms (worst legal)** | **+0.920 V** | **+0.865 V** | **+0.723 V** | 3.163 V |
| 2 × 5 ms, gap 95 ms | +0.953 V | +0.906 V | +0.776 V | 3.163 V |
| 3 × 5 ms (prohibited, for scale) | +0.919 V | +0.863 V | +0.722 V | 3.163 V |
| 1 × 10 ms (round-2 basis, now prohibited) | +0.156 V | +0.064 V | **−0.190 V, sheds** | 2.869 V |

- **RX (round3 §1d):** continuous Wi-Fi RX at 117 mA between blocks
  sheds (−0.229 V); BLE scan at ~100 mA [E] sheds (−0.116 V). That is
  why the rule counts all radio-active time as blocks.
- **Loop speed (§1c):** τ_thr 0.2–3 ms × τ_f 1–5 ms all pass, worst
  +0.685 V.
- **C_VBR (§1b):** 220 µF fails (2.617 V); **470 µF passes (3.000 V);
  design 1000 µF** (3.163 V). BOM row X4.
- **Store at V_RES (§1e):** the same patterns pass with no store draw.
- 802.11b (377 mA) would pass at 5 ms blocks (+0.596 V) but stays off.

**Entry, refill and repetition (§1f).** Entry uses CH13 sampled
≤ 100 ms with a guard of V_RES + 0.05 V; the maximum store drain of
~0.036 V/s means entry happens before the cut-off. The store is not
charged in a session. After it ends, the charger refills from the
surplus: 96 mA average, so 0 → 1.06 V takes 418 s at EOL C and 862 s at
78 F. The round-2 "3.3 s at 50 % duty" is withdrawn. One 293 ms shed
costs 0.035 J, so the 0.779 J reserve covers 22 sheds.

**Voltage and timing budget through a shed and re-arm (§1g, store
≥ V_CUT):** boost takeover V_BR ≥ 2.869 V (50 mV undershoot [E]),
+0.169 V over 2.70 V. The EN gap droop with C_VBR 1000 µF is 0.66 mV at
20 µs, 50 mV at 1.5 ms (+0.119 V) and 99 mV at 3 ms (+0.069 V). The
≤ 20 µs BL_EN pulse dips a 1 ms moving average by ≤ 2 %.

**P-QB4 (revised):**
- 45 cd/m² is the steady level (≥ 1 s average). "No blank" means the
  1 ms moving average never falls below 90 % of steady.
- Bracket F1 to 5.2 Ω by series R injection; time the injected shed
  separately from the re-arm.
- Photodiode ≥ 1 MS/s plus scope.
- Run with UI_CHG_INH and FW-L5-RADIO.

### 19.3 PFB defaults and hold-up state guarantees (finding 3)

**PFB (round3 §4).**
- The SN74LVC1G123 Q is high-Z when unpowered (I_off, SCES586E), not
  driven low. The design adds a pull-down on PFB_OK (**v0.9c: 10 kΩ 1 %, §21.5; the
  100 kΩ value is withdrawn**) and a **100 kΩ pull-up on the U99 output** into the HOLD_TRIP diode-OR, so
  the unpowered state reads as loss (MISC9).
- MODE = 1 is **auto** (boost from the cell when V_IN falls), not "buck
  forced". MODE = 0 is forced buck (charging).
- **v0.9b (§20.1): HOLD_TRIP charge = MODE = ¬RUN_ON_AC.** Every MODE = 1
  episode, including a loss seen by PF alone, starts the timer (the round-3
  exception is withdrawn).

| Condition | PFB_OK | RUN_ON_AC | MODE | Timer |
|---|---|---|---|---|
| Power-up / reset (CLR low) | 0 | 0 | 1 (auto) | runs |
| AC present, all OK | 1 | 1 | 0 (buck) | not running |
| AC present, PF low only (e.g. TCO1 or F1 open) | 1 | 0 | 1 | **runs** (v0.9b) |
| AC lost | 0 | 0 | 1 (boost) | runs |
| Comparator stuck either way | 0 | 0 | 1 | runs |
| One-shot unpowered | 0 (pull-down) | 0 | 1 | runs (pull-up) |
| Q stuck high | 1 | AC_OK ∧ PF_OK | ¬RUN_ON_AC | primary AC_FAIL path |

**Hold-up thresholds (round3 §3).** I·R uses I_CHG +20 %: 60 mA ×
0.25 Ω = 15 mV.

| Budget | Running sample (charger may be active) | Admission sample |
|---|---|---|
| Sense | 20 mV | 20 mV |
| I·R | 15 mV | 0 (CHG_INH asserted ≥ 400 ms, Q_CELL open; v0.9b HU3) |
| Relaxation | 10 mV [E] | 10 mV [E] |
| Action latency | 1 mV (valid samples only, below) | — |
| **Total** | **46 mV** | **30 mV** |

| Threshold (measured) | Was | Now | True equivalent |
|---|---|---|---|
| READY (admission) | 2.425 V | **2.420 V** | ≥ 2.390 V; reachable: 2.45 − 0.010 − 0.020 |
| Off (existing outputs opened) | 2.335 V | **2.338 V** | floor **2.292 V** |
| Hysteresis | 90 mV | 82 mV | chatter bound 32.5 mV |

At the floor, the 7.8 F / 0.25 Ω frontier gives reserve **30.6 %**,
Eq. 4 **+95 mV**, **+478 mJ** over the 25 % floor: **M1 met**. 7.6 F /
0.25 Ω fails M1 (28.7 %); the 7.8 F acceptance stands.

**FW-CELL-VALID.** A sample is valid only after MODE = 0 for ≥ 100 ms;
then the cell only leaks (≤ 6.6 µV/s) or charges, so the 1 mV latency
term holds. In MODE = 1 the cell can drain at up to ~0.13 V/s at FULL.
Samples during MODE = 1 or < 100 ms after it are invalid. Existing
outputs are re-decided at the first valid sample (≤ 0.3 s after MODE
returns to 0). The loss window across back-to-back MODE episodes goes
to #6-5.

**Open cell while charging (v0.9b: corrected, §20.3 HU3).** The admission
sample is taken with CHG_INH asserted ≥ 400 ms, so Q_CELL is open and the
charger is off the CH10 node. A disconnected cell then decays through
750 k / 100 nF (τ 75 ms; the round-3 parallel-divider figure was wrong) and
reads ≤ 1.031 V with 1 µA Q_CELL leakage → NOT_READY. That is the independent availability
check. Q_CELL's body diode must point so that SUP cannot drive the cell
node (Gate 2b #6-5). While READY the check repeats every ≤ 10 s.

**Open 750 kΩ.** Caught by the range bound (a true cell > 1.975 V reads
> 2.63 V, INVALID) and the CH2 cross-check. The cross-check is taken
with Q_CELL closed and stays valid until an HU5 expiry (a)–(d), whether
Q_CELL then stays closed or opens (v0.9m CR-2 wording; the 600 s age
bound covers the leak with Q_CELL open). This replaces "release CHG_INH for one sample" (§18.5).

**Degraded admission: the round-3 paragraph is withdrawn (v0.9b).** The
lead's ruling stands: no new call is admitted while the screen is awake
in a degraded session (DU2, HU9, §20.3). Entering a degraded session
doesn't change READY.

**Precedence.** Hardware SHED and M18 dominate; firmware's 1 s CHG_INH
dwell is not claimed to beat an asynchronous SHED on an abrupt sag. The
84 mJ bulk-only pre-MODE UI draw is an **objective**, not demonstrated
over all transfer states (#6-3 / P-BUF5).

### 19.4 First second: I²t and sensitivity (finding 4)

- I²t of the first charge pulse is an **RC-step estimate**: I_pk 5.44 A,
  τ 3.28 ms, I²t = I_pk² τ / 2 = **0.0485 A²s** (round 2 printed
  0.0059, dividing out R). Not a clearing bound. FST T 0.25 A melting
  I²t typ 0.238 A²s.
- Bridge-drop sensitivity at the 33 VAC cold-start corner: 0.8 V
  15.836 VA, 0.65 V 15.930 VA, **0.5 V 16.024 VA** (over 16).
- The 15.84 / 16.65 VA and 3.176 / 4.996 VA results (fault values superseded by apply r3: 16.89 / 5.712 VA, H-VA-FAULT) are therefore
  **sensitivities**, not bounds. Device, source, phase and error
  envelope; shorter and repeated returns; in-scope faults one at a time;
  and FW-TX1 enforcement go to #6-1. No added inrush resistance is
  assumed approved.

### 19.5 P40 mechanical table (finding 5)

Interface contract §2, §6 and §7 now carry one operative P40 table from
mechanical concept v1.2 §9.1 at 5facc26:
- sensor centre (0, −46.05), sensor tab to y −50.3, button tab to
  y −48.3;
- F6 BT1 pocket and rib;
- F7 slot, can, leads and pocket;
- F8 heat rule (the competing y ≥ +36 is removed);
- F9 flex z range and the conditional copper pull-back.

The "P35 is the layout target" sentence is gone. Fit and access items
stay holds (#3-6); nothing is claimed as CAD-checked or built.

### 19.6 Hold handoff and acceptance (finding 6)

- The nine Accept-when clauses are now verbatim in **contract §12a** as
  well as §18.11, each with its own annotation for superseded limits.
- **P-BUF1** ends at degraded entry (CH13 ≤ V_RES 1.06 V), not at the
  1.02 V cut-off:
  - ≥ 310 s at 1.30 W (calc: +4 J at η 0.80 less ≤ 2.38 J held back,
    +1.6 J);
  - **≥ 258 s** at 1.232 W.
- **R9** now carries the R15 exception: CHG_INH is released while
  NOT_READY except while the screen is awake in a degraded session, and
  SHED / M18 inhibit regardless.
- **Charger / boost overlap:** 0.68 W is an **estimate** of the static
  overlap, not a thermal bound. Statically, the charger runs only above
  U95's lower edge (3.17 V) and the boost regulates at ≤ 3.106 V, which
  leaves 64 mV. Transitions, load steps and the TH2 forced-on case are
  not covered. Worst overlap and transitions are carried to #6-3 / #6-6;
  0 V recovery proof to #6-4.
- Headings and hashes refreshed (§18 header, §19 table, power README).

### 19.7 BOM changes (bom-v0.csv)

| Row | Change |
|---|---|
| 31b | U100 added (qty 3): BQ25173 /CE = ¬U95 ∨ UI_CHG_INH |
| P4 MISC9 | 100 kΩ PFB_OK pull-down; 100 kΩ U99 output pull-up |
| X1 | Q95 crowbar ahead of R_S, floating, own bridge, R_CB 0.5 Ω |
| X2 | MISC10 becomes the self-contained protection domain (sense, replica, comparator, aux LDO, Q_H, Zener, R_G, R_CB) |
| X3 (new) | D22–D25 4 × MBRS2H100T3G crowbar bridge [I_FSM to confirm] |
| X4 (new) | C91 C_VBR 1000 µF ≥ 6.3 V polymer, placeholder [unverified] |

`bom_totals.py` re-run on builder.mi (bom-v0.csv sha256 6b0e4e9e).
Option E per unit:

| Qty | Parts | Board / unit | All-in / unit |
|---|---|---|---|
| 1 | $465.12 | $885.41 | **$1,005.41** |
| 2 | $262.82 | $475.47 | **$595.47** |
| 10 | $228.54 (+attrition $239.97) | $289.11 | **$389.11** |
| 100 | $198.83 (+attrition $208.77) | $218.24 | **$298.24** |

At qty 2 that is +$4.91 per unit over v0.8 ($590.56). Q-B9 (Stefan)
stands.

### 19.8 Questions for the lead

**Ruled (#3 7641486846); see §19.9.**

1. **UI_CHG_INH** is a new hardware/firmware term (U100, pull-up = inhibited). Accept? The pin and GPIO are Gate 2b (H-L5b).
2. **FW-L5-RADIO** makes the radio rule part of the design: all radio-active time counts as ≤ 5 ms blocks, spaced ≥ 50 ms, ≤ 10 ms per 200 ms, no continuous RX. The open items are the Wi-Fi modem-sleep listen interval / DTIM and the HT-mixed PPDU length (~5.48 ms at the lowest rate). Both go to H-L5a.
3. **Latent protective-path fault.** With a latent fault plus a partial fault, F1 alone allows 2.37 W indefinitely. Should there be a periodic proof test (P-RS at production plus an in-service check), or a passive backstop such as a thermal fuse on R_S?
4. **Zero-store criterion.** V_BR ≥ 2.70 V and C_VBR ≥ 470 µF are new requirements.
5. **Crowbar power-up ordering and false fire on return.** These are H-RS items. A false fire costs only availability (F1).

### 19.9 Lead rulings on the §19.8 questions (v0.9a)

Rulings: #3 7641486846. Model: `round3.py` §6 and §7 (sha256 55279c99,
output 73230f8e, builder.mi, python:3.12-slim). Sections 1–5 of the
output are byte-identical to 079ce93.

**Q1. UI_CHG_INH** is accepted as a baseline term. Pin level stays H-L5b.

**Q2. FW-L5-RADIO and the HT-mixed PPDU / DTIM.** New Gate 2b hold
**H-L5c**. Accept when (lead, verbatim): "the modelled margin is re-proven
with the real worst PPDU and beacon/DTIM RX timing, with no shed at an
empty store."

Interim block rule: a radio-active block is ≤ 5 ms **or exactly one
PPDU of ≤ 6 ms**. At most 2 blocks and ≤ 12 ms per 200 ms, gap ≥ 50 ms,
no continuous RX or scan. (**Superseded by DU3, §20.2 / §21.2:** ≤ 10 ms
per 200 ms with at most one block > 5 ms; 2 × 6 ms is a stress-only
bound, never legal.)

Margin (round3 §6) at 17.5 VAC / 4 Ω, F1 5.2 Ω, zero store, UI_CHG_INH,
24 phases. Patterns are 1 × 6 ms and 2 × 6 ms at 50 and 95 ms gaps;
2 × 6 ms bounds any legal pair.

| Row (bounds cap) | Worst bus margin to shed | Min V_BR, C_VBR 1000 µF | Min V_BR, C_VBR 470 µF | Pass |
|---|---|---|---|---|
| Wi-Fi 299 mA (17 dBm) | +0.739 V | 3.132 V | 2.931 V | yes |
| 802.15.4 310 mA (17 dBm) | +0.688 V | 3.128 V | 2.917 V | yes |
| BLE 340 mA (16 dBm) | **+0.510 V** | 3.083 V | **2.815 V** (+0.115 V to 2.70 V) | yes |

The 6 ms interim costs 0.21 V of bus margin against the 5 ms rule
(BLE +0.723 → +0.510 V). No pattern sheds, so the stop rule is not
reached. Beacon/DTIM RX is not modelled and stays in H-L5c; under the
rule each beacon listen is a radio-active block like any other.

**Q3. Passive thermal backstop on R_S (TCO1).** Gate 2a decision:
- **Part.** A one-shot thermal link TCO1 in series with R_S.
- **Electrical position.** TCO1 sits between the crowbar node (R_S line
  side, after F1) and R_S. It carries the R_S current only and never
  the crowbar current.
- **Coupling.** The TCO1 body lies along the R_S body, in contact. One
  high-temperature sleeve (glass-fibre/silicone, ≥ 200 °C) holds both.
  The leads are not the coupling path.
- **Independence.** No electronics, supply or firmware are involved, so
  TCO1 does not depend on the crowbar.
- **When it opens.** R_S and the main bridge lose the line. That is a
  power loss, which is the Gate 1 safe state. The crowbar domain stays
  powered ahead of TCO1 and its replica decays, so the opening does not
  fire the crowbar.
- **MPN.** Stays under H-RS. Candidate families are listed in BOM X5
  [unverified].

**Bound** (round3 §7). The coupling terms are to be measured at P-RS (f) and
none is credited here:
- k_T is the TCO1 rise per W of R_S power.
- ρ is the R_S surface rise over the TCO1 rise.
- ρ_pl is the nearest-plastic rise over the TCO1 rise.

While TCO1 is closed, T_T < Tf, so:
- **T_S < T_a + ρ (Tf − T_a)**;
- **T_pl < T_a + ρ_pl (Tf − T_a)**.

These hold for every fault resistance, line voltage and time profile,
including the latent-crowbar double fault (F1 alone: 2.37 W
indefinitely). The ambient range is 5–45 °C local. No nuisance opening
requires 45 °C + k_T × 0.75 W ≤ Th, where 0.75 W is above the worst
non-fault-trip R_S power (0.659 W steady, 0.735 W single-event).

| Tf | Th [E: Tf − 25 K] | k_T max (no nuisance) | T_S bound, ρ = 1.0 / 1.1 / 1.2 / 1.3 | T_pl bound, ρ_pl = 0.6 / 0.8 / 1.0 |
|---|---|---|---|---|
| 98 °C | 73 °C | 37.3 K/W | 98 / 107 / 117 / 126 °C | 77 / 87 / 98 °C |
| 110 °C | 85 °C | 53.3 K/W | 110 / 121 / 131 / 142 °C | 84 / 97 / 110 °C |
| 121 °C | 96 °C | 68.0 K/W | 121 / 133 / 144 / 156 °C | 91 / 106 / 121 °C |
| 130 °C | 105 °C | 80.0 K/W | 130 / 142 / 155 / 168 °C | 96 / 113 / 130 °C |

**Selection rule:** take the lowest Tf class whose Th clears
45 °C + k_T,measured × 0.75 W. Then Tf, ρ and ρ_pl must keep T_S and
T_pl inside the qualified H-RS limits. The provisional choice is Tf 98 °C,
with 110 °C as the fallback if the measured k_T exceeds 37 K/W. If no
class meets both limits, the remedy is coupling (sleeve, contact),
reported to the lead, not a relaxed limit.

**Electrical duty:**
- Steady current ≤ 0.277 A rms; first second ≤ 1.0 A rms.
- Until F1 clears on a downstream short: ≤ 3.81 A rms.
- Required ratings: I_r ≥ 1 A AC, U_r ≥ 50 VAC.
- TCO1's fusing I²t must exceed the F1 clearing I²t, so F1 clears first.
- Contact resistance is mΩ-class, so the VA, LOWPK and L5 models are
  unchanged.

**Single faults:**

| Fault | Result |
|---|---|
| Any latent crowbar-path fault plus a partial fault | TCO1 bounds the temperatures |
| TCO1 open | Availability loss only |
| TCO1 welded | The crowbar still bounds body-filtered R_S power ≤ 1.4 W |
| Sleeve missing or TCO1 displaced | Coupling loss: an assembly-drawing inspection item |

Firmware proof tests are not part of the defence.

**Mechanical envelope (round 3; superseded by mechanical v1.3 O24, shifted +3.5 mm in x, §20.5 and contract F11):**
- **TCO1** lies alongside R_S on its −y side. Body allocation is
  ≤ Ø 4 × 13 mm [allocation, not a part dimension] at x +7 … +22,
  y +34 … +38, z 9.1 … 13.1. Its centre is 7 mm from the R_S axis.
- **Combined R_S + TCO1 + sleeve:** x +4 … +25 (body and sleeve),
  y +33.5 … +48.5, z 5.6 … 16.6. TCO1 lead pads are at about x +4 and
  x +25, y +36.
- **Clearance:** ≥ 3 mm air to plastic and to other parts is kept
  around the combined envelope. The top side reaches y +51.5, inside
  the y +51.8 edge.
- **Nearest-plastic thermocouple point:** the closest plastic surface
  to the sleeve. It is used for ρ_pl.

**Q4. Zero-store criterion** accepted: V_BR ≥ 2.70 V, C_VBR ≥ 470 µF.

**Q5. Crowbar power-up ordering and false fire on return** stay in H-RS.
Accept when (lead, verbatim): "no false fire across 17.5-33 VAC,
power-up and AC return including 1-1000 ms dropouts and bounce, at both
temperature extremes."

**BOM:** X5 TCO1 + sleeve, placeholder $0.50 / $0.35 (qty 10 / 100).
Option E per unit (bom-v0.csv sha256 e2acf39b):

| Qty | Parts | Board / unit | All-in / unit |
|---|---|---|---|
| 1 | $466.27 | $889.56 | **$1,009.56** |
| 2 | $263.40 | $477.54 | **$597.54** (+$2.07 over v0.9) |
| 10 | $229.04 | $289.94 | **$389.94** |
| 100 | $199.18 | $218.63 | **$298.63** |

## 20. Delta round 4 rework (v0.9b)

Fixes round-4 findings #1 (blocker), #2, #3 and #6 (#3 7641717597;
#4 and #5 are closed for Gate 2a) and folds in the contract changes from
mechanical concept v1.3 (`mech/g2a-concept` @ ed177e2, #4 7641782515).
**§20 supersedes §19 and §18 where they conflict.** Models run on
builder.mi in Docker (python:3.12-slim):

| File | What | sha256 (first 8) |
|---|---|---|
| `hardware/power/round4.py` | §1 O18 residual R_S feed during crowbar clearing (8,640 cases); §2 TCO1 window with lag and afterheat; §3 consolidated degraded-UI cases; §4 hold-up sensing; §5 output-safe path on an internal cutoff | cce4382f |
| `hardware/power/round4.out.md` | its output | 3767e521 |
| `hardware/power/round3.py` / `.out.md` | wording only: §2b column "R_S after trip" now says "residual: round4 1a" (was "0 (bypassed)"); "Simulated 1.0-2.2 s" (was "Measured"). Numbers unchanged | 7cbb4213 / 55ecce97 |
| `hardware/power/consistency.py` / `.out.md` | scripted register, key-value and stale-string check over the package (§20.4) | see §20.4 |

Everything in §20 is a **calculation**, not a measurement. [E] marks an
estimate. Typical datasheet currents and the tested radio patterns are
**sensitivities**; the real evidence is in H-L5a, H-L5c and P-QB4.

One firmware rule is added under the lead's round-3 pre-authorisation
(firmware radio rules may be part of the design): **FW-L5-WAKE radio
quiet** (DU5). Without it, a BLE 6 + 4 ms pattern during the wake charge
of C_VBR sheds at C_VBR ≥ 800 µF (round4 §3b). The lead may instead rule
a different remedy; nothing else needed a stop.

### 20.1 O18: residual R_S feed, envelope and TCO1 window (finding 1)

**Correction.** The fired crowbar shorts node N (after F1, ahead of
TCO1 and R_S) through R_CB 0.5 Ω and V0 = 2 × 0.95 + 1.6 = 3.5 V. R_S
stays in parallel with it, so it keeps a residual feed until F1 clears.
The round-3 statements "R_S carries 0 after the trip" (§19.1) and "R_S
carries no current after the fire" (P-FUSE) are withdrawn.

**Sweep (round4 §1).** 17.5–33 VAC × R_src 0.5 / 4.0 / 5.7 Ω × R_F1
0–5.2 Ω × V_FIRE 9 / 12 V × R_fault 0–32 Ω and open × R_S ±5 % × crowbar
full-wave, half-wave (one crowbar diode open) and no-fire (latent).
F1 clearing uses the IEC 60127-2 sheet-3 pre-arcing gates on the F1 rms
plus 10 ms arcing [E].

| Path | Result |
|---|---|
| Crowbar fired (full or half wave) | **Superseded by §21.1 (v0.9c):** grid figures withdrawn (full-wave min 4.52 In → 4.32 In; E_res 45.7 J → 49.5 J; the 5.97 W body-filtered figure is withdrawn; the band envelope governs). Half-wave min 3.55 In and peak 44.7 A stand |
| Latent crowbar (no fire), clearing | ≤ 4.07 W for ≤ 120 s (≤ 488 J) is the largest energy; ≥ 10 In ≤ 140 W for ≤ 0.31 s |
| Latent crowbar, no clearing guarantee (< 2.1 In) | **≤ 2.37 W indefinitely** (swept 2.31 W): TCO1 domain |

**Analytic envelope (any path).** Pointwise |i_RS| ≤ |i_F1|, so
P_RS ≤ R_S,max × I_F1,rms² and the F1 gate bounds the time:

| I_F1 band | P_RS bound | Time | Energy | Maker data |
|---|---|---|---|---|
| < 2.1 In | 2.37 W | indefinite | TCO1 | < 5 W rating |
| 2.1–2.75 In | 4.07 W | ≤ 120 s | ≤ 488 J | < 5 W rating |
| 2.75–4 In | 8.61 W | ≤ 10 s | ≤ 86 J | ≤ 10 × P for 5 s (doc 28909) |
| 4–10 In | 53.8 W | ≤ 3 s | ≤ 162 J | 162 J < 250 J, but 53.8 W is 7.6 % over the 50 W short-time figure: **latent double fault only**; with a healthy crowbar the replica trips in 0.26 s first |
| ≥ 10 In | ≤ 140 W | ≤ 0.31 s | ≤ 43 J | UL 1412 fusing (~45 W 3–22 s, 120 W 0.5–7 s); R_S opening is a safe state |

**SCR and crowbar-bridge stress (round4 §1b).** Peak 44.7 A, 7.44 A²s
per half-cycle at 33 VAC / 0.5 Ω, up to 37 half-cycles at ≥ 10 In (361
at the 3 s gate). The TS820 I_TSM 73 A and I²t 24.5 A²s are
non-repetitive, so the SCR and D22–D25 are **not claimed to survive** a
clearing event. Their failures stay inside the envelope: short = line
short ahead of R_S (fail-safe), open = the half-wave or no-fire rows.
Prospective F1 rms ≤ 31.0 A at 33 VAC / 0.5 Ω against the assumed 35 A
FST breaking capacity [verify, H-RS]. 0.238 A²s is the FST typical
**melting** I²t; total clearing I²t stays in H-RS.

**TCO1 window (round4 §2, three-node estimate [E], not credited).**
Core 0.4 J/K → 3 K/W → surface 1.8 J/K, θ_S 40 K/W; f = TCO1 rise / R_S
surface rise; τ_T 5–60 s; T_a 5 and 45 °C; pre-state normal 0.75 W or
the evolving fault; profiles A (< 2.1 In indefinite), B (4.07 W ≤ 120 s),
C (8.61 W ≤ 10 s), D (53.8 W ≤ 3 s), E (140 W ≤ 0.31 s), F (fired, worst
residual 15.2 W × 3.01 s); 900 s afterheat after opening or clearing.

| Tf | No-nuisance f (45 + k_T × 0.75 ≤ Th, Th = Tf − 25 K [E]) | k_T window | TCO-governed (A–C, F): required T_S / T_core limit | Energy-governed (D, E, latent only): T_S / T_core |
|---|---|---|---|---|
| 98 °C | 0.80, 0.90 | ≤ 37.3 K/W | **145 / 156 °C** | 165 / 275 °C |
| 110 °C | 0.80–0.95 | ≤ 53.3 K/W | 156 / 168 °C | 179 / 288 °C |

- **Safe-or-open, not must-open.** At 5 °C with f ≤ 0.90, TCO1 may stay
  closed in profile A: then T_T < Tf bounds the steady state, T_S
  ≈ 100 °C, T_core ≈ 107 °C [E], below the opening-branch peaks at
  45 °C. A minimum k_T is therefore not a requirement; the reviewer's
  39.2 K/W "must open" figure is replaced by this condition.
- **Lag and afterheat.** Worst TCO-governed T_S 145 °C occurs in B at
  τ_T 60 s (Tf 98 °C). Overshoot of T_TCO past Tf after opening is
  ≤ +17 K (D at 5 °C, latent only).
- **Required plastic rating.** Plastic sees only the surface and sleeve
  path (TP-PL1, TP-PL2) and the lead/board path (TP-PL3). Required
  material limit ≥ the measured TP-PL temperatures with TCO1 at Tf
  (estimate ≤ T_S 145 °C at the surface; the plastic is lower by ρ_pl).
  The enclosure material is not yet rated (FDM PETG/ASA, mechanical
  §10): **Q-E21 / mechanical §10.1**, a Gate 2b H-RS item.

**TCO1 safe operating window (every path, including a silently failed
crowbar).**

| Item | Requirement | Basis |
|---|---|---|
| Voltage | U_r ≥ 50 VAC; interrupts at ≤ 33 VAC rms (46.7 V pk) | supply range |
| Current at opening | A ≤ 0.53 A, B ≤ 0.69 A, C ≤ 1.0 A rms (latent crowbar plus partial fault); D ≤ 2.5 A rms (opens during the ≤ 3 s pulse, latent double fault); E and F open after the pulse or after F1 has cleared (0 A) | round4 §2b: I = √(P / R_S) |
| Rated current | **I_r ≥ 2.5 A AC** (raised from ≥ 1 A, §19.9) | D row |
| Short-time carry | ≤ 4.24 A rms for ≤ 0.31 s (≥ 10 In, R_S-limited: 33 / 7.79 Ω) | E row |
| I²t through TCO1 | **v0.9c: ≤ 57 A²s** over every path (round5 §2b; §21.1); the round-4 63 A²s / 5.9 A²s figures are superseded | round5 §1, §2b |
| Th | ≥ 45 °C + k_T × 0.75 W | no nuisance |
| Tf | ≤ 98 °C (+5 K), f ≥ 0.90, τ_T ≤ 10 s (v0.9d, §22.1; the 110 °C fallback is withdrawn); lowest class that meets Th | §19.9, §22.1 |
| Coordination | F1 clears first on any bolted downstream fault (TCO1 must not open electrically) | H-RS |

MPN, tolerances and let-through qualification stay in **H-RS**. No
P-FUSE or P-RS fault test runs before qualified stop limits exist.

**Output-safe path on an internal cutoff with terminal AC present
(round4 §5).** ACS and PFB sense the terminals ahead of F1, and the
firmware TS cross-check sees terminal AC, so none of them sees TCO1 or
F1 open. The only detector is **PF on V_BUS** (13.10–13.91 V).
- The round-3 truth-table row "AC present, PF low only: timer not
  started" is **withdrawn**. Gate 2a rule, no added part: **HOLD_TRIP
  charge = MODE = ¬RUN_ON_AC = ¬(AC_OK ∧ PF_OK ∧ PFB_OK)**. It is a
  superset of AC_FAIL ∨ ¬PFB_OK under either reading of AC_FAIL
  (power-architecture §5 table: AC_FAIL = DEAD ∨ LOWPK ∨ PF).
- Until PF the device runs normally on the decaying bus. After PF: Y1
  opens ≤ 10 µs (EN_Y), MODE = 1, firmware T_C_LOST all-off at 1.0 s and
  HOLD_TRIP clears ARM at 1.30–1.60 s; V_DRV drops and every TPSI3050
  output opens with no MCU.
- Time from the opening to outputs de-energised (hardware bound) is
  **≤ 1.87 s at 17.5 VAC and ≤ 3.06 s at 33 VAC** with 0.25 W draw [E]
  (C_bulk +20 %). The extra time is the bus decay to PF, during which
  the device is supervised.
- The crowbar does not fire (the replica decays). The external
  low-limit thermostat is unaffected.

### 20.2 Degraded-UI spec (finding 2)

One table, identical in contract §11b; P-QB4 tests each row by ID.

| ID | Case | Rule (operative) | Modelled (round4 §3; sensitivities) | P-QB4 pass |
|---|---|---|---|---|
| DU1 | Session | Screen awake and CH13 V_STORE ≤ V_RES 1.06 V (measured): entered by a crossing from above while awake, or at wake with the store already below V_RES (DU5, DU7); ends when the screen sleeps; one level per session. Backlight fixed at 45 cd/m² (11.8 mA, `BL_DEG_MA`); no blanking on urgent TX; alerts and HA reports are never deferred | — | 45 cd/m² steady (≥ 1 s average); no blank: the 1 ms moving average never below 90 % of steady |
| DU2 | Charging and admission | CHG_INH and UI_CHG_INH held for the whole session; no new call is admitted during the session; existing calls follow HU4–HU8; Q-W8 extends by the awake time | — | both inhibits held; no new call admitted |
| DU3 | Radio window (FW-L5-RADIO; the one traffic rule for contract, firmware and P-QB4) | In every sliding 200 ms window: ≤ 10 ms radio-active in total, ≤ 2 blocks, block starts ≥ 50 ms apart; each block ≤ 5 ms, except that **at most one block per window may be longer than 5 ms, and that block is a single PPDU ≤ 6 ms** (interim, H-L5c). TX, RX, scan and beacon listen all count. No BLE or 802.15.4 RX or scan overlapping an urgent TX burst. **Legal set (exhaustive for P-QB4): 1 × 5, 2 × 5, 1 × 6, 6 + 4, 4 + 6 ms, at 50 ms and 95 ms start spacing. 2 × 6 ms is never legal**; it is a stress-only bound and is never run as a legal P-QB4 case. FW-TX1 unchanged | worst legal at the DU1 entry state (round4 §3: store at V_RES, BLE 4 + 6, 1.232 W, 470 µF): bus margin +0.536 V, V_BR ≥ 2.808 V; stress 2 × 6 +0.510 V, 2.796 V. Store empty, branch at line value (round5 §3c, a different case): worst legal +0.915 V, V_BR ≥ 2.929 V; stress 2 × 6 +0.895 V | no LL_SHED with each legal pattern on each radio, RX included; V_BR ≥ 2.70 V |
| DU4 | Urgent-TX caps | Wi-Fi 17 dBm HT20 only, 802.11b off; 802.15.4 17 dBm; BLE 16 dBm; fallback 16 dBm on all radios if the IDF APIs are missing (H-L5a) | rows 299 / 310 / 340 mA (S31 v0.6 Table 5-5, typical) | measured peak ≤ 299 / 310 / 340 mA at the caps |
| DU5 | Wake with an empty store and V_BR = 0 (FW-L5-WAKE) | U90 enabled at wake. **Ready input: VBR_OK** (U95 TLV7011 output, V_BR ≥ 3.22 V rising / 3.17 V falling, through 1 kΩ to 74HC165 byte 1 bit 6; §11a). **Valid sample (v0.9d):** a VBR_OK value counts only if it comes from a completed 10 ms 165 poll taken ≤ 20 ms ago, with no read error, since the current branch enable; a stale sample (none valid in the last 20 ms), a missing or invalid read counts as **not ready** for backlight admission; an MCU reset restarts the wake from the next branch enable and no VBR_OK value survives it (stuck-chain detection by fixed reference bits: H-L5b). With CH13 below BUF_LOW (1.10 V) there are **three cases (v0.9e; lead #3 7644865675)**, t from branch enable. (1) **Normal:** BL_EN and all radio activity start at the first 10 ms 165 poll at or after 100 ms that reads a valid VBR_OK = 1 within [100, 110] ms, so **service ≥ 100 ms and ≤ 110 ms**. (2) **Late-ready** (first valid VBR_OK = 1 in (110, 150] ms): a **radio-release timer at 110 ms**, independent of the 165 read, releases radio (urgent TX included) under DU3 regardless of readiness, **never later than the 150 ms cap**; BL_EN rises only at the first poll with a fresh valid VBR_OK = 1 (≤ 20 ms old), e.g. ready at 120 ms → BL_EN ≤ 130 ms; no UI_BR_NOT_READY. (3) **Timeout 150 ms:** no valid VBR_OK = 1 by 150 ms; radio has already been released by the timer, so a stale, missing or invalid VBR_OK never defers urgent radio beyond 150 ms; BL_EN stays low until a fresh valid VBR_OK = 1 is read, and UI_BR_NOT_READY is reported to HA (self-clearing when VBR_OK = 1). **Urgent-radio deferral ≤ 110 ms (timer), ≤ 150 ms cap** (lead-approved extension, #3 7644523076 and 7644865675; the 100 ms deadline of #3 7642678566 is superseded for this row). With the store at or above BUF_LOW the 100 ms quiet window alone applies | round5 §3a/§3b: VBR_OK ≤ 27.7 ms (1200 µF); service 100 ms; worst bus margin +0.893 V, V_BR ≥ 2.929 V after BL_EN; timeout path no shed (+0.893 V); round7 §2: the late-ready BL_EN state is the timeout-path state (V_BR ≥ 3.22 V, DU3 traffic), +0.893 V. The round-4 "BLE 6 + 4 at C_VBR ≥ 800 µF sheds without the quiet window" claim is withdrawn (no-quiet +0.247 V, no shed) | no shed; no blank after BL_EN; V_BR ≥ 2.70 V after BL_EN; service delay ≥ 100 ms and ≤ 110 ms; late-ready (VBR_OK valid first at 120 ms): radio at the 110 ms timer (≤ 150 ms cap), BL_EN ≤ 130 ms on a fresh valid sample, no UI_BR_NOT_READY; VBR_OK forced low, stale or invalid: radio by the 110 ms timer (≤ 150 ms cap), BL_EN only after a valid VBR_OK = 1 sample ≤ 20 ms old, UI_BR_NOT_READY raised and cleared on release |
| DU6 | Reserve | ≥ 0.779 J above the 1.02 V cut-off, held back only after a DU1 crossing (17 clean-recovery sheds at the 373 ms CR-1 re-arm bound, 7 worst-case sheds at the DU8 T_BL_MAX deadline (≤ 816 ms, 0.0986 J; one MCU hang at 0.2223 J plus 5 sheds); 22 at the replaced 293 ms). A session that starts with the store already below V_RES has no reserve; DU7 governs | round3 §1 | V_STORE > 1.02 V through 10 forced sheds |
| DU7 | Zero store | No shed and V_BR ≥ 2.70 V (TPS61169 V_IN min [verify]) with the store at 0 V; C_VBR ≥ 470 µF effective (1000 µF design, 800 µF at −20 %) | DU3 and DU5 rows at 470 and 800 µF | no LL_SHED from store 0 V |
| DU8 | Re-arm at minimum C (FW-L5-REARM) | **CR-1 (v0.8m):** SHED cleared by a BL_EN low pulse ≤ 20 µs once the CH1 V_bus reading (every FW-VBUS-BURST sample) has stayed above **CC_V_BUS_REARM = 16.90 V** continuously for 100 ms (any sample at or below restarts the 100 ms), within 150 ms; LL_SHED (74HC165 byte 1 bit 3) is read at the next poll and, if still 1 (a sag between bursts left LL_OK low; PRE̅ wins), the 100 ms qualification restarts (a **retry**, which extends the same shed and is not a new shed). The CH1 condition implies LL_OK = 1 at every sampled instant across all tolerances (true V_bus ≥ U78 rising-threshold max + 38.9 mV; shared REF3125; cr1.out). **Clean recovery** (read-back SHED = 0 at the first attempt): ≤ 373 ms per shed (LL_OK low ≤ 43 ms [E] + first CH1 burst ≤ 80 ms + 100 + 150; the LL_OK-based 293 ms is replaced). **Retries:** while SHED = 1 the store carries the LED at any V_bus, so each retry (≤ 10 + 80 + 100 + 150 = 340 ms, 0.0411 J) draws reserve; **N_R = 1** retry with the backlight on, so a shed with its retry is ≤ 713 ms and 0.0861 J (inside the 1 s sizing basis). If the read-back after the retry still shows SHED = 1 (persistent shed): BL_EN low (boost off, no store load), UI_SHED_PERSIST to HA, the screen sleeps (session ends); attempts continue at most once per 1 s as a ≤ 20 µs BL_EN high pulse plus read-back, and BL_EN is raised only after a read-back of SHED = 0. **Fail-dark status (v0.8m-r3):** every valid 165 status poll re-arms a **poll watchdog** (hardware timer, IRAM ISR) for 15 ms (Q-FW-54); a missed, invalid or stale status read (no valid poll for > 15 ms) drives BL_EN low from the ISR with no pulse, SHED is treated as possibly set, and BL_EN rises again only through this re-arm path (CH1 qualification, pulse, valid fresh read-back of SHED = 0). **Backlight-on deadline (v0.8m-r2):** **T_BL_MAX = 800 ms** from shed detection (the first valid fresh poll reading LL_SHED = 1), not extended by qualification restarts (a CH1 reading that keeps dipping to or below 16.90 V) or by the retry; at the deadline BL_EN goes low (persistent path) unless the latest read-back is valid, fresh (≤ 15 ms old, after the last pulse) and shows SHED = 0; a pending, missing or stale read-back counts as SHED = 1. **SHED is never declared clear without a valid fresh read-back.** Whichever comes first ends the backlight-on shed: the failed retry, a missed poll or the deadline. Worst store load per shed ≤ 816 ms (detection or dark ≤ 15 ms poll-watchdog bound + 800 + BL_EN-low action ≤ 1 ms [E]), 0.0986 J, inside the 1 s sizing basis; clean and one-retry recovery finish before it (87 ms margin). MCU fault (interrupts blocked or CPU halted): the TPS3430 WDO (≤ 1.84 s after the last kick) forces BL_EN_out low in hardware, ≤ 0.2223 J once per session (the reset ends it); cr1.out. The read-back is never skipped; EN gap (boost and LED CTRL both low) ≤ 1 ms | 470 µF: 71 mV droop, V_BR ≥ 2.798 V; max gap 2.39 ms (4.07 ms at 800 µF); 3 ms fails at 470 µF | V_BR ≥ 2.70 V; no blank through 10 forced sheds |
| DU9 | After a shed (FW-L5-REP) | One 5 ms block per 400 ms **for the rest of the session** (re-arm restores the backlight, not the DU3 window) | round5 §3c: +1.255 V, V_BR ≥ 2.999 V | no second shed |
| DU10 | Set point | 1.30 W, contingency 1.232 W (L1-C); every DU row is modelled at both | both pass | run at the set point in use |

### 20.3 Hold-up state and transition table (finding 3)

One table, identical in contract §11c. It preserves the lead's rulings
(#3 7640543824 item 3: inhibit while awake in a degraded session, no new
call admitted; CHG_INH precedence) and replaces the §19.3 "Degraded
admission" paragraph, which is withdrawn. States: NOT_READY, READY;
degraded-awake is an overlay.

| ID | Event or state | Rule (operative) | Basis |
|---|---|---|---|
| HU1 | Boot / reset | NOT_READY; CHG_INH inhibited by its pull-up until firmware; no output before READY and ARM | §19.3 |
| HU2 | Sample validity (FW-CELL-VALID) | A CH10 sample is valid only after MODE = 0 for ≥ 100 ms; samples during MODE = 1 or < 100 ms after it are MODE-invalid | round3 §3 |
| HU3 | Admission sample, new call (FW-CELL-ADMIT) | CHG_INH asserted (Q_CELL open) ≥ 400 ms, then CH10; READY at ≥ 2.420 V measured on 3 admission samples, plus a valid HU5 cross-check. An open cell reads ≤ 1.04 V (τ 75 ms via 750 k; 1 µA Q_CELL leakage [verify] + 20 mV) → NOT_READY | round4 §4 |
| HU4 | Running sample, existing calls | Running budget 46 mV; below 2.338 V measured → NOT_READY and existing outputs open (true floor 2.292 V) | §19.3 |
| HU5 | Cross-check (open 750 k) | **Acquisition:** Q_CELL closed (CHG_INH released and LL_SHED = 0), MODE = 0 for ≥ 100 ms, then CH10 and CH2 in one scan (≤ 1 ms apart); pass if \|Δ\| ≤ 60 mV; one retry within ≤ 1 s. **Validity (CR-2, v0.8m):** a passed cross-check is taken with Q_CELL closed and stays valid from acquisition, whether Q_CELL then stays closed or opens, until the first expiry case (a)–(d) below; nothing else expires it (with Q_CELL open the pair drifts ≤ 4 mV in 600 s, bounded by (b)). **Expiry (each case):** (a) start of any MODE = 1 episode; (b) 600 s after acquisition; (c) a failed refresh (\|Δ\| > 60 mV after the retry, a scan error, or either channel range-INVALID); (d) reset. Expiry starts the HU13 deadline | round4 §4; round5 §4 |
| HU6 | Invalid or stale samples | MODE-invalid: existing calls keep their state and are re-decided at the first valid sample (≤ 0.3 s after MODE returns to 0). Range-INVALID (outside 0–2.63 V) or no valid sample for > 10 s with MODE = 0 → NOT_READY and existing outputs open (a failed cross-check is HU13 case (d)) | round4 §4 |
| HU7 | Repeated MODE = 1 (FW-CELL-MODE) | A second MODE = 1 episode that starts before a valid sample opens existing outputs at its start. Hardware: HOLD_TRIP charge = MODE accumulates across episodes and clears ARM at 1.30–1.60 s. Unobserved drain ≤ one hold-up episode (≤ 217 mV) | round4 §4, §5 |
| HU8 | Cross-check refresh after MODE = 1 | Refresh (HU5 acquisition) within 10 s after MODE returns to 0. Any reason it cannot refresh or the refresh fails (CHG_INH held for degraded-awake or low-line, failed check, scan error) is handled by HU13 | round4 §4; round5 §4 |
| HU9 | Degraded-awake overlay | CHG_INH and UI_CHG_INH held; no new call admitted (DU2); existing calls under HU4–HU8 | lead #3 7640543824 (3) |
| HU10 | READY recheck | HU3 availability sample every ≤ 10 s while READY | §19.3 |
| HU11 | Low-line CHG_INH | Enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s; released while NOT_READY except in degraded-awake; hardware SHED and M18 dominate | §18.5 |
| HU12 | PFB_OK status read (FW-PFB-READ; lead #5 Q-FW-49) | PFB_OK is MCU-readable on a GPIO through U101 (SN74LVC1G17, 1 kΩ series; §11a; pin H-PFBIO) and is a second loss source beside the AC cross-check. PFB_OK = 0 confirms a loss (LOST path, Q-FW-45). **One clock (v0.9d; lead #3 7644523076, Q-FW-51).** The 55 ms and 63 ms figures are qualification windows, not separate timers: at loss PFB_OK falls ≤ 63 ms after the last qualifying peak (LOWPK ≤ 22.08 ms); at return PFB_OK rises at the first qualifying peak. **AC return** = the first CH0 sample with V_AC_pk > 10.31 V after a loss. The comparison is suspended from AC return until AC_OK has re-qualified **or 1666 ms (the PFB bound) have passed, whichever is first**, so an AC_OK that never re-qualifies suspends it for at most 1666 ms. **v0.9c (Q-FW-52): the V_AC_pk comparison uses the no-compare dead band 7.84–10.31 V** (PFB band 8.37–9.78 V ± E_VAC 0.53 V, §11a): **qualification runs continuously on CH0, including during the suspension** (v0.9e): V_AC_pk > 10.31 V for ≥ 55 ms expects PFB_OK = 1 and V_AC_pk < 7.84 V for ≥ 63 ms expects PFB_OK = 0 (each expectation forms only after its window and is recognised at the next poll, so the hardware skew is inside it); no expectation and no comparison inside the band. **Mismatch dwell:** starts at the first poll at which the comparison is enabled, an expectation exists and PFB_OK disagrees with it; it resets on any agreeing poll or when the expectation lapses; disagreement for > 100 ms is a sensing-inconsistency fault (outputs safe, installer-visible); on the poll grid the fault is raised at the first poll with elapsed > 100 ms, i.e. 110 ms after the dwell start. **Poll period 10 ms** (PFB_OK GPIO read and V_AC_pk evaluation; firmware assumption, round7 §2). **Missed poll (v0.9i, Q-FW-54; lead #5 7649566775):** any gap > 15 ms (1.5 × the poll period) between consecutive polls counts as a missed poll and restarts the disagreement dwell (the new dwell starts at the next enabled disagreeing poll); the fault deadlines below assume no missed poll, and the worst resume under flash and radio load is a bench release blocker (H-FW-HU12T). **Fault deadline = t_ref + qualification allowance + 100 ms + one poll (10 ms)** (lead #3 7644865675); allowance = **max(one poll (10 ms) for grid alignment, window + one poll if the expectation is not yet formed)**: 65 ms at return, 73 ms at loss, never less than one poll (v0.9f, round8 §2; the zero allowance is withdrawn). **Off-grid resume (v0.9f):** the 1666 ms cap does not fall on the poll grid, so the comparison is first evaluated at the **first enabled poll at or after AC return + 1666 ms** (wait < 10 ms). Return, AC_OK never re-qualifying: t_ref = AC return + 1666 ms → **fault ≤ 1841 ms after AC return**; with the mismatch expectation already formed before the resume (prequalified) the fault is ≤ 1666 + 10 + 110 = **1786 ms** after AC return (AC return at poll-grid offsets 0 and 6 ms → 1780 / 1784 ms); return, AC_OK re-qualifying at t_q < 1666 ms: t_ref = t_q → ≤ t_q + 175 ms; loss (comparison not suspended): t_ref = first poll with V_AC_pk < 7.84 V → **≤ t_ref + 183 ms**. This catches Q stuck high at the next real loss and Q stuck low above the band. Read only: RUN_ON_AC and HOLD_TRIP = MODE stay in hardware and do not depend on the read; a GPIO pull or misdrive cannot reach the PFB_OK node | lead #5 7642559615; lead #3 7644523076, 7644865675; §17.3; round7 §2; round8 §2 |
| HU13 | Cross-check deadline (FW-CELL-XC) | **Origin = the first HU5 expiry since the last valid cross-check**; later MODE = 1 episodes, retries and repeated expiries do not move it. If no valid cross-check by **origin + 10 s**: existing outputs open, NOT_READY, cause per HU14. Cases: (a) MODE = 1 expiry, refresh passes within 10 s → no action; (b) repeated MODE = 1 episodes inside the 10 s → origin unchanged, outputs open at origin + 10 s unless a refresh passes (HOLD_TRIP = MODE still clears ARM in hardware at 1.30–1.60 s accumulated, HU7); (c) 600 s age expiry → refresh within 10 s, else as (b); (d) failed refresh (\|Δ\| > 60 mV after the retry) → outputs open at once, XC_FAIL; (e) a charge inhibit blocks the refresh, either CHG_INH held (degraded-awake or HU11 low-line) or hardware LL_SHED = 1 (Q_CELL inhibit = (CHG_INH ∨ SHED), parts §14.2; CR-2) → outputs open at origin + 10 s, XC_BLOCKED_INH; (f) reset → NOT_READY (HU1), RESET | round5 §4 |
| HU14 | Fault cause and automatic recovery (FW-CELL-REC; lead #3 7642678566 (2)) | When HU13 opens outputs, the cause **XC_EXPIRED** (cases b, c), **XC_FAIL** (d), **XC_BLOCKED_INH** (e) or **RESET** (f) is reported to HA as an installer-visible fault. **Recovery is automatic:** XC_BLOCKED_INH retries when the block clears (HU11 release, the degraded session ends, or SHED cleared by the DU8 re-arm); XC_EXPIRED and XC_FAIL retry every ≤ 10 s with MODE = 0; RESET starts at boot. Each retry is HU5 acquisition then HU3 admission (CHG_INH ≥ 400 ms + 3 samples; ≤ 2.3 s to READY). The fault clears in HA on READY. Outputs return only as new calls through READY and ARM, never during a degraded session (DU2) | round5 §4 |

P-VCELL2 passes the open cell on a reading ≤ 1.10 V (bounded not-ready),
not 0 V. The 84 mJ pre-MODE UI draw stays an unverified objective (#6-3).

### 20.4 Registers and consistency (finding 6)

- Contract §12a is the canonical register. §18.11 is now a
  byte-identical copy of its two tables (Accept-when column verbatim,
  annotations in their own column).
- Fixed: H-L5a (block rule now points at DU3/DU5 and the interim 6 ms),
  H-RS and H-L5b reconciled; P-BUF1 ≥ 310 s at 1.30 W and ≥ 258 s at
  1.232 W (265 s withdrawn); R8 "0.68 W bound" → estimate; R10 no longer
  claims no BT1 debit; R15 zero-store V_BR ≥ 2.70 V and no shed
  (3.16 V withdrawn); τ 75 ms and 400 ms dwell; "Simulated" for model
  results; the §19.1 "R_S carries 0" and 25.8 A peak (now 44.7 A).
- `hardware/power/consistency.py` checks, over the contract, the power
  and bench deltas, energy-buffer and parts-selection §18.11/§19/§20:
  register rows equal by key in both registers; DU and HU tables equal
  in both documents and every DU/HU ID cited in P-QB4 / P-VCELL2; the
  operative key values present; and a list of stale strings absent. Its
  output is committed as `consistency.out.md`.
- Run on builder.mi (`python:3.12-slim`) over the committed docs:
  **32 PASS, 0 FAIL** (exit 0). Negative controls, run on a scratch copy
  and not committed: a planted live row carrying the withdrawn `265 s`
  in the bench delta fails check 5, and a one-cell change to the §18.11
  H-RS row fails checks 1a and 1b. The check also covers bom-v0.csv
  (stale round-3 ratings) and the PFB_OK additions (HU12, H-PFBIO, U101).
  A PASS means the strings agree; it is not an engineering review.

### 20.5 Mechanical concept v1.3 (contract changes accepted)

All accepted; no defect found.

| Item | Contract change | Electronics check |
|---|---|---|
| O24 | R_S body x +9.5 … +26.5 (pads ≈ +5.5 / +30.5); TCO1 x +10.5 … +25.5 (pads ≈ +7.5 / +28.5); envelope x +7.5 … +28.5, y +33.5 … +48.5, z 5.6 … 16.6; 2.0 mm plate pocket x +6 … +30, y +37 … +49 | LMR38020 (front x +13 … +28) now sits more fully behind R_S (overlap x 13 … 26.5): +2–3 K [E], T_J ≤ 75 °C at the 1.4 W bound [E]. C_bulk body restricted to y +20.5 … +30.5 (3 mm from the envelope at y 33.5, 2 mm clear of the EDLC lead pads at y ≈ +17); TH2 logs the C_bulk case (v0.9f, §24.2: under fallback (C) the group moves −0.5 mm in y and C_bulk to y +20.0 … +30.0; the y coordinates in this row are superseded) |
| O24 placement | Crowbar group (Q95 DPAK, D22–D25 SMB, R_CB, protection domain) on the front under the panel, x −12 … +9, y +32 … +41, ≤ 3.85 mm; short wide traces F1 → TCO1 line-side pad (+7.5, +36); Kelvin sense to the R_S pads | F8: x ≤ +9; clear of J3/J4 at (0, +23 ± 3) and of J4 at y ≤ +31 if it sits on the +x side; outside the x ±13, y +42 … +48 front keep-out |
| O24 placement | Main bridge on the back, x +32 … +40, y +38 … +48 | ≥ 3 mm from the envelope (x +28.5); clear of the upper-right boss Ø8 at (+44.3, +36) |
| BT1 | F6: z 5.1 … 17.6 | already in §7 |
| B17 | PIR tab 12 wide, x +24 … +36, down to y −50.3; PIR centre (+30, −46.05) (history: superseded in v0.9k, then by CR-3 in v0.9n: radar tab, A121 centre (+31, −45.1), §31) | closes the board side of Q-M7 |
| O27 | §6 R_S coordinates fixed; §8/§12 Q-M5: 18.1 mm nominal / 17.5 mm worst (3D), closed on paper | — |
| TP-PL | P-RS (f) logs TP-PL1 (+18, +52.3, z 11.1) top wall inner face, 3.8 mm air; TP-PL2 (+18, +43, z 1.0) pocket floor, 4.6 nominal / 3.2 worst; TP-PL3 (+12, +30, z 11) J2 housing, 3.5 mm, against the J2 maker's rating; TP-PL4 (+18, +54.5, z 11) outer face (touch). ρ_pl = max(PL1, PL2). The test body is printed in the candidate material at the as-designed geometry | — |
| O26 | Panel back logged near (+20, +39) at TH2 and P-RS (f). NHD-4.0-480480AF-ASXP-CTP operating −20 … +70 °C, storage −30 … +80 °C (datasheet rev "-", 09/03/2025, sha256 38c84e32, accessed 2026-12-12) | Limit ≤ 70 °C at the panel back in normal and in-scope states at 45 °C local; fault states are recorded against 80 °C as a functional-damage (availability) criterion |

Mechanical notes carried as Gate 2b items: EDLC cradle ribs only at
x +39.5 … +47, z ≤ 21; the optional terminal-board trim (y ≤ +30 for
x ≥ 4.5) is not needed.

### 20.6 BOM

- **Added: U101 SN74LVC1G17DBVR** (PFB_OK MCU buffer, §20.9; same part,
  stock and Nexperia alternate as U38) and a 1 kΩ series resistor (in
  MISC9). +$0.17 at qty 10 [LCSC reference price, TO CONFIRM].
- **Ratings text brought to round4** (these rows still quoted round 3):
  X1 TS820 and X3 MBRS2H100 crowbar peak ≤ 44.7 A, prospective ≤ 31.0 A
  rms for ≤ 0.31 s at 33 VAC (was 25.8 A / 16.2 A rms); X5 TCO1
  I_r ≥ 2.5 A AC, short-time 4.24 A ≤ 0.31 s, I²t ≤ 63 A²s latent (v0.9c: ≤ 57 A²s, §21.1)
  (was I_r ≥ 1 A, 3.81 A). The TS820 single-cycle I_TSM 73 A covers the
  44.7 A peak; the repeated-cycle surge over 0.31 s and MBRS2H100 I_FSM
  stay under H-RS [unverified]. Placeholder prices unchanged.
- `bom_totals.py` re-run on builder.mi, option E (bom-v0.csv sha256
  986f024c; model, not a quote):

| Qty | Parts | Board / unit | All-in / unit |
|---|---|---|---|
| 1 | $466.67 | $892.95 | **$1,012.95** (+$3.39 over v0.9a) |
| 2 | $263.59 | $479.24 | **$599.24** |
| 10 | $229.21 | $290.41 | **$390.41** |
| 100 | $199.27 | $218.76 | **$298.76** |

  The qty-1 rise is U101 at the qty-1 line price plus its placement fee.

### 20.7 Unverified, carried

TCO1 MPN, Tf/Th; FST breaking capacity and total clearing I²t;
MBRS2H100 I_FSM; TPS61169 V_IN min 2.70 V; C91 MPN; DMG2305UX I_DSS
1 µA; AC05 surface temperature (not in doc 28909); enclosure material
rating (Q-E21).

### 20.8 Questions for the lead

1. **FW-L5-WAKE radio quiet (DU5).** Added under the round-3
   pre-authorisation. It delays radio activity, including urgent TX, by
   ≤ 100 ms after a wake from an empty store. Reversible. The
   failure is at the high end of C_VBR (≥ 800 µF), so a capacitance
   ceiling is not a practical alternative; a lower BLE cap during the
   wake charge would be. Confirm.
2. **HU8 availability cost.** If CHG_INH must stay held after a MODE = 1
   episode (degraded-awake or low-line CHG_INH) and the cross-check
   can't refresh within 10 s, existing outputs open at 10 s and return
   only as new calls. Safe direction; it costs availability on a weak
   line. Confirm, or rule a longer refresh window with a bound.
3. **HOLD_TRIP charge = MODE.** A Gate 2a logic change with no added
   part (diode-OR input moves from AC_FAIL to MODE). Confirm it is in
   scope for 2a rather than a 2b hold.
4. **Q-E21 required material rating.** With TCO1 Tf 98 °C the required
   T_S limit is ≤ 145 °C [E]; the enclosure material must be rated at the
   measured TP-PL1/PL2 temperatures (ρ_pl < 1). Mechanical §10.1 owns the
   material; H-RS holds it.
5. **33 VAC, 0.25 W [E] internal-cutoff bound 3.06 s** (round4 §5). The
   device is supervised throughout; the bound is longer than the 1.666 s
   hold-up bound only by the pre-PF bus decay. Accept as stated, or ask
   for a V_BUS-slope detector (Gate 2b).
6. **H-PFBIO pin source.** Accept RECOVERY_BTN → 165 bit 5 to free GPIO57
   for PFB_OK (§20.9), or name another non-safety line to move.

### 20.9 PFB_OK as an MCU status input (lead #5 7642559615, Q-FW-49)

Ruling: expose PFB_OK as a HAL status bit, keep the AC cross-check as a
second source; disagreement is a sensing-inconsistency fault; the pin is
a Gate 2b hold. Electronics side:

- **Path:** U98 Q (PFB_OK node, 10 kΩ 1 % pull-down since v0.9c, §21.5) → **U101 SN74LVC1G17**
  (V_SYS, Schmitt, non-inverting) → 1 kΩ → S31 GPIO (input). Contract
  §11a lists it; §11c **HU12** gives the firmware rule.
- **Why a buffer, not a direct GPIO tap.** The PFB_OK node is the
  RUN_ON_AC AND3 input and its fail-safe default rests on the PFB_OK
  pull-down (U98 Q is high-Z unpowered, §19.3; 10 kΩ since v0.9c). A GPIO with an internal
  pull-up enabled at reset or by mistake would form a divider with that
  pull-down; with a ≈ 45 kΩ pull-up [S31 value unverified] the node sits
  near 2.3 V, i.e. "present" at the AND3 with the one-shot unpowered. A
  GPIO driven as an output would override Q outright. The buffer input
  (superseded, v0.9c §21.5: the datasheet limits are I_I ± 5 µA and I_off ± 10 µA (SCES351Y §5.5), not ± 1 µA, and V_T− 0.89 V is not the AND3 limit; the summed margins against V_IL 0.8 V are in contract §11a PFB_OK) moves the node by ≤ 0.1 V, below V_T− 0.89 V,
  and nothing on the MCU side can reach the node. The 1 kΩ limits
  contention to ≤ 3.3 mA if the GPIO is ever driven.
- **Truth table (§19.3) unchanged.** The read adds detection, not
  authority: the "Q stuck high" row, latent before, is now caught at the
  next real loss as a PFB_OK / cross-check disagreement (HU12).
- **Skew bounds for the comparison (hardware):** loss, PFB_OK falls ≤ 63 ms
  after the last qualifying peak while LOWPK acts ≤ 22.08 ms; return,
  PFB_OK rises at the first qualifying peak, before AC_OK re-qualifies.
  HU12 suspends the comparison over the return and allows > 100 ms
  otherwise. hw-firmware owns the exact dwell.
- **Pin (H-PFBIO).** §14.7 has 0 spare GPIO. Proposal: RECOVERY_BTN
  (GPIO57, a polled, non-safety input) moves to 165 byte 1 bit 5 and
  PFB_OK takes GPIO57. Fallback: PFB_OK on 165 bit 5 (polled over SPI, no
  GPIO), only if the lead accepts that; it would not be a GPIO as ruled.
- **Bench:** P-PFB (f) checks the read against TP_PFBQ in every P-PFB state
  and shows that a GPIO forced high, low or pulled up does not change
  RUN_ON_AC.
- **Cost:** U101 +$0.17 parts at qty 10; all-in $390.41 at qty 10 (§20.6).

## 21. Delta round 5 rework (v0.9c)

Reviewer #3 7642711813 (five findings), lead rulings 7642678566, mech
v1.4 (#4 7642794816) and firmware #5 (Q-FW-50 CH1, Q-FW-52 V_AC). Models:
`hardware/power/round5.py` → `round5.out.md` (builder.mi, Docker
python:3.12-slim). Calculations, not measurements. Contract §11, §11a,
§11b, §11c and §12a are operative; §20.2, §20.3 and §18.11 are
byte-identical copies, checked by `consistency.py`.

### 21.1 O18 envelope (finding 1)

- **Method.** No grid as the bound. Analytic band bound per F1 band
  (P_RS ≤ (I_F1 at the band top)² × R_S,max, capped at V²/R_S,min), then
  checked by a continuous optimiser: 7980 starts (7500 Latin hypercube +
  480 vertex seeds) over V 17.5–33 VAC, R_src 0.5–5.7 Ω, R_F1 0–5.2 Ω,
  V_FIRE 9–12 V, R_fault 0 / 0.01–1000 Ω / open, R_S 7.79–8.61 Ω, three
  modes, plus 54 Nelder–Mead refinements. Points above the analytic
  bound: 0.
- **Knife-edge fix.** The optimiser missed the case where the crowbar
  fires at the line peak (R_b = R_S + R_fault just above R_b* =
  V_FIRE·R_th/(√2·V − V_FIRE)). A firing-threshold-seeded search now
  covers it: **fired minimum 4.32 In full-wave, 3.55 In half-wave**
  (optimiser 4.89 / 3.55, round-4 grid 4.52 / 3.55, withdrawn as the
  minimum). Both stay ≥ 2.75 In, so the fired path is in bands C–E.
- **Band envelope (operative):** A < 2.1 In 2.37 W indefinitely (TCO1
  ends it); B 489 J (≤ 120.1 s); C 87 J (≤ 10.1 s); D 167 J (≤ 3.1 s);
  E 56 J (≤ 0.4 s). Fired residual with a healthy crowbar **49.5 J**
  (the round-4 grid figure is withdrawn); commanded-not-fired ≤ 9.24 W at
  4.36 In (bands A–D).
- **Thermal through cutoff and afterheat** (superseded by §22.1; round5 §2b/§2c, × 1.10 on the
  rise, worst over Tf 98/110 and f 0.80/0.95, **τ_T ≤ 20 s**): T_S 192 °C,
  T_core 303 °C, T_TCO 162 °C, PL1 104 °C with shield / 126 °C without /
  177 °C no air credit; all inside the 115 °C PL1 peak limit with the
  shield. Crowbar-fails path: constant fault (cfD/cfE) inside; intermittent
  fault bounded by an F1 thermal-memory model [E] at 145 / 88 °C (§2c).
- **TCO1 window** (T_m, lag and prospective current superseded by §22.1): I²t ≤ 57 A²s (band B, 0.6875 A² × 120.1 s), break
  ≤ 4.24 A (band E); T_m > 162 °C; k_T ≤ 37.3 K/W at Tf 98; F1 prospective
  29.5 A rms fired, 66 A rms hard short [E]. Maker data in H-RS.

### 21.2 Degraded UI (finding 2)

- **DU3** is the one traffic rule for contract, firmware and P-QB4:
  legal set 1 × 5, 2 × 5, 1 × 6, 6 + 4, 4 + 6 ms at 50 and 95 ms; 2 × 6 ms
  is a stress-only bound and never legal.
- **DU5** wake: VBR_OK (U95 output → 165 byte 1 bit 6) is the ready
  input; service ≥ 100 ms and ≤ 110 ms; timeout 150 ms (deferral extension and stale-sample rule: §22.2) with
  UI_BR_NOT_READY to HA. Worst wake margin +0.893 V, V_BR ≥ 2.929 V.
  P-QB4 DU5 (i) tests the maximum delay, (ii) VBR_OK forced low.
- **DU9:** one 5 ms block per 400 ms for the rest of the session.

### 21.3 Hold-up (finding 3)

- **HU13** cross-check deadline: origin = the first HU5 expiry since the
  last valid cross-check; outputs open at origin + 10 s, or at once on a
  failed refresh (|Δ| > 60 mV).
- **HU14** cause to HA (XC_EXPIRED, XC_FAIL, XC_BLOCKED_INH, RESET) and
  automatic recovery (retry ≤ 10 s; ≤ 2.3 s to READY).
- HOLD_TRIP = MODE stays in Gate 2a (ruling 3).

### 21.4 Consistency check (finding 4)

`hardware/power/consistency.py` (output `consistency.out.md`) checks:
the register copy byte for byte; DU1–DU10 and HU1–HU14 unique and
identical in contract and parts; a tagged bench clause per ID; per-ID
required number+unit values in the contract row, parts row and bench
clause; bench values ⊆ contract row (named allow-list); the DU3 legal
set parsed from the contract equals the bench legal set; every "2 × 6"
mention marked stress; envelope and CH1 numbers across contract, power
delta, bench, this section and the model output; withdrawn values as
live text; PFB band and CH0 dead-band values. Twelve planted contradictions (including a DU3-style 2 × 6 ms
legal case in P-QB4) must each fail. Coverage is string and number
matching, not an engineering review.

### 21.5 PFB_OK read path (finding 5, ruling 6)

- PFB_OK pull-down **10 kΩ 1 %** (the 100 kΩ value failed every unpowered
  state). Datasheet limits (U98 SN74LVC1G123 SCES586E and U101 SN74LVC1G17 SCES351Y §5.5: I_off ± 10 µA, I_I ± 5 µA; powered, unpowered and ramp states summed in round5 §5): worst
  unpowered node 0.404 V vs V_IL 0.8 V (+0.396 V); GPIO side with U101
  unpowered 0.34 V (+0.41 V vs S31 V_IL 0.75 V [verify]).
- Recovery with an unhealthy app: ROM download through the GPIO61 strap
  (TC2030) or USB Serial-JTAG (GPIO33/34); RECOVERY_BTN moves to 165
  bit 5 only as an app-level input (P-PFB (g)).

### 21.6 CH1 and CH0 measurement budgets (Q-FW-50, Q-FW-52)

- **CH1 V_bus:** 105 kΩ / 5.00 kΩ 0.1 %, 1 nF C0G; worst-case linear sum
  E_VBUS 0.23 V (RSS 103 mV) → **CC_V_BUS_ABOVE_LL = 16.85 V** (firmware's
  provisional 16.72 V is replaced).
- **PFB band and CH0 V_AC:** PFB threshold 8.37–9.78 V terminal peak
  (8.90 V nom); CH0 105 kΩ / 5.00 kΩ, V_AC_pk = 22 × V_CH0,max + 1.475 V,
  E_VAC 0.53 V (ADC chain 153 mV + diode correction 375 mV [E]) →
  **no-compare dead band 7.84–10.31 V** (contract §11a, HU12; P-PFB (h)).

### 21.7 Mechanical v1.4

- O29: crowbar group under the ribbon tail ≤ 3.85 mm (DPAK ≈ 2.4 mm,
  SMB ≈ 2.4 mm, 2512 ≈ 0.7 mm, ICs ≤ 1.75 mm [verify against maker
  drawings]); no sharp edges.
- Main bridge x ≤ +40.0 hard. The 560 µF Ø12.5 alternate footprint is
  dropped (Q-E20 (c)), which removes the 1 mm EDLC spacing conflict.
- Contract §6: R_S shield (0.5 mm Al, x +4.5…+31.5, z 4.0…16.6, ≥ 1 mm
  from the board back, floating), FR-PC material, TP-PL1–4 limits in
  P-RS (f).

### 21.8 Cost

bom_totals (variant E): all-in **$390.44 per unit at qty 10**, $298.78 at
qty 100, $1012.99 at qty 1 (fab and assembly minimums; model estimate,
not a quote). Change from v0.9b: +$0.03 (MISC9).

## 22. Delta round 6 rework (v0.9d)

Inputs: reviewer round 6 (#3 7644516756, three findings), lead rulings
#3 7644523076 (method, DU5 extension, HU12 resume) and Q-R6-1
7644626225 (fault-path criterion, H-RS-ST). Model `hardware/power/round6.py`,
output `round6.out.md` (builder.mi, Docker python:3.12-slim). R_S data:
Vishay AC05-CS, doc 28909 rev 05-Dec-2024
(https://www.vishay.com/docs/28909/acxxcs.pdf, accessed 2026-12-12):
operating range −40 … 200 °C; 8.1 short-time overload 10 × P40 for 5 s,
ΔR ≤ 2 % + 0.1 Ω; UL 1412 safe fusing.

### 22.1 O18 closed-form envelope (finding 1)

- **Method (round6 §1).** Two-node R_S model (core 0.4 J/K, R_cs 3 K/W,
  surface 1.8 J/K, R_sa 40 K/W). Every residual is applied
  **adiabatically**: removing the ambient path can only raise every node
  (comparison principle), so the result bounds any lossy simulation.
  Start from the steady pre-state at the largest sub-trip dissipation;
  ×1.25 on every residual energy (fired residual 49.5 → 61.9 J); half-wave
  and crowbar-failure single paths and transitions; TCO1 and plastic at
  the worst steady coupling (f 0.95; PL1/rise 0.446 with the shield).
- **Fault-path criterion (Q-R6-1).** R_S is sacrificial in fault paths:
  it may exceed 200 °C or open. Pass = PL1–4 within limits, no flame and
  the unit ends safe (outputs off; F1, TCO1 or R_S open). The 200 °C
  rating holds for normal and sub-trip steady states ≤ 1.4 W (the
  AC05-CS 8.1 reference in the same closed form: 238.4 °C core).
- **TCO-governed paths (round6 §2).** A healthy crowbar that is
  commanded but has not fired, half-wave or band A–C with no F1 credit
  sustains ≤ 9.24 W until TCO1 opens. Closed-form lag bound
  X_open ≤ A/(1 + τ_T/(R_sa·C_s)) + P·τ_T/C_s, A = (Tf + 5 − T_a)/f,
  derived from the D ≤ P·R_cs invariant and a first-order lag of the TCO1
  body; T1 = ×1.10 on the opening state plus core afterheat; T2 = the T1
  state, then the fired residual. **Result: τ_T ≤ 20 s does not hold.**
  Maximum τ_T for PL1 ≤ 115 °C: Tf 98 °C: 9.4 / 11.0 / 11.7 s at f 0.80 /
  0.90 / 0.95; Tf 110 °C: 6.2 / 8.3 / 9.2 s. **Operative TCO1 condition:
  Tf ≤ 98 °C (+5 K), f ≥ 0.90, τ_T ≤ 10 s, T_m ≥ 190 °C, shield fitted.**
  (v0.9e: T_m ≥ 200 °C supersedes 190 °C, §23.1.)
  The 110 °C fallback is withdrawn. Whether a TCO1 part meets this is
  unverified (H-RS); if none does, Q-R6-1 (b) reopens.
- **Operative envelope (round6 §3, in scope):**

| Row | T_core °C | T_S °C | T_TCO1 °C | PL1 shield °C |
|---|---|---|---|---|
| 1 fired residual, 1.4 W pre | 234.0 | 129.9 | 125.6 | 82.9 |
| 2 half-wave fired 3.55 In × 10.1 s | 154.3 | 140.7 | 135.9 | 87.7 |
| 3 crowbar fails, band C | 168.5 | 151.2 | 145.9 | 92.4 |
| 4 crowbar fails, band D (measured, P-RS (g)) | 302.7 | 196.6 | 189.1 | 112.7 |
| 4b crowbar fails, band E (incl. 81.48 W half-wave) | 247.8 | 133.6 | 129.2 | 84.5 |
| 5 / 5b fired / half-wave from the TCO-capped 1.60 W steady | 242.3 / 162.3 | 137.9 / 148.7 | 133.2 / 143.5 | 86.4 / 91.3 |
| T1 sustained no-fire 9.24 W to TCO1 opening | 197.0 | 169.3 | 163.0 | 100.4 |
| T2 T1, then escalation to fire (measured, P-RS (g)) | 313.2 | 196.9 | 189.3 | 112.8 |

  **Envelope (superseded by §23.1): T_core ≤ 314 °C, T_S ≤ 197 °C, T_TCO1 ≤ 190 °C, PL1 ≤ 113 °C**
  (limit 115 °C = FR-PC HDT 130 − 15 K). It dominates the round-5
  outputs (192 / 303 / 162 / 104 °C) and the reviewer 315.14 °C profile
  (its own closed form 324.4 °C with margin; it is a crowbar-failed
  transition at 10.4 In, which a healthy crowbar does not reach because it
  fires above 4.32 In). Rows 4 and T2 are within 2.3 K of the limit; a
  P-RS (g) reading above 115 °C is a release blocker that reopens
  Q-R6-1 (b).
- **Out of scope (undetected double fault, by H-RS-ST):** every 2.37 W
  pre-state path (needs a failed detector) and every crowbar-failed
  transition (C → D, C → D → E, fired → failed). From the 1.4 W
  pre-state they reach PL1 134.7 / 148.9 / 125.2 °C, above the limit;
  they are stated openly and not claimed safe.
- **H-RS-ST self-test (Gate 2a concept, pin level Gate 2b).** At power-on
  and at least every 24 h, the MCU drives a test current into the RMS²
  sense input through an isolating stage that can only push the replica
  towards trip (a stuck injection fires the crowbar: availability, not
  safety). A test-block element in the SCR gate path conducts unless
  actively driven; during the test it is driven open, the gate-drive node
  is read back through an isolated status, and the test confirms the
  element returns to conduction. Any failure leaves the outputs open,
  faults the unit and reports RS_SELFTEST_FAIL to HA. The coverage,
  period and exposure argument close at H-RS-ST (contract §12a, Accept-when
  verbatim). Bench: P-RS (h).
- **Prospective fired current 31.0 A rms** (round5 §1b conducting maximum,
  33 VAC, R_src 0.5 Ω, R_F1 0, V_FIRE 9 V, 44.7 A pk). The 29.5 A figure
  (a fixed ≈ 3.5 V crowbar drop) and the contract's stale "≤ 23.5 A rms
  (34.1 A pk)" conducting figure are withdrawn. Hard short 66 A [E].

### 22.2 DU5 (finding 2)

- A VBR_OK value counts only from a completed 10 ms 165 poll ≤ 20 ms old
  with no read error, taken since the current branch enable. A stale,
  missing or invalid sample counts as not ready, and an MCU reset restarts
  the wake (no VBR_OK value survives it).
- BL_EN and radio start at the first valid VBR_OK = 1 at or after 100 ms
  (service ≤ 110 ms). The 150 ms timeout releases radio, urgent TX
  included, by a timer that does not depend on the 165 read. **Urgent-radio
  deferral ≤ 110 ms normal, ≤ 150 ms on timeout** (lead-approved
  extension, #3 7644523076). BL_EN stays low until a valid VBR_OK = 1;
  UI_BR_NOT_READY goes to HA. Stuck-chain detection stays with H-L5b.
- P-QB4 DU5 adds (iii) a 30 ms stale-sample case and (iv) an MCU reset
  during the wake; (ii) passes at radio ≤ 150 ms (not before 100 ms).

### 22.3 HU12 (finding 3)

- One clock (Q-FW-51): the 55 / 63 ms figures are qualification windows,
  not timers. The comparison resumes at AC_OK re-qualification or
  **≤ 1666 ms after AC return**, whichever is first. AC return is the
  first CH0 V_AC_pk > 10.31 V after a loss. The > 100 ms mismatch dwell
  starts at the first enabled, disagreeing poll with an expectation formed
  and resets on agreement.
- Worst detection: 63 + 100 ms at a loss; 1666 + 100 ms after return.
  Bench P-PFB (i): prolonged non-requalification (5 s), contactor-inrush
  sag, Q stuck high on loss, Q stuck low above the band.

### 22.4 Consistency check

`consistency.py` now also checks H-RS-ST (register and §12a copy), the
round-6 envelope keys (61.9 J, 314 / 197 / 190 / 113 °C, τ_T ≤ 10 s,
31.0 A) across the contract, parts, power delta and `round6.out.md`, and
the DU5 / HU12 semantic numbers (20 ms, ≤ 150 ms, 1666 ms) between the
contract, parts and bench. It treats the withdrawn values as stale
(29.5 A, 23.5 A, τ_T ≤ 20 s, T_m > 162 °C). Three new planted
contradictions are added: HU12 resume 2666 ms, the DU5 bench timeout
200 ms, and a register drift of τ_T ≤ 30 s. It is still a string and
number check, not an engineering review.

### 22.5 Cost

Unchanged from §21.8: **$390.44 per unit at qty 10**, $298.78 at qty
100, $1012.99 at qty 1 (model estimate, not a quote). The H-RS-ST parts
(injection stage, test-block element, isolated readback) are a Gate 2b
pin-level item. Estimated < $3 per unit, not yet in the BOM.

## 23. Delta round 7 rework (v0.9e)

Inputs: reviewer round 7 (#3 7644856283, four findings); lead rulings
#3 7644865675 (scope, half-wave margin, DU5 late readiness, HU12 deadline)
and Q-R7-1 7644897384 (material option (B)). Model
`hardware/power/round7.py`, output `round7.out.md` (builder.mi, Docker
python:3.12-slim; imports `round6.py` unchanged).

### 23.1 O18 scope and joint bound (findings 1, 2)

- **Scope (lead #3 7644865675, clarifies Q-R6-1).** Single-fault scope
  means one fault:
  - an R_S/line partial fault with the crowbar healthy;
  - a crowbar or detector failure alone, which is benign without an R_S
    fault and is caught by H-RS-ST;
  - a TCO1 failure alone.

  **Every crowbar-failed transition combined with an R_S fault is an
  independent double fault and is outside the analytic envelope**, from
  either pre-state. That covers round6 rows 3, 4, 4b, R4, R5 and the
  reviewer's 1.4 W + 8.50 W × 9 s + 53.40 W × 3.1 s history (131.68 °C).
  H-RS-ST limits the exposure to one period (≤ 24 h), and TCO1 stays as
  defence in depth. The round6 row-4 PL1 check (crowbar held off, band D;
  calc 112.7 °C) stays a P-RS (g) bench release check: above 115 °C
  blocks release, as already ruled. No closed-form bound is claimed for
  those paths.
- **Fire threshold.** With a healthy crowbar, a state that does not fire
  is commanded-not-fired (node below V_FIRE) and is bounded by
  P_CNF 9.24 W (round5 §1). 4.32 In is the full-wave fired minimum, not a
  guaranteed firing threshold. The round-6 statement that "a healthy
  crowbar fires above 4.32 In" is withdrawn.
- **Joint bound (round7 §1).** Prehistory set:
  - (a) detector-governed steady at the 1.4 W trip ceiling;
  - (b1) TCO1-capped commanded-not-fired steady at 1.60 W;
  - (b2) commanded-not-fired up to TCO1 opening, for any P(t) ≤ 9.24 W
    and any start state, using X_open × 1.10 plus afterheat.

  In-scope residual set: full-wave fired residual 49.5 J, and half-wave
  fired clearing at 6.78 W × 10.1 s = 68.5 J (main-bridge diode short; withdrawn as a bound in §24.1: band C allows 87.0 J).
  Maximum prehistory enthalpy (272.3 J) plus maximum residual
  (68.5 J × 1.25 = 85.6 J) applied adiabatically dominates every
  combination, whatever the order or profile, because PL1 and TCO1
  follow the enthalpy plateau. For the core, the same energy is delivered
  at 139.79 W.
- **Conditions of the bound:**
  - PL1/surface-rise ≤ 0.446 with the R_S shield (ρ_pl measured at P-RS (f));
  - TCO1 coupling 0.90 ≤ f ≤ 0.95;
  - τ_T ≤ 10 s and Tf ≤ 98 °C (unchanged);
  - R_S network values [E];
  - P_CNF and the residual energies from round5 §1.
- **Limit (lead Q-R7-1, option (B)).** Enclosure body and plate: FR-PC,
  UL 94 V-0 at ≤ 1.0 mm, RTI ≥ 120 °C, **HDT(0.45 MPa) ≥ 138 °C**,
  confirmed on the grade datasheet and the Yellow Card for the grade and
  colour (O28, mechanical). The plastic peak limit is HDT − 15 K
  = **123 °C**, and every in-scope row must stay at or below **118 °C**.
  Fallback (C): if no V-0 grade is named, mechanical supplies a shield
  geometry with PL1/rise ≤ **0.399**.
- **Operative in-scope envelope:**
  - T_core ≤ 351 °C (R_S sacrificial);
  - T_S ≤ 208 °C;
  - T_TCO1 ≤ 200 °C;
  - **PL1 ≤ 117.6 °C** with the shield against 123 °C, a 5.4 K margin
    (superseded by §24.1: 110.6 °C at ratio 0.379).

  The worst row is T2 + half-wave (117.6 °C, the reviewer's 117.58 °C).
  T2 is 112.8 °C, and the detector-governed rows are ≤ 87.7 °C. Without
  the shield (0.615) PL1 would exceed 123 °C, so the shield remains
  mandatory. This supersedes the §22.1 envelope (T_core 314, T_S 197,
  T_TCO1 190, PL1 113 °C against 115 °C).
- **TCO1 T_m ≥ 200 °C** (derived, was 190 °C; superseded by §24.1: 210 °C). After the half-wave
  residual, the TCO1 body can reach 0.95 × the rise. This is added to
  H-RS; no MPN yet meets it (unverified).
- **Detector trip ceiling unchanged (1.4 W).** It does not govern the
  commanded-not-fired rows: the detector has already tripped, and the
  crowbar cannot fire below V_FIRE. The no-false-trip margin of +0.265 W
  stands.
- **Fault acceptance.** Pass means all of:
  - PL1–4 within limits;
  - no flame or ignition;
  - the unit ends safe (outputs off; F1, TCO1 or R_S open).

  A sacrificial R_S is not itself a pass. This is carried into P-RS (g).
- **Bench (P-RS (g), release blockers).** PL1 above 118 °C on T2 or on
  T2 + half-wave (renamed in §24.1: T2 + main-bridge diode short); above
  115 °C on the round6 row-4 check.

### 23.2 DU5 late readiness (finding 3)

DU5 now has three cases (t measured from branch enable; a valid sample
is ≤ 20 ms old):

- **Normal.** The first valid VBR_OK = 1 arrives in [100, 110] ms. BL_EN
  and radio start at that poll.
- **Late-ready.** The first valid VBR_OK = 1 arrives in (110, 150] ms.
  The radio-release timer releases radio, urgent TX included, at 110 ms
  regardless of readiness (cap 150 ms). BL_EN starts at the first fresh
  valid sample; for example, ready at 120 ms gives BL_EN ≤ 130 ms. No
  UI_BR_NOT_READY is raised.
- **Timeout.** No valid VBR_OK = 1 by 150 ms. Radio has already been
  released, BL_EN waits, and UI_BR_NOT_READY is raised.

The state at BL_EN is the round5 §3b timeout-path state (V_BR ≥ 3.22 V),
margin +0.893 V. P-QB4 DU5 adds (v): VBR_OK held low until 120 ms.

### 23.3 HU12 deadline (finding 4)

- **Qualification is continuous.** It runs on CH0 throughout, including
  during the suspension.
- **Deadline.** Fault deadline = t_ref + qualification allowance
  + 100 ms + one poll.
  - The qualification allowance is the window plus one poll: 65 ms at
    return, 73 ms at loss, or 0 if the window had already completed
    (the zero allowance is withdrawn in §24.3).
  - **Poll period: 10 ms**, a firmware assumption covering the PFB_OK
    GPIO read and the V_AC_pk evaluation.
  - The dwell is strictly > 100 ms, so the fault lands at the poll 110 ms
    after the dwell starts.
- **Resulting limits:**
  - return with AC_OK never re-qualifying: ≤ 1841 ms after AC return;
  - return with AC_OK re-qualifying at t_q: ≤ t_q + 175 ms;
  - loss: ≤ 183 ms after the first poll with V_AC_pk < 7.84 V.
- The ruled 1666 ms resume and the > 100 ms dwell are unchanged.
- **Bench.** P-PFB (i) logs t_ref, the expectation time, the enable time
  and the dwell start against these limits.

### 23.4 Consistency check

`consistency.py` adds:

- round-7 envelope keys (85.6 J, 351 / 208 / 200 / 117.6 / 123 / 138 °C)
  across the contract, parts, power delta and `round7.out.md`;
- DU5 "late-ready", 120 ms and 130 ms;
- HU12 1841 ms, 183 ms and the 10 ms poll;
- three withdrawn strings (the 130 °C HDT floor, the 190 °C T_m floor
  and the 4.32 In "fires above" wording) as live-text checks;
- the P-RS keys 118 °C, 138 °C, half-wave and "no flame";
- five new or updated planted contradictions (R13 PL1 121.6 °C, late-ready
  dropped from P-QB4, P-PFB 1766 ms, contract HDT 130 °C, P-RS (g) 125 °C),
  plus the DU5 timeout control moved to the 150 ms cap;
- the withdrawn-value check judges a table row clause by clause, so a
  "superseded" note elsewhere in a long row no longer excuses a live
  value. This found four latent hits, now fixed: a register "τ_T ≤ 20 s"
  and "HU1–HU12" history now marked superseded, the power rev-6
  "T_m ≥ 190 °C", and P-BUF5 "no BT1 debit" reworded to the R10 objective
  (BT1 charge unchanged before MODE, Gate 2b #6-3); two controls prove it
  (a 45.7 J planted next to a withdrawn note, and T_m 190 °C in H-RS).

It remains a string and number check, not an engineering review.

### 23.5 Cost

Unchanged: **$390.44 per unit at qty 10**, $298.78 at qty 100, $1012.99
at qty 1 (model estimate). The FR-PC grade with a higher HDT is an
enclosure material item (mechanical, O28), not in the electronics BOM.

## 24. Delta round 8 rework (v0.9f)

Inputs: reviewer round 8 (#3 7645089388, findings 1 and 2) and lead
ruling #3 7645182839 (fallback (C) baseline, TCO1 T_m ≥ 210 °C accepted,
HU12 #2 accepted). Model: `hardware/power/round8.py`, output
`round8.out.md` (python:3.12-slim on builder.mi). Mechanical input:
mech/g2a-concept @ 0621723 (mechanical-concept v1.5 §14.13). This
section supersedes the §23.1 envelope and the §23.3 zero allowance.

### 24.1 O18 in-scope residual bound and fallback (C) (finding 1)

- **Topology.** In scope is one fault: an R_S/line fault downstream of
  TCO1/R_S with the crowbar healthy. The round-5/round-7 "half-wave" rows
  used the round-5 "half" solver mode, which models **one crowbar diode
  open**. That is a crowbar failure, so with an R_S fault it is a double
  fault, out of scope (lead #3 7644865675). The in-scope half-wave path
  is a **main-bridge diode short with a healthy crowbar**: the downstream
  load is polarity-asymmetric (R_f+ and R_f− independent, each 0 … open),
  and both polarities can still fire the crowbar. The model, the
  contract §11 fault row and bench P-RS (g) now describe this fault.
- **Analytic residual bound (healthy crowbar commanded).** Unlatched,
  |i_RS| = |i_F1| < a = V_FIRE,max / R_S,min = 1.540 A. Latched,
  |i_RS| ≤ b + c·|i_F1| with b = V0 / R_S,min = 0.4493 A and
  c = R_CB / R_S,min = 0.0642. So mean(i_RS²) ≤ min(I², a² + (b + cI)²)
  and the energy per band is ≤ R_S,max × sup mean(i_RS²) × t_clear,max:

| Band (I_F1 / In) | P bound (W) | t_clear,max (s) | E bound (J) | Band-envelope bound (J) |
|---|---|---|---|---|
| C 2.75–4 | 8.61 | 10.1 | **87.0** | 87.0 |
| D 4–10 | 23.63 | 3.1 | 73.3 | 166.8 |
| E ≥ 10 | 139.79 | 0.4 | 55.9 | 55.9 |

  Band C cannot be excluded: below 1.54 A an unlatched R_S can carry the
  whole F1 current. **Proven fixed-band residual maximum = 87.0 J** (a band change within one event: §25.1, cumulative ≤ 64.8 J; 87.0 J stays the carried value). The
  49.5 J (round 5) and 68.5 J / 85.6 J (round 7) figures were search
  results and are withdrawn as bounds.
- **Search check (not the bound).** 12,960 points over V, R_th, V_FIRE,
  R_f+ × R_f− and R_S (grid, random and knife-edge seeds): minimum fired
  current 3.85 In (17.5 VAC, R_th 10.9 Ω, V_FIRE 12 V, R_f+ 2.47 Ω,
  R_f− 2.46 Ω), so band C is reachable in scope; maximum residual 50.4 J
  at 3.92 In; no point above the analytic bound.
- **Joint bound.** Maximum prehistory enthalpy 272.3 J ((b2)
  commanded-not-fired to TCO1 opening, any P(t) ≤ 9.24 W, ×1.10 plus
  afterheat) plus the proven residual 87.0 J × 1.25 = 108.7 J, adiabatic.

| Prehistory + residual | T_S (°C) | T_TCO1 (°C) | PL1 @ 0.446 | **PL1 @ 0.379** | PL1 @ 0.30 |
|---|---|---|---|---|---|
| (b2) + band C (T2 + main-bridge diode short) | 218.2 | 209.5 | 122.3 | **110.6** | 96.9 |
| (b2) + band D (T2) | 210.4 | 202.1 | 118.8 | **107.7** | 94.6 |
| (b2) + band E | 200.5 | 192.7 | 114.4 | **103.9** | 91.7 |
| (b2) alone | 168.8 | 162.6 | 100.2 | **91.9** | 82.1 |
| (b1) + band C (worst (b1)) | 159.2 | 153.5 | 95.9 | **88.3** | 79.3 |
| (a) + band C (worst (a)) | 151.2 | 145.9 | 92.4 | **85.2** | 76.9 |
| Joint (dominates every row; T_core 382.0) | 218.2 | 209.5 | 122.3 | **110.6** | 96.9 |

- **Operative envelope (fallback (C), lead #3 7645182839):**
  T_core ≤ 383 °C (R_S sacrificial), T_S ≤ 219 °C, T_TCO1 ≤ 210 °C,
  **PL1 ≤ 110.6 °C** at ratio 0.379: 7.4 K under the 118 °C line and
  12.4 K under the 123 °C limit (FR-PC HDT(0.45 MPa) ≥ 138 °C − 15 K).
  Every in-scope row is ≤ 118 °C. At the superseded 0.446 plate two rows
  exceed 118 °C (122.3 and 118.8 °C); the ratio needed is ≤ 0.422.
- **Conditions:** PL1/surface-rise ≤ 0.379 with the fallback (C) shield
  ([E], mechanical 1-D model, 0.391 / 0.379 / 0.373 at h_out 8 / 12 / 15;
  measured at P-RS (f)); TCO1 f 0.90–0.95, τ_T ≤ 10 s, Tf ≤ 98 °C; R_S
  network values [E]; P_CNF 9.24 W.
- **TCO1 T_m ≥ 210 °C** (was 200 °C): the TCO1 body reaches 209.5 °C after
  the band-C residual. Accepted by the lead; no MPN yet meets it
  (unverified, H-RS).
- **Detector trip ceiling unchanged (1.4 W)**; it does not govern the
  commanded-not-fired rows.
- **Bench (P-RS (g), release blockers, renamed).** PL1 above 118 °C on T2
  (calc ≤ 107.7 °C) or on **T2 + main-bridge diode short (healthy
  crowbar)** (calc 110.6 °C); above 115 °C on the round6 row-4 check
  (calc 102.5 °C at 0.379; 112.7 °C at 0.446). Fault acceptance unchanged
  (no flame, unit ends safe).
- **Option (D)** (metal can around R_S + TCO1) is not required for
  Gate 2a and is not modelled.

### 24.2 Fallback (C) geometry (contract §6 / §7)

From mechanical v1.5 §14.13 (mech/g2a-concept @ 0621723):

- Shield: 0.3 mm bright aluminium (1050 / 5052), x +4.5 … +31.5,
  z 4.0 … 16.6, floating, two heat stakes, in a 1.0 mm recess in the
  top-wall inner face (x +4.0 … +32.0, z 3.5 … 17.1; 1.2 mm wall behind);
  5.0 mm air to the R_S group.
- R_S + TCO1 group −0.5 mm in y: R_S body y +37.5 … +47.5; TCO1
  y +33.5 … +37.5 (pads ≈ y +35.5); sleeved envelope y +33.0 … +48.0;
  no-rib band y +30.0 … +33.0.
- Plate pocket x +6 … +30, y +36.5 … +49, depth 2.0 mm (unchanged).
- TP-PL1 moves to the recess floor (+18, +52.8, z 11.1).
- Main bridge (x +32 … +40), the boss keep-out and the antenna are
  unaffected; the crowbar group (front, y +32 … +41) is unaffected.

### 24.3 C_bulk against the EDLC pads

C_bulk (Ø 10 × 20 laid flat along x, back right x +27 … +51.8) moves to
**y +20.0 … +30.0**, 3.0 mm from the R_S envelope at y +33.0 (the 3 mm
air rule). The BT1 (Eaton HV1840) lead pads are at y ≈ +17 [est] and
x ≈ +34.25 / +41.75 for the 7.5 mm pitch (can centre x +38), inside the
C_bulk x range. The gap from the C_bulk body to the pad centre is
3.0 mm, so the 2 mm body-to-pad assembly clearance holds only if the pad
+y edge is **≤ y +18.0** (pad ≤ 2.0 mm in y). This is now a contract
layout constraint (§6, §7). It is [verify at layout] against the Eaton
land pattern; if the recommended pad is larger, an oval pad elongated in
x or a lead-forming offset is needed, and the lead hears of it before
layout freeze. J3 / J4 (x ≈ 0) are not affected. The DNP Ø 12.5 × 25
footprint was already dropped (v0.8c).

### 24.4 HU12 resume alignment (finding 2)

- The 1666 ms resume cap generally falls off the 10 ms poll grid. The
  comparison is first evaluated at the **first enabled poll at or after
  AC return + 1666 ms** (wait < 10 ms).
- **Allowance = max(one poll for grid alignment, window + one poll if the
  expectation is not yet formed).** The zero allowance of §23.3 is
  withdrawn.
- Prequalified mismatch, AC_OK never re-qualifying: fault
  ≤ 1666 + 10 + 110 = **1786 ms** after AC return (round8 §2: 1776.0 …
  1784.1 ms over return offsets 0 … 9.9 ms; bench offsets 0 and 6 ms give
  1780 / 1784 ms).
- Headline deadlines unchanged: ≤ 1841 ms after AC return, ≤ t_q + 175 ms,
  ≤ t_ref + 183 ms; the ruled 1666 ms cap and the > 100 ms dwell are
  unchanged.
- Contract HU12 and the parts copy, bench P-PFB (i) case (5) and power
  R20 carry the same text (firmware handoff on #6).

### 24.5 Consistency check

`consistency.py` (rounds 4–8) adds the round-8 keys (87.0 J, 383 / 219 /
210 / 110.6 °C, 0.379, "main-bridge diode short", 1786 ms) across the
contract, parts, power delta, bench and `round8.out.md`; withdrawn
strings as live-text checks (T_m ≥ 200 °C, PL1 ≤ 117.6 °C, 68.5 J,
"0 if the window completed"); and planted contradictions (R13 PL1
114.6 °C, P-RS (g) reverted to "T2 + half-wave", contract HU12 1776 ms,
contract fault row ratio 0.446, live T_m ≥ 200 °C in H-RS, C_bulk back at
y +20.5, a live 68.5 J bound in R13); fallback (C) geometry keys in
contract §6 / §7 and the PL1/rise ≤ 0.379 bound condition. Result on
builder.mi: 159 PASS, 0 FAIL; 27 of 27 planted contradictions caught.
It remains a
string and number check, not an engineering review.

### 24.6 Cost

Unchanged: **$390.44 per unit at qty 10**, $298.78 at qty 100, $1012.99
at qty 1 (model estimate). The shield (0.3 mm Al) and the FR-PC grade are
enclosure items (mechanical), not in the electronics BOM.

## 25. Delta round 9 rework (v0.9g)

Input: reviewer round 9 (#3 7645381608, finding 1, blocker; HU12 closed)
and the lead's suggested approach. Model: `hardware/power/round9.py`,
output `round9.out.md` (python:3.12-slim on builder.mi). Nothing in the
circuit, the parts or the mechanical baseline changes.

### 25.1 Cumulative residual bound through band changes (finding 1)

> **Superseded in part by §26.1 (v0.9h):** the floor below is a per-cycle
> RMS value, not an instantaneous one; §26.1 applies the lemma per cycle
> and adds the partial cycles (64.8 J → 71.2 J).

The §24.1 per-band products bound clearing that stays in one band. The
reviewer's history (3.1 s at the band-D power bound, then 7.0 s at the
band-C bound, 133.52 J, PL1 120.65 °C) was not excluded. The bound below
covers any band sequence of one event at once.

- **R_S energy follows F1 I²t.** From the §24.1 inequalities,
  |i_RS| ≤ |i_F1| at every instant, so E_RS ≤ R_S,max × ∫i_F1² dt over
  the pre-arcing time, plus the arcing interval.
- **Floor.** While the healthy crowbar holds the event,
  I_F1 ≥ max(|e| − 12 V, 0) / 10.9 Ω pointwise, i.e. **≥ 0.693 A rms =
  2.773 In** (17.5 VAC; reviewer-confirmed), above the 2.75 In gate.
- **F1 lemma.** Model the element rise as θ(t) = ∫ h(t − s) i(s)² ds
  with h > 0 non-increasing (any passive RC network seen by the directly
  heated element; first order is a special case), melting at θ = K. Write
  i² = I_min² + x, x ≥ 0. Melting at t needs I_min² H(t) + ∫h(t − s) x ds
  = K; since h(t − s) ≥ h(t), ∫x ≤ (K − I_min² H(t)) / h(t), so
  ∫i² ≤ f(t) = I_min² t + (K − I_min² H(t)) / h(t), and
  f′(t) = −(K − I_min² H(t)) h′(t) / h(t)² ≥ 0 up to t_m(I_min). The
  maximum is the constant-floor history: **∫i² ≤ I_min² t_m(I_min)**.
  Constant-current I²t rises as the current falls (H concave), so the low
  end governs: ≤ (2.75 In)² × 10 s = **4.727 A²s** (IEC 60127-2 sheet 3,
  T time-lag, 2.75 In ≤ 10 s). Pre-heat (thermal memory) only lowers it.
- **Margin.** k_F = 1.25 on ∫i² (cold ambient below the 23 °C reference,
  element non-linearity and M-effect, tolerance) → 5.908 A²s. The F1
  curve and thermal memory of the Schurter FST 0034.3111 are confirmed
  under H-RS.
- **Arc.** 139.79 W (V_max² / R_S,min) × 0.1 s = 14.0 J, not credited.
- **Result.** E_RS ≤ 8.61 Ω × 5.908 A²s + 14.0 J = **64.8 J** for any band
  sequence of one event, below the carried 87.0 J (§24.1). The reviewer's
  history needs ∫i² ≥ 3.1 × (4 In)² + 7.0 × (2.75 In)² = 6.409 A²s
  > 4.727 A²s (×1.36): F1 has cleared before it completes.
- **Model check (not the bound).** Five two-pole fuse kernels, each
  calibrated to 2.75 In → 10 s, random mixed-band histories with random
  pre-heat: maximum ∫i² at melt = 0.984 of the lemma bound.

| Residual carried (after the (b2) 272.3 J prehistory, ×1.25) | T_core | T_S | T_TCO1 | **PL1 @ 0.379** | vs 118 / 123 °C |
|---|---|---|---|---|---|
| Cumulative bound 64.8 J (81.1 J) | 343.4 | 205.6 | 197.6 | **105.9** | +12.1 / +17.1 K |
| Carried 87.0 J (108.8 J; operative) | 382.1 | 218.2 | 209.5 | **110.6** | +7.4 / +12.4 K |

- **Envelope unchanged:** T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C
  (T_m ≥ 210 °C kept as accepted), PL1 ≤ 110.6 °C at 0.379; P-RS (g)
  calc values unchanged. Headroom: PL1 ≤ 118 °C at 0.379 allows
  121.2 J before margin, i.e. up to 2.63 × the lemma ∫i².
- **Condition and open item Q-R9-1.** The floor holds for one continuous
  event with AC present. A line interruption during clearing ends the
  event (the crowbar unlatches, F1 and R_S cool) and a later return
  starts another. Partial argument: F1 must not melt over the sequence,
  so the time-averaged F1 heating stays below the fusing level
  (I_∞ ≤ 2.1 In), so the average R_S power is ≤ 8.61 Ω × (2.1 In)² =
  2.37 W (band A, TCO1-governed). Each event adds ≤ 64.8 J. The TCO1
  lag under such pulses is not rigorously bounded. I'm not claiming this
  case is covered. The lead is asked to rule whether it is in scope (an
  R_S fault plus repeated line interruptions timed inside each clearing).
  Bench P-RS (g) (rev 9) logs an interrupted-clearing variant meanwhile.

### 25.2 Documents and consistency

Contract v0.8g §11 fault row (cumulative bound, "any transition" scoped
to states, citations) and the #3-2 register (both copies); bench rev 9
P-RS (g) interrupted-clearing log and F1 ∫i² record; power rev 9 R13.
`consistency.py` (rounds 4–9) adds the round-9 keys (64.8 J, 4.727 A²s,
2.773 In, Q-R9-1) across the contract, parts, power delta, bench and
`round9.out.md`, the superseded "proven maximum" wording as a live-text check
and six new planted contradictions (contract 46.8 J, model 94.8 J, the superseded fixed-band claim reinstated, R13 floor 2.37 In, the P-RS ∫i² limit dropped, k_F misapplied); the P-RS key now pins "TP-PL1 ≤ 118 °C on T2". Result on builder.mi: **166 PASS, 0 FAIL; 33 of 33 planted contradictions caught.** It remains a
string and number check, not an engineering review.

### 25.4 Lead ruling Q-R9-1 (#3 7645523629)

In scope, as Gate 2b hold **H-RS-PULSE** (§18.11, contract §12a, copies
verbatim), not a Gate 2a blocker. The R_S fault is the single fault;
mains drops are normal environment. Gate 2a basis accepted: ≤ 64.8 J per
fired event, average R_S power ≤ 2.37 W (TCO1-governed), F1 thermal
memory only shortens later clearings. Bench P-RS (g) runs the
interrupted-clearing pulse train as a **release blocker** (PL1 ≤ 118 °C,
T_TCO1 ≤ 210 °C, unit ends safe). No design change. `consistency.py`
adds the H-RS-PULSE register key, the P-RS pulse-train blocker keys and
two planted contradictions (register key renamed in the contract;
pulse-train blocker dropped from P-RS). Result on builder.mi: **167 PASS,
0 FAIL; 35 of 35 planted contradictions caught** (supersedes the §25.2
count).

### 25.3 Cost

Unchanged: **$390.44 per unit at qty 10**, $298.78 at qty 100, $1012.99
at qty 1 (model estimate).

## 26. Delta round 10 rework (v0.9h)

Input: reviewer round 10 (#3 7645557900, blocker) and the lead's
suggested approach. Model: `hardware/power/round10.py`, output
`round10.out.md` (python:3.12-slim on builder.mi). No design change.

### 26.1 Per-cycle form of the cumulative bound

The round-9 lemma needs i² ≥ I_min² at every instant, but the
2.773 In floor is a full-cycle RMS value: the floor envelope
max(|e| − 12 V, 0)/10.9 Ω is zero near each zero crossing.

- **(b) Per-cycle form.** The envelope's RMS over any one-period window
  is the same for any window phase, so every whole line cycle k of one
  fired event has I_rms,k ≥ 2.773 In. The lemma applied to the per-cycle
  heating history gives Σ I_rms,k² T ≤ (2.75 In)² × 10 s = 4.727 A²s
  (× k_F 1.25 = 5.908 A²s), 50.9 J in R_S.
- **Partial cycles.** The start and end partial cycles are bounded on the
  R_S side, which is what the energy needs: peak |i_RS| ≤ max(a 1.540 A,
  b 0.4493 A + c 0.0642 × 44.7 A) = 3.318 A; each ≤ one 16.67 ms cycle at
  that peak, × 2: 2 × 2 × 16.67 ms × 8.61 Ω × (3.318 A)² = **6.3 J**.
  (One cycle at the F1 peak, 44.7² × T = 33 A²s, would be the F1-side
  figure; R_S current is bounded directly.)
- **Arc.** 14.0 J, kept and not credited (it overlaps the end cycle).
- **Result: E_RS ≤ 50.9 + 6.3 + 14.0 = 71.2 J** ≤ the carried 87.0 J.
- **(a) AC reference.** The IEC 60127-2 sheet 3 gate is an AC RMS point,
  so the reference already contains zero crossings (lead premise; the
  IEC 60127-1 test-current clause was not accessed and is confirmed under
  H-RS).
- **(c) Element time constant [E].** No τ is published for 0034.3111.
  First order: K = Q_ad and I_∞² = K/τ, so τ = Q_ad / I_∞². With the
  datasheet melting I²t 0.238 A²s (typical) taken × 0.5 = 0.119 A²s and
  I_∞ ≤ 2.1 In (IEC: 2.1 In operates ≤ 120 s), **τ ≥ 0.43 s = 26 line
  cycles**; one cycle changes the element state by ≤ T/τ = 3.9 %. At
  equal cycle-mean heating a waveform with a larger within-cycle
  temperature excursion melts no later; the floor waveform (dwell at
  zero, then peaks) has a larger excursion than the IEC sine, so it
  melts no later than the sine at the same RMS.
- **Instantaneous check (not the bound).** Kernels (first order τ 0.43,
  0.86, 1.7, 5 s; two-pole 0.7/0.43 s + 0.3/20 s) calibrated so a
  2.75 In **sine** melts at exactly 10 s; real waveforms with zero
  crossings, random phase, mixed-band additions, pre-heat ≤ 0.5 K:

| Kernel | Floor waveform: melt (s) | its ∫i² / 4.727 | Worst mixed / 4.727 |
|---|---|---|---|
| 1st order τ 0.43 s | 1.73 | 0.176 | 0.169 |
| 1st order τ 0.86 s | 3.47 | 0.353 | 0.342 |
| 1st order τ 1.7 s | 6.66 | 0.677 | 0.597 |
| 1st order τ 5 s | 9.49 | 0.965 | 0.704 |
| 2-pole 0.7/0.43 + 0.3/20 s | 9.76 | 0.992 | 0.915 |

  All ≤ 1 before k_F. The slow two-pole kernel comes closest (0.992):
  the floor (2.773 In) is only 0.8 % above the 2.75 In gate current, so
  the margin there is k_F 1.25, not the floor.

| Residual carried (after the (b2) 272.3 J prehistory, ×1.25) | T_core | T_S | T_TCO1 | **PL1 @ 0.379** | vs 118 / 123 °C |
|---|---|---|---|---|---|
| Per-cycle cumulative bound 71.2 J (89.0 J) | 355.0 | 209.2 | 201.0 | **107.2** | +10.8 / +15.8 K |
| Carried 87.0 J (108.8 J; operative) | 382.1 | 218.2 | 209.5 | **110.6** | +7.4 / +12.4 K |

- **Envelope unchanged:** T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C,
  PL1 ≤ 110.6 °C at 0.379. Headroom: PL1 ≤ 118 °C allows 121.2 J before
  margin, i.e. up to 2.48 × the lemma Σ I_rms,k² T. Bench P-RS (g) calc
  values unchanged.
- **Conditions:** one continuous event with AC present (interrupted
  clearing, Q-R9-1: H-RS-PULSE); 60 Hz line; the FST curve, thermal memory and
  τ are confirmed under H-RS.

### 26.2 Documents and consistency

Contract v0.8h §11 fault row (per-cycle floor, partial cycles, 71.2 J,
instantaneous check, citations), H-RS-PULSE basis (≤ 71.2 J) and the
#3-2 register (both copies); bench rev 10 P-RS (g); power rev 10 R13;
README. `consistency.py` (rounds 4–10) moves the live keys to 71.2 J and
"per-cycle", ties the contract formula (including the partial-cycle term)
to `round10.out.md`, flags a reinstated instantaneous floor ("I_F1 ≥
2.773 In pointwise") as stale, and adds planted contradictions (partial
cycles dropped, model 61.2 J, instantaneous floor reinstated). Result in
`consistency.out.md`: 170 PASS, 0 FAIL; 37 of 37 planted contradictions
caught on builder.mi. It remains a string and number check, not an
engineering review.

### 26.3 Cost

Unchanged: **$390.44 per unit at qty 10**, $298.78 at qty 100, $1012.99
at qty 1 (model estimate).

## 27. Delta round 11 rework (v0.9i)

Input: reviewer round 11 (#3 7645666647, blocker: the AC 2.75 In / 10 s
calibration of the cycle-averaged lemma was not shown to be conservative)
and the lead's direction (#3 7656848271, the last O18 analytic round).
Model: `hardware/power/round11.py`, output `round11.out.md`
(python:3.12-slim + numpy 2.1.3 on builder.mi). No design change.

### 27.1 Direct phase-resolved bound over the admitted kernel class

- **Admitted kernels.** Element temperature θ (melt at 1) with Joule
  heating c·i²·(1 + γθ), Foster form θ = z₁ + z₂, dz_j/dt = −z_j/τ_j +
  a_j·p: first order (one pole) and two-body (element + body); every
  τ ≥ 0.43 s (§26 [E]) up to the slowest value the FST gates admit; γ = 0
  (constant R) or 0 < γ ≤ 4.2 (R_hot/R_cold ≤ 5.2: copper to its melting
  point, the largest of Cu/Ag/Sn).
- **Calibration.** c is the smallest gain at which a 2.75 In **AC sine**
  melts within 10 s at every switching phase (6 phases): the slowest
  fuse the IEC gate allows. A kernel is admitted only if the same model
  meets the FST/IEC gates: 2.1 In ≤ 120 s, 4 In 0.15–3 s, 10 In
  20–300 ms, 1.5 In no melt (cycle-mean steady state; ignoring ripple
  admits more kernels, which is conservative).
- **Admitted waveforms.** Every history of one crowbar-held event with
  i² ≥ g at every instant, g = (max(|e| − 12 V, 0)/10.9 Ω)² the pointwise
  floor envelope at any start phase; any extra current (any band mix and
  order, any end phase) and any pre-heat.
- **Bound (proof in the round11.py docstring).** The model is
  cooperative, so the response exceeds the floor-only response z^g.
  The excess obeys a linear time-varying comparison system whose
  transition is computed exactly (for the discrete model) by an adjoint
  recursion backwards from each node time. Two forms are used and the
  smaller is taken:
  - linear: ∫x ≤ (1 − θ^g(t*)) / (c·m(t*));
  - log, for γ > 0 (keeps the extra current's own heating at the raised
    temperature): ∫x ≤ ln(1 + D/b_min) / κ_min.
  Hence ∫i² at clearing ≤ max over t ≤ T_g of Q_g(t) + that term.
  Between adjoint nodes the transition is bounded by the adjoint's
  max/min over the interval, so the result is a bound for every t, not
  only the nodes.
- **Not proven over the continuum.** The kernel parameters and the
  start phase are swept: 1945 kernels (grid + 1500 log-uniform random),
  then a local search over 360 admitted kernels, then the worst 8 at
  16 start phases with nodes every cycle. Phase spread ≤ 0.0008.

| Result | Value |
|---|---|
| Admitted kernels (screen) | 29 of 1945; **no first-order kernel meets the FST gates** (with the 10 s calibration a single pole cannot also meet 2.1 In ≤ 120 s, 4 In and 10 In); two-body τ1 0.43–3.34 s |
| Two-body, γ = 0 (worst, coarse) | 0.998 |
| Two-body, γ > 0 (worst after search, coarse) | **1.056** at (0.950, 0.430 s, 0.050, 37.4 s, γ 2.12) |
| Worst 8 at fine resolution | ≤ 0.988 (the coarse node spacing causes the excess) |
| Attained by an impulse-then-floor history / 96 random mixed-band histories (worst kernel) | 0.973 / 0.947, both ≤ its fine bound 0.985 |
| Outside the class (τ1 0.1–0.3 s) | 1 of 18 admitted by the gates, r 1.001 |

A first pass that dropped the extra current's own heating gave a loose
1.51 against 0.99 attained. The log form keeps that term and is still a
bound.

**Result.** The worst ratio r = 1.056 is above 1.0 but at most 1.25, so
per the lead's direction it is **covered by the carried 87.0 J**, and
O18 is closed for Gate 2a.

- **Direct residual.** The bound covers the whole event including both
  partial cycles: E_RS ≤ 8.61 Ω × 1.25 × 1.056 × 4.727 A²s + 14.0 J =
  **67.7 J**. That is ≤ the round-10 figure 71.2 J ≤ 87.0 J.
- **Margins.** k_F margin left: 1.25 / 1.056 = 1.184. The carried
  87.0 J covers r ≤ 1.435 with k_F kept, or r ≤ 1.794 with k_F spent.

| Residual carried (after the 272.3 J prehistory, ×1.25) | T_core | T_S | T_TCO1 | **PL1 @ 0.379** | vs 118 / 123 °C |
|---|---|---|---|---|---|
| Direct bound 67.7 J | 348.7 | 207.2 | 199.1 | **106.5** | +11.5 / +16.5 K |
| Round-10 figure 71.2 J | 355.0 | 209.2 | 201.0 | **107.2** | +10.8 / +15.8 K |
| Carried 87.0 J (operative) | 382.1 | 218.2 | 209.5 | **110.6** | +7.4 / +12.4 K |

- **Envelope unchanged:** PL1 ≤ 110.6 °C, T_TCO1 ≤ 210 °C at 0.379;
  bench P-RS (g) calc values unchanged.
- **Held under H-RS:** the IEC AC test-current premise; the FST curve
  and thermal memory; the F1 element inside this kernel class. The
  kernel-class premise is added to the H-RS register (both copies).
- **Conditions:** 60 Hz line; one continuous event (interrupted clearing
  is H-RS-PULSE).

### 27.2 HU12 missed-poll rule (Q-FW-54)

Contract §11c and §20.3 HU12, per lead #5 7649566775: any gap > 15 ms
(1.5 × the 10 ms poll period) between consecutive polls counts as a
missed poll and restarts the disagreement dwell, so the stated fault
deadlines assume no missed poll. Bench P-PFB (i)(6) tests this: a 16 ms
gap restarts the dwell, a 14 ms gap does not. Worst-case timing under
load is H-FW-HU12T.

### 27.3 Documents and consistency

Updated: contract v0.8i (§11 fault row, §11c HU12, §12a H-RS); bench
rev 11 (P-PFB (i)(6)); power rev 11 (R13); README. `consistency.py`
(rounds 4–11) adds:

- the round-11 keys, with the direct-residual arithmetic tied to
  `round11.out.md`;
- the Q-FW-54 keys in the contract, parts and bench;
- planted contradictions.

The result is in `consistency.out.md` (builder.mi).

### 27.4 Cost

Unchanged: **$390.44 per unit at qty 10**, $298.78 at qty 100, $1012.99
at qty 1 (model estimate).

## 28. PIR black lens (v0.9i)

**Superseded by CR-3 (v0.9n, contract v0.9): the PIR is removed. History only.**

Ruling: lead #3 7658626938 (12 Dec 2026). Stefan chose a black body, so
the lens should match it.

| Item | Was | Now |
|---|---|---|
| PIR (U36) | EKMB1303111K (white lens) | **Panasonic EKMB1303112K** (black lens) |
| Fallback | EKMC1603111 (white) | **Panasonic EKMC1603112** (black lens of EKMC1603111; it exists) |

**Verification.** Panasonic model pages, read 2026-12-12:

- `industrial.panasonic.com/ww/products/pt/papirs/models/EKMB1303112K`:
  WL series, long-distance type, standard sensitivity, 6 µA standby,
  digital output, 12 m, lens colour black.
- `.../models/EKMC1603112`: VZ series, long-distance type, 170 µA,
  digital output, 12 m, lens colour black.
- Both pages link the same datasheets as the white parts
  (`bltn_eng_ekmb130711_ast-ind-247395.pdf` and
  `bltn_eng_ekmc160711_ast-ind-247328.pdf`) and the same 2D drawing
  `ast-ind-250526`.
- Unchanged: power, pinout, footprint and the lens envelope.
- The datasheet PDF still times out (2026-12-12), so the 102° × 92°
  angle and the lens height stay **[unverified]**.

**Stock and price.** Source: findchips, 2026-12-12; authorised
distributors except where noted.

| MPN | Stock | Price |
|---|---|---|
| EKMB1303112K | Newark 27; Avnet Americas 100; RS 0; Sager 0; Unikey 31 (broker) | Newark $13.51–17.65 (break quantities not retrieved); Avnet $15.62–17.64 (0 stock line); RS $19.32–21.00; Sager $16.47–17.64 |
| EKMC1603112 | Verical 1000 + 100 + 47; TME 47; Newark 0 | Verical $7.68–12.62; TME $10.91; Newark $7.60–10.81 |

- **Q-E4.** Both parts are thin. EKMC1603112 is the pin- and
  footprint-compatible alternate.
  - It draws 170 µA instead of 6 µA. The energy-buffer §9 load
    difference was already accepted for the white fallback.
  - Buy the build quantity early.
- **BOM.** U36 is now EKMB1303112K at $17.65, the top of Newark's
  range, used at qty 10 and qty 100 because the break quantities were
  not retrieved. It was $15.92 (TME). TO CONFIRM: the authorised price
  at order time.

**Cost.** bom_totals, baseline E, run on builder.mi:

| Quantity | Per unit | Change |
|---|---|---|
| qty 10 | **$392.25** (was $390.44) | +$1.81 |
| qty 100 | $300.60 (was $298.78) | +$1.82 |
| qty 1 | $1016.97 (was $1012.99) | +$3.98 |

Each change is the $1.73 part delta plus attrition. The qty-1 figure
includes the order-level minimums and is a model estimate, not a quote.

**Documents.**

- Contract §6 PIR tab B17 row and §12 open-items note.
- Parts §1 row and the Q-E4 stock table.
- energy-buffer §1 summary rows: arrow note only. The older comparison
  rows are a record.
- Bench P-PIR1 (v8.8 delta): runs with the black lens behind the
  enclosure window. Noted in v8.9 rev 11.
- `consistency.py` check 6n.

## 29. PIR re-selection: low-profile black lens (v0.9j)

**Superseded by CR-3 (v0.9n, contract v0.9): the PIR is removed. History only.**

Ruling: lead #4 (latest comment, 12 Dec 2026). UX found that
EKMB1303112K (§28) is the long-distance type. Panasonic drawing
ast-ind-250526 shows a Ø 20.7 mm lens that needs ≥ 7.1 mm exposed, which
does not fit the 19.4 mm chin band. EKMB1303112K is withdrawn.

Requirements from the ruling:

- black lens inside the 19.4 mm band, ideally flush or ≤ 3 mm proud;
- detection ≥ 5 m (shorter is better for UX's passer-by wake limit);
- standby ≤ 10 µA, or the buffer impact stated;
- digital output on the same interface;
- an authorised source.

| Item | Was | Now |
|---|---|---|
| PIR (U36) | EKMB1303112K (black, long distance, 12 m, 6 µA) | **Panasonic EKMB1207112** (black, WL low-profile type, 5 m, 2 µA) |
| Fallback | EKMC1603112 (black, 12 m, 170 µA) | **Panasonic EKMB1107112** (black, WL low-profile type, 5 m, 1 µA; same drawing and footprint) |

### 29.1 Candidates

Sources: Panasonic PaPIRs models list and model pages
(`industrial.panasonic.com/ww/products/pt/papirs/models`, read
2026-12-12); stock from findchips (2026-12-12).

| MPN | Type | Standby | Range | Drawing | Authorised stock | Verdict |
|---|---|---|---|---|---|---|
| EKMB1207112 | WL low profile, black | 2 µA | 5 m | ast-ind-250542 | Newark (Canada) 38; Sager 0 | **Pick** |
| EKMB1107112 | WL low profile, black | 1 µA | 5 m | ast-ind-250542 | Newark, Avnet, RS, Sager 0; IBS Electronics 47 and Unikey 47 (broker) | **Fallback**: same footprint and envelope |
| EKMB1210112 | WL flat square, black | 2 µA | 5 m | not read | Newark, Avnet, Sager 0; Unikey 48 (broker) | Not chosen: no authorised stock; drawing not read |
| EKMB1110112, EKMB1101112 (standard), EKMB1307112 | WL, black | 1–6 µA | 5 m | not read | no findchips result retrieved | Not chosen |
| EKMB1109112 (ultra slight motion), EKMB1111112 (ultra wide, long) | WL, black | 1 µA | 6 m, 10 m | not read | not checked | Not chosen: longer range than needed |
| EKMB1303112K | WL long distance, black | 6 µA | 12 m | ast-ind-250526 | — | Withdrawn: lens Ø 20.7 |

The low-profile type is a 5 m part, the shortest range in the
round-lens WL list that meets the ≥ 5 m floor, which suits the
passer-by limit.

### 29.2 Lens envelope (for mechanical)

Source: Panasonic 2D DXF `ast-ind-250542.dxf`, the drawing linked from
both the EKMB1207112 and the EKMB1107112 model page, read 2026-12-12
from its dimension text. Heights are above the seat, which is the board
front face (z 19.2, F13).

| Feature | Value |
|---|---|
| Max diameter | Ø 11.0 at the seat |
| Shoulder | Ø 10.4 at 5.8 mm |
| Lens | Ø 9.3 at 5.8 mm, tapering to Ø 9.0 at 9.9 mm |
| Apex | 10.9 mm above the seat (z 30.1) |
| Leads | Ø 0.45, 5.5 mm below the seat; holes 3 × Ø 0.65 (+0.1/0) on P.C.D. Ø 5.08 ± 0.2 |

- **Band fit.** Ø 11.0 in the 19.4 mm band leaves 4.2 mm each side.
- **Proud (superseded by §30).** The apex is at z 30.1, 0.7 mm above
  the flat chin outer face (z 29.4, mechanical §14.2). That is below
  Panasonic's 1.0 mm minimum exposure; §30 gives the requirement and the
  compliant options M and S (S ruled, M non-operative; §30.2, §30.4).
- **Opening (superseded by §30).** The v0.9j countersink figures (Ø 18.1
  at z 29.4, Ø 13.5 at z 27.3) and the "5.1 mm required exposure" were
  the shoulder-to-apex height, not the maker's requirement. §30 replaces
  them.
- **Straight bore.** A straight bore (≥ Ø 9.5) cuts the side field. The
  pattern is narrower, which suits the passer-by limit. P-PIR1 measures
  the option S opening (§30).
- These opening rules are an inference from the drawing. Panasonic's
  window guidance (exposure ≥ 1.0 mm, taper or enlarge the opening) is in
  drawing ast-ind-250527 rev 1.0 Notes 1–2 (reviewer #3 7659126132; §30).

### 29.3 F6: ALS and PIR mirrored at ±31 mm (ruled; the only baseline from v0.9k, §30)

The check is on paper only; there is no layout yet.

- **PIR.** Centre moves from +30 to +31 on B17, and the tab becomes
  x +25 … +37.
  - The body (Ø 11.0, x +25.5 … +36.5) is 3.8 mm clear of the lower-right
    boss keep-out (x ≥ +40.3).
  - The tab is 3.8 mm clear of the sensor chamber (x ≤ +21.2).
  - It is 1.4 mm clear of the Ø 9 back-face height zone at (+38, −37)
    (centre distance 11.4 mm against radii 5.5 + 4.5). It was 2.1 mm at
    +30. That zone limits back-face height only; the PIR is on the front
    and only its trimmed leads reach the back.
- **ALS.** OPT3001 (2.0 × 2.0 mm) on the B3 front moves from x −32 to
  −31.
  - B3 spans x −36 … −28, so the part edge stays 2.0 mm inside the tab.
  - SW1 and the underside pinhole stay at x −32.
  - The Ø 3 mm chin window moves +1 mm (mechanical).
- **Routing.** The PIR (Vdd, OUT, GND) runs up the B17 neck. The ALS
  (I²C and supply) runs up the B3 neck. The two necks are about 55 mm
  apart with the sensor tab B2 (x ±6) between them, and no nets cross.
- **Result:** no routing or clearance conflict. Mirroring is about the
  sensor tab centre, x 0.

### 29.4 Power

Standby is 2 µA (fallback 1 µA). The energy-buffer load row keeps
6 µA as a conservative budget, so the buffer budget does not change.
Supply is 2.3–4.0 V (distributor listing); the board rail is 3.3 V.

### 29.5 Stock and price

Source: findchips, 2026-12-12.

| MPN | Stock | Price |
|---|---|---|
| EKMB1207112 | Newark (Canada) 38; Sager 0; Unikey 26 (broker) | Newark CAD 30.11 @1, 26.86 @10, 17.63 @100; Sager USD 12.94 @50, 12.58 @100 (MOQ 50, 0 stock); Unikey USD 20.55 |
| EKMB1107112 | Newark, Avnet, RS, Sager 0; IBS Electronics 47; Unikey 47 (broker) | Newark USD 12.31–14.16; Avnet 11.33–12.94; RS 17.32; Sager 12.08–12.94; IBS 20.21–25.55; Unikey 14.08–19.93 |

- **Q-E4.** Thin. The alternate matches the footprint and envelope
  (same drawing) but has no authorised stock today, and IBS's
  authorisation is unverified. Buy the build quantity (10 + spares) from
  Newark's 38 early.
- **BOM.** U36 is $19.34 at qty 10 and $12.69 at qty 100: Newark CAD ×
  0.72 USD/CAD. The rate is an assumption, not a quote. TO CONFIRM: the
  authorised price at order time.

**Cost.** bom_totals, baseline E, run on builder.mi:

| Quantity | Per unit | Change |
|---|---|---|
| qty 10 | **$394.03** (was $392.25) | +$1.78 |
| qty 100 | $295.39 (was $300.60) | −$5.21 |
| qty 1 | $1020.86 (was $1016.97) | +$3.89 |

Each change is the part delta plus attrition. The qty-1 figure includes
the order-level minimums and is a model estimate, not a quote.

### 29.6 Open

- **Datasheet.** `bltn_eng_ekmb129111_ast-ind-247388.pdf` is not
  readable here; the fetch returns a mangled binary. Still unverified:
  - the detection pattern (90° from the Newark and Avnet listings);
  - the pin order on the P.C.D.;
  - Panasonic's window and cover guidance.
  Check all three with the footprint before layout.
- **Range.** Newark's description says 7 m and Panasonic says 5 m.
  P-PIR1 measures it.

**Documents.**

- Contract header, §6 PIR tab B17 row and §12 notes.
- Parts §1 row, the Q-E4 stock row and the §11 lens-height note.
- BOM U36.
- energy-buffer §1 summary rows: arrow note only.
- Bench P-PIR1 (v8.8 delta) and the v8.9 rev-11 note.
- `consistency.py` check 6n, with envelope agreement and planted
  controls.
- Evidence: `hardware/bom/evidence/pir-lowprofile-2026-12-12.md`.

## 30. PIR exposure and the F6 ±31 baseline (v0.9k, round 13)

**Superseded by CR-3 (v0.9n, contract v0.9): the PIR and option S are removed; the F6 ±31 rule stays, with the radar at +31 (§31). History only.**

Source: reviewer #3 7659126132 (round 13 RETURNED, two blockers) and the
lead's direction (#3, 12 Dec 2026). No part, BOM price or cost changes.

### 30.1 Exposure requirement

Panasonic drawing ast-ind-250527 rev 1.0, Notes 1–2 (linked from both
model pages), asks for the lens to be exposed **at least 1.0 mm** and
for the panel opening to be tapered or enlarged. The reviewer read that
PDF. Electronics' fetch returns a compressed binary that could not be
read here, so the note text is cited from the review [not re-read].

Definition used in the contract (§6 B17): **E = apex z − z of the outer
face plane around the PIR opening.** Requirements:

- **E ≥ 1.0 mm at worst-case stack-up** (Panasonic minimum);
- **E ≤ 3.0 mm** (the lead's protrusion target).

The flat chin (outer face z 29.4, inner z 28.2, so a 1.2 mm wall;
mechanical §14.2) puts the nominal apex z 30.1 only **0.7 mm** above
the face. That **fails** before tolerances. The mechanical F10 target
"lens within ±0.5 mm of the face" also conflicts with the 1.0 mm minimum
(mechanical's file; raised to the lead).

### 30.2 Stack-up (worst case, linear)

z datum: the board front face rests on the boss tips (mechanical B4), so
the PCB thickness does not enter the apex height; it only sets lead
protrusion at the back.

| Contributor | Value | Source |
|---|---|---|
| PIR apex above the seat | 10.9 ± 0.3 | DXF ast-ind-250542 nominal; ±0.3 is an **assumption** (general tolerance not read) |
| Seat float, no spacer | +0 / +0.3 | [E] flush-seat assembly, inspected |
| Seat float on a spacer (pressed during solder) | +0 / +0.1 | [E] |
| Spacer height (option S) | 1.25 ± 0.05 | requirement on the spacer |
| Tab flatness at the PIR | ± 0.1 | [E] IPC bow and twist over the 12 mm tab |
| Boss tip to outer face (mechanical) | ± 0.3 | **placeholder**; mechanical replaces it with the CAD/process value |

**Option M (non-operative; record only, lead ruling round 14).** A local face step: the
outer face around the opening at **z 28.25** (1.15 mm below the chin
face; the wall steps inward, inner surface ≈ z 27.05, clear of the lens
shoulder at z 25.0).

- Apex variation −0.3 − 0.1 = −0.4, +0.3 + 0.3 + 0.1 = +0.7; face ± 0.3.
- **Option M E nominal 1.85, worst 1.15 … 2.85** (would meet ≥ 1.0 and ≤ 3.0; not used).
- The window closes if mechanical's tolerance exceeds ± 0.45
  (1.1 + 2 t ≤ 2.0).
- Opening for an unclipped ±45° ray from the lens base edge (Ø 9.3 at the
  shoulder, z 25.0): Ø 9.3 + 2 × (28.25 − 25.0) = **Ø 15.8 at the stepped
  face**, and the step wall must stay outside the same cone up to the
  chin face: **Ø 18.1 at z 29.4** (0.65 mm each side inside the 19.4 band).
  A narrower opening clips the side field (accepted by UX if wanted for
  passer-by wakes; P-PIR1 measures).

**Option S (the only operative baseline, lead ruling round 14).** A required 1.25 ± 0.05 mm insulating TO-5 spacer
(3-hole, P.C.D. Ø 5.08; PA66 or FR-4; MPN at Gate 2b [unverified]) under
the PIR seat; the chin stays flat at z 29.4.

- Apex nominal z 31.35; variation −0.3 − 0.1 − 0.05 = −0.45,
  +0.3 + 0.1 + 0.1 + 0.05 = +0.55; face ± 0.3.
- **Option S E nominal 1.95, worst 1.20 … 2.80** (meets ≥ 1.0 and ≤ 3.0).
- Spacer range that keeps a window: 1.05 … 1.45 mm. The window closes if
  mechanical's tolerance exceeds ± 0.50 (1.0 + 2 t ≤ 2.0).
- Leads: 5.5 − 1.25 = 4.25 mm into the board, 2.65 mm past the 1.6 mm
  board's back face before trimming (solderable; trim to ≤ 1.5 mm in the
  tab region).
- Opening: shoulder at z 26.25, so Ø 9.3 + 2 × (29.4 − 26.25) =
  **Ø 15.6 at the chin face** (1.9 mm each side inside the band).
- Not costed: one spacer per unit, a few cents; BOM U36 assembly note
  (required spacer, MPN at Gate 2b).

**Opening:** minimum lens clearance Ø 9.7 (lens Ø 9.3 + 0.4, mechanical
§14.2 rule). The ±45° ray rule is geometry from the drawing, not a
Panasonic field-of-view claim; the 90° figure is from distributor
listings [unverified].

**Ruling (lead, round 14; reviewer #3 7659267802).** Option S is the
only operative board and chin baseline; option M is non-operative and
kept as a record. M and S are different builds (chin face and spacer),
not interchangeable details. Mechanical's real tolerance and the spacer
MPN are downstream acceptance items (§30.4).

**Bench.** P-PIR1 measures E on every built unit (depth gauge from the
face plane to the apex): pass 1.0 ≤ E ≤ 3.0 mm.

### 30.3 F6 coordinates (ruled ±31)

The ruled locations are now the only baseline in the contract outline
table (F-table B3, B17), the placement table (§6 B3, B17, B18) and here:

| Item | x | y | Note |
|---|---|---|---|
| PIR U36 centre | **+31** | −46.05 | B17 tab **x +25 … +37**, down to y −50.3 |
| ALS U-ALS (OPT3001) centre | **−31** | −46.05 target | B3 front face; final y at layout within −46.05 … −43.0 |
| ALS chin window (Ø 3) centre | **−31** | same as the ALS | follows the ALS, independent of the pinhole |
| SW1 and the underside pinhole | **−32** | tab tip, y −48.3 | unchanged |

Clearances (paper, §29.3): tab 3.8 mm from the sensor chamber
(x ≤ +21.2); tab 3.3 mm and PIR body 3.8 mm from the lower-right boss
keep-out (x ≥ +40.3); PIR 1.4 mm clear of the Ø 9 back-face zone at
(+38, −37). The superseded B17 x +24 … +36 / centre +30 remains only as
a record (§20.5). Mechanical's v1.3 B17/B18 rows (+30, −32) need the
same update in mechanical-concept (mechanical's file; handoff via the
lead). Final layout and drawing inspection: Gate 2b.

### 30.4 Mechanical handoff (option S)

| Item | Value |
|---|---|
| Exposure baseline | **option S only**; option M non-operative |
| Chin at the PIR | flat, outer face z 29.4, inner 28.2 (1.2 mm wall); no local face step |
| Spacer | **required**, 1.25 ± 0.05 mm insulating TO-5 spacer (material and MPN at Gate 2b) |
| PIR | centre (+31, −46.05); apex z 31.35 nominal; shoulder z 26.25 |
| Opening | ≥ Ø 9.7 at the lens; ≥ Ø 15.6 at the chin face (45° taper from the shoulder), inside the 19.4 mm band |
| Tolerance limit | boss tip to outer face at the PIR **≤ ±0.50** (E 1.00 … 3.00 at the limit) |
| Exposure | E ≥ 1.0 mm worst case, ≤ 3.0 mm; P-PIR1 measures every unit |

Mechanical-concept B17/B18 (+30 / −32) and its F10 rule "lens within
±0.5 mm of the face" need the matching update (mechanical's file; via
the lead). Contract §12 Q-M7 carries the same handoff.

**consistency.py** 6o checks the coordinates (no live +24 … +36 or
(+30, −46.05); PIR (+31, −46.05), ALS and window x −31, SW1/pinhole
x −32) in the contract F-table, §6 and here, and the exposure arithmetic
of options M and S (worst E within 1.0 … 3.0, the same values in the
contract and here), with planted controls.

## 31. CR-3 radar, applied (v0.9n, contract v0.9)

Applied from docs/cr3-radar.md revision 7 (approved #8 7678378510;
Stefan's scope on #8: radar only, PIR removed with no footprint and no
fallback). docs/cr3-radar.md is the record for the circuit (§1.2),
placement and radome (§2), detection (§3), power (§4), regulatory (§6),
firmware obligations (§7) and bench (§8); this section carries the parts,
the cost and the holds.

### 31.1 Parts

| Ref | Part | Price @1 / @10 / @100 (USD) | Stock (2026-12-13) | Alternate |
|---|---|---|---|---|
| U110 | **Acconeer A121-001-T&R** (A121 DS v1.8) | 15.66 / 11.66 / 9.70 (Mouser) | Mouser 24,427; Digi-Key 16,151; LCSC C5828704 237 | none (single source; deep stock) |
| U111 | **ST STM32L431CBU6** UFQFPN48 (DS11453 Rev 3) | 6.37 / 5.16 / 4.21 (Newark) | Newark 24,774; Avnet 1,544; LCSC C915967 39 | STM32L431CBT6 LQFP48 second footprint |
| U112 | TI TLV75518PDBVR (SBVS320D) | 0.54 / 0.373 / 0.29 (Mouser) | Mouser 7,122; LCSC 1,779 | multi-stocked |
| U113 | TI TCA9803DGKR (SCPS267B) | 1.29 / 0.938 / 0.751 (Digi-Key) | Digi-Key 5,427; Mouser 238; LCSC 315 | TCA9802DGKR (same pinout) |
| U114 | TI SN74LVC1T45DBVR | 0.082 / 0.082 / 0.066 (LCSC C7843) | LCSC 175k | — |
| U115 | TI TPS3808G01DBVR (SBVS050N) | 2.35 / 1.74 / 1.25 (Mouser) [verify price breaks] | Mouser 16,212 | TPS3808G01DBVT [verify stock] |
| U116 | SN74LVC1G11DBVR, existing BOM line 30 (qty 9 → 10) | existing | — | existing |
| U117 | SN74LVC1G74DCUR (VSSOP-8, on V_SYS; D = PRE̅ = V_SYS, CLK = RADAR_EN, CLR̅ = BRANCH_ON), existing BOM line 28 (qty 6 → 7) | existing | — | existing |
| Y110 | ECS-240-8-36-RWN-TR 24 MHz (ECX-2236) | 0.530 / 0.421 / 0.381 (Mouser) | Mouser 1,654; Verical 16,000 | YXC X322524MOB4SI [verify load C] |
| R117, R118 | 0.5 Ω / 0.2 Ω 0402 sense links | in MISC30 | — | — |
| MISC30 | ~24 radar passives (decaps, C_T 470 nF, pulls, links) | — / 0.40 / 0.25 [E] | — | — |
| MISC31 | Laird Eccosorb JCS-Next 1.5 mm -SA, die-cut (ABS-P; EM-ENXL-DS-10052022) | — / 2.00 / 1.00 [E] | price and ordering code by quote | none approved: V-0 required, or the absorber moves outside the enclosure-wall flame argument with flame-boundary evidence (H-CR3-ABS) |
| removed | U36 PIR and the option S spacer | — | — | none: no footprint, no fallback |

Signals: **GPIO56 = RADAR_EN** (out, 10 kΩ pull-down); **74HC165 byte 1
bit 7 = RADAR_WAKE** (via U114, 100 kΩ to GND); companion at I²C 0x52
via U113. EN_LDO = RADAR_EN ∧ RADAR_ARM ∧ RADAR_LATCH (U116; U115 RESET̅
= RADAR_ARM with MR̅ = RUN_ON_AC; U117 SN74LVC1G74DCUR: D = PRE̅ = V_SYS,
CLK = RADAR_EN, CLR̅ = BRANCH_ON).
GPIO57 and bit 5 stay with H-PFBIO. Spare GPIO stays 0.

### 31.2 Cost (bom_totals, variant E, the frozen estimator)

`hardware/power/cr3_radar.py` §8 computes the baseline from
`hardware/bom/history/bom-v0.8m-r3.csv` (byte copy of the a171309 BOM),
the patched model, and the live `bom-v0.csv` with the live
`bom_totals.py` constants (SMT joints E 660 → 850, THT 30 → 27), and
checks that the three agree (CR3-APPLY-SELFCHECK).

| Qty | Baseline all-in (a171309) | v0.9 all-in | Delta / unit |
|---|---|---|---|
| 1 | 1020.86 | **1048.47** | +27.61 |
| 2 | 603.19 | **617.00** | +13.81 |
| 10 | 394.03 | **400.24** | +6.21 |
| 100 | 295.39 | **301.74** | +6.35 |

Absorber sheet scenario (not in the totals): if MISC31 can only be bought
as a 305 × 305 mm sheet at about $250 [E] per build, the deltas become
+277.61 / +138.81 / +31.21 / +8.85. Models, not quotes; dated snapshots
are not procurement approval. The XE125 kit (≈ $121, Q-R1) is not in the
unit cost.

### 31.3 Holds (identical rows in §18.11 and contract §12a)

H-RAD (bench acceptance), H-RAD-REG (owner sign-off: Stefan's recorded
go-ahead before first RF operation of our boards), H-CR3-ISO
(Q-R10), H-CR3-FS (Q-R11), H-CR3-ABS (Q-R12).

### 31.4 Unverified [verify before layout]

A121 E-plane axis; STM32L431CBU6 boot (AN2606) and memory map for the
RSS build; Y110 load capacitance; TPS3808 price breaks; U66 fan-out with
U116; JCS-Next UL file; TPS61094 reverse block (BUF5-R3); PF RC and
LMR38020 EN-UVLO in the transfer model; IPC bow at the tab.

### 31.5 Handoffs

- hw-mechanical: B17 radar envelope, W1F, ABS-P pocket, `pir_*` CAD
  parameters and `section_CC_PIR` (mechanical-concept and `mechanical/`
  are theirs).
- hw-ux (CR-3 wording change): ux-direction §3.3 approach rule, marked
  superseded by CR-3 in that document; hw-ux is rewriting it to
  "≤ 1.5 m, in front only (radar WAKE)".
- hw-firmware (#5): FW-RADAR-REG/EN/ACF/L5/AVG/WAKE/PRES/CAL/I2C/UPD,
  FW-COMP, FW-PIR-MIGRATE (CR-3 migration; docs/cr3-radar.md §7).

### 31.6 Fallback D: priced, not buildable

The radar BOM rows are variant `all` **for pricing only**: the D column in
bom_totals includes them so a D revival isn't under-costed. That does not
make D buildable with the radar. U112 is fed from VBUCK on the sensed side
of R90, and R90 and U90 (the BRANCH_ON switch) are **E-only**; the radar
off-paths (U115 MR̅ = RUN_ON_AC, U116, U117 CLR̅ = BRANCH_ON) and the
REST/VA/AC-fail evidence in docs/cr3-radar.md §4 are E's. **D revival is
held** until D's equivalent radar supply point, off-paths (shed clear,
AC-fail, first-second hold-off) and power evidence are written and reviewed.
GPIO39 = RADAR_EN in the §4 D map is a pin reservation only.
No PIR in any variant (CR-3).
