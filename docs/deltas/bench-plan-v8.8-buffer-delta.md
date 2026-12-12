# bench-plan v8.8 delta: line cap and UI buffer (issue #6, proposed, rev 2)

This delta is proposed by hw-electronics and has not been applied. It builds
on the v8.7 delta. All tests are on an isolated, current-limited bench
supply with a human operator (bench-plan §1). No field equipment is
involved. Nothing here is authorised to run until Stefan approves the
revision and test scope. **All tests are at 60 Hz; 50 Hz is unsupported and
not tested.** Rev 2 applies the fold-in (energy-buffer v0.2,
parts-selection v0.6 §16).

| ID | Test | Procedure | Pass | Stop |
|---|---|---|---|---|
| P-CAP1 | Throttle set point | Variac 17.5 / 24 / 33 VAC, 60 Hz. Backlight at 140 mA, UI charger on (store at 1.0 V), TX at the 5 % airtime limit. Measure true VA at the terminals (power analyser, every 1 s window from 1 s after power-up, for 5 min). | ≤ 3.0 VA in every window | > 3.3 VA, or V_SYS < 3.15 V |
| P-CAP2 | Error budget | Measure R90, the INA186 output and the OPA388 reference on 3 boards. | I_CAP inside 0.3332–0.3510 A | — |
| P-CAP3 | Single fault | Short Q90 D-S (link pad). Repeat P-CAP1. | ≤ 5.1 VA; TPS2553 limits ≤ 0.392 A | > 5.5 VA or any part > 85 °C |
| P-CAP4 | Cold start (Q-B2) | Bulk and hold-up cell discharged. Apply 17.5 (5 Ω), 24 and 33 VAC. Record VA per 1 s window from t = 1 s to 11 s; record the first-second peak for information. | ≤ 3.0 VA from 1 s (calc 2.55–2.92) | > 3.3 VA |
| P-BUF1 | Design point A | Store at Full (2.50 V). Floor brightness (78 mA) for 310 s at 24 VAC, cap at nominal. Log the store voltage (CH13) and the luminance through the cover. | Store > cut-off; luminance ≥ 300 cd/m² for 180 s (calc margin +4 J at EOL) | Store < 0.9 V |
| P-BUF2 | Design point C | From the UI floor, dark, 24 VAC. Time to Full. | ≤ 30 min (calc 14.4 min) | charger case > 70 °C |
| P-BUF3 | Q-W4 | L_min (21 mA), store at the UI floor, 24 VAC, 15 min. | Store does not fall; brightness constant | — |
| P-BUF4 | Q-W5 / shed | Force SHED (FX-LL) with the backlight on. | Backlight stays on from the store; charging stops; V_SYS unaffected | V_SYS < 3.15 V |
| P-BUF5 | AC fail / Q-B3 | Remove AC with the backlight on and the store full; repeat with the store empty and BT1 full. | Backlight off within the Gate 1 sequence; no rise on VBUCK or V_SUP from the store; V_BR stays at 0 from BT1; hold-up timing unchanged (P2) | any back-feed |
| P-BUF6 | Low line + foldback | 17.5 VAC, 5 Ω and 5.7 Ω source, awake, store full, then a 3 min session. | No SHED, no PF, no LOWPK | — |
| **P-QB4** | L_min at 17.5 VAC, buffer empty | Store at 0.9 V (BUF_LOW), 17.5 VAC behind 5.0 and 5.7 Ω, L_min set. (a) cell ready, CHG_INH asserted; (b) cell at 2.0 V recharging with the firmware brightness cap; (c) as (b) with TX at 5 %. 15 min each. | (a) LED 21 mA steady; (b)/(c) LED steady at the capped value, no dropout | V_BR at TPS61169 UVLO (flicker) |
| **P-LL1** | V_LL band | Slow ramp of V_bus (DC injection at the tap, FX-LL) on 3 boards. | Falling threshold 17.82–18.13 V; V_FB0 / V_LL = 1.02 ± 0.3 % | — |
| **P-VCELL** | V_CELL calibration | Two points (2.00 V and 2.50 V) with a DMM at the BT1 terminals vs ADS7953 CH10. | Error ≤ ±20 mV; ready/not-ready asserted at 2.39 / 2.30 V | — |
| **P-CHGINH** | Low-line charge inhibit | Variac ramp down from 24 VAC (0.5 Ω and 5 Ω) with the cell ready, then back up. Log the CH1 valley and CHG_INH. | Enters between 18.0 and 18.9 VAC; exits between 18.7 and 19.5 VAC (calc §16.5); with the cell below 2.39 V, CHG_INH stays released | toggling faster than once per 11 s |
| **P-PTC** (replaces v8.7 P-PTC) | PTC1 MF-MSMF035/60X | (a) Board soaked at **5 °C**: bulk short via a rated, current-limited switch at 17.5 VAC behind a 5.0 Ω external fixture (PTC1 on board adds up to 1.7 Ω: the calc 1.04 A minimum-current case); record time to trip and the R_S temperature. (b) 30 VAC / 0.5 Ω short. (c) Board soaked at **40 °C**: 0.29 A rms steady input (single-fault rail) for 30 min. | (a), (b) trip, R_S intact (no change > 1 %); (c) no trip | R_S > 200 °C or smoke |
| P-BUF7 | Self-heating | Recharge from the UI floor in a 25 °C room. Record the SHT45 offset. | Feeds the firmware compensation term | — |
| **TH2 add** | Charge-step self-heating | Within TH2 (23 °C, enclosure prototype): dark idle 1 h, then (i) UI store charge step from the UI floor and (ii) hold-up cell charge step from 2.0 V, separately. Log the SHT45 offset and board thermocouples at the BQ25173, Q90, TPS61094, C90 and BT1 for 2 h after each step. | Offset vs time recorded for each step (feeds the "charging" compensation term); cell ≤ 60 °C; C90 ≤ 45 °C | any part > 85 °C |
| P-PIR1 | PIR range | **EKMB1207112 (black, low profile)** behind the enclosure window (parts §29, lead #4 re-selection; was black EKMB1303112K, withdrawn), walk test at 2, 3.5, 5 and 6 m, on axis and at ±45°; measure the horizontal and vertical angle and the passer-by wake distance with mechanical's chin opening. Before the walk test, measure the lens exposure E (depth gauge, face plane around the opening to the apex) on every unit, with option S (the required 1.25 mm PIR spacer fitted, flat chin; parts §30; option M non-operative). | **E ≥ 1.0 mm and ≤ 3.0 mm** on every unit (Panasonic ast-ind-250527 minimum; contract §6 B17); PIR centre at (+31, −46.05) and the ALS window at x −31 by inspection. Detects at 5 m on axis (Panasonic rating); record the pattern (occupancy use) and compare with 90° [unverified]. If the fallback EKMB1107112 is fitted, repeat the walk test with it | — |

New test points (interface contract §10): V_BR, store +, R90 sense (Kelvin
pair), INA186 out, Q90 D/S link pad, BUF_LOW, U95 out, **TP_VCELL**.