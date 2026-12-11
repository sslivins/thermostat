#include "cc/cc_wdproof.h"

#include <string.h>

#include "cc/cc_persist.h"

#define WD_FLAG_SCHEMA 1
#define WD_ATT_SCHEMA 1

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

static uint8_t load_attempts(const cc_hal_t *hal) {
  uint8_t a = 0;
  if (cc_rec_read(hal, CC_KEY_WD_ATTEMPTS, WD_ATT_SCHEMA, &a, sizeof(a), NULL) != CC_PR_OK) a = 0;
  return a;
}

static bool store_attempts(const cc_hal_t *hal, uint8_t a) {
  return cc_rec_write(hal, CC_KEY_WD_ATTEMPTS, WD_ATT_SCHEMA, &a, sizeof(a)) == CC_PR_OK;
}

/* Step 1 after the count (CLR_WDR edge and witness) and step 2. */
static cc_wdp_state_t step1_clear_and_arm(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  cc_status_t st;
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  if (st.ac_fail) {
    w->state = CC_WDP_WAIT_AC;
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
  /* The commit is the last act: no status read after it. */
  if (cc_rec_write(hal, CC_KEY_WD_FLAG, WD_FLAG_SCHEMA, &f, sizeof(f)) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  w->t_flag = hal->now_ms(hal->ctx);
  w->flag_late = w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS;
  w->state = CC_WDP_WAIT_WDO;
  return w->state;
}

static cc_wdp_state_t step1(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  /* Count first, read back (an attempt is counted before anything it could repeat). */
  w->attempts = (uint8_t)(load_attempts(hal) + 1);
  if (w->attempts > CC_WD_MAX_ATTEMPTS) return fail(w, CC_WDF_SELFTEST);
  if (!store_attempts(hal, w->attempts) || load_attempts(hal) != w->attempts) return fail(w, CC_WDF_NVS);
  w->pending_reason = reason;
  return step1_clear_and_arm(w, hal, reason);
}

static cc_wdp_state_t step0(cc_wdp_t *w, const cc_hal_t *hal, cc_rst_reason_t esp, const cc_status_t *st) {
  const bool cold = esp == CC_RST_POWER_ON && !st->wdt_rst;
  if (cold) {
    if (!store_attempts(hal, 0)) return fail(w, CC_WDF_NVS);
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
    if (st.wdt_rst) {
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
  if (!store_attempts(hal, 0)) return fail(w, CC_WDF_NVS);
  w->episodes_intentional = 1;
  w->last_reset = cc_attribute_reset(esp, true, true, true, (cc_last_reset_t)f.reason, false, false);
  w->wdo_follow = f.reason != CC_LR_WATCHDOG_TEST;
  w->state = CC_WDP_PASS;
  return w->state;
}

cc_wdp_state_t cc_wdp_poll(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t now) {
  if (w->state == CC_WDP_WAIT_AC) return step1_clear_and_arm(w, hal, w->pending_reason);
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
