# Bench plan: rev A C-powered thermostat, hold-up, furnace adapter and fault matrix (draft v4)

Status: **Gate 1, v4 for delta review** (follows the lead's rulings of
2026-12-10 and control-spec v3 §5.6 R1–R8).
Author: hw-electronics. This is a plan. **It authorises no physical work**: no
purchase, no fabrication, no energising.

It is the companion to [power-architecture.md](power-architecture.md) v4.2.
Section references to that file are written "arch §x". Task record:
<https://github.com/sslivins/thermostat/issues/1>.

Tags are as in arch. Every pass/fail limit is a **[design limit]**: a chosen
requirement that still needs review. **No result in this file exists yet.**

## 0. Changes

### 0.1 Changes from v3 (v4)

| v3 item | v4 | Reason |
|---|---|---|
| P2, P8 limits "Gate 2 tolerance"; ready at 2.35 V; ≤ 13 min; NTC 61/54 °C; C_est ±10 % | ICHG 50 mA ± 20 % and VCHG ± 2 % [datasheet]; ready at a measured 2.39 V; ≤ 16.3 min; NTC injection at 58 °C / 51 °C plus open/short; C_est ±6 % after calibration; P8 now calibrates I_CHG_cal and V_SUP | arch §3.3, §3.4, §3.7 (R6, R7) |
| — | New **P10** restart after shutdown (R1) | arch §3.6 |
| — | New **P11** ADC scaling, `ac = low` edge and `F_PF_HW` bands (R6) | arch §3.7 |
| — | New **I9** boot latch test and attribution (R5); **I10** clear-strobe gating (R4) | arch §5.7 |
| — | New **AD14 / T-F20** FB1 comparator self-test (R2, M20) | arch §6.6 |
| AD9 "if FB1 is adopted"; T-F6 Q-M2b exception | FB1 adopted; no frost heat after M5b | lead rulings |
| P8(e) "NTC injection" stopped charging by forced bypass | Q_CELL opens (CHG_INH) | arch §3.1 |
| §9 logs | add the status-register dump | arch §5.7 |

### 0.2 Changes from v2 (v3)

| v2 item | v3 | Reason |
|---|---|---|
| H1–H5 idle harvest; N3 harvest lock; HX terminals; H-F1; FX-DC2 | **Removed.** No harvester (arch §0). | scope change (Stefan, 10:13 Pacific) |
| E1–E7 store bands, ride-through endurance, state machine and admission; T-F11 store UVLO | **Removed.** Replaced by the hold-up tests P7–P9 and the C-loss test P4. | scope change; Q-C1 (Stefan, 10:22 Pacific) |
| B1 base-load and B4/B5 energy admission | Removed or record-only. B4 keeps only the shutdown-sequence energy, which sizes the hold-up. | no energy admission |
| Logic on FX-DC; C front end as a measured subcircuit | Rev A **runs from the bench 24 VAC through R–C**, in both MODE settings. FX-DC is kept only for flashing and the module tests in §5, with no 24 VAC connected. | scope change |
| — | New: **P1–P9** C input, inrush, dips, C loss, R/C swap, MODE mismatch, hold timer, hold-up energy, cell OV | arch §2–§4 |
| — | New: **AD1–AD13** furnace-adapter tests, with **FX-RUN** (run simulator), **FX-AD** (the adapter under test) and **FX-DIP** (interruption fixture) | arch §6 |
| — | New: **I7 / T-F16** open-load discrimination (TS_x, M16) | arch §5.4, Q-M2 |
| T-F13d "Rh on G" | Renumbered **T-F13e**. **T-F13d is now R/C swapped** (= P5). | arch §2.4 |
| C2/C3 expected "0 pickups" | Rewritten. A call load on C **is** the supply path, so a pickup is expected. **Planned, not demonstrated**; records the residual risk only. | physics; F16 |
| F16 items: FX-E reference, µA method and uncertainty, I_SUS, fuse and limiter, C2/C3 status | **Kept** from v2 (§3.1, §3.3, §3.5) | F16 |

## 1. Scope, authority and gates

| Gate | What | Authority needed | Output |
|---|---|---|---|
| Gate 2 | Rev A **design**: thermostat and adapter schematics, fixture designs, firmware test hooks; this plan updated to that revision | Reviewer approval of the design. That approval does **not** authorise ordering or fabrication. | reviewed design at a tagged commit |
| Order / fab | Buying parts and fixtures; fabricating the boards | Stefan's explicit approval of the identified revision and BOM | order record |
| **Gate 5** | **Energised bench** under this plan | Stefan's explicit approval of the identified board revisions (thermostat and adapter), firmware commit, fixture revisions and test list | signed test records (§9) |
| Gate 6 | Qualified **field** work: install or characterise at the MI furnace or the Sun Peaks zone controller | Separate approval with a qualified person, after the site facts are closed | site record |

- **Bench only.** Nothing in this plan connects to the furnace, the condenser,
  the zone controller, mains-voltage contacts or any installed equipment. The
  adapter is tested on the bench, **not in a furnace cabinet**. Contactor and
  relay **contacts carry no mains**; they carry only the low-voltage contact
  monitor (FX-CM).
- **Operator:** Stefan, or a person Stefan names in writing on issue #1
  (**TBD**). Agents do not operate the bench and cannot attest results.
- **An inconclusive result never advances a gate.** A test that cannot be
  completed, or whose result is ambiguous, counts as a fail for gating. It is
  re-run, or the design is changed. It is never waived to reach Gate 6.
- **What rev A proves:**
  - the C-powered input stage within its VA and current limits;
  - ride-through, C-loss shutdown and the hard 2.0 s call limit after PF;
  - the switch block, enable chain, watchdog and arch §5.5 fault matrix,
    including the blocking scope;
  - the no-call limit;
  - the adapter's decode, fail-safe, interlock and FB1 feedback, all on
    representative loads.
- **What rev A does not prove:** anything about Stefan's equipment or
  transformer, the cell's service life, or the ecobee/Nest-class
  interoperability (not claimed).

## 2. Revision matching

Every record and capture file carries:

- `board_rev` and `adapter_rev` (silkscreen and git tag), `bom_rev`,
  `fw_commit` (full SHA) and `fw_build_id`;
- `arch_rev` and `plan_rev` (git SHAs of power-architecture.md and this file);
- `fixture_rev` for each FX-* item;
- the model, serial number, calibration due date and probe IDs of every
  instrument;
- the cell's lot or date code, and the P8 measured capacitance of that cell.

A result is valid only for exactly those revisions. Any change to the power,
switch or adapter section of a board, a fixture, or the power/switch firmware
invalidates the dependent results. The dependency list is kept with each
record. The firmware's fault-code table, T_C_LOST, the hold-up thresholds and
the blocking-scope table must match the `arch_rev` in the record. Firmware
reports them at boot.

## 3. Setup

### 3.1 Source and fault-current limit

- **Chain.** Plug-connected commercial equipment only, with no open mains wiring:
  1. an isolating transformer;
  2. an enclosed variable autotransformer;
  3. a commercially built, enclosed **24 VAC class-2-style transformer**
     (≥ 40 VA).

  This gives **20–30 VAC rms at 60 Hz**. The secondary floats. Its two leads
  are labelled **SRC-R** and **SRC-COM**. The thermostat and the adapter are fed
  from this **one** source, as arch §6.3 requires.
- **Source fuse:** one **1 A time-lag** fuse in SRC-R at the transformer. It is
  the only fuse in the bench wiring, and the harness has no fuses. Fewer fuses
  mean fewer series resistances in measured paths and no protective element
  that the DUT's own behaviour depends on.
- **Sustained fault-current limit, I_SUS = 1.0 A rms** [design limit]. This is
  the largest current any bench fault may sustain:
  - **Wiring rating.** Every harness conductor, fixture path and DUT terminal
    path is rated ≥ 1.5 A continuous. It must also carry the fuse's maximum
    non-operating current for the fuse's full pre-arcing time, from the
    selected fuse's datasheet time-current curve. That curve and the fuse part
    number are recorded at Gate 2. **No figure is assumed here**: the fuse
    datasheet was not retrieved in this round.
  - **Stop.** The operator stops on > I_SUS for > 1 s outside a declared inrush
    window (§8). The power analyser alarms at that level.
  - **No DUT protection credit.** I_SUS is a bench limit. The DUT's M8
    overcurrent trips (5 A peak on the bus; 100 mA peak on the YG shunt) are
    separate DUT requirements and are not relied on to protect the bench.
- **First-power limiter: 120 Ω, ≥ 25 W**, in series with SRC-R. It is bypassed
  only after the §4 pre-power checks pass. A dead short at 30 VAC then draws
  0.25 A and dissipates 7.5 W [calculated]. Behind the limiter the DUT may not
  reach full operation: at 117 mA the limiter drops ≈ 14 V [calculated]. §4
  step 4 states what is checked there.
- **Emergency off:** a switch in SRC-R within the operator's reach.
- **Surge.** The ≥ 10 A one-cycle surge rating is a Gate 2 datasheet and SOA
  check. A physical surge test needs a separately reviewed fixture and is
  **not part of this plan**.
- **F1 coordination (on the DUT).** F1 pre-arcing I²t must be ≥ 2 × the FX-C1
  inrush I²t measured in §6.1 [design limit]. Until that measurement exists, F1
  stays a provisional part.

### 3.2 Fixtures (all revision-controlled)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider **8910DPA32V14** contactor; coil only, contacts carry FX-CM | representative condenser contactor (arch S13; coil data not published, so it is characterised in §6.1) |
| FX-C2 | Omron **G7L-2A-TUB AC24** | mid-size AC coil, 15 % must-release (arch S10) |
| FX-C3 | Omron **G2R-1A AC24** | small high-impedance AC coil, fan-relay-like (arch S14) |
| FX-E | Electronic-input simulator (§3.3) | class-E substitutes E1–E4 |
| FX-CM | Contact monitor: 5 V / 10 mA through each contact set from an isolated supply, logged at ≥ 10 kS/s | pickup, release and bounce timestamps |
| FX-H | Terminal harness, unfused, rated per §3.1. Thermostat leads R/C/W1/Y1/G. Adapter leads: furnace side R/C/W-sense/Y-out/G-out; thermostat side YG/C-out. Keyed so that a deliberate miswire (W1/Y1 swap, call wire on C, R/C swap, Y-out/G-out swap) needs a separate labelled jumper set. | wiring and miswire tests |
| FX-RUN | **Run simulator**, two settings. **RUN-L** (lumped): 1.6 Ω per conductor and 1.5 nF between each adjacent pair (arch §6.2, 30 m of 22 AWG [calculated]). **RUN-S**: a real 30 m spool of 4-conductor 22 AWG thermostat cable. | adapter-mode tests, between the thermostat and FX-AD |
| FX-AD | The **adapter rev A under test**, on the bench, with its furnace-side outputs on FX-C1/C3/E and its W-sense on the bench W. Test points across each relay contact (K_Y1, K_Y2, K_G). | AD tests |
| FX-DIP | **Interruption fixture.** A relay, or a zero-cross-capable solid-state switch, that opens either **SRC-R and SRC-COM together** (R+C loss) or **the thermostat's C lead only** (C loss), for a programmed time. Settings: 1, 2 and 5 cycles; 0.5, 0.9, 1.1, 1.5, 2.5 and 10 s. Optional phase control (0° / 90°). Low-voltage side only; driven by a pulse generator, with the trigger logged. | P2–P4, P7, AD13 |
| FX-SH | Fault-injection jumpers: a solder-link or relay short across each switch, TVS and gate-driver secondary; an open-link in each MOSFET source, sense string and **TS string**, the **hold-timer R**, and the **hold-timer C** (also a short); a PF-comparator force-high/low; test-current injectors for the bus OC, **YG-shunt OC** and **cell OV** comparators. Adapter: a short across each decoder opto, and jumpers across each relay contact (a simulated weld). | §7 fault tests, AD5 |
| FX-USB | USB isolator (ADuM3160-class, full speed) | every debug or flash connection while 24 VAC is connected |
| FX-DC | Isolated bench DC supply into **V_SYS**. ≥ 1.5 kV isolation, current limit 0.6 A. **Only with no 24 VAC connected.** | flashing, and the §5 module tests |
| FX-LOAD | Programmable DC electronic load, constant current, logged at ≥ 1 kS/s | P8 cell capacitance and usable-energy discharge (cell isolated by its test link) |
| FX-MQTT | Bench Wi-Fi AP and MQTT broker on an isolated laptop, logging receive timestamps | P4 alert publish |
| FX-T | Type-K thermocouples (≥ 8) or a thermal camera; a resistor decade box to inject NTC values; a heat box or chamber reaching 70 °C | TH1, TH2, P8, AD11 |
| FX-MIC | Measurement microphone at 0.3 m, with logged SPL | chatter and hum on adapter-driven coils |
| FX-REF | Reference current source: 30.0 VAC from the bench source through a **4.70 MΩ ± 1 %** resistor, ≈ 6.38 µA [calculated] | µA measurement check (§3.5) |

### 3.3 FX-E electronic-input simulator

- **Topology.** A selectable series resistance runs **from the terminal under
  test to SRC-COM**: **E1 2.2 kΩ, E2 10 kΩ, E3 47 kΩ, E4 220 kΩ**. A 1 µF
  parallel filter is optional (settings E1f–E4f). An extra setting **E5
  1.0 MΩ** is used only for the TS discrimination limit (I7). This is the
  electrical equivalent of a furnace-board input returned to the board's C. No
  bridge sits in the path, so the measured current is the terminal current.
- **Detectors.** Both detectors are referenced to SRC-COM, run from an isolated
  supply, and report through optocouplers to the logger:
  - **Threshold detector:** compares the voltage across Rn with a selectable
    **3.6 / 7.2 / 12 V rms-equivalent** threshold. It logs every half-cycle
    above threshold.
  - **Fast detector:** flags any excursion above threshold lasting ≥ 10 µs.
- **Self-check before each session.** Apply 24 VAC through each Rn and confirm a
  detect. Apply 50 % of the threshold and confirm no detect. Record both.
- **Envelope.** FX-E bounds resistive and opto inputs from about 11 mA down to
  about 16 µA pickup (E4 at 3.6 V). A real board with a more sensitive or
  differently filtered input is **outside the envelope** and needs Gate 6 data.

### 3.4 Grounding and isolation

- **The DUT logic ground is not a safe scope reference.** It is the bridge
  negative, which sits a diode drop from R or C on alternate half-cycles (arch
  §2.1). **No scope ground connects to the DUT or to any 24 VAC lead.**
  Everything on the DUT, logic signals included, is measured with
  **differential probes** (≥ 100 V rated) or with an isolated-channel
  instrument.
- FX-DC, FX-CM, FX-MQTT and the FX-E detectors are each isolated. USB and debug
  connect only through FX-USB while any 24 VAC is connected. The laptop runs on
  battery or through the isolator.
- The rev A reference node between the senses, the logic and R–C is a Gate 2
  decision (arch §8). This plan is updated to that decision before Gate 5.

### 3.5 Instruments and measurement uncertainty

This is required capability, not a model list. The operator records each
instrument's datasheet accuracy and shows that the stated uncertainty is met
before the test counts.

| Quantity | Method | Required uncertainty (k = 2) [design limit] | Use |
|---|---|---|---|
| Off-state terminal current (N2, AD10) | **10.0 kΩ ± 0.1 %** shunt in series at the SRC-COM end of the path, read by a battery-powered, isolated true-RMS voltmeter with ≥ 0.01 mV resolution (8 µA gives 80 mV), **or** a differential probe with averaging | **≤ ±0.8 µA** at 8 µA | the no-call limit |
| Same, reference check | FX-REF through the same shunt and meter, before and after each µA session | reading within ±0.5 µA of 6.38 µA, otherwise the session is void | proves the chain |
| Induced voltage on FX-E | differential probe across Rn, true-RMS math | ≤ ±3 % | N1 ≤ 50 % of threshold |
| Terminal current ≥ 10 mA | AC/DC current probe | ≤ ±(3 % + 1 mA) | coils, inrush, input current |
| YG decoder and FB1 currents (2–30 mA peak) | differential probe across a 10.0 Ω ± 0.1 % bench shunt in the YG lead | ≤ ±0.3 mA peak | AD2, AD9 |
| Apparent/real power, PF, crest factor | true-RMS power analyser | ≤ ±1 % of reading for V and I | P1, AD12 |
| Timing (gates, dead time, trips, PF, T_C_LOST, hold timer) | scope ≥ 4 ch, ≥ 100 MHz, segmented memory, triggered from FX-DIP | ≤ 1 µs, or 1 % for ms and s intervals | I, W, P, T-F tests |
| DC energy (module, shutdown sequence) | DC power analyser, µA to 600 mA at ≥ 100 kS/s | ≤ ±2 % of energy | B4 |
| Cell voltage | 4½-digit DMM | ≤ ±5 mV | P8, P9 |
| Cell capacitance | FX-LOAD constant current × Δt / ΔV between 2.4 V and 1.8 V | ≤ ±3 % | P8 |

**A clamp current probe cannot verify the 8 µA limit.** Its offset and
resolution are ≥ 1 mA class, over 100 × the limit. It is not used below 10 mA.

**Guard band:** a test passes only if (reading + uncertainty) ≤ limit. At an
8.0 µA limit with ±0.8 µA uncertainty, the reading must be ≤ 7.2 µA. The same
rule applies to every limit in this plan, with the uncertainty of the method
used.

## 4. Pre-power inspection (each new board, adapter or fixture revision)

1. **Visual.** Check:
   - the polarity of the hold-up cell, bulk capacitor, TVS and bridges;
   - the orientation of the adapter relays and optos;
   - no solder bridges on the switch block;
   - the MODE link position matches the declared test;
   - FX-SH jumpers are fitted only for the declared fault test.
2. **Resistance, power off.** Check:
   - R to each channel output ≥ 1 MΩ;
   - every read-back and TS string ≥ 10 MΩ; the R–C sense ≥ 30 MΩ;
   - the cell not shorted, and the OV series switch present;
   - adapter: YG–C input ≈ 4.7 kΩ in each polarity (diode-test), and each relay
     contact open.
3. **Firmware.** Flash the recorded `fw_commit` through FX-USB from FX-DC only,
   with **no 24 VAC connected**. Attach the build-time check report: WDI, ARM,
   REQ and TEST are not routed to LEDC, RMT, MCPWM or the GPIO matrix.
   **Back-feed check:** with FX-DC on V_SYS and VIN unpowered, the TPS61094 must
   not back-feed VIN (arch S23 §7.3.1). Pass: VIN ≤ 0.2 V.
4. **First 24 VAC**, thermostat alone, MODE = DIRECT. Apply power through the
   120 Ω limiter, with every channel on FX-E4 and no coils.
   - **Pass:** SRC-R current ≤ 150 mA rms (a dead short would read 0.25 A); no
     component > 10 °C above ambient after 60 s (FX-T); no FX-E detect; no
     output conduction. The DUT may sit in PF behind the limiter; that is
     expected and recorded.
   - Then bypass the limiter and confirm that the PCT reports "healthy" for
     the present channels.
5. **First adapter power:** the same procedure, with FX-AD alone on the source
   through the limiter and no YG drive. Pass: ≤ 150 mA rms, no relay picks, no
   output conduction.

## 5. Module tests (FX-DC on V_SYS only, no 24 VAC)

Measure at the module supply pin. Dev-kit overhead is removed or metered
separately.

| ID | Measurement | Pass/fail |
|---|---|---|
| B1 | Rail current, steady state: screen always-on at full brightness, Wi-Fi associated, 1 s control tick, all five TPSI3050 drives powered | ≤ the arch §2.2 continuous worst case (0.91 W at 3.3 V); otherwise the VA budget is revised before Gate 5 continues |
| B2 | Wi-Fi associated with the firmware's real HA traffic, 1 h on Stefan's AP and 1 h on a bench AP | record the average and the peak; feeds TH2 |
| B3 | BLE scheduling per control-spec (R = 2 min, windows ≤ 4 s), 4 Shelly BLU H&T, 24 h | ≥ 95 % of slots hit; record the BLE duty (feeds TH2) |
| B4 | **Shutdown-sequence energy:** the firmware's C-loss sequence (calls off, persist, one QoS 1 publish to FX-MQTT, true shutdown) triggered by a test hook | energy ≤ **4.83 J** at the V_SYS input (arch §3.2), with the §3.5 DC-energy uncertainty; otherwise the hold-up is re-sized |
| B5 | OTA, 2 MB image, real AP | record only (no energy rule). Restart only with no call active. |
| B6 | Peak rail current: TX burst plus full backlight | ≤ 525 mA (arch §2.2) |
| B7 | Shelly advert period stability, 24 h | record the jitter distribution (feeds firmware) |
| B8 | TPSI3050 primary current per driver, EN = 0 and EN = 1 | ≤ 3.1 mA each [datasheet basis, arch S16] |

## 6. Energised bench tests (Gate 5)

**Corner matrix**, unless a test says otherwise:

- V_R–C ∈ {20, 24, 30} VAC;
- DUT ambient ∈ {23 °C, 40 °C};
- MODE ∈ {DIRECT, ADAPTER (through FX-RUN, both RUN-L and RUN-S)};
- loads ∈ {FX-C1, C2, C3, E1–E4 at each threshold, E1f–E4f}, cold (23 °C) and
  hot (after 1 h energised);
- hold-up "ready", unless the test says "not ready".

### 6.1 C input stage and hold-up (P1–P11)

**Coil characterisation first.** No DUT is involved. For each FX-C coil, cold
and hot, measure:

- must-operate and must-release voltage;
- sealed VA, inrush VA and **inrush I²t** (needed for F1, §3.1);
- release time.

| ID | Test | Pass/fail |
|---|---|---|
| P1 | **Input VA and current at the corners.** Worst-load state: screen full brightness, Wi-Fi TX test pattern, BLE window, all drives on, **cell charging from empty**. Then the same with the cell full. | **≤ 2.5 VA and ≤ 150 mA rms** at every corner (arch §2.2: 2.33 VA and 117 mA predicted at 20 VAC while charging). Record PF and crest factor. |
| P2 | **Inrush.** Cold plug-in through FX-DIP at 0° and 90° phase, 20 repeats at 30 VAC, cell empty. Then cell empty and C_bulk charged. | Peak ≤ 3.5 A, I²t recorded (for the transformer and PTC1). No M8 trip, no FX-E detect, no output conduction. Cell charge current **50 mA ± 20 %** (40–60 mA) [datasheet: arch S23, specified at VIN = 5 V; here VIN = 3.5 V]. |
| P3 | **Dips and brown-outs**, R+C interruptions through FX-DIP: 1, 2 and 5 cycles; 0.5 and 0.9 s. Slow ramps 24 → 15 → 24 VAC and 24 → 10 → 24 VAC over 60 s. Each with a W1 call, a G call and a Y call (direct), and `fan` and `cool` (adapter). | **No reset** for any interruption ≤ 0.9 s with the cell ready (the firmware log is continuous). Loss to PF within the arch §3.5 range (44–130 ms) [record]. **PF → EN_YA low ≤ 50 µs**; `Y_PF` set; Y re-requested only after the compressor min-off. W1 and G requests are held through ≤ 0.9 s (the loads drop and re-pick with R, as FX-CM records). New calls refused below 18 VAC on the ramp. |
| P4 | **C loss**: the thermostat's C lead only is opened through FX-DIP (1.1, 2.5 and 10 s, and permanent), with W1 + G, then Y (direct); and `cool` (adapter). Repeat (a) with the cell ready, (b) with the cell not ready (within 5 min of power-up), and (c) with a **test build that hangs** after PF. | (a) Firmware all-off at **T_C_LOST = 1.0 s ± 0.1 s** after PF, in the order Y → W1 → G. State persisted (checked after restore). FX-MQTT receives the alert ≤ 5.0 s after T_C_LOST. Device dark ≤ 7.5 s after PF. (b) All-off as (a); the publish may fail; A21 reported at the next boot. (c) The **hardware** clears ARM **1.2–2.0 s** after PF. **In every run, no gate is on and no channel conducts later than 2.0 s after PF** (scope on every gate and terminal; adapter mode: FX-AD outputs off ≤ 2.0 s + 60 ms). |
| P5 | **R/C swapped** at the thermostat (= T-F13d) | no damage; PCT blocks ARM; commissioning fault; 0 FX-E detects and 0 pickups |
| P6 | **MODE mismatch**: link DIRECT with setting ADAPTER, and the reverse (= T-F13c) | M12 safe mode ≤ 1 s; INSTALLER re-arm |
| P7 | **Hold-timer and PF proof test** (M3). (a) Boot self-test result vs the scope. (b) FX-SH: timing C open; timing C shorted; timing R open; PF comparator forced low with V_bus actually low (stuck comparator). | (a) Self-test time within 1.2–2.0 s and equal to the scope within 10 ms. (b) C open → trips at once, so the self-test reads out of band → `F_PF_HW`, ARM refused. C shorted → ARM never allowed → `F_PF_HW`. R open → no trip by 2.0 s → `F_PF_HW`, ARM refused. Stuck comparator → ADC cross-check `F_PF_HW` ≤ 1 s. |
| P8 | **Hold-up cell.** (a) From 0 V (below the 0.8 V ICHG test condition, so record the current there separately): measure I_CHG over 0.9–2.3 V and store it as `I_CHG_cal`; two-point V_SUP calibration (≈ 1.0 V and ≈ 2.4 V) against the DMM; the time to "ready" (measured 2.39 V) and the termination voltage. (b) Cell isolated by its test link: constant-current discharge with FX-LOAD, 2.45 → 1.75 V, at 23 °C and at 0 °C (if a cold chamber is available; otherwise record "not tested"). (c) Firmware C_est vs the measured C. (d) V_SYS at the module during a 1.73 W peak (TX + backlight) with the cell at 1.75 V OCV and VIN removed. (e) NTC injection (FX-SH resistor substitutes): 58 °C, then 51 °C; then open and short. (f) DCL after 72 h at 2.5 V. | (a) I_CHG 40–60 mA from 0.8 V up; the < 0.8 V current recorded. Termination **2.45–2.55 V** (VCHG ± 2 % [datasheet]). Time to ready ≤ **16.3 min** (and so < the 20 min M17 limit; no M17 raised). (b) Measured C ≥ 0.9 × 12 F = 10.8 F at 23 °C. Usable energy at 23 °C ≥ 8.7 J / (0.70 × 0.95) = **13.1 J** [calculated: the new-cell energy needed to still give 8.7 J at end of life and 0 °C]. (c) C_est within **±6 %** of the measured value (calibrated unit). An uncalibrated build never raises degraded. (d) V_SYS ≥ 3.0 V throughout; no brown-out. (e) At 58 °C Q_CELL opens (charge current < 1 mA), hold-up not ready, M17 raised; resumes at 51 °C. Open and short → NTC fault, treated as hot (charging stopped, M17). (f) ≤ 30 µA (arch S15). |
| P9 | **Cell OV** (M18): test voltage injected into the OV comparator input (FX-SH). **No real overvoltage is applied to the cell.** | Q_CELL opens ≤ 1 ms after the injected 2.65 V; LATCH_M18 set and read back; `F_HOLDUP_OV`; calls unaffected |
| P10 | **Restart after shutdown (R1, arch §3.6).** FX-DIP opens R–C (all with the cell ready): (a) restore 30 s after the device is dark; (b) restore during the publish step; (c) restore within 0–20 ms of RUN_HOLD release (FX-DIP triggered from the RUN_HOLD line, 10 phases); (d) test build that hangs with RUN_HOLD high after PF, input left off; then restore. (e) Input lost during early boot (before RUN_HOLD is set). | (a) boots with no firmware action; normal boot rules (min-off timers) in the log. (b) sequence completes, software reset ≤ 1.0 s after the last step + boot time, then a normal boot. (c) boots in every phase; **never stays dark with power present** (observe 60 s). (d) calls off by 2.0 s (hold timer); the converter runs until the cell UVLO; on restore it boots. (e) dark at once; no output conduction. EN, VIN_OK, RUN_HOLD, V_SYS captured each time. |
| P11 | **ADC scaling (R6, arch §3.7).** (a) V_bus: bench DC injection at 10, 15, 21, 40 V (thermostat from FX-DC, comparator inputs live). (b) V_AC: one-point calibration at 24.0 VAC (meter), then a slow 24 → 17 VAC ramp and back. (c) V_SUP and NTC ratio: compare to the DMM at five points. (d) `F_PF_HW` bands: FX-SH forces PF while V_bus = 22 V, and releases it (comparator output forced high-side) while V_bus = 13 V. | (a) reading within ±0.5 V; PF trips at 15.0 ± 0.3 V and releases at 20.0 ± 0.4 V. (b) `ac = low` asserted when the meter reads 18.7 ± 0.3 VAC (calibrated), released ≤ 19.2 + 0.3 VAC; new calls refused below it, running calls continue. Uncalibrated reading within ±0.7 VAC (recorded). (c) V_SUP within ±35 mV uncalibrated, ±5 mV calibrated; NTC temperature within ±2.5 K of the reference thermometer. (d) `F_PF_HW` ≤ 1 s + 100 ms in both; ARM refused; ACK re-arm runs P7 first. |

### 6.2 No-call on electronic inputs (N1–N2)

| ID | Test | Pass/fail |
|---|---|---|
| N1 | DUT channels W1, Y1 and G (direct) and the adapter outputs Y-out and G-out (adapter mode) on every FX-E setting. Run all non-call states: boot, power cycling, PCT every tick, OTA, P3 ride-through, P4 shutdown, P7 self-test, TEST-mode self-tests. | **0 detects** (threshold and fast detectors) over 1 h per corner. Induced voltage across Rn ≤ 50 % of the lowest threshold (≤ 1.8 V rms on E4). |
| N2 | Off-state current into each non-calling terminal, through all paths at once (senses, TS strings, switch, TVS, R–C sense), at 30 VAC and 40 °C board ambient, with the master open and closed (another channel calling) | **≤ 8.0 µA rms**, with the §3.5 guard band: reading ≤ 7.2 µA. The method and the FX-REF check are recorded. |

### 6.3 Interlock, break-before-make, PCT, open-load and status register (I1–I10)

| ID | Test | Pass/fail |
|---|---|---|
| I1 | 1000 W1 ↔ Y1 changeovers per corner (direct), and 1000 W1 ↔ `cool` (adapter), with the gate voltages and switch currents captured | **0 overlap**; dead time ≥ 50 ms (minimum measured) |
| I2 | Firmware requests W1 and Y together (test build) | neither, or only the first, is enabled; no overlap |
| I3 | Gate discharge with the TPSI3050 primary unpowered | gate < V_GS(th),min within 5 µs |
| I4 | **TEST-mode dead-time self-test** (M10). Repeat with the timer capacitor at its −20 % tolerance (FX-SH substitute). | ≥ 50 ms nominal; ≥ 45 ms at tolerance. Firmware's self-test agrees with the scope within 1 ms. No terminal current above N2 during the test. |
| I5 | **PCT signatures** (arch §5.4): healthy; channel short (full); channel half-wave short; open load; master short; no AC; detector clamp stuck | PERMIT and the latched fault match the table in every case. PCT ≤ 40 ms. **The master never closes** on any non-healthy signature. |
| I6 | **Absent channel.** G with PRESENT = 0 and nothing connected; then 24 VAC applied to the absent G terminal | no fault and no "short" for the absent channel. Voltage on the absent terminal → commissioning fault, ARM refused. |
| I7 | **Open-load discrimination** (TS_x, M16 = T-F16). For each channel and for 1, 2 and 3 present channels: load = FX-C1/C2/C3, E1–E4, **E5 (1 MΩ)**, open | Coils and E1–E4 → "loaded". Open → `F_OPEN_x`. TS margin: open ≥ 2 × threshold, loaded ≤ 0.5 × threshold (arch §5.4). E5 result recorded: it defines the high-impedance limit. **Blocking scope:** an open Y1 blocks only Y1, and a W1 call (frost heat) still runs. |
| I8 | **Y-only unrepresentable** (adapter mode): a test build requests Y without G; then EN_YB is forced low during `cool` | the line never carries the positive half alone. EN_YA falls with EN_YB (scope, ≤ 1 µs). The adapter shows idle. |
| I9 | **Status register and attribution (R4, R5; arch §5.7).** (a) Boot latch test: BLK_TEST, read, CLR_BLK, read. (b) Integrity bits: the chain's data line held high, then low (FX-SH). (c) For each channel x and polarity: FX-SH shorts that MOSFET (one polarity) during another channel's call; and opens it (M7) while commanded. (d) R–C interrupted mid-call (FX-DIP, 2 cycles and 0.5 s). | (a) every latch reads set, then clear. (b) `F_READBACK_HW`, ARM refused. (c) exactly the expected M6_x± or M7_x± bit set; no other channel's bit; adapter: Y1+ = Y code, Y1− = G code; firmware's scope matches arch §5.5. (d) if M6 bits set they span ≥ 2 channels and firmware classifies `F_AC_INTERRUPT` (post-trip PCT) or M3; never a single-channel short. |
| I10 | **Clear-strobe gating (R4).** (a) With ARM = 1 and a call on, BLOCK_G set by FX-SH, then CLR_BLK pulsed and then held high (test build). (b) CLR_YPF held high through a P3 dip. (c) While PF is asserted, CLR_YPF pulsed. | (a) BLOCK_G stays set while ARM = 1 (the G channel stays off); it clears only after ARM falls. A held CLR_BLK is found by the next boot latch test (`F_READBACK_HW`). (b) `Y_PF` clears when PF releases; firmware raises `F_READBACK_HW` at the next boot (P7 forced PF). Y still waits for min-off (firmware). (c) `Y_PF` stays set. |

### 6.4 Watchdog, reset and UVLO (W1–W5)

TPS3430 strapped SET0 = SET1 = 1: lower window 680–920 ms, upper
1360–1840 ms [datasheet: arch S19]. Valid kicks fall inside 920–1360 ms.

| ID | Test | Pass/fail |
|---|---|---|
| W1 | CPU halted (debugger) with LEDC/RMT still running and a call on | all channels and the master off **≤ 1.84 s after the last valid kick + ≤ 10 µs**. ARM stays clear until the re-arm sequence. |
| W2 | Test builds: kick early (< 680 ms); kick late (> 1840 ms); a PWM on WDI at 2 Hz and at 0.5 Hz | WDO and a trip in each case |
| W3 | 100 power-on cycles (FX-DIP, 10 s off) and 100 brown-outs through the rail supervisor (cell isolated), all EN lines and gates captured (M2) | 0 output pulses ≥ 1 µs; FX-E fast detector 0 events |
| W4 | Calls on for 8 h, normal operation | call held; every kick in the window; 0 faults |
| W5 | The boot self-test deliberately misses one kick | WDO observed; ARM clears and is refused until the self-test passes |

### 6.5 Furnace adapter (AD1–AD14)

FX-AD on the bench, thermostat in MODE = ADAPTER, connected through FX-RUN.
Corner matrix as above.

| ID | Test | Pass/fail |
|---|---|---|
| AD1 | **Commissioning check** (arch §6.4): fan only / cool / heat, with an observer at FX-CM who is **blind** to the wiring | the observed outputs match the table; the procedure is completed from the written instructions only |
| AD2 | **Decode truth table** at 20/24/30 VAC, RUN-L and RUN-S: none / negative half / full wave / **positive half alone** | outputs idle / G / Y + G / **idle**, 1000 transitions each, 0 errors. Pick ≤ 50 ms + relay operate. **T_A_FAILSAFE: drop ≤ 60 ms** from drive removal (scope from EN to the FX-CM contact). |
| AD3 | **Noise and leakage immunity.** 100 µA rms injected onto YG (270 kΩ from R); 1 and 2 cycles of a single polarity; chopped half-cycles; the thermostat's off state on RUN-S | **no decode** at 100 µA (≥ 10 × below the 1 mA threshold); no pick for < 3 cycles; no output during any thermostat non-call state |
| AD4 | **Adapter W/Y interlock.** W energised at the furnace side while `cool` is decoded. Then repeat with the thermostat interlock defeated in a test build, so that the adapter is tested on its own. | Y-out drops ≤ 60 ms after W appears. Y-out never closes while W is present. G-out is unaffected. |
| AD5 | **Adapter fault injection** (FX-SH): each opto shorted; K_Y1 weld; K_Y2 weld; K_G weld; decoder channel open | **No single fault energises Y-out.** A G weld runs G-out (recorded). A single Y weld is found by the service check at the contact test points. Behaviour is recorded for each fault, with FB1 indications. |
| AD6 | **Adapter outputs swapped** (Y-out ↔ G-out) | not electrically detectable. Pass = the AD1 procedure finds it (blind operator). |
| AD7 | **YG open or adapter missing.** (a) Before a call; (b) mid-call (with FB1) | (a) PCT: `F_OPEN_Y1` (M16); only the YG line is blocked; a W1 call still runs. (b) M19 `F_ADAPTER_LINK` ≤ 200 ms; the line dropped. |
| AD8 | **YG shorted to C.** First by test-current injection into the YG-shunt OC comparator; then a **real short behind the 120 Ω limiter only** (peak ≤ 0.33 A at 30 VAC [calculated]) | M8 trip ≤ 10 µs in both; INSTALLER re-arm; no damage |
| AD9 | **FB1 thresholds and mismatch** (FB1 adopted). Per-polarity YG current at 20/24/30 VAC, RUN-L and RUN-S, for: decoder only; decoder + R_SIG. Then: adapter R–C removed; a relay coil opened. | Decoder only: < I_CONF − 2 mA and > I_LINK + 2 mA. With R_SIG: > I_CONF + 2 mA (arch §6.6). 1000 decisions, 0 errors. Mismatch → M19 ≤ 200 ms. |
| AD10 | **Adapter outputs on loads:** Y-out and G-out on FX-C1, C3 and E1–E4 | contacts close and open reliably (FX-CM). FX-E detects when on and **0 detects** when off. Off-state leakage per output ≤ 8 µA (§3.5 method and guard band). Chatter and hum on coils ≤ the baseline + 3 dB (FX-MIC). |
| AD11 | **Adapter thermal**: 4 h in the heat box at 70 °C with `cool` continuous and FB1 active | every component ≤ its rating − 20 °C |
| AD12 | **Power:** adapter R–C input at the corners with both outputs on | ≤ 2.5 VA (arch §2.3). Thermostat + adapter ≤ 5 VA. |
| AD13 | **Adapter supply loss**: adapter R–C opened through FX-DIP mid-`cool` | relays drop, Y-out and G-out off. With FB1: M19. W1 unaffected. |
| AD14 | **FB1 comparator self-test (R2, M20; arch §6.6).** (a) Boot and daily self-test, both polarities, levels L1/L2/L3, with the comparator outputs captured. (b) Attempt the injection during `fan` and during `cool` (test build). (c) Each comparator output forced stuck high, then stuck low (FX-SH); the YG OC comparator disabled. (d) YG shunt opened; shunt shorted. | (a) L1: I_LINK only; L2: I_LINK + I_CONF; L3: OC trip, ARM cleared, not counted as M8. ≤ 100 ms. (b) injection blocked by hardware (no change in the line current or comparator outputs). (c) stuck high → caught by the idle check or the first-2-cycles check: `F_FB1_SELFTEST`, `confirm_scope = line`. Stuck low → self-test fails (and M19 at the next command). OC disabled → L3 fails: YG line blocked, W1 still available, INSTALLER. (d) both → M19 at the next command. |

### 6.6 OTA reboot and rollback (O1)

| ID | Test | Pass/fail |
|---|---|---|
| O1 | OTA with no call active; forced reboot mid-write; forced rollback; C loss (P4 fixture) during the download | outputs stay off throughout; ARM is not set until the boot self-test passes; the device returns to a valid image; min-off timers applied; the C-loss shutdown abandons the OTA cleanly |

### 6.7 C-wire commissioning and miswire (C1–C6)

| ID | Test | Pass/fail |
|---|---|---|
| C1 | Correct C, MODE and settings agree, both modes | commissioning passes; P1 limits hold |
| C2 | **Planned, not demonstrated.** A call fixture (FX-C3, then FX-C1) wired **as the C conductor** (a call wire landed on C) | **Record only.** A pickup is **expected**: the fixture is in the supply path (arch §5.6). Record whether the DUT starts, the fixture current, pickups, and the input current. Required: no damage, input ≤ 150 mA rms, and the installer procedure (AD1 / C1) detects the miswire. |
| C3 | **Planned, not demonstrated.** The same with FX-E1–E4 as the C conductor | record start-up, detects and currents. The same requirements as C2. |
| C4 | C loss | see **P4** |
| C5 | MODE or settings mismatch | see **P6** |
| C6 | Debug connected through FX-USB while powered | ≤ 10 µA between USB ground and any 24 VAC terminal (§3.5 method) |

### 6.8 Thermal (TH1–TH2)

| ID | Test | Pass/fail |
|---|---|---|
| TH1 | **Overtemperature trip (M9)**: inject the 100 °C NTC value (FX-T decade box) during a call; then open the NTC | trip ≤ 1 s in both cases; ACK re-arm refused until the injected value is below 70 °C |
| TH2 | **Self-heating**, 4 h at 23 °C and 40 °C ambient, enclosure prototype if available: screen always-on at full brightness, Wi-Fi traffic (B2), BLE schedule (B3), a W1 call into hot FX-C1, the cell charging from empty at the start | Record the sensor-tab rise for firmware compensation. Every component ≤ its rating − 20 °C. **Cell ≤ 60 °C at 40 °C ambient**; otherwise the placement changes (arch §3.4). |

## 7. Fault-injection tests (proof tests for arch §5.5)

Faults fall into three classes:

- **P, DUT-preventable:** a single fault inside the thermostat or adapter. The
  matrix deadline applies.
- **X, externally asserted:** a condition imposed from outside (AC loss,
  backfeed). The DUT must not be damaged and must not make an uncommanded call.
  It may not be able to prevent the condition.
- **M, installer-detectable miswire:** caught only by the commissioning
  procedure, unless stated.

Every T-F record also checks the **blocking scope** in arch §5.5: which
channels are blocked after the trip, and that the others re-arm AUTO.

| ID | Class | Row | Injection | Pass/fail (equals the arch §5.5 deadline and scope) |
|---|---|---|---|---|
| T-F2 | P | M11 | WDO held "OK" (FX-SH) | boot self-test refuses ARM; INSTALLER re-arm only |
| T-F3 | P | M4 | Primary interlock output forced so that EN_W1 and EN_YA are both high, with a W1 call running and Y requested | the redundant AND opens both gates ≤ 20 µs; **0 simultaneous conduction** at the terminals; ARM clear; `F_INTERLOCK`; all blocked |
| T-F4a | P | M5 | W1 channel switch shorted **before** a Y request | PCT denies PERMIT; **the master never closes**; 0 call; 0 overlap; all blocked (unattributed) |
| T-F4b | P | M10 | Dead-time timer shorted | TEST-mode self-test fails; ARM refused; no call made during the test |
| T-F5a | P | M5 | One MOSFET of a channel pair shorted (half-wave) before a call | PCT one-polarity signature; PERMIT denied; `F_STUCK_ON` |
| T-F5b | P | M6 | Short applied across S_W1 (relay in FX-SH) **during** a Y call | trip ≤ 25 ms; overlap at the W1 terminal ≤ 25 ms, once; latched. The post-trip PCT classifies a short; all blocked. In adapter mode, the overlap at the FX-AD outputs is ≤ 85 ms. |
| T-F5g | P | M6 | Short across S_G (direct), or QB only (adapter), **during** a W1 call | trip ≤ 25 ms; **only G (or the YG line) blocked**; W1 re-arms AUTO (fan expected whenever the master is closed) |
| T-F6 | P | M5b | Master switch shorted | PCT "MS not seen"; `F_MASTER_SHORT`; ARM refused; no call, **frost heat included** (lead ruling) |
| T-F7a | P | M5 | A channel gate-driver secondary forced on before a call | as T-F4a |
| T-F7b | P | M6 | The same driver forced on during another channel's call | as T-F5b |
| T-F8 | P | M5 | Channel TVS shorted | as T-F4a; no thermal event (FX-T) |
| T-F9 | P | M8 | Test current injected into the bus OC comparator (> 5 A peak equivalent), and into the YG-shunt comparator (> 100 mA). **No real short.** | trip ≤ 10 µs; INSTALLER re-arm |
| T-F10 | P | M14 | Channel TVS removed; Y released from hot FX-C1 at 30 VAC | turn-off overshoot ≤ 0.8 × V_DS, **otherwise stop** (§8) |
| T-F12 | P | M7 | A commanded channel made non-conducting: MOSFET source link opened (FX-SH), then the driver EN held low | ≤ 25 ms; `F_NO_RESPONSE_x`; **BLOCK_x only**, no ARM clear; the partner and frost heat still available |
| T-F12s | P | M7 | Sense detector forced stuck high | the self-test clamp catches it: `F_READBACK_HW`, ARM refused |
| T-F13a | M | — | W1/Y1 swapped at the harness | **Not electrically detectable.** Pass = the installer check finds it on the bench (operator blind to the swap). |
| T-F13b | M | — | Call wire on C | per C2/C3 (planned) |
| T-F13c | P | M12 | MODE or PRESENT readback differs from the configuration | = P6 |
| T-F13d | M | — | **R/C swapped** at the thermostat | = P5 |
| T-F13e | M | — | R connected to the G terminal | result recorded. The expected outcome (unexpected voltage or a PCT signature blocks ARM) is derived from the Gate 2 schematic before the test. |
| T-F14 | X | — | External 24 VAC back-fed onto an off channel's load side through 1 kΩ | no damage; no uncommanded call; read-back reports the unexpected voltage |
| T-F15 | X | M6 / M3 | AC removed (FX-DIP) during a call, then restored | per P3/P4. Any M6 trip classifies as `F_AC_INTERRUPT`; AUTO re-arm with min-off; ≤ 3 AUTO re-arms in 24 h. |
| T-F16 | P | M16 | Open load or open YG | = I7, AD7(a) |
| T-F17 | P | M3 | Hold-timer and PF faults | = P7 |
| T-F18 | P | M18 | Cell OV | = P9 |
| T-F19 | P | M19 | Adapter feedback mismatch | = AD9, AD13 |
| T-F20 | P | M20 | FB1 comparator self-test failure | = AD14 |
| T-F21 | P | M6/M7 attribution; R4 latches | Attribution and clear gating | = I9, I10 |
| T-F22 | P | — (R1) | Restart after shutdown | = P10 |
| TH1 | P | M9 | see §6.8 | see §6.8 |

The M1/M2 proof tests are W1, W2, W3 and W5. M15 is covered by AD5 and AD6.
M17 is covered by P8 (and its 20 min charging trigger by P8(a) with FX-SH holding V_SUP below 2.39 V for 21 min: M17 raised at > 20 min, not before).

**Double faults** are out of the single-fault contract and are not tested for
a bound. When one is encountered, the result is recorded.

## 8. Stop conditions (the operator stops, de-energises and records)

- Any **unexpected** pickup or detect outside a test that expects one.
- **Any gate on, or any channel or adapter output conducting, later than
  2.0 s (+ 60 ms at the adapter) after PF** in P3, P4 or P7. This is a
  safety-function failure: stop and escalate to the lead.
- Smoke, odour, visible damage, any component > 85 °C, or the hold-up cell
  > 60 °C, bulging or venting.
- Cell voltage > 2.65 V.
- Source current > **I_SUS = 1.0 A rms for > 1 s** outside a declared inrush
  window (≤ 200 ms), or any fuse operation.
- Switch overshoot > 0.8 × V_DS.
- An FX-REF check outside ±0.5 µA. This voids the µA session; it is not a
  safety stop.
- Any need to connect to mains-voltage contacts, a furnace cabinet or installed
  equipment: stop and escalate to the lead.
- Operator doubt about safety.

## 9. Records, waveforms and logs

Each test ID gets a record in the repo, `bench/records/<date>-<test>.md`,
containing the revision block (§2) and:

- **Waveforms** (scope files plus PNG):
  - terminal voltage and current;
  - V_bus, PF, `Y_PF`, the ARM and WDO lines and the hold-timer node;
  - gate voltages and EN lines;
  - the sense and TS comparator outputs;
  - the YG current per polarity (adapter mode);
  - V_SUP and V_SYS;
  - contact monitor and FX-E detector outputs;
  - the FX-DIP trigger.

  At least one capture per corner, plus every fault or stop event. **Every
  T-F and P3/P4/P7 test needs a capture showing the deadline.**
- **Logs:**
  - the DUT firmware log: power state, V_bus, V_AC, V_SUP, cell temperature,
    C_est, `I_CHG_cal`, PCT results, the **full status-register dump** (arch
    §5.7) before and after every fault event, fault codes and blocking scope;
  - EN, VIN_OK and RUN_HOLD captures for P10;
  - FX-MQTT receive log;
  - power-analyser logs (V_rms, I_rms, I_pk, VA, W, PF);
  - DC energy logs (B4) and FX-LOAD logs (P8);
  - temperatures and SPL;
  - the µA method and FX-REF readings.
- **Result:** pass or fail against the limit, with the measured value and its
  uncertainty. The operator signs every record. Agents may analyse records but
  cannot produce or attest them.

## 10. Open items for this plan

- Operator name (Stefan or a named person): **TBD**.
- The exact instruments available to Stefan: TBD. Equivalents are fine if they
  meet §3.5. A 0 °C chamber for P8(b) is optional.
- The fuse part number and time-current curve; the F1 part (after the FX-C1
  inrush I²t measurement).
- Schematics for FX-E, FX-SH, FX-RUN and FX-DIP, at Gate 2.
- The reference-node decision (arch §8), at Gate 2.
- The expected T-F13e outcome, from the Gate 2 schematic.
- Resolved in v4: the TPS61094 VCHG (±2 %) and ICHG (±20 %) tolerances
  [datasheet]; FB1 adopted; no frost exception after M5b (lead rulings).
- Whether ICHG holds its tolerance at VIN = 3.5 V and below V_SUP = 0.8 V:
  measured in P8(a).
- The FB1 injection network and the shift-register chain, at Gate 2 (AD14, I9).
- Availability of FX-C1–C3, the TPS61094, the SCCS30B126SRB cell, the
  TPSI3050, the TPS3430 and the adapter relays is **unverified**.
