/* Contract §12a H-RS-ST: self-test schedule and outcome (control-spec.md §6). */
#include <string.h>

#include "cc/cc_rsst.h"
#include "unity.h"

static cc_rsst_t S;
#define H (3600LL * 1000)

void setUp(void) { cc_rsst_init(&S); }
void tearDown(void) {}

/* power-on: due at once, outputs not allowed before the first pass */
static void test_rsst_power_on(void) {
  TEST_ASSERT_TRUE(cc_rsst_due(&S, 0));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 0));
  cc_rsst_start(&S);
  TEST_ASSERT_FALSE(cc_rsst_due(&S, 10));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 10)); /* running: still no pass */
  cc_rsst_result(&S, 500, CC_RSST_PASS);
  TEST_ASSERT_TRUE(cc_rsst_ok(&S, 500));
  TEST_ASSERT_FALSE(cc_rsst_due(&S, 501));
  TEST_ASSERT_FALSE(cc_rsst_fault(&S));
}

/* periodic: due 23 h after the last pass; ok to exactly 24 h, never beyond */
static void test_rsst_period(void) {
  cc_rsst_start(&S);
  cc_rsst_result(&S, 1000, CC_RSST_PASS);
  TEST_ASSERT_FALSE(cc_rsst_due(&S, 1000 + 23 * H - 1));
  TEST_ASSERT_TRUE(cc_rsst_due(&S, 1000 + 23 * H));
  TEST_ASSERT_TRUE(cc_rsst_ok(&S, 1000 + 24 * H));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 1000 + 24 * H + 1)); /* overdue */
  cc_rsst_start(&S);
  cc_rsst_result(&S, 1000 + 24 * H + 5, CC_RSST_PASS);
  TEST_ASSERT_TRUE(cc_rsst_ok(&S, 1000 + 48 * H + 5));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 1000 + 48 * H + 6));
}

/* failure: outputs open, RS_SELFTEST_FAIL latched, no automatic retest */
static void test_rsst_fail_latches(void) {
  cc_rsst_start(&S);
  cc_rsst_result(&S, 100, CC_RSST_PASS);
  cc_rsst_start(&S);
  cc_rsst_result(&S, 23 * H + 100, CC_RSST_FAIL);
  TEST_ASSERT_TRUE(cc_rsst_fault(&S));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 23 * H + 100)); /* inside the old 24 h: still open */
  TEST_ASSERT_FALSE(cc_rsst_due(&S, 30 * H));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 30 * H));
  cc_rsst_installer_clear(&S);
  TEST_ASSERT_FALSE(cc_rsst_fault(&S));
  TEST_ASSERT_TRUE(cc_rsst_due(&S, 30 * H)); /* power-on test again */
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 30 * H));
}

/* a run that could not complete is not a failure: retried after 60 s; the
 * last pass still bounds ok */
static void test_rsst_aborted_retry(void) {
  cc_rsst_start(&S);
  cc_rsst_result(&S, 0, CC_RSST_PASS);
  cc_rsst_start(&S);
  cc_rsst_result(&S, 23 * H, CC_RSST_ABORTED);
  TEST_ASSERT_FALSE(cc_rsst_fault(&S));
  TEST_ASSERT_FALSE(cc_rsst_due(&S, 23 * H + CC_RSST_RETRY_MS - 1));
  TEST_ASSERT_TRUE(cc_rsst_due(&S, 23 * H + CC_RSST_RETRY_MS));
  TEST_ASSERT_TRUE(cc_rsst_ok(&S, 23 * H + CC_RSST_RETRY_MS));
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 24 * H + 1));
  /* power-on run aborted: no pass, still not ok, retried */
  cc_rsst_init(&S);
  cc_rsst_start(&S);
  cc_rsst_result(&S, 50, CC_RSST_ABORTED);
  TEST_ASSERT_FALSE(cc_rsst_ok(&S, 60));
  TEST_ASSERT_FALSE(cc_rsst_due(&S, 60));
  TEST_ASSERT_TRUE(cc_rsst_due(&S, 50 + CC_RSST_RETRY_MS));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_rsst_power_on);
  RUN_TEST(test_rsst_period);
  RUN_TEST(test_rsst_fail_latches);
  RUN_TEST(test_rsst_aborted_retry);
  return UNITY_END();
}
