#!/usr/bin/env bash
# Mutation checks for the control_core host tests.
#
# Each mutation removes one safety behaviour with a sed edit on a copy of
# firmware/, rebuilds the host tests and runs the suites that should catch
# it. "killed" = at least one test failed (the behaviour is covered).
# Expected outcomes are listed per mutation; any mismatch fails the script.
#
# M2 is kept as documentation (lead ruling): it removes only the REQ_HIGH
# layer of the W1/Y1 exclusion, which the other layers still enforce, so it
# is expected to SURVIVE. M2b removes every layer and must be killed.
#
# Runs where host-tests.sh runs (espressif/idf image, or cmake+ninja+cc).
# Usage: [MUT_ONLY=regex] firmware/test/mutation/mut.sh [work-dir]   (not in CI: ~1 min/mutation)
set -uo pipefail
fw="$(cd "$(dirname "$0")/../.." && pwd)"
work="${1:-$(mktemp -d)}"
mkdir -p "$work"
if ! command -v cmake >/dev/null 2>&1 && [ -n "${IDF_PATH:-}" ]; then
  # shellcheck disable=SC1091
  . "$IDF_PATH/export.sh" >/dev/null
fi
src=components/control_core/src
bad=0
ncrash=0

# run NAME EXPECT FILE SED SUITES...
run() {
  local name="$1" expect="$2" file="$3" expr="$4"
  shift 4
  # MUT_ONLY=<regex>: run a subset (development only; an archived run is always complete)
  if [ -n "${MUT_ONLY:-}" ] && ! [[ "$name" =~ $MUT_ONLY ]]; then return; fi
  rm -rf "$work/mut" "$work/build"
  mkdir -p "$work/mut"
  cp -r "$fw/components" "$fw/test" "$work/mut/"
  # Every sub-expression ("a; s#...") must change the file on its own, so a
  # stale anchor can never leave a mutation half-applied (finding 14).
  local rest="$expr" parts=() e
  while [[ "$rest" =~ ^(.+)\;\ (s#.*)$ ]]; do
    parts=("${BASH_REMATCH[2]}" "${parts[@]}")
    rest="${BASH_REMATCH[1]}"
  done
  parts=("$rest" "${parts[@]}")
  for e in "${parts[@]}"; do
    cp "$work/mut/$src/$file" "$work/prev.c"
    sed -i "$e" "$work/mut/$src/$file"
    if cmp -s "$work/prev.c" "$work/mut/$src/$file"; then
      echo "$name: SED DID NOT APPLY: $e"
      bad=1
      return
    fi
  done
  # MUT_DRY=1: check that every anchor applies, without building
  if [ -n "${MUT_DRY:-}" ]; then
    echo "$name: sed ok"
    return
  fi
  if ! { cmake -S "$work/mut/test/host" -B "$work/build" -G Ninja >/dev/null 2>&1 &&
    cmake --build "$work/build" -j "$(nproc)" >"$work/build.log" 2>&1; }; then
    echo "$name: BUILD FAILED"
    grep -m5 error "$work/build.log"
    bad=1
    return
  fi
  # Harness errors are never a survival (finding 14): every suite must exist,
  # run, and print its Unity summary. A sanitizer abort is an attributable
  # result; a bare crash is reported as "crashed" and is always a mismatch.
  local out rc fails=0 crashed=0 sanitized=0
  for s in "$@"; do
    if [ ! -x "$work/build/$s" ]; then
      echo "$name: SUITE $s MISSING"
      bad=1
      return
    fi
    # A hang is a harness result (crashed, rc 124), never a kill.
    out="$(timeout "${MUT_SUITE_TIMEOUT:-600}" "$work/build/$s" 2>&1)"
    rc=$?
    if ! grep -qE '^[0-9]+ Tests [0-9]+ Failures' <<<"$out"; then
      if grep -qE 'runtime error|ERROR: AddressSanitizer' <<<"$out"; then
        sanitized=$((sanitized + 1))
        echo "  $name: $s sanitizer abort (rc=$rc)"
        grep -m2 -E 'runtime error|ERROR: AddressSanitizer' <<<"$out" | sed "s/^/  $name: /"
      else
        crashed=$((crashed + 1))
        if [ "$rc" -eq 124 ]; then echo "  $name: $s timed out (no Unity summary)"; fi
        echo "  $name: $s crashed (rc=$rc, no Unity summary, no sanitizer report)"
      fi
    elif grep -q ':FAIL' <<<"$out"; then
      fails=$((fails + 1))
      grep -m3 ':FAIL' <<<"$out" | sed "s/^/  $name: /"
    elif [ "$rc" -ne 0 ]; then
      crashed=$((crashed + 1))
      echo "  $name: $s exited $rc with no FAIL line"
    fi
  done
  # Round 2 finding 12: an attributable failure is a Unity :FAIL or a
  # sanitizer report. A bare crash is a harness result, reported in its own
  # category and never counted as a kill.
  local got=survived
  if [ "$fails" -gt 0 ]; then
    got=killed
  elif [ "$sanitized" -gt 0 ]; then
    got=killed-sanitizer
  elif [ "$crashed" -gt 0 ]; then
    got=crashed
  fi
  ncrash=$((ncrash + crashed))
  # Round 3 F10: any bare harness crash fails the run, whatever the other
  # suites reported for this mutation.
  if [ "$crashed" -gt 0 ]; then
    echo "$name: HARNESS CRASH in $crashed suite(s)"
    bad=1
  fi
  if [ "$got" = killed-sanitizer ] && [ "$expect" = killed ]; then
    echo "$name: killed by sanitizer report (expected killed)"
    return
  fi
  if [ "$got" = "$expect" ]; then
    echo "$name: $got (expected)"
  else
    echo "$name: $got (EXPECTED $expect)"
    bad=1
  fi
}

# --- W1/Y1 never both ---
run M2_req_high_layer_off survived cc_core.c \
  's#if (c->ch\[o\].drv) {#if (0) {#; s#if (!o_ok || c->now#(void)o_ok; if (0 \&\& c->now#' \
  test_core test_property
run M2b_all_wy_layers_off killed cc_core.c \
  's#if (c->ch\[o\].drv) {#if (0) {#; s#if (!o_ok || c->now#(void)o_ok; if (0 \&\& c->now#; s#^    if (c->cfg.configured\[o\] \&\&$#    if (0 \&\& c->cfg.configured[o] \&\&#; s#if (o_end != CC_NEVER \&\& c->now < o_end + changeover(c)) {#if (0) {#' \
  test_core test_property

# --- heat_on_master veto re-check during the close ---
run M_hom_close_veto_off killed cc_core.c \
  's#if (hom_stop_veto(c) || installer_fault_other(c) || !heat_wanted(c, in)) return true;#if (0 \&\& !heat_wanted(c, in)) return true;#' \
  test_core
run M_hom_cfg_veto_off killed cc_core.c \
  's#if (c->user.control == CC_CONTROL_COMMISSIONING || c->cfg_reclose_pending) return true;##' \
  test_core
# invalid T_ctrl ignored by both the HOM stop veto and heat_wanted (each alone
# is redundant with the other, so the mutation removes both)
run M_tctrl_invalid_ignored killed cc_core.c \
  's#c->tc_valid = in->t_ctrl_valid;#c->tc_valid = true;#; s#const bool hd = in->t_ctrl_valid \&\& #const bool hd = #' \
  test_core

# --- G exclusion at t1 ---
run M_g_exclusion_off killed cc_core.c \
  's#if (o.terms == (1u << CC_G)) {#if (0) {#' \
  test_core
run M_stage2_exclusion_hides_power killed cc_tables.c \
  's#if (in->configured\[c\] \&\& !in->in_k\[c\]) cand#if (in->configured[c] \&\& !in->in_k[c] \&\& !in->excluded[c]) cand#' \
  test_tables

# --- daily master test / T_RECHECK ---
run M_daily_test_off killed cc_core.c \
  's#if (!g_busy \&\& cc_core_op_time(c) - c->daily_last_op >= CC_OP_DAY_MS \&\&#if (0 \&\&#' \
  test_core
run M_daily_not_persisted killed cc_core.c \
  's#^    counters_persist(c); /\* Q-FW-30 \*/$##' \
  test_core
run M_daily_test_during_call killed cc_core.c \
  's#  if (calling(w) || calling(y) || w->drv || y->drv) return;#  (void)w; (void)y;#' \
  test_core
run M_master_short_qual_off killed cc_core.c \
  's#^  if (c->gate.master_short)$#  if (0)#' \
  test_core
run M_recheck_off killed cc_core.c \
  's#if ((ext || c->g_excl_fault) \&\& c->now - c->recheck_last >= CC_T_RECHECK_MS \&\&#if (0 \&\&#' \
  test_core
run M_recheck_ignores_g_call killed cc_core.c \
  's#(!g_busy || c->now - c->recheck_last >= CC_T_RECHECK_G_MS)#(1)#' \
  test_core

# --- G exclusion clear at T_RECHECK (Q-FW-27) ---
run M_g_excl_clear_ignores_consistency killed cc_core.c \
  's#if (cc_ts_powered(g->raw) != g->drv) return false;##' \
  test_core
run M_g_excl_never_cleared killed cc_core.c \
  's#if (c->g_excl_fault) (void)g_excl_try_clear(c);#if (0) (void)g_excl_try_clear(c);#' \
  test_core

# --- known master short is never backfeed (Q-FW-31) ---
run M_master_short_attribution_off killed cc_tables.c \
  's#^  if (in->master_short) {$#  if (0) {#' \
  test_tables test_core

# --- origin bridging only across the blanking window (Q-FW-16) ---
run M_bridge_any_unqualified killed cc_core.c \
  's#gap = in_blank(c, i) \&\& (c->qualified || q == CC_SQ_BLANK);#gap = in_blank(c, i);#' \
  test_core

# --- configuration change (Q-FW-29) ---
run M_cfg_reclose_off killed cc_core.c \
  's#^  c->cfg_reclose_pending = true;$##' \
  test_core
run M_cfg_timer_change_no_stop killed cc_core.c \
  's#^    changed |= 16;$#    changed |= 0;#' \
  test_core

# --- watchdog proof: late flag commit (Q-FW-20) ---
run M_flag_late_after_write_off killed cc_wdproof.c \
  's#if (w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS) return flag_late(w, hal, true);##' \
  test_wdproof
run M_flag_late_boot_off killed cc_wdproof.c \
  's#if (st.wdt_rst \&\& prev.late) {#if (0) {#' \
  test_wdproof
# flag commit validated on read (Q-FW-20 race)
run M_flag_tcommit_unchecked killed cc_wdproof.c \
  's#cur.t_commit_ms > CC_WD_FLAG_COMMIT_MAX_MS || f.attempt#f.attempt#' \
  test_wdproof
run M_flag_attempt_unchecked killed cc_wdproof.c \
  's# || f.attempt != cur.attempts ||# ||#' \
  test_wdproof
# AC_FAIL stuck: bounded wait (Q-FW-11)
run M_ac_wait_unbounded killed cc_wdproof.c \
  's#if (waited >= CC_WD_AC_WAIT_MAX_MS) return ac_sense_latch#if (0) return ac_sense_latch#; s#if (base >= CC_WD_AC_WAIT_MAX_MS) return ac_sense_latch#if (0) return ac_sense_latch#' \
  test_wdproof

# --- legacy safety regressions still cited in TRACEABILITY (finding 14) ---
# Y1 min-off origin frozen while AC is lost and not moved to the AC return
# (min-off counted from before the loss)
run M_origin_frozen_at_loss killed cc_core.c \
  's#^    if (!c->cfg.configured\[i\]) {$#    if (c->ac_loss) continue;\n    if (!c->cfg.configured[i]) {#; s#if (c->ch\[i\].origin < c->ac_clear_since) c->ch\[i\].origin = c->ac_clear_since;##' \
  test_core test_review
# a non-passing proof does not set proof_hold
run M_no_proof_hold_on_nonpass killed cc_core.c \
  '/^static void proof_nonpass/,/gate_dirty/ s#c->gate.proof_hold = 1;#c->gate.proof_hold = 0;#' \
  test_core test_property
# W1/G ride-through reverted: every REQ dropped while lost
run M_ride_through_reverted killed cc_core.c \
  '/^void cc_core_step/,$ s#^  if (c->power == CC_POWER_SHUTDOWN) {$#  if (c->power == CC_POWER_SHUTDOWN || c->power == CC_POWER_LOST) {#' \
  test_core

# --- review findings 1-13 (each removes the fix) ---
# Two layers reject an unconfirmed attempt: confirmed = 0 and its proof_seq
# (0, never issued: proof_seq starts at 1). Each alone is redundant.
run M_f1_confirm_layer_off survived cc_wdproof.c \
  's#if (!cur.confirmed || cur.late ||#if (cur.late ||#' \
  test_wdproof
run M_f1_confirm_unchecked killed cc_wdproof.c \
  's#if (!cur.confirmed || cur.late ||#if (cur.late ||#; s#cur.proof_seq != f.proof_seq) {#0) {#' \
  test_wdproof
run M_f2_stale_frame_ok killed cc_core.c \
  's#if (f->t_end > now || now - f->t_end > CC_CLASS_MAX_AGE_MS) return false;#(void)now;#; s#if (c->last_window_t_start != CC_NEVER \&\& f->t_start <= c->last_window_t_start) return false;##' \
  test_review test_core
run M_f3_readback_ungated killed cc_core.c \
  's#^      if (any_high) {$#      if (0) {#' \
  test_review test_review2
run M_f4_io_is_absent killed cc_persist.c \
  's#if (n < 0) return RC_IO;#if (n < 0) return RC_ABSENT;#' \
  test_review test_persist test_wdproof
run M_f5_y1_no_gap_gate killed cc_core.c \
  's#if (ch == CC_Y1 \&\& (!in->status_ok || in->st.gap)) {#if (0) {#' \
  test_review test_core
run M_f6_hom_open_ok killed cc_core.c \
  's#!(y->raw_valid \&\& y->raw == CC_TS_OFF)) return true;#!(y->raw_valid \&\& (y->raw == CC_TS_OFF || y->raw == CC_TS_OPEN))) return true;#' \
  test_review
# Two layers reset the lift probe count on a qualification break: the
# per-step reset and the qual_since check at each probe. Each alone is redundant.
run M_f7_lift_qual_break_layer_off survived cc_core.c \
  's#if (!c->qualified \&\& !c->ph_probing) c->ph_probe_passes = 0;##' \
  test_review
run M_f7_lift_qual_break_kept killed cc_core.c \
  's#if (!c->qualified \&\& !c->ph_probing) c->ph_probe_passes = 0;##; s# || (c->ph_probe_passes > 0 \&\& c->qual_since != c->ph_qual_since)##' \
  test_review
run M_f7_lift_one_probe killed cc_core.c \
  's#if (c->ph_probe_passes >= 2) {#if (c->ph_probe_passes >= 1) {#' \
  test_review test_core
run M_f7_mask_changed_autolifts killed cc_core.c \
  '/never auto-lifts, even if the old mask/,/gate_dirty/ s#c->gate.ph_installer_only = 1;#c->gate.ph_installer_only = 0;#' \
  test_review
run M_f8_external_fan_loss_ignored killed cc_core.c \
  's#if (!confirmed \&\& !loss_or_hold \&\& !real_blank(c, CC_G) \&\& !(c->have_frame \&\& in_blank(c, CC_G)))#if (0 \&\& real_blank(c, CC_G) \&\& confirmed \&\& loss_or_hold)#' \
  test_review test_review2 test_review3

# --- review round 2 (each removes one round-2 fix) ---
run M_r2_f2_late_kick_no_all_off killed cc_core.c \
  's#if (!was_late \&\& c->kick.late \&\& !c->wd_off) {#if (0 \&\& !was_late \&\& c->kick.late \&\& !c->wd_off) {#' \
  test_review2
run M_r2_f2_window_len_unchecked killed cc_core.c \
  's#if (len + CC_WIN_LEN_TOL_MS < w || len > w + CC_WIN_LEN_TOL_MS) return false;#(void)len; (void)w;#' \
  test_review2
run M_r2_f2_end_not_advancing_ok killed cc_core.c \
  's#if (c->last_window_t_end != CC_NEVER \&\& f->t_end <= c->last_window_t_end) return false;##' \
  test_review2
run M_r2_f2_power_before_frame killed cc_core.c \
  's#^  frame_install(c, in); /\* round 2 F2.*$##; s#^  power_step(c, in);$#  power_step(c, in);\n  frame_install(c, in);#' \
  test_review2
run M_r2_f3_req_m_not_cut killed cc_core.c \
  's#now - c->cl_t0 + CC_TICK10_MS > t_proof(c)) {#0) {#' \
  test_review2 test_review3
run M_r2_f3_no_ac_after_blank_ignored killed cc_core.c \
  's#if (c->now - c->cl_t0 >= t_blank(c) \&\& in->v_ac < CC_V_AC_NO_AC) {#if (0) {#' \
  test_review2
run M_r2_f3_edge_status_unchecked killed cc_core.c \
  's#if (!c->hal->read_status || !c->hal->read_status(c->hal->ctx, \&st)) edge_ok = false;#st.arm = true;#; s#if (!st->arm || st->ac_fail || !st->pfb_ok || st->lockout_both || st->hold_trip) return false;#(void)st;#' \
  test_review2 test_review3
# Two layers stop a heat_on_master edge after demand is withdrawn: the
# close veto in master_step and the phase-2 re-check at the edge. Each
# alone is redundant on the same step's input.
run M_r2_f3_edge_hom_veto_layer_off survived cc_core.c \
  's#if (c->ctype == CC_CT_HEAT_ON_MASTER \&\& (hom_phase_veto(c, in) || !heat_wanted(c, in))) edge_ok = false;##' \
  test_review2
run M_r2_f3_hom_veto_both_off killed cc_core.c \
  's#if (c->ctype == CC_CT_HEAT_ON_MASTER \&\& (hom_phase_veto(c, in) || !heat_wanted(c, in))) edge_ok = false;##; s#if (hom_stop_veto(c) || installer_fault_other(c) || !heat_wanted(c, in)) return true;#if (0 \&\& !heat_wanted(c, in)) return true;#' \
  test_review2
run M_r2_f3_missing_read_pin_reads_low killed cc_core.c \
  's#if (!c->hal->read_pin) return true;#if (!c->hal->read_pin) return false;#; /^static bool rb_all_ok/,/^}/ s#^  if (!c->hal->read_pin) return false;$#  if (0) return false;#; s#(!c->hal->read_pin || pin_rd(c, p) != level)#(c->hal->read_pin \&\& pin_rd(c, p) != level)#' \
  test_review2
run M_r2_f4_flag_io_is_absent killed cc_wdproof.c \
  's#^  if (pr == CC_PR_IO) {$#  if (0) {#' \
  test_wdproof
run M_r2_f4_att_range_unchecked killed cc_wdproof.c \
  's#if (a->attempts > CC_WD_MAX_ATTEMPTS || a->late > CC_WD_LATE_MAX || a->confirmed > 1 || a->ac_waiting > 1 ||#if (0 ||#' \
  test_wdproof
run M_r2_f5_proving_bridges_any killed cc_core.c \
  's#gap = q == CC_SQ_BLANK \&\& in_blank(c, i) \&\& o != CC_OUT_NO_AC;#gap = in_blank(c, i);#' \
  test_review2
run M_r2_f5_no_ac_bridged killed cc_core.c \
  's#gap = q == CC_SQ_BLANK \&\& in_blank(c, i) \&\& o != CC_OUT_NO_AC;#gap = q == CC_SQ_BLANK \&\& in_blank(c, i);#' \
  test_review2
run M_r2_f7_lift_not_durable killed cc_core.c \
  's#^        c->gate.proof_hold = 1;$#        (void)0;#' \
  test_review2
run M_r2_f9_daily_late_window_ok killed cc_core.c \
  's#c->frame.t_end <= c->chk_t0 + CC_DAILY_TEST_MS) {#1) {#' \
  test_review2
run M_r2_f9_daily_done_without_durable killed cc_core.c \
  's#if (verdict != 0 \&\& durable) {#if (verdict != 0) { (void)durable;#' \
  test_review2
run M_r2_f10_boot_hold_floor_off killed cc_core.c \
  '/^static void master_step/,/^}/ s#^  if (c->now - c->boot_ms < CC_BOOT_HOLD_MS) {$#  if (0) {#' \
  test_review2
# Round 9: equivalent since 50 Hz is rejected. Installing a staged
# configuration before the window is accepted matters only when mains_hz
# changes (frame_acceptable reads no other configuration field); mains_hz
# can no longer change (cc_core_set_cfg refuses anything but 60), so the
# order has no observable effect. Kept as an expected survivor so a future
# frequency option brings the kill back.
run M_r2_f10_stage_after_window survived cc_core.c \
  '/^void cc_core_step/,$ s#^  (void)cfg_stage_install(c);$##; s#^  c->win_new = frame_acceptable(c, in, c->now);$#  c->win_new = frame_acceptable(c, in, c->now);\n  (void)cfg_stage_install(c);#; s#^  if (cfg_stage_install(c)) {$#  if (0) {#' \
  test_review2
run M_r2_f10_dc_from_low_ignored killed cc_core.c \
  's#(c->power == CC_POWER_OK || c->power == CC_POWER_LOW || c->power == CC_POWER_DC_INJECTED)#(c->power == CC_POWER_OK || c->power == CC_POWER_DC_INJECTED)#' \
  test_review2
run M_r2_f10_dc_at_return_ignored killed cc_core.c \
  's#c->power = c->cfg.dc_injected ? CC_POWER_DC_INJECTED /\* round 2 F10: changed during the loss \*/#c->power = 0 ? CC_POWER_DC_INJECTED#' \
  test_review2
run M_r2_f12_charge_failure_ignored killed cc_core.c \
  's#^        if (!counters_persist(c)) {$#        if (!counters_persist(c) \&\& 0) {#' \
  test_review2
run M_r2_f13_phase_unchecked killed cc_lastgasp.c \
  's#t <= edge - j \* CC_VRING_PERIOD_MS \&\&$#t <= edge + 0 * j \&\&#; s#^              t >= edge - (j + 1) \* CC_VRING_PERIOD_MS;$#              1;#' \
  test_review2 test_review3
run M_r2_f13_spacing_unchecked killed cc_lastgasp.c \
  's#ok = gap >= CC_VRING_PERIOD_MS - CC_VRING_TOL_MS \&\& gap <= CC_VRING_PERIOD_MS + CC_VRING_TOL_MS;#ok = gap >= 0;#' \
  test_review2 test_review3
run M_f9_check_unbounded killed cc_core.c \
  's#if (c->now - c->chk_t0 >= lim) check_no_verdict(c);#if (0 \&\& c->now - c->chk_t0 >= lim) check_no_verdict(c);#' \
  test_review
run M_f10_cfg_not_staged killed cc_core.c \
  's#if (cfg_busy(c) || c->cfg_next_valid) {#if (c->cfg_next_valid) {#' \
  test_review
run M_f11_frost_runtime_unchecked killed cc_core.c \
  's#if (cc_frost_validate_c10(CC_ROLE_INSTALLER, nf.frost_sp) != CC_SET_OK) {#if (0) {#' \
  test_review
run M_f12_counters_unbounded killed cc_core.c \
  's#if (rc == CC_PR_OK \&\& cc_counters_valid(\&cr)) {#if (rc == CC_PR_OK) {#' \
  test_review
# Round 2 F12 moved the Y1 persist before the edge; reverting it to "not
# persisted" means the start is charged in RAM only (the write is skipped).
run M_f12_y1_starts_not_persisted killed cc_core.c \
  's#^        if (!counters_persist(c)) {$#        if (0) {#' \
  test_review test_review2
run M_f13_v0_at_commit killed cc_core.c \
  's#edge_ok ? in->acf_edge_ms : CC_NEVER#edge_ok ? c->now : c->now#' \
  test_review test_lastgasp

# --- review round 3 (each removes one round-3 fix) ---
# F1: the kick's status read and REQ read-back taken from the cached step
run M_r3_f1_kick_cached killed cc_core.c \
  's#kick_ok = st_ok \&\& rb_all_ok(c) \&\& no_ierr;#kick_ok = true; (void)st_ok; (void)no_ierr;#' \
  test_review3
# F2: only ARM/AC_FAIL re-checked at the edge (no close gates or prerequisites)
run M_r3_f2_edge_gates_partial killed cc_core.c \
  's#if (!close_gates_ok(c, in, \&st)) edge_ok = false;#(void)close_gates_ok; if (!st.arm || st.ac_fail) edge_ok = false;#' \
  test_review3
# F2: an E5/E6 fault or LOCKOUT_BOTH during the probe/proof does not end it
run M_r3_f2_step2_gate_not_held killed cc_core.c \
  's#if (e5e6(c) || lock) {#if (0) { (void)lock;#' \
  test_review3
# F2: the REQ_M cut made on the first tick past T_PROOF (off-grid overrun)
run M_r3_f2_cut_past_deadline killed cc_core.c \
  's#now - c->cl_t0 + CC_TICK10_MS > t_proof(c)) {#now - c->cl_t0 >= t_proof(c)) {#' \
  test_review3
# F2: a probe window taken below NO_AC used as evidence
run M_r3_f2_probe_no_ac_used killed cc_core.c \
  's#^  if (!in->status_ok || in->v_ac < CC_V_AC_NO_AC) return;$##' \
  test_review3
# F2: a read-back loss during the proof does not end it
run M_r3_f2_proof_readback_ignored killed cc_core.c \
  '/^static void proof_step/,/^}/ s#^  if (!c->readback_ok) {$#  if (0) {#' \
  test_review3
# F3: the R4 reservation rewrite (mask_changed flag) not made
run M_r3_f3_flag_not_written killed cc_core.c \
  's#^      if (c->resv_held) {$#      if (0) {#' \
  test_review3
# F3: a flagged reservation read at boot as interrupted
run M_r3_f3_flag_ignored_at_boot killed cc_core.c \
  's#if ((r == CC_PR_OK \&\& (rv.flags \& CC_RESV_F_MASK_CHANGED)) || (r == CC_PR_OK \&\& torn)) {#if ((0) || (r == CC_PR_OK \&\& torn)) {#' \
  test_review3
# F3: a torn rewrite next to a valid copy read as interrupted
run M_r3_f3_torn_ignored_at_boot killed cc_core.c \
  's#|| (r == CC_PR_OK \&\& torn)) {#|| (0 \&\& torn)) {#' \
  test_review3
# F3: the reservation erased although the installer latch did not land
run M_r3_f3_orphan_erased killed cc_core.c \
  's#c->resv_held = false; /\* not withdrawn: kept as durable evidence \*/#(void)0;#' \
  test_review3
# F4: the resumed AC wait not charged for the boot's own elapsed time
run M_r3_f4_boot_time_uncharged killed cc_wdproof.c \
  's#const cc_ms_t hidden = tail + CC_WD_TRST_MAX_MS + hal->now_ms(hal->ctx);#const cc_ms_t hidden = tail + CC_WD_TRST_MAX_MS;#' \
  test_review3
# F5: the undriven fan keeps Y1 authority when sense is unqualified or blank (round 2 form)
run M_r3_f5_fan_authority_unqualified killed cc_core.c \
  's#const bool confirmed = c->qualified \&\& c->have_frame \&\& in->status_ok \&\& cc_powered(c, CC_G);#const bool confirmed = !c->qualified || in_blank(c, CC_G) || cc_powered(c, CC_G);#' \
  test_review3
# F5: no frame taken as a switching blank (frame presence, not time)
run M_r3_f5_no_frame_is_blank killed cc_core.c \
  's#if (!confirmed \&\& !loss_or_hold \&\& !real_blank(c, CC_G) \&\& !(c->have_frame \&\& in_blank(c, CC_G)))#if (!confirmed \&\& !loss_confirmed \&\& !in_blank(c, CC_G) \&\& (1 || real_blank(c, CC_G)))#' \
  test_review3
# F6: a window delivered after the check bound taken as a verdict
run M_r3_f6_late_delivery_verdict killed cc_core.c \
  's# || c->now > c->chk_t0 + lim) {#) {#' \
  test_review3
# F7: a staged configuration stranded by the AC loss that ended the proof
run M_r3_f7_staged_cfg_stranded killed cc_core.c \
  '/^static void cfg_reclose_step/,/^}/ s#^  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN) return;$#  c->cfg_reclose_pending = false;#; s#if (!c->cfg_next_valid || cfg_busy(c)) return false;#if (!c->cfg_next_valid || cfg_busy(c) || !c->cfg_reclose_pending) return false;#; s#^  if (cfg_stage_install(c)) {$#  if (0) {#' \
  test_review3
# F7: the configuration stop taken at set_cfg in `lost`
run M_r3_f7_cfg_stop_in_lost_at_set killed cc_core.c \
  's#if (c->power != CC_POWER_LOST \&\& c->power != CC_POWER_SHUTDOWN) drop_all_calls(c, CC_R_NOT_READY);#drop_all_calls(c, CC_R_NOT_READY);#' \
  test_review3
# F7: the configuration stop taken by protect_step in `lost`
run M_r3_f7_cfg_stop_in_lost_protect killed cc_core.c \
  's#c->cfg_reclose_pending) \&\& c->power != CC_POWER_LOST) {#c->cfg_reclose_pending)) {#' \
  test_review3
# F8: the Y1 edge made in the same step as the charge (no fresh window)
run M_r3_f8_edge_with_charge killed cc_core.c \
  '/the edge decision runs at the next step/,/return;/ s#^        return;$#        (void)0;#; s#if (!c->win_new || c->frame.t_start < c->y1_charge_at || c->frame.t_start < c->io_end) {#if (0) {#' \
  test_review3
# F9: V0 from slot 5 only (not conservative at every phase)
run M_r3_f9_v0_slot5_only killed cc_lastgasp.c \
  's#if (v0) \*v0 = a > b ? a : b;#(void)a; if (v0) *v0 = b;#' \
  test_review3

# ---- Round 4 (lead rulings on the round-3 questions, #5 7639000123) ----
# Q1: the masked-proof flag is not written, or not honoured at boot
run M_r4_q1_masked_flag_not_set killed cc_core.c \
  's#^    if (!k_empty(c)) rv.flags |= CC_RESV_F_MASKED; /\* round 4 Q1 \*/$#    (void)0;#' \
  test_review3
run M_r4_q1_masked_ignored_at_boot killed cc_core.c \
  's#^    if (at_boot \&\& masked) c->gate.ph_installer_only = 1;$#    if (0 \&\& at_boot \&\& masked) c->gate.ph_installer_only = 1;#' \
  test_review3
# Q2: heat_on_master opened by a stop veto in lost; or an unsafe veto ignored in lost
run M_r4_q2_hom_lost_no_defer killed cc_core.c \
  's#^      const bool veto = (power_lost || c->ac_hold) ? hom_unsafe_veto(c, in) : hom_veto(c, true);$#      const bool veto = (0 \&\& (power_lost || c->ac_hold) \&\& hom_unsafe_veto(c, in)) || hom_veto(c, true);#' \
  test_review3
run M_r4_q2_hom_lost_unsafe_ignored killed cc_core.c \
  's#^      const bool veto = (power_lost || c->ac_hold) ? hom_unsafe_veto(c, in) : hom_veto(c, true);$#      const bool veto = (power_lost || c->ac_hold) ? (0 \&\& hom_unsafe_veto(c, in)) : hom_veto(c, true);#' \
  test_review3
# Q3: V0 = min(slot 4, slot 5) (the lower value; not an upper bound of the start OCV)
run M_r4_q3_v0_min killed cc_lastgasp.c \
  's#if (v0) \*v0 = a > b ? a : b;#if (v0) *v0 = a < b ? a : b;#' \
  test_review3

# ---- Review round 4 (#5 7639938173) ----
# #2: the terminal AC_SENSE record written before the outcome is returned
run M_r4_f2_term_write_first killed cc_wdproof.c \
  's#^  w->term_pending = true;$#  w->term_pending = true; { cc_wd_att_t t; memset(\&t, 0, sizeof(t)); t.attempts = w->attempts; (void)store_att(hal, \&t); }#' \
  test_review3
# #2: the terminal write started even when it can straddle the next WDO
run M_r4_f2_service_no_fit killed cc_wdproof.c \
  's#now + CC_WD_FLASH_OP_MAX_MS > need) return false;#(0 \&\& now + CC_WD_FLASH_OP_MAX_MS > need)) return false;#' \
  test_review3
# #2: a resume that cannot persist its checkpoint keeps tearing it forever
run M_r4_f2_resume_no_progress killed cc_wdproof.c \
  's#^  if (base > 0 \&\& w->t_wait_ac + CC_WD_FLASH_OP_MAX_MS > CC_WD_TWDU_MIN_MS)#  if (0 \&\& base > 0 \&\& w->t_wait_ac + CC_WD_FLASH_OP_MAX_MS > CC_WD_TWDU_MIN_MS)#' \
  test_review3

# #1: the REQ_M edge does not re-check the Y1 admission gate
run M_r4_f1_edge_no_admission killed cc_core.c \
  's#^  if (admission_remaining(c) > 0) edge_ok = false;$#  if (0 \&\& admission_remaining(c) > 0) edge_ok = false;#' \
  test_review3

# #7: V_MAX50 ignores sample validity; no live sample does not stop HA; or admits it
run M_r4_f7_max50_ignores_valid killed cc_lastgasp.c \
  's#^    if (!cc_vring_get(r, k, \&v) || !isfinite(v)) continue;$#    (void)cc_vring_get(r, k, \&v); if (0) continue;#' \
  test_lastgasp
run M_r4_f7_no_live_not_stop killed cc_lastgasp.c \
  's#const bool below_stop = !live || in->v_max50 < lg->p.v_stop;#const bool below_stop = (0 \&\& !live) || in->v_max50 < lg->p.v_stop;#' \
  test_lastgasp
run M_r4_f7_no_live_admits_ha killed cc_lastgasp.c \
  's#lg->ha_admitted = in->ha_session_open \&\& live \&\&#lg->ha_admitted = in->ha_session_open \&\& (live || 1) \&\&#' \
  test_lastgasp

# #3: lost: an untrusted window (NO_AC, missing, stale, reference fault) counts as unsafe evidence
run M_r4_f3_untrusted_window_vetoes killed cc_core.c \
  's#^  if (!trusted) return false;$#  (void)trusted;#' \
  test_review3
# #3: lost: calls are re-evaluated during the ride-through (a demand change ends W1/G/M)
run M_r4_f3_demand_change_in_lost killed cc_core.c \
  's#^    if (c->power == CC_POWER_LOST || c->ac_hold) {$#    if (c->ac_hold) {#' \
  test_review3
# #3: lost: invalid T_ctrl stops a direct W1 during the ride-through
run M_r4_f3_no_temp_in_lost killed cc_core.c \
  's#if (calling(w) \&\& w->drv \&\& c->power != CC_POWER_LOST \&\&#if (calling(w) \&\& w->drv \&\&#' \
  test_review3
# #3: lost: a trustworthy window showing Y1 powered is not taken as unsafe evidence
run M_r4_f3_trusted_y1_ignored killed cc_core.c \
  's#if (i == CC_Y1 \&\& cc_ts_powered(h->raw)) return true;#if (0 \&\& i == CC_Y1) return true;#' \
  test_review3

# Q-FW-45: an unconfirmed no-AC reading (V_AC < 16, AC_FAIL clear) holds for at most the PFB bound
run M_q45_fan_rules_ignore_hold killed cc_core.c \
  's#const bool loss_or_hold = loss_confirmed || c->ac_hold;#const bool loss_or_hold = loss_confirmed;#' \
  test_review3
run M_q45_p5_ignores_hold killed cc_core.c \
  's#c->qualified \&\& !c->ac_loss \&\& !c->ac_hold \&\& !in_blank(c, i)) {#c->qualified \&\& !c->ac_loss \&\& !in_blank(c, i)) {#' \
  test_review3
run M_q45_never_latch killed cc_core.c \
  's#c->now - c->ac_unconf_since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS) {#c->now - c->ac_unconf_since + CC_CTRL_STEP_MS > 100 * CC_AC_UNCONF_MAX_MS) {#' \
  test_review3
run M_q45_latch_inside_bound killed cc_core.c \
  's#c->now - c->ac_unconf_since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS) {#c->now - c->ac_unconf_since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS - 100) {#' \
  test_review3
# round 5 bound ruling: the hold never exceeds 1.666 s (the round-5 code latched at the first step past it)
run M_r5_hold_over_bound killed cc_core.c \
  's#c->now - c->ac_unconf_since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS) {#c->now - c->ac_unconf_since > CC_AC_UNCONF_MAX_MS) {#' \
  test_review3
run M_q45_latch_not_safe killed cc_core.c \
  's#c->f_ac_sense || c->f_hold_timer || c->f_ac_incons;$#c->f_ac_sense || c->f_hold_timer;#' \
  test_review3
run M_q45_status_fail_restarts killed cc_core.c \
  's#^  } else if (in->status_ok) {$#  } else if (!in->status_ok) { c->ac_unconf_since = CC_NEVER; } else {#' \
  test_review3
run M_q45_recovery_keeps_timer killed cc_core.c \
  's#^      c->ac_unconf_since = CC_NEVER;$#      (void)0;#' \
  test_review3
run M_q45_installer_clear_keeps killed cc_core.c \
  's#^  c->f_ac_incons = false; /\* Q-FW-45#  c->f_ac_incons = c->f_ac_incons; /* Q-FW-45#' \
  test_review3
# Q-FW-46: a mask mismatch during proof_hold latches installer-only (durably)
run M_q46_mismatch_no_latch killed cc_core.c \
  '/Q-FW-46 (lead ruling)/,/logev(c, CC_LOG_FAULT, 13, -1);/ s#^    c->gate.ph_installer_only = 1;$#    (void)0;#' \
  test_review3
run M_q46_latch_not_durable killed cc_core.c \
  '/Q-FW-46 (lead ruling)/,/logev(c, CC_LOG_FAULT, 13, -1);/ s#^    (void)gate_flush(c);.*$#    c->gate_dirty = false; /* RAM only */#' \
  test_review3
# Q-FW-47: the F_AC_SENSE dwell is suspended while the Q-FW-45 hold runs
run M_q47_sense_not_suspended killed cc_core.c \
  's#(!unconf \&\& !st->ac_fail \&\& in->v_ac < CC_V_AC_SENSE_LO)#(!st->ac_fail \&\& in->v_ac < CC_V_AC_SENSE_LO)#' \
  test_review3
# Q-FW-48: a NO_AC proof is inconclusive, not failed
run M_q48_inconclusive_is_failure killed cc_core.c \
  's#^    proof_inconclusive(c);$#    proof_nonpass(c, CC_CAUSE_ABORT); (void)proof_inconclusive;#' \
  test_review2 test_review3
run M_q48_attempt_counted killed cc_core.c \
  '/^static void proof_inconclusive/,/^}/ s#^    if (c->proof_attempt > 0) c->proof_attempt--;$#    (void)0;#' \
  test_review3
run M_q48_resv_not_erased killed cc_core.c \
  '/^static void proof_inconclusive/,/^}/ s#core_rec_erase(c, CC_KEY_PROOF_RESV) == CC_PR_OK#CC_PR_OK == CC_PR_OK#' \
  test_review3
run M_q48_no_ll_wait killed cc_core.c \
  '/^static void proof_inconclusive/,/^}/ s#^  c->ll_wait = true;$#  (void)0;#' \
  test_review2 test_review3
run M_q48_no_retry_gate killed cc_core.c \
  's#^  if (c->ll_wait) {$#  if (0) {#; s#^  if (c->ll_wait) return false; /\* Q-FW-48 \*/$#  (void)0;#' \
  test_review3
run M_q48_retry_immediate killed cc_core.c \
  's#c->now - c->ll_ok_since >= CC_LL_RETRY_MS#c->now - c->ll_ok_since >= 0#' \
  test_review3
run M_q48_retry_ignores_vll killed cc_core.c \
  's#if (in->v_bus > CC_V_BUS_ABOVE_LL \&\& !c->ac_loss#if (!c->ac_loss#' \
  test_review3
# Q-FW-50: "above V_LL" includes the V_bus measurement error above the band top
run M_q50_no_meas_error killed ../include/cc/cc_types.h \
  's#^\#define CC_V_BUS_ABOVE_LL 16.85f #\#define CC_V_BUS_ABOVE_LL 16.62f #' \
  test_review3
run M_q48_no_advisory killed cc_core.c \
  's#c->inconcl_run >= CC_INCONCL_ADVISORY_N \&\&#c->inconcl_run >= 100 * CC_INCONCL_ADVISORY_N \&\&#' \
  test_review3
run M_q48_advisory_early killed cc_core.c \
  's#c->inconcl_run >= CC_INCONCL_ADVISORY_N \&\&#c->inconcl_run >= CC_INCONCL_ADVISORY_N - 1 \&\&#' \
  test_review3
run M_q48_nonpass_keeps_run killed cc_core.c \
  's#^  c->inconcl_run = 0; /\* Q-FW-48: a conclusive outcome#  (void)0; /* Q-FW-48: a conclusive outcome#' \
  test_review3
run M_q48_pass_keeps_advisory killed cc_core.c \
  's#^    c->adv_low_line = false;$#    (void)0;#' \
  test_review3
# Q-FW-49: PFB_OK is a loss source; disagreement with the cross-check is F_AC_INCONS
run M_q49_pfb_not_loss killed cc_core.c \
  's#const bool pfb_lost = in->status_ok \&\& !st->pfb_ok;#const bool pfb_lost = false;#' \
  test_review3
# (M_q49_hold_timer_acf_only retired in round 10 #4: the F_HOLD_TIMER bound no
# longer reads MODE terms; it charges all time since the cold power-up)
# Q-FW-51 (HU12): > 100 ms disagreement; suspended at return until AC_OK, bounded
run M_q51_limit_1666 killed ../include/cc/cc_types.h \
  's#^\#define CC_PFB_XCHECK_MAX_MS 100#\#define CC_PFB_XCHECK_MAX_MS CC_AC_UNCONF_MAX_MS#' \
  test_review3
run M_q52_band_hi_collapsed killed ../include/cc/cc_types.h \
  's#^\#define CC_PFB_BAND_HI_VPK 10.31f#\#define CC_PFB_BAND_HI_VPK 7.84f#' \
  test_review3 test_sense_render
run M_q52_band_lo_collapsed killed ../include/cc/cc_types.h \
  's#^\#define CC_PFB_BAND_LO_VPK 7.84f#\#define CC_PFB_BAND_LO_VPK 10.31f#' \
  test_review3 test_sense_render

# Round 6 (#5, #6; HU12, contract §11c @ 6fe96ee): the PFB_OK monitor (cc_pfb.c)
run M_r6_pfb_above_window_short killed ../include/cc/cc_pfb.h \
  's#^\#define CC_PFB_ABOVE_RUN_MS 55 #\#define CC_PFB_ABOVE_RUN_MS 30 #' \
  test_sense_render
run M_r6_pfb_below_window_short killed ../include/cc/cc_pfb.h \
  's#^\#define CC_PFB_BELOW_RUN_MS 63 #\#define CC_PFB_BELOW_RUN_MS 30 #' \
  test_sense_render test_review3
run M_r6_pfb_inband_no_reset killed cc_pfb.c \
  '/^    default:$/,/break;/ s#^      runs_reset(p);$#      (void)0;#' \
  test_sense_render
run M_r6_pfb_peak_ok_ignored killed cc_pfb.c \
  's#if (!h->vac_ok || !isfinite(h->vac_pk)) {#if (!isfinite(h->vac_pk)) {#' \
  test_sense_render
run M_r6_pfb_gap_no_reset killed cc_pfb.c \
  's#if (h->t_end - p->last_half > cc_pfb_gap_max_ms(hz)) runs_reset(p);#(void)0;#' \
  test_sense_render
run M_r6_pfb_out_of_order_kept killed cc_pfb.c \
  's#^      runs_reset(p); /\* out of order#      (void)0; /* out of order#' \
  test_sense_render
run M_r6_pfb_never_stale killed cc_pfb.c \
  's#|| now - p->last_half > cc_pfb_stale_ms(hz))#|| ((void)hz, 0))#' \
  test_sense_render test_review3
run M_r6_pfb_missed_poll_kept killed cc_pfb.c \
  's#if (missed || !st_ok) p->dis_since = CC_NEVER;#if ((void)missed, !st_ok) p->dis_since = CC_NEVER;#' \
  test_sense_render
run M_r6_pfb_status_fail_kept killed cc_pfb.c \
  's#if (missed || !st_ok) p->dis_since = CC_NEVER;#if (missed) p->dis_since = CC_NEVER;#' \
  test_sense_render test_review3
run M_r6_pfb_agree_no_reset killed cc_pfb.c \
  's#^    p->dis_since = CC_NEVER;$#    (void)0;#' \
  test_sense_render
run M_r6_pfb_latch_late killed cc_pfb.c \
  's#if (now - p->dis_since > CC_PFB_XCHECK_MAX_MS) {#if (now - p->dis_since > CC_PFB_RET_SUSPEND_MAX_MS) {#' \
  test_sense_render test_review3
run M_r6_pfb_latch_early killed cc_pfb.c \
  's#if (now - p->dis_since > CC_PFB_XCHECK_MAX_MS) {#if (now - p->dis_since > CC_PFB_XCHECK_MAX_MS - 20) {#' \
  test_sense_render test_review3
run M_r6_pfb_no_suspend killed cc_pfb.c \
  's#^        p->susp = true;$#        p->susp = false;#' \
  test_sense_render test_review3
run M_r6_pfb_suspend_ignores_ac_ok killed cc_pfb.c \
  's#(e == CC_PFBL_BELOW || !ac_fail || now - p->t_ret#(e == CC_PFBL_BELOW || now - p->t_ret#' \
  test_sense_render test_review3
run M_r6_pfb_suspend_unbounded killed cc_pfb.c \
  's#|| now - p->t_ret >= CC_PFB_RET_SUSPEND_MAX_MS))#))#' \
  test_sense_render test_review3
run M_r6_pfb_loss_suspended killed cc_pfb.c \
  's#if (p->susp \&\& (e == CC_PFBL_BELOW || !ac_fail#if (p->susp \&\& (!ac_fail#' \
  test_sense_render
run M_r6_pfb_sag_is_loss killed cc_pfb.c \
  's#(ac_fail \&\& !pfb_ok \&\& e != CC_PFBL_ABOVE)#(ac_fail \&\& e != CC_PFBL_ABOVE)#' \
  test_sense_render
run M_r6_core_half_dropped killed cc_core.c \
  's#{ cc_pfb_half(\&c->pfb, h, c->cfg.mains_hz); }#{ (void)c; (void)h; }#' \
  test_review3
run M_r6_dead_line_no_peak killed cc_sense.c \
  's#if (!b\[i\].ch0 || !isfinite(b\[i\].v_ch0)) continue;#if (!b[i].ch0 || !isfinite(b[i].v_ch0) || !(b[i].v_ch0 > 0.0f)) continue;#' \
  test_sense_render test_review3

# #5: the ambiguous-check ceiling moved past 2.3 s (a resolving window at 2.31-2.4 s would give a verdict)
run M_r4_f5_amb_ceiling_late killed cc_core.c \
  's#^\#define CC_CHECK_AMB_MAX_MS 2300 #\#define CC_CHECK_AMB_MAX_MS 2400 #' \
  test_review3

# #6: a routine write in the edge step no longer forces a post-write window
run M_r4_f6_edge_ignores_io_end killed cc_core.c \
  's#c->frame.t_start < c->y1_charge_at || c->frame.t_start < c->io_end) {#c->frame.t_start < c->y1_charge_at) {#' \
  test_review3

# #8: masked proof_hold recovery
run M_r4_f8_r10_not_eligible killed cc_core.c \
  's#const bool eligible = (r1 == CC_S1_R9 || r1 == CC_S1_R10) \&\& o.row == CC_S2_T7#const bool eligible = (r1 == CC_S1_R9) \&\& o.row == CC_S2_T7#' \
  test_review3
run M_r4_f8_installer_only_lifts killed cc_core.c \
  's#if (!c->gate.proof_hold || c->gate.ph_installer_only) return false;#if (!c->gate.proof_hold) return false;#' \
  test_review3
run M_r4_f8_t7_not_required killed cc_core.c \
  's#const bool eligible = (r1 == CC_S1_R9 || r1 == CC_S1_R10) \&\& o.row == CC_S2_T7 \&\& c->qualified;#const bool eligible = (r1 == CC_S1_R9 || r1 == CC_S1_R10) \&\& c->qualified;#' \
  test_review

# ---- round 6 (round-5 review findings 1-4) ----
# #1: an E8-only row 3 in `lost` no longer defers; any row 3 defers; the direct-path trip in lost ignored
run M_r5_1_e8_not_deferred killed cc_core.c \
  's#if (row3(c) \&\& !row3_deferred) {#if (row3(c) \&\& !(row3_deferred \&\& 0)) {#' \
  test_review3
run M_r5_1_any_row3_deferred killed cc_core.c \
  's#power_lost \&\& row3_e8_only \&\& (c->master#power_lost \&\& (row3_e8_only || 1) \&\& (c->master#' \
  test_review3
run M_r5_1_lost_trip_ignored killed cc_core.c \
  's#if (c->master == CC_M_CLOSED \&\& power_lost \&\&#if (0 \&\& c->master == CC_M_CLOSED \&\& power_lost \&\&#' \
  test_review3
# #2: the hold no longer freezes: HOM stop vetoes, PF timer, calls, routine flash; bound from first low reading
run M_r5_2_hold_hom_veto killed cc_core.c \
  's#const bool veto = (power_lost || c->ac_hold) ? hom_unsafe_veto#const bool veto = (power_lost) ? hom_unsafe_veto#' \
  test_review3
run M_r5_2_pf_timer_in_hold killed cc_core.c \
  's#if (pbad \&\& !unconf) {#if (pbad) {#' \
  test_review3
run M_r5_2_calls_in_hold killed cc_core.c \
  's#if (c->power == CC_POWER_LOST || c->ac_hold) {#if (c->power == CC_POWER_LOST) {#' \
  test_review3
run M_r5_2_flash_in_hold killed cc_core.c \
  's#\&\& c->m_cmd) \&\& !c->ac_hold) {#\&\& c->m_cmd)) {#' \
  test_review3
run M_r5_2_bound_from_now killed cc_core.c \
  's#c->ac_unconf_since = c->ac_evid_at != CC_NEVER ? c->ac_evid_at : c->now;#c->ac_unconf_since = c->now;#' \
  test_review3
# #3: a confirmed dip in a proof read as interrupted; no re-arm of the 10 s after a second V_bus drop
run M_r5_3_dip_interrupted killed cc_core.c \
  's#c->proof_dip = sub16;#c->proof_dip = false;#; s#c->proof_dip = true;#c->proof_dip = false;#' \
  test_review3
run M_r5_3_no_rearm killed cc_core.c \
  's#if (c->ll_retry_pending \&\& !c->ll_wait \&\& c->ll_ok_since == CC_NEVER) {#if (0 \&\& c->ll_retry_pending \&\& !c->ll_wait \&\& c->ll_ok_since == CC_NEVER) {#' \
  test_review3
# #4: a torn gate copy ignored at boot; or every masked hold read as installer-only at boot
run M_r5_4_torn_ignored killed cc_core.c \
  's#if (cc_rec_has_torn_copy(hal, CC_KEY_GATE) \&\&#if (0 \&\& cc_rec_has_torn_copy(hal, CC_KEY_GATE) \&\&#' \
  test_review3
run M_r5_4_torn_not_required killed cc_core.c \
  's#if (cc_rec_has_torn_copy(hal, CC_KEY_GATE) \&\&#if ((cc_rec_has_torn_copy(hal, CC_KEY_GATE) || 1) \&\&#' \
  test_review3

# ---- Review round 6 ----
run M_r6_1_sched_in_hold killed cc_core.c \
  's#if (!c->qualified || c->power != CC_POWER_OK || c->ac_hold) return;#if (!c->qualified || c->power != CC_POWER_OK) return;#' \
  test_review3
run M_r6_1_trigger_in_hold killed cc_core.c \
  's#c->power == CC_POWER_SHUTDOWN || c->ac_hold) return;#c->power == CC_POWER_SHUTDOWN) return;#' \
  test_review3
run M_r6_1_cfg_in_hold killed cc_core.c \
  's#  if (c->ac_hold) return; /\* round 6 \#1#  if (0) return; /* round 6 \#1#' \
  test_review3
run M_r6_2_dip_no_evidence killed cc_core.c \
  's#c->proof_dip = sub16;#c->proof_dip = true;#' \
  test_review3
run M_r6_2_nan_is_sub16 killed cc_core.c \
  's#in->status_ok \&\& isfinite(in->v_ac) \&\& in->v_ac < CC_V_AC_NO_AC;#in->status_ok \&\& !(in->v_ac >= CC_V_AC_NO_AC);#' \
  test_review3
run M_r6_2_late_evidence_ignored killed cc_core.c \
  's#if (c->proof_cut \&\& c->power == CC_POWER_LOST \&\& sub16) c->proof_dip = true;#(void)sub16;#' \
  test_review3
run M_r6_2_cut_not_required killed cc_core.c \
  's#const bool dip = !at_boot \&\& c->proof_cut \&\& c->proof_dip;#const bool dip = !at_boot \&\& (c->proof_cut || 1) \&\& (c->proof_dip || c->proof_cut);#' \
  test_review3
run M_r6_4_ret_half_start killed cc_pfb.c \
  's#p->t_ret = ts_ok ? h->t_first_above : h->t_end + 1;#(void)ts_ok; p->t_ret = t0;#' \
  test_sense_render
run M_r6_4_ret_t_end killed cc_pfb.c \
  's#p->t_ret = ts_ok ? h->t_first_above : h->t_end + 1;#(void)ts_ok; p->t_ret = h->t_end;#' \
  test_sense_render
run M_r6_4_ts_unchecked killed cc_pfb.c \
  's#p->t_ret = ts_ok ? h->t_first_above : h->t_end + 1;#(void)ts_ok; p->t_ret = h->t_first_above;#' \
  test_sense_render
run M_r6_4_stamp_floor killed cc_sense.c \
  's#out->t_first_above = (cc_ms_t)((first_us + 999) / 1000);#out->t_first_above = (cc_ms_t)(first_us / 1000);#' \
  test_sense_render
# Review round 7 #1 (#5 7656927301): the return is the qualifying CH0
# sample's own value and stamp (not slot 0, not the v_RC proxy)
run M_r7_1_slot0_stamp killed cc_sense.c \
  's#if (first_us == 0 || b\[i\].t_ch0_us < first_us) first_us = b\[i\].t_ch0_us;#if (first_us == 0 || b[i].t_ch0_us - 10 < first_us) first_us = b[i].t_ch0_us - 10;#' \
  test_sense_render
run M_r7_1_vrc_proxy killed cc_sense.c \
  's#!(cc_vac_of_ch0(b\[i\].v_ch0) > CC_PFB_BAND_HI_VPK)#!(fabsf(burst_vrc_mid(\&b[i])) > CC_PFB_BAND_HI_VPK)#' \
  test_sense_render
run M_r7_1_first_by_order killed cc_sense.c \
  's#if (first_us == 0 || b\[i\].t_ch0_us < first_us) first_us#if (first_us == 0) first_us#' \
  test_sense_render
run M_r7_1_unstamped_used killed cc_sense.c \
  's#if (b\[i\].t_ch0_us <= 0 || !(#if (!(#; s#if (first_us == 0 || b\[i\].t_ch0_us < first_us) first_us = b\[i\].t_ch0_us;#{ const int64_t ts = b[i].t_ch0_us > 0 ? b[i].t_ch0_us : (int64_t)t_end * 1000 - 8000; if (first_us == 0 || ts < first_us) first_us = ts; }#' \
  test_sense_render
run M_r7_1_vac_ok_count killed cc_sense.c \
  's#out->vac_ok = nch0 >= CC_HALF_MIN_VALID_BURSTS;#out->vac_ok = nch0 >= 1;#' \
  test_sense_render
run M_r7_1_gain killed ../include/cc/cc_types.h \
  's#\#define CC_VAC_CH0_GAIN 22.0f#\#define CC_VAC_CH0_GAIN 21.0f#' \
  test_sense_render
run M_r7_1_offset killed ../include/cc/cc_types.h \
  's#\#define CC_VAC_CH0_OFFSET_V 1.475f#\#define CC_VAC_CH0_OFFSET_V 0.0f#' \
  test_sense_render
run M_r7_1_ch0_flag_ignored killed cc_sense.c \
  's#if (!b\[i\].ch0 || !isfinite(b\[i\].v_ch0)) continue;#if (!isfinite(b[i].v_ch0)) continue;#' \
  test_sense_render
run M_r6_5_missed_two_polls killed ../include/cc/cc_pfb.h \
  's#\#define CC_PFB_POLL_MISSED_MS (CC_PFB_POLL_MS + CC_PFB_POLL_MS / 2)#\#define CC_PFB_POLL_MISSED_MS (2 * CC_PFB_POLL_MS)#' \
  test_sense_render
# Q-FW-53 (lead ruling, #5 7649566775): RTC latch-pending word
run M_q53_no_pend killed cc_core.c \
  's#^  rtc_word(c, CC_RTC_LATCH_SET);#  (void)0;#' \
  test_review3
run M_q53_boot_ignores killed cc_core.c \
  's#      rtc_latch = w == CC_RTC_LATCH_SET ? -3 : -4;#      rtc_latch = 0;#' \
  test_review3
run M_q53_corrupt_is_clear killed cc_core.c \
  's#    } else if (w != CC_RTC_LATCH_CLEAR) {#    } else if (w == CC_RTC_LATCH_SET) {#' \
  test_review3
run M_q53_no_por_clear killed cc_core.c \
  's#^      hal->rtc_word_write(hal->ctx, CC_RTC_LATCH_CLEAR);#      (void)0;#' \
  test_review3
run M_q53_clear_on_fail killed cc_core.c \
  's#^    latch_wfail(c);#    latch_wfail(c); rtc_word(c, CC_RTC_LATCH_CLEAR); c->rtc_pending = false;#' \
  test_review3
run M_q53_confirm_skipped killed cc_core.c \
  's#if (!latch_confirm(c)) return false;#(void)latch_confirm;#' \
  test_review3
run M_q53_wfail_4 killed cc_core.c \
  's#\#define CC_LATCH_WFAIL_MAX 3#\#define CC_LATCH_WFAIL_MAX 4#' \
  test_review3
run M_q53_wfail_2 killed cc_core.c \
  's#\#define CC_LATCH_WFAIL_MAX 3#\#define CC_LATCH_WFAIL_MAX 2#' \
  test_review3
run M_q53_installer_clear_keeps_set killed cc_core.c \
  's#if (c->rtc_pending) rtc_word(c, CC_RTC_LATCH_CLEAR);#(void)0;#' \
  test_review3
# ---- contract v0.8l §11c hold-up cell (cc_holdup, control-spec.md §3) ----
hu=../include/cc/cc_holdup.h
run M_hu3_ready_v killed $hu 's#define CC_HU_READY_V 2.420f#define CC_HU_READY_V 2.419f#' test_holdup
run M_hu3_admit_n2 killed $hu 's#define CC_HU_ADMIT_N 3#define CC_HU_ADMIT_N 2#' test_holdup
run M_hu3_dwell_strict killed cc_holdup.c 's#now - h->inh_at >= CC_HU_ADMIT_DWELL_MS#now - h->inh_at > CC_HU_ADMIT_DWELL_MS#' test_holdup
run M_hu3_no_xc killed cc_holdup.c 's#h->state == CC_HU_NOT_READY \&\& h->xc_valid \&\&#h->state == CC_HU_NOT_READY \&\&#' test_holdup
run M_hu3_retry_now killed cc_holdup.c 's#      h->admit_retry_at = now + CC_HU_RETRY_MS;#      h->admit_retry_at = now;#' test_holdup
run M_hu4_floor_lo killed $hu 's#define CC_HU_RUN_FLOOR_V 2.338f#define CC_HU_RUN_FLOOR_V 2.337f#' test_holdup
run M_hu4_floor_hi killed $hu 's#define CC_HU_RUN_FLOOR_V 2.338f#define CC_HU_RUN_FLOOR_V 2.339f#' test_holdup
run M_hu4_no_open killed cc_holdup.c 's#open_outputs(h, CC_HU_OPEN_FLOOR);#(void)0;#' test_holdup
run M_hu6_range_hi killed $hu 's#define CC_HU_RANGE_MAX_V 2.63f#define CC_HU_RANGE_MAX_V 2.64f#' test_holdup
run M_hu6_range_lo killed $hu 's#define CC_HU_RANGE_MAX_V 2.63f#define CC_HU_RANGE_MAX_V 2.62f#' test_holdup
run M_hu6_range_neg killed cc_holdup.c 's#isfinite(v) \&\& v >= 0.0f \&\& v <=#isfinite(v) \&\& v <=#' test_holdup
run M_hu6_stale_ge killed cc_holdup.c 's#if (now - ref > CC_HU_STALE_MS)#if (now - ref >= CC_HU_STALE_MS)#' test_holdup
run M_hu6_stale_off killed cc_holdup.c 's#open_outputs(h, CC_HU_OPEN_STALE);#(void)0;#' test_holdup
run M_hu6_readfail_not_failsafe killed cc_holdup.c 's#  if (!(in->st_ok \&\& in->mode)) {#  if (in->st_ok \&\& !in->mode) {#' test_holdup
run M_hu6_m1_ignored killed cc_holdup.c 's#if (in->st_ok \&\& in->mode) h->m1_at = now;#(void)0;#' test_holdup
run M_hu2_settle_strict killed cc_holdup.c 's#now - h->mode0_since >= CC_HU_MODE_SETTLE_MS#now - h->mode0_since > CC_HU_MODE_SETTLE_MS#' test_holdup
run M_hu2_settle_90 killed $hu 's#define CC_HU_MODE_SETTLE_MS 100#define CC_HU_MODE_SETTLE_MS 90#' test_holdup
run M_hu2_readfail_keeps_settle killed cc_holdup.c 's#^    h->mode0_since = CC_NEVER;$#    (void)0;#' test_holdup
run M_hu7_off killed cc_holdup.c 's#open_outputs(h, CC_HU_OPEN_MODE);#(void)0;#' test_holdup
run M_hu5_dv_hi killed $hu 's#define CC_HU_XC_MAX_DV 0.060f#define CC_HU_XC_MAX_DV 0.065f#' test_holdup
run M_hu5_dv_lo killed $hu 's#define CC_HU_XC_MAX_DV 0.060f#define CC_HU_XC_MAX_DV 0.058f#' test_holdup
run M_hu5_pair_hi killed $hu 's#define CC_HU_XC_PAIR_MAX_US 1000#define CC_HU_XC_PAIR_MAX_US 1001#' test_holdup
run M_hu5_pair_lo killed $hu 's#define CC_HU_XC_PAIR_MAX_US 1000#define CC_HU_XC_PAIR_MAX_US 999#' test_holdup
run M_hu5_vsup_range killed cc_holdup.c 's#in_range(in->v_sup) \&\& fabsf#fabsf#' test_holdup
run M_hu5_scan_err killed cc_holdup.c 's#const bool pass = in->scan_ok \&\& in->pair_dt_us#const bool pass = in->pair_dt_us#' test_holdup
run M_hu5_needs_qc killed cc_holdup.c 's#const bool qc_closed = !h->chg_inh \&\& in->st_ok#const bool qc_closed = in->st_ok#' test_holdup
run M_hu5_three_attempts killed cc_holdup.c 's#} else if (++h->xc_fails >= 2) {#} else if (++h->xc_fails >= 3) {#' test_holdup
run M_hu5_retry_gap killed cc_holdup.c 's#now - h->xc_fail_at >= CC_HU_XC_RETRY_GAP_MS#now - h->xc_fail_at >= 10#' test_holdup
run M_hu5_retry_window killed cc_holdup.c 's#now - h->xc_fail_at > CC_HU_XC_RETRY_MAX_MS) h->xc_fails = 0;#now - h->xc_fail_at > CC_HU_XC_RETRY_MAX_MS) (void)0;#' test_holdup
run M_hu5_age_off killed cc_holdup.c 's#now - h->xc_at >= CC_HU_XC_AGE_MS) xc_expire(h, now);#now - h->xc_at >= CC_HU_XC_AGE_MS) (void)0;#' test_holdup
run M_hu5_mode_no_expiry killed cc_holdup.c 's#^      xc_expire(h, now);$#      (void)0;#' test_holdup
run M_hu13_deadline_late killed cc_holdup.c 's#now - h->origin >= CC_HU_XC_DEADLINE_MS#now - h->origin >= CC_HU_XC_DEADLINE_MS + 10#' test_holdup
run M_hu13_origin_moves killed cc_holdup.c 's#  if (h->xc_valid) {#  {#; s#    if (h->origin == CC_NEVER) h->origin = now;#    h->origin = now;#' test_holdup
run M_hu13_cause_never_blocked killed cc_holdup.c 's#h->cause = blocked ? CC_XC_BLOCKED_INH : CC_XC_EXPIRED;#h->cause = CC_XC_EXPIRED;#' test_holdup
run M_hu13_shed_not_blocking killed cc_holdup.c 's#(in->low_line \&\& h->state == CC_HU_READY) || (in->st_ok \&\& in->shed);#(in->low_line \&\& h->state == CC_HU_READY);#' test_holdup
run M_hu13_fail_retry_now killed cc_holdup.c 's#h->xc_retry_at = now + CC_HU_RETRY_MS;#h->xc_retry_at = now;#' test_holdup
run M_hu13f_no_reset_cause killed cc_holdup.c 's#h->cause = CC_XC_RESET;#h->cause = CC_XC_NONE;#' test_holdup
run M_hu14_cause_kept killed cc_holdup.c 's#h->cause = CC_XC_NONE; /#(void)0; /#' test_holdup
run M_hu10_period killed cc_holdup.c 's#now - h->avail_at >= CC_HU_AVAIL_START_MS#now - h->avail_at >= CC_HU_AVAIL_START_MS + 1200#' test_holdup
run M_hu10_low_ignored killed cc_holdup.c 's#      h->state = CC_HU_NOT_READY; /#      (void)0; /#' test_holdup
run M_hu9_degraded_admits killed cc_holdup.c 's#out->admit = out->ready \&\& h->xc_valid \&\& !in->degraded;#out->admit = out->ready \&\& h->xc_valid;#' test_holdup
run M_hu9_degraded_no_inh killed cc_holdup.c 's#const bool inh = in->degraded || #const bool inh = #' test_holdup
run M_hu11_ll_no_inh killed cc_holdup.c 's#const bool inh = in->degraded || (in->low_line \&\& h->state == CC_HU_READY) || #const bool inh = in->degraded || #' test_holdup
run M_hu11_enter_v killed $hu 's#define CC_LL_ENTER_V 17.0f#define CC_LL_ENTER_V 16.9f#' test_holdup
run M_hu11_exit_v killed $hu 's#define CC_LL_EXIT_V 17.4f#define CC_LL_EXIT_V 17.5f#' test_holdup
run M_hu11_enter_ms killed $hu 's#define CC_LL_ENTER_MS 1000#define CC_LL_ENTER_MS 1100#' test_holdup
run M_hu11_exit_ms killed $hu 's#define CC_LL_EXIT_MS 10000#define CC_LL_EXIT_MS 10100#' test_holdup
# ---- §11b degraded UI and radio (cc_dui, control-spec.md §4) ----
du=../include/cc/cc_dui.h
run M_du1_vres killed $du 's#define CC_V_RES 1.06f#define CC_V_RES 1.07f#' test_dui
run M_du1_no_end killed cc_dui.c 's#if (!awake) s->active = false;#if (!awake \&\& 0) s->active = false;#' test_dui
run M_du5_radio_late killed cc_dui.c 's#t >= CC_WAKE_RADIO_MS#t >= CC_WAKE_RADIO_MS + 10#' test_dui
run M_du5_cap_late killed cc_dui.c 's#t >= CC_WAKE_CAP_MS#t >= CC_WAKE_CAP_MS + 10#' test_dui
run M_du5_fresh_21 killed cc_dui.c 's#now - w->poll_t <= CC_WAKE_FRESH_MS#now - w->poll_t <= CC_WAKE_FRESH_MS + 1#' test_dui
run M_du5_early_poll killed cc_dui.c 's# \&\& w->poll_t - w->t_en >= CC_WAKE_QUIET_MS##' test_dui
run M_du5_read_err_ok killed cc_dui.c 's#w->poll_v = read_ok \&\& vbr_ok;#w->poll_v = (read_ok || 1) \&\& vbr_ok;#' test_dui
run M_du5_invalid_store_ok killed cc_dui.c 's#w->store_low = !(store_ok \&\& #w->store_low = !((store_ok || 1) \&\& #' test_dui
run M_du5_quiet_off killed cc_dui.c 's#if (t >= CC_WAKE_QUIET_MS) w->radio#if (t >= 0) w->radio#' test_dui
run M_du5_ui_sticky killed cc_dui.c 's#if (w->bl_en) w->ui_br_not_ready = false;#if (0) w->ui_br_not_ready = false;#' test_dui
run M_du3_total killed $du 's#define CC_RW_TOTAL_US 10000#define CC_RW_TOTAL_US 11000#' test_dui
run M_du3_blocks killed $du 's#define CC_RW_MAX_BLOCKS 2#define CC_RW_MAX_BLOCKS 3#' test_dui
run M_du3_spacing killed $du 's#define CC_RW_SPACING_US 50000#define CC_RW_SPACING_US 49999#' test_dui
run M_du3_block killed $du 's#define CC_RW_BLOCK_US 5000#define CC_RW_BLOCK_US 5001#' test_dui
run M_du3_long killed $du 's#define CC_RW_LONG_US 6000#define CC_RW_LONG_US 6001#' test_dui
run M_du3_win killed $du 's#define CC_RW_WIN_US 200000#define CC_RW_WIN_US 199000#' test_dui
run M_du3_two_longs killed cc_dui.c 's# || longs > 1) return CC_RW_LONG;#) return CC_RW_LONG;#' test_dui
run M_du3_multi_ppdu_long killed cc_dui.c 's#(d_us > CC_RW_BLOCK_US \&\& !single_ppdu)#(d_us > CC_RW_BLOCK_US \&\& !single_ppdu \&\& 0)#' test_dui
run M_du3_always_off killed cc_dui.c 's#if (!degraded) return CC_RW_OK;#if (!degraded || 1) return CC_RW_OK;#' test_dui
run M_du3_ungated killed cc_dui.c 's#if (!degraded) return CC_RW_OK;#(void)degraded;#' test_dui
run M_du3_full_off killed cc_dui.c 's#if (r->n == CC_RW_N \&\& rw_at#if (0 \&\& rw_at#' test_dui
run M_du3_order_off killed cc_dui.c 's#if (b->t + (cc_us_t)b->d > t) return CC_RW_ORDER;#(void)0;#' test_dui
run M_tx1_max killed $du 's#define CC_TX1_MAX_US 10000#define CC_TX1_MAX_US 10001#' test_dui
run M_tx1_degraded_only killed cc_dui.c 's#if (tx_total > CC_TX1_MAX_US)#if (degraded \&\& tx_total > CC_TX1_MAX_US)#' test_dui
run M_tx1_rx_counts killed cc_dui.c 's#if (b->tx) tx_total += b->d;#tx_total += b->d;#' test_dui
run M_du9_len killed cc_dui.c 's#if (d_us > CC_RW_REP_US) return CC_RW_REP;#(void)0;#' test_dui
run M_du9_period killed cc_dui.c 's#if (last \&\& t - last->t < CC_RW_REP_PERIOD_US) return CC_RW_REP;#(void)0;#' test_dui
# DU8 re-arm (contract v0.8m CR-1): every CH1 sample > 16.90 V for 100 ms
# (bracketed by samples, <= 115 ms apart), one pulse, LL_SHED read back at the
# next poll (still set or unread -> restart), late counted after 100 + 150 ms
run M_du8_threshold_ge killed cc_dui.c 's#!(v_min > CC_V_BUS_REARM)#!(v_min >= CC_V_BUS_REARM)#' test_dui
run M_du8_threshold_above_ll killed cc_dui.c 's#!(v_min > CC_V_BUS_REARM)#!(v_min > CC_V_BUS_ABOVE_LL)#' test_dui
run M_du8_invalid_counts killed cc_dui.c 's#if (!v_valid || !(v_min#if ((!v_valid \&\& 0) || !(v_min#' test_dui
run M_du8_gap_ignored killed cc_dui.c 's#|| now - a->last_v > CC_REARM_SAMPLE_GAP_MS) a->run_since = now;#|| 0) a->run_since = now;#' test_dui
run M_du8_gap_116 killed cc_dui.c 's#> CC_REARM_SAMPLE_GAP_MS) a->run_since = now;#> CC_REARM_SAMPLE_GAP_MS + 1) a->run_since = now;#' test_dui
run M_du8_idle_gap_ignored killed cc_dui.c 's#\&\& now - a->last_v > CC_REARM_SAMPLE_GAP_MS) {#\&\& 0) {#' test_dui
run M_du8_idle_gap_116 killed cc_dui.c 's#\&\& now - a->last_v > CC_REARM_SAMPLE_GAP_MS) {#\&\& now - a->last_v > CC_REARM_SAMPLE_GAP_MS + 1) {#' test_dui
run M_du8_readback_ignored killed cc_dui.c 's#rearm_restart(a); /. a new qualification#(void)0; /* a new qualification#' test_dui
run M_du8_rb_fail_clear killed cc_dui.c 's#if (st_ok \&\& !shed) {#if (!shed) {#' test_dui
run M_du8_retry_uncounted killed cc_dui.c 's#a->retries++;#(void)0;#' test_dui
run M_du8_multi_pulse killed cc_dui.c 's#a->rb_pending = true;#(void)0;#' test_dui
run M_du8_not_bracketed killed cc_dui.c 's#if (a->last_v - a->run_since < CC_REARM_LL_MS)#if (now - a->run_since < CC_REARM_LL_MS)#' test_dui
run M_du8_early killed cc_dui.c 's#a->run_since < CC_REARM_LL_MS) return false;#a->run_since < CC_REARM_LL_MS - 10) return false;#' test_dui
run M_du8_no_shed killed cc_dui.c 's#|| !st_ok || !a->shed_active) return false;#|| !st_ok || (!a->shed_active \&\& 0)) return false;#' test_dui
run M_du8_st_fail_pulses killed cc_dui.c 's#|| !st_ok || !a->shed_active) return false;#|| (!st_ok \&\& 0) || !a->shed_active) return false;#' test_dui
run M_du8_late_uncounted killed cc_dui.c 's#CC_REARM_DEADLINE_MS) a->req_late = true;#CC_REARM_DEADLINE_MS) (void)0;#' test_dui
run M_du8_late_at_250 killed cc_dui.c 's#> CC_REARM_LL_MS + CC_REARM_DEADLINE_MS) a->req_late = true;#>= CC_REARM_LL_MS + CC_REARM_DEADLINE_MS) a->req_late = true;#' test_dui
run M_du8_late_from_run killed cc_dui.c 's#> CC_REARM_LL_MS + CC_REARM_DEADLINE_MS) a->req_late = true;#> CC_REARM_DEADLINE_MS) a->req_late = true;#' test_dui
# DU8 v0.8m-r1: N_R = 1 retry per shed, then a persistent shed (BL_EN low,
# UI_SHED_PERSIST), attempts at most once per 1 s, BL_EN raised only on a read-back of 0
run M_du8_r1_unlimited killed cc_dui.c 's#|| a->shed_retries >= CC_REARM_N_R) {#|| 0) {#' test_dui
run M_du8_r1_two_retries killed cc_dui.c 's#a->shed_retries >= CC_REARM_N_R) {#a->shed_retries > CC_REARM_N_R) {#' test_dui
run M_du8_r1_no_retry killed cc_dui.c 's#|| a->shed_retries >= CC_REARM_N_R) {#|| a->shed_retries >= CC_REARM_N_R || 1) {#' test_dui
run M_du8_r1_persist_bl_on killed cc_dui.c 's#a->bl_en = false; /. BL_EN low#a->bl_en = true; /* BL_EN low#' test_dui
run M_du8_r1_unreported killed cc_dui.c 's#a->persist_events++;#(void)0;#' test_dui
run M_du8_r1_budget_not_reset killed cc_dui.c 's#^      a->shed_retries = 0;#      (void)0;#' test_dui
run M_du8_r1_persist_no_rate killed cc_dui.c 's#now - a->att_ref < CC_REARM_PERSIST_MS) return false;#now - a->att_ref < 0) return false;#' test_dui
run M_du8_r1_persist_rate_le killed cc_dui.c 's#now - a->att_ref < CC_REARM_PERSIST_MS) return false;#now - a->att_ref <= CC_REARM_PERSIST_MS) return false;#' test_dui
run M_du8_r1_last_pulse_unset killed cc_dui.c 's#  a->att_ref = now; /. the 1 s counts from this pulse#  (void)0; /* the 1 s counts from this pulse#' test_dui
run M_du8_r1_persist_late killed cc_dui.c 's#} else if (now - a->run_since >#} if (now - a->run_since >#' test_dui
run M_du8_r1_unqualified killed cc_dui.c 's#if (a->run_since == CC_NEVER || !st_ok || !a->shed_active) return false;#if ((a->run_since == CC_NEVER \&\& !a->persist) || !st_ok || !a->shed_active) return false;#; s#if (a->last_v - a->run_since < CC_REARM_LL_MS) return false;#if (!a->persist \&\& a->last_v - a->run_since < CC_REARM_LL_MS) return false;#' test_dui
run M_du8_r1_clear_stays_dark killed cc_dui.c 's#    a->bl_en = true;#    a->bl_en = false;#' test_dui
run M_du8_r1_any_zero_unlatches killed cc_dui.c 's#a->last_ok = now; /. r3: re-arms#a->last_ok = now; if (!shed \&\& !a->rb_pending) { a->persist = false; a->bl_en = true; a->shed_active = false; a->shed_since = CC_NEVER; a->shed_retries = 0; } /* r3: re-arms#' test_dui
# DU8 v0.8m-r2: T_BL_MAX 800 ms from shed detection, not extended by
# qualification restarts or the retry; pending read-back first; then BL_EN low
# and the persistent path, its first attempt >= 1 s after the entry
run M_du8_r2_no_deadline killed cc_dui.c 's#const bool dl_el = dl != CC_NEVER \&\& (at_poll ? now > dl : now >= dl);#const bool dl_el = false;#' test_dui
run M_du8_r2_deadline_gt killed cc_dui.c 's#(at_poll ? now > dl : now >= dl)#(at_poll ? now > dl : now > dl)#' test_dui
run M_du8_r2_deadline_plus_poll killed cc_dui.c 's#(at_poll ? now > dl : now >= dl)#(at_poll ? now > dl + 10 : now >= dl + 10)#' test_dui
run M_du8_r2_restart_extends killed cc_dui.c 's#^  a->run_since = CC_NEVER;#  a->run_since = CC_NEVER; a->shed_since = CC_NEVER;#' test_dui
run M_du8_r2_retry_extends killed cc_dui.c 's#^  a->retries++;#  a->retries++; if (a->shed_since != CC_NEVER) a->shed_since = a->last_pulse;#' test_dui
run M_du8_r2_clear_keeps_deadline killed cc_dui.c 's#^      a->shed_since = CC_NEVER;#      (void)0;#' test_dui
run M_du8_r2_detect_unread killed cc_dui.c 's#^  if (st_ok) {#  if (st_ok || shed) {#' test_dui
run M_du8_r2_detect_resets killed cc_dui.c 's#if (shed \&\& !a->shed_active) {#if (shed) {#' test_dui
run M_du8_r2_entry_no_spacing killed cc_dui.c 's#a->att_ref = now; /. deadline entry#(void)now; /* deadline entry#' test_dui
run M_du8_r2_deadline_before_rb killed cc_dui.c 's#(at_poll ? now > dl : now >= dl)#(now >= dl)#' test_dui
run M_du8_r2_uncounted killed cc_dui.c 's#a->deadlines++;#(void)0;#' test_dui
# DU8 v0.8m-r3: 15 ms poll watchdog (ISR hook + step backstop): BL_EN low, no
# pulse, SHED possibly set, a pending read-back lost (SHED = 1), the
# qualification restarted; BL_EN back only via qualification + pulse + a
# valid fresh read-back of 0; the deadline timer counts a pending read-back as
# SHED = 1; SHED never declared clear without a valid fresh read-back
run M_du8_r3_isr_late killed cc_dui.c 's#(at_poll ? now > wd : now >= wd)#(at_poll ? now > wd : now > wd)#' test_dui
run M_du8_r3_isr_early killed cc_dui.c 's#(at_poll ? now > wd : now >= wd)#(at_poll ? now > wd : now >= wd - 1)#' test_dui
run M_du8_r3_isr_dead killed cc_dui.c 's#^bool cc_rearm_wd_isr(cc_rearm_t \*a, cc_ms_t now) { return catch_up(a, now, false) > 0; }#bool cc_rearm_wd_isr(cc_rearm_t *a, cc_ms_t now) { (void)a; (void)now; return false; }#' test_dui
run M_du8_r3_isr_disarmed_fires killed cc_dui.c 's#const bool wd_el = wd != CC_NEVER \&\& #const bool wd_el = #' test_dui
run M_du8_r3_step_ge killed cc_dui.c 's#(at_poll ? now > wd : now >= wd)#(at_poll ? now >= wd : now >= wd)#' test_dui
run M_du8_r3_step_no_backstop killed cc_dui.c 's#^  catch_up(a, now, true);#  (void)0;#' test_dui
run M_du8_r3_step_backstop_late killed cc_dui.c 's#(at_poll ? now > wd : now >= wd)#(at_poll ? now > wd + 10 : now >= wd)#' test_dui
run M_du8_r3_wd_not_rearmed killed cc_dui.c 's#a->last_ok = now; /. r3: re-arms#(void)0; /* r3: re-arms#' test_dui
run M_du8_r3_invalid_rearms killed cc_dui.c 's#^  catch_up(a, now, false);#  if (!st_ok \&\& a->last_ok != CC_NEVER) a->last_ok = now;\n  catch_up(a, now, false);#' test_dui
run M_du8_r3_wd_bl_stays killed cc_dui.c 's#^  a->bl_en = false;$#  (void)0;#' test_dui
run M_du8_r3_wd_no_shed killed cc_dui.c 's#^  a->shed_active = true;#  (void)0;#' test_dui
run M_du8_r3_wd_rb_kept killed cc_dui.c 's#rb_lost(a);            /. the read-back is lost#(void)0; /* the read-back is lost#' test_dui
run M_du8_r3_wd_no_restart killed cc_dui.c 's#rearm_restart(a);         /. a fresh 100 ms#(void)0; /* a fresh 100 ms#' test_dui
run M_du8_r3_wd_keeps_deadline killed cc_dui.c 's#a->shed_since = CC_NEVER; /. the backlight-on shed#(void)0; /* the backlight-on shed#' test_dui
run M_du8_r3_wd_stays_armed killed cc_dui.c 's#a->last_ok = CC_NEVER; /. disarmed#(void)0; /* disarmed#' test_dui
run M_du8_r3_wd_uncounted killed cc_dui.c 's#a->wd_events++;#(void)0;#' test_dui
run M_du8_r3_wd_sets_persist killed cc_dui.c 's#^  a->shed_active = true;#  a->shed_active = true; a->persist = true;#' test_dui
run M_du8_r3_deadline_rb_kept killed cc_dui.c 's#rb_lost(a); /. a pending read-back counts#(void)0; /* a pending read-back counts#' test_dui
run M_du8_r3_deadline_tick_dead killed cc_dui.c 's#^bool cc_rearm_deadline_tick(cc_rearm_t \*a, cc_ms_t now) { return catch_up(a, now, false) > 0; }#bool cc_rearm_deadline_tick(cc_rearm_t *a, cc_ms_t now) { (void)a; (void)now; return false; }#' test_dui
run M_du8_r3_wd_due_late killed cc_dui.c 's#a->last_ok + CC_POLL_WD_MS;#a->last_ok + CC_POLL_WD_MS + 1;#' test_dui
run M_du8_r3_deadline_due_late killed cc_dui.c 's#a->shed_since + CC_T_BL_MAX_MS;#a->shed_since + CC_T_BL_MAX_MS + 10;#' test_dui
run M_du8_r3_dark_fail_not_persist killed cc_dui.c 's#if (a->rb_dark || a->shed_retries#if (a->shed_retries#' test_dui
run M_du8_r3_pulse_needs_poll_shed killed cc_dui.c 's#|| !st_ok || !a->shed_active) return false;#|| !st_ok || !shed) return false;#' test_dui
run M_du8_r3_poll_zero_ends_shed killed cc_dui.c 's#a->last_ok = now; /. r3: re-arms#a->last_ok = now; if (!shed \&\& !a->rb_pending \&\& a->bl_en) { a->shed_active = false; a->shed_since = CC_NEVER; a->shed_retries = 0; } /* r3: re-arms#' test_dui
run M_du8_r3_clear_keeps_shed killed cc_dui.c 's#^      a->shed_active = false;#      (void)0;#' test_dui
run M_du8_r3_persist_clear_unlatched killed cc_dui.c 's#^      a->persist = false;#      (void)0;#' test_dui
run M_du8_r3_deadline_while_dark killed cc_dui.c 's#if (shed \&\& !a->shed_active) {#if (shed \&\& (!a->shed_active || !a->bl_en) \&\& a->shed_since == CC_NEVER \&\& !a->persist) {#' test_dui
run M_du8_r3_bl_before_first_poll killed cc_dui.c 's#return a->bl_en \&\& a->last_ok != CC_NEVER;#return a->bl_en;#' test_dui
# ---- round 10 (#5 review of cbbdf7a) ----
# #1: every failed read-back (SHED = 1, invalid, missing, stale) on every path is accounted once
run M_r10_1_rb_lost_dropped killed cc_dui.c 's#  if (a->rb_pending) rb_fail(a);#  if (a->rb_pending) { a->rb_pending = false; a->retries++; }#' test_dui
run M_r10_1_dark_flag_unset killed cc_dui.c 's#a->rb_dark = high;#a->rb_dark = false; (void)high;#' test_dui
run M_r10_1_persist_reported_twice killed cc_dui.c 's#  if (!a->persist) a->persist_events++;#  a->persist_events++;#' test_dui
run M_r10_1_persist_rb_resets_spacing killed cc_dui.c 's#^  if (a->persist) return;#  if (a->persist) { a->att_ref = CC_NEVER / 2; return; }#' test_dui
# #2: elapsed deadlines in due-time order; a read after the deadline cannot rescue
run M_r10_2_late_rb_rescues killed cc_dui.c 's#(at_poll ? now > dl : now >= dl)#(!at_poll \&\& now >= dl)#' test_dui
run M_r10_2_wd_before_deadline killed cc_dui.c 's#if (dl_el \&\& (!wd_el || dl <= wd)) {#if (dl_el \&\& !wd_el) {#' test_dui
run M_r10_2_tie_wd_first killed cc_dui.c 's#if (dl_el \&\& (!wd_el || dl <= wd)) {#if (dl_el \&\& (!wd_el || dl < wd)) {#' test_dui
run M_r10_2_one_event_per_call killed cc_dui.c 's#for (int i = 0; i < 2; i++) {#for (int i = 0; i < 1; i++) {#' test_dui
# #3: the normative BL_EN output is DU5 AND the gated DU8 level; stale hooks change nothing
run M_r10_3_du_bl_raw killed cc_dui.c 's#return w->bl_en \&\& cc_rearm_bl_en(a); }#return w->bl_en \&\& a->bl_en; }#' test_dui
run M_r10_3_du_ignores_du5 killed cc_dui.c 's#return w->bl_en \&\& cc_rearm_bl_en(a); }#return ((void)w, cc_rearm_bl_en(a)); }#' test_dui
run M_r10_3_stale_hook_true killed cc_dui.c 's#^bool cc_rearm_wd_isr(cc_rearm_t \*a, cc_ms_t now) { return catch_up(a, now, false) > 0; }#bool cc_rearm_wd_isr(cc_rearm_t *a, cc_ms_t now) { (void)catch_up(a, now, false); return true; }#' test_dui
# ---- core integration of admit / keep (control-spec.md §3.4) ----
run M_cell_prereq_off killed cc_core.c 's#^      !c->cell_admit) /#      0) /#' test_review3
run M_cell_keep_stop_off killed cc_core.c 's#if (!c->cell_keep \&\& c->power != CC_POWER_LOST#if (0 \&\& c->power != CC_POWER_LOST#' test_review3
run M_cell_keep_in_lost killed cc_core.c 's#if (!c->cell_keep \&\& c->power != CC_POWER_LOST \&\& c->power != CC_POWER_SHUTDOWN)#if (!c->cell_keep)#' test_review3
run M_cell_hom_veto_off killed cc_core.c 's#if (!c->cell_keep) return true;#(void)0;#' test_review3
run M_cell_hom_start_ungated killed cc_core.c 's#heat_wanted(c, in) \&\& c->cell_admit \&\& !hom_veto#heat_wanted(c, in) \&\& !hom_veto#' test_review3
run M_cell_admit_ignores_keep killed cc_core.c 's#c->cell_admit = in->cell_admit \&\& in->cell_keep;#c->cell_admit = in->cell_admit;#' test_review3
# ---- LOWPK retune 14.5 VAC (control-spec.md §2.1) ----
run M_lowpk_no_ac_16 killed ../include/cc/cc_types.h 's#define CC_V_AC_NO_AC 14.5f#define CC_V_AC_NO_AC 16.0f#' test_review3
run M_lowpk_sense_lo_15 killed ../include/cc/cc_types.h 's#define CC_V_AC_SENSE_LO 13.5f#define CC_V_AC_SENSE_LO 15.0f#' test_review3
# control-spec.md §2.3: PFB_OK = 0 is a loss for the boot proof (Q-FW-49)
run M_wdp_pfb_loss_ignored killed cc_wdproof.c 's#return st->ac_fail || !st->pfb_ok; }#return st->ac_fail; }#' test_wdproof
run M_wdp_pfb_step4_ignored killed cc_wdproof.c 's#st.acf_seen || !st.pfb_ok) {#st.acf_seen) {#' test_wdproof
# FW-TX1: U90 enable not within +-5 ms of TX
run M_tx1_u90_tx_ignored killed cc_dui.c 's#    return CC_RW_U90;#    return CC_RW_OK;#' test_dui
run M_tx1_u90_check_true killed cc_dui.c 's#d > t - CC_TX1_U90_GUARD_US) return false;#d > t - CC_TX1_U90_GUARD_US) return true;#' test_dui
run M_tx1_u90_guard_4ms killed ../include/cc/cc_dui.h 's#define CC_TX1_U90_GUARD_US 5000#define CC_TX1_U90_GUARD_US 4000#' test_dui
run M_tx1_u90_rx_counts killed cc_dui.c 's#    if (b->tx \&\& b->t < t + CC_TX1#    if (b->t < t + CC_TX1#' test_dui
# H-RS-ST schedule, outcome and durable latch (cc_rsst; Q-FW-58; round 9 #5)
run M_rsst_ok_without_pass killed cc_rsst.c 's#if (s->failed || !s->passed) return false;#if (s->failed) return true;#' test_rsst
run M_rsst_never_open killed cc_rsst.c 's#return now - s->last_pass <= CC_RSST_OPEN_MS;#return (now - s->last_pass <= CC_RSST_OPEN_MS) || 1;#' test_rsst
run M_rsst_open_at_24h killed cc_rsst.c 's#return now - s->last_pass <= CC_RSST_OPEN_MS;#return now - s->last_pass <= CC_RSST_PERIOD_MS;#' test_rsst
run M_rsst_open_73h killed ../include/cc/cc_rsst.h 's#define CC_RSST_OPEN_MS (72LL#define CC_RSST_OPEN_MS (73LL#' test_rsst
run M_rsst_no_overdue_fault killed cc_rsst.c 's#return now - (s->passed ? s->last_pass : s->boot_at) > CC_RSST_PERIOD_MS;#return (now - (s->passed ? s->last_pass : s->boot_at) > CC_RSST_PERIOD_MS) \&\& 0;#' test_rsst
run M_rsst_period_25h killed ../include/cc/cc_rsst.h 's#define CC_RSST_PERIOD_MS (24LL#define CC_RSST_PERIOD_MS (25LL#' test_rsst
run M_rsst_retry_not_hourly killed cc_rsst.c 's#(cc_rsst_overdue(s, now) ? CC_RSST_RETRY_OVD_MS : CC_RSST_RETRY_MS)#(cc_rsst_overdue(s, now) ? CC_RSST_RETRY_MS : CC_RSST_RETRY_MS)#' test_rsst
run M_rsst_fail_not_latched killed cc_rsst.c '/case CC_RSST_FAIL:/,/break;/ s#      s->failed = true;#      s->failed = false;#' test_rsst
run M_rsst_fail_retests killed cc_rsst.c 's#  if (s->failed \&\& !s->clear_auth) return false; /\* no automatic retest \*/#  (void)0;#' test_rsst
run M_rsst_sched_24h killed ../include/cc/cc_rsst.h 's#define CC_RSST_SCHED_MS (23LL#define CC_RSST_SCHED_MS (24LL#' test_rsst
run M_rsst_no_poweron killed cc_rsst.c 's#  if (!s->passed) return true; /\* power-on (or authorised) test \*/#  if (!s->passed) return false;#' test_rsst
run M_rsst_abort_is_pass killed cc_rsst.c 's#      s->retry_at = now + (cc_rsst_overdue#      s->passed = true; s->last_pass = now; s->retry_at = now + (cc_rsst_overdue#' test_rsst
run M_rsst_boot_ignores_record killed cc_rsst.c 's#    s->failed = r.failed == 1;#    s->failed = false;#' test_rsst
run M_rsst_boot_bad_storage_ok killed cc_rsst.c '/fail safe \*\/$/,/why = 2;/ s#    s->failed = true;#    s->failed = false;#' test_rsst
run M_rsst_boot_absent_trusted_any killed cc_rsst.c 's#  if (pr == CC_PR_ABSENT) {#  if (pr == CC_PR_ABSENT || pr == CC_PR_CORRUPT) {#' test_rsst
run M_rsst_boot_rtc_ignored killed cc_rsst.c '/SET (failure not yet confirmed in flash) or corrupt/,/if (why == 0)/ s#      s->failed = true;#      (void)0;#' test_rsst
run M_rsst_rtc_not_set_before_write killed cc_rsst.c 's#    rtc_rs(hal, CC_RTC_RS_SET); /\* before the flash write (and through a deferral) \*/#    (void)0;#' test_rsst
run M_rsst_rtc_cleared_unconfirmed killed cc_rsst.c 's#  if (s->wfail < 255) s->wfail++;#  if (s->rtc_pending) { rtc_rs(hal, CC_RTC_RS_CLEAR); s->rtc_pending = false; } if (s->wfail < 255) s->wfail++;#' test_rsst
run M_rsst_clear_alone_ends killed cc_rsst.c 's#  s->clear_auth = true;#  s->clear_auth = true; s->failed = false;#' test_rsst
run M_rsst_clear_unconfirmed killed cc_rsst.c 's#      if (s->failed) s->clear_pass = s->clear_auth; /\* the latch drops once stored \*/#      if (s->failed \&\& s->clear_auth) s->failed = false;#' test_rsst
run M_rsst_stray_pass_clears killed cc_rsst.c 's#      if (s->failed) s->clear_pass = s->clear_auth; /\* the latch drops once stored \*/#      if (s->failed) s->clear_pass = true;#' test_rsst
run M_rsst_refail_keeps_auth killed cc_rsst.c '/case CC_RSST_FAIL:/,/break;/ s#      s->clear_auth = false;#      (void)0;#' test_rsst
run M_rsst_no_storage_fault killed cc_rsst.c 's#if (s->wfail >= CC_RSST_WFAIL_MAX \&\& !s->f_storage)#if (0 \&\& s->wfail >= CC_RSST_WFAIL_MAX \&\& !s->f_storage)#' test_rsst
run M_rsst_wfail_max_4 killed ../include/cc/cc_rsst.h 's#define CC_RSST_WFAIL_MAX 3#define CC_RSST_WFAIL_MAX 4#' test_rsst
# round 10 #5: the RTC SET is written synchronously at the FAIL confirmation
run M_r10_5_fail_no_rtc_set killed cc_rsst.c 's#^      rtc_rs(hal, CC_RTC_RS_SET);$#      (void)hal;#' test_rsst
# ---- round 9 #1: a PFB/AC loss on the read after CLR_WDR or after ARM_SET defers (no flag) ----
run M_r9_1_clr_read_loss_ignored killed cc_wdproof.c '/is the newest before the arm decision/,/st_loss/ s#  if (st_loss(\&st)) return enter_wait_ac(w, hal, 0);#  (void)0;#' test_wdproof
run M_r9_1_arm_read_loss_ignored killed cc_wdproof.c '/deferral resumes across it/,/st_loss/ s#  if (st_loss(\&st)) return enter_wait_ac(w, hal, 0);#  (void)0;#' test_wdproof
# ---- round 9 #2: cell admission re-checked at the REQ_M edge of heat_on_master ----
run M_r9_2_edge_admit_unchecked killed cc_core.c 's#  if (c->master != CC_M_PROVING \&\& !c->cell_admit) return true;#  (void)0;#' test_review3
# ---- round 9 #3: HU3 admission needs a current cross-check and 3 consecutive samples ----
run M_r9_3_xc_expiry_ignored killed cc_holdup.c 's#if (h->phase == CC_HU_PH_ADMIT \&\& !h->xc_valid) {#if (h->phase == CC_HU_PH_ADMIT \&\& !h->xc_valid \&\& 0) {#' test_holdup
run M_r9_3_missing_sample_keeps_run killed cc_holdup.c 's#} else if (h->phase == CC_HU_PH_ADMIT \&\& dwell_ok \&\& !sample) {#} else if (h->phase == CC_HU_PH_ADMIT \&\& dwell_ok \&\& !sample \&\& 0) {#' test_holdup
# ---- round 9 #4 / round 10 #4: F_HOLD_TIMER only from a defensible upper bound ----
# the review's hole: charge only observed MODE time (hidden sub-poll charge accuses a healthy timer)
run M_r10_4_ub_observed_only killed cc_core.c 's#  c->mode_ub_ms = (now > c->rst_ms ? now - c->rst_ms : 0) + c->hold_pre_ms;#  (void)now; if (!st_ok || st->ac_fail || st->pf || !st->pfb_ok) c->mode_ub_ms += 10;#' test_review3
run M_r10_4_pre_reset_ignored killed cc_core.c 's#: 0) + c->hold_pre_ms;#: 0);#' test_review3
run M_r10_4_unknown_pre_armed killed cc_core.c 's#c->hold_diag_armed = cold_reset \&\& pre_reset_ms >= 0;#c->hold_diag_armed = cold_reset;#' test_review3
run M_r9_4_boot_uncharged killed cc_core.c 's#  c->mode_ub_ms = (now > c->rst_ms ? now - c->rst_ms : 0) + c->hold_pre_ms;#  (void)now; c->mode_ub_ms = c->hold_pre_ms;#' test_review3
# (M_r9_4_warm_armed and M_r9_4_never_latches retired in round 11: Q-FW-63
# never treats a trip in the first 1.3 s after boot as a fault, every bound
# under 1.0 s lies inside that grace, so the F_HOLD_TIMER latch was removed)
# ---- round 11 Q-FW-63: a trip in the first 1.3 s after boot is never a fault (INFO 121) ----
run M_r11_q63_trip_is_fault killed cc_core.c 's#    c->hold_early_seen = true; /\* not a fault (Q-FW-63) \*/#    c->hold_early_seen = true; c->f_hold_timer = true;#' test_review3
run M_r11_q63_grace_le killed cc_core.c 's#now - c->rst_ms < CC_HOLD_BOOT_GRACE_MS) {#now - c->rst_ms <= CC_HOLD_BOOT_GRACE_MS) {#' test_review3
run M_r11_q63_grace_1290 killed ../include/cc/cc_types.h 's#define CC_HOLD_BOOT_GRACE_MS 1300#define CC_HOLD_BOOT_GRACE_MS 1290#' test_review3
run M_r11_q63_no_record killed cc_core.c 's#    logev(c, CC_LOG_INFO, 121, (int32_t)c->mode_ub_ms);#    (void)0;#' test_review3
# ---- round 11 #1: a FAIL always sets the RTC latch and requests flash; RTC hooks mandatory ----
run M_r11_1_stale_rec_skips_fail killed cc_rsst.c 's#      s->rec = -1; /\* to be stored \*/#      if (s->rec == 1) { break; } s->rec = -1;#' test_rsst
run M_r11_1_fail_keeps_stale_rec killed cc_rsst.c 's#      s->rec = -1; /\* to be stored \*/#      (void)0;#' test_rsst
run M_r11_1_persist_keeps_stale_rec killed cc_rsst.c 's#^  s->rec = -1;$#  (void)0;#' test_rsst
run M_r11_1_no_rtc_ignored killed cc_rsst.c 's#  if (s->no_rtc) return false;#  (void)0;#' test_rsst
run M_r11_1_no_rtc_never_set killed cc_rsst.c 's#s->no_rtc = !(hal->rtc_rs_read \&\& hal->rtc_rs_write);#s->no_rtc = false;#' test_rsst
# ---- round 11 #2: an R_S FAIL opens outputs in every power state, incl. `lost`; runs start only with AC ----
run M_r11_2_drop_off killed cc_core.c 's#  if (c->rs_fail) drop_all_calls(c, CC_R_FAULT);#  (void)0;#' test_review3
run M_r11_2_drop_not_in_lost killed cc_core.c 's#  if (c->rs_fail) drop_all_calls(c, CC_R_FAULT);#  if (c->rs_fail \&\& c->power != CC_POWER_LOST) drop_all_calls(c, CC_R_FAULT);#' test_review3
run M_r11_2_drop_not_in_hold killed cc_core.c 's#  if (c->rs_fail) drop_all_calls(c, CC_R_FAULT);#  if (c->rs_fail \&\& !c->ac_hold) drop_all_calls(c, CC_R_FAULT);#' test_review3
run M_r11_2_input_ignored killed cc_core.c 's#  c->rs_fail = in->rs_fail; /\* round 11 \#2 \*/#  c->rs_fail = false;#' test_review3
run M_r11_2_hom_unsafe_ignores killed cc_core.c 's#  if (c->rs_fail) return true; /\* round 11 \#2: R_S protection failed#  if (0) return true; /* round 11 \#2: R_S protection failed#' test_review3
run M_r11_2_prereq_ignores killed cc_core.c 's#c->gate.k\[ch\].in_k || c->rs_fail) return CC_R_FAULT;#c->gate.k[ch].in_k) return CC_R_FAULT;#' test_review3
run M_r11_2_may_start_in_lost killed cc_core.c 's#return c->power == CC_POWER_OK \&\& !c->ac_hold; }#return !c->ac_hold; }#' test_review3
run M_r11_2_may_start_in_hold killed cc_core.c 's#return c->power == CC_POWER_OK \&\& !c->ac_hold; }#return c->power == CC_POWER_OK; }#' test_review3
# ---- round 11 #3: DU8 pulse request / admission / polarity / execution ----
run M_r11_3_step_sets_rb killed cc_dui.c 's#^  a->pulse_req = true;$#  a->pulse_req = true; a->rb_pending = true;#' test_dui
run M_r11_3_cancel_noop killed cc_dui.c '/^static void pulse_cancel/,/^}/ s#^  a->pulse_req = false;#  (void)0;#' test_dui
run M_r11_3_step_no_cancel killed cc_dui.c '/^bool cc_rearm_step/,/^}/ s#^  pulse_cancel(a);#  (void)0;#' test_dui
run M_r11_3_wd_keeps_request killed cc_dui.c '/^static void wd_expire/,/^}/ s#^  pulse_cancel(a);#  (void)0;#' test_dui
run M_r11_3_deadline_keeps_request killed cc_dui.c 's#  pulse_cancel(a); /\* round 11 \#3: no new pulse#  (void)0; /* round 11 \#3: no new pulse#' test_dui
run M_r11_3_admit_ignores_du5 killed cc_dui.c 's#  if (w->active \&\& !w->bl_en) return false;#  (void)w;#' test_dui
run M_r11_3_admit_no_request killed cc_dui.c '/^bool cc_du_pulse_admit/,/^}/ s#  if (!a->pulse_req) return false;#  (void)a;#' test_dui
run M_r11_3_done_without_request killed cc_dui.c '/^bool cc_rearm_pulse_done/,/^}/ s#  if (!a->pulse_req) return false;#  (void)0;#' test_dui
run M_r11_3_polarity_inverted killed cc_dui.c 's#return !cc_du_bl_en(w, a); }#return cc_du_bl_en(w, a); }#' test_dui
run M_r11_3_late_dropped killed cc_dui.c 's#  if (a->req_late) a->late++;#  (void)0;#' test_dui
run M_r11_3_last_pulse_at_request killed cc_dui.c 's#  a->last_pulse = a->req_at;#  (void)0;#' test_dui
# ---- round 11b #1 (Q-FW-67(b)): a post-WDO HOLD_TRIP inside the boot grace is inconclusive; fresh read after it ----
run M_r11b_1_grace_terminal killed cc_wdproof.c 's#    if (t >= CC_HOLD_BOOT_GRACE_MS) return fail(w, CC_WDF_SELFTEST);#    (void)t; return fail(w, CC_WDF_SELFTEST);#' test_wdproof
run M_r11b_1_eval_after_grace_inconclusive killed cc_wdproof.c 's#    if (t >= CC_HOLD_BOOT_GRACE_MS) return fail(w, CC_WDF_SELFTEST);#    (void)t;#' test_wdproof
run M_r11b_1_eval_grace_gt killed cc_wdproof.c 's#    if (t >= CC_HOLD_BOOT_GRACE_MS) return#    if (t > CC_HOLD_BOOT_GRACE_MS) return#' test_wdproof
run M_r11b_1_poll_early killed cc_wdproof.c 's#    if (now < CC_HOLD_BOOT_GRACE_MS) return w->state;#    (void)0;#' test_wdproof
run M_r11b_1_poll_grace_le killed cc_wdproof.c 's#    if (now < CC_HOLD_BOOT_GRACE_MS) return w->state;#    if (now <= CC_HOLD_BOOT_GRACE_MS) return w->state;#' test_wdproof
run M_r11b_1_poll_passes killed cc_wdproof.c 's#^    w->state = CC_WDP_WAIT_WDO;$#    w->state = CC_WDP_PASS;#' test_wdproof
run M_r11b_1_poll_ignores_trip killed cc_wdproof.c 's#^    if (st.hold_trip) {$#    if (0) {#' test_wdproof
run M_r11b_1_no_marker killed cc_wdproof.c 's#    mk.late = CC_WD_LATE_PENDING;#    mk.late = 0;#' test_wdproof
run M_r11b_1_marker_uncounted killed cc_wdproof.c 's#    mk.attempts = cur.attempts;#    mk.attempts = 0;#' test_wdproof
run M_r11b_1_load_rejects_marker killed cc_wdproof.c 's#a->late > CC_WD_LATE_MAX ||#a->late > 1 ||#' test_wdproof
run M_r11b_1_load_accepts_any killed cc_wdproof.c 's#a->late > CC_WD_LATE_MAX ||#a->late > 200 ||#' test_wdproof
run M_r11b_1_retry_as_unplanned killed cc_wdproof.c 's#    } else if (st.wdt_rst \&\& prev.late == CC_WD_LATE_QUALIFIED) {#    } else if (0) {#' test_wdproof
run M_r11b_1_trip_ignored killed cc_wdproof.c 's#^  if (st.hold_trip) {$#  if (0) {#' test_wdproof
# ---- round 11c #1: HOLD_TRIP classified by its sample's acquisition time, not processing time ----
run M_r11c_1_processing_time killed cc_wdproof.c 's#    const cc_ms_t t = t_st; /\* round 11c \#1#    (void)t_st; const cc_ms_t t = hal->now_ms(hal->ctx); /* round 11c \#1#' test_wdproof
run M_r11c_1_tst_late killed cc_wdproof.c 's#  const cc_ms_t t_st = hal->now_ms(hal->ctx);#  const cc_ms_t t_st = hal->now_ms(hal->ctx) + 20;#' test_wdproof
# ---- round 11c #2: a PENDING grace marker never authorizes a re-arm; only a fresh post-grace read (QUALIFIED) does ----
run M_r11c_2_marker_qualified_at_boot killed cc_wdproof.c 's#    mk.late = CC_WD_LATE_PENDING;#    mk.late = CC_WD_LATE_QUALIFIED;#' test_wdproof
run M_r11c_2_pending_authorizes killed cc_wdproof.c 's#  if (prev.late == CC_WD_LATE_PENDING) return grace_requalify#  if (0) return grace_requalify#' test_wdproof
run M_r11c_2_requalify_uncounted killed cc_wdproof.c '/^static cc_wdp_state_t grace_requalify/,/^}/ s#  w->attempts = (uint8_t)(prev_attempts + 1);#  w->attempts = prev_attempts;#' test_wdproof
run M_r11c_2_requalify_unbounded killed cc_wdproof.c '/^static cc_wdp_state_t grace_requalify/,/^}/ s#  if (w->attempts > CC_WD_MAX_ATTEMPTS) return fail(w, CC_WDF_SELFTEST);#  (void)0;#' test_wdproof
run M_r11c_2_requalify_marks_qualified killed cc_wdproof.c '/^static cc_wdp_state_t grace_requalify/,/^}/ s#store_att_mark(hal, w->attempts, CC_WD_LATE_PENDING)#store_att_mark(hal, w->attempts, CC_WD_LATE_QUALIFIED)#' test_wdproof
run M_r11c_2_requalify_no_wait killed cc_wdproof.c '/^static cc_wdp_state_t grace_requalify/,/^}/ s#  w->state = CC_WDP_WAIT_GRACE;#  w->state = CC_WDP_WAIT_WDO;#' test_wdproof
run M_r11c_2_cold_drops_pending killed cc_wdproof.c 's#store_att_mark(hal, 0, pend ? CC_WD_LATE_PENDING : 0)#store_att_mark(hal, 0, pend ? 0 : 0)#' test_wdproof
run M_r11c_2_pending_as_flag_late killed cc_wdproof.c 's#    if (prev.late == CC_WD_LATE_PENDING) {#    if (0) {#' test_wdproof
run M_r11c_2_no_qualify_write killed cc_wdproof.c 's#    if (!store_att_mark(hal, w->attempts, CC_WD_LATE_QUALIFIED)) return fail(w, CC_WDF_NVS);#    (void)0;#' test_wdproof
run M_r11c_2_qualify_write_ignored killed cc_wdproof.c 's#    if (!store_att_mark(hal, w->attempts, CC_WD_LATE_QUALIFIED)) return#    (void)store_att_mark(hal, w->attempts, CC_WD_LATE_QUALIFIED); if (0) return#' test_wdproof
run M_r11c_2_qualified_uncounted killed cc_wdproof.c 's#store_att_mark(hal, w->attempts, CC_WD_LATE_QUALIFIED)#store_att_mark(hal, 0, CC_WD_LATE_QUALIFIED)#' test_wdproof
run M_r11c_2_load_rejects_qualified killed cc_wdproof.c 's#a->late > CC_WD_LATE_MAX ||#a->late > CC_WD_LATE_PENDING ||#' test_wdproof
# ---- round 11b #2 (lead ruling): R_S FAIL in `lost`: no ordinary NVS write until a flash window ----
run M_r11b_2_persist_ignores_window killed cc_rsst.c 's#  if (!flash_ok) {#  if (!flash_ok \&\& 0) {#' test_rsst test_review3
run M_r11b_2_persist_never_writes killed cc_rsst.c 's#  if (!flash_ok) {#  if (1 || !flash_ok) {#' test_rsst test_review3
run M_r11b_2_window_in_lost killed cc_core.c 's#return !cc_core_holdup_active(c) \&\& !c->ac_hold; }#return !c->ac_hold; }#' test_review3
run M_r11b_2_window_in_shutdown killed cc_core.c 's#return !cc_core_holdup_active(c) \&\& !c->ac_hold; }#return c->power != CC_POWER_LOST \&\& !c->ac_hold; }#' test_review3
run M_r11b_2_window_in_hold killed cc_core.c 's#return !cc_core_holdup_active(c) \&\& !c->ac_hold; }#return !cc_core_holdup_active(c); }#' test_review3
run M_r11b_2_defer_skips_rtc killed cc_rsst.c 's#    rtc_rs(hal, CC_RTC_RS_SET); /\* before the flash write (and through a deferral) \*/#    if (flash_ok) rtc_rs(hal, CC_RTC_RS_SET);#' test_rsst
run M_r11b_2_deferred_flag killed cc_rsst.c 's#    s->deferred = true;#    (void)0;#' test_rsst test_review3
# (main.c's call, cc_rsst_persist(.., cc_core_flash_ok(&s_core)), is port code outside the host build;
# test_review3's rs_ctrl_step mirrors it and is reviewed against it)
# ---- round 9 ruling: 60 Hz only, 50 Hz refused ----
run M_r9_50hz_accepted killed cc_core.c 's#  if (cfg_in->mains_hz != CC_MAINS_HZ) {#  if (cfg_in->mains_hz != CC_MAINS_HZ \&\& cfg_in->mains_hz != 50) {#; s#^  f->mains_hz = 60;#  if (f->mains_hz != 50) f->mains_hz = 60;#' test_review test_review2
run M_r9_50hz_init_runs killed cc_core.c 's#^  f->mains_hz = 60;#  if (f->mains_hz != 50) f->mains_hz = 60;#' test_review
rm -rf "$work/mut" "$work/build"
echo "HARNESS CRASHES (bare, not counted as kills): $ncrash"
if [ "$bad" -ne 0 ]; then
  echo "MUTATION CHECK: MISMATCH"
  exit 1
fi
echo "MUTATION CHECK: all outcomes as expected"
