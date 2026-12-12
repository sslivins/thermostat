/*
 * Hold-up cell readiness: interface-contract §11c HU1-HU11, HU13, HU14
 * (v0.8l, hw/g2a-parts @ f62f5a9). Pure: no HAL, no clock of its own.
 * firmware/docs/control-spec.md §3 restates the rules this implements.
 *
 * One call per 10 ms poll (cc_hu_step) with that poll's 165 status read
 * (MODE, LL_SHED) and its ADS7953 scan (CH10 V_CELL, CH2 V_SUP, in cell
 * volts). The module owns the CHG_INH command and reports three levels to
 * the control core:
 *  - admit: a new call may be admitted (READY, a valid HU5 cross-check,
 *    no degraded-awake session: HU3, HU9/DU2);
 *  - keep:  existing outputs may stay (false from an HU4/HU6/HU7/HU13
 *    open until the next READY, HU14);
 *  - cause: the HU14 installer-visible HA cause (XC_*, RESET), cleared on
 *    READY.
 *
 * States: NOT_READY (boot, HU1) and READY; degraded-awake is an input
 * overlay (HU9). Sequences (firmware choices, inside the contract bounds,
 * control-spec.md §3.3):
 *  - cross-check (HU5): CHG_INH released and LL_SHED clear for
 *    CC_HU_XC_SETTLE_MS, MODE = 0 for >= 100 ms, a scan pair <= 1 ms apart,
 *    |V_CELL - V_SUP| <= 60 mV with both in range. One retry >= 100 ms
 *    later; two failed attempts are a failed refresh (HU13 (d)).
 *  - admission (HU3): CHG_INH asserted >= 400 ms, then 3 consecutive valid
 *    samples >= 2.420 V -> READY. A lower valid sample ends the attempt;
 *    the next starts CC_HU_RETRY_MS later.
 *  - availability (HU10): while READY an admission-type sample at most
 *    CC_HU_AVAIL_PERIOD_MS after the previous one; below 2.420 V ->
 *    NOT_READY (existing calls follow HU4).
 */
#ifndef CC_HOLDUP_H
#define CC_HOLDUP_H

#include <stdbool.h>
#include <stdint.h>

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_HU_MODE_SETTLE_MS 100   /* HU2: valid only after MODE = 0 for >= 100 ms */
#define CC_HU_ADMIT_DWELL_MS 400   /* HU3: CHG_INH asserted >= 400 ms */
#define CC_HU_ADMIT_N 3            /* HU3: 3 admission samples */
#define CC_HU_READY_V 2.420f       /* HU3 */
#define CC_HU_RUN_FLOOR_V 2.338f   /* HU4 */
#define CC_HU_RANGE_MAX_V 2.63f    /* HU6: valid 0-2.63 V */
#define CC_HU_XC_MAX_DV 0.060f     /* HU5 */
#define CC_HU_XC_PAIR_MAX_US 1000  /* HU5: CH10 and CH2 <= 1 ms apart */
#define CC_HU_XC_RETRY_GAP_MS 100  /* firmware choice: retry >= 100 ms after a failed attempt */
#define CC_HU_XC_RETRY_MAX_MS 1000 /* HU5: one retry within <= 1 s */
#define CC_HU_XC_SETTLE_MS 100     /* firmware choice: Q_CELL closed this long before a pair */
#define CC_HU_XC_AGE_MS 600000     /* HU5 (b) */
#define CC_HU_XC_DEADLINE_MS 10000 /* HU13: origin + 10 s */
#define CC_HU_STALE_MS 10000       /* HU6: no valid sample > 10 s with MODE = 0 */
#define CC_HU_AVAIL_PERIOD_MS 10000 /* HU10: every <= 10 s while READY */
/* HU10 schedule: the next availability dwell starts this long after the
 * previous sample, so the sample lands at <= 9.4 s nominal, leaving 600 ms
 * for a cross-check refresh that takes priority (control-spec.md §3.3). */
#define CC_HU_AVAIL_START_MS 9000
#define CC_HU_RETRY_MS 10000       /* HU14: retry every <= 10 s with MODE = 0 */

/* HU11 low-line CHG_INH (100 ms CH1 valleys, FW-VBUS-BURST) */
#define CC_LL_ENTER_V 17.0f
#define CC_LL_ENTER_MS 1000
#define CC_LL_EXIT_V 17.4f
#define CC_LL_EXIT_MS 10000

typedef enum { CC_HU_NOT_READY = 0, CC_HU_READY } cc_hu_state_t;
typedef enum {
  CC_XC_NONE = 0,
  CC_XC_EXPIRED,     /* HU13 (a)-(c): no valid cross-check by origin + 10 s */
  CC_XC_FAIL,        /* HU13 (d): failed refresh */
  CC_XC_BLOCKED_INH, /* HU13 (e): CHG_INH held (degraded-awake / low-line) or LL_SHED blocked it */
  CC_XC_RESET,       /* HU13 (f): reset */
} cc_xc_cause_t;
/* why existing outputs were opened (diagnostic; the HA cause is cc_xc_cause_t) */
typedef enum {
  CC_HU_OPEN_NONE = 0,
  CC_HU_OPEN_FLOOR = 4, /* HU4: running sample < 2.338 V */
  CC_HU_OPEN_RANGE = 6, /* HU6: range-INVALID */
  CC_HU_OPEN_STALE = 60,/* HU6: no valid sample > 10 s with MODE = 0 */
  CC_HU_OPEN_MODE = 7,  /* HU7: second MODE = 1 episode before a valid sample */
  CC_HU_OPEN_XC = 13,   /* HU13 */
} cc_hu_open_t;

typedef enum { CC_HU_PH_CHARGE = 0, CC_HU_PH_ADMIT, CC_HU_PH_AVAIL } cc_hu_phase_t;

typedef struct {
  cc_ms_t now;
  bool st_ok;          /* the 165 status read succeeded (mode, shed meaningful) */
  bool mode;           /* MODE (165 byte 1 bit 4): hold-up boost on the cell */
  bool shed;           /* LL_SHED (165 byte 1 bit 3): Q_CELL held open by hardware */
  bool scan_ok;        /* an ADS7953 scan with CH10 and CH2 completed this poll */
  float v_cell, v_sup; /* CH10 and CH2, in cell volts */
  uint32_t pair_dt_us; /* |t(CH10) - t(CH2)| in that scan */
  bool degraded;       /* DU1 degraded-awake session (HU9) */
  bool low_line;       /* HU11 output (cc_ll_step) */
} cc_hu_in_t;

typedef struct {
  cc_hu_state_t state;
  cc_hu_phase_t phase;
  bool chg_inh;        /* the command (true = inhibited, Q_CELL open) */
  cc_ms_t inh_at;      /* time of the last command change */
  cc_ms_t qc_closed_since; /* released and no shed since (CC_NEVER: not) */
  bool mode_prev;      /* MODE at the last successful status read */
  cc_ms_t mode0_since; /* MODE = 0 since (CC_NEVER: MODE = 1 or unknown) */
  cc_ms_t m1_at;       /* last read showing MODE = 1 (boot: init time) */
  bool episode_seen;   /* a MODE = 1 episode has ended since boot */
  bool valid_since_ep; /* a valid sample since the last episode */
  cc_ms_t last_valid;  /* last valid sample (CC_NEVER: none) */
  /* HU5 */
  bool xc_valid;
  cc_ms_t xc_at;
  cc_ms_t origin;      /* HU13 origin (CC_NEVER: none) */
  uint8_t xc_fails;    /* attempts failed in the current refresh */
  cc_ms_t xc_fail_at;
  cc_ms_t xc_retry_at; /* HU14: no new attempt before (CC_NEVER: any time) */
  /* HU3 / HU10 */
  uint8_t admit_n;
  cc_ms_t admit_retry_at;
  cc_ms_t avail_at;    /* last availability sample (READY) */
  /* outputs */
  bool keep;
  cc_xc_cause_t cause;
  cc_hu_open_t open_rule;
  uint32_t opens;      /* count of open events (diagnostic) */
} cc_hu_t;

typedef struct {
  bool ready, admit, keep, chg_inh;
  cc_xc_cause_t cause;
} cc_hu_out_t;

/* Boot / reset (HU1, HU13 (f)): NOT_READY, CHG_INH inhibited, no cross-check,
 * cause RESET until the first READY. */
void cc_hu_init(cc_hu_t *h, cc_ms_t now);
/* One 10 ms poll. */
void cc_hu_step(cc_hu_t *h, const cc_hu_in_t *in, cc_hu_out_t *out);

typedef struct {
  bool low;
  cc_ms_t below_since, above_since; /* CC_NEVER: no run */
} cc_ll_t;
void cc_ll_init(cc_ll_t *l);
/* One CH1 100 ms valley (FW-VBUS-BURST). An invalid valley ends both runs
 * and keeps the state. Returns the HU11 low-line state. */
bool cc_ll_step(cc_ll_t *l, cc_ms_t t, bool valley_ok, float valley);

#ifdef __cplusplus
}
#endif
#endif
