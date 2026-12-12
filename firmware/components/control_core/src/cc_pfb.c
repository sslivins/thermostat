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
  if (!h->vac_ok || !isfinite(h->vac_pk)) {
    runs_reset(p);
    return;
  }
  const cc_ms_t t0 = h->t_end - cc_pfb_half_ms(hz);
  switch (cc_pfb_level_of_peak(h->vac_pk)) {
    case CC_PFBL_ABOVE:
      p->below_t0 = CC_NEVER;
      if (p->above_t0 == CC_NEVER) p->above_t0 = t0;
      if (p->lost) {
        /* AC return (HU12): the first CH0 sample above the band after a
         * loss, by that sample's own timestamp (round 7 #1; cc_half_t
         * t_first_above). A missing stamp (the qualifying sample was
         * unstamped) or an implausible one (outside this half, allowing for
         * the 1 ms rounding of t_end) falls back to t_end + 1, later than
         * any sample of the half: the suspension then ends no earlier than
         * the bound from the true return (never a comparison too soon). */
        p->lost = false;
        p->susp = true;
        const bool ts_ok = h->t_first_above != CC_NEVER && h->t_first_above <= h->t_end + 1 &&
                           h->t_first_above >= h->t_end - cc_pfb_half_ms(hz) - 1;
        p->t_ret = ts_ok ? h->t_first_above : h->t_end + 1;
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
  /* Round 6 #5: one skipped poll (a 20 ms gap) is a missed poll: the
   * agreement that poll could have read is unknown, so the dwell restarts */
  const bool missed = p->last_poll != CC_NEVER && now - p->last_poll > CC_PFB_POLL_MISSED_MS;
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
