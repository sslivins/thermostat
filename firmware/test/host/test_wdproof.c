/* Boot watchdog/ARM proof (§5.5; power §5.6), kick policy (§1.3), attribution. */
#include <string.h>

#include "sim.h"
#include "unity.h"

static sim_t S;
static cc_wdp_t W;

void setUp(void) {
  memset(&S, 0, sizeof(S));
  sim_hal_init(&S);
  S.hw.gap = true; /* power-on sets GAP */
  memset(&W, 0, sizeof(W));
}
void tearDown(void) {}

/* Model of the external watchdog firing: ARM cleared, WDT_RST latched, GAP set, drive rail down. */
static void wdo_fires(void) {
  S.hw.arm = false;
  if (!S.hw.wdt_latch_stuck) S.hw.wdt_rst = true;
  S.hw.gap = true;
  for (int p = 0; p < CC_PIN__COUNT; p++) S.hw.pin[p] = false;
}

static void test_pass(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_TRUE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts);
  wdo_fires();
  TEST_ASSERT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_LR_WATCHDOG_TEST, W.last_reset);
  TEST_ASSERT_FALSE(S.hw.wdt_rst); /* re-witnessed 1 -> 0 */
  TEST_ASSERT_EQUAL_UINT(1, W.episodes_intentional);
}

/* Power interruption before the WDO: interrupted, not a fault; a new attempt counts. */
static void test_interrupted_then_bounded(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  S.hw.arm = false; /* MCU-only reset: no WDT_RST */
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.interrupted);
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
  S.hw.arm = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT8(3, W.attempts);
  S.hw.arm = false;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
}

static void test_latch_stuck(void) {
  S.hw.wdt_rst = true;
  S.hw.wdt_latch_stuck = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_LATCH, W.fail);
}

static void test_arm_stuck(void) {
  S.hw.arm_stuck = true; /* ARM_SET has no effect */
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDF_ARM_STUCK, W.fail);
  setUp();
  S.hw.arm = true; /* ARM already 1 at a cold boot */
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDF_ARM_STUCK, W.fail);
}

static void test_cold_boot_without_gap(void) {
  S.hw.gap = false;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDF_AC_SENSE, W.fail);
}

static void test_nvs_failure(void) {
  S.hw.fail_writes = 100;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
}

/* AC_FAIL at step 1: deferred, not failed (Q-FW-11). */
static void test_ac_fail_defers(void) {
  S.w.ac_fail = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_FALSE(S.hw.arm);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 100));
  S.w.ac_fail = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, 200));
}

/* WDO never arrives: F_WDT_SELFTEST after 2.5 s. */
static void test_wdo_never_arrives(void) {
  S.now = 300;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, 300 + 2499));
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, 300 + 2500));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
}

/* ARM_SET is refused with any REQ high. */
static void test_arm_set_needs_reqs_low(void) {
  S.hw.pin[CC_PIN_REQ_G] = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
}

/* WDO before the flag commit (torn flag): an unplanned episode, logged. */
static void test_torn_flag(void) {
  S.hw.slot_len[CC_KEY_WD_FLAG * 2] = 3; /* garbage */
  S.hw.wdt_rst = true;
  cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
  TEST_ASSERT_EQUAL_UINT(1, W.episodes_unplanned);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WDO_UNPLANNED, CC_RST_OTHER));
}

/* ---- kicks ---- */
static void test_kick_window(void) {
  cc_kick_t k;
  cc_kick_init(&k);
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 1250, true)); /* not enabled */
  k.enabled = true;
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 1190, true));
  TEST_ASSERT_TRUE(cc_kick_poll(&k, 1200, true));
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 2190, true));
  TEST_ASSERT_TRUE(cc_kick_poll(&k, 2200, true));
  /* checks failing: no kick; once past 1.3 s spacing, never again */
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 3200, false));
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 3510, true));
  TEST_ASSERT_TRUE(k.late);
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 3600, true));
}

static void test_kick_first_missed(void) {
  cc_kick_t k;
  cc_kick_init(&k);
  k.enabled = true;
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 1250, false));
  TEST_ASSERT_FALSE(cc_kick_poll(&k, 1310, true));
  TEST_ASSERT_TRUE(k.late);
}

static void test_attribution(void) {
  TEST_ASSERT_EQUAL(CC_LR_PANIC, cc_attribute_reset(CC_RST_PANIC, true, true, true, CC_LR_OTA, false, false));
  TEST_ASSERT_EQUAL(CC_LR_OTA, cc_attribute_reset(CC_RST_OTHER, true, true, true, CC_LR_OTA, false, false));
  TEST_ASSERT_EQUAL(CC_LR_SAFETY_WATCHDOG,
                    cc_attribute_reset(CC_RST_OTHER, true, false, false, CC_LR_OTA, false, false));
  TEST_ASSERT_EQUAL(CC_LR_UNEXPLAINED,
                    cc_attribute_reset(CC_RST_OTHER, true, true, true, CC_LR_OTA, true, false));
  TEST_ASSERT_EQUAL(CC_LR_AC_LOSS, cc_attribute_reset(CC_RST_POWER_ON, false, false, false, 0, false, true));
  TEST_ASSERT_EQUAL(CC_LR_POWER_ON, cc_attribute_reset(CC_RST_POWER_ON, false, false, false, 0, false, false));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_pass);
  RUN_TEST(test_interrupted_then_bounded);
  RUN_TEST(test_latch_stuck);
  RUN_TEST(test_arm_stuck);
  RUN_TEST(test_cold_boot_without_gap);
  RUN_TEST(test_nvs_failure);
  RUN_TEST(test_ac_fail_defers);
  RUN_TEST(test_wdo_never_arrives);
  RUN_TEST(test_arm_set_needs_reqs_low);
  RUN_TEST(test_torn_flag);
  RUN_TEST(test_kick_window);
  RUN_TEST(test_kick_first_missed);
  RUN_TEST(test_attribution);
  return UNITY_END();
}
