# Control specification (draft v0)

Status: **proposal by hw-firmware for Gate 1 delta review** (issue #1,
review findings 6, 7 and the BLE / Home Assistant part of 8). This is a
specification only. No firmware exists, nothing has been built, simulated
or measured, and no hardware or HVAC equipment has been touched.

Inputs: [requirements](requirements.md), [architecture v1](architecture.md),
[power-stealing study](power-stealing-study.md), [UX direction](ux-direction.md)
at `docs/gate1` `bdda4d4`, and the Gate 1 review on issue #1.
Target: ESP32-S3, ESP-IDF + LVGL (proposed, not final).

Tags used for every number:

- **[proposal]** a starting value chosen by firmware, with a rationale. Not a
  fact. To be confirmed by the lead/Stefan, equipment documentation or bench data.
- **[req]** from `requirements.md` (Stefan, 2026-12-10).
- **[study]** from the power-stealing study, carrying its own tag.
- **[open]** needs a decision or a fact; listed in §10.
- **[derived]** calculated in this document; the calculation is shown.

Nothing in this document claims equipment behaviour. "Call" or "demand"
means the thermostat closed its switch. Switch read-back shows the switch
state, not that a furnace, compressor, fan, pump or plant is running.

---

## 0. Scope and what this document does not decide

In scope: firmware control behaviour, protection timers, fault and recovery
rules, dew-point backstop, BLE acquisition, Home Assistant contract, tests.

Owned elsewhere and only referenced here:

- Electrical interface contract per profile, harvest, chopping, energy store,
  hardware interlock and watchdog circuit (hw-electronics, findings 1–5, 8 power).
  Where this spec needs something from hardware it is listed as a
  **hardware dependency (HD-n)** in §9.
- Screen wording and layout (hw-ux, finding 9). This spec gives the
  **reason codes** the UI may show; it does not set wording.
- Site facts and site-level protection (hw-lead / Stefan).

Not assumed:

- That switching every output off is safe for every installation. It is the
  safe *electrical* state; at an unoccupied cold site it is not a safe
  *thermal* state (§5).
- That Wi-Fi, Home Assistant or cloud is available. No control function
  depends on them.

---

## 1. Control architecture (firmware layers)

```
 sensors ──► [1 Sensing & selection] ──► T_ctrl, RH, quality, age
                                         │
 setpoints, mode ──► [2 Demand controller] (replaceable; §8 hooks)
                                         │ desired demand per channel + reason
                                         ▼
                 [3 Supervisor] timers, interlock, changeover, frost floor,
                                dew-point, faults, energy policy
                                         │ permitted outputs + reason codes
                                         ▼
                 [4 Output driver] W1 / Y1 / G, read-back, HW-watchdog service
```

Rules:

1. Layer 3 is the only path to layer 4. It can **remove** a demand at any time
   for a protective reason, **delay** a demand for a timer, and **add** heat
   demand only for the frost floor (§5.3). Layer 2 can never bypass layer 3.
2. All timers use a monotonic boot-relative clock (`esp_timer`), never wall
   time. SNTP time is only for display, logs and HA timestamps.
3. The control loop runs at a fixed period, **1 s [proposal]** (fast enough for
   timers and read-back checks, cheap in light sleep). Sensors update at their
   own rates (§6); the controller uses the latest valid value and its age.
4. The hardware watchdog (HD-1) is refreshed **only** by the control task at
   the end of a complete loop iteration in which: sensors were evaluated, the
   supervisor ran, the output command was written, and the read-back
   consistency check did not find an unexplained mismatch. No ISR, timer
   callback, LEDC/PWM peripheral or other task refreshes it. Autonomous PWM
   must not keep outputs alive (review finding 4).
5. Every permitted/blocked decision carries a **reason code** (§7.6) used by
   the UI, HA and logs, so the screen can say *why* without guessing.

---

## 2. Equipment profiles and configuration

| Item | Direct equipment (Mercer Island) | Demand signal (Sun Peaks) |
|---|---|---|
| Terminals | Rh, W1, Y1, G; no C [req] | Rh, C, W1, Y1; no G [req] |
| W1 means | Gas furnace heat call [req] | Heat demand to zone controller [req] |
| Y1 means | Condenser (heat pump used for cooling only) [req]; whether Y1 lands on the contactor or on electronics is **[open]** (review finding 1) | Radiant cooling demand to zone controller [req] |
| G | Fan, fan-only used often [req] | Not present; no fan behaviour anywhere [req] |
| Delivery | Forced air | Radiant, lag of hours [req] |
| Equipment protection by thermostat | Compressor min-off/min-run, furnace min-run, fan sequencing | None for plant (upstream owns it); demand min on/off only |
| Dew-point backstop | Disabled (not radiant) | Enabled, configurable, not expected to fire [req] |
| Power | Steal mode | C-wire mode |
| Frost floor | Enabled, low default | Enabled, installer-locked (§5.3) |

Configuration rules:

- Profile, terminals present, delivery type, power mode and units are
  **installer settings**, PIN-protected on device, not writable from HA by
  default.
- Validation at save time: Direct needs at least one of W1/Y1; Demand rejects
  G. A profile whose terminal set fails validation cannot be activated.
- Changing profile or terminals: all outputs off immediately (protective), all
  timers reset to full lockout as after boot (§4.1), dew-point state reset.
- Installer settings are stored twice (A/B records, each with schema version
  and CRC32) separately from user settings (§5.5).

---

## 3. State machines and transitions

### 3.1 Modes

| Mode | Direct | Demand |
|---|---|---|
| Heat | ✓ | ✓ |
| Cool | ✓ | ✓ |
| Fan (fan-only) | ✓ only if G configured | — (hidden: no G) |
| Off | ✓ | ✓ |
| Auto (heat/cool) | not in v1 [open, UX Q] | not in v1 |

"Off" still runs the frost floor (§5.3) unless the installer disables it.

### 3.2 Call (demand) states per channel

Each output channel (W1, Y1, G) has its own state. Names match the UX status
vocabulary where one exists.

| State | Output | Meaning |
|---|---|---|
| `IDLE` | off | No demand. |
| `WAITING` | off | Demand present, held by a timer with a known end (min-off, changeover, boot hold). |
| `PAUSED` | off | Demand present, held by a condition with no fixed end (dew-point, invalid sensor, fault, energy). |
| `CALLING` | on | Switch commanded on and read-back consistent. UI wording "Heating/Cooling" is UX's call; it means *call active*, not equipment confirmed. |
| `STOPPING` | on | Demand ended, held on by a min-run or fan-overrun timer. |
| `FAULTED` | off (or unknown if stuck) | Channel fault (§5.2). |

Transitions (all channels; timer names per profile in §3.3/§3.4):

| From | Event | To | Notes |
|---|---|---|---|
| IDLE | demand ↑, all holds clear | CALLING | |
| IDLE | demand ↑, a timer holds | WAITING | countdown = largest remaining timer |
| IDLE | demand ↑, a condition holds | PAUSED | reason code |
| WAITING | timers expire, no condition | CALLING | |
| WAITING / PAUSED | demand ↓ | IDLE | |
| PAUSED | condition clears (with its hysteresis) | WAITING or CALLING | timers re-checked |
| CALLING | demand ↓, min-run not met | STOPPING | |
| CALLING | demand ↓, min-run met | IDLE (or STOPPING for fan overrun) | |
| STOPPING | min-run met / overrun done | IDLE | |
| STOPPING | demand ↑ again | CALLING | no new cycle counted |
| CALLING / STOPPING | **protective stop** (§3.6) | PAUSED or FAULTED | immediate; min-run ignored |
| any | channel fault | FAULTED | §5.2 |

### 3.3 Direct equipment profile (Mercer Island)

**Thermostat demand (hysteresis), forced air**

| Parameter | Value | Rationale |
|---|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / T_ctrl ≥ SP + 0.2 °C [proposal] | ≈ 0.9 °F total band, typical for forced air; slightly asymmetric because the furnace board's fan-off delay adds heat after the call ends. Tune on site. |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / T_ctrl ≤ SP − 0.2 °C [proposal] | Mirror. |
| Minimum T_ctrl resolution | 0.1 °C | SHT4x and BTHome both report ≥ 0.01 °C; 0.1 °C avoids noise-driven toggles. |
| Sensor read rate during an active call | ≤ 2 min when the control source is BLE [proposal] | A 10-min read during a forced-air call can overshoot by more than the band. Energy cost must be accepted by hw-electronics (HD-4). |

**Protection timers**

| Timer | Value | Applies to | Rationale |
|---|---|---|---|
| Compressor min-off `Y_MIN_OFF` | 5 min [proposal] | Y1 after any Y1 off, and from **every boot** | Common anti-short-cycle value (also architecture v1); lets refrigerant pressures equalise. Replace with the condenser manual's value once the model is known [open]. |
| Compressor min-run `Y_MIN_RUN` | 5 min [proposal] | Y1, ends on satisfaction or user change only | Oil return and avoiding short cycles. Condenser manual [open]. |
| Compressor max cycles | 3 starts / rolling 60 min [proposal] | Y1 | Second guard against short cycling if hysteresis is set narrow. Excess → `WAITING` (cycle limit). |
| Furnace min-run `W_MIN_RUN` | 4 min [proposal] | W1, ends on satisfaction or user change only | Lets the heat exchanger get past condensing temperature; avoids ignition-only cycles. Furnace manual [open]. |
| Furnace min-off `W_MIN_OFF` | 2 min [proposal], and from every boot | W1 | Limits ignition cycles in a reboot loop and in rapid user toggling. |
| Heat ↔ cool changeover `CHANGEOVER` | 5 min [proposal] after the last W1 or Y1 off before the other may start | W1→Y1, Y1→W1 | Avoids cooling into a hot heat exchanger / blower post-purge and heat immediately after a compressor stop; additive to `Y_MIN_OFF`. Hardware interlock still enforces no overlap (HD-2). |
| Boot hold `BOOT_HOLD` | 60 s [proposal] | all channels | Sensor settling, settings load, read-back baseline, HW watchdog armed before any call. |

**Fan (G) sequencing**

The furnace board, not the thermostat, runs the blower during heat (gas
furnace "fan type: gas" behaviour [assumption; confirm with furnace board,
open]). The thermostat drives G for cooling and fan-only.

| Situation | G behaviour | Rationale |
|---|---|---|
| Fan mode | G on until mode changes (optional timer, UX Q2 [open]) | Fan-only used often [req]. |
| Cool call | G asserted at the same loop tick as Y1, or before it (`G_LEAD` = 0 s [proposal]) | Blower must run with the compressor; coil freeze risk otherwise. |
| End of cool call | G held for `FAN_OVERRUN` = 0 s default, range 0–300 s [proposal] | Many furnace boards already add a cooling fan-off delay; adding our own doubles it and re-evaporates coil moisture. Default 0 until the board is known [open]. |
| Heat call | G not asserted by default; installer option "fan with heat" for electric/air-handler systems | Gas furnace board controls blower; asserting G with W1 is unnecessary. |
| Fan mode + frost floor heat | G stays on, W1 on | Normal "fan on" with heat on a furnace. |
| Mode Fan → Cool | G stays on; Y1 after `Y_MIN_OFF` / `CHANGEOVER` | |
| Mode Cool → Fan | Y1 → `STOPPING` until `Y_MIN_RUN`, G stays on | |
| G read-back conclusively off while Y1 calling | **protective stop** of Y1, fault `F_G_OPEN` | Compressor without blower risks coil icing. Detection limits per HD-3. |

**Mode changes mid-call (direct)**

| Change | W1 | Y1 | G |
|---|---|---|---|
| Heat → Off | `STOPPING` until `W_MIN_RUN`, then off | — | unchanged (off) |
| Heat → Cool | as Heat → Off; Y1 `WAITING` for `CHANGEOVER` and `Y_MIN_OFF` | | G with Y1 when it starts |
| Heat → Fan | as Heat → Off | — | on immediately |
| Cool → Off | — | `STOPPING` until `Y_MIN_RUN`, then off | off after `FAN_OVERRUN` |
| Cool → Heat | W1 `WAITING` for `CHANGEOVER` | as Cool → Off | as Cool → Off |
| Cool → Fan | — | as Cool → Off | stays on |
| Fan → Off | — | — | off immediately (no protection need) |
| Setpoint change | demand re-evaluated; min-run/min-off still apply | | |

Min-run applies to a user change, not only to satisfaction. That is the
single rule for both screen and HA, replacing the "immediate changeover" vs
"minimum run" inconsistency noted in review finding 7. The UI shows
`STOPPING` with the remaining time. **Min-run never applies to a protective
stop** (§3.6).

### 3.4 Demand signal profile (Sun Peaks)

No compressor timers: the zone controller and ECO-0600 own pump, heat-pump
and boiler protection [req]. The thermostat's own timers exist only to avoid
pointless short demands to a slow radiant zone and to limit demand chatter
during faults or reboot loops.

| Parameter | Value | Rationale |
|---|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / T_ctrl ≥ SP − 0.1 °C [proposal] | Ends early because radiant keeps delivering heat for hours after the demand ends (overshoot). Placeholder for the predictive controller (§8). |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / T_ctrl ≤ SP + 0.1 °C [proposal] | Mirror. |
| Demand min-on `D_MIN_ON` | 20 min [proposal] | Shorter demands deliver little to a slab and only cycle the zone pump. |
| Demand min-off `D_MIN_OFF` | 10 min [proposal], and from every boot | Limits pump cycling, including in a reboot loop. |
| Heat ↔ cool changeover | 60 min [proposal] | Avoids asking the plant to reverse while the slab still holds the opposite energy. **Whether, when and how often the zone controller / ECO-0600 permits heat↔cool reversal is [open]** (review finding 7); the plant's own rule wins. |
| Sensor read rate | 10 min from BLE is acceptable [req]; C mode allows faster (§6) | Radiant lag ≫ read interval. |
| Boot hold | 60 s [proposal] | As direct. |

Mode changes mid-demand follow the direct table with `D_MIN_ON` in place of
min-run and no fan rows. `D_MIN_ON` is *not* equipment protection and is
therefore overridden by any user Off as well as by protective stops
[proposal; rationale: a guest pressing Off at a slow site should see the
demand end; nothing upstream is harmed]. Open for Stefan in §10.

### 3.5 Reboot and power-loss recovery

The device has no RTC battery [assumption, HD-5], so it cannot know how long
it was off. Rules:

1. Outputs are off in hardware during reset/boot (HD-1). Firmware does not
   drive any output before `BOOT_HOLD` ends.
2. **Every boot is treated as "every channel just stopped":** `Y_MIN_OFF`,
   `W_MIN_OFF`, `CHANGEOVER` (both directions) and `D_MIN_OFF` start at boot.
   This covers power loss, brown-out, watchdog reset, crash, OTA and rollback
   uniformly; no persisted timestamp is trusted to shorten a lockout.
3. Persisted (wear-levelled NVS, debounced): mode, setpoints, source selection,
   fault log, reset-reason ring (last 16), boot counter in a rolling window,
   cycle counters, `last_outputs` (which channels were on at the last
   persisted point, diagnostic only).
4. After boot hold the control loop resumes in the persisted mode with the
   persisted setpoints. Faults that are latched (§5.2) stay latched.
5. Reboot loop: ≥ 3 unplanned resets (watchdog, panic, brown-out) within
   30 min [proposal] → fault `F_REBOOT_LOOP`. If the running image is a new
   OTA image not yet confirmed, the bootloader rolls back (§5.6). If the
   loop persists on the rolled-back image, firmware is **untrustworthy** and
   enters safe mode (§5.1). The boot-time min-off timers already bound how
   often a looping device can start the compressor (≤ 1 per `Y_MIN_OFF` +
   uptime) or ignite the furnace.

### 3.6 Precedence

Highest first. A higher rule always wins; min-run timers sit below every
protective stop.

1. **Hardware**: reset/brown-out/watchdog fail-off, W1/Y1 interlock (HD-1, HD-2).
   Firmware cannot override.
2. **Untrustworthy control → safe mode**: all calls off (§5.1).
3. **Channel faults**: stuck, read-back mismatch, G-open-during-cool (§5.2).
4. **Protective conditions**: dew-point inhibit (§4), invalid control sensor
   for cooling, energy exhaustion stop (§5.4), configuration change.
5. **Frost floor** heat demand (§5.3). Can override Off/Cool/Fan mode; cannot
   override 1–4.
6. **Protection timers**: min-off, changeover, boot hold, cycle limit (delay
   a start), min-run / `D_MIN_ON` / fan overrun (delay a stop).
7. **User mode and setpoint** (local or HA, last writer wins, §7.4).
8. **Demand controller** output.

---

## 4. Dew-point backstop (radiant cooling)

Purpose: stop cooling demand when a cooled surface could be below the dew
point of the room air. At Sun Peaks the mixing valve already holds supply
water above dew point using main-floor humidity [req], so this is a backstop
for other radiant sites and should not fire there.

### 4.1 Inputs

| Input | Source | Notes |
|---|---|---|
| Air T and RH | The zone's selected humidity source: built-in SHT4x or a BLE sensor flagged "humidity source" | Dew point is computed from the **same sensor's raw T and RH**. Self-heating changes a sensor's T and RH together and leaves its computed dew point roughly unchanged, so self-heating compensation must **not** be applied to T before this calculation [derived from psychrometrics; bench check in §9]. |
| Coldest surface bound T_surf | Either (a) a measured supply-water or floor-surface temperature (optional wired NTC or BLE probe; hardware [open]), or (b) a **commissioned** lower bound entered by the installer: the lowest supply/surface temperature the system can deliver | Without (a), the backstop only knows a fixed bound, not the valve's current output. |

**Assumption, stated as required by review finding 7:** the zone air's
humidity at the thermostat's sensor represents the air in contact with the
cooled surfaces of that zone. Main-floor humidity, which the Sun Peaks mixing
valve uses, is **not** surface-specific: bathrooms, entries, kitchens and
rooms with open windows can be wetter. Neither the valve nor this backstop
can verify every surface. Humidity alone cannot prove the margin.

### 4.2 Margin

```
T_dp   = Magnus(T_air_raw, RH_raw)          a = 17.62, b = 243.12 °C
margin = T_surf − T_dp
```

Sensitivity [derived]: at 25 °C / 60 % RH, T_dp ≈ 16.7 °C and
dT_dp/dRH ≈ 0.26 °C per %RH. An RH error of ±2 %RH (order of a good digital
sensor; SHT4x datasheet figure to be cited by hw-electronics, HD-6) gives
≈ ±0.5 °C in T_dp, plus about ±0.2 °C from T.

| Parameter | Value | Rationale |
|---|---|---|
| Inhibit when margin < `DP_MARGIN_ON` | 2.0 °C [proposal] | ≈ 0.7 °C sensor uncertainty + ≈ 1.3 °C allowance for spatial humidity variation and surface/bound uncertainty. Not validated; needs a qualified/commissioned bound per site. |
| Release when margin ≥ `DP_MARGIN_ON + DP_HYST` for `DP_HOLD` | hysteresis 1.0 °C, hold 15 min [proposal] | Prevents chatter; humidity changes slowly. |
| Profile enable | Demand profile with radiant cooling: on by default; Direct (forced air): off and hidden | Forced-air coil condensation is normal and drained. |

### 4.3 Stale or missing inputs

When the backstop is enabled:

- If the humidity source is stale (§6.4 thresholds), faulted, or T_surf is
  not configured / its sensor is stale → cooling demand is **inhibited**
  (`PAUSED`, reason `R_DP_INPUT_MISSING`), distinct from `R_DP_RISK`.
- The inhibit cannot be overridden by the user or HA. The installer can
  disable the backstop entirely (logged, shown in Settings and HA).
- The backstop never adds a demand and never affects heating.

Consequence for Sun Peaks: if the zone humidity sensor goes stale, cooling
stops even though the valve would have coped. With only a fixed commissioned
T_surf, a fixed bound may also fire on a humid day that the valve handles.
"Should not fire at Sun Peaks" therefore needs either a measured supply
temperature or a commissioned bound plus margin chosen with the site data.
**[open, Q-DP1/Q-DP2]**

---

## 5. Failure and recovery rules

### 5.1 Two classes of failure

| Class | Examples | Rule |
|---|---|---|
| **Control untrustworthy** | Reboot loop after rollback; settings unreadable with no valid backup; installer profile invalid; output driver self-test fails; interlock inconsistency (both W1 and Y1 read on); HW watchdog cannot be serviced; control task overrun | **Safe mode: all calls off.** Persistent fault on screen and HA (if networking still works). No heat, including no frost floor, because the firmware cannot be trusted to bound a W1 call. Recovery only by installer action or verified restart (§5.7). |
| **Only inputs, network or energy degraded** | Selected sensor stale; all BLE lost; built-in faulted but BLE valid; Wi-Fi/HA lost; Reduced/Critical energy tier | **Keep controlling** on the best valid source (§6.5); keep the frost floor; raise actionable faults; never depend on network. |

Uncontrolled W1-on is never a fallback. Whether safe mode should retain a
**minimal frost-only path** (W1 only, frost setpoint, `W_MIN_RUN`/`W_MIN_OFF`,
built-in sensor only) is a trade-off between freeze risk and trusting a
partly failed firmware **[open, Q-F3]**. Default in this spec: no.

### 5.2 Fault table

Latched faults need an acknowledgement and the condition to clear; transient
faults clear automatically with hysteresis but stay in the persisted log.

| Code | Condition | Action | Latched | Freeze impact |
|---|---|---|---|---|
| `F_SAFE_MODE` | §5.1 untrustworthy class | all calls off | yes, installer | **heat lost** |
| `F_CFG_INVALID` | installer A and B records fail CRC/validation | safe mode | yes | heat lost |
| `F_USER_CFG_RESTORED` | user settings A/B failed, defaults loaded | continue with defaults (frost floor and installer settings intact) | no (info) | none |
| `F_STUCK_ON_<ch>` | channel commanded off, read-back conclusively on for > 5 s [proposal] (HD-3) | all other channels off; keep trying off; cannot stop it | yes | depends; W1 stuck on = overheat (furnace limit protects equipment, not comfort) |
| `F_NO_RESPONSE_<ch>` | channel commanded on, read-back conclusively off for > 5 s | keep commanding (read-back may be the faulty part); report | no, but repeated → yes | heat may be lost |
| `F_READBACK_INCONCLUSIVE` | read-back cannot decide (no Rh AC, zero crossing, chop) beyond its known limits | report; no action by itself | no | — |
| `F_INTERLOCK` | W1 and Y1 both read on, or firmware attempted both | safe mode | yes | heat lost |
| `F_G_OPEN` | Y1 calling, G conclusively off | protective stop of Y1 | yes | none |
| `F_SENSOR_<src>` | a source stale/faulted (§6.4) | fall back (§6.5) | no | none if fallback exists |
| `F_NO_TEMP` | no valid temperature source | all demands `PAUSED` (heat and cool); frost floor cannot act | no | **heat lost** |
| `F_DP_INPUT` | §4.3 | cooling inhibited | no | none |
| `F_HEAT_NOT_EFFECTIVE` | heat calling for `NP_T` with T_ctrl rise < 0.2 °C [proposal]: `NP_T` = 45 min forced air, 6 h radiant | alert only; keep calling | no | **early warning** of furnace lockout, zone-controller or plant failure |
| `F_LOW_TEMP` | any frost-eligible valid source < `FROST_SP − 1 °C` for 30 min [proposal] | alert; frost floor already calling | no | alert |
| `F_ENERGY_STOP` | §5.4 | calls stopped | no, repeated → yes | **heat lost while stopped** (direct only) |
| `F_REBOOT_LOOP` | §3.5 | rollback, then safe mode | yes | heat lost |
| `F_OTA_ROLLBACK` | new image failed self-test | info | no | none |

Equipment lockouts (e.g. furnace ignition lockout, zone-controller fault,
plant fault) are **not detectable** by the thermostat; only their effect is,
via `F_HEAT_NOT_EFFECTIVE` and `F_LOW_TEMP`.

All faults: shown on device using the UX error template with code (persistent
line on Home until resolved), published to HA as a problem binary sensor plus
fault code list, persisted in a 64-entry ring with boot-relative time and SNTP
time when known.

### 5.3 Frost floor (minimum heat)

- Active whenever a heat output exists and the frost floor is enabled, in
  **every mode including Off, Cool and Fan**. It adds heat demand only.
- `FROST_SP` = 7 °C (≈ 45 °F) at Sun Peaks, 5 °C at Mercer Island
  [proposal]. Rationale: margin above 0 °C at the sensor for colder exterior
  walls and plumbing; MI is mild and occupied.
- Hysteresis ±0.5 °C; uses the profile's own timers (`W_MIN_RUN`/`D_MIN_ON` etc.).
- Input: the **minimum** of all valid sources flagged *frost-eligible*
  (installer flag per sensor; a sensor placed outdoors or in a fridge must
  not be eligible). Protects the coldest monitored room.
- Installer setting at Sun Peaks: guests and HA cannot disable or lower it
  below the installer minimum [proposal].
- Needs at least one valid temperature. With `F_NO_TEMP` it cannot act. An
  independent coarse temperature element on the board (separate from the
  SHT4x) would let it act in that case **[open, HD-7]**.

### 5.4 Energy exhaustion (steal mode only)

Depends on hw-electronics' energy model (review findings 2–3); firmware side:

- Power manager sheds screen, Wi-Fi and BLE before control, per UX tiers.
- If stored energy falls to the **control reserve** (threshold from HD-4),
  firmware performs a protective stop of all calls (min-run ignored), records
  `F_ENERGY_STOP`, persists state, and waits in the Floor tier. It resumes
  only above a restart threshold with hysteresis, then all boot-style
  min-off timers apply.
- This is visible and counted, never silent. Firmware never cycles cooling
  to recharge as a strategy (review finding 2). If more than 2 energy stops
  occur in 24 h [proposal], the fault latches.
- At Sun Peaks (C mode) this does not apply; loss of C is a power loss.

### 5.5 Persistence corruption

- NVS records: installer (A/B), user (A/B), runtime counters, fault log. Each
  record has schema version, sequence number and CRC32. Writes alternate A/B;
  read picks the newest valid.
- Setpoint/mode writes are debounced (30 s of no change [proposal]) to limit
  flash wear from HA automations.
- User settings both invalid → defaults, `F_USER_CFG_RESTORED`, control
  continues (installer profile and frost floor are separate). Installer
  settings both invalid → `F_CFG_INVALID`, safe mode: without a valid
  profile firmware cannot know what Y1 drives.
- Schema migration on OTA is forward-only and tested; the old image after
  rollback must read records written by the new one or ignore them safely.

### 5.6 Updates and rollback

- ESP-IDF A/B OTA with app rollback. The restart step happens only when all
  channels are `IDLE` (no demand at all, including frost floor) and, in steal
  mode, in energy tier Normal with the store reserve hw-electronics sets
  [study; review finding 3]. Download may proceed during a call if energy allows.
- New image is marked valid only after self-test: settings loaded and
  validated, built-in sensor read, output driver read-back baseline sane,
  control loop ran 10 min [proposal] without watchdog or fault in the
  untrustworthy class. Otherwise reboot → rollback → `F_OTA_ROLLBACK`.
- After any OTA reboot, boot rules §3.5 apply (full lockout).

### 5.7 Return to service

| From | Requirement |
|---|---|
| Transient fault | Condition clears with its hysteresis; logged. |
| Latched channel fault | Condition clears **and** user/installer acknowledges on device or via an HA button that the installer enabled. |
| Safe mode | Installer action on device (service menu) or a power cycle followed by a clean boot. A second safe-mode entry within 24 h requires on-device installer action. |
| After acknowledgement | All boot timers apply as if rebooted. |

### 5.8 Per-site failure response

| Event | Mercer Island (direct, steal, occupied, mild) | Sun Peaks (demand, C, may be unoccupied, freeze risk) |
|---|---|---|
| Thermostat power loss / long outage | Outputs off (HW). Nothing the thermostat can do or report. | Same. **Freeze risk unmanaged by the thermostat.** |
| Power returns | Boot hold, full lockout, resume persisted mode. | Same; frost floor resumes after boot hold. |
| Repeated reboot | Rollback, then safe mode (no heat). | Same. **Freeze risk.** |
| Bad/default user settings | Defaults, frost floor on, fault. | Same; installer frost setting preserved. |
| Bad installer settings | Safe mode. | Safe mode. **Freeze risk.** |
| Selected sensor stale | Fall back (§6.5). | Same. |
| No valid temperature | All demands paused; fault. | Same. **Freeze risk** unless HD-7 exists. |
| Stuck-on output | Others off; fault. | Same; a stuck W1 demand keeps the zone heating (zone controller/plant limits apply). |
| Output does not respond | Keep commanding; fault. | Same. |
| Furnace / plant lockout | Not detectable; `F_HEAT_NOT_EFFECTIVE` after 45 min. | Not detectable; `F_HEAT_NOT_EFFECTIVE` after 6 h, `F_LOW_TEMP`. |
| Wi-Fi / HA lost | Control unaffected; no remote alerts. | Same; **no remote alerts from the thermostat.** |
| Energy exhaustion | Calls stopped, resumes when recharged. | N/A (C wire). |

### 5.9 What the thermostat cannot guarantee

Stated explicitly as review finding 6 requires:

1. It cannot heat or alert while it has no power, is resetting, is in safe
   mode, or has no valid temperature.
2. It cannot confirm that the furnace, condenser, blower, zone pump, ECO-0600
   plant or boiler is running. Read-back proves only its own switch state.
3. It cannot detect equipment lockouts directly, nor freezing of pipes in
   exterior walls, crawlspaces or unheated rooms where it has no sensor.
4. It cannot deliver an alert without Wi-Fi, Home Assistant, the site
   internet link and a notification path all working. **No claim of alert
   delivery from an unpowered or disconnected thermostat.**
5. Turning all outputs off is the safe electrical state, not a safe thermal
   state at an unoccupied cold site.

**Site requirement / installation hold (flag for lead and Stefan):**
independent freeze protection and independent alerting at any unoccupied cold
site (Sun Peaks) are a **site requirement**, outside this device: for example
a plant/zone-controller frost function, a separately powered low-temperature
alarm with its own communications, and an external missing-heartbeat monitor
on the thermostat. The responsible responder and maximum notification time
must be named. Until that is in place and reviewed by a qualified person, this
spec recommends an **installation hold at Sun Peaks** **[open, Q-F1, Q-F2]**.
What is already in place there (ECO-0600 or zone-controller frost functions,
existing alarms) was requested from Stefan by the lead and is not known here.

---

## 6. BLE room sensors

Shelly BLU H&T, BTHome v2, nominal advert every ~1 min [study S5]; reading
every ~10 min is acceptable [req]. Advert period stability and hit rate under
Wi-Fi coexistence are **not documented** and must be measured (HD-8).

### 6.1 Per-sensor state machine

```
UNPAIRED ─pair─► ACQUIRING ─2 adverts, period estimated─► TRACKING
                     ▲                                       │ window miss
                     │                                       ▼
                 REACQUIRING ◄── k missed read cycles ── MISSING
                     │ budget exhausted
                     ▼
                   LOST (backoff, periodic retry)
```

| State | Behaviour |
|---|---|
| `ACQUIRING` | At pairing or boot: scan until two adverts with distinct BTHome packet ids are heard, giving period P and phase. Bounded by `ACQ_MAX` = 3 min [proposal]. One scan serves all sensors being acquired. |
| `TRACKING` | Every read interval R, open one window centred on the predicted advert time. Window half-width w = 1 s + drift allowance (1 % of time since last hit, capped at 5 s) [proposal]. Each hit re-estimates P (median of last 8 intervals) and phase. |
| `MISSING` | On a miss, retry at the next predicted advert (P later) with w doubled, up to 2 retries in the same read cycle. A cycle is "missed" if all fail. |
| `REACQUIRING` | After `k` = 2 consecutive missed cycles: one wide scan of P + 10 s, which listens for all sensors at once. |
| `LOST` | If reacquisition fails, retry with exponential backoff 10 → 20 → 40 → 60 min cap [proposal], subject to the energy budget. |

### 6.2 Bounded reacquisition (energy)

[derived] One wide scan of ~70 s at 93 mA × 3.3 V [study S1] ≈ 21 J,
about 40 % of the ~52.5 J usable that the review computed for the proposed
10 F store (review finding 3). Therefore, in steal mode:

- All scanning passes through an **admission check** against a BLE energy
  allowance per rolling hour, `E_BLE_MAX`, set by hw-electronics from the
  energy model (HD-4). Wide scans are refused when the allowance or the
  energy tier does not permit them.
- Tier rules: Normal — tracking + reacquisition within allowance; Reduced —
  tracking only, reacquisition at most 1 per hour; Critical/Floor — no BLE;
  control uses the built-in sensor.
- Reacquisition is shared: one wide scan updates every sensor.
- C mode: continuous or high-duty scanning allowed; R may be 1 min.

### 6.3 Packet handling

- Identity by MAC address [assumption that Shelly BLU uses a stable address;
  verify, HD-8]. BTHome encryption (AES-CCM bind key) supported and
  recommended so neighbours cannot spoof a sensor at a rental.
- Dedupe by BTHome packet id. Reject values outside −30…60 °C, 0…100 %RH,
  or a jump > 3 °C between consecutive reads at R = 10 min [proposal].
- Battery level reported; low battery → info fault.

### 6.4 Staleness thresholds

Measured from the last accepted reading, per source. Values align with the UX
draft (§4.10) and are proposals.

| Threshold | BLE (R = 10 min) | Built-in SHT4x |
|---|---|---|
| Expected refresh | 10 min (2 min during a forced-air call) | 30 s C mode / 60 s steal [proposal] |
| `STALE` (shown amber) | > 25 min | > 3 min |
| `FALLBACK` (not used for control) | > 45 min | > 5 min, or 3 consecutive I²C errors, or out of range |
| `LOST` fault (actionable) | > 2 h | immediately on `FALLBACK` |

Targets for review (must be confirmed by bench measurement HD-8):
in steal mode, ≥ 95 % of 10-min read cycles produce a fresh reading per
sensor, and no sensor in range reaches `FALLBACK` more than once a week.

### 6.5 Selection, averaging and fallback

- User selects a control set: one sensor, or several averaged (built-in may
  be included). Average uses only sources below `FALLBACK`.
- When the set's membership changes (a sensor drops out or returns), T_ctrl
  would step. To avoid a spurious call, the controller blends from old to new
  value over 10 min [proposal]; the frost floor and dew-point backstop use
  unblended values.
- Fallback order: control set → installer-designated backup BLE sensors →
  built-in (marked lower confidence: self-heating compensated) → `F_NO_TEMP`.
- The screen and HA always show the source actually used and its age.

---

## 7. Home Assistant contract

### 7.1 Principles

- HA is optional. Control, timers, frost floor, dew-point and faults never
  wait for HA. HA cannot bypass anything in §3.6 levels 1–6.
- The device is the source of truth. HA displays device-reported state; no
  optimistic state in HA.
- Commands are applied only if received **while connected**, never replayed
  after a disconnect.

### 7.2 Availability while the device sleeps

| Device condition | HA sees | How |
|---|---|---|
| Wi-Fi associated with auto light-sleep (normal, steal or C) | **available**; command latency ≲ 1–2 s at DTIM 3 [estimate, to measure] | Connection kept alive; light sleep is not "offline". |
| Radio shed deliberately by power manager (Reduced/Critical tier) | **unavailable** with a published reason `power_saving` and an expected-back hint, sent *before* shedding when energy allows | Distinguishes deliberate shedding from loss (review finding 8). |
| Connection lost (AP loss, crash, power loss) | **unavailable** after the keepalive/LWT timeout | Last-will (MQTT) or connection drop (API). |
| Reconnect | Device publishes full state first, then subscribes to commands | Device state wins after any gap. |

Reconnect backoff: steal mode capped at ≥ 5 min [study]; C mode capped at
60 s [proposal]. Each reconnect publishes state as one batch to save energy.

### 7.3 Command expiry and rejection

- Command topics are **not retained**; HA's MQTT `retain` defaults to false
  and must stay false; the device connects with a **clean session** so the
  broker queues nothing while it is away; and any retained message found on a
  command topic is ignored and cleared by the device [HA MQTT climate docs,
  `retain` and `message_expiry_interval` options, accessed 2026-12-10].
- If MQTT 5 is available, HA's `message_expiry_interval` is set to 30 s
  [proposal] as a second guard [same source]. Whether both sites' brokers run
  MQTT 5 is [open].
- Validation: setpoint within user limits and installer limits; mode must
  exist in this profile (`fan_only` rejected without G); installer settings
  rejected unless the installer enabled HA access. Rejected → device
  republishes its unchanged state (HA snaps back) and publishes an event with
  the reason (`rejected_out_of_range`, `rejected_not_installed`,
  `rejected_locked`).
- Accepted but held (timers, dew-point, faults) → state shows the new mode/
  setpoint and the `WAITING`/`PAUSED` reason; it is not a rejection.
- Rate limit: commands beyond 10 / min [proposal] are rejected
  (`rejected_rate`); persistence is debounced (§5.5).

### 7.4 Local control precedence

- Last writer wins, ordered by device receive time. Every change is
  attributed (`local`, `ha`, `frost`, `installer`) and the screen shows
  remote changes as such (UX attribution).
- While the screen is in an active touch session, a remote change is still
  applied but highlighted on screen [proposal]; locking HA out is an installer
  option per setting, for guests at a rental [open, UX Q9].
- Protection, frost floor and dew-point outrank both local and HA.

### 7.5 Entities per profile

| Entity | Direct (G) | Direct (no G) | Demand |
|---|---|---|---|
| `climate` with `modes` | off, heat, cool, fan_only | off, heat, cool | off, heat, cool |
| climate `action` | off / idle / heating / cooling / fan — means **call active**, documented as such | same without fan | off / idle / heating / cooling |
| Control temperature, humidity, control source, source age | ✓ | ✓ | ✓ |
| Built-in T/RH (diagnostic), each BLE sensor T/RH/battery/age | ✓ | ✓ | ✓ |
| Dew point, dew-point margin, `dew-point pause` binary sensor | — | — | ✓ if backstop enabled |
| Call binary sensors W1, Y1 | ✓ | ✓ | ✓ |
| Call binary sensor G, fan timer | ✓ | — | — |
| Channel state + reason code (`WAITING 3 min`, `PAUSED dew_point`) | ✓ | ✓ | ✓ |
| Protection timer remaining | ✓ | ✓ | ✓ (demand timers) |
| Problem binary sensor, fault code list, acknowledge button (if enabled) | ✓ | ✓ | ✓ |
| Frost setpoint (read-only unless installer allows) | ✓ | ✓ | ✓ |
| Power mode, energy tier, store voltage (diagnostic) | ✓ (steal) | ✓ | C mode only |
| Heartbeat (`last_seen`), Wi-Fi RSSI, firmware version, update | ✓ | ✓ | ✓ |

No fan entity, fan mode or fan attribute exists anywhere without G. No
`fan_modes` (auto/on during heat/cool) in v1 unless Stefan wants fan-with-call
(UX Q2) [open].

### 7.6 Reason codes (shared by UI, HA and logs)

`R_IDLE`, `R_MIN_OFF`, `R_MIN_RUN`, `R_CHANGEOVER`, `R_BOOT_HOLD`,
`R_CYCLE_LIMIT`, `R_FAN_OVERRUN`, `R_D_MIN_ON`, `R_D_MIN_OFF`, `R_DP_RISK`,
`R_DP_INPUT_MISSING`, `R_NO_TEMP`, `R_FROST`, `R_ENERGY_STOP`, `R_FAULT_<code>`,
`R_SAFE_MODE`, `R_PREDICTIVE_STOP` (reserved, §8). hw-ux maps these to words.

### 7.7 Integration method comparison

| Criterion | ESPHome native API | MQTT discovery | Custom HA integration |
|---|---|---|---|
| Device firmware | ESPHome firmware, or reimplementing its API in ESP-IDF [assumption: no stable third-party spec; not verified this session] | `esp-mqtt` in ESP-IDF; plain JSON | Any protocol we design |
| Fits ESP-IDF + LVGL plan | Only by switching framework to ESPHome (a scope/architecture change) | Yes | Yes |
| Extra infrastructure | None (HA connects to device) | MQTT broker at each site [open: present at MI and Sun Peaks?] | None |
| Availability semantics | Connection-based | Availability topic + LWT + explicit `power_saving` reason; broker keeps last state | Fully custom |
| Stale command risk | Low: commands only on a live connection | Low **if** non-retained commands, clean session, optional MQTT 5 expiry (§7.3) | Our design |
| Energy while associated in light sleep | TCP keepalive from HA [assumption] | TCP keepalive to broker, interval set by device | Our design |
| "Call active" vs "running" semantics | Climate action as defined by ESPHome | Climate `action` plus our own binary sensors/attributes | Exact |
| Effort / maintenance | Low if all-ESPHome; high otherwise | Low–medium | High (Python integration tracking HA releases) |
| Works without HA (other tools, logging) | No | Yes (any MQTT client) | No |

**Recommendation [proposal]:** MQTT discovery with the rules in §7.2–7.3,
because it fits the ESP-IDF + LVGL architecture, survives device sleep with a
broker-held last state and explicit availability reasons, and needs no HA-side
code. Conditional on a broker being available at both sites. Reconsider
ESPHome only if the lead changes the firmware framework to ESPHome for other
reasons. Custom integration: not for v1.

---

## 8. Hooks for predictive early shut-off (later, not v1)

Requirement: radiant zones need predictive early shut-off later; the v1
structure must allow it [req].

1. **Controller interface** (layer 2) is a pure function, replaceable without
   touching the supervisor:
   `decide(setpoints, mode, T_ctrl, dT/dt, source_quality, time_in_state,
   history, optional_hints) → {demand per channel, reason}`.
   v1 implements `HysteresisController`. Later `PredictiveController` may end a
   heat demand early with `R_PREDICTIVE_STOP` when predicted overshoot exceeds
   a threshold.
2. **Supervisor rules still apply:** predictive stop cannot shorten `D_MIN_ON`
   or a direct-profile min-run and cannot suppress the frost floor.
3. **Estimator:** layer 1 publishes a filtered `dT/dt` (e.g. regression over
   the last 30–60 min [proposal]) with a confidence value; unused in v1 except
   for `F_HEAT_NOT_EFFECTIVE`.
4. **History:** a ring buffer of 7 days [proposal] of {T_ctrl, RH, demand per
   channel, reason, source} at 5-min resolution in RAM/flash, and the same
   data published to HA so a model can be fitted off-device. Optional hints
   (outdoor temperature from HA, occupancy) are inputs with expiry; a missing
   hint must leave the controller in its non-predictive behaviour.
5. **UX honesty:** a predictive stop is a distinct state (`Idle · anticipating`)
   so the UI never shows "Idle" with no reason below setpoint (UX §4.15).

---

## 9. Hardware dependencies and test plan

### 9.1 Hardware dependencies (owned by hw-electronics)

| ID | Firmware needs |
|---|---|
| HD-1 | Outputs off in hardware during reset, boot, brown-out, sleep without drive and watchdog timeout; HW watchdog refresh pin with timing limits; firmware must be able to read the watchdog state. |
| HD-2 | W1/Y1 hardware interlock with break-before-make; firmware-visible interlock fault signal if feasible. |
| HD-3 | Read-back: what it can and cannot decide (on/off/inconclusive) across AC phase, load type and chopping; settling time. Defines when `F_STUCK_ON`/`F_NO_RESPONSE` may be raised. |
| HD-4 | Energy model: tier thresholds, control reserve, restart hysteresis, `E_BLE_MAX`, cost of faster BLE reads during a call. |
| HD-5 | RTC: confirm none is battery-backed (this spec assumes none). |
| HD-6 | Humidity sensor accuracy and self-heating at the sensor tab (cite datasheet). |
| HD-7 | Optional independent coarse temperature element for frost floor when the main sensors fail. |
| HD-8 | Bench measurement: Shelly advert period/jitter over 24 h, MAC stability, hit rate of tracked windows with Wi-Fi associated. |

### 9.2 Deterministic host tests (CI, no hardware)

Control core (layers 1–3) is written as plain C with an injected clock,
sensor feed and output/read-back model, and built for the host.

1. **Transition matrix**: every row of §3.2 and every mode-change row of §3.3
   and §3.4, per profile, with expected outputs and reason codes at each tick.
2. **Timers**: min-off, min-run, changeover, cycle limit, fan lead/overrun,
   `D_MIN_ON`/`D_MIN_OFF` boundaries (t−1 s, t, t+1 s).
3. **Hysteresis**: noise around both thresholds causes no extra transitions;
   sensor membership change blending (§6.5).
4. **Reboot recovery**: reboot at every point of a cycle (in each channel
   state) → all lockouts restart from boot; persisted mode/setpoints restored;
   reboot loop → rollback request → safe mode.
5. **Precedence**: each protective stop during `CALLING` and `STOPPING`
   ignores min-run; frost floor overrides Off/Cool/Fan but not faults; HA
   cannot bypass levels 1–6.
6. **Fault injection**: stuck-on and no-response read-back per channel, read-
   back inconclusive, G open during cool, interlock inconsistency, I²C errors,
   out-of-range and jumping sensor values, all BLE lost, `F_NO_TEMP`, energy
   stop and restart hysteresis.
7. **Dew point**: Magnus against reference table values; margin inhibit/
   release with hysteresis and hold; stale RH / missing T_surf inhibit;
   heating unaffected; disabled in direct profile.
8. **Frost floor**: minimum of eligible sources; ineligible sensor ignored;
   active in every mode; cannot be lowered from HA.
9. **Persistence**: CRC corruption of A, B, both; torn write; schema
   migration and old-image read after rollback; write debounce.
10. **BLE scheduler**: simulated advert streams with jitter, drift, missed
    adverts and long gaps; asserts state machine, window sizes, bounded
    reacquisition and energy admission.
11. **HA contract**: command validation and rejection reasons, no replay after
    reconnect (simulated broker with retained/queued commands), state-first
    resync, profile-dependent discovery payloads (no fan entities without G).
12. **Regression class**: one test per reported bug class (a "would have
    caught it" test with every fix).

### 9.3 Only target, simulator-in-the-loop, HIL or bench can show

These are **not** provable by host tests and must be reported separately:

- Outputs actually off during reset, boot transient, brown-out, light sleep
  and watchdog timeout; interlock and break-before-make timing (HD-1, HD-2).
- Watchdog not fed by autonomous PWM or a hung task (fault-inject a hang on
  target).
- Read-back accuracy and inconclusive regions on real AC loads (HD-3).
- Energy: tier transitions, control reserve, reconnect and BLE costs (HD-4).
- BLE hit rate and advert stability with Wi-Fi associated (HD-8).
- Dew-point invariance to self-heating on the real sensor tab (HD-6).
- HA availability timing, command latency in light sleep, reconnect.
- OTA rollback on real flash including power loss mid-update.
- Anything involving real equipment: furnace, condenser, blower, zone
  controller. Requires Gate 5/6 authorization; none is given here.

---

## 10. Open questions for lead / Stefan

| ID | Question | Why it matters |
|---|---|---|
| Q-F1 | What independent freeze protection and alerting exists at Sun Peaks today (ECO-0600 / zone-controller frost function, separate low-temp alarm, its power and comms)? | Decides whether an installation hold is needed (§5.9). |
| Q-F2 | Who is the responder at Sun Peaks when unoccupied, and what maximum notification time is acceptable? | Sizes heartbeat and low-temp alert timeouts. |
| Q-F3 | Should safe mode keep a minimal frost-only W1 path, or stay all-off? | Freeze risk vs trusting a partly failed firmware (§5.1). |
| Q-F4 | Frost setpoints 7 °C Sun Peaks / 5 °C Mercer Island acceptable? Installer-locked at Sun Peaks? | §5.3. |
| Q-F5 | Add an independent coarse temperature element (HD-7)? | Frost floor with all main sensors failed. |
| Q-T1 | Furnace and condenser models: manufacturer min-run/min-off, built-in anti-short-cycle timer, furnace board cooling fan-off delay, "fan with heat" needs. | Replaces §3.3 proposals. |
| Q-T2 | Is min-run on user Off/mode change acceptable (shown as "Stopping")? At Sun Peaks, should Off end demand immediately (this spec: yes)? | Single rule for screen/HA. |
| Q-T3 | Does the Sun Peaks zone controller / ECO-0600 allow heat↔cool reversal on a zone, and with what delay? Any requirement on demand min on/off? | §3.4 changeover. |
| Q-DP1 | Sun Peaks: is there a supply-water or floor temperature that can be measured, or what is the lowest supply temperature the system can deliver (for a commissioned bound)? | §4; avoids the backstop firing when the valve copes. |
| Q-DP2 | Which sensor(s) represent humidity at the cooled surfaces in each Sun Peaks zone? | §4.1 assumption. |
| Q-HA1 | Is an MQTT broker (Mosquitto add-on or other) running at both sites, MQTT 5 capable? | §7.7 recommendation. |
| Q-HA2 | Should guests be able to change mode/setpoint from HA (if exposed) and on device; which settings are HA-locked? | §7.4. |
| Q-B1 | Accept 2-min BLE reads during forced-air calls at MI (energy cost)? Or control from the built-in sensor during calls? | §3.3 overshoot vs energy. |
| Q-B2 | Will BLU sensors be paired with encryption (bind keys)? | Spoofing at a rental. |
