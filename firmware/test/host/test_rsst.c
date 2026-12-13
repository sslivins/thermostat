/* Contract §12a H-RS-ST: self-test schedule, outcome and the durable
 * failure latch (control-spec.md §6; lead ruling Q-FW-58; round 9 #5). */
#include <string.h>

#include "cc/cc_persist.h"
#include "cc/cc_rsst.h"
#include "sim.h"
#include "unity.h"

static cc_rsst_t R;
static sim_t S;
#define H (3600LL * 1000)
#define RS_SLOT_A ((unsigned)CC_KEY_RSST * 2u)

void setUp(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  cc_rsst_boot(&R, &S.hal, S.now);
}
void tearDown(void) {}

static void pass_at(cc_ms_t t) {
  cc_rsst_start(&R);
  cc_rsst_result(&R, t, CC_RSST_PASS);
  cc_rsst_persist(&R, &S.hal);
}
static void fail_at(cc_ms_t t) {
  cc_rsst_start(&R);
  cc_rsst_result(&R, t, CC_RSST_FAIL);
  cc_rsst_persist(&R, &S.hal);
}
static void reboot(bool por) {
  S.hw.power_cut = false;
  sim_reboot(&S, por);
  cc_rsst_boot(&R, &S.hal, S.now);
}
static int stored_failed(void) {
  cc_rsst_rec_t r;
  if (cc_rec_read(&S.hal, CC_KEY_RSST, CC_RSST_SCHEMA, &r, sizeof r, NULL) != CC_PR_OK) return -1;
  return r.failed;
}

/* power-on: due at once, outputs not allowed before the first pass */
static void test_rsst_power_on(void) {
  TEST_ASSERT_FALSE(cc_rsst_fault(&R)); /* first power-up: no record */
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 0));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 0));
  cc_rsst_start(&R);
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 10));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 10)); /* running: still no pass */
  cc_rsst_result(&R, 500, CC_RSST_PASS);
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 500));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 501));
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_EQUAL(-1, stored_failed()); /* nothing to store: absent */
}

/* Q-FW-58: due 23 h after the last pass; overdue (FAULT) after 24 h but
 * outputs stay allowed; outputs open only after 72 h with no pass */
static void test_rsst_period_overdue_72h(void) {
  pass_at(1000);
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 1000 + 23 * H - 1));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 1000 + 23 * H));
  TEST_ASSERT_FALSE(cc_rsst_overdue(&R, 1000 + 24 * H));
  TEST_ASSERT_TRUE(cc_rsst_overdue(&R, 1000 + 24 * H + 1));
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 1000 + 24 * H + 1)); /* not opened at 24 h */
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 1000 + 72 * H));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 1000 + 72 * H + 1)); /* 72 h: open */
  TEST_ASSERT_TRUE(cc_rsst_overdue(&R, 1000 + 72 * H + 1));
  TEST_ASSERT_FALSE(cc_rsst_fault(&R)); /* overdue is not RS_SELFTEST_FAIL */
  pass_at(1000 + 72 * H + 5);
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 1000 + 72 * H + 5));
  TEST_ASSERT_FALSE(cc_rsst_overdue(&R, 1000 + 72 * H + 5));
}

/* Q-FW-58: a blocked test retries every 60 s before the 24 h bound and
 * hourly once overdue */
static void test_rsst_retry_hourly_when_overdue(void) {
  pass_at(0);
  cc_rsst_start(&R);
  cc_rsst_result(&R, 23 * H, CC_RSST_ABORTED);
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 23 * H + CC_RSST_RETRY_MS - 1));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 23 * H + CC_RSST_RETRY_MS));
  cc_rsst_start(&R);
  cc_rsst_result(&R, 24 * H + 10, CC_RSST_ABORTED); /* overdue now */
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 24 * H + 10 + CC_RSST_RETRY_MS));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 25 * H + 9));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 25 * H + 10));
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 25 * H + 10));
}

/* a power-on test blocked for 24 h is overdue too (no outputs: no pass) */
static void test_rsst_power_on_blocked_overdue(void) {
  cc_rsst_start(&R);
  cc_rsst_result(&R, 50, CC_RSST_ABORTED);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 60));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 60));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 50 + CC_RSST_RETRY_MS));
  TEST_ASSERT_FALSE(cc_rsst_overdue(&R, 24 * H));
  TEST_ASSERT_TRUE(cc_rsst_overdue(&R, 24 * H + 1));
}

/* failure: outputs open, RS_SELFTEST_FAIL latched and stored, no automatic
 * retest; the installer clear authorises a retest whose pass ends it */
static void test_rsst_fail_latches(void) {
  pass_at(100);
  fail_at(23 * H + 100);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_EQUAL(1, stored_failed());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word); /* confirmed: pending word cleared */
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 23 * H + 100)); /* inside the old 24 h: still open */
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 30 * H));
  TEST_ASSERT_FALSE(cc_rsst_overdue(&R, 50 * H)); /* the failure is the fault */
  cc_rsst_installer_clear(&R);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R)); /* the clear alone does not end it */
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 30 * H));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 30 * H));
  cc_rsst_start(&R);
  cc_rsst_result(&R, 30 * H, CC_RSST_PASS);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 30 * H)); /* not until the cleared record is confirmed */
  cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_EQUAL(0, stored_failed());
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 30 * H));
}

/* round 9 #5 Accept-when: FAIL -> reset / power cycle -> no output and no
 * automatic retry before an authorised clear -> fresh pass required */
static void test_rsst_fail_survives_reset_and_power_cycle(void) {
  for (int por = 0; por <= 1; por++) {
    setUp();
    pass_at(100);
    fail_at(200);
    S.now = 1000;
    reboot(por != 0);
    TEST_ASSERT_TRUE(cc_rsst_fault(&R));
    TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 80));
    TEST_ASSERT_FALSE(cc_rsst_due(&R, 1000));
    TEST_ASSERT_FALSE(cc_rsst_due(&R, 1000 + 48 * H));
    TEST_ASSERT_FALSE(cc_rsst_ok(&R, 1000));
    /* a stray pass report without a clear changes nothing */
    pass_at(2000);
    TEST_ASSERT_TRUE(cc_rsst_fault(&R));
    TEST_ASSERT_FALSE(cc_rsst_ok(&R, 2000));
    TEST_ASSERT_EQUAL(1, stored_failed());
    /* the clear authorises one retest; its pass ends the latch */
    cc_rsst_installer_clear(&R);
    TEST_ASSERT_TRUE(cc_rsst_due(&R, 3000));
    pass_at(3000);
    TEST_ASSERT_FALSE(cc_rsst_fault(&R));
    TEST_ASSERT_TRUE(cc_rsst_ok(&R, 3000));
    /* and the cleared state survives a reset (the power-on test reruns) */
    reboot(por != 0);
    TEST_ASSERT_FALSE(cc_rsst_fault(&R));
    TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now));
    TEST_ASSERT_TRUE(cc_rsst_due(&R, S.now));
  }
}

/* a reset between the installer clear and the pass keeps the latch */
static void test_rsst_clear_then_reset_needs_new_clear(void) {
  fail_at(200);
  cc_rsst_installer_clear(&R);
  reboot(false);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
  /* reset between the pass and the confirmed record: still latched */
  cc_rsst_installer_clear(&R);
  cc_rsst_start(&R);
  cc_rsst_result(&R, S.now, CC_RSST_PASS);
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
}

/* a failed retest after the clear latches again without a write */
static void test_rsst_clear_then_fail_again(void) {
  fail_at(200);
  const unsigned w = S.hw.nwrites;
  cc_rsst_installer_clear(&R);
  fail_at(300);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 400));
  TEST_ASSERT_EQUAL_UINT(w, S.hw.nwrites);
  TEST_ASSERT_EQUAL(1, stored_failed());
}

/* Q-FW-53 pattern: the RTC word is SET before the flash write; a write that
 * fails leaves it SET, so a WDT/panic reset still boots latched; it is
 * cleared once the retried write is confirmed */
static void test_rsst_rtc_pending_covers_failed_write(void) {
  S.hw.fail_writes = 1;
  fail_at(200);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
  TEST_ASSERT_EQUAL(-1, stored_failed()); /* nothing stored */
  reboot(false); /* retained */
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_TRUE(R.rtc_pending);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word); /* stays SET until stored */
  cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_EQUAL(1, stored_failed());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R)); /* the flash record now carries it */
}

/* the disclosed window: the write fails and power is lost before a retry
 * (the RTC word does not survive a power loss) */
static void test_rsst_power_loss_window_disclosed(void) {
  S.hw.fail_writes = 1;
  fail_at(200);
  reboot(true);
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now)); /* the power-on test still gates outputs */
  TEST_ASSERT_TRUE(cc_rsst_due(&R, S.now));
}

/* an interrupted (torn) write, an unreadable record, another schema or an
 * invalid value all boot latched; a corrupt RTC word too */
static void test_rsst_bad_storage_boots_latched(void) {
  /* torn: power cut while writing the failure */
  S.hw.tear_write = 1;
  fail_at(200);
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  cc_rsst_persist(&R, &S.hal); /* rewritten over the torn copy */
  TEST_ASSERT_EQUAL(1, stored_failed());
  TEST_ASSERT_FALSE(cc_rec_has_torn_copy(&S.hal, CC_KEY_RSST));
  /* unreadable */
  setUp();
  pass_at(10);
  S.hw.read_io[RS_SLOT_A] = true;
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  /* other schema */
  setUp();
  cc_rsst_rec_t r = {0};
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_RSST, CC_RSST_SCHEMA + 1, &r, sizeof r));
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  /* invalid value */
  setUp();
  r.failed = 7;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_RSST, CC_RSST_SCHEMA, &r, sizeof r));
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  /* a valid cleared record boots unlatched */
  setUp();
  r.failed = 0;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_RSST, CC_RSST_SCHEMA, &r, sizeof r));
  reboot(true);
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  /* a retained RTC word that is neither SET nor CLEAR */
  setUp();
  reboot(false); /* defines the word */
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
  S.hw.rtc_rs_word = 0x12345678u;
  reboot(false);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  /* power-on garbage is never read */
  setUp();
  reboot(true);
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
}

/* three consecutive unconfirmed writes raise the storage fault (HA); the
 * latch holds; a confirmed write ends the storage fault */
static void test_rsst_storage_fault(void) {
  S.hw.fail_writes = 3;
  fail_at(200);
  TEST_ASSERT_FALSE(R.f_storage);
  cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_FALSE(R.f_storage);
  cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_TRUE(R.f_storage);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 81));
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_FALSE(R.f_storage);
  TEST_ASSERT_EQUAL(1, stored_failed());
  /* a cleared record that cannot be stored keeps the latch */
  cc_rsst_installer_clear(&R);
  S.hw.fail_writes = 100;
  cc_rsst_start(&R);
  cc_rsst_result(&R, 300, CC_RSST_PASS);
  for (int i = 0; i < 5; i++) cc_rsst_persist(&R, &S.hal);
  TEST_ASSERT_TRUE(R.f_storage);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 300));
  S.hw.fail_writes = 0;
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_rsst_power_on);
  RUN_TEST(test_rsst_period_overdue_72h);
  RUN_TEST(test_rsst_retry_hourly_when_overdue);
  RUN_TEST(test_rsst_power_on_blocked_overdue);
  RUN_TEST(test_rsst_fail_latches);
  RUN_TEST(test_rsst_fail_survives_reset_and_power_cycle);
  RUN_TEST(test_rsst_clear_then_reset_needs_new_clear);
  RUN_TEST(test_rsst_clear_then_fail_again);
  RUN_TEST(test_rsst_rtc_pending_covers_failed_write);
  RUN_TEST(test_rsst_power_loss_window_disclosed);
  RUN_TEST(test_rsst_bad_storage_boots_latched);
  RUN_TEST(test_rsst_storage_fault);
  return UNITY_END();
}