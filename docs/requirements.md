# Requirements

Confirmed with Stefan on 2026-12-10 unless marked otherwise.

## Site and equipment (first install: Mercer Island)

| Item | Value |
|---|---|
| Heating | Gas furnace (stages: **unconfirmed**, assume single stage) |
| Cooling | Heat pump used for cooling only; no heat-pump heating, no dual fuel |
| Heat and cool together | Never |
| Wires at thermostat | `Rh` (24 VAC), `W1` (heat), `Y1` (cool), `G` (fan) |
| C wire | **Assume a spare conductor gives C direct** (Stefan, 2026-12-10; to be confirmed on site). Houses without a C conductor need the furnace adapter, which is v2 (see Functional 7). |
| Transformer | Single R wire, so assume one furnace transformer powering all calls (**unconfirmed**) |
| Existing Nest | Power-steals on these wires with no clicking or battery problems reported (not a design target; see Functional 7) |

A later install at Sun Peaks is planned. Wires there (Stefan, 2026-12-10):
`Rh`, `C`, `W1`, `Y1` — **C present, no G**. So the design must also run
from a C wire and hide fan-only mode when no
G wire is configured. Sun Peaks is **radiant** (no fan). Radiant needs a
slower control strategy (long cycles, anticipation) and, for radiant cooling,
dew-point protection using humidity. The design must keep equipment type,
terminals and units (°C/°F) configurable.

Sun Peaks detail (Stefan, 2026-12-10): each thermostat's W1/Y1 is only a
**demand signal** to a zone controller that runs that zone's pump. The pumps
draw from a buffer tank; the ECO-0600 controller keeps the tank at setpoint by
staging one heat pump, then two, then (heating only) an electric boiler. So
there the thermostat does not protect equipment directly; Y1 is radiant
cooling demand. Equipment profiles needed: *direct equipment* (Mercer Island:
furnace, condenser, fan, with compressor timers) and *demand signal to a zone
controller* (Sun Peaks). Predictive early shut-off for slow radiant zones is
wanted later, not in v1, but the control architecture must allow for it.

Condensation at Sun Peaks is already handled upstream: a mixing valve keeps
supply water above the dew point using main-floor humidity. The thermostat
still includes its own dew-point protection (configurable, for other radiant
sites) as a backstop; at Sun Peaks it is not expected to trigger.

## Functional

1. Heat, cool, off and **fan-only** modes. Fan-only is used often and must be kept.
2. Control from the built-in sensor and/or Bluetooth room sensors.
3. Bluetooth sensors: off-the-shelf, BTHome format, first target Shelly BLU H&T
   (advertises about once a minute). Reading them every ~10 minutes is acceptable.
4. **Square** capacitive touch screen; all interaction by touch, no rotating
   ring or dial (Stefan, 2026-12-10).
5. Home Assistant integration through a **custom integration (HACS) that talks
   to the thermostat directly over the LAN with local push (WebSocket)**, the
   same pattern as hass-macon for the Arctic controller. No MQTT broker is
   required (Stefan, 2026-12-10). Exposes setpoints, mode, fan, temperatures,
   humidity, equipment state and faults.
6. Must keep controlling the house without Wi-Fi or Home Assistant.
7. Power: **24 VAC C wire only; no power stealing** (Stefan, 2026-12-10, superseding the earlier steal-mode
   requirement, because stealing is unreliable on modern electronic furnace boards and the design is open source
   for many houses). **v1 requires a real C conductor** (Sun Peaks, Mercer Island via a spare conductor, or any
   house with one). The **furnace adapter** (a companion board that creates C from a 4-wire R/W/Y/G run, like the
   ecobee PEK or Nest Power Connector) **moves to v2** (Stefan, 2026-12-10). v1 must not preclude it (keep spare
   connector pins), but v1 documents and boards carry no adapter design.
   The device never assumes a C wire from a voltage reading alone. On loss of 24 VAC: Y off at once, all load
   terminals de-energised within 2.0 s of 24 VAC loss at the thermostat input (ride-through
   window, enforced in hardware; relay coils run only from AC, so relay calls ride through only while the
   input bulk holds, about 76 ms at full load, and longer gaps drop every relay and re-sequence when AC
   returns; the logic and display ride through on the hold-up), then an orderly shutdown with one alert publish, powered by a small supercap
   hold-up (Stefan, 2026-12-10). The hold-up never keeps a call on beyond that window.
   v1 limits: no heat-pump heating (O/B), no multi-stage, single transformer only.
   Input power from R–C: at most **4.5 VA RMS over any 10 s window, with peaks ≤ 6.7 VA for ≤ 200 ms**
   (hold-up charging plus coils plus display; provisional until bench P1), and about
   3.5 VA in normal use through a firmware charge governor (lead ruling on power-architecture v5). Each site
   must check its transformer VA against all thermostats on it (Sun Peaks: 5 units).
8. Status shown on the device and in Home Assistant describes what the
   thermostat is **calling for**, not whether equipment is running, which it
   usually cannot observe.
9. **Frost protection:** default 5 °C (Stefan, 2026-12-10). It calls for heat
   in every mode, including Off, while heat is permitted. Only an admin can
   change or disable it; guests cannot (Stefan, 2026-12-10). Turning frost protection off in settings
   affects only the firmware frost call; the hardware frost backstop can be disabled only by an installer
   jumper inside the device.
10. **Output switching: relays** (Stefan, 2026-12-10: quality and long life over
   silence; the click is acceptable). Sealed PCB relays from a major
   manufacturer. Electrical life at the real 24 VAC inductive load (with contact protection): **target
   1,000,000 operations**; **minimum, backed by a published curve, 300,000 operations at 1 A inductive**
   (about 17 years at an average of 2 cycles per hour on the shared call relay). No surveyed datasheet
   states life at 24 VAC, so Gate 2 asks the maker for 24 VAC inductive data before the BOM is frozen.
   Relay parts are candidates until the maker enquiry and a bench life test at the real load (R13,
   ≥ 300k cycles) pass. The heat/cool steering relay is force-guided (EN 61810-3 type A). Firmware counts operations per relay. Stuck or welded
   contacts must be detected by read-back. Open-wire detection: W1 and G at idle; Y1 only by the
   commissioning cooling test and the 'cooling call not cooling the room' alert.

## Safety and protection (initial, to be refined in review)

- Heat and cool calls must be mutually exclusive in hardware, not just firmware.
- Direct-equipment profile: compressor minimum off and minimum run time.
  Demand-signal profile: no plant protection (owned upstream).
- Outputs go to a defined safe state on reset, brown-out or firmware hang.
- No-call limit: at most 8 µA rms into any terminal that is not being called.
- For any single fault in power-architecture §5.11 (lead ruling on v6): no
  simultaneous heat and cool at the terminals; an unrequested terminal is
  energised for ≤ 60 ms, once, then latched off; a requested terminal is
  de-energised ≤ 80 ms late, once, then latched off. Faults outside that model
  (external bridges, a broken force guide, double faults) are detected where
  possible but not bounded.
- The thermostat never passes current through an equipment input to power
  itself (no power stealing).
- The furnace and the Sun Peaks plant keep their own safety controls; the
  thermostat only makes calls.
- **Freeze resilience (Stefan, 2026-12-10).** Mercer Island rarely freezes.
  Sun Peaks has 5 zones, 5 thermostats and no manual way to heat a zone without
  one, so a failed thermostat leaves a zone unheated. Design to avoid that:
  - **Independent frost backstop** in each thermostat: a hardware circuit with
    its own temperature sensor that calls W1 when the room falls below about
    3 °C and releases above about 5 °C (set so the 5 °C firmware frost default
    sits above the backstop's worst-case on-threshold + 1 °C; lead ruling Q-F8). It works with the MCU, firmware, display
    or Wi-Fi dead or hung, never closes Y, and goes through the hardware
    heat/cool interlock. It cannot survive loss of 24 VAC or a failed W1 path.
    A detected W1 short still blocks it.
  - **Independent monitoring:** the Home Assistant integration alerts when any
    thermostat is offline longer than a set time, or when an independent room
    sensor (e.g. Shelly BLU) reads below the cold threshold.
    Alerts are delivered by an app or external push service: Home Assistant
    notifications (companion app) and/or ntfy (Stefan, 2026-12-10). The device
    can also push its own alerts straight to a configured ntfy topic, so cold
    and backstop alerts still arrive when Home Assistant is down. Offline
    detection needs an outside observer (HA, or a ntfy-side heartbeat check).
  - **Field recovery:** installation docs describe a manual heat override at
    the zone controller (a labelled R–W switch) and recommend one spare
    thermostat at multi-zone sites.
  - **Room-air envelope:** the backstop thresholds and the 5 °C frost floor are
    provisional until bench TH3 measures the enclosure offset, sensor error and
    gradients and a room-air envelope (backstop on/off and its separation below
    the firmware floor) is frozen and verified after trim.
  - **Install hold (every site):** installation waits until the backstop passes
    its bench tests, the room-air envelope is verified, the site's R and C are
    confirmed to come from the same transformer with VA headroom for all
    thermostats on it, the manual R–W override exists, and offline/cold alerts
    are proven to arrive through an observer independent of the thermostat
    (a dead thermostat cannot send ntfy). Offline means unknown, not unpowered.
    Monitoring and a manual switch supplement the backstop; they do not replace it.

## Open

- Furnace model and control board (W/Y/G input type and impedance); confirm the spare conductor at Mercer Island.
- Heat pump / condenser contactor coil rating.
- Sun Peaks zone-controller model and input ratings; existing freeze
  protection and alerting there.
- Screen size (square); always-on information vs wake on approach.
- Bench testing by Stefan; instrument list to be agreed before Gate 5.
- Repo is public; permanent product name to be chosen later.

## Out of scope: line voltage

- The thermostat supports 24 VAC systems only. No line-voltage (120/240 V) support is designed:
  no line-voltage switching, no pilot-relay integration and no two-gang faceplate requirement.
  Installers with line-voltage equipment may add their own listed 24 VAC pilot relay, but that
  setup is not designed, documented or tested by this project.
