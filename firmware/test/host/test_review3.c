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
#include "sim.h"
#include "unity.h"

static sim_t S;
static cc_wdp_t W;
#define C (&S.core)
#define MIN_MS (60 * 1000)
#define CHECK_NO_WINDOW_MS 1000 /* cc_core.c CC_CHECK_NO_WINDOW_MS (§2.3.2 row 7) */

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
  S.w.v_ac = 15.5f; /* below NO_AC (16.0); AC_FAIL not set */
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
  static const uint16_t hz[] = {50, 60};
  static const cc_ms_t delay[] = {3, 7, 13};
  for (unsigned a = 0; a < 2; a++)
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
/* F4: AC_FAIL stuck at boot. The charged wait never falls behind the real
 * wall time, and F_AC_SENSE is raised no later than CC_WD_AC_FAIL_WALL_MAX_MS
 * (12.64 s, lead ruling: <= 13 s) after the deferral began, with slow flash
 * and WDOs at any phase. */

static void wdo_fires(void) {
  S.hw.arm = false;
  if (!S.hw.wdt_latch_stuck) S.hw.wdt_rst = true;
  S.hw.gap = true;
  for (int p = 0; p < CC_PIN__COUNT; p++) S.hw.pin[p] = false;
}

static cc_ms_t g_f4_min = INT64_MAX, g_f4_max = 0;
static void ac_wall(cc_ms_t boot_lat, cc_ms_t wdo_at, cc_ms_t d) {
  setUp();
  sim_hal_init(&S);
  S.hw.gap = true;
  S.w.ac_fail = true;
  S.hw.write_delay_ms = d;
  S.hw.wdo_deadline = wdo_at;
  S.now = boot_lat;
  cc_wdp_state_t st = cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, st);
  TEST_ASSERT_FALSE(S.hw.power_cut);
  const cc_ms_t origin = W.t_wait_ac; /* the deferral begins (boot 0 clock) */
  cc_ms_t R = 0;                      /* wall time of this boot's reset release, from boot 0's */
  int boots = 1;
  char msg[128];
  for (;;) {
    TEST_ASSERT_TRUE_MESSAGE(boots < 200, "no progress");
    while (st == CC_WDP_WAIT_AC && !S.hw.power_cut) {
      const cc_ms_t t = S.now + CC_WD_POLL_MAX_MS;
      if (t > wdo_at) break;
      S.now = t;
      const cc_ms_t charged = W.ac_wait_base + (t - W.t_wait_ac);
      snprintf(msg, sizeof(msg), "lat %lld wdo %lld d %lld boot %d: charged %lld < real %lld", (long long)boot_lat,
               (long long)wdo_at, (long long)d, boots, (long long)charged, (long long)(R + t - origin));
      TEST_ASSERT_TRUE_MESSAGE(charged >= R + t - origin, msg);
      st = cc_wdp_poll(&W, &S.hal, t);
    }
    if (st != CC_WDP_WAIT_AC && !S.hw.power_cut) break; /* raised on a running boot */
    /* the WDO resets the board at wdo_at on this boot's clock (a raise
     * whose write was cut by it is not durable: the next boot decides) */
    R += wdo_at + CC_WD_TRST_MAX_MS;
    wdo_fires();
    S.hw.power_cut = false;
    S.now = boot_lat;
    st = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
    boots++;
    if (st == CC_WDP_WAIT_AC && !S.hw.power_cut) {
      const cc_ms_t charged = W.ac_wait_base + (S.now - W.t_wait_ac);
      snprintf(msg, sizeof(msg), "lat %lld wdo %lld d %lld resume %d: charged %lld < real %lld", (long long)boot_lat,
               (long long)wdo_at, (long long)d, boots, (long long)charged, (long long)(R + S.now - origin));
      TEST_ASSERT_TRUE_MESSAGE(charged >= R + S.now - origin, msg);
    }
    if (st != CC_WDP_WAIT_AC && !S.hw.power_cut) break;
  }
  const cc_ms_t real = R + S.now - origin;
  snprintf(msg, sizeof(msg), "lat %lld wdo %lld d %lld: raised at %lld ms wall (%d boots)", (long long)boot_lat,
           (long long)wdo_at, (long long)d, (long long)real, boots);
  TEST_ASSERT_TRUE_MESSAGE(real <= CC_WD_AC_FAIL_WALL_MAX_MS, msg);
  TEST_ASSERT_EQUAL_MESSAGE(CC_WDP_FAILED, st, msg);
  TEST_ASSERT_EQUAL_MESSAGE(CC_WDF_AC_SENSE, W.fail, msg);
  TEST_ASSERT_EQUAL_UINT8_MESSAGE(1, W.attempts, msg);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_WDI]);
  if (real < g_f4_min) g_f4_min = real;
  if (real > g_f4_max) g_f4_max = real;
}
static void test_r3_f4_ac_fail_wall_sweep(void) {
  static const cc_ms_t lat[] = {100, 600, 900};
  static const cc_ms_t wdo[] = {400, 1360, 1840};
  static const cc_ms_t dl[] = {0, 7, 300, 600};
  unsigned runs = 0;
  for (unsigned a = 0; a < 3; a++)
    for (unsigned b = 0; b < 3; b++)
      for (unsigned c = 0; c < 4; c++) {
        if (lat[a] + 3 * dl[c] + 20 > wdo[b]) continue; /* boot 0 cannot reach the deferral */
        if (lat[a] + dl[c] > CC_WD_BOOT_WRITE_MAX_MS) continue; /* outside the boot allocation */
        ac_wall(lat[a], wdo[b], dl[c]);
        runs++;
      }
  printf("f4: %u cases, F_AC_SENSE raised between %lld and %lld ms of wall time (bound %d)\n", runs,
         (long long)g_f4_min, (long long)g_f4_max, (int)CC_WD_AC_FAIL_WALL_MAX_MS);
  TEST_ASSERT_TRUE(runs >= 10);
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
  bool fan_fault = false;
  for (int i = 0; i < 10; i++) {
    sim_step(&S);
    if (C->ch[CC_Y1].reason == CC_R_FAN_FAULT) fan_fault = true;
    if (t_low == CC_NEVER && !S.hw.pin[CC_PIN_REQ_Y1]) t_low = S.now;
  }
  if (kind == 0) {
    TEST_ASSERT_FALSE_MESSAGE(fan_fault, "AC loss is not a fan fault");
    return;
  }
  printf("f5 kind %d: Y1 low after %lld ms, fan_fault %d, mo_cause %d\n", kind, (long long)(t_low - t0), fan_fault,
         C->ch[CC_Y1].mo_cause);
  TEST_ASSERT_TRUE(t_low != CC_NEVER && t_low - t0 <= 200);
  TEST_ASSERT_EQUAL(CC_MO_PROTECTIVE_STOP, C->ch[CC_Y1].mo_cause);
}
static void test_r3_f5_undriven_fan_status_fail(void) { undriven_fan(1); }
static void test_r3_f5_undriven_fan_no_frames(void) { undriven_fan(2); }
static void test_r3_f5_undriven_fan_ref_fault(void) { undriven_fan(3); }
static void test_r3_f5_undriven_fan_ac_loss_control(void) { undriven_fan(0); }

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
  RUN_TEST(test_r3_f4_ac_fail_wall_sweep);
  RUN_TEST(test_r3_f5_undriven_fan_status_fail);
  RUN_TEST(test_r3_f5_undriven_fan_no_frames);
  RUN_TEST(test_r3_f5_undriven_fan_ref_fault);
  RUN_TEST(test_r3_f5_undriven_fan_ac_loss_control);
  RUN_TEST(test_r3_f6_check_late_delivery);
  RUN_TEST(test_r3_f6_g_interruption_bound);
  RUN_TEST(test_r3_f6_g_interruption_bound_y1_admission);
  RUN_TEST(test_r3_f7_staged_cfg_survives_ac_loss);
  RUN_TEST(test_r3_f7_cfg_change_in_lost_rides_through);
  RUN_TEST(test_r3_f7_cfg_change_in_lost_then_shutdown);
  RUN_TEST(test_r3_f8_prereq_change_during_charge);
  RUN_TEST(test_r3_f8_charge_torn_no_edge);
  RUN_TEST(test_r3_f8_reset_while_pending_keeps_charge);
  RUN_TEST(test_r3_f9_newest_not_at_edge);
  RUN_TEST(test_r3_f9_gap_in_window);
  RUN_TEST(test_r3_f9_v0_conservative_any_phase);
  return UNITY_END();
}
