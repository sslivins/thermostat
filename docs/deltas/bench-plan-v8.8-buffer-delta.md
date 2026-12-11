# bench-plan v8.8 delta: line cap and UI buffer (issue #6, proposed)

This delta is proposed by hw-electronics and has not been applied. It builds
on the v8.7 delta. All tests are on an isolated, current-limited bench
supply with a human operator (bench-plan §1). No field equipment is
involved. Nothing here is authorised to run until Stefan approves the
revision and test scope.

| ID | Test | Procedure | Pass | Stop |
|---|---|---|---|---|
| P-CAP1 | Throttle set point | Variac 17.5 / 24 / 33 VAC, 50 and 60 Hz. Backlight at 140 mA, UI charger on (store at 1.0 V), TX continuous. Measure true VA at the terminals (power analyser, ≥ 10 s window after 60 s). | ≤ 3.0 VA at every point | > 3.3 VA, or V_SYS < 3.15 V |
| P-CAP2 | Error budget | Measure R90, the INA186 output and the OPA388 reference on 3 boards. Compare I_CAP with 0.3439–0.3622 A. | inside the band | — |
| P-CAP3 | Single fault | Short Q90 D-S (link pad). Repeat P-CAP1. | ≤ 5.1 VA; TPS2553 limits ≤ 0.410 A | > 5.5 VA or any part > 85 °C |
| P-CAP4 | Return window | Remove AC for 10 s, then restore at 30 VAC. Record VA over 200 ms and 10 s. | ≤ 12.5 VA / 200 ms, ≤ 3.5 VA / 10 s (calc 11.92 / 3.36) | — |
| P-BUF1 | Design point A | Store at Full (2.50 V). Floor brightness (78 mA) for 310 s at 24 VAC, cap at nominal. Log the store voltage (ADS7953 CH13) and the luminance through the cover. | Store > cut-off; luminance ≥ 300 cd/m² for 180 s | Store < 0.9 V |
| P-BUF2 | Design point C | From the UI floor, dark, 24 VAC. Time to Full. | ≤ 30 min (calc 14.4 min) | charger case > 70 °C |
| P-BUF3 | Q-W4 | L_min (21 mA), store at the UI floor, 24 VAC, 15 min. | Store does not fall; brightness constant | — |
| P-BUF4 | Q-W5 / shed | Force SHED (FX-LL) with the backlight on. | Backlight stays on from the store; charging stops; V_SYS unaffected | V_SYS < 3.15 V |
| P-BUF5 | AC fail | Remove AC with the backlight on and the store full. | Backlight off within the Gate 1 sequence; no rise on VBUCK from the store; hold-up timing unchanged (P2) | any back-feed |
| P-BUF6 | Low line + foldback | 17.5 VAC, 5 Ω source, awake, store full, then a 3 min session. | No SHED, no PF, no LOWPK; record the floor time (calc ≥ 118 s) | — |
| P-BUF7 | Self-heating | Recharge from the UI floor in a 25 °C room. Record the SHT45 offset. | Feeds the firmware compensation term | — |
| P-PIR1 | PIR range | EKMB1303111K behind the enclosure lens, walk test at 2, 5, 8 and 12 m and at ±45°. | Record the pattern (occupancy use) | — |

New test points (interface contract §10): V_BR, store +, R90 sense (Kelvin
pair), INA186 out, Q90 D/S link pad, BUF_LOW, U95 out.
