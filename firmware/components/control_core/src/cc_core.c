/*
 * control_core supervisor. See cc_core.h and docs/control-spec.md v13.8.1.
 * Section references are to the spec unless prefixed "power".
 */
#include "cc/cc_core.h"

#include <math.h>
#include <string.h>

#include "cc/cc_persist.h"
#include "cc/cc_render.h"

static const cc_pin_t REQ_PIN[CC_NCH] = {CC_PIN_REQ_W1, CC_PIN_REQ_Y1, CC_PIN_REQ_G};

/* ------------------------------------------------------------------ */
/* small helpers                                                       */
/* ------------------------------------------------------------------ */

static void logev(cc_core_t *c, cc_log_ev_t ev, int32_t a, int32_t b) {
  if (c->hal->log) c->hal->log(c->hal->ctx, ev, a, b);
}

static cc_ms_t t_blank(const cc_core_t *c) { return cc_t_blank_ms(c->cfg.mains_hz); }
static cc_ms_t t_proof(const cc_core_t *c) { return cc_t_proof_ms(c->cfg.mains_hz); }

static bool demand_profile(const cc_core_t *c) { return c->cfg.profile == CC_PROFILE_DEMAND; }

/* Configured protection timers (Q-FW-29): 0 = the spec default. */
static cc_ms_t tmr(uint32_t v, cc_ms_t def) { return v ? (cc_ms_t)v : def; }
static cc_ms_t min_off(const cc_core_t *c, cc_ch_t ch) {
  if (demand_profile(c)) return tmr(c->cfg.d_min_off_ms, CC_D_MIN_OFF_MS);
  return ch == CC_Y1 ? tmr(c->cfg.y_min_off_ms, CC_Y_MIN_OFF_MS) : tmr(c->cfg.w_min_off_ms, CC_W_MIN_OFF_MS);
}
static cc_ms_t min_run(const cc_core_t *c, cc_ch_t ch) {
  if (demand_profile(c)) return tmr(c->cfg.d_min_on_ms, CC_D_MIN_ON_MS);
  return ch == CC_Y1 ? tmr(c->cfg.y_min_run_ms, CC_Y_MIN_RUN_MS)
                     : (ch == CC_W1 ? tmr(c->cfg.w_min_run_ms, CC_W_MIN_RUN_MS) : 0);
}
static cc_ms_t changeover(const cc_core_t *c) {
  return tmr(c->cfg.changeover_ms, demand_profile(c) ? CC_CHANGEOVER_DEMAND_MS : CC_CHANGEOVER_DIRECT_MS);
}
static cc_ms_t t_interlock(const cc_core_t *c) { return tmr(c->cfg.t_interlock_ms, CC_T_INTERLOCK_MS); }
/* Floors: Y_MIN_OFF / D_MIN_OFF are never shortened (§3.2); T_INTERLOCK is the §3.4 backstop. */
static void cfg_normalise(cc_cfg_t *f) {
  /* round 9 (lead ruling on firmware choice 8): the contract covers 60 Hz
   * only; cc_core_set_cfg refuses any other value, and at init the core
   * runs at 60 Hz whatever it is given (logged as a rejection). */
  f->mains_hz = 60;
  if (f->y_min_off_ms && f->y_min_off_ms < CC_Y_MIN_OFF_MS) f->y_min_off_ms = CC_Y_MIN_OFF_MS;
  if (f->d_min_off_ms && f->d_min_off_ms < CC_D_MIN_OFF_MS) f->d_min_off_ms = CC_D_MIN_OFF_MS;
  if (f->t_interlock_ms && f->t_interlock_ms < CC_T_INTERLOCK_MS) f->t_interlock_ms = CC_T_INTERLOCK_MS;
}
static cc_ch_t other_wy(cc_ch_t ch) { return ch == CC_W1 ? CC_Y1 : CC_W1; }
/* §3.7 (finding 5): CHANGEOVER counts from the other channel's latest
 * plausible dropout, which is its restart origin (later than or equal to the
 * command time of its last end). Unconfigured: no changeover. */
static cc_ms_t changeover_origin(const cc_core_t *c, cc_ch_t o) {
  if (!c->cfg.configured[o]) return CC_NEVER;
  const cc_chan_t *h = &c->ch[o];
  if (h->last_end != CC_NEVER && h->last_end > h->origin) return h->last_end;
  return h->origin;
}
static bool calling(const cc_chan_t *h) { return h->call == CC_CALL_CALLING || h->call == CC_CALL_ENDING; }

bool cc_core_k_has(const cc_core_t *c, cc_ch_t ch) { return c->gate.k[ch].in_k != 0; }

/* Round 11 #2: a new H-RS-ST run needs AC present (power ok, no hold) */
bool cc_core_rsst_may_start(const cc_core_t *c) { return c->power == CC_POWER_OK && !c->ac_hold; }
/* Round 11b #2 (lead ruling): an ordinary flash window. No new flash
 * operation starts in `lost` or `shutdown` (CS §3.3; the pre-erased
 * shutdown record is the only exception, not this) nor in the Q-FW-45 hold
 * (an unconfirmed loss, treated as `lost`). */
bool cc_core_flash_ok(const cc_core_t *c) { return !cc_core_holdup_active(c) && !c->ac_hold; }

static void k_entries(const cc_core_t *c, cc_kent_t k[CC_NCH]) {
  for (int i = 0; i < CC_NCH; i++) {
    k[i].in_k = c->gate.k[i].in_k != 0;
    k[i].kind = (cc_short_kind_t)c->gate.k[i].kind;
    k[i].cls = (cc_cls_t)c->gate.k[i].cls;
    k[i].cause = (cc_cause_t)c->gate.k[i].cause;
  }
}
static cc_mask_t cur_mask(const cc_core_t *c) {
  cc_kent_t k[CC_NCH];
  k_entries(c, k);
  return cc_mask_of(k);
}
static bool k_empty(const cc_core_t *c) {
  for (int i = 0; i < CC_NCH; i++)
    if (c->gate.k[i].in_k) return false;
  return true;
}

/* Round 4 F6: every flash operation the core makes stamps the HAL time it
 * finished. A blocking write ages the step's cached window, so a Y1 edge
 * needs a window acquired after the latest write (not only after its own
 * charge write). */
static cc_pr_t core_rec_write(cc_core_t *c, cc_key_t key, uint16_t schema, const void *p, size_t len) {
  const cc_pr_t r = cc_rec_write(c->hal, key, schema, p, len);
  c->io_end = c->hal->now_ms(c->hal->ctx);
  return r;
}
static cc_pr_t core_rec_erase(cc_core_t *c, cc_key_t key) {
  const cc_pr_t r = cc_rec_erase(c->hal, key);
  c->io_end = c->hal->now_ms(c->hal->ctx);
  return r;
}

/* Q-FW-53 (lead ruling): the RTC latch-pending word. It is SET before the
 * first flash write of an installer-only latch (gate_dirty/gate_flush with
 * ph_installer_only in RAM), and CLEAR only once a fresh read of the stored
 * gate record shows the latch (proof_hold and ph_installer_only). An
 * installer clear writes CLEAR. Remaining window (disclosed): a failed
 * latch write followed by a power loss (the RTC word does not survive it)
 * before a retry lands. */
#define CC_LATCH_WFAIL_MAX 3
static void rtc_word(cc_core_t *c, uint32_t v) {
  if (c->hal->rtc_word_write && c->hal->rtc_word_read) c->hal->rtc_word_write(c->hal->ctx, v);
}
static void latch_pend(cc_core_t *c) {
  if (!c->gate.ph_installer_only || c->rtc_pending) return;
  rtc_word(c, CC_RTC_LATCH_SET);
  c->rtc_pending = true;
}
static void latch_wfail(cc_core_t *c) {
  if (!c->rtc_pending) return;
  c->latch_wfail++;
  if (c->latch_wfail >= CC_LATCH_WFAIL_MAX && !c->f_latch_storage) {
    c->f_latch_storage = true; /* HA-visible storage fault */
    logev(c, CC_LOG_FAULT, 64, (int32_t)c->latch_wfail);
  }
}
/* After a gate write landed with the latch pending: confirm by reading the
 * stored record back (independent of the write's own read-back). */
static bool latch_confirm(cc_core_t *c) {
  if (!c->rtc_pending) return true;
  cc_gate_rec_t g;
  if (cc_rec_read(c->hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof g, NULL) == CC_PR_OK && g.proof_hold &&
      g.ph_installer_only) {
    rtc_word(c, CC_RTC_LATCH_CLEAR);
    c->rtc_pending = false;
    c->latch_wfail = 0;
    c->f_latch_storage = false;
    return true;
  }
  c->gate_dirty = true; /* not confirmed: retried at the next fast tick */
  latch_wfail(c);
  return false;
}

static void gate_dirty(cc_core_t *c) {
  c->gate_dirty = true;
  latch_pend(c);
}

/* Persist the gate record in the first flash slot after the action; no new
 * flash operation starts in `lost` or `shutdown` (§2.4). */
static bool gate_flush(cc_core_t *c) {
  if (!c->gate_dirty) return true;
  latch_pend(c); /* Q-FW-53: before any write of the latch */
  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN) return false;
  if (core_rec_write(c, CC_KEY_GATE, CC_GATE_SCHEMA, &c->gate, sizeof(c->gate)) != CC_PR_OK) {
    c->e8_nvs = true;
    logev(c, CC_LOG_FAULT, 8, -1);
    latch_wfail(c);
    return false;
  }
  c->gate_dirty = false;
  if (!latch_confirm(c)) return false; /* Q-FW-53: not durable until confirmed */
  /* Round 3 F3: a reservation kept as evidence after a failed R4 gate write
   * is erased only now that the installer latch is durable. */
  if (c->resv_orphan && !c->resv_held) {
    if (core_rec_erase(c, CC_KEY_PROOF_RESV) == CC_PR_OK) c->resv_orphan = false;
    else c->e8_nvs = true;
  }
  return true;
}

/* op_time checkpoint + daily-test time (Q-FW-30) + Y1 start history
 * (finding 12). Not a fault record: a failure is logged and retried after
 * CC_OP_RETRY_MS rather than a full checkpoint interval. */
#define CC_OP_RETRY_MS (60 * 1000)
static void counters_snapshot(const cc_core_t *c, cc_counters_rec_t *cr) {
  memset(cr, 0, sizeof(*cr));
  cr->op_time = cc_core_op_time(c);
  cr->daily_last_op = c->daily_last_op;
  cr->y1_n = c->y1_nstarts;
  for (unsigned i = 0; i < c->y1_nstarts && i < CC_Y1_RING; i++) cr->y1_starts[i] = c->y1_starts[i];
}
static bool counters_persist(cc_core_t *c) {
  c->op_persist_last = c->now;
  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN) return false;
  cc_counters_rec_t cr;
  counters_snapshot(c, &cr);
  const cc_pr_t r = core_rec_write(c, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cr, sizeof(cr));
  if (r != CC_PR_OK) {
    logev(c, CC_LOG_OP_PERSIST_FAIL, CC_KEY_COUNTERS, r);
    c->op_persist_last = c->now - CC_OP_PERSIST_MS + CC_OP_RETRY_MS;
    return false;
  }
  return true;
}

/* A CRC-valid record is still bounded before any arithmetic (finding 12). */
bool cc_counters_valid(const cc_counters_rec_t *r) {
  if (r->op_time < 0 || r->op_time > CC_OP_TIME_MAX_MS) return false;
  if (r->daily_last_op < -(int64_t)CC_OP_DAY_MS || r->daily_last_op > r->op_time) return false;
  if (r->y1_n > CC_Y1_RING) return false;
  for (uint32_t i = 0; i < r->y1_n; i++) {
    if (r->y1_starts[i] < 0 || r->y1_starts[i] > r->op_time) return false;
    if (i > 0 && r->y1_starts[i] < r->y1_starts[i - 1]) return false;
  }
  return true;
}

void cc_core_counters_snapshot(const cc_core_t *c, cc_counters_rec_t *out) { counters_snapshot(c, out); }

cc_pr_t cc_counters_merge_shutdown(const cc_hal_t *hal, const cc_counters_rec_t *snap) {
  if (!cc_counters_valid(snap)) return CC_PR_CORRUPT;
  cc_counters_rec_t cur;
  const cc_pr_t r = cc_rec_read(hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cur, sizeof(cur), NULL);
  if (r == CC_PR_IO) return r;
  if (r == CC_PR_OK && cc_counters_valid(&cur) && cur.op_time >= snap->op_time) return CC_PR_OK;
  return cc_rec_write(hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, snap, sizeof(*snap));
}

static cc_cls_t cls_of_ts(cc_ts_t t) {
  if (t == CC_TS_HALF_POS) return CC_CLS_HALF_POS;
  if (t == CC_TS_HALF_NEG) return CC_CLS_HALF_NEG;
  return CC_CLS_FULL;
}

/* Expected Rh_sw with REQ_M low. With F_MASTER_SHORT known (E7
 * stuck_closed, degraded: "outputs still work", §5.1) the master no longer
 * opens, so Rh_sw keeps reading the short's class; that is the expected
 * reading, not a master mismatch (else sense never qualifies with REQ_M low,
 * the Y1 origin keeps moving and the master never re-closes). */
static bool open_pattern_ok(const cc_core_t *c) {
  if (c->gate.master_short)
    return cc_ts_powered(c->rh_ts) && cls_of_ts(c->rh_ts) == (cc_cls_t)(c->gate.master_short - 1);
  return cc_rhsw_open_pattern_ok(c->rho[0], c->rho[1], cur_mask(c));
}

static void k_add(cc_core_t *c, cc_ch_t ch, cc_short_kind_t kind, cc_cls_t cls, cc_cause_t cause) {
  c->gate.k[ch].in_k = 1;
  c->gate.k[ch].kind = (uint8_t)kind;
  c->gate.k[ch].cls = (uint8_t)cls;
  c->gate.k[ch].cause = (uint8_t)cause;
  gate_dirty(c);
  logev(c, CC_LOG_FAULT, kind == CC_CK_STUCK_ON ? 1 : 2, ch);
}

/* ------------------------------------------------------------------ */
/* L4: the only writer of the request pins (§1.2, §3.4)                */
/* ------------------------------------------------------------------ */

/* Round 2 F3: read_pin is a required HAL entry. Missing, every request pin
 * reads "high" (unverifiable): read-back fails, so sense never qualifies,
 * ARM_SET and the master edge are refused and no kick is sent. */
static bool pin_rd(const cc_core_t *c, cc_pin_t p) {
  if (!c->hal->read_pin) return true;
  return c->hal->read_pin(c->hal->ctx, p);
}
static bool rb_all_ok(const cc_core_t *c) {
  if (!c->hal->read_pin) return false;
  for (int i = 0; i < CC_NCH; i++)
    if (pin_rd(c, REQ_PIN[i]) != c->ch[i].drv) return false;
  return pin_rd(c, CC_PIN_REQ_M) == c->m_cmd; /* REQ_M too (finding 2) */
}

static void pin_write(cc_core_t *c, cc_pin_t p, bool level) {
  c->hal->set_pin(c->hal->ctx, p, level);
  if (cc_pin_is_req(p) && (!c->hal->read_pin || pin_rd(c, p) != level)) c->readback_ok = false;
}

static void mark_unknown(cc_core_t *c, int term) {
  if (term == CC_T_RHSW) {
    for (int i = 0; i < CC_NCH; i++)
      if (c->cfg.configured[i]) c->ch[i].out = CC_OUT_UNKNOWN;
  } else if (c->cfg.configured[term]) {
    c->ch[term].out = CC_OUT_UNKNOWN;
  }
}

static void req_low(cc_core_t *c, cc_ch_t ch) {
  cc_chan_t *h = &c->ch[ch];
  if (!h->drv) return;
  pin_write(c, REQ_PIN[ch], false);
  h->drv = false;
  h->req_low_since = c->now;
  c->last_cmd[ch] = c->now;
  mark_unknown(c, ch);
}

/* Raise a request. Rule 1: never W1 and Y1 both high (refused, both low, E5
 * log). Rule 2: the other of W1/Y1 close_ok and low for >= T_INTERLOCK. */
static bool req_high(cc_core_t *c, cc_ch_t ch) {
  cc_chan_t *h = &c->ch[ch];
  if (h->drv) return true;
  if (c->wd_off) return false; /* round 2 F2: all-off latched until the WDO */
  if (c->master != CC_M_CLOSED || c->power == CC_POWER_SHUTDOWN) return false;
  if (ch != CC_G) {
    const cc_ch_t o = other_wy(ch);
    if (c->ch[o].drv) {
      req_low(c, CC_W1);
      req_low(c, CC_Y1);
      logev(c, CC_LOG_E5_BOTH_REFUSED, ch, o);
      return false;
    }
    const bool o_ok = !c->cfg.configured[o] || cc_close_ok(c, o);
    if (!o_ok || c->now - c->ch[o].req_low_since < t_interlock(c)) return false;
  }
  pin_write(c, REQ_PIN[ch], true);
  h->drv = true;
  c->last_cmd[ch] = c->now;
  mark_unknown(c, ch);
  return true;
}

/* req_high's conditions without its side effects (round 2 F12: a Y1 start
 * is charged durably only when the edge will follow). */
static bool can_raise(const cc_core_t *c, cc_ch_t ch) {
  if (c->ch[ch].drv) return true;
  if (c->wd_off || c->master != CC_M_CLOSED || c->power == CC_POWER_SHUTDOWN) return false;
  if (ch != CC_G) {
    const cc_ch_t o = other_wy(ch);
    if (c->ch[o].drv) return false;
    const bool o_ok = !c->cfg.configured[o] || cc_close_ok(c, o);
    if (!o_ok || c->now - c->ch[o].req_low_since < t_interlock(c)) return false;
  }
  return true;
}

static void m_write(cc_core_t *c, bool level) {
  if (c->m_cmd == level) return;
  if (level && c->wd_off) return; /* round 2 F2 */
  pin_write(c, CC_PIN_REQ_M, level);
  c->m_cmd = level;
  c->last_cmd[CC_T_RHSW] = c->now;
  mark_unknown(c, CC_T_RHSW);
}

static bool m_high(const cc_core_t *c) {
  return c->master == CC_M_CLOSED || c->master == CC_M_CLOSED_HOM || c->master == CC_M_PROVING;
}

/* ------------------------------------------------------------------ */
/* calls                                                               */
/* ------------------------------------------------------------------ */

static void end_call(cc_core_t *c, cc_ch_t ch, cc_minoff_cause_t mo, cc_call_t next, cc_reason_t r) {
  cc_chan_t *h = &c->ch[ch];
  const bool was = calling(h);
  req_low(c, ch);
  if (was) {
    h->last_end = c->now;
    if (ch == CC_Y1 && c->g_for_y1) {
      c->g_for_y1 = false;
      c->ch[CC_G].overrun_until = c->now + (cc_ms_t)c->cfg.fan_overrun_s * 1000;
    }
  }
  if (ch == CC_Y1 && next != CC_CALL_CALLING && c->g_for_y1 && !was) c->g_for_y1 = false;
  h->call = next;
  h->reason = r;
  h->remaining_ms = 0;
  h->mo_cause = mo;
  if (ch == CC_W1) c->frost_call = false;
}

/* Protective stop: immediate, min-run ignored (§3.4 precedence 5). */
static void protective_stop(cc_core_t *c, cc_ch_t ch, cc_reason_t r) {
  if (!calling(&c->ch[ch]) && !c->ch[ch].drv) return;
  end_call(c, ch, CC_MO_PROTECTIVE_STOP, cc_reason_is_timer(r) ? CC_CALL_WAITING : CC_CALL_HELD, r);
  c->full_tick_req = true;
}

static void drop_all_calls(cc_core_t *c, cc_reason_t r) {
  /* Ordered: W1, G, then Y1 is already handled by hardware in AC loss. */
  protective_stop(c, CC_Y1, r);
  protective_stop(c, CC_W1, r);
  protective_stop(c, CC_G, r);
  c->g_for_y1 = false;
  c->ch[CC_G].overrun_until = CC_NEVER;
  req_low(c, CC_G);
}

/* ------------------------------------------------------------------ */
/* init / config                                                       */
/* ------------------------------------------------------------------ */

static void resv_check(cc_core_t *c, bool at_boot);

void cc_core_init(cc_core_t *c, const cc_hal_t *hal, const cc_cfg_t *cfg, const cc_user_t *user) {
  memset(c, 0, sizeof(*c));
  c->hal = hal;
  c->cfg = *cfg;
  cfg_normalise(&c->cfg);
  c->user = *user;
  c->now = hal->now_ms(hal->ctx);
  if (cfg->mains_hz != CC_MAINS_HZ) {
    c->cfg_rejects++;
    logev(c, CC_LOG_CONFIG_REJECTED, 128, cfg->mains_hz);
  }
  c->boot_ms = c->now;
  c->hold_pre_ms = 0; /* the diagnostic is disarmed until cc_core_set_hold_diag */
  if (!hal->read_pin) {
    c->hal_incomplete = true; /* round 2 F3: fail closed (pin_rd) */
    logev(c, CC_LOG_HAL_INCOMPLETE, 0, 0);
  }
  /* finding 11: the persisted frost setpoint is checked at boot: below the
   * floor runs at the floor, above the range (corrupt) at the default, A15 */
  {
    bool a15 = false;
    const cc_c10_t eff = cc_frost_boot_value(c->cfg.frost_sp, &a15);
    if (a15) {
      c->a15_frost = true;
      logev(c, CC_LOG_A15_FROST_SP, c->cfg.frost_sp, eff);
      c->cfg.frost_sp = eff;
    }
  }
  c->epoch = 1;
  c->power = cfg->dc_injected ? CC_POWER_DC_INJECTED : CC_POWER_OK;
  c->master = CC_M_OPEN;
  c->open_reason = CC_MOPEN_ARM;
  c->ctype = CC_CT_BOOT;
  c->readback_ok = true;
  c->lost_at = c->ac_clear_since = c->low_since = c->xcheck_lost_since = CC_NEVER;
  c->acs_bad_since = c->pf_bad_since = CC_NEVER;
  c->ac_unconf_since = CC_NEVER;
  c->ac_evid_at = CC_NEVER;
  c->ll_ok_since = CC_NEVER;
  cc_pfb_init(&c->pfb);
  c->unqual_since = c->qual_since = CC_NEVER;
  c->lg_kick_hold_at = CC_NEVER;
  c->last_window_t_start = CC_NEVER;
  c->last_window_t_end = CC_NEVER;
  c->last_class_ms = c->now;
  c->ph_last_probe = CC_NEVER;
  c->ph_qual_since = CC_NEVER;
  c->daily_retry_at = CC_NEVER;
  c->acf_clear_since = CC_NEVER;
  c->hz_from = CC_NEVER;
  c->x_t0 = c->amb_t0 = CC_NEVER;
  c->recheck_last = c->now;
  c->op_persist_last = c->now;
  for (int t = 0; t < CC_NTERM; t++) c->last_cmd[t] = CC_NEVER;
  for (int i = 0; i < CC_NCH; i++) {
    cc_chan_t *h = &c->ch[i];
    h->out = cfg->configured[i] ? CC_OUT_UNKNOWN : CC_OUT_NOT_PRESENT;
    h->origin = c->now; /* §3.7: any reset -> boot */
    h->mo_cause = CC_MO_BOOT;
    h->req_low_since = c->now;
    h->last_end = CC_NEVER;
    h->pwr_unreq_since = h->amb_since = h->open_since = CC_NEVER;
    h->g_full_since = CC_NEVER;
    h->overrun_until = CC_NEVER;
    h->ext_off_count = CC_Y1_EXT_CYCLES;
    /* every drive low through boot */
    hal->set_pin(hal->ctx, REQ_PIN[i], false);
  }
  hal->set_pin(hal->ctx, CC_PIN_REQ_M, false);
  c->last_cmd[CC_T_RHSW] = c->now;
  c->last_fast = c->last_full = c->now;
  c->full_tick_req = true;
  c->frost.state = CC_FROST_DISABLED;
  cc_vring_init(&c->vring);
  cc_kick_init(&c->kick);
  c->gate.ph_auto_lift_op = -1;

  /* Gate record (§2.3.2 Persistence; §5.5 fault records read at boot). */
  cc_gate_rec_t g;
  const cc_pr_t r = cc_rec_read(hal, CC_KEY_GATE, CC_GATE_SCHEMA, &g, sizeof(g), NULL);
  if (r == CC_PR_OK) {
    c->gate = g;
    /* Round 5 #4 (Q-FW-46): a torn gate copy next to the readable one is a
     * gate rewrite cut by a reset; the readable copy is the older state. If
     * that state is an auto-liftable masked proof_hold, the lost rewrite may
     * have been the Q-FW-46 installer-only latch (nothing else durable backs
     * it), so it is read as installer-only: fail safe if the torn rewrite
     * was something else (an auto-lift, a probe count). A clean record (no
     * torn copy) keeps the permitted masked recovery. */
    if (cc_rec_has_torn_copy(hal, CC_KEY_GATE) && c->gate.proof_hold && !c->gate.ph_installer_only &&
        (!k_empty(c) || c->gate.master_short)) {
      c->gate.ph_installer_only = 1;
      c->gate_dirty = true;
      logev(c, CC_LOG_FAULT, 13, -2);
    }
  } else if (r != CC_PR_ABSENT) {
    c->e8_nvs = true; /* unreadable fault record: row 3 */
    logev(c, CC_LOG_FAULT, 8, -1);
  }
  /* Q-FW-53 (lead ruling): a retained RTC latch-pending word that is SET
   * (or corrupt: neither SET nor CLEAR) means an installer-only latch was
   * made but not confirmed in flash before this reset. It reads as
   * installer-only, the same as the flash latch, and is rewritten and
   * confirmed at the first flush (the word stays SET until then). It is
   * applied after the boot reservation check, so a proof cause found there
   * is kept. Not retained (power-on): nothing to add (the disclosed window). */
  int32_t rtc_latch = 0; /* 0: none; -3: SET; -4: corrupt */
  if (hal->rtc_word_read && hal->rtc_word_write) {
    uint32_t w = 0;
    if (!hal->rtc_word_read(hal->ctx, &w)) {
      /* not retained (power-on): start this power cycle with a defined word
       * (else a later WDT reset would read the power-on contents) */
      hal->rtc_word_write(hal->ctx, CC_RTC_LATCH_CLEAR);
    } else if (w != CC_RTC_LATCH_CLEAR) {
      rtc_latch = w == CC_RTC_LATCH_SET ? -3 : -4;
    }
  }
  /* op_time, the daily master test and the Y1 start history (Q-FW-30;
   * finding 12: bounded before use). Absent = first power-up: op_time and the
   * 24 h period start now, no starts. Unreadable or out of bounds: op_time
   * restarts at 0, the daily test is due now, and Y_CYCLES is taken as
   * spent (conservative: no Y1 start for one window). */
  cc_counters_rec_t cr;
  const cc_pr_t rc = cc_rec_read(hal, CC_KEY_COUNTERS, CC_COUNTERS_SCHEMA, &cr, sizeof(cr), NULL);
  if (rc == CC_PR_OK && cc_counters_valid(&cr)) {
    c->op_base = cr.op_time;
    c->daily_last_op = cr.daily_last_op;
    c->y1_nstarts = cr.y1_n;
    for (uint32_t i = 0; i < cr.y1_n; i++) c->y1_starts[i] = cr.y1_starts[i];
  } else if (rc == CC_PR_ABSENT) {
    c->op_base = 0;
    c->daily_last_op = 0;
    counters_persist(c);
  } else {
    c->op_base = 0;
    c->daily_last_op = -(int64_t)CC_OP_DAY_MS;
    c->y1_nstarts = CC_Y_CYCLES_MAX;
    for (unsigned i = 0; i < CC_Y_CYCLES_MAX; i++) c->y1_starts[i] = 0;
    logev(c, CC_LOG_OP_PERSIST_FAIL, CC_KEY_COUNTERS, rc == CC_PR_OK ? CC_PR_CORRUPT : rc);
    counters_persist(c);
  }
  /* the persisted auto-lift time is bounded the same way: out of range is
   * taken as "used now" (no automatic lift for 24 h of op_time) */
  if (c->gate.ph_auto_lift_op != -1 && (c->gate.ph_auto_lift_op < 0 || c->gate.ph_auto_lift_op > c->op_base))
    c->gate.ph_auto_lift_op = c->op_base;
  resv_check(c, true);
  if (rtc_latch) {
    if (!c->gate.proof_hold || !c->gate.ph_installer_only) {
      c->gate.proof_hold = 1;
      c->gate.ph_installer_only = 1;
      if (c->gate.ph_cause == CC_CAUSE_NONE) c->gate.ph_cause = CC_CAUSE_INTERRUPTED;
      logev(c, CC_LOG_FAULT, 13, rtc_latch);
    }
    c->rtc_pending = true;
    c->gate_dirty = true;
  }
}

void cc_core_selftest_done(cc_core_t *c, bool arm_proven, bool passed) {
  c->arm_proven = arm_proven;
  c->selftest_passed = passed;
  c->kick.enabled = true; /* kicks start only after the proof completed (§1.3) */
}

void cc_core_set_reset_time(cc_core_t *c, cc_ms_t rst_ms) { c->rst_ms = rst_ms; }
void cc_core_set_hold_diag(cc_core_t *c, bool cold_reset, cc_ms_t pre_reset_ms) {
  /* armed only with a known integrator-empty instant and a bound on the time
   * before the HAL reset time; otherwise suppressed (round 10 #4) */
  c->hold_diag_armed = cold_reset && pre_reset_ms >= 0;
  c->hold_pre_ms = c->hold_diag_armed ? pre_reset_ms : 0;
}

void cc_core_set_user(cc_core_t *c, const cc_user_t *user) {
  const bool control_changed = user->control != c->user.control;
  c->user = *user;
  if (control_changed && user->control != CC_CONTROL_NORMAL && c->power != CC_POWER_LOST) {
    /* Safe mode / commissioning: protective stop (heat_on_master is evaluated
     * by the master table). In `lost` (precedence 2) protect_step takes it at
     * the AC return (round 3 F7). */
    drop_all_calls(c, CC_R_NOT_READY);
  }
  c->full_tick_req = true;
}

/* Install a configuration whose stop has been taken (finding 10). */
static void cfg_install(cc_core_t *c, const cc_cfg_t *nf) {
  const bool hz_changed = nf->mains_hz != c->cfg.mains_hz;
  const bool dc_changed = nf->dc_injected != c->cfg.dc_injected;
  c->cfg = *nf;
  for (int i = 0; i < CC_NCH; i++) {
    if (!c->cfg.configured[i]) c->ch[i].out = CC_OUT_NOT_PRESENT;
    else if (c->ch[i].out == CC_OUT_NOT_PRESENT) c->ch[i].out = CC_OUT_UNKNOWN;
  }
  /* the power mode follows dc_injected at the transition, as at init.
   * Round 2 F10: from `low` too (bench power has no AC to be low on); in
   * `lost` or `shutdown` the loss is resolved first: the AC-return branch
   * picks the mode from the configuration then. */
  if (dc_changed && (c->power == CC_POWER_OK || c->power == CC_POWER_LOW || c->power == CC_POWER_DC_INJECTED)) {
    c->power = c->cfg.dc_injected ? CC_POWER_DC_INJECTED : CC_POWER_OK;
    c->low_since = CC_NEVER;
  }
  if (hz_changed) {
    /* T_BLANK / T_PROOF / windows follow mains_hz: no old-frequency window
     * is evidence after the change; sense re-qualifies on new windows. */
    c->hz_from = c->now;
    c->qualified = false;
    c->qual_since = CC_NEVER;
  }
}

static bool cfg_busy(const cc_core_t *c) { return c->master == CC_M_PROVING || c->master == CC_M_CHECK; }

bool cc_core_set_cfg(cc_core_t *c, const cc_cfg_t *cfg_in) {
  /* round 9: a line frequency other than 60 Hz (50 Hz included) is refused;
   * the configuration in force is kept */
  if (cfg_in->mains_hz != CC_MAINS_HZ) {
    c->cfg_rejects++;
    logev(c, CC_LOG_CONFIG_REJECTED, 128, cfg_in->mains_hz);
    return false;
  }
  cc_cfg_t nf = *cfg_in;
  cfg_normalise(&nf);
  /* finding 11: a frost setpoint outside 5..11.7 C is refused at the control
   * boundary; the configuration in force (and its protection) is kept */
  if (cc_frost_validate_c10(CC_ROLE_INSTALLER, nf.frost_sp) != CC_SET_OK) {
    c->cfg_rejects++;
    logev(c, CC_LOG_CONFIG_REJECTED, 64, nf.frost_sp);
    return false;
  }
  c->a15_frost = false; /* a valid value is in force again */
  /* compared with the configuration that will be in force */
  const cc_cfg_t *o = c->cfg_next_valid ? &c->cfg_next : &c->cfg;
  int32_t changed = 0;
  if (nf.profile != o->profile) changed |= 1;
  for (int i = 0; i < CC_NCH; i++)
    if (nf.configured[i] != o->configured[i] || nf.not_wired[i] != o->not_wired[i]) changed |= 2;
  if (nf.power_source != o->power_source || nf.dc_injected != o->dc_injected) changed |= 4;
  if (nf.board_rev != o->board_rev) changed |= 8;
  if (nf.y_min_off_ms != o->y_min_off_ms || nf.y_min_run_ms != o->y_min_run_ms ||
      nf.w_min_off_ms != o->w_min_off_ms || nf.w_min_run_ms != o->w_min_run_ms ||
      nf.d_min_on_ms != o->d_min_on_ms || nf.d_min_off_ms != o->d_min_off_ms)
    changed |= 16;
  if (nf.t_interlock_ms != o->t_interlock_ms || nf.changeover_ms != o->changeover_ms) changed |= 32;
  if (nf.frost_enabled != o->frost_enabled || nf.frost_sp != o->frost_sp) changed |= 64;
  if (nf.mains_hz != o->mains_hz || nf.board_probe_qualified != o->board_probe_qualified) changed |= 128;
  c->full_tick_req = true;
  if (!changed && !c->cfg_next_valid) {
    c->cfg = nf; /* fan overrun, A13 and dew point apply without a stop */
    return false;
  }
  if (!changed) {
    c->cfg_next = nf; /* preferences ride with the staged configuration */
    return false;
  }
  /* Q-FW-29: protective stop (§3.4 precedence 5: every call off at once,
   * min-run ignored; min-off and CHANGEOVER count from the stop), then normal
   * re-admission through the close procedure with R_ADMISSION cause check.
   * No restart. heat_on_master is vetoed (configuration change) until the
   * re-close; a wiring/profile/board change also returns to commissioning.
   * Finding 10: during a proof or check the whole new configuration waits
   * for the clean boundary (a heat_on_master proof is vetoed: non-pass). */
  logev(c, CC_LOG_CONFIG_CHANGE, changed, 0);
  if (changed & (1 | 2 | 4 | 8)) c->user.control = CC_CONTROL_COMMISSIONING;
  c->cfg_reclose_pending = true;
  /* Round 3 F7 (§3.4 precedence 2 over 5): in `lost`/`shutdown` the stop is
   * not taken now; W1 and G ride through. protect_step takes it at the AC
   * return (cfg_reclose_pending), the shutdown drops everything itself. */
  if (c->power != CC_POWER_LOST && c->power != CC_POWER_SHUTDOWN) drop_all_calls(c, CC_R_NOT_READY);
  if (cfg_busy(c) || c->cfg_next_valid) {
    c->cfg_next = nf;
    c->cfg_next_valid = true;
  } else {
    cfg_install(c, &nf);
  }
  return true;
}

/* Q-FW-29: resolve a pending configuration re-close once no proof or check
 * is running. The staged configuration is installed, and whatever the master
 * was doing (closed, admitting, probing, or open for a non-fault reason) the
 * next close is a fresh check close from t0 (R_ADMISSION cause check). A
 * master held open by a fault row keeps its own release path. */
static void open_master(cc_core_t *c, cc_mopen_t why, cc_cause_t cause);
static bool row3(const cc_core_t *c);
/* Round 2 F10: a staged configuration is installed at the start of the
 * first step at which no proof or check runs, before that step's window is
 * accepted or classified, so no window is judged on the old mains_hz.
 * Round 3 F7: the staged record is installed whenever it exists and nothing
 * is busy, independent of the re-close flag (an AC loss that aborts the
 * proof must not strand it). Returns true when it installed one. */
static bool cfg_stage_install(cc_core_t *c) {
  if (!c->cfg_next_valid || cfg_busy(c)) return false;
  c->cfg_next_valid = false;
  cfg_install(c, &c->cfg_next);
  logev(c, CC_LOG_CONFIG_CHANGE, 0x100, 1); /* staged configuration now in force */
  return true;
}
static void cfg_reclose_step(cc_core_t *c) {
  if (!c->cfg_reclose_pending) return;
  if (cfg_busy(c)) return; /* finish first */
  /* Round 3 F7 (§3.4: precedence 2 over 5): in `lost` W1 and G ride through
   * and the master keeps its state; the re-close waits for the AC return
   * (or the shutdown, which drops everything itself). */
  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN) return;
  if (c->ac_hold) return; /* round 6 #1: nor in the Q-FW-45 hold (as in lost) */
  (void)cfg_stage_install(c);
  c->cfg_reclose_pending = false;
  const bool was_closed = c->master == CC_M_CLOSED || c->master == CC_M_CLOSED_HOM;
  if (c->master != CC_M_OPEN || c->cl != CC_CL_IDLE) open_master(c, CC_MOPEN_CONFIG, CC_CAUSE_NONE);
  /* close types with their own stronger prerequisite keep it (ARM loss ->
   * ac_return, trust_return, installer_clear, released). A `boot` close
   * becomes a check close (Q-FW-34: at least as strict as check); its
   * BOOT_HOLD and ARM proof are not bypassed because both are floors for
   * every close in master_step (round 2 F10, §3.7). */
  const bool own_path = !was_closed && (c->ctype == CC_CT_INSTALLER_CLEAR ||
                                        c->ctype == CC_CT_AC_RETURN || c->ctype == CC_CT_TRUST_RETURN ||
                                        c->ctype == CC_CT_RELEASED);
  const bool fault_held = row3(c) || c->gate.master_open || c->gate.proof_hold;
  if (!own_path && !fault_held) {
    c->ctype = CC_CT_RECHECK;
    c->pending_recheck = true;
  }
}
bool cc_core_probe_gates_close(const cc_core_t *c) {
  const bool load_ok =
      c->gate.y1_load == CC_Y1LOAD_CONTACTOR_QUALIFIED || c->gate.y1_restart_protection != 0;
  return c->cfg.board_probe_qualified && load_ok && !c->gate.probe_miss && k_empty(c);
}

/* Round 2 F3: withdraw a reservation that never had an edge (this session
 * knows no REQ_M rise followed it). Erased and verified; failure is E8. */
static void resv_withdraw(cc_core_t *c, int32_t why) {
  if (!c->resv_held) return;
  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN) return; /* no flash; a later boot finds it */
  c->resv_held = false;
  if (c->proof_attempt > 0) c->proof_attempt--;
  logev(c, CC_LOG_RESV_WITHDRAWN, why, 0);
  if (core_rec_erase(c, CC_KEY_PROOF_RESV) != CC_PR_OK) {
    c->e8_nvs = true;
    logev(c, CC_LOG_FAULT, 8, -1);
  }
}

static void proof_inconclusive(cc_core_t *c);
static void proof_nonpass(cc_core_t *c, cc_cause_t cause);
/* proof_resv found at boot or AC return -> proof_hold cause interrupted (§2.3.2 step 5). */
static void resv_check(cc_core_t *c, bool at_boot) {
  if (!at_boot && c->resv_held && c->master == CC_M_PROBING) {
    /* written this session before a loss that suspended the probe; no edge
     * followed it, so it is not an interrupted proof */
    resv_withdraw(c, 2);
    c->master = CC_M_OPEN;
    c->cl = CC_CL_IDLE;
    return;
  }
  cc_resv_rec_t rv;
  const cc_pr_t r = cc_rec_read(c->hal, CC_KEY_PROOF_RESV, CC_RESV_SCHEMA, &rv, sizeof(rv), NULL);
  const bool dip = !at_boot && c->proof_cut && c->proof_dip;
  c->proof_dip = false;
  c->proof_cut = false;
  if (dip && r == CC_PR_OK && !(rv.flags & CC_RESV_F_MASK_CHANGED) &&
      !cc_rec_has_torn_copy(c->hal, CC_KEY_PROOF_RESV) && !c->gate.ph_installer_only) {
    /* Round 5 #3 (Q-FW-48): this session's proof, cut by a confirmed
     * sub-16 V dip with MCU continuity: inconclusive (not counted, retried
     * after 10 s above V_LL), as on the unconfirmed path. A reservation
     * carrying the Q-FW-46 mask-change flag, a torn or unreadable record
     * keeps the existing reading; a hardware trip latched in the loss keeps
     * its own fault path (its latch is not touched here). */
    proof_inconclusive(c);
    return;
  }
  if (r == CC_PR_ABSENT) return;
  c->gate.proof_hold = 1;
  /* Round 3 F3: a record flagged mask_changed (or a gate already latched
   * installer-only) keeps the installer-only reading and its cause. A torn
   * second copy next to a valid one is a rewrite cut by a reset; the only
   * rewrite of a reservation is the R4 flag, so it is read the same way
   * (fail safe if the torn copy was something else). */
  const bool torn = cc_rec_has_torn_copy(c->hal, CC_KEY_PROOF_RESV);
  if ((r == CC_PR_OK && (rv.flags & CC_RESV_F_MASK_CHANGED)) || (r == CC_PR_OK && torn)) {
    c->gate.ph_cause = CC_CAUSE_MASK_CHANGED;
    c->gate.ph_installer_only = 1;
    for (int i = 0; i < CC_NCH; i++)
      if (c->gate.k[i].in_k) c->gate.k[i].cause = CC_CAUSE_MASK_CHANGED;
  } else if (!c->gate.ph_installer_only) {
    c->gate.ph_cause = CC_CAUSE_INTERRUPTED;
    /* Round 4 Q1 (lead ruling): a masked proof (it could have ended in r4)
     * found at boot with no readable outcome takes the conservative branch:
     * installer-only. Ordinary proofs stay auto-liftable. An unreadable
     * record falls back to the K loaded from the gate. In-session (an AC
     * return) RAM still holds the outcome, so this applies at boot only. */
    const bool masked = r == CC_PR_OK ? (rv.flags & CC_RESV_F_MASKED) != 0 : !k_empty(c);
    if (at_boot && masked) c->gate.ph_installer_only = 1;
  }
  if (c->gate.ph_auto_lift_op >= 0 && cc_core_op_time(c) - c->gate.ph_auto_lift_op < CC_OP_DAY_MS)
    c->gate.ph_installer_only = 1;
  c->last_proof_failed_epoch = true;
  if (r != CC_PR_OK) {
    c->e8_nvs = true;
    logev(c, CC_LOG_FAULT, 8, -1);
  }
  gate_dirty(c);
  if (gate_flush(c)) {
    if (core_rec_erase(c, CC_KEY_PROOF_RESV) != CC_PR_OK) c->e8_nvs = true;
    else c->resv_orphan = false;
  } else {
    c->resv_orphan = true;
  }
  logev(c, CC_LOG_PROOF_ROW, 100, c->gate.ph_cause);
}

void cc_core_installer_clear(cc_core_t *c) {
  memset(c->gate.k, 0, sizeof(c->gate.k));
  c->gate.ext_energised = 0;
  c->gate.unexpected_live = 0;
  c->gate.stuck_unknown = 0;
  c->gate.master_short = 0;
  c->gate.master_open = 0;
  c->gate.proof_hold = 0;
  c->gate.ph_installer_only = 0;
  /* Q-FW-53: the installer clear ends any pending latch (a failed write of
   * the clear leaves the flash latch: still installer-only, fail safe) */
  if (c->rtc_pending) rtc_word(c, CC_RTC_LATCH_CLEAR);
  c->rtc_pending = false;
  c->latch_wfail = 0;
  c->f_latch_storage = false;
  c->e5_sense_hw = false;
  c->f_lockout_both = false;
  c->f_ac_incons = false; /* Q-FW-45: a reading still low starts a fresh hold */
  c->ac_unconf_since = CC_NEVER;
  c->ac_evid_at = c->now; /* the clear starts any fresh hold */
  c->ac_hold = false;
  cc_pfb_clear(&c->pfb); /* Q-FW-49: a disagreement still present starts a fresh dwell */
  c->g_excl_fault = false;
  for (int i = 0; i < CC_NCH; i++) {
    cc_chan_t *h = &c->ch[i];
    h->faulted = false;
    h->f_sense_ambig = false;
    h->nr_cause = CC_CAUSE_NONE;
    h->external = false;
    /* §3.7: installer clears a stuck-on -> first qualified not_energised after the clear */
    h->origin = c->now;
    c->last_ne[i] = false;
    h->mo_cause = CC_MO_FAULT;
  }
  c->pending_installer = true;
  c->ctype = CC_CT_INSTALLER_CLEAR;
  gate_dirty(c);
  gate_flush(c);
  c->full_tick_req = true;
}

/* ------------------------------------------------------------------ */
/* §2.4 power                                                          */
/* ------------------------------------------------------------------ */

static void power_step(cc_core_t *c, const cc_in_t *in) {
  const cc_status_t *st = &in->st;
  const bool xcheck = c->have_frame && c->frame.ac_xcheck_lost;
  /* Q-FW-49: PFB_OK = 0 confirms a loss like AC_FAIL (Q-FW-45: "AC_FAIL or
   * PFB confirms"); the frame cross-check stays a loss source (round 2 F2). */
  const bool pfb_lost = in->status_ok && !st->pfb_ok;
  c->ac_loss = (in->status_ok && st->ac_fail) || pfb_lost || xcheck;
  /* AC_FAIL read clear (finding 8): the `ac_return` close prerequisite
   * (AC_FAIL clear >= 1 s) for every ARM loss, not only after `lost`. */
  if (in->status_ok && !c->ac_loss) {
    if (c->acf_clear_since == CC_NEVER) c->acf_clear_since = c->now;
  } else {
    c->acf_clear_since = CC_NEVER;
  }
  /* F_HOLD_TIMER: judged on the 10 ms poll (hold_timer_poll, round 9 #4) */
  /* Q-FW-45 (lead ruling): v_ac below the no-AC threshold with AC_FAIL
   * clear is missing evidence, not an output fault. Hold the output state
   * (no P5 latch, no fan-rule stop) for at most the PFB bound. A loss
   * confirmed meanwhile (AC_FAIL, PFB_OK = 0 or the frame cross-check)
   * takes the LOST path below; a recovered reading ends the hold; still low
   * with AC_FAIL clear when one more step would pass the bound latches
   * F_AC_INCONS (outputs safe through the E6 master-gate path): the hold is
   * whole steps, never longer than CC_AC_UNCONF_MAX_MS (round 5 ruling). A
   * failed status read is no evidence either way: the timer keeps running. */
  const bool was_hold = c->ac_hold;
  if (c->ac_loss || (c->power != CC_POWER_OK && c->power != CC_POWER_LOW)) {
    c->ac_unconf_since = CC_NEVER;
    if (in->status_ok || c->ac_loss) c->ac_evid_at = c->now;
  } else if (in->status_ok) {
    if (!st->ac_fail && in->v_ac < CC_V_AC_NO_AC) {
      /* Round 5 #2: counted from the last conclusive evidence, not from this
       * step: the reading went low at some time after it, so a late step (a
       * blocking flash op or a scheduler stall before this one) is charged
       * to the bound, never added to it. */
      if (c->ac_unconf_since == CC_NEVER) c->ac_unconf_since = c->ac_evid_at != CC_NEVER ? c->ac_evid_at : c->now;
    } else {
      c->ac_unconf_since = CC_NEVER;
      c->ac_evid_at = c->now;
    }
  }
  if (c->ac_unconf_since != CC_NEVER && !c->f_ac_incons &&
      c->now - c->ac_unconf_since + CC_CTRL_STEP_MS > CC_AC_UNCONF_MAX_MS) {
    c->f_ac_incons = true;
    logev(c, CC_LOG_FAULT, 62, -1);
  }
  c->ac_hold = c->ac_unconf_since != CC_NEVER && !c->f_ac_incons;
  /* Round 5 #2: the hold froze the calls; a recovery re-evaluates them now */
  if (was_hold && !c->ac_hold) c->full_tick_req = true;
  /* Q-FW-49/51/52: the PFB_OK cross-check runs on the 10 ms poll
   * (cc_core_tick10 / cc_pfb), not here. */
  /* Detector cross-checks (E6). Q-FW-47 (lead ruling): while the Q-FW-45
   * hold runs, and after it latched F_AC_INCONS with the reading still low,
   * the low-reading clauses (V_AC < 15 V, cross-check lost, AC_FAIL clear)
   * are suspended: F_AC_INCONS is the only outcome of an unconfirmed low
   * reading, and 14.5-15 VAC is a legal low-line band. */
  if (in->status_ok) {
    const bool unconf = c->ac_unconf_since != CC_NEVER;
    const bool bad = (st->ac_fail && in->v_ac >= CC_V_AC_SENSE_HI) ||
                     (!unconf && !st->ac_fail && in->v_ac < CC_V_AC_SENSE_LO) || (!unconf && xcheck && !st->ac_fail);
    const bool pbad = (st->pf && in->v_bus >= CC_V_BUS_SENSE_HI) || (!st->pf && in->v_bus < CC_V_BUS_SENSE_LO);
    if (bad) {
      if (c->acs_bad_since == CC_NEVER) c->acs_bad_since = c->now;
    } else {
      c->acs_bad_since = CC_NEVER;
    }
    if (pbad && !unconf) { /* round 5 #2 / Q-FW-47: one disposition (F_AC_INCONS) while the reading is unconfirmed-low */
      if (c->pf_bad_since == CC_NEVER) c->pf_bad_since = c->now;
    } else {
      c->pf_bad_since = CC_NEVER;
    }
    if ((c->acs_bad_since != CC_NEVER && c->now - c->acs_bad_since > CC_AC_SENSE_DWELL_MS) ||
        (c->pf_bad_since != CC_NEVER && c->now - c->pf_bad_since > CC_AC_SENSE_DWELL_MS)) {
      if (!c->f_ac_sense) logev(c, CC_LOG_FAULT, 61, -1);
      c->f_ac_sense = true;
    }
    if (st->lockout_both && !c->f_lockout_both) {
      c->f_lockout_both = true;
      logev(c, CC_LOG_FAULT, 51, -1);
    }
  }
  /* Q-FW-48/50: the line above V_LL (V_bus over the operative band top plus
   * the measurement error) with no loss, continuously, releases the retry of
   * an inconclusive proof after 10 s. */
  if (in->v_bus > CC_V_BUS_ABOVE_LL && !c->ac_loss && in->status_ok && in->v_ac >= CC_V_AC_NO_AC) {
    if (c->ll_ok_since == CC_NEVER) c->ll_ok_since = c->now;
  } else {
    c->ll_ok_since = CC_NEVER;
  }
  /* Round 5 #3: qualified but not yet retried, and the line drops again:
   * the retry needs a new full 10 s */
  if (c->ll_retry_pending && !c->ll_wait && c->ll_ok_since == CC_NEVER) {
    c->ll_wait = true;
    logev(c, CC_LOG_PROBE_RAW, 332, 0);
  }
  if (c->ll_wait && c->ll_ok_since != CC_NEVER && c->now - c->ll_ok_since >= CC_LL_RETRY_MS) {
    c->ll_wait = false;
    logev(c, CC_LOG_PROBE_RAW, 331, 0);
  }

  if (c->power == CC_POWER_DC_INJECTED) return;

  /* Round 6 #2: sub-16 V evidence for a proof cut by this loss */
  const bool sub16 = in->status_ok && isfinite(in->v_ac) && in->v_ac < CC_V_AC_NO_AC;
  if (c->proof_cut && c->power == CC_POWER_LOST && sub16) c->proof_dip = true;

  switch (c->power) {
    case CC_POWER_OK:
    case CC_POWER_LOW:
      if (c->ac_loss) {
        c->power = CC_POWER_LOST;
        c->lost_at = c->now;
        c->ac_clear_since = CC_NEVER;
        c->dips++;
        {
          /* Last-gasp V0 / RING_VALID come from the means before the AC_FAIL
           * edge (§2.4; finding 13), frozen here so the ride-through samples
           * never replace them. A loss seen only by the frame cross-check, or
           * an edge time that is missing or implausible, has no history. */
          const bool edge_ok = in->acf_edge_valid && in->status_ok && st->ac_fail && in->acf_edge_ms <= c->now &&
                               c->now - in->acf_edge_ms <= CC_ACF_EDGE_MAX_AGE_MS;
          cc_vring_snapshot_before(&c->vring, edge_ok ? in->acf_edge_ms : CC_NEVER, &c->vring_loss);
        }
        /* 1. drop REQ_Y1; WAITING (R_MIN_OFF, power_dip). Origins move to the AC return (§3.7). */
        end_call(c, CC_Y1, CC_MO_POWER_DIP, CC_CALL_WAITING, CC_R_MIN_OFF);
        c->ch[CC_Y1].mo_cause = CC_MO_POWER_DIP;
        c->ch[CC_G].g_full_since = CC_NEVER;
        /* 2. W1 and G ride through. 3. backlight off. */
        c->hal->set_pin(c->hal->ctx, CC_PIN_BL_PWM, false);
        c->bl_on = false;
        /* A proof in flight is aborted without flash; proof_resv stays for the
         * AC-return check. Round 6 #2 (Q-FW-48): the loss cut is immediate
         * whatever confirmed it, but only a proof that saw a status-valid
         * V_AC below NO_AC (sub-16 V) in this loss, with MCU continuity, is
         * disposed as inconclusive at the same-session return (proof_dip);
         * a loss indication at normal or unknown voltage (PFB_OK alone, a
         * failed or non-finite reading) keeps the interrupted reading. */
        if (c->master == CC_M_PROVING) {
          c->proof_cut = true;
          c->proof_dip = sub16;
          m_write(c, false);
          c->master = CC_M_OPEN;
          c->open_reason = CC_MOPEN_AC_LOSS;
          c->cl = CC_CL_IDLE;
        }
        break;
      }
      if (c->power == CC_POWER_OK) {
        if (in->v_ac < CC_V_AC_LOW_ENTER) {
          if (c->low_since == CC_NEVER) c->low_since = c->now;
          if (c->now - c->low_since >= CC_LOW_DWELL_MS) c->power = CC_POWER_LOW;
        } else {
          c->low_since = CC_NEVER;
        }
      } else if (in->v_ac > CC_V_AC_LOW_EXIT) {
        c->power = CC_POWER_OK;
        c->low_since = CC_NEVER;
        c->full_tick_req = true;
      }
      break;
    case CC_POWER_LOST:
      /* AC return needs a status read that shows AC_FAIL = 0: a failed read is
       * never taken as AC return (finding 5); it counts as still lost. */
      if (!c->ac_loss && in->status_ok) {
        if (c->ac_clear_since == CC_NEVER) c->ac_clear_since = c->now;
        if (c->now - c->ac_clear_since >= CC_AC_CLEAR_MIN_MS) {
          /* Dip ends (§2.4): epoch++, proof_resv check, demand re-evaluated. */
          c->power = c->cfg.dc_injected ? CC_POWER_DC_INJECTED /* round 2 F10: changed during the loss */
                     : in->v_ac < CC_V_AC_LOW_EXIT ? CC_POWER_LOW
                                                    : CC_POWER_OK;
          c->low_since = CC_NEVER;
          c->epoch++;
          c->last_proof_failed_epoch = false;
          for (int i = 0; i < CC_NCH; i++) {
            if (c->ch[i].mo_cause != CC_MO_FAULT) c->ch[i].mo_cause = CC_MO_POWER_DIP;
            /* §3.7 dip row: the origin is the AC return (AC_FAIL clear), never earlier */
            if (c->ch[i].origin < c->ac_clear_since) c->ch[i].origin = c->ac_clear_since;
          }
          resv_check(c, false);
          if (c->master == CC_M_OPEN) c->ctype = CC_CT_AC_RETURN;
          c->full_tick_req = true;
        }
      } else {
        c->ac_clear_since = CC_NEVER;
        if (c->now - c->lost_at >= CC_T_C_LOST_MS) {
          /* Shutdown commit (§2.4 step 1): REQ_W1, REQ_G, then REQ_M; RUN_HOLD high. */
          c->power = CC_POWER_SHUTDOWN;
          c->hal->set_pin(c->hal->ctx, CC_PIN_RUN_HOLD, true);
          c->run_hold = true;
          protective_stop(c, CC_W1, CC_R_NO_AC);
          req_low(c, CC_W1);
          c->g_for_y1 = false;
          c->ch[CC_G].overrun_until = CC_NEVER;
          protective_stop(c, CC_G, CC_R_NO_AC);
          req_low(c, CC_G);
          req_low(c, CC_Y1);
          m_write(c, false);
          c->master = CC_M_OPEN;
          c->open_reason = CC_MOPEN_AC_LOSS;
          c->cl = CC_CL_IDLE;
          c->chk = CC_CHK_IDLE;
          c->hom_closed = false;
          for (int i = 0; i < CC_NCH; i++) {
            c->ch[i].mo_cause = CC_MO_POWER_DIP;
          }
          cc_lg_params_t p;
          float v0 = 0.0f;
          const bool rv = cc_vring_valid(&c->vring_loss) && cc_vring_v0(&c->vring_loss, &v0);
          cc_lg_params(rv, v0, in->c_est, in->cell_ntc_c, in->holdup_ready && !in->holdup_degraded, &p);
          if (!rv) logev(c, CC_LOG_LG_NO_HISTORY, 0, 0);
          if (!p.guaranteed) logev(c, CC_LOG_LG_NOT_GUARANTEED, 0, 0);
          cc_lg_begin(&c->lg, &p, c->now);
        }
      }
      break;
    case CC_POWER_SHUTDOWN: {
      if (c->lg.step == CC_LG_STEP_DONE) {
        if (!c->ac_loss && c->lg_kick_hold_at == CC_NEVER) c->lg_kick_hold_at = c->lg.t_released + CC_KICK_HOLD_AFTER_LG_MS;
        if (c->lg_kick_hold_at != CC_NEVER && c->now >= c->lg_kick_hold_at) c->kick.withheld = true;
        break;
      }
      cc_lg_in_t li = {
          .v_max50 = cc_vring_max50(&c->vring),
          .flash_busy = in->flash_busy,
          .persist_busy = in->persist_busy,
          .ha_session_open = in->ha_session_open,
          .ha_busy = in->ha_busy,
          .ntfy_enabled = in->ntfy_enabled,
          .ntfy_busy = in->ntfy_busy,
      };
      c->lg_action = cc_lg_step(&c->lg, c->now, &li);
      if (c->lg_action == CC_LGA_RELEASE || c->lg.released) {
        if (c->run_hold) {
          c->hal->set_pin(c->hal->ctx, CC_PIN_RUN_HOLD, false);
          c->run_hold = false;
          if (c->lg.stop_early) logev(c, CC_LOG_LG_STOP_EARLY, 0, 0);
        }
      }
      break;
    }
    default:
      break;
  }
}

/* ------------------------------------------------------------------ */
/* §2.3 sense qualification, out, src and §3.7 origins                 */
/* ------------------------------------------------------------------ */

static cc_out_t out_of_ts(cc_ts_t t) {
  switch (t) {
    case CC_TS_FULL: return CC_OUT_FULL;
    case CC_TS_HALF_POS: return CC_OUT_HALF_POS;
    case CC_TS_HALF_NEG: return CC_OUT_HALF_NEG;
    case CC_TS_OFF: return CC_OUT_OFF;
    case CC_TS_OPEN: return CC_OUT_OPEN;
    case CC_TS_NO_AC: return CC_OUT_NO_AC;
    default: return CC_OUT_AMBIGUOUS;
  }
}

static bool e5e6(const cc_core_t *c) {
  return c->e5_sense_hw || c->f_lockout_both || c->f_ac_sense || c->f_hold_timer || c->f_ac_incons;
}

static bool in_blank(const cc_core_t *c, int term) {
  if (!c->have_frame) return true;
  cc_ms_t lc = c->last_cmd[CC_T_RHSW];
  if (term != CC_T_RHSW && c->last_cmd[term] > lc) lc = c->last_cmd[term];
  if (lc == CC_NEVER) return false;
  return c->frame.t_start < lc + t_blank(c);
}

/* Round 3 F5: a switching blank that is actually running, judged on time
 * alone (in_blank is also true when there is no window at all). It lasts
 * until the first window wholly after T_BLANK can have been delivered:
 * T_BLANK + T_WIN + one classification period from the last command. */
static bool real_blank(const cc_core_t *c, int term) {
  cc_ms_t lc = c->last_cmd[CC_T_RHSW];
  if (term != CC_T_RHSW && c->last_cmd[term] > lc) lc = c->last_cmd[term];
  if (lc == CC_NEVER) return false;
  return c->now - lc < t_blank(c) + cc_t_win_ms(c->cfg.mains_hz) + CC_CLASSIFY_PERIOD_MS;
}

/* A frame is evidence only if it is complete, newer than the last one used
 * and fresh: it ended no more than CC_CLASS_MAX_AGE_MS ago and not in the
 * future (review finding 2; §1.3 "a terminal classification ran within
 * 200 ms"). Anything else is no window: sense is unqualified and nothing
 * old is re-used as current evidence. */
static bool frame_acceptable(const cc_core_t *c, const cc_in_t *in, cc_ms_t now) {
  const cc_sense_frame_t *f = in->frame;
  if (!f || !f->complete) return false;
  /* round 2 F2: the window's own timestamps are the evidence time; they
   * must be plausible (start before end, the T_WIN length of the configured
   * frequency within CC_WIN_LEN_TOL_MS) and advance in both start and end. */
  if (f->t_end <= f->t_start) return false;
  {
    const cc_ms_t len = f->t_end - f->t_start, w = cc_t_win_ms(c->cfg.mains_hz);
    if (len + CC_WIN_LEN_TOL_MS < w || len > w + CC_WIN_LEN_TOL_MS) return false;
  }
  if (c->last_window_t_start != CC_NEVER && f->t_start <= c->last_window_t_start) return false;
  if (c->last_window_t_end != CC_NEVER && f->t_end <= c->last_window_t_end) return false;
  if (f->t_end > now || now - f->t_end > CC_CLASS_MAX_AGE_MS) return false;
  /* finding 10: a window at the old mains frequency is never evidence */
  if (f->mains_hz != c->cfg.mains_hz) return false;
  if (c->hz_from != CC_NEVER && f->t_start < c->hz_from) return false;
  return true;
}

/* Round 2 F2: the new window is installed before the power manager runs, so
 * a cross-check-only AC loss acts on the step that carries it, and the
 * classification time is the window's end (acquisition), not its receipt. */
static void frame_install(cc_core_t *c, const cc_in_t *in) {
  if (c->win_new) {
    c->frame = *in->frame;
    c->last_window_t_start = in->frame->t_start;
    c->last_window_t_end = in->frame->t_end;
    c->last_class_ms = in->frame->t_end; /* only a valid new classification counts (§1.3) */
  }
  c->have_frame = c->win_new; /* a stale, repeated or missing frame is no window */
}

static void sense_step(cc_core_t *c, const cc_in_t *in) {
  c->f_sense_ref = c->have_frame && c->frame.f_sense_ref;
  const cc_term_win_t *rh = &c->frame.t[CC_T_RHSW];
  c->rh_valid = c->have_frame && rh->valid[0] && rh->valid[1];
  c->rh_ts = c->have_frame ? rh->ts : CC_TS_AMBIGUOUS;
  for (int p = 0; p < 2; p++) {
    cc_rho_t r = c->have_frame ? rh->rho[p] : CC_RHO_X;
    if (!in->status_ok || c->ac_loss || c->f_sense_ref || !c->have_frame || !rh->valid[p]) r = CC_RHO_X;
    c->rho[p] = r;
  }
  for (int i = 0; i < CC_NCH; i++) {
    c->ch[i].raw = c->have_frame ? c->frame.t[i].ts : CC_TS_AMBIGUOUS;
    c->ch[i].raw_valid = c->have_frame && c->frame.t[i].valid[0] && c->frame.t[i].valid[1];
    if (c->ac_loss) c->ch[i].raw = CC_TS_NO_AC;
  }

  /* request read-back (round 2 F3: required; missing = not read back) */
  const bool rb = rb_all_ok(c);
  c->readback_ok = rb;

  cc_sq_t q = CC_SQ_OK;
  if (!in->status_ok) q = CC_SQ_STATUS;
  else if (!rb) q = CC_SQ_READBACK;
  else if (!c->have_frame) q = CC_SQ_NO_WINDOW;
  else if (c->f_sense_ref) q = CC_SQ_SENSE_REF;
  else if (c->ac_loss || c->rh_ts == CC_TS_NO_AC || c->rh_ts == CC_TS_AMBIGUOUS) q = CC_SQ_RHSW;
  else if (!c->rh_valid) q = CC_SQ_INVALID_WINDOW;
  else if (in_blank(c, CC_T_RHSW) || c->master == CC_M_PROVING) q = CC_SQ_BLANK; /* not evaluated while proving */
  else if (m_high(c) ? c->rh_ts != CC_TS_FULL : !open_pattern_ok(c))
    q = CC_SQ_MASTER_MISMATCH;
  else if (e5e6(c)) q = CC_SQ_E5E6;
  c->sq = q;
  /* Q-FW-46 (lead ruling): with proof_hold set and a known-fault mask, an
   * open-pattern mismatch (the masked fault is no longer what Rh_sw shows)
   * makes the hold installer-only, as a changed mask does at r4/P3 and as a
   * masked interrupted proof does (round 4 Q1). Never auto-lifts after. */
  if (q == CC_SQ_MASTER_MISMATCH && !m_high(c) && c->gate.proof_hold && !c->gate.ph_installer_only &&
      (!k_empty(c) || c->gate.master_short)) {
    c->gate.ph_installer_only = 1;
    gate_dirty(c);
    (void)gate_flush(c); /* a failed write is E8 (logged); RAM keeps the latch */
    logev(c, CC_LOG_FAULT, 13, -1);
  }
  const bool was = c->qualified;
  c->qualified = q == CC_SQ_OK;
  if (c->qualified) {
    if (!was || c->qual_since == CC_NEVER) c->qual_since = c->now;
    c->unqual_since = CC_NEVER;
    /* finding 9: a call held only by `checking` is re-evaluated as soon as
     * sense qualifies after a close, not at the next 10 s full tick. */
    if (!was)
      for (int i = 0; i < CC_NCH; i++)
        if ((c->ch[i].call == CC_CALL_WAITING || c->ch[i].call == CC_CALL_HELD) && c->ch[i].reason == CC_R_CHECKING)
          c->full_tick_req = true;
  } else {
    c->qual_since = CC_NEVER;
    if (c->unqual_since == CC_NEVER && q != CC_SQ_BLANK) c->unqual_since = c->now;
    if (q == CC_SQ_BLANK) c->unqual_since = CC_NEVER;
  }

  for (int i = 0; i < CC_NCH; i++) {
    cc_chan_t *h = &c->ch[i];
    cc_out_t o;
    if (!c->cfg.configured[i]) o = CC_OUT_NOT_PRESENT;
    else if (c->power == CC_POWER_DC_INJECTED) o = CC_OUT_BENCH;
    else if (c->ac_loss || (in->status_ok && in->v_ac < CC_V_AC_NO_AC)) o = CC_OUT_NO_AC;
    else if (in_blank(c, i) || !c->qualified) o = CC_OUT_UNKNOWN;
    else o = out_of_ts(h->raw);
    h->out = o;

    /* §3.7 origin: moved to now at every classification at which the channel is
     * not not_energised under qualified sense. A blanking gap between two
     * not_energised readings is bridged (Q-FW-16). During proving the raw
     * proof window is the evidence. */
    if (!c->cfg.configured[i]) {
      h->origin = c->boot_ms;
      continue;
    }
    bool ne, gap;
    if (c->master == CC_M_PROVING && !c->ac_loss) {
      /* Round 2 F5: during a proof only a genuine blank is bridged: the
       * status read, read-back, reference and window are trusted (the
       * sense qualification reached its BLANK row, which a proof always
       * yields once every earlier row passed), and the terminal is inside
       * its blanking interval. A published NO_AC is never not_energised. */
      gap = q == CC_SQ_BLANK && in_blank(c, i) && o != CC_OUT_NO_AC;
      ne = !gap && q == CC_SQ_BLANK && o != CC_OUT_NO_AC && h->raw_valid &&
           (h->raw == CC_TS_OFF || h->raw == CC_TS_OPEN);
    } else {
      /* Q-FW-16 (lead): bridged only inside the blanking window; any other
       * unqualified reading (status, read-back, invalid window, mismatch)
       * moves the origin. */
      gap = in_blank(c, i) && (c->qualified || q == CC_SQ_BLANK);
      ne = cc_not_energised(c, (cc_ch_t)i);
    }
    if (gap && !ne) {
      h->origin_bridge = true;
    } else if (ne) {
      /* §3.7 latest plausible dropout (finding 5): the first qualified
       * not_energised classification after any reading that was not one
       * (energised, untrusted, unknown, no window) is the origin. Only a
       * blanking gap between two not_energised readings is bridged. */
      if (!c->last_ne[i]) h->origin = c->now;
      h->origin_bridge = false;
      c->last_ne[i] = true;
    } else {
      h->origin = c->now;
      h->origin_bridge = false;
      c->last_ne[i] = false;
    }
  }
}

static void src_step(cc_core_t *c) {
  for (int i = 0; i < CC_NCH; i++) {
    cc_chan_t *h = &c->ch[i];
    cc_src_t s;
    h->src_cause = CC_CAUSE_NONE;
    if (!c->cfg.configured[i]) s = CC_SRC_NONE;
    else if (c->chk != CC_CHK_IDLE && (c->chk_terms & (1u << i))) s = CC_SRC_CHECKING;
    else if (c->gate.k[i].in_k) {
      s = c->gate.k[i].kind == CC_CK_STUCK_ON ? CC_SRC_STUCK_ON : CC_SRC_UNRESOLVED;
      h->src_cause = (cc_cause_t)c->gate.k[i].cause;
    } else if (h->external) s = CC_SRC_EXTERNAL;
    else if (h->nr_cause != CC_CAUSE_NONE) {
      s = CC_SRC_NOT_RESPONDING;
      h->src_cause = h->nr_cause;
    } else if (h->out == CC_OUT_AMBIGUOUS || h->out == CC_OUT_NO_AC || h->out == CC_OUT_UNKNOWN) {
      s = (h->out == CC_OUT_AMBIGUOUS && i != CC_G && h->amb_since != CC_NEVER &&
           c->now - h->amb_since >= CC_T_AMB_MS && !h->drv)
              ? CC_SRC_UNREQUESTED
              : CC_SRC_UNKNOWN;
    } else if (cc_powered(c, (cc_ch_t)i)) {
      s = (h->drv && c->master == CC_M_CLOSED) ? CC_SRC_THERMOSTAT : CC_SRC_UNREQUESTED;
    } else {
      s = CC_SRC_NONE;
    }
    h->src = s;
  }
}

/* ------------------------------------------------------------------ */
/* §2.3.1 check                                                        */
/* ------------------------------------------------------------------ */

static void open_master(cc_core_t *c, cc_mopen_t why, cc_cause_t cause) {
  if (m_high(c)) m_write(c, false);
  if (c->master == CC_M_CLOSED || c->master == CC_M_CLOSED_HOM) {
    drop_all_calls(c, why == CC_MOPEN_FAULT ? CC_R_FAULT : CC_R_CHECKING);
  }
  c->master = CC_M_OPEN;
  c->open_reason = why;
  c->open_cause = cause;
  c->hom_closed = false;
  c->cl = CC_CL_IDLE;
}

static void start_check(cc_core_t *c, uint8_t terms) {
  /* 1. drop the opposing call; W1 and Y1 both powered: REQ_Y1 at once. */
  if (terms & (1u << CC_W1)) protective_stop(c, CC_Y1, CC_R_W1_EXTERNAL);
  if (terms & (1u << CC_Y1)) protective_stop(c, CC_W1, CC_R_Y1_EXTERNAL);
  for (int i = 0; i < CC_NCH; i++)
    if (terms & (1u << i)) c->chk_cls[i] = cls_of_ts(c->ch[i].raw);
  drop_all_calls(c, CC_R_CHECKING);
  m_write(c, false);
  c->master = CC_M_CHECK;
  c->hom_closed = false;
  c->chk = CC_CHK_BLANK;
  c->chk_terms = terms;
  c->chk_t0 = c->now;
  c->chk_recheck = false;
}

/* No eligible window within row 7's bound (finding 9): no verdict. Nothing
 * is inferred; the master stays open and re-closes only once sense has been
 * trusted again for CC_TRUST_RETURN_MS, through the full probe and proof. */
#define CC_CHECK_NO_WINDOW_MS 1000 /* §2.3.2 row 7: the master is open <= 1 s for a test */
#define CC_CHECK_AMB_MAX_MS 2300   /* T_AMB path B ceiling (§2.3, "<= 2.3 s") */
static void check_finish(cc_core_t *c, bool permit_recheck);
static void check_no_verdict(cc_core_t *c) {
  logev(c, CC_LOG_RECHECK, (int32_t)c->chk_terms, -1);
  check_finish(c, false);
  c->trust_wait = true;
  c->ctype = CC_CT_TRUST_RETURN;
}

static void check_finish(cc_core_t *c, bool permit_recheck) {
  c->chk = CC_CHK_IDLE;
  c->chk_terms = 0;
  c->chk_daily = false;
  c->master = CC_M_OPEN;
  c->open_reason = CC_MOPEN_FAULT;
  c->ctype = permit_recheck ? CC_CT_RECHECK : CC_CT__COUNT;
  c->pending_recheck = permit_recheck;
  c->full_tick_req = true;
}

/* Daily master test (§2.3.2 row 7, §5.1): REQ_M = 0 for <= 1 s; TS_RHSW must
 * enter PROBE. Read with the stage-1 table: r9/r10 = the master opened;
 * r6/r7 = F_MASTER_SHORT (E7 stuck_closed, degraded: outputs still work).
 * Either result, or no verdict within 1 s, permits a recheck close (§2.3.2
 * close types: daily test result "F_MASTER_SHORT, nothing found"). */
static void daily_step(cc_core_t *c, bool new_window) {
  int32_t row = -1, verdict = 0;
  /* round 2 F9: only a window acquired inside the 1 s bound is evidence */
  if (new_window && !in_blank(c, CC_T_RHSW) && c->frame.t_start >= c->chk_t0 &&
      c->frame.t_end <= c->chk_t0 + CC_DAILY_TEST_MS) {
    bool any_full = false;
    for (int i = 0; i < CC_NCH; i++)
      if (c->ch[i].raw == CC_TS_FULL) any_full = true;
    const cc_s1_t r1 = cc_probe_stage1(c->rho[0], c->rho[1], cur_mask(c), any_full);
    row = (int32_t)r1;
    if (r1 == CC_S1_R9 || r1 == CC_S1_R10) {
      verdict = 1;
    } else if (r1 == CC_S1_R6 || r1 == CC_S1_R7) {
      const cc_cls_t cls = r1 == CC_S1_R6 ? CC_CLS_FULL : (c->rho[0] == CC_RHO_W ? CC_CLS_HALF_POS : CC_CLS_HALF_NEG);
      c->gate.master_short = (uint8_t)(cls + 1);
      gate_dirty(c);
      logev(c, CC_LOG_FAULT, 71, cls);
      verdict = 2;
    }
  }
  if (verdict == 0 && c->now - c->chk_t0 < CC_DAILY_TEST_MS) return;
  logev(c, CC_LOG_DAILY_TEST, row, verdict);
  /* F_MASTER_SHORT first, then the timestamp (finding 9). Round 2 F9: the
   * test counts as done only once its result is durable; a failed fault
   * commit keeps the daily test due (retried after T_RECHECK). */
  const bool durable = gate_flush(c);
  if (verdict != 0 && durable) {
    /* Only a verdict is a daily test (finding 9): a timeout with no
     * eligible window retries after CC_T_RECHECK_MS and keeps the 24 h
     * period running from the last real test. */
    c->daily_last_op = cc_core_op_time(c);
    c->daily_retry_at = CC_NEVER;
    counters_persist(c); /* Q-FW-30 */
  } else {
    c->daily_retry_at = c->now + CC_T_RECHECK_MS;
  }
  check_finish(c, true);
}

static void check_step(cc_core_t *c, bool new_window, const cc_in_t *in) {
  if (c->chk == CC_CHK_IDLE) return;
  if (c->chk_daily) {
    daily_step(c, new_window);
    return;
  }
  /* finding 9: no eligible window within the bound -> no verdict. Before
   * any window: 1 s (row 7). Waiting out an ambiguous reading (§2.3.1
   * table: unresolved after T_AMB): T_AMB's 2.3 s path B ceiling.
   * Round 2 F9: a window counts only if acquired inside the bound, and the
   * deadline is checked first. */
  const cc_ms_t lim = c->chk == CC_CHK_BLANK ? CC_CHECK_NO_WINDOW_MS : CC_CHECK_AMB_MAX_MS;
  /* Round 3 F6: a window acquired in time but delivered after the bound is
   * not a verdict either (the verdict itself must fall inside the bound). */
  if (!new_window || in_blank(c, CC_T_RHSW) || c->frame.t_start < c->chk_t0 ||
      c->frame.t_end > c->chk_t0 + lim || c->now > c->chk_t0 + lim) {
    if (c->now - c->chk_t0 >= lim) check_no_verdict(c);
    return;
  }
  c->chk = CC_CHK_READ;
  bool permit = true, wait = false;
  const cc_mask_t m = cur_mask(c);
  for (int x = 0; x < CC_NCH; x++) {
    if (!(c->chk_terms & (1u << x))) continue;
    bool other_full = false, any_amb = false;
    for (int o = 0; o < CC_NCH; o++) {
      if (!c->cfg.configured[o] && c->ch[o].raw != CC_TS_FULL) continue;
      if (o != x && c->ch[o].raw == CC_TS_FULL) other_full = true;
      if (c->ch[o].raw == CC_TS_AMBIGUOUS) any_amb = true;
    }
    cc_ckr_in_t ci = {
        .tsx = c->ch[x].raw,
        .rh = {c->rho[0], c->rho[1]},
        .m = m,
        .k_empty = k_empty(c),
        .other_full = other_full,
        .any_ambiguous = any_amb,
        .window_ok = in->status_ok && !c->f_sense_ref && !c->ac_loss && c->ch[x].raw_valid,
        .master_short = c->gate.master_short != 0,
    };
    bool mshort = false;
    const cc_ckr_t r = cc_check_decide(&ci, &mshort);
    switch (r) {
      case CC_CKR_CLEAR:
        break; /* Q-FW-31: known master short, the terminal reads off now: nothing found */
      case CC_CKR_STUCK_ON:
        if (c->chk_recheck && c->ch[x].external) {
          /* finding 9: a T_RECHECK of an `external` terminal that reads off
           * with the master open says only that the outside feed may have
           * ended. Nothing new is inferred and `external` stays: §2.3.1 ends
           * it only when the terminal is not_energised with the master
           * closed, which the recheck close then shows. */
          break;
        }
        k_add(c, (cc_ch_t)x, CC_CK_STUCK_ON, c->chk_cls[x], CC_CAUSE_NONE);
        if (x != CC_G) permit = false; /* W1 row 4, Y1 row 3; G re-closes (lead) */
        break;
      case CC_CKR_EXTERNAL:
        c->ch[x].external = true;
        c->ch[x].ext_off_count = 0;
        if (x != CC_W1) c->gate.ext_energised |= (uint8_t)(1u << x), gate_dirty(c);
        if (x == CC_G) c->ch[CC_G].faulted = true;
        break;
      case CC_CKR_UNRESOLVED_MASKED:
        k_add(c, (cc_ch_t)x, CC_CK_UNRESOLVED, c->chk_cls[x], CC_CAUSE_MASKED);
        if (x != CC_G) permit = false;
        break;
      case CC_CKR_SENSE_HW:
        c->e5_sense_hw = true;
        logev(c, CC_LOG_FAULT, 50, x);
        permit = false;
        break;
      case CC_CKR_AMBIG_WAIT:
        if (c->now - c->chk_t0 >= CC_T_AMB_MS) {
          k_add(c, (cc_ch_t)x, CC_CK_UNRESOLVED, CC_CLS_FULL, CC_CAUSE_AMBIGUOUS);
          c->ch[x].f_sense_ambig = true;
          if (x != CC_G) permit = false;
        } else {
          wait = true;
        }
        break;
      case CC_CKR_UNEXPECTED_LIVE:
        c->gate.unexpected_live = 2;
        c->gate.ul_term = (uint8_t)x;
        gate_dirty(c);
        permit = false;
        break;
      case CC_CKR_BACKFEED:
      default:
        k_add(c, (cc_ch_t)x, CC_CK_UNRESOLVED, c->chk_cls[x], CC_CAUSE_BACKFEED);
        if (mshort) {
          c->gate.master_short = (uint8_t)(CC_CLS_FULL + 1);
          gate_dirty(c);
        }
        if (x != CC_G) permit = false;
        break;
    }
  }
  if (wait) return;
  /* After any check Y1 is conservative: §3.7 origins moved by sense. */
  check_finish(c, permit);
}

/* Unrequested powered terminals (§2.3.1 trigger, P1/P1B) with the master closed. */
static void trigger_step(cc_core_t *c, bool new_window) {
  if (c->chk != CC_CHK_IDLE) return;
  if (!(c->master == CC_M_CLOSED || c->master == CC_M_CLOSED_HOM)) return;
  /* round 6 #1: nor a sense-triggered check in the Q-FW-45 hold */
  if (!c->qualified || c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN || c->ac_hold) return;
  uint8_t terms = 0;
  bool wy_calling = calling(&c->ch[CC_W1]) || calling(&c->ch[CC_Y1]);
  for (int i = 0; i < CC_NCH; i++) {
    cc_chan_t *h = &c->ch[i];
    if (!c->cfg.configured[i] && !cc_ts_powered(h->raw)) continue;
    if (h->drv || h->external || c->gate.k[i].in_k) {
      h->pwr_unreq_since = CC_NEVER;
      h->amb_since = CC_NEVER;
      continue;
    }
    if (i == CC_W1 && c->master == CC_M_CLOSED_HOM) continue;
    if (i == CC_G && c->g_for_y1) continue;
    if (in_blank(c, i)) continue;
    if (cc_ts_powered(h->raw)) {
      if (h->pwr_unreq_since == CC_NEVER) h->pwr_unreq_since = c->now;
      if (new_window) {
        if (i == CC_G && wy_calling) {
          h->faulted = true; /* F_G_UNREQUESTED; check deferred */
          c->chk_g_deferred = true;
          continue;
        }
        terms |= (uint8_t)(1u << i);
      }
    } else {
      h->pwr_unreq_since = CC_NEVER;
    }
    if (i != CC_G && h->raw == CC_TS_AMBIGUOUS) {
      if (h->amb_since == CC_NEVER) h->amb_since = c->now;
      if (c->now - h->amb_since >= CC_T_AMB_MS) {
        h->f_sense_ambig = true;
        terms |= (uint8_t)(1u << i);
      }
    } else {
      h->amb_since = CC_NEVER;
    }
  }
  if (c->chk_g_deferred && !wy_calling && cc_ts_powered(c->ch[CC_G].raw) && !c->ch[CC_G].drv) {
    terms |= (uint8_t)(1u << CC_G);
    c->chk_g_deferred = false;
  }
  if (terms) start_check(c, terms);
}

/* Q-FW-27: at a T_RECHECK, an excluded G's fault clears when G is classified
 * qualified (not ambiguous) and consistent with its commanded state. */
static bool g_excl_try_clear(cc_core_t *c) {
  cc_chan_t *g = &c->ch[CC_G];
  if (!c->qualified || in_blank(c, CC_G) || !g->raw_valid) return false;
  if (g->raw == CC_TS_AMBIGUOUS || g->raw == CC_TS_NO_AC) return false;
  if (cc_ts_powered(g->raw) != g->drv) return false;
  c->g_excl_fault = false;
  g->f_sense_ambig = false;
  if (g->nr_cause == CC_CAUSE_NONE && !c->gate.k[CC_G].in_k && !g->f_open && !g->external) g->faulted = false;
  logev(c, CC_LOG_G_EXCL_CLEARED, (int32_t)g->raw, g->drv);
  c->full_tick_req = true;
  return true;
}

/* Scheduled checks with the master closed (not for heat_on_master):
 * T_RECHECK of `external` terminals (§2.3.1) and of an excluded G (Q-FW-27),
 * and the daily master test (§2.3.2 row 7, §5.1). Both run only at a moment
 * with no W1/Y1 call; the daily test also needs no G call or drive. A
 * recheck overdue by CC_T_RECHECK_G_MS (60 min since the last one) may
 * interrupt a G call (Q-FW-28). An external recheck ends in a recheck close
 * (full probe and proof). The daily test runs every 24 h of op_time, counted
 * from the last daily test (persisted; a boot is not a test, Q-FW-30). */
static void sched_step(cc_core_t *c) {
  uint8_t ext = 0;
  for (int i = 0; i < CC_NCH; i++)
    if (c->cfg.configured[i] && c->ch[i].external) ext |= (uint8_t)(1u << i);
  if (!ext && !c->g_excl_fault) c->recheck_last = c->now; /* the period starts when a recheck is needed */
  if (c->master != CC_M_CLOSED || c->chk != CC_CHK_IDLE) return;
  /* round 6 #1: no scheduled check starts in the Q-FW-45 hold (a diagnostic
   * on missing AC evidence; it waits for the recovery or the fault) */
  if (!c->qualified || c->power != CC_POWER_OK || c->ac_hold) return;
  const cc_chan_t *w = &c->ch[CC_W1], *y = &c->ch[CC_Y1], *g = &c->ch[CC_G];
  if (calling(w) || calling(y) || w->drv || y->drv) return;
  const bool g_busy = calling(g) || g->drv;
  if ((ext || c->g_excl_fault) && c->now - c->recheck_last >= CC_T_RECHECK_MS &&
      (!g_busy || c->now - c->recheck_last >= CC_T_RECHECK_G_MS)) {
    c->recheck_last = c->now;
    logev(c, CC_LOG_RECHECK, ext, g_busy);
    if (c->g_excl_fault) (void)g_excl_try_clear(c);
    if (ext) {
      start_check(c, ext);
      c->chk_recheck = true;
      return;
    }
  }
  if (!g_busy && cc_core_op_time(c) - c->daily_last_op >= CC_OP_DAY_MS &&
      (c->daily_retry_at == CC_NEVER || c->now >= c->daily_retry_at)) {
    drop_all_calls(c, CC_R_CHECKING);
    m_write(c, false);
    c->master = CC_M_CHECK;
    c->hom_closed = false;
    c->chk = CC_CHK_BLANK;
    c->chk_terms = 0;
    c->chk_daily = true;
    c->chk_t0 = c->now;
  }
}

/* ------------------------------------------------------------------ */
/* §2.3.2 master table and close procedure                             */
/* ------------------------------------------------------------------ */

static bool row3(const cc_core_t *c) {
  return c->gate.k[CC_Y1].in_k || c->gate.stuck_unknown || c->gate.unexpected_live || c->e8_nvs;
}
static bool row4(const cc_core_t *c) { return c->gate.k[CC_W1].in_k != 0; }

static bool installer_fault_other(const cc_core_t *c) {
  /* E2, E4, E6, E7, E8, E10, E11 (E1 and E9 excepted). E5 added (Q-FW-12). */
  return c->gate.k[CC_Y1].in_k || (c->gate.ext_energised & (1u << CC_Y1)) || c->f_ac_sense || c->f_hold_timer ||
         c->gate.master_short || c->gate.master_open || c->e8_nvs || c->gate.unexpected_live ||
         c->gate.stuck_unknown || c->e5_sense_hw || c->f_lockout_both || c->f_ac_incons;
}

/* Heat wanted for heat_on_master, evaluated with this step's inputs
 * (finding 6): the L2 `want` is refreshed only at a full tick, so a mode
 * change or a satisfied setpoint would otherwise reach the master one full
 * tick late. Heat is wanted only if the last full tick wanted it AND the
 * current inputs still want it (a new demand waits for the full tick). */
static bool heat_wanted(const cc_core_t *c, const cc_in_t *in) {
  if (!c->ch[CC_W1].want) return false;
  const bool hd = in->t_ctrl_valid && cc_hyst_heat(c->cfg.profile, c->heat_dem, in->t_ctrl, c->user.sp_heat);
  const bool mode_heat = c->user.mode == CC_MODE_HEAT && hd;
  const bool frost = c->cfg.frost_enabled && c->frost.state == CC_FROST_ACTIVE && in->t_frost_valid;
  return mode_heat || frost;
}

/* heat_on_master protective-stop vetoes (§2.3.2 first bullet; §3.4
 * precedence 5): power != ok, invalid T_ctrl without a valid frost source,
 * configuration change, commissioning. With no valid T_ctrl only frost
 * demand on a valid frost source counts as heat wanted. */
static bool hom_stop_veto(const cc_core_t *c) {
  if (c->power != CC_POWER_OK) return true;
  if (c->user.control == CC_CONTROL_COMMISSIONING || c->cfg_reclose_pending) return true;
  if (!c->cell_keep) return true; /* §11c: existing outputs open */
  if (c->rs_fail) return true;    /* round 11 #2 */
  if (!c->tc_valid && !(c->tf_valid && c->frost.state == CC_FROST_ACTIVE)) return true;
  return false;
}

/* Round 4 Q2 (lead ruling) / review round 4 #3: the heat_on_master vetoes
 * that act in `lost` (§3.4 precedence 2 otherwise: W1 rides through). Only
 * trustworthy evidence of an unsafe output state and hardware-priority
 * trips count:
 *  - hardware trips: LOCKOUT_BOTH or HOLD_TRIP on a status read;
 *  - latched unsafe-output faults: Y1 stuck on (K) or externally energised,
 *    a shorted master, an unexpected live terminal, a stuck unknown;
 *  - REQ_Y1 driven under a W1-only close;
 *  - a fresh, trustworthy window (status read, AC present: not NO_AC, no
 *    reference fault, both polarities valid, outside blanking) showing Y1
 *    powered or a configured terminal ambiguous.
 * Not unsafe-output evidence, and so taken at the return: NO_AC; missing,
 * stale or invalid windows; stop vetoes (power, commissioning, a
 * configuration re-close, T_ctrl invalid, demand ended); and the faults that
 * say nothing about an output (F_AC_SENSE, F_HOLD_TIMER, master stuck open,
 * E8 NVS, F_SENSE_HW). */
static bool hom_unsafe_veto(const cc_core_t *c, const cc_in_t *in) {
  if (c->rs_fail) return true; /* round 11 #2: R_S protection failed, acts in `lost` */
  if (c->f_lockout_both || (in->status_ok && (in->st.lockout_both || in->st.hold_trip))) return true;
  if (c->gate.k[CC_Y1].in_k || (c->gate.ext_energised & (1u << CC_Y1)) || c->gate.master_short ||
      c->gate.unexpected_live || c->gate.stuck_unknown)
    return true;
  if (c->cfg.configured[CC_Y1] && c->ch[CC_Y1].drv) return true;
  const bool trusted =
      c->have_frame && in->status_ok && !c->ac_loss && !c->f_sense_ref && in->v_ac >= CC_V_AC_NO_AC;
  if (!trusted) return false;
  for (int i = 0; i < CC_NCH; i++) {
    const cc_chan_t *h = &c->ch[i];
    if (!c->cfg.configured[i] || !h->raw_valid || in_blank(c, i)) continue;
    if (i == CC_Y1 && cc_ts_powered(h->raw)) return true;
    if (h->raw == CC_TS_AMBIGUOUS) return true;
  }
  return false;
}

/* heat_on_master vetoes (§2.3.2). closed: the master is closed for it now. */
static bool hom_veto(const cc_core_t *c, bool closed) {
  if (hom_stop_veto(c)) return true;
  if (!c->qualified) return true;
  if (closed && !cc_ts_powered(c->ch[CC_W1].raw) && !in_blank(c, CC_W1)) return true;
  if (c->cfg.configured[CC_Y1] && c->ch[CC_Y1].out != CC_OUT_OFF) return true;
  for (int i = 0; i < CC_NCH; i++)
    if (c->cfg.configured[i] && c->ch[i].raw == CC_TS_AMBIGUOUS) return true;
  if (installer_fault_other(c)) return true;
  return false;
}

/* Finding 6: the full heat_on_master veto list while a heat_on_master close
 * runs, with the evidence each phase has. Admitting (master open): qualified
 * sense and out[Y1] = off. Probing/proving: the raw window of Y1 must read
 * OFF on both polarities (OPEN is a veto: Y1 must read off, not open); a
 * terminal still in its blanking interval has no evidence yet and is
 * judged at its first window. Any terminal ambiguous is a veto. */
static bool hom_phase_veto(const cc_core_t *c, const cc_in_t *in) {
  if (hom_stop_veto(c) || installer_fault_other(c) || !heat_wanted(c, in)) return true;
  /* Round 9 #2 (§11c HU3/HU9): a heat_on_master close is a new call until
   * its REQ_M edge, so cell_admit is re-validated through admission, probing
   * and at the edge itself (edge_ok uses this). Once REQ_M has risen
   * (PROVING) the call is energised: only cell_keep (hom_stop_veto) acts. */
  if (c->master != CC_M_PROVING && !c->cell_admit) return true;
  const bool raw_phase = c->master == CC_M_PROBING || c->master == CC_M_PROVING;
  if (!raw_phase && !c->qualified) return true;
  if (c->cfg.configured[CC_Y1]) {
    const cc_chan_t *y = &c->ch[CC_Y1];
    if (raw_phase) {
      if (!in_blank(c, CC_Y1) && !(y->raw_valid && y->raw == CC_TS_OFF)) return true;
    } else if (y->out != CC_OUT_OFF) {
      return true;
    }
  }
  for (int i = 0; i < CC_NCH; i++)
    if (c->cfg.configured[i] && !in_blank(c, i) && c->ch[i].raw == CC_TS_AMBIGUOUS) return true;
  return false;
}

static bool type_permitted_for_k(const cc_core_t *c, cc_close_type_t t) {
  if (k_empty(c)) return t != CC_CT_HEAT_ON_MASTER;
  if (c->gate.k[CC_Y1].in_k) return false;
  if (c->gate.k[CC_W1].in_k) return t == CC_CT_HEAT_ON_MASTER;
  return true; /* K = {G}: every close type (lead) */
}

static bool any_type_permitted(const cc_core_t *c) {
  for (int t = 0; t < CC_CT__COUNT; t++)
    if (type_permitted_for_k(c, (cc_close_type_t)t)) return true;
  return false;
}

static void persist_e11(cc_core_t *c, cc_cause_t cause) {
  c->gate.stuck_unknown = 1;
  c->gate.su_cause = (uint8_t)cause;
  gate_dirty(c);
  logev(c, CC_LOG_FAULT, 11, cause);
}

static void proof_nonpass(cc_core_t *c, cc_cause_t cause) {
  m_write(c, false);
  c->inconcl_run = 0; /* Q-FW-48: a conclusive outcome ends the inconclusive run */
  c->gate.proof_hold = 1;
  c->gate.ph_cause = (uint8_t)cause;
  if (c->gate.ph_auto_lift_op >= 0 && cc_core_op_time(c) - c->gate.ph_auto_lift_op < CC_OP_DAY_MS)
    c->gate.ph_installer_only = 1;
  c->last_proof_failed_epoch = true;
  gate_dirty(c);
  /* Outcome commit: proof_hold written and read back, then proof_resv erased. */
  if (gate_flush(c)) {
    if (core_rec_erase(c, CC_KEY_PROOF_RESV) != CC_PR_OK) c->e8_nvs = true;
  }
  /* §3.7: Y1 conservative min-off from the abort time. */
  c->ch[CC_Y1].origin = c->now;
  c->ch[CC_Y1].mo_cause = CC_MO_FAULT;
  c->master = CC_M_OPEN;
  c->open_reason = CC_MOPEN_FAULT;
  c->open_cause = cause;
  c->cl = CC_CL_IDLE;
}

static void proof_end_other(cc_core_t *c) {
  /* p2/p4/p5 raise persisted faults that block the master; not a non-passing proof. */
  m_write(c, false);
  if (gate_flush(c)) {
    if (core_rec_erase(c, CC_KEY_PROOF_RESV) != CC_PR_OK) c->e8_nvs = true;
  }
  c->master = CC_M_OPEN;
  c->open_reason = CC_MOPEN_FAULT;
  c->cl = CC_CL_IDLE;
}

/* Q-FW-48 (lead ruling): a proof that sees V_AC below NO_AC after its
 * blanking is inconclusive, not failed. REQ_M low (outputs safe); the
 * attempt is not counted: proof_resv is erased and read back, no
 * proof_hold, the epoch's one failed proof is not used. If the erase fails
 * the record stays and is read as an interrupted proof later (E8, the
 * conservative reading). The same close retries once V_bus has been above
 * V_LL for 10 s; three consecutive inconclusive proofs raise the low-line
 * advisory (not an output fault). Y1 min-off runs from now, as after any
 * proof abort (§3.7 conservative). */
static void proof_inconclusive(cc_core_t *c) {
  m_write(c, false);
  if (core_rec_erase(c, CC_KEY_PROOF_RESV) == CC_PR_OK) {
    if (c->proof_attempt > 0) c->proof_attempt--;
  } else {
    c->e8_nvs = true;
    logev(c, CC_LOG_FAULT, 8, -1);
  }
  c->ch[CC_Y1].origin = c->now;
  c->ch[CC_Y1].mo_cause = CC_MO_FAULT;
  c->master = CC_M_OPEN;
  c->open_reason = CC_MOPEN_AC_LOSS;
  c->cl = CC_CL_IDLE;
  c->ll_wait = true;
  c->ll_retry_pending = true;
  c->inconcl_run++;
  logev(c, CC_LOG_PROOF_ROW, 120, (int32_t)c->inconcl_run);
  if (c->inconcl_run >= CC_INCONCL_ADVISORY_N && !c->adv_low_line) {
    c->adv_low_line = true;
    logev(c, CC_LOG_INFO, 120, (int32_t)c->inconcl_run);
  }
}

static void probe_step(cc_core_t *c, const cc_in_t *in, bool new_window);
static void proof_step(cc_core_t *c, const cc_in_t *in, bool new_window);
static void probe_fail(cc_core_t *c);

static bool close_type_prereq(const cc_core_t *c, const cc_in_t *in) {
  switch (c->ctype) {
    case CC_CT_BOOT: return c->arm_proven && c->now - c->boot_ms >= CC_BOOT_HOLD_MS;
    case CC_CT_AC_RETURN:
      return c->power == CC_POWER_OK && in->v_ac >= CC_V_AC_LOW_EXIT && c->acf_clear_since != CC_NEVER &&
             c->now - c->acf_clear_since >= CC_AC_CLEAR_MIN_MS;
    case CC_CT_RECHECK: return c->pending_recheck;
    case CC_CT_INSTALLER_CLEAR: return c->pending_installer;
    case CC_CT_TRUST_RETURN: return c->trust_wait && c->qual_since != CC_NEVER && c->now - c->qual_since >= CC_TRUST_RETURN_MS;
    case CC_CT_RELEASED: return c->pending_released;
    case CC_CT_HEAT_ON_MASTER: return true;
    default: return false;
  }
}

/* Round 3 F2: the close gates that must all still hold at the master edge
 * (§2.3.2 steps 1-5): the fresh status byte (ARM = 1, AC_FAIL = 0, no
 * LOCKOUT_BOTH, no HOLD_TRIP), this step's status read and V_AC above NO_AC,
 * no AC loss, the step-2 fault gate (E5/E6, row 3, proof_hold, E7
 * master_open, close type permitted for K), BOOT_HOLD elapsed and the close
 * type's own prerequisite (ac_return: V_AC >= 19.2 VAC with power ok). */
static bool close_gates_ok(const cc_core_t *c, const cc_in_t *in, const cc_status_t *st) {
  if (!st->arm || st->ac_fail || !st->pfb_ok || st->lockout_both || st->hold_trip) return false;
  if (!in->status_ok || in->st.lockout_both || in->st.hold_trip) return false;
  if (c->ac_loss || in->v_ac < CC_V_AC_NO_AC) return false;
  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN) return false;
  if (e5e6(c) || row3(c) || c->gate.proof_hold || c->gate.master_open) return false;
  if (!type_permitted_for_k(c, c->ctype)) return false;
  if (c->now - c->boot_ms < CC_BOOT_HOLD_MS) return false;
  if (c->ll_wait) return false; /* Q-FW-48 */
  if (!c->readback_ok) return false;
  return close_type_prereq(c, in);
}

static cc_adm_cause_t adm_cause(cc_close_type_t t) {
  switch (t) {
    case CC_CT_BOOT: return CC_ADM_BOOT;
    case CC_CT_AC_RETURN: return CC_ADM_AC_RETURN;
    case CC_CT_RELEASED: return CC_ADM_RELEASE;
    default: return CC_ADM_CHECK;
  }
}

/* Remaining Y1 min-off for the step 3 gate, or 0 when it does not apply. */
static cc_ms_t admission_remaining(const cc_core_t *c) {
  if (!c->cfg.configured[CC_Y1]) return 0;
  if (cc_core_probe_gates_close(c) && k_empty(c) && !c->last_proof_failed_epoch) return 0;
  const cc_ms_t end = c->ch[CC_Y1].origin + min_off(c, CC_Y1);
  return end > c->now ? end - c->now : 0;
}

/* proof_hold automatic lift: 10 min qualified, then two probes 1 min apart. */
static bool proof_hold_lift_ready(const cc_core_t *c) {
  if (!c->gate.proof_hold || c->gate.ph_installer_only) return false;
  if (c->gate.ph_auto_lift_op >= 0 && cc_core_op_time(c) - c->gate.ph_auto_lift_op < CC_OP_DAY_MS) return false;
  return c->qual_since != CC_NEVER && c->now - c->qual_since >= CC_PROOF_HOLD_QUAL_MS;
}

static void master_step(cc_core_t *c, const cc_in_t *in, bool new_window) {
  const bool power_lost = c->power == CC_POWER_LOST;
  /* round 2 F2: a late kick latched the software all-off; the WDO follows.
   * The master is open and no close runs (a proof in flight keeps its
   * proof_resv: the next boot finds it as interrupted). */
  if (c->wd_off) {
    m_write(c, false);
    c->master = CC_M_OPEN;
    c->open_reason = CC_MOPEN_FAULT;
    c->hom_closed = false;
    c->cl = CC_CL_IDLE;
    c->chk = CC_CHK_IDLE;
    return;
  }
  /* finding 7: the lift probe count needs continuous qualification */
  if (!c->qualified && !c->ph_probing) c->ph_probe_passes = 0;

  /* row 1 */
  if (!c->arm_proven || (in->status_ok && !in->st.arm && (m_high(c) || c->master == CC_M_CHECK))) {
    if (c->master != CC_M_OPEN || c->open_reason != CC_MOPEN_ARM) {
      if (c->master == CC_M_PROVING) {
        /* ARM lost mid-proof: proof_resv stays; the next boot or AC return finds it. */
        c->cl = CC_CL_IDLE;
      }
      open_master(c, CC_MOPEN_ARM, CC_CAUSE_NONE);
      c->chk = CC_CHK_IDLE;
      /* finding 8: ARM lost with the device up (HOLD_TRIP, or ARM cleared
       * without a reset) re-admits as `ac_return` (§2.4: AC_FAIL clear >= 1 s,
       * V_AC >= 19.2 VAC, non-actuating ARM_SET, then probe and proof),
       * whatever the master was doing and whenever AC returned. */
      if (c->arm_proven) c->ctype = CC_CT_AC_RETURN;
    }
    if (!c->arm_proven) return;
  }
  /* row 2 */
  if (c->power == CC_POWER_SHUTDOWN) {
    if (c->master != CC_M_OPEN) open_master(c, CC_MOPEN_AC_LOSS, CC_CAUSE_NONE);
    return;
  }
  /* check in progress (row 7) */
  if (c->master == CC_M_CHECK) {
    check_step(c, new_window, in);
    return;
  }
  /* row 3. Round 5 #1: in `lost` a closed master rides through an E8-only
   * row 3 (an NVS bookkeeping fault says nothing about an output: §3.4
   * precedence 2, ruling 7639946918); it is taken at the return or by the
   * ordered shutdown (row 2). The output row-3 causes (Y1 in K, stuck
   * unknown, unexpected live) still act at once, and the unsafe-output and
   * hardware-trip vetoes run below (row 4 HOM; row 1 for ARM). */
  const bool row3_e8_only = c->e8_nvs && !c->gate.k[CC_Y1].in_k && !c->gate.stuck_unknown && !c->gate.unexpected_live;
  const bool row3_deferred = power_lost && row3_e8_only && (c->master == CC_M_CLOSED || c->master == CC_M_CLOSED_HOM);
  if (row3(c) && !row3_deferred) {
    if (c->master != CC_M_OPEN || c->cl != CC_CL_IDLE) {
      if (c->master == CC_M_PROVING) c->cl = CC_CL_IDLE;
      open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
    }
    /* F_UNEXPECTED_LIVE single_first release (§2.3.2). */
    if (c->gate.unexpected_live == 1 && !c->gate.k[CC_Y1].in_k && !c->gate.stuck_unknown && !c->e8_nvs) {
      const unsigned t = c->gate.ul_term;
      if (new_window && t < CC_NCH && c->qualified && !c->ac_loss && c->ch[t].raw == CC_TS_OFF &&
          c->ch[t].raw_valid) {
        c->gate.unexpected_live = 0;
        gate_dirty(c);
        logev(c, CC_LOG_RELEASED, (int32_t)t, 0);
        c->pending_released = true;
        c->ctype = CC_CT_RELEASED;
      }
    }
    return;
  }
  /* row 4 */
  if (row4(c)) {
    if (c->master == CC_M_CLOSED_HOM) {
      const bool hw = heat_wanted(c, in);
      /* Round 4 Q2: in `lost` only an unsafe-output veto acts (§3.4
       * precedence 2: W1 rides through); the rest are taken at the return. */
      /* round 5 #2: the Q-FW-45 hold is no evidence either (NO_AC on Y1/W1) */
      const bool veto = (power_lost || c->ac_hold) ? hom_unsafe_veto(c, in) : hom_veto(c, true);
      /* review round 4 #3: a demand change in `lost` waits for the return
       * because the W1 call is frozen there (call_update is skipped), so
       * !calling(W1) cannot become true; a call that had already ended
       * before the loss still opens (heat via the master must not go on). */
      if (veto || !hw) {
        /* A veto opens at once (min-run ignored); "not wanted" waits for W1 ENDING to finish. */
        if (veto || !calling(&c->ch[CC_W1])) open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
      }
      return;
    }
    /* Veto re-check while a heat_on_master close runs (admitting, probing,
     * proving), with the full §2.3.2 veto list and this step's demand
     * (finding 6). Before the edge, a veto ends the close without a pulse.
     * During the proof it is a non-passing proof (REQ_M low, proof_hold):
     * the proof is incomplete (Q-FW-26). */
    if (c->cl != CC_CL_IDLE && c->ctype == CC_CT_HEAT_ON_MASTER && !c->ph_probing && hom_phase_veto(c, in)) {
      logev(c, CC_LOG_HOM_VETO, (int32_t)c->master, 0);
      if (c->master == CC_M_PROVING) {
        proof_nonpass(c, CC_CAUSE_INCOMPLETE);
      } else {
        c->master = CC_M_OPEN;
        c->open_reason = CC_MOPEN_FAULT;
        c->cl = CC_CL_IDLE;
      }
      return;
    }
    if (c->master == CC_M_CLOSED || (c->cl == CC_CL_IDLE && c->master != CC_M_OPEN)) {
      open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
    }
    if (c->master == CC_M_OPEN && c->cl == CC_CL_IDLE) {
      /* §11c HU3/HU9: a heat_on_master close is a new call; it starts only
       * with cell_admit, which is re-checked up to the REQ_M edge
       * (hom_phase_veto, round 9 #2); after the edge only cell_keep acts */
      if (heat_wanted(c, in) && c->cell_admit && !hom_veto(c, false) && !power_lost) {
        const cc_ms_t wend = c->ch[CC_W1].origin + min_off(c, CC_W1);
        if (c->now >= wend) c->ctype = CC_CT_HEAT_ON_MASTER;
        else return;
      } else {
        return;
      }
    }
  }
  /* row 5 in `lost` (round 5 #1): the direct path rides through everything
   * but a hardware-priority trip, which acts at once (as row 4 does for HOM). */
  if (c->master == CC_M_CLOSED && power_lost &&
      (c->f_lockout_both || (in->status_ok && (in->st.lockout_both || in->st.hold_trip)))) {
    open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
    return;
  }
  /* row 5 */
  if (c->master == CC_M_CLOSED && !power_lost) {
    const bool unq = c->unqual_since != CC_NEVER && c->now - c->unqual_since >= CC_T_AMB_MS;
    if (unq || c->f_sense_ref || e5e6(c)) {
      const bool hw = e5e6(c);
      open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
      if (!hw) {
        /* 3 row-5 opens in 1 h -> F_SENSE_HW (E5) */
        unsigned n = 0;
        for (unsigned i = 0; i < CC_ROW5_MAX - 1; i++) c->row5_times[i] = c->row5_times[i + 1];
        c->row5_times[CC_ROW5_MAX - 1] = c->now;
        for (unsigned i = 0; i < CC_ROW5_MAX; i++)
          if (c->row5_times[i] != 0 && c->now - c->row5_times[i] <= CC_ROW5_WINDOW_MS) n++;
        c->row5_count = n;
        if (n >= CC_ROW5_MAX) {
          c->e5_sense_hw = true;
          logev(c, CC_LOG_FAULT, 50, -1);
        } else {
          c->trust_wait = true;
          c->ctype = CC_CT_TRUST_RETURN;
        }
      }
      return;
    }
    /* P3: master closed and TS_RHSW off/open/probe -> E7 stuck_open (immediate) */
    if (c->qualified == false && c->sq == CC_SQ_MASTER_MISMATCH && c->rh_valid &&
        (c->rh_ts == CC_TS_OFF || c->rh_ts == CC_TS_OPEN || c->rh_ts == CC_TS_HALF_POS ||
         c->rh_ts == CC_TS_HALF_NEG)) {
      c->gate.master_open = (uint8_t)(cls_of_ts(c->rh_ts) + 1);
      gate_dirty(c);
      logev(c, CC_LOG_FAULT, 7, -1);
      open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
      return;
    }
  }
  /* row 6 */
  if (c->gate.master_open) {
    if (c->master != CC_M_OPEN) open_master(c, CC_MOPEN_FAULT, CC_CAUSE_NONE);
    return;
  }
  /* row 8: hold */
  if (c->master == CC_M_CLOSED || c->master == CC_M_CLOSED_HOM) return;

  /* row 9: close procedure; suspended in `lost` */
  if (power_lost) return;
  /* Round 3 F2: the step-2 fault gate holds through the probe and the proof,
   * not only before them. An E5/E6 fault (LOCKOUT_BOTH included, read this
   * step) ends a probe without an edge and a proof at once (REQ_M low,
   * persisted fault, proof_resv erased after the gate is durable). */
  if (c->master == CC_M_PROVING || c->master == CC_M_PROBING) {
    const bool lock = in->status_ok && in->st.lockout_both;
    if (e5e6(c) || lock) {
      logev(c, CC_LOG_PROBE_RAW, 320, c->master);
      if (c->master == CC_M_PROVING) proof_end_other(c);
      else probe_fail(c); /* the reservation is withdrawn by cc_core_step */
      return;
    }
  }
  if (c->master == CC_M_PROVING) {
    proof_step(c, in, new_window);
    return;
  }
  if (c->master == CC_M_PROBING) {
    probe_step(c, in, new_window);
    return;
  }
  /* step 2: fault gate (evaluated before the non-actuating ARM_SET of step 1,
   * so ARM is never set for a close that cannot proceed) */
  if (e5e6(c)) {
    c->master = CC_M_OPEN;
    c->open_reason = CC_MOPEN_FAULT;
    return;
  }
  if (!type_permitted_for_k(c, c->ctype)) {
    c->master = CC_M_OPEN;
    c->open_reason = CC_MOPEN_FAULT;
    return;
  }
  if (c->gate.proof_hold) {
    c->master = CC_M_OPEN;
    c->open_reason = CC_MOPEN_FAULT;
    c->open_cause = CC_CAUSE_NONE;
    if (proof_hold_lift_ready(c) && (c->ph_last_probe == CC_NEVER || c->now - c->ph_last_probe >= CC_PROOF_HOLD_PROBE_GAP_MS)) {
      c->ph_probing = true;
      c->master = CC_M_PROBING;
      c->cl = CC_CL_PROBE;
      c->cl_t0 = c->now;
      c->amb_t0 = c->x_t0 = CC_NEVER;
    }
    return;
  }
  /* Round 2 F10 (§3.7: "nothing is driven before BOOT_HOLD"): a floor for
   * every close type, whatever selected it (a configuration stop, an ARM
   * loss, heat_on_master). */
  if (c->now - c->boot_ms < CC_BOOT_HOLD_MS) {
    c->master = CC_M_OPEN;
    return;
  }
  /* Q-FW-48: after an inconclusive proof no close starts until the line has
   * been above V_LL for 10 s */
  if (c->ll_wait) {
    c->master = CC_M_OPEN;
    return;
  }
  if (!close_type_prereq(c, in)) {
    c->master = CC_M_OPEN;
    return;
  }
  /* step 1: ARM proven this boot and set by a non-actuating ARM_SET. The
   * pulse is non-actuating only if every REQ pin (REQ_M included) is
   * actually low: gate on the pin read-back, not on the command (finding 3). */
  if (in->status_ok && !in->st.arm) {
    for (int i = 0; i < CC_NCH; i++)
      if (c->ch[i].drv) return;
    if (c->m_cmd) return;
    /* round 2 F3: without a pin read-back the pulse cannot be shown
     * non-actuating; never pulse */
    if (!c->hal->read_pin) return;
    {
      bool any_high = c->hal->read_pin(c->hal->ctx, CC_PIN_REQ_M);
      for (int i = 0; i < CC_NCH; i++) any_high = any_high || c->hal->read_pin(c->hal->ctx, REQ_PIN[i]);
      if (any_high) {
        c->readback_ok = false; /* a REQ pin high against a low command */
        return;
      }
    }
    if (c->power != CC_POWER_OK || in->v_ac < CC_V_AC_LOW_EXIT) return;
    if (!c->arm_set_pending || c->now - c->arm_set_at >= 1000) {
      c->hal->pulse(c->hal->ctx, CC_PIN_ARM_SET);
      c->arm_set_pending = true;
      c->arm_set_at = c->now;
    }
    return;
  }
  c->arm_set_pending = false;
  /* step 3: Y1 min-off gate */
  const cc_ms_t rem = admission_remaining(c);
  if (rem > 0) {
    c->master = CC_M_ADMITTING;
    c->cl = CC_CL_ADMIT;
    return;
  }
  /* step 4: pre-close probe; every REQ low, AC_FAIL = 0 */
  for (int i = 0; i < CC_NCH; i++)
    if (c->ch[i].drv) req_low(c, (cc_ch_t)i);
  if (c->ac_loss) return;
  c->master = CC_M_PROBING;
  c->cl = CC_CL_PROBE;
  c->cl_t0 = c->now;
  c->amb_t0 = c->x_t0 = CC_NEVER;
  c->ph_probing = false;
  c->g_excluded = false; /* a t1 exclusion holds for one close only */
}

static bool retry_timeout(cc_core_t *c, cc_ms_t *t0, cc_ms_t limit) {
  if (*t0 == CC_NEVER) *t0 = c->now;
  return c->now - *t0 >= limit;
}

static void probe_fail(cc_core_t *c) {
  c->master = CC_M_OPEN;
  c->open_reason = CC_MOPEN_FAULT;
  c->cl = CC_CL_IDLE;
  c->ph_probing = false;
  c->ph_probe_passes = 0;
}

static void probe_step(cc_core_t *c, const cc_in_t *in, bool new_window) {
  if (!new_window || c->frame.t_start < c->cl_t0 || in_blank(c, CC_T_RHSW)) return;
  /* Round 3 F2: a window taken with V_AC below NO_AC (AC_FAIL not yet set)
   * is no evidence for the probe: no row is taken from it. */
  if (!in->status_ok || in->v_ac < CC_V_AC_NO_AC) return;
  for (int i = 0; i < CC_NCH; i++)
    if (in_blank(c, i)) return;
  const cc_mask_t m = cur_mask(c);
  bool any_full = false;
  for (int i = 0; i < CC_NCH; i++)
    if (c->ch[i].raw == CC_TS_FULL) any_full = true;
  const cc_s1_t r1 = cc_probe_stage1(c->rho[0], c->rho[1], m, any_full);
  logev(c, CC_LOG_PROBE_RAW, (int32_t)c->rho[0] | ((int32_t)c->rho[1] << 8), r1);
  bool clean = false;
  switch (r1) {
    case CC_S1_R1:
      if (c->f_sense_ref ? retry_timeout(c, &c->amb_t0, CC_T_AMB_MS) : retry_timeout(c, &c->x_t0, CC_PROBE_X_TO_E5_MS)) {
        c->e5_sense_hw = true;
        logev(c, CC_LOG_FAULT, 50, -1);
        probe_fail(c);
      }
      return;
    case CC_S1_R2:
      persist_e11(c, CC_CAUSE_NONE);
      probe_fail(c);
      return;
    case CC_S1_R3:
      if (retry_timeout(c, &c->amb_t0, CC_T_AMB_MS)) {
        persist_e11(c, CC_CAUSE_AMBIGUOUS);
        probe_fail(c);
      }
      return;
    case CC_S1_R4:
      for (int i = 0; i < CC_NCH; i++)
        if (c->gate.k[i].in_k) c->gate.k[i].cause = CC_CAUSE_MASK_CHANGED;
      /* finding 7 (lead ruling): a changed mask needs the installer; it
       * never auto-lifts, even if the old mask reappears later */
      c->gate.proof_hold = 1;
      c->gate.ph_cause = CC_CAUSE_MASK_CHANGED;
      c->gate.ph_installer_only = 1;
      gate_dirty(c);
      /* Round 3 F3: make the outcome durable before anything is erased.
       * (1) Under a reservation, rewrite it flagged mask_changed: boot reads
       * that as installer-only. (2) Flush the gate (installer latch). If the
       * gate did not land the reservation is not withdrawn: it stays in NVS
       * (resv_orphan) until a later gate flush lands, and the attempt stays
       * counted. RAM keeps installer_only for this session either way. */
      if (c->resv_held) {
        cc_resv_rec_t rv = c->resv_rec;
        rv.flags |= CC_RESV_F_MASK_CHANGED;
        if (core_rec_write(c, CC_KEY_PROOF_RESV, CC_RESV_SCHEMA, &rv, sizeof(rv)) == CC_PR_OK) c->resv_rec = rv;
        else {
          c->e8_nvs = true;
          logev(c, CC_LOG_FAULT, 8, -1);
        }
      }
      if (!gate_flush(c) && c->resv_held) {
        c->resv_held = false; /* not withdrawn: kept as durable evidence */
        c->resv_orphan = true;
      }
      logev(c, CC_LOG_FAULT, 12, -1);
      probe_fail(c);
      return;
    case CC_S1_R5:
      for (int i = 0; i < CC_NCH; i++)
        if (c->ch[i].raw == CC_TS_FULL) k_add(c, (cc_ch_t)i, CC_CK_UNRESOLVED, CC_CLS_FULL, CC_CAUSE_BACKFEED);
      probe_fail(c);
      return;
    case CC_S1_R6:
    case CC_S1_R7: {
      const cc_cls_t cls = r1 == CC_S1_R6 ? CC_CLS_FULL : (c->rho[0] == CC_RHO_W ? CC_CLS_HALF_POS : CC_CLS_HALF_NEG);
      c->gate.master_short = (uint8_t)(cls + 1);
      gate_dirty(c);
      logev(c, CC_LOG_FAULT, 71, cls);
      break;
    }
    case CC_S1_R8:
    case CC_S1_R11:
      if (retry_timeout(c, &c->amb_t0, CC_T_AMB_MS)) {
        persist_e11(c, CC_CAUSE_UNEXPLAINED);
        probe_fail(c);
      }
      return;
    case CC_S1_R9:
      clean = true;
      break;
    case CC_S1_R10:
      /* round 2 F7: the lift probe has no close type yet; r10 counts when
       * the mask permits some close path (K = {W1} -> heat_on_master,
       * K = {G} -> every type, K with Y1 -> none) */
      if (c->ph_probing ? !any_type_permitted(c) : !type_permitted_for_k(c, c->ctype)) {
        probe_fail(c);
        return;
      }
      break;
  }
  /* stage 2 */
  cc_s2_in_t s2;
  memset(&s2, 0, sizeof(s2));
  for (int i = 0; i < CC_NCH; i++) {
    s2.configured[i] = c->cfg.configured[i];
    s2.in_k[i] = c->gate.k[i].in_k != 0;
    s2.ts[i] = c->ch[i].raw_valid || c->ch[i].raw == CC_TS_AMBIGUOUS ? c->ch[i].raw : CC_TS_AMBIGUOUS;
  }
  s2.qm_closed_this_boot = c->qm_closed_this_boot;
  s2.stage1_clean = clean;
  s2.excluded[CC_G] = c->g_excluded;
  c->probe_clean = clean;
  for (int i = 0; i < CC_NCH; i++) c->probe_ts[i] = s2.ts[i];
  cc_s2_out_t o;
  cc_probe_stage2(&s2, &o);
  logev(c, CC_LOG_PROBE_RAW, 200 + o.row, o.terms);
  switch (o.row) {
    case CC_S2_T1:
      if (retry_timeout(c, &c->amb_t0, CC_T_AMB_MS)) {
        if (o.terms == (1u << CC_G)) {
          /* t1, G only: F_SENSE_AMBIG_G alarm; G excluded from this close and
           * not requested (FAULTED). The close goes on with the other
           * terminals: stage 2 is evaluated again without G. */
          c->ch[CC_G].f_sense_ambig = true;
          c->ch[CC_G].faulted = true;
          c->g_excluded = true;
          c->g_excl_fault = true; /* cleared at a T_RECHECK (Q-FW-27) */
          logev(c, CC_LOG_FAULT, 60, CC_G);
          s2.excluded[CC_G] = true;
          cc_probe_stage2(&s2, &o);
          logev(c, CC_LOG_PROBE_RAW, 200 + o.row, o.terms);
          if (o.row == CC_S2_T1) {
            c->amb_t0 = CC_NEVER; /* another terminal ambiguous: its own T_AMB */
            return;
          }
          break;
        }
        for (int i = 0; i < CC_NCH; i++) {
          if (!(o.terms & (1u << i))) continue;
          c->ch[i].f_sense_ambig = true;
          if (i == CC_G) c->ch[i].faulted = true; /* alarm; G not requested */
          else k_add(c, (cc_ch_t)i, CC_CK_UNRESOLVED, CC_CLS_FULL, CC_CAUSE_AMBIGUOUS);
        }
        probe_fail(c);
      }
      return;
    default:
      break;
  }
  switch (o.row) {
    case CC_S2_T1:
      return; /* unreachable: handled above */
    case CC_S2_T2:
      c->e5_sense_hw = true;
      logev(c, CC_LOG_FAULT, 50, o.terms);
      probe_fail(c);
      return;
    case CC_S2_T3:
    case CC_S2_T4:
      c->gate.unexpected_live = o.row == CC_S2_T3 ? 2 : 1;
      for (int i = 0; i < CC_NCH; i++)
        if (o.terms & (1u << i)) c->gate.ul_term = (uint8_t)i;
      gate_dirty(c);
      logev(c, CC_LOG_FAULT, 10, o.terms);
      probe_fail(c);
      return;
    case CC_S2_T6:
      for (int i = 0; i < CC_NCH; i++) {
        if (!(o.terms & (1u << i))) continue;
        if (i == CC_G) c->ch[i].faulted = true;
        else k_add(c, (cc_ch_t)i, CC_CK_UNRESOLVED, CC_CLS_FULL, CC_CAUSE_MASKED);
      }
      probe_fail(c);
      return;
    case CC_S2_NONE:
      /* Default: anything not listed is no close; retried, then E11 unexplained (Q-FW-18). */
      if (retry_timeout(c, &c->amb_t0, CC_T_AMB_MS)) {
        persist_e11(c, CC_CAUSE_UNEXPLAINED);
        probe_fail(c);
      }
      return;
    case CC_S2_T5:
    case CC_S2_T7:
    default:
      break;
  }
  for (int i = 0; i < CC_NCH; i++) {
    c->ext_found[i] = o.row == CC_S2_T5 && o.external == i;
    if (o.open_ok & (1u << i)) {
      c->ch[i].f_open = true; /* t6b: F_OPEN_x, FAULTED, counts as safe for this close */
      c->ch[i].faulted = true;
    }
  }
  if (o.row == CC_S2_T5 && o.external >= 0) {
    c->ch[o.external].external = true;
    c->ch[o.external].ext_off_count = 0;
  }
  if (c->ph_probing) {
    /* proof_hold lift probe: no proof. Finding 7 (lead ruling): only an
     * eligible probe counts toward the lift: stage 1 r9, or r10 permitted
     * for the mask, AND stage 2 t7. Any other outcome (t5 outside feed,
     * a failed row), or a break in qualification since the first
     * counted probe, restarts the count. */
    c->ph_last_probe = c->now;
    c->ph_probing = false;
    c->master = CC_M_OPEN;
    c->cl = CC_CL_IDLE;
    const bool eligible = (r1 == CC_S1_R9 || r1 == CC_S1_R10) && o.row == CC_S2_T7 && c->qualified;
    if (!eligible || (c->ph_probe_passes > 0 && c->qual_since != c->ph_qual_since)) c->ph_probe_passes = 0;
    if (eligible) {
      if (c->ph_probe_passes == 0) c->ph_qual_since = c->qual_since;
      c->ph_probe_passes++;
    }
    logev(c, CC_LOG_PROBE_RAW, 400 + (eligible ? 1 : 0), c->ph_probe_passes);
    if (c->ph_probe_passes >= 2) {
      const int64_t prev_lift = c->gate.ph_auto_lift_op;
      c->gate.proof_hold = 0;
      c->gate.ph_auto_lift_op = cc_core_op_time(c);
      c->ph_probe_passes = 0;
      gate_dirty(c);
      if (gate_flush(c)) {
        logev(c, CC_LOG_RELEASED, 100, 0); /* proof_hold auto-lift: a new proof epoch */
      } else {
        /* round 2 F7: the lift is only real once it is durable; the RAM
         * state stays at the persisted (held) state */
        c->gate.proof_hold = 1;
        c->gate.ph_auto_lift_op = prev_lift; /* gate_flush logged E8 */
      }
    }
    return;
  }
  /* step 5, phase 1 (round 2 F3): write the reservation, then wait for a
   * window acquired wholly after the write. The edge is decided on that
   * fresh evidence, not on the verdict from before a (possibly slow) write. */
  if (!c->resv_held) {
    cc_resv_rec_t rv;
    memset(&rv, 0, sizeof(rv));
    rv.epoch = c->epoch;
    rv.attempt = ++c->proof_attempt;
    rv.cause = (uint8_t)c->ctype;
    if (!k_empty(c)) rv.flags |= CC_RESV_F_MASKED; /* round 4 Q1 */
    rv.at = c->now;
    c->resv_rec = rv;
    if (core_rec_write(c, CC_KEY_PROOF_RESV, CC_RESV_SCHEMA, &rv, sizeof(rv)) != CC_PR_OK) {
      c->e8_nvs = true;
      logev(c, CC_LOG_FAULT, 8, -1);
      /* a torn or unverified write may still be found at the next boot:
       * that is an interrupted proof there, which is the safe reading */
      c->proof_attempt--;
      probe_fail(c);
      return;
    }
    c->resv_held = true;
    c->cl_t0 = c->hal->now_ms(c->hal->ctx); /* the next window must start after this */
    c->amb_t0 = c->x_t0 = CC_NEVER;
    logev(c, CC_LOG_PROBE_RAW, 310, (int32_t)rv.attempt);
    return;
  }
  /* step 5, phase 2: this clean probe is post-write. Immediately before the
   * edge: every REQ pin reads low (read-back is required), a fresh status
   * read shows ARM = 1 and AC_FAIL = 0, and no heat_on_master veto holds on
   * the current input (finding 6). Otherwise no edge: the reservation is
   * withdrawn and the close starts again. */
  bool edge_ok = c->hal->read_pin != NULL;
  if (edge_ok) {
    if (c->hal->read_pin(c->hal->ctx, CC_PIN_REQ_M)) edge_ok = false;
    for (int i = 0; i < CC_NCH; i++)
      if (c->hal->read_pin(c->hal->ctx, REQ_PIN[i])) edge_ok = false;
  }
  cc_status_t st;
  memset(&st, 0, sizeof(st));
  if (!c->hal->read_status || !c->hal->read_status(c->hal->ctx, &st)) edge_ok = false;
  /* Round 3 F2: every step-2 gate and every close prerequisite again, on
   * the fresh status and this step's input, not only ARM/AC_FAIL. */
  if (!close_gates_ok(c, in, &st)) edge_ok = false;
  /* Review round 4 #1: step 3 again at the edge. A qualification break
   * after the reservation moves the §3.7 Y1 origin; the rise must honour
   * the admission gate on the current origin (no fan-first bypass). */
  if (admission_remaining(c) > 0) edge_ok = false;
  if (c->ctype == CC_CT_HEAT_ON_MASTER && (hom_phase_veto(c, in) || !heat_wanted(c, in))) edge_ok = false;
  if (!edge_ok) {
    logev(c, CC_LOG_PROBE_RAW, 300, 0);
    resv_withdraw(c, 1);
    c->master = CC_M_OPEN;
    c->cl = CC_CL_IDLE;
    return;
  }
  c->resv_held = false; /* now an attempt: an edge follows */
  c->ll_retry_pending = false; /* round 5 #3: the retry edge */
  c->master = CC_M_PROVING;
  c->cl = CC_CL_PROOF;
  c->proof_window_ok = false;
  c->proof_m_cut = false;
  /* T_BLANK and T_PROOF run from the actual edge (finding 3) */
  c->now = c->hal->now_ms(c->hal->ctx);
  m_write(c, true);
  c->cl_t0 = c->now;
}

static void proof_step(cc_core_t *c, const cc_in_t *in, bool new_window) {
  /* p1: a status-read failure aborts, window or not (finding 3) */
  if (!in->status_ok) {
    proof_nonpass(c, CC_CAUSE_ABORT);
    return;
  }
  /* Round 3 F2: a request pin that no longer reads back as commanded ends
   * the proof (p1 abort), with or without a window */
  if (!c->readback_ok) {
    proof_nonpass(c, CC_CAUSE_ABORT);
    return;
  }
  /* round 2 F3: the pin was cut at T_PROOF by the fast tick (no p6 by then) */
  if (c->proof_m_cut) {
    proof_nonpass(c, CC_CAUSE_INCOMPLETE);
    return;
  }
  /* round 2 F3 (§2.3.2 step 5) and Q-FW-48: NO_AC beyond the proof's own
   * blanking ends the proof as inconclusive (not counted, retried) */
  if (c->now - c->cl_t0 >= t_blank(c) && in->v_ac < CC_V_AC_NO_AC) {
    proof_inconclusive(c);
    return;
  }
  if (new_window && c->frame.t_start >= c->cl_t0 + t_blank(c)) {
    cc_proof_in_t pi;
    memset(&pi, 0, sizeof(pi));
    pi.rh[0] = c->rho[0];
    pi.rh[1] = c->rho[1];
    pi.rh_ts = c->rh_valid ? c->rh_ts : CC_TS_AMBIGUOUS;
    pi.f_sense_ref = c->f_sense_ref;
    pi.ac_fail = c->ac_loss || in->v_ac < CC_V_AC_NO_AC;
    pi.status_ok = in->status_ok;
    for (int i = 0; i < CC_NCH; i++) {
      pi.configured[i] = c->cfg.configured[i];
      pi.in_k[i] = c->gate.k[i].in_k != 0;
      pi.k_cls[i] = (cc_cls_t)c->gate.k[i].cls;
      pi.external[i] = c->ext_found[i];
      pi.excluded[i] = i == CC_G && c->g_excluded;
      pi.ts[i] = c->ch[i].raw_valid || c->ch[i].raw == CC_TS_AMBIGUOUS ? c->ch[i].raw : CC_TS_AMBIGUOUS;
    }
    int term = -1;
    const cc_prow_t row = cc_proof_eval(&pi, &term);
    logev(c, CC_LOG_PROOF_ROW, row, term);
    switch (row) {
      case CC_P6:
        /* round 2 F3: only a window acquired inside T_PROOF counts */
        if (c->frame.t_end <= c->cl_t0 + t_proof(c)) c->proof_window_ok = true;
        break;
      case CC_P1:
      case CC_P1B:
        proof_nonpass(c, CC_CAUSE_ABORT);
        return;
      case CC_P3:
        for (int i = 0; i < CC_NCH; i++)
          if (c->gate.k[i].in_k) c->gate.k[i].cause = CC_CAUSE_MASK_CHANGED;
        c->gate.ph_installer_only = 1; /* finding 7: installer only */
        proof_nonpass(c, CC_CAUSE_MASK_CHANGED);
        return;
      case CC_P5:
        c->gate.master_open = (uint8_t)(cls_of_ts(pi.rh_ts) + 1);
        gate_dirty(c);
        proof_end_other(c);
        return;
      case CC_P2:
        k_add(c, (cc_ch_t)term, CC_CK_STUCK_ON, cls_of_ts(pi.ts[term]), CC_CAUSE_NONE);
        if (c->probe_clean && c->probe_ts[term] == CC_TS_OFF) c->gate.probe_miss = 1; /* probe miss */
        proof_end_other(c);
        return;
      case CC_P4:
        c->e5_sense_hw = true;
        proof_end_other(c);
        return;
      case CC_P7:
      default:
        proof_nonpass(c, CC_CAUSE_UNEXPLAINED);
        return;
    }
  }
  if (c->now - c->cl_t0 >= t_proof(c)) {
    if (!c->proof_window_ok) {
      proof_nonpass(c, CC_CAUSE_INCOMPLETE);
      return;
    }
    /* pass: erase proof_resv and read back before §3.5 admits any call */
    if (core_rec_erase(c, CC_KEY_PROOF_RESV) != CC_PR_OK) {
      c->e8_nvs = true;
      m_write(c, false);
      probe_fail(c);
      return;
    }
    c->master = c->ctype == CC_CT_HEAT_ON_MASTER ? CC_M_CLOSED_HOM : CC_M_CLOSED;
    c->hom_closed = c->master == CC_M_CLOSED_HOM;
    c->qm_closed_this_boot = true;
    c->inconcl_run = 0; /* Q-FW-48: a conclusive proof ends the run and the advisory */
    c->adv_low_line = false;
    c->cl = CC_CL_IDLE;
    c->pending_recheck = c->pending_installer = c->pending_released = false;
    c->trust_wait = false;
    c->ctype = CC_CT__COUNT; /* the next close needs a new close type */
    c->full_tick_req = true;
  }
}

/* ------------------------------------------------------------------ */
/* §3.5 prerequisites and calls                                        */
/* ------------------------------------------------------------------ */

static bool all_scope_fault(const cc_core_t *c) { return row3(c) || c->gate.proof_hold || c->gate.master_open; }

static cc_reason_t prereq(cc_core_t *c, cc_ch_t ch, cc_ms_t *rem, const cc_in_t *in) {
  cc_chan_t *h = &c->ch[ch];
  *rem = 0;
  const bool pw_ok = c->power == CC_POWER_OK || c->power == CC_POWER_DC_INJECTED || c->power == CC_POWER_LOW;
  if (c->user.control != CC_CONTROL_NORMAL || c->cfg_reclose_pending || !pw_ok || !c->selftest_passed ||
      !c->cell_admit) /* §11c HU1/HU3/HU9: a new call needs READY and no degraded session */
    return CC_R_NOT_READY;
  if (!c->cfg.configured[ch] || h->faulted || all_scope_fault(c) || c->gate.k[ch].in_k || c->rs_fail) return CC_R_FAULT;
  if (c->power == CC_POWER_LOW) return CC_R_NO_AC;
  if (c->now - c->boot_ms < CC_BOOT_HOLD_MS) {
    *rem = CC_BOOT_HOLD_MS - (c->now - c->boot_ms);
    return CC_R_BOOT;
  }
  if (c->master == CC_M_ADMITTING) {
    *rem = admission_remaining(c);
    h->adm_cause = adm_cause(c->ctype);
    return CC_R_ADMISSION;
  }
  if (ch != CC_G) {
    const cc_ms_t end = h->origin + min_off(c, ch);
    if (c->now < end) {
      *rem = end - c->now;
      return CC_R_MIN_OFF;
    }
    /* §2.4 / §3.7: Y1 needs GAP released by CLR_GAP (finding 5). An event
     * full tick before the fast tick's CLR_GAP, or an unreadable status,
     * keeps Y1 waiting on its power_dip min-off. */
    if (ch == CC_Y1 && (!in->status_ok || in->st.gap)) {
      *rem = 0;
      return CC_R_MIN_OFF;
    }
    const cc_ms_t o_end = changeover_origin(c, other_wy(ch));
    if (o_end != CC_NEVER && c->now < o_end + changeover(c)) {
      *rem = o_end + changeover(c) - c->now;
      return CC_R_CHANGEOVER;
    }
    const cc_ch_t o = other_wy(ch);
    if (c->cfg.configured[o] &&
        (!cc_not_energised(c, o) || c->ch[o].drv || c->now - c->ch[o].req_low_since < t_interlock(c))) {
      if (o == CC_W1 && c->ch[CC_W1].external) return CC_R_W1_EXTERNAL;
      if (o == CC_Y1 && c->ch[CC_Y1].external) return CC_R_Y1_EXTERNAL;
      return CC_R_OTHER_ON;
    }
  }
  if (c->master != CC_M_CLOSED || !c->qualified) {
    const bool transient = c->master == CC_M_PROBING || c->master == CC_M_PROVING || c->master == CC_M_CHECK ||
                           (c->master == CC_M_CLOSED && c->sq == CC_SQ_BLANK);
    return transient ? CC_R_CHECKING : CC_R_FAULT;
  }
  if (ch == CC_Y1 && c->cfg.configured[CC_W1] && (!cc_not_energised(c, CC_W1) || c->ch[CC_W1].external))
    return CC_R_W1_EXTERNAL;
  if (ch == CC_W1 && c->cfg.configured[CC_Y1] && (c->ch[CC_Y1].external || c->ch[CC_Y1].ext_off_count < CC_Y1_EXT_CYCLES))
    return CC_R_Y1_EXTERNAL;
  if (ch == CC_Y1 && !demand_profile(c)) {
    unsigned n = 0;
    cc_ms_t oldest = CC_NEVER;
    const cc_ms_t op = cc_core_op_time(c);
    const unsigned nchk = c->y1_nstarts - (c->y1_charge_pending && c->y1_nstarts > 0 ? 1u : 0u);
    for (unsigned i = 0; i < nchk; i++) {
      if (op - c->y1_starts[i] < CC_Y_CYCLES_WINDOW_MS + CC_Y1_CHARGE_SLACK_MS) {
        n++;
        if (oldest == CC_NEVER || c->y1_starts[i] < oldest) oldest = c->y1_starts[i];
      }
    }
    if (n >= CC_Y_CYCLES_MAX) {
      *rem = oldest + CC_Y_CYCLES_WINDOW_MS + CC_Y1_CHARGE_SLACK_MS - op;
      return CC_R_CYCLES;
    }
  }
  if (ch != CC_G) {
    const bool frost = ch == CC_W1 && c->frost_call;
    if (frost ? !in->t_frost_valid : !in->t_ctrl_valid) return CC_R_NO_TEMP;
  }
  if (ch == CC_Y1 && c->cfg.dp_enabled) {
    if (c->dp_state == CC_DP_RISK) return CC_R_DP_RISK;
    if (c->dp_state == CC_DP_INPUT) return CC_R_DP_INPUT;
  }
  if (ch == CC_Y1 && !demand_profile(c) && c->cfg.configured[CC_G]) {
    cc_chan_t *g = &c->ch[CC_G];
    const bool g_powered_fault =
        (c->gate.k[CC_G].in_k || g->external || g->src == CC_SRC_UNREQUESTED) && cc_powered(c, CC_G);
    if (g->faulted && !g_powered_fault) return CC_R_FAN_FAULT;
    if (!g_powered_fault) {
      if (g->g_full_since == CC_NEVER || c->now - g->g_full_since < CC_G_FIRST_MS) return CC_R_FAN_FIRST;
    }
  }
  return CC_R_NONE;
}

static void demand_step(cc_core_t *c, const cc_in_t *in) {
  const cc_user_t *u = &c->user;
  if (in->t_ctrl_valid) {
    c->heat_dem = cc_hyst_heat(c->cfg.profile, c->heat_dem, in->t_ctrl, u->sp_heat);
    c->cool_dem = cc_hyst_cool(c->cfg.profile, c->cool_dem, in->t_ctrl, u->sp_cool);
  } else {
    c->heat_dem = c->cool_dem = false;
  }
  const cc_chan_t *w = &c->ch[CC_W1];
  const bool w_run_met = !calling(w) || c->now - w->call_start >= min_run(c, CC_W1);
  const cc_frost_t fs = cc_frost_step(&c->frost, c->cfg.frost_enabled, c->cfg.configured[CC_W1], in->t_frost_valid,
                                      in->t_frost, c->cfg.frost_sp, w_run_met);
  const bool frost_active = fs == CC_FROST_ACTIVE;
  const bool normal = u->control == CC_CONTROL_NORMAL;
  const bool mode_heat = u->mode == CC_MODE_HEAT && c->heat_dem;
  c->ch[CC_W1].want = (mode_heat || frost_active) && (normal || c->hom_closed || row4(c));
  c->frost_call = frost_active && !mode_heat;
  c->ch[CC_Y1].want = normal && u->mode == CC_MODE_COOL && c->cool_dem && !frost_active;
  c->ch[CC_G].want = normal && (u->mode == CC_MODE_FAN || (u->fan == CC_FAN_ON && u->mode != CC_MODE_OFF));
  if (c->cfg.dp_enabled)
    c->dp_state = cc_dp_step(&c->dp, c->now, true, in->dp_inputs_ok, in->dp_t, in->dp_rh, in->dp_surf);
  else
    c->dp_state = CC_DP_OK;
}

static void call_update(cc_core_t *c, cc_ch_t ch, const cc_in_t *in) {
  cc_chan_t *h = &c->ch[ch];
  if (!c->cfg.configured[ch]) {
    h->call = CC_CALL_NOT_CALLING;
    h->reason = CC_R_NONE;
    return;
  }
  if (ch == CC_W1 && row4(c)) {
    /* heat_on_master state map: drv[W1] = 0; CALLING while closed for heat. */
    if (c->master == CC_M_CLOSED_HOM) {
      if (!calling(h)) h->call_start = c->now;
      if (h->want) h->call = CC_CALL_CALLING;
      else if (calling(h) && c->now - h->call_start < min_run(c, ch)) h->call = CC_CALL_ENDING;
      else {
        h->call = CC_CALL_NOT_CALLING;
        h->last_end = c->now;
      }
      h->reason = CC_R_NONE;
    } else {
      h->call = h->want ? CC_CALL_WAITING : CC_CALL_NOT_CALLING;
      h->reason = h->want ? CC_R_MIN_OFF : CC_R_NONE;
      cc_ms_t end = h->origin + min_off(c, ch);
      h->remaining_ms = end > c->now ? end - c->now : 0;
      if (h->want && h->remaining_ms == 0) h->reason = CC_R_CHECKING;
      /* finding 10: a heat_on_master close in progress is the admission */
      if (h->want && c->ctype == CC_CT_HEAT_ON_MASTER &&
          (c->master == CC_M_ADMITTING || c->master == CC_M_PROBING || c->master == CC_M_PROVING)) {
        h->reason = CC_R_ADMISSION;
        h->adm_cause = CC_ADM_CHECK;
        h->remaining_ms = 0;
      }
      if (h->want && (c->cfg_reclose_pending || c->user.control == CC_CONTROL_COMMISSIONING || !c->cell_admit)) {
        h->reason = CC_R_NOT_READY;
        h->remaining_ms = 0;
      }
    }
    return;
  }
  if (calling(h)) {
    if (h->want) {
      h->call = CC_CALL_CALLING;
      return;
    }
    const bool user_off_demand = demand_profile(c) && c->user.mode == CC_MODE_OFF; /* Q-T2 */
    if (user_off_demand || c->now - h->call_start >= min_run(c, ch)) {
      end_call(c, ch, CC_MO_CALL_END, CC_CALL_NOT_CALLING, CC_R_NONE);
      c->full_tick_req = true;
    } else {
      h->call = CC_CALL_ENDING;
      h->reason = CC_R_MIN_RUN;
      h->remaining_ms = h->call_start + min_run(c, ch) - c->now;
    }
    return;
  }
  if (!h->want) {
    h->call = h->faulted ? CC_CALL_FAULTED : CC_CALL_NOT_CALLING;
    h->reason = CC_R_NONE;
    h->remaining_ms = 0;
    if (ch == CC_Y1) c->g_for_y1 = false;
    return;
  }
  cc_ms_t rem = 0;
  cc_reason_t r = prereq(c, ch, &rem, in);
  if (r == CC_R_NONE) {
    /* Round 2 F12: a Y1 start is charged durably before its edge. If the
     * counters record cannot be written the start is rolled back and Y1
     * does not start (a reset after the edge can then never return the
     * cycle budget). */
    if (ch == CC_Y1 && !h->drv && can_raise(c, ch)) {
      /* Round 3 F8: the charge and the edge are made at different steps.
       * The edge step re-evaluates every prerequisite (above) on a fresh
       * window taken after the write; a charge older than the slack is
       * re-stamped before an edge. */
      const bool fresh_charge = c->y1_charge_pending && c->now - c->y1_charge_step <= CC_Y1_CHARGE_SLACK_MS;
      if (!fresh_charge) {
        cc_ms_t save[CC_Y_CYCLES_MAX + 1];
        const unsigned save_n = c->y1_nstarts;
        const bool save_p = c->y1_charge_pending;
        memcpy(save, c->y1_starts, sizeof(save));
        if (c->y1_charge_pending && c->y1_nstarts > 0) {
          c->y1_starts[c->y1_nstarts - 1] = cc_core_op_time(c); /* re-stamp, not a new start */
        } else {
          if (c->y1_nstarts == CC_Y_CYCLES_MAX + 1) {
            memmove(c->y1_starts, c->y1_starts + 1, sizeof(c->y1_starts[0]) * CC_Y_CYCLES_MAX);
            c->y1_nstarts--;
          }
          c->y1_starts[c->y1_nstarts++] = cc_core_op_time(c);
        }
        if (!counters_persist(c)) {
          /* RAM matches NVS: a failed new charge is rolled back (no start);
           * a failed re-stamp keeps the older persisted charge pending. */
          memcpy(c->y1_starts, save, sizeof(save));
          c->y1_nstarts = save_n;
          c->y1_charge_pending = save_p;
          logev(c, CC_LOG_Y1_CHARGE_FAIL, 0, 0);
        } else {
          c->y1_charge_pending = true;
          c->y1_charge_step = c->now;                    /* the persisted stamp's basis */
          c->y1_charge_at = c->hal->now_ms(c->hal->ctx); /* after the write */
          c->full_tick_req = true; /* the edge decision runs at the next step */
        }
        h->call = CC_CALL_WAITING;
        h->reason = CC_R_NOT_READY;
        h->remaining_ms = 0;
        return;
      }
      if (!c->win_new || c->frame.t_start < c->y1_charge_at || c->frame.t_start < c->io_end) {
        /* the edge needs a window acquired after the charge landed and after
         * any later flash write (round 4 F6: a routine write in the edge
         * step ages the window and can hide a veto) */
        c->full_tick_req = true;
        h->call = CC_CALL_WAITING;
        h->reason = CC_R_NOT_READY;
        h->remaining_ms = 0;
        return;
      }
    }
    if (req_high(c, ch)) {
      if (ch == CC_Y1) c->y1_charge_pending = false;
      h->call = CC_CALL_CALLING;
      h->reason = CC_R_NONE;
      h->remaining_ms = 0;
      h->call_start = c->now;
      h->nr_cause = CC_CAUSE_NONE;
      return;
    }
    r = CC_R_OTHER_ON; /* refused by L4 rule 2 */
  }
  if (ch == CC_Y1 && r == CC_R_FAN_FIRST) {
    /* G then Y1: drive G with every other Y1 prerequisite met. */
    cc_ms_t grem;
    if (prereq(c, CC_G, &grem, in) == CC_R_NONE && req_high(c, CC_G)) c->g_for_y1 = true;
  } else if (ch == CC_Y1) {
    c->g_for_y1 = false;
  }
  if (ch == CC_Y1 && c->frost.state == CC_FROST_ACTIVE) r = CC_R_FROST;
  h->reason = r;
  h->remaining_ms = rem;
  h->call = (cc_reason_is_timer(r) || r == CC_R_FAN_FIRST) ? CC_CALL_WAITING : CC_CALL_HELD;
}

/* Immediate protective conditions (§3.4 precedence 5, §3.5 G then Y1). */
static void protect_step(cc_core_t *c, const cc_in_t *in) {
  cc_chan_t *y = &c->ch[CC_Y1], *w = &c->ch[CC_W1], *g = &c->ch[CC_G];
  if (c->power == CC_POWER_LOST && (calling(y) || y->drv)) {
    end_call(c, CC_Y1, CC_MO_POWER_DIP, CC_CALL_WAITING, CC_R_MIN_OFF);
  }
  /* rule 1 backstop */
  if (w->drv && y->drv) {
    req_low(c, CC_Y1);
    logev(c, CC_LOG_E5_BOTH_REFUSED, 0, 0);
  }
  if (calling(y) && c->cfg.configured[CC_W1] && c->power != CC_POWER_LOST) {
    /* rule 3: W1 powered -> stop now; W1 ambiguous/unknown -> path B after T_AMB */
    if (cc_powered(c, CC_W1) || cc_ts_powered(w->raw)) {
      protective_stop(c, CC_Y1, CC_R_W1_EXTERNAL);
    } else if (!cc_not_energised(c, CC_W1) && w->amb_since != CC_NEVER && c->now - w->amb_since >= CC_T_AMB_MS) {
      protective_stop(c, CC_Y1, CC_R_W1_EXTERNAL);
    }
  }
  /* rule 4 */
  if (calling(w) && w->drv && c->cfg.configured[CC_Y1] && cc_ts_powered(y->raw) && !y->drv && c->qualified)
    protective_stop(c, CC_W1, CC_R_OTHER_ON);
  /* invalid T_ctrl: heat and cool stop (frost: valid frost source). Review
   * round 4 #3: not in `lost` for W1 (an ordinary stop; W1 rides through and
   * the stop is taken at the return). */
  if (calling(y) && !in->t_ctrl_valid) protective_stop(c, CC_Y1, CC_R_NO_TEMP);
  if (calling(w) && w->drv && c->power != CC_POWER_LOST &&
      !(c->frost_call ? in->t_frost_valid : in->t_ctrl_valid))
    protective_stop(c, CC_W1, CC_R_NO_TEMP);
  /* dew point */
  if (calling(y) && c->cfg.dp_enabled && c->dp_state != CC_DP_OK)
    protective_stop(c, CC_Y1, c->dp_state == CC_DP_RISK ? CC_R_DP_RISK : CC_R_DP_INPUT);
  /* G not confirmed during a direct Y1 call. Finding 8: also when Y1 was
   * admitted on a fan we do not drive (powered `external`, unrequested or
   * in K). Round 2 (F8): its loss stops Y1 whenever the fan is no longer
   * confirmed powered, not only on a clean not_energised verdict (an
   * ambiguous or unknown fan terminal is not a confirmed fan). Review round
   * 4 #4: a NO_AC reading is no exemption by itself; only a confirmed loss
   * (AC_FAIL or the timed cross-check, or the power state) is. */
  const bool loss_confirmed =
      c->ac_loss || c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN;
  /* Q-FW-45: an unconfirmed no-AC reading holds the fan state (no stop)
   * until it is confirmed, recovers or latches F_AC_INCONS */
  const bool loss_or_hold = loss_confirmed || c->ac_hold;
  if (calling(y) && y->drv && !demand_profile(c) && c->cfg.configured[CC_G] && c->qualified && !in_blank(c, CC_G) &&
      g->drv && g->out != CC_OUT_FULL && !(g->out == CC_OUT_NO_AC && loss_or_hold)) {
    protective_stop(c, CC_Y1, CC_R_FAN_FAULT);
  }
  /* Round 3 F5 (Q-FW-40): an undriven fan that supported the direct Y1 call
   * keeps that authority only while it is confirmed powered: qualified sense
   * on this step's window and the terminal powered. Any other state (sense
   * unqualified, no or status-invalid window, reference fault, ambiguous)
   * stops Y1 unless a real switching blank is running (judged on time, not
   * on frame presence) or the AC is lost (NO_AC: the Y1 path is the loss's). */
  if (calling(y) && y->drv && !demand_profile(c) && c->cfg.configured[CC_G] && !g->drv) {
    const bool confirmed = c->qualified && c->have_frame && in->status_ok && cc_powered(c, CC_G);
    if (!confirmed && !loss_or_hold && !real_blank(c, CC_G) && !(c->have_frame && in_blank(c, CC_G)))
      protective_stop(c, CC_Y1, CC_R_FAN_FAULT);
  }
  /* G full tracking for G then Y1 (restarted by a dip, unqualified sense or reset) */
  if (g->drv && g->out == CC_OUT_FULL && c->qualified) {
    if (g->g_full_since == CC_NEVER) g->g_full_since = c->now;
  } else {
    g->g_full_since = CC_NEVER;
  }
  /* G confirmed >= 1 s: request Y1 at the next fast tick (§3.5 step 2) */
  if (c->g_for_y1 && y->reason == CC_R_FAN_FIRST && g->g_full_since != CC_NEVER &&
      c->now - g->g_full_since >= CC_G_FIRST_MS)
    c->full_tick_req = true;
  /* safe mode / commissioning / configuration change pending its restart:
   * all off except heat_on_master (whose own vetoes apply). Round 3 F7:
   * not in `lost` (precedence 2: W1 and G ride through); taken at the AC
   * return. */
  if ((c->user.control != CC_CONTROL_NORMAL || c->cfg_reclose_pending) && c->power != CC_POWER_LOST) {
    protective_stop(c, CC_Y1, CC_R_NOT_READY);
    protective_stop(c, CC_G, CC_R_NOT_READY);
    if (w->drv) protective_stop(c, CC_W1, CC_R_NOT_READY);
  }
  /* §11c HU4/HU6/HU7/HU13: existing outputs open (heat_on_master through
   * hom_stop_veto). Not in `lost`: the cell then runs the hold-up (MODE = 1,
   * every sample MODE-invalid, HU2) and HOLD_TRIP = MODE clears ARM in
   * hardware (HU7); the open is taken at the return if still due. */
  if (!c->cell_keep && c->power != CC_POWER_LOST && c->power != CC_POWER_SHUTDOWN) {
    protective_stop(c, CC_Y1, CC_R_NOT_READY);
    protective_stop(c, CC_W1, CC_R_NOT_READY);
    protective_stop(c, CC_G, CC_R_NOT_READY);
    c->g_for_y1 = false;
  }
  /* Round 11 #2: a confirmed H-RS-ST failure (RS_SELFTEST_FAIL latched)
   * opens every output in every power state: it is evidence about the
   * protection itself, so neither the `lost` ride-through (§3.4 precedence
   * 2) nor the Q-FW-45 hold nor the ordered shutdown defers it. In the same
   * step as the confirmation; no flash involved. */
  if (c->rs_fail) drop_all_calls(c, CC_R_FAULT); /* incl. the G overrun */
  /* external Y1 ending count: one per new classification (finding 2), never
   * per step, so a stalled sense task cannot count a stale reading */
  if (y->external) {
    if (c->master == CC_M_CLOSED && c->win_new && cc_not_energised(c, CC_Y1)) {
      y->external = false;
      y->ext_off_count = 0;
    }
  } else if (y->ext_off_count < CC_Y1_EXT_CYCLES && c->win_new && cc_not_energised(c, CC_Y1)) {
    y->ext_off_count++;
  }
  if (w->external && c->master == CC_M_CLOSED && cc_not_energised(c, CC_W1)) w->external = false;
  if (g->external && c->master == CC_M_CLOSED && cc_not_energised(c, CC_G)) g->external = false;
}

/* P5 not responding and the idle open-wire check (§2.3). */
static void output_checks(cc_core_t *c, const cc_in_t *in) {
  for (int i = 0; i < CC_NCH; i++) {
    cc_chan_t *h = &c->ch[i];
    if (!c->cfg.configured[i]) continue;
    /* Q-FW-45: no P5 verdict while an unconfirmed no-AC reading is held */
    if (h->drv && c->master == CC_M_CLOSED && c->qualified && !c->ac_loss && !c->ac_hold && !in_blank(c, i)) {
      const bool bad = h->out != CC_OUT_FULL || (in->status_ok && !in->st.v_drv_pg);
      if (bad) {
        if (h->nr_cause == CC_CAUSE_NONE && c->now - c->last_cmd[i] >= t_blank(c) + CC_T_NO_OUT_MS) {
          h->nr_cause = (h->out == CC_OUT_HALF_POS || h->out == CC_OUT_HALF_NEG) ? CC_CAUSE_HALF_OUTPUT
                        : h->out == CC_OUT_AMBIGUOUS                          ? CC_CAUSE_AMBIGUOUS
                                                                             : CC_CAUSE_NO_OUTPUT;
          h->faulted = true;
          logev(c, CC_LOG_FAULT, 30 + h->nr_cause, i);
          protective_stop(c, (cc_ch_t)i, CC_R_FAULT);
          if (i == CC_G && calling(&c->ch[CC_Y1])) protective_stop(c, CC_Y1, CC_R_FAN_FAULT);
        }
      }
    }
    /* idle open wire: master closed, qualified, not driven */
    if (!h->drv && c->master == CC_M_CLOSED && c->qualified && h->out == CC_OUT_OPEN && !c->cfg.not_wired[i]) {
      if (h->open_since == CC_NEVER) h->open_since = c->now;
      if (!h->f_open && c->now - h->open_since >= CC_OPEN_IDLE_MS) {
        h->f_open = true;
        h->faulted = true;
        logev(c, CC_LOG_FAULT, 40, i);
      }
    } else if (h->out != CC_OUT_OPEN) {
      h->open_since = CC_NEVER;
    }
    /* F_OPEN_x releases when the terminal reads off */
    if (h->f_open && cc_off_verified(c, (cc_ch_t)i)) {
      h->f_open = false;
      if (h->nr_cause == CC_CAUSE_NONE && !c->gate.k[i].in_k && !h->f_sense_ambig) h->faulted = false;
    }
  }
}

static void g_drive_step(cc_core_t *c) {
  cc_chan_t *g = &c->ch[CC_G];
  if (!c->cfg.configured[CC_G]) return;
  const bool keep = calling(g) || (c->g_for_y1 && (calling(&c->ch[CC_Y1]) || c->ch[CC_Y1].want)) ||
                    (g->overrun_until != CC_NEVER && c->now < g->overrun_until);
  if (!keep && g->drv) req_low(c, CC_G);
  if (g->overrun_until != CC_NEVER && c->now >= g->overrun_until) g->overrun_until = CC_NEVER;
}

/* ------------------------------------------------------------------ */
/* step                                                                */
/* ------------------------------------------------------------------ */

bool cc_core_kick_checks_ok(const cc_core_t *c, cc_ms_t now) {
  return now - c->last_full <= CC_FULL_TICK_MAX_AGE_MS && now - c->last_class_ms <= CC_CLASS_MAX_AGE_MS &&
         c->step_clean && now - c->last_clean_ms <= CC_CLASS_MAX_AGE_MS;
}

/* End-of-step §1.3 checks: the status byte read, every request (REQ_M
 * included) reads back as commanded after this step's writes, no internal
 * error (board-reported, or a core invariant: W1 and Y1 both commanded). */
static void step_checks(cc_core_t *c, const cc_in_t *in) {
  const bool rb = c->readback_ok && rb_all_ok(c); /* round 2 F3: read-back required */
  c->internal_err = in->internal_err || (c->ch[CC_W1].drv && c->ch[CC_Y1].drv);
  c->step_clean = in->status_ok && rb && !c->internal_err;
  if (c->step_clean) c->last_clean_ms = c->now;
}

void cc_core_half(cc_core_t *c, const cc_half_t *h) { cc_pfb_half(&c->pfb, h, c->cfg.mains_hz); }

/* F_HOLD_TIMER (E6, Q-FW-10; round 9 #4, round 10 #4). The hardware charges
 * HOLD_TRIP whenever MODE = not RUN_ON_AC = not (AC_OK and PF_OK and PFB_OK)
 * is high, accumulated across episodes, and trips at 1.30-1.60 s (contract
 * v0.8l §11c HU7, HU13 (b); parts-selection §20.1). A 10 ms status poll
 * cannot see a MODE pulse between two reads of MODE = 0, so no sum of
 * observed MODE time bounds the charge. The only defensible upper bound is
 * the time since the integrator was last known empty: the cold power-up.
 * mode_ub_ms = (now - rst_ms) + hold_pre_ms, where hold_pre_ms is the board's
 * bound on integrator time before the HAL reset time (power-up to reset
 * release). The bound is never reduced (no discharge law is specified). The
 * diagnostic is armed only by cc_core_set_hold_diag(cold, pre >= 0); a warm
 * session or an unknown pre-reset bound leaves it disarmed, and once the
 * bound reaches CC_HOLD_TIMER_MIN_MS it can no longer accuse (suppressed for
 * the rest of the session).
 * Round 11, Q-FW-63 (electronics, #8 7687782643): residual integrator charge
 * from a previous session is possible, so the integrator is not known empty
 * at a cold power-up, and a trip in the first CC_HOLD_BOOT_GRACE_MS (1.3 s)
 * after boot is never a fault. Every bound under CC_HOLD_TIMER_MIN_MS lies
 * inside that grace, so F_HOLD_TIMER has no defensible trigger: it is not
 * asserted (challenge raised on #5). An early trip is recorded once per
 * session as INFO 121 (b = mode_ub_ms) for the bench; the trip's HU7/HU13
 * effects in cc_holdup are unchanged. */
static void hold_timer_poll(cc_core_t *c, cc_ms_t now, bool st_ok, const cc_status_t *st) {
  c->mode_ub_ms = (now > c->rst_ms ? now - c->rst_ms : 0) + c->hold_pre_ms;
  if (st_ok && st->hold_trip && !c->hold_early_seen && now - c->rst_ms < CC_HOLD_BOOT_GRACE_MS) {
    c->hold_early_seen = true; /* not a fault (Q-FW-63) */
    logev(c, CC_LOG_INFO, 121, (int32_t)c->mode_ub_ms);
  }
}

void cc_core_tick10(cc_core_t *c, cc_ms_t now, float vsup_mean, bool vsup_valid) {
  cc_vring_push_at(&c->vring, now, vsup_mean, vsup_valid);
  if (c->lg_kick_hold_at != CC_NEVER && now >= c->lg_kick_hold_at) c->kick.withheld = true;
  const bool was_late = c->kick.late;
  const cc_ms_t since_rst = now - c->rst_ms; /* the kick window runs from reset release */
  /* Round 3 F1 (§1.3): "status byte read this tick" and "REQ read-back
   * matches" are made fresh at the kick itself, never taken from the cached
   * last control step (up to 200 ms old). Round 6 (HU12): the status byte
   * is read at every 10 ms poll (the PFB_OK cross-check needs AC_FAIL and
   * PFB_OK on the poll grid); the kick reuses this poll's read. */
  cc_status_t st;
  memset(&st, 0, sizeof(st));
  const bool st_ok = c->hal->read_status && c->hal->read_status(c->hal->ctx, &st);
  hold_timer_poll(c, now, st_ok, &st);
  if (c->power == CC_POWER_DC_INJECTED) {
    c->pfb.dis_since = CC_NEVER; /* bench supply: no AC to compare */
  } else if (cc_pfb_poll(&c->pfb, now, c->cfg.mains_hz, st_ok, st.ac_fail, st.pfb_ok)) {
    /* Q-FW-49/51/52: > 100 ms of supported disagreement outside the return
     * suspension: F_AC_INCONS (E6 class; the master gate acts at the next
     * step), FAULT 63 */
    if (!c->f_ac_incons) logev(c, CC_LOG_FAULT, 63, -1);
    c->f_ac_incons = true;
  }
  bool kick_ok = false;
  if (cc_kick_due(&c->kick, since_rst) && cc_core_kick_checks_ok(c, now)) {
    const bool no_ierr = !(c->ch[CC_W1].drv && c->ch[CC_Y1].drv) && !c->internal_err;
    kick_ok = st_ok && rb_all_ok(c) && no_ierr;
  }
  if (cc_kick_poll(&c->kick, since_rst, kick_ok)) c->hal->pulse(c->hal->ctx, CC_PIN_WDI);
  /* Round 2 F2 (§1.3): the first overdue fast tick is the software all-off.
   * The planned no-kick paths (withheld) never set late and stay distinct. */
  if (!was_late && c->kick.late && !c->wd_off) {
    c->wd_off = true;
    /* every pin written low regardless of the cached command */
    for (int i = 0; i < CC_NCH; i++) {
      pin_write(c, REQ_PIN[i], false);
      if (c->ch[i].drv) {
        c->ch[i].drv = false;
        c->ch[i].req_low_since = now;
        c->last_cmd[i] = now;
        mark_unknown(c, i);
      }
    }
    pin_write(c, CC_PIN_REQ_M, false);
    if (c->m_cmd) {
      c->m_cmd = false;
      c->last_cmd[CC_T_RHSW] = now;
      mark_unknown(c, CC_T_RHSW);
    }
    c->hal->set_pin(c->hal->ctx, CC_PIN_BL_PWM, false);
    c->bl_on = false;
    logev(c, CC_LOG_WD_LATE_OFF, (int32_t)since_rst, (int32_t)c->kick.count);
  }
  /* Round 2 F3: REQ_M high is bounded by T_PROOF at the pin, not at the
   * next 100 ms control step. With no p6 window by the deadline the pulse
   * ends here; proof_step then records the incomplete outcome. Round 3 F2:
   * the cut is made at the last 10 ms tick that is not past the deadline
   * (the next tick would be), so off-grid edges never exceed T_PROOF. */
  if (c->master == CC_M_PROVING && c->m_cmd && !c->proof_window_ok &&
      now - c->cl_t0 + CC_TICK10_MS > t_proof(c)) {
    m_write(c, false);
    c->proof_m_cut = true;
  }
}

void cc_core_step(cc_core_t *c, const cc_in_t *in) {
  c->now = c->hal->now_ms(c->hal->ctx);
  /* round 2 F10: a staged configuration (mains_hz included) is in force
   * before this step's window is accepted or classified */
  (void)cfg_stage_install(c);
  c->win_new = frame_acceptable(c, in, c->now);
  c->tc_valid = in->t_ctrl_valid;
  c->tf_valid = in->t_frost_valid;
  /* §11c: existing outputs open implies no new call either */
  c->cell_keep = in->cell_keep;
  c->cell_admit = in->cell_admit && in->cell_keep;
  c->rs_fail = in->rs_fail; /* round 11 #2 */
  if (c->full_tick_next) {
    c->full_tick_next = false;
    c->full_tick_req = true;
  }

  frame_install(c, in); /* round 2 F2: the power manager sees this step's window */
  power_step(c, in);
  /* Round 3 F7: an AC loss that just ended a proof frees the staged
   * configuration; it is in force before this step's window is used (the
   * window was accepted under the old one, so it is not evidence). */
  if (cfg_stage_install(c)) {
    c->win_new = false;
    c->have_frame = false;
  }
  const bool new_window = c->win_new;
  sense_step(c, in);
  src_step(c);
  if (c->wd_off) drop_all_calls(c, CC_R_NOT_READY); /* round 2 F2: until the WDO */
  trigger_step(c, new_window);
  cfg_reclose_step(c);
  sched_step(c);
  master_step(c, in, new_window);
  /* round 2 F3: a reservation without its edge is withdrawn whatever ended
   * the probe (a probe row, a fault row, a config stop, the all-off) */
  if (c->resv_held && c->master != CC_M_PROBING) resv_withdraw(c, 3);
  src_step(c);
  protect_step(c, in);
  output_checks(c, in);

  /* A13 runs in every mode, never suppressed (§3.6). */
  cc_a13_step(&c->a13, c->now, in->t_frost_valid, in->t_frost, c->cfg.a13_limit,
              c->frost.state == CC_FROST_ACTIVE);

  /* fast tick: CLR_GAP after Y1 min-off from its restart origin with AC_FAIL = 0 (§2.4, §3.7) */
  if (c->now - c->last_fast >= CC_FAST_TICK_MS) {
    c->last_fast = c->now;
    if (in->status_ok && in->st.gap && !in->st.ac_fail && c->power == CC_POWER_OK &&
        c->now >= c->ch[CC_Y1].origin + min_off(c, CC_Y1)) {
      c->hal->pulse(c->hal->ctx, CC_PIN_CLR_GAP);
      c->full_tick_next = true; /* re-evaluate Y1 once the release is read back */
    }
    /* Round 3 F2: no routine flash write while REQ_M is high for a proof
     * (a blocking write would stretch the pulse past T_PROOF); the proof's
     * own outcome writes run after REQ_M falls. */
    if (!(c->master == CC_M_PROVING && c->m_cmd) && !c->ac_hold) { /* round 5 #2: none in the Q-FW-45 hold */
      gate_flush(c);
      if (c->now - c->op_persist_last >= CC_OP_PERSIST_MS) counters_persist(c); /* §2.9 */
    }
  }
  /* full tick (10 s, or on an event): demand and calls */
  if (c->full_tick_req || c->now - c->last_full >= CC_FULL_TICK_MS) {
    c->full_tick_req = false;
    c->last_full = c->now;
    demand_step(c, in);
    if (c->power == CC_POWER_LOST || c->ac_hold) {
      /* §2.4 step 2 / §3.4 precedence 2: W1 and G ride through on their current
       * request; no new calls; Y1 stays WAITING (R_MIN_OFF, power_dip) as set
       * at the loss. Calls are re-evaluated at the AC return or the shutdown. */
    } else if (c->power != CC_POWER_SHUTDOWN) {
      call_update(c, CC_G, in);
      call_update(c, CC_W1, in);
      call_update(c, CC_Y1, in);
    }
  }
  if (c->power == CC_POWER_SHUTDOWN) {
    for (int i = 0; i < CC_NCH; i++) req_low(c, (cc_ch_t)i);
  }
  /* round 5 #2: in the hold the calls are frozen, so G's keep can change only by
   * its own overrun timer ending (a timed stop, not a sense-only stop) */
  if (c->power != CC_POWER_LOST) g_drive_step(c);
  src_step(c);
  step_checks(c, in);
}
