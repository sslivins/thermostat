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
  /* no SHED (or no status) -> no pulse */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 120, true, true, VHI, true, true));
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
  /* failed read-back */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, false));
  TEST_ASSERT_EQUAL_UINT(1, a.retries);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 120, 200, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_EQUAL_INT64(210, du8_run(&a, 210, 210, 1, true, VHI, true, true, NULL)); /* 110 + 100 */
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

/* FW-VBUS-BURST cadence: one burst per 100 ms window qualifies when the
 * 100 ms is bracketed by samples; a gap over 115 ms restarts; no sample
 * after the first never qualifies */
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
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 120, true, true, VHI, true, true));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 130, 210, 0, true, VHI, true, true, NULL));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 220, true, true, VHI, true, true));
  /* the gap is seen without a new sample, too (115 ok, 116 not) */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 116, false, true, VHI, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 117, true, true, VHI, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 216, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 217, true, true, VHI, true, true));
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 115, true, true, VHI, true, true));
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, VHI, true, true));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 116, true, true, VHI, true, true)); /* restarts at 116 */
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 215, true, true, VHI, true, true));
  /* a stale run: samples to 100, then SHED appears at a poll with no new
   * sample; up to 115 ms after the last sample it still counts */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_TRUE(cc_rearm_step(&a, 215, false, true, VHI, true, true));
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 0, 100, 1, true, VHI, true, false, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 216, false, true, VHI, true, true));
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
  /* an unreadable read-back keeps it dark */
  TEST_ASSERT_EQUAL_INT64(2210, du8_run(&a, 1240, 2210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 2220, true, true, VHI, false, false));
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  /* read-back SHED = 0 -> BL_EN raised */
  TEST_ASSERT_EQUAL_INT64(3210, du8_run(&a, 2230, 3210, 1, true, VHI, true, true, NULL));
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
  /* unreadable read-backs: attempt + retry -> persistent */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(100, du8_run(&a, 0, 100, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 110, true, true, VHI, false, false));
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_EQUAL_INT64(210, du8_run(&a, 120, 210, 1, true, VHI, true, true, NULL));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 220, true, true, VHI, false, false));
  TEST_ASSERT_TRUE(a.persist);
  TEST_ASSERT_FALSE(a.bl_en);
  /* persistent: V_bus at 16.90 V -> no attempt, even after 1 s */
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_run(&a, 230, 1500, 1, true, CC_V_BUS_REARM, true, true, NULL));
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
  dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(790, du8_dips(&a, 20, 800, 690, true, &dark));
  TEST_ASSERT_EQUAL_INT64(800, dark);
  TEST_ASSERT_EQUAL_UINT(1, a.pulses);
  TEST_ASSERT_TRUE(a.persist);
  /* same, read-back SHED = 0 at 800: the shed is over, BL_EN stays high */
  cc_rearm_init(&a);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 0, true, true, 16.80f, true, true));
  dark = CC_NEVER;
  TEST_ASSERT_EQUAL_INT64(790, du8_dips(&a, 20, 800, 690, false, &dark));
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 810, true, true, VHI, true, false));
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, dark);
  TEST_ASSERT_FALSE(a.persist);
  TEST_ASSERT_TRUE(a.bl_en);
  TEST_ASSERT_FALSE(cc_rearm_step(&a, 2000, true, true, VHI, true, false));
  TEST_ASSERT_TRUE(a.bl_en);
  /* qualification completes after the deadline (run from 730, 830): the
   * first persistent attempt waits 1 s from the entry (1800) */
  cc_rearm_init(&a);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, du8_dips(&a, 0, 760, 760, true, NULL));
  TEST_ASSERT_EQUAL_INT64(1800, du8_run(&a, 770, 1900, 1, true, VHI, true, true, NULL));
}

/* a pulse that cannot be issued within 150 ms of the qualification end * (LL_SHED unreadable) is still issued and counted late */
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
  return UNITY_END();
}
