# Power-stealing feasibility study

Status: **Gate 1 analysis by hw-electronics, for review.** No CAD, no hardware,
no measurements. Task record: <https://github.com/sslivins/thermostat/issues/1>.
Base: `origin/main` at `22a125a` (requirements incl. Sun Peaks C-wire update).

Every number is tagged:

- **[datasheet]** taken from a cited primary source (datasheet, vendor doc, patent text).
- **[calculated]** derived here from tagged inputs; the formula is shown.
- **[estimate]** engineering judgement, no source; to be replaced by a measurement.
- **[assumption]** a fact about Stefan's equipment we do not know; must be confirmed.

Nothing in this document is a bench or field measurement. Simulations and
calculations here are not evidence that the design is safe for the equipment.

## 0. Summary and verdict

**Feasible with constraints** for Mercer Island (no C wire), and
straightforward for Sun Peaks (C wire present).

The design is feasible only if:

1. Average load in power-steal mode stays at or below **50 mW** [estimate,
   design target] (screen off by default, Wi-Fi light sleep, BLE in short timed
   windows, low-power gate drive).
2. While idle, heating or running the fan, the thermostat harvests from the
   **Y1 contactor coil**, which has a low impedance. W1 and G (furnace-board
   inputs) get no harvest current until they have been measured.
3. While cooling (Y1 + G on), there is no low-impedance idle path. Full
   function then needs **active stealing on Y1**: brief interruptions of the
   closed switch. This is the main unproven item and needs a bench test and a
   test on the furnace.
4. A **supercapacitor** (≈ 10 F at 5 V) covers bursts such as the screen, OTA
   and Wi-Fi reconnects. If active stealing on Y1 fails, cooling calls fall back
   to a reduced-power mode. A lithium cell would need its own safety review.

The full list of architecture constraints is in §7.

The existing Nest shows that power stealing works on these wires. It does not
tell us the current limits. The Nest's own Technical Info screen may show them
(§6.3, zero-risk step).

## 1. Harvest mechanisms

### 1.1 Circuit facts that frame everything

- With no C wire, current can only return to the transformer through a load:
  the W1/G furnace-board inputs or the Y1 contactor coil. All harvested current
  passes through one of these loads. [physics]
- 24 VAC nominal at Rh [requirements]. The design range is **20–30 VAC rms**
  (34 V peak nominal, up to about 42 V peak with a lightly loaded transformer at
  high line) [assumption: typical class-2 transformer regulation; transformer
  VA and model unknown].
- Calls at Mercer Island are idle (none), heat (W1), cool (Y1 + G) and fan only
  (G) [requirements]. W1 and Y1 are never on together [requirements].
- Wiring [assumption]: Y1 at the thermostat reaches the condenser contactor
  coil, either directly or through the furnace terminal strip. W1 and G go to
  furnace control-board inputs. If Y1 instead goes into an electronic input on
  the board, §1.2 changes and Y1 must be measured like W1/G.

### 1.2 Idle (inactive) stealing: current through a load whose call is off

The harvester draws a small, current-limited AC current through an off call
wire. The load is low impedance compared with the harvester, so the thermostat
sees almost the full R voltage. Available input power ≈ V_R × I_steal.

| I_steal (rms) | P_in at 21.6 VAC | P_out at η = 0.7 |
|---|---|---|
| 1 mA | 22 mW | 15 mW |
| 2 mA | 43 mW | 30 mW |
| 5 mA | 108 mW | 76 mW |
| 10 mA | 216 mW | 151 mW |
| 16 mA | 346 mW | 242 mW |

[calculated] P_in = 21.6 V × I. 21.6 VAC is 24 VAC − 10 % [assumption, low
line]. η = 0.7 is the efficiency of the rectifier plus high-voltage buck at light
load [estimate].

**What limits I_steal**

- **Relay or contactor coil (Y1).** A coil that has just been released must not
  pull in again, and a coil that is held must drop out when the call ends.
  The conservative limit is to keep the coil voltage below the guaranteed
  must-release voltage.
  - Representative 24 VAC power relay, Omron G7L
    ([S10](#sources)): rated 71 mA [datasheet], must operate ≤ 75 %, must
    release ≥ 15 % of rated voltage [datasheet]. That gives
    Z ≈ 24 V / 71 mA = 338 Ω and I ≤ 3.6 V / 338 Ω = **10.6 mA** [calculated].
  - Definite-purpose condenser contactor: sealed coil about 4–10 VA at 24 VAC
    [assumption, unsourced, see the note below]. That gives Z ≈ 58–144 Ω and
    I(15 %) ≈ **25–63 mA** [calculated from assumption].
  - Nest's published design uses **8–16 mA** inactive stealing through "the
    coil of the selected call relay" [datasheet: S7, US8511577B2], and 20–40 mA
    at its 4.45 V internal rail [datasheet: S7]. That is consistent with the
    figures above.
- **Furnace control-board inputs (W1, G).** These may be high-impedance sensing
  inputs (resistor/opto/MCU) rather than relay coils. Their call-detect
  threshold could be a few mA or less [assumption]. This is unknown for
  Stefan's board. Until measured, the design limit is **≤ 1 mA → ≤ 15 mW**
  [assumption → calculated], and the shipped default is 0 mA on W1/G.
- **Nest's own envelope.** Power stealing is "often limited to … 100 mW–200 mW"
  to avoid false tripping of HVAC relays [datasheet: S9, US9026232B2]. Nest's
  "safe" level is about **90 mW** (20 mA at 4.45 V), raised to about **180 mW**
  only after it detects that the Y lead is "strong enough" [datasheet: S7].

**Design value:** plan on a **sustained harvest of 50 mW** [estimate,
≈ 55 % of Nest's 90 mW baseline]. Treat 90 mW as a stretch target that must be
proven on the bench.

> Source gap: Schneider 8910DP, Eaton C25 and Resideo R8222 coil data pages
> refused automated access (HTTP 403/404) on 2026-12-10. The contactor coil VA
> range above is therefore an **assumption**. The reviewer or Stefan should
> replace it with the label rating of the actual condenser contactor, and with a
> bench measurement of the representative contactor (§6.2).

### 1.3 Active stealing: harvesting from a call that is on

A closed solid-state switch has almost no voltage across it, so there is nothing
to harvest. There are two ways to create some voltage.

**(a) Series voltage drop.** The switch is held partly on so that a fixed drop
appears in series with the load. Power = V_drop × I_load.

- With a 250 mA coil [assumption] and a 2 V drop, that is 500 mW
  [calculated], plenty.
- The drop is a low AC voltage, so it needs a boost stage. Any linear part
  becomes heat inside the thermostat enclosure, next to the temperature sensor.
  The drop also lowers the coil voltage at low line. Through a furnace-board
  input drawing about 5 mA [assumption] it yields only about 10 mW
  [calculated].
- **Not recommended** as the main method.

**(b) Brief interruption (chopping).** The switch is opened briefly so that
the load current flows into the harvester's bridge capacitor, then it is closed
again. Nest describes this method:

- The FET stays on until the bridge capacitor falls to about 8 V. It then opens
  until the capacitor is back at about 10 V.
- Charging takes **10–100 µs** and draining takes **1–10 ms**. The current
  through the coil is 50–1500 mA [datasheet: S7].
- Output is capped at about 20 mA at 4.45 V (**≈ 90 mW**) [datasheet: S7].

Notes for our design:

- Interrupting exactly at the zero crossing harvests almost nothing, because
  the voltage there is zero. Timing must follow the capacitor voltage, as in
  the Nest method, not the zero crossing.
- A coil is inductive, so its current lags its voltage. Opening the switch while
  current flows makes the coil push that current into the bridge, which is the
  harvested energy. The voltage is clamped by the bridge capacitor and a TVS.
  The switch and TVS must be rated for this; see §5.
- The coil's L/R time constant (ms) is much longer than the 10–100 µs gaps
  [estimate], so a contactor should not respond. An **electronic board input**
  may see the gaps as pulses. This must be measured.
- Recommended method: **(b) on Y1 only**, during cooling calls, with the
  average current capped in hardware.

### 1.4 Harvest available in each call state (Mercer Island)

| State | Wires closed | Off, low-impedance path | Harvest plan | Expected sustained P_out |
|---|---|---|---|---|
| Idle | none | Y1 coil | idle steal on Y1 at 5–10 mA | 76–151 mW [calculated]; design for 50 mW |
| Fan only | G | Y1 coil | idle steal on Y1 | as idle |
| Heat | W1 (± G) | Y1 coil | idle steal on Y1 | as idle |
| Cool | Y1 + G | none (W1 is a board input) | **active steal on Y1** plus optional ≤ 1 mA on W1 | ~90 mW if active works [datasheet: S7]; **≤ 15 mW** without it [calculated from assumption] |

Idle stealing on Y1 during a heat call passes current through the condenser
contactor while the furnace runs. At the limits in §1.2 it is the same
situation as an ordinary idle period.

**Cooling is the critical state.** On hot days cooling calls can last for hours
[assumption]. Without active stealing, the deficit is about 15 mW for 8 h,
which is **432 J** [calculated].

## 2. Load budget (3.3 V rail)

### 2.1 Component figures

| Item | Figure | Tag / source |
|---|---|---|
| ESP32-S3 Wi-Fi associated, auto light-sleep, DTIM1 / DTIM3 / DTIM10 | 2.45 / 1.33 / 0.93 mA avg = 8.1 / 4.4 / 3.1 mW | [datasheet: S2, shielded box, no traffic] |
| The same figure on a real home network (broadcast traffic, beacon misses) | ×2 → ~9 mW at DTIM3 | [estimate] |
| Octal 8 MB PSRAM in light-sleep (if fitted) | +0.14 mA = 0.46 mW | [datasheet: S1 Table 5-10 note] |
| ESP32-S3 light-sleep, Wi-Fi off | 0.24 mA = 0.8 mW | [datasheet: S1 Table 5-10] |
| Wi-Fi TX peak, 802.11b at 21 dBm | 340 mA | [datasheet: S1 Table 5-7] |
| Wi-Fi RX | 88 mA | [datasheet: S1 Table 5-7] |
| BLE RX (scan) | 93 mA | [datasheet: S1 Table 5-8] |
| CPU active, 160 MHz dual core | 49.6–64.1 mA | [datasheet: S1 Table 5-9] |
| HA / MQTT keep-alive and state publish, about 1/min | ~50 ms at 120 mA per min → ~0.3 mW; budget 1 mW | [estimate] |
| Screen burst: panel + backlight + CPU rendering | ~500 mW | [estimate]; Nest cites "on the order of 250 mW" each for LCD and CPU [datasheet: S7] |
| Temp/RH sensor, proximity/ALS, touch controller asleep | ~0.6 mW total | [estimate] |
| Harvester control and regulator quiescent | ~0.5 mW | [estimate] |
| Gate drive, photovoltaic driver (VOM1271), per **on** channel | I_F 5–10 mA → 16–33 mW | [datasheet: S11 V_OC/I_SC at I_F; calculated at 3.3 V] |
| Gate drive, capacitor-coupled charge pump, per on channel | ≤ 0.5 mW | [estimate] |

Two points to note:

- **Photovoltaic gate drivers alone can use the whole idle budget.** Cooling
  has two channels on (Y1 + G), which would be about 66 mW. See §5.
- **Wi-Fi reconnect cost.** One scan-and-associate attempt is about 2.5 s at
  about 100 mA, which is ≈ 0.83 J [estimate].

### 2.2 Scenarios (power-steal mode, average power)

| Scenario | Composition | Average |
|---|---|---|
| **Idle day** | Wi-Fi DTIM3 real network 9 + PSRAM 0.5 + HA traffic 1 + BLE timed windows for 4 sensors 4.1 + screen 10 × 20 s at 0.5 W (1.2) + sensors 0.6 + supply 0.5 + gate drive 0.5 | **≈ 17 mW** [calculated from the inputs above] |
| **Heavy-use day** | as idle, but HA traffic 3 + screen 60 × 30 s at 0.5 W (10.4) + gate drive 1 | **≈ 29 mW** [calculated] |
| Very heavy (150 wakes × 30 s) | screen alone 26 mW | **≈ 45 mW**, close to the target; the power manager must limit it [calculated] |
| **OTA update** | 2 MB image, 30–60 s at ~150 mA (RX, CPU, flash writes) | **15–30 J** per update, from the store [estimate → calculated] |
| **Wi-Fi reconnect storm**, fixed 10 s retry | 0.83 J / 10 s | **≈ 83 mW, not sustainable** [calculated] |
| Reconnect with backoff capped at 5 min | 0.83 J / 300 s + Wi-Fi-off light sleep 0.8 | **≈ 3.6 mW** [calculated] |
| Same idle day with **ESP32-S3 continuous 60 s / 10 min BLE scan** | replace 4.1 with 30.7 | **≈ 44 mW, no margin** [calculated] |
| Same idle day with **photovoltaic gate drivers**, fan on | add 33 mW | **≈ 50 mW, no margin** [calculated] |

**Result.** A disciplined firmware/hardware design fits in the 50 mW target
with roughly 2–3× margin on a normal day. Either continuous BLE scanning or
photovoltaic gate drive uses up that margin.

### 2.3 C-wire mode (Sun Peaks)

- With a C wire, power is drawn from R–C directly and no load is in the path.
- Nest limits its internal current to 100 mA at 4.45 V (≈ 445 mW) when C is
  present [datasheet: S7], and charges at about 100 mA versus 20–40 mA when
  harvesting [datasheet: S8].
- Our proposed allocation: **≤ 2 W from R–C** (≈ 85 mA at 24 VAC)
  [assumption: the transformer has ≥ 10 VA spare; Sun Peaks transformer VA
  unknown].
- In this mode the screen can stay on or always-on (~0.5 W), BLE can scan
  continuously, OTA has no limits, and Wi-Fi can use DTIM1 for faster response.
- The same board serves both sites. The C-mode budget is about 40× the
  steal-mode budget [calculated: 2 W / 50 mW].

## 3. BLE sensor reception options

Shelly BLU H&T (SBHT-003C) facts:

- It sends BTHome adverts **every 1 minute** with temperature, humidity and
  battery [datasheet: S5]. Beacon mode is always on [datasheet: S5].
- It also sends a device-info packet every 6 h [datasheet: S12]. AES-CCM
  encryption is optional [datasheet: S6, S12].
- The requirement is one reading per sensor per ~10 min [requirements].

| Option | Average added power (4 sensors) | Notes |
|---|---|---|
| A. ESP32-S3 continuous scan 60 s every 10 min | 93 mA × 10 % = **30.7 mW** [calculated] | Simplest. The radio is shared with Wi-Fi (time-division coexistence), so Wi-Fi beacons and scanning compete. Uses most of the budget. |
| B. ESP32-S3 **phase-tracked windows**: learn each sensor's advert time, then open a ~2 s window per sensor every 10 min; fall back to A on a miss | 93 mA × (4 × 2 s) / 600 s = **4.1 mW** [calculated], plus occasional re-acquisition | No extra hardware. Relies on stable advert timing; the interval tolerance is not documented [assumption]. BLE adds a random 0–10 ms delay to each advert [estimate: from memory of the Bluetooth Core spec, which was not fetched here], much smaller than a 2 s window. |
| C. ESP32-H2 coprocessor, continuous 60 s / 10 min | 24 mA × 10 % + 85 µA sleep = **8.2 mW** [calculated; datasheet S4] | Adds a second MCU, firmware and link. With timed windows it drops to ≈ 1.3 mW [calculated]. |
| C'. ESP32-C6 coprocessor | 71 mA RX → 23.4 mW at 10 % [calculated; datasheet S3] | Little better than A. Rejected. |
| C''. nRF52-class coprocessor | **not verified**: Nordic's product specification refused automated access (HTTP 403) on 2026-12-10 | Expected to be at or below the H2 figure [estimate]. Verify before choosing. |
| D. Values relayed by Home Assistant (HA's own BT proxies), local fallback | ≈ 0 mW extra while HA is up (uses the existing connection) [estimate]; on fallback, cost as A or B | Breaks the "works without HA" requirement unless local scanning remains. Gives two sources of truth. |

**Recommendation: B** (ESP32-S3 phase-tracked windows), with A used only to
acquire and re-acquire sensors. In C-wire mode, A runs all the time.

- No coprocessor is needed. Readings work without HA.
- The cost is about 1 mW per sensor [calculated].
- D can be added later as a cross-check, but it is not on the control path.
- **Bench check before PCB:**
  - ESP32-S3 current with Wi-Fi associated plus timed scan windows.
  - Shelly advert period stability over 24 h.
  - Hit rate at the intended window length.
- If B fails, fall back to C (ESP32-H2) and keep a DNP footprint for it on the
  first PCB. That is a decision for the architecture review.

## 4. Energy store

### 4.1 Requirements

| Need | Energy | Tag |
|---|---|---|
| Screen burst, 30 s at 0.5 W with no harvest credit | 15 J | [calculated] |
| OTA update | 15–30 J | [calculated from estimate] |
| One reconnect attempt | 0.8 J | [estimate] |
| Save state on brown-out | < 0.1 J | [estimate] |
| **Bursts, combined design need** | **45 J usable** (OTA + screen at the same time) | [calculated] |
| Ride through an 8 h cooling call **without** active stealing, full function | 432 J | [calculated] |
| Same 8 h, **reduced-power mode** (Wi-Fi off, screen off, light sleep ≈ 2 mW) | 58 J | [calculated] |

### 4.2 Supercapacitor sizing

Usable energy E = ½ C (V_max² − V_min²). With two 2.7 V cells in series
derated to 2.5 V per cell (V_max = 5.0 V) and a buck-boost down to
V_min = 2.5 V, E = 9.375 J per farad [calculated].

- Bursts: 45 J, ÷ 0.7 for end-of-life capacitance, ÷ 0.8 for ESR and
  temperature (both [estimate]), gives 80 J and **C ≈ 8.5 F → choose about
  10 F at 5 V** (for example two 22 F cells in series, with balancing)
  [calculated].
- Full-function 8 h cooling ride-through: 432 J needs **≈ 46 F** [calculated].
  That is two large cells and physically awkward in a thermostat [estimate].
  Not recommended.
- Reduced-power cooling ride-through: 58 J fits in the 10 F store [calculated].

### 4.3 Li-ion versus supercapacitor

| | Li-ion (small cell, e.g. 100–300 mAh) | Supercapacitor (~10 F, 5 V) |
|---|---|---|
| Energy | 432 J is only ~32 mAh at 3.7 V [calculated]; covers days | covers bursts; covers cooling only in reduced-power mode |
| Charging safety | needs a protection IC (OV/UV/OC), a cell to IEC 62133 / UL 1642, temperature-qualified charging (no charging below 0 °C or above ~45 °C, NTC) [estimate of typical cell limits]. Thermal-runaway hazard inside a wall enclosure. Requires the specialist safety review set by the hardware-design rules. | no thermal runaway. Hazards: over-voltage venting (needs balancing and a hard voltage limit), leakage, ageing accelerated by heat and voltage |
| Cold (an unheated cabin at Sun Peaks) | cannot charge below about 0 °C (plating) [estimate] | works well below 0 °C [estimate] |
| Life | calendar ageing, swelling | long cycle life; capacitance fades [estimate] |
| Nest precedent | Nest uses a rechargeable battery [datasheet: S7, S8] | — |

**Recommendation: supercapacitor (~10 F at 5 V)**, with these conditions:

- Active stealing on Y1 must be shown to work (§6), or Stefan must accept the
  reduced-power cooling mode.
- If neither holds, the choice reverts to Li-ion. That requires a scope change
  and a lithium safety review before any design work.
- At Sun Peaks (C wire, cold risk) the store matters much less, and a
  supercapacitor is the safer choice there.

## 5. Switch technology per call channel

### 5.1 Ratings needed (all channels)

| Parameter | Value | Tag |
|---|---|---|
| Working voltage | 30 VAC rms, 42 V peak | [assumption: §1.1 range] |
| Blocking voltage including inductive kick (TVS clamped) | ≥ 100 V MOSFET V_DS with a bidirectional TVS ≥ 45 V stand-off | [estimate: stand-off above the 42 V peak, clamp below V_DS] |
| Continuous current | ≥ 2 A | [estimate: covers Nest's 50–1500 mA coil range [datasheet: S7] with margin] |
| Inrush / fault | coordinated with a resettable fuse on Rh; to be sized with the actual loads | [assumption] |
| On resistance | ≤ 0.2 Ω per pair, so drop < 0.3 V at 1.5 A | [calculated] |
| Off-state leakage | ≪ 100 µA at 42 V, far below any input threshold | [estimate] |
| Isolation from the 3.3 V domain | none needed. The thermostat's DC ground comes from the same R supply through the bridge, but gate drive must be floating per switch | [design note] |
| Sun Peaks W1 load (radiant: zone valve or boiler relay) | **unknown**. Zone-valve motors and thermal actuators can draw more than relay coils | [assumption] |

### 5.2 Options

| Technology | Active stealing | Gate/drive power | Default off | Verdict |
|---|---|---|---|---|
| **Back-to-back N-MOSFETs (common source) + capacitor-coupled charge-pump gate drive** clocked by the MCU | yes, µs switching | ≤ 0.5 mW per channel [estimate] | yes: gate pull-down; without the clock the gate discharges within ms [estimate] | **Recommended** |
| Back-to-back MOSFETs + photovoltaic driver (Vishay VOM1271) | yes; t_on 53 µs, t_off 65 µs [datasheet: S11] | **16–33 mW per on channel** (I_F 5–10 mA) [calculated] | yes, the LED must be lit to stay on | Too much power for steal mode. Acceptable in C-wire mode, or for test fixtures. |
| PhotoMOS SSR | switching typically ms, too slow for 10–100 µs chopping [estimate] | LED current several mA continuous [estimate] | yes | Rejected for active channels. Possible for G if G is never a steal source. |
| Triac (optotriac-driven) | no: it only turns off at a current zero, so no controlled interruption | gate current each half cycle | yes | **Rejected.** Its holding current is typically ≥ several mA [estimate], so it can drop out on a high-impedance furnace-board input, and off-state leakage and dv/dt add false-trigger risk. |
| Mechanical relay (latching) | no | ~0 when latched | **no defined state on reset** (latching) | Rejected for these channels. Usable only as a separate safety cut-off. |

### 5.3 Default-off behaviour and hardware W1/Y1 interlock

- **Dynamic drive.** A switch is on only while the MCU supplies a clock
  (≈ 100 kHz [estimate]) to its charge pump.
  - A reset, brown-out, firmware hang or static GPIO level stops the clock and
    the gate discharges. This makes it a built-in watchdog.
  - ESP32-S3 GPIOs 1–14 and 17 show 60 µs low glitches at power-up
    [datasheet: S1 Table 2-2]. With an AC-coupled drive these cannot turn a
    switch on. Still avoid strap pins for drive signals.
- **External hardware watchdog.** It gates every clock in one logic stage, so
  all outputs go off on timeout.
- **W1/Y1 interlock in hardware.** A single "HEAT/COOL select" line steers one
  drive-clock source to either the W1 or the Y1 charge pump through a 2:1 gate.
  Electrically, both cannot receive a clock at once. Use a separate enable for
  G.
- **Read-back.** Sense the AC voltage across each switch to verify the actual
  state and detect a stuck-on switch. The same sense input supports wire
  detection (§5.4).

### 5.4 C-wire detection and mode selection

- **Detection must not rely on voltage alone.** A call wire landed on the C
  terminal by mistake also shows about 24 VAC to R through its low-impedance
  load.
- Required sequence:
  1. The installer selects "C wire present" in settings.
  2. The board measures R–C open-circuit voltage through a high-impedance sense
     (≤ 50 µA [estimate]).
  3. It applies a stepped load test (for example 5 → 20 → 50 mA) and confirms
     the voltage sags less than a set threshold (C is stiff; a coil path is
     not) [estimate thresholds to be set on the bench].
  4. Only then does it raise the current limit.
- **Power path.** A separate bridge from R–C feeds the DC bus through an
  ideal-diode OR with the steal harvester. In C mode, firmware sets the steal
  current to 0, and the hardware current limit for each source stays in place.
- **Budget switch.** The power manager reads the mode and selects the C-mode
  policy (§2.3) or the steal policy (§2.2).
- **No G at Sun Peaks.** Leave the G channel unconfigured. Firmware hides
  fan-only (UX). The G switch stays off by hardware default.

## 6. Risks and required measurements

### 6.1 Risks

| Risk | Mechanism | Mitigation in architecture |
|---|---|---|
| False call on the furnace board (W1/G) | the idle-steal current or chopping gaps exceed the board's detect threshold | default 0 mA on W1/G; per-wire hardware-capped current; measure each input's V–I curve before enabling |
| Contactor fails to drop out (compressor runs on) | idle steal on Y1 above the hold current | cap I_steal at ≤ 50 % of the measured must-release current; verify drop-out at maximum steal and high line |
| Contactor chatter or hum | chopping gaps or the series drop disturb a coil near pull-in; low line | short gaps, ramp-in delay after a call starts (Nest uses delays at transitions [datasheet: S7]); test at 20 VAC |
| Electronic fan relay / ECM blower input on G | an MCU-sampled input may read 10–100 µs gaps or idle µA as toggling | no stealing on G by default; G is never an active-steal source |
| Board fault or odd sequence | the board sees W1 leakage during a Y1 call (W+Y) | W1 stealing during cooling off by default; enable only after observing the board on the bench and at the furnace |
| Self-heating error | harvester, regulator and backlight losses near the sensor | low steal-mode losses (≪ 100 mW total); thermal layout; compensation (architecture) |
| Brown-out mid-call | store depleted | outputs off; persist the compressor min-off timer and assume "just stopped" after reset |
| Reconnect storm or OTA drains the store | firmware policy | backoff ≥ 5 min cap; OTA gated on store ≥ 80 % or C mode, chunked with pauses |
| Patent exposure | Nest/Google patents (for example US8511577B2, US8788103B2) cover specific power-stealing methods [datasheet: S7, S8] | personal one-off build; needs IP review if the design is ever distributed (not legal advice) |

### 6.2 Bench (needs a prototype and an operator; Gate 5)

The setup uses an isolated bench 24 VAC transformer (current-limited, with a
fuse), with the line voltage adjustable from 20 to 30 VAC (variac or tapped
transformer).

**Loads:**

- a representative definite-purpose contactor with a 24 VAC coil;
- a representative 24 VAC fan relay;
- if obtainable, a spare furnace control board of the same family as Stefan's.

Measure:

1. Pull-in and drop-out voltage and current of the contactor and relay, at 20
   and 30 VAC.
2. Hum and chatter with idle steal from 0 to 20 mA.
3. Furnace-board W/G input V–I curve and detect threshold, with the board's
   own call indication.
4. Active chopping on the contactor: harvested power against gap length and
   repetition rate, audible noise, coil-voltage waveform, TVS clamp energy.
5. Furnace-board Y/G behaviour with chopping or idle current present.
6. ESP32-S3 module current: DTIM3 light sleep on Stefan's AP, the scan-window
   scheme, OTA energy, reconnect energy.
7. Shelly advert period stability.
8. Supercapacitor charge, discharge and brown-out behaviour.
9. Default-off behaviour under reset, brown-out, a firmware hang and power-up
   glitches.

### 6.3 Mercer Island furnace (each step needs Stefan's explicit approval; Gate 6 for anything live)

0. **Zero risk, available now:** if the Nest model shows Settings → Technical
   info → Power (input current/voltage and battery voltage), record those values
   in each state: idle, heat, cool and fan. This gives Nest's real steal
   current and voltage on these wires without touching equipment. Also record
   the Nest model and which wire it reports for power stealing.
1. Furnace and control-board model, transformer VA, and condenser contactor
   label ratings. Reading labels may mean opening the furnace panel, which
   exposes mains. Stefan decides who does this and how.
2. Measured at the thermostat sub-base with the thermostat removed
   (24 VAC only): R–W1, R–Y1 and R–G open-circuit voltages and each input's V–I
   curve at µA–mA levels, using an instrument with limited current. This is
   physical work on the installed system and needs Gate 6 authorisation.
3. Whether Y1 goes straight to the contactor or into the furnace board.

## 7. Verdict and constraints for the architecture

**Feasible with constraints.**

- An ESP32-S3 with a small touch screen, BLE sensor reception and Wi-Fi/HA can
  run from power stealing. Average load is ≈ 17–29 mW against a 50 mW design
  harvest [calculated/estimate].
- This holds only with the constraints below.
- The unproven item is **active stealing on Y1 during cooling calls**. If the
  bench or the furnace rules it out, cooling calls run in a reduced-power mode:
  Wi-Fi and screen sleep, and control continues.

Constraints the architecture must adopt:

1. **Power budget.** Steal-mode average ≤ 50 mW [design target]. The power
   manager enforces it, using the store state and the harvest measurement.
2. **Harvest sources.**
   - Idle steal on Y1 (contactor) in the idle, heat and fan states.
   - Active (chopping) steal on Y1 in the cooling state only.
   - W1 and G steal default to 0 and are enabled per wire only after
     measurement.
   - The steal current is limited in hardware, independent of firmware.
3. **No series-drop stealing; chopping timing follows the bridge-capacitor
   voltage, not the zero crossing.** Transition delays apply when calls change.
4. **Switches.** Back-to-back N-MOSFETs per channel (W1, Y1, G) with dynamic
   (charge-pump) gate drive.
   - Ratings: ≥ 100 V, ≥ 2 A, with a TVS.
   - No triacs, no latching relays, and no photovoltaic or photoMOS drive in
     steal mode.
5. **Fail-safe.** Default off on reset, brown-out, firmware hang and watchdog
   timeout. The hardware watchdog gates all drive.
6. **Interlock.** A hardware W1/Y1 interlock using a single steered drive clock.
   Switch-state read-back on every channel.
7. **Energy store.** Supercapacitor ≈ 10 F at 5 V (two cells, balanced,
   hard voltage limit) and a buck-boost to 3.3 V. **No lithium cell** unless the
   lead opens a lithium safety review.
8. **Screen.** Off by default in steal mode and woken by proximity or touch.
   Each burst is gated on store energy.
9. **Wi-Fi.** Auto light-sleep with DTIM ≥ 3 and reduced TX power.
   Reconnect backoff capped at ≥ 5 min. OTA only with store ≥ 80 % or in C mode,
   downloaded in chunks with pauses.
10. **BLE.** ESP32-S3 phase-tracked scan windows (≈ 1 mW per sensor). Continuous
    scanning only in C mode or for acquisition. Keep an ESP32-H2 DNP footprint
    open as a review decision.
11. **C-wire mode on the same board.**
    - Separate R–C bridge with ideal-diode OR.
    - Detection by installer setting plus a stepped load test.
    - C mode allows an always-on screen, continuous BLE and unrestricted OTA,
      within ≤ 2 W [assumption: transformer headroom].
12. **Configurable terminals.** G is optional and fan-only is hidden without it.
    Switch ratings must be re-checked for Sun Peaks W1 and Y1 loads (radiant,
    unknown).
13. **Thermal.** Steal-mode losses are small. Keep the harvester, regulators and
    backlight away from the sensor tab, and budget their dissipation in C mode,
    where it is larger.

### Unresolved electrical assumptions (must be confirmed)

- Transformer model and VA at both sites. Whether a single transformer serves
  all calls at Mercer Island.
- Furnace control-board model and its W1/G (and Y) input type, impedance and
  threshold.
- Condenser contactor coil VA, pull-in and drop-out. The 4–10 VA range here is
  unsourced.
- Whether Y1 goes directly to the contactor or through the furnace board.
- Whether the fan relay or ECM input is electronic.
- R voltage range, 20–30 VAC.
- Sun Peaks W1/Y1 loads (radiant zone valve, boiler or actuator ratings).
- Shelly advert period stability.
- Real-network ESP32-S3 light-sleep current.

## Sources

All accessed 2026-12-10.

| ID | Source | Used for |
|---|---|---|
| S1 | Espressif, *ESP32-S3 Series Datasheet* v2.2, Tables 2-2, 5-7, 5-8, 5-9, 5-10. <https://documentation.espressif.com/esp32-s3_datasheet_en.pdf> | radio, CPU and sleep currents; power-up glitches |
| S2 | Espressif, ESP-IDF (stable, v6.1.1) *Introduction to Low Power Mode in Wi-Fi Scenarios*, ESP32-S3. <https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/low-power-mode/low-power-mode-wifi.html> | DTIM light-sleep average currents |
| S3 | Espressif, *ESP32-C6 Series Datasheet* v1.6, Tables 5-8, 5-11. <https://documentation.espressif.com/esp32-c6_datasheet_en.pdf> | BLE RX current |
| S4 | Espressif, *ESP32-H2 Series Datasheet* v1.3, Tables 5-6, 5-9. <https://documentation.espressif.com/esp32-h2_datasheet_en.pdf> | BLE RX current, light-sleep |
| S5 | Shelly, *Shelly BLU H&T (SBHT-003C)* BLE API doc. <https://shelly-api-docs.shelly.cloud/docs-ble/Devices/BLU/ht> | 1-minute BTHome adverts |
| S6 | Shelly KB, *Shelly BLU H&T*. <https://kb.shelly.cloud/knowledge-base/shelly-blu-h-t> | model, BLE 4.2, CR2032, AES-CCM |
| S7 | US 8,511,577 B2 (Nest Labs), *Thermostat with power stealing delay interval…*. <https://patents.google.com/patent/US8511577B2/en> | inactive steal 8–16 mA, 20/40 mA at 4.45 V (≈ 90/180 mW), active chopping 8–10 V, 10–100 µs / 1–10 ms, coil 50–1500 mA, C-wire 100 mA, 250 mW LCD/CPU |
| S8 | US 8,788,103 B2 (Nest Labs), *Power management in energy buffered building control unit*. <https://patents.google.com/patent/US8788103B2/en> | charge current 20–40 mA harvested versus ~100 mA with C |
| S9 | US 9,026,232 B2 (Nest Labs), *Thermostat user interface*. <https://patents.google.com/patent/US9026232B2/en> | "100 mW–200 mW" typical power-steal limit |
| S10 | Omron, *G7L Power Relay* datasheet, Cat. No. J055-E1-15, Coil ratings table. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf> | 24 VAC coil 71 mA, must operate ≤ 75 %, must release ≥ 15 % |
| S11 | Vishay, *VOM1271* datasheet Rev. 1.9 (08-Aug-2023), doc 83469. <https://www.vishay.com/docs/83469/vom1271.pdf> | V_OC/I_SC against I_F, t_on 53 µs / t_off 65 µs |
| S12 | Shelly, *BLU common features*. <https://shelly-api-docs.shelly.cloud/docs-ble/common> | 6 h device-info packet, encryption |

Sources attempted but not reachable by automated fetch on 2026-12-10: Schneider
8910DP contactor datasheet and catalog (403), Eaton C25 (403), Nordic nRF52840
Product Specification (403), Resideo R8222 (404). The figures that depended on
them are marked [assumption] or "not verified" above.
