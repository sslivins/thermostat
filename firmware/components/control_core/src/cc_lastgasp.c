#include "cc/cc_lastgasp.h"

#include <math.h>
#include <string.h>

void cc_vring_init(cc_vring_t *r) { memset(r, 0, sizeof(*r)); }

void cc_vring_push(cc_vring_t *r, float mean, bool valid) { cc_vring_push_at(r, 0, mean, valid); }

void cc_vring_push_at(cc_vring_t *r, cc_ms_t t, float mean, bool valid) {
  r->mean[r->head] = mean;
  r->valid[r->head] = valid && isfinite(mean);
  r->t[r->head] = t;
  r->head = (r->head + 1) % CC_VRING_N;
  if (r->n < CC_VRING_N) r->n++;
}

void cc_vring_snapshot_before(const cc_vring_t *r, cc_ms_t edge, cc_vring_t *out) {
  cc_vring_init(out);
  if (edge == CC_NEVER) return;
  /* newest pre-edge sample index (k slots back) */
  unsigned k0 = r->n;
  for (unsigned k = 0; k < r->n; k++) {
    const unsigned idx = (r->head + CC_VRING_N - 1 - k) % CC_VRING_N;
    if (r->t[idx] <= edge) {
      k0 = k;
      break;
    }
  }
  if (k0 >= r->n) return;
  /* Round 3 F9, edge-relative contract: slot j (0 = newest) is the mean that
   * ends inside [edge - 10(j+1), edge - 10j], so every slot is placed
   * against the AC_FAIL edge, not against the newest sample; and each pair
   * of neighbours is 10 ms +- CC_VRING_TOL_MS apart (no compressed, gapped
   * or out-of-order run). A sequence that breaks either is copied as
   * invalid, so RING_VALID fails and the no-history path is used. */
  cc_ms_t newer = CC_NEVER;
  bool chain = true;
  for (unsigned k = k0; k < r->n; k++) {
    const unsigned idx = (r->head + CC_VRING_N - 1 - k) % CC_VRING_N;
    const cc_ms_t j = (cc_ms_t)(k - k0);
    const cc_ms_t t = r->t[idx];
    bool ok = chain && r->valid[idx] && t <= edge - j * CC_VRING_PERIOD_MS &&
              t >= edge - (j + 1) * CC_VRING_PERIOD_MS;
    if (ok && newer != CC_NEVER) {
      const cc_ms_t gap = newer - t;
      ok = gap >= CC_VRING_PERIOD_MS - CC_VRING_TOL_MS && gap <= CC_VRING_PERIOD_MS + CC_VRING_TOL_MS;
    }
    chain = ok;
    newer = t;
    /* stored newest-first here; reversed below so out's slot 0 is newest */
    out->mean[k - k0] = r->mean[idx];
    out->valid[k - k0] = ok;
    out->t[k - k0] = t;
  }
  {
    /* reorder to ring order: push oldest first */
    cc_vring_t tmp = *out;
    const unsigned n = r->n - k0;
    cc_vring_init(out);
    for (unsigned i = n; i-- > 0;) cc_vring_push_at(out, tmp.t[i], tmp.mean[i], tmp.valid[i]);
  }
}

bool cc_vring_get(const cc_vring_t *r, unsigned k, float *v) {
  if (k >= r->n) return false;
  unsigned idx = (r->head + CC_VRING_N - 1 - k) % CC_VRING_N;
  if (v) *v = r->mean[idx];
  return r->valid[idx];
}

bool cc_vring_valid(const cc_vring_t *r) {
  for (unsigned k = 0; k < 6; k++)
    if (!cc_vring_get(r, k, NULL)) return false;
  return true;
}

bool cc_vring_v0(const cc_vring_t *r, float *v0) {
  if (!cc_vring_valid(r)) return false;
  /* Round 3 F9: with the grid at any phase against the edge, slot 5 ends in
   * [edge-60, edge-50] and slot 4 in [edge-50, edge-40]; together they
   * bracket the 50-60 ms interval, so the larger of the two is >= the true
   * 50-60 ms mean on a monotone rising or falling ramp (conservative V0). */
  float a, b;
  cc_vring_get(r, 4, &a);
  cc_vring_get(r, 5, &b);
  if (v0) *v0 = a > b ? a : b;
  return true;
}

float cc_vring_max50(const cc_vring_t *r) {
  /* Review round 4 #7: only valid, finite live samples count. With none,
   * NAN: the sequencer then admits no V-gated work and treats V_STOP as
   * reached (see cc_lg_step). */
  float m = NAN;
  for (unsigned k = 0; k < 5 && k < r->n; k++) {
    float v;
    if (!cc_vring_get(r, k, &v) || !isfinite(v)) continue;
    if (isnan(m) || v > m) m = v;
  }
  return m;
}

void cc_lg_params(bool ring_valid, float v0_meas, float c_est, float cell_ntc_c, bool holdup_ready,
                  cc_lg_params_t *p) {
  const float vm = CC_LG_V_OCV_MIN;
  p->ring_valid = ring_valid;
  p->v0_hi = ring_valid ? v0_meas + CC_LG_V0_RING_OFFSET : CC_LG_V0_NO_HISTORY;
  p->c_low = c_est / CC_LG_C_DERATE;
  if (cell_ntc_c < CC_LG_COLD_C) p->c_low *= CC_LG_COLD_FACTOR;
  p->v_req = sqrtf(vm * vm + 0.25f * (p->v0_hi * p->v0_hi - vm * vm));
  p->v_stop = p->v_req + CC_LG_READ_ERR + CC_LG_E_LB_J / (p->c_low * vm);
  const bool degraded = c_est < CC_LG_DEGRADED_F;
  p->guaranteed = holdup_ready && !degraded && ring_valid;
}

float cc_lg_e_adm(const cc_lg_params_t *p, float v) {
  const float a = v - CC_LG_READ_ERR;
  const float b = p->v_stop + CC_LG_EARLIEST_STOP;
  return CC_LG_EFF * 0.5f * p->c_low * (a * a - b * b);
}

void cc_lg_begin(cc_lg_t *lg, const cc_lg_params_t *p, cc_ms_t now) {
  memset(lg, 0, sizeof(*lg));
  lg->p = *p;
  lg->step = CC_LG_STEP_FLASH;
  lg->t_commit = now;
  lg->t_step = now;
}

bool cc_lg_persist_may_continue(const cc_lg_t *lg, cc_ms_t now) {
  return lg->step == CC_LG_STEP_PERSIST && (now - lg->t_step) < CC_LG_PERSIST_BUDGET_MS;
}

extern uint32_t cc_crc32(const void *data, size_t len);

unsigned cc_lg_persist_record(cc_lg_t *lg, void *ctx, cc_lg_now_fn now, cc_lg_page_write_fn wr, const void *payload,
                              size_t len) {
  uint8_t rec[CC_LG_REC_MAX];
  if (len > CC_LG_REC_MAX - 6) len = CC_LG_REC_MAX - 6;
  memset(rec, 0xFF, sizeof(rec));
  rec[0] = (uint8_t)(len & 0xFF);
  rec[1] = (uint8_t)(len >> 8);
  memcpy(rec + 2, payload, len);
  const uint32_t crc = cc_crc32(rec, len + 2);
  memcpy(rec + 2 + len, &crc, 4);
  const size_t total = len + 6;
  const unsigned pages = (unsigned)((total + CC_LG_PAGE - 1) / CC_LG_PAGE);
  unsigned done = 0;
  for (unsigned p = 0; p < pages; p++) {
    if (!cc_lg_persist_may_continue(lg, now(ctx))) {
      lg->persist_abandoned = true;
      return done;
    }
    const size_t off = (size_t)p * CC_LG_PAGE;
    const size_t n = total - off < CC_LG_PAGE ? total - off : CC_LG_PAGE;
    if (wr(ctx, p, rec + off, n) < 0) {
      lg->persist_abandoned = true;
      return done;
    }
    done++;
  }
  return done;
}

bool cc_lg_record_valid(const void *sector, size_t len) {
  const uint8_t *s = (const uint8_t *)sector;
  if (len < 6) return false;
  const size_t n = (size_t)s[0] | ((size_t)s[1] << 8);
  if (n + 6 > len || n + 6 > CC_LG_REC_MAX) return false;
  uint32_t crc;
  memcpy(&crc, s + 2 + n, 4);
  return crc == cc_crc32(s, n + 2);
}

static cc_lg_action_t release(cc_lg_t *lg, cc_ms_t now) {
  lg->step = CC_LG_STEP_DONE;
  lg->released = true;
  lg->t_released = now;
  return CC_LGA_RELEASE;
}

cc_lg_action_t cc_lg_step(cc_lg_t *lg, cc_ms_t now, const cc_lg_in_t *in) {
  /* Review round 4 #7: no valid live sample (NAN or nonfinite V_MAX50).
   * The flash completion and a guaranteed persist (neither is V-gated, §2.4
   * step 3) keep their order; nothing admitted by E_adm and no HA/ntfy
   * runs; an in-flight HA/ntfy step sees V_STOP as reached. */
  const bool live = isfinite(in->v_max50);
  const bool below_stop = !live || in->v_max50 < lg->p.v_stop;
  for (int guard = 0; guard < 8; guard++) {
    switch (lg->step) {
      case CC_LG_STEP_ALL_OFF:
        lg->step = CC_LG_STEP_FLASH;
        lg->t_step = now;
        continue;
      case CC_LG_STEP_FLASH:
        /* Flash completion always runs to the end of the in-flight op. */
        if (in->flash_busy) return CC_LGA_NONE;
        lg->persist_admitted =
            lg->p.guaranteed || (live && cc_lg_e_adm(&lg->p, in->v_max50) >= CC_LG_E_PERSIST_J);
        lg->step = CC_LG_STEP_PERSIST;
        lg->t_step = now;
        if (lg->persist_admitted) return CC_LGA_START_PERSIST;
        continue;
      case CC_LG_STEP_PERSIST:
        if (lg->persist_admitted && in->persist_busy) return CC_LGA_NONE;
        lg->persist_done = lg->persist_admitted && !lg->persist_abandoned;
        lg->ha_admitted = in->ha_session_open && live &&
                          (lg->p.guaranteed || cc_lg_e_adm(&lg->p, in->v_max50) >= CC_LG_E_HA_J);
        lg->step = CC_LG_STEP_HA;
        lg->t_step = now;
        if (lg->ha_admitted) {
          lg->ha_attempted = true;
          return CC_LGA_START_HA;
        }
        continue;
      case CC_LG_STEP_HA:
        if (lg->ha_admitted) {
          if (below_stop) {
            lg->stop_early = true;
            return release(lg, now); /* caller aborts TX and logs LG_STOP_EARLY */
          }
          if (in->ha_busy && (now - lg->t_step) < CC_LG_HA_BUDGET_MS) return CC_LGA_NONE;
        }
        lg->ntfy_admitted = in->ntfy_enabled && live && cc_lg_e_adm(&lg->p, in->v_max50) >= CC_LG_E_NTFY_J;
        lg->step = CC_LG_STEP_NTFY;
        lg->t_step = now;
        if (lg->ntfy_admitted) {
          lg->ntfy_attempted = true;
          return CC_LGA_START_NTFY;
        }
        continue;
      case CC_LG_STEP_NTFY:
        if (lg->ntfy_admitted) {
          if (below_stop) return release(lg, now);
          if (in->ntfy_busy && (now - lg->t_step) < CC_LG_NTFY_BUDGET_MS) return CC_LGA_NONE;
        }
        lg->step = CC_LG_STEP_RELEASE;
        continue;
      case CC_LG_STEP_RELEASE:
        return release(lg, now);
      case CC_LG_STEP_DONE:
      default:
        return CC_LGA_NONE;
    }
  }
  return CC_LGA_NONE;
}
