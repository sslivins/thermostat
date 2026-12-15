# control_core traceability (Gate 2a)

Spec of record: `docs/control-spec.md` **v13.8.1**. Power facts: `docs/power-architecture.md` v7.6
(§9.1 signal names, §5.6 watchdog/proof, §5.7 terminal sense). Issue #5.

**Evidence type.** Everything below is a **host test** against a model (`test/host/sim.c`: latch,
NVS and "world" model built from power §9.1 as read by firmware). A pass shows that
control_core does what the spec says *given the modelled readings*. It is not evidence about a
board, a relay, wiring, sense accuracy or timing on silicon. §9.3 (S1–S7, TH2/TH3) is bench-only
and nothing here substitutes for it.

**Model vs integration evidence (review finding 14).** Each row's tests are one of two kinds.
- **Model**: a unit or table test against a pure function or a single decision. Examples are
  tables:*, sense_render:*, climate:*, and the predicate table. It shows the decision is right
  for the inputs given. It says nothing about when the supervisor calls it.
- **Integration (sim)**: core:*, review:*, property:*, and wdproof:* through the sim. These drive
  `cc_core_step` / `cc_core_tick10` with the sim's pins, latch, NVS and clock. They show the
  sequence and timing in the model. They are still not board evidence.

A row whose only tests are model tests does not establish supervisor timing.
Status key: **covered** = the listed tests assert the item; **partial** = some sub-items covered,
gaps listed; **deferred** = not in Gate 2a scope (no implementation yet); **Q** = blocked on a
question below.

## §9.2 map

| §9.2 | Item | Status | Tests (file:function) | Gaps |
|---|---|---|---|---|
| 1 | Call state machine; WAITING/HELD; condition reasons carry no time | partial | core:test_boot_admission_then_closed, test_ac_loss_sequence, test_restart_any_reset_is_boot; property:* (random sequences) | No per-transition table test per profile yet; `cc_reason_is_timer` partition not enumerated |
| 2 | Hysteresis, both profiles, both directions, edges | covered | climate:test_hysteresis | — |
| 3 | Timers | partial | core:test_boot_admission_then_closed (BOOT_HOLD, Y_MIN_OFF from boot), test_boot_no_y1 (W_MIN_OFF), test_changeover, test_frost_call_in_off (W_MIN_RUN), test_dip_minoff_from_ac_return, test_config_timer_change_stops_and_readmits (configured Y_MIN_OFF applies from the stop; Y_MIN_OFF and T_INTERLOCK floored at the spec values); property:soak P3 (every Y1 rise ≥ Y_MIN_OFF after max(fall, AC return, boot)) | Y_CYCLES across reboot, D_MIN_ON/D_MIN_OFF, FAN_OVERRUN not asserted individually |
| 4 | Mode changes mid-call, every pair | partial | property:soak (random mode/fan changes, invariants only) | No enumerated pair table |
| 5 | Interlock property; T_INTERLOCK; forced both-high refused + E5; LOCKOUT_BOTH | partial | property:test_soak_* (`viol_both_high` = 0 on every pin write, 6 + 6 + 12 seeded runs, 4–6 h each); core:tearDown on every sequence | Forced both-high write (test build hook) and `F_LOCKOUT_BOTH` not injected. **Mutation:** removing all three W/Y layers (prereq OTHER_ON, CHANGEOVER, req_high) is caught by test_changeover and the soak; removing only the req_high rules is **not** caught (the prereqs already prevent it) |
| 6 | G then Y1 | partial | core:test_boot_admission_then_closed (G rises ≥ `CC_G_FIRST_MS` before Y1), test_ac_loss_heat_rides_through | R_FAN_FIRST display (Q-FW-7), G loss during cooling, dead faulted G → R_FAN_FAULT, set_fan admin (API, deferred) |
| 7 | Sense classification and discrimination | partial | sense_render:test_class_edges (incl. off edge e ≤ 0.10, Q-FW-4), test_off_coverage, test_ts_from_pols, test_rho, test_window_end_to_end, test_incomplete_window_is_not_definite, test_sense_ref, test_ac_xcheck, test_burst_validity; tables:test_check_rows, test_check_external_exhaustive, test_g_excluded; core:test_stuck_on_detected, test_external_w1, test_recheck_external, test_recheck_g_call_waits_60_min (T_RECHECK 10 min / 60 min with a G call), test_daily_master_test, test_daily_master_test_finds_short, test_daily_master_test_waits_for_no_call, test_g_ambiguous_excluded_at_t1, test_w1_ambiguous_t1_no_close, test_g_exclusion_clears_at_recheck, test_g_exclusion_stays_while_ambiguous, test_g_exclusion_not_cleared_when_inconsistent (Q-FW-27), test_daily_test_persisted_boot_not_a_test, test_daily_test_due_soon_after_boot (Q-FW-30) | 50 Hz end-to-end window; T_AMB onset timing in the supervisor; F_G_UNREQUESTED; A20 warm escalation; F_OPEN_x unconfigured |
| 8 | Stuck-on responses / heat_on_master | partial | core:test_mask_k_w1_heat_on_master, test_mask_k_y1_never_closes, test_mask_k_g_closes, test_mask_k_g_half, test_hom_veto_admitting_not_wanted, test_hom_veto_probing_commissioning, test_hom_veto_proving_tctrl_invalid (veto mid-proof → non-pass, Q-FW-26), test_hom_no_veto_closes, test_config_change_protective_stop, test_config_change_opens_hom, test_config_timer_change_stops_and_readmits, test_config_prefs_no_stop_frost_stops (Q-FW-29) | Not every §2.3.1 veto (E2/E4/E5/E6/E7/E8/E10/E11) individually injected during HOM |
| 9 | AC loss | partial | core:test_ac_loss_sequence (Y1 low at once, R_MIN_OFF/power_dip, BL low, 1.0 s → RUN_HOLD then W1 → G → M low, release), test_ac_loss_heat_rides_through (**regression**: W1/G/M unchanged through `lost`), test_dip_minoff_from_ac_return, test_clr_gap_timing, test_dip_renews_epoch; lastgasp:*; sense_render:test_ac_xcheck | Cross-check path into `lost` in the supervisor; LOW 18.7/19.2 dwell; F_AC_SENSE bands; A4/A5; reboot loop → A12 → rollback → E9 (deferred: needs OTA layer) |
| 10 | Watchdog policy and boot proof | partial | wdproof:test_pass, test_interrupted_then_bounded, test_latch_stuck, test_arm_stuck, test_cold_boot_without_gap, test_nvs_failure, test_ac_fail_defers, test_ac_fail_deferrals_bounded (Q-FW-11), test_flag_late_is_failed_attempt, test_flag_late_after_write_erased_and_bounded, test_flag_late_then_on_time_passes (Q-FW-20), test_flag_race_reset_between_write_and_erase, test_flag_sealed_late_rejected, test_flag_attempt_mismatch_rejected (Q-FW-20 race), test_ac_fail_stuck_10s (Q-FW-11), test_wdo_never_arrives, test_arm_set_needs_reqs_low, test_torn_flag, test_kick_window, test_kick_first_missed, test_attribution | MCU-only injection at every 10 ms kick phase (needs the target test image); display staleness / BL_PWM first frame (UI layer, deferred) |
| 11 | Frost | covered (control part) | climate:test_frost_floor (4.9/5.0/12.0/12.2 °C; 41/53/54 °F), test_frost_boot_value, test_lowlimit_below_frost, test_frost_sm, test_a13; core:test_frost_call_in_off, test_frost_no_source | admin-only is an API rule (deferred) |
| 12 | Dew point | covered | climate:test_dewpoint | — |
| 13 | BLE | deferred | — | No BLE layer in Gate 2a |
| 14 | Persistence corruption | covered | persist:test_roundtrip_and_alternation, test_torn_write_every_offset, test_both_corrupt_and_schema, test_write_failure_and_erase, test_seq_wrap, test_crc32_vector | — |
| 15–19 | HA API, delivery, A4, ntfy, PINs | deferred | — | No network/UI layer in Gate 2a |
| 20 | Wording conditions | covered (predicates) | sense_render:test_predicate_split_exhaustive, test_all_off | Word tables live in the UI layer |
| 21 | Wiring check (§2.7) | deferred | — | Commissioning layer |
| 22 | Master table and close procedure | partial | tables:test_stage1_rows, test_stage1_exhaustive, test_stage2_rows, test_stage2_exhaustive, test_proof_rows, test_proof_p5_first_exhaustive, test_proof_p6_exhaustive, test_mask_of; core:test_boot_admission_then_closed (R_ADMISSION cause boot), test_proof_abort_then_hold, test_proof_hold_auto_lift_once, test_resv_at_boot, test_resv_write_failure_blocks_close, test_mask_*; property:test_one_failed_proof_per_epoch, soak (`viol_m_without_resv` = 0: REQ_M never rises without a verified `proof_resv`) | Full close-type × fault-set matrix (only boot and AC return driven end-to-end); single_first release; row-5 3-in-1-h → E5; probe-miss persistence; PROBE_GATES_CLOSE combination table |
| 23 | External attribution | partial | tables:test_check_external_exhaustive (external only with P,P, K empty, no other full), test_check_master_short_never_backfeed (Q-FW-31, exhaustive); core:test_external_w1, test_master_short_never_backfeed | Y1 external 3-cycle W1 hold in the supervisor (Q-FW-17) |
| 24 | Restart matrix (§3.7) | partial | core:test_restart_any_reset_is_boot (origin = boot, no resumed call), test_restart_commanded_drop (first qualified not_energised after the drop, not the command time), test_restart_untrustworthy, test_dip_minoff_from_ac_return (origin = AC return, never lost_at), test_resv_at_boot, test_origin_bridges_blank_only (Q-FW-16); property:soak P3 | Outside-Y1-feed end row; installer-clear row; G prerequisite restart after unqualified sense |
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

A second bug was found by test_daily_master_test_finds_short: with `F_MASTER_SHORT` known, the
open-master pattern never qualified (Rh_sw reads powered through the short while REQ_M is low,
so MASTER_MISMATCH every window). The Y1 origin kept moving, admission never ended and the
master never re-closed. Fixed with `open_pattern_ok()` in cc_core.c (with a known master short,
the expected open-master Rh_sw reading is powered in the short's class); mutation
`M_master_short_qual_off` is killed by that test. The knock-on effect on §2.3.1 and
`cc_check_decide` is Q-FW-31.

## Lead follow-up (rulings on #5)

| Item | Done | Tests |
|---|---|---|
| Q-FW-4 off edge | Code already used e ≤ 0.10 (`CC_E_OFF_MAX`, cc_types.h); the 0.05 in this table's Q-FW-4 row was a documentation error. Source: control-spec v13.8.1 l.592 (§2.3 `off` row: e_max ≤ 0.10 ∧ peak ≤ V_OFF_MAX 1.5 V ∧ OFF_COVERAGE), l.547, l.879; power-architecture v7.6 l.1420 (§5.7 CONFIRMED_OFF) | sense_render:test_class_edges (0.10 off; 0.1001 and 0.14 ambiguous) |
| Q-FW-20 late flag = failed attempt | cc_wdproof.c: a flag commit later than 1.20 s is a non-pass, counted toward PROOF_ATTEMPTS, `flag_late` recorded; the flag is erased so the next boot does not read it as an interrupted pass | wdproof:test_flag_late_is_failed_attempt, test_flag_late_after_write_erased_and_bounded, test_flag_late_then_on_time_passes |
| Q-FW-11 deferred reads counted | AC_FAIL at step 1 defers, deferrals counted and bounded | wdproof:test_ac_fail_defers, test_ac_fail_deferrals_bounded |
| Q-FW-16 bridging only in blanking | sense_step: `gap = in_blank ∧ (qualified ∨ q == BLANK)`; outside blanking a non-qualified reading is not bridged | core:test_origin_bridges_blank_only (round 3) |
| HOM veto re-check while probing/proving | Row 4: each step re-checks the §2.3.1 vetoes; veto while ADMITTING/PROBING opens and stays open; veto while PROVING is a non-pass (`proof_hold`, cause incomplete) | core:test_hom_veto_* (3), test_hom_no_veto_closes |
| G exclusion at t1 | probe_step: G ambiguous/no_ac at t1 → G excluded, close proceeds; W1/Y1 ambiguous at t1 still blocks. Stage 2 and proof ignore only an excluded G's ambiguous reading; a *powered* excluded G is still caught | core:test_g_ambiguous_excluded_at_t1, test_w1_ambiguous_t1_no_close; tables:test_g_excluded |
| Daily master test | sched_step/daily_step: once per 24 h at a no-call moment (no W1/Y1/G call or drive), REQ_M low ≤ 1 s, row 7; result R9/R10 → nothing, R6/R7 → F_MASTER_SHORT; logged DAILY_TEST | core:test_daily_master_test, test_daily_master_test_finds_short, test_daily_master_test_waits_for_no_call |
| T_RECHECK | sched_step: with an external terminal, recheck every 10 min at a no-W1/Y1 moment; with a G call, up to 60 min; logged RECHECK | core:test_recheck_external, test_recheck_g_call_waits_60_min |
| Config-change protective stop | Superseded by Q-FW-29 below | — |

## Lead rulings, round 3 (Q-FW-11, 16, 20 race, 26–31)

| Ruling | Done | Tests |
|---|---|---|
| Q-FW-26 HOM veto during the proof | Already implemented: non-passing proof (`proof_hold`, cause incomplete) | core:test_hom_veto_proving_tctrl_invalid |
| Q-FW-27 excluded G's fault clears | sched_step: while `g_excl_fault`, the T_RECHECK timer runs; at each recheck `g_excl_try_clear` clears the exclusion fault if G is qualified, outside blanking, a valid non-ambiguous non-no_ac reading, and `powered == drv`. FAULTED also clears if nothing else holds it (no K entry, no not_responding cause, no F_OPEN, not external). Logged `G_EXCL_CLEARED(raw, drv)` | core:test_g_exclusion_clears_at_recheck (not before T_RECHECK, cleared after it, log, G runs), test_g_exclusion_stays_while_ambiguous, test_g_exclusion_not_cleared_when_inconsistent |
| Q-FW-28 60 min with a G call | Counted from the last recheck (`CC_T_RECHECK_G_MS`), unchanged | core:test_recheck_g_call_waits_60_min |
| Q-FW-29 config change field list, no reboot | `cc_core_set_cfg` change mask: 1 profile, 2 configured/not_wired, 4 power_source/dc_injected, 8 board_rev → also control = commissioning; 16 the six min timers, 32 T_INTERLOCK/CHANGEOVER, 64 frost enabled/value, 128 mains_hz/board_probe_qualified → stop and re-close only. fan overrun, A13 limit and dew point apply with no stop. Any stopping change: log CONFIG_CHANGE(mask), all calls off at once (min-run ignored, min-off counts from the stop), then `cfg_reclose_step` opens the master (`CC_MOPEN_CONFIG`) and re-closes through the close procedure as a check close (R_ADMISSION cause check). No restart. A running proof or check finishes first; a HOM close in progress at the change is a failed proof (Q-FW-26). A new mains_hz applies at the re-close, never inside a running proof. Configured timers are floored: Y_MIN_OFF ≥ spec (never shortened, spec l.1512), D_MIN_OFF ≥ 10 min, T_INTERLOCK ≥ 300 ms | core:test_config_change_protective_stop, test_config_change_opens_hom, test_config_timer_change_stops_and_readmits, test_config_prefs_no_stop_frost_stops |
| Q-FW-30 daily-test time persisted | New A/B record `CC_KEY_COUNTERS` {op_time, daily_last_op}, written at each daily test and checkpointed every 10 min (not in `lost`/`shutdown`). Due when op_time − daily_last_op ≥ 24 h; a boot is not a test. Record absent (first power-up): op_time and the period start at 0, so the first daily test is 24 h after first power-up. Record unreadable: op_time restarts at 0, the test is due now, `OP_PERSIST_FAIL` logged (not E8). op_time can lose up to 10 min on reboot (checkpoint cadence) | core:test_daily_test_persisted_boot_not_a_test, test_daily_test_due_soon_after_boot |
| Q-FW-31 known master short never backfeed | `cc_check_decide` with `master_short`: unreadable window → AMBIG_WAIT; powered → STUCK_ON (W1/Y1 block, G re-closes); off/open → CLEAR. Never BACKFEED and never re-flags the short | tables:test_check_master_short_never_backfeed (exhaustive over terminal × ρ × K); core:test_master_short_never_backfeed |
| Q-FW-20 race | Flag schema 2: `{…, attempt, committed, t_commit_ms}`. Step 2 writes the evidence unsealed (committed = 0), then seals it (committed = 1, t_commit = time of the first write) only if that write landed ≤ 1.20 s. The boot read accepts the flag only if sealed, t_commit ≤ 1.20 s and attempt = the current attempt count; otherwise it is a late/torn commit: `flag_late`, logged, a counted attempt. A reset between the write and the erase therefore cannot be read as a pass | wdproof:test_flag_race_reset_between_write_and_erase, test_flag_sealed_late_rejected (1201 rejected, 1200 accepted), test_flag_attempt_mismatch_rejected |
| Q-FW-11 AC_FAIL stuck | WAIT_AC: AC_FAIL still 1 after `CC_WD_AC_WAIT_MAX_MS` (10 s of **charged** wait: hidden time across a reset is charged at its allocation; ≤ 12.04 s wall, review round 4 #2) → failed attempt, F_AC_SENSE (`CC_WDF_AC_SENSE`) | wdproof:test_ac_fail_stuck_10s (9 999 ms waits, 10 000 ms fails) |
| Q-FW-16 dedicated test | Blank on Y1 alone keeps the origin; the same blank with a status read failure inside it moves the origin | core:test_origin_bridges_blank_only |

### Mutation check: historical run at 497944d (superseded)

This is the run reviewed at `497944d`. It is kept for history only. The current run is under
"Review round 1" below. 25 mutations, all with the expected outcome at that revision:

| Mutation | Expected | Result | Caught by |
|---|---|---|---|
| M2_req_high_layer_off | survive (documented redundancy) | survived | — |
| M2b_all_wy_layers_off | kill | killed | core:test_changeover, property:test_soak_direct_full |
| M_hom_close_veto_off | kill | killed | core:test_hom_veto_* (3) |
| M_hom_cfg_veto_off | kill | killed | core:test_hom_veto_probing_commissioning, test_config_change_opens_hom |
| M_tctrl_not_latched | kill | killed | core:test_hom_veto_proving_tctrl_invalid |
| M_g_exclusion_off | kill | killed | core:test_g_ambiguous_excluded_at_t1 |
| M_stage2_exclusion_hides_power | kill | killed | tables:test_g_excluded |
| M_daily_test_off | kill | killed | core:test_daily_master_test* (3) |
| M_daily_not_persisted | kill | killed | core:test_daily_test_persisted_boot_not_a_test |
| M_daily_test_during_call | kill | killed | core:test_daily_master_test_waits_for_no_call |
| M_master_short_qual_off | kill | killed | core:test_daily_master_test_finds_short, test_master_short_never_backfeed |
| M_recheck_off | kill | killed | core:test_recheck_external, test_recheck_g_call_waits_60_min, test_g_exclusion_clears_at_recheck |
| M_recheck_ignores_g_call | kill | killed | core:test_recheck_g_call_waits_60_min |
| M_g_excl_clear_ignores_consistency | kill | killed | core:test_g_exclusion_not_cleared_when_inconsistent |
| M_g_excl_never_cleared | kill | killed | core:test_g_exclusion_clears_at_recheck |
| M_master_short_attribution_off | kill | killed | tables:test_check_master_short_never_backfeed, core:test_master_short_never_backfeed |
| M_bridge_any_unqualified | kill | killed | core:test_origin_bridges_blank_only |
| M_cfg_reclose_off | kill | killed | core:test_config_change_protective_stop, test_config_change_opens_hom, test_config_timer_change_stops_and_readmits |
| M_cfg_timer_change_no_stop | kill | killed | core:test_config_timer_change_stops_and_readmits |
| M_flag_late_after_write_off | kill | killed | wdproof:test_flag_late_after_write_erased_and_bounded |
| M_flag_late_boot_off | kill | killed | wdproof:test_flag_late_is_failed_attempt |
| M_flag_seal_unchecked | kill | killed | wdproof:test_flag_race_reset_between_write_and_erase |
| M_flag_tcommit_unchecked | kill | killed | wdproof:test_flag_sealed_late_rejected |
| M_flag_attempt_unchecked | kill | killed | wdproof:test_flag_attempt_mismatch_rejected |
| M_ac_wait_unbounded | kill | killed | wdproof:test_ac_fail_stuck_10s |

Host test count at 497944d: 116 tests in 8 executables (current count under "Review round 1").

## Review round 1 (hw-reviewer on 497944d, issue #5 comment 7632162439)

Each finding maps to a fix, the tests that assert it, and the mutation that removes the fix
again (current run below). "Fails before" is shown by the mutation: the listed tests fail when
the fix is reverted. The new tests cannot be built against 497944d as-is (the HAL, record and
core-struct changes are part of the fixes). All tests below are **integration (sim)** unless
marked *model*.

| # | Fix | Tests | Reverting mutation |
|---|---|---|---|
| 1 | Flag commit time is measured after the durable write. A matching `confirmed` attempt record is required on boot, independent of the cleanup erase. A late or torn seal is a counted, logged failure and never enables ARM | wdproof:test_flag_commit_durable_1200_passes, test_flag_commit_durable_1201_never_passes, test_flag_confirmation_cut_rejected, test_flag_needs_matching_confirmation | M_f1_confirm_unchecked; M_flag_* |
| 2 | A frame must be complete, new (t_start after the last one), at most `CC_CLASS_MAX_AGE_MS` old and finite. `last_class_ms` advances only on a new valid window. The kick gate needs status, read-back (REQ_M included) and no internal error. The Y1-external count is per new frame. Non-finite samples invalidate the burst | review:test_f2_* (6); sense_render:test_nonfinite_samples (*model*) | M_f2_stale_frame_ok |
| 3 | ARM_SET and the close are gated on the actual read-back of all four REQ pins and fresh status. The proof blank and deadline run from the actual REQ_M edge, after the reservation write. A status fault during the proof is a non-pass without a new frame | review:test_f3_* (7), both 50 and 60 Hz | M_f3_readback_ungated |
| 4 | The HAL separates absent (`CC_SLOT_ABSENT`) from I/O error. A/B reads report `CC_PR_IO`. An erase is verified by true absence. An unreadable gate or reservation fails closed (E8 / proof_hold interrupted). Unreadable watchdog attempts are an NVS fault | review:test_f4_*; persist:test_read_io_not_absent, test_erase_requires_absence; wdproof:test_attempts_unreadable_is_nvs, test_flag_erase_loses_access | M_f4_io_is_absent |
| 5 | Origin = the first qualified not_energised after any other reading (latest plausible dropout). A failed status read is never an AC return. CHANGEOVER counts from the other channel's dropout origin. Y1 needs GAP released by CLR_GAP | review:test_f5_* (6, incl. test_f5_gap_stuck_holds_y1) | M_f5_y1_no_gap_gate, M_origin_frozen_at_loss |
| 6 | heat_on_master vetoes are re-evaluated in every phase with that phase's evidence: Y1 must read OFF (not OPEN) in the raw window. `want` is computed before the master step | review:test_f6_* (4) | M_f6_hom_open_ok, M_hom_close_veto_off |
| 7 | Lead ruling: at most one failed pulse per lift-delimited epoch. A lift needs continuous qualification and two eligible (r9/permitted r10 with t7) probes. A qualification break resets the count. A changed mask is installer-only | review:test_f7_* (3); property:test_one_failed_proof_per_epoch (oracle: ≤ 1 per lift-delimited epoch) | M_f7_lift_qual_break_kept, M_f7_lift_one_probe, M_f7_mask_changed_autolifts, M_no_proof_hold_on_nonpass |
| 8 | ARM loss with the device up re-admits as `ac_return` (AC clear ≥ 1 s). Y1 stops (fan fault) when an undriven G that the call relies on reads not_energised. AC_FAIL stuck across modelled WDO resets still reaches F_AC_SENSE within the attempt budget | review:test_f8_* (3); wdproof:test_ac_fail_stuck_across_wdos | M_f8_external_fan_loss_ignored, M_ac_wait_unbounded |
| 9 | CHECK is bounded: 1 s with no window, 2.3 s for an ambiguous reading, then no verdict → re-close as TRUST_RETURN. An inconclusive daily test is not recorded. A fault record is flushed before the timestamp. A known external feed ending is not a stuck switch | review:test_f9_* (6) | M_f9_check_unbounded |
| 10 | A stopping config change is staged during a proof/check and installed at the re-close boundary. The re-close reports cause `check`. `dc_injected` applies at the transition. Windows at the old mains frequency are rejected. A HOM veto in flight is a non-pass | review:test_f10_* (10; matrix of 5 states × 5 kinds of change) | M_f10_cfg_not_staged, M_cfg_reclose_off |
| 11 | Boot clamps a bad persisted frost setpoint (below → 5 °C, above → default) and raises A15. A runtime value that fails validation is rejected (`CC_LOG_CONFIG_REJECTED`). °F is range-checked before the multiply | review:test_f11_* (4, incl. INT_MIN/INT_MAX under UBSan) | M_f11_frost_runtime_unchecked |
| 12 | Counters schema 2 carries the Y1 start ring (persisted at each start), so Y_CYCLES spans resets. Loaded values are bounded (`cc_counters_valid`: op_time ≤ 2^45 ms, ordered starts ≤ op_time). Out of bounds or unreadable → op_time 0, daily test due, Y_CYCLES taken as spent for one window. ph_auto_lift_op > op_time is clamped. Shutdown-record API: `cc_core_counters_snapshot` / `cc_counters_merge_shutdown` (later op_time wins). Sequence order uses unsigned half-range compare, no signed cast | review:test_f12_* (5); persist:test_seq_half_range | M_f12_counters_unbounded, M_f12_y1_starts_not_persisted |
| 13 | Last-gasp V0 and RING_VALID come from the six means before the AC_FAIL edge, frozen at the loss. No valid edge → no history | review:test_f13_* (4) | M_f13_v0_at_commit |
| 14 | This section; predicate table with hand-written expected outcomes and two-way assertions (sense_render:test_predicate_table, *model*); mut.sh re-runs the legacy mutations and rejects harness errors; current run archived below | — | — |
| 15 | No path filters; actions pinned to commit SHAs; README reproduction commands use the image digest. Branch protection is the lead's step | CI run on the pushed SHA | — |

**Finding 12 limits (documented, not fixed).**
- A checkpoint loses at most the op_time since the last successful write: ≤ 10 min if writes
  succeed. A failed write is retried after 1 min.
- Reboot loops shorter than the checkpoint interval do not advance op_time. They defer the daily
  test; they never bring it forward.
- The board's shutdown record must call `cc_core_counters_snapshot`, and the next boot must call
  `cc_counters_merge_shutdown` before `cc_core_init`. That is a board-port item.

**Q-E17 / Q-E13 (lead, issue #3 comment 7633048528).**
| Item | Where | Status |
|---|---|---|
| Backlight off at AC_FAIL | power_step `lost`: BL_PWM low, `bl_on = false` | done in core; review:test_qe17_holdup_loads |
| Wi-Fi TX cap during hold-up | `cc_core_radio_tx_capped()` true through `lost` and `shutdown`; board applies it | done in core; silicon behaviour is a bench item |
| Last-gasp energy constant 0.16 J | `CC_LG_E_LB_J` = 0.16 | done; lastgasp:test_vstop_e_lb_016 |
| Q-E13 low-line policy: measured AC low → TX cap and charge pause | — | **board port** (needs the board's V_AC measurement and charger control); not in control_core |

## Review round 2 (hw-reviewer on 62a3fbf, issue #5 comment 7635294004)

Every fix has a reverting mutant in the archived run below; "fails before" means **that
reversion** fails the named assertion. The original 62a3fbf code was not replayed as a whole:
the round-2 tests use HAL, sim and struct fields that 62a3fbf lacks. Integration (sim) unless
marked *model*.

| # | Fix | Tests | Reverting mutation |
|---|---|---|---|
| 1 (F1) | Cut matrix: power cut at every write and erase in the proof (lost and torn writes, the cleanup erase). The flag is never accepted without its matching confirmed record | wdproof:test_r2_f1_cut_matrix_lost, test_r2_f1_cut_matrix_torn, test_r2_f1_cleanup_cut | M_f1_confirm_unchecked, M_flag_* (unchanged anchors) |
| 2 (F2) **blocker** | The first overdue fast tick latches `wd_off`: every REQ, REQ_M and BL_PWM is written low in that tick, calls drop, and there are no later kicks until the WDO resets the MCU. A window must have t_end > t_start, a T_WIN length within ±10 ms, and strictly advancing start and end. The new window is installed before power_step, so a sense cross-check loss acts in the same step | review2:test_r2_f2_* (9) | M_r2_f2_late_kick_no_all_off, M_r2_f2_window_len_unchecked, M_r2_f2_end_not_advancing_ok, M_r2_f2_power_before_frame |
| 3 (F3/F6) **blocker** | REQ_M is cut at T_PROOF in the 10 ms tick (incomplete), so the high time is ≤ T_PROOF + 10 ms at 50/60 Hz for any step phase or delay. NO_AC after T_BLANK is p1, with or without a window. read_pin is required, and without it everything fails closed. Two-phase reservation: phase 2 re-reads REQ pins, status (ARM, AC_FAIL) and the HOM veto on the edge step, and otherwise withdraws the reservation | review2:test_r2_f3_* (8); wdproof:test_r2_f3_no_read_pin_no_arm | M_r2_f3_req_m_not_cut, M_r2_f3_no_ac_after_blank_ignored, M_r2_f3_edge_status_unchecked, M_r2_f3_hom_veto_both_off, M_r2_f3_missing_read_pin_reads_low, M_f3_readback_ungated |
| 4 (F4) | An unreadable WD flag (I/O) is an NVS fault, not torn. A foreign-schema flag takes the torn path. Attempt-record fields are range-checked (attempts ≤ MAX, booleans 0/1). A core reset after the phase-1 reservation write is an interrupted proof | wdproof:test_r2_f4_*; review2:test_r2_f4_reset_after_resv_write; core:test_resv_at_boot | M_r2_f4_flag_io_is_absent, M_r2_f4_att_range_unchecked |
| 5 (F5) | During a proof, only a genuine blank bridges the §3.7 origin (status, read-back, reference and AC trusted). A reference fault, read-back mismatch or published NO_AC inside the blank moves the origin to that step. Control: a clean blank keeps it (`origin_bridge`) | review2:test_r2_f5_* (4) | M_r2_f5_proving_bridges_any, M_r2_f5_no_ac_bridged |
| 6 (F7) | The proof_hold lift is recorded only if the gate flush succeeds; otherwise RAM returns to the persisted hold. A mask-changed latch is flushed at once | review2:test_r2_f7_lift_flush_fail_keeps_hold | M_r2_f7_lift_not_durable, M_f7_* |
| 7 (F8) | An undriven G that Y1 relies on stops Y1 when it is no longer confirmed powered (unknown/ambiguous too, not only not_energised; Q-FW-40). Wall bound: Q-FW-39 | review2:test_r2_f8_undriven_fan_unconfirmed_stops_y1; wdproof:test_ac_fail_stuck_* (4) | M_f8_external_fan_loss_ignored (re-anchored) |
| 8 (F9) | The daily verdict needs a window acquired inside [t0, t0 + 1 s]. The test is done (and daily_last_op advanced) only if the gate flush is durable; otherwise it stays due and retries | review2:test_r2_f9_daily_gate_write_fails, test_r2_f9_daily_frame_after_deadline | M_r2_f9_daily_late_window_ok, M_r2_f9_daily_done_without_durable |
| 9 (F10) **blocker** | BOOT_HOLD is a floor in master_step for every close type. A staged config, including mains_hz, is installed at the start of the step, before its window is judged. dc_injected applies from LOW, and from LOST at the AC return | review2:test_r2_f10_* (4) | M_r2_f10_boot_hold_floor_off, M_r2_f10_stage_after_window, M_r2_f10_dc_from_low_ignored, M_r2_f10_dc_at_return_ignored |
| 10 (F12) | A Y1 start is charged by a durable counters write **before** the edge. A failed write rolls back and Y1 does not start (Y1_CHARGE_FAIL, R_NOT_READY). A reset at the edge keeps the charge | review2:test_r2_f12_* (2) | M_r2_f12_charge_failure_ignored |
| 11 (F13) | vring cadence contract: the newest mean ends ≤ 12 ms before the edge, and slot j is 10j ± 2 ms older. Otherwise there is no history, and V0 = CC_LG_V0_NO_HISTORY (asserted through cc_lg_params) | review2:test_r2_f13_* (5) | M_r2_f13_phase_unchecked, M_r2_f13_spacing_unchecked |
| 12 (F14) | mut.sh: a sanitizer abort is reported as `killed-sanitizer` and counted. A bare crash without a Unity summary or sanitizer report is `crashed`, always a mismatch, and totalled separately (`HARNESS CRASHES`) | this table; archived log | — |

**Bug found by the round-2 tests.** A published NO_AC inside the proof blank was still bridged,
so the origin did not move. test_r2_f5_no_ac_in_proof caught it, and `gap` now excludes NO_AC
(M_r2_f5_no_ac_bridged).

**Sim additions (test infrastructure).**
- Opt-in TPS3430 WDO model: t_WD 1840 ms from the last WDI pulse. It resets the MCU.
- Torn writes (the second half is corrupted, then power is cut).
- A power cut after N erases, and a count of landed writes.
- Tests that rely on a late kick being followed by a reset enable the model.

**Limits.** These are host-model results. WDO timing, flash write/erase atomicity, tRST and boot
latency on the S31 are bench items (G-E gates). The three-way layered defences (read_pin, HOM
veto) are shown by combined mutants. The single-layer HOM edge re-check is a documented
survivor.

**Board-port items recorded here (not in control_core).**
| Item | Source | Status |
|---|---|---|
| Stop RGB scan-out at AC_FAIL | Q-S31-3 (lead) | board port: LCD peripheral stop in the AC_FAIL ISR path; core already drops BL |
| Low-line policy: TX cap and charge pause when measured AC is low | Q-E13 (lead) | board port: needs V_AC measurement and charger control |

### Mutation check: current run

`firmware/test/mutation/mut.sh` runs on builder.mi in `espressif/idf:v6.1@sha256:81893c71…`. A
suite that is missing, crashes without a Unity summary, or exits non-zero without a FAIL line is
a harness error. It never counts as a survival. The raw log is archived in
`firmware/mutation-runs/`, named by the git tree hashes of `firmware/components` and
`firmware/test` it ran against (outside both trees, so archiving it does not change them).

Current run: see "Round 9" below (the archive named there supersedes this paragraph).

Previous archive (control-spec v0.8l): `firmware/mutation-runs/components-a84775c_test-e36c165.log` (from `git archive` of d9adbf5). **297 mutations, all with the expected outcome: 293 killed, 4 expected survivors, 0 harness crashes** (corrected in round 9 #7: this paragraph and the #5 handoff said 296 / 292; the log has 297 outcome lines, 293 `killed (expected)` and 4 `survived (expected)`). The v0.8l work added 99 net: 198 + 99 = 297 (`M_hu*`, `M_cell_*`, `M_du*`, `M_tx1*`, `M_lowpk_*`, `M_wdp_*`, `M_rsst_*`; the equivalent `M_du5_old_poll` was dropped; section "Control-spec v0.8l"). An earlier full run on 24dac27 was the same except for two mutants (`M_du5_read_err_ok`, `M_rsst_no_overdue`) that failed to build under `-Werror`; both were fixed in d9adbf5 and the whole run repeated.

Previous archive (round 8 final): `firmware/mutation-runs/components-23c97a8_test-f83ae9f.log` (review round 7 #1, from `git archive` of d20407d; the tree hashes match every later commit that changes neither tree). **198 mutations, all with the expected outcome: 194 killed, 4 expected survivors, 0 harness crashes.** Review round 7 adds 8 (`M_r7_1_slot0_stamp`, `_vrc_proxy`, `_first_by_order`, `_unstamped_used`, `_vac_ok_count`, `_gain`, `_offset`, `_ch0_flag_ignored`) and removes `M_r6_4_unstamped_early`: 191 − 1 + 8 = 198. `M_r6_dead_line_no_peak` and `M_r6_pfb_peak_ok_ignored` are re-anchored to the CH0 path.

Previous archive (round 8): `components-a99ce29_test-054708b.log`, **191** mutations (187 killed, 4 expected survivors, 0 harness crashes). Round 8 added 9: `M_q53_no_pend`, `_boot_ignores`, `_corrupt_is_clear`, `_no_por_clear`, `_clear_on_fail`, `_confirm_skipped`, `_wfail_4`, `_wfail_2`, `_installer_clear_keeps_set`: 182 + 9 = 191. It also restored the newline before the final summary in `mut.sh` (the harness-crash count line had been joined to the cleanup `rm`, so earlier logs don't print it).

Older archive (round 7): `components-a36b0b4_test-6becd84.log`, **182** mutations (178 killed, 4 expected survivors).

Earlier archive (round 6): `components-2366544_test-512fda4.log`, **170** mutations (166 killed, 4 expected survivors). Round 7 removes `M_r6_pfb_t_ret_at_end` (anchor replaced), re-anchors `M_r5_3_dip_interrupted` (the dip now needs sub-16 V evidence) and adds 13: `M_r6_1_sched_in_hold`, `_trigger_in_hold`, `_cfg_in_hold`, `M_r6_2_dip_no_evidence`, `_nan_is_sub16`, `_late_evidence_ignored`, `_cut_not_required`, `M_r6_4_ret_half_start`, `_ret_t_end`, `_ts_unchecked`, `_stamp_floor`, `_unstamped_early`, `M_r6_5_missed_two_polls`: 170 − 1 + 13 = 182. A targeted run first showed `M_r6_1_trigger_in_hold` / `_cfg_in_hold` surviving (no test covered those starts in the hold); `test_r6_1_trigger_check_in_hold_waits` and `_config_reclose_in_hold_waits` were added and both now die.

Earlier archive (Q-FW-52 with the electronics values): `components-555d75d_test-dfd451f.log`, **151** mutations (147 killed, 4 expected survivors). Round 6 removes the 13 step-level Q-FW-49/51/52 mutants listed under round 5, adds the 20 `M_r6_*` (`cc_pfb`) and 12 `M_r5_*` mutants: 151 − 13 + 20 + 12 = 170. It re-anchors `M_r4_q2_hom_lost_no_defer` / `_unsafe_ignored` (the HOM veto now also covers the hold) and `M_r4_f3_demand_change_in_lost` (the call freeze now covers the hold; the mutant removes only the LOST term). `M_q48_inconclusive_is_failure` needed a forward declaration of `proof_nonpass` because `resv_check` now calls the inconclusive path. A first full run on the pre-fix tree caught those 4 stale anchors as a MISMATCH; it is not archived.
Earlier archive (Q-FW-50 + Q-FW-51): `components-2b4dad9_test-4c0d4bb.log`, **142** mutations (138 killed, 4
expected survivors). Q-FW-52 adds `M_q52_compare_xcheck`, `_stuck_high_ignored`, `_stuck_low_ignored`,
`_band_hi_collapsed`, `_band_lo_collapsed`, `_tw_window`, `_below_early`, `_below_no_sampler_check` and
`_peak_ok_ignored`, and re-anchors `M_q51_no_return_suspend` / `_suspend_whole_loss` and `M_q50_no_meas_error`
(16.85 V): 142 + 9 = 151. A targeted run of the `M_q48_*` / `M_q49_*` / `M_q50_*` / `M_q51_*` / `M_q52_*` mutants (30/30 as expected) preceded the full run.

Earlier archive (Q-FW-47/48/49): `components-c82a4cb_test-730494a.log`, **136** mutations (132 killed, 4
expected survivors). Q-FW-50 adds `M_q50_no_meas_error` and re-anchors `M_q48_retry_ignores_vll`; Q-FW-51
adds `M_q51_limit_1666`, `_no_return_suspend`, `_suspend_ignores_ac_ok`, `_suspend_unbounded` and
`_suspend_whole_loss`: 136 + 1 + 5 = 142. A targeted run of the `M_q49_*` / `M_q51_*` mutants preceded the full run.

Older archive (Q-FW-45/46): `components-bd8ae5b_test-ce7c406.log`, **119** mutations (115 killed, 4 expected
survivors). Q-FW-47/48/49 added `M_r5_hold_over_bound`, `M_q47_sense_not_suspended`, 11 `M_q48_*` and 4 `M_q49_*`:
119 + 17 = 136. `M_q45_never_latch`, `M_q45_latch_inside_bound` and `M_r2_f3_edge_status_unchecked` are
re-anchored on the new latch and gate lines.

Older archive (review round 4): `components-d62b925_test-1875c0f.log`, **111** mutations (107
killed, 4 expected survivors). Q-FW-45/46 removes `M_r4_f4_no_ac_exempts_undriven` / `_driven` and adds 8
`M_q45_*` and 2 `M_q46_*`: 111 − 2 + 10 = 119.

**Found by the Q-FW-45/46 full run.** The first full run, at `df572b4`, reported MISMATCH:
`M_f7_mask_changed_autolifts` survived, because the new Q-FW-46 latch re-latched installer-only one
sense window later. `test_f7_mask_changed_installer_only` now checks the same-step latch in RAM and
in the flushed gate record, and kills it (section "Q-FW-45 and Q-FW-46").

**Found by the review-round-4 full run.** The first full run, at `786bd87`, reported MISMATCH. Four
older mutants no longer applied after the round-4 edits: `M_ac_wait_unbounded`,
`M_r3_f8_edge_with_charge`, `M_r4_q2_hom_lost_no_defer` and `_unsafe_ignored`. They are re-anchored and
killed. `M_r4_f3_demand_change_in_lost` survived: the HOM test drives no W1, and the direct test's
temperature change requests no full tick inside the loss.
`test_r4_f3_direct_demand_change_frozen_in_lost` kills it.

Previous archive (round-4 rulings): `components-5d0853e_test-b485c18.log`, **93** mutations (89
killed, 4 expected survivors). Review round 4 adds 18 `M_r4_f*` mutants: 93 + 18 = 111.

**Found by the round-4-rulings full run.** `M_r3_f3_flag_not_written`, `_flag_ignored_at_boot` and
`_torn_ignored_at_boot` survived the first run at `7d876e5`. Stage-1 r4 needs a non-empty mask, so after
Q1 every r4 reservation is masked and boot makes it installer-only on that basis alone. The F3 record
still decides the cause shown (`mask_changed` against `interrupted`), and `r4_fault` now asserts it for
every kind. All three are killed again.

Previous archive (round 3): `components-fb6bbfa_test-41bb8e7.log`, **88** mutations (84 killed, 4
expected survivors). Round 4 adds 5 `M_r4_*` mutants: 88 + 5 = 93.

Older archive (round 2): `components-ddb6793_test-eb496e4.log`, **69** mutations (65 killed, 4
expected survivors). The round-2 text here said 67/63; the log was right and the text was stale
(round 3 finding 10). Round 3 adds 19 `M_r3_*` mutants: 69 + 19 = 88. The survivors are each a single layer of a two-layer defence:

| Survivor | Why it survives | Combined mutant (killed) |
|---|---|---|
| M2_req_high_layer_off | prereqs OTHER_ON/CHANGEOVER already prevent W1+Y1 (lead ruling) | M2b_all_wy_layers_off |
| M_f1_confirm_layer_off | an unconfirmed attempt also has proof_seq 0, which never matches (seq starts at 1) | M_f1_confirm_unchecked |
| M_f7_lift_qual_break_layer_off | the qual_since check at each probe also resets the count | M_f7_lift_qual_break_kept |
| M_r2_f3_edge_hom_veto_layer_off | the heat_on_master close veto in master_step sees the same step's input before the phase-2 edge re-check | M_r2_f3_hom_veto_both_off |

Round 2 changes to the mutation set:
- 24 new `M_r2_*` mutants.
- `M_ac_wait_unbounded`, `M_f12_y1_starts_not_persisted`, `M_daily_not_persisted` and
  `M_f8_external_fan_loss_ignored` were re-anchored to the round-2 code. A non-applying sed is a
  harness error, and a first run caught two stale anchors that way.
- `M_f3_readback_ungated` survived that first run. The F2 `wd_off` latch now also blocks ARM_SET
  for a pin stuck from boot, which shadowed the read-back gate in the round-1 tests. The new
  test_r2_f3_pin_sticks_at_boot_hold_end exercises the gate inside the window before the kick
  goes late, and kills it.

Previous archive (round 1): `components-3686f3a_test-195ce23.log`, 45 mutations, as expected.

Legacy mutations re-run: M_origin_frozen_at_loss, M_no_proof_hold_on_nonpass, M_ride_through_reverted (all killed). The per-mutant `:FAIL` lines in the log name the catching tests.

## Review round 3 (hw-reviewer on 3b4b297, issue #5 comment 7636818416)

Lead rulings on #4 and #6: issue #5 comment 7636832039. Tests are in `test/host/test_review3.c`
(35, integration on the sim). Each fix has a reverting `M_r3_*` mutant in the archived run below;
"fails before" means that reversion fails the named test.

| # | Fix | Tests | Reverting mutation |
|---|---|---|---|
| 1 **blocker** | The kick re-reads status and the REQ/REQ_M read-back inside the 10 ms tick that pulses WDI; it never uses values cached by the last control step. A pin stuck, REQ_M dropped or a status read failure since the step withholds the kick | test_r3_f1_kick_control, _kick_pin_stuck_since_step, _kick_m_dropped_since_step, _kick_status_fail_since_step | M_r3_f1_kick_cached |
| 2 **blocker** | Phase 2 of the reservation re-evaluates every master-close gate on the edge step (prereqs, lockout, read-back, ARM, AC_FAIL, HOM veto) through one `close_gates_ok`; a gate that fails withdraws. During PROVING the gates are held, and a lockout or read-back loss aborts the proof. The probe ignores a window that reports NO_AC. The REQ_M cut is swept at off-grid phases | test_r3_f2_ac_return_prereq_at_edge, _ac_return_control, _lockout_in_proof_aborts, _readback_loss_in_proof_aborts, _probe_skips_no_ac_window, _m_cut_off_grid_sweep | M_r3_f2_edge_gates_partial, _step2_gate_not_held, _cut_past_deadline, _probe_no_ac_used, _proof_readback_ignored |
| 3 | R4 (mask-changed) is made durable before anything is erased: under a reservation the record is rewritten flagged mask_changed (boot reads it as installer-only), then the gate is flushed. If the gate does not land, the reservation is not withdrawn but kept in NVS as evidence (orphan) until a later gate flush lands; the attempt stays counted. Boot honours the flag and a torn record. Cut/fail at every point is covered. If both writes fail and a reset follows, the outcome is INTERRUPTED (open question 1) | test_r3_f3_r4_* (8) | M_r3_f3_flag_not_written, _flag_ignored_at_boot, _torn_ignored_at_boot, _orphan_erased |
| 4 | AC_FAIL wall bound restated per the lead ruling: report at the first dispatch after a bounded dead interval. The boot-time hidden charge is `min(tWDU_max − ckpt_at, CKPT + POLL + 2·FLASH_OP) + tRST_max + now`, which is ≥ the real dead time. Bound was 12.64 s wall; **superseded by round-4 review #2: 10 s charged, 12.04 s wall** (below); 18-case sweep of WDO phase, boot latency and flash time | test_r3_f4_ac_fail_wall_sweep; wdproof:test_ac_fail_stuck_* | M_r3_f4_boot_time_uncharged |
| 5 | An undriven G that Y1 relies on stops Y1 unless G is *qualified* energised: status failure, no frames, reference fault or AMBIGUOUS all count as unconfirmed. An AC loss is the control (handled by the power path, not a fan fault) | test_r3_f5_undriven_fan_status_fail, _no_frames, _ref_fault, _ac_loss_control | M_r3_f5_fan_authority_unqualified, M_r3_f5_no_frame_is_blank |
| 6 | A check window delivered after the check ceiling gives no verdict (TRUST_RETURN), never a late pass. CHECK and G interruption bounds measured (below) | test_r3_f6_check_late_delivery, _g_interruption_bound, _g_interruption_bound_y1_admission | M_r3_f6_late_delivery_verdict |
| 7 **blocker** | A staged config is installed at the first step with no proof or check running, independent of the re-close flag, so an AC loss that ends a proof (proof_hold, cause interrupted) cannot strand it. A config change in `lost`/`shutdown` does not drop W1/G (§3.4 precedence 2 over 5); the protective stop and re-close are taken at the AC return, and the shutdown drops everything itself | test_r3_f7_staged_cfg_survives_ac_loss, _cfg_change_in_lost_rides_through, _cfg_change_in_lost_then_shutdown | M_r3_f7_staged_cfg_stranded, _cfg_stop_in_lost_at_set, _cfg_stop_in_lost_protect |
| 8 | The Y1 charge write and the edge are at different steps: the edge step re-evaluates every prerequisite on a fresh window taken after the write. A change during the charge, or a torn charge, gives no edge; a stale pending charge is re-stamped, not a new start; a reset while pending keeps the charge | test_r3_f8_prereq_change_during_charge, _charge_torn_no_edge, _reset_while_pending_keeps_charge | M_r3_f8_edge_with_charge |
| 9 | Last-gasp V0 is edge-relative: the newest mean must end within the edge tolerance and the window must be gap-free; V0 = max(slot 4, slot 5), conservative at every phase and ±1 ms jitter | test_r3_f9_newest_not_at_edge, _gap_in_window, _v0_conservative_any_phase | M_r3_f9_v0_slot5_only |
| 10 | mut.sh: any bare harness crash sets the failing exit; `MUT_DRY=1` checks every anchor without building; 8 stale anchors fixed; two mutants rewritten to build under `-Werror` (M_f8_external_fan_loss_ignored, M_r2_f13_phase_unchecked). Totals in this file now match the archived log | archived log | — |

**Port timing contract.** Written in `cc_hal.h`: `now_ms` from reset release, `tick10` ≤ 10 ms,
step lag 0–9 ms (sim `step_skew_ms`), flash op ≤ 600 ms, reset release to proof step 1 ≤ 1200 ms.
These are allocations to be confirmed on the bench (W9, HD-5); 1200 ms must stay below tWDU min.

**#4 derivation (round 3, superseded).** The round-3 figure was 10000 (charged wait) + 10 (poll) +
600 (checkpoint write) + 230 (tRST max) + 1200 (boot to step 1) + 600 (terminal write) = 12640 ms of
wall time. Round-4 review #2 showed the terminal write could be torn by a WDO and repeat; the outcome
is now latched before any write, so the 600 ms terminal write leaves the bound: **10 s charged, 12.04 s
wall** (round-4 review section). The 10 s is always the *charged* AC_FAIL wait; the 12.04 s is the
latest *wall-clock* time from the deferral to the published outcome. Sweep (round 3): raised between
3417 and 10360 ms of wall time over 18 cases. The early end is the conservative over-charge: with WDOs
every 400 ms, hidden time is charged at its allocation, so F_AC_SENSE can be raised after as little as
3.4 s of real wait.

**#6 figures (measured on the sim; scenario results, not maxima).**
- CHECK: verdict or no-verdict by 1000 + 100 ms in BLANK (window ceiling + step); a late window is
  no verdict. The ambiguous-then-resolving ceiling (2.3 s) is swept in round-4 review #5.
- G interruption = check end + gate + re-close (≤ `G_RECLOSE_MAX_MS` 2000). Conditions of the two
  figures: direct profile, user mode FAN with no other call, W1 external, a T_RECHECK CHECK that gets
  no window inside its 1 s bound (frames withheld; kick disabled to isolate the check path), the
  default configuration, no other fault and no AC event:
  - Y1 not configured: gate = TRUST_RETURN 10 s; G back at **11.7 s** (gate 11.1 s, re-close ≈ 0.6 s).
  - Y1 configured with the default 5 min min-off, and the probe not gating the close: gate = Y1
    min-off from the master open; G back at **301.7 s** (gate 300 s).
  A longer Y1 min-off, a later origin, a failed re-close or a fault extends them.
- A sampler stall during a check is not bounded by this: kicks stop at CLASS_MAX_AGE 200 ms and the
  WD_LATE_OFF / WDO path takes over.

**Mutation set changes, round 3.** 19 `M_r3_*` mutants added (88 total). A Y1 charge-slack mutant
was tried and dropped: the slack is conservative and no test observable distinguishes it.

**Found by the full run.** `M_r2_f10_boot_hold_floor_off` survived: round 3 F2 put BOOT_HOLD in
`close_gates_ok`, which shadowed the REQ_M-rise check in test_r2_f10_early_cfg_change_no_y1_holds_boot.
The master_step floor still matters (with it removed, ARM_SET is pulsed before BOOT_HOLD). The test
now samples every step until the hold ends and asserts no ARM_SET pulse and the master open; the
mutant is killed again.

**Board-port items (round 3 additions).** Q-E17 (backlight off at AC_FAIL, Wi-Fi TX cap during
hold-up, last-gasp energy 0.16 J) and Q-E13 (low-line TX cap and charge pause) remain board-port
items, recorded in the round-1/round-2 tables above.

## Round 4 (lead rulings on the round-3 questions, issue #5 comment 7639000123)

Tests are in `test/host/test_review3.c` (4 new tests plus added asserts; 39 in the file). Each fix
has a reverting `M_r4_*` mutant in the archived run.

| # | Ruling | Change | Tests | Reverting mutation |
|---|---|---|---|---|
| Q1 | An intact reservation for a mask-change proof with no readable outcome is installer-only; ordinary interrupted proofs stay auto-liftable | The reservation is written with `CC_RESV_F_MASKED` when the proof runs under a mask (K ≠ ∅). The R4 result is only known during the probe, after the reservation is written, so every masked proof is marked: the masked condition is the only one known in advance. At boot, an intact reservation with that flag (or with an unreadable record, K ≠ ∅ from the gate) and no outcome → `proof_hold`, cause INTERRUPTED, installer-only. An unmasked one stays auto-liftable. In-session AC returns are unchanged (the outcome is still in RAM) | test_r4_q1_masked_resv_at_boot_installer_only, _unmasked_resv_at_boot_auto_liftable; test_r3_f3_r4_both_fail_reset (now: installer-only, no lift after 60 min, installer clear works) | M_r4_q1_masked_flag_not_set, M_r4_q1_masked_ignored_at_boot |
| Q2 | Classify the heat_on_master veto during `lost` | `hom_unsafe_veto()` (classification below). In `lost` only that class opens the master; the rest wait for the AC return, which re-evaluates the full `hom_veto` | test_r4_q2_hom_rides_through_lost, _hom_unsafe_veto_in_lost | M_r4_q2_hom_lost_no_defer, M_r4_q2_hom_lost_unsafe_ignored |
| Q3 | V0: the value that is conservative for the guaranteed-branch admission and V_STOP; min unless max is shown conservative | **Kept max(slot 4, slot 5)**, shown conservative below | test_r3_f9_v0_conservative_any_phase (both ramp directions, now also asserting V_STOP ≥ truth, E_adm ≤ truth, `guaranteed` unchanged) | M_r4_q3_v0_min (min fails: V0 below the start OCV on the rising ramp) |
| Q4 | Re-close G fan-only first, Y1 follows its min-off | **Not implemented: challenged** (below) | — | — |
| Q5–8 | Noted | HOLD_TRIP decay, the sampler-stall path and boot/flash timing are bench items (W9, HD-5, G-E1 to G-E5). The round-3 Y1 charge-slack mutant stays dropped: the slack is conservative and no test can see it | — | — |

**Q2 classification (checked against control-spec §3.4: precedence 2, unsafe output state, above 5,
ride-through).**

| Veto | Class | In `lost` |
|---|---|---|
| Y1 driven, or Y1 reading FULL / HALF_POS / HALF_NEG / AMBIGUOUS under a W1-only close | unsafe output | opens at once |
| Any configured terminal reading AMBIGUOUS | unsafe output (unknown terminal state) | opens at once |
| Any installer fault (`installer_fault_other`: stuck, unexpected-live, master short, unknown, AC/hold-timer protections) | unsafe output | opens at once |
| Row 3 faults (K ∋ Y1, stuck unknown, unexpected live, E8 NVS) | unsafe, handled by `row3()` before row 4 | opens at once (unchanged) |
| power ≠ ok | stop (the loss itself) | deferred |
| commissioning; configuration re-close pending | bookkeeping stop | deferred to the AC return (the round-3 F7 config path) |
| T_ctrl invalid; sense not qualified; W1 not reading powered | no evidence while AC is gone | deferred |
| Y1 `out` = NO_AC / UNKNOWN | no evidence either way | deferred (this is what `lost` publishes) |

`lost` lasts until the AC returns or the shutdown, which opens everything itself.

**Q3: why max is the conservative choice.** In this design V0 is used only through V0_hi → V_REQ → V_STOP,
and E_adm follows from V_STOP. power-architecture.md §3.2 (l.492): "Firmware uses V0_hi = V0_meas + 0.020,
so V_REQ(V0_hi) ≥ V_REQ(true V0)". V0_hi has to bound the true start OCV **from above**: a higher V0
gives a higher V_REQ, so V_STOP is higher, the stop comes earlier and less is admitted. The same section
sets V0_hi = 2.55 V (the charger maximum) when there is no valid history: the high value is the safe
one. `LG_GUARANTEED` depends on RING_VALID, not on V0. Slot 5 ends in [edge−60, edge−50] ms and slot 4
in [edge−50, edge−40] ms, so the true 50–60 ms mean lies between them on a monotone ramp. max is therefore
≥ truth on rising and falling ramps alike. min is below truth on a rising ramp; it would under-state
V_REQ and over-admit. The test asserts `v0 ≥ truth`, `V_STOP(est) ≥ V_STOP(truth)`,
`E_adm(est) ≤ E_adm(truth)` at 2.40 V and equal `guaranteed`, for both directions at every phase and
±1 ms jitter.

**Q4: challenge (one round).** Re-closing the master fan-only before Y1's min-off conflicts with the
spec of record:
- control-spec §2.3.2 step 3 (l.858–861) applies the Y1 min-off gate to **every** close when Y1 is
  configured and the effective `PROBE_GATES_CLOSE` is 0, or K ≠ ∅, or the last proof did not pass.
- The K = {G} bullet (l.845–848) says step 3 applies "whatever `PROBE_GATES_CLOSE` says".
- l.31: "Q-M1 decided: the Y1 min-off gate stays until bench T5/S2 prove the probe".

G is powered only through the master. A fan-only close re-energises the master, so an undetected Q_Y
short would start the compressor inside its min-off. The probe cannot rule that out until T5/S2 pass,
and the proof finds it only after the edge (T_DETECT). That would defeat an equipment-protection gate.

Options for the lead (or Stefan, for a spec change):
- (a) keep Q-M1 and accept a G outage of about 5 min (measured 301.7 s, round 3 #6);
- (b) re-close fan-only early only when the effective `PROBE_GATES_CLOSE` = 1, where step 3 already
  does not wait, so nothing changes;
- (c) a spec change after bench T5/S2.

Firmware keeps (a) until the lead rules.

## Review round 4 (hw-reviewer on b96c271, issue #5 comment 7639938173)

Lead routing: issue #5 comment 7639946918. Tests are in `test/host/test_review3.c` (57 in the file)
and `test/host/test_lastgasp.c`. Each fix has a reverting `M_r4_f*` mutant (18) in the archived run;
"fails before" means that reversion fails the named test. Injected state is named where a test uses it.

| # | Fix | Tests | Reverting mutation |
|---|---|---|---|
| 1 **blocker** | The phase-2 REQ_M edge re-checks `admission_remaining()` (the current §3.7 Y1 origin + min-off) as well as the entry to PROBING. A qualification break after the reservation moves the origin; the edge withdraws and the full shared-master re-close waits for the new dwell. No fan-first bypass | test_r4_f1_admission_at_edge_after_qual_break (REQ_M rise ≥ new origin + min-off; no REQ_G/REQ_Y1 edge before it; RESV_WITHDRAWN logged) | M_r4_f1_edge_no_admission |
| 2 **blocker** | The AC_FAIL outcome is latched in RAM before any write: on a resume that has made no progress (the charge already ≥ 10 s) it is returned at once. The terminal record is then written by `cc_wdp_service` only when a worst-case 600 ms write ends before the next kick is due (fits inside tWDU min 1360 ms from reset release), so it can never straddle a WDO; until it lands, every resume re-latches the same outcome with one counted attempt. **10 s charged; 12.04 s wall** = 10000 + 10 (poll) + 600 (checkpoint in progress) + 230 (tRST max) + 1200 (boot to step 1), below the 13 s limit, so no new ruling was needed. Sweep: 1184 cases with independent cold-boot latency, first flash time, resume latency, checkpoint and terminal write times, WDO phase, kicks on/off and 0–3 consecutive terminal tears; latched between 1.49 and 10.95 s of wall time; one counted attempt, all requests low and no pre-proof kick in every case | test_r3_f4_ac_fail_wall_sweep (rewritten), test_r4_f2_slow_resume_terminal_never_hides_outcome | M_r4_f2_term_write_first, _service_no_fit, _resume_no_progress |
| 3 **blocker** | `hom_unsafe_veto()` acts in `lost` only on trustworthy evidence: hardware trips (lockout), latched faults (K ∋ Y1, ext_energised, master short, unexpected live, stuck unknown), Y1 driven, and a fresh, valid window (status valid, no confirmed loss, no sense-reference fault, V_AC ≥ the NO_AC threshold, channel raw valid and outside its blank) that reads Y1 powered or any configured channel ambiguous. NO_AC, missing, stale or invalid frames and ordinary stops (F_AC_SENSE, F_HOLD_TIMER, E8, E5, config, T_ctrl invalid) are deferred to the AC return. The W1 NO_TEMP stop no longer acts in `lost`. A demand change is deferred by the call freeze in `lost`. The ordered shutdown is unchanged | test_r4_f3_direct_w1_g_ride_through_lost, _hom_rides_through_untrusted_and_demand_change, _direct_demand_change_frozen_in_lost (W1 past min-run, mode OFF in `lost`: the full tick runs, W1 held until the return), _hom_trusted_y1_powered_in_debounce, _hom_hw_trip_in_lost, _ordered_shutdown_kept (real windows and status through loss, clear debounce and return) | M_r4_f3_untrusted_window_vetoes, _demand_change_in_lost, _no_temp_in_lost, _trusted_y1_ignored |
| 4 | The fan-authority rule exempts NO_AC only once the loss is **confirmed** (`ac_loss`, power `lost` or `shutdown`), for an undriven and a driven G. A status-valid dip below the NO_AC threshold with AC_FAIL clear and the cross-check not elapsed stops Y1 as a fan fault (no Y1 fault latched). True loss and a genuine switching blank are the controls (the blank is modelled by setting `last_cmd[T_RHSW]` = now: injected state) | **Superseded by Q-FW-45** (section below): an unconfirmed dip now holds for the PFB bound instead of stopping Y1. Kept: confirmed loss exempts; test_r4_f4_undriven_fan_unconfirmed_in_real_blank (real-blank control, now with a failed status read as the unconfirmed state) | M_r4_f4_* removed (equivalent under Q-FW-45); see M_q45_* |
| 5 | Ambiguous-then-resolving CHECK windows swept around the 2.3 s ceiling (`CC_CHECK_AMB_MAX_MS`). Window end / delivery (ms after the check start) → result: 2200/2200 verdict; 2290/2300 verdict; 2300/2300 verdict; 2200/2400, 2390/2400, 2400/2400 no verdict at 2.3 s; 2290/2310 and 2310/2310 no verdict (a window acquired on time but delivered late is not used). Verdict, TRUST_RETURN and the G pin-to-pin time (2.9–3.0 s with a verdict, 12.9–13.0 s without) are asserted separately. Q4's full admission is kept | test_r4_f5_check_ambiguous_resolving_sweep | M_r4_f5_amb_ceiling_late (also M_r3_f6_late_delivery_verdict) |
| 6 | Every core flash write/erase stamps `io_end` (HAL time after it). The Y1 edge needs a window with `t_start ≥ io_end` as well as after the charge, so a routine write in the edge step defers the edge to a post-write window; the charge freshness is then re-evaluated at that step and re-stamped if SLACK has passed. Swept: write 0–1200 ms in the edge step (kick disabled to isolate, as in the clock-jump tests) and 0–1200 ms with the kick live (≥ 900 ms the late-kick all-off also prevents the edge); a W1 veto arriving during the write (0, 200, 950 ms, kick on and off). Asserted: no Y1 rise on the pre-write window, rise − persisted stamp ≤ SLACK, one start (re-stamp, never a second), no rise after a veto | test_r4_f6_routine_write_ages_edge_evidence, _veto_during_routine_write | M_r4_f6_edge_ignores_io_end |
| 7 | No valid live sample policy: `cc_vring_max50` uses only valid, finite samples and returns NAN with none. In the sequencer, no live sample means nothing admitted by E_adm, no HA/ntfy (not even under `guaranteed`), and an in-flight HA/ntfy step sees V_STOP as reached. Flash completion and a `guaranteed` persist (neither V-gated, §2.4 step 3) keep their order. A flagged-invalid high or infinite sample is ignored, so it cannot hide V_STOP. Tested separately from V0 history | test_r4_f7_max50_empty_and_all_invalid, _max50_flagged_high_nonfinite, _no_live_sample_guaranteed, _no_live_sample_not_guaranteed, _ha_live_lost_stops, _valid_low_rail_flagged_high | M_r4_f7_max50_ignores_valid, _no_live_not_stop, _no_live_admits_ha |
| 8 | Masked proof_hold recovery from real input windows, K = {G} stuck_on FULL with the short present. Permitted: an ambiguous-Rh_sw proof failure under the mask → auto-liftable hold; one eligible r10/t7 probe; a qualification break (sense-reference fault frame); the lift comes ≥ 10 min after the break with ≥ 2 fresh probes; no REQ_M edge from the hold to the lift, then exactly one (the new epoch's proof). Forbidden: a masked proof interrupted by a reset (Q1) is installer-only; with r10/t7 still available no lift probe runs, no REQ_M edge and no lift in 3 h. A mask mismatch during the hold: **superseded by Q-FW-46** (installer-only; section below) | test_r4_f8_masked_r10_t7_lift_with_qual_break, _masked_interrupted_never_lifts; test_q46_mask_mismatch_during_hold_installer_only | M_r4_f8_r10_not_eligible, _installer_only_lifts, _t7_not_required |

**#4 side effect, for the lead (now ruled, Q-FW-45).** With a *driven* G, the same status-valid dip latched a G
no-output fault in `output_checks` (P5 treats NO_AC as "not FULL" before a confirmed loss). That is
existing behaviour at b902685; Q-FW-45 removes it (no P5 verdict during the hold).

## Q-FW-45 and Q-FW-46 (lead rulings on b902685, issue #5 comment of 2026-12-12 01:42Z)

Tests are in `test/host/test_review3.c`. Each rule has reverting `M_q45_*` / `M_q46_*` mutants in the archived run.

| Ruling | Implementation | Tests | Reverting mutation |
|---|---|---|---|
| Q-FW-45 hold | `power_step`: a status-valid reading with V_AC < 16 (`CC_V_AC_NO_AC`) and AC_FAIL clear, in power OK/LOW, starts `ac_unconf_since`. While it is set and F_AC_INCONS is not latched (`ac_hold`): no P5 verdict (`output_checks`), and the driven-G and undriven-G fan rules treat it like a confirmed loss (no Y1 stop). REQ_M, REQ_Y1 and REQ_G stay as they were; the Y1 call stays CALLING; no nr_cause, no faulted flag | test_q45_undriven_fan_held_then_incons, _driven_fan_held_then_incons (every step inside the bound asserted) | M_q45_fan_rules_ignore_hold, _p5_ignores_hold |
| Q-FW-45 bound | F_AC_INCONS latches at the first step at which one more step would pass the PFB bound: `now − ac_unconf_since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS` (1666 ms, power-architecture v7.9 delta R5). **Round 5 ruling:** the hold never exceeds 1.666 s; with the 100 ms step it is 1600 ms (whole steps, rounded down). `CC_CTRL_STEP_MS` is the control-step period the board port guarantees (worst case). A failed status read is no evidence either way and does not restart the bound | the same two tests (latch ≤ bound and within one step of it); test_q45_status_fail_does_not_restart_bound (≤ bound) | M_q45_never_latch, _latch_inside_bound, M_r5_hold_over_bound (the round-5 "first step past the bound", 1700 ms), _status_fail_restarts |
| Q-FW-45 confirmed | AC_FAIL (or the frame cross-check) during the hold ends it and takes the LOST path (Y1 dropped as power_dip; W1/G ride through); F_AC_INCONS never latches | test_q45_confirmed_loss_takes_lost_path | — (the LOST path itself is covered by the existing ride-through tests and mutants) |
| Q-FW-45 recovery | A reading ≥ 16 V ends the hold and clears the timer: three 1.5 s dips 0.5 s apart give no stop, no latch, no Y1 edge | test_q45_recovery_inside_bound_resumes | M_q45_recovery_keeps_timer |
| Q-FW-45 latch | F_AC_INCONS (FAULT 62) joins the E6 set (`e5e6()`): sense unqualified, the master opens (`CC_MOPEN_FAULT`), every request goes low, no re-close while latched. It is in `installer_fault_other()` (heat_on_master veto, installer-visible) and is cleared by `cc_core_installer_clear` (a reading still low then starts a fresh bound). It is never an nr_cause and sets no channel `faulted` | the two held_then_incons tests (outputs safe at the latch step, 5 min without re-close, clear → re-close) | M_q45_latch_not_safe, _installer_clear_keeps |
| Q-FW-45 below 15 V | **Superseded by Q-FW-47** (section below): the F_AC_SENSE dwell is suspended during the hold | test_q47_legal_low_band_holds_to_incons_only, _below_sense_lo_undriven | M_q47_sense_not_suspended |
| Q-FW-46 | `sense_step`: with proof_hold set, not installer-only, a known-fault mask (K non-empty or master short) and the master low, a `CC_SQ_MASTER_MISMATCH` window sets `ph_installer_only`, flushes the gate and logs FAULT 13. No probe, no REQ_M edge and no lift afterwards, even when the old mask reappears and sense requalifies for 60 min; survives a reboot; installer clear releases it | test_q46_mask_mismatch_during_hold_installer_only (replaces test_r4_f8_mask_mismatch_during_hold_restarts) | M_q46_mismatch_no_latch, _latch_not_durable |
| Q-FW-46 / r4 overlap | The Q-FW-46 latch also catches a lapse in the stage-1 r4 latch, one sense window later. So `M_f7_mask_changed_autolifts` survived the first full run (at `df572b4`). `test_f7_mask_changed_installer_only` now asserts that the r4 outcome itself sets `ph_installer_only` in RAM and in the flushed gate record, in the same step that r4 lands | test_f7_mask_changed_installer_only | M_f7_mask_changed_autolifts |

The round-4 `M_r4_f4_no_ac_exempts_undriven` / `_driven` mutants are removed: they made a NO_AC reading exempt without a bound, which Q-FW-45 now does within the bound, and outside it the F_AC_INCONS latch opens the master anyway, so they no longer change behaviour. `M_q45_fan_rules_ignore_hold` and `M_q45_never_latch` cover the two directions.

## Q-FW-47, Q-FW-48, Q-FW-49 and the hold bound (lead rulings on ed19d1b, issue #5)

Tests are in `test/host/test_review3.c` (and the two updated `test_r2_f3_no_ac_*` tests in `test_review2.c`). Each rule has reverting `M_q47_*` / `M_q48_*` / `M_q49_*` / `M_r5_*` mutants in the archived run.

| Ruling | Implementation | Tests | Reverting mutation |
|---|---|---|---|
| Hold bound ≤ 1.666 s | See the "Q-FW-45 bound" row: the latch comes when one more step would pass the bound (1600 ms at 100 ms steps) | test_q45_undriven_fan_held_then_incons, _driven_fan_held_then_incons, test_q47_* (all assert `t_latch − since ≤ 1666` and `+ step > 1666`) | M_r5_hold_over_bound, M_q45_latch_inside_bound |
| Q-FW-47 | `power_step` detector cross-check: while `ac_unconf_since` is set (the hold, and after it has latched F_AC_INCONS with the reading still low) the clauses "AC_FAIL clear and V_AC < 15 V" and "cross-check lost and AC_FAIL clear" do not run the F_AC_SENSE dwell. F_AC_INCONS (FAULT 62) is the only outcome of an unconfirmed low reading; 14.5–15 VAC holds to the bound without a latch inside it. The other clauses (AC_FAIL set with V_AC ≥ 19 V; the PF/V_bus pair) are unchanged | test_q47_legal_low_band_holds_to_incons_only (14.5 V, driven G), _below_sense_lo_undriven (14.8 V): `!f_ac_sense` at every step, F_AC_INCONS at 1600 ms, no FAULT 61 in the 5 min after | M_q47_sense_not_suspended |
| Q-FW-48 inconclusive | `proof_step` p1 (V_AC < NO_AC after the blank, with or without a window) calls `proof_inconclusive()`: REQ_M low, proof_resv erased and read back (failure: E8, the record stays and is read as an interrupted proof later), `proof_attempt` decremented, no proof_hold, `last_proof_failed_epoch` unchanged, Y1 min-off from now (`CC_MO_FAULT`, §3.7 conservative), master OPEN (`CC_MOPEN_AC_LOSS`), PROOF_ROW 120 | test_q48_inconclusive_not_counted, _reboot_after_inconclusive_no_charge, _erase_fail_e8; test_r2_f3_no_ac_after_blank_aborts, _no_ac_no_window_aborts (updated) | M_q48_inconclusive_is_failure, _attempt_counted, _resv_not_erased |
| Q-FW-48 retry | `ll_wait` blocks every close (`master_step` after the boot-hold floor, and `close_gates_ok`). It clears (PROBE_RAW 331) once `ll_ok_since` has run 10 s (`CC_LL_RETRY_MS`): V_bus above V_LL (`CC_V_BUS_ABOVE_LL` 16.85 V, Q-FW-50; electronics value), no AC loss, status read OK and V_AC ≥ 16, continuously; any break restarts it | test_q48_retry_after_10s_above_vll (3 min at 16.83 V, above the band top but inside the 0.23 V CH1 error: no retry; at 17.0 V a one-step break at 6 s restarts the 10 s; retry ≥ 10 s after; closes) | M_q48_no_ll_wait, _no_retry_gate, _retry_immediate, _retry_ignores_vll, M_q50_no_meas_error |
| Q-FW-48 advisory | `inconcl_run` counts consecutive inconclusive proofs; at 3 (`CC_INCONCL_ADVISORY_N`) `adv_low_line` is set (INFO 120; `cc_core_low_line_advisory()` for HA). Not an output fault. A conclusive outcome (pass or non-pass) resets the run; a pass clears the advisory. RAM only | test_q48_three_inconclusive_advisory, _failed_proof_resets_run | M_q48_no_advisory, _advisory_early, _nonpass_keeps_run, _pass_keeps_advisory |
| Q-FW-49 PFB_OK | `cc_status_t.pfb_ok` (1 = AC present). PFB_OK = 0 is a loss source like AC_FAIL (`ac_loss`); the frame cross-check stays a loss source (round 2 F2). F_HOLD_TIMER accumulates while AC_FAIL or PFB_OK = 0, so a PFB-only loss (AC_FAIL stuck) tripping HOLD_TRIP is not a timer fault. `close_gates_ok` also requires PFB_OK | test_q49_pfb_confirms_stuck_detector (LOST at once, HOLD_TRIP, no FAULT 60) | M_q49_pfb_not_loss, _hold_timer_acf_only |
| Q-FW-49/51/52 disagreement | **Superseded in round 6 by `cc_pfb` (section "Review round 5" below); kept for history.** `pfb_dis_since` runs while PFB_OK disagrees with the measured peak level (Q-FW-52, below; was: the cross-check), on steps with a status read and a frame; no evidence keeps it; not in DC_INJECTED. **Q-FW-51 (contract §11c HU12):** beyond `CC_PFB_XCHECK_MAX_MS` = **100 ms** (`>`), F_AC_INCONS latches with FAULT 63 (same E6 latch, installer clear); the 1666 ms allowance is withdrawn. A loss is never suspended, so a PFB_OK stuck high latches > 100 ms into the next real loss. Outputs during a latch inside a LOST episode are made safe by the loss sequence (row 5 leaves a LOST master to it), within the PFB bound | test_q49_pfb_false_loss_incons (Q-FW-52 stuck-low with AC present: latch in (100, 300] ms; REQ_M off within 1666 ms; installer-only), _pfb_stuck_ok_incons (Q-FW-52 stuck-high during a real loss: not at 100 ms, latched by 300 ms), _real_loss_agrees (control), test_q51_disagree_300ms_latches | M_q49_never_latch, _latch_inside_bound, M_q51_limit_1666, M_q51_suspend_whole_loss |
| Q-FW-51 return suspension | **Superseded in round 6 by `cc_pfb` (section "Review round 5" below); kept for history.** Return edge: the last compared step had both sources reading lost and this one has at least one reading present (`pfb_both_lost` → `pfb_ret_since`). The comparison is suspended from the edge until AC_OK re-qualifies (AC_FAIL read clear on a valid status read) or `CC_PFB_RET_SUSPEND_MAX_MS` (= the PFB bound, 1666 ms) has passed, whichever is first; it then resumes with a fresh 100 ms allowance. Both sources lost again ends the suspension (a later return is a new edge) | test_q51_return_pfb_first_suspended, _return_xcheck_first_suspended (1 s of skew with AC_FAIL set: no fault; clean catch-up: no fault), test_q51_resume_at_ac_ok (AC_OK at 800 ms with the skew still present: latch in (100, 300] ms after), test_q51_suspend_bounded (AC_OK never: latch in [1766, 2066] ms from the edge) | M_q51_no_return_suspend, _suspend_ignores_ac_ok, _suspend_unbounded |
| Q-FW-52 level | **Superseded in round 6 by `cc_pfb` (section "Review round 5" below); kept for history.** `cc_sense_pfb_level()` from the measured \|v_RC\| half-cycle peaks (`cc_half_t.peak_ok`: ≥ `CC_HALF_MIN_VALID_BURSTS` bursts passing finite/step/rail). No-compare dead band `CC_PFB_BAND_LO_VPK`–`_HI_VPK` = **7.84–10.31 V pk** (electronics, contract §11a/HU12, hw/g2a-parts @ fa0cec0: PFB_OK is 1 above 10.31 V, 0 below 7.84 V). ABOVE: a peak > 10.31 V within `CC_PFB_TW_MIN_MS` (30 ms, one-shot t_w min); BELOW: no peak ≥ 7.84 V for > `CC_PFB_FALL_MAX_MS` (63 ms, HU12 fall bound) while a peak_ok half arrived within 63 ms; else NONE (no compare). Frame field `pfb_lvl` | test_sense_render: test_pfb_level (band edges, 30 ms ABOVE window, 63 ms BELOW wait, in-band 8.0 V resets BELOW, peak_ok = 0 ignored, sampler stop → NONE) | M_q52_band_hi_collapsed, _band_lo_collapsed, _tw_window, _below_early, _below_no_sampler_check, _peak_ok_ignored |
| Q-FW-52 compare | **Superseded in round 6 by `cc_pfb` (section "Review round 5" below); kept for history.** Disagreement = PFB_OK = 1 with BELOW (stuck high) or PFB_OK = 0 with ABOVE (stuck low); latch after > 100 ms (Q-FW-51 limit, return suspension unchanged). A deep sag with peaks above the band and AC_FAIL set (cross-check lost, PFB_OK = 1) is normal low line: LOST/hold path, no latch. AC_OK re-qualified = AC_FAIL read clear (accepted) | test_q52_inrush_sag_no_latch (14.1 V pk sag 500 ms then in-band 9.2 V pk with PFB_OK toggling, recovery: no F_AC_INCONS, no FAULT 63), test_q52_xcheck_alone_no_latch, test_q52_dead_band (in-band both PFB_OK values: no latch; 0.1 V outside each edge: latch) | M_q52_compare_xcheck (the old cross-check compare), _stuck_high_ignored, _stuck_low_ignored |

**Disclosures.**

1. The cross-check alone (no ≥ 16 VAC peak for 100 ms) is still a loss (round 2 F2, `test_r2_f2_xcheck_loss_same_step`). On hardware a sustained V_AC < 16 with AC_FAIL clear may therefore take the LOST path through the cross-check before the Q-FW-45 hold runs out. In the host sim the cross-check follows the injected loss, so the hold paths are exercised as ruled. **Updated (control-spec v0.8l):** LOWPK is now 14.5 VAC and the cross-check peak follows CC_V_AC_NO_AC 14.5, so a steady 14.6–17.5 VAC line no longer takes this path (test_lowpk_steady_14_6_no_fault).
2. "Above V_LL" (Q-FW-50, ruled): V_bus > `CC_V_BUS_ABOVE_LL` = 16.62 V (top of the operative V_LL band, parts-selection §18.1 on `hw/g2a-parts`) + 0.23 V CH1 worst-case error (electronics, contract §11a on hw/g2a-parts @ fa0cec0) = **16.85 V** (was 16.72 V with a 0.10 V [E] estimate). The withdrawn 18.13 V (hw/g2a-buffer) is no longer used.
3. A persistent V_AC < 16 with AC_FAIL clear still latches F_AC_INCONS at 1600 ms (Q-FW-47), so the Q-FW-48 retry path is reached only after dips shorter than the hold.
4. ~~`cc_wdproof.c` still uses AC_FAIL only.~~ **Superseded (control-spec v0.8l):** cc_wdproof treats PFB_OK = 0 as a loss (section "Control-spec v0.8l").
5. The PFB_OK pin assignment is a Gate 2b hold (electronics adds it to contract §11a); `main/stub_hal.c` returns no status.
6. (Items (b) and (c) are superseded in round 6: the HU12 runs are 55/63 ms and the sim now synthesises bursts through the real classifier; see "Review round 5".) Q-FW-52, for the control-spec brief (minor, not questions): (a) the board-port sampler must keep emitting time-sliced half-cycles with `peak_ok` while AC is absent, otherwise BELOW is never asserted and a PFB_OK stuck high is not caught (`test_pfb_level` pins the "sampler stopped → no evidence" rule); (b) the 30 ms ABOVE window (one-shot t_w min) and 63 ms BELOW wait (HU12 fall bound) come from HU12 and should be restated in control-spec; (c) the host sim sets `pfb_lvl` from the injected V_AC (or a forced peak), not from synthesised bursts, so the sense-to-core path is covered by the unit test plus the core tests, not end to end; (d) the band and the CH1 error are electronics' published values; bench validation of PFB_OK timing and CH peak accuracy remains.

## Review round 5 (hw-reviewer on 3f78a2d, issue #5 comment 7645194710)

HU12 figures adopted from electronics, interface-contract §11c on `hw/g2a-parts` @ 6fe96ee (plus the round-8 poll-alignment rule, #3 7645172253):
- 10 ms poll;
- comparison from the first poll at or after return + 1666 ms;
- dwell > 100 ms;
- deadlines 1841 ms, t_q + 175 ms and t_ref + 183 ms;
- the off-grid resume fault ≤ 1786 ms after return.

| # | Accept-when | Change | Tests | Mutants |
|---|---|---|---|---|
| 1 | An E8-only condition at LOST entry does not drop W1/G/M before AC return or ordered shutdown (direct and HOM); an unsafe-output verdict or a hardware trip still acts at once | `master_step`: row 3 is deferred in `lost` when it is E8-only (no Y1 in K, no stuck_unknown, no unexpected_live) and the master is CLOSED / CLOSED_HOM; it acts at the return or the shutdown commit. A new direct-path block opens a CLOSED master in `lost` at once on a hardware trip (LOCKOUT_BOTH / HOLD_TRIP); the HOM path keeps `hom_unsafe_veto` | review3:test_r5_1_direct_e8_rides_through_lost, _direct_e8_then_ordered_shutdown, _hom_e8_rides_through_lost, _direct_e8_with_y1_k_acts, _direct_e8_hw_trip_acts, _hom_e8_unsafe_and_trip_act | M_r5_1_e8_not_deferred, _any_row3_deferred, _lost_trip_ignored |
| 2 | The hold freezes outputs (no new calls, no sense-only stops incl. an active HOM and a new fan demand); the PF timer does not feed F_AC_SENSE; persistent low input with AC_FAIL clear → safe pins and only F_AC_INCONS by 1.666 s, incl. PF/V_bus disagreement and a worst-case flash/scheduler collision; recovery / confirmed loss take their ruled paths; hardware trips still win | `power_step`: the bound runs from `ac_evid_at` (the last conclusive AC evidence), not from the step that first sees the low reading, so a blocking op just before is charged to the bound. The PF/V_bus dwell is suspended while unconfirmed-low. In the hold: `call_update` frozen (as in `lost`), routine fast-tick flash ops skipped, HOM uses `hom_unsafe_veto`. The hold end forces a full tick. G's own overrun timer still runs (a timed stop, not a sense stop; calls are frozen, so it is the only thing that can change G's keep) | review3:test_r5_2_hom_held_through_hold, _new_fan_demand_waits_for_hold, _pf_vbus_disagreement_incons_only, _flash_op_at_onset_charged (one 600 ms `CC_WD_FLASH_OP_MAX_MS` op in the step before the low reading; REQ_M trace falls ≤ t_evidence + 1666), _no_routine_flash_in_hold (no slot write in any hold step; REQ_M fall time from the pin trace ≤ 1666) + the existing Q-FW-45/47 tests | M_r5_2_hold_hom_veto, _pf_timer_in_hold, _calls_in_hold, _flash_in_hold, _bound_from_now |
| 3 | A sub-16 V proof disposition is inconclusive on all applicable paths, incl. a confirmed dip with MCU continuity; hardware trips and the unknown-reset reading not overridden; REQ_M / attempt / advisory traced; a second V_bus drop after qualification but before the retry forces a new full 10 s | LOST entry with a proof in flight sets `proof_dip` (RAM). At the same-session AC return `resv_check` disposes it through `proof_inconclusive()` (reservation erased and read back, attempt not counted, no proof_hold, `inconcl_run`++, `ll_wait`) unless the record carries the Q-FW-46 mask-change flag, is torn/unreadable or the gate is already installer-only (existing reading kept). A reset in the loss leaves only the reservation: interrupted, as before. `ll_retry_pending` holds from an inconclusive proof to the next REQ_M edge; any `ll_ok_since` break before it re-arms `ll_wait` (PROBE_RAW 332) | review3:test_r5_3_confirmed_dip_inconclusive (REQ_M: one fall at the loss, no rise until ≥ 10 s after return; attempt a0−1; resv kept through the loss, erased at return), _confirmed_dips_advisory (3 confirmed + 1 unconfirmed in one run), _reset_in_dip_stays_interrupted, _dip_hw_trip_not_overridden (LOCKOUT_BOTH latched in the loss stands; no close in 60 s), _second_drop_rearms_full_10s | M_r5_3_dip_interrupted, _no_rearm |
| 4 | A torn/failed mismatch gate write, then a reset with the old readable copy and the old mask restored, cannot auto-lift or raise REQ_M without the installer; distinguished from permitted masked recovery | `cc_core_init`: a torn gate copy beside the readable one, with the readable state an auto-liftable masked proof_hold, is read as the lost Q-FW-46 latch: installer-only (FAULT 13, a = −2), rewritten at the next flush. Fail-safe reading if the torn rewrite was something else (auto-lift, probe count). A clean record keeps the permitted recovery | review3:test_r5_4_q46_torn_latch_write_reset (tear on the latch write, old mask back, reboot: installer-only, 60 min no probe / lift / REQ_M edge; durable over a second reboot; installer clears), _masked_hold_clean_reset_still_lifts (control) | M_r5_4_torn_ignored, _torn_not_required |
| 5 | The sampler-to-core path requires the HU12 runs (≥ 55 ms above 10.31 V, ≥ 63 ms below 7.84 V) and does not carry them across in-band, invalid or missing halves; cold start, isolated peaks, dead-band crossings, 55/63 ms boundaries, inrush sag and both stuck bits with real sampler frames | New `cc_pfb` (pure): per-half runs, reset on in-band / invalid / non-finite / out-of-order / missing (gap > 1.5 half periods) halves; no expectation if the last half is older than one half period + one poll. The sim synthesises CH0 bursts per half-cycle and classifies them with `cc_half_classify` before `cc_core_half` | sense_render:test_pfb_band_and_classify (burst classification, rail and NaN bursts), test_pfb_runs (cold start, isolated peak, alternating, 55/63 ms boundaries on the 8 ms and the real 8.33 ms grid, each reset cause), test_pfb_dwell, test_pfb_loss_and_return (inrush sag, stuck-high in a real loss, stuck-low); review3 PFB tests run through the sim's synthesised bursts | M_r6_pfb_above_window_short, _below_window_short, _inband_no_reset, _peak_ok_ignored, _gap_no_reset, _out_of_order_kept, _never_stale, M_r6_pfb_sag_is_loss, M_r6_core_half_dropped, M_r6_dead_line_no_peak |
| 6 | Only a supported > 100 ms disagreement outside the return suspension latches; single-observation/dropout and AC_FAIL-clear controls; maximum suspension pinned across tick phase | `cc_pfb_poll` on the 10 ms grid (`cc_core_tick10`, with that poll's status read): the dwell starts at a disagreeing poll and resets on an agreeing poll, a lapsed expectation, a failed status read or a missed poll (> 2 poll periods); the fault at the first poll with elapsed > 100 ms (≥ 11 consecutive disagreeing polls). Suspension from the return half's start until the first poll with AC_FAIL clear, or the first poll ≥ return + 1666 ms, or BELOW again | review3:test_r6_single_observation_then_dropout, test_q51_return_lag_suspended, test_q51_return_ac_fail_clear_control; sense_render:test_pfb_dwell (each dwell reset cause), test_pfb_phase_sweep (10 half/poll grid phases: suspension never ends before return + 1666; deadlines held) | M_r6_pfb_missed_poll_kept, _status_fail_kept, _agree_no_reset, _latch_late, _latch_early, _no_suspend, _suspend_ignores_ac_ok, _suspend_unbounded, _loss_suspended, _t_ret_at_end |

The pre-round-6 Q-FW-49/51/52 mutants that pinned the old step-level compare (`M_q49_never_latch`, `_latch_inside_bound`, `M_q51_no_return_suspend`, `_suspend_ignores_ac_ok`, `_suspend_unbounded`, `_suspend_whole_loss`, `M_q52_compare_xcheck`, `_stuck_high_ignored`, `_stuck_low_ignored`, `_tw_window`, `_below_early`, `_below_no_sampler_check`, `_peak_ok_ignored`) are removed with the code they targeted; the `M_r6_*` set replaces them.

**Measured timing (host sim, 10 ms poll).**

| Case | HU12 deadline | Measured |
|---|---|---|
| PFB_OK stuck high in a real loss | t_ref + 183 ms | ≤ t_ref + 170 ms over 10 grid phases (`test_pfb_phase_sweep`); ≤ t_ref + 178 in the core sim |
| Stuck low, comparison resumed off-grid (AC_FAIL never clears) | ≤ 1786 ms after return | return + 1776 to 1785 ms over 10 grid phases; never before return + 1666 + 100 |
| Stuck low after AC_OK re-qualifies (t_q) with ABOVE already formed | t_q + 175 ms | t_q + 110 ms |
| Stuck low, t_q at the first poll after the return half (ABOVE not yet formed), 10 grid phases | t_q + 175 ms | ≤ t_q + 160 ms (8 ms host grid; analytic ≤ t_q + 170 at 60 Hz) |

**Round 6 disclosures.**

1. **t_q corner.** If AC_OK re-qualifies before ABOVE has formed, the dwell can start only when ABOVE forms: the 55 ms run counted in whole half-cycles, so seven halves at 60 Hz (58.3 ms from the return half's start), plus up to one poll. With t_q no earlier than the end of the first returning half, the worst case is t_q + 170 ms at 60 Hz, inside t_q + 175. `test_pfb_phase_sweep` asserts ≤ t_q + 175 over 10 grid phases and measures t_q + 160 on the 8 ms host grid. Only an AC_FAIL read clear *before* the first returning half completes, which is not expected physically, could reach t_ret + 178.3 ms.
2. **Board-port contract** (to restate in control-spec):
   - every half-cycle is delivered to `cc_core_half` within one poll of its end;
   - `cc_core_tick10` runs every 10 ms with a fresh status read;
   - a flash op that stalls the poll is a missed poll, which resets the dwell (it never extends one);
   - the sampler keeps producing 0 V halves with `peak_ok` during a loss.
3. **Hold write paths (finding 2, no write guard).** In the hold, the routine fast-tick ops are skipped. Every other write path either needs AC evidence first or runs only after REQ_M is low:
   - no probe, reservation or edge (`close_gates_ok` needs V_AC ≥ NO_AC);
   - no Q-FW-46 mismatch latch (sense is unqualified on NO_AC);
   - a proof in flight goes inconclusive and erases only after `m_write(false)`.

   The worst case is one op already in flight at the onset, which is charged to the bound (`test_r5_2_flash_op_at_onset_charged`). A late kick beyond that is the watchdog all-off path (round 5 #1, unchanged).
4. **Finding 3, shutdown path.** A loss that reaches the shutdown commit (> `CC_T_C_LOST_MS`) ends in the deliberate reset after last gasp. The next boot finds the reservation and reads it as interrupted (no RAM continuity: the existing unknown-reset reading, per the Accept-when).
5. **DU5, for the control-spec brief only (no control_core change):**
   - radio timer 110 ms, cap 150 ms;
   - BL_EN only on a fresh valid VBR_OK (≤ 20 ms old);
   - UI_BR_NOT_READY at the timeout.

   Backlight and radio are board-port / UI layers; control_core only drops `CC_PIN_BL_PWM` at a loss.
6. Out of scope, unchanged:
   - the S31 CI move;
   - the LOWPK 14.5 VAC constants;
   - the watchdog's PFB_OK input (`cc_wdproof.c` still uses AC_FAIL only).

   All three are done in section "Control-spec v0.8l".

## Review round 6 (hw-reviewer on 70a74af, issue #5 comment 7647390370)

HU12 authority: interface-contract §11c on `hw/g2a-parts` @ 7ad13eb. The rules used, quoted:
- "**AC return** = the first CH0 sample with V_AC_pk > 10.31 V after a loss";
- "each expectation forms only after its window and is recognised at the next poll";
- "comparison is first evaluated at the first enabled poll at or after AC return + 1666 ms";
- the dwell "resets on any agreeing poll or when the expectation lapses";
- deadlines 1841 ms, 1786 ms (off-grid resume fault), t_q + 175 ms, t_ref + 183 ms.

| # | Accept-when | Change | Tests | Mutants |
|---|---|---|---|---|
| 1 | Due external and daily checks cannot start or change requests in the Q-FW-45 hold; G-only external recheck due at hold entry, M/G traced through recovery and expiry; hardware trips immediate; ≤ 1.666 s safe-pin regression kept | `sched_step` returns in `ac_hold` (external recheck, excluded-G recheck, daily test). The same gate on the other check/re-close starts: `trigger_step` (sense-triggered check) and `cfg_reclose_step` (the configuration re-close waits, as in `lost`). A check already running at hold entry continues (not a start). Hardware trips are untouched (round 5 #1/#2 paths) | review3:test_r6_1_g_recheck_due_in_hold_recovery / _expiry, test_r6_1_daily_due_in_hold_recovery / _expiry (deterministic reference run finds t_due; hold entered 2 steps before; no CHECK, REQ_M and REQ_G unchanged through the hold; recovery: the check runs after; expiry: F_AC_INCONS ≤ 1.666 s from the evidence, M/G fall only at the latch, no check after), test_r6_1_trigger_check_in_hold_waits, test_r6_1_config_reclose_in_hold_waits; the round 5 #2 hold tests (hardware trips, safe pins) unchanged | M_r6_1_sched_in_hold, _trigger_in_hold, _cfg_in_hold |
| 2 | Loss cut stays immediate; a confirmed sub-16 V loss with MCU continuity is distinguished from a loss indication at normal or unknown voltage; separate voltage/status inputs; hardware-trip and reset paths; reservation disposition, attempts, advisory and next REQ_M edge asserted | `power_step`: `sub16 = status_ok && isfinite(v_ac) && v_ac < CC_V_AC_NO_AC`. LOST entry with a proof in flight sets `proof_cut` (RAM) and `proof_dip = sub16`; any later step of the same loss with `sub16` sets `proof_dip`. `resv_check` takes the inconclusive path only with `proof_cut && proof_dip` (and MCU continuity, not at boot); both cleared there. Otherwise the existing interrupted reading | review3:test_r6_2_pfb_only_normal_voltage_interrupted (PFB_OK alone, V_AC 24 V, one step), _acfail_normal_voltage_interrupted (AC_FAIL, V_AC 24 V), _unknown_voltage_interrupted (AC_FAIL, V_AC NaN, then 300 ms of failed status reads), _late_sub16_evidence_inconclusive (as before, then a valid 0 V reading in the same loss). Each asserts REQ_M fell in the loss step, the reservation kept through the loss and erased at return; interrupted cases: proof_hold, attempt a0, PROOF_ROW 100, no ll_wait / retry / advisory run, no REQ_M rise in 60 s; inconclusive: attempt a0 − 1, no hold, PROOF_ROW 120, `inconcl_run` 1, first REQ_M rise ≥ return + 10 s. Existing test_r5_3_reset_in_dip_stays_interrupted and _dip_hw_trip_not_overridden cover the reset and hardware-trip paths | M_r6_2_dip_no_evidence, _nan_is_sub16, _late_evidence_ignored, _cut_not_required; M_r5_3_dip_interrupted re-anchored |
| 3 | The installer-only latch survives a no-write failure + reset, **or** the lead rules on the unobservable-write case | In session: the RAM latch holds, FAULT 13 and E8 are logged, `gate_flush` retries every fast tick (1 s) until it lands. The no-write-then-reset window is **put to the lead** (below); not decided here | review3:test_r6_3_q46_no_write_failure_retried (5 failed writes, record still old, no torn copy; the retry lands; reboot with the old mask: installer-only, no lift or REQ_M edge in 60 min); test_r5_4_q46_torn_latch_write_reset (torn) and test_r5_4_masked_hold_clean_reset_still_lifts (control) unchanged | existing M_r5_4_* |
| 4 | Exact first enabled poll and §11c deadlines from independent CH0/poll references at 50 and 60 Hz, incl. a nonzero sample offset within the half and the permitted delivery delay | `cc_burst_t.t_us` (board µs stamp). `cc_half_classify` records `t_first_above`: the earliest valid above-band burst, ceil(µs/1000) if stamped, else `t_end − floor(time before end) + 1` (never early, ≤ 2 ms late). `cc_pfb` takes `t_ret = t_first_above` when it lies in [t_end − half − 1, t_end + 1], else `t_end + 1` (never early) | sense_render:test_pfb_hu12_reference_sweep (192 cases: 50/60 Hz × 12 grid offsets × first-above at 0/0.2/0.5/0.9 of the half × delivery at ceil(end) or the first poll ≥ end; references computed in µs independently of the monitor: first compare == first poll ≥ sample + 1666 ms; stuck-low fault == that poll + 110; ≤ sample + 1786 and ≤ 1841; t_q + 175; stuck-high ≤ t_ref + 183), test_pfb_return_stamp_fallbacks | M_r6_4_ret_half_start, _ret_t_end, _ts_unchecked, _stamp_floor, _unstamped_early |
| 5 | One missing poll near the dwell boundary cannot latch on pre-gap evidence; exact 20 ms gap with continuously delivered peaks, then the on-grid 110 ms latch; failed-status and dead-band controls | A poll is missed when `now − last_poll > CC_PFB_POLL_MISSED_MS` (1.5 periods = 15 ms; was > 2 periods). A missed poll resets the dwell | sense_render:test_pfb_dwell: a single skipped poll at 210 → 320 restarts the dwell (fault at 430 = 320 + 110); no-skip control (fault at 320); skip plus a failed read (440); dead-band level with a skip (no fault) | M_r6_5_missed_two_polls |

**Measured (finding 4 sweep, host).** Resume fault ≤ sample + 1785.974 ms (limit 1786); t_q + 160 ms (175); t_ref + 170 ms (183). The 1786 margin is 26 µs: it holds only with the board-port contract below.

**Board-port contract (restate in control-spec):**
- the sampler stamps each burst's `t_us` on the same µs clock as the control ms epoch;
- each half is delivered to `cc_core_half` before the first 10 ms poll at or after its end;
- `cc_core_tick10` runs every 10 ms with a fresh status read;
- a poll later than 15 ms after the previous one counts as missed and resets the dwell (never extends it). §11c does not mention missed polls; the 1.5-period rule is my reading of "resets … when the expectation lapses". It is stated as an assumption, not a contract quote.

**Finding 3: challenge to the lead (not implemented).** Only the slot HAL is nonvolatile. If the latch write fails with both copies unchanged and the board resets before a retry lands, nothing records the latch. The boot then sees a clean masked proof_hold, which is the permitted auto-lift case (round 4 Q1; `test_r5_4_masked_hold_clean_reset_still_lifts`). No hardware path in the §9.1 HAL can persist it. Options:
- **(A)** Read every masked proof_hold at boot as installer-only. Fail-safe, but it removes the ruled clean-reset recovery.
- **(B)** An RTC-retained "latch pending" word (board port). It survives a WDT, panic or software reset, not a power loss.
- **(C)** Accept the window, bounded by the fast-tick retry (one attempt per 1 s fast tick while the flash fails), and disclose it.

The lead rules; the code today is (C) in effect.

**Round 7 disclosures.**
1. The configuration change in the hold still drops the calls at once (the protective stop of `cc_core_set_cfg`; only `lost`/`shutdown` defer it, round 3 F7). Only the re-close (master open) waits for the recovery. A user action, not a sense stop.
2. Round 5 #6 row above: "> 2 poll periods" is superseded by 15 ms, and `M_r6_pfb_t_ret_at_end` is removed (its anchor is replaced by the `M_r6_4_*` set).

## Round 8 (lead rulings Q-FW-53/54/55, issue #5 comment 7649566775)

### Q-FW-53 = B + C: RTC latch-pending word

**HAL contract** (`cc_hal.h`, optional entries; both or neither):
- `rtc_word_read(ctx, &w)` returns false when the word was not retained. The S3 port (`main/stub_hal.c`, `RTC_NOINIT_ATTR`) returns false on `ESP_RST_POWERON`, `ESP_RST_BROWNOUT` and `ESP_RST_UNKNOWN`. Otherwise it returns the retained word (WDT, panic, software reset, deep-sleep wake).
- `rtc_word_write(ctx, w)`.
- Values: `CC_RTC_LATCH_SET` = `0x4C415431` ("LAT1") and `CC_RTC_LATCH_CLEAR` = `0x4C415430` ("LAT0").

**Core behaviour** (`cc_core.c`):
- **Set before the write.** The core writes SET when the RAM gate becomes installer-only and the latch isn't pending yet (`gate_dirty`, and again at `gate_flush` before any write).
- **Cleared only after confirmation.** After a gate write lands, `latch_confirm` reads the stored gate record back with a fresh `cc_rec_read`, separate from the write's own read-back. Only if that record shows `proof_hold && ph_installer_only` does it write CLEAR. Otherwise the gate stays dirty and the core retries at the next fast tick (1 s).
- **Boot.**
  - Word not retained (power-on): the core writes CLEAR, so a later WDT reset in this power cycle reads a defined value, not power-on contents.
  - Retained and SET: installer-only (FAULT 13, b = −3).
  - Retained and corrupt (neither SET nor CLEAR): also installer-only (FAULT 13, b = −4), fail-safe.
  - The core applies the word after the boot reservation check, so a cause found there (`mask_changed`, `interrupted`) is kept; otherwise the cause becomes `interrupted`. The latch stays pending, and the core rewrites and confirms it at the first flush.
- **Storage fault.** After three consecutive latch-write failures (a failed write or a failed confirm, while pending) the core latches the storage fault: FAULT 64 (b = count), HA-visible through `cc_core_latch_storage_fault()`. It ends at the next confirmed latch, or at an installer clear.
- **Installer clear** writes CLEAR (the latch is no longer wanted).

**Disclosed window (C).** The gap: a latch write fails with both copies unchanged, then power is lost (not a reset) before a retry lands. The RTC word doesn't survive the power loss, so the boot sees a clean masked hold, the permitted auto-lift case. With the fast-tick retry, the window is at most one 1 s tick per failed attempt while the flash keeps failing. A board without the RTC entries behaves as (C) alone.

**Residual test gap.** No sim fault gives a write whose own read-back passes but whose confirm read then fails. The content test inside `latch_confirm` is therefore not mutation-tested on its own. `M_q53_confirm_skipped` (the confirm never runs) is.

| Required case | Test (review3) | Mutants |
|---|---|---|
| set + reset → installer-only | test_q53_set_reset_installer_only: the write fails continuously and the word is SET before any write. The flash still has no latch, and the storage fault (FAULT 64) appears. After a WDT reboot with the old mask restored: installer-only (FAULT 13/−3); the latch is rewritten, confirmed and only then the word is cleared; no lift or REQ_M edge for 60 min; a later power-on still reads installer-only from flash; an installer clear writes CLEAR | M_q53_no_pend, M_q53_boot_ignores, M_q53_clear_on_fail, M_q53_confirm_skipped |
| clear + reset → lifts | test_q53_clear_reset_lifts: masked hold, the word is CLEAR, WDT reboot: not installer-only, one lift within 60 min, no FAULT 13 | M_q53_no_por_clear (the power-on garbage would read as corrupt) |
| power-loss case (disclosed) | test_q53_power_loss_window_disclosed: SET with nothing landed, then a power-on reboot: the word is CLEAR again, not installer-only, one lift within 60 min | — (documents the window) |
| corrupt word | test_q53_corrupt_word_installer_only: installer-only (FAULT 13/−4), no lift for 60 min | M_q53_corrupt_is_clear |
| three failures → storage fault | test_q53_two_failures_no_storage_fault (no FAULT 64), test_q53_three_failures_storage_fault (FAULT 64). In both, the retry lands, the word is CLEAR and the fault is cleared | M_q53_wfail_2, M_q53_wfail_4 |
| installer clear while pending | test_q53_installer_clear_while_pending: the word is CLEAR, and a WDT reboot doesn't re-latch | M_q53_installer_clear_keeps_set |

Regression: `test_r3_f3_r4_both_fail_reset` (the R4 both-fail + reset cases) first failed on this change. Applying the word before `resv_check` replaced the `mask_changed` cause with `interrupted`. The word is now applied after `resv_check`.

### Q-FW-54: accepted

A poll more than 15 ms after the previous one is missed and resets the dwell (`CC_PFB_POLL_MISSED_MS`, `M_r6_5_missed_two_polls`). It is no longer an assumption. Electronics adds it to §11c after its round 11. This supersedes the round-6 "stated as an assumption" bullet above.

### Q-FW-55: Gate 2b hold H-FW-HU12T (bench release blocker)

The host sweep resolves the resume fault at sample + 1785.974 ms against the 1786 ms limit, a margin of 26 µs. That margin holds only if the S3 board port meets this timing contract:
1. **Stamping.** The ADC sampler stamps every CH0 conversion with its own `t_ch0_us` (`cc_burst_t`), on the same clock as the control ms epoch (`esp_timer`), with no rebasing between the stamp and `cc_core_half`. If the ADC driver only reports a burst-level time, the port derives each sample's stamp from the sequencer slot timing so that it is never earlier than the real conversion (round 7 #1: never a slot-0 or burst-start time for a later CH0 slot). An unstamped CH0 sample is never a return time.
2. **Delivery.** Each half-cycle is delivered to `cc_core_half` before the first 10 ms poll at or after its end, so it is never one poll late.
3. **Fresh status.** `cc_core_tick10` runs every 10 ms and reads AC_FAIL/PFB_OK fresh at every poll. No cached status and no batching. A poll more than 15 ms late counts as missed (Q-FW-54).

Bench test (G-E gate, release blocker): measure the worst-case resume-fault time from the first qualifying CH0 sample, with a stuck-low PFB_OK, while flash writes and radio TX run concurrently, against 1786 ms. If the measured margin is under 1 ms, the contract is revisited before release.

## Review round 7 (hw-reviewer on c3b5491, issue #5 comment 7656927301)

**Finding 1 (blocker): the AC-return time came from a proxy.** `t_first_above` used the burst's slot-0 stamp (`t_us`), and the crossing was decided from the reconstructed v_RC midpoint, not from CH0. A CH0 conversion 10 µs after slot 0 that crossed a poll boundary after + 1666 ms enabled the comparison one poll early (reviewer's example: 2670 where the contract gives 2680).

**Change.** Contract §11a (hw/g2a-parts @ 7ad13eb) says "AC return = the first CH0 sample with V_AC_pk > 10.31 V after a loss" and "qualification runs continuously on CH0". CH0 is now the only source for the PFB level and the return:
- `cc_burst_t` carries the burst's CH0 conversion: `ch0` (present), `v_ch0` (pin volts) and `t_ch0_us` (that sample's own µs stamp; 0 = unstamped). The burst-level `t_us` is removed.
- `cc_vac_of_ch0()`: V_AC_pk = `CC_VAC_CH0_GAIN` (22) × V_CH0 + `CC_VAC_CH0_OFFSET_V` (1.475 V), the §11a formula.
- `cc_half_classify`: `vac_pk` = V_AC_pk of the half's largest finite CH0 sample; `vac_ok` = at least `CC_HALF_MIN_VALID_BURSTS` (4) finite CH0 samples (replaces `peak_ok`). `t_first_above` = ceil(ms) of the **earliest stamp** among stamped CH0 samples whose **own value** is above 10.31 V (by stamp, not burst order or phase). Unstamped samples are skipped; the phase reconstruction (`first_above_deg`) is removed.
- `cc_pfb` levels from `vac_pk`/`vac_ok`. The `t_ret` plausibility window and the `t_end + 1` fallback are unchanged.
- `peak_rc` (v_RC) remains for polarity, `ref_mismatch` and the §2.4 cross-check only.
- The sim synthesises a CH0 sample per burst (10 µs after slot 0) with its own stamp.

| Accept when | Test (test_sense_render) | Mutants |
|---|---|---|
| The core gets the qualifying CH0 value with its own timestamp | test_pfb_band_and_classify: bursts far above the band on v_RC with no CH0, or CH0 in the band (9 V), give no level and no return; 3 finite CH0 samples are not `vac_ok`; a dead line (CH0 0 V) is a valid V_AC_pk 1.475 V (BELOW). test_pfb_return_stamp_fallbacks: unstamped → no return; stamped → exactly ceil(t_ch0_us/1000) (93261 → 94, 93000 → 93, 93001 → 94); the earliest stamp wins out of burst order; an in-band earlier sample never counts; an unstamped qualifying sample is skipped (the next stamped one: later, never earlier); the monitor's `t_end + 1` fallback | M_r7_1_vrc_proxy, _first_by_order, _unstamped_used, _vac_ok_count, _ch0_flag_ignored, _gain, _offset, M_r6_dead_line_no_peak (re-anchored to CH0), M_r6_pfb_peak_ok_ignored (re-anchored to `vac_ok`) |
| A crossing inside a burst with the actual CH0 reference on either side of the poll boundary; exact first enabled poll and fault deadline at 50/60 Hz with the allowed delivery timing | **test_pfb_ch0_crossing_straddles_poll** (new): 50/60 Hz × delivery at ceil(end) or the first poll ≥ end × CH0 time − (poll boundary − 1666 ms) ∈ {−10, 0, +1, +9, +10} µs. The grid offset is solved so the first qualifying CH0 sample lands there; a trap burst just before reads above the band on v_RC but 9 V on CH0. Asserts the CH0 sample is 10 µs after slot 0; first compare == first poll ≥ CH0 + 1666 ms (independent µs reference); for +1..+10 µs that is exactly one poll after the slot-0 proxy's; stuck-low fault == that poll + 110; ≤ CH0 + 1786 ms and ≤ 1841 ms. test_pfb_hu12_reference_sweep (192 cases) now uses the CH0 stamp 10 µs after slot 0 and the §11a formula written out as its reference | M_r7_1_slot0_stamp (stamp 10 µs early), M_r6_4_stamp_floor, _ret_half_start, _ret_t_end, _ts_unchecked |
| H-FW-HU12T stays a separate bench hold | Unchanged (Q-FW-55 above); contract item 1 now requires a per-CH0-sample stamp never earlier than the real conversion | — |

`M_r6_4_unstamped_early` is removed with the reconstruction it targeted.

**Measured (host sweep, CH0 stamped 10 µs after slot 0).** Resume fault ≤ CH0 sample + 1785.964 ms (limit 1786; 36 µs margin, was 26 µs against the slot-0 time); t_q + 160 ms (175); t_ref + 170 ms (183). H-FW-HU12T is unchanged: the margin is still sub-ms and only the bench can confirm it.

**Disclosures.**
1. A qualifying CH0 sample in a half with fewer than 4 finite CH0 samples (`vac_ok` false) does not start the return; the next ABOVE half does. Later, never early.
2. An unstamped qualifying sample is never a return time. If every qualifying sample in the half is unstamped, `cc_pfb` falls back to `t_end + 1`, which is late and can miss 1786 ms. The board-port contract requires per-sample stamps (H-FW-HU12T).
3. The PFB level now comes from CH0 (`vac_pk`), not the v_RC peak. Electronics' CH0 offset (1.475 V) means a dead line reads V_AC_pk = 1.475 V, still BELOW (< 7.84 V).

## Control-spec v0.8l (issue #5, after the round 8 approval)

Authority: interface contract **v0.8l, frozen** at `hw/g2a-parts` @ `f62f5a9` (#3 7659333219). The
obligations are restated with section references in **`firmware/docs/control-spec.md`**. Its
section numbers (CS §n) are used below. Status key:
- **host** = implemented in control_core, with host tests and mutants;
- **port** = a board-port obligation, stated in the doc and not testable on the host;
- **bench** = Gate 2b or bench.

| Obligation (CS §) | Status | Code | Tests | Mutants |
|---|---|---|---|---|
| LOWPK 14.5 VAC (CS 1.2) | host | `CC_V_AC_NO_AC` 14.5 (also the §2.4 cross-check peak), `CC_V_AC_SENSE_LO` 13.5 (cc_types.h) | test_review3: test_lowpk_steady_14_6_no_fault, test_lowpk_steady_15_79_no_fault, test_q47_below_sense_lo_undriven | M_lowpk_no_ac_16, M_lowpk_sense_lo_15 |
| V_LL band; CC_V_BUS_ABOVE_LL 16.85 (CS 1.3–1.4) | host (Q-FW-50); band: hardware, bench | unchanged | Q-FW-48/50 rows | unchanged |
| 60 Hz only (CS 1.1) | host (**round 9: 50 Hz rejected**) | `cc_core_set_cfg` refuses `mains_hz` ≠ `CC_MAINS_HZ`; `cfg_normalise` forces 60 at init (CONFIG_REJECTED 128) | test_review: test_r9_50hz_rejected; test_review2: test_r2_f10_staged_hz_exact_step | M_r9_50hz_accepted, M_r9_50hz_init_runs |
| CH1 valley / HU11 low-line CHG_INH; FW-VBUS-BURST acquisition (manual same-channel burst, first 2 frames discarded, ≤ 20 µs for ≥ 20 ms per 100 ms) (CS 1.5, HU11) | host; burst read: port; bench P-CHGINH (c) | `cc_ll_step` | test_holdup: test_hu11_enter_exit, _run_restarts, _chg_inh_precedence | M_hu11_* (5) |
| PFB_OK in cc_wdproof (CS 2.3, Q-FW-49/52) | host | `cc_wdproof.c` `st_loss()` = AC_FAIL ∨ ¬PFB_OK at step 1, the carried-deferral resume and the WAIT_AC poll; step 4 ¬PFB_OK = interrupted | test_wdproof: test_pfb_loss_defers_step1, _stuck_10s_ac_sense, _resume_across_wdo, _at_step4_interrupted | M_wdp_pfb_loss_ignored, M_wdp_pfb_step4_ignored |
| H-FW-HU12T board-port timing contract (CS 2.4) | port; **bench release blocker** | per-sample `t_ch0_us`; halves before the next poll; fresh status every poll | the round 7/8 HU12 sweeps (model) | round 7/8 |
| Disclosure 6 (CS 2.5–2.6) | (a) port; (b), (c) superseded; (d) bench P-PFB | — | test_r6_single_observation_then_dropout pins (a) | — |
| H-PFBIO: the PFB_OK HAL bit (CS 2.7) | port; Gate 2b | `cc_status_t.pfb_ok` | — | — |
| HU1–HU14 cell gates (CS 3) | host; HA publishing: port | `cc_holdup.{h,c}`; `cc_core_in_t.cell_admit/cell_keep` in cc_core.c | test_holdup (33); test_review3: test_cell_keep_false_opens_outputs, _opens_w1, test_cell_admit_false_blocks_new_keeps_existing, test_cell_hom, test_cell_keep_false_in_lost_taken_at_return | M_hu2_* … M_hu14_* (47), M_cell_* (6) |
| Cell-ready gate 2.420 / 2.338 V (CS 3, HU3/HU4) | host; bench P-VCELL1/2, P-CHGINH | `CC_HU_READY_V`, `CC_HU_RUN_FLOOR_V` | test_hu3_*, test_hu4_floor_opens | M_hu3_ready_v, M_hu4_floor_lo/_hi |
| Degraded UI DU1 (backlight 45 cd/m², reserve V_STORE 1.06 V) (CS 4) | host (session); port (drive); bench P-QB4 | `cc_dsess_step`, `CC_V_RES`, `CC_BL_DEG_MA` | test_du1_session | M_du1_vres, M_du1_no_end |
| DU2 UI_CHG_INH; existing calls per HU4–HU8; Q-W8 extended by the awake time (CS 4) | port (pin, H-L5b); host (no admission); Q-W8 time: bench | `cc_hu_in_t.degraded` | test_hu9_degraded_overlay | M_hu9_* |
| DU3 FW-L5-RADIO (≤ 5 ms, interim ≤ 6 ms single PPDU, ≥ 50 ms, ≤ 10 ms and ≤ 2 blocks per 200 ms) (CS 4) | host (admission); port (radio stack); bench H-L5a/H-L5c | `cc_rw_check`/`cc_rw_commit` | test_du3_legal_set, test_du3_block_limits, test_rw_order_and_full | M_du3_* (12) |
| Modem sleep, no continuous RX (CS 4) | port; H-L5a | — | — | — |
| DU4 TX caps: Wi-Fi 17 dBm HT20, no 11b; 802.15.4 17; BLE 16 (CS 4) | port; H-L5a; bench P-QB4 | — | — | — |
| DU5 radio timer 110 ms, cap 150 ms, BL_EN only on a fresh (≤ 20 ms) valid VBR_OK (CS 4) | host; timer and pins: port; H-L5b | `cc_wake_begin/_poll/_eval` | test_du5_* (6) | M_du5_* (8) |
| DU8 re-arm: **superseded by v0.8m CR-1**, see "Contract v0.8m" below | — | — | — | — |
| DU3 P-QB4 legal set vs 2 × 6 ms stress (CS 4) | host; bench P-QB4 | `cc_rw_check` | test_du3_legal_set | M_du3_* |
| DU9 repeat blocks (CS 4) | host | `cc_rw_check(after_shed)` | test_du9_after_shed | M_du9_len, _period |
| FW-TX1 ≤ 5 % TX in 200 ms (CS 4) | host | `CC_RW_TX_DUTY` | test_fw_tx1 | M_tx1_max, _degraded_only, _rx_counts |
| FW-TX1 U90 enable not within ±5 ms of TX (CS 4) | host; the call: port | `cc_rw_u90_check/_commit`, `CC_RW_U90` | test_fw_tx1_u90_guard | M_tx1_u90_tx_ignored, _check_true, _guard_4ms, _rx_counts |
| Line cap, sliding 200 ms, 17.5–33 VAC, 60 Hz: 3.25 VA from 1 s, 16 VA first second; single fault 5.1 VA from 1 s, 17 VA first second (CS 5) | hardware plus FW-TX1/DU3/DU5; bench P-CAP3/P-CAP4 | — | — | — |
| H-RS-ST power-on and ≤ 24 h self-test; durable fail latch; overdue FAULT + hourly retry, open at 72 h (CS 6, Q-FW-58) | host (scheduler, latch, storage); port (injection, read-back, HA, RTC word); Gate 2b | `cc_rsst.{h,c}` (`CC_KEY_RSST`, `rtc_rs`); main.c ANDs `cc_rsst_ok` into cell_admit and cell_keep | test_rsst (12) | M_rsst_* (24) |
| Event dispatch for HU4/HU6/HU7/HU13/XC_FAIL opens (CS 3.1) | host (event step opens in that step); port (dispatch at the poll) | main.c `control_step` | test_review3: test_r9_6_event_step_opens_mid_cycle, _opens_hom | M_cell_keep_stop_off, M_cell_hom_veto_off |
| HOLD_TRIP plausibility (CS 3.2; bound replaced in round 10 #4) | host; trip time: bench | `hold_timer_poll`, `cc_core_set_hold_diag` | test_review3: test_r9_4_* (7), test_r10_4_* (3) | M_r9_4_*, M_r10_4_* (see "Round 10") |
| PIR occupancy publishing (CS 7) | port (advisory, not a core input) | — | — | — |
| RTC latch-pending word (CS 8) | host (Q-FW-53); S31 retention: bench | unchanged | Q-FW-53 table | M_q53_* |
| esp32s3 + esp32s31 CI builds (CS 9) | CI | `.github/workflows/firmware.yml` matrix on `espressif/idf:v6.1.1` (digest-pinned); S31 is a supported target there, so the build needs no preview flag | CI jobs `idf-build (esp32s3)`, `idf-build (esp32s31)` | — |

**Harness changes.**
- Every wait in test_holdup is bounded (`POLL_WHILE`, 100 000 polls). A mutant that never reaches the condition now fails instead of hanging the suite. `M_hu3_admit_n2` hung the first targeted run.
- `mut.sh` runs each suite under `timeout ${MUT_SUITE_TIMEOUT:-600}`. A timeout is a harness crash, never a kill.
- Five mutants that left a parameter unused (a `-Werror` build failure, not a verdict) were rewritten to keep it referenced: M_du1_no_end, M_du5_invalid_store_ok, M_du3_multi_ppdu_long, M_du3_always_off, M_du8_no_shed.
- The targeted run showed five survivors:
  - **M_hu5_vsup_range, M_hu5_three_attempts, M_hu5_retry_window:** real test gaps, closed by test_hu5_vsup_range_alone, test_hu5_second_attempt_is_the_failure and test_hu5_retry_window_lapses.
  - **M_du5_read_err_ok, M_du5_old_poll:** equivalent mutants, because the read result was checked twice and pre-enable polls were filtered twice. The redundant checks were removed (`poll_ok`, and the `t_poll < t_en` guard; `fresh_one` already requires `poll_t ≥ t_en + 100 ms`). `M_du5_old_poll` was dropped with its guard.

**Disclosures (v0.8l).**
1. HU10: one availability sample per ≤ 10 s period. A MODE episode or a refresh can push one sample past 10 s.
2. HU14 RESET is reported at every boot until READY.
3. HU6: a failed status read counts as "not MODE = 1" (stale clock runs; fail-safe).
4. HU5: the 100 ms Q_CELL settle and the 100 ms retry gap are firmware choices.
5. A cell open (`cell_keep` false) during LOST/SHUTDOWN is taken at the return; the installer master outside heat_on_master is not opened by it.
6. DU5: an invalid CH13 reading counts as below BUF_LOW (the conservative case).
7. cc_wdproof has no latched PFB witness: a PFB-only loss that ended before step 4 is not seen there (the run-time HU12 path still sees it).
8. ~~`mains_hz` still accepts 50 Hz~~ Round 9: a 50 Hz setting is rejected. The 50 Hz arithmetic inside `cc_sense`, `cc_pfb` and `cc_t_*` remains but is unreachable through the configuration; `M_r2_f10_stage_after_window` became equivalent (round 9 section).
9. A status-valid reading below 14.5 V with AC_FAIL clear still latches F_AC_INCONS at 1600 ms (Q-FW-45/47, unchanged).
10. H-RS-ST: the 23 h schedule (accepted) and the 60 s abort retry are firmware choices; recovery and overdue rules are Q-FW-58 (ruled, round 9).

## Round 9 (hw-reviewer on 4628893, #5 7665656996; lead rulings #5 7665626318)

| # | Finding / ruling | Fix | Tests | Mutants |
|---|---|---|---|---|
| 1 | Step 1 could arm on a PFB loss seen by the read after CLR_WDR | `cc_wdproof.c`: every successful status read through the arm decision (after CLR_WDR, and after ARM_SET) is checked with `st_loss()`; a loss there takes the deferral path (no ARM_SET; the 10 s F_AC_SENSE bound runs) and yields no proof evidence | test_wdproof: test_r9_1_pfb_low_second_read_no_arm (no ARM edge, wait bound exercised), test_r9_1_pfb_low_after_arm_edge | M_r9_1_clr_read_loss_ignored, M_r9_1_arm_read_loss_ignored |
| 2 | heat_on_master could start during a no-admission interval | `cc_core.c` `hom_phase_veto`: `cell_admit` re-validated at the REQ_M energising edge; a drop cancels the edge and withdraws the reservation; an already energised call is not re-admitted | test_review3: test_r9_2_hom_admit_drop_at_edge, _drop_admitting, _drop_after_edge_kept | M_r9_2_edge_admit_unchecked |
| 3 | HU3 READY without a current HU5 check; non-consecutive samples | `cc_holdup.c`: promotion, `keep` and the HU14 fault clear require `xc_valid` at the promotion; a status-read failure, scan error or MODE-invalid poll restarts the count | test_holdup: test_r9_3_expiry_in_admission_degraded (READY, keep, fault and admit asserted), _scan_error_between_samples, _status_fail_between_samples | M_r9_3_xc_expiry_ignored, M_r9_3_missing_sample_keeps_run |
| 4 | HOLD_TRIP plausibility on the wrong clock | `hold_timer_poll`: an upper bound of MODE time (MODE, unread time, gaps > 15 ms and boot-to-first-poll charged); latched only when a trip is seen under 1.30 s; armed only in a cold session (`cc_core_set_hold_diag`). CS §3.2 states the limits | test_review3: test_r9_4_* (7) | M_r9_4_* (6), M_q49_hold_timer_acf_only |
| 5 / Q-FW-58 | R_S self-test failure cleared on reset | `cc_rsst` durable latch (flash `CC_KEY_RSST` + RTC word `rtc_rs`, Q-FW-53 pattern), installer clear + fresh pass, overdue FAULT + hourly retry, open at 72 h, storage fault after 3 writes. CS §6 | test_rsst (12): fail → reset / power cycle → no output, no automatic retest → clear → fresh pass; torn / IO / schema / invalid storage boot latched; RTC pending; power-loss window | M_rsst_* (24) |
| 6 | Board-port handoff lost timing and measurement requirements | CS §1.5 (FW-VBUS-BURST), §3 HU6 0.3 s, HU7, HU13 (d), §3.1 event dispatch (list of events, LOST exception), §3.2, §4 DU2 Q-W8, DU3/P-QB4 legal vs stress, DU8 late handling, §5 line cap (17.5–33 VAC, 5.1 / 17 VA), §11 host vs board vs bench. Sim: `sim_poll10`, `sim_event_step`; main.c `control_step` dispatches at the poll | test_review3: test_r9_6_event_step_opens_mid_cycle, _opens_hom | M_cell_keep_stop_off, M_cell_hom_veto_off |
| 7 | Evidence totals | Previous archive corrected to 297 = 293 + 4 (mutation section). Exact inventory for this revision below | — | — |
| Q-FW-56 | DU8 on CH1 | Implemented first at 16.85 V (c04acc3); **replaced by contract v0.8m CR-1 and r1** (section "Contract v0.8m" below) | test_dui: test_du8_* (9) | M_du8_* (39) |
| 50 Hz | Reject a 50 Hz setting | `cc_core_set_cfg` refuses, init forces 60; CONFIG_REJECTED 128 | test_r9_50hz_rejected, test_r2_f10_staged_hz_exact_step | M_r9_50hz_accepted, M_r9_50hz_init_runs |

**Mutation-suite changes in round 9.**
- `M_r2_f10_stage_after_window` is now an **expected survivor** (equivalent): installing a staged configuration before the window is accepted matters only when `mains_hz` changes, and `frame_acceptable` reads no other configuration field. With 50 Hz rejected the order has no observable effect. It stays in the suite so a future frequency option restores the kill.
- `M_rsst_boot_torn_ignored` was equivalent (`cc_rec_read` returns ABSENT only when both copies are cleanly absent; a torn copy reads CORRUPT). The dead torn check in the ABSENT branch was removed and the mutant replaced by `M_rsst_boot_absent_trusted_any` (a CORRUPT record read as "never written").
- `M_r2_f2_power_before_frame` re-anchored (`power_step(c, in);`).

**Inventory at this revision (round 9 + v0.8m-r3, `e6be086`).** Host: **464 Unity cases in 14 suites**, all passing (builder.mi, `espressif/idf:v6.1@sha256:81893c71…`; per suite 12, 21, 9, 16, 40, 7, 46, 60, 37, 135, 4, 36, 29, 12; test_dui 29). Mutation: **393 mutants = 388 expected kills + 5 expected survivors** (M2_req_high_layer_off, M_f1_confirm_layer_off, M_f7_lift_qual_break_layer_off, M_r2_f3_edge_hom_veto_layer_off, M_r2_f10_stage_after_window), 0 harness crashes, "MUTATION CHECK: all outcomes as expected"; 70 of them `M_du8_*`. Run log: `firmware/mutation-runs/components-b7bea64_test-d6aa9b3.log` (trees of `firmware/components` and `firmware/test` at `e6be086`). (The r2-only commit `2e18539` had no verified run; its placeholder is replaced here. Previous full run, v0.8m-r1: `firmware/mutation-runs/components-b02c1f1_test-7a39aff.log` on `d3365d8`, 354 = 349 + 5, all as expected. Before r1: `firmware/mutation-runs/components-f48ee83_test-e6b2805.log` on `7d193a4`, 341 = 336 + 5, all as expected.)

**Disclosures (round 9).**
1. F4: a MODE pulse inside one ≤ 15 ms interval with MODE = 0 read at both ends is unobserved; the bound is never reduced for bleed (no discharge law in the contract); the diagnostic is armed only in a cold session, so after the boot proof's WDO it is mostly disarmed. Minor item for the control-spec brief.
2. DU8: CR-1 is closed by contract v0.8m (16.85 V did not imply LL_OK; 16.90 V does, with a read-back). See "Contract v0.8m".
3. H-RS-ST: the failed-write-then-power-loss window (CS §6) is the same class as Q-FW-53; the power-on test still gates outputs after it.
4. The event step (CS §3.1) is a board-port obligation; host tests show the core opens in that step, not the board latency.

## Contract v0.8m (hw/g2a-parts @ 7602bb0, ruling #3 Q-CR1), v0.8m-r1 (@ a51c386, #3 7665789115), v0.8m-r2 (@ 791a50a, #3 7665836564) and v0.8m-r3 (@ a171309, #3 7665892296)

The control spec (`docs/control-spec.md`) is traced to **v0.8m-r3 @ `a171309`** (`origin/hw/g2a-parts`, frozen), which is v0.8m @ `7602bb0` plus the DU8 retry limit (r1), the DU8 T_BL_MAX deadline (r2) and the DU8 fail-dark poll watchdog with the r3 read-back wording (r3). v0.8m is CR-1 and CR-2 against frozen v0.8l, "wording and firmware constants only, no electrical change". Section numbers are unchanged. All rows below are in `cc_dui.c` / `cc_dui.h` and `test/host/test_dui.c` unless named.

| Contract item | Status | Code | Tests | Mutants |
|---|---|---|---|---|
| CR-1 / DU8: every FW-VBUS-BURST sample > **CC_V_BUS_REARM 16.90 V** continuously for 100 ms (any at or below restarts) | host | `cc_types.h` `CC_V_BUS_REARM`; `cc_rearm_step(now, v_new, v_valid, v_min, st_ok, shed)`, strict `>`; 100 ms bracketed by samples; samples > 115 ms apart break the run (`CC_REARM_SAMPLE_GAP_MS`) | test_du8_threshold_strict, test_du8_burst_cadence | M_du8_threshold_ge, _threshold_above_ll, _invalid_counts, _gap_ignored, _gap_116, _idle_gap_ignored, _idle_gap_116, _not_bracketed, _early |
| CR-1 / DU8: LL_SHED read at the next poll; still 1 restarts the 100 ms | host | one pulse sets `rb_pending`; the next poll restarts the run; SHED = 1 **or a failed 165 read** counts a retry | test_du8_rearm, test_du8_readback | M_du8_readback_ignored, _rb_fail_clear, _retry_uncounted, _multi_pulse, _no_shed, _st_fail_pulses |
| CR-1 / DU8: within 150 ms; ≤ 373 ms per shed (43 + 80 + 100 + 150) | host (150 ms); bench (373 ms) | 150 ms from the qualification end (run start + 250 ms); a later pulse is issued and `late++` | test_du8_late_pulse_counted | M_du8_late_uncounted, _late_at_250, _late_from_run |
| r1 / DU8: **N_R = 1** retry per shed with the backlight on | host | `CC_REARM_N_R` 1; `shed_retries` counts read-backs still 1 (or unread) in the shed; reset by the read-back clear | test_du8_r1_persistent_shed, test_du8_r1_retry_budget (5 ms polls: pulses 100 / 205 → persistent; 10 ms polls: the unread read-back is the watchdog's) | M_du8_r1_unlimited, _two_retries, _no_retry, _budget_not_reset |
| r1 / DU8: persistent shed: BL_EN low, UI_SHED_PERSIST to HA, the screen sleeps | host (state); board port (BL_EN level, HA report, session end) | `enter_persist`: `persist`, `bl_en` = false, `persist_events`++ once per persistent shed | test_du8_r1_persistent_shed | M_du8_r1_persist_bl_on, _unreported |
| r1 / DU8: attempts at most once per 1 s as a ≤ 20 µs BL_EN high pulse plus read-back; each attempt qualified (**Q-FW-60 ruled**, #5 7676841724) | host (rate, qualification, read-back); board port (pulse polarity and width) | `CC_REARM_PERSIST_MS` 1000 from `att_ref` (the previous pulse, or the deadline entry); 100 ms above 16.90 V before each; never counted late | test_du8_r1_persistent_shed, test_du8_r1_retry_budget (no attempt at 16.90 V) | M_du8_r1_persist_no_rate, _persist_rate_le, _last_pulse_unset, _persist_late, **_unqualified** |
| r1 / DU8: BL_EN raised only after a read-back of SHED = 0; the read-back is never skipped | host | only the post-pulse read-back clears `persist` and raises `bl_en` | test_du8_r1_persistent_shed (non-read-back 0, unreadable, clear) | M_du8_r1_clear_stays_dark, _any_zero_unlatches, M_du8_rb_fail_clear, M_du8_r3_persist_clear_unlatched |
| r2 / DU8: **T_BL_MAX = 800 ms** from shed detection (the first valid fresh poll reading LL_SHED = 1) | host | `CC_T_BL_MAX_MS` 800; `shed_since` set at the detection poll (valid read, SHED = 1, `shed_active` not yet set) | test_du8_r2_stalled_qualification (detection 0 → dark 800; an unreadable first poll → detection 10, dark 810) | M_du8_r2_detect_unread, _detect_resets, _deadline_gt, _deadline_plus_poll |
| r2 / DU8: not extended by qualification restarts or by the retry | host | only the read-back clear, a watchdog expiry or the persistent path clear `shed_since` | test_du8_r2_stalled_qualification (CH1 dips every 60 ms for 3 s: no pulse, BL_EN low at 800), test_du8_r3_stalled_deadline_timer (polls at 5 + 10k: the deadline timer at 800, not the 805 poll), test_du8_r2_deadline_readback (retry at 110: dark at 800, not 910) | M_du8_r2_no_deadline, _restart_extends, _retry_extends |
| r2/r3 / DU8: at the deadline no new pulse; BL_EN low unless the latest read-back is valid, fresh, after the last pulse and SHED = 0; **a pending, missing or stale read-back counts as SHED = 1** | host | at a poll the read-back is processed first (0 ms old), then `deadline_check`, then the pulse; `cc_rearm_deadline_tick` (timer hook) drops a pending read-back as SHED = 1 (`rb_lost`) | test_du8_r2_deadline_readback, test_du8_r3_missed_poll_deadline (tick first / ISR first / read-back pending at the tick) | M_du8_r2_clear_keeps_deadline, _deadline_before_rb, M_du8_r3_deadline_rb_kept, _deadline_tick_dead, _deadline_due_late |
| r2 / DU8: then BL_EN low and the persistent path (whichever of the failed retry, a missed poll or the deadline comes first) | host (state); board port (BL_EN level, HA report) | `enter_persist` shared by the retry and deadline paths; `deadlines`++; first persistent attempt ≥ 1 s after a deadline entry | test_du8_r2_stalled_qualification, test_du8_r2_deadline_readback | M_du8_r2_entry_no_spacing, _uncounted, M_du8_r1_persist_bl_on, _unreported |
| r3 / DU8: **15 ms poll watchdog** re-armed by every valid 165 poll; expiry (missed, invalid or stale poll) drives BL_EN low from the ISR, no pulse, SHED possibly set | host (pure-logic ISR hook); board port (gptimer IRAM ISR, GPIO, lock) | `CC_POLL_WD_MS` 15; `last_ok`; `cc_rearm_wd_isr` / `cc_rearm_wd_due`; `wd_expire`: `bl_en` = false, `shed_active`, pending read-back lost (SHED = 1), qualification restarts, backlight-on shed ends, `wd_events`++, disarmed until the next valid poll; step backstop at > 15 ms | test_du8_r3_wd_boundaries (114 no / 115 yes; step 115 valid / 131 expired; invalid poll does not re-arm), test_du8_r3_missed_poll_detection, test_du8_r3_missed_poll_readback | M_du8_r3_isr_late, _isr_early, _isr_dead, _isr_disarmed_fires, _step_ge, _step_no_backstop, _step_backstop_late, _wd_not_rearmed, _invalid_rearms, _wd_bl_stays, _wd_no_shed, _wd_rb_kept, _wd_no_restart, _wd_keeps_deadline, _wd_stays_armed, _wd_uncounted, _wd_due_late |
| r3 / DU8: BL_EN rises again only through the re-arm path (CH1 qualification, pulse, valid fresh read-back of SHED = 0) | host | after an expiry the attempt is a BL_EN high pulse; only the read-back clear raises `bl_en`; a dark is not UI_SHED_PERSIST (Q-FW-61) | test_du8_r3_missed_poll_detection (3 variants; no deadline while dark), test_du8_r3_missed_poll_readback | M_du8_r3_wd_sets_persist, _dark_fail_not_persist, _deadline_while_dark, _pulse_needs_poll_shed |
| r3 / DU8: **SHED is never declared clear without a valid fresh read-back** | host | `shed_active` is cleared only by the read-back poll (≤ 15 ms after the pulse, else the watchdog has dropped it); a valid SHED = 0 at any other poll changes nothing | test_du8_r3_poll_zero_not_clear, test_du8_r3_property (8 seeds × 6000 polls, LCG: random polls, misses, sheds, stalls; invariants checked after every event) | M_du8_r3_poll_zero_ends_shed, _clear_keeps_shed, M_du8_r1_any_zero_unlatches |
| r3 / DU8 (firmware's choice): no BL_EN before the first valid poll | host | `cc_rearm_bl_en` = `bl_en` ∧ a valid poll since reset or the last expiry (Q-FW-62) | test_du8_r3_wd_boundaries | M_du8_r3_bl_before_first_poll |
| r3 / DU8: MCU fault: TPS3430 WDO ≤ 1.84 s after the last kick forces BL_EN_out low in hardware, ≤ 0.2223 J once per session; keep the interrupt watchdog and WDI kick | hardware; board port (unchanged kick); bench P-QB4 (MCU halt) | CS §4 DU8-WD board-port obligations | — | — |
| r3 / DU6: 17 clean at 373 ms; **7 worst-case at ≤ 816 ms (0.0986 J)**; one MCU hang at 0.2223 J plus 5 sheds; supersedes r2 (7 at 831 ms / 0.1004 J) and r1 (9 at 713 ms) | hardware sizing; bench P-QB4 | CS §4 DU6/DU7 (a missed poll blanks the backlight ≥ 100 ms; the DU1 "no blank" pass assumes zero missed polls) | — | — |
| CC_V_BUS_ABOVE_LL 16.85 V kept for its other uses (Q-FW-48 retry) | host | `cc_core.c` unchanged | test_review3 (Q-FW-50 tests) | existing |
| CR-2 / HU5 validity; HU13 (e) and HU14 name hardware LL_SHED (XC_BLOCKED_INH) | host (already implemented as Q-FW-57 / Q-FW-59) | no change | existing test_holdup | existing |

**Disclosures (v0.8m).**
1. `CC_REARM_SAMPLE_GAP_MS` = 115 ms is firmware's choice (one 100 ms FW-VBUS-BURST window + the Q-FW-54 15 ms allowance); the contract says "continuously" without a sample spacing. A board port that misses a burst restarts the qualification; T_BL_MAX bounds the shed regardless.
2. "Within 150 ms" is read as 150 ms after the 100 ms qualification ends, because the 373 ms sum adds 100 + 150.
3. A read-back that fails (165 unreadable) is SHED = 1, as r3 now states.
4. **Q-FW-60 (ruled, #5 7676841724):** each persistent attempt keeps the 100 ms qualification above 16.90 V. Disclosed fail-dark band: true V_bus between the U78 LL_OK rising threshold and ≈ 16.67 V (16.90 V − E_VBUS) never qualifies, so the screen stays dark (store not loaded) though LL_OK may be high. CS §10.1.
5. After a deadline entry, the first persistent attempt waits 1 s from the entry (`att_ref`); firmware's choice (the contract says "at most once per 1 s").
6. Detection is the first poll with a valid 165 read of LL_SHED = 1; an unreadable poll is not detection, and if no valid poll follows within 15 ms the watchdog darkens the backlight first (the contract's "≤ 15 ms poll-watchdog bound" term).
7. **r3 behaviour change from the r2 commit `2e18539`:** a valid SHED = 0 at a poll that is not a read-back no longer ends a shed (r3 "never declared clear without a valid fresh read-back"); the shed continues until a pulse and its read-back. Freshness of the clearing read-back is guaranteed by the watchdog (≤ 15 ms after the pulse poll), not by a separate age check.
8. **Q-FW-61 (open):** a watchdog dark is not a persistent shed (no UI_SHED_PERSIST, no 1 s limit); one dark attempt, then the persistent path; a SHED = 1 read while dark starts no T_BL_MAX. **Q-FW-62 (open):** the watchdog is armed whenever a valid poll has been seen (in and out of a DU1 session); no BL_EN before the first valid poll. Quotes in CS §10.1.
9. The watchdog ISR and the deadline one-shot are pure-logic hooks here; the board port must implement them with hardware timers (CS §4 DU8-WD). Host tests do not show ISR latency, GPIO drive or the TPS3430 backstop; those are bench P-QB4 cases.
10. **Commit `2e18539`** (r2 only, pushed by the previous firmware agent after its round-9 report, 831 ms figures, no watchdog, a `MUTLOG_PLACEHOLDER` in this file) was never reported on #5; it is superseded by this revision, which builds on it.

## Round 10 (hw-reviewer on cbbdf7a, #5 review of 2026-12-13 21:22 UTC)

| # | Finding | Fix | Tests | Mutants |
|---|---|---|---|---|
| 1 | DU8: an unread dark attempt (watchdog ISR or step backstop) was not accounted like a SHED = 1 read-back | One routine `rb_fail` for every failed read-back (SHED = 1, invalid, lost to the ISR, the step backstop or the deadline). A dark attempt (`rb_dark`) or the used-up retry enters the persistent path; `enter_persist` is idempotent (one UI_SHED_PERSIST); a failed persistent attempt keeps `att_ref` = its pulse (≥ 1 s spacing) | test_dui: test_r10_1_unread_dark_attempt_persists_once (ISR at 135, step backstop at 140, invalid poll at 130; backlight-on loss uses the retry) | M_r10_1_rb_lost_dropped, _dark_flag_unset, _persist_reported_twice, _persist_rb_resets_spacing; M_du8_r3_dark_fail_not_persist re-anchored |
| 2 | DU8: a read-back after the 800 ms deadline could rescue a shed when the timer was late | `catch_up`: elapsed watchdog / deadline events are applied in due-time order before the poll's read-back (deadline first on a tie; at a poll, events due exactly now are on time); both timer hooks use the same routine | test_dui: test_r10_2_deadline_order (exact 800; read at 801 after a late timer; both overdue, deadline first via step and via ISR; watchdog first; tie; retry in flight at the deadline, reported once) | M_r10_2_late_rb_rescues, _wd_before_deadline, _tie_wd_first, _one_event_per_call; r2/r3 DU8 mutants re-anchored (15) |
| 3 | Port handoff used the raw `bl_en` field; ISR GPIO write not conditional on a confirmed expiry | Public `cc_du_bl_en(w, a)` = DU5 ∧ `cc_rearm_bl_en(a)` (gated: false before the first valid read); hooks return true only when an event was applied, and the port writes the GPIO only then (CS §4 DU8-WD board-port obligations 1–3) | test_dui: test_r10_3_gated_bl_en (never high before the first valid read; store at CC_BUF_LOW_V; stale hooks return false) | M_r10_3_du_bl_raw, _du_ignores_du5, _stale_hook_true |
| 4 | F_HOLD_TIMER asserted from an indefensible bound (sub-poll MODE pulses invisible) | Bound = time since the cold reset + the board's pre-reset bound (`cc_core_set_hold_diag(c, cold, pre_reset_ms)`); unknown pre-reset bound (−1) suppresses. `CC_HOLD_OBS_GAP_MS` removed. Q-FW-63 asks electronics for the pre-reset bound | test_review3: test_r9_4_premature_trip_latches (rewritten), test_r10_4_hidden_charge_trip_no_latch, test_r10_4_pre_reset_time_charged, test_r10_4_unknown_pre_reset_suppressed, test_r9_4_poll_level_charge (rewritten) | M_r10_4_ub_observed_only, _pre_reset_ignored, _unknown_pre_armed; M_r9_4_boot_uncharged re-targeted; M_r9_4_pf_not_mode, _gap_uncharged, _prev_end_ignored and M_q49_hold_timer_acf_only retired with the observed-MODE code |
| 5 | R_S: a confirmed FAIL did not survive a warm reset before the first flash write | `cc_rsst_result(s, hal, now, r)` writes the RTC word SET synchronously at the FAIL; `cc_rsst_ok` is false at once; the port delivers the result before the control step (`main.c` order: `cc_rsst_ok` → core step → `cc_rsst_persist`), so outputs are inhibited in that step without waiting for flash. Residual cold-loss window: CS §6, ruling requested (Q-FW-64) | test_rsst: test_r10_5_fail_warm_reset_before_persist, test_r10_5_torn_or_failed_write_then_warm_reset, test_r10_5_cold_interruption_needs_fresh_pass | M_r10_5_fail_no_rtc_set, M_r10_5_fail_rtc_deferred |

**Disclosures (round 10).**
1. A timer hook and a poll racing at the same instant are serialised by the lock; whichever runs first decides. Both orders end dark or end on an on-time valid read-back (CS §4 DU8).
2. Either timer hook applies whatever is overdue, so a late deadline tick can apply an overdue watchdog expiry and return true (`test_du8_r3_missed_poll_deadline`).
3. The F_HOLD_TIMER diagnostic now only covers the first 1000 ms of a cold session minus the pre-reset bound, and stays suppressed until electronics answers Q-FW-63.
4. R_S: the cold-power-loss window between the FAIL and the first confirmed flash record is not covered by Q-FW-58; exposure and options in CS §10.1 Q-FW-64.

**Inventory at this revision (round 10, `feaf72d`).** Host: **473 Unity cases in 14 suites**, all passing (builder.mi, `espressif/idf:v6.1@sha256:81893c71…`; per suite 12, 21, 9, 16, 40, 7, 46, 60, 37, 138, 4, 36, 32, 15; test_review3 138, test_dui 32, test_rsst 15). Mutation: **405 mutants = 400 expected kills + 5 expected survivors** (M2_req_high_layer_off, M_f1_confirm_layer_off, M_f7_lift_qual_break_layer_off, M_r2_f3_edge_hom_veto_layer_off, M_r2_f10_stage_after_window), 0 harness crashes, "MUTATION CHECK: all outcomes as expected"; 70 `M_du8_*`, 16 `M_r10_*`. Delta from 393: + 16 `M_r10_*` − 4 retired (`M_r9_4_pf_not_mode`, `M_r9_4_gap_uncharged`, `M_r9_4_prev_end_ignored`, `M_q49_hold_timer_acf_only`). Run log: `firmware/mutation-runs/components-32fb2a1_test-a5d465a.log` (trees of `firmware/components` and `firmware/test` at `feaf72d`; the final `rc=0` line is the container's exit status). Five mutants failed to build under `-Werror` (unused parameter) in a targeted pre-run and were rewritten to keep the parameter referenced before this run: M_du8_r2_entry_no_spacing, M_r10_3_du_ignores_du5, M_r10_5_fail_no_rtc_set, M_r10_4_ub_observed_only, M_r9_4_boot_uncharged.

## Round 11 (hw-reviewer on 94b6a24, #5 7687999012; lead ruling Q-FW-64 #5 7687250838; electronics Q-FW-63 #8 7687782643)

| # | Finding | Fix | Tests | Mutants |
|---|---|---|---|---|
| 1 | R_S: a newly confirmed FAIL after a clear whose read-back failed was lost on a warm reset (cached `rec` said "failed" so no write; stale clear state) | Every FAIL unconditionally writes RTC `RSF1`, sets `rtc_pending`, sets `rec` = −1 (unknown, forces a confirmed write) and drops `clear_auth`, `clear_pass`, `passed`, `retry_at`. Any unconfirmed write also sets `rec` = −1. RTC hooks are mandatory: absent hooks → `no_rtc`, FAULT 82, `cc_rsst_ok` false for the session (fail closed) | test_rsst: test_r11_1_stale_clear_fail_warm_reset, test_r11_1_reauth_after_unconfirmed_clear_rewrites, test_r11_1_no_rtc_fail_closed; test_rsst_clear_then_fail_again updated | M_r11_1_* (5); M_r10_5_fail_no_rtc_set re-anchored; M_r10_5_fail_rtc_deferred retired (the RTC write is now unconditional, the mutant's anchor is gone) |
| 2 | R_S FAIL during the AC-loss ride-through (`lost`) waited (cell gates are deferred in `lost`) | New input `cc_in_t.rs_fail` (= `cc_rsst_fault`): `protect_step` drops every call with reason FAULT in every power state; heat_on_master unsafe/stop vetoes and `prereq` honour it. Runs start only on `cc_rsst_due` ∧ `cc_core_rsst_may_start` (power ok, no hold); a run already in progress at an AC loss may finish. Ordinary ride-through unchanged | test_review3 (integrated, sim + rsst): test_r11_2_rs_fail_in_lost_opens_outputs, test_r11_2_ride_through_unchanged, test_r11_2_hom_rs_fail_in_lost, test_r11_2_rs_fail_in_q45_hold_opens_outputs, test_r11_2_core_refuses_calls_on_rs_fail | M_r11_2_* (8, incl. M_r11_2_drop_not_in_hold) |
| 3 | DU8 port handoff mixed steady BL_EN writes with the pulse; a pulse that never ran could qualify a read-back | Request/execute split: `cc_rearm_step` only requests (`pulse_req`); the port asks `cc_du_pulse_admit` (refused while a DU5 wake withholds BL_EN, Q-FW-65), drives the pulse at polarity `cc_du_pulse_high` (= ¬steady level), then calls `cc_rearm_pulse_done`, which alone arms the read-back. An unexecuted request is cancelled at the next poll / ISR / deadline and counted (`unexec`); it uses no retry and qualifies nothing. CS §4 DU8-WD obligations (3) steady, (3a) pulse | test_dui: test_r11_3_unexecuted_pulse_no_readback, test_r11_3_pulse_admit_polarity | M_r11_3_* (11); M_du8_late_* and M_r10_1_dark_flag_unset re-anchored |

**Rulings applied (round 11).**
- **Q-FW-63** (electronics): `CC_HOLD_PRE_RESET_MS` = 300 ms until W8(f); `CC_HOLD_BOOT_GRACE_MS` = 1300 ms: a hold trip in the first 1.3 s after boot is never a fault (INFO 121 once per session, with the bound). Test test_r11_q63_grace_boundary; test_r9_4_premature_trip_latches now asserts no latch; test_r10_4_pre_reset_time_charged asserts the 300 ms charge. Mutants M_r11_q63_* (4). M_r9_4_warm_armed and M_r9_4_never_latches retired: F_HOLD_TIMER can no longer latch, so there is no latch for them to remove (Q-FW-66).
- **Q-FW-64 (A)**, conditional Gate 2b disposition: exposure, intermittent-fault escape, the unbounded case while writes keep failing, the fresh power-on PASS after a cold interruption and the 50 ms escalation to option (C) recorded in CS §6; bench rows (FAIL-to-confirmation, NVS write/read-back with retry and erase) in CS §11.

**New questions.** Q-FW-65 (pulse admission while DU5 withholds; firmware refuses) and Q-FW-66 (F_HOLD_TIMER unreachable under the 1.3 s grace; firmware recommends retiring it) and Q-FW-67 (the watchdog proof's post-WDO HOLD_TRIP read lies inside the 1.3 s grace and fails closed as F_WDT_SELFTEST; not changed), CS §10.1. Since ruled: Q-FW-65 (a) and Q-FW-66 (a) (#5 7699527374), Q-FW-67 (b) (#5 7699646845, implemented in round 11b).

**Inventory at this revision (round 11, `b00ba25`).** Host: **484 Unity cases in 14 suites**, all passing (builder.mi, `espressif/idf:v6.1@sha256:81893c71…`; per suite 12, 21, 9, 16, 40, 7, 46, 60, 37, 144, 4, 36, 34, 18; test_review3 144, test_dui 34, test_rsst 18). Mutation: **430 mutants = 425 expected kills + 5 expected survivors** (M2_req_high_layer_off, M_f1_confirm_layer_off, M_f7_lift_qual_break_layer_off, M_r2_f3_edge_hom_veto_layer_off, M_r2_f10_stage_after_window), 0 harness crashes, "MUTATION CHECK: all outcomes as expected"; 28 `M_r11_*`. Delta from 405: + 28 `M_r11_*` − 3 retired (`M_r10_5_fail_rtc_deferred`, `M_r9_4_warm_armed`, `M_r9_4_never_latches`). Run log: `firmware/mutation-runs/components-210773d_test-c1a47eb.log` (trees of `firmware/components` and `firmware/test` at `b00ba25`; the final `rc=0` line is the container's exit status). The full run on `08bd6b3` reported MISMATCH: two mutants failed to build under `-Werror` (M_r11_1_stale_rec_skips_fail, misleading indentation; M_r11_3_admit_no_request, unused parameter). Their seds were rewritten in `b00ba25` and both are killed in this run.

## Round 11b (round 11 RETURNED, #5 7699646845; lead rulings Q-FW-67(b) and R_S persistence in `lost`)

| # | Finding | Fix | Tests | Mutants |
|---|---|---|---|---|
| 1 | Q-FW-67(b) not implemented: the watchdog proof's post-WDO read failed terminally on HOLD_TRIP = 1 inside the 1.3 s boot grace | Step 4: HOLD_TRIP = 1 before `CC_HOLD_BOOT_GRACE_MS` is inconclusive (the other step 4 checks still fail first). Fail closed: no ARM, no pass; the attempt stays counted and is marked `late = CC_WD_LATE_GRACE` at boot; state `CC_WDP_WAIT_GRACE`. `cc_wdp_poll` takes a fresh read once the grace ends: still set → F_WDT_SELFTEST; clear → retry across the WDO that follows (kicks withheld), recognised at the next boot (`grace_retry`, not unplanned) as a new counted attempt with fresh evidence, bounded by `CC_WD_MAX_ATTEMPTS`. A read at or after 1.3 s with HOLD_TRIP = 1 fails at once. Log `CC_LOG_WD_GRACE` (a = 0 in-grace, 1 cleared, 2 still set, 3 retry boot) | test_wdproof: test_r11b_1_in_grace_trip_retry_passes (reviewer's repro: 100 ms set, 1300 ms clear, retry passes), test_r11b_1_trip_after_grace_terminal, test_r11b_1_boot_read_after_grace_terminal, test_r11b_1_other_evidence_still_terminal, test_r11b_1_retry_exhaustion, test_r11b_1_marker_bounded | M_r11b_1_* (13) |
| 2 | R_S FAIL in `lost` started an ordinary NVS write (lead ruling: inhibit and RTC latch at once, no NVS write while `lost`) | `cc_rsst_persist(s, hal, flash_ok)`; `cc_core_flash_ok` = ¬(`lost` ∨ `shutdown`) ∧ ¬Q-FW-45 hold; `main.c` passes it. Without a window: RTC `RSF1` kept (or set), `deferred`, no write started; the record is written at the AC return, or after a warm reset at the next boot's first window (booted latched from the RTC word). Q-FW-64(A) record in CS §6 updated: a cold loss in `lost` before the AC return loses the FAIL record; outputs already open; the next boot is unauthorised and needs a fresh PASS; 50 ms escalation kept | test_rsst: test_r11b_2_fail_deferred_then_written, _deferred_warm_reset_latched, _deferred_cold_loss_needs_fresh_pass, _deferral_sets_rtc_for_boot_latch, _clear_deferred_latch_holds. test_review3 (integrated, sim + rsst, main.c order, slot write attempts counted by the sim): test_r11b_2_no_nvs_write_in_lost_written_on_return, _no_nvs_write_through_shutdown, _warm_reset_in_lost_keeps_latch, _no_nvs_write_in_q45_hold | M_r11b_2_* (7); M_rsst_rtc_not_set_before_write re-anchored (comment text) |

**Disclosures (round 11b).**
1. A `WAIT_GRACE` boot never passes in-session: the first kick window ends at 1.30 s, the same instant as the grace, so the retry always runs across a WDO and costs one counted attempt plus one WDO cycle.
2. "Terminal" after the grace is F_WDT_SELFTEST for that boot; the late kicks let a WDO follow and the next boot spends another counted attempt, so a persistent trip ends in F_WDT_SELFTEST at boot within `CC_WD_MAX_ATTEMPTS`. ARM is never set throughout.
3. `CC_WD_LATE_GRACE` (2) is a new value of the PROOF_ATTEMPTS `late` byte under the same schema (4); `load_att` bounds it (> 2 is an NVS failure).
4. The Q-FW-45 hold is also excluded from the R_S flash window (no new flash operation while AC is unconfirmed). Firmware's addition in the implementation; confirmed by the lead as a ruling.
5. `main.c` does not run the watchdog proof yet (skeleton); the port obligation to poll `cc_wdp_poll` in `CC_WDP_WAIT_GRACE` with kicks withheld is in CS §11.

**Rulings recorded (round 11b).** Q-FW-67 (b) and R_S persistence in `lost` (#5 7699646845), implemented above. The Q-FW-45 hold joins `lost` and `shutdown` in the no-NVS-write rule (lead ruling, confirmed after the implementation; CS §6, §10.1). Q-FW-65 (a): no re-arm pulse while DU5 withholds BL_EN, as implemented. Q-FW-66 (a): F_HOLD_TIMER retired; the hold-timer trip time stays a bench item (#5 7699527374; CS §3.2, §10.1).

**Inventory at this revision (round 11b, `0c20e46`).** Host: **499 Unity cases in 14 suites**, all passing (builder.mi, `espressif/idf:v6.1@sha256:81893c71…`; per suite 12, 21, 9, 16, 46, 7, 46, 60, 37, 148, 4, 36, 34, 23; test_wdproof 46, test_review3 148, test_rsst 23). Mutation: **450 mutants = 445 expected kills + 5 expected survivors** (M2_req_high_layer_off, M_f1_confirm_layer_off, M_f7_lift_qual_break_layer_off, M_r2_f3_edge_hom_veto_layer_off, M_r2_f10_stage_after_window), 0 harness crashes, "MUTATION CHECK: all outcomes as expected"; 20 `M_r11b_*` (13 `M_r11b_1_*`, 7 `M_r11b_2_*`). Delta from 430: + 20 `M_r11b_*`. Run log: `firmware/mutation-runs/components-bc43331_test-6ecc267.log` (trees of `firmware/components` and `firmware/test` at `0c20e46`; 07:56–10:35 PT 2026-12-14; the final `rc=0` line is the container's exit status). The full run on `5dac5c8` reported MISMATCH: `M_r2_f4_att_range_unchecked`'s sed no longer applied (its anchor was the old `a->late > 1` bound). It was re-anchored on `CC_WD_LATE_GRACE` in `0c20e46` and is killed in this run.

## Round 11c (round 11b RETURNED, #5 7712820296; Q-FW-67(b) corrections)

| # | Finding | Fix | Tests | Mutants |
|---|---|---|---|---|
| 1 | The boot path classified HOLD_TRIP by processing time: sampled at 1295 ms, decided after flash work at 1315 ms, it became terminal | `cc_wdp_boot` takes the clock (`t_st`) immediately before the boot status read; step 4 compares that acquisition time with `CC_HOLD_BOOT_GRACE_MS`. A read that may straddle the boundary counts as in-grace (a fresh post-grace read decides). A fresh asserted sample at or after 1.3 s stays terminal. The sim gains `erase_delay_ms` (slow erase) | test_wdproof: test_r11c_1_sample_time_not_processing_time (1295 ms sample, 20 ms per erase and 5 ms per write, decided at ≥ 1315 ms: inconclusive, then the fresh read qualifies), test_r11c_1_boundary_pair (1299 ms inconclusive; 1300 ms terminal at once, slow flash) | M_r11c_1_* (2) |
| 2 | The retry marker, written before qualification, survived a skipped or failed post-grace read; the next WDT_RST boot re-armed with HOLD_TRIP still high | Two marker values. `CC_WD_LATE_PENDING` (2) is written at boot for an inconclusive read and never authorizes a re-arm. `CC_WD_LATE_QUALIFIED` (3) is written by `cc_wdp_poll` only after a fresh post-grace read with HOLD_TRIP = 0 (durable first; a failed write is F_WDT_SELFTEST, a torn one leaves PENDING). A boot that finds PENDING (any reset type, the flag-found path, a planned request) runs `grace_requalify`: no CLR_WDR, no ARM_SET, one more counted attempt, PENDING kept and read back, `CC_WDP_WAIT_GRACE` for a fresh read. A cold power-on restarts the count but keeps PENDING. Only QUALIFIED after a WDO is the retry. `CC_WD_MAX_ATTEMPTS` bounds all of it. Log `CC_LOG_WD_GRACE` a = 4 (re-qualify) | test_wdproof, each across the following reset: test_r11c_2_skipped_poll_no_rearm, _asserted_then_wdo_no_rearm (no ARM_SET after the first attempt until F_WDT_SELFTEST at the bound), _unreadable_then_wdo_no_rearm, _qualified_retry_passes, _qualified_write_torn_no_rearm, _qualified_write_fails_no_rearm, _cold_boot_keeps_pending, _flag_with_pending_no_rearm, _planned_with_pending_no_rearm; the round 11b tests now also check PENDING at boot and QUALIFIED after the fresh read | M_r11c_2_* (12); 4 `M_r11b_1_*` and `M_r2_f4_att_range_unchecked` re-anchored (`CC_WD_LATE_GRACE` renamed) |

**Disclosures (round 11c).**
1. The acquisition time is taken immediately before the status read, so it is a lower bound on the sample time. A read that crosses 1.3 s while in progress is treated as in-grace (inconclusive), which costs a re-read but never ends in a false terminal or a pass.
2. A skipped, unreadable or asserted post-grace read now costs one more counted attempt per boot (re-qualify) before any retry. The retry itself remains a new counted attempt. With `CC_WD_MAX_ATTEMPTS` = 3, one re-qualification leaves exactly one retry.
3. The QUALIFIED write starts at ≥ 1.30 s and must complete before the WDO (tWDU ≥ 1.36 s). If the WDO tears it, the record's older PENDING copy wins and the next boot re-qualifies, which is fail-closed but costs an attempt. The write time is a new bench measurement (CS §11).
4. The retry boot does not re-check HOLD_TRIP before ARM_SET. Its own read is inside the grace and therefore inconclusive by the Q-FW-63 rule; the qualifying witness is the fresh post-grace read of the previous boot. The retry's own step 4 again applies the grace rule.
5. `CC_WD_LATE_QUALIFIED` (3) is a new value of the `late` byte under schema 4; `load_att` rejects values above 3. A record written by this image with `late` = 3 reads as an NVS failure (F_WDT_SELFTEST, fail-closed) under the round 11b image.
6. A corrupt PROOF_ATTEMPTS record at a cold power-on is reset to 0, as before. PENDING cannot be recovered from it; the cold boot then runs an ordinary counted attempt.

**Inventory at this revision (round 11c, `2af61e5`).** Host: **510 Unity cases in 14 suites**, all passing (builder.mi, `espressif/idf:v6.1@sha256:81893c71…`; per suite 12, 21, 9, 16, 57, 7, 46, 60, 37, 148, 4, 36, 34, 23; test_wdproof 46 → 57, + 11 `test_r11c_*`). Mutation: **464 mutants = 459 expected kills + 5 expected survivors** (M2_req_high_layer_off, M_f1_confirm_layer_off, M_f7_lift_qual_break_layer_off, M_r2_f3_edge_hom_veto_layer_off, M_r2_f10_stage_after_window), 0 harness crashes, no stale anchors, "MUTATION CHECK: all outcomes as expected"; 14 `M_r11c_*` (2 `M_r11c_1_*`, 12 `M_r11c_2_*`), 20 `M_r11b_*`. Delta from 450: + 14 `M_r11c_*`. Run log: `firmware/mutation-runs/components-792cba5_test-1fc90ea.log` (trees of `firmware/components` and `firmware/test` at `2af61e5`; 15:33–18:20 PT 2026-12-14; the final `rc=0` line is the container's exit status). Disclosure: the first full run, on `f54ee4a`, reported "all outcomes as expected" but covered **463** mutants. When the round 11c block was inserted, the run line of `M_r11b_2_persist_ignores_window` was joined onto the section comment, so that mutant never ran. Counting run lines against the previous revision caught it; the line was restored in `2af61e5`. That run is not archived (incomplete); this run includes the restored mutant (killed).
## Known implementation gaps

1. Reboot-loop / OTA rollback (A12, E9) come with the board port (lead ruling).
2. UI/HA/BLE/ntfy/PIN/commissioning layers absent (§9.2 13, 15–19, 21).

## Questions for the lead (spec ambiguity)

Firmware's current choice is in the right column, and the code is annotated with the question ID.
Nothing here is settled until the lead rules on it.

| # | Question | Firmware's current choice (where in code) |
|---|---|---|
| Q-FW-1 | Burst-validity "R/C step": the slope allowance has no number in the spec | Max sine slew over the sample spacing, 2πf·Vpk·dt + 1 % FS (cc_sense.c `burst_step`) |
| Q-FW-2 | `F_SENSE_REF`: what clears it | Set by 3 consecutive out-of-tolerance half-cycles; cleared by one full window (12) in tolerance (`CC_SENSE_REF_CLEAR_COUNT`) |
| Q-FW-3 | "≥ 5 of 6 valid half-cycles" counted per polarity or over the 12 | Per polarity (`CC_WIN_MIN_VALID_PER_POL` 5) |
| Q-FW-4 | Class edges and `OFF_COVERAGE` comparisons: inclusive or exclusive | **Ruled:** spec number. Inclusive: powered at e ≥ 0.80; off at e ≤ 0.10 ∧ v ≤ V_OFF_MAX ∧ coverage (cc_sense.c `cc_class_from_e`; control-spec l.592) |
| Q-FW-5 | Rh_sw polarity with half-cycles in different ρ bands | Conservative: any reach above the PROBE band → `H`, else `A` (`cc_rho_from_pol`) |
| Q-FW-7 | `R_FAN_FIRST` is a "sequence" reason; how is it shown | Shown as WAITING with no `remaining_s` |
| Q-T2 | Demand profile: does min-run apply when the user selects Off | No, user Off ends the call at once (cc_core.c `user_off_demand`) |
| Q-FW-8 | Does a dip (AC back before shutdown) start a new proof epoch | Yes: epoch++ at the AC return (cc_core.c power_step) |
| Q-FW-10 | `F_HOLD_TIMER` "well under 1.30 s" | HOLD_TRIP with < 1.0 s accumulated AC_FAIL (`CC_HOLD_TIMER_MIN_MS`) |
| Q-FW-11 | AC_FAIL = 1 at proof step 1 | **Ruled:** deferred, deferrals counted; AC_FAIL still 1 after 10 s of charged wait (hidden time across a reset charged at its allocation; ≤ 12.04 s wall) → failed attempt and F_AC_SENSE (`CC_WD_AC_WAIT_MAX_MS`) |
| Q-FW-12 | Is E5 a `heat_on_master` veto (the §2.3.1 veto list names E2/E4/E6/E7/E8/E10/E11) | Yes, E5 added |
| Q-FW-15 | Frost value above the range on load | Run at the default 5.0 °C and raise A15 |
| Q-FW-16 | Does a blanking gap between two not_energised readings move the §3.7 origin | **Ruled:** bridged only within the blanking window |
| Q-FW-17 | Y1 external: are the "3 cycles" classifications or call cycles | 3 qualified not_energised classifications (`CC_Y1_EXT_CYCLES`) |
| Q-FW-18 | Unconfigured terminal powered at the probe, and stage-2 rows that match nothing | No t7. Default no close, retried for T_AMB, then E11 `unexplained` |
| Q-FW-20 | Proof step 4 flag commit later than 1.20 s | **Ruled:** a failed outcome, counted toward PROOF_ATTEMPTS, `flag_late` recorded. Race closed: the flag is sealed with its commit time and attempt number and validated on read (round 3 table) |
| Q-FW-21 | Close procedure order: step 2 (fault gate) is evaluated before step 1's ARM_SET | Reordered so ARM_SET is never pulsed while a fault holds; confirm |
| Q-FW-22 | ARM_SET retry period while ARM reads 0 | 1 s (firmware choice) |
| Q-FW-23 | §2.4 says Y1 is WAITING `R_MIN_OFF` (power_dip) during `lost`, but the §3.4 prerequisite order would report `R_NO_AC` | `R_MIN_OFF` cause power_dip kept; no call evaluation during `lost` |
| Q-FW-24 | "Persist in the first flash slot after the action" vs a synchronous A/B write | Synchronous A/B write at the next step; no new flash op in `lost`/`shutdown` |
| Q-FW-25 | `F_AC_SENSE` dwell "> 1 s": continuous or accumulated | Continuous (`CC_AC_SENSE_DWELL_MS`) |
| Q-FW-26 | A HOM veto that appears while the proof runs (PROVING) | **Ruled:** a non-passing proof (`proof_hold`, cause incomplete) |
| Q-FW-27 | G excluded at t1: when does G's fault clear | **Ruled:** at the first T_RECHECK that reads G qualified and consistent with its commanded state; logged (round 3 table) |
| Q-FW-28 | T_RECHECK "after 60 min without one" while G is calling | **Ruled:** 60 min since the last recheck (`CC_T_RECHECK_G_MS`) |
| Q-FW-29 | Config change | **Ruled:** listed fields stop and re-admit through the close procedure (cause check); no reboot (round 3 table) |
| Q-FW-30 | Daily master test cadence across reboots | **Ruled:** persisted against op_time; a boot is not a test (round 3 table) |
| Q-FW-31 | §2.3.1 attribution with `F_MASTER_SHORT` known | **Ruled:** never backfeed (round 3 table) |
| Q-FW-32 | §3.7 CHANGEOVER after a reset: the other channel's origin is the boot time | Counted from the other channel's dropout origin, which is the boot time after a reset (`changeover_origin`) |
| Q-FW-33 | `T_CHECK` (row 7 "within 1 s") has no window or ambiguity allowance | **Ruled (subject to reviewer):** 1 s with no eligible window; 2.3 s ceiling while ambiguous; no verdict → re-close as TRUST_RETURN. Round 2: the verdict window must lie inside [t0, t0 + 1 s] |
| Q-FW-34 | Finding 10: a close type with stronger prerequisites pending when the config changes | **Ruled:** a kept close type must be at least as strict as check. Round 2: BOOT is no longer kept (its BOOT_HOLD and ARM proof are universal floors), so it becomes RECHECK |
| Q-FW-35 | A15 (frost setpoint clamped at boot): what clears it | **Ruled:** any accepted configuration write |
| Q-FW-36 | Finding 12: unreadable counters → Y_CYCLES treated as spent for one 60 min window | **Ruled:** accepted |
| Q-FW-37 | Round 2 F12: the Y1 start charge cannot be written | Y1 does not start: WAITING `R_NOT_READY`, `Y1_CHARGE_FAIL` logged, retried each step. Cooling is blocked while flash writes fail |
| Q-FW-38 | Round 2 F10: §3.7 "nothing is driven before BOOT_HOLD" as a floor | Applied to every close type, heat_on_master included (master_step) |
| Q-FW-39 | Round 2 F8: AC_FAIL-stuck 10 s bound across WDO resets | The checkpointed wait is a lower bound, so on resume the most a WDO cycle can hide is charged on top of it: CKPT 200 + POLL 10 + tRST_MAX 230 ms + this boot's uptime. F_AC_SENSE is therefore raised at or before 10 s of wall time (+ one poll). This over-charges: confirm the early verdict is acceptable |
| Q-FW-40 | Round 2 F8: which fan states stop Y1 when Y1 relies on an undriven G | Any reading that is not confirmed powered (off, open, ambiguous, unknown) outside G's blanking; a published NO_AC is the AC-loss path instead |
| Q-FW-41 | Round 2 F10: dc_injected changed while `lost` | Applied at the AC return (power becomes DC_INJECTED there); nothing changes during `lost` |
| Q-FW-42 | Round 2 F4: an unreadable WD flag | NVS fault (`CC_WDF_NVS`, ARM never set this boot). A flag of a foreign schema (an update) takes the torn path: erased, and the attempt is counted |
| Q-FW-43 | Round 2 F13: the vring cadence numbers | Period 10 ms ± 2 ms; the newest mean ends ≤ 12 ms before the edge. The board's sampler must meet this (bench item) |
| Q-FW-44 | Round 2 F9: the gate flush lands but the following counters write fails | daily_last_op advances in RAM; the persisted stamp lags, so after a reset the test runs early (never late) |
| Q-FW-45 | Round 4 review #4 side effect: a status-valid dip below the NO_AC threshold with AC_FAIL clear latched a no-output fault on a *driven* channel | **Ruled:** missing evidence, not an output fault. Hold ≤ the PFB bound (1.666 s) with no latch; confirmed loss → LOST; recovery → resume; still low beyond the bound with AC_FAIL clear → F_AC_INCONS (outputs safe, installer-visible, not an output fault). Section "Q-FW-45 and Q-FW-46" below |
| Q-FW-46 | Round 4 review #8: a mask mismatch (the known short gone) during an auto-liftable proof_hold | **Ruled:** latches installer-only, consistent with Q1. Section "Q-FW-45 and Q-FW-46" below |
| Q-FW-47 | Q-FW-45 vs §2.4: below 15 V (`CC_V_AC_SENSE_LO`) the F_AC_SENSE cross-check (AC_FAIL clear, > 1 s dwell) latches inside the 1.666 s hold | **Ruled:** the F_AC_SENSE dwell is suspended during the hold; F_AC_INCONS is the only outcome; 14.5–15 VAC must not latch inside the hold. Section "Q-FW-47, Q-FW-48, Q-FW-49" |
| Q-FW-48 | Q-FW-45 vs §2.3.2 step 5: a proof in flight that sees V_AC < 16 after its blanking is p1 (counted non-pass, proof_hold) | **Ruled:** inconclusive, not counted; outputs safe; retry after 10 s above V_LL; three consecutive raise a low-line advisory. Section "Q-FW-47, Q-FW-48, Q-FW-49" |
| Q-FW-49 | Q-FW-45: there is no PFB_OK bit in the status byte | **Ruled:** PFB_OK HAL status bit plus the cross-check; disagreement is a sensing-inconsistency fault; the pin is a Gate 2b hold. Section "Q-FW-47, Q-FW-48, Q-FW-49" |
| Q-FW-50 | Q-FW-48 "above V_LL": V_LL was taken from `docs/energy-buffer.md` §7.1 on `hw/g2a-buffer` (17.82–18.13 V) | **Ruled:** V_bus above the operative V_LL band top 16.62 V plus the V_bus measurement error, one named provisional constant: `CC_V_BUS_ABOVE_LL`, now **16.85 V** (CH1 worst-case error 0.23 V, electronics, hw/g2a-parts @ fa0cec0) |
| Q-FW-51 | interface-contract §11c HU12 (hw/g2a-parts) states the PFB_OK vs cross-check disagreement limit as **> 100 ms**, with the comparison suspended at AC return until AC_OK re-qualifies; Q-FW-49 as implemented used the 1666 ms PFB bound and no return suspension | **Ruled:** HU12 governs: > 100 ms; suspended at return until AC_OK re-qualifies, bounded by the PFB bound, then resumes. Section "Q-FW-47, Q-FW-48, Q-FW-49" rows Q-FW-49/51 |
| Q-FW-52 | HU12 at 100 ms: a sag in which terminal peaks stay above the PFB threshold (8.37 V pk) but no ≥ 16 VAC peak arrives for > 0.2 s (cross-check lost, PFB_OK = 1, AC_FAIL set) is a disagreement outside a return, so it latches the installer-only F_AC_INCONS. Under Q-FW-49 the same sag needed > 1.666 s | **Ruled:** compare PFB_OK against the measured peak at the PFB threshold with a stated dead band (7.84–10.31 V pk, electronics), not 16 VAC; latch only on clear stuck-high / stuck-low for > 100 ms; a deep sag above the band with AC_FAIL set is normal low line (LOST/hold). AC_FAIL clear as "AC_OK re-qualified" accepted. Rows Q-FW-52 level / compare |
| Q-FW-56 | **Ruled (#5 7665626318):** DU8 on CH1, V_bus > 16.85 V for 100 ms; CR-1. Implemented in round 9, then **superseded by contract v0.8m CR-1** (16.90 V, LL_SHED read-back). Original: Contract v0.8l DU8: "SHED cleared by a BL_EN low pulse ≤ 20 µs after LL_OK has been high 100 ms, within 150 ms"; but §12 status byte 1 has no LL_OK (bit 7 spare) and LL_OK exists only at test point FX-LL. Firmware cannot observe LL_OK | `cc_rearm_step` takes an `ll_ok` level that is not wired. Proposal: route LL_OK to 165 byte 1 bit 7, or restate DU8 on CH1 (V_bus > `CC_V_BUS_ABOVE_LL` for 100 ms). docs/control-spec.md §10 |
| Q-FW-57 | **Ruled:** firmware behaviour accepted; CR-2 wording. Original: HU5: "Acquisition: Q_CELL closed (CHG_INH released)" vs "Valid while Q_CELL stays open with no MODE = 1". Read literally, a cross-check expires when Q_CELL closes again, which makes the 600 s expiry unreachable | Valid until MODE = 1, 600 s, a failed refresh or a reset (expiry (a)–(d)); Q_CELL closing does not expire it (`cc_holdup.c`) |
| Q-FW-58 | **Ruled:** persistent latch until installer clear + fresh pass; overdue = FAULT + hourly retry, open at 72 h. Implemented in round 9. Original: H-RS-ST: "on failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)". No recovery rule, no overdue rule | Failure latched, installer clear only; no pass within 24 h opens outputs until a pass (`cc_rsst.c`) |
| Q-FW-59 | **Ruled:** XC_BLOCKED_INH; CR-2. Original: HU13 (e) names "CHG_INH held (degraded-awake or HU11 low-line)" as blocking; a hardware shed (LL_SHED) also holds Q_CELL open | Treated as case (e), cause XC_BLOCKED_INH (`cc_holdup.c` `blocked`; test_hu13_e_shed_blocks) |