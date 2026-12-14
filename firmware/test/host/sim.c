#include "sim.h"

#include <math.h>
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

static bool h_read_pin(void *ctx, cc_pin_t p) {
  const sim_t *s = ctx_sim(ctx);
  return s->hw.pin[p] || s->hw.pin_stuck_high[p];
}

static void h_pulse(void *ctx, cc_pin_t p) {
  sim_t *s = ctx_sim(ctx);
  s->hw.pulses[p]++;
  if (s->w.pfb_loss_after_pulse == 1 + (int)p) {
    s->w.pfb_false_loss = true;
    s->w.pfb_loss_after_pulse = 0;
  }
  switch (p) {
    case CC_PIN_ARM_SET: {
      const bool reqs_low = !h_read_pin(s, CC_PIN_REQ_W1) && !h_read_pin(s, CC_PIN_REQ_Y1) &&
                            !h_read_pin(s, CC_PIN_REQ_G) && !h_read_pin(s, CC_PIN_REQ_M);
      if (reqs_low && !s->w.ac_fail && !s->hw.arm_stuck) s->hw.arm = true;
      break;
    }
    case CC_PIN_CLR_GAP:
      if (!s->w.ac_fail && !s->w.gap_stuck) s->hw.gap = false;
      break;
    case CC_PIN_CLR_WDR:
      if (!s->hw.wdt_latch_stuck) s->hw.wdt_rst = s->hw.acf_seen = false;
      break;
    case CC_PIN_WDI:
      s->hw.t_wdi = s->now;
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
  o->ac_fail = (s->w.ac_fail || s->w.acf_lag) && !s->w.detector_stuck;
  o->gap = s->hw.gap;
  o->hold_trip = s->hw.hold_trip;
  o->pf = s->w.pf_only;
  o->lockout_both = s->hw.lockout_both || s->hw.lockout_sticky;
  o->v_drv_pg = s->hw.arm;
  o->wdt_rst = s->hw.wdt_rst;
  o->acf_seen = s->hw.acf_seen;
  o->sup_ok = true;
  /* Q-FW-49: the PFB backup detector sees the world's AC (it is not fooled
   * by a stuck AC_FAIL detector); injections force it either way */
  o->pfb_ok = s->w.pfb_false_loss ? false : s->w.pfb_stuck_ok ? true : !s->w.ac_fail;
  return true;
}

/* ---- the sampler (round 6, HU12) ---- */
static const cc_sense_cfg_t SIM_SCFG = {-40.0f, 40.0f, 80.0f};

/* Round 7 #1: the board port's CH0 (V_AC) conversion sits this long after
 * the burst's slot 0, with its own timestamp */
#define SIM_CH0_DT_US 10
/* 12 bursts of one half-cycle starting at start_us (> 0: CH0 stamped);
 * returns the offset (us from start_us) of the first CH0 sample above the
 * PFB band, -1: none */
static int64_t sim_half_bursts(cc_burst_t b[12], bool pos, float vpk, bool bad, uint16_t hz, int64_t start_us) {
  memset(b, 0, 12 * sizeof(*b));
  const int64_t half_us = 1000000 / (2 * (int64_t)hz);
  int64_t fa = -1;
  /* scaled so the highest burst (83 deg) samples the peak: the measured
   * peak is vpk */
  const float smax = sinf(83.0f * 3.14159265f / 180.0f);
  for (int i = 0; i < 12; i++) {
    const float ph = 15.0f + 13.6f * (float)i;
    const float v = vpk * sinf(ph * 3.14159265f / 180.0f) / smax * (pos ? 1.0f : -1.0f);
    b[i].v_r1 = b[i].v_r2 = bad ? SIM_SCFG.fs_hi : v / 2.0f; /* bad: R at the rail */
    b[i].v_c1 = b[i].v_c2 = -v / 2.0f;
    for (int t = 0; t < CC_NTERM; t++) b[i].v_t[t] = b[i].v_c1;
    b[i].phase_deg = ph;
    /* CH0: V_AC_pk = 22 x v_ch0 + 1.475 V reads |v| (bad: no finite CH0) */
    const float vch0 = (fabsf(v) - CC_VAC_CH0_OFFSET_V) / CC_VAC_CH0_GAIN;
    const int64_t off = (int64_t)llround((double)ph / 180.0 * (double)half_us) + SIM_CH0_DT_US;
    b[i].ch0 = true;
    b[i].v_ch0 = bad ? NAN : vch0 > 0.0f ? vch0 : 0.0f;
    b[i].t_ch0_us = start_us > 0 ? start_us + off : 0;
    if (fa < 0 && !bad && cc_vac_of_ch0(b[i].v_ch0) > CC_PFB_BAND_HI_VPK) fa = off;
  }
  return fa;
}

void sim_make_half(cc_half_t *h, bool pos, float vpk, bool bad, uint16_t hz, cc_ms_t t_end) {
  cc_burst_t b[12];
  sim_half_bursts(b, pos, vpk, bad, hz, (int64_t)t_end * 1000 - 1000000 / (2 * (int64_t)hz));
  cc_half_classify(&SIM_SCFG, b, 12, vpk / 1.41421356f, hz, t_end, h);
}

void sim_set_half_phase(sim_t *s, int64_t phase_us) {
  s->half_base_us = s->now * 1000 + phase_us;
  s->half_k = 0;
}

static void sim_halves_until(sim_t *s, cc_ms_t now) {
  const uint16_t hz = s->core.cfg.mains_hz ? s->core.cfg.mains_hz : 60;
  if (s->half_hz != hz) {
    if (s->half_hz) s->half_base_us += (s->half_k * 1000000) / (2 * (int64_t)s->half_hz);
    s->half_k = 0;
    s->half_hz = hz;
  }
  for (;;) {
    /* half k ends at base + k * 1e6 / (2 hz) us (exact, no drift) */
    const int64_t t_us = s->half_base_us + (s->half_k * 1000000) / (2 * (int64_t)hz);
    const cc_ms_t t_end = (cc_ms_t)(t_us / 1000);
    if (t_end > now) break;
    s->half_k++;
    const unsigned pol = s->half_pol;
    s->half_pol ^= 1u;
    if (s->w.no_halves) continue;
    const float vpk = s->w.force_peak ? s->w.peak_vpk : s->w.ac_fail ? 0.0f : s->w.v_ac * 1.41421356f;
    const bool bad = s->w.halves_invalid;
    if (!s->hc_set[pol] || s->hc_vpk[pol] != vpk || s->hc_bad[pol] != bad || s->hc_hz[pol] != hz) {
      cc_burst_t b[12];
      s->hc_fa_us[pol] = sim_half_bursts(b, pol == 0, vpk, bad, hz, 0);
      cc_half_classify(&SIM_SCFG, b, 12, vpk / 1.41421356f, hz, t_end, &s->hc[pol]);
      s->hc_vpk[pol] = vpk;
      s->hc_bad[pol] = bad;
      s->hc_hz[pol] = hz;
      s->hc_set[pol] = true;
    }
    cc_half_t h = s->hc[pol];
    h.t_end = t_end;
    /* round 7 #1: the cached half's CH0 stamps are relative; the board
     * port stamps the first CH0 sample above the band on its own us clock
     * (as cc_half_classify: ceil to the ms) */
    h.t_first_above = CC_NEVER;
    if (s->hc_fa_us[pol] >= 0) {
      const int64_t half_us = 1000000 / (2 * (int64_t)hz);
      h.t_first_above = (cc_ms_t)((t_us - half_us + s->hc_fa_us[pol] + 999) / 1000);
    }
    cc_core_half(&s->core, &h);
    s->nhalves++;
  }
}

static int h_slot_read(void *ctx, unsigned slot, void *buf, size_t len) {
  sim_t *s = ctx_sim(ctx);
  if (slot < SIM_SLOTS && s->hw.read_io[slot]) return CC_SLOT_IO;
  if (slot >= SIM_SLOTS || s->hw.slot_len[slot] <= 0) return CC_SLOT_ABSENT;
  size_t n = (size_t)s->hw.slot_len[slot];
  if (n > len) n = len;
  memcpy(buf, s->hw.slot[slot], n);
  return (int)n;
}

static int h_slot_write(void *ctx, unsigned slot, const void *buf, size_t len) {
  sim_t *s = ctx_sim(ctx);
  if (slot >= SIM_SLOTS || len > sizeof(s->hw.slot[0])) return -1;
  s->hw.slot_tries[slot]++;
  if (s->hw.fail_writes > 0) {
    s->hw.fail_writes--;
    return -1;
  }
  if (s->hw.power_cut) return (int)len; /* power lost: the write never lands (Q-FW-20 race) */
  if (s->hw.wdo_deadline > 0 && s->now + s->hw.write_delay_ms > s->hw.wdo_deadline) {
    /* the WDO resets the board mid-write: the new copy is torn */
    memcpy(s->hw.slot[slot], buf, len);
    for (size_t i = len / 2; i < len; i++) s->hw.slot[slot][i] ^= 0xA5;
    s->hw.slot_len[slot] = (int)len;
    s->hw.power_cut = true;
    s->now = s->hw.wdo_deadline;
    return (int)len;
  }
  if (s->hw.tear_write > 0 && --s->hw.tear_write == 0) {
    /* torn: part of the new copy landed, the rest is garbage; power is cut */
    memcpy(s->hw.slot[slot], buf, len);
    for (size_t i = len / 2; i < len; i++) s->hw.slot[slot][i] ^= 0xA5;
    s->hw.slot_len[slot] = (int)len;
    s->hw.power_cut = true;
    return (int)len;
  }
  memcpy(s->hw.slot[slot], buf, len);
  s->hw.slot_len[slot] = (int)len;
  s->hw.nwrites++;
  s->now += s->hw.write_delay_ms; /* slow flash model */
  if (s->hw.drop_arm_on_write) {
    s->hw.drop_arm_on_write = false;
    s->hw.arm = false;
  }
  if (s->hw.reset_after_writes > 0 && --s->hw.reset_after_writes == 0) s->hw.power_cut = true;
  if (s->hw.write_hook) s->hw.write_hook(s, slot);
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
  s->now += s->hw.erase_delay_ms; /* slow flash model (round 11c #1) */
  if (s->hw.erase_loses_access) s->hw.read_io[slot] = true;
  if (s->hw.reset_after_erases > 0 && --s->hw.reset_after_erases == 0) s->hw.power_cut = true;
  return 0;
}

static void h_log(void *ctx, cc_log_ev_t ev, int32_t a, int32_t b) {
  sim_t *s = ctx_sim(ctx);
  if (ev == CC_LOG_PROBE_RAW && a == 401) s->hw.lift_probes_ok++;
  if (ev == CC_LOG_RELEASED && a == 100) s->hw.lifts++;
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

static bool h_rtc_read(void *ctx, uint32_t *out) {
  sim_t *s = ctx;
  if (s->hw.rtc_por) return false;
  *out = s->hw.rtc_word;
  return true;
}
static void h_rtc_write(void *ctx, uint32_t v) {
  sim_t *s = ctx;
  s->hw.rtc_word = v;
  s->hw.rtc_writes++;
}
static bool h_rtc_rs_read(void *ctx, uint32_t *out) {
  sim_t *s = ctx;
  if (s->hw.rtc_por) return false;
  *out = s->hw.rtc_rs_word;
  return true;
}
static void h_rtc_rs_write(void *ctx, uint32_t v) {
  sim_t *s = ctx;
  s->hw.rtc_rs_word = v;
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
  s->hal.rtc_word_read = s->hw.rtc_absent ? NULL : h_rtc_read;
  s->hal.rtc_word_write = s->hw.rtc_absent ? NULL : h_rtc_write;
  s->hal.rtc_rs_read = s->hw.rtc_absent ? NULL : h_rtc_rs_read;
  s->hal.rtc_rs_write = s->hw.rtc_absent ? NULL : h_rtc_rs_write;
}

void sim_init(sim_t *s, bool w1, bool y1, bool g, cc_profile_t profile) {
  memset(s, 0, sizeof(*s));
  sim_hal_init(s);
  s->now = 0;
  s->w.v_ac = 24.0f;
  s->w.v_bus = 30.0f;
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
  s->hw.rtc_por = true;
  s->hw.rtc_word = SIM_RTC_GARBAGE;
  s->hw.rtc_rs_word = SIM_RTC_GARBAGE;
  cc_core_init(&s->core, &s->hal, &s->cfg, &s->user);
  cc_core_set_hold_diag(&s->core, true, 0); /* a cold power-on at t = 0; the sim integrator starts at the HAL reset time */
  cc_core_selftest_done(&s->core, true, true);
}

void sim_reboot(sim_t *s, bool por) {
  for (int p = 0; p < CC_PIN__COUNT; p++) s->hw.pin[p] = false;
  s->hw.arm = false;
  if (por) s->hw.gap = true;
  /* Q-FW-53: RTC memory does not survive a power loss */
  s->hw.rtc_por = por;
  if (por) s->hw.rtc_word = SIM_RTC_GARBAGE;
  if (por) s->hw.rtc_rs_word = SIM_RTC_GARBAGE;
  s->hal.rtc_word_read = s->hw.rtc_absent ? NULL : h_rtc_read;
  s->hal.rtc_word_write = s->hw.rtc_absent ? NULL : h_rtc_write;
  s->hal.rtc_rs_read = s->hw.rtc_absent ? NULL : h_rtc_rs_read;
  s->hal.rtc_rs_write = s->hw.rtc_absent ? NULL : h_rtc_rs_write;
  s->hw.nkicks = 0;
  s->hw.t_wdi = s->now;
  /* time continues; the core sees boot at s->now */
  cc_core_init(&s->core, &s->hal, &s->cfg, &s->user);
  cc_core_set_reset_time(&s->core, s->now); /* the kick window runs from this reset */
  if (por) { /* power off empties the hold-timer integrator */
    s->hw.acf_accum = 0;
    s->hw.hold_trip = false;
  }
  cc_core_set_hold_diag(&s->core, por && !s->hw.wdt_rst, s->hw.hold_pre_ms);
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
  /* the board's sense task follows the core's mains_hz; the sim can lag it */
  const uint16_t hz = s->w.sense_hz ? s->w.sense_hz : (s->core.cfg.mains_hz ? s->core.cfg.mains_hz : 60);
  const cc_ms_t win = cc_t_win_ms(hz);
  f->t_start = s->now - win;
  f->t_end = s->now;
  f->complete = true;
  f->mains_hz = hz;
  f->f_sense_ref = s->w.f_sense_ref;
  f->ac_xcheck_lost = s->w.ac_fail || s->w.xcheck_false_loss;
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

static void sim_fill_in(sim_t *s, bool with_frame);

/* one 10 ms poll: the hardware models, the sampler, then cc_core_tick10 */
void sim_poll10(sim_t *s) {
  s->now += 10;
  const bool acf_vis = s->w.ac_fail && !s->w.detector_stuck;
  if (acf_vis && !s->acf_prev) s->acf_edge = s->now - 10;
  s->acf_prev = acf_vis;
  /* HOLD_TRIP integrator model: 1.30 s of accumulated AC_FAIL clears ARM
   * (round 9 #4: optionally charged by MODE, with a settable threshold) */
  const bool charge = s->w.ac_fail || (s->hw.hold_charge_mode && (s->w.pf_only || s->w.pfb_false_loss));
  if (charge) {
    s->hw.acf_accum += 10;
    if (s->w.ac_fail) {
      s->hw.gap = true;
      s->hw.acf_seen = true;
    }
    if (s->hw.acf_accum >= (s->hw.hold_trip_ms ? s->hw.hold_trip_ms : 1300)) {
      s->hw.hold_trip = true;
      s->hw.arm = false;
    }
  } else if (s->hw.acf_accum > 0 && !s->hw.hold_no_bleed) {
    s->hw.acf_accum -= 10;
    /* the HOLD_TRIP node is an integrator (§2.4): it reads 0 again once
     * the accumulated AC_FAIL time has bled away with AC present */
    if (s->hw.acf_accum == 0) s->hw.hold_trip = false;
  }
  sim_halves_until(s, s->now);
  cc_core_tick10(&s->core, s->now, s->vsup_trace ? s->vsup_trace(s->now) : s->vsup, true);
}

void sim_step(sim_t *s) {
  if (s->hw.wdo_model && s->now - s->hw.t_wdi >= SIM_TWDU_MS) {
    /* the external watchdog fires (latest tWDU): hardware reset */
    s->hw.wdo_count++;
    s->hw.wdt_rst = true;
    sim_reboot(s, false);
  }
  for (int i = 0; i < 10; i++) sim_poll10(s);
  const cc_ms_t skew = s->w.step_skew_ms;
  s->now += skew;
  sim_fill_in(s, true);
  cc_core_step(&s->core, &s->in);
  s->now -= skew; /* the fast-tick grid continues (skew < 10 ms) */
}
/* Round 9 #6: an event-dispatched control step at the current poll (the
 * board port runs one when the cell machine drops keep or admit). No new
 * sense frame: the window is the periodic step's. */
void sim_event_step(sim_t *s) {
  sim_fill_in(s, false);
  cc_core_step(&s->core, &s->in);
}

static void sim_fill_in(sim_t *s, bool with_frame) {
  memset(&s->in, 0, sizeof(s->in));
  s->in.status_ok = h_read_status(s, &s->in.st);
  s->in.acf_edge_valid = s->acf_prev;
  s->in.acf_edge_ms = s->acf_edge;
  s->in.v_ac = s->w.v_ac_nan ? NAN : s->w.ac_fail ? 0.0f : s->w.v_ac;
  s->in.v_bus = s->w.ac_fail ? 12.0f : s->w.v_bus;
  if (with_frame && !s->w.no_frames) {
    if (!s->w.freeze_frame) {
      sim_build_frame(s, &s->frame);
      s->frame.t_start -= s->w.frame_age_ms;
      s->frame.t_end -= s->w.frame_age_ms;
    }
    s->in.frame = &s->frame;
  }
  s->in.internal_err = s->w.internal_err;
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
  s->in.cell_admit = !s->w.cell_not_admit;
  s->in.cell_keep = !s->w.cell_open;
  s->in.rs_fail = s->w.rs_fail;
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
