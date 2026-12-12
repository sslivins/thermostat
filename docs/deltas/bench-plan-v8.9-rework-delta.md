# bench-plan v8.9 delta: combined-review rework (issues #3 and #6, proposed draft)

This delta is proposed by hw-electronics and has not been applied. It builds
on v8.7 and v8.8 and **replaces any row of theirs with the same ID**. All
tests run on an isolated, current-limited bench supply with a human
operator (bench-plan §1); no field equipment. Nothing here may run until
Stefan approves the revision and test scope. 60 Hz only. VA is always
true RMS at the R/C terminals over sliding 200 ms windows (power analyser
raw capture ≥ 10 kS/s, windows computed offline).

**Revision 2 (delta round 2, parts-selection v0.8 §18).** Limits are the
single operative baseline (parts-selection §18.1): ≤ 3.25 VA from 1 s;
≤ 16 VA in the first second (≤ 17 VA with an in-scope fault); ≤ 5.1 VA
in-scope single fault; V_LL 16.5 V; L5 45 cd/m² fixed with no blanking
(ruled (a) + (d): urgent-TX caps, V_RES reserve, P-QB4 release blocker);
cell ready 2.425 V / off 2.335 V (rev 3: 2.420 / 2.338 V); BT1 ≥ 7.8 F. Calculated values come
from `firstsec.out.md`, `round2.out.md` and `rework.out.md`.

**Revision 3 (delta round 3, parts-selection v0.9 §19, `round3.out.md`).**
P-FUSE, P-RS, P-QB4, P-BUF1, P-PFB, P-VCELL2 and the stop limits are
replaced below. Cell ready 2.420 / off 2.338 V. **Rev 3a (lead rulings
#3 7641486846):** P-RS adds (f) TCO1 coupling and widens (e) to the H-RS
Accept-when; P-QB4 adds the 6 ms PPDU pattern (H-L5c). First-second figures are
sensitivities (§19.4).

**Safe stop limits for fault tests (P-FUSE, P-RS, P-CAP3):** stop and
de-energise if any of these occur. Part damage is not a stop criterion.
**No P-FUSE or P-RS fault test runs until the R_S surface and nearest-
plastic limits are qualified** (Vishay data or a qualified engineer;
H-RS). The 200 °C figure is withdrawn as a stop limit.
- R_S surface > **the qualified limit** (to be set; none assumed).
- Nearest plastic (or a plastic coupon at the enclosure distance)
  > **85 °C**, or > the material RTI − 20 K once hw-mechanical supplies
  the TDS, whichever is lower.
- Any other part > **125 °C** (thermocouple or IR).
- Elapsed time > **1.5 × the IEC 60127-2 gate** for the measured current
  (for example 15 s at 2.75 In, 4.5 s at 4 In, 0.45 s at 10 In), or the
  crowbar has not fired within 2 × the computed replica trip time.
- Smoke, odour, arcing, or a supply current above the planned fault
  current by > 20 %.

| ID | Test | Procedure | Pass | Stop |
|---|---|---|---|---|
| P-CAP1 (replaces) | Cap, awake | 17.5 (4.0 Ω), 24, 33 VAC. Backlight demanding, store at 1.0 V, cell recharging, TX at the FW-TX1 limit, continuous RX. 5 min | Every 200 ms window from 1 s **≤ 3.25 VA** (calc 3.176) | > 3.4 VA |
| P-CAP3 (replaces) | In-scope single fault | Faults in the UI cap/branch only: Q90 and Q90B D-S linked; OPA388 output forced low; TPS2553 held at I_OS. Cold start and 300 / 500 / 1000 ms dropouts, 17.5–33 VAC | **First second ≤ 17 VA** (calc 16.65); **from 1 s ≤ 5.1 VA** (calc 4.996); branch ≤ 0.392 A | safe stop limits; > 5.5 VA from 1 s |
| P-CAP4 (replaces) | Cold start and AC return | Bulk and cell discharged; apply 17.5 / 24 / 33 VAC at 8 phases. Then drop AC for 20, 50, 100, **300, 500, 1000 ms** and restore | **Pass/fail: first second ≤ 16 VA** in any 200 ms window (calc 15.84 cold start at 33 VAC, ≤ 14.23 dropouts); **from 1 s ≤ 3.25 VA** after both events; one first-second event per return | > 17 VA in the first second or > 3.4 VA from 1 s |
| **P-CAP5** | FW-TX1 enforcement | Firmware build under test, scripted traffic (OTA, retries, BLE adv, alerts, HA reports), 30 min; log TX airtime per 200 ms window from the radio coex trace and the terminal VA | No 200 ms window with > 10 ms TX; no U90 enable within ±5 ms of TX; alerts/HA reports never deferred | — |
| **P-PFB** | Backup AC-loss detector | (a) Remove AC at 10 phases, 17.5 and 33 VAC, both C_bulk fits, lowest draw; **ACS forced "present"** (link); at boot and after return. (b) Ghost: C open with 10 nF and 22 nF from R to a 24/33 VAC source. (c) t_w on 3 boards. (d) Comparator output forced low and high; one-shot unpowered | (a) **PFB_OK (Q) low and RUN_ON_AC low ≤ 63 ms after the last qualifying peak**; HOLD_TRIP starts; loads de-energised ≤ 1.666 s; MODE switches as in a normal loss. Report timing from the last qualifying edge and from the initiating loss separately. (b) 10 nF: no false "present" at 33 VAC; 22 nF: record. (c) t_w 30–55 ms. (d) each reads as loss; with the one-shot unpowered, PFB_OK reads low through the 100 kΩ pull-down and HOLD_TRIP starts; a PF-only loss switches MODE without starting the timer | — |
| **P-FUSE** (rev 3) | F1 coordination | **Only after qualified stop limits exist.** Board soaked at 5 °C and at 45 °C local. Protection domain held off (link on Q_H). Bolted bulk short at 17.5 VAC (4.0 Ω) and 33 VAC (0.5 Ω); half-wave (one main diode shorted by a link) at 17.5 VAC. Then crowbar fired (link released) at 17.5 VAC with F1 at bound and at 33 VAC: full wave and with one crowbar diode open. Record clearing time, peak current, R_S surface and plastic temperatures | F1 opens within the IEC 60127-2 gate for the measured current (calc crowbar ≥ 5.9 In full wave, ≥ 4.17 In half wave at 17.5 VAC; ≤ 25.8 A peak at 33 VAC); R_S carries no current after the fire; R_S ΔR ≤ 2 % + 0.1 Ω after | safe stop limits |
| **P-RS** (rev 3) | R_S protection domain + crowbar | **Only after qualified stop limits exist.** (a) Ramp a resistive fault so R_S dissipates 0.9, 1.0, 1.2, 1.4, 1.5, 2.0, 4.07 W, at 17.5 and 33 VAC. (b) Normal and in-scope fault loads at 17.5 VAC for 10 min, then AC returns at 3 s spacing ×20 with the fault present. (c) Cooling curve: 1.4 W step on R_S, then off; log surface and nearest plastic. (d) Fail-safe: open the aux, open the sense, force the comparator "not OK", each at power-up and in steady state. (e) Power-up and AC return at 17.5, 24 and 33 VAC, 8 phases, dropouts 1, 3, 10, 30, 100, 300, 1000 ms and contact bounce (≥ 5 make/break within 50 ms), at 5 °C and 45 °C local, no fault. (f) **TCO1 coupling** (crowbar held off by link; TCO1 body instrumented, then a real TCO1): steady R_S 0.5, 0.75, 1.0, 1.4, 2.4 W at 5 °C and 45 °C local, then steps 2.4 and 4.07 W to opening; log T_S, T_T, nearest plastic | (a) no trip at ≤ 0.9 W; trip between 1.0 and 1.4 W filtered; trip time within ±30 % of calc (4.2 s at 4.07 W; no time criterion inside or near the band); F1 clears after the fire. (b) no trip (calc margin +0.265 W, spacing ≥ 2.52 s). (c) protected point cools no faster than the replica: d ln u/dt ≥ −1/10 s. (d) each fires the crowbar and F1 clears. (e) no false fire in any case (H-RS Accept-when). (f) 45 °C + k_T × 0.75 W ≤ Th of the chosen Tf class (no nuisance); at opening T_S and T_pl inside the qualified limits; measured ρ, ρ_pl reported against round3 §7a | safe stop limits |
| P-PTC (withdrawn) | — | PTC1 not fitted (0 Ω) | — | — |
| P-QB4 (rev 3; **release blocker**) | Degraded UI at 17.5 VAC (L5, ruled (a) + (d)) | 4.0 Ω source, **real F1 (record its cold resistance), then bracketed to 5.2 Ω by series R injection**, V_LL 16.5, firmware with the degraded session, **UI_CHG_INH and FW-L5-RADIO**. Photodiode at the cover **(≥ 1 MS/s) + scope** + bus, V_BR, V_STORE, LL_OK, BL_EN logged; injected shed time recorded separately from the re-arm time. (1) **Store at V_RES 1.06 V**, screen awake 15 min, cell 0 V: mandatory traffic (alerts, HA reports) and urgent TX at each cap (Wi-Fi 17 HT20 no 11b, 802.15.4 17, BLE 16) at the FW-TX1 limit; measure the module peak TX current at each cap. (2) **Forced shed** (gate-disable link or LL_OK forced low 300 ms) ×10 at 10 s intervals: reserve bridges, re-arm pulse ≤ 20 µs. (3) Repeat (1) from **store 0 V** (cap-only margin). (4) Screen sleeps; cell to ready | **45 cd/m² steady (≥ 1 s average); no blank = the 1 ms moving average never below 90 % of steady** in (1)–(3) (the ≤ 20 µs re-arm pulse costs ≤ 2 %); **no LL_SHED** in (1) and (3), also with every legal block pattern on each radio including RX and the interim one-PPDU ≤ 6 ms block (2 × 6 ms per 200 ms); in (2) V_STORE stays above 1.02 V and V_BR ≥ 2.70 V; measured radio peak current ≤ the row bound used (299 / 310 / 340 mA); CHG_INH held and cell NOT_READY while awake; cell ready ≤ 30 min after sleep (calc ≈ 20.3) | bus valley < 14.31 V; any blank; any shed in (1)/(3) (release blocker: cap → option 2 or lead) |
| P-LL1 (replaces) | V_LL band | Slow DC ramp at the tap, 3 boards | Falling threshold 16.33–16.62 V | — |
| **P-CHGINH** (replaces) | Firmware charge inhibit | Ramp V_bus valley 18 → 16.8 → 18 V with the cell recharging | Enter below 17.0 V after 1 s; exit above 17.4 V after 10 s; hardware SHED only below the V_LL band; no chatter | — |
| P-BUF1 (rev 3) | Design point A | Store at Full, 24 VAC, set point 1.30 W (and 1.232 W if the L1-C fallback is taken); UX schedule: ≥ 300 cd/m² for 180 s, Low band to 300 s, floor to 310 s; run ends at degraded entry (CH13 ≤ V_RES 1.06 V measured) | **Time to degraded entry ≥ 310 s at 1.30 W** (calc +1.6 J after the reserve hold-back); **≥ 258 s at 1.232 W**; luminance per schedule until entry, then 45 cd/m² | — |
| P-BUF4 (replaces) | Shed with the backlight on | Force SHED (FX-LL), backlight on from the store | Backlight stays on; charging stops; V_SYS ≥ 3.15 V; ≤ 1 mA reverse at R90 | V_SYS < 3.15 V |
| P-BUF5 (replaces) | AC fail / isolation | Remove AC, store full, backlight on; repeat store empty / BT1 full; repeat with ACS stuck present (PFB path); repeat with Q90B shorted (single fault) | Backlight off in the Gate 1 sequence; VBUCK gets 0 V from the store (≤ 1 mA reverse); V_BR stays 0 from BT1; UI draw from bulk before RUN_ON_AC ≤ 84 mJ; no BT1 debit | — |
| **P-BUF8** | Full UX schedule + heat | Wake/hold/fade/dark schedule from ux-wake-buffer §4–§5 for 2 h at 24 VAC in the enclosure prototype; log SHT45, board thermocouples (BQ25173, LMR38020, R_S, BT1), store voltage | Schedule met; BT1 ≤ 45 °C local [E target]; SHT45 offset recorded | any part > 85 °C |
| **P-VCELL2** (replaces) | Cell-ready state | Cell ramped 2.20 → 2.45 → 2.20 V with charge on/off and TX; stale/invalid samples injected; **cell at 0 V; cell lead open; 750 kΩ open (link)** | One transition each way at 2.420 / 2.338 V measured (admission samples with CHG_INH asserted ≥ 150 ms); cell lead open while charging reads 0 V within 100 ms of the admission sample; samples within 100 ms of MODE = 1 rejected; no chatter; NOT_READY and existing outputs open on INVALID, 0 V and open lead; 750 kΩ open detected by range or CH2 cross-check | — |
| P-MODE / P-START / P8 (amend) | Hold-up acceptance | As v8.7, plus BT1 measured at 0 °C after aging | **C_eff ≥ 7.8 F, R_path ≤ 0.25 Ω**; outputs off within the bound; persist complete; **true reserve ≥ 30 %** with optional traffic on (≥ 25 % absolute) | V_SYS < 3.15 V |
| P-RESET (new) | No-WDO reset | Software reset and panic with ARM = 1 and a call active | Outputs open (REQ pull-downs); ARM stays 1; firmware reads it and re-arms only per control-spec | — |
| P-BODY (amend) | Removal ordering | 20 pulls at each of 3 speeds (slow, normal, fast/rocking), FX-1A 33 VAC and 2.35 A corners | Load current < 10 mA before the first power pin breaks, 60/60; last detect break leads by ≥ 3.25 ms; ARM stays clear on refit until ARM_SET after BODY_OK 1 s | — |
| W5 (unchanged) | Witness | As v8.7 | As v8.7 | — |
| TH2 (amend) | Charge-step heat | As v8.8 TH2 add, plus the BQ25173 empty-store step (0 V → full), **charger and boost forced on together**, LMR38020 under the panel with R_S at 1.4 W | T_J estimate ≤ 125 °C (calc ≈ 72 °C LMR38020 worst); SHT45 offset logged | any part > 85 °C |
| P-PANEL (amend) | Scan flip | Init with MADCTL ML = 1 and SDIR SS = 1; corner touch taps | Image rotated 180° with no tearing; touch within 1 mm at the 4 corners after mapping | — |