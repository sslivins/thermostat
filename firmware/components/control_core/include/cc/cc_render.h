/*
 * Derived predicates and rendering (§2.3 "Derived predicates", §2.3.2
 * "Rendering predicates"). One schema for screen, HA and ntfy; UX owns
 * the words, firmware owns when each class of word may be shown.
 */
#ifndef CC_RENDER_H
#define CC_RENDER_H

#include "cc/cc_core.h"

#ifdef __cplusplus
extern "C" {
#endif

bool cc_powered(const cc_core_t *c, cc_ch_t ch);
/* out in {off, open} and sense qualified. Timing, release, interlock. Not "off". */
bool cc_not_energised(const cc_core_t *c, cc_ch_t ch);
/* out = off and sense qualified. The only predicate behind any "off" word. */
bool cc_off_verified(const cc_core_t *c, cc_ch_t ch);
bool cc_on_confirmed(const cc_core_t *c, cc_ch_t ch);
bool cc_energised_or_unknown(const cc_core_t *c, cc_ch_t ch);
/* TS_SAFE: off from a valid window, or open on a terminal configured as not wired. */
bool cc_safe(const cc_core_t *c, cc_ch_t ch);
/* Configured terminal reading open on both polarities from a valid window. */
bool cc_open_ok(const cc_core_t *c, cc_ch_t ch);
bool cc_close_ok(const cc_core_t *c, cc_ch_t ch);

typedef enum {
  CC_WORD_NONE = 0,       /* not configured */
  CC_WORD_CALLING,        /* affirmative "Calling for ..." */
  CC_WORD_OFF,            /* "Off" */
  CC_WORD_INTENT,         /* "call sent" / "call stopping" / "checking" */
  CC_WORD_POWER_INTERRUPTED,
  CC_WORD_OUTSIDE,        /* "Powered from outside" (cause expected, never known) */
  CC_WORD_CALLS_STOPPED,  /* `open`: "thermostat calls stopped" (never "off") */
  CC_WORD_FAULT,
  CC_WORD_BENCH
} cc_word_t;

cc_word_t cc_render_channel(const cc_core_t *c, cc_ch_t ch);
/* "All outputs off": every configured channel off_verified. */
bool cc_render_all_off(const cc_core_t *c);

#ifdef __cplusplus
}
#endif
#endif
