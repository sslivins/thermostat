/*
 * control_core supervisor (L3/L4 of §1.2): power (§2.4), sense
 * qualification and the out/src layers (§2.3), the §2.3.1 check, the
 * master table and close procedure (§2.3.2), interlock (§3.4), start
 * prerequisites and calls (§3.2-§3.5), frost (§3.6), restart origins
 * (§3.7), kicks (§1.3) and the last-gasp sequencer (§2.4).
 *
 * One task owns a cc_core_t; nothing here blocks. The board port calls
 * cc_core_step() at every classification (<= 100 ms) and pushes V_SUP
 * means every 10 ms with cc_core_vsup().
 */
#ifndef CC_CORE_H
#define CC_CORE_H

#include "cc/cc_climate.h"
#include "cc/cc_hal.h"
#include "cc/cc_lastgasp.h"
#include "cc/cc_persist.h"
#include "cc/cc_pfb.h"
#include "cc/cc_sense.h"
#include "cc/cc_tables.h"
#include "cc/cc_wdproof.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_GATE_SCHEMA 1
#define CC_RESV_SCHEMA 2 /* round 3 F3: flags byte */

typedef struct {
  cc_profile_t profile;
  bool configured[CC_NCH];
  bool not_wired[CC_NCH];      /* configured as not wired: `open` counts as TS_SAFE */
  uint16_t mains_hz;           /* CC_MAINS_HZ (60) only; anything else is refused */
  bool board_probe_qualified;  /* Q-M1 condition 1, a board-revision constant (default false) */
  uint16_t fan_overrun_s;      /* 0-300 */
  bool frost_enabled;
  cc_c10_t frost_sp;
  cc_c10_t a13_limit;
  bool dp_enabled;
  bool dc_injected;            /* power = dc_injected (bench) */
  /* §2.7 configuration identity: a change of profile, configured terminals,
   * power source or board revision is a configuration change. Opaque ids
   * (their encodings belong to the commissioning record / board port). */
  uint8_t power_source;
  uint16_t board_rev;
  /* Protection timers (§3.2/§3.3 [proposal; Q-T1 OEM values]). 0 = the spec
   * default. Y_MIN_OFF, D_MIN_OFF and T_INTERLOCK are never shortened below
   * the spec value (§3.2 "never shortened"; §3.4 backstop). */
  uint32_t y_min_off_ms, y_min_run_ms, w_min_off_ms, w_min_run_ms;
  uint32_t d_min_on_ms, d_min_off_ms;
  uint32_t changeover_ms;  /* both directions (direct or demand default) */
  uint32_t t_interlock_ms; /* §3.4 rule 2 */
} cc_cfg_t;

typedef struct {
  cc_mode_t mode;
  cc_fan_t fan;
  cc_c10_t sp_heat, sp_cool;
  cc_control_t control;
} cc_user_t;

/* Inputs for one classification. */
typedef struct {
  bool status_ok;
  cc_status_t st;
  float v_ac, v_bus;
  const cc_sense_frame_t *frame; /* newest complete window, or NULL */
  bool t_ctrl_valid;
  cc_c10_t t_ctrl;
  bool t_frost_valid;
  cc_c10_t t_frost;
  bool dp_inputs_ok;
  float dp_t, dp_rh, dp_surf;
  /* hold-up / last gasp */
  float c_est, cell_ntc_c;
  bool holdup_ready, holdup_degraded;
  /* Interface-contract §11c (cc_holdup): cell_admit = a new call may be
   * admitted (READY, valid HU5 cross-check, no degraded-awake session; HU3,
   * HU9/DU2); cell_keep = existing outputs may stay (false after an
   * HU4/HU6/HU7/HU13 open until READY). Both false (zero) is the safe
   * default: no new call and existing outputs open. The board port also
   * ANDs the H-RS-ST level (cc_rsst_ok) into both (control-spec.md §6). */
  bool cell_admit, cell_keep;
  /* Round 11 #2: a confirmed H-RS-ST failure is latched (cc_rsst_fault).
   * Precedence over every ride-through: Y1, W1 and G requests drop in the
   * same step in every power state (ok, low, lost, the Q-FW-45 hold,
   * shutdown) and a heat_on_master close opens, without waiting for flash.
   * Independent of cell_keep (which `lost` ignores, HU2/HU7). */
  bool rs_fail;
  bool flash_busy, persist_busy, ha_session_open, ha_busy, ntfy_enabled, ntfy_busy;
  /* the board port has an internal error pending (task fault, queue
   * overflow, failed peripheral call): no kick (§1.3) */
  bool internal_err;
  /* AC_FAIL edge time captured by the board port (GPIO interrupt timestamp).
   * The last-gasp V0/RING_VALID are anchored here (§2.4); not valid -> no
   * history (V0_hi = 2.55 V). */
  bool acf_edge_valid;
  cc_ms_t acf_edge_ms;
} cc_in_t;

/* Persisted master-gate record (§2.3.2 "Persistence"). */
typedef struct {
  uint8_t in_k, kind, cls, cause;
} cc_kpers_t;

typedef struct {
  cc_kpers_t k[CC_NCH];
  uint8_t ext_energised; /* bit per channel (Y1, G: E2/E3 ext_energised) */
  uint8_t unexpected_live; /* 0 none, 1 single_first, 2 multiple */
  uint8_t ul_term;
  uint8_t stuck_unknown;   /* E11; cause in su_cause */
  uint8_t su_cause;
  uint8_t master_short;    /* 0 none, else cls+1 */
  uint8_t master_open;     /* 0 none, else cls+1 */
  uint8_t proof_hold;
  uint8_t ph_cause;
  uint8_t ph_installer_only;
  uint8_t probe_miss;
  uint8_t y1_load;
  uint8_t y1_restart_protection;
  uint8_t pad[2];
  int64_t ph_auto_lift_op; /* op_time of the last automatic lift, or -1 */
} cc_gate_rec_t;

typedef struct {
  uint32_t epoch, attempt;
  uint8_t cause; /* close type */
  uint8_t flags; /* CC_RESV_F_* (schema 2) */
  uint8_t pad[6];
  int64_t at;
} cc_resv_rec_t;
/* Round 3 F3: the probe under this reservation read r4 (mask changed). Set
 * by rewriting the record before the gate write, so a reset at any point
 * after either write lands is read at boot as installer-only. */
#define CC_RESV_F_MASK_CHANGED 0x01
/* Round 4 Q1 (lead ruling): the reservation was written with K != {} (a
 * masked proof, which can end in r4/p3 mask_changed). Found intact at boot
 * with no readable outcome, it is installer-only: the outcome is unknown. */
#define CC_RESV_F_MASKED 0x02

/* CC_KEY_COUNTERS (§2.9 op_time; Q-FW-30 daily master test; §2.9 cycle
 * counters: the Y_CYCLES window spans resets, finding 12). */
#define CC_COUNTERS_SCHEMA 2
/* Upper bound accepted for a loaded op_time (about 1115 years): every
 * op_time sum and difference stays far inside int64 (finding 12). */
#define CC_OP_TIME_MAX_MS ((int64_t)1 << 45)
#define CC_Y1_RING (CC_Y_CYCLES_MAX + 1)
typedef struct {
  int64_t op_time;        /* ms of operation, checkpointed at least every 10 min */
  int64_t daily_last_op;  /* op_time of the last daily master test */
  int64_t y1_starts[CC_Y1_RING]; /* op_time of the latest Y1 starts, oldest first */
  uint32_t y1_n;
  uint32_t reserved;
} cc_counters_rec_t;

typedef struct {
  cc_call_t call;
  cc_reason_t reason;
  cc_ms_t remaining_ms;      /* timer reasons only */
  cc_adm_cause_t adm_cause;  /* R_ADMISSION */
  cc_minoff_cause_t mo_cause;
  bool want;                 /* L2 demand at the last full tick */
  bool drv;                  /* commanded request */
  cc_ms_t req_low_since, call_start;
  cc_ts_t raw;               /* raw window TS (no blanking/qualification) */
  bool raw_valid;            /* window valid on both polarities */
  cc_out_t out;
  cc_src_t src;
  cc_cause_t src_cause;
  cc_ms_t origin;            /* min-off / changeover origin (§3.7) */
  bool origin_bridge;        /* blanking gap since a not_energised reading */
  cc_ms_t last_end;          /* last call end (changeover) */
  bool faulted;
  bool f_open;
  cc_ms_t open_since;
  bool f_sense_ambig;
  cc_cause_t nr_cause;       /* not_responding: CC_CAUSE_NO_OUTPUT / HALF_OUTPUT / AMBIGUOUS */
  cc_ms_t pwr_unreq_since, amb_since;
  bool external;             /* src = external (outside feed) */
  unsigned ext_off_count;    /* qualified not_energised classifications since the external feed ended */
  cc_ms_t g_full_since;      /* G: out full and qualified since */
  cc_ms_t overrun_until;
} cc_chan_t;

typedef enum {
  CC_SQ_OK = 0,
  CC_SQ_STATUS,
  CC_SQ_READBACK,
  CC_SQ_NO_WINDOW,
  CC_SQ_INVALID_WINDOW,
  CC_SQ_SENSE_REF,
  CC_SQ_RHSW,
  CC_SQ_MASTER_MISMATCH,
  CC_SQ_E5E6,
  CC_SQ_BLANK
} cc_sq_t;

typedef enum { CC_CHK_IDLE = 0, CC_CHK_BLANK, CC_CHK_READ } cc_chk_phase_t;
typedef enum { CC_CL_IDLE = 0, CC_CL_ADMIT, CC_CL_PROBE, CC_CL_PROOF } cc_cl_phase_t;

typedef struct {
  const cc_hal_t *hal;
  cc_cfg_t cfg;
  cc_user_t user;
  cc_ms_t now, boot_ms;
  int64_t op_base;
  uint32_t epoch;

  /* power */
  cc_power_t power;
  cc_ms_t lost_at, ac_clear_since, low_since, xcheck_lost_since;
  cc_ms_t acs_bad_since, pf_bad_since;
  /* Round 9 #4 / round 10 #4 (contract §11c HU7, parts-selection §20.1):
   * HOLD_TRIP charge = MODE = not RUN_ON_AC, accumulated across episodes.
   * hold_diag_armed: cold reset (integrator empty) and a known pre-reset
   * bound. mode_ub_ms is all time since the cold power-up
   * (now - rst_ms + hold_pre_ms): a MODE pulse between two polls is
   * unobservable, so no sum of observed MODE time is an upper bound.
   * hold_pre_ms: board bound on integrator time before the HAL reset time. */
  cc_ms_t mode_ub_ms, hold_pre_ms;
  bool hold_diag_armed;
  bool hold_early_seen; /* round 11 Q-FW-63: an early (in-grace) trip recorded (INFO 121) */
  bool f_ac_sense, f_hold_timer, f_lockout_both, e8_nvs, e5_sense_hw;
  /* Q-FW-45: unconfirmed no-AC reading (v_ac < 16 with AC_FAIL clear). The
   * hold runs while ac_unconf_since is set and F_AC_INCONS is not latched;
   * F_AC_INCONS is a sensing-inconsistency fault (E6 class, installer
   * clear), never an output (not-responding) fault. */
  cc_ms_t ac_unconf_since;
  /* round 5 #2: the last step with conclusive AC evidence (a status read
   * with V_AC above NO_AC, or a confirmed loss); the hold is counted from
   * it, so a late step (a blocking flash op) eats into the bound */
  cc_ms_t ac_evid_at;
  bool ac_hold, f_ac_incons;
  /* §11c (cc_holdup) levels from this step's input (cc_in_t) */
  bool cell_admit, cell_keep;
  bool rs_fail; /* round 11 #2: this step's cc_in_t.rs_fail */
  /* Q-FW-49/51/52 (HU12): the PFB_OK cross-check monitor, fed every
   * half-cycle (cc_core_half) and polled every 10 ms (cc_core_tick10) */
  cc_pfb_t pfb;
  /* Q-FW-48: inconclusive (low-line) proofs. ll_wait: the retry waits for
   * V_bus above V_LL for CC_LL_RETRY_MS (ll_ok_since). inconcl_run counts
   * consecutive inconclusive proofs; adv_low_line is the HA advisory. RAM. */
  bool ll_wait, adv_low_line;
  cc_ms_t ll_ok_since;
  unsigned inconcl_run;
  /* Round 5 #3: ll_retry_pending holds from an inconclusive proof to the
   * next REQ_M edge: any V_bus drop below V_LL before that edge re-arms
   * ll_wait (a new full 10 s). proof_cut: a proof edge this session was
   * cut by a confirmed loss (power_step LOST entry). proof_dip (round 6
   * #2): that loss also showed a status-valid V_AC below NO_AC (sub-16 V);
   * only then is it disposed as inconclusive at the same-session AC return,
   * otherwise interrupted. RAM only: a reset in the loss leaves the
   * reservation, read as interrupted. */
  bool ll_retry_pending, proof_cut, proof_dip;
  /* Q-FW-53: the RTC latch-pending word is SET (an installer-only latch not
   * yet confirmed in flash); latch_wfail counts consecutive failed latch
   * writes/confirmations; f_latch_storage (3 in a row) is the HA-visible
   * storage fault, ended by the next confirmed latch write. */
  bool rtc_pending, f_latch_storage;
  unsigned latch_wfail;
  bool shutdown_done, ac_returned_after_release;
  cc_vring_t vring;
  cc_vring_t vring_loss;    /* V_SUP ring frozen at the AC_FAIL edge (finding 13) */
  cc_lg_t lg;
  cc_lg_action_t lg_action;
  bool run_hold;
  bool bl_on;
  unsigned dips;

  /* sense */
  cc_sq_t sq;
  bool qualified;
  cc_ms_t unqual_since;     /* master closed: row 5 timer */
  cc_ms_t qual_since;       /* qualified continuously since */
  cc_rho_t rho[2];
  cc_ts_t rh_ts;
  bool rh_valid;
  cc_ms_t last_cmd[CC_NTERM]; /* T_BLANK origins; [RHSW] = REQ_M */
  cc_ms_t last_window_t_start, last_class_ms;
  cc_ms_t last_window_t_end;  /* round 2 F2: windows must advance in t_end too */
  bool win_new;             /* this step carries a complete, new, fresh window (finding 2) */
  /* §1.3 kick checks beyond the two ages: the status byte was read this
   * step, every request incl. REQ_M reads back as commanded at the end of
   * the step, and no internal error is pending. */
  bool step_clean;
  cc_ms_t last_clean_ms;
  bool internal_err;
  bool f_sense_ref;
  bool readback_ok;
  cc_sense_frame_t frame;   /* newest window */
  bool have_frame;
  bool ac_loss;             /* AC_FAIL or the cross-check, this classification */
  bool last_ne[CC_NCH];     /* last real evidence was not_energised */
  cc_ms_t lg_kick_hold_at;  /* withhold kicks from here (last-gasp step 5 with AC back) */
  bool m_cmd;               /* commanded REQ_M */
  cc_ts_t probe_ts[CC_NCH]; /* terminal readings at the last probe (p2 probe miss) */
  bool probe_clean;         /* last probe stage 1 was r9 */

  /* master */
  cc_master_t master;
  cc_mopen_t open_reason;
  cc_cause_t open_cause;
  bool arm_proven;
  bool selftest_passed;
  bool qm_closed_this_boot;
  bool arm_set_pending;
  cc_ms_t arm_set_at;       /* last ARM_SET pulse (retried once per second) */
  cc_close_type_t ctype;
  cc_cl_phase_t cl;
  cc_ms_t cl_t0, amb_t0, x_t0;
  bool ext_found[CC_NCH];
  int proof_rows_seen;
  bool proof_window_ok;
  bool last_proof_failed_epoch;
  uint32_t proof_attempt;
  unsigned row5_count;
  cc_ms_t row5_times[CC_ROW5_MAX];
  bool trust_wait;          /* row-5 open without E5/E6: trust_return pending */
  bool pending_recheck;     /* recheck close permitted */
  bool pending_released;
  bool pending_installer;
  bool hom_closed;          /* closed{heat_on_master} */
  /* proof_hold auto-lift */
  int ph_probe_passes;
  cc_ms_t daily_retry_at;   /* a daily test with no verdict retries here (finding 9) */
  cc_ms_t acf_clear_since;  /* AC_FAIL read clear since (finding 8) */
  bool chk_recheck;         /* the running check is a T_RECHECK of external terminals */
  cc_ms_t ph_qual_since;    /* qual_since at the first counted lift probe (finding 7) */
  cc_ms_t ph_last_probe;
  bool ph_probing;

  /* §2.3.1 */
  cc_chk_phase_t chk;
  uint8_t chk_terms;        /* channels under check */
  cc_cls_t chk_cls[CC_NCH];
  cc_ms_t chk_t0;
  bool chk_g_deferred;
  bool chk_daily;           /* row 7: the daily master test, not a §2.3.1 check */
  int64_t daily_last_op;    /* op_time of the last daily master test (persisted; a boot is not a test, Q-FW-30) */
  cc_ms_t op_persist_last;  /* last op_time checkpoint write (§2.9: at least every 10 min) */
  cc_ms_t recheck_last;     /* last T_RECHECK of `external` (or since external began) */
  bool g_excl_fault;        /* G FAULTED by a t1 exclusion; cleared at a T_RECHECK (Q-FW-27) */

  /* this close */
  bool g_excluded;          /* t1: G excluded from this close (F_SENSE_AMBIG_G) */
  /* inputs latched each step (heat_on_master T_ctrl veto) */
  bool tc_valid, tf_valid;
  /* §2.7 / Q-FW-29: a configuration change stops every call and re-admits
   * through the close procedure (R_ADMISSION cause check); no restart. Set
   * while a proof is running: the re-close follows when it ends. */
  bool cfg_reclose_pending;
  bool a15_frost;           /* A15: persisted FROST_SP was invalid at boot */
  uint32_t cfg_rejects;     /* set_cfg calls refused (frost setpoint out of range) */
  /* Finding 10: a stopping change made while a proof or check runs is staged
   * whole and installed at the clean re-close boundary, so the running
   * procedure finishes on one configuration and no call sees a mix. */
  bool cfg_next_valid;
  cc_cfg_t cfg_next;
  /* windows that started before this time (or at another mains_hz) are not
   * accepted: no old-frequency evidence after a mains_hz change */
  cc_ms_t hz_from;

  cc_gate_rec_t gate;
  bool gate_dirty;

  cc_chan_t ch[CC_NCH];
  bool g_for_y1;            /* G driven for a Y1 call (G then Y1) */
  cc_ms_t y1_starts[CC_Y_CYCLES_MAX + 1];
  unsigned y1_nstarts;
  /* Round 3 F8: a Y1 start is charged durably at one step and the edge is
   * made only at a later step, on a fresh window, re-evaluating every
   * prerequisite after the write. The persisted stamp is the charge step;
   * the edge follows within CC_Y1_CHARGE_SLACK_MS or the charge is
   * re-stamped, and the rolling window keeps an entry for WINDOW + SLACK so
   * it never expires before the actual edge is 60 min old. */
  bool y1_charge_pending;
  cc_ms_t y1_charge_step;   /* c->now of the step whose charge write landed (= stamp) */
  cc_ms_t y1_charge_at;     /* HAL time after that write: the edge window starts later */
  cc_ms_t io_end;           /* HAL time after the latest core flash write/erase (round 4 F6) */

  /* climate */
  bool heat_dem, cool_dem;
  cc_frost_sm_t frost;
  cc_a13_t a13;
  cc_dp_sm_t dp;
  cc_dp_t dp_state;
  bool frost_call;          /* W1 call is a frost call */

  /* scheduling */
  cc_ms_t last_fast, last_full;
  bool full_tick_req;
  bool full_tick_next;      /* request a full tick at the next step (after CLR_GAP) */

  /* watchdog kicks */
  cc_kick_t kick;
  cc_ms_t rst_ms;           /* HAL time of reset release (kick timing, §1.3) */
  /* round 2 F2: a late kick (§1.3 "Late") latches the software all-off:
   * every REQ_x, REQ_M and BL_PWM low and kept low until the WDO resets. */
  bool wd_off;
  /* round 2 F3: proof_resv written for this close and no edge yet; the edge
   * waits for a fresh probe window that started after the write. */
  bool resv_held;
  cc_resv_rec_t resv_rec;   /* the record as written (round 3 F3 rewrite) */
  bool resv_orphan;         /* left in NVS after a failed R4 gate write; erased once the gate lands */
  bool proof_m_cut;         /* REQ_M dropped at the T_PROOF deadline (10 ms tick) */
  bool hal_incomplete;      /* read_pin missing: fail closed */
} cc_core_t;

/* Initialise at boot: every drive low, origins at boot, gate record and
 * proof_resv read from NVS (§2.3.2 step 5 "at boot"). */
void cc_core_init(cc_core_t *c, const cc_hal_t *hal, const cc_cfg_t *cfg, const cc_user_t *user);
/* The boot watchdog proof (§5.5) passed: ARM is proven this boot. */
void cc_core_selftest_done(cc_core_t *c, bool arm_proven, bool passed);
/* HAL time of the reset release (default 0: the board clock starts there).
 * The §1.3 first-kick window (1.2-1.3 s) is measured from it. */
void cc_core_set_reset_time(cc_core_t *c, cc_ms_t rst_ms);
/* Round 9 #4: the board port calls this after init with true only for a cold
 * power-on reset (ESP POWERON and WDT_RST = 0, as cc_wdp step 0), when the
 * HOLD_TRIP integrator starts empty. Default false: the F_HOLD_TIMER
 * diagnostic stays disarmed (a warm session cannot bound the carried-in
 * charge; control-spec.md §2.4).
 * Round 10 #4: pre_reset_ms = the board's upper bound on HOLD_TRIP integrator
 * time before the HAL reset time (power-up to reset release); < 0 = unknown,
 * which keeps the diagnostic disarmed. When armed, F_HOLD_TIMER is asserted
 * only if HOLD_TRIP reads 1 while (now - reset time) + pre_reset_ms <
 * CC_HOLD_TIMER_MIN_MS.
 * Round 11 (Q-FW-63): pre_reset_ms = CC_HOLD_PRE_RESET_MS (300 ms) until
 * bench W8(f). Residual charge from a previous session is possible and a
 * trip in the first CC_HOLD_BOOT_GRACE_MS is never a fault, so F_HOLD_TIMER
 * is no longer asserted; mode_ub_ms is kept for the INFO 121 record. */
void cc_core_set_hold_diag(cc_core_t *c, bool cold_reset, cc_ms_t pre_reset_ms);
void cc_core_set_user(cc_core_t *c, const cc_user_t *user);
/* Configuration change (§2.7; lead ruling Q-FW-29). A change of the terminal
 * or wiring configuration (configured, not_wired, power_source/dc_injected),
 * the equipment profile, board revision, the protection timers, the
 * interlock (T_INTERLOCK, CHANGEOVER), the frost floor (frost_enabled,
 * frost_sp) or the mains/board probe constants is a protective stop: every
 * call off at once (min-run ignored, min-off and CHANGEOVER from the stop),
 * a closed master (including heat_on_master) opens and is re-admitted
 * through the close procedure (R_ADMISSION cause check). No restart.
 * Wiring/profile/board changes also return control to commissioning.
 * Other fields (fan overrun, A13, dew point) apply without a stop.
 * Returns true when it was a stopping configuration change. */
bool cc_core_set_cfg(cc_core_t *c, const cc_cfg_t *cfg);
/* Finding 12: counters record bounds, and the shutdown-record path. The
 * board's §2.4 shutdown record carries cc_core_counters_snapshot(); at the
 * next boot, before cc_core_init, the board passes it to
 * cc_counters_merge_shutdown(), which keeps whichever op_time is later. */
bool cc_counters_valid(const cc_counters_rec_t *r);
void cc_core_counters_snapshot(const cc_core_t *c, cc_counters_rec_t *out);
cc_pr_t cc_counters_merge_shutdown(const cc_hal_t *hal, const cc_counters_rec_t *snap);
/* Every 10 ms: push the V_SUP mean and poll the WDI kick (§1.3 needs
 * 10 ms resolution for the 1.2-1.3 s first-kick window). */
void cc_core_tick10(cc_core_t *c, cc_ms_t now, float vsup_mean, bool vsup_valid);
/* Every half-cycle the sense sampler produces, in order, as soon as it is
 * classified (the same cc_half_t the board pushes into cc_sense): the PFB_OK
 * cross-check qualifies its runs on these (HU12). The board delivers each
 * half within one 10 ms poll of its t_end; the poll itself runs in
 * cc_core_tick10, which reads the status byte (AC_FAIL, PFB_OK) every
 * call. */
void cc_core_half(cc_core_t *c, const cc_half_t *h);
/* Kick preconditions (§1.3): full tick <= 12 s old, a valid new
 * classification <= 200 ms old, and the last step (<= 200 ms old) read the
 * status byte, read back every request incl. REQ_M as commanded and had no
 * internal error pending. */
bool cc_core_kick_checks_ok(const cc_core_t *c, cc_ms_t now);
void cc_core_step(cc_core_t *c, const cc_in_t *in);
/* Installer clear of master-gate faults and proof_hold (§2.3.2, §5.1). */
void cc_core_installer_clear(cc_core_t *c);

static inline cc_ms_t cc_core_op_time(const cc_core_t *c) { return c->op_base + (c->now - c->boot_ms); }
/* Effective PROBE_GATES_CLOSE (§2.3.2 Q-M1). */
bool cc_core_probe_gates_close(const cc_core_t *c);
bool cc_core_k_has(const cc_core_t *c, cc_ch_t ch);
/* Round 11 #2: H-RS-ST preconditions. A new self-test run starts only with
 * power `ok` and outside the Q-FW-45 hold (not low, lost, shutdown or a DC
 * supply); the board ANDs this into cc_rsst_due. A run already in progress
 * when AC is lost may still complete: a FAIL then takes precedence over the
 * ride-through (cc_in_t.rs_fail); a run that cannot complete is ABORTED. */
bool cc_core_rsst_may_start(const cc_core_t *c);
/* Round 11b #2: may an ordinary flash operation start now? False in `lost`,
 * `shutdown` and the Q-FW-45 hold. The port passes it to cc_rsst_persist. */
bool cc_core_flash_ok(const cc_core_t *c);

/* Hold-up load limits (lead ruling Q-E17, #3). From the AC_FAIL edge seen
 * (power `lost`) through `shutdown`, the board port must keep the backlight
 * off (the core drives CC_PIN_BL_PWM low at the loss; nothing may turn it
 * back on) and apply the Wi-Fi TX power cap. Both end at the AC return.
 * The low-line policy (Q-E13: TX cap and charge pause while measured AC is
 * low) is a board-port control, not yet implemented here. */
static inline bool cc_core_holdup_active(const cc_core_t *c) {
  return c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN;
}
static inline bool cc_core_backlight_allowed(const cc_core_t *c) { return !cc_core_holdup_active(c) && !c->wd_off; }
static inline bool cc_core_tx_cap(const cc_core_t *c) { return cc_core_holdup_active(c); }
/* Q-FW-48: low-line advisory (three consecutive inconclusive proofs);
 * HA-visible, not an output fault. Ends at the next passing proof. */
static inline bool cc_core_low_line_advisory(const cc_core_t *c) { return c->adv_low_line; }
/* Q-FW-53: storage fault (HA-visible): three consecutive installer-only
 * latch writes failed to land and confirm. The RAM latch and the RTC word
 * still hold it; ends at the next confirmed latch write. */
static inline bool cc_core_latch_storage_fault(const cc_core_t *c) { return c->f_latch_storage; }

#ifdef __cplusplus
}
#endif
#endif
