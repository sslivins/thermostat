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
   The device never assumes a C wire from a voltage reading alone. On loss of 24 VAC: Y off at once;
   W1 and G may stay driven through gaps up to 1.0 s; every thermostat-fed call de-energised ≤ 2.0 s
   after loss at the thermostat input while R is live (AC-present detector, enforced in hardware; an
   external low-limit feed is outside this; a hardware-only backup bound of ≤ 2.6 s applies if the
   AC-present detector itself fails). Guaranteed operation at ≥ 17.5 VAC at the thermostat (AC-fail thresholds sit below this with margin). The logic and radio ride through
   on a supercap hold-up (about 15 F; sized by power-architecture) that **guarantees** outputs off and the state-persist
   step with ≥ 25 % of starting energy in reserve at the worst corner (cold, end of life, low line,
   capacitance-estimate error). One HA last-gasp event is then **attempted** on the already-open
   session (best effort, never drawing on the reserve; HA detects the loss through availability
   timeout either way), ntfy only if energy remains (best effort), backlight off, then shut down in
   order. When AC
   returns, outputs re-sequence with compressor minimum-off counted from the latest plausible dropout
   (AC return, end of an outside Y1 feed, or recovery of trustworthy sense), never from the loss.
   v1 limits: no heat-pump heating (O/B), no multi-stage, single transformer only.
   Input power from R–C (Stefan, 2026-12-15, #12):
   - **Design draw: 2.0 VA continuous.** Firmware holds a running average (VA², about 30 s time
     constant) at or below 2.0 VA. When it is reached, it sheds load in this order: backlight onto the store, slower store
     charging, Wi-Fi power save, screen dim/off, then slower hold-up charging. HVAC outputs are never
     throttled. This is one universal figure, with no per-site setting: 6 thermostats on a 20 VA
     transformer at 0.8 × nameplate leave 4 VA for the zone controller itself.
   - **Hard ceiling (hardware): ≤ 3.25 VA in any 200 ms window from 1 s after power-up; ≤ 17 VA in the
     first second.** Bursts above 2.0 VA are carried by the store and paid back under the average.
   - Consequences accepted: a continuous screen session may dim a little short of 15 min, and a full store
     recharge after an outage can take up to a few hours. The hold-up
     cell is ready in about 20 min. After an outage each unit waits a random 0–60 s before it starts
     charging the store.
   - Radio transmit power and rate are also capped in the radio stack as defence in depth. No relay
     coils are fed from the thermostat, so the call state does not change input power.
8. Status shown on the device and in Home Assistant describes what the
   thermostat is **calling for**, not whether equipment is running, which it
   usually cannot observe.
9. **Frost protection:** default 5 °C (Stefan, 2026-12-10). It calls for heat
   in every mode, including Off, while heat is permitted. Only an admin can
   change or disable it; guests cannot (Stefan, 2026-12-10). It works only
   while the thermostat is powered and running; freeze protection for a dead
   thermostat comes from the external low-limit (Safety, Freeze resilience).
10. **Output switching: solid-state** (Stefan, 2026-12-10: no wear-out; this
   was the intent of his earlier "high quality" comment). One isolated
   solid-state AC switch per output (W1, Y1, G), back-to-back MOSFETs with an
   isolated gate driver, plus a solid-state R-feed master switch, rated for a 24 VAC inductive load up to 1 A
   continuous with inrush. No relays. Supported loads: relay/contactor/valve coils and electronic
   inputs up to 47 kΩ with pickup ≥ 3.6 V peak (power-architecture envelope E1–E3); higher-impedance
   electronic inputs need an installer bleed resistor. A terminal is reported off only when its
   reading is below any supported load's pickup with margin.
   Detecting voltage fed onto a wire from **outside** the thermostat (another controller, a low-limit,
   a damaged cable) is best effort: some outside feeds can actuate a supported input while reading
   off. The guarantee is that the thermostat never energises opposing calls through its own switches
   (hardware lockout and master switch). Each load terminal has voltage sense for
   the commissioning wiring check and for stuck-on / stuck-off detection.
   Open-wire detection at idle: per terminal as stated in power-architecture
   (terminal sense); where a terminal cannot be checked at idle, by the
   commissioning test and the "call not effective" alert. Terminal status
   keeps intent (what was commanded), voltage evidence (what was measured) and
   inferred source separate; a terminal is reported confirmed off only on
   qualified sense, never from AC loss alone.

## Safety and protection

Conventional thermostat practice (lead ruling, Gate 1 rescope 2026-12-10):
the thermostat makes calls; the equipment keeps its own safety controls.

- **Heat/cool interlock:** a hardware lockout in the drive logic prevents
  driving W1 and Y1 together: if both drives are asserted (firmware bug, hang,
  stuck or shorted MCU pin), both outputs stay off (Stefan, 2026-12-10).
  Firmware enforces the same rule. A shorted
  output switch is a single fault that the lockout cannot prevent; it is
  detected by terminal sense within about 1 s, alarmed (device, HA, ntfy), and
  firmware or the watchdog opens the **required** R-feed master switch, a
  solid-state series switch that de-energises all outputs. Worst single-fault
  W1 + Y1 overlap is about 1 s. A stuck G (fan) is alarmed but does not open
  the master. A W1 stuck on when heat is wanted keeps heating, cycled by the
  master with the W1 timers.
- Direct-equipment profile: compressor minimum off and minimum run time in
  firmware. Demand-signal profile: no plant protection (owned upstream).
- Outputs go to a defined off state on reset, brown-out, loss of 24 VAC or
  firmware hang (the hardware watchdog resets the MCU and de-energises all
  outputs; the screen never keeps showing a stale call).
- No-call limit: at most 8 µA rms into any terminal that is not being called.
- The thermostat never passes current through an equipment input to power
  itself (no power stealing).
- The furnace (high-limit), the condenser and the Sun Peaks plant keep their
  own safety controls; the thermostat only makes calls.
- **Freeze resilience (Stefan, 2026-12-10).** Mercer Island rarely freezes.
  Sun Peaks has 5 zones, 5 thermostats and no manual way to heat a zone without
  one, so a failed thermostat leaves a zone unheated. Design to avoid that:
  - **External mechanical low-limit** at every site: a line-independent
    bimetal low-limit thermostat that senses the zone it protects and is wired
    across R–W **at the furnace or zone controller** on its own cable (not
    through the thermostat), so a dead thermostat, a hung MCU or a cut
    thermostat cable cannot defeat it (lead default; mounting per site
    pending Stefan). Its set point sits below the
    firmware frost floor. It is outside the device and not self-tested; the
    device may show W1 activity it did not call (terminal sense) as
    information only; outside W voltage identifies neither the low-limit nor
    actual heat.
    **Limits (stated, accepted):** the low-limit covers thermostat failure,
    removal and a cut thermostat cable. It does **not** cover loss of the
    shared equipment 24 V (transformer, fuse, or a short that takes it out),
    nor equipment failure. Those are covered only by independent alerts and a
    named responder.
  - **Independent monitoring:** the Home Assistant integration alerts when any
    thermostat is offline longer than a set time, or when an independent room
    sensor (e.g. Shelly BLU) reads below the cold threshold.
    Alerts are delivered by an app or external push service: Home Assistant
    notifications (companion app) and/or ntfy (Stefan, 2026-12-10). The device
    can also push its own alerts straight to a configured ntfy topic, so cold
    and fault alerts still arrive when Home Assistant is down. Offline
    detection needs an outside observer (HA, or a ntfy-side heartbeat check).
  - **Field recovery:** installation docs describe the low-limit and a manual
    heat override at the zone controller (a labelled R–W switch) and recommend
    one spare thermostat at multi-zone sites. Each site names a responder who
    receives the independent alerts and can attend.
  - **Room-air envelope:** the 5 °C frost floor is provisional until bench TH3
    measures the enclosure offset, sensor error and gradients, and the floor is
    verified after trim.
  - **Install hold (every site):** installation waits until the room-air
    envelope is verified, the mechanical low-limit is fitted on the same R,
    wired at the equipment and tested, the site's R and C are confirmed to come from the same
    transformer with VA headroom for all thermostats on it, the manual R–W
    override exists, and offline/cold alerts are proven to arrive through an
    observer independent of the thermostat (a dead thermostat cannot send
    ntfy). Offline means unknown, not unpowered. Field qualification of the
    low-limit (exact part, contact minimum load at the equipment input,
    tolerance, hysteresis, coldest-point placement, threshold ordering below
    the thermostat floor with sensor and mounting error, same-transformer
    wiring, behaviour with a concurrent external W and cooling call per
    equipment profile, and a thermostat-removed / cable-open demonstration)
    is part of the hold; setup confirmation on the device or bench tests
    alone do not lift it.

## Site facts

- **Mercer Island:** v1 assumes a C wire is present; Stefan provides it (spare conductor or an adapter)
  (Stefan, 2026-12-15).
- **Sun Peaks:** the 5 zone thermostats are wired R, C, W1, Y1 to a **Caleffi ZSR106** (Z-one ZSR series,
  6-zone pump switching relay) (Stefan, 2026-12-15, from the Caleffi product sheet):
  - Supply 120 VAC 50/60 Hz; **built-in 24 VAC transformer: 20 VA (6-zone)**, the figure we design to (Stefan, 2026-12-15).
    Some Caleffi documents say 40 VA; we ignore that. The transformer is shared by every thermostat on it and the ZSR's own zone relays.
  - **Automatic resettable fuse on the 24 V circuit:** an overload or a wiring fault trips heat for every
    zone at once, not just one.
  - Thermostat terminals R, W, C (also labelled T, T, COM); 2-, 3- and 4-wire thermostats.
  - Zone priority with a 1-hour time-out; expandable by a 3-wire link between controls.
  - Rated to 43 °C ambient, 90 % RH non-condensing.
  - At 0.8 × nameplate the design limit is **16 VA**. At the 2.0 VA design draw, 6 thermostats use 12 VA,
    leaving 4 VA for the ZSR's own relay coils and logic (not published; to be measured).

## Open

- Furnace model and control board (W/Y/G input type and impedance).
- Heat pump / condenser contactor coil rating.
- Sun Peaks: the ZSR106's own 24 V draw (relay coils with all zones calling, plus its logic), to confirm
  it fits the 4 VA left by the 2.0 VA design draw; a photo of the ZSR106 thermostat terminals to confirm the Nests use C;
  existing freeze protection and alerting there.
- Screen size (square); always-on information vs wake on approach.
- Bench testing by Stefan; instrument list to be agreed before Gate 5.
- Repo is public; permanent product name to be chosen later.

## Out of scope: line voltage

- The thermostat supports 24 VAC systems only. No line-voltage (120/240 V) support is designed:
  no line-voltage switching, no pilot-relay integration and no two-gang faceplate requirement.
  Installers with line-voltage equipment may add their own listed 24 VAC pilot relay, but that
  setup is not designed, documented or tested by this project.
