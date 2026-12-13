/*
 * Hold-up cell readiness, interface-contract §11c HU1-HU11, HU13, HU14
 * (v0.8l, hw/g2a-parts @ f62f5a9) and firmware/docs/control-spec.md §3.
 * Pure host tests of cc_holdup on the 10 ms poll grid.
 */
#include <math.h>
#include <string.h>

#include "cc/cc_holdup.h"
#include "unity.h"

static cc_hu_t H;
static cc_hu_in_t I;
static cc_hu_out_t O;
static cc_ms_t T;

/* a healthy cell and front end */
void setUp(void) {
  T = 0;
  cc_hu_init(&H, T);
  memset(&I, 0, sizeof(I));
  memset(&O, 0, sizeof(O));
  I.st_ok = true;
  I.scan_ok = true;
  I.v_cell = 2.50f;
  I.v_sup = 2.50f;
  I.pair_dt_us = 200;
}
void tearDown(void) {}

static void poll(void) {
  T += 10;
  I.now = T;
  cc_hu_step(&H, &I, &O);
}
/* every wait is bounded: a mutant that never reaches the condition fails
 * the test instead of hanging the suite (1000 s of polls) */
#define POLL_WHILE(cond)                                                     \
  do {                                                                       \
    for (long g_ = 0; (cond); g_++) {                                        \
      TEST_ASSERT_TRUE_MESSAGE(g_ < 100000L, "bounded wait: " #cond);       \
      poll();                                                                \
    }                                                                        \
  } while (0)
static void run(cc_ms_t ms) {
  const cc_ms_t end = T + ms;
  while (T < end) poll();
}
static bool run_until_ready(cc_ms_t to) {
  const cc_ms_t end = T + to;
  while (T < end) {
    poll();
    if (O.ready) return true;
  }
  return false;
}
static void boot_ready(void) {
  TEST_ASSERT_TRUE(run_until_ready(3000));
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_TRUE(O.admit);
}
/* a MODE = 1 episode of `on` ms followed by `off` ms of MODE = 0 */
static void episode(cc_ms_t on, cc_ms_t off) {
  I.mode = true;
  run(on);
  I.mode = false;
  run(off);
}

/* ---------------- HU1, HU13 (f), HU14: boot ---------------- */
static void test_hu1_boot_not_ready_inhibited_reset_cause(void) {
  TEST_ASSERT_EQUAL(CC_HU_NOT_READY, H.state);
  TEST_ASSERT_TRUE(H.chg_inh);
  TEST_ASSERT_FALSE(H.keep);
  TEST_ASSERT_EQUAL(CC_XC_RESET, H.cause);
  poll();
  TEST_ASSERT_FALSE(O.ready);
  TEST_ASSERT_FALSE(O.admit);
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_XC_RESET, O.cause);
}
/* HU14: each retry is HU5 then HU3, <= 2.3 s to READY; the cause clears on
 * READY. HU3: CHG_INH asserted >= 400 ms, then 3 samples. */
static void test_hu3_boot_sequence_to_ready(void) {
  cc_ms_t inh_rise = CC_NEVER, xc_at = CC_NEVER;
  unsigned samples_after_dwell = 0;
  bool prev_inh = true;
  while (T < 3000 && !O.ready) {
    poll();
    if (O.chg_inh && !prev_inh) inh_rise = T;
    if (H.xc_valid && xc_at == CC_NEVER) xc_at = T;
    /* a sample is taken under the command in force since the last poll */
    if (prev_inh && inh_rise != CC_NEVER && T - inh_rise >= CC_HU_ADMIT_DWELL_MS) samples_after_dwell++;
    prev_inh = O.chg_inh;
  }
  TEST_ASSERT_TRUE(O.ready);
  TEST_ASSERT_TRUE(T <= 2300);
  TEST_ASSERT_TRUE(xc_at != CC_NEVER && xc_at <= inh_rise); /* the cross-check first, Q_CELL closed */
  TEST_ASSERT_TRUE(T - inh_rise >= CC_HU_ADMIT_DWELL_MS + 20); /* dwell, then 3 samples 10 ms apart */
  TEST_ASSERT_EQUAL_UINT(3, samples_after_dwell);
  TEST_ASSERT_EQUAL(CC_XC_NONE, O.cause);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_TRUE(O.admit);
  poll();
  TEST_ASSERT_FALSE(O.chg_inh); /* charging resumes */
}
/* HU3: a valid sample below 2.420 ends the attempt; the next starts 10 s
 * later (HU14 "every <= 10 s"); READY never comes */
static void test_hu3_low_sample_retry_period(void) {
  I.v_cell = I.v_sup = 2.419f; /* the cross-check passes */
  cc_ms_t rises[5];
  unsigned n = 0;
  bool prev = true;
  while (T < 45000 && n < 5) {
    poll();
    TEST_ASSERT_FALSE(O.ready);
    if (O.chg_inh && !prev) rises[n++] = T;
    prev = O.chg_inh;
  }
  TEST_ASSERT_TRUE(n >= 4);
  for (unsigned k = 1; k < n; k++) {
    TEST_ASSERT_TRUE(rises[k] - rises[k - 1] >= CC_HU_RETRY_MS);
    TEST_ASSERT_TRUE(rises[k] - rises[k - 1] <= CC_HU_RETRY_MS + CC_HU_ADMIT_DWELL_MS + 20);
  }
  /* at exactly 2.420 V the cell is READY */
  I.v_cell = I.v_sup = 2.420f;
  TEST_ASSERT_TRUE(run_until_ready(11000));
}
/* HU3: the 3 samples are consecutive; a low third sample restarts */
static void test_hu3_three_consecutive(void) {
  POLL_WHILE(H.phase != CC_HU_PH_ADMIT);
  I.v_cell = 2.43f;
  POLL_WHILE(H.admit_n < 2);
  I.v_cell = 2.41f;
  poll();
  TEST_ASSERT_EQUAL_UINT(0, H.admit_n);
  TEST_ASSERT_FALSE(O.ready);
  TEST_ASSERT_EQUAL(CC_HU_PH_CHARGE, H.phase);
}
/* HU3: no sample counts before 400 ms of CHG_INH */
static void test_hu3_dwell_400ms(void) {
  POLL_WHILE(H.phase != CC_HU_PH_ADMIT);
  const cc_ms_t t0 = H.inh_at;
  while (T - t0 < CC_HU_ADMIT_DWELL_MS - 10) {
    poll();
    TEST_ASSERT_EQUAL_UINT(0, H.admit_n);
  }
  poll();
  TEST_ASSERT_EQUAL_UINT(1, H.admit_n);
}
/* HU3: READY needs a valid HU5 cross-check too */
static void test_hu3_needs_cross_check(void) {
  I.v_sup = I.v_cell + 0.07f;
  for (int i = 0; i < 3000; i++) {
    poll();
    TEST_ASSERT_FALSE(O.ready);
    TEST_ASSERT_FALSE(O.admit);
  }
  TEST_ASSERT_EQUAL(CC_XC_FAIL, O.cause);
}

/* ---------------- HU3 round 9 #3 ---------------- */
/* Round 9 #3: the cross-check expires during admission (a MODE episode,
 * HU5 (a)) while a degraded session blocks the refresh: no promotion, no
 * keep, no admit, the fault is not cleared. READY comes only after the
 * block clears, a refresh, and a new admission. */
static void test_r9_3_expiry_in_admission_degraded(void) {
  POLL_WHILE(H.phase != CC_HU_PH_ADMIT);
  TEST_ASSERT_TRUE(H.xc_valid);
  I.degraded = true;
  I.mode = true; /* HU5 (a): the cross-check expires */
  poll();
  I.mode = false;
  TEST_ASSERT_FALSE(H.xc_valid);
  for (int i = 0; i < 2000; i++) { /* 20 s: the HU13 deadline passes too */
    poll();
    TEST_ASSERT_FALSE(O.ready);
    TEST_ASSERT_FALSE(O.keep);
    TEST_ASSERT_FALSE(O.admit);
    TEST_ASSERT_NOT_EQUAL(CC_XC_NONE, O.cause);
    TEST_ASSERT_NOT_EQUAL(CC_HU_PH_ADMIT, H.phase);
    TEST_ASSERT_EQUAL_UINT(0, H.admit_n);
  }
  TEST_ASSERT_EQUAL(CC_XC_BLOCKED_INH, O.cause);
  I.degraded = false;
  TEST_ASSERT_TRUE(run_until_ready(3000));
  TEST_ASSERT_TRUE(H.xc_valid);
  TEST_ASSERT_TRUE(O.admit);
  TEST_ASSERT_EQUAL(CC_XC_NONE, O.cause);
}
/* Round 9 #3: a scan error or failed status read between qualifying
 * samples resets the consecutive count; READY needs 3 more after it */
static void r9_bad_read_between(bool status_fail) {
  POLL_WHILE(H.phase != CC_HU_PH_ADMIT);
  POLL_WHILE(H.admit_n < 2);
  if (status_fail) I.st_ok = false;
  else I.scan_ok = false;
  poll();
  I.st_ok = I.scan_ok = true;
  TEST_ASSERT_EQUAL_UINT(0, H.admit_n);
  TEST_ASSERT_FALSE(O.ready);
  POLL_WHILE(H.admit_n == 0); /* MODE = 0 re-qualifies after a failed status read */
  TEST_ASSERT_EQUAL_UINT(1, H.admit_n);
  TEST_ASSERT_FALSE(O.ready);
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_FALSE(O.admit);
  TEST_ASSERT_EQUAL(CC_XC_RESET, O.cause);
  poll();
  TEST_ASSERT_FALSE(O.ready);
  poll();
  TEST_ASSERT_TRUE(O.ready);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_TRUE(O.admit);
  TEST_ASSERT_EQUAL(CC_XC_NONE, O.cause);
}
static void test_r9_3_scan_error_between_samples(void) { r9_bad_read_between(false); }
static void test_r9_3_status_fail_between_samples(void) { r9_bad_read_between(true); }

/* ---------------- HU4, HU6: running samples ---------------- */
static void test_hu4_floor_opens(void) {
  boot_ready();
  I.v_cell = 2.338f; /* at the floor: not below */
  run(200);
  TEST_ASSERT_TRUE(O.keep);
  I.v_cell = 2.337f;
  poll();
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_FALSE(O.ready);
  TEST_ASSERT_FALSE(O.admit);
  TEST_ASSERT_EQUAL(CC_HU_OPEN_FLOOR, H.open_rule);
  /* existing outputs stay open until the next READY (HU14) */
  I.v_cell = 2.50f;
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_TRUE(run_until_ready(12000));
  TEST_ASSERT_TRUE(O.keep);
}
static void hu6_range(float v) {
  setUp();
  boot_ready();
  I.v_cell = v;
  poll();
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_HU_OPEN_RANGE, H.open_rule);
}
static void test_hu6_range_invalid_opens(void) {
  hu6_range(2.64f);
  hu6_range(-0.01f);
  setUp();
  boot_ready();
  I.v_cell = 2.63f; /* in range, at the top */
  run(100);
  TEST_ASSERT_TRUE(O.keep);
}
/* HU6: no valid sample for > 10 s with MODE = 0 */
static void test_hu6_stale_opens_after_10s(void) {
  boot_ready();
  const cc_ms_t t0 = T; /* last valid sample */
  I.scan_ok = false;
  while (T - t0 < CC_HU_STALE_MS) {
    poll();
    TEST_ASSERT_TRUE(O.keep);
  }
  poll(); /* > 10 s */
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_HU_OPEN_STALE, H.open_rule);
}
/* fail-safe: a 165 read that keeps failing is not MODE = 1 (control-spec
 * §3.3); a non-finite CH10 reading is no sample */
static void test_hu6_stale_on_status_read_failure(void) {
  boot_ready();
  I.st_ok = false;
  run(CC_HU_STALE_MS);
  TEST_ASSERT_TRUE(O.keep);
  run(20);
  TEST_ASSERT_FALSE(O.keep);
  setUp();
  boot_ready();
  I.v_cell = NAN;
  run(CC_HU_STALE_MS + 20);
  TEST_ASSERT_FALSE(O.keep);
}
/* HU6: MODE = 1 holds the stale clock (MODE-invalid samples, state kept;
 * HU13 governs a long episode) */
static void test_hu6_mode1_not_stale(void) {
  boot_ready();
  I.mode = true;
  I.v_cell = 0.5f; /* the boost runs from the cell: MODE-invalid */
  run(5000);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_EQUAL(CC_HU_OPEN_NONE, H.open_rule);
  /* the stale clock restarts at the episode's end, not the last sample */
  I.mode = false;
  I.scan_ok = false;
  run(CC_HU_STALE_MS - 100);
  TEST_ASSERT_NOT_EQUAL(CC_HU_OPEN_STALE, H.open_rule);
}

/* ---------------- HU2: MODE settling ---------------- */
static void test_hu2_mode_invalid_100ms(void) {
  boot_ready();
  I.mode = true;
  I.v_cell = 1.0f;
  run(300);
  TEST_ASSERT_TRUE(O.keep);
  I.mode = false;
  poll(); /* t0: the first read of MODE = 0 */
  run(90); /* < 100 ms after MODE = 0: still MODE-invalid */
  TEST_ASSERT_TRUE(O.keep);
  poll(); /* t0 + 100 ms */
  TEST_ASSERT_FALSE(O.keep); /* the first valid sample decides (HU4) */
  TEST_ASSERT_EQUAL(CC_HU_OPEN_FLOOR, H.open_rule);
}
/* a failed status read restarts the 100 ms qualification */
static void test_hu2_status_fail_restarts_settle(void) {
  boot_ready();
  episode(200, 50);
  I.st_ok = false;
  poll();
  I.st_ok = true;
  I.v_cell = 1.0f;
  poll(); /* t1: the first successful read again */
  run(90);
  TEST_ASSERT_TRUE(O.keep);
  poll(); /* t1 + 100 ms */
  TEST_ASSERT_FALSE(O.keep);
}

/* ---------------- HU7 ---------------- */
static void test_hu7_second_episode_before_valid_opens(void) {
  boot_ready();
  episode(200, 50); /* no valid sample (< 100 ms) */
  TEST_ASSERT_TRUE(O.keep);
  I.mode = true;
  poll(); /* the second episode's start */
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_HU_OPEN_MODE, H.open_rule);
}
static void test_hu7_valid_between_episodes_keeps(void) {
  boot_ready();
  episode(200, 110); /* a valid sample at 100 ms */
  I.mode = true;
  poll();
  TEST_ASSERT_TRUE(O.keep);
  I.mode = false;
  run(500);
  TEST_ASSERT_TRUE(O.keep);
}

/* ---------------- HU5, HU8, HU13 ---------------- */
/* (a) MODE = 1 expiry, the refresh passes within 10 s: no action */
static void test_hu13_a_refresh_after_mode(void) {
  boot_ready();
  const cc_ms_t xc0 = H.xc_at;
  I.mode = true;
  poll();
  TEST_ASSERT_FALSE(H.xc_valid);
  TEST_ASSERT_EQUAL_INT64(T, H.origin);
  TEST_ASSERT_FALSE(O.admit); /* no new call without a valid cross-check */
  run(300);
  I.mode = false;
  run(200);
  TEST_ASSERT_TRUE(H.xc_valid); /* HU8: well inside 10 s */
  TEST_ASSERT_TRUE(H.xc_at > xc0);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, H.origin);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_TRUE(O.admit);
}
/* (b) repeated episodes: the origin does not move; open at origin + 10 s
 * with XC_EXPIRED (HU7 may open earlier; the cause is HU13's) */
static void test_hu13_b_origin_fixed(void) {
  boot_ready();
  I.mode = true;
  poll();
  const cc_ms_t origin = H.origin;
  I.mode = false;
  while (T - origin < CC_HU_XC_DEADLINE_MS - 300) {
    episode(200, 50);
    TEST_ASSERT_EQUAL_INT64(origin, H.origin);
    TEST_ASSERT_NOT_EQUAL(CC_XC_EXPIRED, H.cause);
  }
  I.mode = true;
  while (T - origin < CC_HU_XC_DEADLINE_MS - 10) {
    poll();
    TEST_ASSERT_NOT_EQUAL(CC_XC_EXPIRED, H.cause);
  }
  poll();
  TEST_ASSERT_EQUAL(CC_XC_EXPIRED, O.cause);
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_FALSE(O.ready);
}
/* (c) the 600 s age expiry refreshes at once (Q_CELL closed) */
static void test_hu13_c_age_refresh(void) {
  boot_ready();
  const cc_ms_t xc0 = H.xc_at;
  run(CC_HU_XC_AGE_MS + 1000);
  TEST_ASSERT_TRUE(H.xc_valid);
  TEST_ASSERT_TRUE(H.xc_at >= xc0 + CC_HU_XC_AGE_MS);
  TEST_ASSERT_TRUE(H.xc_at <= xc0 + CC_HU_XC_AGE_MS + 1000);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_TRUE(O.ready);
}
/* (d) a failed refresh opens at once, XC_FAIL; the retry waits 10 s */
static void test_hu13_d_fail_opens_at_once(void) {
  boot_ready();
  episode(200, 0);
  const cc_ms_t origin = H.origin;
  I.v_sup = I.v_cell + 0.07f;
  while (O.keep && T - origin < 2000) poll();
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_TRUE(T - origin < 1000); /* at once, not at origin + 10 s */
  TEST_ASSERT_EQUAL(CC_XC_FAIL, O.cause);
  const cc_ms_t t_fail = T;
  I.v_sup = I.v_cell;
  while (T - t_fail < CC_HU_RETRY_MS - 10) {
    poll();
    TEST_ASSERT_FALSE(H.xc_valid);
  }
  TEST_ASSERT_TRUE(run_until_ready(3000)); /* HU14: retry <= 10 s, READY <= 2.3 s after */
  TEST_ASSERT_EQUAL(CC_XC_NONE, O.cause);
  TEST_ASSERT_TRUE(O.keep);
}
/* one retry: a failed attempt followed by a passing one is no failure */
static void test_hu5_one_retry_passes(void) {
  boot_ready();
  episode(200, 0);
  I.v_sup = I.v_cell + 0.07f;
  POLL_WHILE(H.xc_fails == 0);
  const cc_ms_t t1 = T;
  I.v_sup = I.v_cell;
  POLL_WHILE(!H.xc_valid);
  TEST_ASSERT_TRUE(T - t1 >= CC_HU_XC_RETRY_GAP_MS);
  TEST_ASSERT_TRUE(T - t1 <= CC_HU_XC_RETRY_MAX_MS);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_EQUAL(CC_XC_NONE, O.cause);
}
/* HU5 "one retry": the second failed attempt is the failed refresh (not a
 * third), and it is the retry RETRY_GAP after the first */
static void test_hu5_second_attempt_is_the_failure(void) {
  boot_ready();
  episode(200, 0);
  I.v_sup = I.v_cell + 0.07f;
  POLL_WHILE(H.xc_fails == 0);
  const cc_ms_t t1 = T;
  TEST_ASSERT_TRUE(O.keep); /* one failed attempt opens nothing */
  POLL_WHILE(O.keep);
  TEST_ASSERT_EQUAL(CC_XC_FAIL, O.cause);
  TEST_ASSERT_TRUE(T - t1 >= CC_HU_XC_RETRY_GAP_MS);
  TEST_ASSERT_TRUE(T - t1 <= CC_HU_XC_RETRY_GAP_MS + 10); /* the next attempt, not a later one */
}
/* HU5 "one retry within <= 1 s": a failure whose retry could not run within
 * 1 s (Q_CELL held open by a shed) starts a fresh attempt pair */
static void test_hu5_retry_window_lapses(void) {
  boot_ready();
  episode(200, 0);
  I.v_sup = I.v_cell + 0.07f;
  POLL_WHILE(H.xc_fails == 0);
  I.shed = true; /* Q_CELL open: no attempt */
  run(CC_HU_XC_RETRY_MAX_MS + 200);
  I.shed = false;
  run(CC_HU_XC_SETTLE_MS + 20); /* one attempt after the settle, still failing */
  TEST_ASSERT_EQUAL(1, H.xc_fails);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_NOT_EQUAL(CC_XC_FAIL, O.cause);
  I.v_sup = I.v_cell; /* the retry of the fresh pair passes */
  POLL_WHILE(!H.xc_valid);
  TEST_ASSERT_TRUE(O.keep);
}
/* the acquisition limits: |delta| <= 60 mV, pair <= 1 ms, both in range,
 * a scan error counts as a failed attempt */
static void xc_case(float dv, uint32_t dt_us, float v_sup_abs, bool scan_ok, bool pass) {
  setUp();
  boot_ready();
  episode(200, 0);
  I.v_sup = v_sup_abs > 0 ? v_sup_abs : I.v_cell + dv;
  I.pair_dt_us = dt_us;
  I.scan_ok = scan_ok;
  run(400);
  TEST_ASSERT_EQUAL_MESSAGE(pass, H.xc_valid, "xc");
  TEST_ASSERT_EQUAL_MESSAGE(pass, O.keep, "keep");
  if (!pass) TEST_ASSERT_EQUAL(CC_XC_FAIL, O.cause);
}
static void test_hu5_acquisition_limits(void) {
  xc_case(0.059f, 200, 0, true, true);
  xc_case(-0.059f, 200, 0, true, true);
  xc_case(0.062f, 200, 0, true, false);
  xc_case(-0.062f, 200, 0, true, false);
  xc_case(0.0f, 1000, 0, true, true);
  xc_case(0.0f, 1001, 0, true, false);
  xc_case(0.0f, 200, 2.64f, true, false);
  xc_case(0.0f, 200, 0, false, false);
}
/* CH2 out of range fails the cross-check even when |delta| <= 60 mV */
static void test_hu5_vsup_range_alone(void) {
  boot_ready();
  episode(200, 0);
  I.v_cell = 2.62f;
  I.v_sup = 2.64f; /* delta 20 mV, CH2 above 2.63 V */
  run(400);
  TEST_ASSERT_FALSE(H.xc_valid);
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_XC_FAIL, O.cause);
}
/* (e) CHG_INH held by HU11 low-line blocks the refresh: open at origin +
 * 10 s with XC_BLOCKED_INH; recovery when NOT_READY releases it (HU11) */
static void test_hu13_e_low_line_blocks(void) {
  boot_ready();
  I.low_line = true;
  poll();
  TEST_ASSERT_TRUE(O.chg_inh); /* HU11: held while READY */
  episode(200, 0);
  const cc_ms_t origin = H.origin;
  while (T - origin < CC_HU_XC_DEADLINE_MS - 10) {
    poll();
    TEST_ASSERT_TRUE(O.keep);
    TEST_ASSERT_FALSE(H.xc_valid);
  }
  poll();
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_XC_BLOCKED_INH, O.cause);
  /* HU11: released while NOT_READY, so the retry runs with low-line on */
  TEST_ASSERT_TRUE(run_until_ready(3000));
  TEST_ASSERT_EQUAL(CC_XC_NONE, O.cause);
}
/* (e) degraded-awake blocks until the session ends; no READY admission
 * returns outputs during it (DU2) */
static void test_hu13_e_degraded_blocks(void) {
  boot_ready();
  I.degraded = true;
  poll();
  TEST_ASSERT_TRUE(O.chg_inh);
  TEST_ASSERT_FALSE(O.admit); /* HU9: no new call */
  TEST_ASSERT_TRUE(O.keep);   /* existing calls stay */
  episode(200, 0);
  const cc_ms_t origin = H.origin;
  run(CC_HU_XC_DEADLINE_MS - 200);
  TEST_ASSERT_TRUE(O.keep);
  run(CC_HU_XC_DEADLINE_MS);
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_EQUAL(CC_XC_BLOCKED_INH, O.cause);
  TEST_ASSERT_TRUE(T - origin >= CC_HU_XC_DEADLINE_MS);
  run(20000);
  TEST_ASSERT_FALSE(O.admit);
  TEST_ASSERT_FALSE(O.keep);
  TEST_ASSERT_TRUE(O.chg_inh);
  I.degraded = false; /* the session ends: automatic retry */
  TEST_ASSERT_TRUE(run_until_ready(3000));
  TEST_ASSERT_TRUE(O.admit);
}
/* (e) a hardware LL_SHED blocks too */
static void test_hu13_e_shed_blocks(void) {
  boot_ready();
  I.shed = true;
  episode(200, 0);
  const cc_ms_t origin = H.origin;
  while (O.keep && T - origin < 20000) poll();
  TEST_ASSERT_TRUE(T - origin >= CC_HU_XC_DEADLINE_MS);
  TEST_ASSERT_EQUAL(CC_XC_BLOCKED_INH, O.cause);
}

/* ---------------- HU9 ---------------- */
static void test_hu9_degraded_overlay(void) {
  boot_ready();
  I.degraded = true;
  run(100);
  TEST_ASSERT_TRUE(O.ready);
  TEST_ASSERT_TRUE(O.keep);
  TEST_ASSERT_FALSE(O.admit);
  TEST_ASSERT_TRUE(O.chg_inh);
  I.degraded = false;
  poll();
  TEST_ASSERT_TRUE(O.admit);
}

/* ---------------- HU10 ---------------- */
static void test_hu10_availability_period(void) {
  boot_ready();
  cc_ms_t last = H.avail_at;
  unsigned n = 0;
  while (T < 120000) {
    poll();
    if (H.avail_at != last) {
      TEST_ASSERT_TRUE(H.avail_at - last <= CC_HU_AVAIL_PERIOD_MS);
      TEST_ASSERT_TRUE(H.avail_at - last >= CC_HU_AVAIL_START_MS);
      last = H.avail_at;
      n++;
    }
    TEST_ASSERT_TRUE(O.ready);
  }
  TEST_ASSERT_TRUE(n >= 11);
}
/* a low availability sample: NOT_READY (no new call); existing calls
 * follow HU4 (kept above 2.338 V) */
static void test_hu10_low_availability(void) {
  boot_ready();
  I.v_cell = 2.40f;
  const cc_ms_t a0 = H.avail_at;
  POLL_WHILE(H.avail_at == a0);
  TEST_ASSERT_FALSE(O.ready);
  TEST_ASSERT_FALSE(O.admit);
  TEST_ASSERT_TRUE(O.keep);
  I.v_cell = 2.45f;
  TEST_ASSERT_TRUE(run_until_ready(CC_HU_RETRY_MS + 1000));
}

/* ---------------- HU11 ---------------- */
static cc_ll_t L;
static cc_ms_t LT;
static bool ll(float v) {
  LT += 100;
  return cc_ll_step(&L, LT, true, v);
}
static void test_hu11_enter_exit(void) {
  cc_ll_init(&L);
  LT = 0;
  for (int i = 0; i < 20; i++) TEST_ASSERT_FALSE(ll(17.0f)); /* not below */
  for (int i = 0; i < 9; i++) TEST_ASSERT_FALSE(ll(16.9f));  /* 900 ms */
  TEST_ASSERT_TRUE(ll(16.9f));                               /* 1 s */
  for (int i = 0; i < 200; i++) TEST_ASSERT_TRUE(ll(17.4f)); /* not above */
  for (int i = 0; i < 99; i++) TEST_ASSERT_TRUE(ll(17.5f));
  TEST_ASSERT_FALSE(ll(17.5f)); /* 10 s */
}
static void test_hu11_run_restarts(void) {
  cc_ll_init(&L);
  LT = 0;
  for (int i = 0; i < 9; i++) ll(16.0f);
  TEST_ASSERT_FALSE(ll(17.2f)); /* the run breaks */
  for (int i = 0; i < 9; i++) TEST_ASSERT_FALSE(ll(16.0f));
  LT += 100;
  TEST_ASSERT_FALSE(cc_ll_step(&L, LT, false, 16.0f)); /* an invalid valley breaks it too */
  for (int i = 0; i < 9; i++) TEST_ASSERT_FALSE(ll(16.0f));
  TEST_ASSERT_TRUE(ll(16.0f));
  for (int i = 0; i < 50; i++) ll(18.0f);
  LT += 100;
  TEST_ASSERT_TRUE(cc_ll_step(&L, LT, false, NAN)); /* state kept */
  for (int i = 0; i < 99; i++) TEST_ASSERT_TRUE(ll(18.0f));
  TEST_ASSERT_FALSE(ll(18.0f));
}
/* HU11 CHG_INH: held while READY, released while NOT_READY, held in degraded */
static void test_hu11_chg_inh_precedence(void) {
  I.low_line = true;
  run(50);
  TEST_ASSERT_FALSE(O.chg_inh); /* NOT_READY: released (the cross-check runs) */
  TEST_ASSERT_TRUE(run_until_ready(3000));
  poll();
  TEST_ASSERT_TRUE(O.chg_inh); /* READY: held */
  setUp();
  I.low_line = true;
  I.degraded = true;
  run(500);
  TEST_ASSERT_TRUE(O.chg_inh); /* degraded-awake: held while NOT_READY too */
  TEST_ASSERT_FALSE(H.xc_valid);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_hu1_boot_not_ready_inhibited_reset_cause);
  RUN_TEST(test_hu3_boot_sequence_to_ready);
  RUN_TEST(test_hu3_low_sample_retry_period);
  RUN_TEST(test_hu3_three_consecutive);
  RUN_TEST(test_hu3_dwell_400ms);
  RUN_TEST(test_hu3_needs_cross_check);
  RUN_TEST(test_r9_3_expiry_in_admission_degraded);
  RUN_TEST(test_r9_3_scan_error_between_samples);
  RUN_TEST(test_r9_3_status_fail_between_samples);
  RUN_TEST(test_hu4_floor_opens);
  RUN_TEST(test_hu6_range_invalid_opens);
  RUN_TEST(test_hu6_stale_opens_after_10s);
  RUN_TEST(test_hu6_stale_on_status_read_failure);
  RUN_TEST(test_hu6_mode1_not_stale);
  RUN_TEST(test_hu2_mode_invalid_100ms);
  RUN_TEST(test_hu2_status_fail_restarts_settle);
  RUN_TEST(test_hu7_second_episode_before_valid_opens);
  RUN_TEST(test_hu7_valid_between_episodes_keeps);
  RUN_TEST(test_hu13_a_refresh_after_mode);
  RUN_TEST(test_hu13_b_origin_fixed);
  RUN_TEST(test_hu13_c_age_refresh);
  RUN_TEST(test_hu13_d_fail_opens_at_once);
  RUN_TEST(test_hu5_one_retry_passes);
  RUN_TEST(test_hu5_second_attempt_is_the_failure);
  RUN_TEST(test_hu5_retry_window_lapses);
  RUN_TEST(test_hu5_acquisition_limits);
  RUN_TEST(test_hu5_vsup_range_alone);
  RUN_TEST(test_hu13_e_low_line_blocks);
  RUN_TEST(test_hu13_e_degraded_blocks);
  RUN_TEST(test_hu13_e_shed_blocks);
  RUN_TEST(test_hu9_degraded_overlay);
  RUN_TEST(test_hu10_availability_period);
  RUN_TEST(test_hu10_low_availability);
  RUN_TEST(test_hu11_enter_exit);
  RUN_TEST(test_hu11_run_restarts);
  RUN_TEST(test_hu11_chg_inh_precedence);
  return UNITY_END();
}
