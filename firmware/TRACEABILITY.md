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
| Q-FW-11 AC_FAIL stuck | WAIT_AC: AC_FAIL still 1 after `CC_WD_AC_WAIT_MAX_MS` (10 s) in one boot → failed attempt, F_AC_SENSE (`CC_WDF_AC_SENSE`) | wdproof:test_ac_fail_stuck_10s (9 999 ms waits, 10 000 ms fails) |
| Q-FW-16 dedicated test | Blank on Y1 alone keeps the origin; the same blank with a status read failure inside it moves the origin | core:test_origin_bridges_blank_only |

### Mutation check

`firmware/test/mutation/mut.sh` (not in CI, about 1 min per mutation; run on builder.mi in
`espressif/idf:v6.1`). 25 mutations, all with the expected outcome:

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

Host test count: tables 12, sense_render 11, persist 6, lastgasp 9, wdproof 21, climate 7,
core 46, property 4 = **116 tests** in 8 executables.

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
| Q-FW-11 | AC_FAIL = 1 at proof step 1 | **Ruled:** deferred, deferrals counted; AC_FAIL still 1 after 10 s in one boot → failed attempt and F_AC_SENSE (`CC_WD_AC_WAIT_MAX_MS`) |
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
