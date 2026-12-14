/*
 * R_S protection self-test schedule and outcome: interface-contract §12a
 * H-RS-ST (v0.8l, hw/g2a-parts @ f62f5a9; lead ruling Q-R6-1): "power-on and
 * periodic (period <= 24 h) test of the replica detector and the crowbar gate
 * path up to the gate drive, without firing into the line; on failure the
 * outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)".
 * firmware/docs/control-spec.md §6 restates it, with lead ruling Q-FW-58.
 *
 * The test itself (injection, gate-drive read-back, test-block element) is
 * the board port's and is still a Gate 2b hold; this module decides when a
 * test is due, whether outputs may be energised, and keeps a failure
 * durable. The board port ANDs cc_rsst_ok() into both §11c gates
 * (cc_core_in_t cell_admit and cell_keep), so a false ok opens existing
 * outputs and admits no new call.
 *
 *  - ok is false until the first pass after power-on (or reset), false while
 *    RS_SELFTEST_FAIL is latched, and false once CC_RSST_OPEN_MS (72 h) has
 *    passed since the last pass (Q-FW-58).
 *  - due: at power-on, then CC_RSST_SCHED_MS (23 h) after the last pass, and
 *    after a run that could not complete (aborted) every CC_RSST_RETRY_MS
 *    (60 s), or every CC_RSST_RETRY_OVD_MS (1 h) once overdue (Q-FW-58).
 *  - overdue (Q-FW-58): no pass for more than CC_RSST_PERIOD_MS (24 h) and no
 *    failure, e.g. the test was blocked. FAULT to HA (cc_rsst_overdue);
 *    outputs stay allowed until 72 h.
 *  - a failure latches RS_SELFTEST_FAIL (installer-visible, FAULT to HA). It
 *    is durable (round 9 #5): a flash record (CC_KEY_RSST, A/B with CRC) and
 *    an RTC-retained pending word (the Q-FW-53 pattern: SET before the flash
 *    write, CLEAR only after a read-back of the stored record confirms the
 *    failure). No automatic retest while latched.
 *  - the latch ends only on an installer clear followed by a fresh pass
 *    (Q-FW-58): cc_rsst_installer_clear() authorises one retest; its pass is
 *    written as a cleared record and the latch drops only once a read-back
 *    confirms it. A reset between the clear and the pass keeps the latch (the
 *    clear authorisation is not stored) and needs another installer clear.
 *  - boot (cc_rsst_boot): the latch is set if the stored record says failed,
 *    or is unreadable, has another schema or an invalid value, or either copy
 *    is torn (an interrupted write), or the retained RTC word is SET or
 *    corrupt. Both copies absent (first power-up, or a wiped partition) reads
 *    as no failure; the power-on test must still pass before any output.
 *    Disclosed window: a failure whose flash write fails or never lands and
 *    then a power loss (the RTC word does not survive it) before a retry
 *    lands; three consecutive write failures raise f_storage (HA). Q-FW-64(A)
 *    (control-spec.md §6): accepted as a conditional Gate 2b disposition.
 *  - round 11 #1: a FAIL always SETs the RTC word and requests a flash write
 *    (the cached `rec` is never trusted to skip either: an unconfirmed write
 *    makes it unknown). The RTC hooks (cc_hal_t rtc_rs_read/rtc_rs_write) are
 *    mandatory for an output-capable port: without them cc_rsst_ok is always
 *    false (fail closed, logged FAULT 82).
 */
#ifndef CC_RSST_H
#define CC_RSST_H

#include <stdbool.h>
#include <stdint.h>

#include "cc/cc_hal.h"
#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_RSST_PERIOD_MS (24LL * 3600 * 1000)   /* H-RS-ST: period <= 24 h; overdue after */
#define CC_RSST_OPEN_MS (72LL * 3600 * 1000)     /* Q-FW-58: outputs open after 72 h with no pass */
#define CC_RSST_SCHED_MS (23LL * 3600 * 1000)    /* firmware choice (Q-FW-58 accepted): 1 h margin */
#define CC_RSST_RETRY_MS (60LL * 1000)           /* firmware choice: after an aborted run */
#define CC_RSST_RETRY_OVD_MS (3600LL * 1000)     /* Q-FW-58: hourly retry once overdue */
#define CC_RSST_WFAIL_MAX 3                      /* the Q-FW-53 storage-fault count */
#define CC_RSST_SCHEMA 1
/* the RTC word values (cc_hal_t rtc_rs_read / rtc_rs_write) */
#define CC_RTC_RS_SET 0x52534631u   /* "RSF1" */
#define CC_RTC_RS_CLEAR 0x52534630u /* "RSF0" */

typedef enum { CC_RSST_PASS = 0, CC_RSST_FAIL, CC_RSST_ABORTED } cc_rsst_result_t;

typedef struct {
  uint8_t failed; /* 0 or 1; any other value reads as failed */
  uint8_t rsv[3];
} cc_rsst_rec_t;

typedef struct {
  bool passed;        /* a pass since boot (or since the installer-authorised retest) */
  cc_ms_t last_pass;
  cc_ms_t boot_at;
  bool failed;        /* RS_SELFTEST_FAIL latched */
  bool clear_auth;    /* an installer clear authorised one retest */
  bool clear_pass;    /* that retest passed: the cleared record is being written */
  bool running;
  cc_ms_t retry_at;   /* CC_NEVER: no aborted run pending */
  int8_t rec;         /* confirmed stored value: 0, 1, or -1 unknown / to be written */
  bool rtc_pending;   /* the RTC word is SET (failure not yet confirmed in flash) */
  uint8_t wfail;      /* consecutive unconfirmed writes */
  bool f_storage;     /* HA: the latch could not be stored */
  bool no_rtc;        /* round 11 #1: the port has no retained RTC word: cc_rsst_ok always false */
  bool deferred;      /* round 11b #2: a write is wanted but no flash window (lost/shutdown/hold) */
  uint32_t ndefer;    /* calls that deferred a wanted write (diagnostic, tests) */
} cc_rsst_t;

/* pure initial state (no stored failure, boot at 0) */
void cc_rsst_init(cc_rsst_t *s);
/* initial state from the stored record and the RTC word */
void cc_rsst_boot(cc_rsst_t *s, const cc_hal_t *hal, cc_ms_t now);
bool cc_rsst_due(const cc_rsst_t *s, cc_ms_t now);
void cc_rsst_start(cc_rsst_t *s);
/* ABORTED: the run could not complete (for example AC lost); not a failure.
 * FAIL (round 10 #5): latches at once (cc_rsst_ok false from this call, so
 * the outputs are inhibited at the next output step without waiting for
 * flash) and writes the RTC word SET synchronously, so a warm reset before
 * the record is stored still boots latched. */
void cc_rsst_result(cc_rsst_t *s, const cc_hal_t *hal, cc_ms_t now, cc_rsst_result_t r);
bool cc_rsst_ok(const cc_rsst_t *s, cc_ms_t now);
static inline bool cc_rsst_fault(const cc_rsst_t *s) { return s->failed; }
bool cc_rsst_overdue(const cc_rsst_t *s, cc_ms_t now);
/* installer clear: authorises one retest; the latch stays until it passes */
void cc_rsst_installer_clear(cc_rsst_t *s);
/* the board port calls this every control step, after the core step:
 * writes and confirms the record when it differs from the latch state
 * (retried each call). Round 11b #2 (lead ruling): flash_ok is
 * cc_core_flash_ok(core) — false in `lost`, `shutdown` and the Q-FW-45
 * hold, where no ordinary flash operation may start (CS §3.3). Then no
 * write is started: a pending FAIL keeps the RTC word SET (it is set here
 * too if it is not) and the write is deferred (`deferred`) to the next
 * call with flash_ok, i.e. the AC return; a warm reset first boots latched
 * from the RTC word and writes from there. */
void cc_rsst_persist(cc_rsst_t *s, const cc_hal_t *hal, bool flash_ok);

#ifdef __cplusplus
}
#endif
#endif