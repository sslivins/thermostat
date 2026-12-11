#include "sim.h"

#include <string.h>

static sim_t *ctx_sim(void *ctx) { return (sim_t *)ctx; }

static cc_ms_t h_now(void *ctx) { return ctx_sim(ctx)->now; }

static void trace(sim_t *s, cc_pin_t p, bool level) {
  if (s->hw.pin[p] == level) return; /* record edges only */
  if (s->hw.ntrace < SIM_LOG_MAX) {
    s->hw.trace[s->hw.ntrace].t = s->now;
    s->hw.trace[s->hw.ntrace].pin = p;
    s->hw.trace[s->hw.ntrace].level = level;
    s->hw.ntrace++;
  }
}

bool sim_resv_present(sim_t *s) {
  cc_resv_rec_t r;
  return cc_rec_read(&s->hal, CC_KEY_PROOF_RESV, CC_RESV_SCHEMA, &r, sizeof(r), NULL) == CC_PR_OK;
}

static void h_set_pin(void *ctx, cc_pin_t p, bool level) {
  sim_t *s = ctx_sim(ctx);
  const bool was = s->hw.pin[p];
  trace(s, p, level);
  s->hw.pin[p] = level;
  /* Invariant 1 (§3.4 rule 1): REQ_W1 and REQ_Y1 never both high. */
  if (s->hw.pin[CC_PIN_REQ_W1] && s->hw.pin[CC_PIN_REQ_Y1]) s->hw.viol_both_high++;
  /* Invariant 2 (§2.3.2 step 5): REQ_M rises only with a verified proof_resv in NVS. */
  if (p == CC_PIN_REQ_M && level && !was) {
    s->hw.m_rises++;
    if (!sim_resv_present(s)) s->hw.viol_m_without_resv++;
  }
  /* Hardware lockout: both drives asserted -> both held off (model only). */
  s->hw.lockout_both = s->hw.pin[CC_PIN_REQ_W1] && s->hw.pin[CC_PIN_REQ_Y1];
}

static bool h_read_pin(void *ctx, cc_pin_t p) { return ctx_sim(ctx)->hw.pin[p]; }

static void h_pulse(void *ctx, cc_pin_t p) {
  sim_t *s = ctx_sim(ctx);
  s->hw.pulses[p]++;
  switch (p) {
    case CC_PIN_ARM_SET: {
      const bool reqs_low = !s->hw.pin[CC_PIN_REQ_W1] && !s->hw.pin[CC_PIN_REQ_Y1] && !s->hw.pin[CC_PIN_REQ_G] &&
                            !s->hw.pin[CC_PIN_REQ_M];
      if (reqs_low && !s->w.ac_fail && !s->hw.arm_stuck) s->hw.arm = true;
      break;
    }
    case CC_PIN_CLR_GAP:
      if (!s->w.ac_fail) s->hw.gap = false;
      break;
    case CC_PIN_CLR_WDR:
      if (!s->hw.wdt_latch_stuck) s->hw.wdt_rst = s->hw.acf_seen = false;
      break;
    case CC_PIN_WDI:
      if (s->hw.nkicks < 64) s->hw.kick_times[s->hw.nkicks] = s->now;
      s->hw.nkicks++;
      break;
    default:
      break;
  }
}

static bool h_read_status(void *ctx, cc_status_t *o) {
  sim_t *s = ctx_sim(ctx);
  if (s->w.status_fail) return false;
  memset(o, 0, sizeof(*o));
  o->arm = s->hw.arm;
  o->ac_fail = s->w.ac_fail && !s->w.detector_stuck;
  o->gap = s->hw.gap;
  o->hold_trip = s->hw.hold_trip;
  o->pf = false;
  o->lockout_both = s->hw.lockout_both;
  o->v_drv_pg = s->hw.arm;
  o->wdt_rst = s->hw.wdt_rst;
  o->acf_seen = s->hw.acf_seen;
  o->sup_ok = true;
  return true;
}

static int h_slot_read(void *ctx, unsigned slot, void *buf, size_t len) {
  sim_t *s = ctx_sim(ctx);
  if (slot >= SIM_SLOTS || s->hw.slot_len[slot] <= 0) return -1;
  size_t n = (size_t)s->hw.slot_len[slot];
  if (n > len) n = len;
  memcpy(buf, s->hw.slot[slot], n);
  return (int)n;
}

static int h_slot_write(void *ctx, unsigned slot, const void *buf, size_t len) {
  sim_t *s = ctx_sim(ctx);
  if (slot >= SIM_SLOTS || len > sizeof(s->hw.slot[0])) return -1;
  if (s->hw.fail_writes > 0) {
    s->hw.fail_writes--;
    return -1;
  }
  if (s->hw.power_cut) return (int)len; /* power lost: the write never lands (Q-FW-20 race) */
  memcpy(s->hw.slot[slot], buf, len);
  s->hw.slot_len[slot] = (int)len;
  s->now += s->hw.write_delay_ms; /* slow flash model */
  if (s->hw.reset_after_writes > 0 && --s->hw.reset_after_writes == 0) s->hw.power_cut = true;
  return (int)len;
}

static int h_slot_erase(void *ctx, unsigned slot) {
  sim_t *s = ctx_sim(ctx);
  if (slot >= SIM_SLOTS) return -1;
  if (s->hw.fail_erases > 0) {
    s->hw.fail_erases--;
    return -1;
  }
  if (s->hw.power_cut) return 0;
  s->hw.slot_len[slot] = 0;
  return 0;
}

static void h_log(void *ctx, cc_log_ev_t ev, int32_t a, int32_t b) {
  sim_t *s = ctx_sim(ctx);
  if (s->hw.nlog < SIM_LOG_MAX) {
    s->hw.log[s->hw.nlog].ev = ev;
    s->hw.log[s->hw.nlog].a = a;
    s->hw.log[s->hw.nlog].b = b;
    s->hw.log[s->hw.nlog].t = s->now;
    s->hw.nlog++;
  }
}

bool sim_log_has(const sim_t *s, cc_log_ev_t ev, int32_t a) {
  for (unsigned i = 0; i < s->hw.nlog; i++)
    if (s->hw.log[i].ev == ev && s->hw.log[i].a == a) return true;
  return false;
}

void sim_hal_init(sim_t *s) {
  s->hal.ctx = s;
  s->hal.now_ms = h_now;
  s->hal.set_pin = h_set_pin;
  s->hal.read_pin = h_read_pin;
  s->hal.pulse = h_pulse;
  s->hal.read_status = h_read_status;
  s->hal.slot_read = h_slot_read;
  s->hal.slot_write = h_slot_write;
  s->hal.slot_erase = h_slot_erase;
  s->hal.log = h_log;
}

void sim_init(sim_t *s, bool w1, bool y1, bool g, cc_profile_t profile) {
  memset(s, 0, sizeof(*s));
  sim_hal_init(s);
  s->now = 0;
  s->w.v_ac = 24.0f;
  for (int i = 0; i < CC_NCH; i++) s->w.short_cls[i] = -1;
  s->w.load[CC_W1] = w1;
  s->w.load[CC_Y1] = y1;
  s->w.load[CC_G] = g;
  s->cfg.profile = profile;
  s->cfg.configured[CC_W1] = w1;
  s->cfg.configured[CC_Y1] = y1;
  s->cfg.configured[CC_G] = g;
  s->cfg.mains_hz = 60;
  s->cfg.frost_enabled = true;
  s->cfg.frost_sp = CC_FROST_SP_DEFAULT_C10;
  s->cfg.a13_limit = CC_A13_DEFAULT_C10;
  s->user.mode = CC_MODE_OFF;
  s->user.fan = CC_FAN_AUTO;
  s->user.sp_heat = 200;
  s->user.sp_cool = 240;
  s->user.control = CC_CONTROL_NORMAL;
  s->t_ctrl = 21.0f;
  s->t_ctrl_valid = true;
  s->t_frost = 21.0f;
  s->t_frost_valid = true;
  s->vsup = 2.45f;
  s->hw.gap = true; /* power-on */
  cc_core_init(&s->core, &s->hal, &s->cfg, &s->user);
  cc_core_selftest_done(&s->core, true, true);
}

void sim_reboot(sim_t *s, bool por) {
  for (int p = 0; p < CC_PIN__COUNT; p++) s->hw.pin[p] = false;
  s->hw.arm = false;
  if (por) s->hw.gap = true;
  s->hw.nkicks = 0;
  /* time continues; the core sees boot at s->now */
  cc_core_init(&s->core, &s->hal, &s->cfg, &s->user);
  cc_core_selftest_done(&s->core, true, true);
}

void sim_set_temp(sim_t *s, float c) {
  s->t_ctrl = c;
  s->t_frost = c;
}

void sim_set_mode(sim_t *s, cc_mode_t m, cc_fan_t fan) {
  s->user.mode = m;
  s->user.fan = fan;
  cc_core_set_user(&s->core, &s->user);
}

static cc_ts_t term_ts(const sim_t *s, int ch, bool m_eff) {
  if (s->w.force_amb[ch]) return CC_TS_AMBIGUOUS;
  if (s->w.ext[ch]) return CC_TS_FULL;
  const bool req = s->hw.pin[CC_PIN_REQ_W1 + ch];
  if (m_eff && req) return CC_TS_FULL;
  if (m_eff && s->w.short_cls[ch] >= 0) {
    switch (s->w.short_cls[ch]) {
      case CC_CLS_HALF_POS: return CC_TS_HALF_POS;
      case CC_CLS_HALF_NEG: return CC_TS_HALF_NEG;
      default: return CC_TS_FULL;
    }
  }
  return s->w.load[ch] ? CC_TS_OFF : CC_TS_OPEN;
}

void sim_build_frame(sim_t *s, cc_sense_frame_t *f) {
  memset(f, 0, sizeof(*f));
  const cc_ms_t win = cc_t_win_ms(60);
  f->t_start = s->now - win;
  f->t_end = s->now;
  f->complete = true;
  f->mains_hz = 60;
  f->f_sense_ref = s->w.f_sense_ref;
  f->ac_xcheck_lost = s->w.ac_fail;
  const bool m_eff =
      !s->w.ac_fail && ((s->hw.pin[CC_PIN_REQ_M] && s->hw.arm && !s->w.master_stuck_open) || s->w.master_short);
  for (int ch = 0; ch < CC_NCH; ch++) cc_frame_set_ts(f, (cc_term_t)ch, term_ts(s, ch, m_eff));
  cc_rho_t rp = CC_RHO_P, rn = CC_RHO_P;
  if (m_eff) {
    rp = rn = CC_RHO_W;
  } else {
    for (int ch = 0; ch < CC_NCH; ch++) {
      if (s->w.short_cls[ch] < 0) continue;
      if (s->w.ext[ch]) {
        rp = rn = CC_RHO_W; /* outside feed back-fed through the short */
        break;
      }
      if (!s->w.load[ch]) continue;
      if (s->w.short_cls[ch] == CC_CLS_FULL || s->w.short_cls[ch] == CC_CLS_HALF_POS) rp = CC_RHO_O;
      if (s->w.short_cls[ch] == CC_CLS_FULL || s->w.short_cls[ch] == CC_CLS_HALF_NEG) rn = CC_RHO_O;
    }
  }
  if (s->w.force_rho) {
    rp = s->w.rho_pos;
    rn = s->w.rho_neg;
  }
  cc_frame_set_rho(f, rp, rn);
  if (s->w.force_amb[CC_T_RHSW]) cc_frame_set_ts(f, CC_T_RHSW, CC_TS_AMBIGUOUS);
}

void sim_step(sim_t *s) {
  for (int i = 0; i < 10; i++) {
    s->now += 10;
    /* HOLD_TRIP integrator model: 1.30 s of accumulated AC_FAIL clears ARM */
    if (s->w.ac_fail) {
      s->hw.acf_accum += 10;
      s->hw.gap = true;
      s->hw.acf_seen = true;
      if (s->hw.acf_accum >= 1300) {
        s->hw.hold_trip = true;
        s->hw.arm = false;
      }
    } else if (s->hw.acf_accum > 0) {
      s->hw.acf_accum -= 10;
    }
    cc_core_tick10(&s->core, s->now, s->vsup, true);
  }
  memset(&s->in, 0, sizeof(s->in));
  s->in.status_ok = h_read_status(s, &s->in.st);
  s->in.v_ac = s->w.ac_fail ? 0.0f : s->w.v_ac;
  s->in.v_bus = s->w.ac_fail ? 12.0f : 30.0f;
  if (!s->w.no_frames) {
    sim_build_frame(s, &s->frame);
    s->in.frame = &s->frame;
  }
  s->in.t_ctrl_valid = s->t_ctrl_valid;
  s->in.t_ctrl = (cc_c10_t)(s->t_ctrl * 10.0f + (s->t_ctrl >= 0 ? 0.5f : -0.5f));
  s->in.t_frost_valid = s->t_frost_valid;
  s->in.t_frost = (cc_c10_t)(s->t_frost * 10.0f + (s->t_frost >= 0 ? 0.5f : -0.5f));
  s->in.dp_inputs_ok = true;
  s->in.dp_t = 22.0f;
  s->in.dp_rh = 40.0f;
  s->in.dp_surf = 20.0f;
  s->in.c_est = 15.0f;
  s->in.cell_ntc_c = 25.0f;
  s->in.holdup_ready = true;
  cc_core_step(&s->core, &s->in);
}

void sim_run_ms(sim_t *s, cc_ms_t ms) {
  const cc_ms_t end = s->now + ms;
  while (s->now < end) sim_step(s);
}

bool sim_run_until(sim_t *s, cc_ms_t timeout, bool (*pred)(const sim_t *)) {
  const cc_ms_t end = s->now + timeout;
  while (s->now < end) {
    sim_step(s);
    if (pred(s)) return true;
  }
  return false;
}

static bool is_closed(const sim_t *s) { return s->core.master == CC_M_CLOSED; }

void sim_boot_to_closed(sim_t *s) { (void)sim_run_until(s, 20 * 60 * 1000, is_closed); }

uint32_t sim_rand(uint32_t *st) {
  uint32_t x = *st;
  x ^= x << 13;
  x ^= x >> 17;
  x ^= x << 5;
  *st = x;
  return x;
}
