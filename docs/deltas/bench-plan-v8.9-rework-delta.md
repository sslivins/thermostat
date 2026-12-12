# bench-plan v8.9 delta: combined-review rework (issues #3 and #6, proposed draft)

This delta is proposed by hw-electronics and has not been applied. It builds
on v8.7 and v8.8 and **replaces any row of theirs with the same ID**. All
tests are on an isolated, current-limited bench supply with a human operator
(bench-plan §1); no field equipment. Nothing here is authorised to run until
Stefan approves the revision and test scope. 60 Hz only. VA is always true
RMS at the R/C terminals over sliding 200 ms windows (power analyser raw
capture ≥ 10 kS/s, windows computed offline). Calculated values are from
parts-selection v0.7 §17 / `rework.out.md`.

| ID | Test | Procedure | Pass | Stop |
|---|---|---|---|---|
| P-CAP1 (replaces) | Cap, awake | 17.5 (4.0 Ω), 24, 33 VAC. Backlight demanding, store at 1.0 V, cell recharging, TX at the FW-TX1 limit, continuous RX. 5 min. | Every 200 ms window ≤ the ruled bound (calc 3.09 VA at 1.232 W / 3.22 VA at 1.30 W) | > 3.3 VA |
| P-CAP3 (replaces) | Single fault | Q90 and Q90B D-S linked; then OPA388 output forced low. Repeat P-CAP1. | ≤ 5.1 VA (calc 5.003); branch ≤ 0.392 A | > 5.5 VA or any part > 85 °C |
| P-CAP4 (replaces) | Cold start and AC return | Bulk and cell discharged; apply 17.5/24/33 VAC. Then drop AC for 20, 50, 100, 300 ms and restore. | From 1 s after power-up / return: every window ≤ the ruled bound (calc 2.66–3.02 boot; 2.15 after return). Inside the first second: record only | > 3.3 VA from 1 s |
| **P-CAP5** | FW-TX1 enforcement | Firmware build under test, scripted traffic (OTA, retries, BLE adv), 30 min; log TX airtime per 200 ms window from the radio coex trace and the terminal VA. | No 200 ms window with > 10 ms TX; no U90 enable within ±5 ms of TX | — |
| **P-PFB** | Backup AC-loss detector | (a) Remove AC at 10 phases, 17.5 and 33 VAC, both C_bulk fits, lowest draw; ACS forced "present" (link). (b) Ghost: C open with 10 nF and 22 nF from R to a 24/33 VAC source. (c) t_w on 3 boards. | (a) HOLD_TRIP starts ≤ 63 ms after the last peak; loads de-energised ≤ 1.666 s. (b) 10 nF: no false "present" at 33 VAC; 22 nF: record. (c) t_w 30–55 ms | — |
| **P-FUSE** | F1 coordination | Board soaked at 5 °C and at 45 °C local. Rated switch: bolted bulk short at 17.5 VAC (4.0 Ω) and 33 VAC (0.5 Ω); half-wave (one diode shorted by a link) at 17.5 VAC. Record clearing time and R_S temperature. | F1 opens within the IEC 60127-2 gate for the measured current; R_S ΔR ≤ 2 % + 0.1 Ω after | R_S body > 250 °C or any other part damaged; fixture limits per bench-plan §1 |
| **P-RS** | R_S partial fault (F-b only) | Resistive load giving 0.66–0.87 A for 120 s. | R_S ΔR ≤ 2 % + 0.1 Ω; no char | as P-FUSE |
| P-PTC (withdrawn) | — | PTC1 not fitted (0 Ω). | — | — |
| P-QB4 (replaces) | Minimum UI at 17.5 VAC | Store empty, cell at 0 V then recharging, 4.0 Ω source, V_LL 16.5, degraded-mode firmware (TX deferred). 30 min, luminance through the cover. Then one urgent TX. | ≥ 45 cd/m² throughout, no flicker; cell ready ≤ 19.8 min; urgent TX: shed and re-arm logged, UX to judge | bus valley < 14.31 V |
| P-LL1 (replaces) | V_LL band | Slow DC ramp at the tap, 3 boards. | Falling threshold 16.33–16.62 V | — |
| P-BUF1 (replaces) | Design point A | Store at Full, 24 VAC, set point as ruled; UX schedule: ≥ 300 cd/m² for 180 s, Low band to 300 s, floor to 310 s. | Store above cut-off (1.02 V) at 310 s; luminance per schedule | — |
| P-BUF4 (replaces) | Shed with the backlight on | Force SHED (FX-LL), backlight on from the store. | Backlight stays on; charging stops; V_SYS ≥ 3.15 V; ≤ 1 mA reverse at R90 | V_SYS < 3.15 V |
| P-BUF5 (replaces) | AC fail / isolation | Remove AC, store full, backlight on; repeat store empty / BT1 full; repeat with Q90B shorted (single fault). | Backlight off in the Gate 1 sequence; VBUCK gets 0 V from the store (≤ 1 mA reverse); V_BR stays 0 from BT1; hold-up timing per P7; UI draw from bulk before RUN_ON_AC ≤ 84 mJ | — |
| **P-BUF8** | Full UX schedule + heat | Wake/hold/fade/dark schedule from ux-wake-buffer §4–§5 for 2 h at 24 VAC in the enclosure prototype; log SHT45, board thermocouples (BQ25173, buck, BT1), store voltage. | Schedule met; BT1 ≤ 45 °C local [E target]; SHT45 offset recorded for compensation | any part > 85 °C |
| **P-VCELL2** | Cell-ready state | Cell ramped 2.20 → 2.45 → 2.20 V with charge on/off and TX; stale/invalid samples injected. | One transition each way; no chatter; NOT_READY on invalid sample | — |
| P-MODE / P-START / P8 (amend) | Hold-up acceptance | As v8.7, plus BT1 measured at 0 °C after aging. | **C_eff ≥ 7.6 F, R_path ≤ 0.25 Ω**; outputs off within the bound; persist complete; **true reserve ≥ 25 %** measured with optional traffic on | V_SYS < 3.15 V |
| P-BODY (amend) | Removal ordering | 20 pulls at each of 3 speeds (slow, normal, fast/rocking), FX-1A 33 VAC and 2.35 A corners. | Load current < 10 mA before the first power pin breaks, 60/60; last detect break leads by ≥ 3.25 ms; ARM stays clear on refit until ARM_SET after BODY_OK 1 s | — |
| W5 (unchanged) | Witness | As v8.7. | As v8.7 | — |
| TH2 (amend) | Charge-step heat | As v8.8 TH2 add, plus the BQ25173 empty-store step (0 V → full). | T_J estimate ≤ 125 °C (calc 69 °C at 25 °C local); SHT45 offset logged | any part > 85 °C |
| P-PANEL (amend) | Scan flip | Init with MADCTL ML = 1 and SDIR SS = 1; corner touch taps. | Image rotated 180° with no tearing; touch within 1 mm at the 4 corners after mapping | — |