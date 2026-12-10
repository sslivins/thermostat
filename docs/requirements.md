# Requirements

Confirmed with Stefan on 2026-12-10 unless marked otherwise.

## Site and equipment (first install: Mercer Island)

| Item | Value |
|---|---|
| Heating | Gas furnace (stages: **unconfirmed**, assume single stage) |
| Cooling | Heat pump used for cooling only; no heat-pump heating, no dual fuel |
| Heat and cool together | Never |
| Wires at thermostat | `Rh` (24 VAC), `W1` (heat), `Y1` (cool), `G` (fan) |
| C wire | **None.** Design for power stealing. |
| Transformer | Single R wire, so assume one furnace transformer powering all calls (**unconfirmed**) |
| Existing Nest | Power-steals on these wires with no clicking or battery problems reported |

A later install at Sun Peaks is planned. Wires there (Stefan, 2026-12-10):
`Rh`, `C`, `W1`, `Y1` — **C present, no G**. So the design must also run
from a C wire (no power stealing needed there) and hide fan-only mode when no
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
4. Small capacitive touch screen.
5. Home Assistant integration: setpoints, mode, fan, temperatures, humidity,
   equipment state, faults.
6. Must keep controlling the house without Wi-Fi or Home Assistant.
7. Power: one board supports both **steal mode** (no C wire, Mercer Island)
   and **C-wire mode** (Sun Peaks). C-wire mode is set by the installer; the
   device never assumes a C wire from a voltage reading alone.
8. Status shown on the device and in Home Assistant describes what the
   thermostat is **calling for**, not whether equipment is running, which it
   usually cannot observe.

## Safety and protection (initial, to be refined in review)

- Heat and cool calls must be mutually exclusive in hardware, not just firmware.
- Direct-equipment profile: compressor minimum off and minimum run time.
  Demand-signal profile: no plant protection (owned upstream).
- Outputs go to a defined safe state on reset, brown-out or firmware hang.
- Power stealing must not false-trigger any input (contactor coil or
  electronic input) or cause audible chatter. Harvest from a wire stays
  disabled until that wire's load is characterised.
- The furnace and the Sun Peaks plant keep their own safety controls; the
  thermostat only makes calls.
- **The thermostat is not freeze protection.** "All calls off" is the safe
  response when its control is untrustworthy, so unoccupied cold sites need
  independent freeze protection and low-temperature alerting. Until that is
  confirmed for Sun Peaks, Sun Peaks installation is on hold. The thermostat
  adds its own persistent cold-room alert as a supplement.

## Open

- Furnace model and control board (W/Y/G input type and impedance).
- Heat pump / condenser contactor coil rating.
- Sun Peaks zone-controller model and input ratings; existing freeze
  protection and alerting there.
- Screen size and shape; always-on information vs wake on approach.
- Repo is public; permanent product name to be chosen later.
