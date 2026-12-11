/*
 * Master decision tables as pure functions (§2.3.1, §2.3.2):
 * known-short masks, pre-close probe stage 1 (r1-r11) and stage 2 (t1-t7),
 * proof rows (p1, p5, p1b, p2, p3, p4, p6, p7) and the §2.3.1 check table.
 * The supervisor (cc_core) only sequences these; tests drive them exhaustively.
 */
#ifndef CC_TABLES_H
#define CC_TABLES_H

#include "cc/cc_types.h"

#ifdef __cplusplus
extern "C" {
#endif

#define CC_PBIT(p) ((uint8_t)(1u << (p))) /* polarity bit: CC_POS -> 1, CC_NEG -> 2 */

/* One member of K (known shorts). */
typedef struct {
  bool in_k;
  cc_short_kind_t kind;
  cc_cls_t cls;
  cc_cause_t cause;
} cc_kent_t;

typedef struct {
  uint8_t m;        /* M(K): polarities expected to read O */
  uint8_t blocking; /* blocking polarities of HALF_* members */
} cc_mask_t;

cc_mask_t cc_mask_of(const cc_kent_t k[CC_NCH]);
bool cc_k_empty(const cc_kent_t k[CC_NCH]);

/* ---- stage 1 (Rh_sw) ---- */
typedef enum {
  CC_S1_R1 = 1, CC_S1_R2, CC_S1_R3, CC_S1_R4, CC_S1_R5, CC_S1_R6,
  CC_S1_R7, CC_S1_R8, CC_S1_R9, CC_S1_R10, CC_S1_R11
} cc_s1_t;
cc_s1_t cc_probe_stage1(cc_rho_t rp, cc_rho_t rn, cc_mask_t m, bool any_term_full);

/* Is the probe pattern the masked/clean pattern sense qualification expects with the master open? */
bool cc_rhsw_open_pattern_ok(cc_rho_t rp, cc_rho_t rn, cc_mask_t m);

/* ---- stage 2 (terminals) ---- */
typedef enum { CC_S2_NONE = 0, CC_S2_T1, CC_S2_T2, CC_S2_T3, CC_S2_T4, CC_S2_T5, CC_S2_T6, CC_S2_T7 } cc_s2_t;

typedef struct {
  bool configured[CC_NCH];
  bool in_k[CC_NCH];
  cc_ts_t ts[CC_NCH];
  bool qm_closed_this_boot;
  bool stage1_clean; /* r9 (else masked r10 or master short r6/r7) */
  bool excluded[CC_NCH]; /* G excluded from this close after t1 (F_SENSE_AMBIG_G) */
} cc_s2_in_t;

typedef struct {
  cc_s2_t row;      /* deciding row; T7 = go to step 5 */
  uint8_t terms;    /* terminals the row names (bit per channel) */
  int external;     /* t5 terminal or -1 */
  uint8_t open_ok;  /* t6b terminals (F_OPEN_x) */
} cc_s2_out_t;

void cc_probe_stage2(const cc_s2_in_t *in, cc_s2_out_t *out);

/* ---- proof (step 5) ---- */
typedef enum { CC_P_NONE = 0, CC_P1, CC_P5, CC_P1B, CC_P2, CC_P3, CC_P4, CC_P6, CC_P7 } cc_prow_t;

typedef struct {
  cc_rho_t rh[2];
  cc_ts_t rh_ts;
  bool f_sense_ref, ac_fail, status_ok;
  bool configured[CC_NCH];
  bool in_k[CC_NCH];
  cc_cls_t k_cls[CC_NCH];
  bool external[CC_NCH];
  cc_ts_t ts[CC_NCH];
  /* Excluded from this close at t1 (G only): its ambiguity is not a p1b
   * abort, but a powered reading is still p2 (never good evidence). */
  bool excluded[CC_NCH];
} cc_proof_in_t;

/* Evaluate one valid post-blank classification. *term is set for p2/p3/p4. */
cc_prow_t cc_proof_eval(const cc_proof_in_t *in, int *term);
static inline bool cc_prow_non_passing(cc_prow_t r) {
  return r == CC_P1 || r == CC_P1B || r == CC_P3 || r == CC_P7;
}

/* ---- §2.3.1 check decision ---- */
typedef enum {
  CC_CKR_STUCK_ON = 1,
  CC_CKR_EXTERNAL,
  CC_CKR_UNRESOLVED_MASKED,
  CC_CKR_SENSE_HW,
  CC_CKR_AMBIG_WAIT,
  CC_CKR_UNEXPECTED_LIVE,
  CC_CKR_BACKFEED,
  CC_CKR_CLEAR  /* F_MASTER_SHORT known: the terminal is no longer powered; nothing found (Q-FW-31) */
} cc_ckr_t;

typedef struct {
  cc_ts_t tsx;          /* the terminal under check */
  cc_rho_t rh[2];
  cc_mask_t m;
  bool k_empty;
  bool other_full;      /* another terminal full */
  bool any_ambiguous;   /* any terminal ambiguous */
  bool window_ok;       /* status read, no F_SENSE_REF, no AC_FAIL / NO_AC, tsx window valid */
  bool master_short;    /* F_MASTER_SHORT known: R is always on the terminal feed (Q-FW-31) */
} cc_ckr_in_t;

cc_ckr_t cc_check_decide(const cc_ckr_in_t *in, bool *master_short);

/* Rh_sw reads powered (W or H) on either polarity. */
static inline bool cc_rho_powered(cc_rho_t r) { return r == CC_RHO_W || r == CC_RHO_H; }

/* Terminal powered at a short's class (proof p3/p6). */
bool cc_ts_at_class(cc_ts_t ts, cc_cls_t c);
static inline bool cc_ts_powered(cc_ts_t t) {
  return t == CC_TS_FULL || t == CC_TS_HALF_POS || t == CC_TS_HALF_NEG;
}

#ifdef __cplusplus
}
#endif
#endif
