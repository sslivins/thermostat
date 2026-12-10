# Bench plan: rev A C-powered thermostat, hold-up, furnace adapter and fault matrix (draft v5)

Status: **Gate 1, v5 for delta review** (Gate 1 delta review #2: F17–F20, F22,
F23; control-spec v6 R11).
Author: hw-electronics. This is a plan. **It authorises no physical work**: no
purchase, no fabrication, no energising.

It is the companion to [power-architecture.md](power-architecture.md) v4.3.
Section references to that file are written "arch §x". Task record:
<https://github.com/sslivins/thermostat/issues/1>.

Tags are as in arch. Every pass/fail limit is a **[design limit]**: a chosen
requirement that still needs review. **No result in this file exists yet.**

## 0. Changes

### 0.0 Changes from v4 (v5)

| v4 item | v5 | Reason |
|---|---|---|
| Sustained-fault limit enforced by the operator watching an alarm | **FX-LIM** automatic source trip (> 1.0 A rms for > 1.0 s, latching), proven before each session; **FX-SHORT** real-fault fixture with a rated fault-energy envelope | F23 |
| T-F9 "injection, no real short" was the only M8 proof | T-F9 = threshold injection only; new **T-F9R** = real limited-source short | F23 |
| P3 dips 1–5 cycles, PF-based | P3 rebuilt: sub-half-cycle notches, AC_FAIL/GAP floor, sags, repeated dips, contactor-inrush sag, coil must-release, Y never re-picks, min-off restarted from GAP | F17, R11 |
| P4 "≤ 2.0 s after PF (+ 60 ms)" | measured **from the FX-DIP source cut to de-energised terminals / FX-AD outputs**: pass ≤ 1.80 s, stop > 2.0 s; C-only, R+C, R-only, brown-out, hung build, empty cell, return races; publish recorded only | F17, F22 |
| P7 band 1.2–2.0 s after PF | **1.30–1.60 s after a forced AC_FAIL**; ACS stuck-present / stuck-absent faults | F17 |
| P8 12 F limits | 15 F: C ≥ 13.5 F, ≥ 11.5 J new at 23 °C, ready ≤ 19.1 min, M17 at > 25 min, C_est threshold 8.3 F; **P8(h)** shutdown from the ready floor; **P8(g)** boost efficiency; P8(d) supervisor margin | F22, F18 |
| B4 limit 4.83 J "at the V_SYS input" (mixed rail/cell) | B4 rail-side ≤ 4.11 J; cell side computed with P8(g) η | F22 |
| I1 ≥ 50 ms, I4 ≥ 45 ms at tolerance | one line everywhere: **measured ≥ 50 ms**; I4 adds an out-of-tolerance capacitor that M10 must catch | F19 |
| I3 gate discharge with primary unpowered (5 µs) | I3 = supervisor path (all gates off while VDDP ≥ 3.0 V) plus loss-of-supply timing recorded for information | F18 |
| I5 "PERMIT denied for x" | M16: PERMIT granted, BLOCK_x set; the master closes for the others | F19 |
| W1–W5 toggle-based | **W1–W6** falling-edge contract: early, edge-spacing limits, late, PWM, doubled pulse, stuck high/low, pulse width | F18 |
| T-F3 redundant AND ≤ 20 µs | arbiter: simultaneous and staggered primary failures, gate captures, arbiter-alone failure | F19 |
| T-F5b/T-F5g/T-F12 ≤ 25 ms, adapter ≤ 85 ms | ≤ 28 ms; adapter ≤ 27 ms (AD4); G-only scope only after a healthy post-trip PCT | F19 |
| AD5 fault injection read by status bits | adapter single failures judged **at the terminals on real loads** (FX-CM, FX-E) | F23 |
| — | **AD15** Y-requires-G (open K_G); **AD16** A75 cooling hold on the adapter fixture; **AD17** FB1 freshness, restart and pre-existing signatures; **AD14(e)** Q-S2 coincident real fault | F20, F18 |
| §8 stop "2.0 s after PF" | stop > 2.0 s from the source cut; recovery after a short dip is expected and is not a stop | F17, F23 |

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
  - ride-through, short-gap detection (GAP), C-loss shutdown and the hard
    2.0 s limit from loss of 24 VAC to de-energised terminals, adapter
    included;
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
  - **Automatic limit (v5, F23): FX-LIM.** A commercially built, enclosed
    current-monitoring relay on SRC-R driving a contactor (or a rated AC
    solid-state relay) that **opens SRC-R when the current exceeds 1.0 A rms
    for > 1.0 s**, and latches open until the operator resets it [design
    limit]. Inrush windows ≤ 200 ms are inside its delay. It is in circuit for
    every energised test, before the DUT and after the source fuse.
  - **FX-LIM proof before each session:** switch a 20 Ω ≥ 50 W resistor across
    SRC-R/SRC-COM at 30 VAC (1.5 A): FX-LIM must open within **1.0–1.5 s**;
    then 40 Ω (0.75 A) for 10 s: no trip. Both recorded; otherwise no
    energised test that session.
  - **Envelope.** With FX-LIM, the worst sustained bench fault is 1.0 A rms for
    ≤ 1.5 s, ≈ 45 J from a 30 VAC source [calculated]; currents large enough to
    blow the 1 A time-lag fuse end sooner. Every fixture in a fault path is
    rated for that, and FX-SHORT (below) for its own larger envelope.
  - **Stop.** Any FX-LIM operation outside a test that expects it is a stop
    (§8). The power analyser also alarms at I_SUS.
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
| FX-DIP | **Interruption fixture.** A zero-cross-capable, phase-controlled solid-state switch (with a relay alternative) that opens either **SRC-R and SRC-COM together** (R+C loss), **the thermostat's C lead only** (C loss), or **SRC-R to the loads only** (R loss), for a programmed time. Settings: **notches 1, 2, 3, 4 and 6 ms** at 0°, 45° and 90°; 1, 2 and 5 cycles; 0.5, 0.9, 1.0, 1.1, 1.3, 1.5, 2.5 and 10 s; **repeat mode** (N gaps of t every T). Low-voltage side only; driven by a pulse generator, with the trigger logged. | P3, P4, P7, P10, AD13, AD17 |
| FX-SAG | **Sag fixture.** A second commercially built 24 VAC-class transformer behind its own autotransformer, preset to 18.0 / 17.5 / 16.5 / 15.0 VAC; FX-DIP's changeover switches the DUT's R–C between the main source and FX-SAG for a programmed time (1, 2, 5 cycles; 0.5, 2 s; sustained), both sources in phase (checked on the scope before use). | P3(c), P4(f) |
| FX-SHORT | **Real-fault fixture (F23).** A rated relay that applies a short from a chosen terminal (W1, Y1/YG, G, or a switch) to SRC-COM through **R_F = 4.7 Ω, ≥ 50 W, rated for ≥ 300 J in a single 1.5 s pulse** [design limit]. Prospective peak 9.0 A at 30 VAC, 7.2 A at 24 VAC [calculated]: above the 5 A M8 threshold, bounded by R_F and the source. If M8 fails, FX-LIM or the source fuse ends it. | T-F9R, AD8(b) |
| FX-SH | Fault-injection jumpers: a solder-link or relay short across each switch, TVS and gate-driver secondary; an open-link in each MOSFET source, sense string and **TS string**, the **hold-timer R**, and the **hold-timer C** (also a short); forces on the **PF and ACS comparators** (stuck "present" and stuck "absent"), the **primary interlock outputs** and the **arbiter outputs**; the **zero-cross input** of the FB1 capture logic; test-current injectors for the bus OC, **YG-shunt OC** and **cell OV** comparators (threshold checks only, T-F9). Adapter: a short across each decoder opto, jumpers across each relay contact (a simulated weld), and an **open-link in series with each relay contact** (K_G, K_Y1, K_Y2). | §7 fault tests, AD5, AD15, AD17 |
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
| B4 | **Shutdown-sequence energy, rail side:** the firmware's C-loss sequence (calls off, persist, one QoS 1 publish to FX-MQTT, true shutdown) triggered by a test hook, measured at the V_SYS input | **E_rail ≤ 4.11 J** (arch §3.2), with the §3.5 DC-energy uncertainty. The cell-side figure E_cell = E_rail / η is computed with the η measured in P8(g) and must be ≤ 4.83 J; otherwise the hold-up is re-sized. Publish success recorded only. |
| B5 | OTA, 2 MB image, real AP | record only (no energy rule). The restart happens only in control-spec §2.5's no-pending-demand idle state: a test build with a channel `WAITING` on min-off, or a fan overrun pending, must defer the restart (logged). |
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
- release time;
- **hot must-release ≤ 16.0 VAC** for each FX coil used in P3 (arch §3.5: below
  the AC_FAIL sag floor). A coil above it is recorded, and V_LOW comes back to
  review before P3 runs with it.

| ID | Test | Pass/fail |
|---|---|---|
| P1 | **Input VA and current at the corners.** Worst-load state: screen full brightness, Wi-Fi TX test pattern, BLE window, all drives on, **cell charging from empty**. Then the same with the cell full. | **≤ 2.5 VA and ≤ 150 mA rms** at every corner (arch §2.2: 2.33 VA and 117 mA predicted at 20 VAC while charging; charging lasts up to 20.3 min with the 15 F cell). Record PF and crest factor. |
| P2 | **Inrush.** Cold plug-in through FX-DIP at 0° and 90° phase, 20 repeats at 30 VAC, cell empty. Then cell empty and C_bulk charged. | Peak ≤ 3.5 A, I²t recorded (for the transformer and PTC1). No M8 trip, no FX-E detect, no output conduction. Cell charge current **50 mA ± 20 %** (40–60 mA) [datasheet: arch S23, specified at VIN = 5 V; here VIN = 3.5 V]. |
| P3 | **Short dips, gaps and sags (F17, R11).** Direct mode with Y on FX-C1, W1 on FX-C2, G on FX-C3; then adapter mode (`fan`, `cool`) at FX-AD outputs. FX-CM on every load contact. Cell ready. (a) **Notches** (FX-DIP, R+C): 1, 2, 3, 4, 6 ms at 0°, 45°, 90°, 20 repeats each, at 20, 24 and 30 VAC. (b) **Gaps**: 1, 2 and 5 cycles; 0.5 and 0.9 s. (c) **Sags** (FX-SAG): 18.0, 17.5, 16.5 and 15.0 VAC for 1, 2 and 5 cycles and 0.5 s. (d) **Repeated dips**: 2-cycle gaps every 200 ms, and every 1 s, for 10 s. (e) **Self-inflicted sag**: FX-C1 pickup 100 times from the 40 VA source at 20 VAC and 24 VAC, AC_FAIL and the R–C waveform captured. (f) **Low load**: (a)–(c) with only FX-C3 (G) on. (g) **Natural crossings**: 1 h at 16.5 VAC and 1 h at 30 VAC with no dip. | (a) **Every coil dropout (FX-CM) coincides with GAP set; any dropout without GAP is a fail.** GAP set for every notch ≥ 3.3 ms; no GAP for ≤ 2.7 ms (record 3 ms). (b) and (c) **No reset** (the firmware log is continuous). AC_FAIL ≤ 3.3 ms after a gap starts, and ≤ 13.75 ms after the last peak for sags ≤ 16.5 VAC; never for 17.5 VAC or above. **EN_YA low ≤ 0.1 ms after AC_FAIL**; GAP set; **the Y contact never re-closes before the compressor min-off has run from the GAP time** (FX-CM; firmware log shows min-off origin = GAP timestamp ± 10 ms). W1 and G stay requested through ≤ 0.9 s (loads drop and re-pick with R, as recorded). Adapter: Y-out off ≤ 74 ms; G-out continues. (d) the hold timer accumulates: ARM clears no later than for a continuous loss of the same total AC_FAIL time; record the trip time. (e) **AC_FAIL never fires on FX-C1 pickup**; record the minimum R–C voltage. If it fires: fail, and V_LOW goes back to review (arch §3.5). (f) as (a)–(c). (g) 0 AC_FAIL events. **Recovery after any dip in P3 is expected operation, not a stop condition (§8).** |
| P4 | **Loss of 24 VAC → de-energised terminals (F17).** Time is measured **from the FX-DIP source cut** (trigger) to the last switched terminal (direct) or FX-AD output (adapter) losing R, on the scope; coil release recorded separately (FX-CM). Cases: (a) **C-only loss** (worst case: loads stay powered from R), W1 + G, then Y (direct), and `fan`, `cool` (adapter); permanent loss; cell ready. (b) As (a) with the cell **not ready** (within 5 min of power-up). (c) As (a) with a **test build that hangs** at AC_FAIL (hardware path only). (d) As (a) with the **cell link open** (empty cell). (e) R+C loss and R-only loss. (f) **Brown-out**: FX-SAG to 15.0 VAC sustained (PF stays released). (g) **Return races**: source restored at 0.9, 1.1, 1.5 and 2.5 s. 10 repeats per case and mode at 20 and 30 VAC. | **Pass: every terminal and FX-AD output de-energised ≤ 1.80 s after the cut** (guard band to the 2.0 s requirement; design worst case 1.674 s). **> 2.0 s is a stop (§8).** (a) Firmware all-off at T_C_LOST = **1.0 s ± 0.1 s after AC_FAIL** in the order Y → W1 → G; Y off ≤ 14 ms (direct), ≤ 74 ms (adapter); state persisted; device dark ≤ 7.5 s. **The FX-MQTT alert is recorded, not required** (best effort). (b) all-off as (a); A21 at the next boot. (c) hardware ARM clear **1.30–1.60 s after AC_FAIL**; terminals ≤ 1.80 s. (d) every gate off ≤ 50 µs after V_SYS < 3.15 V; no gate glitch on (W3 capture method). (e) as (a); R-only: loads lose R at once, the DUT stays up. (f) calls off by T_C_LOST; device stays up; calls refused until the source returns ≥ 19.2 VAC for ≥ 1 s. (g) no call re-asserts before min-off; never dark with power present (60 s). |
| P5 | **R/C swapped** at the thermostat (= T-F13d) | no damage; PCT blocks ARM; commissioning fault; 0 FX-E detects and 0 pickups |
| P6 | **MODE mismatch**: link DIRECT with setting ADAPTER, and the reverse (= T-F13c) | M12 safe mode ≤ 1 s; INSTALLER re-arm |
| P7 | **AC_FAIL, hold-timer and PF proof test** (M3). (a) Boot self-test: TEST forces AC_FAIL; scope EN_YA, GAP, the IRQ and ARM. (b) FX-SH: timing C open; timing C shorted; timing R open; ACS comparator forced "AC present" with the source cut; ACS forced "AC absent" with the source on; PF forced low with V_bus actually low. | (a) EN_YA low ≤ 0.1 ms, GAP set, IRQ seen, ARM low **1.30–1.60 s** after the forced edge; firmware's measured time equals the scope within 10 ms. (b) C open → trips at once → out of band → `F_PF_HW`, ARM refused. C shorted → ARM never allowed → `F_PF_HW`. R open → no trip by 1.60 s → `F_PF_HW`, ARM refused. ACS stuck present → PF backs up (Y_PF; firmware all-off ≤ 1.25 s after the cut) and `F_PF_HW` ≤ 1 s from the V_AC cross-check. ACS stuck absent → Y never enabled; ARM clears; `F_PF_HW`. Stuck PF → ADC cross-check `F_PF_HW` ≤ 1 s. |
| P8 | **Hold-up cell (15 F, F22).** (a) From 0 V (below the 0.8 V ICHG test condition, so record the current there separately): measure I_CHG over 0.9–2.3 V and store it as `I_CHG_cal`; two-point V_SUP calibration (≈ 1.0 V and ≈ 2.4 V) against the DMM; the time to "ready" (measured 2.39 V) and the termination voltage. (b) Cell isolated by its test link: constant-current discharge with FX-LOAD, 2.45 → 1.75 V, at 23 °C and at 0 °C (if a cold chamber is available; otherwise record "not tested"). (c) Firmware C_est vs the measured C. (d) V_SYS minimum during TX + backlight load steps (1.73 W peak) in boost, cell at 2.265 V and at 1.75 V OCV, VIN removed. (e) NTC injection (FX-SH resistor substitutes): 58 °C, then 51 °C; then open and short. (f) DCL after 72 h at 2.5 V. (g) **Boost efficiency** η at 0.75 W and 0.91 W rail load, V_SUP 2.265 → 1.75 V (cell-side and rail-side energy logged). (h) **Ready-floor shutdown:** cell set to **2.265 V** (FX-LOAD), then a P4(a) C-only loss with the B4 sequence. | (a) I_CHG 40–60 mA from 0.8 V up; termination **2.45–2.55 V**; time to ready ≤ **19.1 min**; no M17 before 25 min. (b) Measured C ≥ 0.9 × 15 F = **13.5 F** at 23 °C. Usable 2.265 → 1.75 V at 23 °C ≥ 7.65 J / (0.70 × 0.95) = **11.5 J** [calculated: new-cell energy that still gives 7.65 J at end of life and 0 °C]. (c) C_est within **±6 %** (calibrated unit); degraded only below 8.3 F; an uncalibrated build never raises degraded. (d) **V_SYS ≥ 3.15 V** throughout (no supervisor trip, arch §5.3). (e) At 58 °C Q_CELL opens (charge current < 1 mA), not ready, M17; resumes at 51 °C. Open and short → NTC fault, treated as hot. (f) ≤ 50 µA (arch S15). (g) η recorded; if η < 0.85 the arch §3.2 sizing is recomputed with the measured value. (h) the sequence completes with **V_SUP ≥ 1.75 V** at the end; repeat at 0 °C if available. |
| P9 | **Cell OV** (M18): test voltage injected into the OV comparator input (FX-SH). **No real overvoltage is applied to the cell.** | Q_CELL opens ≤ 1 ms after the injected 2.65 V; LATCH_M18 set and read back; `F_HOLDUP_OV`; calls unaffected |
| P10 | **Restart after shutdown (R1, arch §3.6).** FX-DIP opens R–C (all with the cell ready): (a) restore 30 s after the device is dark; (b) restore during the publish step; (c) restore within 0–20 ms of RUN_HOLD release (FX-DIP triggered from the RUN_HOLD line, 10 phases); (d) test build that hangs with RUN_HOLD high after AC_FAIL, input left off; then restore. (e) Input lost during early boot (before RUN_HOLD is set). | (a) boots with no firmware action; normal boot rules (min-off timers) in the log. (b) sequence completes, software reset ≤ 1.0 s after the last step + boot time, then a normal boot. (c) boots in every phase; **never stays dark with power present** (observe 60 s). (d) terminals de-energised ≤ 1.80 s after the cut (hold timer); the converter runs until the cell UVLO; on restore it boots. (e) dark at once; no output conduction. EN, VIN_OK, RUN_HOLD, V_SYS captured each time. |
| P11 | **ADC scaling (R6, arch §3.7).** (a) V_bus: bench DC injection at 10, 15, 21, 40 V (thermostat from FX-DC, comparator inputs live). (b) V_AC: one-point calibration at 24.0 VAC (meter), then a slow 24 → 17 VAC ramp and back. (c) V_SUP and NTC ratio: compare to the DMM at five points. (d) `F_PF_HW` bands: FX-SH forces PF while V_bus = 22 V, and releases it (comparator output forced high-side) while V_bus = 13 V. | (a) reading within ±0.5 V; PF trips at 15.0 ± 0.3 V and releases at 20.0 ± 0.4 V. (b) `ac = low` asserted when the meter reads 18.7 ± 0.3 VAC (calibrated), released ≤ 19.2 + 0.3 VAC; new calls refused below it, running calls continue. Uncalibrated reading within ±0.7 VAC (recorded). (c) V_SUP within ±35 mV uncalibrated, ±5 mV calibrated; NTC temperature within ±2.5 K of the reference thermometer. (d) `F_PF_HW` ≤ 1 s + 100 ms in both; ARM refused; ACK re-arm runs P7 first. |

### 6.2 No-call on electronic inputs (N1–N2)

| ID | Test | Pass/fail |
|---|---|---|
| N1 | DUT channels W1, Y1 and G (direct) and the adapter outputs Y-out and G-out (adapter mode) on every FX-E setting. Run all non-call states: boot, power cycling, PCT every tick, OTA, P3 ride-through, P4 shutdown, P7 self-test, TEST-mode self-tests. | **0 detects** (threshold and fast detectors) over 1 h per corner. Induced voltage across Rn ≤ 50 % of the lowest threshold (≤ 1.8 V rms on E4). |
| N2 | Off-state current into each non-calling terminal, through all paths at once (senses, TS strings, switch, TVS, R–C sense), at 30 VAC and 40 °C board ambient, with the master open and closed (another channel calling) | **≤ 8.0 µA rms**, with the §3.5 guard band: reading ≤ 7.2 µA. The method and the FX-REF check are recorded. |

### 6.3 Interlock, break-before-make, PCT, open-load and status register (I1–I10)

| ID | Test | Pass/fail |
|---|---|---|
| I1 | 1000 W1 ↔ Y1 changeovers per corner (direct), and 1000 W1 ↔ `cool` (adapter), with the gate voltages and switch currents captured | **0 overlap**; dead time **measured ≥ 50 ms** (minimum over all changeovers; the single t_bbm line, arch §5.2) |
| I2 | Firmware requests W1 and Y together (test build) | neither, or only the first, is enabled; no overlap |
| I3 | **Drive turn-off on rail collapse (F18).** (a) V_SYS ramped down at 0.5 V/ms (FX-DC programmable, cell link open) with every drive on into a resistive dummy load: capture the supervisor output, every EN, every VDRV and VDDP. (b) For information only: TPSI3050 primary supply removed with EN held high (supervisor disabled on the test link). | (a) every EN low and every VDRV < V_GS(th),min **≤ 50 µs after V_SYS crosses 3.10 V ± 1.5 %**, and **before VDDP falls below 3.0 V**. (b) the loss-of-supply turn-off time is recorded; it earns no credit (no datasheet maximum, arch §5.3). |
| I4 | **TEST-mode dead-time self-test** (M10). Nominal; timer capacitor at its −15 % tolerance corner (FX-SH substitute); then an out-of-tolerance −25 % capacitor. | Nominal and −15 %: **measured ≥ 50 ms**, self-test passes, firmware agrees with the scope within 1 ms. −25 %: firmware measures < 50 ms → M10, ARM refused. No terminal current above N2 during the test. |
| I5 | **PCT signatures** (arch §5.4): healthy; channel short (full); channel half-wave short; open load; master short; no AC; detector clamp stuck | PERMIT and the latched fault match the table in every case. PCT ≤ 40 ms. **The master never closes** on a short, master-short, no-AC or stuck-clamp signature. **Open load (M16):** PERMIT granted, BLOCK_x set; x never conducts and the master does close for another channel's call. |
| I6 | **Absent channel.** G with PRESENT = 0 and nothing connected; then 24 VAC applied to the absent G terminal | no fault and no "short" for the absent channel. Voltage on the absent terminal → commissioning fault, ARM refused. |
| I7 | **Open-load discrimination** (TS_x, M16 = T-F16). For each channel and for 1, 2 and 3 present channels: load = FX-C1/C2/C3, E1–E4, **E5 (1 MΩ)**, open | Coils and E1–E4 → "loaded". Open → `F_OPEN_x`. TS margin: open ≥ 2 × threshold, loaded ≤ 0.5 × threshold (arch §5.4). E5 result recorded: it defines the high-impedance limit. **Blocking scope:** an open Y1 blocks only Y1, and a W1 call (frost heat) still runs. |
| I8 | **Y-only unrepresentable** (adapter mode): a test build requests Y without G; then EN_YB is forced low during `cool` | the line never carries the positive half alone. EN_YA falls with EN_YB (scope, ≤ 1 µs). The adapter shows idle. |
| I9 | **Status register and attribution (R4, R5; arch §5.7).** (a) Boot latch test: BLK_TEST, read, CLR_BLK, read. (b) Integrity bits: the chain's data line held high, then low (FX-SH). (c) For each channel x and polarity: FX-SH shorts that MOSFET (one polarity) during another channel's call; and opens it (M7) while commanded. (d) R–C interrupted mid-call (FX-DIP, 2 cycles and 0.5 s). | (a) every latch reads set, then clear. (b) `F_READBACK_HW`, ARM refused. (c) exactly the expected M6_x± or M7_x± bit set; no other channel's bit; adapter: Y1+ = Y code, Y1− = G code; firmware's scope matches arch §5.5. (d) if M6 bits set they span ≥ 2 channels and firmware classifies `F_AC_INTERRUPT` (post-trip PCT) or M3; never a single-channel short. |
| I10 | **Clear-strobe gating (R4).** (a) With ARM = 1 and a call on, BLOCK_G set by FX-SH, then CLR_BLK pulsed and then held high (test build). (b) CLR_YPF held high through a P3 dip. (c) While PF or AC_FAIL is asserted, CLR_YPF pulsed. (d) **CLR_TEST** pulsed and held with `TRIP_TEST`, a BLOCK and a trip latch all set, with ARM = 0, then with FB_TEST ≠ 00. | (a) BLOCK_G stays set while ARM = 1 (the G channel stays off); it clears only after ARM falls. A held CLR_BLK is found by the next boot latch test (`F_READBACK_HW`). (b) GAP and `Y_PF` clear when the input recovers; firmware raises `F_READBACK_HW` at the next boot (P7 forced AC_FAIL). Y still waits for min-off (firmware). (c) GAP and `Y_PF` stay set. (d) only `TRIP_TEST` clears, and only with ARM = 0 and FB_TEST = 00; every other latch stays set. |

### 6.4 Watchdog, reset and UVLO (W1–W6)

TPS3430 strapped SET0 = SET1 = 1: tWDL 680–920 ms, tWDU 1360–1840 ms; only a
**falling** WDI edge is a kick [datasheet: arch S19]. Contract (arch §5.3): one
10–100 µs high pulse per tick, falling edges 950–1300 ms apart. Every W test
captures WDI, WDO, ARM, every EN and every gate.

| ID | Test | Pass/fail |
|---|---|---|
| W1 | CPU halted (debugger) with LEDC/RMT still running and a call on; then WDI forced **stuck high**, then **stuck low** (FX-SH) | all channels and the master off **≤ 1.84 s after the last falling edge + ≤ 10 µs**. ARM stays clear until the re-arm sequence. |
| W2 | Test builds: edges every **600 ms** (early); every **1900 ms** (late); PWM on WDI at 2 Hz and 0.5 Hz; a **doubled pulse** (two falling edges 1 ms apart) once | WDO and a trip in each case |
| W3 | 100 power-on cycles (FX-DIP, 10 s off) and 100 brown-outs through the rail supervisor (cell isolated), all EN lines and gates captured (M2) | 0 output pulses ≥ 1 µs; FX-E fast detector 0 events |
| W4 | Calls on for 8 h, normal operation, with edge spacing logged | call held; every falling edge **950–1300 ms** after the previous; 0 WDO |
| W5 | The boot self-test deliberately misses one kick | WDO observed; ARM clears and is refused until the self-test passes |
| W6 | **Contract corners**, 1000 kicks each: edge spacing fixed at 950 ms; at 1300 ms; pulse width 10 µs; 100 µs | 0 WDO in every case (margins 30 ms and 60 ms to the datasheet window) |

### 6.5 Furnace adapter (AD1–AD14)

FX-AD on the bench, thermostat in MODE = ADAPTER, connected through FX-RUN.
Corner matrix as above.

| ID | Test | Pass/fail |
|---|---|---|
| AD1 | **Commissioning check** (arch §6.4): fan only / cool / heat, with an observer at FX-CM who is **blind** to the wiring | the observed outputs match the table; the procedure is completed from the written instructions only |
| AD2 | **Decode truth table** at 20/24/30 VAC, RUN-L and RUN-S: none / negative half / full wave / **positive half alone** | outputs idle / G / Y + G / **idle**, 1000 transitions each, 0 errors. Pick ≤ 50 ms + relay operate. **T_A_FAILSAFE: drop ≤ 60 ms** from drive removal (scope from EN to the FX-CM contact). |
| AD3 | **Noise and leakage immunity.** 100 µA rms injected onto YG (270 kΩ from R); 1 and 2 cycles of a single polarity; chopped half-cycles; the thermostat's off state on RUN-S | **no decode** at 100 µA (≥ 10 × below the 1 mA threshold); no pick for < 3 cycles; no output during any thermostat non-call state |
| AD4 | **Adapter W/Y interlock.** W energised at the furnace side while `cool` is decoded. Then repeat with the thermostat interlock defeated in a test build, so that the adapter is tested on its own. | **Y-out drops ≤ 27 ms after W appears** (scope W-out to Y-out terminal; arch §6.4). Y-out never closes while W is present. G-out is unaffected. |
| AD5 | **Adapter single failures at the terminals (F23).** Each injected with Y-out on FX-C1 and G-out on FX-C3, then on FX-E1/E4, through RUN-S: each decoder opto shorted; K_Y1 weld; K_Y2 weld; K_G weld (jumpers across the contacts); decoder channel open; each contact opened (open-link). Every line state (idle, `fan`, `cool`) and a W call. | Judged **at the load terminals** with FX-CM and FX-E, not by status bits: **no single failure energises Y-out** (0 FX-C1 pickups, 0 FX-E detects on Y-out) in any state; no single failure energises Y-out without G-out. A G weld runs G-out (recorded). A single Y weld is found by the service check at the contact test points. FB1 indications and DUT fault codes are recorded as secondary evidence. |
| AD6 | **Adapter outputs swapped** (Y-out ↔ G-out) | not electrically detectable. Pass = the AD1 procedure finds it (blind operator). |
| AD7 | **YG open or adapter missing.** (a) Before a call; (b) mid-call (with FB1) | (a) PCT: `F_OPEN_Y1` (M16); only the YG line is blocked; a W1 call still runs. (b) M19 `F_ADAPTER_LINK` ≤ 200 ms; the line dropped. |
| AD8 | **YG shorted to C.** (a) Test-current injection into the YG-shunt OC comparator (threshold check). (b) **Real short** via FX-SHORT from YG to SRC-COM during `cool`, behind FX-LIM. | M8 trip ≤ 10 µs in both; (b) captured YG current, peak and duration; INSTALLER re-arm; no damage (visual, then a P1/AD2 re-check) |
| AD9 | **FB1 thresholds and mismatch** (FB1 adopted). Per-polarity YG current at 20/24/30 VAC, RUN-L and RUN-S, for: decoder only; decoder + R_SIG. Then: adapter R–C removed; a relay coil opened. | Decoder only: < I_CONF − 2 mA and > I_LINK + 2 mA. With R_SIG: > I_CONF + 2 mA (arch §6.6). 1000 decisions on **fresh frames** (CYC advancing by 1), 0 errors. Mismatch → M19 ≤ 200 ms. Adapter R–C removed: I_LINK present, I_CONF absent → `F_ADAPTER_NO_OUTPUT`. |
| AD10 | **Adapter outputs on loads:** Y-out and G-out on FX-C1, C3 and E1–E4 | contacts close and open reliably (FX-CM). FX-E detects when on and **0 detects** when off. Off-state leakage per output ≤ 8 µA (§3.5 method and guard band). Chatter and hum on coils ≤ the baseline + 3 dB (FX-MIC). |
| AD11 | **Adapter thermal**: 4 h in the heat box at 70 °C with `cool` continuous and FB1 active | every component ≤ its rating − 20 °C |
| AD12 | **Power:** adapter R–C input at the corners with both outputs on | ≤ 2.5 VA (arch §2.3). Thermostat + adapter ≤ 5 VA. |
| AD13 | **Adapter supply loss**: adapter R–C opened through FX-DIP mid-`cool` | relays drop, Y-out and G-out off. With FB1: M19. W1 unaffected. |
| AD14 | **FB1 comparator self-test (R2, M20; arch §6.6).** (a) Boot and daily self-test, both polarities, levels L1/L2/L3, with the comparator outputs captured. (b) Attempt the injection during `fan` and during `cool` (test build). (c) Each comparator output forced stuck high, then stuck low (FX-SH); the YG OC comparator disabled. (d) YG shunt opened; shunt shorted. (e) **Q-S2 coincident real fault:** during an L3 test, FX-SH sets a real latch (M9 via the NTC decade box at 100 °C; separately a BLOCK_G via an M7 injection prepared before the test; separately a latch already set before the test). | (a) L1: I_LINK only; L2: I_LINK + I_CONF; L3: OC trip latches **`TRIP_TEST`** (not `TRIP_M8_YG`), ARM cleared, not counted as M8. ≤ 100 ms. (b) injection blocked by hardware (no change in the line current or comparator outputs). (c) stuck high → caught by the idle check or the first-2-cycles check: `F_FB1_SELFTEST`, `confirm_scope = line`. Stuck low → self-test fails (and M19 at the next command). OC disabled → L3 fails: YG line blocked, W1 still available, INSTALLER. (d) both → M19 at the next command. (e) firmware does **not** re-arm through Q-S2 in any case; the real latch survives CLR_TEST and is handled by its own row and re-arm class; the status dumps before and after are in the record. |
| AD15 | **Y requires G (F20).** Y-out on FX-C1, G-out on FX-C3. (a) K_G open-link (FX-SH) before `cool`; (b) K_G opened during `cool`; (c) K_G welded, line idle, then `cool`, then idle. | (a), (b) **Y-out never energised** while K_G is open (0 FX-C1 pickup; scope on Y-out); M19 `F_ADAPTER_NO_OUTPUT` ≤ 200 ms; line dropped. (c) G-out on throughout (recorded); Y-out only while `cool` is decoded. This test validates the chain for the lead's A75 ruling. |
| AD16 | **A75 cooling hold (F20).** FX-SH forces one FB1 comparator stuck (L1/L2 fail) → A75. Then request cool, heat and fan in turn; then remove the fault and let the self-test run. | Under A75: **no Y code on the line** (scope) and 0 FX-C1 pickups for any cool request; W1 and `fan` run normally. After the self-test passes, cooling is allowed again under min-off. |
| AD17 | **FB1 freshness, restart and pre-existing signatures (F20).** (a) Off → on of `fan` and of `cool` after rests of 30 ms, 100 ms and 250 ms, 100 times each. (b) K_G welded at rest (jumper), then `fan`. (c) Zero-cross input of the capture logic held (FX-SH) during `fan`. (d) Thermostat power-cycled (FX-DIP R+C, 2 s) during `cool`, then restored. | (a) rest < 200 ms: no early-I_CONF check (logged `fb1_restart`), no false M19/M20; rest ≥ 200 ms: check runs, 0 false failures. (b) early I_CONF− → REQ cleared → idle self-test passes → `F_ADAPTER_STUCK_G` (warning). (c) CYC stops → stale → M20 ≤ 33 ms + one ISR period. (d) FX-AD outputs off ≤ 60 ms after the line stops; after restore, no Y before min-off. |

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
| T-F3 | P | M4 | **Arbiter (arch §5.2).** Primary interlock outputs forced (FX-SH) so that EN_W1p and EN_YAp go high (a) simultaneously from idle; (b) W1 running, Y forced; (c) Y running, W1 forced. Then (d) the arbiter outputs forced to pass-through (arbiter failed) with the primary healthy, and W1/Y requests alternated. Gate voltages on both TPSI3050 outputs, both terminal voltages and FX-CM captured. | (a)–(c) **no instant with both W1 and Y gates above V_GS(th),min and no instant with both terminals energised** (0 overlap); the detector trips ≤ 20 µs; ARM clear; `F_INTERLOCK`; all blocked. Arbiter inhibit time measured ≥ 25 ms. (d) the primary still prevents overlap (I1 pass line). Until (a)–(c) pass, the M4 claim stays ≤ 30 ms (arch §5.6). |
| T-F4a | P | M5 | W1 channel switch shorted **before** a Y request | PCT denies PERMIT; **the master never closes**; 0 call; 0 overlap; all blocked (unattributed) |
| T-F4b | P | M10 | Dead-time timer shorted | TEST-mode self-test fails; ARM refused; no call made during the test |
| T-F5a | P | M5 | One MOSFET of a channel pair shorted (half-wave) before a call | PCT one-polarity signature; PERMIT denied; `F_STUCK_ON` |
| T-F5b | P | M6 | Short applied across S_W1 (relay in FX-SH) **during** a Y call | trip **≤ 28 ms**; overlap at the W1 terminal ≤ 28 ms, once; latched. The post-trip PCT classifies a short; all blocked. In adapter mode the overlap at the FX-AD outputs is **≤ 27 ms** (AD4 path). |
| T-F5g | P | M6 | Short across S_G (direct), or QB only (adapter), **during** a W1 call: (i) removed by the FX-SH relay before the post-trip PCT (intermittent); (ii) left in place (persistent) | trip ≤ 28 ms. (i) **only G (or the YG line) blocked**; W1 re-arms AUTO. (ii) the PCT shows the M5 signature: **all blocked** (arch §5.4). |
| T-F6 | P | M5b | Master switch shorted | PCT "MS not seen"; `F_MASTER_SHORT`; ARM refused; no call, **frost heat included** (lead ruling) |
| T-F7a | P | M5 | A channel gate-driver secondary forced on before a call | as T-F4a |
| T-F7b | P | M6 | The same driver forced on during another channel's call | as T-F5b |
| T-F8 | P | M5 | Channel TVS shorted | as T-F4a; no thermal event (FX-T) |
| T-F9 | P | M8 | **Threshold injection only:** test current into the bus OC comparator (> 5 A peak equivalent) and the YG-shunt comparator (> 100 mA). Proves the comparator threshold and the latch, not the real-fault chain. | trip ≤ 10 µs; INSTALLER re-arm |
| T-F9R | P | M8 | **Real-fault qualification (F23):** FX-SHORT from W1, then Y1, then G, to SRC-COM during that channel's call, at 24 and 30 VAC, behind FX-LIM. 5 repeats each. | bus current captured: M8 trip ≤ 10 µs after the current crosses 5 A; switch off; peak and I²t recorded and within the MOSFET SOA (Gate 2 limit); FX-LIM does not need to act; no damage (visual and an I5 PCT re-check); INSTALLER re-arm |
| T-F10 | P | M14 | Channel TVS removed; Y released from hot FX-C1 at 30 VAC | turn-off overshoot ≤ 0.8 × V_DS, **otherwise stop** (§8) |
| T-F12 | P | M7 | A commanded channel made non-conducting: MOSFET source link opened (FX-SH), then the driver EN held low | ≤ 28 ms; `F_NO_RESPONSE_x`; **BLOCK_x only**, no ARM clear; the partner and frost heat still available |
| T-F12s | P | M7 | Sense detector forced stuck high | the self-test clamp catches it: `F_READBACK_HW`, ARM refused |
| T-F13a | M | — | W1/Y1 swapped at the harness | **Not electrically detectable.** Pass = the installer check finds it on the bench (operator blind to the swap). |
| T-F13b | M | — | Call wire on C | per C2/C3 (planned) |
| T-F13c | P | M12 | MODE or PRESENT readback differs from the configuration | = P6 |
| T-F13d | M | — | **R/C swapped** at the thermostat | = P5 |
| T-F13e | M | — | R connected to the G terminal | result recorded. The expected outcome (unexpected voltage or a PCT signature blocks ARM) is derived from the Gate 2 schematic before the test. |
| T-F14 | X | — | External 24 VAC back-fed onto an off channel's load side through 1 kΩ | no damage; no uncommanded call; read-back reports the unexpected voltage |
| T-F15 | X | M6 / M3 | AC removed (FX-DIP) during a call, then restored | per P3/P4. GAP set; any M6 trip classifies as `F_AC_INTERRUPT`; AUTO re-arm with min-off from the GAP time; ≤ 3 AUTO re-arms in 24 h. |
| T-F16 | P | M16 | Open load or open YG | = I7, AD7(a) |
| T-F17 | P | M3 | Hold-timer and PF faults | = P7 |
| T-F18 | P | M18 | Cell OV | = P9 |
| T-F19 | P | M19 | Adapter feedback mismatch | = AD9, AD13 |
| T-F20 | P | M20 | FB1 comparator self-test failure | = AD14 |
| T-F21 | P | M6/M7 attribution; R4 latches | Attribution and clear gating | = I9, I10 |
| T-F22 | P | — (R1) | Restart after shutdown | = P10 |
| T-F23 | P | M3 | AC_FAIL detector faults (ACS stuck present / absent) | = P7(b) |
| T-F24 | P | M2 | Rail collapse with drives on | = I3(a), P4(d) |
| TH1 | P | M9 | see §6.8 | see §6.8 |

The M1/M2 proof tests are W1, W2, W3 and W5. M15 is covered by AD5 and AD6.
M17 is covered by P8 (and its 25 min charging trigger by P8(a) with FX-SH holding V_SUP below 2.39 V for 26 min: M17 raised at > 25 min, not before).

**Double faults** are out of the single-fault contract and are not tested for
a bound. When one is encountered, the result is recorded.

## 8. Stop conditions (the operator stops, de-energises and records)

- Any **unexpected** pickup or detect outside a test that expects one.
- **Any thermostat terminal or FX-AD output still energised more than 2.0 s
  after the FX-DIP source cut** (P4, P7, P10), adapter included. This is a
  safety-function failure: stop and escalate to the lead. (The pass line is
  1.80 s; 1.80–2.0 s is a fail but not a stop.)
- **Not a stop:** the DUT riding through and recovering after a dip or gap
  shorter than T_C_LOST (P3). That is expected operation.
- Any FX-LIM operation outside a test that expects it; any FX-LIM proof check
  failing (no energised test that session).
- Smoke, odour, visible damage, any component > 85 °C, or the hold-up cell
  > 60 °C, bulging or venting.
- Cell voltage > 2.65 V.
- Source current > **I_SUS = 1.0 A rms for > 1 s** outside a declared inrush
  window (≤ 200 ms) — FX-LIM should already have opened; if it did not, stop
  and void the session — or any fuse operation.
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
  - V_bus, PF, **AC_FAIL, GAP**, `Y_PF`, the ARM and WDO lines, **WDI** and
    the hold-timer node;
  - gate voltages and EN lines;
  - the sense and TS comparator outputs;
  - the YG current per polarity and the **FB1 frame (CYC, ZC_OK)** (adapter
    mode);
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
  - FX-MQTT receive log (record only; the publish is best effort);
  - FX-LIM proof checks and any operation;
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
- FX-LIM (current-monitoring relay and contactor) and FX-SHORT (R_F pulse
  rating) part numbers; FX-SAG transformer: at Gate 2.
- Availability of FX-C1–C3, the TPS61094, the **SCCT30B156SRB** cell, the
  TPSI3050, the TPS3430 and the adapter relays is **unverified**.
