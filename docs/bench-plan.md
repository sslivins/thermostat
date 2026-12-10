# Bench plan: power, harvesting and output switching (draft v1)

Status: **Gate 1 rework by hw-electronics, for delta review.** This is a plan.
**It authorises no physical work.** Companion to
[power-stealing-study.md](power-stealing-study.md) (section references "study §x").
Task record: <https://github.com/sslivins/thermostat/issues/1>.

Tags are as in the study. Pass/fail limits are **[design limit]**: chosen
requirements, to be reviewed. No result in this file exists yet.

## 1. Scope, authority and gates

| Gate | What | Authority needed | Output |
|---|---|---|---|
| Gate 2 | Bench-prototype **design**: schematic, fixture designs, firmware test hooks, this plan updated to that revision | reviewer approval of the design. It does **not** authorise ordering or fabrication. | reviewed design at a tagged commit |
| Order / fab | Buying parts and fixtures, fabricating the board | Stefan's explicit approval of the identified revision and BOM | order record |
| **Gate 5** | **Energised bench** under this plan | Stefan's explicit approval of the identified board revision, firmware commit, fixture revisions and test list | signed test records (§9) |
| Gate 6 | Qualified **field** characterisation or installation (MI furnace, Sun Peaks zone controller) | separate approval with a qualified person; site facts closed | site record |

- **Bench only.** Nothing in this plan connects to the furnace, the condenser,
  the zone controller, mains-voltage contacts or any installed equipment.
  Contactor/relay **contacts carry no mains**. They carry only the low-voltage
  contact monitor (§3.2).
- **Operator:** Stefan, or a person Stefan names in writing on issue #1
  (**TBD**). Agents do not operate the bench and cannot attest results.
- **Do not advance on an inconclusive result.** A test that can't be completed,
  or whose result is ambiguous, is a fail for gating purposes. It is re-run or
  the design is changed. It is never waived to reach Gate 6 or a custom board.

## 2. Revision matching

Every record and capture file carries:

- `board_rev` (silkscreen + git tag), `bom_rev`, `fw_commit` (full SHA) and
  `fw_build_id`;
- `fixture_rev` for each FX-* item, `plan_rev` (git SHA of this file), and
  instrument model and serial number;
- calibration due date and probe IDs.

A result is valid only for exactly those revisions. Any change to the
power/switch section of the board, the fixture, or the power/switch firmware
invalidates the dependent results (the dependency list is kept with the
record).

## 3. Setup

### 3.1 Source

- A commercially built, enclosed **24 VAC class-2-style transformer** (≥ 40 VA)
  fed from a commercially built, enclosed variable autotransformer. This gives
  **20–30 VAC rms at 60 Hz** at the secondary. No open mains wiring. The mains
  side is only plug-connected commercial equipment.
- An isolating transformer upstream, so the 24 VAC secondary is floating and not
  earth-referenced unless deliberately referenced through the scope ground plan
  (§3.4).
- Secondary protection: a **2 A slow fuse**, plus an inline **current-limited
  path for first power** (a series 10 Ω, 10 W resistor bypassed only after
  pre-power checks) [design limit].
- An emergency-off switch on the secondary within the operator's reach.

### 3.2 Fixtures (all rev-controlled)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider **8910DPA32V14** contactor (coil only; contacts carry the contact monitor) | representative condenser contactor (study §2.2) |
| FX-C2 | Omron **G7L-2A-TUB AC24** | mid-size coil, 15 % must-release |
| FX-C3 | Omron **G2R-1A AC24** | small high-impedance coil (fan-relay-like) |
| FX-E | Electronic-input simulator, §3.3 | class-E substitute E1–E4 |
| FX-CM | Contact monitor: 5 V / 10 mA through each contact set, logged at ≥ 10 kS/s | pickup, release, bounce timestamps |
| FX-H | Terminal harness: fused (0.5 A) leads, labelled Rh/C/W1/Y1/G, keyed so W1/Y1 can be swapped deliberately for miswire tests | wiring and miswire |
| FX-DC | Isolated bench DC supply (≥ 1.5 kV isolation, current limit 1 A) into the store/rail injection point | powering the DUT with harvest locked |
| FX-USB | USB isolator (ADuM3160-class, full-speed) | all debug/flash connections when 24 VAC is connected |
| FX-T | Thermocouples (type K, ≥ 6) or a thermal camera | thermal tests |
| FX-MIC | Measurement microphone at 0.3 m, with logged SPL | chatter/hum |

### 3.3 FX-E electronic-input simulator

- An input bridge from the terminal under test to Rh-return (as a board input
  sees it), then a selectable series resistance: **E1 2.2 kΩ, E2 10 kΩ,
  E3 47 kΩ, E4 220 kΩ**, with an optional 1 µF parallel filter (E1f–E4f).
- **Threshold detector:** comparator on the input-resistor voltage, selectable
  **3.6 / 7.2 / 12 V rms-equivalent**. Every half-cycle above threshold is
  logged.
- **Fast detector:** flags any excursion above threshold lasting ≥ 10 µs
  (catches chop gaps and glitches).
- **Self-check before each session:** apply 24 VAC through each Rn and confirm
  detect. Apply 50 % of threshold and confirm no detect. Record both.
- Limits: FX-E bounds resistive/opto inputs down to about 0.1 mA. A real board
  with a more sensitive or differently filtered input is **not covered** and
  needs Gate 6 data.

### 3.4 Instrument isolation and grounding

- Scope: ≥ 4 channels, ≥ 100 MHz, segmented memory. **All 24 VAC-side probes
  are differential** (≥ 100 V rated). One ground reference only: the DUT DC
  return, through a single-ended probe where needed, **never** to a 24 VAC
  terminal.
- Current: AC/DC current probe (≥ 1 mA resolution) on the terminal under test.
  A true-RMS power analyser (or a scope with math V·I) for apparent power, real
  power and power factor.
- DUT rail/store energy: a DC power analyser that resolves µA to 600 mA at
  ≥ 100 kS/s, on the module supply pin and on the store separately.
- USB/debug **only** through FX-USB when any 24 VAC is connected. The laptop runs
  on battery or through the isolator.

## 4. Pre-power inspection (each new board or fixture revision)

1. Visual: polarity of the supercap cells, TVS, bridges; no solder bridges on
   the switch block; link positions (harvest lock, C-mode link) as the test
   requires.
2. Resistance checks with power off: Rh to each channel output ≥ 1 MΩ (switches
   off); store terminals not shorted; each per-cell OVP shunt present.
3. Read-back sense resistance ≥ 2 MΩ per channel (study §8.4).
4. Firmware: correct `fw_commit` flashed through FX-USB from FX-DC only (no
   24 VAC). The watchdog build-time check report is attached.
5. First 24 VAC power through the 10 Ω limiter with all FX loads at E4 and no
   coils. Rh current < 20 mA rms. No channel shows conduction. Then remove the
   limiter.

## 5. Module and system current (low-voltage only, no 24 VAC)

Measured at the module supply pin, with dev-kit overhead (LDO, LED, USB-UART)
removed or metered separately (study §5.4):

| ID | Measurement | Pass/fail |
|---|---|---|
| B1 | ESP32-S3 light sleep, Wi-Fi off, PSRAM fitted | ≤ 0.5 mA average over 10 min [design limit; datasheet 0.38 mA] |
| B2 | Wi-Fi associated, DTIM3, on Stefan's AP and on a bench AP, 1 h, with HA connected | record. Pass if ≤ the study §5.2 worst case (10.8 mW increment + 3 mW HA). Otherwise the budget is revised before Gate 5 continues. |
| B3 | BLE phase-tracked windows, 4 Shelly BLU H&T, Wi-Fi associated, 24 h | hit rate ≥ 95 % of 10-min slots; energy ≤ 8.2 mW average [design limit] |
| B4 | Reacquisition energy; reconnect energy; screen-wake energy | record E_x for admission (study §7.4) |
| B5 | OTA energy, 2 MB image, real AP | record E_OTA. ≤ 62 J, or the store/admission is revised. |
| B6 | Peak rail current and droop: TX burst + backlight at stack 3.0 V | rail ≥ 3.0 V at the module pin at all times; no brown-out |
| B7 | Shelly advert period stability, 24 h | record jitter distribution (feeds firmware) |

## 6. Energised bench tests (Gate 5)

Corner matrix unless stated otherwise:

- V_R ∈ {20, 24, 30} VAC;
- coil temperature {cold 23 °C, hot after 1 h energised};
- DUT ambient {23 °C, 40 °C};
- load ∈ {FX-C1, C2, C3, E1–E4 at each threshold, E1f–E4f}.

### 6.1 Idle harvest on coils (H1–H3)

Pre-step for each coil, steal disabled: measure must-operate and must-release
voltage and current, sealed VA, inrush VA, and release time, cold and hot.

| ID | Test | Pass/fail |
|---|---|---|
| H1 | Steal at the hardware maximum + 10 % (test link), coil released, 30 VAC, cold and hot, 1 h | **0 pickups** (FX-CM); coil voltage (rms and peak) ≤ 50 % of the measured must-operate |
| H2 | Coil energised by call, then call released with steal re-enabled per inhibit/ramp | release within baseline + 20 ms; steal-induced coil voltage ≤ 50 % of measured must-release (hot, 30 VAC); 0 re-pickups over 100 cycles |
| H3 | Delivered harvest | DC power into the store averaged ≥ 60 s; report V_rms, I_rms, I_pk, apparent VA, real power, PF, crest factor. **Credit = 0.8 × the minimum over corners.** H-I1 passes if credit ≥ 24 mW (0.8 × 30 mW). |
| H4 | Chatter/hum with steal at 20 VAC, 1 h | 0 bounce events; SPL ≤ baseline + 3 dB |
| H5 | False Y during heat: W1 channel closed into FX-C2 while Y1 steal runs into FX-C1 | 0 pickups of FX-C1 |

### 6.2 No-call on electronic inputs

| ID | Test | Pass/fail |
|---|---|---|
| N1 | DUT on each FX-E setting on W1, Y1, G with **harvest locked**, all non-call states, power cycling, boot, OTA, sleep | **0 detects** (slow and fast detectors) over 1 h per corner; induced input voltage ≤ 50 % of the lowest threshold |
| N2 | Off-state thermostat current into the terminal (switch + TVS + read-back) | ≤ 15 µA rms at 30 VAC [design limit] |
| N3 | Harvest link fitted but the terminal classified E in settings | harvester stays off (hardware/firmware agree); N1 still passes |

### 6.3 Active Y1 chopping (experimental, FX-C1/C2/C3 only)

| ID | Test | Pass/fail |
|---|---|---|
| A1 | Gap length, turn-off and reclose time, gap rate | gap ≤ 100 µs; gate off ≤ 5 µs; reclose ≤ 20 µs; ≤ 1 gap per half-cycle |
| A2 | Coil behaviour during chopping, 20 and 30 VAC, 1 h | 0 bounce events; SPL ≤ baseline + 3 dB; no dropout |
| A3 | Clamp energy: bridge path deliberately opened (fault), 10 s | TVS temperature rise within the part's derated limit; chopping latches off within one gap of detection |
| A4 | Delivered power during chopping | recorded only. **No budget credit** at this gate. |
| A5 | Chopping attempted with an E-class setting | never occurs (fast detector 0 events) |
| A6 | Transition inhibits | no gap within 5 s of call start, 50 ms of release, or 30 s of boot |

### 6.4 Break-before-make and interlock

| ID | Test | Pass/fail |
|---|---|---|
| I1 | 1000 W1↔Y1 changeovers per corner, gate and switch-current captured | **0 overlap**; dead time ≥ 50 ms (min measured) |
| I2 | Firmware requests W1 and Y1 simultaneously (test build) | neither or only the first enables; no overlap |
| I3 | Gate discharge with the primary unpowered | gate < V_GS(th),min within 5 µs |

### 6.5 Watchdog, reset and UVLO

| ID | Test | Pass/fail |
|---|---|---|
| W1 | CPU halted (debugger) with LEDC/RMT running and a call on | all outputs and master off within t_WDU,max + 5 µs; ARM stays cleared until re-arm sequence |
| W2 | Kick too early / too late / a PWM on WDI (test build) | fault in each case |
| W3 | 100 power-on cycles and 100 brown-outs through UVLO, all EN/gates captured | 0 output pulses ≥ 1 µs; FX-E fast detector 0 events |
| W4 | Light sleep with a call on, 8 h | call held; kicks within window; 0 faults |
| W5 | Boot self-test misses one kick | ARM refused; fault shown |

### 6.6 Store and energy

| ID | Test | Pass/fail |
|---|---|---|
| E1 | Usable energy per band (4.8→3.0, 3.0→2.4) at constant load | ≥ study §7.3 worst-case values for the fitted cells |
| E2 | Leakage after 72 h hold at 4.8 V | ≤ datasheet maximum (S15) |
| E3 | Per-cell OVP: charger forced to over-charge (test link) | each cell ≤ 2.6 V; charger latched off |
| E4 | Cooling ride-through without harvest at F0/F1/F2 | measured hours ≥ 0.9 × study §4.4 table |
| E5 | Cold start from 0 V on idle harvest and in C mode | time to "control running, outputs off" recorded; ≤ 15 min [design limit] |
| E6 | Restart hysteresis | no boot below 3.3 V stack; no oscillation in 50 cycles |

### 6.7 OTA reboot / rollback

| ID | Test | Pass/fail |
|---|---|---|
| O1 | OTA started at the minimum admitted energy; forced reboot; forced rollback | stack stays ≥ 3.0 V; outputs stay off; device returns to a valid image |

### 6.8 C-wire mode

| ID | Test | Pass/fail |
|---|---|---|
| C1 | Correct C, link fitted, settings agree | C mode; input ≤ 100 mA rms, ≤ 2.4 VA; delivered power recorded |
| C2 | Call fixture (FX-C3 and FX-E1–E4) wired to the C terminal, **no link** | **0 pickups/detects**; current ≤ 15 µA |
| C3 | Same miswire **with link** (simulated wrong attestation) | record current and whether a call is asserted. Expected: may assert. This documents the residual risk; it is not a pass condition for the miswire, but the input limit must hold. |
| C4 | C removed during operation; restored | control-only on store; fault persisted; no automatic stealing; resumes only if link and settings agree |
| C5 | Link/settings disagreement | outputs off; commissioning fault |
| C6 | Debug connected via FX-USB during C mode | no current between USB ground and 24 VAC terminals (≤ 10 µA) |

### 6.9 Thermal

| ID | Test | Pass/fail |
|---|---|---|
| TH1 | Steal mode, limiter at max, 4 h, enclosure prototype if available | sensor-tab rise recorded; components ≤ rating − 20 °C |
| TH2 | C mode at 1 W delivered, screen always on, 4 h | as TH1; sensor error feeds firmware compensation |

## 7. Fault-injection tests (study §8.5)

| ID | Injection | Pass/fail |
|---|---|---|
| T-F1 | = W1 | as W1 |
| T-F2 | Watchdog WDO held "OK" (test link) | boot self-test refuses ARM |
| T-F3 | Interlock output forced high on W1 with a Y1 request | master opens; fault shown; no overlap > 1 half-cycle |
| T-F4 | Dead-time RC shorted | read-back blocks the next channel; fault |
| T-F5 | One channel MOSFET shorted (solder link), then both | half-wave or full conduction detected within 2 cycles; master opens |
| T-F6 | Master MOSFET shorted | self-test detects at boot; fault |
| T-F7 | Gate driver secondary forced on | master opens on mismatch |
| T-F8 | TVS shorted | PTC/fuse acts or read-back fault; no thermal event |
| T-F9 | TVS removed | turn-off overshoot ≤ 0.8 × V_DS, or the test stops (stop condition) |
| T-F10 | Chop comparator stuck; one-shot RC open | gap bounds hold or chopping latches off |
| T-F11 | Store discharged to UVLO with a call on | outputs off at ≥ 2.0 V; fault persisted |
| T-F12 | = W3 | as W3 |
| T-F13 | Miswires via FX-H: W1/Y1 swapped; R on G; call wire on C | no unintended call except the documented C3 residual; commissioning flags inconsistency |
| T-F14 | External 24 VAC backfed onto an off channel's load side through 1 kΩ | read-back flags it; no damage; no call |

## 8. Stop conditions (operator stops, de-energises and records)

- Any **unexpected** pickup or detect outside a test that expects one.
- Smoke, odour, visible damage, or any component > 85 °C, or a supercap
  > 50 °C, bulging or venting.
- A cell voltage > 2.65 V, or stack > 5.3 V.
- Secondary current > 1.5 A rms outside an inrush test, or a fuse/PTC
  operating unexpectedly.
- Switch overshoot > 0.8 × V_DS.
- Any connection to mains-voltage contacts or installed equipment becomes
  necessary. Stop, and escalate to the lead.
- Operator doubt about safety.

## 9. Records, waveforms and logs

Per test ID, a record in the repo (`bench/records/<date>-<test>.md`) with the
revision block (§2) and:

- **Waveforms** (scope files plus PNG): terminal voltage and current; gate
  voltage(s); bridge voltage; contact monitor; FX-E detector outputs; at least
  one capture per corner, plus every fault/stop event.
- **Logs:** DUT firmware log (power-manager state, store voltage, admission
  decisions, read-back, faults); power-analyser logs (V_rms, I_rms, I_pk, VA,
  W, PF); DC energy logs; temperatures; SPL.
- **Result** pass/fail against the limit, with the measured value and
  uncertainty. Records are **signed by the operator**. Agents may analyse
  records but cannot produce or attest them.

## 10. Open items for this plan

- Operator name (Stefan or a named person): **TBD**.
- Exact instrument models available to Stefan: TBD. Equivalents are acceptable
  if they meet §3.4.
- FX-E design (schematic) at Gate 2.
- Availability of FX-C1–C3 and the supercap cells is **unverified**.
