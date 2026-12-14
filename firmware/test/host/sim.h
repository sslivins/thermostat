/*
 * Host-test harness: a mock HAL with invariant checks, an ARM/GAP/WDT latch
 * model, NVS slots with fault injection, and a "world" that turns pins,
 * shorts and outside feeds into sense frames. Deterministic: no wall clock,
 * no randomness except the seeded xorshift used by property tests.
 *
 * This is a model of the hardware described in power-architecture v7.6 §9.1,
 * not evidence about it. Host tests cannot prove relay or wiring behaviour.
 */
#ifndef SIM_H
#define SIM_H

#include "control_core.h"

#define SIM_SLOTS (CC_KEY__COUNT * 2)
#define SIM_TWDU_MS 1840 /* TPS3430 tWDU max */
#define SIM_LOG_MAX 512
#define SIM_RTC_GARBAGE 0xA5A5A5A5u /* RTC_NOINIT contents after a power-on */

typedef struct {
  /* wiring */
  bool load[CC_NCH];      /* a load on the terminal (reads off when unpowered) */
  int short_cls[CC_NCH];  /* -1: none; else cc_cls_t of a shorted output switch */
  bool ext[CC_NCH];       /* outside full feed on the terminal */
  bool master_stuck_open, master_short;
  /* power */
  bool ac_fail;           /* AC lost (detector working) */
  bool gap_stuck;         /* the GAP latch ignores CLR_GAP (finding 5 test) */
  bool detector_stuck;    /* FM15: AC lost but AC_FAIL stuck at 0 */
  float v_ac;
  float v_bus;            /* V_bus with AC present (Q-FW-48 retry gate) */
  /* Q-FW-49: PFB backup detector injections */
  bool pfb_stuck_ok;      /* PFB_OK reads 1 whatever the AC */
  bool pfb_false_loss;    /* PFB_OK reads 0 with AC present */
  bool pf_only;           /* round 9 #4: PF low only (e.g. TCO1/F1 open): status PF = 1, MODE = 1, AC_FAIL and PFB_OK as the AC */
  int pfb_loss_after_pulse; /* round 9 #1: 1 + pin; PFB_OK reads 0 from just after that pin's next pulse */
  bool xcheck_false_loss; /* the frame cross-check reports a loss with AC present */
  bool acf_lag;           /* Q-FW-51: AC_FAIL still reads 1 with AC back (AC_OK not re-qualified); also a sag's LOWPK */
  bool v_ac_nan;          /* round 6 #2: the V_AC measurement is unknown (non-finite) */
  bool force_peak;        /* Q-FW-52: the measured peak (|v_RC| and CH0 V_AC_pk) is peak_vpk (else v_ac * sqrt2, 0 on ac_fail) */
  float peak_vpk;
  /* Round 6 (HU12): the sampler. Every half-cycle is synthesised as 12
   * bursts at the measured peak and classified by cc_half_classify, then
   * delivered to cc_core_half before the 10 ms poll at or after its end. */
  bool no_halves;         /* the sampler delivers nothing */
  bool halves_invalid;    /* every half is vac_ok = 0 (no finite CH0 reading; R at the rail) */
  /* sense fault injection */
  bool force_amb[CC_NTERM];
  bool force_rho;
  cc_rho_t rho_pos, rho_neg;
  bool f_sense_ref;
  bool status_fail;
  bool no_frames;
  uint16_t sense_hz; /* nonzero: the sense task still runs at this mains_hz */
  bool freeze_frame;      /* re-deliver the last frame unchanged (stale sense task) */
  cc_ms_t frame_age_ms;   /* frames end this long before now (late sense task) */
  bool internal_err;      /* board port reports an internal error */
  /* Round 3 F2: the control step runs this long (0-9 ms) after the last
   * 10 ms fast tick (the tasks are not phase-locked on the target), so a
   * master edge made in the step is off the fast-tick grid. */
  cc_ms_t step_skew_ms;
  /* §11c (cc_holdup) levels: default READY (cell_not_admit/cell_open false) */
  bool cell_not_admit;    /* cell_admit = 0: no new call (NOT_READY or degraded) */
  bool cell_open;         /* cell_keep = 0: existing outputs open */
  bool rs_fail;           /* round 11 #2: cc_in_t.rs_fail (H-RS-ST failure latched) */
} sim_world_t;

typedef struct {
  /* latch model */
  bool arm, gap, wdt_rst, acf_seen, hold_trip, lockout_both;
  bool arm_stuck, wdt_latch_stuck;
  bool pin[CC_PIN__COUNT];
  unsigned pulses[CC_PIN__COUNT];
  cc_ms_t kick_times[64];
  unsigned nkicks;
  cc_ms_t acf_accum;
  /* Round 9 #4: the contract integrator (HOLD_TRIP charge = MODE = AC_FAIL
   * or PF or PFB_OK = 0) instead of the AC_FAIL-only default model; the trip
   * threshold (0: 1300 ms; a short one is a premature timer); no bleed with
   * MODE = 0 (accumulates across episodes). */
  bool hold_charge_mode, hold_no_bleed;
  cc_ms_t hold_trip_ms;
  cc_ms_t hold_pre_ms; /* round 10 #4: board pre-reset bound passed to cc_core_set_hold_diag (< 0 unknown) */
  /* NVS */
  uint8_t slot[SIM_SLOTS][256];
  int slot_len[SIM_SLOTS];
  int fail_writes; /* next N slot writes fail */
  int fail_erases;
  bool read_io[SIM_SLOTS]; /* slot unreadable (I/O error, not absence) */
  bool erase_loses_access; /* an erase "succeeds" but the slot then reads I/O error */
  cc_ms_t write_delay_ms; /* each slot write advances the clock (slow flash) */
  cc_ms_t erase_delay_ms; /* round 11c #1: each slot erase advances the clock (slow flash) */
  bool pin_stuck_high[CC_PIN__COUNT]; /* read-back of this pin is high whatever is commanded */
  bool drop_arm_on_write;  /* the next slot write clears ARM (ARM falls between probe and edge) */
  int reset_after_writes;  /* > 0: after N more slot writes land, power is cut (later writes/erases are lost) */
  int tear_write;          /* > 0: the Nth next slot write lands torn (garbage) and power is cut there */
  int reset_after_erases;  /* > 0: after N more erases land, power is cut */
  bool power_cut;
  /* Round 3 F4: > 0: the board resets (WDO) at this time; a write that
   * would complete after it lands torn and power is cut at the deadline. */
  cc_ms_t wdo_deadline;
  /* Round 3: LOCKOUT_BOTH reads 1 whatever the pins (sticky injection) */
  bool lockout_sticky;
  unsigned nwrites; /* slot writes that landed */
  unsigned slot_tries[SIM_SLOTS]; /* round 11b #2: slot writes started (landed, failed or torn) */
  /* Q-FW-53: the RTC latch-pending word (RTC_NOINIT memory). rtc_por: this
   * boot followed a power-on (sim_init, sim_reboot(s, true)): the port
   * reports it not retained, and the contents are garbage (SIM_RTC_GARBAGE)
   * until written. A later non-power-on reset reads the contents. */
  bool rtc_por;
  uint32_t rtc_word;
  unsigned rtc_writes;
  uint32_t rtc_rs_word; /* round 9 #5: the H-RS-ST pending word (same retention) */
  bool rtc_absent; /* the board port provides no RTC word (HAL entries NULL) */
  /* Round 3 F8: called after a slot write lands (test hook; may change the world) */
  void (*write_hook)(void *s, unsigned slot);
  /* TPS3430 model (opt-in): no WDI edge for SIM_TWDU_MS since the last kick
   * or reset -> WDO: ARM cleared, WDT_RST latched, drive rail down, reboot */
  bool wdo_model;
  cc_ms_t t_wdi;
  unsigned wdo_count;
  /* invariants */
  unsigned viol_both_high;
  unsigned viol_m_without_resv;
  unsigned m_rises;
  unsigned lift_probes_ok; /* eligible proof_hold lift probes (log PROBE_RAW 401) */
  unsigned lifts;          /* proof_hold automatic lifts (log RELEASED 100) */
  /* pin write trace */
  struct {
    cc_ms_t t;
    cc_pin_t pin;
    bool level;
  } trace[SIM_LOG_MAX];
  unsigned ntrace;
  /* log */
  struct {
    cc_log_ev_t ev;
    int32_t a, b;
    cc_ms_t t;
  } log[SIM_LOG_MAX];
  unsigned nlog;
} sim_hw_t;

typedef struct {
  cc_ms_t now;
  sim_hw_t hw;
  sim_world_t w;
  cc_hal_t hal;
  cc_core_t core;
  cc_cfg_t cfg;
  cc_user_t user;
  cc_in_t in;
  cc_sense_frame_t frame;
  float t_ctrl;
  bool t_ctrl_valid;
  float t_frost;
  bool t_frost_valid;
  float vsup;
  float (*vsup_trace)(cc_ms_t t); /* if set, V_SUP mean at t (NaN = invalid sample) */
  bool acf_prev;
  cc_ms_t acf_edge;               /* sim time of the AC_FAIL edge (start of the 10 ms interval) */
  /* sampler: end of the next half-cycle in us, and a per-polarity cache of
   * the last classified half (keyed on peak, validity and mains_hz) */
  int64_t half_base_us;           /* the grid: half k ends at base + k * period */
  int64_t half_k;
  uint16_t half_hz;               /* the grid's mains_hz (rebased on change) */
  cc_half_t hc[2];
  float hc_vpk[2];
  bool hc_bad[2];
  uint16_t hc_hz[2];
  bool hc_set[2];
  int64_t hc_fa_us[2];           /* first CH0 sample above the band, us from the half start (-1: none) */
  unsigned half_pol;
  unsigned nhalves;               /* halves delivered */
} sim_t;

/* Round 6: the sampler's half-cycle grid has this phase (us, 0..period) from
 * the next half at or after now (off-grid AC returns, HU12 round 8). */
void sim_set_half_phase(sim_t *s, int64_t phase_us);
/* one synthesised and classified half-cycle at peak vpk (also used by tests) */
void sim_make_half(cc_half_t *h, bool pos, float vpk, bool bad, uint16_t hz, cc_ms_t t_end);

void sim_hal_init(sim_t *s);
/* Fresh device with the given wiring (configured = load). Every load present. */
void sim_init(sim_t *s, bool w1, bool y1, bool g, cc_profile_t profile);
/* Power-on (or any reset) with NVS kept: re-inits the core at s->now. */
void sim_reboot(sim_t *s, bool por);
void sim_build_frame(sim_t *s, cc_sense_frame_t *f);
/* Advance 100 ms: ten 10 ms ticks (V_SUP, kicks), one classification. */
void sim_step(sim_t *s);
void sim_event_step(sim_t *s);
void sim_poll10(sim_t *s); /* one 10 ms poll (no control step) */ /* round 9 #6: off-grid event step, no frame */
void sim_run_ms(sim_t *s, cc_ms_t ms);
/* Run until pred or timeout; returns true if pred held. */
bool sim_run_until(sim_t *s, cc_ms_t timeout, bool (*pred)(const sim_t *));
/* Boot to `closed` (boot hold, admission, probe, proof). */
void sim_boot_to_closed(sim_t *s);
void sim_set_temp(sim_t *s, float c);
void sim_set_mode(sim_t *s, cc_mode_t m, cc_fan_t fan);
bool sim_log_has(const sim_t *s, cc_log_ev_t ev, int32_t a);
bool sim_resv_present(sim_t *s);

/* deterministic PRNG */
uint32_t sim_rand(uint32_t *st);

#endif
