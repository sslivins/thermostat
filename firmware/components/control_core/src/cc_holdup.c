/* Hold-up cell readiness, interface-contract §11c (see cc_holdup.h). */
#include "cc/cc_holdup.h"

#include <math.h>
#include <string.h>

#define CC_LL_WIN_MS 100 /* FW-VBUS-BURST: one CH1 valley per 100 ms window */

static bool in_range(float v) { return isfinite(v) && v >= 0.0f && v <= CC_HU_RANGE_MAX_V; }

void cc_hu_init(cc_hu_t *h, cc_ms_t now) {
  memset(h, 0, sizeof(*h));
  h->state = CC_HU_NOT_READY; /* HU1 */
  h->phase = CC_HU_PH_CHARGE;
  h->chg_inh = true; /* HU1: CHG_INH inhibited by its pull-up through reset and boot */
  h->inh_at = now;
  h->qc_closed_since = CC_NEVER;
  h->mode0_since = CC_NEVER;
  h->m1_at = now; /* the stale clock starts at boot */
  h->last_valid = CC_NEVER;
  h->xc_at = CC_NEVER;
  h->origin = CC_NEVER;
  h->xc_fail_at = CC_NEVER;
  h->xc_retry_at = CC_NEVER;
  h->admit_retry_at = CC_NEVER;
  h->avail_at = CC_NEVER;
  h->keep = false;          /* HU1: no output before READY */
  h->cause = CC_XC_RESET;   /* HU13 (f), HU14: reported until READY */
}

static void set_inh(cc_hu_t *h, bool v, cc_ms_t now) {
  if (h->chg_inh != v) {
    h->chg_inh = v;
    h->inh_at = now;
  }
}

/* HU4/HU6/HU7/HU13: NOT_READY and existing outputs open until READY (HU14) */
static void open_outputs(cc_hu_t *h, cc_hu_open_t rule) {
  if (h->keep) h->opens++;
  h->keep = false;
  h->state = CC_HU_NOT_READY;
  h->open_rule = rule;
  h->admit_n = 0;
}

/* HU5 expiry (a), (b): the HU13 origin is the first expiry since the last
 * valid cross-check; later expiries do not move it. */
static void xc_expire(cc_hu_t *h, cc_ms_t now) {
  if (h->xc_valid) {
    h->xc_valid = false;
    if (h->origin == CC_NEVER) h->origin = now;
  }
  h->xc_fails = 0;
}

void cc_hu_step(cc_hu_t *h, const cc_hu_in_t *in, cc_hu_out_t *out) {
  const cc_ms_t now = in->now;

  /* MODE episodes (HU2, HU5 (a), HU7). A failed status read restarts the
   * 100 ms MODE = 0 qualification; an episode is detected on the next read. */
  if (in->st_ok) {
    if (in->mode && !h->mode_prev) {
      /* HU7: a second episode before a valid sample opens existing outputs */
      if (h->episode_seen && !h->valid_since_ep) open_outputs(h, CC_HU_OPEN_MODE);
      xc_expire(h, now);
      h->valid_since_ep = false;
      h->mode0_since = CC_NEVER;
      h->admit_n = 0;
    } else if (!in->mode && (h->mode_prev || h->mode0_since == CC_NEVER)) {
      if (h->mode_prev) h->episode_seen = true;
      h->mode0_since = now;
    }
    h->mode_prev = in->mode;
  } else {
    h->mode0_since = CC_NEVER;
  }

  /* Q_CELL closed: CHG_INH released (the command in force since the last
   * poll) and no hardware shed */
  const bool qc_closed = !h->chg_inh && in->st_ok && !in->shed;
  if (!qc_closed) h->qc_closed_since = CC_NEVER;
  else if (h->qc_closed_since == CC_NEVER) h->qc_closed_since = now;

  /* HU2 sample validity; HU4 floor and HU6 range on every valid sample */
  const bool mode_ok = in->st_ok && !in->mode && h->mode0_since != CC_NEVER &&
                       now - h->mode0_since >= CC_HU_MODE_SETTLE_MS;
  const bool sample = mode_ok && in->scan_ok && isfinite(in->v_cell);
  bool sample_ok = false;
  if (sample) {
    h->last_valid = now;
    h->valid_since_ep = true;
    if (!in_range(in->v_cell)) open_outputs(h, CC_HU_OPEN_RANGE);
    else if (in->v_cell < CC_HU_RUN_FLOOR_V) open_outputs(h, CC_HU_OPEN_FLOOR);
    else sample_ok = true;
  }
  /* HU6 stale: no valid sample for > 10 s with MODE = 0. A failed status
   * read is not MODE = 1 (fail-safe, control-spec.md §3.3): only a read
   * that shows MODE = 1 holds the stale clock. */
  if (in->st_ok && in->mode) h->m1_at = now;
  if (!(in->st_ok && in->mode)) {
    const cc_ms_t ref = h->last_valid > h->m1_at ? h->last_valid : h->m1_at;
    if (now - ref > CC_HU_STALE_MS) open_outputs(h, CC_HU_OPEN_STALE);
  }

  /* HU5 (b) age expiry */
  if (h->xc_valid && now - h->xc_at >= CC_HU_XC_AGE_MS) xc_expire(h, now);

  /* HU13 (e) / HU11: CHG_INH held (degraded-awake, or low-line while READY)
   * or a hardware shed blocks a refresh */
  const bool blocked = in->degraded || (in->low_line && h->state == CC_HU_READY) || (in->st_ok && in->shed);

  /* HU5 refresh: an attempt; one retry; two failures are a failed refresh */
  if (h->xc_fails == 1 && now - h->xc_fail_at > CC_HU_XC_RETRY_MAX_MS) h->xc_fails = 0;
  if (!h->xc_valid && qc_closed && now - h->qc_closed_since >= CC_HU_XC_SETTLE_MS && mode_ok &&
      (h->xc_retry_at == CC_NEVER || now >= h->xc_retry_at) &&
      (h->xc_fails == 0 || now - h->xc_fail_at >= CC_HU_XC_RETRY_GAP_MS)) {
    const bool pass = in->scan_ok && in->pair_dt_us <= CC_HU_XC_PAIR_MAX_US && in_range(in->v_cell) &&
                      in_range(in->v_sup) && fabsf(in->v_cell - in->v_sup) <= CC_HU_XC_MAX_DV;
    if (pass) {
      h->xc_valid = true;
      h->xc_at = now;
      h->origin = CC_NEVER;
      h->xc_fails = 0;
      h->xc_retry_at = CC_NEVER;
    } else if (++h->xc_fails >= 2) {
      /* HU13 (d): outputs open at once, XC_FAIL; HU14 retry <= 10 s */
      open_outputs(h, CC_HU_OPEN_XC);
      h->cause = CC_XC_FAIL;
      h->origin = CC_NEVER;
      h->xc_fails = 0;
      h->xc_retry_at = now + CC_HU_RETRY_MS;
    } else {
      h->xc_fail_at = now;
    }
  }

  /* HU13 deadline */
  if (!h->xc_valid && h->origin != CC_NEVER && now - h->origin >= CC_HU_XC_DEADLINE_MS) {
    open_outputs(h, CC_HU_OPEN_XC);
    h->cause = blocked ? CC_XC_BLOCKED_INH : CC_XC_EXPIRED;
    h->origin = CC_NEVER;
  }

  /* HU3 admission / HU10 availability samples (CHG_INH >= 400 ms) */
  const bool dwell_ok = h->chg_inh && now - h->inh_at >= CC_HU_ADMIT_DWELL_MS;
  if (h->phase == CC_HU_PH_ADMIT && !h->xc_valid) {
    /* Round 9 #3: HU3 admits on a current HU5 cross-check only. An expiry
     * during admission (a degraded hold blocks the refresh) abandons it:
     * no promotion, no fault cleared; it restarts after a refresh. */
    h->admit_n = 0;
    h->phase = CC_HU_PH_CHARGE;
  } else if (h->phase == CC_HU_PH_ADMIT && dwell_ok && !sample) {
    /* Round 9 #3: "3 consecutive samples": a poll with no valid sample
     * (scan error, failed status read, MODE not settled) breaks the run */
    h->admit_n = 0;
  } else if (h->phase == CC_HU_PH_ADMIT && dwell_ok && sample) {
    if (sample_ok && in->v_cell >= CC_HU_READY_V) {
      if (++h->admit_n >= CC_HU_ADMIT_N) {
        h->state = CC_HU_READY;
        h->keep = true;
        h->cause = CC_XC_NONE; /* HU14: the HA fault clears on READY */
        h->open_rule = CC_HU_OPEN_NONE;
        h->admit_n = 0;
        h->avail_at = now;
        h->phase = CC_HU_PH_CHARGE;
      }
    } else {
      h->admit_n = 0;
      h->phase = CC_HU_PH_CHARGE;
      h->admit_retry_at = now + CC_HU_RETRY_MS;
    }
  } else if (h->phase == CC_HU_PH_AVAIL && dwell_ok && sample) {
    h->avail_at = now;
    h->phase = CC_HU_PH_CHARGE;
    if (!(sample_ok && in->v_cell >= CC_HU_READY_V)) {
      h->state = CC_HU_NOT_READY; /* existing calls follow HU4 */
      h->admit_retry_at = now + CC_HU_RETRY_MS;
    }
  }

  /* next phase: a refresh first, then admission (NOT_READY) or HU10 (READY) */
  if (!h->xc_valid && !blocked) {
    h->phase = CC_HU_PH_CHARGE;
    h->admit_n = 0;
  } else if (h->phase == CC_HU_PH_CHARGE) {
    if (h->state == CC_HU_NOT_READY && h->xc_valid &&
        (h->admit_retry_at == CC_NEVER || now >= h->admit_retry_at))
      h->phase = CC_HU_PH_ADMIT;
    else if (h->state == CC_HU_READY && now - h->avail_at >= CC_HU_AVAIL_START_MS)
      h->phase = CC_HU_PH_AVAIL;
  }

  /* CHG_INH: HU9/DU2 degraded hold; HU11 low-line while READY (released
   * while NOT_READY except degraded); the admission and availability dwells */
  const bool inh = in->degraded || (in->low_line && h->state == CC_HU_READY) || h->phase != CC_HU_PH_CHARGE;
  set_inh(h, inh, now);

  out->ready = h->state == CC_HU_READY;
  out->admit = out->ready && h->xc_valid && !in->degraded;
  out->keep = h->keep;
  out->chg_inh = h->chg_inh;
  out->cause = h->cause;
}

void cc_ll_init(cc_ll_t *l) {
  l->low = false;
  l->below_since = l->above_since = CC_NEVER;
}

bool cc_ll_step(cc_ll_t *l, cc_ms_t t, bool valley_ok, float valley) {
  if (!valley_ok || !isfinite(valley)) {
    l->below_since = l->above_since = CC_NEVER;
    return l->low;
  }
  /* a run starts at its first window's start (the valley covers 100 ms) */
  if (valley < CC_LL_ENTER_V) {
    if (l->below_since == CC_NEVER) l->below_since = t - CC_LL_WIN_MS;
  } else {
    l->below_since = CC_NEVER;
  }
  if (valley > CC_LL_EXIT_V) {
    if (l->above_since == CC_NEVER) l->above_since = t - CC_LL_WIN_MS;
  } else {
    l->above_since = CC_NEVER;
  }
  if (!l->low && l->below_since != CC_NEVER && t - l->below_since >= CC_LL_ENTER_MS) l->low = true;
  else if (l->low && l->above_since != CC_NEVER && t - l->above_since >= CC_LL_EXIT_MS) l->low = false;
  return l->low;
}
