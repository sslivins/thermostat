/*
 * Boot watchdog/ARM proof (§5.5 step 4; power v7.5/v7.6 §5.6), kick policy
 * (§1.3) and last_reset attribution (§1.3 item 2).
 */
#ifndef CC_WDPROOF_H
#define CC_WDPROOF_H

#include "cc/cc_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_WD_FIRST_KICK_MIN_MS 1200
#define CC_WD_FIRST_KICK_MAX_MS 1300
#define CC_WD_SPACING_MIN_MS 950
#define CC_WD_SPACING_TARGET_MS 1000
#define CC_WD_SPACING_MAX_MS 1300
#define CC_WD_FLAG_COMMIT_MAX_MS 1200
#define CC_WD_SELFTEST_ALIVE_MS 2500
#define CC_WD_MAX_ATTEMPTS 3
#define CC_WD_AC_WAIT_MAX_MS 10000 /* Q-FW-11: AC_FAIL still 1 after 10 s -> failed attempt + F_AC_SENSE */

struct cc_kick; /* kick policy, below */

typedef enum {
  CC_LR_POWER_ON = 0,
  CC_LR_AC_LOSS,
  CC_LR_WATCHDOG_TEST,
  CC_LR_SAFETY_WATCHDOG,
  CC_LR_PANIC,
  CC_LR_TASK_WDT,
  CC_LR_BROWNOUT,
  CC_LR_OTA,
  CC_LR_USER,
  CC_LR_UNEXPLAINED,
  CC_LR_SOFTWARE /* test images only */
} cc_last_reset_t;

typedef enum {
  CC_WDF_NONE = 0,
  CC_WDF_SELFTEST, /* F_WDT_SELFTEST */
  CC_WDF_ARM_STUCK, /* F_ARM_STUCK */
  CC_WDF_LATCH,    /* F_WDT_LATCH */
  CC_WDF_AC_SENSE, /* F_AC_SENSE: GAP not 1 at a cold boot, or AC_FAIL stuck 1 for 10 s (Q-FW-11) */
  CC_WDF_NVS       /* E8: attempts or flag could not be written */
} cc_wdf_t;

typedef enum {
  CC_WDP_IDLE = 0,
  CC_WDP_WAIT_AC,  /* step 1 read deferred while AC_FAIL = 1 (Q-FW-11) */
  CC_WDP_WAIT_WDO, /* step 3: kicks withheld */
  CC_WDP_PASS,
  CC_WDP_FAILED,
  CC_WDP_WAIT_GRACE /* Q-FW-67(b): post-WDO HOLD_TRIP = 1 inside the boot grace: inconclusive, re-read after it */
} cc_wdp_state_t;

/* §5.5 step 2 proof flag (schema 3, Q-FW-20, review finding 1). One write:
 * the commit is this record being durable (written and read back). Its
 * validity is granted only by the PROOF_ATTEMPTS record below, which is
 * written *after* the commit with the commit time measured after the
 * read-back. Validity is fail-closed: step 1 writes the attempts record with
 * confirmed = 0 before the flag exists, so a flag is evidence only when a
 * later confirmation for the same attempt and proof_seq landed with
 * t_commit <= CC_WD_FLAG_COMMIT_MAX_MS. A late commit is never confirmed; a
 * cut confirmation leaves confirmed = 0. Neither depends on the cleanup
 * erase. */
#define CC_WD_FLAG_SCHEMA 3
typedef struct {
  uint32_t proof_seq;
  uint8_t wdt_rst, acf_seen, arm, v_drv_pg;
  uint8_t reason;  /* cc_last_reset_t written for the log (planned resets) */
  uint8_t attempt; /* PROOF_ATTEMPTS value this flag belongs to */
  uint8_t pad[2];
} cc_wd_flag_t;

/* PROOF_ATTEMPTS record (schema 4: round 3 F4 adds ac_ckpt_at_ms). */
#define CC_WD_ATT_SCHEMA 4
typedef struct {
  uint8_t attempts;
  uint8_t late;       /* 1: this attempt's flag commit was late (Q-FW-20): failed, counted;
                       * CC_WD_LATE_PENDING: its post-WDO read was inconclusive (Q-FW-67(b)), no fresh
                       * post-grace read yet: never authorizes a re-arm; CC_WD_LATE_QUALIFIED: a fresh
                       * post-grace read saw HOLD_TRIP = 0: the next post-WDO boot may retry */
  uint8_t confirmed;  /* this attempt's flag was durable by 1.20 s (written after the commit) */
  uint8_t ac_waiting; /* step 1 deferred by AC_FAIL; the same counted attempt continues across WDOs */
  uint32_t proof_seq;   /* the flag this confirmation belongs to */
  uint32_t t_commit_ms; /* measured after the flag write and read-back */
  uint32_t ac_wait_ms;  /* AC_FAIL wait accumulated over the boots of this attempt (Q-FW-11) */
  uint32_t ac_ckpt_at_ms; /* round 3 F4: that boot's clock (ms since reset release) when ac_wait_ms was taken */
} cc_wd_att_t;
/* Q-FW-67(b) (lead ruling, round 11b; round 11c). At the post-WDO boot read
 * (step 4), HOLD_TRIP = 1 sampled inside CC_HOLD_BOOT_GRACE_MS of reset
 * release can be residual hold-timer integrator charge (Q-FW-63), so it is
 * no evidence either way: the witness is inconclusive. The sample is
 * classified by its acquisition time (the clock taken immediately before
 * the status read), never by when it is processed: flash work between the
 * read and the decision cannot age an in-grace sample into a terminal one
 * (round 11c #1). A read that may straddle the boundary counts as in-grace
 * (inconclusive), so a fresh read decides. Fail closed: ARM is never set
 * and the proof does not pass on that boot. The attempt stays counted and is
 * marked late = CC_WD_LATE_PENDING at boot.
 *
 * PENDING never authorizes a re-arm (round 11c #2). cc_wdp_poll takes a fresh
 * status read once the grace has ended (the read starts at or after
 * CC_HOLD_BOOT_GRACE_MS):
 *  - read fails, or HOLD_TRIP still 1: F_WDT_SELFTEST on this boot; the
 *    marker stays PENDING;
 *  - HOLD_TRIP 0: the marker becomes CC_WD_LATE_QUALIFIED (written and
 *    durable before the retry is allowed), then kicks stay withheld and the
 *    WDO follows.
 * At the next boot (no flag): QUALIFIED after a WDO is the retry, a new
 * counted attempt with fresh evidence (CLR_WDR, ARM_SET, flag, WDO, step 4).
 * PENDING at any boot (the poll skipped by a reset, the read unreadable or
 * still asserted, or the QUALIFIED write torn: the older PENDING copy wins)
 * starts no attempt: it counts one more attempt, keeps PENDING and waits for
 * a fresh post-grace read again (WAIT_GRACE), without ARM_SET. A cold
 * power-on keeps PENDING (attempts restart at 0, as at any cold boot).
 * CC_WD_MAX_ATTEMPTS bounds the whole sequence across resets. */
#define CC_WD_LATE_PENDING 2
#define CC_WD_LATE_QUALIFIED 3
#define CC_WD_LATE_MAX CC_WD_LATE_QUALIFIED
#define CC_WD_AC_CKPT_MS 200 /* AC-wait checkpoint period (lower bound: never over-counts) */
/* Round 2 F8: the uncheckpointed time a WDO cycle can hide. tRST max is the
 * TPS3430 WDO low time (power §5.6, 170-230 ms); CC_WD_POLL_MAX_MS is the
 * port contract for the cc_wdp_poll period (the 10 ms fast tick). */
#define CC_WD_TRST_MAX_MS 230
#define CC_WD_POLL_MAX_MS 10
/* Round 3 F4 / round 4 #2 (lead rulings: report at the first dispatch after
 * a bounded dead interval, bound <= 13 s; the outcome must be observable
 * even if its terminal write is cut every time). Two quantities:
 *  - the *charged* wait (CC_WD_AC_WAIT_MAX_MS, 10 s): what the proof counts,
 *    always >= the real wait;
 *  - the *wall* time to the outcome (CC_WD_AC_FAIL_WALL_MAX_MS): real time
 *    from the start of the wait to F_AC_SENSE being latched.
 * Worst-case inputs:
 *  - tWDU: a session that withholds kicks is reset by WDO between
 *    CC_WD_TWDU_MIN_MS and CC_WD_TWDU_MAX_MS after its reset release
 *    (TPS3430 first window, power §5.6).
 *  - one flash operation (write + read-back, or erase) <= 600 ms (HD-5).
 *  - reset release to the step 1 decision of the next boot, including its
 *    boot-time flash operations, <= 1200 ms (allocation; bench W9).
 * The hidden time charged on resume is
 *   min(tWDU_max - ckpt_at, CKPT + POLL + 2 x FLASH_OP) + tRST_max + now
 * (now = that boot's clock at step 1), which is >= the real dead time, so
 * the charged wait never falls behind wall time. F_AC_SENSE is latched in
 * RAM and returned at the first dispatch after the charge reaches 10 s,
 * before any flash write: on resume, the decision needs no write. The
 * latest that can be is the end of one dead interval:
 *   10000 + POLL + FLASH_OP (a checkpoint in progress at the last live poll)
 *   + tRST_max + BOOT = 12040 ms.
 * The terminal record (attempt counted, no longer waiting) is committed
 * afterwards by cc_wdp_service, only when a worst-case write ends before
 * the next kick is required (so it can never straddle a WDO). Until it
 * lands every resume latches the outcome again, at <= BOOT after its reset
 * release, with the same single counted attempt. */
#define CC_WD_TWDU_MIN_MS 1360
#define CC_WD_TWDU_MAX_MS 1840
#define CC_WD_FLASH_OP_MAX_MS 600
#define CC_WD_BOOT_WRITE_MAX_MS 1200
#define CC_WD_AC_FAIL_WALL_MAX_MS                                                                         \
  (CC_WD_AC_WAIT_MAX_MS + CC_WD_POLL_MAX_MS + CC_WD_FLASH_OP_MAX_MS + CC_WD_TRST_MAX_MS +                 \
   CC_WD_BOOT_WRITE_MAX_MS)

typedef struct {
  cc_wdp_state_t state;
  cc_wdf_t fail;
  cc_ms_t t_flag;
  cc_ms_t t_wait_ac; /* when the step 1 read was deferred on this boot (AC_FAIL = 1) */
  cc_ms_t ac_wait_base; /* AC_FAIL wait carried in from earlier boots of this attempt */
  cc_ms_t ac_ckpt;      /* last persisted checkpoint (this boot's clock) */
  bool flag_found, flag_late;
  bool flag_invalid; /* this boot found a flag that failed validation (Q-FW-20) */
  bool interrupted; /* this boot found an interrupted attempt */
  uint8_t attempts;
  cc_last_reset_t last_reset;
  cc_last_reset_t pending_reason;
  bool wdo_follow;
  uint32_t seq;
  unsigned episodes_intentional, episodes_unplanned; /* this boot's attribution */
  bool term_pending; /* round 4 #2: F_AC_SENSE latched; its terminal record not yet committed */
  bool grace_inconclusive; /* Q-FW-67(b): this boot's post-WDO read had HOLD_TRIP = 1 inside the grace */
  bool grace_retry;        /* Q-FW-67(b): this boot follows a QUALIFIED marker (retry runs) */
  bool grace_requalify;    /* round 11c #2: a PENDING marker was found: no attempt, fresh post-grace read needed */
} cc_wdp_t;

/* Run at boot with every REQ low. Executes steps 0-2 (-> WAIT_WDO) or 4-5
 * (-> PASS / FAILED / back to 0-2 on an interrupted attempt).
 * planned_reason != CC_LR_WATCHDOG_TEST marks a planned reset (OTA/user/last gasp). */
cc_wdp_state_t cc_wdp_boot(cc_wdp_t *w, const cc_hal_t *hal, cc_rst_reason_t esp_reason);
/* Called while WAIT_AC / WAIT_WDO / WAIT_GRACE (every CC_WD_POLL_MAX_MS). */
cc_wdp_state_t cc_wdp_poll(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t now);
/* A planned reset (release OTA, user, last gasp): steps 1-3 with that reason. */
cc_wdp_state_t cc_wdp_planned(cc_wdp_t *w, const cc_hal_t *hal, cc_last_reset_t reason);
/* Round 4 #2: called by the port every tick after cc_kick_poll (now = ms since
 * reset release). Commits a latched F_AC_SENSE terminal record only when one
 * worst-case flash operation ends before the next kick is required: the first
 * kick's window end before the first kick, else the last kick + max spacing.
 * Returns true when it wrote (one try per boot; a failure is logged). */
bool cc_wdp_service(cc_wdp_t *w, const cc_hal_t *hal, cc_ms_t now, const struct cc_kick *k);

cc_last_reset_t cc_attribute_reset(cc_rst_reason_t esp, bool wdt_rst, bool flag_valid, bool flag_pass,
                                   cc_last_reset_t flag_reason, bool wdt_latch_fault, bool shutdown_record);

/* ---- kick policy ---- */
typedef struct cc_kick {
  bool enabled; /* only after the proof completed, pass or fail */
  bool first_done;
  bool late;    /* a kick fell outside the window: never kick again */
  bool withheld; /* planned reset / last-gasp step 5 */
  cc_ms_t last;
  unsigned count;
} cc_kick_t;

void cc_kick_init(cc_kick_t *k);
/* now = ms since reset release. Returns true when WDI must be pulsed now. */
bool cc_kick_poll(cc_kick_t *k, cc_ms_t now, bool checks_ok);
/* Side-effect-free: would cc_kick_poll pulse now if the checks passed?
 * Round 3 F1: the caller re-reads the checks it can only make fresh (status
 * byte, request read-back) only when a kick is due. */
bool cc_kick_due(const cc_kick_t *k, cc_ms_t now);

#ifdef __cplusplus
}
#endif
#endif
