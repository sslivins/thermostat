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

/* ---- PFB_OK cross-check monitor (round 6: HU12 qualification, dwell,
 * suspension; cc_pfb) ---- */
static void ph(cc_pfb_t *p, float vpk, cc_ms_t t_end, bool ok) {
  cc_half_t h;
  memset(&h, 0, sizeof(h));
  h.peak_rc = vpk;
  h.peak_ok = ok;
  h.t_end = t_end;
  cc_pfb_half(p, &h, 60);
}
/* n halves 8 ms apart ending at *t + 8, *t + 16, ... */
static void ph_run(cc_pfb_t *p, float vpk, int n, cc_ms_t *t) {
  for (int i = 0; i < n; i++) ph(p, vpk, *t += 8, true);
}

static void test_pfb_band_and_classify(void) {
  /* the band: [7.84, 10.31] V pk (contract §11a/§11c HU12) */
  TEST_ASSERT_TRUE(CC_PFB_BAND_LO_VPK == 7.84f && CC_PFB_BAND_HI_VPK == 10.31f);
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_pfb_level_of_peak(10.32f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(10.31f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(8.37f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(7.84f));
  TEST_ASSERT_EQUAL(CC_PFBL_BELOW, cc_pfb_level_of_peak(7.83f));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_level_of_peak(NAN));
  /* half_classify: clean bursts give peak_ok; a dead line (0 V bursts, v_RC
   * = 0 so e is undefined) is still a valid 0 V peak, else BELOW could never
   * form at a real loss */
  const kind_t k[CC_NTERM] = {K_OFF, K_OFF, K_OFF, K_OPEN};
  cc_half_t h;
  make_half(&h, true, k, 33.9f, 1000, 24.0f);
  TEST_ASSERT_TRUE(h.peak_ok);
  make_half(&h, true, k, 0.0f, 1000, 24.0f);
  TEST_ASSERT_TRUE(h.peak_ok);
  TEST_ASSERT_TRUE(h.peak_rc < 0.01f);
  TEST_ASSERT_FALSE(h.valid); /* no terminal evidence, but the peak stands */
  /* rail bursts are no peak evidence */
  cc_burst_t rb[12];
  memset(rb, 0, sizeof(rb));
  for (int i = 0; i < 12; i++) {
    rb[i].v_r1 = rb[i].v_r2 = SCFG.fs_hi;
    rb[i].phase_deg = 15.0f + 13.6f * (float)i;
  }
  cc_half_t hb;
  cc_half_classify(&SCFG, rb, 12, 24.0f, 60, 1000, &hb);
  TEST_ASSERT_FALSE(hb.peak_ok);
}

static void test_pfb_runs(void) {
  cc_pfb_t p;
  cc_pfb_init(&p);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, 0, 60)); /* cold start: no evidence */
  /* ABOVE: >= 55 ms from the first half's start (t_end - 8). Halves end
   * at 108..: 6 halves span 48 ms (no), 7 span 56 ms (yes) */
  cc_ms_t t = 100;
  ph_run(&p, 33.9f, 6, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  ph_run(&p, 33.9f, 1, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_pfb_expect(&p, t, 60));
  /* stale: one half period + one poll after the last half, then NONE */
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_pfb_expect(&p, t + cc_pfb_stale_ms(60), 60));
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t + cc_pfb_stale_ms(60) + 1, 60));
  /* BELOW: >= 63 ms: 7 halves span 56 ms (no), 8 span 64 ms (yes) */
  ph_run(&p, 1.0f, 7, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  ph_run(&p, 1.0f, 1, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_BELOW, cc_pfb_expect(&p, t, 60));
  /* an in-band half (8.0 V: below the 8.37 V lowest threshold) breaks it */
  ph(&p, 8.0f, t += 8, true);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  ph_run(&p, 1.0f, 7, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  /* an isolated peak above (one half) never forms ABOVE; it breaks BELOW */
  ph(&p, 33.9f, t += 8, true);
  ph(&p, 9.0f, t += 8, true);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  /* alternating above / in band: never */
  for (int i = 0; i < 40; i++) ph(&p, (i & 1) ? 9.0f : 33.9f, t += 8, true);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  /* invalid half (peak_ok = 0) inside a run resets it */
  ph_run(&p, 33.9f, 6, &t);
  ph(&p, 33.9f, t += 8, false);
  ph_run(&p, 33.9f, 6, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  ph_run(&p, 33.9f, 1, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_pfb_expect(&p, t, 60));
  /* a non-finite peak resets */
  ph(&p, NAN, t += 8, true);
  ph_run(&p, 33.9f, 6, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  /* a missing half (gap 16 ms > 12) resets: the run restarts at that half */
  ph_run(&p, 33.9f, 3, &t);
  t += 8; /* one half lost */
  ph_run(&p, 33.9f, 6, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  ph_run(&p, 33.9f, 1, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_ABOVE, cc_pfb_expect(&p, t, 60));
  /* an out-of-order (or repeated) half resets and is ignored */
  ph(&p, 33.9f, t, true);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  ph_run(&p, 33.9f, 6, &t);
  TEST_ASSERT_EQUAL(CC_PFBL_NONE, cc_pfb_expect(&p, t, 60));
  /* the real 60 Hz grid (8.33 ms): ABOVE at the 7th half */
  cc_pfb_init(&p);
  int64_t us = 5000000;
  for (int i = 1; i <= 7; i++) {
    us += 8333;
    ph(&p, 33.9f, us / 1000, true);
    TEST_ASSERT_EQUAL(i == 7 ? CC_PFBL_ABOVE : CC_PFBL_NONE, cc_pfb_expect(&p, us / 1000, 60));
  }
}

/* a 1 ms timeline: halves every 8 ms at vpk, polls every 10 ms */
typedef struct {
  cc_pfb_t p;
  cc_ms_t t, next_half, next_poll;
  float vpk;
  bool ac_fail, pfb_ok, st_ok, halves;
  cc_ms_t fault_at;
} pl_t;
static void pl_init(pl_t *l) {
  memset(l, 0, sizeof(*l));
  cc_pfb_init(&l->p);
  l->t = 0;
  l->next_half = 8;
  l->next_poll = 10;
  l->st_ok = l->halves = true;
  l->fault_at = CC_NEVER;
}
static void pl_run(pl_t *l, cc_ms_t ms) {
  const cc_ms_t end = l->t + ms;
  while (l->t < end) {
    l->t++;
    if (l->t == l->next_half) {
      if (l->halves) ph(&l->p, l->vpk, l->t, true);
      l->next_half += 8;
    }
    if (l->t == l->next_poll) {
      if (cc_pfb_poll(&l->p, l->t, 60, l->st_ok, l->ac_fail, l->pfb_ok)) l->fault_at = l->t;
      l->next_poll += 10;
    }
  }
}

static void test_pfb_dwell(void) {
  pl_t l;
  /* stuck low with AC present: ABOVE at 56 (polled at 60) disagrees with
   * PFB_OK = 0; the dwell starts at 60 and the fault lands at 170 */
  pl_init(&l);
  l.vpk = 33.9f;
  pl_run(&l, 169);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 1);
  TEST_ASSERT_EQUAL_INT64(170, l.fault_at);
  TEST_ASSERT_TRUE(l.p.fault);
  /* latched: no second report; clear restarts a fresh dwell */
  l.fault_at = CC_NEVER;
  pl_run(&l, 200);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  cc_pfb_clear(&l.p);
  pl_run(&l, 110);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 10);
  TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
  /* agreement: nothing */
  pl_init(&l);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 2000);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  /* one agreeing poll resets the dwell */
  l.pfb_ok = false;
  pl_run(&l, 100);
  l.pfb_ok = true;
  pl_run(&l, 10);
  l.pfb_ok = false;
  pl_run(&l, 100);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 30);
  TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
  /* a failed status read resets the dwell (no evidence) */
  pl_init(&l);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 200);
  l.pfb_ok = false;
  pl_run(&l, 100);
  l.st_ok = false;
  pl_run(&l, 10);
  l.st_ok = true;
  pl_run(&l, 100);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 30);
  TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
  /* a missed poll (a 30 ms gap, e.g. a blocking flash write) resets it */
  pl_init(&l);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 200);
  l.pfb_ok = false;
  pl_run(&l, 100);
  l.next_poll += 20; /* two polls skipped */
  pl_run(&l, 30);
  pl_run(&l, 100);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 20);
  TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
  /* the sampler stops: the expectation lapses, no compare */
  pl_init(&l);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 200);
  l.halves = false;
  l.pfb_ok = false;
  pl_run(&l, 2000);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  /* in the band: no compare either way */
  pl_init(&l);
  l.vpk = 9.0f;
  pl_run(&l, 2000);
  l.pfb_ok = true;
  pl_run(&l, 2000);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
}

/* Round 5 #6 / HU12 @ 6fe96ee: the deadlines across every phase of the
 * half-cycle grid against the 10 ms poll grid (offset 0-9 ms). Loss
 * (stuck high): fault <= t_ref + 183, t_ref = the first poll after the end
 * of the first half below. Off-grid resume (stuck low, AC_FAIL never
 * clears): the suspension ends at the first poll >= t_ret + 1666, the
 * fault <= t_ret + 1786. t_q corner (AC_FAIL read clear at the first poll
 * after the return half, before ABOVE has formed): <= t_q + 175. */
static void test_pfb_phase_sweep(void) {
  cc_ms_t max_loss = 0, max_res = 0, min_res = 1000000, max_tq = 0;
  for (cc_ms_t off = 0; off < 10; off++) {
    pl_t l;
    /* loss */
    pl_init(&l);
    l.next_half = 8 + off;
    l.vpk = 33.9f;
    l.pfb_ok = true;
    pl_run(&l, 300);
    l.vpk = 0.0f;
    l.ac_fail = true;
    const cc_ms_t first_below_end = l.next_half;
    const cc_ms_t t_ref = ((first_below_end + 9) / 10) * 10;
    pl_run(&l, 400);
    TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
    TEST_ASSERT_TRUE(l.fault_at - t_ref <= 183);
    if (l.fault_at - t_ref > max_loss) max_loss = l.fault_at - t_ref;
    /* off-grid resume */
    pl_init(&l);
    l.next_half = 8 + off;
    l.ac_fail = true;
    pl_run(&l, 1000);
    l.vpk = 33.9f;
    pl_run(&l, 20);
    TEST_ASSERT_TRUE(l.p.susp);
    const cc_ms_t t_ret = l.p.t_ret;
    pl_run(&l, 1665 - (l.t - t_ret));
    TEST_ASSERT_TRUE(l.p.susp); /* never ends before return + 1666 */
    pl_run(&l, 200);
    TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
    TEST_ASSERT_TRUE(l.fault_at - t_ret <= 1786);
    TEST_ASSERT_TRUE(l.fault_at - t_ret > 1666 + 100);
    if (l.fault_at - t_ret > max_res) max_res = l.fault_at - t_ret;
    if (l.fault_at - t_ret < min_res) min_res = l.fault_at - t_ret;
    /* t_q before ABOVE */
    pl_init(&l);
    l.next_half = 8 + off;
    l.ac_fail = true;
    pl_run(&l, 1000);
    const cc_ms_t ret_end = l.next_half;
    l.vpk = 33.9f;
    pl_run(&l, ret_end - l.t);
    l.ac_fail = false;
    const cc_ms_t t_q = ((l.t / 10) + 1) * 10;
    pl_run(&l, 400);
    TEST_ASSERT_TRUE(l.fault_at != CC_NEVER);
    TEST_ASSERT_TRUE(l.fault_at - t_q <= 175);
    if (l.fault_at - t_q > max_tq) max_tq = l.fault_at - t_q;
  }
  printf("pfb phase sweep: loss t_ref+%lld (<=183), resume t_ret+%lld..%lld (<=1786), t_q corner t_q+%lld\n",
         (long long)max_loss, (long long)min_res, (long long)max_res, (long long)max_tq);
}
static void test_pfb_loss_and_return(void) {
  pl_t l;
  /* stuck high at a real loss: the first half below ends at 208 (start
   * 200); BELOW forms at the 8th (264), polled at 270, fault at 380; the
   * contract's t_ref is the first poll with V_AC_pk < 7.84 V (210):
   * 380 <= 210 + 183 */
  pl_init(&l);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 200);
  l.vpk = 0.0f;
  l.ac_fail = true;
  pl_run(&l, 179);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 1);
  TEST_ASSERT_EQUAL_INT64(380, l.fault_at);
  TEST_ASSERT_TRUE(l.fault_at <= 210 + 183);

  /* return with PFB_OK stuck low and AC_OK never re-qualifying: suspended
   * from the return (the first half above ends at 1008, t_ret = 1000)
   * until the first poll at or after 1000 + 1666 = 2666 (2670); ABOVE is
   * already formed, so the dwell starts there and the fault lands at 2780
   * = return + 1780 (<= 1786; <= 1841) */
  pl_init(&l);
  l.vpk = 0.0f;
  l.ac_fail = true;
  pl_run(&l, 1000);
  TEST_ASSERT_TRUE(l.p.lost);
  l.vpk = 33.9f; /* PFB_OK stays 0, AC_FAIL stays 1 */
  pl_run(&l, 1779);
  TEST_ASSERT_TRUE(l.p.susp == false);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 1);
  TEST_ASSERT_EQUAL_INT64(2780, l.fault_at);

  /* the same, AC_OK re-qualifying at t_q = 1500: the comparison runs from
   * the poll that reads AC_FAIL clear; fault at t_q + 110 <= t_q + 175 */
  pl_init(&l);
  l.ac_fail = true;
  pl_run(&l, 1000);
  l.vpk = 33.9f;
  pl_run(&l, 500);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  l.ac_fail = false;
  pl_run(&l, 119); /* t_q = the poll at 1510 that reads AC_FAIL clear */
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);
  pl_run(&l, 1);
  TEST_ASSERT_EQUAL_INT64(1510 + 110, l.fault_at);

  /* the same, with PFB_OK agreeing at the return: no fault ever */
  pl_init(&l);
  l.ac_fail = true;
  pl_run(&l, 1000);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 3000);
  l.ac_fail = false;
  pl_run(&l, 3000);
  TEST_ASSERT_EQUAL_INT64(CC_NEVER, l.fault_at);

  /* a loss during the suspension ends it (a loss is never suspended):
   * PFB_OK stuck high, the line drops again 300 ms after the return */
  pl_init(&l);
  l.ac_fail = true;
  pl_run(&l, 1000);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 300);
  TEST_ASSERT_TRUE(l.p.susp);
  l.vpk = 0.0f;
  pl_run(&l, 200);
  TEST_ASSERT_FALSE(l.p.susp);
  TEST_ASSERT_TRUE(l.fault_at != CC_NEVER && l.fault_at <= 1300 + 10 + 183);

  /* no loss source (AC_FAIL clear, PFB_OK = 1, peaks in band) is no loss:
   * a return edge never forms, nothing is suspended */
  pl_init(&l);
  l.vpk = 9.0f;
  l.pfb_ok = true;
  pl_run(&l, 500);
  l.vpk = 33.9f;
  pl_run(&l, 100);
  TEST_ASSERT_FALSE(l.p.susp);

  /* a sag into the band with AC_FAIL set but PFB_OK = 1 is not a loss
   * either: when the peaks come back above with PFB_OK now stuck low (AC_FAIL
   * still set), the comparison is not suspended: fault inside 200 ms */
  pl_init(&l);
  l.vpk = 33.9f;
  l.pfb_ok = true;
  pl_run(&l, 200);
  l.vpk = 9.0f;
  l.ac_fail = true;
  pl_run(&l, 500);
  TEST_ASSERT_FALSE(l.p.lost);
  l.vpk = 33.9f;
  pl_run(&l, 100); /* ABOVE forms, PFB_OK agrees */
  l.pfb_ok = false;
  pl_run(&l, 200);
  TEST_ASSERT_FALSE(l.p.susp);
  TEST_ASSERT_TRUE(l.fault_at != CC_NEVER && l.fault_at <= 800 + 130);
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
  RUN_TEST(test_pfb_band_and_classify);
  RUN_TEST(test_pfb_runs);
  RUN_TEST(test_pfb_dwell);
  RUN_TEST(test_pfb_loss_and_return);
  RUN_TEST(test_pfb_phase_sweep);
  RUN_TEST(test_burst_validity);
  RUN_TEST(test_nonfinite_samples);
  RUN_TEST(test_predicate_table);
  RUN_TEST(test_predicate_split_exhaustive);
  RUN_TEST(test_all_off);
  return UNITY_END();
}
