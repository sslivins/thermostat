# Architecture (draft v2)

Status: **proposal by hw-lead for Gate 1 delta review. Bench-only baseline:
no physical work is authorised.** Inputs: [requirements](requirements.md),
[power-stealing study v2](power-stealing-study.md) and
[bench plan](bench-plan.md) (hw-electronics), [control spec](control-spec.md)
(hw-firmware) and [UX direction v1](ux-direction.md) (hw-ux). Nothing has been
built or measured. Numbers keep the study's tags. Where this summary and a
discipline document differ, the discipline document governs and the
difference is a defect to report.

## Block diagram

```
          ┌─────────────────────────── thermostat ───────────────────────────┐
 Rh ──────┤ PTC/fuse + TVS ─► master series cut-off                          │
          │   ├─► MOSFET AC switch W1 ──► W1  heat / heat demand              │
          │   ├─► MOSFET AC switch Y1 ──► Y1  cool / cool demand              │
          │   ├─► MOSFET AC switch G  ──► G   fan (optional)                  │
          │   │   ▲ hardware enable chain: ARM latch, W1/Y1 mutual exclusion, │
          │   │     ≥ 50 ms break-before-make, window watchdog, UVLO          │
          │   │   ▲ polarity-resolved read-back per channel                   │
          │   ▼                                                               │
          │ Y1 harvester: locked off by default, HW-limited ≤ 5 mA rms        │
 C  ──────┤ R–C path (C mode: installer link + setting, ≤ 2.4 VA)            │
          │      └─ exclusive source paths ─► 50 F supercap stack             │
          │                                     └─► buck-boost ≥ 600 mA ─► 3.3 V
          │                                   ┌─────────────────┐             │
          │  SHT4x on isolated tab ───────────┤  ESP32-S3       ├── 2.8–3.5" IPS touch
          │  proximity / ambient light ───────┤  Wi-Fi + BLE    │             │
          │  debug USB only via isolator ─────┤                 │             │
          │                                   └─────────────────┘             │
          └───────────────────────────────────────────────────────────────────┘
                    Wi-Fi ─► Home Assistant (MQTT)  BLE ◄─ Shelly BLU H&T (BTHome)
```

## Equipment profiles

| Profile | Site | Terminals | Thermostat responsibilities |
|---|---|---|---|
| Direct equipment | Mercer Island | Rh, W1, Y1, G (no C) | Furnace/condenser/fan calls; compressor min-off/min-run; furnace min-run; fan-only |
| Demand signal | Sun Peaks | Rh, C, W1, Y1 (no G) | Heat/cool demand to zone controller only; ECO-0600 manages heat pumps and boiler; radiant-tuned control; dew-point backstop |

Profile, terminals present, power mode and units are installer settings.
Fan UI and HA fan entities exist only when G is configured.

## Power

Two mutually exclusive source modes on one board; constraints are study §11.

**Feasibility (study v2):** Sun Peaks C mode is feasible with constraints.
Mercer Island steal mode is **not yet shown feasible**; it depends on
(a) MI Y1 being a contactor coil that passes idle-harvest bench tests, and
(b) either Stefan accepting a maximum continuous cooling-call duration the
store can carry, or experimental active Y1 harvest passing the bench and site
signoff. If either fails, the lead chooses a scope change with Stefan: add a
C wire, plug-in transformer, LiFePO4 cell (needs its own safety scope), or
reduced features during long cooling calls.

**Steal mode:**

1. Harvest locked off in hardware by default. W1/G never harvested. Y1 idle
   harvest only on a bench-qualified coil load with site signoff; credited at
   0.8 × worst measured delivered power. Hardware limit I_rms ≤ 5 mA,
   I_pk ≤ 8 mA (provisional).
2. Active Y1 harvest (≤ 100 µs hardware one-shot gap, ≥ 2 ms min-on, ≤ 5 µs
   gate pull-down) is experimental, bench-only, **no energy credit**.
3. Cooling without harvest runs on the store under an explicit owner policy
   (max duration, retained features, visible stop and recovery). From a full
   store: ≈ 11.4 h control-only, 5.5 h with BLE, 2.0 h with Wi-Fi/HA
   [calculated], requiring the custom low-power gate drive (bench item).
4. Store: 50 F-class supercap stack, ≤ 2.4 V/cell, per-cell hard OVP,
   balancing; ≈ 159 J usable band plus 37 J protected control reserve
   [calculated]. Joule admission for bursts, restart hysteresis, cold-start
   power path. **No lithium** unless a lithium scope is opened.
5. Regulator ≥ 600 mA at 3.0 V input (peak rail ≈ 1.35 W [estimate]).
6. Power manager sets features from measured harvest and store band. Worst
   heavy day ≈ 48 mW at the store [calculated], so features follow
   measurement, not a fixed budget. Wi-Fi backoff ≥ 5 min; BLE reacquisition
   ≤ 1 per 2 h; OTA only with store ≥ 80 %.

**C mode:** installer verification + hardware link + setting; voltage is
corroborative only. No probing, no boost, no automatic fallback between
modes. ≤ 100 mA rms / 2.4 VA input. Adopted only after study §9.4 checks
(installer-verified common, transformer VA, thermostats per transformer).

## Switching and protection

- Per channel: back-to-back MOSFETs with active pull-down, TVS; master series
  cut-off; Rh PTC/fuse coordinated (study §8.6). No triacs or latching relays.
- Hardware enable chain: ARM latch, W1/Y1 mutual exclusion, ≥ 50 ms
  break-before-make dead time, window watchdog fed only by a software-toggled
  GPIO, UVLO clears ARM, glitch-safe pins.
- Read-back polarity-resolved, ≥ 2 MΩ, full-cycle decisions. Mismatch opens
  the master and latches the channel. Read-back shows a call is active, not
  that equipment runs.
- No-call limit: ≤ 15 µA rms into any non-calling terminal, except qualified
  Y1 harvest [design limit, to confirm on bench].
- Debug/USB only through an isolator when 24 VAC is connected.
- Ratings re-checked for Sun Peaks zone-controller inputs once known.

## Sensing

- SHT4x-class temp/RH on a thermally isolated tab, away from harvester,
  regulators and backlight; firmware self-heating compensation (larger in C mode).
- Proximity / ambient light for wake and brightness.
- BLE: ESP32-S3 phase-tracked scan windows aligned to each sensor's advert
  period (≈ 1 mW per sensor [estimate]); continuous scan only in C mode;
  reacquisition rate-limited in steal mode. ESP32-H2 footprint deferred.
- Harvester and C-mode losses budgeted against the sensor tab (bench plan).

## Firmware (ESP32-S3, ESP-IDF + LVGL)

Behaviour is specified in [control-spec.md](control-spec.md). Summary:

- Local control loop; works without Wi-Fi/HA. Modes heat / cool / off, plus
  fan-only when G exists. No auto mode in v1 (open question).
- Direct profile: compressor min-off and min-run, furnace min-run, fan
  sequencing; every boot treated as "compressor just stopped". Demand
  profile: radiant minimum on/off times, no plant protection; hooks for
  predictive early shut-off later.
- Untrusted firmware state → all calls off (safe mode). Sensor/network/energy
  faults → keep controlling on the best valid sensor with a frost floor.
  Persistent, actionable faults on device and in HA.
- Home Assistant via MQTT discovery (recommended, pending broker at both
  sites); commands sent while offline are never replayed.
- Dew-point backstop for radiant cooling (configurable; not expected to fire at
  Sun Peaks because of the mixing valve).
- Stale-sensor fallback to the on-board sensor; source and staleness shown.
- Power manager as above. OTA with rollback; settings with corruption checks.
- Home Assistant: method open (ESPHome native API, MQTT discovery, or custom
  integration). Must tolerate the device sleeping and slow reconnects.

## UX (summary of ux-direction.md)

- Rectangular landscape 2.8" (320×240) to 3.5" (480×320) IPS touch; panel can
  hold the image while the MCU sleeps. Round panels rejected for power/pins.
- First touch on a dark screen only wakes. Room temperature is the largest
  number; setpoint is "Heat to 20°". Status says only what the thermostat is
  calling for ("Calling for heat", Not calling, Waiting with its own timer,
  Ending, Held with reason, Off, Unavailable, Output fault), never that
  equipment is running.
- Alerts persist across restarts until the condition clears; cold-room alert
  states it is not independent freeze protection.
- Fan one tap from home at Mercer Island; no fan controls anywhere at Sun
  Peaks. Radiant shows "Heating · slow system". Touch-only v1 plus a recessed
  reset button.

## Enclosure

- Wall plate with terminal block for Rh, Rc, C, W1, Y1, G and spares; body
  clips on. Vents and sensor tab placed so electronics don't heat the sensor;
  covers Nest marks (size open). FreeCAD; 3D-printed prototype first.

## Stages and gates

1. **Bench prototype** per [bench-plan.md](bench-plan.md): isolated bench
   24 VAC, named contactor-coil loads **and** an electronic high-impedance
   input substitute, pass/fail limits, stop conditions, required logs and
   waveforms, revision-matched. Operator: Stefan or a person he names (TBD).
   Needs Stefan's approval to buy parts and energise. No furnace connection.
2. **Furnace characterisation** at Mercer Island: needs Stefan's approval for
   that specific test.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation:** separate approval. Sun Peaks is additionally on hold
   until independent freeze protection and low-temperature alerting there is
   confirmed (the thermostat is not freeze protection).

## Unresolved (inputs needed)

Stefan decisions:
- Maximum continuous cooling-call duration on store energy, and features kept
  during it (study §4.4). Drives MI feasibility.
- Safe mode: all-off (spec default) or frost-only heat path.
- Bench operator.

Site facts:
- Nest Settings → Technical info → Power readings (idle/heat/cool/fan) and
  Nest model. Zero-risk data on this furnace's harvest.
- MI: furnace board model and W1/G/Y input type; does Y1 go direct to the
  contactor; contactor coil VA (not published); transformer(s) and VA.
- Sun Peaks: zone-controller model and input ratings; transformer VA and
  thermostats per transformer; existing freeze protection and alerting;
  whether zones may switch heat↔cool freely.
- MQTT broker at both sites.
- Dew-point backstop at Sun Peaks: without a measured supply temperature it
  may fire on days the mixing valve handles (control-spec open question).

Other:
- Part availability (supercap cells, TPS63900, TPSI3050, TPS3430, ALD810025).
- Screen size and remaining UX questions (ux-direction.md §7).
