# power-architecture v7.9 delta: combined-review rework (issues #3 and #6, proposed draft)

This delta is proposed by hw-electronics and has not been applied. It builds
on the v7.7 and v7.8 deltas and **supersedes any row of theirs that it
names**. Per the lead (#3 7637938767, #3-8), electronics folds its approved
deltas into `docs/power-architecture.md` at the freeze; draft delta layers
do not merge as such. Basis: `docs/parts-selection.md` v0.7 §17,
`hardware/power/rework.py` and its outputs (60 Hz, calculations only).
Rows marked **[lead Ln]** wait for the decision in parts-selection §17.1.

| ID | Section | Change | Supersedes |
|---|---|---|---|
| R1 | §2 (budget) **[lead L1–L3]** | Line cap measured as **true RMS VA at the R/C terminals over every sliding 200 ms window from 1 s after power-up**. Attainable bound **3.09 VA** (set point 1.232 W) or **3.22 VA** (1.30 W); 3.0 VA is not attainable with 5 % TX + continuous RX at 33 VAC. Set point firmware-configurable within the I_CAP tolerance. AC return: cap applies from 1 s after return (proposed). Single fault ≤ 5.1 VA (5.003 modelled, two independent limiters). | v7.8 B1 cap values |
| R2 | §2 / firmware interface | **FW-TX1:** TX airtime (Wi-Fi + BLE + 802.15.4) ≤ 5 % in every sliding 200 ms window; UI-branch enable not within ±5 ms of TX; non-urgent TX deferred while line-only degraded (store empty, low line). | v7.8 TX limit wording |
| R3 | §2.3 (protection) **[lead L4]** | PTC1 removed from the series path (0 Ω link, no credit). **F1 Schurter FST 5×20 T 0.25 A (0034.3111)**; **R_S Vishay AC05-CS 8.2 Ω (AC05000008208JACCS)**; bridge MBRS2H100T3G. Coordination table parts-selection §17.4. Q-E21 qualified review remains a hold. | v7.7 PTC rows, v7.8 PTC row |
| R4 | §4 (AC loss) | Add **PFB** backup AC-loss detector: terminal peak via 2 × 15 k + 2 k per arm and BAT54C (1/16), TLV7011 at 0.500 V from V_SYS, SN74LVC1G123 t_w 30–55 ms, Q̅ diode-ORed into the HOLD_TRIP start. Independent of ACS, LOWPK, REF3125 and C_bulk. | — |
| R5 | §4 / FM15 / P7(b) | **Backup bound 1.666 s** (0.063 + 1.600 + 10 µs + 0.003) at any draw and either C_bulk fit; was 2.603 s. 560 µF stays DNP. | v7.7 backup bound |
| R6 | §3 (low line) **[lead L4/L5]** | V_LL **16.5 V** (band 16.33–16.62 V) with F-a. P1(g): bus valley ≥ 14.31 V in every legal state (worst +0.23 V sag, +0.30 V 5 % TX at 1.232 W; +0.07 / +0.13 V at 1.30 W). LOWPK margin ≥ +1.40 V. | v7.7 V_LL 18.0, v7.8 V_LL band |
| R7 | §3 (UI branch) | Q90 becomes **Q90 + Q90B back-to-back common source** (PMV27UPEAR ×2), gate pulled low through a BAT54 by the OPA388, 100 kΩ G-S pull-up. BRANCH_ON = ¬SHED ∧ RUN_ON_AC drives U90 EN and forces the set point to 0. | v7.8 B2 (Q90 single) |
| R8 | §5 (reset) | **One truth table** (parts-selection §17.8): BL_EN_out = BL_EN ∧ WDO; U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ ¬BUF_LOW; Q_CELL inhibit = (CHG_INH ∨ SHED) ∧ RUN_ON_AC ∧ VIN_OK; M18 OV precedence; RESETX = PANEL_RST ∧ WDO. Precedence M18 → WDO/SUP_OK → SHED → RUN_ON_AC → firmware. | v7.7 BL_EN_out, v7.8 B4 |
| R9 | §3.4 (cell) | Cell-ready state machine: NOT_READY at boot/invalid sample; READY after ≥ 2.39 V for 3 samples; NOT_READY < 2.30 V. New outputs only in READY; existing kept to 2.2725 V. CHG_INH override on NOT_READY. | v7.8 B12/B13 override |
| R10 | §3.4 (hold-up) | BT1 acceptance: **C_eff ≥ 7.6 F and R_path ≤ 0.25 Ω at 0 °C after aging**; governing V0 2.2725 V; reserve ≥ 25 %, Eq. 4 margin ≥ 0. Charge tolerance, bypass drop, MODE transients carried to P-MODE/P-START/P8, not claimed on paper. | v7.7 D6 "unchanged" handover |
| R11 | §6 (body) | Detect-before-power ordering ≥ 3.25 ms at the fastest removal; no break rating credited. | v7.7 body rows (adds) |
| R12 | §1 (scope) | 60 Hz only; 50 Hz unsupported. Supported supply 17.5 VAC EMF behind 4.0 Ω external (PTC removed), terminal RMS reported separately. Site transformer qualification (SP ZSR106 20 VA shared) is a separate installation hold. | v7.8 5.0/5.7 Ω corners |