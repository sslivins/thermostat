/*
 * Degraded UI and radio rules, interface-contract §11b DU1, DU3, DU5, DU8,
 * DU9 and §11 FW-TX1 (v0.8l, hw/g2a-parts @ f62f5a9);
 * firmware/docs/control-spec.md §4. Pure host tests of cc_dui.
 */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "cc/cc_dui.h"
#include "unity.h"

/* Round 11 #3: cc_rearm_step only requests a pulse. The tests below model a
 * board port that admits every request with DU5 allowing (steady level =
 * cc_rearm_bl_en) and executes it at once: the wrapper calls the real step
 * and then cc_rearm_pulse_done with the polarity cc_du_pulse_high gives.
 * Tests of the request/execute split call the real step as (cc_rearm_step). */
static bool rearm_step_x(cc_rearm_t *a, cc_ms_t now, bool v_new, bool v_valid, float v_min, bool st_ok, bool shed) {
  if (!cc_rearm_step(a, now, v_new, v_valid, v_min, st_ok, shed)) return false;
  cc_wake_t on = {.active = true, .bl_en = true};
  TEST_ASSERT_TRUE(cc_du_pulse_admit(&on, a));
  TEST_ASSERT_TRUE(cc_rearm_pulse_done(a, cc_du_pulse_high(&on, a)));
  return true;
}
#define cc_rearm_step(...) rearm_step_x(__VA_ARGS__)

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

/* ---------------- DU8 re-arm (contract v0.8m CR-1) ---------------- */
#define VHI 17.0f /* above CC_V_BUS_REARM */
/* polls every 10 ms from t0 to t1; a sample of v at every poll when `every`
 * is 1, else at every `every`-th 10 ms poll (burst cadence); SHED held at
 * `shed` (read back unchanged). Returns the first pulse time. */
static cc_ms_t du8_run(cc_rearm_t *a, cc_ms_t t0, cc_ms_t t1, int every, bool valid, float v, bool st_ok, bool shed,
                       unsigned *n) {
  cc_ms_t first = CC_NEVER;
  for (cc_ms_t t = t0; t <= t1; t += 10) {
    const bool vn = every > 0 && ((t - t0) / 10) % every == 0;
    if (cc_rearm_step(a, t, vn, valid, v, st_ok, shed)) {
      if (first == CC_NEVER) first = t;
      if (n) (*n)++;
    }
  }
  return first;
}

/* every sample above 16.90 V for 100 ms -> one pulse; SHED read back still
 * set at the next poll restarts the 100 ms (a retry, counted); after the one
 * retry (v0.8m-r1) the shed is persistent and the next attempt waits 1 s */
static void test_du8_rearm(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  unsigned n = 0;
  TEST_ASSERT_EQUAL_INT64(CC_REARM_LL_MS, du8_run(&a, 0, 320, 1, true, VHI, true, true, &n));
  /* pulses at 100, then (read-back still set at 110 -> restart at 110) 210;
   * read-back still set at 220 -> persistent, no pulse before 1210 */
  TEST_ASSERT_EQUAL_UINT(2, n);
  TEST_ASSERT_EQUAL_UINT(2, a.retries);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(0, a.late);
  /* an invalid sample restarts the 100 ms */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 80, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 90, true, false, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(200, du8_run(&a, 100, 200, 1, true, VHI, true, true, NULL));
  /* no SHED (or no status) -> no pulse; one invalid poll inside the 15 ms
   * watchdog (110), then a valid one at 115 detects SHED and pulses */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 115, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
  /* a shed in progress, qualified: an invalid poll (100) never pulses; the
   * next valid poll (105, exactly +15 ms) does */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 90, 10, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 100, true, true, VHI, false, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 105, false, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(1, a.pulses);
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
}

/* the read-back: SHED = 0 ends it (no retry); a failed read is never taken
 * as clear (a retry) */
static void test_du8_readback(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_TRUE(a.rb_pending);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, true, false)); /* cleared */
  TEST_ASSERT_EQUAL_UINT(0, a.retries);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 120, 400, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_EQUAL_UINT(1, a.pulses);
  /* a later shed with every sample still above 16.90 V since the read-back
   * (the run continued) is pulsed at once */
  TEST_ASSERT_EQUAL_INT64(410, du8_run(&a, 410, 410, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_UINT(2, a.pulses);
  /* failed read-back: a retry; with no valid poll since 100 the watchdog
   * (v0.8m-r3) expires at the next poll (120): BL_EN low, qualification
   * restarted there; the dark attempt at 220, read-back 0 raises BL_EN */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, false));
  TEST_ASSERT_EQUAL_UINT(1, a.retries);
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 120, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 130, 210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(220, du8_run(&a, 220, 220, 1, true, VHI, true, true, NULL)); /* 120 + 100 */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 230, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_FALSE(a.persist);
}

/* CC_V_BUS_REARM 16.90 V, strict; 16.85 V (CC_V_BUS_ABOVE_LL) does not re-arm */
static void test_du8_threshold_strict(void) {
  TEST_ASSERT_EQUAL_FLOAT(16.90f, CC_V_BUS_REARM);
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 300, 1, true, CC_V_BUS_ABOVE_LL + 0.04f, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 310, 600, 1, true, CC_V_BUS_REARM, true, true, NULL));
  cc_rearm_init(&a); /* a fresh shed (T_BL_MAX from detection, v0.8m-r2) */
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 610, 700, 1, true, CC_V_BUS_REARM + 0.01f, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 710, true, true, CC_V_BUS_REARM, true, true)); /* one sample at it */
  TEST_ASSERT_EQUAL_INT64(820, du8_run(&a, 720, 820, 1, true, CC_V_BUS_REARM + 0.01f, true, true, NULL));
  TEST_ASSERT_EQUAL_UINT(0, a.late);
}

/* status polls every 10 ms from t0 to t1 with no new CH1 sample (they keep
 * the v0.8m-r3 poll watchdog fed); asserts none pulses */
static void du8_idle(cc_rearm_t *a, cc_ms_t t0, cc_ms_t t1, bool shed) {
  for (cc_ms_t t = t0; t <= t1; t += 10) TEST_ASSERT_FALSE(cc_rearm_step(a, t, false, true, VHI, true, shed));
}

/* FW-VBUS-BURST cadence: one burst per 100 ms window qualifies when the
 * 100 ms is bracketed by samples; a gap over 115 ms restarts; no sample
 * after the first never qualifies. Sample gaps are filled with status polls
 * (no sample) so the poll watchdog stays fed. */
static void test_du8_burst_cadence(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 10, true, VHI, true, true, NULL));
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 300, 0, true, VHI, true, true, NULL)); /* no samples */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 310, true, true, VHI, true, true));
  /* one sample: 100 ms of polls after it is not 100 ms of samples */
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 320, 410, 0, true, VHI, true, true, NULL));
  /* 110 ms after it: continuous (<= 115), but 100 ms from 310 is bracketed only now */
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 420, true, true, VHI, true, true));
  /* a 120 ms gap restarts at the next sample */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  du8_idle(&a, 10, 110, true);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 120, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 130, 210, 0, true, VHI, true, true, NULL));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 220, true, true, VHI, true, true));
  /* the gap is seen without a new sample, too (115 ok, 116 not) */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  du8_idle(&a, 10, 110, true);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 116, false, true, VHI, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 117, true, true, VHI, true, true));
  du8_idle(&a, 127, 207, true);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 216, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 217, true, true, VHI, true, true));
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  du8_idle(&a, 10, 110, true);
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 115, true, true, VHI, true, true));
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  du8_idle(&a, 10, 110, true);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 116, true, true, VHI, true, true)); /* restarts at 116 */
  du8_idle(&a, 126, 206, true);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 215, true, true, VHI, true, true));
  /* a stale run: samples to 100, then SHED appears at a poll with no new
   * sample; up to 115 ms after the last sample it still counts */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, 1, true, VHI, true, false, NULL));
  du8_idle(&a, 110, 210, false);
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 215, false, true, VHI, true, true));
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, 1, true, VHI, true, false, NULL));
  du8_idle(&a, 110, 210, false);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 216, false, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
}

/* v0.8m-r1: SHED still set after the one retry -> persistent shed: BL_EN
 * low, UI_SHED_PERSIST, attempts at most once per 1 s (pulse + read-back),
 * BL_EN raised only by a read-back of SHED = 0 */
static void test_du8_r1_persistent_shed(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_TRUE(a.bl_en);
  unsigned n = 0;
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 210, 1, true, VHI, true, true, &n));
  TEST_ASSERT_EQUAL_UINT(2, n);                /* attempt 100, the retry 210 */
  TEST_ASSERT_TRUE(a.bl_en);                   /* the retry runs with the backlight on */
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 220, true, true, VHI, true, true)); /* read-back: still 1 */
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  /* qualified from 320, but at most once per 1 s after the 210 pulse */
  TEST_ASSERT_EQUAL_INT64(1210, du8_run(&a, 230, 1210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_UINT(0, a.late);           /* persistent attempts are not DU8-window pulses */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 1220, true, true, VHI, true, true)); /* still 1 */
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events); /* one report per persistent shed */
  /* a valid SHED = 0 that is not a read-back does not raise BL_EN */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 1230, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.bl_en);
  /* an unreadable read-back keeps it dark; with no valid poll since the 2210
   * pulse the watchdog expires at 2230 (no change to the dark persistent
   * shed; the qualification restarts there) */
  TEST_ASSERT_EQUAL_INT64(2210, du8_run(&a, 1240, 2210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 2220, true, true, VHI, false, false));
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
  /* read-back SHED = 0 -> BL_EN raised */
  TEST_ASSERT_EQUAL_INT64(3210, du8_run(&a, 2230, 3210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 3220, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_TRUE(a.bl_en);
  /* a new shed gets its own retry again before going persistent */
  TEST_ASSERT_EQUAL_INT64(3320, du8_run(&a, 3230, 3320, 1, true, VHI, true, true, NULL)); /* run from 3220 */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 3330, true, true, VHI, true, true));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
}

/* a retry that clears ends the shed; the next shed starts with N_R unused.
 * An unreadable read-back counts as still set. Persistent attempts still
 * need the 16.90 V qualification. */
static void test_du8_r1_retry_budget(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 210, 1, true, VHI, true, true, NULL)); /* 100, 210 */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 220, true, true, VHI, true, false)); /* retry cleared */
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_EQUAL_UINT(0, a.shed_retries);
  /* next shed at 910: attempt 910, read-back set at 920 (its retry), retry 1020, clear */
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 230, 900, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_EQUAL_INT64(910, du8_run(&a, 910, 910, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 920, true, true, VHI, true, true));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_EQUAL_INT64(1020, du8_run(&a, 930, 1020, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 1030, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_TRUE(a.bl_en);
  /* unreadable read-backs, polls every 5 ms so the valid poll after each one
   * keeps the 15 ms watchdog fed: attempt + retry -> persistent */
  cc_rearm_init(&a);
  cc_ms_t p[2] = {CC_NEVER, CC_NEVER};
  int np = 0;
  for (cc_ms_t t = 0; t <= 215; t += 5) {
    const bool unread = t == 105 || t == 210;
    if (cc_rearm_step(&a, t, true, true, VHI, !unread, true) && np < 2) p[np++] = t;
    if (t == 105) TEST_ASSERT_FALSE(a.persist);
  }
  TEST_ASSERT_EQUAL_INT(2, np);
  TEST_ASSERT_EQUAL_INT64(100, p[0]);
  TEST_ASSERT_EQUAL_INT64(205, p[1]); /* qualification restarted at 105 */
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
  TEST_ASSERT_EQUAL_UINT(2, a.retries);
  /* 10 ms polls: the unreadable read-back at 110 is followed by the watchdog
   * at 120 (no valid poll since 100): BL_EN low, a dark attempt at 220, and
   * its read-back still set (230) -> persistent */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, false));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_EQUAL_INT64(220, du8_run(&a, 120, 220, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 230, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  /* persistent: V_bus at 16.90 V -> no attempt, even after 1 s */
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 240, 1500, 1, true, CC_V_BUS_REARM, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(1610, du8_run(&a, 1510, 1700, 1, true, VHI, true, true, NULL));
}

/* v0.8m-r2: polls every 10 ms from t0 with SHED = 1 (a read-back poll reads
 * shed_rb); a CH1 sample at every poll, 16.80 V whenever (t - t0) % 60 == 0
 * and t < until, else VHI. Returns the first pulse; *dark = the first poll
 * with bl_en false. */
static cc_ms_t du8_dips(cc_rearm_t *a, cc_ms_t t0, cc_ms_t t1, cc_ms_t until, bool shed_rb, cc_ms_t *dark) {
  cc_ms_t first = CC_NEVER;
  for (cc_ms_t t = t0; t <= t1; t += 10) {
    const float v = (t < until && (t - t0) % 60 == 0) ? 16.80f : VHI;
    const bool sh = a->rb_pending ? shed_rb : true;
    if (cc_rearm_step(a, t, true, true, v, true, sh) && first == CC_NEVER) first = t;
    if (dark && *dark == CC_NEVER && !a->bl_en) *dark = t;
  }
  return first;
}

/* stalled qualification: CH1 dips every 60 ms for 3 s; BL_EN low at the
 * T_BL_MAX poll (detection + 800 ms, within the one-poll allowance), no pulse,
 * one UI_SHED_PERSIST; persistent attempts still need the qualification */
static void test_du8_r2_stalled_qualification(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  cc_ms_t dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 0, 3000, 3000, true, &dark));
  TEST_ASSERT_EQUAL_INT64(CC_T_BL_MAX_MS, dark); /* detection at 0 */
  TEST_ASSERT_TRUE(dark <= CC_T_BL_MAX_MS + 10);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_UINT(0, a.pulses);
  TEST_ASSERT_EQUAL_UINT(0, a.late);
  /* dips stop (last at 2940): qualified at 3050, the 1 s from the 800 entry long past */
  TEST_ASSERT_EQUAL_INT64(3050, du8_run(&a, 3010, 3200, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(a.bl_en);
  /* detection at the first valid LL_SHED = 1, not at the first poll */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, false, true));
  dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 10, 1000, 3000, true, &dark));
  TEST_ASSERT_EQUAL_INT64(810, dark);
}

/* the deadline is not extended by the retry; a pulse in flight is read back
 * first (one poll) and a read-back of SHED = 0 cancels the deadline */
static void test_du8_r2_deadline_readback(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  /* attempt at 100, read-back still set at 110 (the retry), then the retry
   * qualification stalls: dark at 800, not 110 + 800 */
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  cc_ms_t dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 110, 1000, 3000, true, &dark));
  TEST_ASSERT_EQUAL_INT64(800, dark);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  /* detection at 0; dips at 20 + 60k until 680 -> run from 690 -> pulse at
   * 790; read-back at 800 still set -> persistent at 800, no pulse at 800 */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, 16.80f, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 10, true, true, 16.80f, true, true));
  dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(790, du8_dips(&a, 20, 800, 690, true, &dark));
  TEST_ASSERT_EQUAL_INT64(800, dark);
  TEST_ASSERT_EQUAL_UINT(1, a.pulses);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  /* same, read-back SHED = 0 at 800 (0 ms old, after the last pulse): the
   * shed is over, BL_EN stays high */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, 16.80f, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 10, true, true, 16.80f, true, true));
  dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(790, du8_dips(&a, 20, 800, 690, false, &dark));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 810, 2000, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, dark);
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(0, a.deadlines);
  /* qualification completes after the deadline (run from 730, 830): the
   * first persistent attempt waits 1 s from the entry (1800) */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 0, 760, 760, true, NULL));
  TEST_ASSERT_EQUAL_INT64(1800, du8_run(&a, 770, 1900, 1, true, VHI, true, true, NULL));
}

/* a pulse that cannot be issued within 150 ms of the qualification end
 * (LL_SHED unreadable) is still issued and counted late */
static void test_du8_late_pulse_counted(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 250, 1, true, VHI, false, true, NULL));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 260, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(1, a.late);
  /* exactly 100 + 150 ms is in window */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 240, 1, true, VHI, false, true, NULL));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 250, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_UINT(0, a.late);
}

/* ---- v0.8m-r3 (hw/g2a-parts @ a171309): poll watchdog, fail-dark ---- */

/* the 15 ms watchdog: armed by a valid poll only; the ISR fires at last
 * valid + 15 ms (114 no, 115 yes); the step backstop at > 15 ms (a poll at
 * exactly +15 is still valid); an invalid poll does not re-arm it */
static void test_du8_r3_wd_boundaries(void) {
  TEST_ASSERT_EQUAL_INT(15, CC_POLL_WD_MS);
  cc_rearm_t a;
  cc_rearm_init(&a);
  /* no BL_EN before the first valid poll (the watchdog cannot be armed) */
  TEST_ASSERT_FALSE(cc_rearm_bl_en(&a));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 90, true, true, VHI, false, false));
  TEST_ASSERT_FALSE(cc_rearm_bl_en(&a));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, cc_rearm_wd_due(&a));
  TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, 1000)); /* disarmed before the first valid poll */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 100, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(cc_rearm_bl_en(&a));
  TEST_ASSERT_EQUAL_INT64(115, cc_rearm_wd_due(&a));
  TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, 114));
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 115));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_FALSE(cc_rearm_bl_en(&a));
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_FALSE(a.persist); /* fail-dark, not UI_SHED_PERSIST */
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_EQUAL_UINT(0, a.pulses);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, cc_rearm_wd_due(&a));
  TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, 130)); /* disarmed until the next valid poll */
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  /* the step backstop */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 100, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 115, true, true, VHI, true, false));
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 131, true, true, VHI, true, false));
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.shed_active);
  /* an invalid poll does not re-arm it */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 100, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, false));
  TEST_ASSERT_EQUAL_INT64(115, cc_rearm_wd_due(&a));
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 115));
  TEST_ASSERT_FALSE(a.bl_en);
}

/* polls every 10 ms with a CH1 sample, until a time; returns the first pulse
 * and asserts bl_en stays at `bl` throughout */
static cc_ms_t du8_run_bl(cc_rearm_t *a, cc_ms_t t0, cc_ms_t t1, bool shed, bool bl) {
  cc_ms_t first = CC_NEVER;
  for (cc_ms_t t = t0; t <= t1; t += 10) {
    if (cc_rearm_step(a, t, true, true, VHI, true, shed) && first == CC_NEVER) first = t;
    TEST_ASSERT_EQUAL(bl, a->bl_en);
  }
  return first;
}

/* P-QB4 missed poll at detection: polls suspended 105-135 (the shed sets at
 * 105, the last valid poll 100). BL_EN low by the ISR at 115 (<= 16 ms after
 * the last valid poll), no pulse; SHED is not cleared until qualification +
 * pulse + a valid fresh read-back of SHED = 0 */
static void test_du8_r3_missed_poll_detection(void) {
  cc_rearm_t a;
  for (int variant = 0; variant < 3; variant++) {
    /* 0: the shed is real and clears at the pulse; 1: no shed happened (a
     * spurious miss, polls read 0 throughout); 2: still set after the pulse */
    cc_rearm_init(&a);
    TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run_bl(&a, 0, 100, false, true));
    TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, 114));
    TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 115));
    TEST_ASSERT_FALSE(a.bl_en);
    TEST_ASSERT_EQUAL_UINT(0, a.pulses);
    /* polls resume at 140 */
    const bool sh = variant != 1;
    TEST_ASSERT_EQUAL_INT64(240, du8_run_bl(&a, 140, 240, sh, false)); /* dark attempt, run from 140 */
    TEST_ASSERT_EQUAL_UINT(0, a.late);
    TEST_ASSERT_EQUAL_INT64(CC_NEVER, cc_rearm_deadline_due(&a)); /* no backlight-on shed */
    TEST_ASSERT_FALSE(cc_rearm_step(&a, 250, true, true, VHI, true, variant == 2));
    if (variant < 2) {
      TEST_ASSERT_TRUE(a.bl_en);
      TEST_ASSERT_FALSE(a.shed_active);
      TEST_ASSERT_FALSE(a.persist);
      TEST_ASSERT_EQUAL_UINT(0, a.persist_events);
    } else {
      /* firmware's choice (control-spec.md §4 DU8): a dark attempt that
       * fails -> the persistent path, next attempt >= 1 s after the pulse */
      TEST_ASSERT_FALSE(a.bl_en);
      TEST_ASSERT_TRUE(a.persist);
      TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
      TEST_ASSERT_EQUAL_INT64(1240, du8_run_bl(&a, 260, 1240, true, false));
    }
    TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  }
  /* a valid poll reading SHED = 1 that the watchdog already darkened does not
   * start a backlight-on shed (no deadline while dark) */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 15));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 20, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, a.shed_since);
}

/* P-QB4 missed poll at the deadline: polls suspended 30 ms spanning T_BL_MAX
 * (detection at 0, the qualification stalled by dips). Low at the deadline;
 * never declared clear by the polls that resume */
static void test_du8_r3_missed_poll_deadline(void) {
  cc_rearm_t a;
  /* the deadline timer first: last valid poll 790, deadline tick at 800, ISR 805 */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 0, 790, 3000, true, NULL));
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_EQUAL_INT64(800, cc_rearm_deadline_due(&a));
  TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, 800));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 805));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 820, true, true, VHI, true, false)); /* resumes reading 0 */
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_UINT(0, a.pulses);
  /* the next attempt: 1 s from the entry, a valid fresh read-back of 0 */
  TEST_ASSERT_EQUAL_INT64(1800, du8_run_bl(&a, 830, 1800, false, false));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 1810, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.bl_en);
  /* the ISR first: last valid poll 780, ISR at 795 (dark, the backlight-on
   * shed is over, no deadline left), polls resume at 810 reading 0 */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 0, 780, 3000, true, NULL));
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 795));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_FALSE(cc_rearm_deadline_tick(&a, 800));
  TEST_ASSERT_EQUAL_UINT(0, a.deadlines);
  TEST_ASSERT_EQUAL_INT64(910, du8_run_bl(&a, 810, 910, false, false));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 920, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.bl_en);
  /* a pulse in flight: pulse at 790, its read-back poll (800) missing. The
   * deadline tick counts the pending read-back as SHED = 1; the polls that
   * resume (810, reading 0) are not read-backs and do not clear it */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, 16.80f, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 10, true, true, 16.80f, true, true));
  TEST_ASSERT_EQUAL_INT64(790, du8_dips(&a, 20, 790, 690, true, NULL));
  TEST_ASSERT_TRUE(a.rb_pending);
  TEST_ASSERT_FALSE(cc_rearm_deadline_tick(&a, 799));
  TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, 800));
  TEST_ASSERT_FALSE(a.rb_pending);
  TEST_ASSERT_EQUAL_UINT(1, a.retries);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 805));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 810, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, cc_rearm_deadline_due(&a));
  TEST_ASSERT_FALSE(cc_rearm_deadline_tick(&a, 820)); /* once (watchdog due 825) */
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  /* round 10: either hook applies whatever is overdue; at 900 that is the
   * watchdog (due 825), never a second deadline or persistent report */
  TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, 900));
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_UINT(2, a.wd_events);
}

/* P-QB4 missed poll at the read-back: polls suspended 105-135 across the
 * read-back of the 100 pulse. BL_EN low by the ISR at 115 (the lost
 * read-back counts as SHED = 1); the poll at 140 reading 0 is not a
 * read-back: dark until a fresh attempt's read-back of 0 */
static void test_du8_r3_missed_poll_readback(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_TRUE(a.rb_pending);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 115));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_FALSE(a.rb_pending);
  TEST_ASSERT_EQUAL_UINT(1, a.retries);
  TEST_ASSERT_EQUAL_UINT(1, a.pulses);
  TEST_ASSERT_EQUAL_INT64(240, du8_run_bl(&a, 140, 240, false, false));
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 250, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_FALSE(a.shed_active);
  TEST_ASSERT_EQUAL_UINT(0, a.persist_events);
  /* without the ISR (a late timer) the step backstop does the same: the
   * first poll after the suspension (140, reading 0) is not the read-back */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 140, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_EQUAL_UINT(1, a.retries);
  /* an unreadable read-back is not a clear either (watchdog still armed from
   * the pulse poll) */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, false));
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 115));
  TEST_ASSERT_FALSE(a.bl_en);
}

/* v0.8m-r3 stalled qualification with the deadline timer: polls at 5 + 10k
 * (detection at 5), CH1 dips every 60 ms for 3 s; the timer at 805 drives
 * BL_EN low before the next poll (815); no pulse after the deadline */
static void test_du8_r3_stalled_deadline_timer(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  for (cc_ms_t t = 5; t <= 3005; t += 10) {
    const cc_ms_t d = cc_rearm_deadline_due(&a);
    if (d != CC_NEVER && d <= t) {
      TEST_ASSERT_EQUAL_INT64(805, d);
      TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, d));
      TEST_ASSERT_FALSE(a.bl_en);
    }
    const float v = ((t - 5) % 60 == 0) ? 16.80f : VHI;
    TEST_ASSERT_FALSE(cc_rearm_step(&a, t, true, true, v, true, true));
    if (t < 805) TEST_ASSERT_TRUE(a.bl_en);
  }
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_UINT(0, a.pulses);
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
}

/* v0.8m-r3: SHED is never declared clear without a valid fresh read-back:
 * detection at 0, then polls read SHED = 0 (not read-backs) while the
 * qualification is stalled; the backlight-on shed still ends at T_BL_MAX.
 * With the bus qualified the pulse goes out although the polls read 0 and
 * the post-pulse read-back of 0 clears it */
static void test_du8_r3_poll_zero_not_clear(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  for (cc_ms_t t = 0; t <= 800; t += 10) {
    const float v = (t % 60 == 0) ? 16.80f : VHI;
    TEST_ASSERT_FALSE(cc_rearm_step(&a, t, true, true, v, true, t < 30));
    TEST_ASSERT_TRUE(a.shed_active);
    if (t < 800) TEST_ASSERT_EQUAL_INT64(800, cc_rearm_deadline_due(&a));
  }
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(100, du8_run_bl(&a, 10, 100, false, true));
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.shed_active);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, cc_rearm_deadline_due(&a));
}

/* ---- round 10 (#5 review of cbbdf7a) ---- */

/* #1 (review probe): an unread DARK attempt. Watchdog expiry at 15 (alone:
 * not persistent), dark attempt at 120 (BL_EN high pulse), its read-back
 * never taken. It enters the persistent shed once (one UI_SHED_PERSIST), the
 * next attempt is >= 1 s after the 120 pulse, and a second unread attempt
 * does not report again. Three paths lose the read-back: the ISR at 135, the
 * step backstop (next poll at 140, reading 0: stale, not a read-back), and an
 * invalid read-back poll at 130. SHED is never declared clear. */
static void test_r10_1_unread_dark_attempt_persists_once(void) {
  for (int path = 0; path < 3; path++) {
    cc_rearm_t a;
    cc_rearm_init(&a);
    TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, false));
    if (path == 1) {
      /* the step backstop for the first expiry too */
      TEST_ASSERT_EQUAL_INT64(120, du8_run_bl(&a, 20, 120, true, false));
      TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
    } else {
      TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 15));
      TEST_ASSERT_FALSE(a.persist); /* an expiry alone is not persistent */
      TEST_ASSERT_EQUAL_UINT(0, a.persist_events);
      TEST_ASSERT_EQUAL_INT64(120, du8_run_bl(&a, 20, 120, true, false));
    }
    TEST_ASSERT_TRUE(a.rb_pending);
    TEST_ASSERT_TRUE(a.rb_dark);
    TEST_ASSERT_FALSE(a.persist);
    cc_ms_t resume = 140;
    if (path == 0) {
      TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 135));
    } else if (path == 1) {
      TEST_ASSERT_FALSE(cc_rearm_step(&a, 140, true, true, VHI, true, false)); /* stale 0 */
      resume = 150;
    } else {
      TEST_ASSERT_FALSE(cc_rearm_step(&a, 130, true, true, VHI, false, false)); /* invalid */
      TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 135));
    }
    TEST_ASSERT_FALSE(a.rb_pending);
    TEST_ASSERT_TRUE(a.persist);
    TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
    TEST_ASSERT_EQUAL_UINT(1, a.retries);
    TEST_ASSERT_FALSE(a.bl_en);
    TEST_ASSERT_TRUE(a.shed_active);
    /* >= 1 s spacing from the 120 pulse: not at 240 (the review probe) */
    TEST_ASSERT_EQUAL_INT64(1120, du8_run_bl(&a, resume, 1120, true, false));
    TEST_ASSERT_TRUE(a.rb_dark);
    /* the second dark attempt is lost too: no second report */
    TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 1135));
    TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
    TEST_ASSERT_EQUAL_UINT(2, a.retries);
    TEST_ASSERT_EQUAL_INT64(2120, du8_run_bl(&a, 1140, 2120, true, false));
    /* only a valid fresh read-back of 0 ends it */
    TEST_ASSERT_FALSE(cc_rearm_step(&a, 2130, true, true, VHI, true, false));
    TEST_ASSERT_TRUE(a.bl_en);
    TEST_ASSERT_FALSE(a.persist);
    TEST_ASSERT_FALSE(a.shed_active);
    TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  }
  /* a backlight-on attempt (the first, retry budget unused) lost to the
   * watchdog uses the retry: dark, not persistent */
  cc_rearm_t b;
  cc_rearm_init(&b);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&b, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(b.rb_dark);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&b, 115));
  TEST_ASSERT_FALSE(b.persist);
  TEST_ASSERT_EQUAL_UINT(1, b.shed_retries);
  /* and a lost backlight-on retry (budget used) is persistent */
  cc_rearm_init(&b);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&b, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(210, du8_run(&b, 110, 210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_TRUE(b.bl_en);
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&b, 225));
  TEST_ASSERT_TRUE(b.persist);
  TEST_ASSERT_EQUAL_UINT(1, b.persist_events);
}

/* #2 setup: detection at 0 (deadline 800), the qualification stalled by
 * dips until 690, pulse at 790 with the backlight on (watchdog due 805) */
static void r10_pulse_at_790(cc_rearm_t *a) {
  cc_rearm_init(a);
  TEST_ASSERT_FALSE(cc_rearm_step(a, 0, true, true, 16.80f, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(a, 10, true, true, 16.80f, true, true));
  TEST_ASSERT_EQUAL_INT64(790, du8_dips(a, 20, 790, 690, true, NULL));
  TEST_ASSERT_TRUE(a->rb_pending);
  TEST_ASSERT_EQUAL_INT64(800, cc_rearm_deadline_due(a));
  TEST_ASSERT_EQUAL_INT64(805, cc_rearm_wd_due(a));
}

/* #2: only an on-time read-back can rescue a shed at T_BL_MAX; elapsed
 * deadlines are applied in due-time order (control-spec.md §4 DU8-WD) */
static void test_r10_2_deadline_order(void) {
  cc_rearm_t a;
  /* (a) exact deadline: the read-back poll at 800 (0 ms old) reads 0 -> the
   * on-time poll wins; the deadline timer arriving after it is stale */
  r10_pulse_at_790(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 800, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_FALSE(a.shed_active);
  TEST_ASSERT_FALSE(cc_rearm_deadline_tick(&a, 800));
  TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, 805));
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_EQUAL_UINT(0, a.deadlines);
  /* (b) the review probe: the deadline timer is late, a SHED = 0 read at 801
   * (after the deadline, before the watchdog) cannot rescue: the deadline is
   * applied first and the pending read-back counts as SHED = 1 */
  r10_pulse_at_790(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 801, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  TEST_ASSERT_EQUAL_UINT(1, a.retries);
  TEST_ASSERT_FALSE(cc_rearm_deadline_tick(&a, 802)); /* the late timer: stale */
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  TEST_ASSERT_FALSE(a.bl_en);
  /* (c) both timers overdue at the next poll (820), the deadline due first
   * (800 < 805): the deadline (persistent path) then the watchdog, whether a
   * poll or the ISR finds them; never a clear */
  for (int hook = 0; hook < 2; hook++) {
    r10_pulse_at_790(&a);
    if (hook) TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 820));
    else TEST_ASSERT_FALSE(cc_rearm_step(&a, 820, true, true, VHI, true, false));
    TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
    TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
    TEST_ASSERT_TRUE(a.persist);
    TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
    TEST_ASSERT_FALSE(a.bl_en);
    TEST_ASSERT_TRUE(a.shed_active);
    TEST_ASSERT_EQUAL_INT64(820, a.att_ref); /* the deadline applied late: spacing from 820 */
  }
  /* (d) both overdue, the watchdog due first (last valid poll 780: 795 <
   * 800): the expiry ends the backlight-on shed dark before the deadline */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 0, 780, 3000, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 820, true, true, VHI, true, false));
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_EQUAL_UINT(0, a.deadlines);
  TEST_ASSERT_FALSE(a.bl_en);
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_FALSE(a.persist);
  /* (e) a tie (both due at 800): the deadline first */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, 16.80f, true, true));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 5, 785, 3000, true, NULL));
  TEST_ASSERT_EQUAL_INT64(800, cc_rearm_wd_due(&a));
  TEST_ASSERT_EQUAL_INT64(800, cc_rearm_deadline_due(&a));
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 800));
  TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
  TEST_ASSERT_EQUAL_UINT(1, a.wd_events);
  TEST_ASSERT_TRUE(a.persist);
  /* (f) the backlight-on retry in flight at the deadline: attempt at 100
   * read back 1 at 110 (retry used), the retry pulse at 790 unread at the
   * deadline. One persistent shed, reported once (the lost read-back and the
   * deadline both lead there) */
  for (int hook = 0; hook < 2; hook++) {
    cc_rearm_init(&a);
    TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
    TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 110, 130, 1, true, VHI, true, true, NULL));
    TEST_ASSERT_EQUAL_UINT(1, a.shed_retries);
    TEST_ASSERT_EQUAL_INT64(790, du8_dips(&a, 140, 790, 690, true, NULL));
    TEST_ASSERT_TRUE(a.rb_pending);
    if (hook) TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, 800));
    else TEST_ASSERT_FALSE(cc_rearm_step(&a, 801, true, true, VHI, true, false));
    TEST_ASSERT_TRUE(a.persist);
    TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
    TEST_ASSERT_EQUAL_UINT(1, a.deadlines);
    TEST_ASSERT_FALSE(a.bl_en);
  }
}

/* #3: the normative BL_EN output is cc_du_bl_en (DU5 AND gated DU8). With
 * the store above BUF_LOW the DU5 100 ms quiet window permits BL_EN, but
 * before the first valid status poll BL_EN stays low (the raw field is true
 * at init and must not be used). A stale ISR after a re-arm is a no-op. */
static void test_r10_3_gated_bl_en(void) {
  cc_wake_t w;
  cc_rearm_t a;
  cc_wake_begin(&w, 0, true, CC_BUF_LOW_V);
  cc_rearm_init(&a);
  for (cc_ms_t t = 0; t <= 300; t += 10) {
    cc_wake_poll(&w, t, true, false);
    cc_wake_eval(&w, t);
    TEST_ASSERT_FALSE(cc_rearm_step(&a, t, true, true, VHI, false, false)); /* every poll invalid */
    TEST_ASSERT_FALSE(cc_du_bl_en(&w, &a));
    TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, t + 5));
  }
  TEST_ASSERT_TRUE(w.bl_en); /* DU5 permits */
  TEST_ASSERT_TRUE(a.bl_en); /* the raw field would say high */
  TEST_ASSERT_FALSE(cc_du_bl_en(&w, &a));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 310, true, true, VHI, true, false)); /* first valid poll */
  TEST_ASSERT_TRUE(cc_du_bl_en(&w, &a));
  w.bl_en = false;
  TEST_ASSERT_FALSE(cc_du_bl_en(&w, &a)); /* DU5 still gates it */
  w.bl_en = true;
  /* a stale ISR: the timer armed for 325 by the 310 poll, re-armed by a
   * valid poll at 320 before it ran; the late ISR at 326 changes nothing */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 320, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(cc_rearm_wd_isr(&a, 326));
  TEST_ASSERT_TRUE(cc_du_bl_en(&w, &a));
  TEST_ASSERT_EQUAL_UINT(0, a.wd_events);
  /* a confirmed expiry: the hook returns true and the gated level is low */
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 335));
  TEST_ASSERT_FALSE(cc_du_bl_en(&w, &a));
}

/* Round 11 #3: cc_rearm_step only requests a pulse; a read-back is due only
 * after cc_rearm_pulse_done. An unexecuted request: the next poll is not a
 * read-back (a SHED = 0 there clears nothing), no retry is used, and the
 * request is counted `unexec`; a stale pulse_done after it is refused. */
static void test_r11_3_unexecuted_pulse_no_readback(void) {
  cc_rearm_t a;
  cc_rearm_init(&a);
  for (cc_ms_t t = 0; t < 100; t += 10) TEST_ASSERT_FALSE((cc_rearm_step)(&a, t, true, true, VHI, true, true));
  TEST_ASSERT_TRUE((cc_rearm_step)(&a, 100, true, true, VHI, true, true)); /* request */
  TEST_ASSERT_TRUE(a.pulse_req);
  TEST_ASSERT_FALSE(a.rb_pending);
  TEST_ASSERT_EQUAL_UINT(0, a.pulses);
  /* not executed: the 110 poll reads SHED = 0, which must not clear */
  TEST_ASSERT_TRUE((cc_rearm_step)(&a, 110, true, true, VHI, true, false)); /* dropped, then re-requested */
  TEST_ASSERT_EQUAL_UINT(1, a.unexec);
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_EQUAL_UINT(0, a.retries);
  TEST_ASSERT_EQUAL_UINT(0, a.shed_retries);
  /* executed this time (a low pulse from high): the next poll is the read-back */
  TEST_ASSERT_TRUE(cc_rearm_pulse_done(&a, false));
  TEST_ASSERT_FALSE(cc_rearm_pulse_done(&a, false)); /* only once */
  TEST_ASSERT_TRUE(a.rb_pending);
  TEST_ASSERT_EQUAL_UINT(1, a.pulses);
  TEST_ASSERT_EQUAL_INT64(110, a.last_pulse);
  TEST_ASSERT_FALSE((cc_rearm_step)(&a, 120, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.shed_active);
  TEST_ASSERT_TRUE(cc_rearm_bl_en(&a));
  /* a request dropped by a timer event: pulse_done after it is refused */
  cc_rearm_init(&a);
  for (cc_ms_t t = 0; t < 100; t += 10) TEST_ASSERT_FALSE((cc_rearm_step)(&a, t, true, true, VHI, true, true));
  TEST_ASSERT_TRUE((cc_rearm_step)(&a, 100, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, 115));
  TEST_ASSERT_FALSE(a.pulse_req);
  TEST_ASSERT_FALSE(cc_rearm_pulse_done(&a, false));
  TEST_ASSERT_FALSE(a.rb_pending);
  TEST_ASSERT_EQUAL_UINT(1, a.unexec);
  TEST_ASSERT_FALSE(a.persist); /* nothing pending at the expiry: not persistent */
  /* and at the deadline: the request is dropped, no pulse at T_BL_MAX */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE((cc_rearm_step)(&a, 0, true, false, VHI, true, true)); /* detection, CH1 invalid */
  for (cc_ms_t t = 10; t < 790; t += 10) TEST_ASSERT_FALSE((cc_rearm_step)(&a, t, true, t >= 690, VHI, true, true));
  TEST_ASSERT_TRUE((cc_rearm_step)(&a, 790, true, true, VHI, true, true)); /* 690 + 100 */
  TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, 800));
  TEST_ASSERT_FALSE(cc_rearm_pulse_done(&a, false));
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(0, a.pulses);
}

/* Round 11 #3: admission and polarity. Steady level high (DU5 allows, DU8
 * bl_en): a low pulse, not dark. DU8 dark (watchdog expiry): a high pulse, a
 * dark attempt. A DU5 wake withholding BL_EN: not admitted, the request is
 * dropped at the next poll and no read-back follows. Screen asleep (no wake,
 * persistent shed): admitted, a high pulse. */
static void test_r11_3_pulse_admit_polarity(void) {
  cc_rearm_t a;
  cc_wake_t on = {.active = true, .bl_en = true}, held = {.active = true, .bl_en = false}, asleep = {0};
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_du_pulse_admit(&on, &a)); /* nothing requested */
  for (cc_ms_t t = 0; t < 100; t += 10) TEST_ASSERT_FALSE((cc_rearm_step)(&a, t, true, true, VHI, true, true));
  TEST_ASSERT_TRUE((cc_rearm_step)(&a, 100, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(cc_du_pulse_admit(&on, &a));
  TEST_ASSERT_FALSE(cc_du_pulse_high(&on, &a)); /* steady high: a low pulse */
  TEST_ASSERT_FALSE(cc_du_pulse_admit(&held, &a)); /* DU5 withholding: no pulse */
  TEST_ASSERT_TRUE(cc_du_pulse_admit(&asleep, &a));
  TEST_ASSERT_TRUE(cc_du_pulse_high(&asleep, &a)); /* steady low: a high pulse */
  /* DU5 withholds: the board does not execute; the next poll is no read-back */
  TEST_ASSERT_TRUE((cc_rearm_step)(&a, 110, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.shed_active);
  TEST_ASSERT_FALSE(a.rb_pending);
  TEST_ASSERT_EQUAL_UINT(1, a.unexec);
  /* executed from the steady-low level: a dark attempt; read-back 1 -> persistent once */
  TEST_ASSERT_TRUE(cc_du_pulse_high(&asleep, &a));
  TEST_ASSERT_TRUE(cc_rearm_pulse_done(&a, cc_du_pulse_high(&asleep, &a)));
  TEST_ASSERT_TRUE(a.rb_dark);
  TEST_ASSERT_FALSE((cc_rearm_step)(&a, 120, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_EQUAL_UINT(1, a.persist_events);
  /* persistent: DU8 bl_en false -> a high pulse, admitted asleep */
  cc_ms_t t = 130, req = CC_NEVER;
  for (; t <= 1200 && req == CC_NEVER; t += 10)
    if ((cc_rearm_step)(&a, t, true, true, VHI, true, true)) req = t;
  TEST_ASSERT_EQUAL_INT64(1110, req); /* 1 s after the executed 110 request */
  TEST_ASSERT_TRUE(cc_du_pulse_admit(&asleep, &a));
  TEST_ASSERT_TRUE(cc_du_pulse_high(&asleep, &a));
  TEST_ASSERT_TRUE(cc_du_pulse_high(&on, &a)); /* DU8 holds it low whatever DU5 says */
  TEST_ASSERT_TRUE(cc_rearm_pulse_done(&a, true));
  TEST_ASSERT_FALSE((cc_rearm_step)(&a, 1120, true, true, VHI, true, false));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_TRUE(cc_du_bl_en(&on, &a));
}
/* property (deterministic LCG): random poll gaps (5-40 ms), invalid polls,
 * CH1 dips and plant SHED events, with the ISR and the deadline timer fired
 * at their due times. Invariants (v0.8m-r3): BL_EN / SHED clear rise only
 * at a valid read-back of 0 no more than 15 ms after the pulse; no
 * backlight-on shed outlives T_BL_MAX; no pulse at or after the deadline
 * with the backlight on; BL_EN high implies a valid poll <= 15 ms ago (after
 * the first valid poll) */
static uint32_t du8_lcg;
static uint32_t du8_rand(uint32_t n) {
  du8_lcg = du8_lcg * 1664525u + 1013904223u;
  return (du8_lcg >> 8) % n;
}
static void du8_check_wake(const cc_rearm_t *a, cc_ms_t now, bool ever_ok) {
  if (a->shed_since != CC_NEVER) TEST_ASSERT_TRUE(now - a->shed_since < CC_T_BL_MAX_MS);
  if (a->bl_en && ever_ok) {
    TEST_ASSERT_TRUE(a->last_ok != CC_NEVER);
    TEST_ASSERT_TRUE(now - a->last_ok <= CC_POLL_WD_MS);
  }
  if (!a->shed_active) TEST_ASSERT_TRUE(a->bl_en && !a->persist);
}
static void test_du8_r3_property(void) {
  unsigned clears = 0, wd = 0, dl = 0, pulses = 0, persists = 0;
  for (uint32_t seed = 1; seed <= 8; seed++) {
    du8_lcg = seed * 2654435761u;
    cc_rearm_t a;
    cc_rearm_init(&a);
    bool plant = false, ever_ok = false;
    cc_ms_t t = 0, stall_until = 0;
    for (int i = 0; i < 6000; i++) {
      /* mostly 10 ms polls; some jitter, some missed (16-40 ms gaps) */
      const uint32_t g = du8_rand(1000);
      t += g < 880 ? 10 : g < 930 ? 5 : g < 980 ? 15 : g < 990 ? 14 : g < 995 ? 16 : g < 998 ? 20 : 40;
      /* the timers due before this poll, in time order (a poll at the due
       * time wins the tie: valid at exactly +15 ms; the step applies the
       * deadline itself) */
      for (int ev = 0;; ev++) {
        /* at most the watchdog and the deadline fire between two polls; a
         * hook that does not disarm itself must fail here, not hang */
        TEST_ASSERT_TRUE(ev <= 2);
        const cc_ms_t w = cc_rearm_wd_due(&a), d = cc_rearm_deadline_due(&a);
        const cc_ms_t m = w == CC_NEVER ? d : d == CC_NEVER ? w : (w < d ? w : d);
        if (m == CC_NEVER || m >= t) break;
        const bool bl0 = a.bl_en, sa0 = a.shed_active;
        if (m == d) {
          TEST_ASSERT_TRUE(cc_rearm_deadline_tick(&a, m));
        } else {
          TEST_ASSERT_TRUE(cc_rearm_wd_isr(&a, m));
          wd++;
        }
        TEST_ASSERT_FALSE(a.bl_en);
        TEST_ASSERT_TRUE(a.shed_active);
        TEST_ASSERT_TRUE(!(!bl0 && a.bl_en) && !(sa0 && !a.shed_active));
        du8_check_wake(&a, m, ever_ok);
      }
      if (du8_rand(1000) < 10) plant = true; /* a shed */
      if (du8_rand(1000) < 6) stall_until = t + 500 + (cc_ms_t)du8_rand(2500); /* a stalled bus */
      const bool ok = du8_rand(1000) < 997;
      const bool vn = du8_rand(100) < 80;
      const float v = du8_rand(100) < (t < stall_until ? 25u : 1u) ? 16.80f : VHI;
      const bool bl0 = a.bl_en, sa0 = a.shed_active, rb0 = a.rb_pending;
      const cc_ms_t p0 = a.last_pulse, d0 = cc_rearm_deadline_due(&a);
      const bool fire = cc_rearm_step(&a, t, vn, true, v, ok, plant);
      ever_ok = ever_ok || ok;
      if ((!bl0 && a.bl_en) || (sa0 && !a.shed_active)) {
        /* the only clear: a valid, fresh read-back of SHED = 0 */
        TEST_ASSERT_TRUE(rb0 && ok && !plant);
        TEST_ASSERT_TRUE(t - p0 <= CC_POLL_WD_MS);
        clears++;
      }
      if (fire) {
        TEST_ASSERT_TRUE(a.shed_active && ok);
        if (a.bl_en) TEST_ASSERT_TRUE(d0 == CC_NEVER || t < d0);
        pulses++;
        if (du8_rand(100) < 70) plant = false; /* the pulse clears the latch */
      }
      du8_check_wake(&a, t, ever_ok);
    }
    persists += a.persist_events;
    dl += a.deadlines;
  }
  printf("du8 property: %u clears, %u watchdog, %u deadline, %u pulses, %u persistent\n", clears, wd, dl, pulses,
         persists);
  /* the run exercises every path */
  TEST_ASSERT_TRUE(clears > 50);
  TEST_ASSERT_TRUE(wd > 50);
  TEST_ASSERT_TRUE(dl > 5);
  TEST_ASSERT_TRUE(pulses > 100);
  TEST_ASSERT_TRUE(persists > 5);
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
  RUN_TEST(test_du8_readback);
  RUN_TEST(test_du8_burst_cadence);
  RUN_TEST(test_du8_late_pulse_counted);
  RUN_TEST(test_du8_r1_persistent_shed);
  RUN_TEST(test_du8_r1_retry_budget);
  RUN_TEST(test_du8_r2_stalled_qualification);
  RUN_TEST(test_du8_r2_deadline_readback);
  RUN_TEST(test_du8_r3_wd_boundaries);
  RUN_TEST(test_du8_r3_missed_poll_detection);
  RUN_TEST(test_du8_r3_missed_poll_deadline);
  RUN_TEST(test_du8_r3_missed_poll_readback);
  RUN_TEST(test_du8_r3_stalled_deadline_timer);
  RUN_TEST(test_du8_r3_poll_zero_not_clear);
  RUN_TEST(test_du8_r3_property);
  RUN_TEST(test_r10_1_unread_dark_attempt_persists_once);
  RUN_TEST(test_r10_2_deadline_order);
  RUN_TEST(test_r10_3_gated_bl_en);
  RUN_TEST(test_r11_3_unexecuted_pulse_no_readback);
  RUN_TEST(test_r11_3_pulse_admit_polarity);
  return UNITY_END();
}
