#include "cc/cc_sense.h"

#include <math.h>
#include <string.h>

#define SQRT2 1.41421356f
#define PI_F 3.14159265f

float cc_burst_e(const cc_burst_t *b, cc_term_t t, float *v_rc_out, float *v_tc_out) {
  const int k = 2 + (int)t; /* sample slot */
  const float r = b->v_r1 + (b->v_r2 - b->v_r1) * (float)(k - 1) / 5.0f;
  const float c = b->v_c1 + (b->v_c2 - b->v_c1) * (float)k / 7.0f;
  const float vrc = r - c;
  const float vtc = b->v_t[t] - c;
  if (v_rc_out) *v_rc_out = vrc;
  if (v_tc_out) *v_tc_out = vtc;
  if (fabsf(vrc) < 1e-6f) return NAN;
  return vtc / vrc;
}

static float burst_vrc_mid(const cc_burst_t *b) {
  return 0.5f * (b->v_r1 + b->v_r2) - 0.5f * (b->v_c1 + b->v_c2);
}

static bool near_rail(const cc_sense_cfg_t *cfg, float v) {
  const float m = 0.01f * (cfg->fs_hi - cfg->fs_lo);
  return v <= cfg->fs_lo + m || v >= cfg->fs_hi - m;
}

static bool burst_rail(const cc_sense_cfg_t *cfg, const cc_burst_t *b) {
  if (near_rail(cfg, b->v_c1) || near_rail(cfg, b->v_r1) || near_rail(cfg, b->v_r2) || near_rail(cfg, b->v_c2))
    return true;
  for (int t = 0; t < CC_NTERM; t++)
    if (near_rail(cfg, b->v_t[t])) return true;
  return false;
}

/* The "slope" allowance is not defined numerically in the spec (Q-FW-1).
 * Firmware uses the maximum sine slew over the sample spacing:
 * 2*pi*f*Vpk*dt, dt = 5/7 of the burst for R (slots 1..6) and the whole
 * burst for C (slots 0..7). */
static bool burst_step(const cc_sense_cfg_t *cfg, const cc_burst_t *b, float vpk_ref, uint16_t hz) {
  const float fs1 = 0.01f * (cfg->fs_hi - cfg->fs_lo);
  const float w = 2.0f * PI_F * (float)hz * vpk_ref * 1e-6f;
  const float slope_r = w * cfg->burst_us * 5.0f / 7.0f;
  const float slope_c = w * cfg->burst_us;
  return fabsf(b->v_r2 - b->v_r1) > slope_r + fs1 || fabsf(b->v_c2 - b->v_c1) > slope_c + fs1;
}

/* Every sample and every terminal's e finite (review finding 2). NaN fails
 * every comparison, so without this a NaN burst would pass the step and rail
 * checks and an all-NaN terminal would keep e_min = +Inf ("powered"). */
static bool burst_finite(const cc_burst_t *b) {
  if (!isfinite(b->v_r1) || !isfinite(b->v_r2) || !isfinite(b->v_c1) || !isfinite(b->v_c2) ||
      !isfinite(b->phase_deg))
    return false;
  for (int t = 0; t < CC_NTERM; t++) {
    if (!isfinite(b->v_t[t])) return false;
    if (!isfinite(cc_burst_e(b, (cc_term_t)t, NULL, NULL))) return false;
  }
  return true;
}

cc_bv_t cc_burst_validity(const cc_sense_cfg_t *cfg, const cc_burst_t *b, float half_peak, float vpk_ref,
                          uint16_t mains_hz) {
  if (!burst_finite(b)) return CC_BV_NONFINITE;
  if (burst_step(cfg, b, vpk_ref, mains_hz)) return CC_BV_RC_STEP;
  if (burst_rail(cfg, b)) return CC_BV_RAIL;
  const float v = fabsf(burst_vrc_mid(b));
  if (v < CC_V_BURST_MIN) return CC_BV_LOW_ABS;
  if (v < 0.70f * half_peak) return CC_BV_LOW_PCT;
  return CC_BV_OK;
}

cc_pc_t cc_class_from_e(float e_min, float e_max, float v_peak, bool coverage) {
  /* no finite evidence (e.g. no valid sample for this terminal): never a class */
  if (!isfinite(e_min) || !isfinite(e_max) || !isfinite(v_peak)) return CC_PC_INVALID;
  if (e_min >= CC_E_POWERED_MIN) return CC_PC_POWERED;
  if (e_max <= CC_E_OFF_MAX && v_peak <= CC_V_OFF_MAX && coverage) return CC_PC_OFF;
  if (e_max >= CC_E_OPEN_MAX_LO && e_max <= CC_E_OPEN_MAX_HI && e_min >= CC_E_OPEN_MIN) return CC_PC_OPEN;
  return CC_PC_AMBIGUOUS;
}

bool cc_off_coverage(const float *phases, size_t n) {
  if (n == 0) return false;
  if (phases[0] > CC_COV_WIN_START_DEG + CC_COV_EDGE_DEG) return false;
  if (phases[n - 1] < CC_COV_WIN_END_DEG - CC_COV_EDGE_DEG) return false;
  for (size_t i = 1; i < n; i++)
    if (phases[i] - phases[i - 1] > CC_COV_GAP_DEG) return false;
  return true;
}

/* Every sample finite (the peak needs no e: a burst with v_RC = 0, a dead
 * line, is a valid 0 V peak sample; round 6 / HU12: otherwise a lost line
 * would never yield peak_ok halves and BELOW could never form). */
static bool samples_finite(const cc_burst_t *b) {
  if (!isfinite(b->v_r1) || !isfinite(b->v_r2) || !isfinite(b->v_c1) || !isfinite(b->v_c2) ||
      !isfinite(b->phase_deg))
    return false;
  for (int t = 0; t < CC_NTERM; t++)
    if (!isfinite(b->v_t[t])) return false;
  return true;
}

void cc_half_classify(const cc_sense_cfg_t *cfg, const cc_burst_t *b, size_t n, float v_ac_rms, uint16_t mains_hz,
                      cc_ms_t t_end, cc_half_t *out) {
  memset(out, 0, sizeof(*out));
  out->t_end = t_end;
  if (n > CC_HALF_MAX_BURSTS) n = CC_HALF_MAX_BURSTS;
  const float vpk_ref = v_ac_rms * SQRT2;

  /* Peak over bursts that pass the step and rail checks. */
  float peak = 0.0f, peak_signed = 0.0f;
  unsigned npk = 0;
  for (size_t i = 0; i < n; i++) {
    if (!samples_finite(&b[i]) || burst_step(cfg, &b[i], vpk_ref, mains_hz) || burst_rail(cfg, &b[i])) continue;
    npk++;
    const float v = burst_vrc_mid(&b[i]);
    if (fabsf(v) > peak) {
      peak = fabsf(v);
      peak_signed = v;
    }
  }
  /* Round 6 #4 (HU12): the first sample above the PFB band in this half */
  out->t_first_above = CC_NEVER;
  out->first_above_deg = NAN;
  int64_t first_us = 0;
  for (size_t i = 0; i < n; i++) {
    if (!samples_finite(&b[i]) || burst_step(cfg, &b[i], vpk_ref, mains_hz) || burst_rail(cfg, &b[i])) continue;
    if (!(fabsf(burst_vrc_mid(&b[i])) > CC_PFB_BAND_HI_VPK)) continue;
    if (isnan(out->first_above_deg) || b[i].phase_deg < out->first_above_deg) {
      out->first_above_deg = b[i].phase_deg;
      first_us = b[i].t_us;
    }
  }
  if (!isnan(out->first_above_deg) && first_us > 0) {
    /* stamped by the board port: ceil(sample time, ms) */
    out->t_first_above = (cc_ms_t)((first_us + 999) / 1000);
  } else if (!isnan(out->first_above_deg) && mains_hz > 0) {
    /* unstamped: from t_end (floor of the true end, so up to 1 ms early)
     * and the phase, + 1 ms so it is never before the sample (never a
     * comparison too soon); up to 2 ms late. */
    const double before_end = (500.0 / (double)mains_hz) * (1.0 - (double)out->first_above_deg / 180.0);
    out->t_first_above = t_end - (cc_ms_t)floor(before_end) + 1;
  }
  out->peak_rc = peak;
  out->peak_ok = npk >= CC_HALF_MIN_VALID_BURSTS;
  out->pol = peak_signed >= 0.0f ? CC_POS : CC_NEG;
  out->ref_mismatch = vpk_ref > 0.0f && fabsf(peak - vpk_ref) > CC_SENSE_REF_TOL * vpk_ref;

  float phases[CC_HALF_MAX_BURSTS];
  size_t nv = 0;
  for (int t = 0; t < CC_NTERM; t++) {
    out->t[t].e_min = INFINITY;
    out->t[t].e_max = -INFINITY;
  }
  for (size_t i = 0; i < n; i++) {
    if (cc_burst_validity(cfg, &b[i], peak, vpk_ref, mains_hz) != CC_BV_OK) continue;
    phases[nv++] = b[i].phase_deg;
    for (int t = 0; t < CC_NTERM; t++) {
      float vrc, vtc;
      float e = cc_burst_e(&b[i], (cc_term_t)t, &vrc, &vtc); /* finite: checked by validity */
      if (e < out->t[t].e_min) out->t[t].e_min = e;
      if (e > out->t[t].e_max) out->t[t].e_max = e;
      if (fabsf(vtc) > out->t[t].v_peak) out->t[t].v_peak = fabsf(vtc);
    }
  }
  out->n_valid = (uint8_t)nv;
  out->valid = nv >= CC_HALF_MIN_VALID_BURSTS;
  /* insertion sort of phases */
  for (size_t i = 1; i < nv; i++) {
    float x = phases[i];
    size_t j = i;
    while (j > 0 && phases[j - 1] > x) {
      phases[j] = phases[j - 1];
      j--;
    }
    phases[j] = x;
  }
  const bool cov = cc_off_coverage(phases, nv);
  for (int t = 0; t < CC_NTERM; t++) {
    out->t[t].coverage = cov;
    out->t[t].pc = out->valid ? cc_class_from_e(out->t[t].e_min, out->t[t].e_max, out->t[t].v_peak, cov)
                              : CC_PC_INVALID;
  }
}

void cc_sense_init(cc_sense_t *s, uint16_t mains_hz, cc_ms_t now) {
  memset(s, 0, sizeof(*s));
  s->mains_hz = mains_hz;
  s->last_ac_ok_ms = now; /* the first 0.1 s after start is not a cross-check loss */
}

void cc_sense_push(cc_sense_t *s, const cc_half_t *h) {
  s->ring[s->head] = *h;
  s->head = (s->head + 1) % CC_WIN_HALVES;
  if (s->n < CC_WIN_HALVES) s->n++;
  if (h->ref_mismatch) {
    s->ref_bad_run++;
    s->ref_good_run = 0;
    if (s->ref_bad_run >= CC_SENSE_REF_COUNT) s->f_sense_ref = true;
  } else {
    s->ref_good_run++;
    s->ref_bad_run = 0;
    if (s->f_sense_ref && s->ref_good_run >= CC_SENSE_REF_CLEAR_COUNT) s->f_sense_ref = false;
  }
  if (h->valid && h->peak_rc >= CC_V_AC_NO_AC * SQRT2) s->last_ac_ok_ms = h->t_end;
}

cc_ts_t cc_ts_from_pols(bool valid_pos, cc_pc_t pos, bool valid_neg, cc_pc_t neg, bool f_sense_ref) {
  if (f_sense_ref || !valid_pos || !valid_neg) return CC_TS_AMBIGUOUS;
  if (pos == CC_PC_POWERED && neg == CC_PC_POWERED) return CC_TS_FULL;
  if (pos == CC_PC_POWERED && neg != CC_PC_INVALID) return CC_TS_HALF_POS;
  if (neg == CC_PC_POWERED && pos != CC_PC_INVALID) return CC_TS_HALF_NEG;
  if (pos == CC_PC_OFF && neg == CC_PC_OFF) return CC_TS_OFF;
  if (pos == CC_PC_OPEN && neg == CC_PC_OPEN) return CC_TS_OPEN;
  return CC_TS_AMBIGUOUS;
}

/* Rh_sw per-polarity reading (§2.3.2 step 4 table). Mixed half-cycles in one
 * polarity are read conservatively (Q-FW-5): anything reaching above the
 * PROBE band is H, anything else outside it is A. */
cc_rho_t cc_rho_from_pol(bool valid, cc_pc_t pc, float e_lo, float e_hi, bool f_sense_ref) {
  if (!valid || f_sense_ref) return CC_RHO_X;
  if (pc == CC_PC_OFF) return CC_RHO_O;
  if (pc == CC_PC_POWERED) return CC_RHO_W;
  if (e_lo >= CC_E_PROBE_LO && e_hi <= CC_E_PROBE_HI) return CC_RHO_P;
  if (e_lo > CC_E_PROBE_HI) return CC_RHO_H;
  if (e_hi < CC_E_PROBE_LO) return CC_RHO_A;
  return e_hi > CC_E_PROBE_HI ? CC_RHO_H : CC_RHO_A;
}

void cc_sense_frame(const cc_sense_t *s, cc_ms_t now, cc_sense_frame_t *f) {
  memset(f, 0, sizeof(*f));
  f->mains_hz = s->mains_hz;
  f->f_sense_ref = s->f_sense_ref;
  f->ac_xcheck_lost = (now - s->last_ac_ok_ms) > CC_AC_XCHECK_MS;
  f->complete = s->n >= CC_WIN_HALVES;
  const cc_ms_t half_ms = 500 / (cc_ms_t)(s->mains_hz ? s->mains_hz : 60);
  cc_ms_t oldest = now, newest = CC_NEVER;
  for (unsigned i = 0; i < s->n; i++) {
    if (s->ring[i].t_end - half_ms < oldest) oldest = s->ring[i].t_end - half_ms;
    if (s->ring[i].t_end > newest) newest = s->ring[i].t_end;
  }
  f->t_start = oldest;
  f->t_end = s->n ? newest : now;
  for (int t = 0; t < CC_NTERM; t++) {
    cc_term_win_t *w = &f->t[t];
    for (int p = 0; p < 2; p++) {
      unsigned nvalid = 0;
      bool first = true, mixed = false;
      cc_pc_t agg = CC_PC_INVALID;
      float lo = INFINITY, hi = -INFINITY;
      for (unsigned i = 0; i < s->n; i++) {
        const cc_half_t *h = &s->ring[i];
        if ((int)h->pol != p || !h->valid) continue;
        nvalid++;
        if (first) {
          agg = h->t[t].pc;
          first = false;
        } else if (h->t[t].pc != agg) {
          mixed = true;
        }
        if (h->t[t].e_min < lo) lo = h->t[t].e_min;
        if (h->t[t].e_max > hi) hi = h->t[t].e_max;
      }
      w->valid[p] = f->complete && nvalid >= CC_WIN_MIN_VALID_PER_POL;
      w->pc[p] = !w->valid[p] ? CC_PC_INVALID : (mixed ? CC_PC_AMBIGUOUS : agg);
      w->e_lo[p] = lo;
      w->e_hi[p] = hi;
      w->rho[p] = cc_rho_from_pol(w->valid[p], mixed ? CC_PC_AMBIGUOUS : agg, lo, hi, f->f_sense_ref);
    }
    w->ts = cc_ts_from_pols(w->valid[CC_POS], w->pc[CC_POS], w->valid[CC_NEG], w->pc[CC_NEG], f->f_sense_ref);
  }
}

static cc_pc_t pc_of_ts(cc_ts_t ts, int p) {
  switch (ts) {
    case CC_TS_FULL: return CC_PC_POWERED;
    case CC_TS_HALF_POS: return p == CC_POS ? CC_PC_POWERED : CC_PC_OFF;
    case CC_TS_HALF_NEG: return p == CC_NEG ? CC_PC_POWERED : CC_PC_OFF;
    case CC_TS_OFF: return CC_PC_OFF;
    case CC_TS_OPEN: return CC_PC_OPEN;
    case CC_TS_AMBIGUOUS: return CC_PC_AMBIGUOUS;
    default: return CC_PC_INVALID;
  }
}

void cc_frame_set_ts(cc_sense_frame_t *f, cc_term_t t, cc_ts_t ts) {
  cc_term_win_t *w = &f->t[t];
  w->ts = ts;
  for (int p = 0; p < 2; p++) {
    w->pc[p] = pc_of_ts(ts, p);
    w->valid[p] = ts != CC_TS_NO_AC;
    switch (w->pc[p]) {
      case CC_PC_POWERED: w->e_lo[p] = 0.95f; w->e_hi[p] = 1.0f; w->rho[p] = CC_RHO_W; break;
      case CC_PC_OFF: w->e_lo[p] = 0.0f; w->e_hi[p] = 0.03f; w->rho[p] = CC_RHO_O; break;
      case CC_PC_OPEN: w->e_lo[p] = 0.35f; w->e_hi[p] = 0.45f; w->rho[p] = CC_RHO_P; break;
      case CC_PC_AMBIGUOUS: w->e_lo[p] = 0.05f; w->e_hi[p] = 0.12f; w->rho[p] = CC_RHO_A; break;
      default: w->rho[p] = CC_RHO_X; break;
    }
  }
}

static cc_pc_t pc_of_rho(cc_rho_t r) {
  switch (r) {
    case CC_RHO_O: return CC_PC_OFF;
    case CC_RHO_W: return CC_PC_POWERED;
    case CC_RHO_P: return CC_PC_OPEN; /* PROBE band lies inside the OPEN class band */
    case CC_RHO_X: return CC_PC_INVALID;
    default: return CC_PC_AMBIGUOUS;
  }
}

void cc_frame_set_rho(cc_sense_frame_t *f, cc_rho_t pos, cc_rho_t neg) {
  cc_term_win_t *w = &f->t[CC_T_RHSW];
  w->rho[CC_POS] = pos;
  w->rho[CC_NEG] = neg;
  for (int p = 0; p < 2; p++) {
    w->valid[p] = w->rho[p] != CC_RHO_X;
    w->pc[p] = pc_of_rho(w->rho[p]);
  }
  w->ts = cc_ts_from_pols(w->valid[0], w->pc[0], w->valid[1], w->pc[1], false);
}
