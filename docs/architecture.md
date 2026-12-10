# Architecture (draft v1)

Status: **proposal by hw-lead for Gate 1 review.** Inputs:
[requirements](requirements.md), [power-stealing study](power-stealing-study.md)
(hw-electronics) and [UX direction](ux-direction.md) (hw-ux). Nothing has been
built or measured. Numbers come from the study and keep its tags
([datasheet], [calculated], [estimate], [assumption]).

## Block diagram

```
          ┌─────────────────────────── thermostat ───────────────────────────┐
 Rh ──────┤ fuse/PTC + TVS                                                    │
          │   │                                                               │
          │   ├─► MOSFET AC switch W1 ──► W1  heat / heat demand              │
          │   ├─► MOSFET AC switch Y1 ──► Y1  cool / cool demand  (steal src) │
          │   ├─► MOSFET AC switch G  ──► G   fan (optional)                  │
          │   │     ▲ charge-pump drive: off unless MCU clock present         │
          │   │     ▲ single steered clock = W1/Y1 hardware interlock         │
          │   │     ▲ HW watchdog gates all drive; state read-back per channel│
          │   ▼                                                               │
          │ steal harvester (Y1 idle + Y1 active chop, HW current limit)      │
 C  ──────┤ R–C bridge (C-wire mode) ──ideal-diode OR──► supercap ~10 F/5 V  │
          │                                        └─► buck-boost ─► 3.3 V    │
          │                                   ┌─────────────────┐             │
          │  SHT4x on isolated tab ───────────┤  ESP32-S3       ├── 2.8–3.5" IPS touch
          │  proximity / ambient light ───────┤  Wi-Fi + BLE    │             │
          │  (DNP footprint: ESP32-H2) ───────┤                 │             │
          │                                   └─────────────────┘             │
          └───────────────────────────────────────────────────────────────────┘
                    Wi-Fi ─► Home Assistant         BLE ◄─ Shelly BLU H&T (BTHome)
```

## Equipment profiles

| Profile | Site | Terminals | Thermostat responsibilities |
|---|---|---|---|
| Direct equipment | Mercer Island | Rh, W1, Y1, G (no C) | Furnace/condenser/fan calls; compressor min-off/min-run; furnace min-run; fan-only |
| Demand signal | Sun Peaks | Rh, C, W1, Y1 (no G) | Heat/cool demand to zone controller only; ECO-0600 manages heat pumps and boiler; radiant-tuned control; dew-point backstop |

Profile, terminals present, power mode and units are installer settings.
Fan UI and HA fan entities exist only when G is configured.

## Power

Two modes on the same board.

**Steal mode** (no C wire), study verdict *feasible with constraints*:

1. Steal-mode average load ≤ 50 mW [design target]; estimated load 17–29 mW
   [calculated/estimate]. A power manager enforces it from store voltage and
   measured harvest.
2. Harvest from Y1 only by default: idle steal through the contactor coil in
   idle/heat/fan states; active chopping on Y1 during cooling. W1 and G steal
   disabled until measured on the real furnace. Steal current limited in
   hardware.
3. Chopping is timed from the bridge-capacitor voltage, not zero crossing; no
   series-drop stealing.
4. **Unproven:** active stealing during cooling. Fallback if bench or furnace
   rules it out: reduced-power mode during cooling calls (Wi-Fi and screen
   sleep, control continues on store energy).
5. Energy store: two-cell balanced supercapacitor ≈ 10 F / 5 V with a hard
   voltage limit and buck-boost to 3.3 V. **No lithium cell** (avoids lithium
   charging safety scope).
6. Screen off by default, bursts gated on store energy. Wi-Fi auto light-sleep,
   DTIM ≥ 3, reduced TX power, reconnect backoff ≥ 5 min. OTA only with store
   ≥ 80 % (or C mode), chunked with pauses.

**C-wire mode** (Sun Peaks): separate R–C bridge OR-ed with the harvester.
Enabled by installer setting **and** a stepped load test (a call wire on the C
terminal also reads 24 VAC). Allows longer/always-on screen, continuous BLE and
unrestricted OTA within ≤ 2 W [assumption: transformer headroom].

## Switching and protection

- Per channel: back-to-back N-MOSFETs, ≥ 100 V, ≥ 2 A, TVS; charge-pump gate
  drive that needs a running MCU clock (fails off). No triacs, latching relays
  or photovoltaic/photoMOS drive in steal mode.
- W1/Y1 interlock in hardware via one steered drive clock.
- Default off on reset, brown-out, firmware hang, watchdog timeout.
- Switch-state read-back on every channel.
- Ratings re-checked for Sun Peaks zone-controller inputs once known.

## Sensing

- SHT4x-class temp/RH on a thermally isolated tab, away from harvester,
  regulators and backlight; firmware self-heating compensation (larger in C mode).
- Proximity / ambient light for wake and brightness.
- BLE: ESP32-S3 phase-tracked scan windows aligned to each sensor's advert
  period (≈ 1 mW per sensor [estimate]); continuous scan only in C mode or
  during acquisition. DNP ESP32-H2 footprint reserved as fallback (review
  decision).

## Firmware (ESP32-S3, ESP-IDF + LVGL)

- Local control loop; works without Wi-Fi/HA. Modes heat / cool / off, plus
  fan-only when G exists. No auto mode in v1 (open question).
- Direct profile: compressor min-off 5 min and min-run, furnace min-run, fan
  handling. Demand profile: long-cycle radiant tuning; structure allows
  predictive early shut-off later.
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
  number; setpoint is "Heat to 20°"; equipment state uses fixed words including
  **Waiting** (timer countdown) and **Paused** (reason).
- Fan one tap from home (hidden without G). Radiant shows "Heating · slow
  system". Touch-only v1 plus a recessed reset button.

## Enclosure

- Wall plate with terminal block for Rh, Rc, C, W1, Y1, G and spares; body
  clips on. Vents and sensor tab placed so electronics don't heat the sensor;
  covers Nest marks (size open). FreeCAD; 3D-printed prototype first.

## Stages and gates

1. **Bench prototype.** Dev kit + switch/harvester board on a bench 24 VAC
   transformer with a representative contactor and relay coil. Measure harvest,
   false-trigger thresholds, chopping on Y1. No furnace connection.
2. **Furnace characterisation** at Mercer Island: needs Stefan's approval for
   that specific test.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation:** separate approval. Sun Peaks is additionally on hold
   until independent freeze protection and low-temperature alerting there is
   confirmed (the thermostat is not freeze protection).

## Unresolved (inputs needed)

- Nest Settings → Technical info → Power readings (idle/heat/cool/fan) and
  Nest model, from Stefan. Zero-risk data on this furnace's harvest.
- Transformer VA (both sites); single transformer at Mercer Island?
- Furnace board model and W1/G/Y input type; does Y1 go direct to contactor?
- Contactor coil VA/pull-in/drop-out (4–10 VA unsourced).
- Sun Peaks zone-controller input ratings.
- Home Assistant integration method.
- Screen size; UX open questions (ux-direction.md §7).
