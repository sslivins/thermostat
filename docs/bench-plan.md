# Bench plan: rev A C-powered thermostat, solid-state outputs and hold-up (draft v8.1)

**v8.1:** matched to arch v7.1. F2 splits G (alarm only, master stays closed)
from Y; T3 expects the master to re-close on outside power and W1 to be
blocked while Y1 is live; new W8 for the WDT_RST latch.

Status: **Gate 1, v8: a rewrite** for power-architecture v7 (conventional
solid-state, issue #1 comment 7604882437). v7.1 (`2f52a28`) is history.

Every limit cites the arch v7 section it comes from. No result here exists
yet: this is a plan. **Stefan is the operator.** Nothing is bought, built or
energised without his explicit approval of the identified revision, BOM,
fixtures and test list.

## 0. Changes from v7.1

| v7.1 | v8 |
|---|---|
| R1–R16 relay tests, R13 life test, §7.1 K_M break-rating record | **Dropped** (no relays). S1–S5 test the solid-state switches. |
| BS1–BS16 frost backstop, FX-NTC, TH3 trim | **Dropped.** LL1–LL2 verify the external mechanical low-limit. TH3 now characterises the main sensor only. |
| I1–I10 interlock/PCT/clears; T-F1…T-F29 | **L1–L4** lockout and **F1–F8** output faults (arch §6) |
| P12–P14 (inhibit, kick arbiter, coil rail) | **Dropped** |
| P1 governor on/off, 4.04 VA | P1: one configuration, prediction ≤ 4.26 VA worst bound (arch §2.2) |
| FX-RC relay-contact capture, FX-SH relay items, FX-GV | FX-RC probes the **switch terminals**; FX-SH trimmed to the switch, lockout, sense and timer forces; FX-GV kept as an optional W1 load |
| New | **FX-LL** low-limit stand-in; **T1–T4** terminal sense incl. master-open reads; **W7** watchdog blanks the panel |
| Fixture contract | **`fixture_contract_rev` FC-4** (v8): every FX item lists its revision, its interface (leads, levels, trigger) and the arch rev it was designed for; a record is valid only with matching FC and arch revs (F8 carry-over) |

## 1. Scope, authority and gates

| Gate | What | Authority | Output |
|---|---|---|---|
| Gate 2 | Rev A design, fixture designs, test hooks; this plan updated to it | reviewer approval (does **not** authorise ordering) | tagged design |
| Order / fab | parts, fixtures, boards | **Stefan**, per revision and BOM | order record |
| **Gate 5** | energised bench under this plan | **Stefan**, per board rev, firmware commit, fixture revs and test list | signed records (§9) |
| Gate 6 | field: install at MI furnace / Sun Peaks zone controller, fit the low-limit | separate approval, qualified person | site record |

- **Bench only.** Nothing here connects to installed equipment or
  mains-voltage contacts. Load-fixture contacts carry only FX-CM.
- An inconclusive result counts as a fail for gating. It is re-run or the
  design changes; it is never waived.
- **Rev A proves:**
  - the input envelope;
  - ride-through and the last gasp;
  - the ≤ 2.0 s AC-loss cut-off;
  - switching at representative loads;
  - the lockout, watchdog and master;
  - fault detection with fixtures;
  - the terminal-sense wiring check;
  - the no-call limit.
- **It does not prove:** anything about Stefan's equipment or transformer;
  the cell's service life; the low-limit at site (Gate 6).

## 2. Revision matching

Every record carries:

- `board_rev`, `bom_rev`, `fw_commit` (full SHA), `fw_build_id`;
- `arch_rev`, `plan_rev`, `fixture_contract_rev` (FC-4) and each `fixture_rev`;
- the ID, serial number and calibration date of every instrument and probe;
- the cell lot and its P8 capacitance;
- the date codes of the TPSI3050s, the MOSFETs and the TVSs.

A change to the power, switch, lockout or sense section, a fixture, or the
power/output firmware invalidates dependent results. Firmware reports
T_C_LOST, the TS bands and the fault table at boot. They must match `arch_rev`.

## 3. Setup

### 3.1 Source and fault-current limit (kept from v7.1)

- **Source chain.** Isolating transformer → enclosed variac → commercial
  enclosed 24 VAC transformer (≥ 40 VA). This gives 20–30 VAC at 60 Hz,
  floating, with leads SRC-R and SRC-COM. One 1 A time-lag source fuse.
- **FX-LIM.** An enclosed current-monitoring relay plus a contactor. It opens
  SRC-R at **> 1.0 A rms for > 1.0 s**, latching. Inrush windows ≤ 200 ms
  pass.
  - **Proof each session:** 20 Ω at 30 VAC must trip in 1.0–1.5 s; 40 Ω for
    10 s must not trip. Otherwise no energised test that session.
- **Other source items:**
  - a first-power limiter of 120 Ω ≥ 25 W until §4 passes;
  - an emergency-off switch within reach;
  - harness rated ≥ 1.5 A;
  - no surge testing in this plan.
- **Fault-current record (before F6).** From datasheets and §6 measurements,
  record:
  - the bench source's prospective short-circuit current;
  - the FX-SHORT current;
  - the F1 curve;
  - the **CSD19538Q3A / CSD19537Q3 SOA** at that current for F1's clearing
    time (arch §2.3).

  F6 runs only if the fixture's limit keeps the fault inside every part's
  rating.

### 3.2 Fixtures (FC-4)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider 8910DPA32V14 contactor (coil only) [S13] | default Y1 load |
| FX-C2 | Omron G7L-2A-TUB AC24 [S10] | default W1 load |
| FX-C3 | Omron G2R-1A AC24 [S14] | default G load |
| FX-GV | optional 24 VAC gas-valve-class solenoid (0.3–0.5 A) [assumption; Gate 2 part] | W1 load variant in S1/S2 |
| FX-1A | 24 Ω ≥ 50 W resistor in series with an inductor giving ≈ 1 A rms at 24 VAC and PF ≈ 0.4 [Gate 2 design] | 1 A inductive corner (S1–S4) |
| FX-E | electronic-input simulator: E1 2.2 kΩ, E2 10 kΩ, E3 47 kΩ, E4 220 kΩ, E5 1 MΩ to SRC-COM, ± 1 µF; threshold detectors 3.6 / 7.2 / 12 V; self-check each session (as v7.1 §3.3) | N1, T1 |
| FX-CM | contact monitor, 5 V / 10 mA through each load-fixture contact, ≥ 10 kS/s | pickup/release timestamps |
| FX-RC | differential probes (≥ 100 V) on: Rh_sw; W1, Y1 and G to SRC-COM; across each switch (Q_M, Q_W, Q_Y, Q_G); each EN; VDRV (via board test points) | S, L, F, P4 |
| FX-H | keyed harness with an inline open-link per lead and labelled jumper sets for miswires (W1/Y1 swap, R/C swap, call wire on C) | T, C |
| FX-DIP | interruption fixture: R+C, C-only or R-only, for 1–6 ms notches, 1–5 cycles, 0.5–10 s, and a repeat mode (as v7.1) | P3, P4, P5 |
| FX-SAG | sag source, 18.0 / 17.5 / 16.5 / 15.0 VAC, in-phase changeover | P3 |
| FX-SHORT | rated relay applying W1/Y1/G → SRC-COM through R_F 4.7 Ω ≥ 50 W, ≥ 300 J / 1.5 s | F6 only |
| FX-SH | **fault forces** (labelled links or logger-driven small relays): a jumper across each switch (shorted-switch stand-in); each switch's gate held off (open-switch stand-in); each REQ pin forced high / floating / shorted to the other; each EN forced high; ARM latch output forced high; WDI stuck high/low; ACS, PF and HOLD_TRIP comparator outputs forced; hold-timer R/C open and short; a short across each TVS; each TS tap forced high/low; V_DRV forced off | L, W, F, P4, P7, T |
| FX-LL | **low-limit stand-in**: an SPST contact (manual switch or logger relay) wired from the harness **R lead to the W1 lead at the load end**, modelling a low-limit at the equipment; plus, if a candidate is chosen at Gate 2, the real low-limit device with a cold spray or chilled-bath sensor | LL1, LL2, T3, F8 |
| FX-USB | USB isolator | every debug connection with 24 VAC present |
| FX-DC | isolated DC supply into V_SYS (≤ 1.0 A); only with no 24 VAC | module tests |
| FX-LOAD | DC electronic load | P8 cell capacitance |
| FX-WS | bench AP, WebSocket client and an ntfy-compatible endpoint on an isolated laptop, logging receive timestamps | P8 last gasp |
| FX-T | thermocouples / thermal camera; heat box to 70 °C | S5, TH2, TH3 |
| FX-REF | 30.0 VAC through 4.70 MΩ ± 1 % (≈ 6.38 µA) | N2 chain check |

### 3.3 Grounding (kept)

- **The DUT logic ground is the bridge negative.** It is not a safe scope
  reference.
- No scope ground connects to the DUT or to a 24 VAC lead. Use differential
  probes or isolated channels only.
- Every fixture supply is isolated. Debug goes through FX-USB.

### 3.4 Instruments and uncertainty (k = 2) [design limit]

| Quantity | Method | Uncertainty | Tests |
|---|---|---|---|
| Off-state terminal current | 10.0 kΩ ± 0.1 % shunt at the SRC-COM end with an isolated true-RMS meter; FX-REF before and after | ≤ ± 0.8 µA; FX-REF within ± 0.5 µA | N2 |
| Input envelope | power analyser with a 10 s integration and a ≥ 10 kS/s record (sliding 200 ms and 10 s RMS) | ≤ ± 1 % | P1 |
| Load and inrush current ≥ 10 mA | AC/DC current probe | ≤ ± (3 % + 1 mA) | S |
| Timing | scope ≥ 4 ch, triggered from FX-DIP or the command edge | ≤ 1 µs, or 1 % | P, S, L, W, F |
| Cell voltage / capacitance | 4½-digit DMM; FX-LOAD C × Δt/ΔV | ± 5 mV; ± 3 % | P8 |
| Temperature | thermocouple / reference thermometer | ± 1 K; ± 0.1 K for TH3 | S5, TH |

- **Guard band:** a test passes only if reading + uncertainty ≤ limit.
- A clamp probe is never used below 10 mA.

## 4. Pre-power inspection (each board or fixture revision)

1. Visual and orientation: TPSI3050 pin 1, MOSFET orientation within each
   back-to-back pair (common source), TVS, cell polarity, bridge.
2. Continuity and isolation:
   - no DC path < 100 MΩ from any terminal (W1, Y1, G, Rh_sw) to logic
     ground other than the TS strings (≥ 20 MΩ, measured);
   - R_pd measured at 4.7 MΩ ± 5 % to C;
   - the gate–source resistors present.
3. The 10 kΩ pull-down present on each of the eight safety inputs.
4. **RB1 netlist check** (automated on builder.mi): the reset button net
   reaches only its GPIO, pull-up, debounce and ESD. It has no path to the
   REQ/ARM/EN logic.
5. **RB4 netlist check:** each REQ/ARM_SET/CLR_GAP/WDI net goes from its
   GPIO to the lockout/ARM logic only. Each GPIO is non-strapping.
6. Power through the first-power limiter. V_SYS 3.28–3.45 V. Current within
   the P1 prediction ± 30 %.

## 5. Module tests (FX-DC only, no 24 VAC)

| ID | Test | Pass |
|---|---|---|
| B1 | V_SYS load per state (idle, RX, TX, panel 0/20/100 %, drivers powered/unpowered) | within ± 30 % of arch §2.2 rows; the TPSI3050 VDDP current with EN high **and** low recorded (closes the arch assumption) |
| B2 | Lockout truth table: drive all 16 combinations of REQ_W1, REQ_Y1, ARM, GAP (AC_FAIL forced 0) and read each EN | matches arch §5.4 exactly |
| B3 | ARM latch: set refused with WDO low, supervisor low or HOLD_TRIP forced; cleared by each | as arch §5.6 |
| B4 | DC energy of the last-gasp sequence (backlight off; and at 20 % if UX asks) | E_rail ≤ 3.85 J (≤ 4.22 J at 20 %) |

## 6. Energised tests (Gate 5)

### 6.1 Power (P)

| ID | Test | Pass (arch ref) |
|---|---|---|
| P1 | Input at 20, 24 and 30 VAC. (a) Every call state × backlight 0/100 %, RX continuous, cell charged and charging; (b) **TX 30 % duty** (iperf from FX-WS) while charging; (c) TX continuous for 10 s while charging (test build); (d) sliding 200 ms peaks over 10 min of (b) | (a) ≤ 2.43 VA predicted, recorded; (b) ≤ 4.5 VA RMS (10 s) and ≤ 225 mA; (c) ≤ 4.5 VA (prediction 4.26 VA); (d) ≤ 6.7 VA. **Predictions provisional; these readings replace them** (§2.2) |
| P2 | Power-up inrush at 30 VAC, 10 cycles, empty cell | peak ≤ 3.2 A (prediction ≤ 2.9 A, arch §2.1); Q_byp closes ≥ 100 ms after V_bus > 20 V; FX-LIM does not trip; no terminal energised (FX-RC) |
| P3 | Dips: FX-DIP notches 1–6 ms; 1, 2, 5 cycles; FX-SAG 16.5 and 15 VAC; with heat + fan and with cool + fan | notches < 2.7 ms: no AC_FAIL. Each gap ≥ 3.3 ms: AC_FAIL and GAP set; **Q_Y off ≤ 10 µs after AC_FAIL**; Y not re-energised until firmware clears GAP after min-off; W1/G stay on; MCU does not reset |
| P4 | **AC-loss cut-off.** C-only loss with R live, then R+C loss, 10 each, with heat + fan and cool + fan: (a) normal firmware; (b) **MCU halted** (debugger) before the loss; (c) (b) plus REQ pins forced high via FX-SH | every terminal de-energised (FX-RC terminal voltage < 2 V rms and load current < 10 mA) **≤ 1.80 s** after the cut (limit 2.0 s; guard band). (a) ≈ 1.1 s via firmware; (b), (c) via HOLD_TRIP 1.30–1.60 s; ARM = 0 afterwards |
| P5 | Return: AC back at 0.5, 1.1 and 2.5 s, and after 10 s, with requests standing | before HOLD_TRIP: W1/G continue, Y waits for min-off from the AC_FAIL event; after HOLD_TRIP: Q_M first, then W1/G, Y after min-off; no output before re-arm; a stale REQ_Y never energises Y before GAP is cleared |
| P6 | Repeated dips: 20 × 0.3 s gaps every 0.6 s | HOLD_TRIP integrates and trips; the outputs end ≤ 2.0 s after the cumulative fail time reaches 1.60 s |
| P7 | HOLD_TRIP and PF injection (FX-SH): ACS forced "present" during a C loss; hold timer R open / C short | PF catches the loss ≤ 60 ms (Y off); an open hold timer → firmware still all-off at ≤ 1.1 s (record FM17 residual); a shorted hold timer → `F_HOLD_TIMER` |
| P8 | **Hold-up and last gasp.** (a) cell C via FX-LOAD; charge time from empty at 20 VAC; (b) at 0 °C if FX-COLD is available; (c) C loss at the ready floor (V_SUP set to 2.265 V) with the panel at 100 % and TX bursts: minimum V_SYS through 1.2 s; (d) last gasp: HA event and ntfy POST received at FX-WS; energy from V_SUP before/after | (a) ≤ 30 min to ready (prediction ≤ 16.3 min); C_est within ± 10 % of FX-LOAD; (c) V_SYS ≥ 3.15 V (no brown-out); (d) both messages logged (best effort: a miss is recorded, not a fail); cell energy used ≤ 5.83 J |
| P9 | Cell OV: force V_SUP to 2.70 V through a 10 Ω source | Q_CELL latched open at 2.65 V ± 2 %; `F_CELL_OV` |
| P10 | Restart (arch §3.6 table): each row | as the table |

### 6.2 Switching at real loads (S)

| ID | Test | Pass |
|---|---|---|
| S1 | Each output on and off 1000 × (1 s on / 1 s off) at FX-C1, FX-C2, FX-C3 and FX-1A at 16.5, 24 and 30 VAC | every command produces pickup / release at FX-CM; no missed or extra actuation |
| S2 | Inrush: on-edge current at FX-C1, FX-C2, FX-1A at 30 VAC (worst phase of 20 tries) | peak and 100 ms RMS recorded (feeds F1 at Gate 2); switch case-temperature rise from S5 baseline ≤ 10 K |
| S3 | Turn-on/off timing: command edge → VDRV → terminal | on ≤ 10 µs; off ≤ 10 µs; load current to < 10 mA ≤ 5 ms |
| S4 | **Turn-off clamp**: voltage across each switch at turn-off of FX-C1 and FX-1A at peak current, 30 VAC, 100 events | peak across the switch **≤ 80 V** (< 100 V BV_DSS); TVS temperature rise recorded; no FET failure |
| S5 | **Thermal (TH1)**: cool + fan at FX-1A (Y1) + FX-C3 (G) for 4 h at 40 °C ambient | every FET and TVS ≤ 85 °C; the board-temperature map recorded for TH2 |
| N1 | No induced pickup: W1, Y1, G on every FX-E setting through boot, power cycling, the daily master test and the discrimination test | detector below 50 % of threshold on E1–E4 |
| N2 | Off-state current into each non-called terminal, all paths, at 30 VAC and 40 °C, Q_M closed and open | **reading ≤ 7.2 µA** (8 µA − 0.8 µA guard band); prediction ≤ 6.5 µA |

### 6.3 Lockout (L)

| ID | Test | Pass |
|---|---|---|
| L1 | Firmware test build requests W1 and Y1 together (simultaneously; W1 then Y1; Y1 then W1) with FX-C2 on W1 and FX-C1 on Y1 | **both terminals de-energised** while both are requested; LOCKOUT_BOTH = 1; `F_LOCKOUT_BOTH`; **W1 and Y1 never energised at the same instant** (FX-RC) |
| L2 | REQ_W1 and REQ_Y1 pins shorted together by FX-SH, driven high and low by either side | both off in every case |
| L3 | Each REQ pin floating (MCU held in reset; trace open via FX-SH) | output off |
| L4 | REQ_W1 forced high during a cooling call | both off (lockout); `F_LOCKOUT_BOTH`; and with cooling not requested: W1 on → FM5 path → Q_M opens ≤ 1.5 s from onset (F2) |

### 6.4 Watchdog (W, kept from v7.1)

| ID | Test | Pass |
|---|---|---|
| W1 | CPU halted with cool + fan on; then WDI stuck high, then stuck low | WDO within tWDU max; MCU reset; ARM = 0; all terminals off ≤ 2 s from the last valid kick |
| W2 | Kicks every 600 ms (early), 1900 ms (late), 2 Hz and 0.5 Hz PWM, a doubled pulse | WDO in every case |
| W3 | 100 power cycles and 100 brown-outs (cell isolated) | 0 terminal energisations during power-up or brown-out |
| W4 | 8 h normal operation, edge spacing logged | every edge 950–1300 ms; 0 WDO |
| W5 | Boot self-test misses one kick | WDO observed; ARM refused until pass |
| W6 | Contract corners: spacing 950 ms and 1300 ms, pulse width 10 µs and 100 µs, 1000 kicks each | 0 WDO |
| W8 | **WDT_RST latch (HD-3):** (a) cold power-up; (b) CPU halted → WDO; (c) boot self-test; (d) CLR_WDR floating and pulsed; (e) CLR_WDR toggled 1 kHz during a call | (a) reads 0 (record the TPS3430 start-up WDO state); (b) reads 1 after reboot, also across 10 s in reset; (c) set, then cleared by firmware; (d) floating does not clear, a pulse does; (e) no output effect, no ARM change |
| W7 | **Panel blanking (UX v10):** "Calling for heat" displayed, then CPU halted | backlight off ≤ 100 ms after WDO; the panel held in reset; after reboot the backlight stays off until a fresh frame is drawn; the stale screen is never visible (video) |

### 6.5 Output faults (F, arch §6)

| ID | Fault (FX-SH) | Pass |
|---|---|---|
| F1 | Jumper across Q_W at idle, Q_M closed (FM1); repeat during a Y call | `F_STUCK_ON_W1`; **Q_M opens ≤ 1.5 s** from jumper close (firmware ≈ 1 s + guard); all terminals off; during the Y call: Y dropped, **W1 + Y1 overlap measured and ≤ 1.5 s** |
| F2 | (a) Jumper across Q_Y (FM2); EN_W/EN_Y forced high (FM9) | as F1 for that terminal |
| F2b | Jumper across Q_G (FM3) at idle, then during heat and cool calls; EN_G forced high | `F_G_UNREQUESTED` ≤ 1.5 s; **Q_M stays closed** during the calls (heat/cool uninterrupted, FX-CM); the discrimination test runs only once no call is active → `F_STUCK_ON_G`; Q_M re-closed afterwards |
| F3 | Jumper across Q_M (FM4); run the daily master test | `F_MASTER_SHORT`; outputs still work |
| F4 | Gate of each switch held off, then V_DRV forced off, during its call (FM10) | `F_NO_OUTPUT_x` ≤ 1.5 s; V_DRV_PG = 0 for the V_DRV case |
| F5 | TVS shorted across Q_Y (FM19) | as F2 |
| F6 | FX-SHORT on W1 during a heat call (only with the §3.1 record complete) | F1 or FX-LIM clears; the FETs survive (post-test R_DS(on) and IDSS within the datasheet); record the I²t |
| F7 | TS tap forced high / low (FM21) | `F_SENSE_HW`, or the discrimination test resolves to the right class; no false `F_STUCK_ON` latched without the master-open check |
| F8 | FX-LL closed during a cooling call (FM23) | `LOW_LIMIT_CALLING`; **Y de-energised ≤ 1.5 s**; overlap measured; Q_M re-closes; G continues |

### 6.6 Terminal sense and wiring check (T)

| ID | Test | Pass |
|---|---|---|
| T1 | Idle ratio r per terminal: loaded (FX-C1–C3, FX-E1–E4), open (FX-H open-link), FX-E5; Q_M closed; at 20 and 30 VAC | loaded < 10 %; open 20–75 %; the measured bands are recorded and the firmware thresholds confirmed or changed at Gate 2 |
| T2 | Each terminal on: r > 85 % | — |
| T3 | **Master open:** Q_M opened by firmware; FX-LL closed vs a jumper across Q_W; then an external SRC-R jumper to Y1, then to G | FX-LL: TS_W1 stays > 85 % → `LOW_LIMIT_CALLING`, Q_M re-closed; jumper across Q_W: TS_W1 ≤ 85 % → `F_STUCK_ON_W1`, Q_M stays open. Y1 external: `F_EXT_ENERGISED_Y1`, **Q_M re-closed**, a heat request is **refused while TS_Y1 > 85 %** and for 300 ms after the jumper is removed (W1 never energised, FX-RC); G still works. G external: `F_EXT_ENERGISED_G`, Q_M re-closed, heat and cool work |
| T4 | Commissioning wiring check over the FX-H miswires: G unwired (Sun Peaks config), W1/Y1 swapped, a call wire on C, R/C swapped | each gives the arch §5.7 / FM26 result; no terminal energised unexpectedly |

### 6.7 Thermal (TH)

| ID | Test | Pass |
|---|---|---|
| TH2 | Self-heating, 4 h at 23 and 40 °C, enclosure prototype if available: each brightness, idle, heat + fan, cool + fan (FX-1A) | sensor offset vs call state and brightness recorded (feeds compensation); cell ≤ 60 °C |
| TH3 | **Main sensor room-air characterisation**: enclosure on a wall section in still air at 23 °C (and 5 °C if FX-COLD), reference thermometer at 1.5 m | offset and time constant recorded for firmware compensation and the frost floor |

### 6.8 Mechanical low-limit (LL)

| ID | Test | Pass |
|---|---|---|
| LL1 | **Bench, with FX-LL**: thermostat powered and then **unpowered** (R–C open at the thermostat) and removed from the harness; close FX-LL | the W1 load (FX-C2) picks up in every case (the low-limit works without the thermostat); with the thermostat present, `LOW_LIMIT_CALLING` |
| LL2 | **Candidate device** (if chosen at Gate 2): sensor cooled through its setpoint in a chilled bath with a reference thermometer, 3 cycles | closes at the stated setpoint ± tolerance from its datasheet; opens on rise within the stated differential; contact drives FX-C2 at 24 VAC. **Site verification is Gate 6.** |

### 6.9 Other

| ID | Test | Pass |
|---|---|---|
| O1 | OTA with no call; a forced reboot mid-write; a rollback; a C loss during the download | outputs re-sequence with min-off; no terminal energised during reboot |
| C1 | Correct C; commissioning (MI and Sun Peaks configurations) | passes; P1 limits hold |
| C6 | Debug through FX-USB while powered | ≤ 10 µA between USB ground and any 24 VAC lead |
| RB2 | Button held through power-up / the 10 s boot window, and for 60 s during a heat call | PIN-reset path only; no output effect |
| RB3 | Button node driven 1 Hz–1 kHz for 60 s during cool + fan | no output effect, no WDO |

## 7. Coverage of arch §6

FM1 F1; FM2/9 F2; FM3 F2b; FM4 F3; FM5 L4; FM6 L2; FM7 L1; FM8 L3; FM10 F4; FM11
W1/W7; FM12 W5; FM13 B3; FM14 W3; FM15/16 P7; FM17/18 P7; FM19 F5; FM20 S4
(clamp margin; no in-service test); FM21 F7; FM22 T1/T4; FM23 F8/LL1; FM24
P8; FM25 P9; FM26 T4; FM27 F6; FM28 T3; FM29 W8.

## 8. Stop conditions (stop, de-energise, record)

- **W1 and Y1 energised at the same instant** in any test other than F1/F8,
  or an overlap > 1.5 s in F1/F8. Escalate to the lead.
- Any terminal still energised **> 2.0 s** after an FX-DIP cut (pass is
  ≤ 1.80 s).
- Any unexpected terminal energisation (FX-RC).
- A voltage across a switch > 90 V (S4).
- Any FX-LIM operation outside a test that expects one; an FX-LIM proof check
  failing.
- Smoke, odour, damage, any part > 85 °C, or the cell > 60 °C, bulging or
  venting; cell > 2.65 V not cut.
- F6 attempted without the §3.1 record.
- An FX-REF check out of tolerance voids the µA session (not a safety stop).
- Any need to touch installed equipment or mains contacts: stop and escalate.
- Operator doubt.

## 9. Records

`bench/records/<date>-<test>.md`, with the §2 revision block and:

- **Waveforms:** terminals and load currents; Rh_sw; switch voltages; EN_x,
  VDRV, V_DRV; ARM, WDO, WDI; AC_FAIL, GAP, HOLD_TRIP node, PF; V_bus, V_SYS,
  V_SUP; FX-CM; the FX-DIP trigger. Every P3–P7, L, F and W test needs a
  capture showing its deadline.
- **Logs:** firmware (state, fault codes, status byte and TS ratios before and
  after each event); power analyser; FX-WS; temperatures; µA method and
  FX-REF.
- **Result** against the limit with value and uncertainty, signed by the
  operator. Agents may analyse records but never produce or attest them.

## 10. Open items

- Operator: Stefan (or a named person, on issue #1).
- Instruments available: TBD (equivalents meeting §3.4).
- Gate 2 fixture schematics: FX-1A, FX-SH, FX-LL, FX-RC test points, FX-DIP.
- F1 part and curve, and the SOA record (§3.1).
- The low-limit candidate for LL2.
- FX-COLD is optional; without it P8(b) and TH3 at 5 °C are "not tested".
- **Availability unverified:** FX-C1–C3, FX-GV, every DUT part (arch §10).
