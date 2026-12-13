#include "stub_hal.h"

#include <string.h>

#include "esp_attr.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"

static const char *TAG = "stub_hal";

#define STUB_SLOTS (CC_KEY__COUNT * 2)
#define STUB_SLOT_BYTES 256
static uint8_t s_slot[STUB_SLOTS][STUB_SLOT_BYTES];
static int s_len[STUB_SLOTS];

static cc_ms_t h_now(void *ctx) {
  (void)ctx;
  return esp_timer_get_time() / 1000;
}

static void h_set_pin(void *ctx, cc_pin_t pin, bool level) {
  (void)ctx;
  if (level) ESP_LOGW(TAG, "set_pin(%d, 1) ignored: stub HAL drives nothing", (int)pin);
}

static bool h_read_pin(void *ctx, cc_pin_t pin) {
  (void)ctx;
  (void)pin;
  return false;
}

static void h_pulse(void *ctx, cc_pin_t pin) {
  (void)ctx;
  if (pin != CC_PIN_WDI) ESP_LOGW(TAG, "pulse(%d) ignored: stub HAL", (int)pin);
}

static bool h_read_status(void *ctx, cc_status_t *out) {
  (void)ctx;
  memset(out, 0, sizeof(*out));
  return false; /* no board: status unreadable -> NOT_READY, nothing closes */
}

/* RAM-only slots: nothing persists across a reset on the skeleton. */
static int h_slot_read(void *ctx, unsigned slot, void *buf, size_t len) {
  (void)ctx;
  if (slot >= STUB_SLOTS || s_len[slot] <= 0) return -1;
  size_t n = (size_t)s_len[slot] < len ? (size_t)s_len[slot] : len;
  memcpy(buf, s_slot[slot], n);
  return (int)n;
}

static int h_slot_write(void *ctx, unsigned slot, const void *buf, size_t len) {
  (void)ctx;
  if (slot >= STUB_SLOTS || len > STUB_SLOT_BYTES) return -1;
  memcpy(s_slot[slot], buf, len);
  s_len[slot] = (int)len;
  return (int)len;
}

static int h_slot_erase(void *ctx, unsigned slot) {
  (void)ctx;
  if (slot >= STUB_SLOTS) return -1;
  s_len[slot] = 0;
  return 0;
}

static void h_log(void *ctx, cc_log_ev_t ev, int32_t a, int32_t b) {
  (void)ctx;
  ESP_LOGI(TAG, "ev=%d a=%ld b=%ld", (int)ev, (long)a, (long)b);
}

/* Q-FW-53: the RTC latch-pending word. RTC_NOINIT memory survives a WDT,
 * panic or software reset but not a power loss; its power-on contents are
 * undefined, so a power-on or brown-out reset reports "not retained" and
 * the word is never read from it. */
static RTC_NOINIT_ATTR uint32_t s_rtc_latch;
static bool h_rtc_read(void *ctx, uint32_t *out) {
  (void)ctx;
  const esp_reset_reason_t why = esp_reset_reason();
  if (why == ESP_RST_POWERON || why == ESP_RST_BROWNOUT || why == ESP_RST_UNKNOWN) return false;
  *out = s_rtc_latch;
  return true;
}
static void h_rtc_write(void *ctx, uint32_t v) {
  (void)ctx;
  s_rtc_latch = v;
}
/* Round 9 #5: the H-RS-ST failure-pending word, same retention rule. */
static RTC_NOINIT_ATTR uint32_t s_rtc_rs;
static bool h_rtc_rs_read(void *ctx, uint32_t *out) {
  (void)ctx;
  const esp_reset_reason_t why = esp_reset_reason();
  if (why == ESP_RST_POWERON || why == ESP_RST_BROWNOUT || why == ESP_RST_UNKNOWN) return false;
  *out = s_rtc_rs;
  return true;
}
static void h_rtc_rs_write(void *ctx, uint32_t v) {
  (void)ctx;
  s_rtc_rs = v;
}

void stub_hal_init(cc_hal_t *hal) {
  memset(hal, 0, sizeof(*hal));
  hal->now_ms = h_now;
  hal->set_pin = h_set_pin;
  hal->read_pin = h_read_pin;
  hal->pulse = h_pulse;
  hal->read_status = h_read_status;
  hal->slot_read = h_slot_read;
  hal->slot_write = h_slot_write;
  hal->slot_erase = h_slot_erase;
  hal->log = h_log;
  hal->rtc_word_read = h_rtc_read;
  hal->rtc_word_write = h_rtc_write;
  hal->rtc_rs_read = h_rtc_rs_read;
  hal->rtc_rs_write = h_rtc_rs_write;
}
