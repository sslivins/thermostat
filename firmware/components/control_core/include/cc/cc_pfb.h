/*
 * PFB_OK cross-check monitor (lead rulings Q-FW-49/51/52; interface-contract
 * §11c HU12 on hw/g2a-parts @ 7ad13eb, plus the round-8 poll alignment,
 * #3 7645172253). Pure: no HAL, no clock of its own.
 *
 * Two inputs:
 *  - every half-cycle the sampler produces (cc_half_t, the same record the
 *    board pushes into cc_sense), through cc_pfb_half();
 *  - a 10 ms poll (cc_pfb_poll) with that poll's status read: AC_FAIL and
 *    the PFB_OK GPIO.
 *
 * Qualification (runs continuously, including during the return
 * suspension): a run of consecutive half-cycles whose CH0-measured V_AC peak
 * (cc_half_t vac_pk = 22 x max CH0 + 1.475 V, round 7 #1)
 * is > CC_PFB_BAND_HI_VPK forms the expectation ABOVE (PFB_OK = 1) once it
 * spans >= CC_PFB_ABOVE_RUN_MS; a run < CC_PFB_BAND_LO_VPK forms BELOW
 * (PFB_OK = 0) once it spans >= CC_PFB_BELOW_RUN_MS. A run spans from the
 * start of its first half-cycle (t_end - one half period, rounded down) to
 * the end of its latest. A run never carries across an in-band half, an
 * invalid half (vac_ok = 0 or a non-finite peak), a missing half (gap
 * > 1.5 half periods), an out-of-order half, or the other side. With no
 * half-cycle delivered within one half period plus one poll there is no
 * expectation.
 *
 * AC return = the time of the first CH0 sample above the band (cc_half_t
 * t_first_above: that sample's own stamp, round 7 #1) in the first half above it after a loss (a loss is BELOW
 * formed, or AC_FAIL and PFB_OK both reading lost without ABOVE). From it
 * the comparison is suspended until the first poll at which AC_FAIL reads
 * clear, or the first poll at or after return + CC_PFB_RET_SUSPEND_MAX_MS,
 * or BELOW forming again (a loss is never suspended); the comparison runs
 * from that same poll.
 *
 * Mismatch dwell: starts at the first poll that compares, has an
 * expectation and reads PFB_OK disagreeing with it; resets on an agreeing
 * poll, a lapsed expectation, a failed status read or a missed poll (more
 * than 1.5 poll periods since the last: one skipped poll, round 6 #5); the fault is raised at the first
 * poll with elapsed > CC_PFB_XCHECK_MAX_MS (110 ms after the dwell start on
 * the 10 ms grid). So every latch rests on >= 11 consecutive polled
 * disagreements.
 */
#ifndef CC_PFB_H
#define CC_PFB_H

#include "cc/cc_sense.h"
#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_PFB_ABOVE_RUN_MS 55 /* HU12: every half > 10.31 V for >= 55 ms expects PFB_OK = 1 */
#define CC_PFB_BELOW_RUN_MS 63 /* HU12: every half < 7.84 V for >= 63 ms expects PFB_OK = 0 */
#define CC_PFB_POLL_MS CC_TICK10_MS
/* a poll later than this after the previous one means one was skipped
 * (round 6 #5: 1.5 poll periods; tolerates < 5 ms of scheduling jitter) */
#define CC_PFB_POLL_MISSED_MS (CC_PFB_POLL_MS + CC_PFB_POLL_MS / 2)

typedef struct {
  cc_ms_t last_half;          /* t_end of the last half-cycle delivered (CC_NEVER: none) */
  cc_ms_t above_t0, below_t0; /* start of the current run (CC_NEVER: no run) */
  bool lost;                  /* a loss was seen and no return yet */
  bool susp;                  /* comparison suspended since t_ret */
  cc_ms_t t_ret;
  cc_ms_t last_poll;
  cc_ms_t dis_since;          /* mismatch dwell start (CC_NEVER: none) */
  cc_pfb_lvl_t exp;           /* expectation at the last poll (diagnostic) */
  bool fault;                 /* latched; cleared only by cc_pfb_clear */
} cc_pfb_t;

static inline cc_ms_t cc_pfb_half_ms(uint16_t hz) { return hz == 50 ? 10 : 8; } /* floor(500/hz) */
/* a later half more than this after the last one means one went missing */
static inline cc_ms_t cc_pfb_gap_max_ms(uint16_t hz) { return hz == 50 ? 15 : 12; } /* floor(750/hz) */
/* the last half is too old to carry an expectation */
static inline cc_ms_t cc_pfb_stale_ms(uint16_t hz) { return cc_pfb_half_ms(hz) + 1 + CC_PFB_POLL_MS; }

/* the level one peak implies (the dead band is NONE) */
static inline cc_pfb_lvl_t cc_pfb_level_of_peak(float vpk) {
  return vpk > CC_PFB_BAND_HI_VPK ? CC_PFBL_ABOVE : vpk < CC_PFB_BAND_LO_VPK ? CC_PFBL_BELOW : CC_PFBL_NONE;
}

void cc_pfb_init(cc_pfb_t *p);
/* Installer clear: the fault and the dwell are cleared; qualification and the
 * loss/return state continue. */
void cc_pfb_clear(cc_pfb_t *p);
/* Every half-cycle the sampler produced, in order. */
void cc_pfb_half(cc_pfb_t *p, const cc_half_t *h, uint16_t hz);
/* The expectation at `now` from the delivered halves. */
cc_pfb_lvl_t cc_pfb_expect(const cc_pfb_t *p, cc_ms_t now, uint16_t hz);
/* One 10 ms poll. st_ok: the status read succeeded (ac_fail and pfb_ok are
 * meaningful only then). Returns true at the poll that raises the fault. */
bool cc_pfb_poll(cc_pfb_t *p, cc_ms_t now, uint16_t hz, bool st_ok, bool ac_fail, bool pfb_ok);

#ifdef __cplusplus
}
#endif
#endif
