/*
 * Degraded UI and radio rules: interface-contract §11b DU1, DU2, DU3, DU5,
 * DU8, DU9 and §11 FW-TX1 (v0.8l, hw/g2a-parts @ f62f5a9). Pure: no HAL,
 * no clock of its own. firmware/docs/control-spec.md §4 restates them.
 *
 * - Session (DU1/DU2): screen awake and the measured CH13 V_STORE <= V_RES;
 *   one level per session, ends only when the screen sleeps. While active
 *   the board holds CHG_INH and UI_CHG_INH, fixes the backlight at
 *   CC_BL_DEG_MA and the control core admits no new call (cc_hu_in_t
 *   degraded).
 * - Wake (DU5, FW-L5-WAKE): from the branch enable; VBR_OK counts only from
 *   a completed poll <= 20 ms old with no read error since that enable.
 * - Radio window (DU3 FW-L5-RADIO, DU9 FW-L5-REP, FW-TX1): an admission
 *   check for each radio-active block before it starts, against the
 *   committed history. Every block that can share a sliding 200 ms window
 *   with the candidate is counted in full (conservative on airtime, exact on
 *   the block count and spacing).
 * - Re-arm (DU8, FW-L5-REARM; contract v0.8m CR-1 with r1-r3, frozen at
 *   hw/g2a-parts @ a171309): a BL_EN pulse once every CH1 V_bus sample
 *   (FW-VBUS-BURST) has stayed above CC_V_BUS_REARM (16.90 V) continuously
 *   for 100 ms while SHED is (possibly) set; LL_SHED read back at the next
 *   poll, and a SHED still set (or unread) restarts the 100 ms qualification
 *   (r1: one retry, then a persistent shed). r2: T_BL_MAX 800 ms from
 *   detection ends a backlight-on shed. r3: a 15 ms poll watchdog drives
 *   BL_EN low on a missed, invalid or stale status poll; SHED is never
 *   declared clear without a valid fresh read-back.
 */
#ifndef CC_DUI_H
#define CC_DUI_H

#include <stdbool.h>
#include <stdint.h>

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef int64_t cc_us_t;

#define CC_V_RES 1.06f      /* DU1: CH13 V_STORE (measured) */
#define CC_BUF_LOW_V 1.10f  /* DU5: CH13 threshold for the wake cases */
#define CC_BL_DEG_MA 11.8f  /* DU1: BL_DEG_MA, 45 cd/m2 */
#define CC_BL_DEG_CDM2 45

#define CC_WAKE_QUIET_MS 100   /* DU5: no BL_EN and no radio before */
#define CC_WAKE_RADIO_MS 110   /* DU5 (2): radio-release timer */
#define CC_WAKE_CAP_MS 150     /* DU5 (3): timeout / cap */
#define CC_WAKE_FRESH_MS 20    /* DU5: a VBR_OK sample is valid <= 20 ms after its poll */

#define CC_RW_WIN_US 200000    /* DU3 / FW-TX1 sliding window */
#define CC_RW_TOTAL_US 10000   /* DU3: <= 10 ms radio-active per window */
#define CC_RW_MAX_BLOCKS 2     /* DU3 */
#define CC_RW_SPACING_US 50000 /* DU3: block starts >= 50 ms apart */
#define CC_RW_BLOCK_US 5000    /* DU3: each block <= 5 ms ... */
#define CC_RW_LONG_US 6000     /* ... except one single PPDU <= 6 ms per window (H-L5c interim) */
#define CC_RW_REP_US 5000      /* DU9: one 5 ms block ... */
#define CC_RW_REP_PERIOD_US 400000 /* ... per 400 ms */
#define CC_TX1_MAX_US 10000    /* FW-TX1: TX airtime <= 5 % of 200 ms */
#define CC_TX1_U90_GUARD_US 5000 /* FW-TX1: U90 enable not within +-5 ms of TX */
#define CC_RW_N 32             /* history depth; a full in-window history refuses */

#define CC_REARM_LL_MS 100     /* DU8 (v0.8m CR-1): V_bus > CC_V_BUS_REARM for 100 ms */
/* DU8: the longest interval between two CH1 samples that still counts as
 * continuous: one FW-VBUS-BURST valley window (100 ms) plus the Q-FW-54
 * missed-poll allowance (15 ms). Firmware choice (control-spec.md §4 DU8). */
#define CC_REARM_SAMPLE_GAP_MS 115
/* DU8 v0.8m-r1 (hw/g2a-parts @ a51c386): N_R = 1 retry per shed with the
 * backlight on; then a persistent shed, with attempts at most once per 1 s */
#define CC_REARM_N_R 1
#define CC_REARM_PERSIST_MS 1000
/* DU8 v0.8m-r2 (hw/g2a-parts @ 791a50a, frozen in r3 @ a171309): absolute
 * backlight-on deadline from shed detection (the first valid fresh poll
 * reading LL_SHED = 1) */
#define CC_T_BL_MAX_MS 800
/* DU8 v0.8m-r3 (hw/g2a-parts @ a171309): poll watchdog. Every valid 165
 * status poll re-arms it for 15 ms (Q-FW-54); no valid poll for > 15 ms
 * drives BL_EN low (fail-dark). */
#define CC_POLL_WD_MS 15
/* DU8: the pulse within 150 ms of the end of the 100 ms qualification (the
 * v0.8m per-shed sum 43 + 80 + 100 + 150 = 373 ms adds them in sequence) */
#define CC_REARM_DEADLINE_MS 150

/* ---- DU1 / DU2 session ---- */
typedef struct {
  bool active;
} cc_dsess_t;
/* store_ok: the CH13 reading is a valid conversion. An invalid reading does
 * not start a session (control-spec.md §4.1). Returns the session state. */
bool cc_dsess_step(cc_dsess_t *s, bool awake, bool store_ok, float v_store);

/* ---- DU5 wake ---- */
typedef struct {
  bool active, store_low;
  cc_ms_t t_en;
  bool have_poll, poll_v; /* poll_v: the poll read without error and VBR_OK = 1 */
  cc_ms_t poll_t;
  bool radio, bl_en, ui_br_not_ready;
} cc_wake_t;
/* A branch enable (each wake; an MCU reset restarts from the next enable).
 * No VBR_OK value survives it. A store reading that is not valid counts as
 * below BUF_LOW. */
void cc_wake_begin(cc_wake_t *w, cc_ms_t t_en, bool store_ok, float v_store);
/* A completed 10 ms 165 poll at t_poll. */
void cc_wake_poll(cc_wake_t *w, cc_ms_t t_poll, bool read_ok, bool vbr_ok);
/* Evaluate at now (every poll and at the 110 ms timer). */
void cc_wake_eval(cc_wake_t *w, cc_ms_t now);

/* ---- DU3 / DU9 / FW-TX1 radio window ---- */
typedef enum {
  CC_RW_OK = 0,
  CC_RW_TX_DUTY, /* FW-TX1 */
  CC_RW_TOTAL,   /* DU3 10 ms */
  CC_RW_BLOCKS,  /* DU3 2 blocks */
  CC_RW_SPACING, /* DU3 50 ms */
  CC_RW_LONG,    /* DU3 5 ms / one 6 ms PPDU */
  CC_RW_REP,     /* DU9 */
  CC_RW_FULL,    /* history full inside the window */
  CC_RW_ORDER,   /* the candidate starts before a committed block ends */
  CC_RW_U90,     /* FW-TX1: TX within +-5 ms of the U90 enable */
} cc_rw_verdict_t;
typedef struct {
  cc_us_t t;
  uint32_t d;
  bool tx;
} cc_rw_blk_t;
typedef struct {
  cc_rw_blk_t b[CC_RW_N];
  uint8_t n, head; /* head: index of the oldest */
  bool u90_set;     /* a U90 enable has been committed */
  cc_us_t u90_at;   /* the latest U90 enable */
} cc_rw_t;
void cc_rw_init(cc_rw_t *r);
/* A radio-active block [t, t + d) (TX, RX, scan or beacon listen; tx: it
 * transmits). degraded: a DU1 session is active (DU3 applies); after_shed:
 * a shed occurred in this session (DU9). single_ppdu: the block is one
 * PPDU (the only form that may exceed 5 ms). */
cc_rw_verdict_t cc_rw_check(const cc_rw_t *r, cc_us_t t, uint32_t d_us, bool tx, bool single_ppdu, bool degraded,
                            bool after_shed);
void cc_rw_commit(cc_rw_t *r, cc_us_t t, uint32_t d_us, bool tx);
/* FW-TX1 (contract §11 line cap): the U90 branch enable is not within +-5 ms
 * of TX, in every mode. cc_rw_u90_check: may U90 be enabled at t (no
 * committed TX block within 5 ms of t)? cc_rw_u90_commit records the enable;
 * cc_rw_check then refuses a TX block within 5 ms of it (CC_RW_U90). */
bool cc_rw_u90_check(const cc_rw_t *r, cc_us_t t);
void cc_rw_u90_commit(cc_rw_t *r, cc_us_t t);

/* ---- DU8 re-arm ---- */
typedef struct {
  cc_ms_t run_since; /* first sample of the current above-CC_V_BUS_REARM run; CC_NEVER: none */
  cc_ms_t last_v;    /* the latest valid sample of the run */
  bool rb_pending;   /* a pulse was issued: LL_SHED is read back at the next poll */
  bool rb_dark;      /* round 10 #1: that pulse was a dark attempt (BL_EN was low: a BL_EN high pulse) */
  unsigned pulses;   /* pulses issued */
  unsigned retries;  /* read-backs that found SHED still set (or unread): qualification restarted */
  unsigned late;     /* pulses issued more than CC_REARM_DEADLINE_MS after their qualification end */
  cc_ms_t last_pulse;
  cc_ms_t att_ref;     /* persistent attempts: the 1 s counts from here (last pulse, or the T_BL_MAX entry) */
  cc_ms_t shed_since;  /* r2: detection of the backlight-on shed; CC_NEVER: none (no shed, dark or persistent) */
  cc_ms_t last_ok;     /* r3: the latest valid status poll (arms the poll watchdog); CC_NEVER: disarmed */
  unsigned shed_retries; /* retries in the current shed (v0.8m-r1: at most CC_REARM_N_R) */
  bool shed_active;  /* r3: SHED is (possibly) set: detected, or a watchdog expiry. Cleared only by a valid
                      * fresh read-back of SHED = 0 */
  bool persist;      /* persistent shed (v0.8m-r1): UI_SHED_PERSIST to HA, the screen sleeps */
  bool bl_en;        /* the BL_EN level between pulses: false in a persistent shed and after a watchdog expiry */
  unsigned persist_events; /* persistent sheds entered (each an HA UI_SHED_PERSIST report) */
  unsigned deadlines;  /* r2: backlight-on sheds ended by T_BL_MAX */
  unsigned wd_events;  /* r3: poll-watchdog expiries (BL_EN driven low, no pulse) */
  bool pulse_req;      /* round 11 #3: a pulse was requested at the last poll and not yet executed */
  bool req_late;       /* that request is late (counted in `late` only if executed) */
  cc_ms_t req_at;      /* that request's poll time */
  unsigned unexec;     /* round 11 #3: requests dropped unexecuted (not admitted, or superseded) */
} cc_rearm_t;
void cc_rearm_init(cc_rearm_t *a);
/* One 10 ms poll (control-spec.md §4 DU8). v_new: a CH1 sample arrived since
 * the previous poll (a FW-VBUS-BURST burst, or a per-poll valley); v_valid /
 * v_min: its validity and its minimum. st_ok/shed: this poll's 165 LL_SHED.
 * - Any valid sample at or below CC_V_BUS_REARM, or an invalid one, ends the
 *   run; so does no valid sample for more than CC_REARM_SAMPLE_GAP_MS.
 * - The 100 ms is bracketed by samples: a pulse needs a valid above sample at
 *   least CC_REARM_LL_MS after the run's first one, and LL_SHED read set.
 * - One pulse, then LL_SHED is read back at the next poll. Still set, or the
 *   read failed: the qualification restarts (retries++). Cleared: done.
 * - v0.8m-r1: one retry per shed (CC_REARM_N_R). A read-back still set (or
 *   unread) after the retry enters a persistent shed: bl_en = false (BL_EN
 *   held low, boost off), persist set (board: UI_SHED_PERSIST to HA, the
 *   screen sleeps, the session ends). Attempts continue, each still needing
 *   the 100 ms qualification, at most once per CC_REARM_PERSIST_MS after the
 *   previous pulse, and bl_en returns true only on a read-back of SHED = 0.
 * - v0.8m-r2: T_BL_MAX (CC_T_BL_MAX_MS) from shed detection (the first poll
 *   with a valid LL_SHED = 1), not extended by qualification restarts or the
 *   retry. At the deadline no new pulse: BL_EN low and the persistent path
 *   (bl_en false, UI_SHED_PERSIST, first attempt >= 1 s later), unless the
 *   latest read-back is valid, fresh, after the last pulse and SHED = 0. A
 *   poll at the deadline takes its read-back first (0 ms old); the deadline
 *   timer (cc_rearm_deadline_tick) counts a pending read-back as SHED = 1.
 * - v0.8m-r3: SHED is never declared clear without a valid fresh read-back:
 *   once detected (or after a watchdog expiry) only the post-pulse read-back
 *   of SHED = 0 clears it; a SHED = 0 at any other poll does not, and the
 *   attempts continue whatever the polls read.
 * - v0.8m-r3 poll watchdog: a valid poll (st_ok) re-arms it; a poll more
 *   than CC_POLL_WD_MS after the last valid one applies the expiry first
 *   (backstop for a late ISR). Expiry: BL_EN low, no pulse, SHED possibly
 *   set, a pending read-back counts as SHED = 1, the qualification restarts.
 *   BL_EN returns only by qualification, pulse (BL_EN high) and a valid fresh
 *   read-back of SHED = 0. Round 10 #1: every failed read-back (SHED = 1,
 *   invalid, missing or stale, on any path) is accounted once: a dark attempt
 *   (BL_EN low at the pulse) or the used-up retry enters the persistent path
 *   once (one UI_SHED_PERSIST), the next attempt >= 1 s after that pulse; an
 *   expiry with nothing pending is not persistent.
 * Returns true when DU8 requests a pulse at this poll (round 11 #3: a
 * request, not yet a pulse). The board then, under the same lock and before
 * releasing it: asks cc_du_pulse_admit; if admitted, issues one pulse of
 * polarity cc_du_pulse_high (<= 20 us; EN gap <= 1 ms) and calls
 * cc_rearm_pulse_done(a, high). Only an executed pulse makes the next poll a
 * read-back; a request not executed is dropped at the next step or timer
 * event (`unexec`). A pulse more than CC_REARM_DEADLINE_MS after the
 * qualification end (run start + CC_REARM_LL_MS) is still issued (SHED stays set otherwise) but counted late (HA log). */
bool cc_rearm_step(cc_rearm_t *a, cc_ms_t now, bool v_new, bool v_valid, float v_min, bool st_ok, bool shed);
/* Round 11 #3: the board executed the pulse requested by the last
 * cc_rearm_step (high: a BL_EN high pulse from a low steady level, a dark
 * attempt). Returns false (and changes nothing) with no request pending. */
bool cc_rearm_pulse_done(cc_rearm_t *a, bool high);
/* r3 poll-watchdog ISR hook (pure logic). The board port runs a hardware
 * timer (IRAM ISR) re-armed for CC_POLL_WD_MS at every valid poll (due time
 * cc_rearm_wd_due). The ISR calls this under the same lock as cc_rearm_step;
 * when it returns true it writes the BL_EN GPIO = cc_du_bl_en() in the ISR
 * itself (no task hop, no pulse). When it returns false (a stale call: the
 * timer was re-armed by a valid poll) it must not touch the GPIO.
 * Round 10 #2: both timer hooks apply every elapsed DU8 event (watchdog due
 * <= now, T_BL_MAX due <= now) in due-time order, deadline first on a tie,
 * and return true if any was applied. */
bool cc_rearm_wd_isr(cc_rearm_t *a, cc_ms_t now);
cc_ms_t cc_rearm_wd_due(const cc_rearm_t *a); /* CC_NEVER: disarmed */
/* r2 deadline timer hook: the board arms a one-shot at cc_rearm_deadline_due
 * so the deadline does not wait for the next poll; same contract as
 * cc_rearm_wd_isr. */
bool cc_rearm_deadline_tick(cc_rearm_t *a, cc_ms_t now);
cc_ms_t cc_rearm_deadline_due(const cc_rearm_t *a); /* CC_NEVER: no backlight-on shed */
/* The BL_EN level DU8 allows: bl_en, and a valid status poll seen since reset
 * or the last watchdog expiry. Before the first valid poll the watchdog
 * cannot be armed, so BL_EN stays low (firmware's choice, control-spec.md §4
 * DU8-WD, Q-FW-62). Never read the raw cc_rearm_t.bl_en field (it is true at
 * init, before any valid poll). */
bool cc_rearm_bl_en(const cc_rearm_t *a);
/* Round 10 #3: the normative BL_EN output for the board port: DU5 (w->bl_en)
 * AND the gated DU8 level (cc_rearm_bl_en). Written at every poll, and in a
 * timer hook only when the hook returned true. */
bool cc_du_bl_en(const cc_wake_t *w, const cc_rearm_t *a);
/* Round 11 #3: pulse admission and polarity, separate from the steady level.
 * cc_du_pulse_admit: a request is pending and no DU5 wake is withholding
 * BL_EN (w->active && !w->bl_en: no pulse, firmware's choice Q-FW-65; the
 * port clears the wake (active = false) when the session ends, so the
 * persistent attempts with the screen asleep are admitted).
 * cc_du_pulse_high: the pulse polarity, the inverse of the steady level
 * cc_du_bl_en (a BL_EN low pulse from high, a high pulse from low). */
bool cc_du_pulse_admit(const cc_wake_t *w, const cc_rearm_t *a);
bool cc_du_pulse_high(const cc_wake_t *w, const cc_rearm_t *a);

#ifdef __cplusplus
}
#endif
#endif
