/* Degraded UI and radio rules, interface-contract §11b (see cc_dui.h). */
#include "cc/cc_dui.h"

#include <math.h>
#include <string.h>

bool cc_dsess_step(cc_dsess_t *s, bool awake, bool store_ok, float v_store) {
  if (!awake) s->active = false; /* DU1: ends when the screen sleeps */
  else if (store_ok && isfinite(v_store) && v_store <= CC_V_RES) s->active = true; /* one level per session */
  return s->active;
}

void cc_wake_begin(cc_wake_t *w, cc_ms_t t_en, bool store_ok, float v_store) {
  memset(w, 0, sizeof(*w));
  w->active = true;
  w->t_en = t_en;
  w->store_low = !(store_ok && isfinite(v_store) && v_store >= CC_BUF_LOW_V);
}

void cc_wake_poll(cc_wake_t *w, cc_ms_t t_poll, bool read_ok, bool vbr_ok) {
  /* a poll that completed before the current enable is never used: fresh_one
   * requires poll_t >= t_en + 100 ms (DU5 "since the current branch enable") */
  if (!w->active) return;
  w->have_poll = true;
  w->poll_t = t_poll;
  w->poll_v = read_ok && vbr_ok;
}

void cc_wake_eval(cc_wake_t *w, cc_ms_t now) {
  if (!w->active) return;
  const cc_ms_t t = now - w->t_en;
  if (!w->store_low) {
    /* at or above BUF_LOW: the 100 ms quiet window alone */
    if (t >= CC_WAKE_QUIET_MS) w->radio = w->bl_en = true;
    return;
  }
  /* (1)/(2): BL_EN only on a fresh (<= 20 ms) valid VBR_OK = 1 from a poll at
   * or after 100 ms; once up it stays for the wake */
  const bool fresh_one = w->have_poll && w->poll_v && w->poll_t - w->t_en >= CC_WAKE_QUIET_MS &&
                         now - w->poll_t <= CC_WAKE_FRESH_MS;
  if (fresh_one) w->bl_en = true;
  /* (1) radio with BL_EN; (2)/(3) the 110 ms timer releases it regardless */
  if (w->bl_en || t >= CC_WAKE_RADIO_MS) w->radio = true;
  /* (3) timeout: UI_BR_NOT_READY until BL_EN rises (self-clearing) */
  if (w->bl_en) w->ui_br_not_ready = false;
  else if (t >= CC_WAKE_CAP_MS) w->ui_br_not_ready = true;
}

void cc_rw_init(cc_rw_t *r) { memset(r, 0, sizeof(*r)); }

static const cc_rw_blk_t *rw_at(const cc_rw_t *r, unsigned i) { return &r->b[(r->head + i) % CC_RW_N]; }

cc_rw_verdict_t cc_rw_check(const cc_rw_t *r, cc_us_t t, uint32_t d_us, bool tx, bool single_ppdu, bool degraded,
                            bool after_shed) {
  /* every committed block that can share a 200 ms window with [t, t + d):
   * it ends after t - 200 ms */
  unsigned blocks = 1, longs = d_us > CC_RW_BLOCK_US ? 1u : 0u;
  uint64_t total = d_us, tx_total = tx ? d_us : 0;
  const cc_rw_blk_t *last = NULL;
  for (unsigned i = 0; i < r->n; i++) {
    const cc_rw_blk_t *b = rw_at(r, i);
    if (b->t + (cc_us_t)b->d > t) return CC_RW_ORDER;
    last = b;
    if (b->t + (cc_us_t)b->d <= t - CC_RW_WIN_US) continue;
    blocks++;
    total += b->d;
    if (b->tx) tx_total += b->d;
    if (b->d > CC_RW_BLOCK_US) longs++;
  }
  /* the oldest kept block still in the window: older ones may be lost */
  if (r->n == CC_RW_N && rw_at(r, 0)->t + (cc_us_t)rw_at(r, 0)->d > t - CC_RW_WIN_US) return CC_RW_FULL;
  /* FW-TX1: no TX within +-5 ms of the U90 enable, in every mode */
  if (tx && r->u90_set && t < r->u90_at + CC_TX1_U90_GUARD_US && t + (cc_us_t)d_us > r->u90_at - CC_TX1_U90_GUARD_US)
    return CC_RW_U90;
  if (tx_total > CC_TX1_MAX_US) return CC_RW_TX_DUTY; /* FW-TX1: always */
  if (!degraded) return CC_RW_OK;
  if (after_shed) {
    /* DU9: one 5 ms block per 400 ms for the rest of the session */
    if (d_us > CC_RW_REP_US) return CC_RW_REP;
    if (last && t - last->t < CC_RW_REP_PERIOD_US) return CC_RW_REP;
    return CC_RW_OK;
  }
  if (d_us > CC_RW_LONG_US || (d_us > CC_RW_BLOCK_US && !single_ppdu) || longs > 1) return CC_RW_LONG;
  if (blocks > CC_RW_MAX_BLOCKS) return CC_RW_BLOCKS;
  if (total > CC_RW_TOTAL_US) return CC_RW_TOTAL;
  if (last && last->t + (cc_us_t)last->d > t - CC_RW_WIN_US && t - last->t < CC_RW_SPACING_US) return CC_RW_SPACING;
  return CC_RW_OK;
}

void cc_rw_commit(cc_rw_t *r, cc_us_t t, uint32_t d_us, bool tx) {
  if (r->n == CC_RW_N) {
    r->head = (uint8_t)((r->head + 1) % CC_RW_N);
    r->n--;
  }
  cc_rw_blk_t *b = &r->b[(r->head + r->n) % CC_RW_N];
  b->t = t;
  b->d = d_us;
  b->tx = tx;
  r->n++;
}

bool cc_rw_u90_check(const cc_rw_t *r, cc_us_t t) {
  for (unsigned i = 0; i < r->n; i++) {
    const cc_rw_blk_t *b = rw_at(r, i);
    if (b->tx && b->t < t + CC_TX1_U90_GUARD_US && b->t + (cc_us_t)b->d > t - CC_TX1_U90_GUARD_US) return false;
  }
  return true;
}

void cc_rw_u90_commit(cc_rw_t *r, cc_us_t t) {
  r->u90_set = true;
  r->u90_at = t;
}

void cc_rearm_init(cc_rearm_t *a) {
  memset(a, 0, sizeof(*a));
  a->run_since = CC_NEVER;
  a->last_v = CC_NEVER;
  a->last_pulse = CC_NEVER;
  a->att_ref = CC_NEVER;
  a->shed_since = CC_NEVER;
  a->last_ok = CC_NEVER;
  a->bl_en = true;
}

static void rearm_restart(cc_rearm_t *a) {
  a->run_since = CC_NEVER;
  a->last_v = CC_NEVER;
}

/* persistent shed (v0.8m-r1/r2): BL_EN low, UI_SHED_PERSIST. Idempotent:
 * entered (and reported to HA) once per persistent shed (round 10 #1) */
static void enter_persist(cc_rearm_t *a) {
  if (!a->persist) a->persist_events++;
  a->persist = true;
  a->bl_en = false; /* BL_EN low */
  a->shed_since = CC_NEVER;
}

/* A read-back that did not show a valid fresh SHED = 0: read SHED = 1, an
 * invalid read, or lost (missing or stale, r3: counts as SHED = 1). The one
 * place a failed attempt is accounted, on every path (step, poll-watchdog
 * ISR, step backstop, deadline), so no path can drop it (round 10 #1).
 *  - persistent already: stays; the next attempt >= 1 s after this pulse
 *    (att_ref is that pulse);
 *  - a dark attempt (BL_EN was low at the pulse: after a watchdog expiry or
 *    a deadline) or the one backlight-on retry used up (v0.8m-r1 N_R): enter
 *    the persistent shed, att_ref stays the pulse, so the next attempt is
 *    >= 1 s after it;
 *  - otherwise the backlight-on retry is used. */
static void rb_fail(cc_rearm_t *a) {
  a->rb_pending = false;
  a->retries++;
  if (a->persist) return;
  if (a->rb_dark || a->shed_retries >= CC_REARM_N_R) {
    enter_persist(a);
  } else {
    a->shed_retries++;
  }
}

/* r3: a pending read-back that is not taken counts as SHED = 1 */
static void rb_lost(cc_rearm_t *a) {
  if (a->rb_pending) rb_fail(a);
}

/* Round 11 #3: a pulse request the board did not execute (not admitted, or
 * an event came first) is dropped: no read-back follows it, no retry is
 * used, and the persistent 1 s spacing still counts from the request. */
static void pulse_cancel(cc_rearm_t *a) {
  if (!a->pulse_req) return;
  a->pulse_req = false;
  a->unexec++;
}

/* r3 poll-watchdog expiry: BL_EN low with no pulse, SHED possibly set; BL_EN
 * returns only through qualification, pulse and a valid fresh read-back. An
 * expiry alone (nothing pending) is not persistent. */
static void wd_expire(cc_rearm_t *a) {
  a->wd_events++;
  pulse_cancel(a);
  a->last_ok = CC_NEVER; /* disarmed until the next valid poll */
  rb_lost(a);            /* the read-back is lost: SHED = 1 */
  a->bl_en = false;
  a->shed_active = true;
  a->shed_since = CC_NEVER; /* the backlight-on shed (if any) is over: BL_EN is low */
  rearm_restart(a);         /* a fresh 100 ms qualification */
}

cc_ms_t cc_rearm_wd_due(const cc_rearm_t *a) {
  return a->last_ok == CC_NEVER ? CC_NEVER : a->last_ok + CC_POLL_WD_MS;
}

cc_ms_t cc_rearm_deadline_due(const cc_rearm_t *a) {
  return a->shed_since == CC_NEVER ? CC_NEVER : a->shed_since + CC_T_BL_MAX_MS;
}

/* r2 T_BL_MAX reached: no new pulse, BL_EN low, the persistent path. A
 * read-back still pending counts as SHED = 1 (r3). The 1 s spacing counts
 * from the deadline entry (or later, if applied late). */
static void deadline_fire(cc_rearm_t *a, cc_ms_t now) {
  pulse_cancel(a); /* round 11 #3: no new pulse at the deadline */
  rb_lost(a); /* a pending read-back counts as SHED = 1 */
  enter_persist(a);
  a->att_ref = now; /* deadline entry (or its late application) */
  a->deadlines++;
}

/* Round 10 #2: apply every elapsed DU8 timer event in due-time order (the
 * watchdog at last_ok + CC_POLL_WD_MS, T_BL_MAX at shed_since +
 * CC_T_BL_MAX_MS; on a tie the deadline first). at_poll: called at the start
 * of a poll, before its read-back. An event due exactly at the poll time is
 * not yet elapsed there (the on-time poll wins: a valid read at +15 ms re-arms
 * the watchdog, an on-time valid SHED = 0 read-back at the deadline clears);
 * one due before the poll is, so a read-back taken after the deadline (or
 * after a watchdog expiry) can never rescue the shed. From a timer hook or
 * the end of a poll, an event due at or before now is elapsed. Returns the
 * number of events applied (at most 2: each cancels or disarms its own due). */
static unsigned catch_up(cc_rearm_t *a, cc_ms_t now, bool at_poll) {
  unsigned n = 0;
  for (int i = 0; i < 2; i++) {
    const cc_ms_t wd = cc_rearm_wd_due(a), dl = cc_rearm_deadline_due(a);
    const bool wd_el = wd != CC_NEVER && (at_poll ? now > wd : now >= wd);
    const bool dl_el = dl != CC_NEVER && (at_poll ? now > dl : now >= dl);
    if (!wd_el && !dl_el) break;
    if (dl_el && (!wd_el || dl <= wd)) {
      deadline_fire(a, now);
    } else {
      wd_expire(a);
    }
    n++;
  }
  return n;
}

/* Timer hooks (ISR context on the board). Each applies whatever is elapsed,
 * in due order; a stale call (its timer re-armed or cancelled since) finds
 * nothing elapsed and changes nothing. Returns true when an event was
 * applied: the port then writes BL_EN = cc_du_bl_en(). */
bool cc_rearm_wd_isr(cc_rearm_t *a, cc_ms_t now) { return catch_up(a, now, false) > 0; }

bool cc_rearm_deadline_tick(cc_rearm_t *a, cc_ms_t now) { return catch_up(a, now, false) > 0; }

/* the BL_EN level this module allows: never before the first valid poll (the
 * watchdog is unarmed then) */
bool cc_rearm_bl_en(const cc_rearm_t *a) { return a->bl_en && a->last_ok != CC_NEVER; }

/* Round 10 #3: the one normative BL_EN output, DU5 AND DU8 (gated) */
bool cc_du_bl_en(const cc_wake_t *w, const cc_rearm_t *a) { return w->bl_en && cc_rearm_bl_en(a); }

/* Round 11 #3: pulse admission. A requested pulse is admitted unless a DU5
 * wake is withholding BL_EN (store not yet confirmed: active, bl_en still
 * false); outside a wake (screen asleep: the persistent attempts) it is. */
bool cc_du_pulse_admit(const cc_wake_t *w, const cc_rearm_t *a) {
  if (!a->pulse_req) return false;
  if (w->active && !w->bl_en) return false; /* DU5 withholds: no pulse (Q-FW-65) */
  return true;
}

/* Round 11 #3: polarity is the inverse of the steady pin level: a BL_EN low
 * pulse when the pin is high, a BL_EN high pulse when it is low */
bool cc_du_pulse_high(const cc_wake_t *w, const cc_rearm_t *a) { return !cc_du_bl_en(w, a); }

/* Round 11 #3: the board executed the requested pulse (high: a BL_EN high
 * pulse, i.e. BL_EN was low: a dark attempt). Only now is a read-back due. */
bool cc_rearm_pulse_done(cc_rearm_t *a, bool high) {
  if (!a->pulse_req) return false;
  a->pulse_req = false;
  a->rb_pending = true;
  a->rb_dark = high; /* round 10 #1: a dark attempt (BL_EN high pulse) */
  a->pulses++;
  a->last_pulse = a->req_at;
  if (a->req_late) a->late++;
  return true;
}

bool cc_rearm_step(cc_rearm_t *a, cc_ms_t now, bool v_new, bool v_valid, float v_min, bool st_ok, bool shed) {
  /* round 11 #3: a request not executed by now never will be */
  pulse_cancel(a);
  /* r2/r3 (round 10 #2): timer events due before this poll first, in due
   * order (backstop for a late ISR or deadline timer) */
  catch_up(a, now, true);
  /* the read-back of the previous poll's pulse: SHED is never declared clear
   * without a valid fresh read showing 0 (fresh and on time: any watchdog
   * expiry or deadline due before this poll was applied above and took the
   * pending read-back as SHED = 1) */
  if (a->rb_pending) {
    rearm_restart(a); /* a new qualification either way */
    if (st_ok && !shed) {
      /* the only place SHED is declared clear; only here does BL_EN rise */
      a->rb_pending = false;
      a->shed_active = false;
      a->persist = false;
      a->bl_en = true;
      a->shed_since = CC_NEVER;
      a->shed_retries = 0;
    } else {
      rb_fail(a);
    }
  }
  if (st_ok) {
    a->last_ok = now; /* r3: re-arms the poll watchdog */
    /* r2 detection: the first valid fresh poll reading LL_SHED = 1. A SHED
     * = 0 at a poll that is not a read-back changes nothing (r3) */
    if (shed && !a->shed_active) {
      a->shed_active = true;
      a->shed_since = now;
    }
  }
  /* events due at this poll (the deadline after an on-time read-back; an
   * invalid poll at the watchdog due time) */
  catch_up(a, now, false);
  if (v_new) {
    if (!v_valid || !(v_min > CC_V_BUS_REARM)) {
      rearm_restart(a);
      return false;
    }
    if (a->run_since == CC_NEVER || now - a->last_v > CC_REARM_SAMPLE_GAP_MS) a->run_since = now;
    a->last_v = now;
  } else if (a->run_since != CC_NEVER && now - a->last_v > CC_REARM_SAMPLE_GAP_MS) {
    rearm_restart(a); /* continuity unobserved */
  }
  if (a->run_since == CC_NEVER || !st_ok || !a->shed_active) return false;
  if (a->last_v - a->run_since < CC_REARM_LL_MS) return false;
  a->req_late = false;
  if (a->persist) {
    if (now - a->att_ref < CC_REARM_PERSIST_MS) return false; /* at most once per 1 s */
  } else if (now - a->run_since > CC_REARM_LL_MS + CC_REARM_DEADLINE_MS) a->req_late = true;
  a->req_at = now;
  a->att_ref = now; /* the 1 s counts from this pulse (request) */
  /* round 11 #3: a request; the read-back is due only once the board has
   * executed it (cc_rearm_pulse_done) */
  a->pulse_req = true;
  return true;
}