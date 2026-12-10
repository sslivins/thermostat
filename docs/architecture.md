# Architecture (draft v0)

Status: **proposal by hw-lead, not yet reviewed.** Numbers marked *est.* are
estimates to be replaced by datasheet calculations and then bench measurements.

## Block diagram

```
          ┌──────────────────────── thermostat ─────────────────────────┐
 Rh ──────┤ protection (fuse/PTC, TVS)                                   │
          │      │                                                       │
          │      ├─► AC switch W1 ──► W1   (heat call)                   │
          │      ├─► AC switch Y1 ──► Y1   (cool call)                   │
          │      ├─► AC switch G  ──► G    (fan call)                    │
          │      │      ▲   hardware W/Y interlock, default-off          │
          │      ▼      │                                                │
          │  power-steal harvester ──► energy store ──► 3.3 V rail       │
          │  (off-state leak + on-state                │                 │
          │   brief interrupt/series drop)             ▼                 │
          │                                   ┌─────────────────┐        │
          │  temp/RH sensor (isolated tab) ───┤  ESP32-S3       ├── touch screen
          │  proximity/ambient light ─────────┤  Wi-Fi + BLE    │        │
          │  external HW watchdog ────────────┤                 │        │
          │                                   └─────────────────┘        │
          └──────────────────────────────────────────────────────────────┘
                     Wi-Fi ─► Home Assistant      BLE ◄─ Shelly BLU H&T
```

## Power stealing (the key risk)

With no C wire, the only return path is through the equipment loads: the
furnace control board inputs (W, G) and, through the furnace board, the
condenser contactor coil (Y). The harvester has two modes:

1. **Idle steal** (a call is off). Draw a small current through one call wire
   into its load. It must stay well below the level that the furnace input or
   contactor sees as a call. Modern furnace boards may sense W/G with a
   high-impedance input, so the safe current is board-specific and must be
   measured.
2. **Active steal** (a call is on, switch closed, no voltage across it).
   Harvest either from a small series voltage drop in the switch, or by
   opening the switch for a short window near the AC zero crossing. The window
   must be short enough that contactors and the furnace board ignore it.

Which wire to steal from, and the current limits, must be configurable and
characterised on this furnace. The Nest doing this without problems shows
it is possible here, not what its limits are.

### Budget (est., to be replaced by hw-electronics analysis)

| Item | Notes |
|---|---|
| Harvest, idle | tens of mW at most (est.) |
| ESP32-S3, Wi-Fi associated, light sleep | a few mW average with long DTIM (est.) |
| BLE scan ~60 s every 10 min | ~30 mW average on the ESP32 radio (est.), too high |
| Screen + backlight on | hundreds of mW (est.), only briefly after wake |

Implications:

- The screen is **off by default**, woken by proximity or touch, like the Nest.
- An **energy store** (Li-ion cell or supercapacitor) covers screen-on bursts,
  Wi-Fi reconnects and OTA updates. Lithium charging needs a specific safety
  review before it is chosen.
- BLE scanning on the ESP32 may not fit. Alternatives to evaluate:
  a low-power BLE coprocessor (for example an nRF52-class part) that scans and
  buffers BTHome adverts; or receiving sensor values from Home Assistant when
  it is up, with local BLE as fallback.
- OTA updates and screen-on time must check the energy store first.

## Switching

- One isolated, solid-state AC switch per call (W1, Y1, G), because active
  power stealing needs fast, controlled interruption. Candidate: back-to-back
  MOSFETs with isolated gate drive, or photoMOS. Mechanical relays rule out
  active stealing on that channel.
- Hardware interlock so W1 and Y1 can never both be on.
- All outputs default off on reset, brown-out and watchdog timeout.

## Sensing

- On-board temperature/humidity sensor (Sensirion SHT4x class) on a thermally
  isolated tab, away from the regulator, harvester and backlight, with
  firmware self-heating compensation.
- Proximity / ambient light sensor for screen wake and brightness.
- BTHome room sensors; user picks which sensors (or an average) control.

## Firmware (ESP32-S3, ESP-IDF + LVGL)

- Control loop runs locally: modes heat / cool / off / fan-only; deadband;
  compressor minimum off 5 min and minimum run; furnace minimum run; stale
  sensor fallback to the on-board sensor.
- Power manager: energy-store state gates screen, Wi-Fi activity, BLE and OTA.
- Home Assistant: climate entity plus sensors (method to decide: ESPHome
  native API, MQTT discovery, or a custom integration like hass-macon).
- OTA with rollback; settings persisted with corruption checks.

## Enclosure

- Wall plate with a terminal block for Rh, W1, Y1, G plus spare positions
  (Rc, C, W2, Y2, O/B) for Sun Peaks and future installs; main body clips on top.
- Vents and sensor tab placed so the electronics do not heat the sensor.
- FreeCAD, 3D-printed prototype first.

## Stages and gates

1. **Bench prototype.** Dev kit + switch/harvester board on a bench 24 VAC
   transformer with representative loads (a contactor and a relay coil).
   Measure harvest and the false-trigger thresholds. No furnace connection.
2. **Furnace characterisation.** Measure this furnace's W/G/Y inputs. Needs
   Stefan's approval for that specific test.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation** on the furnace: separate approval.

## Decisions requested from review

- Energy store: Li-ion vs supercapacitor.
- BLE: ESP32 radio vs coprocessor vs Home Assistant relay.
- Switch technology for active steal.
- Home Assistant integration method.
- Screen size/shape and always-on information (hw-ux).
