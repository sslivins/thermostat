/* R_S protection self-test schedule, outcome and durable failure latch,
 * contract §12a H-RS-ST and lead ruling Q-FW-58 (see cc_rsst.h). */
#include "cc/cc_rsst.h"

#include <string.h>

#include "cc/cc_persist.h"

void cc_rsst_init(cc_rsst_t *s) {
  memset(s, 0, sizeof(*s));
  s->last_pass = CC_NEVER;
  s->retry_at = CC_NEVER;
  s->rec = 0;
}

static void rtc_rs(const cc_hal_t *hal, uint32_t v) {
  if (hal->rtc_rs_read && hal->rtc_rs_write) hal->rtc_rs_write(hal->ctx, v);
}

static void rs_log(const cc_hal_t *hal, int32_t code, int32_t b) {
  if (hal->log) hal->log(hal->ctx, CC_LOG_FAULT, code, b);
}

void cc_rsst_boot(cc_rsst_t *s, const cc_hal_t *hal, cc_ms_t now) {
  cc_rsst_init(s);
  s->boot_at = now;
  /* round 11 #1: the retained RTC word is mandatory for an output-capable
   * port; without it a FAIL would not survive a warm reset before flash
   * confirms it, so outputs are never allowed (cc_rsst_ok false) */
  s->no_rtc = !(hal->rtc_rs_read && hal->rtc_rs_write);
  if (s->no_rtc) rs_log(hal, 82, 0);
  cc_rsst_rec_t r;
  memset(&r, 0, sizeof r);
  const cc_pr_t pr = cc_rec_read(hal, CC_KEY_RSST, CC_RSST_SCHEMA, &r, sizeof r, NULL);
  int32_t why = 0;
  if (pr == CC_PR_ABSENT) {
    /* both copies cleanly absent (cc_rec_read returns ABSENT only then; a
     * torn first write reads CORRUPT): never written, no failure */
    s->rec = 0;
  } else if (pr == CC_PR_OK && r.failed <= 1 && !cc_rec_has_torn_copy(hal, CC_KEY_RSST)) {
    s->rec = (int8_t)r.failed;
    s->failed = r.failed == 1;
    if (s->failed) why = 1;
  } else {
    /* unreadable, other schema, invalid value or an interrupted write: the
     * failure may have been the record being written; fail safe */
    s->failed = true;
    s->rec = -1;
    why = 2;
  }
  if (hal->rtc_rs_read && hal->rtc_rs_write) {
    uint32_t w = 0;
    if (!hal->rtc_rs_read(hal->ctx, &w)) {
      hal->rtc_rs_write(hal->ctx, CC_RTC_RS_CLEAR); /* power-on: define the word */
    } else if (w != CC_RTC_RS_CLEAR) {
      /* SET (failure not yet confirmed in flash) or corrupt */
      s->failed = true;
      if (why == 0) why = w == CC_RTC_RS_SET ? 3 : 4;
      if (s->rec == 1) {
        hal->rtc_rs_write(hal->ctx, CC_RTC_RS_CLEAR); /* already stored */
      } else {
        s->rtc_pending = true; /* stays SET until the record is confirmed */
        s->rec = -1;
      }
    }
  }
  if (s->failed) rs_log(hal, 80, why);
}

bool cc_rsst_due(const cc_rsst_t *s, cc_ms_t now) {
  if (s->running || s->clear_pass) return false;
  if (s->failed && !s->clear_auth) return false; /* no automatic retest */
  if (s->retry_at != CC_NEVER) return now >= s->retry_at;
  if (!s->passed) return true; /* power-on (or authorised) test */
  return now - s->last_pass >= CC_RSST_SCHED_MS;
}

void cc_rsst_start(cc_rsst_t *s) { s->running = true; }

void cc_rsst_result(cc_rsst_t *s, const cc_hal_t *hal, cc_ms_t now, cc_rsst_result_t r) {
  s->running = false;
  switch (r) {
    case CC_RSST_PASS:
      s->passed = true;
      s->last_pass = now;
      s->retry_at = CC_NEVER;
      if (s->failed) s->clear_pass = s->clear_auth; /* the latch drops once stored */
      break;
    case CC_RSST_FAIL:
      /* round 11 #1: a confirmed FAIL always sets the warm-reset-durable RTC
       * word and requests a flash write, whatever stale clear, retest or
       * cached-record state exists: the cached rec can be stale (a cleared
       * record may have landed with a failed read-back), so it is never
       * trusted to skip either. Synchronous, before any output step or
       * flash attempt (round 10 #5). */
      s->failed = true;
      s->rec = -1; /* to be stored */
      rtc_rs(hal, CC_RTC_RS_SET);
      s->rtc_pending = true;
      s->clear_auth = false;
      s->clear_pass = false;
      s->passed = false;
      s->retry_at = CC_NEVER;
      break;
    case CC_RSST_ABORTED:
    default:
      s->retry_at = now + (cc_rsst_overdue(s, now) ? CC_RSST_RETRY_OVD_MS : CC_RSST_RETRY_MS);
      break;
  }
}

bool cc_rsst_ok(const cc_rsst_t *s, cc_ms_t now) {
  if (s->no_rtc) return false; /* round 11 #1: no retained word, no outputs (fail closed) */
  if (s->failed || !s->passed) return false;
  return now - s->last_pass <= CC_RSST_OPEN_MS;
}

bool cc_rsst_overdue(const cc_rsst_t *s, cc_ms_t now) {
  if (s->failed) return false; /* the failure is the fault */
  return now - (s->passed ? s->last_pass : s->boot_at) > CC_RSST_PERIOD_MS;
}

void cc_rsst_installer_clear(cc_rsst_t *s) {
  if (!s->failed) return;
  s->clear_auth = true;
  s->clear_pass = false;
  s->passed = false;
  s->retry_at = CC_NEVER;
}

void cc_rsst_persist(cc_rsst_t *s, const cc_hal_t *hal, bool flash_ok) {
  const int8_t want = (s->failed && !s->clear_pass) ? 1 : 0;
  s->deferred = false;
  if (s->rec == want) return;
  if (want == 1 && !s->rtc_pending) {
    rtc_rs(hal, CC_RTC_RS_SET); /* before the flash write (and through a deferral) */
    s->rtc_pending = true;
  }
  if (!flash_ok) {
    /* round 11b #2: no ordinary flash operation starts in lost, shutdown or
     * the hold; the outputs are already inhibited and the RTC word holds a
     * FAIL through a warm reset. Written at the next flash window. */
    s->deferred = true;
    if (s->ndefer < UINT32_MAX) s->ndefer++;
    return;
  }
  cc_rsst_rec_t r;
  memset(&r, 0, sizeof r);
  r.failed = (uint8_t)want;
  (void)cc_rec_write(hal, CC_KEY_RSST, CC_RSST_SCHEMA, &r, sizeof r);
  /* confirm by an independent read of the stored record */
  cc_rsst_rec_t b;
  memset(&b, 0xFF, sizeof b);
  if (cc_rec_read(hal, CC_KEY_RSST, CC_RSST_SCHEMA, &b, sizeof b, NULL) == CC_PR_OK && b.failed == (uint8_t)want) {
    s->rec = want;
    s->wfail = 0;
    s->f_storage = false;
    if (s->rtc_pending) {
      rtc_rs(hal, CC_RTC_RS_CLEAR);
      s->rtc_pending = false;
    }
    if (want == 0 && s->clear_pass) {
      s->failed = false;
      s->clear_auth = false;
      s->clear_pass = false;
    }
    return;
  }
  if (s->wfail < 255) s->wfail++;
  /* round 11 #1: an unconfirmed write leaves the stored value unknown (the
   * record may have landed with only the read-back failing), so the cached
   * value is dropped and the next call writes again */
  s->rec = -1;
  if (s->wfail >= CC_RSST_WFAIL_MAX && !s->f_storage) {
    s->f_storage = true;
    rs_log(hal, 81, s->wfail);
  }
}