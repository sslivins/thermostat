# Bench plan: rev A C-powered thermostat, solid-state outputs and hold-up (draft v8.6)

**v8.6 (2026-12-10): delta #9 ruling, wording only** (issue #1 comments
7607833742 and 7607839279), matched to arch v7.6. The HA last-gasp event is
**best effort**. **P8** gates only on flash completion, persist and the ≥ 25 %
reserve (the reserve also after any HA attempt); the HA attempt is
attempted and characterised, never gating. **B4** gates on flash + persist
energy; the HA energy is recorded. New **P8r** (Gate 2 characterisation):
contiguous radio-burst timing on the HA attempt against the 50 ms
`V_MAX50` sample. No fixture change (FC-8 kept).

**v8.5 (2026-12-10): delta review #8** (issue #1 comment 7607555659), matched
to arch v7.5.

| Item | Change in this plan |
|---|---|
| 1 Phase bound (accepted residual) | **T6(c1)** adds phase-shifted and capacitive feeds (new FX-PHASE) and the reviewer's sampling-phase extreme (bursts forced to 56.25°/78.75°/101.25°/123.75°). Gating: for \|φ\| ≤ 70°, a picked-up FX-E3 is never `OFF`/`TS_SAFE`. `open_ok` with `F_OPEN_x` is recorded separately and is not a false OFF. Beyond 70°: recorded (residual). |
| 4 GAP and the proof | **W5**: GAP stays 1 through the proof; `ACF_SEEN` is the AC-fail witness; both sides of the flag commit; a Y request forced during and after the proof. **W8** adds the PRE/CLR̄ order across V_SYS ramps and dips (FX-RAMP), and `ACF_SEEN`/GAP-by-WDO checks. |
| 6 Last gasp | **P8(d)** adds a timed adverse TX burst at the end of the HA attempt (the attempt must complete), and **P8(i)** the no-history case (`RING_VALID = 0`). The stop uses `V_MAX50`. **P7** ends at load de-energised (≤ 2.603 s). |
| Fixtures | **FC-8**: FX-PHASE, FX-RAMP. |


**v8.4 (2026-12-10): delta review #7** (issue #1 comment 7607116191), matched
to arch v7.4.

| Item | Change in this plan |
|---|---|
| 1 Pickup-safe OFF | **T1** records the per-polarity peak \|v_T − v_C\| (V) against V_OFF_MAX 1.5 V. **T6(c)** splits **actuating** injections (FX-E3 registers: never `OFF`/`TS_SAFE`) from **non-actuating** ones (into a coil: `OFF` allowed). Adds an E3 pickup sweep at the 3.6 V edge. **T6(b)** requires bad evidence to be rejected, not `F_SENSE_REF` for every shift. N1, T5 and C2 gate on **E1–E3**; E4 and E5 are recorded. |
| 4 Fresh WDO | **W5** adds a stale latch (WDT_RST forced 1 at boot), a power interruption and an MCU-only reset inside the proof, a CLR_WDR failure (now refuses arming) and an AC_FAIL during the proof. **W9** counts exactly one intentional WDO per boot. **W10** separates synthetic MCU-only resets from the planned OTA reboot and counts intentional and unplanned WDOs separately. |
| 5 Fixtures | Fixture contract **FC-7** (below). |
| 6 Last gasp, low line | **P8** uses the 2.27 V ready floor and checks the guaranteed sequence (flash, persist, one HA event) with ≥ 25 % reserve, the V_STOP formula, below-ready admission and best-effort ntfy. The 3.5 s figure is gone. **B4** is the energy of the guaranteed sequence. **P1(g)**: no AC_FAIL, LOWPK or PF at 17.5 VAC, 50 and 60 Hz, + 5 Ω, full airtime and charging. **P3/P3b** move to the new LOWPK edge (15.5 / 16.0 / 16.5 VAC). |

**v8.3.1:** `F_RC_SWAPPED` renamed `F_UNEXPECTED_LIVE` (arch v7.3.1). T5(b) also records TS_RHSW per polarity for the single-FET case (arch §9.1 Q-W5).

**v8.3 (2026-12-10): delta review #6** (issue #1 comment 7606441004), matched
to arch v7.3.

| Item | Change in this plan |
|---|---|
| 1 Sense reference | New **T6**: a fault applied near a command edge, a compromised reference (TS_R/TS_C string open, V_OFS lost, buffer stuck), partial and high-impedance feeds, half-wave feeds, and the discarded-burst rate. Pass limits per path: A/A′ ≤ 0.6 s, B ≤ 2.5 s. |
| 3 Restart | **P5** measures min-off from **AC return**. **P3b** adds 17.5/18 VAC, the LOWPK threshold edge and notch starts at the DEAD crossing phases, then reruns at the 2.2 ms fallback if needed. The site condition is in arch §4.1. |
| 4 Watchdog | New **W10**: MCU-only resets (panic, software, OTA, internal WDT) at random kick phases. **W5** adds the cold-boot latch check and the CLR_WDR 1 → 0 edge, and a run with W1 powered from outside (proof must still pass). **P7** separates the firmware ACS cross-check from the PF backup bound. **L1/L5** share one overlap criterion. |
| 5 Fixtures | **FX-1A is defined by its measured current** (1.00 A ± 5 % at the test voltage and frequency), with R/L settings per test point. **FX-LIM is 2.8 A**, with a proof that reconciles FX-2A at 30 VAC. F6 bypasses FX-LIM explicitly. N1, T5 and C2 gate on E1–E4; E5 is recorded. Fixture contract **FC-6**. |
| 6 Power | **P1** gates on the **full-airtime** corner (≤ 4.5 VA RMS, prediction ≤ 4.26 VA), records AC-return windows, and has (b) at 30 % airtime. **P2** checks the 8.2 Ω inrush (≤ 6.0 A). **P8** runs the same full-airtime overlap with cold/EOL ESR (FX-ESR) and checks the 25 % reserve with the V_SUP stop. **B4** includes persist and the TX allowance. |

**v8.2 (2026-12-10): full Gate 1 review** (issue #1 comment 7605729958),
matched to arch v7.2.

| Item | Change in this plan |
|---|---|
| 1 Half-wave | New **F1h**: each FET shorted separately, both orientations, inductive and electronic loads, with an opposing call; timing from physical onset to load-contact release. New **T5** pre-close probe. T1/T2 use the two-polarity states. |
| 3 Notches | New **P3b**: a notch sweep with FX-CM on the load contacts |
| 4 Cut paths | New **B5** (EN/VDDP discharge and gate hold-off across real loads), **W9** (first-service timing, WDI polarity), **W5** rewritten as a non-actuating ARM high → low proof, **P4** attributes the cut-off to HOLD_TRIP with FX-WDK, **L5** simultaneous edges |
| 5 Ratings | **FX-1A** made executable (9.1 Ω + 58 mH, or a real coil bank); new **FX-2A** master corner; **FX-LIM 2.5 A**; FX-SHORT resized; leakage, TVS capacitance and clamp marked provisional; miswires **C2/C3** |
| 6 Power | **P1** uses 30 % TX in (b), 50 % admission in (c), unlimited in (e), PF and η recorded; **P8** adds flash completion and the energy admission rule |
| 8 Docs | P10 points at arch §3.6 (now published); §8 stop conditions name F1, F1h, F2 and F8; T1 records the idle-open capability per terminal; fixture contract **FC-5** |

**v8.1:** matched to arch v7.1. F2 splits G (alarm only, master stays closed)
from Y. T3 expects the master to re-close on outside power and W1 to be
blocked while Y1 is live. New W8 for the WDT_RST latch.

Status: **Gate 1.** v8 was a rewrite for arch v7 (conventional solid-state,
issue #1 comment 7604882437). Every limit cites the arch v7.3 section it comes
from. No result here exists yet: this is a plan. **Stefan is the operator.**
Nothing is bought, built or energised without his explicit approval of the
identified revision, BOM, fixtures and test list.

## 0. Changes from v7.1 (history)

| v7.1 | v8 |
|---|---|
| R1–R16 relay tests, R13 life test, K_M break-rating record | **Dropped** (no relays). S1–S5 test the solid-state switches. |
| BS1–BS16 frost backstop, FX-NTC | **Dropped.** LL1–LL2 verify the external mechanical low-limit. TH3 characterises the main sensor only. |
| I1–I10, T-F1…T-F29 | **L1–L5** lockout and **F1–F8** output faults (arch §6) |
| P12–P14 (inhibit, kick arbiter, coil rail) | **Dropped** |

## 1. Scope, authority and gates

| Gate | What | Authority | Output |
|---|---|---|---|
| Gate 2 | Rev A design, fixture designs, test hooks; this plan updated to it | reviewer approval (does **not** authorise ordering) | tagged design |
| Order / fab | parts, fixtures, boards | **Stefan**, per revision and BOM | order record |
| **Gate 5** | energised bench under this plan | **Stefan**, per board rev, firmware commit, fixture revs and test list | signed records (§9) |
| Gate 6 | field: install at the MI furnace / Sun Peaks zone controller, fit the low-limit | separate approval, qualified person | site record |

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
  - fault detection with fixtures (both FET polarities);
  - the terminal-sense wiring check and pre-close probe;
  - the no-call limit.
- **It does not prove:** anything about Stefan's equipment or transformer;
  the cell's service life; the low-limit at site (Gate 6).

## 2. Revision matching

Every record carries:

- `board_rev`, `bom_rev`, `fw_commit` (full SHA), `fw_build_id`;
- `arch_rev`, `plan_rev`, `fixture_contract_rev` (**FC-8**) and each
  `fixture_rev`;
- the ID, serial number and calibration date of every instrument and probe;
- the cell lot and its P8 capacitance;
- the date codes of the TPSI3050s, the MOSFETs and the TVSs.

**Fixture contract FC-8 (versioned; FC-7 was v8.4, FC-6 v8.3, FC-5 v8.2):**

- Each FX item in §3.2 has its own `fixture_rev` and states its interface:
  leads, levels and trigger. It also states the arch revision it was designed
  for.
- FC-5 added FX-2A, FX-WDK and FX-FET; resized FX-1A, FX-LIM and FX-SHORT;
  and redefined T-tests on TS states.
- **FC-6 (v8.3)** defines FX-1A by measured current, moves FX-LIM to 2.8 A,
  and adds FX-PART (partial feeds), FX-REFX (reference faults), FX-ESR (cell
  ESR emulation) and FX-RST (MCU-only reset injection).
- **FC-7 (v8.4)** narrows the FX-E gating set to E1–E3, adds 16.0 and
  15.5 VAC to FX-SAG and the 15.0 VAC source low end, adds a WDT_RST
  force pad to FX-SH (W5 iv) and the V_SUP calibration against a reference DMM (P8 h).
- **FC-8 (v8.5)** adds FX-PHASE (phase-shifted and capacitive feeds, T6 c1)
  and FX-RAMP (V_SYS ramp and dip source, W8 f).
- A record is valid only when its FC and arch revisions match this plan.

A change to the power, switch, lockout or sense section, a fixture, or the
power/output firmware invalidates dependent results. At boot, firmware reports
T_C_LOST, the TS state thresholds, the burst validity limits, T_BLANK, T_AMB,
the PROBE/OPEN bands and the fault table.
They must match `arch_rev`.

## 3. Setup

### 3.1 Source and fault-current limit

- **Source chain.** Isolating transformer → enclosed variac → commercial
  enclosed 24 VAC transformer, **≥ 100 VA**. This gives 15.0–30 VAC at
  60 Hz (and 50 Hz if a source is available), floating, with leads SRC-R and
  SRC-COM. One **3.15 A time-lag** source fuse.
- **FX-LIM (v8.3).** An enclosed current-monitoring relay plus a contactor.
  It opens SRC-R at **> 2.8 A rms for > 1.0 s**, latching. Inrush windows
  ≤ 200 ms pass.
  - **Highest expected load current:** FX-2A (two legs at 1.00 A each, set
    by current, §3.2) plus the DUT's supply current (≤ 0.20 A at 24 VAC) is
    ≤ 2.2 A arithmetic, and ≤ 2.35 A with the ± 5 % settings. That is 16 %
    below 2.8 A, allowing for a ± 5 % relay tolerance.
  - **Proof each session:** 7.5 Ω resistive at 24 VAC (3.2 A) must trip in
    1.0–1.5 s. FX-2A plus the DUT at **30 VAC, 60 Hz** for 10 s must not
    trip. Otherwise no energised test that session.
  - The 3.15 A T source fuse carries 2.35 A continuously (75 %).
- **Other source items:**
  - a first-power limiter of 120 Ω ≥ 25 W until §4 passes;
  - an emergency-off switch within reach;
  - harness rated ≥ 3 A;
  - no surge testing in this plan.
- **Fault-current record (before F6).** From datasheets and measurements,
  record:
  - the bench source's prospective short-circuit current;
  - the FX-SHORT current;
  - the F1 (2.5 A T) and source-fuse curves;
  - the **CSD19538Q3A / CSD19537Q3 SOA** at that current for F1's clearing
    time, at worst phase and for a startup into the short (arch §2.3).

  F6 runs only if the record shows every part inside its rating.
- **F6 authority (v8.3).** **FX-LIM is bypassed for F6 only**; this section is
  authoritative over any "all F tests" line. The safe stop for F6 is the
  e-stop, the 3.15 A T source fuse and the FX-SHORT relay's own ≤ 1.5 s
  timer. The record states which of F1, the source fuse or the timer ended
  each event. Fuse coordination stays a downstream hold (arch §10): F6 does
  not run until Gate 2 closes it.

### 3.2 Fixtures (FC-8)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider 8910DPA32V14 contactor (coil only) [S13] | default Y1 load |
| FX-C2 | Omron G7L-2A-TUB AC24 [S10] | default W1 load |
| FX-C3 | Omron G2R-1A AC24 [S14] | default G load |
| FX-GV | optional 24 VAC gas-valve-class solenoid (0.3–0.5 A) [assumption; Gate 2 part] | W1 load variant |
| **FX-1A** | **1 A inductive corner, defined by current (v8.3): 1.00 A ± 5 % rms at the test voltage and frequency, PF 0.35–0.45.** A rheostat (≥ 25 W) plus a tapped, gapped-core inductor (≥ 1.5 A rms, ≥ 2.1 A peak without saturation). The setting is verified with the DUT disconnected before each session. Settings [calculated]: 24 VAC/60 Hz 9.1 Ω + 58 mH; **30 VAC/60 Hz 11.4 Ω + 73.6 mH**; 30 VAC/50 Hz 11.4 Ω + 88 mH; 17.5 VAC/60 Hz 6.6 Ω + 42 mH. v8.2's fixed 9.1 Ω + 58 mH drew 1.26 A at 30 VAC/60 Hz and 1.47 A at 50 Hz, which is wrong. **Coil-bank variant** (real inrush): sized to 1.00 A at the highest test voltage; at lower voltages its current is recorded, not adjusted. | S1–S4, F1h |
| **FX-2A** | **2 A master corner:** FX-1A on Y1 plus a second FX-1A on G, each set to 1.00 A at the test point (heat corner: FX-1A on W1 plus FX-1A on G). The total is ≤ 2.1 A; with the DUT ≤ 2.35 A. | S4 (Q_M), S5, F1h, FX-LIM proof |
| FX-E | electronic-input simulator: E1 2.2 kΩ, E2 10 kΩ, E3 47 kΩ, E4 220 kΩ, E5 1 MΩ to SRC-COM, ± 1 µF; **half-wave-sensitive** threshold detectors 3.6 / 7.2 / 12 V that respond to either polarity; self-check each session. **E1–E3 are the compatibility envelope (v8.4: ≤ 47 kΩ and pickup ≥ 3.6 V); E4 and E5 are outside it (arch §2.3) and are recorded, never gating.** | N1, T1, T5, T6, C2, F1h |
| **FX-PART** (v8.3) | partial-feed set from SRC-R to a terminal: 10 kΩ, 47 kΩ, 100 kΩ, 470 kΩ, 1 MΩ and 4.7 MΩ (≥ 0.5 W, ≥ 100 V); a series diode (1N4007 class) for a half-wave feed; switched by a logged relay with timestamp | T6 |
| **FX-PHASE** (v8.5) | phase-shifted feeds from SRC-R to a terminal: series capacitors 1, 2.2, 4.7 and 10 nF (≥ 100 V C0G/film), and RC networks giving ≈ 30°, 50°, 60°, 70°, 80° and 90° shift into FX-E3 at the 3.6 V pickup edge (shift measured on the scope, not assumed); switched by a logged relay | T6(c1) |
| **FX-RAMP** (v8.5) | programmable V_SYS source for the logic board with the cell and boost isolated: 0 → 3.3 V ramps of 1 ms, 100 ms and 1 s; dips to 2.9 V and to 1.5 V for 5, 50 and 500 ms; triggers the scope | W8(f) |
| **FX-REFX** (v8.3) | reference fault forces on rev A test pads: TS_R string open, TS_C string open, V_OFS forced to 0 V and to 1.0 V, one TS buffer forced to a rail, VREF shifted ± 5 % | T6 |
| **FX-ESR** (v8.3) | a series resistor between the cell and SUP that brings the total cell ESR to 0.15 Ω (measured), plus a pre-discharge to set the starting OCV | P8 |
| **FX-RST** (v8.3) | test-build hooks: a debugger or GPIO trigger that causes a panic, `esp_restart()`, an OTA-style reboot or an internal-WDT reset at a programmed delay after a kick (0–1300 ms in 50 ms steps); WDI, WDO and CHIP_PU logged | W10 |
| FX-CM | contact monitor, 5 V / 10 mA through each load-fixture contact, ≥ 10 kS/s | pickup/release timestamps |
| FX-RC | differential probes (≥ 100 V) on: Rh_sw; W1, Y1 and G to SRC-COM; across each switch (Q_M, Q_W, Q_Y, Q_G); each EN; VDRV and V_GS of each pair (board test points) | S, L, F, P4, B5 |
| FX-H | keyed harness with an inline open-link per lead, cable-length inserts of 3 m and 15 m, and labelled jumper sets for miswires (W1/Y1 swap, R/C swap, call wire on C) | T, C |
| FX-DIP | interruption fixture: R+C, C-only or R-only. 1–6 ms notches in 0.25 ms steps at a programmable phase (0–360° in 15° steps), 1–5 cycles, 0.5–10 s, and a repeat mode | P3, P3b, P4, P5 |
| FX-SAG | sag source, 18.0 / 17.5 / 17.0 / 16.5 / 16.0 / 15.5 / 15.0 VAC, in-phase changeover | P3 |
| **FX-SHORT** | rated relay applying W1/Y1/G → SRC-COM through R_F so that the fault current is **≈ 8 A** (≈ 3 × F1): total loop ≈ 3.75 Ω at 30 VAC, R_F ≥ 100 W pulse, ≥ 300 J / 1.5 s | F6 only |
| **FX-FET** (new) | **single-FET short links**: a low-inductance link across D–S of **each FET separately** in Q_W, Q_Y, Q_G and Q_M (the Rh_sw-side FET and the terminal-side FET), on rev A test pads | F1h, T5 |
| FX-SH | **fault forces** (labelled links or logger-driven small relays): ACS comparator output forced "present"; a jumper across each whole switch; each switch's gate held off; one FET's gate held off (half-output); each REQ pin forced high / floating / shorted to the other; each EN forced high; the ARM latch output forced high; WDI stuck high/low; ACS, PF and HOLD_TRIP comparator outputs forced; **HOLD_TRIP disabled**; hold-timer R/C open and short; a short across each TVS; each TS buffer forced high/low; V_DRV forced off; R_probe open/shorted; **the WDT_RST latch forced to 1** (v8.4, W5 iv) | L, W, F, P4, P7, T |
| **FX-WDK** (new) | an external, isolated 1 Hz WDI pulse source (10–100 µs pulses, 1000 ms spacing) that can replace the MCU's WDI drive through a link | P4(b) |
| FX-LL | **low-limit stand-in**: an SPST contact wired from the harness **R lead to the W1 lead at the load end**; plus, if a candidate is chosen at Gate 2, the real low-limit device | LL1, LL2, T3, F8 |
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
| Input envelope | power analyser with ≥ 10 kS/s record; **sliding 10 s RMS and sliding 200 ms**; W, VA and PF | ≤ ± 1 % | P1 |
| Load and inrush current ≥ 10 mA | AC/DC current probe | ≤ ± (3 % + 1 mA) | S |
| Timing | scope ≥ 4 ch, triggered from FX-DIP, FX-FET/FX-SH closure or the command edge | ≤ 1 µs, or 1 % | P, S, L, W, F |
| Cell voltage / capacitance | 4½-digit DMM; FX-LOAD C × Δt/ΔV | ± 5 mV; ± 3 % | P8 |
| Temperature | thermocouple / reference thermometer | ± 1 K; ± 0.1 K for TH3 | S5, TH |

- **Guard band:** a test passes only if reading + uncertainty ≤ limit.
- A clamp probe is never used below 10 mA.

## 4. Pre-power inspection (each board or fixture revision)

1. **Visual and orientation:**
   - TPSI3050 pin 1;
   - MOSFET orientation within each back-to-back pair (common source);
   - the gate Zener and C_GS (fitted or DNP per B5);
   - TVS, cell polarity and bridge;
   - **F1 in the load path only and PTC1 in the supply path only** (arch
     §2.1).
2. Continuity and isolation:
   - no DC path < 100 MΩ from any terminal (W1, Y1, G, Rh_sw) to logic ground
     other than the TS strings (≥ 20 MΩ, measured);
   - R_pd measured at 4.7 MΩ ± 5 % to C;
   - R_probe 9.4 MΩ ± 5 % from the F1 side to Rh_sw;
   - **R_S 8.2 Ω ± 5 % in the supply path; no bypass part fitted** (arch
     §2.1);
   - **six TS strings (R, C, W1, Y1, G, Rh_sw)** with matched ratios within
     ± 0.6 %; V_OFS 0.30 V ± 1 % with the board on FX-DC;
   - the gate–source resistors present.
3. The 10 kΩ pull-down present on each of the nine safety inputs (including
   CLR_WDR).
4. **RB1 netlist check** (automated on builder.mi): the reset-button net
   reaches only its GPIO, pull-up, debounce and ESD. It has no path to the
   REQ/ARM/EN logic.
5. **RB4 netlist check:** each REQ/ARM_SET/CLR_GAP/WDI net goes from its GPIO
   to the lockout/ARM logic only. Each GPIO is non-strapping. **TPS3430 SET0
   and SET1 are tied to V_SYS with no GPIO or jumper path** (arch §5.6).
6. Power through the first-power limiter. V_SYS 3.28–3.45 V. Current within
   the P1 prediction ± 30 %.

## 5. Module tests (FX-DC only, no 24 VAC)

| ID | Test | Pass |
|---|---|---|
| B1 | V_SYS load per state (idle, RX, TX, panel 0/20/100 %, drivers powered/unpowered) | within ± 30 % of arch §2.2 rows. **TPSI3050 IVDDP with EN high and low, at 3.3 V and at the hottest S5 temperature**, recorded; must be ≤ 6.2 mA each (the arch budget at 2 × typ) |
| B2 | Lockout truth table: all 16 combinations of REQ_W1, REQ_Y1, ARM, GAP (AC_FAIL forced 0); read each EN | matches arch §5.4 exactly |
| B3 | ARM latch: set refused with WDO low, supervisor low or HOLD_TRIP forced; cleared by each | as arch §5.6 |
| B4 | **Last-gasp energy (v8.6):** DC energy of flash completion (0.6 s) + persist (0.3 s) (guaranteed part), then **one best-effort HA event attempt on the already-open session** (T_HA ≤ 0.8 s + 0.2 s) on the warm WebSocket, backlight off, with FX-WS; then one ntfy POST, recorded separately; and at 20 % backlight if UX asks. TX airtime logged from the radio's TX-active signal or a sniffer. HA event latency (send → FX-WS receipt) logged, 50 ×. | **Gating: E_rail ≤ 1.23 J** for flash + persist (0.818 + 0.409, arch §3.2). **Characterise (not gating):** HA attempt energy against its 0.665 J design target, TX airtime against 0.15 s, and completion time against 0.8 s; ntfy energy and time. An HA excess → tell the lead (the V_MAX50 / V_STOP stop still protects the reserve). |

## 6. Energised tests (Gate 5)

### 6.1 Power (P)

| ID | Test | Pass (arch ref) |
|---|---|---|
| P1 | Input at 17.5, 20, 24 and 30 VAC, 60 Hz (and 50 Hz if available); record **W, VA, PF, sliding 10 s RMS and sliding 200 ms**, η (V_SYS power / input W) and V_bus min. (a) every call state × backlight 0/100 %, RX continuous, cell charged and charging; (b) **TX 30 % airtime** (iperf from FX-WS) while charging; (c) **TX 100 % airtime, 11b 1 Mbps at 21 dBm** (test build, `esp_wifi_80211_tx` or iperf with 11b forced), while charging, for ≥ 60 s; (d) sliding 200 ms over 10 min of (c); (e) **AC-return windows**: FX-DIP 0.5 s C-loss during (c), once, then the P6 pattern; (f) the release build with the stack TX caps (arch §9.1) under a forced reconnect storm and OTA; **(g) low line (v8.4): 17.5 VAC through + 5 Ω added source resistance, at 60 Hz and 50 Hz, (c) running and the cell charging, 10 min each** | (a) recorded against the arch §2.2 rows; (b) ≤ 4.5 VA RMS (prediction 3.13 VA worst); **(c) ≤ 4.5 VA RMS (prediction ≤ 4.26 VA at 30 VAC, η 0.80), gating**; (d) **≤ 6.7 VA**; (e) one return ≤ 4.7 VA (proposed requirement, prediction ≤ 4.63 VA); repeated returns recorded; (f) recorded, not gating (defence in depth). **(g) gating: 0 AC_FAIL, 0 LOWPK, 0 PF events; V_bus min ≥ 14.4 V** (prediction 15.0 V at 50 Hz, 15.3 V at 60 Hz; PF max 13.91 V). A trip → stop and tell the lead (threshold or guarantee review). **η < 0.77 → escalate** (arch §2.2). **Predictions are provisional; these readings replace them.** |
| P2 | Power-up inrush at 30 VAC, 10 cycles, empty cell, with the cut timed at the voltage peak; and AC return after 2 s | peak **≤ 6.0 A** (prediction ≤ 5.1 A through R_S); R_S temperature rise recorded; **excluded from the 200 ms peak limit, counted in the 10 s RMS**; FX-LIM does not trip; no terminal energised (FX-RC) |
| P3 | Dips: FX-DIP 1, 2, 5 cycles; FX-SAG 17.5, 17.0, 16.5, 16.0, 15.5 and 15 VAC; with heat + fan and with cool + fan | each multi-cycle gap: AC_FAIL and GAP set; **Q_Y off ≤ 10 µs after AC_FAIL**; Y not re-energised until firmware clears GAP after min-off; W1/G stay on; MCU does not reset. **17.5 VAC: no AC_FAIL (gating; v8.4 LOWPK 15.52–16.48 VAC)**; 17.0 VAC: none expected (record); 16.5–15.5 VAC: may be AC_FAIL (record the trip point, expected 16.0 ± 0.5); 15 VAC: AC_FAIL. |
| **P3b** | **Notch sweep with load-contact monitoring** (arch §4.1): cool + fan with FX-C1 on Y1, then FX-1A (coil-bank variant); notches 1.0–6.0 ms in 0.25 ms steps, 20 repeats each. (i) Phases 0–345° in 15° steps at **17.5, 18, 20 and 30 VAC**. (ii) **Notch starts at the 6.4 V crossing phases** (where DEAD's timer starts latest), ± 0.5 ms in 0.1 ms steps. (iii) **LOWPK threshold edge (v8.4):** supply at 15.5, 16.0 and 16.5 VAC with a notch at each peak phase. Record each FX-C* release time once from a clean coil cut (S3). | **No FX-CM release on any notch unless AC_FAIL and GAP fired for that notch.** Record the longest notch with no AC_FAIL (≤ 3.3 ms expected) and the shortest that drops a contact. If any contact drops without AC_FAIL: fail → set the T_DEAD fallback 2.2 ms (arch §4.1) and **repeat (i)–(iii)**. A fixture pass does not qualify a site: arch §4.1 site acceptance still applies. |
| P4 | **AC-loss cut-off.** C-only loss with R live, then R+C loss, 10 each, with heat + fan and cool + fan (FX-2A): (a) normal firmware; **(b) MCU halted (debugger) with FX-WDK feeding WDI**; (c) as (b) with HOLD_TRIP disabled (FX-SH) and FX-WDK stopped; (d) as (b) with REQ pins forced high (FX-SH) | every thermostat-fed terminal de-energised (FX-RC terminal voltage < 2 V rms and load current < 10 mA) **≤ 1.80 s** after the cut (limit 2.0 s; guard band). (a) ≈ 1.1 s via firmware. **(b), (d): ARM falls at the HOLD_TRIP crossing with WDO high throughout** (the waveform must show WDO); 1.30–1.60 s. (c) proves the WDO path only (not the requirement): ARM falls at WDO. FX-LL is open (the low-limit branch is outside the requirement). |
| P5 | Return: AC back at 0.5, 1.1 and 2.5 s, and after 10 s, with requests standing; then 3 dips 2 s apart | before HOLD_TRIP: W1/G continue, and **Y waits for min-off measured from AC return** (the AC_FAIL falling edge; with repeated dips, the last return), checked on FX-RC/FX-CM, not from the log. After HOLD_TRIP: pre-close probe, Q_M, then W1/G, and Y after min-off. No output before re-arm. A stale REQ_Y never energises Y before GAP is cleared. |
| P6 | Repeated dips: 20 × 0.3 s gaps every 0.6 s | HOLD_TRIP integrates and trips; outputs end ≤ 2.0 s after the cumulative fail time reaches 1.60 s |
| P7 | HOLD_TRIP and PF injection (FX-SH): ACS forced "present" during a C loss at the two §4.2 corners (fast: 17.5 VAC, charging; slow: 30 VAC, idle with a cool call, screen dark). (a) normal firmware; (b) firmware TS_R/TS_C loss check disabled (test build). Hold timer R open / C short. | (a) **firmware path:** `F_AC_SENSE`, all thermostat-fed terminals off **≤ 1.4 s** (arch §4, 3a: ≈ 1.2 s). (b) **hardware backup bound:** PF crosses ≤ 20 ms (fast) / ≤ 1.1 s (slow), and every load is **de-energised ≤ 2.603 s** after the loss at the slow corner (endpoint: FX-RC load current zero, after the TVS decay; arch §4 3a, v8.5). ARM latch-off (≤ 2.600 s) is logged separately. This is recorded against the backup bound, not the 2.0 s requirement. An open hold timer → firmware all-off ≤ 1.1 s (record the FM17 residual); a shorted hold timer → `F_HOLD_TIMER` |
| P8 | **Hold-up and last gasp (15 F; v8.6 wording).** (a) cell C via FX-LOAD; charge time from empty at 20 VAC; C_est against FX-LOAD. (b) at 0 °C if FX-COLD is available. (c) **Worst overlap:** C loss with the cell at the **ready floor (2.27 V OCV)**, FX-ESR fitted (0.15 Ω total), panel at 100 %, **TX at 100 % airtime** (test build) through ride-through, flash and persist; minimum V_SYS and V_SUP. (d) **Last-gasp sequence:** C loss at the ready floor with FX-ESR and the cell's measured C: flash completion and persist (guaranteed), then the best-effort HA attempt at FX-WS, then ntfy if admitted. Log V0_meas, V0_hi, V_REQ, V_STOP, E_adm, each step's start/end and V_SUP (10 ms means). Repeat from full charge. (e) as (d) with TX forced to 100 % airtime during the HA event and ntfy (test build). **(d′) timed adverse TX burst (v8.5):** as (d), with the test build packing the HA attempt's full 0.15 s of airtime as 30 ms TX / 20 ms quiet over its last 250 ms, at 0, 5 and 10 ms offsets to the 10 ms mean grid. (f) a flash erase forced in flight at the loss. (g) **below ready** (OCV 2.15 V) and with `F_HOLDUP_DEGRADED` forced: admission only. (i) **no V0 history (v8.5):** C loss 30 ms after ADC start (test build delays the ADC), from full charge and from the floor. (h) the V_SUP divider and ADC calibration: V_SUP reading vs a reference DMM (≤ ± 2 mV) at 1.8, 2.1, 2.3 and 2.5 V. | (a) ≤ 30 min to ready (prediction ≤ 19.4 min); C_est within ± 10 % of FX-LOAD. (c) V_SYS ≥ 3.15 V throughout (no brown-out). (d) **gating:** flash and persist complete at the floor; **true OCV at the end of persist ≥ V_REQ(true V0)**; firmware's V_STOP (v7.5: V_REQ(V0_meas + 0.021) + 0.020 + 0.15 / (C_low × 1.75)) matches arch §3.2 for the logged V0_meas and C_low within ± 2 mV, and the stop uses `V_MAX50`; **true OCV after the sequence (measured with the reference DMM after 60 s relaxation) ≥ V_REQ(true V0)**, i.e. ≥ 25 % of the measured starting usable energy, also after any HA attempt; **HA attempt characterised, not gating:** started/completed/`LG_STOP_EARLY` and delivery recorded; ntfy recorded (best effort; expected not admitted at the floor with worst C, admitted from full). (d′) **characterise:** whether the HA attempt completes at each offset (`LG_STOP_EARLY` recorded, not a fail); the 10 ms means during the bursts are logged; **gating: the reserve is met**. (e) RUN_HOLD released when `V_MAX50` < V_STOP if reached (`LG_STOP_EARLY` logged); the reserve still met. (f) the write completes, and the outputs were already off (cut-off independent of the cell). (g) only admitted steps run; flash completion always runs; logged as not guaranteed. (i) `RING_VALID = 0`, `LG_GUARANTEED = 0`, V0_hi = 2.55 V; only admitted steps run; true OCV after the sequence ≥ V_REQ(true V0). (h) error ≤ ± 20 mV (arch §3.4); otherwise stop and tell the lead. |
| **P8r** | **Gate 2 characterisation (v8.6): radio burst timing vs `V_MAX50`.** On the release firmware and the Gate 2 module, with FX-WS: log the radio TX-active signal (or a sniffer with µs timestamps) and the V_SUP 10 ms means during 50 HA attempts at the ready floor with FX-ESR, at good RSSI and at the weakest usable RSSI (retries), and during forced retransmission (FX-WS withholding ACKs at the TCP layer). | **Record (not gating at Gate 1):** the longest contiguous TX run, the shortest quiet gap in any 50 ms, and the share of 50 ms spans with no 10 ms mean at ≤ 10 % airtime; the margin of `V_MAX50` above `V_STOP` at each stop check; any `LG_STOP_EARLY`. If quiet gaps < 20 ms occur, report to the lead with a proposed `V_MAX50` span or TX cap; the reserve rule is not changed by this test. |
| P9 | Cell OV: force V_SUP to 2.70 V through a 10 Ω source | Q_CELL latched open at 2.65 V ± 2 %; `F_CELL_OV` |
| P10 | **Restart: each row of arch §3.6** (rows 1–7) and the §3.5 power-up table, including the software-reset row (ARM reads 1, outputs open) | as the tables |

### 6.2 Switching at real loads (S)

| ID | Test | Pass |
|---|---|---|
| S1 | Each output on and off 1000 × (1 s on / 1 s off) at FX-C1, FX-C2, FX-C3 and FX-1A at 17.5, 24 and 30 VAC | every command produces pickup/release at FX-CM; no missed or extra actuation |
| S2 | Inrush: on-edge current at FX-C1, FX-C2, FX-1A (coil-bank variant) at 30 VAC (worst phase of 20 tries) | peak and 100 ms RMS recorded (feeds F1 at Gate 2); switch case-temperature rise ≤ 10 K |
| S3 | Turn-on/off timing: command edge → VDRV → terminal; **load-contact release time** of each FX-C* after a clean cut | on ≤ 10 µs; off ≤ 10 µs; load current < 10 mA ≤ 5 ms. Release times recorded; **≥ 10 ms** expected (arch §4.1 assumption; < 9.6 ms → P3b decides) |
| S4 | **Turn-off clamp**: voltage across each switch at turn-off of FX-C1 and FX-1A at peak current, 30 VAC, 100 events; **Q_M opened under FX-2A** (ARM loss with two calls on), 20 events | peak across the switch **≤ 80 V** (< 100 V BV_DSS); TVS temperature rise and pulse energy recorded (arch: ≈ 0.115 J provisional); no FET failure. **Clamp and TVS-capacitance claims stay provisional until this passes with the fitted TVS.** |
| S5 | **Thermal (TH1)**: cool + fan at FX-2A for 4 h at 40 °C ambient | every FET and TVS ≤ 85 °C; the board-temperature map recorded for TH2 |
| **B5** | **Cut-path discharge across real loads**: with FX-C1 and FX-1A on Y1, and FX-2A through Q_M: (a) EN dropped; (b) V_DRV removed with EN forced high (FX-SH); (c) ARM cleared by WDO. Measure V_GS, VDRV, VDDH and the switch voltage. Repeat with C_GS DNP and fitted. | (a) V_GS < 1 V ≤ 10 µs; (b) VDRV low ≤ **2.75 ms** and V_GS never between 2.0 V and 6.0 V for > 10 µs (no linear dwell); (c) as (a). **Hold-off:** with the driver unpowered, V_GS stays < 1.5 V through every clamp event. If not, fit C_GS and repeat. Clamp across the switch ≤ 80 V. |
| N1 | No induced pickup: W1, Y1, G on every FX-E setting through boot, power cycling, the pre-close probe, the daily master test and the discrimination test | detector below 50 % of threshold on **E1–E3** (either polarity). **E4 and E5 recorded only** (outside the envelope, arch §2.3: E4 ≈ 1.4 V and E5 ≈ 4.6 V peak at idle predicted). |
| N2 | Off-state current into each non-called terminal, all paths, at 30 VAC and 40 °C, Q_M closed and open | **reading ≤ 7.2 µA** (8 µA − 0.8 µA guard band); prediction ≤ 6.5 µA (provisional until this test with the fitted parts) |

### 6.3 Lockout (L)

| ID | Test | Pass |
|---|---|---|
| L1 | Firmware test build requests W1 and Y1 together (simultaneously; W1 then Y1; Y1 then W1) with FX-C2 on W1 and FX-C1 on Y1 | **both terminals de-energised** while both are requested; LOCKOUT_BOTH = 1; `F_LOCKOUT_BOTH`. **No simultaneous energisation** per the shared criterion below. Sub-ms transients at the request edges are recorded, not failed. |
| L2 | REQ_W1 and REQ_Y1 pins shorted together by FX-SH, driven high and low by either side | both off in every case |
| L3 | Each REQ pin floating (MCU held in reset; trace open via FX-SH) | output off |
| L4 | REQ_W1 forced high during a cooling call | both off (lockout); `F_LOCKOUT_BOTH`. With cooling not requested: W1 on → FM5 path → Q_M opens, load released ≤ 0.6 s from onset. |
| **L5** | **Simultaneous edges:** firmware switches heat → cool and cool → heat with the dead time set to 0 (test build), 100 ×; FX-RC on both terminals | record the worst overlap of terminal voltage (expected ≤ a few µs). Pass by the shared criterion below. Otherwise the lead decides on a hardware non-overlap delay (arch §5.5). |

**Shared overlap criterion (L1, L5; v8.3).** "Simultaneous energisation"
means **both** terminals above 50 % of |v_RC| for **≥ 1 ms**, or both FX-CM
contacts closed at the same time. Shorter overlaps of terminal voltage are
recorded as transients. L1 and L5 judge with this one rule, so a harmless
switching transient cannot pass one test and fail the other.

### 6.4 Watchdog (W)

| ID | Test | Pass |
|---|---|---|
| W1 | CPU halted with cool + fan on; then WDI stuck high, then stuck low | WDO within tWDU max; MCU reset; ARM = 0; all terminals off ≤ 2 s from the last valid kick |
| W2 | Kicks every 600 ms (early), 1900 ms (late), 2 Hz and 0.5 Hz PWM, a doubled pulse | WDO in every case |
| W3 | 100 power cycles and 100 brown-outs (cell isolated) | 0 terminal energisations during power-up or brown-out |
| W4 | 8 h normal operation, edge spacing logged | every edge 950–1300 ms; 0 WDO |
| W5 | **Boot ARM proof** (arch §5.6, v7.5: GAP kept, `ACF_SEEN` witness), 20 boots; then: (i) ARM forced high (FX-SH); (ii) WDO held off; (iii) CLR_WDR's clock input open (FX-SH); (iv) **stale latch**: WDT_RST forced to 1 at boot by holding its D/SET test pad until step 0, then released; (v) **power interruption** (cell isolated, R–C off 1 s) after the flag is written; (vi) **MCU-only reset** (FX-RST) after the flag is written and before the WDO; (vii) FX-DIP AC_FAIL (20 ms C-only) during step 3; (viii) **with FX-LL closed** (W1 powered from outside); **(ix) commit race (v8.5):** the test build delays the flag commit so the proof WDO lands 50 ms before, during, and 50 ms after the NVS write, 10 × each; **(x) Y forced (v8.5):** REQ_Y1 (and REQ_W1, REQ_G) held high by FX-SH from power-up through the proof, and released 1 s after it, with an FX-C2 coil on Y1 and FX-RC monitoring | normal: step 1 witnesses WDT_RST = 0 and ACF_SEEN = 0; **GAP reads 1 at every step**; step 2 ARM = 1, V_DRV_PG = 1, flag committed (no post-write read); after the WDO reset the flag is erased first, WDT_RST = 1, ACF_SEEN = 0, GAP = 1, ARM = 0, V_DRV_PG 1 → 0; **step 5 WDT_RST 1 → 0 on CLR_WDR**; pass logged; **no terminal or Rh_sw energised by the DUT** (FX-RC). (i) `F_ARM_STUCK`, arming refused. (ii) 3 attempts then `F_WDT_SELFTEST`. (iii) `F_WDT_LATCH`, arming refused. (iv) the stale 1 is cleared and witnessed 0 before the commit; it never counts; if the forced 1 is held, `F_WDT_LATCH`. (v) WDT_RST = 0 with the flag present → interrupted, retried, not a pass. (vi) interrupted or a fresh pass, never a pass from the stale state; ≤ 3 attempts. (vii) ACF_SEEN = 1 → not a pass; retried. (viii) **the proof still passes**, then the pre-close probe reports `LOW_LIMIT_CALLING` or `F_UNEXPECTED_LIVE`. (ix) before the commit: no flag, logged, new attempt counted in `PROOF_ATTEMPTS`; during/after: a pass from the flag's witness; never a pass without a committed flag. (x) **Q_Y, Q_W, Q_G and Q_M never close** during the proof (EN low, FX-RC zero); after it, Y stays off with GAP = 1 until firmware's min-off and `CLR_GAP`, and W1/G only after normal admission. A pass on reset reason alone, or from a latch not witnessed 0 before the commit, is a fail. |
| W6 | Contract corners: spacing 950 ms and 1300 ms, pulse width 10 µs and 100 µs, 1000 kicks each | 0 WDO |
| W7 | **Panel blanking (UX v10):** "Calling for heat" displayed, then CPU halted | backlight off ≤ 100 ms after WDO; the panel held in reset; after reboot the backlight stays off until a fresh frame is drawn; the stale screen is never visible (video) |
| W8 | **WDT_RST and ACF_SEEN latches:** (a) cold power-up, 20 ×; (b) CPU halted → WDO; (c) boot self-test; (d) CLR_WDR floating and pulsed; (e) CLR_WDR toggled at 1 kHz during a call; **(f) PRE/CLR̄ order (v8.5, FX-RAMP):** each ramp and dip, 10 × each, scoping V_SYS, WDO and CLR̄; also a dip during a held WDO; **(g)** a 5 ms FX-DIP AC_FAIL with AC then restored; CLR_WDR pulsed during and after it; **(h)** GAP after a WDO with GAP cleared beforehand | (a) **reads 0**; (b) reads 1 after reboot, also across 10 s in reset; (c) set, then cleared by firmware; (d) floating does not clear, a pulse does; (e) no output effect, no ARM change; **(f) CLR̄ releases ≥ 70 ms after WDO on every ramp; WDT_RST reads 0 after every ramp and dip; no case with both released within 70 ms**; (g) ACF_SEEN = 1 after the dip; a CLR_WDR pulse during AC_FAIL leaves it 1, after AC return clears it; (h) GAP = 1 after every WDO |
| **W9** | **First service and WDI idle (cold and WDO resets):** scope WDO, CHIP_PU and WDI from cold power-up and from a WDO reset, 50 × each, with release and debug builds (and secure boot if used) | WDI idle **low** with the MCU in reset; no WDI edge before the proof completes; **exactly one intentional WDO (the proof's) per boot and 0 others**; first falling edge **1200–1300 ms** after the proof WDO's release (CHIP_PU rising); 0 WDO afterwards. Boot-to-kick-capable time recorded; if > 1.1 s → Gate 2 CWD change. |
| **W10** | **MCU-only resets at any kick phase (v8.4):** FX-RST triggers synthetic resets (panic, `esp_restart()`, internal-WDT reset, in-chip brown-out where a hook exists) at 0–1300 ms after a kick in 50 ms steps, 3 × each, with cool + fan running. Separately, 10 **planned release-OTA reboots** (these end in the proof WDO). | no kick before the boot ARM proof completes (WDI scope); the reset's **unplanned WDO** follows ≤ 1.84 s after the last pre-reset kick; per episode **exactly one intentional (proof) WDO and at most one unplanned WDO**, each logged with its class (`WDO_UNPLANNED`); the proof passes in every episode; outputs open throughout the reset (REQ pull-downs; FX-RC); 0 WDO in the 60 s after the proof passes; first kick 1200–1300 ms from the proof WDO's release. OTA: one intentional WDO and 0 unplanned per reboot. |

### 6.5 Output faults (F, arch §6)

All F tests **except F6**: FX-LIM armed (2.8 A). F6 bypasses it (§3.1). Loads FX-C* or FX-1A as stated, R live.
**Pass times (arch §5.7):** onset to load release ≤ 0.6 s for paths A/A′, and ≤ 2.5 s for path B.
**Timing is measured at endpoints:** fault closure (FX-FET/FX-SH contact,
or the FX-RC terminal onset) → load-contact release (FX-CM) and Rh_sw dead
(FX-RC). Status bits and logs are secondary evidence.

| ID | Fault | Pass |
|---|---|---|
| F1 | Jumper across the whole Q_W at idle, Q_M closed (FM1); repeat during a Y call | `F_STUCK_ON_W1`; **Q_M open and load released ≤ 0.6 s** from jumper closure; all terminals off. During the Y call: Y dropped; **W1 + Y1 overlap measured, ≤ 0.6 s**. |
| **F1h** | **Single-FET shorts** (FX-FET), each separately: Q_W Rh_sw-side, Q_W terminal-side, Q_Y Rh_sw-side, Q_Y terminal-side. Loads: FX-C2/FX-C1, FX-1A, then FX-E2 and FX-E3. Each with **no call**, then with an **opposing call** (W1 short during cool; Y1 short during heat). 10 × each, applied at random phase. | the terminal reads **HALF_POS or HALF_NEG** (the polarity matching the shorted FET). `F_STUCK_ON_x` (class HALF). **Q_M open ≤ 0.6 s** from the FX-FET closure to FX-CM release / Rh_sw dead. Opposing-call overlap measured, ≤ 0.6 s. Record whether each load **actually actuated on half-wave** (closes the arch assumption). Then reboot with the link still fitted: **pre-close probe → `F_STUCK_ON_UNKNOWN`, Q_M never closes** (FX-RC: the load never energised). |
| F1m | Single-FET shorts of Q_M (FX-FET), each FET | pre-close probe and daily test → `F_MASTER_SHORT` (TS_RHSW HALF with Q_M open); outputs still work |
| F2 | Jumper across Q_Y (FM2); EN_W/EN_Y forced high (FM9) | as F1 for that terminal |
| F2b | Jumper across Q_G (FM3), and a single G FET (FX-FET), at idle, then during heat and cool calls; EN_G forced high | `F_G_UNREQUESTED` ≤ 0.6 s; **Q_M stays closed** during the calls (heat/cool uninterrupted, FX-CM). The discrimination test runs only once no call is active → `F_STUCK_ON_G`; Q_M re-closed afterwards. |
| F3 | Jumper across Q_M (FM4); boot and the daily master test | `F_MASTER_SHORT` at the pre-close probe; outputs still work |
| F4 | Gate of each switch held off; then V_DRV forced off, during its call (FM10). One FET's gate held off (FM10h). | `F_NO_OUTPUT_x` ≤ 1.5 s; V_DRV_PG = 0 for the V_DRV case. One FET off → `F_HALF_OUTPUT_x`, call dropped. |
| F5 | TVS shorted across Q_Y (FM19) | as F2 |
| F6 | FX-SHORT on W1 during a heat call (only with the §3.1 record complete and fuse coordination closed at Gate 2), at the voltage peak and at a zero crossing. **FX-LIM bypassed**; safe stop per §3.1. | F1 (or the recorded device) clears; the FETs survive (post-test R_DS(on) and IDSS within the datasheet); I²t recorded |
| F7 | TS buffer forced high / low (FM21), each terminal | forced high: `F_SENSE_HW` after the discrimination test (HALF that persists with Q_M open and Rh_sw in PROBE); never `LOW_LIMIT_CALLING` or `F_EXT_*` from it. Forced low with a request: `F_NO_OUTPUT_x`. |
| F8 | FX-LL closed during a cooling call (FM23) | `LOW_LIMIT_CALLING`; **Y de-energised ≤ 0.6 s**; overlap measured; Q_M re-closes; G continues |
| F9 | R_probe open, then shorted (FX-SH) (FM31/32) | open: `F_STUCK_ON_UNKNOWN` at boot, Q_M never closes; shorted: `F_MASTER_SHORT` |

### 6.6 Terminal sense and wiring check (T)

| ID | Test | Pass |
|---|---|---|
| T1 | **Idle states and idle-open capability**, Q_M closed, at 17.5, 24 and 30 VAC, 60 Hz (and 50 Hz if available): each of W1, Y1, G loaded (FX-C1–C3, FX-E1–E5), open at the thermostat (FX-H link), open at the far end of 3 m and 15 m inserts | loaded with FX-C1–C3 and **FX-E1–E3 → `OFF` and `TS_SAFE`**; FX-E4/E5 recorded (`OFF` or AMBIGUOUS, never PROBE). Open at the thermostat → `OPEN`. Record e_max/e_min **and the per-polarity peak \|v_T − v_C\| in volts** (reading and FX-REF truth) per polarity. **Gate on E3 at 30 VAC: reading ≤ 1.2 V** (arch §5.7, V_OFF_MAX 1.5 V − 0.3 V); otherwise Gate 2 tightens string matching. The measured bands set the firmware OPEN band and the idle-open capability statement per terminal. A far-end open that reads OFF is recorded as "not detectable", not a fail. |
| T2 | Each terminal on, with each load | `FULL` on both polarities |
| T3 | **Master open:** Q_M opened by firmware; FX-LL closed vs a jumper across Q_W; then an external SRC-R jumper to Y1, then to G | FX-LL: TS_W1 stays FULL, TS_RHSW in PROBE → `LOW_LIMIT_CALLING`, Q_M re-closed. Jumper across Q_W: TS_W1 falls to OFF → `F_STUCK_ON_W1`, Q_M stays open. Y1 external: `F_EXT_ENERGISED_Y1`, **Q_M re-closed**, a heat request is **refused while TS_Y1 is FULL** and for 3 cycles after the jumper is removed (W1 never energised, FX-RC); G still works. G external: `F_EXT_ENERGISED_G`, Q_M re-closed, heat and cool work. |
| T4 | **AC_FAIL state:** during a C-only loss with W1 and G calls standing | TS states report `NO_AC`, never OFF, until AC returns |
| **T5** | **Pre-close probe:** boot with (a) no fault; (b) FX-FET on each output FET in turn with its load fitted; (c) the same with the terminal open; (d) Q_M jumpered | (a) TS_RHSW in PROBE, Q_M closes; (b) TS_RHSW e recorded per polarity against arch §9.1 Q-W5 (conducting half CONFIRMED_OFF or AMBIGUOUS, arch v7.4); `F_STUCK_ON_UNKNOWN` (any probe result other than PROBE on both polarities keeps Q_M open, E4 included), Q_M never closes, no FX-CM pickup and no **FX-E1–E3** detector above 50 % (either polarity); **E4 and E5 voltages recorded, not gating** (outside the envelope; arch §2.3: E4 ≈ 3.4 V peak); (c) PROBE (harmless; recorded); (d) `F_MASTER_SHORT`. Record the PROBE band at 17.5 and 30 VAC. |
| **T6** | **Sense reference and boundary cases (v8.4; arch §5.7):** (a) FX-FET short on Q_W and on Q_Y applied 0, 10, 30, 50 and 70 ms after that terminal's REQ falls, and after an opposing REQ rises, 10 × each, at 60 and 50 Hz; (b) FX-REFX: TS_R open, TS_C open, V_OFS at 0 V and 1.0 V, a TS buffer at each rail, VREF ± 5 %, each at idle and during a heat call; (c) FX-PART from SRC-R to W1 and to Y1 (each value, plus the half-wave diode feed) at idle and during an opposing call, **split (v8.4):** (c1) **actuating**: load FX-E3, any feed where the FX-E3 detector registers (either polarity), plus a sweep from 330 kΩ to 1 MΩ to find the 3.6 V edge at 17.5, 24 and 30 VAC; **(v8.5)** every FX-PHASE network at its pickup edge, and the **sampling-phase extreme**: the test build places the 8 bursts so the in-window ones fall at 56.25°, 78.75°, 101.25° and 123.75°, and also at the fastest supported burst rate with bursts clustered at one window end; (c2) **non-actuating**: load FX-C2 (coil), every feed; (d) discarded-burst and invalid-window rate logged for 10 min in each P1(a) state at 17.5, 24 and 30 VAC | (a) outside T_BLANK: path A, ≤ 0.6 s onset → release; inside: path A′, ≤ 0.6 s. (b) **bad evidence rejected:** no OFF, PROBE-pass, `TS_SAFE`, close or re-close from a non-cancelling fault (string open, buffer at a rail); those raise `F_SENSE_REF` or invalid windows within 3 half-cycles, and **path B: Q_M open ≤ 2.5 s** if a W1/Y1 output was unrequested; heat during them stops (fail-off). In-range shifts that cancel (V_OFS, VREF ± 5 %) may keep valid states; record which. (c1) **gating, for feeds with measured \|φ\| ≤ 70° (v8.5): whenever the FX-E3 detector is registered, the terminal is never `OFF` or `TS_SAFE`**, at every burst placement; it is handled as powered within its path deadline (A ≤ 0.6 s, B ≤ 2.5 s) **or** reads `OPEN` with `F_OPEN_x` raised (`open_ok`, accepted under the Q-W8 ruling, counted separately and never reported as verified off). Half-cycles failing `OFF_COVERAGE` never support OFF. **Record only, for \|φ\| > 70°:** the state read while picked up (a false `OFF` here is the accepted residual; report the measured bound to the lead). Record the lowest-voltage pickup and the reading at it (margin vs V_OFF_MAX). (c2) `OFF` is allowed; record the class; no FX-CM pickup. (d) < 5 % discarded bursts and 0 invalid windows in normal states; otherwise the lead reviews T_AMB. |
| C1 | Correct C; commissioning (MI and Sun Peaks configurations) | passes; P1 limits hold |
| **C2** | **R/C swapped** (FX-H) | `F_UNEXPECTED_LIVE` before Q_M ever closes; no FX-CM pickup; **FX-E1–E3 below 50 %**; E4 and E5 voltages recorded (E5 expected ≈ 5 V; outside the envelope); the installer message does not instruct a wire swap (arch §9.1) |
| **C3** | **Call wire on C** (W1 lead on the C terminal, FX-C2 and FX-E3 as the W1 load) | record whether the load energises from power-up (**expected possible; the thermostat cannot prevent it**); `F_SUPPLY_LOW` or no boot; FX-LIM does not trip. Bounded miswire: pass = the result is recorded and the installer message appears if the device boots. |
| C4 | G unwired (Sun Peaks configuration); W1/Y1 swapped | G reads `OPEN`, not an error. Swap: found by the commissioning response check. |

### 6.7 Thermal (TH)

| ID | Test | Pass |
|---|---|---|
| TH2 | Self-heating, 4 h at 23 and 40 °C, enclosure prototype if available: each brightness, idle, heat + fan, cool + fan (FX-2A) | sensor offset vs call state and brightness recorded (feeds compensation); cell ≤ 60 °C |
| TH3 | **Main sensor room-air characterisation**: enclosure on a wall section in still air at 23 °C (and 5 °C if FX-COLD), reference thermometer at 1.5 m | offset and time constant recorded for firmware compensation and the frost floor |

### 6.8 Mechanical low-limit (LL)

| ID | Test | Pass |
|---|---|---|
| LL1 | **Bench, with FX-LL:** thermostat powered, then **unpowered** (R–C open at the thermostat) and removed from the harness; close FX-LL | the W1 load (FX-C2) picks up in every case (the low-limit works without the thermostat). With the thermostat present: `LOW_LIMIT_CALLING`. |
| LL2 | **Candidate device** (if chosen at Gate 2): sensor cooled through its setpoint in a chilled bath with a reference thermometer, 3 cycles | closes at the stated setpoint ± tolerance from its datasheet; opens on rise within the stated differential; contact drives FX-C2 at 24 VAC. **Site verification is Gate 6** (a tracked field hold). |

### 6.9 Other

| ID | Test | Pass |
|---|---|---|
| O1 | OTA with no call; a forced reboot mid-write; a rollback; a C loss during the download | outputs re-sequence with min-off; no terminal energised during reboot; P1 limits hold |
| C6 | Debug through FX-USB while powered | ≤ 10 µA between USB ground and any 24 VAC lead |
| RB2 | Button held through power-up / the 10 s boot window, and for 60 s during a heat call | PIN-reset path only; no output effect |
| RB3 | Button node driven 1 Hz–1 kHz for 60 s during cool + fan | no output effect, no WDO |

## 7. Coverage of arch §6

| FM | Tests |
|---|---|
| FM1 | F1 |
| FM1h | **F1h**, F1m, T5 |
| FM2 / FM9 | F2, F1h |
| FM3 | F2b |
| FM4 | F3, F1m |
| FM5 | L4 |
| FM6 | L2 |
| FM7 | L1 |
| FM8 | L3 |
| FM10 / FM10h | F4 |
| FM11 | W1, W7 |
| FM12 / FM13 | W5, B3 |
| FM14 | W3 |
| FM15 / FM16 / FM17 / FM18 | P7 (FM15: firmware path (a) and backup bound (b)) |
| FM19 | F5 |
| FM20 | S4 (clamp margin; no in-service test) |
| FM21 | F7 |
| FM22 | T1, C4 |
| FM23 | F8, LL1 |
| FM24 | P8 |
| FM25 | P9 |
| FM26 | C2 |
| FM27 | F6 |
| FM28 | T3 |
| FM29 | W8 |
| FM30 | C3 |
| FM31 / FM32 | F9 |
| FM33 | T4, **T6(c)** |
| FM34 | **T6(b)** |
| §5.6 MCU-only resets | **W10** |

## 8. Stop conditions (stop, de-energise, record)

- **W1 and Y1 simultaneously energised** (the L1/L5 shared criterion, §6) in any test
  other than F1, F1h, F2, F8 and T6 (where the overlap is the measured
  quantity), or an overlap > 2.5 s in those tests. Escalate to the lead.
- Any thermostat-fed terminal still energised **> 2.0 s** after an FX-DIP cut
  (pass is ≤ 1.80 s).
- Any unexpected terminal energisation (FX-RC), including any load pickup
  during a pre-close probe (T5, F1h reboot). C3 is the exception: there,
  energisation is expected and recorded.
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

- **Waveforms:**
  - terminals and load currents; Rh_sw; switch voltages;
  - EN_x, VDRV, V_GS, V_DRV;
  - ARM, WDO, WDI, CHIP_PU;
  - AC_FAIL, GAP, HOLD_TRIP node, PF;
  - V_bus, V_SYS, V_SUP;
  - FX-CM and the FX-DIP/FX-FET trigger.

  Every P3–P7, L, F and W test needs a capture showing its deadline.
- **Logs:**
  - firmware: state, fault codes, status bytes, TS states and e_max/e_min per
    polarity before and after each event, and the last-gasp values (V0_meas,
    V_STOP, E_adm, steps run);
  - power analyser (W, VA, PF);
  - FX-WS; temperatures; the µA method and FX-REF.
- **Result** against the limit with value and uncertainty, signed by the
  operator. Agents may analyse records but never produce or attest them.

## 10. Open items

- Operator: Stefan (or a named person, on issue #1).
- Instruments available: TBD (equivalents meeting §3.4).
- Gate 2 fixture schematics: FX-1A (coil bank or R + L), FX-2A, FX-FET test
  pads on rev A, FX-SH, FX-WDK, FX-LL, FX-RC test points, FX-DIP phase
  control, and (v8.3) FX-PART, FX-REFX test pads, FX-ESR and FX-RST hooks.
- F1 part and curve, and the SOA record (§3.1).
- The low-limit candidate for LL2.
- A 50 Hz source is optional; without it the 50 Hz rows are "not tested".
- FX-COLD is optional; without it P8(b) and TH3 at 5 °C are "not tested".
- **Availability unverified:** FX-C1–C3, FX-GV, the FX-1A inductor, every DUT
  part (arch §10).
