/* Terminal sense (§2.3) and the predicate split / rendering (§2.3, §2.3.2). */
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "control_core.h"
#include "unity.h"

void setUp(void) {}
void tearDown(void) {}

static const cc_sense_cfg_t SCFG = {-40.0f, 40.0f, 80.0f};

/* ---- class edges ---- */
static void test_class_edges(void) {
  TEST_ASSERT_EQUAL(CC_PC_POWERED, cc_class_from_e(0.80f, 1.0f, 30.0f, false));
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.79f, 1.0f, 30.0f, false));
  TEST_ASSERT_EQUAL(CC_PC_OFF, cc_class_from_e(0.0f, 0.10f, 1.5f, true));
  /* off edge is e_max <= 0.10 (control-spec v13.8.1 §2.3 table, line 592;
   * power v7.6 §5.7 CONFIRMED_OFF): just above it is ambiguous, not off/open (Q-FW-4) */
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.0f, 0.1001f, 1.0f, true));
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.0f, 0.14f, 1.0f, true));
  /* off needs peak <= 1.5 V and coverage */
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.0f, 0.10f, 1.6f, true));
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.0f, 0.05f, 1.0f, false));
  TEST_ASSERT_EQUAL(CC_PC_OPEN, cc_class_from_e(0.30f, 0.45f, 15.0f, false));
  TEST_ASSERT_EQUAL(CC_PC_OPEN, cc_class_from_e(0.05f, 0.15f, 5.0f, false));
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.04f, 0.15f, 5.0f, false));
  TEST_ASSERT_EQUAL(CC_PC_AMBIGUOUS, cc_class_from_e(0.30f, 0.71f, 15.0f, false));
}

static void test_off_coverage(void) {
  const float good[] = {50, 80, 110, 125};
  TEST_ASSERT_TRUE(cc_off_coverage(good, 4));
  const float late_start[] = {70, 100, 125};
  TEST_ASSERT_FALSE(cc_off_coverage(late_start, 3));
  const float early_end[] = {50, 80, 110};
  TEST_ASSERT_FALSE(cc_off_coverage(early_end, 3));
  const float gap[] = {50, 97, 125};
  TEST_ASSERT_FALSE(cc_off_coverage(gap, 3));
  TEST_ASSERT_FALSE(cc_off_coverage(NULL, 0));
}

static void test_ts_from_pols(void) {
  TEST_ASSERT_EQUAL(CC_TS_FULL, cc_ts_from_pols(true, CC_PC_POWERED, true, CC_PC_POWERED, false));
  TEST_ASSERT_EQUAL(CC_TS_HALF_POS, cc_ts_from_pols(true, CC_PC_POWERED, true, CC_PC_OFF, false));
  TEST_ASSERT_EQUAL(CC_TS_HALF_NEG, cc_ts_from_pols(true, CC_PC_OFF, true, CC_PC_POWERED, false));
  TEST_ASSERT_EQUAL(CC_TS_OFF, cc_ts_from_pols(true, CC_PC_OFF, true, CC_PC_OFF, false));
  TEST_ASSERT_EQUAL(CC_TS_OPEN, cc_ts_from_pols(true, CC_PC_OPEN, true, CC_PC_OPEN, false));
  /* open on one polarity only is ambiguous (t6b) */
  TEST_ASSERT_EQUAL(CC_TS_AMBIGUOUS, cc_ts_from_pols(true, CC_PC_OPEN, true, CC_PC_OFF, false));
  /* an invalid polarity or F_SENSE_REF never yields a definite state */
  TEST_ASSERT_EQUAL(CC_TS_AMBIGUOUS, cc_ts_from_pols(false, CC_PC_OFF, true, CC_PC_OFF, false));
  TEST_ASSERT_EQUAL(CC_TS_AMBIGUOUS, cc_ts_from_pols(true, CC_PC_OFF, true, CC_PC_OFF, true));
}

static void test_rho(void) {
  TEST_ASSERT_EQUAL(CC_RHO_X, cc_rho_from_pol(false, CC_PC_OFF, 0, 0, false));
  TEST_ASSERT_EQUAL(CC_RHO_X, cc_rho_from_pol(true, CC_PC_OFF, 0, 0, true));
  TEST_ASSERT_EQUAL(CC_RHO_O, cc_rho_from_pol(true, CC_PC_OFF, 0, 0.05f, false));
  TEST_ASSERT_EQUAL(CC_RHO_W, cc_rho_from_pol(true, CC_PC_POWERED, 0.9f, 1.0f, false));
  TEST_ASSERT_EQUAL(CC_RHO_P, cc_rho_from_pol(true, CC_PC_OPEN, 0.35f, 0.45f, false));
  TEST_ASSERT_EQUAL(CC_RHO_H, cc_rho_from_pol(true, CC_PC_AMBIGUOUS, 0.65f, 0.75f, false));
  TEST_ASSERT_EQUAL(CC_RHO_A, cc_rho_from_pol(true, CC_PC_AMBIGUOUS, 0.08f, 0.12f, false));
  /* mixed straddling the top of the band reads H (Q-FW-5) */
  TEST_ASSERT_EQUAL(CC_RHO_H, cc_rho_from_pol(true, CC_PC_AMBIGUOUS, 0.3f, 0.7f, false));
}

/* ---- synthetic sine bursts end to end ---- */
typedef enum { K_OFF, K_FULL, K_OPEN, K_HALF_POS } kind_t;

static float term_v(kind_t k, float vr, float vc, bool pos) {
  switch (k) {
    case K_FULL: return vr;
    case K_OPEN: return vc + 0.4f * (vr - vc);
    case K_HALF_POS: return pos ? vr : vc;
    default: return vc;
  }
}

static void make_half(cc_half_t *h, bool pos, const kind_t k[CC_NTERM], float vpk, cc_ms_t t_end, float v_ac) {
  cc_burst_t b[12];
  memset(b, 0, sizeof(b));
  for (int i = 0; i < 12; i++) {
    const float ph = 15.0f + 13.6f * (float)i;
    const float v = vpk * sinf(ph * 3.14159265f / 180.0f) * (pos ? 1.0f : -1.0f);
    b[i].v_r1 = b[i].v_r2 = v / 2.0f;
    b[i].v_c1 = b[i].v_c2 = -v / 2.0f;
    for (int t = 0; t < CC_NTERM; t++) b[i].v_t[t] = term_v(k[t], b[i].v_r1, b[i].v_c1, pos);
    b[i].phase_deg = ph;
  }
  cc_half_classify(&SCFG, b, 12, v_ac, 60, t_end, h);
}

static void fill_window(cc_sense_t *s, const kind_t k[CC_NTERM], float vpk, float v_ac, cc_ms_t *t) {
  for (int i = 0; i < CC_WIN_HALVES; i++) {
    cc_half_t h;
    *t += 8;
    make_half(&h, (i & 1) == 0, k, vpk, *t, v_ac);
    cc_sense_push(s, &h);
  }
}

static void test_window_end_to_end(void) {
  cc_sense_t s;
  cc_ms_t t = 1000;
  cc_sense_init(&s, 60, t);
  const kind_t k[CC_NTERM] = {K_OFF, K_FULL, K_HALF_POS, K_OPEN};
  fill_window(&s, k, 33.9f, 24.0f, &t);
  cc_sense_frame_t f;
  cc_sense_frame(&s, t, &f);
  TEST_ASSERT_TRUE(f.complete);
  TEST_ASSERT_FALSE(f.f_sense_ref);
  TEST_ASSERT_FALSE(f.ac_xcheck_lost);
  TEST_ASSERT_EQUAL(CC_TS_OFF, f.t[CC_T_W1].ts);
  TEST_ASSERT_EQUAL(CC_TS_FULL, f.t[CC_T_Y1].ts);
  TEST_ASSERT_EQUAL(CC_TS_HALF_POS, f.t[CC_T_G].ts);
  TEST_ASSERT_EQUAL(CC_TS_OPEN, f.t[CC_T_RHSW].ts);
  TEST_ASSERT_EQUAL(CC_RHO_P, f.t[CC_T_RHSW].rho[CC_POS]);
  TEST_ASSERT_EQUAL(CC_RHO_P, f.t[CC_T_RHSW].rho[CC_NEG]);
}

static void test_incomplete_window_is_not_definite(void) {
  cc_sense_t s;
  cc_ms_t t = 0;
  cc_sense_init(&s, 60, t);
  const kind_t k[CC_NTERM] = {K_OFF, K_OFF, K_OFF, K_OPEN};
  for (int i = 0; i < 9; i++) {
    cc_half_t h;
    t += 8;
    make_half(&h, (i & 1) == 0, k, 33.9f, t, 24.0f);
    cc_sense_push(&s, &h);
  }
  cc_sense_frame_t f;
  cc_sense_frame(&s, t, &f);
  TEST_ASSERT_FALSE(f.complete);
  for (int i = 0; i < CC_NTERM; i++) TEST_ASSERT_EQUAL(CC_TS_AMBIGUOUS, f.t[i].ts);
  TEST_ASSERT_EQUAL(CC_RHO_X, f.t[CC_T_RHSW].rho[0]);
}

/* F_SENSE_REF: 3 consecutive mismatched half-cycles set it; a full window in tolerance clears it (Q-FW-2). */
static void test_sense_ref(void) {
  cc_sense_t s;
  cc_ms_t t = 0;
  cc_sense_init(&s, 60, t);
  const kind_t k[CC_NTERM] = {K_OFF, K_OFF, K_OFF, K_OPEN};
  for (int i = 0; i < 2; i++) {
    cc_half_t h;
    t += 8;
    make_half(&h, i & 1, k, 33.9f, t, 30.0f); /* V_AC says 30 VAC, peak says 24 */
    TEST_ASSERT_TRUE(h.ref_mismatch);
    cc_sense_push(&s, &h);
  }
  TEST_ASSERT_FALSE(s.f_sense_ref);
  cc_half_t h;
  t += 8;
  make_half(&h, 0, k, 33.9f, t, 30.0f);
  cc_sense_push(&s, &h);
  TEST_ASSERT_TRUE(s.f_sense_ref);
  cc_sense_frame_t f;
  cc_sense_frame(&s, t, &f);
  TEST_ASSERT_TRUE(f.f_sense_ref);
  fill_window(&s, k, 33.9f, 24.0f, &t);
  TEST_ASSERT_FALSE(s.f_sense_ref);
}

/* §2.4 cross-check: no valid >= 16 VAC peak for 0.1 s. */
static void test_ac_xcheck(void) {
  cc_sense_t s;
  cc_ms_t t = 0;
  cc_sense_init(&s, 60, t);
  const kind_t k[CC_NTERM] = {K_OFF, K_OFF, K_OFF, K_OPEN};
  fill_window(&s, k, 33.9f, 24.0f, &t);
  cc_sense_frame_t f;
  cc_sense_frame(&s, t + 100, &f);
  TEST_ASSERT_FALSE(f.ac_xcheck_lost);
  /* only 12 VAC peaks arrive from now on (one ~100 ms window) */
  const cc_ms_t t_last_ok = t;
  fill_window(&s, k, 12.0f * 1.414f, 12.0f, &t);
  cc_sense_frame(&s, t_last_ok + CC_AC_XCHECK_MS, &f);
  TEST_ASSERT_FALSE(f.ac_xcheck_lost); /* exactly 0.1 s: not yet */
  cc_sense_frame(&s, t_last_ok + CC_AC_XCHECK_MS + 10, &f);
  TEST_ASSERT_TRUE(f.ac_xcheck_lost);
}

/* Q-FW-52: the measured peak against the PFB threshold dead band */
static void pfb_half(cc_sense_t *s, float vpk, cc_ms_t t_end, bool ok) {
  cc_half_t h;
  memset(&h, 0, sizeof(h));
  h.peak_rc = vpk;
  h.peak_ok = ok;
  h.t_end = t_end;
  cc_sense_push(s, &h);
}
static void test_pfb_level(void) {
  cc_sense_t s;
  cc_sense_init(&s, 60, 0);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, 0)); /* no evidence at start */
  /* the band: [7.84, 10.31] V pk (contract §11a/HU12) */
  TEST_ASSERT_TRUE(CC_PFB_BAND_LO_VPK == 7.84f && CC_PFB_BAND_HI_VPK == 10.31f);
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_pfb_level_of_peak(10.32f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(10.31f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(8.37f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(7.84f));
  TEST_ASSERT_EQUAL(CC_PFBL_BELOW, cc_pfb_level_of_peak(7.83f));
  /* a peak above the band: ABOVE for CC_PFB_TW_MIN_MS, then no longer */
  pfb_half(&s, 14.1f, 100, true);
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_sense_pfb_level(&s, 100 + CC_PFB_TW_MIN_MS));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, 100 + CC_PFB_TW_MIN_MS + 1));
  /* a peak_ok = false half-cycle is no evidence either way */
  pfb_half(&s, 30.0f, 140, false);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, 140));
  /* in-band peaks keep the level at NONE (no compare) */
  cc_ms_t t = 140;
  for (int i = 0; i < 20; i++) pfb_half(&s, 9.0f, t += 8, true);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, t));
  /* peaks below the band: BELOW only once no peak >= LO for > 63 ms */
  const cc_ms_t t_lo = t;
  for (int i = 0; i < 7; i++) pfb_half(&s, 1.0f, t += 8, true); /* to t_lo + 56 */
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, t_lo + CC_PFB_TW_MIN_MS + 1));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, t_lo + CC_PFB_FALL_MAX_MS));
  pfb_half(&s, 1.0f, t = t_lo + CC_PFB_FALL_MAX_MS + 1, true);
  TEST_ASSERT_EQUAL(CC_PFBL_BELOW, cc_sense_pfb_level(&s, t));
  /* 8.0 V pk (in band, below the 8.37 V lowest threshold) resets BELOW */
  pfb_half(&s, 8.0f, t += 8, true);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, t));
  for (int i = 0; i < 9; i++) pfb_half(&s, 1.0f, t += 8, true);
  TEST_ASSERT_EQUAL(CC_PFBL_BELOW, cc_sense_pfb_level(&s, t));
  /* the sampler stops: no evidence after 63 ms without a peak_ok half */
  const cc_ms_t t_stop = t;
  TEST_ASSERT_EQUAL(CC_PFBL_BELOW, cc_sense_pfb_level(&s, t_stop + CC_PFB_FALL_MAX_MS));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_sense_pfb_level(&s, t_stop + CC_PFB_FALL_MAX_MS + 1));
  /* half_classify sets peak_ok from the clean bursts */
  const kind_t k[CC_NTERM] = {K_OFF, K_OFF, K_OFF, K_OPEN};
  cc_half_t h;
  make_half(&h, true, k, 33.9f, 1000, 24.0f);
  TEST_ASSERT_TRUE(h.peak_ok);
}

static void test_burst_validity(void) {
  cc_burst_t b;
  memset(&b, 0, sizeof(b));
  b.v_r1 = b.v_r2 = 15.0f;
  b.v_c1 = b.v_c2 = -15.0f;
  TEST_ASSERT_EQUAL(CC_BV_OK, cc_burst_validity(&SCFG, &b, 33.9f, 33.9f, 60));
  TEST_ASSERT_EQUAL(CC_BV_LOW_PCT, cc_burst_validity(&SCFG, &b, 50.0f, 33.9f, 60));
  b.v_r2 = 18.0f;
  TEST_ASSERT_EQUAL(CC_BV_RC_STEP, cc_burst_validity(&SCFG, &b, 33.9f, 33.9f, 60));
  b.v_r2 = 15.0f;
  b.v_t[1] = 39.9f;
  TEST_ASSERT_EQUAL(CC_BV_RAIL, cc_burst_validity(&SCFG, &b, 33.9f, 33.9f, 60));
  b.v_t[1] = 0;
  b.v_r1 = b.v_r2 = 3.0f;
  b.v_c1 = b.v_c2 = -3.0f;
  TEST_ASSERT_EQUAL(CC_BV_LOW_ABS, cc_burst_validity(&SCFG, &b, 6.0f, 33.9f, 60));
}

/* Finding 2: non-finite samples are never evidence. Old behaviour: a NaN
 * terminal sample was skipped, so an all-NaN terminal kept e_min = +Inf and
 * classified POWERED; NaN also passed the step and rail checks. */
static void test_nonfinite_samples(void) {
  TEST_ASSERT_NOT_EQUAL(CC_PC_POWERED, cc_class_from_e(INFINITY, -INFINITY, 0.0f, true));
  TEST_ASSERT_NOT_EQUAL(CC_PC_OFF, cc_class_from_e(NAN, NAN, NAN, true));
  cc_burst_t b[12];
  memset(b, 0, sizeof(b));
  for (int i = 0; i < 12; i++) {
    const float ph = 15.0f + 13.6f * (float)i;
    const float v = 33.9f * sinf(ph * 3.14159265f / 180.0f);
    b[i].v_r1 = b[i].v_r2 = v / 2.0f;
    b[i].v_c1 = b[i].v_c2 = -v / 2.0f;
    for (int t = 0; t < CC_NTERM; t++) b[i].v_t[t] = -v / 2.0f; /* every terminal at C: off */
    b[i].v_t[CC_T_W1] = NAN;                                     /* W1 sample corrupt in every burst */
    b[i].phase_deg = ph;
  }
  TEST_ASSERT_NOT_EQUAL(CC_BV_OK, cc_burst_validity(&SCFG, &b[5], 33.9f, 33.9f, 60));
  cc_half_t h;
  cc_half_classify(&SCFG, b, 12, 24.0f, 60, 100, &h);
  TEST_ASSERT_NOT_EQUAL(CC_PC_POWERED, h.t[CC_T_W1].pc);
  TEST_ASSERT_NOT_EQUAL(CC_PC_OFF, h.t[CC_T_W1].pc);
  TEST_ASSERT_NOT_EQUAL(CC_PC_OFF, h.t[CC_T_Y1].pc); /* the burst is no evidence for any terminal */
  TEST_ASSERT_FALSE(h.valid);
  /* a NaN reference sample: the burst is invalid, not "within the rails" */
  b[3].v_t[CC_T_W1] = 0.0f;
  b[3].v_r2 = NAN;
  TEST_ASSERT_NOT_EQUAL(CC_BV_OK, cc_burst_validity(&SCFG, &b[3], 33.9f, 33.9f, 60));
  b[3].v_r2 = INFINITY;
  TEST_ASSERT_NOT_EQUAL(CC_BV_OK, cc_burst_validity(&SCFG, &b[3], 33.9f, 33.9f, 60));
}

/* ---- predicate split (finding 14: independent expected outcomes) ----
 * Hand-written from §2.3 "Derived predicates", not from the implementation:
 *   not_energised = out in {off, open} and qualified
 *   off_verified  = out = off and qualified (never open)
 *   safe (TS_SAFE) = qualified, valid window, and (off, or open on a not-wired terminal)
 *   open_ok       = configured, qualified, valid window, open
 *   close_ok      = the interlock / close gate. */
typedef struct {
  cc_out_t o;
  bool q, rv, cf, nw;
  bool ne, ov, safe, open_ok, close_ok;
} pred_row_t;

static const pred_row_t PRED[] = {
    /* out            q  rv cf nw   ne ov sf ok cl */
    {CC_OUT_OFF,       1, 1, 1, 0,   1, 1, 1, 0, 1},
    {CC_OUT_OFF,       1, 0, 1, 0,   1, 1, 0, 0, 0}, /* invalid window: not safe, still "off" by out */
    {CC_OUT_OFF,       0, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_OPEN,      1, 1, 1, 0,   1, 0, 0, 1, 1}, /* open_ok: closes, never "off" */
    {CC_OUT_OPEN,      1, 1, 1, 1,   1, 0, 1, 1, 1}, /* not wired: TS_SAFE */
    {CC_OUT_OPEN,      1, 1, 0, 0,   1, 0, 0, 0, 0}, /* unconfigured, wired: neither */
    {CC_OUT_OPEN,      1, 0, 1, 0,   1, 0, 0, 0, 0}, /* one polarity only / invalid: blocks */
    {CC_OUT_OPEN,      0, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_FULL,      1, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_HALF_POS,  1, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_HALF_NEG,  1, 1, 1, 1,   0, 0, 0, 0, 0},
    {CC_OUT_AMBIGUOUS, 1, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_NO_AC,     1, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_UNKNOWN,   1, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_BENCH,     1, 1, 1, 0,   0, 0, 0, 0, 0},
    {CC_OUT_NOT_PRESENT, 1, 1, 0, 0, 0, 0, 0, 0, 0},
};

static void test_predicate_table(void) {
  static cc_core_t c;
  for (size_t i = 0; i < sizeof(PRED) / sizeof(PRED[0]); i++) {
    const pred_row_t *r = &PRED[i];
    memset(&c, 0, sizeof(c));
    c.qualified = r->q;
    c.ch[CC_Y1].out = r->o;
    c.ch[CC_Y1].raw_valid = r->rv;
    c.cfg.configured[CC_Y1] = r->cf;
    c.cfg.not_wired[CC_Y1] = r->nw;
    char msg[32];
    snprintf(msg, sizeof(msg), "row %u", (unsigned)i);
    TEST_ASSERT_EQUAL_MESSAGE(r->ne, cc_not_energised(&c, CC_Y1), msg);
    TEST_ASSERT_EQUAL_MESSAGE(!r->ne, cc_energised_or_unknown(&c, CC_Y1), msg);
    TEST_ASSERT_EQUAL_MESSAGE(r->ov, cc_off_verified(&c, CC_Y1), msg);
    TEST_ASSERT_EQUAL_MESSAGE(r->safe, cc_safe(&c, CC_Y1), msg);
    TEST_ASSERT_EQUAL_MESSAGE(r->open_ok, cc_open_ok(&c, CC_Y1), msg);
    TEST_ASSERT_EQUAL_MESSAGE(r->close_ok, cc_close_ok(&c, CC_Y1), msg);
  }
}

/* ---- predicate split, exhaustive over out x qualified x raw_valid x configured x not_wired ---- */
static void test_predicate_split_exhaustive(void) {
  static cc_core_t c;
  for (int o = CC_OUT_NOT_PRESENT; o <= CC_OUT_OPEN; o++)
    for (int q = 0; q < 2; q++)
      for (int rv = 0; rv < 2; rv++)
        for (int cf = 0; cf < 2; cf++)
          for (int nw = 0; nw < 2; nw++) {
            memset(&c, 0, sizeof(c));
            c.qualified = q;
            c.ch[CC_W1].out = (cc_out_t)o;
            c.ch[CC_W1].raw_valid = rv;
            c.cfg.configured[CC_W1] = cf;
            c.cfg.not_wired[CC_W1] = nw;
            const bool ne = cc_not_energised(&c, CC_W1);
            const bool ov = cc_off_verified(&c, CC_W1);
            /* open is never off_verified */
            if (o == CC_OUT_OPEN) TEST_ASSERT_FALSE(ov);
            if (ov) TEST_ASSERT_TRUE(ne);
            TEST_ASSERT_EQUAL(ne, (o == CC_OUT_OFF || o == CC_OUT_OPEN) && q);
            TEST_ASSERT_EQUAL(!ne, cc_energised_or_unknown(&c, CC_W1));
            /* close_ok: independent oracle in test_predicate_table; here only
             * the spec's structural claims (nothing closes from an invalid
             * window or unqualified sense; open closes only via open_ok or
             * not-wired TS_SAFE) */
            if (o == CC_OUT_OPEN && cf && !nw && q && rv) TEST_ASSERT_TRUE(cc_close_ok(&c, CC_W1));
            if (o != CC_OUT_OFF && o != CC_OUT_OPEN) TEST_ASSERT_FALSE(cc_close_ok(&c, CC_W1));
            /* open counts as TS_SAFE only when configured as not wired */
            if (o == CC_OUT_OPEN && !nw) TEST_ASSERT_FALSE(cc_safe(&c, CC_W1));
            /* nothing is safe from an invalid window or unqualified sense */
            if (!rv || !q) TEST_ASSERT_FALSE(cc_close_ok(&c, CC_W1));
            /* the word "Off" only ever with off_verified; "calls stopped" only with open */
            const cc_word_t w = cc_render_channel(&c, CC_W1);
            if (w == CC_WORD_OFF) TEST_ASSERT_TRUE(ov);
            if (w == CC_WORD_CALLS_STOPPED) TEST_ASSERT_EQUAL(CC_OUT_OPEN, o);
            if (!cf) TEST_ASSERT_EQUAL(CC_WORD_NONE, w);
          }
}

static void test_all_off(void) {
  static cc_core_t c;
  memset(&c, 0, sizeof(c));
  c.qualified = true;
  c.cfg.configured[CC_W1] = c.cfg.configured[CC_G] = true;
  c.ch[CC_W1].out = CC_OUT_OFF;
  c.ch[CC_G].out = CC_OUT_OPEN;
  c.ch[CC_Y1].out = CC_OUT_FULL; /* not configured: ignored */
  TEST_ASSERT_FALSE(cc_render_all_off(&c)); /* open G is not off */
  c.ch[CC_G].out = CC_OUT_OFF;
  TEST_ASSERT_TRUE(cc_render_all_off(&c));
  c.qualified = false;
  TEST_ASSERT_FALSE(cc_render_all_off(&c));
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_class_edges);
  RUN_TEST(test_off_coverage);
  RUN_TEST(test_ts_from_pols);
  RUN_TEST(test_rho);
  RUN_TEST(test_window_end_to_end);
  RUN_TEST(test_incomplete_window_is_not_definite);
  RUN_TEST(test_sense_ref);
  RUN_TEST(test_ac_xcheck);
  RUN_TEST(test_pfb_level);
  RUN_TEST(test_burst_validity);
  RUN_TEST(test_nonfinite_samples);
  RUN_TEST(test_predicate_table);
  RUN_TEST(test_predicate_split_exhaustive);
  RUN_TEST(test_all_off);
  return UNITY_END();
}
