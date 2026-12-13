/*
 * Regression tests for the hw-reviewer findings on 497944d (issue #5,
 * review comment 7632162439; lead rulings 7632183429). Each test names
 * the finding it covers. Like test_core.c these run on the simulated board
 * (sim.c): a model, not evidence about a board, relay or wiring.
 */
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "cc/cc_climate.h"
#include "sim.h"
#include "unity.h"

static sim_t S;
#define C (&S.core)
#define MIN_MS (60 * 1000)

void setUp(void) {}
void tearDown(void) {
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_both_high, "REQ_W1 and REQ_Y1 both high");
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_m_without_resv, "REQ_M rose without a verified proof_resv");
}

static bool p_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED; }
static bool p_probing(const sim_t *s) { return s->core.master == CC_M_PROBING; }
static bool p_proving(const sim_t *s) { return s->core.master == CC_M_PROVING; }
static bool p_y1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_Y1]; }
static bool p_hom_probing(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_PROBING;
}
static bool p_hom_proving(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_PROVING;
}
static bool p_hom_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED_HOM; }

static cc_ms_t last_rise(const sim_t *s, cc_pin_t p) {
  cc_ms_t t = CC_NEVER;
  for (unsigned i = 0; i < s->hw.ntrace && i < SIM_LOG_MAX; i++)
    if (s->hw.trace[i].pin == p && s->hw.trace[i].level) t = s->hw.trace[i].t;
  return t;
}

static void write_gate(const cc_gate_rec_t *g) {
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_GATE, CC_GATE_SCHEMA, g, sizeof(*g)));
}
static cc_gate_rec_t gate_k(cc_ch_t ch, cc_cls_t cls) {
  cc_gate_rec_t g;
  memset(&g, 0, sizeof(g));
  g.ph_auto_lift_op = -1;
  g.k[ch].in_k = 1;
  g.k[ch].kind = CC_CK_STUCK_ON;
  g.k[ch].cls = (uint8_t)cls;
  return g;
}

/* ================================================================ */
/* Finding 2: the watchdog kick needs a fresh, new classification and a
 * clean step (status read, read-back, no internal error). */

static unsigned kicks_over(cc_ms_t ms) {
  const unsigned n0 = S.hw.nkicks;
  sim_run_ms(&S, ms);
  return S.hw.nkicks - n0;
}

static void boot_closed_idle(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(kicks_over(1000) > 0); /* control: kicks run when everything is clean */
}

static void test_f2_frozen_frame_stops_kicks(void) {
  boot_closed_idle();
  S.w.freeze_frame = true; /* the sense task keeps handing over the same frame */
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, kicks_over(2000));
  TEST_ASSERT_FALSE(C->have_frame);
}

static void test_f2_aged_frame_stops_kicks(void) {
  boot_closed_idle();
  S.w.frame_age_ms = CC_CLASS_MAX_AGE_MS + 50; /* each frame new but ended 250 ms ago */
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, kicks_over(2000));
  TEST_ASSERT_FALSE(C->have_frame);
  /* missed kicks are never caught up: the WDO resets the board */
  TEST_ASSERT_TRUE(C->kick.late);
}

static void test_f2_no_frames_stops_kicks(void) {
  boot_closed_idle();
  S.w.no_frames = true;
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, kicks_over(2000));
}

static void test_f2_status_fail_stops_kicks(void) {
  boot_closed_idle();
  S.w.status_fail = true;
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, kicks_over(2000));
}

static void test_f2_internal_error_stops_kicks(void) {
  boot_closed_idle();
  S.w.internal_err = true;
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, kicks_over(2000));
}

static void test_f2_readback_mismatch_stops_kicks(void) {
  boot_closed_idle();
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  S.hw.pin_stuck_high[CC_PIN_REQ_W1] = true; /* commanded low, reads high */
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL_UINT(0, kicks_over(2000));
}

/* ================================================================ */
/* Finding 3: ARM_SET is non-actuating only if every REQ pin reads low;
 * ARM and AC are re-checked right before the REQ_M edge; the proof aborts on
 * a failed status read; cl_t0 is the real edge time. */

static void test_f3_req_pin_high_blocks_arm_set(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.hw.wdo_model = true; /* the missed kicks reset the board (round 2 F2) */
  S.hw.pin_stuck_high[CC_PIN_REQ_G] = true;
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  S.hw.pin_stuck_high[CC_PIN_REQ_G] = false;
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(S.hw.pulses[CC_PIN_ARM_SET] > 0);
}

static void test_f3_req_m_high_blocks_arm_set(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.hw.pin_stuck_high[CC_PIN_REQ_M] = true;
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
}

static bool p_edge_refused(const sim_t *s) { return sim_log_has(s, CC_LOG_PROBE_RAW, 300); }

static void test_f3_arm_lost_before_edge(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_probing));
  S.hw.drop_arm_on_write = true; /* ARM falls while proof_resv is written */
  TEST_ASSERT_TRUE(sim_run_until(&S, 30 * 1000, p_edge_refused));
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold); /* no pulse: no failed proof */
  /* re-armed, the close goes on */
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}

static void test_f3_ac_fail_before_edge(void) {
  /* AC_FAIL seen in the pre-edge status read blocks the edge. */
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_probing));
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
}

static void slow_flash_edge(unsigned hz, cc_ms_t delay) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.cfg.mains_hz = (uint8_t)hz;
  cc_core_set_cfg(C, &S.cfg);
  S.hw.write_delay_ms = delay;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_proving));
  const cc_ms_t edge = last_rise(&S, CC_PIN_REQ_M);
  TEST_ASSERT_TRUE(edge != CC_NEVER);
  TEST_ASSERT_TRUE_MESSAGE(C->cl_t0 >= edge, "proof window clock starts before the REQ_M edge");
}

static void test_f3_slow_flash_60hz(void) { slow_flash_edge(60, 60); }

static void test_f3_status_fail_aborts_proof(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_proving));
  S.w.status_fail = true;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_ABORT, C->gate.ph_cause);
}

/* ================================================================ */
/* Finding 4: a gate or proof_resv record that cannot be read is not
 * absence. */

static void test_f4_gate_io_blocks_close(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.hw.read_io[CC_KEY_GATE * 2] = S.hw.read_io[CC_KEY_GATE * 2 + 1] = true;
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->e8_nvs);
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
}

static void test_f4_resv_io_is_interrupted(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.hw.read_io[CC_KEY_PROOF_RESV * 2] = S.hw.read_io[CC_KEY_PROOF_RESV * 2 + 1] = true;
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_TRUE(C->e8_nvs);
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
}

/* ================================================================ */
/* Finding 5: restart origins and the Y1 restart gate. */

/* An outside feed on Y1 that ends: min-off counts from the end of the feed. */
static void test_f5_origin_outside_feed_end(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 22.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 10 * MIN_MS);
  S.w.ext[CC_Y1] = true;
  sim_run_ms(&S, 5000);
  S.w.ext[CC_Y1] = false;
  const cc_ms_t t_end = S.now;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin >= t_end);
  sim_set_temp(&S, 27.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  TEST_ASSERT_TRUE(S.now - t_end >= CC_Y_MIN_OFF_MS);
}

/* Trust returns after an ambiguous spell during which Y1 was fed. */
static void test_f5_origin_trust_recovery(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 22.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 10 * MIN_MS);
  S.w.ext[CC_Y1] = true;
  sim_run_ms(&S, 2000);
  S.w.force_amb[CC_Y1] = true; /* the end of the feed is not seen */
  sim_run_ms(&S, 500);
  S.w.ext[CC_Y1] = false;
  sim_run_ms(&S, 500);
  S.w.force_amb[CC_Y1] = false;
  const cc_ms_t t_back = S.now;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin >= t_back);
}

/* AC return needs a status read: a failed read is never AC return. */
static void test_f5_status_fail_is_not_ac_return(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ac_fail = true;
  sim_run_ms(&S, 300);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  const uint32_t e0 = C->epoch;
  S.w.status_fail = true;
  S.w.ac_fail = false;
  sim_run_ms(&S, 600);
  TEST_ASSERT_NOT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_EQUAL_UINT32(e0, C->epoch);
}

/* Y1 never starts while GAP is set or the status read failed. */
static void test_f5_y1_held_without_status(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 22.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 10 * MIN_MS);
  S.hw.wdo_model = true; /* round 2 F2: missed kicks latch all-off, then the WDO resets */
  S.w.status_fail = true;
  sim_set_temp(&S, 27.0f);
  sim_run_ms(&S, 1000);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_R_MIN_OFF, C->ch[CC_Y1].reason);
  sim_run_ms(&S, 29 * 1000);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_TRUE(S.hw.wdo_count > 0);
  S.w.status_fail = false;
  /* the failed reads also unqualified sense; Y1 resumes after the re-close */
  TEST_ASSERT_TRUE(sim_run_until(&S, 20 * MIN_MS, p_y1_high));
}

/* GAP still set after the CLR_GAP pulse (latch did not release): Y1 is not
 * requested however long its min-off has run; it starts once GAP reads clear. */
static void test_f5_gap_stuck_holds_y1(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 22.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  S.w.gap_stuck = true;
  S.w.ac_fail = true;
  sim_run_ms(&S, 300);
  S.w.ac_fail = false;
  sim_set_temp(&S, 27.0f);
  const unsigned n0 = S.hw.pulses[CC_PIN_CLR_GAP];
  sim_run_ms(&S, 20 * MIN_MS);
  TEST_ASSERT_TRUE(S.hw.pulses[CC_PIN_CLR_GAP] > n0); /* min-off ran out; release tried */
  TEST_ASSERT_TRUE(S.hw.gap);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_R_MIN_OFF, C->ch[CC_Y1].reason);
  S.w.gap_stuck = false;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_y1_high));
}
/* The CLR_GAP release triggers a full tick: Y1 starts within one step of the
 * release read-back, not up to 10 s later. */
static void test_f5_clr_gap_event_full_tick(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 3 * MIN_MS);
  S.w.ac_fail = true;
  sim_run_ms(&S, 300);
  S.w.ac_fail = false;
  const unsigned n0 = S.hw.pulses[CC_PIN_CLR_GAP];
  cc_ms_t t_clr = CC_NEVER;
  for (int i = 0; i < 100000 && t_clr == CC_NEVER; i++) {
    sim_step(&S);
    if (S.hw.pulses[CC_PIN_CLR_GAP] != n0) t_clr = S.now;
  }
  TEST_ASSERT_TRUE(t_clr != CC_NEVER);
  TEST_ASSERT_TRUE(sim_run_until(&S, 30 * 1000, p_y1_high));
  /* G first (CC_G_FIRST_MS), then Y1: the call itself started at the event tick */
  const cc_ms_t g_rise = last_rise(&S, CC_PIN_REQ_G);
  char m[160];
  snprintf(m, sizeof m, "G %lld ms, Y1 %lld ms after CLR_GAP", (long long)(g_rise - t_clr), (long long)(S.now - t_clr));
  TEST_ASSERT_TRUE_MESSAGE(g_rise - t_clr <= 300, m);
  TEST_ASSERT_TRUE_MESSAGE(S.now - t_clr <= CC_G_FIRST_MS + 400, m);
}

/* ================================================================ */
/* Finding 6: the heat_on_master veto list while the close runs. */

static void hom_setup(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_W1] = CC_CLS_FULL;
  cc_gate_rec_t g = gate_k(CC_W1, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
}

static void test_f6_control_hom_closes(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_closed));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}

/* Y1 reads open while probing: Y1 must read off, so the close ends. */
static void test_f6_y1_open_vetoes_probe(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_probing));
  S.w.load[CC_Y1] = false;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_HOM_VETO, CC_M_PROBING));
}

/* Mode changed to Off just before the edge: no pulse (demand is read this
 * step, not at the next 10 s full tick). */
static void test_f6_demand_withdrawn_before_edge(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_probing));
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  sim_step(&S);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_NOT_EQUAL(CC_M_PROVING, C->master);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
}

/* Setpoint satisfied during the proof: REQ_M low at this step, incomplete. */
static void test_f6_demand_withdrawn_during_proof(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_proving));
  sim_set_temp(&S, 25.0f);
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INCOMPLETE, C->gate.ph_cause);
}

/* ================================================================ */
/* Finding 7 (lead ruling): eligible lift probes; mask changed -> installer. */

static void fail_one_proof(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_proving));
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}

/* An outside feed found at every lift probe (t5): never eligible, no lift. */
static void test_f7_t5_probe_never_lifts(void) {
  fail_one_proof();
  S.w.ext[CC_W1] = true;
  sim_run_ms(&S, 40 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  S.w.ext[CC_W1] = false;
  sim_run_ms(&S, 20 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.lifts);
}

/* A break in qualification after one eligible probe restarts the count. */
static bool p_one_probe(const sim_t *s) { return s->hw.lift_probes_ok >= 1; }
static void test_f7_qual_break_resets_probe_count(void) {
  fail_one_proof();
  TEST_ASSERT_TRUE(sim_run_until(&S, 20 * MIN_MS, p_one_probe));
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  S.w.f_sense_ref = true; /* unqualified for a moment */
  sim_run_ms(&S, 1000);
  S.w.f_sense_ref = false;
  const unsigned p0 = S.hw.lift_probes_ok;
  sim_run_ms(&S, 30 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.lifts);
  TEST_ASSERT_TRUE(S.hw.lift_probes_ok - p0 >= 2);
}

/* r4: the mask changed. Installer only; the old mask coming back does not
 * auto-lift. */
static bool p_mask_changed(const sim_t *s) {
  return s->core.gate.k[CC_G].cause == CC_CAUSE_MASK_CHANGED;
}
static void test_f7_mask_changed_installer_only(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  cc_gate_rec_t g = gate_k(CC_G, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true); /* no short in the world: r4 */
  /* Round 5: the r4 outcome itself latches installer-only, in the same step
   * and in the flushed gate record. The Q-FW-46 mismatch latch would catch
   * a lapse one sense window later; it must not be what this relies on. */
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_mask_changed));
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  cc_gate_rec_t st;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, CC_GATE_SCHEMA, &st, sizeof(st), NULL));
  TEST_ASSERT_EQUAL_UINT8(1, st.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, st.ph_installer_only);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_MASK_CHANGED, C->gate.k[CC_G].cause);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  S.w.short_cls[CC_G] = CC_CLS_FULL; /* the old mask reappears */
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.lifts);
  cc_core_installer_clear(C);
  S.w.short_cls[CC_G] = -1;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_closed));
}

/* ================================================================ */
/* Finding 13: V0 and RING_VALID come from the means before the AC_FAIL edge. */

#define NO_EDGE ((cc_ms_t)INT64_MAX)
static cc_ms_t g_edge;
static float g_pre, g_post;
static float trace_step(cc_ms_t t) { return t <= g_edge ? g_pre : g_post; }
static float trace_hole(cc_ms_t t) {
  if (t <= g_edge && t > g_edge - 60) return NAN; /* invalid means just before the edge */
  return g_pre;
}

static bool p_shutdown(const sim_t *s) { return s->core.power == CC_POWER_SHUTDOWN; }
static bool p_power_ok(const sim_t *s) { return s->core.power == CC_POWER_OK; }

static void loss_at_step_start(void) {
  g_edge = S.now; /* the sim puts the edge at the start of the step's first tick */
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
}

static void test_f13_v0_from_before_edge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  g_edge = NO_EDGE;
  g_pre = 2.45f;
  g_post = 2.10f; /* the cell sags once the boost carries the load */
  S.vsup_trace = trace_step;
  sim_run_ms(&S, 1000);
  loss_at_step_start();
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_shutdown));
  TEST_ASSERT_TRUE(C->lg.p.ring_valid);
  TEST_ASSERT_FLOAT_WITHIN(0.002f, 2.45f + CC_LG_V0_RING_OFFSET, C->lg.p.v0_hi);
}

static void test_f13_invalid_history_no_v0(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  g_edge = NO_EDGE;
  g_pre = 2.30f;
  S.vsup_trace = trace_step;
  g_post = 2.30f;
  sim_run_ms(&S, 1000);
  g_edge = S.now + 1000; /* the planned edge; the hole is in the means before it */
  S.vsup_trace = trace_hole;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL_INT64(g_edge, S.now);
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_shutdown));
  TEST_ASSERT_FALSE(C->lg.p.ring_valid);
  TEST_ASSERT_FLOAT_WITHIN(0.001f, CC_LG_V0_NO_HISTORY, C->lg.p.v0_hi);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_LG_NO_HISTORY, 0));
}

/* A recovered dip, then a real loss: the second loss uses its own edge. */
static void test_f13_recovered_dip_then_loss(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  g_edge = NO_EDGE;
  g_pre = g_post = 2.45f;
  S.vsup_trace = trace_step;
  sim_run_ms(&S, 1000);
  loss_at_step_start();
  sim_run_ms(&S, 200);
  S.w.ac_fail = false;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  g_pre = 2.32f;
  g_post = 2.00f;
  g_edge = NO_EDGE;
  sim_run_ms(&S, 1000);
  loss_at_step_start();
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_shutdown));
  TEST_ASSERT_TRUE(C->lg.p.ring_valid);
  TEST_ASSERT_FLOAT_WITHIN(0.002f, 2.32f + CC_LG_V0_RING_OFFSET, C->lg.p.v0_hi);
}

/* A loss seen without a usable AC_FAIL edge (detector stuck, frame cross-check
 * only) has no history: the conservative V0. */
static void test_f13_no_edge_no_history(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 1000);
  S.w.detector_stuck = true;
  S.w.ac_fail = true;
  sim_run_ms(&S, 5000);
  if (C->power == CC_POWER_SHUTDOWN) {
    TEST_ASSERT_FALSE(C->lg.p.ring_valid);
    TEST_ASSERT_FLOAT_WITHIN(0.001f, CC_LG_V0_NO_HISTORY, C->lg.p.v0_hi);
  }
}

/* Q-E17 (#3): hold-up loads. The backlight goes off in the step that sees
 * AC_FAIL and may not come back; the TX cap holds through lost and shutdown,
 * and both end at the AC return. Model only: the board port's backlight
 * driver and Wi-Fi TX power are bench items. */
static void test_qe17_holdup_loads(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 2000);
  S.hw.pin[CC_PIN_BL_PWM] = true; /* the UI has the screen on */
  TEST_ASSERT_TRUE(cc_core_backlight_allowed(C));
  TEST_ASSERT_FALSE(cc_core_tx_cap(C));
  S.w.ac_fail = true;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_BL_PWM]);
  TEST_ASSERT_FALSE(cc_core_backlight_allowed(C));
  TEST_ASSERT_TRUE(cc_core_tx_cap(C));
  /* a dip that returns: both limits end at the AC return */
  sim_run_ms(&S, 300);
  TEST_ASSERT_TRUE(cc_core_tx_cap(C));
  S.w.ac_fail = false;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_power_ok));
  TEST_ASSERT_TRUE(cc_core_backlight_allowed(C));
  TEST_ASSERT_FALSE(cc_core_tx_cap(C));
  /* a loss that becomes a shutdown: the limits hold through it */
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_shutdown));
  TEST_ASSERT_FALSE(cc_core_backlight_allowed(C));
  TEST_ASSERT_TRUE(cc_core_tx_cap(C));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_BL_PWM]);
}

/* ================================================================ */
/* Finding 8: ARM lost with the device up re-admits; a fan we do not drive
 * stops Y1 when it loses power. (WDO cadence: test_wdproof.c.) */

static void test_f8_arm_loss_closed_readmits(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 2000);
  const unsigned rises = S.hw.m_rises, sets = S.hw.pulses[CC_PIN_ARM_SET];
  S.hw.arm = false; /* HOLD_TRIP-style ARM clear, MCU carries on, AC present */
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_MOPEN_ARM, C->open_reason);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL(CC_CT_AC_RETURN, C->ctype);
  sim_run_ms(&S, 5000);



  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(rises + 1, S.hw.m_rises);
  TEST_ASSERT_TRUE(S.hw.pulses[CC_PIN_ARM_SET] > sets);
  TEST_ASSERT_TRUE(S.hw.arm);
}

/* ARM lost after the AC return was already processed with the master still
 * closed: the old path assigned ac_return only to an open master. */
static void test_f8_arm_loss_after_return_readmits(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 2000);
  S.w.ac_fail = true;
  sim_run_ms(&S, 500); /* a dip: the master rides through closed */
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  S.w.ac_fail = false;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_power_ok));
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  const unsigned rises = S.hw.m_rises;
  S.hw.arm = false; /* the ARM clear is read only now */
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(rises + 1, S.hw.m_rises);
}

static bool p_y1_low(const sim_t *s) { return !s->hw.pin[CC_PIN_REQ_Y1]; }

static void test_f8_external_fan_loss_stops_y1(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  S.w.ext[CC_G] = true; /* the air handler's fan is fed from elsewhere */
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]); /* we never drove the fan */
  sim_run_ms(&S, 5000);
  S.w.ext[CC_G] = false; /* that fan loses power */
  TEST_ASSERT_TRUE(sim_run_until(&S, 1000, p_y1_low));
  TEST_ASSERT_EQUAL(CC_MO_PROTECTIVE_STOP, C->ch[CC_Y1].mo_cause); /* not a normal end after min-run */
}

/* ================================================================ */
/* Finding 10: a configuration change re-admits as `check` from any state,
 * with the whole new configuration installed only at a clean boundary. */

static bool p_admitting(const sim_t *s) { return s->core.master == CC_M_ADMITTING; }
static bool p_check(const sim_t *s);
static bool p_w1_high(const sim_t *s);

typedef enum { F10_CLOSED, F10_ADMITTING, F10_PROBING, F10_PROVING, F10_CHECK } f10_state_t;
typedef enum { F10_BOARD, F10_WIRING, F10_TIMER, F10_INTERLOCK, F10_FROST, F10_NKIND } f10_kind_t;

static void f10_reach(f10_state_t st) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  switch (st) {
    case F10_CLOSED:
      sim_boot_to_closed(&S);
      TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_y1_high));
      break;
    case F10_ADMITTING: TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_admitting)); break;
    case F10_PROBING: TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_probing)); break;
    case F10_PROVING: TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_proving)); break;
    case F10_CHECK:
      sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO); /* the daily test runs with no call */
      sim_boot_to_closed(&S);
      sim_run_ms(&S, MIN_MS);
      C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
      TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
      break;
  }
}

static void f10_change(f10_kind_t k, cc_cfg_t *n) {
  switch (k) {
    case F10_BOARD: n->board_rev = (uint16_t)(n->board_rev + 1); break;
    case F10_WIRING: n->configured[CC_W1] = false; break;
    case F10_TIMER: n->y_min_off_ms = 7 * MIN_MS; break;
    case F10_INTERLOCK: n->t_interlock_ms = CC_T_INTERLOCK_MS + 30000; break;
    case F10_FROST: n->frost_sp = (cc_c10_t)(n->frost_sp + 10); break;
    default: break;
  }
}

static void f10_installed(f10_kind_t k, const cc_cfg_t *n) {
  switch (k) {
    case F10_BOARD: TEST_ASSERT_EQUAL_UINT16(n->board_rev, C->cfg.board_rev); break;
    case F10_WIRING: TEST_ASSERT_FALSE(C->cfg.configured[CC_W1]); break;
    case F10_TIMER: TEST_ASSERT_EQUAL_UINT32(n->y_min_off_ms, C->cfg.y_min_off_ms); break;
    case F10_INTERLOCK: TEST_ASSERT_EQUAL_UINT32(n->t_interlock_ms, C->cfg.t_interlock_ms); break;
    case F10_FROST: TEST_ASSERT_EQUAL_INT(n->frost_sp, C->cfg.frost_sp); break;
    default: break;
  }
}

static void f10_run(f10_state_t st) {
  for (int k = 0; k < F10_NKIND; k++) {
    f10_reach(st);
    const bool busy = st == F10_PROVING || st == F10_CHECK;
    const cc_cfg_t old = C->cfg;
    cc_cfg_t n = S.cfg;
    f10_change((f10_kind_t)k, &n);
    TEST_ASSERT_TRUE(cc_core_set_cfg(C, &n));
    const cc_ms_t t_change = S.now;
    bool saw_adm = false;
    bool closed = false;
    int ctype_seen = -1;
    for (int i = 0; i < 15 * 60 * 100 && !closed; i++) {
      sim_step(&S);
      /* nothing runs under the old configuration once it is replaced, and
       * the running proof or check never sees the new one */
      TEST_ASSERT_FALSE_MESSAGE(S.hw.pin[CC_PIN_REQ_Y1], "Y1 admitted before the re-close");
      TEST_ASSERT_FALSE_MESSAGE(S.hw.pin[CC_PIN_REQ_W1], "W1 admitted before the re-close");
      if (C->master == CC_M_PROVING || C->master == CC_M_CHECK) {
        if (C->cfg_reclose_pending && busy)
          TEST_ASSERT_EQUAL_MEMORY_MESSAGE(&old, &C->cfg, sizeof(old), "config changed inside a proof/check");
      }
      if (C->master == CC_M_ADMITTING && C->ch[CC_Y1].reason == CC_R_ADMISSION) {
        TEST_ASSERT_EQUAL(CC_ADM_CHECK, C->ch[CC_Y1].adm_cause);
        saw_adm = true;
      }
      if (C->master == CC_M_PROBING || C->master == CC_M_PROVING) ctype_seen = (int)C->ctype;
      closed = C->master == CC_M_CLOSED && !C->cfg_reclose_pending && last_rise(&S, CC_PIN_REQ_M) > t_change;
    }
    TEST_ASSERT_TRUE_MESSAGE(closed, "no re-close");
    TEST_ASSERT_EQUAL(CC_CT_RECHECK, ctype_seen); /* the re-close ran as a check close */
    TEST_ASSERT_FALSE(C->cfg_next_valid);
    f10_installed((f10_kind_t)k, &n);
    (void)saw_adm;
  }
}

static void test_f10_change_closed(void) { f10_run(F10_CLOSED); }
static void test_f10_change_admitting(void) { f10_run(F10_ADMITTING); }
static void test_f10_change_probing(void) { f10_run(F10_PROBING); }
static void test_f10_change_proving(void) { f10_run(F10_PROVING); }
static void test_f10_change_checking(void) { f10_run(F10_CHECK); }

/* An admitting close keeps no old close type: Y1 reports R_ADMISSION cause
 * check right after the change. */
static void test_f10_admitting_reports_check(void) {
  f10_reach(F10_ADMITTING);
  TEST_ASSERT_EQUAL(CC_CT_BOOT, C->ctype);
  S.cfg.y_min_off_ms = 7 * MIN_MS;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL(CC_CT_RECHECK, C->ctype);
  TEST_ASSERT_EQUAL(CC_R_ADMISSION, C->ch[CC_Y1].reason);
  TEST_ASSERT_EQUAL(CC_ADM_CHECK, C->ch[CC_Y1].adm_cause);
}

/* heat_on_master: the call reports R_ADMISSION (cause check) while its close
 * runs; a configuration change during its proof is a veto (non-pass). */
static void test_f10_hom_reports_admission(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_probing));
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_R_ADMISSION, C->ch[CC_W1].reason);
  TEST_ASSERT_EQUAL(CC_ADM_CHECK, C->ch[CC_W1].adm_cause);
}

static void test_f10_hom_proof_change_is_nonpass(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_proving));
  S.cfg.frost_sp = (cc_c10_t)(S.cfg.frost_sp + 10);
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INCOMPLETE, C->gate.ph_cause);
}

/* dc_injected follows the configuration at the transition, both ways. */
static void test_f10_dc_injected_transition(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  S.cfg.dc_injected = true;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_DC_INJECTED, C->power);
  S.cfg.dc_injected = false;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
}

/* Round 9 (lead ruling: the contract covers 60 Hz only): a 50 Hz (or any
 * non-60) setting is refused at the control boundary with no stop; the
 * configuration in force is kept and the master stays closed. At init a
 * non-60 value runs at 60 Hz and is logged as a rejection. */
static void test_r9_50hz_rejected(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 2000);
  const unsigned rejects = C->cfg_rejects;
  const uint16_t bad[] = {50, 0, 61};
  for (unsigned i = 0; i < 3; i++) {
    S.cfg.mains_hz = bad[i];
    TEST_ASSERT_FALSE(cc_core_set_cfg(C, &S.cfg));
    TEST_ASSERT_FALSE(C->cfg_next_valid);
    TEST_ASSERT_EQUAL_UINT16(60, C->cfg.mains_hz);
  }
  TEST_ASSERT_EQUAL_UINT(rejects + 3, C->cfg_rejects);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_REJECTED, 128));
  sim_run_ms(&S, 3 * MIN_MS);
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  TEST_ASSERT_TRUE(C->qualified);
  /* a reboot with 50 Hz in the stored configuration runs at 60 Hz */
  S.cfg.mains_hz = 50;
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_UINT16(60, C->cfg.mains_hz);
  TEST_ASSERT_EQUAL_UINT(1, C->cfg_rejects);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_REJECTED, 128));
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT16(60, C->frame.mains_hz);
}

/* ================================================================ */
/* Finding 11: the 5 C frost floor at the control boundary. */

static void test_f11_boot_below_floor_runs_at_floor(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.cfg.frost_sp = 30; /* CRC-valid persisted value below the floor */
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_INT(CC_FROST_SP_MIN_C10, C->cfg.frost_sp);
  TEST_ASSERT_TRUE(C->a15_frost);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_A15_FROST_SP, 30));
  /* protection acts at the floor: 4.0 C calls W1 in mode Off */
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  sim_set_temp(&S, 4.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_w1_high));
}

static void test_f11_boot_above_range_runs_default(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.cfg.frost_sp = 32000;
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_INT(CC_FROST_SP_DEFAULT_C10, C->cfg.frost_sp);
  TEST_ASSERT_TRUE(C->a15_frost);
}

static void test_f11_runtime_below_floor_rejected(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  const unsigned rejects = C->cfg_rejects;
  cc_cfg_t n = S.cfg;
  n.frost_sp = 49;
  TEST_ASSERT_FALSE(cc_core_set_cfg(C, &n));
  n.frost_sp = -32768;
  TEST_ASSERT_FALSE(cc_core_set_cfg(C, &n));
  n.frost_sp = CC_FROST_SP_MAX_C10 + 1;
  TEST_ASSERT_FALSE(cc_core_set_cfg(C, &n));
  TEST_ASSERT_EQUAL_UINT(rejects + 3, C->cfg_rejects);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_REJECTED, 64));
  TEST_ASSERT_EQUAL_INT(CC_FROST_SP_DEFAULT_C10, C->cfg.frost_sp);
  TEST_ASSERT_FALSE(C->cfg_reclose_pending); /* nothing taken, nothing stopped */
  sim_set_temp(&S, 4.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_w1_high));
}

/* UBSan boundary inputs for the Fahrenheit path (built with
 * -fsanitize=undefined -fno-sanitize-recover: an overflow aborts). */
static void test_f11_fahrenheit_extremes(void) {
  cc_c10_t v = 0;
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_BELOW_FLOOR, cc_frost_validate_f(CC_ROLE_INSTALLER, INT_MIN, &v));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_OUT_OF_RANGE, cc_frost_validate_f(CC_ROLE_INSTALLER, INT_MAX, &v));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_BELOW_FLOOR, cc_frost_validate_f(CC_ROLE_INSTALLER, INT_MIN / 50, &v));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_OUT_OF_RANGE, cc_frost_validate_f(CC_ROLE_INSTALLER, INT_MAX / 50 + 33, &v));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_BELOW_FLOOR, cc_frost_validate_f(CC_ROLE_INSTALLER, 40, &v));
  TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_f(CC_ROLE_INSTALLER, 41, &v));
  TEST_ASSERT_EQUAL_INT(50, v);
  TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_f(CC_ROLE_INSTALLER, 53, &v));
  TEST_ASSERT_EQUAL_INT(117, v);
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_OUT_OF_RANGE, cc_frost_validate_f(CC_ROLE_INSTALLER, 54, &v));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_ROLE, cc_frost_validate_f(CC_ROLE_USER, INT_MAX, &v));
}

/* ================================================================ */
/* Finding 9: daily and external rechecks: bounded, no verdict not recorded,
 * fault before timestamp, a feed ending is not a stuck switch. */

static bool p_check(const sim_t *s) { return s->core.master == CC_M_CHECK; }
static bool p_not_check(const sim_t *s) { return s->core.master != CC_M_CHECK; }
static bool p_w1_external(const sim_t *s) { return s->core.ch[CC_W1].external; }
static bool p_g_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_G]; }
static bool p_w1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_W1]; }

static void test_f9_daily_no_verdict_not_recorded(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  const int64_t last0 = C->daily_last_op;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  S.w.force_rho = true; /* no readable rho: no eligible verdict window */
  S.w.rho_pos = S.w.rho_neg = CC_RHO_X;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_not_check));
  S.w.force_rho = false;
  TEST_ASSERT_TRUE(C->daily_last_op == last0); /* inconclusive: not a completed test */
  TEST_ASSERT_TRUE(C->daily_retry_at != CC_NEVER);
  /* retried after T_RECHECK, not 24 h later; then it is recorded */
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  S.hw.nlog = 0;
  TEST_ASSERT_TRUE(sim_run_until(&S, CC_T_RECHECK_MS + MIN_MS, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_not_check));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_DAILY_TEST, CC_S1_R9));
  TEST_ASSERT_TRUE(C->daily_last_op > last0);
}

/* Power is cut after the first flash write of the verdict: the fault record
 * must be the one that landed, never the "test done" timestamp alone. */
static void test_f9_daily_short_fault_before_timestamp(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.master_short = true;
  sim_run_ms(&S, MIN_MS);
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  cc_counters_rec_t before;
  memset(&before, 0, sizeof(before));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &before, sizeof(before), NULL));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  S.hw.reset_after_writes = 1;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_not_check));
  TEST_ASSERT_TRUE(S.hw.power_cut);
  S.hw.power_cut = false;
  sim_reboot(&S, true);
  TEST_ASSERT_NOT_EQUAL(0, C->gate.master_short);               /* the fault landed */
  TEST_ASSERT_TRUE(C->daily_last_op == before.daily_last_op);    /* the timestamp did not */
}

static void ext_w1_closed(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ext[CC_W1] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_w1_external));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
}

static void test_f9_recheck_no_window_bounded(void) {
  ext_w1_closed();
  TEST_ASSERT_TRUE(sim_run_until(&S, 12 * MIN_MS, p_check));
  const cc_ms_t t0 = S.now;
  S.w.no_frames = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_TRUE(S.now - t0 <= 1000 + 100); /* row 7 bound, one 100 ms step of slack */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_W1)); /* no verdict: nothing inferred */
  TEST_ASSERT_EQUAL(CC_CT_TRUST_RETURN, C->ctype);
  TEST_ASSERT_TRUE(C->ch[CC_W1].external);
}

static void test_f9_recheck_ambiguous_bounded(void) {
  ext_w1_closed();
  TEST_ASSERT_TRUE(sim_run_until(&S, 12 * MIN_MS, p_check));
  const cc_ms_t t0 = S.now;
  S.w.force_amb[CC_T_W1] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_not_check));
  S.w.force_amb[CC_T_W1] = false;
  TEST_ASSERT_TRUE(S.now - t0 <= CC_T_AMB_MS + 300 + 100); /* path B ceiling 2.3 s */
}

static void test_f9_recheck_feed_ends_not_stuck_on(void) {
  ext_w1_closed();
  TEST_ASSERT_TRUE(sim_run_until(&S, 12 * MIN_MS, p_check));
  S.w.ext[CC_W1] = false; /* the outside feed ends during the open window */
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_W1));
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_closed));
  sim_run_ms(&S, 2000);
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_W1));
  TEST_ASSERT_FALSE(C->ch[CC_W1].external); /* ended at not_energised with the master closed */
  /* our W1 still works */
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_w1_high));
}

/* A G call is interrupted for the check (<= 1 s with REQ_M low) and the
 * recheck close; the fan does not wait on anything else. */
static void test_f9_fan_interruption_bound(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_mode(&S, CC_MODE_FAN, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ext[CC_W1] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_w1_external));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
  TEST_ASSERT_TRUE(sim_run_until(&S, 65 * MIN_MS, p_check));
  const cc_ms_t t_open = S.now;
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  const cc_ms_t t_check = S.now - t_open;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
  const cc_ms_t t_close = S.now - t_open;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_g_high));
  const cc_ms_t t_g = S.now - t_open;
  printf("f9 fan: check %lld ms, re-closed %lld ms, G back %lld ms\n", (long long)t_check, (long long)t_close,
         (long long)t_g);
  TEST_ASSERT_TRUE(t_check <= 1000 + 100);
  TEST_ASSERT_TRUE(t_g - t_close <= 300); /* G follows sense qualification after the close, not the 10 s tick */
}

/* ================================================================ */
/* Finding 12: Y_CYCLES spans resets; persisted counters are bounded. */

static cc_counters_rec_t f12_read(void) {
  cc_counters_rec_t cr;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cr, sizeof(cr), NULL));
  return cr;
}

/* three Y1 starts, a reset, and a fourth start is still refused by Y_CYCLES */
static void test_f12_y_cycles_across_reset(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  for (int i = 0; i < CC_Y_CYCLES_MAX; i++) {
    sim_set_temp(&S, 27.0f);
    TEST_ASSERT_TRUE(sim_run_until(&S, 20 * MIN_MS, p_y1_high));
    /* persisted at the start itself, not at the next 10 min checkpoint */
    TEST_ASSERT_EQUAL_UINT32((uint32_t)i + 1, f12_read().y1_n);
    if (i == CC_Y_CYCLES_MAX - 1) break;
    sim_run_ms(&S, 4 * MIN_MS);
    sim_set_temp(&S, 22.0f);
    TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_y1_low));
  }
  sim_reboot(&S, true); /* reset right after the third start */
  TEST_ASSERT_EQUAL_UINT(CC_Y_CYCLES_MAX, C->y1_nstarts);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  sim_run_ms(&S, 6 * MIN_MS); /* well past min-off and admission */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_R_CYCLES, C->ch[CC_Y1].reason);
}

/* CRC-valid extreme values are rejected before arithmetic (UBSan build) */
static void test_f12_extreme_counters_rejected(void) {
  static const int64_t ops[][2] = {
      {INT64_MAX, 0}, {INT64_MAX, INT64_MIN}, {1000, INT64_MIN}, {-1, -1}, {CC_OP_TIME_MAX_MS + 1, 0}};
  for (unsigned k = 0; k < sizeof(ops) / sizeof(ops[0]); k++) {
    sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
    sim_run_ms(&S, 1000);
    cc_counters_rec_t cr = {.op_time = ops[k][0], .daily_last_op = ops[k][1]};
    TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cr, sizeof(cr)));
    S.hw.nlog = 0;
    sim_reboot(&S, true);
    TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_OP_PERSIST_FAIL, CC_KEY_COUNTERS));
    TEST_ASSERT_TRUE(cc_core_op_time(C) >= 0 && cc_core_op_time(C) < CC_OP_DAY_MS);
    /* conservative: the Y_CYCLES budget is spent for one window */
    TEST_ASSERT_EQUAL_UINT(CC_Y_CYCLES_MAX, C->y1_nstarts);
    sim_run_ms(&S, 5 * MIN_MS); /* runs without overflow */
  }
  /* a ring with an impossible start is rejected the same way */
  cc_counters_rec_t bad = {.op_time = 10 * MIN_MS, .daily_last_op = 0, .y1_n = 2};
  bad.y1_starts[0] = 5 * MIN_MS;
  bad.y1_starts[1] = INT64_MAX;
  TEST_ASSERT_FALSE(cc_counters_valid(&bad));
  bad.y1_starts[1] = 6 * MIN_MS;
  TEST_ASSERT_TRUE(cc_counters_valid(&bad));
  bad.y1_n = CC_Y1_RING + 1;
  TEST_ASSERT_FALSE(cc_counters_valid(&bad));
}

/* a corrupt record blocks Y1 for one Y_CYCLES window, then allows it */
static void test_f12_corrupt_counters_conservative(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_run_ms(&S, 1000);
  for (int k = 0; k < 2; k++)
    if (S.hw.slot_len[CC_KEY_COUNTERS * 2 + k] > 0) S.hw.slot[CC_KEY_COUNTERS * 2 + k][5] ^= 0x5a;
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_set_temp(&S, 27.0f);
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_R_CYCLES, C->ch[CC_Y1].reason);
  TEST_ASSERT_TRUE(sim_run_until(&S, CC_Y_CYCLES_WINDOW_MS, p_y1_high));
}

/* auto-lift time beyond op_time is clamped, not trusted */
static void test_f12_auto_lift_bounded(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  C->gate.ph_auto_lift_op = INT64_MAX;
  C->gate_dirty = true;
  sim_run_ms(&S, 1000);
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(C->gate.ph_auto_lift_op >= 0 && C->gate.ph_auto_lift_op <= cc_core_op_time(C));
}

/* shutdown snapshot: the later op_time wins, an invalid one is refused */
static void test_f12_shutdown_snapshot_merge(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 15 * MIN_MS); /* one checkpoint at 10 min */
  cc_counters_rec_t snap;
  cc_core_counters_snapshot(C, &snap);
  TEST_ASSERT_TRUE(snap.op_time > f12_read().op_time);
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_counters_merge_shutdown(&S.hal, &snap));
  TEST_ASSERT_EQUAL_INT64(snap.op_time, f12_read().op_time);
  cc_counters_rec_t old = snap;
  old.op_time -= MIN_MS;
  old.daily_last_op = 0;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_counters_merge_shutdown(&S.hal, &old));
  TEST_ASSERT_EQUAL_INT64(snap.op_time, f12_read().op_time); /* not rolled back */
  old.op_time = INT64_MAX;
  TEST_ASSERT_EQUAL(CC_PR_CORRUPT, cc_counters_merge_shutdown(&S.hal, &old));
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_INT64(snap.op_time, cc_core_op_time(C));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_f2_frozen_frame_stops_kicks);
  RUN_TEST(test_f2_aged_frame_stops_kicks);
  RUN_TEST(test_f2_no_frames_stops_kicks);
  RUN_TEST(test_f2_status_fail_stops_kicks);
  RUN_TEST(test_f2_internal_error_stops_kicks);
  RUN_TEST(test_f2_readback_mismatch_stops_kicks);
  RUN_TEST(test_f3_req_pin_high_blocks_arm_set);
  RUN_TEST(test_f3_req_m_high_blocks_arm_set);
  RUN_TEST(test_f3_arm_lost_before_edge);
  RUN_TEST(test_f3_ac_fail_before_edge);
  RUN_TEST(test_f3_slow_flash_60hz);
  RUN_TEST(test_f3_status_fail_aborts_proof);
  RUN_TEST(test_f4_gate_io_blocks_close);
  RUN_TEST(test_f4_resv_io_is_interrupted);
  RUN_TEST(test_f5_origin_outside_feed_end);
  RUN_TEST(test_f5_origin_trust_recovery);
  RUN_TEST(test_f5_status_fail_is_not_ac_return);
  RUN_TEST(test_f5_y1_held_without_status);
  RUN_TEST(test_f5_clr_gap_event_full_tick);
  RUN_TEST(test_f5_gap_stuck_holds_y1);
  RUN_TEST(test_f6_control_hom_closes);
  RUN_TEST(test_f6_y1_open_vetoes_probe);
  RUN_TEST(test_f6_demand_withdrawn_before_edge);
  RUN_TEST(test_f6_demand_withdrawn_during_proof);
  RUN_TEST(test_f7_t5_probe_never_lifts);
  RUN_TEST(test_f7_qual_break_resets_probe_count);
  RUN_TEST(test_f7_mask_changed_installer_only);
  RUN_TEST(test_f13_v0_from_before_edge);
  RUN_TEST(test_f13_invalid_history_no_v0);
  RUN_TEST(test_f13_recovered_dip_then_loss);
  RUN_TEST(test_f13_no_edge_no_history);
  RUN_TEST(test_qe17_holdup_loads);
  RUN_TEST(test_f8_arm_loss_closed_readmits);
  RUN_TEST(test_f8_arm_loss_after_return_readmits);
  RUN_TEST(test_f8_external_fan_loss_stops_y1);
  RUN_TEST(test_f10_change_closed);
  RUN_TEST(test_f10_change_admitting);
  RUN_TEST(test_f10_change_probing);
  RUN_TEST(test_f10_change_proving);
  RUN_TEST(test_f10_change_checking);
  RUN_TEST(test_f10_admitting_reports_check);
  RUN_TEST(test_f10_hom_reports_admission);
  RUN_TEST(test_f10_hom_proof_change_is_nonpass);
  RUN_TEST(test_f10_dc_injected_transition);
  RUN_TEST(test_r9_50hz_rejected);
  RUN_TEST(test_f11_boot_below_floor_runs_at_floor);
  RUN_TEST(test_f11_boot_above_range_runs_default);
  RUN_TEST(test_f11_runtime_below_floor_rejected);
  RUN_TEST(test_f11_fahrenheit_extremes);
  RUN_TEST(test_f12_y_cycles_across_reset);
  RUN_TEST(test_f12_extreme_counters_rejected);
  RUN_TEST(test_f12_corrupt_counters_conservative);
  RUN_TEST(test_f12_auto_lift_bounded);
  RUN_TEST(test_f12_shutdown_snapshot_merge);
  RUN_TEST(test_f9_daily_no_verdict_not_recorded);
  RUN_TEST(test_f9_daily_short_fault_before_timestamp);
  RUN_TEST(test_f9_recheck_no_window_bounded);
  RUN_TEST(test_f9_recheck_ambiguous_bounded);
  RUN_TEST(test_f9_recheck_feed_ends_not_stuck_on);
  RUN_TEST(test_f9_fan_interruption_bound);
  return UNITY_END();
}
