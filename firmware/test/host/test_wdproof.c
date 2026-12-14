/* Boot watchdog/ARM proof (§5.5; power §5.6), kick policy (§1.3), attribution. */
#include <stdio.h>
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

/* Round 2 F1: WDO before, during (torn) and after each durable write of a
 * proof attempt, with valid copies of an earlier attempt's flag and
 * confirmation in the other A/B slots. A pass needs this attempt's flag and
 * its own confirmation; nothing stale, torn or unmatched enables ARM, and
 * every failed attempt stays counted and logged. */
static void cut_matrix(bool torn) {
  /* baseline: how many slot writes boot B makes when nothing is cut */
  setUp();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  S.hw.arm = false;
  const unsigned w0 = S.hw.nwrites;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  const int nb = (int)(S.hw.nwrites - w0);
  TEST_ASSERT_TRUE(nb >= 3); /* count, flag, confirmation */
  /* lost: cut after write n < nb (a later write is lost); torn: write n tears */
  const int nmax = torn ? nb : nb - 1;
  for (int n = 1; n <= nmax; n++) {
    setUp();
    /* attempt 1 completes to the confirmation (valid F1 + C1 in NVS) */
    TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
    /* MCU-only reset: boot B (interrupted -> attempt 2), cut at write n */
    S.hw.arm = false;
    if (torn) S.hw.tear_write = n;
    else S.hw.reset_after_writes = n;
    const cc_wdp_state_t sb = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
    const bool cut = S.hw.power_cut;
    S.hw.tear_write = S.hw.reset_after_writes = 0;
    S.hw.power_cut = false;
    /* the WDO (unplanned, or the proof's own) */
    wdo_fires();
    S.now = 0;
    S.hw.nlog = 0;
    const cc_wdp_state_t sc = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
    if (!cut) {
      /* every write of boot B landed: its own flag/confirmation pass */
      TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, sb);
      TEST_ASSERT_EQUAL(CC_WDP_PASS, sc);
      continue;
    }
    char msg[48];
    snprintf(msg, sizeof(msg), "%s at write %d", torn ? "torn" : "lost", n);
    TEST_ASSERT_NOT_EQUAL_MESSAGE(CC_WDP_PASS, sc, msg);
    if (sc != CC_WDP_FAILED) {
      /* a new counted attempt: never a recovered budget */
      TEST_ASSERT_TRUE_MESSAGE(W.attempts >= 2, "attempt counted");
    }
    /* logged: an invalid/late flag, an unplanned WDO or an NVS failure */
    TEST_ASSERT_TRUE(W.flag_invalid || W.flag_late || W.episodes_unplanned || sc == CC_WDP_FAILED);
  }
}
static void test_r2_f1_cut_matrix_lost(void) { cut_matrix(false); }
static void test_r2_f1_cut_matrix_torn(void) { cut_matrix(true); }

/* Round 2 F1: a reset at the cleanup boundary of a pass (after the flag
 * erase, before the attempts reset) never passes twice on one flag. */
static void test_r2_f1_cleanup_cut(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  wdo_fires();
  S.hw.reset_after_erases = 1; /* the flag erase lands, nothing after it */
  (void)cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
  S.hw.power_cut = false;
  S.hw.reset_after_erases = 0;
  wdo_fires();
  S.hw.arm = false;
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
}

/* Round 2 F4: an unreadable flag is not a torn flag: distinct log, fail
 * closed, no ARM_SET. */
static void test_r2_f4_flag_unreadable_fails_closed(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  wdo_fires();
  S.hw.read_io[CC_KEY_WD_FLAG * 2] = true;
  const unsigned arms = S.hw.pulses[CC_PIN_ARM_SET];
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_FLAG_UNREADABLE, CC_PR_IO));
  TEST_ASSERT_EQUAL_UINT(arms, S.hw.pulses[CC_PIN_ARM_SET]);
}

/* Round 2 F4: a CRC-valid PROOF_ATTEMPTS out of range (255 would wrap to 0
 * on increment) is an NVS failure, never a fresh budget. */
static void test_r2_f4_attempts_out_of_range(void) {
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = 255;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  S.hw.wdt_rst = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  a.attempts = CC_WD_MAX_ATTEMPTS + 1;
  setUp();
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  S.hw.wdt_rst = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  a.attempts = 1;
  a.confirmed = 7; /* not a boolean */
  setUp();
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  S.hw.wdt_rst = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
}

/* Round 2 F3: read_pin is required; without it ARM is never set. */
static void test_r2_f3_no_read_pin_no_arm(void) {
  S.hal.read_pin = NULL;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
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

/* Q-FW-11 / finding 8, round 2: AC_FAIL stuck 1 under the real cadence.
 * Kicks are withheld while waiting, so a WDO resets the MCU; the wait is
 * carried across those boots and the ruled outcome is F_AC_SENSE. Round 2:
 * the bound holds against one elapsed wall clock that includes the
 * uncheckpointed tail, the WDO low time (tRST max) and the boot latency;
 * WDOs at any phase (late, or early MCU-only resets) still make progress. */
static void ac_stuck_wall(cc_ms_t boot_lat, cc_ms_t wdo_at, cc_ms_t *wall_fail, int *boots_out) {
  S.w.ac_fail = true;
  S.now = boot_lat;
  cc_ms_t wall = 0; /* wall time since the deferral began (this boot's boot_lat) */
  cc_wdp_state_t st = cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON);
  int boots = 1;
  *wall_fail = -1;
  while (boots < 200) {
    cc_ms_t t = boot_lat;
    for (t = boot_lat + 10; t <= wdo_at && st == CC_WDP_WAIT_AC; t += 10) st = cc_wdp_poll(&W, &S.hal, t);
    if (st != CC_WDP_WAIT_AC) {
      *wall_fail = wall + (t - 10 - boot_lat);
      break;
    }
    const cc_ms_t wall_running = wall + (wdo_at - boot_lat); /* last instant the firmware ran */
    wall += (wdo_at - boot_lat) + CC_WD_TRST_MAX_MS + boot_lat; /* WDO, reset low, next boot */
    wdo_fires();
    S.now = boot_lat;
    st = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
    boots++;
    if (st != CC_WDP_WAIT_AC) {
      /* the 10 s crossed while the MCU was in reset or booting: the first
       * instant it runs again is the earliest the outcome can be raised */
      TEST_ASSERT_LESS_THAN_INT64(CC_WD_AC_WAIT_MAX_MS + CC_WD_POLL_MAX_MS, wall_running);
      *wall_fail = wall;
      break;
    }
  }
  *boots_out = boots;
  /* Bound with instant flash (this helper): 10 s of wall time, plus at most
   * one dead interval (tRST max and the boot latency) in which no firmware
   * runs, plus one poll period. With slow flash the port bound is
   * CC_WD_AC_FAIL_WALL_MAX_MS (12.04 s, round 4 #2): the outcome is latched
   * at the first dispatch after a bounded dead interval, swept in
   * test_review3 (test_r3_f4_ac_fail_wall_sweep). */
  TEST_ASSERT_LESS_OR_EQUAL_INT64(CC_WD_AC_WAIT_MAX_MS + CC_WD_TRST_MAX_MS + boot_lat + CC_WD_POLL_MAX_MS, *wall_fail);
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, st);
  TEST_ASSERT_EQUAL(CC_WDF_AC_SENSE, W.fail);
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts); /* one counted attempt, the failed one */
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_WDI]); /* no pre-proof kicks */
}
static void test_ac_fail_stuck_across_wdos(void) {
  cc_ms_t wall;
  int boots;
  ac_stuck_wall(100, 1840, &wall, &boots);
  TEST_ASSERT_GREATER_OR_EQUAL_INT64(0, wall);
  TEST_ASSERT_LESS_OR_EQUAL_INT64(CC_WD_AC_WAIT_MAX_MS + 10, wall); /* wall-time bound */
}
static void test_ac_fail_stuck_early_resets(void) {
  cc_ms_t wall;
  int boots;
  ac_stuck_wall(150, 400, &wall, &boots); /* resets long before tWDU */
  TEST_ASSERT_GREATER_OR_EQUAL_INT64(0, wall);
  TEST_ASSERT_LESS_OR_EQUAL_INT64(CC_WD_AC_WAIT_MAX_MS + 10, wall);
  TEST_ASSERT_TRUE(boots < 40); /* progress on every cycle */
}
static void test_ac_fail_stuck_slow_boot(void) {
  cc_ms_t wall;
  int boots;
  ac_stuck_wall(900, 1840, &wall, &boots); /* boot latency counted too */
  TEST_ASSERT_GREATER_OR_EQUAL_INT64(0, wall);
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

/* control-spec.md §2.3 (Q-FW-49, contract v0.8l §11c HU12): PFB_OK = 0
 * with AC_FAIL clear is a loss for the proof too. Step 1 defers (no ARM on
 * the hold-up), 10 s still low -> F_AC_SENSE, and a loss on PFB_OK at step 4
 * is an interruption, not a pass or a fault. */
static void test_pfb_loss_defers_step1(void) {
  S.w.pfb_false_loss = true; /* PFB_OK = 0, AC_FAIL clear */
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_FALSE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 100));
  S.w.pfb_false_loss = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, 200));
  TEST_ASSERT_TRUE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
}
static void test_pfb_loss_stuck_10s_ac_sense(void) {
  S.now = 500;
  S.w.pfb_false_loss = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 500 + CC_WD_AC_WAIT_MAX_MS - 1));
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, 500 + CC_WD_AC_WAIT_MAX_MS));
  TEST_ASSERT_EQUAL(CC_WDF_AC_SENSE, W.fail);
  TEST_ASSERT_FALSE(S.hw.arm);
}
/* the deferral carried across a WDO resumes on PFB_OK = 0 too */
static void test_pfb_loss_resume_across_wdo(void) {
  S.w.pfb_false_loss = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 1500)); /* checkpointed */
  wdo_fires();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts); /* the same counted attempt */
  TEST_ASSERT_FALSE(S.hw.arm);
}
static void test_pfb_loss_at_step4_interrupted(void) {
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  wdo_fires();
  S.w.pfb_false_loss = true;
  const cc_wdp_state_t r = cc_wdp_boot(&W, &S.hal, CC_RST_OTHER);
  TEST_ASSERT_TRUE(W.interrupted);
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, r);
  TEST_ASSERT_NOT_EQUAL(CC_WDP_FAILED, r);
  TEST_ASSERT_EQUAL_UINT(0, W.episodes_intentional);
}

/* Round 9 #1: the first read is good and PFB_OK falls before the read after
 * CLR_WDR (the newest before the arm decision): no ARM edge, the deferral
 * path, and its 10 s bound */
static void test_r9_1_pfb_low_second_read_no_arm(void) {
  S.now = 300;
  S.w.pfb_loss_after_pulse = 1 + CC_PIN_CLR_WDR;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.pulses[CC_PIN_CLR_WDR]); /* the first read was good */
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
  TEST_ASSERT_FALSE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts);
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 300 + CC_WD_AC_WAIT_MAX_MS - 1));
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, 300 + CC_WD_AC_WAIT_MAX_MS));
  TEST_ASSERT_EQUAL(CC_WDF_AC_SENSE, W.fail);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.pulses[CC_PIN_ARM_SET]);
}
/* Round 9 #1: a loss seen immediately after the arm edge: no flag (no proof
 * evidence), the deferral; the WDO that follows resumes the same counted
 * attempt, and no PASS can come from it */
static void test_r9_1_pfb_low_after_arm_edge(void) {
  S.w.pfb_loss_after_pulse = 1 + CC_PIN_ARM_SET;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_EQUAL_UINT(1, S.hw.pulses[CC_PIN_ARM_SET]);
  cc_wd_flag_t f;
  TEST_ASSERT_EQUAL(CC_PR_ABSENT, cc_rec_read(&S.hal, CC_KEY_WD_FLAG, CC_WD_FLAG_SCHEMA, &f, sizeof(f), NULL));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_poll(&W, &S.hal, 1500)); /* checkpointed */
  wdo_fires(); /* kicks withheld: the WDO clears ARM */
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_AC, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT8(1, W.attempts); /* the same counted attempt */
  TEST_ASSERT_FALSE(W.flag_found);
  TEST_ASSERT_EQUAL_UINT(0, W.episodes_intentional);
  /* AC back: a new counted attempt, which can pass on its own evidence */
  S.w.pfb_false_loss = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, 200));
  TEST_ASSERT_EQUAL_UINT8(2, W.attempts);
}

/* WDO never arrives: F_WDT_SELFTEST after 2.5 s. */static void test_wdo_never_arrives(void) {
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

/* ================================================================ */
/* Q-FW-67(b) (lead ruling, round 11b). At the post-WDO boot read HOLD_TRIP =
 * 1 inside the 1.3 s boot grace is inconclusive: no pass, no ARM, the
 * attempt stays counted and is marked; a fresh read once the grace has ended
 * decides: still set -> F_WDT_SELFTEST; clear -> retry by a new counted
 * attempt across the WDO that follows (kicks withheld), with fresh evidence. */
static unsigned arm_pulses(void) { return S.hw.pulses[CC_PIN_ARM_SET]; }
/* attempt 1 armed and committed at a cold boot, then its WDO */
static void armed_then_wdo(void) {
  S.now = 0;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  wdo_fires();
}
/* the post-WDO boot reads HOLD_TRIP = 1 at 100 ms: inconclusive */
static void eval_in_grace_trip(uint8_t attempts) {
  S.hw.hold_trip = true;
  S.now = 100;
  const unsigned arms = arm_pulses();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.grace_inconclusive);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_GRACE, 0));
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses()); /* never ARM_SET */
  TEST_ASSERT_FALSE(S.hw.arm);
  TEST_ASSERT_EQUAL_UINT(0, W.episodes_intentional);
  const cc_wd_att_t a = read_att();
  TEST_ASSERT_EQUAL_UINT8(attempts, a.attempts); /* counted */
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, a.late); /* round 11c #2: unqualified */
  TEST_ASSERT_EQUAL_UINT8(0, a.confirmed); /* this attempt's evidence is spent */
  /* nothing is decided inside the grace (the trip still asserted here) */
  S.hw.hold_trip = true;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_poll(&W, &S.hal, 1200));
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS - 1));
}
/* the fresh read after the grace sees HOLD_TRIP clear: retry pending */
static void grace_clears(void) {
  S.hw.hold_trip = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS));
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_GRACE, 1));
  TEST_ASSERT_NOT_EQUAL(CC_WDP_PASS, W.state);
  TEST_ASSERT_FALSE(S.hw.arm);
  /* round 11c #2: only now, after the fresh post-grace read, is the retry qualified */
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_QUALIFIED, read_att().late);
}
/* the retry boot: the marker is found (no flag), a new counted attempt arms */
static void retry_boot(uint8_t attempts) {
  wdo_fires();
  S.now = 50;
  S.hw.nlog = 0;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.grace_retry);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_GRACE, 3));
  TEST_ASSERT_EQUAL_UINT(0, W.episodes_unplanned); /* planned: not an unplanned WDO */
  TEST_ASSERT_FALSE(W.flag_late);
  TEST_ASSERT_EQUAL_UINT8(attempts, W.attempts);
  TEST_ASSERT_TRUE(S.hw.arm); /* fresh evidence: a new arm, flag and WDO */
}

/* the reviewer's builder repro: asserted at 100 ms, cleared at 1300 ms ->
 * the retry runs and passes on fresh evidence */
static void test_r11b_1_in_grace_trip_retry_passes(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  grace_clears();
  retry_boot(2);
  wdo_fires();
  S.now = 100; /* HOLD_TRIP clear at the new post-WDO read */
  TEST_ASSERT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL_UINT(1, W.episodes_intentional);
  TEST_ASSERT_EQUAL_UINT8(0, read_att().attempts); /* budget reset by the pass */
}
/* a trip still asserted after the grace: terminal F_WDT_SELFTEST, no ARM */
static void test_r11b_1_trip_after_grace_terminal(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  S.hw.hold_trip = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_GRACE, 2));
  TEST_ASSERT_FALSE(S.hw.arm);
  /* terminal: further polls never leave FAILED */
  S.hw.hold_trip = false;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, 2000));
  /* round 11c #2: the marker is still unqualified */
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, read_att().late);
}
/* the post-WDO read itself already after the grace (slow boot): terminal
 * at once, as before Q-FW-67 */
static void test_r11b_1_boot_read_after_grace_terminal(void) {
  armed_then_wdo();
  S.hw.hold_trip = true;
  S.now = CC_HOLD_BOOT_GRACE_MS;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  TEST_ASSERT_FALSE(W.grace_inconclusive);
}
/* the inconclusive path never passes on other bad evidence: the remaining
 * step 4 checks run first (V_DRV_PG still 1 here) */
static void test_r11b_1_other_evidence_still_terminal(void) {
  armed_then_wdo();
  S.hw.hold_trip = true;
  S.hw.arm = true; /* ARM (and V_DRV_PG) still 1 after the WDO */
  S.now = 100;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_FALSE(W.grace_inconclusive);
}
/* retry exhaustion: an in-grace trip on every attempt (each clearing after
 * the grace) ends in F_WDT_SELFTEST once CC_WD_MAX_ATTEMPTS are spent */
static void test_r11b_1_retry_exhaustion(void) {
  armed_then_wdo();
  for (uint8_t n = 1; n < CC_WD_MAX_ATTEMPTS; n++) {
    eval_in_grace_trip(n);
    grace_clears();
    retry_boot((uint8_t)(n + 1));
    wdo_fires();
  }
  eval_in_grace_trip(CC_WD_MAX_ATTEMPTS);
  grace_clears();
  wdo_fires();
  S.now = 50;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  TEST_ASSERT_FALSE(S.hw.arm);
}
/* the marker value is bounded: anything above CC_WD_LATE_MAX is an NVS
 * failure, never a fresh budget */
static void test_r11b_1_marker_bounded(void) {
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = 1;
  a.late = CC_WD_LATE_MAX + 1;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  S.hw.wdt_rst = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
}

/* ================================================================ */
/* Round 11c #1 (RETURN #5 7712820296). HOLD_TRIP is classified by the
 * acquisition time of its sample, not by when it is processed. The reviewer's
 * builder repro: sampled at 1295 ms, slow flash (20 ms per erase, 5 ms per
 * write) pushes the decision to >= 1315 ms: still inconclusive, and a fresh
 * read after the grace decides. */
static void test_r11c_1_sample_time_not_processing_time(void) {
  armed_then_wdo();
  S.hw.hold_trip = true;
  S.hw.erase_delay_ms = 20;
  S.hw.write_delay_ms = 5;
  S.now = 1295;
  const unsigned arms = arm_pulses();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(S.now >= 1315); /* processed after the boundary */
  TEST_ASSERT_TRUE(W.grace_inconclusive);
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses());
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, read_att().late);
  /* the fresh post-grace read decides: cleared -> qualified */
  S.hw.hold_trip = false;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_WDO, cc_wdp_poll(&W, &S.hal, S.now));
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_QUALIFIED, read_att().late);
}
/* the same slow flash with a sample at 1299 ms: inconclusive; a fresh
 * asserted sample at 1300 ms stays terminal at once (slow flash or not) */
static void test_r11c_1_boundary_pair(void) {
  armed_then_wdo();
  S.hw.hold_trip = true;
  S.hw.erase_delay_ms = 20;
  S.now = CC_HOLD_BOOT_GRACE_MS - 1;
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  setUp();
  armed_then_wdo();
  S.hw.hold_trip = true;
  S.hw.erase_delay_ms = 20;
  S.now = CC_HOLD_BOOT_GRACE_MS;
  const unsigned arms = arm_pulses();
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  TEST_ASSERT_FALSE(W.grace_inconclusive);
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses());
}

/* ================================================================ */
/* Round 11c #2. A pending (unqualified) grace marker never authorizes a
 * re-arm across a reset; only a fresh post-grace read with HOLD_TRIP = 0,
 * made durable as QUALIFIED, does. Each case crosses the following WDO. */
/* the next boot finds PENDING: no CLR_WDR/ARM_SET, one more counted attempt,
 * waits for a fresh post-grace read */
static void requalify_boot(uint8_t attempts, bool trip) {
  wdo_fires();
  S.hw.hold_trip = trip;
  S.now = 50;
  S.hw.nlog = 0;
  const unsigned arms = arm_pulses();
  if (attempts > CC_WD_MAX_ATTEMPTS) {
    TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
    TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  } else {
    TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
    TEST_ASSERT_TRUE(W.grace_requalify);
    TEST_ASSERT_FALSE(W.grace_retry);
    TEST_ASSERT_TRUE(sim_log_has(&S, CC_LOG_WD_GRACE, 4));
    TEST_ASSERT_EQUAL_UINT(0, W.episodes_unplanned);
    TEST_ASSERT_FALSE(W.flag_late); /* not a late-commit attempt either */
    const cc_wd_att_t a = read_att();
    TEST_ASSERT_EQUAL_UINT8(attempts, a.attempts); /* counted */
    TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, a.late);
    /* nothing decided inside the grace */
    TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS - 1));
  }
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses()); /* never ARM_SET */
  TEST_ASSERT_FALSE(S.hw.arm);
}
/* (a) skipped poll: the WDO (or any reset) comes before the post-grace read */
static void test_r11c_2_skipped_poll_no_rearm(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  requalify_boot(2, false); /* trip gone by now: still no arm on this boot */
  /* the fresh read qualifies; only the boot after that retries and arms */
  grace_clears();
  retry_boot(3);
}
/* (b) the post-grace read asserted (terminal on that boot), then the WDO:
 * no arm on the following boot with HOLD_TRIP still high; bounded */
static void test_r11c_2_asserted_then_wdo_no_rearm(void) {
  const unsigned arms0 = 0;
  armed_then_wdo();
  const unsigned arms1 = arm_pulses();
  TEST_ASSERT_TRUE(arms1 > arms0);
  eval_in_grace_trip(1);
  for (uint8_t n = 2; n <= CC_WD_MAX_ATTEMPTS + 1; n++) {
    S.hw.hold_trip = true;
    TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS));
    TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, read_att().late);
    requalify_boot(n, true);
    if (W.state == CC_WDP_FAILED) break;
  }
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, W.state);
  TEST_ASSERT_EQUAL_UINT(arms1, arm_pulses()); /* no ARM_SET after the first attempt */
}
/* (c) the post-grace read unreadable: fail closed, PENDING kept, no re-arm */
static void test_r11c_2_unreadable_then_wdo_no_rearm(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  S.w.status_fail = true;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS));
  TEST_ASSERT_EQUAL(CC_WDF_SELFTEST, W.fail);
  S.w.status_fail = false;
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, read_att().late);
  requalify_boot(2, true);
}
/* (d) the successful case across the WDO: QUALIFIED durable before the WDO,
 * the next boot retries (new counted attempt, fresh ARM) and passes */
static void test_r11c_2_qualified_retry_passes(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  grace_clears();
  retry_boot(2);
  TEST_ASSERT_EQUAL_UINT8(0, read_att().late); /* the marker is consumed by the retry */
  wdo_fires();
  S.now = 100;
  TEST_ASSERT_EQUAL(CC_WDP_PASS, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
}
/* (e) the QUALIFIED write torn by the WDO: the older PENDING copy wins and
 * the next boot re-qualifies without arming */
static void test_r11c_2_qualified_write_torn_no_rearm(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  S.hw.hold_trip = false;
  S.hw.write_delay_ms = 100;
  S.hw.wdo_deadline = CC_WD_TWDU_MIN_MS;
  S.now = CC_HOLD_BOOT_GRACE_MS;
  (void)cc_wdp_poll(&W, &S.hal, S.now);
  TEST_ASSERT_TRUE(S.hw.power_cut);
  S.hw.power_cut = false;
  S.hw.wdo_deadline = 0;
  S.hw.write_delay_ms = 0;
  requalify_boot(2, false);
}
/* (f) a failed QUALIFIED write: fail closed, no re-arm on the next boot */
static void test_r11c_2_qualified_write_fails_no_rearm(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  S.hw.hold_trip = false;
  S.hw.fail_writes = 1;
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS));
  TEST_ASSERT_EQUAL(CC_WDF_NVS, W.fail);
  requalify_boot(2, false);
}
/* (g) a cold power-on keeps PENDING: no arm on the cold boot either */
static void test_r11c_2_cold_boot_keeps_pending(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  /* power cycle: MCU and latches reset, NVS kept */
  S.hw.wdt_rst = false;
  S.hw.arm = false;
  S.hw.gap = true;
  S.hw.hold_trip = false;
  S.now = 50;
  const unsigned arms = arm_pulses();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_boot(&W, &S.hal, CC_RST_POWER_ON));
  TEST_ASSERT_TRUE(W.grace_requalify);
  TEST_ASSERT_EQUAL_UINT8(1, read_att().attempts); /* count restarted, then this one */
  TEST_ASSERT_EQUAL_UINT8(CC_WD_LATE_PENDING, read_att().late);
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses());
}
/* (h) a stray flag with a PENDING record (no confirmation): invalid flag,
 * and still no re-arm */
static void test_r11c_2_flag_with_pending_no_rearm(void) {
  armed_then_wdo(); /* flag + confirmation of attempt 1 in NVS */
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = 1;
  a.late = CC_WD_LATE_PENDING;
  TEST_ASSERT_EQUAL(CC_PR_OK, cc_rec_write(&S.hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, &a, sizeof(a)));
  S.now = 50;
  const unsigned arms = arm_pulses();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_boot(&W, &S.hal, CC_RST_OTHER));
  TEST_ASSERT_TRUE(W.flag_invalid);
  TEST_ASSERT_TRUE(W.grace_requalify);
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses());
}
/* (i) a planned proof request while PENDING: no arm, re-qualifies */
static void test_r11c_2_planned_with_pending_no_rearm(void) {
  armed_then_wdo();
  eval_in_grace_trip(1);
  S.w.status_fail = true; /* the post-grace read fails */
  TEST_ASSERT_EQUAL(CC_WDP_FAILED, cc_wdp_poll(&W, &S.hal, CC_HOLD_BOOT_GRACE_MS));
  S.w.status_fail = false;
  const unsigned arms = arm_pulses();
  TEST_ASSERT_EQUAL(CC_WDP_WAIT_GRACE, cc_wdp_planned(&W, &S.hal, CC_LR_OTA));
  TEST_ASSERT_EQUAL_UINT(arms, arm_pulses());
}

int main(void) {  UNITY_BEGIN();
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
  RUN_TEST(test_ac_fail_stuck_early_resets);
  RUN_TEST(test_ac_fail_stuck_slow_boot);
  RUN_TEST(test_r2_f1_cut_matrix_lost);
  RUN_TEST(test_r2_f1_cut_matrix_torn);
  RUN_TEST(test_r2_f1_cleanup_cut);
  RUN_TEST(test_r2_f4_flag_unreadable_fails_closed);
  RUN_TEST(test_r2_f4_attempts_out_of_range);
  RUN_TEST(test_r2_f3_no_read_pin_no_arm);
  RUN_TEST(test_ac_fail_stuck_10s);
  RUN_TEST(test_pfb_loss_defers_step1);
  RUN_TEST(test_pfb_loss_stuck_10s_ac_sense);
  RUN_TEST(test_pfb_loss_resume_across_wdo);
  RUN_TEST(test_pfb_loss_at_step4_interrupted);
  RUN_TEST(test_r9_1_pfb_low_second_read_no_arm);
  RUN_TEST(test_r9_1_pfb_low_after_arm_edge);
  RUN_TEST(test_wdo_never_arrives);
  RUN_TEST(test_arm_set_needs_reqs_low);
  RUN_TEST(test_torn_flag);
  RUN_TEST(test_kick_window);
  RUN_TEST(test_kick_first_missed);
  RUN_TEST(test_attribution);
  RUN_TEST(test_r11b_1_in_grace_trip_retry_passes);
  RUN_TEST(test_r11b_1_trip_after_grace_terminal);
  RUN_TEST(test_r11b_1_boot_read_after_grace_terminal);
  RUN_TEST(test_r11b_1_other_evidence_still_terminal);
  RUN_TEST(test_r11b_1_retry_exhaustion);
  RUN_TEST(test_r11b_1_marker_bounded);
  RUN_TEST(test_r11c_1_sample_time_not_processing_time);
  RUN_TEST(test_r11c_1_boundary_pair);
  RUN_TEST(test_r11c_2_skipped_poll_no_rearm);
  RUN_TEST(test_r11c_2_asserted_then_wdo_no_rearm);
  RUN_TEST(test_r11c_2_unreadable_then_wdo_no_rearm);
  RUN_TEST(test_r11c_2_qualified_retry_passes);
  RUN_TEST(test_r11c_2_qualified_write_torn_no_rearm);
  RUN_TEST(test_r11c_2_qualified_write_fails_no_rearm);
  RUN_TEST(test_r11c_2_cold_boot_keeps_pending);
  RUN_TEST(test_r11c_2_flag_with_pending_no_rearm);
  RUN_TEST(test_r11c_2_planned_with_pending_no_rearm);
  return UNITY_END();
}
