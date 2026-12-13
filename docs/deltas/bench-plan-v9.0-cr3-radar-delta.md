# bench-plan v9.0 delta: CR-3 radar (issue #8, applied with contract v0.9)

This delta adds the radar tests from CR-3 revision 7 (approved for
application at #8 7678378510) and builds on v8.7, v8.8 and v8.9. It
**replaces P-PIR1** (v8.8; the PIR is removed by CR-3) and adds rows to
P-QB4, P-BUF5 and P-CAP4. Section references (§1.2, §2.2, §4.1, §4.5) are
to docs/cr3-radar.md, the record for this change. All tests run on an
isolated, current-limited bench supply with a human operator
(bench-plan §1); no field equipment. Nothing here may run until Stefan
approves the revision and test scope, and **no P-RAD test (no RF
operation of our boards) may run before H-RAD-REG closes** (contract
§12a). Hold H-RAD closes when every row below passes, **including P-CAP4-R**.

## Radar tests (Gate 2b)

Two classes, kept separate:
- **F-RAD (feasibility, XE125, optional):** preset ranges, LP Wakeup range
  and current, coupon pre-screen. Only if Q-R1 is approved, and only as
  authorised for the XE125. **Not acceptance.**
- **P-RAD (acceptance, chip-down assembly):** on our boards with the W1F
  face, ABS-P and back plate, **only after H-RAD-REG closes**.

| ID | Test | Fixture and method | Pass |
|---|---|---|---|
| P-RAD1 | radome loss and coupons | coupons printed on the X1C in the actual black PC FR spool: **W1F at t 1.40 / 1.48 / 1.56 / 1.64 mm**, W0 flat-chin control, W2 optional; **plus a dye-black, carbon-free PC coupon set** (FR grade [verify], same four t; UX #8 7678734022), run in the same session so it is the first fallback if the carbon-black spool fails, tried before any natural or white insert; jig holds the coupon over the A121 at precision spacers d1 7.34 / 7.90 / 8.43 mm (the §2.2 range); trihedral corner reflector at 1.0 m on axis in an absorber-lined bay; 20 frames × 5 repositionings per coupon; loss vs no coupon | the selected t has two-way loss **≤ L_R 4.9 dB** at all three d1; report εr and tanδ fitted for both materials. If the carbon-black spool fails, the dye-black carbon-free coupon is the fallback; a natural or white insert (a visible light patch on the face, rejected by UX) is not an approved fallback and needs a lead decision |
| P-RAD2 | front/back isolation and wake boundary | **(a) controlled two-way:** reflector at 0.4 / 0.7 / 1.0 / 1.5 m in front, then the device rotated 180° on the wall-plate fixture and the same reflector behind it, **no-wall and with a stud-wall section** (wall two-way loss measured separately with the same reflector); **(b) strong-rear / weak-front:** rear reflector +3 dB stronger at 0.4 m vs front at 1.5 m; **(c) behavioural:** trajectories T1 front straight approach, T2 front oblique 45°, T3 front walk-up-and-stop, T4 rear straight toward the wall, T5 rear walk-along the wall at 0.4 m, T6 rear walk-up-and-stop; **informative (reported, not scored; UX #8 7678734022):** T7 side approach along the wall 0.5 m out, front side (report the cone-entry point, time to WAKE by approach or dwell after stopping, or no WAKE), and T8 pet-height trajectory (front straight approach with a pet or a pet-sized phantom, body centre ≤ 0.3 m above the floor; report the WAKE rate per 50 trials; input to Q-R6); start history ≥ 3 m away and ≥ 10 s still; timer origin a light gate at 1.5 m; approach and dwell branches scored separately | (a) **no-wall ≥ 36.9 dB** and **with-wall ≥ 27.1 dB** two-way isolation, separately; (b) no WAKE; (c) per branch ≥ 50 trials: front WAKE ≥ 48/50 within 0.5 s (approach) or 2.0 s (dwell) of the origin; rear **0/50** per wall condition (≤ 6 % at 95 % confidence, rule of 3). No front-only claim before this passes. T7 and T8 are reported, with no pass limit |
| P-RAD3 | state power and tab power | island current at R117 and tab current at R118 (Kelvin, ≤ 3 % uncertainty); VBUCK 3.391 and 3.533 V; 0 / 25 / 40 °C; DARK and AWAKE schedules as §4.1 (duty logged by the companion); 10 s and 60 s averages; peaks in 10 µs and 1 ms windows | 60 s averages DARK **≤ 17.18 mW**, AWAKE **≤ 2.96 mW**; **tab ≤ 10 mW** (R118 × 1.8 V); 1 ms peak ≤ 88 mA; report the 10 µs peak |
| P-RAD4 | gating | distinguish *commanded* (RADAR_EN), *armed* (RADAR_ARM), *latched* (U117 Q) and *actual island off* (1.8 V < 0.1 V): first second with RADAR_EN forced high from reset; RUN_ON_AC low; LL_SHED; V_SYS brownout and return (both S31-reset and no-S31-reset cases, see RAD4-S5/S6); AC_FAIL with the firmware drop disabled (hardware path) and enabled; AC loss with the ACS forced stuck; hung companion (SDA held low); I²C and RADAR_WAKE pin currents while off; WAKE latch with one missed 165 poll. Timing origin for AC loss: the last qualifying peak (scope trigger on the bus crest before the loss). Island energy integrated across R117 | island off for ≥ 1.0 s after RUN_ON_AC rises with RADAR_EN high; island off ≤ 1 ms after EN_LDO low; **island off ≤ 23.1 ms (normal) / ≤ 64 ms (ACS stuck) after the last qualifying peak with the firmware drop disabled, energy ≤ 7.18 / 19.90 mJ**; firmware drop ≤ 22 ms after AC_FAIL; after AC return with RADAR_EN held high the island stays off until a new edge; bus released and recovered after a hung companion; off-state pin current ≤ 10 µA each; bit 7 reads 0 while off; a WAKE is seen after a missed poll; the healthy sequences below pass |
| P-RAD5 | false triggers | empty room 3 × 24 h after calibration, HVAC cycling with a curtain in the supply airflow; door slam and duct thump 20× each | false WAKE 0 in 72 h and 0/40 thumps; false PRESENCE ≤ 1 episode and ≤ 10 min per 24 h |
| P-RAD6 | presence sensitivity | seated still person at 2 / 3 / 5 m, 10 min each; sleeping person (bedroom geometry); pet; person behind a stud wall at 1 m; each 5 trials | PRESENCE held for the whole dwell in ≥ 4/5 trials at 2 and 3 m; 5 m and through-wall reported; hold drops within 10 min + 30 s of leaving |
| TH-RAD | heat on the temperature reading | TH2 chamber, paired 2 h radar-on (DARK schedule) / 2 h radar-off dwells × 3 pairs; tab power measured in the same run (P-RAD3 method) | mean SHT45 offset difference ≤ 0.05 °C [E] |

**P-RAD4 healthy sequences at the hold-off corners (revision 4).** U115
C_T fitted so the **measured** t_D is at the low corner (1.24–1.30 s) on
one board and at or above the high corner (≥ 4.75 s) on another;
companion firmware build with its I²C-ready time padded to 0.20 s.
Production firmware (FW-RADAR-EN rule, 5.00 s ACK deadline), logged
RADAR_EN, RADAR_ARM, U117 Q, island 1.8 V, ACK time and recovery/RADAR_FAULT
counters. 20 trials per case per corner.

| Case | Sequence | Pass |
|---|---|---|
| RAD4-S1 cold power-up | AC applied from off; firmware arms at its 1 s point | island off until RADAR_ARM high; ACK on the **first** attempt within 5.00 s of the edge; 0 recoveries, no RADAR_FAULT |
| RAD4-S2 AC return | AC removed ≥ 2 s (persist), then restored; firmware re-arms | as S1, edge to ACK ≤ 5.00 s; island off from AC loss until RADAR_ARM high after return |
| RAD4-S3 DU8 recovery | LL_SHED induced, DU8 clears SHED, firmware re-arms | island off from the shed; ACK on the first attempt; 0 faults (hold-off not restarted, so ACK ≤ 0.25 s after the edge) |
| RAD4-S4 edge late in hold-off | firmware edge made at RADAR_ARM low corner − 10 ms and at high corner − 10 ms | ACK within 5.00 s of the edge; 0 recoveries |
| RAD4-S5 brownout while running | radar armed and ACKed; V_SYS dipped to 2.9 V for 50 ms with AC present, no shed; repeat with only U115 SENSE pulled low (V_SYS above the S31 supervisor) | island off for the measured hold-off; afterwards the radar is running again, either through the boot after an S31 reset or through **one** bounded recovery (boot-count change), ACK ≤ 5.00 s after the recovery edge; no LL_SHED; ≤ 1 recovery counted; no RADAR_FAULT |
| RAD4-S6 brownout during a pending ACK | **Pending-ACK fixture (revision 7):** without it the ACK arrives by about 1.55 s, so the 4.5 s point can't be reached. An open-drain pull-down on the companion NRST test pad (fixture-side 2N7002 or equivalent, drain to the pad, source to GND, gate from a delay generator triggered on the RADAR_EN rising edge; or a jumper to GND for the manual run). It only sinks; it never drives the pad high and supplies no current, so it can't back-power the island (§1.2 SWD note; a debugger halt is allowed instead only with the debugger on target-sense supply, not powering the target). NRST is asserted before the edge and **held low through the injection; released ≥ 10 ms after the dip ends** (V_SYS or U115 SENSE back above its threshold). The companion can't ACK while NRST is low, so the ACK is pending by construction. Scope RADAR_EN, NRST, V_SYS, U115 SENSE, the S31 reset, island 1.8 V and SDA; log every 0x52 poll. Inject the V_SYS dip (S31 resets) and the U115-SENSE-only dip (no S31 reset) as in S5, at 0.5 s and at 4.5 s after the edge | NRST low and a 0x52 NACK on the last poll before the injection are both on the record, or the trial is void. **S31 reset trials:** the original edge and its deadline are lost with the reset and are not scored; scoring starts at the new boot: firmware holds RADAR_EN low through the first second, makes a new edge, and ACK arrives ≤ 5.00 s after that new edge; the boot-count baseline is the first ACK after the S31 boot; 0 recoveries counted; no RADAR_FAULT. **No S31 reset trials (SENSE only):** hold-off restarts; ACK by the original 5.00 s deadline, or else exactly one recovery (RADAR_EN low ≥ 10 ms measured, fresh edge, new 5.00 s deadline) and then ACK; ≤ 1 recovery counted; no RADAR_FAULT. ≥ 3 trials per injection point and dip type |
| RAD4-S7 commanded reboot | firmware commands a companion reboot (config reload and FW-RADAR-UPD update) 10 times in an hour; 0x52 polled every 50 ms through each outage (log every poll result); repeat once with the companion held in reset for 6 s after the command, and once with the companion boot count forced to expected + 1 | baseline recorded before each command; NACKs during the outage logged but ignored; **0 recoveries counted**, no RADAR_FAULT, ACK ≤ 5.00 s from each command; presence resumes after each reboot. Held 6 s: exactly one recovery at the 5.00 s deadline. Boot count ≠ expected: exactly one recovery |
| RAD4-S8 recovery limit | companion held in reset (NRST low) after ACK | recoveries 1–3 each with RADAR_EN low ≥ 10 ms and a 5.00 s deadline; the 4th trigger within the rolling hour raises RADAR_FAULT to HA, RADAR_EN stays low, `occupancy` = unknown; thermostat control and the UI unaffected; recovery resumes after the window allows |

QB4-R2 / QB4-R3 (stuck-high RADAR_EN through DU8; edge while shed) are
unchanged and still required.

These replace **P-PIR1**.

**P-CAP4 addition (radar running; required for H-RAD).**

| Case | Setup | Pass |
|---|---|---|
| **P-CAP4-R radar running** | P-CAP4 (v8.9) as written (bulk and cell discharged; 17.5 (5 Ω) / 24 / 33 VAC at 8 phases; AC dropped for 20, 50, 100, 300, 500, 1000 ms and restored) with the radar island enabled and running the DARK and AWAKE schedules (docs/cr3-radar.md §4.1) from its first permitted edge. Plus, at 17.5 and 33 VAC in steady state, 10 commanded radar load steps each (island 0 → ≤ 88 mA: forced frame burst, step edge timed at R117). Log terminal V and I (VA per sliding 200 ms window), island current at R117 and the throttle state | throttle settles **≤ 19 ms** after each radar load step (from the R117 step edge to the throttle correction settled inside the 0.074 VA window margin); **first second ≤ 16 VA** (≤ 17 VA with an in-scope UI-branch fault) and **≤ 3.25 VA from 1 s** in every sliding 200 ms window after cold start and every return, as P-CAP4 v8.9. Fail: settling > 19 ms, > 17 VA in the first second, or > 3.4 VA from 1 s |

**P-QB4 additions (radar cases).**

| Case | Setup | Pass |
|---|---|---|
| QB4-R1 radar on into L5 | firmware fault: radar left on (deliberate edge) as CH13 falls into L5 | ≤ 1 LL_SHED attributed to the radar; island off within 1 ms of BRANCH_ON low; no further RADAR_EN edge in the session |
| **QB4-R2 stuck-high through DU8** | RADAR_EN forced high (GPIO overridden) through the shed: LL_SHED, then DU8 clears SHED (BRANCH_ON high), then ≥ 10 s more with RADAR_EN still high; log BRANCH_ON, U117 Q, EN_LDO, island 1.8 V and LL_SHED | island stays off (1.8 V < 0.1 V) from the shed through DU8 clear and the following ≥ 10 s; U117 Q stays low; **no further LL_SHED**; then RADAR_EN low ≥ 1 µs and high again turns the island on (deliberate re-arm works) |
| QB4-R3 edge while shed | RADAR_EN toggled low → high while SHED is set (BRANCH_ON low), then SHED cleared with RADAR_EN high | island stays off; Q low after SHED clears (the edge during CLR̅ is ignored) |

**P-BUF5 additions (CR-3 rows; Q-R9).**

| Case | Setup | Pass |
|---|---|---|
| BUF5-R1 transfer, low line | 17.5 VAC through 5 Ω, C_bulk a measured 264 µF or less (a 220 µF test part allowed), V_SYS at max load, UI branch held at the U90 backstop (throttle loop open), RADAR_EN forced high with the radar at its peak schedule; AC removed at a crest; ACS normal, then forced stuck. Scope PF, AC_OK, PFB_OK, RUN_ON_AC/MODE, V_bus, VBUCK, V_SYS, BT1 current; trigger = the first of PF / AC_OK / PFB_OK to fall before RUN_ON_AC | **Trigger-specific timing (revision 5, per the per-trigger table in §4.5):** **PF-triggered** (PF_OK falls first; that only identifies the trigger, it is not the timing origin): PF trip ≥ 12.97 V on V_bus (slow falling ramp ≤ 1 V/s, before propagation), measured first on the same board; then on the transfer trace **full interval from V_bus crossing that measured PF trip to MODE ≤ 0.1 ms**, read between the V_bus and RUN_ON_AC/MODE channels so the input RC, the TLV7034 delay and the gates are all inside it (modelled full value 0.1 ms = 3 µs comparator + ≤ 100 µs RC [A] + ns gates; the limit stays 0.1 ms), V_bus at MODE ≥ 12.69 V. **LOWPK-triggered:** last qualifying peak → MODE ≤ 22.08 ms, V_bus at MODE ≥ the measured PF trip. **PFB-triggered:** last qualifying peak → MODE ≤ 63.00 ms, V_bus at MODE ≥ the measured PF trip. **Common to every trigger:** VBUCK ≥ 3.391 V at MODE; bus headroom MODE → 6.0 V **≥ 1.0 ms** measured; no RESET̅ and V_SYS ≥ 3.15 V throughout; no BT1 discharge current before MODE (condition for the 0 J cell-debit claim); persist then completes and reserve per BUF5-R4. At 17.5 VAC every modelled corner is PF-triggered |
| BUF5-R2 transfer, high line | as R1 at 33 VAC through 0.5 Ω, 396 µF (or the largest part), ACS normal then forced stuck, at the high (0.668 W) and low (2.508 W) pre-loss loads | as R1, applying the limit of whichever trigger the trace shows first: the model has LOWPK with the ACS working, **PFB at 63.00 ms (V_bus 18.63 V at MODE, headroom 12.67 ms)** with the ACS stuck at the high pre-loss load, and PF (V_bus PF-trip crossing → MODE ≤ 0.1 ms, 12.87 V) with the ACS stuck at the low pre-loss load; island energy ≤ 19.90 mJ; common criteria as R1 |
| BUF5-R3 reverse block | MODE = 1, VBUCK collapsed (buck disabled), BT1 charged, V_SYS loaded | VBUCK reverse current from V_SYS ≤ 10 µA (TPS61094 §7.3.1 [verify]) |
| BUF5-R4 reserve | after R1 and R2, run the persist sequence | persist completes; measured true reserve ≥ 25 % (M1 bench criterion) |
