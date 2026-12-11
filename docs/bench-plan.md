# Bench plan: rev A C-powered thermostat, solid-state outputs and hold-up (draft v8.2)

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
issue #1 comment 7604882437). Every limit cites the arch v7.2 section it comes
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
- `arch_rev`, `plan_rev`, `fixture_contract_rev` (**FC-5**) and each
  `fixture_rev`;
- the ID, serial number and calibration date of every instrument and probe;
- the cell lot and its P8 capacitance;
- the date codes of the TPSI3050s, the MOSFETs and the TVSs.

**Fixture contract FC-5 (versioned, review item 8):**

- Each FX item in §3.2 has its own `fixture_rev` and states its interface:
  leads, levels and trigger. It also states the arch revision it was designed
  for.
- FC-5 adds FX-2A, FX-WDK and FX-FET; resizes FX-1A, FX-LIM and FX-SHORT;
  and redefines T-tests on TS states.
- A record is valid only when its FC and arch revisions match this plan.

A change to the power, switch, lockout or sense section, a fixture, or the
power/output firmware invalidates dependent results. At boot, firmware reports
T_C_LOST, the TS state thresholds, the PROBE/OPEN bands and the fault table.
They must match `arch_rev`.

## 3. Setup

### 3.1 Source and fault-current limit

- **Source chain.** Isolating transformer → enclosed variac → commercial
  enclosed 24 VAC transformer, **≥ 100 VA**. This gives 16.5–30 VAC at
  60 Hz (and 50 Hz if a source is available), floating, with leads SRC-R and
  SRC-COM. One **3.15 A time-lag** source fuse.
- **FX-LIM.** An enclosed current-monitoring relay plus a contactor. It opens
  SRC-R at **> 2.5 A rms for > 1.0 s**, latching, above the 2.0 A master
  corner (FX-2A). Inrush windows ≤ 200 ms pass.
  - **Proof each session:** 8.2 Ω resistive at 24 VAC (2.9 A) must trip in
    1.0–1.5 s; FX-2A for 10 s must not trip. Otherwise no energised test that
    session.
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

  F6 runs only if the record shows every part inside its rating. **FX-LIM is
  bypassed only for F6**, with the source fuse as the limit.

### 3.2 Fixtures (FC-5)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider 8910DPA32V14 contactor (coil only) [S13] | default Y1 load |
| FX-C2 | Omron G7L-2A-TUB AC24 [S10] | default W1 load |
| FX-C3 | Omron G2R-1A AC24 [S14] | default G load |
| FX-GV | optional 24 VAC gas-valve-class solenoid (0.3–0.5 A) [assumption; Gate 2 part] | W1 load variant |
| **FX-1A** | **1 A inductive corner, executable:** either (a) a bank of real 24 VAC contactor coils totalling 1.0–1.2 A sealed at 24 VAC (preferred: it includes real inrush), or (b) **9.1 Ω ≥ 25 W in series with 58 mH** (air- or gapped-core, ≥ 1.5 A rms and ≥ 2.1 A peak without saturation): Z ≈ 23.7 Ω, PF ≈ 0.38, 1.01 A at 24 VAC [calculated]. The v8.1 "24 Ω + inductor" could not give 1 A at PF 0.4. | S1–S4, F1h |
| **FX-2A** | **2 A master corner:** FX-1A on Y1 plus a second FX-1A on G (heat corner: FX-1A on W1 plus FX-1A on G) | S4 (Q_M), S5, F1h, FX-LIM proof |
| FX-E | electronic-input simulator: E1 2.2 kΩ, E2 10 kΩ, E3 47 kΩ, E4 220 kΩ, E5 1 MΩ to SRC-COM, ± 1 µF; **half-wave-sensitive** threshold detectors 3.6 / 7.2 / 12 V that respond to either polarity; self-check each session | N1, T1, F1h |
| FX-CM | contact monitor, 5 V / 10 mA through each load-fixture contact, ≥ 10 kS/s | pickup/release timestamps |
| FX-RC | differential probes (≥ 100 V) on: Rh_sw; W1, Y1 and G to SRC-COM; across each switch (Q_M, Q_W, Q_Y, Q_G); each EN; VDRV and V_GS of each pair (board test points) | S, L, F, P4, B5 |
| FX-H | keyed harness with an inline open-link per lead, cable-length inserts of 3 m and 15 m, and labelled jumper sets for miswires (W1/Y1 swap, R/C swap, call wire on C) | T, C |
| FX-DIP | interruption fixture: R+C, C-only or R-only. 1–6 ms notches in 0.25 ms steps at a programmable phase (0–360° in 15° steps), 1–5 cycles, 0.5–10 s, and a repeat mode | P3, P3b, P4, P5 |
| FX-SAG | sag source, 18.0 / 17.5 / 17.0 / 16.5 / 15.0 VAC, in-phase changeover | P3 |
| **FX-SHORT** | rated relay applying W1/Y1/G → SRC-COM through R_F so that the fault current is **≈ 8 A** (≈ 3 × F1): total loop ≈ 3.75 Ω at 30 VAC, R_F ≥ 100 W pulse, ≥ 300 J / 1.5 s | F6 only |
| **FX-FET** (new) | **single-FET short links**: a low-inductance link across D–S of **each FET separately** in Q_W, Q_Y, Q_G and Q_M (the Rh_sw-side FET and the terminal-side FET), on rev A test pads | F1h, T5 |
| FX-SH | **fault forces** (labelled links or logger-driven small relays): a jumper across each whole switch; each switch's gate held off; one FET's gate held off (half-output); each REQ pin forced high / floating / shorted to the other; each EN forced high; the ARM latch output forced high; WDI stuck high/low; ACS, PF and HOLD_TRIP comparator outputs forced; **HOLD_TRIP disabled**; hold-timer R/C open and short; a short across each TVS; each TS buffer forced high/low; V_DRV forced off; R_probe open/shorted | L, W, F, P4, P7, T |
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
   - the gate–source resistors present.
3. The 10 kΩ pull-down present on each of the nine safety inputs (including
   CLR_WDR).
4. **RB1 netlist check** (automated on builder.mi): the reset-button net
   reaches only its GPIO, pull-up, debounce and ESD. It has no path to the
   REQ/ARM/EN logic.
5. **RB4 netlist check:** each REQ/ARM_SET/CLR_GAP/WDI net goes from its GPIO
   to the lockout/ARM logic only. Each GPIO is non-strapping.
6. Power through the first-power limiter. V_SYS 3.28–3.45 V. Current within
   the P1 prediction ± 30 %.

## 5. Module tests (FX-DC only, no 24 VAC)

| ID | Test | Pass |
|---|---|---|
| B1 | V_SYS load per state (idle, RX, TX, panel 0/20/100 %, drivers powered/unpowered) | within ± 30 % of arch §2.2 rows. **TPSI3050 IVDDP with EN high and low, at 3.3 V and at the hottest S5 temperature**, recorded; must be ≤ 6.2 mA each (the arch budget at 2 × typ) |
| B2 | Lockout truth table: all 16 combinations of REQ_W1, REQ_Y1, ARM, GAP (AC_FAIL forced 0); read each EN | matches arch §5.4 exactly |
| B3 | ARM latch: set refused with WDO low, supervisor low or HOLD_TRIP forced; cleared by each | as arch §5.6 |
| B4 | DC energy of flash completion (0.6 s) + last gasp at t_pub = 5.0 s, backlight off; and at 20 % if UX asks | E_rail ≤ 4.06 J (0.42 + 3.64) |

## 6. Energised tests (Gate 5)

### 6.1 Power (P)

| ID | Test | Pass (arch ref) |
|---|---|---|
| P1 | Input at 17.5, 20, 24 and 30 VAC; record **W, VA and PF**, and η (V_SYS power / input W). (a) every call state × backlight 0/100 %, RX continuous, cell charged and charging; (b) **TX 30 % airtime** (iperf from FX-WS) while charging; (c) **TX 50 % airtime** (admission limit) while charging; (d) sliding 200 ms peaks over 10 min of (c), with TX bursts at 100 %; (e) TX 100 % for 10 s while charging (test build, stress only); (f) firmware build with the admission limit active under a forced reconnect storm and OTA | (a) ≤ 2.50 VA predicted, recorded; (b) ≤ 4.5 VA RMS (10 s), prediction 3.05 VA; (c) **≤ 4.5 VA RMS**, prediction 3.42 VA; (d) **≤ 6.7 VA**, prediction ≤ 5.63 VA; (e) recorded against 4.34 VA, not gating; (f) measured airtime ≤ 50 % per 10 s and ≤ 4.5 VA. Measured PF < 0.45 or η < 0.80 → escalate to the lead (arch §2.2 sensitivity). **Predictions are provisional; these readings replace them.** |
| P2 | Power-up inrush at 30 VAC, 10 cycles, empty cell; and AC return after 2 s | peak ≤ 3.2 A (prediction ≤ 2.9 A); Q_byp closes ≥ 100 ms after V_bus > 20 V; **excluded from the 200 ms peak limit, counted in the 10 s RMS**; FX-LIM does not trip; no terminal energised (FX-RC) |
| P3 | Dips: FX-DIP 1, 2, 5 cycles; FX-SAG 17.5, 17.0, 16.5 and 15 VAC; with heat + fan and with cool + fan | each multi-cycle gap: AC_FAIL and GAP set; **Q_Y off ≤ 10 µs after AC_FAIL**; Y not re-energised until firmware clears GAP after min-off; W1/G stay on; MCU does not reset. 17.5 VAC: no AC_FAIL; ≤ 17.0 VAC: may be AC_FAIL (record); 15 VAC: AC_FAIL. |
| **P3b** | **Notch sweep with load-contact monitoring** (arch §4.1): cool + fan with FX-C1 on Y1, then FX-1A (coil bank variant); notches 1.0–6.0 ms in 0.25 ms steps at phases 0–345° in 15° steps, 20 repeats each, at 20 and 30 VAC. Record each FX-C* release time once from a clean coil cut (S3). | **No FX-CM release on any notch unless AC_FAIL and GAP fired for that notch.** Record the longest notch with no AC_FAIL (≤ 3.3 ms expected) and the shortest that drops a contact. If any contact drops without AC_FAIL, fail → T_DEAD fallback 2.2 ms (arch §4.1) and repeat. |
| P4 | **AC-loss cut-off.** C-only loss with R live, then R+C loss, 10 each, with heat + fan and cool + fan (FX-2A): (a) normal firmware; **(b) MCU halted (debugger) with FX-WDK feeding WDI**; (c) as (b) with HOLD_TRIP disabled (FX-SH) and FX-WDK stopped; (d) as (b) with REQ pins forced high (FX-SH) | every thermostat-fed terminal de-energised (FX-RC terminal voltage < 2 V rms and load current < 10 mA) **≤ 1.80 s** after the cut (limit 2.0 s; guard band). (a) ≈ 1.1 s via firmware. **(b), (d): ARM falls at the HOLD_TRIP crossing with WDO high throughout** (the waveform must show WDO); 1.30–1.60 s. (c) proves the WDO path only (not the requirement): ARM falls at WDO. FX-LL is open (the low-limit branch is outside the requirement). |
| P5 | Return: AC back at 0.5, 1.1 and 2.5 s, and after 10 s, with requests standing | before HOLD_TRIP: W1/G continue, and Y waits for min-off from the AC_FAIL event. After HOLD_TRIP: pre-close probe, Q_M, then W1/G, and Y after min-off. No output before re-arm. A stale REQ_Y never energises Y before GAP is cleared. |
| P6 | Repeated dips: 20 × 0.3 s gaps every 0.6 s | HOLD_TRIP integrates and trips; outputs end ≤ 2.0 s after the cumulative fail time reaches 1.60 s |
| P7 | HOLD_TRIP and PF injection (FX-SH): ACS forced "present" during a C loss at the two §4.2 corners (fast: 16.5 VAC, max load; slow: 30 VAC, idle with a cool call); hold timer R open / C short | PF catches the loss: Y off ≤ 15 ms (fast corner) and ≤ 0.70 s (slow corner); an open hold timer → firmware all-off ≤ 1.1 s (record the FM17 residual); a shorted hold timer → `F_HOLD_TIMER` |
| P8 | **Hold-up and last gasp.** (a) cell C via FX-LOAD; charge time from empty at 20 VAC; (b) at 0 °C if FX-COLD is available; (c) C loss at the ready floor (V_SUP set to 2.265 V OCV) with the panel at 100 % and TX bursts: minimum V_SYS through 1.2 s; (d) last gasp from full charge and from the ready floor: flash completion, then HA event and ntfy POST at FX-WS; energy from V_SUP before/after; firmware's computed t_pub logged; (e) with a flash erase forced in flight at the loss | (a) ≤ 30 min to ready (prediction ≤ 15.5 min); C_est within ± 10 % of FX-LOAD; (c) V_SYS ≥ 3.15 V (no brown-out); (d) t_pub matches arch §3.2 within ± 0.2 s (5.0 s full; ≥ 4.78 s at the floor with worst-case C); **V_SUP after the sequence ≥ the 25 % reserve voltage**; messages logged (best effort: a miss is recorded, not a fail); (e) the write completes, and the outputs were already off (cut-off independent of the cell) |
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
| N1 | No induced pickup: W1, Y1, G on every FX-E setting through boot, power cycling, the pre-close probe, the daily master test and the discrimination test | detector below 50 % of threshold on E1–E5 (either polarity) |
| N2 | Off-state current into each non-called terminal, all paths, at 30 VAC and 40 °C, Q_M closed and open | **reading ≤ 7.2 µA** (8 µA − 0.8 µA guard band); prediction ≤ 6.5 µA (provisional until this test with the fitted parts) |

### 6.3 Lockout (L)

| ID | Test | Pass |
|---|---|---|
| L1 | Firmware test build requests W1 and Y1 together (simultaneously; W1 then Y1; Y1 then W1) with FX-C2 on W1 and FX-C1 on Y1 | **both terminals de-energised** while both are requested; LOCKOUT_BOTH = 1; `F_LOCKOUT_BOTH`; **W1 and Y1 never energised at the same instant** (FX-RC) |
| L2 | REQ_W1 and REQ_Y1 pins shorted together by FX-SH, driven high and low by either side | both off in every case |
| L3 | Each REQ pin floating (MCU held in reset; trace open via FX-SH) | output off |
| L4 | REQ_W1 forced high during a cooling call | both off (lockout); `F_LOCKOUT_BOTH`. With cooling not requested: W1 on → FM5 path → Q_M opens ≤ 1.5 s from onset. |
| **L5** | **Simultaneous edges:** firmware switches heat → cool and cool → heat with the dead time set to 0 (test build), 100 ×; FX-RC on both terminals | record the worst overlap of terminal voltage (expected ≤ a few µs). It passes if the overlap is < 1 ms and no FX-CM shows both contacts closed. Otherwise the lead decides on a hardware non-overlap delay (arch §5.5). |

### 6.4 Watchdog (W)

| ID | Test | Pass |
|---|---|---|
| W1 | CPU halted with cool + fan on; then WDI stuck high, then stuck low | WDO within tWDU max; MCU reset; ARM = 0; all terminals off ≤ 2 s from the last valid kick |
| W2 | Kicks every 600 ms (early), 1900 ms (late), 2 Hz and 0.5 Hz PWM, a doubled pulse | WDO in every case |
| W3 | 100 power cycles and 100 brown-outs (cell isolated) | 0 terminal energisations during power-up or brown-out |
| W4 | 8 h normal operation, edge spacing logged | every edge 950–1300 ms; 0 WDO |
| W5 | **Boot ARM proof** (arch §5.6), 20 boots; then with ARM forced high (FX-SH), and with WDO held off | normal: ARM 1 → 0 across the WDO reset, WDT_RST = 1, V_DRV_PG 1 → 0, pass logged; **no terminal or Rh_sw energised** (FX-RC). ARM forced: `F_ARM_STUCK`, ARM refused. WDO held off: `F_WDT_SELFTEST`, ARM refused. A pass on reset reason alone is a fail. |
| W6 | Contract corners: spacing 950 ms and 1300 ms, pulse width 10 µs and 100 µs, 1000 kicks each | 0 WDO |
| W7 | **Panel blanking (UX v10):** "Calling for heat" displayed, then CPU halted | backlight off ≤ 100 ms after WDO; the panel held in reset; after reboot the backlight stays off until a fresh frame is drawn; the stale screen is never visible (video) |
| W8 | **WDT_RST latch:** (a) cold power-up, 20 ×; (b) CPU halted → WDO; (c) boot self-test; (d) CLR_WDR floating and pulsed; (e) CLR_WDR toggled at 1 kHz during a call | (a) **reads 0** (CLR POR ≥ 300 ms > tRST); (b) reads 1 after reboot, also across 10 s in reset; (c) set, then cleared by firmware; (d) floating does not clear, a pulse does; (e) no output effect, no ARM change |
| **W9** | **First service and WDI idle:** scope WDO, CHIP_PU and WDI from cold power-up and from a WDO reset, 50 × each, with release and debug builds (and secure boot if used) | WDI idle **low** with the MCU in reset; first falling edge **1200–1300 ms** after CHIP_PU rises; 0 WDO. Boot-to-kick-capable time recorded; if > 1.1 s → Gate 2 CWD change. |

### 6.5 Output faults (F, arch §6)

All F tests: FX-LIM armed (2.5 A), loads FX-C* or FX-1A as stated, R live.
**Timing is measured at endpoints:** fault closure (FX-FET/FX-SH contact,
or the FX-RC terminal onset) → load-contact release (FX-CM) and Rh_sw dead
(FX-RC). Status bits and logs are secondary evidence.

| ID | Fault | Pass |
|---|---|---|
| F1 | Jumper across the whole Q_W at idle, Q_M closed (FM1); repeat during a Y call | `F_STUCK_ON_W1`; **Q_M open and load released ≤ 1.5 s** from jumper closure; all terminals off. During the Y call: Y dropped; **W1 + Y1 overlap measured, ≤ 1.5 s**. |
| **F1h** | **Single-FET shorts** (FX-FET), each separately: Q_W Rh_sw-side, Q_W terminal-side, Q_Y Rh_sw-side, Q_Y terminal-side. Loads: FX-C2/FX-C1, FX-1A, then FX-E2 and FX-E3. Each with **no call**, then with an **opposing call** (W1 short during cool; Y1 short during heat). 10 × each, applied at random phase. | the terminal reads **HALF_POS or HALF_NEG** (the polarity matching the shorted FET). `F_STUCK_ON_x` (class HALF). **Q_M open ≤ 1.5 s** from the FX-FET closure to FX-CM release / Rh_sw dead. Opposing-call overlap measured, ≤ 1.5 s. Record whether each load **actually actuated on half-wave** (closes the arch assumption). Then reboot with the link still fitted: **pre-close probe → `F_STUCK_ON_UNKNOWN`, Q_M never closes** (FX-RC: the load never energised). |
| F1m | Single-FET shorts of Q_M (FX-FET), each FET | pre-close probe and daily test → `F_MASTER_SHORT` (TS_RHSW HALF with Q_M open); outputs still work |
| F2 | Jumper across Q_Y (FM2); EN_W/EN_Y forced high (FM9) | as F1 for that terminal |
| F2b | Jumper across Q_G (FM3), and a single G FET (FX-FET), at idle, then during heat and cool calls; EN_G forced high | `F_G_UNREQUESTED` ≤ 1.5 s; **Q_M stays closed** during the calls (heat/cool uninterrupted, FX-CM). The discrimination test runs only once no call is active → `F_STUCK_ON_G`; Q_M re-closed afterwards. |
| F3 | Jumper across Q_M (FM4); boot and the daily master test | `F_MASTER_SHORT` at the pre-close probe; outputs still work |
| F4 | Gate of each switch held off; then V_DRV forced off, during its call (FM10). One FET's gate held off (FM10h). | `F_NO_OUTPUT_x` ≤ 1.5 s; V_DRV_PG = 0 for the V_DRV case. One FET off → `F_HALF_OUTPUT_x`, call dropped. |
| F5 | TVS shorted across Q_Y (FM19) | as F2 |
| F6 | FX-SHORT on W1 during a heat call (only with the §3.1 record complete), at the voltage peak and at a zero crossing | F1 clears; the FETs survive (post-test R_DS(on) and IDSS within the datasheet); I²t recorded |
| F7 | TS buffer forced high / low (FM21), each terminal | forced high: `F_SENSE_HW` after the discrimination test (HALF that persists with Q_M open and Rh_sw in PROBE); never `LOW_LIMIT_CALLING` or `F_EXT_*` from it. Forced low with a request: `F_NO_OUTPUT_x`. |
| F8 | FX-LL closed during a cooling call (FM23) | `LOW_LIMIT_CALLING`; **Y de-energised ≤ 1.5 s**; overlap measured; Q_M re-closes; G continues |
| F9 | R_probe open, then shorted (FX-SH) (FM31/32) | open: `F_STUCK_ON_UNKNOWN` at boot, Q_M never closes; shorted: `F_MASTER_SHORT` |

### 6.6 Terminal sense and wiring check (T)

| ID | Test | Pass |
|---|---|---|
| T1 | **Idle states and idle-open capability**, Q_M closed, at 17.5, 24 and 30 VAC, 60 Hz (and 50 Hz if available): each of W1, Y1, G loaded (FX-C1–C3, FX-E1–E4), open at the thermostat (FX-H link), open at the far end of 3 m and 15 m inserts, and FX-E5 | loaded → `OFF`. Open at the thermostat → `OPEN`. Record e_max/e_min per polarity and the far-end results. **The measured bands set the firmware OPEN band and the idle-open capability statement per terminal** (arch §5.7). A far-end open that reads OFF is recorded as "not detectable", not a fail. |
| T2 | Each terminal on, with each load | `FULL` on both polarities |
| T3 | **Master open:** Q_M opened by firmware; FX-LL closed vs a jumper across Q_W; then an external SRC-R jumper to Y1, then to G | FX-LL: TS_W1 stays FULL, TS_RHSW in PROBE → `LOW_LIMIT_CALLING`, Q_M re-closed. Jumper across Q_W: TS_W1 falls to OFF → `F_STUCK_ON_W1`, Q_M stays open. Y1 external: `F_EXT_ENERGISED_Y1`, **Q_M re-closed**, a heat request is **refused while TS_Y1 is FULL** and for 3 cycles after the jumper is removed (W1 never energised, FX-RC); G still works. G external: `F_EXT_ENERGISED_G`, Q_M re-closed, heat and cool work. |
| T4 | **AC_FAIL state:** during a C-only loss with W1 and G calls standing | TS states report `NO_AC`, never OFF, until AC returns |
| **T5** | **Pre-close probe:** boot with (a) no fault; (b) FX-FET on each output FET in turn with its load fitted; (c) the same with the terminal open; (d) Q_M jumpered | (a) TS_RHSW in PROBE, Q_M closes; (b) `F_STUCK_ON_UNKNOWN`, Q_M never closes, no FX-CM pickup and no FX-E detector above 50 % (either polarity); (c) PROBE (harmless; recorded); (d) `F_MASTER_SHORT`. Record the PROBE band at 17.5 and 30 VAC. |
| C1 | Correct C; commissioning (MI and Sun Peaks configurations) | passes; P1 limits hold |
| **C2** | **R/C swapped** (FX-H) | `F_RC_SWAPPED` before Q_M ever closes; no FX-CM pickup; FX-E1–E4 below 50 %; E5 voltage recorded (expected ≈ 5 V; bounded) |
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
| O1 | OTA with no call; a forced reboot mid-write; a rollback; a C loss during the download | outputs re-sequence with min-off; no terminal energised during reboot; P1(f) airtime limit holds |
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
| FM15 / FM16 / FM17 / FM18 | P7 |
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
| FM33 | T4, plus an injected partial feed (a 100 kΩ SRC-R → W1 link) recorded as AMBIGUOUS → `F_SENSE_AMBIG_W1` |

## 8. Stop conditions (stop, de-energise, record)

- **W1 and Y1 energised at the same instant** in any test other than F1, F1h,
  F2 and F8 (where the overlap is the measured quantity), or an overlap
  > 1.5 s in those tests. Escalate to the lead.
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
    polarity before and after each event, and t_pub;
  - power analyser (W, VA, PF);
  - FX-WS; temperatures; the µA method and FX-REF.
- **Result** against the limit with value and uncertainty, signed by the
  operator. Agents may analyse records but never produce or attest them.

## 10. Open items

- Operator: Stefan (or a named person, on issue #1).
- Instruments available: TBD (equivalents meeting §3.4).
- Gate 2 fixture schematics: FX-1A (coil bank or R + L), FX-2A, FX-FET test
  pads on rev A, FX-SH, FX-WDK, FX-LL, FX-RC test points, FX-DIP phase
  control.
- F1 part and curve, and the SOA record (§3.1).
- The low-limit candidate for LL2.
- A 50 Hz source is optional; without it the 50 Hz rows are "not tested".
- FX-COLD is optional; without it P8(b) and TH3 at 5 °C are "not tested".
- **Availability unverified:** FX-C1–C3, FX-GV, the FX-1A inductor, every DUT
  part (arch §10).
