# Control specification (draft v11.1)

Status: **proposal by hw-firmware for Gate 1** (issue #1). Specification
only. No firmware exists. Nothing has been built, simulated or measured, and
no hardware or HVAC equipment has been touched.

Target: **ESP32-S3** with a QSPI 480 × 480 panel that has on-panel frame
memory and an external SPI ADC (lead ruling on power5; pa §8.2), ESP-IDF +
LVGL. The documented alternative is **ESP32-P4 + ESP32-C6** (radio as a
co-processor). Nothing in L1–L3 depends on the choice; L4 and the radio
glue would change (§1.1).

**v11.1 (2026-12-10 Pacific)**, on `docs/gate1` @ 8bc958f: aligned to
**power-architecture v6.1** (§9.1 v6.1 items; answers Q-K1–Q-K3) and
bench-plan v7.1, with the lead's rulings on them:

- **Kick arbiter** (Q-K1 / HD-18 closed): `KICK_BUSY` and `KICK_WAIT` are
  readable. Read-back after a command allows **≈ 0.75 s** for the kick queue
  (`settling` while `KICK_WAIT` or `KICK_BUSY`). `KICK_BUSY` stuck high is
  new **`F_KICK_ARB`** (E28, INSTALLER, "frost backstop cannot heat").
  Keeping TX and flash erases out of a kick slot is optional margin (§1.4).
- **`V_KS_FAULT` clear** (Q-K2 / HD-19 closed): clear address **15** (ARM =
  0). The ACK re-arm order is **15 → 2 → dynamic PCT**. The v11 POR-only
  proposal is dropped. The boot selectivity test covers addresses 1–15;
  address 0 clears nothing.
- **Idle terminal classification** (Q-K3 closed; lead: TS_HI accepted):
  each terminal has `TS_x` and a ratiometric `TS_HI_x`. `TS_HI_x` is read
  first: 1 → `F_EXT_ENERGISED` (E27); `TS_x` ∧ ¬`TS_HI_x` → M16 (W1 and G
  only); `TS_x` = 0 ∧ `TS_HI_x` = 1 → `F_READBACK_HW`. This replaces v11's
  "TS at idle → external, never M16" rule, which would have called every
  open W1 or G external. Call checks use `TS_HI_x`.
- **Open Y1 is not detectable at idle**, so `F_OPEN_Y1` is removed (E13
  keeps `no_response`, `short` and `welded`). Open Y1 is found only by the
  commissioning cool test and by M15 (new A61 kind `cool`) (lead ruling).
- **Backstop blocked while Y1 is powered from outside** (BS_EN has
  ¬`TS_HI_Y1`; lead ruling): `frost_backstop = blocked{ext_y1}`.
- Status register **77 bits** in ten stages (v11 said ≈ 68). The late bound
  is **≤ 80 ms** (calculated 79 ms). pa §5.10 row 5 now says the block is G
  only, matching §5.3.
- **UX v9 §8.9 items 1–6** (lead rulings): the E27 backstop line is live
  (never a fixed "still armed"); offline is unknown, never "unpowered"; a
  bridge raises E27 only; `F_KICK_ARB` = E28 (installer,
  `blocked{kick_arb}`); E27 on Y1 → `blocked{ext_y1}`; A61 kind `cool`
  "Cooling call not cooling the room" for both profiles. Q-K4 and Q-K5
  closed.
- UX-visible changes are U67–U72 in §10.

**v11 (2026-12-10 Pacific)**, on `docs/gate1` @ dae1fdc: aligned to
**power-architecture v6** (§9.1, items 1–13) and bench-plan v7, answering
delta review #3 F8 (and F5 for this document), with UX v8 §8.9 items 1–5
as ruled by the lead:

- **Addressed clears** (pa §5.8): the broad strobes `CLR_BLK`, `CLR_YPF`,
  `CLR_BS` and `CLR_PFH` are gone. Firmware writes a 4-bit address and one
  strobe into a 1-of-16 decoder; each address reaches one latch with its own
  hardware gate (clears 1–14; table in §5.3). There is **no "clear all"**.
  The boot latch test clears one address at a time and checks selectivity
  (§5.5).
- **Coil rail and `RAIL_DROP`** (pa §3.5 path (b), §5.12): coils run from
  AC only. W1, G and a backstop call ride through a gap only while V_bus
  ≥ 15 V (≈ 76 ms at full load); a longer gap drops every relay **without
  an MCU reset**, the sequencer re-kicks on AC return, and the `RAIL_DROP`
  latch records it. Firmware logs it, restarts the compressor min-off and
  clears it with address 14 (§2.4). Path (b) ends every call and the
  backstop ≤ 1.40 s after an R–C loss, independent of ACS, the hold timer
  and the MCU; the v10 "double fault" text and the 6 °C backstop release
  reference are removed.
- **Transfer** (pa §5.3, §5.12): `SEL_d` no longer has ¬GAP; K_S moves only
  with RH and HC proven dead (`TRANSFER_OK`); every heat↔cool transfer drops
  G for ≤ 0.30 s. Firmware treats that as normal (§2.3). The M2 W1 pulse
  bound is **≤ 10 ms**, K_S-supply faults only, latched `BLOCK_Y1`.
- **`PCT_VALID`** is a hardware signature latch, not elapsed time (§2.3).
- **Backstop** (pa §6, v6): `BS_CALL` and M22 exclude the self-test window;
  the self-test is refused while `BS_REQ` is set; phase A/B expectations
  include `BS_PERMIT2` and `BS_PWR`; `INJ_ON` outside a test → M21; M10 does
  not block the backstop (justified in pa §5.9).
- **New status bits** `CR_EN`, `RAIL_OK` (replaces `V_COIL_OK`), `V_KS_PG`,
  `TRANSFER_PENDING`, `PCT_VALID`, `RH_DEAD`, `HC_DEAD`, `BS_PERMIT2`,
  `BS_PWR`, `INJ_ON`, `RAIL_DROP`, `V_KS_FAULT` (≈ 68 bits). The lead also
  named `KICK_BUSY`; pa §5.8 does not list it as a readable bit (Q-K1).
- **Fault-model bounds** (pa §5.11) replace the "≤ 30 ms overlap" text:
  overlap 0; an unrequested terminal ≤ 60 ms once, then latched; a requested
  terminal ≤ 79 ms late once, then latched. **`F_EXT_ENERGISED`** (pa §5.10
  row 21, out of model) is new **E27**. P7 is redefined (ARM = 1, no
  request, injection at the ACS input).
- **F8: one shared enum and permission table** (§2.11): raw request versus
  hardware permission versus confirmed terminal, plus `unknown` and
  `offline`, and the wording rules for "still armed" and "outputs off".
  M6 row 5 "allowed after" is spelled out (§5.3). HA delivery is
  best effort; the durable trip record and reconnect state are separate
  from transmission, with tests (§7.3, §9.2 group 13).
- **F5:** the 4.04 VA figure and the ride-through margins are provisional
  until bench P1 / P8 (§1.4, §2.4).
- **UX v8 rulings:** 30 % backlight cap with four coils once the cell is
  `ready` (25 % while charging); A68 is a warning and follows the ntfy
  level; a welded G at idle blocks the backstop (pa §5.9 row 1); room-air
  threshold fields after TH3; A60 cold limit default 7 °C / 45 °F. Q-S1:
  yes. Q-F9 and "no boot test of the inhibit half": accepted (lead).
- UX-visible changes are U55–U66 in §10.

**v10** (on 4c72ba6) aligned to power-architecture v5.2: governor
backlight-only; `CHG_INH_HW` cross-check (A25); backstop 3.0 / 5.0 °C,
confirm 7.0 °C, `FROST_SP_MIN` 5.0 °C / 41 °F; NTC ADC reads and the
trip-point log; V_KS failure → M7 / `BLOCK_Y1`.

**v9** (on a2ecadd) aligned to power-architecture v5 and bench-plan v6, with
the queued lead rulings and UX v7 §8.9 items 1–7. Its points that still
apply:

- **Every "pending power5" marker is resolved.** §5.6 now records how
  P5-1…P5-9 closed. The hardware facts are pa v5's:
  - relays K_M (master), K_C (call contact), K_S (force-guided heat/cool
    steering, lead ruling) and K_G;
  - one sequencing value **t_bbm = 60 ms ± 15 %** (≥ 50 ms);
  - continuous idle weld detectors, the release check, the dynamic
    pre-close test (PCT) and coil-continuity bits;
  - the status chain (its clears are addressed since v11).
- **Fault matrix re-keyed** (§5.2): M9, M13, M19 and M20 are retired; M4 is
  the sequencer fault; M5 is the weld / idle detector; M6 deadlines are
  ≤ 32 / ≤ 60 ms; M12 is PRESENT only; M21 (backstop sensor) and M22
  (backstop fail-on) are new. The blocking-scope table follows pa §5.9,
  backstop column included.
- **Frost backstop, firmware side** (§2.10), to pa §6:
  - it reads `BACKSTOP_CALL`, `BS_REQ`, `BS_BLOCKED`, `BS_FAULT` and
    `BS_DISABLE`;
  - it persists `BACKSTOP_TRIPPED` before clearing it (v11: clear address
    12);
  - it runs a daily `BS_TEST`, which can only make the backstop see cold;
  - it alarms when the backstop is blocked outside a test, and when the
    backstop calls while the main sensor reads > 7 °C (v10);
  - it shows and alerts the **BS_DISABLE jumper** (new A63).
- **Admin "frost off" disables only the firmware frost call.** Only the
  installer jumper disables the backstop (lead ruling).
- **Firmware charge governor** (§1.4, lead ruling; backlight-only in v10).
  It is never a safety function and never blocks or delays a call.
- **Hold-up cell 18 F** (lead ruling). The time-to-ready limit for A23 (M17)
  is 30 min, and the C_est threshold is 9.2 F. The backlight is dimmed to
  ≤ 20 % at AC_FAIL.
- **Relay operation counters** per relay, logged (§3.2).
- **Roles and PINs** (§2.7):
  - PIN lockout;
  - the installer can reset the admin PIN;
  - installer PIN recovery uses the recessed reset button (HD-15);
  - new alerts A67 and A68.
- **Equipment observation check:** prompted and skippable. A skip is
  recorded and leaves the reminder A66 (Q-C3 ruling).
- **ntfy direct push** from the device (§7.6; Q-F1 answered).
- **Primary HA client** for the offline icon. Frost limits in °F are
  published in `capabilities` (41–53 °F).
- **A62 `after_the_fact`** carries the window in which the call happened.

Earlier revisions (v1–v8) are in git history. Their rulings that still
apply are cited where they are used.

Inputs (`docs/gate1` @ dae1fdc):

- [requirements](requirements.md) (dae1fdc);
- [architecture](architecture.md) (dae1fdc);
- [UX v8](ux-direction.md);
- [bench plan v7](bench-plan.md);
- [power-architecture v6](power-architecture.md);
- delta review #3 (issue #1 comment 7601134927), F5 and F8.

Tags:

- **[proposal]**: firmware's starting value with its rationale, not a fact.
- **[req]**: `requirements.md`.
- **[pa §n]**: power-architecture v6, section n.
- **[derived]**: calculated here, with the working shown.
- **[open]**: listed in §10.
- **Mn**: a row of the pa §5.9 fault matrix. Row IDs are stable; retired
  rows stay retired.
- **Bench IDs** (P, I, W, R, BS, RB, TH, T-F, B) are bench-plan v7.1's.

"Call" or "demand" means that the thermostat commanded its output.
Read-back shows the state of the thermostat's own relay contacts. No state in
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

  Firmware's needs are listed as **HD-n** (§9.1); how the power5 items
  closed is in §5.6.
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
            [power manager] hold-up, AC loss, charge governor (§1.4, §2.4)

 outside firmware: [hardware frost backstop] ─► K_M + K_C ─► W1 via the interlock (§2.10)
```

- Only L3 writes L4. L2 cannot bypass L3. L3 can remove a demand at any time
  for a protective reason, delay one for a timer or prerequisite, and add heat
  demand only for the frost floor (§3.6).
- L1–L3 work on **logical channels** W1, Y1 and G. Only L4 maps them to the
  relays (§2.3: W1 = K_M + K_C; Y1 = K_M + K_S + K_C; G = K_M + K_G) through
  the hardware sequencer pins `REQ_W1`, `REQ_Y`, `REQ_G` and `ARM` [pa §5.3].
  Firmware never drives a relay coil directly; the sequencer owns the order
  and t_bbm. This keeps the v2 adapter open (§2.8).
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

The watchdog contract is unchanged in power5 and v6 [pa §5.4: TPS3430, same
window and WDI rules]. Status-chain names and the addressed clears are pa
v6's [pa §5.8].

| Activity | Period / trigger | Work | Gates WDI? |
|---|---|---|---|
| **Fast tick** | every **1.0 s**; the timer is re-anchored to the previous WDI falling edge | Check ARM and REQ pin state against the L3 command. Read the status chain (**77 bits**, ten stages [pa §5.8, v6.1]) and check its integrity bits (fixed 1 / fixed 0; mismatch → `F_READBACK_HW`): power (`PF`, `AC_FAIL`, `VIN_OK`, `CR_EN`, `RAIL_OK`, `V_KS_PG`, `CHG_INH_HW`), control (`DRV_x`, `KS_POS`, `TRANSFER_PENDING`, `PCT_VALID`, `KICK_BUSY`, `KICK_WAIT`), senses (incl. `TS_HI_x`, `RH_DEAD`, `HC_DEAD`), `COIL_OK_x`, the latches (incl. `RAIL_DROP`, `V_KS_FAULT`) and attribution bits, PRESENT (M12), and the backstop group (`BACKSTOP_CALL`, `BS_REQ`, `BS_BLOCKED`, `HOTx`, `OPENx`, `NTC2_CONFIRM`, `BS_DISABLE`, `BS_TEST_ACTIVE`, `BS_PERMIT2`, `BS_PWR`, `INJ_ON`, `BACKSTOP_TRIPPED`, `BS_FAULT`; §2.10). Latches are only read here; they are cleared only by their addressed clears under their hardware gates (§5.3). AC_FAIL / V_AC and PF / V_bus cross-checks (§2.4). Run one timer step. Run the charge governor (§1.4). Check that the last full tick is ≤ 12 s old. Then emit one WDI pulse (contract below). | Yes, last step |
| **Full tick** | every **10 s** and on events, run inside a fast tick | L1 evaluation (sensor values and ages), L2 demand, L3 supervisor, L4 command, state-map publish to UI/HA queues | The fast tick refuses to kick if no full tick has run for > 12 s |
| Event ticks | sensor reading, user or HA command, hardware-trip IRQ, AC_FAIL/PF IRQ, power-state change, BLE result | Full tick at the next fast tick (≤ 1 s); a trip or AC_FAIL/PF IRQ is timestamped in its ISR and handled at once (§2.4) | — |
| Built-in T/RH read | 30 s [proposal] | I²C read inside a full tick | — |
| Hold-up housekeeping | every full tick | V_SUP, cell NTC, `CHG_INH` (hot cell only, §2.4), `CHG_INH_HW` cross-check (§1.4); `RUN_HOLD` is set once at boot and never toggled here | — |
| Backstop NTC ADC | every full tick, plus a read on each `BS_REQ` edge seen in the fast tick | NTC1/NTC2 through 10 MΩ followers on the external SPI ADC, ± 0.25 K read chain; plausibility, display and trip-point logging only (§2.10) [pa §6.7] | — |
| BLE windows | §6 | Radio | — |
| Wi-Fi | ESP-IDF automatic light sleep, DTIM 3 (for self-heating, §1.3) | — | — |

Watchdog service (**F18; WDI contract per [pa §5.4]**). The TPS3430 acts only
on a **falling** WDI edge (CWD open, SET0 = SET1 = 1 strapped): an edge earlier
than tWDL (680–920 ms) or none before tWDU (1360–1840 ms) asserts WDO, which
clears ARM (M1). v4.2's "toggle per tick" gave an edge only every 2 s and is
withdrawn.

| Item | Firmware rule [pa §5.4 contract] |
|---|---|
| Idle level | WDI **low** between kicks (pull-down; low through reset and boot) |
| Kick | one pulse per valid fast tick: drive high, busy-wait, drive low; width **10–100 µs**; exactly **one falling edge per tick**. The three steps run with interrupts masked (≤ 100 µs) so an ISR cannot stretch the pulse past 100 µs. |
| Edge spacing | target **1000 ms** falling-to-falling; never **< 950 ms** after the previous edge (the tick waits) |
| Late tick | if the kick would fall **> 1300 ms** after the previous edge, firmware emits **no** edge and lets WDO fire (M1). It never "catches up" with an early or doubled edge. |
| First kick | after the TPS3430's tRST, and only after the first complete fast tick of the boot |
| Source | the control task's GPIO write only; no LEDC/RMT/MCPWM/GPIO-matrix route (build-time check below) |

- WDI is a plain GPIO that only the control task drives, as the last step of a
  fast tick whose checks passed [pa §5.4]. No peripheral, ISR or other task
  drives it.
- **Build-time route check** [pa §8.2]. No LEDC/RMT/MCPWM/GPIO-matrix route
  may reach the direct GPIOs `WDI`, `ARM`, `REQ_W1`, `REQ_Y`, `REQ_G`,
  `RUN_HOLD` or the 74HC595 `OE`. The clear address (4 bits) and clear
  strobe, and the low-rate outputs (`BS_TEST`, `TEST`, `BLK_TEST`,
  `CHG_INH`, `KS_CHECK`, the P7 ACS injection) go through the 74HC595,
  whose OE is held off until firmware enables it after boot; each decoded
  clear and each test input is gated in hardware [pa §5.8]. Firmware writes
  the 595 only from the control task, and sets the address before it raises
  the strobe (address stable for the whole strobe).
- The same check confirms that **no firmware route can inhibit the frost
  backstop**: the only backstop-related outputs are `BS_TEST` (edge-triggered,
  cold-then-hot injection, refused while `BS_REQ` is set [pa §6.5]),
  `BLK_TEST` and the P7 ACS injection (both gated to `BACKSTOP_CALL` = 0 and
  no request), and clear address 12 (`BACKSTOP_TRIPPED`, gated to `BS_EN` =
  0). Each of those can delay a backstop call only while it is not calling,
  and each is visible as `BS_BLOCKED` or `BS_TEST_ACTIVE`. Clear addresses
  1, 4–8, 10 and 13 can only **un**block it, each under its own gate. The
  NTC ADC path has no output into the comparators, the latch or BS_EN
  [pa §6.7].
- The **reset button** GPIO (HD-15) is an input only, read by the PIN
  recovery rule (§2.7). It has no route to a safety pin [pa §8.2].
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

- **Self-heating at the built-in sensor** (HD-9): relay coils, radio duty,
  CPU duty, the screen backlight and the power path all warm the enclosure.
  The relay coils are the largest switchable source (0.36–0.83 W during a
  call) [pa §8.3].
- **Input VA** (§1.4): ≤ 4.5 VA worst case, about 3.5 VA in normal use
  through the charge governor [req F7].
- **Radio coexistence:** BLE scanning shares the 2.4 GHz radio with Wi-Fi.

| Item | Rate / cap [proposal] | Reason |
|---|---|---|
| BLE tracking | 1 window per sensor per R = 2 min; window 2 s nominal, ≤ 4 s | §6; HD-8 measures hit rate |
| BLE wide scan (reacquisition) | 70 s; ≤ 1 per 30 min for the whole device | Coexistence; one scan serves every sensor |
| **BLE duty cap** | Total scan time ≤ 10 % of any rolling hour | One rule for all BLE (tracking, retries, scans). Over the cap, a window is skipped and counted as a miss. |
| Wi-Fi | Associated, light sleep, DTIM 3 | Self-heating; HA latency bound in §7.2 |
| HA push (WebSocket, §7.2) | `state` deltas coalesced ≥ 1 s per field; sensor values ≥ 10 s apart; `heartbeat` after 30 s without another message | HA load; session liveness (§7.3) |
| ntfy push (§7.6) | Per alert change; same code ≤ 1 per 30 min; ≤ 10 per hour | Rate limit, not energy |
| Wi-Fi reconnect | Backoff 30 s doubling to a 60 s cap | — |
| Screen | Per UX; backlight timeout is the self-heating lever; governor caps (§1.4) | HD-9, VA |
| Display | QSPI panel with frame memory: render on change, then idle (no frame streaming) [pa §8.2, §8.3] | Self-heating, CPU |

**Room-temperature compensation** [pa §8.3; HD-9]. The built-in reading is
corrected for self-heating by a model keyed on **backlight level and coil
state** (idle, heat, heat + fan, cool, cool + fan, fan only, backstop), with
the radio duty as a minor term. The coefficients come from bench TH2 and
are stored per board revision. Until TH2 exists the correction is zero and
the built-in sensor's quality is published as `uncompensated`. The dew point
uses raw values (§4.1).

Every activity is counted per hour in diagnostics (radio time, wake count,
kick count, kick-interval histogram, governor actions). Bench work compares
those counts with this table.

### 1.4 Charge governor (input VA; backlight-only since v10)

Requirement: input ≤ **4.5 VA worst case**, and about **3.5 VA in normal
use** [req F7; pa §2.2]. Lead ruling on v5.2: "about 3.5 VA" means **with
the cell ready**; ≤ 3.87 VA while the cell recharges (≤ 24.4 min after a
power-up or an outage) is accepted. The governor is a **firmware
power-budget rule. It is not a safety function**, and nothing in the fault
matrix relies on it. A failed governor costs VA margin (back to the 4.04 VA
hardware worst case), never a call or the safe state [pa §2.2].

**Every VA figure in this section is a calculation and is provisional
until bench P1** (review #3 F5; pa §2.2.2). That includes the 4.04 VA
steady worst case, which rests on an estimated PF, buck efficiency and
backlight power. Requirements state the limit as **≤ 4.5 VA RMS over any
10 s window, peaks ≤ 6.7 VA for ≤ 200 ms** [req]. pa §2.2.2's transient
envelope, which firmware does not shape but must not worsen:

- coil kicks run **one at a time** (hardware `KICK_BUSY` arbiter, 150–180 ms
  each); a kick slot is ≤ 4.85 VA, ≤ 4 slots (≤ 0.8 s) per call start or
  transfer;
- Wi-Fi TX bursts on top give ≤ 6.68 VA for ≤ 200 ms;
- over a 10 s window containing a full four-slot sequence the RMS is ≈ 4.11
  VA [pa §2.2.2, calculated].

Firmware does not need to know about kicks for the envelope: it never
starts more than one channel edge per fast tick, but the arbiter, not
firmware, is what keeps kicks apart, and the envelope rows already include
a TX burst on top of a kick slot [pa §2.2.2, v6.1]. **Optional margin**
(v11.1, Q-K1 closed): `KICK_BUSY` and `KICK_WAIT` are readable (one SPI
read), so firmware may hold a Wi-Fi TX burst or a flash sector erase until
both read 0, for at most 0.75 s [proposal]. It never holds a control step,
a WDI kick, a shutdown write or a protective stop for this, and nothing
depends on it.

**v10: backlight only.** v9 also paused charging (`CHG_INH`) with four coils
held, and pa v5.1 paused it with any coil held. Both are dropped: a long
cooling or radiant heating call could hold the cell below `ready` for the
whole call. Charging in cool + fan with a bright backlight is now stopped
by the **hardware** charge inhibit (below). Firmware's `CHG_INH` has **one
owner**, the hot-cell rule (§2.4).

Inputs, read every fast tick: the coil drive bits `DRV_KM`, `DRV_KC`,
`DRV_KS` and `DRV_KG` from the status chain, which include a backstop call;
the backlight level; `holdup`.

| Coils held (from `DRV_*`) | Example | Backlight cap | Predicted input, cell ready [pa §2.2] | While recharging [pa §2.2] |
|---|---|---|---|---|
| 0 | idle | none | 1.95 VA | 2.33 VA |
| 2 | heat, fan only, backstop | **≤ 50 %** | 2.39 VA | 2.77 VA |
| 3 | heat + fan / cool | **≤ 50 %** | 2.97 / 3.09 VA | 3.35 / 3.47 VA |
| 4 | cool + fan | **≤ 30 %** with `holdup = ready`; **≤ 25 %** otherwise (v11, UX v8 item 1) | **3.53 VA** (30 %) | **≤ 3.87 VA** (25 %, accepted) |
| any | at AC_FAIL (§2.4; not the governor) | **≤ 20 %** | — | — |

Working [derived from pa §2.2]: 1 W on the rail = **2.225 VA** at the input;
charging adds 0.170 W rail = **0.378 VA**; full backlight is 0.33 W of the
0.861 W non-coil rail load; coil-drive quiescent 0.015 W; coil hold per pa
§2.2. Cool + fan at 25 %: (0.861 − 0.75 × 0.33 + 0.940 + 0.015) W =
1.569 W → 3.49 VA; + 0.378 VA while charging = 3.87 VA. Cool + fan at 30 %
with the cell ready: (0.861 − 0.70 × 0.33 + 0.940 + 0.015) W = 1.585 W →
**3.53 VA**. Heat at 50 %:
(0.861 − 0.165 + 0.364 + 0.015) W = 1.075 W → 2.39 VA. Idle at full
backlight: 0.876 W → 1.95 VA. Bench P1(c)/(d) and P13 measure them.

- **Why 30 % / 25 % with four coils** (UX v8 §8.9 item 1, lead ruling).
  With the cell `ready` nothing is charging, so 30 % costs 3.53 VA, close to
  the "about 3.5 VA" normal-use target. While the cell is not `ready` the
  cap stays 25 %, so charging adds no more than the accepted 3.87 VA (30 %
  while charging would be 3.91 VA). Both caps are below the hardware
  inhibit's 35 % lower corner, so in normal governed use `CHG_INH_HW` never
  trips and the cell still charges during a long cooling call. The
  hardware inhibit then acts only when the governor is disabled or has
  failed (4.04 VA worst case). The cap follows `holdup` with the same
  hysteresis (ready at 2.39 V, not ready below 2.30 V, §2.4), so it does not
  flicker.
- **The governor never touches REQ, ARM, a timer, `CHG_INH` or the
  backstop.** It never delays, holds or shortens a call, and no call state or
  hold reason refers to it. It acts only on the backlight PWM.
- It runs after L3 in the fast tick. It follows the coil state; it does not
  predict it. Kick slots (≤ 180 ms each, one at a time) are inside the
  transient envelope above, not the steady figures in the table.
- The backlight cap overrides the UI's brightness, never the reverse. UX v8
  proposed the 30 % option; UX confirms legibility and the shown cap (U59).
- **At AC_FAIL** the power manager caps the backlight at **≤ 20 %** for the
  ride-through (pa §3.2), and turns it off at shutdown step 4 (§2.4). This
  rule is separate from the governor and applies even if the governor is
  disabled.
- A diagnostic setting (installer) can disable the governor for bench P1
  ("ungoverned" run). It is persisted with a warning in diagnostics.

**Hardware charge inhibit** [pa §2.2.1]:

```
CHG_INH_HW = DRV_KS ∧ DRV_KG ∧ BL_HI      (BL_HI: backlight > 40 % ± 5 %, RC τ ≈ 100 ms)
Q_CELL open = LATCH_M18 ∨ ((CHG_INH ∨ CHG_INH_HW) ∧ ¬AC_FAIL ∧ VIN_OK)
```

It is hardware's. Firmware cannot drive it; it reads the `CHG_INH_HW`
status bit (read-only) every fast tick and **cross-checks** it against what
it expects from `DRV_KS`, `DRV_KG` and the backlight level it commands:

| Expected | Condition | Bit must read |
|---|---|---|
| inhibit | `DRV_KS` ∧ `DRV_KG` ∧ backlight **> 45 %** (only reachable with the governor disabled or a stuck PWM) | 1 |
| allow | backlight **< 35 %**, or `DRV_KS` ∧ `DRV_KG` false | 0 |
| either | backlight 35–45 % with both drives on (the tolerance band) | not checked |

- A mismatch that persists **≥ 2 s** (rides out the 100 ms RC and a drive
  edge) raises **`F_CHG_INH_HW`** → **A25** (warning, ACK) with kind
  `stuck_inhibit` (bit 1 when it must be 0) or `stuck_allow` (bit 0 when it
  must be 1). It clears its condition when the bit agrees for ≥ 2 s; the
  alert stays until acknowledged.
- **No action on calls.** A stuck inhibit only stops charging (the cell never
  reaches `ready`, so ride-through and the shutdown publish are at risk:
  M17/A23 also follows). A stuck allow only costs VA margin (4.42 VA worst
  case, still ≤ 4.5 VA). The backstop never asserts it (it never drives K_S).
- In normal governed use (cap 30 % / 25 % with four coils) only the "allow"
  half is exercised. There is **no boot test** of the "inhibit" half (**lead
  ruling, accepted** after control10): it would mean driving K_S and K_G,
  which actuates equipment, and a stuck allow costs only VA margin. Bench
  P1(c) and P13 prove it.
- **M17 / A23 timing** counts only time in which charging was expected to
  be allowed: `CHG_INH` (hot cell) clear and no `CHG_INH_HW` expected. Time
  with the inhibit expected does not count towards the 30 min limit (§2.4).

---

## 2. Shared state map (firmware, UI and HA use the same signals)

This is the single contract for delta finding 14. The UI and HA render these
signals and derive nothing themselves.

### 2.1 Top-level signals

| Signal | Values | Set by |
|---|---|---|
| `profile` | `direct`, `demand` | installer |
| `delivery` | `forced_air`, `radiant` | installer |
| `power_source` | `c_direct` in v1 (bench: `dc_injected`); `c_adapter` reserved for v2 (§2.8) | installer |
| `terminals` | set ⊆ {W1, Y1, G} | installer |
| `mode` | `off`, `heat`, `cool`, `fan` (`fan` only if G is configured) | user, HA |
| `control` | `normal`, `safe_mode`, `commissioning` | L3 |
| `power` | §2.4 (`dc_injected`, `c_ok`, `ride_through`, `brownout`, `shutdown`, `dark`) | power manager |
| `holdup` | `charging`, `ready`, `hot`, `degraded`, `disabled` (§2.4) | power manager |
| `ac` | `ok`, `low`, `absent`, `unknown` (§2.3, §2.4) | L4 |
| `time` | `unknown`, `synced` (§2.9) | time service |
| `frost` | `disabled`, `armed`, `active`, with `setpoint` (°C) and the floor (§2.6); changed only by an admin or the installer | L3 |
| `frost_backstop` | `armed`, `calling`, `blocked{reason}`, `disabled_jumper`, `testing`, `no_power`, `fault{kind}`, `unknown` (§2.10); diagnostic attributes: NTC1/NTC2 readings and the measured trip points (§2.10) | L4 (read-only from hardware) |
| `commissioning_check_due` | bool: the equipment observation check was skipped or voided (§2.7) | L3 |
| `ntfy` | `off`, `ok`, `failing{reason}` (§7.6) | push service |
| `pin_lockout` | per PIN: `{locked_until?, failures}`; device-local, never published in full (§2.7) | UI |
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

v1 switches with relays [req F10; pa §5.1–§5.6]:

```
R ─ K_M (master) ─ Rh_sw ─┬─ K_C ─ HC ─ K_S pole A: NC → W1, NO → Y1
                          └─ K_G ──────────────────────────────── G
```

- Two contacts in series in every load path (K_M plus K_C or K_G).
- **K_S** (DPDT, force-guided, lead ruling) steers K_C's load to W1 or Y1
  with pole A, and K_C's coil feed with pole B. De-energised selects W1.
- K_M and K_S are "dry": in normal operation they never make or break load
  current. K_C and K_G switch the load.
- Logical channel to relays (L4): W1 = K_M + K_C with K_S released; Y1 =
  K_M + K_S + K_C; G = K_M + K_G.

**Senses** [pa §5.6]. Each is a ≥ 10 MΩ string into one comparator; "seen"
means a peak above about 15 % of the minimum within t_seen = 18–22 ms.
Polarity is no longer resolved.

| Sense | Across | Idle (K_M open), healthy | During a call |
|---|---|---|---|
| MS | K_M | seen | not seen |
| CC | K_C | seen | not seen if K_C is closed |
| CG | K_G | seen (also with G absent, by string ratio) | not seen if K_G is closed |
| TS_W1, TS_Y1, TS_G | terminal to C | not seen with a load (≤ 1 MΩ); **seen if W1 or G is open** (an open Y1 is not seen, below); seen if powered from outside | seen if energised |
| **TS_HI_W1, TS_HI_Y1, TS_HI_G** (v6.1) | same string, second comparator: peak > 50 % ± 5 % of the concurrent V_RC peak | **not seen** whether loaded or open (an open W1 or G sits at ≤ 30 %); **seen only if the terminal is powered from outside** | seen if energised (≈ 100 %) |
| RH_DEAD, HC_DEAD (v6) | Rh_sw to C; HC to C | dead (no peak above 50 % for ≥ t_seen) | live |
| KS_POS | K_S pole B position | from the dynamic PCT check load | — |
| COIL_OK_KM/KC/KS/KG | coil continuity (≤ 50 µA bias) | live; low = open coil, within ≤ 1 s | live |

**Hardware does the fast work** [pa §5.6, §5.8, §5.9]:

- **Idle detectors** run whenever K_M has been undriven for ≥ t_bbm + t_rel
  + t_seen, with no MCU involvement. `WELD_DET` (MS seen and CC or CG not
  seen) sets `LATCH_M5`. K_C and K_G cannot be told apart at idle, so it
  blocks everything, the backstop included. `MASTER_DET` (MS not seen and
  CC or CG seen) sets `LATCH_M5b`.
- **`PCT_VALID`** (v6, a proven signature, not elapsed time) [pa §5.6]: a
  hardware latch set only after the **healthy idle signature** has held
  continuously for ≥ 100 ms: MS, CC and CG seen; no `WELD_DET`; no
  `MASTER_DET`; `HC_DEAD`; `RH_DEAD`; AC_FAIL = 0; `RAIL_OK`. POR or any
  fault latch (FAULT_SUM) clears it. Nothing closes while it is clear, the
  backstop included. Firmware only reads it: it has no set or clear input.
  A sense chain that never shows the signature (a dead comparator, reversed
  R/C) never validates. ¬`PCT_VALID` for > 1 s is a `BS_BLOCKED` term, shown
  as `blocked{pct_invalid}` (§2.10). Firmware treats ¬`PCT_VALID` with no
  latch set and AC present for > 2 s after boot as the E22 commissioning
  signature (all calls refused), not a new fault code [proposal].
- **Transfer** (heat ↔ cool) [pa §5.3, §5.12]: `SEL_d` = REQ_Y ∧ ¬REQ_W1 ∧
  ¬BS_CALL ∧ ARM (v6: no ¬GAP term); `TRANSFER_PENDING` = `SEL_d` ≠ SEL.
  While a transfer is pending, K_M and K_C are undriven; K_S moves only on
  `TRANSFER_OK` (K_M and K_C undriven, `RH_DEAD` ∧ `HC_DEAD`, all for
  ≥ t_bbm), so it never moves with anything upstream live. K_G stays driven
  but its load is dead while K_M is open, so **G drops for ≤ 0.30 s on every
  heat↔cool transfer** (pa row 19, bench R15). Firmware rules:
  - this is not a fault: no M7, no `F_NO_RESPONSE_G`, no `open`, no fan
    stop and no change to the fan's state or timers. Firmware ignores G
    read-back while `TRANSFER_PENDING` = 1 and for `T_SETTLE_MAX` after it
    clears;
  - a transfer still pending after 2 s is `F_READBACK_HW` (E16) if no latch
    explains it (a late release that holds RH or HC live is M5 by the
    release check) [proposal];
  - ARM or WDO cleared during cooling also transfers K_S back to W1 (≈ 136
    ms, dry) [pa §5.12]; it is expected, never a K_S fault;
  - firmware does not need to sequence the transfer; it only changes REQ.
- **Release check:** at every channel drive drop, CC or CG must reappear
  within t_rel + t_seen (≤ 32 ms). If not, `LATCH_M5`, and K_M opens anyway
  at t_bbm: the terminal is de-energised ≤ 80 ms after the drive drop
  (calculated 79 ms) [pa §5.11, v6.1].
- **Mismatch trips** with K_M closed, armed t_gate = 22.5–27.5 ms after
  each relay's **own kick start** (v6.1, never after its DRV edge, so a
  queued kick cannot false-trip M7): M6 (uncommanded or wrong terminal:
  ARM cleared, K_M dropped) and M7 (commanded, not energised: BLOCK per
  scope). Both use **`TS_HI_x`** for "terminal energised" (v6.1).
- **Kick queue** (v6.1) [pa §2.2.2]: one kick at a time, 150–180 ms each, so
  a call start or transfer may take **≈ 0.75 s** (≤ 4 slots × 180 ms +
  operate 10 ms + t_seen 22 ms) before the last relay's sense settles.
  `KICK_WAIT` (a drive waits for its kick) and `KICK_BUSY` (a kick is
  running) are readable. Firmware keeps a channel `settling` while either
  reads 1 and for 0.75 s after its drive edge, and draws no read-back
  conclusion before then.

**Device-level AC signal** `ac`, from the dedicated V_AC sense (R–C,
average-responding, ±0.7 VAC uncalibrated, ±0.3 VAC after the P11 one-point
calibration) [pa §3.7]. V_bus is not used for it.

| `ac` | Condition (measured V_AC) | Effect |
|---|---|---|
| `ok` | ≥ 18.7 VAC; after `low`, only once > **19.2 VAC** | none |
| `low` | < **18.7 VAC** for ≥ 2 full ticks, AC_FAIL clear | **New calls refused** (`R_LOW_AC`); running calls continue unless AC_FAIL fires [pa §4]. A73 (kind `low`) after 60 s. The backstop is not gated by V_AC. |
| `absent` | AC_FAIL asserted (`ride_through`, `brownout`, `shutdown`; §2.4) | §2.4 governs |
| `unknown` | `dc_injected` bench with no R–C connected | calls run unconfirmed (bench only) |

The R–C sense is present whenever the device is powered from the
installation, so `on_unconfirmed` exists **only on the `dc_injected` bench**.

**Read-back to `out[ch]`** (firmware reads the chain every fast tick and at
`T_SETTLE_MAX` after each drive edge):

| Commanded | Read-back | `out[ch]` | Firmware response | UI/HA |
|---|---|---|---|---|
| on | channel contact closed (CC or CG not seen) **and** its terminal `TS_HI` seen, the other K_S-selected terminal's `TS_HI` not seen, `ac = ok/low` | `on_confirmed` | none | "Calling for …" |
| on | as above but `ac = unknown` (bench) | `on_unconfirmed` | Keep commanding; A70 after 10 min | "<Heat/Cooling/Fan> call sent · can't confirm" |
| on | contact still open or terminal not energised after t_gate | `faulted` | **M7** (hardware BLOCK per scope, ≤ 32 ms): `F_NO_RESPONSE_x`; scope per §5.3 (K_C → W1 and Y1; K_S → the side it can't reach; K_G → G) | Output fault |
| on | wrong terminal energised (pole A and pole B disagree) | all `faulted` | **M6**, ≤ 60 ms at a call start; post-trip PCT (§5.2) | Output fault |
| off, K_M closed for another call | its contact closed or its terminal energised | `faulted` (attributed) | **M6** (hardware trip, ARM cleared, K_M dropped, ≤ 32 ms); firmware classifies with the post-trip PCT (§5.2) | Output fault, or A72 |
| off, idle | `LATCH_M5` (K_C or K_G closed; not distinguishable) | all `faulted` | **M5** `F_STUCK_ON`: nothing closes, **all blocked, backstop included** | E26 |
| off, end of call | release check failed for this channel | all `faulted` | **M5** `F_STUCK_ON_x` kind `welded` (the channel that just dropped is known) | E12–E14 kind `welded` |
| off, idle | `LATCH_M5b` | all `faulted` | **M5b** `F_MASTER_SHORT`: all blocked, backstop included | E10 |
| off, idle | `TS_HI_x` seen (a terminal powered from outside; out of model) [pa §5.6, §5.10 row 21, §5.11]. **Evaluated first.** | `external` | **`F_EXT_ENERGISED`**: ARM refused (every firmware call), INSTALLER. The thermostat cannot switch it off. If x = Y1 the backstop is blocked (BS_EN has ¬`TS_HI_Y1`; `blocked{ext_y1}`); otherwise it continues unless the bridge also trips a latch. If the bridge also sets `LATCH_M5`/`LATCH_M5b`, the cause shown is `F_EXT_ENERGISED` and the latch is kept | E27 |
| off, idle | `TS_x` seen, `TS_HI_x` **not** seen (W1 or G open, or input > ≈ 1 MΩ, or a weak partial bridge) | `open` | **M16** `F_OPEN_x` (W1 and G only): BLOCK_x, **this channel only** (W1 also blocks the backstop). Never raised while `TS_HI_x` is set | "<Channel> not connected" (E12 / E14) |
| off, idle | `TS_x` not seen, `TS_HI_x` seen | all `faulted` | impossible combination (a comparator fault): **`F_READBACK_HW`** | E16 |
| off, transfer | G read-back while `TRANSFER_PENDING` (G dropped ≤ 0.30 s) | unchanged (previous word) | none: normal | — |
| off, idle | `COIL_OK_x` low | channels needing that relay `faulted` | M7 scope for that relay (K_M → all; K_C → W1, Y1 and the backstop; K_S → Y1; K_G → G), raised before the next call | E12–E14 kind `no_response` (E10-class wording for K_M) |
| off, idle | MS, CC, CG all not seen, R–C present | all `faulted` | every load open, or R/C swapped: commissioning fault | E22 |
| off, idle | nothing seen, `ac = absent` (ride-through, brown-out) or `ac = unknown` (bench) | `off_no_ac` | No fault. On the bench, A71 after 60 s. | "No 24 V detected" |
| off | idle signature healthy | `off_confirmed` | none | — |
| any | from a drive edge until resolved | `settling` | Bounded by `T_SETTLE_MAX` | Previous word |
| channel not present | ignored | `not_present` | Excluded from trips and from `ac` (PRESENT mask) | Hidden |

- **W1 energised while `BACKSTOP_CALL` = 1 is not a fault.** In hardware
  the backstop drives K_M, `HEAT_FEED` and Q_KC through the normal
  sequencer (BS_EN is a term of the feeds) [pa §6.3], so for the mismatch
  detectors it is a commanded heat call [derived; confirm in the Gate 2
  schematic review]. Firmware likewise never raises M6 or E12 for W1 while
  `BACKSTOP_CALL` = 1. W1 energised with neither a firmware call nor
  `BACKSTOP_CALL` remains M6.
- **Attribution aid** (diagnostic only) [pa §5.6]: with `LATCH_M5` set and
  no call, firmware drops ARM; if the weld signature clears, the cause was on
  the Q_ARM side (a K_G driver), not a weld. It is logged; it never
  unblocks anything.

**`T_SETTLE_MAX`** (UX §8.8 concern 7). Hardware decides within the kick
queue (≤ 0.75 s, v6.1) of a drive edge, t_gate and t_seen included, and the
release check within ≤ 32 ms of a drop [pa §2.2.2, §5.5]. Firmware samples
at the first fast tick ≥ 0.75 s after the edge with `KICK_WAIT` = 0 and
`KICK_BUSY` = 0. `T_SETTLE_MAX` is 2 fast ticks (≤ 2.6 s). A channel still
unresolved after that contradicts the hardware contract: `F_READBACK_HW`
(E16, latched, §5.2), unless `F_KICK_ARB` explains it.

**`F_KICK_ARB`** (v6.1) [pa §2.2.2]. A single kick is ≤ 180 ms and a full
queue ≤ 0.75 s. Firmware raises `F_KICK_ARB` when `KICK_BUSY` reads 1 on two
consecutive fast ticks (≥ 1.0 s apart, more than the pa rule's 250 ms) with
**no new drive edge between them**: `DRV_*` and the REQ pins unchanged, no
`BS_REQ` edge and no `RAIL_OK` return (each of which can start a new
queue). A stuck-busy arbiter means **no relay can operate, the backstop
included** (fail-off). Response [proposal]: firmware drops every REQ and
ARM (so queued kicks cannot fire later in an unplanned order), logs it,
raises **E28** and shows `frost_backstop = blocked{kick_arb}` ("Frost
backstop cannot heat: relay driver fault"). INSTALLER. A stuck-free
arbiter cannot be seen by polling; its consequence is the overlapping-kick
envelope row (bench B8).

**A71 is device-level** (UX §8.8 concern 8). `off_no_ac` derives only from
the device-level `ac`, never from one channel. With C power it occurs only in
ride-through or brown-out, so A71 is a bench alert.

Rules:

- **An absent or unconfigured channel never looks like a fault.** Firmware
  writes the PRESENT mask from the installer configuration only while ARM is
  clear, and reads it back every fast tick (M12).
- **Commissioning check:** W1 and G can be configured only if the idle
  signature shows them healthy: `TS_x` **not** seen. A load input above
  about 1 MΩ reads as open (M16) and cannot be commissioned [pa §5.6].
  Commissioning then shows E12 / E14 kind `open` with the installer note
  "input impedance too high or not connected".
- **Open Y1 is not detectable at idle** (v6.1) [pa §5.6]: with K_S at rest
  on W1, Y1 has no bias path, so `TS_Y1` reads 0 whether Y1 is loaded or
  open; during a cool call an open Y1 still reads energised because the
  break is beyond the terminal. There is **no `F_OPEN_Y1`** and no "Y1 not
  connected" state. An open Y1 is found only by the commissioning cool test
  (the installer's observation, §2.7) and by M15 (A61 kind `cool`, §5.7)
  (lead ruling). pa's optional bias string is not recommended and not
  assumed.
- `on_confirmed` means the contacts closed and the terminal is energised. It
  does not mean the load draws current or the equipment runs [pa §5.6].
- **Passive and commanded PCT.** With no call, K_M is open and the idle
  detectors run continuously; firmware reads the signature every full tick to
  keep `ac`, `off_confirmed`, M16, `F_EXT_ENERGISED` and the coil bits
  current. Before every
  K_M close, firmware checks the signature in the same fast tick as the REQ
  edge; hardware gates the close anyway (the latches).
- **Dynamic PCT** [pa §5.6] at boot and daily, only when idle (no channel
  calling or pending, K_M open) and `BACKSTOP_CALL` = 0. Each relay is
  actuated in turn with K_M open, and the matching sense must change on
  operate and return on release (K_M: MS; K_C: CC; K_G: CG; K_S: KS_POS via
  pole B with the check load). No terminal is energised. A failure names the
  relay: the M7 scope for that relay (§5.3), `F_NO_RESPONSE_x`, ACK. Its K_S
  step drives SEL and V_KS with K_C undriven and K_M open, so a persistent
  V_KS fault re-sets `V_KS_FAULT` with no terminal energised (pa §5.8,
  v6.1). A stuck-low `TS_HI_x` shows at the first call on that channel (M7:
  the terminal never shows `TS_HI`). If no
  idle window occurs, the daily run waits; after 72 h of op_time without one
  it is logged as overdue (no alert) [proposal]. Its actuations count in the
  relay operation counters (§3.2).

### 2.4 Power state

v1 has one power mode, **C direct**, plus the bench mode (requirements F7;
the adapter is v2, §2.8).

The hardware is [pa §3.5–§4]:

- **AC_FAIL** at the R–C input: DEAD (|v| < 6.4 V for > t_DEAD 2.7–3.3 ms)
  OR LOWPK (no half-cycle peak above 17.0 VAC ± 3 % for 11.25–13.75 ms). In
  hardware, with no firmware in the path, it:
  - drops **COOL_FEED** at once, so K_C releases and **Y is de-energised
    ≤ 10.1 ms after AC_FAIL** (≤ 23.9 ms from the loss);
  - sets the set-dominant **GAP** latch, which keeps COOL_FEED off until
    clear address 11 (§5.3);
  - **refuses every new close** (`NEWCLOSE_OK`): a relay not already driven
    stays open while AC_FAIL is asserted, the backstop included. Relays
    already held stay held **while the coil rail lasts** (below), so W1, G
    and a running backstop call ride through short gaps;
  - raises an IRQ (the same line as PF) and charges the hold timer.
- **The coil rail** (v6) [pa §3.5 path (b), §5.4]: the coils run from
  BUCK_C on V_bus, enabled by `CR_EN` (V_bus ≥ 15 V) and never from the
  hold-up cell. When V_bus falls below 15 V every relay releases, **the
  backstop included, without an MCU reset** (V_SYS stays up on the cell).
  pa gives ≈ 76 ms of W1/G ride-through at full load and 20 VAC (the
  requirements figure) and, for its PF timing with 680 µF, 43 ms to 15 V;
  up to ≤ 1.39 s at the coil-only minimum. Bench P4(b) and P14 measure it.
  On any R–C loss this **path (b) ends every call and
  the backstop ≤ 1.40 s** (≤ 1.65 s if `CR_EN` fails on), independent of
  ACS, the hold timer and the MCU. When AC returns, the sequencer re-runs
  for whatever is still requested (K_M kick, t_bbm, K_C/K_G) and the
  **`RAIL_DROP`** latch records that the rail dropped (rule below).
- The integrating hardware **hold timer** T_HOLD_HW: continuous AC_FAIL trips
  it 1.30–1.60 s after the loss (`TRIP_PFHOLD`: **ARM cleared and the
  backstop blocked**). Repeated dips accumulate, so a chopped loss still
  trips it.
- **PF** on V_bus (< 15 V): a second, independent COOL_FEED drop through
  `Y_PF`, and firmware's "running on the cell" signal (shutdown versus
  brown-out). It is not the start of any timer, except as the backup when
  AC_FAIL failed "AC present" (below).
- An **18 F** supercap hold-up (lead ruling on power5) behind a TPS61094
  (`RUN_HOLD`, EN = VIN_OK ∨ RUN_HOLD) [pa §3.1–§3.6].
- The **V_SYS supervisor** (3.10 V ± 1.5 %): ARM cleared, every relay drive
  off, the backstop included (M2) [pa §3.5].
- **A power-up clears every latch** (POR) [pa §4].

AC_FAIL and PF are live status bits that firmware cannot clear. GAP, `Y_PF`
and `TRIP_PFHOLD` are latches read in the status chain [pa §5.8].

**The frost backstop in a supply event** [pa §4, §6.1]:

- A dip that keeps V_bus ≥ 15 V leaves a backstop call running (it rides
  through like W1). A longer dip drops it with the coil rail; on AC return
  it re-sequences by itself (it is not ARM-gated) if its sensor is still
  cold and nothing blocks it.
- On a longer loss a backstop call ends at path (b) (≤ 1.40 s) or at
  `TRIP_PFHOLD` (≤ 1.60 s after AC_FAIL), whichever comes first; not at
  firmware's ordered all-off, because it is not ARM-gated. **It can never
  run from the hold-up cell.**
- After `TRIP_PFHOLD` the backstop is blocked until firmware clears that
  latch (address 10, below) or power cycles (POR).
- Between 17 and 18.7 VAC (`ac = low`) the backstop can still call: it is
  gated by AC_FAIL, not by V_AC. Firmware's own new calls are refused there.

| `power` | Entry | Calls | Radio, screen, OTA | UI/HA |
|---|---|---|---|---|
| `dc_injected` | Rev A bench: logic rail from isolated DC (configuration flag) | Normal | Normal | "Bench power" |
| `c_ok` | `power_source = c_direct`, AC_FAIL clear, `ac ∈ {ok, low}` | Normal (`ac = low`: no new calls) | Normal | "Powered by C wire" |
| `ride_through` | AC_FAIL asserted, for < `T_C_LOST` | **Y1 off at once in hardware** (COOL_FEED, GAP); W1, G and a backstop call continue **while V_bus ≥ 15 V**, otherwise they drop and re-sequence on AC return (`RAIL_DROP`); **no new closes** (hardware; firmware raises no new REQ) | Normal; backlight capped at 20 % (§1.4); no new flash ops start; no OTA restart | unchanged; event logged |
| `brownout` | AC_FAIL asserted continuously for `T_C_LOST` = 1.0 s **with PF released** (the buck still carries V_SYS) | Ordered all-off (Y → W1 → G); **every call refused** (`R_LOW_AC`) until AC_FAIL has been clear ≥ 1 s **and** V_AC ≥ 19.2 VAC measured | Device stays up; radio and screen normal; flash slots allowed; no OTA restart | A73 kind `brownout` |
| `shutdown` | AC_FAIL asserted continuously for `T_C_LOST` **with PF asserted** (running on the cell: C loss confirmed); or PF asserting while in `brownout` | All off (order below) | Shutdown sequence | A21 |
| `dark` | Rail collapsed, or held in reset by the V_SYS supervisor (M2) | Off in hardware | — | — (A21 at the next boot) |

- v7's `brownout` row (the logic-rail supervisor, M2) is folded into `dark`:
  firmware is not running in it. The name `brownout` now means power-
  architecture's input brown-out [pa §4].
- A PRESENT readback mismatch is M12 (safe mode, E23, §5.2), not a power
  state. v1 has no power-path strap; the v4.3 MODE link is gone.
- **`T_C_LOST` timing:** it runs from the AC_FAIL IRQ timestamp while AC_FAIL
  stays asserted. If PF asserts while AC_FAIL is clear (the AC_FAIL detector
  failed "AC present"), `T_C_LOST` runs from PF instead [pa §3.5 single
  faults]; the cross-check below raises `F_PF_HW` for that case.

**AC_FAIL assert (`c_ok` → `ride_through`).** The IRQ handler is IRAM-resident;
it only timestamps the edge and flags the control task. It touches no pin: the
Y drop is in hardware, so v6's clear-only "AC-gap ISR" no longer exists.

1. Hardware has already dropped COOL_FEED, set GAP and blocked new closes.
   Firmware raises **no new REQ** while AC_FAIL is asserted. If a REQ edge
   raced the IRQ, the refused close is **not a fault**: firmware never counts
   a close that `NEWCLOSE_OK` refused as M7 (the read-back is ignored for a
   channel whose drive edge fell inside AC_FAIL), and the channel returns to
   `WAITING`/`HELD` under the ride-through rules.
2. Firmware records a **protective stop of Y1** (min-run ignored) with an
   `ac_gap{t, source = gap}` event at the IRQ timestamp (F17 below). Y1's
   call state becomes `WAITING (R_MIN_OFF)` if demand remains.
3. No new flash operation is granted. One already in its slot finishes.
4. W1 and G are left commanded. A dip that keeps V_bus ≥ 15 V and clears
   within `T_C_LOST` costs one Y1 min-off and nothing else [pa §4: expected
   operation, not a fault]. A deeper or longer dip also drops W1 and G
   (`RAIL_DROP`, below); they restart by themselves when AC returns.

**AC_FAIL clear before `T_C_LOST`:** back to `c_ok` without a reset. A
`power_dip{duration}` event is logged. GAP stays set until firmware clears it
after the min-off (below). The hold timer discharges slowly, so a second dip
soon after trips it sooner: the safe direction, and the reason a run of dips
can end W1 and G too (ARM cleared by `TRIP_PFHOLD`, AUTO re-arm per M3).

**`RAIL_DROP` (v6)** [pa §3.5, §5.10 row 20]. The latch sets when the coil
rail dropped (`RAIL_OK` fell) and the relays released; the MCU kept
running. Firmware, at the next fast tick after it reads it set:

1. logs `rail_drop{t, power_dip duration, channels held}` and counts it in
   the A72 short-dip count (it always comes with a GAP event);
2. treats it as an `ac_gap` for Y (min-off restarts from the AC_FAIL
   timestamp, rule 2 below). Y is held by GAP anyway; this only makes the
   restart explicit;
3. takes **no action for W1, G or the backstop**: the sequencer re-kicks
   what is still requested once `RAIL_OK` returns (K_M, then K_C/K_G after
   t_bbm). Furnace min-run and fan timers continue as if uninterrupted; the
   furnace's own board handles a sub-second W1 interruption [pa §3.5
   assumption]. Read-back during the re-sequence is `settling`, not M7;
4. counts the re-kicks in the relay operation counters (§3.2): each relay
   that re-operates is one operation;
5. clears it with **address 14** (gated by `RAIL_OK`) after step 1 is
   logged. If it reads set again with `RAIL_OK` = 1 and no new dip, retry
   once, then `F_READBACK_HW` (E16).

No alert of its own (lead ruling; Q-K5 closed): it is a dip deep enough to drop the
rail, already counted by A72 (> 3 short dips in 24 h). AUTO, no re-arm
needed (pa row 20).

**Short AC interruptions (review F17; R11 closed in its preferred form).**
Rule: **any interruption that can have dropped the load restarts the
compressor min-off.** GAP makes that a hardware fact for every gap ≥ 3.3 ms
and every sag below 16.5–17.5 VAC for ≥ 13.75 ms: COOL_FEED is held off until
firmware writes clear address 11, so **Y never re-picks** at the thermostat
[pa §3.5].
Firmware raises one internal event `ac_gap{t, source}`:

| Source | Evidence | Covers |
|---|---|---|
| `gap` | GAP latch with the AC_FAIL IRQ timestamp | every input gap or deep sag at or above the detector floor, whether or not PF follows |
| `pf` | `Y_PF` set with no GAP (AC_FAIL detector failed "AC present"; backup path) | the case P7 and the cross-check exist for; also raises `F_PF_HW` |
| `trip` | M6 on ≥ 2 channels classified `F_AC_INTERRUPT` (§5.2) | redundant with `gap` (any gap long enough to trip M6 also sets GAP); a `trip` with no GAP is logged as `trip_without_gap` for diagnosis |

Response:

1. **Y is already stopped**: `gap` and `pf` in hardware (COOL_FEED); `trip`
   by the ARM clear. The control task records a **protective stop of Y1**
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
4. Firmware does not stop W1 and G for a `gap` event (the furnace board owns
   its own sequencing; the fan has no lockout). Firmware stops them only at
   `T_C_LOST`; hardware stops them at the hold timer or path (b), and
   briefly at a `RAIL_DROP` (they re-sequence).

**Re-pick residual.** None at the thermostat: GAP holds COOL_FEED off in
hardware until address 11 [pa §3.5, §5.3]. **W1 pulse (M2 and K_S-supply
faults):** the expected value is 0. Only a K_S-supply fault during cooling
(K_S coil open, V_KS shorted, or C_KS open with a collapse) can let K_S
drop to W1 while K_C is still closed: W1 sees HC for **≤ 10 ms**, once, and
`V_KS_FAULT` latches `BLOCK_Y1` [pa §5.10 rows 13, 18; §5.11; bench R10,
R14]. Firmware reports it as M7 on K_S (§5.2); it never affects Y.

**Below the detection floor.** A notch < 2.7 ms is indistinguishable from a
zero crossing and is assumed not to drop a coil [pa §3.5 assumption; bench P3
notch tests must show **no coil dropout without GAP**, otherwise the design
fails]. A sag that stays above 16.5 VAC is assumed to release nothing (bench
P3: the FX coils' hot must-release ≤ 16.0 VAC). A contactor's own inrush sag
that trips AC_FAIL stops the call it started (fail-off; bench P3 measures it,
and any change to V_LOW returns to review). Repeated dips each restart
min-off; `Y_CYCLES` counts only commanded starts.

**Deadline (lead ruling on F17).** The requirement is **≤ 2.0 s from loss of
24 VAC at the thermostat input to de-energised load terminals**. The designed
worst case [pa §3.5], relay release included:

- Y ≤ **23.9 ms** (≤ 93 ms with K_C welded);
- W1, G and a backstop call ≤ **1.624 s** through the hold timer (≤ 1.693 s
  with a weld);
- **path (b), the coil rail:** every call and the backstop ≤ **1.40 s**
  (≤ 1.65 s if `CR_EN` fails on), independent of ACS, the hold timer and
  the MCU [pa §3.5];
- the normal path (firmware `T_C_LOST`, the ordered off, release) ≈ 1.12 s.

Firmware adds at most **0.1 s** from `T_C_LOST` to all REQ low (step 1
below). With a hung MCU **and** an open hold-timer resistor, path (b) still
ends every call and the backstop ≤ 1.40 s (v5.2 called this a double fault;
v6 covers it). An empty hold-up cell still guarantees fail-off in hardware
(V_SYS supervisor); only the ordered sequence and the publish are lost.

**Cross-checks → `F_PF_HW`** (M3, every fast tick; E25) [pa §3.7]:

- AC_FAIL asserted ≥ 1 s while V_AC ≥ **19.0 VAC** measured, or AC_FAIL clear
  ≥ 1 s while V_AC < **15.0 VAC** measured;
- PF asserted while the 100 ms minimum of V_bus is > **21.0 V**, or PF released
  while it is < **14.0 V**, for ≥ 1 s;
- the boot proof test **P7** (§5.5: ARM = 1, no request, injection at the
  ACS input) fails, including PF or `CR_EN` moving during the injection.

An ACS stuck "AC absent" (AC_FAIL asserted with a healthy V_AC) also leaves
the backstop blocked by `TRIP_PFHOLD`. That `F_PF_HW` is therefore raised as
an **alarm** with `frost_backstop = blocked{pf_hold}`, not only as a service
item [pa §3.5].

**Clearing GAP and `Y_PF`.** Firmware writes **clear address 11** [pa §5.8],
which clears both latches (and nothing else), only when **all** hold:

- the Y1 min-off that started at the latest `ac_gap` has elapsed;
- AC_FAIL has been clear for ≥ 1 s, and PF is released (V_bus > 20 V for
  ≥ 1 s).

Address 11 is gated in hardware to AC_FAIL = 0 **and** PF = 0, and both
latches are set-dominant. Until they are cleared COOL_FEED stays low in
hardware, whatever the prerequisites say. A strobe stuck high on address 11
would let the latches clear as soon as the input recovers, leaving the
min-off to firmware alone; the boot P7 check and the selectivity test find
that (`F_READBACK_HW`, §5.5).

**Brown-out (`ride_through` → `brownout`).** At `T_C_LOST` with PF released:

1. Ordered all-off as shutdown step 1 (Y1, then W1, then G; REQ low, then ARM
   clear) within 0.1 s. Every channel records a protective stop; min-run is
   ignored and every min-off starts at the all-off time. The hold timer trips
   anyway 1.30–1.60 s after the loss (`TRIP_PFHOLD`), which is expected here,
   and ends a backstop call (`frost_backstop = blocked{pf_hold}`).
2. The device stays up. Calls are refused with `R_LOW_AC` (a condition: no
   countdown, §2.2). A73 is raised with kind `brownout` ("24 V too low · all
   calls stopped").
3. **Recovery:** AC_FAIL clear ≥ 1 s **and** V_AC ≥ 19.2 VAC measured
   (the M3 AUTO rule) → firmware writes **clear address 10** once [pa §5.8,
   §6.8], which clears `TRIP_PFHOLD` **only**, **regardless of any other
   latch**; then the boot rules apply without a reboot [pa §5.9 M3]:
   `BOOT_HOLD`, a PCT and the AUTO re-arm. All min-off timers run from step
   1 [pa §5.10 row 12]; address 11 follows the rule above. A73 clears; the
   event stays in History.
   - Address 10 is gated in hardware to AC_FAIL = 0 ∧ PF = 0 and is **not
     ARM-gated**, so the backstop is restored even while an INSTALLER latch
     (LATCH_M5b, TRIP_M4, TRIP_M8 …) holds normal calls. Those latches stay
     set (each has its own address, gated to ARM = 0, and firmware does not
     write them here) and are still terms of BS_EN, so address 10 cannot
     re-enable the backstop past a real fault [pa §6.8].
   - The backstop waits for the same ≥ 1 s at ≥ 19.2 VAC as normal calls, so
     its release is qualified like everything else.
   - If `TRIP_PFHOLD` still reads set at the next fast tick after the pulse
     while AC_FAIL = 0 ∧ PF = 0, firmware retries once; a second failure
     raises `F_READBACK_HW` (E16) and `frost_backstop` stays
     `blocked{pf_hold}`, alerted by A64 `blocked` after 60 s (§2.10).
4. If PF asserts while in `brownout` (V_bus falls under 15 V), the device goes
   to `shutdown` from step 2 (outputs are already off).

**Shutdown sequence (`T_C_LOST` with PF asserted).** Once committed, it always
completes, even if power returns [pa §4]:

| Step | Action | Budget |
|---|---|---|
| 1 | Calls off in order **Y1, then W1, then G** (each REQ low, then ARM clear). | ≤ 0.1 s |
| 2 | Wait for any flash operation already in its slot to finish; abandon any OTA write | ≤ 0.6 s (§1.2 slot worst case) |
| 3 | Persist the `power_lost` event, power history, op-time counter (§2.9), call states, timer origins, the relay operation counters (§3.2) and `BACKSTOP_TRIPPED` if set (§2.10) | ≤ 0.3 s |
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
- The hardware hold timer clears ARM and blocks the backstop 1.30–1.60 s
  after AC_FAIL whatever firmware does (single-fault cover for a firmware
  hang), with path (b) (≤ 1.40 s) and the M1 watchdog behind it.
- A backstop call that was running at step 1 continues until path (b) or
  `TRIP_PFHOLD`, whichever comes first. Firmware records it (A62) but
  cannot and does not end it. It never runs from the cell.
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

**Hold-up state `holdup`** [pa §3.2–§3.4, §3.7]. The cell is **18 F** (lead
ruling on power5; same Ø12.5 × 30 mm can). All thresholds are **measured**
values; electronics derived them from the true limits with the ADC tolerance:

| `holdup` | Condition | Firmware action | Alert |
|---|---|---|---|
| `charging` | V_SUP < **2.39 V** (from `ready`: < **2.30 V**), cell < 57 °C | none; calls are **not** delayed | none, unless charging lasts > **30 min** of charge-allowed time (lead ruling; worst-case 18 F to ready 23.3–24.4 min [pa §2.2, §3.3]; time with `CHG_INH` or an expected `CHG_INH_HW`, §1.4, does not count): then A23 (M17) |
| `ready` | V_SUP ≥ **2.39 V**; stays ready until < **2.30 V** | none | — |
| `hot` | cell NTC ≥ **57 °C** measured, or NTC fault (reading outside −20…+100 °C; an open NTC reads hot) | **Stop charging: assert CHG_INH** (opens Q_CELL; the hot-cell rule is `CHG_INH`'s only owner since v10). Resume (release CHG_INH) below **52 °C**. The cell can still discharge through Q_CELL's body diode, so a degraded ride-through remains, but firmware takes no credit for it. | A23 (M17) |
| `degraded` | calibrated unit and C_est < **9.2 F** (18 F cell [pa §3.4 option a]) | none (service item) | A23 (M17, `F_HOLDUP_DEGRADED`) |
| `disabled` | OV cut-off latched (M18, LATCH_M18) | none; calls unaffected | A24 (`F_HOLDUP_OV`, INSTALLER) |

- **Capacitance estimate** [pa §3.4]: on every boot where V_SUP starts below
  **0.9 V**, firmware times the constant-current charge from **0.9 V to 2.3 V**
  and computes `C_est = I_CHG_cal × Δt / ΔV`. `I_CHG_cal` and the two-point
  V_SUP calibration come from bench P8(a) and are stored in the calibration
  record (§5.5). **Uncalibrated unit:** C_est is logged for information only
  and never raises `degraded`.
- **M17 never fires for normal charging** (R7 agreed); its triggers are
  exactly the four above (> 30 min of charge-allowed time, hot, NTC fault,
  calibrated C_est < 9.2 F). A stuck-inhibit `CHG_INH_HW` (§1.4) also ends
  in M17 after 30 min, alongside its own A25.
- While `ready`, ≥ 11.1 J is usable on the worst-case 18 F cell against a
  7.20 J design need (× 1.54) [pa §3.2, v6: the coils are no longer on the
  cell], so the publish is expected to fit. The ride-through peak margin is
  0.64 V [pa §3.2]; the 20 % backlight cap at AC_FAIL (§1.4) is part of it.
  **Both are calculations, provisional until bench P8** (review #3 F5);
  P8(d) measures the peak.
- In any `holdup` state other than `ready`, C loss still gets the ordered
  all-off (hardware guarantees it). Only ride-through and the publish are at
  risk, and A21 then goes out at the next boot.

C-loss behaviour, summarised:

- Outputs are safe all-off. Firmware never keeps a call running on the
  hold-up: Y1 stops at AC_FAIL in hardware, everything firmware commands
  stops at `T_C_LOST` (1.0 s), and everything including a backstop call stops
  ≤ 1.624 s from the loss in hardware (hold timer), or ≤ 1.40 s by path (b)
  [pa §3.5].
- The frost backstop is then blocked (`TRIP_PFHOLD`) and has no coil rail.
  It resumes with 24 VAC (POR clears the latch). In a brown-out (device
  still up) firmware releases it with clear address 10 (above).
- **C returns:** boot rules apply (§3.8): full lockout, `BOOT_HOLD`, PCT.
- There is no fallback to any other power source. `F_C_LOST` and
  `F_ENERGY_STOP` no longer exist; C loss is matrix row M3 [pa §5.9].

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
  commissioning step or daily self-test (dynamic PCT, `BS_TEST`, §5.5) in
  progress; ARM state settled (no re-arm sequence running); **`BACKSTOP_CALL`
  = 0** [pa §4 states it too]. A restart while the backstop calls would not
  stop it (it is not MCU-gated), but a calling backstop means the room is near
  freezing, and that is no time to update. A demand that is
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
- Bench O1 proves that an OTA restart with the backstop calling is refused.

There is no energy test.

### 2.6 Off, frost floor and safe mode

All temperatures are stored and computed in **°C** with 0.1 °C resolution.
Setpoints, including `FROST_SP`, are stored in °C. They are shown in the
device unit, converted (round half up) for display only: whole °F (1 °F
step) or a 0.5 °C step. This answers UX §8.8 concern 5.

**Frost settings** are `frost_enabled` and `FROST_SP`.

- **Default:** enabled, `FROST_SP` = **5.0 °C** (41 °F) at both sites
  (requirements F9). This equals the floor below (Q-F8 closed).
- **Who may change them:** only an **admin** or the **installer** (§2.7
  roles; requirements F9). A user (guest) cannot change or disable frost
  protection, on the device or from HA.
- **Floor** (lead rulings). `FROST_SP_MIN` = (`BACKSTOP_ON_MAX` + 1.0 °C)
  **rounded up to the next 0.5 °C step**, where `BACKSTOP_ON_MAX` is the
  upper tolerance of the backstop's on-threshold, a **board-revision
  constant** in the calibration record's board section.
  - power-architecture v5.2 and v6 state on **< 3.0 °C**, off **> 5.0 °C**, each
    **± 0.7 K at the NTC** [pa §6.2; Q-F8 ruled option (b)], so
    `BACKSTOP_ON_MAX` = **3.7 °C**, the raw floor is 4.7 °C and
    **`FROST_SP_MIN` = 5.0 °C / 41 °F** [derived]. The screen, HA and the
    API all use this one value; the API rejects anything below 5.0 °C.
  - The figure that matters is the **room-air** on-threshold. The NTC reads
    warm (the enclosure dissipates 1–3 W), so an untrimmed board's room-air
    threshold is at or below its NTC threshold, and 3.7 °C is a safe upper
    bound until bench TH3 measures the offset and the resistor trim sets the
    room-air on-threshold to about 3 °C [pa §6.2]. After TH3,
    `BACKSTOP_ON_MAX` becomes the room-air upper tolerance for that board
    revision, and the floor is recomputed with the same rule.
  - The firmware frost floor therefore always acts before the backstop
    does, and the backstop stays a backstop. The default (5.0 °C) equals the
    floor, so no interim default is needed; v9's 6 °C / 43 °F interim rule
    is withdrawn.
- **Range:** `FROST_SP_MIN` ≤ `FROST_SP` ≤ **12.0 °C** (Q-F7 closed). The
  device refuses a value outside the range: it is not clamped, and the UI
  greys out the steps below the floor. The API rejects it with
  `rejected_below_floor` or `rejected_out_of_range` (§7.3).
- **°F** (UX v7 §8.9 item 2, accepted). The API is °C only. In °F mode the
  device offers only whole-°F steps whose °C value lies within
  [`FROST_SP_MIN`, 12.0 °C]: `frost_sp_min_f` = ceil(floor in °F),
  `frost_sp_max_f` = floor(12.0 °C in °F) = **53 °F**. Both are published
  in `capabilities` (§7.2).
  - With the 5.0 °C floor this is **41–53 °F** (as accepted).
  - 54 °F (12.2 °C) sent through the API → `rejected_out_of_range`;
    4.9 °C → `rejected_below_floor`.
  - A stored 12.0 °C is displayed as 53 °F (53.6 rounds down to stay in
    range on display) [proposal: display of a stored frost value rounds
    towards the range, so the shown value is always a selectable step].
- **Boot check.** If the persisted `FROST_SP` is below the floor at boot
  (for example after a board-revision change raised the floor), firmware
  uses the floor (rounded up to a step) and raises info alert A65 ("Frost
  setpoint raised to the minimum"). The stored value is rewritten only when
  an admin or the installer confirms it.
- **Disabling** (admin or installer) turns off the **firmware** frost call
  only (lead ruling on power5). **The hardware backstop is disabled only by
  the installer jumper `BS_DISABLE`** inside the device, which firmware reads
  and alerts (A63, §2.10). No setting, PIN or HA command reaches it. The UI
  says so when frost is disabled.

| Situation | Firmware heat calls | Cool/fan calls | Hardware backstop (§2.10) | Shown |
|---|---|---|---|---|
| `mode = off`, frost `disabled` | none | none | armed | "Off" (frost off, backstop still armed) |
| `mode = off`, frost `armed` | Only if the frost floor triggers (§3.6) | none | armed | "Off · frost protection 5 °C" (or the set value) |
| `mode = off`, frost `active` | W1 `CALLING` with reason `R_FROST` | none | armed | "Off · calling for heat (frost protection)" + alert A60 |
| `mode = cool` or `fan`, frost `active` | W1 per §3.6 (cooling ends first) | Cooling `HELD` with `R_FROST`; G stays on in fan mode | armed | as above |
| `control = safe_mode`, M1, M10, M11, M12, `F_READBACK_HW`, `F_PF_HW` (no `TRIP_PFHOLD`), commissioning | **none** (firmware frost included) | none | **armed; calls W1 if its sensor is cold** | the E-code or E21; "frost backstop still armed" |
| M4, M5, M5b, M6 on W1 or Y1, M8 (latched) | none | none | **blocked** (pa §5.9 scope) | the E-code; "Frost backstop blocked" |
| M7 on K_C, M16 on W1, `COIL_OK_KC` low | W1 blocked | per scope | **blocked** (W1 cannot be reached) | E12; "Frost backstop cannot heat: W1 …" |
| `BS_DISABLE` jumper fitted | normal | normal | **disabled** | A63 "Frost backstop disabled by jumper" |
| `power = brownout` (24 V too low, device up) | none, until recovery (§2.4) | none | blocked by `TRIP_PFHOLD` until clear address 10 (24 V back ≥ 1 s at ≥ 19.2 VAC, §2.4); no 24 V to heat with meanwhile | A73 kind `brownout` |
| `RAIL_DROP` (a dip that took V_bus below 15 V, device up) | dropped, then re-sequenced by hardware when AC returns | Y held by GAP until min-off; G re-sequenced | dropped, then re-sequenced if still cold | logged only (§2.4) |
| `F_EXT_ENERGISED` on W1 or G (a terminal powered from outside, E27) | none (ARM refused) | none | not ARM-gated, so **armed** unless the bridge also set `LATCH_M5`/`LATCH_M5b` (then `blocked{weld}`/`{master}`) [derived; if the bridge reaches W1, W1 is on whatever anything does] | E27; the backstop line from the live state (§2.11 rule 3; UX v9 §8.9 item 1) |
| `F_EXT_ENERGISED` on **Y1** (v6.1) | none (ARM refused) | none | **blocked** (BS_EN has ¬`TS_HI_Y1`; `blocked{ext_y1}`; lead ruling) | E27; "Frost backstop blocked" |
| `F_KICK_ARB` (v6.1, E28) | none (no relay can operate) | none | **cannot heat** (`blocked{kick_arb}`) | E28; "Frost backstop cannot heat" |
| `power` ∈ {`shutdown`, `dark`} | none | none | no power (it never runs from the cell) | A21, or dark |

- **Safe mode stays all-off for firmware** (Q-F3 closed). There is no
  firmware frost-only path. The hardware backstop is outside firmware and
  continues unless the table says otherwise.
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
| **Admin** (household) | Device **admin PIN**; in HA, **HA admin users** (§7.3) | Everything a user can, plus frost settings (§2.6), night setback, display and lock options, HA pairing and the primary client, ntfy (§7.6), and the "HA may acknowledge" switch |
| **Installer** | Separate **installer PIN** on the device only | Wiring and commissioning: profile, terminals, delivery type, `power_source`, units, the dew-point configuration, re-arm of INSTALLER-class faults (one latch per service-menu item, §5.3), clear address 13 for `BS_FAULT`. Frost settings, the A60 cold limit and ntfy too. Can reset the admin PIN. |

- Frost and ntfy settings need admin **or** installer. Wiring and
  commissioning settings need the installer.
- Every change records its role and origin (`last_change`, §2.1).
- HA can never act as the installer.
- An admin PIN session and an installer PIN session time out separately
  (UX owns the times).
- Neither PIN is ever sent over the API or logged. They are stored as salted
  hashes (Gate 2: the KDF) in the installer record (§5.5).

**PIN lockout** (UX v7 §8.9 item 5, accepted):

- Separate counters for the admin PIN and the installer PIN.
- After **5** consecutive wrong entries, entry is locked for **30 s**. Each
  further wrong entry doubles the lockout, to a **15 min** cap. The screen
  shows the remaining time.
- The counter and the lockout end (in op_time) are **persisted**, so a power
  cycle does not reset them. A correct entry resets the counter.
- **10** consecutive failures on either PIN raise **warning** alert **A68**
  ("Repeated wrong PIN entries"; lead ruling on UX v8 §8.9 item 2, was info),
  sent to HA, and to ntfy according to the ntfy `level` setting like every
  other alert (§7.6). It clears on the next correct entry, and acknowledging
  it is allowed for any role.
- Lockout never affects control, alerts or the backstop.

**PIN recovery** (UX v7 §8.9 item 4, accepted):

- **Admin PIN:** the installer (installer PIN session) can reset it. There is
  no recovery from HA.
- **Installer PIN:** the **recessed reset button** (HD-15; a readable,
  non-strapping GPIO that reaches only the MCU [pa §8.2]). Firmware accepts it
  only if **all** hold:
  1. 24 VAC is present (`power = c_ok`), so it is someone at a powered,
     installed unit;
  2. the button is pressed within the first **120 s** after boot;
  3. it is held continuously for **10 s** (debounced; any release restarts
     the count).

  Effect: **both PINs are cleared, nothing else.** Settings, HA pairing,
  ntfy, the commissioning record and every latched fault are kept. The next
  installer screen forces a new installer PIN. The event is logged and
  raises warning **A67** ("PINs reset with the reset button"), sent to HA
  and ntfy. A67 is ACK.
- The button has no other function in v1 (it never factory-resets settings
  and never touches outputs). Bench RB1–RB3 prove that it has no path to the
  relay logic or the backstop.

Validation:

- The direct profile needs at least one of W1/Y1.
- The demand profile rejects G.
- `power_source` is `c_direct` (or `dc_injected` on the bench).
- The PRESENT readback must match the configured terminals (M12).
- The commissioning check (§2.3) must pass for each configured channel, and
  the dynamic PCT must pass.

**Equipment observation check** (direct profile; Q-C3 ruling: **prompted,
can be skipped**). The commissioning flow prompts for it. It drives `fan`,
then cooling, then W1 heat, one at a time. An observer at the equipment
confirms "blower only", "condenser + blower" and "furnace, no condenser".

- **Evidence per step:** the thermostat's own read-back `on_confirmed` **and**
  the observer. This catches swapped W/Y conductors and a G wire that is not
  the blower. It is the only check for swapped W/Y at the furnace.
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
- **Record** `commissioning.observation`:
  - `result` ∈ {`passed`, `failed`, `skipped`, `not_applicable`}
    (`not_applicable` on the demand profile);
  - per step: result and evidence; which steps were skipped;
  - `by` (installer), `at`: while `time = unknown` the stamp is
    `(boot_no, op_time)` + `date_pending`, restamped on sync;
  - published as `commissioning_check_due: bool` (UX v7 §8.9 item 1): true
    after a skip, and after any configuration change that voids the record;
    false after a pass.
- **Skipped check:** commissioning completes and the device runs normally.
  Info alert **A66** ("Equipment check not done") is raised and stays until
  the check passes. Acknowledging A66 hides it from the main screen for
  **30 days** (it then returns); it stays in the alert list and in HA as a
  diagnostic attribute. A66 never affects control.
- A failed check is E22 (`Equipment check failed · <step>`), as before.
- **Authority:** running this check on live equipment is physical work. It
  needs Stefan's authorization for the identified site, revision and
  equipment (hardware-design gates). The spec defines behaviour only.

**Configuration change.** A change to the profile, terminals,
`power_source`, the PRESENT readback or the board revision returns the
device to `control = commissioning`. A boot-time mismatch does the same.

- ARM is clear while in commissioning, except for the single commanded
  output of an observation step.
- **The hardware backstop continues in commissioning** (§2.10).
- **A60 (room cold) is never suppressed** by commissioning (lead ruling on UX
  v5 §8.9 item 4, kept).
- Leaving commissioning applies the boot rules (full lockout, §3.8).
- Commissioning steps obey the same timers as normal calls (`Y_MIN_OFF`,
  `CHANGEOVER`); the screen shows the countdown.

### 2.8 Furnace adapter: v2 (deferred)

The furnace adapter is **deferred to v2** (requirements F7, Stefan
2026-12-10). In v2 it would create C at the furnace from a 4-wire
R/W/Y/G run and carry Y and G on one conductor. v1 firmware has no adapter
mode, no `c_adapter` power source, no YG line, no FB1 feedback and no adapter
commissioning.

So that v2 is not precluded:

- L1–L3 work on logical channels (§1.1). Only L4 maps them to relays.
- The state map keeps `power_source` as an enum, and `capabilities` (§7.2)
  can grow an `adapter` entry.
- The alert codes A74–A76 and E24, the reasons `R_ADAPTER_CHECK` and
  `R_RECHECK`, and the retired rows M19 and M20 stay **reserved** for v2.
- pa §7 keeps the hardware hooks (spare terminals, DNP steering diodes, a
  MODE strap footprint, a spare ADC channel and status bits).

The v2 design restarts from pa §7, power-architecture v4.3 §6 and the v7
spec in git history, and needs its own review.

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
    transition, as UX already defines for manual changes (**Q-S1 closed**:
    lead, yes).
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

Requirements (Freeze resilience) and pa §6: each thermostat has a
**hardware** circuit with its own two NTCs that calls W1 when its sensor is
cold, with the MCU, firmware, display or Wi-Fi dead, hung or in reset. It:

- calls through K_M + K_C with K_S released (pole A on W1), through the
  normal sequencer and the hardware interlock; **it never energises K_S, so
  it never closes Y**, and it forces COOL_FEED off and `SEL_d` low while it
  requests (`BS_CALL` = `BS_REQ` ∧ `NTC2_CONFIRM` ∧ ¬`BS_TEST_ACTIVE`, v6:
  a self-test window never produces `BS_CALL`);
- is **not gated by ARM, WDO or PRESENT**;
- needs 24 VAC: its supply `BS_PWR` comes from BUCK_C (V_CK/V_CH) on the
  coil rail, so it runs only while `CR_EN` holds, and **never from the
  hold-up cell** [pa §3.5, §6.3];
- has **no max-on timer** (pa §6.3: a timer would stop heat in a genuine
  long freeze).

The circuit is hw-electronics'. This section defines only what firmware does
with it.

**Thresholds** [pa §6.2; Q-F8 option (b)]: on (set `BS_REQ`) below
**3.0 °C**, off above **5.0 °C**, each **± 0.7 K at the NTC** (± 0.35 K
RSS); the confirm NTC must read below **7.0 °C**; `HOTx` above 30 °C;
`OPENx` below −30 °C (an open NTC). The NTC reads warm in the enclosure.
The **room-air** threshold is unknown until bench TH3 measures the offset
and a resistor trim per board revision sets the room-air on-threshold to
about 3 °C. Until then firmware publishes `room_air_known: false` with
`on_c_room` and `off_c_room` = `null` (§7.2), and the UI must not state a
room temperature at which the backstop acts. After TH3 the board-revision
constants fill them (lead ruling on UX v8 §8.9 item 4). The frost floor that
follows from these is 5.0 °C (§2.6).

**Inputs from hardware** (status chain, read every fast tick [pa §6.4]):

| Signal | Kind | Use |
|---|---|---|
| `BACKSTOP_CALL` | live | BS_EN asserted: the backstop is calling W1 now |
| `BS_REQ` | live | NTC1 latch says cold (raw request) |
| `BS_BLOCKED` | live | some fault, latch or configuration term of BS_EN or `BS_PERMIT2` is active (FAULT_SUM1 ∨ FAULT_SUM2, HOTx, OPENx, BS_DISABLE), or ¬`PCT_VALID` for > 1 s (v6); whether or not the sensor is cold (excludes the sensor terms and the transient sequencing terms) |
| `NTC2_CONFIRM`, `HOT1`, `HOT2`, `OPEN1`, `OPEN2` | live | diagnostics, M21 |
| `BS_PERMIT2`, `BS_PWR` (v6) | live | package 2's permit (the second, independent series switch Q_BS2); the backstop supply after both switches. Self-test expectations and diagnostics |
| `INJ_ON` (v6) | live | either self-test injection switch is out of its rest state. Expected only inside a `BS_TEST` window |
| `BS_DISABLE` | live | the installer jumper is fitted |
| `BS_TEST_ACTIVE` | live | a self-test window is running |
| `BACKSTOP_TRIPPED` | latch, set-dominant, survives MCU reset or hang (not total power loss) | the backstop called since the last clear; cleared by **clear address 12** only while BS_EN = 0 |
| `BS_FAULT` | latch | set by OPEN1/OPEN2 and by M22; cleared by **clear address 13** from the service menu only, while the cause is absent |
| NTC1, NTC2 temperature | external SPI ADC through 10 MΩ followers, ratiometric; read chain ± 0.25 K, ± 0.67 K vs the true NTC at 3 °C [pa §6.7] | plausibility (M21, A64), display and trip-point logging only; never used for control, and no path back into the backstop |

**The block terms** [pa §6.3, v6]:

```
FAULT_SUM  = LATCH_M5 ∨ LATCH_M5b ∨ TRIP_M4 ∨ TRIP_M6 ∨ TRIP_M8 ∨ BLOCK_W1 ∨ TRIP_PFHOLD ∨ BS_FAULT
             (built twice: FAULT_SUM1 in package 1, FAULT_SUM2 in a separate package)
BS_EN      = BS_REQ ∧ NTC2_CONFIRM ∧ ¬HOT1 ∧ ¬OPEN1 ∧ ¬FAULT_SUM1 ∧ PCT_VALID ∧ ¬BS_DISABLE
             ∧ ¬BS_TEST_ACTIVE ∧ ¬TS_HI_Y1 (v6.1)
             ∧ (SEL = 0 ∧ KS_POS = W1 for ≥ t_bbm) ∧ NEWCLOSE_OK   → Q_BS1
BS_PERMIT2 = NTC2_CONFIRM ∧ ¬HOT2 ∧ ¬OPEN2 ∧ ¬FAULT_SUM2 ∧ ¬BS_DISABLE          → Q_BS2
BS_CALL    = BS_REQ ∧ NTC2_CONFIRM ∧ ¬BS_TEST_ACTIVE
M22        = BS_REQ ∧ NTC2_CONFIRM ∧ (HOT1 ∨ HOT2) ∧ ¬BS_TEST_ACTIVE
```

**¬`TS_HI_Y1`** (v6.1, lead ruling) stops the backstop adding W1 to a Y1
that something outside the thermostat is powering. It is an analogue sense,
not an MCU output, so firmware still cannot disable the backstop through
it. A frost call that ends a cool call adds no delay (Y1 decays ≤ 32 ms,
inside the t_bbm wait). A stuck-high `TS_HI_Y1` comparator shows as
`BS_BLOCKED` with `F_EXT_ENERGISED` on Y1.

The hot and fault cut-outs each act on two series switches that share no
gate [pa §6.3]. Firmware reads the terms; it computes none of them for
control. It derives `BS_CALL` from the bits for its own cooling hold
(below), because hardware drops COOL_FEED on `BS_CALL` even when BS_EN is
blocked.

**What firmware cannot do (a design rule, checked at build time, §1.2):**

- No GPIO, peripheral route or configuration value can disable, bias or
  delay a backstop call **that is in progress**. Firmware has no "backstop
  off", override or threshold write. The admin "frost off" setting disables
  only firmware's frost call (§2.6).
- The only firmware outputs that touch the backstop are gated in hardware so
  that they act only while `BACKSTOP_CALL` = 0, and each is visible:
  - `BS_TEST` (cold then hot injection; **refused by hardware if `BS_REQ`
    is set at the edge**; ≥ 10 s lockout; BS_REQ force-restored to 0 at the
    window end). A real cold arrival during a window is delayed ≤ 0.25 s and
    never cancelled [pa §6.5]. Any test input may only make the backstop see
    cold or exercise its cut-out; it cannot suppress a real call (Q-F6
    ruling).
  - `BLK_TEST` and the P7 ACS injection (boot only, ARM = 1 with no
    request, `BACKSTOP_CALL` = 0).
  - Clear address 12 (`BACKSTOP_TRIPPED`, only while BS_EN = 0).
  - Clear addresses 1, 4–8, 10 and 13 clear latches that are FAULT_SUM
    terms: each can only **un**block the backstop, under its own gate
    (§5.3). There is no "clear all".
- **Only the installer jumper `BS_DISABLE` disables the backstop** (lead
  ruling). Firmware reads it, shows it and alerts it (A63). It cannot set or
  clear it.

**State `frost_backstop`** (state map §2.1). Evaluated every fast tick, first
match wins:

| Value | Condition | Shown (device and HA) |
|---|---|---|
| `unknown` | status chain unreadable (`F_READBACK_HW`) | E16 |
| `no_power` | `power` ∈ {`shutdown`, `dark`} (firmware publishes it on the way down; after that the device is offline and HA shows the backstop state as **unknown / offline, never "unpowered"** (UX v9 §8.9 item 2; §2.11, review #3 F7): offline does not prove power is lost [pa §6.4]) | with A21 |
| `calling` | `BACKSTOP_CALL` = 1 | **"Frost backstop calling for heat"**, on the main screen in every `control` state, safe mode included; A62 |
| `testing` | `BS_TEST_ACTIVE` = 1 (≤ 200 ms; normally not seen in HA because of coalescing) | detail screen only |
| `disabled_jumper` | `BS_DISABLE` = 1 | **"Frost backstop disabled by jumper"**; A63 |
| `fault{kind}` | `BS_FAULT` = 1, or an M21 condition (`OPENx`, `HOTx` while the main sensor reads < 25 °C, NTC ADC disagreement, self-test failure, `INJ_ON` outside a window); kind ∈ `open`, `short_or_hot`, `disagree`, `selftest`, `failon` | A64 (kind); INSTALLER service |
| `blocked{reason}` | `BS_BLOCKED` = 1 for any other reason; reason from the latches: `weld` (LATCH_M5), `master` (LATCH_M5b), `sequencer` (TRIP_M4), `uncommanded` (TRIP_M6), `overcurrent` (TRIP_M8), `w1_open` (BLOCK_W1 from M16), `w1_no_response` (BLOCK_W1 from M7), `pf_hold` (TRIP_PFHOLD), **`pct_invalid`** (v6: no latch set, ¬`PCT_VALID` for > 1 s), **`ext_y1`** (v6.1: `TS_HI_Y1`, Y1 powered from outside, with E27), `other` | with the fault's E-code: "Frost backstop blocked"; for `w1_open`: **"Frost backstop cannot heat: W1 open"**; for `pct_invalid`: "Frost backstop blocked: relay check not passed" |
| `blocked{kc_coil}` | `COIL_OK_KC` low: the K_C coil is open, so the backstop would close K_M but K_C cannot pick [pa §6.6]. Firmware-derived: hardware `BS_BLOCKED` may read 0. | **"Frost backstop cannot heat: relay coil open"** |
| `blocked{kick_arb}` | `F_KICK_ARB` (v6.1): the kick arbiter is stuck busy, so no relay can operate [pa §2.2.2]. Firmware-derived: hardware `BS_BLOCKED` reads 0. | **"Frost backstop cannot heat: relay driver fault"** (E28) |
| `armed` | none of the above | "Frost backstop armed" (detail screens only) |

- `brownout` is not a separate value: in a brown-out the backstop is blocked
  by `TRIP_PFHOLD` (`blocked{pf_hold}`) until firmware clears it (§2.4).
- A `RAIL_DROP` is not a separate value either: the call drops for the dip
  and re-sequences when 24 VAC returns. The state may briefly read `armed`
  before it returns to `calling`, and the event is logged (§2.4).
- **`armed` means armed.** Every other text follows the wording rules of
  §2.11: "still armed" only while the value is `armed` (or `calling`).
- **`BS_BLOCKED` alarm** [pa §6.4]. `BS_BLOCKED` = 1 continuously for
  **≥ 60 s** [proposal] outside a firmware-initiated test (boot `BLK_TEST`,
  P7) raises **A64 kind `blocked`** (alarm) unless an E-code that already
  says "Frost backstop blocked" is raised. Every `blocked` state is therefore
  both visible and alerted.
- **The W1 path faults that defeat the backstop** [pa §6.6]: an open W1 wire
  at the furnace and an open K_C coil. Firmware detects the wire at idle only
  (TS_W1 → M16, `BLOCK_W1`); a W1 wire that opens **during** a call is not
  seen until the call ends. It detects the coil within ≤ 1 s
  (`COIL_OK_KC`). Both raise E12 with the backstop line above. An electronic
  W1 input above about 1 MΩ also reads as open (an installer check). M16 is
  `TS_W1` ∧ ¬`TS_HI_W1` (v6.1); with `TS_HI_W1` set it is E27 instead.

**Firmware behaviour while `calling`:**

- **W1 is energised by the backstop.** For the hardware mismatch detectors
  it is a commanded heat call (BS_EN drives the sequencer) [pa §6.3], so no
  M6. Firmware likewise does not raise M6 or `F_STUCK_ON_W1` for W1 while
  `BACKSTOP_CALL` = 1, and the release check at its end is hardware's. W1
  energised with neither firmware nor `BACKSTOP_CALL` remains M6.
- **Cooling stops and is held.** Hardware drops COOL_FEED on `BS_CALL`,
  releases K_C, then K_S after t_bbm, then closes K_C onto W1 after another
  t_bbm [pa §6.3]. Firmware records a **protective stop of Y1** (min-run
  ignored; `Y_MIN_OFF` from the release) and holds Y1 `HELD (R_BACKSTOP)`, a
  condition with no time, while **`BS_CALL` or `BACKSTOP_CALL`** is set
  (v11: `BS_CALL` alone stops cooling in hardware even when BS_EN is
  blocked, so firmware holds on it too rather than retrying a cool start
  that hardware refuses). Then W1's min-off and `CHANGEOVER` run from the
  release time.
- **G is not driven by the backstop.** A firmware fan-only call continues.
  Fan-with-heat is firmware's job and follows the configuration as for any
  W1 call, if firmware is running.
- **Firmware's own W1 call is independent.** If the firmware frost floor is
  already calling, both request heat through the same path, which is one
  heating action. `call[W1]` shows firmware's call; the backstop is shown
  separately, never as `call[W1]`.
- **The relay operation counters** (§3.2) count backstop operations too
  (firmware sees them in the drive bits).
- **The charge governor** (§1.4) counts the backstop's coils like any other.
- **A60** (room cold) is raised as usual. The backstop calling never
  suppresses it.

**Alert A62** ("Frost backstop called for heat"):

- Raised on the `calling` edge (degraded class, persisted, sent to HA and
  ntfy at `urgent`). Stays raised after the call ends until acknowledged (ACK
  by user, admin or installer), because it means firmware's frost floor did
  not keep the room warm.
- Logged with the start, the end and the minimum T_ctrl and NTC readings seen.

**Trip record and clear address 12** [pa §6.4]. The record is **durable
before it is transmitted**: persisting and clearing never wait for HA,
ntfy or any network (§7.3 delivery):

1. At boot **before anything else that touches the latches** (§5.5 step 2),
   and at every fast tick, firmware reads `BACKSTOP_TRIPPED`.
2. If it is set and no open A62 covers it, firmware **persists the trip
   record to NVS first**, then raises A62. A trip found at boot is kind
   **`after_the_fact`** (the backstop called while firmware was dead, hung or
   rebooting).
3. Only after the record is persisted, and only while `BACKSTOP_CALL` = 0,
   does firmware write clear address 12 (hardware also gates it to BS_EN =
   0). A power cut between persist and clear gives one A62, not zero or two
   (the record carries the boot number that found it).
4. A latch that will not clear while `BACKSTOP_CALL` = 0 raises
   `F_READBACK_HW` (address 12 stuck or mis-decoded). A latch that never
   sets after a `calling` edge is found by bench BS9 and at boot
   (`BLK_TEST`).
5. Address 12 cannot clear `BS_FAULT`: that is address 13, the installer's
   service-menu action, refused while the cause is present.

**A62 `after_the_fact` window** (UX v7 §8.9 item 7, accepted). Firmware
stores a "latch seen clear" stamp `(boot_no, op_time, wall_time?)` at every
persist and at least every **10 min** while `BACKSTOP_TRIPPED` reads 0. The
A62 record carries:

- `window`: from the last "latch seen clear" stamp to the time it was found;
- `window_max_s`: that interval in seconds, wall time if both ends are
  known, otherwise `null` until the next sync, when it is computed like the
  A21 bound (§2.9);
- `outage_ref`: the id of the A21 for the same boot, if any;
- "time of call unknown". The latch says only that it happened in the
  window, not when or for how long.

**Plausibility and self-test (M21, M22)** [pa §6.4, §6.5, §6.7]:

- **Implausible call** (alarm): `BACKSTOP_CALL` = 1 while the main control
  sensor (T_ctrl, any valid source) reads **> 7 °C** for **≥ 2 min** (the
  confirm limit [pa §6.2]; the same figure in power-architecture and here,
  review #3 F8) → **A64 kind `implausible`**. Firmware takes no action
  against the call (it cannot).
- **M21 cross-checks** (each persisting ≥ 2 full ticks): `OPENx`; `HOTx` while
  the main sensor reads < 25 °C; for ≥ 30 min at idle (no coil held, so the
  enclosure is near equilibrium):
  - NTC1 vs NTC2 ADC readings differing by **> 2.0 K** (pa estimates
    ≤ 1.5 K apart in the same air plus 0.5 K for the two read chains);
  - either NTC differing from T_ctrl by **> 8 K** (the NTC sits in the warm
    enclosure, so the offset to room air is several K until TH3; the
    ± 0.67 K absolute accuracy is small against it);
  → `F_BACKSTOP_SENSOR`, INSTALLER, `frost_backstop = fault{disagree}`, A64.
  **Lead ruling (Q-F9, accepted):** these limits and the drift band below
  are **provisional** and are finalised after bench TH3 / P11(e).
- **Trip-point readings** (HD-16 closed; pa §6.7 "in-service threshold
  check"). At every `BS_REQ` set and reset edge seen in the fast tick,
  outside a `BS_TEST` window, firmware logs the NTC1 ADC reading taken in
  that tick (and NTC2's), with the time and whether the edge was a real
  call or the end of one. The shared NTC error cancels, so the log gives the
  board's actual comparator thresholds to ± 0.25 K (plus ≤ 1 s of
  temperature change, negligible for a room). Firmware keeps the last 8
  edges of each kind in NVS and publishes `trip_on_c_measured` and
  `trip_off_c_measured` (the latest edge of each kind, or `null`) in
  diagnostics and HA (§7.2).
  - **Drift report** (provisional, Q-F9): a measured on-edge outside 3.0 ± 0.7 K
    (or off-edge outside 5.0 ± 0.7 K) by more than the 0.25 K read chain
    raises **A64 kind `drift`** (info, AUTO). It is a service item only: the
    backstop still acts at its own threshold, and the frost floor's margin
    is 1.0 K, so a drift up to that margin is reported before the floor's
    ordering is in doubt.
  - The readings never feed back into the backstop or into `FROST_SP_MIN`;
    a change to the floor needs a board-revision constant (§2.6).
- **Daily self-test `BS_TEST`** (pa §6.5 leaves the timing to firmware):
  - Scheduled once per 24 h of op_time [proposal], in the first idle window
    after the due time: no channel calling or pending, K_M open,
    `BACKSTOP_CALL` = 0, **`BS_REQ` = 0** (hardware refuses the edge
    otherwise), no `TRANSFER_PENDING`, not in a flash slot, not in the first
    5 min after boot (§5.5 runs its own). Never twice within the hardware's
    10 s lockout.
  - Firmware raises one edge and samples the status chain in each phase:
    phase A (0–100 ms, sample at ≈ 70 ms): `BS_REQ` = 1, `NTC2_CONFIRM` = 1,
    **`BS_PERMIT2` = 1, `BS_PWR` = 0** (Q_BS1 held off by the window),
    `BS_TEST_ACTIVE` = 1, `INJ_ON` = 1, `BACKSTOP_CALL` = 0; phase B
    (100–200 ms, sample at ≈ 170 ms): `HOT1` = `HOT2` = 1, **`BS_PERMIT2` =
    0** (proves Q_BS2's gate path) and `BS_REQ` = 0 (the latch reset); after
    250 ms: `BS_TEST_ACTIVE` = 0, **`INJ_ON` = 0**, `BS_REQ` = 0
    (force-restored) and everything back as before.
  - The window never trips control: `BS_CALL` and M22 exclude it in
    hardware, so firmware never stops cooling, raises A62/A64 `failon` or
    logs a trip point for anything seen inside it.
    The sampling uses a timer task for the two reads only; it touches no
    output. If the ADC is sampled in the same reads, phase A reads
    −7.2…−1.1 °C and phase B 50.5–59.8 °C [pa §6.5]; an ADC reading
    outside those bands is logged (it checks the read path, not the
    backstop) and does not by itself fail the test [proposal]. The
    `BS_REQ` edges inside a test window are not trip-point readings.
  - If `BS_TEST_ACTIVE` does not set and `BS_REQ` was set at the edge (the
    hardware refused it because the sensor went cold) the run is retried at
    the next idle window; it is not a fault. If it does not set with
    `BS_REQ` = 0 at the edge and outside the lockout, that is a self-test
    failure.
  - **`INJ_ON` = 1 outside a window** for ≥ 2 full ticks → **M21
    `F_BACKSTOP_SELFTEST`**, A64 kind `selftest` (an injection switch stuck
    in its test position) [pa §6.5].
  - Any other mismatch → **M21 `F_BACKSTOP_SELFTEST`**, INSTALLER, A64 kind
    `selftest`.
  - `BS_REQ` = 1 outside a test while NTC2 is warm (no call) for ≥ 10 min →
    M21 kind `disagree` (the stuck-cold injection switch case of pa §6.5).
  - If no idle window occurs for 72 h of op_time, the test is logged as
    overdue (no alert) [proposal]; a radiant heat call that runs for days is
    the expected cause.
- **M22 fail-on** (hardware: `BS_REQ` ∧ `NTC2_CONFIRM` ∧ (`HOT1` ∨ `HOT2`) ∧
  ¬`BS_TEST_ACTIVE` → removed through Q_BS1 and Q_BS2 and `BS_FAULT`
  latched [pa §6.3, §6.6]): firmware raises A64 kind **`failon`**,
  INSTALLER. It is never raised for a test window.
- **A backstop that never calls** cannot be detected in service except by
  the daily self-test (which proves the comparators, latch and injection,
  not the NTC placement) and the installer field test (Q-F6 ruling: chill
  the sensor; bench BS1).

**HA** (§7.4):

- `binary_sensor.<name>_frost_backstop_calling` (device class `heat`);
- an enum sensor for `frost_backstop` with the reason as an attribute, and
  the NTC readings and measured trip points as diagnostic attributes;
- A62, A63 and A64 as alerts with report levels;
- `call_reason = backstop` on the climate entity.

The integration's own offline alert (§7.5) covers the case where the
thermostat is dead and only the backstop is running. HA then shows the
backstop state as unknown / offline, never "unpowered" (§2.10 `no_power`).

### 2.11 One state enum and permission table (review #3 F8)

The device, the UI and the HA integration use **one** set of layers for
every output. They are separate fields and are never merged into one word:

| Layer | Field | Values | Source | Means |
|---|---|---|---|---|
| Intent | `call[ch]` | §2.2 (`NOT_CALLING` … `FAULTED`) | L3 | what firmware wants |
| Raw request | `req[ch]` | `0` / `1`: the REQ_W1, REQ_Y, REQ_G pins as read back; for the backstop `BS_REQ` (its sensor says cold) and `BS_CALL` | status chain | what was asked of the hardware; **not** proof of anything at a terminal |
| Hardware permission | `perm[ch]` | `allowed`; `gated{reason}` (transient: `not_armed`, `ac_fail` (no new close), `gap` (Y until address 11), `transfer`, `test_window`); `blocked{latch}` (a latch in §5.3) | status chain | whether hardware would let the request through; for the backstop `perm` is `BS_EN` / `BS_BLOCKED` |
| Confirmed terminal | `out[ch]` | §2.3: `on_confirmed`, `on_unconfirmed` (bench), `off_confirmed`, `settling`, `open`, `external`, `faulted`, `off_no_ac`, `not_present`, **`unknown`**; for the backstop `frost_backstop` (§2.10) | read-back | what the terminal is doing, as far as the senses can show |
| Link | `ha_link` (device, per client) and the integration's availability | device: `connected` / `lost` / `never` (§7.3); integration: `available` / **`offline`** | §7.3 | whether HA is seeing current state at all |

- **`unknown`** is a device value. While the status chain is untrusted
  (`F_READBACK_HW`, E16) every `out[ch]` **and** `frost_backstop` read
  `unknown`. A previous `on_confirmed`, `off_confirmed` or `armed` is
  withdrawn, never held over.
- **`offline`** is never sent by the device. The integration sets every
  entity `unavailable` when its session closes or after 90 s without a frame
  on it (§7.3). It must not render a last-known call, "off" or "armed" as
  current; it may show last-known values only labelled with their time.

**Wording rules** (device and HA; UX owns the words, these are the
conditions):

1. "Calling for …" only when `out[ch]` = `on_confirmed` (the bench's
   `on_unconfirmed` has its own words). A raw request or a permission alone
   is "call sent" / "waiting".
2. "All outputs off" (or "everything off") only when every configured
   `out[ch]` is `off_confirmed` (or `off_no_ac` with "no 24 V"). Otherwise
   the text describes firmware's intent ("thermostat calls stopped") and
   shows the terminals that are not confirmed off.
3. "Frost backstop still armed" only when `frost_backstop` = `armed`, and
   "… calling" only when it is `calling`. Every other value says what it is
   (blocked, fault, disabled by jumper, no power, unknown); `unknown` and
   `offline` never read as armed.
4. Safe mode and every E-code: "thermostat calls stopped" plus the backstop
   line from rule 3.

**The one permission table** is §5.3's scope table. It lists, for every
fault row and every transient hardware condition (`pf_hold`, `RAIL_DROP`,
transfer, the `BS_TEST` window, `F_EXT_ENERGISED`, read-back `unknown`,
HA `offline`), what firmware may call, what the firmware frost floor may do
and what the backstop does. pa §5.10's "Allowed after" column is its
hardware source; §2.6's situation table and the UX screens are views of it.
Tests: §9.2 group 9 (each row), group 13 (`offline`).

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

**Relay operation counters** (requirements F10; lead ruling on power5).
Firmware counts operations **per relay** (K_M, K_C, K_S, K_G) from the
rising edges of the drive bits in the status chain, so every operation
counts: normal calls, the backstop, the dynamic PCT, `BLK_TEST` and
commissioning. The counters are persisted with the other counters (at least
every 10 min and at shutdown step 3; at most one persist interval of
operations can be lost on a hard reset). They are shown in diagnostics, sent
in the HA diagnostics payload, and logged (one log line per relay per day
and on every 10 000 operations). Firmware sets **no limit and takes no
action** on them. The rated life is the relay choice's (target 1 M, minimum
300 k electrical operations at the real load [req F10; bench R-series and
the cycling rig]). K_M and K_S are dry-switched, so they wear mechanically,
not electrically [pa §5.3]. The protection timers below already bound the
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
| `CHANGEOVER` | 5 min after the last W1 or Y1 off before the other starts | Both directions; in addition to `Y_MIN_OFF` and the hardware sequencing (t_bbm = 60 ms ± 15 %, ≥ 50 ms [pa §5.3]) |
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

1. Hardware [pa §5.3–§5.9]: reset, V_SYS supervisor, watchdog, ARM, the
   AC_FAIL detector with GAP and `NEWCLOSE_OK`, the PF comparator with
   `Y_PF`, the hold timer, the sequencer (K_M leads and lags by t_bbm; K_S
   changes only with K_C open), the W1/Y1 interlock, the idle detectors and
   `PCT_VALID`, the release check, the mismatch trips and the BLOCK latches
   (M1–M8, M10–M12, M16, M18).
   - **W1/Y1 interlock.** K_S pole A is a changeover, so W1 and Y1 cannot be
     energised together by the thermostat: designed overlap is **0**, also
     under any single in-model fault. The pa §5.11 bounds (unrequested
     terminal ≤ 60 ms once, W1 pulse ≤ 10 ms once, late ≤ 80 ms once,
     calculated 79 ms [req, pa v6.1]) are the acceptance limits under a forced fault (bench T-F3, R5,
     R10–R12, R15). K_S is force-guided (lead ruling), so pole B (the K_C
     coil feed) follows pole A.
   - `REQ_W1` ∧ `REQ_Y` together produce **no** call (both feeds require the
     other's absence) [pa §5.3]. Firmware never raises both; if it did, no
     relay would move and firmware logs an internal error (host-tested,
     §9.2).
   - COOL_FEED requires ¬`BS_CALL`: a backstop request removes cooling in
     hardware.
   - **The hardware frost backstop** sits alongside these, outside firmware
     precedence: nothing at levels 2–9 can stop it, and it can only call W1
     through the interlock (§2.10).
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
3. If G is not energised, the hardware blocks G (M7, BLOCK_G, no ARM clear)
   within ≤ 32 ms of t_gate [pa §5.9]. This produces `F_NO_RESPONSE_G` (E14, kind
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
- **A60 cold limit** `A60_LIMIT` (UX Q16; lead ruling on UX v8 §8.9 item 5):
  default **7.0 °C / 45 °F**, the same default as HA's `T_COLD` (§7.5);
  installer- or admin-set per site, range `FROST_SP_MIN` … 15.0 °C (°F
  whole steps inside it) [proposal for the range]. A60 is raised when
  T_frost < `A60_LIMIT` for ≥ 5 min, **or** while the frost floor is
  `active`, whichever comes first; it clears when T_frost ≥ `A60_LIMIT` +
  1.0 °C and the frost floor is not active [proposal: hysteresis and the
  5 min delay]. It works whether frost is enabled or not, in every mode,
  and is never suppressed by commissioning or a fault. With no valid
  frost-eligible source it cannot be evaluated (A10 instead). Published in
  `capabilities` (§7.2) as `a60_limit_c`; set on the device only by an
  admin or the installer (no API command in v1 [proposal]); the device
  offers no step below `FROST_SP_MIN`.
- The **firmware** frost floor never acts in safe mode, `shutdown`, or with
  a latched fault whose scope blocks all channels (§5.3), **including a
  master short (M5b; lead ruling Q-M2b: block all and alert)**. It also
  cannot act if W1 itself is blocked (M7/M16 on W1). A non-responding **Y1
  or G**, or an open **G**, blocks only that channel; an open Y1 is not
  detected at idle at all (v6.1, §2.3), so at Sun Peaks an open Y1 input
  never blocks frost heat on W1 (Q-M2 closed).
- These are limits of the firmware floor only. **The hardware backstop
  (§2.10) continues in safe mode and through M1, M10, M11, M12, M7 on Y1 or
  G, M16 on G, and `F_EXT_ENERGISED` on W1 or G.** It is blocked by the pa
  §5.9 backstop column: M4, M5, M5b, M6 (latched), M8, BLOCK_W1 (M7 or M16
  on W1), M21, M22, `TRIP_PFHOLD` (M3), `TS_HI_Y1` (Y1 powered from
  outside, v6.1), `F_KICK_ARB` (v6.1) and the `BS_DISABLE` jumper; and it
  has no power at M2 or without 24 VAC.
- Only an admin or the installer can disable the firmware floor (§2.6). Only
  the installer jumper disables the backstop.

### 3.7 (removed) Steal-mode cooling admission

Removed by the scope change: no store-powered cooling, no T_max, no
`R_POLICY_UNSET`, no `R_CHARGING`. Q-P1 is withdrawn.

### 3.8 Reboot and power-loss recovery

- Outputs are off in hardware during reset and boot (ARM low, the 595 OE
  held off, every latch POR-cleared). Nothing is requested before
  `BOOT_HOLD` and the boot self-test (§5.5). The hardware frost backstop is
  unaffected by an MCU reset; after a full power-up it waits `PCT_VALID`
  (≥ 100 ms). Firmware reads and persists its latch first at boot and reports
  any call it missed (A62 `after_the_fact`, §2.10).
- Every boot counts as "every channel just stopped". All min-off and
  changeover timers start at boot [pa §5.10: every re-arm applies the min-off
  timers]. No persisted timestamp may shorten a lockout. There is no RTC (lead
  ruling), and wall time is unknown at boot (§2.9).
- If the backstop is calling when firmware boots, W1 is already energised by
  it. Firmware does not count that as a firmware call; `BOOT_HOLD` and
  `W_MIN_OFF` apply to firmware's own W1 call, and Y1 is `HELD
  (R_BACKSTOP)` as in §2.10.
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

The fault matrix is hw-electronics' (pa §5.9, with the timing and permission
table pa §5.10). This section is firmware's response to each row. Row IDs
are stable: M9, M13, M19 and M20 are retired (M19/M20 reserved for the v2
adapter); M4 is redefined as the sequencer fault; M15 is the generic
equipment-plausibility row; M21 and M22 are new (the backstop).

### 5.1 Three classes

| Class | Rule |
|---|---|
| **Control untrustworthy** → `safe_mode` or "all blocked" | Every firmware call off, firmware frost included. Persistent alert. Re-arm per §5.3. **The hardware frost backstop continues** unless its column in §5.3 says blocked (pa §5.9 "Blocks BS?"), or 24 VAC is lost (§2.10). |
| **Channel fault** | That channel is `FAULTED`; the others continue (scope table §5.3). |
| **Inputs or network degraded** | Keep controlling on the best valid source. Frost stays armed. Actionable alerts. |

### 5.2 Firmware response per matrix row

- "HW" is the independent hardware path [pa §5.9]. "FW" is firmware's
  response. FW is always a second path, never the only containment, except
  where the matrix itself names firmware (M10, M11, M12, M15, M17).
- Firmware's own ARM clear, when it sees a condition first, happens within
  one fast tick.
- "Scope" is the latched block after the post-trip dynamic PCT (§5.3).
- Deadlines are pa §5.9's, from the fault to the de-energised terminal,
  relay release included. Firmware adds nothing to them.
- The permission column ("allowed after") is pa §5.10's timing and
  permission table, which is firmware's hardware reference for what may run
  after each fault; §5.3 is the single firmware permission table built on
  it (§2.11). §9.2 group 6 tests each of its **21** rows (v6 adds row 19,
  transfer; row 20, coil rail; row 21, external bridge).

| Row | Fault | HW containment, deadline [pa §5.9] | FW detection | FW response | Scope (firmware calls / backstop) | Re-arm | Alert |
|---|---|---|---|---|---|---|---|
| M1 | MCU hang, wrong task feeding, extra or missing WDI edges | WDO → ARM cleared, ≤ 1.85 s | Next boot: reset reason | Boot rules; counts towards the reboot loop (§3.8) | all / **continues** | AUTO after reboot and self-test | A50 if looping |
| M2 | V_SYS brown-out / POR / empty cell | supervisor: every drive off, ≤ 10.1 ms; latches POR-cleared. W1 pulse expected 0; **≤ 10 ms, once,** only with a K_S-supply fault during cooling, latched `BLOCK_Y1` (pa row 13) | Next boot: reset reason and power history | Boot rules (`power = dark` while it lasts) | all / no power | AUTO | A21 if AC loss preceded it |
| M3 | Input power failing (C or R loss, gap, deep sag) | AC_FAIL: COOL_FEED off, GAP, no new closes; hold timer → `TRIP_PFHOLD`. Y ≤ 23.9 ms; W1/G/BS ≤ 1.624 s (≤ 1.693 s with a weld). **Path (b):** the coil rail drops every relay, the backstop included, ≤ 1.40 s (≤ 1.65 s if `CR_EN` fails on), 43 ms at full load; on a recovering gap the sequencer re-runs and `RAIL_DROP` latches (pa row 20) | AC_FAIL and PF IRQ; V_AC and V_bus ADC; `RAIL_DROP` | §2.4: Y1 stopped in hardware; `T_C_LOST` = 1.0 s → `brownout` or `shutdown`, Y → W1 → G. A gap < 1.0 s gives `ac_gap` (F17): Y1 min-off restarted from the time GAP was set. `RAIL_DROP`: log, min-off restart, clear address 14 (§2.4). | all / continues during ride-through while V_bus ≥ 15 V, **blocked after `TRIP_PFHOLD`** until clear address 10 (§2.4) | AUTO when AC_FAIL clear ≥ 1 s and V_AC ≥ 19.2 VAC: address 10 (backstop, whatever other latches are set), then the boot rules | A21 (shutdown); A73 kind `brownout`; A72 (> 3 short dips in 24 h) |
| M3 (`F_PF_HW`) | Detector cross-checks disagree for ≥ 1 s, or the boot proof test P7 fails | — | Every full tick; boot | ARM refused | all / continues, unless the cause is an ACS stuck "absent" (then `TRIP_PFHOLD` blocks it: alarm, §2.4) | **ACK** (re-runs P7 and the cross-check); **INSTALLER** after 3 occurrences in 7 days of op_time (R3) | E25 |
| M4 | **Sequencer fault**: K_S position changes while K_C is driven, shows closed, or HC is live (KS_POS edge ∧ (DRV_KC ∨ ¬CC ∨ ¬HC_DEAD)) | edge detector → ARM clear ≤ 20 µs; K_C release ≤ 10 ms. W1+Y1 overlap 0. The inhibit is independent: `TRANSFER_OK` needs `RH_DEAD` ∧ `HC_DEAD` (bench R11, R15) | `TRIP_M4` | `F_INTERLOCK`; `safe_mode` | all / **blocked** | INSTALLER | E11 |
| M5 | **K_C or K_G closed while undriven** (weld, driver or feed short) at idle, or the release check failed at the end of a call | idle: nothing closes (`LATCH_M5`); release fail: K_M opens, ≤ 80 ms after the drive drop (calculated 79 ms) | `LATCH_M5`; which channel had just dropped (release check) | Idle: `F_STUCK_ON` (K_C and K_G not distinguishable; firmware's attribution aid is logged only, §2.3). Release check: `F_STUCK_ON_x` kind `welded` for the channel that just dropped. | **all / blocked** | ACK + dynamic PCT pass; a 2nd within 24 h (op_time) → INSTALLER | E26 (idle), or E12–E14 kind `welded` (release check) |
| M5b | K_M closed while undriven | `LATCH_M5b`; channels still gate | `LATCH_M5b` | `F_MASTER_SHORT`; ARM refused | **all / blocked** (lead ruling Q-M2b) | INSTALLER | E10 |
| M6 | Uncommanded or wrong terminal during a call: K_G closed while undriven, K_C closed while undriven during a G call, poles A/B disagree | `TRIP_M6`: ARM cleared, K_M dropped. ≤ 32 ms; wrong terminal at a call start ≤ 60 ms | `TRIP_M6` + attribution bits `M6_x`; then a post-trip dynamic PCT. W1 energised while `BACKSTOP_CALL` = 1 is **not** M6 (§2.10). | Post-trip PCT: persistent signature → **M5 (all)**. Healthy, G only → `F_STUCK_ON_G`. Healthy, W1 or Y1 → `F_STUCK_ON_x` kind `short`, all blocked. ≥ 2 channels or GAP set → `F_AC_INTERRUPT` and the `ac_gap` rule (§2.4). | W1 or Y1: **all / blocked**. G with a healthy PCT: **G only / continues** (the backstop is blocked only while `TRIP_M6` is latched, i.e. until the post-trip clear). | `F_STUCK_ON_x`: ACK (2nd in 24 h → INSTALLER). `F_AC_INTERRUPT`: AUTO ≤ 3 per 24 h, then ACK | E12–E14 (kind `short`) / A72 |
| M7 | Commanded, not energised: coil open, contact open, K_S stuck or welded (force-guided: K_C unfed), the coil rail failed (`RAIL_OK` low with AC present), **V_KS failed** (`V_KS_PG` low: COOL_FEED off; `V_KS_FAULT` → `BLOCK_Y1`, pa §5.10 row 18) | BLOCK per scope, ≤ 32 ms; no ARM clear. V_KS: K_C ≤ 10 ms after `V_KS_PG` falls; with a collapse during cooling, W1 ≤ 10 ms once | `BLOCK_x`, `M7_x`, `V_KS_FAULT`, then a dynamic PCT and `COIL_OK_x` to name the relay | `F_NO_RESPONSE_x` with the relay named (`steering` for K_S and V_KS) | **the function that cannot be reached** (§5.3): K_C → W1 and Y1; K_S stuck at W1 or V_KS failed → Y1 (`BLOCK_Y1`); K_S stuck at Y1 → W1; K_G → G. Backstop **blocked only if W1 is blocked** | ACK + dynamic PCT. **V_KS (v6.1):** with ARM = 0, clear **15** (`V_KS_FAULT`), then **2** (`BLOCK_Y1`), then the dynamic PCT; its K_S step re-sets `V_KS_FAULT` with no terminal energised if the fault persists | E12–E14 (kind `no_response`) |
| M8 | Overcurrent > 5 A peak: terminal short, call wire to C, transformer fault | `TRIP_M8`; K_M dropped, ≤ 10 µs + 10 ms | `TRIP_M8` | `F_OVERCURRENT`; `safe_mode` | all / **blocked** | INSTALLER | E17 |
| M9 | *(retired in power5: no power semiconductors)* | — | — | — | — | — | (E18 retired) |
| M10 | t_bbm timer short (< 50 ms) | — (FW self-test with TEST, no call) | Boot and daily self-test | ARM refused; `safe_mode` | all / **continues** (pa §5.9 v6 justification: the transfer is gated physically by `RH_DEAD` ∧ `HC_DEAD` and K_C is fed through K_S, so a short t_bbm cannot cause a wrong terminal or K_S switching under load; it only shortens K_M's dry lead/lag, which costs K_M contact wear; pa row 15 "backstop only") | INSTALLER | E19 |
| M11 | Watchdog stuck "OK" | — | Boot self-test (deliberately late kick) | ARM refused; `safe_mode` | all / continues | INSTALLER | E15 |
| M12 | PRESENT readback ≠ installer configuration | — | Every fast tick | `safe_mode` within ≤ 1 s | all / continues | INSTALLER | E23 |
| M14 | TVS open (latent) / short (looks like M5) | none / `WELD_DET` | as M5 | as M5 | as M5 | as M5 | as M5 |
| M15 | Equipment plausibility (generic; firmware owns thresholds) | — | §5.7: A61 (heat not effective) is this row | Warning only; the call continues | none | ACK | A61 |
| M16 | Open load on **W1 or G** (v6.1: an open Y1 is not visible at idle): terminal unconnected, broken wire, input > ≈ 1 MΩ, or a weak partial bridge | `BLOCK_x` at idle: x never closes | `TS_x` ∧ ¬`TS_HI_x` at idle (never raised while `TS_HI_x` is set) | `F_OPEN_W1` / `F_OPEN_G` | **that channel only**; backstop **blocked if x = W1** | ACK + PCT pass | E12 / E14 (kind `open`) |
| M17 | Hold-up warning: charging > 30 min of charge-allowed time, cell hot or NTC fault, low capacitance (calibrated). Never for normal charging. | — | V_SUP, cell NTC, C_est (§2.4) | `F_HOLDUP_DEGRADED`; charging inhibited while hot | none | AUTO when cleared | A23 |
| M18 | Hold-up cell overvoltage | OV comparator → Q_CELL, ≤ 1 ms | `LATCH_M18` | `F_HOLDUP_OV`; hold-up disabled | none | INSTALLER (service) | A24 |
| M21 | **Backstop sensor fault**: NTC open or shorted, HOTx while the main sensor reads < 25 °C, NTC disagreement (ADC, §2.10), failed `BS_TEST`, **`INJ_ON` outside a test window** | `BS_FAULT` (open) / inhibited (hot) | OPENx, HOTx, NTC ADC cross-checks (± 0.25 K chain [pa §6.7]), `BS_TEST` and `INJ_ON` (§2.10) | `F_BACKSTOP_SENSOR` / `F_BACKSTOP_SELFTEST` | **backstop only**; normal heating unaffected | INSTALLER (service; clear address 13 while the cause is absent) | A64 kind `sensor` / `selftest` / `disagree` |
| M22 | **Backstop fail-on**: `BS_REQ` ∧ `NTC2_CONFIRM` while an NTC reads > 30 °C, outside a test window (¬`BS_TEST_ACTIVE`) | BS drive removed through Q_BS1 (HOT1) **and** Q_BS2 (HOT2), ≤ 11 ms after the hot threshold; `BS_FAULT` | `BS_FAULT` with HOTx | `F_BACKSTOP_FAILON` | **backstop only** | INSTALLER (service; address 13) | A64 kind `failon` |

M13 (harvest), M19 and M20 (adapter) are retired; M19/M20 are reserved for
v2.

Firmware-only rows (not matrix rows):

| Fault | Detection | Response | Scope (firmware / backstop) | Re-arm | Alert |
|---|---|---|---|---|---|
| `F_READBACK_HW` | `T_SETTLE_MAX` exceeded; clamp self-test; status-chain integrity; the boot selectivity test (§5.5); a latch that will not clear (including `BACKSTOP_TRIPPED`); a clear address or strobe stuck or mis-decoded; a transfer pending > 2 s with no latch explaining it; **`TS_x` = 0 with `TS_HI_x` = 1 at idle** (v6.1: a comparator fault) | Latched | all / continues (its state shows `unknown`) | INSTALLER | E16 |
| `F_EXT_ENERGISED` (pa row 21, out of model) | **`TS_HI_x`** at idle with K_M open (v6.1; evaluated before M16, §2.3). A latch the bridge also sets (`LATCH_M5`/`M5b`) is kept and logged, but **E27 is the only E-code raised** (no E26, E12–E14 or M16; UX v9 §8.9 item 3, lead ruling); the backstop line follows the live state | ARM refused; logged with the terminal | all / **continues** for W1 or G unless the bridge also set a latch that blocks it [derived: not ARM-gated; if the bridge is W1, W1 is on regardless]; **blocked for Y1** (BS_EN ¬`TS_HI_Y1`, lead ruling) | INSTALLER (after the wiring is fixed and an idle signature is healthy) | **E27** |
| **`F_KICK_ARB`** (v6.1) | `KICK_BUSY` = 1 on two consecutive fast-tick reads with no new drive edge, `BS_REQ` edge or `RAIL_OK` return between them (§2.3) [pa §2.2.2] | Latched; every REQ and ARM dropped | all / **cannot heat** (no relay can operate; `blocked{kick_arb}`) | INSTALLER | **E28** |
| `RAIL_DROP` (pa row 20) | the latch, with `RAIL_OK` back (§2.4) | Log; Y min-off restart; clear address 14 | none (W1/G/backstop re-sequence in hardware) | AUTO | none (counted in A72's dips) |
| Commissioning failure | Idle signature "nothing seen" with R–C present; dynamic PCT failure at commissioning; observation check failed (if run, §2.7) | ARM refused | all / continues | INSTALLER | E22 |
| `F_G_OPEN` | G faults or stops being confirmed during cooling | Protective stop of Y1 (min-run ignored) | Y1 (G per its own row) | AUTO when G is confirmed again; > 2 in 24 h → ACK | E14 |
| `ac = low` | V_AC < 18.7 VAC measured; release > 19.2 VAC (§2.3) | New firmware calls refused; running calls continue | none / continues (not V_AC-gated) | AUTO | A73 |
| Backstop calling | `BACKSTOP_CALL` = 1 (§2.10) | Y1 protective stop, `HELD (R_BACKSTOP)` | Y1 | AUTO on release | A62 |
| Backstop called while firmware was not running | `BACKSTOP_TRIPPED` set with no A62 covering it | Persist, then clear address 12 | none | — | A62 kind `after_the_fact` |
| Backstop calling implausibly | `BACKSTOP_CALL` while T_ctrl > 7 °C for ≥ 2 min (§2.10) | Alarm only (firmware cannot act on the backstop) | none | ACK | A64 kind `implausible` |
| Backstop trip point drifted | Measured `BS_REQ` edge reading outside the board's stated band (§2.10) | Logged; diagnostics | none | AUTO | A64 kind `drift` (info) |
| `F_CHG_INH_HW` | `CHG_INH_HW` disagrees with the expected value for ≥ 2 s (§1.4) | Warning; charging state as hardware leaves it | none / none | ACK (condition cleared) | **A25** |
| Backstop blocked outside a test | `BS_BLOCKED` ≥ 60 s, or `blocked{kc_coil}`, not already explained by an E-code (§2.10) | Alarm | none (it *is* the backstop's state) | AUTO when it clears | A64 kind `blocked` |
| Backstop disabled by jumper | `BS_DISABLE` = 1 | Warning, persistent while fitted | none | AUTO when removed | **A63** |
| Frost setpoint below floor | §2.6 boot check | Use the floor | none | admin/installer confirms | A65 (info) |
| Observation check skipped or voided | §2.7 | Reminder | none | AUTO when the check passes | **A66** (info) |
| PINs reset with the reset button | §2.7 | Logged | none | ACK | **A67** |
| Repeated wrong PINs | §2.7 | Lockout | none | AUTO on a correct entry | **A68** (warning, v11) |
| ntfy failing | §7.6 | Retry with backoff | none | AUTO on a success | **A69** (info) |
| Reboot loop | §3.8 | Rollback, then `safe_mode` | all / continues | INSTALLER | A50 / E21 |
| Settings corrupt | §5.5 | User: defaults. Installer: `safe_mode` | — / all | — / INSTALLER | info / E20 |
| Time unknown | §2.9 | Last setpoint kept; no schedule | none | AUTO on sync | A31 (info) |

**Removed:**

- `F_C_LOST` (C loss is M3) and `F_ENERGY_STOP` (there is no energy store
  for calls).
- `F_OVERTEMP` (M9, retired with the MOSFETs; E18 is retired and reserved).
- With the adapter (v2): `F_ADAPTER_*`, `F_FB1_SELFTEST` and the YG-line
  kinds. M15 is now the generic plausibility row (A61), not the adapter's.

**Overlap** [pa §5.3, §5.9 M4, §5.10]:

- **W1+Y1 overlap is 0 by design** in every row of pa §5.10, for any
  single fault including a weld: K_S pole A is a changeover, K_S is
  force-guided (a welded contact holds the opposite pair open), and K_S
  never switches under load (K_C opens first, M4 enforces it) [pa v5.1].
- **K_S and GAP** (v6: `SEL_d` has no ¬GAP term). GAP drops COOL_FEED, so
  K_C releases, but K_S stays at Y1 while REQ_Y stays high. Firmware's
  protective stop of Y1 (§2.4) drops REQ_Y, and K_S then returns to W1 by a
  normal transfer (`TRANSFER_OK`). Nothing is a fault. The C_KS reservoir
  holds K_S ≥ 20 ms on a supply dip (pa §5.10 row 13). The v5.1 "K_S
  released at GAP" behaviour is withdrawn.
- **Fault model and bounds** [pa §5.11; requirements Safety, dae1fdc]. For
  any **one in-scope fault** (an internal contact weld, a coil open or
  short, a driver short or open, a short between two adjacent board nets,
  a sense, supply or logic fault):

  | Quantity | Bound | Firmware's part |
  |---|---|---|
  | W1 + Y1 overlap at the terminals | **0** | none (hardware) |
  | Unrequested terminal energised | **≤ 60 ms, once**, then latched off (`TRIP_M6` or BLOCK) | ACK; a 2nd in 24 h → INSTALLER (§5.3) |
  | W1 pulse from a K_S-supply fault during cooling | **≤ 10 ms, once**, latched `BLOCK_Y1` | M7 on K_S (`steering`), ACK + dynamic PCT |
  | Requested terminal de-energised late | **≤ 80 ms, once** (calculated 79 ms; pa v6.1), latched (`LATCH_M5`) | E12–E14 `welded`, ACK; a 2nd → INSTALLER |

  **Out of model** (detected where possible, not bounded): an external
  bridge (E27, `F_EXT_ENERGISED`, ARM refused); a broken force guide (M6
  ≤ 60 ms, E12–E14 `short`); two independent faults at once;
  contamination bridging non-adjacent nets; surges beyond the TVS rating.
  This replaces v10's "≤ 30 ms at any terminal until T-F3" text.
- One sequencing value: **t_bbm = 60 ms ± 15 %, ≥ 50 ms** (M10 self-test).
- Firmware takes no credit for containing overlap.

### 5.3 Latch, re-arm authority and blocking scope

| Class | Who | Conditions |
|---|---|---|
| **AUTO** | Firmware | The condition has cleared and a PCT passes |
| **ACK** | User, admin or installer on the device. HA only through an acknowledge button that an **admin or the installer enabled** (default: disabled) | The condition has cleared and a PCT passes (a **dynamic** PCT for M5 and M7). The acknowledgement is logged with its role and origin. |
| **INSTALLER** | Service menu on the device (installer PIN). Never HA, never admin. | Condition gone, and the boot-style self-test passes (§5.5). The fault log is shown on screen. The menu clears **one latch per item** (its own address, below); there is no "clear all". For M21/M22 the service action writes address 13 for `BS_FAULT`, refused while the cause is present. |

- Every re-arm applies the boot lockout timers (§3.8).
- Escalations use 24 h windows in op_time (§2.9):
  - M5 a second time → INSTALLER.
  - `F_STUCK_ON_x` (M6) a second time → INSTALLER.
  - `F_AC_INTERRUPT` more than 3 times → ACK.
  - `F_G_OPEN` more than 2 times → ACK.
  - **`F_PF_HW` (E25):** ACK; the 3rd occurrence within a 7-day op_time
    window → INSTALLER (R3). "Condition cleared" means that the P7 proof
    test, re-run at the acknowledgement, passes.

**Blocking scope: the one permission table** (§2.11) [pa §5.9 scope table
and "Blocks BS?" column; pa §5.10 "Allowed after"]. A hardware trip that
clears ARM is global for an instant. Firmware then runs the post-trip
dynamic PCT, keeps only the block below, and re-arms the unblocked channels
AUTO.

| Rows | Firmware calls blocked | Firmware frost heat (W1) | Hardware backstop | `call` states |
|---|---|---|---|---|
| M1, M10, M11, M12, `F_READBACK_HW`, commissioning failure, safe mode | all channels | blocked | **continues** | all `FAULTED` (or `R_NOT_READY` in commissioning) |
| M2, M3 (24 VAC lost) | all channels | blocked | no power / **blocked after `TRIP_PFHOLD`** | dark, or all off |
| M3 `F_PF_HW` | all channels | blocked | continues (except ACS stuck "absent": blocked, alarm) | all `FAULTED` |
| **M4, M5, M5b, M6 on W1 or Y1, M8** | all channels | blocked | **blocked** (a closed or uncontrolled contact in the shared path; the backstop must not close K_M onto it) | all `FAULTED` |
| M5 at idle includes a **welded G contact** (K_C and K_G cannot be told apart at idle; pa row 1) | all channels | blocked | **blocked** (pa §5.9 row 1 is explicit: nothing allowed, backstop included; UX v8 §8.9 item 3) | all `FAULTED` |
| M6 on G (pa row 5) | **after a healthy post-trip PCT: G only is blocked; W1 and Y1 are allowed.** If the PCT is not healthy: all channels | available after a healthy PCT | continues once the post-trip clear (address 7) has run; blocked while `TRIP_M6` is latched or if the PCT is not healthy | G `FAULTED`. A **persistent** fault shows the M5 signature at the PCT and blocks all. pa row 5's "Allowed after: G-only" means "the block is G only" (review #3 F8) |
| M7 on K_C | W1 and Y1 | blocked | **blocked** (`BLOCK_W1`) | W1, Y1 `FAULTED` |
| M7 on K_S stuck at the W1 side, or V_KS failed (row 18) | Y1 (`BLOCK_Y1`) | available | continues | Y1 `FAULTED` |
| M7 on K_S stuck at the Y1 side | W1 | blocked | **blocked** (`BLOCK_W1`; also starved by pole B) | W1 `FAULTED` |
| M7 on K_G | G (and Y1 is `HELD (R_FAN_FAULT)`, §3.5) | available | continues | G `FAULTED` |
| M7 on K_M | all channels | blocked | **cannot heat** (K_M is in its path; `blocked{other}`) | all `FAULTED` |
| M16 (W1 or G; v6.1) | that terminal only | available unless it is W1 | **blocked if it is W1** (`blocked{w1_open}`) | that channel `FAULTED` |
| M21, M22 | none | available | **blocked** (its own fault) | unchanged |
| M15, M17, M18, A62, A64 | none | available | — | unchanged |
| `F_EXT_ENERGISED` (E27, out of model) | all (ARM refused) | blocked | **continues** for W1 or G [derived]; **blocked for Y1** (`blocked{ext_y1}`, v6.1) | all `FAULTED`; the bridged terminal `external` |
| `F_KICK_ARB` (E28, v6.1) | all (no relay can operate) | blocked | **cannot heat** (`blocked{kick_arb}`) | all `FAULTED` |
| **Transient conditions** (not faults): | | | | |
| `pf_hold` (`TRIP_PFHOLD` after a brown-out) | all (ARM cleared) | blocked | **blocked** until address 10 | all off, `R_LOW_AC` |
| `RAIL_DROP` (coil rail dipped) | none: relays dropped and re-sequenced by hardware; Y after GAP and min-off | available | dropped, then re-sequenced | unchanged; `settling` during the re-sequence |
| Heat ↔ cool transfer (`TRANSFER_PENDING`) | the new channel waits for `TRANSFER_OK`; G read-back ignored (≤ 0.30 s) | available | not affected (a backstop request itself forces the transfer to W1) | unchanged |
| `BS_TEST` window (≤ 200 ms) | none | available | a cold arrival is delayed ≤ 0.25 s, never cancelled | unchanged |
| Read-back `unknown` (`F_READBACK_HW`) | all | blocked | continues, **shown `unknown`** | all `FAULTED`, `out` = `unknown` |
| HA `offline` (integration side) | none (the device runs on) | available | as the device last knew; **HA shows unavailable, never armed** | unavailable in HA |

- **Changed from v8:** M6 on **Y1** now blocks the backstop too (pa §5.9:
  a closed or uncontrolled contact in the shared path). M4 now blocks it.
  M10, M11 and M12 leave it running.

**Latch access and clearing: addressed clears** (v6) [pa §5.8]:

- Every latch is hardware, set-dominant and read through the status chain
  (§1.2). Firmware never writes a latch directly. It writes a 4-bit **clear
  address** and then one **clear strobe** into a 1-of-16 decoder; each
  address reaches **one** latch (or one fixed pair), and each has its own
  hardware gate. **There is no "clear all".**

  | Address | Clears | Hardware gate | Who / when (firmware) |
  |---|---|---|---|
  | 1 | `BLOCK_W1` | ARM = 0 | its re-arm class (§5.2) |
  | 2 | `BLOCK_Y1` | ARM = 0 | its re-arm class |
  | 3 | `BLOCK_G` | ARM = 0 | its re-arm class |
  | 4 | `LATCH_M5` | ARM = 0 | ACK + dynamic PCT; 2nd → INSTALLER |
  | 5 | `LATCH_M5b` | ARM = 0 | INSTALLER |
  | 6 | `TRIP_M4` | ARM = 0 | INSTALLER |
  | 7 | `TRIP_M6` and its attribution bits | ARM = 0 | post-trip PCT rule (§5.2 M6) |
  | 8 | `TRIP_M8` | ARM = 0 | INSTALLER |
  | 9 | `LATCH_M18` | none | INSTALLER (service) |
  | 10 | `TRIP_PFHOLD` | AC_FAIL = 0 ∧ PF = 0 | M3 AUTO rule, whatever else is set (§2.4) |
  | 11 | GAP and `Y_PF` | AC_FAIL = 0 ∧ PF = 0 | after the Y min-off (§2.4) |
  | 12 | `BACKSTOP_TRIPPED` | BS_EN = 0 | after the trip record is persisted (§2.10) |
  | 13 | `BS_FAULT` | its cause absent | INSTALLER service only |
  | 14 | `RAIL_DROP` | `RAIL_OK` | after it is logged (§2.4) |
  | 15 | `V_KS_FAULT` (v6.1) | ARM = 0 | M7 V_KS ACK: 15, then 2 (`BLOCK_Y1`), then the dynamic PCT (§5.2) |
  | 0 | unused | — | never written as a clear; the idle address |

- Firmware sets the address, waits for it to be stable (one 595 shift),
  raises the strobe, drops it, returns the address to 0, then re-reads the
  chain. Exactly that latch must have cleared; a latch still set means no
  re-arm (and after one retry, `F_READBACK_HW`), and **any other latch
  changing** is `F_READBACK_HW` (a stuck or mis-decoded address bit).
- A stuck address bit can redirect a clear to one other latch; that latch's
  own gate still applies, and the boot selectivity test (§5.5) finds it.
- A re-arm that involves several latches clears them one address at a time,
  each only if its own class allows it. A coincident INSTALLER latch is
  never cleared as a side effect of an AUTO or ACK re-arm (review #3 F4).
- `V_KS_FAULT` and `RAIL_DROP` are v6 latches: `RAIL_DROP` is address 14,
  `V_KS_FAULT` address 15 (pa §5.8, v6.1). The v11 POR-only proposal is
  withdrawn. `V_KS_FAULT` is also a COOL_FEED term, so it blocks Y1 by
  itself as well as through `BLOCK_Y1`; the order 15 → 2 → PCT therefore
  clears the cause before the block, and the PCT's K_S step re-sets it (and
  `BLOCK_Y1`) if V_KS is still failed.
- Attribution bits are copied into the fault log before any clear. They
  select the scope and never unblock anything by themselves.
- `BACKSTOP_TRIPPED` is persisted to NVS before address 12 (§2.10).

**Self-test re-arm** (Q-S2, accepted with conditions by lead ruling F18).
The daily tests are M10 (t_bbm), the dynamic PCT and `BS_TEST` (§5.5). None
of them clears ARM or sets a latch when it passes, so no re-arm path is
needed. If a future test does, firmware may re-arm without BOOT_HOLD only if
**all** of these hold:

1. **Idle only:** no channel calling, no demand pending (§2.5 definition), no
   commissioning step, and `BACKSTOP_CALL` = 0.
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
**Bold** marks codes that are new or changed in v11 (v10's bold is removed).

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
| **A60** | Room cold: the frost floor is active, or T_frost < **`A60_LIMIT`** (default **7 °C / 45 °F**, installer or admin; §3.6) for ≥ 5 min. Never suppressed by commissioning or a fault. | degraded |
| A61 | Heat demand not effective (§5.7). **Kind `cool`** (v11.1, both profiles; UX v9 §8.9 item 6, lead ruling): **"Cooling call not cooling the room"**; the only detection of an open Y1 after commissioning (M15), and on the demand profile the only one. | degraded |
| A62 | Frost backstop called for heat (§2.10): its sensor fell below the backstop threshold. **Kind `after_the_fact`**: it called while the thermostat was not running; time unknown; **carries `window`, `window_max_s` and `outage_ref`** (§2.10). ACK. | degraded |
| A63 | Frost backstop disabled by jumper (`BS_DISABLE` fitted). Persistent while fitted; cannot be acknowledged away. | warning |
| **A64** | **Frost backstop problem**, kind ∈ {`implausible` (calling while T_ctrl > 7 °C for ≥ 2 min), `blocked` (blocked ≥ 60 s outside a test, K_C coil open, or **`pct_invalid`**; not raised when E27 or E28 already says the backstop is blocked), `sensor` / `disagree` (M21), `selftest` (M21: daily `BS_TEST` failed, **or `INJ_ON` outside a test**), `failon` (M22, never for a test window), `drift` (info: a measured trip point outside its stated band, §2.10)}. `implausible` and `blocked` are alarms; the M21/M22 kinds need the installer (service). | alarm / service |
| A65 | Frost setpoint raised to the minimum (§2.6). | info |
| A66 | Equipment check not done (observation check skipped or voided, §2.7). Ack hides it from the main screen for 30 days. | info |
| A67 | PINs reset with the reset button (§2.7). ACK. | warning |
| **A68** | Repeated wrong PIN entries (10 consecutive, §2.7). **Warning** (lead ruling on UX v8 §8.9 item 2); ntfy per the `level` setting like any alert. | **warning** |
| A69 | Push notifications failing (ntfy, §7.6). One alert, not one per failed push. | info |
| A70 / A71 | Can't confirm calls / no 24 V detected: both bench only (`dc_injected`) | degraded |
| A72 | 24 V interrupted: during a call (`F_AC_INTERRUPT`), or more than 3 short 24 V dips in 24 h of op_time (Q-C2) | degraded |
| A73 | 24 V low, kind `low` (new calls refused; the backstop can still call) or `brownout` (every call stopped until 24 V is back; the backstop is blocked by the hold timer until 24 V has been back ≥ 1 s at ≥ 19.2 VAC, when firmware releases it with clear address 10, §2.4) | degraded |
| A74–A76 | (reserved for the v2 adapter) | — |
| E10 | Master relay fault (M5b). **All outputs off; the frost backstop is also blocked.** | untrustworthy |
| E11 | Relay sequencing fault (M4, redefined: K_S moved with K_C driven). **The frost backstop is also blocked.** | untrustworthy |
| **E12 / E13 / E14** | W1 / Y1 / G output fault, kind ∈ {`short` (M6), `welded` (M5 at the release check), `no_response` (M7, with the relay named: `relay_coil` from COIL_OK, `steering` for K_S or its V_KS supply, v10), `open` (M16; **E12 and E14 only**, v11.1: E13 has no `open` kind)}; E14 also `F_G_OPEN`. A W1 or Y1 `short`/`welded` blocks the backstop; a W1 `open` or `no_response` means "Frost backstop cannot heat". | channel (`short`/`welded` on W1/Y1: untrustworthy scope) |
| E15 | Watchdog self-test failed (M11) | untrustworthy |
| E16 | Read-back hardware fault (`F_READBACK_HW`) | untrustworthy |
| E17 / E19 | Overcurrent (M8; **the backstop is blocked**) / dead-time fault (M10; the backstop continues) | untrustworthy |
| E18 | (retired with M9; reserved) | — |
| E20 | Installer configuration invalid | untrustworthy |
| E21 | Safe mode (frost backstop still armed) | untrustworthy |
| E22 | Commissioning failure (no load seen, R/C swapped, observation check failed). The v7 kinds `recheck` / `recheck_all` are retired with the adapter. | untrustworthy |
| E23 | Output configuration mismatch (PRESENT readback, M12) | untrustworthy |
| E24 | (reserved for the v2 adapter) | — |
| E25 | Power-fail detector fault (`F_PF_HW`); ACK, INSTALLER after 3 in 7 days | untrustworthy |
| E26 | Relay contact closed while idle, relay not identified (M5: K_C or K_G): all outputs off; **the backstop is blocked too** | untrustworthy |
| **E27** | **A terminal is powered from outside the thermostat** (`F_EXT_ENERGISED`, pa §5.10 row 21; out of model): the named terminal reads energised at idle with the thermostat's master relay open. Thermostat calls refused; the thermostat **cannot switch that terminal off**; check the wiring. **On W1 or G the backstop line follows the live state (not stopped by the bridge itself); on Y1 the backstop is blocked** ("Frost backstop blocked", v6.1). INSTALLER. | untrustworthy |
| **E28** | **Relay driver fault** (`F_KICK_ARB`, v6.1): the relay kick arbiter is stuck, so **nothing can switch, the frost backstop included**. All calls off; INSTALLER. | untrustworthy |

Every E-code screen and HA alert also shows `frost_backstop` (§2.10), so "all
off" is never shown without saying whether the backstop is still armed. The
wording follows §2.11: "all outputs off" only when every terminal is
`off_confirmed`; "still armed" only when the backstop is `armed`.

### 5.5 Persistence, OTA self-test

- NVS records carry a schema version, a sequence number and CRC32. The
  records are: installer A/B, admin/user A/B, alerts, counters (including the
  relay operation counters), power history, op_time, the backstop trip log
  and its "latch seen clear" stamp, the PIN hashes and lockout state, the
  ntfy secrets (encrypted, §7.6) and the calibration record.
  - Both user copies bad → defaults plus an info alert; control continues.
  - Both installer copies bad → E20, `safe_mode`.
  - Frost settings live in the admin record. If both copies are bad, frost
    goes back to its default (enabled, the default of §2.6, never below the
    floor).
- Writes are debounced (30 s) and go through flash slots (§1.2). The shutdown
  sequence (§2.4) writes immediately.
- **Boot self-test**, in order, with no call [pa §5.8, §5.6, §3.5, §8.2]:
  1. set `RUN_HOLD` (§2.4); keep the 74HC595 OE off;
  2. **read `BACKSTOP_CALL` and `BACKSTOP_TRIPPED` and persist a trip record
     to NVS** (§2.10). This is first because every later step that touches
     latches could clear it;
  3. settings valid; calibration record read;
  4. status-chain integrity bits correct, else `F_READBACK_HW`;
  5. PRESENT readback against the configuration (M12);
  6. enable the 595 OE (clear address 0, strobe low);
  7. **latch selectivity test** (only if ARM = 0 and `BACKSTOP_CALL` = 0; if
     the backstop is calling, the test is deferred until it releases and ARM
     stays refused for firmware calls meanwhile) [pa §5.8, v6]:
     a. pulse `BLK_TEST`; read every latch it sets (every BLOCK and TRIP,
        `TRIP_PFHOLD`, the attribution bits and `BACKSTOP_TRIPPED`) set;
     b. **clear one address at a time** (1–15, in order, each under its own
        gate; addresses 10 and 11 need AC_FAIL = 0 ∧ PF = 0 and 14 needs
        `RAIL_OK`, which hold at an idle boot) and after each read that
        **exactly that latch** cleared and no other latch changed. An
        address whose latch `BLK_TEST` does not set (for example `LATCH_M5`,
        `LATCH_M5b`, `BS_FAULT` or `RAIL_DROP` if they were not set) is
        checked as "no other latch changed";
     c. finally read every latch clear.
     Any mismatch → `F_READBACK_HW` (E16): a dead address shows as its latch
     still set; a stuck or mis-decoded address bit as the wrong latch
     clearing; a stuck strobe as latches clearing before their address
     (bench I9, BS16). Address 10 clearing `TRIP_PFHOLD` with every other
     latch still set is the v10 `CLR_PFH` check, now one case of (b);
  8. watchdog late-kick test (M11);
  9. t_bbm test with TEST (M10);
  10. AC-loss detector and hold-timer proof test **P7** (v6 redesign; only
      with `BACKSTOP_CALL` = 0, `BS_REQ` = 0 and **no channel request**;
      deferred like step 7) [pa §3.5]: firmware sets **ARM = 1 with no
      REQ**, then injects at the **ACS input** (the test switch clamps the
      ACS sense node; DEAD and LOWPK in separate runs) and checks: COOL_FEED
      low, GAP set, the IRQ, **ARM actually drops at 1.30–1.60 s** (the hold
      timer's real output), `BS_BLOCKED` set while `TRIP_PFHOLD` is latched,
      and **PF and `CR_EN` unaffected** (paths a and b independent). Then
      addresses 10 and 11 (and 14 if `RAIL_DROP` set). Any miss →
      `F_PF_HW` (E25, ARM refused);
  11. read-back clamp test;
  12. **dynamic PCT** (each relay operated in turn with K_M open, its sense
      checked; `KS_POS` through a `TRANSFER_OK` cycle; `COIL_OK_x`), only if
      `BACKSTOP_CALL` = 0;
  13. idle signature (M5, M5b, M16, `F_EXT_ENERGISED`) and **`PCT_VALID`
      set** (the hardware signature latch, §2.3); not set within 2 s with
      no latch → E22 (§2.3);
  14. first ARM (boot lockout timers apply, §3.8);
  15. one built-in sensor read.

  Steps 7, 10 and 12 are the only boot steps that can delay a backstop call
  (by ≤ 1.6 s for P7, and only if the room crosses the threshold during the
  test). Each is gated in hardware to `BACKSTOP_CALL` = 0, so none can
  interrupt one. No other step depends on the backstop's state. There is
  no boot test of the hardware charge inhibit's "inhibit" half (lead
  ruling; bench P1(c) and P13, §1.4).
- **Daily tests** (each in an idle window: no channel calling or pending, K_M
  open, `BACKSTOP_CALL` = 0; spread so that no two run in the same minute):
  M10 (t_bbm), the dynamic PCT (§2.3) and `BS_TEST` (§2.10). P7 and the latch
  test run at boot only. Re-arm per §5.3.
- **Calibration record** (NVS, A/B with CRC, written at bench P8(a), P11 and
  TH2/TH3, never by the control loop): `I_CHG_cal`, two-point V_SUP,
  one-point V_AC, the self-heating coefficients, board revision (which sets
  `BACKSTOP_ON_MAX`, §2.6), board serial and date. Missing or corrupt →
  `uncalibrated` (§2.4). The backstop trip-point readings (§2.10) are a
  separate log, not part of the calibration record; the bench P11(e) values
  for the board, if recorded, are stored alongside for comparison.
- An OTA image is marked valid only after the self-test passes **and** the
  control loop has then run 10 min with no untrustworthy-class fault.
  Otherwise it is rolled back and A30 is raised.

### 5.6 power5 items: closed

All P5 items of v8 are closed against power-architecture v5 (a2ecadd);
v10 updated them to v5.2 (4c72ba6) and **v11 to v6 (dae1fdc)**.

| Item | Closed by | Used in |
|---|---|---|
| P5-1 Relay read-back | pa §5.6: senses MS/CC/CG/TS_x, idle detectors, release check, dynamic PCT, COIL_OK_x; `T_SETTLE_MAX` 2 fast ticks | §2.3, §5.2 |
| P5-2 Fault matrix | pa §5.9 rows and scope table, §5.10 timing and permission table | §5.2, §5.3 |
| P5-3 Interlock | pa §5.3: K_S changeover (overlap 0), sequencer, M4; t_bbm 60 ms ± 15 %; the backstop calls through the same path. **v6:** `TRANSFER_OK` (RH/HC dead), G drop ≤ 0.30 s on transfer, the §5.11 fault model and bounds | §2.3, §3.4, §5.2, §2.10 |
| P5-4 Watchdog | pa §5.4: unchanged contract | §1.2 |
| P5-5 AC loss | pa §3.5: AC_FAIL, GAP, `NEWCLOSE_OK`, T_HOLD_HW (blocks the backstop), deadlines with relay release; P7 gated. **v6:** path (b) coil rail ≤ 1.40 s, `RAIL_DROP`, P7 redesigned (ARM = 1, ACS injection) | §2.4, §5.5 |
| P5-6 Hold-up | pa §3: 18 F (lead ruling), thresholds unchanged, 30 min M17 limit (lead ruling), C_est 9.2 F | §2.4 |
| P5-7 Status chain | pa §5.8 (v6.1): **77 bits** in ten stages (incl. `KICK_BUSY`, `KICK_WAIT`, `TS_HI_x`); **addressed clears 1–15** (15 = `V_KS_FAULT`) (the v5.2 strobes `CLR_BLK`/`CLR_PFH`/`CLR_YPF`/`CLR_BS` are gone); boot selectivity test | §1.2, §5.3, §5.5 |
| P5-8 Frost backstop | pa §6 (v6): signals incl. `BS_PERMIT2`, `BS_PWR`, `INJ_ON`; BS_EN and the independent second switch; `BS_CALL` and M22 exclude the test window; `BS_TEST` refused while `BS_REQ`; `BS_DISABLE`; on 3.0 / off 5.0 °C ± 0.7 K at the NTC, confirm 7.0 °C; NTC ADC read (§6.7); address 10 (§6.8) | §2.6, §2.10 |
| v5.1/v5.2/v6: input VA | pa §2.2, §2.2.1, §2.2.2: governor backlight-only; hardware charge inhibit `CHG_INH_HW`; v6 transient envelope (kick slots, `KICK_BUSY`), figures provisional until P1 | §1.4 |
| v5.1/v6: K_S / V_KS | pa §5.3, §5.10 rows 13 and 18: force-guided K_S; `V_KS_PG` gates COOL_FEED; `V_KS_FAULT` → `BLOCK_Y1`; v6 removes "release at GAP" | §5.2, §5.3 |
| P5-9 Relay life | requirements F10 (target 1 M, minimum 300 k); counters per relay, logged, no limit (lead ruling) | §3.2 |

Still firmware's, unaffected by power5:

- **R10:** the calibration record and its bench tool (Gate 4).

No longer applicable (adapter, v2): G8–G13, R2, R8, R9, and the F20 G-out
proof (AD15–AD17).

### 5.7 Per-site response and limits

| Event | Mercer Island (direct, `c_direct`; occupied, mild) | Sun Peaks (demand, `c_direct`, may be unoccupied, freeze risk; 5 zones, 5 thermostats) |
|---|---|---|
| Short dip (24 VAC loss < 1.0 s) | Y1 stops in hardware; Y1 min-off restarts from GAP. W1 and G continue while V_bus ≥ 15 V (≈ 76 ms at full load); a longer dip drops them and they re-sequence on AC return with no reset (`RAIL_DROP`). A72 after > 3 dips in 24 h | Y1 demand stops for `D_MIN_OFF`; W1 continues, or drops and re-sequences as at Mercer Island |
| Brown-out (≥ 1.0 s, device still powered) | All off (Y → W1 → G); A73 `brownout`; boot rules when 24 V returns, without a reboot | Same. The backstop is blocked by the hold timer (`TRIP_PFHOLD`) until firmware releases it with clear address 10 once 24 V has been back ≥ 1 s at ≥ 19.2 VAC (§2.4), even if an installer latch holds normal calls. **Freeze risk** while 24 V is missing; HA offline/cold alerts (§7.5) and the device ntfy push (§7.6) are the cover |
| External bridge to a terminal (E27, out of model) | Thermostat calls refused; the bridged terminal cannot be switched off by the thermostat; INSTALLER | Same; the backstop is not stopped by it |
| Thermostat power loss | All off; A21 sent if an HA session is open, else at the next boot | Same. **The integration's offline alert (§7.5) is the only notice while it lasts.** |
| Power returns | Boot hold, full lockout, persisted mode resumes; schedule waits for time sync | Same; frost armed after the boot hold; backstop armed at once (hardware) |
| Firmware hang, repeated reboot, safe mode, bad installer settings | All firmware calls off | Same. **Backstop keeps the zone above about 3 °C at its sensor** (room-air offset unknown until bench TH3); integration offline/cold alerts |
| Bad user or admin settings | Defaults, frost armed (default of §2.6, never below the floor), info alert | Same |
| Backstop jumper `BS_DISABLE` fitted | A63 warning, persistent; firmware frost unaffected | Same. **Not acceptable for an unoccupied winter install** (installation hold below) |
| Selected sensor stale | Fallback (§6.4) | Same |
| No valid temperature | A10: heat and cool calls off, fan-only continues | A10. Backstop continues on its own sensor |
| Open or non-responding output (M7, M16) | That channel only; heat continues if W1 is healthy. An open Y1 is not seen at idle; A61 `cool` reports it | An open Y1 is not seen at idle (v6.1); A61 `cool` reports it after 6 h of an ineffective cool call. Frost heat and the backstop on W1 continue |
| Short or weld on W1 or Y1, unattributed weld, sequencer, overcurrent or master fault (M4, M5, M5b, M6 on W1/Y1, M8) | All off, backstop included | All off, **backstop included. Freeze risk**; integration and ntfy cold alerts; field recovery: the zone controller's manual R–W switch [req] |
| K_C coil open or K_S stuck at Y1 (M7) | Heat and cool unavailable (K_C) / heat unavailable (K_S) | Heat and backstop cannot reach the zone (`blocked{kc_coil}` / `blocked{w1_no_response}`). **Freeze risk**; cold alert; manual R–W switch |
| W1 path open (M16 on W1) | Heat unavailable | Heat and backstop cannot reach the zone. **Freeze risk**; cold alert; manual R–W switch |
| Furnace / plant lockout | Not detectable; A61 after 45 min | Not detectable; A61 after 6 h, A60, backstop call (A62) if it gets that cold |
| Wi-Fi / HA lost | Control unaffected; no remote alerts from the thermostat | Same; the integration's offline alert fires (if HA and its uplink are up) |
| NTP unreachable | Last setpoint kept; no schedule; A31 | Same |

A61 (heat not effective): heat `CALLING` for 45 min (forced air) or 6 h
(radiant) [proposal] with a T_ctrl rise < 0.2 °C → alert only. The call
continues.

**A61 kind `cool`** (v11.1, both profiles; lead ruling on UX v9 §8.9 item 6):
"Cooling call not cooling the room". Cool `CALLING` for **45 min** (direct:
heat pump) or **6 h** (demand: radiant cooling) [proposal, same rationale and
values as heat] with a T_ctrl fall < 0.2 °C → alert only; the call
continues. The limits are firmware constants, installer-adjustable within
30 min–12 h [proposal]. This is the M15 path that finds an open Y1 after
commissioning (an open Y1 is not visible at idle, §2.3); the A61 text adds
"check the Y1 wire and the equipment" (installer detail).

**What the thermostat cannot guarantee:**

1. **Heating** while:
   - 24 VAC is lost;
   - the W1 path is open or shorted;
   - a master fault is latched;
   - the furnace or plant is locked out.

   In safe mode, during a firmware hang, and under the other all-off faults,
   heating rests on the hardware backstop alone, at about 3 °C at its
   sensor, not at the frost setpoint. **The backstop never runs from the
   hold-up cell**: without 24 VAC it cannot heat.
2. **Alerting** while it has no power, Wi-Fi or HA. On C loss the alert goes
   out within the shutdown only if an HA session was already open. Otherwise
   it goes out only after power returns. The integration's offline alert
   (§7.5) is the cover, and it depends on HA, the site uplink and a
   notification path.
3. That any equipment runs. Read-back shows the thermostat's own relay
   contact.
4. That the backstop works at the room. The daily `BS_TEST` (§2.10) proves
   its comparator, logic and drive path, and the NTC readings are
   cross-checked (M21). Neither proves that its sensor is where the cold is,
   or that the zone heats when W1 closes.
5. Detection of equipment lockouts, or of pipes freezing where it has no
   sensor.
6. That a person was told. `ha_acknowledged` means that HA processed the
   alert.
7. That all outputs off is thermally safe at an unoccupied cold site.
8. Wall time after an outage until SNTP succeeds. A schedule does not run
   until then.

**Sun Peaks installation hold** [req]: installation waits until the backstop
passes its bench tests (BS1–BS16, TH3), `BS_DISABLE` is not fitted, and the
monitoring alerts (§7.5, and optionally §7.6) are in place, with a named
responder and a notification path. The installation documents describe the zone controller's labelled manual R–W switch, and
recommend one spare thermostat.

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
  [proposal]. `capabilities` lists what this device has, so the integration
  creates entities from it (§7.4), not from assumptions. v2 may add
  `adapter` (§2.8). In v11 it carries:
  - G present, dew-point backstop enabled, BLE sensors;
  - the frost limits `frost_sp_min_c` (**5.0**, the floor, §2.6),
    `frost_sp_max_c` (12.0), and the °F steps `frost_sp_min_f` /
    `frost_sp_max_f` (**41 / 53**). The integration builds its frost number
    entity from these, so HA and the screen offer the same range; the device
    still validates every write (`rejected_below_floor` below 5.0 °C,
    `rejected_out_of_range` above 12.0 °C);
  - `frost_backstop {present, on_c: 3.0, off_c: 5.0, tol_k: 0.7,
    confirm_c: 7.0, at: "ntc", room_air_known, on_c_room, off_c_room}`.
    `room_air_known` is false and `on_c_room` / `off_c_room` are `null`
    until bench TH3 has trimmed that board revision (§2.10), so HA never
    presents the thresholds as room temperatures before then (lead ruling
    on UX v8 §8.9 item 4);
  - `a60_limit_c` (the A60 cold-room limit, default 7.0 °C, §3.6), so the
    integration's own cold-room default (§7.5) can be shown next to it;
  - `ntfy` (supported; its configuration is never readable, §7.6).

**Device → client messages.** Every message carries `seq`, which increases
by one per message within a session.

| Message | When | Content |
|---|---|---|
| `snapshot` | After `welcome`, and on `resync` | The full §2.1 state map: mode, setpoints, `call[ch]` with `hold`/`remaining_s`, `out[ch]`, `power`, `ac`, `time`, `ota`, `control`, `frost` (`enabled`, `setpoint`, `active`), `frost_backstop`, `commissioning_check_due`, `ntfy` status, `pin_lockout` (active, no counts), relay operation counters (diagnostic), sensors and ages, dew-point block, configuration visible to HA, `last_change`, and **every open or unacknowledged alert** with its `report` level and `push` status |
| `state` | On change | Only the changed fields of the state map. Coalesced to ≥ 1 s per field; sensor values ≥ 10 s apart (§1.2) |
| `alert` | Raised, updated (e.g. A21 bound, `combined_into`), cleared or acknowledged | `{alert_id, rev, code, kind?, class, raised_at, cleared_at?, ack, report, push, pushed_at?, fields…}`. `push` ∈ {`off`, `not_sent`, `failed`, `accepted`} is the ntfy status of that alert (§7.6). `rev` increases on every change of that alert |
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
| `set_frost` | `{enabled?, setpoint?, actor: {ha_user_id, admin}}` | **HA admin users only** (§7.3 rule 6); setpoint in °C only, `frost_sp_min_c` ≤ value ≤ `frost_sp_max_c`. 54 °F converted by HA (12.2 °C) → `rejected_out_of_range` |
| `set_ntfy` | `{enabled?, server?, topic?, token?, level?, actor}` | **HA admin users only**; write-only: the reply and later snapshots show only `server`, the masked topic (last 2 characters) and whether a token is set (§7.6) |
| `test_ntfy` | Send a test push | HA admin users only; result in `command_result` (`accepted` or a failure reason, §7.6); rate-limited to 1 per 30 s |
| `set_primary` | Make this client the primary client | Admin only (§7.3 availability) |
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
- **`offline` is never `armed`.** While `ha_link` is `lost` the integration
  shows every device entity, the backstop included, as unavailable; it never
  keeps the last value as if it were current (§2.11 `offline`, rule 3).

**Delivery is best effort; the record is durable** (review #3 F8).

- The WebSocket is a best-effort transport. No control, protection or
  persistence step waits on a send or on a receipt.
- What must survive lives in NVS and is written **before** any
  transmission is attempted, independent of whether a session exists:
  - alerts with their `report` level (§5.4);
  - the A62 trip record: persisted at boot step 2 or on the `BS_CALL` edge,
    **before** clear address 12 (§2.10);
  - counters (relay operations, dips, `RAIL_DROP`), the power history and
    `last_change`.
- A failed send, a dropped socket or no session at all changes nothing
  in that record except that `report` stays `not_sent` (or `sent`).
- On every new session the `snapshot` is **rebuilt from NVS and live
  state**, not from a log of what was sent, so a session can drop at any
  point and the next snapshot is still complete. An alert reaches
  `ha_acknowledged` only from a receipt that names its current `rev`.
- HA's own availability says nothing about the room or the equipment. A
  heartbeat watcher in the same HA is **not independent** of HA or the
  uplink (§5.7).

**Primary client and the on-device HA icon** (UX v7 §8.9 item 3, accepted).
With two paired clients (production and test, Q-HA5), the device's HA-link
icon follows **one primary client** only:

- The first client paired is primary. An admin or the installer can make
  the other one primary (on the device, or `set_primary` from that client).
  Unpairing the primary makes the remaining client primary.
- The icon shows "Home Assistant offline" when the primary client's
  session has been `lost` for more than **90 s** (the same bound as HA's
  side). The secondary client's state never changes the icon; it is shown
  in the HA settings screen only.
- Alert receipts (`ha_acknowledged`) from **either** client count, and the
  alert records which one.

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
     `rejected_below_floor`, never clamped; above 12.0 °C (for example 54 °F
     = 12.2 °C) → `rejected_out_of_range`. The API is °C only.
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
| `sensor` **frost backstop state** (enum: armed / calling / testing / blocked / disabled_jumper / no_power / fault / unknown; attributes `reason` for blocked, `kind` for fault) and last backstop call (timestamp, or `after_the_fact` with its window); **diagnostic** sensors (v10): backstop NTC1 / NTC2 temperature and the measured trip points `trip_on_c_measured` / `trip_off_c_measured` (§2.10) | ✓ | ✓ | ✓ |
| `binary_sensor` equipment check due (`commissioning_check_due`, §2.7); `sensor` push status (`ntfy`: off / ok / failing; diagnostic) | ✓ | ✓ | ✓ |
| Frost enabled switch and frost setpoint `number` (min = the device's floor from `capabilities`, 5.0 °C / 41 °F; max 12 °C / 53 °F; stored in °C; writable only by HA admin users) | ✓ | ✓ | ✓ |
| Control T, humidity, source id, source age/state | ✓ | ✓ | ✓ |
| Built-in T/RH, each BLE sensor T/RH/battery/age (diagnostic) | ✓ | ✓ | ✓ |
| Dew point, margin, input ages, backstop state | — | — | ✓ if enabled |
| Per-channel `call` state + `hold` reason + `remaining_s` | W1, Y1, G | W1, Y1 | W1, Y1 |
| Per-channel `out` confidence (diagnostic) | W1, Y1, G | W1, Y1 | W1, Y1 |
| Problem binary sensor per alert class; alert list with `report` level | ✓ | ✓ | ✓ |
| `power`, `power_source`, `holdup` (diagnostic), `ac`, `time`, `ota`, `control`; API version, paired-client count and which client is primary; relay operation counters (diagnostic) | ✓ | ✓ | ✓ |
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
| `T_OFFLINE` | **15 min** of continuous unavailability (default accepted, Q-HA7; configurable per thermostat, 5–120 min). Short Wi-Fi or HA-restart blips below it do not alert. |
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
- `T_COLD`: default **7 °C** (accepted, Q-HA7: above the frost setpoint and
  the backstop's ~3 °C, so the alert comes before the backstop needs to
  act), configurable per zone. Release at `T_COLD` + 1 °C. If a zone's
  frost setpoint is raised to or above `T_COLD`, the integration warns in
  its options that the cold alert will fire before frost heat starts.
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
LAN or the uplink is down.

- **The device's own ntfy push (§7.6; Q-F1 closed)** keeps the device's
  alerts (cold room, backstop calling or tripped, E-codes) working when HA
  is down, as long as the device, the LAN and the uplink are up.
- **Offline detection stays with HA.** A device cannot report its own
  death, so an install that uses **ntfy only** (no HA) has **no offline
  alert** unless an external heartbeat check is used (for example a cloud
  heartbeat monitor that HA or another always-on host pings). That is a
  site option, and for Sun Peaks part of the installation hold (§5.7).

### 7.6 Direct ntfy push (optional; Q-F1 closed)

Requirements (alerts delivered through HA notifications and/or ntfy) and
the lead's ruling: the device may push **its own alerts** straight to an
ntfy server, so cold-room, backstop and E-code alerts still reach phones
when HA is down. It is optional, off by default, and **best effort**: it
needs the device powered, on Wi-Fi with internet, and the server up. UX
§4.8.1 owns the screens and wording.

**Settings** (admin record, §5.5; admin or installer on the device, or an
HA admin user through `set_ntfy`, §7.2):

| Field | Rule |
|---|---|
| `enabled` | Default off |
| `server` | `https://` URL only; no default; the server's certificate is verified against the built-in CA bundle |
| `topic` | **Secret.** Required. Shown after saving only as `••••` plus its last 2 characters |
| `token` | **Secret,** optional (access token, sent as a bearer header). Shown only as `set` / `not set` |
| `level` | `warnings_and_faults` (default) / `faults_only` / `everything` (UX §4.8.1 table). A60 and A62 are always included |

**Secret storage.**

- The topic and token are stored in the encrypted NVS partition (flash
  encryption with the NVS key, Gate 2 detail), never in plain text, and
  never in a backup or settings export.
- They are never logged, never sent to HA (the snapshot carries only
  `server`, the masked topic and `token_set`), never in diagnostics or crash
  dumps, and never sent anywhere except to the configured server.
- Editing replaces the whole value; there is no read-back path. A PIN reset
  by the button (§2.7) keeps them; "Forget Home Assistant" does not touch
  them; a full factory reset erases them.

**Sending.**

- **One push per alert raise and one per clear** (`Resolved: <title>`), for
  alerts at or above `level`. An A21 group is one push. An update that only
  refines a field (e.g. the A21 outage bound) is not re-pushed.
- **Priority** (ntfy `Priority` header): A60 and A62 `urgent`; E-codes and
  A73 `brownout` `high`; other degraded, alarm and service alerts
  `default`; info `low`.
- **Text** is the on-screen title and code; the body is the card's line 2,
  the device name and the start time (UX rule 34). No secrets, no location
  beyond the device name.
- **Rate limit:** the same code at most once per 30 min (a raise inside
  that window after a clear is folded into one push when the window ends);
  at most 10 pushes per hour in total, after which one summary push
  ("N more alerts on <device>") is sent when the hour ends. `test_ntfy` is
  limited to 1 per 30 s and does not count.
- **Never in the control path.** Pushes run in the network task with a
  bounded queue (16 entries; on overflow the oldest non-frost entry is
  dropped and counted). A push never delays a control tick, a call, a
  protective stop or a fault response. No push is attempted during the
  shutdown sequence (§2.4) or a brown-out; an A21 raised at shutdown is
  pushed after the next boot.
- **Retries:** a failed push is retried with backoff (30 s doubling to
  30 min) until it succeeds or 24 h pass. Queued pushes survive a restart
  (persisted with the alert's `push = not_sent`).
- **Clock:** while `time = unknown` (§2.9) HTTPS certificate checks cannot
  be trusted, so pushes stay queued (`not_sent`, reason `clock not set`)
  until SNTP succeeds. Frost alerts then go first.

**Status.**

- Per alert: `push` ∈ {`off` (ntfy off or below `level`), `not_sent`,
  `failed`, `accepted`} and `pushed_at`. `accepted` means only that the
  server answered 2xx; it is never shown as "delivered" or "notified", and it
  never changes the HA `report` level (§7.3).
- Device: `ntfy` ∈ {`off`, `ok`, `failing{reason}`} with `last_sent_at`,
  `last_error_at` and `last_error`. Reasons (UX §4.8.1): `server
  unreachable`, `not authorised`, `topic rejected`, `no internet`, `Wi-Fi
  not connected`, `rate limited by the server`, `clock not set`.
- **A69** (info, "Push notifications failing") is raised when pushes have
  failed for 1 h, or 5 consecutive pushes failed, and clears on the next
  success. A69 itself is not pushed (it could not be).

**What ntfy cannot do:** tell anyone that the thermostat is dead, without
power or offline (§7.5). It is an extra path for the device's own alerts,
not a monitor.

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
| HD-1 | Outputs off in hardware during reset, boot, brown-out and watchdog timeout. Watchdog window limits. Firmware-readable ARM, WDO and fault register. | Closed: pa v5 §5.4, §5.8 (relays de-energise; status chain) |
| HD-2 | W1/Y1 interlock with break-before-make; the overlap and transient limits at any terminal [req]. | Closed: pa v5 §5.3 (K_S changeover, overlap 0 by design, t_bbm 60 ms ± 15 %, M4); **v6 §5.11 bounds** (overlap 0; unrequested terminal ≤ 60 ms once; W1 pulse ≤ 10 ms once; late ≤ 80 ms once, calculated 79 ms); bench T-F3 |
| HD-3 | Relay read-back: closed, open, welded, open load; passive and dynamic PCT. | Closed: pa v5 §5.6 |
| HD-4 | C-loss detection and hold-up. | Closed: pa v5 §3.5 and §3 (18 F, lead ruling) |
| HD-5 | No RTC. | Closed: none in Rev A (lead ruling) |
| HD-6 | Humidity accuracy and self-heating at the sensor tab. | Open (bench) |
| HD-7 | Optional coarse frost-temperature element and an optional surface/supply probe input. | Open (Gate 2); the backstop's own sensor is separate (HD-13) |
| HD-8 | Bench: Shelly advert period and jitter, MAC stability, window hit rate with Wi-Fi associated. | Open (bench) |
| HD-9 | Self-heating budget for radio duty, screen (backlight level), the power path, **relay coils (by count)** and the hold-up cell; the compensation model in §1.3 is keyed on them. | Open (bench TH2) |
| HD-10 | The chosen flash part's maximum 4 KB sector-erase and page-program times (§1.2 flash slot; shutdown step 2). | Open (Gate 2) |
| HD-11, HD-12 | Adapter encoding; FB1. | Moved to v2 with the adapter |
| HD-13 | Frost backstop status: `BACKSTOP_CALL`, the `BACKSTOP_TRIPPED` latch with a gated clear, sensor-fault bits, `BACKSTOP_ON_MAX`, M6 exclusion while it calls, what blocks it, a cause-only test injection, and the guarantee that no MCU pin can inhibit it. | Closed: pa v5 §6 (`BS_TEST` force-cold only, Q-F6; `BS_DISABLE` jumper only) |
| HD-14 | Relay electrical life at the real load (≥ 1,000,000 operations derated) and contact protection [req F10]. | Closed: pa v5 §5.1 and requirements F10; counters per relay (lead ruling, §3.2) |
| HD-15 | Readable GPIO for the recessed reset button (PIN recovery, §2.7). | Closed: pa v5 §8.2 (bench RB1–RB3) |
| HD-16 | The backstop NTC readings that firmware cross-checks (M21 `disagree`, A64 `implausible`): ADC path, resolution and accuracy. | **Closed: pa v5.2 §6.7** (10 MΩ followers, external 8-channel 12-bit SPI ADC, ratiometric; ± 0.25 K read chain, ± 0.67 K absolute at 3 °C). Used in §2.10, including the trip-point log. Op-amp and ADC parts are Gate 2; bench P11(e) |
| HD-17 | A clear for `TRIP_PFHOLD` alone (§2.4). | Closed: pa v5.2 §5.8, §6.8; **v6 replaces the strobe with clear address 10** (same gate AC_FAIL = 0 ∧ PF = 0, not ARM-gated); boot selectivity test (§5.5); bench I9, BS16 |
| HD-18 | A readable `KICK_BUSY` bit (or a stated rule) so firmware can tell when a coil kick slot is in progress and keep its own high-draw steps (radio TX bursts, flash erase) out of it (§1.4 transient envelope). | Closed: pa v6.1 §2.2.2, §5.8 (`KICK_BUSY`, `KICK_WAIT` readable; deferral optional margin; `F_KICK_ARB`) |
| HD-19 | A clear address (or a stated POR-only rule) for `V_KS_FAULT` (§5.3). | Closed: pa v6.1 §5.8 (address 15, ARM = 0; ACK 15 → 2 → dynamic PCT) |

### 9.2 Deterministic host tests (CI, no hardware)

Tests that model hardware signals use power-architecture **v6**'s names and
values (the status chain and addressed clears of pa §5.8, the matrix of pa
§5.9, the timing and permission table of pa §5.10 (rows 1–21) and the
bounds of pa §5.11). A simulated status chain drives them.

1. **State map:**
   - every `call[ch]` transition, including WAITING↔HELD with overlapping
     timers and conditions;
   - `out[ch]` for every row of §2.3, including `open` (M16) versus
     `faulted` (M5), from the simulated MS/CC/CG/TS_x/`TS_HI_x` senses,
     idle detectors and release check (pa §5.6);
   - **idle classification** (v6.1), all four `TS_x`/`TS_HI_x` combinations
     on each terminal: (0,0) healthy; (1,0) on W1 or G → M16 (E12/E14
     `open`); (1,1) → `F_EXT_ENERGISED` (E27), never M16; (0,1) →
     `F_READBACK_HW` (E16). **No input ever produces M16, `F_OPEN_Y1` or
     E13 `open` on Y1**; Y1 (0,0) with an open Y1 load raises nothing;
   - **kick queue** (v6.1): four drives started together with each kick
     taking 180 ms resolve to `on_confirmed` within 0.75 s with no M7, no
     `F_READBACK_HW` and no `T_SETTLE_MAX`; while `KICK_WAIT` or
     `KICK_BUSY` reads 1 the channel stays `settling`;
   - **`F_KICK_ARB`**: `KICK_BUSY` = 1 on two consecutive fast ticks with no
     drive edge, `BS_REQ` edge or `RAIL_OK` return between them → E28,
     every REQ and ARM dropped, `frost_backstop = blocked{kick_arb}`; with a
     drive edge between the reads → nothing; a single read of 1 → nothing;
   - the optional TX/flash deferral never delays a control step, WDI
     kick, protective stop or shutdown write, and gives up after 0.75 s;
   - a close refused by `NEWCLOSE_OK` (REQ edge racing the AC_FAIL IRQ) is
     never counted as M7; the channel returns to `WAITING`/`HELD` (§2.4);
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
     all-scope fault including M5b; not blocked by M7 on Y1 or G or M16 on
     G; an open Y1 raises nothing at idle (v6.1; the Sun Peaks open-Y1 case);
   - °C storage with °F display rounding.
6. **Power and hold-up** (pa §3.5 signals: AC_FAIL, GAP, PF, `NEWCLOSE_OK`,
   `TRIP_PFHOLD`, V_AC and V_bus), with a simulated clock:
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
     charge inhibit on temperature (the only `CHG_INH` owner); C_est (9.2 F
     threshold); A23 only after 30 min of charge-allowed time (time with
     `CHG_INH` set, or with `CHG_INH_HW` expected, does not count; a
     stuck-inhibit `CHG_INH_HW` reaches A23 after 30 min); A24;
   - **brownout and the backstop (clear address 10):** `TRIP_PFHOLD` set →
     `frost_backstop = blocked{pf_hold}`; AC back 0.9 s at 20 VAC → no
     clear; AC back ≥ 1 s at 19.1 VAC → no clear; AC back ≥ 1 s at
     ≥ 19.2 VAC → exactly one clear at **address 10** and no other address;
     the same with TRIP_M4, TRIP_M8 or LATCH_M5b set → address 10 still
     written, those latches untouched, normal calls still blocked and
     `frost_backstop` follows the remaining latch; `TRIP_PFHOLD` still set
     after the clear → one retry, then `F_READBACK_HW`; address 10 or 11 is
     never written while AC_FAIL or PF is asserted;
   - **`RAIL_DROP` (coil rail, path (b), §2.4):** AC loss of 0.5 s at full
     load with V_bus falling below 15 V after ≈ 76 ms → `RAIL_DROP` set, W1
     and G read `off_confirmed` without any firmware command, **no reset**,
     no M7, no M16, no E-code; on AC return they re-sequence (K_M, then
     K_C/K_G after t_bbm) under the normal sequencer, read-back `settling`
     meanwhile; Y1's min-off restarts from the AC_FAIL time; W1 and G resume
     as the same calls (furnace min-run and fan timers continue, §2.4); each
     re-operated relay counts once; the event is logged and counted in the
     A72 dips; no alert of its own; address 14 is
     written only once `RAIL_OK` reads 1, and never while it reads 0; the
     same 0.5 s dip at a light load with V_bus ≥ 15 V → W1 and G continue
     and `RAIL_DROP` stays clear;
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
8. **Scheduler** (WDI contract of pa §5.4), with a simulated clock:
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
       call** (pa §6 signal list: only `BS_TEST`, which can only force
       "cold", and clear address 12, gated on BS_EN = 0);
     - finds that every clear goes through the address-then-strobe routine
       (§5.3), and that no code path writes a non-zero address without its
       own gate check, or leaves the address non-zero after the strobe;
     - finds that `BS_TEST` is driven by one module only.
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
     never M6 or E12**; **M6 on G** with a healthy post-trip PCT → only G
     blocked, W1, Y1 and the firmware frost floor allowed, the backstop
     continues after address 7; with an unhealthy PCT → all blocked (pa row
     5, "Allowed after" read as "the block is G only");
   - every row of the pa §5.10 timing and permission table (**1–21**): what
     firmware allows after each fault (row 15, t_bbm short: the backstop
     only; row 18, V_KS: everything except Y1; **row 19, a heat ↔ cool
     transfer: G reads off during it (≤ 0.30 s) and that is not a fault;
     `TRANSFER_PENDING` for 2.0 s → none, > 2 s → `F_READBACK_HW` (§2.3
     proposal); row 20, coil rail: AUTO re-sequence; row 21, an
     external bridge: ARM refused, E27, INSTALLER**);
   - the shared enum (§2.11): one permission table generates every
     published `perm[ch]`; `req[ch]` is never shown as `out[ch]`; "outputs
     off" text only when every terminal is `off_confirmed`; `unknown` while
     `F_READBACK_HW`; the integration's `offline` never shows `armed`;
   - **§5.11 bounds: firmware's half.** The millisecond bounds are hardware
     claims (bench R5, R10–R12, R15); host tests check what firmware does
     with the latch each one leaves: an unrequested terminal → `TRIP_M6` or
     a BLOCK, ACK, a 2nd in 24 h → INSTALLER; the W1 pulse from a K_S-supply
     fault during cooling → `BLOCK_Y1` (+ `V_KS_FAULT`) → Y1 blocked, E13
     `no_response` `steering`, **not** E12 and not M6 on W1; a requested
     terminal late → `LATCH_M5` → E12–E14 `welded`; no firmware text or
     test claims an overlap other than 0;
   - scopes: M4 → all + backstop; M6 on Y1 → all + backstop (changed from
     v8); M7 per relay (K_C → W1 + Y1 + backstop; K_S stuck at the W1 side →
     Y1; at the Y1 side → W1 + backstop; **V_KS failed (`V_KS_PG` low) → Y1
     only, `BLOCK_Y1`, E13 `no_response` `steering`**; K_G → G with Y1 `HELD
     (R_FAN_FAULT)`); M16 on W1 → backstop `blocked{w1_open}`;
   - **K_S during GAP** (v6: SEL_d = REQ_Y ∧ ¬REQ_W1 ∧ ¬BS_CALL ∧ ARM, with
     no ¬GAP term): GAP during a Y1 call leaves K_S where it is (no
     transfer, no M4, no M7); the Y1 protective stop and `ac_gap` follow
     §2.4 only; a `BS_CALL` during a Y1 call drops SEL_d and runs a
     transfer to W1;
   - **`F_EXT_ENERGISED`** (v6.1): `TS_HI_x` at idle with K_M open, for
     each of W1, Y1 and G → E27 only (not M16, E12–E14 or E26, even when
     the model also sets `LATCH_M5`/`M5b`, which is kept and logged); ARM
     refused; INSTALLER; `out[x]` = `external`; on **Y1** the backstop is
     `blocked{ext_y1}` (BS_EN ¬`TS_HI_Y1`); on W1 or G the backstop line
     follows the live state (`armed`, or blocked by a latch the bridge set);
   - **V_KS re-arm** (v6.1): after an M7 V_KS fault the ACK writes 15, then
     2, then runs the dynamic PCT, in that order and only with ARM = 0; a
     persistent fault re-sets `V_KS_FAULT` and `BLOCK_Y1` at the PCT's K_S
     step with no terminal energised (no `TS_HI` seen) and Y1 stays
     blocked; a cleared fault returns Y1 without a power cycle;
   - **A61 `cool`**: a cool call with T_ctrl falling < 0.2 °C for 45 min
     (direct) or 6 h (demand) → A61 `cool`, the call continues; a fall of
     ≥ 0.2 °C → none;
   - M5 at idle → E26; at the release check → E12–E14 `welded` for the
     channel that just dropped; a 2nd within 24 h → INSTALLER;
   - **`REQ_W1 ∧ REQ_Y` raised together** (an internal firmware error) →
     no relay moves in the model, an internal error is logged, and no
     output fault is raised (§3.4);
   - **addressed clears** (§5.3): for each address 1–15, the clear is
     written only under its gate (ARM = 0 for 1–8 and 15; none for 9;
     AC_FAIL = 0 ∧ PF = 0 for 10 and 11; BS_EN = 0 for 12; cause absent and
     an installer session for 13; `RAIL_OK` for 14), and never before the
     fault-log snapshot; exactly that latch clears in the model; a latch
     still set after its clear prevents re-arm (one retry, then
     `F_READBACK_HW`); **no "clear all" exists** (no routine writes more
     than one address per request); an AUTO or ACK re-arm never writes the
     address of a coincident INSTALLER latch; address 0 is never written as
     a clear;
   - **boot selectivity test**: pass; a dead address; a stuck-high address
     bit (address 2 clears `BLOCK_W1` instead, etc.); a stuck strobe
     (latches clear before their address); a non-selective decode (two
     latches clear) → each `F_READBACK_HW`; skipped while `BACKSTOP_CALL` =
     1; integrity-bit corruption → `F_READBACK_HW`;
   - **P7** (§5.5 step 10): run only with ARM = 1 forced by the test, no REQ,
     `BACKSTOP_CALL` = 0 and `BS_REQ` = 0; pass; ARM dropping at 1.29 s or
     1.61 s, COOL_FEED not low, GAP not set, no IRQ, `BS_BLOCKED` not set
     while `TRIP_PFHOLD`, or PF or `CR_EN` changing → each `F_PF_HW`; DEAD
     and LOWPK run separately; ends with addresses 10 and 11;
   - P7 and the dynamic PCT refused while a channel requests or
     `BACKSTOP_CALL` = 1, and retried afterwards; a dynamic PCT not run for
     72 h is logged;
   - **`PCT_VALID`**: set after a healthy idle signature; cleared by a
     simulated POR or any `FAULT_SUM` term; not set within 2 s at boot with
     no latch → E22; ¬`PCT_VALID` > 1 s → `blocked{pct_invalid}` and, after
     60 s, A64 `blocked`; 1.0 s → neither;
   - the Q-S2 self-test re-arm happens only when all §5.3 conditions hold. A
     real fault injected during the test is never cleared by it, and min-off
     origins are unchanged by any test;
   - boot order exactly as §5.5 (a recorded call trace; no ARM before the
     latch test and PCT pass; the backstop latch read and persisted at
     step 2, before any clear).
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
    - **reconnect (review #3 F8):** the session dropped at random points
      (before `welcome`, mid-`snapshot`, between an `alert` and its receipt,
      during a command) over many seeded runs → every next `snapshot` is
      complete and matches the device's NVS and live state; no alert is
      lost or duplicated; `report` never goes backwards; an alert raised
      while disconnected appears `not_sent` in the next snapshot;
    - **trip persistence independent of the network:** a backstop trip (or
      `BACKSTOP_TRIPPED` at boot) with no session, with a send that fails,
      and with the socket dropped mid-send → in each case the A62 record is
      in NVS and address 12 is written in the same order as with a healthy
      session; the record is delivered in the next `snapshot`; its `report`
      goes `not_sent` → `sent` → `ha_acknowledged` only as the session and
      receipt arrive; a power cut between persist and clear gives one A62;
    - no protection, control or persistence step waits on a send (the
      simulated socket blocks forever; control ticks keep their timing);
    - the integration model: `lost` → every entity unavailable, the backstop
      never shown `armed`;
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
    - **PIN lockout (§2.7):** 5 wrong entries → 30 s, doubling per further
      wrong entry to a 15 min cap; the state survives a restart and a power
      loss (a reboot does not reset the counter); a correct entry clears it;
      A68 (**warning**) on the 10th consecutive failure, pushed by ntfy when
      `level` is `warning` or lower, not when it is `alarm`; PINs never
      logged;
    - **PIN recovery:** the installer PIN resets the admin PIN; the reset
      button clears both PINs only when 24 VAC is present, within 120 s of
      boot, and after a 10 s hold (9.9 s does nothing; without 24 VAC
      nothing); frost settings, ntfy, pairings, the commissioning record and
      latched faults are kept; A67 raised and ACK;
    - **observation check (Q-C3):** prompted at commissioning; a skip is
      recorded, sets `commissioning_check_due` and raises A66 (info); an
      A66 acknowledgement hides it for 30 days, then it returns; a passed
      check clears both; a voided record sets them again;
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
    - **A60 limit (§3.6):** default 7.0 °C / 45 °F; T_frost at 6.9 °C for
      4 min 59 s → none, for 5 min → A60; clears at 8.0 °C, not at 7.9 °C;
      raised at once whenever the frost floor is active; the limit cannot be
      set below `FROST_SP_MIN` or above 15 °C; published as `a60_limit_c`;
    - the record is stamped `(boot_no, op_time)` + `date_pending` while
      `time = unknown`, and restamped on sync.
15. **Frost backstop (firmware side, §2.10; pa §6 signals):**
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
      mode, commissioning and every all-off E-code**: the full mapping table
      of §2.10 in its priority order (`unknown`, `no_power`, `calling`,
      `testing`, `disabled_jumper`, `fault{kind}`, `blocked{reason}`,
      `blocked{kc_coil}`, `armed`), every blocked reason from its latch,
      `blocked{pf_hold}` in a brownout, `no_power` with 24 VAC gone;
    - `BACKSTOP_TRIPPED` persisted to NVS before clear address 12, and the A62
      `after_the_fact` window from the "latch seen clear" stamp to the boot
      (§2.10);
    - plausibility: calling while T_ctrl > 7 °C for 2 min → A64
      `implausible` (not at 1 min 59 s, not at 7.0 °C); `BS_BLOCKED`
      ≥ 60 s outside a test and not explained by an E-code → A64 `blocked`
      (not at 59 s); neither changes any output;
    - M21 (open, hot, NTC1/NTC2 > 2.0 K apart, or > 8 K from T_ctrl for
      ≥ 30 min at idle; failed `BS_TEST`; **`INJ_ON` = 1 outside a test
      window**) and M22 (`BS_FAULT` with HOTx) → `fault{kind}`, A64 kind,
      INSTALLER, cleared by address 13 only while the cause is absent;
      normal heating unaffected; 2.0 K apart does not fault;
    - **`BS_CALL` and M22 exclude the test window**: `BACKSTOP_CALL`
      during a `BS_TEST` window → no Y1 hold, no A62, no M22, no trip
      record, no trip-point log; the same signal 1 ms after the window ends
      → treated as real;
    - cooling held on `BS_CALL` (and on `BACKSTOP_CALL`), as above;
    - **trip-point log (HD-16):** a `BS_REQ` set edge with NTC1 at 2.6 °C
      → `trip_on_c_measured` = 2.6, logged and published; a reset edge at
      5.3 °C → `trip_off_c_measured` = 5.3; edges inside a `BS_TEST` window
      are not logged as trip points; the last 8 per kind survive a restart;
      an on-edge at 4.0 °C (> 3.7 + 0.25) → A64 `drift` (info), at 3.9 °C
      → none; no trip-point value ever changes `FROST_SP_MIN` or any output;
    - `BS_TEST`: once per 24 h of op_time at idle, never in the first
      5 min after boot, never while any channel calls or is pending, never
      while `BACKSTOP_CALL` = 1, **never while `BS_REQ` = 1** (the hardware
      refuses it too; a refusal is retried, not a failure); overdue after
      72 h is logged; `testing` published during it;
    - `BS_TEST` phases (pa §6.5): phase A expects `BS_REQ`, `NTC2_CONFIRM`
      and `BS_PERMIT2` = 1 with `BS_PWR` = 0 and `INJ_ON` = 1; phase B
      expects HOT1 and HOT2 = 1, `BS_PERMIT2` = 0 and the latch reset;
      `BS_REQ` back to 0 after the window; each missing or wrong bit → A64
      `selftest` (M21); a real cold arrival during the window is delayed
      ≤ 0.25 s, never lost (the model's `BACKSTOP_CALL` follows after the
      window);
    - `BS_DISABLE` = 1 → `disabled_jumper` and A63 (not acknowledgeable);
      the admin "frost off" setting never changes `frost_backstop`;
    - boot check: a stored frost setpoint below `FROST_SP_MIN` → raised to
      the floor and A65; a floor change in a firmware update follows the
      same path;
    - the firmware frost floor disabled → the backstop is still `armed`.
16. **Persistence:** CRC and torn-write cases for every record, including the
    power history, op_time, the commissioning record's configuration hash,
    the frost settings, the A62 record and its "latch seen clear" stamp,
    the PIN lockout state, the relay counters and the ntfy secrets.
17. **Charge governor and charge inhibit (§1.4):**
    - for every coil count (0–4) × backlight × AC_FAIL × `holdup` state: the
      backlight cap follows the §1.4 table (0 coils none; 2–3 coils ≤ 50 %;
      4 coils ≤ 30 % with `holdup = ready`, ≤ 25 % otherwise; AC_FAIL
      ≤ 20 %); `holdup` toggling at the ready/not-ready hysteresis changes
      the cap once per crossing, not per tick; the governor **never writes
      `CHG_INH`**;
    - the governor **never** refuses, delays or ends a call, a frost call or
      a backstop call (a property test over all states);
    - `CHG_INH` is asserted only by the hot-cell rule (57 °C / NTC fault,
      release < 52 °C);
    - `CHG_INH_HW` cross-check: cool + fan at 50 % (governor disabled) with
      the bit 0 for 2 s → A25 `stuck_allow` (not at 1.9 s); the bit 1 with
      only K_S driven, or at 30 % backlight, for 2 s → A25 `stuck_inhibit`;
      backlight 40 % with both drives on → never a fault either way; a drive
      edge with the bit following within 150 ms → no fault; A25 never
      changes a call or the backstop;
    - M17 counting: 30 min of charging with the inhibit expected for 10 of
      them → no A23; 30 min of charge-allowed time → A23.
18. **Frost limits and units:**
    - the floor derived from `BACKSTOP_ON_MAX` = 3.7 °C is 5.0 °C (4.7
      rounded up to 0.5 °C); a board constant of 4.1 °C gives 5.5 °C; the
      default 5.0 °C equals the floor, no A65 for a default;
    - °F steps 41–53; `capabilities` publishes 5.0 / 12.0 °C and 41 / 53 °F;
    - the API: 5.0 °C and 12.0 °C accepted; **4.9 °C →
      `rejected_below_floor`**; 54 °F sent as 12.2 °C →
      `rejected_out_of_range`; °F values are never accepted by the API; the
      screen offers no step below 41 °F / 5.0 °C;
    - a stored value below the floor (5.0 °C stored, then a board constant
      raises the floor to 5.5 °C) → used as 5.5 °C at boot and A65.
19. **HA primary client and ntfy:**
    - icon: primary `lost` for 90 s → icon shown (not at 89 s); the
      secondary's state never changes it; unpairing the primary promotes
      the other; a receipt from either client gives `ha_acknowledged`;
    - ntfy: the topic and token never appear in logs, snapshots, diagnostics
      or crash dumps (a log grep over a full scripted run); masking shows
      only the last 2 characters; `set_ntfy`/`test_ntfy` refused for
      non-admin actors;
    - rate limit (same code ≤ 1 per 30 min, ≤ 10 per hour then one
      summary); one push per raise and per clear; an A21 group is one push;
    - non-blocking: a server that never answers does not delay a control
      tick, a call or a protective stop (timed against the simulated clock);
      no push during shutdown or brownout;
    - queued while `time = unknown`, sent after sync, frost alerts first;
      retries survive a restart; A69 after 1 h or 5 consecutive failures,
      cleared on a success;
    - `push` and `report` are independent: `accepted` never sets
      `ha_acknowledged`.
20. **Relay counters (§3.2):** one count per commanded operation per relay;
    persisted at least every 10 min and at shutdown; never lost or doubled
    across a torn write; logged daily and every 10 000 operations; no limit
    acts on them.
21. A regression test with every bug fix, for its class.

### 9.3 Only target, HIL or bench can show (reported separately)

Bench IDs are bench-plan v7.1's (with power-architecture v6.1). None of these has been run; host tests cannot
show any of them. All are on fixtures and stand-in loads, never on
installed equipment.

| Area | Bench IDs | What firmware needs from it |
|---|---|---|
| Input VA, the charge governor and the hardware charge inhibit | **P1** (incl. P1(c), P1(d)), **P13**, P2 | ≤ 4.5 VA RMS over any 10 s window, peaks ≤ 6.7 VA ≤ 200 ms [req]. Every figure is a calculation until P1 (review #3 F5): 4.04 VA predicted worst case with the inhibit, 4.42 VA with it failed open; **3.53 VA** for cool + fan at 30 % with the cell ready and ≤ 3.87 VA at 25 % while recharging under the §1.4 governor; the kick-slot and TX transient envelope (≤ 4.85 VA slots, ≤ 6.68 VA ≤ 200 ms, ≈ 4.11 VA over 10 s); `CHG_INH_HW` sets only for cool + fan above 40 % ± 5 % backlight and never blocks a call or the backstop; the AC_FAIL override; the firmware `F_CHG_INH_HW` cross-check against the real bit. UX confirms legibility at 30 % / 25 % (U59) |
| Short dips, gaps, sags; AC loss → de-energised terminals | **P3**, **P4** (incl. **P4(b)**), **P14**, T-F15, BS14 | F17: which `ac_gap` source fires per dip; Y ≤ 23.9 ms; W1/G/BS ≤ 1.624 s (1.693 s with a weld), pass ≤ 1.80 s; **path (b): the coil rail drops every relay ≤ 1.40 s (43 ms at full load), `RAIL_DROP` set, no MCU reset, re-sequence on AC return**; the compressor stand-in is never re-picked inside min-off |
| AC_FAIL, hold timer and PF proof test | **P7**, T-F17, T-F23 | v6 P7 with ARM = 1 and ACS injection (DEAD and LOWPK): ARM drops in the 1.30–1.60 s band, PF and `CR_EN` unaffected; ACS stuck faults → E25 |
| Hold-up cell (18 F) and calibration | **P8** (with 18 F), P9, P10, **P11** (incl. **P11(e)**) | Time to ready within the 30 min M17/A23 limit; C_est; V_AC and V_SUP calibration; restart semantics (`RUN_HOLD`); P11(e): the backstop NTC ADC read chain within ± 0.25 K, and the logged trip points against the measured comparator thresholds |
| Interlock, t_bbm, sequencing, overlap, transfer | **I1**, I2, **I4**, R3, R4, **T-F3** (= R11), **R15** | t_bbm ≥ 50 ms; overlap 0 measured; the **pa §5.11 bounds** under each in-model single fault (unrequested terminal ≤ 60 ms once; W1 pulse ≤ 10 ms once; late ≤ 80 ms once, calculated 79 ms); `REQ_W1 ∧ REQ_Y` moves nothing; R15: a heat ↔ cool transfer with G held, G off ≤ 0.30 s, `TRANSFER_OK` only with RH and HC dead |
| Read-back, PCT, latches and clears | I5, I6, I7, **I9**, I10, T-F16, T-F21 | Signatures behind §2.3 and §5.2; `PCT_VALID` set only by the healthy signature; the boot **selectivity** test with `BACKSTOP_TRIPPED` set: each address 1–15 clears exactly its latch, under its own gate (address 10 never during AC_FAIL or PF; 15 only with ARM = 0); stuck and mis-decoded address bits caught; the kick queue resolves within 0.75 s |
| Kick arbiter | **B8** (pa §2.2.2, v6.1) | Overlapping-kick envelope (a stuck-free arbiter is not visible to polling); `KICK_BUSY`/`KICK_WAIT` read correctly; a forced stuck-busy arbiter → E28 and no relay, backstop included, operates |
| Open Y1 | commissioning cool test; M15 (A61 `cool`) on a stand-in | No idle indication for an open Y1 (by design); the commissioning observation and A61 `cool` find it |
| Relays | R1, R2, **R5–R12**, R13, **R14**, **R15**, T-F5–T-F8, T-F12 | Weld (including a welded G contact blocking the backstop), coil-open, K_S stuck, ARM removal, dynamic PCT/KS_POS, V_SYS collapse, M4 and M6 injections, **V_KS low/open/short (R14, row 18)**: the firmware scope and E-code for each; GAP during cooling leaves K_S in place and raises nothing |
| External bridge | **T-F17** (pa row 21), R5 | A jumper from R to each terminal at idle → `TS_HI` set, E27 only, ARM refused, the terminal shown `external`, never M16; on Y1 the backstop `blocked{ext_y1}`; R5: `TS_HI_x` levels (> 50 % ± 5 % of V_RC peak; an open W1/G ≤ 30 %) |
| Relay life | requirements F10 (cycling rig) | Counter values against the rig's count (§3.2) |
| Watchdog | **W1–W6** | Kick histogram on the target under Wi-Fi + BLE + LVGL + OTA flash writes; edge spacing 950–1300 ms; never fed by a peripheral |
| Overcurrent | T-F9 (threshold injection), T-F9R | E17 and the backstop block |
| Frost backstop | **BS1–BS16**, T-F25, T-F26 | Thresholds 3.0 / 5.0 °C ± 0.7 K and confirm 7.0 °C (`BACKSTOP_ON_MAX` 3.7 °C, so the 5.0 °C frost floor); independence from the MCU (halted, reset, erased); Y never closes; every block term; fail-on; the `BACKSTOP_TRIPPED` latch; `BS_TEST`; cooling → backstop; `BS_DISABLE`; power-up; open W1; `BS_TEST` refused while `BS_REQ`, phases A/B with `BS_PERMIT2`, `BS_PWR` and `INJ_ON`; the backstop never runs from the hold-up cell; **BS16: release after a brown-out by clear address 10 with an installer latch still set**. **These gate the Sun Peaks installation** [req]. |
| Self-heating and the backstop's room-air offset | **TH2**, **TH3** | The compensation model's inputs (backlight, coil count, charging; HD-9); `room_air_known` and the trimmed threshold |
| Reset button | **RB1–RB3** | PIN recovery input (§2.7): netlist, held-through-boot and noise cases never trigger a reset outside the 24 VAC + 120 s + 10 s rule |
| OTA | **O1** | Rollback on power loss; refused while `BACKSTOP_CALL` = 1 |
| Commissioning and wiring | **C1–C6**, P5, P6 | PRESENT, R/C swapped, C-loss, USB isolation |
| BLE | HD-8 | Hit rate and duty with Wi-Fi associated |
| Humidity and dew point | HD-6 | Self-heating against the RH reading |
| Home Assistant (real AP, HA instance and the integration; needs the integration repo) | — | Command → echo ≤ 3 s p95 at DTIM 3; 90 s loss detection and reconnect; reconnect after AP loss mid-alert with a complete snapshot; a backstop trip while the AP is off reaches HA in the next snapshot; the primary-client icon; the offline alert at `T_OFFLINE` after pulling power (HA never shows the backstop `armed` while offline); the cold-room alert from an independent Shelly via HA's BTHome; sensor-lost; the default thermostat card with `call_reason = backstop` |
| ntfy | — | A real push to a test server: `Send test` succeeds, a bad token shows `not authorised`; the title and code match the screen; the topic is never visible after saving (screenshot plus a log grep); pushes resume after an HA outage |

Anything with real equipment needs Gate 5/6 authorization. None has been
given.

---

## 10. Open questions

**Lead and Stefan:**

| ID | Question | For |
|---|---|---|
| Q-F5 | Coarse frost sensor for the firmware floor (HD-7), now that the backstop has its own sensor | lead, electronics |
| Q-HA2 | Guest and HA locks (what a guest may change beyond mode and setpoint) | lead, UX |
| Q-T1 | OEM timers and the furnace fan behaviour | Stefan |
| Q-T2 | Min-run on user Off | lead |
| Q-T3 | Zone/plant reversal rule at Sun Peaks | Stefan |
| Q-DP1/Q-DP2 | Sun Peaks surface bound and representative humidity | Stefan |
| Q-B2 | BLE encryption | Stefan |
| R10 | Calibration record and bench tool for P8(a)/P11 (and TH2/TH3 trims) | firmware (Gate 4), bench plan |

**Electronics (power-architecture v6.1):** none open (Q-K1–Q-K3 closed by pa
v6.1; Q-K4 and Q-K5 closed by UX v9 and the lead, below).

**Closed in v11.1:**

- **power-architecture v6.1 §9.1** (8bc958f):
  - Q-K1 / HD-18: `KICK_BUSY` and `KICK_WAIT` readable; read-back allows
    ≈ 0.75 s for the kick queue; `F_KICK_ARB` (E28); TX/flash deferral is
    optional margin (§1.4, §2.3, §5.2);
  - Q-K2 / HD-19: clear 15 = `V_KS_FAULT` (ARM = 0); ACK order 15 → 2 →
    dynamic PCT; POR-only dropped (§5.2, §5.3, §5.5);
  - Q-K3: `TS`/`TS_HI` idle classification replaces firmware's v11 rule
    (§2.3, §5.2); lead: TS_HI accepted;
  - open Y1 not detectable at idle, `F_OPEN_Y1` removed, found only at
    commissioning and by M15 (lead ruling; A61 `cool`);
  - backstop blocked while Y1 is externally powered (BS_EN ¬`TS_HI_Y1`;
    lead ruling; `blocked{ext_y1}`);
  - status register 77 bits; the late bound ≤ 80 ms (calculated 79 ms);
    pa §5.10 row 5 now states the G-only block (no change here).
- **UX v9 §8.9 items 1–6** (lead rulings): the §2.6 E27 row uses the live
  backstop line; the `no_power` row says HA shows unknown / offline, never
  "unpowered"; a W1 or G bridge raises E27 only (any latch it sets is kept
  and logged, not separately coded); `F_KICK_ARB` = E28, installer class,
  `blocked{kick_arb}`; E27 on Y1 → `blocked{ext_y1}`; E13 has no `open`
  kind and A61 gains kind `cool` "Cooling call not cooling the room" for
  both profiles.
- **Q-K4:** E27 wording is UX's (ux-direction §4.14, §8.4); E28 follows the
  same card pattern.
- **Q-K5:** `RAIL_DROP` has no alert of its own; dips count toward A72
  (lead ruling).

**Closed in v11:**

- **power-architecture v6 §9.1** (dae1fdc), items for this document:
  - the ≤ 10 ms W1 pulse from a K_S-supply fault (§5.2 M7, §5.3; bound in
    pa §5.11);
  - addressed clears 1–14 with no "clear all" (§5.3, §5.5, §9.2);
  - SEL_d without ¬GAP (§2.3, §9.2); G drops ≤ 0.30 s on a transfer and is
    not a fault (§2.3, pa row 19);
  - `RAIL_DROP`: dips longer than about 76 ms at full load drop the relays
    without a reset, then re-sequence; Y1 min-off restarts (§2.4, §5.2);
  - the `PCT_VALID` signature latch (§2.3, §5.5 step 13);
  - `BS_CALL` and M22 exclude the test window; `BS_TEST` refused while
    `BS_REQ` (§2.10);
  - new bits `RH_DEAD`, `HC_DEAD`, `INJ_ON`, `CR_EN` (and `KICK_BUSY`,
    Q-K1) (§1.2, §2.3, §2.10);
  - the §5.11 bounds replace "≤ 30 ms" (§5.2, §9.3); P7 redesigned (§5.5);
  - M10 does not block the backstop (§5.2); `F_EXT_ENERGISED` → E27.
- **Review #3 F8:** one shared enum and permission table with raw request
  versus confirmed terminal, `unknown` and `offline` (§2.11, §5.3); M6 on G
  "Allowed after" spelled out (§5.3); the 6 °C backstop release reference
  removed; A64 `implausible` at 7 °C for 2 min; WebSocket delivery best
  effort with the durable record separate from transmission (§7.3), and
  reconnect and trip-persistence tests (§9.2 group 13).
- **Review #3 F5:** every VA figure, including 4.04 VA, is provisional until
  bench P1 (§1.4).
- **UX v8 §8.9 items 1–5** (lead rulings): 30 % cap with four coils once the
  cell is ready (25 % while charging); A68 warning, following the ntfy
  `level` like any alert; a welded G contact blocks the backstop because pa
  §5.9 row 1 says so (no question needed); room-air threshold fields after
  TH3 (`on_c_room`, `off_c_room`); A60 default 7 °C / 45 °F (`A60_LIMIT`).
- **Q-S1:** yes, the current night-setback period is applied at time sync
  unless a user or HA change happened since boot (§2.9).
- **Q-F9:** the NTC cross-check limits (2.0 K, 8 K, 30 min) and the `drift`
  band are accepted as provisional; they are finalised after bench TH3 and
  P11(e) (§2.10).
- **Charge inhibit:** there is no boot test of the inhibit half; bench P1(c)
  and P13 cover it (lead ruling; §5.5).

**Closed in v10:**

- **Q-F8** (option b, lead ruling; requirements 9781131): backstop on
  < 3.0 °C, off > 5.0 °C ± 0.7 K, confirm < 7.0 °C (pa v5.2 §6.2).
  `FROST_SP_MIN` = 4.7 °C rounded up to the next 0.5 °C step = **5.0 °C /
  41 °F** on the screen, in HA and in the API; the API rejects anything
  below 5.0 °C. Default 5 °C / 41 °F; °F range 41–53. v9's interim
  6 °C / 43 °F rule is withdrawn. The A64 `implausible` limit is 7 °C.
- **HD-16** (pa v5.2 §6.7): NTC ADC read path; used for the M21 checks and
  the trip-point log (§2.10). The cross-check limits stay proposals (Q-F9).
- **HD-17** (pa v5.2 §5.8, §6.8): `CLR_PFH`; replaces the backstop-first
  `CLR_BLK` rule (§2.4); boot latch test step (§5.5).
- **Lead ruling on the charge inhibit:** threshold 40 %; ≤ 3.87 VA during
  recharge accepted; "about 3.5 VA" means with the cell ready. Governor
  backlight-only (§1.4); `CHG_INH_HW` cross-check and A25.
- **pa v5.1:** K_S released at GAP is not a fault; V_KS failure → M7 /
  `BLOCK_Y1` (row 18); backlight ≤ 25 % with four coils; C_est 9.2 F
  unchanged; the M4 overlap claim rests on force guidance.

**Closed in v9:**

- **power5:** P5-1…P5-9 closed against power-architecture v5 (§5.6); with
  them G14, G15, R1, R4–R7, R11 and the F18/F19 alignment that v8 re-opened
  (watchdog pa §5.4; terminal timing and permissions pa §5.10; latch access
  pa §5.8; short-dip latch pa §3.5). HD-1–HD-4, HD-13, HD-14 and HD-15
  closed (§9.1).
- **Lead rulings on power5:** ≤ 4.5 VA with the charge governor (§1.4);
  18 F and the 30 min M17/A23 limit (Q-C1 closed); K_S force-guided;
  "frost off" is firmware-only and `BS_DISABLE` is the only backstop
  disable (A63); MCU baseline ESP32-S3 with a frame-memory QSPI panel, P4 +
  C6 as the alternative (§1.1); relay operation counters (§3.2).
- **Q-F1:** alerts reach phones through HA notifications and/or the
  device's optional ntfy push (§7.6); offline detection stays with HA
  (§7.5).
- **Q-F6:** `BS_TEST` can only force "cold" (pa §6); firmware runs it daily
  (§2.10); the installer field test stays available.
- **Q-F7:** frost maximum 12 °C. **Q-HA5:** 2 clients. **Q-HA6:** accepted.
  **Q-HA7:** 15 min and 7 °C defaults, configurable.
- **Q-C3:** the observation check is prompted and skippable; a skip is
  recorded with a reminder (A66).
- **UX v7 §8.9 items 1–7** (accepted as proposed): skip signals; °F 41–53
  with 54 °F rejected; the primary-client icon
  rule; PIN recovery (installer resets admin; reset button with 24 VAC,
  within 120 s of boot, 10 s hold); PIN lockout; ntfy signals and secret
  storage; the A62 `after_the_fact` window.
- **Dead time:** t_bbm 60 ms ± 15 % (pa §5.3), one value everywhere.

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
- **Re-opened as pending power5** (closed in v9, above): G14, G15, R1,
  R4–R7, R11, and the F18/F19 alignment.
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
- **Q-C1:** the hold-up stays (cell value 18 F, closed in v9).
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
| U28 | `brownout` power state with A73 kind `brownout` (device up, every call stopped). Updated by U44. | §2.4 |
| U29 | A21 `combined_into` and group acknowledge; `outage_s` retired. | §2.9 |
| U30 | A72 also covers more than 3 short 24 V dips in 24 h; A23 timing in U45. | §5.4 |
| — | Mercer Island is `c_direct` ("Powered by C wire"); there is no adapter path in v1. | §3.2 |

**UX-visible changes in v9** (for hw-ux):

| # | Change | Where |
|---|---|---|
| U31 | **New alerts:** A63 "Frost backstop disabled by jumper" (warning, persistent, not acknowledgeable); A66 "Equipment check not done" (info; ack hides it for 30 days); A67 "PINs reset with the reset button" (warning, ACK); A68 "Repeated wrong PIN entries" (info); A69 "Push notifications failing" (info). | §5.4 |
| U32 | **`frost_backstop` values:** adds `testing` (daily self-test, under a second), `disabled_jumper`, `blocked{reason}` (`weld`, `master`, `sequencer`, `uncommanded`, `overcurrent`, `w1_open`, `w1_no_response`, `pf_hold`, `other`) and `fault{kind}`. New texts: "Frost backstop cannot heat: W1 open" and "…: relay coil open". | §2.10 |
| U33 | **A64 kinds:** `implausible` (now > 8 °C for 2 min), `blocked`, `sensor`, `disagree`, `selftest`, `failon`. The M21/M22 kinds need the installer. | §5.4 |
| U34 | **Backstop thresholds** shown as "about 4 °C at its sensor" (on 4.0, off 6.0, ± 0.7 K at the NTC); no room-air claim until TH3 (`room_air_known`). | §2.6, §7.2 |
| U35 | **Frost setpoint:** floor 5.7 °C, so the interim default is **6 °C / 43 °F** (Q-F8) and the °F range is 43–53 (41–53 if the floor ends up at 5 °C); 54 °F is rejected. Replaces U24's "5 °C / 41 °F" until Q-F8 is ruled. | §2.6 |
| U36 | **"Frost off"** says the backstop is still armed; only the jumper disables it, and that shows A63. | §2.6 |
| U37 | **PIN lockout:** 5 wrong → 30 s, doubling to 15 min, survives restart (replaces UX's 5 min proposal). **PIN recovery:** installer PIN resets the admin PIN; reset-button flow (24 VAC present, within 120 s of boot, hold 10 s) clears both PINs only. | §2.7 |
| U38 | **Observation check:** prompted at setup, skippable; `commissioning_check_due` and A66 while skipped or voided. | §2.7 |
| U39 | **HA icon:** follows the primary client only (offline after 90 s); Settings shows the other client and lets an admin change the primary. | §7.3 |
| U40 | **ntfy:** settings (server, masked topic, token set/not set, Send level), `Send test` results, per-alert `push` line, device `ntfy` status and failure reasons including `clock not set`. | §7.6 |
| U41 | **Governor:** backlight capped at 50 % while 3 or 4 relay coils are on, and at 20 % during AC loss; charging pauses with 4 coils. The brightness control shows the cap rather than silently ignoring it. | §1.4 |
| U42 | **A23** after 30 min of charge-allowed time (was 25 min). | §2.4 |
| U43 | **A62 `after_the_fact`** carries a window (from "last seen clear" to the boot) and its maximum. | §2.10 |
| U44 | **Brownout:** the backstop shows `blocked{pf_hold}` (not `no_power`) until firmware clears the hold once 24 V is back; A73 `brownout` text says so. | §2.4, §5.4 |
| U45 | **Scope wording (U22 update):** the backstop is also blocked by E11 (sequencer), E17 (overcurrent), a **Y1** `short`/`welded` and a W1 `open`/`no_response`; it keeps running for E15, E19, E23 and safe mode. E18 is retired. | §5.3, §5.4 |
| U46 | **E-code names:** E10 "Master relay fault", E11 "Relay sequencing fault", E26 "Relay contact closed while idle"; E12–E14 `no_response` names the relay. | §5.4 |

**UX-visible changes in v10** (for hw-ux; U33–U35, U41 and U44 are
superseded where they conflict):

| # | Change | Where |
|---|---|---|
| U47 | **Governor caps:** backlight ≤ 50 % while 2 or 3 relay coils are held (heat, fan only, backstop, heat + fan, cool), **≤ 25 % while all four are held (cool + fan)**, ≤ 20 % during AC loss. Charging is no longer paused by firmware. The "active" brightness is unavailable during cool + fan; UX confirms the screen is legible at 25 % and how the brightness control shows the cap. Replaces U41. | §1.4 |
| U48 | **New alert A25** "Charge-inhibit fault" (warning, ACK), kinds `stuck_inhibit` (power-loss report and ride-through at risk) and `stuck_allow` (VA margin only). Calls are unaffected. | §1.4, §5.4 |
| U49 | **Backstop thresholds** shown as "about 3 °C at its sensor" (on 3.0, off 5.0, ± 0.7 K at the NTC, confirm 7.0); still no room-air claim until TH3. Replaces U34. | §2.10, §7.2 |
| U50 | **Frost setpoint:** default **5 °C / 41 °F**, minimum 5.0 °C / 41 °F everywhere (screen, HA, API), maximum 12 °C / 53 °F; °F steps 41–53. Withdraws U35's 6 °C / 43 °F; U24 stands. | §2.6 |
| U51 | **A64:** `implausible` now above **7 °C** for 2 min (replaces U33's 8 °C); new info kind **`drift`** (a measured trip point outside its band; service). | §2.10, §5.4 |
| U52 | **Diagnostics / HA:** backstop NTC1 / NTC2 readings and the measured on/off trip points (`trip_on_c_measured`, `trip_off_c_measured`) as diagnostic values. | §2.10, §7.4 |
| U53 | **Brownout:** the backstop stays `blocked{pf_hold}` until 24 V has been back **≥ 1 s at ≥ 19.2 VAC** (was "as soon as 24 V is back"), then is released even if an installer fault still holds normal calls. Updates U44 and the A73 `brownout` text. | §2.4, §5.4 |
| U54 | **V_KS fault:** E13 `no_response` with the relay named `steering` also covers a failed K_S supply; cooling only is lost. | §5.2, §5.4 |

**UX-visible changes in v11.1** (for hw-ux; they confirm UX v9 §8.9 items
1–6):

| # | Change | Where |
|---|---|---|
| U67 | **No "Y1 not connected" state.** An open Y1 cannot be seen at idle; `out[Y1]` never reads `open`; E13 has no `open` kind (E13 keeps `no_response`, `short`, `welded`). E12 and E14 keep `open`. | §2.3, §5.2, §5.4 |
| U68 | **A61 kind `cool`** "Cooling call not cooling the room" (degraded, alert only, the call continues), both profiles: 45 min (direct) / 6 h (demand) with < 0.2 °C fall. The installer detail adds "check the Y1 wire and the equipment". | §5.4, §5.7 |
| U69 | **New E28 "Relay driver fault"** (`F_KICK_ARB`): installer class, untrustworthy; nothing can switch, the frost backstop included; all channels `FAULTED`; backstop `blocked{kick_arb}` "Frost backstop cannot heat: relay driver fault". | §2.3, §2.10, §5.2, §5.4 |
| U70 | **E27 on Y1 blocks the backstop:** `blocked{ext_y1}` "Frost backstop blocked". On W1 or G the backstop line follows the live state (usually `armed`). E27 is the only code a bridge raises. | §2.6, §2.10, §5.2, §5.4 |
| U71 | **Offline is unknown, not unpowered:** after `no_power` HA shows the backstop state unknown / offline. | §2.10 |
| U72 | **V_KS fault recovery without a power cycle:** after ACK, cooling returns once the relay check passes (v11 required an installer power cycle). | §5.3 |

**UX-visible changes in v11** (for hw-ux; U47 and U51 are updated where
they conflict):

| # | Change | Where |
|---|---|---|
| U55 | **Fan blip on changeover:** on a heat ↔ cool transfer the fan relay may drop for up to 0.3 s and re-pick. Not a fault; no text. | §2.3 |
| U56 | **Relays click off and on during a dip** longer than about 76 ms (at full load): heating and fan stop for the dip and restart by themselves when 24 V returns. The screen does not reset; no alert of its own (counted in A72; Q-K5). | §2.4 |
| U57 | **Service menu:** clears **one latch per item** (each fault has its own Clear); there is no "clear all". | §5.3 |
| U58 | **New E27** "A terminal is powered from outside the thermostat" (installer; names the terminal; the thermostat cannot switch it off; check the wiring; wording Q-K4). `out[ch]` value `external`. | §2.3, §5.4 |
| U59 | **Governor cap with all four relays** (cool + fan): **≤ 30 %** once the hold-up cell is ready, **≤ 25 %** while it charges; 2–3 relays ≤ 50 %; AC loss ≤ 20 %. UX confirms legibility at 30 % and 25 % and how the brightness control shows the cap. Updates U47. | §1.4 |
| U60 | **A68** "Repeated wrong PIN entries" is now **warning** and is pushed by ntfy per the `level` setting like any other alert. Updates U31. | §5.4 |
| U61 | **A60 cold limit:** default **7 °C / 45 °F** (`a60_limit_c` in capabilities), raised after 5 min below it, cleared 1 K above it; set on the device by an admin or the installer (range 5–15 °C). | §3.6, §5.4, §7.2 |
| U62 | **Room-air backstop thresholds:** `room_air_known`, `on_c_room`, `off_c_room` (null until TH3); the UI shows a room temperature for the backstop only when `room_air_known` is true. | §2.10, §7.2 |
| U63 | **Wording rules (review #3 F8):** "Calling" only for a confirmed terminal; "All outputs off" only when every terminal is confirmed off; "Frost backstop still armed" only when it is `armed`; `unknown` (device) and `offline` (HA) never read as armed or off; safe mode and E-codes say "thermostat calls stopped" plus the backstop line. | §2.11 |
| U64 | **The backstop never runs on the hold-up cell:** after 24 V loss it shows `no_power`, never `armed`. | §2.4, §2.10 |
| U65 | **New backstop reason `blocked{pct_invalid}`** "Frost backstop blocked: relay check not passed" (after 1 s; A64 `blocked` after 60 s). | §2.10 |
| U66 | **A64:** `implausible` is above 7 °C **for 2 min**; `selftest` also covers an injection left on outside a test. Updates U51. | §5.4 |

**Other documents that need a matching change** (not edited here):

- **ux-direction.md (v11.1):** U67–U72; UX v9 already assumes them except
  the A61 `cool` limits (45 min / 6 h) and U72.
- **requirements.md (v11.1, optional):** "open-load detection on W1 and G
  at idle; Y1 at commissioning" (pa v6.1 §9.1).
- **power-architecture.md (v11.1):** none.

Earlier (v11):

- **ux-direction.md:** U55–U66; in particular the 30 % / 25 % cap (U59),
  A68 warning (U60), A60 7 °C / 45 °F (U61), the F8 wording rules (U63) and
  E27 (U58).
- **power-architecture.md:** §5.10 row 5's "Allowed after: G-only if the PCT
  is healthy" should read "the block is G only; W1, Y1 and the backstop are
  allowed" (F8; firmware already reads it that way, §5.3); `KICK_BUSY` as a
  readable bit (Q-K1, HD-18); a clear address for `V_KS_FAULT` (Q-K2,
  HD-19); confirm `F_EXT_ENERGISED` and M16 are disjoint (Q-K3).
- **bench-plan.md:** none required (v7 already has the FX-WS fixture); the
  reconnect and trip-while-offline checks of the §9.3 Home Assistant row
  could be added to it.
- **requirements.md:** none (requirements already state ≤ 4.5 VA RMS over
  10 s with ≤ 6.7 VA peaks and the ≤ 80 ms late bound).
- **architecture.md:** none found.
