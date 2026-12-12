/* R_S protection self-test schedule and outcome, contract §12a H-RS-ST (see cc_rsst.h). */
#include "cc/cc_rsst.h"

#include <string.h>

void cc_rsst_init(cc_rsst_t *s) {
  memset(s, 0, sizeof(*s));
  s->last_pass = CC_NEVER;
  s->retry_at = CC_NEVER;
}

bool cc_rsst_due(const cc_rsst_t *s, cc_ms_t now) {
  if (s->failed || s->running) return false;
  if (s->retry_at != CC_NEVER) return now >= s->retry_at;
  if (!s->passed) return true; /* power-on test */
  return now - s->last_pass >= CC_RSST_SCHED_MS;
}

void cc_rsst_start(cc_rsst_t *s) { s->running = true; }

void cc_rsst_result(cc_rsst_t *s, cc_ms_t now, cc_rsst_result_t r) {
  s->running = false;
  switch (r) {
    case CC_RSST_PASS:
      s->passed = true;
      s->last_pass = now;
      s->retry_at = CC_NEVER;
      break;
    case CC_RSST_FAIL:
      s->failed = true;
      s->retry_at = CC_NEVER;
      break;
    case CC_RSST_ABORTED:
    default:
      s->retry_at = now + CC_RSST_RETRY_MS;
      break;
  }
}

bool cc_rsst_ok(const cc_rsst_t *s, cc_ms_t now) {
  if (s->failed || !s->passed) return false;
  return now - s->last_pass <= CC_RSST_PERIOD_MS;
}

void cc_rsst_installer_clear(cc_rsst_t *s) { cc_rsst_init(s); }
