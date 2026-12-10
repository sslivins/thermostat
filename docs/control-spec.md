# Control specification (draft v8)

v8 (2026-12-10 Pacific) aligns to **power-architecture v4.3** and bench-plan
v5 (`docs/gate1` @ c534afd) per its §7.1 table, and to Stefan's answers in
requirements/architecture at 0c9aacd:

- **F17/R11:** the AC_FAIL detector and GAP latch; new `brownout` power
  state; T_C_LOST from AC_FAIL; min-off restarts from the time GAP was set;
  ≤ 1.674 s worst case to de-energised terminals (§2.4).
- **F18:** the pa §5.3 WDI pulse contract (§1.2).
- **F19:** the pa §5.8 terminal timing/permission table: M6/M7 ≤ 28 ms, one
  60 ms dead time, the interlock arbiter, overlap **≤ 30 ms at any
  terminal** (requirements now match), persistent G short blocks all,
  `TRIP_TEST`/CLR_TEST for the L3 self-test (§5).
- **F20:** FB1 frame freshness, the `T_REST` rest rule, early-I_CONF STUCK
  codes, Y fed through K_G; cooling stays held under A75 for v1 (lead
  ruling; revisit after AD15) (§2.8).
- Queued lead items: Q-C2 closed; OTA ignores `R_RECHECK`-only holds; the
  `adapter_retest` status field; A21 `combined_into` with group
  acknowledge and `outage_s` retired (§2.5, §2.8, §2.9).
- **Stefan, 2026-12-10:** Home Assistant through a HACS custom integration
  over a local WebSocket, **no MQTT**; Gate 1 API shape in §7.2. Frost
  default 5 °C. Mercer Island assumes C direct; the adapter stays supported.
- UX-visible changes U20–U30 are in §10.

v7 (2026-12-10 ~11:40 Pacific) applies the hw-lead rulings on UX v5 §8.9
(`docs/gate1` @ cc7bb06, UX v5 0cddf8e): **item 1**: the A75 re-test is not
blocked by the cooling it holds; Reset may pause fan-only ≤ 1.5 s; OTA treats
`R_ADAPTER_CHECK`-only holds as not pending (§2.5, §2.8, §5.3). **Item 2**:
`call[G]` stays `CALLING` through the mid-call re-drive (§2.8). **Item 3**:
"leaving the step" is navigation or the PIN session ending only (§2.7).
**Item 4**: a voided check record keeps W1 and frost heat unless W1's side
changed; new `R_RECHECK`, E22 kinds `recheck` / `recheck_all`; A60 stays
(§2.7, §3.5, §5). Power4 (F18/F19/F20 details) still pending. UX-visible
changes U15–U19 are in §10.

v6 (2026-12-10 ~11:25 Pacific) answers Gate 1 delta review #2 (issue #1
comment 7597551047) per the hw-lead rulings: **F17** short AC interruptions
without PF restart the compressor min-off (`ac_gap`, §2.4) and the ≤ 2.0 s
input-loss deadline; **F20** cooling held while A75 is active
(`R_ADAPTER_CHECK`, Q-S3 reversed); **F21** commissioning protective abort,
per-step evidence, no check during A75, record invalidation; **F24** OTA idle
definition and confirmed-output wording; **F18** Q-S2 conditions. Electronics'
power4 (F18 WDI waveform, F19 timing/permission table, F20 G-out proof and FB1
freshness) was not on origin; placeholders are listed in §5.6. New R11.
UX-visible changes U8–U14 are in §10.

v5 (2026-12-10 ~11:20 Pacific) aligns to **power-architecture v4.2** and
bench-plan v4 (`docs/gate1` @ 4ff9c81, power merge 342d200) per its §7.1
table: shutdown step 5 releases `RUN_HOLD` (R1); measured thresholds V_AC
18.7 / 19.2 VAC, hold-up ready 2.39 / 2.30 V, charge stop 57 / resume 52 °C,
M17 C_est < 6.6 F; M3 `F_PF_HW` bands, M17 and the new M20 (FB1 self-test)
rows; the boot order with the latch test; latch access through the status
chain (R4) and attribution (R5). R1, R2, R4–R7 are closed; R8–R10 remain
(§5.6). UX-visible changes are listed in §10.

v4 (2026-12-10 ~11:05 Pacific) applied the hw-lead rulings on UX v3 §8.9
(`docs/gate1` @ 28f06c7): E25 re-arm class, adapter and unconfirmed wording,
condition holds without time, the A21 outage bound before sync, M15 warning
only, observation-step durations, the commissioning-record date and
`R_NOT_READY`. Answers are in §10.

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

- `docs/gate1` @ `4ff9c81`: [requirements](requirements.md),
  [architecture v2](architecture.md), [bench plan v4](bench-plan.md),
  [UX v3](ux-direction.md).
- **[power-architecture v4.2](power-architecture.md)** (merged in 342d200).
  It is the single source for the power path, hold-up, enable chain,
  watchdog, read-back, the fault matrix (§5.5, rows M1–M20 with the blocking
  scope; status register and attribution §5.7) and the adapter (§6, scheme 1
  with FB1 feedback and its self-test). Where this document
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
- **[pa §n]**: power-architecture v4.2 section n.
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
  v4.2 is in §5.6.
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
| **Fast tick** | every **1.0 s**; the timer is re-anchored to the previous WDI falling edge | Check ARM and REQ pin state against the L3 command. Read the status register chain [pa §5.7] and check its integrity bits (fixed 1 / fixed 0; mismatch → `F_READBACK_HW`). Latches are only read here; they are cleared only by the CLR_BLK / CLR_YPF / CLR_TEST strobes under their hardware gates (§5.3). AC_FAIL / V_AC and PF / V_bus cross-checks (§2.4). In `c_adapter`, read one FB1 frame: line idle → I_LINK± = I_CONF± = 0, CYC advanced since the last tick and ZC_OK = 1 while V_AC is normal; otherwise M20 (§2.8). Run one timer step. Check that the last full tick is ≤ 12 s old. Then emit one WDI pulse (contract below). | Yes, last step |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation (sensor values and ages), L2 demand, L3 supervisor, L4 command, state-map publish to UI/HA queues | The fast tick refuses to kick if no full tick has run for > 12 s |
| Event ticks | sensor reading, user or HA command, hardware-trip IRQ, AC_FAIL/PF IRQ, power-state change, BLE result | Full tick at the next fast tick (≤ 1 s); a trip or AC_FAIL/PF IRQ is timestamped in its ISR and handled at once (§2.4) | — |
| **YG line monitor** (`c_adapter` only) | samples every **4 ms** while `yg ≠ idle`; evaluates per AC cycle | Reads the 8-bit FB1 frame `I_LINK+, I_LINK−, I_CONF+, I_CONF−, CYC[2:0], ZC_OK` [pa §6.6] on its dedicated SPI host (SPI3, < 10 µs, no bus sharing; R9 closed). A frame is **fresh evidence** only if CYC advanced by exactly 1 since the last counted frame; unchanged CYC is not counted again; a jump > 1 is logged and the missed cycles count as no evidence. CYC not advancing for > 33 ms with ZC_OK = 1, or ZC_OK = 0 while V_AC is normal → stale path → **M20**. Applies the §2.8 table and the M20 dynamic checks to fresh frames; on M19, M20 or early I_CONF clears REQ_Y and REQ_G at once and flags the control task. IRAM-resident timer ISR, ≤ 20 µs per sample. | No |
| Built-in T/RH read | 30 s [proposal] | I²C read inside a full tick | — |
| Hold-up housekeeping | every full tick | V_SUP, cell NTC, CHG_INH (§2.4); `RUN_HOLD` is set once at boot and never toggled here | — |
| BLE windows | §6 | Radio | — |
| Wi-Fi | ESP-IDF automatic light sleep, DTIM 3 (for self-heating, §1.3) | — | — |

Watchdog service (**F18; WDI contract per [pa §5.3]**). The TPS3430 acts only
on a **falling** WDI edge (CWD open, SET0 = SET1 = 1 strapped): an edge earlier
than tWDL (680–920 ms) or none before tWDU (1360–1840 ms) asserts WDO, which
clears ARM (M1). v4.2's "toggle per tick" gave an edge only every 2 s and is
withdrawn.

| Item | Firmware rule [pa §5.3 contract] |
|---|---|
| Idle level | WDI **low** between kicks (pull-down; low through reset and boot) |
| Kick | one pulse per valid fast tick: drive high, busy-wait, drive low; width **10–100 µs**; exactly **one falling edge per tick**. The three steps run with interrupts masked (≤ 100 µs) so an ISR cannot stretch the pulse past 100 µs. |
| Edge spacing | target **1000 ms** falling-to-falling; never **< 950 ms** after the previous edge (the tick waits) |
| Late tick | if the kick would fall **> 1300 ms** after the previous edge, firmware emits **no** edge and lets WDO fire (M1). It never "catches up" with an early or doubled edge. |
| First kick | after the TPS3430's tRST, and only after the first complete fast tick of the boot |
| Source | the control task's GPIO write only; no LEDC/RMT/MCPWM/GPIO-matrix route (build-time check below) |

- WDI is a plain GPIO that only the control task drives, as the last step of a
  fast tick whose checks passed [pa §5.3]. No peripheral, ISR or other task
  drives it. A build-time check confirms that no LEDC/RMT/MCPWM/GPIO-matrix
  route reaches WDI, ARM, REQ, TEST, RUN_HOLD, CHG_INH, CLR_BLK, CLR_YPF,
  CLR_TEST, BLK_TEST or FB_TEST/FB_POL [pa §5.2, §5.3, §5.7, §6.6]. In adapter
  mode the REQ_Y (QA) and REQ_G (QB) pins are covered by the same check (§2.8).
- **The only ISR that touches an output pin is the YG line monitor.** It can
  only **clear** REQ_Y and REQ_G, never set them, never touch ARM or WDI. v6's
  optional AC-gap ISR is gone: R11 was adopted in its preferred form, so
  AC_FAIL drops EN_YA in hardware (§2.4). The AC_FAIL/PF and trip ISRs only
  timestamp and flag. The line monitor is IRAM-resident with its data in DRAM,
  so it keeps running during a flash slot and the M19 deadline (≤ 200 ms,
  [pa §5.5]) holds while flash is busy.
- **Kick timing:** the fast-tick timer is set 1000 ms after the **actual**
  previous falling edge, so lateness does not accumulate. Design target: edge
  interval 1.0 s ± 80 ms [proposal], inside the contract's 950–1300 ms (30 ms
  and 60 ms margins to the datasheet window). An interval that would exceed
  1300 ms is a deliberate watchdog reset (M1).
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
| HA push (WebSocket, §7.2) | `state` deltas coalesced ≥ 1 s per field; sensor values ≥ 10 s apart; `heartbeat` after 30 s without another message | HA load; session liveness (§7.3) |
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
| `power` | §2.4 (`dc_injected`, `c_ok`, `ride_through`, `brownout`, `shutdown`, `dark`) | power manager |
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
| `adapter_retest` (`c_adapter` only) | `{state, cause?, at?}` (§2.8, A75 re-test status) | L3 |
| `ha_link` | §7.3 | HA API session |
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
`R_OTHER_ON`, `R_NO_TEMP`, `R_DP_*`, `R_FROST`, `R_FAN_FAULT`, `R_READBACK`,
`R_ADAPTER_CHECK`, `R_RECHECK`) has no `remaining_s`. The only time it may carry is the secondary "longest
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
  across the **open** switch within t_seen = 18–22 ms [pa §5.4]. Expected pattern per
  channel: `SEEN+ = ¬EN_A`, `SEEN− = ¬EN_B`. For a direct channel, EN_A = EN_B =
  EN_x.
- **TS_x** (terminal to C, per channel) separates an **open** terminal from a
  **shorted** switch while the master is open (M16 versus M5).
- Mismatches with the master closed (> t_gate = 22.5–27.5 ms) trip in hardware:
  M6 (uncommanded conduction, ARM cleared) and M7 (commanded polarity not
  conducting, BLOCK_x only), each ≤ 28 ms from fault to de-energised terminal
  [pa §5.5, §5.8].

**Device-level AC signal** `ac`, from the dedicated V_AC sense (R–C,
average-responding, ±0.7 VAC uncalibrated, ±0.3 VAC after the P11 one-point
calibration) [pa §3.7, §4]. V_bus is not used for it.

| `ac` | Condition (measured V_AC) | Effect |
|---|---|---|
| `ok` | ≥ 18.7 VAC; after `low`, only once > **19.2 VAC** | none |
| `low` | < **18.7 VAC** for ≥ 2 full ticks, AC_FAIL clear (true ≥ 18.0 VAC at the edge, uncalibrated) | **New calls refused** (`R_LOW_AC`); running calls continue unless AC_FAIL fires [pa §4]. A73 (kind `low`) after 60 s. |
| `absent` | AC_FAIL asserted (`ride_through`, `brownout`, `shutdown`; §2.4) | §2.4 governs |
| `unknown` | `dc_injected` bench with no R–C connected | calls run unconfirmed (bench only) |

The R–C sense is present whenever the device is powered from the
installation, so `on_unconfirmed` exists **only on the `dc_injected` bench**.

| Commanded | Read-back [pa §5.4] | `out[ch]` | Firmware response | UI/HA |
|---|---|---|---|---|
| on | neither polarity seen, `ac = ok/low` | `on_confirmed` | none | "Calling for …" |
| on | neither polarity seen, `ac = unknown` (bench) | `on_unconfirmed` | Keep commanding; A70 after 10 min | "<Heat/Cooling/Fan> call sent · can't confirm" (UX §8.4 owns the text) |
| on | a commanded polarity seen after blanking | `faulted` | **M7** (hardware BLOCK_x, ≤ 28 ms): `F_NO_RESPONSE_x`; **this channel only** | Output fault |
| off, master closed | a polarity not seen | `faulted` (attributed channel) | **M6** (hardware trip, ARM cleared, ≤ 28 ms); firmware classifies with a post-trip PCT (§5.2) | Output fault, or A72 |
| off | both polarities seen (master closed), or PCT healthy (master open) | `off_confirmed` | none | — |
| off, PCT | CS_x not seen (or one polarity) **and** TS_x not seen | `faulted` (all present channels: not attributable) | **M5** `F_STUCK_ON`: PERMIT denied, **all channels blocked** | Output fault (E26) |
| off, PCT | CS_x seen **and** TS_x seen | `open` | **M16** `F_OPEN_x`: BLOCK_x, **this channel only** | "<Channel> not connected" (E12–E14, or E24 in adapter mode) |
| off, PCT | MS not seen, CS seen | all `faulted` | **M5b** `F_MASTER_SHORT`: ARM refused, **all blocked, frost included** | E10 |
| off, PCT | nothing seen, R–C present | all `faulted` | Every load open, or R/C swapped: commissioning fault | E22 |
| off, PCT | nothing seen, R–C absent, device powered from C | all `faulted` | Impossible while powered from C (outside ride-through): `F_READBACK_HW` | E16 |
| off, PCT | nothing seen, `ac = absent` during ride-through or brown-out, or `ac = unknown` on the bench | `off_no_ac` | No fault. On the bench, A71 after 60 s. | "No 24 V detected" |
| any | from a REQ or master edge until resolved | `settling` | Bounded by `T_SETTLE_MAX` | Previous word |
| channel not present | ignored | `not_present` | Excluded from trips and from `ac` (PRESENT mask) [pa §5.2] | Hidden |

`out[ch]` value `tripped` (v2) is renamed `faulted`, and `open` is new; both
map to `call[ch] = FAULTED` unless the scope table (§5.3) says otherwise.

Answers to UX §8.8 (kept from v2):

- **Concern 7, bounded `t_settle`.** Hardware gating is t_gate ≤ 27.5 ms and t_seen ≤ 22
  ms, so the hardware decides within about 50 ms of an edge [pa §5.4, §5.8].
  Firmware samples at the next fast tick after ≥ 50 ms. `T_SETTLE_MAX` is 2
  fast ticks (≤ 2.72 s at the window maximum). A channel still unresolved after
  that contradicts the hardware contract, so firmware raises `F_READBACK_HW`
  (E16, latched, §5.2).
- **Concern 8, A71 is device-level.** `off_no_ac` derives only from the
  device-level `ac`, never from one channel. With C power it occurs only
  during the ≤ 1.0 s ride-through or a brown-out, which §2.4 handles, so A71 is now a bench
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
The hardware is [pa §3.5–§4]:

- **AC_FAIL** at the R–C input: DEAD (|v| < 6.4 V for > t_DEAD 2.7–3.3 ms)
  OR LOWPK (no peak above 16.5–17.5 VAC for 11.25–13.75 ms). In hardware, with
  no firmware in the path, it drops **EN_YA** at once (Y de-energised
  ≤ 0.1 ms), sets the set-dominant **GAP** latch, raises an IRQ (the same line
  as PF) and charges the hold timer.
- The integrating hardware **hold timer** T_HOLD_HW: continuous AC_FAIL trips
  it 1.30–1.60 s after the loss (`TRIP_PFHOLD`, ARM cleared). Repeated dips
  accumulate, so a chopped loss still trips it.
- **PF** on V_bus (< 15 V): a second, independent Y drop through `Y_PF`, and
  firmware's "running on the cell" signal (shutdown versus brown-out). It is
  **no longer the start of any timer**, except as the backup when AC_FAIL
  failed "AC present" (below).
- A **15 F** supercap hold-up behind a TPS61094 (`RUN_HOLD`, EN = VIN_OK ∨
  RUN_HOLD) [pa §3.2–§3.6].
- The **V_SYS supervisor** (3.10 V ± 1.5 %): ARM cleared and every EN low
  (M2) [pa §5.3].

AC_FAIL and PF are live status bits that firmware cannot clear. GAP, `Y_PF`
and `TRIP_PFHOLD` are latches read in the status chain [pa §5.7].

| `power` | Entry | Calls | Radio, screen, OTA | UI/HA |
|---|---|---|---|---|
| `dc_injected` | Rev A bench: logic rail from isolated DC (configuration flag) | Normal | Normal | "Bench power" |
| `c_ok` | `power_source` setting equals the MODE link (M12), AC_FAIL clear, `ac ∈ {ok, low}` | Normal (`ac = low`: no new calls) | Normal | "Powered by C wire" / "Powered by adapter" |
| `ride_through` | AC_FAIL asserted, for < `T_C_LOST` | **Y1 off at once in hardware** (EN_YA, GAP); W1 and G continue | Normal; no new flash ops start; no OTA restart | unchanged; event logged |
| `brownout` | AC_FAIL asserted continuously for `T_C_LOST` = 1.0 s **with PF released** (the buck still carries V_SYS) | Ordered all-off (Y → W1 → G); **every call refused** (`R_LOW_AC`) until AC_FAIL has been clear ≥ 1 s **and** V_AC ≥ 19.2 VAC measured | Device stays up; radio and screen normal; flash slots allowed; no OTA restart | A73 kind `brownout` |
| `shutdown` | AC_FAIL asserted continuously for `T_C_LOST` **with PF asserted** (running on the cell: C loss confirmed); or PF asserting while in `brownout` | All off (order below) | Shutdown sequence | A21 |
| `dark` | Rail collapsed, or held in reset by the V_SYS supervisor (M2) | Off in hardware | — | — (A21 at the next boot) |

- v7's `brownout` row (the logic-rail supervisor, M2) is folded into `dark`:
  firmware is not running in it. The name `brownout` now means power-
  architecture's input brown-out [pa §4].
- A `power_source` / MODE-link mismatch is M12 (safe mode, E23, §5.2), not a
  power state.
- **`T_C_LOST` timing:** it runs from the AC_FAIL IRQ timestamp while AC_FAIL
  stays asserted. If PF asserts while AC_FAIL is clear (the AC_FAIL detector
  failed "AC present"), `T_C_LOST` runs from PF instead [pa §3.5 single
  faults]; the cross-check below raises `F_PF_HW` for that case.

**AC_FAIL assert (`c_ok` → `ride_through`).** The IRQ handler is IRAM-resident;
it only timestamps the edge and flags the control task. It touches no pin: the
Y drop is in hardware, so v6's clear-only "AC-gap ISR" no longer exists.

1. Hardware has already dropped EN_YA and set GAP. In adapter mode the line
   drops from `cool` to `fan` (only the G code stays driven) and the adapter
   releases Y-out ≤ 73.9 ms after the loss [pa §3.5]; whether the blower runs
   is not observed.
2. Firmware records a **protective stop of Y1** (min-run ignored) with an
   `ac_gap{t, source = gap}` event at the IRQ timestamp (F17 below). Y1's
   call state becomes `WAITING (R_MIN_OFF)` if demand remains.
3. No new flash operation is granted. One already in its slot finishes.
4. W1 and G are left running. A dip that clears within `T_C_LOST` costs one
   Y1 min-off and nothing else [pa §4: expected operation, not a fault].

**AC_FAIL clear before `T_C_LOST`:** back to `c_ok` without a reset. A
`power_dip{duration}` event is logged. GAP stays set until firmware clears it
after the min-off (below). The hold timer discharges slowly, so a second dip
soon after trips it sooner: the safe direction, and the reason a run of dips
can end W1 and G too (ARM cleared by `TRIP_PFHOLD`, AUTO re-arm per M3).

**Short AC interruptions (review F17; R11 closed in its preferred form).**
Rule: **any interruption that can have dropped the load restarts the
compressor min-off.** GAP makes that a hardware fact for every gap ≥ 3.3 ms
and every sag below 16.5–17.5 VAC for ≥ 13.75 ms: EN_YA is held off until
firmware strobes CLR_YPF, so **Y never re-picks** at the thermostat.
Firmware raises one internal event `ac_gap{t, source}`:

| Source | Evidence | Covers |
|---|---|---|
| `gap` | GAP latch with the AC_FAIL IRQ timestamp | every input gap or deep sag at or above the detector floor, whether or not PF follows |
| `pf` | `Y_PF` set with no GAP (AC_FAIL detector failed "AC present"; backup path) | the case P7 and the cross-check exist for; also raises `F_PF_HW` |
| `trip` | M6 on ≥ 2 channels classified `F_AC_INTERRUPT` (§5.2) | redundant with `gap` (any gap long enough to trip M6 also sets GAP); a `trip` with no GAP is logged as `trip_without_gap` for diagnosis |
| `fb1` (`c_adapter`) | On the Y polarity, while `cool` is driven, a fresh FB1 frame with I_CONF = 0 after it was 1 (one cycle is enough; M19 needs 3); seen by the 4 ms line monitor | interruptions on the adapter side (its own R–C, a relay supply blip) that the thermostat input does not see |

Response:

1. **Y is already stopped**, or is stopped now: `gap` and `pf` in hardware
   (EN_YA); `trip` by the ARM clear; `fb1` by the line-monitor ISR clearing
   REQ_Y in the same sample (line `cool` → `fan`; it may only clear, §1.2).
   The control task records a **protective stop of Y1** (min-run ignored) at
   its next fast tick.
2. `Y_MIN_OFF` (direct) or `D_MIN_OFF` (demand) **restarts from the event
   timestamp `t`** (taken in the IRQ or ISR), never from the later processing
   time. If Y1 was already off, a running min-off is extended to
   `t + min-off` if that is later.
3. `ac_gap` is logged with its source. `pf` keeps its existing alert path
   (A21 / E25) and `trip` raises A72 (`F_AC_INTERRUPT`, AUTO ≤ 3 per 24 h).
   `gap` and `fb1` events that recover within `T_C_LOST` are **expected
   operation** and are logged only; **A72 is raised after more than 3 short
   24 V dips in 24 h of op_time** (lead ruling Q-C2, closed).
4. W1 and G are not stopped by a `gap`/`fb1` event (the furnace board owns its
   own sequencing; the fan has no lockout). They stop only at `T_C_LOST` or
   when the hold timer trips.

**Re-pick residual.** At the thermostat there is none: GAP holds EN_YA off in
hardware. For `fb1` (an adapter-side interruption the thermostat input does
not see) the adapter can re-pick Y-out when its own supply returns, until the
ISR clears REQ_Y (≤ one 16.7 ms cycle) and the decoder releases (≤ T_A_FAILSAFE
60 ms). That is a stated residual for bench AD13.

**Below the detection floor.** A notch < 2.7 ms is indistinguishable from a
zero crossing and is assumed not to drop a coil [pa §3.5 assumption; bench P3
notch tests must show **no coil dropout without GAP**, otherwise the design
fails]. A sag that stays above 16.5 VAC is assumed to release nothing (bench
P3: the FX coils' hot must-release ≤ 16.0 VAC). A contactor's own inrush sag
that trips AC_FAIL stops the call it started (fail-off; bench P3 measures it,
and any change to V_LOW returns to review). Repeated dips each restart
min-off; `Y_CYCLES` counts only commanded starts.

**Deadline (lead ruling on F17).** The requirement is **≤ 2.0 s from loss of
24 VAC at the thermostat input to de-energised load terminals, adapter
included**. Electronics' designed worst case is **1.674 s** [pa §3.5]: Y
≤ 13.9 ms direct / ≤ 73.9 ms adapter; W1 and G ≤ 1.614 s direct / ≤ 1.674 s
adapter through the hold timer. The normal path (firmware `T_C_LOST` plus the
ordered off) is ≈ 1.11 s / 1.17 s. Firmware adds at most **0.1 s** from
`T_C_LOST` to all REQ low (step 1 below). A hung MCU **and** an open hold-timer
resistor is a double fault (M1 ≤ 1.84 s after the last kick, which can exceed
2.0 s): stated, not claimed. An empty hold-up cell still guarantees fail-off in
hardware (V_SYS supervisor); only the ordered sequence and the publish are
lost.

**Cross-checks → `F_PF_HW`** (M3, every fast tick; E25) [pa §3.7]:

- AC_FAIL asserted ≥ 1 s while V_AC ≥ **19.0 VAC** measured, or AC_FAIL clear
  ≥ 1 s while V_AC < **15.0 VAC** measured;
- PF asserted while the 100 ms minimum of V_bus is > **21.0 V**, or PF released
  while it is < **14.0 V**, for ≥ 1 s;
- the boot proof test **P7** (§5.5) fails.

**Clearing GAP and `Y_PF`.** Firmware strobes **CLR_YPF** [pa §5.7], which
clears both latches, only when **all** hold:

- the Y1 min-off that started at the latest `ac_gap` has elapsed;
- AC_FAIL has been clear for ≥ 1 s, and PF is released (V_bus > 20 V for
  ≥ 1 s).

CLR_YPF is gated in hardware to AC_FAIL = 0 **and** PF = 0, and both latches
are set-dominant. Until they are cleared EN_YA stays low in hardware, whatever
the prerequisites say. A CLR_YPF line stuck high would let the latches clear
as soon as the input recovers, leaving the min-off to firmware alone; the boot
P7 check finds that (`F_READBACK_HW`, §5.5).

**Brown-out (`ride_through` → `brownout`).** At `T_C_LOST` with PF released:

1. Ordered all-off as shutdown step 1 (Y1, then W1, then G; REQ low, then ARM
   clear) within 0.1 s. Every channel records a protective stop; min-run is
   ignored and every min-off starts at the all-off time. The hold timer trips
   anyway 1.30–1.60 s after the loss (`TRIP_PFHOLD`), which is expected here.
2. The device stays up. Calls are refused with `R_LOW_AC` (a condition: no
   countdown, §2.2). A73 is raised with kind `brownout` ("24 V too low · all
   calls stopped").
3. **Recovery:** AC_FAIL clear ≥ 1 s **and** V_AC ≥ 19.2 VAC measured → CLR_BLK
   (ARM = 0) clears `TRIP_PFHOLD`; then the boot rules apply without a reboot
   [pa §5.5 M3]: `BOOT_HOLD`, a PCT and the AUTO re-arm. All min-off timers run
   from step 1 [pa §5.8 row 12]; CLR_YPF follows the rule above. A73 clears;
   the event stays in History.
4. If PF asserts while in `brownout` (V_bus falls under 15 V), the device goes
   to `shutdown` from step 2 (outputs are already off).

**Shutdown sequence (`T_C_LOST` with PF asserted).** Once committed, it always
completes, even if power returns [pa §4]:

| Step | Action | Budget |
|---|---|---|
| 1 | Calls off in order **Y1, then W1, then G** (each REQ low, then ARM clear). In adapter mode: line to `idle` after W1. | ≤ 0.1 s |
| 2 | Wait for any flash operation already in its slot to finish; abandon any OTA write | ≤ 0.6 s (§1.2 slot worst case) |
| 3 | Persist the `power_lost` event, power history, op-time counter (§2.9), call states and timer origins | ≤ 0.3 s |
| 4 | Backlight off. If an HA session (§7.2) is open at this moment, send A21 once on it and wait for `alert_received`, **best effort**. No new Wi-Fi association or session is attempted. | publish time-boxed so that steps 1–4 total **≤ 5.5 s** from commit; never more than 5.0 s for the publish itself |
| 5 | **Release `RUN_HOLD`** [pa §3.6, §4 step (4)]. With the input still absent, EN = VIN_OK ∨ RUN_HOLD falls and the TPS61094 enters true shutdown (MODE is tied high in hardware). Firmware never drives EN or MODE. | — |

- The 5.5 s total is the shutdown phase in the hold-up sizing [pa §3.2]. Step
  2 can use up to 0.6 s of it; firmware keeps the **total** within 5.5 s by
  shortening the publish time-box [derived].
- **The publish never extends a call** [pa §7.1 F22]: every output is off at
  step 1, before any radio work.
- A21 reaches `sent` when written to the open session and `ha_acknowledged`
  only if `alert_received` arrives inside the time-box (§7.3). Otherwise it
  goes out again in the first `snapshot` after the next boot.
- The hardware hold timer clears ARM 1.30–1.60 s after AC_FAIL whatever
  firmware does (single-fault cover for a firmware hang), with the M1 watchdog
  behind it.
- **Power returns** [pa §3.6, R1 closed]:
  - *After the device went dark:* VIN_OK re-enables the converter in hardware
    and the MCU boots normally (boot rules, §3.8). No firmware action.
  - *During the sequence (before step 5):* the sequence still completes
    (outputs stay off, A21 stands). At step 5, VIN_OK keeps EN high, so the
    device stays powered. **Defined path:** if V_SYS has not collapsed 1.0 s
    after step 5, firmware performs a software reset and boots normally.
  - *Before firmware has set `RUN_HOLD` (early boot):* the device goes dark at
    once with no ride-through or publish; ARM is not yet set, so outputs are
    off. A21 is raised at the next boot.
- `RUN_HOLD` is set once at boot, before ARM is first set (§5.5), and released
  only at step 5. Any MCU reset drops it (hardware pull-down).

**Hold-up state `holdup`** [pa §3.3, §3.4, §3.7]. The cell is **15 F**. All
thresholds are **measured** values; electronics derived them from the true
limits with the ADC tolerance:

| `holdup` | Condition | Firmware action | Alert |
|---|---|---|---|
| `charging` | V_SUP < **2.39 V** (from `ready`: < **2.30 V**), cell < 57 °C | none; calls are **not** delayed | none, unless charging lasts > **25 min** (worst-case 15 F to ready 19.1 min, full 20.3 min [pa §3.3]): then A23 (M17) |
| `ready` | V_SUP ≥ **2.39 V**; stays ready until < **2.30 V** | none | — |
| `hot` | cell NTC ≥ **57 °C** measured, or NTC fault (reading outside −20…+100 °C; an open NTC reads hot) | **Stop charging: assert CHG_INH** (opens Q_CELL). Resume (release CHG_INH) below **52 °C**. The cell can still discharge through Q_CELL's body diode, so a degraded ride-through remains, but firmware takes no credit for it. | A23 (M17) |
| `degraded` | calibrated unit and C_est < **8.3 F** | none (service item) | A23 (M17, `F_HOLDUP_DEGRADED`) |
| `disabled` | OV cut-off latched (M18, LATCH_M18) | none; calls unaffected | A24 (`F_HOLDUP_OV`, INSTALLER) |

- **Capacitance estimate** [pa §3.4]: on every boot where V_SUP starts below
  **0.9 V**, firmware times the constant-current charge from **0.9 V to 2.3 V**
  and computes `C_est = I_CHG_cal × Δt / ΔV`. `I_CHG_cal` and the two-point
  V_SUP calibration come from bench P8(a) and are stored in the calibration
  record (§5.5). **Uncalibrated unit:** C_est is logged for information only
  and never raises `degraded`.
- **M17 never fires for normal charging** (R7 agreed); its triggers are
  exactly the four above (> 25 min charging, hot, NTC fault, calibrated C_est
  < 8.3 F).
- While `ready`, ≥ 9.28 J is usable on the worst-case cell against a 6.12 J
  cell-side need (7.65 J with the 1.25 factor) [pa §3.7], so the publish is
  expected to fit.
- In any `holdup` state other than `ready`, C loss still gets the ordered
  all-off (hardware guarantees it). Only ride-through and the publish are at
  risk, and A21 then goes out at the next boot.

C-loss behaviour, summarised:

- Outputs are safe all-off. Firmware never keeps a call running on the
  hold-up: Y1 stops at AC_FAIL in hardware, everything stops at `T_C_LOST`
  (1.0 s) in firmware and ≤ 1.674 s in hardware, adapter included [pa §3.5].
- **Adapter mode, the adapter loses its own R–C** while the thermostat stays
  powered: this is not a power state. The adapter relays drop; with FB1 the
  thermostat sees `fb1` (a Y-polarity I_CONF drop, above) and M19 within ≤ 3
  cycles mid-call, or at the next commanded Y/G (§2.8). W1 continues.
- **C returns:** boot rules apply (§3.8): full lockout, `BOOT_HOLD`, PCT.
- There is no fallback to any other power source. `F_C_LOST` and
  `F_ENERGY_STOP` no longer exist; C loss is matrix row M3 [pa §5.5].

### 2.5 OTA state and admission

| `ota` | Meaning |
|---|---|
| `idle` | — |
| `downloading(pct)` | Image being written to the inactive slot through flash slots (§1.2) |
| `ready_wait_idle` | Image verified; waiting for the no-pending-demand idle state below |
| `restarting` | All calls off; rebooting |
| `verifying` | New image running; self-test not yet passed (§5.5) |
| `rolled_back(ver)` | Previous image restored; alert A30 |

**One rule for all power states** [pa §4]:

- Download is allowed at any time in `dc_injected` and `c_ok`. It does not
  wait for `holdup = ready`.
- Restart happens only in the **no-pending-demand idle** state, and this is
  what power-architecture's "idle" shorthand means (lead ruling F24). All of:
  every channel `NOT_CALLING` (not `WAITING`, `HELD`, `CALLING` or `ENDING`);
  no demand pending on any channel, frost and fan overrun included; no
  commissioning step or daily self-test in progress; ARM state settled (no
  re-arm sequence running). A demand that is only waiting on a timer or a hold
  therefore defers the restart. **Exceptions** (lead rulings on UX v5 §8.9
  item 1 and UX v6 §8.9 new item 2): a cooling or fan demand that is `HELD`
  **only** by `R_ADAPTER_CHECK`, **only** by `R_RECHECK`, or only by those
  two together (no other condition, no timer running) does not count as
  pending. In both cases the YG line is idle by construction (A75 cannot
  drive `cool`; a void never asserts REQ_Y/REQ_G), so the hold could
  otherwise block updates for as long as it lasts. After the restart, Y1
  starts again from the boot rules (full lockout, §3.8); A75 is re-tested at
  boot (§5.5) and an adapter-side void persists (the record is still void).
- In `ride_through`, `brownout`, `shutdown`, `safe_mode`, or with an INSTALLER-class fault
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
only. This answers UX §8.8 concern 5. `FROST_SP` defaults to **5.0 °C (shown
as 41 °F) at both sites** (Stefan, 2026-12-10; requirements F9), range
4–12 °C [range: proposal]. Whether guests may lower or disable it stays
open (UX Q18).

| Situation | Heat calls | Cool/fan calls | Shown |
|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | "Off" |
| `mode = off`, frost `armed` | Only if the frost floor triggers (§3.6) | none | "Off · frost protection 5 °C" (or "41 °F") |
| `mode = off`, frost `active` | W1 `CALLING` with reason `R_FROST` | none | "Off · calling for heat (frost protection)" + alert A60 |
| `mode = cool` or `fan`, frost `active` | W1 per §3.6 (cooling ends first) | Cooling `HELD` with `R_FROST`; G stays on in fan mode | as above |
| `control = safe_mode` | **none, frost included** | none | Alert E21; all off |
| `power` ∈ {`shutdown`, `dark`} | none, frost included | none | A21, or dark |
| `power = brownout` (24 V too low, device up) | none, frost included, until recovery (§2.4) | none | A73 kind `brownout` |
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
    "condenser + blower", "furnace, no condenser". **Evidence per step** (lead
    ruling F21): `fan` and `cool` need FB1 `on_confirmed` at adapter scope
    (§2.8) **and** the observer; W1 heat needs the thermostat's own switch
    read-back `on_confirmed` (W1 is not on the adapter) **and** the observer.
    The record (result and evidence per step, installer, date, the
    configuration hash below) is stored with the installer settings.
    **Without it, the device cannot leave commissioning in `c_adapter`.** This
    is the only check for swapped adapter outputs and swapped W/Y conductors
    [pa §6.5].
  - **No check while the confirmation path is doubtful:** the check cannot
    start, and a running check cannot progress to its next step, while A75
    (M20 L1/L2/dynamic) or any YG-line fault (E24) is active. A check in
    progress when A75 appears is aborted (protective stop, below) and must be
    restarted from step 1 after the re-test passes.
  - **FB0 builds** cannot complete the mandatory adapter check: FB0 is not an
    automatic fallback for FB1 commissioning (lead ruling F21; any FB0
    commissioning path is held for separate scope approval). An FB0 build in
    `c_adapter` stays in commissioning with E22.
  - **Authority:** running this check on live equipment is physical work
    that needs Stefan's authorization for the identified site, revision and
    equipment, and a qualified person for any work at the equipment
    (hardware-design gates). The spec defines behaviour only.
  - **Observation step durations** (UX §8.9 item 7, accepted by the lead as
    defaults; installer-editable): `fan` 5 min, `cool` 10 min, W1 heat 10 min.
    A step with a **good** result ends at its duration or when the installer
    records it, whichever is first, but never before the channel's min-run
    (`Y_MIN_RUN`, `W_MIN_RUN`); it then ends like a normal call (`cool` →
    `fan` for `FAN_OVERRUN` → `idle`).
  - **Protective abort** (lead ruling F21): the installer's Stop, an
    "unexpected" observation (wrong equipment runs, or something runs that
    should not), missing FB1/read-back evidence, any output fault (M6, M7,
    M16, M19 …), A75, or **leaving the step** ends the step **at once as a
    protective stop**: min-run is ignored, no fan overrun on an unexpected
    result (all of the YG line's codes are released; a wrong-device result
    may mean the fan is not what G drives). Restart lockouts are **kept**:
    `Y_MIN_OFF`/`W_MIN_OFF` start at the stop, and the next attempt also waits
    for `CHANGEOVER`. The check fails; the record says which step and why.
  - The next step waits for its own timers (`Y_MIN_OFF`, `CHANGEOVER`).
  - **"Leaving the step"** (UX v5 §8.9 item 3, lead ruling) means only: an
    explicit navigation away from the step screen (Back, Home, settings
    exit), or the installer PIN session ending. The step screen keeps the
    PIN session alive while a step runs, so the session can end mid-step
    only by an explicit lock/sign-out or a reboot (a reboot ends the step by
    the boot rules anyway, §3.8). A display timeout, dimming or night cap is
    never "leaving" (UX keeps the step screen on for the whole step), nor is
    an alert overlay or an HA/network event. Firmware owns this list; the UI
    reports navigation and session-end events to it.
  - **Record invalidation:** the stored record is bound to a hash of profile,
    configured terminals, `power_source`, the MODE link reading, the
    fan-with-heat setting and the adapter/board revisions. Any change to these,
    or the installer action "adapter or wiring replaced", invalidates (voids)
    it and the check must be redone. A mismatch found at boot does the same.
  - **What a void blocks** (lead ruling on UX v5 §8.9 item 4: frost
    protection is not removed by a void). W1 is a direct conductor, not an
    adapter output, so the void is split by cause:
    - **Adapter-side void** (adapter revision, Y1/G terminal configuration,
      the installer action "adapter replaced", or a boot-time mismatch in
      those fields only): `control` stays `normal`; the YG line is blocked
      (firmware never asserts REQ_Y/REQ_G; Y1 and G `HELD (R_RECHECK)`, a new
      condition reason without time); **W1 heat, frost included, stays
      available** while W1's own read-back and the pre-close PCT pass. E22 is
      raised with kind `recheck` (channel scope: YG line, not untrustworthy).
    - **W1-side void** (profile, W1 terminal configuration, `power_source`,
      MODE link, board revision, the installer action "thermostat wiring
      replaced", or a boot-time mismatch in any of those): W1 waits too. The
      device enters `control = commissioning` (ARM clear), E22 kind
      `recheck_all` (untrustworthy scope). Frost heat is unavailable until
      the check passes.
    - **Fan-with-heat configured:** W1 heat would run without the configured
      blower while G is blocked, so an adapter-side void is treated as
      W1-side [proposal; Mercer Island's gas furnace runs its own blower and
      normally has fan-with-heat off].
    - In every case **A60 (room cold) is evaluated and stays raised** as
      normal; commissioning and voids never suppress it, so a cold room is
      still reported (on the device and through HA) while frost heat is
      unavailable.
    - The installer's "adapter or wiring replaced" action therefore asks
      which: "adapter only" or "thermostat wiring"; the default is the
      conservative "thermostat wiring" (UX owns the wording).
    - While the re-check itself runs, `control = commissioning` and ARM is
      clear except for the step output (as below), so frost heat waits for
      the attended check; A60 still applies.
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
- **Interlock** (G10): EN_W1 versus EN_YA with one dead time t_bbm = 60 ms
  ± 15 % (guaranteed ≥ 50 ms) in the primary interlock, plus the independent
  arbiter in a second package (M4) at the thermostat [pa §5.2]; the adapter's
  own W-sense drops Y-out ≤ 27 ms after W appears [pa §6.4]. Single-fault
  overlap **≤ 30 ms once, at any terminal, adapter included** [pa §5.6]; the
  arbiter's zero-overlap target is claimed only after bench T-F3.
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
[pa §6.6]. The bits arrive as a zero-cross-clocked frame with a cycle counter
(CYC) and ZC_OK, so firmware counts each AC cycle exactly once (§1.2).

**What the bits prove** [pa §6.6 limits]: `I_LINK` proves current through the
line and the line-powered decoder (an adapter that lost its own R–C still
draws it). `I_CONF` proves the adapter's output-sense opto sees voltage on that
output node (G-out for the negative half, Y-out for the positive half). Neither
proves that the blower or condenser runs.

**Y is fed through the G contact** [pa §6.4, F20]: the adapter's chain is
furnace R → K_G → (G-out, and K_Y1 → K_Y2 → Y-out). An open K_G removes Y-out as
well, so the compressor cannot run without G-out energised. This is a physical
interlock **pending bench AD15**; it does not change any firmware hold in v1
(below).

Per commanded polarity (Y: positive; G: negative), evaluated by the line
monitor (§1.2; 4 ms samples, per-cycle evaluation) [pa §6.6, §6.7 G11]:

| Window after the polarity is first driven | Expected | Otherwise |
|---|---|---|
| Fresh cycles 1–2 (≤ 33 ms), **only if the polarity rested ≥ `T_REST` = 200 ms** before the drive [pa §6.6] | I_CONF = 0 (R_SIG cannot be switched in yet: adapter 3-cycle filter + relay time) | **Early I_CONF** → the ISR clears REQ for that drive at once; firmware runs the idle L1/L2 self-test: **pass** → the output was energised without drive: `F_ADAPTER_STUCK_G` or `F_ADAPTER_STUCK_Y` (M19); **fail** → **M20** (A75). Rested < `T_REST`: check skipped, `fb1_restart` logged. |
| By the end of fresh cycle 2 | I_LINK = 1 | **M19 `F_ADAPTER_LINK`** |
| After the 50 ms pick, I_LINK ≤ I < I_CONF for ≥ 3 cycles; or I_CONF still 0 at 200 ms | — | **M19 `F_ADAPTER_NO_OUTPUT`** |
| Steady state | I_CONF = 1 every cycle | as above, mid-call |

| Line current on that polarity | `out[ch]` | `confirm_scope` | Response | UI/HA |
|---|---|---|---|---|
| ≥ I_CONF | `on_confirmed` | `adapter` | none | Same words as switched channels: "Calling for cooling" / "Calling for fan" (exact text is UX's, §8.4); the adapter confirms its output is energised, not that the blower or condenser runs |
| I_LINK ≤ I < I_CONF (timing above) | `faulted` | `adapter` | **M19 `F_ADAPTER_NO_OUTPUT`**: REQ_Y and REQ_G cleared ≤ 200 ms; YG line blocked | E24 (kind `no_output`) |
| < I_LINK | `faulted` | `adapter` | **M19 `F_ADAPTER_LINK`**: same | E24 (kind `link`) |
| early I_CONF− after a full rest, idle self-test passes | G: `faulted` (scope **none**, §5.3: no call is blocked) | `adapter` | **`F_ADAPTER_STUCK_G`** [pa §5.5 M19, §5.8 row 18]: welded K_G or an external source on G-out. Warning only: the fan runs and the thermostat **cannot stop it**. REQ_G released; later G and Y1 calls are still driven normally (the line itself is healthy). Cleared by ACK when a rested G drive shows no early I_CONF−. | **A76** (service warning; new code, U22) |
| early I_CONF+ after a full rest, idle self-test passes | `faulted` | `adapter` | **`F_ADAPTER_STUCK_Y`**: Y-out energised without drive (double weld or YG–R). YG line blocked (ACK); the thermostat cannot stop an external source | E24 (kind `stuck_y`) |
| Stale frames: CYC not advancing for > 33 ms with ZC_OK = 1, or ZC_OK = 0 with V_AC normal [pa §6.6] | as M20 | `line` | **M20** (A75 rules, below) | A75 |
| any, while M20 (L1/L2/dynamic) is latched (A75) | G: `on_line_only` | `line` | **Cooling is held** (`R_ADAPTER_CHECK`, lead ruling F20); fan-only and W1 heat continue. G confirmation rests on SEEN± only; M19 is not evaluated on the G polarity (the comparators are not trusted) | UX §8.4 `on_line_only` wording; A75 |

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
- **`on_line_only` at runtime (M20).** If the FB1 self-test fails at L1/L2 or
  a dynamic check (§5.2 M20), the YG line drops to `confirm_scope = line` and
  G runs `on_line_only` until an ACK re-test passes. **Cooling is held while
  A75 is active** (lead ruling on review F20, reversing the v5 proposal
  Q-S3; **re-confirmed for v1** with power4: revisit only after bench AD15
  passes). Power4 now feeds Y-out through K_G, so an open K_G should remove
  Y-out too; but that is a design claim until AD15, and under A75 FB1 cannot
  show G-out. Fan-only and W1 heat (frost included) continue. The hold lifts
  only when the re-test passes. The board constant `ADAPTER_G_INTERLOCK` stays
  **false** in Rev A; setting it true needs AD15 evidence **and** a new lead
  ruling. An **L3** failure instead blocks the YG line (INSTALLER), because
  YG–C short protection is not proven.
- **M20 detected mid-call** (a dynamic check fails while `fan` or `cool` is
  driven). The line-monitor ISR clears REQ_Y and REQ_G at once (§1.2): it
  cannot tell a stuck comparator from a real fault. The control task then
  records a protective stop of Y1 (min-run ignored, `Y_MIN_OFF` from the ISR
  timestamp), raises A75, and may re-drive `fan` only, after `T_REST`, if a
  fan call (fan-only, or `FAN_OVERRUN`) is still wanted. This reconciles "ISR
  clears" with "fan and heat continue": nothing is re-driven by the ISR, and
  cooling is not re-driven at all.
  **Fan state through the re-drive** (UX v5 §8.9 item 2, lead ruling): if a
  fan call is still wanted, `call[G]` stays `CALLING` throughout; `out[G]` is
  `settling` from the ISR clear until the re-driven `fan` is confirmed
  `on_line_only` (≤ `T_REST` + 200 ms ≈ 0.4 s, inside `T_SETTLE_MAX`), so
  the UI keeps its previous word and goes straight from `Calling for fan` to
  `Fan call sent to adapter` with no `Not calling` frame. If the fan call is
  no longer wanted, `call[G]` goes to `NOT_CALLING` as usual. Y1 goes
  `CALLING` → `HELD (R_ADAPTER_CHECK)` directly (the protective stop is
  recorded; min-off runs underneath as the secondary timer).
- **Rest rule and rapid restart** [pa §6.6; F20]. The decoder holds its
  outputs for its 3-cycle drop filter plus relay release (≤ 60 ms) after drive
  stops, and a fast off → on may never release them. So the cycle 1–2
  "I_CONF = 0" check applies to a polarity only if it was undriven for
  ≥ **`T_REST` = 200 ms** [pa design limit; replaces v7's `T_YG_QUIET`]. Within
  that window the check is skipped, `fb1_restart` is logged, and the 200 ms
  confirmation rule alone applies. Firmware never re-drives `cool` within
  `T_REST` of leaving it (Y min-off makes that impossible anyway); `fan` may be
  re-driven. Each AC cycle is one observation (frame counted once, by CYC);
  bench AD17 checks rests of 30, 100 and 250 ms.
- **Idle blind spot.** A G relay welded while the line is idle is invisible
  until the next command, when early I_CONF− finds it (`F_ADAPTER_STUCK_G`).
  A welded Y contact is contained by the series contacts and is latent until
  the commissioning or service check [pa §6.5].
- **FB0 fallback.** If FB1 fails bench AD9, firmware falls back to
  `confirm_scope = line` and `out = on_line_only` (not a fault, no A70). The UI
  follows UX §8.4 ("Cooling call sent to adapter" / "Fan call sent to
  adapter", half-filled icon; Q-A2 closed by lead ruling). This is a build-time option, not a runtime
  mode.

**Sequencing in adapter mode:**

- G first: `idle` → `fan`. When G is `on_confirmed` at adapter scope for ≥ 1 s,
  `fan` → `cool`. While A75 (M20 L1/L2/dynamic) is active, `cool` is never
  driven: Y1 is `HELD (R_ADAPTER_CHECK)` (§3.5).
- The daily FB1 self-test (§5.5) runs only with **no call on any channel**
  (W1 included, because the L3 step sets `TRIP_TEST` and clears ARM by design) and
  no call pending; a call that becomes due waits ≤ 0.2 s for the test and the
  re-arm (not shown as a hold).
- **A75 re-test admission** (lead ruling on UX v5 §8.9 item 1). The FB1 test
  that can lift A75 runs at the daily slot, at boot, and when the user or
  installer presses Reset on A75. For this test:
  - a cooling demand `HELD` only by `R_ADAPTER_CHECK` does **not** count as
    a call or as pending (the line cannot drive `cool` while A75 lasts);
  - a **fan-only** call (G `CALLING` for fan mode, not `FAN_OVERRUN`) does
    not block a **Reset-requested** re-test: firmware pauses it. `call[G]`
    stays `CALLING`, `out[G] = settling` (the UI shows `Retesting the
    adapter…`, UX §8.9 item 1), G is released, the line is held idle for
    `T_REST`, the test and the §5.3 re-arm run, and `fan` is re-driven.
    The pause is bounded by `T_RETEST_PAUSE` = **1.5 s** [proposal: 200 ms
    quiet + ≤ 0.2 s test and re-arm + PCT + ≤ 200 ms confirmation, with
    margin; to be confirmed on the bench, AD14]. This `settling` is a
    commanded pause, so it is bounded by `T_RETEST_PAUSE` and is not checked
    against `T_SETTLE_MAX` (§2.3). If the bound is exceeded, the
    fan is re-driven anyway and the re-test is reported failed-to-run
    (A75 stays). The daily slot never pauses a fan call; it waits;
  - anything else still blocks the re-test and Reset waits (UX: `Retest
    pending · waits for no call`): W1 `CALLING` or `ENDING` (the L3 step
    clears ARM, which would cut the heat), `FAN_OVERRUN` (bounded, it
    ends first), a commissioning step, or ride-through;
  - a W1 or G demand that becomes due during the test waits ≤
    `T_RETEST_PAUSE` (not shown as a hold).
- **Re-test status `adapter_retest`** (UX v6 §8.9 new item 1; lead item b).
  Published on the device state map (§2.1) and in the HA API `snapshot` and
  `state` messages (§7.2) as a field of the
  device state, not as an alert attribute, so it exists before, during and
  after A75:

  | `state` | Meaning | `cause` | `at` |
  |---|---|---|---|
  | `idle` | no re-test requested or due; A75 not active | — | — |
  | `pending` | a Reset or daily/boot re-test is wanted but blocked | one of `w1` (W1 `CALLING`/`ENDING`), `fan_overrun`, `commissioning`, `ride_through`, `brownout`, `rearm` (a re-arm or another self-test running) | request time |
  | `running` | the test (and, for a fan-only Reset, the pause) is in progress | — | start time |
  | `passed` | the last re-test passed; A75 cleared | — | result time |
  | `failed` | the last re-test ran and a level failed; A75 stays | `l1`, `l2` or `dynamic` (which check failed) | result time |
  | `couldnt_run` | the pause exceeded `T_RETEST_PAUSE`, or the test was abandoned (C loss, a real trip during it); fan re-driven; A75 stays | `pause_overrun`, `power`, `trip` | result time |

  - Only one `cause` is published for `pending`: the first blocking item in
    the order listed. `at` uses `(boot_no, op_time)` until `time = synced`
    (§2.9).
  - `passed`, `failed` and `couldnt_run` stay until the next request or
    for 24 h of op_time, then return to `idle` (or `pending` if one is due).
  - A daily or boot re-test while A75 is **not** active is not published
    (state stays `idle`); a failure there raises A75 as usual.
  - The field is not persisted: after a reboot it starts `idle`, and the boot
    re-test (§5.5) sets `running`, then `passed` or `failed`.
  - HA: a `sensor.<name>_adapter_retest` (enum) with `cause` and `at` as
    attributes, in `c_adapter` only (§7.4). Its value is what the device
    published; HA infers nothing from `out[G]`.
- End of a cooling call: `cool` → `fan` for `FAN_OVERRUN`, then `idle`.
- AC_FAIL during `cool`: hardware drops QA, so the line becomes `fan`: the G
  code stays driven and FB1 can confirm G-out at adapter scope; the blower
  itself is not observed (§2.4).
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
  time"). It is published like any alert; HA receives
  `outage: unknown, outage_max_s: null`.
- On the **first sync of a boot**, firmware computes
  `outage_max = sync_wall − anchor_wall − (op_time_now − anchor_op_time)`,
  i.e. all dark time since the anchor. The open A21 is updated in place
  (same alert id, `outage_max_s` set, re-published; UX: "Off for up to N
  min"). It is an upper bound, because it includes every outage since the
  anchor.
- If several boots pass without a sync, each boot's A21 stays `unknown`. The
  first sync computes one combined bound; the latest A21 carries it and the
  earlier ones are marked `outage: combined`.
- **`combined_into`** (UX v6 §2.9 open item; lead item c). Each earlier A21
  gets `combined_into: <alert id of the latest A21>`; the latest carries the
  bound and `combined_count: N` (the number of A21s it covers, itself
  included). The earlier ones keep their own ids, raise times
  (`(boot_no, op_time)`, back-filled to wall time) and report levels, so a
  history shows every outage.
  - **Group acknowledge:** acknowledging the latest A21 (on the device or from
    HA) also acknowledges every open A21 whose `combined_into` points to it,
    in one operation, and each is re-published as acknowledged.
    Acknowledging an earlier, combined A21 by itself acknowledges only that
    one. A21 is informational and clears nothing in control, so group
    acknowledge has no control effect.
  - A combined A21 is never un-combined; a later sync does not move it.
- **`outage_s` is retired** (UX v6 §2.9 open item): it would never be
  non-null as something different from `outage_max_s`. With no RTC and no
  timekeeping across the dark interval, the only computation available is
  the one above, so an "exact" value would be the same number. It is an
  exact length only in the best case (one outage, the anchor written by the
  shutdown persist, no unsynced boot in between), and firmware cannot prove
  that the case applies (the anchor may be up to 10 min old if the shutdown
  persist failed). The payload therefore carries `outage` ∈ {`unknown`,
  `bounded`, `combined`} and `outage_max_s` (non-null only for `bounded`).
  UX never shows an exact length; "Off for up to N min" is the only figure.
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

### 3.2 Direct equipment profile (Mercer Island; `c_direct` assumed)

Mercer Island is assumed to have a spare conductor in the thermostat cable
that gives C direct (Stefan, 2026-12-10; to be confirmed on site). If it does
not, the adapter (§2.8) is used; the adapter stays a supported path for this
profile and nothing about it is removed. The adapter supports this equipment class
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

1. Hardware: reset, V_SYS supervisor, watchdog, ARM, the AC_FAIL detector
   with GAP, the PF comparator with `Y_PF`, the hold timer, the primary
   interlock (one 60 ms dead time) and the independent W1/Y1 arbiter,
   PCT/PERMIT, mismatch trips and BLOCK latches (M1–M12, M16), and the
   adapter's fail-safe decode, Y feed through K_G, series Y contacts and W/Y
   interlock [pa §5.8].
2. `power` ∈ {`ride_through` (Y1 only), `brownout`, `shutdown`} → §2.4.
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
| Own min-off elapsed (`W_MIN_OFF` / `Y_MIN_OFF` / `D_MIN_OFF`), including a min-off restarted by an `ac_gap` (from the time GAP was set, F17/R11); for Y1 the GAP and `Y_PF` latches are clear (§2.4) | ✓ | ✓ | — | timer | `R_MIN_OFF` |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer | `R_CHANGEOVER` |
| Other of W1/Y1 is `off_confirmed` | ✓ | ✓ | — | condition | `R_OTHER_ON` |
| `Y_CYCLES` not exceeded (op_time window, §2.9) | — | ✓ (direct) | — | timer | `R_CYCLES` |
| Valid T_ctrl: source `fresh` or `stale` (frost: any frost-eligible valid source) | ✓ | ✓ | — (fan-only needs none) | condition | `R_NO_TEMP` |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition | `R_DP_RISK` / `R_DP_INPUT` |
| **Direct + G configured: G `on_confirmed` for ≥ 1 s** (`c_direct`: switch read-back; `c_adapter`: FB1 at adapter scope, §2.8) | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |
| `c_adapter`: A75 not active (no M20 L1/L2/dynamic latched). No exception in v1: `ADAPTER_G_INTERLOCK` is false until AD15 and a lead ruling (§2.8) | — | ✓ | — | condition | `R_ADAPTER_CHECK` |
| `c_adapter`: check record valid (no adapter-side void, §2.7) | — | ✓ | ✓ | condition | `R_RECHECK` |

The v1 row "energy admission for cooling" is removed.

**G then Y1 sequence (direct, G configured; `c_direct`):**

1. With all Y1 prerequisites met except G, command G on. Y1 is `WAITING`
   with `R_FAN_FIRST` (transient, ≤ 2 s).
2. When G reads `on_confirmed` for ≥ 1 s, command Y1 on in the next fast
   tick.
3. If G is not conducting, the hardware blocks G (M7, BLOCK_G, no ARM clear)
   within ≤ 28 ms [pa §5.8]. This produces `F_NO_RESPONSE_G` (E14, kind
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
  caused by power loss (M3 shutdown, or an M2 V_SYS reset with AC_FAIL or PF
  seen before it) do not count towards the loop.

---

## 4. Dew-point backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point [req].
The backstop is for other radiant sites, and at Sun Peaks it is a second line
of protection. **This spec does not promise that it will not trip at Sun
Peaks** (delta finding 7). With only a fixed commissioned surface bound, it can
trip on humid days that the valve handles. It also trips whenever its inputs
are too old. Nor is the backstop a site assurance: the thermostat cannot
guarantee that no surface condenses (its humidity is not surface-specific,
§4), and the upstream mixing valve remains the site's protection (F24).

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

Source: power-architecture **v4.2** §5.5 (matrix and blocking scope), §5.7
(status register, latch access, attribution) and §6.5–6.8 (adapter, FB1
self-test). Row IDs M1–M20 are the matrix's and are stable. Deadlines, latches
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
| M1 | MCU hang, wrong task feeding, PWM or extra edges on WDI: no falling WDI edge in 920–1360 ms, or an edge < 680 ms after the previous one [pa §5.3] | TPS3430 WDO → ARM cleared, ≤ 1.84 s after the last valid kick | Next boot: reset reason | Boot rules; count towards the reboot loop (§3.8) | all | AUTO after reboot and self-test | A50 if looping |
| M2 | V_SYS brown-out / POR / empty cell: V_SYS < 3.10 V ± 1.5 % | Rail supervisor turns every gate driver off, ≤ 50 µs | Next boot: reset reason and power history | Boot rules (`power = dark` while it lasts, §2.4) | all | AUTO | A21 if AC_FAIL or PF preceded it |
| **M3** | **Input power failing** (C or R loss, gap, deep sag; redefined in pa v4.3) | **AC_FAIL** (\|v\| < 6.4 V for > 3.3 ms, or no peak > 16.5–17.5 VAC for > 13.75 ms) → EN_YA off ≤ 0.1 ms, GAP set, IRQ; hold timer clears ARM **1.30–1.60 s** after AC_FAIL; **≤ 1.674 s** loss → de-energised terminals, adapter included. Backup: PF (V_bus < 15 V) → `Y_PF` | AC_FAIL/PF IRQ; V_AC and V_bus ADC | §2.4: Y1 stopped in hardware; **T_C_LOST = 1.0 s** from AC_FAIL → `brownout` (PF released) or `shutdown` (PF asserted): Y → W1 → G; shutdown also persists, sends A21 best effort ≤ 5 s, powers off. A gap < 1.0 s: `ac_gap` (F17), Y1 min-off restarted from the time GAP was set | all (while AC_FAIL) | **AUTO** when AC_FAIL has been clear ≥ 1 s and V_AC ≥ 19.2 VAC, then the boot rules. GAP and `Y_PF` cleared by FW (CLR_YPF) only after the Y1 min-off. | A21 (shutdown); A73 kind `brownout`; A72 (> 3 short dips in 24 h) |
| M3 (`F_PF_HW`) | Detector cross-checks disagree for ≥ 1 s [pa §3.7]: **AC_FAIL** asserted while V_AC ≥ **19.0 VAC**, or AC_FAIL clear while V_AC < **15.0 VAC**; **PF** asserted while the **100 ms minimum** of V_bus (≥ 2 kS/s) is > **21.0 V**, or PF released while it is < **14.0 V**; or boot proof test P7 (forced AC_FAIL via TEST: EN_YA low, GAP set, IRQ seen, ARM low at **1.30–1.60 s**) fails on timing | — | Every full tick; boot | ARM refused | all | **ACK** (re-runs P7 and the cross-check; re-arms only if both pass); **INSTALLER** after 3 occurrences in 7 days of op_time (lead ruling R3) | E25 |
| M4 | Primary interlock fails (EN_W1p ∧ EN_YAp high > 1 µs) | **Independent arbiter** in a second package holds both final enables low; detector clears ARM ≤ 20 µs. Zero overlap is a target until bench T-F3; ≤ 30 ms is claimed until then [pa §5.2, §5.6] | Fault register (`TRIP_M4`) | `F_INTERLOCK`; `safe_mode` | all | INSTALLER | E11 |
| M5 | Shorted channel FET, TVS or drive, before a call | PCT denies PERMIT: zero call, zero overlap | PCT: CS_x not seen and TS_x not seen | `F_STUCK_ON`; **not attributable** to a channel | **all, frost included** | ACK + PCT pass; a 2nd within 24 h (op_time) → INSTALLER | **E26** |
| M5b | Shorted master, master TVS or master drive | PCT: no channel enabled | MS not seen, CS seen | `F_MASTER_SHORT`; ARM refused | **all, frost included** (lead ruling Q-M2b) | INSTALLER | E10 |
| M6 | Uncommanded conduction during another call, per polarity (SEEN false for a polarity whose EN is low, t_seen 18–22 ms, after the master has been closed > t_gate 22.5–27.5 ms) | Mismatch trip, ARM cleared, **≤ 28 ms** fault → terminal [pa §5.8] | Attribution bits M6_x± [pa §5.7, R5], frozen by the trip; then a post-trip PCT | Post-trip PCT short signature → **M5 (all)**, whatever the attribution. PCT healthy: **one channel** set → `F_STUCK_ON_x` (intermittent short) with the scope at right; **two or more** channels set, **or GAP set** → `F_AC_INTERRUPT` (and the `ac_gap` min-off rule, §2.4). Attribution never unblocks anything by itself. | `F_STUCK_ON_x` on W1 or Y1+ (QA / Y code): **all**. On G (direct) or Y1− only (QB / G code): **G / YG line only**, and only for an intermittent short with a healthy post-trip PCT [pa §5.8 row 6] | `F_STUCK_ON_x`: ACK (2nd in 24 h → INSTALLER). `F_AC_INTERRUPT`: AUTO ≤ 3 per 24 h, then ACK | E12–E14 / E24 (kind `short`/`short_g`) / A72 |
| M7 | Commanded polarity not conducting (open FET, open drive; wrong code in adapter mode) | BLOCK_x, **no ARM clear**, **≤ 28 ms** | Attribution bits M7_x± (adapter: Y1+ = Y code, Y1− = G code); clamp self-test separates a stuck detector | `F_NO_RESPONSE_x` with the polarity recorded; stuck detector → `F_READBACK_HW` | **that channel only** (adapter: YG line) | ACK | E12–E14 / E24 (kind `no_response`) / E16 |
| M8 | Overcurrent: terminal short, YG or a call wire shorted to C, transformer fault | Bus shunt > 5 A peak, or YG shunt > 100 mA peak, ≤ 10 µs | TRIP_M8_BUS / TRIP_M8_YG | `F_OVERCURRENT`; `safe_mode`. The FB1 L3 self-test step latches the separate **`TRIP_TEST`**, never TRIP_M8_YG [pa §5.5, §5.7], so any TRIP_M8_YG is a real fault | all | INSTALLER | E17 |
| M9 | Switch-block overtemperature | NTC comparator > 100 °C, ≤ 1 s | Fault register | `F_OVERTEMP` | all | ACK below 70 °C | E18 |
| M10 | Dead-time timer short: REQ_W1↓ → DEADTIME_OK(W1) measured **< 50 ms** (the single t_bbm line) | — (FW self-test in TEST mode; sets **no latch**, does not clear ARM) | Boot and daily self-test, with no call | ARM refused; `safe_mode` | all | INSTALLER | E19 |
| M11 | Watchdog stuck "OK" | — | Boot self-test (deliberately late kick) | ARM refused; `safe_mode` | all | INSTALLER | E15 |
| M12 | PRESENT or **MODE** readback ≠ configuration | — | Every fast tick | `safe_mode` | all | INSTALLER | E23 |
| M13 | *(retired: harvest overcurrent)* | — | — | — | — | — | — |
| M14 | TVS open | none in service | — | latent; bench T-F10 | — | — | — |
| **M15** | Adapter relay stuck or welded, decoder stuck, adapter outputs swapped | none at the thermostat | **Plausibility rules below** (adapter mode only) | `F_EQUIP_PLAUSIBILITY` warning; no output change | none | ACK | **A74** |
| **M16** | Open load or open line (terminal not connected, YG open, adapter missing, input > ~1 MΩ) | PCT: master never closes for x | TS_x seen, CS_x seen | `F_OPEN_x`; BLOCK_x | **that channel only** (adapter: YG line); W1 and frost remain if W1 is healthy | ACK + PCT pass | E12–E14 (kind `open`) / E24 (kind `open`) |
| **M17** | Hold-up warning: charging (V_SUP < 2.39 V measured) for **> 25 min** (worst-case 15 F to ready 19.1 min); cell ≥ 57 °C measured or NTC fault; calibrated C_est < **8.3 F**. **Never for normal charging.** | — | V_SUP, cell NTC, C_est (§2.4) | `F_HOLDUP_DEGRADED`; CHG_INH asserted while hot | none (calls not blocked) | AUTO when cleared | **A23** |
| **M18** | Hold-up cell overvoltage | OV comparator (2.65 V) opens Q_CELL, ≤ 1 ms; LATCH_M18 | Status register | `F_HOLDUP_OV`; hold-up disabled | none | INSTALLER (service) | **A24** |
| **M19** | Adapter feedback mismatch (FB1) | — (firmware row) | YG line monitor, **fresh frames only** (CYC + 1; §1.2, §2.8) | I < I_LINK by fresh cycle 2 → `F_ADAPTER_LINK`; I_LINK ≤ I < I_CONF ≥ 3 fresh cycles after the pick, or no I_CONF by 200 ms → `F_ADAPTER_NO_OUTPUT`; REQ_Y/REQ_G cleared **≤ 200 ms**. **Early I_CONF** after a rest ≥ `T_REST` → REQ cleared, idle self-test: pass → `F_ADAPTER_STUCK_Y` / `F_ADAPTER_STUCK_G`; fail → M20. Stale frames → M20. Not evaluated while M20 L1/L2 is latched. | YG line (Y1 and G); **`STUCK_G`: none** (warning; the fan runs and cannot be stopped) | ACK | E24 (kind `link` / `no_output` / `stuck_y`); **A76** (`STUCK_G`) |
| **M20** | FB1 comparator self-test failure [pa §6.6, R2] | — (firmware row) | Boot (before the first ARM) and daily, line idle and no call: injection L1 = 6 mA (expect I_LINK = 1, I_CONF = 0, no OC), L2 = 20 mA (I_LINK = I_CONF = 1, no OC), L3 = 150 mA (all three, **`TRIP_TEST`**, ARM cleared; cleared with CLR_TEST), per polarity. Every command: idle → all four bits 0 (fast tick); fresh cycles 1–2 after a rest ≥ `T_REST` → I_CONF = 0, else the M19 early-I_CONF rule (§2.8). **Stale frames** (CYC stuck > 33 ms with ZC_OK = 1, or ZC_OK = 0 with V_AC normal). L3 failure = `TRIP_TEST` does not latch. | **L1/L2/dynamic:** `F_FB1_SELFTEST`; YG line `confirm_scope = line`; G `on_line_only`; **cooling held (`R_ADAPTER_CHECK`)**, fan-only and heat continue (lead ruling F20). **L3:** YG line blocked (YG–C short protection not proven). Boot failure is found before ARM. | L1/L2/dynamic: **Y1 only** (G and W1 remain). **L3: YG line** (Y1 and G); W1 and frost remain | L1/L2/dynamic: **ACK** (re-test passes). **L3: INSTALLER** | L1/L2/dynamic: **A75**. L3: **E24** (kind `selftest`) |

Firmware-only rows (not matrix rows):

| Fault | Detection | Response | Scope | Re-arm | Alert |
|---|---|---|---|---|---|
| `F_READBACK_HW` | `T_SETTLE_MAX` exceeded, clamp self-test, "nothing seen with R–C absent" while powered from C (§2.3, §3.5); status-chain integrity bits wrong; boot latch test fails (a latch does not set, hold, read or clear); P7 finds `Y_PF` cleared without a CLR_YPF strobe [pa §5.7] | Latched | all | INSTALLER | E16 |
| Commissioning failure | PCT "nothing seen" with R–C present; adapter observation check missing or failed; W1-side void (§2.7) | ARM refused | all | INSTALLER | E22 |
| Adapter-side void of the check record (§2.7) | Record hash mismatch in adapter-only fields, or "adapter replaced" | REQ_Y/REQ_G never asserted; Y1 and G `HELD (R_RECHECK)` | YG line; W1 and frost remain while W1 read-back and PCT pass | INSTALLER (re-check passes) | E22 (kind `recheck`) |
| `F_G_OPEN` | G faults or stops being confirmed during cooling | Protective stop of Y1 (min-run ignored) | Y1 (G per its own row) | AUTO when G is confirmed again; > 2 in 24 h → ACK | E14 / E24 |
| `ac = low` | V_AC < 18.7 VAC measured; release > 19.2 VAC (§2.3) | New calls refused; running calls continue | none | AUTO | A73 |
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
**≤ 30 ms once at any terminal, adapter included**, then latched (pa §5.6;
requirements, Stefan 2026-12-10). The v7 figures (25 ms direct, 85 ms at the
furnace) are withdrawn. One dead time t_bbm = 60 ms ± 15 % (guaranteed
≥ 50 ms) applies everywhere; the adapter's W-sense drops Y-out ≤ 27 ms after W
appears. Zero overlap under the arbiter (M4) is a target only until bench
T-F3 demonstrates it. Firmware takes no credit for containing overlap.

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
| M1, M2, M3, M4, M8, M9, M10, M11, M12, `F_READBACK_HW`, commissioning failure (incl. W1-side void) | all channels | **blocked** | all `FAULTED` (or dark) |
| Adapter-side void (§2.7) | YG line (Y1 and G) | available | Y1 and G `HELD (R_RECHECK)` (not `FAULTED`) |
| M5; M6 attributed to W1 or the Y code (direct Y1, or QA in adapter mode) | all channels | **blocked** | all `FAULTED` |
| **M5b** | all channels (lead ruling: no degraded frost exception) | **blocked** | all `FAULTED` |
| M6 attributed to G (direct) or the G code only (QB), **intermittent** (post-trip PCT healthy) [pa §5.8 row 6] | G; in adapter mode the YG line | available | G (adapter: Y1 and G) `FAULTED`. W1 re-arms only through a passing pre-close PCT. A **persistent** G/QB short shows the M5 signature at that PCT and **blocks all** (row M5) [pa §5.5, §5.8]; firmware claims nothing about whether the blower runs. |
| `F_ADAPTER_STUCK_Y` (M19) | YG line (Y1 and G) | available | Y1 and G `FAULTED` |
| `F_ADAPTER_STUCK_G` (M19) | none (warning: the fan runs and the thermostat cannot stop it) | available | unchanged; `out[G] = faulted` shown (§2.8) |
| M7, M16, M19 | that channel only; in adapter mode the YG line (Y1 and G) | available unless the channel is W1 | that channel `FAULTED`; others normal |
| **M20 L3** | YG line (Y1 and G) | available | Y1 and G `FAULTED` |
| **M20 L1/L2/dynamic** (A75) | Y1 (cooling) only; G runs line-confirmed | available | Y1 `HELD (R_ADAPTER_CHECK)` (not `FAULTED`: the output is not proven bad); G `on_line_only` |
| M15, M17, M18 | none | available | unchanged |

**Latch access and clearing** [pa §5.7, R4]:

- All latches are hardware, set-dominant, and read through the status chain
  (§1.2). Firmware never writes them directly.
- **CLR_BLK** clears BLOCK_x, TRIP_M4, TRIP_M8_BUS, TRIP_M8_YG, TRIP_M9,
  TRIP_PFHOLD, the 12 attribution bits and LATCH_M18. It is effective only
  while ARM = 0. Firmware strobes it only when the re-arm class above allows,
  then re-reads the chain; a latch still set (its cause is still present) means
  no re-arm.
- **CLR_YPF** clears `Y_PF` **and GAP**, effective only while AC_FAIL = 0 and
  PF = 0 (§2.4). Firmware strobes it only after the Y1 min-off that the gap
  started has elapsed.
- **CLR_TEST** clears **`TRIP_TEST`** only, effective only while ARM = 0 and
  FB_TEST = 00 [pa §5.7]. `TRIP_TEST` is set only by the FB1 L3 self-test, so
  clearing it can never clear a real M8.
- **Attribution** bits (M6_x±, M7_x±) are snapshot into the fault log before
  any CLR_BLK. They select the scope (§5.2 M6/M7) and never unblock anything by
  themselves.
- **Self-test re-arm** (Q-S2, accepted with conditions by lead ruling F18).
  The daily FB1 self-test clears ARM by design (L3 latches `TRIP_TEST`); the
  daily M10 test sets no latch and does not clear ARM [pa §5.5]. Firmware may
  clear the expected `TRIP_TEST` with **CLR_TEST** (never CLR_BLK) and re-arm
  without BOOT_HOLD only if **all** hold:
  1. **Idle-only:** the test started with every channel `NOT_CALLING`, no
     pending demand (§2.5 definition) and no commissioning step. Two
     exceptions, both for the A75 re-test only (§2.8): a cooling demand held
     only by `R_ADAPTER_CHECK` is not pending, and a fan-only call paused by
     a Reset-requested re-test counts as idle (G released and line quiet for
     `T_REST` before the test; verified by condition 4).
  2. **Min-off origins preserved:** each channel's min-off keeps running from
     its own persisted origin; the test does not restart or shorten any timer.
  3. **No coincident real fault:** firmware snapshots the whole status chain
     (latches and attribution bits) before the test. After the test, the only
     new latch may be the one the test is expected to set (L3: `TRIP_TEST`
     only; M10: none). Any other latch (TRIP_M8_YG included), any attribution
     bit, any latch that was already set before the test, any new `F_*` from
     the fast tick during the test, or AC_FAIL, GAP or PF during the test
     means a **real fault**: no clear for it, the normal row and re-arm class
     apply, and the re-arm (if any) takes the conservative BOOT_HOLD path.
  4. **Verified no output energised:** read-back shows every switch open and
     all REQ pins low before CLR_BLK.
  5. **PCT pass** before ARM.
  The expected-latch set per test step (L1/L2: none; L3: `TRIP_TEST`; M10:
  none) is a board-revision constant taken from pa §5.5/§5.7.

### 5.4 Alerts (persisted, shared with UI/HA)

`alert{code, kind?, severity, started_at, cleared_at?, acked, report ∈
{not_sent, sent, ha_acknowledged}, reported_at?}` is stored in NVS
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
| **A21** | Power lost (M3). Raised at shutdown and sent if an HA session is open; otherwise reported at the next boot. Outage `unknown` until the first sync of a boot, then "up to N min" (§2.9) | degraded |
| **A23** | Hold-up warning (M17): charging > 25 min, cell hot or NTC fault (not charging), or measured capacitance low. Calls continue; a power cut may not be reported until power returns. | service |
| **A24** | Hold-up disabled: cell overvoltage (M18). Calls continue. Service needed. | service |
| A30 | Update rolled back | info |
| **A31** | Clock not set: schedule paused, holding the last setpoint (§2.9) | info |
| A40 / A41 | Dew-point backstop holding cooling / input too old or missing | degraded |
| A50 | Repeated restarts | degraded → safe mode |
| A60 | Room cold (frost floor active or T below limit) | degraded |
| A61 | Heat demand not effective (§5.7) | degraded |
| **A70 / A71** | Can't confirm calls / no 24 V detected: **both bench only** (`dc_injected`) | degraded |
| **A72** | 24 V interrupted: during a call (`F_AC_INTERRUPT`), or **more than 3 short 24 V dips (GAP) in 24 h of op_time** (Q-C2, lead ruling) | degraded |
| **A73** | 24 V low, with **kind** `low` (V_AC < 18.7 VAC measured: new calls refused; clears above 19.2 VAC) or **`brownout`** (AC_FAIL ≥ 1.0 s with the device still powered: every call stopped, frost included, until AC_FAIL has been clear ≥ 1 s and V_AC ≥ 19.2 VAC; §2.4) | degraded |
| **A74** | Equipment behaviour implausible (M15): run the adapter check | service |
| **A75** | Adapter confirmation self-test failed (M20 L1/L2/dynamic, or stale FB1 frames): **cooling held**; fan and heat continue, fan shown as sent-to-adapter only (`on_line_only`). Re-test progress in `adapter_retest` (§2.8) | service |
| **A76** | Adapter fan output on without a command (`F_ADAPTER_STUCK_G`, M19): the fan may run continuously and the thermostat **cannot stop it**; heat and cooling continue. Service the adapter. ACK | service |
| E10 | Master cut-off fault (M5b). **All outputs off, frost included.** | untrustworthy |
| E11 | Interlock fault (M4) | untrustworthy |
| **E12 / E13 / E14** | W1 / Y1 / G output fault, with **kind** ∈ {`short` (M6), `no_response` (M7), `open` (M16)}; E14 also `F_G_OPEN`. In `c_adapter`, Y1 and G use E24 instead. | channel (`short` on W1/Y1: untrustworthy scope) |
| E15 | Watchdog self-test failed (M11) | untrustworthy |
| E16 | Read-back hardware fault (`F_READBACK_HW`) | untrustworthy |
| E17 / E18 / E19 | Overcurrent (M8) / overtemperature (M9) / dead-time fault (M10) | untrustworthy |
| E20 | Installer configuration invalid | untrustworthy |
| E21 | Safe mode | untrustworthy |
| **E22** | Commissioning failure (no load seen, R/C swapped, adapter observation check missing), with **kind** `recheck` (adapter-side void: YG line blocked, W1 and frost available) or `recheck_all` (W1-side void: all blocked) (§2.7) | untrustworthy; `recheck`: channel (YG line) |
| **E23** | Output or **MODE link** configuration mismatch (M12); absorbs the v2 "C setting mismatch" | untrustworthy |
| **E24** | Adapter line fault, with **kind** ∈ {`open` (M16), `no_response` (M7), `short` (M6 on QA: all blocked), `short_g` (M6 on QB, intermittent), `link`, `no_output`, **`stuck_y`** (M19), `selftest` (M20 L3)} | channel (YG line); `short`: untrustworthy scope |
| **E25** | Power-fail detector fault (`F_PF_HW`, M3: AC_FAIL or PF disagrees with its ADC, or P7 timing); ACK, INSTALLER after 3 in 7 days | untrustworthy |
| **E26** | Output short, channel not identified (M5): all outputs off, frost included | untrustworthy |

### 5.5 Persistence, OTA self-test

- NVS records (installer A/B, user A/B, alerts, counters, power history,
  op_time) carry a schema version, a sequence number and CRC32.
  - Both user copies bad → defaults plus an info alert; control continues.
  - Both installer copies bad → E20, `safe_mode`.
- Writes are debounced (30 s) and go through flash slots (§1.2). The shutdown
  sequence (§2.4) writes immediately.
- Boot self-test, in order, with no call [pa §7.1 boot order]:
  1. set `RUN_HOLD` (§2.4; before anything that can take time);
  2. settings valid; calibration record read (below);
  3. status-chain integrity bits (fixed 1/0) correct, else `F_READBACK_HW`;
  4. MODE link and PRESENT mask readback (M12);
  5. **latch test** (bench I9): BLK_TEST sets every latch; firmware reads all
     set, strobes CLR_BLK, CLR_YPF and CLR_TEST, and reads all clear (each
     strobe clears only its own set, and only under its gate). Any mismatch →
     `F_READBACK_HW`;
  6. watchdog late-kick test (M11);
  7. dead-time test in TEST mode (M10);
  8. **AC_FAIL and hold-timer proof test P7** [pa §3.5]: force AC_FAIL
     through TEST; EN_YA must go low, GAP must set, the IRQ must be seen, and
     ARM must fall at **1.30–1.60 s**. GAP (and `Y_PF` where exercised) must
     still read set after the force is released, until firmware strobes
     CLR_YPF (then clear). Timing fail → `F_PF_HW`; latch behaviour fail →
     `F_READBACK_HW` [pa §5.7];
  9. read-back clamp test, including TS_x;
  10. in `c_adapter`: **FB1 self-test L1–L3** per polarity (M20), with frame
      freshness (CYC advancing, ZC_OK). L3 must latch `TRIP_TEST` (not
      TRIP_M8_YG), cleared with CLR_TEST;
  11. PCT, including the master check (M5/M5b) and open-load check (M16);
  12. first ARM (boot lockout timers apply, §3.8);
  13. one built-in sensor read.
- **While charging after boot:** if V_SUP started below 0.9 V, the C_est
  measurement runs from 0.9 to 2.3 V (§2.4). It does not delay ARM or calls.
- **Daily tests** (with no call on any channel and none pending, §2.8): M10
  dead-time and, in `c_adapter`, FB1 L1–L3. Re-arm per §5.3.
- **Calibration record** (NVS, A/B with CRC, written at bench P8(a) and P11,
  never by the control loop): `I_CHG_cal`, two-point V_SUP, one-point V_AC,
  board serial and date. Missing or corrupt → `uncalibrated`: C_est is
  information only (no `degraded`), and V_AC uses the same 18.7 / 19.2 VAC
  thresholds (they were set for the uncalibrated ±0.7 VAC; calibration only
  narrows the true band). Logged as info; not a fault.
- An OTA image is marked valid only after this passes and the control loop has
  then run 10 min with no untrustworthy-class fault. Otherwise it is rolled
  back and A30 is raised.

### 5.6 Gaps: G8–G15 closed; what remains

v1 gaps G1–G7 were closed by study v3 and remain closed in power-architecture
v4.2. The G5 remainder (passive PCT without TEST) is closed by derivation in
§2.3, to be confirmed in the Gate 2 schematic review.

| Gap | Status | Answer [pa §6.7] | Used in |
|---|---|---|---|
| G8 no Y-without-G | **Closed** | Unrepresentable at both ends (EN_YA needs EN_YB; series contacts need both polarities) | §2.8 |
| G9 fail-safe decode | **Closed** | Idle within T_A_FAILSAFE ≤ 60 ms (60 Hz) on open, short, unknown code, reset, ARM clear, loss of drive | §2.8, §3.8 |
| G10 W1 ↔ `cool` interlock | **Closed** | Thermostat primary interlock (one 60 ms dead time) + independent arbiter + adapter W-sense (≤ 27 ms); overlap **≤ 30 ms once at any terminal** (zero claimed only after T-F3) [pa §5.6, §5.8] | §2.8, §5.2 |
| G11 line read-back | **Closed** | SEEN± per half (M6/M7 trips), TS_Y1 at PCT (M16), FB1 current (M19) | §2.3, §2.8 |
| G12 adapter reports state | **Closed** | FB1 adopted (lead ruling) | §2.8 |
| G13 adapter-side containment | **Closed**, with stated residuals | Series Y contacts, own interlock, fused contact common. Residual: latent single weld, idle G weld, swapped outputs (commissioning check + M15) | §2.7, §5.2 |
| G14 C loss and hold-up | **Closed** | AC_FAIL detector (PF 15 V as backup); T_C_LOST 1.0 s from AC_FAIL; hold timer 1.30–1.60 s; ≤ 1.674 s to de-energised terminals, adapter included; 15 F hold-up; ordered shutdown with one best-effort 5 s publish; adapter link loss via M19 | §2.4 |
| G15 matrix rows | **Closed** | M3 redefined, M5 narrowed, M13 retired, M15–M20 added (M20 in v4.2), scope table | §5.2, §5.3 |

**R items** (v4.2 answers in [pa §6.8]):

| ID | Item | Status | Used in |
|---|---|---|---|
| R1 | Restart after true shutdown | **Closed** [pa §3.6]: EN = VIN_OK ∨ RUN_HOLD, MODE tied high; step 5 releases RUN_HOLD; hardware restarts on input return; software reset 1.0 s after step 5 if still powered | §2.4, §5.5 |
| R2 | FB1 comparator self-test | **Closed** [pa §6.6]: L1/L2/L3 injection via FB_TEST/FB_POL, hardware-gated to EN_YA = EN_YB = 0; boot + daily; dynamic checks per command → M20 | §2.8, §5.2, §5.5 |
| R3 | Re-arm class for `F_PF_HW` | **Closed** (lead ruling): ACK, INSTALLER after 3 in 7 days | §5.3 |
| R4 | Latch read and clear access | **Closed** [pa §5.7, v4.3]: 74HC165 chain with integrity bits; set-dominant latches; CLR_BLK (ARM = 0), CLR_YPF for `Y_PF` and GAP (AC_FAIL = 0 and PF = 0), CLR_TEST for `TRIP_TEST` (ARM = 0, FB_TEST = 00); boot latch test via BLK_TEST | §1.2, §2.4, §5.3, §5.5 |
| R5 | Attribution after M6/M7 | **Closed** [pa §5.7]: 12 bits M6/M7 × W1/Y1/G × ±; Y1+ = QA = Y code, Y1− = QB = G code; ≥ 2 channels → PF/PCT classification | §5.2, §5.3 |
| R6 | ADC scaling and tolerance | **Closed** [pa §3.7]: V_AC 18.7/19.2 VAC; V_SUP 2.39/2.30 V; NTC 57/52 °C; `F_PF_HW` bands AC_FAIL vs V_AC 19.0/15.0 VAC and PF vs V_bus 21.0/14.0 V; I_CHG via `I_CHG_cal` | §2.3, §2.4, §5.2 |
| R7 | M17 excludes normal charging | **Closed** [pa §5.5 M17] | §2.4 |
| R8 | M15 plausibility thresholds | **Open** (firmware-owned): proposals with known false-positive cases; site tuning from traces. Warning only (lead ruling). | §5.2 |
| R9 | FB1 bit access path for the line monitor | **Closed** [pa §6.6, v4.3]: an 8-bit zero-cross-clocked frame `I_LINK±, I_CONF±, CYC[2:0], ZC_OK` on a dedicated SPI (SPI3), read by the YG line monitor; counted only when CYC advances by 1; stale → M20 | §1.2, §2.8 |
| **R10** | Calibration record | **Open (firmware, Gate 4)**: NVS layout of §5.5 (I_CHG_cal, V_SUP two-point, V_AC one-point), written by a bench tool at P8(a)/P11. Needs the bench plan to name the tool and the measurement points. | §2.4, §5.5 |
| R11 | AC-gap detection below the M6/M7 window (F17) | **Closed** [pa §3.5, v4.3]: the AC_FAIL detector sets the set-dominant **GAP** latch with an IRQ and drops EN_YA in hardware; detection floor 3.3 ms (dead input) / 13.75 ms (no peak); cleared by CLR_YPF. Firmware restarts Y1 min-off from the time GAP was set (§2.4). Relies on contactor coils holding to 16.0 VAC (bench P3). | §1.2, §2.4 |

**Power4 items, now closed** (pa v4.3 at gate1 c534afd):

| Item | Closed by | Used in |
|---|---|---|
| F17 deadline and short gaps | ≤ 2.0 s requirement, design worst case **1.674 s** to de-energised terminals, adapter included (bench pass ≤ 1.80 s); T_C_LOST 1.0 s from AC_FAIL; GAP latch (R11); `ac_gap` sources `gap`, `pf`, `trip`, `fb1` | §2.4 |
| F18 WDI waveform | pa §5.3 contract: idle low; one 10–100 µs pulse per valid tick with interrupts masked; falling edges ≥ 950 ms apart, never later than 1300 ms; first kick after tRST and the first full tick; no credit for the TPSI3050's own loss-of-supply turn-off (M2 covers it) | §1.2 |
| F19 terminal timing and permission table | pa §5.8: M6/M7 ≤ 28 ms; one t_bbm 60 ms ± 15 %; arbiter (M4), ≤ 30 ms overlap until T-F3; persistent G short → all blocked, intermittent → G / YG line only; M5b all; M16 channel only; expected latch for L3 = `TRIP_TEST` | §5.2, §5.3 |
| F20 G-out proof; FB1 freshness | Y fed through K_G (pending AD15); frame CYC/ZC_OK freshness; `T_REST` 200 ms rest rule; early I_CONF → STUCK codes. Cooling stays held under A75 for v1 (lead ruling); `ADAPTER_G_INTERLOCK` false | §2.8 |

**Gate 2 checks** (not open questions): TPS61094 start-up with MODE tied
high and EN following VIN_OK ∨ RUN_HOLD (bench P10); the AC_FAIL/V_AC and
PF/V_bus ADC bands against real transformer sag (P3/P4); hardware gating of
CLR_BLK, CLR_YPF, CLR_TEST and FB_TEST (I9, AD14); the SPI3 frame timing
against the YG line monitor ISR budget.

### 5.7 Per-site response and limits

| Event | Mercer Island (direct, `c_direct` assumed, adapter if no spare conductor; occupied, mild) | Sun Peaks (demand, `c_direct`, may be unoccupied, freeze risk) |
|---|---|---|
| Short dip (AC_FAIL < 1.0 s) | Y1 stops in hardware (adapter: `fan` continues); Y1 min-off restarts from GAP. W1 and G continue. A72 after > 3 dips in 24 h | Y1 demand stops for `D_MIN_OFF`; W1 continues |
| Brown-out (AC_FAIL ≥ 1.0 s, device still powered) | All off (Y → W1 → G); A73 `brownout`; boot rules when 24 V returns, without a reboot | Same, frost included. **Freeze risk.** |
| Thermostat power loss (AC_FAIL ≥ 1.0 s with PF) | All off (Y → W1 → G); A21 sent if an HA session is open, else at the next boot | Same. **Freeze risk is not managed by the thermostat.** |
| Power returns | Boot hold, full lockout, persisted mode resumes; schedule waits for time sync | Same; frost armed after the boot hold |
| Repeated reboot | Rollback, then safe mode (all off) | Same. **Freeze risk.** |
| Bad user settings | Defaults, frost armed, info alert | Same; the installer frost setting is kept |
| Bad installer settings | E20, safe mode | Same. **Freeze risk.** |
| Selected sensor stale | Fallback (§6.4) | Same |
| No valid temperature | A10: heat and cool calls off, fan-only continues | A10. **Freeze risk** unless HD-7 exists |
| Open or non-responding output (M7, M16) | That channel only; on the YG line both Y and G; heat continues | **Open Y1 blocks Y1 only; frost heat on W1 continues** |
| Short (M5, M6 on W1/Y) or master short (M5b) | All off, ACK or INSTALLER | All off, **frost included. Freeze risk.** |
| Adapter fault (M19, E24; M20 L3) | Y and G off; heat continues | — |
| Adapter confirmation self-test (M20 L1/L2, A75) | Cooling held; fan and heat continue (fan shown as sent-to-adapter only) | — |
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
   On C loss the alert goes out within the shutdown only if an HA session was
   already open; otherwise only after power returns.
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

### 7.1 Method (decided: Stefan, 2026-12-10)

Home Assistant uses a **custom integration installed through HACS**. It
talks to the thermostat directly on the LAN with **local push over a
WebSocket**: the device serves a local API and the integration connects to
it. This is the hass-macon pattern used for the Arctic controller
(zeroconf discovery, a pairing code shown on the device that the
integration exchanges for a token, a pinned self-signed device identity).
**No MQTT broker is used or needed.** The v7 MQTT discovery proposal, its
ack package and the method comparison are withdrawn.

- The integration lives in its own repo, later (after Gate 1). This section
  is its contract at Gate 1 level; field names are a proposal, the
  semantics are requirements.
- The device must control fully without Wi-Fi, the integration or HA
  (requirements F6). Nothing in control waits on the API.
- With C power only, Wi-Fi is not energy-limited; the radio may use modem
  sleep with DTIM, but the device stays reachable (no "asleep and
  unavailable" state, §7.3).

### 7.2 Local API (Gate 1 shape)

**Discovery and transport.**

- The device advertises a zeroconf (mDNS) service with `device_id`, the
  API major version and the firmware version as TXT records. Manual host
  entry is also supported. Service name and port are Gate 2 choices.
- One HTTPS listener with a **per-device self-signed identity** generated
  on first boot. The integration pins its fingerprint at pairing and
  refuses a changed identity (repair flow, as hass-macon's
  `certificate_mismatch`). It serves:
  - `POST /api/pair` (pairing, below);
  - `GET /api/health` (unauthenticated: `device_id`, API versions; nothing
    else);
  - the WebSocket endpoint `/api/v<major>/ws` (all state, events and
    commands);
  - the OTA image upload used by the HA `update` entity (token required;
    admission per §2.5).

**Pairing and auth (pairing token).**

1. The installer starts pairing on the device (installer PIN session). The
   device shows an 8-digit **pairing code**, valid 5 min and single-use
   [proposal].
2. The integration's config flow sends the code to `POST /api/pair`. The
   device replies with `device_id`, its certificate fingerprint and a
   random 256-bit **token** for that client. The device stores only a hash
   of it in NVS.
3. Every WebSocket session starts with
   `hello {token, api: "1.x", client: {name, version}}`. The device answers
   `welcome {session, device_id, api, fw, board_rev, profile, power_source,
   capabilities}` or closes with `auth_failed` / `unsupported_api`.
- Wrong codes: 5 attempts, then pairing locks for 5 min (shown on the
  device). There is no pairing path that does not involve the device
  screen.
- At most 2 paired clients [proposal: production HA plus a test instance].
  "Forget Home Assistant" on the device (installer) revokes all tokens and
  closes their sessions.
- The token is never shown, logged or included in diagnostics.

**Versioning.**

- `api` is `major.minor`. A **minor** bump only adds fields, event kinds or
  commands. Both sides ignore unknown fields and event kinds; an unknown
  command returns `rejected {reason: unknown_command}`.
- A **major** mismatch: the device closes with
  `unsupported_api {supported: [...]}` and the integration raises a HA
  repair ("update the integration" or "update the thermostat").
- The device may serve the previous major for one release after a bump
  [proposal]. `capabilities` lists what this device has (G present,
  adapter, dew-point backstop enabled, FB1, BLE sensors), so the
  integration creates entities from it (§7.4), not from assumptions.

**Device → client messages.** Every message carries `seq`, which increases
by one per message within a session.

| Message | When | Content |
|---|---|---|
| `snapshot` | After `welcome`, and on `resync` | The full §2.1 state map: mode, setpoints, `call[ch]` with `hold`/`remaining_s`, `out[ch]`, `confirm_scope`, `power`, `ac`, `time`, `ota`, `control`, `adapter_retest`, sensors and ages, dew-point block, configuration visible to HA, and **every open or unacknowledged alert** with its `report` level |
| `state` | On change | Only the changed fields of the state map. Coalesced to ≥ 1 s per field; sensor values ≥ 10 s apart (§1.2) |
| `alert` | Raised, updated (e.g. A21 bound, `combined_into`), cleared or acknowledged | `{alert_id, rev, code, kind?, class, raised_at, cleared_at?, ack, report, fields…}`. `rev` increases on every change of that alert |
| `command_result` | For every command | `{id, result, state_seq?}` (§7.3) |
| `heartbeat` | Every 30 s with no other message | `{uptime, op_time, time, boot_no}` |

A gap in `seq` (or a session restart) makes the integration send
`resync`; the device replies with a new `snapshot`. **The device's state
always wins**: HA shows only what the device sent, never an optimistic
value.

**Client → device messages.** All are `{id, op, args, issued_at?}`.

| `op` | Purpose | Notes |
|---|---|---|
| `set_mode`, `set_setpoint` | User control | §7.3 validation and freshness |
| `set_fan` | Fan-only on/off | Exists only when G is configured |
| `ack_alert` | Acknowledge an alert (user acknowledgement, not the HA receipt) | ACK-class faults only if the installer enabled HA re-arm (§5.3); group acknowledge for A21 (§2.9) |
| `adapter_retest` | Request the A75 re-test | Only if the installer enabled HA re-arm; same blocking rules as the device Reset (§2.8) |
| `alert_received` | **HA receipt** of `{alert_id, rev}` | §7.3; idempotent |
| `resync` | Ask for a new `snapshot` | — |
| `hint` | Predictive hints (later, §8) | Reserved; expires |

Logs, history for §8 and diagnostics are pulled over the same session on
request; their shape is a Gate 2 item.

### 7.3 Availability, commands and acknowledgement

**Availability.**

| `ha_link` (device side, per paired client) | Meaning | HA sees | Bound [proposal; measure] |
|---|---|---|---|
| `connected` | Authenticated WebSocket session open | available | Command → `state` echo ≤ 3 s p95 at DTIM 3 |
| `lost` | Session closed or dead: AP loss, HA restart, device crash or power loss | unavailable | The integration marks the device unavailable when the socket closes, or when no message (heartbeat included) arrives for **90 s** (3 heartbeats). The device closes a session that has sent nothing (WebSocket ping included) for 90 s. |
| `never` | No client paired | — | — |

- The integration reconnects with backoff 5 s doubling to a 60 s cap
  [proposal]; after the AP returns HA is unavailable for ≤ cap +
  association time.
- On reconnect the device sends a `snapshot` with all open and
  unacknowledged alerts; there is no other resend queue.
- HA's own availability says nothing about the room or the equipment. A
  heartbeat watcher in the same HA is **not independent** of HA or the
  uplink (§5.7).

**Command freshness (HA → device).** No offline command is ever replayed:

1. **Transport.** There is no broker and no queue. The device accepts
   commands only on a live authenticated session and applies or rejects
   each one at once. The integration must not queue commands while the
   device is unavailable: a service call then fails in HA with an error
   (integration requirement).
2. **Session.** Each command carries the `session` from the current
   `welcome`. A command naming an older session (a client retry after a
   reconnect) is rejected `rejected_stale`.
3. **Payload time.** The integration sets `issued_at` from HA's clock. With
   `time = synced` the device rejects a command older than 30 s or more
   than 5 s in the future (`rejected_stale`). With `time = unknown` (§2.9)
   it relies on rules 1–2 and flags `freshness: transport_only`.
4. **Validation.** The setpoint must be within the installer range, the mode
   installed for the profile, and the setting not installer-locked.
   Setpoint changes are limited to 1 per 2 s (coalesced). Each failure
   returns `command_result` with `rejected_*` (out_of_range, not_installed,
   locked, rate, stale, unknown_command, not_permitted), and the current
   state is re-sent.
5. Local changes on the device and HA changes are ordered by device
   receive time; last writer wins (§7.4).

**Acknowledgement (device → HA), labelled honestly.**

| `report` level | Evidence | UI/HA wording |
|---|---|---|
| `not_sent` | No session open when the alert was raised or changed | "Not reported" |
| `sent` | The `alert` message (that `rev`) was written to an open session | "Sent · not confirmed by Home Assistant" |
| `ha_acknowledged` | The device received `alert_received {alert_id, rev}` for that `rev` or later | "Reported to Home Assistant at hh:mm" |

- Delivery to the socket (TCP/TLS) does **not** prove HA received it.
  `reported_at` and "Reported" require `ha_acknowledged`.
- The integration sends `alert_received` **only after** it has written the
  alert into HA (entity state set and the HA event fired). It sends it
  again for the same `rev` after a resync; the device treats repeats as
  no-ops.
- The receipt is part of API v1, so every integration version sends it.
  v7's `ha_ack_pkg` (the separate HA package and its "absent" state) is
  **removed**.
- With two paired clients, the first receipt sets `ha_acknowledged`; the
  alert records which client.
- `ha_acknowledged` means that HA processed the alert, **not** that a
  person was notified. No UI or HA text claims the owner was notified.
- `report` is persisted with the alert (§5.4). An alert raised while no
  session is open stays `not_sent` and goes out in the next `snapshot`.
- State (unlike alerts) needs no acknowledgement. HA automations should key
  on alerts, not on transient status (UX §8.8 concern 2: A70 follows
  "can't confirm" by 10 min).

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
| Attributes `call_reason` (demand/frost; mandatory when calling), `call_confidence` (`confirmed`; `unconfirmed` bench only; `line_only` in an FB0 build, or for G while M20 L1/L2 is latched (§2.8)) | ✓ | ✓ | ✓ |
| `binary_sensor` frost protection active | ✓ | ✓ | ✓ |
| Control T, humidity, source id, source age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, backstop state | — | — | ✓ if enabled |
| Per-channel `call` state + `hold` reason + `remaining_s` | W1, Y1, G | W1, Y1 | W1, Y1 |
| Per-channel `out` confidence and `confirm_scope` (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Frost setpoint (°C stored; HA `temperature_unit` per device; read-only unless the installer allows) | ✓ | ✓ | ✓ |
| Problem binary sensor per alert class; alert list with `report` level | ✓ | ✓ | ✓ |
| `power`, `power_source`, `holdup` (diagnostic), `ac`, `time`, `ota`, `control`; API version and paired-client count (diagnostic) | ✓ | ✓ | ✓ |
| `adapter_retest` sensor (enum, with `cause` and `at`; §2.8) | ✓ in `c_adapter` | — | — |
| Adapter commissioning record (date or `date_pending`, result; diagnostic) | ✓ in `c_adapter` | — | — |
| Acknowledge button (ACK class only; exists only if the installer enabled it) | ✓ | ✓ | ✓ |
| Connectivity binary sensor (from the session, §7.3), `last_seen`, RSSI, firmware version, update entity | ✓ | ✓ | ✓ |

The integration creates entities from `welcome.capabilities` and the
profile, never from assumptions. No fan entity, fan mode, fan attribute or
`set_fan` command exists anywhere without G. There are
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

| ID | Need | Status after power-architecture v4.2 |
|---|---|---|
| HD-1 | Outputs off in hardware during reset, boot, brown-out and watchdog timeout (adapter line `idle`). TPS3430 window limits. Firmware-readable ARM, WDO and fault register. | Answered [pa §5.2–5.3, §5.7, §6.7] |
| HD-2 | W1/Y1 interlock with ≥ 50 ms break-before-make, extended to the adapter `cool` state. | Answered [pa §5.2, §5.6] |
| HD-3 | Read-back; passive PCT without TEST; line read-back in adapter mode. | Answered [pa §5.4, §6.6]; passive PCT derived (§2.3) |
| HD-4 | C-loss detection, hold-up, adapter link-loss signal. | Answered [pa §3–4, §5.5]; restart path R1 closed [pa §3.6] |
| HD-5 | No RTC. | Closed: none in Rev A (lead ruling) |
| HD-6 | Humidity accuracy and self-heating at the sensor tab. | Open (bench) |
| HD-7 | Optional coarse frost-temperature element and an optional surface/supply probe input. | Open (Gate 2) |
| HD-8 | Bench: Shelly advert period and jitter, MAC stability, window hit rate with Wi-Fi associated. | Open (bench) |
| HD-9 | Self-heating budget for radio duty, screen, the power path and the hold-up cell. | Open (bench TH2) |
| HD-10 | The chosen flash part's maximum 4 KB sector-erase and page-program times (§1.2 flash slot; also shutdown step 2). | Open (Gate 2) |
| HD-11 | The adapter encoding and its fail-safe properties. | Answered [pa §6] |
| HD-12 | FB1 comparator self-test; ADC scaling; Y_PF/BLOCK/fault-register access. | Answered [pa §3.7, §5.7, §6.6] (R2, R4–R6 closed); FB1 bit access path for the 4 ms monitor is R9 (§5.6) |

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
6. **Power (M3) and hold-up**, with simulated AC_FAIL, GAP, PF, V_AC and
   V_bus lines and a clock:
   - AC_FAIL for 0.5 s during cooling: Y1 off at the AC_FAIL time (GAP set),
     W1 and G continue, no reset, `power_dip` logged; GAP and `Y_PF` cleared
     (CLR_YPF) only after the Y1 min-off from the GAP time **and** AC_FAIL
     clear ≥ 1 s with PF released; a CLR_YPF strobe while AC_FAIL or PF is
     set has no effect in the model;
   - adapter mode: AC_FAIL during `cool` leaves `fan`;
   - AC_FAIL for exactly 0.99 s / 1.00 s / 1.01 s around `T_C_LOST`; at
     1.0 s with PF released → `brownout` (ordered all-off, frost included,
     A73 `brownout`, no reboot); PF asserting during `brownout` →
     `shutdown`; recovery from `brownout` only after AC_FAIL clear ≥ 1 s and
     V_AC ≥ 19.2 VAC, through CLR_BLK, BOOT_HOLD, PCT and the boot lockout
     with min-offs from the all-off time;
   - PF without AC_FAIL (detector failed "AC present") → `ac_gap` source
     `pf` and `F_PF_HW`; a trip without GAP logs `trip_without_gap`;
   - shutdown order Y1 → W1 → G; an in-flight flash op is allowed to finish;
     total ≤ 5.5 s with the publish time-box shortened accordingly; no Wi-Fi
     association attempted; power returning mid-sequence does not abort it;
   - A21 sent when an HA session was open (and `ha_acknowledged` only on a
     receipt inside the time-box), otherwise sent at the next boot;
   - `F_PF_HW` from detector/ADC disagreement ≥ 1 s: AC_FAIL asserted with
     V_AC ≥ 19.0 VAC, AC_FAIL clear with V_AC < 15.0 VAC; PF asserted with the
     100 ms V_bus minimum > 21.0 V, PF released with it < 14.0 V; values at
     each band edge ± one LSB; a 0.9 s disagreement does not fault. From a P7
     result (forced AC_FAIL) with ARM falling outside 1.30–1.60 s, EN_YA not
     low, or no IRQ; `F_READBACK_HW` from P7 when GAP reads clear before
     CLR_YPF;
   - `holdup` with measured-value thresholds: ready at 2.39 V, not ready below
     2.30 V (no flicker for a 2.315–2.39 V top-off ripple); CHG_INH asserted
     at 57 °C and released below 52 °C; NTC readings outside −20…+100 °C and
     an open NTC → `hot`; C_est from a 0.9 → 2.3 V timing with `I_CHG_cal`
     against reference values; `degraded` below 8.3 F only when calibrated;
     uncalibrated logs only; no A23 for charging ≤ 25 min, A23 at > 25 min;
     A24 on M18;
   - `ac` from V_AC: `low` below 18.7 VAC for ≥ 2 full ticks, back to `ok`
     only above 19.2 VAC; a value oscillating between 18.7 and 19.2 does not
     toggle;
   - `RUN_HOLD` (model of EN = VIN_OK ∨ RUN_HOLD): set before the first ARM;
     released only at step 5; input returns during the sequence → software
     reset 1.0 s after step 5; input returns after dark → normal boot; input
     lost before `RUN_HOLD` → dark, A21 at the next boot;
   - power-loss resets excluded from the reboot loop.
   - **Short AC interruptions without PF (F17, §2.4)**, for each `ac_gap`
     source (`gap`, `pf`, `trip`, `fb1`) during a Y1 call in both
     power sources and both profiles:
     - Y1 recorded as a protective stop in the same control step, min-run
       ignored; `Y_MIN_OFF`/`D_MIN_OFF` runs from the time GAP was set (the
       IRQ timestamp `t`), not the control-task time; restart refused at `t + min_off − 1 s` and
       allowed at `t + min_off` (+ tick lateness);
     - a gap while Y1 is already off **extends** a running min-off and never
       shortens it;
     - a gap during re-pick of the same call (load dropped and re-picked
       without PF): min-off still restarts and the call goes `WAITING
       (R_MIN_OFF)` — the regression for the class of bug in F17;
     - repeated gaps (every 30 s for 10 min) keep Y1 off; `Y_CYCLES` counts
       only commanded starts;
     - W1 and G calls are unaffected by `gap`/`fb1`; `trip` follows its
       matrix scope;
     - a gap below the detection floor (< 3.3 ms dead input) sets nothing
       and changes nothing (model of the floor);
     - `fb1`: one missing I_CONF cycle on the Y polarity while `cool` →
       REQ_Y cleared in the same 4 ms sample, REQ_G kept;
     - A72 raised on the 4th short dip in 24 h of op_time, not on the 3rd
       (Q-C2, closed), and the window survives a reboot; `trip`/`pf` gaps
       raise their own codes at once;
     - gaps just below/at/above T_C_LOST (0.99/1.00/1.01 s) still follow the
       §2.4 rules; the all-REQ-low time after T_C_LOST is ≤ 0.1 s in the
       model (the ≤ 2.0 s terminal deadline itself is bench only).
7. **OTA:**
   - downloads allowed during calls and while `holdup ≠ ready`;
   - restart only in the no-pending-demand idle state (§2.5): refused with
     any channel `WAITING`, `HELD`, `CALLING` or `ENDING`, with a pending
     frost or fan-overrun demand, during a commissioning step, during the
     daily self-test, or while a re-arm is running;
   - none in `ride_through`, `brownout`, `shutdown`, safe mode or with an
     INSTALLER-class fault;
   - allowed with a cooling or fan demand `HELD` only by `R_RECHECK`, only by
     `R_ADAPTER_CHECK`, or only by both; refused if that demand also has
     another condition or a running timer; after the restart an
     adapter-side void is still in force;
   - C loss during download (partial image never bootable) and during
     `verifying` (rollback, A30);
   - schema compatibility.
8. **Scheduler**, with a simulated clock:
   - WDI pulse model per pa §5.3: idle low; each kick one pulse of
     10–100 µs with interrupts masked, exactly one falling edge, never a
     level toggle; falling edges ≥ 950 ms apart under injected latency up
     to 80 ms; **no edge at all if the tick would land past 1300 ms** (the
     watchdog is then allowed to fire); the first kick only after tRST and
     the first full tick;
   - the tick waits rather than kicking early;
   - a missed full tick for > 12 s stops kicking;
   - CLR_TEST, like CLR_BLK and CLR_YPF, is in the build-time GPIO-only
     check;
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
   - the M6 classification from the attribution bits and GAP: a short
     signature at the post-trip PCT → M5 (all) whatever the attribution,
     including a **persistent G/QB short** (all blocked); one channel with a
     healthy PCT → `F_STUCK_ON_x` (G/QB: G / YG line only); two or more
     channels, or GAP set → `F_AC_INTERRUPT`; attribution never clearing a
     block;
   - latches: CLR_BLK has no effect in the model while ARM = 1, CLR_YPF none
     while AC_FAIL = 1 or PF = 1, CLR_TEST none while ARM = 1 or FB_TEST ≠ 00,
     and CLR_TEST never clears TRIP_M8_YG; M10 sets no latch; firmware never
     strobes CLR_BLK before snapshotting
     attribution; a latch still set after CLR_BLK prevents re-arm; boot latch
     test pass, stuck-set and stuck-clear cases; integrity-bit corruption →
     `F_READBACK_HW`;
   - boot order exactly as §5.5 (a recorded call trace; no ARM before the
     latch test, P7, FB1 and PCT pass);
   - M20: each of L1/L2/L3 failing per polarity; L1/L2 → A75, cooling
     `HELD (R_ADAPTER_CHECK)` and never driven (property test over every
     state while A75 is active), fan-only and heat continue with G
     `on_line_only`, M19 suppressed on G; mid-call dynamic failure → both REQ
     cleared by the ISR, Y1 protective stop with min-off from the ISR
     timestamp, `fan` re-driven only after `T_REST`; `ADAPTER_G_INTERLOCK`
     = true lifts the hold (hook only, false in Rev A); L3 → E24 `selftest`,
     YG blocked, W1 and frost available; L3 expects `TRIP_TEST` only (a
     TRIP_M8_YG during the test is a real M8; `TRIP_TEST` not latching is an
     L3 failure); daily
     test deferred while any channel calls; re-arm without BOOT_HOLD after a
     passing daily test; dynamic checks (idle bit set; I_CONF within cycles
     1–2; I_LINK missing at cycle 2; I_CONF absent at 200 ms);
   - M19 from simulated FB1 frame streams at 50 Hz and 60 Hz: a frame counts
     only when CYC advances by 1; a repeated CYC is ignored; a CYC jump (lost
     frames) restarts the 3-cycle count; CYC stuck > 33 ms with ZC_OK = 1,
     or ZC_OK = 0 with V_AC normal → M20 (A75); link, no_output, and a
     confirmation exactly at 3 fresh cycles;
   - early I_CONF after a rest ≥ `T_REST`: REQ cleared in the same frame,
     idle self-test; pass on the G polarity → `F_ADAPTER_STUCK_G` (A76,
     nothing blocked, later calls still driven), on the Y polarity →
     `F_ADAPTER_STUCK_Y` (E24 `stuck_y`, YG line blocked, ACK); fail → M20;
     a rest < `T_REST` skips the check and logs `fb1_restart`;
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
    never moves the anchor. Combined A21s carry `combined_into` the latest;
    acknowledging the latest (device or HA) acknowledges the group in one
    operation; acknowledging an earlier one acknowledges only it; the
    payload never contains `outage_s`; `outage_max_s` non-null only for
    `bounded`.
11. **Dew point:** Magnus reference values; margin hysteresis and hold; each
    input crossing `DP_MAX_AGE` separately; a missing commissioning record.
12. **BLE:** simulated advert streams with jitter, drift and gaps; window
    ≤ 4 s; the 10 % duty cap; ≤ 1 wide scan per 30 min.
13. **HA (simulated WebSocket client against the API layer, §7.2–7.3):**
    - pairing: valid code, wrong code ×5 → lockout, expired and reused codes,
      token revoke closes sessions, token never in logs or diagnostics;
    - `hello` with a bad token → `auth_failed`; major version mismatch →
      `unsupported_api`; unknown fields/events ignored; unknown command →
      `rejected unknown_command`;
    - no replay: commands sent before a reconnect, or naming an old
      `session`, are rejected `rejected_stale`; stale or future `issued_at`
      rejected when synced; `transport_only` when unsynced;
    - `report` levels: socket write gives `sent`, never `ha_acknowledged`;
      `alert_received` for an older `rev` does not acknowledge a newer one;
      repeats are no-ops; unacknowledged alerts are in every `snapshot`;
    - `seq` gap → `resync` → full `snapshot`; device state wins over a
      client's cached value;
    - 90 s silence closes the session; heartbeat after 30 s idle;
    - entities from `capabilities` per profile (no fan entities or
      `set_fan` without G); `adapter_retest` only in `c_adapter`;
    - frost while Off publishes mode `off`, action `heating`, `call_reason:
      frost` and the binary sensor on.
14. **Commissioning:** `c_adapter` cannot leave commissioning without the
    observation record; `c_adapter` without both Y1 and G is rejected; MODE
    link mismatch → M12. Observation steps: 5/10/10 min defaults; a good
    result ends at the duration or the installer's record, never before
    min-run, with a normal call end; next step waits for
    `Y_MIN_OFF`/`CHANGEOVER`. **Protective abort (F21):** Stop, an
    unexpected observation, missing evidence, any output fault or A75 ends
    the step in the same control step with min-run ignored, no fan overrun
    after an unexpected result, and min-off started at the stop (next
    attempt refused until it elapses). Evidence: `fan`/`cool` steps fail
    without FB1 adapter-scope `on_confirmed` even if the observer says good;
    the W1 step needs switch read-back `on_confirmed` and ignores FB1. Start
    and next-step refused while A75 or E24 is active; A75 mid-check aborts
    and forces a restart from step 1. Record invalidation: each field in the
    configuration hash changed one at a time, and "adapter or wiring
    replaced", voids the record (split below); a hash mismatch at boot
    does the same. An FB0 build in `c_adapter` never leaves commissioning.
    Void split (§2.7): for each hash field and each installer action, an
    adapter-side void keeps W1 heat and frost available (with W1 read-back
    and PCT passing; a W1 PCT failure blocks W1 by its own row), Y1 and G
    `HELD (R_RECHECK)`, REQ_Y/REQ_G never asserted, E22 `recheck`; a W1-side
    void (and an adapter-side void with fan-with-heat set) enters
    commissioning with ARM clear and E22 `recheck_all`; A60 is raised and
    published in all cases when the room is below its limit. "Leaving the
    step": Back/Home/settings exit and an explicit session end abort the
    step; a display timeout, dimming, night cap, alert overlay or HA/network
    loss does not; the PIN session does not time out while a step runs.
    Record stamped `(boot_no, op_time)` + `date_pending` while `time =
    unknown` and restamped on sync.
15. **Adapter self-test and A75 (F18/F20)**:
    - cooling never driven in any state while A75 is active (property test),
      `R_ADAPTER_CHECK` shown; fan-only, fan overrun and W1 heat continue;
    - Q-S2 re-arm without BOOT_HOLD only when all five §5.3 conditions hold;
      a real trip injected during the L3 step (an extra latch, an
      attribution bit, a pre-existing latch, a PF or `ac_gap`) → no CLR_BLK
      of it, normal row and class, BOOT_HOLD path; snapshot before/after
      compared bit by bit; min-off origins unchanged by any test;
    - the fresh-cycle 1–2 I_CONF check skipped when the polarity was driven
      within `T_REST` (200 ms), applied otherwise;
    - `adapter_retest` state trace: `idle` → `pending` (each `cause` in
      order of precedence) → `running` → `passed` / `failed` (with level) /
      `couldnt_run` (`pause_overrun`, `power`, `trip`); results revert to
      `idle` after 24 h op_time; not persisted (boot → `idle` → boot re-test
      `running`); a daily re-test with A75 inactive is not published;
    - A75 re-test admission (§2.8): a cooling demand held only by
      `R_ADAPTER_CHECK` does not block the daily, boot or Reset re-test; a
      Reset during fan-only pauses G with `call[G]` `CALLING` and `out[G]`
      `settling` throughout, re-drives within `T_RETEST_PAUSE`, and never
      raises `F_READBACK_HW` for that pause; pause overrun → fan re-driven,
      re-test failed-to-run, A75 kept; the daily slot never pauses a fan
      call; W1 `CALLING`/`ENDING`, `FAN_OVERRUN`, commissioning or
      ride-through defer the re-test; a passing re-test lifts the hold and
      cooling starts through the normal prerequisites;
    - mid-call M20 with a fan call still wanted: the published `call[G]`
      trace never contains `NOT_CALLING` between `CALLING`/`on_confirmed`
      and `CALLING`/`on_line_only`; Y1 goes `CALLING` → `HELD
      (R_ADAPTER_CHECK)` with no intermediate state;
    - OTA restart allowed with cooling `HELD` only by `R_ADAPTER_CHECK` (or
      `R_RECHECK`), and refused if that demand also has another condition or
      a running timer.
16. **Persistence:** CRC and torn-write cases for every record, including the
    power history, op_time and the commissioning record's configuration hash.
17. A regression test with every bug fix, for its class.

### 9.3 Only target, HIL or bench can show (reported separately)

Bench IDs are bench-plan v5's (gate1 c534afd).

- Outputs off during reset, boot, brown-out and watchdog. Interlock and
  break-before-make. PCT, TS open-load and mismatch-trip timing (T-F tests,
  T-F16).
- Status chain and latches: integrity bits, BLK_TEST / CLR_BLK / CLR_YPF /
  CLR_TEST hardware gating, attribution bits after real M6/M7 events (I9).
- Interlock arbiter: zero overlap under a forced primary-interlock fault
  (**T-F3**); until it passes, ≤ 30 ms is the claim. One t_bbm of
  60 ms ± 15 %, ≥ 50 ms (I1, I4, T-F4b).
- Watchdog never fed by a peripheral. Kick-interval histogram on the target
  under Wi-Fi + BLE + LVGL + OTA flash writes. YG line-monitor frame latency
  and CYC continuity on SPI3 during flash writes.
- Read-back on real AC with coil and electronic loads: settling and the
  passive PCT.
- AC_FAIL detection (3.3 ms dead input, 13.75 ms no-peak) and its notches,
  GAP, PF threshold and timing, `Y_PF`, the hold timer at 1.30–1.60 s (P7),
  the ≤ 1.674 s design worst case (bench pass ≤ 1.80 s), the `F_PF_HW`
  bands against real transformer sag (P3/P4), ride-through without reset, and
  whether the shutdown sequence with one publish fits the hold-up at
  end-of-life capacitance (P-tests). Restart behaviour with `RUN_HOLD` and
  MODE tied high (P10).
- Hold-up calibration and C_est (P8(a)); V_AC one-point calibration and the
  18.7 / 19.2 VAC edges (P11); NTC charge stop at 57 / 52 °C.
- Adapter: encoding, fail-safe decode on open/short/reset, interlock with W1
  (W-sense ≤ 27 ms), FB1 thresholds, FB1 self-test L1–L3 including the
  expected `TRIP_TEST` at L3 (AD14), M19 timing, early I_CONF and STUCK
  codes, frame freshness and the `T_REST` rests of 30/100/250 ms (AD17),
  link loss (AD13), commissioning observation (AD tests), all on fixtures
  only. **AD15**: Y-out cannot be energised with K_G open (the basis for any
  future `ADAPTER_G_INTERLOCK`). **AD16**: cooling held under A75.
- BLE hit rate and duty (HD-8); self-heating with real radio, screen and
  hold-up charging (HD-9); dew point compared with self-heating (HD-6).
- HA latency (command → echo ≤ 3 s p95 at DTIM 3), 90 s loss detection and
  reconnect on a real AP and HA with the integration (needs the integration
  repo). The default thermostat
  card rendering of Off + heating on a real HA instance (no hardware needed).
- OTA power-loss rollback.
- **F17 short interruptions (P3, fixtures only):** 24 VAC dips of 5, 10, 20,
  50, 100, 500 ms and 0.9/1.1 s at several mains phases, with a real
  contactor and a low-load (electronic) case; for each, whether the load
  dropped, which `ac_gap` source fired, and that the compressor-stand-in
  contactor was not re-picked inside min-off (none expected at the
  thermostat: EN_YA drops in hardware; ≤ one cycle residual for `fb1`
  through the adapter, AD13). Coils holding to 16.0 VAC (the GAP floor's
  assumption). The ≤ 2.0 s input-loss →
  de-energised terminals deadline, adapter included, measured at the
  terminals for R-only, C-only and source cuts.
- **WDI waveform (W1–W6):** 10–100 µs pulses, edges 950–1300 ms apart on
  the target; extra edges, a stuck-high or stuck-low WDI, or no edge by
  1360 ms resets within the window.
- M15 plausibility thresholds need real site traces; host tests use recorded
  or synthetic traces only.
- Anything with real equipment needs Gate 5/6 authorization. None has been
  given.

---

## 10. Open questions

**Closed in v8:**

- R9 (FB1 access: SPI3 frame), R11 (GAP latch), F17–F20 power4 items
  (§5.6).
- Q-C2: A72 after > 3 short dips in 24 h (lead ruling).
- F20 follow-up: cooling stays held under A75 for v1; `ADAPTER_G_INTERLOCK`
  false until AD15 passes **and** the lead rules again.
- Q-HA1 (broker), Q-HA3 (HA package) and Q-HA4 (template timestamps):
  closed by Stefan's decision for a custom integration over WebSocket
  (§7.1). Q-F4: 5 °C default decided.
- UX v6 §2.9 open items: `combined_into` with group acknowledge, and
  `outage_s` retired (§2.9).

**UX-visible changes in v8** (for hw-ux):

| # | Change | Where |
|---|---|---|
| U20 | New `power` state **`brownout`**: 24 V gone ≥ 1 s but the device stays up; every call stopped, **frost included**, until 24 V is back (≥ 1 s and ≥ 19.2 VAC). A73 gains **kind `brownout`** (A73 `low` is the old meaning). UX's power table showing `dark`/`brownout` as "nothing" must change: `brownout` now has a screen; `dark` (absorbs the old M2 brown-out) still shows nothing. `power` list: `dc_injected`, `c_ok`, `ride_through`, `brownout`, `shutdown`, `dark`. | §2.1, §2.4, §2.6, §5.4 |
| U21 | **`adapter_retest`** field `{state, cause?, at?}`: `idle`/`pending`(+cause `w1`, `fan_overrun`, `commissioning`, `ride_through`, `brownout`, `rearm`)/`running`/`passed`/`failed`(+`l1`/`l2`/`dynamic`)/`couldnt_run`(+`pause_overrun`/`power`/`trip`). Drives the Reset UI; in HA as an enum sensor in `c_adapter`. | §2.8, §7.4 |
| U22 | New alert **A76** (service, ACK): adapter fan output on without a command; the fan may run continuously and the thermostat cannot stop it; heat and cooling continue. New E24 kind **`stuck_y`** (adapter cooling output on without a command; YG line blocked; ACK). | §2.8, §5.4 |
| U23 | A21: earlier combined alerts carry **`combined_into`** the latest; acknowledging the latest acknowledges the group (device and HA). **`outage_s` is retired**; only `outage_max_s` ("Off for up to N min") exists. | §2.9 |
| U24 | A23 timing: charging > **25 min** (was 20). | §2.4, §5.4 |
| U25 | A72 also covers **more than 3 short 24 V dips in 24 h** (no call need be running). | §2.4, §5.4 |
| U26 | OTA "waiting to restart" no longer waits for a cooling/fan hold that is only `R_RECHECK` (as already for `R_ADAPTER_CHECK`). | §2.5 |
| U27 | Overlap and interlock wording: "≤ 30 ms at any terminal" (no separate adapter figure). Not user-facing unless UX quotes it. | §5.2 |
| U28 | Frost default **5 °C / 41 °F** at both sites ("Off · frost protection 5 °C"). | §2.6 |
| U29 | **HA transport:** custom integration over a local WebSocket; no MQTT. `report` levels are `not_sent` / `sent` ("Sent · not confirmed by Home Assistant") / `ha_acknowledged`; **`ha_ack_pkg` and its "absent" UI are removed** ("Reported" no longer depends on an install package). HA unavailable after 90 s of silence. Pairing shows an 8-digit code on the device (installer session); "Forget Home Assistant" in installer settings; pairing lockout message after 5 wrong codes. | §7 |
| U30 | Mercer Island's expected power path is now `c_direct` ("Powered by C wire"); adapter screens remain for installs without a spare conductor. | §3.2 |

Still open from earlier revisions:

- Q-F1/Q-F2: Sun Peaks freeze protection, responder and notification time.
  This is a site hold.
- Q-F4: frost setpoint range and guest permission (UX Q18); the 5 °C
  default is decided (Stefan, 2026-12-10).
- Q-F5: coarse frost sensor.
- Q-T1: OEM timers and the furnace fan behaviour.
- Q-T2: min-run on user Off.
- Q-T3: zone/plant reversal.
- Q-DP1/Q-DP2: Sun Peaks surface bound and representative humidity.
- Q-HA2: guest and HA locks.
- Q-HA5: maximum paired clients (2 proposed) and whether HA may run the
  adapter re-test or re-arm ACK faults by default (proposed: installer
  opt-in).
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
- Q-C1 (hold-up): yes, supercap hold-up [pa §3]; 15 F cell from pa v4.3.
- HD-5 (RTC): none in Rev A; NTP only (lead ruling, §2.9).
- G8–G15: closed (§5.6).

Closed earlier: Q-F3 (safe mode all-off), Q-P1 (withdrawn), Q-B1, Q-M1.

New in v3:

| ID | Question | For |
|---|---|---|
| Q-S1 | On time sync, apply the current night-setback period unless the user changed something since boot (§2.9)? | hw-ux, lead |

New in v5:

| ID | Question | For |
|---|---|---|
| R9 | FB1 bit access path: **closed in v8** (SPI3 frame, pa §6.6) | — |
| R10 | Calibration record and bench tool for P8(a)/P11 (§5.5) | firmware (Gate 4), bench plan |

Q-S2 and Q-S3 are closed in v6 (below).

New in v6:

| ID | Question | For |
|---|---|---|
| R11 | AC-gap latch: **closed in v8** (GAP latch, pa §3.5) | — |
| Q-C2 | A72 after > 3 short dips in 24 h: **closed in v8** (lead accepted) | — |

Closed in v6 (lead rulings on delta #2, 2026-12-10 ~11:17 Pacific):

- **Q-S2** accepted with conditions: idle-only, min-off origins preserved,
  verified no output energised, PCT pass, and a coincident real fault is
  never cleared by the test's CLR_BLK (§5.3).
- **Q-S3** reversed: cooling is held while A75 is active unless a separately
  validated G-output interlock exists (§2.8, §3.5).

**UX-visible changes in v7** (lead rulings on UX v5 §8.9):

| # | Change | Where |
|---|---|---|
| U15 | A75 re-test: not blocked by `R_ADAPTER_CHECK`-only cooling demand. Reset during fan-only pauses the fan ≤ `T_RETEST_PAUSE` 1.5 s with `call[G] = CALLING`, `out[G] = settling` (show `Retesting the adapter…`). Reset still waits for W1 heat, fan overrun, commissioning or ride-through (`Retest pending · waits for no call`). Pause overrun → re-test failed to run, A75 stays. | §2.8 |
| U16 | Mid-call M20 re-drive: `call[G]` stays `CALLING` (`out = settling`, ≤ ~0.4 s); Y1 goes straight to `HELD (R_ADAPTER_CHECK)`. | §2.8 |
| U17 | "Leaving the step" = Back, Home, settings exit, or an explicit PIN-session end; the step screen keeps the session alive. Display timeout, alert overlays and network events are not leaving. | §2.7 |
| U18 | Void split: new condition reason **`R_RECHECK`** (Y1 and G, no time); E22 kinds **`recheck`** (adapter side; W1 and frost available; channel scope) and **`recheck_all`** (W1 side or fan-with-heat; setup, all blocked). The "adapter or wiring replaced" action asks "adapter only" vs "thermostat wiring" (default: thermostat wiring). The UX §4.7.1 pre-save warning applies only to the W1-side case. | §2.7, §5.4 |
| U19 | A60 (room cold) is never suppressed by commissioning or a void. | §2.7 |
| — | U6 (daily self-test ≤ 0.2 s, not shown) is unchanged; the Reset re-test pause (U15) **is** shown. | §2.8 |

**UX-visible changes in v6** (for hw-ux):

| # | Change | Where |
|---|---|---|
| U8 | New condition reason **`R_ADAPTER_CHECK`**: cooling held while A75 is active (no time; condition hold). Fan-only and heat continue. | §2.2, §3.5 |
| U9 | **A75 text:** "cooling held; fan and heat continue; fan shown as sent to adapter" (was "calls continue"). U1/U2 of v5 are superseded for cooling: `line_only` now applies to G only. | §2.8, §5.4 |
| U10 | **Commissioning:** Stop or an unexpected observation ends the step **immediately** (protective stop, no min-run wait, no fan overrun after an unexpected result); the next attempt still shows the min-off/changeover countdown. W1 step evidence = thermostat read-back + observer (no adapter confirmation). The check cannot start or advance while A75/E24 is active, and restarts from step 1. Record invalidation after wiring/config changes or "adapter or wiring replaced" → back to commissioning (E22). An FB0 build cannot finish adapter commissioning. | §2.7 |
| U11 | Short-gap events (`ac_gap`): logged; Y1 shows `WAITING (R_MIN_OFF)` with the restarted countdown; A72 only after > 3 in 24 h for sub-trip gaps. | §2.4 |
| U12 | Wording: fan claims are "fan call confirmed" (G output/code energised), never "fan is running" or "blower keeps running", including after PF in adapter mode. | §2.4, §2.8, §5.3 |
| U13 | OTA "waiting to restart" also covers demand that is waiting on a timer or hold (`WAITING`/`HELD`), commissioning and the daily self-test. | §2.5 |
| U14 | Dew-point copy must not present the backstop as a site assurance against condensation. | §4 |

R1, R2, R4–R7: closed by power-architecture v4.2 (§5.6). R8 stays open
(firmware, site tuning).

**UX-visible changes in v5** (for hw-ux):

| # | Change | Where |
|---|---|---|
| U1 | `on_line_only` can now occur **at runtime** in an FB1 build after an M20 L1/L2 failure, not only in an FB0 build. `call_confidence = line_only` in both cases. UX §8.4 says FB0 only. | §2.8, §7.4 |
| U2 | New alert **A75** (service): adapter confirmation self-test failed, calls continue, shown as sent to the adapter. | §5.4 |
| U3 | New E24 kind **`selftest`** (M20 L3): YG line blocked, heat continues, INSTALLER. | §5.4 |
| U4 | A73 threshold: V_AC < 18.7 VAC measured, clears above 19.2 VAC (was "R–C < 18 VAC"). | §2.3, §5.4 |
| U5 | A23 trigger list: charging > 20 min; cell hot or NTC fault (**charging stopped**, hold-up degraded, calls unaffected); calibrated capacitance low. | §2.4, §5.4 |
| U6 | The daily self-test may hold a call that comes due for ≤ 0.2 s; not shown. | §2.8 |
| U7 | Still owed by UX: the A21 `combined` outage state for several unsynced boots (§2.9). | UX |

UX §8.8 concerns, answered (v2, updated for v3):

| # | Concern | Answer |
|---|---|---|
| 1 | G unconfirmed blocks cooling: reason and E14? | §3.5: G not conducting → M7 → BLOCK_G, E14 (kind `no_response`), `R_FAN_FAULT`; W1 stays available. "Unconfirmed" cannot occur; if it does → E16 with `R_READBACK`. In adapter mode: E24. |
| 2 | A70 delay | A70 is bench only. HA automations key on alerts (§7.3). |
| 3 | `R_CHARGING` has no time | Removed; every hold is exact (§2.2). The hold-up never delays calls (§2.4). |
| 4 | HA `off` + `heating` | Mode `off`, action `heating`, mandatory `call_reason`, frost binary sensor (§2.6). |
| 5 | Frost unit | °C stored, 1 °F / 0.5 °C display step (§2.6). |
| 6 | "Reported" depends on the HA package | **Superseded in v8:** no package; the custom integration sends `alert_received` as part of API v1 (§7.3). |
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
