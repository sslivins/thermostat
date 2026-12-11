# power-architecture v7.8 delta: line cap and UI buffer (issue #6, proposed)

This delta is proposed by hw-electronics and has not been applied. It builds
on the v7.7 delta (hw/g2a-parts). The lead merges it into
`docs/power-architecture.md` once the reviewer and lead accept it. The
basis is `docs/energy-buffer.md` v0.1 and `hardware/power/buffer.out.md`.

| ID | Section | Change |
|---|---|---|
| B1 | §2 (budget) | Add a **hardware line-draw cap of 3.0 VA steady state**, worst case 17.5–33 VAC. It is enforced by a throttle on total buck output current (R90 20 mΩ, INA186A3, OPA388, Q90), with the set point I_CAP 0.3439–0.3622 A (±2.59 %). Boot and return windows are exempt (11.92 VA / 200 ms, 3.36 VA / 10 s at the cap); alternatively the cap is a 60 s rms window (lead to rule). Single fault (throttle shorted): ≤ 5.1 VA, set by the TPS2553 backstop (R_ILIM 73.2 kΩ, ≤ 0.410 A). |
| B2 | §3 (rails) | Add the **branch node V_BR**: VBUCK → R90 → TPS2553 (EN = ¬SHED ∧ RUN_ON_AC) → Q90 → V_BR. The TPS61169 backlight driver, the BQ25173 UI charger and the TPS61021A UI boost sit on V_BR. U2 (TPS61094) and V_SYS are unchanged. The LMR38020 FB is taken after R90. |
| B3 | §3 (rails) | Add the **UI store** (Eaton HV1840-2R7606-R 60 F, float 2.50 V, cut-off 1.00 V). It is separate from the hold-up cell BT1. The UI store never feeds V_SYS; BT1 never feeds the UI. |
| B4 | §6 (low line) | **BL_EN_out = BL_EN ∧ RUN_ON_AC** (drop ¬SHED). SHED opens TPS2553 and therefore stops charging; the backlight runs from the UI store (Q-W5). Boost EN = BL_EN_out ∧ ¬BUF_LOW. |
| B5 | §6 (low line) | **Throttle foldback**: the throttle reference folds to zero at V_FB0 = 1.05 × V_LL, from the same 0.1 % tap as the shed comparator. At 17.5 VAC this keeps the branch from causing a shed (REST awake valley 19.74 V; with hold-up recharge 19.07 V, so firmware holds CHG_INH at low line). The UI is degraded at 17.5 VAC (118 s at the floor on the top corner); A/B are guaranteed from 20 VAC. |
| B6 | §7 (hold-up) | No change to the hold-up sequence. On AC fail, RUN_ON_AC disables TPS2553 and the UI boost, so the backlight turns off as before and the UI store can't back-feed VBUCK. |
| B7 | §9 (heat) | New heat sources: BQ25173 (≤ 0.40 W, about 0.25 W average over a 14 min recharge) and Q90 (≤ 0.21 W). Both go ≥ 25 mm from the sensor. Firmware gets a "UI charging" self-heating term. |
| B8 | §2.2 (loads) | PIR is Panasonic EKMB1303111K, 6 µA, always on (occupancy). It replaces the EKMC1603111, whose 170 µA had been listed as 1 µA. |
| B9 | §2 (budget) | REST (rest of board, without the backlight or the UI charger) is 0.357 W dark, 0.679 W awake and 0.855 W awake with the hold-up recharging. A 2.0 VA cap can't be met (it guarantees 0.721 W). |
