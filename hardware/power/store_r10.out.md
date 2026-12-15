`store_r10.py` round 10, imports `store_upsize.py` (round 9) and replaces the protection, permits, leakage and path. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified.

## 0. Candidate parts: LCSC / JLC stock snapshot

From `store_stock.json` (fetched 2026-12-14 20:53 Pacific, 2026-12-15 04:53 UTC; listings, not quotes).

| LCSC | MPN | Role | LCSC stock | JLC stock | Price (qty: USD) | Fit |
|---|---|---|---|---|---|---|
| C3682295 | S-82A1ABT-I6T1U | integrated protector (cand. 1) | 0 | 0 | 1: 0.378, 200: 0.146 | VCU 3.715-3.777 / VDL 2.340-2.455: fits; no stock |
| C22375648 | HY2112-HB | integrated protector (cand. 2) | 0 | 0 | 1: 10.383, 10: 8.968 | VCU 3.625-3.675 / VDL 2.45-2.55: fits OV; VDL truncates reserve; no stock |
| C2876297 | BQ29706DSER | integrated protector (cand. 3) | 5102 | 5102 | 1: 0.521, 10: 0.430 | OVP 3.85 V > 3.80 V rated: fails |
| C168763 | HY2112-AB | LFP protector (ref.) | 4185 | 4188 | 5: 0.128, 50: 0.100 | VDL 2.05-2.15 V < 2.20 V: fails |
| C168764 | HY2112-CB | LFP protector (ref.) | 15505 | 17534 | 5: 0.131, 50: 0.104 | VDL 2.05-2.15 V < 2.20 V: fails |
| C47326420 | HT2122ARTZ | LFP protector (ref.) | 405 | 406 | 5: 0.188, 50: 0.147 | OV 3.65 / UV 2.0 V < 2.20 V: fails |
| C33002 | TPS3700DDCR | layer A window (selected) | 10485 | 10483 | 1: 1.526, 10: 1.279 | resistor-set; VIT+ 396-404 mV; fits by design |
| C2868382 | TLV6700DDCR | layer B window (selected) | 819 | 819 | 1: 1.949, 10: 1.753 | resistor-set; VIT+ 396-404 mV; fits by design |
| C21426 | AO8810 | FET pair A and B (selected) | 11290 | 11290 | 5: 0.273, 50: 0.214 | 20 V common-drain dual N, 20 mOhm @ 4.5 V |
| C2830320 | FS8205A | FET pair alternate | 127780 | 127774 | 10: 0.050, 100: 0.038 | 20 V common-drain dual N |
| C96676 | DMG1013T-7 | CHG level shift P-FET | 314700 | 319743 | 10: 0.069, 100: 0.056 | VGS(th) -0.5..-1.0 V |
| C20512 | DMG1012T-7 | CHG level shift N / Q_CE / interlock | 32710 | 41501 | 10: 0.074, 100: 0.059 | VGS(th) 0.5..1.0 V |
| C2942216 | BQ25173DSGR | charger (kept) | 55 | 118 | 1: 7.943, 10: 6.876 | CV <= 3.411 V by FB; OCP 0.9-1.1 A latched |
| C7587833 | TPS22950CDDCR | discharge port (kept) | 4623 | 4824 | 1: 0.721, 10: 0.579 |  |
| C2845237 | TPS63802DLAR | store converter (kept) | 30350 | 30683 | 1: 0.969, 10: 0.818 |  |
| C2867856 | TLV7042DDFR | NTC window (kept) | 0 | 0 | 1: 0.869, 10: 0.849 |  |
| C255493 | RS8907XF | NTC window, LCSC-stocked alternate [U] | 510 | 512 | 5: 0.282, 50: 0.200 | not datasheet-checked |
| C209896 | B57861S0103F040 | NTC (kept) | 10532 | 10532 | 1: 0.484, 10: 0.375 |  |
| C37593 | ADS1115IDGSR | readback ADC (kept) | 58504 | 59293 | 1: 1.195, 10: 1.048 |  |
| C47546 | BAT54S,215 | permit pump | 454440 | 456985 | 20: 0.018, 200: 0.014 |  |
| C37704 | BAT54C,215 | WDO clamp | 331450 | 376776 | 50: 0.014, 500: 0.011 |  |
| C3166327 | 3403.0168.11 | F1 pack fuse (selected) | 0 | 0 | 1: 1.012, 200: 0.392 | 1.6 A T, 200 A @ 63 V |
| C2692009 | S6125-H-1.6A | F1 LCSC-stocked alternate [U] | 1000 | 1004 | 5: 0.160, 50: 0.129 | 50 A @ 125 V; I2t not checked |
| C22396318 | SETfuse B0 | TCO1/TCO2 (selected) | 625 | 625 | 5: 0.073, 50: 0.072 | opens 73 +-2 C, Th 53 C, 3 A |
| C3032532 | SETfuse B18 | TCO alternate | 2415 | 2415 | 5: 0.133, 50: 0.104 | opens 81 +-2 C: above the 70 C cell rating |

## 1. Layer A and layer B thresholds (TPS3700 / TLV6700, 0.1 % strings)

String cell+ −R1− INA+ −R2− INB− −R3− cell−; UV latch R_fb from OUTA to INA+ (OUTA pull-up 220 k 1 % from the layer's VDD node). Corners: R ±0.1 %, R_fb ±1 %, R_pu ±1 %, I(INA+) ±25 nA, I(INB−) ±15 nA, VIT+ 396–404 mV, VIT− 387–400 mV (−40…125 °C) [S/C]. UV trips on VIT− with OUTA high; it releases on VIT+ with OUTA low (R_fb to cell−).

| Layer | R1 | R2 | R3 | R_fb | string µA @3.0 V | UV trip V (min/nom/max) | UV release V | OV trip V | OV release V |
|---|---|---|---|---|---|---|---|---|---|
| A (TPS3700) | 422 k | 25.5 k | 49.9 k | 3.3 M | 6.03 | 2.302 / 2.366 / 2.418 | 2.643–2.737 | 3.564 / 3.625 / 3.686 | 3.483–3.650 |
| B (TLV6700) | 432 k | 30.1 k | 53.0 k | 6.2 M | 5.82 | 2.253 / 2.316 / 2.367 | 2.463–2.552 | 3.620 / 3.682 / 3.744 | 3.538–3.707 |

| Check (HSH1840 window 2.20–3.80 V) | Value | Limit | Pass |
|---|---|---|---|
| OV_B max ≤ rated max | 3.744 V | ≤ 3.80 | ✓ |
| OV_A max ≤ 3.70 (A, with BQ25173 CV, normally acts first) | 3.686 V | ≤ 3.70 | ✓ |
| OV_A min − float max (no nuisance at float) | 0.154 V | ≥ 0.15 V | ✓ |
| OV_B min − float max (no nuisance at float) | 0.210 V | ≥ 0.15 V | ✓ |
| UV_A min ≥ rated min | 2.302 V | ≥ 2.20 | ✓ |
| UV_B min ≥ rated min | 2.253 V | ≥ 2.20 | ✓ |
| V_END burst-min terminal − UV_A max (no nuisance) | 0.082 V | > 0.05 V | ✓ |
| V_END burst-min terminal − UV_B max (no nuisance) | 0.133 V | > 0.05 V | ✓ |
| UV_A hysteresis min (release min − trip max) | 0.225 V | ≥ 0.20 V (ESR rebound ≤ 0.14 V) | ✓ |
| UV_B hysteresis min (backup: a hiccup is bounded, see text) | 0.096 V | > 0 V | ✓ |
| Restart: UV_B release max (one body diode, A overridden) | 2.552 V | ≤ 2.553 | ✓ |
| Override off-level: DSG_A gate with OUTA low at UV_A release max | 0.251 V | < VGS(th) min 0.4 | ✓ |
| Restart: UV_A release max below float min | 2.737 V | < 3.330 | ✓ |

INA+ filter: C 47 nF C0G with R_th A 64 k → τ 3.0 ms (noise only; the firmware cut-off keeps legitimate bursts above UV_A max, row above). Comparator propagation is µs-class [S Fig.]; no timing proof is needed inside a layer (ruling).

**Fail-to-trip on supply loss (each layer).** Gate pull-ups come from the layer's own filtered VDD node: VDD trace or R_VDD open, or C_VDD short → pull-ups dead → DSG and CHG gates fall to their sources → layer OFF. VDD below UVLO (1.3–1.7 V): OUTA driven low → DSG OFF [S]; OUTB Hi-Z → CHG left ON (only reachable with the cell below 1.7 V, i.e. already below the rated window; charging a dead cell is then allowed through the DSG body diode — service condition FW-LOW, unchanged). GND (Kelvin cell−) trace open: outputs undefined → that layer may stay ON; the other layer is intact (FMEA).

**Gate references (why the level shift).** Pairs are common-drain (sources at the ends). DSG_A source = cell−, DSG_B source = M: both driven directly from OUTA (pull-up to VDD, sink to cell−); when a DSG FET is commanded off, the node on its far side can only rise (discharge-direction block), so VGS ≤ 0 holds. CHG_A source = M and CHG_B source = GND sit **below** cell− while a charger pushes current, so OUTB cannot turn them off directly (VGS = cell− − M > 0). Each CHG gate therefore has a 220 k pull-up to VDD and a level shift: OUTB low → Q_P (DMG1013T, source VDD) on → Q_M (DMG1012T, source = M for A, GND for B; 1 M gate pull-down to its source) on → CHG gate = its source → off. Q_M VGS ≥ the cell voltage (≥ 2.2 V) ≫ VGS(th) max 1.0 V.

## 2. Path resistance and the Must

Discharge path = 4 × AO8810 (VGS = terminal − 0.24 V, ×1.15 at 45 °C) + F1 max 187.5 mΩ + TCO1 10 mΩ [U] + copper 10 mΩ + TPS22950 RON max. Round 9 had R3 33 mΩ + CSD83325L pair.

| Terminal V | 4 FETs mΩ | path mΩ (round 10) | path mΩ (round 9) |
|---|---|---|---|
| 3.40 | 98.6 | 364.8 | 312.0 |
| 3.00 | 102.8 | 379.8 | 326.8 |
| 2.60 | 110.4 | 398.1 | 342.7 |
| 2.57 | 111.4 | 399.9 | 344.5 |

Charge path (4 FETs at VGS 3.0 V − loss + F1 + TCO1 + TCO2 + copper): **320.3 mΩ** (round 9 255.8 mΩ).

**Store backlight cap re-derived (`store_cap(0.80)`, 30 s refill scan): 265 cd/m²** (≥ 250: inside the UX pre-accepted range).

Must, EOL, no rise credit, ACT at 1.232 W, BT1 refill trajectory (**1 s scan**) + ramps; pass = ≥ 15 min + 60 s.

| Backlight | η | Room °C | min | margin s | over +60 s | pass |
|---|---|---|---|---|---|---|
| 300 cd/m² | 0.85 | 15 | 15.1 | +5.8 | -54.2 | ✗ |
| 300 cd/m² | 0.85 | 25 | 18.8 | +226.6 | +166.6 | ✓ |
| 300 cd/m² | 0.80 | 15 | 13.8 | -72.4 | -132.4 | ✗ |
| 300 cd/m² | 0.80 | 25 | 17.5 | +149.1 | +89.1 | ✓ |
| 275 cd/m² | 0.85 | 15 | 16.7 | +104.5 | +44.5 | ✓ |
| 275 cd/m² | 0.85 | 25 | 20.8 | +346.5 | +286.5 | ✓ |
| 275 cd/m² | 0.80 | 15 | 15.5 | +28.5 | -31.5 | ✗ |
| 275 cd/m² | 0.80 | 25 | 19.3 | +255.8 | +195.8 | ✓ |
| 265 cd/m² **cap** (1 s scan) | 0.85 | 15 | 17.5 | +149.4 | +89.4 | ✓ |
| 265 cd/m² **cap** (1 s scan) | 0.85 | 25 | 21.7 | +400.4 | +340.4 | ✓ |
| 265 cd/m² **cap** (1 s scan) | 0.80 | 15 | 16.1 | +64.4 | +4.4 | ✓ |
| 265 cd/m² **cap** (1 s scan) | 0.80 | 25 | 20.1 | +305.9 | +245.9 | ✓ |
| 250 cd/m² | 0.85 | 15 | 18.8 | +226.7 | +166.7 | ✓ |
| 250 cd/m² | 0.85 | 25 | 23.2 | +493.0 | +433.0 | ✓ |
| 250 cd/m² | 0.80 | 15 | 17.3 | +136.5 | +76.5 | ✓ |
| 250 cd/m² | 0.80 | 25 | 21.6 | +395.5 | +335.5 | ✓ |

**Must at the cap (265 cd/m²), worst room, 1 s scan: η 0.80 +64.4 s; η 0.85 +149.4 s** (round 9 at 265 cd/m²: +74.2 / +159.2 s, 1 s scan, review point 7).

**Should (5 °C room, 10 min), at the cap, η 0.80 / 0.85:**

| η | min | margin s |
|---|---|---|
| 0.80 | 12.9 | +173 |
| 0.85 | 14.1 | +247 |

## 3. Recharge (a)/(b)/(c) with the round-10 path and permit timing

Permit timing in the rest protocol: T_OBS = t_off max 207 ms + 10 ms read = 217 ms; T_REGRANT = n_on 7 × 12.5 ms + 50 ms = 138 ms; duty 57.65/60. Body-diode charging (VSD ≤ 1.0 V) up to UV_A release max 2.367 V.

Cadence: 60 s.

| Room °C | Cell °C | Life | session-end OCV | (a) raw / scored min | (b) raw / scored | (c) raw / scored | margins s | pass |
|---|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 2.912 | 1.0 / 2.0 | 45.0 / 48.0 | 23.0 / 24.0 | 598 / 718 / 1258 | ✓ |
| 25 | 25 | new-max | 3.123 | 1.0 / 2.0 | 50.0 / 53.0 | 39.0 / 40.0 | 598 / 418 / 298 | ✓ |
| 25 | 27.0 | eol | 2.912 | 1.0 / 2.0 | 45.0 / 48.0 | 23.0 / 24.0 | 598 / 718 / 1258 | ✓ |
| 25 | 27.0 | new-max | 3.123 | 1.0 / 2.0 | 50.0 / 53.0 | 39.0 / 40.0 | 598 / 418 / 298 | ✓ |
| 15 | 15 | eol | 2.861 | 6.0 / 7.0 | 44.0 / 47.0 | 24.0 / 25.0 | 298 / 778 / 1198 | ✓ |
| 15 | 15 | new-max | 3.102 | 1.0 / 2.0 | 50.0 / 53.0 | 42.0 / 43.0 | 598 / 418 / 118 | ✓ |
| 15 | 17.0 | eol | 2.872 | 5.0 / 6.0 | 45.0 / 48.0 | 24.0 / 25.0 | 358 / 718 / 1198 | ✓ |
| 15 | 17.0 | new-max | 3.107 | 1.0 / 2.0 | 50.0 / 53.0 | 42.0 / 43.0 | 598 / 418 / 118 | ✓ |

Worst margins: (a) 298 s, (b) 418 s, (c) 118 s (all ≥ 60 s). (c) counts from BT1 READY; BT1 READY worst 19.87 min (unchanged). Double-empty start → store V5 ≤ 62.9 min (info). One READY loss adds ≤ 75 s → (c) +43 s.

5 °C room + 2 K: window B enabled, cut-off → V5 26.0 min (NTC window unchanged: 3.01 °C guaranteed off, 5.57 °C guaranteed on, Q-L1).

**Restart after a UV trip (round 10 fix).** Layer A: while the CHG permit is granted, Q_OA (gate = Q_CE gate node) turns Q_PA on and Q_PA drives DSG_A to VDD_A; OUTA reaches the gate through R_SA 22 k, so the override wins (≤ 124 µA from VDD_A, only while charging). With OUTA low and no override the gate sits at ≤ 0.25 V (< VGS(th) min 0.4 V). The override cannot discharge the cell: the CHG and DISCH consumer gates are cross-clamped (interlock), so with the CHG permit up the port and the store converter are off; a fault that defeats the interlock is covered by layer B's UV. Layer B: no override; a dead cell charges through the DSG_B body diode until UV_B release (max 2.552 V): V_PRE min 3.678 − 2.552 − VSD 1.0 (1 A rating, conservative) = 0.126 V across BQ25173 RON + path + ESR → ≥ 56 mA at the release point (OK vs 50 mA); diode loss ≤ 192 mW. The first round-10 draft (R_fb latch on both layers, release 2.737 V through two body diodes) could not restart; this is the fix. UV_B hysteresis is small (backup only): a stuck load after an A failure gives a bounded hiccup — each on-period ends when the loaded terminal reaches UV_B trip, so the OCV stays ≥ UV_B min ≥ 2.20 V (self-discharge aside). No retry timer. Float headroom V_PRE min − float max = 0.268 V ≥ VSLEEP 0.255 V.

## 4. Short-circuit and soft faults in the PACK+ zone (layer B fuse/TCO; layer A UV sag)

PACK+ zone = F1/TCO1 output → TPS22950 IN and the TCO2 → PACK+ charger feed (copper only, kept small: L10-2). Faults behind the port are limited by TPS22950 ILIM 1.09–1.81 A (A). F1 Schurter UMT 250 T 1.6 A, I²t melt 5.89 A²s at 10 In, breaking 200 A @ 63 V [S]. Clearing: I ≥ 10 In → t ≤ I²t/I² [S/C]; 2 In ≤ I < 10 In → ≤ 120 s (UL 248-14 200 % rating) [S]; I < 2 In → not credited.

Key: **U** terminal < UV_A min → pair A off at once; **F** fuse clears (time); **E** energy-bounded: cell drains to UV_A (time at constant I, C new max) with I²R_f at the fault site; TCO2/TCO1 bound temperature.

| Cell | V0 | R_f 0 Ω | R_f 0.05 Ω | R_f 0.1 Ω | R_f 0.3 Ω | R_f 0.5 Ω | R_f 1 Ω | R_f 1.5 Ω | R_f 2 Ω | R_f 3 Ω | R_f 5 Ω |
|---|---|---|---|---|---|---|---|---|---|---|---|
| new, ESR 0.5×max [E] | 3.411 | F 8 ms | F ≤ 120 s | F ≤ 120 s | F ≤ 120 s | F ≤ 120 s | E 7 min, 6.47 W | E 9 min, 5.15 W | E 12 min, 4.24 W | E 17 min, 3.13 W | E 26 min, 2.04 W |
| new, ESR 0.5×max [E] | 2.500 | U | U | F ≤ 120 s | F ≤ 120 s | E 0 min, 4.26 W | E 1 min, 3.40 W | E 1 min, 2.72 W | E 1 min, 2.25 W | E 2 min, 1.66 W | E 3 min, 1.09 W |
| new, ESR max | 3.411 | U | F ≤ 120 s | F ≤ 120 s | F ≤ 120 s | F ≤ 120 s | E 7 min, 6.14 W | E 9 min, 4.96 W | E 12 min, 4.12 W | E 17 min, 3.06 W | E 27 min, 2.01 W |
| new, ESR max | 2.500 | U | U | U | U | E 0 min, 3.93 W | E 1 min, 3.23 W | E 1 min, 2.62 W | E 1 min, 2.19 W | E 2 min, 1.63 W | E 3 min, 1.08 W |
| EOL 25 °C | 3.411 | U | F ≤ 120 s | F ≤ 120 s | F ≤ 120 s | F ≤ 120 s | E 7 min, 5.56 W | E 10 min, 4.61 W | E 12 min, 3.89 W | E 17 min, 2.94 W | E 27 min, 1.96 W |
| EOL 25 °C | 2.500 | U | U | U | U | U | U | E 1 min, 2.44 W | E 1 min, 2.06 W | E 2 min, 1.57 W | E 3 min, 1.05 W |
| EOL 15 °C | 3.411 | U | U | U | F ≤ 120 s | F ≤ 120 s | E 8 min, 4.98 W | E 10 min, 4.24 W | E 13 min, 3.64 W | E 17 min, 2.80 W | E 27 min, 1.90 W |
| EOL 15 °C | 2.500 | U | U | U | U | U | U | U | U | E 2 min, 1.49 W | E 3 min, 1.02 W |
| EOL 5 °C | 3.411 | U | U | U | U | E 6 min, 4.34 W | E 8 min, 4.23 W | E 11 min, 3.75 W | E 13 min, 3.29 W | E 18 min, 2.61 W | E 28 min, 1.82 W |
| EOL 5 °C | 2.500 | U | U | U | U | U | U | U | U | U | E 3 min, 0.97 W |

**Residual (E) band:** R_f 0.5–5 Ω, I ≤ 2.95 A, ≤ 6.47 W at the site, ≤ 28 min to UV_A (C new max). Inside the PACK+ zone the site sits next to TCO1/TCO2 (B0 opens 71–75 °C): temperature bound = TCO open + gradient [E; bench B-T10]. Same class as the ruling's F6 band; lead question Q10-2.

Hard short peak (new cell, ESR 0.5 × DC max [E], cold FETs/fuse min): **27 A** ≤ F1 breaking 200 A ✓; ≤ AO8810 IDM [S 30 A class pulsed: check X-IDM] for ≤ 8 ms; cell Isc 54.3 A [S].

**Charger into a PACK+ short (F6):** BQ25173 CC ≤ 192 mA (OCP 0.9–1.1 A latched not reached), ≤ 0.75 W at the site; bounded by TCO2 (in the feed, inside the zone, opens 71–75 °C) [E temperature gradient: B-T10]; the permit drops /CE within t_off on a hang; firmware PACK+ stop not credited.

## 5. Permits (functional; fail-off ≤ 500 ms at the consumer)

Per direction: GPIO (software toggled, period 8.3–12.5 ms) → C_c 47 nF C0G → BAT54S → hold C_h 100 nF C0G ∥ R_b 1.5 M ∥ (R_s 100 k + R_pd 2.2 M) → consumer gate = hold × 0.957. GPIO55 = CHG, GPIO54 = DISCH.

| Quantity | Value | Basis |
|---|---|---|
| Steady hold, slow corner (V_SYS 3.0 V, VOH −0.1, 2 × VF 0.37) | 1.67 V peak, 1.46 V trough → gate 1.40 V | [C] |
| Steady hold, fast corner | 3.10 V | [C] |
| n_on (gate trough > highest VIH + 0.2 V) | 7 edges, t_on ≤ 88 ms | [C] |
| Fail-off to BQ25173 /CE via Q_CE (DMG1012T, VGS(th) 0.5-1.0 V) (gate < 0.5 V) | 173 ms | [C/S] |
| Fail-off to TPS22950 ON (VIL 0.35 / VIH 1.0 V) (gate < 0.35 V) | 207 ms | [C/S] |
| Fail-off to TPS63802 EN (falling 0.97 min / rising 1.13 max) (gate < 0.97 V) | 109 ms | [C/S] |
| **Fail-off bound (stuck, stale or missing command)** | **207 ms ≤ 500 ms** | [C] |
| Single fault: R_b open / R_pd open | 523 / 348 ms | [C] functional |
| GPIO stuck high or low (DC) | C_c blocks DC → hold decays as above | topology |
| Boot glitch: one edge at the fast corner | gate +1.18 V → enable ≤ 117 ms | [C] harmless (layers independent) |
| WDO asserted (TPS3430, stub B) | holds clamped ≤ 0.21 V (BAT54C at ≤ 21 µA pump current) < 0.35 V | [E: BAT54 VF at 20 µA; B-P1] |
| Power-up, brownout, power-down | ESP32 GPIOs Hi-Z with 100 k pad pull-downs → no edges → holds 0 / decaying; any hold charge expires ≤ t_off | topology |
| Fresh request after reset / WDO release | only new edges charge the hold; no DC path can hold a grant | topology |
| Interlock (both requested) | Q_ILD (gate = CHG hold) clamps the DISCH consumer gate; Q_ILC (gate = DISCH hold) clamps Q_CE: both off once either hold ≥ 1.0 V | [S DMG1012T VGS(th) ≤ 1.0 V] |
| Break-before-make | firmware T_HANDOFF 2 s ≥ t_off; a firmware fault can overlap ≤ the 1.0 → 0.35 V decay (101 ms) | [C] functional |

## 6. FMEA (per part / net; single fault across the layers)

| Part / net | Fault | Layer A | Layer B | Coverage after the fault | Blocker |
|---|---|---|---|---|---|
| cell+ tab -> F1 -> TCO1 -> PACK+ | F1 short (wrong part / bridged) | intact | fuse lost; TCO1 + OV/UV intact | H1/H2 A+B; H3 A UV-sag + TCO1/TCO2; H4 TCO1 | no |
| F1 | open | — | — | store lost (safe); firmware FW-LOW | no |
| TCO1 (B0 on the can) | short / welded | intact | TCO lost; fuse + OV/UV intact | H4: A NTC window (charge) + BQ25173 TSHUT; H3 fuse | no |
| TCO1 | open / nuisance | — | — | store lost (safe) | no |
| TCO2 (B0, charger feed, PACK+ zone) | short | intact | zone TCO lost | F6 band: BQ25173 CC <= 192 mA, OCP; TCO1 | no |
| cell- Kelvin trace A (U_A GND) | open | U_A floats: outputs undefined -> A may stay ON | intact (own trace) | B OV/UV; fuse | no |
| cell- Kelvin trace B (U_B GND) | open | intact | U_B undefined -> B may stay ON | A OV/UV; fuse | no |
| cell+ / VDD_A trace or R_VDD_A | open | VDD_A lost -> pull-ups (from VDD_A) lost -> DSG_A, CHG_A gates fall: A trips OFF | intact | fail-to-trip (store off) | no |
| C_VDD_A | short | VDD_A = 0 -> A trips OFF; R_VDD_A 1 k limits 3.8 mA | intact | fail-to-trip | no |
| U_A TPS3700 | OUTA stuck Hi-Z (UV lost) | UV_A lost | UV_B intact | H2 by B | no |
| Override Q_OA (DMG1012T) / Q_PA (DMG1013T) | D-S short (DSG_A forced on) | UV_A lost | UV_B intact | H2 by B | no |
| Override Q_OA / Q_PA / R_gPA | open | no override: restart needs A release via two diodes (store may not recharge: FW diag) | intact | safe (store off) | no |
| R_SA | short | override fights OUTA directly; OUTA sink wins only if Q_PA off -> override lost or UV_A lost | intact | H2 by B | no |
| CHG permit stuck on + interlock fault (two faults) | — | UV_A overridden, port on | UV_B intact | H2 by B (double fault, info) | no |
| U_A TPS3700 | OUTB stuck Hi-Z (OV lost) | OV_A cut lost; BQ25173 CV intact | OV_B intact | H1 by BQ25173 CV (A) + B | no |
| U_A TPS3700 | an output stuck low | A off (store lost) | — | safe | no |
| String A R1/R2/R3, R_fb_A, C_INA_A | open / short / drift | UV_A or OV_A shifted, possibly lost | intact | B + BQ25173 CV | no |
| Q_P_A (DMG1013T) / Q_M_A (DMG1012T) | D-S short (Q_M_A) | CHG_A held off (charge lost) | — | safe; store does not charge (FW diag) | no |
| Q_P_A / Q_M_A | open | OV_A cut lost; BQ25173 CV intact | OV_B intact | H1 by CV + B | no |
| AO8810 pair A | D-S short (either FET) | that cut lost | pair B intact | H1/H2 by B; H3 fuse | no |
| AO8810 pair A | G-S short / open | FET off (store lost) or stays per pull-up | intact | safe / B | no |
| node M (between pairs) | short to cell- | pair A bypassed | pair B intact | B | no |
| node M | short to GND | intact | pair B bypassed | A | no |
| cell- to GND (both pairs bypassed) | bridge | pair A bypassed | pair B bypassed | **both cuts lost**; H1 still by BQ25173 CV, H3 by F1/TCO1; H2 by firmware only | **excluded by layout rule L10-1** (cell- and GND never adjacent: M island between, >= 0.5 mm, no shared via field) -> lead ruling Q10-4 |
| U_B TLV6700 / string B / Q_P_B / Q_M_B / pair B / VDD_B | as the A rows | intact | as A rows | A covers | no |
| BQ25173 | pass FET short (OUT = V_PRE) | CV lost; OV_A trips CHG_A | OV_B trips CHG_B | H1 by both comparators; V_PRE <= 3.90 V | no |
| BQ25173 FB divider | open / short | CV wrong (high) -> OV_A cut | OV_B cut | H1 by A comparator + B | no |
| BQ25173 ISET | short | OCP 0.9-1.1 A latched | fuse (In 1.6 A) not needed | H3 by A | no |
| TPS61023 (V_PRE) | FB open: output high | BQ25173 VIN OVP / CV; OV_A | OV_B | H1 | no |
| NTC / TLV7042 window | stuck 'OK' | cold/hot charge inhibit lost | no cold block in B | H5: room >= 0 C (Stefan), 0.43 C charge rate [E]; hot: TCO1 (73 C) | no (Q10-5) |
| Q_CE (DMG1012T) | D-S short | /CE low: charger ON (permit lost) | intact | A CV/OV + B (permit is not a protection layer) | no |
| Permit pump C_c | short | permit follows GPIO DC: stuck command no longer fails off; WDO clamp still acts | intact | functional only | no |
| Permit hold R_b / R_pd | open | fail-off slower (table) | intact | functional only | no |
| TPS22950 (port) | short / ILIM lost | downstream OC lost | fuse | H3 by B fuse (>= 2 In) and UV-A sag | no |
| PACK+ to GND (zone short) | initiating fault | UV_A if the sag reaches it | F1 clears (I >= 2 In), TCO1/TCO2 | H3 (see fault table) | no (Q10-2 residual band) |
| Readback (CELL+_S, CELL-_S, M_S, PACK+) | divider short | 1 M dividers: <= 3.8 uA, no control path | same | none (input-only) | no |

36 rows; single faults that defeat both layers: **1** (the cell−/GND bridge, excluded by layout rule L10-1 pending the lead's ruling Q10-4). Common elements reviewed: cell tabs (separate Kelvin traces per layer), packages (none shared), supplies (separate RC from separate traces), references (two parts; same TI 400 mV architecture — systematic diversity limited, stated), readback (input-only dividers, no control path).

## 7. Quiescent draw and install-by

| Item | µA | Basis |
|---|---|---|
| HSH1840 leakage bound (72 h value) | 70.00 | S ELX1491 |
| U_A TPS3700 IDD max | 13.00 | S SBVS190 7.5 |
| U_B TLV6700 IDD max | 13.00 | S SBVS238 7.5 |
| String A at 3.0 V (+ R_fb/R_pu branch) | 6.88 | C |
| String B at 3.0 V (+ R_fb/R_pu branch) | 6.29 | C |
| 4 AO8810 gates, IGSS at 3 V through 220 k pull-ups | 4.00 | E (spec 10 uA at 8 V: X-IGSS) |
| Level shifts: DMG1013T + DMG1012T IDSS x 2 | 0.40 | S/E |
| BQ25173 IQ_OUT max (charger off) | 0.80 | S SLUSDY6 |
| TPS22950 ISD max 25 C | 0.40 | S SLVSFJ2B |
| TPS63802 ISD | 0.60 | S SLVSEU9D |
| Sense dividers CELL+_S, CELL-_S, PACK+ (3 x 1.7 uA) | 5.10 | E design |
| M_S divider (new, node M on a spare ADS7953 channel) | 1.70 | E design |
| Split-rail clamp leakage (unpowered 3V3) | 3.40 | C/E round 9 |
| **Total (cell + board)** | **125.6** | round 9: 116.5 |

Ship 2.95 ± 0.05 V (worst 2.90), C new min × cold(0 °C) = 510 F, stored 0–25 °C. To UV_A max 2.418 V: **22.6 days**. After the trip OUTA sinks the pull-up + R_fb (+11.4 µA; B adds 10.6 µA when it trips): to 2.20 V ≥ **31.4 days** total (bound, both trip currents from UV_A). **Install-by stays 21 days** (conditional, unchanged conditions; calculated 22.6 ≥ 21). A unit past UV_A restarts when the firmware grants CHG (A overridden; B charges through one body diode, §3) down to 2.20 V; below that FW-LOW → service.

## 8. Part count (protection + permits + readback, same scope as round 9's 122 + 7 core + 10 readback = 139)

| Block | Parts | Count |
|---|---|---|
| Layer A | U_A TPS3700, R1_A, R2_A, R3_A, R_fb_A, C_INA_A, R_VDD_A, C_VDD_A, R_pu OUTA_A (DSG_A gate), R_pu OUTB_A (Q_P_A gate), Q_P_A DMG1013T, Q_M_A DMG1012T, R_gM_A 1 M, R_pu CHG_A 220 k, Q_A AO8810, Q_OA DMG1012T (override), Q_PA DMG1013T (override), R_gPA 1 M, R_SA 22 k | 19 |
| Layer B | U_B TLV6700, R1_B, R2_B, R3_B, R_fb_B, C_INA_B, R_VDD_B, C_VDD_B, R_pu OUTA_B, R_pu OUTB_B, Q_P_B DMG1013T, Q_M_B DMG1012T, R_gM_B 1 M, R_pu CHG_B 220 k, Q_B AO8810, F1 3403.0168, TCO1 B0, TCO2 B0 | 18 |
| Permits | R_pad C 100 k, C_c C, D_C BAT54S, C_h C, R_b C, R_s C, R_pd C, R_pad D 100 k, C_c D, D_D BAT54S, C_h D, R_b D, R_s D, R_pd D, D_W BAT54C (WDO clamp), Q_ILC DMG1012T, Q_ILD DMG1012T, Q_CE DMG1012T, R_CE 4.7 k | 19 |
| Readback | R_M top 1 M, R_M bottom (M_S divider), R_CEr 100 k (/CE → U150 bit) | 3 |
| **Total** | | **59** (round 9 same scope 139; round 8 basis 84) |

Removed: S-82A1ABT + R1/C1/R2, R3 33 mΩ, CSD83325L, BST2/UVK/LOT-S/LOT-I comparators and strings, kill chain (Q_K1/Q_K2, T1/T2, reservoirs), hold/retry (AUP1G74, R_H/C_H), TPS3831 ×2, AUP logic ×12, TLV3011B ×2, DMN63D8LDW ×4, U150/ADS1115 gate-node readback series parts. Kept and not counted (same as round 9): BQ25173, TPS61023, TPS22950, TPS63802, NTC + TLV7042 window, Q_NTC, ADS1115, ADS7953.

## 9. Summary line

cap 265 cd/m²; Must η 0.80 +64.4 s, η 0.85 +149.4 s; recharge worst (a) 298 s, (b) 418 s, (c) 118 s; quiescent 125.6 µA; install-by calc 22.6 d (stated 21); parts 59.
