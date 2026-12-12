/*
 * Last-gasp energy admission and shutdown sequence (§2.4; power v7.5 §3.2
 * code block, normative; unchanged in v7.6).
 */
#ifndef CC_LASTGASP_H
#define CC_LASTGASP_H

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_LG_V_OCV_MIN 1.75f      /* usable-energy floor */
#define CC_LG_V0_RING_OFFSET 0.021f
#define CC_LG_V0_NO_HISTORY 2.55f  /* charger maximum, VCHG 2.5 V + 2 % */
#define CC_LG_C_DERATE 1.1f
#define CC_LG_COLD_FACTOR 0.95f
#define CC_LG_COLD_C 5.0f
#define CC_LG_READ_ERR 0.020f
/* E_lb, the energy term of V_STOP (J). 0.15 J in power v7.5 §3.2; 0.16 J by
 * lead ruling Q-E17 (#3) for option E: max(0.15, 0.09 * HA rail W / eta) =
 * 0.157 J with the S31 radio (hardware/power/holdup_e.py @ cdf3b13). */
#define CC_LG_E_LB_J 0.16f
#define CC_LG_EARLIEST_STOP 0.077f
#define CC_LG_EFF 0.85f
#define CC_LG_E_PERSIST_J 0.41f
#define CC_LG_E_HA_J 0.67f
#define CC_LG_E_NTFY_J 1.56f
#define CC_LG_DEGRADED_F 10.0f
#define CC_LG_READY_V 2.39f
#define CC_LG_FLASH_BUDGET_MS 600
#define CC_LG_PERSIST_BUDGET_MS 300
#define CC_LG_HA_BUDGET_MS 800
#define CC_LG_NTFY_BUDGET_MS 2500
#define CC_LG_STEP1_BUDGET_MS 100

/* Ring of 10 ms V_SUP means. The spec's 100 ms of pre-edge history must
 * still be in the ring when the classification that sees AC_FAIL runs (up
 * to one step, <= 100 ms, after the edge), so it holds 320 ms (finding 13). */
#define CC_VRING_N 32
typedef struct {
  float mean[CC_VRING_N];
  bool valid[CC_VRING_N];
  cc_ms_t t[CC_VRING_N]; /* end time of each 10 ms mean (0 when pushed without a time) */
  unsigned head; /* next write */
  unsigned n;
} cc_vring_t;

void cc_vring_init(cc_vring_t *r);
void cc_vring_push(cc_vring_t *r, float mean, bool valid);
void cc_vring_push_at(cc_vring_t *r, cc_ms_t t, float mean, bool valid);
/* Copy into *out only the means that ended at or before the AC_FAIL edge,
 * oldest first, so that out's slot 0 is the mean covering 0-10 ms before the
 * edge. Means that break the cadence contract below (round 2 F13) are
 * copied as invalid: RING_VALID then fails rather than read the wrong
 * slice. An edge
 * time of CC_NEVER gives an empty ring (no history). */
void cc_vring_snapshot_before(const cc_vring_t *r, cc_ms_t edge, cc_vring_t *out);
/* Round 2 F13: the cadence contract the snapshot enforces (10 ms means). */
#define CC_VRING_PERIOD_MS 10
#define CC_VRING_TOL_MS 2
/* Mean k slots back (0 = most recent, covering 0-10 ms before now). */
bool cc_vring_get(const cc_vring_t *r, unsigned k, float *v);
/* RING_VALID: >= 6 consecutive valid means covering 0-60 ms before the edge. */
bool cc_vring_valid(const cc_vring_t *r);
/* V0_meas: the mean taken 50-60 ms before the edge. */
bool cc_vring_v0(const cc_vring_t *r, float *v0);
/* V_MAX50: highest of the last five means that are valid and finite; NAN
 * when there is none (no valid live sample: fail-safe in cc_lg_step). */
float cc_vring_max50(const cc_vring_t *r);

typedef struct {
  bool ring_valid;
  bool guaranteed; /* LG_GUARANTEED */
  float v0_hi, c_low, v_req, v_stop;
} cc_lg_params_t;

void cc_lg_params(bool ring_valid, float v0_meas, float c_est, float cell_ntc_c, bool holdup_ready,
                  cc_lg_params_t *p);
float cc_lg_e_adm(const cc_lg_params_t *p, float v_max50);

typedef enum {
  CC_LG_STEP_ALL_OFF = 1,
  CC_LG_STEP_FLASH,
  CC_LG_STEP_PERSIST,
  CC_LG_STEP_HA,
  CC_LG_STEP_NTFY,
  CC_LG_STEP_RELEASE,
  CC_LG_STEP_DONE
} cc_lg_step_t;

typedef struct {
  cc_lg_params_t p;
  cc_lg_step_t step;
  cc_ms_t t_commit, t_step;
  bool persist_admitted, persist_done, persist_abandoned;
  bool ha_admitted, ha_attempted;
  bool ntfy_admitted, ntfy_attempted;
  bool stop_early;
  bool released;
  cc_ms_t t_released;
} cc_lg_t;

/* Inputs per sequencer step (the device runs it every 10 ms in shutdown). */
typedef struct {
  float v_max50;
  bool flash_busy;      /* an in-flight flash op not yet finished */
  bool persist_busy;    /* page writes still running */
  bool ha_session_open; /* HA session already open */
  bool ha_busy;
  bool ntfy_enabled;
  bool ntfy_busy;
} cc_lg_in_t;

typedef enum {
  CC_LGA_NONE = 0,
  CC_LGA_START_PERSIST,
  CC_LGA_START_HA,
  CC_LGA_START_NTFY,
  CC_LGA_ABORT_TX,     /* V_STOP stop during HA / ntfy */
  CC_LGA_RELEASE       /* drop RUN_HOLD */
} cc_lg_action_t;

void cc_lg_begin(cc_lg_t *lg, const cc_lg_params_t *p, cc_ms_t now);
cc_lg_action_t cc_lg_step(cc_lg_t *lg, cc_ms_t now, const cc_lg_in_t *in);
/* Persist page loop: may another page start? (over 0.3 s stop between pages) */
bool cc_lg_persist_may_continue(const cc_lg_t *lg, cc_ms_t now);

/* Shutdown record (<= 512 B) into a pre-erased sector: page writes only, no
 * erase; payload then CRC32 in the last 4 bytes, so a record cut between
 * pages fails its CRC. Returns pages written; sets persist_abandoned. */
#define CC_LG_PAGE 64u
#define CC_LG_REC_MAX 512u
typedef int (*cc_lg_page_write_fn)(void *ctx, unsigned page, const void *data, size_t len);
typedef cc_ms_t (*cc_lg_now_fn)(void *ctx);
unsigned cc_lg_persist_record(cc_lg_t *lg, void *ctx, cc_lg_now_fn now, cc_lg_page_write_fn wr, const void *payload,
                              size_t len);
/* Check a shutdown record read back at boot. */
bool cc_lg_record_valid(const void *sector, size_t len);

#ifdef __cplusplus
}
#endif
#endif
