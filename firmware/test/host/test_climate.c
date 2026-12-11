/* Hysteresis (§3.2/§3.3), frost floor 5 °C (§2.6, §3.6), A13, dew point (§4). */
#include <math.h>
#include <string.h>

#include "control_core.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

static void test_hysteresis(void) {
  /* heat on at sp - 0.3, off at sp + 0.2 (direct) / sp - 0.1 (demand) */
  TEST_ASSERT_TRUE(cc_hyst_heat(CC_PROFILE_DIRECT, false, 197, 200));
  TEST_ASSERT_FALSE(cc_hyst_heat(CC_PROFILE_DIRECT, false, 198, 200));
  TEST_ASSERT_TRUE(cc_hyst_heat(CC_PROFILE_DIRECT, true, 201, 200));
  TEST_ASSERT_FALSE(cc_hyst_heat(CC_PROFILE_DIRECT, true, 202, 200));
  TEST_ASSERT_FALSE(cc_hyst_heat(CC_PROFILE_DEMAND, true, 199, 200));
  TEST_ASSERT_TRUE(cc_hyst_cool(CC_PROFILE_DIRECT, false, 243, 240));
  TEST_ASSERT_TRUE(cc_hyst_cool(CC_PROFILE_DIRECT, true, 239, 240));
  TEST_ASSERT_FALSE(cc_hyst_cool(CC_PROFILE_DIRECT, true, 238, 240));
  TEST_ASSERT_FALSE(cc_hyst_cool(CC_PROFILE_DEMAND, true, 241, 240));
}

/* Floor 5.0 °C / 41 °F: below is refused, never clamped; users cannot set it. */
static void test_frost_floor(void) {
  TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_c10(CC_ROLE_ADMIN, 50));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_BELOW_FLOOR, cc_frost_validate_c10(CC_ROLE_ADMIN, 49));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_BELOW_FLOOR, cc_frost_validate_c10(CC_ROLE_INSTALLER, -100));
  TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_c10(CC_ROLE_ADMIN, 120));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_OUT_OF_RANGE, cc_frost_validate_c10(CC_ROLE_ADMIN, 121));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_ROLE, cc_frost_validate_c10(CC_ROLE_USER, 70));
  cc_c10_t c = 0;
  TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_f(CC_ROLE_ADMIN, 41, &c));
  TEST_ASSERT_EQUAL_INT16(50, c);
  TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_f(CC_ROLE_ADMIN, 53, &c));
  TEST_ASSERT_EQUAL_INT16(117, c);
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_BELOW_FLOOR, cc_frost_validate_f(CC_ROLE_ADMIN, 40, &c));
  TEST_ASSERT_EQUAL(CC_SET_REJECTED_OUT_OF_RANGE, cc_frost_validate_f(CC_ROLE_ADMIN, 54, &c));
  /* every offered °F value lands in range */
  for (int f = 41; f <= 53; f++) {
    TEST_ASSERT_EQUAL(CC_SET_OK, cc_frost_validate_f(CC_ROLE_ADMIN, f, &c));
    TEST_ASSERT_TRUE(c >= CC_FROST_SP_MIN_C10 && c <= CC_FROST_SP_MAX_C10);
  }
}

static void test_frost_boot_value(void) {
  bool a15;
  TEST_ASSERT_EQUAL_INT16(50, cc_frost_boot_value(30, &a15));
  TEST_ASSERT_TRUE(a15);
  TEST_ASSERT_EQUAL_INT16(80, cc_frost_boot_value(80, &a15));
  TEST_ASSERT_FALSE(a15);
  TEST_ASSERT_EQUAL_INT16(CC_FROST_SP_DEFAULT_C10, cc_frost_boot_value(500, &a15)); /* Q-FW-15 */
  TEST_ASSERT_TRUE(a15);
}

static void test_lowlimit_below_frost(void) {
  TEST_ASSERT_TRUE(cc_lowlimit_setting_ok(40, 50));
  TEST_ASSERT_FALSE(cc_lowlimit_setting_ok(50, 50));
}

/* armed -> active at <= sp - 0.5; active -> armed at >= sp + 0.5 and min run met. */
static void test_frost_sm(void) {
  cc_frost_sm_t f = {CC_FROST_DISABLED};
  TEST_ASSERT_EQUAL(CC_FROST_ARMED, cc_frost_step(&f, true, true, true, 60, 50, false));
  TEST_ASSERT_EQUAL(CC_FROST_ARMED, cc_frost_step(&f, true, true, true, 46, 50, false));
  TEST_ASSERT_EQUAL(CC_FROST_ACTIVE, cc_frost_step(&f, true, true, true, 45, 50, false));
  TEST_ASSERT_EQUAL(CC_FROST_ACTIVE, cc_frost_step(&f, true, true, true, 55, 50, false)); /* min run */
  TEST_ASSERT_EQUAL(CC_FROST_ARMED, cc_frost_step(&f, true, true, true, 55, 50, true));
  TEST_ASSERT_EQUAL(CC_FROST_NO_SOURCE, cc_frost_step(&f, true, true, false, 0, 50, true));
  TEST_ASSERT_EQUAL(CC_FROST_DISABLED, cc_frost_step(&f, true, false, true, 0, 50, true));
}

static void test_a13(void) {
  cc_a13_t a;
  memset(&a, 0, sizeof(a));
  TEST_ASSERT_FALSE(cc_a13_step(&a, 1000, true, 69, 70, false));
  TEST_ASSERT_FALSE(cc_a13_step(&a, 1000 + CC_A13_DWELL_MS - 1, true, 69, 70, false));
  TEST_ASSERT_TRUE(cc_a13_step(&a, 1000 + CC_A13_DWELL_MS, true, 69, 70, false));
  TEST_ASSERT_TRUE(cc_a13_step(&a, 400000, true, 79, 70, false));
  TEST_ASSERT_FALSE(cc_a13_step(&a, 400100, true, 80, 70, false));
  /* the frost floor active raises it at once */
  TEST_ASSERT_TRUE(cc_a13_step(&a, 500000, true, 60, 70, true));
}

static void test_dewpoint(void) {
  TEST_ASSERT_FLOAT_WITHIN(0.1f, 10.46f, cc_dewpoint_c(25.0f, 40.0f));
  cc_dp_sm_t d;
  memset(&d, 0, sizeof(d));
  TEST_ASSERT_EQUAL(CC_DP_OK, cc_dp_step(&d, 1, true, true, 25.0f, 40.0f, 20.0f));
  TEST_ASSERT_EQUAL(CC_DP_RISK, cc_dp_step(&d, 2, true, true, 25.0f, 40.0f, 12.0f));
  /* release needs >= 3 °C margin held for 15 min */
  TEST_ASSERT_EQUAL(CC_DP_RISK, cc_dp_step(&d, 1000, true, true, 25.0f, 40.0f, 14.5f));
  TEST_ASSERT_EQUAL(CC_DP_RISK, cc_dp_step(&d, 1000 + CC_DP_RELEASE_HOLD_MS - 1, true, true, 25.0f, 40.0f, 14.5f));
  TEST_ASSERT_EQUAL(CC_DP_OK, cc_dp_step(&d, 1000 + CC_DP_RELEASE_HOLD_MS, true, true, 25.0f, 40.0f, 14.5f));
  TEST_ASSERT_EQUAL(CC_DP_INPUT, cc_dp_step(&d, 2000000, true, false, 0, 0, 0));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_hysteresis);
  RUN_TEST(test_frost_floor);
  RUN_TEST(test_frost_boot_value);
  RUN_TEST(test_lowlimit_below_frost);
  RUN_TEST(test_frost_sm);
  RUN_TEST(test_a13);
  RUN_TEST(test_dewpoint);
  return UNITY_END();
}
