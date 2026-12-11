/*
 * Property / soak tests: seeded random sequences of user actions, AC loss,
 * dips, sense ambiguity, shorts and outside feeds over many simulated hours.
 * Deterministic (xorshift seeds); a failure prints the seed and time.
 *
 * Properties:
 *  P1  REQ_W1 and REQ_Y1 are never both high (§3.4 rule 1).
 *  P2  REQ_M rises only with a verified proof_resv in NVS (§2.3.2 step 5).
 *  P3  Every REQ_Y1 rise is >= Y_MIN_OFF after the latest of: the previous
 *      Y1 fall, the latest AC return, and boot (§3.7: latest plausible
 *      dropout, never the loss).
 *  P4  At most one non-passing proof per epoch (§2.3.2 proof bound):
 *      REQ_M rises in one epoch after a failed proof only via proof_hold
 *      lift or an installer clear.
 *  P5  Nothing drives while AC_FAIL is reported except ride-through
 *      W1/G holding a level they had (never a new rise on any REQ).
 */
#include <stdio.h>
#include <string.h>

#include "sim.h"
#include "unity.h"

static sim_t S;

void setUp(void) {}
void tearDown(void) {}

typedef struct {
  cc_ms_t boot, last_y_fall, last_ac_return;
  bool y_prev, ac_prev;
  bool prev_pin[CC_PIN__COUNT];
  unsigned y_rises;
  unsigned fails;
  char msg[160];
} watch_t;

static void watch_reset(watch_t *w, const sim_t *s) {
  w->boot = s->now;
  w->y_prev = s->hw.pin[CC_PIN_REQ_Y1];
  w->ac_prev = s->w.ac_fail;
  memcpy(w->prev_pin, s->hw.pin, sizeof(w->prev_pin));
}

static cc_ms_t max3(cc_ms_t a, cc_ms_t b, cc_ms_t c) {
  cc_ms_t m = a > b ? a : b;
  return m > c ? m : c;
}

static void watch_step(watch_t *w, const sim_t *s, uint32_t seed) {
  if (w->ac_prev && !s->w.ac_fail) w->last_ac_return = s->now;
  const bool y = s->hw.pin[CC_PIN_REQ_Y1];
  if (w->y_prev && !y) w->last_y_fall = s->now;
  if (!w->y_prev && y) {
    w->y_rises++;
    const cc_ms_t ref = max3(w->boot, w->last_y_fall, w->last_ac_return);
    if (s->now - ref < CC_Y_MIN_OFF_MS && w->fails++ == 0)
      snprintf(w->msg, sizeof w->msg, "P3 seed %u t=%lld: Y1 rose %lld ms after ref %lld", (unsigned)seed,
               (long long)s->now, (long long)(s->now - ref), (long long)ref);
  }
  /* P5: no new rise of a request while AC is reported failed */
  if (s->w.ac_fail && !s->w.detector_stuck) {
    for (int p = CC_PIN_REQ_W1; p <= CC_PIN_REQ_M; p++)
      if (s->hw.pin[p] && !w->prev_pin[p] && w->fails++ == 0)
        snprintf(w->msg, sizeof w->msg, "P5 seed %u t=%lld: pin %d rose during AC_FAIL", (unsigned)seed,
                 (long long)s->now, p);
  }
  w->y_prev = y;
  w->ac_prev = s->w.ac_fail;
  memcpy(w->prev_pin, s->hw.pin, sizeof(w->prev_pin));
}

static void random_action(sim_t *s, uint32_t *rs, watch_t *w) {
  const uint32_t r = sim_rand(rs) % 1000;
  if (r < 30) {
    static const cc_mode_t modes[] = {CC_MODE_OFF, CC_MODE_HEAT, CC_MODE_COOL, CC_MODE_FAN};
    sim_set_mode(s, modes[sim_rand(rs) % 4], (sim_rand(rs) & 1) ? CC_FAN_ON : CC_FAN_AUTO);
  } else if (r < 90) {
    sim_set_temp(s, 3.0f + (float)(sim_rand(rs) % 300) / 10.0f);
  } else if (r < 100) {
    s->w.ac_fail = true; /* dip or loss; cleared below */
  } else if (r < 110) {
    s->w.force_amb[sim_rand(rs) % CC_NTERM] = true;
  } else if (r < 113) {
    s->w.ext[sim_rand(rs) % CC_NCH] = true;
  } else if (r < 115) {
    s->w.short_cls[sim_rand(rs) % CC_NCH] = (int)(sim_rand(rs) % 3);
  } else if (r < 117) {
    sim_reboot(s, (sim_rand(rs) & 1) != 0);
    watch_reset(w, s);
  } else if (r < 118) {
    cc_core_installer_clear(&s->core);
  } else if (r < 300) {
    /* heal transient faults */
    s->w.ac_fail = false;
    memset(s->w.force_amb, 0, sizeof(s->w.force_amb));
    memset(s->w.ext, 0, sizeof(s->w.ext));
  } else if (r < 303) {
    for (int i = 0; i < CC_NCH; i++) s->w.short_cls[i] = -1;
  }
}

static void soak(uint32_t seed, cc_ms_t duration, bool w1, bool y1, bool g, cc_profile_t prof) {
  sim_init(&S, w1, y1, g, prof);
  watch_t w;
  memset(&w, 0, sizeof(w));
  w.last_y_fall = w.last_ac_return = CC_NEVER;
  watch_reset(&w, &S);
  uint32_t rs = seed ? seed : 1;
  const cc_ms_t end = S.now + duration;
  while (S.now < end) {
    /* one random action per ~5 s on average */
    if ((sim_rand(&rs) % 50) == 0) random_action(&S, &rs, &w);
    /* an AC loss longer than a dip is held for a while, then returns */
    sim_step(&S);
    if (S.core.power == CC_POWER_SHUTDOWN && S.core.lg.step == CC_LG_STEP_DONE && (sim_rand(&rs) % 20) == 0) {
      /* the device would power off; model a cold boot on AC return */
      S.w.ac_fail = false;
      for (int i = 0; i < 50; i++) sim_step(&S); /* AC back while still up (step 5) */
      sim_reboot(&S, true);
      watch_reset(&w, &S);
    }
    watch_step(&w, &S, seed);
  }
  char m[200];
  snprintf(m, sizeof m, "seed %u: both_high=%u m_without_resv=%u; %s", (unsigned)seed, S.hw.viol_both_high,
           S.hw.viol_m_without_resv, w.fails ? w.msg : "");
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_both_high, m);
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, S.hw.viol_m_without_resv, m);
  TEST_ASSERT_EQUAL_UINT_MESSAGE(0, w.fails, m);
}

#define HOURS(h) ((cc_ms_t)(h) * 3600 * 1000)

static void test_soak_direct_full(void) {
  for (uint32_t seed = 1; seed <= 12; seed++) soak(seed * 2654435761u, HOURS(6), true, true, true, CC_PROFILE_DIRECT);
}
static void test_soak_direct_heat_only(void) {
  for (uint32_t seed = 101; seed <= 106; seed++) soak(seed * 2246822519u, HOURS(4), true, false, true, CC_PROFILE_DIRECT);
}
static void test_soak_demand(void) {
  for (uint32_t seed = 201; seed <= 206; seed++) soak(seed * 3266489917u, HOURS(4), true, true, false, CC_PROFILE_DEMAND);
}

/* P4 (finding 7, lead ruling): a proof epoch starts at admission and ends
 * only at a proof_hold lift. Oracle: failed proof pulses per lift-delimited
 * epoch <= 1, and no lift without two eligible probes since the previous
 * lift. With Rh_sw ambiguous through every proof: one failed proof, then
 * proof_hold; one automatic lift per 24 h of op_time; its proof fails too
 * -> installer only. AC dips never delimit an epoch. */
static void test_one_failed_proof_per_epoch(void) {
  sim_init(&S, true, true, true, CC_PROFILE_DIRECT);
  unsigned rises_at_lift = 0, probes_at_lift = 0, lifts = 0;
  unsigned max_in_epoch = 0;
  for (cc_ms_t t = 0; t < HOURS(3); t += 100) {
    S.w.force_amb[CC_T_RHSW] = (S.core.master == CC_M_PROVING);
    /* a 400 ms dip every 40 min */
    const cc_ms_t ph = S.now % (40 * 60 * 1000);
    S.w.ac_fail = ph >= 30 * 60 * 1000 && ph < 30 * 60 * 1000 + 400;
    sim_step(&S);
    if (S.hw.lifts != lifts) {
      lifts = S.hw.lifts;
      TEST_ASSERT_TRUE_MESSAGE(S.hw.lift_probes_ok - probes_at_lift >= 2, "lift without two eligible probes");
      rises_at_lift = S.hw.m_rises;
      probes_at_lift = S.hw.lift_probes_ok;
    }
    const unsigned n = S.hw.m_rises - rises_at_lift;
    if (n > max_in_epoch) max_in_epoch = n;
  }
  TEST_ASSERT_TRUE(S.core.epoch >= 4);
  TEST_ASSERT_EQUAL_UINT_MESSAGE(1, S.hw.lifts, "one automatic lift in 3 h");
  TEST_ASSERT_EQUAL_UINT_MESSAGE(2, S.hw.m_rises, "one failed proof + one lifted retry in 3 h");
  TEST_ASSERT_TRUE_MESSAGE(max_in_epoch <= 1, "more than one failed proof in a lift-delimited epoch");
  TEST_ASSERT_EQUAL_UINT8(1, S.core.gate.proof_hold);
  TEST_ASSERT_EQUAL_UINT8(1, S.core.gate.ph_installer_only);
  TEST_ASSERT_EQUAL_UINT(0, S.hw.viol_m_without_resv);
}

int main(void) {
  UNITY_BEGIN();
  RUN_TEST(test_soak_direct_full);
  RUN_TEST(test_soak_direct_heat_only);
  RUN_TEST(test_soak_demand);
  RUN_TEST(test_one_failed_proof_per_epoch);
  return UNITY_END();
}
