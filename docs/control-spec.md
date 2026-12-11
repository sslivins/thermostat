# Control specification (draft v13)

Firmware control behaviour for the DIY thermostat (issue #1, Gate 1). Owner:
hw-firmware. Status: draft for the full Gate 1 review.

**v13 (2026-12-10 Pacific)**, on `docs/gate1` @ cd6ae95, answers the full
Gate 1 review RETURNED (issue #1 comment 7605729958), firmware items #2,
#3, #4 and #8, with the lead's rulings:

- one master state/priority table (§2.3.2): cold boot, persisted faults,
  master proof with a bounded first pickup, qualified-sense attribution,
  `heat_on_master` vetoes, safe mode;
- one restart matrix (§3.7): min-off from the latest plausible dropout;
  stale demand re-evaluated;
- watchdog: `WDI` polarity, first service, a self-test that proves `ARM`
  high → low without actuating, no pass on reset reason alone (§1.3, §5.5);
- intent, voltage evidence and inferred source kept apart (`call`/`drv`,
  `out`, `src`; §2.3), and `no_ac` never claims off.

Names from power v7.2 (`docs/power72`, in progress) are marked **(prov)**.
v12.1–v12.5 are in git history (2d2b2e5).

**v12 (2026-12-10 Pacific)**, on `docs/gate1` @ 6b1c158. This is a rewrite for
the lead's rescope ruling (issue #1 comment 7604882437, Stefan 2026-12-10). The
design is now a conventional solid-state one:

- one isolated MOSFET AC switch per output (W1, Y1, G);
- a hardware W1/Y1 lockout in the drive logic that holds **both** off if both
  drives are asserted;
- a master switch in the R feed (**required**, Stefan, lead message after
  UX v10);
- a watchdog IC that cuts every drive;
- an AC-present detector that opens every output within 2.0 s of R/C loss;
- terminal voltage sense;
- an external mechanical low-limit thermostat wired R–W at the furnace or
  zone controller.

There are no relays and there is no electronic frost backstop. Everything v11.1
had for relays, K_S/V_KS, kicks, latch banks and addressed clears, the dynamic
PCT, the backstop (BS_*, NTCs, trip records), TS_HI/F_EXT and the M-row fault
matrix is **removed**. v11.1 is in git history (89176f5) if anything there is
needed for v2.

Kept with no change in meaning:

- modes, setpoints and hysteresis;
- compressor and furnace timing;
- fan sequencing;
- the firmware frost floor (5 °C, admin-only);
- the dew-point backstop;
- BLE sensors;
- the HA WebSocket API;
- ntfy;
- roles and PINs;
- wall time.

Error and alert codes are renumbered (§5.3, with an old-to-new map).
UX-visible changes are in §10.3.

**Signal names and timings** follow power-architecture v7.1 §9.1
(`docs/power7` @ dccae10; issue #1 comments 7605232509, 7605416207). Values marked
[proposal] are firmware proposals with a rationale; [Gate 2] values come
with part selection. Neither is a fact.

**Requirements.** `requirements.md` at 6b1c158 still describes relays, a
hardware backstop and the ≤ 60/80 ms single-fault bounds. This spec follows the
lead's rescope ruling where they differ (§10.2 lists what requirements needs).

---

## 0. Scope

In scope: firmware control behaviour, the shared state map, the scheduler and
watchdog policy, output supervision from terminal sense, AC loss, faults and
alerts, the dew-point backstop, BLE, the Home Assistant contract, ntfy and
tests.

Owned elsewhere:

- **hw-electronics:** the switches and gate drivers, the hardware lockout, the
  master switch, the watchdog IC, the AC-present cut-off, the terminal
  senses, the power supply and hold-up. Firmware's needs are in §9.1.
- **hw-ux:** words and layout. This spec defines signals and reason codes.
- **hw-lead / Stefan:** site facts, policies and installation holds.

**Not assumed:**

- That all outputs off is a safe *thermal* state. It is the safe *electrical*
  state. Freeze protection when the thermostat is dead comes from the external
  mechanical low-limit (§2.7) and from monitoring outside the device (§7.5).
- That Wi-Fi, HA or the cloud is present. No control function depends on them.
- That the equipment runs. Terminal sense shows voltage at the thermostat's
  terminal, not a running furnace or compressor.

**Safety layering** (from the rescope ruling):

| Layer | Provides | Not provided |
|---|---|---|
| Equipment safeties | Furnace high-limit, the condenser's own protections | Anything the thermostat can check |
| Hardware | Drives default off on reset, hang (watchdog) and AC loss (≤ 2.0 s); W1/Y1 lockout in the drive logic | Zero overlap under every fault; detection of anything |
| Firmware | Timers (min-off/min-on, changeover), the W1/Y1 interlock, stuck-on / not-responding detection (≈ 1 s), opening the master to tell a stuck switch from outside power, frost floor, alerts | Proof that equipment runs |
| Site | Mechanical low-limit at the furnace or zone controller, monitoring and alert delivery independent of the thermostat, manual R–W override | — |

---

## 1. Firmware structure and scheduler

### 1.1 Layers

```
 sensors ─► [L1 Sensing & selection] ─► T_ctrl, RH, ages, quality
 mode/SP ─► [L2 Demand controller] (replaceable; §8) ─► desired demand + reason
            [L3 Supervisor] state map (§2), timers, prerequisites, interlock,
                            frost, dew point, fault responses (§5)
            [L4 Output driver] REQ_W1/Y1/G, REQ_M, ARM_SET, CLR_GAP, terminal sense
                               evaluation, WDI
            [power manager] AC loss, hold-up, last gasp (§2.4)

 outside the thermostat: mechanical low-limit R–W at the furnace / zone controller
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or a prerequisite, and add
  heat demand only for the frost floor (§3.6).
- L1–L3 work on **logical channels** W1, Y1 and G. L4 maps each channel to
  its request pin `REQ_W1`, `REQ_Y1`, `REQ_G`. This keeps the v2 adapter
  possible (§2.8).
- Timers use the monotonic `esp_timer` clock, never wall time. Wall time
  (SNTP only; there is no RTC) is used for display, logs, HA command freshness
  and the optional night setback (§2.9).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler

| Activity | Period | Work |
|---|---|---|
| **Sense poll** | every **100 ms** (v7: ≥ 10 Hz) | Read `TS_W1/Y1/G`, `TS_RHSW`, `V_AC` from the external ADC and the status byte; classify; update the output supervisor (§2.3). No output changes except a protective drop (§2.3, §2.4). |
| **Fast tick** | every **1.0 s**, re-anchored to the previous WDI edge | One timer step; the interlock check (§3.4); the full-tick age check (≤ 12 s); then one WDI kick (§1.3) |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation, L2 demand, L3 supervisor, L4 command, state-map publish |
| Event ticks | user or HA command, sensor reading, `AC_FAIL` IRQ, a sense mismatch | Full tick at the next fast tick (≤ 1 s); `AC_FAIL` is handled at once (§2.4) |
| Built-in T/RH | 30 s [proposal] | I²C read inside a full tick |
| BLE windows | §6 | Radio |
| Wi-Fi | ESP-IDF light sleep, DTIM 3 | Self-heating (§1.4) |

- The control task is the highest-priority application task. It is the only
  writer of `REQ_x`, `REQ_M`, `ARM_SET`, `CLR_GAP`, `RUN_HOLD` and `WDI`. No ISR, peripheral (LEDC, RMT,
  MCPWM) or GPIO-matrix route drives them. A build-time check enforces it.
- The `AC_FAIL` ISR only timestamps and wakes the control task (Y1 is
  already off in hardware; §2.4).
- **Flash slot.** NVS and OTA flash operations run right after a kick, one
  ≤ 4 KB erase or write per slot. The operation's worst case must leave
  ≥ 300 ms before the next kick (the flash part's maximum erase time is
  HD-5).
- Protection timers are checked every fast tick. A timer ends at most ≈ 1.1 s
  late, which is the conservative direction for min-off, min-on and
  changeover.

### 1.3 Watchdog kick policy

The watchdog is a **TPS3430** (power v7 §5.6): window tWDL 680–920 ms,
tWDU 1360–1840 ms; the kick is a **falling `WDI` edge**. `WDI` has a 10 kΩ
pull-down and idles **low** (review F4). On expiry its WDO
**resets the MCU** (CHIP_PU) **and clears `ARM`**, which drops every EN
(`REQ_M` included, so the master opens) and removes `V_DRV` from every
driver.

| Rule | Firmware |
|---|---|
| Who kicks | Only the control task, as the **last step of a fast tick whose checks passed**. Never a timer ISR, peripheral or other task. |
| Checks before a kick | A full tick ran within 12 s; the sense poll ran within 300 ms; L3 and L4 agree on every request (the `REQ_x` pin read-back matches the command); the status byte was read this tick; no internal error is pending. |
| Pulse | `WDI` idles low; a kick drives it **high for 10–100 µs** and returns it low, and that falling edge is the kick (polarity and width per power v7.2, `WDI_PULSE` (prov)). Interrupts masked for the pulse. A stuck-high or stuck-low `WDI` gives no edges, so the watchdog fires. |
| Spacing | Every 1000 ms; **never < 950 ms or > 1300 ms** edge to edge (v7). Never "catch up" with an early or doubled pulse. |
| Late | If a kick would fall outside the spacing, no pulse is sent and the watchdog is allowed to fire. Firmware also drops every `REQ_x`, `REQ_M` and `BL_PWM` itself (second path). |
| First service | The first edge after WDO deasserts must land **≥ tWDL max (920 ms) and ≤ tWDU min (1360 ms)** later, unless v7.2 gives the TPS3430 a longer start window (`T_WD_FIRST` (prov)). Boot code reaches it from a fixed boot timer. |
| Boot-stage kicks | Allowed **only while `ARM` = 0** (nothing can be energised), with the same spacing, from the boot sequence. From the first `ARM_SET` onward only the fast-tick rule above applies. The self-test (§5.5) withholds them on purpose. |
| Firmware hang | WDO resets the MCU and clears `ARM`: every output and the master off in hardware. Boot rules apply (§3.7). |
| UI-task hang | The ESP-IDF task watchdog covers the UI task and resets the MCU the same way (v7 §9.1). |

**No stale "Calling" on a hung device** (lead, UX v10 §8.2 item 7; v7
§5.6). `BL_PWM` and `PANEL_RST` have pull-downs, so the panel is dark and
held in reset while the MCU is in reset. Firmware's side:

1. At boot `BL_PWM` stays low until a frame has been **drawn from current
   state** (the first one says "Starting up"; never a cached screen).
2. The reset is recorded as `last_reset {reason ∈ power_on, ac_loss,
   watchdog_test, safety_watchdog, panic, task_wdt, brownout, ota, user,
   unexplained; at}`.
   A WDO reset is attributed from the watchdog-reset latch `WDT_RST` (v7.1
   §5.6; status byte 1 bit 0; no safety role). Firmware reads it at boot,
   records the cause, then pulses `CLR_WDR` and re-reads it (still 1 →
   `F_WDT_LATCH`). `WDT_RST` set with the self-test flag → `watchdog_test`;
   set without it → `safety_watchdog`, **except** on a boot whose persisted
   record ends in an AC loss or shutdown (a cold start): what the latch
   reads after a cold start is a Gate 2 datasheet check, so such a reading
   is logged `wdt_rst_at_cold_start` and the reason stays `power_on`. A
   power-on with neither, and no AC-loss or brown-out record, is
   `unexplained`. The ESP32 reset reason is the cross-check (v7.1 FM29). `panic`, `task_wdt`, `safety_watchdog` and
   `unexplained` count toward A12.
3. The display task shows a call word ("Calling for …", "Waiting",
   "Ending") only from a state snapshot whose control-tick stamp is < 5 s
   old [proposal]; otherwise "Thermostat not responding", with the setpoint
   controls hidden. This covers the seconds before a reset fires.
4. The HA heartbeat carries the same stamp (`ctrl_tick`, §7.2).

### 1.4 Resource envelope

With C power, energy does not limit features. The binding limits are:

- **self-heating** at the built-in sensor: backlight, radio, CPU and the switch
  drivers warm the enclosure (HD-6);
- **input VA**: ≤ 4.5 VA RMS over 10 s [req]; v7 predicts 2.06 VA steady
  and 4.26 VA worst bound, provisional until bench P1;
- **radio coexistence**: BLE and Wi-Fi share 2.4 GHz.

| Item | Rate / cap [proposal] |
|---|---|
| BLE tracking | 1 window per sensor per R = 2 min; 2 s nominal, ≤ 4 s |
| BLE wide scan | 70 s; ≤ 1 per 30 min per device |
| BLE duty cap | ≤ 10 % of any rolling hour; over the cap a window is skipped and counted as a miss |
| Wi-Fi | Associated, light sleep, DTIM 3 |
| HA push | `state` deltas ≥ 1 s apart per field; sensor values ≥ 10 s apart; `heartbeat` after 30 s of silence |
| ntfy | Per alert change; the same code ≤ 1 per 30 min; ≤ 10 per hour |
| Display | QSPI panel with frame memory: render on change, then idle |

v11's charge governor, backlight caps and charge inhibit are dropped. Power
v7 needs **no backlight cap in any call state** (v7 §3.3); the only
firmware charge control is `CHG_INH` for a hot cell (§2.4).

**Room-temperature compensation.** A model keyed on backlight level, output
state (the gate drivers draw a little) and radio duty corrects the built-in
reading. Coefficients come from bench TH2 per board revision. Until then the
correction is zero and the quality is `uncompensated`. The dew point uses raw
values (§4.1).

---

## 2. Shared state map (firmware, UI and HA use the same signals)

The UI and HA render these signals and derive nothing themselves.

### 2.1 Top-level signals

| Signal | Values | Set by |
|---|---|---|
| `profile` | `direct`, `demand` | installer |
| `delivery` | `forced_air`, `radiant` | installer |
| `power_source` | `c_direct` (bench: `dc_injected`); `c_adapter` reserved for v2 (§2.8) | installer |
| `terminals` | set ⊆ {W1, Y1, G} | installer |
| `master` | `open{reason ∈ arm, ac_loss, fault}`, `admitting`, `proving`, `closed`, `closed{heat_on_master}`, `check{reason ∈ stuck_check, recheck, daily_test}` (§2.3.2); always fitted (required) | L4 |
| `sense` | `qualified`, `unqualified{reason}` (§2.3) | L4 |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` = fan-only, only if G is configured) | user, HA |
| `fan` | `auto`, `on` (only if G is configured; F6). `auto`: G per §3.2. `on`: G runs for the whole of every heat and cool call, overrun included | admin, HA admin |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | `dc_injected`, `ok`, `low`, `lost`, `shutdown` (§2.4), with `lost_at`, `last_dip {at, duration_s}` and `dips_24h` | power manager |
| `last_reset` | `{reason ∈ power_on, ac_loss, watchdog_test, safety_watchdog, panic, task_wdt, brownout, ota, user, unexplained; at}` (§1.3) | boot |
| `holdup` | `charging`, `ready`, `degraded`, `hot`, `fault` (§2.4) | power manager |
| `time` | `unknown`, `synced` (§2.9) | time service |
| `frost` | `disabled`, `armed`, `active`, with `setpoint` (°C) and the floor (§2.6) | L3 |
| `w1_external` | `none`, `energised`: shorthand for `src[W1] = external` (§2.3; expected cause: the low-limit) | L4 |
| `low_limit` | `{state ∈ confirmed, not_confirmed; at?; by?; setting_c?}` (§2.7) | installer |
| `wiring_check` | per terminal result and R–C result, with `at` and `by` (§2.7) | L3 |
| `commissioning_check_due` | bool (§2.7) | L3 |
| `ntfy` | `off`, `ok`, `failing{reason}` (§7.6) | push service |
| `pin_lockout` | per PIN `{locked_until?, failures}`; device-local, never published in full | UI |
| `call[ch]` | §2.2 | L3 |
| `drv[ch]` | `0` / `1`: the drive GPIO as read back | L4 |
| `out[ch]` | voltage evidence (§2.3) | L4 |
| `src[ch]` | inferred source (§2.3) | L4 |
| `hold[ch]` | `{kind ∈ timer, condition, none; reason; remaining_s?}` | L3 |
| `source` | `{id, value, age_s, state ∈ fresh, stale, fallback, none}` | L1 |
| `ota` | §2.5 | OTA manager |
| `alerts[]` | §5.3 | L3 |
| `ha_link` | §7.3 | HA API |
| `last_change` | `{origin ∈ local, ha, frost, schedule, installer; role ∈ user, admin, installer; ha_user_id?; at}` | L3 |

The **effect query** `preview(mode', setpoint') → {per-channel call, hold}`
is a pure function of L2 and L3. The UI uses it for the predicted-effect line
(UX §8).

### 2.2 Call state per logical channel

| `call[ch]` | Drive | Meaning | UX word |
|---|---|---|---|
| `NOT_CALLING` | off | No demand | Not calling |
| `WAITING` | off | Demand held only by thermostat timers; `remaining_s` exact | Waiting |
| `HELD` | off | Demand blocked by a condition with no fixed end (reason) | Held |
| `CALLING` | on | Commanded on; evidence in `out[ch]` | Calling for … |
| `ENDING` | on | Demand ended; held on by min-run, `D_MIN_ON` or fan overrun; `remaining_s` exact | Ending |
| `FAULTED` | off | Channel latched by a fault (§5) | Output fault |

- If a timer and a condition both hold a demand, the state is `HELD`. The
  condition is what the user can act on. `hold` carries the condition reason
  and, as a secondary field, the longest remaining timer.
- When the condition clears, the state is `WAITING` if a timer still runs,
  otherwise prerequisites are checked (§3.5).
- If demand drops while `WAITING` or `HELD`, the state is `NOT_CALLING`. If
  it returns, timers are re-evaluated, not restarted.
- **Condition reasons never carry a primary time.** `remaining_s` belongs to
  timer reasons only (`R_BOOT`, `R_MIN_OFF`, `R_CHANGEOVER`, `R_CYCLES`).
  Condition reasons: `R_NOT_READY`, `R_FAULT`, `R_NO_AC`, `R_OTHER_ON`,
  `R_W1_EXTERNAL`, `R_Y1_EXTERNAL`, `R_NO_TEMP`, `R_DP_RISK`, `R_DP_INPUT`, `R_FROST`,
  `R_FAN_FAULT`, `R_FAN_FIRST` (transient), `R_CHECKING` (transient,
  ≤ `T_CHECK`, §2.3.1).
- **`R_MIN_OFF` cause** (F11): optional `cause ∈ {call_end, boot,
  power_dip, protective_stop, fault}` so the UI can say why ("after power
  dip"). It never changes the timer.
- `R_NOT_READY` is never the only signal for safe mode or setup; those are
  published as `control`.

### 2.3 Output supervision from terminal sense

**Topology** (power v7.1 §5):

```
R ─ Q_M ─ Rh_sw ─┬─ Q_W ─ W1     Q_W/Q_Y/Q_G/Q_M: back-to-back MOSFETs + TPSI3050
  (TS_RHSW)      ├─ Q_Y ─ Y1     TS_x: terminal side, referenced to C
                 └─ Q_G ─ G
EN_W = REQ_W1 ∧ ¬REQ_Y1 ∧ ARM          EN_G = REQ_G ∧ ARM
EN_Y = REQ_Y1 ∧ ¬REQ_W1 ∧ ARM ∧ ¬AC_FAIL ∧ ¬GAP      EN_M = REQ_M ∧ ARM
LOCKOUT_BOTH = REQ_W1 ∧ REQ_Y1 (status)
```

- Every `REQ_x` has a 10 kΩ pull-down: a reset, floating or shorted pin
  leaves outputs off. Both W1 and Y1 requested → **both off**.
- `ARM` is a latch: set by an `ARM_SET` rising edge only while WDO is high,
  the V_SYS supervisor is OK, `HOLD_TRIP` = 0 and `AC_FAIL` = 0; cleared by
  WDO, brown-out or `HOLD_TRIP`. Both hardware cut paths (watchdog and AC
  loss) act **through** `ARM`; they are not independent of it (review F4).
- `REQ_M` is decided only by the master table (§2.3.2).
- The **status bytes** are read every sense poll. Byte 0: `ARM`, `AC_FAIL`,
  `GAP`, `HOLD_TRIP`, `PF`, `LOCKOUT_BOTH`, `CELL_OV`, `V_DRV_PG`; byte 1
  bit 0: `WDT_RST`.
- **Terminal sense** `TS_W1`, `TS_Y1`, `TS_G`, `TS_RHSW`: external ADC at
  10 Hz, ratio r = TS_x / V_RC peak. Power v7.2 changes the detector to see
  **both half-waves** (review F1, prov); the bands below are v7.1's and are
  re-checked against v7.2. The low-limit closes R–W at the furnace or zone
  controller, so W1 reads live while it calls.

**Sense qualification.** `sense` = `qualified` only when, this poll: both
status bytes read and the request read-back matches the command;
`AC_FAIL` = 0 for ≥ `T_SETTLE`; `TS_RHSW` agrees with the master command
after settle (closed → `live`, > 85 %; open → **not live, < 75 %**: an
open Rh_sw floats at ≈ 30–60 %, power §5.7); and no E5/E6 is active. The
ratio cancels the transformer voltage, so `power = low` does not
unqualify it. Otherwise `sense` = `unqualified{reason}`. Nothing is
attributed, confirmed off or classified as a fault from unqualified sense.

Three layers per channel, never merged into one word (review F8):

| Layer | Field | Values |
|---|---|---|
| Intent | `call[ch]` (§2.2) and the raw request `drv[ch]` (0/1, read back) | What firmware wants and drives. Proves nothing at a terminal |
| Voltage evidence | `out[ch]` | below |
| Inferred source | `src[ch]` | below |

**`out[ch]`, voltage evidence** (≥ 5 consecutive samples in one band,
≥ `T_SETTLE` = 300 ms after any command affecting the terminal):

| `out[ch]` | Band | Notes |
|---|---|---|
| `dead` | < 10 % | Wire and load present, no voltage |
| `open` | 20–75 % with the master closed | No wire. Configured → `F_OPEN_x`; unconfigured → normal |
| `not_live` | ≤ 75 % with the master open | Open and dead cannot be told apart without R |
| `live` | > 85 % | R (from somewhere) is on the terminal. Not that equipment runs |
| `between` | 10–20 % or 75–85 %, or < 5 samples agree | **Ambiguous.** The previous class is not carried over as evidence. 10 s at idle → E5 `F_SENSE_HW` |
| `settling` | < `T_SETTLE` since a command | — |
| `no_ac` | `AC_FAIL` = 1 | **No evidence**: the reference is collapsing. W1/G may still be energised (ride-through) and an outside feed may still be live |
| `unknown` | `sense` unqualified | Previous values withdrawn |
| `not_present` | — | Channel not configured |
| `bench` | `power = dc_injected` | Bench only |

**`src[ch]`, inferred source:**

| `src[ch]` | Inferred from |
|---|---|
| `none` | `dead`/`open`/`not_live`, not requested |
| `thermostat` | `live`, `drv` = 1, master closed |
| `unrequested` | `live`, `drv` = 0, before the check (≤ `T_STUCK`; G while deferred) |
| `checking` | §2.3.1 in progress |
| `stuck_on` | Dropped to `not_live` when the master was **proven** open (§2.3.1) |
| `external` | Stayed `live` with the master **proven** open (`TS_RHSW` < 75 %, qualified) |
| `ambiguous` | Attribution impossible: the master was not proven open, or sense became unqualified during the check |
| `not_responding` | `dead` with `drv` = 1, master closed, qualified, ≥ `T_STUCK` |
| `unknown` | `out` ∈ {`between`, `settling`, `no_ac`, `unknown`} |

**Derived predicates** (used throughout this spec):

- `off_confirmed(ch)` ≡ `out` ∈ {`dead`, `open`, `not_live`} ∧ `sense` =
  `qualified`. Never true during `no_ac`, `between`, `settling` or `unknown`.
- `on_confirmed(ch)` ≡ `drv` = 1 ∧ `out` = `live` ∧ `src` = `thermostat`.
- `energised_or_unknown(ch)` ≡ ¬`off_confirmed(ch)`. The interlock uses
  this, so a missing reading blocks the other channel.

Map from v12 `out` values (for UX): `on_confirmed` → `live`/`thermostat`;
`off_confirmed` → `dead`/`none`; `open` → `open`/`none`; `settling` →
`settling`/`unknown`; `checking` → `live`/`checking`; `stuck_on` →
`not_live`/`stuck_on`; `external` → `live`/`external`; `not_responding` →
`dead`/`not_responding`; `off_no_ac` → `no_ac`/`unknown` (claims nothing);
`on_unconfirmed` → `bench`; `unknown` → `unknown`/`unknown`. New: `between`,
`not_live`, `unrequested`, `ambiguous`.

**Detection timing from physical onset** [proposal; review F1 asks for it;
re-checked with v7.2]:

| Part | Bound |
|---|---|
| Poll phase + ADC conversion + task delay | ≤ 0.15 s |
| `T_STUCK` (5 samples and margin, from the first live sample) | 1.0 s |
| §2.3.1 check: settle 300 ms + 5 samples (`T_CHECK`) | 0.8 s |
| Release (REQ low → switch off) | ≤ 0.01 s |
| **Onset to master open, unrequested live terminal** | **≈ 1.2 s**; to a classified result ≈ 2.0 s |
| **Onset to `F_NO_OUTPUT_x`** | ≈ 1.2 s after settle |

A short on a channel that is **requested** is invisible until the request
drops; the same bounds then run from the drop. Bench limit: 1.5 s onset to
master open (bench S2).

**Idle open-wire check** (aligned with power §5.7): every configured
terminal, W1, Y1 and G alike, at idle with the master closed and sense
qualified. `F_OPEN_x` after 10 s in the open band. An open wire past a
driven terminal is not visible; A14 is the cover. Terminal sense never
proves that equipment runs.

#### 2.3.1 Unrequested live terminal: stuck switch or outside power

Run when `out` = `live`, `drv` = 0, sense qualified, for `T_STUCK`:

| Step | Time | Action |
|---|---|---|
| 1 | 0 → `T_STUCK` | `src = unrequested`. A shorter blip is logged only |
| 2 | at `T_STUCK` | Drop `REQ_Y1` if x = W1, `REQ_W1` if x = Y1 (x = G: deferred until no W1/Y1 call, `F_G_UNREQUESTED` meanwhile). Drop `REQ_M` (`master = check`); `src = checking` |
| 3 | + 300 ms | Re-read ≥ 5 samples of `TS_x` **and** `TS_RHSW` |
| 4 | `T_CHECK` = 0.8 s | **`TS_RHSW` < 75 %** (master proven open) and `TS_x` `not_live` → `stuck_on`; `TS_x` still `live` → `external`. **`TS_RHSW` ≥ 75 %** → `ambiguous`; > 85 % also `F_MASTER_SHORT` (E7 `stuck_closed`). Sense unqualified during the check → `ambiguous` |

Results (the master's response is in §2.3.2):

- **W1 `external` = `LOW_LIMIT_CALLING`**, A20. The evidence is "W1 powered
  from outside with the master open". Firmware **infers** the low-limit as
  the expected cause but does not know it, nor that the furnace heats
  (review F7). Cooling `HELD (R_W1_EXTERNAL)`; G allowed. A20 is info while
  the room is cold, warning if T_ctrl > `A20_WARM` = 10 °C [proposal] for
  10 min (Q-E5 default: the low-limit senses in its zone).
- **Y1 `external` = `F_EXT_ENERGISED_Y1`** (E2 `ext_energised`, alarm,
  INSTALLER). `REQ_W1` blocked (`R_Y1_EXTERNAL`) while `TS_Y1` is not
  `off_confirmed` and for 300 ms after it is; G available.
- **G `external` = `F_EXT_ENERGISED_G`** (E3 `ext_energised`); G `FAULTED`.
- **`stuck_on`** = `F_STUCK_ON_x` (E1/E2/E3 `stuck_on`, INSTALLER),
  **persisted in NVS** in the next flash slot after the master response.
- **`ambiguous`**: treated as `stuck_on` for the master table (the worse
  case); with `TS_RHSW` > 85 % also `F_MASTER_SHORT`. The thermostat cannot remove R from that
  terminal; equipment safeties are relied on.
- **Re-check of `external`:** every `T_RECHECK` = 10 min [proposal] at a
  moment with no W1/Y1 call (after 60 min without one, a G call may be
  interrupted ≤ `T_CHECK`). It ends when the terminal is `off_confirmed`
  with the master closed (A20 clears; E2/E3 `ext_energised` need installer
  ACK, §5.1). Its end is a Y1 dropout for §3.7.
- **G deferred** (v7.1): a live, unrequested G does not interrupt a heat or
  cool call. `F_G_UNREQUESTED` (E3 `unrequested`, alarm) at `T_STUCK`; the
  check runs at the first moment with no W1/Y1 `CALLING`/`ENDING`. Until
  then G is `FAULTED` and not requested.
- **G `stuck_on`** (lead): the master is **never** kept open for G; it
  re-closes after the check, the fan runs, W1/Y1 stay available.
- **Alarm fields:** `{channel, fault, master_open, confirmed_off (proven
  not_live with the master proven open), heat_on_master, since}`.
- Two live unrequested terminals: one check tests both. W1 and Y1 both
  live: `REQ_Y1` drops at once, then the check.

#### 2.3.2 Master state and priority

`master` ∈ {`open{reason}`, `admitting`, `proving`, `closed`,
`closed{heat_on_master}`, `check`}. Evaluated every sense poll; the
**first** matching row decides `REQ_M`.

| # | Condition | `REQ_M` | `master` |
|---|---|---|---|
| 1 | `ARM` = 0 (POR, WDO, brown-out, `HOLD_TRIP`) | 0 (hardware has opened it); left only through admission (row 8) | `open{arm}` |
| 2 | `power` = `shutdown` | 0 | `open{ac_loss}` |
| 3 | **Persisted or active Y1 `stuck_on` or `ambiguous`** (a known Q_Y short) | 0 until the installer clears it (lead). **This also stops W1 heat**; accepted, E2 alarm | `open{fault}` |
| 4 | Persisted or active W1 `stuck_on` or `ambiguous` | 0, **except** `heat_on_master` (below) | `open{fault}` / `closed{heat_on_master}` |
| 5 | `sense` unqualified for > `T_SETTLE`, or E5/E6 | 0 | `open{fault}` |
| 6 | E7 `stuck_open` | 0 (keep commanding open) | `open{fault}` |
| 7 | §2.3.1 check or the daily master test running | 0 for ≤ `T_CHECK` / 1 s | `check` |
| 8 | Master open and rows 2–7 do not apply | admission (below) | `admitting` → `proving` |
| 9 | Otherwise (including G `stuck_on`, any `external`) | 1 | `closed` |

`power = lost` (a dip below `T_C_LOST`): rows 5 and 8 are suspended, so the
master keeps its state and W1/G ride through (`out` = `no_ac` is not a
sense fault); a `heat_on_master` close is vetoed (`power` ≠ `ok`). Row 2
applies from the shutdown commit.

**`heat_on_master`** (row 4; lead rulings Q-E6 and review F2). The master is
closed over a stuck W1 only while heat is wanted (mode heat with demand, or
frost `active`), with `W_MIN_RUN`/`W_MIN_OFF` (`D_MIN_ON`/`D_MIN_OFF`), and
**none of these vetoes**:

- a protective stop for W1 (§3.4 precedence 5): `power` ≠ `ok`, invalid
  T_ctrl without a valid frost source, configuration change, commissioning;
- `sense` unqualified, or W1 not observed `live` while the master is closed
  for it (the stuck path itself must be qualified);
- `TS_Y1` not `off_confirmed` (Y1 live for any reason, or unknown);
- any active INSTALLER-class fault other than this E1 `stuck_on` and E9
  itself (E2, E4, E6, E7, E8, E10).

In **safe mode** `heat_on_master` continues only while sense is qualified
and no veto is active; otherwise the master is open. Y1 and G are never
requested while it runs. A veto opens the master at once (min-run ignored).
With no valid T_ctrl, only frost demand on a valid frost-eligible source
counts as heat wanted.

State map while it runs (F2): `drv[W1]` = 0; `out[W1]` = `live` while the
master is closed, `not_live` while open; `src[W1]` = `stuck_on`; `master` =
`closed{heat_on_master}`. `call[W1]` = `CALLING` while the master is closed
for heat, `ENDING` / `WAITING (R_MIN_OFF)` per the W1 timers, `NOT_CALLING`
when heat is not wanted. HA `hvac_action` = `heating` while the master is
closed and `TS_W1` is `live`, with `call_reason`. Screen and HA: "heating
continues".

**Admission** (row 8; every close from an open state except after a check):

1. `ARM` = 1 by a non-actuating `ARM_SET` (every `REQ_x` and `REQ_M` low).
2. **Persisted-fault gate:** no row 3 fault; a row 4 fault admits only
   `heat_on_master`. Fault records are read from NVS at boot (§5.5); an
   unreadable fault record counts as a row 3 fault (E8, safe mode).
3. **Pre-close read** with the master open: sense qualified and
   `TS_RHSW` < 75 % (**master proven open**). A configured terminal that is
   `live` now is `external` (qualified attribution) and keeps that state.
4. **Y1 min-off gate:** if Y1 is configured, wait until `Y_MIN_OFF`
   (`D_MIN_OFF`) has run from Y1's latest plausible dropout (§3.7). This
   keeps the pickup of an unknown Q_Y short inside compressor protection.
   Cost: after an AC loss or reset, heat waits up to 5 min (direct) for this
   gate [proposal; the lead may instead accept a bounded Y pickup].
5. **Proof** (`proving`): `REQ_M` = 1 with every `REQ_x` low and `GAP`
   set, for `T_PROOF` = 0.8 s (settle + 5 samples). `TS_RHSW` must go
   `live` (else E7 `stuck_open`). A terminal that was not `live` in step 3
   and is `live` now is an **unknown short found**: `REQ_M` = 0 at once,
   `F_STUCK_ON_x` persisted (for a `heat_on_master` admission W1 is
   expected live; any other newly live terminal reopens). **First
   diagnostic pickup bound:** that
   terminal is energised ≤ `T_PROOF` + 0.15 s ≈ 1.0 s, at a moment when
   Y1's min-off has run.
6. → `closed`. Calls are then admitted by §3.5 with re-evaluated demand.

**Persistence:** `F_STUCK_ON_x`, `ambiguous`, `F_EXT_ENERGISED_x`,
`F_MASTER_SHORT` and `F_MASTER_OPEN` are written (A/B, CRC) in the first
flash slot after the protective action, and survive reset and AC return.
Only the installer clears row 3 and row 4 faults.

**Unknown shorts with the master closed** (arising in operation): found by
§2.3.1 within the §2.3 timing (≈ 1.2 s onset to master open), or at the end
of a call on that channel.

**Wording rules** (UX owns the words; these are the conditions):

1. "Calling for …" only when `on_confirmed(ch)`. A drive alone is "call
   sent".
2. "All outputs off" only when every configured channel is
   `off_confirmed`; otherwise "thermostat calls stopped", naming the
   terminals not confirmed off. During `no_ac` it is never shown: W1/G may
   be riding through and an outside W may be live; the text is "power
   interrupted".
3. `src = external` says "powered from outside"; the cause (for W1 the
   low-limit) is "expected", never stated as known.
4. `unknown`, `between`, `no_ac` (device) and `offline` (integration) never
   read as off or as calling.

### 2.4 Power: AC loss, ride-through, last gasp

Hardware (power v7 §4): `AC_FAIL` = DEAD ∨ LOWPK ∨ PF (status bit and IRQ).
On `AC_FAIL`, **Y1 opens in hardware ≤ 10 µs** (EN_Y) and the `GAP` latch
sets (also set at power-on); **W1 and G ride through** on the hold-up.
`HOLD_TRIP` (an integrator, 1.30–1.60 s of accumulated `AC_FAIL`) clears
`ARM` independently of the MCU. **Cut time:** ≤ 2.0 s (≈ 1.62 s worst case)
for **thermostat-fed calls with R live**, i.e. through Q_M and the output
switches. It cannot turn off an independent R–W branch (the low-limit) or an
outside feed on any terminal (review F4).

| `power` | Entry | Outputs | Device |
|---|---|---|---|
| `dc_injected` | Bench: logic from isolated DC (configuration flag) | `out` = `bench` | Normal; "Bench power" |
| `ok` | `AC_FAIL` = 0 and `V_AC` ≥ 19.2 VAC | Normal | Normal |
| `low` | `V_AC` < 19.2 VAC for 10 s with `AC_FAIL` = 0 [proposal; 19.2 VAC is v7's re-arm level] | New calls refused (`R_NO_AC`); running calls continue | A6 |
| `lost` | `AC_FAIL` rises; `lost_at` = the IRQ time | Y1 off in hardware; firmware drops `REQ_Y1`; **W1 and G ride through** | On the cell; backlight off; no new flash operations or OTA restart |
| `shutdown` | `AC_FAIL` for `T_C_LOST` = **1.0 s** (v7) | Ordered all-off ≤ 0.1 s: `REQ_W1`, `REQ_G`, then `REQ_M` | Shutdown sequence below |

**`AC_FAIL` rises (`ok` → `lost`).** The ISR timestamps the edge and wakes
the control task, which:

1. drops `REQ_Y1` (hardware has already opened Y1) and sets Y1's call to
   `WAITING (R_MIN_OFF, cause power_dip)`; Y1's min-off and `CHANGEOVER`
   origins move to the **AC return** (§3.7), not `lost_at`;
2. keeps `REQ_W1` and `REQ_G` as they are (ride-through);
3. sets `BL_PWM` low.

**AC returns before `T_C_LOST`** (a dip; `AC_FAIL` = 0): W1 and G continued.
`power` = `ok` once `AC_FAIL` has been clear 1 s. **`CLR_GAP` is pulsed only
after `Y_MIN_OFF` (`D_MIN_OFF`) has elapsed from the AC return** (Y1's
restart origin, §3.7) and with `AC_FAIL` = 0; then Y1's demand is
re-evaluated and re-sequenced through §3.5. The dip is
recorded as `last_dip {at, duration_s}` (exact), counts toward `dips_24h` and
A5. A `HOLD_TRIP` read with accumulated `AC_FAIL` well under 1.30 s is
`F_HOLD_TIMER` (E6).

**Shutdown sequence** (`AC_FAIL` for `T_C_LOST`). Once committed, steps
1–4 always complete. `RUN_HOLD` is held high from step 1 so the boost stays
on the cell (v7 §3.1):

| Step | Action | Budget |
|---|---|---|
| 1 | Ordered all-off: `REQ_W1`, `REQ_G` low, then `REQ_M` low (`master = open{ac_loss}`). Every min-off origin is set by §3.7 (AC return or boot) | ≤ 0.1 s (v7) |
| 2 | Let a flash operation already in its slot finish; abandon any OTA write | ≤ 0.6 s |
| 3 | Persist: A4 (`not_sent`), `lost_at`, power history and wall-time anchor, op_time, call states, timer origins, dip counters | ≤ 0.3 s |
| 4 | **Last gasp** (v7 §3.3; lead Q-P1): **HA first**, one `alert` on the open session; **then ntfy**, one POST on the warm connection (§7.6) if enabled; no retries, no new association or TLS handshake. Backlight off | ≤ **5.0 s** of radio time |
| 5 | Drop `RUN_HOLD`. Without AC the device turns off; with AC back it carries on (below) | — |

**AC returns after the shutdown commit or `HOLD_TRIP`** (`ARM` = 0, or the
device still up): **no restart** if the MCU is still running. Re-arm only
after `AC_FAIL` has been clear ≥ 1 s and `V_AC` ≥ 19.2 VAC (v7), through
the §2.3.2 admission (non-actuating `ARM_SET`, persisted-fault gate,
pre-close read, Y1 min-off gate, proof). Then W1/G per **re-evaluated**
demand after their min-off from the AC return, and Y1 after its min-off and
`CLR_GAP` (§3.7). A4 is raised with `outage = exact` and `outage_s`.

- The publish never extends a call: every output is already off.
- A4 reaches `ha_acknowledged` only if `alert_received` arrives inside the
  time-box (§7.3). Otherwise it goes out in the first `snapshot` after AC
  returns or the next boot.
- A loss before the shutdown persist can run (early boot, or a cell that is
  not `ready`): the device goes dark; A4 at the next boot with
  `outage = unknown`.
- After a reboot, POR gives `ARM` = 0 and `GAP` = 1; every min-off starts at
  boot (§3.7).

**Detector cross-checks** (E6): `AC_FAIL` = 1 with `V_AC` normal for > 1 s,
or `AC_FAIL` = 0 with `V_AC` < 10 VAC [proposal] → `F_AC_SENSE`; no calls.

**Hold-up** (one 12 F EDLC, lead ruling; `V_SUP`, `CELL_NTC`):

| `holdup` | Condition | Effect |
|---|---|---|
| `charging` | `V_SUP` below ready (2.5 V charge target, v7 §3.1; ready threshold [Gate 2]) | None; calls are never delayed. Not ready after 30 min (M17) → A7 `F_HOLDUP_CHARGE` |
| `ready` | `V_SUP` at ready | — |
| `degraded` | Charge-time capacitance estimate `C_est` < **7.0 F** (v7) | A7 `F_HOLDUP_DEGRADED`. Only ride-through and the last gasp are at risk |
| `hot` | `CELL_NTC` above the limit [Gate 2] | Firmware asserts `CHG_INH`; A7 `F_CELL_HOT` |
| `fault` | `CELL_OV` (hardware latch opened the cell) | A7 `F_CELL_OV` |

### 2.5 OTA

| `ota` | Meaning |
|---|---|
| `idle` | — |
| `downloading(pct)` | Writing to the inactive slot through flash slots (§1.2) |
| `ready_wait_idle` | Verified; waiting for no-pending-demand idle |
| `restarting` | All calls off; rebooting |
| `verifying` | New image running, self-test not yet passed (§5.5) |
| `rolled_back(ver)` | Previous image restored; A8 |

- Download is allowed in `ok` and `dc_injected`.
- **Restart only at no-pending-demand idle:** every channel `NOT_CALLING`, no
  demand pending (frost and fan overrun included), no commissioning step in
  progress, `w1_external = none`.
- No download or restart in `low`, `lost`, `shutdown`, `safe_mode` or with an
  INSTALLER-class fault latched, except safe-mode recovery by the installer.
- AC loss during a download abandons it; the partial image is never
  bootable. AC loss during `verifying` rolls back at the next boot (A8).
- Every boot, including after an update, applies all min-off timers (§3.8).

### 2.6 Off, frost floor and safe mode

Temperatures are stored and computed in °C at 0.1 °C. Setpoints are shown in
the device unit, converted for display only: whole °F, or 0.5 °C steps.

**Frost settings** are `frost_enabled` and `FROST_SP`.

- **Default:** enabled, `FROST_SP` = **5.0 °C / 41 °F** at both sites
  [req F9].
- **Who:** only an **admin** or the **installer** (§2.7). A user (guest)
  cannot change or disable frost protection, on the device or from HA.
- **Floor:** `FROST_SP_MIN` = **5.0 °C / 41 °F**, a fixed constant. It no
  longer derives from a backstop threshold (there is none). It is
  **provisional until bench TH3** measures the room-air reading of the
  built-in sensor at low temperature (review #4 F7 carry-over). The screen,
  HA and the API all use this one value.
- **Range:** 5.0 °C ≤ `FROST_SP` ≤ 12.0 °C. Values outside are refused, never
  clamped. API: `rejected_below_floor` (< 5.0 °C) and
  `rejected_out_of_range` (> 12.0 °C).
- **°F:** the device offers whole °F steps whose °C value is inside the
  range: **41–53 °F**. 54 °F (12.2 °C) through the API →
  `rejected_out_of_range`; 4.9 °C → `rejected_below_floor`. A stored value
  displays rounded towards the range (12.0 °C shows as 53 °F).
- **Boot check:** a persisted `FROST_SP` below the floor is used as the floor
  and raises A15. The stored value is rewritten only when an admin or the
  installer confirms.
- **Disabling** (admin or installer) turns off the firmware frost call. It
  has no effect on the external mechanical low-limit (§2.7), which is outside
  the thermostat.

| Situation | Firmware heat calls | Cool / fan calls | Shown |
|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | "Off" |
| `mode = off`, frost `armed` | only if the floor triggers (§3.6) | none | "Off · frost protection 5 °C" (or the set value) |
| frost `active` | W1 `CALLING`, `R_FROST` | cooling `HELD (R_FROST)`; G stays on in fan mode | "… calling for heat (frost protection)" + A13 |
| `w1_external = energised` | W1 not driven by firmware (already energised) | Y1 `HELD (R_W1_EXTERNAL)`; G allowed | A20 |
| `control = safe_mode`, an all-scope E-code, commissioning | **none** (firmware frost included); only `heat_on_master` per §2.3.2 | none | the E-code; "thermostat calls stopped" |
| `power` ∈ {`lost`, `shutdown`} | none (no 24 V to heat with) | none | "Power lost" / A4 |
| W1 `stuck_on`, heat wanted, no veto (§2.3.2) | W1 heat through the master (`heat_on_master`) | none | E1 + "heating continues" |

- Safe mode drives no output switch. There is no firmware frost-only path;
  the external low-limit is the cover (§5.6). The one exception is
  `heat_on_master` with W1 stuck on, only while sense is qualified and no
  veto is active (§2.3.2).
- **HA representation while Off:** `hvac_mode` stays `off`; `hvac_action` is
  `heating` while the firmware frost call runs, with the mandatory attribute
  `call_reason` ∈ {`demand`, `frost`}. `binary_sensor.<name>_frost_protection_active`
  (device class `heat`) exists on every profile with W1. A low-limit call is
  not reported as `hvac_action` (the thermostat is not calling); it is
  `binary_sensor.<name>_low_limit_calling` and A20.

### 2.7 Roles, commissioning, the low-limit

**Roles** (the only role names used):

| Role | How | May change |
|---|---|---|
| **User** (guest) | No PIN | Mode (including fan-only) and setpoint (Q-HA2; within installer limits); display and brightness (F5); acknowledge ACK-class alerts |
| **Admin** (household) | Device **admin PIN**; in HA, **HA admin users** | Everything a user can, plus the `fan` on/auto setting (F6), the temperature source (F5), frost settings, the A13 cold limit, night setback, lock options, HA pairing and the primary client, ntfy, "HA may acknowledge" |
| **Installer** | **Installer PIN**, on the device only | Wiring and commissioning (profile, terminals, delivery, `power_source`, units, dew-point configuration), re-arm of INSTALLER-class faults, frost, A13 and ntfy; can reset the admin PIN |

- Every change records role and origin (`last_change`). HA can never act as
  the installer.
- PINs are stored as salted hashes, never sent over the API or logged.

**PIN lockout.** Separate counters per PIN. After 5 consecutive wrong
entries, 30 s lockout, doubling per further wrong entry to a 15 min cap.
Counter and lockout end (op_time) are persisted. A correct entry resets the
counter. 10 consecutive failures raise **A18** (warning; ntfy per `level`),
cleared by the next correct entry. Lockout never affects control or alerts.

**PIN recovery.** The installer can reset the admin PIN. The installer PIN
is reset with the **recessed reset button** (a readable, non-strapping GPIO,
the v7 §9 reset/recovery button GPIO, reaching only the MCU), accepted only if all hold:
`power = ok`; pressed within the first 120 s after boot; held continuously
10 s. Effect: **both PINs cleared, nothing else**. The event raises **A17**
(warning, ACK). The button never touches outputs or other settings.

**Commissioning validation:**

- Direct profile needs at least one of W1/Y1. Demand profile rejects G.
- `power_source` is `c_direct` (or `dc_injected` on the bench).
- **Wiring check** (UX v10 §4.7.1; idle, every drive off, master closed,
  `AC_FAIL` = 0 for ≥ 1 s; runs at commissioning and, without the blocking, on every
  boot as part of §5.5). Results are stored as `wiring_check{at, by,
  rc, terminals[]}` and published (§7):

  | Item | Result | Meaning | Blocks finishing |
  |---|---|---|---|
  | R–C | `present{v}` | 24 VAC seen (`V_AC`) | — |
  | R–C | `low{v}` | `V_AC` < 19.2 VAC | No (warning) |
  | R–C | `absent` | `AC_FAIL` = 1 with the device on C ("R or C not connected") | **Yes** |
  | per terminal | `wire_seen` | Configured, r < 10 % (loaded) | — |
  | per terminal | `no_wire_seen` | Configured, no load seen | **Yes** (fix, or un-configure the terminal) |
  | per terminal | `wire_seen_not_set_up` | Not configured, but a load is seen ("a wire is connected to G but G is not set up") | **Yes** (configure it, or remove and insulate the wire) |
  | per terminal | `energised_idle` | Live with no drive. The §2.3.1 master check runs: `stuck_on` → E1–E3; `external` → "powered from outside" (on W1: likely the low-limit; see below) | **Yes**, except W1 `external` when the installer records "low-limit calling now" (the check repeats once it clears) |
  | per terminal | `not_present` | Not configured, nothing seen | — |

  A finished commissioning requires no blocking result. At later boots the
  same observations raise the normal faults (§5.2) or alerts, not a block.
  If the **sensed wiring changes** later (a configured terminal becomes
  `no_wire_seen`, or an unconfigured one `wire_seen_not_set_up`, stable for
  10 min at idle [proposal]), firmware raises E10 kind `wiring_changed` and
  re-enters commissioning; calls on the affected channel stop (any change
  to W1/Y1 stops all calls).
- The switches themselves are proven on the first real call (`not_responding`
  detection) and by the observation check. No switch is pulsed for a test:
  a short Y1 pulse would short-cycle a compressor.

**Equipment observation check** (direct profile; prompted, can be skipped).
It drives `fan`, then cooling, then W1 heat, one at a time, while an observer
at the equipment confirms "blower only", "condenser + blower" and "furnace,
no condenser".

- Evidence per step: `on_confirmed` **and** the observer. It is the only
  check for swapped W/Y conductors at the furnace.
- Step durations 5 / 10 / 10 min defaults (installer-editable). A good
  result ends at the duration or when recorded, never before min-run.
- **Protective abort:** Stop, an unexpected observation, missing
  `on_confirmed`, any output fault, or leaving the step (explicit navigation
  or the installer session ending; not a display timeout or alert overlay)
  ends the step at once. Min-run is ignored, there is no fan overrun, and
  min-off and `CHANGEOVER` start at the stop.
- Record `commissioning.observation`: `result` ∈ {`passed`, `failed`,
  `skipped`, `not_applicable`} (demand profile), per-step evidence, `by`,
  `at` (`(boot_no, op_time)` + `date_pending` until synced).
- `commissioning_check_due` is true after a skip or a configuration change
  that voids the record, false after a pass. A skip raises **A16** (info);
  acknowledging it hides it from the main screen for 30 days. A failed check
  is **E10** kind `observation`.
- Running it on live equipment is physical work that needs Stefan's
  authorization for the identified site, revision and equipment.

**Mechanical low-limit** (rescope ruling; installer-fitted, outside the
thermostat). A low-limit thermostat wired R–W at the furnace or zone
controller closes on cold and calls heat without the thermostat.

- Firmware does not and cannot test it; the installer tests it at each site
  (installation hold, §5.6).
- With that wiring, the thermostat's W1 terminal reads live while it calls
  (lead). Firmware sees `src[W1] = external` (§2.3.1) and reports
  `w1_external = energised` and A20 kind `w1`, blocks Y1, and stores a
  **low-limit record** per event: `{start, end, duration_s, room_start_c,
  room_min_c, room_end_c}` (last 20 kept; UX v10 §8.2 item 4). It is not a
  fault.
- **Installer confirmation** (UX v10 §8.2): a commissioning step records
  `low_limit{state ∈ confirmed, not_confirmed; at; by; setting_c}`, where
  `setting_c` is the dial value the installer types. `not_confirmed` (the
  default, and after a factory reset) raises **A21** "Low-limit not
  confirmed" (warning; installer clears it by confirming). Confirmation is a
  record, not a firmware test.
- The low-limit's setting must be below `FROST_SP`, so the firmware frost
  call acts first. A `setting_c` ≥ the current `FROST_SP` is refused at entry
  (`rejected_low_limit_above_frost`); so is a later `FROST_SP` lowered to
  ≤ `setting_c`.

**Configuration change** (profile, terminals, `power_source`, board
revision) returns the device to `control = commissioning`: all calls off,
except the commanded output of an observation step. A13 (room cold) is never
suppressed by commissioning. Leaving commissioning applies the boot rules
(§3.8).

### 2.8 Furnace adapter: v2 (deferred)

The adapter is deferred to v2 [req F7]. v1 has no adapter mode, no
`c_adapter` and no adapter commissioning. So that v2 is not precluded,
L1–L3 work on logical channels (only L4 maps them to drives), `power_source`
stays an enum, and `capabilities` (§7.2) can grow an `adapter` entry.

### 2.9 Wall time (no RTC)

Wall time comes only from SNTP.

| `time` | Entry | Behaviour |
|---|---|---|
| `unknown` | Every boot | Persisted mode and setpoint kept. No night-setback transitions. HA command freshness is `transport_only` (§7.3). Logs stamped `(boot_no, op_time)` |
| `synced` | First SNTP success this boot | Valid for the rest of the boot; resync hourly; a failed resync keeps `synced` |

- Nothing safety-related uses wall time. Protection timers are monotonic and
  start at every boot.
- **op_time** (accumulated powered time, persisted at least every 10 min and
  at shutdown) measures rolling windows across reboots: 24 h escalations, the
  reboot-loop window, `Y_CYCLES`. It does not advance while dark, so windows
  are never shorter than in wall time.
- On sync: back-fill stamps from op_time; bound A4 (below); night setback
  applies the current period if nothing changed since boot, otherwise the
  manual change holds until the next transition.
- `unknown` for > 10 min after boot raises **A9** (info); it clears on sync.

**A4 outage bound:**

- While synced, every persist stores the anchor `(wall_time, op_time)`.
- A4 is raised at boot with `outage = unknown`.
- On the first sync of a boot: `outage_max = sync_wall − anchor_wall −
  (op_time_now − anchor_op_time)`, an upper bound on all dark time since the
  anchor. A4 is updated in place (`outage = bounded`, `outage_max_s`).
- Several boots without a sync: the first sync computes one bound; the
  latest A4 carries it with `combined_count: N`; each earlier one gets
  `outage = combined` and `combined_into: <latest alert id>`.
  Acknowledging the latest acknowledges those combined into it.
- No sync this boot, or no anchor ever: A4 stays `unknown`. No bound is
  invented. There is no `outage_s`; "Off for up to N min" is the only
  figure.

---

## 3. Control behaviour per profile

### 3.1 Modes

| Mode | Direct | Demand |
|---|---|---|
| Heat, Cool, Off | ✓ | ✓ |
| Fan (fan-only) | ✓ only if G is configured | — (no G) |
| Auto | not in v1 | not in v1 |

### 3.2 Direct equipment profile (Mercer Island)

v1 needs a real C conductor [req F7]. Mercer Island is assumed to have a
spare conductor (to be confirmed on site); otherwise it waits for v2.

Hysteresis, forced air [proposal]:

| Parameter | Value |
|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / T_ctrl ≥ SP + 0.2 °C |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / T_ctrl ≤ SP − 0.2 °C |

Protection timers [proposal; replace with OEM values, Q-T1]:

| Timer | Value | Applies |
|---|---|---|
| `Y_MIN_OFF` | 5 min | From Y1's restart origin (§3.7): every Y1 off, AC return, end of an outside feed, regained trust, boot |
| `Y_MIN_RUN` | 5 min | Ends on satisfaction or a user change; never delays a protective stop |
| `Y_CYCLES` | ≤ 3 starts per rolling 60 min (op_time) | Extra starts `WAITING (R_CYCLES)` |
| `W_MIN_RUN` | 4 min | As `Y_MIN_RUN` |
| `W_MIN_OFF` | 2 min | From W1's restart origin (§3.7) |
| `CHANGEOVER` | 5 min after the last W1 or Y1 off before the other starts | Both directions; in addition to `Y_MIN_OFF` |
| `BOOT_HOLD` | 60 s | All channels |
| `FAN_OVERRUN` | 0 s default, 0–300 s | G after a Y1 call ends |

The condensers may have their own anti-short-cycle delay; that is unknown
[assumption], so `Y_MIN_OFF` is mandatory and never shortened.

Fan: the furnace board runs the blower in heat [assumption, Q-T1]. G is
driven for cooling and fan-only; with heat only when the admin `fan`
setting is `on` (§2.1, §2.7; no installer "fan with heat" option). Fan-only
runs until stopped (no end time).

**Mode changes mid-call:**

- Heat→Off and Cool→Off go through `ENDING` until min-run is met.
- Heat↔Cool ends the old call via `ENDING`; the new call is `WAITING` for
  `CHANGEOVER` (and `Y_MIN_OFF` for Y1).
- Fan→Off turns G off at once. Cool→Fan: Y1 goes through `ENDING`, G stays
  on.
- Min-run applies to user changes, never to protective stops.

### 3.3 Demand-signal profile (Sun Peaks)

| Parameter | Value [proposal] |
|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / ≥ SP − 0.1 °C |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / ≤ SP + 0.1 °C |
| `D_MIN_ON` | 20 min; overridden by user Off and by any protective stop |
| `D_MIN_OFF` | 10 min, from the channel's restart origin (§3.7) |
| Heat ↔ cool changeover | 60 min, subject to the zone controller / ECO-0600 rule (Q-T3); the plant's rule wins |
| `BOOT_HOLD` | 60 s |

There are no compressor timers and no plant protection: upstream owns it
[req].

### 3.4 W1/Y1 interlock and precedence

**Firmware interlock** (in L4, checked every fast tick and before every drive
write):

1. `REQ_W1` and `REQ_Y1` are never both high. A write that would make them
   both high is refused, both are driven low, and an internal error is
   logged (E5; host-tested). `LOCKOUT_BOTH` read as 1 is `F_LOCKOUT_BOTH`
   (E5).
2. A drive for one of W1/Y1 goes high only if the other is
   `off_confirmed` (qualified sense, AC present) and its request has been
   low for ≥ `T_DEAD` = **0.8 s** (v7: switch off
   ≤ 10 µs plus ≤ 3 ms decay; the 0.8 s is `T_SETTLE` plus 5 samples to
   confirm off). `CHANGEOVER` (5 min) is much longer, so `T_DEAD` matters only
   as a backstop of the rule.
3. **Y1 is never driven while W1 is `energised_or_unknown`** (§2.3: any
   `out` other than `dead`/`open`/`not_live` under qualified sense). If W1
   becomes energised during a Y1 call (for example the low-limit closes), Y1
   stops at once as a protective stop (`R_W1_EXTERNAL`), before the §2.3.1
   check starts.
4. **W1 is never driven while Y1 is `energised_or_unknown`** (`R_OTHER_ON`,
   or `R_Y1_EXTERNAL` while `src[Y1]` = `external`).
5. If both terminals read energised together, `REQ_Y1` goes low at once;
   after `T_STUCK` every undriven live terminal goes through the §2.3.1
   master check.

The **hardware lockout** holds **both** W1 and Y1 off whenever both drives
are asserted (lead). It backs up rule 1 against a firmware fault; a
firmware bug that asserts both therefore loses heat too, which the
reboot/watchdog path and E5 then report. The lockout cannot stop an external
feed or a shorted switch; the master covers a shorted switch (§2.3.1), and
an external feed is outside the thermostat's control. Zero W1+Y1 overlap
under every single fault is no longer a requirement (rescope ruling).

**W1 stuck on in a cold house** (lead, Q-E6; review F2): heat is never
forced off solely to stop heat. `heat_on_master` closes the master over the
stuck switch while heat is wanted, under the vetoes and admission of §2.3.2.
Safe mode keeps it only while sense is qualified and no veto is active.

**Precedence** (highest first):

1. Hardware: reset, watchdog cut, AC-loss cut, the W1/Y1 lockout (both
   off).
2. `power` ∈ {`lost`, `shutdown`} → all off (§2.4).
3. `control = safe_mode` → all off, except `heat_on_master` under §2.3.2.
4. Latched and persisted faults → off with the scope of §5.2 and the
   master table (§2.3.2).
5. Protective conditions → immediate stop, min-run ignored:
   - W1 `energised_or_unknown` (Y1 only, rule 3);
   - dew-point inhibit (§4);
   - invalid T_ctrl (heat and cool; fan-only continues);
   - G not confirmed during cooling (§3.5);
   - configuration change, commissioning.
6. Frost floor heat demand (§3.6): overrides mode, not levels 1–5.
7. Prerequisites and timers (§3.5, §3.2–3.3).
8. User mode/setpoint (local or HA; last writer wins); night setback only
   while `time = synced`.
9. L2 demand.

### 3.5 Start prerequisites

A channel moves to `CALLING` only when all its rows hold in one full tick.
Otherwise it is `WAITING` (timer rows) or `HELD` (condition rows); the
highest failing row sets the reason.

| Prerequisite | W1 | Y1 | G | Kind | Reason |
|---|---|---|---|---|---|
| `control = normal`; `power` = `ok` (or `dc_injected`); boot self-test passed | ✓ | ✓ | ✓ | condition | `R_NOT_READY` |
| Channel configured, not `FAULTED`; no all-scope fault | ✓ | ✓ | ✓ | condition | `R_FAULT` |
| `power` ≠ `low` (`V_AC` ≥ 19.2 VAC) | ✓ | ✓ | ✓ | condition | `R_NO_AC` |
| `BOOT_HOLD` elapsed | ✓ | ✓ | ✓ | timer | `R_BOOT` |
| Own min-off elapsed from its restart origin (§3.7) | ✓ | ✓ | — | timer | `R_MIN_OFF` |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer | `R_CHANGEOVER` |
| Other of W1/Y1 `off_confirmed` (qualified), drive low ≥ `T_DEAD` | ✓ | ✓ | — | condition | `R_OTHER_ON` |
| `master` = `closed` and `sense` = `qualified` (§2.3.2) | ✓ | ✓ | ✓ | condition | `R_CHECKING` (check, admission or proof; transient) / `R_FAULT` |
| W1 `off_confirmed` (not live from any source; `w1_external = none`) | — | ✓ | — | condition | `R_W1_EXTERNAL` |
| Y1 not `external`: `off_confirmed(Y1)` for ≥ 300 ms | ✓ | — | — | condition | `R_Y1_EXTERNAL` |
| `Y_CYCLES` not exceeded | — | ✓ (direct) | — | timer | `R_CYCLES` |
| Valid T_ctrl: `fresh` or `stale` (frost: any valid frost-eligible source) | ✓ | ✓ | — | condition | `R_NO_TEMP` |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition | `R_DP_RISK` / `R_DP_INPUT` |
| Direct + G: `out[G]` = `live`, qualified, ≥ 1 s **since the later of G's request and G's last restart event** (§3.7; F7) | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |

**G then Y1** (direct, G configured):

1. With every other Y1 prerequisite met, drive G. Y1 is `WAITING
   (R_FAN_FIRST)`, ≤ 2 s.
2. When `out[G]` has been `live` under qualified sense for ≥ 1 s, request
   Y1 at the next fast tick. A dip (`no_ac`), unqualified sense or a reset
   restarts the 1 s; a G prerequisite met before a restart never carries
   over.
3. If G goes `not_responding`: E3, cooling `HELD (R_FAN_FAULT)`; W1 stays available.
4. If `out[G]` stops being `live` during a Y1 call (other than `no_ac`,
   where hardware has already opened Y1): protective stop of Y1 (min-run
   ignored), then E3 per §5.2.
5. **G `FAULTED` but live** (F7): with G `stuck_on`, `external` or
   `unrequested`, the fan is powered, so cooling **starts** on that fan
   (G is not requested). If G is `FAULTED` and not live, cooling is
   `HELD (R_FAN_FAULT)`.
6. End of call: Y1 off first, then G after `FAN_OVERRUN`.

### 3.6 Frost floor transitions

- `frost = armed` when enabled and W1 is configured. Input: the minimum of
  the valid frost-eligible sources (§6.4). Hysteresis ±0.5 °C.
- **armed → active** when T_frost ≤ `FROST_SP` − 0.5 °C:
  - mode heat: nothing beyond the existing heat demand;
  - mode off or fan: W1 demand `R_FROST`, subject to §3.5;
  - mode cool with Y1 calling: Y1 through `ENDING` (min-run honoured), then
    `CHANGEOVER`, then W1; cooling `HELD (R_FROST)` until frost clears. The
    demand profile's 60 min changeover applies unless Q-T3 sets otherwise.
- **active → armed** when T_frost ≥ `FROST_SP` + 0.5 °C and `W_MIN_RUN` /
  `D_MIN_ON` is met.
- **No valid frost-eligible source:** frost cannot act; A1 (§5.6 applies).
- **A13 cold limit** `A13_LIMIT`: default **7.0 °C / 45 °F** (same as HA's
  `T_COLD`, §7.5); admin or installer; range 5.0–15.0 °C [proposal]. Raised
  when T_frost < `A13_LIMIT` for ≥ 5 min or while frost is active; cleared
  at ≥ `A13_LIMIT` + 1.0 °C with frost not active. Evaluated in every mode,
  frost enabled or not, never suppressed by commissioning or a fault.
  Published in `capabilities` as `a13_limit_c`. Provisional until TH3
  (review #4 F7).
- The **firmware** floor never drives W1 in safe mode (it still counts as
  heat wanted for `heat_on_master`, §2.3.2), in `lost`/`shutdown`,
  with an all-scope fault, or with W1 `FAULTED`. A Y1 or G fault blocks only
  that channel. The external low-limit is independent of all of these, except
  that it needs 24 VAC and an intact W path at the furnace.

### 3.7 Restart matrix (reboot, power loss, untrustworthy state)

- Every drive is low through reset and boot (GPIO default, pull-downs,
  `ARM` = 0 and `GAP` = 1 at power-on). Nothing is driven before
  `BOOT_HOLD`, the self-test (§5.5) and the master admission (§2.3.2).
- **Rule** (review F3): a channel's min-off and `CHANGEOVER` origin is its
  **latest plausible actual dropout**. Firmware moves `origin[ch]` to "now"
  at every sense poll at which the channel is not `off_confirmed` under
  qualified sense, and at each event below. A command timestamp is not
  evidence that equipment stopped; no persisted timestamp ever shortens an
  origin (there is no RTC).

| Event | Origin (Y1; W1 and G alike) | `R_MIN_OFF` cause |
|---|---|---|
| Commanded or protective drop | First qualified `off_confirmed` after the drop (≈ `T_SETTLE` + 5 samples) | `call_end` / `protective_stop` |
| Dip: `AC_FAIL` with the device up (`GAP` set) | **AC return** (`AC_FAIL` clear); `CLR_GAP` only after min-off from it | `power_dip` |
| Shutdown or `HOLD_TRIP` with the device still up | AC return | `power_dip` |
| Any reset (POR, WDO, brown-out, panic, OTA, user) | **Boot** | `boot` |
| Outside Y1 feed ends | First qualified `off_confirmed` of `TS_Y1` (seen to fall) | `fault` |
| Y1 untrustworthy: sense unqualified, `between`, `unknown`, `ambiguous`, E5/E6 | When trust returns with Y1 `off_confirmed` | `fault` |
| Installer clears a stuck-on | First qualified `off_confirmed` after the clear | `fault` |
| Contactor dropout on a notch that does not set `AC_FAIL` | **Not detectable** (held, below) | — |

- **Stale demand is re-evaluated, never resumed.** After any event above,
  L2 recomputes demand from the current T_ctrl, mode and frost state at the
  next full tick. No persisted `CALLING`, `ENDING`, overrun or min-run
  obligation carries over a restart.
- **G prerequisite:** reset by every event above (§3.5); a G that was live
  before a dip or reset must be seen `live` again for 1 s.
- **Held until OEM or site dropout data exists** (direct profile, cooling):
  a supply notch shorter than `T_NOTCH_MAX` (prov; power v7.2 bounds the
  longest sag that may not set `AC_FAIL`) can drop the condenser contactor
  and let it re-pick at once. The thermostat cannot see that restart. Until
  the contactor's dropout time and the condenser's own anti-short-cycle are
  known (Q-T1; bench P3/P5 with the site contactor), **direct-profile
  cooling is an installation hold** (lead/Stefan, §5.6). The demand profile
  is not held: the plant owns compressor protection.
- Persisted: mode, setpoints, source selection, alerts, reset reasons,
  power history and the wall-time anchor, boot counter, op_time, cycle
  counters, latched faults with scope and re-arm counts (including the
  §2.3.2 master-gate faults), frost settings, the commissioning record, the
  A20 log, dip counters. Never call states or timer origins as evidence.
- **Reboot loop:** ≥ 3 unplanned resets within 30 min of op_time → A12. An
  unconfirmed OTA image is rolled back; if the loop continues on the
  rolled-back image, safe mode (E9). Resets after AC loss do not count.

### 3.8 Boot rules summary

`BOOT_HOLD` (60 s) → boot self-test (§5.5) → master admission (§2.3.2:
persisted-fault gate, pre-close read, Y1 min-off gate, proof) → wiring
check observations → first drive on re-evaluated demand. Min-off timers run
from boot and dominate (`Y_MIN_OFF` 5 min, `D_MIN_OFF` 10 min).

---

## 4. Dew-point backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point [req].
The backstop is a second line, and **this spec does not promise that it will
not trip at Sun Peaks**: with a fixed commissioned surface bound it can trip
on humid days the valve handles, and it trips whenever its inputs are too
old. The thermostat cannot guarantee that no surface condenses; the mixing
valve remains the site's protection.

### 4.1 Inputs and maximum ages

| Input | Source | `DP_MAX_AGE` [proposal] |
|---|---|---|
| Air T and RH, raw, from the **same** sensor and read | Built-in SHT4x | 2 min (3 missed 30 s reads) |
| | BLE sensor flagged "humidity source" | 6 min (2 missed 2 min reads) |
| Surface bound T_surf, measured | Wired probe (HD-4) / BLE probe | 2 min / 6 min |
| Surface bound T_surf, commissioned | Installer value + record (value, basis, who, date) | No age; invalid without the record |

The dew point uses raw T and RH (self-heating moves both together and
barely changes it; bench check).

**Stated assumption:** humidity at the chosen sensor represents the air at the
cooled surfaces of the zone. Main-floor humidity is not surface-specific.

### 4.2 Margin, hysteresis, enable

`T_dp = Magnus(T_raw, RH_raw)`, a = 17.62, b = 243.12 °C; `margin = T_surf −
T_dp` (≈ 0.26 °C per %RH at 25 °C, 60 % RH [derived]).

| Parameter | Value [proposal] |
|---|---|
| Inhibit | margin < 2.0 °C |
| Release | margin ≥ 3.0 °C continuously for 15 min |
| Enable | Demand profile with radiant cooling: on by default; installer may disable (logged). Direct/forced air: off and hidden |

### 4.3 Missing or old inputs

Any input past `DP_MAX_AGE`, faulted or missing → cooling `HELD
(R_DP_INPUT)`, alert A11. Margin inhibit → `HELD (R_DP_RISK)`, A10. Neither
can be overridden from the UI or HA. Heating is never affected, and the
backstop never adds demand.

---

## 5. Faults and responses

### 5.1 Classes

| Class | Response | Re-arm |
|---|---|---|
| **untrustworthy** | Every drive low; master per §2.3.2 (open, except W1 `heat_on_master` where no veto applies); all channels `FAULTED` | ACK or INSTALLER per code |
| **channel** | That channel `FAULTED`; others continue within §3.4 | ACK; the 3rd in 7 days of op_time → INSTALLER |
| **degraded** | Control continues with a limitation (named per code) | AUTO when the cause clears |
| **none** | No control effect | AUTO or ACK per code |

Control class (above) and UX severity (`alarm` / `warning` / `info`,
UX v10 §4.14.3; drives the icon, the sound and the ntfy level) are separate
columns in §5.3.

- **ACK:** a user (or HA, if an admin enabled HA acknowledge) acknowledges;
  firmware re-checks the cause before re-arming. **INSTALLER:** the
  installer PIN, one fault per service-menu item.
- A re-arm never shortens a timer: min-off runs from the fault's stop.
- **Safe mode** (E9) is entered on: E8; a reboot loop that persists after
  rollback (A12); a second untrustworthy fault within 24 h of op_time.
  Everything off, master open except `heat_on_master` under §2.3.2; UI and
  HA work; only the installer leaves it.

### 5.2 Output faults from terminal sense

v7 fault names (§6 FM-rows) map to v12 codes:

| Detection | Response | v7 name → code |
|---|---|---|
| **No output:** requested, `ARM`, master closed, `AC_FAIL` = 0, r < 10 % for ≥ `T_STUCK` after settle (or `V_DRV_PG` low) | Request low; channel `FAULTED`; min-off from now. For G during cooling, Y1 stops first (§3.5) | `F_NO_OUTPUT_x` → E1/E2/E3 `not_responding` (channel) |
| `TS_RHSW` not `live` with `REQ_M` and `ARM` high, `AC_FAIL` = 0, after settle (in operation or at the proof close) | Master failed open | `F_MASTER_OPEN` → E7 `stuck_open` (untrustworthy) |
| **Live while not requested** (qualified, ≥ `T_STUCK`) | §2.3.1 discrimination (`T_CHECK` = 0.8 s) | → next rows |
| … drops with the master **proven** open | `stuck_on`, **persisted**. Master per §2.3.2: Y1 row 3 (no reclose until the installer clears; W1 lost too); W1 row 4 (`heat_on_master` only); **G: master re-closed, W1/Y1 available** (lead) | `F_STUCK_ON_x` → E1/E2/E3 `stuck_on` (W1, Y1 untrustworthy; G channel; INSTALLER) |
| … master **not** proven open (`TS_RHSW` ≥ 75 %) or sense lost during the check | `ambiguous`: handled as `stuck_on` (persisted). Not attributed to outside power | `F_STUCK_ON_x` kind `ambiguous`; with `TS_RHSW` > 85 % also `F_MASTER_SHORT` |
| **Proof close** finds a terminal newly `live` (§2.3.2 admission step 5) | Master reopened at once; unknown short found; energised ≤ ≈ 1.0 s | `F_STUCK_ON_x` (persisted) |
| … W1 stays live, master proven open | Outside power on W1, expected to be the low-limit. Master re-closed; cooling held | `LOW_LIMIT_CALLING` → A20 (info; warning if T_ctrl > 10 °C for 10 min [proposal]) |
| … Y1 stays live, master proven open | Outside feed on the compressor. Master re-closed; W1 blocked while Y1 is not `off_confirmed`; G available (Q-E8) | `F_EXT_ENERGISED_Y1` → E2 `ext_energised` (alarm, INSTALLER) |
| … G stays live, master proven open | Outside feed on the fan (check deferred until no W1/Y1 call; `F_G_UNREQUESTED` meanwhile). Master re-closed; G `FAULTED` | `F_EXT_ENERGISED_G` → E3 `ext_energised` (channel, INSTALLER) |
| **Daily master test:** once per 24 h of op_time at a no-call moment, `REQ_M` = 0 for 1 s; `TS_RHSW` must fall < 75 % | Outputs still work; the master can no longer cut a shorted switch | `F_MASTER_SHORT` → E7 `stuck_closed` (degraded) |
| `LOCKOUT_BOTH` = 1; request read-back ≠ command; a channel `between` for 10 s at idle; `TS_RHSW` in 75–85 % after settle; status byte unreadable. (A terminal live with the master proven open is **outside power**, not E5) | All requests low, master open | `F_LOCKOUT_BOTH`, `F_SENSE_HW` → E5 (untrustworthy; ACK, INSTALLER after 3 in 7 days) |
| Configured terminal r 20–75 % at idle, master closed | Channel `FAULTED` | `F_OPEN_x` → E1/E2/E3 `open` (channel) |
| Sensed wiring changed (§2.7) | Affected channel stops (W1/Y1: all) | E10 `wiring_changed` |

**What firmware cannot do here:**

- An outside feed keeps its terminal live whatever firmware does.
- A shorted switch with a master that also failed closed (double fault)
  reads as outside power; the daily test finds the master (E7) within 24 h.
  Until then W1 stuck on means uncontrolled heat (furnace high-limit relied
  on), Y1 stuck on means the compressor runs (condenser protections relied
  on).
- An open wire during a call is not visible (v7 §5.7); A14 is the cover.
- Detection: onset to master open ≈ 1.2 s, to a result ≈ 2.0 s (§2.3).
  The worst single-fault W1 + Y1 overlap is ≈ 1.2 s (Y1 is dropped at the
  start of the check). It is not a hardware bound.
- An unknown Q_Y short at boot or AC return is energised once, ≤ ≈ 1.0 s,
  at the proof close, after Y1's min-off (§2.3.2).

### 5.3 Alert and error codes (renumbered in v12)

`alert{alert_id, rev, code, kind?, class, severity, raised_at, cleared_at?,
acked, ack_role?, report ∈ {not_sent, sent, ha_acknowledged}, reported_at?,
push, pushed_at?, fields{}}` is stored in NVS (A/B with CRC) and survives
restart and power loss. `reported_at` is set only on `ha_acknowledged`
(§7.3). Timestamps are `(boot_no, op_time)` until synced, then back-filled.
hw-ux owns the wording.

| Code | Alert | Class | Severity |
|---|---|---|---|
| A1 | No valid temperature: heat and cool calls off, fan-only continues; the firmware frost floor cannot act | degraded | warning |
| A2 | Built-in sensor fault | degraded | warning |
| A3 | BLE sensor lost | degraded | warning |
| A4 | Power lost; `lost_at`; `outage` ∈ {`exact` (device stayed up; `outage_s`), `bounded`, `unknown`, `combined`} (§2.4, §2.9) | none | warning |
| A5 | 24 V interrupted. Every dip during a call is **logged** (`last_dip`, `dips_24h`); A5 is **shown and pushed only when > 3 dips in 24 h** of op_time (F10). AUTO: clears when the 24 h count is ≤ 3 | none | warning |
| A6 | 24 V low (`V_AC` < 19.2 VAC): new calls refused | degraded | warning |
| A7 | Hold-up, kind `F_HOLDUP_CHARGE` / `F_HOLDUP_DEGRADED` / `F_CELL_HOT` / `F_CELL_OV`: a power cut may not be reported until power returns | none | info |
| A8 | Update rolled back | none | info |
| A9 | Clock not set: schedule paused | degraded | info |
| A10 | Dew point: cooling held (margin) | degraded | warning |
| A11 | Dew point: input too old or missing | degraded | warning |
| A12 | Repeated restarts; carries `last_reset` | degraded → safe mode | warning |
| A13 | Room cold: T_frost < `A13_LIMIT` (default 7 °C / 45 °F) for ≥ 5 min, or the frost floor active | none | **alarm** |
| A14 | Call not effective, kind `heat` ("Heat call not warming the room") or `cool` ("Cooling call not cooling the room"); §5.4 | none | warning |
| A15 | Frost setpoint raised to the minimum | none | info |
| A16 | Equipment check not done; ack hides it for 30 days | none | info |
| A17 | PINs reset with the reset button; ACK | none | warning |
| A18 | Repeated wrong PIN entries (10 in a row) | none | warning |
| A19 | Push notifications failing (ntfy) | none | info |
| A20 | `LOW_LIMIT_CALLING`: "Low-limit calling for heat" (W1 live with the master open; cooling held). The thermostat does not know whether the furnace runs. Carries `since`, `room_c` | degraded | info (warning when warm, §5.2) |
| A21 | Low-limit not confirmed by the installer (§2.7) | none | warning |
| E1 / E2 / E3 | W1 / Y1 / G output fault, kind `stuck_on` (`F_STUCK_ON_x`, persisted; W1/Y1 untrustworthy, G channel; fields §2.3.1), `ambiguous` (as `stuck_on`; attribution impossible), `not_responding` (`F_NO_OUTPUT_x`, channel), `open` (`F_OPEN_x`, channel), `ext_energised` (`F_EXT_ENERGISED_Y1/G`; Y1 and G only), `unrequested` (`F_G_UNREQUESTED`, G only, until the deferred check) | per kind | alarm |
| E4 | Watchdog/ARM fault, kind `F_WDT_SELFTEST` (boot test failed) or `F_ARM_STUCK`: `ARM` is refused, untrustworthy, alarm. Kind `F_WDT_LATCH` (latch stuck or misread, FM29): reset cause may be misreported; no control effect, warning | per kind | per kind |
| E5 | Drive or sense hardware fault (`F_SENSE_HW`, `F_LOCKOUT_BOTH`, read-back mismatch) | untrustworthy | alarm |
| E6 | 24 V detector fault (`F_AC_SENSE`, `F_HOLD_TIMER`) | untrustworthy | alarm |
| E7 | Master switch fault, kind `stuck_open` (`F_MASTER_OPEN`, untrustworthy) / `stuck_closed` (`F_MASTER_SHORT`, degraded) | per kind | alarm |
| E8 | Installer configuration invalid | untrustworthy → safe mode | alarm |
| E9 | Safe mode | untrustworthy | alarm |
| E10 | Commissioning / wiring, kind ∈ {`absent` (R–C), `no_wire_seen`, `wire_seen_not_set_up`, `energised_idle`, `wiring_changed`, `observation`} | untrustworthy | alarm |

**Re-arm per code** (F9; §5.1 classes):

| Code | Re-arm |
|---|---|
| A5 | AUTO (count ≤ 3 in 24 h) |
| E1–E3 | `stuck_on`, `ambiguous`, `ext_energised`: INSTALLER (the clear is also the §2.3.2 master-gate clear). `not_responding`, `open`: ACK (3rd in 7 days → INSTALLER). `unrequested`: AUTO when refined or cleared |
| E4 | `F_WDT_SELFTEST`, `F_ARM_STUCK`: INSTALLER. `F_WDT_LATCH`: ACK |
| E5 | ACK; 3rd in 7 days → INSTALLER |
| E6 | INSTALLER |
| E7 | `stuck_open`, `stuck_closed`: INSTALLER |
| E8, E9 | INSTALLER |
| E10 | INSTALLER (finishing the wiring or equipment check clears it) |

Every E-code screen and HA alert follows the §2.3 wording: "all outputs
off" only if every configured terminal is `off_confirmed`; otherwise
"thermostat calls stopped" and the terminals not confirmed off.

**Old (v11.1) → new map** (for UX and HA):

| v11.1 | v12 | | v11.1 | v12 |
|---|---|---|---|---|
| A10 | A1 | | E10 master relay | E7 (master switch) |
| A11 / A12 | A2 / A3 | | E11 sequencing | retired |
| A21 | A4 | | E12 / E13 / E14 | E1 / E2 / E3 (`short`, `welded` → `stuck_on`; `no_response` → `not_responding`; `open` kept) |
| A72 | A5 | | E15 / E16 | E5 |
| A73 (`low`; `brownout` retired) | A6 | | E17 overcurrent | retired (unless v7 adds a current sense) |
| A23 | A7 | | E18, E19 | retired |
| A24 | retired | | E20 / E21 / E22 | E8 / E9 / E10 |
| A30 / A31 | A8 / A9 | | E23 PRESENT mismatch | E10 (wiring check kinds) |
| A40 / A41 | A10 / A11 | | E24 | retired |
| A50 | A12 | | E25 PF detector | E6 |
| A60 | A13 | | E26 unattributed weld | E1–E3 `stuck_on` (attributed by the master check) |
| A61 (`heat`, `cool`) | A14 | | E27 external | A20 (W1, `LOW_LIMIT_CALLING`); E2/E3 `ext_energised` (Y1, G) |
| A62, A63, A64 (backstop) | retired | | E28 kick arbiter | retired |
| A65 / A66 / A67 / A68 / A69 | A15 / A16 / A17 / A18 / A19 | | watchdog (in E15/E16) | E4 |
| A70 / A71 (bench) | retired: `power = dc_injected`, `on_unconfirmed` | | — | — |
| A74–A76 (adapter) | retired; v2 assigns new codes | | — | — |
| — | **A20, A21 new** | | — | — |

### 5.4 Call not effective (A14)

- Kind `heat`: W1 `CALLING` (thermostat or frost) for **45 min** (forced
  air) or **6 h** (radiant) with a T_ctrl rise < 0.2 °C.
- Kind `cool`: Y1 `CALLING` for **45 min** (direct) or **6 h** (demand) with a
  T_ctrl fall < 0.2 °C.
- Alert only; the call continues. Limits are installer-adjustable within
  30 min – 12 h [proposal]. Clears when the trend reaches 0.2 °C or the call
  ends.
- This is the only check that equipment responds. It catches a locked-out
  furnace or plant, an open wire past the thermostat's terminal (not visible
  to the terminal sense when driven), and a dead compressor.

### 5.5 Persistence and boot self-test

- NVS records carry a schema version, sequence number and CRC32: installer
  A/B, admin/user A/B, alerts, counters, power history, op_time, PIN hashes
  and lockout state, ntfy secrets (encrypted, §7.6), calibration record.
  - Both user/admin copies bad → defaults (frost enabled, 5.0 °C) and an
    info entry in the log; control continues.
  - Both installer copies bad → E8, safe mode.
- Writes are debounced (30 s) and go through flash slots (§1.2). The
  shutdown sequence writes at once.
- **Boot self-test**, in order, every drive low throughout:
  1. settings valid; calibration record read (missing → built-in sensor
     `uncompensated`);
  2. request read-back: each `REQ_x` and `REQ_M` reads low; status byte
     `ARM` = 0, `GAP` = 1, `LOCKOUT_BOTH` = 0 (else E5);
  3. **fault records:** the §2.3.2 master-gate faults are read from NVS
     (unreadable → treated as a Y1 stuck-on and E8);
  4. **watchdog and `ARM` test** (review F4), non-actuating; on a boot that
     is not itself the test reset:
     1. every `REQ_x` and `REQ_M` low (read back);
     2. `CLR_WDR`, confirm `WDT_RST` = 0 (else `F_WDT_LATCH`);
     3. with `AC_FAIL` = 0 for ≥ 1 s: `ARM_SET`; confirm `ARM` = 1 and
        `V_DRV_PG` = 1, and every terminal still not `live` (else
        `F_ARM_STUCK` / E5). Nothing can be energised: every EN needs a
        `REQ`, and the master is open;
     4. persist the test flag **with "ARM was 1"**, then withhold kicks.
        WDO must reset the MCU within tWDU (≤ 1.84 s); still running 2.5 s
        after the last kick [proposal] → `F_WDT_SELFTEST`;
     5. next boot: **pass only if** flag ∧ "ARM was 1" ∧ `WDT_RST` = 1 ∧
        `ARM` = 0. That proves WDO fired **and** cleared `ARM` (high → low).
        `ARM` = 1 → `F_ARM_STUCK`. `WDT_RST` = 0 is **not** a pass,
        whatever the ESP32 reset reason says (no pass on reset reason
        alone): repeat once, then `F_WDT_SELFTEST`. v7.2 may add another
        positive attribution (`WDO_SEEN` (prov)); until then `WDT_RST` is
        required;
     6. clear the flag and `WDT_RST`. Each power-up includes one deliberate
        reset (≈ 2 s); `ARM` is refused for control until it passes;
  5. master admission (§2.3.2): `ARM_SET`, persisted-fault gate, pre-close
     read, Y1 min-off gate, proof (`TS_RHSW` `live`, else E7 `stuck_open`);
     wiring check observations (§2.7);
  6. one built-in sensor read;
  7. `BOOT_HOLD` continues; first request only after it. `CLR_GAP` only
     after `Y_MIN_OFF` (`D_MIN_OFF`) from boot.
- No boot step requests an output (the master is not a load output; the
  proof close energises a terminal only through a short, which it is there
  to find). The
  hardware lockout, `HOLD_TRIP` and the AC cut-off are not tested at boot;
  they are bench tests (§9.3).
- An OTA image is marked valid only after the self-test passes and 10 min of
  control with no untrustworthy fault. Otherwise rollback and A8.

### 5.6 Per-site response and limits

| Event | Mercer Island (direct; occupied, mild) | Sun Peaks (demand; may be unoccupied, freeze risk; 5 zones) |
|---|---|---|
| 24 V dip (< `T_C_LOST`) | Y1 off in hardware, `Y_MIN_OFF` from the AC return; W1 and G ride through; A5 after > 3 in 24 h | Same; Y1 `D_MIN_OFF` from the AC return |
| 24 V loss | All off ≤ 1.1 s (hardware ≤ 1.62 s); last gasp A4 to HA, then ntfy | Same. **No heat from anything** (the low-limit needs 24 V too). HA's offline alert (§7.5) is the only notice |
| Power returns | Boot hold, self-test, master admission (persisted faults gate it; proof after Y1 min-off), demand re-evaluated; schedule waits for sync | Same; frost armed after the boot hold |
| Firmware hang, reboot loop, safe mode, bad installer settings | Every drive cut | Same. **The external low-limit is the only heat**; HA offline/cold alerts |
| W1 stuck on | Master opens; E1 alarm, persisted. Heat wanted and no veto → `heat_on_master` (heat continues, cycled by the master, also after reset); fan and cooling unavailable | Same; zone demand cycled by the master. **The low-limit still heats** |
| Y1 stuck on (or `ambiguous`) | Master opens and stays open across resets and AC return until the installer clears E2; **no heat from the thermostat** (lead) | Same; the low-limit heats |
| Y1 fed from outside | Master closed; W1 blocked while `TS_Y1` live; fan available; E2 `ext_energised` alarm | Same; no heat demand from the thermostat while Y1 is live |
| G stuck on, or G fed from outside | **Master stays closed** (lead); fan runs; heat and cooling continue; E3 | n/a (no G) |
| Master stuck closed and a switch shorted (double fault) | Reads as outside power; daily test finds the master (E7); uncontrolled until serviced; equipment safeties relied on | Same; plant controls relied on |
| Output stuck off | That channel only; heat continues if W1 is healthy | Same |
| Low-limit calling | A20 `w1` (info); cooling held; low-limit record | Same; A13 almost certainly active too |
| No valid temperature | A1: heat and cool off | A1; the low-limit is the cover |
| Furnace or plant lockout | Not detectable; A14 after 45 min | A14 after 6 h; A13 |
| Wi-Fi / HA lost | Control unaffected; ntfy if internet is up | Same; HA offline alert (if HA and the uplink are up) |
| NTP unreachable | Last setpoint kept; no schedule; A9 | Same |

**What the thermostat cannot guarantee:**

1. **Heating** without 24 VAC, with W1 `not_responding`, with Y1 stuck on
   or fed from outside, with the master failed, in safe mode, during a hang, or with the furnace or plant locked out. Then
   only the external low-limit heats, and only with 24 VAC and an intact W
   path at the furnace or zone controller.
2. **Switching off** an externally fed terminal, or a shorted switch when the
   master has also failed closed. The ≤ 2.0 s cut applies to thermostat-fed
   calls with R live only. An unknown Q_Y short is energised once, ≤ ≈ 1 s,
   at the first proof close after a reset or AC return. The master cuts R to the thermostat's own
   switches only. Equipment safeties are relied on.
3. **Zero W1+Y1 overlap** under every fault: firmware interlock plus the
   hardware lockout cover firmware and drive faults, not a shorted switch or
   an external feed (detected in ≈ 1 s).
4. **Alerting** when it has no power, Wi-Fi or uplink. A dead thermostat
   cannot send ntfy (review #4 F7). The HA offline alert (§7.5) is the cover,
   and it depends on HA, the site uplink and a notification path.
5. That any equipment runs. Terminal sense shows the thermostat's terminal.
6. That the low-limit works. Firmware sees it only if wired as in §2.7, and
   only when it calls.
7. That a person was told. `ha_acknowledged` means HA processed the alert;
   ntfy `accepted` means the server took it.
8. That all outputs off is thermally safe at an unoccupied cold site.
9. Wall time after an outage until SNTP succeeds.

**Installation holds** (site-specific; review #4 F7 carry-over; lead / Stefan):

- **Every site:** the mechanical low-limit fitted at the furnace or zone
  controller, set below the thermostat's frost setpoint, and **tested at
  the site** (chill or adjust it, confirm heat starts) with the result
  recorded in the device (`low_limit = confirmed`, §2.7; A21 until then).
  Its contacts are rated for 24 VAC at low current (Gate 2 part).
- **Sun Peaks** (unoccupied winter): in addition, the HA offline and
  cold-room alerts (§7.5) configured per zone with an independent sensor, a
  named responder and a notification path; the zone controller's manual R–W
  switch documented; one spare thermostat recommended. Frost and room-air
  thresholds are provisional until bench TH3.
- **Mercer Island:** occupied and mild; the low-limit is required by the
  ruling, the monitoring is optional. **Direct-profile cooling is held**
  until the condenser contactor's notch dropout and anti-short-cycle are
  known (§3.7; Q-T1, bench P3/P5).

---

## 6. BLE room sensors

Shelly BLU H&T (BTHome, nominal ≈ 1 advert per minute). The limits are
coexistence and self-heating (§1.4), not energy.

### 6.1 Per-sensor state machine

| State | Behaviour |
|---|---|
| `ACQUIRING` | At pairing or boot: one scan (≤ 3 min, serves every sensor) until 2 adverts with distinct packet ids give period P and phase |
| `TRACKING` | One window per read interval R = 2 min at the predicted time; 2 s nominal, widening to ≤ 4 s with drift; P re-estimated as the median of the last 8 intervals |
| `MISSING` | Up to 2 retries in the same cycle at +P, each ≤ 4 s, within the duty cap |
| `REACQUIRING` | After 3 consecutive missed cycles: one wide scan of P + 10 s (≈ 70 s) serving all sensors; ≤ 1 per 30 min per device |
| `LOST` | Backoff 10 min doubling to a 60 min cap |

If keeping a window ≤ 4 s needs a phase uncertainty larger than the window,
the sensor goes to `MISSING` rather than opening a wider window.

### 6.2 Freshness targets (bench B-tests; to measure, not claims)

Fresh-read fraction ≥ 98 % of cycles per sensor in range; `FALLBACK` ≤ 1 per
week per sensor; BLE duty ≤ 10 % of any rolling hour.

### 6.3 Thresholds (display and control; the dew point uses §4.1)

| Threshold | BLE (R = 2 min) | Built-in |
|---|---|---|
| `STALE` (amber) | > 5 min | > 90 s |
| `FALLBACK` (not used for control) | > 9 min | > 2 min, 3 I²C errors, or out of range |
| Lost alert | > 30 min (A3) | at `FALLBACK` (A2) |

### 6.4 Packets, selection, fallback

- Packets are deduplicated by BTHome packet id and pass range and
  rate-of-change checks. Encrypted BTHome is supported (Q-B2). Identity is
  the MAC address (stability checked on the bench).
- The control set is averaged over sources below `FALLBACK`. A membership
  change is blended over 10 min, except for frost and the dew point.
- Fallback order: control set → backup BLE → built-in → A1.
- **Frost-eligible sources:** every valid source (control set, backup BLE,
  built-in). T_frost is their minimum.

---

## 7. Home Assistant and ntfy

### 7.1 Method (decided: Stefan, 2026-12-10)

A **custom integration installed through HACS**, talking to the thermostat
on the LAN by **local push over a WebSocket** (the hass-macon pattern:
zeroconf discovery, a pairing code on the device, a token, a pinned
self-signed identity). No MQTT broker. The device controls fully without
Wi-Fi, the integration or HA [req F6]; nothing in control waits on the API.
With C power, Wi-Fi is not energy-limited and the device stays reachable.

### 7.2 Local API (Gate 1 shape; field names are a proposal, semantics are requirements)

**Discovery and transport.** A zeroconf service with `device_id`, API major
and firmware version in TXT records; manual host entry too. One HTTPS
listener with a per-device self-signed identity generated at first boot; the
integration pins it at pairing and refuses a change (repair flow). It
serves `POST /api/pair`, `GET /api/health` (unauthenticated: `device_id` and
API versions only), the WebSocket `/api/v<major>/ws`, and the OTA upload
(token required; §2.5).

**Pairing.**

1. An admin or the installer starts pairing on the device. It shows an
   8-digit code, valid 5 min, single use.
2. The integration sends it to `POST /api/pair`; the device replies with
   `device_id`, its certificate fingerprint and a random 256-bit token. The
   device stores only a hash.
3. Each session starts `hello {token, api: "1.x", client}`; the device
   answers `welcome {session, device_id, api, fw, board_rev, profile,
   power_source, capabilities}` or closes with `auth_failed` /
   `unsupported_api`.

- 5 wrong codes lock pairing for 5 min. No pairing path avoids the screen.
- At most **2 clients** (production and test). "Forget Home Assistant"
  (admin or installer) revokes all tokens.
- The token is never shown, logged or in diagnostics.

**Versioning.** `api` is `major.minor`. Minor only adds; both sides ignore
unknown fields; an unknown command is `rejected {reason: unknown_command}`.
A major mismatch closes with `unsupported_api {supported}` and an HA repair.

**`capabilities`:** G present, dew-point backstop enabled,
BLE sensors; `frost_sp_min_c` **5.0**, `frost_sp_max_c` 12.0,
`frost_sp_min_f` / `frost_sp_max_f` **41 / 53**; `a13_limit_c`; `ntfy`
supported. v2 may add `adapter`.

**Device → client.** Every message carries `seq`, +1 per message per
session.

| Message | When | Content |
|---|---|---|
| `snapshot` | After `welcome` and on `resync` | The full §2.1 state map (mode, setpoints, `call`/`hold`/`remaining_s`, `drv`, `out`, `src`, `sense`, `power`, `holdup`, `time`, `ota`, `control`, `master`, `frost`, `w1_external`, `low_limit`, `wiring_check`, `last_reset`, `last_dip`, `commissioning_check_due`, `ntfy` status, `pin_lockout` active only, sensors and ages, dew-point block, `last_change`) and **every open or unacknowledged alert** with `report` and `push` |
| `state` | On change | Changed fields only; ≥ 1 s per field; sensor values ≥ 10 s apart |
| `alert` | Raised, updated, cleared, acknowledged | `{alert_id, rev, code, kind?, class, raised_at, cleared_at?, ack, report, push, pushed_at?, fields…}` |
| `command_result` | Every command | `{id, result, state_seq?}` |
| `heartbeat` | After 30 s with no other message | `{uptime, op_time, time, boot_no, control, ctrl_tick, w1_external}`; `ctrl_tick` is the control task's last full-tick stamp (§1.3): an integration seeing it not advance for > 30 s marks the device `problem` even though the socket is alive |

A `seq` gap or session restart makes the integration send `resync`. **The
device's state always wins**: HA never shows an optimistic value.

**Client → device.** `{id, op, args, session, issued_at?}`.

| `op` | Notes |
|---|---|
| `set_mode`, `set_setpoint` | §7.3 validation and freshness |
| `set_fan` | `auto`/`on`; only when G is configured; HA admin users only (F6). Fan-only is `set_mode` (any user) |
| `ack_alert` | ACK-class only if an admin or the installer enabled HA acknowledge; group acknowledge for A4 (§2.9) |
| `set_frost` | `{enabled?, setpoint?, actor: {ha_user_id, admin}}`; **HA admin users only**; °C only; < 5.0 → `rejected_below_floor`; > 12.0 (54 °F = 12.2 °C) → `rejected_out_of_range` |
| `set_ntfy`, `test_ntfy` | HA admin users only; write-only (§7.6); `test_ntfy` ≤ 1 per 30 s |
| `set_primary` | Admin only |
| `alert_received` | HA receipt of `{alert_id, rev}`; idempotent |
| `resync` | New `snapshot` |
| `hint` | Reserved (§8); expires |

### 7.3 Availability, commands, acknowledgement

**Availability.**

| `ha_link` (device, per client) | HA sees | Bound [proposal; measure] |
|---|---|---|
| `connected` | available | Command → `state` echo ≤ 3 s p95 at DTIM 3 |
| `lost` | unavailable | The integration marks the device unavailable when the socket closes or nothing arrives for **90 s**. The device closes a silent session after 90 s |
| `never` | — | — |

- Reconnect backoff 5 s doubling to 60 s. On reconnect the device sends a
  `snapshot`; there is no other resend queue.
- **`offline` is never a value.** While `lost`, the integration shows every
  entity unavailable (§2.3 rule 3).

**Delivery is best effort; the record is durable.**

- No control, protection or persistence step waits on a send or receipt.
- Alerts with their `report` level, the A20 log, counters, power history and
  `last_change` are written to NVS **before** any transmission, whether or
  not a session exists. A failed send changes nothing except that `report`
  stays `not_sent` / `sent`.
- Every `snapshot` is **rebuilt from NVS and live state**, so a session can
  drop at any point. An alert reaches `ha_acknowledged` only from a receipt
  naming its current `rev`.

**Primary client and the on-device HA icon.** The first client paired is
primary; an admin or the installer can switch it (`set_primary` or on the
device); unpairing the primary promotes the other. The icon shows "Home
Assistant offline" after the **primary** session has been `lost` > 90 s.
Receipts from either client count; the alert records which.

**Command freshness.** No offline command is ever replayed:

1. Commands are accepted only on a live authenticated session and applied or
   rejected at once. The integration must not queue commands while the
   device is unavailable (the service call fails in HA).
2. A command naming an older `session` → `rejected_stale`.
3. With `time = synced`, `issued_at` older than 30 s or > 5 s in the future
   → `rejected_stale`. With `time = unknown`: rules 1–2 only,
   `freshness: transport_only`.
4. Validation: setpoint within the installer range, mode installed, not
   locked; setpoint ≤ 1 per 2 s (coalesced). Failures return `rejected_*`
   (`out_of_range`, `below_floor`, `not_installed`, `locked`, `rate`,
   `stale`, `unknown_command`, `not_permitted`) and the state is re-sent.
5. Local and HA changes are ordered by device receive time; last writer
   wins.
6. **Frost (admin only):** `set_frost` only with `actor.admin = true`, set
   by the integration from the calling HA user's `is_admin`. A call with no
   user context (automation, script) is refused by the integration and by
   the device (`rejected_not_permitted`). The paired token is the trust
   boundary for the assertion; `ha_user_id` is logged. HA can never change
   the floor or an installer setting.

**Acknowledgement, labelled honestly.**

| `report` | Evidence | Wording |
|---|---|---|
| `not_sent` | No session open when raised or changed | "Not reported" |
| `sent` | Written to an open session (that `rev`) | "Sent · not confirmed by Home Assistant" |
| `ha_acknowledged` | `alert_received {alert_id, rev}` for that `rev` or later | "Reported to Home Assistant at hh:mm" |

The integration sends `alert_received` only after it has written the alert
into HA (entity state and event). `ha_acknowledged` means HA processed it,
not that a person was notified.

### 7.4 Precedence, entities

- HA cannot bypass precedence levels 1–7 (§3.4), cannot change installer
  settings, and can re-arm only ACK-class faults when enabled.

| Entity | Direct (G) | Direct (no G) | Demand |
|---|---|---|---|
| `climate` modes | off, heat, cool, fan_only | off, heat, cool | off, heat, cool |
| climate `action` (from `call`, `out` and `src`; `heating` only with `on_confirmed` or `heat_on_master` with W1 `live`) with `call_reason` (`demand` / `frost`) | ✓ | no `fan` | no `fan` |
| `binary_sensor` frost protection active (device class `heat`) | ✓ | ✓ | ✓ |
| `binary_sensor` **low-limit calling** (`LOW_LIMIT_CALLING`; device class `heat`) | ✓ | ✓ | ✓ |
| Low-limit: `confirmed` state and setting, last record (diagnostic); wiring-check results; `last_reset`; `last_dip` | ✓ | ✓ | ✓ |
| Frost enabled switch and frost setpoint `number` (5.0–12.0 °C / 41–53 °F, from `capabilities`; HA admin users only) | ✓ | ✓ | ✓ |
| `binary_sensor` equipment check due; `sensor` push status (diagnostic) | ✓ | ✓ | ✓ |
| Control T, humidity, source id, age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, inhibit state | — | — | ✓ if enabled |
| Per-channel `call` + `hold` reason + `remaining_s`; `out` and `src` (diagnostic; never merged) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Problem binary sensor per alert class; alert list with `report` | ✓ | ✓ | ✓ |
| `power` (HA values `ok` / `low` / `lost` / `bench`, F8), `lost_at`, `holdup`, `time`, `ota`, `control`, `master`, API version, clients (diagnostic) | ✓ | ✓ | ✓ |
| Acknowledge button (ACK class; only if enabled) | ✓ | ✓ | ✓ |
| Connectivity, `last_seen`, RSSI, firmware, update entity | ✓ | ✓ | ✓ |
| **Integration-side** (§7.5): offline problem sensor; cold problem sensor per independent room sensor | ✓ | ✓ | ✓ |

- **HA `power` mapping** (F8): `ok` → `ok`; `low` → `low`; `dc_injected`
  → `bench`; `shutdown` → `lost` (sent with the last gasp, A4). The internal
  `lost` (≤ 1 s ride-through) is never published; a dip shows afterwards as
  `last_dip`. With no session HA shows unknown/offline, never "lost".
- Entities come from `capabilities` and the profile, never assumptions. No
  fan entity, mode, attribute or `set_fan` exists without G.
- Descriptions say "thermostat call", not equipment state.
- v11.1's frost-backstop entities, NTC sensors and relay counters are
  removed.

### 7.5 Monitoring alerts in the integration (offline, cold room)

Raised **by the integration in HA**, not by the device, so they work when the
thermostat is dead.

**Device side:** `heartbeat` (§7.2); any message counts as liveness.
`boot_no` distinguishes a reboot from a reconnect. Nothing else is needed: a
device cannot report its own death.

**Offline alert** (per thermostat):

| Item | Rule |
|---|---|
| `T_OFFLINE` | **15 min** of continuous unavailability (default; 5–120 min per thermostat) |
| Raises | `binary_sensor.<name>_offline` (problem), a repair / persistent notification with the zone and last-seen time, and an HA event for automations |
| Clears | Session back and a `snapshot` received; says how long, and whether A4 or A12 arrived |
| HA restart | Timer starts at integration start-up with `last_seen` restored |
| Independence | Independent of the thermostat; **not** of HA, the LAN or the uplink |

**Cold-room alert** (per configured independent sensor):

- The installer or an admin maps each zone to one or more independent room
  sensors, read through **HA's own entities** (e.g. BTHome via a Bluetooth
  proxy), never through the thermostat.
- `T_COLD` default **7 °C**, configurable per zone; release at `T_COLD` +
  1 °C. If the frost setpoint is at or above `T_COLD`, the options warn.
- Raises `binary_sensor.<zone>_cold`, a notification and an event. A sensor
  silent > 60 min or `unavailable` raises `<zone>_cold_sensor_lost`.
- Both alerts run on HA's clock and survive an HA restart.

**Delivery** is the site's: a named responder and a notification path (HA
companion app and/or ntfy). Nothing in the integration works when HA, the LAN
or the uplink is down. The device's ntfy push (§7.6) covers HA being down
while the device and internet are up. **A ntfy-only install has no offline
alert** unless an external heartbeat check is used.

### 7.6 Direct ntfy push (optional)

The device may push its own alerts to an ntfy server so they reach phones
when HA is down. Off by default; **best effort** (device powered, Wi-Fi,
internet, server up). UX §4.8.1 owns screens and wording.

| Field | Rule |
|---|---|
| `enabled` | Default off |
| `server` | `https://` only; certificate verified against the built-in CA bundle |
| `topic` | **Secret**, required; shown after saving only as `••••` + its last 2 characters |
| `token` | **Secret**, optional (bearer); shown only as `set` / `not set` |
| `level` | `warnings_and_faults` (default) / `faults_only` / `everything`. A13 always included |

- **Secrets** live in the encrypted NVS partition; never logged, never sent
  to HA (only `server`, the masked topic and `token_set`), never in
  diagnostics, exports or crash dumps; write-only. A button PIN reset keeps
  them; a full factory reset erases them.
- **Sending:** one push per raise and per clear at or above `level`.
  Priority: A13 and E1–E3 `stuck_on` `urgent`; other E-codes (alarm)
  `high`; warning `default`; info `low`. `level` follows the §5.3 severity column. Text: title, code, device
  name, start time; no secrets or location.
- **Rate limit:** the same code ≤ 1 per 30 min; ≤ 10 per hour, then one
  summary push at the end of the hour. `test_ntfy` does not count.
- **Never in the control path:** network task, bounded queue (16; overflow
  drops the oldest non-frost entry and counts it). Retries 30 s doubling to
  30 min for up to 24 h; queued pushes survive a restart.
- **Clock:** while `time = unknown`, pushes stay queued (`clock not set`);
  frost alerts go first after sync.
- **Warm connection** (v7 §3.3): while ntfy is enabled the device keeps one
  TLS connection to the server open (HTTP keep-alive; reconnect at most
  every 5 min [proposal]), so the last gasp needs no handshake.
- **Last gasp** (lead Q-P1): after the HA alert, one POST of A4 on the warm
  connection inside the 5.0 s budget, no retries (§2.4). If it did not go,
  A4 is pushed after AC returns or at the next boot.
- **Status:** per alert `push` ∈ {`off`, `not_sent`, `failed`, `accepted`};
  `accepted` is never shown as "delivered". Device `ntfy` ∈ {`off`, `ok`,
  `failing{reason}`}. **A19** after 1 h of failures or 5 in a row; not
  itself pushed.

ntfy cannot tell anyone that the thermostat is dead.

---

## 8. Hooks for predictive early shut-off (later)

- L2 is a replaceable pure function; `R_PREDICTIVE_STOP` is reserved.
- A predictive stop cannot shorten `D_MIN_ON` or a min-run, and cannot
  suppress frost.
- L1 publishes a filtered dT/dt with a confidence; 7 days of 5-minute history
  go to HA for model fitting.
- Hints from HA expire; no hint means non-predictive behaviour.
- The UI shows "Not calling · anticipating", never a bare idle below
  setpoint.

---

## 9. Hardware dependencies and tests

### 9.1 Hardware interface used (power v7 §9.1) and remaining needs

| Group | v7 signals | Firmware use |
|---|---|---|
| Safety outputs (10 kΩ pull-downs, non-strapping) | `WDI` (idles low; high pulse, `WDI_PULSE` (prov)), `ARM_SET`, `REQ_M`, `REQ_W1`, `REQ_Y1`, `REQ_G`, `CLR_GAP`, `RUN_HOLD`; `CLR_WDR` (clears `WDT_RST` only) | §1.3, §2.3, §2.4 |
| Other outputs | `CHG_INH`, `BL_PWM` (pull-down), `PANEL_RST` (pull-down), `TOUCH_RST` | §1.3, §2.4 |
| IRQ | `AC_FAIL` | §2.4 |
| Status bytes (two cascaded 74HC165) | byte 0: `ARM`, `AC_FAIL`, `GAP`, `HOLD_TRIP`, `PF`, `LOCKOUT_BOTH`, `CELL_OV`, `V_DRV_PG`; byte 1 bit 0: `WDT_RST` | §2.3, §2.4, §5.5 |
| ADC (≥ 10 Hz) | `V_AC`, `V_BUS`, `V_SUP`, `CELL_NTC`, `TS_W1`, `TS_Y1`, `TS_G`, `TS_RHSW` | §2.3, §2.4 |
| Button | reset/recovery GPIO (non-strapping, MCU only) | §2.7 |

Remaining needs:

| ID | Need | For |
|---|---|---|
| HD-1 | Gate 2: the open-terminal band from fitted capacitances; bench T1 confirms the 10 / 20–75 / 85 % bands | §2.3 |
| HD-2 | Gate 2: cell ready threshold on `V_SUP`, `CELL_NTC` hot limit | §2.4 |
| HD-3 | Gate 2: `WDT_RST` state after a cold start (TPS3430 start-up WDO, v7.1 S19). Firmware does not depend on it | §1.3, §5.5 |
| HD-4 | Wired surface probe (dew point), if any | §4.1 |
| HD-5 | Flash part erase/program worst case | §1.2 |
| HD-6 | Self-heating sources and TH2/TH3 bench data | §1.4, §2.6 |
| HD-7 (prov, v7.2) | `WDI` pulse polarity/width (`WDI_PULSE`) and the TPS3430 first-service window after WDO deasserts (`T_WD_FIRST`) | §1.3 |
| HD-8 (prov, v7.2) | `T_NOTCH_MAX`: the longest sag that may not set `AC_FAIL` | §3.7 |
| HD-9 (prov, v7.2) | Two-polarity terminal sense: bands, settle and sample count re-stated; can an outside-fed terminal pull an open Rh_sw above 75 % through an off switch? (If so, it reads `ambiguous`, the safe direction) | §2.3 |
| HD-10 (prov, v7.2) | Any positive WDO attribution besides `WDT_RST` (`WDO_SEEN`) | §5.5 |

### 9.2 Deterministic host tests (CI, injected clock and I/O model)

1. **State machine:** every `call[ch]` transition per profile; WAITING ↔
   HELD rules; condition reasons never carry `remaining_s`.
2. **Hysteresis:** both profiles, both directions, at the band edges.
3. **Timers:** `Y_MIN_OFF`, `Y_MIN_RUN`, `Y_CYCLES` (op_time window across a
   reboot), `W_MIN_RUN`, `W_MIN_OFF`, `CHANGEOVER`, `D_MIN_ON`, `D_MIN_OFF`,
   `BOOT_HOLD`, `FAN_OVERRUN`; min-run never delays a protective stop.
4. **Mode changes mid-call:** every pair in §3.2/§3.3.
5. **Interlock:** a property test over random command and fault sequences:
   `REQ_W1 ∧ REQ_Y1` is never commanded; `T_DEAD` respected; Y1 never
   requested while W1 is energised; a forced both-high write is refused and
   logs E5; `LOCKOUT_BOTH` = 1 → `F_LOCKOUT_BOTH`.
6. **G then Y1:** sequence, `R_FAN_FIRST`, G loss during cooling; cooling
   starts on a live `stuck_on`/`external`/`unrequested` G and is held
   (`R_FAN_FAULT`) on a dead faulted G; `fan = on` drives G through heat and
   cool calls; `set_fan` refused for non-admin and without G.
7. **Sense classification and discrimination (fault injection):** bands
   and the 5-sample / 300 ms settle rule, gap-band hold and `F_SENSE_HW`;
   `F_NO_OUTPUT_x` at `T_STUCK` ± one poll; the §2.3.1 sequence
   (`T_CHECK` = 0.8 s): drops with the master proven open → `F_STUCK_ON_x`
   with the alarm fields; `TS_RHSW` 75–85 % or > 85 % during the check, or
   sense lost mid-check → `ambiguous` (never `external`); a live terminal
   with the master proven open is never E5;
   W1 stays → `LOW_LIMIT_CALLING`/A20, master re-closed, Y1 held, info →
   warning above 10 °C after 10 min; Y1 stays → `F_EXT_ENERGISED_Y1`, master
   re-closed, W1 held `R_Y1_EXTERNAL` until 300 ms after `TS_Y1` falls, G
   allowed; G live during a W1/Y1 call → `F_G_UNREQUESTED`, check deferred
   until no call, call not interrupted; G stays → `F_EXT_ENERGISED_G`, master re-closed; `T_RECHECK` only
   with no call; daily master test → `F_MASTER_SHORT`; `F_MASTER_OPEN`;
   `F_OPEN_x` configured vs unconfigured.
8. **Stuck-on responses:** W1 with heat wanted → `heat_on_master` cycling
   with the W1 timers (state map per §2.3.2), Y1/G never requested; heat
   not wanted, or no valid T_ctrl without a frost source → master open.
   **Each veto during master-cycled heat** (AC loss, `power` ≠ `ok`,
   invalid T_ctrl, configuration change, commissioning, sense unqualified,
   Y1 not `off_confirmed`, E2/E4/E6/E7/E8/E10) opens the master at once,
   min-run ignored; safe mode keeps it only with qualified sense and no
   veto. Y1 → master open, all calls stop. **G → master never held open,
   W1/Y1 calls still run**, G never re-requested.
9. **AC loss:** `AC_FAIL` → `REQ_Y1` low, Y1 min-off and `CHANGEOVER` from
   the AC return; W1/G kept through a dip (master not opened for `no_ac`);
   `CLR_GAP` only after min-off and with `AC_FAIL` = 0; 1.0 s → ordered
   all-off ≤ 0.1 s, `RUN_HOLD`, last gasp HA then ntfy within 5.0 s;
   re-arm through the §2.3.2 admission only after 1 s clear and
   `V_AC` ≥ 19.2 VAC; `last_dip` exact; A4 `outage = exact`; A5 logs every dip
   during a call, shown/pushed only above 3 in 24 h; `R_MIN_OFF`
   `cause = power_dip`; HA `power` mapping (internal `lost` never published);
   `F_AC_SENSE`, `F_HOLD_TIMER`. Reboot: full lockouts at every boot;
   reboot loop → A12 → rollback → E9.
10. **Watchdog policy and display staleness:** no kick when a check fails,
    when a full tick is > 12 s old, or when the sense poll is stale; no
    catch-up pulse; spacing within 950–1300 ms under jittered ticks;
    `WDI` idles low and each kick is one 10–100 µs high pulse; first
    service inside `T_WD_FIRST`; boot-stage kicks only while `ARM` = 0;
    boot self-test: pass only with flag ∧ "ARM was 1" ∧ `WDT_RST` = 1 ∧
    `ARM` = 0; `WDT_RST` = 0 with a CHIP_PU reset reason **fails** (repeat
    once, then `F_WDT_SELFTEST`); `ARM` = 1 after the reset →
    `F_ARM_STUCK`; no `REQ_x` high and no terminal `live` at any step;
    alive after 2.5 s → `F_WDT_SELFTEST`; `WDT_RST` attribution for every
    combination of latch, flag, ESP32 reset reason and cold-start record,
    including latch = 1 at a cold start (no `safety_watchdog`) and a latch
    that will not clear or set (`F_WDT_LATCH`, no control effect); `BL_PWM` stays low until a frame from
    current state is drawn; `last_reset` classification.
    The display shows a call word only from a snapshot < 5 s old, else "Thermostat
    not responding"; `ctrl_tick` in `heartbeat`.
11. **Frost:** transitions in every mode; floor and range validation (4.9 °C,
    5.0 °C, 12.0 °C, 12.2 °C; 41/53/54 °F); admin-only; boot check A15;
    A13 timing and hysteresis.
12. **Dew point:** inhibit/release with hold, stale-input inhibit, profile
    enable.
13. **BLE:** acquisition, tracking with drift, misses, bounded reacquisition,
    duty cap, staleness thresholds, fallback order, blend.
14. **Persistence corruption:** each record's A/B with one or both copies
    bad; schema mismatch; power cut mid-write (simulated).
15. **HA API:** pairing (code expiry, lockout, 2-client limit), versioning,
    `seq`/resync, command freshness (session, `issued_at`, `transport_only`),
    every `rejected_*`, admin-only frost/ntfy, entity set per profile (no fan
    without G).
16. **Best-effort delivery:** alerts raised with no session, a session
    dropped mid-message, and reconnect: NVS record and `report` levels
    unaffected by network outcome; the next `snapshot` complete; `rev`
    receipts.
17. **A4 outage:** exact (dip with the device up), unknown → bounded → combined, group acknowledge,
    no anchor.
18. **ntfy:** masking, write-only, rate limits, retry/backoff, queue
    overflow, clock gating, A19.
19. **PINs:** lockout doubling persisted across reboot; A18; button recovery
    gates (no 24 V, > 120 s, release before 10 s).
20. **Wording conditions:** "all outputs off" and "calling" only per §2.3.
21. **Wiring check:** every result of §2.7 from injected TS and
    `AC_FAIL`/`V_AC` states; which results block finishing; W1
    `energised_idle` accepted as the low-limit; `wiring_changed` after 10 min
    stable at idle re-enters commissioning; low-limit record, A21 and the
    `setting_c` ≥ `FROST_SP` refusal.
22. **Master table (§2.3.2), every row and order:** cold boot with no
    faults (admission → proof → closed); **persisted Y1 `stuck_on` across a
    reset and across C/AC return** → master never closes, W1 lost, E2;
    **persisted W1 `stuck_on` across reset and AC return** → closes only
    for `heat_on_master` under the vetoes; unreadable fault record → E8;
    **unknown short at the proof** → reopened within `T_PROOF` + one poll,
    persisted; proof only after Y1's min-off; `TS_RHSW` not live at the
    proof → E7 `stuck_open`; G `stuck_on` and every `external` → closed.
23. **External attribution (false and ambiguous evidence):** outside power
    only with qualified sense and `TS_RHSW` < 75 % with the master open;
    `TS_RHSW` 75–85 %, > 85 %, unread status byte, `AC_FAIL` during the
    check or a `between` reading → `ambiguous`/fault, never `external`;
    an external Y1 never re-enables W1 until `off_confirmed` + 300 ms.
24. **Restart matrix (§3.7):** every origin row, including a dip (origin =
    AC return, not `lost_at`), the end of an outside Y1 feed (origin when
    `TS_Y1` is seen to fall), unqualified/`between`/`unknown` periods
    (origin moves while untrusted), reset (boot); a persisted or command
    timestamp never shortens an origin; stale demand re-evaluated, never
    resumed (no `ENDING`, overrun or min-run carried); the G prerequisite
    restarts after a dip, unqualified sense or reset.
25. **Evidence vs source:** `no_ac` never yields `off_confirmed` or "all
    outputs off" (W1/G ride-through, external W live); `off_confirmed`
    only with qualified sense; `out`/`src`/`drv` published separately.

### 9.3 Bench / HIL only (host tests cannot show these)

| Group | What | Needs |
|---|---|---|
| S1 | Terminal sense bands at 18–30 VAC with real loads and open terminals; `T_SETTLE`; `T_STUCK` margin (bench v8 T1) | Isolated 24 VAC, simulated loads (resistive and relay-coil), bench operator |
| S2 | Stuck-on and not-responding detection with an injected shorted / open switch, onset to master open ≤ 1.5 s; the discrimination test (bench T3, F2b deferred G check); an outside feed on each terminal, with `TS_RHSW` read during the check; master shorted (daily test) and open; **persisted shorts across reset and AC return; unknown short found at the proof close; protective stops during `heat_on_master`** (bench F1/F2/F3/F8) | Same, fault jig |
| S3 | Hardware W1/Y1 lockout with both requests forced high by a test build; `LOCKOUT_BOTH` read | Same |
| S4 | `AC_FAIL`, Y1 off at once, `GAP`, `HOLD_TRIP` and the ≤ 2.0 s cut for thermostat-fed calls with the MCU halted; dips with W1/G riding through; last-gasp energy on the 12 F cell (HA then ntfy in 5.0 s). **P4 attribution build:** a test-only image keeps kicking and suppresses its own `T_C_LOST` all-off and `REQ_M` drop, logging the status bytes at 10 Hz, so the cut is attributable to `HOLD_TRIP` (WDO high, `WDT_RST` = 0); refused by a build-time check in release images. **P3/P5:** phase and voltage edge cases, notches near `T_NOTCH_MAX` (prov), loaded-contactor dropout without `GAP`, the G prerequisite across dips, restoration with stale demand | Programmable AC source; site-type contactor |
| S5 | Watchdog (bench W3, W7, W8): halted MCU → reset, `ARM` cleared, every output and the master off; `WDI` polarity and first-service window; window limits; boot self-test shows `ARM` 1 → 0 with no terminal energised; `WDT_RST` set by WDO, cleared by `CLR_WDR`, cold-start value (bench v8.1 W8). **Frozen screen** (bench v8 W7): halt the MCU, and separately the UI task, mid-call; the panel goes dark and never shows a stale "Calling for heat" | Debugger |
| S6 | Reset, brown-out and power-up: no output pulse at any terminal | Scope on all terminals |
| S7 | Low-limit visibility: a low-limit (or switch) R–W at a simulated furnace terminal block, read as `LOW_LIMIT_CALLING` (A20) and the low-limit record (bench v8 LL1–LL2) | Simulated furnace terminals |
| TH2 / TH3 | Self-heating; built-in sensor room-air accuracy at low temperature (frost floor and A13 are provisional until TH3) | Climate chamber or cold room |
| B | BLE freshness and duty with Wi-Fi active | Shelly BLU H&T |
| HA | Real HA: entities per profile, offline and cold alerts, restart behaviour | HA test instance |

None of these has been run. Connecting real HVAC equipment (the observation
check, site low-limit test) needs Stefan's authorization per site.

---

## 10. Open questions and changes for other documents

### 10.1 Open questions

| ID | Question | For |
|---|---|---|
| Q-E5 | Where each site's low-limit senses. **Default (lead) until Stefan answers:** in the zone it protects, at its coldest spot, own cable to the furnace or zone controller. With that default a warm zone and the low-limit calling escalates A20 to warning | Stefan |
| Q-T1 | OEM timers and the furnace fan behaviour | Stefan |
| Q-T2 | Min-run on user Off | lead |
| Q-T3 | Zone/plant reversal rule at Sun Peaks | Stefan |
| Q-DP1 / Q-DP2 | Sun Peaks surface bound and representative humidity | Stefan |
| Q-B2 | BLE encryption | Stefan |
| R10 | Calibration record and bench tool for TH2/TH3 | firmware (Gate 4), bench plan |
| Q-M1 | Proof timing (§2.3.2 step 4). **Proposal:** the first master close after a reset or AC return waits for Y1's min-off, so an unknown Q_Y short can only pick up after compressor protection has run. Cost: direct heat waits 5 min instead of 2 min after boot or AC return (demand: none, `D_MIN_OFF` already applies). Alternative: close after `BOOT_HOLD` and accept one bounded (≤ ≈ 1 s) Y pickup that may short-cycle the compressor | lead |
| Q-M2 | Direct-profile cooling installation hold until notch dropout and anti-short-cycle are known (§3.7) | lead / Stefan |
| Q-W1 | v7.2: `WDI_PULSE`, `T_WD_FIRST`, `T_NOTCH_MAX`, `WDO_SEEN`, two-polarity sense bands (HD-7 to HD-10) | electronics |

- **Fan-only timer:** v12 has none (fan-only runs until stopped); adding one depends on Stefan's answer to UX Q2.

### 10.2 Conflicts with other documents (for the lead)

- `requirements.md` (line 85) still limits idle open-wire detection to "W1
  and G at idle where the sense allows; Y1 by the commissioning cooling
  test". Power §5.7 and this spec (§2.3) check **every** configured terminal
  at idle with the master closed. Requirements needs the change.

### 10.3 UX-visible changes in v13

1. Terminal state is now two fields (§2.3), never merged: `out` (voltage
   evidence: `dead`, `open`, `not_live`, `live`, `between`, `settling`,
   `no_ac`, `unknown`, `not_present`, `bench`) and `src` (inferred source:
   `none`, `thermostat`, `unrequested`, `checking`, `stuck_on`,
   `external`, `ambiguous`, `not_responding`, `unknown`). Old→new map in
   §2.3. `off_no_ac` is gone: during a power interruption nothing is shown
   as off ("power interrupted").
2. `master` gains `admitting`, `proving`, `check{reason}` and
   `closed{heat_on_master}`; new `sense` (`qualified` / `unqualified`).
3. E1–E3 kind `ambiguous` ("Output may be stuck on; cannot tell"), handled
   as stuck on. Stuck-on faults survive restarts and power cuts; a Y1 stuck
   on keeps the thermostat from heating until the installer clears it (say
   so on the E2 screen).
4. `heat_on_master` ends at once on a veto (power, sensor, Y1 live,
   installer fault); in safe mode it continues only without a veto.
5. After a reset or power return, heat may wait up to 5 min on the direct
   profile (Q-M1); `R_MIN_OFF` causes now include the end of an outside
   feed and regained trust (`fault`).
6. The ≤ 2 s cut is "thermostat calls"; it never claims to stop the
   low-limit or an outside feed.

### 10.4 UX-visible changes in v12

1. Codes renumbered (map in §5.3). Retired: every frost-backstop alert
   (A62–A64), relay/latch/kick faults (E11, E17–E19, E24, E28), bench
   A70/A71, adapter codes. A severity column (alarm / warning / info,
   per UX v10 §4.14.3) is added; A13 is the only alarm-severity A-code.
2. **A20** = `LOW_LIMIT_CALLING` ("Low-limit calling for heat"; cooling
   held), W1 only: info, warning when the room is above 10 °C for
   10 min. Y1/G fed from outside are E2/E3 kind `ext_energised`.
3. E1–E3 kinds `stuck_on` ("Output stuck on"; fields `channel`, `fault`,
   `master_open`, `confirmed_off`, `heat_on_master`, `since`),
   `not_responding`, `open` ("W1/Y1/G not connected"), `ext_energised`.
   W1 stuck on with heat wanted shows "heating continues"; **G stuck on
   leaves heat and cooling available** (fan runs), so "all equipment
   switched off" (v7 wording) applies only to Y1, and to W1 when heat is
   not wanted. An unconfigured G reads "open" and is not an error.
4. E4 watchdog/ARM, E5 drive/sense, E6 24 V detector, E7 master switch
   (`stuck_open` / `stuck_closed`), E8 config, E9 safe mode, E10
   commissioning / wiring.
5. No frost-backstop line, states or HA entities anywhere. Frost floor
   5.0 °C / 41 °F fixed (provisional until TH3); range 41–53 °F unchanged.
6. HA `power` ∈ {`ok`, `low`, `lost`, `bench`} (§7.4 mapping, F8); device
   `power` ∈ {`ok`, `low`, `lost`, `shutdown`, `dc_injected`} with
   `lost_at`, `last_dip {at, duration_s}` (exact "off for N s" when the
   device stayed up), `dips_24h`. A4 `outage` ∈ {`exact`, `bounded`,
   `unknown`, `combined`}. `holdup` ∈ {`charging`, `ready`, `degraded`, `hot`,
   `fault`}; A7 kinds per v7 names. HA never shows "dark". In a dip only
   cooling stops; heat and fan ride through up to 1 s.
7. A60 → A13 (cold limit); A61 → A14 (`heat` / `cool`).
8. HA: "low-limit calling" binary sensor; low-limit, wiring-check,
   `last_reset`, `last_dip` diagnostics; `call_reason` loses `backstop`.
9. Terminal states for display: superseded by v13 `out`/`src` (§10.3
   item 1).
10. Wiring-check results per UX v10 §4.7.1 (§2.7), with which block
    finishing (`cannot_check` dropped: every terminal can be checked).
11. Low-limit: installer confirmation record (`confirmed`, date, installer,
    setting) and A21 "Low-limit not confirmed"; per-event low-limit record.
12. Hung device: the watchdog resets the MCU and the panel goes dark until a
    fresh frame is drawn (§1.3); `last_reset{reason}`; each power-up includes
    a ≈ 2 s watchdog self-test reset before "Starting up".
13. Guests (users): mode (fan-only included), setpoint, display and
    brightness. Admin: `fan` on/auto, temperature source (F5, F6).
14. Last gasp: backlight off, no "power lost" frame (Q-UX1); A4 to HA
    first, then ntfy. No backlight cap in any call state.
15. Y1 fed from outside: E2 `ext_energised` alarm; heat shows held
    ("Cooling equipment powered from outside"), fan available.
16. `last_reset` gains `safety_watchdog` (Details for A12); E4 kind
    `F_WDT_LATCH` is a warning ("Reset-cause record unreliable").
17. G live while a heat or cool call runs: E3 `unrequested` alarm ("Fan on
    without a request"); the call continues; refined after the call.
18. §8.12 closed in v12.4: F2 (`heat_on_master` state map, §2.3.1), F3
    (`last_reset` list), F4 (`R_CHECKING`), F7 (cooling starts on a live
    faulted G), F8 (HA `power`), F9 (re-arm table, §5.3), F11 (`R_MIN_OFF`
    `cause`), F12 (A20 title), F10 (A5 shown > 3 dips/24 h).
