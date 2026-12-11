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
#define SIM_LOG_MAX 512

typedef struct {
  /* wiring */
  bool load[CC_NCH];      /* a load on the terminal (reads off when unpowered) */
  int short_cls[CC_NCH];  /* -1: none; else cc_cls_t of a shorted output switch */
  bool ext[CC_NCH];       /* outside full feed on the terminal */
  bool master_stuck_open, master_short;
  /* power */
  bool ac_fail;           /* AC lost (detector working) */
  bool detector_stuck;    /* FM15: AC lost but AC_FAIL stuck at 0 */
  float v_ac;
  /* sense fault injection */
  bool force_amb[CC_NTERM];
  bool force_rho;
  cc_rho_t rho_pos, rho_neg;
  bool f_sense_ref;
  bool status_fail;
  bool no_frames;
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
  /* NVS */
  uint8_t slot[SIM_SLOTS][256];
  int slot_len[SIM_SLOTS];
  int fail_writes; /* next N slot writes fail */
  int fail_erases;
  cc_ms_t write_delay_ms; /* each slot write advances the clock (slow flash) */
  int reset_after_writes;  /* > 0: after N more slot writes land, power is cut (later writes/erases are lost) */
  bool power_cut;
  /* invariants */
  unsigned viol_both_high;
  unsigned viol_m_without_resv;
  unsigned m_rises;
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
} sim_t;

void sim_hal_init(sim_t *s);
/* Fresh device with the given wiring (configured = load). Every load present. */
void sim_init(sim_t *s, bool w1, bool y1, bool g, cc_profile_t profile);
/* Power-on (or any reset) with NVS kept: re-inits the core at s->now. */
void sim_reboot(sim_t *s, bool por);
void sim_build_frame(sim_t *s, cc_sense_frame_t *f);
/* Advance 100 ms: ten 10 ms ticks (V_SUP, kicks), one classification. */
void sim_step(sim_t *s);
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
