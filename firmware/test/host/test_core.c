/*
 * Supervisor sequences on the simulated board (sim.c). These cover the
 * control-spec v13.8.1 behaviours listed in issue #5. The sim is a model:
 * passing here says the firmware does what the spec says given the
 * modelled readings, not that a board or relay behaves so.
 */
#include <string.h>

#include "sim.h"
#include "unity.h"

static sim_t S;
#define C (&S.core)
#define MIN_MS (60 * 1000)

void setUp(void) {}
void tearDown(void) {
  /* Every sequence: the hardware invariants held throughout. */
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_both_high, "REQ_W1 and REQ_Y1 both high");
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_m_without_resv, "REQ_M rose without a verified proof_resv");
}

static bool p_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED; }
static bool p_admitting(const sim_t *s) { return s->core.master == CC_M_ADMITTING; }
static bool p_proving(const sim_t *s) { return s->core.master == CC_M_PROVING; }
static bool p_y1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_Y1]; }
static bool p_w1_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_W1]; }
static bool p_g_high(const sim_t *s) { return s->hw.pin[CC_PIN_REQ_G]; }
static bool p_shutdown(const sim_t *s) { return s->core.power == CC_POWER_SHUTDOWN; }
static bool p_run_hold_low(const sim_t *s) { return !s->hw.pin[CC_PIN_RUN_HOLD]; }

static cc_ms_t last_rise(const sim_t *s, cc_pin_t p) {
  cc_ms_t t = CC_NEVER;
  for (unsigned i = 0; i < s->hw.ntrace && i < SIM_LOG_MAX; i++)
    if (s->hw.trace[i].pin == p && s->hw.trace[i].level) t = s->hw.trace[i].t;
  return t;
}

/* ---------------------------------------------------------------- */
/* Boot: R_BOOT -> R_ADMISSION (cause boot, remaining) -> probe -> proof -> closed */
static void test_boot_admission_then_closed(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_run_ms(&S, 30 * 1000);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_R_BOOT, C->ch[CC_Y1].reason);
  TEST_ASSERT_INT64_WITHIN(11000, 30000, C->ch[CC_Y1].remaining_ms);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]); /* nothing before BOOT_HOLD */

  TEST_ASSERT_TRUE(sim_run_until(&S, 60 * 1000, p_admitting));
  sim_run_ms(&S, 10 * 1000);
  TEST_ASSERT_EQUAL(CC_M_ADMITTING, C->master);
  TEST_ASSERT_EQUAL(CC_R_ADMISSION, C->ch[CC_Y1].reason);
  TEST_ASSERT_EQUAL(CC_ADM_BOOT, C->ch[CC_Y1].adm_cause);
  /* Y_MIN_OFF from boot: ~5 min - 70 s remain */
  TEST_ASSERT_INT64_WITHIN(11000, 5 * MIN_MS - 70000, C->ch[CC_Y1].remaining_ms);
  TEST_ASSERT_TRUE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);

  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(S.now >= 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  TEST_ASSERT_FALSE(sim_resv_present(&S)); /* erased on pass */
  TEST_ASSERT_TRUE(C->qm_closed_this_boot);

  /* G first, then Y1 */
  TEST_ASSERT_TRUE(sim_run_until(&S, 30 * 1000, p_y1_high));
  const cc_ms_t g_rise = last_rise(&S, CC_PIN_REQ_G);
  TEST_ASSERT_TRUE(g_rise != CC_NEVER);
  TEST_ASSERT_TRUE(S.now - g_rise >= CC_G_FIRST_MS);
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL(CC_CALL_CALLING, C->ch[CC_Y1].call);
}

/* Without Y1 there is no admission wait: closed right after BOOT_HOLD. */
static void test_boot_no_y1(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 18.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(S.now >= CC_BOOT_HOLD_MS && S.now < CC_BOOT_HOLD_MS + 5000);
  /* W1 min-off from boot (2 min) */
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_w1_high));
  TEST_ASSERT_TRUE(S.now >= CC_W_MIN_OFF_MS);
}

/* ---------------------------------------------------------------- */
/* Proof bound: one non-passing proof per epoch, then proof_hold. */
static void test_proof_abort_then_hold(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_proving));
  TEST_ASSERT_TRUE(sim_resv_present(&S));
  S.w.force_amb[CC_T_RHSW] = true; /* p1: Rh_sw ambiguous during the proof */
  sim_run_ms(&S, 500);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_FALSE(sim_resv_present(&S)); /* hold written, then resv erased */
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  /* readings stay bad: never a second pulse */
  sim_run_ms(&S, 30 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  /* the hold survives a reset */
  sim_reboot(&S, true);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}

/* Auto-lift: 10 min qualified + two clean probes 1 min apart; once per 24 h of op_time. */
static void test_proof_hold_auto_lift_once(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_proving));
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  const cc_ms_t t_abort = S.now;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_FALSE(sim_run_until(&S, 10 * MIN_MS - 1000, p_closed));
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(S.now - t_abort >= 11 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT(2, S.hw.m_rises);
  /* a second failure inside 24 h: installer only */
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_proving));
  S.w.force_amb[CC_T_RHSW] = true;
  sim_run_ms(&S, 300);
  S.w.force_amb[CC_T_RHSW] = false;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.ph_installer_only);
  sim_run_ms(&S, 60 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(3, S.hw.m_rises);
  /* installer clear lifts it */
  cc_core_installer_clear(C);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(4, S.hw.m_rises);
}

/* proof_resv found at boot (reset between REQ_M rising and the outcome) -> proof_hold interrupted. */
static void test_resv_at_boot(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  TEST_ASSERT_TRUE(sim_run_until(&S, 6 * MIN_MS, p_proving));
  TEST_ASSERT_TRUE(sim_resv_present(&S));
  sim_reboot(&S, false); /* WDO / panic mid-proof */
  const cc_ms_t boot = S.now;
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INTERRUPTED, C->gate.ph_cause);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  TEST_ASSERT_TRUE(C->last_proof_failed_epoch);
  TEST_ASSERT_EQUAL_INT64(boot, C->ch[CC_Y1].origin); /* §3.7: boot */
  sim_run_ms(&S, 9 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}

/* NVS write failure for proof_resv: no REQ_M edge at all (E8). */
static void test_resv_write_failure_blocks_close(void) {
  sim_init(&S, true, false, false, CC_PROFILE_DIRECT);
  sim_run_ms(&S, CC_BOOT_HOLD_MS - 1000);
  S.hw.fail_writes = 1000000;
  sim_run_ms(&S, 3 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  S.hw.fail_writes = 0;
}

/* ---------------------------------------------------------------- */
/* AC loss: Y1 dropped at once, W1/G ride through, ordered off at 1 s, RUN_HOLD, release. */
static void test_ac_loss_sequence(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  const unsigned tr0 = S.hw.ntrace;
  S.w.ac_fail = true;
  const cc_ms_t t_loss = S.now;
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_R_MIN_OFF, C->ch[CC_Y1].reason);
  TEST_ASSERT_EQUAL(CC_MO_POWER_DIP, C->ch[CC_Y1].mo_cause);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]); /* ride-through */
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_BL_PWM]);
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_shutdown));
  TEST_ASSERT_INT64_WITHIN(150, t_loss + CC_T_C_LOST_MS, S.now);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_RUN_HOLD]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  /* order in the trace: RUN_HOLD high, W1, G low, then M low */
  int i_rh = -1, i_w = -1, i_g = -1, i_m = -1;
  for (unsigned i = tr0; i < S.hw.ntrace; i++) {
    if (S.hw.trace[i].pin == CC_PIN_RUN_HOLD && S.hw.trace[i].level && i_rh < 0) i_rh = (int)i;
    if (i_rh >= 0 && S.hw.trace[i].pin == CC_PIN_REQ_W1 && !S.hw.trace[i].level && i_w < 0) i_w = (int)i;
    if (i_rh >= 0 && S.hw.trace[i].pin == CC_PIN_REQ_G && !S.hw.trace[i].level && i_g < 0) i_g = (int)i;
    if (i_rh >= 0 && S.hw.trace[i].pin == CC_PIN_REQ_M && !S.hw.trace[i].level && i_m < 0) i_m = (int)i;
  }
  /* W1 was not driven in cooling, so it has no edge here; when present it falls between RUN_HOLD and G */
  TEST_ASSERT_TRUE(i_rh >= 0 && i_g > i_rh && i_m > i_g);
  TEST_ASSERT_TRUE(i_w < 0 || (i_w > i_rh && i_w < i_g));
  /* the last-gasp sequence releases RUN_HOLD */
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_run_hold_low));
  TEST_ASSERT_EQUAL(CC_LG_STEP_DONE, C->lg.step);
}

/* Regression (G dropped with Y1 at the loss): a heat call and a fan-on G both
 * ride through `lost` unchanged, across several full ticks, and the dip
 * returns with them still on. */
static void test_ac_loss_heat_rides_through(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 17.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_ON);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_w1_high));
  sim_run_ms(&S, 15000);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  const unsigned tr0 = S.hw.ntrace;
  S.w.ac_fail = true;
  sim_set_temp(&S, 25.0f); /* demand changes during the loss: still no change */
  sim_run_ms(&S, 900);
  TEST_ASSERT_EQUAL(CC_POWER_LOST, C->power);
  for (unsigned i = tr0; i < S.hw.ntrace; i++) TEST_ASSERT_TRUE_MESSAGE(S.hw.trace[i].pin != CC_PIN_REQ_W1 && S.hw.trace[i].pin != CC_PIN_REQ_G && S.hw.trace[i].pin != CC_PIN_REQ_M, "W1/G/M changed during lost");
  S.w.ac_fail = false;
  sim_run_ms(&S, 1200);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_G]);
  /* now a loss past T_C_LOST with W1 and G on: RUN_HOLD, W1, G, then M */
  sim_set_temp(&S, 17.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_w1_high));
  const unsigned tr1 = S.hw.ntrace;
  S.w.ac_fail = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_shutdown));
  int i_rh = -1, i_w = -1, i_g = -1, i_m = -1;
  for (unsigned i = tr1; i < S.hw.ntrace; i++) {
    const bool lo = !S.hw.trace[i].level;
    if (S.hw.trace[i].pin == CC_PIN_RUN_HOLD && !lo && i_rh < 0) i_rh = (int)i;
    if (S.hw.trace[i].pin == CC_PIN_REQ_W1 && lo && i_w < 0) i_w = (int)i;
    if (S.hw.trace[i].pin == CC_PIN_REQ_G && lo && i_g < 0) i_g = (int)i;
    if (S.hw.trace[i].pin == CC_PIN_REQ_M && lo && i_m < 0) i_m = (int)i;
  }
  TEST_ASSERT_TRUE(i_rh >= 0 && i_w > i_rh && i_g > i_w && i_m > i_g);
}

/* Dip (< 1 s): compressor min-off counts from the AC return, never from the loss. */
static void test_dip_minoff_from_ac_return(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 3 * MIN_MS); /* well past any min-run */
  S.w.ac_fail = true;
  sim_run_ms(&S, 500);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  S.w.ac_fail = false;
  const cc_ms_t t_return = S.now;
  const unsigned clr_before = S.hw.pulses[CC_PIN_CLR_GAP];
  sim_run_ms(&S, 1500);
  TEST_ASSERT_EQUAL(CC_POWER_OK, C->power);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin >= t_return);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  /* never from the loss: the loss was 500 ms earlier, so a loss-based origin would allow this 0.5 s sooner */
  TEST_ASSERT_TRUE(S.now - t_return >= CC_Y_MIN_OFF_MS);
  TEST_ASSERT_TRUE(S.hw.pulses[CC_PIN_CLR_GAP] > clr_before);
}

/* CLR_GAP never pulsed while Y1 min-off (from the AC return) is running. */
static void test_clr_gap_timing(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ac_fail = true;
  sim_run_ms(&S, 300);
  S.w.ac_fail = false;
  const cc_ms_t t_return = S.now;
  const unsigned n0 = S.hw.pulses[CC_PIN_CLR_GAP];
  sim_run_ms(&S, CC_Y_MIN_OFF_MS - 2000);
  TEST_ASSERT_EQUAL_UINT(n0, S.hw.pulses[CC_PIN_CLR_GAP]);
  TEST_ASSERT_TRUE(S.hw.gap);
  sim_run_ms(&S, 10000);
  TEST_ASSERT_TRUE(S.hw.pulses[CC_PIN_CLR_GAP] > n0);
  TEST_ASSERT_FALSE(S.hw.gap);
  (void)t_return;
}

/* A dip ends an epoch: the proof budget is renewed at AC return. */
static void test_dip_renews_epoch(void) {
  sim_init(&S, true, false, false, CC_PROFILE_DIRECT);
  const uint32_t e0 = C->epoch;
  sim_run_ms(&S, 5000);
  S.w.ac_fail = true;
  sim_run_ms(&S, 300);
  S.w.ac_fail = false;
  sim_run_ms(&S, 1500);
  TEST_ASSERT_EQUAL_UINT32(e0 + 1, C->epoch);
  TEST_ASSERT_FALSE(C->last_proof_failed_epoch);
}

/* ---------------------------------------------------------------- */
/* Known-fault masks. K = {G} stuck_on (FULL): masked probe (r10) and the close proceeds. */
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

static void test_mask_k_g_closes(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_G] = CC_CLS_FULL;
  cc_gate_rec_t g = gate_k(CC_G, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(cc_core_k_has(C, CC_G));
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_PROBE_RAW, CC_RHO_O | (CC_RHO_O << 8)));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
}

/* K = {G} HALF_POS: blocking polarity may read H; mask is + only. */
static void test_mask_k_g_half(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_G] = CC_CLS_HALF_POS;
  cc_gate_rec_t g = gate_k(CC_G, CC_CLS_HALF_POS);
  write_gate(&g);
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_closed));
}

/* The mask changed (the known short no longer pulls Rh_sw to C): r4, no close, installer only. */
static void test_mask_changed(void) {
  sim_init(&S, true, false, true, CC_PROFILE_DIRECT);
  cc_gate_rec_t g = gate_k(CC_G, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true); /* no short in the world: Rh_sw reads P,P */
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_MASK_CHANGED, C->gate.k[CC_G].cause);
}

/* K contains Y1: the master never closes (row 3), whatever the demand. */
static void test_mask_k_y1_never_closes(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_Y1] = CC_CLS_FULL;
  cc_gate_rec_t g = gate_k(CC_Y1, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_ON);
  sim_run_ms(&S, 30 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_R_FAULT, C->ch[CC_W1].reason);
}

/* K contains W1: heat_on_master only, and only with heat wanted. */
static void test_mask_k_w1_heat_on_master(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_W1] = CC_CLS_FULL;
  cc_gate_rec_t g = gate_k(CC_W1, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true);
  sim_set_temp(&S, 22.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises); /* no heat wanted: stays open */
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  bool hom = false;
  for (int i = 0; i < 3000 && !hom; i++) {
    sim_step(&S);
    hom = C->master == CC_M_CLOSED_HOM;
  }
  TEST_ASSERT_TRUE(hom);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  /* heat satisfied: master opens again once W1 has ended */
  sim_set_temp(&S, 25.0f);
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
}

/* ---------------------------------------------------------------- */
/* Restart matrix (§3.7). */
static void test_restart_any_reset_is_boot(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 10 * MIN_MS);
  sim_reboot(&S, false);
  const cc_ms_t boot = S.now;
  TEST_ASSERT_EQUAL_INT64(boot, C->ch[CC_Y1].origin);
  TEST_ASSERT_EQUAL(CC_MO_BOOT, C->ch[CC_Y1].mo_cause);
  TEST_ASSERT_EQUAL(CC_CALL_NOT_CALLING, C->ch[CC_Y1].call); /* never resumed */
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_y1_high));
  TEST_ASSERT_TRUE(S.now - boot >= CC_Y_MIN_OFF_MS);
}

static void test_restart_commanded_drop(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 6 * MIN_MS);
  sim_set_temp(&S, 22.0f);
  bool dropped = false;
  cc_ms_t t_drop = 0;
  for (int i = 0; i < 200 && !dropped; i++) {
    sim_step(&S);
    if (!S.hw.pin[CC_PIN_REQ_Y1]) {
      dropped = true;
      t_drop = S.now;
    }
  }
  TEST_ASSERT_TRUE(dropped);
  sim_run_ms(&S, 1000);
  /* first qualified not_energised after the drop: blank + window, not the command time */
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin > t_drop);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin <= t_drop + 300);
}

/* Y1 untrustworthy (ambiguous) -> origin when trust returns with Y1 not_energised. */
static void test_restart_untrustworthy(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 10 * MIN_MS);
  S.w.force_amb[CC_Y1] = true;
  sim_run_ms(&S, 1000);
  S.w.force_amb[CC_Y1] = false;
  const cc_ms_t t_back = S.now;
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin >= t_back - 200);
}

/* ---------------------------------------------------------------- */
/* Frost floor 5 °C: W1 called in mode Off below FROST_SP - 0.5. */
static void test_frost_call_in_off(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_mode(&S, CC_MODE_OFF, CC_FAN_AUTO);
  sim_set_temp(&S, 4.6f);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  sim_set_temp(&S, 4.5f);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_w1_high));
  TEST_ASSERT_TRUE(C->frost_call);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  /* stays on until >= 5.5 °C and W_MIN_RUN met */
  sim_set_temp(&S, 5.6f);
  sim_run_ms(&S, 30 * 1000);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
  sim_run_ms(&S, CC_W_MIN_RUN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
}

/* Frost cannot act with no valid source (A1): no call. */
static void test_frost_no_source(void) {
  sim_init(&S, true, false, false, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 2.0f);
  S.t_frost_valid = S.t_ctrl_valid = false;
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_EQUAL(CC_FROST_NO_SOURCE, C->frost.state);
}

/* ---------------------------------------------------------------- */
/* W1 and Y1 both wanted (changeover): never both, changeover respected. */
static void test_changeover(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 18.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_w1_high));
  sim_run_ms(&S, 5 * MIN_MS);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  const cc_ms_t t0 = S.now;
  TEST_ASSERT_TRUE(sim_run_until(&S, 20 * MIN_MS, p_y1_high));
  TEST_ASSERT_TRUE(S.now - t0 >= CC_CHANGEOVER_DIRECT_MS);
}

/* Stuck-on W1 (Q_W1 shorted) while idle: check opens the master, stuck_on persisted, K gains W1. */
static void test_stuck_on_detected(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.short_cls[CC_W1] = CC_CLS_FULL;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_TRUE(cc_core_k_has(C, CC_W1));
  TEST_ASSERT_EQUAL(CC_CK_STUCK_ON, C->gate.k[CC_W1].kind);
  TEST_ASSERT_NOT_EQUAL(CC_M_CLOSED, C->master);
  cc_gate_rec_t g;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof(g), NULL));
  TEST_ASSERT_EQUAL_UINT8(1, g.k[CC_W1].in_k);
}

/* Outside feed on W1 (low-limit) with a clean master: external, never stuck_on. */
static void test_external_w1(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ext[CC_W1] = true;
  sim_run_ms(&S, 3000);
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_W1));
  TEST_ASSERT_TRUE(C->ch[CC_W1].external);
  TEST_ASSERT_EQUAL(CC_SRC_EXTERNAL, C->ch[CC_W1].src);
}

/* ---------------------------------------------------------------- */
/* heat_on_master veto re-check while the close runs (§2.3.2; lead). */
static bool p_hom_admitting(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_ADMITTING;
}
static bool p_hom_probing(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_PROBING;
}
static bool p_hom_proving(const sim_t *s) {
  return s->core.ctype == CC_CT_HEAT_ON_MASTER && s->core.master == CC_M_PROVING;
}
static bool p_hom_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED_HOM; }

static void hom_setup(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.short_cls[CC_W1] = CC_CLS_FULL;
  cc_gate_rec_t g = gate_k(CC_W1, CC_CLS_FULL);
  write_gate(&g);
  sim_reboot(&S, true);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
}

/* Heat no longer wanted while admitting: the close ends; no REQ_M pulse. */
static void test_hom_veto_admitting_not_wanted(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_hom_admitting));
  sim_set_temp(&S, 25.0f);
  sim_run_ms(&S, 30 * 1000);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_CL_IDLE, C->cl);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_HOM_VETO, CC_M_ADMITTING));
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
}

/* Commissioning entered while probing: the close ends at this classification. */
static void test_hom_veto_probing_commissioning(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_probing));
  S.user.control = CC_CONTROL_COMMISSIONING;
  cc_core_set_user(C, &S.user);
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_HOM_VETO, CC_M_PROBING));
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
}

/* T_ctrl invalid (no frost demand) while proving: REQ_M low at once, a
 * non-passing proof -> proof_hold (Q-FW-26), never CLOSED_HOM. */
static void test_hom_veto_proving_tctrl_invalid(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_proving));
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_M]);
  S.t_ctrl_valid = false;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL_UINT8(1, C->gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(CC_CAUSE_INCOMPLETE, C->gate.ph_cause);
  TEST_ASSERT_FALSE(sim_resv_present(&S));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_HOM_VETO, CC_M_PROVING));
  sim_run_ms(&S, 5 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
}

/* No veto: the same setup still reaches CLOSED_HOM (control for the three above). */
static void test_hom_no_veto_closes(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_closed));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_HOM_VETO, CC_M_PROVING));
}

/* ---------------------------------------------------------------- */
/* t1 with only G ambiguous: G excluded from this close (FAULTED, alarm), the
 * close goes on and W1 heat works; G is never driven. */
static void test_g_ambiguous_excluded_at_t1(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.force_amb[CC_G] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.m_rises);
  TEST_ASSERT_TRUE(C->ch[CC_G].f_sense_ambig);
  TEST_ASSERT_TRUE(C->ch[CC_G].faulted);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 60));
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_G));
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_ON);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_w1_high));
  sim_run_ms(&S, MIN_MS);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, last_rise(&S, CC_PIN_REQ_G));
}

/* The exclusion is for G only: W1 ambiguous at t1 is still no close. */
static void test_w1_ambiguous_t1_no_close(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.force_amb[CC_W1] = true;
  sim_run_ms(&S, 10 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.m_rises);
  TEST_ASSERT_TRUE(cc_core_k_has(C, CC_W1));
}

/* ---------------------------------------------------------------- */
/* Daily master test (§2.3.2 row 7, §5.1). */
static bool p_check(const sim_t *s) { return s->core.master == CC_M_CHECK; }
static bool p_not_check(const sim_t *s) { return s->core.master != CC_M_CHECK; }

static void test_daily_master_test(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  TEST_ASSERT_TRUE(p_closed(&S));
  TEST_ASSERT_FALSE(sim_run_until(&S, MIN_MS, p_check)); /* not before 24 h */
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS + 1000; /* due in 1 s */
  S.hw.nlog = 0;
  const unsigned rises = S.hw.m_rises;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  const cc_ms_t t_open = S.now;
  const int64_t op_open = cc_core_op_time(C);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_TRUE(S.now - t_open <= CC_DAILY_TEST_MS);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_DAILY_TEST, CC_S1_R9));
  TEST_ASSERT_EQUAL_UINT8(0, C->gate.master_short);
  TEST_ASSERT_TRUE(C->daily_last_op >= op_open);
  /* recheck close: full probe and proof, one pulse */
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(rises + 1, S.hw.m_rises);
  /* not again for 24 h */
  TEST_ASSERT_FALSE(sim_run_until(&S, 30 * MIN_MS, p_check));
}

/* Master shorted: TS_RHSW stays powered with REQ_M low -> F_MASTER_SHORT (E7
 * stuck_closed, degraded); the master re-closes, outputs still work. */
static void test_daily_master_test_finds_short(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.master_short = true;
  sim_run_ms(&S, MIN_MS);
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_NOT_EQUAL(0, C->gate.master_short);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 71));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_DAILY_TEST, CC_S1_R6));
  /* sense still qualifies with REQ_M low (the short's class is expected), so
   * the Y1 origin holds and the recheck close completes */
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  TEST_ASSERT_TRUE(sim_run_until(&S, 5 * MIN_MS, p_w1_high));
}

/* Never during a call: the test waits for a no-call moment. */
static void test_daily_master_test_waits_for_no_call(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 15.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, 3 * MIN_MS, p_w1_high));
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  TEST_ASSERT_FALSE(sim_run_until(&S, 5 * MIN_MS, p_check));
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_W1]);
  sim_set_temp(&S, 25.0f);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_check));
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_W1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
}

/* ---------------------------------------------------------------- */
/* T_RECHECK of `external` (§2.3.1): every 10 min at a no-W1/Y1-call moment;
 * a G call is interrupted only after 60 min (Q-FW-28). */
static bool p_w1_external(const sim_t *s) { return s->core.ch[CC_W1].external; }

static void test_recheck_external(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ext[CC_W1] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_w1_external));
  const cc_ms_t t_ext = S.now;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
  S.hw.nlog = 0;
  TEST_ASSERT_FALSE(sim_run_until(&S, 9 * MIN_MS, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_check));
  TEST_ASSERT_TRUE(S.now - t_ext >= CC_T_RECHECK_MS);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_RECHECK, 1 << CC_W1));
  /* still fed: external again, master re-closes */
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(C->ch[CC_W1].external);
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_W1));
  /* feed removed: not_energised with the master closed ends it; no more rechecks */
  S.w.ext[CC_W1] = false;
  sim_run_ms(&S, 2000);
  TEST_ASSERT_FALSE(C->ch[CC_W1].external);
  S.hw.nlog = 0;
  TEST_ASSERT_FALSE(sim_run_until(&S, 30 * MIN_MS, p_check));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_RECHECK, 1 << CC_W1));
}

static void test_recheck_g_call_waits_60_min(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_mode(&S, CC_MODE_FAN, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  S.w.ext[CC_W1] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_w1_external));
  const cc_ms_t t_ext = S.now;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
  S.hw.nlog = 0;
  TEST_ASSERT_FALSE(sim_run_until(&S, 30 * MIN_MS, p_check)); /* fan running: no recheck at 10 min */
  TEST_ASSERT_TRUE(sim_run_until(&S, 35 * MIN_MS, p_check));
  TEST_ASSERT_TRUE(S.now - t_ext >= CC_T_RECHECK_G_MS);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  /* interrupted <= T_CHECK, then the fan comes back after the recheck close */
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_g_high));
}

/* ---------------------------------------------------------------- */
/* Configuration change (Q-FW-29): a protective stop (every call off at once,
 * min-run ignored), then normal re-admission through the close procedure
 * with R_ADMISSION cause check. No restart. A board/wiring/profile change
 * also returns control to commissioning. */
static void test_config_change_protective_stop(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 10 * 1000); /* well inside Y_MIN_RUN */
  cc_cfg_t same = S.cfg;
  TEST_ASSERT_FALSE(cc_core_set_cfg(C, &same)); /* no change, no stop */
  sim_step(&S);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
  const unsigned rises = S.hw.m_rises;
  S.cfg.board_rev = 2;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  const cc_ms_t t_stop = S.now;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_G]);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  TEST_ASSERT_EQUAL(CC_M_ADMITTING, C->master); /* re-admission starts at once */
  TEST_ASSERT_EQUAL(CC_MOPEN_CONFIG, C->open_reason);
  TEST_ASSERT_EQUAL(CC_CT_RECHECK, C->ctype);
  TEST_ASSERT_EQUAL(CC_CONTROL_COMMISSIONING, C->user.control);
  TEST_ASSERT_FALSE(C->cfg_reclose_pending);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_CHANGE, 8));
  /* the close procedure completes (full probe and proof, one pulse) with no
   * reboot; calls wait for commissioning to finish */
  TEST_ASSERT_TRUE(sim_run_until(&S, 6 * MIN_MS, p_closed));
  TEST_ASSERT_EQUAL_UINT(rises + 1, S.hw.m_rises);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]); /* no call while commissioning */
  S.user.control = CC_CONTROL_NORMAL;
  cc_core_set_user(C, &S.user);
  TEST_ASSERT_TRUE(sim_run_until(&S, 6 * MIN_MS, p_y1_high));
  TEST_ASSERT_TRUE(last_rise(&S, CC_PIN_REQ_Y1) - t_stop >= CC_Y_MIN_OFF_MS); /* min-off from the stop */
}

static void test_config_change_opens_hom(void) {
  hom_setup();
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_closed));
  sim_run_ms(&S, 1000);
  /* heat through the known W1 short (W1 is in K: REQ_W1 is never driven) */
  TEST_ASSERT_EQUAL(CC_TS_FULL, C->ch[CC_W1].raw);
  cc_cfg_t nc = S.cfg;
  nc.configured[CC_G] = false;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &nc));
  sim_step(&S);
  TEST_ASSERT_EQUAL(CC_M_OPEN, C->master);
  TEST_ASSERT_EQUAL(CC_MOPEN_CONFIG, C->open_reason);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_M]);
  sim_run_ms(&S, 300);
  TEST_ASSERT_NOT_EQUAL(CC_TS_FULL, C->ch[CC_W1].raw);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_CHANGE, 2));
  /* commissioning vetoes heat_on_master: no re-close while it lasts */
  const unsigned rises = S.hw.m_rises;
  sim_run_ms(&S, 15 * MIN_MS);
  TEST_ASSERT_EQUAL_UINT(rises, S.hw.m_rises);
  /* back to normal: heat_on_master re-admits through the close procedure */
  S.user.control = CC_CONTROL_NORMAL;
  cc_core_set_user(C, &S.user);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_hom_closed));
  TEST_ASSERT_EQUAL_UINT(rises + 1, S.hw.m_rises);
}

/* A protection-timer change (Q-FW-29): stop + re-admission (cause check) with
 * normal control kept; the new timer applies, and Y_MIN_OFF is never
 * shortened below the spec value. */
static void test_config_timer_change_stops_and_readmits(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  sim_run_ms(&S, 10 * 1000);
  S.hw.nlog = 0;
  S.cfg.y_min_off_ms = 7 * MIN_MS;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  const cc_ms_t t_stop = S.now;
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]); /* min-run ignored */
  TEST_ASSERT_EQUAL(CC_M_ADMITTING, C->master);
  TEST_ASSERT_EQUAL(CC_MOPEN_CONFIG, C->open_reason);
  TEST_ASSERT_EQUAL(CC_CONTROL_NORMAL, C->user.control); /* not a commissioning change */
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_CHANGE, 16));
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL(CC_R_ADMISSION, C->ch[CC_Y1].reason);
  TEST_ASSERT_EQUAL(CC_ADM_CHECK, C->ch[CC_Y1].adm_cause);
  TEST_ASSERT_TRUE(sim_run_until(&S, 8 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2 * MIN_MS, p_y1_high));
  TEST_ASSERT_TRUE(last_rise(&S, CC_PIN_REQ_Y1) - t_stop >= 7 * MIN_MS); /* the new min-off */
  /* a shorter Y_MIN_OFF is floored at the spec value */
  S.cfg.y_min_off_ms = 1000;
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  TEST_ASSERT_EQUAL_UINT32(CC_Y_MIN_OFF_MS, C->cfg.y_min_off_ms);
  S.cfg.t_interlock_ms = 10;
  cc_core_set_cfg(C, &S.cfg);
  TEST_ASSERT_EQUAL_UINT32(CC_T_INTERLOCK_MS, C->cfg.t_interlock_ms);
}

/* UI/display preferences (fan overrun, A13 limit, dew point) apply without a
 * stop; the frost floor is a stopping change (Q-FW-29). */
static void test_config_prefs_no_stop_frost_stops(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_set_temp(&S, 27.0f);
  sim_set_mode(&S, CC_MODE_COOL, CC_FAN_AUTO);
  sim_boot_to_closed(&S);
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_y1_high));
  S.hw.nlog = 0;
  S.cfg.fan_overrun_s = 90;
  S.cfg.a13_limit = (cc_c10_t)(S.cfg.a13_limit + 10);
  S.cfg.dp_enabled = !S.cfg.dp_enabled;
  TEST_ASSERT_FALSE(cc_core_set_cfg(C, &S.cfg));
  sim_run_ms(&S, 2000);
  TEST_ASSERT_TRUE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master);
  for (unsigned i = 0; i < S.hw.nlog; i++) TEST_ASSERT_NOT_EQUAL(CC_LOG_CONFIG_CHANGE, S.hw.log[i].ev);
  S.cfg.frost_sp = (cc_c10_t)(S.cfg.frost_sp + 10);
  TEST_ASSERT_TRUE(cc_core_set_cfg(C, &S.cfg));
  sim_step(&S);
  TEST_ASSERT_FALSE(S.hw.pin[CC_PIN_REQ_Y1]);
  TEST_ASSERT_EQUAL(CC_M_ADMITTING, C->master);
  TEST_ASSERT_EQUAL(CC_MOPEN_CONFIG, C->open_reason);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_CONFIG_CHANGE, 64));
}

/* ---------------------------------------------------------------- */
/* Q-FW-31 (lead): with F_MASTER_SHORT known, an unrequested powered G is
 * attributed with the master-closed interpretation: stuck_on, never backfeed. */
static void test_master_short_never_backfeed(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  S.w.master_short = true;
  sim_run_ms(&S, MIN_MS);
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_NOT_EQUAL(0, C->gate.master_short);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  /* G's output switch shorts: G powered, not requested */
  S.w.short_cls[CC_G] = CC_CLS_FULL;
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 5000, p_not_check));
  TEST_ASSERT_TRUE(cc_core_k_has(C, CC_G));
  TEST_ASSERT_EQUAL(CC_CK_STUCK_ON, C->gate.k[CC_G].kind);
  TEST_ASSERT_NOT_EQUAL(CC_CAUSE_BACKFEED, C->gate.k[CC_G].cause);
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_W1));
  TEST_ASSERT_FALSE(cc_core_k_has(C, CC_Y1));
}

/* ---------------------------------------------------------------- */
/* Q-FW-27 (lead): an excluded G's fault clears at the first T_RECHECK that
 * reads G qualified and consistent with its commanded state; logged. */
static bool p_g_ok(const sim_t *s) { return !s->core.ch[CC_G].faulted; }

static void test_g_exclusion_clears_at_recheck(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.force_amb[CC_G] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(C->g_excl_fault);
  TEST_ASSERT_TRUE(C->ch[CC_G].faulted);
  const cc_ms_t t_excl = C->recheck_last;
  S.w.force_amb[CC_G] = false; /* the ambiguity goes away */
  TEST_ASSERT_FALSE(sim_run_until(&S, 5 * MIN_MS, p_g_ok)); /* not before T_RECHECK */
  TEST_ASSERT_TRUE(sim_run_until(&S, 7 * MIN_MS, p_g_ok));
  TEST_ASSERT_TRUE(S.now - t_excl >= CC_T_RECHECK_MS);
  TEST_ASSERT_FALSE(C->ch[CC_G].f_sense_ambig);
  TEST_ASSERT_FALSE(C->g_excl_fault);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_G_EXCL_CLEARED, CC_TS_OFF));
  TEST_ASSERT_EQUAL(CC_M_CLOSED, C->master); /* no master action needed */
  /* G works again */
  sim_set_temp(&S, 25.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_ON); /* fan only */
  TEST_ASSERT_TRUE(sim_run_until(&S, MIN_MS, p_g_high));
}

static void test_g_exclusion_stays_while_ambiguous(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.force_amb[CC_G] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  sim_set_temp(&S, 25.0f);
  sim_set_mode(&S, CC_MODE_HEAT, CC_FAN_ON); /* a fan request throughout */
  S.hw.nlog = 0;
  sim_run_ms(&S, 35 * MIN_MS); /* three rechecks */
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_RECHECK, 0));
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_G_EXCL_CLEARED, CC_TS_AMBIGUOUS));
  TEST_ASSERT_TRUE(C->ch[CC_G].faulted);
  TEST_ASSERT_TRUE(C->g_excl_fault);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, last_rise(&S, CC_PIN_REQ_G));
}

/* Qualified but not consistent with the commanded state (G powered, not
 * driven): the exclusion fault is not cleared. */
static void test_g_exclusion_not_cleared_when_inconsistent(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  S.w.force_amb[CC_G] = true;
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(C->g_excl_fault);
  S.w.force_amb[CC_G] = false;
  S.w.short_cls[CC_G] = CC_CLS_FULL; /* G now reads powered, REQ_G low */
  S.hw.nlog = 0;
  sim_run_ms(&S, 25 * MIN_MS);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_RECHECK, 0));
  TEST_ASSERT_EQUAL(CC_TS_FULL, C->ch[CC_G].raw);
  TEST_ASSERT_FALSE(C->ch[CC_G].drv);
  for (unsigned i = 0; i < S.hw.nlog; i++) TEST_ASSERT_NOT_EQUAL(CC_LOG_G_EXCL_CLEARED, S.hw.log[i].ev);
  TEST_ASSERT_TRUE(C->g_excl_fault);
  TEST_ASSERT_TRUE(C->ch[CC_G].faulted);
}

/* ---------------------------------------------------------------- */
/* Q-FW-30 (lead): the daily-test time is persisted against op_time; a boot
 * is not a daily test. op_time is checkpointed at least every 10 min. */
static cc_counters_rec_t read_counters(void) {
  cc_counters_rec_t cr;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cr, sizeof(cr), NULL));
  return cr;
}

static void test_daily_test_persisted_boot_not_a_test(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, 25 * MIN_MS);
  TEST_ASSERT_TRUE(read_counters().op_time >= 20 * MIN_MS); /* checkpointed */
  C->daily_last_op = cc_core_op_time(C) - CC_OP_DAY_MS + 1000;
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  const int64_t d = C->daily_last_op;
  TEST_ASSERT_EQUAL_INT64(d, read_counters().daily_last_op); /* written at the test */
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  /* reboot: the persisted time is kept; op_time continues from the checkpoint */
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_INT64(d, C->daily_last_op);
  TEST_ASSERT_TRUE(cc_core_op_time(C) >= d);
  S.hw.nlog = 0;
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_FALSE(sim_run_until(&S, 60 * MIN_MS, p_check)); /* not due: no test after the boot */
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_DAILY_TEST, CC_S1_R9));
  /* 24 h of op_time after the last test it runs */
  C->op_base += CC_OP_DAY_MS - (cc_core_op_time(C) - d) - 2000;
  TEST_ASSERT_FALSE(sim_run_until(&S, 1500, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
}

/* A boot right before the 24 h point does not reset the period. */
static void test_daily_test_due_soon_after_boot(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_run_ms(&S, 1000);
  cc_counters_rec_t cr = {.op_time = 30 * MIN_MS, .daily_last_op = 30 * MIN_MS - CC_OP_DAY_MS + 8 * MIN_MS};
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cr, sizeof(cr)));
  sim_reboot(&S, true);
  TEST_ASSERT_EQUAL_INT64(30 * MIN_MS, cc_core_op_time(C));
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  S.hw.nlog = 0;
  TEST_ASSERT_TRUE(sim_run_until(&S, 4 * MIN_MS, p_check));
  TEST_ASSERT_TRUE(sim_run_until(&S, 3000, p_not_check));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_DAILY_TEST, CC_S1_R9));
  /* unreadable record: op_time restarts, the daily test is due at once */
  for (int k = 0; k < 2; k++)
    if (S.hw.slot_len[CC_KEY_COUNTERS * 2 + k] > 0) S.hw.slot[CC_KEY_COUNTERS * 2 + k][5] ^= 0x5a;
  S.hw.nlog = 0;
  sim_reboot(&S, true);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_OP_PERSIST_FAIL, CC_KEY_COUNTERS));
  TEST_ASSERT_EQUAL_INT64(-(int64_t)CC_OP_DAY_MS, C->daily_last_op);
  TEST_ASSERT_TRUE(sim_run_until(&S, 10 * MIN_MS, p_closed));
  TEST_ASSERT_TRUE(sim_run_until(&S, 2000, p_check));
}

/* ---------------------------------------------------------------- */
/* Q-FW-16 (lead): a blanking gap between two not_energised readings is
 * bridged (the origin holds); an unqualified reading inside the blank that is
 * not the blank itself (status read failure) moves the origin. */
static void test_origin_bridges_blank_only(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  sim_boot_to_closed(&S);
  sim_run_ms(&S, MIN_MS);
  const cc_ms_t o = C->ch[CC_Y1].origin;
  TEST_ASSERT_TRUE(S.now - o >= MIN_MS);
  /* (a) a blanking window on Y1 alone (a command edge) is bridged */
  C->last_cmd[CC_Y1] = S.now;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_EQUAL_INT64(o, C->ch[CC_Y1].origin);
  /* (b) the same blank with the status read failing inside it: not bridged */
  C->last_cmd[CC_Y1] = S.now;
  S.w.status_fail = true;
  sim_step(&S);
  S.w.status_fail = false;
  const cc_ms_t t_fail = S.now;
  sim_run_ms(&S, 1000);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin >= t_fail - 200);
  TEST_ASSERT_TRUE(C->ch[CC_Y1].origin > o);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_boot_admission_then_closed);
  RUN_TEST(test_boot_no_y1);
  RUN_TEST(test_proof_abort_then_hold);
  RUN_TEST(test_proof_hold_auto_lift_once);
  RUN_TEST(test_resv_at_boot);
  RUN_TEST(test_resv_write_failure_blocks_close);
  RUN_TEST(test_ac_loss_sequence);
  RUN_TEST(test_ac_loss_heat_rides_through);
  RUN_TEST(test_dip_minoff_from_ac_return);
  RUN_TEST(test_clr_gap_timing);
  RUN_TEST(test_dip_renews_epoch);
  RUN_TEST(test_mask_k_g_closes);
  RUN_TEST(test_mask_k_g_half);
  RUN_TEST(test_mask_changed);
  RUN_TEST(test_mask_k_y1_never_closes);
  RUN_TEST(test_mask_k_w1_heat_on_master);
  RUN_TEST(test_restart_any_reset_is_boot);
  RUN_TEST(test_restart_commanded_drop);
  RUN_TEST(test_restart_untrustworthy);
  RUN_TEST(test_frost_call_in_off);
  RUN_TEST(test_frost_no_source);
  RUN_TEST(test_changeover);
  RUN_TEST(test_stuck_on_detected);
  RUN_TEST(test_external_w1);
  RUN_TEST(test_hom_veto_admitting_not_wanted);
  RUN_TEST(test_hom_veto_probing_commissioning);
  RUN_TEST(test_hom_veto_proving_tctrl_invalid);
  RUN_TEST(test_hom_no_veto_closes);
  RUN_TEST(test_g_ambiguous_excluded_at_t1);
  RUN_TEST(test_w1_ambiguous_t1_no_close);
  RUN_TEST(test_daily_master_test);
  RUN_TEST(test_daily_master_test_finds_short);
  RUN_TEST(test_daily_master_test_waits_for_no_call);
  RUN_TEST(test_recheck_external);
  RUN_TEST(test_recheck_g_call_waits_60_min);
  RUN_TEST(test_config_change_protective_stop);
  RUN_TEST(test_config_change_opens_hom);
  RUN_TEST(test_config_timer_change_stops_and_readmits);
  RUN_TEST(test_config_prefs_no_stop_frost_stops);
  RUN_TEST(test_master_short_never_backfeed);
  RUN_TEST(test_g_exclusion_clears_at_recheck);
  RUN_TEST(test_g_exclusion_stays_while_ambiguous);
  RUN_TEST(test_g_exclusion_not_cleared_when_inconsistent);
  RUN_TEST(test_daily_test_persisted_boot_not_a_test);
  RUN_TEST(test_daily_test_due_soon_after_boot);
  RUN_TEST(test_origin_bridges_blank_only);
  return UNITY_END();
}
