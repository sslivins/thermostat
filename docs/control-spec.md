# Control specification (draft v12)

Firmware control behaviour for the DIY thermostat (issue #1, Gate 1). Owner:
hw-firmware. Status: draft for the full Gate 1 review.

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

**Signal names.** Hardware signal names are provisional and marked
**(prov)** until power-architecture v7 (electronics, `docs/power7`) lands.
They will then be aligned to its §9.1. Timing values that depend on v7 are
marked **[pa7]**. Values marked [proposal] are firmware proposals with a
rationale. They are not facts.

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
            [L4 Output driver] DRV_x (prov), MASTER_EN (prov), terminal sense
                               evaluation, WDI
            [power manager] AC loss, hold-up, last gasp (§2.4)

 outside the thermostat: mechanical low-limit R–W at the furnace / zone controller
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or a prerequisite, and add
  heat demand only for the frost floor (§3.6).
- L1–L3 work on **logical channels** W1, Y1 and G. L4 maps each channel to
  its drive pin `DRV_W1`, `DRV_Y1`, `DRV_G` (prov). This keeps the v2 adapter
  possible (§2.8).
- Timers use the monotonic `esp_timer` clock, never wall time. Wall time
  (SNTP only; there is no RTC) is used for display, logs, HA command freshness
  and the optional night setback (§2.9).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler

| Activity | Period | Work |
|---|---|---|
| **Sense poll** | every **100 ms** [proposal] | Read `TSENSE_W1/Y1/G` (prov) and `AC_OK` (prov); debounce; update the output supervisor (§2.3). No output changes except a protective drop (§2.3, §2.4). |
| **Fast tick** | every **1.0 s**, re-anchored to the previous WDI edge | One timer step; the interlock check (§3.4); the full-tick age check (≤ 12 s); then one WDI kick (§1.3) |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation, L2 demand, L3 supervisor, L4 command, state-map publish |
| Event ticks | user or HA command, sensor reading, AC_OK edge, a sense mismatch | Full tick at the next fast tick (≤ 1 s); an AC_OK fall is handled at once (§2.4) |
| Built-in T/RH | 30 s [proposal] | I²C read inside a full tick |
| BLE windows | §6 | Radio |
| Wi-Fi | ESP-IDF light sleep, DTIM 3 | Self-heating (§1.4) |

- The control task is the highest-priority application task. It is the only
  writer of `DRV_x`, `MASTER_EN` and `WDI`. No ISR, peripheral (LEDC, RMT,
  MCPWM) or GPIO-matrix route drives them. A build-time check enforces it.
- The AC_OK ISR only timestamps and wakes the control task, which drops the
  drives within **≤ 50 ms** [proposal] (§2.4).
- **Flash slot.** NVS and OTA flash operations run right after a kick, one
  ≤ 4 KB erase or write per slot. The operation's worst case must leave
  ≥ 300 ms before the next kick (the flash part's maximum erase time is
  HD-8).
- Protection timers are checked every fast tick. A timer ends at most ≈ 1.1 s
  late, which is the conservative direction for min-off, min-on and
  changeover.

### 1.3 Watchdog kick policy

The watchdog IC (prov: a window watchdog such as the TPS3430, as in earlier
revisions) cuts every drive (`OUT_EN` (prov) low) when it fires. The
contract below assumes a window watchdog; **the window values are [pa7]**.

| Rule | Firmware |
|---|---|
| Who kicks | Only the control task, as the **last step of a fast tick whose checks passed**. Never a timer ISR, peripheral or other task. |
| Checks before a kick | A full tick ran within 12 s; the sense poll ran within 300 ms; L3 and L4 agree on every drive (the read-back of `DRV_x` matches the command); no internal error is pending. |
| Pulse | One pulse per tick on the edge the IC acts on. 10–100 µs, interrupts masked for the pulse. |
| Spacing | Target 1000 ms edge to edge, never earlier than the window's minimum + 30 ms. Never "catch up" with an early or doubled pulse. |
| Late | If a kick would be late, no pulse is sent and the watchdog is allowed to fire. Firmware also drops every drive and opens the master itself (second path), and turns the backlight off. |
| First kick | After the boot self-test's watchdog step (§5.5) and the first complete fast tick. |
| Firmware hang | The watchdog fires; every drive, `MASTER_EN` included, is cut in hardware [pa7]; the MCU is reset or the backlight gated (below). Boot rules apply (§3.7). |

`WDO_RD` (prov) is read every fast tick. If WDO is asserted while firmware
believes it has kicked on time, that is E4 (§5.3).

**No stale "Calling" on a hung device** (lead, UX v10 §8.2 item 7).
Electronics is asked to make a watchdog cut either reset the MCU or gate the
backlight off (`BL_EN` through `OUT_EN` or WDO, (prov)). Firmware's side:

1. **Reset variant:** at boot the backlight stays off until the first frame
   is rendered, and that frame is "Starting up" (never a cached screen).
   The reset reason is read from the ESP-IDF reset cause and the `WDO`
   latch, if any [pa7], and recorded as `last_reset {reason ∈ power_on,
   ac_loss, watchdog, panic, brownout, ota, user; at}`. A watchdog reset is
   logged, counts toward A12 and A12's Details names `safety watchdog`.
2. **Backlight-gate variant:** firmware never re-enables the backlight while
   `WDO_RD` is asserted. After the watchdog releases (if the MCU was not
   reset), firmware re-renders the whole screen from current state before
   the backlight comes back.
3. **Both variants, a UI-only hang or a control-only hang:** the display
   task shows a call word ("Calling for …", "Waiting", "Ending") only from a
   state snapshot whose control-tick stamp is < 5 s old [proposal]. An older
   snapshot replaces every call word with "Thermostat not responding" and
   hides the setpoint controls. If the control task is alive but the
   display task stalls for > 5 s (its own heartbeat to the control task),
   the control task turns the backlight off and logs it; it does not stop
   control.
4. The HA heartbeat carries the same control-tick stamp, so HA never shows
   a call from a session whose control loop has stopped.

### 1.4 Resource envelope

With C power, energy does not limit features. The binding limits are:

- **self-heating** at the built-in sensor: backlight, radio, CPU and the switch
  drivers warm the enclosure (HD-6);
- **input VA**: ≤ 4.5 VA [req], with the numbers set by power v7 [pa7];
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

v11's charge governor, backlight caps and charge inhibit are dropped (rescope
ruling item 6). If power v7 needs a backlight cap, it comes back here.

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
| `master` | `closed`, `open{reason ∈ call_end_check, stuck_check, recheck, fault, ac_loss, watchdog, boot}`, with `heat_on_master` (bool, §3.4); always fitted (required) | L4 |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` only if G is configured) | user, HA |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | `dc_injected`, `ok`, `low` (prov), `lost`, `shutdown` (§2.4), with `lost_at`, `last_dip {at, duration_s}` and `dips_24h` | power manager |
| `last_reset` | `{reason ∈ power_on, ac_loss, watchdog, panic, brownout, ota, user; at}` (§1.3) | boot |
| `holdup` | `charging`, `ready`, `degraded` (§2.4) | power manager |
| `time` | `unknown`, `synced` (§2.9) | time service |
| `frost` | `disabled`, `armed`, `active`, with `setpoint` (°C) and the floor (§2.6) | L3 |
| `w1_external` | `none`, `energised`: shorthand for `out[W1] = external` (§2.3; expected cause: the low-limit) | L4 |
| `low_limit` | `{state ∈ confirmed, not_confirmed; at?; by?; setting_c?}` (§2.7) | installer |
| `wiring_check` | per terminal result and R–C result, with `at` and `by` (§2.7) | L3 |
| `commissioning_check_due` | bool (§2.7) | L3 |
| `ntfy` | `off`, `ok`, `failing{reason}` (§7.6) | push service |
| `pin_lockout` | per PIN `{locked_until?, failures}`; device-local, never published in full | UI |
| `call[ch]` | §2.2 | L3 |
| `drv[ch]` | `0` / `1`: the drive GPIO as read back | L4 |
| `out[ch]` | §2.3 | L4 |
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
  `R_W1_EXTERNAL`, `R_NO_TEMP`, `R_DP_RISK`, `R_DP_INPUT`, `R_FROST`,
  `R_FAN_FAULT`, `R_FAN_FIRST` (transient).
- `R_NOT_READY` is never the only signal for safe mode or setup; those are
  published as `control`.

### 2.3 Output supervision from terminal sense

**Topology** (rescope ruling; master required, lead message after UX v10;
electronics to confirm in power v7):

```
R ─ MASTER ─ Rsw ─┬─ SW_W1 ─ W1      each SW_x: isolated MOSFET AC switch (e.g. TPSI3050 + MOSFETs)
                  ├─ SW_Y1 ─ Y1      sense: TSENSE_x, terminal to C (prov)
                  └─ SW_G  ─ G       master: MASTER_EN (prov), same switch type
drive:  DRV_x ─► [W1/Y1 lockout: both asserted → both off] ─► [OUT_EN: watchdog ∧ AC_OK] ─► SW_x
```

- `OUT_EN` (prov) is cut by the watchdog IC and by the AC-present detector
  (≤ 2.0 s after R/C loss) [req; pa7]. Whether it also opens the master is
  [pa7]; firmware opens it anyway (§2.4, §1.3).
- The hardware lockout holds **both** W1 and Y1 off while both drives are
  asserted. Whether that state is readable is [pa7].
- Each terminal sense reports whether the terminal is energised (24 VAC to C)
  after a filter of ≥ 1 AC cycle (prov; filter time [pa7]). Whether it can
  also see a wire (a load) at idle is per channel [pa7]; firmware publishes
  it as `sense_caps[ch]` ∈ {`live_and_wire`, `live_only`}.
- The low-limit closes R–W at the furnace or zone controller, so **W1 reads
  live while the thermostat is not calling** whenever the low-limit calls
  (lead; Q-E1 closed for the R–W-at-the-furnace wiring).

**Firmware classification** of `out[ch]` per configured channel, every sense
poll (100 ms). These are the terminal states UX v10 §8.2 item 1 asked for:

| `out[ch]` | Drive | Sense | Notes |
|---|---|---|---|
| `off_confirmed` | 0 | not live (and, with `live_and_wire`, a wire seen) | — |
| `on_confirmed` | 1 | live | Proves the switch closed and R reaches the terminal. Not that the equipment runs |
| `settling` | changed < `T_SETTLE` ago | any | `T_SETTLE` = 300 ms [proposal; pa7 filter + switch turn-on] |
| `checking` | 0 | live, not driven; master opened for the check (§2.3.1) | ≤ `T_CHECK` |
| `stuck_on` | 0 | live, and **drops when the master opens** | Own switch shorted; alarm (§5.2) |
| `external` | 0 | live, and **stays live with the master open** | Powered from outside; W1: expected (low-limit). Info (§5.2) |
| `not_responding` | 1 | not live for ≥ `T_STUCK` after settle, AC present, master closed | Fault (§5.2) |
| `open` | 0 | no wire seen at idle | Only on `live_and_wire` channels |
| `off_no_ac` | any | not live, `AC_OK` low | Not a fault (§2.4) |
| `on_unconfirmed` | 1 | — | Bench `dc_injected` only: no AC, so the sense shows nothing |
| `not_present` | — | — | Channel not configured |
| `unknown` | — | sense or drive read-back untrusted (E5) | Previous values are withdrawn, never held over |

- **`T_STUCK` = 1.0 s** [proposal, from the rescope ruling's "about 1 s"]:
  long enough for the sense filter and switch timing with margin, short
  enough that a stuck compressor switch is caught well inside any min-off.
- Terminal sense never proves that equipment runs (A14 is the only
  equipment-level check, §5.4).

#### 2.3.1 Unrequested live terminal: stuck switch or outside power

Rule (lead): on any terminal live while not driven, open the master and
re-read.

| Step | Time from the terminal going live [proposal] | Action |
|---|---|---|
| 1 | 0 → `T_STUCK` (1.0 s) | Live and not driven, continuously. A shorter blip is logged only |
| 2 | at `T_STUCK` | Every drive low (Y1 first if W1 is the live one, so cooling never overlaps). **Open the master** (`master = open{stuck_check}`); `out[ch]` = `checking` |
| 3 | + `T_MASTER_OPEN` (0.3 s, [pa7]) + `T_SETTLE` (0.3 s) | Re-read the terminal for `T_REREAD` = 0.5 s |
| 4 | ≤ `T_CHECK` = 2.1 s in total | **Drops → `stuck_on`**; **still live → `external`** |

- **`external`** (outside power): close the master again (≤ `T_CHECK` after
  step 2), so the other channels work. No fault alarm. Effects:
  - W1 external: `w1_external = energised`, cooling `HELD (R_W1_EXTERNAL)`,
    G allowed, firmware does not drive W1 (it is already live). Alert A20
    kind `w1`, **info** while the room is cold; it becomes a **warning**
    if T_ctrl > `A20_WARM` = 10 °C [proposal, UX v10 §4.14.2] continuously
    for 10 min ("Something other than this thermostat is turning on W1, and
    the room isn't cold").
  - Y1 external: W1 `HELD (R_OTHER_ON)`; A20 kind `y1`, warning.
  - G external: nothing held; A20 kind `g`, warning.
  - **Re-check:** while `external` lasts, the master is opened again and
    the terminal re-read every `T_RECHECK` = 10 min [proposal], only at a
    moment when no thermostat call is `CALLING` or `ENDING` (or after 60 min
    without one, with a G call accepted as interrupted for ≤ `T_CHECK`). A
    terminal that now drops with the master open is a switch that has failed
    since: `stuck_on`. The state ends when the terminal goes dead with the
    master closed and no drive (A20 clears, AUTO).
- **`stuck_on`** (own switch shorted): fault alarm E1/E2/E3 kind `stuck_on`
  (untrustworthy, INSTALLER). **The master stays open**, so every thermostat
  call stops, with one exception:
  - **W1 stuck in a cold house is never forced off solely to stop heat**
    (lead). If W1 is the stuck channel and heat is wanted (mode heat with a
    heat demand, or the frost floor active), the master is closed again and
    heat runs through the stuck switch; the master then opens when that heat
    demand ends (the normal off threshold, or frost released), and closes
    when it returns, honouring `W_MIN_RUN`/`W_MIN_OFF` (`D_MIN_ON`/`D_MIN_OFF`).
    This is `heat_on_master` [proposal]: the master acts as W1's switch.
    Y1 and G stay off throughout (Y1 by the interlock; G because the
    master is a shared feed and the fan would follow the heat cycling)
    [proposal; Q-E6].
  - A stuck Y1 or G is never re-energised.
- **Stuck-on alarm fields** (UX v10 §8.2 item 2): `{channel, master_fitted:
  true, master_open, confirmed_off (the terminal reads not live after the
  master opened), heat_on_master, since}`.
- If the master itself fails (the terminal stays live because the master
  did not open), the result reads as `external`. The master is checked
  separately (§5.2: E7 `stuck_closed` at its idle check), and the re-check
  above repeats.
- Two live undriven terminals at once: one master open tests both.
- **W1 and Y1 both live** (by any cause): Y1's drive goes low at once, then
  the check runs for every undriven live terminal.

**Shared layers** (one enum set for device, UI and HA; they are never merged
into one word):

| Layer | Field | Means |
|---|---|---|
| Intent | `call[ch]` | What firmware wants |
| Raw request | `drv[ch]` | What firmware drives. **Not** proof of anything at a terminal |
| Confirmed terminal | `out[ch]` | What the terminal is doing, as far as the sense shows |
| Link | `ha_link` (device) / `available`, **`offline`** (integration) | Whether HA sees current state at all |

**Wording rules** (UX owns the words; these are the conditions):

1. "Calling for …" only when `out[ch]` = `on_confirmed`. A drive alone is
   "call sent".
2. "All outputs off" only when every configured `out[ch]` is `off_confirmed`
   or `off_no_ac`. Otherwise the text says "thermostat calls stopped" and
   names the terminals that are not confirmed off.
3. `unknown` (device) and `offline` (integration) never read as off or as
   calling. The integration shows every entity unavailable when offline and
   may show last-known values only labelled with their time.

### 2.4 Power: AC loss, ride-through, last gasp

Power is C direct only, ≤ 4.5 VA [req]. A supercapacitor of about 10 F
(rescope ruling; sized by electronics) gives ride-through for the logic and
the last-gasp message. Outputs never run from it.

| `power` | Entry | Outputs | Device |
|---|---|---|---|
| `dc_injected` | Bench: logic from isolated DC (configuration flag) | `on_unconfirmed` | Normal; "Bench power" |
| `ok` | `AC_OK` (prov) high, stable ≥ `T_AC_STABLE` = 2 s [proposal] | Normal | Normal |
| `low` (prov) | V_AC below the new-call threshold (only with a V_AC sense, HD-8) | New calls refused (`R_NO_AC`); running calls continue | Normal; A6 |
| `lost` | `AC_OK` falls; `lost_at` = the edge time | **All drives low at once** (≤ 50 ms after the edge; the hardware cut-off follows ≤ 2.0 s); master opened; min-off and `CHANGEOVER` restart from `lost_at` | On the supercap; backlight off; no new flash operations or OTA restart |
| `shutdown` | `lost` for `T_COMMIT` = 1.0 s [proposal; pa7] | Off | Shutdown sequence below |

When the supply collapses the device is dark; nothing is published, and the
next boot raises A4.

**AC_OK falls (`ok` → `lost`).** The ISR timestamps the edge. The control
task then, in order:

1. drives `DRV_Y1`, `DRV_W1`, `DRV_G` low, then opens the master
   (`master = open{ac_loss}`);
2. records `lost_at` and restarts every min-off and `CHANGEOVER` origin from
   it: `Y_MIN_OFF` / `D_MIN_OFF` and `W_MIN_OFF` apply on return for every
   channel that was `CALLING` or `ENDING`;
3. returns each such `call[ch]` to its demand state (`WAITING (R_MIN_OFF)`
   or `NOT_CALLING`);
4. turns the backlight off (energy).

**AC returns while the device is still up** (before `T_COMMIT`, or during or
after the shutdown sequence but before the supercap runs out): after
`AC_OK` has been high for `T_AC_STABLE`, the master closes, `power = ok`, and
calls re-sequence through the normal prerequisites (§3.5), so Y1 waits out
`Y_MIN_OFF` from `lost_at`. **There is no restart.** The event is recorded as
`last_dip {at: lost_at, duration_s}` with the **exact** duration (op_time
ran throughout) and counts toward `dips_24h` and A5. If the shutdown
sequence had committed, A4 is raised with `outage = exact` and
`outage_s` (UX: "off for N s"); a shorter dip raises no A4.

**Shutdown sequence** (`lost` for `T_COMMIT`). Once committed, steps 1–4
always complete:

| Step | Action | Budget [proposal; pa7] |
|---|---|---|
| 1 | Confirm every drive low and the master open | — |
| 2 | Let a flash operation already in its slot finish; abandon any OTA write | ≤ 0.6 s |
| 3 | Persist: A4 (`not_sent`), `lost_at`, power history and wall-time anchor, op_time, call states, timer origins, dip counters | ≤ 0.3 s |
| 4 | **Last gasp:** if an HA session is open, send A4 once on it and wait for `alert_received`; best effort. No new Wi-Fi association or HA session is attempted. ntfy: only if power v7's budget allows (Q-P1) | Steps 1–4 total ≤ `T_GASP` = 5.0 s [proposal; pa7 sizes the cap] |
| 5 | Idle with the radio off until the supply collapses or AC returns (above) | — |

- The publish never extends a call: every output is already off.
- A4 reaches `sent` when written and `ha_acknowledged` only if
  `alert_received` arrives inside the time-box (§7.3). Otherwise it goes out
  in the first `snapshot` after the next boot (or after AC returns).
- AC loss before the shutdown persist can run (early boot, or a cap that is
  not `ready`): the device goes dark without a publish; A4 is raised at the
  next boot with `outage = unknown`.

**`AC_OK` that cannot be believed** (E6): with `AC_OK` high, every driven
channel reads `not_responding` at the same moment and no terminal is energised.
Firmware treats it as AC loss (all drives low, timers restart) and raises E6
if it persists for > `T_COMMIT`. If `AC_OK` is low while a terminal reads
energised, that is also E6. Either way, outputs are off.

**Hold-up state `holdup`** (prov, pending v7):

| `holdup` | Condition | Effect |
|---|---|---|
| `charging` | V_CAP below the ready threshold [pa7] | None; calls are never delayed. A7 if charging lasts > 30 min |
| `ready` | V_CAP ≥ ready threshold | — |
| `degraded` | Charge-time capacitance estimate below its limit [pa7], or the cap does not reach ready | A7 (service). Only ride-through and the last gasp are at risk; AC loss still turns all outputs off in hardware |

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
| `control = safe_mode`, an all-scope E-code, commissioning | **none** (firmware frost included) | none | the E-code; "thermostat calls stopped" |
| `power` ∈ {`lost`, `shutdown`} | none (no 24 V to heat with) | none | "Power lost" / A4 |
| W1 `stuck_on`, heat wanted (§2.3.1) | W1 heat through the master (`heat_on_master`) | none | E1 + "heating continues" |

- Safe mode stays all-off. There is no firmware frost-only path. The
  external low-limit is the cover (§5.6).
- **HA representation while Off:** `hvac_mode` stays `off`; `hvac_action` is
  `heating` while the firmware frost call runs, with the mandatory attribute
  `call_reason` ∈ {`demand`, `frost`}. `binary_sensor.<name>_frost_protection_active`
  (device class `heat`) exists on every profile with W1. A low-limit call is
  not reported as `hvac_action` (the thermostat is not calling); it is
  `binary_sensor.<name>_w1_outside_power` and A20.

### 2.7 Roles, commissioning, the low-limit

**Roles** (the only role names used):

| Role | How | May change |
|---|---|---|
| **User** (guest) | No PIN | Mode, setpoint, fan (if G); acknowledge ACK-class alerts |
| **Admin** (household) | Device **admin PIN**; in HA, **HA admin users** | Everything a user can, plus frost settings, the A13 cold limit, night setback, display and lock options, HA pairing and the primary client, ntfy, "HA may acknowledge" |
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
`RESET_BTN` (prov), reaching only the MCU), accepted only if all hold:
`power = ok`; pressed within the first 120 s after boot; held continuously
10 s. Effect: **both PINs cleared, nothing else**. The event raises **A17**
(warning, ACK). The button never touches outputs or other settings.

**Commissioning validation:**

- Direct profile needs at least one of W1/Y1. Demand profile rejects G.
- `power_source` is `c_direct` (or `dc_injected` on the bench).
- **Wiring check** (UX v10 §4.7.1; idle, every drive off, master closed,
  `AC_OK` stable; runs at commissioning and, without the blocking, on every
  boot as part of §5.5). Results are stored as `wiring_check{at, by,
  rc, terminals[]}` and published (§7):

  | Item | Result | Meaning | Blocks finishing |
  |---|---|---|---|
  | R–C | `present{v}` | 24 VAC seen (`v` only with a V_AC sense, prov) | — |
  | R–C | `low{v}` (prov) | Below the A6 threshold | No (warning) |
  | R–C | `absent` | `AC_OK` low with the device on C ("R or C not connected") | **Yes** |
  | per terminal | `wire_seen` | Configured, and the sense shows a load (`live_and_wire` channels) | — |
  | per terminal | `cannot_check` | Configured, sense is `live_only`: a wire cannot be seen at idle; proven on the first call | No (note) |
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
  (lead). Firmware sees `out[W1] = external` (§2.3.1) and reports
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
| `Y_MIN_OFF` | 5 min | After every Y1 off (commanded, protective, AC loss or stuck detection), and from every boot |
| `Y_MIN_RUN` | 5 min | Ends on satisfaction or a user change; never delays a protective stop |
| `Y_CYCLES` | ≤ 3 starts per rolling 60 min (op_time) | Extra starts `WAITING (R_CYCLES)` |
| `W_MIN_RUN` | 4 min | As `Y_MIN_RUN` |
| `W_MIN_OFF` | 2 min | After every W1 off, and from every boot |
| `CHANGEOVER` | 5 min after the last W1 or Y1 off before the other starts | Both directions; in addition to `Y_MIN_OFF` |
| `BOOT_HOLD` | 60 s | All channels |
| `FAN_OVERRUN` | 0 s default, 0–300 s | G after a Y1 call ends |

The condensers may have their own anti-short-cycle delay; that is unknown
[assumption], so `Y_MIN_OFF` is mandatory and never shortened.

Fan: the furnace board runs the blower in heat [assumption, Q-T1]. G is
driven for cooling and fan-only, and with heat only if the installer sets
"fan with heat".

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
| `D_MIN_OFF` | 10 min, and from every boot and AC loss |
| Heat ↔ cool changeover | 60 min, subject to the zone controller / ECO-0600 rule (Q-T3); the plant's rule wins |
| `BOOT_HOLD` | 60 s |

There are no compressor timers and no plant protection: upstream owns it
[req].

### 3.4 W1/Y1 interlock and precedence

**Firmware interlock** (in L4, checked every fast tick and before every drive
write):

1. `DRV_W1` and `DRV_Y1` are never both high. A write that would make them
   both high is refused, both are driven low, and an internal error is
   logged (E5; host-tested).
2. A drive for one of W1/Y1 goes high only if the other's `out` is
   `off_confirmed` (or `off_no_ac` is impossible here, since AC is present)
   and its drive has been low for ≥ `T_DEAD` = **1.0 s** [proposal; pa7 may
   set a hardware dead time]. `CHANGEOVER` (5 min) is much longer, so
   `T_DEAD` matters only as a backstop of the rule.
3. **Y1 is never driven while W1 is energised by anything** (`out[W1]` ∈
   {`on_confirmed`, `settling`, `checking`, `stuck_on`, `external`}). If W1
   becomes energised during a Y1 call (for example the low-limit closes), Y1
   stops at once as a protective stop (`R_W1_EXTERNAL`), before the §2.3.1
   check starts.
4. **W1 is never driven while Y1 is energised by anything** (the same set for
   `out[Y1]`; `R_OTHER_ON`).
5. If both terminals read energised together, `DRV_Y1` goes low at once;
   after `T_STUCK` every undriven live terminal goes through the §2.3.1
   master check.

The **hardware lockout** holds **both** W1 and Y1 off whenever both drives
are asserted (lead). It backs up rule 1 against a firmware fault; a
firmware bug that asserts both therefore loses heat too, which the
reboot/watchdog path and E5 then report. The lockout cannot stop an external
feed or a shorted switch; the master covers a shorted switch (§2.3.1), and
an external feed is outside the thermostat's control. Zero W1+Y1 overlap
under every single fault is no longer a requirement (rescope ruling).

**W1 stuck on in a cold house** (lead; [proposal] for the mechanism, Q-E6):
heat is never forced off solely to stop heat. While E1 `stuck_on` stands and
heat is wanted (mode heat with heat demand, or frost `active`), the master
is closed and heat runs through the stuck switch (`heat_on_master`). The
master follows the heat demand with the W1 timers (`W_MIN_RUN`/`W_MIN_OFF`
direct; `D_MIN_ON`/`D_MIN_OFF` demand). Y1 and G are not driven and are
unavailable (`R_FAULT`). When heat is not wanted, the master stays open.
With no valid temperature, only frost demand on a valid frost-eligible
source closes the master. In safe mode (E9) the master stays open: control
itself is untrusted, and the low-limit is the cover (Q-E6).

**Precedence** (highest first):

1. Hardware: reset, watchdog cut, AC-loss cut, the W1/Y1 lockout (both
   off).
2. `power` ∈ {`lost`, `shutdown`} → all off (§2.4).
3. `control = safe_mode` → all off.
4. Latched faults → off with the scope of §5.2.
5. Protective conditions → immediate stop, min-run ignored:
   - W1 energised by anything (Y1 only, rule 3);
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
| V_AC above the new-call threshold (prov, only with a V_AC sense) | ✓ | ✓ | ✓ | condition | `R_NO_AC` |
| `BOOT_HOLD` elapsed | ✓ | ✓ | ✓ | timer | `R_BOOT` |
| Own min-off elapsed (from the last off, boot, or AC loss) | ✓ | ✓ | — | timer | `R_MIN_OFF` |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer | `R_CHANGEOVER` |
| Other of W1/Y1 `off_confirmed` (not energised by anything), drive low ≥ `T_DEAD` | ✓ | ✓ | — | condition | `R_OTHER_ON` |
| Master closed and not in a §2.3.1 check | ✓ | ✓ | ✓ | condition | `R_CHECKING` (transient, ≤ `T_CHECK`) |
| W1 not energised by anything (`w1_external = none`) | — | ✓ | — | condition | `R_W1_EXTERNAL` |
| `Y_CYCLES` not exceeded | — | ✓ (direct) | — | timer | `R_CYCLES` |
| Valid T_ctrl: `fresh` or `stale` (frost: any valid frost-eligible source) | ✓ | ✓ | — | condition | `R_NO_TEMP` |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition | `R_DP_RISK` / `R_DP_INPUT` |
| Direct + G: G `on_confirmed` ≥ 1 s | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |

**G then Y1** (direct, G configured):

1. With every other Y1 prerequisite met, drive G. Y1 is `WAITING
   (R_FAN_FIRST)`, ≤ 2 s.
2. When G is `on_confirmed` for ≥ 1 s, drive Y1 at the next fast tick.
3. If G goes `not_responding`: E3, cooling `HELD (R_FAN_FAULT)`; W1 stays available.
4. If G stops being `on_confirmed` during a Y1 call: protective stop of Y1
   (min-run ignored), then E3 per §5.2.
5. End of call: Y1 off first, then G after `FAN_OVERRUN`.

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
- The **firmware** floor never acts in safe mode, in `lost`/`shutdown`,
  with an all-scope fault, or with W1 `FAULTED`. A Y1 or G fault blocks only
  that channel. The external low-limit is independent of all of these, except
  that it needs 24 VAC and an intact W path at the furnace.

### 3.7 Reboot and power-loss recovery

- Every drive is low through reset and boot (GPIO default, pull-downs, and
  `OUT_EN` low until the watchdog is serviced; [pa7]). Nothing is driven
  before `BOOT_HOLD` and the boot self-test (§5.5).
- **Every boot counts as "every channel just stopped"**: all min-off and
  changeover timers start at boot. No persisted timestamp may shorten a
  lockout (there is no RTC).
- Persisted: mode, setpoints, source selection, alerts, reset reasons,
  power history and the wall-time anchor, boot counter, op_time, cycle
  counters, latched faults with scope and re-arm counts, frost settings, the
  commissioning record, the A20 log, dip counters.
- **Reboot loop:** ≥ 3 unplanned resets within 30 min of op_time → A12. An
  unconfirmed OTA image is rolled back; if the loop continues on the
  rolled-back image, safe mode (E9). Resets after AC loss do not count.

### 3.8 Boot rules summary

`BOOT_HOLD` (60 s) → boot self-test (§5.5) → wiring check observations →
first drive. Min-off timers run from boot and usually dominate (`Y_MIN_OFF`
5 min, `D_MIN_OFF` 10 min).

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
| Surface bound T_surf, measured | Wired probe (HD-5) / BLE probe | 2 min / 6 min |
| Surface bound T_surf, commissioned | Installer value + record (value, basis, who, date) | No age; invalid without the record |

The dew point uses raw T and RH (self-heating moves both together and
barely changes it; bench check HD-6).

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
| **untrustworthy** | Every drive low; master open (except W1 `heat_on_master`, §3.4); all channels `FAULTED` | ACK or INSTALLER per code |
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
  Everything off, master open; UI and HA work; only the installer leaves it.

### 5.2 Output faults from terminal sense

| Detection | Response | Code |
|---|---|---|
| **Not responding:** driven, master closed, AC present, terminal not live for ≥ `T_STUCK` after settle | Drive low; channel `FAULTED`; min-off from now. For G during cooling, Y1 stops first (§3.5) | E1 / E2 / E3 kind `not_responding` (channel) |
| Two or more driven channels `not_responding` together, nothing live | Treated as AC loss (§2.4); not a channel fault | E6 if it persists > `T_COMMIT`; E7 `stuck_open` if a master check (below) also fails |
| **Live while not driven** (any channel, ≥ `T_STUCK`) | The §2.3.1 master check (≤ `T_CHECK` = 2.1 s) | → next two rows |
| … drops with the master open | Own switch shorted (`stuck_on`). Master stays open; no thermostat call runs, except W1 `heat_on_master` (§3.4) | E1 / E2 / E3 kind `stuck_on` (untrustworthy, INSTALLER) |
| … stays live with the master open | Outside power (`external`). Master closes again. W1: cooling held. Y1: heat held. G: nothing held. Re-checked every `T_RECHECK` (§2.3.1) | A20 kind `w1`/`y1`/`g`; no E-code |
| W1 `external` and T_ctrl > `A20_WARM` (10 °C) for ≥ 10 min [proposal] | Room not cold, so probably not the low-limit (or the low-limit's sensor is elsewhere, Q-E5) | A20 `w1` severity info → **warning** |
| **Master check at call end:** when the last active channel ends, the master opens first and that terminal must drop within `T_MASTER_OPEN` + `T_SETTLE` while its drive is still high; then the drive goes low and the master closes. Skipped while another channel is active and in `heat_on_master` | Terminal stays live → the master did not open | E7 `stuck_closed` (untrustworthy; the thermostat can no longer cut a shorted switch) |
| Master commanded closed, every driven channel `not_responding`, `AC_OK` high, and no terminal live with the master re-commanded | Master failed open | E7 `stuck_open` (untrustworthy) |
| Drive read-back ≠ command; sense implausible (e.g. live with `AC_OK` low on 24 V); interlock rule 1 refused a write | All drives low, master open | E5 (untrustworthy; ACK, INSTALLER after 3 in 7 days) |
| `open` at idle (prov; `live_and_wire` channels only) | Channel `FAULTED` | E1 / E2 / E3 kind `open` (channel) |
| Sensed wiring changed (§2.7) | Affected channel stops (W1/Y1: all) | E10 `wiring_changed` |

**What firmware cannot do here:**

- An outside feed keeps its terminal live whatever firmware does. Firmware
  reports it, holds the opposing mode, and does not alarm (it is often the
  low-limit doing its job).
- A shorted switch with a master that also failed closed reads as outside
  power until the next call-end master check (E7). Until then W1 stuck on
  means uncontrolled heat (furnace high-limit relied on), Y1 stuck on means
  the compressor runs (condenser protections relied on).
- Detection takes ≈ `T_STUCK` + the master check (≤ about 3.1 s in total).
  It is not a hardware bound.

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
| A5 | 24 V interrupted: during a call, or > 3 dips in 24 h of op_time; carries `last_dip` | none | warning |
| A6 | 24 V low: new calls refused (prov, only with a V_AC sense) | degraded | warning |
| A7 | Hold-up weak: a power cut may not be reported until power returns (prov) | none | info |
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
| A20 | "<Terminal> wire on from outside" (kind `w1`/`y1`/`g`): live with the master open, not powered by the thermostat. W1: probably the low-limit; cooling held. Y1: heat held. Carries `since`, `room_c` | degraded (W1, Y1) / none (G) | W1 info (warning when warm, §5.2); Y1, G warning |
| A21 | Low-limit not confirmed by the installer (§2.7) | none | warning |
| E1 / E2 / E3 | W1 / Y1 / G output fault, kind `stuck_on` (untrustworthy; fields §2.3.1), `not_responding` (channel), `open` (prov; channel) | per kind | alarm |
| E4 | Watchdog fault: boot test failed (prov), or the watchdog fired while firmware believed it was on time | untrustworthy | alarm |
| E5 | Drive or sense hardware fault | untrustworthy | alarm |
| E6 | 24 V detector disagrees with the terminals | untrustworthy | alarm |
| E7 | Master switch fault, kind `stuck_open` / `stuck_closed` | untrustworthy | alarm |
| E8 | Installer configuration invalid | untrustworthy → safe mode | alarm |
| E9 | Safe mode | untrustworthy | alarm |
| E10 | Commissioning / wiring, kind ∈ {`absent` (R–C), `no_wire_seen`, `wire_seen_not_set_up`, `energised_idle`, `wiring_changed`, `observation`} | untrustworthy | alarm |

Every E-code screen and HA alert follows the §2.3 wording: "all outputs
off" only if every terminal is `off_confirmed`; otherwise "thermostat calls
stopped" and the terminals still live.

**Old (v11.1) → new map** (for UX and HA):

| v11.1 | v12 | | v11.1 | v12 |
|---|---|---|---|---|
| A10 | A1 | | E10 master relay | E7 (master switch) |
| A11 / A12 | A2 / A3 | | E11 sequencing | retired |
| A21 | A4 | | E12 / E13 / E14 | E1 / E2 / E3 (`short`, `welded` → `stuck_on`; `no_response` → `not_responding`; `open` kept, prov) |
| A72 | A5 | | E15 / E16 | E5 |
| A73 (`low`; `brownout` retired) | A6 (prov) | | E17 overcurrent | retired (unless v7 adds a current sense) |
| A23 | A7 (prov) | | E18, E19 | retired |
| A24 | retired | | E20 / E21 / E22 | E8 / E9 / E10 |
| A30 / A31 | A8 / A9 | | E23 PRESENT mismatch | E10 (wiring check kinds) |
| A40 / A41 | A10 / A11 | | E24 | retired |
| A50 | A12 | | E25 PF detector | E6 |
| A60 | A13 | | E26 unattributed weld | E1–E3 `stuck_on` (attributed by the master check) |
| A61 (`heat`, `cool`) | A14 | | E27 external | A20 (kind per terminal; no E-code) |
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
  2. drive read-back: each `DRV_x` reads low (else E5);
  3. **watchdog test** (prov, if v7 makes it testable without resetting
     the MCU): withhold one kick, confirm `WDO_RD` asserts and `OUT_EN`
     reads low within the window, then resume (else E4). Otherwise the test
     is bench-only (W-series);
  4. wiring check observations (§2.7) with `AC_OK` stable;
  5. one built-in sensor read;
  6. `BOOT_HOLD` continues; first drive only after it.
- No boot step drives an output. The hardware lockout and the AC cut-off are
  not tested at boot (they would need two outputs energised, or AC removed);
  they are bench tests (§9.3).
- An OTA image is marked valid only after the self-test passes and 10 min of
  control with no untrustworthy fault. Otherwise rollback and A8.

### 5.6 Per-site response and limits

| Event | Mercer Island (direct; occupied, mild) | Sun Peaks (demand; may be unoccupied, freeze risk; 5 zones) |
|---|---|---|
| 24 V dip (< `T_COMMIT`) | All drives off; min-off from the loss; re-sequence on return; A5 after > 3 in 24 h | Same; `D_MIN_OFF` from the loss |
| 24 V loss | All off; last gasp (A4) if an HA session is open | Same. **No heat from anything** (the low-limit needs 24 V too). HA's offline alert (§7.5) is the only notice |
| Power returns | Boot hold, full lockout, mode resumes; schedule waits for sync | Same; frost armed after the boot hold |
| Firmware hang, reboot loop, safe mode, bad installer settings | Every drive cut | Same. **The external low-limit is the only heat**; HA offline/cold alerts |
| W1 stuck on | Master opens; E1 alarm. Heat wanted → `heat_on_master` (heat continues, cycled by the master); fan and cooling unavailable | Same; zone demand cycled by the master. **The low-limit still heats** |
| Y1 or G stuck on | Master opens; all thermostat calls stop; E2/E3 INSTALLER | Y1: cooling demand stops; no heat from the thermostat until serviced; the low-limit heats |
| Master stuck closed and a switch shorted | Reads as outside power until the call-end check (E7); then uncontrolled; equipment safeties relied on | Same; plant controls relied on |
| Terminal powered from outside | A20; opposing mode held; no alarm | A20 `w1` is the expected low-limit call |
| Output stuck off | That channel only; heat continues if W1 is healthy | Same |
| Low-limit calling | A20 `w1` (info); cooling held; low-limit record | Same; A13 almost certainly active too |
| No valid temperature | A1: heat and cool off | A1; the low-limit is the cover |
| Furnace or plant lockout | Not detectable; A14 after 45 min | A14 after 6 h; A13 |
| Wi-Fi / HA lost | Control unaffected; ntfy if internet is up | Same; HA offline alert (if HA and the uplink are up) |
| NTP unreachable | Last setpoint kept; no schedule; A9 | Same |

**What the thermostat cannot guarantee:**

1. **Heating** without 24 VAC, with W1 `not_responding`, with Y1 or G
   stuck on, with the master failed, in safe mode, during a hang, or with the furnace or plant locked out. Then
   only the external low-limit heats, and only with 24 VAC and an intact W
   path at the furnace or zone controller.
2. **Switching off** an externally fed terminal, or a shorted switch when the
   master has also failed closed. The master cuts R to the thermostat's own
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
  ruling, the monitoring is optional.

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
  the MAC address (stability checked on the bench, HD-6).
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

**`capabilities`:** G present, `sense_caps` per channel, dew-point backstop enabled,
BLE sensors; `frost_sp_min_c` **5.0**, `frost_sp_max_c` 12.0,
`frost_sp_min_f` / `frost_sp_max_f` **41 / 53**; `a13_limit_c`; `ntfy`
supported. v2 may add `adapter`.

**Device → client.** Every message carries `seq`, +1 per message per
session.

| Message | When | Content |
|---|---|---|
| `snapshot` | After `welcome` and on `resync` | The full §2.1 state map (mode, setpoints, `call`/`hold`/`remaining_s`, `drv`, `out`, `power`, `holdup`, `time`, `ota`, `control`, `master`, `frost`, `w1_external`, `low_limit`, `wiring_check`, `last_reset`, `last_dip`, `commissioning_check_due`, `ntfy` status, `pin_lockout` active only, sensors and ages, dew-point block, `last_change`) and **every open or unacknowledged alert** with `report` and `push` |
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
| `set_fan` | Only when G is configured |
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
| climate `action` (from `call` and `out`; `heating` only with `on_confirmed`) with `call_reason` (`demand` / `frost`) | ✓ | no `fan` | no `fan` |
| `binary_sensor` frost protection active (device class `heat`) | ✓ | ✓ | ✓ |
| `binary_sensor` **<terminal> on from outside** per configured terminal (`out[ch] = external`; W1 device class `heat`) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Low-limit: `confirmed` state and setting, last record (diagnostic); wiring-check results; `last_reset`; `last_dip` | ✓ | ✓ | ✓ |
| Frost enabled switch and frost setpoint `number` (5.0–12.0 °C / 41–53 °F, from `capabilities`; HA admin users only) | ✓ | ✓ | ✓ |
| `binary_sensor` equipment check due; `sensor` push status (diagnostic) | ✓ | ✓ | ✓ |
| Control T, humidity, source id, age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, inhibit state | — | — | ✓ if enabled |
| Per-channel `call` + `hold` reason + `remaining_s`; `out` (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Problem binary sensor per alert class; alert list with `report` | ✓ | ✓ | ✓ |
| `power` (`ok`/`low`/`lost` with `lost_at`), `holdup`, `time`, `ota`, `control`, `master`, API version, clients (diagnostic) | ✓ | ✓ | ✓ |
| Acknowledge button (ACK class; only if enabled) | ✓ | ✓ | ✓ |
| Connectivity, `last_seen`, RSSI, firmware, update entity | ✓ | ✓ | ✓ |
| **Integration-side** (§7.5): offline problem sensor; cold problem sensor per independent room sensor | ✓ | ✓ | ✓ |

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
- **Last gasp:** only if power v7's hold-up budget allows a TLS connection
  (Q-P1); otherwise A4 is pushed after AC returns or at the next boot.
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

### 9.1 Needs from hw-electronics (power v7; all names (prov))

| ID | Need | Firmware use |
|---|---|---|
| HD-1 | `DRV_W1`, `DRV_Y1`, `DRV_G`: plain GPIO outputs, low by default through reset and boot (pull-downs), non-strapping pins | §1.2, §3.7 |
| HD-2 | W1/Y1 hardware lockout in the drive path, holding **both** off when both drives are asserted (lead); whether that state is readable | §3.4 |
| HD-3 | `TSENSE_W1/Y1/G`: per-terminal energised sense, filter time, and per channel whether a wire (load) is visible at idle (`sense_caps`, wiring check) | §2.3, §2.7 |
| HD-4 | `AC_OK`: AC-present detector to a GPIO with interrupt, its assert/deassert time, and its independent cut of `OUT_EN` (≤ 2.0 s) | §2.4 |
| HD-5 | `MASTER_EN` (R feed), **required** (lead): open/close time (`T_MASTER_OPEN`), default open through reset, whether `OUT_EN` (watchdog, AC cut) also opens it | §2.3.1, §5.2 |
| HD-6 | Watchdog IC: part, window (min/max), `WDI` pin, `WDO_RD` read-back; on expiry it **resets the MCU or gates the backlight** (lead asked electronics; no stale "Calling" on a hung device), and whether a boot test is possible without a reset | §1.3, §5.5 |
| HD-7 | Supercap: size, `V_CAP` ADC, ready threshold, ride-through and last-gasp energy, the time-to-ready | §2.4 |
| HD-8 | Optional V_AC ADC and its thresholds (A6) | §2.4 |
| HD-9 | `RESET_BTN`: readable, non-strapping, MCU only | §2.7 |
| HD-10 | Wired surface probe (dew point), if any | §4.1 |
| HD-11 | Flash part erase/program worst case | §1.2 |
| HD-12 | Self-heating sources and TH2/TH3 bench data | §1.4, §2.6 |

### 9.2 Deterministic host tests (CI, injected clock and I/O model)

1. **State machine:** every `call[ch]` transition per profile; WAITING ↔
   HELD rules; condition reasons never carry `remaining_s`.
2. **Hysteresis:** both profiles, both directions, at the band edges.
3. **Timers:** `Y_MIN_OFF`, `Y_MIN_RUN`, `Y_CYCLES` (op_time window across a
   reboot), `W_MIN_RUN`, `W_MIN_OFF`, `CHANGEOVER`, `D_MIN_ON`, `D_MIN_OFF`,
   `BOOT_HOLD`, `FAN_OVERRUN`; min-run never delays a protective stop.
4. **Mode changes mid-call:** every pair in §3.2/§3.3.
5. **Interlock:** a property test over random command and fault sequences:
   `DRV_W1 ∧ DRV_Y1` is never commanded; `T_DEAD` respected; Y1 never driven
   while W1 is energised; a forced both-high write is refused and logs E5.
6. **G then Y1:** sequence, `R_FAN_FIRST`, G loss during cooling.
7. **Stuck detection and discrimination (fault injection):** not-responding
   and live-undriven per channel at `T_STUCK` ± one poll; the §2.3.1
   sequence and its timings (`T_MASTER_OPEN`, `T_SETTLE`, `T_REREAD`,
   `T_CHECK` ≤ 2.1 s): drops → `stuck_on` + E1–E3 with the alarm fields;
   stays → `external` + A20 kind per terminal, master re-closed, no E-code;
   W1 external holds Y1, Y1 external holds W1, G holds nothing; A20 `w1`
   info → warning above 10 °C after 10 min; `T_RECHECK` re-check only at a
   moment with no call, and an `external` turning into `stuck_on`; call-end
   master check → E7 `stuck_closed`; `stuck_open`; simultaneous
   `not_responding` → AC-loss handling and E6.
8. **W1 cold-house exception:** W1 `stuck_on` with heat wanted → master
   closes (`heat_on_master`) and cycles with the W1 timers; heat not wanted
   → master open; Y1/G never driven; no valid T_ctrl and no frost source →
   master open; safe mode → master open. Y1 or G `stuck_on` never
   re-energised.
9. **AC loss:** drives low and master open within one control step of the
   `AC_OK` edge; min-off restarted from `lost_at`; dips of 0.2/0.9 s
   re-sequence; ≥ 1.0 s commits the shutdown sequence; AC return during or
   after it → no reset, `last_dip.duration_s` exact, A4 `outage = exact`;
   A5 dip counting in op_time. Reboot recovery: every boot applies full
   lockouts regardless of persisted timestamps; reboot loop → A12 →
   rollback → E9.
10. **Watchdog policy and display staleness:** no kick when a check fails,
    when a full tick is > 12 s old, or when the sense poll is stale; no
    catch-up pulse; spacing ≥ window minimum + 30 ms under jittered ticks.
    The display shows a call word only from a snapshot < 5 s old, else "Thermostat
    not responding"; a stalled display task turns the backlight off;
    `ctrl_tick` in `heartbeat`.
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
21. **Wiring check:** every result of §2.7 from injected sense/`AC_OK`
    states (per `sense_caps`); which results block finishing; W1
    `energised_idle` accepted as the low-limit; `wiring_changed` after 10 min
    stable at idle re-enters commissioning; low-limit record, A21 and the
    `setting_c` ≥ `FROST_SP` refusal.

### 9.3 Bench / HIL only (host tests cannot show these)

| Group | What | Needs |
|---|---|---|
| S1 | Terminal sense thresholds and filter time at 18–30 VAC; `T_SETTLE`; real `T_STUCK` margin | Isolated 24 VAC, simulated loads (resistive and relay-coil), bench operator |
| S2 | Stuck-on and not-responding detection with an injected shorted / open switch; master open time and the discriminator; an outside feed on each terminal (→ `external`); master stuck closed | Same, fault jig |
| S3 | Hardware W1/Y1 lockout with both drives forced high by a test build | Same |
| S4 | `AC_OK` and the ≤ 2.0 s hardware cut with the MCU halted; dips; ride-through and last-gasp energy on the supercap | Programmable AC source |
| S5 | Watchdog: halted MCU cuts every drive and the master; window limits. **Frozen screen:** halt the MCU (and separately the display task) mid-call; the screen must not keep showing "Calling for heat" (reset to "Starting up", or backlight off) | Debugger |
| S6 | Reset, brown-out and power-up: no output pulse at any terminal | Scope on all terminals |
| S7 | Low-limit visibility: a low-limit (or switch) R–W at a simulated furnace terminal block, read as `external` with the master open (A20 `w1`), and the low-limit record | Simulated furnace terminals |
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
| Q-E3 | `T_STUCK` = 1.0 s, `T_DEAD` = 1.0 s, `T_MASTER_OPEN` = 0.3 s, `T_SETTLE` = 0.3 s against v7's sense filter and switch timing | electronics |
| Q-E4 | Can the watchdog be tested at boot without an MCU reset (§5.5 step 3)? | electronics |
| Q-E5 | Where is the low-limit's sensor at each site? If it is in a cold furnace room it can call while the zone is warm; A20 `w1` then escalates to warning (no alarm) | lead, Stefan |
| Q-E6 | W1 cold-house exception mechanism (§3.4): heat cycled by the master with W1 timers; G off meanwhile (the master also feeds G); master open in safe mode. Accept? | lead |
| Q-E7 | Per channel, can the sense see a wire at idle (`live_and_wire`) or only live (`live_only`)? Sets which wiring-check results exist | electronics |
| Q-P1 | Last-gasp ntfy (a new TLS connection on the supercap), or HA only? Depends on v7's energy figure | lead, electronics |
| Q-HA2 | Guest permissions: v12 adopts UX v10's default as a proposal (mode, setpoint, fan within installer limits; nothing else) | lead |
| Q-T1 | OEM timers and the furnace fan behaviour | Stefan |
| Q-T2 | Min-run on user Off | lead |
| Q-T3 | Zone/plant reversal rule at Sun Peaks | Stefan |
| Q-DP1 / Q-DP2 | Sun Peaks surface bound and representative humidity | Stefan |
| Q-B2 | BLE encryption | Stefan |
| R10 | Calibration record and bench tool for TH2/TH3 | firmware (Gate 4), bench plan |

### 10.2 Conflicts with other documents (for the lead)

- `requirements.md` @ 6b1c158 still has relay outputs (F10, relay life), the
  hardware frost backstop (Freeze resilience) and the ≤ 60/80 ms single-fault
  bounds. v12 follows ruling 7604882437: firmware detection in ≈ 1 s, the
  mechanical low-limit, and no zero-overlap requirement under every fault.
- The bench plan's relay, backstop and latch groups no longer apply; §9.3
  lists what firmware needs from it.

### 10.3 UX-visible changes in v12

1. Codes renumbered (map in §5.3). Retired: every frost-backstop alert
   (A62–A64), relay/latch/kick faults (E11, E17–E19, E24, E28), bench
   A70/A71, adapter codes. A severity column (alarm / warning / info,
   per UX v10 §4.14.3) is added; A13 is the only alarm-severity A-code.
2. **A20** "<Terminal> wire on from outside" (kind `w1`/`y1`/`g`): no
   E-code, no alarm. W1 info (warning when the room is above 10 °C for
   10 min), cooling held; Y1 warning, heat held; G warning.
3. E1–E3 kinds `stuck_on` (with `channel`, `master_fitted`, `master_open`,
   `confirmed_off`, `heat_on_master`, `since`), `not_responding`, `open`
   (prov). W1 stuck on with heat wanted shows "heating continues" (§3.4).
4. E4 watchdog, E5 drive/sense, E6 24 V detector, E7 master switch
   (`stuck_open` / `stuck_closed`), E8 config, E9 safe mode, E10
   commissioning / wiring.
5. No frost-backstop line, states or HA entities anywhere. Frost floor
   5.0 °C / 41 °F fixed (provisional until TH3); range 41–53 °F unchanged.
6. `power` ∈ {`ok`, `low` (prov), `lost`, `shutdown`, `dc_injected`} with
   `lost_at`, `last_dip {at, duration_s}` (exact "off for N s" when the
   device stayed up), `dips_24h`. A4 `outage` ∈ {`exact`, `bounded`,
   `unknown`, `combined`}. `holdup` loses `hot` and `disabled`. HA never shows "dark".
7. A60 → A13 (cold limit); A61 → A14 (`heat` / `cool`).
8. HA: per-terminal "on from outside" binary sensors; low-limit, wiring-check,
   `last_reset`, `last_dip` diagnostics; `call_reason` loses `backstop`.
9. Terminal states for display (UX v10 §8.2 item 1): `on_confirmed`,
   `off_confirmed`, `settling`, `checking`, `stuck_on`, `external`,
   `not_responding`, `open`, `off_no_ac`, `on_unconfirmed`, `not_present`,
   `unknown` (§2.3).
10. Wiring-check results per UX v10 §4.7.1 (§2.7), with which block
    finishing; `cannot_check` where the sense cannot see a wire.
11. Low-limit: installer confirmation record (`confirmed`, date, installer,
    setting) and A21 "Low-limit not confirmed"; per-event low-limit record.
12. Hung device: no stale "Calling" (§1.3); `last_reset{reason}` with
    `safety watchdog` in A12 details.
