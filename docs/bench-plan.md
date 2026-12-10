# Bench plan: rev A power path, output switching and fault matrix (draft v2)

Status: **Gate 1 rework 2 by hw-electronics, for delta review.** This is a plan.
**It authorises no physical work**: no purchase, no fabrication, no energising.
It is the companion to [power-stealing-study.md](power-stealing-study.md) v3
(section references are written "study §x").
Task record: <https://github.com/sslivins/thermostat/issues/1>.

Tags are as in the study. Every pass/fail limit is a **[design limit]**: a
chosen requirement that still needs review. No result in this file exists yet.

## 0. Changes from v1

| v1 item | v2 | Reason (finding) |
|---|---|---|
| A1–A6 active Y1 chopping, T-F10 chop limiter | **Removed.** Deferred with DF-1 (study §4.1). | 11 |
| E5 cold start, E6 restart hysteresis | **Deferred** to DF-2 (study §7.6). Rev A makes no self-start claim. | 13 |
| E4 ride-through as a pass criterion | **Record only.** It is emulated with FX-LOAD in rev A. | 13 |
| Logic powered from the store | Logic on **FX-DC**. The power-path subcircuit drives **FX-LOAD**. | 13 |
| FX-E referenced to "Rh-return" | Referenced to **SRC-COM**, the bench transformer's common secondary lead (§3.3) | 16 |
| N2 limit 15 µA; current probe at ≥ 1 mA resolution | **8 µA rms**, measured with a shunt method of stated uncertainty ≤ ±0.8 µA and checked against a reference. The current probe is used only at ≥ 10 mA (§3.5). | 16 |
| 10 Ω first-power limiter, 2 A fuse, 0.5 A harness fuses | **120 Ω ≥ 25 W** limiter, **1 A time-lag** source fuse, harness fuses removed. A sustained fault-current limit **I_SUS** is defined (§3.1). | 16 |
| T-F1–T-F14 fault list | Renumbered to the study §8.5 fault matrix. Faults are classed as DUT-preventable, externally asserted, or installer-detectable miswire (§7). | 12, 4, 10 |
| C2/C3 | Marked **planned, not demonstrated** | 16 |
| W1 limit "t_WDU,max + 5 µs" | **≤ 1.84 s after the last valid kick + ≤ 10 µs** (TPS3430 SET0 = SET1 = 1) | 12 |
| — | New: I4 (TEST-mode dead time), I5 (pre-close test signatures), I6 (absent channel), E7 (state machine and admission) | 12, 13 |

## 1. Scope, authority and gates

| Gate | What | Authority needed | Output |
|---|---|---|---|
| Gate 2 | Rev A bench-prototype **design**: schematic, fixture designs, firmware test hooks, and this plan updated to that revision | Reviewer approval of the design. That approval does **not** authorise ordering or fabrication. | reviewed design at a tagged commit |
| Order / fab | Buying parts and fixtures; fabricating the board | Stefan's explicit approval of the identified revision and BOM | order record |
| **Gate 5** | **Energised bench** under this plan | Stefan's explicit approval of the identified board revision, firmware commit, fixture revisions and test list | signed test records (§9) |
| Gate 6 | Qualified **field** characterisation or installation (MI furnace, Sun Peaks zone controller) | Separate approval with a qualified person, after the site facts are closed | site record |

- **Bench only.** Nothing in this plan connects to the furnace, the condenser,
  the zone controller, mains-voltage contacts or any installed equipment.
  Contactor and relay **contacts carry no mains**. They carry only the
  low-voltage contact monitor (FX-CM).
- **Operator:** Stefan, or a person Stefan names in writing on issue #1
  (**TBD**). Agents do not operate the bench and cannot attest results.
- **An inconclusive result never advances a gate.** A test that cannot be
  completed, or whose result is ambiguous, counts as a fail for gating. It is
  re-run, or the design is changed. It is never waived to reach Gate 6.
- **What rev A proves:**
  - the switch block, enable chain and watchdog;
  - the study §8.5 fault matrix;
  - the no-call limit;
  - the harvest and C front-end delivered power as measured subcircuits;
  - the store bands and the §7.4 state machine on a real store voltage.
- **What rev A does not prove:** self-start, no-C operation of a complete
  device, and anything about Stefan's equipment.

## 2. Revision matching

Every record and capture file carries:

- `board_rev` (silkscreen and git tag), `bom_rev`, `fw_commit` (full SHA) and
  `fw_build_id`;
- `study_rev` and `plan_rev` (git SHAs of the study and this file);
- `fixture_rev` for each FX-* item;
- the model, serial number, calibration due date and probe IDs of every
  instrument.

A result is valid only for exactly those revisions. Any change to the
power/switch section of the board, a fixture, or the power/switch firmware
invalidates the dependent results. The dependency list is kept with each
record. The firmware's fault-code table and its §7.4 state thresholds must match
the `study_rev` named in the record; firmware reports both at boot.

## 3. Setup

### 3.1 Source and fault-current limit

- **Chain.** Plug-connected commercial equipment only, with no open mains wiring:
  1. an isolating transformer;
  2. an enclosed variable autotransformer;
  3. a commercially built, enclosed **24 VAC class-2-style transformer**
     (≥ 40 VA).

  This gives **20–30 VAC rms at 60 Hz**. The secondary floats. Its two leads
  are labelled **SRC-R** and **SRC-COM**.
- **Source fuse:** one **1 A time-lag** fuse in SRC-R at the transformer. It is
  the only fuse in the bench wiring, and the harness has no fuses. Fewer fuses
  mean fewer series resistances in measured paths and no protective element
  that the DUT's own behaviour depends on.
- **Sustained fault-current limit, I_SUS = 1.0 A rms** [design limit]. This is
  the largest current any bench fault may sustain:
  - **Wiring rating.** Every harness conductor, fixture path and DUT terminal
    path is rated ≥ 1.5 A continuous. It must also carry the fuse's maximum
    non-operating current for the fuse's full pre-arcing time, taken from the
    selected fuse's datasheet time-current curve. That curve and fuse part
    number are recorded at Gate 2; no figure is assumed here.
  - **Stop.** The operator stops on > I_SUS for > 1 s outside a declared
    inrush window (§8). The power analyser alarms at that level.
  - **No DUT protection credit.** I_SUS is a bench limit. The DUT's M8
    overcurrent trip (5 A peak, study §8.5) is a separate DUT requirement and
    is not relied on to protect the bench.
- **First-power limiter:** **120 Ω, ≥ 25 W**, in series with SRC-R. It is
  bypassed only after the §4 pre-power checks pass. A dead short at 30 VAC then
  draws 0.25 A and dissipates 7.5 W [calculated]. This replaces v1's 10 Ω, which
  allowed 3 A.
- **Emergency off:** a switch in SRC-R within the operator's reach.
- **Surge.** The ≥ 10 A one-cycle surge rating is a Gate 2 datasheet/SOA check
  (study §8.7). A physical surge test needs a separately reviewed fixture and is
  **not part of this plan**.
- **F1 coordination (on the DUT).** F1 pre-arcing I²t must be ≥ 2 × the FX-C1
  inrush I²t measured in §6.1 [design limit]. Until that measurement exists, F1
  stays a provisional part.

### 3.2 Fixtures (all revision-controlled)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider **8910DPA32V14** contactor; coil only, contacts carry FX-CM | representative condenser contactor (study §2.2) |
| FX-C2 | Omron **G7L-2A-TUB AC24** | mid-size coil, 15 % must-release |
| FX-C3 | Omron **G2R-1A AC24** | small high-impedance coil (fan-relay-like) |
| FX-E | Electronic-input simulator (§3.3) | class-E substitutes E1–E4 |
| FX-CM | Contact monitor: 5 V / 10 mA through each contact set from an isolated supply, logged at ≥ 10 kS/s | pickup, release and bounce timestamps |
| FX-H | Terminal harness, unfused, rated per §3.1. Leads labelled Rh/C/W1/Y1/G/HX±. Keyed so that a deliberate miswire (W1/Y1 swap, call wire on C, R on G) needs a separate labelled jumper set. | wiring and miswire tests |
| FX-DC | Isolated bench DC supply into the rev A **logic rail**. ≥ 1.5 kV isolation, current limit set to 0.6 A. | powers all control logic (study §7.5) |
| FX-DC2 | Isolated, current-limited DC charge source into the power-path subcircuit (PPS) store input. ≥ 1.5 kV isolation, ≤ 0.6 A, voltage limit 4.8 V. | store energy and state tests without 24 VAC |
| FX-LOAD | Programmable DC electronic load on the PPS regulator output. It replays the rail profiles of study §5 (idle, heavy, cooling F0/F1/F2, OTA), logged at ≥ 1 kS/s. | stands in for the logic load in energy tests |
| FX-SH | Fault-injection jumpers: a solder-link or relay short across each switch, TVS and gate-driver secondary; an open-link in each MOSFET source, sense string and TVS; and a test-current injector for the bus OC and harvest OC comparators | §7 fault tests |
| FX-USB | USB isolator (ADuM3160-class, full speed) | every debug or flash connection while 24 VAC is connected |
| FX-T | Type-K thermocouples (≥ 6) or a thermal camera, and a resistor decade box to inject NTC values | thermal tests, TH1 |
| FX-MIC | Measurement microphone at 0.3 m, with logged SPL | chatter and hum |
| FX-REF | Reference current source: 30.0 VAC from the bench source through a **4.70 MΩ ± 1 %** resistor, ≈ 6.38 µA [calculated] | N2 measurement check (§3.5) |

### 3.3 FX-E electronic-input simulator

- **Topology.** A selectable series resistance runs **from the terminal under
  test to SRC-COM**: **E1 2.2 kΩ, E2 10 kΩ, E3 47 kΩ, E4 220 kΩ**. A 1 µF
  parallel filter is optional (settings E1f–E4f). This is the electrical
  equivalent of a furnace-board input returned to the board's C. No bridge sits
  in the path, so the measured current is the terminal current.
- **Detectors.** Both detectors are referenced to SRC-COM, run from an isolated
  supply, and report through optocouplers to the logger:
  - **Threshold detector:** compares the voltage across Rn with a selectable
    **3.6 / 7.2 / 12 V rms-equivalent** threshold. It logs every half-cycle above
    threshold.
  - **Fast detector:** flags any excursion above threshold lasting ≥ 10 µs.
- **Self-check before each session.** Apply 24 VAC through each Rn and confirm a
  detect. Apply 50 % of the threshold and confirm no detect. Record both.
- **Envelope.** FX-E bounds resistive and opto inputs from about 11 mA down to
  about 16 µA pickup (E4 at 3.6 V). A real board with a more sensitive or
  differently filtered input is **outside the envelope** and needs Gate 6 data.

### 3.4 Grounding and isolation

- **One scope reference:** the DUT DC return, which sits on FX-DC's isolated
  output. No scope ground ever connects to a 24 VAC terminal. All 24 VAC-side
  probes are **differential** (≥ 100 V rated).
- The rev A reference node between the PPS, the AC-side senses and the logic
  return is a Gate 2 decision (study §7.5). This plan is updated to that
  decision before Gate 5. Until then, the plan assumes nothing about it beyond
  the single scope reference.
- FX-DC, FX-DC2, FX-CM and the FX-E detectors are each isolated. USB and debug
  connect only through FX-USB while any 24 VAC is connected. The laptop runs on
  battery or through the isolator.

### 3.5 Instruments and measurement uncertainty

Required capability, not a model list. The operator records each instrument's
datasheet accuracy and shows that the stated uncertainty is met before the test
counts.

| Quantity | Method | Required uncertainty (k = 2) [design limit] | Use |
|---|---|---|---|
| Off-state terminal current (N2, C2) | **10.0 kΩ ± 0.1 %** shunt in series at the SRC-COM end of the path, read by a battery-powered, isolated true-RMS voltmeter with ≥ 0.01 mV resolution (8 µA gives 80 mV), **or** a differential probe with averaging | **≤ ±0.8 µA** at 8 µA | the no-call limit |
| Same, reference check | FX-REF through the same shunt and meter, before and after each N2 session | reading within ±0.5 µA of 6.38 µA, otherwise the session is void | proves the chain |
| Induced voltage on FX-E | differential probe across Rn, true-RMS math | ≤ ±3 % | N1 ≤ 50 % of threshold |
| Terminal current ≥ 10 mA | AC/DC current probe | ≤ ±(3 % + 1 mA) | coils, inrush, harvest |
| Apparent/real power, PF, crest factor | true-RMS power analyser | ≤ ±1 % of reading for V and I | H3, C1 |
| Timing (gates, dead time, trips) | scope ≥ 4 ch, ≥ 100 MHz, segmented memory | ≤ 1 µs, or 1 % for ms intervals | I, W, T-F tests |
| DC energy (FX-LOAD, store, module) | DC power analyser, µA to 600 mA at ≥ 100 kS/s | ≤ ±2 % of energy | B, E tests |
| Store voltage | 4½-digit DMM | ≤ ±5 mV | E1, E7 band edges |

**A clamp current probe cannot verify the 8 µA limit.** Its offset and
resolution are ≥ 1 mA class, over 100 × the limit. It is not used below 10 mA.

**Guard band:** a µA test passes only if (reading + uncertainty) ≤ limit. At an
8.0 µA limit with ±0.8 µA uncertainty, the reading must be ≤ 7.2 µA.

## 4. Pre-power inspection (each new board or fixture revision)

1. **Visual.** Check:
   - polarity of the supercap cells, TVS and bridges;
   - no solder bridges on the switch block;
   - link positions (harvest lock, C-mode link) are as the test requires;
   - FX-SH jumpers are fitted only for the declared fault test.
2. **Resistance, power off.**
   - Rh to each channel output ≥ 1 MΩ;
   - store terminals not shorted;
   - every per-cell OVP shunt present;
   - each read-back sense string ≥ 10 MΩ, and the R–C sense ≥ 30 MΩ
     (study §2.5).
3. **Firmware.** Flash the recorded `fw_commit` through FX-USB from FX-DC only,
   with no 24 VAC connected. Attach the build-time check report: WDI, ARM, REQ
   and TEST are not routed to LEDC, RMT, MCPWM or the GPIO matrix.
4. **First 24 VAC.**
   - Apply power through the 120 Ω limiter, with every channel on FX-E4 and no
     coils.
   - Pass:
     - SRC-R current < 20 mA rms (probe);
     - no FX-E detect;
     - the PCT reports "healthy" for the present channels.
   - Then bypass the limiter.

## 5. Module and system current (FX-DC only, no 24 VAC)

Measure at the module supply pin. Dev-kit overhead is removed or metered
separately (study §5.5).

| ID | Measurement | Pass/fail |
|---|---|---|
| B1 | ESP32-S3 light sleep, Wi-Fi off, PSRAM fitted, 1 s control tick running | ≤ 0.77 mA average over 10 min, i.e. the whole 2.55 mW base load (study §5.2) at 3.3 V |
| B2 | Wi-Fi associated, DTIM3, HA connected with the firmware's real traffic (state pushes, keepalives, ARP, mDNS). 1 h on Stefan's AP and 1 h on a bench AP. | record. Pass if ≤ the study §5.4 worst case. Otherwise the budget is revised before Gate 5 continues. |
| B3 | BLE phase-tracked windows, 4 Shelly BLU H&T, Wi-Fi associated, 24 h | ≥ 95 % of 10-min slots hit; ≤ 8.2 mW average |
| B4 | Energy of: BLE reacquisition, Wi-Fi reconnect (incl. DHCP and HA re-sync), screen wake per UX tier, minimal frame | record each E_x with uncertainty. These feed the §7.4 admission constants. |
| B5 | OTA, 2 MB image, real AP | record E_OTA. Pass ≤ 62 J; otherwise the OTA admission threshold is revised. |
| B6 | Peak rail current and droop: TX burst plus backlight, with the rail regulator fed from the store at 3.0 V (FX-DC2) | regulator output ≥ 3.0 V at the module pin throughout; no brown-out |
| B7 | Shelly advert period stability, 24 h | record the jitter distribution (feeds firmware) |
| B8 | TPSI3050 primary current per powered driver, EN = 0 and EN = 1 | ≤ 3.1 mA each [datasheet basis, study §5.2]. Driver VDDP is unpowered when its channel is not requested. |

## 6. Energised bench tests (Gate 5)

**Corner matrix**, unless a test says otherwise:

- V_R ∈ {20, 24, 30} VAC;
- coil temperature: cold (23 °C) or hot (after 1 h energised);
- DUT ambient {23 °C, 40 °C};
- load ∈ {FX-C1, C2, C3, E1–E4 at each threshold, E1f–E4f}.

### 6.1 Idle harvest on coils, HX front end (H1–H5)

**Wiring.** The rev A harvest front end connects to **HX**. FX-H wires HX+ to
SRC-R (upstream of the DUT master) and HX− to the coil fixture, whose other end
returns to SRC-COM. The PPS output drives FX-LOAD; it is not connected to the
logic rail.

**Coil characterisation (no steal, done first).** For each coil, cold and hot,
measure:

- must-operate and must-release voltage and current;
- sealed VA and inrush VA, **inrush I²t** (needed for F1, §3.1);
- release time.

| ID | Test | Pass/fail |
|---|---|---|
| H1 | Steal at the hardware maximum + 10 % (test link). Coil released, 30 VAC, cold and hot, 1 h. | **0 pickups** (FX-CM). Coil voltage, rms and peak, ≤ 50 % of the measured must-operate. |
| H2 | Coil energised by a separate fixture switch, then released, with HX harvest re-enabled according to the inhibit rules | Release within baseline + 20 ms. Steal-induced coil voltage ≤ 50 % of the measured must-release (hot, 30 VAC). 0 re-pickups in 100 cycles. |
| H3 | Delivered harvest | DC power into the store, averaged over ≥ 60 s. Report V_rms, I_rms, I_pk, apparent VA, real power, PF and crest factor. **Credit = 0.8 × the minimum over corners.** H-I1 passes if credit ≥ 24 mW. |
| H4 | Chatter and hum with steal at 20 VAC, 1 h | 0 bounce events; SPL ≤ baseline + 3 dB |
| H5 | DUT W1 channel calls into FX-C2 while HX harvest runs into FX-C1 | 0 pickups of FX-C1 |

### 6.2 No-call on electronic inputs (N1–N3)

| ID | Test | Pass/fail |
|---|---|---|
| N1 | DUT channels W1, Y1, G each on every FX-E setting, harvest locked. Run all non-call states: boot, power cycling of FX-DC, PCT running every tick, OTA, light sleep, TEST-mode self-tests. | **0 detects** (threshold and fast detectors) over 1 h per corner. Induced voltage across Rn ≤ 50 % of the lowest threshold (≤ 1.8 V rms on E4). |
| N2 | Off-state current into each non-calling terminal, through all paths at once (senses, switch, TVS, R–C sense), at 30 VAC and 40 °C board ambient, with the master both open and closed (another channel calling) | **≤ 8.0 µA rms**, with the §3.5 guard band: reading ≤ 7.2 µA. The method and FX-REF check are recorded. |
| N3 | Harvest link fitted while settings classify the terminal as E | harvester stays off; hardware and firmware state agree; N1 still passes |

### 6.3 Interlock, break-before-make and pre-close test (I1–I6)

| ID | Test | Pass/fail |
|---|---|---|
| I1 | 1000 W1↔Y1 changeovers per corner, gate voltage and switch current captured | **0 overlap**. Dead time ≥ 50 ms (minimum measured). |
| I2 | Firmware requests W1 and Y1 at the same time (test build) | neither, or only the first, is enabled; no overlap |
| I3 | Gate discharge with the TPSI3050 primary unpowered | gate < V_GS(th),min within 5 µs |
| I4 | **TEST-mode dead-time self-test** (M10): master blocked, EN_W1 falls, the time until EN_Y1 can rise is measured. Then repeated with the timer capacitor at its −20 % tolerance (FX-SH substitute). | Measured ≥ 50 ms nominal; ≥ 45 ms at tolerance. Firmware's self-test result agrees with the scope within 1 ms. No terminal current above N2 during the test. |
| I5 | **PCT signatures** (study §8.4). For each row of the PCT table, set the condition with FX-SH or FX-H: healthy; channel short (full); channel half-wave short; open load; master short; no AC; detector clamp stuck. | PERMIT and the latched fault match the table in every case. PCT ≤ 40 ms. **Master never closes** on any non-healthy signature (scope on master gate). |
| I6 | **Absent channel.** G with PRESENT = 0 and nothing connected; then 24 VAC applied to the absent G terminal | No fault and no "short" for the absent channel. Voltage on the absent terminal → commissioning fault, ARM refused. |

### 6.4 Watchdog, reset and UVLO (W1–W5)

TPS3430 strapped with SET0 = SET1 = 1: lower window 680–920 ms, upper
1360–1840 ms [datasheet: study S19]. Valid kicks fall inside 920–1360 ms.

| ID | Test | Pass/fail |
|---|---|---|
| W1 | CPU halted (debugger) with LEDC/RMT still running and a call on | all channels and the master off **≤ 1.84 s after the last valid kick + ≤ 10 µs**. ARM stays clear until the re-arm sequence. |
| W2 | Test builds: kick early (< 680 ms); kick late (> 1840 ms); a PWM on WDI at 2 Hz and at 0.5 Hz | WDO and a trip in each case |
| W3 | 100 FX-DC power-on cycles and 100 brown-outs through the logic supervisor, all EN and gates captured (M2) | 0 output pulses ≥ 1 µs; FX-E fast detector 0 events |
| W4 | Light sleep with a call on, 8 h | call held; every kick in the window; 0 faults |
| W5 | Boot self-test deliberately misses one kick | WDO observed; ARM clears and is refused until the self-test passes |

### 6.5 Store, energy and power states (E1–E4, E7)

Rev A uses FX-DC2 to charge and FX-LOAD as the load. The logic stays on FX-DC.

| ID | Test | Pass/fail |
|---|---|---|
| E1 | Usable energy per band at constant load: burst 4.8→3.0 V, minimal-frame 3.10→3.0 V, control reserve 3.0→2.4 V, shutdown 2.4→2.1 V | ≥ the study §7.3 rail-energy values for the fitted cells |
| E2 | Leakage after a 72 h hold at 4.8 V | ≤ the datasheet maximum (study S15) |
| E3 | Per-cell OVP: charger forced to over-charge (test link) | every cell ≤ 2.6 V; charger latched off |
| E4 | Cooling ride-through without harvest: FX-LOAD replays the F0/F1/F2 cooling rail profile (TPSI3050 drives) from a full store | **record only.** Compare with study §4.2 (1.25 / 1.01 / 0.76 h). A result below 0.9 × the table is reported to the lead; it is not a gate pass/fail. |
| E5, E6 | Cold start, restart hysteresis | **deferred (DF-2)**. Not in rev A. |
| E7 | **State machine and admission.** Sweep V_s slowly up and down through every §7.4 threshold with FX-DC2 and FX-LOAD while firmware reads the real store voltage. At each band, request a call, a screen burst, a BLE acquisition, a reconnect and an OTA. | State transitions at the §7.4 thresholds ±20 mV with +0.10 V hysteresis, and no chatter in 50 sweeps. Admission matches §7.4 for every request. **Protective stop on entering CRITICAL**: all EN low and the master open within 1 tick, `F_ENERGY_STOP` set, minimal frame still shown. OTA download and restart only in NORMAL with no call or demand active. STORE_UVLO at 2.0 V clears ARM within 50 µs (M3), with the logic still on FX-DC. |

### 6.6 OTA reboot and rollback (O1)

| ID | Test | Pass/fail |
|---|---|---|
| O1 | OTA admitted in NORMAL with no call; forced reboot mid-write; forced rollback | outputs stay off throughout; ARM is not set until the boot self-test passes; the device returns to a valid image; min-off timers are applied |

### 6.7 C-wire mode (C1–C6)

In rev A, the C front end is a **measured subcircuit**: its output drives
FX-LOAD, and the logic stays on FX-DC.

| ID | Test | Pass/fail |
|---|---|---|
| C1 | Correct C (SRC-COM), link fitted, settings agree | C-COMMISSION → C-NORMAL. Input ≤ 100 mA rms and ≤ 2.4 VA at 24 VAC. Delivered power recorded at each corner. |
| C2 | **Planned, not demonstrated.** A call fixture (FX-C3, FX-E1–E4) wired to the C terminal, **no link** | 0 pickups or detects; current ≤ 8 µA (§3.5 method) |
| C3 | **Planned, not demonstrated.** The same miswire **with the link fitted** (simulated false attestation) | Record the current and whether a call is asserted. A call **may** be asserted. This documents the residual risk; it is not a pass for the miswire. The ≤ 100 mA input limit must hold. |
| C4 | C removed during operation, then restored | STORE-ONLY within 2 s, `F_C_LOST` persisted, no steal path enabled (verified on the HX enable). Resumes C-NORMAL only if link and settings agree. |
| C5 | Link and settings disagree | ARM refused; commissioning fault |
| C6 | Debug connected via FX-USB during C mode | ≤ 10 µA between USB ground and any 24 VAC terminal (§3.5 method) |

### 6.8 Thermal (TH1–TH3)

| ID | Test | Pass/fail |
|---|---|---|
| TH1 | **Overtemperature trip (M9)**: inject the 100 °C NTC value (FX-T decade box) during a call; then open the NTC | trip ≤ 1 s in both cases; ACK re-arm refused until the injected value is below 70 °C |
| TH2 | HX harvest at the hardware limit plus a cooling call, 4 h, enclosure prototype if available | sensor-tab rise recorded; every component ≤ its rating − 20 °C |
| TH3 | C mode at 1 W delivered, screen always on, 4 h | as TH2; sensor error recorded for firmware compensation |

## 7. Fault-injection tests (proof tests for study §8.5)

Faults fall into three classes:

- **P, DUT-preventable:** a single fault inside the thermostat. The matrix
  deadline applies.
- **X, externally asserted:** a condition imposed from outside (AC loss,
  backfeed). The DUT must not be damaged and must not make an uncommanded call.
  It may not be able to prevent the condition.
- **M, installer-detectable miswire:** caught only by the commissioning
  procedure, unless stated.

| ID | Class | Matrix row | Injection | Pass/fail (equals the §8.5 deadline) |
|---|---|---|---|---|
| T-F2 | P | M11 | WDO held "OK" (FX-SH) | boot self-test refuses ARM; `INSTALLER` re-arm only |
| T-F3 | P | M4 | Primary interlock output forced so that EN_W1 and EN_Y1 are both high, with a W1 call running and Y1 requested | redundant AND opens both gates ≤ 20 µs; **0 simultaneous conduction** at the terminals; ARM clear, `F_INTERLOCK` |
| T-F4a | P | M5 | W1 channel switch shorted (FX-SH) **before** a Y1 request | PCT denies PERMIT; **master never closes**; 0 call and 0 overlap |
| T-F4b | P | M10 | Dead-time timer shorted | TEST-mode self-test fails; ARM refused; no call made during the test |
| T-F5a | P | M5 | One MOSFET of a channel pair shorted (half-wave) before a call | PCT one-polarity signature; PERMIT denied; `F_STUCK_ON_x` |
| T-F5b | P | M6 | Short applied across S_W1 (relay in FX-SH) **during** a Y1 call | trip ≤ 25 ms; overlap at the W1 terminal ≤ 25 ms, once; latched; the post-trip PCT classifies it as a short |
| T-F6 | P | M5b | Master switch shorted | PCT "MS not seen"; `F_MASTER_SHORT`; ARM refused; no call |
| T-F7a | P | M5 | A channel gate-driver secondary forced on before a call | as T-F4a |
| T-F7b | P | M6 | The same driver forced on during another channel's call | as T-F5b |
| T-F8 | P | M5 | Channel TVS shorted | as T-F4a; no thermal event (FX-T) |
| T-F9 | P | M8 | Test current injected into the bus OC comparator, equivalent to > 5 A peak. **No real short.** | trip ≤ 10 µs; INSTALLER re-arm |
| T-F10 | P | M14 | Channel TVS removed; Y1 released from FX-C1 at 30 VAC, hot coil | turn-off overshoot ≤ 0.8 × V_DS, **otherwise stop** (§8) |
| T-F11 | P | M3 | Store discharged by FX-LOAD to STORE_UVLO with a call on | ARM clear ≤ 50 µs at V_s ≥ 1.95 V; fault persisted. (The protective stop at CRITICAL should already have opened the call; this test disables that firmware stop in a test build.) |
| T-F12 | P | M7 | A commanded channel made non-conducting: MOSFET source link opened (FX-SH), then the driver EN held low | trip ≤ 25 ms; `F_NO_RESPONSE_x` |
| T-F12s | P | M7 | Sense detector forced stuck high | self-test clamp catches it: `F_READBACK_HW`, ARM refused |
| T-F13a | M | — | W1/Y1 swapped at the harness | **Not electrically detectable.** Pass = the installer check procedure (requirements/UX) detects it on the bench (the operator follows the procedure blind to the swap). |
| T-F13b | M | — | Call wire on C (= C2/C3) | per C2/C3 |
| T-F13c | P | M12 | PRESENT register written to differ from the configuration (test hook) | safe mode ≤ 1 s; INSTALLER re-arm |
| T-F13d | M | — | Rh connected to the G terminal | result recorded. Expected: unexpected-voltage or PCT signature blocks ARM. The expected outcome is derived from the Gate 2 schematic before the test. |
| T-F14 | X | — | External 24 VAC backfed onto an off channel's load side through 1 kΩ | no damage; no uncommanded call; read-back reports the unexpected voltage |
| T-F15 | X | M6 | AC removed (emergency off) during a call, then restored | the trip may fire (`F_AC_INTERRUPT`). After restore, the post-trip PCT reads healthy and AUTO re-arm applies the min-off timers. No more than 3 AUTO re-arms in 24 h. |
| H-F1 | P | M13 | Harvest OC: test current > 10 mA peak injected; harvest enable shorted | harvest locked off ≤ 1 ms; calls unaffected |
| TH1 | P | M9 | see §6.8 | see §6.8 |

The M1/M2 proof tests are W1, W2, W3 and W5.

**Double faults** (study §8.6) are out of the single-fault contract and are not
tested for a bound. When one is encountered, the result is recorded.

## 8. Stop conditions (operator stops, de-energises and records)

- Any **unexpected** pickup or detect outside a test that expects one.
- Smoke, odour, visible damage, any component > 85 °C, or a supercap
  > 50 °C, bulging or venting.
- A cell voltage > 2.65 V, or a stack voltage > 5.3 V.
- Source current > **I_SUS = 1.0 A rms for > 1 s** outside a declared inrush
  window (≤ 200 ms), or any fuse operation.
- Switch overshoot > 0.8 × V_DS.
- An FX-REF check outside ±0.5 µA. This voids the µA session; it is not a
  safety stop.
- Any need to connect to mains-voltage contacts or installed equipment: stop
  and escalate to the lead.
- Operator doubt about safety.

## 9. Records, waveforms and logs

Each test ID gets a record in the repo, `bench/records/<date>-<test>.md`,
containing the revision block (§2) and:

- **Waveforms** (scope files plus PNG):
  - terminal voltage and current;
  - gate voltage(s), EN_M, ARM and the WDO line;
  - sense comparator outputs;
  - contact monitor;
  - FX-E detector outputs.

  At least one capture per corner, plus every fault or stop event. **Every
  T-F test needs a capture showing the deadline.**
- **Logs:**
  - the DUT firmware log: power state, V_s, admission decisions, PCT results,
    fault register and fault codes;
  - power-analyser logs (V_rms, I_rms, I_pk, VA, W, PF);
  - FX-LOAD and DC energy logs;
  - temperatures and SPL;
  - the µA method and FX-REF readings.
- **Result:** pass or fail against the limit, with the measured value and its
  uncertainty. The operator signs every record. Agents may analyse records but
  cannot produce or attest them.

## 10. Open items for this plan

- Operator name (Stefan or a named person): **TBD**.
- The exact instruments available to Stefan: TBD. Equivalents are fine if they
  meet §3.5.
- Fuse part number and time-current curve; the F1 part (after the FX-C1 inrush
  I²t measurement).
- The FX-E and FX-SH schematics, at Gate 2.
- The reference-node decision (study §7.5), at Gate 2.
- The expected T-F13d outcome, from the Gate 2 schematic.
- Availability of FX-C1–C3, the supercap cells and the TPSI3050 / TPS3430 is
  **unverified**.
