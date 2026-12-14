/*
 * control_core HAL. The only boundary between control_core and a board.
 *
 * Signal names follow power-architecture.md v7.6 §9.1. Which GPIO, expander
 * bit or ADC channel carries each one is a board-revision fact (issue #3),
 * not a control_core fact: a board port fills this struct.
 */
#ifndef CC_HAL_H
#define CC_HAL_H

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Output and pulse pins driven by the control task (§1.2: only writer). */
typedef enum {
  CC_PIN_REQ_W1 = 0,
  CC_PIN_REQ_Y1,
  CC_PIN_REQ_G,
  CC_PIN_REQ_M,
  CC_PIN_ARM_SET,  /* rising edge sets ARM (pulse) */
  CC_PIN_CLR_GAP,  /* pulse clears GAP */
  CC_PIN_CLR_WDR,  /* one clock edge clears WDT_RST and ACF_SEEN */
  CC_PIN_RUN_HOLD, /* level: keep the boost on the cell through the last gasp */
  CC_PIN_WDI,      /* kick: 10-100 us high pulse; the falling edge is the kick */
  CC_PIN_BL_PWM,   /* level here; the board port maps it to its dimmer */
  CC_PIN_CHG_INH,  /* level */
  CC_PIN__COUNT
} cc_pin_t;

static inline bool cc_pin_is_req(cc_pin_t p) { return p <= CC_PIN_REQ_M; }

/* Decoded status bytes (§2.3; power §9.1 byte 0 and byte 1 bits 0/1).
 * Bit positions are decoded by the HAL. */
typedef struct {
  bool arm;
  bool ac_fail;
  bool gap;
  bool hold_trip;
  bool pf;
  bool lockout_both;
  bool cell_ov;
  bool v_drv_pg;
  bool wdt_rst; /* byte 1 bit 0 */
  bool acf_seen; /* byte 1 bit 1 */
  bool sup_ok;   /* V_SYS supervisor OK (power §5.6 "supervisor OK") */
  /* Q-FW-49 (lead ruling): the PFB backup detector, 1 = AC present. An MCU
   * input (interface contract §11a, electronics; pin: Gate 2b hold) that the
   * board port samples in read_status. 0 confirms a loss like AC_FAIL. */
  bool pfb_ok;
} cc_status_t;

/* ESP32 reset reason, mapped by the port (§1.3 attribution). */
typedef enum {
  CC_RST_POWER_ON = 0,
  CC_RST_SOFTWARE,
  CC_RST_PANIC,
  CC_RST_TASK_WDT,
  CC_RST_BROWNOUT,
  CC_RST_OTHER
} cc_rst_reason_t;

/* NVS keys owned by control_core. Each is an A/B record (cc_persist). */
typedef enum {
  CC_KEY_GATE = 1,      /* §2.3.2 persistence: K, master-gate faults, proof_hold, probe miss, y1_load */
  CC_KEY_PROOF_RESV = 2, /* §2.3.2 step 5 reservation */
  CC_KEY_WD_FLAG = 3,    /* §5.5 step 2 proof flag */
  CC_KEY_WD_ATTEMPTS = 4, /* PROOF_ATTEMPTS */
  CC_KEY_COUNTERS = 5,   /* op_time, Y1 start ring */
  CC_KEY_SETTINGS = 6,   /* admin/user settings incl. frost */
  CC_KEY_RSST = 7,       /* round 9 #5: H-RS-ST RS_SELFTEST_FAIL latch (cc_rsst) */
  CC_KEY__COUNT = 8
} cc_key_t;

typedef enum {
  CC_LOG_INFO = 0,
  CC_LOG_E5_BOTH_REFUSED,  /* §3.4 rule 1 */
  CC_LOG_PROBE_RAW,        /* §2.3.2: raw probe observation (a = rho+ | rho- << 8, b = row) */
  CC_LOG_PROOF_ROW,        /* a = row id */
  CC_LOG_FAULT,            /* a = fault id, b = channel or -1 */
  CC_LOG_LG_STOP_EARLY,
  CC_LOG_LG_NO_HISTORY,
  CC_LOG_LG_NOT_GUARANTEED,
  CC_LOG_WDO_UNPLANNED,
  CC_LOG_PREV_SESSION_ARMED,
  CC_LOG_RELEASED,
  CC_LOG_OFF_OPEN_SHIFT,
  CC_LOG_WD_FLAG_LATE,     /* §5.5 step 2 commit > 1.20 s: failed attempt (a = t_flag or -1, b = attempts) */
  CC_LOG_DAILY_TEST,       /* §5.1 daily master test (a = stage-1 row, b = verdict 0 none/1 ok/2 short) */
  CC_LOG_RECHECK,          /* §2.3.1 T_RECHECK of external terminals (a = terms) */
  CC_LOG_CONFIG_CHANGE,    /* §2.7 configuration change -> commissioning (a = changed-field mask) */
  CC_LOG_HOM_VETO,         /* §2.3.2 heat_on_master veto during the close (a = master state) */
  CC_LOG_G_EXCL_CLEARED,   /* Q-FW-27: excluded G's fault cleared at a T_RECHECK (a = G raw TS, b = drv) */
  CC_LOG_OP_PERSIST_FAIL,  /* op_time / daily-test record write failed (a = key) */
  CC_LOG_A15_FROST_SP,     /* boot: persisted FROST_SP invalid (a = persisted, b = effective) */
  CC_LOG_CONFIG_REJECTED,  /* set_cfg refused (a = field mask, b = value) */
  CC_LOG_WD_LATE_OFF,      /* §1.3: a kick fell outside the spacing: software all-off (a = ms since last kick or -1) */
  CC_LOG_WD_FLAG_UNREADABLE, /* §5.5: the WD flag could not be read (I/O), distinct from absent (round 2 F4) */
  CC_LOG_RESV_WITHDRAWN,   /* §2.3.2 step 5: a reservation withdrawn with no edge (a = reason) */
  CC_LOG_Y1_CHARGE_FAIL,   /* §2.9: Y1 start could not be charged before the edge: no start */
  CC_LOG_HAL_INCOMPLETE,   /* a required HAL entry (read_pin) is missing: fail closed */
  CC_LOG_WD_AC_SENSE,      /* round 4 #2: F_AC_SENSE latched from RAM (a = charged wait ms, b = boot clock ms) */
  CC_LOG_WD_TERM_COMMIT,   /* round 4 #2: terminal attempts record (a = 1 written / 0 failed / -1 deferred, b = ms) */
  CC_LOG_WD_GRACE          /* Q-FW-67(b): a = 0 in-grace HOLD_TRIP (inconclusive), 1 clear after the grace (retry),
                            * 2 still set after the grace (F_WDT_SELFTEST), 3 retry boot (QUALIFIED),
                            * 4 PENDING found: re-qualify (counted, no ARM); b = ms or attempts */
} cc_log_ev_t;

#define CC_SLOT_ABSENT (-1)
#define CC_SLOT_IO (-2)

/* Port timing contract (round 3 F1, F2, F4). The board port must meet these;
 * the host tests assume them and the bench (W9, HD-5) must confirm them.
 *  - now_ms: monotonic ms since this boot's reset release (the watchdog
 *    windows and the AC-wait charge run from it). Never goes backwards.
 *  - cc_core_tick10 is called at least every CC_TICK10_MS (10 ms), and
 *    cc_wdp_poll at least every CC_WD_POLL_MAX_MS while the proof waits for
 *    AC. The kick's status read and REQ read-back are made inside the tick
 *    itself, not taken from the last control step.
 *  - cc_core_step runs every 100 ms and may lag its tick by 0-9 ms (the host
 *    sim's step_skew_ms covers that range); the REQ_M cut at T_PROOF is made
 *    by the tick, so the pulse never exceeds T_PROOF for off-grid edges.
 *  - slot_write/slot_erase (one operation incl. read-back) complete within
 *    CC_WD_FLASH_OP_MAX_MS (600 ms), and reset release to the watchdog
 *    proof's step 1 decision, boot-time flash included, within
 *    CC_WD_BOOT_WRITE_MAX_MS (1200 ms); this must stay below tWDU min. These
 *    are allocations, not measurements. With them, a stuck AC_FAIL is
 *    reported (latched from RAM, before any flash write) no later than
 *    CC_WD_AC_FAIL_WALL_MAX_MS (12.04 s) of wall time after the wait began,
 *    while the charged wait is 10 s (cc_wdproof.h). The port then calls
 *    cc_wdp_service every tick to commit the terminal record when it fits. */
typedef struct cc_hal {
  void *ctx;
  cc_ms_t (*now_ms)(void *ctx);
  void (*set_pin)(void *ctx, cc_pin_t pin, bool level);
  /* Read-back of an output pin as seen at the hardware (request read-back).
   * REQUIRED (round 2 F3): with it missing the core fails closed (no
   * read-back, sense never qualifies, no ARM_SET, no master edge, no kick). */
  bool (*read_pin)(void *ctx, cc_pin_t pin);
  /* One edge pulse on ARM_SET, CLR_GAP, CLR_WDR or WDI. */
  void (*pulse)(void *ctx, cc_pin_t pin);
  /* Status bytes; false on a read failure. */
  bool (*read_status)(void *ctx, cc_status_t *out);
  /* Raw slot storage. Slot = key * 2 + copy (A = 0, B = 1).
   * read returns bytes read, CC_SLOT_ABSENT if the slot holds nothing (never
   * written or erased), or CC_SLOT_IO (any other negative) if it could not be
   * read. Only CC_SLOT_ABSENT is absence (review finding 4). */
  int (*slot_read)(void *ctx, unsigned slot, void *buf, size_t len);
  int (*slot_write)(void *ctx, unsigned slot, const void *buf, size_t len);
  int (*slot_erase)(void *ctx, unsigned slot);
  void (*log)(void *ctx, cc_log_ev_t ev, int32_t a, int32_t b);
  /* Q-FW-53 (lead ruling): an RTC-retained "latch pending" word (board
   * port: RTC_NOINIT memory). Optional: with either entry NULL the core
   * keeps only the flash latch (and its fast-tick retry). read returns
   * false when the word was not retained (power-on or brown-out reset: the
   * port must report that from the reset reason, never pass the power-on
   * contents); otherwise it gives the last value written this power cycle.
   * write stores a value; it must survive a WDT, panic or software reset. */
  bool (*rtc_word_read)(void *ctx, uint32_t *out);
  void (*rtc_word_write)(void *ctx, uint32_t v);
  /* Round 9 #5: a second RTC-retained word with the same semantics, the
   * H-RS-ST failure-pending word (cc_rsst; CC_RTC_RS_SET / CC_RTC_RS_CLEAR).
   * Round 11 #1: MANDATORY for an output-capable port. With either entry
   * NULL cc_rsst_boot sets no_rtc and cc_rsst_ok is always false, so no
   * output is ever energised (fail closed); flash-only is not a supported
   * output configuration. */
  bool (*rtc_rs_read)(void *ctx, uint32_t *out);
  void (*rtc_rs_write)(void *ctx, uint32_t v);
} cc_hal_t;

/* Q-FW-53: the latch-pending word values. SET is written before the flash
 * write of an installer-only latch and replaced by CLEAR only after a read
 * of the stored gate record confirms the latch. At boot SET reads as
 * installer-only; any retained value other than SET or CLEAR (corrupt
 * RTC memory) also reads as installer-only (fail safe). */
#define CC_RTC_LATCH_SET 0x4C415431u   /* "LAT1" */
#define CC_RTC_LATCH_CLEAR 0x4C415430u /* "LAT0" */

#ifdef __cplusplus
}
#endif
#endif
