# Control specification (draft v2)

Status: **proposal by hw-firmware for Gate 1 delta review, round 2** (issue #1:
delta findings 12 firmware side, 14, 15, and the open parts of 7, 8, 9).
Specification only. No firmware exists. Nothing has been built, simulated or
measured, and no hardware or HVAC equipment has been touched.

**Scope change (Stefan, relayed by hw-lead, 2026-12-10 10:13 Pacific): power
stealing is out of scope.** The thermostat is powered only by a C wire, either
directly or through a new furnace **adapter board** that creates C and
multiplexes Y/G onto one conductor (similar in concept to the ecobee PEK).
This revision removes steal mode completely: store energy bands, harvest-based
admission, steal-mode cooling, cooling T_max, `R_CHARGING` and the BLE energy
bucket are all gone. Where a v1 item was removed, the section says so.

Inputs:

- `docs/gate1` @ `fb15673`: [requirements](requirements.md),
  [architecture v2](architecture.md), [bench plan](bench-plan.md).
- Power study v3 on `docs/gate1-power2` @ `c1e67c4`. Its §8 switching contract
  (enable chain, watchdog, read-back, pre-close test, fault matrix M1–M14) is
  still the newest matrix, and §5 aligns to its switching rows. Its energy,
  harvest and store content is superseded by the scope change.
- UX v2 on `docs/gate1-ux2` @ `2ffb6ea`. Its §8.8 concerns are answered in §2
  and listed in §10.
- Delta review (issue #1 comment 7595342773) and the lead's ruling
  (7595359999).

**Pending from hw-electronics:** `docs/power-architecture.md`, the adapter
concept with its Y/G line encoding, and the updated fault matrix. None was on
origin when this revision was written (checked 2026-12-10 ~10:20 Pacific;
`docs/gate1-power2` @ `c1e67c4`). §2.4, §2.8 and §5.6 state what firmware needs
from them. When they land, their IDs, encodings, deadlines and latches govern,
and any conflict with this document is a defect here.

Target: ESP32-S3, ESP-IDF + LVGL (proposed, not final).

**First bench baseline (lead ruling):** active Y1 chopping is omitted. The
logic rail runs from isolated DC injection (`dc_injected`). C-mode and adapter
front ends are measured subcircuits.

Tags:

- **[proposal]**: firmware's starting value with its rationale, not a fact.
- **[req]**: `requirements.md`.
- **[study]**: power study v3 §8 (switching), with its own tag.
- **[derived]**: calculated here, with the working shown.
- **[open]**: listed in §10.
- **Mn**: study v3 §8.5 matrix row.
- **[adapter]**: depends on the pending adapter encoding.

"Call" or "demand" means that the thermostat commanded its output. Read-back
shows the state of the thermostat's own switch or line. No state in this
document claims that a furnace, condenser, blower, pump or plant is running.

---

## 0. Scope

In scope: firmware control behaviour, the shared state map, the scheduler and
resource envelope, fault responses, the dew-point backstop, BLE, the Home
Assistant contract and tests.

Owned elsewhere and only referenced here:

- **hw-electronics:** power architecture (C direct, adapter), the adapter
  encoding, enable chain, watchdog, read-back and the fault matrix. Firmware's
  needs are listed as **HD-n** (§9.1) and gaps **G-n** (§5.6).
- **hw-ux:** words and layout. This spec defines signals and reason codes.
- **hw-lead / Stefan:** site facts, owner policies and site holds.

Not assumed:

- That all outputs off is a safe *thermal* state. It is the safe *electrical*
  state. Sun Peaks stays on hold until independent freeze protection and
  alerting are verified [req].
- That Wi-Fi, HA or the cloud is present. No control function depends on them.

---

## 1. Firmware structure and scheduler

### 1.1 Layers

```
 sensors ─► [L1 Sensing & selection] ─► T_ctrl, RH, ages, quality
 mode/SP ─► [L2 Demand controller] (replaceable; §8) ─► desired demand + reason
            [L3 Supervisor] state map (§2), timers, prerequisites, frost,
                            dew-point, fault responses (§5)
            [L4 Output driver] logical channels → physical outputs (§2.8),
                               REQ/ARM pins, read-back evaluation, WDI
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or prerequisite, and add heat
  demand only for the frost floor (§3.6).
- L1–L3 work on **logical channels** W1, Y1 and G in every power mode. Only L4
  knows whether Y1 and G are two switches (C direct) or one multiplexed line
  (adapter, §2.8).
- Timers use the monotonic `esp_timer` clock, never wall time. SNTP time is
  only for display, logs, HA and command freshness (§7.3).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler

This reconciles the 1 s control tick, the TPS3430 window (study v3 §5.2 and
§8.3: kicks must be 920–1360 ms apart) and the 10 s sensor/control work
(delta finding 15). The rest of the watchdog contract is unchanged by the scope
change. If power-architecture.md changes the watchdog part, its window
governs.

| Activity | Period / trigger | Work | Gates WDI? |
|---|---|---|---|
| **Fast tick** | every **1.0 s**; the timer is re-anchored to the previous kick | Check ARM and REQ pin state against the L3 command. Read and clear the hardware fault register and read-back latches. Run one timer step. Check that the last full tick is ≤ 12 s old. Then toggle WDI. | Yes, last step |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation (sensor values and ages), L2 demand, L3 supervisor, L4 command, state-map publish to UI/HA queues | The fast tick refuses to kick if no full tick has run for > 12 s |
| Event ticks | sensor reading, user or HA command, hardware-trip IRQ, power-state change, BLE result | Full tick at the next fast tick (≤ 1 s); a trip IRQ or C loss is handled at once | — |
| Built-in T/RH read | 30 s [proposal] | I²C read inside a full tick | — |
| BLE windows | §6 | Radio | — |
| Wi-Fi | ESP-IDF automatic light sleep, DTIM 3 (for self-heating, §1.3) | — | — |

Watchdog service:

- WDI is a plain GPIO that only the control task toggles, as the last step of a
  fast tick whose checks passed [study §8.3]. No peripheral, ISR or other task
  drives it. A build-time check confirms that no LEDC/RMT/MCPWM/GPIO-matrix
  route reaches WDI, ARM, REQ or TEST [study §8.3]. In adapter mode the same
  check covers any pin that drives the Y/G line encoding (§2.8).
- **Kick timing:** the window accepts a kick 920–1360 ms after the previous one.
  The fast-tick timer is set 1000 ms after the **actual** previous kick, so
  lateness does not accumulate. Design target: kick interval 1.0 s ± 80 ms
  [study §5.2]. Firmware never issues a kick earlier than 950 ms after the
  previous one (the tick waits instead). An interval > 1360 ms is a watchdog
  reset by design (M1).
- **Blocking budget:** the control task is the highest-priority application
  task. Timer expiry to kick takes ≤ 80 ms. Awake time is ≤ 3 ms for a plain
  fast tick and ≤ 25 ms for a full tick [proposal].
- **Flash slot.** SPI flash erase and write stall cache-dependent code on both
  cores. Every NVS and OTA flash operation therefore goes through a **flash
  slot**, which the control task grants immediately after a kick:
  - One operation per slot: a ≤ 4 KB sector erase or a ≤ 4 KB write.
  - The operation's datasheet worst case must be ≤ 600 ms, so it ends ≥ 300 ms
    before the next kick is due [proposal; the flash part's maximum
    sector-erase time is HD-10].
  - Block erases (32/64 KB) are not used.
  - If flash auto-suspend is qualified, the slot rule still applies.
- If a check fails, the control task does not kick. It clears ARM itself (the
  second path) and records the reason. The window watchdog then clears ARM
  independently (the first path, M1).

Timer granularity: protection timers are checked on every fast tick, so a
timer ends at most ≈ 1.1 s late. Lateness is always the conservative
direction for min-off, min-run and changeover.

### 1.3 Resource envelope (replaces the v1 energy envelope)

With C power, energy no longer limits features. The binding limits are:

- **Self-heating at the built-in sensor** (HD-9): radio duty, CPU duty, screen
  backlight and the power path all warm the enclosure.
- **Radio coexistence:** BLE scanning shares the 2.4 GHz radio with Wi-Fi.

| Item | Rate / cap [proposal] | Reason |
|---|---|---|
| BLE tracking | 1 window per sensor per R = 2 min; window 2 s nominal, ≤ 4 s | §6; HD-8 measures hit rate |
| BLE wide scan (reacquisition) | 70 s; ≤ 1 per 30 min for the whole device | Coexistence; one scan serves every sensor |
| **BLE duty cap** | Total scan time ≤ 10 % of any rolling hour | One rule for all BLE (tracking, retries, scans). Over the cap, a window is skipped and counted as a miss. |
| Wi-Fi | Associated, light sleep, DTIM 3 | Self-heating; HA latency bound in §7.2 |
| HA publishes | On change, ≥ 10 s apart per entity, plus a heartbeat every 5 min | Broker and HA load |
| Wi-Fi reconnect | Backoff 30 s doubling to a 60 s cap | — |
| Screen | Per UX; backlight timeout is the self-heating lever | HD-9 |

Removed with steal mode: the 40 J/h BLE bucket, per-tier caps, reads
withdrawn during calls, reconnect throttling for energy, and minimal frames.
Q-B1 (control from the built-in sensor during calls) is closed. With 2-minute
BLE reads, a BLE control source is fresh enough for forced air.

Every activity is counted per hour in diagnostics (radio time, wake count,
kick count, kick-interval histogram). Bench work compares those counts with
this table.

---

## 2. Shared state map (firmware, UI and HA use the same signals)

This is the single contract for delta finding 14. The UI and HA render these
signals and derive nothing themselves.

### 2.1 Top-level signals

| Signal | Values | Owner |
|---|---|---|
| `profile` | `direct`, `demand` | installer |
| `delivery` | `forced_air`, `radiant` | installer |
| `power_source` | `c_direct`, `c_adapter` (installer setting; bench: `dc_injected`) | installer + hardware link |
| `terminals` | set ⊆ {W1, Y1, G}; in `c_adapter`, Y1 and G share the YG line | installer |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` only if G is configured) | user, HA |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | §2.4 | power manager |
| `ac` | `present`, `absent`, `unknown` (§2.3) | L4 |
| `frost` | `disabled`, `armed`, `active` | L3 |
| `call[ch]` for each configured logical ch | §2.2 | L3 + L4 |
| `out[ch]` | §2.3 / §2.8 | L4 |
| `hold[ch]` | `{kind ∈ timer, condition, none; reason; remaining_s?}` | L3 |
| `source` | `{id, value, age_s, state ∈ fresh, stale, fallback, none}` | L1 |
| `ota` | §2.5 | OTA manager |
| `alerts[]` | §5.4 | L3 |
| `ha_link` | §7.2 | HA client |
| `last_change` | `{origin ∈ local, ha, frost, installer; at}` | L3 |

The **effect query** `preview(mode', setpoint') → {per-channel call, hold}` is
a pure function of L2 and L3 on the current state. The UI uses it for the
predicted-effect line without acting (UX §8).

### 2.2 Call state per logical channel

Names follow the UX vocabulary (UX §4.0) so that no translation layer can
drift.

| `call[ch]` | Output commanded | Meaning | UX word |
|---|---|---|---|
| `NOT_CALLING` | off | No demand | Not calling |
| `WAITING` | off | Demand present, held only by thermostat-owned timers; `remaining_s` exact | Waiting |
| `HELD` | off | Demand present, blocked by a condition with no fixed end (reason) | Held |
| `CALLING` | on | Commanded on; evidence in `out[ch]` | Calling for … (§2.3) |
| `ENDING` | on | Demand ended, held on by min-run, `D_MIN_ON` or fan overrun; `remaining_s` exact | Ending |
| `FAULTED` | off | Channel latched by a fault (§5) | Output fault / Unavailable |

**WAITING ↔ HELD** (delta finding 7):

- When a timer and a condition both hold a demand, the state is `HELD`. The
  condition is what the user can act on, and its end time is unknown. Timers
  keep running underneath. `hold` carries the condition reason and, as a
  secondary field, the longest remaining timer.
- When the condition clears (after its own hysteresis): if a timer still runs,
  the state becomes `WAITING`. Otherwise prerequisites are checked (§3.5) and
  the state becomes `CALLING`.
- When a timer expires while a condition holds, the state stays `HELD`.
- If demand drops while `WAITING` or `HELD`, the state becomes `NOT_CALLING`.
  If demand rises again, timers are re-evaluated, not restarted.

All `remaining_s` values are exact (timers). There are no estimated holds: the
v1 `R_CHARGING` estimate was removed with steal mode, which also answers UX
§8.8 concern 3.

### 2.3 Output confidence: switched channels (W1 always; Y1 and G in `c_direct`)

This section covers each switched channel, using the read-back of study v3 §8.4. Each channel switch has
a polarity-resolved sense across it, with a "seen" detector. `SEEN` means line
voltage appeared across the **open** switch within the last t_seen = 20 ms.
With the master closed, a conducting channel shows no `SEEN`. With the master
open, the pre-close test (PCT) evaluates the senses.

**Device-level AC signal** `ac`:

- `present` when the last PCT, or a present off channel with the master closed,
  showed `SEEN` on both polarities, or when R–C is present (always the case
  while powered by C).
- `absent` when the last PCT signature was "nothing seen" and R–C is also
  absent.
- `unknown` when no reference exists.

Because every supported power mode has C, the R–C sense is an AC reference
whenever the device is powered from the installation. `ac = unknown`, and
therefore `on_unconfirmed`, arise only on the `dc_injected` bench.

| Commanded | Read-back [study §8.4] | `ac` | `out[ch]` | Firmware response | UI/HA |
|---|---|---|---|---|---|
| on | not seen | present | `on_confirmed` | none | "Calling for …" |
| on | not seen | unknown (bench only) | `on_unconfirmed` | Keep commanding; A70 after 10 min [proposal] | "… call sent · can't confirm" |
| on | seen, either polarity, after blanking | — | `tripped` | Hardware trip **M7** in ≤ 25 ms; firmware classifies (§5.2) | Output fault |
| off | seen, both polarities | present | `off_confirmed` | none | — |
| off, master closed | not seen, or one polarity | — | `tripped` | Hardware trip **M6** in ≤ 25 ms; firmware classifies (§5.2) | Output fault |
| off, master open | PCT healthy | present | `off_confirmed` | none | — |
| off, master open | PCT: this channel's sense not seen, or one polarity | present | `tripped` | **M5**: PERMIT denied; `F_STUCK_ON_x` latched | Output fault |
| off | PCT "nothing seen", R–C absent | absent | `off_no_ac` | No trip; device-level A71 after 60 s | "No 24 V detected" |
| off | PCT "nothing seen", R–C present | present | `tripped` (all present) | Every load open: commissioning fault E22 [study §8.4] | Output fault |
| any | from a REQ or master edge until resolved | — | `settling` | Bounded by `T_SETTLE_MAX` | Previous word |
| channel not present | ignored | — | `not_present` | Excluded from trips and from `ac` (PRESENT mask) [study §8.2] | Hidden |

Answers to UX §8.8:

- **Concern 7, bounded `t_settle`.** Hardware blanking is 25 ms and t_seen is
  20 ms, so the hardware decides within about 50 ms of an edge [study
  §8.4–8.5]. Firmware samples at the next fast tick after ≥ 50 ms.
  `T_SETTLE_MAX` is 2 fast ticks (≤ 2.72 s at the window maximum). A channel
  that is still unresolved after that contradicts the hardware contract, so
  firmware raises `F_READBACK_HW` (E16, latched, §5.2). The UI stops holding
  the previous word at that point.
- **Concern 8, A71 is device-level.** `off_no_ac` is never set for one channel
  alone. It derives from `ac = absent`, so every present channel takes it at
  once, and A71 is raised after `ac = absent` has lasted 60 s [proposal]. This
  matches UX's rule. A single channel whose sense is missing while others see
  AC is M5 (`tripped`), never `off_no_ac`. In practice, with C power, losing AC
  means losing C, so A71 almost always coincides with C loss (§2.4).

Rules:

- **An absent or unconfigured channel never looks like a short.** Firmware
  writes the PRESENT mask from the installer configuration only while ARM is
  clear, and reads it back every fast tick (M12).
- **Commissioning check:** a channel can be configured only if a PCT with all
  outputs off shows its sense `SEEN` on both polarities. That proves a load
  path exists. After that, a missing sense means a short **or** an open load.
  The two cannot be told apart and are treated as a short (M5, conservative)
  [study §8.4].
- `on_confirmed` means the switch conducts and AC is present. It does not mean
  the load draws current or the equipment runs.
- While idle, with the master open, firmware evaluates the PCT signature
  passively every full tick, without requesting PERMIT, to keep `ac` and
  `off_confirmed` current. Whether a passive read needs the TEST line is HD-3.

### 2.4 Power state

The power modes are **C direct** and **C via adapter**, plus the bench mode.
Thresholds and detection times come from hw-electronics (HD-4).

| `power` | Entry | Calls | Radio, screen, OTA | UI/HA |
|---|---|---|---|---|
| `dc_injected` | Rev A bench: logic rail from isolated DC (configuration flag) | Normal | Normal | "Bench power" |
| `c_ok` | `power_source` setting, hardware link and detected supply agree; R–C present. In `c_adapter`, also the adapter link is healthy (§2.8) | Normal | Normal | "Powered by C wire" / "Powered by adapter" |
| `c_lost` | R–C absent for ≥ `T_C_LOST` [HD-4], or adapter link lost in `c_adapter` (§2.8) | **All off at once** (protective stop, min-run ignored, frost included); ARM cleared by firmware | Persist state; one alert publish **only if** a hold-up reserve exists and Wi-Fi is up [HD-4] | A21 (persistent) |
| `c_mismatch` | Setting, link and detected supply disagree | ARM refused (commissioning fault) | Normal if powered | E22 |
| `brownout` | Logic-rail supervisor (M2) | Off (hardware) | — | — |

C-loss behaviour (lead ruling):

- Outputs are safe all-off. Firmware does not try to keep a call running on any
  residual energy. On C loss the equipment side has most likely lost power too
  (Sun Peaks: transformer down; adapter mode: adapter or furnace supply down).
- **Hold-up reserve:** whether one exists, and how many milliseconds or joules
  it gives, is hw-electronics' (HD-4). If it exists, firmware spends it in this
  order:
  1. ARM clear and REQ low (already done by hardware if the rail falls).
  2. Persist the `c_lost` alert and timestamps.
  3. If Wi-Fi is associated and the reserve allows, publish one alert at QoS 1.
     The report level only reaches `sent_to_broker` if a PUBACK arrives (§7.3).
- With no reserve, the rail drops and M2 applies. At the next boot, firmware
  raises A21 "power was lost" from the reset reason and the persisted power
  history, and it reports A21 then. A21 is raised on every boot whose reset
  reason is power loss, so the outage is reported, late but not silently.
- **C returns:** boot rules apply (§3.8): full lockout, `BOOT_HOLD`, PCT.
  Brief dips shorter than `T_C_LOST` that do not brown out the rail are logged
  only.
- There is no fallback to any other power source. The v1 steal fallback and
  `store_only` state are removed.

### 2.5 OTA state and admission

| `ota` | Meaning |
|---|---|
| `idle` | — |
| `downloading(pct)` | Image being written to the inactive slot through flash slots (§1.2) |
| `ready_wait_idle` | Image verified; waiting until no channel is calling and no demand is active (frost included) |
| `restarting` | All calls off; rebooting |
| `verifying` | New image running; self-test not yet passed (§5.5) |
| `rolled_back(ver)` | Previous image restored; alert A30 |

**One rule for all power states:**

- Download is allowed at any time in `dc_injected` and `c_ok`.
- Restart happens only when every channel is `NOT_CALLING` and no demand is
  pending (frost included). It is never during `ENDING`.
- In `c_lost`, `c_mismatch` or `safe_mode`, there is no download or restart.
  The exception is safe-mode recovery by the installer (§5.3).

There is no energy test. The "store ≥ 80 %" and joule rules are removed.

### 2.6 Off, frost floor and safe mode

All temperatures are stored and computed in **°C** with 0.1 °C resolution.
Setpoints, including `FROST_SP`, are stored in °C and shown in the device unit:
whole °F (1 °F step) or a 0.5 °C step, converted (round half up) for display
only. This answers UX §8.8 concern 5. `FROST_SP` defaults to 7.0 °C (shown as
45 °F) at Sun Peaks and 5.0 °C (41 °F) at Mercer Island, range 4–12 °C
[proposal, Q-F4].

| Situation | Heat calls | Cool/fan calls | Shown |
|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | "Off" |
| `mode = off`, frost `armed` | Only if the frost floor triggers (§3.6) | none | "Off · frost protection 7 °C" (or "45 °F") |
| `mode = off`, frost `active` | W1 `CALLING` with reason `R_FROST` | none | "Off · calling for heat (frost protection)" + alert A60 |
| `mode = cool` or `fan`, frost `active` | W1 per §3.6 (cooling ends first) | Cooling `HELD` with `R_FROST`; G stays on in fan mode | as above |
| `control = safe_mode` | **none, frost included** | none | Alert E21; all off |
| `power` ∈ {`c_lost`, `c_mismatch`, `brownout`} | none, frost included | none | A21 / E22, or dark |

- **Safe mode stays all-off.** There is no frost-only path. The lead and the
  reviewer closed Q-F3 that way.
- The frost floor is a supplement. It is not freeze protection (§5.7).

**HA representation of frost while Off (decided; UX §8.8 concern 4).**
`hvac_mode` stays `off`, because that is the user's choice. HA must not be
able to "restore" heat from it. `hvac_action` is `heating` while the frost call
is `CALLING`. Two things make this legible:

1. The climate attribute `call_reason` (`demand` or `frost`) is **mandatory**
   whenever `hvac_action` is not `off` or `idle`.
2. A dedicated `binary_sensor.<name>_frost_protection_active` (device class
   `heat`) exists on every profile with a heat output, so dashboards and
   automations never have to read attributes.

Reporting mode `heat` was rejected. It misstates the user's setting, and an HA
restore-state or scene could write it back as a real mode change. Rendering on
the default HA thermostat card is tested in §9.2 group 11 and §9.3.

### 2.7 Configuration and commissioning

- Profile, terminals, `power_source`, delivery type, units, frost settings and
  the dew-point configuration are **installer settings**. They are
  PIN-protected on the device and not writable from HA unless the installer
  allows it.
- Validation:
  - The direct profile needs at least one of W1/Y1.
  - The demand profile rejects G.
  - `c_adapter` requires the direct profile with Y1 (Mercer Island's case);
    whether it may carry G alone is [adapter].
  - The commissioning check (§2.3, §2.8) must pass for each configured
    channel.
  - The `power_source` setting, the link and the detected supply must agree.
- `control = commissioning` while installer settings are edited or checked: ARM
  is clear and all outputs are off. Leaving commissioning applies boot rules
  (full lockout, §3.8).

### 2.8 Adapter mode: the multiplexed Y/G line [adapter]

In `c_adapter`, W1 stays a switched channel (§2.3). Y1 and G reach the
equipment through one conductor to the adapter, which decodes it and drives
the furnace's Y and G terminals. The exact encoding comes from hw-electronics.
This section fixes what firmware does with it, and what firmware needs the
encoding to guarantee (gaps G8–G14, §5.6).

**Mapping:** L4 maps the logical pair (Y1, G) to one line state:

| Logical | Line state `yg` |
|---|---|
| Y1 off, G off | `idle` |
| Y1 off, G on | `fan` |
| Y1 on (G on) | `cool` |
| Y1 on, G off | **not representable** [required of the encoding, G8] |

The W1/Y1 interlock now spans the W1 switch and the `cool` line state. The
hardware interlock and break-before-make must prevent `cool` while W1 is
enabled, exactly as for two switches [G10].

**Confidence: what the thermostat can and cannot see.** The thermostat can read
back what it puts on the line. Without a back-channel it cannot see the
adapter's decode or the adapter's relays. `out[Y1]` and `out[G]` in adapter mode
therefore carry a scope as well as a confidence:

| Evidence | `out[ch]` | `confirm_scope` | UI/HA |
|---|---|---|---|
| Adapter feedback reports the decoded state equal to the command (if the encoding has a back-channel [G12]) | `on_confirmed` / `off_confirmed` | `adapter` | "Calling for cooling" |
| Line read-back equals the commanded code; no adapter feedback exists | `on_line_only` / `off_confirmed` | `line` | "Calling for cooling · sent to adapter" [hw-ux owns the words] |
| Line read-back differs from the command after `T_SETTLE_MAX` | `tripped` | `line` | Output fault (E24) |
| Adapter feedback differs from the command | `tripped` | `adapter` | Output fault (E24) |
| Adapter link lost (no heartbeat or carrier, per encoding) | `c_lost` (§2.4) if the adapter also supplies C; otherwise `tripped` | — | A21 or E24 |

- `on_line_only` is never shown as "confirmed". It is not a fault and does not
  raise A70. It is the normal steady state in adapter mode without feedback. UX
  decides whether the plain "Calling for cooling" is acceptable when the
  scope is visible in details (Q-A2).
- Firmware's recommendation to hw-electronics is that the adapter report its
  decoded state (G12). Without that, a welded adapter relay or a stuck decoder
  cannot be detected by the thermostat at all. Containment for those faults
  must then sit in the adapter (G13).

**Sequencing in adapter mode:**

- G first: `idle` → `fan`, then `fan` → `cool` once `fan` is confirmed at the
  available scope for ≥ 1 s (line or adapter). This holds even if the encoding
  makes Y-without-G impossible, because it keeps the blower-first order of
  §3.5.
- End of a cooling call: `cool` → `fan` for `FAN_OVERRUN`, then `idle`.
- All Y1 timers (`Y_MIN_OFF`, `Y_MIN_RUN`, `Y_CYCLES`, `CHANGEOVER`) apply to
  logical Y1 unchanged.

**Fail-safe requirements on the encoding (for hw-electronics; firmware cannot
provide them):**

- G9: an open line, a shorted line, an unknown code, a thermostat reset,
  watchdog or brown-out, or loss of the thermostat's drive must each decode to
  `idle` at the adapter within a stated bound `T_A_FAILSAFE`.
- The thermostat's master cut-off and ARM must be able to force the line to
  `idle`. ARM clear must reach the line driver in hardware, not through
  firmware.

---

## 3. Control behaviour per profile

### 3.1 Modes

| Mode | Direct | Demand |
|---|---|---|
| Heat, Cool, Off | ✓ | ✓ |
| Fan (fan-only) | ✓ only if G is configured | — (no G) |
| Auto | not in v1 [open, UX] | not in v1 |

### 3.2 Direct equipment profile (Mercer Island; `c_adapter` expected)

Mercer Island has no C wire, so it is expected to use the adapter (§2.8)
[open: confirmed by electronics' concept].

Hysteresis, forced air [proposal]:

| Parameter | Value |
|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / T_ctrl ≥ SP + 0.2 °C |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / T_ctrl ≤ SP − 0.2 °C |

Protection timers [proposal; replace with OEM values, Q-T1]:

| Timer | Value | Applies |
|---|---|---|
| `Y_MIN_OFF` | 5 min | After every Y1 off, and from every boot |
| `Y_MIN_RUN` | 5 min | Ends on satisfaction or user change; never on a protective stop |
| `Y_CYCLES` | ≤ 3 starts / rolling 60 min | Extra starts are `WAITING` (cycle limit) |
| `W_MIN_RUN` | 4 min | As `Y_MIN_RUN` |
| `W_MIN_OFF` | 2 min | After every W1 off, and from every boot |
| `CHANGEOVER` | 5 min after the last W1 or Y1 off before the other starts | Both directions; in addition to `Y_MIN_OFF` and the hardware 50 ms break-before-make |
| `BOOT_HOLD` | 60 s | All channels |
| `FAN_OVERRUN` | 0 s default, range 0–300 s | G after a Y1 call ends |

Fan: the furnace board runs the blower in heat [assumption, Q-T1]. G is
asserted for cooling and fan-only, and with heat only if the installer sets
"fan with heat".

Mode changes mid-call:

- Heat→Off and Cool→Off go through `ENDING` until min-run is met.
- Heat↔Cool ends the old call via `ENDING`. The new call is then `WAITING` for
  `CHANGEOVER` (and `Y_MIN_OFF` for Y1).
- Fan→Off turns G off immediately.
- Cool→Fan: Y1 goes through `ENDING` and G stays on.
- Min-run applies to user changes and never to protective stops.

### 3.3 Demand signal profile (Sun Peaks; `c_direct`)

| Parameter | Value [proposal] |
|---|---|
| Heat demand on / off | T_ctrl ≤ SP − 0.3 °C / ≥ SP − 0.1 °C |
| Cool demand on / off | T_ctrl ≥ SP + 0.3 °C / ≤ SP + 0.1 °C |
| `D_MIN_ON` | 20 min. Overridden by user Off (not equipment protection) and by any protective stop. |
| `D_MIN_OFF` | 10 min, and from every boot |
| Heat ↔ cool changeover | 60 min, **subject to the zone controller / ECO-0600 rule [open, Q-T3]**; the plant's rule wins |
| `BOOT_HOLD` | 60 s |

There are no compressor timers and no plant protection [req].

### 3.4 Precedence (highest first)

1. Hardware: reset, brown-out, watchdog, ARM, interlock, break-before-make,
   PCT/PERMIT, mismatch trips (M1–M12), and the adapter fail-safe decode
   (G9).
2. `power` ∈ {`c_lost`, `c_mismatch`} → all off (§2.4).
3. `control = safe_mode` → all off (§5.1).
4. Channel faults → latched off per §5.
5. Protective conditions → immediate stop, min-run ignored:
   - dew-point inhibit (§4);
   - invalid T_ctrl for heat and cool calls (fan-only continues);
   - G not confirmed during cooling (`F_G_OPEN`, §3.5);
   - a configuration change;
   - commissioning.
6. Frost floor heat demand (§3.6). It overrides mode, not levels 1–5.
7. Prerequisites and timers (§3.5, §3.2/3.3).
8. User mode/setpoint (local or HA, last writer wins).
9. L2 demand.

### 3.5 Start prerequisites (delta finding 7)

A channel moves to `CALLING` only when **all** of its rows hold in the same
full tick. Otherwise it is `WAITING` (timer rows) or `HELD` (condition rows).
The failing row with the highest precedence sets the reason.

| Prerequisite | W1 | Y1 | G | Kind | Reason if failing |
|---|---|---|---|---|---|
| `control = normal`, `power = c_ok` (or `dc_injected`), ARM set, boot self-test passed this boot | ✓ | ✓ | ✓ | condition | `R_NOT_READY` |
| Channel configured and not `FAULTED`; no latched fault that blocks all calls (M5 default, §5.2) | ✓ | ✓ | ✓ | condition | `R_FAULT` |
| `ac = present` (or `unknown` on the bench) | ✓ | ✓ | ✓ | condition | `R_NO_AC` |
| `BOOT_HOLD` elapsed | ✓ | ✓ | ✓ | timer | `R_BOOT` |
| Own min-off elapsed (`W_MIN_OFF` / `Y_MIN_OFF` / `D_MIN_OFF`) | ✓ | ✓ | — | timer | `R_MIN_OFF` |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer | `R_CHANGEOVER` |
| Other of W1/Y1 is `off_confirmed` | ✓ | ✓ | — | condition | `R_OTHER_ON` |
| `Y_CYCLES` not exceeded | — | ✓ (direct) | — | timer | `R_CYCLES` |
| Valid T_ctrl: source `fresh` or `stale` (frost: any frost-eligible valid source) | ✓ | ✓ | — (fan-only needs none) | condition | `R_NO_TEMP` |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition | `R_DP_RISK` / `R_DP_INPUT` |
| **Direct + G configured: G confirmed for ≥ 1 s** (switched: `on_confirmed`; adapter: `on_confirmed` or `on_line_only`) | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |

The v1 row "energy admission for cooling" is removed.

**G then Y1 sequence (direct, G configured; `c_direct`):**

1. With all Y1 prerequisites met except G, command G on. Y1 is `WAITING`
   with `R_FAN_FIRST` (transient, ≤ 2 s).
2. When G reads `on_confirmed` for ≥ 1 s, command Y1 on in the next fast
   tick.
3. If G is not conducting, the hardware trips (M7) within ≤ 25 ms. This
   produces `F_NO_RESPONSE_G` (E14), and cooling is `HELD (R_FAN_FAULT)`.
   E14 is raised only for this hardware-proven case.
4. **G `on_unconfirmed` cannot occur here (UX §8.8 concern 1).** While G is on,
   Y1 is present and off, and R–C is present, so an AC reference always exists
   (§2.3). If firmware nevertheless finds G neither `on_confirmed` nor tripped
   at `T_SETTLE_MAX`, that contradicts the hardware contract. It raises
   `F_READBACK_HW` (E16, latched), not E14, and cooling is
   `HELD (R_READBACK)`. The UI can therefore say "can't confirm" (E16) versus
   "fan output fault" (E14).
5. During a Y1 call, if G trips or stops being confirmed: protective stop of Y1
   (`F_G_OPEN`, min-run ignored).
6. End of the call: Y1 off first, then G after `FAN_OVERRUN`.

In `c_adapter`, the sequence runs on the line states of §2.8 with the same
reasons. A line or adapter mismatch gives E24 instead of E14.

### 3.6 Frost floor transitions (delta finding 7)

- `frost = armed` when enabled and a heat output exists. The input is the
  minimum of the valid frost-eligible sources. `FROST_SP` is per §2.6, with
  hysteresis ±0.5 °C.
- **armed → active** when T_frost ≤ FROST_SP − 0.5 °C:
  - Mode heat: no effect beyond a heat demand that already exists.
  - Mode off or fan: W1 demand with `R_FROST`, subject to §3.5.
  - Mode cool with Y1 `CALLING`: cooling demand ends and Y1 goes through
    `ENDING` (min-run is honoured; a few minutes do not matter for frost).
    Then `CHANGEOVER`, then W1. Cooling stays `HELD (R_FROST)` until frost
    clears. In the demand profile the 60 min changeover applies unless Q-T3
    sets a different plant rule.
  - Mode cool, Y1 not calling: cooling `HELD (R_FROST)`, W1 per §3.5.
- **active → armed** when T_frost ≥ FROST_SP + 0.5 °C and `W_MIN_RUN` /
  `D_MIN_ON` is met. The mode's own behaviour then resumes, including the
  changeover back to cooling.
- **Any → none:** with no valid frost-eligible source, frost cannot act. This
  is alert A10, and §5.7 applies.
- Frost never acts in safe mode, `c_lost`, `c_mismatch` or with a latched
  fault that blocks all calls. At Sun Peaks the last case matters: Q-M2.

### 3.7 (removed) Steal-mode cooling admission

Removed by the scope change: no store-powered cooling, no T_max, no
`R_POLICY_UNSET`, no `R_CHARGING`. Q-P1 is withdrawn.

### 3.8 Reboot and power-loss recovery

- Outputs are off in hardware during reset and boot. In adapter mode the line
  is `idle` (G9). Nothing is requested before `BOOT_HOLD` and the boot
  self-test (§5.5).
- Every boot counts as "every channel just stopped". All min-off and
  changeover timers start at boot. No persisted timestamp may shorten a lockout
  (no RTC is assumed, HD-5).
- Persisted state: mode, setpoints, source selection, alerts (§5.4), reset
  reasons, power history (for A21), boot counter, cycle counters, latched
  faults and re-arm counts.
- Reboot loop: ≥ 3 unplanned resets in 30 min [proposal] → A50. If the new OTA
  image is unconfirmed, it is rolled back. If the loop continues on the
  rolled-back image, the device enters safe mode. Resets caused by power loss
  (A21) do not count towards the loop.

---

## 4. Dew-point backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point [req].
The backstop is for other radiant sites, and at Sun Peaks it is a second line
of protection. **This spec does not promise that it will not trip at Sun
Peaks** (delta finding 7). With only a fixed commissioned surface bound, it can
trip on humid days that the valve handles. It also trips whenever its inputs
are too old.

### 4.1 Inputs and maximum ages

Each input has its own **safety maximum age**. This is separate from the
display thresholds (amber, fallback), which do not apply here.

| Input | Source | Max age `DP_MAX_AGE` [proposal] | Rationale |
|---|---|---|---|
| Air T and RH, raw, from the **same** sensor | Built-in SHT4x | 2 min | 3 missed 30 s reads |
| | BLE sensor flagged "humidity source" | 6 min | 2 missed 2-min reads |
| Surface bound T_surf, measured | Wired probe [HD-7/open] | 2 min | As built-in |
| | BLE probe | 6 min | As BLE |
| Surface bound T_surf, commissioned | Installer value plus a commissioning record (value, basis, who, date) | No age; invalid if the record is missing | Fixed bound |

The dew point is calculated from raw T and RH taken from one sensor in one
read. Self-heating compensation is **not** applied first, because self-heating
moves T and RH together and leaves the dew point almost unchanged (bench check,
HD-6).

Stated assumption: the humidity of the zone air at the chosen sensor
represents the air at the cooled surfaces of that zone. Main-floor humidity is
not surface-specific, and humidity alone cannot prove the margin.

### 4.2 Margin, hysteresis, enable

`T_dp = Magnus(T_raw, RH_raw)` with a = 17.62 and b = 243.12 °C, and
`margin = T_surf − T_dp`. Sensitivity: about 0.26 °C per %RH at 25 °C and
60 % RH [derived].

| Parameter | Value [proposal] |
|---|---|
| Inhibit when margin < `DP_MARGIN_ON` | 2.0 °C |
| Release when margin ≥ 3.0 °C, continuously for 15 min | Hysteresis 1.0 °C, hold 15 min |
| Enable | Demand profile with radiant cooling: on by default; installer may disable (logged). Direct/forced air: off and hidden. |

### 4.3 Missing or old inputs

If any input is past `DP_MAX_AGE`, faulted or missing (no commissioning
record), cooling is `HELD (R_DP_INPUT)` with alert A41. This is separate from
`R_DP_RISK` (alert A40). Neither can be overridden from the UI or HA. Heating
is never affected, and the backstop never adds a demand.

---

## 5. Faults and responses (aligned to the fault matrix)

### 5.1 Two classes

| Class | Rule |
|---|---|
| **Control untrustworthy** → `safe_mode` | All calls off, frost included. Persistent alert. Re-arm per §5.3. |
| **Inputs or network degraded** | Keep controlling on the best valid source. Frost stays armed. Actionable alerts. |

### 5.2 Firmware response per matrix row (study v3 §8.5)

- "HW" is the independent hardware path.
- "FW" is firmware's response. It is always a second path and never the only
  containment.
- Deadlines, latches and re-arm classes are the matrix's.
- Firmware's own ARM clear (when it detects a condition first) happens within
  one fast tick (≤ 1.36 s). It is a second path only.

| Row | Fault | HW containment [study] | FW detection | FW response | Re-arm [study] | Alert |
|---|---|---|---|---|---|---|
| M1 | MCU hang, wrong task feeding, PWM on WDI | TPS3430 WDO → ARM cleared, ≤ 1.84 s | Next boot: reset reason | Count towards the reboot loop (§3.8) | AUTO after reboot and self-test | A50 if looping |
| M2 | Logic-rail brown-out / POR | Supervisor, ≤ 50 µs | Next boot: reset reason + power history | Boot rules | AUTO | A21 |
| M3 | Store empty | **Removed by scope** (no energy store) | — | — | — | — |
| M4 | Primary interlock fails (W1 and Y1/`cool` enables both high) | Redundant AND, ≤ 20 µs | Fault register | `safe_mode`, `F_INTERLOCK` | INSTALLER | E11 |
| M5 | Shorted channel switch/TVS/drive, or open load, before a call | PCT denies PERMIT: zero call, zero overlap | PCT signature | `F_STUCK_ON_x` latched; channel `FAULTED`; **all calls blocked** (study default) | ACK + PCT pass; a 2nd within 24 h → INSTALLER | E12/E13/E14 |
| M5b | Shorted master, master TVS or master drive | PCT | Signature "MS not seen, CS seen" | `F_MASTER_SHORT`; ARM refused → `safe_mode` | INSTALLER | E10 |
| M6 | Uncommanded conduction during another call | Mismatch trip, ≤ 25 ms | Fault register, then a PCT with the master open | Classify: short signature → `F_STUCK_ON_x` (as M5); healthy → `F_AC_INTERRUPT`; nothing seen → `ac = absent` (A71) | `F_STUCK_ON`: ACK (2nd in 24 h: INSTALLER). `F_AC_INTERRUPT`: AUTO ≤ 3 per 24 h, then ACK | E12–E14 / A72 |
| M7 | Commanded channel not conducting | Mismatch trip, ≤ 25 ms | Fault register; self-test clamp | `F_NO_RESPONSE_x` latched; a stuck-high detector → `F_READBACK_HW` | ACK | E12–E14 / E16 |
| M8 | Bus overcurrent | Shunt comparator, ≤ 10 µs | Fault register | `F_OVERCURRENT`; `safe_mode` | INSTALLER | E17 |
| M9 | Switch-block overtemperature | NTC comparator, ≤ 1 s | Fault register | `F_OVERTEMP` | ACK below 70 °C | E18 |
| M10 | Dead-time timer short | — | Boot and daily self-test in TEST mode | ARM refused; `safe_mode` | INSTALLER | E19 |
| M11 | Watchdog stuck "OK" | — | Boot self-test (deliberately late kick) | ARM refused; `safe_mode` | INSTALLER | E15 |
| M12 | PRESENT register ≠ configuration | — | Every fast tick | `safe_mode` | INSTALLER | E23 |
| M13 | Harvest overcurrent | **Removed by scope** (no harvest) | — | — | — | — |
| M14 | TVS open | None in service | — | — (latent; bench T-F10) | — | — |

Firmware-only rows (not hardware trips):

| Fault | Detection | Response | Re-arm | Alert |
|---|---|---|---|---|
| C lost | R–C absent ≥ `T_C_LOST`, or adapter link lost (§2.4, §2.8) | All off, ARM clear, persist, one publish if a reserve allows | AUTO when C returns (boot rules) | A21 |
| C / link / setting mismatch | Commissioning and every full tick | ARM refused | INSTALLER | E22 |
| `F_READBACK_HW` | `T_SETTLE_MAX` exceeded, clamp self-test, impossible state (§2.3, §3.5) | Latched; channel `FAULTED`; all calls blocked | INSTALLER | E16 |
| `F_G_OPEN` | G trips or stops being confirmed during cooling | Protective stop of Y1 (min-run ignored) | AUTO when G is confirmed again; > 2 in 24 h → ACK | E14 or E24 |
| Adapter line or feedback mismatch [adapter] | §2.8 | Line to `idle`; Y1/G `FAULTED` | ACK; 2nd in 24 h → INSTALLER [proposal; the matrix may set this] | E24 |
| Reboot loop | §3.8 | Rollback, then `safe_mode` | INSTALLER | A50 / E21 |
| Settings corrupt | §5.5 | User: defaults. Installer: `safe_mode` | — / INSTALLER | info / E20 |

Overlap: zero in normal operation. For a single fault that starts mid-call,
the overlap is ≤ 25 ms, once, then latched (study §8.6). Firmware takes no
credit for containing overlap. In adapter mode the overlap bound between W1
and `cool` is G10.

### 5.3 Latch and re-arm authority (study v3 §8.5)

| Class | Who | Conditions |
|---|---|---|
| **AUTO** | Firmware | The condition has cleared and a PCT passes |
| **ACK** | User or installer on the device. HA only through an acknowledge button that the **installer enabled** (default: disabled) | The condition has cleared and a PCT passes. The acknowledgement is logged with its origin. |
| **INSTALLER** | Service menu on the device (PIN). Never HA. | Condition gone, and the boot-style self-test passes (watchdog miss test, dead-time test, PCT, read-back clamp). The fault log is shown on screen. |

- Every re-arm applies the boot lockout timers (§3.8).
- Escalations: M5 a second time within 24 h → INSTALLER. `F_AC_INTERRUPT`
  more than 3 times in 24 h → ACK. `F_G_OPEN` more than 2 times in 24 h → ACK.
- v1's "installer only, never HA" rule is replaced by the matrix classes. HA
  can perform ACK only when the installer has explicitly enabled it.

### 5.4 Alerts (persisted, shared with UI/HA)

`alert{code, severity, started_at, cleared_at?, acked, report ∈ {not_sent,
sent_to_broker, ha_acknowledged}, reported_at?}` is stored in NVS (A/B with
CRC). It survives restart and power loss (UX §4.17). `reported_at` is set
**only** on `ha_acknowledged` (§7.3).

Code table (numbers kept stable; hw-ux owns the wording):

| Code | Alert | Class |
|---|---|---|
| A10 | No valid temperature: heat and cool calls off (fan-only continues) | degraded |
| A11 / A12 | Built-in sensor fault / BLE sensor lost | degraded |
| A20 | (retired: energy stop; steal mode removed) | — |
| A21 | Power lost (C wire or adapter); raised at loss if possible, otherwise at the next boot | degraded |
| A30 | Update rolled back | info |
| A40 / A41 | Dew-point backstop holding cooling / input too old or missing | degraded |
| A50 | Repeated restarts | degraded → safe mode |
| A60 | Room cold (frost floor active or T below limit) | degraded |
| A61 | Heat demand not effective (§5.7) | degraded |
| A70 / A71 | Can't confirm calls (bench only, §2.3) / no 24 V detected | degraded |
| A72 | 24 V interrupted during a call (`F_AC_INTERRUPT`) | degraded |
| E10 | Master cut-off fault (M5b) | untrustworthy |
| E11 | Interlock fault (M4) | untrustworthy |
| E12 / E13 / E14 | W1 / Y1 / G output fault (M5, M6, M7, `F_G_OPEN`) | channel |
| E15 | Watchdog self-test failed (M11) | untrustworthy |
| E16 | Read-back hardware fault (`F_READBACK_HW`) | untrustworthy |
| E17 / E18 / E19 | Overcurrent (M8) / overtemperature (M9) / dead-time fault (M10) | untrustworthy / channel / untrustworthy |
| E20 | Installer configuration invalid | untrustworthy |
| E21 | Safe mode | untrustworthy |
| E22 | C wire / link / settings mismatch, or commissioning failure | untrustworthy |
| E23 | Output configuration mismatch (M12) | untrustworthy |
| E24 | Adapter line or adapter fault [adapter] | channel |

### 5.5 Persistence, OTA self-test

- NVS records (installer A/B, user A/B, alerts, counters, power history)
  carry a schema version, a sequence number and CRC32.
  - Both user copies bad → defaults plus an info alert; control continues.
  - Both installer copies bad → E20, `safe_mode`.
- Writes are debounced (30 s) and go through flash slots (§1.2).
- Boot self-test:
  - settings valid;
  - watchdog late-kick test (M11);
  - dead-time test in TEST mode (M10);
  - PCT, including the master check (M5/M5b);
  - read-back clamp test;
  - PRESENT mask readback (M12);
  - adapter link check in `c_adapter` [adapter];
  - one built-in sensor read.
- An OTA image is marked valid only after this passes and the control loop has
  then run 10 min with no fault of the untrustworthy class. Otherwise it is
  rolled back and A30 is raised.

### 5.6 Gaps: what the v1 gaps became, and what electronics still owes

Closed by study v3:

| Gap | Status |
|---|---|
| G1 observable master proof test | Closed: PCT signature, M5b |
| G2 trip sources and deadlines | Closed: matrix |
| G3 single-fault overlap | Closed: ≤ 25 ms once, then latched (§8.6) |
| G4 shorted TVS and fuse | Closed: no fuse credit; M5/M6 |
| G5 `t_settle`, AC reference | Mostly closed: t_seen 20 ms, blanking 25 ms; R–C is a reference. Open: whether a passive PCT read needs TEST (HD-3) |
| G6 master latch | Closed: ARM cleared until re-arm; AUTO/ACK/INSTALLER |
| G7 absent channels | Closed: PRESENT mask |

New, from the scope change (power-architecture.md and the adapter concept):

| Gap | Needed |
|---|---|
| G8 | The Y/G encoding has no Y-without-G state, or the adapter sequences G before Y itself. |
| G9 | Fail-safe decode to `idle` for an open or shorted line, an unknown code, a thermostat reset, watchdog or brown-out, or loss of drive, within a stated `T_A_FAILSAFE`. ARM clear must force `idle` in hardware. |
| G10 | The W1 ↔ `cool` interlock and break-before-make across the thermostat and the adapter, with the overlap bound for a single fault. |
| G11 | Line read-back at the thermostat: what is sensed, settling, and which mismatches trip in hardware (the M6/M7 equivalents for the line). |
| G12 | Whether the adapter reports its decoded state (recommended). Without it, `confirm_scope = line` is the most firmware can claim. |
| G13 | Containment for adapter-side faults (welded relay, stuck decoder) that the thermostat cannot see. |
| G14 | C-loss detection (`T_C_LOST`), whether any hold-up reserve exists and its size, and how an adapter-link loss is signalled (§2.4). |
| G15 | The updated matrix rows replacing M3/M13 and adding the adapter, with IDs firmware can key to. |

### 5.7 Per-site response and limits

| Event | Mercer Island (direct, `c_adapter`, occupied, mild) | Sun Peaks (demand, `c_direct`, may be unoccupied, freeze risk) |
|---|---|---|
| Thermostat power loss (C or adapter) | All off. A21 at loss if a reserve allows, else at the next boot. | Same. **Freeze risk is not managed by the thermostat.** |
| Power returns | Boot hold, full lockout, persisted mode resumes | Same; frost armed after the boot hold |
| Repeated reboot | Rollback, then safe mode (all off) | Same. **Freeze risk.** |
| Bad user settings | Defaults, frost armed, info alert | Same; the installer frost setting is kept |
| Bad installer settings | E20, safe mode | Same. **Freeze risk.** |
| Selected sensor stale | Fallback (§6.4) | Same |
| No valid temperature | A10: heat and cool calls off, fan-only continues | A10. **Freeze risk** unless HD-7 exists |
| Output fault (M5–M7) | Channel latched; all calls blocked (M5 default); ACK re-arm | Same. **An open Y1 load blocks frost heat (Q-M2).** |
| Adapter fault [adapter] | E24; Y1/G off; heat continues | — |
| Furnace / plant lockout | Not detectable; A61 after 45 min | Not detectable; A61 after 6 h, A60 |
| Wi-Fi / HA lost | Control unaffected; no remote alerts | Same; **no remote alerts from the thermostat** |

A61 (heat not effective): heat `CALLING` for 45 min (forced air) or 6 h
(radiant) [proposal] with a T_ctrl rise < 0.2 °C → alert only. The call
continues.

**What the thermostat cannot guarantee:**

1. Heating or alerting while it has no power, is resetting, is in safe mode,
   or has no valid temperature. On C loss, the alert may only be sent after
   power returns.
2. That any equipment runs. Read-back shows the thermostat's own switch or
   line (§2.3, §2.8). In adapter mode without feedback it does not even show
   the adapter relays.
3. Detection of equipment lockouts, or of pipes freezing where it has no
   sensor.
4. Alert delivery without Wi-Fi, HA, the site uplink and a notification path.
   `ha_acknowledged` means that HA processed the alert, not that a person was
   told.
5. That all outputs off is thermally safe at an unoccupied cold site.

**Sun Peaks installation hold** until independent freeze protection and
alerting, a named responder and a maximum notification time are verified
[req; the site hold remains].

---

## 6. BLE room sensors

With C power, the BLE limits are coexistence and self-heating (§1.3), not
energy.

### 6.1 Per-sensor state machine

| State | Behaviour |
|---|---|
| `ACQUIRING` | At pairing or boot: one scan, ≤ 3 min, serves every sensor, until 2 adverts with distinct packet ids give a period P and a phase |
| `TRACKING` | One window per read interval R = 2 min at the predicted time. The window is 2 s nominal and widens to at most **4 s** with drift. P is re-estimated as the median of the last 8 intervals. |
| `MISSING` | Up to 2 retries in the same cycle at +P, each ≤ 4 s, within the duty cap |
| `REACQUIRING` | After 3 consecutive missed cycles: one wide scan of P + 10 s (≈ 70 s) serving all sensors; ≤ 1 per 30 min per device |
| `LOST` | Backoff 10 min doubling to a 60 min cap |

If keeping a window ≤ 4 s would need a phase uncertainty larger than the
window, the sensor goes to `MISSING` rather than opening a wider window.

### 6.2 Freshness targets (for bench B-tests)

| Target | Value |
|---|---|
| Read interval R | 2 min |
| Fresh-read fraction per sensor in range | ≥ 98 % of cycles |
| `FALLBACK` events per sensor | ≤ 1 per week |
| BLE duty | ≤ 10 % of any rolling hour |

These are targets to measure (HD-8), not claims.

### 6.3 Thresholds (display and control; dew point uses §4.1)

| Threshold | BLE (R = 2 min) | Built-in |
|---|---|---|
| `STALE` (amber) | > 5 min | > 90 s |
| `FALLBACK` (not used for control) | > 9 min | > 2 min, 3 I²C errors, or out of range |
| Lost alert | > 30 min (A12) | at `FALLBACK` (A11) |

### 6.4 Packets, selection, fallback

- Packets are deduplicated by BTHome packet id and pass range and
  rate-of-change checks.
- Encrypted BTHome is supported (Q-B2).
- Identity is by MAC address; its stability is verified on the bench (HD-8).
- The control set is averaged over sources below `FALLBACK`. A change in
  membership is blended over 10 min, except for frost and dew point.
- Fallback order: control set → backup BLE → built-in → A10.

---

## 7. Home Assistant contract

### 7.1 Method (a proposal, delta finding 15)

**MQTT discovery is firmware's proposal for Gate 2, not a final choice.** The
lead decides, conditional on a broker at both sites (Q-HA1). Architecture v2
both "selects MQTT" and "leaves the method open"; the lead needs to fix that
contradiction.

| Criterion | ESPHome native API | MQTT discovery | Custom HA integration |
|---|---|---|---|
| Device firmware | ESPHome firmware, or reimplementing its API in ESP-IDF [assumption: no stable third-party spec; not verified] | `esp-mqtt` in ESP-IDF; JSON | Any protocol we design |
| Fits ESP-IDF + LVGL plan | Only by switching framework to ESPHome (architecture change) | Yes | Yes |
| Extra infrastructure | None | MQTT broker at each site [Q-HA1] | None |
| Availability | Connection-based | Availability topic + LWT; the broker keeps the last state | Custom |
| Stale commands | Low: live connection only | Low with the §7.3 rules | Our design |
| End-to-end alert acknowledgement | Not built in | Needs the HA ack package (§7.3) | Built in, our design |
| Effort / maintenance | Low if all-ESPHome, high otherwise | Low–medium (+ one HA package) | High (Python integration tracking HA releases) |
| Works without HA (other tools, logging) | No | Yes | No |

Reasons for the proposal:

- It fits ESP-IDF + LVGL.
- It gives explicit availability with a broker-held last state.
- It needs only one small HA package for acknowledgements.

Reconsider ESPHome only if the framework changes. A custom integration is not
for v1. With steal mode gone, sleep no longer drives this choice.

### 7.2 Availability, latency, reconnect

| `ha_link` | Meaning | HA sees | Bound [proposal; measure] |
|---|---|---|---|
| `online` | Associated, MQTT connected, light sleep | available | Command → state echo ≤ 3 s p95 at DTIM 3 |
| `lost` | Unplanned: AP loss, crash, power loss | unavailable via LWT | The broker detects it within 1.5 × keepalive. Keepalive 60 s → ≤ 90 s. |
| `reconnecting` | Backoff | unavailable | 30 s doubling to a 60 s cap. Unavailable for ≤ cap + association time after the AP returns. |

- The v1 `shed` state (radio off to save energy) is removed.
- Heartbeat: a `last_seen` publish every 5 min while `online`. HA (and,
  recommended, an external monitor) alerts when it is > 15 min old. A heartbeat
  monitor on the same HA/uplink is **not independent** (§5.7).
- Resync on reconnect: publish the full state and all active alerts first,
  then subscribe to commands. The device's state wins.

### 7.3 Commands: freshness and end-to-end acknowledgement

Freshness (HA → device):

1. **Transport.** Command topics are not retained. The device uses a clean
   session, so nothing is queued while it is away. Retained messages found on
   command topics are ignored and cleared. If MQTT 5 is available, HA's
   `message_expiry_interval` is 30 s [HA MQTT climate docs, accessed
   2026-12-10].
2. **Payload.** HA command templates add an issue timestamp
   (`{"v": …, "ts": <unix>}`) [assumption: HA command templates can render the
   current time; verify, Q-HA4]. With SNTP synced (offset known to ≤ 2 s), the
   device rejects commands with `ts` older than 30 s or more than 5 s in the
   future (`rejected_stale`). Unsynced, it relies on rule 1 alone and flags
   `freshness: transport_only`.
3. **Validation.** The setpoint must be within the installer range, the mode
   installed for the profile, and the setting not installer-locked. Setpoint
   changes are limited to 1 per 2 s (coalesced). Failures publish `rejected_*`
   events (out_of_range, not_installed, locked, rate, stale), and the current
   state is re-published.

Acknowledgement (device → HA), **labelled honestly**:

| `report` level | Evidence | UI/HA wording |
|---|---|---|
| `not_sent` | Not connected | "Not reported" |
| `sent_to_broker` | QoS 1 PUBACK from the broker | "Sent · not confirmed by Home Assistant" |
| `ha_acknowledged` | The device received `…/ack` with the alert id, published by the repo-provided HA package when HA processes the alert | "Reported to Home Assistant at hh:mm" |

- Broker receipt does **not** prove HA receipt. `reported_at` and "Reported"
  require `ha_acknowledged`.
- **The HA package is an installation prerequisite** (UX §8.8 concern 6). It
  goes in the HA install checklist (UX Q20). The package publishes a retained
  `…/ha_pkg` message with its version. The device exposes `ha_ack_pkg ∈
  {present(ver), absent}`. While it is absent, the UI and HA show "Sent", never
  a missing "Reported" that looks like a failure.
- `ha_acknowledged` means that HA processed the alert, **not** that a person
  was notified. No UI or HA text claims the owner was notified.
- HA's MQTT birth message (`homeassistant/status online`) shows only that HA's
  MQTT client is connected. It is used to re-publish discovery and state,
  never as an acknowledgement.
- State (unlike alerts) needs no acknowledgement. HA displays the state the
  device publishes, never an optimistic state. HA automations should key on
  alerts, not on transient status (UX §8.8 concern 2: A70 follows "can't
  confirm" by 10 min).

### 7.4 Precedence, entities

- Last writer wins, ordered by device receive time, with attribution
  (`last_change`).
- HA cannot bypass precedence levels 1–7 (§3.4).
- HA can re-arm only ACK-class faults, and only when the installer has enabled
  that (§5.3).
- HA cannot change installer settings unless the installer allows it.

| Entity | Direct (G) | Direct (no G) | Demand |
|---|---|---|---|
| `climate` `modes` | off, heat, cool, fan_only | off, heat, cool | off, heat, cool |
| climate `action` (= `CALLING` on some channel; HA values off/idle/heating/cooling/fan) | ✓ | no `fan` | no `fan` |
| Attributes `call_reason` (demand/frost; mandatory when calling), `call_confidence` (confirmed/line_only/unconfirmed) | ✓ | ✓ | ✓ |
| `binary_sensor` frost protection active | ✓ | ✓ | ✓ |
| Control T, humidity, source id, source age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, backstop state | — | — | ✓ if enabled |
| Per-channel `call` state + `hold` reason + `remaining_s` | W1, Y1, G | W1, Y1 | W1, Y1 |
| Per-channel `out` confidence and `confirm_scope` (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Frost setpoint (°C stored; HA `temperature_unit` per device; read-only unless the installer allows) | ✓ | ✓ | ✓ |
| Problem binary sensor per alert class; alert list with `report` level | ✓ | ✓ | ✓ |
| `power`, `power_source`, `ota`, `ha_link`, `ha_ack_pkg`, `control` | ✓ | ✓ | ✓ |
| Acknowledge button (ACK class only; exists only if the installer enabled it) | ✓ | ✓ | ✓ |
| Heartbeat `last_seen`, RSSI, firmware version, update entity | ✓ | ✓ | ✓ |

No fan entity, fan mode or fan attribute exists anywhere without G. There are
no `fan_modes` in v1 unless Stefan wants fan-with-call (UX Q2). Entity
descriptions say "thermostat call", not equipment state.

---

## 8. Hooks for predictive early shut-off (later)

- L2 is a replaceable pure function, and `R_PREDICTIVE_STOP` is reserved.
- A predictive stop cannot shorten `D_MIN_ON` or a min-run, and cannot
  suppress frost.
- L1 publishes a filtered dT/dt with a confidence.
- A 7-day, 5-minute history goes to HA for model fitting.
- Hints from HA expire. A missing hint means non-predictive behaviour.
- The UI shows the predictive state as "Not calling · anticipating", never as
  a bare idle below setpoint.

---

## 9. Hardware dependencies and tests

### 9.1 Needs from hw-electronics

| ID | Need |
|---|---|
| HD-1 | Outputs off in hardware during reset, boot, brown-out and watchdog timeout (adapter line `idle`). TPS3430 window limits. Firmware-readable ARM, WDO and fault register. |
| HD-2 | W1/Y1 interlock with ≥ 50 ms break-before-make, extended to the adapter `cool` state (G10). |
| HD-3 | Read-back per study §8.4; whether a passive PCT read needs TEST; line read-back in adapter mode (G11). |
| HD-4 | C-loss detection time `T_C_LOST`, any hold-up reserve and its size, and the adapter link-loss signal (G14). |
| HD-5 | Confirm there is no battery-backed RTC. |
| HD-6 | Humidity accuracy and self-heating at the sensor tab. |
| HD-7 | Optional coarse frost-temperature element and an optional surface/supply probe input. |
| HD-8 | Bench: Shelly advert period and jitter, MAC stability, window hit rate with Wi-Fi associated. |
| HD-9 | Self-heating budget for radio duty, screen and the C/adapter power path. |
| HD-10 | The chosen flash part's maximum 4 KB sector-erase and page-program times (§1.2 flash slot). |
| HD-11 | The adapter encoding and its fail-safe properties (G8–G13). |

### 9.2 Deterministic host tests (CI, no hardware)

1. **State map:**
   - every `call[ch]` transition, including WAITING↔HELD with overlapping
     timers and conditions;
   - `out[ch]` for every row of §2.3 and §2.8;
   - `off_no_ac` is only ever set device-wide;
   - an absent channel never trips anything;
   - `T_SETTLE_MAX` → E16.
2. **Prerequisites:**
   - each §3.5 row blocked in turn gives the correct state and reason;
   - the G-then-Y1 sequence on switches (M7 → E14; an impossible
     "unconfirmed" → E16, never E14);
   - the same sequence on the adapter line (`idle`→`fan`→`cool`; a mismatch →
     E24; Y-without-G is never emitted).
3. **Timers and hysteresis** at boundaries (t − 1 s, t, t + 1 s) for both
   profiles, in both `power_source` modes.
4. **Frost:**
   - every mode × frost transition, including mid-cooling
     (`ENDING` → `CHANGEOVER` → W1) and the return;
   - frost disabled in safe mode and `c_lost`;
   - °C storage with °F display rounding.
5. **Power states:**
   - every §2.4 row;
   - C loss mid-call: all off at once, min-run ignored, alert persisted, one
     publish attempted only when the reserve flag allows;
   - A21 raised at the next boot after an unannounced power loss;
   - `c_mismatch`;
   - power-loss resets excluded from the reboot loop.
6. **OTA:**
   - downloads allowed during calls;
   - restart only with no call or demand (never in `ENDING`);
   - none in `c_lost` or safe mode;
   - rollback;
   - schema compatibility.
7. **Scheduler**, with a simulated clock:
   - kick intervals stay in 950–1360 ms under injected latency up to 80 ms;
   - the tick waits rather than kicking early;
   - a missed full tick for > 12 s stops kicking;
   - flash-slot operations never overlap a kick deadline;
   - the build-time check rejects any peripheral route to WDI, ARM, REQ, TEST
     or the YG line pins.
8. **Fault responses:**
   - every §5.2 row via the output model, with AUTO/ACK/INSTALLER authority;
   - HA ACK only when the installer has enabled it, and never for
     INSTALLER-class faults;
   - the 24 h escalations;
   - the M6 classification (short / healthy / no AC).
9. **Dew point:** Magnus reference values; margin hysteresis and hold; each
   input crossing `DP_MAX_AGE` separately; a missing commissioning record.
10. **BLE:** simulated advert streams with jitter, drift and gaps; window
    ≤ 4 s; the 10 % duty cap; ≤ 1 wide scan per 30 min.
11. **HA:**
    - a simulated broker with retained and queued commands (never applied);
    - stale `ts` rejected; `transport_only` when unsynced;
    - `report` levels (PUBACK ≠ ack) and `ha_ack_pkg` absent/present;
    - resync order;
    - per-profile discovery (no fan entities without G);
    - frost while Off publishes mode `off`, action `heating`, `call_reason:
      frost` and the binary sensor on.
12. **Persistence:** CRC and torn-write cases for every record, including the
    power history.
13. A regression test with every bug fix, for its class.

### 9.3 Only target, HIL or bench can show (reported separately)

- Outputs off during reset, boot, brown-out and watchdog. Interlock and
  break-before-make. PCT and mismatch-trip timing (T-F tests per the bench
  plan).
- Watchdog never fed by a peripheral. Kick-interval histogram on the target
  under Wi-Fi + BLE + LVGL + OTA flash writes.
- Read-back on real AC with coil and electronic loads: settling and the
  passive PCT.
- C-loss timing, any hold-up reserve, and whether one alert publish fits in it.
- Adapter: line encoding, fail-safe decode on open/short/reset, interlock with
  W1, and the feedback channel, all on fixtures only [adapter].
- BLE hit rate and duty (HD-8); self-heating with real radio and screen duty
  (HD-9); dew point compared with self-heating (HD-6).
- HA latency and LWT timing on a real AP and broker. The default thermostat
  card rendering of Off + heating on a real HA instance (no hardware needed).
- OTA power-loss rollback.
- Anything with real equipment needs Gate 5/6 authorization. None has been
  given.

---

## 10. Open questions

Still open from earlier revisions:

- Q-F1/Q-F2: Sun Peaks freeze protection, responder and notification time.
  This is a site hold.
- Q-F4: frost setpoints.
- Q-F5: coarse frost sensor.
- Q-T1: OEM timers and the furnace fan behaviour.
- Q-T2: min-run on user Off.
- Q-T3: zone/plant reversal.
- Q-DP1/Q-DP2: Sun Peaks surface bound and representative humidity.
- Q-HA1: broker and MQTT 5 at both sites.
- Q-HA2: guest and HA locks.
- Q-HA3: accept that "Reported" needs the HA package (now an install
  prerequisite, §7.3).
- Q-HA4: can HA command templates render the current time?
- Q-B2: BLE encryption.

Closed or withdrawn:

- Q-F3: closed. Safe mode is all-off.
- Q-P1 (steal-mode cooling T_max): **withdrawn**, because steal mode is out of
  scope.
- Q-B1: closed. 2-minute BLE reads are available with C power.
- Q-M1 (matrix gaps G1–G7): closed by study v3, except the passive PCT
  question in HD-3.

New:

| ID | Question | For |
|---|---|---|
| Q-A1 | Will the adapter report its decoded state (G12)? Firmware recommends it; without it, adapter-side faults are invisible to the thermostat. | hw-electronics, lead |
| Q-A2 | In adapter mode without feedback, may the main card say "Calling for cooling" when `confirm_scope = line`, or must it carry a qualifier? | hw-ux, lead |
| Q-M2 | The matrix's M5 default blocks **all** calls on an open-or-shorted channel. At Sun Peaks, an open Y1 input at the zone controller would then block frost heat. Keep the default, allow the installer to remove a channel, or block only the faulted channel in the demand profile? | lead, Stefan, hw-electronics |
| Q-C1 | Is there a hold-up reserve on C loss (G14)? Without one, power-loss alerts are sent only after power returns. | hw-electronics, lead |

UX §8.8 concerns, answered:

| # | Concern | Answer |
|---|---|---|
| 1 | G unconfirmed blocks cooling: reason and E14? | §3.5: G not conducting → M7 → E14 with `R_FAN_FAULT`. "Unconfirmed" cannot occur (R–C and Y1 are references); if it does → E16 with `R_READBACK`, never E14. |
| 2 | A70 delay | Accepted; HA automations key on alerts (§7.3). A70 is now bench-only. |
| 3 | `R_CHARGING` has no time | Removed with steal mode; every remaining hold is exact (§2.2). |
| 4 | HA `off` + `heating` | Decided: mode `off`, action `heating`, mandatory `call_reason`, plus a frost binary sensor (§2.6). |
| 5 | Frost unit | °C stored, 1 °F / 0.5 °C display step (§2.6). |
| 6 | "Reported" depends on the HA package | Install prerequisite, plus `ha_ack_pkg` detection (§7.3). |
| 7 | `t_settle` bound | `T_SETTLE_MAX` = 2 fast ticks, then E16 (§2.3). |
| 8 | Single-channel `off_unknown` vs A71 | `off_no_ac` is device-wide by construction; A71 after 60 s (§2.3). |
