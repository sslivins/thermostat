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
# Usage: firmware/test/mutation/mut.sh [work-dir]   (not in CI: ~1 min/mutation)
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

# run NAME EXPECT FILE SED SUITES...
run() {
  local name="$1" expect="$2" file="$3" expr="$4"
  shift 4
  rm -rf "$work/mut" "$work/build"
  mkdir -p "$work/mut"
  cp -r "$fw/components" "$fw/test" "$work/mut/"
  sed -i "$expr" "$work/mut/$src/$file"
  if cmp -s "$fw/$src/$file" "$work/mut/$src/$file"; then
    echo "$name: SED DID NOT APPLY"
    bad=1
    return
  fi
  if ! { cmake -S "$work/mut/test/host" -B "$work/build" -G Ninja >/dev/null 2>&1 &&
    cmake --build "$work/build" -j "$(nproc)" >"$work/build.log" 2>&1; }; then
    echo "$name: BUILD FAILED"
    grep -m5 error "$work/build.log"
    bad=1
    return
  fi
  local out fails=0
  for s in "$@"; do
    out="$("$work/build/$s" 2>&1)"
    if grep -q ':FAIL' <<<"$out"; then
      fails=$((fails + 1))
      grep -m3 ':FAIL' <<<"$out" | sed "s/^/  $name: /"
    fi
  done
  local got=survived
  [ "$fails" -gt 0 ] && got=killed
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
  's#if (c->ch\[o\].drv) {#if (0) {#; s#if (!o_ok || c->now#(void)o_ok; if (0 \&\& c->now#; s#^    if (c->cfg.configured\[o\] \&\&$#    if (0 \&\& c->cfg.configured[o] \&\&#; s#c->now < c->ch\[o\].last_end + changeover(c)#0#' \
  test_core test_property

# --- heat_on_master veto re-check during the close ---
run M_hom_close_veto_off killed cc_core.c \
  's#(hom_stop_veto(c) || installer_fault_other(c) || !heat_wanted(c)))#0)#' \
  test_core
run M_hom_cfg_veto_off killed cc_core.c \
  's#if (c->user.control == CC_CONTROL_COMMISSIONING || c->cfg_restart_pending) return true;##' \
  test_core
run M_tctrl_not_latched killed cc_core.c \
  's#c->tc_valid = in->t_ctrl_valid;#c->tc_valid = true;#' \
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
  's#if (!g_busy \&\& c->now - c->daily_last >= CC_OP_DAY_MS) {#if (0) {#' \
  test_core
run M_daily_test_during_call killed cc_core.c \
  's#  if (calling(w) || calling(y) || w->drv || y->drv) return;#  (void)w; (void)y;#' \
  test_core
run M_master_short_qual_off killed cc_core.c \
  's#^  if (c->gate.master_short)$#  if (0)#' \
  test_core
run M_recheck_off killed cc_core.c \
  's#if (ext \&\& c->now - c->recheck_last >= CC_T_RECHECK_MS \&\&#if (0 \&\&#' \
  test_core
run M_recheck_ignores_g_call killed cc_core.c \
  's#(!g_busy || c->now - c->recheck_last >= CC_T_RECHECK_G_MS)#(1)#' \
  test_core

# --- configuration change ---
run M_cfg_restart_pending_ignored killed cc_core.c \
  's#c->user.control != CC_CONTROL_NORMAL || c->cfg_restart_pending || !pw_ok#c->user.control != CC_CONTROL_NORMAL || !pw_ok#; s#if (c->user.control != CC_CONTROL_NORMAL || c->cfg_restart_pending) {#if (c->user.control != CC_CONTROL_NORMAL) {#' \
  test_core

# --- watchdog proof: late flag commit (Q-FW-20) ---
run M_flag_late_after_write_off killed cc_wdproof.c \
  's#if (w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS) return flag_late(w, hal, true);##' \
  test_wdproof
run M_flag_late_boot_off killed cc_wdproof.c \
  's#if (st.wdt_rst \&\& prev.late) {#if (0) {#' \
  test_wdproof

rm -rf "$work/mut" "$work/build"
if [ "$bad" -ne 0 ]; then
  echo "MUTATION CHECK: MISMATCH"
  exit 1
fi
echo "MUTATION CHECK: all outcomes as expected"
