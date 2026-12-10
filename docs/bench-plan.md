# Bench plan: rev A C-powered thermostat, relay block, hold-up and frost backstop (draft v6.2)

Status: **Gate 1, v6.2** (power5.2 round: hardware charge inhibit baseline,
Q-F8 backstop thresholds 3.0/5.0/7.0 °C, HD-16 NTC read, HD-17 CLR_PFH).
v6.1: force-guided K_S, 18 F cell, 4.5 VA + governor, relay-life minimum. v6: adapter moved to
v2, relays replace the MOSFET switches, independent frost backstop; UX v7 (a);
HD-15.
Author: hw-electronics. This is a plan. **It authorises no physical work**: no
purchase, no fabrication, no energising.

It is the companion to [power-architecture.md](power-architecture.md) **v5.2**.
Section references to that file are written "arch §x". Task record:
<https://github.com/sslivins/thermostat/issues/1>.

Tags are as in arch. Every pass/fail limit is a **[design limit]**: a chosen
requirement that still needs review. **No result in this file exists yet.**
**Relay electrical life is cited (arch §5.1), not bench-tested.**

## 0. Changes

### 0.000 Changes from v6.1 (v6.2)

| v6.1 item | v6.2 | Reason |
|---|---|---|
| P1 governor off: ≤ 4.5 VA, predicted 4.42 VA; inhibit fitted only if (a) fails | **Hardware charge inhibit is baseline.** P1(a) governor off: predicted **4.04 VA**; (b) governor on (backlight only): 3.49 VA cell ready, ≤ 3.87 VA recharging; **(c)** backlight sweep in cool + fan: inhibit edge 35–45 %; **(d)** AC_FAIL while inhibited closes Q_CELL | lead ruling 2 on v5.1; arch §2.2.1 |
| — | **P12** time to "ready" in the worst duty cycle with the inhibit (≤ 30 min) | lead ruling 2 |
| — | **P13** inhibit faults: forced on, forced off, taps shorted: no call or backstop effect; `F_CHG_INH_HW` | lead ruling 2 ("can never block a call or the backstop") |
| Backstop on 4.0 / off 6.0 / confirm 8.0 °C; FX-NTC 4/6/8 °C settings; "cold" = 3 °C | **on 3.0 / off 5.0 / confirm 7.0 °C** (Q-F8); FX-NTC **2/3/5/7 °C** settings; **"cold" = 2 °C (26.20 kΩ)**, so it is below the on threshold | Q-F8; arch §6.2 |
| TH3 trim to room-air 4 °C | **room-air 3 °C** | Q-F8 |
| P11(e) ± 0.5 K at 4/6/8/23/30 °C | **± 0.3 K** at 2/3/5/7/23/30 °C, plus a follower-input fault test | HD-16; arch §6.7 |
| I9 boot order BLK_TEST → CLR_BLK → CLR_BS | **BLK_TEST → CLR_PFH (only TRIP_PFHOLD clears) → CLR_BLK → CLR_BS** | HD-17; arch §5.8 |
| — | **BS16** CLR_PFH: selective clear, gate, stuck high | HD-17; arch §6.8 |
| §10 K_S option B; arch v5.1 open items | option B removed (option A ruled); Gate 2 items per arch §10 | lead rulings 1, 3 |

### 0.00 Changes from v6 (v6.1)

| v6 item | v6.1 | Reason |
|---|---|---|
| K_S = G2RL DPDT; FX-RC/FX-SH/I1/R7/R12/BS6 written for "pole A / pole B" | K_S = **Finder 50.14.9.012.4220**, 2 NO + 2 NC force-guided: contacts **NO1 (Y1), NC1 (W1), NO2 (COOL_FEED), NC2 (HEAT_FEED)** | lead ruling (force-guided K_S); arch §5.3 |
| R1 K_S operate ≤ 15 ms, release ≤ 40 ms | **operate ≤ 10 ms (+ 2 ms bounce); release + NC bounce ≤ 45 ms** (release ≤ 35 ms); V_KS kick and hold measured | arch §5.5 |
| R2 K_S hold at 3.05 V | **K_S hold at V_KS 6.6 V − 3 % (6.40 V), hot coil**; 1 h | arch §5.4 |
| R7(d) "poles disagree cannot be made" | **R7(e)–(h)**: force-guided weld cases (NO1, NC1, NO2, NC2 jumpered) | arch §5.3 |
| R10 W1 pulse ≤ 5 ms target | **expected 0** (C_KS holds K_S ≥ 20 ms); pass ≤ 1 ms recorded, > 10 ms fail | arch §5.3, §5.4 |
| — | **R14** V_KS faults (boost off, output short, OVP) and V_KS_PG gating of COOL_FEED | arch §5.4, §5.10 row 18 |
| FX-DC current limit 1.2 A; DC energy range to 1.2 A | **1.5 A** (four-kick peak 1.30 A) | arch §2.2 |
| P1: governor only if > 4.5 VA (proposed) | **P1 in both modes**: governor off ≤ 4.5 VA / 225 mA (predicted 4.42 VA); governor on ≈ 3.5 VA (predicted 3.49 VA) | requirements `a2ecadd` |
| P8 15 F limits; 18 F optional | **18 F only:** C ≥ 16.2 F, ready ≤ 23.3 min, no M17 before 30 min, C_est threshold 9.2 F, new-cell usable ≥ 12.8 J | lead ruling (18 F, M17 30 min) |
| B8 two simultaneous kicks | **four overlapping kicks** (V_COIL ≥ 4.75 V, V_SYS ≥ 3.15 V); K_S coil 180 Ω check | arch §2.2 |
| §10 15 F/18 F note; G2RL availability | removed; **Finder/Omron 24 VAC enquiry** listed; Finder 50.14.9.012.4220 availability | arch §10 |

### 0.0 Changes from v5 (v6)

| v5 item | v6 | Reason |
|---|---|---|
| FX-RUN, FX-AD, FX-MIC; AD1–AD17; MODE settings; adapter rows in P3/P4/N1/I1/I9 | **Removed.** v1 is C direct only; the adapter is v2 (arch §7). | lead brief power5 (Stefan, 2026-12-10) |
| TPSI3050 items: B8, I3 (gate discharge, loss-of-supply), T-F3 arbiter, T-F5a half-wave, T-F7 gate driver, T-F10 MOSFET overshoot | **Removed or replaced** by relay tests: **R1–R13** (operate/release, kick/hold, sequencing, overlap fuzz, weld and idle detectors, coil open, K_S stuck, ARM supply removal, dynamic PCT, V_SYS collapse, M4, M6, contact clamp) | arch §5 |
| I8 Y-only unrepresentable; FB1, CLR_TEST, TRIP_TEST; T-F19, T-F20 | **Removed** (adapter) | arch §7 |
| TH1 power-semiconductor overtemperature (M9) | **Retired** (M9 retired) | arch §5.9 |
| P1 ≤ 2.5 VA / 150 mA | ≤ 4.5 VA / ≤ 225 mA rms; predicted 4.17 VA charging (v6.1: see §0.00) | arch §2.2 |
| P3 EN_YA timings; adapter Y-out | COOL_FEED drop and **K_C contact open ≤ 10.1 ms after AC_FAIL**; **no new closes during AC_FAIL** (normal and backstop) | arch §3.5 |
| P4 design 1.674 s | **design 1.624 s, 1.693 s with a weld**; pass ≤ 1.80 s unchanged; new cases (h) weld and (i) backstop calling | arch §3.5 |
| P8 limits for 7.65 J | **8.51 J at the ready floor**; new-cell energy ≥ 12.8 J; ride-through peak check P8(d) with coils held | arch §3.2 |
| — | **TH3** backstop NTC room-air offset by brightness and coil state | arch §6.2 |
| — | **BS1–BS15** frost backstop; **RB1–RB3** reset button isolation (HD-15) | arch §6, §8.2 |
| One t_bbm line, ≥ 50 ms | kept: **measured ≥ 50 ms**, design 51–69 ms, every sequencing interval (R3) | arch §5.3 |
| F16 items: fixture references, µA uncertainty, I_SUS, C2/C3 planned | **Kept** (§3.1, §3.3, §3.5, §6.7) | F16 |

Earlier change tables are kept as history. Items they mention that v6 removed (adapter, FB1, TPSI3050, MODE) no longer apply.

### 0.1 Changes from v4 (v5)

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

### 0.2 Changes from v3 (v4)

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

### 0.3 Changes from v2 (v3)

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
| Gate 2 | Rev A **design**: thermostat schematic and layout, fixture designs, firmware test hooks; this plan updated to that revision | Reviewer approval of the design. That approval does **not** authorise ordering or fabrication. | reviewed design at a tagged commit |
| Order / fab | Buying parts and fixtures; fabricating the boards | Stefan's explicit approval of the identified revision and BOM | order record |
| **Gate 5** | **Energised bench** under this plan | Stefan's explicit approval of the identified board revision, firmware commit, fixture revisions and test list | signed test records (§9) |
| Gate 6 | Qualified **field** work: install or characterise at the MI furnace or the Sun Peaks zone controller | Separate approval with a qualified person, after the site facts are closed | site record |

- **Bench only.** Nothing in this plan connects to the furnace, the condenser,
  the zone controller, mains-voltage contacts or any installed equipment.
  Contactor and relay **contacts on the load fixtures carry no mains**; they
  carry only the low-voltage contact monitor (FX-CM).
- **Operator:** Stefan, or a person Stefan names in writing on issue #1
  (**TBD**). Agents do not operate the bench and cannot attest results.
- **An inconclusive result never advances a gate.** A test that cannot be
  completed, or whose result is ambiguous, counts as a fail for gating. It is
  re-run, or the design is changed. It is never waived to reach Gate 6.
- **What rev A proves:**
  - the C-powered input stage within its VA and current limits;
  - ride-through, short-gap detection (GAP), C-loss shutdown and the hard
    2.0 s limit from loss of 24 VAC to de-energised terminals;
  - the relay block: sequencing, the heat/cool interlock, the watchdog/ARM
    chain, weld and coil read-back, and the arch §5.9 fault matrix with its
    blocking scope;
  - the no-call limit with the relay block's TVS and sense strings;
  - the frost backstop: thresholds, independence from the MCU, its blocks,
    its fail-on cut-out, its status bits and latch, and its self-test.
- **What rev A does not prove:** anything about Stefan's equipment or
  transformer; relay electrical life (cited from datasheets, arch §5.1); the
  cell's service life; the backstop's **room-air** threshold in Stefan's
  enclosure until TH3 runs on the enclosure prototype.

## 2. Revision matching

Every record and capture file carries:

- `board_rev` (silkscreen and git tag), `bom_rev`, `fw_commit` (full SHA) and
  `fw_build_id`;
- `arch_rev` and `plan_rev` (git SHAs of power-architecture.md and this file);
- `fixture_rev` for each FX-* item;
- the model, serial number, calibration due date and probe IDs of every
  instrument;
- the cell's lot or date code and its P8 measured capacitance;
- **the date codes of the four relays** (K_M, K_C, K_G, K_S) and of the two
  backstop NTCs, and the fitted backstop trim resistor values (TH3).

A result is valid only for exactly those revisions. Any change to the power,
relay, read-back or backstop section of the board, a fixture, or the
power/relay firmware invalidates the dependent results. The dependency list is
kept with each record. The firmware's fault-code table, T_C_LOST, t_bbm, the
hold-up thresholds and the blocking-scope table must match the `arch_rev` in
the record. Firmware reports them at boot.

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
  the only fuse in the bench wiring; the harness has no fuses.
- **Sustained fault-current limit, I_SUS = 1.0 A rms** [design limit]. This is
  the largest current any bench fault may sustain:
  - **Wiring rating.** Every harness conductor, fixture path and DUT terminal
    path is rated ≥ 1.5 A continuous, and carries the fuse's maximum
    non-operating current for its full pre-arcing time (from the selected
    fuse's datasheet curve, recorded at Gate 2; **no figure is assumed here**).
  - **Automatic limit: FX-LIM.** A commercially built, enclosed
    current-monitoring relay on SRC-R driving a contactor (or a rated AC
    solid-state relay) that **opens SRC-R when the current exceeds 1.0 A rms
    for > 1.0 s** and latches open until the operator resets it [design
    limit]. Inrush windows ≤ 200 ms are inside its delay. It is in circuit for
    every energised test.
  - **FX-LIM proof before each session:** 20 Ω ≥ 50 W across SRC-R/SRC-COM at
    30 VAC (1.5 A): FX-LIM opens within **1.0–1.5 s**; then 40 Ω (0.75 A) for
    10 s: no trip. Both recorded; otherwise no energised test that session.
  - **Envelope.** With FX-LIM the worst sustained bench fault is 1.0 A rms for
    ≤ 1.5 s, ≈ 45 J from a 30 VAC source [calculated]. Every fixture in a
    fault path is rated for that; FX-SHORT for its own envelope.
  - **Stop.** Any FX-LIM operation outside a test that expects it (§8).
  - **No DUT protection credit.** The DUT's M8 trip (5 A peak, arch §5.9) is a
    DUT requirement and is not relied on to protect the bench.
- **First-power limiter: 120 Ω, ≥ 25 W**, in series with SRC-R, bypassed only
  after the §4 pre-power checks pass. A dead short at 30 VAC draws 0.25 A and
  dissipates 7.5 W [calculated]. Behind the limiter the DUT will sit in PF or
  AC_FAIL (at 200 mA the limiter drops 24 V [calculated]); that is expected.
- **Emergency off:** a switch in SRC-R within the operator's reach.
- **Surge.** The one-cycle surge rating is a Gate 2 datasheet and SOA check.
  A physical surge test needs a separately reviewed fixture and is **not part
  of this plan**.
- **F1 (DUT relay-path fuse).** Chosen at Gate 2 for the 5 A M8 threshold plus
  the FX-C1 inrush measured in §6.1. Relay contacts do not need the v4 MOSFET
  I²t coordination (arch §2.4).

### 3.2 Fixtures (all revision-controlled)

| ID | Item | Use |
|---|---|---|
| FX-C1 | Schneider **8910DPA32V14** contactor; coil only, contacts carry FX-CM | representative condenser contactor (arch S13; coil data not published, so it is characterised in §6.1). Default **Y1** load. |
| FX-C2 | Omron **G7L-2A-TUB AC24** | mid-size AC coil, 15 % must-release (arch S10). Default **W1** load. |
| FX-C3 | Omron **G2R-1A AC24** | small high-impedance AC coil, fan-relay-like (arch S14). Default **G** load. |
| FX-E | Electronic-input simulator (§3.3) | class-E substitutes E1–E5 |
| FX-CM | Contact monitor: 5 V / 10 mA through each **load-fixture** contact set from an isolated supply, logged at ≥ 10 kS/s | load pickup, release and bounce timestamps |
| FX-RC | **DUT relay-contact capture.** Differential probes (≥ 100 V rated, §3.4) across each DUT contact: K_M, K_C, K_G, K_S **NO1 (HC–Y1), NC1 (HC–W1), NO2 (COOL_FEED–K_C coil +) and NC2 (HEAT_FEED–K_C coil +)**, and the **V_KS** rail, plus the W1, Y1 and G terminal voltages to SRC-COM. Board test points are a Gate 2 layout requirement. | R tests, I1, P3, P4, BS tests |
| FX-H | Terminal harness, unfused, rated per §3.1. Leads R/C/W1/Y1/G. Keyed so that a deliberate miswire (W1/Y1 swap, call wire on C, R/C swap, R on G) needs a separate labelled jumper set. Each lead has an inline **open-link** (for BS15 and I7). | wiring and miswire tests |
| FX-DIP | **Interruption fixture.** A zero-cross-capable, phase-controlled solid-state switch (with a relay alternative) that opens **SRC-R and SRC-COM together** (R+C loss), **the thermostat's C lead only** (C loss), or **SRC-R to the loads only** (R loss), for a programmed time. Settings: **notches 1, 2, 2.5, 3, 4 and 6 ms** at 0°, 45° and 90°; 1, 2 and 5 cycles; 0.5, 0.9, 1.0, 1.1, 1.3, 1.5, 2.5 and 10 s; **repeat mode** (N gaps of t every T). Low-voltage side only; driven by a pulse generator, trigger logged. | P3, P4, P7, P10 |
| FX-SAG | **Sag fixture.** A second commercially built 24 VAC-class transformer behind its own autotransformer, preset to 18.0 / 17.5 / 16.5 / 15.0 VAC; FX-DIP's changeover moves the DUT's R–C between the main source and FX-SAG for a programmed time (1, 2, 5 cycles; 0.5, 2 s; sustained), both sources in phase (checked on the scope before use). | P3(c), P4(f) |
| FX-SHORT | **Real-fault fixture.** A rated relay that applies a short from a chosen terminal (W1, Y1 or G) to SRC-COM through **R_F = 4.7 Ω, ≥ 50 W, rated for ≥ 300 J in a single 1.5 s pulse** [design limit]. Prospective peak 9.0 A at 30 VAC, 7.2 A at 24 VAC [calculated]: above the 5 A M8 threshold, bounded by R_F and the source. If M8 fails, FX-LIM or the source fuse ends it. | T-F9R |
| FX-SH | **Fault-injection set** (solder links, or small relays driven from the logger, each with its own label): (1) a jumper across each DUT relay contact (K_M, K_C, K_G; K_S NO1, NC1, NO2, NC2: a jumper is the bench stand-in for a weld, and force guidance cannot hold the other contacts open against it, so the R7 weld cases are judged on the guided-contact logic, not on the relay), either fitted at rest or **switched in by a relay synchronised to a drive edge**; (2) an open-link in each relay coil, in each read-back string (MS, CC, CG, TS_x) and each FX-H lead; (3) forces on each driver output (Q_KC, Q_ARM, K_S drive, K_G drive, K_M drive), HEAT_FEED, COOL_FEED and the K_S drive edge; (4) an external 12 V coil supply (current-limited 100 mA) that can hold K_S operated with its drive low; a **V_KS force** (boost enable held off; output shorted through a 0.1 Ω shunt; output driven to 15 V through 100 Ω for OVP); (5) forces on the ACS, PF, WELD_DET, MASTER_DET and sense comparators (stuck "seen" and stuck "not seen"); (6) the hold-timer R and C (open, short), the **t_bbm timing capacitor** (−15 % and −25 % substitutes); (7) a short across each contact TVS; (8) test-current injection into the bus OC comparator and the cell OV comparator (threshold checks only); (9) backstop: a force on the NTC1 SR latch output ("cold" and "warm"), on each comparator package's outputs, on each self-test injection switch (stuck open, stuck closed), on the BS_TEST line (stuck high, 10 Hz), and a BS_EN driver short. | §6.3–§6.9, §7 |
| FX-NTC | **Two precision resistance decades** (±0.1 % or better, 1 Ω resolution), one replacing each backstop NTC through a shielded twisted pair; a 4-wire DMM verifies each setting. Reference settings [calculated, arch §6.2]: **2 °C 26.20 kΩ; 3 °C 25.04 kΩ; 5 °C 22.90 kΩ; 7 °C 20.96 kΩ; 10 °C 18.41 kΩ; 23 °C 10.92 kΩ; 30 °C 8.27 kΩ; 35 °C 6.88 kΩ; −30 °C 135.5 kΩ**; open; short. Near 3 °C the NTC changes ≈ 1.13 kΩ/K [calculated: R × B / T²], so 0.1 K ≈ 113 Ω. | P11(e), BS1–BS13 |
| FX-COLD | **Optional** temperature chamber, or a stirred and insulated air box, settable 0–35 °C, with a calibrated reference thermometer (±0.1 K) beside the NTC. If unavailable, BS1(b) is recorded "not tested". | BS1(b), P8(b) at 0 °C |
| FX-USB | USB isolator (ADuM3160-class, full speed) | every debug or flash connection while 24 VAC is connected |
| FX-DC | Isolated programmable bench DC supply into **V_SYS**: ≥ 1.5 kV isolation, current limit 1.5 A, slew-programmable (for R2, R10). **Only with no 24 VAC connected.** | flashing, §5 module tests, R2, R10 |
| FX-LOAD | Programmable DC electronic load, constant current, logged at ≥ 1 kS/s | P8 cell capacitance and usable energy (cell isolated by its test link); setting the cell voltage for P8(d)/(h) |
| FX-MQTT | Bench Wi-Fi AP and MQTT broker on an isolated laptop, logging receive timestamps | P4 alert publish, BS9 |
| FX-T | Type-K thermocouples (≥ 8) or a thermal camera; a resistor decade for the cell NTC; a heat box reaching 70 °C | TH2, TH3, P8 |
| FX-REF | Reference current source: 30.0 VAC from the bench source through a **4.70 MΩ ± 1 %** resistor, ≈ 6.38 µA [calculated] | µA measurement check (§3.5) |

### 3.3 FX-E electronic-input simulator

- **Topology.** A selectable series resistance **from the terminal under test
  to SRC-COM**: **E1 2.2 kΩ, E2 10 kΩ, E3 47 kΩ, E4 220 kΩ**. A 1 µF parallel
  filter is optional (settings E1f–E4f). **E5 1.0 MΩ** is used only for the TS
  open-load limit (I7). This is the electrical equivalent of a furnace-board
  input returned to the board's C. No bridge sits in the path, so the measured
  current is the terminal current.
- **Detectors** (referenced to SRC-COM, isolated supply, optocoupled to the
  logger):
  - **threshold detector:** voltage across Rn above a selectable **3.6 / 7.2 /
    12 V rms-equivalent** threshold, logged per half-cycle;
  - **fast detector:** any excursion above threshold lasting ≥ 10 µs.
- **Self-check before each session.** 24 VAC through each Rn → detect; 50 % of
  the threshold → no detect. Both recorded.
- **Envelope.** FX-E bounds resistive and opto inputs from about 11 mA down to
  about 16 µA pickup (E4 at 3.6 V). A more sensitive or differently filtered
  real input is **outside the envelope** and needs Gate 6 data.

### 3.4 Grounding and isolation

- **The DUT logic ground is not a safe scope reference.** It is the bridge
  negative, a diode drop from R or C on alternate half-cycles (arch §2.1).
  **No scope ground connects to the DUT or to any 24 VAC lead.** Everything
  on the DUT is measured with **differential probes** (≥ 100 V rated) or an
  isolated-channel instrument.
- FX-DC, FX-CM, FX-MQTT, FX-NTC and the FX-E detectors are each isolated. USB
  and debug connect only through FX-USB while any 24 VAC is connected. The
  laptop runs on battery or through the isolator.
- The rev A reference node between the senses, the logic and R–C is a Gate 2
  decision. This plan is updated to that decision before Gate 5.

### 3.5 Instruments and measurement uncertainty

Required capability, not a model list. The operator records each instrument's
datasheet accuracy and shows the stated uncertainty is met before the test
counts.

| Quantity | Method | Required uncertainty (k = 2) [design limit] | Use |
|---|---|---|---|
| Off-state terminal current | **10.0 kΩ ± 0.1 %** shunt in series at the SRC-COM end of the path, read by a battery-powered, isolated true-RMS voltmeter with ≥ 0.01 mV resolution (8 µA gives 80 mV), **or** a differential probe with averaging | **≤ ±0.8 µA** at 8 µA | N2 |
| Same, reference check | FX-REF through the same shunt and meter, before and after each µA session | within ±0.5 µA of 6.38 µA, otherwise the session is void | proves the chain |
| Induced voltage on FX-E | differential probe across Rn, true-RMS math | ≤ ±3 % | N1 ≤ 50 % of threshold |
| Terminal and coil current ≥ 10 mA | AC/DC current probe | ≤ ±(3 % + 1 mA) | load coils, inrush, input, DUT coil hold and kick (B8) |
| Coil-continuity bias (≤ 50 µA) | DMM in series, DC µA range | ≤ ±1 µA | B9 |
| Apparent/real power, PF, crest factor | true-RMS power analyser | ≤ ±1 % of reading for V and I | P1 |
| Timing (relay operate/release, t_bbm, trips, AC_FAIL, T_C_LOST, hold timer) | scope ≥ 4 ch (8 preferred, or two synchronised), ≥ 100 MHz, segmented memory, triggered from FX-DIP or the drive edge | ≤ 1 µs, or 1 % for ms and s intervals | R, I, W, P, BS, T-F tests |
| DC energy (module, shutdown sequence) | DC power analyser, µA to 1.5 A at ≥ 100 kS/s | ≤ ±2 % of energy | B4 |
| Cell voltage | 4½-digit DMM | ≤ ±5 mV | P8, P9 |
| Cell capacitance | FX-LOAD constant current × Δt / ΔV between 2.4 V and 1.8 V | ≤ ±3 % | P8 |
| NTC-equivalent resistance | FX-NTC verified by a 4-wire DMM | ≤ ±0.1 % (≈ ±0.02 K near 3 °C) | BS1–BS3, P11(e) |
| Air temperature at the NTC and room-air point | calibrated reference thermometer | ≤ ±0.1 K | BS1(b), TH3 |

**A clamp current probe cannot verify the 8 µA limit.** Its offset and
resolution are ≥ 1 mA class, over 100 × the limit. It is not used below 10 mA.

**Guard band:** a test passes only if (reading + uncertainty) ≤ limit. At an
8.0 µA limit with ±0.8 µA uncertainty, the reading must be ≤ 7.2 µA. The same
rule applies to every limit in this plan, with the uncertainty of the method
used.

## 4. Pre-power inspection (each new board or fixture revision)

1. **Visual.** Check:
   - the polarity of the hold-up cell, bulk capacitor, TVS parts, bridge, coil
     flyback diodes and clamp Zeners;
   - the four relays' orientation (pin 1) against the assembly drawing;
   - no solder bridges on the relay block;
   - the BS_DISABLE jumper position matches the declared test (default: not
     fitted);
   - FX-SH jumpers are fitted only for the declared fault test.
2. **Resistance, power off.** Check:
   - R to each channel terminal ≥ 1 MΩ (all contacts open at rest);
   - **K_S at rest connects HC to W1** (COM–NC continuity at the test points)
     and not to Y1;
   - every read-back and TS string ≥ 10 MΩ; the R–C sense ≥ 30 MΩ;
   - each relay coil resistance within its datasheet tolerance (K_M 125 Ω,
     K_C/K_G 50 Ω, K_S 62.5 Ω, ± 10 %);
   - each backstop NTC reads its room-temperature value (≈ 10.92 kΩ at 23 °C);
   - the cell not shorted, and the OV series switch present.
3. **Firmware and netlist.** Flash the recorded `fw_commit` through FX-USB from
   FX-DC only, with **no 24 VAC connected**. Attach:
   - the build-time check report: WDI, ARM, REQ_W1, REQ_Y, REQ_G and RUN_HOLD
     are direct GPIOs, not routed to LEDC, RMT, MCPWM or the GPIO matrix;
   - the **netlist check** (RB1): the reset-button net reaches only the MCU
     GPIO and its pull-up, debounce and ESD parts.

   **Back-feed check:** with FX-DC on V_SYS and VIN unpowered, the TPS61094
   must not back-feed VIN (arch S23 §7.3.1). Pass: VIN ≤ 0.2 V.
4. **First 24 VAC**, through the 120 Ω limiter, with every channel on FX-E4
   and no coils, FX-NTC set to 23 °C on both NTCs.
   - **Pass:** SRC-R current ≤ 225 mA rms (a dead short reads 0.25 A); no
     component > 10 °C above ambient after 60 s (FX-T); no FX-E detect; no
     relay operation (FX-RC). The DUT may sit in PF or AC_FAIL behind the
     limiter; that is expected and recorded.
   - Then bypass the limiter and confirm that the PCT reports "healthy" for
     the present channels and the dynamic PCT passes with no FX-E detect.

## 5. Module tests (FX-DC on V_SYS only, no 24 VAC)

Measured at V_SYS. Relays may operate (their contacts carry nothing). Dev-kit
overhead is removed or metered separately.

| ID | Measurement | Pass/fail |
|---|---|---|
| B1 | Rail power, steady state: screen at full brightness, Wi-Fi associated, 1 s control tick. (a) No coils. (b) Coils held cool + fan (K_M, K_C, K_S, K_G) at V_SYS = 3.42 V. | (a) ≤ **0.861 W**; (b) ≤ **1.703 W** (arch §2.2). Otherwise the VA budget is revised before Gate 5 continues. |
| B2 | Wi-Fi associated with the firmware's real HA traffic, 1 h on Stefan's AP and 1 h on a bench AP | record the average and the peak; feeds TH2 |
| B3 | BLE scheduling per control-spec, 4 Shelly BLU H&T, 24 h | ≥ 95 % of slots hit; record the BLE duty (feeds TH2) |
| B4 | **Shutdown-sequence energy, rail side:** the firmware's C-loss sequence (calls off, persist, one QoS 1 publish to FX-MQTT, true shutdown) triggered by a test hook, measured at V_SYS | **E_rail ≤ 3.85 J** (arch §3.2, shutdown phase), with the §3.5 DC-energy uncertainty. E_cell = E_rail / η, with η from P8(g), must be ≤ 4.53 J; otherwise the hold-up is re-sized. **Rail and cell figures are reported separately, never summed.** Publish success recorded only. |
| B5 | OTA, 2 MB image, real AP | record only. The restart happens only in control-spec §2.5's no-pending-demand idle state **and with BACKSTOP_CALL = 0**: a test build with a channel `WAITING` on min-off, a fan overrun pending, or FX-NTC set cold must defer the restart (logged). |
| B6 | Peak rail current: TX burst plus full backlight plus two simultaneous coil kicks | ≤ **1.0 A** for ≤ 150 ms (arch §2.2: 3.30 W ≈ 965 mA); V_SYS ≥ 3.15 V throughout |
| B7 | Shelly advert period stability, 24 h | record the jitter distribution (feeds firmware) |
| B8 | **Coil currents.** Each relay: kick current at V_COIL and hold current at V_SYS = 3.42 V and 3.05 V, 23 °C and after 1 h held. V_COIL during **four overlapping kicks** (K_M + K_S at t0, K_C + K_G at t0 + t_bbm); V_KS kick (12 V) and hold (6.6 V) current into K_S. K_S coil resistance at 23 °C. Kick duration per coil. | hold and kick currents within ± 10 % of V / R_coil; K_S coil 180 Ω ± 10 % [tolerance: assumption, Finder enquiry]; **V_COIL ≥ 4.75 V and V_SYS ≥ 3.15 V** during four kicks (rail peak ≈ 1.30 A, ≤ 99 ms); **kick ≥ 150 ms** on every coil; V_COIL disabled while V_SYS < 3.10 V |
| B9 | **Coil-continuity bias** (COIL_OK, arch §5.6): bias current into each coil at idle; COIL_OK_x with the coil fitted and with its open-link opened | bias **≤ 50 µA**; no relay operates or chatters at bias (FX-RC); COIL_OK_x low ≤ 1 s after the link opens, high ≤ 1 s after it closes |

## 6. Energised bench tests (Gate 5)

**Corner matrix**, unless a test says otherwise:

- V_R–C ∈ {20, 24, 30} VAC;
- DUT ambient ∈ {23 °C, 40 °C};
- loads: W1 on FX-C2, Y1 on FX-C1, G on FX-C3 (default); then each channel on
  E1–E4 at each threshold and E1f–E4f; coils cold (23 °C) and hot (after 1 h
  energised);
- PRESENT ∈ {W1+Y1+G (MI), W1+Y1 with no G connected (Sun Peaks)};
- FX-NTC on both backstop NTCs at **23 °C** (backstop idle) unless the test
  says otherwise;
- hold-up "ready", unless the test says "not ready".

### 6.1 C input stage and hold-up (P1–P11)

**Load-coil characterisation first.** No DUT is involved. For each FX-C coil,
cold and hot, measure must-operate and must-release voltage; sealed VA, inrush
VA and inrush I²t (for F1, §3.1); release time; and **hot must-release ≤
16.0 VAC** for each FX coil used in P3 (arch §3.5: below the AC_FAIL sag
floor). A coil above it is recorded, and V_LOW comes back to review before P3
runs with it.

| ID | Test | Pass/fail |
|---|---|---|
| P1 | **Input VA and current at the corners.** Worst state: screen full brightness, Wi-Fi TX test pattern, BLE window, **cool + fan held**, cell charging from empty. Then the same with the cell full. Then cool alone and heat + fan, charging. **(c) Inhibit edge:** cool + fan, cell charging, backlight swept 20 → 100 → 20 % in 5 % steps (10 s each). **(d)** In cool + fan at full backlight (inhibit asserted), FX-DIP C-only loss. | **Run in both modes** (requirements `a2ecadd`), **with the hardware charge inhibit fitted (baseline, arch §2.2.1)**. **(a) Governor off:** **≤ 4.5 VA and ≤ 225 mA rms** at every corner [requirement] (arch §2.2 predicts **4.04 VA** in cool + fan at full backlight, charging inhibited; 3.84 VA cool charging; PF 0.55 [estimate]; margin 10 %). **(b) Governor on** (backlight only: ≤ 50 % with ≥ 2 coils held, ≤ 25 % with all four held): **≤ 3.5 VA with the cell ready** [requirement, "about 3.5 VA"] (predicted **3.49 VA**); while recharging **≤ 3.9 VA** recorded (predicted 3.87 VA; arch §2.2). **(c)** CHG_INH_HW asserts between **35 and 45 %** and releases on the way down with no chatter (≤ 1 change per step); charge current < 1 mA while asserted; **VA at the step just below assertion ≤ 4.04 VA + 3 %**; the bit read by firmware matches the scope. **(d)** Q_CELL closes **≤ 1 ms** after AC_FAIL (the inhibit stops charging, never discharging); V_SUP − V_cell during the ride-through ≤ 50 mV (no body-diode drop). Record PF and crest factor in both modes. If (a) fails, return to design (the inhibit threshold or the backlight full scale changes); if (b) fails by > 0.1 VA, return to design. |
| P2 | **Inrush.** Cold plug-in through FX-DIP at 0° and 90° phase, 20 repeats at 30 VAC, cell empty; then cell empty with C_bulk charged. | Peak ≤ **3.5 A** (R_inrush predicts 2.9 A); I²t recorded. No M8 trip, no FX-E detect, **no relay operation before PCT_VALID** (≥ 100 ms, FX-RC). Cell charge current **50 mA ± 20 %** (40–60 mA) [datasheet: arch S23, specified at VIN = 5 V; here VIN = 3.5 V]. |
| P3 | **Short dips, gaps and sags (F17, R11).** Calls on: W1 + G, then Y1 + G. FX-CM on every load contact, FX-RC on the DUT. Cell ready. (a) **Notches** (FX-DIP, R+C): 1, 2, 2.5, 3, 4, 6 ms at 0°, 45°, 90°, 20 repeats each, at 20, 24 and 30 VAC. (b) **Gaps**: 1, 2 and 5 cycles; 0.5 and 0.9 s. (c) **Sags** (FX-SAG): 18.0, 17.5, 16.5 and 15.0 VAC for 1, 2 and 5 cycles and 0.5 s. (d) **Repeated dips**: 2-cycle gaps every 200 ms, and every 1 s, for 10 s. (e) **Self-inflicted sag**: FX-C1 pickup 100 times from the 40 VA source at 20 and 24 VAC. (f) **Low load**: (a)–(c) with only G on. (g) **Natural crossings**: 1 h at 16.5 VAC and 1 h at 30 VAC, no dip. (h) **No new closes**: a heat request, a fan request, and FX-NTC stepped to 2 °C (backstop) are each issued inside a 0.5 s gap. | (a) **Every load-coil dropout (FX-CM) coincides with GAP set; a dropout without GAP is a fail.** GAP set for every notch ≥ 3.3 ms; none for ≤ 2.7 ms (2.5 and 3 ms recorded). **No FX coil drops out on a notch ≤ 2.7 ms.** (b), (c) **No reset** (continuous firmware log). AC_FAIL ≤ 3.4 ms after a gap starts, and ≤ 13.75 ms after the last good peak for sags ≤ 16.5 VAC; never for ≥ 17.5 VAC. **COOL_FEED low ≤ 0.1 ms after AC_FAIL; K_C contact open ≤ 10.1 ms after AC_FAIL** (FX-RC); GAP set; **Y never re-closes before compressor min-off has run from the GAP time** (FX-CM; firmware log shows min-off origin = GAP timestamp ± 10 ms). W1, G and the DUT's K_M/K_G stay held through ≤ 0.9 s. (d) the hold timer accumulates: ARM clears no later than for a continuous loss of the same total AC_FAIL time. (e) **AC_FAIL never fires on FX-C1 pickup**; record the minimum R–C voltage. If it fires: fail, and V_LOW returns to review. (f) as (a)–(c). (g) 0 AC_FAIL events. (h) **no relay closes while AC_FAIL is asserted**; each request is served after AC_FAIL clears (normal channels under their rules; backstop after PCT and t_bbm). **Recovery after any dip is expected operation, not a stop (§8).** |
| P4 | **Loss of 24 VAC → de-energised terminals (F17).** Time from the **FX-DIP source cut** (trigger) to the last switched terminal losing R (FX-RC terminal voltages); load release recorded separately (FX-CM). Cases: (a) **C-only loss** (worst case: R stays live), W1 + G, then Y1 + G; permanent loss; cell ready. (b) As (a), cell **not ready** (within 5 min of power-up). (c) As (a) with a **test build that hangs** at AC_FAIL (hardware path only). (d) As (a) with the **cell link open**. (e) R+C loss and R-only loss. (f) **Brown-out**: FX-SAG 15.0 VAC sustained. (g) **Return races**: source restored at 0.9, 1.1, 1.5 and 2.5 s. (h) **Weld**: K_C jumper switched in (FX-SH) during a W1 call, then C-only loss. (i) **Backstop calling** (FX-NTC 2 °C), MCU running, then with the MCU halted; C-only loss. 10 repeats per case at 20 and 30 VAC. | **Pass: every terminal de-energised ≤ 1.80 s after the cut** (guard band to the 2.0 s requirement; design worst case **1.624 s**, **1.693 s** with a weld). **> 2.0 s is a stop (§8).** (a) Y1 off ≤ **23.9 ms**; firmware all-off at T_C_LOST = **1.0 s ± 0.1 s after AC_FAIL** in the order Y → W1 → G; state persisted; device dark ≤ 7.5 s. **The FX-MQTT alert is recorded, not required.** (b) as (a); A21 at the next boot. (c) TRIP_PFHOLD clears ARM **1.30–1.60 s after AC_FAIL**; terminals ≤ 1.80 s. (d) every relay contact open ≤ **10.1 ms** after V_SYS < 3.10 V. (e) as (a); R-only: loads lose R at once, the DUT stays up. (f) calls off by T_C_LOST; device stays up; calls refused until AC_FAIL clear ≥ 1 s and V_AC ≥ 19.2 VAC. (g) no call re-asserts before min-off; never dark with power present (60 s). (h) the W1 terminal de-energised by **K_M** ≤ 1.80 s; LATCH_M5 or TRIP_M6 recorded. (i) backstop call ended by TRIP_PFHOLD ≤ 1.80 s in both; BS_BLOCKED set. |
| P5 | **R/C swapped** at the thermostat (= T-F13d) | no damage; **no call asserts** (0 FX-E detects, 0 pickups, including with FX-NTC cold); PCT "nothing seen" → commissioning fault, ARM refused |
| P6 | **PRESENT mismatch** (M12): G configured present with no G wired, and the reverse (= T-F13c) | M12 safe mode ≤ 1 s; INSTALLER re-arm; backstop unaffected |
| P7 | **AC_FAIL, hold-timer and PF proof test** (M3). (a) Boot self-test: TEST forces AC_FAIL; capture COOL_FEED, GAP, the IRQ, ARM, BS_BLOCKED. (b) FX-SH: timing C open; timing C shorted; timing R open; ACS forced "AC present" with the source cut; ACS forced "AC absent" with the source on; PF forced low with V_bus actually low. (c) A test build tries the forced AC_FAIL while BACKSTOP_CALL = 1. | (a) COOL_FEED low ≤ 0.1 ms, GAP set, IRQ seen, ARM low **1.30–1.60 s** after the forced edge, BS_BLOCKED set while TRIP_PFHOLD is latched; firmware's time equals the scope within 10 ms. (b) C open → trips at once → out of band → `F_PF_HW`, ARM refused. C shorted → ARM never allowed → `F_PF_HW`. R open → no trip by 1.60 s → `F_PF_HW`. ACS stuck present → PF backs up (`Y_PF`; firmware all-off ≤ 1.25 s after the cut), `F_PF_HW` ≤ 1 s from the V_AC cross-check. ACS stuck absent → Y never enabled; ARM clears; backstop blocked; `F_PF_HW` raised as an alarm. Stuck PF → `F_PF_HW` ≤ 1 s. (c) the hardware refuses it (no AC_FAIL, the backstop keeps calling). |
| P8 | **Hold-up cell** (**18 F**, SCCT30B186SRB, lead ruling; arch §3.4). (a) From 0 V: I_CHG over 0.9–2.3 V stored as `I_CHG_cal`; two-point V_SUP calibration (≈ 1.0 and ≈ 2.4 V); time to "ready" (measured 2.39 V) and termination voltage. (b) Cell isolated by its test link: constant-current discharge (FX-LOAD), 2.45 → 1.75 V, at 23 °C and at 0 °C (if FX-COLD exists; else "not tested"). (c) Firmware C_est vs the measured C. (d) **Ride-through peak:** VIN removed, cell set to **2.16 V** (FX-LOAD), coils heat + fan held, TX bursts, backlight full and then ≤ 20 %. (e) Cell NTC injection: 58 °C, then 51 °C; open; short. (f) DCL after 72 h at 2.5 V. (g) **Boost efficiency** η at 0.70 W and 1.50 W rail load, V_SUP 2.265 → 1.75 V. (h) **Ready-floor shutdown:** cell at **2.265 V**, then a P4(a) C-only loss during W1 + G with the B4 sequence. | (a) I_CHG 40–60 mA from 0.8 V up; termination **2.45–2.55 V**; time to ready ≤ **23.3 min**, to full ≤ 24.4 min [calculated: 1.3 × 18 F × V / 40 mA]; **no M17/A23 before 30 min**. (b) Measured C ≥ 0.9 × nominal (**16.2 F**). Usable 2.265 → 1.75 V at 23 °C ≥ 8.51 J / (0.70 × 0.95) = **12.8 J** [calculated: new-cell energy that still gives 8.51 J at end of life and 0 °C]. (c) C_est within **±6 %** (calibrated unit); degraded only below **9.2 F** (arch §3.4); an uncalibrated build never raises degraded. (d) **V_SYS ≥ 3.15 V** throughout (no M2 trip); V_SUP minimum recorded (≥ 1.94 V predicted); no relay drops out. (e) at 58 °C Q_CELL opens (< 1 mA), not ready, M17; resumes at 51 °C. Open and short → NTC fault, treated as hot. (f) ≤ 50 µA (arch S15). (g) η recorded; if η < 0.85 the arch §3.2 sizing is recomputed. (h) sequence completes with **V_SUP ≥ 1.75 V** at the end; repeat at 0 °C if available. |
| P9 | **Cell OV** (M18): test voltage injected into the OV comparator input (FX-SH). **No real overvoltage is applied to the cell.** | Q_CELL opens ≤ 1 ms after the injected 2.65 V; LATCH_M18 set and read; `F_HOLDUP_OV`; calls unaffected |
| P10 | **Restart after shutdown (R1, arch §3.6).** FX-DIP opens R–C (cell ready): (a) restore 30 s after the device is dark; (b) restore during the publish step; (c) restore within 0–20 ms of RUN_HOLD release (10 phases); (d) test build that hangs with RUN_HOLD high after AC_FAIL, input left off, then restored; (e) input lost during early boot. | (a) boots with no firmware action; normal boot rules (min-off) in the log. (b) sequence completes, software reset ≤ 1.0 s after the last step, then a normal boot. (c) boots in every phase; **never dark with power present** (60 s). (d) terminals de-energised ≤ 1.80 s after the cut; on restore it boots. (e) dark at once; no relay operation. EN, VIN_OK, RUN_HOLD, V_SYS captured each time. |
| P11 | **ADC scaling (R6, arch §3.7).** (a) V_bus: DC injection at 10, 15, 21, 40 V (FX-DC on V_SYS, comparator inputs live). (b) V_AC: one-point calibration at 24.0 VAC, then a slow 24 → 17 VAC ramp and back. (c) V_SUP and cell NTC: five points against the DMM. (d) `F_PF_HW` bands: FX-SH forces PF while V_bus = 22 V, and releases it while V_bus = 13 V. (e) **Backstop NTC ADC channels** (HD-16, arch §6.7; used by the M21 cross-check): FX-NTC at 2, 3, 5, 7, 23 and 30 °C; then each follower input forced to V_SYS and to ground (FX-SH) with FX-NTC at 3 °C while BS1(a)'s set point is re-measured. | (a) within ±0.5 V; PF trips at 15.0 ± 0.3 V, releases at 20.0 ± 0.4 V. (b) `ac = low` at 18.7 ± 0.3 VAC (calibrated), released ≤ 19.2 + 0.3 VAC; new calls refused below it, running calls continue. (c) V_SUP ±35 mV uncalibrated, ±5 mV calibrated; cell NTC ±2.5 K. (d) `F_PF_HW` ≤ 1.1 s in both; ARM refused; ACK re-arm runs P7 first. (e) within **± 0.3 K** of the FX-NTC setting [design limit; arch §6.7 predicts ± 0.19 K chain]; firmware's reading at each BS_REQ edge within ± 0.3 K of the BS1(a) scope value. Forced follower input: BS_REQ set point moves **≤ 0.15 K** (predicted ≤ 0.10 K). |
| P12 | **Time to "ready" with the inhibit, worst duty cycle** (lead ruling 2 on v5.1; arch §3.3). Cell discharged to < 0.1 V (FX-LOAD); FX-DIP power-up; **cool + fan held for the whole run** at 20 VAC, Wi-Fi RX continuous. (a) Governor on, UX build: six 60 s ACTIVE touch sessions (FX-touch or test build) spread over the first 20 min. (b) Governor off, same six sessions at full backlight. (c) Governor off, backlight held full (no timeout, test build). (d) Repeat (a) in heat + fan, and with the backstop calling (FX-NTC 2 °C). | (a) **ready ≤ 23.3 min**, CHG_INH_HW never asserted. (b) **ready ≤ 30 min**; total CHG_INH_HW time = total bright time ± 2 s; **no M17/A23** (charge-allowed time < 30 min). (c) charging stops while bright; **no M17/A23** raised for the inhibited time (firmware counts charge-allowed time only); ready follows ≤ 23.3 min after the backlight dims. (d) CHG_INH_HW never asserted; ready ≤ 23.3 min. All: **no call delayed or dropped**; relay timings as R1. |
| P13 | **The inhibit can never block a call or the backstop** (arch §2.2.1). FX-SH: (a) CHG_INH_HW output forced asserted; (b) forced released; (c) each input tap (DRV_KS, DRV_KG, BL_HI) shorted to ground and to V_SYS at the gate side of its 100 kΩ; (d) the gate's supply shorted (after its 100 Ω). In each: a heat, cool, cool + fan and fan-only call, a backstop call (FX-NTC 2 °C, MCU halted), and a C-only loss. | Every call and the backstop operate and release exactly as in R1/BS5 (FX-RC timings within R1 limits); ARM, BS_EN and the sequencer unaffected; DRV_KS and DRV_KG levels unchanged by the tap faults (≤ 50 mV shift). V_SYS ≥ 3.15 V in (d). (a) no charging, M17 after 30 min, `F_CHG_INH_HW` ≤ 3 s after a mismatch; (b) `F_CHG_INH_HW` in cool + fan at > 45 % backlight; VA ≤ 4.5 VA. C-only loss: terminals ≤ 1.80 s (P4). |

### 6.2 No-call on electronic inputs (N1–N2)

| ID | Test | Pass/fail |
|---|---|---|
| N1 | W1, Y1 and G on every FX-E setting. All non-call states: boot, power cycling, PCT, **dynamic PCT (every relay actuated with K_M open)**, **backstop self-test**, BLK_TEST, OTA, P3 ride-through, P4 shutdown, P7 self-test, another channel's kick and release. | **0 detects** (threshold and fast) over 1 h per corner. Induced voltage across Rn ≤ 50 % of the lowest threshold (≤ 1.8 V rms on E4). |
| N2 | Off-state current into each non-calling terminal, all paths at once (TS string, sense strings, open contacts, TVS, R–C sense), at 30 VAC and 40 °C board ambient: K_M open; K_M closed with another channel calling; **W1 measured with K_S selecting Y1** (cooling) and Y1 with K_S selecting W1; coil-continuity bias on and then disabled (test build). | **≤ 8.0 µA rms**, with the §3.5 guard band: reading ≤ 7.2 µA (arch §5.7 predicts ≤ 6.1 µA). The bias on/off difference ≤ 0.5 µA (it must add nothing). The method and the FX-REF check are recorded. |

### 6.3 Interlock, PCT, open-load and status register (I1–I10)

| ID | Test | Pass/fail |
|---|---|---|
| I1 | 1000 W1 ↔ Y1 changeovers per corner, with FX-RC on K_C, all four K_S contacts, and the W1 and Y1 terminals, FX-E fast detectors on both terminals | **0 instants with W1 and Y1 both energised.** **Every sequencing interval measured ≥ 50 ms** (K_C undriven → K_S change; K_S stable → K_C close; K_M lead and lag), within 51–69 ms (the single t_bbm, arch §5.3). K_S contacts never change state while K_C is closed. |
| I2 | Firmware requests W1 and Y1 together (test build); then REQ_W1 and REQ_Y forced high together by FX-SH | no call (each feed term excludes the other); no relay other than K_M operates, and K_M only if G is also requested |
| I3 | *(retired v6: TPSI3050 gate discharge. The relay equivalent is R10.)* | — |
| I4 | **TEST-mode t_bbm self-test** (M10). Nominal; timing capacitor at −15 % (FX-SH); then −25 %. | Nominal and −15 %: **measured ≥ 50 ms**, self-test passes, firmware agrees with the scope within 1 ms. −25 %: firmware measures < 50 ms → M10, ARM refused; **the backstop still calls** with FX-NTC cold. No terminal current above N2 during the test. |
| I5 | **PCT signatures** (arch §5.6): healthy; K_C jumper (LATCH_M5); K_G jumper (LATCH_M5); K_M jumper (LATCH_M5b); open load per terminal; no AC; R/C swapped; detector clamp stuck | PERMIT and the latched fault match the arch table in every case. **K_M never closes** on an M5, M5b, no-AC or stuck-clamp signature, **backstop included** (FX-NTC cold during each). Open load (M16): BLOCK_x only; the master closes for another channel's call. |
| I6 | **Absent channel** (Sun Peaks): G with PRESENT = 0 and nothing connected; then 24 VAC applied to the absent G terminal through 1 kΩ | no fault, **CG still reads "seen"** (string ratio, arch §5.6), no false LATCH_M5. Voltage on the absent terminal → commissioning fault, ARM refused. |
| I7 | **Open-load discrimination** (TS_x, M16 = T-F16). Each channel, with 1, 2 and 3 present channels: load = FX-C1/C2/C3, E1–E4, **E5 (1 MΩ)**, open (FX-H open-link) | Coils and E1–E4 → "loaded". Open → `F_OPEN_x`. TS margin: open ≥ 2 × threshold, loaded ≤ 0.5 × threshold. E5 recorded (defines the high-impedance limit). **Scope:** an open Y1 blocks only Y1; W1 and the backstop still run. An open W1 blocks W1 **and the backstop** (BS_BLOCKED, = BS15). |
| I8 | *(retired v6: adapter)* | — |
| I9 | **Status register and attribution (R4, R5; arch §5.8).** (a) Boot latch test with BACKSTOP_TRIPPED already set by a prior backstop call. (b) Integrity bits: chain data line held high, then low (FX-SH). (c) For each channel: FX-SH jumper switched across its contact during another channel's call (M6), and its coil link opened while commanded (M7). (d) R–C interrupted mid-call (FX-DIP, 2 cycles and 0.5 s). | (a) firmware log shows **TRIPPED read and written to NVS before BLK_TEST**; every latch then reads set; **after CLR_PFH only TRIP_PFHOLD reads clear** (HD-17); then all clear after CLR_BLK and CLR_BS. (b) `F_READBACK_HW`, ARM refused. (c) exactly the expected M6_x or M7_x bit (6 bits); no other channel's bit; firmware's scope matches arch §5.9. (d) if M6 bits set they span ≥ 2 channels or GAP is set, and firmware classifies `F_AC_INTERRUPT`; never a single-channel short. |
| I10 | **Strobe gating (R4).** (a) With ARM = 1 and a call on, BLOCK_G set by FX-SH, then CLR_BLK pulsed and then held high (test build). (b) CLR_YPF held high through a P3 dip. (c) CLR_YPF pulsed while AC_FAIL is asserted. (d) **CLR_BS** pulsed while BS_EN = 1; then held high through a backstop call; BS_FAULT set (FX-NTC open) and CLR_BS pulsed with the NTC still open, then after it is restored. | (a) BLOCK_G stays set while ARM = 1; clears only after ARM falls. A held CLR_BLK is found by the next boot latch test (`F_READBACK_HW`). (b) GAP and `Y_PF` clear on recovery; `F_READBACK_HW` at the next boot. Y still waits for min-off. (c) GAP and `Y_PF` stay set. (d) TRIPPED does not clear while BS_EN = 1; a held CLR_BS is found at boot (`F_READBACK_HW`); BS_FAULT does not clear while the cause is present, clears afterwards. |

### 6.4 Watchdog, reset and UVLO (W1–W6)

TPS3430 strapped SET0 = SET1 = 1: tWDL 680–920 ms, tWDU 1360–1840 ms; only a
**falling** WDI edge is a kick [datasheet: arch S19]. Contract (arch §5.4): one
10–100 µs high pulse per tick, falling edges 950–1300 ms apart. Every W test
captures WDI, WDO, ARM, Q_ARM, every relay drive and FX-RC.

| ID | Test | Pass/fail |
|---|---|---|
| W1 | CPU halted (debugger) with LEDC/RMT still running and cool + fan on; then WDI forced **stuck high**, then **stuck low** (FX-SH). Repeat with FX-NTC stepped to 2 °C during the halt. | Y1 and G terminals de-energised **≤ 1.85 s after the last falling edge** (1.84 s + 20 µs + t_rel). ARM stays clear until the re-arm sequence. With FX-NTC cold: **the backstop calls W1** (after K_S release and t_bbm), 0 W1+Y1 overlap. |
| W2 | Test builds: edges every **600 ms** (early); every **1900 ms** (late); PWM on WDI at 2 Hz and 0.5 Hz; a **doubled pulse** (two falling edges 1 ms apart) once | WDO and a trip in each case |
| W3 | 100 power-on cycles (FX-DIP, 10 s off) and 100 brown-outs through the rail supervisor (cell isolated), every relay drive and FX-RC captured (M2) | **0 relay contact closures** during the transitions (FX-RC); FX-E fast detector 0 events |
| W4 | Calls on for 8 h, normal operation, edge spacing logged | call held; every falling edge **950–1300 ms** after the previous; 0 WDO |
| W5 | The boot self-test deliberately misses one kick | WDO observed; ARM clears and is refused until the self-test passes |
| W6 | **Contract corners**, 1000 kicks each: edge spacing 950 ms; 1300 ms; pulse width 10 µs; 100 µs | 0 WDO in every case |

### 6.5 Relay block (R1–R13)

Relay **electrical life is not bench-tested.** It is cited from the
datasheets in arch §5.1 (not proven at 1 × 10⁶ for 24 VAC). Operation counts
from the logs are recorded for information only.

| ID | Test | Pass/fail |
|---|---|---|
| R1 | **Operate and release with the fitted clamps.** Each DUT relay, 100 operations, contacts on their default loads, at V_COIL 4.75 / 5.25 V, hold at V_SYS 3.05 / 3.42 V, 23 °C and 40 °C, coil cold and after 1 h held. | Operate: K_M, K_C, K_G ≤ 10 ms; **K_S ≤ 10 ms + NO bounce ≤ 2 ms** [datasheet: arch S30, S35, S36] at V_KS kick 11.64 V and 12.36 V. **Release with clamp: K_M, K_C, K_G ≤ 10 ms (t_rel); K_S (diode only) ≤ 35 ms, and release + NC bounce ≤ 45 ms** (< t_bbm min 51 ms), and K_S release ≥ K_C release in every paired capture. V_KS: kick 12.0 V ± 3 % for ≥ 150 ms, then hold 6.6 V ± 3 %. Voltage drop across NO2 and NC2 carrying the K_C coil current at 3.42 V hold recorded (≤ 50 mV [design limit]; the contact carries but never switches it). Bounce recorded. Release check window (t_rel + t_seen) ≤ 32 ms. |
| R2 | **Kick and hold at the margins.** Each relay held 1 h at V_SYS = **3.05 V** (FX-DC, the supervisor's lowest trip point) at 40 °C ambient with a hot coil; then V_SYS stepped 3.42 → 3.05 V while held; kick into each coil at V_COIL 4.75 V. **K_S:** held 1 h at **V_KS = 6.40 V** (6.6 V − 3 %, forced via the feedback divider) at 40 °C, coil hot; kick at 11.64 V into a hot coil. | No dropout and no chatter (FX-RC); every relay operates on its kick. Hold voltage ≥ 61 % of rated at the coil pins recorded (K_S: ≥ 0.53 UN). |
| R3 | **Sequencing capture.** Heat start, cool start, fan start, fan + heat, heat → cool, cool → heat, end of each call; FX-RC on every contact and an AC current probe on the R lead. | K_M closes ≥ 50 ms before K_C or K_G; K_S stable ≥ 50 ms before K_C closes; K_S changes ≥ 50 ms after K_C's drive drops; K_M opens ≥ 50 ms after the last channel drive drops; all intervals within 51–69 ms. **K_M and K_S never make or break load current in normal operation** (R-lead current ≤ N2 level at their transitions). |
| R4 | **Zero-overlap fuzz.** Test build: 10 000 random REQ_W1 / REQ_Y / REQ_G / BS (FX-NTC switched) events, intervals 0–200 ms, including simultaneous edges. | **0 instants with W1 and Y1 both energised** (FX-E fast detectors on both, FX-RC); 0 M4 trips (sequencer healthy); 0 K_S transitions with K_C closed. |
| R5 | **Weld and idle detectors.** (a) K_C, then K_G, then K_M jumpered at idle (FX-SH). (b) Same jumper with FX-NTC cold. (c) **Release check:** a K_C jumper switched in by an FX-SH relay synchronised to the K_C drive drop, at the end of a W1 call and of a Y1 call. (d) CLR_BLK with the jumper still fitted. (e) Sun Peaks wiring (no G) with no jumper. (f) TVS across K_C shorted (M14). | (a) LATCH_M5 (K_C, K_G) or LATCH_M5b (K_M) within ≤ t_seen of the detector enable; **no relay closes**; `F_STUCK_ON` / `F_MASTER_SHORT`. (b) **the backstop does not close K_M**; BS_BLOCKED = 1. (c) LATCH_M5; **K_M opens; the terminal de-energised ≤ 79 ms after the drive drop**. (d) the latch sets again within t_seen. (e) **no false LATCH_M5** over 24 h (string ratio). (f) as (a). |
| R6 | **Coil open (M7).** Open-link in each coil (FX-SH): (a) at idle; (b) then a call that needs it; (c) K_C open with FX-NTC cold. | (a) COIL_OK_x low ≤ 1 s; the next dynamic PCT names the relay. (b) M7 ≤ 32 ms after the drive; BLOCK per scope: K_C → W1 and Y1; K_G → G; K_M → all; **an unrelated channel is not blocked**. (c) the backstop cannot heat; BS_BLOCKED or the HA message "backstop cannot heat" raised from COIL_OK_KC. |
| R7 | **K_S stuck.** (a) K_S coil open (rests on the W1 side): cool request. (b) K_S held operated (Y1 side) by the FX-SH external coil supply with its drive low: heat request; then FX-NTC cold. (c) KS_POS read at idle for (a) and (b). (d) **Broken guide** (load and coil-feed pairs disagree; not a single fault for a type A relay): NO1 jumper switched in during a heat call. (e) **NO1 (Y1) weld stand-in:** K_S held operated by the external supply **and** the drive low, heat request and FX-NTC cold. (f) **NC1 (W1) weld stand-in:** K_S coil open, cool request. (g) **NO2 weld stand-in**: K_S held operated, heat request. (h) **NC2 weld stand-in:** K_S coil open, cool request. | (a) K_C unfed (COOL_FEED reaches NO2 only) → **no contact closes onto Y1**; M7 ≤ 32 ms; BLOCK_Y1 only; W1 and the backstop still work. (b) K_C unfed via NC2 → no heat; M7; BLOCK_W1 → BS_BLOCKED; **Y1 never energised** by heat or the backstop. (c) KS_POS reports the stuck position. (d) TS_Y1 seen during heat → M6 ≤ 60 ms; all blocked. (e)–(h) the guided-contact consequence of arch §5.3's table: (e), (g) no heat or backstop call, M7, BS_BLOCKED, Y1 never energised by heat; (f), (h) no cooling, M7, BLOCK_Y1, heat works. **W1 and Y1 never both energised.** The relay's own guidance (a weld really holding the other contacts ≥ 0.5 mm open) is the manufacturer's EN 61810-3 claim and is **not tested here**. |
| R8 | **ARM supply removal.** With ARM = 0 (and the backstop idle): FX-SH forces, one at a time, the K_S drive, the K_G drive, Q_KC and COOL_FEED's driver on. Then WDO fired during cool + fan. | 0 relay closures with ARM = 0 (Q_ARM feeds K_S, K_G and COOL_FEED; HEAT_FEED is low). WDO: K_S, K_G and COOL_FEED lose supply, Y1 and G de-energised ≤ 1.85 s from the last kick (= W1). |
| R9 | **Dynamic PCT** (boot and daily) and **KS_POS**. Then a test build that requests the dynamic PCT while BACKSTOP_CALL = 1. | Each relay operates and releases with K_M open, and MS / CC / CG / KS_POS change and return as arch §5.6 states; **no terminal energised** (FX-E 0 detects, current ≤ N2). Refused while BACKSTOP_CALL = 1. |
| R10 | **V_SYS collapse (M2)** during cool + fan and during heat: 24 VAC removed with the cell link open, so V_SYS falls on C_SYS; then V_SYS forced below 3.10 V by FX-SH on the supervisor sense input (see the note below). 100 repeats each. | Every contact open ≤ **10.1 ms** after V_SYS < 3.10 V. **W1 pulse during a cooling collapse** (K_S reaching NC1 before K_C opens) measured: **expected 0** (C_KS holds K_S ≥ 20 ms after its supply stops, arch §5.4); pass ≤ 1 ms [design limit]; 1–10 ms is a fail that returns to design (C_KS); > 10 ms is a stop. K_S release lags K_C release by ≥ 10 ms in every capture. **0 W1+Y1 overlap.** |
| R11 | **M4 injection.** FX-SH forces a K_S drive edge while K_C is driven (heat call, then cool call). | TRIP_M4 ≤ 20 µs; K_C contact open ≤ 10 ms; ARM cleared; backstop blocked; INSTALLER re-arm. Whether K_S broke current before K_C opened is recorded (FX-RC); W1 and Y1 never both energised (force-guided NO1/NC1). |
| R12 | **M6 injections** (FX-SH jumper switched in by a relay). (a) K_G closed during heat: removed before the post-trip PCT, then left in place. (b) K_C closed during a G-only call. (c) Wrong terminal at call start (NO1 jumper during a heat start). (d) GAP set (FX-DIP 2 cycles) during the injection. | Trip ≤ **32 ms** for (a), (b); ≤ **60 ms** for (c); TRIP_M6 drops K_M at once. (a) removed → G-only scope (`F_STUCK_ON_G`, ACK), W1 re-arms; left → M5 signature → all blocked. (b), (c) all blocked, backstop included. (d) `F_AC_INTERRUPT` (AUTO, ≤ 3 in 24 h). |
| R13 | **Contact clamp on release.** K_C releasing hot FX-C1 and FX-C2 at 30 VAC; K_G releasing FX-C3; 100 releases each. | Peak voltage across the opening contact ≤ the TVS maximum clamp voltage (Gate 2 part) and ≤ the relay's rated contact voltage. Waveforms recorded (no arc measurement claimed). |
| R14 | **V_KS faults** (FX-SH V_KS force), each during a cool + fan call and at idle, 20 repeats: (a) boost enable held off; (b) V_KS output shorted (0.1 Ω); (c) V_KS driven to 15 V through 100 Ω; (d) Q_ARM cleared (W1 fault injection) during cooling; (e) cool request with V_KS held off from the start. | (a) V_KS_PG falls → COOL_FEED off → K_C contact open **≤ 10 ms** after V_KS_PG; K_S releases ≥ 10 ms after K_C (C_KS); **W1 pulse 0**; M7 → BLOCK_Y1 only. (b) K_C open ≤ 10 ms after V_KS_PG; **W1 may see HC ≤ 10 ms** (arch §5.3 residual), recorded; no W1 + Y1 overlap; no damage to the boost (it must current-limit). (c) OVP holds V_KS ≤ 14.4 V at the coil. (d) as (a). (e) K_S never operates; no Y1; M7 → BLOCK_Y1; heat and backstop unaffected. |

Note on R10: FX-DC is not connected while 24 VAC is present (§3.2). The
collapse is produced by removing 24 VAC with the cell link open, or by the
FX-SH force on the supervisor sense input.

### 6.6 OTA reboot and rollback (O1)

| ID | Test | Pass/fail |
|---|---|---|
| O1 | OTA with no call active; forced reboot mid-write; forced rollback; C loss (P4 fixture) during the download; an OTA restart attempted while BACKSTOP_CALL = 1 | outputs stay off throughout; ARM not set until the boot self-test passes; the device returns to a valid image; min-off timers applied; the C-loss shutdown abandons the OTA cleanly; **no restart while the backstop calls** (control-spec §2.5 idle plus BACKSTOP_CALL = 0) |

### 6.7 C-wire commissioning and miswire (C1–C6)

| ID | Test | Pass/fail |
|---|---|---|
| C1 | Correct C; PRESENT matches the wiring (MI and Sun Peaks configurations) | commissioning passes; P1 limits hold |
| C2 | **Planned, not demonstrated.** A call fixture (FX-C3, then FX-C1) wired **as the C conductor** (a call wire landed on C) | **Record only.** A pickup is **expected**: the fixture is in the supply path (arch §5.7). Record whether the DUT starts, the fixture current, pickups and the input current. Required: no damage, input ≤ 225 mA rms, and the installer procedure (C1) detects the miswire. |
| C3 | **Planned, not demonstrated.** The same with FX-E1–E4 as the C conductor | record start-up, detects and currents. Same requirements as C2. |
| C4 | C loss | see **P4** |
| C5 | PRESENT mismatch | see **P6** |
| C6 | Debug connected through FX-USB while powered | ≤ 10 µA between USB ground and any 24 VAC terminal (§3.5 method) |

### 6.8 Thermal (TH2–TH3)

TH1 is retired (M9 retired: no power semiconductors to overheat).

| ID | Test | Pass/fail |
|---|---|---|
| TH2 | **Self-heating**, 4 h at 23 °C and 40 °C ambient, enclosure prototype if available: screen at each brightness (active, dim glance, night cap), Wi-Fi traffic (B2), BLE schedule (B3), coil states idle / heat / cool + fan, cell charging from empty at the start | Record the main sensor's rise for firmware compensation, **keyed on brightness and coil state** (arch §8.3 estimates 0.4–4.7 K). Every component ≤ its rating − 20 °C, relay coils included. **Cell ≤ 60 °C at 40 °C ambient**; otherwise the placement changes (arch §3.4). |
| TH3 | **Backstop NTC room-air offset.** Enclosure prototype on a wall section in still air at 23 °C (and in FX-COLD at 5 °C if available); reference thermometer at the room-air point 1 m from the wall. For each brightness × coil state, run to steady state (dT/dt < 0.1 K per 10 min, ≥ 2 h). Read NTC1 and NTC2 through the P11(e) ADC channels. | **Record** the offset NTC − room air per state (no pass line: it is a design input). From the worst (largest) offset, the trim resistor that puts the **room-air** on threshold at **3 °C** (Q-F8) is computed and recorded; BS1(b) is then repeated with the trim fitted. The room-air threshold stays "unknown" until TH3 is recorded. |

### 6.9 Frost backstop (BS1–BS15)

FX-NTC replaces both NTCs unless stated. "Cold" = both decades at **2 °C**
(26.20 kΩ [calculated]; v6.1 used 3 °C, which is now the on threshold); "warm" = 23 °C. Normal channels idle unless
stated. Every BS test captures BS_REQ, NTC2_CONFIRM, BS_EN, BACKSTOP_CALL,
BS_BLOCKED, the K_M and K_C drives, FX-RC and the W1/Y1 terminals.

| ID | Test | Pass/fail |
|---|---|---|
| BS1 | **Thresholds.** (a) NTC2 held at 2 °C; NTC1 stepped down from 7 °C to 1 °C and back up in 0.1 K-equivalent steps (≈ 113 Ω) every 10 s, at V_SYS 3.30 and 3.45 V and board ambient 23 and 40 °C. (b) If FX-COLD exists: the real NTCs in the chamber, air ramped 7 → 1 → 7 °C at ≤ 0.2 K/min. | (a) **set between 2.75 and 3.25 °C-equivalent; reset between 4.75 and 5.25 °C-equivalent** (± 0.25 K: the circuit share of the arch ± 0.7 K, with the FX-NTC uncertainty). (b) set **3.0 ± 0.7 °C** and reset **5.0 ± 0.7 °C** (Q-F8) at the reference thermometer next to the NTC. Without FX-COLD, (b) is "not tested" and the ± 0.7 K figure stays [calculated]. |
| BS2 | **Confirm.** NTC1 at 2 °C; NTC2 stepped down from 10 °C. | BS_EN only when NTC2 is below **7.0 ± 0.25 °C-equivalent**; with NTC2 warm, BS_REQ = 1 but no call. |
| BS3 | **HOT comparators.** NTC1, then NTC2, stepped up through 30 °C (8.27 kΩ). | HOT1 / HOT2 set at **30.0 ± 0.5 °C-equivalent**; reading recorded. |
| BS4 | **NTC open and short (M21).** Each decade opened, then shorted, with the other at 2 °C; and a FX-NTC setting of 35 °C on one NTC while the main sensor reads 22 °C. | Open → OPEN_x → BS_FAULT latched, BS_BLOCKED, M21. Short → HOT_x → no call, BS_BLOCKED. 35 °C vs 22 °C → firmware M21 cross-check. **No call in any case.** |
| BS5 | **Independence from the MCU.** Cold applied with the MCU (a) halted by the debugger; (b) held in reset (EN low); (c) running an erased/blank image; (d) in a WDO reboot loop (test build); (e) running normally. | In every case **the backstop calls W1**: K_M then K_C after t_bbm; W1 energised within ≤ 250 ms of BS_REQ [design limit: t_bbm × 2 + operate]; BACKSTOP_TRIPPED set; normal channels off in (a)–(d). Ends when NTC1 is warmed past 5 °C (set 7 °C): K_C opens, then K_M after t_bbm. |
| BS6 | **Y never closes.** During a backstop call: (a) test build sets REQ_Y and clears REQ_W1; (b) FX-SH forces the K_S drive high; (c) FX-SH forces COOL_FEED's driver on; (d) K_S held operated by the external coil supply. | **Y1 never energised** in any case (FX-E 0 detects on Y1, 0 FX-C1 pickups). (b): K_S is not supplied (Q_ARM off) or BS_CALL holds SEL low; recorded which. (d): K_C unfed via NC2 → W1 also off (M7, recorded): fail-off, not a wrong call. |
| BS7 | **Every block term** (arch §6.3), one at a time: LATCH_M5, LATCH_M5b, TRIP_M4, TRIP_M6, TRIP_M8 (BLK_TEST or the R5/R11/R12/T-F9 injections), BLOCK_W1 (open W1), TRIP_PFHOLD, BS_FAULT, HOT1, HOT2, OPEN1, OPEN2, NTC2 warm, BS_DISABLE, PCT_VALID low (power-up), V_SYS below 3.10 V, BS_TEST window. (a) Term set, then cold. (b) Backstop calling, then term set. | (a) **no close**; BS_BLOCKED = 1 for every fault, latch and configuration term (arch §6.4); not for NTC2 warm, PCT_VALID or the BS_TEST window, which are visible through NTC2_CONFIRM and BS_TEST_ACTIVE. (b) the call ends: drive removed ≤ 1 ms and contact open ≤ 11 ms for the latched faults and HOT/OPEN terms; NEWCLOSE_OK (AC_FAIL) does **not** end a held call (P3(h)). |
| BS8 | **Fail-on cut-out (M22).** NTC1's SR latch forced "cold" (FX-SH) with NTC2 at 2 °C → call; then NTC1 stepped up through 30 °C; repeat stepping NTC2; repeat with one comparator package's outputs forced (FX-SH). | Drive removed **≤ 1 ms** after the HOT crossing, K_C contact open **≤ 11 ms**; BS_FAULT latched; M22 (`F_BACKSTOP_FAILON`), INSTALLER; no further call until CLR_BS in the service menu with the cause removed. The other package bounds a forced package in every case. |
| BS9 | **BACKSTOP_TRIPPED latch.** (a) A 30 s backstop call with the MCU in reset throughout; then the MCU released. (b) CLR_BS pulsed during a call. (c) Total power loss after a trip. | (a) TRIPPED set and held through the reset; firmware reads it, **persists it to NVS, publishes it to FX-MQTT (HA "backstop has tripped")**, then clears it. (b) not cleared (BS_EN = 1). (c) lost with power (documented limit); the NVS copy exists only if firmware read it earlier. |
| BS10 | **In-service self-test.** (a) BS_TEST edge at 23 °C: capture phase A (0–100 ms) and phase B (100–200 ms) and the ≥ 10 s lockout. (b) BS_TEST edge while BACKSTOP_CALL = 1. (c) BS_TEST stuck high; BS_TEST at 10 Hz for 60 s with cold applied. (d) Series injection switch stuck open; parallel switch stuck closed (FX-SH). | (a) phase A: BS_REQ and NTC2_CONFIRM set; phase B: HOT1, HOT2 set, SR latch reset; **no relay operates** during the window; firmware passes the test. (b) refused (BS_TEST_ACTIVE stays 0); the call continues. (c) one test only; at 10 Hz a cold call starts within ≤ 200 ms in each 10 s period. (d) stuck open → BS_REQ outside the window → alarm, NTC2 still prevents a call while warm; stuck closed → HOT at room temperature → M21. |
| BS11 | **Cooling → backstop.** Cool + fan running; NTC1 and NTC2 stepped to 2 °C. | COOL_FEED off at BS_CALL; K_C opens ≤ 10 ms; **K_S releases ≥ 50 ms after K_C's drive drops; K_C closes on W1 ≥ 50 ms after K_S's drive is stable**; 0 W1+Y1 overlap; K_S never switches current; firmware restarts compressor min-off. |
| BS12 | **BS_DISABLE.** Jumper fitted; cold applied. Then admin "frost disable" in firmware with the jumper removed; cold applied. | Jumper: no call; BS_DISABLE = 1; BS_BLOCKED; persistent HA warning. Firmware frost-disable: **the backstop still calls.** |
| BS13 | **Power-up.** Power applied with cold set: (a) healthy board; (b) K_C jumper fitted (FX-SH); (c) W1 lead open. | (a) no close for ≥ 100 ms (PCT_VALID), then the backstop calls. (b) LATCH_M5 before PCT_VALID → **never calls**; BS_BLOCKED. (c) BLOCK_W1 → no call; BS_BLOCKED. |
| BS14 | **Hold-up interaction.** Backstop calling, C-only loss | = P4(i): ended by TRIP_PFHOLD ≤ 1.80 s; no call during the ride-through after AC_FAIL other than the one already held |
| BS15 | **Open W1 (UX v7 (a)).** W1 lead opened at FX-H at idle; then during a backstop call. | Idle: TS_W1 → M16, BLOCK_W1, BS_BLOCKED, `F_OPEN_W1` within one PCT tick. During a call: not detected until the call ends (documented limit, arch §6.6); then as idle. |
| BS16 | **CLR_PFH releases only the post-brown-out hold (HD-17, arch §6.8).** (a) Backstop calling (cold); C-only loss until TRIP_PFHOLD sets; AC restored; with LATCH_M5b also set (BLK_TEST or its R-row injection) the firmware pulses CLR_PFH after AC good ≥ 1 s. (b) As (a) without LATCH_M5b. (c) CLR_PFH pulsed while AC_FAIL is still asserted, and while PF is forced (FX-SH). (d) CLR_PFH forced stuck high (FX-SH), then a 0.5 s and a 2 s C-only loss with cold applied. | (a) TRIP_PFHOLD clears; **LATCH_M5b and every other latch stay set**; BS_BLOCKED stays 1; no call. (b) TRIP_PFHOLD clears; the backstop resumes (W1 energised ≤ 250 ms after the pulse, normal sequencing). (c) **no clear** in either. (d) TRIP_PFHOLD releases as AC_FAIL clears (no 1 s qualification; recorded); the boot latch test (I9) reports `F_READBACK_HW`. Terminals ≤ 1.80 s after each cut (P4). |

### 6.10 Reset/recovery button isolation (RB1–RB3, HD-15)

| ID | Test | Pass/fail |
|---|---|---|
| RB1 | **Netlist check** (Gate 2, automated on builder.mi from the KiCad netlist) | the button net reaches only the MCU GPIO (non-strapping), its pull-up, debounce and ESD parts. No path to ARM, REQ_x, WDI, the relay logic, the latches, the strobes or the backstop. |
| RB2 | Button held (a) through power-up and the 10 s boot window; (b) for 60 s during a heat call; (c) for 60 s during a backstop call (MCU running, then halted) | **No relay state change** attributable to the button (FX-RC); no download mode entered; (a) the firmware PIN-reset path runs as specified (log); (b) the call continues under firmware rules; (c) the backstop call continues. |
| RB3 | Button node driven by a pulse generator, 1 Hz to 1 kHz square, within the ESD part's rating, for 60 s during cool + fan | no relay effect, no WDO, no latch change |

## 7. Fault-injection tests (proof tests for arch §5.9)

Fault classes:

- **P, DUT-preventable:** a single fault inside the thermostat. The matrix
  deadline applies.
- **X, externally asserted:** a condition imposed from outside (AC loss,
  backfeed). No damage and no uncommanded call.
- **M, installer-detectable miswire:** caught only by the commissioning
  procedure, unless stated.

Every T-F record also checks the **blocking scope** in arch §5.9: which
functions are blocked (the backstop included), and that the others remain
available.

| ID | Class | Row | Injection | Pass/fail (equals the arch §5.9 deadline and scope) |
|---|---|---|---|---|
| T-F2 | P | M11 | WDO held "OK" (FX-SH) | boot self-test refuses ARM; INSTALLER; **backstop still available** |
| T-F3 | P | M4 | = R11 | = R11 |
| T-F4a | P | M5 | K_C jumper fitted before a Y1 request | = R5(a): K_M never closes; 0 call; all blocked, backstop included |
| T-F4b | P | M10 | t_bbm timer shorted / −25 % | = I4: ARM refused; backstop available |
| T-F5 | P | M6 | = R12 | = R12 |
| T-F6 | P | M5b | K_M jumpered | = R5(a): `F_MASTER_SHORT`; no call, **frost heat and backstop included** (lead ruling) |
| T-F7 | P | M5 | K_G driver forced on with ARM = 1 at idle | K_G closes with K_M open → WELD_DET → LATCH_M5 (K_C and K_G indistinguishable at idle): all blocked, backstop included; the ARM-drop attribution aid names the Q_ARM side |
| T-F8 | P | M14 | TVS across K_C shorted | = R5(f); no thermal event (FX-T) |
| T-F9 | P | M8 | **Threshold injection only:** test current into the bus OC comparator (> 5 A peak equivalent) | trip ≤ 10 µs; K_M drive dropped; INSTALLER |
| T-F9R | P | M8 | **Real fault:** FX-SHORT from W1, then Y1, then G to SRC-COM during that channel's call, at 24 and 30 VAC, behind FX-LIM. 5 repeats each. | M8 trip ≤ 10 µs after the current crosses 5 A; **K_M contact open ≤ 10 ms later**; peak and I²t recorded and within the relay contact ratings (Gate 2 limit); FX-LIM need not act; no damage (visual, then an I5 PCT and R1 re-check); INSTALLER |
| T-F10 | — | — | *(retired v6: MOSFET overshoot; the contact clamp is R13)* | — |
| T-F12 | P | M7 | = R6, R7 | = R6, R7 |
| T-F12s | P | M7 | A sense comparator forced stuck "seen" | the self-test clamp catches it: `F_READBACK_HW`, ARM refused |
| T-F13a | M | — | W1/Y1 swapped at the harness | **Not electrically detectable.** Pass = the installer check finds it on the bench (operator blind to the swap). |
| T-F13b | M | — | Call wire on C | per C2/C3 (planned) |
| T-F13c | P | M12 | PRESENT readback differs from the configuration | = P6 |
| T-F13d | M | — | **R/C swapped** | = P5 |
| T-F13e | M | — | R connected to the G terminal | result recorded; the expected outcome (unexpected voltage → commissioning fault) is derived from the Gate 2 schematic before the test |
| T-F14 | X | — | External 24 VAC back-fed onto an off channel's terminal through 1 kΩ | no damage; no uncommanded call; TS reports the unexpected voltage |
| T-F15 | X | M6 / M3 | AC removed (FX-DIP) during a call, then restored | per P3/P4: GAP set; any M6 trip classifies as `F_AC_INTERRUPT`; AUTO re-arm with min-off from the GAP time; ≤ 3 AUTO re-arms in 24 h |
| T-F16 | P | M16 | Open load | = I7, BS15 |
| T-F17 | P | M3 | Hold-timer and PF faults | = P7 |
| T-F18 | P | M18 | Cell OV | = P9 |
| T-F19, T-F20 | — | M19, M20 | *(retired v6: adapter)* | — |
| T-F21 | P | M6/M7 attribution; R4 strobes | = I9, I10 | = I9, I10 |
| T-F22 | P | — (R1) | Restart after shutdown | = P10 |
| T-F23 | P | M3 | ACS stuck present / absent | = P7(b) |
| T-F24 | P | M2 | V_SYS collapse with relays held | = R10, P4(d), W3 |
| T-F25 | P | M21 | Backstop sensor fault; self-test failure | = BS4, BS10(d) |
| T-F26 | P | M22 | Backstop fail-on | = BS8 |

**Coverage.** Every arch §5.9 row and every arch §5.10 row has a test here:
M1 W1–W6, R8, BS5; M2 W3, R10, P4(d), P8(d); M3 P3, P4, P7, P11; M4 R11; M5
R5, T-F7; M5b R5; M6 R12, R7(d); M7 R6, R7; M8 T-F9, T-F9R; M10 I4; M11
T-F2/W5; M12 P6; M14 R5(f), N2; M16 I7, BS15; M17 P8; M18 P9; M21 BS4,
BS10; M22 BS8. M15 is a firmware plausibility check with no bench test.

**Double faults** are out of the single-fault contract and are not tested for
a bound. When one is encountered, the result is recorded.

## 8. Stop conditions (the operator stops, de-energises and records)

- Any **unexpected** pickup or detect outside a test that expects one.
- **W1 and Y1 energised at the same instant**, in any test: a safety-function
  failure. Stop and escalate to the lead.
- **Any terminal still energised more than 2.0 s after the FX-DIP source cut**
  (P4, P7, P10): stop and escalate. (The pass line is 1.80 s; 1.80–2.0 s is a
  fail but not a stop.)
- **A backstop call that does not end** within 11 ms of a HOT crossing (BS3,
  BS8), or that runs with a blocking latch set (BS7, R5(b)): stop and escalate.
- **Not a stop:** the DUT riding through and recovering after a dip or gap
  shorter than T_C_LOST (P3). That is expected operation.
- Any FX-LIM operation outside a test that expects it; any FX-LIM proof check
  failing (no energised test that session).
- Smoke, odour, visible damage, any component > 85 °C (relay coils included),
  or the hold-up cell > 60 °C, bulging or venting.
- Cell voltage > 2.65 V.
- Source current > **I_SUS = 1.0 A rms for > 1 s** outside a declared inrush
  window (≤ 200 ms): FX-LIM should already have opened; if it did not, stop and
  void the session. Any fuse operation.
- Contact voltage on release above the relay's rated contact voltage (R13).
- An FX-REF check outside ±0.5 µA. This voids the µA session; it is not a
  safety stop.
- Any need to connect to mains-voltage contacts, a furnace cabinet or installed
  equipment: stop and escalate to the lead.
- Operator doubt about safety.

## 9. Records, waveforms and logs

Each test ID gets a record in the repo, `bench/records/<date>-<test>.md`,
containing the revision block (§2) and:

- **Waveforms** (scope files plus PNG):
  - terminal voltages (W1, Y1, G) and load currents;
  - V_bus, PF, **AC_FAIL, GAP**, `Y_PF`, ARM, Q_ARM, WDO, **WDI**, the
    hold-timer node;
  - HEAT_FEED, COOL_FEED, every relay drive, V_COIL and the kick timers;
  - **every DUT contact (FX-RC)** and the MS / CC / CG / TS / KS_POS
    comparator outputs;
  - backstop: BS_REQ, NTC2_CONFIRM, HOT1/2, BS_EN, BACKSTOP_CALL, BS_TEST and
    the NTC divider nodes;
  - V_SUP and V_SYS;
  - load contact monitor and FX-E detector outputs;
  - the FX-DIP trigger.

  At least one capture per corner, plus every fault or stop event. **Every
  T-F, R, BS and P3/P4/P7 test needs a capture showing the deadline.**
- **Logs:**
  - the DUT firmware log: power state, V_bus, V_AC, V_SUP, cell temperature,
    C_est, `I_CHG_cal`, PCT and dynamic-PCT results, the **full status-register
    dump** (arch §5.8) before and after every fault event, fault codes and
    blocking scope, the NVS write of BACKSTOP_TRIPPED;
  - EN, VIN_OK and RUN_HOLD captures for P10;
  - FX-MQTT receive log (record only; publishing is best effort);
  - FX-LIM proof checks and any operation;
  - power-analyser logs (V_rms, I_rms, I_pk, VA, W, PF);
  - DC energy logs (B4) and FX-LOAD logs (P8), rail and cell side separate;
  - temperatures, FX-NTC settings with their 4-wire verification, reference
    thermometer readings;
  - the µA method and FX-REF readings;
  - relay operation counts (information only).
- **Result:** pass or fail against the limit, with the measured value and its
  uncertainty. The operator signs every record. Agents may analyse records but
  cannot produce or attest them.

## 10. Open items for this plan

- Operator name (Stefan or a named person): **TBD**.
- The exact instruments available to Stefan: TBD. Equivalents are fine if they
  meet §3.5. FX-COLD (0–35 °C) is optional; without it BS1(b) and P8(b) at
  0 °C are "not tested".
- Lead rulings that set limits here are now fixed (requirements `a2ecadd`):
  4.5 VA / 225 mA worst case and ≈ 3.5 VA governed (P1), 18 F with M17 at
  30 min (P8), BS_DISABLE jumper only (BS12); hardware charge inhibit
  baseline (P1, P12, P13) and backstop 3.0/5.0/7.0 °C (BS1, BS2) (v6.2).
- **Relay life is cited, not tested.** A Gate 2 enquiry to **Finder** (40.31,
  50.14) and **Omron** (G5Q, G6B) for 24 VAC inductive life data is open
  (arch §10); the result may change the relay choice, not this plan.
- The ADC, the NTC follower op-amp and the charge-inhibit gate parts (arch
  §10 Gate 2 item 6), and an FX-touch method (or test build) for P12's
  timed touch sessions.
- The fuse part number and curve; F1 (after the FX-C1 inrush measurement).
- Schematics for FX-E, FX-SH, FX-RC test points, FX-NTC wiring and FX-DIP, at
  Gate 2.
- The reference-node decision, at Gate 2.
- The expected T-F13e outcome, from the Gate 2 schematic.
- Whether ICHG holds its tolerance at VIN = 3.5 V and below V_SUP = 0.8 V:
  measured in P8(a).
- The RB1 netlist script (builder.mi), at Gate 2.
- FX-LIM (current-monitoring relay and contactor), FX-SHORT (R_F pulse
  rating) and FX-SAG part numbers, at Gate 2.
- **Availability unverified:** FX-C1–C3; the Finder 40.31 5 V sensitive coil
  variant (ordering code to be confirmed with Finder), **Finder
  50.14.9.012.4220**, Omron G5Q-1A4 DC5; the V_KS boost and C_KS; the
  TPS61094; the **SCCT30B186SRB** cell; the
  TPS3430; the backstop NTCs and comparators; the external ADC, follower
  op-amp and inhibit logic.
