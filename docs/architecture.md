# Architecture (draft v3.1)

Status: **proposal by hw-lead for Gate 1 delta review. Bench-only baseline:
no physical work is authorised.** Inputs: [requirements](requirements.md),
[power architecture](power-architecture.md) and [bench plan](bench-plan.md)
(hw-electronics), [control spec](control-spec.md) (hw-firmware) and
[UX direction](ux-direction.md) (hw-ux). Nothing has been built or measured.
Where this summary and a discipline document differ, the discipline document
governs and the difference is a defect to report.

**v3 change (Stefan, 2026-12-10):** power stealing is out of scope. The
thermostat runs only from 24 VAC R–C, either a real C wire or C created by a
companion **furnace adapter** board. The earlier power-stealing study is
superseded; see power-architecture §0 for why.

## Block diagram

```
 Thermostat (wall)                                         Furnace adapter (in furnace cabinet,
                                                           only when no C conductor exists)
          ┌──────────────────────────────────────────┐
 R  ──────┤ PTC + TVS + inrush ─► bridge ─► bulk     │      R ───────────── furnace R
 C  ──────┤   ├─► buck ≥ 800 mA @ 3.5 V ─► logic     │      C ───────────── furnace C
          │   ├─► PF comparator (V_bus < 15 V)        │      W1 ──────────── furnace W
          │   └─► TPS61094 + 12 F cell (hold-up,     │      YG ─► decoder ─┬► relay ► furnace G
          │        ride-through + orderly shutdown)  │       (polarity     └► 2 series
          │                                          │        half-wave)      contacts ► Y (condenser)
          │ R ─► master series cut-off               │      own W/Y interlock, fail-safe ≤ 60 ms,
          │   ├─► AC switch W1 ──► W1                │      FB1 feedback: R_SIG per polarity
          │   ├─► AC switch Y1 ──► Y1 (DIRECT) or    │
          │   │     YG line (ADAPTER: fan = − half,  │
          │   │     cool = full wave) + FB1 shunt    │
          │   └─► AC switch G  ──► G (DIRECT only)   │
          │  ▲ enable chain: ARM latch, W1/Y1        │
          │    exclusion, ≥ 50 ms break-before-make, │
          │    window watchdog, PF, HW hold timer    │
          │  ▲ polarity-resolved read-back, open-load│
          │    sense, MODE link read-back            │
          │                                          │
          │  SHT4x on isolated tab ─┐ ┌────────────┐ │
          │  proximity / ALS ───────┼─┤ ESP32-S3   ├─┼─ 2.8–3.5" IPS touch
          │  debug USB via isolator ┘ │ Wi-Fi + BLE│ │
          │                           └────────────┘ │
          └──────────────────────────────────────────┘
              Wi-Fi ─► Home Assistant (MQTT)   BLE ◄─ Shelly BLU H&T (BTHome)
```

## Equipment profiles and power paths

| Profile | Site | Terminals | Power path | Thermostat responsibilities |
|---|---|---|---|---|
| Direct equipment | Mercer Island | R, W1, Y1, G; no C conductor | **C via adapter** (or C direct if a spare conductor exists) | Furnace/condenser/fan calls; compressor min-off/min-run; furnace min-run; fan-only |
| Demand signal | Sun Peaks | R, C, W1, Y1; no G | **C direct** | Heat/cool demand to the zone controller only; ECO-0600 manages heat pumps and boiler; radiant-tuned control; dew-point backstop |

Profile, terminals present, power path (MODE link plus setting, which must
agree) and units are installer settings. Fan UI and HA fan entities exist
only when G is configured.

## Power (power-architecture §2–§4, §7)

- **24 VAC R–C only. No stealing, no harvest.** Input ≤ 2.5 VA and ≤ 150 mA rms
  including hold-up charging; headroom checked per site against transformer VA
  and other thermostats on it.
- Input stage: PTC, TVS ≥ 45 V stand-off, inrush resistor, bridge, 220 µF bulk,
  ≥ 60 V buck delivering ≥ 800 mA at 3.5 V.
- **Hold-up (Stefan, Q-C1):** TPS61094-class converter and one 12 F 2.7 V cell
  charged to 2.5 V at 50 mA; 10.6 J usable at end of life and 0 °C [calculated] against a
  ≥ 8.7 J requirement and 6.97 J needed (2.0 s ride-through plus 5.5 s orderly shutdown with one Wi-Fi
  alert publish) [calculated]. Independent 2.65 V over-voltage cut-off;
  charging stops at a measured 57 °C (resumes at 52 °C) via a series cell switch; capacitance health estimate; the cell is a
  service item.
- **Restart:** power return re-enables the hold-up converter in hardware
  (EN = VIN_OK ∨ RUN_HOLD), so the device always boots; firmware never drives EN.
- **24 VAC sense:** a dedicated V_AC sense blocks new calls below 18.7 VAC (release 19.2 VAC).
- **Power fail:** at V_bus < 15 V, Y turns off at once and Y_PF is set (PF does not clear ARM). Firmware turns all
  calls off at T_C_LOST = 1.0 s (Y → W1 → G), persists state and publishes one
  alert within a 5 s time-box. A hardware hold timer, independent of the MCU,
  clears ARM 1.2–2.0 s after PF. **No call outlasts 2.0 s after power fail at the thermostat; in adapter mode the furnace terminals may see it up to 60 ms longer.**
  Safe state on power loss is all-off in hardware with no stored energy
  needed.
- No RTC in Rev A: time from NTP; until time is known, the last setpoint holds
  and no scheduled changes run.

## Furnace adapter (power-architecture §6)

- Scheme 1: polarity half-wave on one conductor (YG). Idle = nothing, fan =
  negative half-wave, cool = full wave (fan always runs with cooling). Y
  without fan cannot be represented at either end.
- Active decoder with a 3-cycle filter, relay outputs suitable for coil and
  dry-circuit loads, Y through two series contacts, its own hardware W/Y
  interlock, fail-safe to all-off ≤ 60 ms on loss of signal.
- **FB1 feedback (adopted):** the adapter senses each output it drives and
  loads one polarity of YG through R_SIG; the thermostat measures per-polarity
  current to confirm each output and detect link loss within ≤ 3 cycles after the 50 ms pick time (line dropped within 200 ms). A self-test injects a test current at three levels per polarity while idle, at boot and daily (fault M20). It
  cannot see a welded G relay while idle or swapped adapter outputs, so the
  installer's fan-only / cool / heat observation check at commissioning is
  mandatory.
- Unsupported: heat-pump heating (O/B), multi-stage, multiple transformers,
  communicating equipment, furnaces with no accessible C terminal.
- Serial adapter link (scheme 5) deferred to v2. Installing the adapter in a
  furnace cabinet is a Gate 6 action by a qualified person, low voltage only.

## Switching and protection (power-architecture §5)

- Per channel: back-to-back MOSFET AC switch with active pull-down and TVS;
  split drive on Y1; a master series cut-off that conducts only while a
  channel is enabled. No triacs or latching relays; no fuse credit.
- Hardware enable chain: ARM latch, W1/Y1 exclusion (redundant package),
  ≥ 50 ms break-before-make, TPS3430 window watchdog fed only by the 1 s task,
  the hold timer clears ARM (PF only drops Y), TEST mode for proof tests at boot.
- Latch status is read through a shift-register chain with integrity bits;
  BLOCK latches clear only while ARM is off and Y_PF only while PF is released.
  M6/M7 are latched per channel and polarity (12 bits) for attribution.
- Polarity-resolved read-back, per-channel open-load sense, pre-close test,
  mismatch trips and per-channel BLOCK latches. The **fault matrix
  (power-architecture §5.5) is the single source**; control-spec §5 aligns to
  it.
- Blocking scope: an open or unresponsive channel blocks only that channel; a
  short on W1 or the Y code blocks everything (the shared master would
  re-energise it); a G-code short in adapter mode blocks only the YG line, and a
  direct G short blocks only G. **No frost heat after a master-switch short** (lead ruling):
  block all and alert.
- Single-fault overlap allowance: direct ≤ 25 ms, adapter ≤ 85 ms at the
  furnace terminals, once, then latched.
- No-call limit ≤ 8 µA rms into any non-calling terminal, including the
  adapter's outputs.
- Debug/USB only through an isolator when 24 VAC is connected.

## Sensing

- SHT4x-class temperature/RH on a thermally isolated tab away from the buck,
  hold-up and backlight; self-heating compensation (bench TH2).
- Proximity / ambient light for wake and brightness.
- BLE: Shelly BLU H&T via BTHome; scanning is limited only by self-heating and
  the input budget now, not energy. Freshness targets in control-spec §6.

## Firmware (ESP32-S3, ESP-IDF + LVGL)

Behaviour is specified in [control-spec.md](control-spec.md); scheduler and
BLE limits in control-spec §1 and §6. Summary:

- Local control loop; works without Wi-Fi/HA. Modes heat / cool / off, plus
  fan-only when G exists. No auto mode in v1 (open question).
- One shared state map (control-spec §2) used by firmware, screen and HA,
  including confirmed versus unconfirmed calls and Off with frost protection.
- Direct profile: compressor min-off and min-run, furnace min-run, fan
  sequencing; every boot applies the min-off timers. Demand profile: radiant
  minimum on/off times, no plant protection; hooks for predictive early
  shut-off later.
- Untrusted firmware state → safe mode, all calls off (frost included).
  Sensor/network faults → keep controlling on the best valid sensor with a
  frost floor.
- Home Assistant via **MQTT discovery (proposal; final once Stefan confirms a
  broker at both sites)**. Commands sent while offline are never replayed;
  "Reported" only after HA acknowledges.
- OTA with rollback: download any time; restart only when no channel is
  calling and no demand is pending.
- Dew-point backstop for radiant cooling (configurable; not expected to fire at
  Sun Peaks because of the mixing valve).

## UX (summary of ux-direction.md)

- Rectangular landscape 2.8" (320×240) to 3.5" (480×320) IPS touch; screen
  may be always-on within the thermal budget.
- Room temperature is the largest number; setpoint is "Heat to 20°". Status
  says only what the thermostat is calling for and whether the call is
  confirmed ("Calling for heat", "Heat call sent · can't confirm", Off with
  frost protection), never that equipment is running.
- Alerts persist across restarts until the condition clears; the cold-room
  alert states it is not independent freeze protection.
- Fan one tap from home at Mercer Island; no fan controls at Sun Peaks.
  Adapter commissioning-check screens. Touch-only v1 plus a recessed reset
  button.

## Enclosure

- Wall plate with terminal block for R, C, W1, Y1, G and spares; body clips
  on. Vents and sensor tab placed so electronics don't heat the sensor; hold-up
  cell placed away from the sensor and below 60 °C; covers Nest marks (size
  open). Adapter in its own small enclosure. FreeCAD; 3D-printed prototype
  first.

## Stages and gates

1. **Rev A bench prototype** (thermostat board plus adapter board) per
   [bench-plan.md](bench-plan.md): isolated bench 24 VAC through R–C, named
   coil loads and an electronic-input substitute, pass/fail limits and stop
   conditions. Operator: Stefan or a person he names (TBD). Needs Stefan's
   approval to buy parts and energise. No furnace connection.
2. **Site checks** at Mercer Island (furnace board, C terminal, transformer VA,
   spare conductor): needs Stefan's approval for that specific test.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation:** separate approval. Sun Peaks is additionally on hold
   until independent freeze protection and low-temperature alerting there is
   confirmed (the thermostat is not freeze protection).

## Unresolved (inputs needed)

Stefan decisions and site facts:
- MI: spare conductor in the thermostat cable (if present, C direct and no
  adapter); furnace model/board, its C terminal and input types; transformer
  VA; condenser contactor coil.
- Sun Peaks: zone-controller model and inputs; C from the same transformer as
  R; transformer VA and thermostats per transformer; existing freeze
  protection and alerting; whether zones may switch heat↔cool freely.
- MQTT broker at both sites; installing the HA acknowledgement package.
- Frost-protection defaults and whether guests may turn it off (UX Q18).
- Bench operator.
- Screen size and remaining UX questions (ux-direction.md §7).

Other:
- Gate 2 part choices and availability (buck, PTC, TVS, TPS61094, 12 F cell,
  TPSI3050, TPS3430, adapter relays, optos).
- Dew-point backstop at Sun Peaks may false-fire without a measured supply
  temperature (control-spec §4).
