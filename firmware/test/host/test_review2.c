/*
 * Regression tests for the hw-reviewer round-2 findings on 62a3fbf (issue
 * #5, review comment 7635294004). Each test names the finding it covers.
 * Host tests on the simulated board (sim.c): a model of the HAL, not
 * evidence about a board, relay, watchdog part or wiring.
 */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "cc/cc_lastgasp.h"
#include "sim.h"
#include "unity.h"

static sim_t S;
#define C (&S.core)
#define MIN_MS (60 * 1000)

void setUp(void) { memset(&S, 0, sizeof(S)); }
void tearDown(void) {
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_both_high, "REQ_W1 and REQ_Y1 both high");
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_m_without_resv, "REQ_M rose without a verified proof_resv");
}

static bool p_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED; }
static bool p_proving(const sim_t *s) { return s->core.master == CC_M_PROVING; }
static bool p_wd_off(const sim_t *s) { return s->core.wd_off; }
static bool p_w1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_W1]; }
static bool p_y1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_Y1]; }
static bool p_y1_low(const sim_t *s) { return !s->hw.pin[CC_PIN_REQ_Y1]; }
static bool p_resv_held_hom(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.resv_held && s->core.master == CC_M_PROBING;
}
static bool p_one_probe(const sim_t *s) { return s->hw.lift_probes_ok >= 1; }
static bool p_lost(const sim_t *s) { return s->core.power == CC_POWER_LOST; }

static cc_ms_t first_trace(const sim_t *s, cc_pin_t p, bool level, cc_ms_t after) {
  for (unsigned i = 0; i < s->hw.ntrace && i < SIM_LOG_MAX; i++)
    if (s->hw.trace[i].pin == p && s->hw.trace[i].level == level && s->hw.trace[i].t >= after)
      return s->hw.trace[i].t;
  return CC_NEVER;
}
static cc_ms_t log_time(const sim_t *s, cc_log_ev_t ev) {
  for (unsigned i = 0; i < s->hw.nlog && i < SIM_LOG_MAX; i++)
    if (s->hw.log[i].ev == ev) return s->hw.log[i].t;
  return CC_NEVER;
}

/* One sim step whose frame the test edits (time stamps, cross-check). */
typedef void (*frame_mut_t)(cc_sense_frame_t *f, int i);
static void step_with(frame_mut_t mut, int i) {
  S.w.freeze_frame = true; /* sim_step uses S.frame as given */
  S.now += 100;
  sim_build_frame(&S, &S.frame);
  S.now -= 100;
  if (mut) mut(&S.frame, i);
  sim_step(&S);
}

static void heat_closed_w1_on(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_w1_high));
  sim_run_ms(&S, 2000);
}

/* ================================================================ */
/* F2: a late kick forces the software all-off in the same 10 ms tick; no
 * later kick; window time stamps must be plausible and strictly advance. */

/* A frame acquired near the age limit, then a gap: no kick may rely on an
 * acquisition older than CC_CLASS_MAX_AGE_MS (age from the window's own
 * end time, not from its receipt). */
static void test_r2_f2_near_age_then_gap(void) {
  heat_closed_w1_on();
  S.w.frame_age_ms = CC_CLASS_MAX_AGE_MS - 20;
  sim_step(&S);
  const cc_ms_t acq = S.frame.t_end;
  S.w.frame_age_ms = 0;
  S.w.no_frames = true;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_TRUE(S.hw.t_wdi <= acq + CC_CLASS_MAX_AGE_MS);
}

static void test_r2_f2_late_kick_forces_all_off(void) {
  heat_closed_w1_on();
  TEST_ASSERT_TRUE(cc_core_backlight_allowed(C));
  S.hw.nlog = 0;
  S.w.no_frames = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_wd_off));
  const cc_ms_t t_late = log_time(&S, CC_LOG_WD_LATE_OFF);
  TEST_ASSERT_TRUE(t_late != CC_NEVER);
  /* every REQ pin and the backlight fell at the late tick itself */
  for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++) TEST_ASSERT_FALSE(S.hw.pin[p]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_BL_PWM]);
  TEST_ASSERT_EQUAL_INT64(t_late, first_trace(&S, CC_PIN_REQ_W1, false, t_late - 100));
  TEST_ASSERT_EQUAL_INT64(t_late, first_trace(&S, CC_PIN_REQ_M, false, t_late - 100));
  TEST_ASSERT_FALSE(cc_core_backlight_allowed(C));
  /* sense comes back: still no kick and no output until the WDO resets */
  S.w.no_frames = false;
  S.w.freeze_frame = false;
  const unsigned k0 = S.hw.nkicks;
  sim_run_ms(&S, 5000);
  TEST_ASSERT_EQUAL_UINT(k0, S.hw.nkicks);
  for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++) TEST_ASSERT_FALSE(S.hw.pin[p]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_BL_PWM]);
  /* the WDO (modelled) resets the board and control resumes */
  S.hw.wdo_model = true;
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(S.hw.wdo_count > 0);
  TEST_ASSERT_FALSE(C->wd_off);
}

static void mut_inverted(cc_sense_frame_t *f, int i) {
  (void)i;
  const cc_ms_t t = f->t_start;
  f->t_start = f->t_end;
  f->t_end = t;
}
static cc_ms_t g_end0;
static void mut_end_stuck(cc_sense_frame_t *f, int i) {
  /* t_start advances, t_end does not (reordered stamps) */
  if (i == 0) g_end0 = f->t_end;
  f->t_end = g_end0;
}
static void mut_short_window(cc_sense_frame_t *f, int i) {
  (void)i;
  f->t_start = f->t_end - cc_t_win_ms(f->mains_hz) / 2;
}
static void mut_long_window(cc_sense_frame_t *f, int i) {
  (void)i;
  f->t_start = f->t_end - cc_t_win_ms(f->mains_hz) - CC_WIN_LEN_TOL_MS - 1;
}

static void bad_stamps(frame_mut_t mut) {
  heat_closed_w1_on();
  const unsigned k0 = S.hw.nkicks;
  for (int i = 0; i < 20; i++) step_with(mut, i);
  TEST_ASSERT_FALSE(C->have_frame);
  TEST_ASSERT_TRUE(S.hw.nkicks <= k0 + 1); /* at most the kick already due */
  TEST_ASSERT_TRUE(C->wd_off);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
}
static void test_r2_f2_inverted_window(void) { bad_stamps(mut_inverted); }
static void test_r2_f2_end_not_advancing(void) { bad_stamps(mut_end_stuck); }
/* Only the end-advance rule rejects this one: the start advances by 1 ms,
 * the length (T_WIN - 1) is inside the tolerance and the age is 100 ms. */
static cc_ms_t g_start0;
static void mut_end_repeat(cc_sense_frame_t *f, int i) {
  if (i == 0) {
    g_start0 = f->t_start;
    g_end0 = f->t_end;
    return;
  }
  f->t_start = g_start0 + 1;
  f->t_end = g_end0;
}
static void test_r2_f2_end_repeat_in_tolerance(void) {
  heat_closed_w1_on();
  step_with(mut_end_repeat, 0);
  TEST_ASSERT_TRUE(C->win_new);
  step_with(mut_end_repeat, 1);
  TEST_ASSERT_FALSE(C->win_new);
}
static void test_r2_f2_short_window(void) { bad_stamps(mut_short_window); }
static void test_r2_f2_long_window(void) { bad_stamps(mut_long_window); }

/* A window length within the tolerance is accepted (control). */
static void mut_jitter(cc_sense_frame_t *f, int i) { f->t_start -= (i & 1) ? CC_WIN_LEN_TOL_MS : -CC_WIN_LEN_TOL_MS; }
static void test_r2_f2_window_tolerance_accepted(void) {
  heat_closed_w1_on();
  for (int i = 0; i < 30; i++) step_with(mut_jitter, i);
  TEST_ASSERT_TRUE(C->have_frame);
  TEST_ASSERT_FALSE(C->wd_off);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
}

/* The sense cross-check alone (status byte still says AC) is a loss acted
 * on in the step that delivers it. */
static void mut_xcheck(cc_sense_frame_t *f, int i) {
  (void)i;
  f->ac_xcheck_lost = true;
}
static void test_r2_f2_xcheck_loss_same_step(void) {
  heat_closed_w1_on();
  step_with(mut_xcheck, 0);
  TEST_ASSERT_NOT_EQUAL(CC_POWER_OK, C->power);
}

/* ================================================================ */
/* F3: REQ_M high time without a pass never exceeds T_PROOF at 10 ms
 * resolution, whatever the write latency, phase or mains frequency. */

static void m_high_bound(uint16_t hz, cc_ms_t delay, cc_ms_t phase) {
  setUp();
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.cfg.mains_hz = hz;
  sim_reboot(&S, true);
  sim_run_ms(&S, phase); /* shifts the step phase against the edge */
  S.now += phase % 100;
  S.hw.write_delay_ms = delay;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_proving));
  const cc_ms_t rise = first_trace(&S, CC_PIN_REQ_M, true, 0);
  S.w.no_frames = true; /* no proof window ever arrives */
  sim_run_ms(&S, 1000);
  const cc_ms_t fall = first_trace(&S, CC_PIN_REQ_M, false, rise);
  TEST_ASSERT_TRUE(rise != CC_NEVER && fall != CC_NEVER);
  char msg[64];
  snprintf(msg, sizeof(msg), "hz %u delay %lld phase %lld: high %lld ms", hz, (long long)delay, (long long)phase,
           (long long)(fall - rise));
  TEST_ASSERT_TRUE_MESSAGE(fall - rise <= cc_t_proof_ms(hz), msg);
  TEST_ASSERT_TRUE_MESSAGE(cc_t_proof_ms(hz) <= (hz == 50 ? 310 : 270), "T_PROOF bound");
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
}
static void test_r2_f3_m_high_sweep(void) {
  static const uint16_t hz[] = {50, 60};
  static const cc_ms_t delay[] = {0, 30, 60, 90, 150};
  static const cc_ms_t phase[] = {0, 30, 70};
  for (unsigned a = 0; a < 2; a++)
    for (unsigned b = 0; b < 5; b++)
      for (unsigned d = 0; d < 3; d++) m_high_bound(hz[a], delay[b], phase[d]);
}

/* NO_AC on V_AC after the blank is p1: never a pass. Q-FW-48 (lead
 * ruling): the proof is inconclusive, not failed: outputs safe, no
 * proof_hold, the attempt not counted. */
static void test_r2_f3_no_ac_after_blank_aborts(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_proving));
  S.w.v_ac = CC_V_AC_NO_AC - 1.0f;
  sim_run_ms(&S, 500);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_TRUE(C->ll_wait);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROOF_ROW, 120));
}

/* NO_AC after the blank with no proof window at all (the proof table never
 * runs): still p1 / inconclusive, not an incomplete proof at T_PROOF. */
static void test_r2_f3_no_ac_no_window_aborts(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_proving));
  S.w.v_ac = CC_V_AC_NO_AC - 1.0f;
  S.w.no_frames = true;
  sim_run_ms(&S, 500);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_TRUE(C->ll_wait);
}

/* Round 2 F3 / round 1 F3 layer: the wd_off latch (F2) now also stops an
 * ARM_SET once a stuck REQ pin has cost a kick, which shadows the
 * read-back gate for a pin stuck from boot. The gate still decides in the
 * window before the kick goes late: a pin that sticks just before
 * BOOT_HOLD ends must not get an ARM_SET pulse. Control (stuck = false):
 * the pulse does come in the same span. */
static void pin_sticks_at_boot_hold_end(bool stuck) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  sim_run_ms(&S, CC_BOOT_HOLD_MS - 500);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_FALSE(C->wd_off);
  S.hw.pin_stuck_high[CC_PIN_REQ_G] = stuck;
  sim_run_ms(&S, 3000);
  if (stuck) {
    TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
    TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  } else {
    TEST_ASSERT_TRUE(S.hw.pulses[CC_PIN_ARM_SET] > 0);
  }
}
static void test_r2_f3_pin_sticks_at_boot_hold_end(void) { pin_sticks_at_boot_hold_end(true); }
static void test_r2_f3_pin_sticks_control(void) { pin_sticks_at_boot_hold_end(false); }

/* read_pin is REQUIRED: without it the core never sets ARM or raises REQ_M. */
static void test_r2_f3_no_read_pin_fails_closed(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.hal.read_pin = NULL;
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->hal_incomplete);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_HAL_INCOMPLETE, 0) || C->hal_incomplete);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_FALSE(C->readback_ok); /* the pin_rd layer: never verified */
  TEST_ASSERT_FALSE(C->qualified);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++) TEST_ASSERT_FALSE(S.hw.pin[p]);
}

/* heat_on_master: demand withdrawn between the reservation write and the
 * edge: the reservation is withdrawn, no edge, the attempt is not spent. */
static void hom_setup(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_W1] = CC_CLS_FULL;
  cc_gate_rec_t g;
  memset(&g, 0, sizeof(g));
  g.ph_auto_lift_op = -1;
  g.k[CC_W1].in_k = 1;
  g.k[CC_W1].kind = CC_CK_STUCK_ON;
  g.k[CC_W1].cls = CC_CLS_FULL;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof(g)));
  sim_reboot(&S, true);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
}
static void test_r2_f3_hom_withdrawn_after_reservation(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_resv_held_hom));
  const uint32_t att = C->proof_attempt;
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  sim_step(&S);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_FALSE(C->resv_held);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_RESV_WITHDRAWN, CC_LOG_RESV_WITHDRAWN) ||
                   log_time(&S, CC_LOG_RESV_WITHDRAWN) != CC_NEVER);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  TEST_ASSERT_EQUAL_UINT32(att - 1, C->proof_attempt);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
}

/* Round 2 F4: a core reset after the phase-1 reservation write, before any
 * edge: the record found at boot is read as an interrupted proof (the safe
 * reading), the reservation is erased and no REQ_M edge is made this boot
 * until the hold is lifted. */
static void test_r2_f4_reset_after_resv_write(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.hw.drop_arm_on_write = false;
  bool held = false;
  for (int i = 0; i < 3 * 60 * 10 && !held; i++) {
    sim_step(&S);
    held = C->resv_held && C->master == CC_M_PROBING;
  }
  TEST_ASSERT_TRUE(held);
  TEST_ASSERT_TRUE(sim_resv_present(&S));
  const unsigned rises = S.hw.m_rises;
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  sim_run_ms(&S, 2 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(rises, S.hw.m_rises);
}

/* ARM lost between the reservation write and the edge (phase 2 re-reads
 * the status): withdrawn, no edge. */
static void test_r2_f3_arm_lost_after_reservation(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.hw.drop_arm_on_write = false;
  bool held = false;
  for (int i = 0; i < 3 * 60 * 10 && !held; i++) {
    sim_step(&S);
    held = C->resv_held && C->master == CC_M_PROBING;
  }
  TEST_ASSERT_TRUE(held);
  S.hw.arm = false;
  sim_step(&S);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_FALSE(C->resv_held);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
}

/* ================================================================ */
/* F5: a read-back or reference fault inside the proof blank is never a
 * pass. */

static void blank_fault(int kind) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_proving));
  /* REQ_M rose at this step: the next window starts inside T_BLANK */
  TEST_ASSERT_EQUAL(CC_M_PROVING, C->master);
  const cc_ms_t o0 = C->ch[CC_Y1].origin;
  TEST_ASSERT_TRUE(o0 < S.now);
  if (kind == 1) S.w.f_sense_ref = true;
  if (kind == 2) S.hw.pin_stuck_high[CC_PIN_REQ_G] = true; /* a read-back mismatch */
  if (kind == 3) S.w.v_ac = CC_V_AC_NO_AC - 1.0f;           /* published NO_AC */
  sim_step(&S);
  TEST_ASSERT_TRUE(S.frame.t_start < C->cl_t0 + cc_t_blank_ms(C->cfg.mains_hz));
  if (kind == 0) {
    /* control: a genuine blank between trusted not_energised readings */
    TEST_ASSERT_TRUE(C->ch[CC_Y1].origin_bridge);
    TEST_ASSERT_EQUAL_INT64(o0, C->ch[CC_Y1].origin);
    return;
  }
  /* the untrusted reading is a possible energisation: the restart
   * not-before boundary is counted from this step */
  TEST_ASSERT_EQUAL_INT64(S.now, C->ch[CC_Y1].origin);
  TEST_ASSERT_FALSE(C->ch[CC_Y1].origin_bridge);
}
static void test_r2_f5_blank_control(void) { blank_fault(0); }
static void test_r2_f5_ref_fault_in_blank(void) { blank_fault(1); }
static void test_r2_f5_readback_fault_in_blank(void) { blank_fault(2); }
static void test_r2_f5_no_ac_in_proof(void) { blank_fault(3); }

/* ================================================================ */
/* F7: the lift is recorded only when the gate write lands. */

static void test_r2_f7_lift_flush_fail_keeps_hold(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_proving));
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_TRUE(sim_run_until(&S, 40 * MIN_MS, p_one_probe));
  S.hw.fail_writes = 1000000; /* every write fails from here */
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_RELEASED, 100));
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  /* the next boot still finds proof_hold */
  S.hw.fail_writes = 0;
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
}

/* ================================================================ */
/* F8: a fan we do not drive that becomes unconfirmed stops Y1. */

static void test_r2_f8_undriven_fan_unconfirmed_stops_y1(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  S.w.ext[CC_G] = true;
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  sim_run_ms(&S, 5000);
  S.w.force_amb[CC_G] = true; /* the fan's terminal reads ambiguous */
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_y1_low));
  TEST_ASSERT_EQUAL(CC_MO_PROTECTIVE_STOP, C->ch[CC_Y1].mo_cause);
}

/* ================================================================ */
/* F9: a daily test whose gate write fails is not recorded as done, even
 * with the counters record writable, and is still due after a reset. */

static bool p_check(const sim_t *s) { return s->core.master == CC_M_CHECK; }
static bool p_not_check(const sim_t *s) { return s->core.master != CC_M_CHECK; }

static void test_r2_f9_daily_gate_write_fails(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.master_short = true; /* the daily test finds F_MASTER_SHORT: a gate commit */
  sim_run_ms(&S, MIN_MS);
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  const int64_t last0 = C->daily_last_op;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  const int64_t op_chk = cc_core_op_time(C);
  S.hw.fail_writes = 1; /* the gate flush fails; the counters write would land */
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_EQUAL_INT(0, S.hw.fail_writes); /* the failed write was the gate's */
  TEST_ASSERT_TRUE(C->daily_last_op == last0);
  TEST_ASSERT_TRUE(C->daily_retry_at != CC_NEVER);
  /* reset: neither the fault nor a "done" timestamp landed; no persisted
   * daily stamp is at or after this test (the test is not recorded done) */
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->daily_last_op < op_chk);
  /* (the gate itself may land on a later flush retry; that is not a
   * "done" record and does not advance the daily stamp) */
}

/* The daily verdict needs a window acquired inside the 1 s bound: a frame
 * ending just after the deadline is not evidence. */
static void mut_late_end(cc_sense_frame_t *f, int i) {
  (void)i;
  f->t_end = S.core.chk_t0 + CC_DAILY_TEST_MS + 10;
  f->t_start = f->t_end - cc_t_win_ms(f->mains_hz);
}
static void test_r2_f9_daily_frame_after_deadline(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.master_short = true;
  sim_run_ms(&S, MIN_MS);
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  const cc_ms_t t0 = C->chk_t0;
  S.w.force_rho = true; /* fresh windows, no readable rho: no verdict yet */
  S.w.rho_pos = S.w.rho_neg = CC_RHO_X;
  while (S.now + 100 < t0 + CC_DAILY_TEST_MS) sim_step(&S);
  TEST_ASSERT_EQUAL(CC_M_CHECK, C->master);
  S.w.force_rho = false;
  S.now += 15; /* this step runs 15 ms past the deadline */
  step_with(mut_late_end, 0);
  TEST_ASSERT_NOT_EQUAL(CC_M_CHECK, C->master);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.master_short); /* no verdict from that frame */
  TEST_ASSERT_TRUE(C->daily_retry_at != CC_NEVER);
}

/* ================================================================ */
/* F10: no close before BOOT_HOLD whatever the close type. */

static void test_r2_f10_early_cfg_change_no_y1_holds_boot(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT); /* no Y1: no admission wait */
  const cc_ms_t boot = S.now;
  sim_run_ms(&S, 5000);
  S.cfg.frost_sp = (cc_c10_t)(S.cfg.frost_sp + 10);
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  /* Round 3: the edge gate (close_gates_ok) also holds BOOT_HOLD, so the
   * REQ_M rise alone no longer shows the master_step floor. "Nothing is
   * driven before BOOT_HOLD" covers ARM_SET and the probe too: sample every
   * step until the hold ends. */
  const unsigned arm0 = S.hw.pulses[CC_PIN_ARM_SET];
  while (S.now - boot < CC_BOOT_HOLD_MS - 100) {
    sim_run_ms(&S, 100);
    TEST_ASSERT_EQUAL_UINT(arm0, S.hw.pulses[CC_PIN_ARM_SET]);
    TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  }
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_closed));
  const cc_ms_t rise = first_trace(&S, CC_PIN_REQ_M, true, 0);
  TEST_ASSERT_TRUE(rise != CC_NEVER);
  TEST_ASSERT_TRUE(rise - boot >= CC_BOOT_HOLD_MS);
}

/* A mains_hz change staged during a proof is installed at the start of the
 * first clean step, before that step's window is judged: an old-frequency
 * window delivered on that exact step is not accepted. */
static void test_r2_f10_staged_hz_exact_step(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_proving));
  S.cfg.mains_hz = 50;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  TEST_ASSERT_TRUE(C->cfg_next_valid);
  TEST_ASSERT_EQUAL_UINT16(60, C->cfg.mains_hz);
  S.w.sense_hz = 60; /* the sense task is still at 60 Hz */
  int n = 0;
  while (C->cfg.mains_hz != 50 && n++ < 100) {
    const cc_ms_t ws = C->last_window_t_start;
    sim_step(&S);
    if (C->cfg.mains_hz == 50) {
      /* the step that installed 50 Hz did not accept its 60 Hz window */
      TEST_ASSERT_EQUAL_INT64(ws, C->last_window_t_start);
    }
  }
  TEST_ASSERT_EQUAL_UINT16(50, C->cfg.mains_hz);
}

static void test_r2_f10_dc_injected_from_low(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.v_ac = CC_V_AC_LOW_ENTER - 0.5f;
  sim_run_ms(&S, 30 * 1000);
  TEST_ASSERT_EQUAL(CC_POWER_LOW, C->power);
  S.cfg.dc_injected = true;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_DC_INJECTED, C->power);
}

static void test_r2_f10_dc_injected_while_lost(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  S.cfg.dc_injected = true;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power); /* the loss is resolved first */
  S.w.ac_fail = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_EQUAL(CC_POWER_DC_INJECTED, C->power);
}

/* ================================================================ */
/* F12: a Y1 start is charged durably before the edge; a failed write
 * means no start. */

static void test_r2_f12_counters_write_fail_no_y1_edge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  const uint32_t n0 = C->y1_nstarts;
  S.hw.fail_writes = 1000000;
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  sim_run_ms(&S, 2 * MIN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL_UINT32(n0, C->y1_nstarts);
  TEST_ASSERT_TRUE(log_time(&S, CC_LOG_Y1_CHARGE_FAIL) != CC_NEVER);
  S.hw.fail_writes = 0;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_y1_high));
  TEST_ASSERT_EQUAL_UINT32(n0 + 1, C->y1_nstarts);
}

/* A reset right at the Y1 edge: the start is already in NVS. */
static void test_r2_f12_reset_at_edge_keeps_charge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_y1_high));
  const uint32_t n = C->y1_nstarts;
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT32(n, C->y1_nstarts);
}

/* ================================================================ */
/* F13: the snapshot enforces the 10 ms cadence: compressed, gapped or
 * jittered-beyond-tolerance means never become V0 or RING_VALID. */

static void ring_from(cc_vring_t *r, const cc_ms_t *t, unsigned n, float v) {
  cc_vring_init(r);
  for (unsigned i = 0; i < n; i++) cc_vring_push_at(r, t[i], v + 0.001f * (float)i, true);
}
static void test_r2_f13_cadence_ok(void) {
  cc_ms_t t[10];
  for (int i = 0; i < 10; i++) t[i] = 1000 + 10 * i; /* ends 1000..1090 */
  cc_vring_t r, o;
  ring_from(&r, t, 10, 2.40f);
  cc_vring_snapshot_before(&r, 1095, &o); /* edge 5 ms after the newest end */
  TEST_ASSERT_TRUE(cc_vring_valid(&o));
  float v0;
  TEST_ASSERT_TRUE(cc_vring_v0(&o, &v0));
  /* round 3 F9: V0 = max of the two means bracketing 50-60 ms (slots 4, 5) */
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 2.40f + 0.001f * 5, v0);
}
static void test_r2_f13_compressed(void) {
  cc_ms_t t[10];
  for (int i = 0; i < 10; i++) t[i] = 1000 + 5 * i; /* 5 ms cadence */
  cc_vring_t r, o;
  ring_from(&r, t, 10, 2.40f);
  cc_vring_snapshot_before(&r, 1046, &o);
  TEST_ASSERT_FALSE(cc_vring_valid(&o));
  float v0;
  TEST_ASSERT_FALSE(cc_vring_v0(&o, &v0));
  /* the energy branch: no ring -> the conservative no-history V0 */
  cc_lg_params_t p;
  cc_lg_params(cc_vring_valid(&o), 2.40f, 15.0f, 25.0f, true, &p);
  TEST_ASSERT_FALSE(p.ring_valid);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, CC_LG_V0_NO_HISTORY, p.v0_hi);
}
static void test_r2_f13_gapped(void) {
  cc_ms_t t[10];
  for (int i = 0; i < 10; i++) t[i] = 1000 + 10 * i + (i >= 7 ? 30 : 0); /* a 30 ms hole */
  cc_vring_t r, o;
  ring_from(&r, t, 10, 2.40f);
  cc_vring_snapshot_before(&r, t[9] + 5, &o);
  TEST_ASSERT_FALSE(cc_vring_valid(&o));
}
static void test_r2_f13_jitter(void) {
  cc_ms_t t[10];
  for (int i = 0; i < 10; i++) t[i] = 1000 + 10 * i;
  cc_vring_t r, o;
  t[6] += CC_VRING_TOL_MS; /* within tolerance */
  ring_from(&r, t, 10, 2.40f);
  cc_vring_snapshot_before(&r, t[9] + 5, &o);
  TEST_ASSERT_TRUE(cc_vring_valid(&o));
  t[6] += 2; /* beyond */
  ring_from(&r, t, 10, 2.40f);
  cc_vring_snapshot_before(&r, t[9] + 5, &o);
  TEST_ASSERT_FALSE(cc_vring_valid(&o));
}
static void test_r2_f13_stale_newest(void) {
  cc_ms_t t[10];
  for (int i = 0; i < 10; i++) t[i] = 1000 + 10 * i;
  cc_vring_t r, o;
  ring_from(&r, t, 10, 2.40f);
  /* the newest mean ended 30 ms before the edge: the slice is not 0-60 ms */
  cc_vring_snapshot_before(&r, t[9] + 30, &o);
  TEST_ASSERT_FALSE(cc_vring_valid(&o));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_r2_f2_near_age_then_gap);
  RUN_TEST(test_r2_f2_late_kick_forces_all_off);
  RUN_TEST(test_r2_f2_inverted_window);
  RUN_TEST(test_r2_f2_end_not_advancing);
  RUN_TEST(test_r2_f2_end_repeat_in_tolerance);
  RUN_TEST(test_r2_f2_short_window);
  RUN_TEST(test_r2_f2_long_window);
  RUN_TEST(test_r2_f2_window_tolerance_accepted);
  RUN_TEST(test_r2_f2_xcheck_loss_same_step);
  RUN_TEST(test_r2_f3_m_high_sweep);
  RUN_TEST(test_r2_f3_no_ac_after_blank_aborts);
  RUN_TEST(test_r2_f3_no_ac_no_window_aborts);
  RUN_TEST(test_r2_f3_no_read_pin_fails_closed);
  RUN_TEST(test_r2_f3_pin_sticks_at_boot_hold_end);
  RUN_TEST(test_r2_f3_pin_sticks_control);
  RUN_TEST(test_r2_f3_hom_withdrawn_after_reservation);
  RUN_TEST(test_r2_f3_arm_lost_after_reservation);
  RUN_TEST(test_r2_f4_reset_after_resv_write);
  RUN_TEST(test_r2_f5_blank_control);
  RUN_TEST(test_r2_f5_ref_fault_in_blank);
  RUN_TEST(test_r2_f5_readback_fault_in_blank);
  RUN_TEST(test_r2_f5_no_ac_in_proof);
  RUN_TEST(test_r2_f7_lift_flush_fail_keeps_hold);
  RUN_TEST(test_r2_f8_undriven_fan_unconfirmed_stops_y1);
  RUN_TEST(test_r2_f9_daily_gate_write_fails);
  RUN_TEST(test_r2_f9_daily_frame_after_deadline);
  RUN_TEST(test_r2_f10_early_cfg_change_no_y1_holds_boot);
  RUN_TEST(test_r2_f10_staged_hz_exact_step);
  RUN_TEST(test_r2_f10_dc_injected_from_low);
  RUN_TEST(test_r2_f10_dc_injected_while_lost);
  RUN_TEST(test_r2_f12_counters_write_fail_no_y1_edge);
  RUN_TEST(test_r2_f12_reset_at_edge_keeps_charge);
  RUN_TEST(test_r2_f13_cadence_ok);
  RUN_TEST(test_r2_f13_compressed);
  RUN_TEST(test_r2_f13_gapped);
  RUN_TEST(test_r2_f13_jitter);
  RUN_TEST(test_r2_f13_stale_newest);
  return UNITY_END();
}
