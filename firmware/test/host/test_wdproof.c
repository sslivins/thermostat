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

/* AC_FAIL at step 1: deferred, not failed (Q-FW-11). The deferral counts:
 * the return of AC restarts step 1 with a new count. */
static void test_ac_fail_defers(void) {
  S.w.ac_fail = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_FALSE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 100));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 150));
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts); /* waiting itself does not count */
  S.w.ac_fail = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, 200));
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
}

/* Q-FW-11 (lead): repeated AC_FAIL deferrals are bounded by PROOF_ATTEMPTS.
 * Flapping AC: each deferral, and each restart when AC returns, is counted. */
static void test_ac_fail_deferrals_bounded(void) {
  S.w.ac_fail = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts);
  S.w.ac_fail = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, 100));
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
  /* AC fails again before the WDO: MCU-only reset (no WDT_RST), AC_FAIL at step 1 */
  S.hw.arm = false;
  S.w.ac_fail = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT8(3, W.attempts);
  S.w.ac_fail = false;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, 100));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
}

/* Q-FW-20 (lead): a flag commit later than 1.20 s is a failed, counted
 * attempt. Late evidence is never good: no pass on it, and repeated late
 * commits end in F_WDT_SELFTEST. */
static void test_flag_late_is_failed_attempt(void) {
  /* already past the deadline before the write: no flag written */
  S.now = CC_WD_FLAG_COMMIT_MAX_MS + 1;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_TRUE(W.flag_late);
  TEST_ASSERT_EQUAL_INT(0, S.hw.slot_len[CC_KEY_WD_FLAG * 2]);
  TEST_ASSERT_EQUAL_INT(0, S.hw.slot_len[CC_KEY_WD_FLAG * 2 + 1]);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_FLAG_LATE, CC_WD_FLAG_COMMIT_MAX_MS + 1));
  wdo_fires();
  /* the next boot: no pass, flag_late recorded, not an unplanned episode, counted */
  S.now = 0;
  S.hw.write_delay_ms = 0;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.flag_late);
  TEST_ASSERT_EQUAL_UINT(0, W.episodes_unplanned);
  TEST_ASSERT_FALSE(sim_log_has(&S, CC_LOG_WDO_UNPLANNED, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
}

static void test_flag_late_after_write_erased_and_bounded(void) {
  /* the commit itself completes late (slow flash): the flag is erased */
  S.now = 800;
  S.hw.write_delay_ms = 150; /* cold-boot attempts reset ->950, count ->1100, flag commit ->1250 */
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_TRUE(W.flag_late);
  TEST_ASSERT_TRUE(W.t_flag > CC_WD_FLAG_COMMIT_MAX_MS);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_FLAG_LATE, 1250)); /* written, then erased */
  TEST_ASSERT_EQUAL_INT(0, S.hw.slot_len[CC_KEY_WD_FLAG * 2]);
  TEST_ASSERT_EQUAL_INT(0, S.hw.slot_len[CC_KEY_WD_FLAG * 2 + 1]);
  for (int a = 2; a <= CC_WD_MAX_ATTEMPTS; a++) {
    wdo_fires();
    S.now = 1000;
    TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
    TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, W.state);
    TEST_ASSERT_TRUE(W.flag_late);
    TEST_ASSERT_EQUAL_UINT8(a, W.attempts);
  }
  wdo_fires();
  S.now = 1000;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
}

/* An on-time commit after a late attempt passes and resets the count. */
static void test_flag_late_then_on_time_passes(void) {
  S.now = CC_WD_FLAG_COMMIT_MAX_MS + 1;
  cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  TEST_ASSERT_TRUE(W.flag_late);
  wdo_fires();
  S.now = 0;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
  wdo_fires();
  TEST_ASSERT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_FALSE(W.flag_late);
}

/* Q-FW-20 race (lead): the evidence write lands late and power is lost
 * right after it, so neither the late marker nor the erase lands. The
 * attempts record still reads confirmed = 0 (written at step 1, before the
 * flag existed), so the next boot rejects the flag: no pass, the attempt
 * stays counted, a new counted attempt starts. The erase was only cleanup. */
static void test_flag_race_reset_between_write_and_erase(void) {
  S.now = 800;
  S.hw.write_delay_ms = 150;   /* attempts reset ->950, count ->1100, flag ->1250 (late) */
  S.hw.reset_after_writes = 3; /* power lost right after the flag write lands */
  cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  TEST_ASSERT_TRUE(S.hw.power_cut);
  TEST_ASSERT_TRUE(S.hw.slot_len[CC_KEY_WD_FLAG * 2] > 0 || S.hw.slot_len[CC_KEY_WD_FLAG * 2 + 1] > 0);
  wdo_fires();
  S.hw.power_cut = false;
  S.hw.write_delay_ms = 0;
  S.hw.nlog = 0;
  S.now = 0;
  memset(&W, 0, sizeof(W));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, W.state);
  TEST_ASSERT_TRUE(W.flag_found);
  TEST_ASSERT_TRUE(W.flag_invalid);
  TEST_ASSERT_TRUE(W.flag_late);
  TEST_ASSERT_EQUAL_UINT(0, W.episodes_intentional);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_FLAG_LATE, -1));
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts); /* the failed attempt stayed counted */
}

static cc_wd_att_t read_att(void) {
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a), NULL));
  return a;
}

/* Finding 1: the bound is on the durable completion of the commit, measured
 * after the write and its read-back. Cold boot writes: attempts := 0,
 * attempts := 1, flag, confirmation; 100 ms each. Start 900 -> flag durable
 * at exactly 1200 (on time, passes); start 901 -> 1201 (late, never passes). */
static void boot_with_commit_at(cc_ms_t start) {
  S.now = start;
  S.hw.write_delay_ms = 100;
  cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  S.hw.write_delay_ms = 0;
}

static void test_flag_commit_durable_1200_passes(void) {
  boot_with_commit_at(900);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, W.state);
  TEST_ASSERT_FALSE(W.flag_late);
  TEST_ASSERT_EQUAL_INT64(1200, W.t_flag);
  const cc_wd_att_t a = read_att();
  TEST_ASSERT_EQUAL_UINT8(1, a.confirmed);
  TEST_ASSERT_EQUAL_UINT32(1200, a.t_commit_ms);
  TEST_ASSERT_EQUAL_INT64(1300, S.now); /* the confirmation itself landed after 1.20 s: a measured fact */
  wdo_fires();
  S.now = 0;
  TEST_ASSERT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
}

static void test_flag_commit_durable_1201_never_passes(void) {
  boot_with_commit_at(901);
  TEST_ASSERT_TRUE(W.flag_late);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_FLAG_LATE, 1201));
  TEST_ASSERT_EQUAL_UINT8(0, read_att().confirmed);
  TEST_ASSERT_EQUAL_UINT8(1, read_att().late);
  wdo_fires();
  S.now = 0;
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.flag_late);
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
  TEST_ASSERT_FALSE(S.hw.arm && W.state == CC_WDP_PASS);
}

/* Finding 1: an on-time flag whose confirmation never lands (WDO or power
 * cut right after the flag write) is not evidence. Independent of cleanup:
 * nothing after the flag write lands. */
static void test_flag_confirmation_cut_rejected(void) {
  S.now = 900;
  S.hw.write_delay_ms = 100;
  S.hw.reset_after_writes = 3; /* att0, att1, flag land; the confirmation is lost */
  cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  TEST_ASSERT_TRUE(S.hw.power_cut);
  wdo_fires();
  S.hw.power_cut = false;
  S.hw.write_delay_ms = 0;
  S.now = 0;
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.flag_invalid);
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
}

/* Finding 1: a flag record alone (even with valid content) grants nothing
 * without the confirmation of the same counted attempt and proof_seq. */
static void test_flag_needs_matching_confirmation(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  cc_wd_att_t a = read_att();
  TEST_ASSERT_EQUAL_UINT8(1, a.confirmed);
  a.proof_seq += 1; /* a confirmation of another flag */
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  wdo_fires();
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.flag_invalid);
  /* a confirmation whose recorded commit time is late */
  setUp();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  a = read_att();
  a.t_commit_ms = CC_WD_FLAG_COMMIT_MAX_MS + 1;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  wdo_fires();
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_FLAG_LATE, CC_WD_FLAG_COMMIT_MAX_MS + 1));
  /* a flag of attempt 0: no such counted attempt */
  setUp();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  cc_wd_flag_t f;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_read(&S.hal, CC_KEY_WD_FLAG, CC_WD_FLAG_SCHEMA, &f, sizeof(f), NULL));
  f.attempt = 0;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_FLAG, CC_WD_FLAG_SCHEMA, &f, sizeof(f)));
  wdo_fires();
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.flag_invalid);
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
}

/* Finding 4: an unreadable PROOF_ATTEMPTS record is an NVS failure, never 0. */
static void test_attempts_unreadable_is_nvs(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  S.hw.arm = false; /* MCU-only reset */
  S.hw.read_io[CC_KEY_WD_ATTEMPTS * 2] = true;
  S.hw.read_io[CC_KEY_WD_ATTEMPTS * 2 + 1] = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
  TEST_ASSERT_EQUAL_UINT(1, S.hw.pulses[CC_PIN_ARM_SET]); /* no new arming */
}

/* Finding 4: losing flash access during the flag erase is not an erase. */
static void test_flag_erase_loses_access(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  wdo_fires();
  S.hw.erase_loses_access = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
}

/* Q-FW-11 / finding 8: AC_FAIL stuck 1 under the real cadence. Kicks are
 * withheld while waiting, so a WDO resets the MCU every <= 1.84 s; the wait
 * is carried across those boots and the ruled outcome is F_AC_SENSE (not
 * F_WDT_SELFTEST from exhausted attempts). */
static void test_ac_fail_stuck_across_wdos(void) {
  S.w.ac_fail = true;
  cc_wdp_state_t st = cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  int boots = 1;
  while (st == CC_WDP_WAIT_AC && boots < 40) {
    /* this boot: polled every 10 ms from 100 ms until the WDO at 1840 ms */
    for (cc_ms_t t = 100; t < 1840 && st == CC_WDP_WAIT_AC; t += 10) st = cc_wdp_poll(&W, &S.hal, t);
    if (st != CC_WDP_WAIT_AC) break;
    wdo_fires();
    S.now = 0;
    st = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
    boots++;
  }
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, st);
  TEST_ASSERT_EQUAL(CC_WDF_AC_SENSE, W.fail);
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts); /* one counted attempt, the failed one */
  TEST_ASSERT_TRUE(boots >= 6 && boots <= 8); /* >= 10 s of wait at 1.74 s per boot, checkpointed */
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
}
/* Q-FW-11 (lead): AC_FAIL still 1 after 10 s -> failed attempt, F_AC_SENSE. */
static void test_ac_fail_stuck_10s(void) {
  S.now = 500;
  S.w.ac_fail = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 500 + CC_WD_AC_WAIT_MAX_MS - 1));
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, 500 + CC_WD_AC_WAIT_MAX_MS));
  TEST_ASSERT_EQUAL(CC_WDF_AC_SENSE, W.fail);
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts); /* the counted attempt is the failed one */
  TEST_ASSERT_FALSE(S.hw.arm);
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
  RUN_TEST(test_ac_fail_deferrals_bounded);
  RUN_TEST(test_flag_late_is_failed_attempt);
  RUN_TEST(test_flag_late_after_write_erased_and_bounded);
  RUN_TEST(test_flag_late_then_on_time_passes);
  RUN_TEST(test_flag_race_reset_between_write_and_erase);
  RUN_TEST(test_flag_commit_durable_1200_passes);
  RUN_TEST(test_flag_commit_durable_1201_never_passes);
  RUN_TEST(test_flag_confirmation_cut_rejected);
  RUN_TEST(test_flag_needs_matching_confirmation);
  RUN_TEST(test_attempts_unreadable_is_nvs);
  RUN_TEST(test_flag_erase_loses_access);
  RUN_TEST(test_ac_fail_stuck_across_wdos);
  RUN_TEST(test_ac_fail_stuck_10s);
  RUN_TEST(test_wdo_never_arrives);
  RUN_TEST(test_arm_set_needs_reqs_low);
  RUN_TEST(test_torn_flag);
  RUN_TEST(test_kick_window);
  RUN_TEST(test_kick_first_missed);
  RUN_TEST(test_attribution);
  return UNITY_END();
}
