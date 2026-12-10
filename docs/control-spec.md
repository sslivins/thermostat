# Control specification (draft v8)

Status: **proposal by hw-firmware for Gate 1** (issue #1). Specification
only. No firmware exists. Nothing has been built, simulated or measured, and
no hardware or HVAC equipment has been touched.

Target: ESP32-S3, ESP-IDF + LVGL (proposed, not final).

**v8 (2026-12-10 Pacific)**, on `docs/gate1` @ 7d15069 (Stefan's scope
change of 2026-12-10, relayed by hw-lead):

- **v1 is C direct only.** The furnace adapter moves to v2 (requirements
  F7). All adapter content is removed:
  - the multiplexed YG line and FB1 feedback;
  - A74, A75, A76 and E24;
  - `R_ADAPTER_CHECK` and `R_RECHECK`, and the E22 kinds `recheck` and
    `recheck_all`;
  - the adapter observation check, the void split and `adapter_retest`;
  - matrix rows M15, M19 and M20.

  §2.8 keeps a one-paragraph v2 note. Codes and row IDs stay reserved, so v2
  can reuse them.
- **Relays replace the MOSFET switches** (requirements F10), and
  hw-electronics is redoing the power architecture (**power5**). The
  following stay **pending power5**:
  - the read-back signals;
  - the fault-matrix rows, trip timing and latches;
  - the watchdog contract;
  - the AC-loss detector;
  - the boot self-test list.

  Where this document still quotes power-architecture v4.3 (MOSFET
  switches), it is marked *[pending power5]*. The behavioural rules (call
  states, blocking-scope classes, re-arm classes, alert codes and precedence)
  stand. They will be re-keyed when power5 lands, not redesigned.
- **Hardware frost backstop** (requirements, Freeze resilience). The
  firmware side is in §2.10: firmware observes the backstop, publishes it
  and keeps a trip record, and **cannot disable it**. Safe mode and the
  all-off E faults do not stop it. Only a detected W1 short or master fault,
  or loss of 24 VAC, does.
- **Frost setpoint**:
  - default 5 °C;
  - changed only by an admin or the installer, never a guest;
  - never below the backstop's on-threshold upper tolerance + 1 °C (lead
    ruling; currently 5 °C, pending power5);
  - enforced on the device and in the API (§2.6, §7.3).
- **Roles** (§2.7): user (guest), admin (household: a device admin PIN, plus
  HA admin users) and installer (a separate PIN).
- **Home Assistant**: a HACS custom integration with local push over a
  WebSocket, **no MQTT** (§7). It adds offline and cold-room alerts on the
  integration side (§7.5).
- Kept from the first v8 draft (81aeb75, power4 alignment):
  - A21 `combined_into` with group acknowledge, and `outage_s` retired
    (§2.9);
  - the `brownout` power state (§2.4);
  - Q-C2 (A72 after more than 3 short dips in 24 h).

  The latter two rest on pa v4.3's AC-loss detector and are re-checked
  against power5.
- UX-visible changes are listed in §10.

Earlier revisions (v1–v7 and the power4 draft) are in git history. Their
rulings that still apply are cited where they are used.

Inputs (`docs/gate1` @ 7d15069):

- [requirements](requirements.md);
- [architecture v3.2](architecture.md);
- [UX v6](ux-direction.md);
- [bench plan v5](bench-plan.md);
- [power-architecture v4.3](power-architecture.md). Its switch, read-back,
  latch, timing and adapter content is superseded by the power5 rework; its
  fault-matrix row IDs are kept as placeholders.

Tags:

- **[proposal]**: firmware's starting value with its rationale, not a fact.
- **[req]**: `requirements.md`.
- **[pa §n]**: power-architecture v4.3, section n.
- **[pending power5]**: hardware facts to be re-keyed to power5.
- **[derived]**: calculated here, with the working shown.
- **[open]**: listed in §10.
- **Mn**: a power-architecture fault-matrix row. The IDs are stable;
  power5 may add rows.

"Call" or "demand" means that the thermostat commanded its output.
Read-back shows the state of the thermostat's own relay contact. No state in
this document claims that a furnace, condenser, blower, pump or plant is
running.

---

## 0. Scope

In scope: firmware control behaviour, the shared state map, the scheduler and
resource envelope, fault responses, the dew-point backstop, the firmware side
of the hardware frost backstop, BLE, the Home Assistant contract and tests.

Owned elsewhere and only referenced here:

- **hw-electronics:**
  - the power architecture (C direct, hold-up);
  - the relay outputs and their read-back;
  - the enable chain and the hardware interlock;
  - the watchdog;
  - the hardware frost backstop circuit;
  - the fault matrix.

  Firmware's needs are listed as **HD-n** (§9.1); what waits for power5 is
  in §5.6.
- **hw-ux:** words and layout. This spec defines signals and reason codes.
- **hw-lead / Stefan:** site facts, household policies and site holds.

Not assumed:

- That all outputs off is a safe *thermal* state. It is the safe
  *electrical* state. The hardware frost backstop (§2.10) and the
  integration's monitoring (§7.5) exist for that reason. Sun Peaks
  installation waits until the backstop passes its bench tests and the
  monitoring alerts are in place [req].
- That Wi-Fi, HA or the cloud is present. No control function depends on
  them.

---

---

## 1. Firmware structure and scheduler

### 1.1 Layers

```
 sensors ─► [L1 Sensing & selection] ─► T_ctrl, RH, ages, quality
 mode/SP ─► [L2 Demand controller] (replaceable; §8) ─► desired demand + reason
            [L3 Supervisor] state map (§2), timers, prerequisites, frost,
                            dew-point, fault responses (§5)
            [L4 Output driver] logical channels → relays,
                               REQ/ARM pins, read-back evaluation, WDI

 outside firmware: [hardware frost backstop] ─► W1 via the interlock (§2.10)
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or prerequisite, and add heat
  demand only for the frost floor (§3.6).
- L1–L3 work on **logical channels** W1, Y1 and G. Only L4 maps them to the
  relays (one per channel in v1 [pending power5]), which keeps the v2 adapter
  open (§2.8).
- The **hardware frost backstop** is outside L1–L4. Firmware only reads its
  status (§2.10); no layer can command or inhibit it.
- Timers use the monotonic `esp_timer` clock, never wall time. Wall time
  (SNTP only; there is no RTC) is used for display, logs, HA command freshness
  and the optional night setback, and each of those has a defined
  time-unknown behaviour (§2.9).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler

This reconciles the 1 s control tick, the hardware watchdog window and the
10 s sensor/control work (delta finding 15).

> **[pending power5]** The watchdog part, its window and WDI waveform, the
> status-chain signal names and the latch strobes below are aligned to
> power-architecture v4.3 (MOSFET switches). The relay redesign (power5)
> may change them (§5.6, P5-4). The structure (fast tick, full tick, flash
> slot, no peripheral route to safety pins) stays.

| Activity | Period / trigger | Work | Gates WDI? |
|---|---|---|---|
| **Fast tick** | every **1.0 s**; the timer is re-anchored to the previous WDI falling edge | Check ARM and REQ pin state against the L3 command. Read the status register chain [pa §5.7] and check its integrity bits (fixed 1 / fixed 0; mismatch → `F_READBACK_HW`). Latches are only read here; they are cleared only by their strobes under their hardware gates (§5.3). Read `BACKSTOP_CALL` and `BACKSTOP_TRIPPED` (§2.10). AC_FAIL / V_AC and PF / V_bus cross-checks (§2.4). Run one timer step. Check that the last full tick is ≤ 12 s old. Then emit one WDI pulse (contract below). | Yes, last step |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation (sensor values and ages), L2 demand, L3 supervisor, L4 command, state-map publish to UI/HA queues | The fast tick refuses to kick if no full tick has run for > 12 s |
| Event ticks | sensor reading, user or HA command, hardware-trip IRQ, AC_FAIL/PF IRQ, power-state change, BLE result | Full tick at the next fast tick (≤ 1 s); a trip or AC_FAIL/PF IRQ is timestamped in its ISR and handled at once (§2.4) | — |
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
  route reaches WDI, ARM, REQ, TEST, RUN_HOLD, CHG_INH, CLR_BLK, CLR_YPF or
  BLK_TEST [pa §5.2, §5.3, §5.7; names pending power5]. The same check
  confirms that **no firmware route can inhibit the frost backstop**, and that
  any backstop test injection is cause-only (§2.10).
- **No ISR touches an output pin.** The AC_FAIL/PF and trip ISRs only
  timestamp and flag; AC loss drops Y in hardware (R11, §2.4).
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

| Signal | Values | Set by |
|---|---|---|
| `profile` | `direct`, `demand` | installer |
| `delivery` | `forced_air`, `radiant` | installer |
| `power_source` | `c_direct` in v1 (bench: `dc_injected`); must match the hardware power-path strap [pending power5]; `c_adapter` reserved for v2 (§2.8) | installer + hardware |
| `terminals` | set ⊆ {W1, Y1, G} | installer |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` only if G is configured) | user, HA |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | §2.4 (`dc_injected`, `c_ok`, `ride_through`, `brownout`, `shutdown`, `dark`) | power manager |
| `holdup` | `charging`, `ready`, `hot`, `degraded`, `disabled` (§2.4) | power manager |
| `ac` | `ok`, `low`, `absent`, `unknown` (§2.3, §2.4) | L4 |
| `time` | `unknown`, `synced` (§2.9) | time service |
| `frost` | `disabled`, `armed`, `active`, with `setpoint` (°C) and the floor (§2.6); changed only by an admin or the installer | L3 |
| `frost_backstop` | `armed`, `calling`, `blocked`, `no_power`, `fault`, `unknown` (§2.10) | L4 (read-only from hardware) |
| `call[ch]` for each configured logical ch | §2.2 | L3 + L4 |
| `out[ch]` | §2.3 | L4 |
| `hold[ch]` | `{kind ∈ timer, condition, none; reason; remaining_s?}` | L3 |
| `source` | `{id, value, age_s, state ∈ fresh, stale, fallback, none}` | L1 |
| `ota` | §2.5 | OTA manager |
| `alerts[]` | §5.4 | L3 |
| `ha_link` | §7.3 | HA API session |
| `last_change` | `{origin ∈ local, ha, frost, schedule, installer; role ∈ user, admin, installer; ha_user_id?; at}` | L3 |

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
`R_BACKSTOP`) has no `remaining_s`. The only time it may carry is the secondary "longest
remaining timer" above, which the UI shows in detail only (UX §8.2). In
particular `R_LOW_AC` never has a countdown: its end depends on the supply
(UX §8.9 item 4).

**`R_NOT_READY` is never the only signal for safe mode or setup** (UX §8.9
item 9, lead-confirmed). `control = safe_mode` and `control = commissioning`
are published as `control` (§2.1) and are what the UI and HA render; the
per-channel `R_NOT_READY` that they also cause is secondary. On its own,
`R_NOT_READY` means only "boot self-test not yet passed / ARM not yet set"
(UX: "starting up").

### 2.3 Output confidence: switched channels (W1, Y1, G)

> **[pending power5]** The read-back signals, times and fault signatures in
> this section are power-architecture v4.3's MOSFET design. v1 uses relays
> (requirements F10), so power5 will redefine them (P5-1, P5-2). These
> things stay: the `out[ch]` values and their meaning; `on_confirmed` means
> "the switch conducts and AC is present", not "the equipment runs"; the
> device-level `ac`; the per-channel versus all-channel scopes; and the rule
> that an absent channel never looks like a fault. Relays add a **`welded`**
> kind (contact fails to open; E12–E14 kind `welded`; scope as a W1/master
> short when it is W1 [pending power5]).
>
> **W1 conducting while `BACKSTOP_CALL` = 1 is not a fault** (§2.10).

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
| off, PCT | CS_x seen **and** TS_x seen | `open` | **M16** `F_OPEN_x`: BLOCK_x, **this channel only** | "<Channel> not connected" (E12–E14) |
| off, PCT | MS not seen, CS seen | all `faulted` | **M5b** `F_MASTER_SHORT`: ARM refused, **all blocked**, firmware frost and the hardware backstop included | E10 |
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

v1 has one power mode, **C direct**, plus the bench mode (requirements F7;
the adapter is v2, §2.8).

> **[pending power5]** The detectors, latches, thresholds, hold-up cell and
> times below are power-architecture v4.3's. power5 (relays, backstop) may
> change any of them (P5-5, P5-6). The rules stay: Y stops at once on AC
> loss; min-off runs from the latched event time; `T_C_LOST` 1.0 s;
> shutdown order Y → W1 → G; the 5 s publish time-box; the publish never
> extends a call. **The hardware frost backstop also has no power once
> 24 VAC is lost** (`frost_backstop = no_power` in `brownout` and
> `shutdown`, §2.10).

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
| `c_ok` | `power_source` setting equals the MODE link (M12), AC_FAIL clear, `ac ∈ {ok, low}` | Normal (`ac = low`: no new calls) | Normal | "Powered by C wire" |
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

1. Hardware has already dropped EN_YA and set GAP.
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

Response:

1. **Y is already stopped**: `gap` and `pf` in hardware (EN_YA); `trip` by
   the ARM clear. The control task records a **protective stop of Y1**
   (min-run ignored) at its next fast tick.
2. `Y_MIN_OFF` (direct) or `D_MIN_OFF` (demand) **restarts from the event
   timestamp `t`** (taken in the IRQ, or the latch time), never from the later processing
   time. If Y1 was already off, a running min-off is extended to
   `t + min-off` if that is later.
3. `ac_gap` is logged with its source. `pf` keeps its existing alert path
   (A21 / E25) and `trip` raises A72 (`F_AC_INTERRUPT`, AUTO ≤ 3 per 24 h).
   `gap` events that recover within `T_C_LOST` are **expected
   operation** and are logged only; **A72 is raised after more than 3 short
   24 V dips in 24 h of op_time** (lead ruling Q-C2, closed).
4. W1 and G are not stopped by a `gap` event (the furnace board owns its
   own sequencing; the fan has no lockout). They stop only at `T_C_LOST` or
   when the hold timer trips.

**Re-pick residual.** None at the thermostat: GAP holds EN_YA off in
hardware [pending power5: the relay design must keep this property, P5-5].

**Below the detection floor.** A notch < 2.7 ms is indistinguishable from a
zero crossing and is assumed not to drop a coil [pa §3.5 assumption; bench P3
notch tests must show **no coil dropout without GAP**, otherwise the design
fails]. A sag that stays above 16.5 VAC is assumed to release nothing (bench
P3: the FX coils' hot must-release ≤ 16.0 VAC). A contactor's own inrush sag
that trips AC_FAIL stops the call it started (fail-off; bench P3 measures it,
and any change to V_LOW returns to review). Repeated dips each restart
min-off; `Y_CYCLES` counts only commanded starts.

**Deadline (lead ruling on F17).** The requirement is **≤ 2.0 s from loss of
24 VAC at the thermostat input to de-energised load terminals**. v4.3's
designed worst case was **1.614 s** [pa §3.5]: Y ≤ 13.9 ms; W1 and G
≤ 1.614 s through the hold timer. The normal path (firmware `T_C_LOST` plus
the ordered off) is ≈ 1.11 s. Relays add their release time [pending power5]. Firmware adds at most **0.1 s** from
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
| 1 | Calls off in order **Y1, then W1, then G** (each REQ low, then ARM clear). | ≤ 0.1 s |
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
  (1.0 s) in firmware and ≤ 1.614 s in hardware [pa §3.5; pending power5].
- The hardware frost backstop has no power either; it resumes with 24 VAC.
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
  re-arm sequence running); **the frost backstop not calling** (a restart
  while it calls is harmless to W1, but a calling backstop means the room is
  near freezing, and that is no time to update [proposal]). A demand that is
  only waiting on a timer or a hold therefore defers the restart, including
  a cooling demand `HELD (R_BACKSTOP)`. The v7 exceptions for
  `R_ADAPTER_CHECK` / `R_RECHECK` holds went with the adapter (§2.8).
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
Setpoints, including `FROST_SP`, are stored in °C. They are shown in the
device unit, converted (round half up) for display only: whole °F (1 °F
step) or a 0.5 °C step. This answers UX §8.8 concern 5.

**Frost settings** are `frost_enabled` and `FROST_SP`.

- **Default:** enabled, `FROST_SP` = **5.0 °C** (shown as 41 °F) at both
  sites (requirements F9).
- **Who may change them:** only an **admin** or the **installer** (§2.7
  roles; requirements F9). A user (guest) cannot change or disable frost
  protection, on the device or from HA.
- **Floor** (lead ruling). The **floor** is
  `FROST_SP_MIN = BACKSTOP_ON_MAX + 1.0 °C`, where `BACKSTOP_ON_MAX` is the
  upper tolerance of the hardware backstop's on-threshold (§2.10).
  `BACKSTOP_ON_MAX` is a board-revision constant from power5; it is 4.0 °C
  for now, so the floor is **5.0 °C**.
  - The firmware frost floor therefore always acts before the backstop
    does, and the backstop stays a backstop.
  - The upper limit is 12 °C [proposal].
  - The device refuses a value below the floor: it is not clamped, and the
    UI greys out the steps below it. The API rejects it with
    `rejected_below_floor` (§7.3).
- **Boot check.** If the persisted `FROST_SP` is below the floor at boot
  (for example after a board-revision change raised the floor), firmware
  uses the floor and raises info alert A65 ("Frost setpoint raised to the
  minimum"). The stored value is rewritten only when an admin or the
  installer confirms it.
- **Disabling** (admin or installer) turns off the **firmware** frost floor
  only. The hardware backstop cannot be disabled by firmware, a setting or
  HA (§2.10). The UI says so when frost is disabled.

| Situation | Firmware heat calls | Cool/fan calls | Hardware backstop (§2.10) | Shown |
|---|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | armed | "Off" (frost off, backstop still armed) |
| `mode = off`, frost `armed` | Only if the frost floor triggers (§3.6) | none | armed | "Off · frost protection 5 °C" (or "41 °F") |
| `mode = off`, frost `active` | W1 `CALLING` with reason `R_FROST` | none | armed | "Off · calling for heat (frost protection)" + alert A60 |
| `mode = cool` or `fan`, frost `active` | W1 per §3.6 (cooling ends first) | Cooling `HELD` with `R_FROST`; G stays on in fan mode | armed | as above |
| `control = safe_mode` | **none** (firmware frost included) | none | **armed; calls W1 if the room falls below its threshold** | Alert E21; "Thermostat stopped · frost backstop still armed" |
| A latched fault whose scope blocks all channels (§5.3) | none (firmware frost included) | none | armed, **except** a W1 short or a master fault (M5 on W1 or unattributed, M5b, M6 on W1) [pending power5] | the fault's E-code, with the backstop state |
| `power = brownout` (24 V too low, device up) | none, until recovery (§2.4) | none | no 24 V: cannot act | A73 kind `brownout` |
| `power` ∈ {`shutdown`, `dark`} | none | none | no 24 V: cannot act | A21, or dark |

- **Safe mode stays all-off for firmware** (Q-F3 closed). There is no
  firmware frost-only path. The hardware backstop is outside firmware and
  continues.
- The frost floor and the backstop are supplements to the site's own
  protection; neither is a guarantee (§5.7).

**HA representation of frost while Off** (decided; UX §8.8 concern 4).
`hvac_mode` stays `off`, because that is the user's choice, and HA must not be
able to "restore" heat from it. `hvac_action` is `heating` while the firmware
frost call or the backstop is calling. Two things make this legible:

1. The climate attribute `call_reason` (`demand`, `frost` or `backstop`) is
   **mandatory** whenever `hvac_action` is not `off` or `idle`.
2. Dedicated binary sensors, with device class `heat`, exist on every profile
   with a heat output, so dashboards never have to read attributes:
   - `binary_sensor.<name>_frost_protection_active`;
   - `binary_sensor.<name>_frost_backstop_calling`.

Reporting mode `heat` was rejected. It misstates the user's setting, and an
HA restore-state or scene could write it back as a real mode change.
Rendering on the default HA thermostat card is tested in §9.2 group 13 and
§9.3.

### 2.7 Roles, configuration and commissioning

**Roles** (lead ruling; these three names are the only role names used):

| Role | How | May change |
|---|---|---|
| **User** (guest) | No PIN | Mode, setpoint, fan (if G), and acknowledging ACK-class alerts on the device (§5.3) |
| **Admin** (household) | Device **admin PIN**; in HA, **HA admin users** (§7.3) | Everything a user can, plus frost settings (§2.6), night setback, display and lock options, HA pairing, and the "HA may acknowledge" switch |
| **Installer** | Separate **installer PIN** on the device only | Wiring and commissioning: profile, terminals, delivery type, `power_source`, units, the dew-point configuration, re-arm of INSTALLER-class faults. Frost settings too. |

- Frost settings need admin **or** installer. Wiring and commissioning
  settings need the installer.
- Every change records its role and origin (`last_change`, §2.1).
- HA can never act as the installer.
- An admin PIN session and an installer PIN session time out separately
  (UX owns the times).
- Neither PIN is ever sent over the API or logged.

Validation:

- The direct profile needs at least one of W1/Y1.
- The demand profile rejects G.
- `power_source` is `c_direct` (or `dc_injected` on the bench). It must
  equal the hardware power-path strap [pending power5; v4.3's MODE link,
  M12].
- The PCT commissioning check (§2.3) must pass for each configured channel
  [pending power5: the relay read-back defines the check].

**Equipment observation check** (direct profile; **recommended, not
required** in v1 [proposal; Q-C3]). The commissioning screen drives `fan`,
then cooling, then W1 heat, one at a time. An observer at the equipment
confirms "blower only", "condenser + blower" and "furnace, no condenser".

- **Evidence per step:** the thermostat's own read-back `on_confirmed` **and**
  the observer. This catches swapped W/Y conductors and a G wire that is not
  the blower.
- The rules kept from v6/v7 (lead rulings F21; UX v5 §8.9 item 3):
  - **Step durations:** 5 / 10 / 10 min defaults, installer-editable.
  - **Good result:** the step ends at its duration or when the installer
    records it, never before min-run, and then ends like a normal call.
  - **Protective abort:** any of the following ends the step **at once as a
    protective stop**:
    - Stop;
    - an unexpected observation;
    - missing read-back evidence;
    - any output fault;
    - leaving the step.

    Min-run is ignored and there is no fan overrun after an unexpected
    result. Min-off and `CHANGEOVER` start at the stop.
  - **"Leaving the step"** means only an explicit navigation away (Back,
    Home, settings exit) or the installer PIN session ending. The step
    screen keeps the session alive. A display timeout, dimming, night cap,
    alert overlay or network event is not leaving.
  - **Record:** the result and evidence per step, installer, and date. While
    `time = unknown` the date is `(boot_no, op_time)` + `date_pending`,
    restamped on sync (UX v3 §8.9 item 8).
- **Authority:** running this check on live equipment is physical work. It
  needs Stefan's authorization for the identified site, revision and
  equipment (hardware-design gates). The spec defines behaviour only.

**Configuration change.** A change to the profile, terminals,
`power_source`, the strap reading or the board revision returns the device to
`control = commissioning`. A boot-time mismatch does the same.

- ARM is clear while in commissioning, except for the single commanded
  output of an observation step.
- **The hardware backstop continues in commissioning** (§2.10).
- **A60 (room cold) is never suppressed** by commissioning (lead ruling on UX
  v5 §8.9 item 4, kept).
- Leaving commissioning applies the boot rules (full lockout, §3.8).
- The v7 void split (adapter side versus W1 side) is gone with the adapter.
- Commissioning steps obey the same timers as normal calls (`Y_MIN_OFF`,
  `CHANGEOVER`); the screen shows the countdown.

### 2.8 Furnace adapter: v2 (deferred)

The furnace adapter is **deferred to v2** (requirements F7, Stefan
2026-12-10). In v2 it would create C at the furnace from a 4-wire
R/W/Y/G run and carry Y and G on one conductor. v1 firmware has no adapter
mode, no `c_adapter` power source, no YG line, no FB1 feedback and no adapter
commissioning.

So that v2 is not precluded:

- L1–L3 work on logical channels (§1.1). Only L4 maps them to outputs.
- The state map keeps `power_source` as an enum, and `capabilities` (§7.2)
  can grow an `adapter` entry.
- The alert codes A74–A76 and E24, the reasons `R_ADAPTER_CHECK` and
  `R_RECHECK`, and the matrix rows M15, M19 and M20 stay **reserved** for v2.

The v2 design (encoding, feedback, confirmation semantics, interlock and
commissioning) restarts from power-architecture v4.3 §6 and the v7 spec in
git history, and needs its own review.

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

### 2.10 Hardware frost backstop (firmware side)

Requirements (Freeze resilience): each thermostat has a **hardware** circuit,
with its own temperature sensor, that calls W1 when the room falls below
about 4 °C and releases with hysteresis. It:

- works with the MCU, firmware, display or Wi-Fi dead or hung;
- never closes Y;
- goes through the hardware heat/cool interlock;
- does not survive loss of 24 VAC or a failed W1 path;
- is blocked by a detected W1 short.

The circuit, its thresholds and its status signals are hw-electronics'
(**pending power5**). This section defines only what firmware does with it.

**What firmware cannot do (a design rule, checked at build time):**

- No GPIO, peripheral route or configuration value can **disable, inhibit,
  bias or delay** the backstop. Firmware has no "backstop off", "test
  override" or calibration write.
- If power5 provides a test injection, it may only **cause** a backstop call
  (to prove it on the bench). It can never suppress one. The same build-time
  route check as WDI and ARM (§1.2) covers it.
- Safe mode, ARM clear, commissioning, OTA, a firmware hang and every
  all-off E fault leave the backstop armed. It is stopped only by:
  - a **detected W1 short or master fault** (hardware blocks it; firmware's
    M5 on W1 or unattributed, M5b, M6 on W1 [pending power5]);
  - **loss of 24 VAC** (`brownout`, `shutdown`, `dark`).

**Inputs from hardware [pending power5, HD-13]:**

| Signal | Kind | Use |
|---|---|---|
| `BACKSTOP_CALL` | live status bit, read every fast tick (§1.2) | Backstop is calling W1 now |
| `BACKSTOP_TRIPPED` | set-dominant latch, readable at boot, cleared by a firmware strobe under a hardware gate (no call active) | The backstop called at some time since the last clear, including while firmware was not running |
| Backstop sensor fault (if power5 provides it) | status bit | Backstop cannot act |

**State `frost_backstop`** (in the state map, §2.1):

| Value | Condition | Shown (device and HA) |
|---|---|---|
| `armed` | 24 VAC present, `BACKSTOP_CALL` = 0, no blocking fault, sensor OK | "Frost backstop armed" (detail screens only) |
| `calling` | `BACKSTOP_CALL` = 1 | **"Frost backstop calling for heat"**, on the main screen in every `control` state, safe mode included |
| `blocked` | A W1 short or master fault is latched (above) | With the fault's E-code: "Frost backstop blocked" |
| `no_power` | `power` ∈ {`brownout`, `shutdown`} | With A73/A21 |
| `fault` | Backstop sensor fault (if exposed) | A64 |
| `unknown` | Status chain unreadable (`F_READBACK_HW`) | E16 |

**Firmware behaviour while `calling`:**

- **W1 is energised by the backstop.** Read-back shows W1 conducting without a
  firmware command. Hardware must exclude a backstop call from the
  uncommanded-conduction trip (M6), and firmware likewise does not raise M6
  or `F_STUCK_ON_W1` for W1 while `BACKSTOP_CALL` = 1 [HD-13]. W1 conducting
  with neither firmware nor `BACKSTOP_CALL` remains M6.
- **Cooling stops and is held.** A Y1 call gets a protective stop (min-run
  ignored). Y1 is `HELD (R_BACKSTOP)`, a condition with no time, until
  `BACKSTOP_CALL` clears. Then W1's min-off and `CHANGEOVER` run from the
  release time. The hardware interlock enforces this anyway; firmware keeps
  its state honest.
- **G is not driven by the backstop.** A firmware fan-only call continues.
  Fan-with-heat is firmware's job and follows the configuration as for any
  W1 call (if firmware is running).
- **Firmware's own W1 call is independent.** If the firmware frost floor (set
  above the backstop, §2.6) is already calling, both energise W1, which is
  harmless. `call[W1]` shows firmware's call. The backstop is shown
  separately, never as `call[W1]`.
- **Alert A62** ("Frost backstop called for heat"):
  - Raised on the `calling` edge (degraded class, persisted, sent to HA).
  - Stays raised after the call ends until acknowledged (ACK by user, admin
    or installer), because it means firmware's frost floor did not keep the
    room warm.
  - Logged with the start, the end and the minimum T_ctrl seen.
- **Trip record after the fact.** At boot (§5.5), and at every fast tick
  while firmware runs, firmware reads `BACKSTOP_TRIPPED`. If it is set and no
  A62 covers it (the backstop called while firmware was dead, hung or
  rebooting), firmware raises **A62 kind `after_the_fact`** with:
  - when it was found;
  - the outage bound, if any (§2.9);
  - "time of call unknown".

  It then strobes the clear. A latch that will not clear while
  `BACKSTOP_CALL` = 0 raises `F_READBACK_HW`.
- **A60** (room cold) is raised as usual. The backstop calling never
  suppresses it.

**Plausibility (warning only)** [proposal; thresholds tuned on site]:
`BACKSTOP_CALL` = 1 while every valid temperature source reads ≥ 10 °C for
10 min raises A64 kind `implausible` (service). Firmware takes no action
against the backstop (it cannot). A backstop that never calls cannot be
detected by firmware in service; only a bench test (§9.3) or a periodic
field test (Q-F6) shows it.

**HA** (§7.4):

- `binary_sensor.<name>_frost_backstop_calling` (device class `heat`);
- an enum sensor for `frost_backstop`;
- A62 and A64 as alerts with report levels;
- `call_reason = backstop` on the climate entity.

The integration's own offline alert (§7.5) covers the case where the
thermostat is dead and only the backstop is running.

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
that gives C direct (Stefan, 2026-12-10; to be confirmed on site). v1 needs a
real C conductor (requirements F7); if there is none, Mercer Island waits for
the v2 adapter (§2.8) or a new cable run.

Each relay start counts towards its rated electrical life (requirements
F10). Firmware keeps a persisted **operation counter per relay** and shows
it in diagnostics. It sets no limit; a service warning threshold, if any,
comes with the relay choice [pending power5, P5-9]. The protection timers below already bound the
start rate.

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
   with GAP, the PF comparator with `Y_PF`, the hold timer, the W1/Y1
   interlock (≤ 30 ms overlap at any terminal [req]), PCT/PERMIT, mismatch
   trips and BLOCK latches (M1–M12, M16) [pa §5.8; pending power5 for the
   relay versions]. **The hardware frost backstop** sits alongside these,
   outside firmware precedence: nothing at levels 2–9 can stop it, and it
   can only call W1 through the interlock (§2.10).
2. `power` ∈ {`ride_through` (Y1 only), `brownout`, `shutdown`} → §2.4.
3. `control = safe_mode` → all off (§5.1).
4. Latched faults → off with the scope of §5.3 (all channels, or one
   channel).
5. Protective conditions → immediate stop, min-run ignored:
   - the frost backstop calling (Y1 only, `R_BACKSTOP`, §2.10);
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
| **Direct + G configured: G `on_confirmed` for ≥ 1 s** (relay read-back) | — | ✓ | — | sequence | `R_FAN_FIRST` (transient) |
| Frost backstop not calling (`BACKSTOP_CALL` = 0, §2.10) | — | ✓ | — | condition | `R_BACKSTOP` |

The v1 row "energy admission for cooling" is removed.

**G then Y1 sequence (direct, G configured):**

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
- The **firmware** frost floor never acts in safe mode, `shutdown`, or with
  a latched fault whose scope blocks all channels (§5.3), **including a
  master short (M5b; lead ruling Q-M2b: block all and alert)**. It also
  cannot act if W1 itself is blocked (M7/M16 on W1). An open or
  non-responding **Y1 or G** blocks only that channel, so at Sun Peaks an
  open Y1 input never blocks frost heat on W1 (Q-M2 closed).
- These are limits of the firmware floor only. **The hardware backstop
  (§2.10) continues in all of those states**, except a detected W1 short or
  master fault (M5 on W1 or unattributed, M5b, W1 `welded` [pending power5])
  and loss of 24 VAC. An open W1 (M16) leaves nothing for it to drive.
- Only an admin or the installer can disable the firmware floor (§2.6); the
  backstop cannot be disabled.

### 3.7 (removed) Steal-mode cooling admission

Removed by the scope change: no store-powered cooling, no T_max, no
`R_POLICY_UNSET`, no `R_CHARGING`. Q-P1 is withdrawn.

### 3.8 Reboot and power-loss recovery

- Outputs are off in hardware during reset and boot. Nothing is requested
  before `BOOT_HOLD` and the boot self-test (§5.5). The hardware frost
  backstop is unaffected by reset and boot; firmware reads its latch at boot
  and reports any call it missed (A62 `after_the_fact`, §2.10).
- Every boot counts as "every channel just stopped". All min-off and
  changeover timers start at boot [pa §5.5: every re-arm applies the min-off
  timers]. No persisted timestamp may shorten a lockout. There is no RTC (lead
  ruling), and wall time is unknown at boot (§2.9).
- Persisted state: mode, setpoints, source selection, alerts (§5.4), reset
  reasons, power history (for A21, with the last known wall time), boot
  counter, op_time (§2.9), cycle counters, latched faults with their scope,
  re-arm counts, the hold-up capacitance estimate, the relay operation
  counters, frost settings, the commissioning record and the backstop call
  log (A62 records).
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

**[pending power5]** The fault matrix is hw-electronics'. power-architecture
v4.3 defined rows M1–M20 for MOSFET switches and the adapter. With relays
(requirements F10) and the adapter in v2, power5 will redefine:

- detection (contact read-back instead of polarity-resolved SEEN±);
- trip timing and the latches;
- the attribution bits;
- the boot tests.

It will also add weld detection. Until then this section keeps v4.3's **row
IDs** as placeholders, and firmware's responses, scopes, re-arm classes and
alert codes, which carry over. The adapter rows M15, M19 and M20 are reserved
for v2. M13 stays retired.

### 5.1 Three classes

| Class | Rule |
|---|---|
| **Control untrustworthy** → `safe_mode` or "all blocked" | Every firmware call off, firmware frost included. Persistent alert. Re-arm per §5.3. **The hardware frost backstop continues** unless the fault is a W1 short or master fault, or 24 VAC is lost (§2.10). |
| **Channel fault** | That channel is `FAULTED`; the others continue (scope table §5.3). |
| **Inputs or network degraded** | Keep controlling on the best valid source. Frost stays armed. Actionable alerts. |

### 5.2 Firmware response per matrix row

- "HW" is the independent hardware path. "FW" is firmware's response. FW is
  always a second path, never the only containment, except where the matrix
  itself names firmware.
- Firmware's own ARM clear, when it sees a condition first, happens within
  one fast tick.
- "Scope" is the latched block after the post-trip PCT (§5.3).
- HW containment and timing cells quote pa v4.3 and are **[pending power5]**.

| Row | Fault | HW containment [pa v4.3; pending power5] | FW detection | FW response | Scope | Re-arm | Alert |
|---|---|---|---|---|---|---|---|
| M1 | MCU hang, wrong task feeding, extra or missing WDI edges | Window watchdog → ARM cleared | Next boot: reset reason | Boot rules; counts towards the reboot loop (§3.8) | all (backstop continues) | AUTO after reboot and self-test | A50 if looping |
| M2 | V_SYS brown-out / POR / empty cell | Rail supervisor turns every output driver off | Next boot: reset reason and power history | Boot rules (`power = dark` while it lasts) | all | AUTO | A21 if AC loss preceded it |
| M3 | Input power failing (C or R loss, gap, deep sag) | AC-loss detector drops Y at once and sets GAP; hold timer clears ARM; ≤ 2.0 s to de-energised terminals [req] | AC-loss and PF IRQ; V_AC and V_bus ADC | §2.4: Y1 stopped in hardware; `T_C_LOST` = 1.0 s → `brownout` or `shutdown`, Y → W1 → G. A gap < 1.0 s gives `ac_gap` (F17): Y1 min-off restarted from the time GAP was set. | all (while 24 VAC is lost; the backstop has no power either) | AUTO when AC has been back ≥ 1 s and V_AC ≥ 19.2 VAC, then the boot rules | A21 (shutdown); A73 kind `brownout`; A72 (> 3 short dips in 24 h) |
| M3 (`F_PF_HW`) | Detector cross-checks disagree for ≥ 1 s, or the boot proof test P7 fails on timing | — | Every full tick; boot | ARM refused | all (backstop continues) | **ACK** (re-runs P7 and the cross-check); **INSTALLER** after 3 occurrences in 7 days of op_time (lead ruling R3) | E25 |
| M4 | Primary heat/cool interlock fails | Independent arbiter holds both final enables low. ≤ 30 ms overlap at any terminal is the claim until bench T-F3 [req] | Fault register | `F_INTERLOCK`; `safe_mode` | all (backstop continues: it never closes Y) | INSTALLER | E11 |
| M5 | Output shorted or **contact welded** before a call | PCT denies PERMIT: zero call | PCT signature [pending power5] | `F_STUCK_ON` (channel not identified) or `F_STUCK_ON_x` kind `welded` (identified) | **all**. Backstop: blocked if the short or weld is on W1 or not attributable [pending power5] | ACK + PCT pass; a 2nd within 24 h (op_time) → INSTALLER | E26, or E12–E14 kind `welded` |
| M5b | Master switch shorted or welded | PCT | PCT signature | `F_MASTER_SHORT`; ARM refused | **all, backstop included** (lead ruling Q-M2b; requirements) | INSTALLER | E10 |
| M6 | Uncommanded conduction during another call | Mismatch trip, ARM cleared | Attribution [pending power5]; then a post-trip PCT. W1 conducting while `BACKSTOP_CALL` = 1 is **not** M6 (§2.10). | Short signature at the post-trip PCT → **M5 (all)**. Healthy PCT and one channel → `F_STUCK_ON_x` (intermittent). Two or more channels, or GAP set → `F_AC_INTERRUPT` and the `ac_gap` rule (§2.4). Attribution never unblocks anything by itself. | `F_STUCK_ON_x` on W1 or Y1: **all** (backstop blocked if on W1). On G, intermittent with a healthy PCT: **G only**. | `F_STUCK_ON_x`: ACK (2nd in 24 h → INSTALLER). `F_AC_INTERRUPT`: AUTO ≤ 3 per 24 h, then ACK | E12–E14 (kind `short`) / A72 |
| M7 | Commanded output not conducting (open contact, failed coil drive) | Channel block, no ARM clear | Read-back [pending power5] | `F_NO_RESPONSE_x` | **that channel only** | ACK | E12–E14 (kind `no_response`) |
| M8 | Overcurrent: terminal short, transformer fault | Bus current trip | Fault register | `F_OVERCURRENT`; `safe_mode` | all (backstop per power5) | INSTALLER | E17 |
| M9 | Output-block overtemperature | Comparator trip | Fault register | `F_OVERTEMP` | all | ACK when cooled | E18 |
| M10 | Break-before-make (dead-time) timer short | — (FW self-test; no latch, no ARM clear) | Boot and daily self-test, with no call | ARM refused; `safe_mode` | all (backstop continues) | INSTALLER | E19 |
| M11 | Watchdog stuck "OK" | — | Boot self-test (deliberately late kick) | ARM refused; `safe_mode` | all | INSTALLER | E15 |
| M12 | PRESENT or power-path strap readback ≠ configuration | — | Every fast tick | `safe_mode` | all | INSTALLER | E23 |
| M14 | Surge protector open | none in service | — | latent; bench | — | — | — |
| M16 | Open load (terminal not connected, input > ~1 MΩ) | PCT: output never closes | PCT signature | `F_OPEN_x`; channel blocked | **that channel only**; W1 and frost remain if W1 is healthy | ACK + PCT pass | E12–E14 (kind `open`) |
| M17 | Hold-up warning: charging too long, cell hot or NTC fault, low capacitance (calibrated). Never for normal charging. | — | V_SUP, cell NTC, C_est (§2.4) | `F_HOLDUP_DEGRADED`; charging inhibited while hot | none | AUTO when cleared | A23 |
| M18 | Hold-up cell overvoltage | OV cut-off, latched | Status register | `F_HOLDUP_OV`; hold-up disabled | none | INSTALLER (service) | A24 |

Firmware-only rows (not matrix rows):

| Fault | Detection | Response | Scope | Re-arm | Alert |
|---|---|---|---|---|---|
| `F_READBACK_HW` | `T_SETTLE_MAX` exceeded; clamp self-test; "nothing seen" while powered from C; status-chain integrity; boot latch test; a latch that will not clear (including `BACKSTOP_TRIPPED`) | Latched | all (backstop continues; its state shows `unknown`) | INSTALLER | E16 |
| Commissioning failure | PCT "nothing seen" with R–C present; observation check failed (if run, §2.7) | ARM refused | all (backstop continues) | INSTALLER | E22 |
| `F_G_OPEN` | G faults or stops being confirmed during cooling | Protective stop of Y1 (min-run ignored) | Y1 (G per its own row) | AUTO when G is confirmed again; > 2 in 24 h → ACK | E14 |
| `ac = low` | V_AC < 18.7 VAC measured; release > 19.2 VAC (§2.3) | New calls refused; running calls continue | none | AUTO | A73 |
| Backstop calling | `BACKSTOP_CALL` = 1 (§2.10) | Y1 protective stop, `HELD (R_BACKSTOP)` | Y1 | AUTO on release | A62 |
| Backstop called while firmware was not running | `BACKSTOP_TRIPPED` set at boot or tick with no A62 covering it | Record, then clear the latch | none | — | A62 kind `after_the_fact` |
| Backstop implausible or sensor fault | §2.10 | Warning only (firmware cannot act on the backstop) | none | ACK | A64 |
| Frost setpoint below floor | §2.6 boot check | Use the floor | none | admin/installer confirms | A65 (info) |
| Reboot loop | §3.8 | Rollback, then `safe_mode` | all (backstop continues) | INSTALLER | A50 / E21 |
| Settings corrupt | §5.5 | User: defaults. Installer: `safe_mode` | — / all | — / INSTALLER | info / E20 |
| Time unknown | §2.9 | Last setpoint kept; no schedule | none | AUTO on sync | A31 (info) |

**Removed:**

- `F_C_LOST` (C loss is M3) and `F_ENERGY_STOP` (there is no energy store
  for calls).
- With the adapter (v2): `F_ADAPTER_*`, `F_FB1_SELFTEST`,
  `F_EQUIP_PLAUSIBILITY` (M15) and the YG-line kinds.

**Overlap:**

- Zero in normal operation.
- For a single fault that starts mid-call, **≤ 30 ms once at any terminal**,
  then latched (requirements).
- Zero overlap under the arbiter (M4) is a target only until bench T-F3
  demonstrates it.
- The break-before-make time is a hardware value [pending power5; v4.3:
  60 ms ± 15 %, guaranteed ≥ 50 ms].
- Firmware takes no credit for containing overlap.

### 5.3 Latch, re-arm authority and blocking scope

| Class | Who | Conditions |
|---|---|---|
| **AUTO** | Firmware | The condition has cleared and a PCT passes |
| **ACK** | User, admin or installer on the device. HA only through an acknowledge button that an **admin or the installer enabled** (default: disabled) | The condition has cleared and a PCT passes. The acknowledgement is logged with its role and origin. |
| **INSTALLER** | Service menu on the device (installer PIN). Never HA, never admin. | Condition gone, and the boot-style self-test passes (§5.5). The fault log is shown on screen. |

- Every re-arm applies the boot lockout timers (§3.8).
- Escalations use 24 h windows in op_time (§2.9):
  - M5 a second time → INSTALLER.
  - `F_STUCK_ON_x` (M6) a second time → INSTALLER.
  - `F_AC_INTERRUPT` more than 3 times → ACK.
  - `F_G_OPEN` more than 2 times → ACK.
  - **`F_PF_HW` (E25):** ACK; the 3rd occurrence within a 7-day op_time
    window → INSTALLER (lead ruling R3). "Condition cleared" means that the
    P7 proof test, re-run at the acknowledgement, passes.

**Blocking scope.** A hardware trip that clears ARM is global for an
instant. Firmware then runs the post-trip PCT, keeps only the block below,
and re-arms the unblocked channels AUTO. The backstop column is
**[pending power5]**: it states the requirement, and power5 states how the
hardware meets it.

| Rows | Blocks (firmware calls) | Firmware frost heat (W1) | Hardware backstop | `call` states |
|---|---|---|---|---|
| M1, M4, M9, M10, M11, M12, `F_READBACK_HW`, commissioning failure, safe mode | all channels | blocked | **continues** | all `FAULTED` (or `R_NOT_READY` in commissioning) |
| M2, M3 (24 VAC lost) | all channels | blocked | no power | dark, or all off |
| M3 `F_PF_HW` | all channels | blocked | continues | all `FAULTED` |
| M5 unattributed; M5 or M6 on W1 | all channels | blocked | **blocked** (W1 short) | all `FAULTED` |
| M5 or M6 on Y1 | all channels | blocked | continues (W1 path healthy; the interlock keeps Y off) [pending power5] | all `FAULTED` |
| **M5b** | all channels (lead ruling: no degraded frost exception) | blocked | **blocked** (master fault) | all `FAULTED` |
| M8 | all channels | blocked | per power5 (a terminal short may be on W1) | all `FAULTED` |
| M6 on G, **intermittent** (post-trip PCT healthy) | G | available | continues | G `FAULTED`. A **persistent** G short shows the M5 signature at the PCT and blocks all (row M5). |
| M7, M16 | that channel only | available unless the channel is W1 | continues unless the channel is W1 | that channel `FAULTED`; others normal |
| M17, M18, A62, A64 | none | available | — | unchanged |

**Latch access and clearing [pending power5].**

- In pa v4.3 every latch is hardware, set-dominant, and read through the
  status chain (§1.2). Firmware never writes a latch directly; it uses
  clear strobes that are gated in hardware:
  - CLR_BLK: fault latches, only while ARM = 0;
  - CLR_YPF: GAP and `Y_PF`, only while AC is present;
  - the new backstop-latch clear, only while `BACKSTOP_CALL` = 0.
- These rules carry over to power5. The latch set and the strobes are
  re-keyed when it lands.
- Firmware strobes a clear only when the re-arm class allows it, then
  re-reads the chain. A latch still set means no re-arm.
- Attribution bits are copied into the fault log before any clear. They
  select the scope and never unblock anything by themselves.

**Self-test re-arm** (Q-S2, accepted with conditions by lead ruling F18).
With FB1 gone, the only daily test is M10, which sets no latch and does not
clear ARM, so no re-arm path is needed today. If power5 adds a daily test
that clears ARM, firmware may re-arm without BOOT_HOLD only if **all** of
these hold:

1. **Idle only:** no channel calling, no demand pending (§2.5 definition), no
   commissioning step, and `frost_backstop ≠ calling`.
2. **Min-off origins preserved:** the test does not restart or shorten any
   timer.
3. **No coincident real fault:** firmware snapshots the status chain before
   the test. Afterwards, the only new latch may be the one the test is
   expected to set. Anything else (another latch, an attribution bit, a
   pre-existing latch, a new `F_*`, an AC-loss event) is a **real fault**:
   its normal row and class apply, and the re-arm takes the BOOT_HOLD path.
4. **Verified no output energised** (read-back) before the clear.
5. **PCT pass** before ARM.

### 5.4 Alerts (persisted, shared with UI/HA)

`alert{code, kind?, severity, started_at, cleared_at?, acked, ack_role?,
report ∈ {not_sent, sent, ha_acknowledged}, reported_at?}` is stored in NVS
(A/B with CRC). It survives restart and power loss (UX §4.17).

- `reported_at` is set **only** on `ha_acknowledged` (§7.3).
- Timestamps are `(boot_no, op_time)` until `time = synced`, then
  back-filled (§2.9).

Code table: the numbers are kept stable, and hw-ux owns the wording.
**Bold** marks codes that are new or changed in v8.

| Code | Alert | Class |
|---|---|---|
| A10 | No valid temperature: heat and cool calls off (fan-only continues). The hardware backstop is unaffected (own sensor). | degraded |
| A11 / A12 | Built-in sensor fault / BLE sensor lost | degraded |
| A20 | (retired: energy stop) | — |
| A21 | Power lost (M3). Raised at shutdown and sent if an HA session is open; otherwise reported at the next boot. Outage `unknown` until the first sync of a boot, then "up to N min"; combined A21s and group acknowledge (§2.9) | degraded |
| A23 | Hold-up warning (M17). Calls continue; a power cut may not be reported until power returns. | service |
| A24 | Hold-up disabled: cell overvoltage (M18). Calls continue. | service |
| A30 | Update rolled back | info |
| A31 | Clock not set: schedule paused, holding the last setpoint (§2.9) | info |
| A40 / A41 | Dew-point backstop holding cooling / input too old or missing | degraded |
| A50 | Repeated restarts | degraded → safe mode |
| A60 | Room cold (frost floor active or T below the limit). Never suppressed by commissioning or a fault. | degraded |
| A61 | Heat demand not effective (§5.7) | degraded |
| **A62** | **Frost backstop called for heat** (§2.10): the room fell below the backstop threshold. Kind `after_the_fact`: it called while the thermostat was not running; time unknown. ACK. | degraded |
| **A64** | **Frost backstop problem**: kind `implausible` (calling while the room reads warm) or `sensor` (backstop sensor fault, if exposed) [pending power5]. ACK. | service |
| **A65** | **Frost setpoint raised to the minimum** (§2.6). | info |
| A70 / A71 | Can't confirm calls / no 24 V detected: both bench only (`dc_injected`) | degraded |
| A72 | 24 V interrupted: during a call (`F_AC_INTERRUPT`), or more than 3 short 24 V dips in 24 h of op_time (Q-C2) | degraded |
| A73 | 24 V low, kind `low` (new calls refused) or `brownout` (every call stopped until 24 V is back; the backstop has no 24 V either) | degraded |
| A74–A76 | (reserved for the v2 adapter) | — |
| E10 | Master cut-off fault (M5b). **All outputs off; the frost backstop is also blocked.** | untrustworthy |
| E11 | Interlock fault (M4) | untrustworthy |
| **E12 / E13 / E14** | W1 / Y1 / G output fault, kind ∈ {`short` (M6), **`welded`** (M5 identified), `no_response` (M7), `open` (M16)}; E14 also `F_G_OPEN`. A W1 `short`/`welded` also blocks the backstop. | channel (`short`/`welded` on W1/Y1: untrustworthy scope) |
| E15 | Watchdog self-test failed (M11) | untrustworthy |
| E16 | Read-back hardware fault (`F_READBACK_HW`) | untrustworthy |
| E17 / E18 / E19 | Overcurrent (M8) / overtemperature (M9) / dead-time fault (M10) | untrustworthy |
| E20 | Installer configuration invalid | untrustworthy |
| E21 | Safe mode (frost backstop still armed) | untrustworthy |
| **E22** | Commissioning failure (no load seen, R/C swapped, observation check failed). The v7 kinds `recheck` / `recheck_all` are retired with the adapter. | untrustworthy |
| E23 | Output or power-path strap configuration mismatch (M12) | untrustworthy |
| E24 | (reserved for the v2 adapter) | — |
| E25 | Power-fail detector fault (`F_PF_HW`); ACK, INSTALLER after 3 in 7 days | untrustworthy |
| **E26** | Output short, channel not identified (M5): all firmware outputs off; the backstop is blocked too, because W1 cannot be excluded [pending power5] | untrustworthy |

Every E-code screen and HA alert also shows `frost_backstop` (§2.10), so "all
off" is never shown without saying whether the backstop is still armed.

### 5.5 Persistence, OTA self-test

- NVS records carry a schema version, a sequence number and CRC32. The
  records are: installer A/B, admin/user A/B, alerts, counters, power
  history, op_time, the backstop trip log and the calibration record.
  - Both user copies bad → defaults plus an info alert; control continues.
  - Both installer copies bad → E20, `safe_mode`.
  - Frost settings live in the admin record. If both copies are bad, frost
    goes back to its default (enabled, 5 °C, never below the floor).
- Writes are debounced (30 s) and go through flash slots (§1.2). The shutdown
  sequence (§2.4) writes immediately.
- **Boot self-test**, in order, with no call. The list is pa v4.3's and is
  **[pending power5]**:
  1. set `RUN_HOLD` (§2.4);
  2. settings valid; calibration record read;
  3. status-chain integrity bits correct, else `F_READBACK_HW`;
  4. **read `BACKSTOP_CALL` and `BACKSTOP_TRIPPED`** (§2.10). Record or
     raise A62 as needed **before** any test that clears latches;
  5. power-path strap and PRESENT mask readback (M12);
  6. latch test (each strobe clears only its own latches, under its gate);
  7. watchdog late-kick test (M11);
  8. dead-time test (M10);
  9. AC-loss detector and hold-timer proof test (P7);
  10. read-back clamp test;
  11. PCT, including the master check (M5/M5b) and the open-load check (M16);
  12. first ARM (boot lockout timers apply, §3.8);
  13. one built-in sensor read.

  No boot step may inhibit the backstop or depend on its state, except step
  4, which only reads.
- **Daily test** (with no call on any channel, none pending, and the
  backstop not calling): M10. Re-arm per §5.3.
- **Calibration record** (NVS, A/B with CRC, written at bench P8(a) and P11,
  never by the control loop): `I_CHG_cal`, two-point V_SUP, one-point V_AC,
  board serial and date. Missing or corrupt → `uncalibrated` (§2.4).
- An OTA image is marked valid only after the self-test passes **and** the
  control loop has then run 10 min with no untrustworthy-class fault.
  Otherwise it is rolled back and A30 is raised.

### 5.6 Pending power5

power-architecture v4.3 (the power4 merge) closed G1–G15 and R1–R11 for the
MOSFET-plus-adapter design. With relays and the adapter in v2, the following
are **re-opened as pending power5**. The firmware behaviour in this spec is
written so that only constants and signal names change.

| Item | Firmware needs from power5 | Used in |
|---|---|---|
| P5-1 Relay read-back | How a closed contact, an open contact, a weld and an open load are seen. The PCT signature and its timing; `T_SETTLE_MAX` from relay operate/release and bounce times | §2.3, §5.2 M5–M7, M16 |
| P5-2 Fault matrix | Rows, deadlines, latches, attribution and scopes for relays (incl. weld → M5/M6), and the backstop column of §5.3 | §5.2, §5.3 |
| P5-3 Interlock | Break-before-make time; the arbiter; ≤ 30 ms overlap at any terminal [req]; how the backstop's W1 call passes through it | §3.4, §5.2 M4, §2.10 |
| P5-4 Watchdog | The WDI contract (v4.3: 10–100 µs pulse, 950–1300 ms) | §1.2 |
| P5-5 AC loss | Detector, GAP latch, hold timer, the 2.0 s deadline, the `F_PF_HW` bands and P7. v4.3's AC_FAIL is the placeholder. Relays add release time to the deadline. | §2.4, §5.2 M3 |
| P5-6 Hold-up | Cell, thresholds, `RUN_HOLD` restart (v4.3: 15 F, R1) | §2.4 |
| P5-7 Status chain | Latch set, clear strobes and their hardware gates, integrity bits, boot latch test | §1.2, §5.3, §5.5 |
| **P5-8 Frost backstop** (HD-13) | `BACKSTOP_CALL`, `BACKSTOP_TRIPPED` and its gated clear; any sensor-fault bit; `BACKSTOP_ON_MAX` (sets the frost floor, §2.6); exclusion of backstop calls from M6; what blocks it (W1 short, master fault); any cause-only test injection; proof that no MCU pin can inhibit it | §2.6, §2.10, §5.3 |
| P5-9 Relay life | Contact protection and the derated ≥ 1,000,000-operation life at the real load [req F10]; whether firmware needs a cycle counter per relay (proposed: yes, logged, no limit) | §3.2, §9.3 |

Still firmware's, unaffected by power5:

- **R10:** the calibration record and its bench tool (Gate 4).

No longer applicable (adapter, v2): G8–G13, R2, R8, R9, and the F20 G-out
proof (AD15–AD17).

### 5.7 Per-site response and limits

| Event | Mercer Island (direct, `c_direct`; occupied, mild) | Sun Peaks (demand, `c_direct`, may be unoccupied, freeze risk; 5 zones, 5 thermostats) |
|---|---|---|
| Short dip (24 VAC loss < 1.0 s) | Y1 stops in hardware; Y1 min-off restarts from GAP. W1 and G continue. A72 after > 3 dips in 24 h | Y1 demand stops for `D_MIN_OFF`; W1 continues |
| Brown-out (≥ 1.0 s, device still powered) | All off (Y → W1 → G); A73 `brownout`; boot rules when 24 V returns, without a reboot | Same. Backstop has no 24 V. **Freeze risk**; HA offline/cold alerts (§7.5) are the cover |
| Thermostat power loss | All off; A21 sent if an HA session is open, else at the next boot | Same. **The integration's offline alert (§7.5) is the only notice while it lasts.** |
| Power returns | Boot hold, full lockout, persisted mode resumes; schedule waits for time sync | Same; frost armed after the boot hold; backstop armed at once (hardware) |
| Firmware hang, repeated reboot, safe mode, bad installer settings | All firmware calls off | Same. **Backstop keeps the zone above about 4 °C**; integration offline/cold alerts |
| Bad user or admin settings | Defaults, frost armed (5 °C), info alert | Same |
| Selected sensor stale | Fallback (§6.4) | Same |
| No valid temperature | A10: heat and cool calls off, fan-only continues | A10. Backstop continues on its own sensor |
| Open or non-responding output (M7, M16) | That channel only; heat continues if W1 is healthy | Open Y1 blocks Y1 only; frost heat and the backstop on W1 continue |
| Short or weld on Y1 (M5, M6) | All firmware calls off | Same; backstop continues [pending power5] |
| Short or weld on W1, unattributed short, or master short (M5b) | All off, backstop included | All off, **backstop included. Freeze risk**; integration cold alert; field recovery: the zone controller's manual R–W switch [req] |
| W1 path open (M16 on W1) | Heat unavailable | Heat and backstop cannot reach the zone. **Freeze risk**; cold alert; manual R–W switch |
| Furnace / plant lockout | Not detectable; A61 after 45 min | Not detectable; A61 after 6 h, A60, backstop call (A62) if it gets that cold |
| Wi-Fi / HA lost | Control unaffected; no remote alerts from the thermostat | Same; the integration's offline alert fires (if HA and its uplink are up) |
| NTP unreachable | Last setpoint kept; no schedule; A31 | Same |

A61 (heat not effective): heat `CALLING` for 45 min (forced air) or 6 h
(radiant) [proposal] with a T_ctrl rise < 0.2 °C → alert only. The call
continues.

**What the thermostat cannot guarantee:**

1. **Heating** while:
   - 24 VAC is lost;
   - the W1 path is open or shorted;
   - a master fault is latched;
   - the furnace or plant is locked out.

   In safe mode, during a firmware hang, and under the other all-off faults,
   heating rests on the hardware backstop alone, at about 4 °C, not at the
   frost setpoint.
2. **Alerting** while it has no power, Wi-Fi or HA. On C loss the alert goes
   out within the shutdown only if an HA session was already open. Otherwise
   it goes out only after power returns. The integration's offline alert
   (§7.5) is the cover, and it depends on HA, the site uplink and a
   notification path.
3. That any equipment runs. Read-back shows the thermostat's own relay
   contact.
4. That the backstop works. Firmware cannot test it in service without a
   power5 test injection (Q-F6), and it cannot detect a backstop that never
   calls.
5. Detection of equipment lockouts, or of pipes freezing where it has no
   sensor.
6. That a person was told. `ha_acknowledged` means that HA processed the
   alert.
7. That all outputs off is thermally safe at an unoccupied cold site.
8. Wall time after an outage until SNTP succeeds. A schedule does not run
   until then.

**Sun Peaks installation hold** [req]: installation waits until the backstop
passes its bench tests and the monitoring alerts (§7.5) are in place, with a
named responder and a notification path. The installation documents describe
the zone controller's labelled manual R–W switch, and recommend one spare
thermostat.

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
- With C direct power only (v1), Wi-Fi is not energy-limited; the radio may use modem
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

1. An admin or the installer starts pairing on the device (admin or
   installer PIN session). The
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
  "Forget Home Assistant" on the device (admin or installer) revokes all tokens and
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
  dew-point backstop enabled, `frost_backstop`, BLE sensors, and the frost
  limits `frost_sp_min` / `frost_sp_max`), so the integration creates
  entities from it (§7.4), not from assumptions. v2 may add `adapter`
  (§2.8).

**Device → client messages.** Every message carries `seq`, which increases
by one per message within a session.

| Message | When | Content |
|---|---|---|
| `snapshot` | After `welcome`, and on `resync` | The full §2.1 state map: mode, setpoints, `call[ch]` with `hold`/`remaining_s`, `out[ch]`, `power`, `ac`, `time`, `ota`, `control`, `frost` (`enabled`, `setpoint`, `active`), `frost_backstop`, sensors and ages, dew-point block, configuration visible to HA, `last_change`, and **every open or unacknowledged alert** with its `report` level |
| `state` | On change | Only the changed fields of the state map. Coalesced to ≥ 1 s per field; sensor values ≥ 10 s apart (§1.2) |
| `alert` | Raised, updated (e.g. A21 bound, `combined_into`), cleared or acknowledged | `{alert_id, rev, code, kind?, class, raised_at, cleared_at?, ack, report, fields…}`. `rev` increases on every change of that alert |
| `command_result` | For every command | `{id, result, state_seq?}` (§7.3) |
| `heartbeat` | Every 30 s with no other message | `{uptime, op_time, time, boot_no, control, frost_backstop}` (also used by §7.5) |

A gap in `seq` (or a session restart) makes the integration send
`resync`; the device replies with a new `snapshot`. **The device's state
always wins**: HA shows only what the device sent, never an optimistic
value.

**Client → device messages.** All are `{id, op, args, issued_at?}`.

| `op` | Purpose | Notes |
|---|---|---|
| `set_mode`, `set_setpoint` | User control | §7.3 validation and freshness |
| `set_fan` | Fan-only on/off | Exists only when G is configured |
| `ack_alert` | Acknowledge an alert (user acknowledgement, not the HA receipt) | ACK-class faults only if an admin or the installer enabled HA re-arm (§5.3); group acknowledge for A21 (§2.9) |
| `set_frost` | `{enabled?, setpoint?, actor: {ha_user_id, admin}}` | **HA admin users only** (§7.3 rule 6); setpoint in °C, `frost_sp_min` ≤ value ≤ `frost_sp_max` |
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
   returns `command_result` with `rejected_*` (out_of_range, below_floor,
   not_installed, locked, rate, stale, unknown_command, not_permitted), and
   the current state is re-sent.
5. Local changes on the device and HA changes are ordered by device
   receive time; last writer wins (§7.4).
6. **Frost settings (admin only; requirements F9, lead rulings).**
   - `set_frost` is accepted only with `actor.admin = true`. The
     integration sets it from the calling HA user's `is_admin`. A service
     call with no user context (an automation or script) is refused by the
     integration and, if sent, by the device (`rejected_not_permitted`)
     [proposal; Q-HA6].
   - The device trusts the paired token as the boundary for the `admin`
     assertion: the token holder is the HA instance an admin paired. It logs
     `ha_user_id` in `last_change`.
   - A setpoint below `FROST_SP_MIN` (the floor, §2.6) is rejected
     `rejected_below_floor`, never clamped; above 12 °C → `rejected_out_of_range`.
   - `enabled: false` turns off only the firmware frost floor; the hardware
     backstop is unaffected and stays published.
   - HA can never change the floor itself, the backstop or any installer
     setting.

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
  person was notified. No UI or HA text claims that anyone was notified.
- `report` is persisted with the alert (§5.4). An alert raised while no
  session is open stays `not_sent` and goes out in the next `snapshot`.
- State (unlike alerts) needs no acknowledgement. HA automations should key
  on alerts, not on transient status (UX §8.8 concern 2: A70 follows
  "can't confirm" by 10 min).

### 7.4 Precedence, entities

- Last writer wins, ordered by device receive time, with attribution
  (`last_change`: origin, role, HA user id if any).
- HA cannot bypass precedence levels 1–7 (§3.4), and nothing in HA can
  affect the hardware backstop.
- HA can re-arm only ACK-class faults, and only when an admin or the
  installer has enabled that (§5.3).
- HA can never change installer settings.
- HA admin users may change frost settings (§7.3 rule 6). Other HA users
  and automations cannot.

| Entity | Direct (G) | Direct (no G) | Demand |
|---|---|---|---|
| `climate` `modes` | off, heat, cool, fan_only | off, heat, cool | off, heat, cool |
| climate `action` (= `CALLING` on some channel, or the backstop calling; HA values off/idle/heating/cooling/fan) | ✓ | no `fan` | no `fan` |
| Attributes `call_reason` (`demand`/`frost`/`backstop`; mandatory when calling), `call_confidence` (`confirmed`; `unconfirmed` bench only) | ✓ | ✓ | ✓ |
| `binary_sensor` frost protection active; `binary_sensor` **frost backstop calling** (device class `heat`) | ✓ | ✓ | ✓ |
| `sensor` **frost backstop state** (enum: armed / calling / blocked / no_power / fault / unknown) and last backstop call (timestamp or `after_the_fact`) | ✓ | ✓ | ✓ |
| Frost enabled switch and frost setpoint `number` (min = the device's floor from `capabilities`, max 12 °C; stored in °C; writable only by HA admin users) | ✓ | ✓ | ✓ |
| Control T, humidity, source id, source age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, backstop state | — | — | ✓ if enabled |
| Per-channel `call` state + `hold` reason + `remaining_s` | W1, Y1, G | W1, Y1 | W1, Y1 |
| Per-channel `out` confidence (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Problem binary sensor per alert class; alert list with `report` level | ✓ | ✓ | ✓ |
| `power`, `power_source`, `holdup` (diagnostic), `ac`, `time`, `ota`, `control`; API version and paired-client count (diagnostic) | ✓ | ✓ | ✓ |
| Commissioning record (date or `date_pending`, result; diagnostic) | ✓ if run | ✓ if run | ✓ if run |
| Acknowledge button (ACK class only; exists only if an admin or the installer enabled it) | ✓ | ✓ | ✓ |
| Connectivity binary sensor (from the session, §7.3), `last_seen`, RSSI, firmware version, update entity | ✓ | ✓ | ✓ |
| **Integration-side** (not from the device, §7.5): thermostat offline problem sensor; per configured independent room sensor, a cold problem sensor | ✓ | ✓ | ✓ |

The integration creates entities from `welcome.capabilities` and the
profile, never from assumptions.

- No fan entity, fan mode, fan attribute or `set_fan` command exists anywhere
  without G.
- There are no `fan_modes` in v1 unless Stefan wants fan-with-call (UX Q2).
- Entity descriptions say "thermostat call", not equipment state.

### 7.5 Monitoring alerts in the integration (offline, cold room)

Requirements (Freeze resilience, independent monitoring): the HA integration
alerts when any thermostat is offline longer than a set time, or when an
independent room sensor reads below the cold threshold. These alerts are
raised **by the integration in HA**, not by the device. They therefore still
work when the thermostat is dead, which is the case they exist for.

**What the device publishes for it:**

- `heartbeat` every 30 s with no other message (§7.2), carrying `{uptime,
  op_time, time, boot_no, control, frost_backstop}`. Any message counts as
  liveness.
- `boot_no` lets the integration tell a reboot from a reconnect. A
  `boot_no` change with A21 or A50 in the next snapshot is a power loss or a
  restart loop.
- `frost_backstop` and A62 in the snapshot, so the integration can tell
  "thermostat down, backstop running" from "thermostat down, nothing known".
- Nothing else is needed: the device cannot report its own death.

**Offline alert** (per thermostat; integration-owned):

| Item | Rule [proposal] |
|---|---|
| Liveness | Socket open and a message within 90 s (§7.3) |
| `T_OFFLINE` | **15 min** of continuous unavailability (configurable per thermostat, 5–120 min). Short Wi-Fi or HA-restart blips below it do not alert. |
| Raises | A `binary_sensor.<name>_offline` problem sensor, plus an HA repair issue / persistent notification naming the zone and the last-seen time; fires an HA event that automations can route to phones |
| Clears | Session back and a `snapshot` received; the notification says how long it was offline, and whether A21/A50/A62 arrived with the snapshot |
| HA restart | The timer starts at integration start-up, with `last_seen` restored. A thermostat offline before the restart alerts after `T_OFFLINE` from start-up at the latest. |
| Independence | Independent of the thermostat. **Not** independent of HA, the site LAN or the uplink: a site-wide outage shows as every thermostat offline at once, or as nothing if HA itself is down (§5.7) |

**Cold-room alert** (per configured independent sensor; integration-owned):

- The installer or an admin maps each zone to one or more **independent**
  room sensors in the integration options. The integration reads them
  through **HA's own entities** (for example a Shelly BLU H&T through HA's
  BTHome integration and a Bluetooth proxy), **never** through the
  thermostat's BLE path, because that path dies with the thermostat. The
  same Shelly can serve both: it broadcasts, and both receivers hear it.
- `T_COLD`: default **7 °C** [proposal: above the 5 °C frost setpoint and
  the backstop's ~4 °C, so the alert comes before the backstop needs to
  act], configurable per zone. Release at `T_COLD` + 1 °C.
- Raises: `binary_sensor.<zone>_cold` (problem), a notification and an
  event, as for offline.
- **The sensor itself going silent** (no update for > 60 min, or
  `unavailable`) raises `binary_sensor.<zone>_cold_sensor_lost`. Otherwise a
  dead sensor would silently disable the alert.
- Both alerts are evaluated on HA's clock and survive an HA restart.

**Delivery** is the site's: a named responder and a notification path (HA
companion app, SMS or another channel). The integration provides the
entities and events; the delivery chain is configured per site. For Sun
Peaks it is part of the installation hold (§5.7).

Not provided by the integration: anything that keeps working when HA, the
LAN or the uplink is down. An external watchdog (for example a cloud
heartbeat monitor pinged by HA) would cover that; it is a site option
[open, Q-F1].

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

| ID | Need | Status |
|---|---|---|
| HD-1 | Outputs off in hardware during reset, boot, brown-out and watchdog timeout. Watchdog window limits. Firmware-readable ARM, WDO and fault register. | Pending power5 (v4.3 answered it for MOSFETs) |
| HD-2 | W1/Y1 interlock with break-before-make; ≤ 30 ms overlap at any terminal [req]. | Pending power5 (P5-3) |
| HD-3 | Relay read-back: closed, open, welded, open load; passive PCT. | Pending power5 (P5-1) |
| HD-4 | C-loss detection and hold-up. | Pending power5 (P5-5, P5-6) |
| HD-5 | No RTC. | Closed: none in Rev A (lead ruling) |
| HD-6 | Humidity accuracy and self-heating at the sensor tab. | Open (bench) |
| HD-7 | Optional coarse frost-temperature element and an optional surface/supply probe input. | Open (Gate 2); the backstop's own sensor is separate (HD-13) |
| HD-8 | Bench: Shelly advert period and jitter, MAC stability, window hit rate with Wi-Fi associated. | Open (bench) |
| HD-9 | Self-heating budget for radio duty, screen, the power path, relay coils and the hold-up cell. | Open (bench TH2) |
| HD-10 | The chosen flash part's maximum 4 KB sector-erase and page-program times (§1.2 flash slot; shutdown step 2). | Open (Gate 2) |
| HD-11, HD-12 | Adapter encoding; FB1. | Moved to v2 with the adapter |
| **HD-13** | Frost backstop status: `BACKSTOP_CALL`, the `BACKSTOP_TRIPPED` latch with a gated clear, any sensor-fault bit, `BACKSTOP_ON_MAX`, M6 exclusion while it calls, what blocks it, any cause-only test injection, and the guarantee that no MCU pin can inhibit it. | Pending power5 (P5-8) |
| **HD-14** | Relay electrical life at the real load (≥ 1,000,000 operations derated) and contact protection [req F10]. | Pending power5 (P5-9) |

### 9.2 Deterministic host tests (CI, no hardware)

Tests that model hardware signals use the power5 names and values once
power5 lands. Until then the hardware-signal items are written against the
v4.3 model and marked **[pending power5]**. The logic they test stays the
same: min-off origins, scope, authority and publishing.

1. **State map:**
   - every `call[ch]` transition, including WAITING↔HELD with overlapping
     timers and conditions;
   - `out[ch]` for every row of §2.3, including `open` (M16) versus
     `faulted` (M5) [pending power5 for the relay signature, P5-1];
   - `off_no_ac` only device-wide, and only in ride-through or on the bench;
   - an absent channel never trips anything;
   - `T_SETTLE_MAX` → E16.
2. **Prerequisites:**
   - each §3.5 row blocked in turn gives the correct state and reason,
     including `R_LOW_AC` (running calls continue, new calls refused) and
     `R_BACKSTOP`;
   - the G-then-Y1 sequence (M7 → BLOCK_G only, E14, W1 still callable; an
     impossible "unconfirmed" → E16, never E14).
3. (Removed: the YG encoding belongs to the v2 adapter.)
4. **Timers and hysteresis** at boundaries (t − 1 s, t, t + 1 s) for both
   profiles.
5. **Frost (firmware floor):**
   - every mode × frost transition, including mid-cooling
     (`ENDING` → `CHANGEOVER` → W1) and the return;
   - the firmware floor blocked in safe mode, `shutdown`, and by every
     all-scope fault including M5b; not blocked by M7/M16 on Y1 or G (the
     Sun Peaks open-Y1 case);
   - °C storage with °F display rounding.
6. **Power and hold-up [pending power5 for thresholds and signal names]**,
   with simulated AC-loss, GAP, PF, V_AC and V_bus lines and a clock:
   - AC loss for 0.5 s during cooling: Y1 off at the AC-loss time, W1 and G
     continue, no reset, `power_dip` logged; Y restart refused until min-off
     from the GAP time and AC present ≥ 1 s;
   - AC loss of 0.99 s / 1.00 s / 1.01 s around `T_C_LOST`: at 1.0 s with PF
     released → `brownout` (ordered all-off of firmware outputs, A73
     `brownout`, no reboot); PF during `brownout` → `shutdown`; recovery only
     after AC present ≥ 1 s and V_AC above the restore threshold, through
     the boot lockout with min-offs from the all-off time;
   - PF without AC loss → `ac_gap` source `pf` and `F_PF_HW`; a trip without
     GAP logs `trip_without_gap`;
   - shutdown order Y1 → W1 → G; an in-flight flash operation finishes;
     total ≤ 5.5 s with the publish time-box shortened to fit; no Wi-Fi
     association attempted; power returning mid-sequence does not abort it;
   - A21 sent when an HA session was open (`ha_acknowledged` only on a
     receipt inside the time-box), otherwise at the next boot;
   - detector/ADC disagreement ≥ 1 s → `F_PF_HW`; 0.9 s does not fault;
   - `holdup` ready/not-ready hysteresis with no flicker on top-off ripple;
     charge inhibit on temperature; C_est; A23 only after 25 min of
     charging; A24;
   - `ac` low/ok hysteresis with no toggling between the thresholds;
   - the `RUN_HOLD` restart semantics: input returns during the sequence →
     reset after step 5; input returns after dark → normal boot;
   - power-loss resets excluded from the reboot loop.
   - **Short AC interruptions without PF (F17, §2.4)**, for each `ac_gap`
     source (`gap`, `pf`, `trip`) during a Y1 call in both profiles:
     - Y1 recorded as a protective stop in the same control step, ignoring
       min-run; `Y_MIN_OFF`/`D_MIN_OFF` runs from the latch time `t`, not
       the control-task time; restart refused at `t + min_off − 1 s` and
       allowed at `t + min_off` (plus tick lateness);
     - a gap while Y1 is already off **extends** a running min-off and never
       shortens it;
     - a gap during a re-pick of the same call (load dropped and re-picked
       without PF): min-off still restarts and the call goes `WAITING
       (R_MIN_OFF)`. This is the regression for the F17 class of bug;
     - repeated gaps (every 30 s for 10 min) keep Y1 off; `Y_CYCLES` counts
       only commanded starts;
     - W1 and G calls are unaffected by `gap`; `trip` follows its matrix
       scope;
     - a gap below the detection floor changes nothing;
     - A72 raised on the 4th short dip in 24 h of op_time, not the 3rd (Q-C2,
       closed); the window survives a reboot;
     - gaps at 0.99/1.00/1.01 s still follow the §2.4 rules.
7. **OTA:**
   - downloads allowed during calls and while `holdup ≠ ready`;
   - restart only in the no-pending-demand idle state (§2.5). It is refused:
     - with any channel `WAITING`, `HELD`, `CALLING` or `ENDING`, including
       a cooling demand `HELD (R_BACKSTOP)`;
     - with a pending frost or fan-overrun demand;
     - while the frost backstop is calling;
     - during a commissioning step, the daily self-test or a re-arm;
   - none in `ride_through`, `brownout`, `shutdown`, safe mode or with an
     INSTALLER-class fault;
   - C loss during download (a partial image is never bootable) and during
     `verifying` (rollback, A30);
   - schema compatibility.
8. **Scheduler [pending power5 for the WDI waveform, P5-4]**, with a
   simulated clock:
   - the kick model: one pulse per kick in the contract's shape; edges at
     least the minimum apart under injected latency; **no kick at all if the
     tick would land past the window** (the watchdog is then allowed to
     fire); the first kick only after reset release and the first full tick;
   - the tick waits rather than kicking early;
   - a missed full tick for > 12 s stops kicking;
   - flash-slot operations never overlap a kick deadline;
   - the build-time check:
     - rejects any peripheral route to WDI, ARM, REQ or the latch clears;
     - finds **no firmware route that can inhibit or clear the backstop's
       call** (power5 signal list);
     - finds that any backstop test injection is cause-only and owned by
       one module.
9. **Fault responses:**
   - every §5.2 row via the output model, with its scope, AUTO/ACK/INSTALLER
     authority and alert code (including E26 and the E12–E14 kind
     `welded`);
   - the scope table of §5.3, row by row: which channels stay callable and
     the backstop column as published;
   - HA ACK only when an admin or the installer has enabled it, and never for
     INSTALLER-class faults;
   - the 24 h escalations in op_time, across a simulated reboot;
   - E25: ACK on the 1st and 2nd occurrence, INSTALLER on the 3rd within 7
     days of op_time, ACK again when the oldest falls out of the window;
   - no condition reason ever publishes a `remaining_s` (a property test over
     all §3.5 rows, with `R_LOW_AC` and `R_BACKSTOP` explicitly);
   - `control ∈ {safe_mode, commissioning}` is always published alongside
     `R_NOT_READY`;
   - the M6 classification: a short signature → M5 (all); one channel → stuck
     on; two or more channels, or GAP set → `F_AC_INTERRUPT`; attribution
     never clears a block; **W1 conducting while `BACKSTOP_CALL` is set is
     never M6 or E12** [pending power5, P5-8];
   - latches: no clear while ARM is set; never clear before the snapshot; a
     latch still set after a clear prevents re-arm; boot latch test pass,
     stuck-set and stuck-clear cases; integrity-bit corruption →
     `F_READBACK_HW` [pending power5 for the latch set];
   - the Q-S2 self-test re-arm happens only when all §5.3 conditions hold. A
     real fault injected during the test is never cleared by it, and min-off
     origins are unchanged by any test;
   - boot order exactly as §5.5 (a recorded call trace; no ARM before the
     latch test and PCT pass; the backstop latch read at step 4).
10. **Wall time (§2.9):**
    - With `time = unknown`, no setback transition runs and the last
      setpoint is kept.
    - On sync, the current period is applied unless a user or HA change
      happened since boot.
    - A31 after 10 min; alert timestamps back-filled; HA freshness
      `transport_only`.

    **A21 outage:**
    - `unknown` before sync. It is updated in place on the first sync of a
      boot, with the bound from the anchor.
    - Several unsynced boots give one combined bound. No anchor or no sync →
      it stays `unknown`. A non-SNTP value never moves the anchor.
    - Combined A21s carry `combined_into` the latest. Acknowledging the
      latest (device or HA) acknowledges the group in one operation;
      acknowledging an earlier one acknowledges only it.
    - The payload never contains `outage_s`; `outage_max_s` is non-null only
      for `bounded`.
11. **Dew point:** Magnus reference values; margin hysteresis and hold; each
    input crossing `DP_MAX_AGE` separately; a missing commissioning record.
12. **BLE:** simulated advert streams with jitter, drift and gaps; window
    ≤ 4 s; the 10 % duty cap; ≤ 1 wide scan per 30 min.
13. **HA (a simulated WebSocket client against the API layer, §7.2–7.3):**
    - pairing:
      - valid code; wrong code ×5 → lockout; expired and reused codes;
      - pairing only from an admin or installer session;
      - a token revoke closes sessions;
      - the token never appears in logs or diagnostics;
    - `hello` with a bad token → `auth_failed`; major version mismatch →
      `unsupported_api`; unknown fields and events ignored; unknown command
      → `rejected unknown_command`;
    - no replay: commands sent before a reconnect, or naming an old
      `session`, are rejected `rejected_stale`; a stale or future `issued_at`
      is rejected when synced; `transport_only` when unsynced;
    - `report` levels: a socket write gives `sent`, never `ha_acknowledged`;
      `alert_received` for an older `rev` does not acknowledge a newer one;
      repeats are no-ops; unacknowledged alerts are in every `snapshot`;
    - `seq` gap → `resync` → full `snapshot`; device state wins over a
      client's cached value;
    - 90 s of silence closes the session; heartbeat after 30 s idle, carrying
      `boot_no`, `uptime` and `frost_backstop`;
    - entities from `capabilities` per profile (no fan entities or
      `set_fan` without G);
    - frost while Off publishes mode `off`, action `heating`, `call_reason:
      frost` and the binary sensor on; the backstop calling publishes
      `call_reason: backstop`;
    - **`set_frost`:**
      - without `actor.admin = true` → `rejected_not_permitted`;
      - a setpoint below `FROST_SP_MIN` → `rejected_below_floor`, with
        values exactly at the floor and 0.1 °C below it;
      - above 12 °C → `rejected_out_of_range`;
      - accepted changes are logged with the actor and echoed in the
        snapshot;
      - `enabled: false` turns off only the firmware floor, and
        `frost_backstop` is unchanged.
14. **Roles and commissioning:**
    - frost settings:
      - on the device, refused in a guest session and accepted in an admin
        or installer session;
      - wiring, profile and commissioning refused in an admin session;
      - the admin PIN and installer PIN are distinct (setting one equal to
        the other is refused);
      - PIN lockout after repeated wrong entries;
    - observation steps: 5/10/10 min defaults. A good result ends at the
      duration or at the installer's record, never before min-run, with a
      normal call end. The next step waits for `Y_MIN_OFF`/`CHANGEOVER`;
    - **protective abort (F21):** Stop, an unexpected observation or any
      output fault ends the step in the same control step:
      - min-run ignored;
      - no fan overrun after an unexpected result;
      - min-off started at the stop (the next attempt is refused until it
        elapses);
    - evidence: each step needs the switch read-back `on_confirmed` for its
      channel, plus the installer's observation;
    - "leaving the step":
      - Back/Home/settings exit and an explicit session end abort it;
      - a display timeout, dimming, night cap, alert overlay or HA/network
        loss does not;
      - the PIN session does not time out while a step runs;
    - record invalidation:
      - changing each configuration-hash field one at a time voids the
        record and returns the device to commissioning (ARM clear, E22);
      - a hash mismatch at boot does the same;
      - A60 is raised and published when the room is below its limit;
      - the backstop state is still published throughout;
    - the record is stamped `(boot_no, op_time)` + `date_pending` while
      `time = unknown`, and restamped on sync.
15. **Frost backstop (firmware side, §2.10) [pending power5 for signal
    names, P5-8]:**
    - `BACKSTOP_CALL` rising during a Y1 call → Y1 protective stop in the
      same control step, `HELD (R_BACKSTOP)`, min-off from that time; Y1
      never `WAITING` on any other reason while the backstop calls; fan-only
      continues;
    - `BACKSTOP_CALL` while firmware W1 is off → no M6, no E12, `call[W1]`
      unchanged, `frost_backstop = calling`, `call_reason: backstop`; while
      firmware also calls W1 → one heating action, `call[W1]` shows
      firmware's call, no double count of cycles;
    - A62 raised on the rising edge with the start time; on boot with the
      `BACKSTOP_TRIPPED` latch set → A62 kind `after_the_fact` (with the
      outage reference if A21 is also raised); the latch is cleared only
      after the record is persisted (a power cut between persist and clear
      gives one A62, not zero or two);
    - `frost_backstop` published in every `control` state, **including safe
      mode, commissioning and every all-off E-code**, as `armed`/`calling`,
      and as `blocked` for E10/E26/W1 `short`/`welded`; `no_power` in
      `brownout` and `shutdown`;
    - plausibility: calling while every valid source reads ≥ 10 °C for
      10 min → A64 `implausible` (not at 9 min 59 s); a sensor-fault bit →
      `fault` and A64; neither changes any output;
    - boot check: a stored frost setpoint below `FROST_SP_MIN` → raised to
      the floor and A65; a floor change in a firmware update follows the
      same path;
    - the firmware frost floor disabled → the backstop is still `armed`.
16. **Persistence:** CRC and torn-write cases for every record, including the
    power history, op_time, the commissioning record's configuration hash,
    the frost settings and the A62 record.
17. A regression test with every bug fix, for its class.

### 9.3 Only target, HIL or bench can show (reported separately)

Bench IDs are bench-plan v5's where they still apply. Relay, backstop and
read-back tests get new IDs in the power5 bench plan **[pending power5]**.

- Outputs off during reset, boot, brown-out and watchdog. Interlock and
  break-before-make, and the ≤ 30 ms overlap claim at any terminal under a
  forced primary-interlock fault (T-F3).
- Relay read-back on real AC with coil and electronic loads: settling with
  contact bounce, weld detection (a welded-contact fixture), open-load
  detection and the passive PCT.
- Relay life and contact protection at the real load (P5-9; a cycling rig,
  not the installed equipment).
- Status chain and latches, including the backstop latch and its gated
  clear.
- Watchdog never fed by a peripheral; kick-interval histogram on the target
  under Wi-Fi + BLE + LVGL + OTA flash writes; WDI waveform per the power5
  contract.
- AC-loss detection, GAP, the hold timer and the ≤ 2.0 s input-loss →
  de-energised-terminal deadline (with relay release time), the `F_PF_HW`
  bands against real transformer sag, ride-through without reset, and
  whether the shutdown sequence with one publish fits the hold-up at
  end-of-life capacitance. Restart behaviour.
- **F17 short interruptions (fixtures only):** 24 VAC dips of 5, 10, 20, 50,
  100 and 500 ms and 0.9/1.1 s at several mains phases, with a real
  contactor and a low-load (electronic) case. For each dip: whether the load
  dropped, which `ac_gap` source fired, and that the compressor stand-in was
  not re-picked inside min-off. Coils holding to the detector floor.
- Hold-up calibration and C_est (P8(a)); V_AC one-point calibration (P11).
- **Frost backstop** (fixtures and a temperature chamber or cold plate; no
  real equipment):
  - on- and release thresholds and their tolerance (sets `BACKSTOP_ON_MAX`
    and so the frost floor);
  - it calls W1 with the MCU held in reset, erased, hung (watchdog
    disabled on a bench build only, if power5 allows), in safe mode, and
    with the display unplugged;
  - it never closes Y; it is blocked by a W1 short and a master fault; it
    stops with 24 VAC lost;
  - `BACKSTOP_CALL` and `BACKSTOP_TRIPPED` read correctly, including a call
    that happened while the MCU was off;
  - no firmware action (every GPIO state, a fuzzed build) can inhibit it.

  These tests gate the Sun Peaks installation [req].
- BLE hit rate and duty (HD-8); self-heating with real radio, screen, relay
  coils and hold-up charging (HD-9); dew point compared with self-heating
  (HD-6).
- HA, on a real AP and HA instance with the integration (needs the
  integration repo):
  - latency (command → echo ≤ 3 s p95 at DTIM 3);
  - 90 s loss detection and reconnect;
  - the offline alert at `T_OFFLINE` after pulling the thermostat's power;
  - the cold-room alert from an independent Shelly via HA's BTHome, and the
    sensor-lost alert;
  - the default thermostat card rendering Off + heating, including
    `call_reason = backstop`.
- OTA power-loss rollback.
- Anything with real equipment needs Gate 5/6 authorization. None has been
  given.

---

## 10. Open questions

**Lead and Stefan:**

| ID | Question | For |
|---|---|---|
| Q-F1 | Sun Peaks: named responder, notification path and maximum notification time for the §7.5 alerts. Is an external (off-site) watchdog wanted for the case where HA or the uplink is down? | Stefan, lead (site hold) |
| Q-F5 | Coarse frost sensor for the firmware floor (HD-7), now that the backstop has its own sensor | lead, electronics |
| **Q-F6** | Periodic in-service proof of the backstop: an installer field test (chill the backstop sensor), or a power5 cause-only test injection that firmware runs, for example monthly? Firmware can only observe the backstop. | lead, electronics |
| **Q-F7** | Frost setpoint upper limit: 12 °C proposed (§2.6) | lead |
| **Q-HA6** | HA admin attribution: the integration asserts `admin: true` from HA's user context, and the device trusts the paired token for it. Automations and scripts with no user cannot change frost. Acceptable? | lead, Stefan |
| **Q-HA7** | `T_OFFLINE` default of 15 min and `T_COLD` default of 7 °C (§7.5) | Stefan |
| **Q-C3** | Equipment observation check in v1 (C direct): recommended only (proposed), or required at first commissioning? It is the only check for swapped W/Y conductors at the furnace. | lead |
| Q-HA2 | Guest and HA locks (what a guest may change beyond mode and setpoint) | lead, UX |
| Q-HA5 | Maximum paired clients (2 proposed) | lead |
| Q-T1 | OEM timers and the furnace fan behaviour | Stefan |
| Q-T2 | Min-run on user Off | lead |
| Q-T3 | Zone/plant reversal rule at Sun Peaks | Stefan |
| Q-DP1/Q-DP2 | Sun Peaks surface bound and representative humidity | Stefan |
| Q-B2 | BLE encryption | Stefan |
| Q-S1 | On time sync, apply the current night-setback period unless the user changed something since boot (§2.9)? | UX, lead |
| R10 | Calibration record and bench tool for P8(a)/P11 | firmware (Gate 4), bench plan |
| P5-1…P5-9 | Pending power5 (§5.6) | hw-electronics |

**Closed or superseded in v8:**

- **Adapter (v2):** these are withdrawn with the adapter; codes and row IDs
  are reserved:
  - Q-A1, Q-A2, R2, R8, R9;
  - G8–G13;
  - F20 (G-out proof, A75 hold);
  - the `adapter_retest` field;
  - the OTA `R_ADAPTER_CHECK`/`R_RECHECK` exemption (lead item a);
  - the void split (UX v5 item 4);
  - the Reset pause (`T_RETEST_PAUSE`);
  - the commissioning FB1 evidence.
- **Re-opened as pending power5:** G14, G15, R1, R4–R7, R11, and the F18/F19
  alignment (§5.6).
- **Frost:**
  - Q-F4 closed: 5 °C default; admin or installer only; the floor is the
    backstop upper tolerance + 1 °C (lead ruling).
  - Q-F2 replaced by Q-F1 and §7.5.
  - Q-M2 and Q-M2b stand, with the backstop column of §5.3.
- **HA:**
  - Q-HA1, Q-HA3 and Q-HA4 closed by the decision for a WebSocket
    integration (§7.1).
  - The receipt is built into API v1, which supersedes UX §8.8 concern 6.
- **A21:** `combined_into` with group acknowledge, and `outage_s` retired
  (§2.9; UX v6 §2.9 items).
- **Q-C2:** A72 after more than 3 short dips in 24 h (lead ruling).
- **Q-C1:** the hold-up stays; the cell value is pending power5.
- Kept from earlier revisions:
  - Q-F3 (safe mode all-off for firmware);
  - Q-S2 (self-test re-arm conditions, §5.3);
  - R3 (E25 re-arm class);
  - Q-P1, Q-B1, Q-M1;
  - HD-5 (no RTC).

**UX-visible changes in v8** (for hw-ux; these replace the U20–U30 list of
the first v8 draft):

| # | Change | Where |
|---|---|---|
| U20 | **Adapter removed from v1.** Remove the following from v1 screens; they return with v2:<br>- all adapter screens and power path "Powered by adapter";<br>- `on_line_only` / "sent to adapter" wording;<br>- A74, A75, A76 and E24;<br>- `R_ADAPTER_CHECK` and `R_RECHECK`;<br>- the E22 kinds `recheck` / `recheck_all`;<br>- the Reset re-test UI and `adapter_retest`;<br>- the void "adapter only vs thermostat wiring" question;<br>- the adapter observation-check requirement.<br>This supersedes U1–U3, U8–U10, U12 (adapter part), U15, U16, U18 and the A75 part of U9. | §2.8 |
| U21 | **Frost backstop:**<br>- New state `frost_backstop` (armed / calling / blocked / no_power / fault / unknown).<br>- "Frost backstop calling for heat" is shown on the main screen in every state, safe mode included.<br>- Every E-code and "all off" screen says whether the backstop is still armed.<br>- New alerts A62 (called; kind `after_the_fact`), A64 (backstop problem) and A65 (frost setpoint raised to the minimum).<br>- New condition reason `R_BACKSTOP` (cooling held, no time).<br>- HA: backstop binary sensor and enum sensor, and `call_reason = backstop`. | §2.6, §2.10, §5.4, §7.4 |
| U22 | **Safe-mode and fault wording:** "frost included" changes to "thermostat frost off; frost backstop still armed", except for E10, E26, a W1 `short`/`welded`, `brownout` and power loss, where the backstop is blocked or has no power. | §2.6, §5.3, §5.4 |
| U23 | **Roles:** user (guest), admin (admin PIN; HA admin users), installer (installer PIN). Frost settings are admin or installer. The HA acknowledge switch is admin or installer. No other role names. | §2.7 |
| U24 | **Frost setpoint:** default 5 °C / 41 °F; minimum = the floor (5 °C today), steps below it greyed out; maximum 12 °C. The disabled state says the backstop is still armed. | §2.6 |
| U25 | New E-code kind **`welded`** (E12–E14) for relays. | §5.4 |
| U26 | **HA transport:** custom integration over a local WebSocket, no MQTT.<br>- Report levels `not_sent` / `sent` ("Sent · not confirmed by Home Assistant") / `ha_acknowledged`; no HA package.<br>- Pairing is an admin action on the device (8-digit code, lockout after 5 wrong codes); "Forget Home Assistant".<br>- HA unavailable after 90 s of silence. | §7 |
| U27 | **Integration-side alerts:** thermostat offline (after `T_OFFLINE`, 15 min) and zone cold / cold sensor lost (`T_COLD` 7 °C, from independent HA sensors). UX owns the notification text. | §7.5 |
| U28 | `brownout` power state with A73 kind `brownout` (device up, every call stopped) [pending power5]. | §2.4 |
| U29 | A21 `combined_into` and group acknowledge; `outage_s` retired. | §2.9 |
| U30 | A72 also covers more than 3 short 24 V dips in 24 h; A23 timing pending power5. | §5.4 |
| — | Mercer Island is `c_direct` ("Powered by C wire"); there is no adapter path in v1. | §3.2 |
