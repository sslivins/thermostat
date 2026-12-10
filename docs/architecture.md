# Architecture (draft v3.2)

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

**v3.2 (delta review #2 rework):** aligned to power-architecture v4.3 (AC_FAIL
detector and GAP latch, 1.674 s worst-case de-energise, watchdog pulse
contract, interlock arbiter, one 50 ms dead time, ≤ 30 ms overlap limit, Y fed
through the adapter's G contact, 15 F cell). Line-voltage equipment is out of
scope (Stefan, 2026-12-10).

## Block diagram

```
 Thermostat (wall)                                         Furnace adapter (in furnace cabinet,
                                                           only when no C conductor exists)
          ┌──────────────────────────────────────────┐
 R  ──────┤ PTC + TVS + inrush ─► bridge ─► bulk     │      R ───────────── furnace R
 C  ──────┤   ├─► buck ≥ 800 mA @ 3.5 V ─► logic     │      C ───────────── furnace C
          │   ├─► PF comparator (V_bus < 15 V)        │      W1 ──────────── furnace W
          │   ├─► AC_FAIL detector (drops Y, GAP)    │
          │   └─► TPS61094 + 15 F cell (hold-up,     │      YG ─► decoder ─► K_G ─┬► furnace G
          │        ride-through + orderly shutdown)  │       (polarity            └► 2 series
          │                                          │        half-wave)   contacts ► Y (condenser)
          │ R ─► master series cut-off               │      own W/Y interlock, fail-safe ≤ 60 ms,
          │   ├─► AC switch W1 ──► W1                │      FB1 feedback: R_SIG per polarity
          │   ├─► AC switch Y1 ──► Y1 (DIRECT) or    │
          │   │     YG line (ADAPTER: fan = − half,  │
          │   │     cool = full wave) + FB1 shunt    │
          │   └─► AC switch G  ──► G (DIRECT only)   │
          │  ▲ enable chain: ARM latch, W1/Y1        │
          │    exclusion + arbiter, 50 ms dead time, │
          │    window watchdog, rail supervisor,     │
          │    AC_FAIL, HW hold timer                │
          │  ▲ polarity-resolved read-back, open-load│
          │    sense, MODE link read-back            │
          │                                          │
          │  SHT4x on isolated tab ─┐ ┌────────────┐ │
          │  proximity / ALS ───────┼─┤ ESP32-S3   ├─┼─ square IPS touch   
          │  debug USB via isolator ┘ │ Wi-Fi + BLE│ │
          │                           └────────────┘ │
          └──────────────────────────────────────────┘
              Wi-Fi ─► HA integration (WS)     BLE ◄─ Shelly BLU H&T (BTHome)
```

## Equipment profiles and power paths

| Profile | Site | Terminals | Power path | Thermostat responsibilities |
|---|---|---|---|---|
| Direct equipment | Mercer Island | R, W1, Y1, G; C from a spare conductor (assumed, to confirm) | **C direct** (adapter if the spare is missing) | Furnace/condenser/fan calls; compressor min-off/min-run; furnace min-run; fan-only |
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
- **Hold-up (Stefan, Q-C1):** TPS61094-class converter and one 15 F 2.7 V cell
  (Ø12.5 × 30 mm, lead ruling) charged to 2.5 V at 50 mA. Sized from the lowest
  "ready" voltage, not full charge: 9.28 J usable at end of life and 0 °C
  [calculated] against 7.65 J required (6.12 J cell-side need for 1.2 s
  ride-through plus 5.5 s orderly shutdown with one best-effort publish, × 1.25)
  [calculated]. Cell-side and rail-side energy are kept separate. Independent 2.65 V over-voltage cut-off;
  charging stops at a measured 57 °C (resumes at 52 °C) via a series cell switch; capacitance health estimate; the cell is a
  service item.
- **Restart:** power return re-enables the hold-up converter in hardware
  (EN = VIN_OK ∨ RUN_HOLD), so the device always boots; firmware never drives EN.
- **24 VAC sense:** a dedicated V_AC sense blocks new calls below 18.7 VAC (release 19.2 VAC).
- **Power fail:** a hardware **AC_FAIL** detector at the R–C input (dead input
  > 3.3 ms, or no peak above 17 VAC for > 13.75 ms) drops Y at once (≤ 14 ms at
  the thermostat, ≤ 74 ms through the adapter) and sets the **GAP** latch. AC_FAIL
  does not clear ARM. Firmware turns all calls off once AC_FAIL has lasted
  T_C_LOST = 1.0 s (Y → W1 → G), persists state and publishes one alert, best
  effort, within a 5 s time-box. A hardware hold timer, independent of the MCU,
  clears ARM 1.30–1.60 s after AC_FAIL. **Requirement: ≤ 2.0 s from loss of
  24 VAC at the thermostat input to de-energised load terminals, adapter
  included; design worst case 1.674 s** [calculated] (bench pass ≤ 1.80 s).
  Safe state on power loss is all-off in hardware with no stored energy
  needed.
- **Short dips:** the GAP latch catches every 24 VAC gap ≥ 3.3 ms even when no
  load drops out, and firmware restarts compressor min-off from the time it was
  set. A72 is raised after more than 3 dips in 24 h. This relies on contactor
  coils holding to 16.0 VAC, which the bench measures.
- No RTC in Rev A: time from NTP; until time is known, the last setpoint holds
  and no scheduled changes run.

## Furnace adapter (power-architecture §6)

- Scheme 1: polarity half-wave on one conductor (YG). Idle = nothing, fan =
  negative half-wave, cool = full wave (fan always runs with cooling). Y
  without fan cannot be represented at either end.
- Active decoder with a 3-cycle filter, relay outputs suitable for coil and
  dry-circuit loads, Y through two series contacts **fed through the G relay
  contact (K_G)**, so Y cannot be energised without G and an open G relay means
  no cooling. Its own hardware W/Y interlock (W sense ≤ 27 ms), fail-safe to
  all-off ≤ 60 ms on loss of signal.
- **FB1 feedback (adopted):** the adapter senses each output it drives and
  loads one polarity of YG through R_SIG; the thermostat measures per-polarity
  current to confirm each output and detect link loss within ≤ 3 cycles after the 50 ms pick time (line dropped within 200 ms). Readings arrive as a zero-cross-clocked frame with a cycle counter, so only fresh evidence counts and a stuck frame is a fault. A self-test injects a test current at three levels per polarity while idle, at boot and daily (fault M20); **cooling is held while A75 is active** (lead ruling for v1; revisit only after bench AD15 passes). It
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
- Hardware enable chain: ARM latch, W1/Y1 exclusion plus an independent
  second-package interlock arbiter, one dead time **t_bbm ≥ 50 ms** everywhere
  (bench included), TPS3430 window watchdog fed by one 10–100 µs pulse per valid
  1 s tick (falling edges 950–1300 ms apart), a V_SYS rail supervisor that turns
  every gate driver off within 50 µs (no credit taken for the TPSI3050's own
  loss-of-supply turn-off), the hold timer clears ARM (AC_FAIL only drops Y),
  and TEST mode for proof tests at boot. A dedicated test latch keeps the idle
  self-test re-arm from clearing a real fault.
- Fault timing and permissions per terminal are in one table (power-architecture
  §5.8).
- Latch status is read through a shift-register chain with integrity bits;
  BLOCK latches clear only while ARM is off; GAP and Y_PF clear only while AC_FAIL and PF are both released.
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
- Single-fault overlap limit: ≤ 30 ms at any terminal, adapter included, once,
  then latched. Zero overlap is a target until bench T-F3 shows it.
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
- Home Assistant via a **custom integration (HACS) with local push over
  WebSocket**, the hass-macon pattern (Stefan, 2026-12-10); no MQTT broker.
  Commands sent while offline are never replayed; "Reported" only after HA
  acknowledges.
- OTA with rollback: download any time; restart only when no channel is
  calling and no demand is pending.
- Dew-point backstop for radiant cooling (configurable; not expected to fire at
  Sun Peaks because of the mixing valve).

## UX (summary of ux-direction.md)

- **Square** IPS capacitive touch (Stefan, 2026-12-10; size picked in Gate 2,
  ~3.5–4" 480×480 class); touch only, no rotating ring. Screen may be
  always-on within the thermal budget.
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
   conditions. Operator: Stefan. Needs Stefan's
   approval to buy parts and energise. No furnace connection.
2. **Site checks** at Mercer Island (furnace board, C terminal, transformer VA,
   spare conductor): needs Stefan's approval for that specific test.
3. **Custom PCB + enclosure + firmware**, bench validated.
4. **Installation:** separate approval. Sun Peaks is additionally on hold
   until independent freeze protection and low-temperature alerting there is
   confirmed (the thermostat is not freeze protection).

## Unresolved (inputs needed)

Stefan decisions and site facts:
- MI: confirm the spare conductor (design assumes C direct); furnace model/board, its C terminal and input types; transformer
  VA; condenser contactor coil.
- Sun Peaks: zone-controller model and inputs; C from the same transformer as
  R; transformer VA and thermostats per transformer; existing freeze
  protection and alerting; whether zones may switch heat↔cool freely.
- Frost protection defaults to 5 °C (Stefan); whether guests may lower or
  disable it (UX Q18).
- Bench operator: Stefan (instrument list before Gate 5).
- Output switching: solid-state vs relay comparison (Stefan asked).
- Screen size and remaining UX questions (ux-direction.md §7).

Other:
- Gate 2 part choices and availability (buck, PTC, TVS, TPS61094, 15 F cell,
  TPSI3050, TPS3430, adapter relays, optos).
- Dew-point backstop at Sun Peaks may false-fire without a measured supply
  temperature (control-spec §4).
