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
  cc_rsst_result(&R, &S.hal, t, CC_RSST_PASS);
  cc_rsst_persist(&R, &S.hal, true);
}
static void fail_at(cc_ms_t t) {
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, t, CC_RSST_FAIL);
  cc_rsst_persist(&R, &S.hal, true);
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
  cc_rsst_result(&R, &S.hal, 500, CC_RSST_PASS);
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 500));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 501));
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  cc_rsst_persist(&R, &S.hal, true);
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
  cc_rsst_result(&R, &S.hal, 23 * H, CC_RSST_ABORTED);
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 23 * H + CC_RSST_RETRY_MS - 1));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 23 * H + CC_RSST_RETRY_MS));
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 24 * H + 10, CC_RSST_ABORTED); /* overdue now */
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 24 * H + 10 + CC_RSST_RETRY_MS));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 25 * H + 9));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, 25 * H + 10));
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 25 * H + 10));
}

/* a power-on test blocked for 24 h is overdue too (no outputs: no pass) */
static void test_rsst_power_on_blocked_overdue(void) {
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 50, CC_RSST_ABORTED);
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
  cc_rsst_result(&R, &S.hal, 30 * H, CC_RSST_PASS);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 30 * H)); /* not until the cleared record is confirmed */
  cc_rsst_persist(&R, &S.hal, true);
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
  cc_rsst_result(&R, &S.hal, S.now, CC_RSST_PASS);
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
}

/* a failed retest after the clear latches again: round 11 #1, a FAIL always
 * SETs the RTC word and requests a flash write (the cached record is never
 * trusted to skip either) */
static void test_rsst_clear_then_fail_again(void) {
  fail_at(200);
  const unsigned w = S.hw.nwrites;
  cc_rsst_installer_clear(&R);
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 300, CC_RSST_FAIL);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word); /* synchronous, before flash */
  TEST_ASSERT_TRUE(R.rtc_pending);
  TEST_ASSERT_EQUAL(-1, R.rec); /* a write is requested */
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, 400));
  TEST_ASSERT_EQUAL_UINT(w + 1, S.hw.nwrites);
  TEST_ASSERT_EQUAL(1, stored_failed());
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word); /* confirmed */
}

/* Round 11 #1 (review of 94b6a24): the record lands but its read-back fails */
static bool r11_hook_armed;
static void r11_read_err_hook(void *sp, unsigned slot) {
  sim_t *s = sp;
  if (!r11_hook_armed || slot / 2u != (unsigned)CC_KEY_RSST) return;
  r11_hook_armed = false;
  s->hw.read_io[RS_SLOT_A] = s->hw.read_io[RS_SLOT_A + 1] = true;
}
static void r11_clear_lands_unconfirmed(void) {
  fail_at(200);
  TEST_ASSERT_EQUAL(1, stored_failed());
  cc_rsst_installer_clear(&R);
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 300, CC_RSST_PASS);
  r11_hook_armed = true;
  S.hw.write_hook = r11_read_err_hook;
  cc_rsst_persist(&R, &S.hal, true); /* the cleared record lands; the read-back is an I/O error */
  S.hw.write_hook = NULL;
  TEST_ASSERT_TRUE(cc_rsst_fault(&R)); /* the latch holds until confirmed */
  TEST_ASSERT_EQUAL(-1, R.rec);        /* the stored value is now unknown */
}

/* The reviewer's sequence: commit with a read error -> a second clear ->
 * the retest FAILs -> warm reset before any further persist. The FAIL SETs
 * the RTC word, so the warm boot is latched: no automatic test, a PASS report
 * cannot admit outputs; only a new installer clear plus a fresh PASS (stored
 * and confirmed) ends it. */
static void test_r11_1_stale_clear_fail_warm_reset(void) {
  r11_clear_lands_unconfirmed();
  cc_rsst_installer_clear(&R); /* re-authorised */
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 400, CC_RSST_FAIL);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 400));
  S.hw.read_io[RS_SLOT_A] = S.hw.read_io[RS_SLOT_A + 1] = false;
  TEST_ASSERT_EQUAL(0, stored_failed()); /* flash holds the cleared record */
  reboot(false); /* warm reset before cc_rsst_persist */
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now)); /* no automatic test */
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, S.now + 10, CC_RSST_PASS); /* an unauthorised PASS */
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now + 10));
  TEST_ASSERT_EQUAL(1, stored_failed());
  /* new authorisation plus a fresh PASS */
  cc_rsst_installer_clear(&R);
  TEST_ASSERT_TRUE(cc_rsst_due(&R, S.now + 20));
  pass_at(S.now + 20);
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, S.now + 20));
  TEST_ASSERT_EQUAL(0, stored_failed());
}

/* Round 11 #1: after an unconfirmed clear, a re-authorisation (no FAIL)
 * must rewrite the failed record: a stale cached rec = 1 would skip it and a
 * warm reset would then boot from the cleared record, unlatched */
static void test_r11_1_reauth_after_unconfirmed_clear_rewrites(void) {
  r11_clear_lands_unconfirmed();
  S.hw.read_io[RS_SLOT_A] = S.hw.read_io[RS_SLOT_A + 1] = false;
  cc_rsst_installer_clear(&R); /* clear_pass dropped: the latch wants 1 again */
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_EQUAL(1, stored_failed());
  reboot(false);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
}

/* Round 11 #1: the RTC hooks are mandatory for an output-capable port; a
 * port without them never allows outputs (fail closed), even after a PASS */
static void test_r11_1_no_rtc_fail_closed(void) {
  S.hw.rtc_absent = true;
  reboot(true);
  TEST_ASSERT_TRUE(R.no_rtc);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 82));
  pass_at(100);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 100));
  S.hw.rtc_absent = false;
  reboot(true);
  TEST_ASSERT_FALSE(R.no_rtc);
  pass_at(S.now + 10);
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, S.now + 10));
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
  cc_rsst_persist(&R, &S.hal, true);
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

/* Round 10 #5 (review probe): FAIL -> warm reset BEFORE the first
 * cc_rsst_persist call. The RTC word is SET inside cc_rsst_result, so the
 * outputs are inhibited at once (no flash wait) and the warm boot is latched:
 * no boot test is due, a pass report cannot admit outputs. */
static void test_r10_5_fail_warm_reset_before_persist(void) {
  pass_at(100);
  const unsigned w = S.hw.nwrites;
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 200, CC_RSST_FAIL);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 200)); /* inhibited without any flash write */
  TEST_ASSERT_EQUAL_UINT(w, S.hw.nwrites);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
  reboot(false); /* WDT / panic / brown-out-free warm reset */
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 80));
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, S.now + 10, CC_RSST_PASS); /* the probe's PASS */
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now + 10));
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_EQUAL(1, stored_failed()); /* now carried by flash */
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
}

/* Round 10 #5: torn and failed first writes after a FAIL, each followed by a
 * warm reset: latched every time (RTC SET from the confirmation, kept SET
 * until a read-back confirms the record) */
static void test_r10_5_torn_or_failed_write_then_warm_reset(void) {
  for (int k = 0; k < 2; k++) {
    setUp();
    if (k == 0) S.hw.tear_write = 1;
    else S.hw.fail_writes = 1;
    fail_at(200);
    TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
    reboot(false);
    TEST_ASSERT_TRUE(cc_rsst_fault(&R));
    TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
    TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now));
  }
  /* a latch rebuilt from a bad record (no RTC SET at boot) re-SETs the RTC
   * word before its write, so a failing rewrite stays warm-durable */
  setUp();
  S.hw.tear_write = 1;
  fail_at(200);
  reboot(true); /* torn copy: latched, word defined CLEAR at power-on */
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
  S.hw.fail_writes = 1;
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
}

/* Round 10 #5: cold interruption between the FAIL and the first flash
 * program (the residual window put to the lead). The RTC word is lost, so
 * the boot is not latched, but no output is eligible until a fresh
 * power-on PASS; a repeat FAIL latches again. */
static void test_r10_5_cold_interruption_needs_fresh_pass(void) {
  pass_at(100);
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 200, CC_RSST_FAIL);
  reboot(true); /* power lost before cc_rsst_persist */
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, S.now));
  fail_at(S.now + 10); /* the persistent fault fails the power-on test */
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now + 10));
  TEST_ASSERT_EQUAL(1, stored_failed());
}

/* an interrupted (torn) write, an unreadable record, another schema or an
 * invalid value all boot latched; a corrupt RTC word too */
static void test_rsst_bad_storage_boots_latched(void) {
  /* torn: power cut while writing the failure */
  S.hw.tear_write = 1;
  fail_at(200);
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  cc_rsst_persist(&R, &S.hal, true); /* rewritten over the torn copy */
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
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_FALSE(R.f_storage);
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_TRUE(R.f_storage);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_FAULT, 81));
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_FALSE(R.f_storage);
  TEST_ASSERT_EQUAL(1, stored_failed());
  /* a cleared record that cannot be stored keeps the latch */
  cc_rsst_installer_clear(&R);
  S.hw.fail_writes = 100;
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 300, CC_RSST_PASS);
  for (int i = 0; i < 5; i++) cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_TRUE(R.f_storage);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 300));
  S.hw.fail_writes = 0;
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
}

/* ================================================================ */
/* Round 11b #2 (lead ruling): persist with no flash window (`lost`,
 * `shutdown`, the Q-FW-45 hold) starts no write, keeps (or SETs) the RTC
 * word and defers; the next call with a window writes and confirms. */
static unsigned rs_tries(void) { return S.hw.slot_tries[RS_SLOT_A] + S.hw.slot_tries[RS_SLOT_A + 1]; }
static void test_r11b_2_fail_deferred_then_written(void) {
  pass_at(100);
  const unsigned t0 = rs_tries();
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 200, CC_RSST_FAIL);
  for (int i = 0; i < 3; i++) cc_rsst_persist(&R, &S.hal, false);
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries()); /* no write started */
  TEST_ASSERT_TRUE(R.deferred);
  TEST_ASSERT_EQUAL_UINT32(3, R.ndefer);
  TEST_ASSERT_EQUAL_UINT8(0, R.wfail); /* a deferral is not a failed write */
  TEST_ASSERT_FALSE(R.f_storage);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 300));
  TEST_ASSERT_EQUAL(-1, stored_failed());
  cc_rsst_persist(&R, &S.hal, true); /* the window: AC back */
  TEST_ASSERT_TRUE(rs_tries() > t0);
  TEST_ASSERT_FALSE(R.deferred);
  TEST_ASSERT_EQUAL(1, stored_failed());
  TEST_ASSERT_EQUAL_INT8(1, R.rec);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
  const unsigned t1 = rs_tries();
  cc_rsst_persist(&R, &S.hal, false); /* nothing wanted: not deferred */
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_FALSE(R.deferred);
  TEST_ASSERT_EQUAL_UINT(t1, rs_tries());
}
/* a deferred write followed by a warm reset: latched from the RTC word */
static void test_r11b_2_deferred_warm_reset_latched(void) {
  pass_at(100);
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 200, CC_RSST_FAIL);
  cc_rsst_persist(&R, &S.hal, false);
  reboot(false);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_TRUE(R.rtc_pending);
  TEST_ASSERT_FALSE(cc_rsst_due(&R, S.now));
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_EQUAL(1, stored_failed());
}
/* the disclosed Q-FW-64(A) exposure: a cold loss before the window loses
 * the record, but the next boot has no pass and needs a fresh one */
static void test_r11b_2_deferred_cold_loss_needs_fresh_pass(void) {
  pass_at(100);
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 200, CC_RSST_FAIL);
  cc_rsst_persist(&R, &S.hal, false);
  reboot(true);
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, S.now));
  TEST_ASSERT_TRUE(cc_rsst_due(&R, S.now));
}
/* a latch rebuilt at boot from a torn record (RTC CLEAR at power-on) SETs
 * the RTC word even when its rewrite is deferred */
static void test_r11b_2_deferral_sets_rtc_for_boot_latch(void) {
  S.hw.tear_write = 1;
  fail_at(200);
  reboot(true);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_CLEAR, S.hw.rtc_rs_word);
  const unsigned t0 = rs_tries();
  cc_rsst_persist(&R, &S.hal, false);
  TEST_ASSERT_EQUAL_HEX32(CC_RTC_RS_SET, S.hw.rtc_rs_word);
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries());
  reboot(false);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
}
/* a cleared record is deferred too: the latch holds until it is confirmed */
static void test_r11b_2_clear_deferred_latch_holds(void) {
  fail_at(200);
  TEST_ASSERT_EQUAL(1, stored_failed());
  cc_rsst_installer_clear(&R);
  cc_rsst_start(&R);
  cc_rsst_result(&R, &S.hal, 300, CC_RSST_PASS);
  const unsigned t0 = rs_tries();
  cc_rsst_persist(&R, &S.hal, false);
  TEST_ASSERT_EQUAL_UINT(t0, rs_tries());
  TEST_ASSERT_TRUE(R.deferred);
  TEST_ASSERT_TRUE(cc_rsst_fault(&R));
  TEST_ASSERT_FALSE(cc_rsst_ok(&R, 300));
  cc_rsst_persist(&R, &S.hal, true);
  TEST_ASSERT_EQUAL(0, stored_failed());
  TEST_ASSERT_FALSE(cc_rsst_fault(&R));
  TEST_ASSERT_TRUE(cc_rsst_ok(&R, 300));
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
  RUN_TEST(test_r10_5_fail_warm_reset_before_persist);
  RUN_TEST(test_r10_5_torn_or_failed_write_then_warm_reset);
  RUN_TEST(test_r10_5_cold_interruption_needs_fresh_pass);
  RUN_TEST(test_r11_1_stale_clear_fail_warm_reset);
  RUN_TEST(test_r11_1_reauth_after_unconfirmed_clear_rewrites);
  RUN_TEST(test_r11_1_no_rtc_fail_closed);
  RUN_TEST(test_rsst_bad_storage_boots_latched);
  RUN_TEST(test_rsst_storage_fault);
  RUN_TEST(test_r11b_2_fail_deferred_then_written);
  RUN_TEST(test_r11b_2_deferred_warm_reset_latched);
  RUN_TEST(test_r11b_2_deferred_cold_loss_needs_fresh_pass);
  RUN_TEST(test_r11b_2_deferral_sets_rtc_for_boot_latch);
  RUN_TEST(test_r11b_2_clear_deferred_latch_holds);
  return UNITY_END();
}