# Bench plan: rev A C-powered thermostat, relay block, hold-up and frost backstop (draft v7.1)

Status: **Gate 1, v7.1** (control11 hardware questions Q-K1/Q-K2/Q-K3:
KICK_BUSY/KICK_WAIT, clear 15, TS_HI; ≤ 80 ms late bound; lead rulings on v7
folded in). v7 (delta review #3: F1 transfer gating, F2 fault model,
F3 backstop authority, F4 coil rail and addressed clears, F5 envelope, F6
relay qualification and fault coordination; F8 bench share: FX-WS, stale B1/B6
values, BS8 split). v6.2 (power5.2 round: hardware charge inhibit baseline,
Q-F8 backstop thresholds 3.0/5.0/7.0 °C, HD-16 NTC read, HD-17 CLR_PFH).
v6.1: force-guided K_S, 18 F cell, 4.5 VA + governor, relay-life minimum. v6: adapter moved to
v2, relays replace the MOSFET switches, independent frost backstop; UX v7 (a);
HD-15.
Author: hw-electronics. This is a plan. **It authorises no physical work**: no
purchase, no fabrication, no energising.

It is the companion to [power-architecture.md](power-architecture.md) **v6.1**.
Section references to that file are written "arch §x". Task record:
<https://github.com/sslivins/thermostat/issues/1>.

Tags are as in arch. Every pass/fail limit is a **[design limit]**: a chosen
requirement that still needs review. **No result in this file exists yet.**
**Relay electrical life is unverified for the application** until the R13
life test at the real load passes and the Gate 2 maker enquiry returns
(arch §5.1). The relays are candidates until then.

## 0. Changes

### 0.00000 Changes from v7 (v7.1)

| v7 item | v7.1 | Reason |
|---|---|---|
| I7 open-load: "an open Y1 blocks only Y1" | **Three-state classification** per terminal from TS_x and **TS_HI_x**; open W1 and G → M16; **open Y1 reads "loaded" at idle** (recorded, expected; arch §5.6 finding) | arch v6.1 §5.6 (Q-K3) |
| T-F17 external bridge "TS_x seen" | **TS_HI_x**; partial-bridge levels ≈ 40 % / ≈ 60 %; R→Y1 bridge with FX-NTC cold: **backstop does not close** | arch §5.10 row 21, §6.3 (Q-K3) |
| I9 addresses 1–14; 0 and 15 clear nothing | addresses **1–15** (15 = V_KS_FAULT); address 0 clears nothing | arch §5.8 (Q-K2) |
| — | I10(g): address 15 with ARM = 1; R14(f): ACK sequence 15 → 2 → dynamic PCT with the fault still present | arch §5.8 (Q-K2) |
| — | New **I11**: KICK_BUSY / KICK_WAIT read-back, queued-kick M7 immunity, stuck-busy arbiter → `F_KICK_ARB` | arch §2.2.2 (Q-K1) |
| R5(c), coverage: late ≤ 79 ms | **≤ 80 ms** (calculated 79 ms) | requirements wording (lead ruling) |
| §10 provisional limits "lead ruling needed" | ruled (docs/gate1 `dae1fdc`): 10 s window / 6.7 VA 200 ms (provisional until P1), ride-through while the bulk holds, G gap ≤ 0.30 s; R13 approved in principle, samples / FX-GV / run need Stefan's Gate 2 approval | lead rulings 2026-12-10 |

### 0.0000 Changes from v6.2 (v7)

| v6.2 item | v7 | Reason |
|---|---|---|
| Coils kicked from V_COIL and held at V_SYS; FX-DC 1.5 A; B1(b) 1.703 W at V_SYS; B6 "two kicks ≤ 1.0 A"; B8 four overlapping kicks | Coils run **only from the coil rail** (BUCK_C: V_CK 5.0 V kick, V_CH 3.42 V hold, enabled by CR_EN). **FX-DC has two isolated channels**: CH1 V_SYS (≤ 1.0 A), CH2 V_bus (≤ 0.5 A). B1(b) measures the coil rail separately (**0.940 W** cool + fan); B6 V_SYS ≤ **0.51 A** peak and coil rail ≤ **1.306 W** in a kick slot; B8 **one kick at a time** (KICK_BUSY), V_CK ≥ 4.85 V, V_CH ≥ 3.32 V, CR_EN cut-off | arch v6 §2.1, §2.2.2, §5.4 (F4, F5, F8) |
| R1/R2 at V_COIL 4.75/5.25 V and V_SYS 3.05/3.42 V hold | R1 at **V_CK 4.85/5.15 V** and **V_CH 3.32/3.52 V**; R2 hold at **V_CH 3.32 V**, hot coil | arch §5.4 |
| P1 (a)–(d) | adds **(e) envelope**: 10 s RMS ≤ 4.5 VA (predicted 4.11 VA), peaks ≤ 6.7 VA for ≤ 200 ms, kicks never overlap, arbiter-failed bound ≤ 9.0 VA; all **provisional** limits | arch §2.2.2 (F5) |
| P3: W1/G held through ≤ 0.9 s | W1/G held **only while V_bus ≥ 15 V** (CR_EN); longer gaps release every coil, set **RAIL_DROP** and re-sequence on return; sags 17.5 / 16.5 VAC explicitly judged; C_bulk valley check | arch §3.5 v6 behaviour change |
| P4(b) cell not ready | **P4(b) is path (b)** (coil rail only: ACS forced present, hold timer open, MCU halted): **≤ 1.40 s**, **≤ 1.65 s** with CR_EN forced on. Cell not ready moves to **P4(j)**. P4(a): W1/G may drop at CR_EN before T_C_LOST | arch §3.5 path (b), §5.10 row 20 |
| P7: forced AC_FAIL by TEST | **ARM = 1, no request; DEAD and LOWPK injected at the ACS input** in separate runs; ARM drops 1.30–1.60 s; **PF and CR_EN unaffected** | arch §3.5 P7 redesign (F4) |
| P8(b) 12.8 J; P8(d) cell at 2.16 V with coils; P8(g) at 0.70/1.50 W | P8(b) new-cell usable ≥ **10.8 J** (7.20 J design); P8(d) cell at **2.214 V**, no coils on the cell, V_SUP predicted ≥ 2.1 V, required OCV ≥ 1.57 V; P8(g) at **0.87 / 1.69 W** | arch §3.2 v6 |
| — | **P14** coil-rail independence: V_SYS powered with V_bus floating → no relay can operate; CR_EN threshold; RAIL_DROP | arch §2.1, §5.10 row 20 |
| R10 W1 pulse "expected 0; ≤ 1 ms pass" | healthy: **0**; with a K_S-supply fault injected (C_KS open, V_KS short): **≤ 10 ms, then BLOCK_Y1 latched** (the single number) | arch §5.3 (F1) |
| R13 = contact clamp | **R13 = relay life qualification** at the real load (≥ 300,000 cycles before BOM freeze); the contact clamp moves to **R16** | arch §5.1 (F6) |
| — | **R15** heat ↔ cool transfer: K_S moves only with K_M and K_C undriven and **RH_DEAD ∧ HC_DEAD ≥ t_bbm**; **G gap ≤ 0.30 s**; late-release and stuck-sense cases | arch §5.3, §5.12 (F1) |
| R3, R4, R8, I1: K_S timed from K_C's drive drop; Q_ARM feeds K_S | K_S timed from **TRANSFER_OK** (dead-node proof); **N_PWR** feeds K_G, COOL_FEED and the K_M normal term; V_KS needs SEL | arch §5.3, §5.12 |
| CLR_BLK, CLR_YPF, CLR_BS, CLR_PFH strobes (I9, I10, R5(d), BS9, BS16) | **Addressed clears 1–14** (one decoder output per latch, own gate); I9 is a **per-address selectivity** test; I10 per-address gating; BS16 uses address 10 | arch §5.8 (F4) |
| BS8 one test | **BS8a** (NTC2 confirm boundary, 7 °C) and **BS8b** (30 °C HOT cut-out through **Q_BS2, independent of BS_EN**, and FAULT_SUM2) | arch §6.3 (F3, F8) |
| BS10 self-test refused while BACKSTOP_CALL | refused while **BS_REQ**; phase A expects **BS_PERMIT2 = 1, BS_PWR = 0**; phase B BS_PERMIT2 = 0; **cold arrival** in each phase delays ≤ 0.25 s, never cancels; **INJ_ON**; self-test during cooling leaves cooling untouched | arch §6.5 (F3) |
| BS13(a) "no close ≥ 100 ms" | no close until **PCT_VALID** (the healthy signature ≥ 100 ms); a dead sense never validates | arch §5.6 (F3) |
| T-F17 = P7 | **T-F17 = external bridge** (`F_EXT_ENERGISED`, out of model); P7 moves to **T-F27** | arch §5.10 row 21, §5.11 (F2) |
| T-F9R with FX-LIM only | **Fault-coordination gate** (§7.1) recorded before T-F9R | arch §2.4 (F6) |
| FX-MQTT, QoS 1 publish | **FX-WS**: WebSocket client and logger on the DUT's local API; the publish is best effort; the trip record is persisted separately | F8; arch §3.2 |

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
| FX-RC | **DUT relay-contact capture.** Differential probes (≥ 100 V rated, §3.4) across each DUT contact: K_M, K_C, K_G, K_S **NO1 (HC–Y1), NC1 (HC–W1), NO2 (COOL_FEED–K_C coil +) and NC2 (HEAT_FEED–K_C coil +)**; the **Rh_sw and HC nodes** (to check RH_DEAD and HC_DEAD); the **V_CK, V_CH and V_KS** rails; plus the W1, Y1 and G terminal voltages to SRC-COM. Board test points are a Gate 2 layout requirement. | R tests, I1, P3, P4, P14, BS tests |
| FX-H | Terminal harness, unfused, rated per §3.1. Leads R/C/W1/Y1/G. Keyed so that a deliberate miswire (W1/Y1 swap, call wire on C, R/C swap, R on G) needs a separate labelled jumper set. Each lead has an inline **open-link** (for BS15 and I7). | wiring and miswire tests |
| FX-DIP | **Interruption fixture.** A zero-cross-capable, phase-controlled solid-state switch (with a relay alternative) that opens **SRC-R and SRC-COM together** (R+C loss), **the thermostat's C lead only** (C loss), or **SRC-R to the loads only** (R loss), for a programmed time. Settings: **notches 1, 2, 2.5, 3, 4 and 6 ms** at 0°, 45° and 90°; 1, 2 and 5 cycles; 0.5, 0.9, 1.0, 1.1, 1.3, 1.5, 2.5 and 10 s; **repeat mode** (N gaps of t every T). Low-voltage side only; driven by a pulse generator, trigger logged. | P3, P4, P7, P10 |
| FX-SAG | **Sag fixture.** A second commercially built 24 VAC-class transformer behind its own autotransformer, preset to 18.0 / 17.5 / 16.5 / 15.0 VAC; FX-DIP's changeover moves the DUT's R–C between the main source and FX-SAG for a programmed time (1, 2, 5 cycles; 0.5, 2 s; sustained), both sources in phase (checked on the scope before use). | P3(c), P4(f) |
| FX-SHORT | **Real-fault fixture.** A rated relay that applies a short from a chosen terminal (W1, Y1 or G) to SRC-COM through **R_F = 4.7 Ω, ≥ 50 W, rated for ≥ 300 J in a single 1.5 s pulse** [design limit]. Prospective peak 9.0 A at 30 VAC, 7.2 A at 24 VAC [calculated]: above the 5 A M8 threshold, bounded by R_F and the source. If M8 fails, FX-LIM or the source fuse ends it. | T-F9R |
| FX-SH | **Fault-injection set** (solder links, or small relays driven from the logger, each with its own label): (1) a jumper across each DUT relay contact (K_M, K_C, K_G; K_S NO1, NC1, NO2, NC2: a jumper is the bench stand-in for a weld, and force guidance cannot hold the other contacts open against it, so the R7 weld cases are judged on the guided-contact logic, not on the relay), either fitted at rest or **switched in by a relay synchronised to a drive edge**; (2) an open-link in each relay coil, in each read-back string (MS, CC, CG, TS_x) and each FX-H lead; (3) forces on each driver output (Q_KC, Q_ARM, K_S drive, K_G drive, K_M drive), HEAT_FEED, COOL_FEED and the K_S drive edge; (4) an external 12 V coil supply (current-limited 100 mA) that can hold K_S operated with its drive low; a **V_KS force** (boost enable held off; output shorted through a 0.1 Ω shunt; output driven to 15 V through 100 Ω for OVP); (5) forces on the ACS, PF, WELD_DET, MASTER_DET and sense comparators (stuck "seen" and stuck "not seen"); (6) the hold-timer R and C (open, short), the **t_bbm timing capacitor** (−15 % and −25 % substitutes); (7) a short across each contact TVS; (8) test-current injection into the bus OC comparator and the cell OV comparator (threshold checks only); (9) backstop: a force on the NTC1 SR latch output ("cold" and "warm"), on each comparator package's outputs, on each self-test injection switch (stuck open, stuck closed), on the BS_TEST line (stuck high, 10 Hz), and a BS_EN driver short; (10) v7: the **KICK_BUSY** arbiter forced "free"; RH_DEAD and HC_DEAD forced "dead" and "live"; **C_KS open**; CR_EN forced on and off; the **Q_BS1 and Q_BS2 gates** forced on (each alone); the NTC2_CONFIRM output forced "cold"; each **decoder output** forced high and each address bit stuck; an **INJ_ON** stuck reading; a test switch that bypasses the transfer gate (R11 only). | §6.3–§6.9, §7 |
| FX-NTC | **Two precision resistance decades** (±0.1 % or better, 1 Ω resolution), one replacing each backstop NTC through a shielded twisted pair; a 4-wire DMM verifies each setting. Reference settings [calculated, arch §6.2]: **2 °C 26.20 kΩ; 3 °C 25.04 kΩ; 5 °C 22.90 kΩ; 7 °C 20.96 kΩ; 10 °C 18.41 kΩ; 23 °C 10.92 kΩ; 30 °C 8.27 kΩ; 35 °C 6.88 kΩ; −30 °C 135.5 kΩ**; open; short. Near 3 °C the NTC changes ≈ 1.13 kΩ/K [calculated: R × B / T²], so 0.1 K ≈ 113 Ω. | P11(e), BS1–BS13 |
| FX-COLD | **Optional** temperature chamber, or a stirred and insulated air box, settable 0–35 °C, with a calibrated reference thermometer (±0.1 K) beside the NTC. If unavailable, BS1(b) is recorded "not tested". | BS1(b), P8(b) at 0 °C |
| FX-USB | USB isolator (ADuM3160-class, full speed) | every debug or flash connection while 24 VAC is connected |
| FX-DC | Isolated programmable bench DC supply, **two channels**, ≥ 1.5 kV isolation, slew-programmable: **CH1 into V_SYS**, current limit **1.0 A** (the main buck's rating, arch §2.2); **CH2 into V_bus** (after the bridge), 0–40 V, current limit **0.5 A**, to run BUCK_C and the coil rail without AC. **Only with no 24 VAC connected.** | flashing, §5 module tests, R2, P11(a), P14 |
| FX-LOAD | Programmable DC electronic load, constant current, logged at ≥ 1 kS/s | P8 cell capacitance and usable energy (cell isolated by its test link); setting the cell voltage for P8(d)/(h) |
| FX-WS | Bench Wi-Fi AP and a **WebSocket client and logger** on an isolated laptop, connected to the DUT's local API (the path the HA integration uses), logging receive timestamps | P4 alert, B4, BS9 (record only; delivery is best effort) |
| FX-GV | **Gas-valve substitute** for R13: a 24 VAC solenoid-valve coil, sealed 0.3–0.5 A class [assumption; part chosen at Gate 2 from a published datasheet, with its inrush recorded in §6.1] | R13 |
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
- FX-DC, FX-CM, FX-WS, FX-NTC and the FX-E detectors are each isolated. USB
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
| Terminal and coil current ≥ 10 mA | AC/DC current probe | ≤ ±(3 % + 1 mA) | load coils, inrush, input, DUT coil hold and kick (B8), R13 load current |
| Input envelope (10 s RMS, 200 ms peaks) | power analyser with a 10 s integration and a ≥ 10 kS/s current record from which sliding 200 ms and 10 s RMS are computed | ≤ ±1 % of reading | P1(e) |
| Coil-continuity bias (≤ 50 µA) | DMM in series, DC µA range | ≤ ±1 µA | B9 |
| Apparent/real power, PF, crest factor | true-RMS power analyser | ≤ ±1 % of reading for V and I | P1 |
| Timing (relay operate/release, t_bbm, trips, AC_FAIL, T_C_LOST, hold timer) | scope ≥ 4 ch (8 preferred, or two synchronised), ≥ 100 MHz, segmented memory, triggered from FX-DIP or the drive edge | ≤ 1 µs, or 1 % for ms and s intervals | R, I, W, P, BS, T-F tests |
| DC energy (module, shutdown sequence) | DC power analyser, µA to 1.0 A at ≥ 100 kS/s (CH1) and to 0.5 A (CH2) | ≤ ±2 % of energy | B4 |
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
     K_C/K_G 50 Ω, K_S 180 Ω, ± 10 %);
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

## 5. Module tests (FX-DC only, no 24 VAC)

Measured at V_SYS (CH1). Coil tests also need the coil rail: CH2 on V_bus at
24 V DC runs BUCK_C (CR_EN needs V_bus > 15 V). Relays may operate (their
contacts carry nothing). Dev-kit overhead is removed or metered separately.

| ID | Measurement | Pass/fail |
|---|---|---|
| B1 | Rail power, steady state: screen at full brightness, Wi-Fi associated, 1 s control tick. (a) No coils, CH2 off. (b) Coils held cool + fan (K_M, K_C, K_S, K_G) with CH2 on V_bus: **coil rail** (V_CK/V_CH/V_KS outputs of BUCK_C, current-probed) and V_SYS measured **separately**. | (a) ≤ **0.861 W** at V_SYS. (b) coil rail ≤ **0.940 W** and V_SYS ≤ 0.861 + **0.015 W** (coil-drive logic) (arch §2.2.2, v6: no coil on V_SYS). Otherwise the VA budget is revised before Gate 5 continues. |
| B2 | Wi-Fi associated with the firmware's real HA traffic, 1 h on Stefan's AP and 1 h on a bench AP | record the average and the peak; feeds TH2 |
| B3 | BLE scheduling per control-spec, 4 Shelly BLU H&T, 24 h | ≥ 95 % of slots hit; record the BLE duty (feeds TH2) |
| B4 | **Shutdown-sequence energy, rail side:** the firmware's C-loss sequence (calls off, persist, one best-effort alert to FX-WS, true shutdown) triggered by a test hook, measured at V_SYS | **E_rail ≤ 3.85 J** (arch §3.2, shutdown phase), with the §3.5 DC-energy uncertainty. E_cell = E_rail / η, with η from P8(g), must be ≤ 4.53 J; otherwise the hold-up is re-sized. **Rail and cell figures are reported separately, never summed.** Delivery to FX-WS is recorded only (best effort); the trip and shutdown records are persisted to NVS before the send and checked at the next boot. |
| B5 | OTA, 2 MB image, real AP | record only. The restart happens only in control-spec §2.5's no-pending-demand idle state **and with BACKSTOP_CALL = 0**: a test build with a channel `WAITING` on min-off, a fan overrun pending, or FX-NTC set cold must defer the restart (logged). |
| B6 | Peak currents: TX burst plus full backlight at V_SYS, during a coil kick on the coil rail (CH2 on V_bus) | **V_SYS current ≤ 0.51 A peak** (TPS61094 bypass, arch §2.2) and V_SYS ≥ 3.15 V throughout; **coil rail ≤ 1.306 W** in the worst kick slot (K_S kick + K_G hold, arch §2.2.2) |
| B7 | Shelly advert period stability, 24 h | record the jitter distribution (feeds firmware) |
| B8 | **Coil currents and the coil rail** (CH2 on V_bus at 24 V DC). Each relay: kick current at V_CK and hold current at V_CH = 3.42 V and 3.32 V, 23 °C and after 1 h held. **One kick at a time:** K_M, K_S, K_C and K_G requested together (test build) and in the normal call sequence. V_KS kick (12 V) and hold (6.6 V) current into K_S. K_S coil resistance at 23 °C. Kick duration per coil. **CR_EN:** V_bus ramped 24 → 12 → 24 V at 1 V/s with cool + fan held. | hold and kick currents within ± 10 % of V / R_coil; K_S coil 180 Ω ± 10 % [tolerance: assumption, Finder enquiry]; **V_CK ≥ 4.85 V and V_CH ≥ 3.32 V** during every kick; **no two kicks overlap** (KICK_BUSY), each **150–180 ms**; coil-rail peak ≤ 1.306 W; CR_EN falls at **15.0 V ± 3 %**, every coil releases (FX-RC), RAIL_OK low, RAIL_DROP set; on the way up every still-driven relay **re-kicks in sequence** (K_M, then K_C/K_G after t_bbm); V_SYS (CH1) unaffected. |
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
| P1 | **Input VA and current at the corners.** Worst state: screen full brightness, Wi-Fi TX test pattern, BLE window, **cool + fan held**, cell charging from empty. Then the same with the cell full. Then cool alone and heat + fan, charging. **(c) Inhibit edge:** cool + fan, cell charging, backlight swept 20 → 100 → 20 % in 5 % steps (10 s each). **(d)** In cool + fan at full backlight (inhibit asserted), FX-DIP C-only loss. **(e) Envelope (v7, F5):** at 20, 24 and 30 VAC, 20 repeats each: a heat + fan call start, a cool + fan call start and a heat ↔ cool transfer with G requested, each with a Wi-Fi TX burst pattern forced during the kick slots; then the same with the KICK_BUSY arbiter forced "free" (FX-SH) at 17 VAC (FX-SAG). | **Run in both modes** (requirements `a2ecadd`), **with the hardware charge inhibit fitted (baseline, arch §2.2.1)**. **(a) Governor off:** **≤ 4.5 VA and ≤ 225 mA rms** at every corner [requirement] (arch §2.2 predicts **4.04 VA** in cool + fan at full backlight, charging inhibited; 3.84 VA cool charging; PF 0.55 [estimate]; margin 10 %). **(b) Governor on** (backlight only: ≤ 50 % with ≥ 2 coils held, ≤ 25 % with all four held): **≤ 3.5 VA with the cell ready** [requirement, "about 3.5 VA"] (predicted **3.49 VA**); while recharging **≤ 3.9 VA** recorded (predicted 3.87 VA; arch §2.2). **(c)** CHG_INH_HW asserts between **35 and 45 %** and releases on the way down with no chatter (≤ 1 change per step); charge current < 1 mA while asserted; **VA at the step just below assertion ≤ 4.04 VA + 3 %**; the bit read by firmware matches the scope. **(d)** Q_CELL closes **≤ 1 ms** after AC_FAIL (the inhibit stops charging, never discharging); V_SUP − V_cell during the ride-through ≤ 50 mV (no body-diode drop). Record PF and crest factor in both modes. If (a) fails, return to design (the inhibit threshold or the backlight full scale changes); if (b) fails by > 0.1 VA, return to design. **(e)** **≤ 4.5 VA RMS over every sliding 10 s window** (predicted 4.11 VA); **peaks ≤ 6.7 VA for ≤ 200 ms** (predicted ≤ 6.68 VA); kick slots never overlap and each lasts 150–180 ms; ≤ 4 slots per call start or transfer. Arbiter forced free: ≤ 9.0 VA for ≤ 180 ms, **V_bus valley ≥ 18.9 V** (predicted), no PF, CR_EN or AC_FAIL edge. **All P1 limits are provisional** (requirements wording pending the lead's 10 s window ruling, arch §2.2.2). |
| P2 | **Inrush.** Cold plug-in through FX-DIP at 0° and 90° phase, 20 repeats at 30 VAC, cell empty; then cell empty with C_bulk charged. | Peak ≤ **3.5 A** (R_inrush predicts 2.9 A); I²t recorded. No M8 trip, no FX-E detect, **no relay operation before PCT_VALID** (the healthy idle signature held ≥ 100 ms, arch §5.6; FX-RC, PCT_VALID captured). Cell charge current **50 mA ± 20 %** (40–60 mA) [datasheet: arch S23, specified at VIN = 5 V; here VIN = 3.5 V]. |
| P3 | **Short dips, gaps and sags (F17, R11).** Calls on: W1 + G, then Y1 + G. FX-CM on every load contact, FX-RC on the DUT. Cell ready. (a) **Notches** (FX-DIP, R+C): 1, 2, 2.5, 3, 4, 6 ms at 0°, 45°, 90°, 20 repeats each, at 20, 24 and 30 VAC. (b) **Gaps**: 1, 2 and 5 cycles; 0.5 and 0.9 s. (c) **Sags** (FX-SAG): 18.0, 17.5, 16.5 and 15.0 VAC for 1, 2 and 5 cycles and 0.5 s. (d) **Repeated dips**: 2-cycle gaps every 200 ms, and every 1 s, for 10 s. (e) **Self-inflicted sag**: FX-C1 pickup 100 times from the 40 VA source at 20 and 24 VAC. (f) **Low load**: (a)–(c) with only G on. (g) **Natural crossings**: 1 h at 16.5 VAC and 1 h at 30 VAC, no dip. (h) **No new closes**: a heat request, a fan request, and FX-NTC stepped to 2 °C (backstop) are each issued inside a 0.5 s gap. (i) **Own-peak valley**: FX-SAG at 17.0 VAC, cool + fan start with TX bursts in the kick slots (= P1(e) at the sag). | (a) **Every load-coil dropout (FX-CM) coincides with GAP set; a dropout without GAP is a fail.** GAP set for every notch ≥ 3.3 ms; none for ≤ 2.7 ms (2.5 and 3 ms recorded). **No FX coil drops out on a notch ≤ 2.7 ms.** (b), (c) **No reset** (continuous firmware log). AC_FAIL ≤ 3.4 ms after a gap starts, and ≤ 13.75 ms after the last good peak for sags ≤ 16.5 VAC; never for ≥ 17.5 VAC. **COOL_FEED low ≤ 0.1 ms after AC_FAIL; K_C contact open ≤ 10.1 ms after AC_FAIL** (FX-RC); GAP set; **Y never re-closes before compressor min-off has run from the GAP time** (FX-CM; firmware log shows min-off origin = GAP timestamp ± 10 ms). **W1 and G stay held only while V_bus ≥ 15 V** (CR_EN; predicted ≈ 76 ms at full load and 20 VAC, longer at lighter load; record the hold time per case). When CR_EN falls: every coil releases, **RAIL_DROP** is set, no reset; when AC returns the sequencer **re-runs** for the requests still present (K_M kick, t_bbm, K_C/K_G, FX-RC), Y stays held by GAP until min-off. **Any sag ≥ 17.5 VAC: no AC_FAIL, no CR_EN edge, and no FX coil (FX-C1 included) drops out; a dropout there is a fail** (dropout without GAP). (d) the hold timer accumulates: ARM clears no later than for a continuous loss of the same total AC_FAIL time. (e) **AC_FAIL never fires on FX-C1 pickup**; record the minimum R–C voltage. If it fires: fail, and V_LOW returns to review. (f) as (a)–(c). (g) 0 AC_FAIL events. (h) **no relay closes while AC_FAIL is asserted**; each request is served after AC_FAIL clears (normal channels under their rules; backstop after PCT and t_bbm). (i) V_bus valley ≥ **19.8 V** (predicted, arch §2.2.2); no PF, CR_EN or AC_FAIL edge from the DUT's own peaks. **Recovery after any dip is expected operation, not a stop (§8).** |
| P4 | **Loss of 24 VAC → de-energised terminals (F17).** Time from the **FX-DIP source cut** (trigger) to the last switched terminal losing R (FX-RC terminal voltages); load release recorded separately (FX-CM). Cases: (a) **C-only loss** (worst case: R stays live), W1 + G, then Y1 + G; permanent loss; cell ready. (b) **Path (b) alone** (arch §3.5): ACS forced "AC present" and the hold-timer R open (FX-SH), MCU halted; heat only (K_M + K_C, the lightest coil load) at 30 VAC; then the same with **CR_EN forced on** (FX-SH). (c) As (a) with a **test build that hangs** at AC_FAIL (hardware path only). (d) As (a) with the **cell link open**. (e) R+C loss and R-only loss. (f) **Brown-out**: FX-SAG 15.0 VAC sustained. (g) **Return races**: source restored at 0.9, 1.1, 1.5 and 2.5 s. (h) **Weld**: K_C jumper switched in (FX-SH) during a W1 call, then C-only loss. (i) **Backstop calling** (FX-NTC 2 °C), MCU running, then with the MCU halted; C-only loss. (j) As (a), cell **not ready** (within 5 min of power-up). 10 repeats per case at 20 and 30 VAC. | **Pass: every terminal de-energised ≤ 1.80 s after the cut** (guard band to the 2.0 s requirement; design worst case **1.624 s**, **1.693 s** with a weld). **> 2.0 s is a stop (§8).** (a) Y1 off ≤ **23.9 ms**; W1 and G off when CR_EN falls (predicted from 43 ms at full load and 20 VAC up to ≤ 1.39 s at the coil-only minimum; recorded, RAIL_DROP set) or at the firmware all-off, T_C_LOST = **1.0 s ± 0.1 s after AC_FAIL**, whichever is first; firmware still runs the ordered all-off (Y → W1 → G requests cleared); state persisted; device dark ≤ 7.5 s. **The FX-WS alert is recorded, not required.** (b) every terminal de-energised **≤ 1.40 s** after the cut with no help from ACS, the hold timer or the MCU; **≤ 1.65 s** with CR_EN forced on (arch §3.5 path b). (c) TRIP_PFHOLD clears ARM **1.30–1.60 s after AC_FAIL**; terminals ≤ 1.80 s. (d) every relay contact open ≤ **10.1 ms** after V_SYS < 3.10 V. (e) as (a); R-only: loads lose R at once, the DUT stays up. (f) calls off by T_C_LOST; device stays up; calls refused until AC_FAIL clear ≥ 1 s and V_AC ≥ 19.2 VAC. (g) no call re-asserts before min-off; never dark with power present (60 s). (h) the W1 terminal de-energised by **K_M** ≤ 1.80 s; LATCH_M5 or TRIP_M6 recorded. (i) backstop call ended ≤ 1.80 s in both, by CR_EN (path b) or TRIP_PFHOLD, whichever is first (recorded); BS_BLOCKED set once TRIP_PFHOLD latches; the cell carries no coil. (j) as (a); A21 at the next boot. |
| P5 | **R/C swapped** at the thermostat (= T-F13d) | no damage; **no call asserts** (0 FX-E detects, 0 pickups, including with FX-NTC cold); PCT "nothing seen" → commissioning fault, ARM refused |
| P6 | **PRESENT mismatch** (M12): G configured present with no G wired, and the reverse (= T-F13c) | M12 safe mode ≤ 1 s; INSTALLER re-arm; backstop unaffected |
| P7 | **AC_FAIL, hold-timer and PF proof test** (M3; arch §3.5 v6 redesign). (a) Boot self-test: firmware sets **ARM = 1 with no request**, then the ACS-input test switch injects **DEAD**, and in a separate run **LOWPK**; capture COOL_FEED, GAP, the IRQ, ARM, BS_BLOCKED, **PF and CR_EN**. (b) FX-SH: timing C open; timing C shorted; timing R open; ACS forced "AC present" with the source cut; ACS forced "AC absent" with the source on; PF forced low with V_bus actually low. (c) A test build tries the P7 injection while BACKSTOP_CALL = 1, and while a request is present. | (a) in each run: COOL_FEED low ≤ 0.1 ms, GAP set, IRQ seen, **ARM actually drops 1.30–1.60 s** after the injection (the hold timer's output, scope), BS_BLOCKED set while TRIP_PFHOLD is latched; **PF and CR_EN do not change** (paths a and b independent); firmware's time equals the scope within 10 ms. (b) C open → trips at once → out of band → `F_PF_HW`, ARM refused. C shorted → ARM never allowed → `F_PF_HW`. R open → no trip by 1.60 s → `F_PF_HW`. ACS stuck present → PF backs up (`Y_PF`; Y held ≤ 0.75 s at the cool coil load, firmware all-off ≤ 1.25 s after the cut), `F_PF_HW` ≤ 1 s from the V_AC cross-check. ACS stuck absent → Y never enabled; ARM clears; backstop blocked; `F_PF_HW` raised as an alarm. Stuck PF → `F_PF_HW` ≤ 1 s. (c) the hardware refuses the injection (no AC_FAIL, the backstop keeps calling; the request is served). |
| P8 | **Hold-up cell** (**18 F**, SCCT30B186SRB, lead ruling; arch §3.4). (a) From 0 V: I_CHG over 0.9–2.3 V stored as `I_CHG_cal`; two-point V_SUP calibration (≈ 1.0 and ≈ 2.4 V); time to "ready" (measured 2.39 V) and termination voltage. (b) Cell isolated by its test link: constant-current discharge (FX-LOAD), 2.45 → 1.75 V, at 23 °C and at 0 °C (if FX-COLD exists; else "not tested"). (c) Firmware C_est vs the measured C. (d) **Ride-through peak:** VIN removed, cell set to **2.214 V** (FX-LOAD; the end-of-ride-through state at end of life and 0 °C, arch §3.2), no coil on the cell (the coil rail is off once CR_EN falls), TX bursts, backlight full and then ≤ 20 %. (e) Cell NTC injection: 58 °C, then 51 °C; open; short. (f) DCL after 72 h at 2.5 V. (g) **Boost efficiency** η at **0.87 W** (ride-through) and **1.69 W** (ride-through + TX peak) rail load, and at 0.70 W (shutdown), V_SUP 2.265 → 1.75 V. (h) **Ready-floor shutdown:** cell at **2.265 V**, then a P4(a) C-only loss during W1 + G with the B4 sequence. | (a) I_CHG 40–60 mA from 0.8 V up; termination **2.45–2.55 V**; time to ready ≤ **23.3 min**, to full ≤ 24.4 min [calculated: 1.3 × 18 F × V / 40 mA]; **no M17/A23 before 30 min**. (b) Measured C ≥ 0.9 × nominal (**16.2 F**). Usable 2.265 → 1.75 V at 23 °C ≥ 7.20 J / (0.70 × 0.95) = **10.8 J** [calculated: new-cell energy that still gives the v6 7.20 J design requirement at end of life and 0 °C; v6.2's 12.8 J is recorded for information]. (c) C_est within **±6 %** (calibrated unit); degraded only below **9.2 F** (arch §3.4); an uncalibrated build never raises degraded. (d) **V_SYS ≥ 3.15 V** throughout (no M2 trip); V_SUP minimum recorded (predicted ≥ 2.1 V [calculated: 2.214 V − 0.9 A × 0.105 Ω]; the design requires an OCV ≥ 1.57 V at this peak, arch §3.2). **Provisional** until this test (arch §3.2). (e) at 58 °C Q_CELL opens (< 1 mA), not ready, M17; resumes at 51 °C. Open and short → NTC fault, treated as hot. (f) ≤ 50 µA (arch S15). (g) η recorded at each load; if η < 0.85 the arch §3.2 sizing is recomputed. (h) sequence completes with **V_SUP ≥ 1.75 V** at the end; repeat at 0 °C if available. |
| P9 | **Cell OV** (M18): test voltage injected into the OV comparator input (FX-SH). **No real overvoltage is applied to the cell.** | Q_CELL opens ≤ 1 ms after the injected 2.65 V; LATCH_M18 set and read; `F_HOLDUP_OV`; calls unaffected |
| P10 | **Restart after shutdown (R1, arch §3.6).** FX-DIP opens R–C (cell ready): (a) restore 30 s after the device is dark; (b) restore during the publish step; (c) restore within 0–20 ms of RUN_HOLD release (10 phases); (d) test build that hangs with RUN_HOLD high after AC_FAIL, input left off, then restored; (e) input lost during early boot. | (a) boots with no firmware action; normal boot rules (min-off) in the log. (b) sequence completes, software reset ≤ 1.0 s after the last step, then a normal boot. (c) boots in every phase; **never dark with power present** (60 s). (d) terminals de-energised ≤ 1.80 s after the cut; on restore it boots. (e) dark at once; no relay operation. EN, VIN_OK, RUN_HOLD, V_SYS captured each time. |
| P11 | **ADC scaling (R6, arch §3.7).** (a) V_bus: DC injection at 10, 15, 21, 40 V (FX-DC CH2 on V_bus, CH1 on V_SYS, comparator inputs live). (b) V_AC: one-point calibration at 24.0 VAC, then a slow 24 → 17 VAC ramp and back. (c) V_SUP and cell NTC: five points against the DMM. (d) `F_PF_HW` bands: FX-SH forces PF while V_bus = 22 V, and releases it while V_bus = 13 V. (e) **Backstop NTC ADC channels** (HD-16, arch §6.7; used by the M21 cross-check): FX-NTC at 2, 3, 5, 7, 23 and 30 °C; then each follower input forced to V_SYS and to ground (FX-SH) with FX-NTC at 3 °C while BS1(a)'s set point is re-measured. | (a) within ±0.5 V; PF trips at 15.0 ± 0.3 V, releases at 20.0 ± 0.4 V; **CR_EN** falls at 15.0 V ± 3 % on its own divider (recorded separately from PF). (b) `ac = low` at 18.7 ± 0.3 VAC (calibrated), released ≤ 19.2 + 0.3 VAC; new calls refused below it, running calls continue. (c) V_SUP ±35 mV uncalibrated, ±5 mV calibrated; cell NTC ±2.5 K. (d) `F_PF_HW` ≤ 1.1 s in both; ARM refused; ACK re-arm runs P7 first. (e) within **± 0.3 K** of the FX-NTC setting [design limit; arch §6.7 predicts ± 0.19 K chain]; firmware's reading at each BS_REQ edge within ± 0.3 K of the BS1(a) scope value. Forced follower input: BS_REQ set point moves **≤ 0.15 K** (predicted ≤ 0.10 K). |
| P12 | **Time to "ready" with the inhibit, worst duty cycle** (lead ruling 2 on v5.1; arch §3.3). Cell discharged to < 0.1 V (FX-LOAD); FX-DIP power-up; **cool + fan held for the whole run** at 20 VAC, Wi-Fi RX continuous. (a) Governor on, UX build: six 60 s ACTIVE touch sessions (FX-touch or test build) spread over the first 20 min. (b) Governor off, same six sessions at full backlight. (c) Governor off, backlight held full (no timeout, test build). (d) Repeat (a) in heat + fan, and with the backstop calling (FX-NTC 2 °C). | (a) **ready ≤ 23.3 min**, CHG_INH_HW never asserted. (b) **ready ≤ 30 min**; total CHG_INH_HW time = total bright time ± 2 s; **no M17/A23** (charge-allowed time < 30 min). (c) charging stops while bright; **no M17/A23** raised for the inhibited time (firmware counts charge-allowed time only); ready follows ≤ 23.3 min after the backlight dims. (d) CHG_INH_HW never asserted; ready ≤ 23.3 min. All: **no call delayed or dropped**; relay timings as R1. |
| P13 | **The inhibit can never block a call or the backstop** (arch §2.2.1). FX-SH: (a) CHG_INH_HW output forced asserted; (b) forced released; (c) each input tap (DRV_KS, DRV_KG, BL_HI) shorted to ground and to V_SYS at the gate side of its 100 kΩ; (d) the gate's supply shorted (after its 100 Ω). In each: a heat, cool, cool + fan and fan-only call, a backstop call (FX-NTC 2 °C, MCU halted), and a C-only loss. | Every call and the backstop operate and release exactly as in R1/BS5 (FX-RC timings within R1 limits); ARM, BS_EN and the sequencer unaffected; DRV_KS and DRV_KG levels unchanged by the tap faults (≤ 50 mV shift). V_SYS ≥ 3.15 V in (d). (a) no charging, M17 after 30 min, `F_CHG_INH_HW` ≤ 3 s after a mismatch; (b) `F_CHG_INH_HW` in cool + fan at > 45 % backlight; VA ≤ 4.5 VA. C-only loss: terminals ≤ 1.80 s (P4). |
| P14 | **Coil-rail independence (v7; arch §2.1, §5.4, §5.10 row 20).** (a) FX-DC CH1 on V_SYS, V_bus floating (CH2 off, no AC): a test build sets ARM and every request; FX-SH forces each low-side driver on in turn. (b) CH2 on V_bus at 24 V, cool + fan held; CH2 stepped to 0 V; then ramped back. (c) With 24 VAC: CR_EN forced off (FX-SH) during heat + fan. (d) RAIL_DROP: read, cleared by address 14 while RAIL_OK, then cleared while RAIL_OK = 0. | (a) **no relay operates** (FX-RC), CR_EN = 0, RAIL_OK = 0: V_SYS and the cell cannot power a coil. (b) every coil released ≤ 10 ms after V_CK/V_CH fall below the hold; RAIL_DROP set; on return the sequencer re-kicks in order. (c) every terminal de-energised ≤ 10 ms after CR_EN falls; RAIL_DROP; no reset; the call re-runs when CR_EN is released. (d) clears only while RAIL_OK = 1. |

### 6.2 No-call on electronic inputs (N1–N2)

| ID | Test | Pass/fail |
|---|---|---|
| N1 | W1, Y1 and G on every FX-E setting. All non-call states: boot, power cycling, PCT, **dynamic PCT (every relay actuated with K_M open)**, **backstop self-test**, BLK_TEST, OTA, P3 ride-through, P4 shutdown, P7 self-test, another channel's kick and release. | **0 detects** (threshold and fast) over 1 h per corner. Induced voltage across Rn ≤ 50 % of the lowest threshold (≤ 1.8 V rms on E4). |
| N2 | Off-state current into each non-calling terminal, all paths at once (TS string, sense strings, open contacts, TVS, R–C sense), at 30 VAC and 40 °C board ambient: K_M open; K_M closed with another channel calling; **W1 measured with K_S selecting Y1** (cooling) and Y1 with K_S selecting W1; coil-continuity bias on and then disabled (test build). | **≤ 8.0 µA rms**, with the §3.5 guard band: reading ≤ 7.2 µA (arch §5.7 predicts ≤ 6.1 µA). The bias on/off difference ≤ 0.5 µA (it must add nothing). The method and the FX-REF check are recorded. |

### 6.3 Interlock, PCT, open-load and status register (I1–I10)

| ID | Test | Pass/fail |
|---|---|---|
| I1 | 1000 W1 ↔ Y1 changeovers per corner (with and without G requested), with FX-RC on K_M, K_C, all four K_S contacts, the Rh_sw and HC nodes, and the W1 and Y1 terminals; FX-E fast detectors on both terminals | **0 instants with W1 and Y1 both energised.** **K_S changes only while K_M and K_C are undriven and RH_DEAD ∧ HC_DEAD have held ≥ t_bbm** (TRANSFER_OK; Rh_sw and HC dead on FX-RC); K_C closes only after KS_POS = SEL ≥ t_bbm. **Every sequencing interval measured ≥ 50 ms**, within 51–69 ms (the single t_bbm, arch §5.3). K_S contacts never change state while K_C is closed or Rh_sw/HC is live. With G requested: **G gap ≤ 0.30 s** per transfer (= R15). |
| I2 | Firmware requests W1 and Y1 together (test build); then REQ_W1 and REQ_Y forced high together by FX-SH | no call (each feed term excludes the other); no relay other than K_M operates, and K_M only if G is also requested |
| I3 | *(retired v6: TPSI3050 gate discharge. The relay equivalent is R10.)* | — |
| I4 | **TEST-mode t_bbm self-test** (M10). Nominal; timing capacitor at −15 % (FX-SH); then −25 %. | Nominal and −15 %: **measured ≥ 50 ms**, self-test passes, firmware agrees with the scope within 1 ms. −25 %: firmware measures < 50 ms → M10, ARM refused; **the backstop still calls** with FX-NTC cold. No terminal current above N2 during the test. |
| I5 | **PCT signatures** (arch §5.6): healthy; K_C jumper (LATCH_M5); K_G jumper (LATCH_M5); K_M jumper (LATCH_M5b); open load per terminal; no AC; R/C swapped; detector clamp stuck | PERMIT and the latched fault match the arch table in every case. **K_M never closes** on an M5, M5b, no-AC or stuck-clamp signature, **backstop included** (FX-NTC cold during each). Open load (M16): BLOCK_x only; the master closes for another channel's call. |
| I6 | **Absent channel** (Sun Peaks): G with PRESENT = 0 and nothing connected; then 24 VAC applied to the absent G terminal through 1 kΩ | no fault, **CG still reads "seen"** (string ratio, arch §5.6), no false LATCH_M5. Voltage on the absent terminal → commissioning fault, ARM refused. |
| I7 | **Open-load and external-energy discrimination** (TS_x, TS_HI_x; M16 = T-F16; arch §5.6 v6.1). Each channel, with 1, 2 and 3 present channels: load = FX-C1/C2/C3, E1–E4, **E5 (1 MΩ)**, open (FX-H open-link). Record the TS string node peak as a fraction of V_RC for every case. | W1 and G: coils and E1–E4 → TS = 0, TS_HI = 0 ("loaded"); open → TS = 1, TS_HI = 0 → `F_OPEN_x`; open-terminal level **≤ 30 % of V_RC** (TS_HI margin). TS margin: open ≥ 2 × threshold, loaded ≤ 0.5 × threshold. E5 recorded (defines the high-impedance limit). **Y1 open reads TS = 0 ("loaded") at idle: expected** (no bias path with K_S at rest; arch §5.6); recorded, no `F_OPEN_Y1`. **Scope:** an open G blocks only G; an open W1 blocks W1 **and the backstop** (BS_BLOCKED, = BS15). TS_HI = 1 never seen in this test. |
| I8 | *(retired v6: adapter)* | — |
| I9 | **Status register, attribution and addressed-clear selectivity (R4, R5; arch §5.8).** (a) Boot latch test with BACKSTOP_TRIPPED already set by a prior backstop call. (b) Integrity bits: chain data line held high, then low (FX-SH). (c) For each channel: FX-SH jumper switched across its contact during another channel's call (M6), and its coil link opened while commanded (M7). (d) R–C interrupted mid-call (FX-DIP, 2 cycles and 0.5 s). (e) **Selectivity:** with every latch set by BLK_TEST (V_KS_FAULT included, v7.1), each address 1–15 issued alone; then address 0. (f) Each address bit stuck high and low (FX-SH), boot latch test. | (a) firmware log shows **TRIPPED read and written to NVS before BLK_TEST**; every latch then reads set; the firmware clears **one address at a time** and after each **exactly that latch** reads clear (TRIP_PFHOLD at address 10, while every installer latch stays set); then all clear. (b) `F_READBACK_HW`, ARM refused. (c) exactly the expected M6_x or M7_x bit (6 bits); no other channel's bit; firmware's scope matches arch §5.9. (d) if M6 bits set they span ≥ 2 channels or GAP is set, and firmware classifies `F_AC_INTERRUPT`; never a single-channel short. (e) each address clears its own latch and no other (register dump after each; 15 clears only V_KS_FAULT); 0 clears nothing. (f) the boot selectivity test detects the redirection: `F_READBACK_HW`, ARM refused; no clear reaches a latch whose own gate is closed. |
| I10 | **Per-address clear gating (R4).** (a) With ARM = 1 and a call on, BLOCK_G set by FX-SH, then address 3 issued, then its decoder output held high (test build). (b) Address 11 held high through a P3 dip. (c) Address 11 issued while AC_FAIL is asserted. (d) **Address 12** issued while BS_EN = 1, then held high through a backstop call; BS_FAULT set (FX-NTC open) and **address 13** issued with the NTC still open, then after it is restored. (e) Address 14 issued while RAIL_OK = 0. (f) Address 2 (BLOCK_Y1) and address 10 each issued with TRIP_PFHOLD, LATCH_M5b and BACKSTOP_TRIPPED all set. (g) **Address 15** issued with V_KS_FAULT set (R14) while ARM = 1, then with ARM = 0. | (a) BLOCK_G stays set while ARM = 1; clears only after ARM falls. A held output is found by the next boot latch test (`F_READBACK_HW`). (b) GAP and `Y_PF` clear on recovery; `F_READBACK_HW` at the next boot. Y still waits for min-off. (c) GAP and `Y_PF` stay set. (d) TRIPPED does not clear while BS_EN = 1; a held output is found at boot; BS_FAULT does not clear while the cause is present, clears afterwards. (e) RAIL_DROP stays set. (f) address 2 clears only BLOCK_Y1; **address 10 clears only TRIP_PFHOLD**; no broad clear exists. (g) V_KS_FAULT stays set while ARM = 1; clears with ARM = 0; COOL_FEED stays off until BLOCK_Y1 is also cleared. |
| I11 | **Kick-queue status (v7.1, Q-K1; arch §2.2.2).** (a) Cool + fan call start and a heat ↔ cool transfer with G, chain read on demand every 10 ms (test build). (b) Four relays requested together (test build, as B8). (c) KICK_BUSY forced high (FX-SH, arbiter output) at idle, then a call requested; then FX-NTC cold. (d) Arbiter forced "free" (FX-SH): call start. | (a), (b) KICK_BUSY high during each kick (150–180 ms), KICK_WAIT high while a drive waits; **no M7 or M6 trip from a queued kick** (windows run from each relay's own kick start); every requested relay shows its sense within **≤ 0.75 s** of its drive. (c) no relay operates (fail-off), no terminal energised, the backstop does not heat; firmware raises **`F_KICK_ARB`** within 2 fast ticks and the "backstop cannot heat" message. (d) kicks overlap; envelope as the arbiter-failed row (B8, P1(e)); firmware may not detect it (recorded). |

### 6.4 Watchdog, reset and UVLO (W1–W6)

TPS3430 strapped SET0 = SET1 = 1: tWDL 680–920 ms, tWDU 1360–1840 ms; only a
**falling** WDI edge is a kick [datasheet: arch S19]. Contract (arch §5.4): one
10–100 µs high pulse per tick, falling edges 950–1300 ms apart. Every W test
captures WDI, WDO, ARM, Q_ARM, every relay drive and FX-RC.

| ID | Test | Pass/fail |
|---|---|---|
| W1 | CPU halted (debugger) with LEDC/RMT still running and cool + fan on (and, separately, heat + fan); then WDI forced **stuck high**, then **stuck low** (FX-SH). Repeat with FX-NTC stepped to 2 °C during the halt. | Y1, W1 and G terminals de-energised **≤ 1.85 s after the last falling edge** (1.84 s + 20 µs + t_rel); after a cooling call **K_S returns to W1 dry ≤ 136 ms after WDO** (arch §5.12, recorded). ARM stays clear until the re-arm sequence. With FX-NTC cold: **the backstop calls W1** (after K_S release and t_bbm), 0 W1+Y1 overlap. |
| W2 | Test builds: edges every **600 ms** (early); every **1900 ms** (late); PWM on WDI at 2 Hz and 0.5 Hz; a **doubled pulse** (two falling edges 1 ms apart) once | WDO and a trip in each case |
| W3 | 100 power-on cycles (FX-DIP, 10 s off) and 100 brown-outs through the rail supervisor (cell isolated), every relay drive and FX-RC captured (M2) | **0 relay contact closures** during the transitions (FX-RC); FX-E fast detector 0 events |
| W4 | Calls on for 8 h, normal operation, edge spacing logged | call held; every falling edge **950–1300 ms** after the previous; 0 WDO |
| W5 | The boot self-test deliberately misses one kick | WDO observed; ARM clears and is refused until the self-test passes |
| W6 | **Contract corners**, 1000 kicks each: edge spacing 950 ms; 1300 ms; pulse width 10 µs; 100 µs | 0 WDO in every case |

### 6.5 Relay block (R1–R16)

Relay **electrical life is unverified for the application.** The parts in arch
§5.1 are candidates. Qualification is the Gate 2 maker enquiry **plus R13**,
a life test at the real load, before the BOM is frozen. Operation counts from
the other tests are recorded for information only.

| ID | Test | Pass/fail |
|---|---|---|
| R1 | **Operate and release with the fitted clamps.** Each DUT relay, 100 operations, contacts on their default loads, kick at **V_CK 4.85 / 5.15 V**, hold at **V_CH 3.32 / 3.52 V** (coil rail, arch §5.4), 23 °C and 40 °C, coil cold and after 1 h held. | Operate: K_M, K_C, K_G ≤ 10 ms; **K_S ≤ 10 ms + NO bounce ≤ 2 ms** [datasheet: arch S30, S35, S36] at V_KS kick 11.64 V and 12.36 V. **Release with clamp: K_M, K_C, K_G ≤ 10 ms (t_rel); K_S (diode only) ≤ 35 ms, and release + NC bounce ≤ 45 ms** (< t_bbm min 51 ms). V_KS: kick 12.0 V ± 3 % for ≥ 150 ms, then hold 6.6 V ± 3 %. Voltage drop across NO2 and NC2 carrying the K_C coil current at 3.42 V hold recorded (≤ 50 mV [design limit]; the contact carries but never switches it). Bounce recorded. Release check window (t_rel + t_seen) ≤ 32 ms. |
| R2 | **Kick and hold at the margins.** Each relay held 1 h at **V_CH = 3.32 V** (3.42 V − 3 %, forced via the feedback divider) at 40 °C ambient with a hot coil; then V_CH stepped 3.42 → 3.32 V while held; kick into each coil at V_CK 4.85 V. **K_S:** held 1 h at **V_KS = 6.40 V** (6.6 V − 3 %) at 40 °C, coil hot; kick at 11.64 V into a hot coil. | No dropout and no chatter (FX-RC); every relay operates on its kick. Hold voltage ≥ **66 %** of rated at the coil pins recorded (K_S: ≥ 0.53 UN). |
| R3 | **Sequencing capture.** Heat start, cool start, fan start, fan + heat, heat → cool, cool → heat (each with and without G), end of each call; FX-RC on every contact, the Rh_sw and HC nodes, and an AC current probe on the R lead. | K_M closes ≥ 50 ms before K_C or K_G (kick queueing may add ≤ 180 ms, recorded); K_S stable ≥ 50 ms before K_C closes; **K_S changes only after K_M and K_C have released and Rh_sw and HC have been dead ≥ 50 ms**; K_M opens ≥ 50 ms after the last channel drive drops; all intervals within 51–69 ms. **K_M and K_S never make or break load current in normal operation** (R-lead current ≤ N2 level at their transitions). |
| R4 | **Zero-overlap fuzz.** Test build: 10 000 random REQ_W1 / REQ_Y / REQ_G / BS (FX-NTC switched) events, intervals 0–200 ms, including simultaneous edges. | **0 instants with W1 and Y1 both energised** (FX-E fast detectors on both, FX-RC); 0 M4 trips (sequencer healthy); 0 K_S transitions with K_C closed **or with Rh_sw or HC live**. |
| R5 | **Weld and idle detectors.** (a) K_C, then K_G, then K_M jumpered at idle (FX-SH). (b) Same jumper with FX-NTC cold. (c) **Release check:** a K_C jumper switched in by an FX-SH relay synchronised to the K_C drive drop, at the end of a W1 call and of a Y1 call. (d) addressed clear 4 with the jumper still fitted. (e) Sun Peaks wiring (no G) with no jumper. (f) TVS across K_C shorted (M14). | (a) LATCH_M5 (K_C, K_G) or LATCH_M5b (K_M) within ≤ t_seen of the detector enable; **no relay closes**; `F_STUCK_ON` / `F_MASTER_SHORT`. (b) **the backstop does not close K_M**; BS_BLOCKED = 1. (c) LATCH_M5; **K_M opens; the terminal de-energised ≤ 80 ms after the drive drop** (calculated 79 ms). (d) the latch sets again within t_seen. (e) **no false LATCH_M5** over 24 h (string ratio). (f) as (a). |
| R6 | **Coil open (M7).** Open-link in each coil (FX-SH): (a) at idle; (b) then a call that needs it; (c) K_C open with FX-NTC cold. | (a) COIL_OK_x low ≤ 1 s; the next dynamic PCT names the relay. (b) M7 ≤ 32 ms after the drive; BLOCK per scope: K_C → W1 and Y1; K_G → G; K_M → all; **an unrelated channel is not blocked**. (c) the backstop cannot heat; BS_BLOCKED or the HA message "backstop cannot heat" raised from COIL_OK_KC. |
| R7 | **K_S stuck.** (a) K_S coil open (rests on the W1 side): cool request. (b) K_S held operated (Y1 side) by the FX-SH external coil supply with its drive low: heat request; then FX-NTC cold. (c) KS_POS read at idle for (a) and (b). (d) **Broken guide** (load and coil-feed pairs disagree; not a single fault for a type A relay): NO1 jumper switched in during a heat call. (e) **NO1 (Y1) weld stand-in:** K_S held operated by the external supply **and** the drive low, heat request and FX-NTC cold. (f) **NC1 (W1) weld stand-in:** K_S coil open, cool request. (g) **NO2 weld stand-in**: K_S held operated, heat request. (h) **NC2 weld stand-in:** K_S coil open, cool request. | (a) K_C unfed (COOL_FEED reaches NO2 only) → **no contact closes onto Y1**; M7 ≤ 32 ms; BLOCK_Y1 only; W1 and the backstop still work. (b) K_C unfed via NC2 → no heat; M7; BLOCK_W1 → BS_BLOCKED; **Y1 never energised** by heat or the backstop. (c) KS_POS reports the stuck position. (d) TS_Y1 seen during heat → M6 ≤ 60 ms; all blocked. (e)–(h) the guided-contact consequence of arch §5.3's table: (e), (g) no heat or backstop call, M7, BS_BLOCKED, Y1 never energised by heat; (f), (h) no cooling, M7, BLOCK_Y1, heat works. **W1 and Y1 never both energised.** The relay's own guidance (a weld really holding the other contacts ≥ 0.5 mm open) is the manufacturer's EN 61810-3 claim and is **not tested here**. |
| R8 | **ARM supply removal.** With ARM = 0 (and the backstop idle): FX-SH forces, one at a time, the V_KS enable, the K_G drive, Q_KC, the K_M low side and COOL_FEED's driver on. Then WDO fired during cool + fan. | **0 terminal energisations** with ARM = 0: N_PWR (Q_ARM) is off, so K_G, COOL_FEED and the K_M normal term have no supply; HEAT_FEED's normal term is low. A forced V_KS enable may move K_S dry with K_M open (recorded; firmware flags KS_POS ≠ SEL). WDO: N_PWR off; K_C, K_G and K_M release ≤ 10 ms after WDO; Y1 and G de-energised ≤ 1.85 s from the last kick (= W1); K_S back at W1, dry, ≤ 136 ms after WDO. |
| R9 | **Dynamic PCT** (boot and daily) and **KS_POS**, one relay at a time (no two kicks, arch §5.6). Then a test build that requests the dynamic PCT while BACKSTOP_CALL = 1. | Each relay operates and releases with K_M open, and MS / CC / CG / KS_POS change and return as arch §5.6 states; **no terminal energised** (FX-E 0 detects, current ≤ N2). Refused while BACKSTOP_CALL = 1. |
| R10 | **V_SYS collapse (M2)** during cool + fan and during heat, 100 repeats each: (a) the supervisor sense input forced below 3.10 V (FX-SH; AC and the coil rail stay up, so only the logic path acts); (b) 24 VAC removed with the cell link open (logic and coil rail both fall). (c) As (a) during cooling with **C_KS open**, then with the **V_KS output shorted** at the instant of the force (the in-model K_S-supply faults). | K_M, K_C and K_G contacts open ≤ **10.1 ms** after the supervisor trips. (a), (b): **W1 pulse 0** (no FX-E fast detect on W1; NC1 makes only after K_C is open; C_KS holds K_S ≥ 20 ms). (c) **W1 pulse ≤ 10 ms**, then BLOCK_Y1 latched (M7 or V_KS_FAULT; case (a) only, where V_SYS stays up to hold the latch); **> 10 ms is a fail and a stop**. **0 W1+Y1 overlap** in every case. |
| R11 | **M4 injection.** The transfer gate is bypassed by the R11 FX-SH test switch (the healthy path cannot produce the edge); then FX-SH forces a V_KS enable edge while K_C is driven (heat call, then cool call). | TRIP_M4 ≤ 20 µs; K_C contact open ≤ 10 ms; ARM cleared; backstop blocked; INSTALLER re-arm. **W1 and Y1 never both energised** (force-guided NO1/NC1; K_C's feed runs through K_S NO2/NC2, so K_C loses its feed while K_S is between positions). Whether K_S broke current before K_C opened is recorded (FX-RC). Without the bypass the forced edge is refused (TRANSFER_OK false): recorded. |
| R12 | **M6 injections** (FX-SH jumper switched in by a relay). (a) K_G closed during heat: removed before the post-trip PCT, then left in place. (b) K_C closed during a G-only call. (c) Wrong terminal at call start (NO1 jumper during a heat start). (d) GAP set (FX-DIP 2 cycles) during the injection. | Trip ≤ **32 ms** for (a), (b); ≤ **60 ms** for (c) (the §5.11 "unrequested terminal ≤ 60 ms, once" bound); TRIP_M6 drops K_M at once. (a) removed → G-only scope (`F_STUCK_ON_G`, ACK), W1 re-arms; left → M5 signature → all blocked. (b), (c) all blocked, backstop included. (d) `F_AC_INTERRUPT` (AUTO, ≤ 3 in 24 h). |
| R13 | **Relay life qualification at the real load (v7, F6; arch §5.1).** Not a Gate 5 bring-up test: a separate run on dedicated samples before the BOM is frozen. Samples: **3 × K_C/K_G part** (Finder 40.31 sensitive), 2 switching **FX-C1** (contactor coil) and 1 switching **FX-GV** (gas-valve substitute), each with the production contact TVS and clamp; **1 × K_S** (50.14) whose NO2/NC2 carry the K_C coil feed and change state every 10th cycle (dry, as in service). 24 VAC, cycle **6 s** (2 s on, 4 s off), contacts switched as in service (K_C makes and breaks the load; a K_M stand-in stays closed). ≥ **300,000 cycles** (≈ 21 days); continue to 1 × 10⁶ (≈ 70 days) if the schedule allows. Every cycle: load current present (make) and absent ≤ t_rel after the drive drop (break). Every 10,000 cycles: contact voltage drop at load current, release time, bounce; K_S NO2/NC2 drop at the 3.42 V K_C coil current. Behind FX-LIM; unattended running needs the lead's separate approval of an unattended procedure, otherwise attended sessions only. | **Pass:** every sample reaches **300,000 cycles** with **0 failures to break** (weld or late release > 10 ms), **0 failures to make**, contact drop within the maker's limit (Gate 2; enquiry) and release ≤ 10 ms throughout. Any failure → that part is not qualified; the result goes to the lead (the relay choice may change). n = 3 is a screening test, not a statistical life claim: the statistical figure comes from the maker enquiry. Until R13 passes, relay life stays "unverified for the application". |
| R14 | **V_KS faults** (FX-SH V_KS force), each during a cool + fan call and at idle, 20 repeats: (a) boost enable held off; (b) V_KS output shorted (0.1 Ω); (c) V_KS driven to 15 V through 100 Ω; (d) Q_ARM cleared (W1 fault injection) during cooling; (e) cool request with V_KS held off from the start. (f) **ACK re-arm (v7.1, Q-K2)** after (b) with the short **still fitted**: ARM = 0, address 15, address 2, dynamic PCT; then the same with the short removed. | (a) V_KS_PG falls → COOL_FEED off → K_C contact open **≤ 10 ms** after V_KS_PG; K_S releases ≥ 10 ms after K_C (C_KS); **W1 pulse 0**; M7 → BLOCK_Y1 only. (b) K_C open ≤ 10 ms after V_KS_PG; **W1 may see HC ≤ 10 ms** (arch §5.3 residual), recorded; no W1 + Y1 overlap; no damage to the boost (it must current-limit). (c) OVP holds V_KS ≤ 14.4 V at the coil. (d) as (a). (e) K_S never operates; no Y1; M7 → BLOCK_Y1; heat and backstop unaffected. (f) fault fitted: the dynamic PCT's K_S step **re-sets V_KS_FAULT with no terminal energised** (FX-E: 0 detects on W1 and Y1), BLOCK_Y1 set again, no cooling call follows; removed: both clear, the PCT passes, cooling resumes after min-off. |
| R15 | **Heat ↔ cool transfer (v7, F1; arch §5.3, §5.12 transfer phases).** 200 transfers each way with **G requested** (MI wiring) and without G; FX-RC on K_M, K_C, K_G, all four K_S contacts and the Rh_sw and HC nodes; FX-CM on FX-C3 (the G load). (a) Healthy. (b) **Late release**: a K_C jumper (FX-SH) switched in at the K_C drive drop, then a K_M jumper. (c) **Sense faults**: RH_DEAD forced "live", then HC_DEAD forced "live"; then each forced "dead" (stuck) with the jumper of (b) fitted. (d) A transfer requested while AC_FAIL is asserted. | (a) **no terminal energised while KS_POS changes**; K_S moves only after TRANSFER_OK (K_M and K_C undriven, Rh_sw and HC dead ≥ t_bbm); TRANSFER_PENDING visible; **G gap ≤ 0.30 s** (predicted, arch §5.5) at the G terminal, and FX-C3 drop-out recorded (a fan relay may or may not drop in that gap); the new side closes per R3. (b) **transfer refused** (TRANSFER_OK stays false); LATCH_M5 by the release check; **K_S never moves**; 0 W1+Y1 overlap. (c) forced live → transfer waits, no M4, `F_READBACK_HW` from the PCT signature; stuck dead with a jumper → K_S may move, but K_C's feed via NO2/NC2 and force guidance keep **W1+Y1 overlap 0** and M4 or LATCH_M5 trips; recorded. (d) no close during AC_FAIL; the transfer completes after it clears. |
| R16 | **Contact clamp on release** (was R13 in v6.2). K_C releasing hot FX-C1 and FX-C2 at 30 VAC; K_G releasing FX-C3; 100 releases each. | Peak voltage across the opening contact ≤ the TVS maximum clamp voltage (Gate 2 part) and ≤ the relay's rated contact voltage. Waveforms recorded (no arc measurement claimed). |

Note on R10: FX-DC is not connected while 24 VAC is present (§3.2). The
collapse is produced by the FX-SH force on the supervisor sense input (case a),
or by removing 24 VAC with the cell link open (case b).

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
| BS5 | **Independence from the MCU.** Cold applied with the MCU (a) halted by the debugger; (b) held in reset (EN low); (c) running an erased/blank image; (d) in a WDO reboot loop (test build); (e) running normally. | In every case **the backstop calls W1**: K_M then K_C after t_bbm (kicks serialised); W1 energised within ≤ 250 ms of BS_REQ [design limit: t_bbm + one queued kick slot + operate]; BACKSTOP_TRIPPED set; BS_PWR = 1; normal channels off in (a)–(d). Ends when NTC1 is warmed past 5 °C (set 7 °C): K_C opens, then K_M after t_bbm. |
| BS6 | **Y never closes.** During a backstop call: (a) test build sets REQ_Y and clears REQ_W1; (b) FX-SH forces the K_S drive high; (c) FX-SH forces COOL_FEED's driver on; (d) K_S held operated by the external coil supply. | **Y1 never energised** in any case (FX-E 0 detects on Y1, 0 FX-C1 pickups). (b): K_S does not operate: BS_CALL holds SEL_d low, SEL changes only on TRANSFER_OK, and V_KS needs SEL; recorded. (d): K_C unfed via NC2 → W1 also off (M7, recorded): fail-off, not a wrong call. |
| BS7 | **Every block term** (arch §6.3), one at a time: LATCH_M5, LATCH_M5b, TRIP_M4, TRIP_M6, TRIP_M8 (BLK_TEST or the R5/R11/R12/T-F9 injections), BLOCK_W1 (open W1), TRIP_PFHOLD, BS_FAULT, HOT1, HOT2, OPEN1, OPEN2, NTC2 warm, BS_DISABLE, PCT_VALID low (power-up), V_SYS below 3.10 V, CR_EN low, BS_TEST window. Each FAULT_SUM term is applied with **Q_BS1's gate forced on** (FX-SH) as well, to show FAULT_SUM2 opens Q_BS2, and with Q_BS2's gate forced on, to show FAULT_SUM1 opens Q_BS1. (a) Term set, then cold. (b) Backstop calling, then term set. | (a) **no close**; BS_BLOCKED = 1 for every fault, latch and configuration term (arch §6.4); not for NTC2 warm, PCT_VALID or the BS_TEST window, which are visible through NTC2_CONFIRM and BS_TEST_ACTIVE. (b) the call ends: BS_PWR removed ≤ 1 ms and contact open ≤ 11 ms for the latched faults and HOT/OPEN terms, **with either gate forced on** (the other series switch acts); NEWCLOSE_OK (AC_FAIL) does **not** end a held call (P3(h)). |
| BS8a | **Confirm boundary (v7, F8 split).** NTC1's SR latch forced "cold" (FX-SH, the NTC1 fail-cold fault) with NTC2 at 2 °C → call; NTC2 then stepped up through **7.0 °C** in 0.1 K steps every 10 s. | The call ends when NTC2 crosses **7.0 ± 0.25 °C-equivalent** (NTC2_CONFIRM falls): BS_PWR removed ≤ 1 ms, K_C open ≤ 11 ms; **no BS_FAULT** (a normal end); BS_REQ stays 1 (firmware alarms: BS_REQ with NTC2 warm, arch §6.5). Bounds a fail-cold NTC1 in a warm room. |
| BS8b | **Fail-on cut-out (M22) through two independent series switches.** NTC1's SR latch forced cold and NTC2_CONFIRM's output forced "cold" (FX-SH), so a call runs: (1) NTC1 stepped up through 30 °C; (2) **Q_BS1's gate forced on** (BS_EN stuck on) and NTC2 stepped up through 30 °C; (3) **Q_BS2's gate forced on** (BS_PERMIT2 stuck on) and NTC1 stepped up through 30 °C; (4) one comparator package's outputs forced (FX-SH), then the other. | **BS_PWR removed ≤ 1 ms** after the HOT crossing, K_C contact open **≤ 11 ms**, in every case: (2) by **HOT2 → Q_BS2**, (3) by **HOT1 → Q_BS1**: neither cut-out depends on BS_EN alone. BS_FAULT latched; M22 (`F_BACKSTOP_FAILON`), INSTALLER; no further call until address 13 (service menu) with the cause removed. The other package bounds a forced package in every case. |
| BS9 | **BACKSTOP_TRIPPED latch.** (a) A 30 s backstop call with the MCU in reset throughout; then the MCU released. (b) Address 12 issued during a call. (c) Total power loss after a trip. | (a) TRIPPED set and held through the reset; firmware reads it, **persists it to NVS, sends it to FX-WS (HA "backstop has tripped"; best effort, recorded)**, then clears it with address 12. (b) not cleared (BS_EN = 1). (c) lost with power (documented limit); the NVS copy exists only if firmware read it earlier. |
| BS10 | **In-service self-test (v7, F3; arch §6.5).** (a) BS_TEST edge at 23 °C, idle: capture phase A (0–100 ms), phase B (100–200 ms) and the ≥ 10 s lockout. (b) BS_TEST edge with **BS_REQ = 1** (FX-NTC 2 °C on NTC1 only, NTC2 warm), and with a backstop call running. (c) **Cold arrival:** FX-NTC stepped to 2 °C on both 50 ms into the window, and 150 ms into it. (d) BS_TEST stuck high; BS_TEST at 10 Hz for 60 s with cold applied. (e) Series injection switch stuck open; parallel switch stuck closed (FX-SH); each at 23 °C idle, during cool + fan, and with cold applied. (f) The self-test run during cool + fan. | (a) phase A: BS_REQ, NTC2_CONFIRM and **BS_PERMIT2 = 1 with BS_PWR = 0**; phase B: HOT1, HOT2 set, **BS_PERMIT2 = 0**, SR latch reset; **BS_REQ forced back to 0 at the window end**; **no relay operates**, BS_CALL and M22 stay 0; firmware passes the test. (b) refused (BS_TEST_ACTIVE stays 0); a running call continues. (c) **never cancelled**: BACKSTOP_CALL asserts **≤ 0.25 s after the window ends**, then W1 per BS5. (d) one test only; at 10 Hz a cold call starts within ≤ 0.25 s of each window end. (e) stuck open: **INJ_ON = 1** outside the window, BS_REQ outside the window → M21 alarm; NTC2 still prevents a call while warm; **cooling is not interrupted** (BS_CALL = 0 while NTC2 is warm); with cold applied the call still runs. Stuck closed: INJ_ON, HOT at room temperature → M21 (frost inhibited and visible); cooling unaffected. (f) cooling uninterrupted: COOL_FEED, K_S and the Y1 terminal unchanged (FX-RC). |
| BS11 | **Cooling → backstop.** Cool + fan running; NTC1 and NTC2 stepped to 2 °C. | COOL_FEED off at BS_CALL; K_C opens ≤ 10 ms; **K_S releases ≥ 50 ms after K_C's drive drops; K_C closes on W1 ≥ 50 ms after K_S's drive is stable**; 0 W1+Y1 overlap; K_S never switches current; firmware restarts compressor min-off. |
| BS12 | **BS_DISABLE.** Jumper fitted; cold applied. Then admin "frost disable" in firmware with the jumper removed; cold applied. | Jumper: no call; BS_DISABLE = 1; BS_BLOCKED; persistent HA warning. Firmware frost-disable: **the backstop still calls.** |
| BS13 | **Power-up.** Power applied with cold set: (a) healthy board; (b) K_C jumper fitted (FX-SH); (c) W1 lead open; (d) a sense comparator (MS) forced "not seen". | (a) no close until **PCT_VALID** sets (the healthy idle signature held ≥ 100 ms, arch §5.6), then the backstop calls. (b) LATCH_M5 before PCT_VALID → **never calls**; BS_BLOCKED. (c) BLOCK_W1 → no call; BS_BLOCKED. (d) PCT_VALID never sets; **no call**; BS_BLOCKED after 1 s. |
| BS14 | **Hold-up interaction.** Backstop calling, C-only loss | = P4(i): ended ≤ 1.80 s by CR_EN (path b) or TRIP_PFHOLD, whichever first; the cell carries no backstop load; no call during the ride-through after AC_FAIL other than the one already held |
| BS15 | **Open W1 (UX v7 (a)).** W1 lead opened at FX-H at idle; then during a backstop call. | Idle: TS_W1 → M16, BLOCK_W1, BS_BLOCKED, `F_OPEN_W1` within one PCT tick. During a call: not detected until the call ends (documented limit, arch §6.6); then as idle. |
| BS16 | **Address 10 releases only the post-brown-out hold (HD-17, arch §5.8, §6.8).** (a) Backstop calling (cold); C-only loss until TRIP_PFHOLD sets; AC restored; with LATCH_M5b also set (BLK_TEST or its R-row injection) the firmware issues address 10 after AC good ≥ 1 s. (b) As (a) without LATCH_M5b. (c) Address 10 issued while AC_FAIL is still asserted, and while PF is forced (FX-SH). (d) Decoder output 10 forced stuck high (FX-SH), then a 0.5 s and a 2 s C-only loss with cold applied. (e) Every other address (1–9, 11–14) issued with TRIP_PFHOLD set. | (a) TRIP_PFHOLD clears; **LATCH_M5b and every other latch stay set**; BS_BLOCKED stays 1; no call. (b) TRIP_PFHOLD clears; the backstop resumes (W1 energised ≤ 250 ms after the clear, normal sequencing). (c) **no clear** in either. (d) TRIP_PFHOLD releases as AC_FAIL clears (no 1 s qualification; recorded); the boot selectivity test (I9) reports `F_READBACK_HW`. Terminals ≤ 1.80 s after each cut (P4). (e) **TRIP_PFHOLD stays set** for every other address. |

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
| T-F9 | P | M8 | **Threshold injection only** (comparator proof, no real fault; runs first, separately): test current into the bus OC comparator (> 5 A peak equivalent) | trip ≤ 10 µs; K_M drive dropped; INSTALLER |
| T-F9R | P | M8 | **Real fault, only after the §7.1 coordination record is complete and signed:** FX-SHORT from W1, then Y1, then G to SRC-COM during that channel's call, at 24 and 30 VAC, behind FX-LIM. 5 repeats each. | M8 trip ≤ 10 µs after the current crosses 5 A; **K_M contact open ≤ 10 ms later**; peak and I²t recorded and within the §7.1 envelope; FX-LIM need not act; no damage (visual, then an I5 PCT and R1 re-check); INSTALLER |
| T-F10 | — | — | *(retired v6: MOSFET overshoot; the contact clamp is R16)* | — |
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
| T-F17 | X (out of model) | §5.10 row 21 | **External bridge** (arch §5.11): at idle, FX-H jumper from Rh to W1, then to Y1, then to G, outside the DUT (1 kΩ ≥ 5 W in series to limit the bench current). (b) **Partial bridge** with the terminal open: series resistor chosen from the Gate 2 string impedance to put ≈ 40 % and then ≈ 60 % of V_RC on the terminal (≥ 1 MΩ, so ≤ 35 µA). (c) Rh→Y1 bridge held, then FX-NTC cold. | (a) **TS_HI_x = 1** with K_M open → **`F_EXT_ENERGISED`** naming the terminal, **never `F_OPEN_x`**; ARM refused, INSTALLER; any coincident LATCH_M5/M5b recorded and attributed to the bridge; Rh→W1: K_S never moves (HC live); the DUT does not claim to switch it off; no damage; no other call. (b) ≈ 40 % → TS = 1, TS_HI = 0 (M16 for W1/G; nothing for Y1, recorded); ≈ 60 % → TS_HI = 1, `F_EXT_ENERGISED`; TS_HI threshold within **50 % ± 5 %** of V_RC. (c) **BS_EN stays low, the backstop does not close W1**, BS_BLOCKED = 1; 0 W1+Y1 overlap. |
| T-F18 | P | M18 | Cell OV | = P9 |
| T-F19, T-F20 | — | M19, M20 | *(retired v6: adapter)* | — |
| T-F21 | P | M6/M7 attribution; R4 strobes | = I9, I10 | = I9, I10 |
| T-F22 | P | — (R1) | Restart after shutdown | = P10 |
| T-F23 | P | M3 | ACS stuck present / absent | = P7(b) |
| T-F24 | P | M2 | V_SYS collapse with relays held | = R10, P4(d), W3 |
| T-F25 | P | M21 | Backstop sensor fault; self-test failure | = BS4, BS10(d) |
| T-F26 | P | M22 | Backstop fail-on | = BS8b |
| T-F27 | P | M3 | Hold-timer and PF faults (was T-F17 in v6.2) | = P7 |
| T-F28 | P | M4 / row 19 | Transfer faults: late release, dead-sense stuck | = R15(b), (c) |
| T-F29 | P | row 20 | Coil rail lost, CR_EN stuck | = P4(b), P14 |

**Coverage.** Every arch §5.9 row and every arch §5.10 row has a test here:
M1 W1–W6, R8, BS5; M2 W3, R10, P4(d), P8(d); M3 P3, P4, P7, P11, P14; M4 R11,
R15; M5 R5, T-F7; M5b R5; M6 R12, R7(d); M7 R6, R7; M8 T-F9, T-F9R; M10 I4;
M11 T-F2/W5; M12 P6; M14 R5(f), N2; M16 I7, BS15 (W1, G; open Y1 not detectable at idle); M17 P8; M18 P9; M21 BS4,
BS10; M22 BS8b. §5.10 rows 19–21: R15, P4(b)/P14, T-F17. The §5.11 bounds:
overlap 0 (I1, R4, R7, R10, R11, R15); unrequested ≤ 60 ms once (R12); W1
pulse ≤ 10 ms (R10(c), R14(b)); late ≤ 80 ms (R5(c)). M15 is a firmware
plausibility check with no bench test. Relay life: R13 (qualification, not
Gate 5).

### 7.1 Fault-current coordination record (gate before T-F9R; arch §2.4)

Before any real-fault test, the operator and the lead record, from datasheets
and §6.1 measurements, **no figure assumed**:

| Item | Source | Required |
|---|---|---|
| Bench source prospective short-circuit current at 24 and 30 VAC | transformer datasheet or a measured short-circuit impedance (through R_F only) | recorded |
| FX-SHORT current (R_F 4.7 Ω): ≤ 9.0 A at 30 VAC [calculated] | §3.2 | ≤ every rating below |
| FX-LIM trip current and time; source fuse curve | §3.1, fuse datasheet | FX-LIM ends any fault that M8 does not end within 1.5 s |
| F1 I²t at that current | F1 datasheet (Gate 2) | recorded; F1 may or may not open (protects wiring only) |
| **K_M (G5Q) break rating** at 24 VAC and that current | maker datasheet or enquiry | ≥ the FX-SHORT current; otherwise T-F9R is not run |
| K_C/K_G make rating and the fault energy in R_F | datasheets, §3.2 | inside FX-SHORT's 300 J / 1.5 s envelope |

T-F9R runs only when the record shows that the fixture's limit (R_F plus
FX-LIM) bounds the fault inside every part's rated envelope. T-F9 (comparator
injection) is separate and earlier.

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
  BS8b), or that runs with a blocking latch set (BS7, R5(b)): stop and escalate.
- **K_S changing state while Rh_sw or HC is live** (R15, I1, R4), or a W1
  pulse > 10 ms (R10, R14): stop and escalate.
- **T-F9R attempted without a complete §7.1 record:** not allowed; stop.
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
- Contact voltage on release above the relay's rated contact voltage (R16).
- **R13 life test:** a failure to break (weld) on any sample stops that
  sample's channel at once (FX-LIM and the K_M stand-in open it); the run
  continues on the others only after the operator records it.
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
  - HEAT_FEED, COOL_FEED, every relay drive, **V_CK, V_CH, V_KS, CR_EN,
    RAIL_OK, KICK_BUSY, KICK_WAIT** (v7.1) and the kick timers;
  - **Rh_sw and HC nodes, RH_DEAD, HC_DEAD, TRANSFER_PENDING** and KS_POS;
  - **every DUT contact (FX-RC)** and the MS / CC / CG / TS / KS_POS
    comparator outputs, and **TS_HI_x** (v7.1);
  - backstop: BS_REQ, NTC2_CONFIRM, HOT1/2, BS_EN, **BS_PERMIT2, BS_PWR,
    INJ_ON**, BACKSTOP_CALL, BS_TEST and the NTC divider nodes;
  - the clear decoder's address bits and strobe (I9, I10, BS16);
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
  - FX-WS receive log (record only; delivery is best effort);
  - FX-LIM proof checks and any operation;
  - power-analyser logs (V_rms, I_rms, I_pk, VA, W, PF);
  - DC energy logs (B4) and FX-LOAD logs (P8), rail and cell side separate;
  - temperatures, FX-NTC settings with their 4-wire verification, reference
    thermometer readings;
  - the µA method and FX-REF readings;
  - relay operation counts (information only; R13 keeps its own cycle and
    contact-drop log).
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
- **Relay life is unverified for the application.** Qualification = the Gate
  2 enquiry to **Finder** (40.31, 50.14) and **Omron** (G5Q, G6B) for 24 VAC
  inductive life data **plus R13** at the real load before BOM freeze (arch
  §5.1, §10). The R13 samples, FX-GV part and an unattended-run procedure
  (or an attended schedule) need the lead's approval; R13 is ≈ 21 days at
  300,000 cycles.
- **Limits ruled by the lead (docs/gate1 `dae1fdc`):** the P1 10 s RMS window
  and 6.7 VA / 200 ms peak (in requirements, **provisional until P1**); the
  P3/P4 W1/G ride-through only while the bulk holds (≈ 76 ms); the R15 G gap
  ≤ 0.30 s; the late bound ≤ 80 ms. R13 is approved in principle; buying the
  samples and FX-GV, and running it (attended or unattended), need Stefan's
  approval at Gate 2.
- **v7.1:** the T-F17(b) resistor values follow the Gate 2 TS string
  impedance.
- The §7.1 coordination record (K_M break rating, F1, source
  short-circuit current), at Gate 2.
- The ADC, the NTC follower op-amp and the charge-inhibit gate parts (arch
  §10 Gate 2 item 6), and an FX-touch method (or test build) for P12's
  timed touch sessions.
- The fuse part number and curve; F1 (after the FX-C1 inrush measurement);
  the BUCK_C, C_bulk (680 µF ≥ 63 V), R_inrush, KICK_BUSY, decoder, Q_BS2 and
  Q_KSD parts, and the RHS/HCS sense strings (arch §10).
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
