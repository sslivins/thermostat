# control_core traceability (Gate 2a)

Spec of record: `docs/control-spec.md` **v13.8.1**. Power facts: `docs/power-architecture.md` v7.6
(§9.1 signal names, §5.6 watchdog/proof, §5.7 terminal sense). Issue #5.

**Evidence type.** Everything below is a **host test** against a model (`test/host/sim.c`: latch,
NVS and "world" model built from power §9.1 as read by firmware). A pass shows that
control_core does what the spec says *given the modelled readings*. It is not evidence about a
board, a relay, wiring, sense accuracy or timing on silicon. §9.3 (S1–S7, TH2/TH3) is bench-only
and nothing here substitutes for it.

Status key: **covered** = the listed tests assert the item; **partial** = some sub-items covered,
gaps listed; **deferred** = not in Gate 2a scope (no implementation yet); **Q** = blocked on a
question below.

## §9.2 map

| §9.2 | Item | Status | Tests (file:function) | Gaps |
|---|---|---|---|---|
| 1 | Call state machine; WAITING/HELD; condition reasons carry no time | partial | core:test_boot_admission_then_closed, test_ac_loss_sequence, test_restart_any_reset_is_boot; property:* (random sequences) | No per-transition table test per profile yet; `cc_reason_is_timer` partition not enumerated |
| 2 | Hysteresis, both profiles, both directions, edges | covered | climate:test_hysteresis | — |
| 3 | Timers | partial | core:test_boot_admission_then_closed (BOOT_HOLD, Y_MIN_OFF from boot), test_boot_no_y1 (W_MIN_OFF), test_changeover, test_frost_call_in_off (W_MIN_RUN), test_dip_minoff_from_ac_return; property:soak P3 (every Y1 rise ≥ Y_MIN_OFF after max(fall, AC return, boot)) | Y_CYCLES across reboot, D_MIN_ON/D_MIN_OFF, FAN_OVERRUN not asserted individually; "min-run never delays a protective stop" only implicitly |
| 4 | Mode changes mid-call, every pair | partial | property:soak (random mode/fan changes, invariants only) | No enumerated pair table |
| 5 | Interlock property; T_INTERLOCK; forced both-high refused + E5; LOCKOUT_BOTH | partial | property:test_soak_* (`viol_both_high` = 0 on every pin write, 6 + 6 + 12 seeded runs, 4–6 h each); core:tearDown on every sequence | Forced both-high write (test build hook) and `F_LOCKOUT_BOTH` not injected. **Mutation:** removing all three W/Y layers (prereq OTHER_ON, CHANGEOVER, req_high) is caught by test_changeover and the soak; removing only the req_high rules is **not** caught (the prereqs already prevent it) |
| 6 | G then Y1 | partial | core:test_boot_admission_then_closed (G rises ≥ `CC_G_FIRST_MS` before Y1), test_ac_loss_heat_rides_through | R_FAN_FIRST display (Q-FW-7), G loss during cooling, dead faulted G → R_FAN_FAULT, set_fan admin (API, deferred) |
| 7 | Sense classification and discrimination | partial | sense_render:test_class_edges, test_off_coverage, test_ts_from_pols, test_rho, test_window_end_to_end, test_incomplete_window_is_not_definite, test_sense_ref, test_ac_xcheck, test_burst_validity; tables:test_check_rows, test_check_external_exhaustive; core:test_stuck_on_detected, test_external_w1 | 50 Hz end-to-end window; T_AMB onset timing in the supervisor; F_G_UNREQUESTED; A20 warm escalation; T_RECHECK (not implemented); daily master test (not implemented); F_OPEN_x unconfigured |
| 8 | Stuck-on responses / heat_on_master | partial | core:test_mask_k_w1_heat_on_master, test_mask_k_y1_never_closes, test_mask_k_g_closes, test_mask_k_g_half | Per-veto tests during HOM (veto re-check during HOM probing not implemented); config-change protective stop not implemented |
| 9 | AC loss | partial | core:test_ac_loss_sequence (Y1 low at once, R_MIN_OFF/power_dip, BL low, 1.0 s → RUN_HOLD then W1 → G → M low, release), test_ac_loss_heat_rides_through (**regression**: W1/G/M unchanged through `lost`), test_dip_minoff_from_ac_return, test_clr_gap_timing, test_dip_renews_epoch; lastgasp:*; sense_render:test_ac_xcheck | Cross-check path into `lost` in the supervisor; LOW 18.7/19.2 dwell; F_AC_SENSE bands; A4/A5; reboot loop → A12 → rollback → E9 (deferred: needs OTA layer) |
| 10 | Watchdog policy and boot proof | partial | wdproof:test_pass, test_interrupted_then_bounded, test_latch_stuck, test_arm_stuck, test_cold_boot_without_gap, test_nvs_failure, test_ac_fail_defers, test_wdo_never_arrives, test_arm_set_needs_reqs_low, test_torn_flag, test_kick_window, test_kick_first_missed, test_attribution | MCU-only injection at every 10 ms kick phase (needs the target test image); display staleness / BL_PWM first frame (UI layer, deferred) |
| 11 | Frost | covered (control part) | climate:test_frost_floor (4.9/5.0/12.0/12.2 °C; 41/53/54 °F), test_frost_boot_value, test_lowlimit_below_frost, test_frost_sm, test_a13; core:test_frost_call_in_off, test_frost_no_source | admin-only is an API rule (deferred) |
| 12 | Dew point | covered | climate:test_dewpoint | — |
| 13 | BLE | deferred | — | No BLE layer in Gate 2a |
| 14 | Persistence corruption | covered | persist:test_roundtrip_and_alternation, test_torn_write_every_offset, test_both_corrupt_and_schema, test_write_failure_and_erase, test_seq_wrap, test_crc32_vector | — |
| 15–19 | HA API, delivery, A4, ntfy, PINs | deferred | — | No network/UI layer in Gate 2a |
| 20 | Wording conditions | covered (predicates) | sense_render:test_predicate_split_exhaustive, test_all_off | Word tables live in the UI layer |
| 21 | Wiring check (§2.7) | deferred | — | Commissioning layer |
| 22 | Master table and close procedure | partial | tables:test_stage1_rows, test_stage1_exhaustive, test_stage2_rows, test_stage2_exhaustive, test_proof_rows, test_proof_p5_first_exhaustive, test_proof_p6_exhaustive, test_mask_of; core:test_boot_admission_then_closed (R_ADMISSION cause boot), test_proof_abort_then_hold, test_proof_hold_auto_lift_once, test_resv_at_boot, test_resv_write_failure_blocks_close, test_mask_*; property:test_one_failed_proof_per_epoch, soak (`viol_m_without_resv` = 0: REQ_M never rises without a verified `proof_resv`) | Full close-type × fault-set matrix (only boot and AC return driven end-to-end); single_first release; row-5 3-in-1-h → E5; probe-miss persistence; PROBE_GATES_CLOSE combination table |
| 23 | External attribution | partial | tables:test_check_external_exhaustive (external only with P,P, K empty, no other full); core:test_external_w1 | Y1 external 3-cycle W1 hold in the supervisor (Q-FW-17) |
| 24 | Restart matrix (§3.7) | partial | core:test_restart_any_reset_is_boot (origin = boot, no resumed call), test_restart_commanded_drop (first qualified not_energised after the drop, not the command time), test_restart_untrustworthy, test_dip_minoff_from_ac_return (origin = AC return, never lost_at), test_resv_at_boot; property:soak P3 | Outside-Y1-feed end row; installer-clear row; G prerequisite restart after unqualified sense |
| 25 | Evidence vs source | covered (predicates) | sense_render:test_predicate_split_exhaustive (`open` ⇒ not_energised and close_ok, never off_verified; `close_ok == TS_SAFE ∨ open_ok`; "OFF" only with off_verified), test_all_off | — |
| 26 | Last-gasp energy | partial | lastgasp:test_vstop_worked_example (1.939 V; 9.878 F is degraded → not guaranteed), test_vstop_no_history (2.011 V), test_cold_and_degraded, test_vring, test_sequence_guaranteed, test_sequence_starved, test_ha_stop_early, test_ha_budget, test_persist_record | 25 % reserve power-model sweep; 0.41/0.67/1.56 J boundary sweep |
| 27 | UX N3/N4 | partial | core:test_boot_admission_then_closed (R_ADMISSION with remaining while admitting) | A20 text / HA entity (UI) |
| 28 | Protective deadlines at boundaries | partial | sense_render:test_incomplete_window_is_not_definite, test_sense_ref | Onset sweep across T_BLANK at both mains frequencies in the supervisor |
| 29 | Rendering predicates | partial | sense_render:test_predicate_split_exhaustive, test_all_off | Full call × drv × out × src × sense × power word table (UI layer) |

### Behaviours named in the brief

| Brief item | Tests |
|---|---|
| W1 and Y1 never both commanded | property:test_soak_* + every core test (tearDown asserts `viol_both_high` = 0) |
| Compressor min-off from the latest plausible dropout, never the loss | core:test_dip_minoff_from_ac_return, test_clr_gap_timing, test_restart_commanded_drop; property:soak P3. Mutation "origin frozen during AC loss" → caught by test_dip_minoff_from_ac_return and test_clr_gap_timing |
| Master close follows the known-fault masks | tables:test_stage1_*, test_stage2_*, test_mask_of; core:test_mask_k_g_closes, test_mask_k_g_half, test_mask_changed, test_mask_k_y1_never_closes, test_mask_k_w1_heat_on_master |
| ≤ 1 failed proof per epoch, then proof_hold | core:test_proof_abort_then_hold, test_proof_hold_auto_lift_once, test_resv_at_boot; property:test_one_failed_proof_per_epoch. Mutation "no proof_hold on non-pass" → caught by 3 core tests and P4 |
| Predicate split: not_energised / off_verified (never `open`) / close_ok = TS_SAFE ∨ open_ok | sense_render:test_predicate_split_exhaustive |
| AC-loss sequence | core:test_ac_loss_sequence, test_ac_loss_heat_rides_through. Mutation "ride-through fix reverted" → caught |
| Restart matrix | §9.2 row 24 above |
| R_ADMISSION | core:test_boot_admission_then_closed |
| Frost floor 5 °C | climate:test_frost_floor; core:test_frost_call_in_off (4.6 °C no call, 4.5 °C call, held to 5.5 °C and W_MIN_RUN) |

## Bug found by the tests

`lost` dropped G (and could end W1) at the next full tick: Y1's prerequisite (R_NO_AC) cleared
`g_for_y1`, and `call_update` ran for W1/G. Spec §2.4 step 2 and §3.4 precedence 2: W1 and G
keep their requests through `lost`. Fixed in `cc_core_step` (no call evaluation and no G-drive
change while `lost`); regression `test_ac_loss_heat_rides_through`.

## Known implementation gaps (Gate 2a)

1. No veto re-check while probing for `heat_on_master`.
2. G exclusion at §2.3.1 t1 not implemented.
3. Daily master test not implemented.
4. External `T_RECHECK` not implemented.
5. Configuration-change protective stop not implemented.
6. Reboot-loop / OTA rollback (A12, E9) need the OTA layer.
7. UI/HA/BLE/ntfy/PIN/commissioning layers absent (§9.2 13, 15–19, 21).

## Questions for the lead (spec ambiguity)

Firmware's current choice is in the right column, and the code is annotated with the question ID.
Nothing here is settled until the lead rules on it.

| # | Question | Firmware's current choice (where in code) |
|---|---|---|
| Q-FW-1 | Burst-validity "R/C step": the slope allowance has no number in the spec | Max sine slew over the sample spacing, 2πf·Vpk·dt + 1 % FS (cc_sense.c `burst_step`) |
| Q-FW-2 | `F_SENSE_REF`: what clears it | Set by 3 consecutive out-of-tolerance half-cycles; cleared by one full window (12) in tolerance (`CC_SENSE_REF_CLEAR_COUNT`) |
| Q-FW-3 | "≥ 5 of 6 valid half-cycles" counted per polarity or over the 12 | Per polarity (`CC_WIN_MIN_VALID_PER_POL` 5) |
| Q-FW-4 | Class edges and `OFF_COVERAGE` comparisons: inclusive or exclusive | Inclusive: powered at e ≥ 0.80; off at e ≤ 0.05 ∧ v ≤ V_OFF_MAX ∧ coverage (cc_sense.c `cc_class_from_e`) |
| Q-FW-5 | Rh_sw polarity with half-cycles in different ρ bands | Conservative: any reach above the PROBE band → `H`, else `A` (`cc_rho_from_pol`) |
| Q-FW-7 | `R_FAN_FIRST` is a "sequence" reason; how is it shown | Shown as WAITING with no `remaining_s` |
| Q-T2 | Demand profile: does min-run apply when the user selects Off | No, user Off ends the call at once (cc_core.c `user_off_demand`) |
| Q-FW-8 | Does a dip (AC back before shutdown) start a new proof epoch | Yes: epoch++ at the AC return (cc_core.c power_step) |
| Q-FW-10 | `F_HOLD_TIMER` "well under 1.30 s" | HOLD_TRIP with < 1.0 s accumulated AC_FAIL (`CC_HOLD_TIMER_MIN_MS`) |
| Q-FW-11 | AC_FAIL = 1 at proof step 1 | Read deferred (`CC_WDP_WAIT_AC`), not failed |
| Q-FW-12 | Is E5 a `heat_on_master` veto (the §2.3.1 veto list names E2/E4/E6/E7/E8/E10/E11) | Yes, E5 added |
| Q-FW-15 | Frost value above the range on load | Run at the default 5.0 °C and raise A15 |
| Q-FW-16 | Does a blanking gap between two not_energised readings move the §3.7 origin | No, the gap is bridged |
| Q-FW-17 | Y1 external: are the "3 cycles" classifications or call cycles | 3 qualified not_energised classifications (`CC_Y1_EXT_CYCLES`) |
| Q-FW-18 | Unconfigured terminal powered at the probe, and stage-2 rows that match nothing | No t7. Default no close, retried for T_AMB, then E11 `unexplained` |
| Q-FW-20 | Proof step 4 flag commit later than 1.20 s | `flag_late` recorded and the proof proceeds to WDO; confirm whether it should fail |
| Q-FW-21 | Close procedure order: step 2 (fault gate) is evaluated before step 1's ARM_SET | Reordered so ARM_SET is never pulsed while a fault holds; confirm |
| Q-FW-22 | ARM_SET retry period while ARM reads 0 | 1 s (firmware choice) |
| Q-FW-23 | §2.4 says Y1 is WAITING `R_MIN_OFF` (power_dip) during `lost`, but the §3.4 prerequisite order would report `R_NO_AC` | `R_MIN_OFF` cause power_dip kept; no call evaluation during `lost` |
| Q-FW-24 | "Persist in the first flash slot after the action" vs a synchronous A/B write | Synchronous A/B write at the next step; no new flash op in `lost`/`shutdown` |
| Q-FW-25 | `F_AC_SENSE` dwell "> 1 s": continuous or accumulated | Continuous (`CC_AC_SENSE_DWELL_MS`) |
