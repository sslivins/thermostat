#include "cc/cc_pfb.h"

#include <math.h>
#include <string.h>

static void runs_reset(cc_pfb_t *p) { p->above_t0 = p->below_t0 = CC_NEVER; }

void cc_pfb_init(cc_pfb_t *p) {
  memset(p, 0, sizeof(*p));
  p->last_half = CC_NEVER;
  runs_reset(p);
  p->t_ret = CC_NEVER;
  p->last_poll = CC_NEVER;
  p->dis_since = CC_NEVER;
  p->exp = CC_PFBL_NONE;
}

void cc_pfb_clear(cc_pfb_t *p) {
  p->fault = false;
  p->dis_since = CC_NEVER;
}

void cc_pfb_half(cc_pfb_t *p, const cc_half_t *h, uint16_t hz) {
  if (p->last_half != CC_NEVER) {
    if (h->t_end <= p->last_half) {
      runs_reset(p); /* out of order or repeated: no evidence, and no run carries over it */
      return;
    }
    if (h->t_end - p->last_half > cc_pfb_gap_max_ms(hz)) runs_reset(p); /* a missing half */
  }
  p->last_half = h->t_end;
  if (!h->peak_ok || !isfinite(h->peak_rc)) {
    runs_reset(p);
    return;
  }
  const cc_ms_t t0 = h->t_end - cc_pfb_half_ms(hz);
  switch (cc_pfb_level_of_peak(h->peak_rc)) {
    case CC_PFBL_ABOVE:
      p->below_t0 = CC_NEVER;
      if (p->above_t0 == CC_NEVER) p->above_t0 = t0;
      if (p->lost) {
        /* AC return: the first CH0 sample above the band after a loss. The
         * half's start bounds the sample time from below, so the suspension
         * is never longer than the bound from the true return. */
        p->lost = false;
        p->susp = true;
        p->t_ret = t0;
      }
      break;
    case CC_PFBL_BELOW:
      p->above_t0 = CC_NEVER;
      if (p->below_t0 == CC_NEVER) p->below_t0 = t0;
      break;
    default:
      runs_reset(p);
      break;
  }
}

cc_pfb_lvl_t cc_pfb_expect(const cc_pfb_t *p, cc_ms_t now, uint16_t hz) {
  if (p->last_half == CC_NEVER || now < p->last_half || now - p->last_half > cc_pfb_stale_ms(hz))
    return CC_PFBL_NONE;
  if (p->above_t0 != CC_NEVER && p->last_half - p->above_t0 >= CC_PFB_ABOVE_RUN_MS) return CC_PFBL_ABOVE;
  if (p->below_t0 != CC_NEVER && p->last_half - p->below_t0 >= CC_PFB_BELOW_RUN_MS) return CC_PFBL_BELOW;
  return CC_PFBL_NONE;
}

bool cc_pfb_poll(cc_pfb_t *p, cc_ms_t now, uint16_t hz, bool st_ok, bool ac_fail, bool pfb_ok) {
  const bool missed = p->last_poll != CC_NEVER && now - p->last_poll > 2 * CC_PFB_POLL_MS;
  p->last_poll = now;
  const cc_pfb_lvl_t e = cc_pfb_expect(p, now, hz);
  p->exp = e;
  if (missed || !st_ok) p->dis_since = CC_NEVER; /* no evidence between, or none now */
  if (!st_ok) return false;
  if (p->susp && (e == CC_PFBL_BELOW || !ac_fail || now - p->t_ret >= CC_PFB_RET_SUSPEND_MAX_MS))
    p->susp = false;
  if (!p->susp && !p->lost && (e == CC_PFBL_BELOW || (ac_fail && !pfb_ok && e != CC_PFBL_ABOVE)))
    p->lost = true;
  if (p->fault) return false;
  if (p->susp || e == CC_PFBL_NONE || (e == CC_PFBL_ABOVE) == pfb_ok) {
    p->dis_since = CC_NEVER;
    return false;
  }
  if (p->dis_since == CC_NEVER) {
    p->dis_since = now;
    return false;
  }
  if (now - p->dis_since > CC_PFB_XCHECK_MAX_MS) {
    p->fault = true;
    return true;
  }
  return false;
}
