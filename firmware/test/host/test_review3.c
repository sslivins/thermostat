/*
 * Regression tests for the hw-reviewer round-3 findings on 3b4b297 (issue
 * #5, review comment 7636818416; lead rulings 7636832039). Each test names
 * the finding it covers. Host tests on the simulated board (sim.c): a model
 * of the HAL, not evidence about a board, relay, watchdog part or wiring.
 */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "cc/cc_lastgasp.h"
#include "cc/cc_rsst.h"
#include "sim.h"
#include "unity.h"

static sim_t S;
static cc_wdp_t W;
#define C (&S.core)
#define MIN_MS (60 * 1000)
#define CHECK_NO_WINDOW_MS 1000 /* cc_core.c CC_CHECK_NO_WINDOW_MS (§2.3.2 row 7) */
#define CHECK_AMB_MAX_MS 2300   /* cc_core.c CC_CHECK_AMB_MAX_MS (T_AMB path B ceiling) */

void setUp(void) {
  memset(&S, 0, sizeof(S));
  memset(&W, 0, sizeof(W));
}
void tearDown(void) {
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_both_high, "REQ_W1 and REQ_Y1 both high");
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_m_without_resv, "REQ_M rose without a verified proof_resv");
}

static bool p_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED; }
static bool p_closed_any(const sim_t *s) {
  return s->core.master == CC_M_CLOSED || s->core.master == CC_M_CLOSED_HOM;
}
static bool p_proving(const sim_t *s) { return s->core.master == CC_M_PROVING; }
static bool p_probing_no_resv(const sim_t *s) { return s->core.master == CC_M_PROBING && !s->core.resv_held; }
static bool p_w1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_W1]; }
static bool p_y1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_Y1]; }
static bool p_g_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_G]; }
static bool p_lost(const sim_t *s) { return s->core.power == CC_POWER_LOST; }
static bool p_check(const sim_t *s) { return s->core.master == CC_M_CHECK; }
static bool p_not_check(const sim_t *s) { return s->core.master != CC_M_CHECK; }
static bool p_not_closed_any(const sim_t *s) { return !p_closed_any(s); }
static bool p_w1_external(const sim_t *s) { return s->core.ch[CC_W1].external; }
static bool p_resv_held_hom(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.resv_held && s->core.master == CC_M_PROBING;
}

static void dump(const char *tag) {
  printf("[%s] t=%lld master=%d ctype=%d resv=%d power=%d hold_trip=%d arm=%d ph=%d cause=%d inst=%d m_rises=%u\n",
         tag, (long long)S.now, C->master, C->ctype, C->resv_held, C->power, S.hw.hold_trip, S.hw.arm,
         C->gate.proof_hold, C->gate.ph_cause, C->gate.ph_installer_only, S.hw.m_rises);
}
static bool run_until_d(cc_ms_t to, bool (*p)(const sim_t *), const char *tag) {
  const bool ok = sim_run_until(&S, to, p);
  if (!ok) dump(tag);
  return ok;
}

static cc_ms_t first_trace(const sim_t *s, cc_pin_t p, bool level, cc_ms_t after) {
  for (unsigned i = 0; i < s->hw.ntrace && i < SIM_LOG_MAX; i++)
    if (s->hw.trace[i].pin == p && s->hw.trace[i].level == level && s->hw.trace[i].t >= after)
      return s->hw.trace[i].t;
  return CC_NEVER;
}
static unsigned log_count(const sim_t *s, cc_log_ev_t ev, int32_t a) {
  unsigned n = 0;
  for (unsigned i = 0; i < s->hw.nlog && i < SIM_LOG_MAX; i++)
    if (s->hw.log[i].ev == ev && s->hw.log[i].a == a) n++;
  return n;
}
static cc_ms_t log_time_a(const sim_t *s, cc_log_ev_t ev, int32_t a) {
  for (unsigned i = 0; i < s->hw.nlog && i < SIM_LOG_MAX; i++)
    if (s->hw.log[i].ev == ev && s->hw.log[i].a == a) return s->hw.log[i].t;
  return CC_NEVER;
}

typedef void (*frame_mut_t)(cc_sense_frame_t *f, int i);
static void step_with(frame_mut_t mut, int i) {
  S.w.freeze_frame = true; /* sim_step uses S.frame as given */
  S.now += 100;
  sim_build_frame(&S, &S.frame);
  S.now -= 100;
  if (mut) mut(&S.frame, i);
  sim_step(&S);
}

static void heat_closed_w1_on(cc_fan_t fan) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, fan);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_w1_high));
  sim_run_ms(&S, 2000);
}

/* ================================================================ */
/* F1: the kick's "status byte read this tick" and "REQ read-back matches"
 * are taken fresh at the kick, not from the last control step. A fault that
 * appears between the step and the kick withholds that kick. */

static void kick_fresh(int fault) {
  heat_closed_w1_on(CC_FAN_AUTO);
  /* stop just after a step, 900-1000 ms after the last kick: the next kick
   * is due within the manual ticks below */
  for (int i = 0; i < 100; i++) {
    const cc_ms_t since = S.now - S.hw.t_wdi;
    if (since >= 900 && since < 1000) break;
    sim_step(&S);
  }
  const cc_ms_t since = S.now - S.hw.t_wdi;
  TEST_ASSERT_TRUE(since >= 900 && since < 1000);
  TEST_ASSERT_TRUE(cc_core_kick_checks_ok(C, S.now)); /* the cached step was clean */
  switch (fault) {
    case 1: S.hw.pin_stuck_high[CC_PIN_REQ_G] = true; break; /* read-back mismatch */
    case 2: S.hw.pin[CC_PIN_REQ_M] = false; break;           /* REQ_M commanded high, reads low */
    case 3: S.w.status_fail = true; break;                   /* status byte unreadable */
    default: break;
  }
  const unsigned k0 = S.hw.nkicks;
  for (int i = 0; i < 15; i++) {
    S.now += 10;
    cc_core_tick10(C, S.now, 2.45f, true);
  }
  if (fault) TEST_ASSERT_EQUAL_UINT_MESSAGE(k0, S.hw.nkicks, "kick despite a fault since the last step");
  else TEST_ASSERT_TRUE_MESSAGE(S.hw.nkicks > k0, "control: the kick is made");
  S.hw.pin[CC_PIN_REQ_M] = S.core.m_cmd; /* leave the pin model consistent */
}
static void test_r3_f1_kick_control(void) { kick_fresh(0); }
static void test_r3_f1_kick_pin_stuck_since_step(void) { kick_fresh(1); }
static void test_r3_f1_kick_m_dropped_since_step(void) { kick_fresh(2); }
static void test_r3_f1_kick_status_fail_since_step(void) { kick_fresh(3); }

/* ================================================================ */
/* F2: every close gate and prerequisite is re-checked at the edge; the
 * proof ends at once on a step-2 fault or read-back loss; REQ_M high
 * without a pass is bounded by T_PROOF for off-grid edges. */

static bool p_acret_resv(const sim_t *s) {
  return s->core.ctype == CC_CT_AC_RETURN && s->core.resv_held && s->core.master == CC_M_PROBING &&
         !s->hw.hold_trip;
}
/* ac_return needs V_AC >= 19.2 VAC with power ok at the edge, not only at
 * the probe: V_AC sags to 19.0 (above LOW_ENTER, so power stays ok) between
 * the reservation and the edge. */
static void ac_return_edge(bool sag) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.hw.arm = false; /* ARM lost with the device up: re-admits as ac_return (round 1 F8) */
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_acret_resv, "f2 acret"));
  const unsigned r0 = S.hw.m_rises;
  if (sag) S.w.v_ac = 19.0f;
  sim_step(&S);
  sim_step(&S);
  if (sag) {
    TEST_ASSERT_EQUAL_UINT(r0, S.hw.m_rises);
    TEST_ASSERT_FALSE(C->resv_held);
    TEST_ASSERT_FALSE(sim_resv_present(&S));
    TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  } else {
    TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_closed));
    TEST_ASSERT_TRUE(S.hw.m_rises > r0);
  }
}
static void test_r3_f2_ac_return_prereq_at_edge(void) { ac_return_edge(true); }
static void test_r3_f2_ac_return_control(void) { ac_return_edge(false); }

/* LOCKOUT_BOTH during the proof is an E5/E6 gate: REQ_M low at once, no pass. */
static void test_r3_f2_lockout_in_proof_aborts(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "f7 proving"));
  S.hw.lockout_sticky = true;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_NOT_EQUAL(CC_M_PROVING, C->master);
}

/* A REQ pin that stops reading back during the proof ends it (p1 abort). */
static void test_r3_f2_readback_loss_in_proof_aborts(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "f7 proving"));
  S.hw.pin_stuck_high[CC_PIN_REQ_G] = true;
  sim_run_ms(&S, 400); /* longer than T_PROOF */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_ABORT, C->gate.ph_cause);
}

/* A probe window taken with V_AC below NO_AC is no evidence: no row and no
 * reservation is taken from it. */
static void test_r3_f2_probe_skips_no_ac_window(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_probing_no_resv));
  S.hw.nlog = 0;
  S.w.v_ac = 14.0f; /* below NO_AC (14.5, LOWPK); AC_FAIL not set */
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, log_count(&S, CC_LOG_PROBE_RAW, 310));
  TEST_ASSERT_FALSE(C->resv_held);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  /* control: with V_AC back the probe proceeds */
  S.w.v_ac = 24.0f;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
}

/* REQ_M high without a pass never exceeds T_PROOF, with the control step
 * off the fast-tick grid (skew 0-9 ms), slow flash and both frequencies. */
static void m_cut_bound(uint16_t hz, cc_ms_t skew, cc_ms_t delay) {
  setUp();
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.cfg.mains_hz = hz;
  sim_reboot(&S, true);
  S.w.step_skew_ms = skew;
  S.hw.write_delay_ms = delay;
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "f7 proving"));
  const cc_ms_t rise = first_trace(&S, CC_PIN_REQ_M, true, 0);
  S.w.no_frames = true; /* no proof window ever arrives */
  sim_run_ms(&S, 1000);
  const cc_ms_t fall = first_trace(&S, CC_PIN_REQ_M, false, rise);
  TEST_ASSERT_TRUE(rise != CC_NEVER && fall != CC_NEVER);
  char msg[96];
  snprintf(msg, sizeof(msg), "hz %u skew %lld delay %lld: high %lld ms (T_PROOF %lld)", hz, (long long)skew,
           (long long)delay, (long long)(fall - rise), (long long)cc_t_proof_ms(hz));
  TEST_ASSERT_TRUE_MESSAGE(fall - rise <= cc_t_proof_ms(hz), msg);
  TEST_ASSERT_TRUE_MESSAGE(fall - rise > cc_t_proof_ms(hz) - CC_TICK10_MS, msg); /* cut at the last tick, not early */
  TEST_ASSERT_TRUE_MESSAGE(cc_t_proof_ms(hz) <= (hz == 50 ? 310 : 270), "T_PROOF bound");
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.viol_both_high);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.viol_m_without_resv);
}
static void test_r3_f2_m_cut_off_grid_sweep(void) {
  static const uint16_t hz[] = {60}; /* 60 Hz only (round 9) */
  static const cc_ms_t delay[] = {3, 7, 13};
  for (unsigned a = 0; a < sizeof hz / sizeof hz[0]; a++)
    for (cc_ms_t skew = 0; skew < CC_TICK10_MS; skew++)
      for (unsigned d = 0; d < 3; d++) m_cut_bound(hz[a], skew, delay[d]);
}

/* ================================================================ */
/* F3: a mask change found under a held reservation is durable as
 * installer-only before anything is erased, whatever write or reset fault
 * hits the R4 sequence. */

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

/* kind: 0 fail 1 write; 1/2 tear write 1/2; 3/4 reset after write 1/2;
 * 5 reset after the erase; 6 both writes fail, reset at once (residual);
 * 7 both writes fail, no reset (orphan erased once a later flush lands) */
static void r4_fault(int kind) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_resv_held_hom));
  S.w.short_cls[CC_W1] = -1; /* the stuck W1 switch no longer reads: mask changed (R4) */
  switch (kind) {
    case 0: S.hw.fail_writes = 1; break;
    case 1: S.hw.tear_write = 1; break;
    case 2: S.hw.tear_write = 2; break;
    case 3: S.hw.reset_after_writes = 1; break;
    case 4: S.hw.reset_after_writes = 2; break;
    case 5: S.hw.reset_after_erases = 1; break;
    case 6:
    case 7: S.hw.fail_writes = 2; break;
    default: break;
  }
  for (int i = 0; i < 50 && C->master == CC_M_PROBING; i++) sim_step(&S);
  TEST_ASSERT_NOT_EQUAL(CC_M_PROBING, C->master);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  if (!C->gate.ph_installer_only) dump("r4");
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only); /* RAM: this session */
  if (kind == 7) {
    TEST_ASSERT_TRUE(C->resv_orphan);
    TEST_ASSERT_TRUE(sim_resv_present(&S)); /* kept: the gate did not land */
    sim_run_ms(&S, 2 * MIN_MS);
    TEST_ASSERT_FALSE(C->resv_orphan);
    TEST_ASSERT_FALSE(sim_resv_present(&S)); /* erased after the gate landed */
  }
  S.hw.fail_writes = 0;
  S.hw.tear_write = 0;
  S.hw.reset_after_writes = 0;
  S.hw.reset_after_erases = 0;
  S.hw.power_cut = false;
  S.w.short_cls[CC_W1] = CC_CLS_FULL; /* the old mask reappears */
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  if (kind == 6) {
    /* round 4 Q1 (lead ruling): both R4 writes failed cleanly and a reset
     * followed. Nothing records r4, but the reservation is for a masked
     * proof with no readable outcome: installer-only, cause interrupted. */
    TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  } else {
    /* Round 4: since Q1 every r4 reservation is masked (r4 needs K != {}),
     * so installer-only alone no longer shows the F3 record was read. The
     * cause does: whichever R4 write landed, boot reports mask_changed. */
    TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_MASK_CHANGED, C->gate.ph_cause);
  }
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  const unsigned r0 = S.hw.m_rises;
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(r0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  S.w.short_cls[CC_W1] = -1; /* the installer repaired the W1 switch */
  cc_core_installer_clear(C);
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_closed_any, "r4 clear"));
}
static void test_r3_f3_r4_write_fails(void) { r4_fault(0); }
static void test_r3_f3_r4_rewrite_torn(void) { r4_fault(1); }
static void test_r3_f3_r4_gate_torn(void) { r4_fault(2); }
static void test_r3_f3_r4_reset_after_rewrite(void) { r4_fault(3); }
static void test_r3_f3_r4_reset_after_gate(void) { r4_fault(4); }
static void test_r3_f3_r4_reset_after_erase(void) { r4_fault(5); }
static void test_r3_f3_r4_both_fail_reset(void) { r4_fault(6); }
static void test_r3_f3_r4_orphan_erased_later(void) { r4_fault(7); }

/* ================================================================ */
/* Round 4 Q1 (lead ruling): a masked proof's reservation found at boot with
 * no readable outcome is installer-only; an ordinary proof's stays
 * auto-liftable (interrupted). */

static bool p_resv_probing(const sim_t *s) { return s->core.resv_held && s->core.master == CC_M_PROBING; }
static void test_r4_q1_masked_resv_at_boot_installer_only(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_resv_held_hom));
  TEST_ASSERT_TRUE(sim_resv_present(&S));
  sim_reboot(&S, false); /* reset with the reservation intact, no outcome written */
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  const unsigned r0 = S.hw.m_rises;
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(r0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
}
static void test_r4_q1_unmasked_resv_at_boot_auto_liftable(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT); /* K empty */
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_resv_probing));
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
}

/* ================================================================ */
/* Review round 4 #1: Y1 configured, PROBE_GATES_CLOSE = 0, no Y1 demand.
 * The reservation is taken after the admission dwell; a missing frame then
 * breaks qualification, and the first qualified OFF after it moves the §3.7
 * Y1 origin. A clean post-write probe must not raise REQ_M before the new
 * origin + Y1 min-off; G and Y1 stay low throughout. */
static void test_r4_f1_admission_at_edge_after_qual_break(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  TEST_ASSERT_FALSE(cc_core_probe_gates_close(C));
  const cc_ms_t mo = S.cfg.y_min_off_ms ? (cc_ms_t)S.cfg.y_min_off_ms : CC_Y_MIN_OFF_MS;
  TEST_ASSERT_TRUE(run_until_d(15 * MIN_MS, p_resv_probing, "f1 resv"));
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  const cc_ms_t o0 = C->ch[CC_Y1].origin;
  TEST_ASSERT_TRUE(S.now >= o0 + mo); /* the dwell had elapsed at the reservation */
  const cc_ms_t t_break = S.now;
  S.w.no_frames = true;
  sim_step(&S);
  S.w.no_frames = false;
  cc_ms_t rise = CC_NEVER, origin_at_rise = CC_NEVER, new_origin = CC_NEVER;
  for (int i = 0; i < 20 * 60 * 10 && rise == CC_NEVER; i++) {
    const cc_ms_t o = C->ch[CC_Y1].origin;
    if (new_origin == CC_NEVER && o > t_break) new_origin = o;
    const unsigned r0 = S.hw.m_rises;
    sim_step(&S);
    if (S.hw.m_rises > r0) {
      rise = first_trace(&S, CC_PIN_REQ_M, true, t_break);
      origin_at_rise = o;
    }
  }
  TEST_ASSERT_TRUE(new_origin != CC_NEVER); /* the break moved the origin */
  TEST_ASSERT_TRUE(rise != CC_NEVER);
  char msg[160];
  snprintf(msg, sizeof(msg), "break %lld new origin %lld origin@rise %lld rise %lld min-off %lld", (long long)t_break,
           (long long)new_origin, (long long)origin_at_rise, (long long)rise, (long long)mo);
  TEST_ASSERT_TRUE_MESSAGE(rise >= new_origin + mo, msg);
  TEST_ASSERT_TRUE_MESSAGE(rise >= origin_at_rise + mo, msg);
  /* the full shared-master re-close: no fan or compressor edge first */
  TEST_ASSERT_TRUE_MESSAGE(first_trace(&S, CC_PIN_REQ_G, true, t_break) == CC_NEVER, msg);
  TEST_ASSERT_TRUE_MESSAGE(first_trace(&S, CC_PIN_REQ_Y1, true, 0) == CC_NEVER, msg);
  TEST_ASSERT_TRUE(log_count(&S, CC_LOG_RESV_WITHDRAWN, 1) >= 1); /* the stale reservation was withdrawn */
  TEST_ASSERT_TRUE(run_until_d(2 * MIN_MS, p_closed, "f1 closed"));
}

/* ================================================================ */
/* Review round 4 #8: masked proof_hold recovery driven from real input
 * windows. K = {G} stuck_on FULL with the short present in the world: the
 * lift probes read r10 (permitted for the mask) and stage 2 t7. */

static cc_gate_rec_t r4f8_gate_kg(void) {
  cc_gate_rec_t g;
  memset(&g, 0, sizeof(g));
  g.ph_auto_lift_op = -1;
  g.k[CC_G].in_k = 1;
  g.k[CC_G].kind = CC_CK_STUCK_ON;
  g.k[CC_G].cls = (uint8_t)CC_CLS_FULL;
  return g;
}
static void r4f8_masked_boot(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_G] = CC_CLS_FULL;
  cc_gate_rec_t g = r4f8_gate_kg();
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof(g)));
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(cc_core_k_has(C, CC_G));
}
static cc_ms_t log_time(const sim_t *s, cc_log_ev_t ev, int32_t a, cc_ms_t after) {
  for (unsigned i = 0; i < s->hw.nlog && i < SIM_LOG_MAX; i++)
    if (s->hw.log[i].ev == ev && s->hw.log[i].a == a && s->hw.log[i].t >= after) return s->hw.log[i].t;
  return CC_NEVER;
}
static unsigned trace_count(const sim_t *s, cc_pin_t p, bool level, cc_ms_t from, cc_ms_t to) {
  unsigned n = 0;
  for (unsigned i = 0; i < s->hw.ntrace && i < SIM_LOG_MAX; i++)
    if (s->hw.trace[i].pin == p && s->hw.trace[i].level == level && s->hw.trace[i].t >= from &&
        s->hw.trace[i].t < to)
      n++;
  return n;
}
static cc_ms_t trace_first(const sim_t *s, cc_pin_t p, bool level, cc_ms_t from) {
  for (unsigned i = 0; i < s->hw.ntrace && i < SIM_LOG_MAX; i++)
    if (s->hw.trace[i].pin == p && s->hw.trace[i].level == level && s->hw.trace[i].t >= from) return s->hw.trace[i].t;
  return CC_NEVER;
}
static bool p_r4f8_one_probe(const sim_t *s) { return s->hw.lift_probes_ok >= 1; }

/* Permitted: a masked epoch's proof fails (ambiguous Rh_sw from the sense
 * frames), proof_hold is auto-liftable; one eligible r10/t7 probe, then a
 * qualification break (a frame with the sense-reference fault), then the
 * count restarts: the lift needs 10 min qualified after the break and two
 * fresh eligible probes. No REQ_M edge while held; the lift then opens a new
 * proof epoch whose proof is the next REQ_M rise. */
static void test_r4_f8_masked_r10_t7_lift_with_qual_break(void) {
  r4f8_masked_boot();
  TEST_ASSERT_TRUE(run_until_d(3 * MIN_MS, p_proving, "f8 proving"));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROBE_RAW, CC_RHO_O | (CC_RHO_O << 8))); /* r10 */
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only); /* an outcome, not an interrupted masked proof */
  TEST_ASSERT_TRUE(cc_core_k_has(C, CC_G));
  const unsigned m0 = S.hw.m_rises;
  const cc_ms_t t_hold = S.now;
  TEST_ASSERT_TRUE(run_until_d(20 * MIN_MS, p_r4f8_one_probe, "f8 first probe"));
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  const unsigned p0 = S.hw.lift_probes_ok;
  const cc_ms_t t_break = S.now;
  S.w.f_sense_ref = true; /* unqualified for a moment, from the input windows */
  sim_run_ms(&S, 1000);
  S.w.f_sense_ref = false;
  sim_run_ms(&S, 40 * MIN_MS);
  const cc_ms_t t_lift = log_time(&S, CC_LOG_RELEASED, 100, t_hold);
  char msg[160];
  snprintf(msg, sizeof msg, "hold %lld break %lld lift %lld probes %u->%u m %u->%u", (long long)t_hold,
           (long long)t_break, (long long)t_lift, p0, S.hw.lift_probes_ok, m0, S.hw.m_rises);
  printf("r4 #8 permitted: %s\n", msg);
  TEST_ASSERT_EQUAL_UINT_MESSAGE(1, S.hw.lifts, msg);
  TEST_ASSERT_TRUE_MESSAGE(t_lift != CC_NEVER, msg);
  /* the count restarted at the break: 10 min qualified, then two probes */
  TEST_ASSERT_TRUE_MESSAGE(t_lift >= t_break + CC_PROOF_HOLD_QUAL_MS, msg);
  TEST_ASSERT_TRUE_MESSAGE(S.hw.lift_probes_ok - p0 >= 2, msg);
  /* lift probes are not proofs: no REQ_M edge from the hold to the lift */
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, trace_count(&S, CC_PIN_REQ_M, true, t_hold, t_lift + 1), msg);
  /* after the lift: one new proof (one REQ_M rise) in the new epoch */
  TEST_ASSERT_EQUAL_UINT_MESSAGE(m0 + 1, S.hw.m_rises, msg);
  TEST_ASSERT_EQUAL_UINT_MESSAGE(1, trace_count(&S, CC_PIN_REQ_M, true, t_lift, S.now + 1), msg);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
}

/* Forbidden: a masked proof interrupted by a reset (reservation, no outcome)
 * is installer-only (round 4 Q1). The old mask is still present, so every
 * probe would read r10/t7; none runs, there is no REQ_M edge and no lift. */
static bool p_r4f8_resv_probing(const sim_t *s) { return s->core.resv_held && s->core.master == CC_M_PROBING; }
static void test_r4_f8_masked_interrupted_never_lifts(void) {
  r4f8_masked_boot();
  TEST_ASSERT_TRUE(run_until_d(3 * MIN_MS, p_r4f8_resv_probing, "f8 resv"));
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  const unsigned m0 = S.hw.m_rises, p0 = S.hw.lift_probes_ok;
  const cc_ms_t t0 = S.now;
  sim_run_ms(&S, 180 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, true, t0, S.now + 1));
  TEST_ASSERT_EQUAL_UINT(p0, S.hw.lift_probes_ok); /* never enters automatic lift */
  TEST_ASSERT_EQUAL_UINT(0, log_count(&S, CC_LOG_PROBE_RAW, 400));
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
}

/* Q-FW-46 (lead ruling; was round 4 #8 "restarts"): the known G short
 * disappears during the hold. Rh_sw no longer shows the masked open
 * pattern: sense is unqualified (master mismatch) and the hold becomes
 * installer-only at once, durably. No probe, no REQ_M edge and no lift,
 * even after the old mask reappears; a reboot keeps it installer-only; an
 * installer clear releases it. */
static void test_q46_mask_mismatch_during_hold_installer_only(void) {
  r4f8_masked_boot();
  TEST_ASSERT_TRUE(run_until_d(3 * MIN_MS, p_proving, "f8 proving"));
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(run_until_d(20 * MIN_MS, p_r4f8_one_probe, "f8 first probe"));
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only); /* an eligible probe is no mismatch */
  const unsigned m0 = S.hw.m_rises, p0 = S.hw.lift_probes_ok;
  const cc_ms_t t0 = S.now;
  S.w.short_cls[CC_G] = -1;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(C->qualified);
  TEST_ASSERT_EQUAL(CC_SQ_MASTER_MISMATCH, C->sq);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 13));
  S.w.short_cls[CC_G] = CC_CLS_FULL; /* the old mask reappears */
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_TRUE(C->qualified);
  TEST_ASSERT_EQUAL_UINT(p0, S.hw.lift_probes_ok);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, true, t0, S.now + 1));
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  /* durable: the latch survives a reboot */
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  sim_run_ms(&S, 30 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  /* the installer releases it */
  cc_core_installer_clear(C);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
}

/* Round 5 #4: the Q-FW-46 latch's gate write tears and the MCU resets; the
 * old mask is back, so the readable older copy (auto-liftable masked hold)
 * would allow r10/t7 probes and a lift. The torn copy is read as the lost
 * latch: installer-only, no probe, no REQ_M edge, until the installer. */
static void r54_masked_hold(void) {
  r4f8_masked_boot();
  TEST_ASSERT_TRUE(run_until_d(3 * MIN_MS, p_proving, "r54 proving"));
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(run_until_d(20 * MIN_MS, p_r4f8_one_probe, "r54 first probe"));
}
static void test_r5_4_q46_torn_latch_write_reset(void) {
  r54_masked_hold();
  const unsigned m0 = S.hw.m_rises;
  S.hw.tear_write = 1; /* the next slot write lands torn and power is cut */
  S.w.short_cls[CC_G] = -1;
  for (int i = 0; i < 20 && !S.hw.power_cut; i++) sim_step(&S);
  TEST_ASSERT_TRUE(S.hw.power_cut);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 13)); /* the RAM latch that was being written */
  TEST_ASSERT_TRUE(cc_rec_has_torn_copy(C->hal, CC_KEY_GATE)); /* the gate write was the torn one */
  {
    cc_gate_rec_t g_old; /* what a reboot reads: the older auto-liftable masked hold */
    TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(C->hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g_old, sizeof g_old, NULL));
    TEST_ASSERT_EQUAL_UINT8(1, g_old.proof_hold);
    TEST_ASSERT_EQUAL_UINT8(0, g_old.ph_installer_only);
  }
  S.w.short_cls[CC_G] = CC_CLS_FULL; /* the old mask is back before the reboot */
  S.hw.power_cut = false; /* power restored */
  sim_reboot(&S, true);
  /* the readable copy is the older auto-liftable hold, read as installer-only */
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 13));
  const unsigned p0 = S.hw.lift_probes_ok;
  const cc_ms_t t0 = S.now;
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_TRUE(C->qualified); /* the old mask reads as the masked pattern */
  TEST_ASSERT_EQUAL_UINT(p0, S.hw.lift_probes_ok);
  TEST_ASSERT_EQUAL_UINT(0, log_count(&S, CC_LOG_PROBE_RAW, 400));
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, true, t0, S.now + 1));
  /* the latch was rewritten durably: another reboot keeps it */
  TEST_ASSERT_FALSE(cc_rec_has_torn_copy(C->hal, CC_KEY_GATE));
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  cc_core_installer_clear(C);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
}
/* control: the permitted masked recovery (no mismatch, no torn copy) is
 * unchanged by a reset: still auto-liftable, it lifts after the probes */
static void test_r5_4_masked_hold_clean_reset_still_lifts(void) {
  r54_masked_hold();
  TEST_ASSERT_FALSE(cc_rec_has_torn_copy(C->hal, CC_KEY_GATE));
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 13));
}
/* ================================================================ */
/* Round 4 Q2 (lead ruling): with the master closed for heat_on_master, an
 * AC loss (`lost`) does not open it on a stop/bookkeeping veto (power,
 * configuration, no evidence); W1 rides through and the veto is taken at
 * the return. A veto that is evidence of an unsafe output opens at once. */

static bool p_hom_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED_HOM; }
static void hom_closed_then_lost(void) {
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]); /* heat via the stuck W1 switch: REQ_W1 is not driven */
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master); /* the loss itself is no veto */
}
static void test_r4_q2_hom_rides_through_lost(void) {
  hom_closed_then_lost();
  S.cfg.frost_sp = (cc_c10_t)(S.cfg.frost_sp + 10); /* a configuration stop in lost */
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  for (int i = 0; i < 3 && C->power == CC_POWER_LOST; i++) {
    sim_step(&S);
    TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  }
  S.w.ac_fail = false; /* AC returns: the deferred configuration stop is taken */
  sim_run_ms(&S, 5000);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_FALSE(C->cfg_reclose_pending); /* the stop was taken after the return */
}
static void test_r4_q2_hom_unsafe_veto_in_lost(void) {
  hom_closed_then_lost();
  C->gate.master_short = 1; /* model: unsafe-output evidence latched during the loss */
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}

/* ================================================================ */
/* Review round 4 #3: in `lost` (AC_FAIL, then the AC-clear debounce) only
 * trustworthy unsafe-output evidence and hardware trips act; NO_AC, missing,
 * stale and invalid windows and ordinary stops (invalid temperature, a
 * demand change) do not drop W1, G or M. Real sim windows and status
 * throughout; the ordered shutdown is unchanged. */

static bool p_not_lost(const sim_t *s) { return s->core.power != CC_POWER_LOST; }
static cc_ms_t fall_in(cc_pin_t p, cc_ms_t a, cc_ms_t b) {
  const cc_ms_t t = first_trace(&S, p, false, a);
  return t != CC_NEVER && t < b ? t : CC_NEVER;
}
/* the loss: ordinary stops, missing and stale windows, then the AC returns
 * and the clear debounce runs with missing, then stale windows */
static cc_ms_t loss_with_untrusted_inputs(void (*demand_change)(void), cc_ms_t *t_return) {
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  const cc_ms_t t_lost = S.now;
  S.t_ctrl_valid = false; /* invalid temperature */
  demand_change();
  sim_run_ms(&S, 200);
  S.w.no_frames = true;
  sim_run_ms(&S, 200);
  S.w.no_frames = false;
  S.w.freeze_frame = true;
  sim_run_ms(&S, 200);
  S.w.freeze_frame = false;
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  S.w.ac_fail = false; /* the AC returns: the clear debounce, still `lost` */
  S.w.no_frames = true;
  sim_run_ms(&S, 300);
  S.w.no_frames = false;
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  S.w.freeze_frame = true;
  sim_run_ms(&S, 300);
  S.w.freeze_frame = false;
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  S.w.f_sense_ref = true; /* an invalid window: reference fault, Y1 reads ambiguous */
  S.w.force_amb[CC_Y1] = true;
  sim_run_ms(&S, 200);
  S.w.f_sense_ref = false;
  S.w.force_amb[CC_Y1] = false;
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  S.w.no_frames = true; /* missing windows until the return */
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_not_lost));
  S.w.no_frames = false;
  *t_return = S.now;
  return t_lost;
}
static void demand_ends_heat(void) { sim_set_temp(&S, 25.0f); }
static void demand_ends_mode(void) { sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO); }

static void test_r4_f3_direct_w1_g_ride_through_lost(void) {
  heat_closed_w1_on(CC_FAN_ON);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1] && S.hw.pin[CC_PIN_REQ_G] && S.hw.pin[CC_PIN_REQ_M]);
  cc_ms_t t_ret;
  const cc_ms_t t_lost = loss_with_untrusted_inputs(demand_ends_heat, &t_ret);
  /* nothing falls while `lost` (the return step itself takes the deferred stop) */
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_W1, t_lost, t_ret));
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_G, t_lost, t_ret));
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_M, t_lost, t_ret));
  /* at the return the deferred stop is taken (invalid temperature) */
  sim_run_ms(&S, 3000);
  TEST_ASSERT_TRUE(first_trace(&S, CC_PIN_REQ_W1, false, t_ret) != CC_NEVER);
}
static void test_r4_f3_hom_rides_through_untrusted_and_demand_change(void) {
  hom_closed_then_lost();
  cc_ms_t t_ret;
  const cc_ms_t t_lost = loss_with_untrusted_inputs(demand_ends_mode, &t_ret);
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_M, t_lost, t_ret));
  S.t_ctrl_valid = true;
  /* at the return the demand change is taken: the master opens */
  sim_run_ms(&S, 2 * MIN_MS);
  TEST_ASSERT_TRUE(first_trace(&S, CC_PIN_REQ_M, false, t_ret) != CC_NEVER);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
}
/* A user demand change in `lost` on a direct W1 call that is past its
 * min-run (so call evaluation would end it at once): the call is frozen
 * until the AC return, then ended. The mode change requests a full tick, so
 * the call would be evaluated inside the loss if the freeze were missing. */
static void test_r4_f3_direct_demand_change_frozen_in_lost(void) {
  heat_closed_w1_on(CC_FAN_AUTO);
  sim_run_ms(&S, CC_W_MIN_RUN_MS + MIN_MS);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  const cc_ms_t t_lost = S.now;
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  for (int i = 0; i < 3; i++) {
    sim_step(&S);
    TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power); /* the full tick ran inside the loss */
  }
  TEST_ASSERT_FALSE(C->full_tick_req);
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_W1, t_lost, S.now));
  S.w.ac_fail = false;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_not_lost));
  const cc_ms_t t_ret = S.now;
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_W1, t_lost, t_ret - 1));
  sim_run_ms(&S, 3000);
  TEST_ASSERT_TRUE(first_trace(&S, CC_PIN_REQ_W1, false, t_ret - 1) != CC_NEVER);
}
/* Y1 powered on a trustworthy window: NO_AC while AC_FAIL is set is no
 * evidence; in the clear debounce (still `lost`) the real window opens M at
 * once. */
static void test_r4_f3_hom_trusted_y1_powered_in_debounce(void) {
  hom_closed_then_lost();
  S.w.ext[CC_Y1] = true;
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]); /* NO_AC: no evidence */
  S.w.ac_fail = false;
  const cc_ms_t t_clear = S.now;
  cc_ms_t t_open = CC_NEVER;
  for (int i = 0; i < 9 && t_open == CC_NEVER; i++) {
    sim_step(&S);
    if (!S.hw.pin[CC_PIN_REQ_M]) {
      t_open = S.now;
      TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power); /* inside the debounce */
    }
  }
  TEST_ASSERT_TRUE(t_open != CC_NEVER);
  TEST_ASSERT_TRUE(t_open - t_clear <= 300);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
}
/* A hardware-priority trip (LOCKOUT_BOTH) in `lost` acts at once. */
static void test_r4_f3_hom_hw_trip_in_lost(void) {
  hom_closed_then_lost();
  S.hw.lockout_sticky = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
}
/* The ordered shutdown is unchanged: REQ_W1, then REQ_G, then REQ_M. */
static int trace_idx(cc_pin_t p, bool level, cc_ms_t after) {
  for (unsigned i = 0; i < S.hw.ntrace && i < SIM_LOG_MAX; i++)
    if (S.hw.trace[i].pin == p && S.hw.trace[i].level == level && S.hw.trace[i].t >= after) return (int)i;
  return -1;
}
static void test_r4_f3_ordered_shutdown_kept(void) {
  heat_closed_w1_on(CC_FAN_ON);
  const cc_ms_t t0 = S.now;
  S.w.ac_fail = true;
  S.t_ctrl_valid = false;
  sim_run_ms(&S, 2000);
  TEST_ASSERT_EQUAL(CC_POWER_SHUTDOWN, C->power);
  const int iw = trace_idx(CC_PIN_REQ_W1, false, t0), ig = trace_idx(CC_PIN_REQ_G, false, t0),
            im = trace_idx(CC_PIN_REQ_M, false, t0);
  TEST_ASSERT_TRUE(iw >= 0 && ig > iw && im > ig);
  TEST_ASSERT_TRUE(S.hw.trace[iw].t - t0 >= CC_T_C_LOST_MS); /* not before T_C_LOST */
}

/* ================================================================ */
/* Round 5 #1: an E8-only row 3 at the LOST entry (a failed NVS write just
 * before a confirmed dip) does not drop W1/G/M before the return or the
 * ordered shutdown, on the direct and the HOM path; output row-3 causes,
 * unsafe-output verdicts and hardware trips still act at once. */
static void enter_lost_with_e8(void) {
  C->e8_nvs = true; /* the gate write failed in the step the dip is confirmed */
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_TRUE(C->e8_nvs);
}
static void test_r5_1_direct_e8_rides_through_lost(void) {
  heat_closed_w1_on(CC_FAN_ON);
  const cc_ms_t t0 = S.now;
  enter_lost_with_e8();
  for (int i = 0; i < 4 && C->power == CC_POWER_LOST; i++) sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_W1, t0, S.now + 1));
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_G, t0, S.now + 1));
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_M, t0, S.now + 1));
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  S.w.ac_fail = false; /* the return: row 3 is taken */
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_lost));
  const cc_ms_t t_ret = S.now;
  sim_run_ms(&S, 200);
  TEST_ASSERT_TRUE(first_trace(&S, CC_PIN_REQ_M, false, t_ret - 100) != CC_NEVER);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
}
static void test_r5_1_direct_e8_then_ordered_shutdown(void) {
  heat_closed_w1_on(CC_FAN_ON);
  const cc_ms_t t0 = S.now;
  S.t_ctrl_valid = false;
  enter_lost_with_e8();
  sim_run_ms(&S, 2000);
  TEST_ASSERT_EQUAL(CC_POWER_SHUTDOWN, C->power);
  const int iw = trace_idx(CC_PIN_REQ_W1, false, t0), ig = trace_idx(CC_PIN_REQ_G, false, t0),
            im = trace_idx(CC_PIN_REQ_M, false, t0);
  TEST_ASSERT_TRUE(iw >= 0 && ig > iw && im > ig); /* the ordered shutdown, not a row-3 cut */
  TEST_ASSERT_TRUE(S.hw.trace[iw].t - t0 >= CC_T_C_LOST_MS);
}
static void test_r5_1_hom_e8_rides_through_lost(void) {
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  const cc_ms_t t0 = S.now;
  enter_lost_with_e8();
  for (int i = 0; i < 4 && C->power == CC_POWER_LOST; i++) sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_EQUAL(CC_NEVER, fall_in(CC_PIN_REQ_M, t0, S.now + 1));
  S.w.ac_fail = false;
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_lost));
  sim_run_ms(&S, 200);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
/* the same entry with an output cause or a hardware trip acts at once */
static void test_r5_1_direct_e8_with_y1_k_acts(void) {
  heat_closed_w1_on(CC_FAN_ON);
  C->gate.k[CC_Y1].in_k = 1; /* model: Y1 stuck on latched with the E8 */
  enter_lost_with_e8();
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
static void test_r5_1_direct_e8_hw_trip_acts(void) {
  heat_closed_w1_on(CC_FAN_ON);
  enter_lost_with_e8();
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  S.hw.lockout_sticky = true;
  sim_step(&S);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
static void test_r5_1_hom_e8_unsafe_and_trip_act(void) {
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  enter_lost_with_e8();
  TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
  C->gate.master_short = 1; /* a trustworthy unsafe-output verdict */
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  /* hardware trip */
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  enter_lost_with_e8();
  S.hw.lockout_sticky = true;
  sim_step(&S);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}

/* ================================================================ */
/* F4 / round 4 #2: AC_FAIL stuck at boot. The charged wait (10 s) never falls
 * behind the real wall time. F_AC_SENSE is latched from RAM, before any
 * flash write, no later than CC_WD_AC_FAIL_WALL_MAX_MS (12.04 s of wall time,
 * lead ruling: <= 13 s) after the deferral began. Its terminal record is
 * committed only when a worst-case write ends before the next required
 * kick; a terminal write that is cut (repeatedly) never hides the outcome:
 * every resume latches it again with the same single counted attempt.
 * Independent cold/resume latencies, checkpoint and terminal write delays,
 * WDO phase, kick availability and consecutive terminal tears. */

static void wdo_fires(void) {
  S.hw.arm = false;
  if (!S.hw.wdt_latch_stuck) S.hw.wdt_rst = true;
  S.hw.gap = true;
  for (int p = 0; p < CC_PIN__COUNT; p++) S.hw.pin[p] = false;
}

typedef struct {
  cc_ms_t lat0, d0; /* cold boot: reset release to step 1; its write delay */
  cc_ms_t latR;     /* resume: reset release to step 1 (allocation <= 1200) */
  cc_ms_t dC;       /* checkpoint write delay */
  cc_ms_t dT;       /* terminal write delay */
  cc_ms_t wdo_at;   /* reset of a boot that does not kick (its own clock) */
  bool kicks_ok;    /* the post-outcome kick checks pass */
  int tears;        /* the next N terminal writes are torn (power cut there) */
} f4_case_t;

static cc_ms_t g_f4_min = INT64_MAX, g_f4_max = 0;
static unsigned g_f4_commits, g_f4_reobs;
static void f4_safe(const char *msg) {
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.pulses[CC_PIN_ARM_SET], msg);
  for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++) TEST_ASSERT_FALSE_MESSAGE(S.hw.pin[p], msg);
}
static void ac_wall(const f4_case_t *k) {
  setUp();
  sim_hal_init(&S);
  S.hw.gap = true;
  S.w.ac_fail = true;
  S.hw.write_delay_ms = k->d0;
  S.hw.wdo_deadline = k->wdo_at;
  S.now = k->lat0;
  cc_wdp_state_t st = cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, st);
  TEST_ASSERT_FALSE(S.hw.power_cut);
  S.hw.write_delay_ms = k->dC;
  const cc_ms_t origin = W.t_wait_ac; /* the deferral begins (boot 0 clock) */
  cc_ms_t R = 0;                      /* wall time of this boot's reset release, from boot 0's */
  int boots = 1, observed = 0, tears = k->tears;
  bool committed = false, from_boot = false;
  char msg[192];
  snprintf(msg, sizeof(msg), "lat0 %lld d0 %lld latR %lld dC %lld dT %lld wdo %lld kick %d tears %d",
           (long long)k->lat0, (long long)k->d0, (long long)k->latR, (long long)k->dC, (long long)k->dT,
           (long long)k->wdo_at, k->kicks_ok, k->tears);
  /* without kicks the record can never be committed: four consecutive
   * boots must each latch the outcome */
  while (!committed && observed < (k->kicks_ok ? 50 : 4)) {
    TEST_ASSERT_TRUE_MESSAGE(boots < 200, msg);
    const unsigned wdi0 = S.hw.pulses[CC_PIN_WDI];
    while (st == CC_WDP_WAIT_AC && !S.hw.power_cut) {
      const cc_ms_t t = S.now + CC_WD_POLL_MAX_MS;
      if (t > S.hw.wdo_deadline) break;
      S.now = t;
      const cc_ms_t charged = W.ac_wait_base + (t - W.t_wait_ac);
      TEST_ASSERT_TRUE_MESSAGE(charged >= R + t - origin, msg); /* charged >= real */
      st = cc_wdp_poll(&W, &S.hal, t);
    }
    TEST_ASSERT_EQUAL_UINT_MESSAGE(wdi0, S.hw.pulses[CC_PIN_WDI], msg); /* no pre-proof kicks */
    f4_safe(msg);
    if (st == CC_WDP_FAILED && !S.hw.power_cut) {
      /* observable on a running boot: latched in RAM and returned */
      TEST_ASSERT_EQUAL_MESSAGE(CC_WDF_AC_SENSE, W.fail, msg);
      TEST_ASSERT_EQUAL_UINT8_MESSAGE(1, W.attempts, msg);
      TEST_ASSERT_TRUE_MESSAGE(W.term_pending, msg);
      if (observed == 0) {
        const cc_ms_t real = R + S.now - origin;
        char m2[256];
        snprintf(m2, sizeof(m2), "%s: latched at %lld ms wall (%d boots)", msg, (long long)real, boots);
        TEST_ASSERT_TRUE_MESSAGE(real <= CC_WD_AC_FAIL_WALL_MAX_MS, m2);
        if (real < g_f4_min) g_f4_min = real;
        if (real > g_f4_max) g_f4_max = real;
      } else {
        g_f4_reobs++;
        /* a resume re-latches at its step 1, with no flash write */
        TEST_ASSERT_TRUE_MESSAGE(from_boot, msg);
        TEST_ASSERT_EQUAL_INT64_MESSAGE(k->latR, S.now, msg);
      }
      observed++;
      /* the port's ticks after the outcome: kick policy, then the service */
      cc_kick_t kk;
      cc_kick_init(&kk);
      kk.enabled = true;
      S.hw.write_delay_ms = k->dT;
      if (tears > 0) S.hw.tear_write = 1;
      for (;;) {
        S.now += CC_TICK10_MS;
        if (S.now > S.hw.wdo_deadline) break; /* WDO */
        if (cc_kick_poll(&kk, S.now, k->kicks_ok)) {
          S.hal.pulse(S.hal.ctx, CC_PIN_WDI);
          S.hw.wdo_deadline = S.now + CC_WD_TWDU_MIN_MS;
        }
        const bool wrote = cc_wdp_service(&W, &S.hal, S.now, &kk);
        if (S.hw.power_cut) {
          /* only an injected tear or an early non-WDO reset may cut it: the
           * service never starts a write that a WDO could straddle */
          TEST_ASSERT_TRUE_MESSAGE(tears > 0 || k->wdo_at < CC_WD_TWDU_MIN_MS, msg);
          if (tears > 0) tears--;
          break;
        }
        if (wrote) {
          committed = true;
          g_f4_commits++;
          cc_wd_att_t a;
          TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a), NULL));
          TEST_ASSERT_EQUAL_UINT8_MESSAGE(1, a.attempts, msg);
          TEST_ASSERT_EQUAL_UINT8_MESSAGE(0, a.ac_waiting, msg);
          break;
        }
        if (kk.late && !kk.first_done && S.now > CC_WD_FIRST_KICK_MAX_MS + CC_WD_TWDU_MAX_MS) break;
      }
      S.hw.tear_write = 0;
      S.hw.write_delay_ms = k->dC;
      f4_safe(msg);
      if (committed) break;
    }
    /* reset: the WDO (or the tear) ends this boot */
    const cc_ms_t end = S.hw.power_cut ? S.now : S.hw.wdo_deadline;
    R += end + CC_WD_TRST_MAX_MS;
    wdo_fires();
    S.hw.power_cut = false;
    S.now = k->latR;
    S.hw.wdo_deadline = k->wdo_at;
    st = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
    from_boot = true;
    boots++;
    if (st == CC_WDP_WAIT_AC && !S.hw.power_cut) {
      from_boot = false;
      const cc_ms_t charged = W.ac_wait_base + (S.now - W.t_wait_ac);
      TEST_ASSERT_TRUE_MESSAGE(charged >= R + S.now - origin, msg);
    }
  }
  TEST_ASSERT_TRUE_MESSAGE(observed >= 1, msg);
  /* a boot reset (wdo_at) before the first kick window never kicks */
  if (k->kicks_ok && k->wdo_at >= CC_WD_TWDU_MIN_MS) {
    TEST_ASSERT_TRUE_MESSAGE(committed, msg);
    TEST_ASSERT_TRUE_MESSAGE(observed >= k->tears + 1, msg);
  }
}
static void test_r3_f4_ac_fail_wall_sweep(void) {
  static const cc_ms_t lat0[] = {100, 400};
  static const cc_ms_t d0[] = {0, 7, 300};
  static const cc_ms_t latR[] = {100, 700, 900, 1200};
  static const cc_ms_t dC[] = {0, 300, 600};
  static const cc_ms_t dT[] = {7, 600};
  static const cc_ms_t wdo[] = {400, 1360, 1840};
  unsigned runs = 0;
  for (unsigned a = 0; a < 2; a++)
    for (unsigned b = 0; b < 3; b++)
      for (unsigned c = 0; c < 4; c++)
        for (unsigned d = 0; d < 3; d++)
          for (unsigned e = 0; e < 2; e++)
            for (unsigned f = 0; f < 3; f++)
              for (int kick = 0; kick < 2; kick++)
                for (int tears = 0; tears <= 3; tears += 3) {
                  if (lat0[a] + 3 * d0[b] + 20 > wdo[f]) continue; /* boot 0 cannot reach the deferral */
                  if (latR[c] + CC_WD_POLL_MAX_MS > wdo[f]) continue; /* resets before step 1: no boot */
                  /* a non-WDO reset (before tWDU min) that cuts every resume
                   * checkpoint is supply cycling: nothing can be persisted */
                  if (wdo[f] < CC_WD_TWDU_MIN_MS && latR[c] + dC[d] > wdo[f]) continue;
                  const f4_case_t k = {lat0[a], d0[b], latR[c], dC[d], dT[e], wdo[f], kick != 0, tears};
                  ac_wall(&k);
                  runs++;
                }
  printf("f4: %u cases, F_AC_SENSE latched between %lld and %lld ms of wall time (bound %d); %u terminal "
         "commits, %u re-latches on resume\n",
         runs, (long long)g_f4_min, (long long)g_f4_max, (int)CC_WD_AC_FAIL_WALL_MAX_MS, g_f4_commits, g_f4_reobs);
  TEST_ASSERT_TRUE(runs >= 200);
  TEST_ASSERT_TRUE(g_f4_reobs > 0);
}
/* Round 4 #2, the reviewer's case: fast cold entry, then a slow resume
 * (1200 ms) and a slow terminal write (600 ms) against the earliest WDO
 * (1360 ms), consecutive tears, no kicks: the outcome is latched on every
 * boot and no terminal write is started. */
static void test_r4_f2_slow_resume_terminal_never_hides_outcome(void) {
  const f4_case_t k = {100, 0, 1200, 600, 600, 1360, false, 0};
  ac_wall(&k);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_WD_TERM_COMMIT, 0));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_WD_TERM_COMMIT, 1));
  const f4_case_t k2 = {100, 0, 1200, 600, 600, 1360, true, 3};
  ac_wall(&k2);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_TERM_COMMIT, 1));
}

/* ================================================================ */
/* F5 (Q-FW-40): an undriven fan that supported a direct Y1 call keeps that
 * authority only while confirmed powered on qualified sense. */

static void cool_ext_g_y1_on(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  S.w.ext[CC_G] = true;
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  sim_run_ms(&S, 5000);
}
static void undriven_fan(int kind) {
  cool_ext_g_y1_on();
  switch (kind) {
    case 1: S.w.status_fail = true; break;
    case 2: S.w.no_frames = true; break;
    case 3: S.w.f_sense_ref = true; break;
    default: S.w.ac_fail = true; break;
  }
  const cc_ms_t t0 = S.now;
  cc_ms_t t_low = CC_NEVER;
  bool fan_fault = false, loss_seen = false;
  int stop_reason = -1;
  for (int i = 0; i < 10; i++) {
    sim_step(&S);
    if (C->ch[CC_Y1].reason == CC_R_FAN_FAULT) fan_fault = true;
    if (t_low == CC_NEVER && !S.hw.pin[CC_PIN_REQ_Y1]) {
      t_low = S.now;
      stop_reason = C->ch[CC_Y1].reason;
      loss_seen = C->ac_loss || C->power == CC_POWER_LOST;
    }
  }
  if (kind == 0) {
    TEST_ASSERT_FALSE_MESSAGE(fan_fault, "AC loss is not a fan fault");
    return;
  }
  printf("f5 kind %d: Y1 low after %lld ms, mo_cause %d, power %d\n", kind, (long long)(t_low - t0),
         C->ch[CC_Y1].mo_cause, C->power);
  TEST_ASSERT_TRUE(t_low != CC_NEVER && t_low - t0 <= 200);
  TEST_ASSERT_EQUAL(CC_MO_PROTECTIVE_STOP, C->ch[CC_Y1].mo_cause);
  (void)stop_reason;
  (void)loss_seen;
}
static void test_r3_f5_undriven_fan_status_fail(void) { undriven_fan(1); }
static void test_r3_f5_undriven_fan_no_frames(void) { undriven_fan(2); }
static void test_r3_f5_undriven_fan_ref_fault(void) { undriven_fan(3); }
static void test_r3_f5_undriven_fan_ac_loss_control(void) { undriven_fan(0); }

/* ================================================================ */
/* Q-FW-45 (lead ruling; replaces round 4 #4's "NO_AC stops Y1 at once"):
 * a status-valid v_ac below the no-AC threshold with AC_FAIL clear is
 * missing evidence, not an output fault. The output state is held, with no
 * latch, for at most the PFB bound (CC_AC_UNCONF_MAX_MS); a confirmed loss
 * takes the LOST path; a recovery resumes; still low beyond the bound with
 * AC_FAIL clear latches F_AC_INCONS: outputs safe (master open, every
 * request low), installer-visible, no channel not-responding/faulted. */

static void cool_drv_g_y1_on(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  sim_run_ms(&S, 5000);
}
static void q45_no_output_fault(void) {
  for (int i = 0; i < CC_NCH; i++) {
    TEST_ASSERT_EQUAL_MESSAGE(CC_CAUSE_NONE, C->ch[i].nr_cause, "no not-responding verdict");
    TEST_ASSERT_FALSE_MESSAGE(C->ch[i].faulted, "no channel fault");
  }
}
/* v = the reading; driven = G then Y1 (we drive G) or an external fan.
 * Steps until F_AC_INCONS; every step inside the bound holds Y1 (and G)
 * with no latch of any kind. Returns the latch time minus the hold start. */
static float q45_vbus = 0.0f; /* > 0: V_bus during the low reading (PF/V_bus disagreement) */
static cc_ms_t q45_hold_to_latch(bool driven, float v) {
  if (driven) cool_drv_g_y1_on();
  else cool_ext_g_y1_on();
  const unsigned m0 = S.hw.m_rises;
  S.w.v_ac = v;
  if (q45_vbus > 0.0f) S.w.v_bus = q45_vbus;
  cc_ms_t since = CC_NEVER, t_latch = CC_NEVER;
  for (int i = 0; i < 40 && t_latch == CC_NEVER; i++) {
    sim_step(&S);
    if (since == CC_NEVER) since = C->ac_unconf_since;
    TEST_ASSERT_TRUE(since != CC_NEVER);
    TEST_ASSERT_FALSE(C->ac_loss);
    TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
    if (C->f_ac_incons) {
      t_latch = S.now;
      break;
    }
    /* inside the hold: nothing moves, nothing latches */
    TEST_ASSERT_TRUE(C->ac_hold);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
    TEST_ASSERT_EQUAL(driven, S.hw.pin[CC_PIN_REQ_G]);
    TEST_ASSERT_NOT_EQUAL(CC_R_FAN_FAULT, C->ch[CC_Y1].reason);
    TEST_ASSERT_EQUAL(CC_CALL_CALLING, C->ch[CC_Y1].call);
    q45_no_output_fault();
    /* Q-FW-47: the F_AC_SENSE dwell is suspended inside the hold, also in
     * the legal 14.5-15 VAC low-line band */
    TEST_ASSERT_FALSE(C->f_ac_sense);
  }
  TEST_ASSERT_TRUE_MESSAGE(t_latch != CC_NEVER, "F_AC_INCONS latched");
  /* round 5 ruling: the hold never exceeds the PFB bound; it is whole steps
   * (the latch comes when one more step would pass it: 1600 ms at 100 ms) */
  TEST_ASSERT_TRUE(t_latch - since <= CC_AC_UNCONF_MAX_MS);
  TEST_ASSERT_TRUE(t_latch - since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 62));
  /* outputs safe at the latch step: master open, every request low */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_MOPEN_FAULT, C->open_reason);
  q45_no_output_fault();
  /* stays safe while the inconsistency lasts: no re-close */
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_TRUE(C->f_ac_incons);
  /* Q-FW-47: F_AC_INCONS is the only outcome; the low reading after the
   * latch does not add F_AC_SENSE either */
  TEST_ASSERT_FALSE(C->f_ac_sense);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 61));
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  q45_no_output_fault();
  return t_latch - since;
}
static void q45_installer_clears(void) {
  S.w.v_ac = 24.0f;
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(C->f_ac_incons); /* a latch: the line's return alone does not clear it */
  cc_core_installer_clear(C);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_closed_any, "q45 clear")); /* re-closed after the clear */
  TEST_ASSERT_FALSE(C->f_ac_incons);
}
static void test_q45_undriven_fan_held_then_incons(void) {
  q45_hold_to_latch(false, 14.0f);
  q45_installer_clears();
}
static void test_q45_driven_fan_held_then_incons(void) {
  q45_hold_to_latch(true, 14.0f);
  q45_installer_clears();
}
/* Q-FW-47 (lead ruling): below SENSE_LO (13.5 VAC since the v0.8l LOWPK
 * retune; was the 14.5-15 VAC band below the old 15.0), the F_AC_SENSE dwell is suspended during the hold: the hold runs to
 * the bound and F_AC_INCONS is the only outcome (replaces the round-5
 * test that showed F_AC_SENSE latching inside the bound) */
static void test_q47_legal_low_band_holds_to_incons_only(void) {
  q45_hold_to_latch(true, 13.0f);
  q45_installer_clears();
}
static void test_q47_below_sense_lo_undriven(void) { q45_hold_to_latch(false, 13.3f); }
/* recovery inside the bound resumes: no stop, no latch; a later dip gets a
 * fresh bound (the timer restarted at the recovery) */
static void test_q45_recovery_inside_bound_resumes(void) {
  cool_drv_g_y1_on();
  const cc_ms_t t0 = S.now;
  for (int k = 0; k < 3; k++) {
    S.w.v_ac = 14.0f;
    sim_run_ms(&S, 1500);
    TEST_ASSERT_TRUE(C->ac_hold);
    S.w.v_ac = 24.0f;
    sim_step(&S);
    TEST_ASSERT_FALSE(C->ac_hold);
    TEST_ASSERT_EQUAL(CC_NEVER, C->ac_unconf_since);
    sim_run_ms(&S, 500);
  }
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_Y1, false, t0, S.now + 1));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 62));
  q45_no_output_fault();
}
/* AC_FAIL confirms the loss inside the bound: the LOST path (Y1 dropped as
 * a power dip, W1/G ride through), never F_AC_INCONS, even long after */
static void test_q45_confirmed_loss_takes_lost_path(void) {
  cool_drv_g_y1_on();
  S.w.v_ac = 14.0f;
  sim_run_ms(&S, 1200);
  TEST_ASSERT_TRUE(C->ac_hold);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(C->ac_hold);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_MO_POWER_DIP, C->ch[CC_Y1].mo_cause);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]); /* rides through */
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 62));
  q45_no_output_fault();
}
/* a failed status read inside the hold is no evidence either way: the
 * bound keeps running from the first low reading (no restart) */
static void test_q45_status_fail_does_not_restart_bound(void) {
  cool_drv_g_y1_on();
  S.w.v_ac = 14.0f;
  sim_step(&S);
  const cc_ms_t since = C->ac_unconf_since;
  TEST_ASSERT_TRUE(since != CC_NEVER);
  sim_run_ms(&S, 600);
  S.w.status_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(since, C->ac_unconf_since);
  S.w.status_fail = false;
  cc_ms_t t_latch = CC_NEVER;
  for (int i = 0; i < 20 && t_latch == CC_NEVER; i++) {
    sim_step(&S);
    if (C->f_ac_incons) t_latch = S.now;
  }
  TEST_ASSERT_TRUE(t_latch != CC_NEVER);
  TEST_ASSERT_TRUE(t_latch - since <= CC_AC_UNCONF_MAX_MS);
}
/* ================================================================ */
/* Round 5 #2: the Q-FW-45 hold freezes the output state: no new calls, no
 * sense-only stops (an active HOM is not opened by NO_AC on Y1/W1, a new
 * fan demand waits), the PF/V_bus timer does not feed F_AC_SENSE, no
 * routine flash op starts, and the bound is counted from the last
 * conclusive evidence so a blocking op at the onset is charged to it. */
static void test_r5_2_hom_held_through_hold(void) {
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(C->cfg.configured[CC_Y1]);
  /* recovery inside the bound: HOM never opens */
  S.w.v_ac = 14.0f;
  for (int i = 0; i < 12; i++) {
    sim_step(&S);
    TEST_ASSERT_TRUE(C->ac_hold);
    TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  }
  S.w.v_ac = 24.0f;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  /* persistent: held to the bound, then F_AC_INCONS opens it */
  S.w.v_ac = 14.0f;
  sim_step(&S);
  const cc_ms_t since = C->ac_unconf_since;
  while (!C->f_ac_incons && S.now - since < 3000) {
    TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
    sim_step(&S);
  }
  TEST_ASSERT_TRUE(C->f_ac_incons);
  TEST_ASSERT_TRUE(S.now - since <= CC_AC_UNCONF_MAX_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_FALSE(C->f_ac_sense);
}
static void test_r5_2_new_fan_demand_waits_for_hold(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 26.0f); /* no heat demand */
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 5000);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  S.w.v_ac = 14.0f;
  sim_step(&S);
  TEST_ASSERT_TRUE(C->ac_hold);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_ON); /* a new fan demand inside the hold */
  for (int i = 0; i < 10; i++) {
    sim_step(&S);
    TEST_ASSERT_TRUE(C->ac_hold);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  }
  S.w.v_ac = 24.0f; /* recovery: the frozen demand is taken */
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_g_high));
  TEST_ASSERT_FALSE(C->f_ac_incons);
}
/* persistent low input with PF/V_bus disagreement: F_AC_INCONS only */
static void test_r5_2_pf_vbus_disagreement_incons_only(void) {
  q45_vbus = 1.0f;
  q45_hold_to_latch(true, 14.0f);
  q45_vbus = 0.0f;
  TEST_ASSERT_FALSE(C->f_ac_sense);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 61));
}
/* worst-case collision: a routine 600 ms flash op runs in the step just
 * before the low reading is seen. The bound runs from that step (the last
 * conclusive evidence), so the outputs are safe by evidence + 1666 ms. */
static void test_r5_2_flash_op_at_onset_charged(void) {
  cool_drv_g_y1_on();
  /* align with a watchdog kick so the 600 ms op stays inside the kick
   * spacing (a later op is the late-kick all-off path, tested elsewhere) */
  const uint32_t k0 = C->kick.count;
  for (int i = 0; i < 20 && C->kick.count == k0; i++) sim_step(&S);
  TEST_ASSERT_TRUE(C->kick.count != k0);
  S.hw.write_delay_ms = CC_WD_FLASH_OP_MAX_MS; /* one worst-case routine op */
  C->gate_dirty = true;
  C->last_fast = S.now - CC_FAST_TICK_MS;
  const unsigned w0 = S.hw.nwrites;
  sim_step(&S); /* the routine writes run here; the clock jumps */
  TEST_ASSERT_TRUE(S.hw.nwrites > w0);
  const cc_ms_t t_ev = C->ac_evid_at;
  TEST_ASSERT_EQUAL_UINT(w0 + 1, S.hw.nwrites);
  TEST_ASSERT_TRUE(S.now - t_ev >= CC_WD_FLASH_OP_MAX_MS);
  S.w.v_ac = 14.0f;
  cc_ms_t t_safe = CC_NEVER;
  for (int i = 0; i < 30 && t_safe == CC_NEVER; i++) {
    sim_step(&S);
    if (!S.hw.pin[CC_PIN_REQ_M]) t_safe = S.now;
  }
  TEST_ASSERT_TRUE(t_safe != CC_NEVER);
  TEST_ASSERT_TRUE(C->f_ac_incons);
  TEST_ASSERT_EQUAL(t_ev, C->ac_unconf_since);
  TEST_ASSERT_TRUE(trace_first(&S, CC_PIN_REQ_M, false, t_ev) - t_ev <= CC_AC_UNCONF_MAX_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1] || S.hw.pin[CC_PIN_REQ_G] || S.hw.pin[CC_PIN_REQ_W1]);
}
/* no routine flash op starts inside the hold, so none can carry it past
 * the bound; they resume after the latch */
static void test_r5_2_no_routine_flash_in_hold(void) {
  cool_drv_g_y1_on();
  S.hw.write_delay_ms = 600;
  S.w.v_ac = 14.0f;
  sim_step(&S);
  const cc_ms_t since = C->ac_unconf_since;
  const unsigned w0 = S.hw.nwrites;
  while (!C->f_ac_incons && S.now - since < 3000) {
    C->gate_dirty = true;
    C->op_persist_last = S.now - CC_OP_PERSIST_MS;
    const unsigned wb = S.hw.nwrites;
    sim_step(&S);
    if (!C->f_ac_incons) {
      TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
      TEST_ASSERT_EQUAL_UINT(wb, S.hw.nwrites); /* none inside the hold */
    }
  }
  TEST_ASSERT_TRUE(C->f_ac_incons);
  const cc_ms_t t_m = trace_first(&S, CC_PIN_REQ_M, false, since);
  TEST_ASSERT_TRUE(t_m != CC_NEVER);
  TEST_ASSERT_TRUE(t_m - since <= CC_AC_UNCONF_MAX_MS); /* the pin fell inside the bound */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  sim_run_ms(&S, 2500);
  TEST_ASSERT_TRUE(S.hw.nwrites > w0);
}

/* control: inside a genuine switching blank an unconfirmed fan does not stop
 * Y1; once the blank ends with the fan still unconfirmed (status read fails),
 * it does. The blank is modelled by a master-switch command at the fault
 * (the only command that blanks an undriven G's terminal). */
static void test_r4_f4_undriven_fan_unconfirmed_in_real_blank(void) {
  cool_ext_g_y1_on();
  S.w.status_fail = true;
  C->last_cmd[CC_T_RHSW] = S.now;
  const cc_ms_t t0 = S.now;
  sim_step(&S);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]); /* in the blank: no stop */
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_TRUE(first_trace(&S, CC_PIN_REQ_Y1, false, t0) > t0 + 100);
}

/* ================================================================ */
/* F6: a check window delivered after its bound is not a verdict; the G
 * interruption is bounded by the check ceiling and the safe re-close. */

static void ext_w1_closed(cc_mode_t mode, bool y1) {
  sim_init(&S, true, y1, true, CC_PROFILE_DIRECT);
  if (mode != CC_MODE_OFF) sim_set_mode(&S, mode, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ext[CC_W1] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_w1_external));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
}

static cc_ms_t g_chk_t0, g_end;
static void mut_chk(cc_sense_frame_t *f, int i) {
  (void)i;
  f->t_end = g_end;
  f->t_start = g_end - cc_t_win_ms(f->mains_hz);
}
static void late_delivery(cc_ms_t deliver) {
  setUp();
  ext_w1_closed(CC_MODE_OFF, true);
  TEST_ASSERT_TRUE(sim_run_until(&S, 12 * MIN_MS, p_check));
  C->kick.enabled = false; /* the test jumps the clock */
  g_chk_t0 = C->chk_t0;
  S.w.no_frames = true;
  sim_step(&S); /* the blank: no window */
  TEST_ASSERT_EQUAL(CC_M_CHECK, C->master);
  S.w.no_frames = false;
  /* a window acquired inside the 1 s bound, delivered at t0 + deliver */
  g_end = g_chk_t0 + (deliver < CHECK_NO_WINDOW_MS ? deliver : CHECK_NO_WINDOW_MS) - 10;
  S.now = g_chk_t0 + deliver - 100;
  step_with(mut_chk, 0);
  TEST_ASSERT_EQUAL_INT64(g_chk_t0 + deliver, S.now);
  char msg[64];
  snprintf(msg, sizeof(msg), "delivered at +%lld ms", (long long)deliver);
  TEST_ASSERT_NOT_EQUAL_MESSAGE(CC_M_CHECK, C->master, msg);
  if (deliver <= CHECK_NO_WINDOW_MS) TEST_ASSERT_NOT_EQUAL_MESSAGE(CC_CT_TRUST_RETURN, C->ctype, msg);
  else TEST_ASSERT_EQUAL_MESSAGE(CC_CT_TRUST_RETURN, C->ctype, msg);
}
static void test_r3_f6_check_late_delivery(void) {
  static const cc_ms_t d[] = {980, 1000, 1010, 1050};
  for (unsigned i = 0; i < 4; i++) late_delivery(d[i]);
}

/* G may stay interrupted until the full safe re-close (lead ruling #6). The
 * worst case is the check ceiling (1 s with no window, + one step) then the
 * safe re-close: TRUST_RETURN qualification (10 s) and, when Y1 is
 * configured and the probe does not gate the close, R_ADMISSION's Y1
 * min-off from the open (5 min, §3.7), whichever ends later; then the probe,
 * reservation, proof and G re-drive (G_RECLOSE_MAX_MS, measured here). */
#define G_RECLOSE_MAX_MS 2000
static void g_interruption(bool y1) {
  ext_w1_closed(CC_MODE_FAN, y1);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
  TEST_ASSERT_TRUE(run_until_d(65 * MIN_MS, p_check, "f6 g check"));
  const cc_ms_t t_open = S.now;
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  /* No eligible window inside the 1 s bound: no verdict at the ceiling. A
   * sampler stall this long also withholds the kicks (class age, §1.3):
   * that is the watchdog path, bounded separately (WDO reset, boot close).
   * The kick is disabled here to isolate the check path's bound. */
  C->kick.enabled = false;
  S.w.no_frames = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  S.w.no_frames = false;
  TEST_ASSERT_FALSE(C->wd_off);
  const cc_ms_t t_check = S.now - t_open;
  if (C->ctype != CC_CT_TRUST_RETURN) dump("f6 g after");
  TEST_ASSERT_EQUAL(CC_CT_TRUST_RETURN, C->ctype);
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_closed, "f6 g reclose"));
  const cc_ms_t t_close = S.now - t_open;
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
  const cc_ms_t t_g = S.now - t_open;
  const cc_ms_t wait = CHECK_NO_WINDOW_MS + 100 + CC_TRUST_RETURN_MS;
  const cc_ms_t gate = y1 && !cc_core_probe_gates_close(C) && wait < CC_Y_MIN_OFF_MS ? CC_Y_MIN_OFF_MS : wait;
  printf("f6 G (y1 %d): check %lld ms, re-closed %lld ms, G back %lld ms (gate %lld + re-close %d)\n", y1,
         (long long)t_check, (long long)t_close, (long long)t_g, (long long)gate, G_RECLOSE_MAX_MS);
  TEST_ASSERT_TRUE(t_check <= CHECK_NO_WINDOW_MS + 100);
  TEST_ASSERT_TRUE(t_g <= gate + G_RECLOSE_MAX_MS);
}
static void test_r3_f6_g_interruption_bound(void) { g_interruption(false); }
static void test_r3_f6_g_interruption_bound_y1_admission(void) { g_interruption(true); }

/* Review round 4 #5: CHECK with an ambiguous reading (AMBIG_WAIT), then a
 * resolving window acquired ending at E and delivered at D (ms from the
 * check's open), swept just before, at and after the 2.3 s ceiling. A
 * verdict needs E <= 2300 and D <= 2300; otherwise no verdict
 * (TRUST_RETURN). G pin-to-pin (fall at the check open, rise after the
 * re-close) is measured per case. Windows between ~1.9 s and D: none
 * (T_AMB = 2.0 s would otherwise turn a later ambiguous window into K). */
typedef struct {
  cc_ms_t e, d;
  bool verdict;
} amb_case_t;
static void amb_resolve(const amb_case_t *k) {
  setUp();
  ext_w1_closed(CC_MODE_FAN, false);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
  TEST_ASSERT_TRUE(run_until_d(65 * MIN_MS, p_check, "f5 amb check"));
  C->kick.enabled = false; /* the test places windows off the step grid */
  const cc_ms_t t0 = C->chk_t0;
  const cc_ms_t g_fall = first_trace(&S, CC_PIN_REQ_G, false, t0 - 100);
  TEST_ASSERT_TRUE(g_fall != CC_NEVER && g_fall <= t0);
  /* ambiguous windows: the check enters READ and waits */
  S.w.force_amb[CC_W1] = true;
  while (C->chk != CC_CHK_READ && S.now < t0 + 1500) sim_step(&S);
  TEST_ASSERT_EQUAL(CC_CHK_READ, C->chk);
  TEST_ASSERT_EQUAL(CC_M_CHECK, C->master);
  while (S.now + 100 < t0 + 1900) sim_step(&S);
  S.w.force_amb[CC_W1] = false;
  /* no windows until the resolving one */
  S.w.no_frames = true;
  while (S.now + 200 <= t0 + k->d) sim_step(&S);
  S.w.no_frames = false;
  char msg[96];
  snprintf(msg, sizeof(msg), "end +%lld delivered +%lld", (long long)k->e, (long long)k->d);
  if (C->master == CC_M_CHECK) {
    g_end = t0 + k->e;
    S.now = t0 + k->d - 100;
    step_with(mut_chk, 0);
    S.w.freeze_frame = false;
    TEST_ASSERT_EQUAL_INT64(t0 + k->d, S.now);
  }
  TEST_ASSERT_NOT_EQUAL_MESSAGE(CC_M_CHECK, C->master, msg);
  if (k->verdict) {
    TEST_ASSERT_NOT_EQUAL_MESSAGE(CC_CT_TRUST_RETURN, C->ctype, msg);
    TEST_ASSERT_TRUE_MESSAGE(C->ch[CC_W1].external, msg); /* the resolving window: W1 fed from outside */
  } else {
    TEST_ASSERT_EQUAL_MESSAGE(CC_CT_TRUST_RETURN, C->ctype, msg);
  }
  const cc_ms_t t_end_chk = S.now;
  TEST_ASSERT_TRUE_MESSAGE(run_until_d(10 * MIN_MS, p_g_high, "f5 amb g back"), msg);
  const cc_ms_t g_rise = S.now;
  const cc_ms_t wait = k->verdict ? 0 : CC_TRUST_RETURN_MS;
  printf("r4 #5 %s: verdict %d, check ended +%lld, G down %lld ms\n", msg, k->verdict,
         (long long)(t_end_chk - t0), (long long)(g_rise - g_fall));
  TEST_ASSERT_TRUE_MESSAGE(t_end_chk - t0 <= CHECK_AMB_MAX_MS + 100, msg);
  TEST_ASSERT_TRUE_MESSAGE(g_rise - g_fall <= (t_end_chk - g_fall) + wait + G_RECLOSE_MAX_MS, msg);
}
static void test_r4_f5_check_ambiguous_resolving_sweep(void) {
  static const amb_case_t c[] = {
      {2200, 2200, true},  {2290, 2300, true},  {2300, 2300, true},  /* before / at the ceiling */
      {2290, 2310, false}, {2200, 2400, false},                      /* on time, delivered late */
      {2310, 2310, false}, {2400, 2400, false}, {2390, 2400, false}, /* acquired after */
  };
  for (unsigned i = 0; i < sizeof(c) / sizeof(c[0]); i++) amb_resolve(&c[i]);
}
/* ================================================================ */
/* F7: a configuration staged during a proof is not stranded by an AC loss
 * that ends the proof; in `lost` the configuration stop is not taken (W1
 * and G ride through, precedence 2 over 5). */

static void test_r3_f7_staged_cfg_survives_ac_loss(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "f7 proving"));
  S.hw.nlog = 0;
  S.hw.ntrace = 0;
  const cc_c10_t sp = (cc_c10_t)(S.cfg.frost_sp + 10);
  S.cfg.frost_sp = sp;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  TEST_ASSERT_TRUE(C->cfg_next_valid); /* staged: a proof is running */
  S.w.ac_fail = true;
  sim_run_ms(&S, 500);
  S.w.ac_fail = false;
  const cc_ms_t t_ret = S.now;
  /* the loss interrupted the proof: proof_hold, lifted automatically */
  TEST_ASSERT_TRUE(run_until_d(30 * MIN_MS, p_closed, "f7 reclose"));
  TEST_ASSERT_EQUAL_INT16(sp, C->cfg.frost_sp);
  TEST_ASSERT_FALSE(C->cfg_next_valid);
  TEST_ASSERT_EQUAL_UINT(1, log_count(&S, CC_LOG_CONFIG_CHANGE, 0x100));
  const cc_ms_t t_inst = log_time_a(&S, CC_LOG_CONFIG_CHANGE, 0x100);
  const cc_ms_t rise = first_trace(&S, CC_PIN_REQ_M, true, t_ret);
  TEST_ASSERT_TRUE(rise != CC_NEVER);
  TEST_ASSERT_TRUE(t_inst <= rise);
}

static void cfg_change_in_lost(bool hold) {
  heat_closed_w1_on(CC_FAN_ON);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  S.hw.ntrace = 0;
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  const cc_ms_t t_cfg = S.now;
  S.cfg.frost_sp = (cc_c10_t)(S.cfg.frost_sp + 10);
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]); /* rides through */
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  if (hold) {
    sim_run_ms(&S, 2000); /* the loss outlasts T_C_LOST: shutdown */
    const cc_ms_t rh = first_trace(&S, CC_PIN_RUN_HOLD, true, t_cfg);
    const cc_ms_t w1 = first_trace(&S, CC_PIN_REQ_W1, false, t_cfg);
    TEST_ASSERT_TRUE(rh != CC_NEVER && w1 != CC_NEVER);
    TEST_ASSERT_TRUE(w1 >= rh); /* the shutdown's order, not the configuration stop */
    return;
  }
  sim_run_ms(&S, 300);
  S.w.ac_fail = false;
  const cc_ms_t t_ret = S.now;
  sim_run_ms(&S, 3000);
  const cc_ms_t w1 = first_trace(&S, CC_PIN_REQ_W1, false, t_cfg);
  const cc_ms_t g = first_trace(&S, CC_PIN_REQ_G, false, t_cfg);
  TEST_ASSERT_TRUE(w1 == CC_NEVER || w1 >= t_ret);
  TEST_ASSERT_TRUE(g == CC_NEVER || g >= t_ret);
  TEST_ASSERT_TRUE(w1 != CC_NEVER); /* the stop is taken at the return */
}
static void test_r3_f7_cfg_change_in_lost_rides_through(void) { cfg_change_in_lost(false); }
static void test_r3_f7_cfg_change_in_lost_then_shutdown(void) { cfg_change_in_lost(true); }

/* ================================================================ */
/* F8: the Y1 charge and the edge are made at different steps; the edge step
 * re-evaluates every prerequisite on a window taken after the charge. */

static bool g_hook_armed;
static cc_ms_t g_hook_at;
static void hook_ext_w1(void *ctx, unsigned slot) {
  sim_t *s = (sim_t *)ctx;
  if (!g_hook_armed || slot / 2 != CC_KEY_COUNTERS) return;
  if (!s->core.ch[CC_Y1].want || s->hw.pin[CC_PIN_REQ_Y1]) return;
  g_hook_armed = false;
  g_hook_at = s->now;
  s->w.ext[CC_W1] = true; /* W1 energised from outside during the charge write */
}
static void test_r3_f8_prereq_change_during_charge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  const uint32_t n0 = C->y1_nstarts;
  g_hook_armed = true;
  g_hook_at = CC_NEVER;
  S.hw.write_hook = hook_ext_w1;
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  sim_run_ms(&S, MIN_MS);
  S.hw.write_hook = NULL;
  TEST_ASSERT_TRUE(g_hook_at != CC_NEVER);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, first_trace(&S, CC_PIN_REQ_Y1, true, g_hook_at));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_TRUE(C->y1_nstarts >= n0 + 1); /* the charge stands (conservative) */
}

static void test_r3_f8_charge_torn_no_edge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  const uint32_t n0 = C->y1_nstarts;
  const unsigned w0 = S.hw.nwrites;
  S.hw.tear_write = 1; /* the next write (the charge) lands torn; power is cut */
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  sim_run_ms(&S, 3000);
  TEST_ASSERT_TRUE(S.hw.power_cut);
  TEST_ASSERT_EQUAL_UINT(w0, S.hw.nwrites);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  S.hw.power_cut = false;
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT32(n0, C->y1_nstarts); /* the older copy */
}

static bool p_charge_pending(const sim_t *s) {
  return s->core.y1_charge_pending && !s->hw.pin[CC_PIN_REQ_Y1];
}
static void test_r3_f8_reset_while_pending_keeps_charge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  const uint32_t n0 = C->y1_nstarts;
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_charge_pending));
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT32(n0 + 1, C->y1_nstarts);
}

/* Round 4 F6: a routine blocking write (here the fast-tick gate flush) in the
 * step that would make the Y1 edge ages that step's window and can cross the
 * charge slack. The edge must wait for a window acquired after the write, and
 * the conservative rolling-window charge must be within SLACK of the actual
 * pin rise. The routine write is scheduled by marking the gate dirty and the
 * fast tick due (injected state: the scheduling only, not the evidence). */
static bool g6_veto;        /* the hook energises W1 from outside (a Y1 veto) */
static bool g6_armed;
static cc_ms_t g6_write_end; /* HAL time the routine write finished */
static void hook_r4_f6(void *ctx, unsigned slot) {
  sim_t *s = (sim_t *)ctx;
  if (!g6_armed || slot / 2 != CC_KEY_GATE) return;
  g6_armed = false;
  g6_write_end = s->now; /* the sim advanced the clock by write_delay_ms */
  s->hw.write_delay_ms = 0;
  if (g6_veto) s->w.ext[CC_W1] = true;
}
/* steps from the charge-pending step to the Y1 edge with no injected write */
static int r4_f6_baseline_steps(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_charge_pending));
  for (int k = 1; k <= 20; k++) {
    sim_step(&S);
    if (S.hw.pin[CC_PIN_REQ_Y1]) return k;
  }
  TEST_FAIL_MESSAGE("no baseline Y1 edge");
  return -1;
}
/* kick: false isolates the edge logic from the late-kick all-off (injected
 * state, as in the clock-jump tests); true is the full model, where a write
 * long enough to cross the slack also overruns the kick spacing. */
static void r4_f6_case(int delay, bool veto, bool kick) {
  char msg[64];
  snprintf(msg, sizeof msg, "delay %d veto %d kick %d", delay, (int)veto, (int)kick);
  const int k = r4_f6_baseline_steps();
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 6 * MIN_MS);
  const uint32_t n0 = C->y1_nstarts;
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_charge_pending));
  for (int i = 1; i < k; i++) sim_step(&S);
  TEST_ASSERT_FALSE_MESSAGE(S.hw.pin[CC_PIN_REQ_Y1], msg);
  TEST_ASSERT_TRUE_MESSAGE(C->y1_charge_pending, msg);
  const cc_ms_t t_charge = C->y1_charge_step;
  if (!kick) C->kick.enabled = false;
  /* the next step is the edge step: a routine gate write runs in it */
  C->gate_dirty = true;
  C->last_fast = S.now + 100 - CC_FAST_TICK_MS;
  g6_veto = veto;
  g6_armed = true;
  g6_write_end = CC_NEVER;
  S.hw.write_delay_ms = (cc_ms_t)delay;
  S.hw.write_hook = hook_r4_f6;
  const cc_ms_t t_edge_step = S.now + 100;
  sim_run_ms(&S, 5000);
  S.hw.write_hook = NULL;
  S.hw.write_delay_ms = 0;
  TEST_ASSERT_TRUE_MESSAGE(g6_write_end != CC_NEVER, msg); /* the routine write ran */
  TEST_ASSERT_TRUE_MESSAGE(g6_write_end >= t_edge_step + delay, msg);
  const cc_ms_t rise = first_trace(&S, CC_PIN_REQ_Y1, true, t_edge_step - 100);
  printf("r4 #6 %s: charge +%lld, write end +%lld, Y1 rise %s%lld, stamp %lld before rise, n %u, wd_off %d\n",
         msg, (long long)(t_charge - t_edge_step), (long long)(g6_write_end - t_edge_step),
         rise == CC_NEVER ? "never " : "+", (long long)(rise == CC_NEVER ? 0 : rise - t_edge_step),
         (long long)(rise == CC_NEVER ? 0 : rise - C->y1_charge_step), C->y1_nstarts, (int)C->wd_off);
  /* never an edge on the pre-write window, whatever else happens */
  TEST_ASSERT_TRUE_MESSAGE(rise == CC_NEVER || rise >= g6_write_end + 100, msg);
  if (veto) {
    /* the veto that arrived during the write is honoured */
    TEST_ASSERT_EQUAL_INT64_MESSAGE(CC_NEVER, rise, msg);
    TEST_ASSERT_TRUE_MESSAGE(C->y1_nstarts >= n0 + 1, msg); /* the charge stands */
    return;
  }
  if (kick && C->wd_off) return; /* the late-kick all-off took the outputs */
  TEST_ASSERT_FALSE_MESSAGE(C->wd_off, msg);
  TEST_ASSERT_TRUE_MESSAGE(rise != CC_NEVER, msg);
  /* the persisted charge (re-stamped if the write crossed SLACK) is within
   * SLACK of the actual pin rise: the conservative rolling-window entry */
  TEST_ASSERT_TRUE_MESSAGE(rise - C->y1_charge_step <= CC_Y1_CHARGE_SLACK_MS, msg);
  if (rise - t_charge > CC_Y1_CHARGE_SLACK_MS) TEST_ASSERT_TRUE_MESSAGE(C->y1_charge_step > t_charge, msg);
  TEST_ASSERT_EQUAL_UINT32_MESSAGE(n0 + 1, C->y1_nstarts, msg); /* one start, never two */
}
static void test_r4_f6_routine_write_ages_edge_evidence(void) {
  /* the charge is 100 ms old at the edge step; delay >= 900 crosses SLACK */
  static const int d_iso[] = {0, 200, 700, 850, 899, 900, 950, 1000, 1200};
  for (unsigned i = 0; i < sizeof d_iso / sizeof d_iso[0]; i++) r4_f6_case(d_iso[i], false, false);
  /* full model, kick live: short writes and slack-crossing writes */
  static const int d_full[] = {0, 200, 900, 1200};
  for (unsigned i = 0; i < sizeof d_full / sizeof d_full[0]; i++) r4_f6_case(d_full[i], false, true);
}
static void test_r4_f6_veto_during_routine_write(void) {
  static const int d[] = {0, 200, 950};
  for (unsigned i = 0; i < sizeof d / sizeof d[0]; i++) {
    r4_f6_case(d[i], true, false);
    r4_f6_case(d[i], true, true);
  }
}

/* ================================================================ */
/* F9: V0 is placed against the AC_FAIL edge and is conservative for any
 * grid phase on a monotone ramp. */

static void ring_at(cc_vring_t *r, cc_ms_t newest_end, int n, float (*v)(cc_ms_t), const int *jit) {
  cc_vring_init(r);
  for (int i = n - 1; i >= 0; i--) {
    const cc_ms_t end = newest_end - 10 * i + (jit ? jit[i] : 0);
    cc_vring_push_at(r, end, v(end - 5), true); /* a 10 ms mean = V at its midpoint */
  }
}
static float ramp_up(cc_ms_t t) { return 2.0f + 0.001f * (float)(t - 1000); }
static float ramp_dn(cc_ms_t t) { return 2.5f - 0.001f * (float)(t - 1000); }

static void test_r3_f9_newest_not_at_edge(void) {
  cc_vring_t r, s;
  ring_at(&r, 1050, 6, ramp_up, NULL); /* ends 1000..1050 */
  cc_vring_snapshot_before(&r, 1062, &s); /* slot 0 must end in [1052, 1062] */
  TEST_ASSERT_FALSE(cc_vring_valid(&s));
  float v0;
  TEST_ASSERT_FALSE(cc_vring_v0(&s, &v0));
  cc_lg_params_t p;
  cc_lg_params(false, 0.0f, 15.0f, 25.0f, true, &p);
  TEST_ASSERT_EQUAL_FLOAT(CC_LG_V0_NO_HISTORY, p.v0_hi);
  /* control: the same ring against an edge it fits */
  cc_vring_snapshot_before(&r, 1055, &s);
  TEST_ASSERT_TRUE(cc_vring_valid(&s));
}

static void test_r3_f9_gap_in_window(void) {
  cc_vring_t r, s;
  static const int jit[6] = {0, -4, -4, -4, -4, -4}; /* slot 1 ends 1046: gap 14 > 12 */
  ring_at(&r, 1060, 6, ramp_up, jit);
  cc_vring_snapshot_before(&r, 1060, &s);
  TEST_ASSERT_FALSE(cc_vring_valid(&s));
}

static void test_r3_f9_v0_conservative_any_phase(void) {
  float (*ramps[2])(cc_ms_t) = {ramp_up, ramp_dn};
  static const int jit[3][8] = {
      {0, 0, 0, 0, 0, 0, 0, 0}, {1, -1, 1, -1, 1, -1, 1, -1}, {-1, 1, -1, 1, 0, -1, 1, 0}};
  unsigned checked = 0;
  for (int rmp = 0; rmp < 2; rmp++)
    for (int ph = 0; ph < 10; ph++)
      for (int j = 0; j < 3; j++) {
        const cc_ms_t edge = 1200;
        cc_vring_t r, s;
        ring_at(&r, edge - ph, 8, ramps[rmp], jit[j]);
        cc_vring_snapshot_before(&r, edge, &s);
        if (!cc_vring_valid(&s)) continue; /* jitter pushed a slot outside its interval: no-history */
        float v0;
        TEST_ASSERT_TRUE(cc_vring_v0(&s, &v0));
        const float truth = ramps[rmp](edge - 55);
        char msg[80];
        snprintf(msg, sizeof(msg), "ramp %d phase %d jit %d: v0 %.4f < V(edge-55) %.4f", rmp, ph, j, v0, truth);
        TEST_ASSERT_TRUE_MESSAGE(v0 >= truth - 1e-6f, msg);
        cc_lg_params_t pe, pt;
        cc_lg_params(true, v0, 15.0f, 25.0f, true, &pe);
        cc_lg_params(true, truth, 15.0f, 25.0f, true, &pt);
        TEST_ASSERT_TRUE(pe.v_req >= pt.v_req - 1e-6f);
        /* round 4 Q3: V0 is used only through V0_hi -> V_REQ -> V_STOP (and
         * E_adm through V_STOP); the guaranteed branch uses RING_VALID, not
         * V0. Power §3.2: V0_hi must bound the true start from above, so a
         * higher V0 stops earlier and admits less: max(slot 4, slot 5). */
        TEST_ASSERT_TRUE(pe.v_stop >= pt.v_stop - 1e-6f);
        TEST_ASSERT_TRUE(cc_lg_e_adm(&pe, 2.40f) <= cc_lg_e_adm(&pt, 2.40f) + 1e-6f);
        TEST_ASSERT_EQUAL(pt.guaranteed, pe.guaranteed);
        checked++;
      }
  TEST_ASSERT_TRUE(checked >= 40);
}

/* ================================================================ */
/* Q-FW-48 (lead ruling): a proof with V_AC below NO_AC after its blank is
 * inconclusive, not failed: outputs safe, the attempt not counted, the
 * epoch's one failed proof not used; retry once the line has been above
 * V_LL for 10 s; three consecutive inconclusive proofs raise the low-line
 * advisory (not an output fault); a conclusive outcome ends the run. */

static void q48_dip_in_proof(void) {
  TEST_ASSERT_TRUE(run_until_d(15 * MIN_MS, p_proving, "q48 proving"));
  S.w.v_ac = 14.0f; /* NO_AC, AC_FAIL clear: inside the Q-FW-45 hold */
  sim_run_ms(&S, 500);
  S.w.v_ac = 24.0f;
}
static void q48_no_output_fault(void) {
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_FALSE(C->last_proof_failed_epoch);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(C->f_ac_sense);
  TEST_ASSERT_FALSE(C->e8_nvs);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 62));
}

static void test_q48_inconclusive_not_counted(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "q48 proving"));
  const uint32_t a0 = C->proof_attempt;
  const uint32_t ep0 = C->epoch;
  TEST_ASSERT_TRUE(a0 >= 1);
  S.w.v_ac = 14.0f;
  sim_run_ms(&S, 500);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL_UINT32(a0 - 1, C->proof_attempt); /* not counted */
  TEST_ASSERT_EQUAL_UINT32(ep0, C->epoch);
  TEST_ASSERT_FALSE(sim_resv_present(&S)); /* erased: no interrupted proof at a reboot */
  TEST_ASSERT_TRUE(C->ll_wait);
  TEST_ASSERT_EQUAL_UINT(1, C->inconcl_run);
  TEST_ASSERT_FALSE(cc_core_low_line_advisory(C));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROOF_ROW, 120));
  q48_no_output_fault();
}

/* A reboot after an inconclusive proof finds no reservation: no
 * interrupted-proof outcome is charged to it. */
static void test_q48_reboot_after_inconclusive_no_charge(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  q48_dip_in_proof();
  TEST_ASSERT_TRUE(C->ll_wait);
  sim_reboot(&S, true);
  sim_run_ms(&S, 2000);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_FALSE(C->last_proof_failed_epoch);
}

/* the retry waits for 10 s continuously above V_LL (V_bus above the band
 * top), not before, and then closes */
static void test_q48_retry_after_10s_above_vll(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "q48 proving"));
  S.w.v_ac = 14.0f;
  /* Q-FW-50: above the operative V_LL band top (16.62 V) but inside the
   * V_bus measurement error: not yet "above V_LL" */
  S.w.v_bus = CC_V_BUS_ABOVE_LL - 0.02f;
  TEST_ASSERT_TRUE(S.w.v_bus > 16.62f);
  sim_run_ms(&S, 500);
  S.w.v_ac = 24.0f;
  TEST_ASSERT_TRUE(C->ll_wait);
  const unsigned m0 = S.hw.m_rises;
  sim_run_ms(&S, 3 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises); /* never above V_LL: no retry */
  TEST_ASSERT_TRUE(C->ll_wait);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  /* the provisional constant: band top plus a positive error, ruled
   * against the withdrawn 18.13 V */
  TEST_ASSERT_TRUE(CC_V_BUS_ABOVE_LL > 16.62f && CC_V_BUS_ABOVE_LL < 18.0f);
  /* above V_LL, interrupted once at 6 s: the 10 s restart from the dip */
  S.w.v_bus = 17.0f;
  sim_run_ms(&S, 6000);
  S.w.v_bus = CC_V_BUS_ABOVE_LL - 0.02f;
  sim_step(&S);
  S.w.v_bus = 17.0f;
  const cc_ms_t t_ok = S.now;
  cc_ms_t t_rise = CC_NEVER;
  for (int i = 0; i < 1200 && t_rise == CC_NEVER; i++) {
    sim_step(&S);
    if (S.hw.m_rises > m0) t_rise = S.now;
  }
  TEST_ASSERT_TRUE_MESSAGE(t_rise != CC_NEVER, "retried");
  TEST_ASSERT_TRUE(t_rise - t_ok >= CC_LL_RETRY_MS);
  TEST_ASSERT_FALSE(C->ll_wait);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROBE_RAW, 331));
  TEST_ASSERT_TRUE(run_until_d(2 * MIN_MS, p_closed, "q48 retry closes"));
  TEST_ASSERT_EQUAL_UINT(0, C->inconcl_run);
  q48_no_output_fault();
}

/* three consecutive inconclusive proofs: advisory, no output fault; a pass
 * clears it */
static void test_q48_three_inconclusive_advisory(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  for (unsigned n = 1; n <= 3; n++) {
    q48_dip_in_proof();
    TEST_ASSERT_EQUAL_UINT(n, C->inconcl_run);
    TEST_ASSERT_EQUAL(n >= CC_INCONCL_ADVISORY_N, cc_core_low_line_advisory(C));
    TEST_ASSERT_EQUAL(n >= CC_INCONCL_ADVISORY_N, sim_log_has(&S, CC_LOG_INFO, 120));
    q48_no_output_fault();
  }
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_closed, "q48 pass"));
  TEST_ASSERT_FALSE(cc_core_low_line_advisory(C));
  TEST_ASSERT_EQUAL_UINT(0, C->inconcl_run);
  q48_no_output_fault();
}

/* a failed proof between inconclusive ones ends the run (consecutive) */
static void test_q48_failed_proof_resets_run(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  q48_dip_in_proof();
  q48_dip_in_proof();
  TEST_ASSERT_EQUAL_UINT(2, C->inconcl_run);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "q48 proving 3"));
  S.w.force_amb[CC_T_RHSW] = true; /* a conclusive non-pass */
  sim_run_ms(&S, 400);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(0, C->inconcl_run);
  TEST_ASSERT_FALSE(cc_core_low_line_advisory(C));
}

/* the erase of an inconclusive proof's reservation fails: E8, the record
 * stays (read as an interrupted proof later: the conservative reading) */
static void test_q48_erase_fail_e8(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "q48 proving"));
  S.hw.fail_erases = 1000;
  S.w.v_ac = 14.0f;
  sim_run_ms(&S, 500);
  TEST_ASSERT_TRUE(C->e8_nvs);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 8));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_TRUE(sim_resv_present(&S));
}

/* ================================================================ */
/* Round 5 #3: Q-FW-48 path parity. A proof cut by a confirmed sub-16 V dip
 * (AC_FAIL: power_step LOST entry) with MCU continuity is inconclusive at
 * the same-session return, as on the unconfirmed path: REQ_M falls at the
 * loss, the reservation stays through the loss (no flash), and at the
 * return it is erased, the attempt not counted, no proof_hold, the run
 * counted, the retry after 10 s above V_LL. A reset inside the loss keeps
 * the existing interrupted reading; hardware trips keep their own path. */
static cc_ms_t r53_loss_at, r53_ret_at;
static void r53_confirmed_dip_in_proof(cc_ms_t loss_ms) {
  TEST_ASSERT_TRUE(run_until_d(15 * MIN_MS, p_proving, "r53 proving"));
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  S.w.ac_fail = true;
  S.w.v_ac = 0.0f;
  sim_step(&S);
  r53_loss_at = S.now;
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_TRUE(C->proof_dip);
  sim_run_ms(&S, loss_ms);
  TEST_ASSERT_TRUE(sim_resv_present(&S)); /* no flash in the loss */
  S.w.ac_fail = false;
  S.w.v_ac = 24.0f;
  r53_ret_at = S.now;
}
static void r53_returned(void) {
  for (int i = 0; i < 100 && C->power == CC_POWER_LOST; i++) sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
}
static void test_r5_3_confirmed_dip_inconclusive(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "r53 proving"));
  const uint32_t a0 = C->proof_attempt;
  TEST_ASSERT_TRUE(a0 >= 1);
  S.hw.ntrace = 0;
  S.hw.nlog = 0;
  const unsigned m0 = S.hw.m_rises;
  r53_confirmed_dip_in_proof(600); /* inside T_C_LOST: no shutdown commit */
  r53_returned();
  /* REQ_M: one fall at the loss, no rise through the dip and return */
  TEST_ASSERT_EQUAL_UINT(1, trace_count(&S, CC_PIN_REQ_M, false, 0, S.now + 1));
  TEST_ASSERT_TRUE(trace_first(&S, CC_PIN_REQ_M, false, 0) <= r53_loss_at);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  /* disposition: inconclusive, not interrupted */
  TEST_ASSERT_EQUAL_UINT32(a0 - 1, C->proof_attempt);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  TEST_ASSERT_FALSE(C->proof_dip);
  TEST_ASSERT_TRUE(C->ll_wait);
  TEST_ASSERT_TRUE(C->ll_retry_pending);
  TEST_ASSERT_EQUAL_UINT(1, C->inconcl_run);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROOF_ROW, 120));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_PROOF_ROW, 100));
  TEST_ASSERT_FALSE(cc_core_low_line_advisory(C));
  q48_no_output_fault();
  /* the retry: not before 10 s above V_LL after the return */
  cc_ms_t t_rise = CC_NEVER;
  for (int i = 0; i < 3000 && t_rise == CC_NEVER; i++) {
    sim_step(&S);
    if (S.hw.m_rises > m0) t_rise = S.now;
  }
  TEST_ASSERT_TRUE(t_rise != CC_NEVER);
  TEST_ASSERT_TRUE(t_rise - r53_ret_at >= CC_LL_RETRY_MS);
  TEST_ASSERT_FALSE(C->ll_retry_pending);
  TEST_ASSERT_TRUE(run_until_d(2 * MIN_MS, p_closed, "r53 retry closes"));
  TEST_ASSERT_EQUAL_UINT(0, C->inconcl_run);
  q48_no_output_fault();
}
/* three consecutive confirmed-dip proofs: the advisory, no output fault */
static void test_r5_3_confirmed_dips_advisory(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  for (unsigned n = 1; n <= 3; n++) {
    r53_confirmed_dip_in_proof(600);
    r53_returned();
    TEST_ASSERT_EQUAL_UINT(n, C->inconcl_run);
    TEST_ASSERT_EQUAL(n >= CC_INCONCL_ADVISORY_N, cc_core_low_line_advisory(C));
    q48_no_output_fault();
  }
  /* mixed paths count in the same run: an unconfirmed dip is the 4th */
  q48_dip_in_proof();
  TEST_ASSERT_EQUAL_UINT(4, C->inconcl_run);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_closed, "r53 pass"));
  TEST_ASSERT_FALSE(cc_core_low_line_advisory(C));
}
/* a reset inside the loss: no RAM continuity, the reservation is found at
 * boot and read as an interrupted proof (the unknown-outcome reading) */
static void test_r5_3_reset_in_dip_stays_interrupted(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  r53_confirmed_dip_in_proof(1000);
  sim_reboot(&S, true);
  sim_run_ms(&S, 2000);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_EQUAL_UINT(0, C->inconcl_run);
}
/* a hardware trip in the loss keeps its own fault path: the proof is
 * still inconclusive, but the trip latch stands and no close follows */
static void test_r5_3_dip_hw_trip_not_overridden(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  const unsigned m0 = S.hw.m_rises;
  r53_confirmed_dip_in_proof(200);
  S.w.ac_fail = true;
  S.w.v_ac = 0.0f;
  S.hw.lockout_sticky = true;
  sim_run_ms(&S, 400);
  TEST_ASSERT_TRUE(C->f_lockout_both);
  S.w.ac_fail = false;
  S.w.v_ac = 24.0f;
  r53_returned();
  TEST_ASSERT_TRUE(C->f_lockout_both);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(1, C->inconcl_run);
  sim_run_ms(&S, 60000);
  TEST_ASSERT_TRUE(C->f_lockout_both);
  TEST_ASSERT_EQUAL_UINT(m0 + 1, S.hw.m_rises); /* only the cut proof's edge */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
/* qualified, retry delayed by another gate, then V_bus drops below V_LL
 * again before the retry edge: a new full 10 s from the recovery */
static void test_r5_3_second_drop_rearms_full_10s(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  q48_dip_in_proof();
  const cc_ms_t t_ret = S.now;
  TEST_ASSERT_TRUE(C->ll_wait);
  const unsigned m0 = S.hw.m_rises;
  C->gate.master_open = 1; /* model: another close gate delays the retry */
  for (int i = 0; i < 200 && C->ll_wait; i++) sim_step(&S);
  TEST_ASSERT_FALSE(C->ll_wait);
  TEST_ASSERT_TRUE(S.now - t_ret >= CC_LL_RETRY_MS);
  TEST_ASSERT_TRUE(C->ll_retry_pending);
  sim_run_ms(&S, 3000);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  S.w.v_bus = 16.0f; /* below V_LL, one step */
  sim_step(&S);
  TEST_ASSERT_TRUE(C->ll_wait);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROBE_RAW, 332));
  S.w.v_bus = 30.0f;
  C->gate.master_open = 0;
  const cc_ms_t t_ok = S.now;
  cc_ms_t t_rise = CC_NEVER;
  for (int i = 0; i < 1200 && t_rise == CC_NEVER; i++) {
    sim_step(&S);
    if (S.hw.m_rises > m0) t_rise = S.now;
  }
  TEST_ASSERT_TRUE(t_rise != CC_NEVER);
  TEST_ASSERT_TRUE(t_rise - t_ok >= CC_LL_RETRY_MS);
  TEST_ASSERT_FALSE(C->ll_retry_pending);
}

/* ================================================================ */
/* Round 6 #2 (Q-FW-48): the loss cut is immediate whatever confirmed it,
 * but only a status-valid V_AC below NO_AC (sub-16 V) seen in that loss,
 * with MCU continuity, makes the cut proof inconclusive. A loss indication
 * at normal voltage (PFB_OK alone; AC_FAIL with V_AC still 24 V) or at an
 * unknown voltage (non-finite V_AC, a failed status read) keeps the
 * interrupted reading: proof_hold, the attempt counted, no low-line retry,
 * no advisory run. kind: 0 PFB-only at 24 V, 1 AC_FAIL at 24 V, 2 AC_FAIL
 * with V_AC unknown (a failed status read inside), 3 as 2 but a valid
 * sub-16 V reading arrives later in the same loss (inconclusive). */
static void r62_loss(int kind) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(run_until_d(5 * MIN_MS, p_proving, "r62 proving"));
  const uint32_t a0 = C->proof_attempt;
  TEST_ASSERT_TRUE(a0 >= 1);
  const unsigned m0 = S.hw.m_rises;
  S.hw.nlog = 0;
  S.hw.ntrace = 0;
  if (kind == 0) S.w.pfb_false_loss = true;
  else if (kind == 1) S.w.acf_lag = true;
  else {
    S.w.ac_fail = true;
    S.w.v_ac_nan = true;
  }
  sim_step(&S);
  const cc_ms_t t_loss = S.now;
  /* the cut is immediate in every case */
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_TRUE(trace_first(&S, CC_PIN_REQ_M, false, 0) <= t_loss);
  TEST_ASSERT_TRUE(C->proof_cut);
  TEST_ASSERT_FALSE(C->proof_dip);
  if (kind >= 2) {
    S.w.status_fail = true; /* no evidence either way */
    sim_run_ms(&S, 300);
    S.w.status_fail = false;
    TEST_ASSERT_FALSE(C->proof_dip);
    if (kind == 3) {
      S.w.v_ac_nan = false; /* a valid 0 V reading (ac_fail) */
      sim_step(&S);
      TEST_ASSERT_TRUE(C->proof_dip);
    }
    sim_run_ms(&S, 200);
  }
  /* kind 0: one step only, inside HU12's > 100 ms dwell (no F_AC_INCONS) */
  TEST_ASSERT_TRUE(sim_resv_present(&S)); /* no flash in the loss */
  S.w.pfb_false_loss = false;
  S.w.acf_lag = false;
  S.w.ac_fail = false;
  S.w.v_ac_nan = false;
  S.w.v_ac = 24.0f;
  const cc_ms_t t_ret = S.now;
  r53_returned();
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(C->proof_cut);
  TEST_ASSERT_FALSE(C->proof_dip);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  if (kind == 3) {
    TEST_ASSERT_EQUAL_UINT32(a0 - 1, C->proof_attempt);
    TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
    TEST_ASSERT_TRUE(C->ll_wait);
    TEST_ASSERT_EQUAL_UINT(1, C->inconcl_run);
    TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROOF_ROW, 120));
    TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_PROOF_ROW, 100));
    cc_ms_t t_rise = CC_NEVER;
    for (int i = 0; i < 3000 && t_rise == CC_NEVER; i++) {
      sim_step(&S);
      if (S.hw.m_rises > m0) t_rise = S.now;
    }
    TEST_ASSERT_TRUE(t_rise != CC_NEVER);
    TEST_ASSERT_TRUE(t_rise - t_ret >= CC_LL_RETRY_MS);
    return;
  }
  /* interrupted: proof_hold, the attempt counted, no low-line path */
  TEST_ASSERT_EQUAL_UINT32(a0, C->proof_attempt);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROOF_ROW, 100));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_PROOF_ROW, 120));
  TEST_ASSERT_FALSE(C->ll_wait);
  TEST_ASSERT_FALSE(C->ll_retry_pending);
  TEST_ASSERT_EQUAL_UINT(0, C->inconcl_run);
  TEST_ASSERT_FALSE(cc_core_low_line_advisory(C));
  /* the next REQ_M edge is not the low-line retry: none in 60 s */
  sim_run_ms(&S, 60000);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT32(a0, C->proof_attempt);
}
static void test_r6_2_pfb_only_normal_voltage_interrupted(void) { r62_loss(0); }
static void test_r6_2_acfail_normal_voltage_interrupted(void) { r62_loss(1); }
static void test_r6_2_unknown_voltage_interrupted(void) { r62_loss(2); }
static void test_r6_2_late_sub16_evidence_inconclusive(void) { r62_loss(3); }

/* ================================================================ */
/* Round 6 #1: no scheduled check (external recheck, daily master test)
 * starts in the Q-FW-45 hold. The check that falls due in the hold runs
 * after a recovery; at the bound F_AC_INCONS takes the outputs safe
 * (<= 1.666 s) and no check starts. kind 0: a G-only external recheck
 * (W1 external, fan call, no W1/Y1 call); kind 1: the daily master test. */
static void r61_setup(int kind) {
  if (kind == 0) {
    ext_w1_closed(CC_MODE_FAN, false);
    TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
  } else {
    sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
    sim_boot_to_closed(&S);
    sim_run_ms(&S, MIN_MS);
  }
}
static void r61_check_in_hold(int kind, bool recover) {
  /* reference run (deterministic): when the check falls due */
  r61_setup(kind);
  TEST_ASSERT_TRUE(run_until_d(kind == 0 ? 65 * MIN_MS : 25 * 60 * MIN_MS, p_check, "r61 ref check"));
  const cc_ms_t t_due = S.now;
  r61_setup(kind);
  while (S.now < t_due - 3 * CC_CTRL_STEP_MS) sim_step(&S);
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  const bool g0 = S.hw.pin[CC_PIN_REQ_G];
  TEST_ASSERT_EQUAL(kind == 0, g0);
  S.hw.nlog = 0;
  S.hw.ntrace = 0;
  S.w.v_ac = 14.0f; /* below NO_AC, AC_FAIL clear: the hold */
  sim_step(&S);
  TEST_ASSERT_TRUE(C->ac_hold);
  const cc_ms_t since = C->ac_unconf_since;
  const cc_ms_t t_h = S.now;
  bool latched = false;
  while (S.now - t_h < (recover ? 1000 : 2000)) {
    sim_step(&S);
    if (C->f_ac_incons) {
      latched = true;
      break;
    }
    TEST_ASSERT_TRUE(C->ac_hold);
    TEST_ASSERT_NOT_EQUAL(CC_M_CHECK, C->master);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
    TEST_ASSERT_EQUAL(g0, S.hw.pin[CC_PIN_REQ_G]);
  }
  TEST_ASSERT_TRUE(S.now > t_due); /* the check fell due inside the hold */
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_RECHECK, 1 << CC_W1));
  if (!recover) {
    TEST_ASSERT_TRUE(latched);
    TEST_ASSERT_TRUE(S.now - since <= CC_AC_UNCONF_MAX_MS);
    /* the M/G trace: no fall before the latch step, safe at it */
    TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, false, t_h, S.now));
    TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_G, false, t_h, S.now));
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
    sim_run_ms(&S, 2 * MIN_MS);
    TEST_ASSERT_NOT_EQUAL(CC_M_CHECK, C->master);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
    return;
  }
  TEST_ASSERT_FALSE(latched);
  S.w.v_ac = 24.0f;
  sim_step(&S);
  TEST_ASSERT_FALSE(C->ac_hold);
  const cc_ms_t t_rec = S.now;
  /* no M/G fall inside the hold */
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, false, t_h, t_rec));
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_G, false, t_h, t_rec));
  /* the due check is not lost: it runs after the recovery */
  TEST_ASSERT_TRUE(run_until_d(2 * MIN_MS, p_check, "r61 check after"));
  TEST_ASSERT_TRUE(S.now >= t_rec);
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_closed, "r61 reclose"));
  TEST_ASSERT_FALSE(C->f_ac_incons);
}
static void test_r6_1_g_recheck_due_in_hold_recovery(void) { r61_check_in_hold(0, true); }
static void test_r6_1_g_recheck_due_in_hold_expiry(void) { r61_check_in_hold(0, false); }
static void test_r6_1_daily_due_in_hold_recovery(void) { r61_check_in_hold(1, true); }
static void test_r6_1_daily_due_in_hold_expiry(void) { r61_check_in_hold(1, false); }
/* Round 6 #1 (the other check/re-close starts): a sense-triggered check (an
 * unrequested powered G) and a configuration re-close do not start in the
 * hold either; each runs after the recovery. kind 0: trigger; kind 1: config. */
static void r61_other_in_hold(int kind) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  S.hw.ntrace = 0;
  S.w.v_ac = 14.0f; /* the hold */
  sim_step(&S);
  TEST_ASSERT_TRUE(C->ac_hold);
  const cc_ms_t t_h = S.now;
  if (kind == 0) {
    S.w.ext[CC_G] = true; /* G powered, not requested */
  } else {
    S.cfg.frost_sp = (cc_c10_t)(S.cfg.frost_sp + 10);
    TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  }
  while (S.now - t_h < 1000) {
    sim_step(&S);
    TEST_ASSERT_TRUE(C->ac_hold);
    TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
    if (kind == 1) TEST_ASSERT_TRUE(C->cfg_reclose_pending);
  }
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, false, t_h, S.now + 1));
  S.w.v_ac = 24.0f;
  sim_step(&S);
  TEST_ASSERT_FALSE(C->ac_hold);
  const cc_ms_t t_rec = S.now;
  /* deferred, not lost: the master opens for the check / re-close after the recovery */
  TEST_ASSERT_TRUE(run_until_d(2 * MIN_MS, p_not_closed_any, "r61 other after"));
  TEST_ASSERT_TRUE(S.now >= t_rec);
  if (kind == 1) TEST_ASSERT_FALSE(C->cfg_reclose_pending);
  TEST_ASSERT_FALSE(C->f_ac_incons);
}
static void test_r6_1_trigger_check_in_hold_waits(void) { r61_other_in_hold(0); }
static void test_r6_1_config_reclose_in_hold_waits(void) { r61_other_in_hold(1); }

/* Round 6 #3: the Q-FW-46 latch write fails with both copies unchanged (a
 * no-write failure). In session the RAM latch holds (installer-only, no
 * probe, no REQ_M edge), E8 is raised and gate_flush retries every fast
 * tick; once a retry lands the latch is durable across a reset with the
 * old mask back. (A reset before any retry lands is the case put to the
 * lead: no HAL path persists it; see TRACEABILITY round 6 #3.) */
static void test_r6_3_q46_no_write_failure_retried(void) {
  r54_masked_hold();
  const unsigned m0 = S.hw.m_rises;
  S.hw.fail_writes = 5;
  S.w.short_cls[CC_G] = -1;
  for (int i = 0; i < 20 && !C->gate.ph_installer_only; i++) sim_step(&S);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 13));
  {
    cc_gate_rec_t g;
    TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(C->hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof g, NULL));
    TEST_ASSERT_EQUAL_UINT8(0, g.ph_installer_only); /* nothing written yet */
  }
  TEST_ASSERT_FALSE(cc_rec_has_torn_copy(C->hal, CC_KEY_GATE));
  for (int i = 0; i < 300 && S.hw.fail_writes > 0; i++) sim_step(&S); /* a retry per fast tick */
  sim_run_ms(&S, 2 * CC_FAST_TICK_MS);
  TEST_ASSERT_EQUAL_INT(0, S.hw.fail_writes);
  {
    cc_gate_rec_t g;
    TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(C->hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof g, NULL));
    TEST_ASSERT_EQUAL_UINT8(1, g.ph_installer_only); /* the retry landed */
  }
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  S.w.short_cls[CC_G] = CC_CLS_FULL; /* the old mask is back */
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  const cc_ms_t t0 = S.now;
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, true, t0, S.now + 1));
  cc_core_installer_clear(C);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
}
/* ================================================================ */
/* Q-FW-53 (lead ruling, B + C): the RTC latch-pending word. SET before the
 * flash write of an installer-only latch, CLEAR only once a read of the
 * stored gate record confirms it; at boot a retained SET (or corrupt) word
 * reads as installer-only. Three consecutive failed latch writes raise the
 * HA storage fault (FAULT 64). The disclosed window: a failed latch write
 * followed by a power loss (the word is not retained) before a retry lands. */
static bool log_has_ab(cc_log_ev_t ev, int32_t a, int32_t b) {
  for (unsigned i = 0; i < S.hw.nlog; i++)
    if (S.hw.log[i].ev == ev && S.hw.log[i].a == a && S.hw.log[i].b == b) return true;
  return false;
}
static void gate_stored(uint8_t *ph, uint8_t *inst) {
  cc_gate_rec_t g;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(C->hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof g, NULL));
  *ph = g.proof_hold;
  *inst = g.ph_installer_only;
}
/* the Q-FW-46 latch made in RAM with the next nfail slot writes failing */
static void q53_latch(int nfail) {
  r54_masked_hold();
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word);
  S.hw.nlog = 0;
  S.hw.fail_writes = nfail;
  S.w.short_cls[CC_G] = -1; /* the open pattern no longer matches the mask */
  for (int i = 0; i < 20 && !C->gate.ph_installer_only; i++) sim_step(&S);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 13));
}
static void q53_no_lift_60min(unsigned m0) {
  const cc_ms_t t0 = S.now;
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(m0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, trace_count(&S, CC_PIN_REQ_M, true, t0, S.now + 1));
}
/* set + reset (WDT/panic/software: the word is retained) -> installer-only */
static void test_q53_set_reset_installer_only(void) {
  q53_latch(1000);
  const unsigned m0 = S.hw.m_rises;
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_SET, S.hw.rtc_word); /* set before the flash write */
  uint8_t ph, inst;
  gate_stored(&ph, &inst);
  TEST_ASSERT_EQUAL_UINT8(0, inst); /* nothing landed */
  sim_run_ms(&S, 5 * CC_FAST_TICK_MS); /* retries keep failing */
  TEST_ASSERT_TRUE(cc_core_latch_storage_fault(C));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 64));
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_SET, S.hw.rtc_word);
  S.w.short_cls[CC_G] = CC_CLS_FULL; /* the old mask is back */
  S.hw.fail_writes = 0;
  S.hw.nlog = 0;
  sim_reboot(&S, false); /* a WDT reset: RTC retained */
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(log_has_ab(CC_LOG_FAULT, 13, -3));
  sim_run_ms(&S, 2 * CC_FAST_TICK_MS);
  /* rewritten, confirmed, and only then cleared */
  gate_stored(&ph, &inst);
  TEST_ASSERT_EQUAL_UINT8(1, ph);
  TEST_ASSERT_EQUAL_UINT8(1, inst);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word);
  TEST_ASSERT_FALSE(cc_core_latch_storage_fault(C));
  q53_no_lift_60min(m0);
  /* the flash latch alone holds across a power loss now */
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  cc_core_installer_clear(C);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word);
}
/* clear + reset -> the permitted masked recovery lifts (the word written
 * CLEAR at power-on, not the power-on garbage, is what a WDT reset reads) */
static void test_q53_clear_reset_lifts(void) {
  r54_masked_hold();
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word);
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.lifts);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 13));
}
/* the disclosed window: the latch write fails and power is lost before a
 * retry lands. The word is not retained; the boot reads the clean masked
 * hold, which is the permitted (auto-liftable) recovery. */
static void test_q53_power_loss_window_disclosed(void) {
  q53_latch(1000);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_SET, S.hw.rtc_word);
  S.w.short_cls[CC_G] = CC_CLS_FULL;
  S.hw.fail_writes = 0;
  sim_reboot(&S, true); /* power loss */
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word); /* defined again for this power cycle */
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only); /* the latch is lost (disclosed) */
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.lifts);
}
/* a retained word that is neither SET nor CLEAR (corrupt) reads as
 * installer-only (fail safe) */
static void test_q53_corrupt_word_installer_only(void) {
  r54_masked_hold();
  const unsigned m0 = S.hw.m_rises;
  S.hw.rtc_word = 0x12345678u;
  S.hw.nlog = 0;
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  TEST_ASSERT_TRUE(log_has_ab(CC_LOG_FAULT, 13, -4));
  q53_no_lift_60min(m0);
}
/* the storage fault needs three consecutive failures and ends at the next
 * confirmed latch write */
static void q53_fail_n(int n) {
  q53_latch(n);
  sim_run_ms(&S, (cc_ms_t)(n + 2) * CC_FAST_TICK_MS);
  TEST_ASSERT_EQUAL_INT(0, S.hw.fail_writes);
  uint8_t ph, inst;
  gate_stored(&ph, &inst);
  TEST_ASSERT_EQUAL_UINT8(1, inst);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word);
  TEST_ASSERT_EQUAL(n >= 3, sim_log_has(&S, CC_LOG_FAULT, 64));
  TEST_ASSERT_FALSE(cc_core_latch_storage_fault(C));
}
static void test_q53_two_failures_no_storage_fault(void) { q53_fail_n(2); }
static void test_q53_three_failures_storage_fault(void) { q53_fail_n(3); }
/* an installer clear while the latch is still pending ends it: a reset
 * after it does not re-latch */
static void test_q53_installer_clear_while_pending(void) {
  q53_latch(1000);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_SET, S.hw.rtc_word);
  cc_core_installer_clear(C);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_LATCH_CLEAR, S.hw.rtc_word);
  S.w.short_cls[CC_G] = CC_CLS_FULL;
  S.hw.fail_writes = 0;
  sim_reboot(&S, false);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.ph_installer_only);
}
/* ================================================================ */
/* Q-FW-49 (lead ruling): PFB_OK is a HAL status bit; disagreement with the
 * measured level (Q-FW-52: the PFB threshold dead band) for > 100 ms is a
 * sensing-inconsistency fault (F_AC_INCONS, FAULT 63). Q-FW-52 stuck-low:
 * PFB_OK = 0 with peaks clearly above the band. Round 6: the level comes
 * from the sim's sampler (synthesised bursts classified by
 * cc_half_classify, delivered to cc_core_half) and HU12's runs (cc_pfb). */

/* the sim time of the first log of FAULT a (CC_NEVER: none) */
static cc_ms_t flt_at(int32_t a) {
  for (unsigned i = 0; i < S.hw.nlog; i++)
    if (S.hw.log[i].ev == CC_LOG_FAULT && S.hw.log[i].a == a) return S.hw.log[i].t;
  return CC_NEVER;
}

static void q49_disagree(void) {
  cool_drv_g_y1_on();
  S.hw.nlog = 0;
  S.w.pfb_false_loss = true;
  const cc_ms_t t0 = S.now;
  sim_step(&S);
  /* PFB_OK = 0 confirms a loss: LOST path at once */
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  cc_ms_t t_latch = CC_NEVER;
  for (int i = 0; i < 40 && t_latch == CC_NEVER; i++) {
    if (C->f_ac_incons) t_latch = S.now;
    else sim_step(&S);
  }
  TEST_ASSERT_TRUE_MESSAGE(t_latch != CC_NEVER, "F_AC_INCONS");
  /* round 6 (HU12): ABOVE is formed (AC present all along); the dwell starts
   * at the first poll that reads PFB_OK = 0 (t0 + 10) and the fault lands at
   * the first poll with elapsed > 100 ms: t0 + 120 */
  TEST_ASSERT_EQUAL_INT64(t0 + 10 + 110, flt_at(63));
  TEST_ASSERT_TRUE(t_latch - t0 <= CC_PFB_XCHECK_MAX_MS + 2 * CC_CTRL_STEP_MS);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 63));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 62));
  /* Q-FW-51: the latch now comes at > 100 ms, inside the LOST sequence
   * (row 5 leaves a LOST master to it): outputs safe within the PFB bound */
  while (S.now - t0 < CC_AC_UNCONF_MAX_MS) sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  /* clearing the injection does not lift it: installer-only */
  S.w.pfb_false_loss = false;
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_TRUE(C->f_ac_incons);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
static void test_q49_pfb_false_loss_incons(void) { q49_disagree(); }

/* Q-FW-52: the cross-check alone losing (no >= 16 VAC peak) with peaks above
 * the PFB band and PFB_OK = 1 is a loss (LOST path), not an inconsistency */
static void test_q52_xcheck_alone_no_latch(void) {
  cool_drv_g_y1_on();
  S.w.xcheck_false_loss = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  sim_run_ms(&S, 2000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
}

/* a genuine loss: both sources agree, no inconsistency */
static void test_q49_real_loss_agrees(void) {
  cool_drv_g_y1_on();
  S.w.ac_fail = true;
  sim_run_ms(&S, 3000);
  S.w.ac_fail = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
}

/* a stuck AC_FAIL detector: PFB_OK = 0 confirms the loss, and the HOLD_TRIP
 * it causes is not an F_HOLD_TIMER fault (PFB time accumulates) */
static void test_q49_pfb_confirms_stuck_detector(void) {
  cool_drv_g_y1_on();
  S.w.detector_stuck = true;
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 60));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
}

/* Round 9 #4 (contract v0.8l §11c HU7, HU13 (b); parts-selection §20.1):
 * HOLD_TRIP charge = MODE = not RUN_ON_AC, across episodes. F_HOLD_TIMER
 * accuses the timer only when an upper bound on observed-or-unobserved MODE
 * time is under 1.0 s. */
static void r9_4_arm(void) {
  cool_drv_g_y1_on();
  TEST_ASSERT_TRUE(C->hold_diag_armed); /* cold session: the check is live */
  S.hw.hold_charge_mode = true;
}
/* a PF-only loss (TCO1/F1 open: AC_FAIL clear, PFB_OK = 1) charges the
 * timer; the trip after 1.3 s is legitimate */
static void test_r9_4_pf_only_trip_no_latch(void) {
  r9_4_arm();
  S.w.pf_only = true;
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 60));
}
/* mixed episodes accumulate: 700 ms PF-only, AC back for 3 s (an AC return),
 * then AC_FAIL until the integrator (no bleed) trips at 1.3 s in total */
static void test_r9_4_mixed_episodes_trip_no_latch(void) {
  r9_4_arm();
  S.hw.hold_no_bleed = true;
  S.w.pf_only = true;
  sim_run_ms(&S, 700);
  S.w.pf_only = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(S.hw.hold_trip);
  S.w.ac_fail = true;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 60));
}
/* Round 10 #4 premature trip, round 11 Q-FW-63: the integrator may carry
 * residual charge from a previous session, so a trip ~300 ms after a cold
 * power-up (inside the 1.3 s boot grace) is never a fault: no F_HOLD_TIMER,
 * no FAULT 60; it is recorded once as INFO 121 with the bound */
static void test_r9_4_premature_trip_latches(void) {
  cool_drv_g_y1_on();
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->hold_diag_armed);
  S.hw.hold_charge_mode = true;
  S.hw.hold_trip_ms = 300;
  S.w.ac_fail = true;
  sim_run_ms(&S, 600);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 60));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_INFO, 121));
  TEST_ASSERT_TRUE(C->hold_early_seen);
  TEST_ASSERT_TRUE(C->mode_ub_ms < CC_HOLD_BOOT_GRACE_MS + 600);
}
/* Q-FW-63 boundary: the early-trip record covers [reset, reset + 1.3 s);
 * a trip first read after the grace is not recorded (and not a fault) */
static void r9_poll(cc_ms_t dt);
static void test_r11_q63_grace_boundary(void) {
  cool_drv_g_y1_on();
  sim_reboot(&S, true);
  const cc_ms_t rst = C->rst_ms;
  /* Literal 1300 ms (electronics, #8 7687782643), not the constant, so a
   * change to CC_HOLD_BOOT_GRACE_MS is caught. */
  while (S.now + 10 < rst + 1300) r9_poll(10);
  S.hw.hold_trip = true;
  r9_poll(rst + 1299 - S.now); /* last ms in the grace */
  TEST_ASSERT_TRUE(C->hold_early_seen);
  sim_reboot(&S, true);
  S.hw.hold_trip = false;
  const cc_ms_t rst2 = C->rst_ms;
  while (S.now + 10 < rst2 + 1300) r9_poll(10);
  S.hw.hold_trip = true;
  r9_poll(rst2 + 1300 - S.now); /* exactly 1.3 s: outside */
  TEST_ASSERT_FALSE(C->hold_early_seen);
  TEST_ASSERT_FALSE(C->f_hold_timer);
}
/* Round 10 #4 (review: hidden charge between polls). A legitimate trip whose
 * MODE time was never observed: 1.1 s of MODE pulses fell between polls that
 * all read MODE = 0 (modelled as charge injected with no MODE visible), then
 * a 200 ms PF episode completes the 1.30 s. Any observed-MODE sum (~200 ms)
 * would accuse the healthy timer; the time-since-power-up bound does not. */
static void test_r10_4_hidden_charge_trip_no_latch(void) {
  cool_drv_g_y1_on();
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->hold_diag_armed);
  S.hw.hold_charge_mode = true;
  S.hw.hold_no_bleed = true;
  sim_run_ms(&S, 1100);
  S.hw.acf_accum = 1100; /* unobservable sub-poll MODE pulses */
  S.w.pf_only = true;
  sim_run_ms(&S, 300);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 60));
}
/* Round 10 #4: integrator time before the HAL reset time (power-up to reset
 * release) is part of the bound. With a board bound of 500 ms and 500 ms of
 * charge already in the integrator at reset, a trip ~800 ms after reset is
 * legitimate (1.3 s total): no latch. The same trip with the pre-reset time
 * omitted would be accused. */
static void test_r10_4_pre_reset_time_charged(void) {
  cool_drv_g_y1_on();
  S.hw.hold_pre_ms = 500;
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->hold_diag_armed);
  S.hw.hold_charge_mode = true;
  S.hw.acf_accum = 500;
  S.w.ac_fail = true;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_TRUE(C->mode_ub_ms + 10 >= 500 + (S.now - C->rst_ms)); /* pre-reset time in the bound */
}
/* Round 10 #4: no defensible bound -> suppressed. An unknown pre-reset bound
 * (< 0) leaves the diagnostic disarmed even on a cold reset, so the same
 * premature trip is not accused. */
static void test_r10_4_unknown_pre_reset_suppressed(void) {
  cool_drv_g_y1_on();
  S.hw.hold_pre_ms = -1;
  sim_reboot(&S, true);
  TEST_ASSERT_FALSE(C->hold_diag_armed);
  S.hw.hold_charge_mode = true;
  S.hw.hold_trip_ms = 300;
  S.w.ac_fail = true;
  sim_run_ms(&S, 600);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
}/* observation limits: a warm session (carried-in charge unknown) never
 * accuses; nor does a session whose status reads failed for the MODE time */
static void test_r9_4_warm_session_never_accuses(void) {
  cool_drv_g_y1_on();
  sim_reboot(&S, false);
  TEST_ASSERT_FALSE(C->hold_diag_armed);
  S.hw.hold_charge_mode = true;
  S.hw.hold_trip_ms = 300;
  S.w.ac_fail = true;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(S.hw.hold_trip);
  TEST_ASSERT_FALSE(C->f_hold_timer);
}
/* Round 10 #4: the bound charges every interval since the reset, whatever
 * MODE reads at either end (a MODE = 0 / MODE = 0 interval can hide a pulse) */
static void r9_poll(cc_ms_t dt) {
  S.now += dt;
  cc_core_tick10(C, S.now, 2.45f, true);
}
static void test_r9_4_poll_level_charge(void) {
  r9_4_arm();
  r9_poll(10);
  cc_ms_t ub = C->mode_ub_ms;
  TEST_ASSERT_EQUAL_INT64(S.now - C->rst_ms, ub);
  r9_poll(10);
  TEST_ASSERT_EQUAL_INT64(ub + 10, C->mode_ub_ms); /* MODE = 0 at both ends: still charged */
  r9_poll(40);
  TEST_ASSERT_EQUAL_INT64(ub + 50, C->mode_ub_ms);
  S.w.pf_only = true;
  r9_poll(10);
  TEST_ASSERT_EQUAL_INT64(ub + 60, C->mode_ub_ms);
  S.w.pf_only = false;
  r9_poll(10);
  TEST_ASSERT_EQUAL_INT64(ub + 70, C->mode_ub_ms); /* never reduced */
}/* reset to the first poll is unobserved (MODE = 1 from power-up): charged
 * in full, so a trip read at a late first poll is not accused */
static void test_r9_4_boot_to_first_poll_charged(void) {
  cool_drv_g_y1_on();
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->hold_diag_armed);
  S.hw.hold_trip = true;
  r9_poll(1200);
  TEST_ASSERT_TRUE(C->mode_ub_ms >= 1200);
  TEST_ASSERT_FALSE(C->f_hold_timer);
}
static void test_r9_4_unread_mode_time_charged(void) {
  r9_4_arm();
  S.w.status_fail = true; /* 1.2 s with no status read: unobserved, charged */
  sim_run_ms(&S, 1200);
  S.w.status_fail = false;
  S.hw.hold_trip = true; /* a trip seen at the next read */
  sim_run_ms(&S, 100);
  TEST_ASSERT_FALSE(C->f_hold_timer);
  TEST_ASSERT_TRUE(C->mode_ub_ms >= 1200);
}

/* PFB_OK stuck at 1 with a real loss: AC_FAIL and the cross-check confirm
 * the loss; the disagreement latches F_AC_INCONS after > 100 ms (HU12; a
 * loss is never suspended). Round 6: the deadline is t_ref + 183 ms, t_ref
 * = the first poll with V_AC_pk < 7.84 V (>= t0 + 10: the first half below
 * ends after t0), so fault <= t0 + 193, across the half-cycle phase */
static void test_q49_pfb_stuck_ok_incons(void) {
  static const int64_t ph_us[] = {0, 500, 4000, 5900, 6000, 8300};
  for (unsigned k = 0; k < sizeof(ph_us) / sizeof(ph_us[0]); k++) {
    memset(&S, 0, sizeof(S));
    cool_drv_g_y1_on();
    sim_set_half_phase(&S, ph_us[k]);
    sim_run_ms(&S, 1000);
    TEST_ASSERT_FALSE(C->f_ac_incons);
    S.hw.nlog = 0;
    S.w.pfb_stuck_ok = true;
    S.w.ac_fail = true;
    const cc_ms_t t0 = S.now;
    sim_step(&S);
    TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
    TEST_ASSERT_FALSE(C->f_ac_incons); /* 100 ms: BELOW not even formed */
    sim_run_ms(&S, 300);
    TEST_ASSERT_TRUE(C->f_ac_incons);
    const cc_ms_t tf = flt_at(63);
    char msg[64];
    snprintf(msg, sizeof(msg), "phase %lld us: fault at t0 + %lld", (long long)ph_us[k], (long long)(tf - t0));
    TEST_ASSERT_TRUE_MESSAGE(tf - t0 > 55 + 100, msg); /* the window and the dwell both ran */
    TEST_ASSERT_TRUE_MESSAGE(tf - t0 <= 10 + 183, msg);
  }
}

/* ================================================================ */
/* Q-FW-51 (lead ruling, contract §11c HU12): > 100 ms disagreement; at AC
 * return the comparison is suspended until AC_OK re-qualifies, bounded by
 * the PFB bound, then resumes at the first poll at or after it. */

/* a 3 s loss, then AC back with AC_FAIL still set (AC_OK not
 * re-qualified) and PFB_OK reading 0 (lagging or stuck low). Returns the
 * sim time of the return. */
static cc_ms_t q51_return_pfb_low(int64_t phase_us) {
  cool_drv_g_y1_on();
  sim_set_half_phase(&S, phase_us);
  S.w.ac_fail = true;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_TRUE(C->pfb.lost);
  S.hw.nlog = 0;
  S.w.acf_lag = true;
  S.w.pfb_false_loss = true;
  S.w.ac_fail = false;
  const cc_ms_t t = S.now;
  sim_step(&S);
  TEST_ASSERT_TRUE(C->pfb.susp);
  return t;
}

/* PFB_OK lagging well past 100 ms while AC_OK has not re-qualified:
 * suspended; it catches up, then AC_OK re-qualifies: no fault */
static void test_q51_return_lag_suspended(void) {
  q51_return_pfb_low(0);
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
  S.w.pfb_false_loss = false;
  sim_step(&S);
  S.w.acf_lag = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
}

/* control: the return with AC_FAIL clear at once and PFB_OK following: no
 * suspension needed, no fault */
static void test_q51_return_ac_fail_clear_control(void) {
  cool_drv_g_y1_on();
  S.w.ac_fail = true;
  sim_run_ms(&S, 3000);
  S.w.ac_fail = false;
  sim_run_ms(&S, 5000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
}

/* AC_OK re-qualifies (t_q = the first poll that reads AC_FAIL clear) with
 * PFB_OK still low: the comparison runs from t_q; fault at t_q + 110 <=
 * t_q + 175 */
static void test_q51_resume_at_ac_ok(void) {
  q51_return_pfb_low(0);
  sim_run_ms(&S, 800);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  S.w.acf_lag = false;
  const cc_ms_t t_q = S.now + 10;
  sim_run_ms(&S, 300);
  TEST_ASSERT_TRUE_MESSAGE(C->f_ac_incons, "F_AC_INCONS after AC_OK");
  TEST_ASSERT_EQUAL_INT64(t_q + 110, flt_at(63));
  TEST_ASSERT_TRUE(flt_at(63) <= t_q + 175);
}

/* AC_OK never re-qualifies: the suspension ends at the first poll at or
 * after return + 1666 ms; the expectation is already formed, so the fault is
 * <= 1786 ms after the return (<= 1841), and > 1766 ms, across the
 * half-cycle phase against the poll grid (HU12 off-grid resume) */
static void test_q51_suspend_bounded(void) {
  static const int64_t ph_us[] = {0, 500, 4000, 5900, 6000, 9900};
  for (unsigned k = 0; k < sizeof(ph_us) / sizeof(ph_us[0]); k++) {
    memset(&S, 0, sizeof(S));
    const cc_ms_t t_world = q51_return_pfb_low(ph_us[k]);
    const cc_ms_t t_ret = C->pfb.t_ret; /* the first sample above the band is in the half from t_ret */
    sim_run_ms(&S, 2000);
    TEST_ASSERT_TRUE_MESSAGE(C->f_ac_incons, "F_AC_INCONS after the bound");
    const cc_ms_t tf = flt_at(63);
    char msg[96];
    snprintf(msg, sizeof(msg), "phase %lld us: t_ret = world + %lld, fault at t_ret + %lld", (long long)ph_us[k],
             (long long)(t_ret - t_world), (long long)(tf - t_ret));
    TEST_ASSERT_TRUE_MESSAGE(t_ret >= t_world - 8 && t_ret <= t_world + 8, msg);
    TEST_ASSERT_TRUE_MESSAGE(tf - t_ret > CC_PFB_RET_SUSPEND_MAX_MS + CC_PFB_XCHECK_MAX_MS, msg);
    TEST_ASSERT_TRUE_MESSAGE(tf - t_ret <= 1786, msg);
    TEST_ASSERT_TRUE_MESSAGE(tf - t_world <= 1841, msg);
  }
}

/* finding 6: a single contrary observation, then no evidence (status reads
 * failing; then the sampler delivering nothing): never a latch */
static void test_r6_single_observation_then_dropout(void) {
  cool_drv_g_y1_on();
  S.w.pfb_false_loss = true;
  sim_run_ms(&S, 60); /* < 100 ms of disagreement */
  S.w.status_fail = true;
  sim_run_ms(&S, 1000);
  S.w.status_fail = false;
  S.w.pfb_false_loss = false;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
  S.w.pfb_false_loss = true;
  sim_run_ms(&S, 60);
  S.w.no_halves = true; /* the sampler stops: the expectation lapses */
  sim_run_ms(&S, 1000);
  S.w.halves_invalid = true; /* or every half is dirty */
  S.w.no_halves = false;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
  /* control: valid halves again with the disagreement sustained: latches */
  S.w.halves_invalid = false;
  sim_run_ms(&S, 300);
  TEST_ASSERT_TRUE(C->f_ac_incons);
}

/* the 1666 ms allowance is withdrawn: a 300 ms stuck-low disagreement with AC
 * present (no return) latches */
static void test_q51_disagree_300ms_latches(void) {
  cool_drv_g_y1_on();
  S.w.pfb_false_loss = true;
  sim_run_ms(&S, 300);
  S.w.pfb_false_loss = false;
  sim_step(&S);
  TEST_ASSERT_TRUE(C->f_ac_incons);
}

/* ================================================================ */
/* Q-FW-52 (lead ruling): PFB_OK is compared against the PFB threshold dead
 * band, not 16 VAC; only clear stuck-high / stuck-low for > 100 ms latches. */

/* a contactor-inrush sag: LOWPK sets AC_FAIL, no >= 16 VAC peak (the
 * cross-check is lost), terminal peaks stay above the PFB band, PFB_OK = 1.
 * Then a deeper sag into the band, where PFB_OK may read either way. Normal
 * low line: LOST/hold path, no F_AC_INCONS */
static void test_q52_inrush_sag_no_latch(void) {
  cool_drv_g_y1_on();
  const float v0 = S.w.v_ac;
  S.w.acf_lag = true;
  S.w.xcheck_false_loss = true;
  S.w.v_ac = 10.0f; /* 14.1 V pk: above the band */
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  sim_run_ms(&S, 500);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  S.w.v_ac = 6.5f; /* 9.2 V pk: inside the band */
  S.w.pfb_false_loss = true;
  sim_run_ms(&S, 300);
  S.w.pfb_false_loss = false;
  sim_run_ms(&S, 300);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  S.w.v_ac = v0;
  S.w.acf_lag = S.w.xcheck_false_loss = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(C->f_ac_incons);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 63));
}

/* the dead band is a no-compare zone both ways; just outside it each side
 * latches */
static void q52_band(float vpk, bool pfb_ok, bool latch) {
  memset(&S, 0, sizeof(S));
  cool_drv_g_y1_on();
  S.w.force_peak = true;
  S.w.peak_vpk = vpk;
  if (pfb_ok) S.w.pfb_stuck_ok = true;
  else S.w.pfb_false_loss = true;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL_MESSAGE(latch, C->f_ac_incons, "band");
  TEST_ASSERT_EQUAL(latch, sim_log_has(&S, CC_LOG_FAULT, 63));
}
static void test_q52_dead_band(void) {
  q52_band(CC_PFB_BAND_LO_VPK + 0.02f, true, false);  /* in band: PFB_OK = 1 fine */
  q52_band(CC_PFB_BAND_HI_VPK - 0.02f, false, false); /* in band: PFB_OK = 0 fine */
  q52_band(8.37f, false, false);
  q52_band(8.37f, true, false);
  q52_band(CC_PFB_BAND_LO_VPK - 0.1f, true, true);  /* stuck high */
  q52_band(CC_PFB_BAND_HI_VPK + 0.1f, false, true); /* stuck low */
}

/* ================================================================ */
/* control-spec.md §2.1 (contract v0.8l LOWPK retune 14.5 VAC, band
 * 14.06-14.94): a supported low line with AC_FAIL clear is not missing
 * evidence. Regression for the old NO_AC 16.0 / SENSE_LO 15.0, which held
 * and latched F_AC_INCONS at a supported 17.5 VAC supply (terminal down to
 * 15.79 V, parts-selection §15.1). */
static void lowpk_steady(float v) {
  cool_drv_g_y1_on();
  S.w.v_ac = v;
  for (int i = 0; i < 300; i++) { /* 30 s */
    sim_step(&S);
    TEST_ASSERT_FALSE(C->ac_hold);
    TEST_ASSERT_FALSE(C->f_ac_incons);
    TEST_ASSERT_FALSE(C->f_ac_sense);
    TEST_ASSERT_NOT_EQUAL(CC_POWER_LOST, C->power);
  }
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 61));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_FAULT, 62));
  q45_no_output_fault();
}
static void test_lowpk_steady_14_6_no_fault(void) { lowpk_steady(14.6f); }
static void test_lowpk_steady_15_79_no_fault(void) { lowpk_steady(15.79f); }

/* ================================================================ */
/* control-spec.md §3.4 (contract §11c HU1-HU14 through cc_holdup):
 * cell_keep = 0 opens every existing output (HU4/HU6/HU7/HU13);
 * cell_admit = 0 blocks new calls only (HU3, HU9/DU2). */
static bool p_y1_low_c(const sim_t *s) { return !s->hw.pin[CC_PIN_REQ_Y1]; }
static bool p_not_w1_high_c(const sim_t *s) { return !s->hw.pin[CC_PIN_REQ_W1]; }
static void test_cell_keep_false_opens_outputs(void) {
  cool_drv_g_y1_on();
  S.w.cell_open = true;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_EQUAL(CC_R_NOT_READY, C->ch[CC_Y1].reason);
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  q45_no_output_fault();
  S.w.cell_open = false; /* READY again: back only as a new call */
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_y1_high, "y1 back"));
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
}
static void test_cell_keep_false_opens_w1(void) {
  heat_closed_w1_on(CC_FAN_AUTO);
  S.w.cell_open = true;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_EQUAL(CC_R_NOT_READY, C->ch[CC_W1].reason);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  S.w.cell_open = false;
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_w1_high, "w1 back"));
}
static void test_cell_admit_false_blocks_new_keeps_existing(void) {
  cool_drv_g_y1_on();
  S.w.cell_not_admit = true;
  sim_run_ms(&S, 2 * MIN_MS);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]); /* existing calls stay (HU9, DU2) */
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  sim_set_temp(&S, 20.0f); /* the call ends ... */
  TEST_ASSERT_TRUE(run_until_d(20 * MIN_MS, p_y1_low_c, "y1 ends"));
  sim_set_temp(&S, 27.0f); /* ... and a new one is not admitted */
  for (int i = 0; i < 20 * 60 * 10; i++) {
    sim_step(&S);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  }
  TEST_ASSERT_EQUAL(CC_R_NOT_READY, C->ch[CC_Y1].reason);
  S.w.cell_not_admit = false;
  TEST_ASSERT_TRUE(run_until_d(2 * MIN_MS, p_y1_high, "y1 admitted"));
}
static void test_cell_hom(void) {
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  S.w.cell_open = true; /* heat via the master is an existing output */
  sim_step(&S);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  S.w.cell_open = false;
  S.w.cell_not_admit = true; /* a heat_on_master close is a new call */
  for (int i = 0; i < 15 * 60 * 10; i++) {
    sim_step(&S);
    TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  }
  S.w.cell_not_admit = false;
  TEST_ASSERT_TRUE(run_until_d(15 * MIN_MS, p_hom_closed, "hom re-closed"));
}
/* Round 9 #6 (control-spec.md §3.1): HU4/HU6/HU7/HU13 open outputs at the
 * event. The board port runs an event step at the 10 ms poll where keep
 * drops; the core opens every existing output in that step, mid-cycle,
 * without a new sense frame, and the periodic grid continues. */
static void test_r9_6_event_step_opens_mid_cycle(void) {
  cool_drv_g_y1_on();
  sim_poll10(&S);
  sim_poll10(&S);
  sim_poll10(&S); /* 30 ms after the last periodic step */
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
  S.w.cell_open = true;
  sim_event_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_EQUAL(CC_R_NOT_READY, C->ch[CC_Y1].reason);
  for (int i = 0; i < 7; i++) sim_poll10(&S);
  for (int i = 0; i < 600; i++) {
    sim_step(&S);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  }
  q45_no_output_fault();
  S.w.cell_open = false;
  TEST_ASSERT_TRUE(run_until_d(20 * MIN_MS, p_y1_high, "y1 back"));
}
static void test_r9_6_event_step_opens_hom(void) {
  hom_setup();
  TEST_ASSERT_TRUE(run_until_d(10 * MIN_MS, p_hom_closed, "hom closed"));
  sim_run_ms(&S, 2000);
  for (int i = 0; i < 4; i++) sim_poll10(&S);
  S.w.cell_open = true;
  sim_event_step(&S);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  for (int i = 0; i < 6; i++) sim_poll10(&S);
  sim_run_ms(&S, 5000);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
/* Round 9 #2 (§11c HU3/HU9): cell_admit drops after the heat_on_master close
 * was selected but before REQ_M rises. The edge re-validates it: no edge, the
 * reservation withdrawn (none stranded), and the close re-runs from the
 * start only once admitted again. Variants: in admission, and with the
 * reservation held right before the edge. */
static bool p_hom_admitting_r9(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_ADMITTING;
}
static void r9_hom_admit_drop(bool at_edge) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, at_edge ? p_resv_held_hom : p_hom_admitting_r9));
  S.w.cell_not_admit = true;
  for (int i = 0; i < 15 * 60 * 10; i++) {
    sim_step(&S);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
    TEST_ASSERT_NOT_EQUAL(CC_M_PROVING, C->master);
    TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED_HOM, C->master);
  }
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_CL_IDLE, C->cl);
  TEST_ASSERT_FALSE(C->resv_held);
  TEST_ASSERT_FALSE(sim_resv_present(&S)); /* no stranded reservation */
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold); /* not a proof outcome */
  S.w.cell_not_admit = false;
  TEST_ASSERT_TRUE(run_until_d(15 * MIN_MS, p_hom_closed, "hom closed after re-admission"));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}
static void test_r9_2_hom_admit_drop_at_edge(void) { r9_hom_admit_drop(true); }
static void test_r9_2_hom_admit_drop_admitting(void) { r9_hom_admit_drop(false); }
/* ... and once REQ_M has risen the call is energised: cell_admit no longer
 * acts on it (only cell_keep does, test_cell_hom); it is not a new call */
static bool p_hom_proving_r9(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_PROVING;
}
static void test_r9_2_hom_admit_drop_after_edge_kept(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_proving_r9));
  S.w.cell_not_admit = true;
  TEST_ASSERT_TRUE(run_until_d(30 * 1000, p_hom_closed, "hom proof completes"));
  sim_run_ms(&S, 2 * MIN_MS);
  TEST_ASSERT_EQUAL(CC_M_CLOSED_HOM, C->master);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}
/* not in `lost` (W1 rides through; the cell is on MODE = 1, HU2/HU7): the
 * open is taken at the return */
static void test_cell_keep_false_in_lost_taken_at_return(void) {
  heat_closed_w1_on(CC_FAN_AUTO);
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  S.w.cell_open = true;
  for (int i = 0; i < 3; i++) {
    sim_step(&S);
    TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
  }
  S.w.ac_fail = false;
  TEST_ASSERT_TRUE(run_until_d(5000, p_not_w1_high_c, "w1 opened at the return"));
  TEST_ASSERT_EQUAL(CC_R_NOT_READY, C->ch[CC_W1].reason);
}

/* ================================================================ */
/* Round 11 #2 (review of 94b6a24): an R_S self-test FAIL confirmed during
 * the AC-loss ride-through (`lost`) opens W1, Y1 and G in that step, without
 * waiting for flash; the ordinary ride-through is unchanged. The board
 * wiring is main.c's control_step: cc_rsst_ok ANDed into both cell gates,
 * rs_fail = cc_rsst_fault, the record written only after the step. */
static cc_rsst_t RS;
static void rs_wire(void) {
  const bool ok = cc_rsst_ok(&RS, S.now);
  S.w.cell_not_admit = !ok;
  S.w.cell_open = !ok;
  S.w.rs_fail = cc_rsst_fault(&RS);
}
/* heat on with the fan on, a passed H-RS-ST, then a periodic run started
 * with AC present and AC lost while it runs */
static void r11_run_overlaps_loss(void) {
  heat_closed_w1_on(CC_FAN_ON);
  cc_rsst_boot(&RS, &S.hal, S.now);
  cc_rsst_start(&RS);
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_PASS);
  cc_rsst_persist(&RS, &S.hal, cc_core_flash_ok(C));
  rs_wire();
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_TRUE(cc_core_rsst_may_start(C)); /* AC present: a run may start */
  C->ac_hold = true; /* Q-FW-45 hold (unconfirmed no-AC): no new run */
  TEST_ASSERT_FALSE(cc_core_rsst_may_start(C));
  C->ac_hold = false;
  cc_rsst_start(&RS);
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_lost));
  TEST_ASSERT_FALSE(cc_core_rsst_may_start(C)); /* no new run in `lost` */
}
static void test_r11_2_rs_fail_in_lost_opens_outputs(void) {
  r11_run_overlaps_loss();
  S.hw.fail_writes = 1000; /* flash unusable: the open must not depend on it */
  const unsigned w0 = S.hw.nwrites;
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_FAIL); /* the overlapping run fails */
  rs_wire();
  TEST_ASSERT_TRUE(S.w.rs_fail);
  sim_step(&S); /* the next control step */
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_R_FAULT, C->ch[CC_W1].reason);
  TEST_ASSERT_EQUAL_UINT(w0, S.hw.nwrites); /* no flash write before the open */
  cc_rsst_persist(&RS, &S.hal, cc_core_flash_ok(C)); /* lost: deferred (round 11b #2) */
  /* the AC returns: nothing re-admitted while latched */
  S.w.ac_fail = false;
  rs_wire();
  sim_run_ms(&S, 10000);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
}
/* control: the overlapping run aborts (no FAIL): W1 and G ride through `lost` */
static void test_r11_2_ride_through_unchanged(void) {
  r11_run_overlaps_loss();
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_ABORTED);
  rs_wire();
  TEST_ASSERT_FALSE(S.w.rs_fail);
  for (int i = 0; i < 3; i++) {
    sim_step(&S);
    TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
    TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  }
  S.w.ac_fail = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
}
/* heat_on_master: a FAIL in `lost` opens the master at once (an unsafe-output
 * veto; the ordinary stop vetoes still wait for the return) */
static void test_r11_2_hom_rs_fail_in_lost(void) {
  hom_closed_then_lost();
  S.w.rs_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
}
/* Round 11 #2 (FAIL precedence in every deferral): in the Q-FW-45 hold
 * (unconfirmed no-AC reading, calls frozen) Y1 and G ride on; a confirmed
 * FAIL there opens them in the next step, the hold itself unchanged. The
 * control half (no FAIL: Y1 rides the hold) is
 * test_q45_recovery_inside_bound_resumes. */
static void test_r11_2_rs_fail_in_q45_hold_opens_outputs(void) {
  cool_drv_g_y1_on();
  S.w.v_ac = 14.0f;
  sim_run_ms(&S, 1200);
  TEST_ASSERT_TRUE(C->ac_hold);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_FALSE(cc_core_rsst_may_start(C)); /* no new run in the hold */
  S.w.rs_fail = true;
  sim_step(&S);
  TEST_ASSERT_TRUE(C->ac_hold);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_EQUAL(CC_R_FAULT, C->ch[CC_Y1].reason);
}

/* Defence in depth: the core refuses new calls on rs_fail by itself (prereq),
 * even if a port failed to AND cc_rsst_ok into the cell gates. Fan ON keeps a
 * G demand that would otherwise be re-raised at each full tick. */
static void test_r11_2_core_refuses_calls_on_rs_fail(void) {
  heat_closed_w1_on(CC_FAN_ON);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  S.w.cell_not_admit = false;
  S.w.cell_open = false;
  S.w.rs_fail = true;
  const cc_ms_t end = S.now + 15 * MIN_MS;
  while (S.now < end) {
    sim_step(&S);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  }
  TEST_ASSERT_EQUAL(CC_R_FAULT, C->ch[CC_G].reason);
}

/* ================================================================ */
/* Round 11b #2 (lead ruling on the round 11 return): an R_S FAIL in `lost`
 * opens the outputs and SETs the retained RTC word at once, but starts no
 * ordinary NVS write while `lost` (CS §3.3: no new flash operation in
 * `lost`), nor through `shutdown`, nor in the Q-FW-45 hold. The record is
 * written at the next flash window (the AC return), or at the next boot from
 * the RTC word. rs_ctrl_step is main.c's control_step order: gates, core
 * step, then cc_rsst_persist(.., cc_core_flash_ok(core)). */
static unsigned rs_tries(void) {
  return S.hw.slot_tries[CC_KEY_RSST * 2] + S.hw.slot_tries[CC_KEY_RSST * 2 + 1];
}
static bool rs_ctrl_step(void) {
  rs_wire();
  sim_step(&S);
  const bool window = cc_core_flash_ok(C);
  const unsigned t0 = rs_tries();
  cc_rsst_persist(&RS, &S.hal, window);
  if (!window) TEST_ASSERT_EQUAL_UINT(t0, rs_tries()); /* never a write outside a window */
  return window;
}
static bool rs_stored_failed(void) {
  cc_rsst_rec_t r;
  memset(&r, 0, sizeof r);
  return cc_rec_read(&S.hal, CC_KEY_RSST, CC_RSST_SCHEMA, &r, sizeof r, NULL) == CC_PR_OK && r.failed == 1;
}
/* FAIL in `lost`: outputs open, RTC SET, no write; written on the AC return */
static void test_r11b_2_no_nvs_write_in_lost_written_on_return(void) {
  r11_run_overlaps_loss(); /* flash working */
  const unsigned t0 = rs_tries();
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_FAIL);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word); /* at the FAIL, before any step */
  for (int i = 0; i < 5; i++) {
    TEST_ASSERT_FALSE(rs_ctrl_step());
    TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
    TEST_ASSERT_TRUE(RS.deferred);
  }
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
  TEST_ASSERT_FALSE(rs_stored_failed());
  /* the AC returns: the first flash window writes and confirms the record */
  S.w.ac_fail = false;
  bool wrote = false;
  for (int i = 0; i < 100 && !wrote; i++) {
    rs_ctrl_step();
    wrote = RS.rec == 1;
  }
  TEST_ASSERT_TRUE(wrote);
  TEST_ASSERT_TRUE(cc_core_flash_ok(C));
  TEST_ASSERT_TRUE(rs_tries() > t0);
  TEST_ASSERT_TRUE(rs_stored_failed());
  TEST_ASSERT_FALSE(RS.deferred);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word); /* confirmed: the word is released */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);                   /* still latched */
  TEST_ASSERT_FALSE(cc_rsst_ok(&RS, S.now));
}
/* the AC stays away: no write through `shutdown` either */
static void test_r11b_2_no_nvs_write_through_shutdown(void) {
  r11_run_overlaps_loss();
  const unsigned t0 = rs_tries();
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_FAIL);
  bool saw_shutdown = false;
  for (int i = 0; i < 40; i++) {
    TEST_ASSERT_FALSE(rs_ctrl_step());
    saw_shutdown = saw_shutdown || C->power == CC_POWER_SHUTDOWN;
    TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  }
  TEST_ASSERT_TRUE(saw_shutdown);
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
}
/* a warm reset while the write is deferred: the next boot is latched from
 * the RTC word, outputs stay inhibited, and the record is written at its
 * first flash window */
static void test_r11b_2_warm_reset_in_lost_keeps_latch(void) {
  r11_run_overlaps_loss();
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_FAIL);
  TEST_ASSERT_FALSE(rs_ctrl_step());
  TEST_ASSERT_TRUE(RS.deferred);
  TEST_ASSERT_FALSE(rs_stored_failed());
  const unsigned t0 = rs_tries();
  sim_reboot(&S, false); /* warm: RTC memory kept */
  cc_rsst_boot(&RS, &S.hal, S.now);
  TEST_ASSERT_TRUE(RS.failed);
  TEST_ASSERT_TRUE(RS.rtc_pending);
  TEST_ASSERT_EQUAL_INT8(-1, RS.rec);
  TEST_ASSERT_FALSE(cc_rsst_ok(&RS, S.now));
  TEST_ASSERT_FALSE(cc_rsst_due(&RS, S.now)); /* no automatic retest */
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries());     /* boot itself writes nothing */
  /* the AC is back at this boot: the first flash window stores it */
  S.w.ac_fail = false;
  for (int i = 0; i < 100 && RS.rec != 1; i++) rs_ctrl_step();
  TEST_ASSERT_TRUE(rs_stored_failed());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
}
/* the Q-FW-45 hold is not a flash window either */
static void test_r11b_2_no_nvs_write_in_q45_hold(void) {
  cool_drv_g_y1_on();
  cc_rsst_boot(&RS, &S.hal, S.now);
  cc_rsst_start(&RS);
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_PASS);
  cc_rsst_persist(&RS, &S.hal, cc_core_flash_ok(C));
  S.w.v_ac = 14.0f;
  sim_run_ms(&S, 1200);
  TEST_ASSERT_TRUE(C->ac_hold);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_FALSE(cc_core_flash_ok(C));
  const unsigned t0 = rs_tries();
  cc_rsst_result(&RS, &S.hal, S.now, CC_RSST_FAIL);
  TEST_ASSERT_FALSE(rs_ctrl_step());
  TEST_ASSERT_TRUE(C->ac_hold);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_TRUE(RS.deferred);
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_r3_f1_kick_control);
  RUN_TEST(test_r3_f1_kick_pin_stuck_since_step);
  RUN_TEST(test_r3_f1_kick_m_dropped_since_step);
  RUN_TEST(test_r3_f1_kick_status_fail_since_step);
  RUN_TEST(test_r3_f2_ac_return_prereq_at_edge);
  RUN_TEST(test_r3_f2_ac_return_control);
  RUN_TEST(test_r3_f2_lockout_in_proof_aborts);
  RUN_TEST(test_r3_f2_readback_loss_in_proof_aborts);
  RUN_TEST(test_r3_f2_probe_skips_no_ac_window);
  RUN_TEST(test_r3_f2_m_cut_off_grid_sweep);
  RUN_TEST(test_r3_f3_r4_write_fails);
  RUN_TEST(test_r3_f3_r4_rewrite_torn);
  RUN_TEST(test_r3_f3_r4_gate_torn);
  RUN_TEST(test_r3_f3_r4_reset_after_rewrite);
  RUN_TEST(test_r3_f3_r4_reset_after_gate);
  RUN_TEST(test_r3_f3_r4_reset_after_erase);
  RUN_TEST(test_r3_f3_r4_both_fail_reset);
  RUN_TEST(test_r3_f3_r4_orphan_erased_later);
  RUN_TEST(test_r4_q1_masked_resv_at_boot_installer_only);
  RUN_TEST(test_r4_q1_unmasked_resv_at_boot_auto_liftable);
  RUN_TEST(test_r4_q2_hom_rides_through_lost);
  RUN_TEST(test_r4_q2_hom_unsafe_veto_in_lost);
  RUN_TEST(test_r4_f3_direct_w1_g_ride_through_lost);
  RUN_TEST(test_r4_f3_hom_rides_through_untrusted_and_demand_change);
  RUN_TEST(test_r4_f3_direct_demand_change_frozen_in_lost);
  RUN_TEST(test_r4_f3_hom_trusted_y1_powered_in_debounce);
  RUN_TEST(test_r4_f3_hom_hw_trip_in_lost);
  RUN_TEST(test_r4_f3_ordered_shutdown_kept);
  RUN_TEST(test_r5_1_direct_e8_rides_through_lost);
  RUN_TEST(test_r5_1_direct_e8_then_ordered_shutdown);
  RUN_TEST(test_r5_1_hom_e8_rides_through_lost);
  RUN_TEST(test_r5_1_direct_e8_with_y1_k_acts);
  RUN_TEST(test_r5_1_direct_e8_hw_trip_acts);
  RUN_TEST(test_r5_1_hom_e8_unsafe_and_trip_act);
  RUN_TEST(test_r4_f1_admission_at_edge_after_qual_break);
  RUN_TEST(test_r4_f8_masked_r10_t7_lift_with_qual_break);
  RUN_TEST(test_r4_f8_masked_interrupted_never_lifts);
  RUN_TEST(test_q46_mask_mismatch_during_hold_installer_only);
  RUN_TEST(test_r5_4_q46_torn_latch_write_reset);
  RUN_TEST(test_r5_4_masked_hold_clean_reset_still_lifts);
  RUN_TEST(test_r3_f4_ac_fail_wall_sweep);
  RUN_TEST(test_r4_f2_slow_resume_terminal_never_hides_outcome);
  RUN_TEST(test_r3_f5_undriven_fan_status_fail);
  RUN_TEST(test_r3_f5_undriven_fan_no_frames);
  RUN_TEST(test_r3_f5_undriven_fan_ref_fault);
  RUN_TEST(test_r3_f5_undriven_fan_ac_loss_control);
  RUN_TEST(test_r4_f4_undriven_fan_unconfirmed_in_real_blank);
  RUN_TEST(test_q45_undriven_fan_held_then_incons);
  RUN_TEST(test_q45_driven_fan_held_then_incons);
  RUN_TEST(test_q47_legal_low_band_holds_to_incons_only);
  RUN_TEST(test_q47_below_sense_lo_undriven);
  RUN_TEST(test_q45_recovery_inside_bound_resumes);
  RUN_TEST(test_q45_confirmed_loss_takes_lost_path);
  RUN_TEST(test_q45_status_fail_does_not_restart_bound);
  RUN_TEST(test_r5_2_hom_held_through_hold);
  RUN_TEST(test_r5_2_new_fan_demand_waits_for_hold);
  RUN_TEST(test_r5_2_pf_vbus_disagreement_incons_only);
  RUN_TEST(test_r5_2_flash_op_at_onset_charged);
  RUN_TEST(test_r5_2_no_routine_flash_in_hold);
  RUN_TEST(test_r3_f6_check_late_delivery);
  RUN_TEST(test_r3_f6_g_interruption_bound);
  RUN_TEST(test_r3_f6_g_interruption_bound_y1_admission);
  RUN_TEST(test_r4_f5_check_ambiguous_resolving_sweep);
  RUN_TEST(test_r3_f7_staged_cfg_survives_ac_loss);
  RUN_TEST(test_r3_f7_cfg_change_in_lost_rides_through);
  RUN_TEST(test_r3_f7_cfg_change_in_lost_then_shutdown);
  RUN_TEST(test_r3_f8_prereq_change_during_charge);
  RUN_TEST(test_r3_f8_charge_torn_no_edge);
  RUN_TEST(test_r3_f8_reset_while_pending_keeps_charge);
  RUN_TEST(test_r4_f6_routine_write_ages_edge_evidence);
  RUN_TEST(test_r4_f6_veto_during_routine_write);
  RUN_TEST(test_r3_f9_newest_not_at_edge);
  RUN_TEST(test_r3_f9_gap_in_window);
  RUN_TEST(test_r3_f9_v0_conservative_any_phase);
  RUN_TEST(test_q48_inconclusive_not_counted);
  RUN_TEST(test_q48_reboot_after_inconclusive_no_charge);
  RUN_TEST(test_q48_retry_after_10s_above_vll);
  RUN_TEST(test_q48_three_inconclusive_advisory);
  RUN_TEST(test_q48_failed_proof_resets_run);
  RUN_TEST(test_q48_erase_fail_e8);
  RUN_TEST(test_r5_3_confirmed_dip_inconclusive);
  RUN_TEST(test_r5_3_confirmed_dips_advisory);
  RUN_TEST(test_r5_3_reset_in_dip_stays_interrupted);
  RUN_TEST(test_r5_3_dip_hw_trip_not_overridden);
  RUN_TEST(test_r5_3_second_drop_rearms_full_10s);
  RUN_TEST(test_r6_1_g_recheck_due_in_hold_recovery);
  RUN_TEST(test_r6_1_g_recheck_due_in_hold_expiry);
  RUN_TEST(test_r6_1_daily_due_in_hold_recovery);
  RUN_TEST(test_r6_1_daily_due_in_hold_expiry);
  RUN_TEST(test_r6_1_trigger_check_in_hold_waits);
  RUN_TEST(test_r6_1_config_reclose_in_hold_waits);
  RUN_TEST(test_q53_set_reset_installer_only);
  RUN_TEST(test_q53_clear_reset_lifts);
  RUN_TEST(test_q53_power_loss_window_disclosed);
  RUN_TEST(test_q53_corrupt_word_installer_only);
  RUN_TEST(test_q53_two_failures_no_storage_fault);
  RUN_TEST(test_q53_three_failures_storage_fault);
  RUN_TEST(test_q53_installer_clear_while_pending);
  RUN_TEST(test_r6_2_pfb_only_normal_voltage_interrupted);
  RUN_TEST(test_r6_2_acfail_normal_voltage_interrupted);
  RUN_TEST(test_r6_2_unknown_voltage_interrupted);
  RUN_TEST(test_r6_2_late_sub16_evidence_inconclusive);
  RUN_TEST(test_r6_3_q46_no_write_failure_retried);
  RUN_TEST(test_q49_pfb_false_loss_incons);
  RUN_TEST(test_q52_xcheck_alone_no_latch);
  RUN_TEST(test_q49_real_loss_agrees);
  RUN_TEST(test_q49_pfb_confirms_stuck_detector);
  RUN_TEST(test_r9_4_pf_only_trip_no_latch);
  RUN_TEST(test_r9_4_mixed_episodes_trip_no_latch);
  RUN_TEST(test_r9_4_premature_trip_latches);
  RUN_TEST(test_r11_q63_grace_boundary);
  RUN_TEST(test_r10_4_hidden_charge_trip_no_latch);
  RUN_TEST(test_r10_4_pre_reset_time_charged);
  RUN_TEST(test_r10_4_unknown_pre_reset_suppressed);
  RUN_TEST(test_r9_4_warm_session_never_accuses);
  RUN_TEST(test_r9_4_unread_mode_time_charged);
  RUN_TEST(test_r9_4_poll_level_charge);
  RUN_TEST(test_r9_4_boot_to_first_poll_charged);
  RUN_TEST(test_q49_pfb_stuck_ok_incons);
  RUN_TEST(test_q51_return_lag_suspended);
  RUN_TEST(test_q51_return_ac_fail_clear_control);
  RUN_TEST(test_q51_resume_at_ac_ok);
  RUN_TEST(test_q51_suspend_bounded);
  RUN_TEST(test_r6_single_observation_then_dropout);
  RUN_TEST(test_q51_disagree_300ms_latches);
  RUN_TEST(test_q52_inrush_sag_no_latch);
  RUN_TEST(test_q52_dead_band);
  RUN_TEST(test_lowpk_steady_14_6_no_fault);
  RUN_TEST(test_lowpk_steady_15_79_no_fault);
  RUN_TEST(test_cell_keep_false_opens_outputs);
  RUN_TEST(test_cell_keep_false_opens_w1);
  RUN_TEST(test_cell_admit_false_blocks_new_keeps_existing);
  RUN_TEST(test_r9_2_hom_admit_drop_at_edge);
  RUN_TEST(test_r9_2_hom_admit_drop_admitting);
  RUN_TEST(test_r9_2_hom_admit_drop_after_edge_kept);
  RUN_TEST(test_cell_hom);
  RUN_TEST(test_r9_6_event_step_opens_mid_cycle);
  RUN_TEST(test_r9_6_event_step_opens_hom);
  RUN_TEST(test_cell_keep_false_in_lost_taken_at_return);
  RUN_TEST(test_r11_2_rs_fail_in_lost_opens_outputs);
  RUN_TEST(test_r11_2_ride_through_unchanged);
  RUN_TEST(test_r11_2_hom_rs_fail_in_lost);
  RUN_TEST(test_r11_2_rs_fail_in_q45_hold_opens_outputs);
  RUN_TEST(test_r11_2_core_refuses_calls_on_rs_fail);
  RUN_TEST(test_r11b_2_no_nvs_write_in_lost_written_on_return);
  RUN_TEST(test_r11b_2_no_nvs_write_through_shutdown);
  RUN_TEST(test_r11b_2_warm_reset_in_lost_keeps_latch);
  RUN_TEST(test_r11b_2_no_nvs_write_in_q45_hold);
  return UNITY_END();
}
