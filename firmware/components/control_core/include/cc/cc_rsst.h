/*
 * R_S protection self-test schedule and outcome: interface-contract §12a
 * H-RS-ST (v0.8l, hw/g2a-parts @ f62f5a9; lead ruling Q-R6-1): "power-on and
 * periodic (period <= 24 h) test of the replica detector and the crowbar gate
 * path up to the gate drive, without firing into the line; on failure the
 * outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)".
 * firmware/docs/control-spec.md §6 restates it. Pure: no HAL, no clock.
 *
 * The test itself (injection, gate-drive read-back, test-block element) is
 * the board port's and is still a Gate 2b hold; this module decides when a
 * test is due and whether outputs may be energised:
 *  - ok is false until the first pass after power-on, false from a failure,
 *    and false once CC_RSST_PERIOD_MS has passed since the last pass (an
 *    overdue test never extends the exposure). The board port ANDs ok into
 *    both §11c gates (cc_core_in_t cell_admit and cell_keep), so a false ok
 *    opens existing outputs and admits no new call.
 *  - due: at power-on, then CC_RSST_SCHED_MS after the last pass (1 h ahead
 *    of the 24 h bound for a retry), and every CC_RSST_RETRY_MS after a run
 *    that could not complete (aborted), until a pass or a failure.
 *  - a failure latches RS_SELFTEST_FAIL (installer-visible); no automatic
 *    retest (Q-FW-58). cc_rsst_installer_clear() re-arms the power-on test.
 */
#ifndef CC_RSST_H
#define CC_RSST_H

#include <stdbool.h>

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_RSST_PERIOD_MS (24LL * 3600 * 1000) /* H-RS-ST: period <= 24 h */
#define CC_RSST_SCHED_MS (23LL * 3600 * 1000)  /* firmware choice: 1 h of retry margin */
#define CC_RSST_RETRY_MS (60LL * 1000)         /* firmware choice: after an aborted run */

typedef enum { CC_RSST_PASS = 0, CC_RSST_FAIL, CC_RSST_ABORTED } cc_rsst_result_t;

typedef struct {
  bool passed;        /* a pass since power-on (or since the installer clear) */
  cc_ms_t last_pass;
  bool failed;        /* RS_SELFTEST_FAIL latched */
  bool running;
  cc_ms_t retry_at;   /* CC_NEVER: no aborted run pending */
} cc_rsst_t;

void cc_rsst_init(cc_rsst_t *s);
bool cc_rsst_due(const cc_rsst_t *s, cc_ms_t now);
void cc_rsst_start(cc_rsst_t *s);
/* ABORTED: the run could not complete (for example AC lost); not a failure. */
void cc_rsst_result(cc_rsst_t *s, cc_ms_t now, cc_rsst_result_t r);
bool cc_rsst_ok(const cc_rsst_t *s, cc_ms_t now);
static inline bool cc_rsst_fault(const cc_rsst_t *s) { return s->failed; }
void cc_rsst_installer_clear(cc_rsst_t *s);

#ifdef __cplusplus
}
#endif
#endif
