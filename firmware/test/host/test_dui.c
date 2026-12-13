/*
 * Degraded UI and radio rules, interface-contract §11b DU1, DU3, DU5, DU8,
 * DU9 and §11 FW-TX1 (v0.8l, hw/g2a-parts @ f62f5a9);
 * firmware/docs/control-spec.md §4. Pure host tests of cc_dui.
 */
#include <math.h>
#include <string.h>

#include "cc/cc_dui.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

#define MS 1000 /* us per ms */

/* ---------------- DU1 session ---------------- */
static void test_du1_session(void) {
  cc_dsess_t s = {0};
  TEST_ASSERT_FALSE(cc_dsess_step(&s, true, true, 1.07f));
  TEST_ASSERT_TRUE(cc_dsess_step(&s, true, true, 1.06f)); /* crossing while awake */
  TEST_ASSERT_TRUE(cc_dsess_step(&s, true, true, 1.50f)); /* one level per session */
  TEST_ASSERT_FALSE(cc_dsess_step(&s, false, true, 0.50f)); /* ends when the screen sleeps */
  TEST_ASSERT_FALSE(cc_dsess_step(&s, false, true, 0.50f));
  TEST_ASSERT_TRUE(cc_dsess_step(&s, true, true, 0.90f)); /* wake already below V_RES */
  TEST_ASSERT_FALSE(cc_dsess_step(&s, false, true, 0.90f));
  /* an invalid CH13 reading does not start one */
  TEST_ASSERT_FALSE(cc_dsess_step(&s, true, false, 0.50f));
  TEST_ASSERT_FALSE(cc_dsess_step(&s, true, true, NAN));
}

/* ---------------- DU5 wake ---------------- */
static cc_wake_t W;
/* polls every 10 ms from `ofs` after the enable; vbr(t) the VBR_OK level,
 * ok(t) the read result; evaluates at every poll and at the 110 ms timer */
typedef bool (*lvl_fn)(cc_ms_t);
static cc_ms_t bl_at, radio_at, ubr_at, ubr_clr_at;
static void wake_run(cc_ms_t ofs, cc_ms_t until, lvl_fn vbr, lvl_fn ok) {
  bl_at = radio_at = ubr_at = ubr_clr_at = CC_NEVER;
  for (cc_ms_t t = 0; t <= until; t++) {
    const bool is_poll = t >= ofs && (t - ofs) % 10 == 0;
    if (is_poll) cc_wake_poll(&W, t, ok ? ok(t) : true, vbr(t));
    if (is_poll || t == CC_WAKE_RADIO_MS) cc_wake_eval(&W, t);
    if (W.bl_en && bl_at == CC_NEVER) bl_at = t;
    if (W.radio && radio_at == CC_NEVER) radio_at = t;
    if (W.ui_br_not_ready && ubr_at == CC_NEVER) ubr_at = t;
    if (ubr_at != CC_NEVER && !W.ui_br_not_ready && ubr_clr_at == CC_NEVER) ubr_clr_at = t;
  }
}
static bool v_always(cc_ms_t t) { (void)t; return true; }
static bool v_never(cc_ms_t t) { (void)t; return false; }
static bool v_from120(cc_ms_t t) { return t >= 120; }
static bool v_from300(cc_ms_t t) { return t >= 300; }
static bool ok_not_100(cc_ms_t t) { return t != 100; }

/* store >= BUF_LOW: the 100 ms quiet window alone */
static void test_du5_store_ok_quiet_window(void) {
  cc_wake_begin(&W, 0, true, CC_BUF_LOW_V);
  wake_run(0, 300, v_never, NULL);
  TEST_ASSERT_EQUAL_INT64(100, bl_at);
  TEST_ASSERT_EQUAL_INT64(100, radio_at);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, ubr_at);
}
/* (1) normal: first poll at or after 100 ms with a valid 1, within [100, 110] */
static void test_du5_normal(void) {
  for (cc_ms_t ofs = 0; ofs < 10; ofs += 3) {
    cc_wake_begin(&W, 0, true, 0.5f);
    wake_run(ofs, 300, v_always, NULL);
    TEST_ASSERT_TRUE(bl_at >= 100 && bl_at <= 110);
    TEST_ASSERT_EQUAL_INT64(bl_at, radio_at);
    TEST_ASSERT_EQUAL_INT64(CC_NEVER, ubr_at);
  }
}
/* (2) late-ready at 120 ms: radio at the 110 ms timer, BL_EN <= 130 ms on
 * a fresh valid sample, no UI_BR_NOT_READY */
static void test_du5_late_ready(void) {
  cc_wake_begin(&W, 0, true, 0.5f);
  wake_run(0, 300, v_from120, NULL);
  TEST_ASSERT_EQUAL_INT64(CC_WAKE_RADIO_MS, radio_at);
  TEST_ASSERT_TRUE(bl_at >= 120 && bl_at <= 130);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, ubr_at);
}
/* (3) timeout: radio at 110 (<= 150 cap), BL_EN low, UI_BR_NOT_READY at
 * 150 and cleared on the first fresh valid 1 */
static void test_du5_timeout(void) {
  cc_wake_begin(&W, 0, true, 0.5f);
  wake_run(0, 400, v_from300, NULL);
  TEST_ASSERT_EQUAL_INT64(CC_WAKE_RADIO_MS, radio_at);
  TEST_ASSERT_EQUAL_INT64(CC_WAKE_CAP_MS, ubr_at);
  TEST_ASSERT_EQUAL_INT64(300, bl_at);
  TEST_ASSERT_EQUAL_INT64(300, ubr_clr_at);
  cc_wake_begin(&W, 0, true, 0.5f);
  wake_run(0, 2000, v_never, NULL);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, bl_at);
  TEST_ASSERT_TRUE(W.ui_br_not_ready);
}
/* the radio timer is independent of the 165 read: no polls at all */
static void test_du5_radio_timer_without_polls(void) {
  cc_wake_begin(&W, 0, true, 0.5f);
  for (cc_ms_t t = 0; t <= 200; t += 1) cc_wake_eval(&W, t);
  TEST_ASSERT_TRUE(W.radio);
  TEST_ASSERT_FALSE(W.bl_en);
  cc_wake_begin(&W, 0, true, 0.5f);
  cc_wake_eval(&W, 109);
  TEST_ASSERT_FALSE(W.radio);
  cc_wake_eval(&W, 110);
  TEST_ASSERT_TRUE(W.radio);
}
/* a read error, a stale sample (> 20 ms), a pre-100 ms sample and a reset
 * never admit the backlight */
static void test_du5_invalid_samples(void) {
  /* the 100 ms poll fails: BL_EN waits for the 110 ms poll */
  cc_wake_begin(&W, 0, true, 0.5f);
  wake_run(0, 300, v_always, ok_not_100);
  TEST_ASSERT_EQUAL_INT64(110, bl_at);
  /* a 1 read before 100 ms does not count */
  cc_wake_begin(&W, 0, true, 0.5f);
  cc_wake_poll(&W, 95, true, true);
  cc_wake_eval(&W, 100);
  TEST_ASSERT_FALSE(W.bl_en);
  /* stale: the last poll (a 1 at 100 ms) evaluated 21 ms later */
  cc_wake_begin(&W, 0, true, 0.5f);
  cc_wake_poll(&W, 100, true, true);
  cc_wake_eval(&W, 121);
  TEST_ASSERT_FALSE(W.bl_en);
  cc_wake_eval(&W, 120); /* (time only moves forward on target; the bound is 20 ms) */
  TEST_ASSERT_TRUE(W.bl_en);
  /* a reset (new branch enable): no value survives */
  cc_wake_begin(&W, 1000, true, 0.5f);
  TEST_ASSERT_FALSE(W.bl_en);
  TEST_ASSERT_FALSE(W.radio);
  cc_wake_poll(&W, 990, true, true); /* before the current enable */
  cc_wake_eval(&W, 1100);
  TEST_ASSERT_FALSE(W.bl_en);
  /* an invalid store reading is treated as below BUF_LOW */
  cc_wake_begin(&W, 0, false, 2.0f);
  wake_run(0, 300, v_never, NULL);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, bl_at);
  TEST_ASSERT_EQUAL_INT64(CC_WAKE_RADIO_MS, radio_at);
}

/* ---------------- DU3 radio window ---------------- */
static cc_rw_t R;
static cc_rw_verdict_t pair_tx(uint32_t d1, uint32_t d2, cc_us_t spacing, bool ppdu, bool tx) {
  cc_rw_init(&R);
  const cc_us_t t0 = 1000 * MS;
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, t0, d1, tx, ppdu, true, false));
  cc_rw_commit(&R, t0, d1, tx);
  return cc_rw_check(&R, t0 + spacing, d2, tx, ppdu, true, false);
}
static cc_rw_verdict_t pair(uint32_t d1, uint32_t d2, cc_us_t spacing, bool ppdu) {
  return pair_tx(d1, d2, spacing, ppdu, true);
}
/* RX blocks: DU3 alone (an 11-12 ms TX pair is refused by FW-TX1 first) */
static cc_rw_verdict_t pair_rx(uint32_t d1, uint32_t d2, cc_us_t spacing, bool ppdu) {
  return pair_tx(d1, d2, spacing, ppdu, false);
}
/* the legal set (exhaustive for P-QB4) at 50 and 95 ms start spacing */
static void test_du3_legal_set(void) {
  const cc_us_t sp[2] = {50 * MS, 95 * MS};
  for (int k = 0; k < 2; k++) {
    TEST_ASSERT_EQUAL(CC_RW_OK, pair(5 * MS, 5 * MS, sp[k], false));
    TEST_ASSERT_EQUAL(CC_RW_OK, pair(6 * MS, 4 * MS, sp[k], true));
    TEST_ASSERT_EQUAL(CC_RW_OK, pair(4 * MS, 6 * MS, sp[k], true));
    TEST_ASSERT_EQUAL(CC_RW_LONG, pair_rx(6 * MS, 6 * MS, sp[k], true)); /* 2 x 6 never legal */
    TEST_ASSERT_EQUAL(CC_RW_TX_DUTY, pair(6 * MS, 6 * MS, sp[k], true));
  }
  cc_rw_init(&R);
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 0, 5 * MS, true, false, true, false));
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 0, 6 * MS, true, true, true, false));
}
static void test_du3_block_limits(void) {
  cc_rw_init(&R);
  TEST_ASSERT_EQUAL(CC_RW_LONG, cc_rw_check(&R, 0, 5 * MS + 1, true, false, true, false)); /* > 5 ms, not one PPDU */
  TEST_ASSERT_EQUAL(CC_RW_LONG, cc_rw_check(&R, 0, 6 * MS + 1, true, true, true, false)); /* > 6 ms */
  TEST_ASSERT_EQUAL(CC_RW_SPACING, pair(4 * MS, 4 * MS, 50 * MS - 1, false));
  TEST_ASSERT_EQUAL(CC_RW_TOTAL, pair_rx(6 * MS, 5 * MS, 50 * MS, true)); /* 11 ms */
  /* <= 2 blocks in any window: a third at 120 ms refuses, at 205 ms the
   * first (0-5 ms) has left every window shared with it */
  cc_rw_init(&R);
  cc_rw_commit(&R, 0, 2 * MS, false);
  cc_rw_commit(&R, 60 * MS, 2 * MS, false);
  TEST_ASSERT_EQUAL(CC_RW_BLOCKS, cc_rw_check(&R, 120 * MS, 2 * MS, false, false, true, false));
  TEST_ASSERT_EQUAL(CC_RW_BLOCKS, cc_rw_check(&R, 202 * MS - 1, 2 * MS, false, false, true, false));
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 202 * MS, 2 * MS, false, false, true, false));
  /* RX counts the same as TX for DU3 */
  cc_rw_init(&R);
  cc_rw_commit(&R, 0, 5 * MS, false);
  TEST_ASSERT_EQUAL(CC_RW_SPACING, cc_rw_check(&R, 10 * MS, 1 * MS, false, false, true, false));
  /* outside a degraded session DU3 does not apply */
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 10 * MS, 1 * MS, false, false, false, false));
}
/* FW-TX1 in every 200 ms window, degraded or not; RX does not count */
static void test_fw_tx1(void) {
  cc_rw_init(&R);
  cc_rw_commit(&R, 0, 6 * MS, true);
  cc_rw_commit(&R, 10 * MS, 20 * MS, false);
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 40 * MS, 4 * MS, true, false, false, false));
  TEST_ASSERT_EQUAL(CC_RW_TX_DUTY, cc_rw_check(&R, 40 * MS, 4 * MS + 1, true, false, false, false));
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 40 * MS, 50 * MS, false, false, false, false));
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 206 * MS, 10 * MS, true, false, false, false));
}
/* FW-TX1 (contract §11 line cap): U90 enable not within +-5 ms of TX, in
 * every mode; edges exact (a gap of exactly 5 ms is allowed). */
static void test_fw_tx1_u90_guard(void) {
  cc_rw_init(&R);
  cc_rw_commit(&R, 100 * MS, 2 * MS, true); /* TX [100, 102) ms */
  cc_rw_commit(&R, 120 * MS, 2 * MS, false); /* RX does not count */
  TEST_ASSERT_FALSE(cc_rw_u90_check(&R, 107 * MS - 1));
  TEST_ASSERT_TRUE(cc_rw_u90_check(&R, 107 * MS));
  TEST_ASSERT_FALSE(cc_rw_u90_check(&R, 95 * MS + 1)); /* 5 ms before a TX start */
  TEST_ASSERT_TRUE(cc_rw_u90_check(&R, 95 * MS));
  TEST_ASSERT_TRUE(cc_rw_u90_check(&R, 121 * MS)); /* only RX near */
  cc_rw_u90_commit(&R, 300 * MS);
  /* TX ending exactly 5 ms before / starting exactly 5 ms after: allowed */
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 305 * MS, 1 * MS, true, false, false, false));
  TEST_ASSERT_EQUAL(CC_RW_U90, cc_rw_check(&R, 305 * MS - 1, 1 * MS, true, false, false, false));
  TEST_ASSERT_EQUAL(CC_RW_U90, cc_rw_check(&R, 300 * MS, 1 * MS, true, false, false, false));
  TEST_ASSERT_EQUAL(CC_RW_U90, cc_rw_check(&R, 304 * MS, 1 * MS, true, false, true, false)); /* degraded too */
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 304 * MS, 1 * MS, false, false, false, false)); /* RX: no */
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 305 * MS, 1 * MS, true, false, false, false));
}/* DU9: one 5 ms block per 400 ms for the rest of the session */
static void test_du9_after_shed(void) {
  cc_rw_init(&R);
  TEST_ASSERT_EQUAL(CC_RW_REP, cc_rw_check(&R, 0, 6 * MS, true, true, true, true));
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 0, 5 * MS, true, false, true, true));
  cc_rw_commit(&R, 0, 5 * MS, true);
  TEST_ASSERT_EQUAL(CC_RW_REP, cc_rw_check(&R, 400 * MS - 1, 5 * MS, true, false, true, true));
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 400 * MS, 5 * MS, true, false, true, true));
}
static void test_rw_order_and_full(void) {
  cc_rw_init(&R);
  cc_rw_commit(&R, 0, 5 * MS, false);
  TEST_ASSERT_EQUAL(CC_RW_ORDER, cc_rw_check(&R, 5 * MS - 1, 1 * MS, false, false, false, false));
  cc_rw_init(&R);
  for (int i = 0; i < CC_RW_N; i++) cc_rw_commit(&R, (cc_us_t)i * 5 * MS, 100, false);
  TEST_ASSERT_EQUAL(CC_RW_FULL, cc_rw_check(&R, 170 * MS, 100, false, false, false, false));
  /* once the oldest kept block has left the window it is fine */
  TEST_ASSERT_EQUAL(CC_RW_OK, cc_rw_check(&R, 201 * MS, 100, false, false, false, false));
}

/* ---------------- DU8 re-arm ---------------- */
#define VHI 17.0f /* above CC_V_BUS_ABOVE_LL */
/* run polls every 10 ms from t0 to t1 with v; returns the first pulse time */
static cc_ms_t du8_run(cc_rearm_t *a, cc_ms_t t0, cc_ms_t t1, bool valid, float v, bool st_ok, bool shed, unsigned *n) {
  cc_ms_t first = CC_NEVER;
  for (cc_ms_t t = t0; t <= t1; t += 10)
    if (cc_rearm_step(a, t, valid, v, st_ok, shed)) {
      if (first == CC_NEVER) first = t;
      if (n) (*n)++;
    }
  return first;
}

/* DU8 (Q-FW-56): V_bus > 16.85 V continuously for 100 ms at the poll rate */
static void test_du8_rearm(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  unsigned n = 0;
  TEST_ASSERT_EQUAL_INT64(CC_REARM_LL_MS, du8_run(&a, 0, 300, true, VHI, true, true, &n)); /* within 150 ms */
  TEST_ASSERT_EQUAL_UINT(21, n); /* once per poll while SHED stays set */
  TEST_ASSERT_EQUAL_UINT(0, a.late);
  /* an invalid sample restarts the 100 ms */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 10, 80, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 90, false, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(200, du8_run(&a, 100, 200, true, VHI, true, true, NULL));
  /* no SHED (or no status) -> no pulse */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, true, VHI, true, false, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, VHI, false, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 120, true, VHI, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 125, true, VHI, true, true)); /* one pulse per 10 ms poll */
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 130, true, VHI, true, true));
}

/* the threshold is strict: exactly 16.85 V, or a dip to it, restarts */
static void test_du8_threshold_strict(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 300, true, CC_V_BUS_ABOVE_LL, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 310, 400, true, CC_V_BUS_ABOVE_LL + 0.01f, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 410, true, CC_V_BUS_ABOVE_LL, true, true)); /* one sample at the threshold */
  TEST_ASSERT_EQUAL_INT64(520, du8_run(&a, 420, 600, true, CC_V_BUS_ABOVE_LL + 0.01f, true, true, NULL));
  TEST_ASSERT_EQUAL_UINT(0, a.late);
}

/* a poll gap over 15 ms leaves continuity unobserved: the 100 ms restarts
 * at the next sample (a missed poll is never counted as above) */
static void test_du8_missed_poll_restarts(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 60, true, VHI, true, true, NULL));
  /* 16 ms gap (60 -> 76) */
  TEST_ASSERT_EQUAL_INT64(176, du8_run(&a, 76, 200, true, VHI, true, true, NULL));
  /* 15 ms is still continuous (Q-FW-54) */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 60, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(105, du8_run(&a, 75, 200, true, VHI, true, true, NULL));
}

/* a pulse that cannot be issued within 150 ms (LL_SHED unreadable) is issued
 * late and counted late, never as in-window; once per run */
static void test_du8_late_pulse_counted(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 150, true, VHI, false, true, NULL));
  TEST_ASSERT_EQUAL_UINT(0, a.late);
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 160, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(1, a.late);
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 170, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(1, a.late);
  /* exactly 150 ms is in window */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 140, true, VHI, false, true, NULL));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 150, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(0, a.late);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_du1_session);
  RUN_TEST(test_du5_store_ok_quiet_window);
  RUN_TEST(test_du5_normal);
  RUN_TEST(test_du5_late_ready);
  RUN_TEST(test_du5_timeout);
  RUN_TEST(test_du5_radio_timer_without_polls);
  RUN_TEST(test_du5_invalid_samples);
  RUN_TEST(test_du3_legal_set);
  RUN_TEST(test_du3_block_limits);
  RUN_TEST(test_fw_tx1);
  RUN_TEST(test_fw_tx1_u90_guard);
  RUN_TEST(test_du9_after_shed);
  RUN_TEST(test_rw_order_and_full);
  RUN_TEST(test_du8_rearm);
  RUN_TEST(test_du8_threshold_strict);
  RUN_TEST(test_du8_missed_poll_restarts);
  RUN_TEST(test_du8_late_pulse_counted);
  return UNITY_END();
}
