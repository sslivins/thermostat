#include "cc/cc_tables.h"

#include <string.h>

cc_mask_t cc_mask_of(const cc_kent_t k[CC_NCH]) {
  cc_mask_t m = {0, 0};
  for (int c = 0; c < CC_NCH; c++) {
    if (!k[c].in_k) continue;
    switch (k[c].cls) {
      case CC_CLS_FULL: m.m |= CC_PBIT(CC_POS) | CC_PBIT(CC_NEG); break;
      case CC_CLS_HALF_POS:
        m.m |= CC_PBIT(CC_POS);
        m.blocking |= CC_PBIT(CC_NEG);
        break;
      case CC_CLS_HALF_NEG:
        m.m |= CC_PBIT(CC_NEG);
        m.blocking |= CC_PBIT(CC_POS);
        break;
    }
  }
  /* A polarity in M is never a blocking polarity of the union. */
  m.blocking &= (uint8_t)~m.m;
  return m;
}

bool cc_k_empty(const cc_kent_t k[CC_NCH]) {
  for (int c = 0; c < CC_NCH; c++)
    if (k[c].in_k) return false;
  return true;
}

static bool is_masked_pattern(const cc_rho_t r[2], cc_mask_t m) {
  if (!m.m) return false;
  for (int p = 0; p < 2; p++) {
    const bool inm = (m.m & CC_PBIT(p)) != 0;
    const bool blk = (m.blocking & CC_PBIT(p)) != 0;
    if (inm) {
      if (r[p] != CC_RHO_O) return false;
    } else if (blk) {
      if (r[p] != CC_RHO_P && r[p] != CC_RHO_H) return false;
    } else {
      if (r[p] != CC_RHO_P) return false;
    }
  }
  return true;
}

cc_s1_t cc_probe_stage1(cc_rho_t rp, cc_rho_t rn, cc_mask_t m, bool any_term_full) {
  const cc_rho_t r[2] = {rp, rn};
  /* r1 */
  if (rp == CC_RHO_X || rn == CC_RHO_X) return CC_S1_R1;
  /* r2: O on a polarity not in M */
  for (int p = 0; p < 2; p++)
    if (r[p] == CC_RHO_O && !(m.m & CC_PBIT(p))) return CC_S1_R2;
  /* r3 */
  if (rp == CC_RHO_A || rn == CC_RHO_A) return CC_S1_R3;
  /* r4: a polarity in M reads P, H or W */
  for (int p = 0; p < 2; p++)
    if ((m.m & CC_PBIT(p)) && (r[p] == CC_RHO_P || r[p] == CC_RHO_H || r[p] == CC_RHO_W)) return CC_S1_R4;
  /* r5 */
  if ((cc_rho_powered(rp) || cc_rho_powered(rn)) && any_term_full) return CC_S1_R5;
  /* r6, r7 */
  if (!m.m) {
    if (rp == CC_RHO_W && rn == CC_RHO_W) return CC_S1_R6;
    if ((rp == CC_RHO_W && rn == CC_RHO_P) || (rp == CC_RHO_P && rn == CC_RHO_W)) return CC_S1_R7;
  }
  /* r8: H on a polarity that is not a blocking polarity (no O, no terminal full) */
  {
    const bool any_o = rp == CC_RHO_O || rn == CC_RHO_O;
    for (int p = 0; p < 2; p++)
      if (r[p] == CC_RHO_H && !(m.blocking & CC_PBIT(p)) && !any_o && !any_term_full) return CC_S1_R8;
  }
  /* r9 */
  if (!m.m && rp == CC_RHO_P && rn == CC_RHO_P) return CC_S1_R9;
  /* r10 */
  if (is_masked_pattern(r, m)) return CC_S1_R10;
  return CC_S1_R11;
}

bool cc_rhsw_open_pattern_ok(cc_rho_t rp, cc_rho_t rn, cc_mask_t m) {
  const cc_rho_t r[2] = {rp, rn};
  if (!m.m) return rp == CC_RHO_P && rn == CC_RHO_P;
  return is_masked_pattern(r, m);
}

static bool ts_bad(cc_ts_t t) { return t == CC_TS_AMBIGUOUS || t == CC_TS_NO_AC; }

void cc_probe_stage2(const cc_s2_in_t *in, cc_s2_out_t *out) {
  memset(out, 0, sizeof(*out));
  out->external = -1;
  uint8_t cand = 0;
  int n_configured = 0;
  for (int c = 0; c < CC_NCH; c++) {
    if (in->configured[c]) n_configured++;
    if (in->configured[c] && !in->in_k[c]) cand |= (uint8_t)(1u << c);
  }
  uint8_t bad = 0, half = 0, full = 0, open = 0;
  for (int c = 0; c < CC_NCH; c++) {
    if (!(cand & (1u << c))) continue;
    /* t1 exclusion (G only): its ambiguity no longer blocks the close; a
     * powered reading on it is still evaluated (t2/t3/t5/t6). */
    if (ts_bad(in->ts[c]) && !in->excluded[c]) bad |= (uint8_t)(1u << c);
    if (in->ts[c] == CC_TS_HALF_POS || in->ts[c] == CC_TS_HALF_NEG) half |= (uint8_t)(1u << c);
    if (in->ts[c] == CC_TS_FULL) full |= (uint8_t)(1u << c);
    if (in->ts[c] == CC_TS_OPEN) open |= (uint8_t)(1u << c);
  }
  if (bad) {
    out->row = CC_S2_T1;
    out->terms = bad;
    return;
  }
  if (half) {
    out->row = CC_S2_T2;
    out->terms = half;
    return;
  }
  int nfull = 0, the_full = -1;
  for (int c = 0; c < CC_NCH; c++)
    if (full & (1u << c)) {
      nfull++;
      the_full = c;
    }
  if (nfull >= 2) {
    out->row = CC_S2_T3;
    out->terms = full;
    return;
  }
  if (nfull == 1) {
    if (!in->qm_closed_this_boot && n_configured == 1) {
      out->row = CC_S2_T4;
      out->terms = full;
      return;
    }
    if (!in->stage1_clean) {
      out->row = CC_S2_T6;
      out->terms = full;
      return;
    }
    /* t5: external on it; the rest must still reach t7. */
    out->external = the_full;
  }
  /* t6b: configured terminal open on both polarities -> open_ok, then t7 */
  out->open_ok = open;
  /* t7: every configured non-K terminal (other than the external one) off or open_ok;
   * unconfigured terminals off or open. */
  for (int c = 0; c < CC_NCH; c++) {
    if (c == out->external) continue;
    if (cand & (1u << c)) {
      const bool amb_excluded = in->excluded[c] && ts_bad(in->ts[c]);
      if (in->ts[c] != CC_TS_OFF && in->ts[c] != CC_TS_OPEN && !amb_excluded) {
        out->row = CC_S2_NONE;
        return;
      }
    } else if (!in->configured[c]) {
      if (in->ts[c] != CC_TS_OFF && in->ts[c] != CC_TS_OPEN) {
        out->row = CC_S2_NONE;
        out->terms = (uint8_t)(1u << c);
        return;
      }
    }
  }
  out->row = out->external >= 0 ? CC_S2_T5 : CC_S2_T7;
  if (out->external >= 0) out->terms = (uint8_t)(1u << out->external);
}

bool cc_ts_at_class(cc_ts_t ts, cc_cls_t c) {
  switch (c) {
    case CC_CLS_FULL: return ts == CC_TS_FULL;
    case CC_CLS_HALF_POS: return ts == CC_TS_HALF_POS;
    case CC_CLS_HALF_NEG: return ts == CC_TS_HALF_NEG;
  }
  return false;
}

cc_prow_t cc_proof_eval(const cc_proof_in_t *in, int *term) {
  *term = -1;
  const bool rh_x = in->rh[0] == CC_RHO_X || in->rh[1] == CC_RHO_X;
  /* p1 */
  if (rh_x || in->rh_ts == CC_TS_AMBIGUOUS || in->rh_ts == CC_TS_NO_AC || in->f_sense_ref || in->ac_fail ||
      !in->status_ok)
    return CC_P1;
  /* p5: valid on both polarities and not full */
  if (in->rh_ts != CC_TS_FULL) return CC_P5;
  /* p1b (a terminal excluded from this close at t1 is not evaluated here) */
  for (int c = 0; c < CC_NCH; c++)
    if (in->configured[c] && !in->excluded[c] && ts_bad(in->ts[c])) {
      *term = c;
      return CC_P1B;
    }
  /* p2: a terminal not in K and not external reads full/half */
  for (int c = 0; c < CC_NCH; c++)
    if (!in->in_k[c] && !in->external[c] && cc_ts_powered(in->ts[c])) {
      *term = c;
      return CC_P2;
    }
  /* p3 */
  for (int c = 0; c < CC_NCH; c++)
    if (in->in_k[c] && !cc_ts_at_class(in->ts[c], in->k_cls[c])) {
      *term = c;
      return CC_P3;
    }
  /* p4 */
  for (int c = 0; c < CC_NCH; c++)
    if (in->external[c] && (in->ts[c] == CC_TS_HALF_POS || in->ts[c] == CC_TS_HALF_NEG)) {
      *term = c;
      return CC_P4;
    }
  /* p6 */
  bool ok = true;
  for (int c = 0; c < CC_NCH && ok; c++) {
    if (in->in_k[c]) continue; /* checked by p3 */
    if (in->external[c]) {
      ok = in->ts[c] == CC_TS_FULL || in->ts[c] == CC_TS_OFF || in->ts[c] == CC_TS_OPEN;
    } else if (in->excluded[c]) {
      ok = !cc_ts_powered(in->ts[c]); /* powered was p2 */
    } else if (in->configured[c]) {
      ok = in->ts[c] == CC_TS_OFF || in->ts[c] == CC_TS_OPEN;
    } else {
      ok = in->ts[c] == CC_TS_OFF || in->ts[c] == CC_TS_OPEN || in->ts[c] == CC_TS_AMBIGUOUS;
    }
  }
  if (ok) return CC_P6;
  return CC_P7;
}

cc_ckr_t cc_check_decide(const cc_ckr_in_t *in, bool *master_short) {
  *master_short = false;
  const cc_rho_t rp = in->rh[0], rn = in->rh[1];
  const bool rh_probe = rp == CC_RHO_P && rn == CC_RHO_P;
  const bool rh_off = rp == CC_RHO_O || rn == CC_RHO_O;
  if (in->master_short) {
    /* Q-FW-31 (lead): with F_MASTER_SHORT known, R is always on the terminal
     * feed, so opening the master cannot remove it. Use the master-closed
     * interpretation: a powered undriven terminal is fed through its own
     * switch (stuck_on); a terminal that now reads off was not stuck. Our
     * own R is never reported as backfeed. */
    if (!in->window_ok || in->tsx == CC_TS_AMBIGUOUS || in->tsx == CC_TS_NO_AC || in->any_ambiguous)
      return CC_CKR_AMBIG_WAIT;
    if (cc_ts_powered(in->tsx)) return CC_CKR_STUCK_ON;
    return CC_CKR_CLEAR;
  }
  if (!in->window_ok) {
    *master_short = cc_rho_powered(rp) || cc_rho_powered(rn);
    return CC_CKR_BACKFEED;
  }
  if ((in->tsx == CC_TS_OFF || in->tsx == CC_TS_OPEN) && (rh_probe || rh_off)) return CC_CKR_STUCK_ON;
  if (in->tsx == CC_TS_FULL && rh_probe && in->k_empty && !in->other_full) return CC_CKR_EXTERNAL;
  if (in->tsx == CC_TS_FULL && !in->k_empty && cc_rhsw_open_pattern_ok(rp, rn, in->m)) return CC_CKR_UNRESOLVED_MASKED;
  if ((in->tsx == CC_TS_HALF_POS || in->tsx == CC_TS_HALF_NEG) && rh_probe) return CC_CKR_SENSE_HW;
  if (in->tsx == CC_TS_AMBIGUOUS || in->any_ambiguous) return CC_CKR_AMBIG_WAIT;
  if (in->tsx == CC_TS_FULL && rh_probe && in->other_full) return CC_CKR_UNEXPECTED_LIVE;
  *master_short = cc_rho_powered(rp) || cc_rho_powered(rn);
  return CC_CKR_BACKFEED;
}
