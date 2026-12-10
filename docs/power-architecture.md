# Power architecture: C-powered thermostat and furnace adapter (v4.3)

Status: **Gate 1, for delta review.**
v4.1 added the supercap hold-up (Stefan's decision Q-C1, §3), the answers to
control-spec gaps G8–G15 (§6.7), adapter feedback options (§6.6) and the
per-row blocking scope for Q-M2 (§5.5).
v4.2 applied the lead's rulings of 2026-12-10 and answered control-spec v3
R1–R8 (§6.8).
**v4.3 answers Gate 1 delta review #2** (findings F17–F20, F22, F23; lead
rulings on issue #1) and control-spec v6 **R9** and **R11**. The changes are
listed in §6.9. In short:

- **F17 / R11:** a hardware **AC_FAIL** detector at the R–C input (dead-time
  floor ≤ 3.3 ms, low-peak sag detector) replaces the bus-voltage PF as the
  start of every power-loss timer. It drops Y at once, sets a **GAP** latch for
  firmware's min-off restart, and runs a shortened hold timer. Worst case from
  loss of 24 VAC at the thermostat input to de-energised load terminals:
  **≤ 1.674 s, adapter included** (§3.5).
- **F18:** a TPS3430 falling-edge WDI contract (§5.3); a V_SYS rail supervisor
  that turns every TPSI3050 off through EN while its supply is still in range,
  because the loss-of-supply turn-off has no guaranteed maximum (§5.3); a
  dedicated self-test latch so the Q-S2 re-arm cannot clear a real fault (§5.7).
- **F19:** one terminal-level fault timing and permission table (**§5.8**); an
  independent second-package interlock arbiter for M4 (§5.2); one dead time,
  **t_bbm ≥ 50 ms**; one single-fault overlap limit, **≤ 30 ms** at any
  terminal, adapter included (§5.6).
- **F20:** the adapter's Y output is fed **through the G contact**, so Y-out
  cannot be energised without G-out (§6.4); FB1 per-cycle freshness by a
  zero-cross-clocked capture frame with a cycle counter (§6.6); cooling held
  while A75 is active.
- **F22:** the hold-up is sized at the lowest "ready" voltage, with rail-side
  and cell-side energy kept separate. The cell grows to **15 F** (§3.2).
- **F23:** bench fixture and test changes are in bench-plan v5.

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
| **Hold-up** (Q-C1) | **Feasible**: one 15 F 2.7 V cell with a TPS61094 gives ≥ 9.28 J usable from the lowest "ready" voltage at end of life and 0 °C, against a 6.12 J cell-side need (1.2 s ride-through + 5.5 s shutdown with one publish; ×1.25 = 7.65 J). Hardware de-energises every load terminal ≤ 1.674 s after loss of 24 VAC at the input, adapter included (§3.5). |

## 2. C-powered input stage

### 2.1 Block

```
R ──PTC1──┬──────────────────────── (to switch block, via F1 and bus shunt; §5.1)
          │
          ├─ TVS_in (R–C) ─┐
          └─ R_inrush ─ BRIDGE ─ C_bulk 220 µF ─ BUCK (≥ 60 V in, 3.50 V, ≥ 800 mA) ─ TPS61094 ─ V_SYS
C ────────────────────────┘        │                                                   └─ hold-up cell, 15 F (§3)
                                   ├─ PF comparator: V_bus < 15 V → EN_YA off + Y_PF (backup; firmware shutdown reason)
                                   └─ R–C sense (≥ 30 MΩ) → AC reference, C-present
R, C ── own diode pair ── ACS sense (§3.5) ─ DEAD (|v| < 6.4 V for > 3.3 ms) ∨ LOWPK (no peak > 17 VAC for > 13.75 ms)
                                            = AC_FAIL → EN_YA off + GAP latch + IRQ; integrating hold timer → ARM clear 1.30–1.60 s (M3)
```

- **One supply path, plus a small hold-up.** There is no harvester and no
  steal/C changeover. The hold-up (§3) only rides through dips and funds an
  orderly shutdown. It can never hold a call beyond 1.60 s after AC_FAIL (§3.5). The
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
| Hold-up charge, only while charging (≤ 20.3 min after power-up, 15 F, §3.3) | 0.14 W nominal, 0.17 W at +20 % I_CHG | — | [calculated] |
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
                                           │      └─ Q_CELL (series switch; body diode cell → SUP) ─ C_HU (one 2.7 V EDLC cell, 15 F)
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
  native range, and a 15 F cell holds the requirement at the lowest "ready"
  voltage (§3.2).
- **Why not lithium.** Not needed. A Li-ion or LiFePO4 cell would bring a
  charging-safety scope the hold-up does not justify.

Gate 2 candidates:

- **Converter:** TPS61094. Datasheet reviewed; **availability unverified**.
- **Cell (v4.3, F22):** KYOCERA AVX **SCCT30B156SRB**: 15 F, 2.7 V,
  +30 %/−10 %, **Ø12.5 × 30 mm** radial, DCL ≤ 50 µA, DC ESR (10 ms) ≤ 35 mΩ
  [datasheet: S15]. **Availability unverified.** v4.2's SCCS30B126SRB (12 F,
  Ø10 × 30 mm) fails the ready-floor sizing (§3.2). **The can grows by 2.5 mm
  in diameter: hw-mechanical must confirm the fit.** Other makes are acceptable
  if they meet the limits in §3.3.

### 3.2 Sizing from the load budget (v4.3: at the ready floor, F22)

**Two energy figures, never mixed.** **E_rail** is energy delivered on V_SYS
(what the load uses; bench B4 measures it). **E_cell** is energy taken from the
cell = E_rail / η_boost, with η_boost = 0.85 [estimate; bench P8 measures the
real figure]. The sizing compares **E_cell** need with **E_cell** available.

| Phase | Load on V_SYS | Duration | E_rail | E_cell (÷ 0.85) | Tag |
|---|---|---|---|---|---|
| Ride-through, everything running (Wi-Fi RX, CPU, panel at full brightness, sensors, five drives) | 0.91 W continuous worst (§2.2) | **1.2 s**: firmware T_C_LOST 1.0 s after AC_FAIL, ordered all-off ≤ 0.1 s, 0.1 s margin (§3.5). The hardware window (≤ 1.60 s) is not the energy case: if firmware is hung there is no publish to fund. | 1.09 J | **1.28 J** | [calculated] |
| Shutdown: calls off, persist state (≤ 0.3 s), one Wi-Fi publish (≤ 5.0 s), margin 0.2 s. Backlight off. | 0.75 W: 161 mA RX/CPU/logic = 0.53 W; drives 0.05 W; TX bursts at 20 % duty (340 mA replacing 91 mA) adding 0.16 W | 5.5 s | 4.11 J | **4.83 J** | [calculated; TX duty estimate] |
| **Need** | | | **5.20 J** | **6.12 J** | [calculated] |
| **Design requirement, × 1.25 margin, at the lowest "ready" voltage, end of life, 0 °C** | | | | **≥ 7.65 J** | [design limit] |

**The publish is best effort.** The energy budget funds one attempt; it does
not guarantee delivery (Wi-Fi association, broker, RF). A failed or late
publish never extends a call: the hardware fail-off (§3.5) runs on its own
timer, whatever firmware is doing. Bench P4 records broker receipt for
information only.

**Usable window of the cell:**

- **Top:** VCHG = 2.5 V, termination accuracy ±2 % [datasheet: S23 §6.5,
  V_SUP_ACY], so a full cell is ≥ 2.45 V. Recharge hysteresis 50–100 mV
  [datasheet: S23 §6.5, V_SUP_HYS].
- **Ready floor (the sizing point):** firmware holds "ready" until V_SUP
  measures below 2.30 V; with the ±35 mV uncalibrated tolerance (§3.7) the
  true voltage while "ready" is **≥ 2.265 V**. A C loss can start at that
  voltage, so the need must be met from there.
- **Bottom:** cell open-circuit voltage **1.75 V** [design limit], set by the
  boost current limit. At the 1.73 W rail peak, keeping I_SUP ≤ 1.4 A (below the
  1.7 A minimum valley limit) needs a cell terminal voltage
  ≥ 1.73 / (0.85 × 1.4) = 1.45 V [calculated]. Worst-case ESR for the 15 F cell
  is 35 mΩ × 2 (end of life) × 1.5 (0 °C) = 0.105 Ω [datasheet: S15 for 35 mΩ
  and ≤ 200 % at end of life; × 1.5 cold is an estimate], a 0.15 V drop, so the
  open-circuit voltage must be ≥ 1.60 V. 1.75 V is kept.

| Cell | Effective C, worst case (−10 % × 0.70 end of life × 0.95 at 0 °C) | Usable from the ready floor, 2.265 → 1.75 V | Usable from full, 2.45 → 1.75 V | vs ≥ 7.65 J at the floor |
|---|---|---|---|---|
| 12 F (SCCS30B126SRB, Ø10 × 30) | 7.18 F | 7.42 J | 10.6 J | **fails** (×0.97) |
| **15 F (SCCT30B156SRB, Ø12.5 × 30)** | **8.98 F** | **9.28 J** | 13.2 J | **passes, ×1.21 over the design target, ×1.52 over the need** |
| 18 F (SCCT30B186SRB, Ø12.5 × 30) | 10.77 F | 11.1 J | 15.8 J | passes; DCL 55 µA; longer charge (§3.3) |

[calculated: E = C_eff × (V1² − V2²) / 2.]

- The **0.70** factor is the datasheet's end-of-life criterion: capacitance
  ≥ 70 % of spec after 1000 h at 65 °C and rated voltage, and after the cycle
  test [datasheet: S15].
- The **0.95** cold factor is an [estimate]; bench P8 measures it.
- **Alternative kept for the lead (not adopted):** keep the 12 F can and raise
  the "not ready" threshold to 2.40 V measured on calibrated units only
  (±5 mV, floor 2.395 V → 9.6 J). It fails on any uncalibrated unit, so it is
  not the default.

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
- **Time to charge (v4.3, 15 F).** From empty to 2.5 V takes 12.5 min for the
  nominal 15 F at 50 mA. The worst case is the maximum (+30 %) 19.5 F at the
  minimum (−20 %) 40 mA: **20.3 min** to 2.5 V and **19.1 min** to the ready
  threshold (2.355 V true) [calculated]. **Firmware's M17/A23 charge limit must
  move from 20 min to 25 min** (§7.1). The charge current stays at 50 mA: a
  75 mA setting would cut the time to 13.5 min but push the input to 2.47 VA
  at +20 % I_CHG, too close to the 2.5 VA limit. A 1.2 s ride-through uses
  ≤ 1.28 J and recharges in under a minute [calculated]. Charging from a fully discharged
  cell below 0.8 V is outside the ICHG test condition (V_SUP 0.8–4 V) [datasheet:
  S23 §6.5]; bench P8(a) measures it.
- **Effect on the VA budget (§2.2):** while charging at the nominal 50 mA, the
  DC input rises from 1.07 W to 1.23 W, and the AC input from 2.0 VA to
  **2.33 VA**: 117 mA rms at 20 VAC, 78 mA at 30 VAC [calculated]. At the
  +20 % charge current (60 mA): 1.27 W and **2.39 VA**, 120 mA rms at 20 VAC
  [calculated]. Both are inside the 2.5 VA and 150 mA limits. After charging,
  the cell draws only its leakage (≤ 50 µA for the 15 F cell [datasheet: S15]).
- **"Hold-up ready"**: ready when the measured V_SUP ≥ 2.39 V; not ready
  when it falls below 2.30 V (§3.7). The lowest true voltage while "ready" is
  2.265 V, where the worst-case 15 F cell holds **9.28 J** (§3.2).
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
- **Threshold (v4.3, 15 F).** 7.65 J from the ready floor (2.265 → 1.75 V)
  needs C_eff ≥ 7.40 F at 0 °C, which is 7.79 F at room temperature (÷ 0.95).
  With the ±6 % error, firmware raises `F_HOLDUP_DEGRADED` when **C_est < 8.3 F**
  [calculated]. A cell at the datasheet end-of-life point
  (15 F × 0.9 × 0.7 = 9.45 F) reads ≥ 8.88 F, so it does not false-alarm.
- **Uncalibrated unit** (`I_CHG_cal` absent): C_est is logged for information
  only, and M17 never raises "degraded" from it.
### 3.5 Loss detection and the 2.0 s terminal deadline (F17, R11)

**Requirement** (requirements.md, F17): **≤ 2.0 s from loss of 24 VAC at the
thermostat input to de-energised load terminals, adapter included.** "De-
energised" means the switched terminal (or the adapter's furnace-side output)
no longer applies R to the load. Coil mechanical release follows; bench P4
records it separately.

**v4.2 failed this** (PF after 44–130 ms, hold timer up to 2.0 s after PF, plus
60 ms adapter: ≈ 2.19 s). v4.3 starts every timer from a fast input detector
and shortens the hold timer.

#### AC_FAIL detector (hardware, new)

A dedicated sense, **ACS**, takes R and C through its own diode pair to the
logic-ground return, with a 100 kΩ load (so stray coupling cannot hold it up
when the source is gone) and a ≤ 20 µs RC filter. It is tapped at the input
terminals, before R_inrush and the bridge, so C_bulk and the cell cannot hold
it up [design limit; parts at Gate 2]. Two detectors, OR-ed:

| Detector | Condition | Threshold and tolerance | Why this value | Tag |
|---|---|---|---|---|
| **DEAD** (interruption) | \|v_RC\| below V_DEAD continuously for > t_DEAD | V_DEAD = 6.4 V instantaneous at the terminals (≈ 5.0 V at the comparator after two diode drops), ±5 %; **t_DEAD = 3.0 ms ± 10 % (2.7–3.3 ms)**, retriggerable timer | A healthy sine is below 6.4 V around each zero crossing for 0.81 ms (30 VAC) to 1.48 ms (16.5 VAC) [calculated: 2·asin(6.4/V_pk)/ω]. 2.7 ms leaves ≥ 1.2 ms margin. | [design limit] |
| **LOWPK** (sag) | no half-cycle peak above V_LOW for > t_MP | V_LOW ≡ **17.0 VAC rms ± 3 % (16.5–17.5 VAC)** on a sine; **t_MP = 12.5 ms ± 10 % (11.25–13.75 ms)**, retriggered by each rising crossing of V_LOW | Peaks recur every 8.33 ms; 11.25 ms leaves ≥ 2.9 ms margin, and any single missing or low half-cycle is caught. 17 VAC is below the 18.7 VAC `ac = low` refusal (§3.7) and 3 VAC below the 20 VAC minimum of the operating envelope. | [design limit] |

**Dropout floor (R11).** Every interruption of the R–C supply **≥ 3.3 ms**,
wherever it falls in the cycle, sets AC_FAIL within ≤ 3.3 ms + 0.1 ms of its
start [calculated]. Every sag whose peaks fall below 16.5 VAC rms-equivalent
for ≥ 13.75 ms sets it within ≤ 13.75 ms of the last good peak. An
interruption shorter than 2.7 ms is indistinguishable from a stretched zero
crossing; AC coils already ride through the natural zero crossing every
8.33 ms, so a contactor dropping out on a < 3.3 ms notch is not expected
[assumption; **bench P3 notch tests must show no coil dropout without GAP,
otherwise fail**]. A sag between a coil's must-release voltage and 16.5 VAC
releases nothing; the bench FX coils' hot must-release must be ≤ 16.0 VAC
(bench P3). Typical relay must-release figures are far lower, e.g. G7L ≥ 15 %
of rated [datasheet: S10].

**AC_FAIL acts in hardware, independently of the MCU:**

1. **EN_YA off at once** and the **GAP** latch set (set-dominant, §5.7). Y is
   de-energised ≤ 0.1 ms after AC_FAIL: logic < 1 µs, TPSI3050 EN → VDRV off
   ≤ 3 µs [datasheet: S16, tHL_VDRV], MOSFET turn-off by the active secondary
   pull-down ≤ 10 µs [estimate; bench I3]. **This is R11's preferred form:** a
   load that dropped out on a short gap can never re-pick, and GAP tells
   firmware to restart compressor min-off from the event (control-spec §2.4).
2. **IRQ** to the MCU (same line as PF).
3. Drives the **integrating hold timer** (below).

`Y_PF` (V_bus < 15 V) is kept as a second, independent Y-drop path from a
different sense; it is no longer the start of any timer. PF remains firmware's
"running on the cell" signal (shutdown vs brown-out) and the `F_PF_HW`
cross-check.

**Self-inflicted dip risk.** A contactor's inrush sags the transformer. If the
sag at the thermostat goes below 16.5 VAC for a full half-cycle, AC_FAIL drops
the Y call that caused it. This is fail-off, not a hazard, but it would stop
cooling. Bench P3 measures the sag on FX-C1 pickup from the 40 VA bench
source; if AC_FAIL fires, V_LOW is lowered (not below the FX coils' hot
must-release + 0.5 VAC) and the change comes back to review.

#### Timers

| Symbol | Value | Enforced by | Tag |
|---|---|---|---|
| **AC_FAIL** | DEAD ∨ LOWPK, above | ACS comparators and two retriggerable timers | [design limit] |
| **GAP** latch | set by AC_FAIL; cleared only by CLR_YPF while AC_FAIL = 0 and PF = 0 (§5.7); blocks EN_YA while set | hardware latch | [design limit] |
| **T_C_LOST** (firmware) | AC_FAIL continuously for **1.0 s** → ordered all-off (≤ 0.1 s). Then **PF asserted** (running on the cell) → shutdown sequence (§4); **PF released** (a brown-out: the buck still runs) → stay up, `ac = low`, calls refused until AC_FAIL has been clear ≥ 1 s and V_AC ≥ 19.2 VAC | firmware | [design limit] |
| **T_HOLD_HW** (hardware) | Integrator charged while AC_FAIL is asserted, discharged ≥ 10 × more slowly while it is clear. From rest, continuous AC_FAIL trips it in **1.30–1.60 s** (1.45 s ± 10 %) → `TRIP_PFHOLD` latch → **ARM cleared**. Repeated dips accumulate, so a chopped loss cannot keep it from tripping; a dip after a recent one trips sooner (safe direction). Independent of the MCU, its clock and the PWM peripherals; powered from V_SYS. | RC integrator + comparator | [design limit; ±10 % from 1 % R, ≤ 5 % C0G/film C and the comparator reference over 0–40 °C, parts at Gate 2] |
| **V_SYS supervisor** | V_SYS < 3.10 V ± 1.5 % → ARM cleared and every EN low (M2, §5.3). An empty or missing cell therefore ends every call as soon as the rail falls. | supervisor | [design limit] |

#### Worst-case chain to the load terminals

Loss of 24 VAC **at the thermostat input** at t = 0. The worst case is a C-only
loss (thermostat C open, furnace R still live): the loads stay powered through
the thermostat's switches, and only the thermostat's own timers end the call.
If R is lost instead, the loads lose their supply at once.

| Step | Direct mode | Adapter mode (furnace terminals) | Source |
|---|---|---|---|
| Loss → AC_FAIL | ≤ 13.75 ms (LOWPK worst; DEAD ≤ 3.3 ms for a clean break) | same | [design limit] |
| AC_FAIL → Y terminal de-energised | ≤ 0.1 ms | + T_A_FAILSAFE ≤ 60 ms (EN_YA drops only the Y code; the line falls to `fan` and the adapter releases K_Y1/K_Y2) | §3.5, §6.7 G9 |
| AC_FAIL → ARM cleared (W1, G, YG line) | ≤ 1.60 s (T_HOLD_HW max) | same | [design limit] |
| ARM clear → switch off | ≤ 0.02 ms (logic + 3 µs TPSI3050 + MOSFET) | + T_A_FAILSAFE ≤ 60 ms | [datasheet: S16; estimate] |
| **Total, Y** | **≤ 13.9 ms** | **≤ 73.9 ms** | [calculated] |
| **Total, W1 and G** | **≤ 1.614 s** | **≤ 1.674 s** (W1 is a direct pass-through: ≤ 1.614 s) | [calculated] |
| Margin to 2.0 s | ≥ 386 ms | **≥ 326 ms (16 %)** | [calculated] |
| Normal path (firmware T_C_LOST + ordered off) | ≈ 1.11 s | ≈ 1.17 s | [calculated] |
| Cell empty or missing | V_SYS collapses → supervisor ≤ 50 µs after V_SYS < 3.10 V | + 60 ms | §5.3 |

**Single faults in the chain:**

- **Hold timer open R** (never trips): firmware T_C_LOST ends the calls at
  ≈ 1.11 s. Proof-tested at every boot (P7). A hung MCU **and** an open R is a
  double fault; M1 then clears ARM ≤ 1.84 s after the last kick, which can be
  more than 2.0 s after the loss — stated, not claimed.
- **Hold timer open or shorted C:** trips at once (fail-off) or never lets
  ARM set (caught at boot).
- **ACS diode or comparator failed "AC present":** the detector never fires.
  PF (V_bus < 15 V, 44–130 ms) is the backup start for firmware (T_C_LOST from
  PF) and drops Y via `Y_PF`; the hardware hold timer is not started, so the
  W1/G deadline then rests on firmware (≈ 1.13–1.23 s) with the rail supervisor
  behind it. Found at boot: P7 forces AC_FAIL through TEST and checks GAP, the
  IRQ and the hold timer; the fast tick cross-checks AC_FAIL against V_AC
  (`F_PF_HW` bands extended, §3.7).
- **ACS failed "AC absent":** Y never runs and ARM clears after 1.45 s →
  fail-off; firmware sees AC_FAIL with a healthy V_AC → `F_PF_HW`.

**Why Y drops at once but W1 and G ride through.** If R itself blinks, the
compressor contactor drops out with it, and would re-close when power returns,
after less than the compressor min-off. The GAP latch makes any input gap a
compressor stop that firmware must time out. W1 and G ride through up to
T_C_LOST; furnace boards run their own sequence after a power blip
[assumption: typical; not verified for MI's board]. A dip that sets AC_FAIL
but would not have dropped the contactor costs one min-off of cooling: a
comfort cost, not a hazard.

**Sustained brown-out.** Below 16.5–17.5 VAC AC_FAIL stays set, so every call
ends: Y at once, the rest at T_C_LOST (firmware) or T_HOLD_HW. The device stays
up on the buck if V_bus holds; calls resume under the normal re-arm and min-off
rules once the input recovers.

**Timer proof test P7 (boot, no call).** Firmware forces AC_FAIL through TEST
and checks: EN_YA low, GAP set, IRQ seen, and ARM low after **1.30–1.60 s**
(timed from the forced edge). Otherwise `F_PF_HW` (ARM refused).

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
| MCU hangs with RUN_HOLD high, input absent | EN = 1 | Calls are already off (hold timer ≤ 1.60 s after AC_FAIL, M1 behind it). The converter boosts until the cell reaches its UVLO (V_SUP falling 0.6–0.7 V [datasheet: S23 §6.5]). The cell is drained, which is harmless for an EDLC. Any MCU reset drops RUN_HOLD and shuts the converter down. |
| Input lost before firmware has set RUN_HOLD (early boot) | EN = 0 when VIN_OK falls | Dark at once; no ride-through, no publish. The outputs are off anyway (ARM is not yet set at boot). |

**VIN_OK is not a power-fail detector.** AC_FAIL (§3.5) is the power-fail
signal for the outputs, with PF as its backup. VIN_OK only falls once the buck
can no longer hold its output, well after both.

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
| **V_AC** (R–C rms), new dedicated sense | Two signal diodes from R and C into the logic ground's bridge return, an RC filter (τ ≈ 100 ms) and a 1/20 divider (≥ 200 kΩ total; it loads only the supply terminals, not any call terminal). Average-responding: V ≈ (0.9 × V_rms − 2 V_F) / 20. | 30 VAC → ≈ 1.29 V | ±0.33 VAC (ADC) + ±0.04 VAC (ratio) + ±0.33 VAC (2 V_F spread over temperature) ≈ **±0.7 VAC** uncalibrated; **±0.3 VAC** after a one-point bench calibration at 24.0 VAC (P11). Assumes a sinusoidal supply [assumption]. | **`ac = low`:** new calls refused when the measured value is < **18.7 VAC** (so the true voltage is ≥ 18.0 VAC at the edge, uncalibrated); released above 19.2 VAC measured. **AC_FAIL cross-check (v4.3):** AC_FAIL asserted ≥ 1 s while V_AC ≥ 19.0 VAC measured, or AC_FAIL clear ≥ 1 s while V_AC < 15.0 VAC measured → `F_PF_HW`. |
| **ACS** (AC_FAIL detector, §3.5) | comparator thresholds only; not an ADC signal | — | V_LOW ±3 % (1 % divider, 1 % reference, ±0.3 V for two diode V_F over temperature on 22.6 V peak) [calculated]; t_MP and t_DEAD ±10 % [design limit] | Hardware only. Firmware reads AC_FAIL (live) and GAP (latched) in the status chain. |
| **V_SUP** (cell) | 1/2 divider, 0.1 % | 3.2 V → 1.60 V | ±30 mV (ADC) + ±5 mV (ratio) = **±35 mV** uncalibrated; ±5 mV after the P8 two-point calibration against the DMM [estimate] | **Ready** when measured ≥ **2.39 V** (true ≥ 2.355 V); **not ready** below **2.30 V** measured. A full cell at the worst-case 2.45 V termination reads ≥ 2.415 V and reaches ready; normal top-off cycling (true ≥ 2.35 V) reads ≥ 2.315 V and does not flicker. While "ready", the true voltage is ≥ 2.265 V, which leaves **9.28 J** usable on the worst-case 15 F cell, against the 6.12 J cell-side need and the 7.65 J design requirement (§3.2). |
| **Cell NTC** | 10 kΩ NTC (R25 ±1 %, B = 3435 K ±1 %) on the **high side**, 10.0 kΩ 0.1 % on the low side, excited from V_REF = V_SYS/2 (0.1 % divider), which the ADC also measures; firmware uses the ratio | node at 60 °C ≈ 0.77 × V_REF = 1.27 V; at 100 °C ≈ 1.50 V; at −20 °C ≈ 0.19 V [calculated] | slope ≈ 9 mV/K at 60 °C → ±1.7 K (ADC) + ±0.7 K (NTC tolerance) ≈ **±2.5 K** [calculated] | Charging stops at a measured **57 °C** and resumes below **52 °C** (true ≤ 60 °C). Outside −20…+100 °C → NTC fault, treated as hot. An open NTC reads as hot. |
| **I_CHG** (for C_est) | not measured by an ADC; per-unit calibration value `I_CHG_cal` from bench P8(a) | — | ±20 % uncalibrated [datasheet: S23 §6.5]; ±5 % drift after calibration [estimate] | C_est and M17 thresholds in §3.4 |

The R–C 18 VAC threshold no longer comes from V_bus: V_bus depends on load,
ripple and the inrush-resistor drop, so it is a poor rms estimator. The V_AC
sense is added for it.

## 4. C loss and brown-out behaviour

| Situation | Electrical result | Thermostat behaviour |
|---|---|---|
| Notch < 2.7 ms | nothing detected (indistinguishable from a zero crossing) | none; bench P3 shows no coil dropout |
| Gap ≥ 3.3 ms, or a sag below 16.5 VAC for ≥ 13.75 ms, recovering in < 1.0 s | AC_FAIL: EN_YA off and GAP set in hardware; C_bulk or the cell carries V_SYS | **no reset**; W1 and G continue. Y is stopped; firmware restarts Y min-off from the GAP event time and clears GAP after it (control-spec §2.4). Event logged. **This is expected operation, not a fault.** |
| AC_FAIL continuously ≥ 1.0 s with **PF asserted** (**C loss confirmed**, T_C_LOST) | the cell carries V_SYS | **Shutdown sequence:** (1) all calls off in order: Y, then W1, then G; firmware clears REQ and ARM (≤ 0.1 s); (2) persist state and the `power_lost` event (≤ 0.3 s); (3) backlight off; one Wi-Fi QoS 1 alert publish, **best effort**, time-boxed at 5.0 s; (4) firmware releases RUN_HOLD; with the input still absent the TPS61094 enters true shutdown (§3.6). |
| AC_FAIL ≥ 1.0 s with **PF released** (brown-out: the buck still runs) | the buck carries V_SYS | ordered all-off; device stays up; `ac = low`; calls refused until AC_FAIL has been clear ≥ 1 s and V_AC ≥ 19.2 VAC |
| AC_FAIL ≥ 1.30–1.60 s with firmware hung | the hardware hold timer clears ARM | all outputs off (§3.5 chain: ≤ 1.674 s from the loss, adapter included) |
| Power returns during the shutdown sequence | VIN_OK holds the converter on (§3.6) | The sequence completes. The device stays powered, so firmware software-resets 1.0 s after step (4). Then a normal boot: all min-off timers start (control-spec boot rules). |
| Cell not "ready" (≤ 19.1 min after power-up, hot, or degraded) | ride-through and publish not assured | All-off is still assured by hardware (AC_FAIL, hold timer, V_SYS supervisor). The alert may be lost, so it is reported at the next boot (A21). |
| **Adapter mode, the thermostat's C lost** | as above. The adapter stays powered from furnace R–C, so the YG line goes to `fan` at AC_FAIL and idle at ARM clear; its relays drop within T_A_FAILSAFE. | Y-out off ≤ 74 ms; all off ≤ 1.674 s from the loss |
| **Adapter mode, the adapter loses R–C** | the adapter relays drop at once; the thermostat may still be powered | Y and G off. W1 is under thermostat control. FB1 shows `no_output` (I_LINK without I_CONF) on the next driven cycle → M19. |
| C present, R–C between 17 and 18.7 VAC | V_AC sense | warning. **New calls are refused below 18.7 VAC measured**, because coil pickup is not assured. Running calls continue unless AC_FAIL fires. |
| R/C swapped at the thermostat | the bridge accepts it; PCT blocks ARM (§2.4) | commissioning fault |

**Firmware power states:**

- **powered**: hold-up ready or charging;
- **ride-through**: AC_FAIL asserted, < T_C_LOST;
- **brown-out**: AC_FAIL ≥ T_C_LOST, PF released; calls off, device up;
- **shutdown**: committed (AC_FAIL ≥ T_C_LOST and PF asserted);
- **dark**.

There is no energy admission for calls, bursts or OTA. **OTA's only electrical
rule: the restart happens only in control-spec §2.5's no-pending-demand idle
state** (every channel `NOT_CALLING`, no pending demand on any channel
including frost and fan overrun, no commissioning step or daily self-test
running, ARM settled), never in ride-through, brown-out or shutdown. OTA need
not wait for "hold-up ready". If an OTA write is interrupted by a C loss, the
shutdown sequence abandons it (control-spec owns rollback).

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
Primary interlock (package 1):
EN_W1p = ARM ∧ PRESENT_W1 ∧ REQ_W1 ∧ ¬REQ_Y ∧ DEADTIME_OK(Y) ∧ ¬BLOCK_W1
EN_YAp = ARM ∧ PRESENT_Y1 ∧ REQ_Y  ∧ ¬REQ_W1 ∧ DEADTIME_OK(W1) ∧ ¬BLOCK_Y1
         ∧ ¬Y_PF ∧ ¬GAP ∧ ¬AC_FAIL ∧ (DIRECT ∨ EN_YB)                       (Y code / cooling)
EN_YB  = DIRECT  ? EN_YA
       : ARM ∧ PRESENT_Y1 ∧ REQ_G ∧ ¬BLOCK_Y1                               (G code, adapter mode)
EN_G   = ARM ∧ PRESENT_G ∧ REQ_G ∧ DIRECT ∧ ¬BLOCK_G                        (G terminal unused in adapter mode)
Independent arbiter (package 2, own RC timers, v4.3, M4):
EN_W1  = EN_W1p ∧ ¬STRETCH(EN_YAp, t_inh2)
EN_YA  = EN_YAp ∧ ¬STRETCH(EN_W1p, t_inh2)
         STRETCH(x, t) = x, or x was high within the last t;  t_inh2 = 30 ms ± 15 % (25.5–34.5 ms)
         TRIP_M4 = EN_W1p ∧ EN_YAp for > 1 µs  →  ARM cleared
EN_M   = ARM ∧ PERMIT ∧ (EN_W1 ∨ EN_YA ∨ EN_YB ∨ EN_G) ∧ ¬TEST
DEADTIME_OK(x): x's REQ has been low for ≥ t_bbm.   t_bbm = 60 ms ± 15 % (51–69 ms): guaranteed ≥ 50 ms.
ARM, PRESENT, PERMIT, TEST: as v3 §8.2.
```

- **One dead time, everywhere (F19): t_bbm ≥ 50 ms guaranteed** (nominal
  60 ms ± 15 %) [design limit]. M10, bench I1 and bench I4 all use the same
  pass line: measured ≥ 50 ms. The arbiter's t_inh2 is **not** a dead time
  claim; it is the backstop that holds when the primary fails, and it is only
  tested for "≥ 25 ms and no overlap" (T-F3).
- **M4 (F19): an independent inhibit, not just a detector.** v4.2 had only a
  redundant AND that detected EN_W1 ∧ EN_YA and tripped ≤ 20 µs later, while
  claiming zero conduction. That claim was unsupported: the gates could both be
  high for up to 20 µs. v4.3 adds the **arbiter in a second logic package**
  with its own RC timers. Each final enable requires the other channel's
  primary enable to have been low for t_inh2. If the primary interlock fails
  and both primary outputs go high together, **both final enables stay low**
  (fail-off; no priority needed). If W1 is requested while Y runs, Y's primary
  enable is still high, so W1 is held off. The detector trips M4 ≤ 20 µs
  later. **Zero overlap is a design target until bench T-F3 demonstrates it**
  (simultaneous and staggered primary-failure injections, gate captures on both
  TPSI3050 outputs). Until then the M4 claim is the single-fault limit of §5.6:
  ≤ 30 ms.
- **AC_FAIL and GAP gate EN_YAp** directly (§3.5), so a gap or sag drops the Y
  code without firmware.
- **Y-only is unrepresentable in adapter mode (G8).** EN_YA requires EN_YB, so
  the line carries none, the negative half (`fan`) or full wave (`cool`). If
  EN_YB drops, EN_YA drops in the same gate delay.
- **BLOCK_x** are per-channel hardware latches. The mismatch detectors set them
  with the scope given in §5.5; only firmware clears them, on re-arm, through
  CLR_BLK, which works only while ARM = 0 (§5.7). **Y_PF** (set by PF) and
  **GAP** (set by AC_FAIL) are cleared by firmware after the compressor
  min-off, with CLR_YPF (§5.7).
- **G with heat in adapter mode:** QB with W1 is allowed, and is not part of the
  W/Y interlock. Whether firmware ever requests G during heat is a control-spec
  decision.
- **The master conducts only while some channel is enabled.** A single shorted
  channel switch therefore cannot sustain a call.
- REQ, ARM, WDI and TEST use glitch-free, non-strapping GPIOs with pull-downs
  [datasheet: S1 Table 2-2].
- **Selective permit (M16, F19).** PERMIT is global and means "the PCT found
  no short". An open channel (M16) sets its own BLOCK_x, so EN_x stays low and
  the master may still close for the other channels. v4.2's "PERMIT denied for
  x only" wording is replaced by this.

### 5.3 Watchdog, rail supervisor and drive turn-off contract (F18)

**TPS3430 facts** [datasheet: S19]: CWD open, SET0 = SET1 = 1 strapped (never
driven by a GPIO). Window lower boundary tWDL = 680 / 800 / 920 ms, upper
boundary tWDU = 1360 / 1600 / 1840 ms (min / typ / max). **Only a falling WDI
edge is a kick.** A falling edge earlier than tWDL, or none before tWDU,
asserts WDO. Minimum WDI pulse 50 ns; WDI is ignored during power-up until
tRST expires. WDO clears ARM (M1).

**v4.2 bug (F18).** v4.2 "toggled" WDI once per 1 s tick. That gives a falling
edge only every 2 s, outside the window: the watchdog would fire in normal
operation.

**WDI waveform contract (v4.3)** [design limit]:

| Item | Requirement | Margin to the datasheet |
|---|---|---|
| Idle level | WDI **low** between kicks (pull-down; low during reset and boot) | — |
| Kick | one pulse per valid fast tick: drive high, hold **10–100 µs**, drive low. Exactly **one falling edge per tick**. | ≥ 200 × the 50 ns minimum pulse |
| Edge spacing (falling to falling) | target **1000 ms**; firmware never emits an edge **< 950 ms** after the previous one (it waits) | 30 ms after tWDL max 920 ms |
| Late tick | if the next valid kick would fall **> 1300 ms** after the previous edge, firmware emits no edge and lets WDO fire | 60 ms before tWDU min 1360 ms |
| First kick after boot | after tRST, and only after the first complete fast tick | per S19 |
| Source | the control task's GPIO write only; no LEDC/RMT/MCPWM/GPIO-matrix route (build-time check) | — |

Fault outcomes: WDI stuck low or high, or the task hung → no falling edge →
WDO ≤ 1840 ms after the last edge. PWM, an ISR toggling it or a doubled kick →
an edge < 680 ms after the previous one → WDO at once; an edge 680–920 ms
apart may or may not fire (datasheet band), so the contract keeps every edge
≥ 950 ms apart. Bench W1–W6 test each case.

**Rail supervisor and TPSI3050 loss-of-supply (F18).** The TPSI3050's EN
turn-off is specified (EN falling → VDRV 10 %: 2.5 typ, **3 µs max**
[datasheet: S16, tHL_VDRV]), but its turn-off on loss of the primary supply is
only a typical **100 µs** with no maximum [datasheet: S16, tHL_VDRV_PD], so it
is not relied on. Instead:

- **Supervisor:** V_SYS < **3.10 V ± 1.5 % (3.05–3.15 V)**, push-pull, delay
  ≤ 20 µs [design limit; part at Gate 2] → ARM cleared and every EN forced low
  through the enable logic (M2). 3.15 V is 84 mV below the TPS61094 boost
  regulation minimum (3.3 V − 2 % = 3.234 V [datasheet: S23]).
- **The EN path acts while VDDP is still in its recommended range** (≥ 3.0 V
  [datasheet: S16]), so the 3 µs EN turn-off applies. That needs the rail to
  take longer to fall from 3.05 V to 3.0 V than supervisor + logic + 3 µs
  (≤ 25 µs). With **C_SYS ≥ 1000 µF** on V_SYS and the 534 mA peak load, the
  slew is ≤ 0.53 V/ms, so the 50 mV takes ≥ 94 µs [calculated].
- **Second line:** the TPSI3050's own loss-of-supply turn-off (100 µs typical,
  bench I3 measures it for information). **Third line:** the secondary's active
  pull-down and the gate resistor.
- **Claim:** M2 de-energises every switch **≤ 50 µs** after V_SYS crosses the
  supervisor threshold, through the EN path only.
- **False-trip check:** load steps (TX bursts, backlight) in boost mode must not
  dip V_SYS below 3.15 V; bench P8(e) measures the minimum.

### 5.4 Read-back and pre-close test

**Polarity-resolved senses.**

- MS (across the master) and CS_x (across each channel) are ≥ 10 MΩ strings into
  one comparator per polarity.
- Threshold ≈ 15 % of the 20 VAC minimum peak [design limit].
- SEEN± is true if that polarity was seen within t_seen = 18–22 ms (v4.3 tolerance). The mismatch detectors act only once the master has been closed > t_gate = 22.5–27.5 ms, which must exceed one 16.7 ms cycle plus margin so every off channel has been seen in both polarities (§5.8).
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
| MS seen, a present CS not seen (or seen in one polarity only), its TS not seen | channel short (full- or half-wave) or TVS short. With the master open, a short pulls Rh_sw to C, so **which** channel is shorted cannot be attributed. **This includes a persistent G short:** the "G only" scope of M6 (§5.5) applies only when the post-trip PCT is healthy. | denied | `F_STUCK_ON` (M5) |
| MS seen, CS_x seen, **TS_x seen** | open load, open YG, adapter missing, or an input above ~1 MΩ | granted; **BLOCK_x set** (x stays off; the master may close for the others) | `F_OPEN_x` (M16) |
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
| **M1** | MCU hang, wrong task feeding, PWM or extra edges on WDI | HW: TPS3430 WDO | no falling WDI edge in 920–1360 ms, or an edge < 680 ms after the previous (§5.3) | ≤ 1.84 s after the last valid kick, + ≤ 10 µs | ARM cleared | AUTO after reboot and self-test; counts toward `F_REBOOT_LOOP` | W1–W6 | WDO unreadable → ARM refused |
| **M2** | V_SYS brown-out / POR / empty cell | HW: rail supervisor (§5.3) | V_SYS < 3.10 V ± 1.5 % | ≤ 50 µs, through EN while VDDP ≥ 3.0 V | ARM powers up cleared | AUTO (boot) | W3, I3, P8(e) | — |
| **M3** | **(redefined, v4.3)** Input power failing: C or R loss, gap, deep sag | HW: **AC_FAIL** (§3.5) → EN_YA off, GAP set, IRQ; HW integrating hold timer → ARM; FW T_C_LOST. Backup: PF (V_bus < 15 V) → `Y_PF` | AC_FAIL: \|v\| < 6.4 V for > 3.3 ms, or no peak > 16.5–17.5 VAC for > 13.75 ms | Y ≤ 0.1 ms after AC_FAIL. All calls: FW at 1.0 s; **HW ARM clear 1.30–1.60 s after AC_FAIL**; **≤ 1.674 s from loss to de-energised terminals, adapter included** (§3.5) | GAP, `Y_PF`, `TRIP_PFHOLD`; ARM cleared | AUTO when AC_FAIL has been clear ≥ 1 s and V_AC ≥ 19.2 VAC, then boot rules. FW clears GAP/`Y_PF` after the compressor min-off. **`F_PF_HW`: ACK** (R3): re-runs P7 and the cross-checks; 3rd within 7 days (op_time) → INSTALLER. | P3, P4, P7, P11 | AC_FAIL vs V_AC, or PF vs V_bus, disagree ≥ 1 s (bands in §3.7) → `F_PF_HW`, ARM refused. Hold timer runs long → FW 1.0 s, then M1. |
| **M4** | Primary interlock fails (EN_W1p ∧ EN_YAp) | HW: **independent arbiter**, package 2 (§5.2), plus detector | both primary enables high > 1 µs | detector ≤ 20 µs → ARM clear. Arbiter: both final enables held low. **0 overlap is a design target until T-F3 demonstrates it**; until then ≤ 30 ms (§5.6). | ARM cleared; `TRIP_M4`; `F_INTERLOCK` | INSTALLER | T-F3 | — |
| **M5** | **(narrowed, v4.1)** Shorted channel FET, TVS or drive (before a call) | HW: PCT gates PERMIT | PCT: a present CS not seen and its TS not seen (§5.4) | master never closes: **0 call, 0 overlap** | `F_STUCK_ON` | ACK + PCT pass; a 2nd in 24 h → INSTALLER | T-F4a, T-F5a, T-F7a, T-F8 | the shorted channel cannot be attributed with the master open → blocks all |
| **M5b** | Shorted master, master TVS or master drive | HW: PCT | MS not seen, CS seen | no channel enabled → no call | `F_MASTER_SHORT`; ARM refused | INSTALLER | T-F6 | — |
| **M6** | Uncommanded conduction **during** another call, per polarity | HW: mismatch detector | for a polarity whose EN is low, SEEN false (t_seen 18–22 ms), once the master has been closed > t_gate (22.5–27.5 ms) | **≤ 28 ms** fault → terminal de-energised (§5.8) | TRIP (ARM cleared); BLOCK set per scope | firmware classifies with a post-trip PCT. Short persists → M5 signature → **all blocked** (cannot attribute). Healthy and M6 on one channel → `F_STUCK_ON_x` with the §5.5 scope (ACK; 2nd in 24 h → INSTALLER). Healthy and M6 on ≥ 2 channels, or GAP set → `F_AC_INTERRUPT` (AUTO ≤ 3 per 24 h, then ACK). | T-F5b, T-F7b, T-F15 | AC loss mid-call looks the same at first; GAP and the post-trip PCT resolve it |
| **M7** | Commanded polarity not conducting (open FET, open drive; **wrong code** in adapter mode) | HW: mismatch detector → BLOCK_x | for a polarity whose EN is high, SEEN true, once the master has been closed > t_gate | ≤ 28 ms (EN_x off) | **BLOCK_x only**, no ARM clear; `F_NO_RESPONSE_x` | ACK | T-F12 | a stuck-high detector also lands here; the clamp self-test separates it (`F_READBACK_HW`) |
| **M8** | Overcurrent: terminal short, **YG or a call wire shorted to C**, transformer fault | HW: bus shunt comparator | \|I_bus\| > 5 A peak (above the ≤ 3.5 A peak inrush allowance); in ADAPTER mode also the YG shunt > 100 mA peak (§6.6) | ≤ 10 µs | TRIP (`TRIP_M8_BUS` / `TRIP_M8_YG`) | INSTALLER | T-F9 (threshold injection) **and** T-F9R (real limited-source short), AD8; YG comparator also by the FB1 self-test L3 (§6.6), which latches `TRIP_TEST`, not `TRIP_M8_YG` | L3 failure → M20 |
| **M9** | Switch-block overtemperature | HW: NTC comparator | > 100 °C | ≤ 1 s | TRIP | ACK below 70 °C | TH1 | NTC open reads hot → trip |
| **M10** | Dead-time timer short | FW self-test in TEST mode (no ARM clear, no latch) | REQ_W1↓ → DEADTIME_OK(W1) measured **< 50 ms** (the single t_bbm line, §5.2) | boot and daily; no call during the test | ARM refused | INSTALLER | T-F4b, I1, I4 | — |
| **M11** | Watchdog stuck "OK" | FW boot self-test | late kick gives no WDO | at boot | ARM refused | INSTALLER | T-F2 | — |
| **M12** | PRESENT or **MODE** readback ≠ installer configuration | FW every tick | mismatch | ≤ 1 s | safe mode | INSTALLER | T-F13c, AD1 | — |
| M13 | *(retired: harvest overcurrent; no harvester)* | — | — | — | — | — | — | — |
| **M14** | TVS open | none in service | — | latent | — | — | T-F10 (overshoot ≤ 0.8 × V_DS or stop) | residual; MOSFET avalanche rating is the second line |
| **M15** | **(new; not a thermostat trip)** Adapter relay stuck or welded, decoder stuck, adapter Y/G outputs swapped | none at the thermostat (§6.5) | firmware plausibility only: room temperature moves the wrong way for ≥ 30 min with no call (control-spec owns the thresholds) | — | `F_EQUIP_PLAUSIBILITY` (warning) | ACK | AD5, AD6 (adapter side) | cannot be detected electrically. Installer fan-only / cool commissioning check. |
| **M16** | **(new)** Open load or open line: terminal not connected, YG open, adapter missing, input > ~1 MΩ | HW: PCT | TS_x seen, CS_x seen, master open | master never closes for x: 0 call | `F_OPEN_x`; BLOCK_x | ACK + PCT pass | T-F16, AD7 | a high-impedance electronic input reads as open (§5.4) |
| **M17** | **(warning)** Hold-up not ready for too long, hot or degraded. **Not raised for normal charging** (R7). | FW | charging (V_SUP < 2.39 V measured) for **> 25 min** (worst-case 15 F to ready 19.1 min, full 20.3 min, §3.3); cell NTC ≥ 57 °C measured, or NTC fault; C_est < 8.3 F on a calibrated unit (§3.4, §3.7) | — | `F_HOLDUP_DEGRADED` (warning); charging stopped (Q_CELL open) while hot | AUTO when cleared | P8, P11 | calls are not blocked: the safe state needs no store |
| **M18** | **(new)** Hold-up cell overvoltage (converter failure) | HW: OV comparator opens the series switch | V_cell > 2.65 V | ≤ 1 ms [design limit] | `F_HOLDUP_OV`; hold-up disabled | INSTALLER (service) | P9 | calls unaffected |
| **M19** | **(FB1 adopted)** Adapter feedback mismatch | FW, from fresh FB1 frames (§6.6) | on a commanded polarity: I < I_LINK (2 mA) → `F_ADAPTER_LINK`; I_LINK ≤ I < I_CONF (12 mA) for ≥ 3 fresh cycles after the 50 ms pick → `F_ADAPTER_NO_OUTPUT`. **Early I_CONF** after a rest ≥ T_REST → drive stopped, idle self-test: pass → `F_ADAPTER_STUCK_x`; fail → M20 (§6.6) | ≤ 200 ms to drop the line | BLOCK_Y1 (the YG line); `STUCK_G`: warning only (fan runs, cannot be stopped) | ACK | AD9, AD7, AD15, AD17 | comparator faults are M20; stale frames (CYC not advancing with ZC_OK) → M20 |
| **M20** | **(new, R2)** FB1 comparator self-test failure | FW (boot, daily, every command; §6.6) | L1/L2 injection mismatch; a dynamic check that the idle self-test then confirms; stale frames; L3 (YG OC) not latching `TRIP_TEST` | boot: before ARM; else within 1 command | `F_FB1_SELFTEST` (A75 at L1/L2/dynamic) | L1/L2/dynamic: ACK. **L3: INSTALLER** | AD14, AD16 | **L1/L2/dynamic (A75): `confirm_scope = line`; W1 and G (fan) continue; cooling is held** (lead ruling F20) until the self-test passes, unless AD15 validates the Y-through-G chain and the lead rules otherwise. L3: YG line blocked (YG–C short protection not proven). |

**No fuse credit.** No row relies on F1 or PTC1 clearing.

**Blocking scope (answers firmware Q-M2).** Hardware trips that clear ARM are
global for an instant, because the master is shared. The **latched block**
that remains after the post-trip PCT has the scope below. Firmware re-arms the
unblocked channels AUTO.

| Rows | Blocks | Reason |
|---|---|---|
| M1, M2, M3, M4, M8, M9, M10, M11, M12 | **all channels, frost heat included** | shared hardware (MCU, supply, interlock, bus, temperature, self-tests). No channel can be trusted. |
| M5; M6 attributed to W1 or the Y code (direct Y1, or QA in adapter mode) | **all channels, frost heat included** | **Safety reason:** the master is shared. Closing it for any channel re-energises the shorted one. A W1 or Y short with any other call gives uncommanded heat or cooling, or heat with cooling. At PCT the short cannot be attributed (M5), so M5 always blocks all. |
| M6 attributed to G (direct) or to the G code only (QB, adapter mode), **with a healthy post-trip PCT** (intermittent fault) | **G** (in adapter mode, the YG line). W1 stays available, and Y1 too in direct mode. | An uncommanded fan is benign alongside heat or cooling. Firmware must expect the fan to run whenever the master is closed. **If the G short persists, the mandatory PCT before every close shows the M5 signature and blocks all channels** (§5.4); the G-only scope cannot outlive a persistent short. |
| M7, M16, M19 (open or not responding) | **that channel only** (M16: lead ruling confirmed); in adapter mode YG means Y and G together. Its interlock partner and frost heat remain. | An open channel cannot energise anything. **So an open Y1 input at Sun Peaks blocks only Y1, never frost heat on W1.** |
| M5b (master short) | **all channels, frost heat included** (lead ruling, 2026-12-10: no degraded frost exception) | The channel switches would be the only barrier left. |
| M15, M17 | none (warnings) | — |
| M20 at L1/L2/dynamic (A75) | **cooling only** (lead ruling F20): W1 and fan remain; `confirm_scope = line` | FB1 cannot confirm G-out, so the compressor could run without proven airflow |
| M20 at L3 | **the YG line** (Y1 and G); W1 and frost heat remain | YG–C short protection not proven |
| M18 | none; hold-up disabled | — |

### 5.6 Overlap and no-call limit

**One single-fault overlap limit (v4.3, F19): W1 and Y energised together for
≤ 30 ms, once, latched, at any thermostat or furnace terminal, adapter
included** [design limit]. v4.2's 85 ms adapter figure is withdrawn.

| Case | W1 + Y overlap at the terminals | Basis |
|---|---|---|
| Normal operation | **0** | hardware exclusion; t_bbm ≥ 50 ms |
| Single fault present before the call | **0** | PCT (M5) |
| Primary interlock fails | design target **0** (arbiter, §5.2); claimed ≤ 30 ms until T-F3 | M4 |
| Single fault starting **mid-call**, direct mode | **≤ 28 ms once**, then latched | M6 (§5.8) |
| W1 switch shorts during `cool`, adapter mode | **≤ 27 ms** at the furnace: the adapter's W-sense drops K_Y2 in ≤ 1 half-cycle detect + ≤ 10 ms release (§6.4), independent of the thermostat's M6 path (≤ 28 ms + 60 ms) | §6.4, AD4 |
| Y-code (QA) short during heat, adapter mode | **0** at the furnace: Y-out needs both polarities for 50 ms **and** W absent; the W-sense holds K_Y2 off | §6.4 |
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
| **CLR_YPF** | `Y_PF` and **GAP** | effective **only while PF = 0 and AC_FAIL = 0** | they clear as soon as the input recovers, so the compressor min-off after a dip rests on firmware alone. Found at boot: the P7 forced AC_FAIL/PF must leave GAP and `Y_PF` set until firmware strobes. → `F_READBACK_HW`. |
| **CLR_TEST** (v4.3, Q-S2) | **`TRIP_TEST` only** | effective only while ARM = 0 **and** FB_TEST = 00 | `TRIP_TEST` never latches; the next L3 test fails → M20 (INSTALLER). It cannot clear any other latch. |

- **PF and AC_FAIL are not latches.** They are live outputs; firmware cannot
  clear them. GAP and the hold timer's trip (`TRIP_PFHOLD`) are latches.
- **Self-test latch (v4.3, Q-S2).** While FB_TEST = L3 (which is gated to
  EN_YA = EN_YB = 0), the YG overcurrent comparator sets **`TRIP_TEST`**
  instead of `TRIP_M8_YG`, and clears ARM as before. With both YG drives off
  no real YG current can flow, so a real YG overcurrent cannot coincide with
  the test. Every other trip source (bus OC, M9, M4, hold timer, WDO, BLOCK_x,
  attribution) keeps its own latch, which **CLR_TEST cannot clear**. Firmware
  snapshots the chain before and after; if anything other than `TRIP_TEST` is
  new or was already set, the normal row and re-arm class apply (control-spec
  Q-S2). The M10 test sets no latch and clears no ARM (§5.5).
- **ARM** is set only by the existing re-arm sequence (§5.2).
- **Boot latch test** (TEST mode, no call): BLK_TEST sets every BLOCK, trip and
  attribution latch; firmware reads them all set, then clears them with
  CLR_BLK and reads them all clear. This proves set, hold, read and clear on
  every boot. [design limit; bench I9]

**Register map** (≈ 43 bits; six 8-bit stages):

| Group | Bits |
|---|---|
| Live | PF, **AC_FAIL**, VIN_OK, ARM, WDO, MODE, PRESENT_W1/Y1/G, TEST, EN_W1, EN_YA, EN_YB, EN_G, EN_M, OV comparator. (FB1 bits moved to their own frame, below.) |
| Latched | `Y_PF`, **GAP**, BLOCK_W1, BLOCK_Y1, BLOCK_G, TRIP_M4, TRIP_M8_BUS, TRIP_M8_YG, **TRIP_TEST**, TRIP_M9, TRIP_PFHOLD, LATCH_M18 |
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
- **FB1 frame (v4.3, R9, F20)** — separate from this chain; see §6.6:
  `I_LINK+, I_LINK−, I_CONF+, I_CONF−, CYC[2:0], ZC_OK`, read on its own SPI.
- **Freeze.** The trip clears ARM ≤ 28 ms after the condition, the master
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
- An AC interruption shorter than t_seen (18–22 ms) does not trip M6, but any
  interruption ≥ 3.3 ms sets GAP (§3.5).
- **Attribution never unblocks anything by itself.** The post-trip PCT decides.

### 5.8 Terminal-level fault timing and permission (F19; single table for firmware)

Times run from the fault to **de-energised load terminals** (thermostat
terminal; adapter mode adds the furnace-side output). "Allowed after" is the
latched permission once firmware has classified the event; the re-arm class is
per §5.5. Every row has a bench test.

| # | Fault | Phase | Detection (signal, threshold) | Deadline: thermostat terminal / furnace terminal (adapter) | W1+Y overlap | Allowed after | Re-arm | Test |
|---|---|---|---|---|---|---|---|---|
| 1 | Any switch or TVS short (W1, Y code, G, G code) | before the call | PCT: present CS not seen, TS not seen | never energised / never | 0 | **nothing** (cannot attribute) | ACK; 2nd in 24 h INSTALLER | T-F4a, T-F5a, T-F7a, T-F8 |
| 2 | Master short | before the call | PCT: MS not seen, CS seen | n/a (channels still gate) | 0 | **nothing**, frost heat included | INSTALLER | T-F6 |
| 3 | Open load / open YG / adapter missing | before the call | PCT: TS_x seen | x never energised | 0 | everything except x (YG line = Y and G together) | ACK + PCT | T-F16, AD7 |
| 4 | W1 switch shorts | during `cool` (direct) | M6: SEEN false on W1 > t_seen | ≤ 28 ms (W1 and Y via ARM) | ≤ 28 ms | **nothing** | ACK | T-F5b |
| 4a | W1 switch shorts | during `cool` (adapter) | as 4; adapter W-sense independently | thermostat ≤ 28 ms / furnace Y-out ≤ 27 ms (W-sense), all ≤ 88 ms | ≤ 27 ms at the furnace | **nothing** | ACK | T-F5b, AD4 |
| 5 | Y switch / Y code (QA) shorts | during heat (direct) | M6 on Y1 | ≤ 28 ms | ≤ 28 ms | **nothing** | ACK | T-F7b |
| 5a | Y code (QA) shorts | during heat (adapter) | M6 on Y1+ | Y-out never energised (needs both codes for 50 ms and W absent) | 0 | **nothing** | ACK | T-F7b, AD4 |
| 6 | G switch / G code (QB) shorts | during a call | M6 on G / Y1− | ≤ 28 ms | n/a | post-trip PCT healthy (intermittent): everything except G / YG line. PCT shows a short (persistent): **nothing** | ACK | T-F15 |
| 7 | Commanded polarity open (FET, drive, wrong code) | at close / mid-call | M7 | that channel never or no longer energised: ≤ 28 ms | 0 | everything except x | ACK | T-F12 |
| 8 | Primary interlock fails | at the request | M4 detector; arbiter holds both | 0 (target) / ≤ 30 ms claimed until T-F3 | 0 target | **nothing** | INSTALLER | T-F3 |
| 9 | Dead-time timer short | boot / daily test | M10: measured < 50 ms | not armed | 0 | **nothing** | INSTALLER | T-F4b, I1, I4 |
| 10 | Overcurrent (terminal or YG to C) | any | M8: 5 A bus / 100 mA YG | ≤ 10 µs + switch-off | 0 | **nothing** | INSTALLER | T-F9, T-F9R, AD8 |
| 11 | Input gap ≥ 3.3 ms or sag < 16.5 VAC ≥ 13.75 ms, recovering | any call | AC_FAIL → GAP | Y ≤ 0.1 ms / Y-out ≤ 74 ms; W1 and G continue | 0 | everything; **Y after min-off from the GAP time** | AUTO (firmware clears GAP after min-off) | P3, AD13 |
| 12 | Loss of 24 VAC at the input (C or R–C) | any call | AC_FAIL ≥ 1.0 s (FW) / hold timer | Y ≤ 13.9 ms / 74 ms; W1, G ≤ 1.614 s / ≤ 1.674 s | 0 | after recovery: everything, all min-off | AUTO | P4, P7 |
| 13 | V_SYS collapse (cell empty) | any | M2 supervisor | ≤ 50 µs after V_SYS < 3.10 V / + 60 ms | 0 | after boot: everything | AUTO | P8(e), I3 |
| 14 | MCU hang / bad WDI | any | M1: TPS3430 | ≤ 1.84 s after the last kick / + 60 ms | 0 | after reboot: everything | AUTO; reboot-loop rule | W1–W6 |
| 15 | Switch block hot | any | M9 > 100 °C | ≤ 1 s | 0 | **nothing** | ACK below 70 °C | TH1 |
| 16 | Adapter: link lost / no output | while driven | M19 on fresh FB1 frames | line dropped ≤ 200 ms (adapter releases ≤ 60 ms later) | 0 | everything except the YG line | ACK | AD7, AD9 |
| 17 | Adapter: K_G open | `fan` or `cool` commanded | no I_CONF− → M19; Y-out cannot energise (fed through K_G) | compressor never runs without G-out | 0 | everything except the YG line | ACK | AD15 |
| 18 | Adapter: output energised without drive (welded K_G, YG–R) | at the next command after rest | early I_CONF → idle self-test passes → `F_ADAPTER_STUCK_x` | thermostat stops driving at once; **a weld or YG–R cannot be stopped by the thermostat** | 0 (W-sense still blocks K_Y2 during heat) | STUCK_Y / YG–R: everything except the YG line; STUCK_G: warning | ACK | AD17, AD5 |
| 19 | FB1 comparator fault (A75) | idle / dynamic | M20 L1/L2 / dynamic | — | 0 | W1, fan; **cooling held** | ACK | AD14, AD16 |
| 20 | YG OC comparator fault (L3) | boot / daily | M20 L3: `TRIP_TEST` does not latch | — | 0 | W1 only (YG line blocked) | INSTALLER | AD14 |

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
- **K_G carries G-out and Y-out (v4.3, §6.4).** Its contact must be rated for
  the blower relay plus the contactor coil inrush together (≥ 3 A inrush,
  ≥ 1.5 A continuous at 30 VAC, inductive) [design limit].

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
  thermostat. G is unaffected. **Timing (v4.3):** W detected within one half-cycle
  (≤ 8.3 ms + ≤ 8.3 ms filter, so ≤ 16.7 ms) and K_Y2 released ≤ 10 ms later:
  **Y-out off ≤ 27 ms after W appears** [design limit; relay part at Gate 2;
  bench AD4]. This is the second, independent interlock for adapter mode
  (§5.6).
- **Series contacts for Y, fed through G (G13; v4.3, F20).** The contact chain
  is:

  ```
  furnace R ─ F_contacts ─ K_G ─┬─ G-out (furnace G)
                                └─ K_Y1 ─ K_Y2 ─ Y-out (furnace Y)
  ```

  - Y-out closes only through K_Y1 **and** K_Y2, so a single welded contact or
    one stuck decoder channel cannot energise the compressor. A single weld is
    latent until the next commissioning or service check (AD5).
  - **Y-out is fed from the G-out node.** An open or non-closing K_G therefore
    removes Y-out as well: the compressor cannot run unless G-out is energised
    (F20, "Y requires G" as a physical interlock, not an inference from Y-out).
    A welded K_G runs the fan, as before. Bench **AD15** validates this.
  - The G-out proof is the G-out sense opto on the G-out node itself (§6.6),
    not derived from Y-out.
  - **Limit:** this proves R is applied to the furnace G terminal. It does not
    prove the blower runs (an open G wire beyond the adapter, a failed blower
    relay or motor).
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
| Decoder opto shorted / relay welded / driver stuck on | **Y:** needs two faults (series K_Y1 and K_Y2), so a single fault is latent. **G:** fan on, uncommanded. | Y single fault: commissioning or service check (AD5). G welded: not visible while the line is idle; **found at the next command** as early I_CONF− after a rest (§6.6) → `F_ADAPTER_STUCK_G`. | warning; residual (fan only) |
| **K_G open or not closing** | no G-out, and (v4.3) **no Y-out**: Y is fed through K_G | FB1: no I_CONF on either polarity → M19 `no_output` | YG line blocked; compressor never runs without G-out (AD15) |
| Decoder open, or adapter lost its R–C | Y or G never on | **with FB1: M19** (`F_ADAPTER_LINK` or `F_ADAPTER_NO_OUTPUT`) within ≤ 200 ms. Without FB1: not detectable. | BLOCK_Y1; M15 plausibility without FB1 |
| Adapter Y/G outputs swapped | fan-only runs the compressor without the blower → coil icing risk | **installer commissioning check only** | residual; the check is mandatory |
| Thermostat W1 and Y wires swapped | heat call runs cooling, and vice versa | installer check only | residual |
| Adapter W-sense open | the adapter interlock is lost; the thermostat interlock (primary + arbiter) remains | not detected | single fault; covered by the thermostat interlock |
| YG shorted to R while idle | adapter decodes `cool`: Y-out and G-out on, uncommanded | PCT (M5 signature); FB1 early I_CONF at the next command | **the thermostat cannot stop it**; installed use stays held (no ARM) until an installer clears the wiring |
| Transient or noise on YG | possible false decode | 3-cycle filter | AD3 |
| Adapter loses R–C | relays drop → Y, G off | — | all off; W still under thermostat control (fail-safe for heat is "off") |

**The thermostat must detect:**

- an open or shorted YG (PCT);
- a YG–C short (M8);
- wrong-code conduction at its own switch (M7);
- a MODE/settings mismatch (M12).

**It cannot detect** swapped adapter outputs, a latent single weld of K_Y1 or
K_Y2, or a G relay stuck **while the line is idle** (it is found at the next
command, §6.6). Those need the commissioning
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

**FB1 limits, stated honestly (v4.3, F20):**

- **What each bit proves.** `I_LINK` proves current flows through the line and
  the decoder input LEDs, which are **line-powered**: an adapter that has lost
  its own R–C still draws I_LINK. `I_CONF` proves the adapter switched R_SIG,
  which it does only when its **output-sense opto** sees voltage on that output
  node (G-out for the negative half, Y-out for the positive half). Neither bit
  proves contact position beyond that node, nor that the equipment runs.
- **Idle blind spot.** With the line idle nothing is measured. A welded G relay
  is found at the **next** command, by the early-I_CONF rule below. A welded Y
  relay is contained by the series contacts (§6.4).
- It cannot detect **swapped adapter outputs**; the commissioning check stays
  mandatory.
- **YG shorted to R** is an externally asserted `cool` that no thermostat can
  stop; it is reported, and installed use stays held.

**Per-cycle freshness (v4.3, F20).** v4.2 used ≥ 12 ms pulse stretchers read by
a 4 ms poll. The reviewer is right that this is ambiguous: a stretched bit can
be counted twice, and a bit stuck high looks like fresh evidence. v4.3
replaces the stretchers with a **zero-cross-clocked capture frame** in the
shunt-comparator domain [design limit; logic at Gate 2]:

- Per polarity, a capture flip-flop sets if its comparator is high at any time
  during that polarity's half-cycle.
- At each positive-going zero crossing of the R–C reference, the four captured
  bits are transferred to the output register, the capture flip-flops are
  reset, and a **3-bit cycle counter CYC** increments. **ZC_OK** is set while
  zero crossings arrive (cleared if none for 25 ms).
- **Frame (8 bits):** `I_LINK+, I_LINK−, I_CONF+, I_CONF−, CYC[2:0], ZC_OK`.
- **Firmware rule:** a frame is **fresh evidence** only if CYC advanced by
  exactly 1 since the last counted frame. CYC unchanged = same cycle (not
  counted again). CYC advanced by > 1 = cycles missed (logged; the missed
  cycles count as no evidence). **CYC not advancing for > 2 cycles (33 ms)
  while ZC_OK = 1, or ZC_OK = 0 while V_AC is normal → stale path → M20.**
  A comparator stuck high therefore gives "1" on every fresh frame, which the
  idle and early-I_CONF checks catch; it can never be mistaken for a frame
  that did not update.
- **R9 (bit access path):** the frame is read on a **dedicated SPI host**
  (SPI3, three pins: CS, SCK, MISO through the domain's digital isolator), not
  shared with the status chain, so the IRAM ISR (every 4 ms) reads it with no
  bus arbitration. One 8-bit read at ≥ 1 MHz takes < 10 µs. Firmware's
  four-GPIO preference cannot carry CYC and ZC_OK; eight parallel GPIOs would,
  but cost five more pins through the isolator. SPI is recommended.

**Release and restart semantics (v4.3, F20).**

- The decoder holds its outputs for its 3-cycle drop filter plus relay release
  (≤ 60 ms) after drive stops, and the 3-cycle pick filter means a rapid
  off → on may never release the relays.
- **Rest rule:** the "I_CONF = 0 in cycles 1–2" check applies to a polarity
  only if it has been undriven for **≥ T_REST = 200 ms** before the new drive
  [design limit]. Otherwise the check is skipped and logged (`fb1_restart`).
- **Early I_CONF after a full rest** (I_CONF = 1 in cycle 1 or 2): the line
  monitor ISR clears the REQ for that drive at once, then firmware runs the
  idle L1/L2 self-test:
  - **pass** (comparators good) → the adapter output was energised without
    drive: a welded relay or an external source →
    `F_ADAPTER_STUCK_G` (fan: warning, cannot be stopped) or
    `F_ADAPTER_STUCK_Y` (YG line blocked, ACK);
  - **fail** → M20 (A75).
- **"Calls continue" under A75 (reconciled).** The ISR clears REQ on any
  dynamic failure; after the idle self-test, under A75 **W1 and the fan
  continue, cooling is held** (lead ruling F20). Cooling may resume under A75
  only if AD15 validates the Y-through-G chain and the lead rules so.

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
  no OC; L2 → I_LINK = 1, I_CONF = 1, no OC; L3 → all three, **`TRIP_TEST`**
  latched (not `TRIP_M8_YG`, §5.7) and ARM cleared. The ARM clear is expected:
  the test runs with no call. Firmware clears `TRIP_TEST` with CLR_TEST and
  re-arms under control-spec Q-S2 only if nothing else latched.
- **When:** at boot before the first ARM, and once a day with the line idle and
  no call pending (≤ 100 ms; firmware then re-arms with the normal sequence).
- **Every-command checks** (no extra hardware; fresh frames only):
  - line idle: I_LINK± = I_CONF± = 0 (catches a comparator stuck high);
  - first 2 fresh cycles after a polarity is driven, **if it rested
    ≥ T_REST**: I_CONF = 0 for it (otherwise the early-I_CONF rule above);
  - I_LINK = 1 within 2 fresh cycles and I_CONF = 1 within 200 ms, otherwise
    M19.
- **Response** (row **M20**): an L1/L2 or confirmed dynamic-check failure →
  `F_FB1_SELFTEST` (A75); `confirm_scope` falls to `line` for the YG line;
  **W1 and fan continue, cooling is held** (above).
  An **L3 failure** means the YG overcurrent comparator is not proven. Then a
  YG–C short might not trip M8 (the 10 Ω shunt limits it below the 5 A bus
  trip, see "Overcurrent" above). So the YG line is blocked (Y1 and G); W1 and
  frost heat remain; INSTALLER re-arm.
- **Not covered by the injection: the shunt itself.** An open shunt gives no
  line current → M19 `F_ADAPTER_LINK` (fails safe). A shorted shunt also reads
  no current → M19; a YG–C short then draws the full fault current through the
  bus shunt, which trips M8 at 5 A peak.
- **Cost:** three more isolated signals, three injection resistors and
  switches; v4.3 adds the capture logic, a 3-bit counter and a zero-cross
  comparator in the shunt domain, and the SPI isolator channels.

### 6.7 Answers to control-spec gaps G8–G15

| Gap | Answer | Where |
|---|---|---|
| **G8** No Y-without-G | Y-without-G is **not representable** at either end. (a) The thermostat's hardware enable chain in ADAPTER mode makes EN_YA (positive half, Y code) require EN_YB (negative half, G code). (b) The adapter's Y output needs **both** polarities decoded: two series relay contacts (§6.4). A positive-only line (for example QB failed open) decodes to **idle**. The line states are therefore idle = none, `fan` = negative half, `cool` = full wave. Firmware sequences G first, then `cool`. The hardware makes Y-only impossible whatever the sequencing. | §5.2, §6.2, §6.4 |
| **G9** Fail-safe decode | Open line, adapter missing, thermostat reset, brown-out, watchdog, ARM clear or loss of drive → the line is not driven → both decoder channels lose current → **idle** within **T_A_FAILSAFE ≤ 60 ms at 60 Hz (≤ 70 ms at 50 Hz)**: 3-cycle drop filter plus ≤ 10 ms relay release [design limit]. A shorted line (YG–C) → no decoder current → idle at the adapter, and M8 at the thermostat. An unknown code (positive only) → idle. ARM clear forces idle in hardware, because every EN drops. **YG shorted to R** (a wall fault) decodes as `cool` and cannot be stopped by any thermostat (§6.5). | §5.2, §6.2 |
| **G10** W1 ↔ `cool` interlock | Thermostat: the primary interlock, t_bbm ≥ 50 ms, and the independent arbiter (M4, §5.2). Adapter: W-sense blocks K_Y2 in hardware and drops Y-out ≤ 27 ms after W appears. Single-fault overlap at any terminal: **0** for faults present before the call (PCT); **≤ 30 ms once** for a fault starting mid-call (§5.6, §5.8). | §5.6, §5.8, §6.4 |
| **G11** Line read-back | (1) **Switch state:** SEEN+ / SEEN− across the Y1 pair, expected SEEN+ = ¬EN_A and SEEN− = ¬EN_B. Mismatches **trip in hardware**: M6 (uncommanded conduction) and M7 (commanded polarity not conducting), each ≤ 28 ms. (2) **Line at PCT:** TS_Y1 (YG–C) separates an open line from a shorted switch (M5 vs M16). (3) **Line current per polarity (FB1):** I_LINK and I_CONF. These are firmware checks, not hardware trips: deadline ≤ 3 cycles after the pick time (≤ 200 ms), M19. Settling: SEEN t_seen = 18–22 ms; the current comparators need ≥ 3 fresh cycles (CYC) after the 50 ms pick filter. | §5.4, §6.6 |
| **G12** Adapter reports decoded state | **FB1, adopted** (lead ruling). Its comparators are self-tested (R2, M20). | §6.6 |
| **G13** Containment for adapter-side faults | Y-out goes through **two series contacts** (K_Y1, positive decode; K_Y2, both polarities decoded and W absent). A single weld or a stuck decoder channel cannot energise Y. G-out uses one relay (K_G). A G weld runs the fan only: a comfort issue, not a hazard. Relays are de-energised by default, the contact common has its own fuse, and the adapter has its own W/Y interlock. A single latent weld of K_Y1 or K_Y2 is found only by the commissioning check, repeated at service (bench AD5). | §6.4, §6.5 |
| **G14** C loss and hold-up | AC_FAIL at the input (≤ 3.3 ms for a break, ≤ 13.75 ms for a sag); T_C_LOST = 1.0 s; hardware ARM clear 1.30–1.60 s after AC_FAIL; ≤ 1.674 s loss → terminals, adapter included; hold-up 15 F, 9.28 J from the ready floor at end of life; ordered shutdown with one best-effort 5 s publish. **Adapter link loss:** with FB1, I_LINK < 2 mA on a commanded polarity → M19, within ≤ 3 cycles. Without FB1, only at the next PCT (M16). | §3, §4, §5.5 |
| **G15** Matrix rows | M3 redefined (PF + ride-through). M5 is now "short" only, and the new **M16** is "open load / open line". New **M17** hold-up degraded, **M18** cell overvoltage, **M19** adapter feedback mismatch (FB1). M13 retired. M15 unchanged. The blocking scope for each row is in §5.5. | §5.5 |

### 6.8 Answers to control-spec v3 §5.6 (R1–R8)

| ID | Answer | Where |
|---|---|---|
| **R1** restart after true shutdown | **Hardware restart.** EN = VIN_OK ∨ RUN_HOLD. While the input is present, EN is high whatever firmware does; when it returns after the device went dark, the converter soft-starts and the MCU boots with no firmware action. If the input returns during the sequence, the converter never shuts down, and firmware's software reset 1.0 s after the last step (control-spec step 5) is the defined path. MODE is tied high to V_SYS; firmware no longer drives EN or MODE. "Hot" now opens Q_CELL instead of forced bypass. | §3.1, §3.6 |
| **R2** FB1 comparator self-test | Hardware injection at three levels (6 / 20 / 150 mA equivalent) per polarity, gated to the idle line, at boot and daily; plus per-command dynamic checks (idle = 0; I_CONF = 0 for the first 2 cycles). Failure → new row **M20**. | §6.6 |
| **R3** `F_PF_HW` re-arm class | **ACK** (lead ruling); escalates to INSTALLER at the 3rd within 7 days (op_time). The ACK re-runs P7 and the ADC cross-check, and re-arms only if both pass, so a broken hold timer cannot be acknowledged away. | §5.5 M3 |
| **R4** read/clear access | All status is readable through a shift-register chain with integrity bits. `Y_PF` and BLOCK_x are set-dominant hardware latches. Firmware clears BLOCK_x (and the trip latches) only with **CLR_BLK while ARM = 0**, and `Y_PF` only with **CLR_YPF while PF = 0**. PF is a live signal and cannot be cleared. Boot latch test proves set/hold/read/clear. | §5.7 |
| **R5** M6/M7 attribution | Twelve latched bits: M6 and M7 per channel per polarity (Y1+ = QA = Y code; Y1− = QB = G code). Frozen by the trip. One channel → attributable; two or more → treated as AC interruption or M5 after the post-trip PCT. | §5.7 |
| **R6** ADC scaling and tolerance | Table in §3.7: V_bus 1/30 (±0.5 V; `F_PF_HW` disagreement bands 14.0 / 21.0 V on the 100 ms minimum); new V_AC sense (±0.7 VAC; `ac = low` below 18.7 VAC measured, release 19.2); V_SUP 1/2 (±35 mV; ready ≥ 2.39 V, not ready < 2.30 V); cell NTC ratiometric (±2.5 K; stop 57 °C, resume 52 °C). I_CHG ±20 % [datasheet]; per-unit calibration at P8 makes C_est ±6 %, degraded below 6.6 F (**v4.3: 8.3 F** for the 15 F cell). | §3.4, §3.7 |
| **R7** M17 and normal charging | **Agreed.** M17 does not fire for normal charging. Its triggers are: charging for > 20 min (worst-case full charge is 16.3 min), cell hot (measured ≥ 57 °C), NTC fault, or C_est < 6.6 F on a calibrated unit. **v4.3 (15 F): > 25 min (worst case 20.3 min) and C_est < 8.3 F.** | §3.3, §5.5 M17 |
| **R8** M15 thresholds | Not electronics (lead / hw-ux). One electrical note: with FB1, P-NOCOOL can be stated as "Y-out confirmed at the adapter (FB1) for ≥ 45 min with no cooling", which excludes a dead link. FB1 cannot help P-FAN (swapped outputs report truthfully). | — |

### 6.9 Answers to Gate 1 delta review #2 and control-spec v6 (v4.3)

| Item | Response | Status | Where |
|---|---|---|---|
| **F17** 2.0 s loss → terminals | AC_FAIL detector at the input; Y dropped at once with GAP; hold timer 1.30–1.60 s from AC_FAIL; worst case **1.674 s** adapter included (326 ms margin); short gaps that drop and re-pick a load are caught by GAP (floor 3.3 ms) and Y never re-picks (hardware EN_YA drop); firmware restarts min-off from GAP. Tests P3, P4, P7. | fixed | §3.5, §4, §5.8 rows 11–12 |
| **F18** watchdog and drive turn-off | WDI falling-edge contract (one 10–100 µs pulse per tick, edges 950–1300 ms apart); v4.2 toggle bug fixed. TPSI3050 loss-of-supply turn-off (100 µs typ, no max) not relied on: V_SYS supervisor turns every drive off through EN while VDDP ≥ 3.0 V (C_SYS ≥ 1000 µF). Q-S2: dedicated `TRIP_TEST` latch and CLR_TEST; a coincident real fault keeps its own latch; proof test AD14(c). | fixed | §5.3, §5.7 |
| **F19** terminal table | §5.8 single table. M4: independent arbiter in a second package, zero overlap a target until T-F3, ≤ 30 ms claimed. M6: t_seen 18–22 ms, t_gate 22.5–27.5 ms, ≤ 28 ms. Persistent G short → PCT blocks all; G-only scope only for intermittent. One t_bbm ≥ 50 ms (M10, I1, I4). M16 selective permit via BLOCK_x. M5b all, M16 channel-only kept. | fixed (M4 zero overlap pending T-F3) | §5.2, §5.4–§5.8 |
| **F20** adapter G proof, freshness | Y-out fed through K_G: open K_G ⇒ no Y (AD15). FB1 capture frame with CYC and ZC_OK; fresh-evidence rule; T_REST rule for restarts; early I_CONF → idle self-test → STUCK or M20; I_LINK limits stated; A75 holds cooling. | fixed (cooling-under-A75 relaxation needs AD15 + lead ruling) | §6.4–§6.6 |
| **F22** hold-up sizing | Sized at the ready floor (2.265 V): 15 F cell, 9.28 J vs 7.65 J target; E_rail and E_cell separate; publish best effort and never extends a call. | fixed; can size needs hw-mechanical | §3.2–§3.4 |
| **F23** bench | Automatic fault-limit fixture, injection vs real-fault tests separated, adapter single failures at the terminals, P3/§8 reconciled. | fixed | bench-plan v5 |
| **R9** FB1 access | 8-bit frame on a dedicated SPI host read by the 4 ms IRAM ISR. | answered | §6.6 |
| **R11** AC-gap latch | Adopted in the preferred form: set-dominant GAP latch on the chain, IRQ, and a hardware EN_YA drop; floor 3.3 ms. | answered | §3.5, §5.7 |
| **F24** OTA idle | power-architecture's OTA rule now quotes control-spec §2.5's no-pending-demand idle. | aligned | §4 |

## 7. Constraints for the architecture (replace v3 list)

1. Power only from 24 VAC R–C: C direct or C via adapter. **No stealing, no
   harvest.** Safe state on power loss = all off, in hardware, with no stored
   energy needed. A small supercap **hold-up** (§3) serves only ride-through
   and an orderly shutdown, and can never keep a call on beyond the hardware
   deadline: **≤ 2.0 s from loss of 24 VAC at the input to de-energised load
   terminals, adapter included** (designed worst case 1.674 s, §3.5).
2. Input stage per §2: PTC1, TVS ≥ 45 V stand-off, inrush resistor, bridge,
   220 µF ≥ 63 V bulk, ≥ 60 V buck delivering ≥ 800 mA at 3.50 V. Hold-up:
   TPS61094-class converter, one **15 F** 2.7 V cell (Ø12.5 × 30 mm), charged
   to 2.5 V at 50 mA, ≥ 7.65 J usable from the lowest "ready" voltage at end of
   life and 0 °C. Input ≤ 2.5 VA and ≤ 150 mA rms, including charging.
3. Transformer headroom check per site, before install (§2.3).
4. **AC_FAIL** at the input (gap ≥ 3.3 ms, or sag below 16.5–17.5 VAC for
   ≥ 13.75 ms): Y off and GAP set at once in hardware. Firmware all-off at
   T_C_LOST = 1.0 s of AC_FAIL. A hardware integrating hold timer, independent
   of the MCU, clears ARM 1.30–1.60 s after AC_FAIL. PF (V_bus < 15 V) is a
   backup Y drop. V_SYS supervisor at 3.10 V turns every drive off. Proof-tested
   at boot (P7).
5. MODE link (DIRECT / ADAPTER), read back; settings must agree.
6. Switch block per §5.1, with split drive on Y1. Master conducts only while a
   channel is enabled. TVS across each switch. No fuse credit.
7. Enable chain, primary interlock plus an **independent arbiter in a second
   package**, one dead time **t_bbm ≥ 50 ms**, TEST mode, TPS3430 window
   watchdog fed by **one falling-edge pulse per 1 s tick** (edges 950–1300 ms
   apart, §5.3). Single-fault W1+Y overlap ≤ 30 ms at any terminal (§5.6).
8. Polarity-resolved read-back, a TS_x open-load sense per channel, PCT,
   mismatch trips, per-channel BLOCK latches; fault matrix §5.5 with its
   blocking scope (open → that channel only; short on W1 or the Y code (QA) →
   all; short on G (direct) → G only; short on the G code (QB, adapter) → the
   YG line only; master short → all, frost heat included).
9. No-call limit ≤ 8 µA rms (§5.6), including the adapter's outputs.
10. Adapter: scheme 1 (polarity half-wave, active decoder, relay outputs).
    Y-only unrepresentable at both ends. Y through two series contacts **fed
    from the G-out node** (Y requires G physically). Its own hardware W/Y
    interlock (Y-out off ≤ 27 ms after W). 3-cycle decode filter;
    T_A_FAILSAFE ≤ 60 ms. FB1 capture frame with cycle counter.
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
20. **(v4.3) AC_FAIL / GAP** detector at the input terminals (§3.5), GAP latch
    on the chain, cleared with CLR_YPF only while the input is good.
21. **(v4.3) TRIP_TEST** latch and **CLR_TEST** strobe for the L3 self-test
    (§5.7).
22. **(v4.3) FB1 frame** on a dedicated SPI (§6.6).
23. **(v4.3) Terminal-level table §5.8** is the single source for fault
    deadlines and permissions.

### 7.1 Changes other documents need (not edited here)

The v4.2 list was applied by firmware (control-spec v5/v6) and the lead. v4.3
needs:

| Document | Change |
|---|---|
| `control-spec.md` watchdog | WDI: one high pulse of 10–100 µs per valid fast tick, idle low; falling edges never < 950 ms apart; skip the kick if it would land > 1300 ms after the previous edge (§5.3). Replace "≥ 12 ms pulse stretchers" in the line-monitor row. |
| `control-spec.md` §2.4 | Power-fail source is **AC_FAIL** (live) with the **GAP** latch (R11 adopted in the preferred form: hardware EN_YA drop, so no gap ISR is needed). T_C_LOST = AC_FAIL continuously 1.0 s; then PF asserted → shutdown, PF released → brown-out (stay up, calls refused). Hold timer 1.30–1.60 s after AC_FAIL. CLR_YPF clears GAP and `Y_PF`, only while AC_FAIL = 0 and PF = 0. Publish is best effort. |
| `control-spec.md` §2.4 hold-up | Cell 15 F. M17/A23 charge limit **25 min** (was 20). C_est degraded below **8.3 F** (was 6.6 F). Ready thresholds unchanged (2.39 / 2.30 V). |
| `control-spec.md` §2.8, §5.6 R9 | FB1 frame `I_LINK±, I_CONF±, CYC[2:0], ZC_OK` on a dedicated SPI; count a frame only when CYC advances by 1; stale (CYC stuck > 33 ms with ZC_OK) → M20. T_REST = 200 ms rule; early I_CONF → clear REQ, idle self-test → `F_ADAPTER_STUCK_G/Y` or M20. A75: W1 and fan continue, cooling held. |
| `control-spec.md` §5.3 Q-S2 | The L3 test sets `TRIP_TEST` (not `TRIP_M8_YG`); clear it with **CLR_TEST** (only while ARM = 0 and FB_TEST = 00). CLR_BLK is not used for the test. M10 sets no latch and does not clear ARM. |
| `control-spec.md` §5.2 | M1–M4, M6, M7, M10, M17, M19, M20 text per §5.5; deadlines and permissions per **§5.8**. M6/M7 ≤ 28 ms. M10 fail line < 50 ms. New fault codes `F_ADAPTER_STUCK_G`, `F_ADAPTER_STUCK_Y`. |
| `architecture.md` | Power: AC_FAIL/GAP; hold timer 1.30–1.60 s; worst case 1.674 s; 15 F cell (Ø12.5 × 30 mm). Switching: arbiter (package 2); one t_bbm ≥ 50 ms; overlap **≤ 30 ms** (replaces 85 ms). Adapter: Y fed through K_G; W-sense ≤ 27 ms; FB1 frame. |
| hw-mechanical | Hold-up can grows from Ø10 × 30 to **Ø12.5 × 30 mm**; keep it away from the switch block and the room sensor. |
| `requirements.md` | None. |

### 7.2 Drift check: architecture v3 summary against this file (v4.2; still open items are superseded by §7.1 where they overlap)

Checked: architecture.md Power, Furnace adapter, Switching and protection
(docs/gate1 @ 9e845d7).

| # | architecture v3 says | This file | Fix |
|---|---|---|---|
| D1 | "PF and hold timer clear ARM" | PF clears **EN_YA only** and sets `Y_PF`; W1 and G continue through the ride-through. Only the hold timer (TRIP_PFHOLD), M1 and the TRIP rows clear ARM (§3.5, §5.2). | "PF turns Y off and sets Y_PF; the hold timer clears ARM." |
| D2 | "a short on W1 or the Y line blocks everything" | In adapter mode a **G-code (QB) short** blocks only the YG line, and a direct **G** short blocks only G (§5.5 scope table). Only W1, the Y code (QA) and the master block all. | Add the G exceptions. |
| D3 | "≥ 8.7 J usable at end of life and 0 °C … [calculated]" | 8.7 J is the **requirement** (6.97 J × 1.25); the calculated value is **10.6 J** at end of life and 0 °C, and 7.4 J at the "ready" threshold (§3.2, §3.7). | v4.3 supersedes: "15 F cell; ≥ 7.65 J required from the ready floor; 9.28 J calculated" (§7.1). |
| D4 | "No call outlasts 2.0 s after power fail." | True at the thermostat terminals; in adapter mode the furnace terminals may see **+60 ms** (T_A_FAILSAFE, §4). | v4.3 supersedes: "≤ 2.0 s from input loss to de-energised terminals, adapter included (worst case 1.674 s)" (§3.5, §7.1). |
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
- **Lead decisions (v4.3):** (a) accept the 15 F Ø12.5 mm cell, or the
  calibrated-only 12 F alternative (§3.2); (b) whether cooling may resume
  under A75 once AD15 validates the Y-through-G chain (default: held).
- **Earlier lead decisions:** none open. Resolved 2026-12-10: FB1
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
  - ACS comparators, DEAD and LOWPK timers, the integrating hold timer, the
    V_SYS supervisor (≤ 20 µs) and C_SYS ≥ 1000 µF;
  - the arbiter logic package and its RC timers;
  - FB1 capture logic, zero-cross comparator, counter and SPI isolator;
  - K_G contact rating for G + Y loads;
  - FB1 shunt, comparators, injection network and R_SIG ratings; the isolated
    path for FB_TEST;
  - shift-register chain and latch logic family.
- **Unverified:**
  - availability of TPSI3050, TPS3430, TPS61094, SCCT30B156SRB and the adapter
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
| S15 | KYOCERA AVX, *SCC Series SuperCapacitors* TDS-SC-0001 Rev 11. <http://datasheets.kyocera-avx.com/AVX-SCC.pdf> | SCCS30B106SRB / SCCS30B126SRB / **SCCT30B156SRB** (15 F, Ø12.5 × 30, DCL 50 µA, ESR 35 mΩ) / SCCT30B186SRB ratings (C, +30 %/−10 %, DCL, ESR); 2.7 V to 65 °C, 2.3 V to 85 °C; end of life ≥ 70 % C, ≤ 200 % ESR |
| S16 | TI, *TPSI3050* SLVSGO9C. <https://www.ti.com/lit/ds/symlink/tpsi3050.pdf> | 3 kV basic isolation, I_VDDP 3.1 mA; three-wire mode tHL_VDRV 2.5 typ / 3 µs max, tLH_VDRV 3 typ / 4.5 µs max; loss-of-supply tHL_VDRV_PD 100 µs typical only; VDDP 3.0–5.5 V recommended, UVLO falling 2.35–2.75 V; secondary pull-down |
| S19 | TI, *TPS3430* SBVS366A, Table 8-3. <https://www.ti.com/lit/ds/symlink/tps3430.pdf> | watchdog window (tWDL 680/800/920 ms, tWDU 1360/1600/1840 ms), falling-edge WDI, 50 ns minimum pulse, WDI ignored until tRST |
| S21 | TI, *LM5165* SNVSA47D. <https://www.ti.com/lit/ds/symlink/lm5165.pdf> | 150 mA output: too small for this rail |
| S23 | TI, *TPS61094* SLVSFH6C (Dec 2021). <https://www.ti.com/lit/ds/symlink/tps61094.pdf> | auto bypass/charge/boost, Tables 7-1 to 7-3 (OSEL, VCHG, ICHG), valley limit 1.7/2.0/2.6 A, boost VOUT accuracy ±2 %, bypass 150 mΩ, I_SS 300 mA, no reverse current VOUT→VIN, true shutdown |
| S22 | Venstar, *Add-A-Wire Accessory ACC0410 Installation Instructions*, P/N 88-618 Rev. 2 (02/12). <https://files.venstar.com/accessories/ACC0410ManualRev2.pdf> | commercial precedent for multiplexing two thermostat outputs on one conductor plus an HVAC-side accessory; "add a common wire to a 4-wire system"; run limits 100 ft (18 AWG) / 36 ft (22 AWG); do not connect to R or C |

Not retrieved (automated fetch failed, 2026-12-10): ecobee Power Extender Kit
install guide; Google Nest Power Connector install guide. Withdrawn v3 sources
(S2–S9, S11, S12, S17, S18, S20) remain in commit `c1e67c4`.
