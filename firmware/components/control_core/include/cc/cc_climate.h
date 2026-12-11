/*
 * Demand hysteresis (§3.2/§3.3), frost floor and A13 (§2.6, §3.6),
 * dew-point backstop (§4). Pure functions and small state machines.
 */
#ifndef CC_CLIMATE_H
#define CC_CLIMATE_H

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ---- hysteresis (deci-degC) ---- */
bool cc_hyst_heat(cc_profile_t p, bool prev, cc_c10_t t, cc_c10_t sp);
bool cc_hyst_cool(cc_profile_t p, bool prev, cc_c10_t t, cc_c10_t sp);

/* ---- frost setting (§2.6) ---- */
typedef enum { CC_ROLE_USER = 0, CC_ROLE_ADMIN, CC_ROLE_INSTALLER } cc_role_t;
typedef enum {
  CC_SET_OK = 0,
  CC_SET_REJECTED_BELOW_FLOOR,
  CC_SET_REJECTED_OUT_OF_RANGE,
  CC_SET_REJECTED_ROLE
} cc_set_result_t;

cc_set_result_t cc_frost_validate_c10(cc_role_t role, int c10);
/* °F entry (whole degrees, 41-53 offered). Converts with rounding to 0.1 °C. */
cc_set_result_t cc_frost_validate_f(cc_role_t role, int f, cc_c10_t *c10_out);
/* Boot check: a persisted value below the floor runs at the floor and raises A15.
 * Above the range (corrupt) runs at the default and raises A15 (Q-FW-15). */
cc_c10_t cc_frost_boot_value(int persisted_c10, bool *a15);
/* Low-limit record (§2.7): setting_c >= FROST_SP is refused. */
bool cc_lowlimit_setting_ok(cc_c10_t setting_c10, cc_c10_t frost_sp_c10);

typedef enum { CC_FROST_DISABLED = 0, CC_FROST_ARMED, CC_FROST_ACTIVE, CC_FROST_NO_SOURCE } cc_frost_t;
typedef struct {
  cc_frost_t state;
} cc_frost_sm_t;
/* min_run_met: W_MIN_RUN / D_MIN_ON met for the frost call (only gates active -> armed). */
cc_frost_t cc_frost_step(cc_frost_sm_t *f, bool enabled, bool w1_configured, bool src_valid, cc_c10_t t_frost,
                         cc_c10_t sp, bool min_run_met);

typedef struct {
  bool raised;
  cc_ms_t below_since;
} cc_a13_t;
bool cc_a13_step(cc_a13_t *a, cc_ms_t now, bool src_valid, cc_c10_t t_frost, cc_c10_t limit, bool frost_active);

/* ---- dew point (§4) ---- */
#define CC_DP_INHIBIT_MARGIN_C 2.0f
#define CC_DP_RELEASE_MARGIN_C 3.0f
#define CC_DP_RELEASE_HOLD_MS (15 * 60 * 1000)
float cc_dewpoint_c(float t_c, float rh_pct);

typedef enum { CC_DP_OK = 0, CC_DP_RISK, CC_DP_INPUT } cc_dp_t;
typedef struct {
  bool inhibited;
  cc_ms_t release_since;
} cc_dp_sm_t;
/* inputs_ok: every input fresh (within DP_MAX_AGE), present and not faulted. */
cc_dp_t cc_dp_step(cc_dp_sm_t *d, cc_ms_t now, bool enabled, bool inputs_ok, float t_raw, float rh_raw,
                   float t_surf);

#ifdef __cplusplus
}
#endif
#endif
