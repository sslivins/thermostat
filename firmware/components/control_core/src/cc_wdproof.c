#include "cc/cc_wdproof.h"

#include <string.h>

#include "cc/cc_persist.h"

#define WD_FLAG_SCHEMA CC_WD_FLAG_SCHEMA
#define WD_ATT_SCHEMA 2 /* {attempts, late} (Q-FW-20) */

static void logx(const cc_hal_t *hal, cc_log_ev_t ev, int32_t a, int32_t b) {
  if (hal->log) hal->log(hal->ctx, ev, a, b);
}

static cc_wdp_state_t fail(cc_wdp_t *w, cc_wdf_t f) {
  w->state = CC_WDP_FAILED;
  w->fail = f;
  return w->state;
}

static bool read_st(const cc_hal_t *hal, cc_status_t *st) {
  memset(st, 0, sizeof(*st));
  return hal->read_status(hal->ctx, st);
}

/* PROOF_ATTEMPTS record. `late` marks that the previous attempt's flag commit
 * was later than CC_WD_FLAG_COMMIT_MAX_MS (Q-FW-20): that attempt failed and
 * its flag was erased, so the WDO it was waiting for is not unplanned. */
typedef struct {
  uint8_t attempts;
  uint8_t late;
} wd_att_t;

static wd_att_t load_att(const cc_hal_t *hal) {
  wd_att_t a;
  if (cc_rec_read(hal, CC_KEY_WD_ATTEMPTS, WD_ATT_SCHEMA, &a, sizeof(a), NULL) != CC_PR_OK) memset(&a, 0, sizeof(a));
  return a;
}

static bool store_att(const cc_hal_t *hal, uint8_t attempts, bool late) {
  const wd_att_t a = {attempts, (uint8_t)(late ? 1 : 0)};
  return cc_rec_write(hal, CC_KEY_WD_ATTEMPTS, WD_ATT_SCHEMA, &a, sizeof(a)) == CC_PR_OK;
}

/* Q-FW-20 (lead): a flag commit later than 1.20 s after reset release is a
 * failed proof outcome; late evidence is never good. The flag is erased (or
 * never written) so the next boot cannot pass on it, the attempt stays
 * counted and the late marker is recorded. The WDO still follows (kicks are
 * withheld); the next boot logs flag_late and starts a new counted attempt,
 * so a repeatedly late commit ends in F_WDT_SELFTEST after
 * CC_WD_MAX_ATTEMPTS. A WDO between a late write and its erase cannot pass:
 * the flag on flash is unsealed (or sealed with a late t_commit), so the
 * boot read rejects it and the erase is only cleanup. */
static cc_wdp_state_t flag_late(cc_wdp_t *w, const cc_hal_t *hal, bool written) {
  w->flag_late = true;
  if (written && cc_rec_erase(hal, CC_KEY_WD_FLAG) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  if (!store_att(hal, w->attempts, true)) return fail(w, CC_WDF_NVS);
  logx(hal, CC_LOG_WD_FLAG_LATE, (int32_t)w->t_flag, w->attempts);
  w->state = CC_WDP_WAIT_WDO;
  return w->state;
}

/* Step 1 after the count (CLR_WDR edge and witness) and step 2. */
static cc_wdp_state_t step1_clear_and_arm(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  cc_status_t st;
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  if (st.ac_fail) {
    w->state = CC_WDP_WAIT_AC;
    w->t_wait_ac = hal->now_ms(hal->ctx);
    return w->state;
  }
  hal->pulse(hal->ctx, CC_PIN_CLR_WDR);
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  if (st.wdt_rst || st.acf_seen) return fail(w, CC_WDF_LATCH);
  const bool wit_wdt = st.wdt_rst, wit_acf = st.acf_seen;
  /* step 2: ARM_SET with every REQ low (caller guarantees; read back here) */
  for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++)
    if (hal->read_pin(hal->ctx, (cc_pin_t)p)) return fail(w, CC_WDF_SELFTEST);
  hal->pulse(hal->ctx, CC_PIN_ARM_SET);
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  if (!st.arm || !st.v_drv_pg) return fail(w, CC_WDF_ARM_STUCK);
  cc_wd_flag_t f;
  memset(&f, 0, sizeof(f));
  f.proof_seq = ++w->seq;
  f.wdt_rst = wit_wdt;
  f.acf_seen = wit_acf;
  f.arm = 1;
  f.v_drv_pg = 1;
  f.reason = (uint8_t)reason;
  f.attempt = w->attempts;
  f.committed = 0;
  /* Already past the deadline: do not write evidence that would be late. */
  w->t_flag = hal->now_ms(hal->ctx);
  if (w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS) return flag_late(w, hal, false);
  /* Evidence write; no status read after it. */
  if (cc_rec_write(hal, CC_KEY_WD_FLAG, WD_FLAG_SCHEMA, &f, sizeof(f)) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  w->t_flag = hal->now_ms(hal->ctx);
  if (w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS) return flag_late(w, hal, true);
  /* Seal: the commit time travels with the flag and is validated on read. */
  f.committed = 1;
  f.t_commit_ms = (uint32_t)w->t_flag;
  if (cc_rec_write(hal, CC_KEY_WD_FLAG, WD_FLAG_SCHEMA, &f, sizeof(f)) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  w->state = CC_WDP_WAIT_WDO;
  return w->state;
}

static cc_wdp_state_t step1(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  /* Count first, read back (an attempt is counted before anything it could repeat). */
  w->attempts = (uint8_t)(load_att(hal).attempts + 1);
  if (w->attempts > CC_WD_MAX_ATTEMPTS) return fail(w, CC_WDF_SELFTEST);
  if (!store_att(hal, w->attempts, false) || load_att(hal).attempts != w->attempts) return fail(w, CC_WDF_NVS);
  w->pending_reason = reason;
  return step1_clear_and_arm(w, hal, reason);
}

static cc_wdp_state_t step0(cc_wdp_t *w, const cc_hal_t *hal, cc_rst_reason_t esp, const cc_status_t *st) {
  const bool cold = esp == CC_RST_POWER_ON && !st->wdt_rst;
  if (cold) {
    if (!store_att(hal, 0, false)) return fail(w, CC_WDF_NVS);
    if (st->arm) return fail(w, CC_WDF_ARM_STUCK);
    if (!st->gap) return fail(w, CC_WDF_AC_SENSE);
  } else if (st->arm) {
    logx(hal, CC_LOG_PREV_SESSION_ARMED, (int32_t)esp, 0);
  }
  return step1(w, hal, CC_LR_WATCHDOG_TEST);
}

cc_wdp_state_t cc_wdp_boot(cc_wdp_t *w, const cc_hal_t *hal, cc_rst_reason_t esp) {
  const uint32_t seq = w->seq;
  memset(w, 0, sizeof(*w));
  w->seq = seq;
  cc_status_t st;
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);

  cc_wd_flag_t f;
  const cc_pr_t pr = cc_rec_read(hal, CC_KEY_WD_FLAG, WD_FLAG_SCHEMA, &f, sizeof(f), NULL);
  w->flag_found = pr == CC_PR_OK;
  if (!w->flag_found) {
    if (pr != CC_PR_ABSENT) (void)cc_rec_erase(hal, CC_KEY_WD_FLAG); /* torn flag: a WDO during the commit */
    const wd_att_t prev = load_att(hal);
    if (st.wdt_rst && prev.late) {
      /* The WDO of an attempt whose flag commit was late (Q-FW-20): that
       * attempt failed and stays counted; not an unplanned episode. */
      w->flag_late = true;
      logx(hal, CC_LOG_WD_FLAG_LATE, -1, prev.attempts);
    } else if (st.wdt_rst) {
      /* WDO before the commit (or a hang): unplanned, a new attempt. */
      w->episodes_unplanned = 1;
      logx(hal, CC_LOG_WDO_UNPLANNED, (int32_t)esp, 0);
    }
    w->last_reset = cc_attribute_reset(esp, st.wdt_rst, false, false, CC_LR_WATCHDOG_TEST, false, false);
    return step0(w, hal, esp, &st);
  }

  /* step 4: erase the flag first, then evaluate. */
  w->seq = f.proof_seq;
  if (cc_rec_erase(hal, CC_KEY_WD_FLAG) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  /* Q-FW-20: validate the commit against the counted attempt. An unsealed
   * flag, a commit later than 1.20 s or a flag of another attempt is not
   * evidence: that attempt failed and stays counted; a new attempt starts. */
  const wd_att_t cur = load_att(hal);
  if (!f.committed || f.t_commit_ms > CC_WD_FLAG_COMMIT_MAX_MS || f.attempt != cur.attempts) {
    w->flag_invalid = true;
    w->flag_late = true;
    logx(hal, CC_LOG_WD_FLAG_LATE, f.committed ? (int32_t)f.t_commit_ms : -1, cur.attempts);
    w->last_reset = cc_attribute_reset(esp, st.wdt_rst, false, false, CC_LR_WATCHDOG_TEST, false, false);
    return step0(w, hal, esp, &st);
  }
  const bool valid_witness = f.wdt_rst == 0 && f.acf_seen == 0 && f.arm == 1 && f.v_drv_pg == 1;
  if (!st.wdt_rst || st.acf_seen) {
    /* interrupted: an MCU-only reset or power interruption before the WDO,
     * or an AC_FAIL during the proof. Not a pass, not a fault. */
    w->interrupted = true;
    w->last_reset = cc_attribute_reset(esp, st.wdt_rst, true, false, (cc_last_reset_t)f.reason, false, false);
    return step0(w, hal, esp, &st);
  }
  if (st.arm) return fail(w, CC_WDF_ARM_STUCK);
  if (!st.gap) return fail(w, CC_WDF_SELFTEST);
  if (!valid_witness || st.v_drv_pg || st.hold_trip || !st.sup_ok) return fail(w, CC_WDF_SELFTEST);

  /* step 5: clear and re-witness 1 -> 0 */
  hal->pulse(hal->ctx, CC_PIN_CLR_WDR);
  cc_status_t st2;
  if (!read_st(hal, &st2)) return fail(w, CC_WDF_SELFTEST);
  if (st2.wdt_rst) return fail(w, CC_WDF_LATCH);
  if (!store_att(hal, 0, false)) return fail(w, CC_WDF_NVS);
  w->episodes_intentional = 1;
  w->last_reset = cc_attribute_reset(esp, true, true, true, (cc_last_reset_t)f.reason, false, false);
  w->wdo_follow = f.reason != CC_LR_WATCHDOG_TEST;
  w->state = CC_WDP_PASS;
  return w->state;
}

cc_wdp_state_t cc_wdp_poll(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t now) {
  if (w->state == CC_WDP_WAIT_AC) {
    /* Q-FW-11 (lead): every deferred read counts toward PROOF_ATTEMPTS. The
     * deferral consumed the attempt counted at step 1; when AC_FAIL clears
     * the proof restarts at step 1 with a new count, so repeated AC_FAIL
     * deferrals end in F_WDT_SELFTEST rather than an unbounded wait. */
    cc_status_t st;
    if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
    if (st.ac_fail) {
      /* Q-FW-11 (lead): still AC_FAIL after 10 s -> the counted attempt
       * failed and F_AC_SENSE. */
      if (now - w->t_wait_ac >= CC_WD_AC_WAIT_MAX_MS) return fail(w, CC_WDF_AC_SENSE);
      return w->state;
    }
    return step1(w, hal, w->pending_reason);
  }
  if (w->state == CC_WDP_WAIT_WDO && now - w->t_flag >= CC_WD_SELFTEST_ALIVE_MS) return fail(w, CC_WDF_SELFTEST);
  return w->state;
}

cc_wdp_state_t cc_wdp_planned(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  return step1(w, hal, reason);
}

cc_last_reset_t cc_attribute_reset(cc_rst_reason_t esp, bool wdt_rst, bool flag_valid, bool flag_pass,
                                   cc_last_reset_t flag_reason, bool wdt_latch_fault, bool shutdown_record) {
  switch (esp) {
    case CC_RST_PANIC: return CC_LR_PANIC;
    case CC_RST_TASK_WDT: return CC_LR_TASK_WDT;
    case CC_RST_BROWNOUT: return CC_LR_BROWNOUT;
    case CC_RST_SOFTWARE: return CC_LR_SOFTWARE;
    default: break;
  }
  if (wdt_latch_fault) return CC_LR_UNEXPLAINED;
  if (wdt_rst) {
    if (flag_valid && flag_pass) return flag_reason;
    if (!flag_valid) return CC_LR_SAFETY_WATCHDOG;
    return CC_LR_UNEXPLAINED;
  }
  if (esp == CC_RST_POWER_ON) return shutdown_record ? CC_LR_AC_LOSS : CC_LR_POWER_ON;
  return CC_LR_UNEXPLAINED;
}

void cc_kick_init(cc_kick_t *k) { memset(k, 0, sizeof(*k)); }

bool cc_kick_poll(cc_kick_t *k, cc_ms_t now, bool checks_ok) {
  if (!k->enabled || k->late || k->withheld) return false;
  if (!k->first_done) {
    if (now < CC_WD_FIRST_KICK_MIN_MS) return false;
    if (now > CC_WD_FIRST_KICK_MAX_MS) {
      k->late = true;
      return false;
    }
    if (!checks_ok) return false;
    k->first_done = true;
    k->last = now;
    k->count++;
    return true;
  }
  const cc_ms_t d = now - k->last;
  if (d > CC_WD_SPACING_MAX_MS) {
    k->late = true; /* no catch-up: let WDO fire */
    return false;
  }
  if (d < CC_WD_SPACING_TARGET_MS || !checks_ok) return false;
  k->last = now;
  k->count++;
  return true;
}
