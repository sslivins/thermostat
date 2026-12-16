# power-architecture v7.9 delta: combined-review rework (issues #3 and #6, proposed draft)

This delta is proposed by hw-electronics and has not been applied. It builds
on the v7.7 and v7.8 deltas and **supersedes any row of theirs that it
names**. Per the lead (#3 7637938767, #3-8), electronics folds its approved
deltas into `docs/power-architecture.md` at the freeze; draft delta layers
do not merge as such.

**Revision 2 (delta round 2, parts-selection v0.8 §18).** Basis:
`docs/parts-selection.md` §17 and §18, `hardware/power/rework.py`,
`firstsec.py` and `round2.py` with their outputs (60 Hz, calculations
only). **The operative baseline is L1–L5 plus the first-second envelope
(parts-selection §18.1), and this table states it once.** Earlier values
(V_LL 18.0 V, CHG_INH 20.0/21.0 V, first second 5.40/14 VA, 3.09/3.22 VA
as limits, design point A 282 s, ready 2.39 V, BT1 7.6 F) are withdrawn.
Pin-level proofs are Gate 2b holds (parts-selection §18.11). **L5 ruling
(a) + (d)** is folded into R1, R2, R8 and R15 (parts-selection §18.7,
round2 §6).

**Revision 3 (delta round 3, parts-selection v0.9 §19, `round3.py`).**
R9, R13 and R15 are replaced below; R16–R17 are new. **Rev 3a (lead
rulings #3 7641486846):** R13 gains TCO1, R15 the interim 6 ms PPDU
block (H-L5c). Withdrawn: ready
2.425 / off 2.335 V, the crowbar across C_bulk, "≤ 81 J within ≤ 14 s",
the FW-TX1 10 ms burst as the L5 basis, interpolated TX currents and the
3.3 s refill.

**Revision 4 (delta round 4, parts-selection v0.9b §20, `round4.py`).**
R1, R4, R8, R9, R10, R13, R15 and R16 are amended in place; R18 is new.
The degraded-UI rules are stated once as **DU1–DU10** and the hold-up
states once as **HU1–HU12** (rev 5: HU1–HU14) (contract §11b / §11c, parts-selection §20.2 /
§20.3); R9 and R15 summarise and point to them. Withdrawn: design point A
265 s, the PF-only no-timer exception, the 150 ms admission dwell and the
19 ms open-cell decay, degraded admission of new calls, zero-current R_S
after a fire, the 4.17 In / 25.8 A crowbar figures and the zero-store
3.16 V figure.

**Revision 5 (delta round 5, parts-selection v0.9c §21, `round5.py`).**
R9, R13, R15 and R16 are amended in place; R19 is new. The hold-up table
is now **HU1–HU14** (HU13 cross-check deadline, HU14 HA cause and
automatic recovery). R13 takes the round-5 band envelope from an optimiser
plus vertex and firing-threshold seeding, the thermal envelope with
afterheat and the crowbar-fails-to-fire path, and the TCO1 window. R15
adds the VBR_OK wake input. Withdrawn: E_res 45.7 J / 5.97 W, 4.52 In full
wave, the round-4 staircase peaks (T_S 145 °C, T_core 156 °C, TCO1 body
195 °C), the 100 kΩ PFB_OK pull-down, and "BLE 6 + 4 at ≥ 800 µF sheds
without the quiet window".

**Revision 6 (delta round 6, parts-selection v0.9d §22, `round6.py`).**
R13, R15 and R20 are amended in place. R13 takes the closed-form envelope
and the fault-path criterion (lead ruling Q-R6-1), the tightened TCO1
conditions and the H-RS-ST self-test; R15 the ≤ 110 / ≤ 150 ms deferral
and the stale VBR_OK rule; R20 the HU12 resume. Withdrawn: τ_T ≤ 20 s,
T_m > 162 °C, the 110 °C Tf fallback, prospective 29.5 A and the round-5
§2b/§2c thermal outputs as an envelope.

**Revision 7 (delta round 7, parts-selection v0.9e §23, `round7.py`).**
R13 takes the one-fault scope, the joint bound and the FR-PC HDT ≥ 138 °C
limit (lead Q-R7-1); R15 the DU5 late-ready case; R20 the HU12 deadline.
Superseded: the rev-6 envelope (314 / 197 / 190 / 113 °C vs 115 °C) and
T_m 190 °C.

**Revision 8 (delta round 8, parts-selection v0.9f §24, `round8.py`;
lead #3 7645182839).** R13 takes the in-scope fired topology (main-bridge
diode short, healthy crowbar), the analytic residual bound 87.0 J, the
fallback (C) shield (ratio ≤ 0.379, mechanical v1.5) and the round8
envelope (PL1 ≤ 110.6 °C, T_m ≥ 210 °C); R20 the HU12 off-grid resume
(≤ 1786 ms). Superseded: the rev-7 envelope (351 / 208 / 200 / 117.6 °C
at ratio 0.446) and the 68.5 J / 85.6 J residual figures as bounds.

**Revision 11 (delta round 11, parts-selection v0.9i §27, `round11.py`).**
R13: direct phase-resolved bound over the admitted F1 kernel class:
r ≤ 1.056 of the lemma ∫i², E_RS ≤ 67.7 J, covered by the carried
87.0 J; envelope unchanged.

**Revision 10 (delta round 10, parts-selection v0.9h §26, `round10.py`).**
R13: the cumulative bound is applied per line cycle and adds the partial
cycles: 71.2 J (was 64.8 J) ≤ the carried 87.0 J; envelope unchanged.

**Revision 9 (delta round 9, parts-selection v0.9g §25, `round9.py`).**
R13 adds the cumulative residual bound for one fired event that changes
band during clearing (64.8 J ≤ the carried 87.0 J); the envelope is
unchanged. Interrupted clearing (Q-R9-1): Gate 2b hold H-RS-PULSE (lead
#3 7645523629).

| ID | Section | Change | Supersedes |
|---|---|---|---|
| R1 | §2 (budget) | **Line cap (L1–L3): ≤ 3.25 VA** true RMS at the R/C terminals in every sliding 200 ms window **from 1 s after power-up and from 1 s after AC return** (modelled 3.176 VA). **First second after power-up or return: ≤ 16 VA** in any 200 ms window (modelled 15.84 VA cold start at 33 VAC), once per return event; **≤ 17 VA with an in-scope UI cap/branch fault** (16.65). Set point **1.30 W**; the only contingency is **1.232 W** (if P1 measures < +0.4 V over PF max), with design point A to degraded entry **≥ 258 s** at 1.232 W and **≥ 310 s** at 1.30 W (the session starts at V_RES 1.06 V; rev 4: the 265 s figure is withdrawn). 3.0 VA is not attainable with continuous RX at 33 VAC | v7.8 B1, v7.9 rev 1 R1 (3.09/3.22, 5.40) |
| R1a | §2 (single fault) | **≤ 5.1 VA from 1 s** (4.996 modelled) for **faults in the UI cap / branch circuit only** (Q90/Q90B D-S short, OPA388 stuck, TPS2553 at I_OS). Buck, REST and feedback faults are covered by F1 and the R_S crowbar (R13); F1 is not a VA limiter | v7.9 rev 1 R1 single-fault text |
| R2 | §2 / firmware interface | **FW-TX1:** TX airtime (Wi-Fi + BLE + 802.15.4) ≤ 5 % in every sliding 200 ms window; UI-branch enable not within ±5 ms of TX. **Alerts and HA reports are never deferred.** Enforceability evidence is Gate 2b hold #6-1. **Degraded-session urgent-TX caps (L5):** `TX_URGENT_MAX_DBM_WIFI` **17** (HT20 only, 802.11b rates off), `TX_URGENT_MAX_DBM_154` **17**, `TX_URGENT_MAX_DBM_BLE` **16**: highest levels with no shed at the F1-bound corner on the FW-TX1 10 ms basis (300 mA limit; margins 4.5 / 5.5 / 3.6 % [E, S31 DS v0.6 interpolated]). Fallback 16 dBm on all radios if the IDF APIs are missing (Gate 2b H-L5a) | v7.9 rev 1 R2 (deferral clause) |
| R3 | §2.3 (protection) | PTC1 removed from the series path (0 Ω link, no credit). **F1 Schurter FST 5×20 T 0.25 A (0034.3111)**; **R_S Vishay AC05-CS 8.2 Ω (AC05000008208JACCS)**; bridge MBRS2H100T3G. Q-E21 qualified review and temperature-aware coordination are Gate 2b hold #3-2 | v7.7 PTC rows, v7.8 PTC row |
| R4 | §4 (AC loss) | **PFB** backup AC-loss detector: terminal peak via 2 × 15 k + 2 k per arm and BAT54C (1/16), TLV7011 at 0.500 V from V_SYS, SN74LVC1G123 (A = GND, B = comparator, CLR = SUP_OK), t_w 30–55 ms. **PFB_OK = Q** (the part has no Q̅). **RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK** (AND3); MODE = ¬RUN_ON_AC. **Rev 4: HOLD_TRIP charge = MODE = ¬RUN_ON_AC** (diode-OR input from the AND3 output through SN74LVC1G04; a superset of AC_FAIL ∨ ¬PFB_OK, so every MODE = 1 episode charges the timer). ACS-stuck loss therefore hands over the same way as a normal loss. Fail-off: reset/CLR, loss, comparator stuck, unpowered parts all read as loss | v7.9 rev 1 R4 (Q̅, HOLD_TRIP only) |
| R5 | §4 / FM15 / P7(b) | **Backup bound 1.666 s** (0.063 + 1.600 + 10 µs + 0.003) at any draw and either C_bulk fit; was 2.603 s. C-open ghost limit by series-RC magnitude **15.1 nF at 33 VAC** (29.8 nF at 17.5 VAC). 560 µF stays DNP | v7.7 backup bound; rev 1 18.1 nF |
| R6 | §3 (low line) | **V_LL 16.5 V** (band 16.33–16.62 V) with F-a (L4). P1(g): bus valley ≥ PF max + 0.4 V in every legal state; at 1.30 W margin +0.07 V (sag) / +0.13 V (5 % TX). **Bench P1 at 17.5 VAC is a release gate** (L1-C fallback). Do not lower V_LL further. Firmware **CHG_INH: enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s** | v7.7 V_LL 18.0, v7.8 V_LL band, CHG_INH 20.0/21.0 V |
| R7 | §3 (UI branch) | Q90 becomes **Q90 + Q90B back-to-back common source** (PMV27UPEAR ×2), gate pulled low through a BAT54 by the OPA388, 100 kΩ G-S pull-up. BRANCH_ON = ¬SHED ∧ RUN_ON_AC drives U90 EN and forces the set point to 0 | v7.8 B2 (Q90 single) |
| R8 | §5 (reset) | **One truth table** (parts-selection §17.8 as corrected by §18.4): BL_EN_out = BL_EN ∧ WDO; U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ ¬BUF_LOW; Q_CELL inhibit = (CHG_INH ∨ SHED) ∧ RUN_ON_AC ∧ VIN_OK; M18 OV precedence; RESETX = PANEL_RST ∧ WDO. **Charger/boost overlap: 0.68 W is an estimate [E], not a bound** (static separation 64 mV; worst overlap and transitions are Gate 2b #6-3; TH2 with both on). Precedence M18 → WDO/SUP_OK → SHED → RUN_ON_AC → firmware. **FW-L5-REARM:** SHED is cleared by a BL_EN low pulse **≤ 20 µs** (contract v0.8m CR-1) once the ADS7953 CH1 reading has stayed above CC_V_BUS_REARM = 16.90 V for 100 ms, within 150 ms, with an LL_SHED read-back that restarts the qualification (clean recovery ≤ 373 ms per shed; one retry, ≤ 713 ms; absolute backlight-on deadline T_BL_MAX = 800 ms from shed detection, not extended by qualification restarts; fail-dark on stale status (15 ms poll watchdog), SHED never declared clear without a valid fresh read-back; worst ≤ 816 ms; then a persistent shed with BL_EN low; contract §11b DU8); the boost (no SHED term) carries the LED from the store meanwhile; V_BR hold-up through the pulse is Gate 2b H-L5b | v7.7 BL_EN_out, v7.8 B4 |
| R9 | §3.4 (cell) | Cell-ready on **true OCV**: running samples 46 mV, admission samples 30 mV measured-to-true (I·R at I_CHG +20 %). **Rev 4/5: the operative statement is HU1–HU14 (contract §11c).** NOT_READY at boot, on INVALID/stale (> 10 s) samples and on an open cell (reads ≤ 1.04 V, τ 75 ms); **READY at ≥ 2.420 V measured for 3 admission samples (CHG_INH asserted ≥ 400 ms, Q_CELL open) plus a valid cross-check; below 2.338 V NOT_READY and existing outputs opened** (true floor 2.292 V; 7.8 F / 0.25 Ω: 30.6 %, +95 mV). Samples valid only after MODE = 0 for ≥ 100 ms; a second MODE = 1 episode before a valid sample opens existing outputs (FW-CELL-MODE). No new call is admitted while the screen is awake in a degraded session (DU2, HU9). Valid 0–2.63 V; open 750 kΩ caught by the range bound and the CH2 V_SUP cross-check (≤ 60 mV). **CHG_INH released while NOT_READY, except while the screen is awake in a degraded session (R15: held); hardware SHED and M18 inhibit regardless** | v7.9 rev 1 R9 (2.39/2.30/2.2725); rev 2 R9 (2.425/2.335) |
| R10 | §3.4 (hold-up) | **BT1 acceptance: C_eff ≥ 7.8 F and R_path ≤ 0.25 Ω at 0 °C after aging.** At the true floor: reserve 30.6 %, Eq. 4 +95 mV, +478 mJ over the 25 % floor (stated margin M1: ≥ 30 %, ≥ +50 mV). The 84 mJ pre-MODE UI draw is bulk-only as an **objective**, not demonstrated (Gate 2b #6-3) | v7.9 rev 1 R10 (7.6 F, 2.2725 V) |
| R11 | §6 (body) | Detect-before-power ordering ≥ 3.25 ms at the fastest removal; no break rating credited. Geometry and removal envelope: Gate 2b hold #3-4 | v7.7 body rows (adds) |
| R12 | §1 (scope) | 60 Hz only; 50 Hz unsupported. Supported supply 17.5–33 VAC EMF; 17.5 VAC behind 4.0 Ω external (PTC removed), terminal RMS reported separately. Site transformer qualification (SP ZSR106 20 VA shared) is a separate installation hold | v7.8 5.0/5.7 Ω corners |
| R13 | §2.3 (O18) | **R_S thermal replica + fail-safe crowbar ahead of R_S.** Replica = LPF(i²·R_S), τ 10 s, passive memory, trip 1.0–1.4 W including detector error, true RMS² of the differential voltage across R_S. **ST TS820-600B with its own bridge (D22–D25) and R_CB 0.5 Ω from the R_S line-side node to the C terminal, floating**, in a self-contained protection domain (aux from the crowbar bridge). Normally-fire gate, held off by Q_H only while the aux is up and the replica is below trip. F1 then clears (**rev 5, round5 §1, optimiser + vertex + firing-threshold seeding**): ≥ 4.32 In full wave (≤ 3.1 s), **≥ 3.55 In with one crowbar diode open (≤ 10.1 s)** at 17.5 VAC with F1 at bound; peak I_F1 ≤ **44.7 A** at 33 VAC / 0.5 Ω (prospective 31.0 A rms fired — rev 6, the round5 §1b conducting maximum with R_F1 = 0; 29.5 A withdrawn — 66 A hard short [E]). **R_S keeps a residual feed in parallel with the fired crowbar until F1 clears (≤ 49.5 J); the operative bound is the band envelope (contract §11 Fault protection): A ≤ 2.37 W indefinite, B ≤ 489 J / 120.1 s, C ≤ 87 J, D ≤ 167 J, E ≤ 56 J, every crowbar state.** SCR and D22–D25 are not claimed to survive a clearing event (non-repetitive ratings); short = fail-safe, open = half-wave / no-fire rows. **Bound: body-filtered R_S power ≤ 1.4 W before any trip, for any fault resistance, line voltage or profile; no finite time/energy bound in or near the band.** Loss of aux/detector fires (fail-safe); latent SCR/Q_H/sense faults leave F1 alone (band envelope; ≤ 2.37 W indefinitely below 2.1 In). No false trip: margin +0.265 W, return spacing ≥ 2.52 s with an in-scope fault. **Rev 3a: passive TCO1** (thermal link) in series with R_S between the crowbar node and R_S, body coupled to R_S under one sleeve, independent of the crowbar: T_S < T_a + ρ(Tf − T_a), T_pl < T_a + ρ_pl(Tf − T_a) for any fault incl. the double fault; **rev 6: Tf ≤ 98 °C (the 110 °C fallback is withdrawn), f ≥ 0.90, τ_T ≤ 10 s; safe-or-open; TCO1 window I_r ≥ 2.5 A AC, U_r ≥ 50 VAC, break ≤ 4.24 A, I²t ≤ 57 A²s, T_m ≥ 190 °C (superseded in rev 7: ≥ 200 °C). Fault-path criterion (lead Q-R6-1): R_S is sacrificial; pass = PL1–4 inside limits, no flame, unit ends safe. Closed-form envelope (round6 §1–§3; band envelope as above, 3.55 In half-wave, 4.32 In full-wave, fired residual 49.5 J × 1.25 = 61.9 J adiabatic from the 1.4 W pre-state; band B 489 J and sustained no-fire TCO-governed): T_core ≤ 314 °C, T_S ≤ 197 °C, T_TCO1 ≤ 190 °C, PL1 ≤ 113 °C with the R_S shield; H-RS-ST power-on and ≤ 24 h self-test of the detector and gate path, so the 2.37 W pre-state and crowbar-failed transitions are out of scope; the rev-5 outputs (T_S 192 °C, T_core 303 °C, T_TCO 162 °C, PL1 104 °C at τ_T ≤ 20 s) are superseded**. **Rev 7 (round7 §1; lead #3 7644865675, Q-R7-1): scope = one fault (R_S/line partial fault with a healthy crowbar; crowbar/detector failure alone; TCO1 failure alone); every crowbar-failed transition combined with an R_S fault is an independent double fault out of the analytic envelope (H-RS-ST limits exposure ≤ 24 h); 4.32 In is not a guaranteed firing threshold (non-firing healthy crowbar = commanded-not-fired ≤ 9.24 W). Rev 8 (round8 §1, lead #3 7645182839): in-scope fired topology = main-bridge diode short with a healthy crowbar (crowbar-diode-open = crowbar failure, a double fault with an R_S fault); analytic residual bound 87.0 J (band C 8.61 W × 10.1 s; D 73.3 J; E 55.9 J); joint bound (max prehistory 272.3 J + 87.0 J × 1.25 = 108.7 J, adiabatic): T_core ≤ 383 °C, T_S ≤ 219 °C, T_TCO1 ≤ 210 °C (T_m ≥ 210 °C), PL1 ≤ 110.6 °C with the fallback (C) shield (PL1/rise ≤ 0.379, mechanical v1.5) vs the 118 °C line and 123 °C (FR-PC HDT(0.45 MPa) ≥ 138 °C − 15 K); every in-scope row ≤ 118 °C; rev 9 (round9 §1): a band change within one fired event is bounded cumulatively, E_RS ≤ R_S,max × k_F 1.25 × (2.75 In)² × 10 s (4.727 A²s; per-cycle floor 2.773 In, lemma on the per-cycle RMS history) + start/end partial cycles 6.3 J + arc = 71.2 J ≤ the carried 87.0 J (rev 10, round10 §1; was 64.8 J), so the envelope stands; interrupted-clearing sequences (Q-R9-1): in scope as Gate 2b hold H-RS-PULSE (lead #3 7645523629) with the P-RS (g) pulse-train release blocker; rev 11 (round11 §1): direct phase-resolved bound over the admitted F1 kernel class, r ≤ 1.056 of the lemma ∫i², E_RS ≤ 67.7 J, covered by the carried 87.0 J; the rev-7 envelope (68.5 J / 85.6 J, 351 / 208 / 200 / 117.6 °C at 0.446) is superseded; τ_T ≤ 10 s, Tf ≤ 98 °C, f ≥ 0.90 unchanged; trip ceiling 1.4 W unchanged; the rev-6 envelope (T_core 314 °C, T_S 197 °C, T_TCO1 190 °C, PL1 113 °C) is superseded**; k_T, ρ, ρ_pl, τ_T measured (P-RS (f)). Pin level: Gate 2b hold H-RS (incl. the lead's no-false-fire Accept-when) | rev 2 R13 (crowbar across C_bulk; ≤ 81 J / ≤ 14 s) |
| R14 | §5 (no-WDO reset) | Software reset / panic without WDO: **ARM stays 1** (§704 unchanged); outputs open through the REQ 10 kΩ pull-downs; firmware reads ARM at boot | rev 1 R8 table row |
| R15 | §3 (degraded UI, L5) | **Degraded session** = screen awake and V_STORE (CH13) ≤ **V_RES 1.06 V**; ends when the screen sleeps. Backlight **fixed at 45 cd/m²**, **no blanking on urgent TX**. (a) **CHG_INH held for the session** (overrides the NOT_READY release while awake; Q-W8 grows by the degraded-awake time) and the R2 urgent-TX caps; (d) **UI-store reserve ≥ 0.779 J** above the 1.02 V cut-off (37.8 F EOL; 17 clean-recovery sheds at the 373 ms CR-1 re-arm bound, 7 worst-case sheds at the DU8 T_BL_MAX deadline (≤ 816 ms, 0.0986 J; one MCU hang at 0.2223 J plus 5 sheds); refill after the session at 96 mA average, 0 → 1.06 V in ≤ 862 s). **Rev 3: UI_CHG_INH** (U100 into BQ25173 /CE, pull-up) **held for the session**; **FW-L5-RADIO**: all radio-active time as blocks at the datasheet row current (299 / 310 / 340 mA), ≤ 5 ms (rev 3a: or one PPDU ≤ 6 ms, H-L5c; the rev-3a "≤ 12 ms per 200 ms" is superseded by DU3: ≤ 10 ms, at most one block > 5 ms, 2 × 6 ms stress-only), gap ≥ 50 ms, ≤ 10 ms per 200 ms, no continuous RX; FW-L5-REP after a shed. **C_VBR ≥ 470 µF** (1000 µF design). **Rev 4: the operative statement is DU1–DU10 (contract §11b).** Zero store passes with no shed and V_BR ≥ 2.70 V (worst legal BLE 4 + 6 at 1.232 W / 470 µF: margin +0.536 V, V_BR ≥ 2.808 V; round4 §3a); RX, scan and beacon listen count as blocks; no BLE/802.15.4 RX or scan overlapping urgent TX; **FW-L5-WAKE** (rev 5, DU5): BL_EN and all radio at the first 10 ms poll ≥ 100 ms after branch enable that reads a valid **VBR_OK** = 1 (U95 → 165 byte 1 bit 6; rev 6: sample ≤ 20 ms old, stale, missing or invalid = not ready), service ≤ 110 ms; 150 ms timeout releases radio (urgent TX included) under DU3 by a timer independent of the 165 read, BL_EN waits, UI_BR_NOT_READY to HA (round5 §3); urgent-radio deferral ≤ 110 ms normal, ≤ 150 ms on timeout (lead-approved extension, #3 7644523076); rev 7 (late-ready, #3 7644865675): the radio-release timer expires at 110 ms (cap 150 ms) regardless of readiness, BL_EN only on a fresh valid VBR_OK = 1 (round7 §2); EN gap ≤ 1 ms (round4 §3c); no new call admitted. P-QB4 with the real F1 confirms; a failure is a release blocker | rev 1 L5 (≥ 71 with deferral); rev 2 R15 (10 ms basis, interpolated currents) |
| R16 | §3.4 (PFB, rev 3) | **Rev 5: PFB_OK 10 kΩ 1 % pull-down** (LVC1G123 Q is high-Z unpowered; the 100 kΩ value is withdrawn; worst unpowered node 0.404 V vs V_IL 0.8 V; U101 buffer, 1 kΩ, 22 kΩ GPIO pull-down, contract §11a) and a pull-up on the U99 output into the HOLD_TRIP diode-OR. MODE = 1 is auto (boost on loss). **Rev 4: the hold timer charges on MODE (R4)**; the rev-3 PF-only exception is withdrawn | rev 2 truth table ("buck-forced", timer on RUN_ON_AC) |
| R17 | §2.3 / §8 (rev 3) | First-second VA figures (15.84 / 16.65 VA) are sensitivities, not bounds: 16.024 VA at 0.5 V per bridge diode. Inrush I²t is an RC-step estimate, 0.0485 A²s. Coverage carried to #6-1 | rev 2 I²t 0.0059 A²s |
| R18 | §4 (rev 4, internal cutoff) | **TCO1 or F1 open with terminal AC present:** ACS, PFB and the TS cross-check all see terminal AC; only **PF on V_BUS** detects it. Device supervised on the decaying bus until PF; then Y1 opens ≤ 10 µs, MODE = 1, HOLD_TRIP clears ARM at 1.30–1.60 s. Outputs de-energised in hardware ≤ 1.87 s at 17.5 VAC, ≤ 3.06 s at 33 VAC (0.25 W [E], C_bulk +20 %); firmware T_C_LOST ≈ 0.5 s sooner (round4 §5). Crowbar does not fire; external low-limit unaffected | new |
| R19 | §3 (rev 5, V_bus sense) | **ADS7953 CH1 divider 105 kΩ / 5.00 kΩ 0.1 % 25 ppm/K, 1 nF C0G; E_VBUS 0.23 V** (worst-case linear sum, contract §11a); **CC_V_BUS_ABOVE_LL = 16.85 V**; FW-VBUS-BURST same-channel burst ≤ 20 µs spacing | new |
| R20 | §9 (rev 5, V_AC sense; #5 Q-FW-52) | **PFB threshold band 8.37–9.78 V terminal peak (8.90 V nom); ADS7953 CH0 divider 105 kΩ / 5.00 kΩ 0.1 %, 1 nF C0G; V_AC_pk = 22 × V_CH0,max + 1.475 V; E_VAC 0.53 V; PFB_OK no-compare dead band 7.84–10.31 V** (contract §11a, §11c HU12; round5 §7; bench P-PFB (h)). **Rev 6 (HU12, Q-FW-51):** the comparison resumes at AC_OK re-qualification or ≤ 1666 ms after AC return, whichever is first; the > 100 ms mismatch dwell starts at the first enabled, disagreeing poll (bench P-PFB (i)). **Rev 7:** fault deadline = resume + qualification allowance + 100 ms + one 10 ms poll: ≤ 1841 ms after AC return, ≤ 183 ms at a loss (round7 §2). **Rev 8 (round8 §2):** allowance = max(one poll, window + one poll); at the off-grid 1666 ms resume the comparison starts at the first enabled poll (wait < 10 ms), prequalified never-requalifying fault ≤ 1786 ms; headline deadlines unchanged | new |
