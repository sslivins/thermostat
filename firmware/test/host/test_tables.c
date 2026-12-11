/* §2.3.1 / §2.3.2 decision tables: row cases from the spec plus exhaustive
 * property sweeps over every rho/TS combination. */
#include <string.h>

#include "control_core.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

static const cc_rho_t RHOS[] = {CC_RHO_X, CC_RHO_O, CC_RHO_A, CC_RHO_P, CC_RHO_H, CC_RHO_W};
static const cc_ts_t TSS[] = {CC_TS_NO_AC, CC_TS_AMBIGUOUS, CC_TS_FULL, CC_TS_HALF_POS,
                              CC_TS_HALF_NEG, CC_TS_OFF, CC_TS_OPEN};
#define NR (sizeof(RHOS) / sizeof(RHOS[0]))
#define NT (sizeof(TSS) / sizeof(TSS[0]))

static cc_mask_t mask1(int ch, cc_cls_t cls) {
  cc_kent_t k[CC_NCH];
  memset(k, 0, sizeof(k));
  k[ch].in_k = true;
  k[ch].kind = CC_CK_STUCK_ON;
  k[ch].cls = cls;
  return cc_mask_of(k);
}
static const cc_mask_t M0 = {0, 0};

/* ---- masks ---- */
static void test_mask_of(void) {
  cc_mask_t m = mask1(CC_Y1, CC_CLS_FULL);
  TEST_ASSERT_EQUAL_UINT8(3, m.m);
  TEST_ASSERT_EQUAL_UINT8(0, m.blocking);
  m = mask1(CC_W1, CC_CLS_HALF_POS);
  TEST_ASSERT_EQUAL_UINT8(CC_PBIT(CC_POS), m.m);
  TEST_ASSERT_EQUAL_UINT8(CC_PBIT(CC_NEG), m.blocking);
  /* HALF_POS + HALF_NEG: union covers both, nothing blocking */
  cc_kent_t k[CC_NCH];
  memset(k, 0, sizeof(k));
  k[0].in_k = k[1].in_k = true;
  k[0].cls = CC_CLS_HALF_POS;
  k[1].cls = CC_CLS_HALF_NEG;
  m = cc_mask_of(k);
  TEST_ASSERT_EQUAL_UINT8(3, m.m);
  TEST_ASSERT_EQUAL_UINT8(0, m.blocking);
  TEST_ASSERT_FALSE(cc_k_empty(k));
  memset(k, 0, sizeof(k));
  TEST_ASSERT_TRUE(cc_k_empty(k));
}

/* ---- stage 1 rows (spec §2.3.2 step 4) ---- */
static void test_stage1_rows(void) {
  const cc_mask_t mf = mask1(CC_Y1, CC_CLS_FULL);
  const cc_mask_t mh = mask1(CC_W1, CC_CLS_HALF_POS);
  TEST_ASSERT_EQUAL(CC_S1_R1, cc_probe_stage1(CC_RHO_X, CC_RHO_P, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R2, cc_probe_stage1(CC_RHO_O, CC_RHO_P, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R2, cc_probe_stage1(CC_RHO_O, CC_RHO_P, mask1(0, CC_CLS_HALF_NEG), false));
  TEST_ASSERT_EQUAL(CC_S1_R3, cc_probe_stage1(CC_RHO_A, CC_RHO_P, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R4, cc_probe_stage1(CC_RHO_P, CC_RHO_P, mf, false));
  TEST_ASSERT_EQUAL(CC_S1_R4, cc_probe_stage1(CC_RHO_O, CC_RHO_W, mf, false));
  TEST_ASSERT_EQUAL(CC_S1_R5, cc_probe_stage1(CC_RHO_W, CC_RHO_W, M0, true));
  TEST_ASSERT_EQUAL(CC_S1_R5, cc_probe_stage1(CC_RHO_H, CC_RHO_P, M0, true));
  TEST_ASSERT_EQUAL(CC_S1_R6, cc_probe_stage1(CC_RHO_W, CC_RHO_W, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R7, cc_probe_stage1(CC_RHO_W, CC_RHO_P, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R7, cc_probe_stage1(CC_RHO_P, CC_RHO_W, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R8, cc_probe_stage1(CC_RHO_H, CC_RHO_P, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R9, cc_probe_stage1(CC_RHO_P, CC_RHO_P, M0, false));
  TEST_ASSERT_EQUAL(CC_S1_R10, cc_probe_stage1(CC_RHO_O, CC_RHO_O, mf, false));
  TEST_ASSERT_EQUAL(CC_S1_R10, cc_probe_stage1(CC_RHO_O, CC_RHO_P, mh, false));
  /* blocking polarity of a HALF member may read H */
  TEST_ASSERT_EQUAL(CC_S1_R10, cc_probe_stage1(CC_RHO_O, CC_RHO_H, mh, false));
  /* (W, H), M = {}: r8 (H on a non-blocking polarity) matches before r11 */
  TEST_ASSERT_EQUAL(CC_S1_R8, cc_probe_stage1(CC_RHO_W, CC_RHO_H, M0, false));
  /* O on the masked polarity, W on the other: no row before r11 matches */
  TEST_ASSERT_EQUAL(CC_S1_R11, cc_probe_stage1(CC_RHO_O, CC_RHO_W, mh, false));
}

/* Exhaustive: every (rho+, rho-, mask, full) gives exactly one row; key
 * precedences hold for all of them. */
static void test_stage1_exhaustive(void) {
  const cc_mask_t masks[] = {M0, mask1(0, CC_CLS_FULL), mask1(0, CC_CLS_HALF_POS), mask1(0, CC_CLS_HALF_NEG)};
  unsigned n = 0;
  for (unsigned mi = 0; mi < 4; mi++)
    for (unsigned a = 0; a < NR; a++)
      for (unsigned b = 0; b < NR; b++)
        for (int f = 0; f < 2; f++) {
          const cc_rho_t rp = RHOS[a], rn = RHOS[b];
          const cc_mask_t m = masks[mi];
          const cc_s1_t r = cc_probe_stage1(rp, rn, m, f);
          n++;
          TEST_ASSERT_TRUE(r >= CC_S1_R1 && r <= CC_S1_R11);
          if (rp == CC_RHO_X || rn == CC_RHO_X) TEST_ASSERT_EQUAL(CC_S1_R1, r);
          /* clean only with M empty and (P,P) */
          if (r == CC_S1_R9) {
            TEST_ASSERT_EQUAL_UINT8(0, m.m);
            TEST_ASSERT_TRUE(rp == CC_RHO_P && rn == CC_RHO_P);
          }
          /* masked only with M non-empty, O exactly on M */
          if (r == CC_S1_R10) {
            TEST_ASSERT_NOT_EQUAL(0, m.m);
            for (int p = 0; p < 2; p++)
              TEST_ASSERT_EQUAL((m.m & CC_PBIT(p)) != 0, (p ? rn : rp) == CC_RHO_O);
          }
          /* O off-mask is always r2 (a new short), whatever else */
          if (rp != CC_RHO_X && rn != CC_RHO_X &&
              ((rp == CC_RHO_O && !(m.m & 1)) || (rn == CC_RHO_O && !(m.m & 2))))
            TEST_ASSERT_EQUAL(CC_S1_R2, r);
          /* only r6, r7, r9, r10 proceed to stage 2; none of them with a full terminal + powered Rh_sw */
          if (f && (cc_rho_powered(rp) || cc_rho_powered(rn)) && r != CC_S1_R1 && r != CC_S1_R2 &&
              r != CC_S1_R3 && r != CC_S1_R4)
            TEST_ASSERT_EQUAL(CC_S1_R5, r);
        }
  TEST_ASSERT_EQUAL_UINT(4 * NR * NR * 2, n);
}

/* ---- stage 2 ---- */
static cc_s2_in_t s2_base(void) {
  cc_s2_in_t in;
  memset(&in, 0, sizeof(in));
  for (int c = 0; c < CC_NCH; c++) {
    in.configured[c] = true;
    in.ts[c] = CC_TS_OFF;
  }
  in.stage1_clean = true;
  in.qm_closed_this_boot = true;
  return in;
}

static void test_stage2_rows(void) {
  cc_s2_out_t o;
  cc_s2_in_t in = s2_base();
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T7, o.row);

  in = s2_base();
  in.ts[CC_G] = CC_TS_AMBIGUOUS;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T1, o.row);
  TEST_ASSERT_EQUAL_UINT8(1u << CC_G, o.terms);

  in = s2_base();
  in.ts[CC_W1] = CC_TS_HALF_NEG;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T2, o.row);

  in = s2_base();
  in.ts[CC_W1] = in.ts[CC_Y1] = CC_TS_FULL;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T3, o.row);

  /* t4: only configured loaded terminal, first close this boot */
  in = s2_base();
  in.configured[CC_Y1] = in.configured[CC_G] = false;
  in.ts[CC_W1] = CC_TS_FULL;
  in.qm_closed_this_boot = false;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T4, o.row);
  in.qm_closed_this_boot = true;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T5, o.row);
  TEST_ASSERT_EQUAL(CC_W1, o.external);

  /* t6: one full with a masked stage 1: never external */
  in = s2_base();
  in.in_k[CC_Y1] = true;
  in.ts[CC_Y1] = CC_TS_FULL; /* K member is not a stage-2 candidate */
  in.ts[CC_W1] = CC_TS_FULL;
  in.stage1_clean = false;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T6, o.row);
  TEST_ASSERT_EQUAL(-1, o.external);

  /* t6b: configured open -> open_ok and go on to t7 */
  in = s2_base();
  in.ts[CC_G] = CC_TS_OPEN;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T7, o.row);
  TEST_ASSERT_EQUAL_UINT8(1u << CC_G, o.open_ok);

  /* unconfigured terminal powered: no t7 (Q-FW-18) */
  in = s2_base();
  in.configured[CC_G] = false;
  in.ts[CC_G] = CC_TS_FULL;
  in.ts[CC_W1] = CC_TS_OFF;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_NOT_EQUAL(CC_S2_T7, o.row);
}

/* Exhaustive over 7^3 terminal states x clean/masked x first-close:
 * t7/t5 only when every candidate is off/open (bar the external one). */
static void test_stage2_exhaustive(void) {
  unsigned n = 0;
  for (unsigned a = 0; a < NT; a++)
    for (unsigned b = 0; b < NT; b++)
      for (unsigned g = 0; g < NT; g++)
        for (int clean = 0; clean < 2; clean++)
          for (int first = 0; first < 2; first++) {
            cc_s2_in_t in = s2_base();
            in.ts[0] = TSS[a];
            in.ts[1] = TSS[b];
            in.ts[2] = TSS[g];
            in.stage1_clean = clean;
            in.qm_closed_this_boot = !first;
            cc_s2_out_t o;
            cc_probe_stage2(&in, &o);
            n++;
            int nfull = 0;
            for (int c = 0; c < CC_NCH; c++) nfull += in.ts[c] == CC_TS_FULL;
            if (o.row == CC_S2_T7) {
              for (int c = 0; c < CC_NCH; c++)
                TEST_ASSERT_TRUE(in.ts[c] == CC_TS_OFF || in.ts[c] == CC_TS_OPEN);
            }
            if (o.row == CC_S2_T5) {
              TEST_ASSERT_TRUE(clean);
              TEST_ASSERT_EQUAL(1, nfull);
            }
            if (nfull >= 2 && o.row != CC_S2_T1 && o.row != CC_S2_T2) TEST_ASSERT_EQUAL(CC_S2_T3, o.row);
            if (!clean) TEST_ASSERT_NOT_EQUAL(CC_S2_T5, o.row); /* never external when masked */
          }
  TEST_ASSERT_EQUAL_UINT(NT * NT * NT * 4, n);
}

/* ---- proof ---- */
static cc_proof_in_t proof_base(void) {
  cc_proof_in_t in;
  memset(&in, 0, sizeof(in));
  in.rh[0] = in.rh[1] = CC_RHO_W;
  in.rh_ts = CC_TS_FULL;
  in.status_ok = true;
  for (int c = 0; c < CC_NCH; c++) {
    in.configured[c] = true;
    in.ts[c] = CC_TS_OFF;
  }
  return in;
}

static void test_proof_rows(void) {
  int t;
  cc_proof_in_t in = proof_base();
  TEST_ASSERT_EQUAL(CC_P6, cc_proof_eval(&in, &t));
  in.ts[CC_G] = CC_TS_OPEN; /* off <-> open is not a change */
  TEST_ASSERT_EQUAL(CC_P6, cc_proof_eval(&in, &t));

  in = proof_base();
  in.ac_fail = true;
  TEST_ASSERT_EQUAL(CC_P1, cc_proof_eval(&in, &t));
  in = proof_base();
  in.status_ok = false;
  TEST_ASSERT_EQUAL(CC_P1, cc_proof_eval(&in, &t));
  in = proof_base();
  in.rh[1] = CC_RHO_X;
  TEST_ASSERT_EQUAL(CC_P1, cc_proof_eval(&in, &t));

  in = proof_base();
  in.rh_ts = CC_TS_HALF_POS;
  TEST_ASSERT_EQUAL(CC_P5, cc_proof_eval(&in, &t));

  in = proof_base();
  in.ts[CC_Y1] = CC_TS_AMBIGUOUS;
  TEST_ASSERT_EQUAL(CC_P1B, cc_proof_eval(&in, &t));

  in = proof_base();
  in.ts[CC_W1] = CC_TS_HALF_NEG;
  TEST_ASSERT_EQUAL(CC_P2, cc_proof_eval(&in, &t));
  TEST_ASSERT_EQUAL(CC_W1, t);

  in = proof_base();
  in.in_k[CC_Y1] = true;
  in.k_cls[CC_Y1] = CC_CLS_HALF_POS;
  in.ts[CC_Y1] = CC_TS_OFF;
  TEST_ASSERT_EQUAL(CC_P3, cc_proof_eval(&in, &t));
  in.ts[CC_Y1] = CC_TS_HALF_POS;
  TEST_ASSERT_EQUAL(CC_P6, cc_proof_eval(&in, &t));

  in = proof_base();
  in.external[CC_W1] = true;
  in.ts[CC_W1] = CC_TS_HALF_POS;
  TEST_ASSERT_EQUAL(CC_P4, cc_proof_eval(&in, &t));
  in.ts[CC_W1] = CC_TS_FULL;
  TEST_ASSERT_EQUAL(CC_P6, cc_proof_eval(&in, &t));

  in = proof_base();
  in.ts[CC_G] = CC_TS_NO_AC;
  TEST_ASSERT_EQUAL(CC_P1B, cc_proof_eval(&in, &t));
}

/* Order property: with valid Rh_sw not full, p5 wins over every terminal
 * state (F_MASTER_OPEN cannot be pre-empted, §2.3.2 p5). */
static void test_proof_p5_first_exhaustive(void) {
  const cc_ts_t rh_not_full[] = {CC_TS_OFF, CC_TS_OPEN, CC_TS_HALF_POS, CC_TS_HALF_NEG};
  for (unsigned r = 0; r < 4; r++)
    for (unsigned a = 0; a < NT; a++)
      for (unsigned b = 0; b < NT; b++)
        for (unsigned g = 0; g < NT; g++) {
          cc_proof_in_t in = proof_base();
          in.rh_ts = rh_not_full[r];
          in.rh[0] = in.rh[1] = CC_RHO_P;
          in.ts[0] = TSS[a];
          in.ts[1] = TSS[b];
          in.ts[2] = TSS[g];
          int t;
          TEST_ASSERT_EQUAL(CC_P5, cc_proof_eval(&in, &t));
        }
}

/* Exhaustive: p6 only when every configured non-K, non-external terminal is off/open. */
static void test_proof_p6_exhaustive(void) {
  for (unsigned a = 0; a < NT; a++)
    for (unsigned b = 0; b < NT; b++)
      for (unsigned g = 0; g < NT; g++) {
        cc_proof_in_t in = proof_base();
        in.ts[0] = TSS[a];
        in.ts[1] = TSS[b];
        in.ts[2] = TSS[g];
        int t;
        const cc_prow_t r = cc_proof_eval(&in, &t);
        bool all_safe = true;
        for (int c = 0; c < CC_NCH; c++) all_safe &= in.ts[c] == CC_TS_OFF || in.ts[c] == CC_TS_OPEN;
        TEST_ASSERT_EQUAL(all_safe, r == CC_P6);
        TEST_ASSERT_NOT_EQUAL(CC_P_NONE, r);
      }
  TEST_ASSERT_TRUE(cc_prow_non_passing(CC_P1));
  TEST_ASSERT_TRUE(cc_prow_non_passing(CC_P1B));
  TEST_ASSERT_TRUE(cc_prow_non_passing(CC_P3));
  TEST_ASSERT_TRUE(cc_prow_non_passing(CC_P7));
  TEST_ASSERT_FALSE(cc_prow_non_passing(CC_P2));
  TEST_ASSERT_FALSE(cc_prow_non_passing(CC_P4));
  TEST_ASSERT_FALSE(cc_prow_non_passing(CC_P5));
  TEST_ASSERT_FALSE(cc_prow_non_passing(CC_P6));
}

/* ---- t1 exclusion ---- */
/* t1 exclusion of G (lead): G's ambiguity no longer blocks the close, but a
 * powered excluded G is still evaluated, in stage 2 and in the proof. */
static void test_g_excluded(void) {
  cc_s2_out_t o;
  cc_s2_in_t in = s2_base();
  in.ts[CC_G] = CC_TS_AMBIGUOUS;
  in.excluded[CC_G] = true;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T7, o.row);
  /* another terminal ambiguous: still t1, for it only */
  in.ts[CC_W1] = CC_TS_AMBIGUOUS;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T1, o.row);
  TEST_ASSERT_EQUAL_UINT8(1u << CC_W1, o.terms);
  /* powered excluded G: never t7 */
  in = s2_base();
  in.excluded[CC_G] = true;
  in.ts[CC_G] = CC_TS_HALF_POS;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T2, o.row);
  in.ts[CC_G] = CC_TS_FULL;
  in.ts[CC_W1] = CC_TS_FULL;
  cc_probe_stage2(&in, &o);
  TEST_ASSERT_EQUAL(CC_S2_T3, o.row);

  int t;
  cc_proof_in_t p = proof_base();
  p.excluded[CC_G] = true;
  p.ts[CC_G] = CC_TS_AMBIGUOUS;
  TEST_ASSERT_EQUAL(CC_P6, cc_proof_eval(&p, &t));
  p.excluded[CC_G] = false;
  TEST_ASSERT_EQUAL(CC_P1B, cc_proof_eval(&p, &t));
  p.excluded[CC_G] = true;
  p.ts[CC_G] = CC_TS_FULL;
  TEST_ASSERT_EQUAL(CC_P2, cc_proof_eval(&p, &t));
  TEST_ASSERT_EQUAL(CC_G, t);
  p.ts[CC_G] = CC_TS_HALF_NEG;
  TEST_ASSERT_EQUAL(CC_P2, cc_proof_eval(&p, &t));
  /* exclusion never hides W1 */
  p = proof_base();
  p.excluded[CC_G] = true;
  p.ts[CC_W1] = CC_TS_AMBIGUOUS;
  TEST_ASSERT_EQUAL(CC_P1B, cc_proof_eval(&p, &t));
  TEST_ASSERT_EQUAL(CC_W1, t);
}

/* ---- §2.3.1 check ---- */
static cc_ckr_in_t ck_base(void) {
  cc_ckr_in_t in;
  memset(&in, 0, sizeof(in));
  in.rh[0] = in.rh[1] = CC_RHO_P;
  in.k_empty = true;
  in.window_ok = true;
  return in;
}

static void test_check_rows(void) {
  bool ms;
  cc_ckr_in_t in = ck_base();
  in.tsx = CC_TS_OFF;
  TEST_ASSERT_EQUAL(CC_CKR_STUCK_ON, cc_check_decide(&in, &ms));
  in.tsx = CC_TS_OPEN;
  in.rh[0] = CC_RHO_O; /* short into a load pulls Rh_sw to C */
  TEST_ASSERT_EQUAL(CC_CKR_STUCK_ON, cc_check_decide(&in, &ms));

  in = ck_base();
  in.tsx = CC_TS_FULL;
  TEST_ASSERT_EQUAL(CC_CKR_EXTERNAL, cc_check_decide(&in, &ms));
  in.other_full = true;
  TEST_ASSERT_EQUAL(CC_CKR_UNEXPECTED_LIVE, cc_check_decide(&in, &ms));

  in = ck_base();
  in.tsx = CC_TS_FULL;
  in.k_empty = false;
  in.m = mask1(CC_Y1, CC_CLS_FULL);
  in.rh[0] = in.rh[1] = CC_RHO_O;
  TEST_ASSERT_EQUAL(CC_CKR_UNRESOLVED_MASKED, cc_check_decide(&in, &ms));

  in = ck_base();
  in.tsx = CC_TS_HALF_POS;
  TEST_ASSERT_EQUAL(CC_CKR_SENSE_HW, cc_check_decide(&in, &ms));

  in = ck_base();
  in.tsx = CC_TS_AMBIGUOUS;
  TEST_ASSERT_EQUAL(CC_CKR_AMBIG_WAIT, cc_check_decide(&in, &ms));

  /* outside feed through a shorted switch: Rh_sw full -> backfeed + master short, never external */
  in = ck_base();
  in.tsx = CC_TS_FULL;
  in.rh[0] = in.rh[1] = CC_RHO_W;
  TEST_ASSERT_EQUAL(CC_CKR_BACKFEED, cc_check_decide(&in, &ms));
  TEST_ASSERT_TRUE(ms);

  in = ck_base();
  in.tsx = CC_TS_FULL;
  in.window_ok = false;
  TEST_ASSERT_EQUAL(CC_CKR_BACKFEED, cc_check_decide(&in, &ms));
}

/* Exhaustive: `external` is only ever inferred with Rh_sw PROBE on both
 * polarities, K empty and no other full terminal. */
static void test_check_external_exhaustive(void) {
  for (unsigned t = 0; t < NT; t++)
    for (unsigned a = 0; a < NR; a++)
      for (unsigned b = 0; b < NR; b++)
        for (int ke = 0; ke < 2; ke++)
          for (int of = 0; of < 2; of++)
            for (int am = 0; am < 2; am++)
              for (int wo = 0; wo < 2; wo++) {
                cc_ckr_in_t in = ck_base();
                in.tsx = TSS[t];
                in.rh[0] = RHOS[a];
                in.rh[1] = RHOS[b];
                in.k_empty = ke;
                if (!ke) in.m = mask1(CC_Y1, CC_CLS_FULL);
                in.other_full = of;
                in.any_ambiguous = am;
                in.window_ok = wo;
                bool ms;
                const cc_ckr_t r = cc_check_decide(&in, &ms);
                if (r == CC_CKR_EXTERNAL) {
                  TEST_ASSERT_TRUE(wo && ke && !of);
                  TEST_ASSERT_EQUAL(CC_TS_FULL, in.tsx);
                  TEST_ASSERT_TRUE(in.rh[0] == CC_RHO_P && in.rh[1] == CC_RHO_P);
                }
                if (ms) TEST_ASSERT_EQUAL(CC_CKR_BACKFEED, r);
              }
}

/* Q-FW-31 (lead): with F_MASTER_SHORT known, R is always on the feed. The
 * attribution uses the master-closed interpretation and never reports
 * backfeed (nor external / unexpected-live / a second master short).
 * Exhaustive over every TS, rho pair, K, other-full, ambiguous and window. */
static void test_check_master_short_never_backfeed(void) {
  unsigned n_stuck = 0, n_clear = 0, n_wait = 0;
  for (unsigned t = 0; t < NT; t++)
    for (unsigned a = 0; a < NR; a++)
      for (unsigned b = 0; b < NR; b++)
        for (int ke = 0; ke < 2; ke++)
          for (int of = 0; of < 2; of++)
            for (int am = 0; am < 2; am++)
              for (int wo = 0; wo < 2; wo++) {
                cc_ckr_in_t in = ck_base();
                in.master_short = true;
                in.tsx = TSS[t];
                in.rh[0] = RHOS[a];
                in.rh[1] = RHOS[b];
                in.k_empty = ke;
                if (!ke) in.m = mask1(CC_Y1, CC_CLS_FULL);
                in.other_full = of;
                in.any_ambiguous = am;
                in.window_ok = wo;
                bool ms = true;
                const cc_ckr_t r = cc_check_decide(&in, &ms);
                TEST_ASSERT_NOT_EQUAL(CC_CKR_BACKFEED, r);
                TEST_ASSERT_FALSE(ms);
                TEST_ASSERT_TRUE(r == CC_CKR_STUCK_ON || r == CC_CKR_CLEAR || r == CC_CKR_AMBIG_WAIT);
                const bool readable = wo && !am && in.tsx != CC_TS_AMBIGUOUS && in.tsx != CC_TS_NO_AC;
                if (!readable) {
                  TEST_ASSERT_EQUAL(CC_CKR_AMBIG_WAIT, r);
                  n_wait++;
                } else if (cc_ts_powered(in.tsx)) {
                  TEST_ASSERT_EQUAL(CC_CKR_STUCK_ON, r); /* fed through its own switch */
                  n_stuck++;
                } else {
                  TEST_ASSERT_EQUAL(CC_CKR_CLEAR, r);
                  n_clear++;
                }
              }
  TEST_ASSERT_TRUE(n_stuck > 0 && n_clear > 0 && n_wait > 0);
  /* the same Rh_sw-full reading without the known short is backfeed */
  cc_ckr_in_t in = ck_base();
  in.tsx = CC_TS_FULL;
  in.rh[0] = in.rh[1] = CC_RHO_W;
  bool ms;
  TEST_ASSERT_EQUAL(CC_CKR_BACKFEED, cc_check_decide(&in, &ms));
  in.master_short = true;
  TEST_ASSERT_EQUAL(CC_CKR_STUCK_ON, cc_check_decide(&in, &ms));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_mask_of);
  RUN_TEST(test_stage1_rows);
  RUN_TEST(test_stage1_exhaustive);
  RUN_TEST(test_stage2_rows);
  RUN_TEST(test_stage2_exhaustive);
  RUN_TEST(test_proof_rows);
  RUN_TEST(test_proof_p5_first_exhaustive);
  RUN_TEST(test_proof_p6_exhaustive);
  RUN_TEST(test_g_excluded);
  RUN_TEST(test_check_rows);
  RUN_TEST(test_check_external_exhaustive);
  RUN_TEST(test_check_master_short_never_backfeed);
  return UNITY_END();
}
