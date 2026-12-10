# Power architecture: C-powered thermostat and furnace adapter (v4.2)

Status: **Gate 1, for delta review.**
v4.1 added the supercap hold-up (Stefan's decision Q-C1, §3), the answers to
control-spec gaps G8–G15 (§6.7), adapter feedback options (§6.6) and the
per-row blocking scope for Q-M2 (§5.5).
v4.2 applies the lead's rulings of 2026-12-10 (FB1 adopted; no frost heat after
M5b; M16 blocks that channel only; no RTC; scheme 5 deferred; `F_PF_HW` re-arm
class) and answers control-spec v3 §5.6 R1–R8 (§6.8): the converter restart
path (§3.6), the FB1 comparator self-test (§6.6), the status register and latch
access (§5.7), per-channel/polarity attribution (§5.7), ADC scaling and
tolerance (§3.7) and the M17 trigger (§5.5). §7.2 reports drift between
architecture v3 and this file.
Author: hw-electronics. This is analysis only. **It authorises no physical
work**: no purchase, no fabrication, no energising, no connection to equipment.
Task record: <https://github.com/sslivins/thermostat/issues/1>.
Companion files: [bench-plan.md](bench-plan.md) (cited as "bench §x") and
[requirements.md](requirements.md) Functional 7.

Every number carries a tag:

- **[datasheet]**: taken from a cited primary source.
- **[calculated]**: derived here; the inputs are stated.
- **[estimate]**: an engineering estimate, to be replaced by a measurement.
- **[assumption]**: a site or usage fact that is not confirmed.
- **[design limit]**: a requirement chosen here, open to review.

No number in this file is a measurement.

## 0. What happened to the power-stealing study

On 2026-12-10 (10:13 Pacific) Stefan took **power stealing out of scope**. The
thermostat is now powered only by:

- **C direct:** a real C conductor (Sun Peaks, or any house with a spare
  conductor); or
- **C via adapter:** an open-source **furnace adapter board** (§6). It turns a
  4-wire run (R, W, Y, G, no C) into R, C, W and a multiplexed Y/G conductor on
  the thermostat side.

The stated reason (requirements.md Functional 7) is that stealing is unreliable
on modern electronic furnace boards, and this design is open source, intended
for many houses.

This file replaces `docs/power-stealing-study.md`. The last steal-based
version, v3, is preserved in history at commit `c1e67c4` on this branch.

**Withdrawn (no longer design content):**

- idle and active harvest, the chop limiter (DF-1), harvest credit;
- the 50 F-class harvest store, its bands and endurance figures. A small
  **hold-up** store returns in §3, for a different purpose (Stefan, Q-C1);
- the store-based admission states;
- cooling-call limits (T_max);
- harvest-based cold start (DF-2);
- low-power gate drive as a no-C prerequisite (DF-3);
- the steal/C exclusive link.

**Kept, now without harvest:**

- the switch block: master cutoff, back-to-back MOSFETs, TPSI3050 drive;
- the hardware enable chain and W1/Y1 interlock;
- the window watchdog;
- polarity-resolved read-back and the pre-close test (PCT);
- the fault matrix (§5.5; firmware aligns to it, keeping the row IDs);
- the 8 µA no-call limit;
- the F16 bench corrections.

## 1. Verdict

| Profile | Verdict |
|---|---|
| **C direct** (Sun Peaks: Rh, C, W1, Y1, no G) | **Feasible with constraints.** Before adoption we need: an installer-verified C from the same transformer as R; the transformer VA; the headroom check (§2.3); and the total load where several thermostats share one transformer. |
| **C via adapter** (Mercer Island: R, W, Y, G conductors, no C) | **Feasible with constraints as a concept.** It needs: an accessible C terminal at the furnace; a single transformer; no O/B and no multi-stage (§6.3); a hardware W/Y interlock **on the adapter** as well; and a bench-qualified decoder (bench §6.5). The adapter is a second board with its own failure modes (§6.5). Some of them (swapped adapter outputs, a latent single relay weld, a G relay stuck while idle) cannot be detected electrically at the thermostat; FB1 feedback (§6.6, adopted) covers the rest. |
| **Rev A bench prototype** | **Feasible as a bench design**: thermostat board plus adapter board, powered from the bench 24 VAC through R–C. |
| **Hold-up** (Q-C1) | **Feasible**: one 12 F 2.7 V cell with a TPS61094 gives ≥ 10.6 J usable at end of life and 0 °C, against a 6.97 J need (2.0 s ride-through + 5.5 s shutdown with one publish). Hardware limits any call to ≤ 2.0 s after PF (§3). |

## 2. C-powered input stage

### 2.1 Block

```
R ──PTC1──┬──────────────────────── (to switch block, via F1 and bus shunt; §5.1)
          │
          ├─ TVS_in (R–C) ─┐
          └─ R_inrush ─ BRIDGE ─ C_bulk 220 µF ─ BUCK (≥ 60 V in, 3.50 V, ≥ 800 mA) ─ TPS61094 ─ V_SYS
C ────────────────────────┘        │                                                   └─ hold-up cell, 12 F (§3)
                                   ├─ PF comparator: V_bus < 15 V → EN_YA off + Y_PF; hold timer → ARM clear ≤ 2.0 s (M3)
                                   └─ R–C sense (≥ 30 MΩ) → AC reference, C-present
```

- **One supply path, plus a small hold-up.** There is no harvester and no
  steal/C changeover. The hold-up (§3) only rides through dips and funds an
  orderly shutdown. It can never hold a call beyond 2.0 s after PF (§3.5). The
  power source (C direct or adapter) is set by a **MODE link** that the
  installer fits, and the settings must agree (§5.2, M12).
- **Logic ground** is the bridge negative. It sits a diode drop from R or C on
  alternate half-cycles, so it is neither R nor C.
- **The output switches are isolated from the logic.** Each switch gate is driven
  through a TPSI3050, rated 3 kV basic isolation [datasheet: S16], so no logic
  node is referenced to a switched terminal. The only DC paths from the switched
  terminals to the logic are the ≥ 10 MΩ read-back strings. They fall inside the
  no-call allocation (§5.6).
- **USB and debug** connect only through an isolator while 24 VAC is connected.
  Furnace transformers often have C bonded to chassis or earth [assumption].
  A non-isolated laptop on the logic ground could then short a bridge diode
  through earth.

### 2.2 Worst-case budget

All loads are on the 3.3 V rail.

| Item | Continuous worst | Peak | Tag |
|---|---|---|---|
| ESP32-S3 Wi-Fi RX, HT40 | 91 mA | — | [datasheet: S1 Table 5-7] |
| Wi-Fi TX, 802.11b at 21 dBm, replacing RX during bursts | — | 340 mA | [datasheet: S1 Table 5-7] |
| CPU active plus PSRAM | 60 mA | — | [estimate] |
| Panel and backlight, always-on at full brightness | 100 mA | — | [estimate; panel not chosen] |
| Sensors, touch, logic, watchdog, comparators | 10 mA | — | [estimate] |
| TPSI3050 drives: master, W1, Y1-A, Y1-B, G (5 × 3.1 mA) | 51 mW | — | [datasheet: S16, I_VDDP 3.1 mA at 3.3 V] |
| **Rail total** | **0.91 W (261 mA + drives)** | **1.73 W (≈ 525 mA)** | [calculated] |
| Hold-up charge, only while charging (≤ 16.3 min after power-up, §3.3) | 0.14 W nominal, 0.17 W at +20 % I_CHG | — | [calculated] |
| Buck DC input (η 0.85) | 1.07 W; **1.23 W while charging** | 2.20 W for ms | [calculated; η estimate] |
| AC input, PF 0.55 (capacitor-input bridge), plus 4 % bridge and inrush-resistor loss | **≈ 2.0 VA**: 101 mA rms at 20 VAC, 68 mA at 30 VAC. **While charging, 2.33 VA**: 117 mA and 78 mA. | — | [calculated; PF estimate] |

**Design limits:**

- thermostat input **≤ 2.5 VA continuous and ≤ 150 mA rms** at 20–30 VAC
  [design limit];
- the buck must deliver ≥ 800 mA at 3.50 V from V_bus ≥ 8 V [design limit].
  The peak load is 1.87 W ≈ 534 mA, plus the TPS61094's 300 mA start-up
  pre-charge [calculated; datasheet: S23].

TX peaks are milliseconds long. C_bulk carries them, so they do not show in
the AC rms figure.

Gate 2 candidate parts:

- **Buck:** a 60 V-input synchronous buck, ≥ 1 A class (for example the TI
  LMR36015 family) [candidate; **datasheet not reviewed in this round**].
- **Not suitable:** the LM5165 used in v3 is a 150 mA part [datasheet: S21].

### 2.3 Transformer headroom (to be checked per site)

The thermostat and adapter add these loads to the transformer:

| Added load | Worst case | Tag |
|---|---|---|
| Thermostat | 2.5 VA | [design limit] |
| Adapter: two DC relay coils, decoder, W sense and supply | ≤ 2.5 VA | [estimate, design limit for the adapter] |
| **Total added (adapter mode)** | **≤ 5 VA** | [calculated] |

**Pass rule:** worst existing load + added load ≤ **0.8 × the transformer's
nameplate VA** [design limit]. "Worst existing load" is the larger of the
heating state and the cooling state, for example board + gas valve + inducer
relay, or board + contactor coil + blower relay.

- Typical residential furnace transformers are rated 40 VA [assumption; **read
  the nameplate**].
- The existing loads are unknown (requirements Open). They come from nameplates
  or a Gate 6 measurement, not from this file.
- **Sun Peaks:** add every thermostat on a shared transformer, for example
  6 × 2.5 VA = 15 VA [calculated].

### 2.4 Protection

| Element | Requirement | Purpose |
|---|---|---|
| **PTC1**, in the R feed to the power path only | hold ≥ 0.2 A, trip ≤ 0.5 A, V_max ≥ 60 V [design limit] | limits supply-path faults (bridge or C_bulk short) without affecting the switch path |
| **F1**, switch path (§5.1) | pre-arcing I²t ≥ 2 × the measured FX-C1 inrush I²t, and below the MOSFET I²t (study v3 §8.7 carried over) | protects wiring only. No containment relies on it. |
| **TVS_in**, R–C | bidirectional, stand-off **≥ 45 V** (above the 42.4 V peak of the 30 VAC envelope [calculated]), clamp ≤ the bridge and buck ratings [design limit] | transformer switching transients |
| **R_inrush**, 15 Ω | ≤ 2.9 A peak into an empty C_bulk at 30 VAC [calculated]; 0.15 W at 101 mA rms [calculated] | stops the C_bulk charge from tripping the furnace fuse or the M8 sense (the bus shunt is in the switch path, not the supply path) |
| **Reverse R/C at the thermostat** | the bridge accepts either polarity. With the switches wired to the "C" side, a call returns C to the load, so **no call can assert**. The PCT sees "MS not seen" or "nothing seen" and blocks ARM (bench T-F13d). | miswire tolerance |
| **Bridge, bulk and buck voltage ratings** | ≥ 60 V | 42.4 V peak at 30 VAC, plus TVS clamp margin |

## 3. Hold-up store (Stefan's decision Q-C1, 2026-12-10 10:22 Pacific)

A **small supercapacitor hold-up** is included. It is not a power source. It
has two jobs only:

1. **Ride-through.** Brief 24 VAC sags or dropouts (contactor inrush,
   brown-outs, a utility blip) must not reset the thermostat.
2. **Clean shutdown on real C loss.** Once the loss outlasts the ride-through
   window: all calls off in order, persist state, one Wi-Fi alert publish, then
   shut down.

**It must never keep a call on beyond the ride-through window.** §3.5 shows how
the hardware guarantees that without firmware.

The safe state is still all-off, and it still needs no stored energy. The
TPSI3050 secondaries hold every gate off with an active pull-down when their
primary is unpowered [datasheet: S16]. A failed, empty or missing cell
therefore costs only the ride-through and the alert. It never costs the safe
state (M17).

### 3.1 Topology

```
BUCK (V_bus → 3.50 V, ≥ 800 mA) ─ V_IN35 ─┬─ VIN ┐
                                           │      TPS61094 ── VOUT = V_SYS (3.3–3.45 V) ─ ESP32-S3, panel, logic, TPSI3050 VDDP
                                           │      │  EN ◄── VIN_OK ∨ RUN_HOLD          (§3.6, R1)
                                           │      │  MODE ◄── 100 kΩ pull-up to V_SYS
                                           │      │  SUP
                                           │      └─ Q_CELL (series switch; body diode cell → SUP) ─ C_HU (one 2.7 V EDLC cell, 12 F)
                                           │            ▲ opened by OV comparator (2.65 V, M18) ∨ CHG_INH (firmware, hot)
                                           └─ VIN_OK supervisor (powered from V_IN35, push-pull, 3.0 V) ─┘
V_SUP ─ ADC (firmware: charge state, capacitance estimate)
NTC at C_HU (high side of its divider) ─ ADC (firmware: cell temperature)
```

**v4.2 changes (R1, R7):**

- **EN is no longer a plain firmware pin.** EN = VIN_OK ∨ RUN_HOLD, so the
  converter is always enabled while its input is present, and a firmware pin
  only holds it on through a ride-through and the shutdown. §3.6 gives the
  restart cases.
- **MODE is tied high** through 100 kΩ to V_SYS (stronger than the internal
  800 kΩ pull-down [datasheet: S23 §7.3.3]). Firmware no longer drives MODE.
  True shutdown needs EN < 0.2 V **and** MODE > 0.58 V while VOUT > 1.8 V
  [datasheet: S23 §7.3.2], which this gives at the moment RUN_HOLD is released.
- **Charging stops on overtemperature by opening Q_CELL**, not by forced bypass
  (forced bypass needs EN = 0, which VIN_OK now overrides). Q_CELL's body diode
  points from the cell to SUP. With Q_CELL open, charging is blocked, but the
  cell can still discharge into SUP through the diode, so a hot or OV-tripped
  unit keeps a **degraded** hold-up (one diode drop less usable voltage; **no
  energy credit is taken**). Q_CELL carries ≤ 1.4 A (the §3.2 boost limit)
  [design limit].

The **TPS61094** (TI, SLVSFH6C) is a buck/boost converter with supercap
management and a bypass switch from VIN to VOUT [datasheet: S23 §7.1].

- **Auto mode (EN = 1, MODE = 1).** While VIN is at least 50–150 mV above the
  boost target, VOUT follows VIN through the bypass switch. Meanwhile the cell
  is charged in buck mode at a constant, resistor-set current up to a set
  termination voltage. When VIN falls below the target, the device boosts from
  the cell and regulates VOUT [datasheet: S23 §7.1, V_BYPASS].
- **Settings.** All three are set by one resistor each, from 16 options, and are
  latched at start-up [datasheet: S23 Tables 7-1 to 7-3]:
  - OSEL = 4.75 kΩ → boost target 3.3 V;
  - VCHG = 6.65 kΩ → termination 2.5 V;
  - ICHG = 13.0 kΩ → charge current 50 mA.
- **No back-feed into V_bus.** When VIN collapses, the device opens its bypass
  and high-side switches to stop reverse current from VOUT to VIN [datasheet:
  S23 §7.3.1]. V_bus therefore decays honestly, and the PF comparator measures
  the real input, not the store.
- **Current limit.** The boost-mode high-side valley current limit is
  1.7 A minimum, 2.0 A typical, 2.6 A maximum [datasheet: S23 §6.5].
- **Bypass resistance.** 150 mΩ at 3.6 V [datasheet: S23 §6.5]. At the 534 mA
  peak this drops 80 mV [calculated], so V_SYS ≈ 3.42 V in bypass. That is
  inside the ESP32-S3 3.0–3.6 V supply range [datasheet: S1].
- **Why one 2.7 V cell.** It needs no balancing network, it uses the converter's
  native range, and a 12 F cell already holds more than the requirement
  (§3.2).
- **Why not lithium.** Not needed. A Li-ion or LiFePO4 cell would bring a
  charging-safety scope the hold-up does not justify.

Gate 2 candidates:

- **Converter:** TPS61094. Datasheet reviewed; **availability unverified**.
- **Cell:** KYOCERA AVX **SCCS30B126SRB**: 12 F, 2.7 V, +30 %/−10 %,
  Ø10 × 30 mm radial, DCL ≤ 30 µA, DC ESR (10 ms) ≤ 50 mΩ [datasheet: S15].
  **Availability unverified.** Other makes are acceptable if they meet the
  limits in §3.3.

### 3.2 Sizing from the load budget

| Phase | Load on V_SYS | Duration | Energy from the cell (η_boost 0.85 [estimate]) | Tag |
|---|---|---|---|---|
| Ride-through, everything running (Wi-Fi RX, CPU, panel at full brightness, sensors, five drives) | 0.91 W continuous worst (§2.2) | **2.0 s** (hardware maximum, §3.5) | **2.14 J** | [calculated] |
| Shutdown: calls off, persist state (≤ 0.3 s), one Wi-Fi publish (≤ 5.0 s), margin 0.2 s. Backlight off. | 0.75 W: 161 mA RX/CPU/logic = 0.53 W; drives 0.05 W; TX bursts at 20 % duty (340 mA replacing 91 mA) adding 0.16 W | 5.5 s | **4.83 J** | [calculated; TX duty estimate] |
| **Required at end of life, cold** | | | **6.97 J** | [calculated] |
| **Design requirement, × 1.25 margin** | | | **≥ 8.7 J usable** | [design limit] |

The lead's figure for the Wi-Fi publish was about 3 J. The 4.83 J here is
larger because it includes the drives, the CPU and a 20 % TX duty.

**Usable window of the cell:**

- **Top:** VCHG = 2.5 V. The termination accuracy is ±2 % [datasheet: S23
  §6.5, V_SUP_ACY], so the cell is charged to at least 2.45 V. The recharge
  hysteresis is 50–100 mV [datasheet: S23 §6.5, V_SUP_HYS], so in normal
  top-off cycling the cell can sit as low as 2.35 V (§3.7 sets "ready" with
  that in mind).
- **Bottom:** cell open-circuit voltage **1.75 V** [design limit], set by the
  boost current limit. At the 1.73 W rail peak, keeping I_SUP ≤ 1.4 A (below the
  1.7 A minimum valley limit) needs a cell terminal voltage
  ≥ 1.73 / (0.85 × 1.4) = 1.45 V [calculated]. The worst-case ESR is
  50 mΩ × 2 (end of life) × 1.5 (at 0 °C) = 0.15 Ω [datasheet: S15 for 50 mΩ
  and ≤ 200 % at end of life; × 1.5 cold is an estimate]. That adds a 0.21 V
  drop, so the open-circuit voltage must be ≥ 1.66 V. 1.75 V is chosen.

| Cell | Effective C, worst case (−10 % tolerance × 0.70 at end of life × 0.95 at 0 °C) | Usable, 2.45 → 1.75 V | vs ≥ 8.7 J |
|---|---|---|---|
| 10 F (SCCS30B106SRB) | 5.99 F | 8.80 J | margin too thin once ESR and termination tolerance are included |
| **12 F (SCCS30B126SRB)**, same Ø10 × 30 mm can | **7.18 F** | **10.6 J** | **passes, 1.51 × the 6.97 J need** |

- The **0.70** factor is the datasheet's end-of-life criterion: capacitance
  ≥ 70 % of spec after 1000 h at 65 °C and rated voltage, and after the cycle
  test [datasheet: S15].
- The **0.95** cold factor is an [estimate]. S15 shows curves only; bench P8
  measures it.
- **New, nominal 12 F, 2.5 → 1.75 V:** 19.1 J usable [calculated]. This matches
  Stefan's "about 10 J usable" at end of life.

### 3.3 Charge current and power-up inrush

- **Constant-current charge at 50 mA ± 20 %** [datasheet: S23 Table 7-3,
  ICHG; §6.5 ICHG_ACY ±20 % for ICHG ≥ 10 mA, specified at VIN = 5 V; that it
  holds at our VIN = 3.5 V is an assumption checked by bench P8]. The cell never
  sees an uncontrolled inrush, and the buck sees at most
  2.5 V × 60 mA / 0.9 ≈ **0.17 W** extra [calculated; buck-mode efficiency 0.9
  estimate].
- **Start-up.** The TPS61094 pre-charges its VOUT capacitors at 300 mA through
  the bypass switch [datasheet: S23 §6.5, I_SS]. That is milliseconds long and
  is within the buck's ≥ 800 mA rating. The AC inrush is still set by
  R_inrush into C_bulk (2.9 A peak, §2.4), not by the cell.
- **Time to charge.** From empty to 2.5 V takes 10 min for the nominal 12 F at
  50 mA. The worst case is the maximum (+30 %) 15.6 F at the minimum (−20 %)
  40 mA: **16.3 min** [calculated]. Firmware's 20 min limit before A23 (R7)
  therefore holds with 3.7 min margin. A 2 s ride-through uses ≤ 2.14 J and
  recharges in under a minute [calculated]. Charging from a fully discharged
  cell below 0.8 V is outside the ICHG test condition (V_SUP 0.8–4 V) [datasheet:
  S23 §6.5]; bench P8(a) measures it.
- **Effect on the VA budget (§2.2):** while charging at the nominal 50 mA, the
  DC input rises from 1.07 W to 1.23 W, and the AC input from 2.0 VA to
  **2.33 VA**: 117 mA rms at 20 VAC, 78 mA at 30 VAC [calculated]. At the
  +20 % charge current (60 mA): 1.27 W and **2.39 VA**, 120 mA rms at 20 VAC
  [calculated]. Both are inside the 2.5 VA and 150 mA limits. After charging,
  the cell draws only its leakage (≤ 30 µA [datasheet: S15]).
- **"Hold-up ready"** = V_SUP ≥ 2.35 V (true). At that voltage the worst-case
  cell still holds 8.8 J usable [calculated]. Firmware applies it with
  measurement tolerance and hysteresis (§3.7): ready when the measured V_SUP
  ≥ 2.39 V; not ready when it falls below 2.30 V.
  - **Calls do not wait for "ready."** The safe state does not depend on the
    cell.
  - Until ready, a C loss gets the ordered all-off but **may not** get the
    publish. Firmware then reports the outage at the next boot (control-spec
    A21).

### 3.4 Voltage and temperature derating

| Item | Rule | Tag |
|---|---|---|
| Cell voltage | Charged to 2.5 V = 93 % of the 2.7 V rating. S15 rates 2.7 V up to 65 °C, and 2.3 V up to 85 °C. | [datasheet: S15; design limit] |
| Cell temperature | ≤ **60 °C** true in service. Firmware reads the NTC at the cell and **stops charging** by asserting CHG_INH (opens Q_CELL, §3.1) at a **measured 57 °C**, resuming below a measured 52 °C; the 3 °C guard band covers the ±2.5 K NTC and ADC tolerance (§3.7). Hold-up is then "not ready" and M17 is raised. The NTC sits on the high side of its divider, so an open NTC reads hot (fails safe); a reading outside −20 to +100 °C is an NTC fault, treated as hot. | [design limit] |
| Placement | Away from the switch block, the buck and the room-temperature sensor. Coordinate with hw-mechanical. Bench TH2 measures the cell temperature at the worst steady state. | [design limit] |
| Low temperature | Operating range 0–40 °C room [assumption]. ESR × 1.5 at 0 °C is already in the 1.75 V floor. | [estimate] |
| Life | S15 gives only the qualification points: 1000 h at 65 °C and 2.7 V; 500 000 cycles; 2 years' storage at 35 °C. Each ends at ≥ 70 % C and ≤ 200 % ESR. **We claim no service life in years.** The sizing already assumes the 70 % end-of-life point. Below it, firmware detects degradation (M17), so the cell is a service item. | [datasheet: S15] |
| Overvoltage | The charger's termination is the only normal limit. As single-fault containment for a converter failure, an **independent comparator at 2.65 V opens Q_CELL** between SUP and the cell (M18). Q_CELL's body diode blocks charging but not discharge (§3.1). The comparator output is latched and readable (§5.7). | [design limit] |
| Polarity | Polarised radial cell: polarity mark on the silkscreen and in the assembly drawing; check at incoming inspection (bench §4). | [design limit] |

**Health estimate (M17).** On every boot where V_SUP starts below 0.9 V,
firmware times the constant-current charge from 0.9 V to 2.3 V:
C_est = I_CHG_cal × Δt / ΔV. The window stays inside the ICHG test range
(V_SUP ≥ 0.8 V) [datasheet: S23 §6.5].

- **Calibration is required.** I_CHG is ±20 % [datasheet: S23 §6.5], so an
  uncalibrated C_est is ±25 % and would false-alarm on a healthy end-of-life
  cell. Bench P8(a) measures each unit's I_CHG; firmware stores it as
  `I_CHG_cal`, and calibrates the V_SUP channel at two points against the DMM.
  With both, the error is ±6 % [calculated: ±0.7 % from ΔV (±5 mV at each end
  of 1.4 V, §3.7) plus ±5 % I_CHG drift with temperature and VIN [estimate]
  plus ±0.5 % for the meter].
- **Threshold.** 8.7 J usable from 2.45 → 1.75 V needs C_eff ≥ 5.92 F at 0 °C,
  which is 6.23 F at room temperature (÷ 0.95). With the ±6 % error, firmware
  raises `F_HOLDUP_DEGRADED` when **C_est < 6.6 F** [calculated]. A cell at the
  datasheet end-of-life point (12 F × 0.9 × 0.7 = 7.56 F) reads ≥ 7.1 F, so it
  does not false-alarm.
- **Uncalibrated unit** (`I_CHG_cal` absent): C_est is logged for information
  only, and M17 never raises "degraded" from it.
### 3.5 The hold-up can never keep a call on beyond the window

These are the definitions and the hardware that enforces them.

| Symbol | Value | Enforced by | Tag |
|---|---|---|---|
| **PF threshold** | V_bus < **15.0 V** falling; the comparator releases above 20 V (hysteresis in hardware). Firmware treats PF as released only after V_bus > 20 V for ≥ 1 s. 15 V on V_bus corresponds to ≈ 11.6 VAC rms at the R–C terminals. | comparator, 1 % divider and reference (±0.3 V trip, ±0.4 V release, §3.7) | [design limit] |
| Electrical loss → PF | 44 ms (20 VAC) to 130 ms (30 VAC) at the 1.23 W input, from C_bulk 220 µF decaying to 15 V | — | [calculated] |
| **Y drop on PF** | PF clears **EN_YA** at once and sets the `Y_PF` latch in hardware. Only firmware clears the latch, after the compressor min-off. | gate + latch | [design limit] |
| **T_C_LOST** (firmware) | PF continuously asserted for **1.0 s**: ordered all-off, then shutdown (§4). Firmware also reads V_bus by ADC, so a stuck comparator is cross-checked (`F_PF_HW`). | firmware | [design limit] |
| **T_HOLD_HW** (hardware) | PF continuously asserted for **1.5 s nominal, 1.2–2.0 s over tolerance** → **ARM cleared**, independently of the MCU, its clock and the PWM peripherals. | RC timer + comparator powered from V_SYS | [design limit] |
| **Ride-through window** | ≤ **2.0 s** after PF; ≤ 2.13 s after the electrical loss | the above | [calculated] |
| Store exhausted | The rail collapses. TPSI3050 secondaries pull every gate off [datasheet: S16]. | hardware | — |

**Why Y drops at once, but W1 and G ride through.** If R itself blinks (a
utility blip), the compressor contactor drops out with it. If the thermostat
kept Y requested, the contactor would re-close when power returns, after less
than the compressor min-off time. That is a short-cycle hazard to the
compressor.

- The `Y_PF` latch turns any PF event into a compressor stop that firmware must
  time out.
- W1 and G ride through. Furnace boards run their own sequence after a power
  blip [assumption: typical; not verified for MI's board].
- **Trade-off.** A dip deep enough to trip PF (≈ 11.6 VAC) but shallow enough
  for the contactor to hold costs one min-off period of cooling. That is a
  comfort cost, not a hazard.

**Timer failure modes:**

- The timer charges its capacitor from V_SYS through R. An **open capacitor**
  trips at once: ARM clears on the first PF, so it fails safe and is visible at
  P7. A **shorted capacitor** never reaches the threshold, so ARM is never
  allowed. That fails safe and is caught by the boot self-test. An **open R**
  never trips: the fail-dangerous case.
- **Single-fault cover for the open R:** firmware T_C_LOST (1.0 s). Behind
  that, the M1 watchdog: a hung MCU stops kicking, and ARM clears ≤ 1.84 s
  later.
- **Boot proof test P7.** With no call, firmware forces PF through the TEST
  input and times ARM going low. Pass band 1.2–2.0 s, otherwise `F_PF_HW`
  (ARM refused).

**In adapter mode** clearing ARM drops EN_YA and EN_YB, so the YG line goes
idle and the adapter releases within T_A_FAILSAFE ≤ 60 ms (§6.7, G9). The
worst case at the furnace terminals is therefore 2.0 s + 60 ms after PF.

### 3.6 Restart after a firmware shutdown (R1)

Firmware ends the C-loss sequence by putting the TPS61094 into true shutdown.
The question is what re-enables it when power returns. **Answer: the input
does, in hardware.** EN is driven by a single OR gate:

```
EN = VIN_OK ∨ RUN_HOLD
  VIN_OK   push-pull supervisor on V_IN35 (buck output), threshold 3.0 V falling, powered from V_IN35;
           output pulled low when unpowered
  RUN_HOLD firmware GPIO (non-strapping, glitch-free, 100 kΩ pull-down); low during reset and boot
  OR gate  single-gate logic powered from V_IN35 ∨ V_SYS through a diode-OR; 100 kΩ pull-down on EN
  V_IN35   bleeder 10 kΩ (0.35 mA), so it falls below 3.0 V promptly once the buck stops;
           the TPS61094 blocks reverse current from VOUT to VIN [datasheet: S23 §7.3.1]
```

[design limit; parts at Gate 2]. EN logic thresholds are 1.0 V high and
0.2 V low (worst case) [datasheet: S23 §6.5], so a 3.3 V logic gate drives
them with margin.

| Case | EN | Result |
|---|---|---|
| Input present (normal) | VIN_OK = 1 | Converter enabled whatever firmware does: bypass, charging, V_SYS = V_IN35. **Firmware cannot shut the converter down while the input is present.** |
| Input lost; ride-through and shutdown sequence | VIN_OK → 0; RUN_HOLD = 1 (set by firmware at boot) | Boost from the cell; firmware runs the §4 sequence. |
| Last step (§4 step (4); control-spec §2.4 step 5), input still absent | firmware releases RUN_HOLD → EN < 0.2 V with MODE high → **true shutdown** [datasheet: S23 §7.3.2] | V_SYS collapses; the cell is disconnected (leakage only). |
| **Input returns after the device went dark** | V_IN35 rises → VIN_OK = 1 → EN = 1 | Soft start [datasheet: S23 §7.3.2]: bypass, the configuration resistors are re-read, V_SYS rises, the MCU boots under the normal boot rules (all min-off timers). **No firmware involvement.** |
| Input returns during the sequence (before the last step) | VIN_OK = 1 holds EN high when RUN_HOLD is released | The device stays powered. Firmware's existing rule applies and is now the **defined path**: V_SYS has not collapsed 1.0 s after the last step → software reset → normal boot. |
| Input returns within ms of the last step | either of the two rows above | It boots either way. |
| MCU hangs with RUN_HOLD high, input absent | EN = 1 | Calls are already off (hold timer ≤ 2.0 s, M1 behind it). The converter boosts until the cell reaches its UVLO (V_SUP falling 0.6–0.7 V [datasheet: S23 §6.5]). The cell is drained, which is harmless for an EDLC. Any MCU reset drops RUN_HOLD and shuts the converter down. |
| Input lost before firmware has set RUN_HOLD (early boot) | EN = 0 when VIN_OK falls | Dark at once; no ride-through, no publish. The outputs are off anyway (ARM is not yet set at boot). |

**VIN_OK is not a power-fail detector.** PF (V_bus < 15 V) remains the only
power-fail signal for the outputs. VIN_OK only falls once the buck can no longer
hold its output, well after PF.

**Gate 2 checks:** the TPS61094 start-up with MODE following V_SYS (MODE is low
until V_SYS rises, so the device starts in forced buck mode and moves to auto
mode; the datasheet describes both start-ups [S23 §7.3.2] but not the
transition); the OR gate and supervisor parts; bench P10.

### 3.7 Measurement scaling and tolerance (R6)

**ADC basis.** ESP32-S3 ADC1 at ATTEN2 (0–1600 mV): total error ±10 mV after
the chip's calibration [datasheet: S1 Table 5-6]. That figure is for DC inputs
at 25 °C with Wi-Fi off and 100 nF at the pin [datasheet: S1 §5.5]. We add
±5 mV for temperature and Wi-Fi activity, so **±15 mV per reading**
[estimate], with ≥ 16 samples averaged and 100 nF at each pin. All analog
signals use ADC1 channels; ADC1 has 10 channels [datasheet: S1 Table 2-8:
GPIO1–GPIO10 are ADC1_CH0–CH9].

| Signal | Scaling [design limit] | Full scale | Error at the decision point [calculated] | Firmware thresholds |
|---|---|---|---|---|
| **V_bus** | 1/30 divider, 0.1 % resistors (ratio ±0.2 %) | 48 V → 1.60 V | ±0.45 V (ADC) + ±0.03 V (ratio) ≈ **±0.5 V** at 15 V | **`F_PF_HW` cross-check.** The PF comparator itself trips at 15.0 V ± 0.3 V and releases at 20.0 V ± 0.4 V (1 % divider and reference). Firmware takes the **minimum** V_bus over each 100 ms window (≥ 2 kS/s, because the 120 Hz ripple reaches ≈ 2 V p-p at full load). Disagreement = PF asserted while that minimum > **21.0 V**, or PF released while it is < **14.0 V**, for ≥ 1 s. |
| **V_AC** (R–C rms), new dedicated sense | Two signal diodes from R and C into the logic ground's bridge return, an RC filter (τ ≈ 100 ms) and a 1/20 divider (≥ 200 kΩ total; it loads only the supply terminals, not any call terminal). Average-responding: V ≈ (0.9 × V_rms − 2 V_F) / 20. | 30 VAC → ≈ 1.29 V | ±0.33 VAC (ADC) + ±0.04 VAC (ratio) + ±0.33 VAC (2 V_F spread over temperature) ≈ **±0.7 VAC** uncalibrated; **±0.3 VAC** after a one-point bench calibration at 24.0 VAC (P11). Assumes a sinusoidal supply [assumption]. | **`ac = low`:** new calls refused when the measured value is < **18.7 VAC** (so the true voltage is ≥ 18.0 VAC at the edge, uncalibrated); released above 19.2 VAC measured. |
| **V_SUP** (cell) | 1/2 divider, 0.1 % | 3.2 V → 1.60 V | ±30 mV (ADC) + ±5 mV (ratio) = **±35 mV** uncalibrated; ±5 mV after the P8 two-point calibration against the DMM [estimate] | **Ready** when measured ≥ **2.39 V** (true ≥ 2.355 V); **not ready** below **2.30 V** measured. A full cell at the worst-case 2.45 V termination reads ≥ 2.415 V and reaches ready; normal top-off cycling (true ≥ 2.35 V) reads ≥ 2.315 V and does not flicker. While "ready", the true voltage is ≥ 2.265 V, which leaves **7.4 J** usable on the worst-case cell, against the 6.97 J need (×1.06; the ×1.25 sizing margin applies at full charge). |
| **Cell NTC** | 10 kΩ NTC (R25 ±1 %, B = 3435 K ±1 %) on the **high side**, 10.0 kΩ 0.1 % on the low side, excited from V_REF = V_SYS/2 (0.1 % divider), which the ADC also measures; firmware uses the ratio | node at 60 °C ≈ 0.77 × V_REF = 1.27 V; at 100 °C ≈ 1.50 V; at −20 °C ≈ 0.19 V [calculated] | slope ≈ 9 mV/K at 60 °C → ±1.7 K (ADC) + ±0.7 K (NTC tolerance) ≈ **±2.5 K** [calculated] | Charging stops at a measured **57 °C** and resumes below **52 °C** (true ≤ 60 °C). Outside −20…+100 °C → NTC fault, treated as hot. An open NTC reads as hot. |
| **I_CHG** (for C_est) | not measured by an ADC; per-unit calibration value `I_CHG_cal` from bench P8(a) | — | ±20 % uncalibrated [datasheet: S23 §6.5]; ±5 % drift after calibration [estimate] | C_est and M17 thresholds in §3.4 |

The R–C 18 VAC threshold no longer comes from V_bus: V_bus depends on load,
ripple and the inrush-resistor drop, so it is a poor rms estimator. The V_AC
sense is added for it.

## 4. C loss and brown-out behaviour

| Situation | Electrical result | Thermostat behaviour |
|---|---|---|
| Dip shorter than the PF time (44–130 ms) | C_bulk carries it; PF not asserted | none |
| Dip or sag with PF asserted ≤ 1.0 s | The cell carries V_SYS; PF clears EN_YA and sets `Y_PF` | **no reset**; W1 and G continue. Y is stopped and restarts only after min-off. Event logged. |
| PF asserted > 1.0 s (**C loss confirmed**, T_C_LOST) | the cell carries V_SYS | **Shutdown sequence:** (1) all calls off in order: Y, then W1, then G; firmware clears REQ and ARM (≤ 0.1 s); (2) persist state and the `power_lost` event (≤ 0.3 s); (3) backlight off; one Wi-Fi QoS 1 alert publish, time-boxed at 5.0 s; (4) firmware releases RUN_HOLD; with the input still absent the TPS61094 enters true shutdown (§3.6). V_SYS collapses, and the device is dark. |
| PF > 2.0 s with firmware hung | the hardware timer clears ARM | all outputs off (watchdog M1 is the backstop) |
| Power returns during the shutdown sequence | VIN_OK holds the converter on (§3.6) | The sequence completes. The device stays powered, so firmware software-resets 1.0 s after step (4). Then a normal boot: all min-off timers start (control-spec boot rules). |
| Cell not "ready" (≤ 16.3 min after power-up, hot, or degraded) | ride-through and publish not assured | All-off is still assured by hardware. The alert may be lost, so it is reported at the next boot (A21). |
| **Adapter mode, the thermostat's C lost** | as above. The adapter stays powered from furnace R–C, so the YG line goes idle and its relays drop within T_A_FAILSAFE. | all off ≤ 2.0 s + 60 ms after PF |
| **Adapter mode, the adapter loses R–C** | the adapter relays drop at once; the thermostat may still be powered | Y and G off. W1 is under thermostat control. With FB1 (§6.6) the thermostat detects the loss at the next commanded Y or G (M19). |
| C present, R–C between 11.6 and 18 VAC | R–C sense | warning. **New calls are refused below 18 VAC** [design limit], because coil pickup is not assured. Running calls continue until PF. |
| R/C swapped at the thermostat | the bridge accepts it; PCT blocks ARM (§2.4) | commissioning fault |

**Firmware power states:**

- **powered**: hold-up ready or charging;
- **ride-through**: PF asserted, < T_C_LOST;
- **shutdown**: committed;
- **dark**.

There is no energy admission for calls, bursts or OTA. OTA's only electrical
rule: **restart only with no call active**. OTA need not wait for "hold-up
ready". If an OTA write is interrupted by a C loss, the shutdown sequence
abandons it (control-spec owns rollback).

**No RTC** (lead ruling, 2026-12-10). The hold-up does not keep time across
real outages: it shuts down after ≤ 7.5 s. Time comes from NTP after boot
(control-spec §2.9).

**Restart.** When the input returns after the device went dark, it restarts
in hardware with no firmware action (§3.6).

## 5. Output switching, interlock, read-back and fault matrix

### 5.1 Switch block

```
R ─ F1 ─ R_bus(shunt) ─[ MASTER M ]─ Rh_sw ─┬─[ S_W1 ]──────────── W1
                         TVS_M, MS          ├─[ S_Y1: QA | QB ]─── Y1 / YG   (split drive)
                                            └─[ S_G  ]──────────── G
                                              each: TVS_x, polarity-resolved CS_x
```

- Each switch is a pair of back-to-back N-MOSFETs (common source) driven by a
  TPSI3050 (three-wire mode, EN→gate off 2.4–3 µs [datasheet: S16]). The
  secondary pull-down is active, and there is a TVS across every switch.
- **The S_Y1 pair has split drive:** one TPSI3050 per MOSFET, with a common
  source node. With only QA on, current flows R→Y1 through QA's channel and QB's
  body diode, so only the **positive** half-cycle (R above the terminal)
  conducts. With only QB on, only the negative half-cycle conducts. With both on,
  the switch conducts full-wave.
  - **Direct mode:** QA and QB are driven together, so Y1 is an ordinary
    full-wave switch.
  - **Adapter mode:** QA and QB carry the Y/G code (§6.2).
- The drives can stay powered continuously, because power is not scarce. VDDP
  gating is no longer needed.
- Triacs, latching relays and photoMOS remain rejected. Electromechanical
  relays are now viable on power and may be reconsidered at Gate 2, but this
  matrix is written for the MOSFET block.

### 5.2 Enable chain (hardware)

```
MODE      = DIRECT | ADAPTER     installer link, read back; settings must agree (M12)
EN_W1  = ARM ∧ PRESENT_W1 ∧ REQ_W1 ∧ ¬REQ_Y ∧ DEADTIME_OK(Y) ∧ ¬BLOCK_W1
EN_YA  = ARM ∧ PRESENT_Y1 ∧ REQ_Y  ∧ ¬REQ_W1 ∧ DEADTIME_OK(W1) ∧ ¬BLOCK_Y1
         ∧ ¬Y_PF ∧ (DIRECT ∨ EN_YB)                                          (Y code / cooling)
EN_YB  = DIRECT  ? EN_YA
       : ARM ∧ PRESENT_Y1 ∧ REQ_G ∧ ¬BLOCK_Y1                               (G code, adapter mode)
EN_G   = ARM ∧ PRESENT_G ∧ REQ_G ∧ DIRECT ∧ ¬BLOCK_G                        (G terminal unused in adapter mode)
EN_M   = ARM ∧ PERMIT ∧ (EN_W1 ∨ EN_YA ∨ EN_YB ∨ EN_G) ∧ ¬TEST
ARM, PRESENT, PERMIT, TEST, DEADTIME_OK (t_bbm ≥ 50 ms): as v3 §8.2.
Redundant interlock (separate package): EN_W1 ∧ EN_YA → TRIP (M4).
```

- **Y-only is unrepresentable in adapter mode (G8).** EN_YA requires EN_YB, so
  the line carries none, the negative half (`fan`) or full wave (`cool`). If
  EN_YB drops, EN_YA drops in the same gate delay.
- **BLOCK_x** are per-channel hardware latches. The mismatch detectors set them
  with the scope given in §5.5; only firmware clears them, on re-arm, through
  CLR_BLK, which works only while ARM = 0 (§5.7). **Y_PF** is
  set by PF (§3.5) and cleared by firmware after the compressor min-off.
- **G with heat in adapter mode:** QB with W1 is allowed, and is not part of the
  W/Y interlock. Whether firmware ever requests G during heat is a control-spec
  decision.
- **The master conducts only while some channel is enabled.** A single shorted
  channel switch therefore cannot sustain a call.
- REQ, ARM, WDI and TEST use glitch-free, non-strapping GPIOs with pull-downs
  [datasheet: S1 Table 2-2].

### 5.3 Watchdog

TPS3430, CWD open, SET0 = SET1 = 1 strapped (never driven by a GPIO):

- lower boundary 680–920 ms, upper 1360–1840 ms [datasheet: S19 Table 8-3];
- **valid kicks land in 920–1360 ms**;
- WDO clears ARM (M1).

WDI is a plain GPIO, toggled only by the 1 s control task after a complete loop.
It is never routed to LEDC, RMT, MCPWM or the GPIO matrix, and a build-time
check enforces this.

### 5.4 Read-back and pre-close test

**Polarity-resolved senses.**

- MS (across the master) and CS_x (across each channel) are ≥ 10 MΩ strings into
  one comparator per polarity.
- Threshold ≈ 15 % of the 20 VAC minimum peak [design limit].
- SEEN± is true if that polarity was seen within t_seen = 20 ms.
- A self-test clamp forces each input to zero, and SEEN must drop.
- **TS_x (new in v4.1):** a ≥ 10 MΩ string per channel from the terminal to C,
  with the same comparator pair. With the master open, an **open** terminal
  floats up through CS_x and is seen on TS_x. A terminal with a load stays
  near C. At Gate 2 the string ratios and thresholds are chosen so that, for
  1–3 present channels at 20–30 VAC, an open terminal gives TS_x ≥ 2 × the
  threshold and a load ≤ 1 MΩ gives ≤ 0.5 × the threshold [design limit;
  bench T-F16]. Limit: an electronic input above about 1 MΩ reads as open
  (M16).
- Each half of a split pair conducts one polarity, so the expected pattern per
  channel is simply:
  - **SEEN+ expected = ¬EN_A**
  - **SEEN− expected = ¬EN_B**

  For a direct channel, EN_A = EN_B = EN_x.

**Pre-close test (PCT).** It runs before every master close and at boot, with the
master and all channels off, and takes ≤ 40 ms. Only the sense strings conduct,
so it stays within the no-call limit.

| Signature (both polarities unless stated) | Meaning | PERMIT | Response |
|---|---|---|---|
| MS seen, every present CS seen | healthy | granted | — |
| MS seen, a present CS not seen (or seen in one polarity only), its TS not seen | channel short (full- or half-wave) or TVS short. With the master open, a short pulls Rh_sw to C, so **which** channel is shorted cannot be attributed. | denied | `F_STUCK_ON` (M5) |
| MS seen, CS_x seen, **TS_x seen** | open load, open YG, adapter missing, or an input above ~1 MΩ | denied for x only | `F_OPEN_x` (M16) |
| MS not seen, CS seen | master short | denied | `F_MASTER_SHORT` (M5b) |
| Nothing seen, R–C present | every load open, or R/C swapped (§2.4) | denied | commissioning fault |
| Nothing seen, R–C absent | impossible while powered | — | `F_READBACK_HW` |
| Clamp does not clear SEEN | detector stuck | denied | `F_READBACK_HW` |

**AC reference.** The R–C sense is always present while the device is powered.
"Confirmed on" therefore no longer needs another off channel, and the v3
"unknown" state only arises from `F_READBACK_HW`.

**Limit.** Read-back proves the **thermostat's** switch state only. It cannot
see:

- load current;
- equipment running;
- the adapter relays (§6.5).

### 5.5 Fault matrix (single source; control-spec §5 aligns to it)

**TRIP** means hardware clears ARM, so every EN goes low. Re-arm authority:

- **AUTO:** firmware, after the condition clears and a PCT passes.
- **ACK:** the user or installer acknowledges, and a PCT passes.
- **INSTALLER:** service menu only.

Every re-arm applies the min-off timers. **Row IDs are kept from v3; firmware
may rely on them.** M3 is redefined, M5 is narrowed to shorts, and M13 is
retired. M16–M20 are new. The blocking scope of every row is in the table
after the matrix (Q-M2).

| ID | Fault / trigger | Trip source | Observable and threshold | Deadline (fault → all gates off) | Latch | Re-arm | Proof test | Absent or ambiguous feedback |
|---|---|---|---|---|---|---|---|---|
| **M1** | MCU hang, wrong task feeding, PWM on WDI | HW: TPS3430 WDO | no valid WDI edge in 920–1360 ms | ≤ 1.84 s after the last valid kick, + ≤ 10 µs | ARM cleared | AUTO after reboot and self-test; counts toward `F_REBOOT_LOOP` | W1, W2, W5 | WDO unreadable → ARM refused |
| **M2** | 3.3 V brown-out / POR | HW: rail supervisor | V_3V3 < V_th | ≤ 50 µs | ARM powers up cleared | AUTO (boot) | W3 | — |
| **M3** | **(redefined, v4.1)** Input power failing: C or R loss, deep sag | HW: PF comparator on V_bus → EN_YA off and `Y_PF`; HW hold timer → ARM; FW T_C_LOST | V_bus < 15 V (≈ 11.6 VAC at R–C); FW also reads V_bus by ADC | Y off ≤ 50 µs after PF. All calls off: FW at 1.0 s; **HW ARM clear 1.2–2.0 s after PF** (§3.5) | `Y_PF`; ARM cleared | AUTO when V_bus > 20 V for ≥ 1 s, then boot rules. FW clears `Y_PF` after the compressor min-off. **`F_PF_HW`: ACK** (lead ruling, R3): the ACK re-runs P7 and the ADC cross-check and re-arms only if both pass; the 3rd `F_PF_HW` within 7 days (op_time) → INSTALLER. | P3, P4, P7, P11 | ADC and comparator disagree ≥ 1 s (bands in §3.7) → `F_PF_HW`, ARM refused. Hold timer runs long → FW 1.0 s, then watchdog M1. |
| **M4** | Primary interlock fails (EN_W1 ∧ EN_YA) | HW: redundant AND, separate package | both high > 1 µs | ≤ 20 µs; 0 simultaneous conduction | ARM cleared; `F_INTERLOCK` | INSTALLER | T-F3 | — |
| **M5** | **(narrowed, v4.1)** Shorted channel FET, TVS or drive (before a call) | HW: PCT gates PERMIT | PCT: a present CS not seen and its TS not seen (§5.4) | master never closes: **0 call, 0 overlap** | `F_STUCK_ON` | ACK + PCT pass; a 2nd in 24 h → INSTALLER | T-F4a, T-F5a, T-F7a, T-F8 | the shorted channel cannot be attributed with the master open → blocks all |
| **M5b** | Shorted master, master TVS or master drive | HW: PCT | MS not seen, CS seen | no channel enabled → no call | `F_MASTER_SHORT`; ARM refused | INSTALLER | T-F6 | — |
| **M6** | Uncommanded conduction **during** another call, per polarity | HW: mismatch detector | master closed > 25 ms and, for a polarity whose EN is low, SEEN false | ≤ 25 ms | TRIP (ARM cleared); BLOCK set per scope | firmware classifies with a post-trip PCT. Short → `F_STUCK_ON_x` (ACK; a 2nd in 24 h → INSTALLER). Healthy → `F_AC_INTERRUPT` (AUTO ≤ 3 per 24 h, then ACK). | T-F5b, T-F7b, T-F15 | AC loss mid-call looks the same at first; the post-trip PCT resolves it |
| **M7** | Commanded polarity not conducting (open FET, open drive; **wrong code** in adapter mode) | HW: mismatch detector → BLOCK_x | master closed > 25 ms and, for a polarity whose EN is high, SEEN true | ≤ 25 ms (EN_x off) | **BLOCK_x only**, no ARM clear; `F_NO_RESPONSE_x` | ACK | T-F12 | a stuck-high detector also lands here; the clamp self-test separates it (`F_READBACK_HW`) |
| **M8** | Overcurrent: terminal short, **YG or a call wire shorted to C**, transformer fault | HW: bus shunt comparator | \|I_bus\| > 5 A peak (above the ≤ 3.5 A peak inrush allowance); in ADAPTER mode also the YG shunt > 100 mA peak (§6.6) | ≤ 10 µs | TRIP | INSTALLER | T-F9 (injection), AD8; YG comparator also by the FB1 self-test L3 at boot and daily (§6.6) | L3 failure → M20 |
| **M9** | Switch-block overtemperature | HW: NTC comparator | > 100 °C | ≤ 1 s | TRIP | ACK below 70 °C | TH1 | NTC open reads hot → trip |
| **M10** | Dead-time timer short | FW self-test in TEST mode | EN_W1↓ → EN_YA allowed < 45 ms | boot and daily; no call during the test | ARM refused | INSTALLER | T-F4b, I4 | — |
| **M11** | Watchdog stuck "OK" | FW boot self-test | late kick gives no WDO | at boot | ARM refused | INSTALLER | T-F2 | — |
| **M12** | PRESENT or **MODE** readback ≠ installer configuration | FW every tick | mismatch | ≤ 1 s | safe mode | INSTALLER | T-F13c, AD1 | — |
| M13 | *(retired: harvest overcurrent; no harvester)* | — | — | — | — | — | — | — |
| **M14** | TVS open | none in service | — | latent | — | — | T-F10 (overshoot ≤ 0.8 × V_DS or stop) | residual; MOSFET avalanche rating is the second line |
| **M15** | **(new; not a thermostat trip)** Adapter relay stuck or welded, decoder stuck, adapter Y/G outputs swapped | none at the thermostat (§6.5) | firmware plausibility only: room temperature moves the wrong way for ≥ 30 min with no call (control-spec owns the thresholds) | — | `F_EQUIP_PLAUSIBILITY` (warning) | ACK | AD5, AD6 (adapter side) | cannot be detected electrically. Installer fan-only / cool commissioning check. |
| **M16** | **(new)** Open load or open line: terminal not connected, YG open, adapter missing, input > ~1 MΩ | HW: PCT | TS_x seen, CS_x seen, master open | master never closes for x: 0 call | `F_OPEN_x`; BLOCK_x | ACK + PCT pass | T-F16, AD7 | a high-impedance electronic input reads as open (§5.4) |
| **M17** | **(warning)** Hold-up not ready for too long, hot or degraded. **Not raised for normal charging** (R7). | FW | charging (V_SUP < 2.39 V measured) for **> 20 min** (worst-case full charge 16.3 min, §3.3); cell NTC ≥ 57 °C measured, or NTC fault; C_est < 6.6 F on a calibrated unit (§3.4, §3.7) | — | `F_HOLDUP_DEGRADED` (warning); charging stopped (Q_CELL open) while hot | AUTO when cleared | P8, P11 | calls are not blocked: the safe state needs no store |
| **M18** | **(new)** Hold-up cell overvoltage (converter failure) | HW: OV comparator opens the series switch | V_cell > 2.65 V | ≤ 1 ms [design limit] | `F_HOLDUP_OV`; hold-up disabled | INSTALLER (service) | P9 | calls unaffected |
| **M19** | **(FB1 adopted)** Adapter feedback mismatch | FW, from the YG current comparators (§6.6) | on a commanded polarity: I < I_LINK (2 mA) → `F_ADAPTER_LINK`; I_LINK ≤ I < I_CONF (12 mA) for ≥ 3 cycles after the 50 ms pick → `F_ADAPTER_NO_OUTPUT` | ≤ 200 ms to drop the line | BLOCK_Y1 (the YG line) | ACK | AD9, AD7 | comparator faults are M20 |
| **M20** | **(new, R2)** FB1 comparator self-test failure | FW (boot, daily, every command; §6.6) | L1/L2 injection or dynamic check mismatch; L3 (YG OC) not tripping | boot: before ARM; else within 1 command | `F_FB1_SELFTEST` | L1/L2/dynamic: ACK. **L3: INSTALLER** | AD14 | L1/L2/dynamic: `confirm_scope = line` for the YG line, calls continue. L3: YG line blocked (YG–C short protection not proven). |

**No fuse credit.** No row relies on F1 or PTC1 clearing.

**Blocking scope (answers firmware Q-M2).** Hardware trips that clear ARM are
global for an instant, because the master is shared. The **latched block**
that remains after the post-trip PCT has the scope below. Firmware re-arms the
unblocked channels AUTO.

| Rows | Blocks | Reason |
|---|---|---|
| M1, M2, M3, M4, M8, M9, M10, M11, M12 | **all channels, frost heat included** | shared hardware (MCU, supply, interlock, bus, temperature, self-tests). No channel can be trusted. |
| M5; M6 attributed to W1 or the Y code (direct Y1, or QA in adapter mode) | **all channels, frost heat included** | **Safety reason:** the master is shared. Closing it for any channel re-energises the shorted one. A W1 or Y short with any other call gives uncommanded heat or cooling, or heat with cooling. At PCT the short cannot be attributed (M5), so M5 always blocks all. |
| M6 attributed to G (direct) or to the G code only (QB, adapter mode) | **G** (in adapter mode, the YG line). W1 stays available, and Y1 too in direct mode. | An uncommanded fan is benign alongside heat or cooling. Firmware must expect the fan to run whenever the master is closed. |
| M7, M16, M19 (open or not responding) | **that channel only** (M16: lead ruling confirmed); in adapter mode YG means Y and G together. Its interlock partner and frost heat remain. | An open channel cannot energise anything. **So an open Y1 input at Sun Peaks blocks only Y1, never frost heat on W1.** |
| M5b (master short) | **all channels, frost heat included** (lead ruling, 2026-12-10: no degraded frost exception) | The channel switches would be the only barrier left. |
| M15, M17; M20 at L1/L2 | none (warnings; M20 lowers `confirm_scope` to `line`) | — |
| M20 at L3 | **the YG line** (Y1 and G); W1 and frost heat remain | YG–C short protection not proven |
| M18 | none; hold-up disabled | — |

### 5.6 Overlap and no-call limit

| Case | W1 + Y overlap | Basis |
|---|---|---|
| Normal operation | **0** | hardware exclusion; t_bbm ≥ 50 ms |
| Single fault present before the call | **0** | M5 |
| Primary interlock fails | 0 conduction; both gates high ≤ 20 µs | M4 |
| Single fault starting **mid-call**, direct mode | **≤ 25 ms once**, then latched | M6 |
| Same, adapter mode, at the **furnace** terminals | **≤ 25 ms + adapter decoder release (≤ 60 ms) ≈ ≤ 85 ms once.** The adapter's own W/Y interlock (§6.4) also drops Y within ≤ 60 ms of W appearing. | M6, AD4 [design limit] |
| Double faults | not bounded | outside the contract |

**No-call limit ≤ 8 µA rms** into any non-calling terminal, at 30 VAC and 40 °C,
through all paths at once [design limit]. The basis is unchanged from v3: on
FX-E4 (220 kΩ), 1.8 V (50 % of the 3.6 V threshold) ÷ 220 kΩ = 8.2 µA
[calculated].

| Path | Allocation |
|---|---|
| Read-back strings, ≥ 10 MΩ each | ≤ 3 µA |
| Off switch (I_DSS + C_oss ≤ 50 pF) | ≤ 1 µA |
| TVS (≤ 150 pF effective) | ≤ 2 µA |
| R–C sense (≥ 30 MΩ; matters if a call wire is landed on C) | ≤ 1 µA |
| Margin | 1 µA |

The TS_x strings run from terminal to C, in parallel with the load and not in
series with it. They add no load current, and their share of the sense
currents is inside the read-back line above.

In adapter mode the limit protects the furnace W input. The adapter's YG
decoder needs ≥ 1 mA peak to respond (§6.2), which is more than 100 × the
limit.

**Residual miswire.** Any C-powered thermostat that has a call conductor landed
on its C terminal draws its supply current (~100 mA) through that load. That
can assert a call. Only installer verification prevents it. Bench C2/C3 will
document the effect (**planned, not demonstrated**).

### 5.7 Status register, latch access and fault attribution (R4, R5)

**Principles** [design limit]:

- **Reading is not a safety function.** Every hardware trip acts on its own;
  firmware reads the status only to classify, scope and report. Firmware reads
  it through a chain of parallel-in shift registers (74HC165-class, read by
  SPI, no configuration state). Two fixed bits (one 1, one 0) at the end of the
  chain detect a stuck or open read path → `F_READBACK_HW`.
- **Latches are hardware, set-dominant.** A latch stays set while its set
  condition is present, whatever the clear input does.
- **Firmware clears latches only through two dedicated strobes, each gated in
  hardware:**

| Strobe | Clears | Hardware gate | If the strobe line sticks high |
|---|---|---|---|
| **CLR_BLK** | BLOCK_W1, BLOCK_Y1, BLOCK_G, every trip-source and attribution latch, the M18 latch | effective **only while ARM = 0**, so never while anything can conduct | BLOCK latches still hold whenever ARM = 1. Found by the boot latch test below. |
| **CLR_YPF** | `Y_PF` | effective **only while PF = 0** (released) | `Y_PF` clears as soon as PF releases, so the compressor min-off after a dip rests on firmware alone. Found at boot: the P7 forced PF must leave `Y_PF` set until firmware strobes it. → `F_READBACK_HW`. |

- **PF is not a latch.** It is the live comparator output; firmware cannot
  clear it. The hold timer's trip (`TRIP_PFHOLD`) is a latch.
- **ARM** is set only by the existing re-arm sequence (§5.2).
- **Boot latch test** (TEST mode, no call): BLK_TEST sets every BLOCK, trip and
  attribution latch; firmware reads them all set, then clears them with
  CLR_BLK and reads them all clear. This proves set, hold, read and clear on
  every boot. [design limit; bench I9]

**Register map** (≈ 43 bits; six 8-bit stages):

| Group | Bits |
|---|---|
| Live | PF, VIN_OK, ARM, WDO, MODE, PRESENT_W1/Y1/G, TEST, EN_W1, EN_YA, EN_YB, EN_G, EN_M, I_LINK+, I_LINK−, I_CONF+, I_CONF− (FB1; each with a ≥ 12 ms pulse stretcher so a 4 ms poll sees every half-cycle), OV comparator |
| Latched | `Y_PF`, BLOCK_W1, BLOCK_Y1, BLOCK_G, TRIP_M4, TRIP_M8_BUS, TRIP_M8_YG, TRIP_M9, TRIP_PFHOLD, LATCH_M18 |
| **Attribution (R5)** | M6_W1+, M6_W1−, M6_Y1+, M6_Y1−, M6_G+, M6_G−, M7_W1+, M7_W1−, M7_Y1+, M7_Y1−, M7_G+, M7_G− |
| Integrity | fixed 1, fixed 0 |

**Attribution (R5).**

- **M6_x±** is set when, for channel x and that polarity, EN is low but SEEN
  is false while the master has been closed > 25 ms (uncommanded conduction).
  **M7_x±** is set when EN is high but SEEN is true (commanded but not
  conducting).
- **Y1 polarity mapping:** Y1+ is QA, and Y1− is QB. In adapter mode, Y1+ is
  the Y code and Y1− is the G code. In direct mode both are driven together.
  For W1 and G the polarity is diagnostic only.
- **Freeze.** The trip clears ARM ≤ 25 ms after the condition, the master
  opens, and the "master closed" gate drops, so no further bits can set. Every
  bit that met its condition before that is recorded. **No first-fault order
  is claimed.**

How firmware uses the bits, and the honest limits:

| Bits after a trip | Meaning | Firmware action |
|---|---|---|
| M6 on **one** channel only (one or both polarities) | that channel conducted uncommanded | post-trip PCT; scope per §5.5: W1 or Y1+ → all; G (direct) or Y1− only (adapter) → G / YG line only |
| M6 on **two or more** channels at once | not a single switch short. Most likely the common feed was lost (every CS collapses together). | check PF and V_AC: PF seen → M3. Otherwise run the post-trip PCT: healthy → `F_AC_INTERRUPT`; short signature → M5 (all) |
| M7_x± | that channel or polarity did not conduct | BLOCK_x was set by hardware; firmware records which polarity (adapter: Y1+ = Y code, Y1− = G code) |
| none, but TRIP_* set | the named trip | per its row |

- A short across a **whole** direct channel during another call collapses
  both polarities of that channel's CS, so both of its M6 bits set; it is
  attributable.
- **No M6 is possible** on Y1 during `cool` (both polarities are commanded) or
  for a master short during a call (the master is closed anyway). Those are
  found at the next PCT (M5, M5b).
- An AC interruption shorter than t_seen (20 ms) does not trip.
- **Attribution never unblocks anything by itself.** The post-trip PCT decides.

## 6. Furnace adapter board (concept)

### 6.1 What it does

| Run conductor (existing) | Thermostat side | Furnace side |
|---|---|---|
| R | R | furnace R |
| W | W1 | furnace W (direct pass-through, **not** through the adapter electronics) |
| Y | **YG** (multiplexed), on thermostat terminal Y1, MODE = ADAPTER | adapter YG input. Adapter relays drive furnace **Y** and **G** from furnace R. |
| G | **C** | furnace C (via the adapter's terminal block) |

The adapter is powered from furnace R–C. It sits inside the furnace cabinet,
low-voltage side only. **No mains wiring.**

### 6.2 Multiplex options

**Precedent.** Venstar's ACC0410 Add-A-Wire is a commercial product that lets a
5-wire thermostat use 4 wires and "add a common wire to a 4-wire system"
[source: S22]. Its wiring diagrams show:

- a thermostat-side **"Diode Y"** that joins two thermostat outputs onto one
  conductor;
- an HVAC-side accessory that restores them.

The manual limits the run to **100 ft at 18 AWG and 36 ft at 22 AWG**, and warns
that connecting the multiplexed wires to R or C may cause damage [source: S22].
It does **not** disclose the accessory's internal circuit. We infer nothing
about it beyond the topology and the limits. The ecobee PEK and Nest Power
Connector install documents could not be retrieved by automated fetch on
2026-12-10, so **no claim is made about their schemes**.

| # | Scheme | Encoding | For | Against | Decision |
|---|---|---|---|---|---|
| **1** | **Polarity half-wave, active decoder** | Off = none; **`fan` (G) = negative half (QB)**; **`cool` (Y + G) = full wave**. The positive half alone is **not a valid code**: Y-only is unrepresentable (G8) and decodes to idle. At the adapter: anti-parallel opto LEDs from YG to C, each with a series resistor; per-polarity filter. Relays: K_G (negative decoded) → G-out; K_Y1 (positive decoded) and K_Y2 (both decoded, W absent) in **series** → Y-out. All are fed from furnace R. | Simple, no protocol, fails off. The equipment sees **full AC from dry contacts**, so it is compatible with coils and electronic inputs. Same topology as the Venstar precedent. The thermostat can verify the code with its polarity senses (M7). | Only 3 states, so no O/B and no stages. Needs an active adapter with relays. A diode-like fault in the run (rare) corrupts the code. | **Recommended** |
| 2 | Polarity half-wave, **passive** diode steering into the loads | same code; adapter is two diodes only | no adapter electronics | The loads see **half-wave rectified 24 VAC**. On AC relay and contactor coils the DC component raises the current and the flux collapses each cycle, giving hum, chatter and overheating [estimate; not verified for any named coil]. Electronic inputs may sample a missing half-cycle as "off" [assumption]. Violates requirements ("must not half-energise any load"). | **Rejected** |
| 3 | Current-level coding (different thermostat-side loads) | Y / G / Y+G as three current levels | one conductor, no polarity | depends on wire resistance, temperature and transformer voltage; narrow margins | Rejected |
| 4 | Duty or phase coding (fraction of half-cycles) | e.g. 1 of 2 / 1 of 4 half-cycles | more states (could add O/B) | needs a timing decoder (MCU or timers) at the adapter; slower; more verification | Deferred |
| 5 | Digital serial link over YG | framed data, CRC | any number of outputs; telemetry back (relay state, adapter health); can detect M15 faults | adapter MCU and firmware; comms-loss fail-safe; most verification | **Deferred** (lead ruling, 2026-12-10); v2 candidate if O/B becomes a requirement |

**Scheme 1 parameters** [design limits, to be qualified on bench §6.5]:

- **Decoder input.** 4.7 kΩ in series with each opto LED gives 5.5 mA peak at
  20 VAC and 8.5 mA peak at 30 VAC [calculated]. Dissipation ≈ 0.1 W at 30 VAC
  [calculated].
- **Decode threshold.** ≥ 1 mA peak LED current. The thermostat's off-state
  ≤ 8 µA cannot decode.
- **Filter.** A polarity must be present for ≥ 3 consecutive cycles (50 ms) to
  pick its relay. It must be absent for ≥ 3 cycles to drop (release ≤ 60 ms
  including the relay).
- **Run.** ≤ 30 m of 22 AWG: 1.6 Ω per conductor [calculated], about 1.5 nF.
  The bench run simulator covers this.
- **Relays.** De-energised by default, DC coils fed from the adapter's rectified
  R–C. Contacts must switch:
  - a contactor coil: ≥ 2 A inrush at 30 VAC, inductive;
  - and a furnace-board input: possibly ≤ 1 mA, i.e. a dry circuit.

  So bifurcated or gold contacts rated for low-level loads are needed [design
  limit]. Part selection is at Gate 2.

### 6.3 Compatibility limits

| System | Supported? | Why |
|---|---|---|
| Single-stage furnace (W) + single-stage cooling (Y) + fan (G), one transformer | **Yes** (MI target) | — |
| Heat pump needing O/B | **No** | no conductor left; scheme 1 has no O/B state. The MI outdoor unit is assumed to cool on Y alone, as it does today with the Nest [assumption, unverified]. |
| Multi-stage (W2, Y2) | No | no states left |
| Separate Rc and Rh transformers | No | the adapter and thermostat need one transformer's R and C |
| Communicating or proprietary-bus equipment | No | — |
| Furnace without an accessible C terminal | No | the adapter needs furnace C |
| Zone panel inputs (dry-contact-compatible) | Possibly | the relay contacts behave like a thermostat, but untested |
| Loads that would see half-wave | **None** | in scheme 1 the equipment sees full AC from contacts. Only the adapter's decoder sees half-wave, and it is designed for it. |
| Contactor coil / fan relay on the adapter contacts | Yes | they behave as with a mechanical thermostat. Contact bounce is ordinary relay behaviour. |

### 6.4 Adapter protection and interlock

- **Fusing.** A PTC in the adapter's R feed to its own supply. The relay
  contacts' common R is fed through a separate fuse. Both are rated for the
  furnace transformer class [design limit].
- **TVS** on R–C and on the YG input. Contact-side RC or TVS suppression only if
  bench AD tests show the need, because suppression adds leakage into
  electronic inputs. The same 8 µA no-call limit applies to the adapter's Y and
  G outputs when off.
- **Hardware W/Y interlock on the adapter.** An opto senses furnace W–C. While W
  is present, the K_Y2 drive is blocked in hardware, independent of the
  thermostat. G is unaffected. This is the second, independent interlock for
  adapter mode (§5.6).
- **Series contacts for Y (G13).** Y-out closes only through K_Y1 **and**
  K_Y2. A single welded contact, or one stuck decoder channel, cannot energise
  the compressor. A single weld is latent until the next commissioning or
  service check (AD5).
- **Feedback (FB1, recommended, §6.6).** Output-sense optos and the switched
  R_SIG loads.
- **Ratings.** Ambient ≥ 70 °C inside the cabinet [assumption]; no mains-side
  parts; class-2 wiring practice.

**Installer wiring.** Label the furnace-end conductors, then:

1. The **G conductor** moves to adapter **C-out** (to the thermostat). Adapter
   **C-in** goes to furnace C.
2. The **Y conductor** goes to adapter **YG**.
3. Adapter **Y-out** and **G-out** go to furnace Y and G.
4. **W** stays on furnace W, and is also teed to the adapter W-sense.
5. **R** goes to furnace R, and is teed to adapter R.

At the thermostat: R, W1, Y1 = YG, C = the old G conductor. Set **MODE =
ADAPTER** (link) and the matching setting.

Then run the **commissioning check** with an observer at the equipment:

| Command | Expected result |
|---|---|
| fan only | blower only |
| cool | condenser + blower |
| heat | furnace sequence; **no condenser** |

### 6.5 Failure modes

| Failure | Effect | Detected by | Response |
|---|---|---|---|
| YG open, or adapter missing | no Y or G | thermostat PCT (M16: TS_Y1 seen); mid-call with FB1 (M19, `F_ADAPTER_LINK`) | `F_OPEN_Y1`: **only the YG line is blocked**; W1 and frost heat remain (§5.5 scope) |
| YG shorted to R in the wall | adapter sees full wave → **Y + G on, uncommanded** | thermostat PCT: CS not seen → M5 | fault reported; **cannot stop the equipment** (same class as an R–Y short with any thermostat). Plausibility M15. |
| YG shorted to C | the thermostat shorts R–C when it closes | M8 trip ≤ 10 µs | INSTALLER |
| C conductor open | thermostat dark | — | all off (§4) |
| C shorted to R | transformer short; the furnace fuse or transformer protection acts | not by the thermostat (dark) | installer |
| Decoder opto shorted / relay welded / driver stuck on | **Y:** needs two faults (series K_Y1 and K_Y2), so a single fault is latent. **G:** fan on, uncommanded. | Y single fault: commissioning or service check (AD5). G stuck while idle: not visible, even with FB1. | M15 plausibility; residual (fan only) |
| Decoder open, or adapter lost its R–C | Y or G never on | **with FB1: M19** (`F_ADAPTER_LINK` or `F_ADAPTER_NO_OUTPUT`) within ≤ 200 ms. Without FB1: not detectable. | BLOCK_Y1; M15 plausibility without FB1 |
| Adapter Y/G outputs swapped | fan-only runs the compressor without the blower → coil icing risk | **installer commissioning check only** | residual; the check is mandatory |
| Thermostat W1 and Y wires swapped | heat call runs cooling, and vice versa | installer check only | residual |
| Adapter W-sense open | the adapter interlock is lost; the thermostat interlock M4 remains | not detected | single fault; covered by the thermostat interlock |
| Transient or noise on YG | possible false decode | 3-cycle filter | AD3 |
| Adapter loses R–C | relays drop → Y, G off | — | all off; W still under thermostat control (fail-safe for heat is "off") |

**The thermostat must detect:**

- an open or shorted YG (PCT);
- a YG–C short (M8);
- wrong-code conduction at its own switch (M7);
- a MODE/settings mismatch (M12).

**It cannot detect** swapped adapter outputs, a latent single weld of K_Y1 or
K_Y2, or a G relay stuck while the line is idle. Those need the commissioning
check plus M15 plausibility, or scheme 5 in a later revision. With FB1 it
**does** detect link loss and outputs that fail to energise (M19).

### 6.6 Adapter feedback (G12): options and cost

The run has four conductors (R, C, W, YG), so there is no spare wire for
feedback. Any feedback must share YG.

| Option | How it works | What the thermostat learns | Cost | Decision |
|---|---|---|---|---|
| **FB0 none** | — | its own switch state only (`confirm_scope = line`) | nothing | fallback if FB1 fails bench AD9 |
| **FB1 contact-confirmed current signature** | The adapter senses each furnace output (Y-out–C, G-out–C) with an opto, which works for coils and electronic inputs alike. While Y-out is energised, it switches **R_SIG = 2.7 kΩ** across the **positive** half of its YG input; while G-out is energised, the same across the **negative** half. The thermostat measures YG current per polarity on a **10 Ω shunt** in the Y1 leg, with two comparators per polarity: **I_LINK ≥ 2 mA** (decoder present) and **I_CONF ≥ 12 mA** (output confirmed). The shunt is bypassed by a second pole of the MODE link in DIRECT mode. | **`on_confirmed` per output** while commanded. **Link loss mid-call** (YG open, adapter missing), within ≤ 3 cycles. **Adapter not driving its outputs** (adapter lost R–C, relay fails to close, decoder open). | Adapter: 2 optos, 2 small switches (opto or MOSFET), 2 × 2.7 kΩ ≥ 0.5 W. Thermostat: 1 shunt, 4 comparator channels, 2 GPIOs. ≤ 0.33 VA extra during calls (30 VAC, both halves) [calculated]. No protocol, no adapter MCU. | **Adopted** (lead ruling, 2026-12-10) |
| FB2 idle back-channel | When the line is idle, the adapter injects a polarity-coded µA signal from furnace R onto YG if an output is energised uncommanded | welded relays and stuck outputs while idle | The decoder's 4.7 kΩ input shunts the injected signal to ≪ 1 V, so it needs a switched decoder input. It also interacts with the no-call and leakage-immunity limits. More analysis needed. | Deferred |
| FB3 serial link (scheme 5) | framed data, CRC, adapter MCU | everything, including idle state and adapter health | adapter MCU and firmware, comms fail-safe, most verification | Deferred (lead ruling) |

**FB1 thresholds** [design limit; bench AD9 qualifies them]:

- **Decoder current alone:** 5.5–8.5 mA peak at 20–30 VAC, plus the opto
  tolerance.
- **With R_SIG added:** +10.5 mA (20 VAC) to +15.7 mA (30 VAC) peak
  [calculated: (V_peak − 1.2 V) / 2.7 kΩ]. The total is therefore ≥ 16 mA at
  20 VAC.
- **I_CONF = 12 mA** sits between the two: 3.5 mA above the 8.5 mA decoder
  maximum, and 4 mA below the 16 mA minimum.
- **Overcurrent.** The shunt drops ≤ 0.25 V at 25 mA [calculated]. A YG–C short
  in ADAPTER mode is limited to ≈ 4 A peak by the shunt, so it might not trip
  the 5 A bus shunt (M8). **The YG shunt therefore has its own overcurrent
  comparator at 100 mA peak, which trips M8 in ≤ 10 µs** [design limit].

**FB1 limits, stated honestly:**

- It reports only while a polarity is being driven. A welded G relay **while
  the line is idle** is not visible. A welded Y relay is contained by the
  series contacts (§6.4).
- It cannot detect **swapped adapter outputs**. The adapter would report "Y-out
  energised" truthfully while that output feeds furnace G. The commissioning
  check is still mandatory.

**FB1 comparator self-test (R2).** FB1 is the confirmation the UI shows, so a
stuck comparator must not fake `on_confirmed` or hide M19.

- **Hardware** [design limit]: firmware outputs FB_TEST[1:0] and FB_POL. They
  cross into the shunt-comparator domain on the same isolation path as the
  comparator outputs. The selected level injects a known offset at the
  comparator inputs, equivalent to a shunt current of:
  - **L1 = 6 mA** (between I_LINK 2 mA and I_CONF 12 mA);
  - **L2 = 20 mA** (between I_CONF and the 100 mA OC trip);
  - **L3 = 150 mA** (above the OC trip).

  The injection is gated in hardware by **EN_YA = EN_YB = 0**, so it can never
  fake or mask a reading during a drive.
- **Expected results** for the selected polarity: L1 → I_LINK = 1, I_CONF = 0,
  no OC; L2 → I_LINK = 1, I_CONF = 1, no OC; L3 → all three, TRIP_M8_YG latched
  and ARM cleared. The ARM clear is expected: the test runs with no call.
- **When:** at boot before the first ARM, and once a day with the line idle and
  no call pending (≤ 100 ms; firmware then re-arms with the normal sequence).
- **Every-command checks** (no extra hardware):
  - line idle: I_LINK± = I_CONF± = 0 (catches a comparator stuck high);
  - first 2 cycles (≤ 33 ms) after a polarity is driven: I_CONF = 0 for it.
    The adapter's 3-cycle filter and relay operate time mean R_SIG cannot be
    switched in yet, so a high reading is a stuck I_CONF;
  - I_LINK = 1 within 2 cycles and I_CONF = 1 within 200 ms, otherwise M19.
- **Response** (row **M20**): an L1/L2 or dynamic-check failure →
  `F_FB1_SELFTEST`; `confirm_scope` falls to `line` for the YG line; warning;
  calls continue, because the series Y contacts, not FB1, are the containment.
  An **L3 failure** means the YG overcurrent comparator is not proven. Then a
  YG–C short might not trip M8 (the 10 Ω shunt limits it below the 5 A bus
  trip, see "Overcurrent" above). So the YG line is blocked (Y1 and G); W1 and
  frost heat remain; INSTALLER re-arm.
- **Not covered by the injection: the shunt itself.** An open shunt gives no
  line current → M19 `F_ADAPTER_LINK` (fails safe). A shorted shunt also reads
  no current → M19; a YG–C short then draws the full fault current through the
  bus shunt, which trips M8 at 5 A peak.
- **Cost:** three more isolated signals, three injection resistors and
  switches.

### 6.7 Answers to control-spec gaps G8–G15

| Gap | Answer | Where |
|---|---|---|
| **G8** No Y-without-G | Y-without-G is **not representable** at either end. (a) The thermostat's hardware enable chain in ADAPTER mode makes EN_YA (positive half, Y code) require EN_YB (negative half, G code). (b) The adapter's Y output needs **both** polarities decoded: two series relay contacts (§6.4). A positive-only line (for example QB failed open) decodes to **idle**. The line states are therefore idle = none, `fan` = negative half, `cool` = full wave. Firmware sequences G first, then `cool`. The hardware makes Y-only impossible whatever the sequencing. | §5.2, §6.2, §6.4 |
| **G9** Fail-safe decode | Open line, adapter missing, thermostat reset, brown-out, watchdog, ARM clear or loss of drive → the line is not driven → both decoder channels lose current → **idle** within **T_A_FAILSAFE ≤ 60 ms at 60 Hz (≤ 70 ms at 50 Hz)**: 3-cycle drop filter plus ≤ 10 ms relay release [design limit]. A shorted line (YG–C) → no decoder current → idle at the adapter, and M8 at the thermostat. An unknown code (positive only) → idle. ARM clear forces idle in hardware, because every EN drops. **YG shorted to R** (a wall fault) decodes as `cool` and cannot be stopped by any thermostat (§6.5). | §5.2, §6.2 |
| **G10** W1 ↔ `cool` interlock | Thermostat: the hardware interlock EN_W1 vs EN_YA, t_bbm ≥ 50 ms, and the redundant AND (M4). Adapter: W-sense blocks the Y relays in hardware. Single-fault overlap at the furnace terminals: **0** for faults present before the call (PCT). **≤ 85 ms once** for a fault starting mid-call (25 ms M6 + 60 ms adapter release). The adapter's own interlock also drops Y ≤ 60 ms after W appears. | §5.6, §6.4 |
| **G11** Line read-back | (1) **Switch state:** SEEN+ / SEEN− across the Y1 pair, expected SEEN+ = ¬EN_A and SEEN− = ¬EN_B. Mismatches **trip in hardware**: M6 (uncommanded conduction) and M7 (commanded polarity not conducting), each ≤ 25 ms. (2) **Line at PCT:** TS_Y1 (YG–C) separates an open line from a shorted switch (M5 vs M16). (3) **Line current per polarity (FB1):** I_LINK and I_CONF. These are firmware checks, not hardware trips: deadline ≤ 3 cycles after the pick time (≤ 200 ms), M19. Settling: SEEN t_seen = 20 ms; the current comparators need ≥ 3 cycles after the 50 ms pick filter. | §5.4, §6.6 |
| **G12** Adapter reports decoded state | **FB1, adopted** (lead ruling). Its comparators are self-tested (R2, M20). | §6.6 |
| **G13** Containment for adapter-side faults | Y-out goes through **two series contacts** (K_Y1, positive decode; K_Y2, both polarities decoded and W absent). A single weld or a stuck decoder channel cannot energise Y. G-out uses one relay (K_G). A G weld runs the fan only: a comfort issue, not a hazard. Relays are de-energised by default, the contact common has its own fuse, and the adapter has its own W/Y interlock. A single latent weld of K_Y1 or K_Y2 is found only by the commissioning check, repeated at service (bench AD5). | §6.4, §6.5 |
| **G14** C loss and hold-up | PF at V_bus < 15 V; T_C_LOST = 1.0 s; hardware ARM clear 1.2–2.0 s; hold-up 12 F, ≥ 8.7 J usable at end of life; ordered shutdown with one 5 s publish. **Adapter link loss:** with FB1, I_LINK < 2 mA on a commanded polarity → M19, within ≤ 3 cycles. Without FB1, only at the next PCT (M16). | §3, §4, §5.5 |
| **G15** Matrix rows | M3 redefined (PF + ride-through). M5 is now "short" only, and the new **M16** is "open load / open line". New **M17** hold-up degraded, **M18** cell overvoltage, **M19** adapter feedback mismatch (FB1). M13 retired. M15 unchanged. The blocking scope for each row is in §5.5. | §5.5 |

### 6.8 Answers to control-spec v3 §5.6 (R1–R8)

| ID | Answer | Where |
|---|---|---|
| **R1** restart after true shutdown | **Hardware restart.** EN = VIN_OK ∨ RUN_HOLD. While the input is present, EN is high whatever firmware does; when it returns after the device went dark, the converter soft-starts and the MCU boots with no firmware action. If the input returns during the sequence, the converter never shuts down, and firmware's software reset 1.0 s after the last step (control-spec step 5) is the defined path. MODE is tied high to V_SYS; firmware no longer drives EN or MODE. "Hot" now opens Q_CELL instead of forced bypass. | §3.1, §3.6 |
| **R2** FB1 comparator self-test | Hardware injection at three levels (6 / 20 / 150 mA equivalent) per polarity, gated to the idle line, at boot and daily; plus per-command dynamic checks (idle = 0; I_CONF = 0 for the first 2 cycles). Failure → new row **M20**. | §6.6 |
| **R3** `F_PF_HW` re-arm class | **ACK** (lead ruling); escalates to INSTALLER at the 3rd within 7 days (op_time). The ACK re-runs P7 and the ADC cross-check, and re-arms only if both pass, so a broken hold timer cannot be acknowledged away. | §5.5 M3 |
| **R4** read/clear access | All status is readable through a shift-register chain with integrity bits. `Y_PF` and BLOCK_x are set-dominant hardware latches. Firmware clears BLOCK_x (and the trip latches) only with **CLR_BLK while ARM = 0**, and `Y_PF` only with **CLR_YPF while PF = 0**. PF is a live signal and cannot be cleared. Boot latch test proves set/hold/read/clear. | §5.7 |
| **R5** M6/M7 attribution | Twelve latched bits: M6 and M7 per channel per polarity (Y1+ = QA = Y code; Y1− = QB = G code). Frozen by the trip. One channel → attributable; two or more → treated as AC interruption or M5 after the post-trip PCT. | §5.7 |
| **R6** ADC scaling and tolerance | Table in §3.7: V_bus 1/30 (±0.5 V; `F_PF_HW` disagreement bands 14.0 / 21.0 V on the 100 ms minimum); new V_AC sense (±0.7 VAC; `ac = low` below 18.7 VAC measured, release 19.2); V_SUP 1/2 (±35 mV; ready ≥ 2.39 V, not ready < 2.30 V); cell NTC ratiometric (±2.5 K; stop 57 °C, resume 52 °C). I_CHG ±20 % [datasheet]; per-unit calibration at P8 makes C_est ±6 %, degraded below 6.6 F. | §3.4, §3.7 |
| **R7** M17 and normal charging | **Agreed.** M17 does not fire for normal charging. Its triggers are: charging for > 20 min (worst-case full charge is 16.3 min), cell hot (measured ≥ 57 °C), NTC fault, or C_est < 6.6 F on a calibrated unit. | §3.3, §5.5 M17 |
| **R8** M15 thresholds | Not electronics (lead / hw-ux). One electrical note: with FB1, P-NOCOOL can be stated as "Y-out confirmed at the adapter (FB1) for ≥ 45 min with no cooling", which excludes a dead link. FB1 cannot help P-FAN (swapped outputs report truthfully). | — |

## 7. Constraints for the architecture (replace v3 list)

1. Power only from 24 VAC R–C: C direct or C via adapter. **No stealing, no
   harvest.** Safe state on power loss = all off, in hardware, with no stored
   energy needed. A small supercap **hold-up** (§3) serves only ride-through
   and an orderly shutdown, and can never keep a call on more than 2.0 s after
   PF.
2. Input stage per §2: PTC1, TVS ≥ 45 V stand-off, inrush resistor, bridge,
   220 µF ≥ 63 V bulk, ≥ 60 V buck delivering ≥ 800 mA at 3.50 V. Hold-up:
   TPS61094-class converter, one 12 F 2.7 V cell, charged to 2.5 V at 50 mA,
   ≥ 8.7 J usable at end of life. Input ≤ 2.5 VA and ≤ 150 mA rms, including
   charging.
3. Transformer headroom check per site, before install (§2.3).
4. PF at V_bus < 15 V: Y off and `Y_PF` set at once. Firmware all-off at
   T_C_LOST = 1.0 s. A hardware hold timer, independent of the MCU, clears ARM
   1.2–2.0 s after PF. Proof-tested at boot (P7).
5. MODE link (DIRECT / ADAPTER), read back; settings must agree.
6. Switch block per §5.1, with split drive on Y1. Master conducts only while a
   channel is enabled. TVS across each switch. No fuse credit.
7. Enable chain, interlock (with a redundant package), t_bbm ≥ 50 ms, TEST mode,
   TPS3430 window watchdog fed only by the 1 s task.
8. Polarity-resolved read-back, a TS_x open-load sense per channel, PCT,
   mismatch trips, per-channel BLOCK latches; fault matrix §5.5 with its
   blocking scope (open → that channel only; short on W1 or the Y code (QA) →
   all; short on G (direct) → G only; short on the G code (QB, adapter) → the
   YG line only; master short → all, frost heat included).
9. No-call limit ≤ 8 µA rms (§5.6), including the adapter's outputs.
10. Adapter: scheme 1 (polarity half-wave, active decoder, relay outputs).
    Y-only unrepresentable at both ends. Y through two series contacts. Its own
    hardware W/Y interlock. 3-cycle decode filter; T_A_FAILSAFE ≤ 60 ms.
    Contacts suitable for both coil and dry-circuit loads. **FB1 feedback
    adopted**, with its comparator self-test (§6.6). No O/B, no multi-stage.
    Scheme 5 deferred.
11. Commissioning: installer-verified C; MODE; the fan-only / cool / heat
    observation check (adapter mode) is mandatory.
12. Debug only through an isolator when 24 VAC is connected.
13. BLE and screen are no longer energy-limited. They are limited only by the
    2.5 VA input budget and by self-heating at the sensor (bench TH2).
14. Hold-up cell ≤ 2.5 V and ≤ 60 °C true (charging stops at a measured
    57 °C by opening Q_CELL). Independent 2.65 V OV cut-off. Capacitance health
    estimate (M17, calibrated units only). The cell is a service item.
15. **(v4.2) Converter enable** EN = VIN_OK ∨ RUN_HOLD in hardware; MODE tied
    to V_SYS. The input always restarts the device (§3.6). Firmware never
    drives EN or MODE directly.
16. **(v4.2) Q_CELL** series switch between the TPS61094 SUP pin and the cell,
    opened by the OV comparator (latched) or by CHG_INH (hot); body diode
    cell → SUP (§3.1).
17. **(v4.2) Measurement:** ADC1 only; V_bus 1/30, dedicated V_AC sense 1/20,
    V_SUP 1/2, ratiometric cell NTC, per-unit I_CHG and V_SUP calibration
    (§3.7).
18. **(v4.2) Status register:** shift-register read path with integrity bits;
    set-dominant latches; CLR_BLK only while ARM = 0; CLR_YPF only while
    PF = 0; 12 attribution bits (§5.7).
19. **(v4.2) FB1 self-test injection** FB_TEST[1:0] + FB_POL, gated to
    EN_YA = EN_YB = 0 in hardware (§6.6, M20).

### 7.1 Changes other documents need (not edited here)

The v4.1 list was applied by the lead and firmware (architecture v3,
control-spec v3). v4.2 needs:

| Document | Change |
|---|---|
| `control-spec.md` §2.4 step 5 | "TPS61094 to true shutdown (EN = 0, MODE = 1)" becomes "**release RUN_HOLD**". With the input absent the converter shuts down; with it present it stays on, and the existing 1.0 s software-reset rule is the defined path (§3.6). Firmware does not drive EN or MODE. |
| `control-spec.md` §2.4 hold-up | Hot = charging stopped by opening Q_CELL (not forced bypass). Ready ≥ 2.39 V, not ready < 2.30 V (measured). Hot at measured 57 °C, resume below 52 °C; NTC outside −20…+100 °C = fault, treated as hot. C_est window 0.9 → 2.3 V with `I_CHG_cal`; degraded below 6.6 F, calibrated units only. |
| `control-spec.md` §2.4 / §5.2 M3 | `F_PF_HW` disagreement bands: PF asserted while the 100 ms minimum of V_bus > 21.0 V, or released while < 14.0 V, ≥ 1 s. Re-arm ACK (re-runs P7 and the cross-check), INSTALLER at the 3rd in 7 days. PF release qualification (> 20 V for ≥ 1 s) is firmware's; the comparator releases at 20 V. |
| `control-spec.md` `ac = low` | Use the new V_AC sense: refuse new calls below 18.7 VAC measured, release above 19.2 VAC (§3.7), not V_bus. |
| `control-spec.md` §5.2 | M17 triggers (charging > 20 min, hot, NTC fault, calibrated C_est < 6.6 F; never for normal charging). New **M20** `F_FB1_SELFTEST` (L1/L2/dynamic → `confirm_scope = line`, ACK; L3 → YG line blocked, INSTALLER). The L3 test trip of M8 is expected and not counted. M19 no longer conditional. |
| `control-spec.md` §5.3 | M5b: all channels, frost included (already ruled). M16: that channel only. Attribution use per §5.7 (one channel vs two or more). |
| `control-spec.md` boot | Boot order: shift-register integrity bits → boot latch test (BLK_TEST, CLR_BLK) → P7 (PF, `Y_PF`, hold timer) → FB1 self-test L1–L3 (adapter mode) → PCT → ARM. Daily FB1 self-test with the line idle. |
| `architecture.md` | The drift items in §7.2. |
| `requirements.md` | None. |

### 7.2 Drift check: architecture v3 summary against this file

Checked: architecture.md Power, Furnace adapter, Switching and protection
(docs/gate1 @ 9e845d7).

| # | architecture v3 says | This file | Fix |
|---|---|---|---|
| D1 | "PF and hold timer clear ARM" | PF clears **EN_YA only** and sets `Y_PF`; W1 and G continue through the ride-through. Only the hold timer (TRIP_PFHOLD), M1 and the TRIP rows clear ARM (§3.5, §5.2). | "PF turns Y off and sets Y_PF; the hold timer clears ARM." |
| D2 | "a short on W1 or the Y line blocks everything" | In adapter mode a **G-code (QB) short** blocks only the YG line, and a direct **G** short blocks only G (§5.5 scope table). Only W1, the Y code (QA) and the master block all. | Add the G exceptions. |
| D3 | "≥ 8.7 J usable at end of life and 0 °C … [calculated]" | 8.7 J is the **requirement** (6.97 J × 1.25); the calculated value is **10.6 J** at end of life and 0 °C, and 7.4 J at the "ready" threshold (§3.2, §3.7). | "≥ 8.7 J required; 10.6 J calculated." |
| D4 | "No call outlasts 2.0 s after power fail." | True at the thermostat terminals; in adapter mode the furnace terminals may see **+60 ms** (T_A_FAILSAFE, §4). | Add "(+60 ms at the furnace in adapter mode)". |
| D5 | FB1 "detect link loss within ≤ 3 cycles" | ≤ 3 cycles **after the 50 ms pick filter**; firmware drops the line ≤ 200 ms (M19, G11). | Restate. |
| D6 | "charging stops above 60 °C" | Stops at a **measured 57 °C** (true ≤ 60 °C) by opening Q_CELL (§3.4, §3.7). | Update. |
| D7 | (absent) | v4.2 hardware: EN = VIN_OK ∨ RUN_HOLD restart, Q_CELL, V_AC sense, status register and clear gating, FB1 self-test, M20. | Add a line each, or a pointer to §7 items 15–19. |
| D8 | "Unsupported: heat-pump heating (O/B), multi-stage, multiple transformers." | §6.3 also lists communicating equipment and furnaces without an accessible C terminal (adapter). | Complete the list. |

Items that match: the 24 VAC-only stance, 2.5 VA / 150 mA budget, input-stage
parts, the hold-up cell and charge settings, T_C_LOST and the shutdown order,
no RTC, scheme 1 encoding and Y-only unrepresentable, the adapter decoder and
interlock, FB1 adopted and its blind spots, scheme 5 deferred, the switch
block, watchdog, break-before-make, the overlap allowance, the no-call limit,
no frost heat after a master short, and the debug isolator.

## 8. Open items

- **Site facts:**
  - MI: furnace board, its C terminal and input types; transformer VA; spare
    conductor in the run (if there is one, use C direct and no adapter);
    outdoor-unit O/B default.
  - Sun Peaks: zone-controller inputs; same-transformer C; VA; thermostats per
    transformer.
- **Lead decisions:** none open from this file. Resolved 2026-12-10: FB1
  adopted; no frost heat after M5b; M16 blocks that channel only; no RTC;
  scheme 5 deferred; `F_PF_HW` ACK → INSTALLER after 3 in 7 days. R8 (M15
  thresholds) is not electronics.
- **Resolved by datasheet (v4.2):** TPS61094 VCHG ±2 % and ICHG ±20 %
  (§3.2, §3.3).
- **Gate 2:**
  - buck part (datasheet review);
  - PTC1 and F1 parts;
  - TVS and MOSFET parts within the leakage allocation;
  - adapter relay part (coil and dry-circuit contacts);
  - opto CTR and decoder thresholds;
  - the reference node between the logic, the senses and R–C;
  - TS_x string ratios and thresholds;
  - hold-up: Q_CELL part and its leakage, the OV cut-off, the hold-timer
    parts, VIN_OK supervisor and OR gate, start-up with MODE following V_SYS
    (§3.6), and the cell placement with hw-mechanical;
  - V_AC sense diodes (V_F spread) and the NTC part;
  - FB1 shunt, comparators, injection network and R_SIG ratings; the isolated
    path for FB_TEST;
  - shift-register chain and latch logic family.
- **Unverified:**
  - availability of TPSI3050, TPS3430, TPS61094, SCCS30B126SRB and the adapter
    relays;
  - the Schneider coil data;
  - the ecobee PEK and Nest Power Connector schemes (not retrieved).
- **Escalation:** the adapter is installed inside the furnace cabinet. That is
  a Gate 6 action with a qualified person; the scope stays low-voltage only.

## Sources

All accessed 2026-12-10. IDs are kept from v3 where reused.

| ID | Source | Used for |
|---|---|---|
| S1 | Espressif, *ESP32-S3 Series Datasheet* v2.2, Tables 2-2, 5-7. <https://documentation.espressif.com/esp32-s3_datasheet_en.pdf> | RX 88/91 mA, TX 340 mA peak, power-up glitches |
| S10 | Omron, *G7L* datasheet, Cat. No. J055-E1-15. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf> | bench coil FX-C2 |
| S13 | Schneider Electric, *8910DPA32V14*. <https://www.se.com/us/en/product/8910DPA32V14/> | bench contactor FX-C1 (coil data not published) |
| S14 | Omron, *G2R* datasheet, Cat. No. K013-E1-20. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2r.pdf> | bench coil FX-C3 |
| S15 | KYOCERA AVX, *SCC Series SuperCapacitors* TDS-SC-0001 Rev 11. <http://datasheets.kyocera-avx.com/AVX-SCC.pdf> | SCCS30B106SRB / SCCS30B126SRB ratings (C, +30 %/−10 %, DCL, ESR); 2.7 V to 65 °C, 2.3 V to 85 °C; end of life ≥ 70 % C, ≤ 200 % ESR |
| S16 | TI, *TPSI3050* SLVSGO9C. <https://www.ti.com/lit/ds/symlink/tpsi3050.pdf> | 3 kV basic isolation, I_VDDP 3.1 mA, EN→off 2.4–3 µs, secondary pull-down |
| S19 | TI, *TPS3430* SBVS366A, Table 8-3. <https://www.ti.com/lit/ds/symlink/tps3430.pdf> | watchdog window |
| S21 | TI, *LM5165* SNVSA47D. <https://www.ti.com/lit/ds/symlink/lm5165.pdf> | 150 mA output: too small for this rail |
| S23 | TI, *TPS61094* SLVSFH6C (Dec 2021). <https://www.ti.com/lit/ds/symlink/tps61094.pdf> | auto bypass/charge/boost, Tables 7-1 to 7-3 (OSEL, VCHG, ICHG), valley limit 1.7/2.0/2.6 A, bypass 150 mΩ, I_SS 300 mA, no reverse current VOUT→VIN, true shutdown |
| S22 | Venstar, *Add-A-Wire Accessory ACC0410 Installation Instructions*, P/N 88-618 Rev. 2 (02/12). <https://files.venstar.com/accessories/ACC0410ManualRev2.pdf> | commercial precedent for multiplexing two thermostat outputs on one conductor plus an HVAC-side accessory; "add a common wire to a 4-wire system"; run limits 100 ft (18 AWG) / 36 ft (22 AWG); do not connect to R or C |

Not retrieved (automated fetch failed, 2026-12-10): ecobee Power Extender Kit
install guide; Google Nest Power Connector install guide. Withdrawn v3 sources
(S2–S9, S11, S12, S17, S18, S20) remain in commit `c1e67c4`.
