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

/* One control step with this moment's inputs. Called every 100 ms, and at
 * once from the 10 ms poll when the cell machine drops keep or admit
 * (control-spec.md §3.1: HU4, HU6, HU7, HU13 and XC_FAIL open outputs at the
 * event, not at the next periodic step). */
static void control_step(const cc_hu_out_t *hu) {
  cc_in_t in;
  memset(&in, 0, sizeof(in));
  in.status_ok = s_hal.read_status(s_hal.ctx, &in.st);
  in.frame = NULL;
  /* Round 10 #5: outputs first. A FAIL already wrote the RTC SET inside
   * cc_rsst_result, so the inhibit never waits for flash; the NVS record is
   * written after the output step. */
  const bool rs_ok = cc_rsst_ok(&s_rsst, esp_timer_get_time() / 1000);
  in.cell_admit = hu->admit && rs_ok;
  in.cell_keep = hu->keep && rs_ok;
  /* Round 11 #2: a latched FAIL opens outputs in every power state,
   * including the `lost` ride-through (cell_keep is not acted on there) */
  in.rs_fail = cc_rsst_fault(&s_rsst);
  cc_core_step(&s_core, &in);
  /* round 9 #5: durable RS_SELFTEST_FAIL; round 11b #2: never an ordinary
   * flash write in lost, shutdown or the hold (deferred to the AC return) */
  cc_rsst_persist(&s_rsst, &s_hal, cc_core_flash_ok(&s_core));
}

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
  /* Round 9/10 #4: the board port passes cold = (ESP POWERON and WDT_RST = 0)
   * and CC_HOLD_PRE_RESET_MS (Q-FW-63: 300 ms until W8(f) measures it). The
   * skeleton cannot tell a cold reset, so it passes cold = false. Round 11:
   * F_HOLD_TIMER is not asserted (Q-FW-63 boot grace), see control-spec §3.2. */
  cc_core_set_hold_diag(&s_core, false, CC_HOLD_PRE_RESET_MS);
  /* No board: the §5.5 watchdog proof cannot run, so ARM is never proven. */
  cc_core_selftest_done(&s_core, false, false);
  /* No ADC or 165 read: the cell stays NOT_READY (HU1), so no call is admitted. */
  cc_hu_init(&s_hu, esp_timer_get_time() / 1000);
  cc_hu_out_t hu = {0};
  /* No protection-domain test path (H-RS-ST, control-spec.md §6): the test is
   * never run, so ok stays false and no output is ever allowed. A board port
   * starts a run only when cc_rsst_due() && cc_core_rsst_may_start() (round
   * 11 #2), and must provide the RTC hooks (round 11 #1: else ok is false). */
  cc_rsst_boot(&s_rsst, &s_hal, esp_timer_get_time() / 1000);

  TickType_t wake = xTaskGetTickCount();
  unsigned n = 0;
  for (;;) {
    for (int i = 0; i < 10; i++) {
      vTaskDelayUntil(&wake, pdMS_TO_TICKS(10));
      const cc_ms_t t = esp_timer_get_time() / 1000;
      cc_core_tick10(&s_core, t, 0.0f, false);
      const cc_hu_in_t hin = {.now = t}; /* st_ok = scan_ok = 0 */
      const bool was_keep = hu.keep, was_admit = hu.admit;
      cc_hu_step(&s_hu, &hin, &hu);
      if ((was_keep && !hu.keep) || (was_admit && !hu.admit)) control_step(&hu); /* event dispatch */
    }
    control_step(&hu);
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
