# Control specification (draft v1)

Status: **proposal by hw-firmware for Gate 1 delta review, round 2** (issue #1:
delta findings 12 firmware side, 14, 15, and the open parts of 7, 8, 9).
Specification only. No firmware exists. Nothing has been built, simulated or
measured, and no hardware or HVAC equipment has been touched.

Inputs: `docs/gate1` @ `fb15673` ([requirements](requirements.md),
[architecture v2](architecture.md), [power study v2](power-stealing-study.md),
[bench plan](bench-plan.md), [UX v1](ux-direction.md)), the delta review
(issue #1 comment 7595342773) and the lead's ruling (7595359999).
Target: ESP32-S3, ESP-IDF + LVGL (proposed, not final).

**First bench baseline (lead ruling):** active Y1 chopping is **omitted**, so
firmware has no chop path at all. The logic rail runs from **isolated DC
injection**. The harvest and C-mode front ends are measured subcircuits only
and are never the logic supply. Unpowered self-start from harvest or C is out
of scope. Behaviour below that applies only to later revisions is marked
**[later rev]**.

**Master-trip fault matrix:** hw-electronics is writing it on
`docs/gate1-power2`. That branch was **not pushed** when this revision was
written (checked 2026-12-10 ~10:20 Pacific). §5 therefore keys to the v2
study §8.4–8.5 rows (F1–F15) and bench T-F tests, states what firmware does
for each, and lists in §5.6 what the matrix must define. When the matrix
lands, its row IDs, deadlines and latch rules govern and §5 is updated to
match. Any conflict counts as a defect.

Tags: **[proposal]** firmware's starting value with its rationale, not a fact.
**[req]** = `requirements.md`. **[study]** = power study v2 with its own tag.
**[derived]** = calculated here, with the working shown. **[open]** = listed in
§10. **[matrix]** = to be set by the hw-electronics fault matrix.

"Call" or "demand" means that the thermostat commanded its switch. Read-back
shows the state of the switch, not of the equipment. No state in this
document claims that a furnace, condenser, blower, pump or plant is running.

---

## 0. Scope

In scope: firmware control behaviour, the shared state map, the scheduler and
energy envelope, fault responses, dew-point backstop, BLE, the Home Assistant
contract and tests.

Owned elsewhere and only referenced here:

- **hw-electronics:** interface contract, harvest, energy store, power-state
  thresholds and admission energies, enable chain, watchdog, read-back, and
  the master-trip fault matrix. Firmware needs from them are listed as
  **HD-n** in §9.1.
- **hw-ux:** words and layout. This spec defines signals and reason codes.
  hw-ux checks UX §8 against §2 afterwards (lead ruling).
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
                            dew-point, admission, fault responses (§5)
            [L4 Output driver] REQ/ARM pins, read-back evaluation, WDI
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or prerequisite, and add heat
  demand only for the frost floor (§3.6).
- Timers use the monotonic `esp_timer` clock, never wall time. SNTP time is
  only for display, logs, HA and command freshness (§7.3).
- L1–L3 are plain C with an injected clock, sensor feed and output model, so
  the same code runs in host tests (§9.2).

### 1.2 Scheduler (one envelope, replaces v0's "1 s complete loop")

This reconciles the study's 10 s control wake (§5.2), the ≤ 2 s watchdog
service bound (study §8.3) and v0's 1 s loop (delta finding 15).

| Activity | Period / trigger | Work | Gates WDI? |
|---|---|---|---|
| **Fast tick** | every **1.0 s** [proposal], timer wake | Check ARM and REQ pin state against the L3 command. Check latched read-back fault flags. Run one timer step. Check that the last full tick is ≤ 12 s old. Then toggle WDI. | Yes, last step |
| **Full tick** | every **10 s** [study §5.2] and on events | L1 evaluation (latest sensor values and ages), L2 demand, L3 supervisor, L4 command, state-map publish to UI/HA queues | Fast tick refuses to kick if no full tick has run for > 12 s |
| Event ticks | sensor reading arrives, user or HA command, read-back IRQ, power-band change, BLE result | Full tick immediately | — |
| Built-in T/RH read | 60 s in steal mode, 30 s with C/DC [proposal] | I²C read inside a full tick | — |
| BLE windows | §6, through the BLE energy bucket | Radio | — |
| Wi-Fi | ESP-IDF automatic light sleep, DTIM 3 [study] | — | — |

Watchdog service:

- WDI is a plain GPIO that only the control task toggles, as the last step of a
  fast tick whose checks passed [study §8.3]. No peripheral, ISR or other task
  drives it. A build-time check confirms that no LEDC/RMT/MCPWM/GPIO-matrix
  route reaches WDI or ARM [study §8.3].
- Kick period 1.0 s against the ≤ 2 s upper bound leaves ≥ 1 s for wake
  jitter and blocking. The window's lower bound comes from the TPS3430
  configuration [matrix/HD-1]. Firmware never kicks twice inside one window.
- **Blocking budget:** no code path may block the control task for > 500 ms
  [proposal]. Flash erase and write are the main risk because the cache is
  disabled during SPI flash operations. NVS and OTA writes are therefore
  chunked to ≤ 4 KB per operation and yield between chunks, and the OTA
  writer runs at lower priority than the control task. Radio coexistence,
  LVGL rendering and TLS handshakes run in other tasks at lower priority.
- If a check fails, the control task does not kick. It clears ARM itself (the
  second path) and records the reason. The window watchdog then clears ARM
  independently (the first path) [study §8.3].

Timer granularity: protection timers are checked on every fast tick (1 s), so
a timer ends at most 1 s late. A late end is always the conservative
direction for min-off, min-run and changeover.

### 1.3 Energy envelope (steal mode; firmware's share)

Rail figures come from study §5.2 unless derived. The power manager's
admission (§2.4) governs. This table defines what firmware **adds** and caps.

| Item | Rate | Energy | Average | Tag |
|---|---|---|---|---|
| Fast tick | 1 / s | ≤ 0.3 ms at 25 mA → ≤ 25 µJ | ≤ 25 µW | [proposal; study estimated ≈ 10 µW; bench measures] |
| Full tick incl. sensor read | 1 / 10 s | 20 ms at 25 mA = 1.65 mJ | 0.17 mW | [study] |
| BLE tracking, 4 sensors | 1 window / sensor / 10 min | 2 s nominal, 4 s worst | 4.1 / 8.2 mW | [study] |
| BLE wide scan (reacquisition) | ≤ 1 / 2 h | 21.5 J | ≤ 3.0 mW | [study cap; derived 21.5 J / 7200 s] |
| **BLE bucket (all BLE radio time)** | rolling 1 h | ≤ 40 J / h | ≤ 11.2 mW | [derived: (8.2 + 3.0) mW × 3600 s] |
| Wi-Fi associated + HA traffic | continuous | — | 8.2–13.8 mW | [study, nominal–worst] |
| HA state publishes | on change, ≥ 60 s apart per entity, plus a heartbeat every 5 min | inside the HA traffic figure | — | [proposal] |
| Wi-Fi reconnect | backoff 30 s → cap 5 min | 0.83 J each | ≤ 2.8 mW at the cap | [study] |
| Screen wake | per UX tiers | 15 J | — | [study] |
| OTA | per §2.5 | ≈ 62 J | — | [study] |

Rules:

- All BLE radio time (tracking windows, retries and wide scans) draws on **one
  token bucket** of 40 J per rolling hour in steal mode. A window that the
  bucket cannot pay for is skipped and counted as a miss. This one rule
  replaces v0's separate per-tier caps.
- Wide scans never exceed 1 per 2 h in steal mode in any tier [study §11.12].
  In the Reduced tier there are no wide scans. In Critical and Floor there is
  no BLE.
- **No faster BLE reads during calls in steal mode.** v0 proposed 2-minute
  reads during forced-air calls. That would add ≈ 5–10 mW per sensor, which
  the study does not budget [derived: 93 mA × 3.3 V × (2–4 s / 120 s)]. It is
  withdrawn. In steal mode the read interval stays 10 min. With C or DC
  power it may be 2 min. Whether forced-air control at Mercer Island
  should use the built-in sensor during calls is Q-B1.
- Every activity above is reported per hour in a diagnostics counter (radio
  time, wake count, kick count), so bench work can compare measurement with
  this table.

---

## 2. Shared state map (firmware, UI and HA use the same signals)

This is the single contract for delta finding 14. The UI and HA render these
signals and derive nothing themselves. A state that this section marks
**[provisional, disabled]** is not shipped behaviour. Firmware rejects or
hides it until its owner decision is made.

### 2.1 Top-level signals

| Signal | Values | Owner |
|---|---|---|
| `profile` | `direct`, `demand` | installer |
| `delivery` | `forced_air`, `radiant` | installer |
| `terminals` | set ⊆ {W1, Y1, G}, plus `c_attested`, `c_link` | installer + hardware link |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` only if G is configured) | user, HA |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | §2.4 | power manager |
| `frost` | `disabled`, `armed`, `active` | L3 |
| `call[ch]` for each configured ch | §2.2 | L3 + L4 |
| `out[ch]` | §2.3 | L4 |
| `hold[ch]` | `{kind ∈ timer, condition, none; reason; remaining_s?}` | L3 |
| `source` | `{id, value, age_s, state ∈ fresh, stale, fallback, none}` | L1 |
| `ota` | §2.5 | OTA manager |
| `alerts[]` | §5.4 | L3 |
| `ha_link` | §7.2 | HA client |
| `last_change` | `{origin ∈ local, ha, frost, installer; at}` | L3 |

The **effect query** `preview(mode', setpoint') → {per-channel call, hold}`
is a pure function of L2 and L3 on the current state. The UI uses it for the
predicted-effect line without acting (UX §8).

### 2.2 Call state per channel

Names follow the UX vocabulary (UX §4.0) so that no translation layer can
drift.

| `call[ch]` | Output commanded | Meaning | UX word |
|---|---|---|---|
| `NOT_CALLING` | off | No demand | Not calling |
| `WAITING` | off | Demand present, held only by thermostat-owned timers; `remaining_s` exact | Waiting |
| `HELD` | off | Demand present, blocked by a condition with no fixed end (reason) | Held |
| `CALLING` | on | Commanded on; evidence in `out[ch]` | Calling for … (§2.3) |
| `ENDING` | on | Demand ended, held on by min-run, `D_MIN_ON` or fan overrun; `remaining_s` exact | Ending |
| `FAULTED` | off (or unknown if stuck) | Channel latched by a fault (§5) | Output fault / Unavailable |

**WAITING ↔ HELD** (delta finding 7):

- When a timer and a condition both hold a demand, the state is `HELD`. The
  condition is what the user can act on, and its end time is unknown. Timers
  keep running underneath, and `hold` carries the condition reason plus the
  longest remaining timer as a secondary field.
- When the condition clears (after its own hysteresis): if a timer still runs,
  the state becomes `WAITING`; if not, prerequisites are checked (§3.5) and the
  state becomes `CALLING`.
- When a timer expires while a condition holds, the state stays `HELD`.
- If demand drops while `WAITING` or `HELD`, the state becomes `NOT_CALLING`.
  If demand rises again, the timers are re-evaluated, not restarted.

### 2.3 Output confidence (commanded vs confirmed vs unknown)

Per configured channel. Evaluated only on full-cycle evidence (≥ 2 half-cycles)
[study §8.4]. An **AC reference** is evidence, independent of the channel
itself, that 24 VAC is present: another configured channel that is off and
reads line voltage on both polarities, or the R–C sense in C mode. The
harvester sense counts once it qualifies [HD-3].

| Commanded | Read-back | AC reference | `out[ch]` | Firmware response | UI/HA |
|---|---|---|---|---|---|
| on | ≈ 0 V both polarities | yes | `on_confirmed` | none | "Calling for …" |
| on | ≈ 0 V both polarities | no | `on_unconfirmed` | Keep commanding. After 10 min [proposal], raise alert A70 "can't confirm calls". | "… call sent · can't confirm" |
| on | line voltage, either polarity | any | `contradicted` | §5: channel off, latch [study §8.4] | Output fault |
| off | line voltage, both polarities | — | `off_confirmed` | none | — |
| off | neither polarity | yes | `contradicted` | §5: possible short → master trip [matrix] | Output fault |
| off | neither polarity | no | `off_unknown` | No trip (could be no AC). Alert A71 "no 24 V on outputs" after 60 s. | "No 24 V detected" |
| off | one polarity only | any | `contradicted` | §5: half-wave short → master trip | Output fault |
| any | within the settling time after a REQ edge | — | `settling` | Decide after `t_settle` [HD-3] | Previous word |
| channel not configured | ignored | never an AC reference | `not_configured` | Excluded from mismatch logic | Hidden |

Rules:

- **An unconfigured or absent channel never looks like a short.** Its read-back
  is logged but feeds neither decisions nor references (delta finding 12).
- **Commissioning check:** a channel can be configured only if, at
  commissioning with all outputs off, it reads line voltage on both
  polarities while an AC reference exists. That proves a load path is
  present. After that, an off-channel ≈ 0 V reading means short **or** broken
  wire, and both are faults. Read-back cannot tell these apart [study §8.4].
- `on_confirmed` means the switch is closed and AC is present. It does not
  mean the load draws current or the equipment runs.

### 2.4 Power state (firmware view)

Thresholds are hw-electronics' (HD-4). The band names follow study §7.3. The
full power-state and admission table is being written by hw-electronics
(delta finding 13). This table is firmware's behaviour per state and must
match it.

| `power` | Entry | Calls | Bursts (screen, Wi-Fi, BLE, OTA) | UI/HA |
|---|---|---|---|---|
| `dc_injected` | First bench build: logic rail from isolated DC; configuration flag | Normal | Normal; no energy tiers; tier logic exercised only by test hooks | "Bench power" |
| `c_ok` [later rev] | Link fitted, settings agree, R–C voltage present [study §9.4] | Normal | Normal | "C wire: set by installer · voltage present" |
| `c_lost` [later rev] | Link + setting, no R–C voltage | Control continues on the store. Calls follow the steal bands below. **No automatic switch to stealing** [study §9.4] | One alert publish if associated, then radio off. BLE off. Screen: minimal frame only. | Alert A21 (persistent) |
| `c_mismatch` [later rev] | Link and settings disagree | All outputs off (commissioning fault) | Normal if powered | Alert E22 |
| `steal_normal` [later rev] | Burst band above the Normal threshold | Normal; cooling only per admission (§3.7) | Admitted per joule test [study §7.4] | — |
| `steal_reduced` [later rev] | Burst band below the Normal threshold | Normal | Touch wake only. No OTA. No wide BLE scans. Reconnect throttled. | Energy icon |
| `steal_critical` [later rev] | Stack < 3.0 V (control reserve) | Heat and fan calls continue. **Cooling ends** (protective stop, A20). No new cooling starts. | No bursts except one minimal frame. Radio off. No BLE. | Minimal frame |
| `steal_floor` [later rev] | Stack < 2.4 V (shutdown margin) | All calls end in order: Y1, then G, then W1. State persisted. | None | Dark |
| `uvlo` | Stack ≤ 2.0 V: hardware clears ARM | Off (hardware) | — | — |
| restart | After UVLO, MCU re-enabled at stack ≥ 3.3 V [study §7.5] | Boot rules (§3.8) | Per band | Alert A20 if it was a power stop |

- The C-loss text in UX §3.6 ("steal harvest where verified") is **superseded**
  by this table and by study §9.4: no fallback to stealing. UX needs to change.
- At Sun Peaks, losing C most likely means the transformer is down, so the
  zone controller is unpowered as well. Continuing to call on store energy
  does no harm and preserves the alert.
- Cold start from an empty store is excluded from the first bench design
  (lead ruling) and behaves as **[later rev]**.

### 2.5 OTA state and the single admission decision

| `ota` | Meaning |
|---|---|
| `idle` | — |
| `downloading(pct)` | Image being written to the inactive slot |
| `ready_wait_idle` | Image verified; waiting for no call on any channel (including frost) |
| `ready_wait_energy` | Waiting for the energy admission (steal) |
| `restarting` | All calls off; rebooting |
| `verifying` | New image running; self-test not yet passed (§5.5) |
| `rolled_back(ver)` | Previous image restored; alert A30 |

**One decision (delta finding 13, firmware side):**

| Power | Download | Restart |
|---|---|---|
| `dc_injected`, `c_ok` | Any time; aborted if the blocking budget would be exceeded | Only when all channels are `NOT_CALLING` |
| `steal_*` [later rev] | Only when all channels are `NOT_CALLING` **and** the burst band holds ≥ 1.5 × E_OTA,measured plus the energy committed to calls [study §7.4]. A demand that appears aborts the download (resumable); the call is never delayed for OTA. | Same condition, re-checked |
| `c_lost`, `c_mismatch` | Never | Never |

The "store ≥ 80 %" rule in architecture v2 and UX §3.6/§4.13 is replaced by
this joule test. Those documents need updating.

### 2.6 Off, frost floor and safe mode

| Situation | Heat calls | Cool/fan calls | Shown |
|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | "Off" |
| `mode = off`, frost `armed` | Only if the frost floor triggers (§3.6) | none | "Off · frost protection 7°" |
| `mode = off`, frost `active` | W1 `CALLING` with reason `R_FROST` | none | "Off · calling for heat (frost protection)" + alert A60 |
| `mode = cool` or `fan`, frost `active` | W1 per §3.6 (cooling ends first) | Cooling `HELD` with `R_FROST`; G stays on in fan mode | as above |
| `control = safe_mode` | **none, frost included** | none | Alert E21; all off |
| `power = steal_floor` / `uvlo` | none (energy) | none | Dark |

- **Safe mode stays all-off.** There is no frost-only path; the lead and the
  reviewer closed Q-F3 that way.
- In HA, `hvac_mode` stays `off` while `hvac_action` is `heating`, and the
  attribute `call_reason: frost` explains why.
- The frost floor is a supplement. It is not freeze protection (§5.7).

### 2.7 Configuration and commissioning

- Profile, terminals, delivery type, power mode, units, frost settings and
  the dew-point configuration are **installer settings**: PIN-protected on the
  device, and not writable from HA unless the installer allows it.
- Validation: the direct profile needs at least one of W1/Y1; the demand
  profile rejects G. The commissioning check of §2.3 must pass for each
  configured channel, and in C mode the link and setting must agree.
- `control = commissioning` while installer settings are being edited or
  checked: ARM is clear and all outputs are off. Leaving commissioning
  applies boot rules (full lockout, §3.8).

---

## 3. Control behaviour per profile

### 3.1 Modes

| Mode | Direct | Demand |
|---|---|---|
| Heat, Cool, Off | ✓ | ✓ |
| Fan (fan-only) | ✓ only if G is configured | — (no G) |
| Auto | not in v1 [open, UX] | not in v1 |

### 3.2 Direct equipment profile (Mercer Island)

Hysteresis, forced air [proposal; rationale unchanged from v0]:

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
asserted for cooling and fan-only, and with heat only if "fan with heat" is
set by the installer.

Mode changes mid-call (unchanged from v0, using v1 names): Heat→Off and
Cool→Off go through `ENDING` until min-run is met. Heat↔Cool ends the old call
via `ENDING`, then the new one is `WAITING` for `CHANGEOVER` (and `Y_MIN_OFF`
for Y1). Fan→Off turns G off immediately. Cool→Fan: Y1 goes through `ENDING`
and G stays on. Min-run applies to user changes and never to protective stops.

### 3.3 Demand signal profile (Sun Peaks)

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

1. Hardware: reset, UVLO, watchdog, ARM, interlock, break-before-make,
   master trip (independent path) [study §8.2; matrix].
2. `control = safe_mode` → all off (§5.2).
3. Channel faults → latched off per §5 and the matrix.
4. Protective conditions → immediate stop, min-run ignored: dew-point inhibit
   (§4), invalid T_ctrl for cooling, energy stop (§2.4), G not confirmed
   during cooling (§3.5), configuration change, commissioning.
5. Frost floor heat demand (§3.6). It overrides mode, not levels 1–4.
6. Prerequisites and timers (§3.5, §3.2/3.3).
7. User mode/setpoint (local or HA, last writer wins).
8. L2 demand.

### 3.5 Start prerequisites (delta finding 7)

A channel moves to `CALLING` only when **all** of its rows hold in the same full
tick. Otherwise it is `WAITING` (timer rows) or `HELD` (condition rows). The
failing row with the highest precedence sets the reason.

| Prerequisite | W1 | Y1 | G | Kind |
|---|---|---|---|---|
| `control = normal`, ARM set, boot self-test passed this boot | ✓ | ✓ | ✓ | condition |
| Channel configured, not `FAULTED`; master not tripped | ✓ | ✓ | ✓ | condition |
| `BOOT_HOLD` elapsed | ✓ | ✓ | ✓ | timer |
| Own min-off elapsed (`W_MIN_OFF` / `Y_MIN_OFF` / `D_MIN_OFF`) | ✓ | ✓ | — | timer |
| `CHANGEOVER` since the other of W1/Y1 last ended | ✓ | ✓ | — | timer |
| Other of W1/Y1 is `out = off_confirmed` (or `off_unknown` with no AC reference anywhere) for ≥ 2 full cycles | ✓ | ✓ | — | condition |
| `Y_CYCLES` not exceeded | — | ✓ (direct) | — | timer |
| Valid T_ctrl, i.e. source state `fresh` or `stale` (frost: any frost-eligible valid source) | ✓ | ✓ | — (fan-only needs no temperature) | condition |
| Dew-point backstop not inhibiting (if enabled) | — | ✓ | — | condition |
| Energy admission for cooling (steal, §3.7) | — | ✓ | — | condition |
| **Direct + G configured: G `on_confirmed` for ≥ 2 full cycles** | — | ✓ | — | sequence |

**G then Y1 sequence (direct, G configured):**

1. With the Y1 prerequisites met except G, command G on.
2. When G reads `on_confirmed` (≥ 2 full cycles, about 33 ms at 60 Hz), command
   Y1 on in the next fast tick. The effective G lead is ≤ 1 s.
3. If G is not `on_confirmed` within 2 s: G off, Y1 not started, G channel
   fault (E14), and cooling `HELD` with `R_G_NOT_CONFIRMED`.
4. If G is `on_unconfirmed` (no AC reference), Y1 still does not start
   [proposal]: without a confirmed blower call the compressor may run with no
   airflow. This can only happen if every other configured channel is
   unusable as a reference, which is itself alert A71.
5. During a Y1 call, if G becomes `contradicted`: protective stop of Y1
   (min-run ignored) and fault E14.
6. End of the call: Y1 off first, then G after `FAN_OVERRUN`.

### 3.6 Frost floor transitions (delta finding 7)

- `frost = armed` when enabled and a heat output exists. Input: the minimum
  of the valid frost-eligible sources. `FROST_SP`: 7 °C at Sun Peaks, 5 °C at
  Mercer Island [proposal, Q-F4]; hysteresis ±0.5 °C.
- **armed → active** when T_frost ≤ FROST_SP − 0.5 °C:
  - Mode heat: no effect beyond a heat demand that already exists.
  - Mode off or fan: W1 demand with `R_FROST`, subject to §3.5.
  - Mode cool with Y1 `CALLING`: cooling demand ends and Y1 goes through
    `ENDING` (min-run is honoured; a few minutes do not matter for frost).
    Then `CHANGEOVER`, then W1. Cooling stays `HELD (R_FROST)` until frost
    clears. In the demand profile the 60 min changeover applies, unless Q-T3
    sets a different plant rule.
  - Mode cool, Y1 not calling: cooling `HELD (R_FROST)`, W1 per §3.5.
- **active → armed** when T_frost ≥ FROST_SP + 0.5 °C and `W_MIN_RUN` /
  `D_MIN_ON` is met. Then the mode's own behaviour resumes, including the
  changeover back to cooling.
- **Any → none:** with no valid frost-eligible source, frost cannot act. This
  is alert A10, and §5.7 applies.
- Frost never acts in safe mode, `steal_floor` or `uvlo`. In
  `steal_critical`, frost heat continues, because heat calls are allowed
  there [proposal].

### 3.7 Cooling energy admission (steal mode) [later rev; provisional, disabled]

Per study §4.4, cooling without harvest runs on the store under an owner
policy (T_max, features retained, minimum starting energy, visible stop).
Stefan has **not** set T_max. Until he does, steal-mode builds treat
cooling as **disabled**: cooling demand is `HELD (R_POLICY_UNSET)`, which is
shown and reported, never silent. Once T_max is set:

- A cooling call starts only if the burst band holds E(T_max, features) plus
  the control reserve [study §4.4]. Otherwise `HELD (R_CHARGING)`,
  "Cooling waiting · charging".
- At the end of the burst band the call ends as a protective stop (A20).
  `Y_MIN_OFF` follows. Cooling never restarts silently and is never cycled to
  recharge.

`dc_injected` and `c_ok` do not apply this admission.

### 3.8 Reboot and power-loss recovery

Unchanged from v0, using v1 names:

- Outputs are off in hardware during reset and boot. Nothing is requested
  before `BOOT_HOLD` and the boot self-test (§5.5).
- Every boot counts as "every channel just stopped". All min-off and
  changeover timers start at boot. No persisted timestamp may shorten a
  lockout (no RTC is assumed, HD-5).
- Persisted state: mode, setpoints, source selection, alerts (§5.4), reset
  reasons, boot counter, cycle counters, latched faults, re-arm count.
- Reboot loop: ≥ 3 unplanned resets in 30 min [proposal] → A50. If the new
  OTA image is unconfirmed, it is rolled back. If the loop continues on the
  rolled-back image, the device enters safe mode.

---

## 4. Dew-point backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point [req].
The backstop is for other radiant sites, and at Sun Peaks it is a second
line of protection. **This spec does not promise that it will not trip at
Sun Peaks** (delta finding 7). With only a fixed commissioned surface bound,
it can trip on humid days that the valve handles. It also trips whenever its
inputs are too old.

### 4.1 Inputs and maximum ages

Each input has its own **safety maximum age**. This is separate from the
display thresholds (amber, fallback), which do not apply here.

| Input | Source | Max age `DP_MAX_AGE` [proposal] | Rationale |
|---|---|---|---|
| Air T and RH, raw, from the **same** sensor | Built-in SHT4x | 3 min | 3 missed 60 s reads |
| | BLE sensor flagged "humidity source" | 20 min | One missed 10-min read; humidity changes slowly, but the dew point drives a safety stop |
| Surface bound T_surf, measured | Wired probe [HD-7/open] | 3 min | As built-in |
| | BLE probe | 20 min | As BLE |
| Surface bound T_surf, commissioned | Installer value plus a commissioning record (value, basis, who, date) | No age; invalid if the record is missing | Fixed bound |

Dew point is calculated from raw T and RH taken from one sensor in one read.
Self-heating compensation is **not** applied first, because self-heating
moves T and RH together and leaves the dew point almost unchanged (bench check,
HD-6).

Assumption (stated): the humidity of the zone air at the chosen sensor
represents the air at the cooled surfaces of that zone. Main-floor humidity is
not surface-specific. Humidity alone cannot prove the margin.

### 4.2 Margin, hysteresis, enable

`T_dp = Magnus(T_raw, RH_raw)` with a = 17.62 and b = 243.12 °C, and
`margin = T_surf − T_dp`. Sensitivity: about 0.26 °C per %RH at 25 °C and
60 % RH [derived, v0].

| Parameter | Value [proposal] |
|---|---|
| Inhibit when margin < `DP_MARGIN_ON` | 2.0 °C |
| Release when margin ≥ 3.0 °C, continuously for 15 min | Hysteresis 1.0 °C, hold 15 min |
| Enable | Demand profile with radiant cooling: on by default, installer may disable (logged). Direct/forced air: off and hidden. |

### 4.3 Missing or old inputs

If any input is past `DP_MAX_AGE`, faulted, or missing (no commissioning
record), cooling is `HELD (R_DP_INPUT)` with alert A41. That is separate
from `R_DP_RISK` (alert A40). Neither can be overridden from the UI or HA.
Heating is never affected. The backstop never adds a demand.

---

## 5. Faults and responses (aligned to the master-trip matrix)

### 5.1 Two classes

| Class | Rule |
|---|---|
| **Control untrustworthy** → `safe_mode` | All calls off, frost included. Persistent alert. Re-arm per §5.3. |
| **Inputs, network or energy degraded** | Keep controlling on the best valid source. Frost stays armed. Actionable alerts. |

### 5.2 Fault responses keyed to study §8.5 (to be re-keyed to the matrix)

"HW" = independent hardware path. "FW" = firmware's response, which is always
a second path and never the only containment. Deadlines marked [matrix] are
set by hw-electronics; firmware states only its own.

| Study row | Fault | HW containment | FW detection | FW response (deadline) | Latch / re-arm | Test |
|---|---|---|---|---|---|---|
| F1 | CPU hang, peripheral still running | Watchdog → ARM cleared, master open [matrix deadline] | — (FW is hung) | On next boot: reset reason → alert A50 count | ARM re-armed only after self-test | T-F1 |
| F2 | Watchdog stuck "OK" | — | Boot self-test: deliberately miss a kick, expect ARM to clear | Self-test fail → `safe_mode`, E15 | Latched; installer | T-F2 |
| F3 | Interlock output stuck (W1 enabled with Y1 requested) | Master opens on read-back mismatch [matrix] | Y1 REQ while W1 is not `off_confirmed` is prevented by §3.5. Any W1 and Y1 both not `off_*` → mismatch | Clear ARM ≤ 100 ms after full-cycle evidence [proposal]; `safe_mode`, E11 | Latched; installer | T-F3 |
| F4 | Dead-time timer short | — (bench measurement) | §3.5 requires the previous channel `off_confirmed` for ≥ 2 full cycles before the next REQ, so firmware never relies on the RC dead time | — | — | T-F4 |
| F5 | Channel MOSFET short (one or both) | Master opens [matrix] | `contradicted` while off (§2.3) | Clear ARM ≤ 100 ms; channel `FAULTED`, E12/E13/E14 | Latched; §5.3 | T-F5 |
| F6 | Master MOSFET short | Channel switches still control | Boot proof test **[gap G1]** | Proof-test fail → no ARM; `safe_mode`, E10 | Latched; installer | T-F6 |
| F7 | Gate drive secondary stuck on | Master opens [matrix] | As F5 | As F5 | As F5 | T-F7 |
| F8 | TVS short | PTC/fuse only above clearing current **[gap G4]** | Off channel `contradicted` | As F5. Alert says the call **cannot be stopped by the thermostat** if the master is also ineffective. | Latched | T-F8 |
| F9 | TVS open | Avalanche rating | — | — | — | T-F9 |
| F10 | Chop stuck | **N/A: chopping omitted** | — | — | — | — |
| F11 | Store UVLO during a call [later rev] | Supervisor clears ARM at 2.0 V | Band thresholds before UVLO (§2.4) | Calls end in order; alert A20; boot lockout on restart | Auto when energy returns; latched after > 2 in 24 h | T-F11 |
| F12 | Boot glitch | ARM sequence and pin choice | — | REQ low until `BOOT_HOLD` ends | — | T-F12 |
| F13 | Miswire (W/Y swap, R on a call terminal, call wire on C) | C path default-off | Commissioning check (§2.3) and C consistency (§2.4) | `commissioning` blocks ARM; E22 | Installer | T-F13 |
| F14 | Backfeed on an off channel | — | Unexpected pattern, e.g. a one-polarity or out-of-phase reading | Treat as `contradicted` → master trip | Latched | T-F14 |
| — | Commanded on, reads line voltage (switch not conducting) | — | `contradicted` while on | Channel REQ off, `FAULTED` (E12–E14). Do **not** keep commanding (replaces v0). | Latched; §5.3 | [matrix] |
| — | No AC reference (`off_unknown` / `on_unconfirmed`) | — | §2.3 | No trip. A71/A70. Calls continue; UI shows "can't confirm". | Auto-clear | [matrix] |

Replaced from v0: no more "> 5 s before stuck-on", no more "keep commanding a
non-responding output", and no more "no action on inconclusive". Each case
now has a defined response.

Overlap: in normal operation W1/Y1 overlap is **zero** (hardware interlock plus
the §3.5 confirmed-off rule). Firmware takes no credit for containing overlap
in a fault case. Whether any single-fault overlap allowance exists, and how
long it may be, is for the matrix and requirements to define **[gap G3]**.
Firmware's ≤ 100 ms ARM clear is a second path only.

### 5.3 Latch and re-arm authority

| Fault class | Who may re-arm | Conditions |
|---|---|---|
| Channel or master `contradicted`, interlock, watchdog self-test | Installer on the device (service menu, PIN), never HA | Condition gone, boot-style self-test (watchdog miss, master proof test [G1], read-back baseline) passes |
| Second trip of the same class within 24 h | Installer, after a power cycle | As above, with the fault log reviewed on screen |
| Energy stop, A70/A71, sensor and network alerts | Automatic when the condition clears, with hysteresis | — |
| `safe_mode` from a reboot loop or invalid configuration | Installer | Valid configuration and a clean boot |

After any re-arm, boot rules apply (full lockout, §3.8).

### 5.4 Alerts (persisted, shared with UI/HA)

`alert{code, severity, started_at, cleared_at?, acked, report ∈ {not_sent,
sent_to_broker, ha_acknowledged}, reported_at?}` is stored in NVS (A/B with
CRC) and survives restart and power loss (UX §4.17). `reported_at` is set
**only** on `ha_acknowledged` (§7.3).

Proposed code table (hw-ux owns the wording and may renumber):

| Code | Alert | Class |
|---|---|---|
| A10 | No valid temperature: all temperature-dependent calls off (fan-only continues) | degraded |
| A11 / A12 | Built-in sensor fault / BLE sensor lost | degraded |
| A20 | Calls stopped: power (energy stop, UVLO) [later rev] | degraded |
| A21 | No power on the C wire [later rev] | degraded |
| A30 | Update rolled back | info |
| A40 / A41 | Dew-point backstop holding cooling / input too old or missing | degraded |
| A50 | Repeated restarts | degraded → safe mode |
| A60 | Room cold (frost floor active or T below limit) | degraded |
| A61 | Heat demand not effective (§5.7) | degraded |
| A70 / A71 | Can't confirm calls / no 24 V detected on outputs | degraded |
| E10 | Master cut-off fault | untrustworthy |
| E11 | Interlock fault | untrustworthy |
| E12 / E13 / E14 | W1 / Y1 / G output fault | channel |
| E15 | Watchdog self-test failed | untrustworthy |
| E20 | Installer configuration invalid | untrustworthy |
| E21 | Safe mode | untrustworthy |
| E22 | C wire / link / settings mismatch, or commissioning failure | untrustworthy |

### 5.5 Persistence, OTA self-test

- NVS records (installer A/B, user A/B, alerts, counters) carry a schema
  version, a sequence number and CRC32. Both user copies bad → defaults plus
  an info alert; control continues. Both installer copies bad → E20,
  `safe_mode`.
- Writes are debounced (30 s) and chunked (§1.2 blocking budget).
- Boot self-test: settings valid, watchdog miss test (F2), master proof test
  (F6, [G1]), read-back baseline consistent with the commissioning record, a
  built-in sensor read. An OTA image is marked valid only after this passes
  and the control loop then runs 10 min with no fault of the untrustworthy
  class. Otherwise: rollback, A30.

### 5.6 Gaps the hw-electronics matrix must close

| Gap | Needed |
|---|---|
| G1 | An **observable** master proof test. With the channels off, the voltage across them does not show a shorted master (delta finding 12). A read-back point between the master and the channel switches, or an equivalent, plus the firmware sequence and pass criteria. |
| G2 | The trip source and deadline for each row. Which faults the independent hardware path trips on its own, and which need firmware. The firmware ARM-clear deadline (proposed ≤ 100 ms) must be accepted or replaced. |
| G3 | Whether any single-fault W1/Y1 overlap allowance exists, its bound, and the bench criterion (T-F3 currently allows a half-cycle that full-cycle diagnosis cannot prove). |
| G4 | A shorted TVS on a normal coil may not clear the fuse. Containment, and the honest alert text, when neither the master nor the fuse removes the call. |
| G5 | Read-back `t_settle` after REQ edges, and the AC-reference rules: which sense points qualify (harvester sense, R–C sense), with what thresholds. |
| G6 | Master trip latch: hardware-latched until firmware re-arm, or re-armable by firmware alone? This spec assumes hardware-latched, with re-arm only through the ARM sequence after self-test. |
| G7 | Absent or unconfigured channels: confirm the hardware treats them the same way (no master trip from an unloaded G). |

### 5.7 Per-site response and limits

| Event | Mercer Island (direct, steal, occupied, mild) | Sun Peaks (demand, C, may be unoccupied, freeze risk) |
|---|---|---|
| Thermostat power loss | Outputs off (hardware). Nothing to do or report. | Same. **Freeze risk not managed by the thermostat.** |
| Power returns | Boot hold, full lockout, persisted mode resumes | Same; frost armed after boot hold |
| C lost | — | `c_lost`: control on the store, one alert publish, no stealing; then `steal_floor` → all off |
| Repeated reboot | Rollback, then safe mode (all off) | Same. **Freeze risk.** |
| Bad user settings | Defaults, frost armed, info alert | Same; installer frost setting kept |
| Bad installer settings | E20, safe mode | Same. **Freeze risk.** |
| Selected sensor stale | Fallback (§6.4) | Same |
| No valid temperature | A10: temperature-dependent calls off, fan-only continues | A10. **Freeze risk** unless HD-7 exists |
| Output contradicted (short, stuck, not conducting) | Master trip and/or channel latched per §5.2; installer re-arm | Same. If the master cannot remove a stuck W1, heat demand continues (plant limits apply) |
| No AC reference | A71; calls continue unconfirmed | Same |
| Furnace / plant lockout | Not detectable; A61 after 45 min | Not detectable; A61 after 6 h, A60 |
| Wi-Fi / HA lost | Control unaffected; no remote alerts | Same; **no remote alerts from the thermostat** |
| Energy stop [later rev] | Cooling ends at `steal_critical`, all at `steal_floor`; A20 | N/A while C present |

A61 (heat not effective): heat `CALLING` for 45 min (forced air) or 6 h
(radiant) [proposal] with a T_ctrl rise < 0.2 °C → alert only; the call
continues.

**What the thermostat cannot guarantee:**

1. Heating or alerting while it has no power, is resetting, is in safe mode,
   or has no valid temperature.
2. That any equipment runs. Read-back shows its own switch (§2.3), and
   `on_unconfirmed` does not even show that.
3. Detection of equipment lockouts, or of pipes freezing where it has no
   sensor.
4. Alert delivery without Wi-Fi, HA, the site uplink and a notification path.
   `ha_acknowledged` means HA processed the alert, not that a person was told.
5. That all outputs off is thermally safe at an unoccupied cold site.

**Sun Peaks installation hold** until independent freeze protection and
alerting, a named responder and a maximum notification time are verified
[req; site hold remains].

---

## 6. BLE room sensors

### 6.1 Per-sensor state machine (unchanged structure, bounded windows)

| State | Behaviour |
|---|---|
| `ACQUIRING` | At pairing (or at boot with C/DC power): scan until 2 adverts with distinct packet ids give a period P and a phase; ≤ 3 min; one scan serves every sensor. In steal mode at boot: one wide scan charged to the bucket. |
| `TRACKING` | One window per read interval R at the predicted time. Window 2 s nominal; widened to at most **4 s** with drift [study]. P is re-estimated as the median of the last 8 intervals. |
| `MISSING` | Up to 2 retries in the same cycle at +P, each ≤ 4 s, paid from the bucket. If the bucket is empty, the cycle counts as missed. |
| `REACQUIRING` | After 2 consecutive missed cycles: a wide scan of P + 10 s (≈ 70 s) that serves all sensors, subject to the cap (steal: ≤ 1 per 2 h, none in Reduced). |
| `LOST` | Backoff 2 h → 4 h cap in steal mode; 10 → 60 min with C or DC power [proposal]. |

If keeping a window ≤ 4 s would need a phase uncertainty larger than the
window, the sensor goes to `MISSING` rather than opening a wider window.

### 6.2 Freshness and availability targets (for bench B-tests)

| Target | Steal | C / DC |
|---|---|---|
| Read interval R | 10 min | 2 min [proposal] |
| Fresh-read fraction per sensor in range | ≥ 95 % of cycles | ≥ 98 % |
| `FALLBACK` events per sensor | ≤ 1 per week | ≤ 1 per week |
| BLE average energy | ≤ 11.2 mW (bucket) | thermal budget [HD-9] |

These are targets to measure (HD-8), not claims.

### 6.3 Thresholds (display and control; dew point uses §4.1)

| Threshold | BLE (R = 10 min) | Built-in |
|---|---|---|
| `STALE` (amber) | > 25 min | > 3 min |
| `FALLBACK` (not used for control) | > 45 min | > 5 min, 3 I²C errors, or out of range |
| Lost alert | > 2 h (A12) | at `FALLBACK` (A11) |

With C/DC power and R = 2 min, the BLE thresholds scale: amber at > 5 min,
fallback at > 9 min, lost at > 30 min [proposal].

### 6.4 Packets, selection, fallback

As in v0: dedupe by BTHome packet id; range and rate-of-change checks;
encrypted BTHome supported (Q-B2); identity by MAC address (stability to be
verified, HD-8). The control set is averaged over sources below `FALLBACK`,
and a change in membership is blended over 10 min (not for frost or dew
point). Fallback order: control set → backup BLE → built-in → A10.

---

## 7. Home Assistant contract

### 7.1 Method (settled as a proposal, delta finding 15)

**MQTT discovery is firmware's proposal for Gate 2, not a final choice.** The
lead decides, conditional on a broker at both sites (Q-HA1). Architecture v2
both "selects MQTT" and "leaves the method open"; that is a defect for the
lead to fix.

| Criterion | ESPHome native API | MQTT discovery | Custom HA integration |
|---|---|---|---|
| Device firmware | ESPHome firmware, or reimplementing its API in ESP-IDF [assumption: no stable third-party spec; not verified] | `esp-mqtt` in ESP-IDF; JSON | Any protocol we design |
| Fits ESP-IDF + LVGL plan | Only by switching framework to ESPHome (architecture change) | Yes | Yes |
| Extra infrastructure | None | MQTT broker at each site [Q-HA1] | None |
| Availability | Connection-based | Availability topic + LWT + `power_saving` reason; broker keeps last state | Custom |
| Stale commands | Low: live connection only | Low with §7.3 rules | Our design |
| End-to-end alert acknowledgement | Not built in | Needs the HA ack automation (§7.3) | Built in, our design |
| Effort / maintenance | Low if all-ESPHome, high otherwise | Low–medium (+ one HA automation package) | High (Python integration tracking HA releases) |
| Works without HA (other tools, logging) | No | Yes | No |

Reason for the proposal: it fits ESP-IDF + LVGL, survives device sleep with a
broker-held last state and explicit availability reasons, and needs only one
small HA automation for acknowledgements. Reconsider ESPHome only if the
framework changes. Custom integration: not for v1.

### 7.2 Availability, latency, reconnect

| `ha_link` | Meaning | HA sees | Bound [proposal; measure] |
|---|---|---|---|
| `online` | Associated, MQTT connected, light sleep | available | Command → state echo ≤ 3 s p95 at DTIM 3 |
| `shed` | Radio off by the power manager (Reduced/Critical/c_lost) | unavailable, `reason: power_saving` published before shedding when the energy check allows | Steal Reduced: reconnect at least every 30 min to publish state and heartbeat if admitted. Critical/Floor: unbounded (energy). |
| `lost` | Unplanned (AP loss, crash, power loss) | unavailable via LWT | Broker detects ≤ 1.5 × keepalive. Keepalive 60 s → ≤ 90 s. |
| `reconnecting` | Backoff | unavailable | 30 s doubling to a 5 min cap (steal) / 60 s (C, DC). Unavailable ≤ cap + association after the AP returns. |

- Heartbeat: a `last_seen` publish every 5 min while `online`. HA (and,
  recommended, an external monitor) alerts when it is > 15 min old. A heartbeat
  monitor that runs on the same HA/uplink is **not independent** (§5.7).
- Resync on reconnect: publish the full state and all active alerts first,
  then subscribe to commands. Device state wins.

### 7.3 Commands: freshness and end-to-end acknowledgement

Freshness (HA → device):

1. Transport: command topics are not retained, the device uses a clean session
   (nothing is queued while it is away), and retained messages found on
   command topics are ignored and cleared. If MQTT 5 is available, HA's
   `message_expiry_interval` is 30 s [HA MQTT climate docs, accessed
   2026-12-10].
2. Payload: HA command templates add an issue timestamp
   (`{"v": …, "ts": <unix>}`) [assumption: HA command templates can render
   the current time; verify]. With SNTP synced (offset known to ≤ 2 s),
   the device rejects commands with `ts` older than 30 s or more than 5 s in
   the future (`rejected_stale`). If the device is not synced, it relies on
   rule 1 alone and flags `freshness: transport_only`.
3. Validation: setpoint within the installer range, mode installed for the
   profile, not installer-locked, ≤ 1 setpoint change per 2 s (coalesced).
   Failures publish `rejected_*` events (out_of_range, not_installed, locked,
   rate, stale) and the current state is re-published.

Acknowledgement (device → HA), **labelled honestly**:

| `report` level | Evidence | UI/HA wording |
|---|---|---|
| `not_sent` | Not connected | "Not reported" |
| `sent_to_broker` | QoS 1 PUBACK from the broker | "Sent · not confirmed by Home Assistant" |
| `ha_acknowledged` | The device received `…/ack` carrying the alert id, published by the repo-provided HA automation (package) when HA processes the alert | "Reported to Home Assistant at hh:mm" |

- Broker receipt does **not** prove HA receipt. `reported_at` and "Reported"
  require `ha_acknowledged`.
- The HA ack automation is part of the integration deliverable. Without it the
  device never shows "Reported". `ha_acknowledged` means that HA processed the
  alert, **not** that a person was notified. No UI or HA text claims the
  owner was notified.
- HA's MQTT birth message (`homeassistant/status online`) shows only that
  HA's MQTT client is connected. It is used to re-publish discovery and state,
  never as an acknowledgement.
- State (not alerts) needs no acknowledgement. HA displays the state the
  device publishes, never an optimistic state.

### 7.4 Precedence, entities

Last writer wins, ordered by device receive time, with attribution
(`last_change`). HA cannot bypass precedence levels 1–6 (§3.4), cannot re-arm
latched faults (§5.3), and cannot change installer settings unless the
installer allows it.

| Entity | Direct (G) | Direct (no G) | Demand |
|---|---|---|---|
| `climate` `modes` | off, heat, cool, fan_only | off, heat, cool | off, heat, cool |
| climate `action` (= `CALLING` on some channel; HA values off/idle/heating/cooling/fan) | ✓ | no `fan` | no `fan` |
| Attributes `call_confidence` (confirmed/unconfirmed), `call_reason` (demand/frost) | ✓ | ✓ | ✓ |
| Control T, humidity, source id, source age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, backstop state | — | — | ✓ if enabled |
| Per-channel `call` state + `hold` reason + `remaining_s` | W1, Y1, G | W1, Y1 | W1, Y1 |
| Per-channel `out` confidence (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Frost state and setpoint (read-only unless installer allows) | ✓ | ✓ | ✓ |
| Problem binary sensor per alert class; alert list with `report` level | ✓ | ✓ | ✓ |
| `power`, `ota`, `ha_link` reason, `control` (normal/safe_mode/commissioning) | ✓ | ✓ | ✓ |
| Heartbeat `last_seen`, RSSI, firmware version, update entity | ✓ | ✓ | ✓ |

No fan entity, fan mode or fan attribute exists anywhere without G. No
`fan_modes` in v1 unless Stefan wants fan-with-call (UX Q2). Entity
descriptions say "thermostat call", not equipment state.

---

## 8. Hooks for predictive early shut-off (later)

Unchanged from v0: L2 is a replaceable pure function. `R_PREDICTIVE_STOP` is
reserved. A predictive stop cannot shorten `D_MIN_ON` or a min-run, and cannot
suppress frost. L1 publishes a filtered dT/dt with a confidence. A 7-day
5-minute history goes to HA for model fitting. Hints from HA expire, and a
missing hint means non-predictive behaviour. The UI shows the predictive state
as "Not calling · anticipating", never as a bare idle below setpoint.

---

## 9. Hardware dependencies and tests

### 9.1 Needs from hw-electronics

| ID | Need |
|---|---|
| HD-1 | Outputs off in hardware during reset, boot, UVLO, sleep without kicks, and watchdog timeout. TPS3430 window limits. Firmware-readable ARM and WDO state. |
| HD-2 | W1/Y1 interlock with ≥ 50 ms break-before-make [study]. |
| HD-3 | Read-back: polarity outputs, `t_settle`, AC-reference sources and thresholds (G5), and an IRQ line for a change of mismatch state. |
| HD-4 | Power-state table: band thresholds, hysteresis, E_x per burst, E(T_max, features), restart threshold, and the ADC channel for stack voltage. |
| HD-5 | Confirm there is no battery-backed RTC. |
| HD-6 | Humidity accuracy, and self-heating at the sensor tab. |
| HD-7 | Optional coarse frost-temperature element and an optional surface/supply probe input. |
| HD-8 | Bench: Shelly advert period and jitter, MAC stability, window hit rate with Wi-Fi associated. |
| HD-9 | C/DC-mode thermal budget for BLE duty and screen time. |
| Matrix | Gaps G1–G7 (§5.6). |

### 9.2 Deterministic host tests (CI, no hardware)

1. **State map:** every `call[ch]` transition, including WAITING↔HELD with
   timers and conditions overlapping; `out[ch]` for every row of §2.3; an
   unconfigured channel never trips anything.
2. **Prerequisites:** each §3.5 row is blocked in turn → correct state and
   reason; the G-then-Y1 sequence, including G not confirmed within 2 s and G
   contradicted mid-call.
3. **Timers and hysteresis** at boundaries (t−1 s, t, t+1 s) for both profiles.
4. **Frost:** every mode × frost transition, including mid-cooling
   (`ENDING` → `CHANGEOVER` → W1) and the return; frost disabled in safe mode.
5. **Power states:** every §2.4 row and edge with hysteresis, including C loss
   (no switch to stealing), `c_mismatch`, energy stop order, restart lockout,
   and `R_POLICY_UNSET`.
6. **OTA:** the §2.5 decision table; a demand during download aborts it; no
   restart with any call active; rollback; schema compatibility.
7. **Scheduler:** with a simulated clock, the fast tick kicks only when the full
   tick is ≤ 12 s old; injected blocking of 500 ms is tolerated and 1.6 s
   causes a missed kick (expected watchdog); kick-period jitter stays within
   the window; the build-time check rejects any peripheral route to WDI/ARM.
8. **Fault responses:** every §5.2 row via the output model, with latch and
   re-arm authority (installer only; never HA); the 24 h second-trip rule.
9. **Dew point:** Magnus reference values; margin hysteresis and hold; each
   input crossing `DP_MAX_AGE` separately; a missing commissioning record.
10. **BLE:** simulated advert streams with jitter, drift and gaps; window
    ≤ 4 s; bucket accounting; ≤ 1 wide scan per 2 h; none in Reduced.
11. **HA:** a simulated broker with retained and queued commands (never
    applied), stale `ts` rejected, `transport_only` when unsynced, the
    `report` levels (PUBACK ≠ ack), resync order, and per-profile discovery.
12. **Persistence:** CRC and torn-write cases for every record.
13. A regression test with every bug fix, for its class.

### 9.3 Only target, HIL or bench can show (reported separately)

- Outputs off during reset, boot, UVLO, sleep and watchdog; interlock and
  break-before-make; master trip timing and the proof test (T-F1–T-F14).
- Watchdog not fed by a peripheral; real flash-erase blocking compared with
  the 500 ms budget; fast-tick energy.
- Read-back decisions on real AC with coil and electronic loads; settling;
  AC-reference behaviour.
- Energy and power-state transitions on a real store [later rev]; on the first
  bench, DC-injected only.
- BLE hit rate (HD-8); dew point compared with self-heating (HD-6); HA latency
  and LWT timing on a real AP and broker; OTA power-loss rollback.
- Anything with real equipment needs Gate 5/6 authorization. None is given.

---

## 10. Open questions

Carried over from v0 and still open: Q-F1/Q-F2 (Sun Peaks freeze
protection, responder and notification time; this is a site hold), Q-F4
(frost setpoints), Q-F5 (coarse frost sensor), Q-T1 (OEM timers and the
furnace fan behaviour), Q-T2 (min-run on user Off), Q-T3 (zone/plant
reversal), Q-DP1/Q-DP2 (Sun Peaks surface bound and representative humidity),
Q-HA1 (broker and MQTT 5 at both sites), Q-HA2 (guest and HA locks),
Q-B2 (BLE encryption).

Closed or changed in v1:

- Q-F3: closed. Safe mode is all-off (lead and reviewer).
- Q-B1: changed. Faster steal-mode reads are withdrawn. The remaining question
  is whether Mercer Island forced air should control from the built-in sensor
  during calls.

New:

| ID | Question |
|---|---|
| Q-P1 | T_max and the features kept for steal-mode cooling (study §4.4). Until answered, steal-mode cooling is disabled (§3.7). |
| Q-HA3 | Accept that "Reported to Home Assistant" needs the repo-provided HA ack automation, and that without it the device shows "Sent · not confirmed"? |
| Q-HA4 | Can HA MQTT command templates render the current time? To be verified in a test HA before relying on payload freshness. |
| Q-M1 | Matrix gaps G1–G7 (§5.6), for hw-electronics. |
