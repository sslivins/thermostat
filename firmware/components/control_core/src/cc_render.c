#include "cc/cc_render.h"

bool cc_powered(const cc_core_t *c, cc_ch_t ch) {
  const cc_out_t o = c->ch[ch].out;
  return o == CC_OUT_FULL || o == CC_OUT_HALF_POS || o == CC_OUT_HALF_NEG;
}

bool cc_not_energised(const cc_core_t *c, cc_ch_t ch) {
  const cc_out_t o = c->ch[ch].out;
  return (o == CC_OUT_OFF || o == CC_OUT_OPEN) && c->qualified;
}

bool cc_off_verified(const cc_core_t *c, cc_ch_t ch) { return c->ch[ch].out == CC_OUT_OFF && c->qualified; }

bool cc_on_confirmed(const cc_core_t *c, cc_ch_t ch) {
  return c->ch[ch].drv && c->ch[ch].out == CC_OUT_FULL && c->ch[ch].src == CC_SRC_THERMOSTAT;
}

bool cc_energised_or_unknown(const cc_core_t *c, cc_ch_t ch) { return !cc_not_energised(c, ch); }

bool cc_safe(const cc_core_t *c, cc_ch_t ch) {
  if (!c->qualified) return false;
  if (c->ch[ch].out == CC_OUT_OFF) return c->ch[ch].raw_valid;
  if (c->ch[ch].out == CC_OUT_OPEN) return c->cfg.not_wired[ch] && c->ch[ch].raw_valid;
  return false;
}

bool cc_open_ok(const cc_core_t *c, cc_ch_t ch) {
  return c->cfg.configured[ch] && c->qualified && c->ch[ch].out == CC_OUT_OPEN && c->ch[ch].raw_valid;
}

bool cc_close_ok(const cc_core_t *c, cc_ch_t ch) { return cc_safe(c, ch) || cc_open_ok(c, ch); }

cc_word_t cc_render_channel(const cc_core_t *c, cc_ch_t ch) {
  const cc_chan_t *h = &c->ch[ch];
  if (!c->cfg.configured[ch]) return CC_WORD_NONE;
  if (h->out == CC_OUT_BENCH) return CC_WORD_BENCH;
  if (c->power == CC_POWER_LOST || c->power == CC_POWER_SHUTDOWN || h->out == CC_OUT_NO_AC)
    return CC_WORD_POWER_INTERRUPTED;
  if (h->out == CC_OUT_UNKNOWN || h->out == CC_OUT_AMBIGUOUS || !c->qualified) return CC_WORD_INTENT;
  if (h->src == CC_SRC_EXTERNAL) return CC_WORD_OUTSIDE;
  if (cc_on_confirmed(c, ch)) return CC_WORD_CALLING;
  if (h->out == CC_OUT_OPEN) return CC_WORD_CALLS_STOPPED;
  if (cc_off_verified(c, ch)) return h->call == CC_CALL_FAULTED ? CC_WORD_FAULT : CC_WORD_OFF;
  if (h->src == CC_SRC_STUCK_ON || h->src == CC_SRC_UNRESOLVED || h->src == CC_SRC_UNREQUESTED ||
      h->src == CC_SRC_NOT_RESPONDING)
    return CC_WORD_FAULT;
  return CC_WORD_INTENT;
}

bool cc_render_all_off(const cc_core_t *c) {
  bool any = false;
  for (int i = 0; i < CC_NCH; i++) {
    if (!c->cfg.configured[i]) continue;
    any = true;
    if (!cc_off_verified(c, (cc_ch_t)i)) return false;
  }
  return any;
}
