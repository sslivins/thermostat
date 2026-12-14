/*
 * control_core: shared types and constants.
 *
 * Spec of record: docs/control-spec.md v13.8.1. Each constant cites its
 * section. [proposal] means the spec marks the value as a firmware proposal;
 * [prov] means provisional until a bench test sets it per board revision.
 * Nothing here names a GPIO, a part or a board. Those live behind cc_hal_t.
 *
 * Pure C11. No ESP-IDF includes.
 */
#ifndef CC_TYPES_H
#define CC_TYPES_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define CC_SPEC_VERSION "control-spec v13.8.1"

typedef int64_t cc_ms_t; /* monotonic ms since reset release (esp_timer on target) */
#define CC_NEVER ((cc_ms_t)INT64_MIN / 4)

/* ---- logical channels and sense terminals (§1.1, §2.3) ---- */
typedef enum { CC_W1 = 0, CC_Y1 = 1, CC_G = 2, CC_NCH = 3 } cc_ch_t;
/* Sense terminals. Channel terminals share their channel's index; RHSW is
 * the switched R node behind Q_M. */
typedef enum { CC_T_W1 = 0, CC_T_Y1 = 1, CC_T_G = 2, CC_T_RHSW = 3, CC_NTERM = 4 } cc_term_t;
typedef enum { CC_POS = 0, CC_NEG = 1 } cc_pol_t; /* R-positive / C-positive half-cycles */

/* ---- scheduler and deadlines (ms) ---- */
#define CC_CLASSIFY_PERIOD_MS 100   /* §1.2: classification every <= 100 ms */
#define CC_FAST_TICK_MS 1000        /* §1.2 */
#define CC_TICK10_MS 10             /* HAL contract: cc_core_tick10 runs at least every 10 ms */
#define CC_FULL_TICK_MS 10000       /* §1.2 */
#define CC_FULL_TICK_MAX_AGE_MS 12000 /* §1.3 kick check */
#define CC_CLASS_MAX_AGE_MS 200     /* §1.3 kick check */
#define CC_ACF_EDGE_MAX_AGE_MS 200  /* AC_FAIL edge timestamp must be within two classifications of its detection */
#define CC_T_AMB_MS 2000            /* §2.3 path B (lead ruling) */
#define CC_T_NO_OUT_MS 1000         /* §2.3 [proposal] */
#define CC_T_INTERLOCK_MS 300       /* §3.4 rule 2 */
#define CC_T_C_LOST_MS 1000         /* §2.4 */
#define CC_AC_CLEAR_MIN_MS 1000     /* §2.4: AC_FAIL clear >= 1 s */
#define CC_T_CHECK_MS 1000          /* §2.3.2 row 7 */
#define CC_T_RECHECK_MS (10 * 60 * 1000) /* §2.3.1 [proposal] */
#define CC_T_RECHECK_G_MS (60 * 60 * 1000) /* §2.3.1: after 60 min a G call may be interrupted (Q-FW-28) */
#define CC_DAILY_TEST_MS 1000       /* §2.3.2 row 7: daily master test REQ_M = 0 for <= 1 s */
#define CC_OP_PERSIST_MS (10 * 60 * 1000) /* §2.9: op_time persisted at least every 10 min */
#define CC_TRUST_RETURN_MS 10000    /* §2.3.2 [proposal] */
#define CC_ROW5_WINDOW_MS (60 * 60 * 1000) /* 3 row-5 opens in 1 h -> F_SENSE_HW */
#define CC_ROW5_MAX 3
#define CC_PROBE_X_TO_E5_MS 10000   /* §2.3.2 r1 */
#define CC_OPEN_IDLE_MS 10000       /* §2.3 idle open-wire check */
#define CC_PROOF_HOLD_QUAL_MS (10 * 60 * 1000) /* §2.3.2 proof_hold lift [proposal] */
#define CC_PROOF_HOLD_PROBE_GAP_MS (60 * 1000)
#define CC_OP_DAY_MS ((cc_ms_t)24 * 3600 * 1000) /* 24 h of op_time [proposal] */
#define CC_BOOT_HOLD_MS 60000       /* §3.2, §3.3 */
#define CC_G_FIRST_MS 1000          /* §3.5: G full >= 1 s before Y1 */
#define CC_LOW_DWELL_MS 10000       /* §2.4 */
#define CC_AC_SENSE_DWELL_MS 1000   /* §2.4 detector cross-check "> 1 s" */
#define CC_AC_XCHECK_MS 100         /* §2.4 no valid >= NO_AC (14.5 VAC, LOWPK) peak for 0.1 s */
/* Q-FW-45 (lead ruling): a status-valid v_ac below CC_V_AC_NO_AC with AC_FAIL
 * clear is missing evidence. The output state is held (no latch) for at most
 * the PFB backup-detector bound, power-architecture v7.9 delta R5 (1.666 s,
 * interface contract). Still low beyond it, with AC_FAIL clear: the
 * sensing-inconsistency fault F_AC_INCONS. */
#define CC_AC_UNCONF_MAX_MS 1666
/* The classification step period the board port runs cc_core_step at (the
 * sim's 100 ms). Round 5 (lead ruling): the hold may not exceed
 * CC_AC_UNCONF_MAX_MS, so it is rounded down to whole steps: F_AC_INCONS
 * latches at the first step from which one more step would exceed the bound
 * (1600 ms at 100 ms). A board port with a longer or jittery step period
 * must set this to its worst-case period. */
#define CC_CTRL_STEP_MS 100
/* Q-FW-49/51/52 (lead rulings; interface-contract §11c HU12 on hw/g2a-parts
 * @ 9ea32a5 and the round-8 poll alignment, #3 7645172253): PFB_OK
 * disagreeing with the expectation formed by the measured peaks for
 * > 100 ms on the 10 ms poll -> F_AC_INCONS. At AC return the comparison is
 * suspended until AC_OK re-qualifies, for at most the PFB bound (1666 ms),
 * then resumes. The monitor is cc_pfb.h (run qualification, dwell,
 * suspension). */
#define CC_PFB_XCHECK_MAX_MS 100
#define CC_PFB_RET_SUSPEND_MAX_MS CC_AC_UNCONF_MAX_MS
/* Q-FW-52 (lead ruling): the no-compare dead band, 7.84-10.31 V measured
 * V_AC peak, published by electronics (interface-contract §11a/HU12,
 * hw/g2a-parts @ fa0cec0): PFB_OK is 1 above 10.31 V and 0 below 7.84 V. */
#define CC_PFB_BAND_LO_VPK 7.84f
#define CC_PFB_BAND_HI_VPK 10.31f
/* Round 7 #1 (HU12 "V_AC_pk = 22 x V_CH0,max + 1.475 V", interface-contract
 * §11a CH0 row, hw/g2a-parts @ 7ad13eb): the measured V_AC peak comes from
 * ADS7953 CH0 (volts at the ADC pin), one sample at a time. */
#define CC_VAC_CH0_GAIN 22.0f
#define CC_VAC_CH0_OFFSET_V 1.475f
static inline float cc_vac_of_ch0(float v_ch0) { return CC_VAC_CH0_GAIN * v_ch0 + CC_VAC_CH0_OFFSET_V; }
typedef enum { CC_PFBL_NONE = 0, CC_PFBL_ABOVE, CC_PFBL_BELOW } cc_pfb_lvl_t;
/* Q-FW-48 (lead ruling): a proof that sees V_AC below NO_AC is inconclusive
 * (not counted). The retry waits for the line above V_LL for 10 s; three
 * consecutive inconclusive proofs raise the low-line advisory (HA-visible,
 * not an output fault).
 * Q-FW-50 (lead ruling): "above V_LL" = V_bus above the top of the operative
 * V_LL band, 16.62 V (band 16.33-16.62 V, parts-selection §18.1 /
 * interface-contract "Low line (operative, L4)" on hw/g2a-parts), plus the
 * V_bus measurement error: CH1 worst-case error 0.23 V, published by
 * electronics (interface-contract §11a, hw/g2a-parts @ fa0cec0). */
#define CC_V_BUS_ABOVE_LL 16.85f /* 16.62 V band top + 0.23 V CH1 worst-case error */
/* contract v0.8m CR-1 (hw/g2a-parts @ 7602bb0, §11a): the DU8 re-arm
 * threshold. A CH1 reading above it guarantees true V_bus >= U78 rising
 * threshold max + 38.9 mV (LL_OK = 1); 16.85 V does not (-10.9 mV). */
#define CC_V_BUS_REARM 16.90f
#define CC_LL_RETRY_MS 10000
#define CC_INCONCL_ADVISORY_N 3
#define CC_KICK_HOLD_AFTER_LG_MS 1000 /* §2.4 step 5 */
#define CC_A20_WARM_DWELL_MS (10 * 60 * 1000) /* §2.3.1 [proposal] */
#define CC_A13_DWELL_MS (5 * 60 * 1000)       /* §3.6 */
#define CC_Y1_EXT_CYCLES 3          /* §2.3.1: W1 blocked 3 cycles after TS_Y1 reads off */
#define CC_HOLD_TIMER_MIN_MS 1000   /* F_HOLD_TIMER: "well under 1.30 s" (firmware choice, Q-FW-10) */
/* Q-FW-63 (electronics #8 7687782643): power-up to reset release, calculated
 * <= ~261 ms, used as 300 ms until bench W8(f) measures it */
#define CC_HOLD_PRE_RESET_MS 300
/* Q-FW-63: a hold trip in the first 1.3 s after boot is never a fault
 * (residual integrator charge from a previous session is possible) */
#define CC_HOLD_BOOT_GRACE_MS 1300
#define CC_MAINS_HZ 60 /* contract §11 line frequency: 60 Hz only; other values are refused (round 9) */

/* Direct profile timers, §3.2 [proposal; Q-T1] */
#define CC_Y_MIN_OFF_MS (5 * 60 * 1000)
#define CC_Y_MIN_RUN_MS (5 * 60 * 1000)
#define CC_W_MIN_RUN_MS (4 * 60 * 1000)
#define CC_W_MIN_OFF_MS (2 * 60 * 1000)
#define CC_CHANGEOVER_DIRECT_MS (5 * 60 * 1000)
#define CC_Y_CYCLES_MAX 3
#define CC_Y_CYCLES_WINDOW_MS ((cc_ms_t)60 * 60 * 1000)
/* Round 3 F8: the Y1 edge follows its durable charge within this time (one
 * control step plus a worst-case flash op, HD-5 600 ms, rounded up), else
 * the charge is re-stamped. Entries stay counted for WINDOW + SLACK. */
#define CC_Y1_CHARGE_SLACK_MS 1000
#define CC_FAN_OVERRUN_MAX_S 300
/* Demand profile, §3.3 [proposal] */
#define CC_D_MIN_ON_MS (20 * 60 * 1000)
#define CC_D_MIN_OFF_MS (10 * 60 * 1000)
#define CC_CHANGEOVER_DEMAND_MS (60 * 60 * 1000)

/* ---- voltages (§2.3, §2.4) ---- */
/* Contract v0.8l LOWPK retune (parts-selection §15.1, interface-contract
 * §11 "No PF, LOWPK or AC_FAIL at steady 17.5 VAC"): LOWPK 14.5 VAC nominal,
 * band 14.06-14.94 VAC. NO_AC follows the LOWPK nominal (was 16.0, the old
 * nominal); SENSE_LO = LOWPK min 14.06 - E_VAC 0.53 = 13.53, rounded down
 * (was 15.0 = 15.52 - 0.53). control-spec.md §2.1. */
#define CC_V_AC_NO_AC 14.5f
#define CC_V_AC_LOW_ENTER 18.7f
#define CC_V_AC_LOW_EXIT 19.2f   /* also the re-arm minimum */
#define CC_V_AC_SENSE_HI 19.0f
#define CC_V_AC_SENSE_LO 13.5f
#define CC_V_BUS_SENSE_HI 19.0f
#define CC_V_BUS_SENSE_LO 13.0f
#define CC_V_OFF_MAX 1.5f
#define CC_V_BURST_MIN 8.0f      /* burst |v_RC| >= 8 V */

/* ---- classification bands, §2.3 (OPEN and PROBE bands [prov]) ---- */
#define CC_E_POWERED_MIN 0.80f
#define CC_E_OFF_MAX 0.10f
#define CC_E_OPEN_MAX_LO 0.15f
#define CC_E_OPEN_MAX_HI 0.70f
#define CC_E_OPEN_MIN 0.05f
#define CC_E_PROBE_LO 0.20f
#define CC_E_PROBE_HI 0.60f

/* ---- temperatures in 0.1 degC ---- */
typedef int16_t cc_c10_t;
#define CC_FROST_SP_MIN_C10 50   /* §2.6 floor 5.0 degC [prov TH3] */
#define CC_FROST_SP_MAX_C10 120  /* §2.6 */
#define CC_FROST_SP_DEFAULT_C10 50
#define CC_FROST_HYST_C10 5      /* §3.6 */
#define CC_A13_DEFAULT_C10 70    /* §3.6 */
#define CC_A13_MIN_C10 50
#define CC_A13_MAX_C10 150
#define CC_A13_CLEAR_HYST_C10 10
#define CC_A20_WARM_C10 100      /* §2.3.1 [proposal] */

typedef enum { CC_PROFILE_DIRECT = 0, CC_PROFILE_DEMAND = 1 } cc_profile_t;
typedef enum { CC_MODE_OFF = 0, CC_MODE_HEAT, CC_MODE_COOL, CC_MODE_FAN } cc_mode_t;
typedef enum { CC_FAN_AUTO = 0, CC_FAN_ON } cc_fan_t;
typedef enum { CC_CONTROL_NORMAL = 0, CC_CONTROL_SAFE_MODE, CC_CONTROL_COMMISSIONING } cc_control_t;
typedef enum {
  CC_POWER_OK = 0,
  CC_POWER_DC_INJECTED,
  CC_POWER_LOW,
  CC_POWER_LOST,
  CC_POWER_SHUTDOWN
} cc_power_t;

typedef enum {
  CC_CALL_NOT_CALLING = 0,
  CC_CALL_WAITING,
  CC_CALL_HELD,
  CC_CALL_CALLING,
  CC_CALL_ENDING,
  CC_CALL_FAULTED
} cc_call_t;

typedef enum {
  CC_R_NONE = 0,
  /* timer reasons: carry remaining_s */
  CC_R_BOOT,
  CC_R_ADMISSION,
  CC_R_MIN_OFF,
  CC_R_CHANGEOVER,
  CC_R_CYCLES,
  CC_R_MIN_RUN,
  CC_R_OVERRUN,
  /* condition reasons: never carry a primary time */
  CC_R_NOT_READY,
  CC_R_FAULT,
  CC_R_NO_AC,
  CC_R_OTHER_ON,
  CC_R_W1_EXTERNAL,
  CC_R_Y1_EXTERNAL,
  CC_R_NO_TEMP,
  CC_R_DP_RISK,
  CC_R_DP_INPUT,
  CC_R_FROST,
  CC_R_FAN_FAULT,
  CC_R_FAN_FIRST, /* §3.5 "sequence" row; shown as WAITING (Q-FW-7) */
  CC_R_CHECKING,
  CC_R__COUNT
} cc_reason_t;

static inline bool cc_reason_is_timer(cc_reason_t r) {
  return r == CC_R_BOOT || r == CC_R_ADMISSION || r == CC_R_MIN_OFF || r == CC_R_CHANGEOVER ||
         r == CC_R_CYCLES || r == CC_R_MIN_RUN || r == CC_R_OVERRUN;
}

typedef enum {
  CC_MO_NONE = 0,
  CC_MO_CALL_END,
  CC_MO_BOOT,
  CC_MO_POWER_DIP,
  CC_MO_PROTECTIVE_STOP,
  CC_MO_FAULT
} cc_minoff_cause_t;

typedef enum { CC_ADM_BOOT = 0, CC_ADM_AC_RETURN, CC_ADM_CHECK, CC_ADM_RELEASE } cc_adm_cause_t;

/* TS_STATE_x (§2.3) */
typedef enum {
  CC_TS_NO_AC = 0,
  CC_TS_AMBIGUOUS,
  CC_TS_FULL,
  CC_TS_HALF_POS,
  CC_TS_HALF_NEG,
  CC_TS_OFF,
  CC_TS_OPEN
} cc_ts_t;

/* Per-polarity class of one half-cycle or one polarity of a window (§2.3). */
typedef enum {
  CC_PC_INVALID = 0, /* not enough valid evidence */
  CC_PC_POWERED,
  CC_PC_OFF,
  CC_PC_OPEN,
  CC_PC_AMBIGUOUS
} cc_pc_t;

/* Per-polarity reading of TS_RHSW at the probe and proof (§2.3.2 step 4). */
typedef enum { CC_RHO_X = 0, CC_RHO_O, CC_RHO_A, CC_RHO_P, CC_RHO_H, CC_RHO_W } cc_rho_t;

typedef enum {
  CC_OUT_NOT_PRESENT = 0,
  CC_OUT_BENCH,
  CC_OUT_NO_AC,
  CC_OUT_UNKNOWN,
  CC_OUT_AMBIGUOUS,
  CC_OUT_FULL,
  CC_OUT_HALF_POS,
  CC_OUT_HALF_NEG,
  CC_OUT_OFF,
  CC_OUT_OPEN
} cc_out_t;

typedef enum {
  CC_SRC_NONE = 0,
  CC_SRC_THERMOSTAT,
  CC_SRC_UNREQUESTED,
  CC_SRC_CHECKING,
  CC_SRC_STUCK_ON,
  CC_SRC_EXTERNAL,
  CC_SRC_UNRESOLVED,
  CC_SRC_NOT_RESPONDING,
  CC_SRC_UNKNOWN
} cc_src_t;

typedef enum {
  CC_M_OPEN = 0,
  CC_M_ADMITTING,
  CC_M_PROBING,
  CC_M_PROVING,
  CC_M_CLOSED,
  CC_M_CLOSED_HOM,
  CC_M_CHECK
} cc_master_t;

typedef enum { CC_MOPEN_ARM = 0, CC_MOPEN_AC_LOSS, CC_MOPEN_FAULT, CC_MOPEN_CONFIG } cc_mopen_t;

typedef enum {
  CC_CT_BOOT = 0,
  CC_CT_AC_RETURN,
  CC_CT_RECHECK,
  CC_CT_INSTALLER_CLEAR,
  CC_CT_TRUST_RETURN,
  CC_CT_RELEASED,
  CC_CT_HEAT_ON_MASTER,
  CC_CT__COUNT
} cc_close_type_t;

typedef enum { CC_CLS_FULL = 0, CC_CLS_HALF_POS, CC_CLS_HALF_NEG } cc_cls_t;

typedef enum { CC_Y1LOAD_UNKNOWN = 0, CC_Y1LOAD_CONTACTOR_QUALIFIED, CC_Y1LOAD_ELECTRONIC } cc_y1_load_t;

/* Short / fault kinds held per channel (K and E1-E3 kinds, §5.3). */
typedef enum {
  CC_CK_NONE = 0,
  CC_CK_STUCK_ON,
  CC_CK_UNRESOLVED
} cc_short_kind_t;

typedef enum {
  CC_CAUSE_NONE = 0,
  CC_CAUSE_BACKFEED,
  CC_CAUSE_AMBIGUOUS,
  CC_CAUSE_MASKED,
  CC_CAUSE_MASK_CHANGED,
  CC_CAUSE_UNEXPLAINED,
  CC_CAUSE_INTERRUPTED,
  CC_CAUSE_INCOMPLETE,
  CC_CAUSE_ABORT,
  CC_CAUSE_NO_OUTPUT,
  CC_CAUSE_HALF_OUTPUT
} cc_cause_t;

#ifdef __cplusplus
}
#endif
#endif
