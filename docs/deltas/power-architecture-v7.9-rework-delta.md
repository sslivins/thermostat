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
Pin-level proofs are Gate 2b holds (parts-selection §18.11).

| ID | Section | Change | Supersedes |
|---|---|---|---|
| R1 | §2 (budget) | **Line cap (L1–L3): ≤ 3.25 VA** true RMS at the R/C terminals in every sliding 200 ms window **from 1 s after power-up and from 1 s after AC return** (modelled 3.176 VA). **First second after power-up or return: ≤ 16 VA** in any 200 ms window (modelled 15.84 VA cold start at 33 VAC), once per return event; **≤ 17 VA with an in-scope UI cap/branch fault** (16.65). Set point **1.30 W**; the only contingency is **1.232 W** (if P1 measures < +0.4 V over PF max), with design point A **265 s** worst case. 3.0 VA is not attainable with continuous RX at 33 VAC | v7.8 B1, v7.9 rev 1 R1 (3.09/3.22, 5.40) |
| R1a | §2 (single fault) | **≤ 5.1 VA from 1 s** (4.996 modelled) for **faults in the UI cap / branch circuit only** (Q90/Q90B D-S short, OPA388 stuck, TPS2553 at I_OS). Buck, REST and feedback faults are covered by F1 and the R_S crowbar (R13); F1 is not a VA limiter | v7.9 rev 1 R1 single-fault text |
| R2 | §2 / firmware interface | **FW-TX1:** TX airtime (Wi-Fi + BLE + 802.15.4) ≤ 5 % in every sliding 200 ms window; UI-branch enable not within ±5 ms of TX. **Alerts and HA reports are never deferred.** Enforceability evidence is Gate 2b hold #6-1 | v7.9 rev 1 R2 (deferral clause) |
| R3 | §2.3 (protection) | PTC1 removed from the series path (0 Ω link, no credit). **F1 Schurter FST 5×20 T 0.25 A (0034.3111)**; **R_S Vishay AC05-CS 8.2 Ω (AC05000008208JACCS)**; bridge MBRS2H100T3G. Q-E21 qualified review and temperature-aware coordination are Gate 2b hold #3-2 | v7.7 PTC rows, v7.8 PTC row |
| R4 | §4 (AC loss) | **PFB** backup AC-loss detector: terminal peak via 2 × 15 k + 2 k per arm and BAT54C (1/16), TLV7011 at 0.500 V from V_SYS, SN74LVC1G123 (A = GND, B = comparator, CLR = SUP_OK), t_w 30–55 ms. **PFB_OK = Q** (the part has no Q̅). **RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK** (AND3); MODE = ¬RUN_ON_AC. **HOLD_TRIP charge = AC_FAIL ∨ ¬PFB_OK** (SN74LVC1G04 + diode-OR). ACS-stuck loss therefore hands over the same way as a normal loss. Fail-off: reset/CLR, loss, comparator stuck, unpowered parts all read as loss | v7.9 rev 1 R4 (Q̅, HOLD_TRIP only) |
| R5 | §4 / FM15 / P7(b) | **Backup bound 1.666 s** (0.063 + 1.600 + 10 µs + 0.003) at any draw and either C_bulk fit; was 2.603 s. C-open ghost limit by series-RC magnitude **15.1 nF at 33 VAC** (29.8 nF at 17.5 VAC). 560 µF stays DNP | v7.7 backup bound; rev 1 18.1 nF |
| R6 | §3 (low line) | **V_LL 16.5 V** (band 16.33–16.62 V) with F-a (L4). P1(g): bus valley ≥ PF max + 0.4 V in every legal state; at 1.30 W margin +0.07 V (sag) / +0.13 V (5 % TX). **Bench P1 at 17.5 VAC is a release gate** (L1-C fallback). Do not lower V_LL further. Firmware **CHG_INH: enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s** | v7.7 V_LL 18.0, v7.8 V_LL band, CHG_INH 20.0/21.0 V |
| R7 | §3 (UI branch) | Q90 becomes **Q90 + Q90B back-to-back common source** (PMV27UPEAR ×2), gate pulled low through a BAT54 by the OPA388, 100 kΩ G-S pull-up. BRANCH_ON = ¬SHED ∧ RUN_ON_AC drives U90 EN and forces the set point to 0 | v7.8 B2 (Q90 single) |
| R8 | §5 (reset) | **One truth table** (parts-selection §17.8 as corrected by §18.4): BL_EN_out = BL_EN ∧ WDO; U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ ¬BUF_LOW; Q_CELL inhibit = (CHG_INH ∨ SHED) ∧ RUN_ON_AC ∧ VIN_OK; M18 OV precedence; RESETX = PANEL_RST ∧ WDO. **Charger/boost overlap allowed by thermal bound** (0.68 W worst [E], TH2 with both on). Precedence M18 → WDO/SUP_OK → SHED → RUN_ON_AC → firmware | v7.7 BL_EN_out, v7.8 B4 |
| R9 | §3.4 (cell) | Cell-ready on **true OCV** (measured-to-true margin 43.5 mV): NOT_READY at boot, on INVALID/stale and on 0 V; **READY at ≥ 2.425 V measured for 3 samples; below 2.335 V NOT_READY and existing outputs opened** (true floor 2.2915 V). New outputs only in READY. Valid 0–2.63 V; open 750 kΩ caught by the range bound and a CH2 V_SUP cross-check (≤ 60 mV). CHG_INH released while NOT_READY | v7.9 rev 1 R9 (2.39/2.30/2.2725) |
| R10 | §3.4 (hold-up) | **BT1 acceptance: C_eff ≥ 7.8 F and R_path ≤ 0.25 Ω at 0 °C after aging.** At the true floor: reserve 30.5 %, Eq. 4 +94 mV, +470 mJ over the 25 % floor (stated margin M1: ≥ 30 %, ≥ +50 mV). The 84 mJ pre-MODE UI draw is bulk-only (no cell debit) | v7.9 rev 1 R10 (7.6 F, 2.2725 V) |
| R11 | §6 (body) | Detect-before-power ordering ≥ 3.25 ms at the fastest removal; no break rating credited. Geometry and removal envelope: Gate 2b hold #3-4 | v7.7 body rows (adds) |
| R12 | §1 (scope) | 60 Hz only; 50 Hz unsupported. Supported supply 17.5–33 VAC EMF; 17.5 VAC behind 4.0 Ω external (PTC removed), terminal RMS reported separately. Site transformer qualification (SP ZSR106 20 VA shared) is a separate installation hold | v7.8 5.0/5.7 Ω corners |
| R13 | §2.3 (O18, new) | **R_S thermal replica + SCR crowbar.** Replica = LPF(i²·R_S), τ 10 s, trip 1.0–1.4 W, true RMS² sensed AC-side across R_S. **ST TS820-600B** across C_bulk, gate held from a terminal-side aux supply; F1 then clears (≤ 10 s at 17.5 VAC with F1 at bound, ≤ 0.3 s at 24–33 VAC). No false trip: worst 0.659 W (in-scope fault). Worst R_S energy ≤ 81 J within ≤ 14 s; below trip ≤ 1.4 W continuous. Pin level: Gate 2b hold H-RS | — |
| R14 | §5 (no-WDO reset) | Software reset / panic without WDO: **ARM stays 1** (§704 unchanged); outputs open through the REQ 10 kΩ pull-downs; firmware reads ARM at boot | rev 1 R8 table row |
| R15 | §3 (degraded UI, L5) | Store empty, line only: **≥ 45 cd/m² steady, no blanking on urgent TX** (≥ 71 only with a no-TX guarantee). **Not met at the F1-bound corner** (parts-selection §18.7); lead decision pending | rev 1 L5 (≥ 71 with deferral) |