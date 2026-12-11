/*
 * Stub HAL for the Gate 2a skeleton. It drives NOTHING: no GPIO is
 * configured, set_pin and pulse only log, and read_status reports a read
 * failure so control_core never sees a proven ARM and never starts a close.
 * The real board port replaces this file once the pin contract (#3) exists.
 */
#ifndef STUB_HAL_H
#define STUB_HAL_H

#include "control_core.h"

void stub_hal_init(cc_hal_t *hal);

#endif
