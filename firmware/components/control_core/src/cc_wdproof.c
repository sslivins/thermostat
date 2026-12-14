#include "cc/cc_wdproof.h"

#include <string.h>

#include "cc/cc_persist.h"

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

/* A loss at the read: AC_FAIL, or PFB_OK = 0, which confirms a loss like
 * AC_FAIL (Q-FW-49; contract v0.8l §11c HU12, control-spec.md §2.3). A proof
 * never arms on the hold-up: PFB_OK = 0 means RUN_ON_AC = 0, MODE = 1. */
static bool st_loss(const cc_status_t *st) { return st->ac_fail || !st->pfb_ok; }

/* PROOF_ATTEMPTS. Absent reads as zero (never written, or a fresh device);
 * an unreadable, corrupt or foreign-schema record is an NVS failure and is
 * never taken as zero (review finding 4): that would reset the bound. */
static bool load_att(const cc_hal_t *hal, cc_wd_att_t *a) {
  memset(a, 0, sizeof(*a));
  const cc_pr_t r = cc_rec_read(hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, a, sizeof(*a), NULL);
  if (r == CC_PR_ABSENT) {
    memset(a, 0, sizeof(*a));
    return true;
  }
  if (r != CC_PR_OK) return false;
  /* Round 2 F4: a CRC-valid record is still bounded before use. An
   * out-of-range count (e.g. 255, which would wrap to 0 on increment) or a
   * non-boolean flag is an NVS failure, never a fresh budget. */
  if (a->attempts > CC_WD_MAX_ATTEMPTS || a->late > CC_WD_LATE_MAX || a->confirmed > 1 || a->ac_waiting > 1 ||
      a->ac_wait_ms > CC_WD_AC_WAIT_MAX_MS || a->t_commit_ms > CC_WD_SELFTEST_ALIVE_MS ||
      a->ac_ckpt_at_ms > CC_WD_AC_WAIT_MAX_MS + CC_WD_BOOT_WRITE_MAX_MS + CC_WD_FLASH_OP_MAX_MS)
    return false;
  return true;
}

static bool store_att(const cc_hal_t *hal, const cc_wd_att_t *a) {
  return cc_rec_write(hal, CC_KEY_WD_ATTEMPTS, CC_WD_ATT_SCHEMA, a, sizeof(*a)) == CC_PR_OK;
}

static bool store_att_mark(const cc_hal_t *hal, uint8_t attempts, uint8_t late) {
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = attempts;
  a.late = late;
  return store_att(hal, &a);
}

static bool store_att_plain(const cc_hal_t *hal, uint8_t attempts, bool late) {
  return store_att_mark(hal, attempts, late ? 1 : 0);
}

/* Round 11c #2: a PENDING grace marker never authorizes a re-arm. This
 * counts one more attempt (the bound holds across every reset), keeps the
 * marker PENDING (read back) and waits for a fresh post-grace read
 * (cc_wdp_poll in WAIT_GRACE). No CLR_WDR, no ARM_SET on this boot. */
static cc_wdp_state_t grace_requalify(cc_wdp_t *w, const cc_hal_t *hal, uint8_t prev_attempts) {
  w->attempts = (uint8_t)(prev_attempts + 1);
  if (w->attempts > CC_WD_MAX_ATTEMPTS) return fail(w, CC_WDF_SELFTEST);
  cc_wd_att_t back;
  if (!store_att_mark(hal, w->attempts, CC_WD_LATE_PENDING) || !load_att(hal, &back) ||
      back.attempts != w->attempts || back.late != CC_WD_LATE_PENDING)
    return fail(w, CC_WDF_NVS);
  w->grace_requalify = true;
  logx(hal, CC_LOG_WD_GRACE, 4, w->attempts);
  w->state = CC_WDP_WAIT_GRACE;
  return w->state;
}

/* Q-FW-20 (lead): a flag commit later than 1.20 s after reset release is a
 * failed proof outcome; late evidence is never good. The attempts record of
 * this attempt already reads confirmed = 0 (step 1), so the flag can never
 * validate whatever happens next; the late marker is recorded for the log
 * and the erase is cleanup only (review finding 1). The WDO still follows
 * (kicks are withheld); the next boot logs flag_late and starts a new
 * counted attempt, so a repeatedly late commit ends in F_WDT_SELFTEST after
 * CC_WD_MAX_ATTEMPTS. */
static cc_wdp_state_t flag_late(cc_wdp_t *w, const cc_hal_t *hal, bool written) {
  w->flag_late = true;
  if (!store_att_plain(hal, w->attempts, true)) return fail(w, CC_WDF_NVS);
  if (written && cc_rec_erase(hal, CC_KEY_WD_FLAG) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  logx(hal, CC_LOG_WD_FLAG_LATE, (int32_t)w->t_flag, w->attempts);
  w->state = CC_WDP_WAIT_WDO;
  return w->state;
}

/* Round 4 #2 (lead ruling): F_AC_SENSE is latched and returned from RAM
 * first; the terminal record is committed later by cc_wdp_service, when a
 * worst-case write cannot straddle a WDO. A cut terminal write therefore
 * never hides the outcome: the waiting checkpoint survives, and the next
 * boot latches the outcome again from it with no flash write. */
static cc_wdp_state_t ac_sense_latch(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t charged) {
  w->term_pending = true;
  logx(hal, CC_LOG_WD_AC_SENSE, (int32_t)charged, (int32_t)hal->now_ms(hal->ctx));
  return fail(w, CC_WDF_AC_SENSE);
}

static cc_wdp_state_t enter_wait_ac(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t base) {
  w->state = CC_WDP_WAIT_AC;
  w->t_wait_ac = hal->now_ms(hal->ctx);
  w->ac_wait_base = base;
  w->ac_ckpt = w->t_wait_ac;
  /* Q-FW-11: the counted attempt failed; no longer waiting */
  if (base >= CC_WD_AC_WAIT_MAX_MS) return ac_sense_latch(w, hal, base);
  /* Round 4 #2: a resume whose checkpoint write cannot end before the
   * earliest WDO can never make durable progress (each boot would tear the
   * same write and charge the same base, forever). The outcome is latched
   * now instead, conservatively early (charged >= real still holds). */
  if (base > 0 && w->t_wait_ac + CC_WD_FLASH_OP_MAX_MS > CC_WD_TWDU_MIN_MS) return ac_sense_latch(w, hal, base);
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = w->attempts;
  a.ac_waiting = 1;
  a.ac_wait_ms = (uint32_t)base;
  a.ac_ckpt_at_ms = (uint32_t)w->t_wait_ac;
  if (!store_att(hal, &a)) return fail(w, CC_WDF_NVS);
  return w->state;
}

/* Step 1 after the count (CLR_WDR edge and witness) and step 2. */
static cc_wdp_state_t step1_clear_and_arm(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  cc_status_t st;
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  if (st_loss(&st)) return enter_wait_ac(w, hal, 0);
  hal->pulse(hal->ctx, CC_PIN_CLR_WDR);
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  /* Round 9 #1: this read is the newest before the arm decision. A loss
   * observed here inhibits ARM_SET and defers, like the first read (checked
   * before the latch witness: an AC_FAIL in between also sets ACF_SEEN). */
  if (st_loss(&st)) return enter_wait_ac(w, hal, 0);
  if (st.wdt_rst || st.acf_seen) return fail(w, CC_WDF_LATCH);
  const bool wit_wdt = st.wdt_rst, wit_acf = st.acf_seen;
  /* step 2: ARM_SET with every REQ low (caller guarantees; read back here).
   * Round 2 F3: the read-back is required; without it ARM is never set. */
  if (!hal->read_pin) return fail(w, CC_WDF_SELFTEST);
  for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++)
    if (hal->read_pin(hal->ctx, (cc_pin_t)p)) return fail(w, CC_WDF_SELFTEST);
  hal->pulse(hal->ctx, CC_PIN_ARM_SET);
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
  /* Round 9 #1: a loss seen right after the arm edge: no flag is written, so
   * this attempt can never become proof evidence. It defers like step 1 (the
   * attempt stays counted, kicks stay withheld, the WDO clears ARM and the
   * deferral resumes across it with its wait bound). */
  if (st_loss(&st)) return enter_wait_ac(w, hal, 0);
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
  /* Already past the deadline: do not write evidence that would be late. */
  w->t_flag = hal->now_ms(hal->ctx);
  if (w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS) return flag_late(w, hal, false);
  /* The commit: one write, durable once read back. No status read after it. */
  if (cc_rec_write(hal, CC_KEY_WD_FLAG, CC_WD_FLAG_SCHEMA, &f, sizeof(f)) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  /* Time measured after the durable completion (review finding 1). */
  w->t_flag = hal->now_ms(hal->ctx);
  if (w->t_flag > CC_WD_FLAG_COMMIT_MAX_MS) return flag_late(w, hal, true);
  /* Confirmation: records a measured fact (the commit was durable at
   * t_flag <= 1.20 s), so when it lands does not matter; if it never lands
   * the attempt reads confirmed = 0 and the flag cannot pass. */
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = w->attempts;
  a.confirmed = 1;
  a.proof_seq = f.proof_seq;
  a.t_commit_ms = (uint32_t)w->t_flag;
  if (!store_att(hal, &a)) return fail(w, CC_WDF_NVS);
  w->state = CC_WDP_WAIT_WDO;
  return w->state;
}

static cc_wdp_state_t step1(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason) {
  cc_wd_att_t prev;
  if (!load_att(hal, &prev)) return fail(w, CC_WDF_NVS);
  w->pending_reason = reason;
  /* Q-FW-11 (review finding 8): an attempt deferred by AC_FAIL continues
   * across the WDOs that withheld kicks cause, with its accumulated wait.
   * Otherwise the attempts would run out (as F_WDT_SELFTEST) before the ruled
   * 10 s F_AC_SENSE outcome could be reached. */
  if (prev.ac_waiting) {
    cc_status_t st;
    if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
    if (st_loss(&st)) {
      w->attempts = prev.attempts;
      /* Round 2 F8 / round 3 F4: the checkpoint is a lower bound. Charge,
       * on top of it, the most the WDO cycle can have hidden: the
       * uncheckpointed tail of the last boot (bounded both by tWDU max on
       * that boot's clock and by one checkpoint period, one poll and two
       * flash operations), the WDO low time tRST(max), and this boot's own
       * time from reset release to here (its clock, which includes its
       * boot-time flash operations). See CC_WD_AC_FAIL_WALL_MAX_MS. */
      cc_ms_t tail = CC_WD_AC_CKPT_MS + CC_WD_POLL_MAX_MS + 2 * CC_WD_FLASH_OP_MAX_MS;
      if ((cc_ms_t)prev.ac_ckpt_at_ms <= CC_WD_TWDU_MAX_MS && CC_WD_TWDU_MAX_MS - (cc_ms_t)prev.ac_ckpt_at_ms < tail)
        tail = CC_WD_TWDU_MAX_MS - (cc_ms_t)prev.ac_ckpt_at_ms;
      const cc_ms_t hidden = tail + CC_WD_TRST_MAX_MS + hal->now_ms(hal->ctx);
      return enter_wait_ac(w, hal, (cc_ms_t)prev.ac_wait_ms + hidden);
    }
  }
  /* Round 11c #2: an unqualified grace marker starts no attempt */
  if (prev.late == CC_WD_LATE_PENDING) return grace_requalify(w, hal, prev.attempts);
  /* Count first, read back (an attempt is counted before anything it could repeat). */
  w->attempts = (uint8_t)(prev.attempts + 1);
  if (w->attempts > CC_WD_MAX_ATTEMPTS) return fail(w, CC_WDF_SELFTEST);
  cc_wd_att_t back;
  if (!store_att_plain(hal, w->attempts, false) || !load_att(hal, &back) || back.attempts != w->attempts ||
      back.confirmed)
    return fail(w, CC_WDF_NVS);
  return step1_clear_and_arm(w, hal, reason);
}

static cc_wdp_state_t step0(cc_wdp_t *w, const cc_hal_t *hal, cc_rst_reason_t esp, const cc_status_t *st) {
  const bool cold = esp == CC_RST_POWER_ON && !st->wdt_rst;
  if (cold) {
    /* Round 11c #2: a cold power-on restarts the count but keeps an
     * unqualified grace marker (a corrupt record is reset, as before). */
    cc_wd_att_t prev;
    const bool pend = load_att(hal, &prev) && prev.late == CC_WD_LATE_PENDING;
    if (!store_att_mark(hal, 0, pend ? CC_WD_LATE_PENDING : 0)) return fail(w, CC_WDF_NVS);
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
  /* Round 11c #1: the acquisition time of this read, taken immediately
   * before it (the sample is at or after t_st). HOLD_TRIP is classified by
   * it, not by the time the decision is reached after flash work. */
  const cc_ms_t t_st = hal->now_ms(hal->ctx);
  if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);

  cc_wd_flag_t f;
  const cc_pr_t pr = cc_rec_read(hal, CC_KEY_WD_FLAG, CC_WD_FLAG_SCHEMA, &f, sizeof(f), NULL);
  w->flag_found = pr == CC_PR_OK;
  if (pr == CC_PR_IO) {
    /* Round 2 F4: an unreadable flag is not a torn one. What it held is
     * unknown, so no disposition built on "no flag" applies: fail closed
     * (NVS -> F_WDT_SELFTEST); ARM is never set this boot. A foreign-schema
     * flag (an update) is no evidence for this image and takes the torn
     * path: erased, and a fresh counted attempt. */
    logx(hal, CC_LOG_WD_FLAG_UNREADABLE, (int32_t)pr, 0);
    return fail(w, CC_WDF_NVS);
  }
  if (!w->flag_found) {
    /* torn flag (a WDO during the commit): erase, verified */
    if (pr != CC_PR_ABSENT && cc_rec_erase(hal, CC_KEY_WD_FLAG) != CC_PR_OK) return fail(w, CC_WDF_NVS);
    cc_wd_att_t prev;
    if (!load_att(hal, &prev)) return fail(w, CC_WDF_NVS);
    if (prev.late == CC_WD_LATE_PENDING) {
      /* Round 11c #2: the grace check was never qualified (poll skipped by a
       * reset, read unreadable or still asserted, or the QUALIFIED write
       * torn). Planned, not an unplanned WDO; step 1 re-qualifies without ARM. */
    } else if (st.wdt_rst && prev.late == CC_WD_LATE_QUALIFIED) {
      /* Q-FW-67(b): the WDO that followed a qualified grace check (a fresh
       * post-grace read saw HOLD_TRIP = 0, kicks withheld). Planned, counted;
       * the retry is the new counted attempt below. */
      w->grace_retry = true;
      logx(hal, CC_LOG_WD_GRACE, 3, prev.attempts);
    } else if (st.wdt_rst && prev.late) {
      /* The WDO of an attempt whose flag commit was late (Q-FW-20): that
       * attempt failed and stays counted; not an unplanned episode. */
      w->flag_late = true;
      logx(hal, CC_LOG_WD_FLAG_LATE, -1, prev.attempts);
    } else if (st.wdt_rst && !prev.ac_waiting) {
      /* WDO before the commit (or a hang): unplanned, a new attempt. The
       * WDO that follows an AC_FAIL deferral is the deferral's own. */
      w->episodes_unplanned = 1;
      logx(hal, CC_LOG_WDO_UNPLANNED, (int32_t)esp, 0);
    }
    w->last_reset = cc_attribute_reset(esp, st.wdt_rst, false, false, CC_LR_WATCHDOG_TEST, false, false);
    return step0(w, hal, esp, &st);
  }

  /* step 4: erase the flag first, then evaluate. */
  w->seq = f.proof_seq;
  if (cc_rec_erase(hal, CC_KEY_WD_FLAG) != CC_PR_OK) return fail(w, CC_WDF_NVS);
  /* Q-FW-20 / finding 1: the flag is evidence only with a confirmation of
   * the same counted attempt and proof_seq whose measured commit time is
   * <= 1.20 s. Anything else is a failed attempt that stays counted. */
  cc_wd_att_t cur;
  if (!load_att(hal, &cur)) return fail(w, CC_WDF_NVS);
  if (!cur.confirmed || cur.late || cur.t_commit_ms > CC_WD_FLAG_COMMIT_MAX_MS || f.attempt != cur.attempts ||
      cur.proof_seq != f.proof_seq) {
    w->flag_invalid = true;
    w->flag_late = true;
    logx(hal, CC_LOG_WD_FLAG_LATE, cur.confirmed ? (int32_t)cur.t_commit_ms : -1, cur.attempts);
    w->last_reset = cc_attribute_reset(esp, st.wdt_rst, false, false, CC_LR_WATCHDOG_TEST, false, false);
    return step0(w, hal, esp, &st);
  }
  const bool valid_witness = f.wdt_rst == 0 && f.acf_seen == 0 && f.arm == 1 && f.v_drv_pg == 1;
  if (!st.wdt_rst || st.acf_seen || !st.pfb_ok) {
    /* interrupted: an MCU-only reset or power interruption before the WDO,
     * or an AC_FAIL during the proof, or a loss on PFB_OK now (Q-FW-49:
     * there is no latched PFB witness, so a PFB-only loss that ended before
     * this read is not seen; control-spec.md §2.3). Not a pass, not a fault. */
    w->interrupted = true;
    w->last_reset = cc_attribute_reset(esp, st.wdt_rst, true, false, (cc_last_reset_t)f.reason, false, false);
    return step0(w, hal, esp, &st);
  }
  if (st.arm) return fail(w, CC_WDF_ARM_STUCK);
  if (!st.gap) return fail(w, CC_WDF_SELFTEST);
  if (!valid_witness || st.v_drv_pg || !st.sup_ok) return fail(w, CC_WDF_SELFTEST);
  if (st.hold_trip) {
    /* Q-FW-67(b): inside the boot grace HOLD_TRIP may be residual
     * integrator charge (Q-FW-63): inconclusive, never a pass. The attempt
     * is marked counted-and-retried now (boot-time write), then the status
     * is read again once the grace has ended (cc_wdp_poll). After the grace
     * it is terminal, as before. */
    const cc_ms_t t = t_st; /* round 11c #1: acquisition time, not now */
    if (t >= CC_HOLD_BOOT_GRACE_MS) return fail(w, CC_WDF_SELFTEST);
    w->attempts = cur.attempts;
    cc_wd_att_t mk;
    memset(&mk, 0, sizeof(mk));
    mk.attempts = cur.attempts;
    mk.late = CC_WD_LATE_PENDING;
    if (!store_att(hal, &mk)) return fail(w, CC_WDF_NVS);
    w->grace_inconclusive = true;
    w->last_reset = cc_attribute_reset(esp, true, true, true, (cc_last_reset_t)f.reason, false, false);
    logx(hal, CC_LOG_WD_GRACE, 0, (int32_t)t);
    w->state = CC_WDP_WAIT_GRACE;
    return w->state;
  }

  /* step 5: clear and re-witness 1 -> 0 */
  hal->pulse(hal->ctx, CC_PIN_CLR_WDR);
  cc_status_t st2;
  if (!read_st(hal, &st2)) return fail(w, CC_WDF_SELFTEST);
  if (st2.wdt_rst) return fail(w, CC_WDF_LATCH);
  if (!store_att_plain(hal, 0, false)) return fail(w, CC_WDF_NVS);
  w->episodes_intentional = 1;
  w->last_reset = cc_attribute_reset(esp, true, true, true, (cc_last_reset_t)f.reason, false, false);
  w->wdo_follow = f.reason != CC_LR_WATCHDOG_TEST;
  w->state = CC_WDP_PASS;
  return w->state;
}

cc_wdp_state_t cc_wdp_poll(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t now) {
  if (w->state == CC_WDP_WAIT_GRACE) {
    /* Q-FW-67(b): nothing is decided inside the grace (ARM stays unset) */
    if (now < CC_HOLD_BOOT_GRACE_MS) return w->state;
    cc_status_t st;
    if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
    if (st.hold_trip) {
      /* outlasts the grace: not residual charge; terminal for this boot */
      logx(hal, CC_LOG_WD_GRACE, 2, (int32_t)now);
      return fail(w, CC_WDF_SELFTEST);
    }
    /* cleared: qualified. Round 11c #2: only this fresh post-grace read
     * authorizes the retry, and only once QUALIFIED is durable (a failed
     * write fails closed; a torn one leaves PENDING, which re-qualifies).
     * The first kick window has passed without an outcome, so kicks stay
     * withheld; the WDO follows and the next boot runs a new counted
     * attempt. No pass on this boot's reads. */
    if (!store_att_mark(hal, w->attempts, CC_WD_LATE_QUALIFIED)) return fail(w, CC_WDF_NVS);
    logx(hal, CC_LOG_WD_GRACE, 1, (int32_t)now);
    w->t_flag = now; /* F_WDT_SELFTEST if no WDO within CC_WD_SELFTEST_ALIVE_MS */
    w->state = CC_WDP_WAIT_WDO;
    return w->state;
  }
  if (w->state == CC_WDP_WAIT_AC) {
    /* Q-FW-11 (lead): the deferral consumed the attempt counted at step 1;
     * when AC_FAIL clears the proof restarts at step 1 with a new count. */
    cc_status_t st;
    if (!read_st(hal, &st)) return fail(w, CC_WDF_SELFTEST);
    const cc_ms_t waited = w->ac_wait_base + (now - w->t_wait_ac);
    if (st_loss(&st)) {
      /* Still AC_FAIL after 10 s in total (across WDOs) -> the counted
       * attempt failed and F_AC_SENSE. */
      if (waited >= CC_WD_AC_WAIT_MAX_MS) return ac_sense_latch(w, hal, waited);
      if (now - w->ac_ckpt >= CC_WD_AC_CKPT_MS) {
        cc_wd_att_t a;
        memset(&a, 0, sizeof(a));
        a.attempts = w->attempts;
        a.ac_waiting = 1;
        a.ac_wait_ms = (uint32_t)waited;
        a.ac_ckpt_at_ms = (uint32_t)now;
        if (!store_att(hal, &a)) return fail(w, CC_WDF_NVS);
        w->ac_ckpt = now;
      }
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

bool cc_wdp_service(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t now, const struct cc_kick *k) {
  if (!w->term_pending) return false;
  /* the next instant a kick is required (kicks run only after the outcome;
   * a blocking write delays them): the first window's end, else the spacing
   * limit from the last kick. Past it the WDO follows anyway: no write. */
  const cc_ms_t need = k->first_done ? k->last + CC_WD_SPACING_MAX_MS : CC_WD_FIRST_KICK_MAX_MS;
  if (!k->enabled || k->late || k->withheld || now + CC_WD_FLASH_OP_MAX_MS > need) return false;
  w->term_pending = false; /* one try per boot (flash wear); a resume latches again */
  cc_wd_att_t a;
  memset(&a, 0, sizeof(a));
  a.attempts = w->attempts; /* counted; no longer waiting */
  const bool ok = store_att(hal, &a);
  logx(hal, CC_LOG_WD_TERM_COMMIT, ok ? 1 : 0, (int32_t)now);
  return ok;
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

bool cc_kick_due(const cc_kick_t *k, cc_ms_t now) {
  if (!k->enabled || k->late || k->withheld) return false;
  if (!k->first_done) return now >= CC_WD_FIRST_KICK_MIN_MS && now <= CC_WD_FIRST_KICK_MAX_MS;
  const cc_ms_t d = now - k->last;
  return d >= CC_WD_SPACING_TARGET_MS && d <= CC_WD_SPACING_MAX_MS;
}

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
