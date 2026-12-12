/*
 * Terminal sense: bursts -> half-cycles -> 6-cycle windows (§2.3; power v7.4-v7.6 §5.7, §9.1).
 *
 * The board port delivers bursts already scaled to volts relative to logic
 * ground, with the burst's phase within its half-cycle (degrees from the
 * v_RC zero crossing). Everything below is pure arithmetic.
 */
#ifndef CC_SENSE_H
#define CC_SENSE_H

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

/* One burst: C, R, W1, Y1, G, Rh_sw, R, C in <= 80 us (§2.3). Sample slots 0..7. */
typedef struct {
  float v_c1, v_r1;
  float v_t[CC_NTERM]; /* slots 2..5 in cc_term_t order */
  float v_r2, v_c2;
  float phase_deg; /* 0..180 within the half-cycle */
  /* Round 7 #1 (HU12, contract §11a/§11c): the ADS7953 CH0 (V_AC sense)
   * sample taken with this burst, as its own value and its own time. The
   * terminal slots above are never used for the PFB level or AC return.
   *  ch0:      a CH0 sample was taken (false: none; memset-safe);
   *  v_ch0:    volts at the ADC pin (V_AC_pk = 22 x v_ch0 + 1.475 V);
   *  t_ch0_us: the time of that CH0 conversion on the board port's us
   *            clock (same epoch as cc_ms_t * 1000), never earlier than the
   *            real sample; 0: unstamped (never an AC-return time). */
  bool ch0;
  float v_ch0;
  int64_t t_ch0_us;
} cc_burst_t;

typedef struct {
  float fs_lo, fs_hi;  /* ADC input range in volts (rail check, 1 % FS) */
  float burst_us;      /* burst duration (slot 0 to slot 7) */
} cc_sense_cfg_t;

#define CC_HALF_MAX_BURSTS 32
#define CC_WIN_HALVES 12          /* T_WIN = 6 cycles */
#define CC_WIN_MIN_VALID_PER_POL 5 /* >= 5 of 6 per polarity (power v7.4 §9.1; Q-FW-3) */
#define CC_HALF_MIN_VALID_BURSTS 4
#define CC_SENSE_REF_TOL 0.10f
#define CC_SENSE_REF_COUNT 3
#define CC_SENSE_REF_CLEAR_COUNT 12 /* Q-FW-2: clear after one full window in tolerance */
#define CC_COV_WIN_START_DEG 44.4f  /* asin(0.70) */
#define CC_COV_WIN_END_DEG 135.6f
#define CC_COV_EDGE_DEG 24.0f
#define CC_COV_GAP_DEG 46.0f

typedef struct {
  cc_pc_t pc;
  float e_min, e_max;
  float v_peak;  /* max |v_T - v_C| over valid bursts */
  bool coverage; /* OFF_COVERAGE */
} cc_half_term_t;

typedef struct {
  cc_pol_t pol;
  bool valid;
  uint8_t n_valid;
  float peak_rc; /* half-cycle |v_RC| peak (terminal sense, §2.4 cross-check) */
  bool ref_mismatch; /* |peak - V_AC*sqrt2| > 10 % */
  cc_ms_t t_end;
  /* Round 7 #1 (HU12, contract §11a/§11c): the PFB level and AC return come
   * from CH0 only.
   *  vac_pk: V_AC_pk = 22 x (max CH0 sample of this half) + 1.475 V;
   *  vac_ok: vac_pk rests on >= CC_HALF_MIN_VALID_BURSTS finite CH0 samples;
   *  t_first_above: "AC return = the first CH0 sample with V_AC_pk >
   *    10.31 V": the earliest stamped CH0 sample of this half whose own value
   *    gives V_AC_pk > CC_PFB_BAND_HI_VPK, as ceil(t_ch0_us / 1000) (never
   *    before the sample); CC_NEVER: none (an unstamped qualifying sample is
   *    never a return time). */
  float vac_pk;
  bool vac_ok;
  cc_ms_t t_first_above;
  cc_half_term_t t[CC_NTERM];
} cc_half_t;

/* Validity of one burst against its half-cycle (§2.3 "Validity"). */
typedef enum {
  CC_BV_OK = 0,
  CC_BV_RC_STEP, /* |R2-R1| or |C2-C1| > slope + 1 % FS */
  CC_BV_RAIL,    /* a channel within 1 % of a rail */
  CC_BV_LOW_PCT, /* |v_RC| < 70 % of the half-cycle peak */
  CC_BV_LOW_ABS, /* |v_RC| < 8 V */
  CC_BV_NONFINITE /* a non-finite sample or e (finding 2): never evidence */
} cc_bv_t;

cc_bv_t cc_burst_validity(const cc_sense_cfg_t *cfg, const cc_burst_t *b, float half_peak, float vpk_ref,
                          uint16_t mains_hz);
/* e for terminal t of a burst, with R and C interpolated to its sample slot. */
float cc_burst_e(const cc_burst_t *b, cc_term_t t, float *v_rc_out, float *v_tc_out);
/* Class of one terminal from e_min/e_max/peak/coverage (§2.3 class edges). */
cc_pc_t cc_class_from_e(float e_min, float e_max, float v_peak, bool coverage);
/* OFF_COVERAGE over a sorted list of valid burst phases. */
bool cc_off_coverage(const float *phases, size_t n);

void cc_half_classify(const cc_sense_cfg_t *cfg, const cc_burst_t *b, size_t n, float v_ac_rms, uint16_t mains_hz,
                      cc_ms_t t_end, cc_half_t *out);

/* ---- windows ---- */
typedef struct {
  bool valid[2];
  cc_pc_t pc[2];
  float e_lo[2], e_hi[2];
  cc_ts_t ts;      /* window TS_STATE without NO_AC/T_BLANK (applied by the supervisor) */
  cc_rho_t rho[2]; /* per-polarity probe reading (meaningful for RHSW) */
} cc_term_win_t;

typedef struct {
  cc_ms_t t_start, t_end;
  bool complete;
  bool f_sense_ref;
  bool ac_xcheck_lost; /* §2.4 cross-check: no valid >= 16 VAC rms-equivalent peak for 0.1 s */
  uint16_t mains_hz;
  cc_term_win_t t[CC_NTERM];
} cc_sense_frame_t;

typedef struct {
  cc_half_t ring[CC_WIN_HALVES];
  unsigned n, head;
  unsigned ref_bad_run, ref_good_run;
  bool f_sense_ref;
  cc_ms_t last_ac_ok_ms;
  uint16_t mains_hz;
} cc_sense_t;

void cc_sense_init(cc_sense_t *s, uint16_t mains_hz, cc_ms_t now);
void cc_sense_push(cc_sense_t *s, const cc_half_t *h);
void cc_sense_frame(const cc_sense_t *s, cc_ms_t now, cc_sense_frame_t *f);

/* Per-polarity aggregation and window TS (exposed for tests). */
cc_ts_t cc_ts_from_pols(bool valid_pos, cc_pc_t pos, bool valid_neg, cc_pc_t neg, bool f_sense_ref);
cc_rho_t cc_rho_from_pol(bool valid, cc_pc_t pc, float e_lo, float e_hi, bool f_sense_ref);

/* Mains timing (§2.3): T_BLANK = 3 cycles, T_WIN = 6 cycles; T_DETECT (path A'). */
static inline cc_ms_t cc_t_blank_ms(uint16_t hz) { return hz == 50 ? 60 : 50; }
static inline cc_ms_t cc_t_win_ms(uint16_t hz) { return hz == 50 ? 120 : 100; }
static inline cc_ms_t cc_t_detect_ms(uint16_t hz) { return hz == 50 ? 310 : 270; }
static inline cc_ms_t cc_t_proof_ms(uint16_t hz) {
  return cc_t_blank_ms(hz) + cc_t_win_ms(hz) + CC_CLASSIFY_PERIOD_MS;
}
/* Round 2 F2: a window whose t_end - t_start differs from T_WIN by more than
 * this is implausible (gapped, compressed or mis-stamped) and is no window.
 * 10 ms covers the integer half-cycle rounding (12 x 8 ms = 96 ms at 60 Hz). */
#define CC_WIN_LEN_TOL_MS 10

/* Build a synthetic window entry for terminal t (tests and the stub port). */
void cc_frame_set_ts(cc_sense_frame_t *f, cc_term_t t, cc_ts_t ts);
void cc_frame_set_rho(cc_sense_frame_t *f, cc_rho_t pos, cc_rho_t neg);

#ifdef __cplusplus
}
#endif
#endif
