#include "cc/cc_climate.h"

#include <math.h>

bool cc_hyst_heat(cc_profile_t p, bool prev, cc_c10_t t, cc_c10_t sp) {
  const int on = sp - 3;
  const int off = p == CC_PROFILE_DIRECT ? sp + 2 : sp - 1;
  if (t <= on) return true;
  if (t >= off) return false;
  return prev;
}

bool cc_hyst_cool(cc_profile_t p, bool prev, cc_c10_t t, cc_c10_t sp) {
  const int on = sp + 3;
  const int off = p == CC_PROFILE_DIRECT ? sp - 2 : sp + 1;
  if (t >= on) return true;
  if (t <= off) return false;
  return prev;
}

cc_set_result_t cc_frost_validate_c10(cc_role_t role, int c10) {
  if (role == CC_ROLE_USER) return CC_SET_REJECTED_ROLE;
  if (c10 < CC_FROST_SP_MIN_C10) return CC_SET_REJECTED_BELOW_FLOOR;
  if (c10 > CC_FROST_SP_MAX_C10) return CC_SET_REJECTED_OUT_OF_RANGE;
  return CC_SET_OK;
}

cc_set_result_t cc_frost_validate_f(cc_role_t role, int f, cc_c10_t *c10_out) {
  if (role == CC_ROLE_USER) return CC_SET_REJECTED_ROLE;
  /* range first (finding 11): the conversion below only sees 41..53 F, so
   * no public input can overflow it */
  if (f < 41) return CC_SET_REJECTED_BELOW_FLOOR;
  if (f > 53) return CC_SET_REJECTED_OUT_OF_RANGE;
  /* (f - 32) * 5/9 in tenths, rounded half away from zero (num >= 450) */
  const int num = (f - 32) * 50;
  const int c10 = (num + 4) / 9;
  cc_set_result_t r = cc_frost_validate_c10(role, c10);
  if (r == CC_SET_OK && c10_out) *c10_out = (cc_c10_t)c10;
  return r;
}

cc_c10_t cc_frost_boot_value(int persisted_c10, bool *a15) {
  *a15 = false;
  if (persisted_c10 < CC_FROST_SP_MIN_C10) {
    *a15 = true;
    return CC_FROST_SP_MIN_C10;
  }
  if (persisted_c10 > CC_FROST_SP_MAX_C10) {
    *a15 = true;
    return CC_FROST_SP_DEFAULT_C10;
  }
  return (cc_c10_t)persisted_c10;
}

bool cc_lowlimit_setting_ok(cc_c10_t setting_c10, cc_c10_t frost_sp_c10) { return setting_c10 < frost_sp_c10; }

cc_frost_t cc_frost_step(cc_frost_sm_t *f, bool enabled, bool w1_configured, bool src_valid, cc_c10_t t_frost,
                         cc_c10_t sp, bool min_run_met) {
  if (!enabled || !w1_configured) {
    f->state = CC_FROST_DISABLED;
    return f->state;
  }
  if (!src_valid) {
    /* Frost cannot act without a valid frost-eligible source (A1). */
    f->state = CC_FROST_NO_SOURCE;
    return f->state;
  }
  if (f->state == CC_FROST_DISABLED || f->state == CC_FROST_NO_SOURCE) f->state = CC_FROST_ARMED;
  if (f->state == CC_FROST_ARMED && t_frost <= sp - CC_FROST_HYST_C10)
    f->state = CC_FROST_ACTIVE;
  else if (f->state == CC_FROST_ACTIVE && t_frost >= sp + CC_FROST_HYST_C10 && min_run_met)
    f->state = CC_FROST_ARMED;
  return f->state;
}

bool cc_a13_step(cc_a13_t *a, cc_ms_t now, bool src_valid, cc_c10_t t_frost, cc_c10_t limit, bool frost_active) {
  if (src_valid && t_frost < limit) {
    if (a->below_since == 0 && !a->raised) a->below_since = now ? now : 1;
  } else {
    a->below_since = 0;
  }
  if (frost_active) a->raised = true;
  if (a->below_since && now - a->below_since >= CC_A13_DWELL_MS) a->raised = true;
  if (a->raised && !frost_active && src_valid && t_frost >= limit + CC_A13_CLEAR_HYST_C10) {
    a->raised = false;
    a->below_since = 0;
  }
  return a->raised;
}

float cc_dewpoint_c(float t, float rh) {
  const float a = 17.62f, b = 243.12f;
  if (rh <= 0.0f) rh = 0.01f;
  const float g = logf(rh / 100.0f) + a * t / (b + t);
  return b * g / (a - g);
}

cc_dp_t cc_dp_step(cc_dp_sm_t *d, cc_ms_t now, bool enabled, bool inputs_ok, float t_raw, float rh_raw,
                   float t_surf) {
  if (!enabled) {
    d->inhibited = false;
    d->release_since = 0;
    return CC_DP_OK;
  }
  if (!inputs_ok) {
    /* Old/missing input: held, and the release hold restarts. */
    d->release_since = 0;
    return CC_DP_INPUT;
  }
  const float margin = t_surf - cc_dewpoint_c(t_raw, rh_raw);
  if (margin < CC_DP_INHIBIT_MARGIN_C) {
    d->inhibited = true;
    d->release_since = 0;
  } else if (d->inhibited) {
    if (margin >= CC_DP_RELEASE_MARGIN_C) {
      if (!d->release_since) d->release_since = now ? now : 1;
      if (now - d->release_since >= CC_DP_RELEASE_HOLD_MS) {
        d->inhibited = false;
        d->release_since = 0;
      }
    } else {
      d->release_since = 0;
    }
  }
  return d->inhibited ? CC_DP_RISK : CC_DP_OK;
}
