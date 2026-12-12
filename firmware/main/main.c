/*
 * Thermostat firmware skeleton (Gate 2a). Runs control_core against the
 * stub HAL: proves the library links and schedules on the ESP32-S3 and
 * ESP32-S31 (CI builds both). It
 * has no board port, so it reads no sensors and drives no outputs.
 * DO NOT install this image on a controller wired to equipment.
 */
#include <string.h>

#include "control_core.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "stub_hal.h"

static const char *TAG = "thermostat";

static cc_hal_t s_hal;
static cc_core_t s_core;
static cc_hu_t s_hu;
static cc_rsst_t s_rsst;

static void control_task(void *arg) {
  (void)arg;
  cc_cfg_t cfg;
  memset(&cfg, 0, sizeof(cfg));
  cfg.profile = CC_PROFILE_DIRECT;
  cfg.mains_hz = 60;
  cfg.frost_enabled = true;
  cfg.frost_sp = CC_FROST_SP_DEFAULT_C10;
  cfg.a13_limit = CC_A13_DEFAULT_C10;
  cc_user_t user;
  memset(&user, 0, sizeof(user));
  user.mode = CC_MODE_OFF;
  user.sp_heat = 200;
  user.sp_cool = 240;

  cc_core_init(&s_core, &s_hal, &cfg, &user);
  /* No board: the §5.5 watchdog proof cannot run, so ARM is never proven. */
  cc_core_selftest_done(&s_core, false, false);
  /* No ADC or 165 read: the cell stays NOT_READY (HU1), so no call is admitted. */
  cc_hu_init(&s_hu, esp_timer_get_time() / 1000);
  cc_hu_out_t hu = {0};
  /* No protection-domain test path (H-RS-ST, control-spec.md §6): the test is
   * never run, so ok stays false and no output is ever allowed. */
  cc_rsst_init(&s_rsst);

  TickType_t wake = xTaskGetTickCount();
  unsigned n = 0;
  for (;;) {
    for (int i = 0; i < 10; i++) {
      vTaskDelayUntil(&wake, pdMS_TO_TICKS(10));
      const cc_ms_t t = esp_timer_get_time() / 1000;
      cc_core_tick10(&s_core, t, 0.0f, false);
      const cc_hu_in_t hin = {.now = t}; /* st_ok = scan_ok = 0 */
      cc_hu_step(&s_hu, &hin, &hu);
    }
    cc_in_t in;
    memset(&in, 0, sizeof(in));
    in.status_ok = s_hal.read_status(s_hal.ctx, &in.st);
    in.frame = NULL;
    const bool rs_ok = cc_rsst_ok(&s_rsst, esp_timer_get_time() / 1000);
    in.cell_admit = hu.admit && rs_ok;
    in.cell_keep = hu.keep && rs_ok;
    cc_core_step(&s_core, &in);
    if (++n % 100 == 0)
      ESP_LOGI(TAG, "%s: master=%d power=%d W1=%d Y1=%d G=%d", CC_SPEC_VERSION, (int)s_core.master,
               (int)s_core.power, (int)s_core.ch[CC_W1].reason, (int)s_core.ch[CC_Y1].reason,
               (int)s_core.ch[CC_G].reason);
  }
}

void app_main(void) {
  ESP_LOGI(TAG, "skeleton: stub HAL, no outputs driven");
  stub_hal_init(&s_hal);
  xTaskCreatePinnedToCore(control_task, "control", 8192, NULL, 10, NULL, portNUM_PROCESSORS - 1);
}
