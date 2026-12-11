/*
 * Thermostat firmware skeleton (Gate 2a). Runs control_core against the
 * stub HAL: proves the library links and schedules on the ESP32-S3. It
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

  TickType_t wake = xTaskGetTickCount();
  unsigned n = 0;
  for (;;) {
    for (int i = 0; i < 10; i++) {
      vTaskDelayUntil(&wake, pdMS_TO_TICKS(10));
      cc_core_tick10(&s_core, esp_timer_get_time() / 1000, 0.0f, false);
    }
    cc_in_t in;
    memset(&in, 0, sizeof(in));
    in.status_ok = s_hal.read_status(s_hal.ctx, &in.st);
    in.frame = NULL;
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
  xTaskCreatePinnedToCore(control_task, "control", 8192, NULL, 10, NULL, 1);
}
