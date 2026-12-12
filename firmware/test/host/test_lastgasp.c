/* Last-gasp admission math and sequencer (§2.4; power v7.5 §3.2). */
#include <math.h>
#include <string.h>

#include "control_core.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

/* Worked example: V0_meas 2.300 (V0_hi 2.321), C_est 9.878 F -> C_low 8.98 F -> V_STOP ~1.939 V. */
static void test_vstop_worked_example(void) {
  cc_lg_params_t p;
  cc_lg_params(true, 2.300f, 8.98f * 1.1f, 25.0f, true, &p);
  TEST_ASSERT_FLOAT_WITHIN(0.0005f, 2.321f, p.v0_hi);
  TEST_ASSERT_FLOAT_WITHIN(0.005f, 8.98f, p.c_low);
  TEST_ASSERT_FLOAT_WITHIN(0.002f, 1.939f, p.v_stop);
  /* C_est 9.878 F is below the 10.0 F F_HOLDUP_DEGRADED threshold: admission only */
  TEST_ASSERT_FALSE(p.guaranteed);
  cc_lg_params(true, 2.300f, 10.0f, 25.0f, true, &p);
  TEST_ASSERT_TRUE(p.guaranteed);
}

/* Ring invalid: V0_hi = 2.55 V (charger max), C_low 8.2 F -> V_STOP ~2.011 V; never guaranteed. */
static void test_vstop_no_history(void) {
  cc_lg_params_t p;
  cc_lg_params(false, 0.0f, 8.2f * 1.1f, 25.0f, true, &p);
  TEST_ASSERT_FLOAT_WITHIN(0.0005f, 2.55f, p.v0_hi);
  TEST_ASSERT_FLOAT_WITHIN(0.002f, 2.011f, p.v_stop);
  TEST_ASSERT_FALSE(p.guaranteed);
}

/* Q-E17 (#3): V_STOP's energy term is 0.16 J for option E, an independent
 * restatement of power v7.5 §3.2 with E_lb = 0.16 (not the 0.15 J constant). */
static void test_vstop_e_lb_016(void) {
  const float vm = 1.75f, v0 = 2.321f, cl = 8.98f;
  const float vreq = sqrtf(vm * vm + 0.25f * (v0 * v0 - vm * vm));
  cc_lg_params_t p;
  cc_lg_params(true, 2.300f, cl * 1.1f, 25.0f, true, &p);
  TEST_ASSERT_FLOAT_WITHIN(2e-5f, 0.16f / (cl * vm), p.v_stop - p.v_req - 0.020f);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, vreq + 0.020f + 0.16f / (cl * vm), p.v_stop);
}

static void test_cold_and_degraded(void) {
  cc_lg_params_t warm, cold;
  cc_lg_params(true, 2.3f, 12.0f, 25.0f, true, &warm);
  cc_lg_params(true, 2.3f, 12.0f, 4.9f, true, &cold);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, warm.c_low * 0.95f, cold.c_low);
  TEST_ASSERT_TRUE(cold.v_stop > warm.v_stop);
  cc_lg_params_t deg;
  cc_lg_params(true, 2.3f, 9.9f, 25.0f, true, &deg);
  TEST_ASSERT_FALSE(deg.guaranteed);
  cc_lg_params(true, 2.3f, 12.0f, 25.0f, false, &deg);
  TEST_ASSERT_FALSE(deg.guaranteed);
}

static void test_vring(void) {
  cc_vring_t r;
  cc_vring_init(&r);
  for (int i = 0; i < 5; i++) cc_vring_push(&r, 2.30f + 0.001f * (float)i, true);
  TEST_ASSERT_FALSE(cc_vring_valid(&r));
  cc_vring_push(&r, 2.31f, true);
  TEST_ASSERT_TRUE(cc_vring_valid(&r));
  float v0;
  TEST_ASSERT_TRUE(cc_vring_v0(&r, &v0));
  /* 50-60 ms before the edge; round 3 F9: max of slots 4 and 5 */
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 2.301f, v0);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 2.31f, cc_vring_max50(&r));
  cc_vring_push(&r, 2.2f, false);
  TEST_ASSERT_FALSE(cc_vring_valid(&r));
}

static cc_lg_in_t lg_in(float v) {
  cc_lg_in_t in;
  memset(&in, 0, sizeof(in));
  in.v_max50 = v;
  return in;
}

/* Guaranteed: persist always admitted; HA only with an open session; then release. */
static void test_sequence_guaranteed(void) {
  cc_lg_params_t p;
  cc_lg_params(true, 2.40f, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 1000);
  cc_lg_in_t in = lg_in(2.40f);
  in.flash_busy = true;
  TEST_ASSERT_EQUAL(CC_LGA_NONE, cc_lg_step(&lg, 1010, &in));
  in.flash_busy = false;
  TEST_ASSERT_EQUAL(CC_LGA_START_PERSIST, cc_lg_step(&lg, 1020, &in));
  in.persist_busy = true;
  TEST_ASSERT_EQUAL(CC_LGA_NONE, cc_lg_step(&lg, 1030, &in));
  in.persist_busy = false;
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 1200, &in));
  TEST_ASSERT_TRUE(lg.persist_done);
  TEST_ASSERT_FALSE(lg.ha_attempted);
  TEST_ASSERT_EQUAL(CC_LG_STEP_DONE, lg.step);
  TEST_ASSERT_EQUAL_INT64(1200, lg.t_released);
  TEST_ASSERT_EQUAL(CC_LGA_NONE, cc_lg_step(&lg, 1300, &in));
}

/* Not guaranteed and no energy: nothing admitted, release at once. */
static void test_sequence_starved(void) {
  cc_lg_params_t p;
  cc_lg_params(false, 0, 9.0f, 25.0f, false, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_lg_in_t in = lg_in(p.v_stop + 0.05f);
  in.ha_session_open = true;
  in.ntfy_enabled = true;
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 10, &in));
  TEST_ASSERT_FALSE(lg.persist_admitted);
  TEST_ASSERT_FALSE(lg.ha_admitted);
  TEST_ASSERT_FALSE(lg.ntfy_admitted);
}

/* HA in flight: V_MAX50 below V_STOP stops early and releases. */
static void test_ha_stop_early(void) {
  cc_lg_params_t p;
  cc_lg_params(true, 2.40f, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_lg_in_t in = lg_in(2.40f);
  in.ha_session_open = true;
  in.ha_busy = true;
  TEST_ASSERT_EQUAL(CC_LGA_START_PERSIST, cc_lg_step(&lg, 0, &in));
  TEST_ASSERT_EQUAL(CC_LGA_START_HA, cc_lg_step(&lg, 10, &in));
  TEST_ASSERT_EQUAL(CC_LGA_NONE, cc_lg_step(&lg, 20, &in));
  in.v_max50 = p.v_stop - 0.001f;
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 30, &in));
  TEST_ASSERT_TRUE(lg.stop_early);
}

/* HA budget 0.8 s: a hung session does not hold the cell. */
static void test_ha_budget(void) {
  cc_lg_params_t p;
  cc_lg_params(true, 2.40f, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_lg_in_t in = lg_in(2.40f);
  in.ha_session_open = true;
  in.ha_busy = true;
  cc_lg_step(&lg, 0, &in);
  cc_lg_step(&lg, 0, &in);
  TEST_ASSERT_EQUAL(CC_LGA_NONE, cc_lg_step(&lg, 799, &in));
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 800, &in));
}

/* Shutdown record: pages only; a record cut between pages fails its CRC. */
typedef struct {
  uint8_t sector[CC_LG_REC_MAX];
  cc_ms_t t;
  cc_ms_t per_page;
  int fail_at;
} flash_t;
static int pg_write(void *ctx, unsigned page, const void *d, size_t n) {
  flash_t *f = (flash_t *)ctx;
  if ((int)page == f->fail_at) return -1;
  memcpy(f->sector + page * CC_LG_PAGE, d, n);
  f->t += f->per_page;
  return 0;
}
static cc_ms_t pg_now(void *ctx) { return ((flash_t *)ctx)->t; }

static void test_persist_record(void) {
  uint8_t payload[300];
  for (int i = 0; i < 300; i++) payload[i] = (uint8_t)i;
  cc_lg_params_t p;
  cc_lg_params(true, 2.40f, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  flash_t f;

  memset(&f, 0xFF, sizeof(f.sector));
  f.t = 0;
  f.per_page = 5;
  f.fail_at = -1;
  cc_lg_begin(&lg, &p, 0);
  lg.step = CC_LG_STEP_PERSIST;
  lg.t_step = 0;
  TEST_ASSERT_EQUAL_UINT(5, cc_lg_persist_record(&lg, &f, pg_now, pg_write, payload, sizeof(payload)));
  TEST_ASSERT_FALSE(lg.persist_abandoned);
  TEST_ASSERT_TRUE(cc_lg_record_valid(f.sector, sizeof(f.sector)));

  /* over the 0.3 s budget: abandoned between pages, record invalid */
  memset(f.sector, 0xFF, sizeof(f.sector));
  f.t = 0;
  f.per_page = 120;
  cc_lg_begin(&lg, &p, 0);
  lg.step = CC_LG_STEP_PERSIST;
  lg.t_step = 0;
  TEST_ASSERT_EQUAL_UINT(3, cc_lg_persist_record(&lg, &f, pg_now, pg_write, payload, sizeof(payload)));
  TEST_ASSERT_TRUE(lg.persist_abandoned);
  TEST_ASSERT_FALSE(cc_lg_record_valid(f.sector, sizeof(f.sector)));
}

/* ---- Review round 4 #7: V_MAX50 uses valid, finite live samples only ---- */
static void test_r4_f7_max50_empty_and_all_invalid(void) {
  cc_vring_t r;
  cc_vring_init(&r);
  TEST_ASSERT_TRUE(isnan(cc_vring_max50(&r))); /* empty: no -INFINITY */
  for (int i = 0; i < 6; i++) cc_vring_push(&r, 3.0f, false);
  TEST_ASSERT_TRUE(isnan(cc_vring_max50(&r))); /* flagged-invalid high samples ignored */
}
static void test_r4_f7_max50_flagged_high_nonfinite(void) {
  cc_vring_t r;
  cc_vring_init(&r);
  cc_vring_push(&r, 1.80f, true);
  cc_vring_push(&r, 2.60f, false); /* flagged invalid, high */
  cc_vring_push(&r, INFINITY, true);
  cc_vring_push(&r, NAN, true);
  cc_vring_push(&r, 1.70f, true);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 1.80f, cc_vring_max50(&r));
}
/* No valid live sample, ring history valid (guaranteed): the flash
 * completion keeps its order, the guaranteed persist runs, no HA/ntfy. */
static void test_r4_f7_no_live_sample_guaranteed(void) {
  cc_lg_params_t p;
  cc_lg_params(true, 2.40f, 15.0f, 25.0f, true, &p);
  TEST_ASSERT_TRUE(p.guaranteed);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_lg_in_t in = lg_in(NAN);
  in.ha_session_open = true;
  in.ntfy_enabled = true;
  in.flash_busy = true;
  TEST_ASSERT_EQUAL(CC_LGA_NONE, cc_lg_step(&lg, 10, &in));
  in.flash_busy = false;
  TEST_ASSERT_EQUAL(CC_LGA_START_PERSIST, cc_lg_step(&lg, 20, &in));
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 30, &in));
  TEST_ASSERT_TRUE(lg.persist_done);
  TEST_ASSERT_FALSE(lg.ha_attempted);
  TEST_ASSERT_FALSE(lg.ntfy_attempted);
}
/* Not guaranteed and no valid live sample: nothing admitted at all. */
static void test_r4_f7_no_live_sample_not_guaranteed(void) {
  cc_lg_params_t p;
  cc_lg_params(false, 0, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_vring_t r;
  cc_vring_init(&r);
  for (int i = 0; i < 5; i++) cc_vring_push(&r, 2.55f, false);
  cc_lg_in_t in = lg_in(cc_vring_max50(&r));
  in.ha_session_open = true;
  in.ntfy_enabled = true;
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 10, &in));
  TEST_ASSERT_FALSE(lg.persist_admitted);
  TEST_ASSERT_FALSE(lg.ha_attempted);
  TEST_ASSERT_FALSE(lg.ntfy_attempted);
}
/* HA in flight, the live samples go invalid: V_STOP is treated as reached. */
static void test_r4_f7_ha_live_lost_stops(void) {
  cc_lg_params_t p;
  cc_lg_params(true, 2.40f, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_lg_in_t in = lg_in(2.40f);
  in.ha_session_open = true;
  in.ha_busy = true;
  TEST_ASSERT_EQUAL(CC_LGA_START_PERSIST, cc_lg_step(&lg, 0, &in));
  TEST_ASSERT_EQUAL(CC_LGA_START_HA, cc_lg_step(&lg, 10, &in));
  in.v_max50 = NAN;
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 20, &in));
  TEST_ASSERT_TRUE(lg.stop_early);
}
/* Valid low rail with a valid V0 history: a flagged-invalid high sample
 * cannot hide V_STOP (live samples judged apart from the V0 history). */
static void test_r4_f7_valid_low_rail_flagged_high(void) {
  cc_vring_t r;
  cc_vring_init(&r);
  for (int i = 0; i < 6; i++) cc_vring_push(&r, 2.40f, true); /* V0 history */
  float v0;
  TEST_ASSERT_TRUE(cc_vring_v0(&r, &v0));
  cc_lg_params_t p;
  cc_lg_params(true, v0, 15.0f, 25.0f, true, &p);
  cc_lg_t lg;
  cc_lg_begin(&lg, &p, 0);
  cc_lg_in_t in = lg_in(cc_vring_max50(&r));
  in.ha_session_open = true;
  in.ha_busy = true;
  TEST_ASSERT_EQUAL(CC_LGA_START_PERSIST, cc_lg_step(&lg, 0, &in));
  TEST_ASSERT_EQUAL(CC_LGA_START_HA, cc_lg_step(&lg, 10, &in));
  for (int i = 0; i < 4; i++) cc_vring_push(&r, p.v_stop - 0.05f, true);
  cc_vring_push(&r, 2.60f, false);
  in.v_max50 = cc_vring_max50(&r);
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, p.v_stop - 0.05f, in.v_max50);
  TEST_ASSERT_EQUAL(CC_LGA_RELEASE, cc_lg_step(&lg, 20, &in));
  TEST_ASSERT_TRUE(lg.stop_early);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_r4_f7_max50_empty_and_all_invalid);
  RUN_TEST(test_r4_f7_max50_flagged_high_nonfinite);
  RUN_TEST(test_r4_f7_no_live_sample_guaranteed);
  RUN_TEST(test_r4_f7_no_live_sample_not_guaranteed);
  RUN_TEST(test_r4_f7_ha_live_lost_stops);
  RUN_TEST(test_r4_f7_valid_low_rail_flagged_high);
  RUN_TEST(test_vstop_worked_example);
  RUN_TEST(test_vstop_no_history);
  RUN_TEST(test_vstop_e_lb_016);
  RUN_TEST(test_cold_and_degraded);
  RUN_TEST(test_vring);
  RUN_TEST(test_sequence_guaranteed);
  RUN_TEST(test_sequence_starved);
  RUN_TEST(test_ha_stop_early);
  RUN_TEST(test_ha_budget);
  RUN_TEST(test_persist_record);
  return UNITY_END();
}
