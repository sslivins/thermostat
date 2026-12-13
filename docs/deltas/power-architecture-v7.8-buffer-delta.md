# power-architecture v7.8 delta: line cap and UI buffer (issue #6, proposed, rev 2)

This delta is proposed by hw-electronics and has not been applied. It builds
on the v7.7 delta (hw/g2a-parts). The lead merges it into
`docs/power-architecture.md` once the reviewer and lead accept it. The
basis is `docs/energy-buffer.md` **v0.2**, `docs/parts-selection.md` v0.6
§16, `hardware/power/buffer.out.md` and `hardware/power/foldin.out.md`
(all 60 Hz). Rev 2 applies the lead's rulings (#3 7636665849, #6
7636666456) and follow-ups (a)–(h).

| ID | Section | Change |
|---|---|---|
| B1 | §2 (budget) | Add a **hardware line-draw cap of 3.0 VA steady in every operating state, boot included, from 1 s after power-up; no rms window** (Q-B2). 17.5–33 VAC, 60 Hz. Enforced by a throttle on total buck output current (R90 20 mΩ, INA186A3, OPA388, Q90). Set point 1.232 W (5 % TX reserve), **I_CAP 0.3332–0.3510 A (±2.61 %)**. Cold start 1–11 s: 2.55–2.92 VA. Single fault (throttle shorted): **≤ 5.1 VA** (4.90 VA modelled), set by the TPS2553 backstop (**R_ILIM 76.8 kΩ, ≤ 0.392 A**). 2.5 VA is the feasible floor; 2.0 VA is infeasible (Q-B6). |
| B2 | §3 (rails) | Add the **branch node V_BR**: VBUCK → R90 → TPS2553 (EN = ¬SHED ∧ RUN_ON_AC) → Q90 → V_BR. The TPS61169 backlight driver, the BQ25173 UI charger and the TPS61021A UI boost sit on V_BR. U2 (TPS61094) and V_SYS are unchanged. The LMR38020 FB is taken after R90. |
| B3 | §3 (rails) | Add the **UI store** (Eaton HV1840-2R7606-R 60 F, float 2.50 V, cut-off 1.00 V), separate from BT1. **Invariant (Q-B3): the UI store never feeds the main supply or the hold-up cell, and the hold-up cell never feeds the UI.** |
| B4 | §6 (low line) | **BL_EN_out = BL_EN ∧ RUN_ON_AC** (drop ¬SHED). SHED opens TPS2553 and therefore stops charging; the backlight runs from the UI store (Q-W5). Boost EN = BL_EN_out ∧ ¬BUF_LOW. |
| B5 | §6 (low line) | **V_LL band, computed: 17.82–18.13 V** (REF3125 ±0.2 %, 0.1 % divider pair, TLV7011 VIO ±8 mV and VHYS 15 mV, SBOS990B), replacing the ±5.8 % allocation. **Throttle foldback** zero at **V_FB0 = 1.02 × V_LL**, full at 1.08 × V_LL, from the same tap. P1(g) after an abrupt sag: 15.04 V, +1.13 V over PF max. |
| B6 | §7 (hold-up) | No change to the hold-up sequence. On AC fail, RUN_ON_AC disables TPS2553 and the UI boost, so the backlight turns off as before and the UI store can't back-feed VBUCK. |
| B7 | §9 (heat) | New heat sources: BQ25173 (≤ 0.40 W) and Q90 (≤ 0.21 W). Placement rule (#6 (a)): heat sources at x ≤ +9 or y ≥ +36; the S31 module moves to the back top band. Firmware gets a "UI charging" self-heating term. |
| B8 | §2.2 (loads) | PIR is Panasonic EKMB1303111K, 6 µA, always on (occupancy); EKMC1603111 (170 µA) is the fallback. Detection angle unverified. **Superseded by CR-3 (contract v0.9): the PIR is removed; the radar island is on VBUCK (DARK 17.18 mW; docs/cr3-radar.md §4).** |
| B9 | §2 (budget) | REST is 0.357 W dark, 0.679 W awake and 0.855 W awake with the hold-up recharging (margin +0.274 W at 3.0 VA). |
| B10 | §2 (supply) | **60 Hz only. 50 Hz is unsupported** (not tested or claimed). |
| B11 | §2 (budget) | **TX airtime ≤ 5 % at 21 dBm in any window ≥ 200 ms** (firmware limit; the cap set point reserves it). |
| B12 | §9 (ADC) | ADS7953 map CH0–CH15 (interface-contract §11a): **CH10 V_CELL** (new, cell + ahead of Q_CELL, 249 k / 750 k 0.1 %), CH12 BOARD_ID, CH13 V_STORE, CH14 I_VBUCK. **Two spares only (CH11, CH15)**, both on the §8 v2 reservation. |
| B13 | §3.4 / §6 | **Cell ready** = V_CELL ≥ 2.39 V (not ready < 2.30 V); firmware closes no output until ready. **Low-line CHG_INH:** enter when the V_bus valley (min per 100 ms) < 20.0 V for 1 s; exit > 21.0 V for 10 s; always released while V_CELL < 2.39 V. |
| B14 | §6 / Q-B4 | At steady 17.5 VAC with the buffer depleted the line carries L_min with the cell ready (+0.137 W at 5.7 Ω). While the cell recharges, firmware caps the LED at ≤ 0.78 × L_min (≤ 0.56 × with TX at 5 %). Lead/UX to accept. |
| B15 | §4 (input) | **PTC1 = Bourns MF-MSMF035/60X** (option (b)): derived trip 0.78 A at 5 °C vs 1.04 A minimum short (+33 %); hold 0.30 A at 40 °C vs single fault 0.291 A. R1max 1.7 Ω, so the low-line source corner includes a 5.7 Ω sensitivity. The R_S → PTC1 thermal coupling is withdrawn. Trip vs temperature is derived, not tabulated (datasheet gap). |