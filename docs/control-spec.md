# Control specification (draft v4)

v4 (2026-12-10 ~11:05 Pacific) applies the hw-lead rulings on UX v3 §8.9
(`docs/gate1` @ 28f06c7): E25 re-arm class, adapter and unconfirmed wording,
condition holds without time, the A21 outage bound before sync, M15 warning
only, observation-step durations, the commissioning-record date and
`R_NOT_READY`. Answers are in §10. Nothing else changed from v3.

Status: **proposal by hw-firmware for Gate 1 delta review, round 2** (issue #1:
delta findings 12 firmware side, 14, 15, and the open parts of 7, 8, 9).
v3 re-keys §2.4, §2.8, §5 and OTA to power-architecture v4.1 (its §7.1
table) and applies the hw-lead rulings of 2026-12-10 10:41 Pacific (issue #1
comment 7596588189).
Specification only. No firmware exists. Nothing has been built, simulated or
measured, and no hardware or HVAC equipment has been touched.

**Scope change (Stefan, relayed by hw-lead, 2026-12-10 10:13 Pacific): power
stealing is out of scope.** The thermostat is powered only by a C wire, either
directly or through a new furnace **adapter board** that creates C and
multiplexes Y/G onto one conductor (similar in concept to the ecobee PEK).
Revision v2 removed steal mode completely: store energy bands, harvest-based
admission, steal-mode cooling, cooling T_max, `R_CHARGING` and the BLE energy
bucket are all gone. Where a v1 item was removed, the section says so.

Inputs:

- `docs/gate1` @ `5a80a1f`: [requirements](requirements.md),
  [architecture v2](architecture.md), [bench plan v3](bench-plan.md),
  [UX v2](ux-direction.md).
- **[power-architecture v4.1](power-architecture.md)** (bcf7497, merged in
  5a80a1f). It is the single source for the power path, hold-up, enable chain,
  watchdog, read-back, the fault matrix (§5.5, rows M1–M19 with the blocking
  scope) and the adapter (§6, scheme 1 with FB1 feedback). Where this document
  disagrees with it, this document is wrong.
- Lead rulings, issue #1 comment 7596588189 (10:41 Pacific):
  - FB1 adapter feedback adopted, so `confirm_scope = adapter`.
  - Q-M2b: no frost heat after a master short (M5b); block all and alert.
  - Open load (M16) blocks that channel only: confirmed.
  - No RTC in Rev A. Time comes from NTP. Until time is known, keep the last
    setpoint and run no schedule changes. Hold-up energy is not spent on
    timekeeping.
  - Scheme 5 (serial adapter) deferred to v2.
- Delta review (issue #1 comment 7595342773) and the lead's ruling
  (7595359999).

Target: ESP32-S3, ESP-IDF + LVGL (proposed, not final).

**First bench baseline (lead ruling):** active Y1 chopping is omitted. The
logic rail runs from isolated DC injection (`dc_injected`). C-mode, hold-up and
adapter front ends are measured subcircuits.

Tags:

- **[proposal]**: firmware's starting value with its rationale, not a fact.
- **[req]**: `requirements.md`.
- **[pa §n]**: power-architecture v4.1 section n.
- **[derived]**: calculated here, with the working shown.
- **[open]**: listed in §10.
- **Mn**: power-architecture §5.5 matrix row. Row IDs are stable [pa §5.5].

"Call" or "demand" means that the thermostat commanded its output. Read-back
shows the state of the thermostat's own switch or line. No state in this
document claims that a furnace, condenser, blower, pump or plant is running.

---

## 0. Scope

In scope: firmware control behaviour, the shared state map, the scheduler and
resource envelope, fault responses, the dew-point backstop, BLE, the Home
Assistant contract and tests.

Owned elsewhere and only referenced here:

- **hw-electronics:** power architecture (C direct, adapter, hold-up), the
  adapter encoding, enable chain, watchdog, read-back and the fault matrix.
  Firmware's needs are listed as **HD-n** (§9.1); what remains open after
  v4.1 is in §5.6.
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
- Timers use the monotonic `esp_timer` clock, never wall time. Wall time
  (SNTP only; there is no RTC) is used for display, logs, HA command freshness
  and the optional night setback, and each of those has a defined
  time-unknown behaviour (§2.9).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler

This reconciles the 1 s control tick, the TPS3430 window (kicks must land
920–1360 ms apart [pa §5.3]) and the 10 s sensor/control work (delta finding
15).

| Activity | Period / trigger | Work | Gates WDI? |
|---|---|---|---|
| **Fast tick** | every **1.0 s**; the timer is re-anchored to the previous kick | Check ARM and REQ pin state against the L3 command. Read and clear the hardware fault register and read-back latches. Run one timer step. Check that the last full tick is ≤ 12 s old. Then toggle WDI. | Yes, last step |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation (sensor values and ages), L2 demand, L3 supervisor, L4 command, state-map publish to UI/HA queues | The fast tick refuses to kick if no full tick has run for > 12 s |
| Event ticks | sensor reading, user or HA command, hardware-trip IRQ, power-state change, BLE result | Full tick at the next fast tick (≤ 1 s); a trip IRQ or PF is handled at once (§2.4) | — |
| **YG line monitor** (`c_adapter` only) | every **50 ms** while `yg ≠ idle`, and a one-shot at pick + 50 ms + 3 cycles after every line change | Sample the FB1 current-comparator latches (§2.8); on M19 clear REQ_Y and REQ_G at once and flag the control task. IRAM-resident timer ISR, ≤ 50 µs. | No |
| Built-in T/RH read | 30 s [proposal] | I²C read inside a full tick | — |
| Hold-up housekeeping | every full tick | V_SUP, cell NTC, charge enable (§2.4) | — |
| BLE windows | §6 | Radio | — |
| Wi-Fi | ESP-IDF automatic light sleep, DTIM 3 (for self-heating, §1.3) | — | — |

Watchdog service:

- WDI is a plain GPIO that only the control task toggles, as the last step of a
  fast tick whose checks passed [pa §5.3]. No peripheral, ISR or other task
  drives it. A build-time check confirms that no LEDC/RMT/MCPWM/GPIO-matrix
  route reaches WDI, ARM, REQ or TEST [pa §5.2, §5.3]. In adapter mode the
  REQ_Y (QA) and REQ_G (QB) pins are covered by the same check (§2.8).
- **The only ISR that touches an output pin** is the YG line monitor, and it can
  only **clear** REQ_Y and REQ_G (never set them, never touch ARM or WDI). It is
  IRAM-resident with its data in DRAM, so it keeps running during a flash slot
  and the M19 deadline (≤ 200 ms, [pa §5.5]) holds while flash is busy.
- **Kick timing:** the window accepts a kick 920–1360 ms after the previous one.
  The fast-tick timer is set 1000 ms after the **actual** previous kick, so
  lateness does not accumulate. Design target: kick interval 1.0 s ± 80 ms
  [proposal]. Firmware never issues a kick earlier than 950 ms after the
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
| `power_source` | `c_direct`, `c_adapter` (installer setting, must equal the hardware MODE link, M12; bench: `dc_injected`) | installer + hardware link |
| `terminals` | set ⊆ {W1, Y1, G}; in `c_adapter`, Y1 and G share the YG line | installer |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` only if G is configured) | user, HA |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | §2.4 | power manager |
| `holdup` | `charging`, `ready`, `hot`, `degraded`, `disabled` (§2.4) | power manager |
| `ac` | `ok`, `low`, `absent`, `unknown` (§2.3, §2.4) | L4 |
| `time` | `unknown`, `synced` (§2.9) | time service |
| `frost` | `disabled`, `armed`, `active` | L3 |
| `call[ch]` for each configured logical ch | §2.2 | L3 + L4 |
| `out[ch]` | §2.3 / §2.8 | L4 |
| `hold[ch]` | `{kind ∈ timer, condition, none; reason; remaining_s?}` | L3 |
| `source` | `{id, value, age_s, state ∈ fresh, stale, fallback, none}` | L1 |
| `ota` | §2.5 | OTA manager |
| `alerts[]` | §5.4 | L3 |
| `ha_link` | §7.2 | HA client |
| `last_change` | `{origin ∈ local, ha, frost, schedule, installer; at}` | L3 |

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

**Condition reasons never carry a primary time.** `remaining_s` belongs to
timer reasons only. A condition reason (`R_NOT_READY`, `R_FAULT`, `R_LOW_AC`,
`R_OTHER_ON`, `R_NO_TEMP`, `R_DP_*`, `R_FROST`, `R_FAN_FAULT`, `R_READBACK`)
has no `remaining_s`. The only time it may carry is the secondary "longest
remaining timer" above, which the UI shows in detail only (UX §8.2). In
particular `R_LOW_AC` never has a countdown: its end depends on the supply
(UX §8.9 item 4).

**`R_NOT_READY` is never the only signal for safe mode or setup** (UX §8.9
item 9, lead-confirmed). `control = safe_mode` and `control = commissioning`
are published as `control` (§2.1) and are what the UI and HA render; the
per-channel `R_NOT_READY` that they also cause is secondary. On its own,
`R_NOT_READY` means only "boot self-test not yet passed / ARM not yet set"
(UX: "starting up").

### 2.3 Output confidence: switched channels (W1 always; Y1 and G in `c_direct`)

This section covers each switched channel, using the read-back of
[pa §5.4]:

- **Polarity-resolved senses.** MS (across the master) and CS_x (across each
  channel) each give `SEEN+` and `SEEN−`. A polarity is `SEEN` if it appeared
  across the **open** switch within t_seen = 20 ms. Expected pattern per
  channel: `SEEN+ = ¬EN_A`, `SEEN− = ¬EN_B`. For a direct channel, EN_A = EN_B =
  EN_x.
- **TS_x** (terminal to C, per channel) separates an **open** terminal from a
  **shorted** switch while the master is open (M16 versus M5).
- Mismatches with the master closed trip in hardware: M6 (uncommanded
  conduction, ARM cleared) and M7 (commanded polarity not conducting, BLOCK_x
  only), each ≤ 25 ms [pa §5.5].

**Device-level AC signal** `ac`, from the R–C sense and the V_bus ADC
[pa §2, §4]:

| `ac` | Condition | Effect |
|---|---|---|
| `ok` | R–C ≥ 18 VAC | none |
| `low` | R–C between the PF level (≈ 11.6 VAC) and 18 VAC, for ≥ 2 full ticks | **New calls refused** (`R_LOW_AC`); running calls continue until PF [pa §4]. A73 after 60 s. |
| `absent` | PF asserted (§2.4) | §2.4 governs |
| `unknown` | `dc_injected` bench with no R–C connected | calls run unconfirmed (bench only) |

The R–C sense is present whenever the device is powered from the
installation, so `on_unconfirmed` exists **only on the `dc_injected` bench**.

| Commanded | Read-back [pa §5.4] | `out[ch]` | Firmware response | UI/HA |
|---|---|---|---|---|
| on | neither polarity seen, `ac = ok/low` | `on_confirmed` | none | "Calling for …" |
| on | neither polarity seen, `ac = unknown` (bench) | `on_unconfirmed` | Keep commanding; A70 after 10 min | "<Heat/Cooling/Fan> call sent · can't confirm" (UX §8.4 owns the text) |
| on | a commanded polarity seen after blanking | `faulted` | **M7** (hardware BLOCK_x, ≤ 25 ms): `F_NO_RESPONSE_x`; **this channel only** | Output fault |
| off, master closed | a polarity not seen | `faulted` (attributed channel) | **M6** (hardware trip, ARM cleared, ≤ 25 ms); firmware classifies with a post-trip PCT (§5.2) | Output fault, or A72 |
| off | both polarities seen (master closed), or PCT healthy (master open) | `off_confirmed` | none | — |
| off, PCT | CS_x not seen (or one polarity) **and** TS_x not seen | `faulted` (all present channels: not attributable) | **M5** `F_STUCK_ON`: PERMIT denied, **all channels blocked** | Output fault (E26) |
| off, PCT | CS_x seen **and** TS_x seen | `open` | **M16** `F_OPEN_x`: BLOCK_x, **this channel only** | "<Channel> not connected" (E12–E14, or E24 in adapter mode) |
| off, PCT | MS not seen, CS seen | all `faulted` | **M5b** `F_MASTER_SHORT`: ARM refused, **all blocked, frost included** | E10 |
| off, PCT | nothing seen, R–C present | all `faulted` | Every load open, or R/C swapped: commissioning fault | E22 |
| off, PCT | nothing seen, R–C absent, device powered from C | all `faulted` | Impossible while powered from C (outside ride-through): `F_READBACK_HW` | E16 |
| off, PCT | nothing seen, `ac = absent` during ride-through, or `ac = unknown` on the bench | `off_no_ac` | No fault. On the bench, A71 after 60 s. | "No 24 V detected" |
| any | from a REQ or master edge until resolved | `settling` | Bounded by `T_SETTLE_MAX` | Previous word |
| channel not present | ignored | `not_present` | Excluded from trips and from `ac` (PRESENT mask) [pa §5.2] | Hidden |

`out[ch]` value `tripped` (v2) is renamed `faulted`, and `open` is new; both
map to `call[ch] = FAULTED` unless the scope table (§5.3) says otherwise.

Answers to UX §8.8 (kept from v2):

- **Concern 7, bounded `t_settle`.** Hardware blanking is 25 ms and t_seen is
  20 ms, so the hardware decides within about 50 ms of an edge [pa §5.4–5.5].
  Firmware samples at the next fast tick after ≥ 50 ms. `T_SETTLE_MAX` is 2
  fast ticks (≤ 2.72 s at the window maximum). A channel still unresolved after
  that contradicts the hardware contract, so firmware raises `F_READBACK_HW`
  (E16, latched, §5.2).
- **Concern 8, A71 is device-level.** `off_no_ac` derives only from the
  device-level `ac`, never from one channel. With C power it occurs only
  during the ≤ 1.0 s ride-through, which §2.4 handles, so A71 is now a bench
  alert. A single channel whose sense is missing while others see AC is M5,
  never `off_no_ac`.

Rules:

- **An absent or unconfigured channel never looks like a fault.** Firmware
  writes the PRESENT mask from the installer configuration only while ARM is
  clear, and reads it back every fast tick (M12).
- **Commissioning check:** a channel can be configured only if a PCT with all
  outputs off shows it healthy: CS_x seen on both polarities and TS_x **not**
  seen. A load input above about 1 MΩ (some electronic inputs) reads as open
  (M16) and cannot be commissioned [pa §5.4]. Commissioning then shows E12–E14
  with kind `open` and the installer note "input impedance too high or not
  connected".
- `on_confirmed` means the switch conducts and AC is present. It does not mean
  the load draws current or the equipment runs [pa §5.4 limit].
- **Passive PCT.** The master conducts only while some channel is enabled
  (EN_M = ARM ∧ PERMIT ∧ (any EN) ∧ ¬TEST [pa §5.2]). With no call, the master
  is therefore open without TEST, and firmware reads the PCT signature passively
  every full tick to keep `ac`, `off_confirmed` and M16 current [derived; G5
  remainder, confirm in Gate 2 schematic review]. Only a commanded PCT
  immediately before a master close grants PERMIT [pa §5.4].

### 2.4 Power state

The power modes are **C direct** and **C via adapter**, plus the bench mode.
The hardware is [pa §3–§4]: a power-fail (PF) comparator on V_bus, a 12 F
supercap hold-up behind a TPS61094, the `Y_PF` latch and a hardware hold timer
that clears ARM 1.2–2.0 s after PF, independent of the MCU.

| `power` | Entry | Calls | Radio, screen, OTA | UI/HA |
|---|---|---|---|---|
| `dc_injected` | Rev A bench: logic rail from isolated DC (configuration flag) | Normal | Normal | "Bench power" |
| `c_ok` | `power_source` setting equals the MODE link (M12), PF released, `ac ∈ {ok, low}` | Normal (`ac = low`: no new calls) | Normal | "Powered by C wire" / "Powered by adapter" |
| `ride_through` | PF asserted, for < `T_C_LOST` | **Y1 off at once in hardware** (`Y_PF`); W1 and G continue | Normal; no new flash ops start | unchanged; event logged |
| `shutdown` | PF asserted continuously for **`T_C_LOST` = 1.0 s** [pa §3.5] | All off (order below) | Shutdown sequence | A21 |
| `dark` | Rail collapsed | Off in hardware | — | — (A21 at the next boot) |
| `brownout` | Logic-rail supervisor (M2) | Off in hardware | — | — |

A `power_source` / MODE-link mismatch is M12 (safe mode, E23, §5.2). It is no
longer a separate `c_mismatch` power state.

**PF assert (`c_ok` → `ride_through`)**, handled by an IRAM ISR that timestamps
PF and flags the control task:

1. Hardware has already cleared EN_YA and set `Y_PF` (≤ 50 µs). In adapter
   mode the line drops from `cool` to `fan`, so the blower keeps running.
2. Firmware sets logical Y1 to "stopped by protection" now: `Y_MIN_OFF` (direct)
   or `D_MIN_OFF` (demand) starts at the PF timestamp, and Y1's call state
   becomes `WAITING (R_MIN_OFF)` if demand remains. Min-run is not honoured;
   the hardware already ended the call.
3. No new flash operation is granted. One already in its slot finishes.
4. W1 and G are left running. A dip that clears within `T_C_LOST` costs one
   Y1 min-off and nothing else [pa §3.5].

**PF released before `T_C_LOST`:** back to `c_ok` without a reset. An event
`power_dip{duration}` is logged (not an alert). `Y_PF` stays set.

**Clearing `Y_PF`:** firmware clears the latch only when **both** hold:

- the Y1 min-off that started at PF has elapsed; and
- PF has been released (V_bus > 20 V for ≥ 1 s, [pa §3.5]).

Until then Y1 cannot start, whatever the prerequisites say (the hardware
enforces it).

**Shutdown sequence (PF ≥ `T_C_LOST`).** Once committed, it always completes,
even if power returns [pa §4]:

| Step | Action | Budget |
|---|---|---|
| 1 | Calls off in order **Y1, then W1, then G** (each REQ low, then ARM clear). In adapter mode: line to `idle` after W1. | ≤ 0.1 s |
| 2 | Wait for any flash operation already in its slot to finish; abandon any OTA write | ≤ 0.6 s (§1.2 slot worst case) |
| 3 | Persist the `power_lost` event, power history, op-time counter (§2.9), call states and timer origins | ≤ 0.3 s |
| 4 | Backlight off. If MQTT is connected at this moment, publish A21 once at QoS 1. No new Wi-Fi association or MQTT connect is attempted. | publish time-boxed so that steps 1–4 total **≤ 5.5 s** from commit; never more than 5.0 s for the publish itself |
| 5 | TPS61094 to true shutdown (EN = 0, MODE = 1) [pa §4] | — |

- The 5.5 s total is the shutdown phase in the hold-up sizing [pa §3.2]. Step
  2 can use up to 0.6 s of it; electronics sized persist ≤ 0.3 s and publish
  ≤ 5.0 s with 0.2 s margin. Firmware keeps the **total** within 5.5 s by
  shortening the publish time-box, so the sizing still holds [derived].
- The A21 `report` level reaches `sent_to_broker` only on PUBACK (§7.3). If the
  publish did not complete, A21 is re-sent at the next boot.
- The hardware hold timer clears ARM 1.2–2.0 s after PF whatever firmware does
  (single-fault cover for a firmware hang), and the M1 watchdog is behind it.
- **Power returns after step 5:** see §5.6 R1 (how the converter restarts is
  owed by electronics). Firmware's rule: if V_SYS has not collapsed 1.0 s after
  step 5, firmware performs a software reset, so the device boots normally.

**Hold-up state `holdup`** [pa §3.3–§3.4]:

| `holdup` | Condition | Firmware action | Alert |
|---|---|---|---|
| `charging` | V_SUP < 2.35 V, cell ≤ 60 °C | none; calls are **not** delayed | none, unless charging lasts > 20 min (expected ≤ 13 min [pa §3.3]): then A23 |
| `ready` | V_SUP ≥ 2.35 V | none | — |
| `hot` | cell NTC > 60 °C | **Stop charging**: TPS61094 to forced bypass (EN = 0, MODE = 0). Resume below 55 °C. | A23 (M17) |
| `degraded` | capacitance estimate below 8.7 J usable | none (service item) | A23 (M17, `F_HOLDUP_DEGRADED`) |
| `disabled` | OV cut-off opened (M18) | none; calls unaffected | A24 (`F_HOLDUP_OV`, INSTALLER) |

- **Capacitance estimate:** on every boot where V_SUP starts below 1.0 V,
  firmware times the constant-current charge from 1.0 V to 2.0 V and computes
  `C_est = I_CHG × Δt / ΔV`, then the usable energy from 2.45 V to 1.75 V,
  `E = ½ C_est (2.45² − 1.75²)` [pa §3.4]. Below 8.7 J → `degraded`.
- M17 in the matrix covers "charging" as well. Firmware does not alert on
  normal charging after power-up, because that would raise A23 on every outage
  [proposal; noted for electronics].
- In any `holdup` state other than `ready`, C loss still gets the ordered
  all-off (hardware guarantees it). Only ride-through and the publish are at
  risk, and A21 then goes out at the next boot.

C-loss behaviour, summarised:

- Outputs are safe all-off. Firmware never keeps a call running on the
  hold-up: Y1 stops at PF, everything stops at 1.0 s in firmware and at
  ≤ 2.0 s in hardware. In adapter mode the furnace terminals follow within
  T_A_FAILSAFE ≤ 60 ms [pa §3.5].
- **Adapter mode, the adapter loses its own R–C** while the thermostat stays
  powered: this is not a power state. The adapter relays drop; with FB1 the
  thermostat sees M19 at the next commanded Y/G, or within ≤ 3 cycles mid-call
  (§2.8). W1 continues.
- **C returns:** boot rules apply (§3.8): full lockout, `BOOT_HOLD`, PCT.
- There is no fallback to any other power source. `F_C_LOST` and
  `F_ENERGY_STOP` no longer exist; C loss is matrix row M3 [pa §5.5].

### 2.5 OTA state and admission

| `ota` | Meaning |
|---|---|
| `idle` | — |
| `downloading(pct)` | Image being written to the inactive slot through flash slots (§1.2) |
| `ready_wait_idle` | Image verified; waiting until no channel is calling and no demand is active (frost included) |
| `restarting` | All calls off; rebooting |
| `verifying` | New image running; self-test not yet passed (§5.5) |
| `rolled_back(ver)` | Previous image restored; alert A30 |

**One rule for all power states** [pa §4]:

- Download is allowed at any time in `dc_injected` and `c_ok`. It does not
  wait for `holdup = ready`.
- Restart happens only when every channel is `NOT_CALLING` and no demand is
  pending (frost included). It is never during `ENDING`.
- In `ride_through`, `shutdown`, `safe_mode`, or with an INSTALLER-class fault
  latched, there is no download or restart. The exception is safe-mode
  recovery by the installer (§5.3).
- **C loss during a download:** the shutdown sequence abandons the write
  (§2.4 step 2). The partial image is never marked bootable; the download
  restarts from zero after boot.
- **C loss during `verifying`:** the image was never confirmed, so the ESP-IDF
  bootloader rolls back to the previous image at the next boot (A30), and the
  update is offered again. This is conservative: a good image can be rolled
  back by an unlucky outage, but an unverified image is never kept.
- Every boot, including after an update, applies all min-off timers (§3.8).

There is no energy test.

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
| `power` ∈ {`shutdown`, `dark`, `brownout`} | none, frost included | none | A21, or dark |
| A latched fault whose scope blocks all (§5.3), including M5b | none, frost included | none | the fault's E-code |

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

- Profile, terminals, `power_source`, delivery type, units, frost settings,
  the dew-point configuration and the night setback are **installer
  settings**. They are PIN-protected on the device and not writable from HA
  unless the installer allows it.
- Validation:
  - The direct profile needs at least one of W1/Y1.
  - The demand profile rejects G.
  - `c_adapter` requires the direct profile with **both Y1 and G**
    configured (the YG line carries both; scheme 1 has no other use)
    [pa §6.1, §6.3]. W1 is optional. O/B and second stages are not supported
    [pa §6.3].
  - The `power_source` setting must equal the hardware MODE link (M12).
  - The PCT commissioning check (§2.3) must pass for each configured channel.
  - **Adapter observation check (mandatory in `c_adapter`)** [pa §6.4]: the
    commissioning screen drives `fan`, then `cool`, then W1 heat, one at a
    time, with an observer at the equipment confirming "blower only",
    "condenser + blower", "furnace, no condenser". Each step also requires the
    FB1 confirmation of §2.8. The record (result per step, installer, date) is
    stored with the installer settings. **Without it, the device cannot leave
    commissioning in `c_adapter`.** This is the only check for swapped adapter
    outputs and swapped W/Y conductors [pa §6.5].
  - **Observation step durations** (UX §8.9 item 7, accepted by the lead as
    defaults; installer-editable): `fan` 5 min, `cool` 10 min, W1 heat 10 min.
    A step ends at its duration or when the installer records the result,
    whichever is first, but never before the channel's min-run (`Y_MIN_RUN`,
    `W_MIN_RUN`); it then ends like a normal call (`cool` → `fan` for
    `FAN_OVERRUN` → `idle`). The next step waits for its own timers
    (`Y_MIN_OFF`, `CHANGEOVER`). A step whose output fault trips (M7, M19 …)
    fails the check.
  - **Record date while `time = unknown`** (UX §8.9 item 8, lead ruling): the
    record is stamped `(boot_no, op_time)` and flagged `date_pending`; the UI
    shows "date pending". On the first sync of that boot it is restamped with
    wall time back-computed from op_time (§2.9) and re-persisted. A record
    still `date_pending` at a later boot keeps its `(boot_no, op_time)` stamp;
    that is valid, because a pending date never blocks leaving commissioning.
- `control = commissioning` while installer settings are edited or checked: ARM
  is clear, except for the single commanded output of an observation step.
  Leaving commissioning applies boot rules (full lockout, §3.8).
- Commissioning steps obey the same timers as normal calls (`Y_MIN_OFF`,
  `CHANGEOVER`); the screen shows the countdown.

### 2.8 Adapter mode: the multiplexed Y/G line

In `c_adapter`, W1 stays a switched channel (§2.3). The Y1 terminal carries the
**YG line** to the adapter, which decodes it and drives the furnace Y and G
from furnace R through relays. The G terminal is unused (EN_G requires
DIRECT) [pa §5.2, §6.1]. Encoding: scheme 1, polarity half-wave with an active
decoder [pa §6.2].

**Hardware contract (firmware relies on it):** on the split Y1 switch,
**QA = Y code (positive half), QB = G code (negative half)** [pa §5.1, §7.1].

| Logical | REQ | Line `yg` | Adapter outputs |
|---|---|---|---|
| Y1 off, G off | — | `idle` (no conduction) | none |
| Y1 off, G on | REQ_G → EN_YB (QB) | `fan` (negative half) | G |
| Y1 on, G on | REQ_Y + REQ_G → EN_YA + EN_YB | `cool` (full wave) | Y and G |
| Y1 on, G off | — | **not representable** | — |

- **Y-only is impossible in hardware at both ends** (G8): EN_YA requires
  EN_YB, and the adapter's Y output needs both polarities through two series
  contacts. A positive half alone decodes to `idle` [pa §5.2, §6.4]. L4 still
  never requests REQ_Y without REQ_G (host test).
- **Interlock** (G10): EN_W1 versus EN_YA with t_bbm ≥ 50 ms and the
  redundant AND (M4) at the thermostat; the adapter's own W-sense blocks Y in
  hardware. Single-fault overlap at the furnace ≤ 85 ms once [pa §5.6].
- **G with heat** (QB with W1) is electrically allowed. Firmware requests it
  only if the installer set "fan with heat" (§3.2), as in direct mode.
- **Fail-safe** (G9): reset, brown-out, watchdog, ARM clear, open line or loss
  of drive → no line current → adapter `idle` within **T_A_FAILSAFE ≤ 60 ms**
  (60 Hz; ≤ 70 ms at 50 Hz) [pa §6.7].

**Confirmation: FB1 (lead ruling, adopted).** The adapter switches
R_SIG = 2.7 kΩ across the positive half while its Y output is energised, and
across the negative half while its G output is energised. The thermostat
measures YG current per polarity on a 10 Ω shunt with two comparators:
I_LINK ≥ 2 mA (decoder present) and I_CONF ≥ 12 mA (output energised)
[pa §6.6].

Per commanded polarity (Y: positive; G: negative), evaluated by the line
monitor (§1.2) at pick + 50 ms + 3 cycles and then every 50 ms:

| Line current on that polarity | `out[ch]` | `confirm_scope` | Response | UI/HA |
|---|---|---|---|---|
| ≥ I_CONF | `on_confirmed` | `adapter` | none | Same words as switched channels: "Calling for cooling" / "Calling for fan" (exact text is UX's, §8.4); the adapter confirms its output is energised, not that the blower or condenser runs |
| I_LINK ≤ I < I_CONF for ≥ 3 cycles | `faulted` | `adapter` | **M19 `F_ADAPTER_NO_OUTPUT`**: REQ_Y and REQ_G cleared ≤ 200 ms; YG line blocked | E24 (kind `no_output`) |
| < I_LINK | `faulted` | `adapter` | **M19 `F_ADAPTER_LINK`**: same | E24 (kind `link`) |

And at the thermostat's own switch (SEEN±, as §2.3):

| Event | Row | Scope (§5.3) | UI/HA |
|---|---|---|---|
| A commanded half not conducting (open QA/QB, open drive, wrong code) | M7 | YG line only | E24 (kind `no_response`) |
| Uncommanded conduction on the positive half (Y code, QA) | M6 | **all channels** | E24 (kind `short`) |
| Uncommanded conduction on the negative half only (G code, QB) | M6 | YG line only; W1 stays | E24 (kind `short_g`) |
| PCT: TS_Y1 seen (YG open, adapter missing, adapter input > ~1 MΩ) | M16 | YG line only | E24 (kind `open`) |
| PCT: CS not seen and TS not seen | M5 | all channels | E26 |
| YG or C shorted, YG-shunt > 100 mA | M8 | all | E17 |

- **"YG line blocked"** means logical Y1 **and** G are `FAULTED`; W1 and frost
  heat remain available.
- **Idle confirmation is line-only.** With the line idle there is no current
  to signal on, so `off_confirmed` in adapter mode has `confirm_scope = line`.
  A G relay welded while idle, a latent single weld of K_Y1 or K_Y2, and
  swapped adapter outputs are **invisible** to the thermostat [pa §6.5, §6.6].
  They are covered only by the commissioning check (§2.7) and the M15
  plausibility warning (§5.2).
- **FB0 fallback.** If FB1 fails bench AD9, firmware falls back to
  `confirm_scope = line` and `out = on_line_only` (not a fault, no A70). The UI
  follows UX §8.4 ("Cooling call sent to adapter" / "Fan call sent to
  adapter", half-filled icon; Q-A2 closed by lead ruling). This is a build-time option, not a runtime
  mode.

**Sequencing in adapter mode:**

- G first: `idle` → `fan`. When G is `on_confirmed` at adapter scope for ≥ 1 s,
  `fan` → `cool`.
- End of a cooling call: `cool` → `fan` for `FAN_OVERRUN`, then `idle`.
- PF during `cool`: hardware drops QA, so the line becomes `fan` and the
  blower keeps running (§2.4).
- All Y1 timers (`Y_MIN_OFF`, `Y_MIN_RUN`, `Y_CYCLES`, `CHANGEOVER`) apply to
  logical Y1 unchanged.

### 2.9 Wall time (no RTC)

There is no RTC in Rev A (lead ruling). Wall time comes only from SNTP. The
hold-up does not keep time.

| `time` | Entry | Behaviour |
|---|---|---|
| `unknown` | Every boot | **Keep the persisted mode and setpoint. No schedule (night setback) transitions run.** HA command freshness is `transport_only` (§7.3). Logs and alerts are stamped with `(boot_no, op_time)`. |
| `synced` | First successful SNTP sync of this boot | Wall time valid for the rest of the boot. Resync every 1 h; a failed resync keeps `synced` (the crystal drift is small for the purpose) [proposal]. |

- **Nothing safety-related uses wall time.** Protection timers are monotonic
  and restart at every boot (§3.8).
- **Rolling windows across reboots** (24 h escalations, the reboot-loop
  window, `Y_CYCLES`) use **op_time**: accumulated powered time, persisted on
  every persist and at least every 10 min [proposal]. op_time does not advance
  while dark, so a window measured in op_time is never shorter than the same
  window in wall time. That is the conservative direction for escalations.
- **On sync:**
  - Alerts and log entries stamped during `unknown` get wall-clock stamps
    back-filled from `op_time`.
  - The outage behind A21 gets a bounded duration (A21 rule below).
  - **Night setback** (UX §4.5) evaluates the current period. If no user or
    HA change has been made since boot, the current period's setpoint is
    applied as a `schedule` change. If one has, it is a hold until the next
    transition, as UX already defines for manual changes [proposal].
- `time = unknown` for more than 10 min after boot raises **A31** (info: "Clock
  not set · schedule paused"). It clears on sync.
- The UI shows no clock while `unknown`.

**A21 outage duration** (UX §8.9 item 5; firmware proposal consistent with UX):

- While `synced`, every persist also stores `(wall_time, op_time)` as the
  "last known wall time" anchor.
- A21 is raised at boot with `outage = unknown` (UX: "Off for an unknown
  time"). It is published like any alert; HA receives `outage_s: null`.
- On the **first sync of a boot**, firmware computes
  `outage_max = sync_wall − anchor_wall − (op_time_now − anchor_op_time)`,
  i.e. all dark time since the anchor. The open A21 is updated in place
  (same alert id, `outage_max_s` set, re-published; UX: "Off for up to N
  min"). It is an upper bound, because it includes every outage since the
  anchor.
- If several boots pass without a sync, each boot's A21 stays `unknown`. The
  first sync computes one combined bound; the latest A21 carries it and the
  earlier ones are marked `outage: combined` with a reference to it.
- If the boot never syncs, A21 stays `unknown` (and A31 is also active after
  10 min). No bound is invented. No anchor (never synced since install) →
  `unknown` permanently for that A21.
- The anchor is never moved by a value that was not from SNTP.

---

## 3. Control behaviour per profile

### 3.1 Modes

| Mode | Direct | Demand |
|---|---|---|
| Heat, Cool, Off | ✓ | ✓ |
| Fan (fan-only) | ✓ only if G is configured | — (no G) |
| Auto | not in v1 [open, UX] | not in v1 |

### 3.2 Direct equipment profile (Mercer Island; `c_adapter` expected)

Mercer Island has no C wire, so it is expected to use the adapter (§2.8). If
the run has a spare conductor, C direct is used instead and no adapter is
installed [pa §8 site facts, open]. The adapter supports this equipment class
only if the outdoor unit cools on Y alone (no O/B) [pa §6.3, unverified].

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

1. Hardware: reset, brown-out, watchdog, ARM, the PF comparator with `Y_PF`
   and the hold timer, interlock, break-before-make, PCT/PERMIT, mismatch
   trips and BLOCK latches (M1–M12, M16), and the adapter's fail-safe decode,
   series Y contacts and W/Y interlock.
2. `power` ∈ {`ride_through` (Y1 only), `shutdown`} → §2.4.
3. `control = safe_mode` → all off (§5.1).
4. Latched faults → off with the scope of §5.3 (all channels, or one channel /
   the YG line).
5. Protective conditions → immediate stop, min-run ignored:
   - dew-point inhibit (§4);
   - invalid T_ctrl for heat and cool calls (fan-only continues);
   - G not confirmed during cooling (`F_G_OPEN`, §3.5);
   - a configuration change;
   - commissioning.
6. Frost floor heat demand (§3.6). It overrides mode, not levels 1–5.
7. Prerequisites and timers (§3.5, §3.2/3.3).
8. User mode/setpoint (local or HA, last writer wins); night setback only
   while `time = synced` (§2.9).
9. L2 demand.

### 3.5 Start prerequisites (delta finding 7)

A channel moves to `CALLING` only when **all** of its rows hold in the same
full tick. Otherwise it is `WAITING` (timer rows) or `HELD` (condition rows).
The failing row with the highest precedence sets the reason.

| Prerequisite | W1 | Y1 | G | Kind | Reason if failing |
|---|---|---|---|---|---|
| `control = normal`, `power = c_ok` (or `dc_injected`), ARM set, boot self-test passed this boot | ✓ | ✓ | ✓ | condition | `R_NOT_READY` |
| Channel configured and not `FAULTED`; no latched fault whose scope blocks all channels (§5.3) | ✓ | ✓ | ✓ | condition | `R_FAULT` |
| `ac = ok` (or `unknown` on the bench). `ac = low` refuses new calls only; running calls continue [pa §4] | ✓ | ✓ | ✓ | condition | `R_LOW_AC` |
| `BOOT_HOLD` elapsed | ✓ | ✓ | ✓ | timer | `R_BOOT` |
| Own min-off elapsed (`W_MIN_OFF` / `Y_MIN_OFF` / `D_MIN_OFF`), including a min-off started by PF; for Y1 the `Y_PF` latch is clear (§2.4) | ✓ | ✓ | — | timer | `R_MIN_OFF` |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer | `R_CHANGEOVER` |
| Other of W1/Y1 is `off_confirmed` | ✓ | ✓ | — | condition | `R_OTHER_ON` |
| `Y_CYCLES` not exceeded (op_time window, §2.9) | — | ✓ (direct) | — | timer | `R_CYCLES` |
| Valid T_ctrl: source `fresh` or `stale` (frost: any frost-eligible valid source) | ✓ | ✓ | — (fan-only needs none) | condition | `R_NO_TEMP` |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition | `R_DP_RISK` / `R_DP_INPUT` |
| **Direct + G configured: G `on_confirmed` for ≥ 1 s** (`c_direct`: switch read-back; `c_adapter`: FB1 at adapter scope, §2.8) | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |

The v1 row "energy admission for cooling" is removed.

**G then Y1 sequence (direct, G configured; `c_direct`):**

1. With all Y1 prerequisites met except G, command G on. Y1 is `WAITING`
   with `R_FAN_FIRST` (transient, ≤ 2 s).
2. When G reads `on_confirmed` for ≥ 1 s, command Y1 on in the next fast
   tick.
3. If G is not conducting, the hardware blocks G (M7, BLOCK_G, no ARM clear)
   within ≤ 25 ms. This produces `F_NO_RESPONSE_G` (E14, kind
   `no_response`), and cooling is `HELD (R_FAN_FAULT)`. W1 stays available
   (scope §5.3). E14 is raised only for this hardware-proven case.
4. **G `on_unconfirmed` cannot occur here (UX §8.8 concern 1).** While G is on,
   R–C is present, so an AC reference always exists (§2.3). If firmware
   nevertheless finds G neither `on_confirmed` nor faulted at `T_SETTLE_MAX`,
   that contradicts the hardware contract. It raises `F_READBACK_HW` (E16,
   latched), not E14, and cooling is `HELD (R_READBACK)`.
5. During a Y1 call, if G faults or stops being confirmed: protective stop of
   Y1 (`F_G_OPEN`, min-run ignored).
6. End of the call: Y1 off first, then G after `FAN_OVERRUN`.

In `c_adapter`, the sequence runs on the line states of §2.8 with the same
reasons. G confirmation is FB1 (`on_confirmed` at adapter scope), typically
≈ 0.1 s after `fan` is driven. Any YG fault gives E24 (with its kind) instead
of E13/E14, and blocks the whole line (Y1 and G).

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
- Frost never acts in safe mode, `shutdown`, or with a latched fault whose
  scope blocks all channels (§5.3), **including a master short (M5b; lead
  ruling Q-M2b: block all and alert)**. Frost also cannot act if W1 itself is
  blocked (M7/M16 on W1). An open or non-responding **Y1 or G** blocks only
  that channel, so at Sun Peaks an open Y1 input never blocks frost heat on W1
  (Q-M2 closed).

### 3.7 (removed) Steal-mode cooling admission

Removed by the scope change: no store-powered cooling, no T_max, no
`R_POLICY_UNSET`, no `R_CHARGING`. Q-P1 is withdrawn.

### 3.8 Reboot and power-loss recovery

- Outputs are off in hardware during reset and boot. In adapter mode the line
  is `idle` within T_A_FAILSAFE (G9). Nothing is requested before `BOOT_HOLD`
  and the boot self-test (§5.5).
- Every boot counts as "every channel just stopped". All min-off and
  changeover timers start at boot [pa §5.5: every re-arm applies the min-off
  timers]. No persisted timestamp may shorten a lockout. There is no RTC (lead
  ruling), and wall time is unknown at boot (§2.9).
- Persisted state: mode, setpoints, source selection, alerts (§5.4), reset
  reasons, power history (for A21, with the last known wall time), boot
  counter, op_time (§2.9), cycle counters, latched faults with their scope,
  re-arm counts, the hold-up capacitance estimate and the adapter
  commissioning record.
- Reboot loop: ≥ 3 unplanned resets within 30 min of op_time [proposal] → A50.
  If the new OTA image is unconfirmed, it is rolled back. If the loop
  continues on the rolled-back image, the device enters safe mode. Resets
  caused by power loss (M3 shutdown, M2 brown-out with PF seen) do not count
  towards the loop.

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

Source: power-architecture v4.1 §5.5 (matrix and blocking scope) and §6.5–6.7
(adapter). Row IDs M1–M19 are the matrix's and are stable. Deadlines, latches
and re-arm classes are the matrix's; this section adds only firmware's
detection, response, call states and alert codes.

### 5.1 Two classes

| Class | Rule |
|---|---|
| **Control untrustworthy** → `safe_mode` or "all blocked" | All calls off, frost included. Persistent alert. Re-arm per §5.3. |
| **Channel fault** | That channel (or the YG line) is `FAULTED`; the others continue (scope table §5.3). |
| **Inputs or network degraded** | Keep controlling on the best valid source. Frost stays armed. Actionable alerts. |

### 5.2 Firmware response per matrix row

- "HW" is the independent hardware path [pa §5.5]. "FW" is firmware's
  response: always a second path, never the only containment, except where the
  matrix itself names firmware (M3 T_C_LOST, M10–M12, M15, M17, M19).
- Firmware's own ARM clear, when it sees a condition first, happens within one
  fast tick (≤ 1.36 s).
- "Scope" is the latched block after the post-trip PCT (§5.3).

| Row | Fault | HW containment [pa §5.5] | FW detection | FW response | Scope | Re-arm | Alert |
|---|---|---|---|---|---|---|---|
| M1 | MCU hang, wrong task feeding, PWM on WDI | TPS3430 WDO → ARM cleared, ≤ 1.84 s after the last valid kick | Next boot: reset reason | Boot rules; count towards the reboot loop (§3.8) | all | AUTO after reboot and self-test | A50 if looping |
| M2 | 3.3 V brown-out / POR | Rail supervisor, ≤ 50 µs | Next boot: reset reason and power history | Boot rules | all | AUTO | A21 if PF preceded it |
| **M3** | **Input power failing** (C or R loss, deep sag) | PF → EN_YA off + `Y_PF` ≤ 50 µs; hold timer clears ARM 1.2–2.0 s after PF | PF IRQ; V_bus ADC | §2.4: Y1 stopped at PF; **T_C_LOST = 1.0 s** → shutdown sequence Y → W1 → G, persist, one publish ≤ 5 s, power off | all (while PF) | **AUTO** when V_bus > 20 V for ≥ 1 s, then boot rules. `Y_PF` cleared by FW after the Y1 min-off. | A21 |
| M3 (`F_PF_HW`) | PF comparator and V_bus ADC disagree ≥ 1 s; or boot proof test P7 (forced PF via TEST, ARM must fall in 1.2–2.0 s) fails | — | Every full tick; boot | ARM refused | all | **ACK**; **INSTALLER** after 3 occurrences in 7 days of op_time (lead ruling R3) | E25 |
| M4 | Primary interlock fails (EN_W1 ∧ EN_YA) | Redundant AND, ≤ 20 µs | Fault register | `F_INTERLOCK`; `safe_mode` | all | INSTALLER | E11 |
| M5 | Shorted channel FET, TVS or drive, before a call | PCT denies PERMIT: zero call, zero overlap | PCT: CS_x not seen and TS_x not seen | `F_STUCK_ON`; **not attributable** to a channel | **all, frost included** | ACK + PCT pass; a 2nd within 24 h (op_time) → INSTALLER | **E26** |
| M5b | Shorted master, master TVS or master drive | PCT: no channel enabled | MS not seen, CS seen | `F_MASTER_SHORT`; ARM refused | **all, frost included** (lead ruling Q-M2b) | INSTALLER | E10 |
| M6 | Uncommanded conduction during another call, per polarity | Mismatch trip, ARM cleared, ≤ 25 ms | Fault register (which channel and polarity, R5), then a post-trip PCT | Classify: short → `F_STUCK_ON_x`; healthy → `F_AC_INTERRUPT`; PF seen → M3 instead | W1 or Y code: **all**. G (direct) or G code only (QB): **G / YG line only** | `F_STUCK_ON_x`: ACK (2nd in 24 h → INSTALLER). `F_AC_INTERRUPT`: AUTO ≤ 3 per 24 h, then ACK | E12–E14 / E24 (kind `short`/`short_g`) / A72 |
| M7 | Commanded polarity not conducting (open FET, open drive; wrong code in adapter mode) | BLOCK_x, **no ARM clear**, ≤ 25 ms | Fault register; clamp self-test separates a stuck detector | `F_NO_RESPONSE_x`; stuck detector → `F_READBACK_HW` | **that channel only** (adapter: YG line) | ACK | E12–E14 / E24 (kind `no_response`) / E16 |
| M8 | Overcurrent: terminal short, YG or a call wire shorted to C, transformer fault | Bus shunt > 5 A peak, or YG shunt > 100 mA peak, ≤ 10 µs | Fault register | `F_OVERCURRENT`; `safe_mode` | all | INSTALLER | E17 |
| M9 | Switch-block overtemperature | NTC comparator > 100 °C, ≤ 1 s | Fault register | `F_OVERTEMP` | all | ACK below 70 °C | E18 |
| M10 | Dead-time timer short | — | Boot and daily self-test in TEST mode, with no call | ARM refused; `safe_mode` | all | INSTALLER | E19 |
| M11 | Watchdog stuck "OK" | — | Boot self-test (deliberately late kick) | ARM refused; `safe_mode` | all | INSTALLER | E15 |
| M12 | PRESENT or **MODE** readback ≠ configuration | — | Every fast tick | `safe_mode` | all | INSTALLER | E23 |
| M13 | *(retired: harvest overcurrent)* | — | — | — | — | — | — |
| M14 | TVS open | none in service | — | latent; bench T-F10 | — | — | — |
| **M15** | Adapter relay stuck or welded, decoder stuck, adapter outputs swapped | none at the thermostat | **Plausibility rules below** (adapter mode only) | `F_EQUIP_PLAUSIBILITY` warning; no output change | none | ACK | **A74** |
| **M16** | Open load or open line (terminal not connected, YG open, adapter missing, input > ~1 MΩ) | PCT: master never closes for x | TS_x seen, CS_x seen | `F_OPEN_x`; BLOCK_x | **that channel only** (adapter: YG line); W1 and frost remain if W1 is healthy | ACK + PCT pass | E12–E14 (kind `open`) / E24 (kind `open`) |
| **M17** | Hold-up not ready or degraded | — | V_SUP, cell NTC, C_est (§2.4) | `F_HOLDUP_DEGRADED`; charging stopped while hot | none (calls not blocked) | AUTO when cleared | **A23** (not for normal charging, §2.4) |
| **M18** | Hold-up cell overvoltage | OV comparator opens the series switch, ≤ 1 ms | Status input | `F_HOLDUP_OV`; hold-up disabled | none | INSTALLER (service) | **A24** |
| **M19** | Adapter feedback mismatch (FB1) | — (firmware row) | YG line monitor (§1.2, §2.8) | I < I_LINK → `F_ADAPTER_LINK`; I_LINK ≤ I < I_CONF ≥ 3 cycles → `F_ADAPTER_NO_OUTPUT`; REQ_Y/REQ_G cleared **≤ 200 ms** | YG line (Y1 and G) | ACK | E24 (kind `link` / `no_output`) |

Firmware-only rows (not matrix rows):

| Fault | Detection | Response | Scope | Re-arm | Alert |
|---|---|---|---|---|---|
| `F_READBACK_HW` | `T_SETTLE_MAX` exceeded, clamp self-test, "nothing seen with R–C absent" while powered from C (§2.3, §3.5) | Latched | all | INSTALLER | E16 |
| Commissioning failure | PCT "nothing seen" with R–C present; adapter observation check missing or failed | ARM refused | all | INSTALLER | E22 |
| `F_G_OPEN` | G faults or stops being confirmed during cooling | Protective stop of Y1 (min-run ignored) | Y1 (G per its own row) | AUTO when G is confirmed again; > 2 in 24 h → ACK | E14 / E24 |
| `ac = low` | R–C < 18 VAC (§2.3) | New calls refused; running calls continue | none | AUTO | A73 |
| Reboot loop | §3.8 | Rollback, then `safe_mode` | all | INSTALLER | A50 / E21 |
| Settings corrupt | §5.5 | User: defaults. Installer: `safe_mode` | — / all | — / INSTALLER | info / E20 |
| Time unknown | §2.9 | Last setpoint kept; no schedule | none | AUTO on sync | A31 (info) |

**Removed:** `F_C_LOST` (C loss is M3) and `F_ENERGY_STOP` (no energy store
for calls) [pa §7.1]. The v2 `c_mismatch` power state is M12.

**M15 plausibility rules** (adapter mode only; thresholds are firmware's
[proposal], tuned on site; false positives possible with open windows or
doors, so the alert is a warning that asks for the commissioning check):

| Rule | Trigger | Suggests |
|---|---|---|
| P-COOL | No Y1 call for ≥ 30 min (any mode), and T_ctrl falls ≥ 1.0 °C over 30 min while W1 is not calling | Y relay welded or decoder stuck (uncommanded cooling) |
| P-FAN | Fan-only (`fan`) for ≥ 30 min and T_ctrl falls ≥ 1.0 °C faster than over the previous 30 min with the line idle | Adapter outputs swapped (fan command running the compressor) |
| P-NOCOOL | Y1 `on_confirmed` (adapter scope) for ≥ 45 min with T_ctrl falling < 0.2 °C | Y-out confirmed but the equipment is not cooling (swapped outputs, outdoor unit lockout) |

A G relay welded while the line is idle has no temperature signature and is
not detectable [pa §6.5].

Overlap: zero in normal operation. For a single fault that starts mid-call,
≤ 25 ms once at the thermostat (direct), ≤ 85 ms once at the furnace terminals
(adapter), then latched [pa §5.6]. Firmware takes no credit for containing
overlap.

### 5.3 Latch, re-arm authority and blocking scope

| Class | Who | Conditions |
|---|---|---|
| **AUTO** | Firmware | The condition has cleared and a PCT passes |
| **ACK** | User or installer on the device. HA only through an acknowledge button that the **installer enabled** (default: disabled) | The condition has cleared and a PCT passes. The acknowledgement is logged with its origin. |
| **INSTALLER** | Service menu on the device (PIN). Never HA. | Condition gone, and the boot-style self-test passes (§5.5). The fault log is shown on screen. |

- Every re-arm applies the boot lockout timers (§3.8) [pa §5.5].
- Escalations (24 h windows in op_time, §2.9): M5 a second time → INSTALLER.
  `F_STUCK_ON_x` (M6) a second time → INSTALLER. `F_AC_INTERRUPT` more than 3
  times → ACK. `F_G_OPEN` more than 2 times → ACK. **`F_PF_HW` (E25): ACK;
  the 3rd occurrence within a 7-day op_time window → INSTALLER** (lead ruling
  R3). op_time is used for consistency with the other windows; it is the
  conservative direction (§2.9). "Condition cleared" for E25 means the P7
  proof test re-run at the acknowledgement passes and the ADC/comparator agree.
- **M15 (A74) is a warning only** (lead ruling): no output change, ACK class,
  not auto-cleared.

**Blocking scope** [pa §5.5]. A hardware trip that clears ARM is global for an
instant, because the master is shared. Firmware then runs the post-trip PCT and
keeps only the block below; it re-arms the unblocked channels AUTO.

| Rows | Blocks | Frost heat (W1) | `call` states |
|---|---|---|---|
| M1, M2, M3, M4, M8, M9, M10, M11, M12, `F_READBACK_HW`, commissioning failure | all channels | **blocked** | all `FAULTED` (or dark) |
| M5; M6 attributed to W1 or the Y code (direct Y1, or QA in adapter mode) | all channels | **blocked** | all `FAULTED` |
| **M5b** | all channels (lead ruling: no degraded frost exception) | **blocked** | all `FAULTED` |
| M6 attributed to G (direct) or the G code only (QB) | G; in adapter mode the YG line | available | G (adapter: Y1 and G) `FAULTED`. Firmware expects the fan to run whenever the master is closed. |
| M7, M16, M19 | that channel only; in adapter mode the YG line (Y1 and G) | available unless the channel is W1 | that channel `FAULTED`; others normal |
| M15, M17, M18 | none | available | unchanged |

### 5.4 Alerts (persisted, shared with UI/HA)

`alert{code, kind?, severity, started_at, cleared_at?, acked, report ∈
{not_sent, sent_to_broker, ha_acknowledged}, reported_at?}` is stored in NVS
(A/B with CRC). It survives restart and power loss (UX §4.17). `reported_at` is
set **only** on `ha_acknowledged` (§7.3). Timestamps are `(boot_no, op_time)`
until `time = synced`, then back-filled (§2.9).

Code table (numbers kept stable; hw-ux owns the wording). **Bold** = new or
changed in v3.

| Code | Alert | Class |
|---|---|---|
| A10 | No valid temperature: heat and cool calls off (fan-only continues) | degraded |
| A11 / A12 | Built-in sensor fault / BLE sensor lost | degraded |
| A20 | (retired: energy stop; steal mode removed) | — |
| **A21** | Power lost (M3). Raised at shutdown and published if MQTT is connected; otherwise reported at the next boot. Outage `unknown` until the first sync of a boot, then "up to N min" (§2.9) | degraded |
| **A23** | Hold-up degraded, hot, or charging > 20 min (M17). Calls continue; a power cut may not be reported until power returns. | service |
| **A24** | Hold-up disabled: cell overvoltage (M18). Calls continue. Service needed. | service |
| A30 | Update rolled back | info |
| **A31** | Clock not set: schedule paused, holding the last setpoint (§2.9) | info |
| A40 / A41 | Dew-point backstop holding cooling / input too old or missing | degraded |
| A50 | Repeated restarts | degraded → safe mode |
| A60 | Room cold (frost floor active or T below limit) | degraded |
| A61 | Heat demand not effective (§5.7) | degraded |
| **A70 / A71** | Can't confirm calls / no 24 V detected: **both bench only** (`dc_injected`) | degraded |
| A72 | 24 V interrupted during a call (`F_AC_INTERRUPT`) | degraded |
| **A73** | 24 V low: new calls refused (R–C < 18 VAC) | degraded |
| **A74** | Equipment behaviour implausible (M15): run the adapter check | service |
| E10 | Master cut-off fault (M5b). **All outputs off, frost included.** | untrustworthy |
| E11 | Interlock fault (M4) | untrustworthy |
| **E12 / E13 / E14** | W1 / Y1 / G output fault, with **kind** ∈ {`short` (M6), `no_response` (M7), `open` (M16)}; E14 also `F_G_OPEN`. In `c_adapter`, Y1 and G use E24 instead. | channel (`short` on W1/Y1: untrustworthy scope) |
| E15 | Watchdog self-test failed (M11) | untrustworthy |
| E16 | Read-back hardware fault (`F_READBACK_HW`) | untrustworthy |
| E17 / E18 / E19 | Overcurrent (M8) / overtemperature (M9) / dead-time fault (M10) | untrustworthy |
| E20 | Installer configuration invalid | untrustworthy |
| E21 | Safe mode | untrustworthy |
| **E22** | Commissioning failure (no load seen, R/C swapped, adapter observation check missing) | untrustworthy |
| **E23** | Output or **MODE link** configuration mismatch (M12); absorbs the v2 "C setting mismatch" | untrustworthy |
| **E24** | Adapter line fault, with **kind** ∈ {`open` (M16), `no_response` (M7), `short` (M6 on QA: all blocked), `short_g` (M6 on QB), `link`, `no_output` (M19)} | channel (YG line); `short`: untrustworthy scope |
| **E25** | Power-fail detector fault (`F_PF_HW`, M3); ACK, INSTALLER after 3 in 7 days | untrustworthy |
| **E26** | Output short, channel not identified (M5): all outputs off, frost included | untrustworthy |

### 5.5 Persistence, OTA self-test

- NVS records (installer A/B, user A/B, alerts, counters, power history,
  op_time) carry a schema version, a sequence number and CRC32.
  - Both user copies bad → defaults plus an info alert; control continues.
  - Both installer copies bad → E20, `safe_mode`.
- Writes are debounced (30 s) and go through flash slots (§1.2). The shutdown
  sequence (§2.4) writes immediately.
- Boot self-test, in order, with no call:
  - settings valid;
  - MODE link and PRESENT mask readback (M12);
  - watchdog late-kick test (M11);
  - dead-time test in TEST mode (M10);
  - **PF and hold-timer proof test P7**: force PF through TEST, time ARM
    falling; pass 1.2–2.0 s, else `F_PF_HW` [pa §3.5];
  - read-back clamp test, including TS_x;
  - PCT, including the master check (M5/M5b) and open-load check (M16);
  - in `c_adapter`: FB1 comparator check (R2);
  - hold-up: capacitance estimate if V_SUP < 1.0 V (§2.4);
  - one built-in sensor read.
- An OTA image is marked valid only after this passes and the control loop has
  then run 10 min with no untrustworthy-class fault. Otherwise it is rolled
  back and A30 is raised.

### 5.6 Gaps: G8–G15 closed; what remains

v1 gaps G1–G7 were closed by study v3 and remain closed in power-architecture
v4.1. The G5 remainder (passive PCT without TEST) is closed by derivation in
§2.3, to be confirmed in the Gate 2 schematic review.

| Gap | Status | Answer [pa §6.7] | Used in |
|---|---|---|---|
| G8 no Y-without-G | **Closed** | Unrepresentable at both ends (EN_YA needs EN_YB; series contacts need both polarities) | §2.8 |
| G9 fail-safe decode | **Closed** | Idle within T_A_FAILSAFE ≤ 60 ms (60 Hz) on open, short, unknown code, reset, ARM clear, loss of drive | §2.8, §3.8 |
| G10 W1 ↔ `cool` interlock | **Closed** | Thermostat interlock + adapter W-sense; overlap ≤ 85 ms once at the furnace | §2.8, §5.2 |
| G11 line read-back | **Closed** | SEEN± per half (M6/M7 trips), TS_Y1 at PCT (M16), FB1 current (M19) | §2.3, §2.8 |
| G12 adapter reports state | **Closed** | FB1 adopted (lead ruling) | §2.8 |
| G13 adapter-side containment | **Closed**, with stated residuals | Series Y contacts, own interlock, fused contact common. Residual: latent single weld, idle G weld, swapped outputs (commissioning check + M15) | §2.7, §5.2 |
| G14 C loss and hold-up | **Closed** | PF 15 V; T_C_LOST 1.0 s; hold timer 1.2–2.0 s; 12 F hold-up; ordered shutdown with one 5 s publish; adapter link loss via M19 | §2.4 |
| G15 matrix rows | **Closed** | M3 redefined, M5 narrowed, M13 retired, M15–M19 added, scope table | §5.2, §5.3 |

**What remains** (for hw-electronics at Gate 2 unless marked):

| ID | Item | Why firmware needs it |
|---|---|---|
| R1 | How the device restarts if V_bus returns after firmware put the TPS61094 into true shutdown (EN = 0, MODE = 1) [pa §4]: what re-asserts EN? | Without it the device could stay dark with power present. Firmware's fallback is a software reset if V_SYS has not collapsed 1.0 s after shutdown (§2.4); it only works if the MCU is still powered. |
| R2 | A self-test for the FB1 comparators (I_LINK, I_CONF), e.g. a switchable test load on the shunt | A stuck-high I_CONF fakes `on_confirmed` and hides M19. Not a safety path (the series Y contacts are), but it is the confirmation the UI shows. |
| R3 | Re-arm class for `F_PF_HW` | **Closed** (lead ruling R3): ACK, INSTALLER after 3 in 7 days (§5.3). |
| R4 | `Y_PF`, BLOCK_x and PF release must be readable by firmware, and `Y_PF`/BLOCK_x clearable only by firmware | §2.4 and §5.3 depend on reading and clearing them. |
| R5 | Fault-register content after M6/M7: which channel and which polarity | Scope (all vs G only) depends on attribution (QA vs QB). |
| R6 | ADC scaling and tolerance for V_bus, R–C (18 VAC threshold), V_SUP and the cell NTC; the I_CHG tolerance for C_est | `ac = low`, `F_PF_HW` cross-check, `holdup` and M17. |
| R7 | M17 trigger excludes normal post-outage charging (firmware's choice, §2.4); confirm the matrix agrees | Avoids A23 after every outage. |
| R8 | M15 plausibility thresholds are firmware proposals with known false-positive cases. M15 accepted as warning only (lead ruling). | Site tuning from traces. |

### 5.7 Per-site response and limits

| Event | Mercer Island (direct, `c_adapter` expected, occupied, mild) | Sun Peaks (demand, `c_direct`, may be unoccupied, freeze risk) |
|---|---|---|
| Short dip (PF < 1.0 s) | Y1 stops, `fan` continues; Y1 waits its min-off. W1 continues. | Y1 demand stops for `D_MIN_OFF`; W1 continues |
| Thermostat power loss (PF ≥ 1.0 s) | All off (Y → W1 → G); A21 published if connected, else at the next boot | Same. **Freeze risk is not managed by the thermostat.** |
| Power returns | Boot hold, full lockout, persisted mode resumes; schedule waits for time sync | Same; frost armed after the boot hold |
| Repeated reboot | Rollback, then safe mode (all off) | Same. **Freeze risk.** |
| Bad user settings | Defaults, frost armed, info alert | Same; the installer frost setting is kept |
| Bad installer settings | E20, safe mode | Same. **Freeze risk.** |
| Selected sensor stale | Fallback (§6.4) | Same |
| No valid temperature | A10: heat and cool calls off, fan-only continues | A10. **Freeze risk** unless HD-7 exists |
| Open or non-responding output (M7, M16) | That channel only; on the YG line both Y and G; heat continues | **Open Y1 blocks Y1 only; frost heat on W1 continues** |
| Short (M5, M6 on W1/Y) or master short (M5b) | All off, ACK or INSTALLER | All off, **frost included. Freeze risk.** |
| Adapter fault (M19, E24) | Y and G off; heat continues | — |
| Equipment plausibility (M15) | Warning A74; check the adapter | — |
| Furnace / plant lockout | Not detectable; A61 after 45 min | Not detectable; A61 after 6 h, A60 |
| Wi-Fi / HA lost | Control unaffected; no remote alerts | Same; **no remote alerts from the thermostat** |
| NTP unreachable | Last setpoint kept; no schedule; A31 | Same |

A61 (heat not effective): heat `CALLING` for 45 min (forced air) or 6 h
(radiant) [proposal] with a T_ctrl rise < 0.2 °C → alert only. The call
continues.

**What the thermostat cannot guarantee:**

1. Heating or alerting while it has no power, is resetting, is in safe mode,
   has a fault whose scope blocks all channels, or has no valid temperature.
   On C loss the alert goes out within the shutdown only if MQTT was already
   connected; otherwise only after power returns.
2. That any equipment runs. Read-back shows the thermostat's own switch; FB1
   shows the adapter's outputs energised, not the equipment running.
3. Detection of a welded adapter G relay while idle, a latent single weld in
   the Y series pair, or swapped adapter outputs, except by the commissioning
   check and the M15 warning.
4. Detection of equipment lockouts, or of pipes freezing where it has no
   sensor.
5. Alert delivery without Wi-Fi, HA, the site uplink and a notification path.
   `ha_acknowledged` means that HA processed the alert, not that a person was
   told.
6. That all outputs off is thermally safe at an unoccupied cold site.
7. Wall time after an outage until SNTP succeeds; a schedule does not run
   until then.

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
   future (`rejected_stale`). With `time = unknown` (§2.9; there is no RTC),
   it relies on rule 1 alone and flags `freshness: transport_only`.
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
| Attributes `call_reason` (demand/frost; mandatory when calling), `call_confidence` (`confirmed`; `unconfirmed` bench only; `line_only` only in an FB0 build) | ✓ | ✓ | ✓ |
| `binary_sensor` frost protection active | ✓ | ✓ | ✓ |
| Control T, humidity, source id, source age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, backstop state | — | — | ✓ if enabled |
| Per-channel `call` state + `hold` reason + `remaining_s` | W1, Y1, G | W1, Y1 | W1, Y1 |
| Per-channel `out` confidence and `confirm_scope` (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Frost setpoint (°C stored; HA `temperature_unit` per device; read-only unless the installer allows) | ✓ | ✓ | ✓ |
| Problem binary sensor per alert class; alert list with `report` level | ✓ | ✓ | ✓ |
| `power`, `power_source`, `holdup` (diagnostic), `ac`, `time`, `ota`, `ha_link`, `ha_ack_pkg`, `control` | ✓ | ✓ | ✓ |
| Adapter commissioning record (date or `date_pending`, result; diagnostic) | ✓ in `c_adapter` | — | — |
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

| ID | Need | Status after power-architecture v4.1 |
|---|---|---|
| HD-1 | Outputs off in hardware during reset, boot, brown-out and watchdog timeout (adapter line `idle`). TPS3430 window limits. Firmware-readable ARM, WDO and fault register. | Answered [pa §5.2–5.3, §6.7]; register content is R4/R5 |
| HD-2 | W1/Y1 interlock with ≥ 50 ms break-before-make, extended to the adapter `cool` state. | Answered [pa §5.2, §5.6] |
| HD-3 | Read-back; passive PCT without TEST; line read-back in adapter mode. | Answered [pa §5.4, §6.6]; passive PCT derived (§2.3) |
| HD-4 | C-loss detection, hold-up, adapter link-loss signal. | Answered [pa §3–4, §5.5]; restart path is R1 |
| HD-5 | No RTC. | Closed: none in Rev A (lead ruling) |
| HD-6 | Humidity accuracy and self-heating at the sensor tab. | Open (bench) |
| HD-7 | Optional coarse frost-temperature element and an optional surface/supply probe input. | Open (Gate 2) |
| HD-8 | Bench: Shelly advert period and jitter, MAC stability, window hit rate with Wi-Fi associated. | Open (bench) |
| HD-9 | Self-heating budget for radio duty, screen, the power path and the hold-up cell. | Open (bench TH2) |
| HD-10 | The chosen flash part's maximum 4 KB sector-erase and page-program times (§1.2 flash slot; also shutdown step 2). | Open (Gate 2) |
| HD-11 | The adapter encoding and its fail-safe properties. | Answered [pa §6] |
| HD-12 | FB1 comparator self-test; ADC scaling; Y_PF/BLOCK/fault-register access. | New: R2, R4–R6 (§5.6) |

### 9.2 Deterministic host tests (CI, no hardware)

1. **State map:**
   - every `call[ch]` transition, including WAITING↔HELD with overlapping
     timers and conditions;
   - `out[ch]` for every row of §2.3 and §2.8, including `open` (M16) versus
     `faulted` (M5) from the TS_x/CS_x signature;
   - `off_no_ac` only device-wide, and only in ride-through or on the bench;
   - an absent channel never trips anything;
   - `T_SETTLE_MAX` → E16.
2. **Prerequisites:**
   - each §3.5 row blocked in turn gives the correct state and reason,
     including `R_LOW_AC` (running calls continue, new calls refused);
   - the G-then-Y1 sequence on switches (M7 → BLOCK_G only, E14, W1 still
     callable; an impossible "unconfirmed" → E16, never E14);
   - the same sequence on the adapter line (`idle`→`fan`→`cool` only after FB1
     confirms G; end `cool`→`fan`→`idle`).
3. **YG encoding:** for every (REQ_Y, REQ_G, ARM, `Y_PF`) combination, L4
   never drives QA without QB; QA = Y, QB = G; ARM clear → `idle`.
4. **Timers and hysteresis** at boundaries (t − 1 s, t, t + 1 s) for both
   profiles, in both `power_source` modes.
5. **Frost:**
   - every mode × frost transition, including mid-cooling
     (`ENDING` → `CHANGEOVER` → W1) and the return;
   - frost blocked in safe mode, `shutdown`, and by every all-scope fault
     **including M5b**; frost **not** blocked by M7/M16/M19 on Y1, G or the YG
     line (the Sun Peaks open-Y1 case);
   - °C storage with °F display rounding.
6. **Power (M3) and hold-up**, with a simulated PF line and clock:
   - PF for 0.5 s during cooling: Y1 off at the PF time, W1 and G continue,
     no reset, `power_dip` logged, `Y_PF` cleared only after both the Y1
     min-off from PF and PF release (V_bus > 20 V for ≥ 1 s);
   - adapter mode: PF during `cool` leaves `fan`;
   - PF for exactly 0.99 s / 1.00 s / 1.01 s around `T_C_LOST`;
   - shutdown order Y1 → W1 → G; an in-flight flash op is allowed to finish;
     total ≤ 5.5 s with the publish time-box shortened accordingly; no Wi-Fi
     association attempted; power returning mid-sequence does not abort it;
   - A21 published when MQTT was connected, otherwise raised at the next boot;
   - `F_PF_HW` from ADC/comparator disagreement ≥ 1 s and from a P7 result
     outside 1.2–2.0 s;
   - `holdup`: charge stop above 60 °C and resume below 55 °C; C_est
     arithmetic against reference values; no A23 for normal charging ≤ 20 min;
     A24 on M18;
   - power-loss resets excluded from the reboot loop.
7. **OTA:**
   - downloads allowed during calls and while `holdup ≠ ready`;
   - restart only with no call or demand (never in `ENDING`);
   - none in `ride_through`, `shutdown`, safe mode or with an INSTALLER-class
     fault;
   - C loss during download (partial image never bootable) and during
     `verifying` (rollback, A30);
   - schema compatibility.
8. **Scheduler**, with a simulated clock:
   - kick intervals stay in 950–1360 ms under injected latency up to 80 ms;
   - the tick waits rather than kicking early;
   - a missed full tick for > 12 s stops kicking;
   - flash-slot operations never overlap a kick deadline;
   - the YG line monitor meets ≤ 200 ms from fault to REQ clear while a 600 ms
     flash op is in progress, and can only clear REQ pins;
   - the build-time check rejects any peripheral route to WDI, ARM, REQ or
     TEST.
9. **Fault responses:**
   - every §5.2 row via the output model, with its scope, AUTO/ACK/INSTALLER
     authority and alert code (including E24 kinds and E26);
   - the scope table of §5.3, row by row: which channels stay callable;
   - HA ACK only when the installer has enabled it, and never for
     INSTALLER-class faults;
   - the 24 h escalations in op_time, across a simulated reboot;
   - E25: ACK on the 1st and 2nd occurrence, INSTALLER on the 3rd within 7
     days of op_time, ACK again when the oldest falls out of the window; ACK
     refused while P7 still fails;
   - no condition reason ever publishes a `remaining_s` (property test over
     all §3.5 rows; `R_LOW_AC` explicitly);
   - `control ∈ {safe_mode, commissioning}` is always published alongside
     `R_NOT_READY`;
   - the M6 classification (short / healthy / PF);
   - M19 from simulated comparator streams: link, no_output, and a
     confirmation exactly at 3 cycles;
   - M15 rules P-COOL, P-FAN, P-NOCOOL with recorded temperature traces,
     including an open-window false-positive case (warning only, no output
     change).
10. **Wall time (§2.9):** with `time = unknown`, no setback transition runs
    and the last setpoint is kept; on sync, the current period is applied
    unless a user/HA change happened since boot; A31 after 10 min; alert
    timestamps back-filled; HA freshness `transport_only`.
    **A21 outage:** `unknown` before sync; updated in place on the first sync
    of a boot with the bound from the anchor; several unsynced boots give one
    combined bound; no anchor or no sync → stays `unknown`; a non-SNTP value
    never moves the anchor.
11. **Dew point:** Magnus reference values; margin hysteresis and hold; each
    input crossing `DP_MAX_AGE` separately; a missing commissioning record.
12. **BLE:** simulated advert streams with jitter, drift and gaps; window
    ≤ 4 s; the 10 % duty cap; ≤ 1 wide scan per 30 min.
13. **HA:**
    - a simulated broker with retained and queued commands (never applied);
    - stale `ts` rejected; `transport_only` when unsynced;
    - `report` levels (PUBACK ≠ ack) and `ha_ack_pkg` absent/present;
    - resync order;
    - per-profile discovery (no fan entities without G);
    - frost while Off publishes mode `off`, action `heating`, `call_reason:
      frost` and the binary sensor on.
14. **Commissioning:** `c_adapter` cannot leave commissioning without the
    observation record; `c_adapter` without both Y1 and G is rejected; MODE
    link mismatch → M12. Observation steps: 5/10/10 min defaults, ended by
    the installer's result but never before min-run, normal call end, next
    step waits for `Y_MIN_OFF`/`CHANGEOVER`, a trip fails the check. Record
    stamped `(boot_no, op_time)` + `date_pending` while `time = unknown` and
    restamped on sync.
15. **Persistence:** CRC and torn-write cases for every record, including the
    power history and op_time.
16. A regression test with every bug fix, for its class.

### 9.3 Only target, HIL or bench can show (reported separately)

Bench IDs are bench-plan v3's.

- Outputs off during reset, boot, brown-out and watchdog. Interlock and
  break-before-make. PCT, TS open-load and mismatch-trip timing (T-F tests,
  T-F16).
- Watchdog never fed by a peripheral. Kick-interval histogram on the target
  under Wi-Fi + BLE + LVGL + OTA flash writes. YG line-monitor latency during
  flash writes.
- Read-back on real AC with coil and electronic loads: settling and the
  passive PCT.
- PF threshold and timing, `Y_PF`, the hold timer (P7), ride-through without
  reset, and whether the shutdown sequence with one publish fits the hold-up
  at end-of-life capacitance (P-tests). The restart behaviour after shutdown
  (R1).
- Adapter: encoding, fail-safe decode on open/short/reset, interlock with W1,
  FB1 thresholds and M19 timing, commissioning observation (AD tests), all on
  fixtures only.
- BLE hit rate and duty (HD-8); self-heating with real radio, screen and
  hold-up charging (HD-9); dew point compared with self-heating (HD-6).
- HA latency and LWT timing on a real AP and broker. The default thermostat
  card rendering of Off + heating on a real HA instance (no hardware needed).
- OTA power-loss rollback.
- M15 plausibility thresholds need real site traces; host tests use recorded
  or synthetic traces only.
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
- Q-HA3: accept that "Reported" needs the HA package (an install
  prerequisite, §7.3).
- Q-HA4: can HA command templates render the current time?
- Q-B2: BLE encryption.

Closed in v4 (lead rulings on UX §8.9, 2026-12-10 ~11:00 Pacific):

- Q-A2 (`on_line_only` wording): UX §8.4 wording adopted (§2.8).
- Q-M15: M15 accepted as a warning only (§5.3). Thresholds (R8) stay
  proposals, to be tuned from site traces.
- R3 (`F_PF_HW` re-arm class): ACK, INSTALLER after 3 in 7 days (§5.3).

Closed in v3:

- Q-A1 (adapter feedback): FB1 adopted (lead ruling).
- Q-M2 (open Y1 blocking frost): closed by the scope table; M16 blocks that
  channel only (lead confirmed).
- Q-M2b (frost after a master short): no; block all and alert (lead ruling).
- Q-C1 (hold-up): yes, 12 F supercap hold-up [pa §3].
- HD-5 (RTC): none in Rev A; NTP only (lead ruling, §2.9).
- G8–G15: closed (§5.6).

Closed earlier: Q-F3 (safe mode all-off), Q-P1 (withdrawn), Q-B1, Q-M1.

New in v3:

| ID | Question | For |
|---|---|---|
| Q-S1 | On time sync, apply the current night-setback period unless the user changed something since boot (§2.9)? | hw-ux, lead |
| R1, R2, R4–R7 | Electronics items in §5.6 (restart after shutdown, FB1 self-test, register access, attribution, ADC scaling, M17 charging); in progress on `docs/gate1-power3` | hw-electronics |

UX §8.8 concerns, answered (v2, updated for v3):

| # | Concern | Answer |
|---|---|---|
| 1 | G unconfirmed blocks cooling: reason and E14? | §3.5: G not conducting → M7 → BLOCK_G, E14 (kind `no_response`), `R_FAN_FAULT`; W1 stays available. "Unconfirmed" cannot occur; if it does → E16 with `R_READBACK`. In adapter mode: E24. |
| 2 | A70 delay | A70 is bench only. HA automations key on alerts (§7.3). |
| 3 | `R_CHARGING` has no time | Removed; every hold is exact (§2.2). The hold-up never delays calls (§2.4). |
| 4 | HA `off` + `heating` | Mode `off`, action `heating`, mandatory `call_reason`, frost binary sensor (§2.6). |
| 5 | Frost unit | °C stored, 1 °F / 0.5 °C display step (§2.6). |
| 6 | "Reported" depends on the HA package | Install prerequisite, plus `ha_ack_pkg` detection (§7.3). |
| 7 | `t_settle` bound | `T_SETTLE_MAX` = 2 fast ticks, then E16 (§2.3). |
| 8 | Single-channel `off_unknown` vs A71 | `off_no_ac` is device-wide; A71 is bench only (§2.3). |

UX v3 §8.9 concerns, answered in v4 (lead rulings):

| # | Concern | Answer |
|---|---|---|
| 1 | E25 re-arm class | ACK; INSTALLER after 3 in 7 days, op_time window (§5.2 M3 row, §5.3). |
| 2 | Adapter fan word | Same words as switched channels, "Calling for fan"; text owned by UX (§2.8). |
| 3 | Sent-but-not-confirmed wording | Follows UX §8.4 for `on_unconfirmed` and `on_line_only` (§2.3, §2.8). |
| 4 | `R_LOW_AC` time | Condition; never carries `remaining_s` (§2.2). |
| 5 | A21 before sync | `outage = unknown` until the first sync of a boot, then updated in place to "up to N min"; never-synced stays unknown (§2.9). |
| 6 | M15 false positives | Warning only, ACK class, not auto-cleared (§5.3). A74 HA notification is UX Q23 (Stefan). |
| 7 | Observation-step duration | 5 / 10 / 10 min defaults, not before min-run, then a normal call end (§2.7). |
| 8 | Record date while clock unset | `(boot_no, op_time)` + `date_pending`, restamped on sync (§2.7). |
| 9 | `R_NOT_READY` as the only signal | Never; `control` is the signal for safe mode and setup (§2.2). |
