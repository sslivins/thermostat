# Energy-store upsizing study (issue #9), round 10i

> **Round 10i (2026-12-15, Pacific): PASS, for review.** `hardware/power/store_r10i.py` → `store_r10i.out.md` (builder.mi Docker `python:3.12-slim`, `elec-store-r10i-full`, `--rm`; none remain). UV_A search: `store_r10i_uva.py`. Calculation only: not measured, nothing built, ordered or energized.
>
> - **C′-F implemented, 180 parts.** EN_SH = (DSG_A AND DSG_B) OR line; Q_STRA/B switch the string returns. Q_AND is now DMN2400UV-7 and U_HB is SN74AUP1G08DCKR (stocked primaries). R_GS_A1/B1 are 2.2 M. R_CHG_A's top moves to VDDF_A. R_ser2a/b are removed.
> - **UV_A by values only (lever ii):**
>   - R1_A 172 k, R2_A 9.65 k, R3_A 20.3 k (0.1 %), R_fb_A 1.30 M (1 %); R_UT_A 2 × 19.6 k, R_UB_A 221 k (0.1 %).
>   - UV_A 2.3837–2.4918 V, release ≥ trip + 213 mV (the 200 mV rule, restored).
> - **Retention:** board 16.77 µA (6.00 µA [E]), or 19.77 µA with [E] × 1.5. Total 35.77 µA with E-2x at 16 µA, giving **21.2 d** to 2.20 V (357 F, 40 °C, EOL) ✓. Per-net table in I5.
> - **Must** at 255 cd/m²: **+103.3 s** at η 0.80 (≥ +90 ✓), +191.8 s at η 0.85.
> - **Install-by:** dark ship (the shipping state) **70 d**; armed (fallback only) 10 d.
> - **Checks:**
>   - Restart margin **159.28 mV**.
>   - Envelopes A / A override / B ✓.
>   - Single-fault criterion ✓; FMEA rows generated from the netlist.
>   - PACK+ race: EN hold 262 ms and VDDF_B 794 ms, against 1.5 × 62.53 ms ✓.
>   - Passive decay ΔTj 58.6 K ≤ 60 K.
>   - Peaks 350 mA < 1.11 A.
> - **Deviations from the ruled C′-F (lead to confirm):**
>   - (1) Q_EN.S and R_X.1 are fed from **VDDF_B**, not VDDF_A. With VDDF_A the race gives 12.8 ms ✗, and a C_VDD_A open becomes a single-fault failure.
>   - (2) R_X 390 k → 412 k and R_EN 680 k → 1.00 M, so the 3-part C_VDD_B bank meets B ≥ 2 t. The exact RC + constant-current hold is in I3; the off levels in I4 are ≤ 250 / 300 mV.
>   - (3) δ now includes the string currents through R_RET (+0.51 / +0.16 mV).
> - **Open:** D-RLIM has lost its CELL−_T reference (#8). Dark ship needs a #8 factory step. The deep-discharge "store needs service" handoff to #8 is in I11.

> **Round 10h-C′ check (2026-12-16, Pacific): STOP.** `hardware/power/store_r10h_c.py` → `store_r10h_c.out.md` (builder.mi Docker `python:3.12-slim`, `elec-store-r10hc`, `--rm`; none remain). Calculation only. The committed design is still 10g (169 parts); C′-F below is a proposal, not implemented.
>
> - **C′ as proposed in E4 fails.** EN_SH was fed through an R_LN/R_EN divider, which ignored the TPS7A02 smart-enable pull-down (500 kΩ typical, ×2 pins). At the lowest line-present V_PRE − CELL− (2.18 V), EN_SH is 0.97 V (typical), below the 1.1 V V_EN(HI). So charging below the floor would never start. A divider also cannot span 2.18–7.72 V within EN ≤ 6 V.
> - **Corrected C′-F: 180 parts** (cap about 177 ✗).
>   - Changes: Q_AND (DMG1024UV-7 dual), U_HB (SN74AUP1G34 on VDD_B), R_X 390k, C_X 1 µF, Q_EN (DMG1013T, driven from VDDF_A), R_EN 680k, Q_LN + R_GLN + R_LN 110k (L10-4 crossing) + R_XG + Q_X (line sense), Q_STRA/B.
>   - Removed: R_ser2a/b. Moved: R_CHG_A top to VDDF_A.
>   - R_GS_x1 changes 10 M → 2.2 M, needed for the passive gate decay of an unpowered layer (ΔTj 57 K ≤ 60 K). This is latent in 10g as well.
>   - Variant C′-FN (178 parts) drops Q_X/R_XG. It needs #8 to hold U_STO off while the store is disarmed.
> - **Tripped draw at 40 °C: board 15.75 µA** (CELL− group 9.79 µA, GND group 5.96 µA; 6.00 µA of this are [E] bounds), against ≤ 13.85 µA ✗. With E-2x at 16 µA: 31.75 µA → **19.7 d** to 2.20 V at 357 F ✗ (26.3 d at 476 F, info only).
> - **Install-by:** armed ship gives 12 d ✗. Dark ship (firmware stops the permits before line removal) gives 77 d ✓ but needs a #8 factory step.
> - **Levers (lead):**
>   - (i) E-2x ≤ 14.1 µA.
>   - (ii) UV_A +9.7 mV (values only; Must η 0.80 ≈ +98 s, rough model).
>   - (iii) Credit the powered datasheet maxima at VDD = 0 (board 10.45 µA).
>   - (iv) Use 476 F.
> - **Sourcing risk:** DMG1024UV-7 (JLC stock 7; alternates NTZD3154NT1G, DMN2004DMK-7, TECH PUBLIC clone [U]) and SN74AUP1G34DCKR (469).
> - **Not re-run** pending the ruling: FMEA, single-fault criterion, envelopes, restart margin, PACK+ race and Must (10g values stand).
>

> **Round 10h implementation check (2026-12-15, Pacific): STOP. The accepted 10h-P shutdown does not shut anything down, and no layer-only shutdown reaches ≤ 11 µA at datasheet bounds.** `hardware/power/store_r10h_en.py` → `store_r10h_en.out.md` (builder.mi Docker `python:3.12-slim`, `elec-store-r10h-en`, `--rm`; none remain). Calculation only. Nothing implemented; the committed design is still 10g (169 parts).
>
> - **10h-P topology error.** The FET pairs are low-side, and F1/TCO1 tie PACK+ to CELL+ permanently. PACK+ − CELL−_x = V_cell in every state, so the BAT54C (V_PRE OR PACK+) EN hold never releases (EN ≥ 2.11 V tripped). As built, the tripped draw is 267.0 µA → 2.3 d. The "PACK+ collapses" premise below is withdrawn.
> - **GND float is clamped.** After a trip, the GND↔CELL− crossings (CELL−_S readback 218 k into unpowered U_RB, Q_M_A body diode → R_CHG_A → VDD_A → TPS7A02 60 Ω discharge, Q_LS) hold GND at 0.45 V (25 °C) / 1.27 V (hot). A GND-sensing hold would need ≥ 2.10 V, i.e. ≥ 18.8 µA through those paths. Rejected; the hold must be command-based.
> - **PACK+ loads stay on the cell** (10h-P zeroed two): BQ25173 IQ_OUT 0.6/0.8 µA, TPS22950 ISD 0.4 µA (25 °C) / **9 µA** (−40…85 °C) [S], TPS63802 ISD 0.6 µA (if EN low, #8 [U]), readback tops 0.77 µA, BQ FB divider value [U]. Total 2.37 / 11.17 µA.
> - **Option C (command hold):** armed = DSG_A AND DSG_B, OR line present; Q_AND dual N (MPN [U]), R_X, Q_EN, R_EN, Q_LN, R_GLN, R_LN, Q_STRA/B: +9 → 178. All margins pass (EN armed ≥ 1.96 V, disarmed ≤ 0.24 V, line 1.34–4.79 V). Fail-off: an unpowered layer holds its gates off. But the 1 µA IDSS bound forces R_X/R_EN = 240 k, costing 21.6 µA normal-state → install-by 12 d ✗, and board 13.9 / 22.7 µA ✗.
> - **Option C′** (C plus breaking the crossings: drop CELL−_S readback −2, block the Q_M_A path +1, ≈ 177): board 12.5 / 13.8 µA ✗.
> - **What closes it:** bench-qualify X-WIN0, X-SHDN and X-IDSS to ≤ 0.1 µA (bench table §10.2). Then C′ board = 3.5 / 4.75 µA ✓, R_X/R_EN 2.4 M, install-by ≥ 13 d ✓, cell share left 16.1 µA (E-2x target 10 µA fits).
> - **E-2x** added to the bench plan. **#8 deep-discharge handoff** stands as written below; additionally #8 to state U_STO (TPS63802) EN in the tripped state and the BQ25173 FB divider values.
> - Single-fault, envelopes, restart margin, PACK+ short race: 10g values unchanged (no design change committed). Option C's FMEA rows are not generated yet.
> - **Lead decision needed:** (a) C′ + bench-qualified leakage as the route; (b) a higher board share or lower install-by; or (c) a PACK+ high-side disconnect (architecture change). Also confirm the 40 °C retention ambient [E].

> **Round 10h (2026-12-15, Pacific): STOP. The 30-day tripped-retention rule cannot be met on the current cell data, whatever the board draws.** `hardware/power/store_r10h.py` → `store_r10h.out.md` (builder.mi Docker `python:3.12-slim`, `elec-store-*`, `--rm`; none remain). Calculation only: not measured, nothing built, ordered or energized. The 10g design is unchanged; 10h-P below is a proposal, not implemented.
>
> - **Budget.** C at end of life and 0 °C is 850 F × 0.8 × 0.75 × 0.70 = 357 F. From UV_A min 2.3517 V to 2.20 V (151.7 mV), 30 days allows **20.9 µA in total, cell included**.
> - **The cell alone uses 3.3× that.** The only self-discharge figure the model holds for the HSH1840 is the 72 h leakage, 70 µA [S ELX1491], taken at rated voltage. With a 0 µA board it gives 9.0 d. Keeping that bound would need UV_A min ≥ 2.787 V, which costs roughly 250 s of runtime (Must ≈ −148 s at η 0.80, rough energy model). Not viable.
> - **10g tripped draw: 263.5 µA** (board 193.5 + cell 70). Per-net table in `store_r10h.out.md` H0. The biggest items are the window outputs sinking R_UT (33.6 + 32.7 µA), OPA333 IQ (28), TRIP_A pull-up (15.4), and the window ICs (13 + 13).
> - **10h-P board shutdown: 10.8 µA board at datasheet maxima** (E bounds where no hot maximum is published: TPS7A02 I_SHDN, window-IC input current at VDD = 0, DMG1012T IDSS). Per layer:
>   - D_ENx BAT54C (V_PRE OR PACK+) → U_LDOx EN, with R_ENx 2.2 M and C_ENx 100 nF (EN held ≥ 132 ms after PACK+ collapses, so a PACK+ short is cleared by the layers before the LDO drops out);
>   - Q_STRx DMG1012T (gate VDD_x) switching the window string and R_UB_x returns.
>   - After any trip with no line power: PACK+ collapses, the LDOs turn off, the strings float, and the latches come back cleared on the next line power.
>   - **+8 parts → 177 (cap 175, +2).** Dropping C_ENx reaches 175 but needs the PACK+-short race analysed.
> - **Days to 2.20 V with 10h-P:** 7.8 d (EOL 0 °C), 10.3 d (EOL 25 °C), 11.1 d (BOL-min 0 °C). Board alone, cell 0: 49.4 d ✓.
> - **What closes it:** with 10h-P, the cell's own self-discharge between 2.35 and 2.20 V must be ≤ **10.1 µA** at the worst temperature and end of life. That needs Eaton data or a bench self-discharge test at about 2.3 V (E-2 extended); the 72 h figure cannot show it.
> - **Correction to 10g:** recovery() used BOL-min capacitance (510 F) for t_220. The 10g "≈ 3.4 d" is 2.4 d at EOL. The 10g recovery times are unaffected (a larger C is the conservative side for charging).
> - **Deep discharge (i), service case:** handoff to #8 and the firmware backlog. On line return, firmware measures the store OCV before any grant. Below 2.20 V it raises "store needs service" in HA and on the device and keeps the store disabled (no CHG/override grants, OVR_INH held). No automatic recovery; the cell must be replaced. UX owns the wording. The FW-FLOOR 60-min alarm (10g) is a separate #8 item.
> - **Single-fault, envelopes, restart margin:** unchanged from 10g, because no design change was made (10g: A 6.78×, override 6.78×, B 2.12×; restart 159.52 mV; Must +103.3 / +191.8 s; install-by 13 d; 169 parts).

# Round 10g

> **Round 10g (2026-12-15, Pacific): every modelled check passes; STOP on one item for the lead (deep discharge, below).** `hardware/power/store_r10g.py` → `store_r10g.out.md` (full 41×31 grids, builder.mi Docker `python:3.12-slim`, `elec-store-*`, `--rm`; none remain). Calculation only: not measured, nothing built, ordered or energized.
>
> **1. Restart margin: (c), topped up with (a).**
> - (c): U_SAB V− and C_SAB move to a new net CELL−_SAB. R_RET_SAB (100 Ω 1 % 1206, Yageo RC1206FR-07100RL) connects it to CELL−_T on its own track (placement rule). The gain reference R_GS stays on CELL−_B (Kelvin via R_RET_B), and R_SAI stays at the R_SH N pad.
>   - δ_B drops from 1.70 to 1.27 mV.
>   - The input-referred offset is unchanged at 131 µV, the input CM is −2.83 mV (limit −100 mV), and the CELL+ → CELL−_SAB bridge is 0.146 W (≤ 0.25 W and ≤ 1.78 W).
>   - **(c) alone gives 149.94 mV**, still short. The 10d 151 mV came before the 10f R_VDD/BAT54 changes, and the 3.3 µA feedback-string current at the trip still returns through R_RET_B.
> - (a): **R2_B 39.2 k → 39.7 k** (0.1 %, value only). `trim_r10g.py` → `trim_r10g.out.txt` lists every single-value step. R_fb 7.5 M would keep UV_B min but breaks OV_B max ≤ 3.795 V.
>   - UV_B becomes 2.2119 / 2.3450 V (was 2.2206 / 2.3541), release 2.4144 / 2.5132 V, OV_B 3.6404 / 3.7865 V; all 10c rules ✓.
>   - **Restart margin 159.52 mV ✓** (≥ 150).
>   - VDD_B at UV_B min is 1.905 V (≥ 1.8 ✓).
> - **2. Charger enable split from the override grant (+2 parts).** Q_OVH (DMG1012T) sits in parallel with Q_OVR on OVR. Its gate is OVR_INH, with R_OVH 100 k to V_SYS, so the default is inhibit; an MCU open-drain GPIO releases it.
>   - Override = /CE low AND OVR_INH low. The charger runs on the /CE pulse permit at any cell voltage.
>   - Firmware releases OVR_INH only at a reading ≥ 2.318 V (true ≥ 2.300 V).
>   - **Recovery 2.20 V → floor on line power: 7.9 min** (EOL cold, I_SET min × duty 147 mA). 2.20 V → UV_A release max takes 30.4 min.
>   - ΔTj is 14.5 K on the DSG_A body diode and 8.4 K on the SS14 ✓.
>   - Inhibited OVR is 28 µV, so there is no override discharge path below the floor.
>   - FW-FLOOR alarm: only when line power is present, charge is permitted and the floor is not reached within 60 min.
> - **3. Single-fault criterion ✓** with the split rows: inhibit lost → B alone 2.12×; override never → both, charge kept; /CE stuck low → both. The FMEA has part rows (Q_OVH, R_OVH, R_RET_SAB) and net rows (OVR_INH, V_SYS, CELL−_SAB).
> - **4. OPA333: TI only** (OPA333AIDCKR C44193, JLC 1 286; sourcing_risk). The XBLW alternate is removed.
> - **Totals:**
>   - Parts **169** (cap 170).
>   - Envelopes: A 6.78×, A override 6.78×, B 2.12×, 0 fails each.
>   - SC_B band 1.231–1.703 A.
>   - Must at 255 cd/m²: **η 0.80 +103.3 s (+43.3 s over the line)**, η 0.85 +191.8 s.
>   - EL-7 12.1 / 13.4 min.
>   - Install-by 13 d (accepted). Peaks < 1.11 A.
> - **Open item (lead): deep discharge.** Below ≈ 2.08 V the layer A latch resets (POR, Part II §8 R8). U_LA is set only by OVR_A edges, which the floor withholds, so CHG_A stays off and the unit does not self-recover. This needs ≈ 6.1 d without line power after the UV_A trip (2.20 V is reached at 3.4 d at the 264 µA tripped draw, EOL), which is below the locked 2.20 V cell rating. Options: (i) service; (ii) a firmware single latch-set edge below the floor (that opens a brief override path, against item 3); (iii) set U_LA from the charge permit (a level shift, which would exceed the 170-part cap). Against automatic recovery: a cell that has been held below its 2.20 V rating for days may need inspection before it is charged again [U: HSH1840 over-discharge guidance not in the datasheet extract]. The ruling's "recover after any outage" is met only down to ≈ 2.08 V.
>
> Informational ✗ rows are unchanged in kind: IOUT_OCP 1.1 A fault (86 K), two-diode override failure, B-OC1 prediction, and the "(c) only" row.

> **Round 10f full model (2026-12-15, Pacific): STOP on one item.** `hardware/power/store_r10f.py` → `store_r10f.out.md` (full 41×31 grids, builder.mi Docker `python:3.12-slim`, `elec-store-*`, `--rm`; none remain). Calculation only: not measured, nothing built, ordered or energized.
>
> **Fails (stop and report):**
> - **Layer B restart margin 149.53 mV vs ≥ 150 mV.** 10d had 151 mV. U_SAB's 28 µA IQ returns through R_RET_B (15.15 Ω max), so δ_B rises from 1.23 to 1.70 mV, and that comes off the margin. No fix applied; the options are for the lead to choose.
>
> **Flag:** install-by is 13 d (calc 13.5) against the accepted ≈ 14 d.
>
> **Passes:**
> - **U_SAB:** OPA333AIDCKR (C44193, JLC 1 286, thin), G 10.03–10.15 (R_FS 909 k / R_GS 100 k, 0.1 % 25 ppm), R_SAI 10 k, C_SAB 100 nF. It is powered from VDD_B (1.914 V at UV_B min ≥ 1.8 V) and all datasheet checks pass (§F1).
> - **SC_B guaranteed band:** 1.231–1.724 A (R_REFbB 280 k, 0.1 %) ✓ within 1.221–2.0 A.
> - **Amplifier faults (generated from netlist pins):** open, stuck at V− or saturated low leave SC_B blind, so A alone contains the fault. Stuck at V+ or open loop is a fail-safe trip. Gain 1 degrades SC_B, so A alone again.
> - **C_VDD_B:** 3 × GRM32ER61A107ME20L (C84455, JLC 29 711), modelled at 34 µF each (×0.5 DC bias [E/U] × 0.8 tolerance × 0.85 X5R temperature). With 1 or 2 parts the B envelope fails (14 / 7 points); with 3 it has 0.
> - **Envelopes (0 fails each):**
>   - A normal: 6.78×.
>   - A override from 2.30 V: 6.78×.
>   - B alone (U_SAB + OC, hold ≥ 2 t): ΔTj 44.8 K → 2.01×.
> - **Single-fault criterion ✓.**
> - **Override floor:** firmware ADC gate at 2.318 V set point. With ±0.45 % ± 7.5 mV error the true cell is ≥ 2.300 V.
> - **Body-diode charge** at I_SET max: 0.192 A, ΔTj 14.5 K ✓. The IOUT_OCP 1.1 A fault row (86 K) is informational only. Time 2.20 → 2.30 V: 5.8 min.
> - **New finding, no parts added:** /CE is both the charger enable and the override, so below the floor the cell gets no charge at all. Self-discharge from UV_A min to 2.30 V takes 1.2 d (EOL) without grants. This makes it a service case (FW-FLOOR alarm).
> - **Parts 166** (cap 170).
> - **Must at 255 cd/m²:** η 0.80 +103.3 s (+43.3 s over the line), η 0.85 +191.8 s.
> - **EL-7:** 12.1 / 13.4 min.
> - **Peaks:** < 1.11 A; SC_A min 1.138 A, SC_B min 1.231 A.
>
> Fault-case and informational ✗ rows (two-diode override failure; B-OC1 prediction) are carried from 10d and are unchanged in kind.

> **Round 10f (2026-12-15, Pacific): partial STOP.** Ruling items 1 and 3 close; item 2 (layer B) does not close within the approved fix classes. **The design is unchanged from 10d, apart from the proposed values below, until the lead rules.** Calculated, not measured.
>
> Evidence scripts (stdlib; they import `store_r10d.py` and leave it unmodified):
> - `diag_r10f.py`: B failure mechanism;
> - `explore_r10f.py`: B fixes, including C_VDD_B ×k, OC τ scale, a B gate boost, pair order and the SC_B guaranteed trip;
> - `check_r10f.py`: minimum C_VDD_B per SC_B trip, A with UV_A +0.066 V, the A override vs R_VDD_A, and install-by.
>
> Outputs are `explore_r10f.out.txt` and `check_r10f.out.txt`. Both ran on builder.mi in Docker `python:3.12-slim` (`elec-store-*`, `--rm`); none remain.
>
> **1. UV_A +0.066 V: closes.**
> - UV_A becomes 2.3517 / 2.4237 / 2.4799 V.
> - The layer A normal envelope now has **0 fails** (10d had 41).
> - The Must is computed against V_WORK 2.50 V, which stays above UV_A max 2.48 V, so it is unchanged at 255 cd/m²: **η 0.80 +103.3 s (+43.3 s over the +60 s line, need ≥ +30 ✓), η 0.85 +191.8 s.** EL-7 at η 0.80/0.85 stays 12.1 / 13.4 min.
> - **Install-by drops from 18 d to 15 d** (calculated 18.4 → 15.9 d; ship 2.90 V to the new UV_A max + δ_A).
>
> **2. Layer B: does not close with value-only fixes or a gate boost.** Fails are counted on a 20 mV × 9-ESR grid from UV_B min 2.2206 V; 10d had 147.
>
> - **Mechanism** (`diag_r10f.py`): the failures are mainly **thermal**, not hold-up. When A has failed, A's pair is gated from VDD_A, and its source rides i·(R_SH + 2 R_LIM + B pair) above CELL−_A. So the **A pair goes linear first** at 1.5–3.4 A for low v0.
>   - B's only guaranteed clearing below SC_B's guaranteed 3.43 A is the OC channel, 25–60 ms. At the band top that gives ΔTj 61–76 K against the 60 K limit.
>   - With an ideal A pair, B closes (run 10: 0 fails), which confirms this mechanism.
> - **C_VDD_B hold** (2× the OC time):
>   - ×4 → 110 fails; ×10 → 75.
>   - Adding OC τ ×0.8 → 64. τ can shrink only about 20 %: the false-trip margin is 1.274 at ×0.8 and 1.202 at ×0.6, against a 1.25 minimum.
> - **B-only gate boost** (V_G 3.6 or 5 V from VDD_B):
>   - alone → 162 fails;
>   - with ×10 C → 51;
>   - with ×10 C and the A pair moved next to the sense string → 39.
>   - The boost cannot help, because the linear FETs are A's.
> - **What closes B is fast clearing below the A-linear current: SC_B guaranteed trip ≤ 2.0 A together with C_VDD_B ×10.**
>   - 1.8 A and 2.0 A both need ×10 C; ×6 leaves 14 fails at v0 ≤ 2.24 V.
>   - 10d's SC_B band is 1.146–3.43 A: TLV7041 V_IO 11 mV + V_HYS 17 mV on a 20 mV/A shunt. Narrowing it needs a B-only precision sense front end, which is **outside the approved fix class** (value-only + gate boost).
> - **Proposal for the lead (not modelled in the envelope):**
>   - A B-domain zero-drift amplifier (OPA333/TLV333 class) at gain about 10 ahead of the SC_B comparator. That gives 200 mV/A, so V_IO + V_HYS is about 0.14 A.
>   - The SC_B threshold would be re-centred at about 1.4 A, for a band of about 1.25–1.6 A: TMIN ≥ 1.11 A ✓, guaranteed ≤ 1.8 A ✓.
>   - C_VDD_B ×10 means about 51 µF effective at 3.3 V; package and DC bias are [E].
>   - About +4 to +6 parts → **≈ 163–165 (cap 170)**. Amp I_Q about 17 µA lowers install-by by about 1.5 d (→ about 14 d).
>   - **Required checks before adopting:** the amp's delay (tens of µs) added to B-alone clearing against the AON5820 1.5× pulse rule; an FMEA row (amp output stuck low → A contains the fault; stuck high → false trip, fail-safe); and the amp's supply range across UV_B.
>
> **3. R_OD/R_FEED override starvation: fixed by values. The residual sustained-linear issue needs the grant floor.**
> - **R_VDD_A 1 kΩ → 220 Ω (0805)** with the BAT54 V_F at 288 µA (0.277 V [S]).
>   - VDDF_A stays ≥ V_FUNC + drop down to v0 2.150 V (it was 2.375 V).
>   - The override hold at 2.20 V rises from 0 to 0.59 ms, against SC_A clearing ≤ 0.07 ms.
>   - A VDDF short now dissipates about 66 mW in R_VDD_A; the R_RET bound is unchanged.
> - **The A-override still fails at v0 2.20–2.28 V (45 points, ΔTj up to 187 K).** This is the 10d defect: AON5820 sustained-linear just below SC_A's guaranteed 1.73 A. It does not come from starvation; 150 Ω only moves it to ≤ 2.26 V.
> - The lead's fallback applies: **an override grant floor at ≥ 2.30 V.**
>   - **Open:** a hardware floor needs a comparator (parts); a firmware ADC gate is not hardware.
>   - **Caveat:** OVR_A also clocks the latch resets, so a floor can hold an A latch set below 2.30 V until line power is lost. Below the floor, charging is only through the DSG_A body diode.
>
> **Part count 159** (unchanged; proposals: +4 to 6). Handoffs:
> - **#8:** the latch-clear firmware rules, plus the override grant floor if it is firmware.
> - **#10:** R_VDD_A 220 Ω 0805, C_VDD_B bulk footprint.
> - **PF divider:** N/A to store nets.

# Round 10e (kept for history)

> **Round 10e (2026-12-15, Pacific): STOP. Neither option (a) nor (d), nor the two combined, closes the clearing envelope with margin.** This follows the lead's ruling on round 10d (#9 7739561022): evaluate (a) a logic-level FET and (d) raising the protection floor; if neither closes the envelope, report and stop. **The design is unchanged from round 10d**, so the 10d figures stand: 255 cd/m²; Must η 0.80 +103.3 s, η 0.85 +191.8 s; 159 parts; install-by 18 d.
>
> Evidence scripts (stdlib; each imports `store_r10d.py` and leaves it unmodified):
> - `explore_r10e.py`: FET candidates × UV shifts on the 10d envelope at a 9×7 grid;
> - `floor_r10e.py`: the highest failing v0 per FET and layer, at 9 ESRs and 20 mV steps;
> - `hold_r10e.py`: VDD_A hold in the override state;
> - `must_floor_r10e.py`: Must against the firmware/usable-window bottom V_WORK.
>
> Outputs are the matching `*_r10e.out.txt` files. All ran on builder.mi in Docker `python:3.12-slim` (`elec-store-*`, `--rm`); none remain. **Calculated, not measured.**
>
> **(a) Logic-level FET.**
> - About 2,600 LCSC/JLC MOSFET listings were searched (three keyword sweeps, with overlap), and datasheets read for 26 candidates. **No part with V_th max ≤ 0.7 V was found.** Every logic-level part found, including those specified at 1.2 V, has V_th max ≥ 0.8 V.
> - The best are:
>   - **DMN1019USN** (Diodes DS36999 Rev. 2: 12 V; V_th 0.35/0.53/**0.8** V; R_DS(on) max 41/18/14 mΩ at 1.2/1.5/1.8 V; I_DM 70 A at 10 µs; LCSC C145103, stock 480);
>   - **SIA414DJ** (Vishay: 8 V; V_th 0.35–**0.8** V; 41/22/16 mΩ at 1.2/1.5/1.8 V; I_DM 40 A; C727574, stock 1,721);
>   - the 9926A dual (Hottech C181101 / UMW CEM9926A C3001990: 20 V; V_th 0.3/0.5/**0.8**; 42 mΩ at 1.8 V; I_DM 40 A).
> - All three are single or separate-drain parts. The two singles need four packages instead of two common-drain duals (**+2 → 161 parts, over the 159 guard**).
> - **All three fail the ≥ 1.5× pulse rule** at the guaranteed I_pk of 48.2 A: 1.45×, 0.83× and 0.83× (AON5820: 1.76×).
> - With the 9926A, R_θJL is 40 K/W, so ΔTj reaches 400 K or more at high v0. It is worse than the AON5820.
>
> **(d) Raise the floor.**
> - The firmware ends the reserve at a burst-min terminal of ≥ 2.50 V (V_END), so UV_x max must stay below 2.50 V.
> - Moving V_END itself is not affordable. The Must at 15 °C, η 0.80, falls from +104.8 s (30 s refill-step scan; the 10d 1 s scan gives +103.3 s) to **+29.3 s at V_WORK 2.55** and to −55.7 s at 2.60 (`must_floor_r10e.out.txt`). The lead's ≥ +90 s therefore allows about 8 mV.
> - Within those limits, UV_A can rise by about +0.066 V (min 2.352, max 2.48), and that **closes layer A (normal)** with the AON5820.
> - UV_B is capped by the restart rule (lead 10b: margin ≥ 150 mV). The UV_B release max is already at the limit B_REL_MAX = 2.525 V.
>
> **Highest failing cell voltage per layer** (`floor_r10e.out.txt`; must be below the layer's UV min, or below the override floor):
>
> | FET | A (normal) | A (override) | B |
> |---|---|---|---|
> | AON5820 (10d) | 2.30 (gate self-limit) | 2.34 | **2.72** (gate self-limit, OC band 3.43–3.52 A) |
> | DMN1019USN | none | 2.34 | 2.34 |
> | SIA414DJ | none | 2.34 | 2.36 |
> | ideal FET (R 10 mΩ, V_th 0.4 V) | none | **2.34** | **2.34** |
>
> The ideal-FET row shows the remaining limits do not depend on the FET:
> - **B:** VDD_B hold (≈ 27 ms) is shorter than the OC trip time (≈ 28 ms) for currents just below SC_B's guaranteed trip.
> - **A in override:** see the new finding below.
>
> So with any FET, UV_B min must be ≥ 2.36 V; with the AON5820 it must be ≥ 2.74 V. A UV_B band of 2.36–2.49 V needs a release max of ≥ 2.60 V, which is above 2.525 V (restart ✗), and it leaves about 10 mV to V_END (Must ✗ / no margin). **Neither option, nor the combination, closes B.**
>
> **New finding (from round 10d, self-found): R_OD 15 k starves VDD_A in the override.**
> - The override draw is 288 µA, against 45 µA normal; most of it is R_OD. Through R_FEED 1 k plus VF it drops VDDF_A to V_FUNC + dropout at a cell voltage of 2.338 V.
> - In the override, **layer A's detectors are therefore not guaranteed functional below about 2.34 V, short or no short** (`hold_r10e.out.txt`: hold 0 ms at ≤ 2.34 V; 0.09 ms at 2.36 V).
> - Round 10d's "A override" failures at 2.20–2.31 V were partly this. It needs a fix in the next design round (R_OD/R_FEED values, or a floor on the override grant), whichever option the lead takes.
>
> **PF divider (#8 rev 11e, ≥ 1 MΩ): N/A.** R_PFB (32 k) is on the #8 24 VAC front-end sense arm and touches no store net.
>
> **Lead decision needed.** Options:
> - Re-open a parts option, (b) or (c), at about 173–179 parts.
> - Relax a rule: the 1.5× pulse margin for a 1.2 V-rated single FET, plus +2 parts; or the B restart margin.
> - Accept a bounded B exception band.
>
> In every case, the R_OD/R_FEED override hold above must be fixed.

## Round 10d (kept for history)

> **Round 10d (2026-12-15 07:10 Pacific). This section supersedes round 10c wherever the two disagree.** It addresses the five blockers in reviewer RETURN #9 7734487845 by design, as the lead dispositioned them. Model: `hardware/power/store_r10d.py` (stdlib; imports `store_r10c.py`), output `store_r10d.out.md`. Run on builder.mi in Docker `python:3.12-slim` (image 5b5fe805d367) as container `elec-store-model10d` with `--rm`, rc 0; no `elec-store-*` container remains. sha256: `store_r10d.py` 1a33851b…8318; `store_r10d.out.md` af3dd3ab…78a3. **Calculated, not measured**: no SPICE, no schematic, no ERC/DRC, no bench work.
>
> | Item | Round 10d result |
> |---|---|
> | Store backlight cap | **255 cd/m²** (unchanged) |
> | Must, 15 min, EOL, worst room, 1 s scan | **η 0.80 +103.3 s (+43.3 over the +60 s line, need ≥ +30); η 0.85 +191.8 s** |
> | EL-7 (steady 5 °C, both pairs on) | η 0.80 12.1 min |
> | Parts | **159** (10c 148; stop line ≈ 160) |
> | Quiescent / install-by | 154.0 µA / **18 d** (calc 18.4) |
> | Blocker 1 | One raw net per cell terminal (CELL+_T, CELL−_T), pin whitelist, listed joins; worst single short beyond any pin 0.97 W ≤ 1.78 W (R_RET_x 15 Ω 2512); L10-5 rewritten with 4 fixtures |
> | Blocker 2 | Conservative envelope: per-current sub-interval sweep (time at the lowest current, power at the highest, unclipped; a mechanism counts only above its guaranteed trip). **✗ for both layers** (below). 10c's 61.1 mJ reconciles to 639.1 mJ unclipped |
> | Blocker 3 | Weighted SC_A reverted. A senses only the R_LIM pair, B only R_SH. SC_A trip min 1.14 A, SC_B 1.15 A; D-RLIM corrected (R_SH + 2 R_LIM via RB_IN2/RB_IN3) |
> | Blocker 4 | L10-4 minimum includes tolerance (110 k 1 % = 108.9 k); R_QFD 110 k at HB/Q_FN; FMEA generated from the §15 netlist table, one row per physical net |
> | Blocker 5 | SN74AUP1G74 latch per layer: cleared on power-up (POR_A ratio 3.4), set only by a Schmitt-limited grant edge (≥ 0.11 s apart) while /CLR is high; never by voltage/current; TMP_A not bypassed; R_OD 100 k → 15 k (OVR_A release margin 0.268 V) |
> | Restart | Layer B margin 0.151 V (≥ 0.15) |
> | #8 handoff | Store discharge peaks **< 1.11 A**; new FW-RST latch-reset rules |
>
> **Envelope blocker (needs a lead decision).** At the bottom of the cell window the gate drive is ≈ 1.8 V against AON5820 V_th max 1.0 V, and each gate's source sits above CELL−_x by the sense offset and the FETs below it. Above a self-limit current I_sl the top FET can go linear (I_sl 1.39 A at 2.20 V, 1.67 A at 2.286 V; SC_A guaranteed trip 1.73 A). Layer A then has no guaranteed latched mechanism while one package can dissipate v0 × I ≈ 4 W (41 failing points; 123 with the override). Layer B fails in a narrow band at 3.43–3.52 A, where only OC's 25 ms delay is credited, at a linear-FET bound of 8–9.5 W (ΔTj 64–77 K vs 60 K; 278 points). Options:
> - (a) a FET with V_th max ≤ 0.7 V at the AON5820's R_on(1.8 V); 0 parts, but new datasheet and sourcing;
> - (b) a linear-mode/desat detector per layer (≈ +7 parts each);
> - (c) a per-layer gate-drive boost (≈ +10 parts each).
>
> Any parts option passes the ≈ 160 stop line.
>
> **Other known ✗:** override-failed two-diode Q_FB row (1.851 vs 2.65 V, fault state, degraded charge only); OC predicted 4.383 W / 2.373 kJ at 5 Ω (B-OC1, release-blocking).

## Round 10c (kept for history)

> **Round 10c (2026-12-15 04:05 Pacific). This section supersedes round 10b wherever the two disagree.** It fixes the four design blockers in reviewer RETURN #9 7731152410 by design, as the lead dispositioned them in #9 7731164040. Model: `hardware/power/store_r10c.py` (stdlib; imports `store_r10a.py`), output `store_r10c.out.md`. Run on builder.mi in Docker `python:3.12-slim` (image 5b5fe805d367) as container `elec-store-model10c` with `--rm`. The run finished at 03:58 Pacific (11:58 UTC) with rc 0, and no `elec-store-*` container remains. sha256: `store_r10c.py` 718c9bfc…e355; `store_r10c.out.md` 72e10247…ce84. **Calculated, not measured**: no SPICE, no schematic, no ERC/DRC, no bench work.
>
> | Item | Round 10c result |
> |---|---|
> | Store backlight cap | **255 cd/m²** (unchanged) |
> | Must, 15 min, EOL, worst room, 1 s scan | **η 0.80 +104.1 s (+44.1 over the +60 s line, need ≥ +30); η 0.85 +192.3 s** |
> | EL-7 (steady 5 °C, both pairs on) | η 0.80 12.1 min; η 0.85 13.4 min |
> | Discharge path at 2.5 V | 473 mΩ (10b 430): 4 × AON5820 plus 2 × 30 mΩ R_LIM |
> | Parts | **148** (10b 134) |
> | Quiescent / install-by | 144.2 µA / **19 d** (calc 19.9; 10b 20 d) |
> | B1 | Every cell-terminal connection goes through F1 or a series limiter placed ≤ 1 mm from the tab (net table §1d). R_UT is split into 2 × 59.0 k at 0.1 %. New rule **L10-5**, net class CELLP_RAW: ≥ 0.5 mm clearance, only first-element pins on the class, no capacitors, with fixtures |
> | B2 | Q_A/Q_B are now **AON5820** (I_DM 85 A). **R_LIM1 + R_LIM2** (2 × WSL2512 30 mΩ) sit at the GND end of the chain. Guaranteed I_pk ≤ 48.2 A, which is **1.76× I_DM**. A 41 × 31 ESR × v0 scan with each layer acting alone found 0 failures in either layer; ΔTj max is 17.3 K (A) and 30.6 K (B). With one element already shorted (a dormant fault, flagged with diagnostic D-RLIM and bench test X-RLIM), the margin is 1.10× with an R_LIM shorted and 1.32× with R_SH shorted |
> | B2, SC_A | The first 10c run showed a gap at mid ESR: the SC_A band spanned the 4-FET R_on spread. **SC_A now senses a weighted sum:** IN− = 0.83 V(N) + 0.083 V(GND), through R_SCN 200 k, R_SCG1+R_SCG2 2 × 1 M and R_SCC 2 M. That senses the shunt alone, and the GND share latches the trip at 1.66× trip max. Trip min is 1.18 A with reference 9.1 M / 240 k; response ≤ 0.07 ms. The sense bound now uses one consistent loop. C_VDD_A/B goes from 4.7 to 10 µF to cover a 0.3 ms B hold-up gap |
> | B3 | The store-negative chain now has 8 nodes (CELL−, N, D_B, M, D_A, S_A, L_M, GND), giving 28 pairs. The AON5820 in-package pairs are enumerated, and each package belongs to one layer only. L10-1 gets an intra-footprint exception and two new fixtures. One FMEA row per distinct net (106 rows). The override level shift (MMBT3904 Q_LS + R_LS1/R_LS2) keeps ≥ 100 k with any one resistor shorted (L10-4, plus a new fixture); minimum margin 0.289 V |
> | B4 | **Q_T_A** (DMG1013T, gate NODE_T_A) drives Q_M_A on, so CHG_A is off while TMP_A or SC_A is active; it has its own FMEA row. Minimum margin 0.256 V |
> | Restart | Layer B margin 0.152 V (≥ 0.15) |
> | #8 handoff | Store discharge peaks must stay **< 1.11 A** (unchanged; SC trip min 1.18 A) |
>
> **Known ✗ (explained in the output):**
> - R_UB_B open: the degraded UV_B min is 2.196 V, 4 mV below the cell minimum. UV_A (min 2.286 V) cuts first. No layer B string meets this check and the 0.15 V restart margin at the same time.
> - Two degraded pulse-margin rows (1.10× and 1.32×), each of which needs a second fault.
>
> **Open:**
> - AON5820: R_on below 2.5 V, Z_θJC, pin numbering (X-RON, X-SOA).
> - C_CASE [E].
> - R_LIM ms-pulse rating [U].
> - MMBT3904 I_CES [E].
> - C_VDD effective capacitance (X-CVDD).
> - Release-on-charge relies on BQ25173 OUT [E].
> - Sourcing: AON5820 has 95 in stock with lifecycle [U], and its alternate WSD2012DN25 has 2. R_LIM alternates are RALEC and FH. The 10b risks remain.

## Round 10b (kept for history)
> **Round 10b (2026-12-15 01:58 Pacific). This section supersedes round 10a wherever the two disagree.** It fixes the reviewer RETURN #9 7726569875 findings 1, 2, 3, 5, 6, 7 and 8 by design, as dispositioned by the lead in #9 7726581092. Finding 4 is now the release-blocking bench test **B-OC1**. Model: `hardware/power/store_r10b.py` (stdlib; imports `store_r10a.py`), output `store_r10b.out.md`. Run on builder.mi in Docker `python:3.12-slim` (image 5b5fe805d367) as container `elec-store-model10b`, `--rm`, rc 0, 01:50–01:58 Pacific (09:50–09:58 UTC). No `elec-store-*` container remains. sha256: `store_r10b.py` ab377033…2595; `store_r10b.out.md` 4fa29c0f…74f5. **Calculated, not measured**: no SPICE, no schematic, no ERC/DRC, no bench work.
>
> | Item | Round 10b result |
> |---|---|
> | Store backlight cap | **255 cd/m²** (unchanged) |
> | Must, 15 min, EOL, worst room, 1 s scan | **η 0.80 +107.1 s (+47.1 over the +60 s line); η 0.85 +195.3 s** |
> | EL-7 (steady 5 °C, both pairs on) | η 0.80 12.1 min; η 0.85 13.4 min |
> | Recharge worst (a)/(b)/(c) | 358 / 418 / 118 s |
> | Parts | **134** (10a 113; round 10 59) |
> | Quiescent / install-by | 142.9 µA (+11.2 µA, mostly the two 0.1 % node dividers) / **20 d** (calc 20.1; 10a 21 d) |
> | F1 ratings | Per-layer TPS7A0233P rail (3.25–3.35 V). Every layer part is at or below its recommended maximum over the whole 2.20–3.80 V cell window. Dead-supply table: gates are off |
> | F1 windows | NODE_UV_A and UVOC_B are fed by a 0.1 % divider (118 k / 665 k) from the CELL+ Kelvin sense, not a pull-up to VDD. Layer A string re-chosen: 361 k / 22.3 k / 42.7 k / 2.4 M; UV 2.286–2.414, OV 3.568–3.702. Layer B: 442 k / 32.0 k / 54.2 k / 5.6 M; UV 2.230–2.356, release ≤ 2.527, OV 3.638–3.774. **Layer A targets moved to UV_A ≥ 2.28 and OV_A ≤ 3.72 (80 mV inside the cell rating). Lead ruling needed** |
> | F2 | Order CELL−–R_SH–N–DSG_B–D_B–CHG_B–M–DSG_A–D_A–CHG_A–GND. 5 adjacent bridges are part rows; the 10 non-adjacent bridges are DRC-excluded (L10-1 class STORE_NEG, ≥ 0.5 mm, fixtures). One FMEA row per net. L10-3 (tab feed) and L10-4 (cross-domain links ≥ 100 k or a gate) added |
> | F3 | F1 credited only from the datasheet pre-arcing gates (2 In ≤ 120 s, 10 In 10–100 ms) and the 100 A breaking capacity. It is guaranteed in 9 of 16 corners and otherwise not credited. Each layer contains every bolted corner on its own supply. Layer A uses SC_A (TLV7041; reference 9.1 M / 300 k; trip 1.1–6.0 A, response ≤ 0.13 ms) or the UV_A sag; layer B uses OC or the UV_B sag. I_pk ≤ 23.2 A |
> | F5 | DSG_A = (NODE_UV OR OVR_A) AND NODE_T, so the override never masks TMP_A or SC_A. Q_FB moved upstream of the BQ25173. Charger-fed site ≤ 80 °C (θ 25 K/W [E], B-T11) |
> | F6 | Q_LS/Q_LP level shift: minimum margin 0.399 V. Layer B restart margin 0.151 V (≥ 0.150) |
> | F7 | A stale DC input reaches the consumer-off deadline in ≤ 420 ms, or ≤ 433 ms with bursts still running (limit 500). Q_RST resets the hold on re-arm. WDO_N drives the permit LDO EN. C_c is now 39 nF: trough 1.97 V (needs ≥ 1.92); fastest grant 11 edges (needs ≥ 10) |
> | F8 | 100 k series resistor per follower input; clamp current ≤ 57 µA |
> | #8 handoff | Store discharge peaks (boost start, bulk-cap inrush) must stay below **1.11 A** (SC_A trip minimum), or SC_A latches layer A off (X-SC) |
>
> **Open:**
> - Layer A target change (lead ruling).
> - SC_A input below VEE in charge (≤ 0.8 µA, X-SC).
> - AO8810 I_DM 25 A vs I_pk 23.2 A (X-IDM, X-SOA).
> - θ_site 25 K/W [E].
> - SS14 reverse leakage [E].
> - DMG1012T IGSS unverified.
> - Sourcing: F1 and TLV7042 at 0 stock; BQ25173 thin; AO8810 LTB. Every new IC is on the sourcing_risk list (§16 of the output).

## Round 10a (kept for history)

> **Round 10a (2026-12-14 22:51 Pacific). This section supersedes round 10 wherever the two disagree.** It answers the lead rulings #9 7724499750 and the reviewer RETURN #9 7724578672 by design. Model: `hardware/power/store_r10a.py` (stdlib; imports `store_r10.py` unchanged), output `store_r10a.out.md`. Run on builder.mi in Docker `python:3.12-slim` as container `elec-store-model10a`, `--rm`, rc 0, at 2026-12-14 22:47–22:51 Pacific (06:47–06:51 UTC). No `elec-store-*` container remains. sha256: `store_r10a.py` ca5651ee…9d0f; `store_r10a.out.md` 404db106…3cfd. **Calculated, not measured**: no SPICE, no schematic, no ERC/DRC, no bench work.
>
> Provenance: the previous engineer crashed and left an uncommitted draft of `store_r10a.py` and `store_search.py` in the worktree. I reviewed that draft, rewrote the OC channel, the VDD feed, the permits, the readback and the FMEA, and reran it. Both files are committed here.
>
> | Item | Round 10a result |
> |---|---|
> | Store backlight cap (ruling) | **255 cd/m²** (largest ≥ 250 with η 0.80 ≥ +90 s) |
> | Must, 15 min, EOL, worst room, 1 s scan | **η 0.80 +102.8 s; η 0.85 +191.1 s** |
> | Recharge worst (a)/(b)/(c) | 358 / 178 / 118 s |
> | EL-7 (steady 5 °C cell, both pairs on) | η 0.80 12.1 min (+124 s over 10 min); η 0.85 13.4 min. At 0 °C: η 0.80 9.5 min (info) |
> | Q10-2 OC channel (layer B) | 20 mΩ shunt → LOT RC → LPV821 (G 128) → TLV3011B. Trip 450–521 mA filtered, false-trip margin 1.29. **AC monostable** (C_FB 4.7 µF to IN+): T_OFF 2.46–7.54 s |
> | 0.5–5 Ω PACK+ short, session | worst mean **0.195 W** (≤ 2.2 W), worst session **0.319 kJ** (≤ 2.7 kJ) |
> | Bolted PACK+ short | I_pk ≤ 23.2 A (≤ IDM 25 A). F1 clears in every corner alone (≤ 684 ms). VDD hold-up 16–132 ms > OC ≤ 19.5 ms; UV-on-sag acts first in 14 of 16 corners. F1 alone can reach T_j 189 °C (a FET may be lost, still contained); with the first responder ≤ 117 °C [E] |
> | F1 off-level | push-pull SN74AUP1G97 per DSG gate on a diode-fed VDD; V_GS(off) ≤ 0.114 V vs 0.20 V limit; 10 M gate-source on all four FETs |
> | F3 thermal | TMP390 per layer (A on the can → DSG_A; B in the PACK+ zone → DSG_B + charger-feed P-FET); TCO1 not credited. The BQ25173 has no safety timer: the charger-fed duration is bounded by temperature only (Q10a-1) |
> | F4 restart | full CC (≥ 154 mA) through the SS14 to the UV_B release (replaces 56 / 50.4 mA); OC-latched state modelled (H10); OVR level margin 0.12 V (thin) |
> | F5 permits | pulse-only AC pump; fail-off 386 ms; combinational lockout (AND3) + dead time 21–74 ms + 10 µs RC at each consumer; fresh re-arm 2 ticks |
> | F6 readback | TLV9004 followers on 3V3, 10 M divider tops; /CE via 330 k / 1 M → AUP1G17. A reader fault cannot enable the charger |
> | FMEA | 120 part rows (113 counted + 7 kept), 60 net rows. Three both-layer single faults, each excluded by a DRC rule. The OC function is single-layer (Q10a-3) |
> | DRC rules to #10 (Q10-4) | L10-1, L10-2, MLCC (series pair, or a single cap behind ≥ 1 kΩ), RB-attach. Each comes with a must-FAIL fixture |
> | Quiescent / install-by | 131.7 µA; **install-by 21 days** (calculated 21.6) |
> | Part count | **113** (round 10: 59) |
> | sourcing_risk | TLV7042, F1 (0 stock: alternates in §14 of the output), BQ25173 (thin), AO8810 (LTB), LPV821, TLV3011B, AUP1G97 (LVC1G97 fallback), AUP1G11, TMP390 |
>
> Open: Q10a-1 (hardware charge timer?); Q10a-2 (fault above 5 Ω: ≤ 1.78 W sub-trip until UV_B, energy bounded by the cell only, ≤ 3.34 kJ); Q10a-3 (OC is single-layer); Q10a-4 (113 parts vs the round-8 basis of 84). Bench/SPICE obligations: X-CFB, X-SAG, X-OVR, X-SOA, X-IDM, X-RSH, X-IOFF.

Status: **planning study. Calculated, not measured.** No contract edits. Round 10 answers review #9 7723303914 under the architecture ruling #9 7723315562: **two independent protection layers**, proven by a per-part/net FMEA, replacing the discrete BST2 / LOT / UVK / kill-chain / heartbeat-logic stages of rounds 7–9.

The settled choices stay: one Eaton **HSH1840-3R8857-R** at a **3.37 V** float, BT1 charging first (L-E), the split FW-4 (L-G), the 265 cd/m² silent store backlight cap (UX #9 7721980025), and C wire or adapter assumed.

**What changed in round 10 (one line each):**
- **Layer A (integrated charger/protector):** BQ25173 (CV ≤ 3.411 V, OCP 0.9–1.1 A latched, TSHUT, NTC window on /CE) + TPS22950 port (ILIM 1.09–1.81 A) + a **TPS3700** OV/UV window driving FET pair A (AO8810). No stocked single-chip LIC protector fits the 2.20–3.80 V window (§R.1), so layer A is three integrated ICs, not one: **lead question Q10-1**.
- **Layer B (independent):** F1 (1.6 A T, 200 A break) + TCO1 (SETfuse B0 on the can, 73 ± 2 °C) + TCO2 (B0 in the charger feed) + a **TLV6700** OV/UV window on its own VDD RC and Kelvin traces, driving FET pair B (AO8810). No package, supply trace, reference or GND trace is shared with layer A.
- **Retired:** BST2, UVK, LOT-S/LOT-I, the kill chain and its reservoirs, the AUP1G74 retry timer, TPS3831 × 2, all AUP logic, TLV3011B × 2, DMN63D8LDW × 4, R3 and I_PACK, the S-82A1ABT and the CSD83325L.
- **Permits kept, but functional only** (not a protection layer): a passive charge pump per direction from GPIO55/54, fail-off **≤ 207 ms** at the consumer, WDO clamp, fresh edges required, hardware cross-interlock (§R.8).
- **Restart defect found and fixed in this round:** with latching UV on both layers a dead cell could not recharge (release needed two body diodes). Layer A now has a **CHG-permit UV override**; layer B releases ≤ 2.552 V and restarts through one body diode at ≥ 56 mA (§R.5).
- **FMEA:** 36 rows. One both-layer single fault remains — the **cell−/GND bridge** — excluded by layout rule **L10-1** (lead question Q10-4) (§R.7).
- **Must at 265 cd/m²:** **η 0.80 +64.4 s, η 0.85 +149.4 s** (15 °C room) over 15 min. Path resistance rose 312 → 365 mΩ (two FET pairs + TCO), costing ≈ 10 s.
- **Part count 139 → 59** (same scope as round 9's 122 + 7 core + 10 readback); round-8 basis 84.
- **Install-by 21 days, conditional** (calculated 22.6 days at 125.6 µA).
- **Residual band in the PACK+ zone:** R_f 0.5–5 Ω gives up to **6.47 W** at the fault site for ≤ 28 min, bounded by TCO1/TCO2 only. This is **larger than the 3.43 W the lead called a fire risk** in round 7b. Flagged prominently: **Q10-2** (§R.6).

Author: hw-electronics (claude-opus-5.5). Round 9 was 2026-12-14 20:15 Pacific; round 10 is 2026-12-14 21:30 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), so it is a lithium-class cell. This study is design input for the hw-reviewer's lithium review. It does not claim the circuit is safe. There is no schematic, no SPICE and no ERC/DRC. Everything below is calculated from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba. Reference documents were merged in as documents only.

**Model and runs.**
- `hardware/power/store_r10.py` (round 10; stdlib) imports `store_upsize.py` (round 9, unchanged) and replaces the protection, permits, leakage and path. It writes `store_r10.out.md`. **Every round-10 number below comes from that file unless tagged otherwise.**
  - Reproduce: `cd hardware/power && python store_r10.py > store_r10.out.md` (about 3 min). Needs `store_upsize.py`, `buffer.py`, `envelope.py`, `store_prices.json`, `store_stock.json`.
- `hardware/power/store_stock.py` writes `store_stock.json` / `store_stock.out.md`: LCSC/JLC stock for the 25 candidate parts, fetched **2026-12-14 20:53 Pacific** (listings, not quotes).
- builder.mi was reachable. The model ran there in Docker `python:3.12-slim` as container **`elec-store-model10`**, `--rm`, rc 0, at **2026-12-14 21:09 Pacific** (2026-12-15 05:09 UTC). The stock snapshot ran there too. No `elec-store-*` container remains.
  - sha256: `store_r10.py` 8c8ba3e1…686d; `store_r10.out.md` e2ade605…9583; `store_stock.py` 95ff4e2d…fa92; `store_stock.json` 4c1feaed…f092. The committed out.md files are the builder outputs.
- `store_upsize.py` / `store_upsize.out.md` (round 9, 2e7266f) stay as the base model; their protection, permit and kill-chain sections are superseded.

**Tags.** **[S]** sourced (a primary datasheet; a distributor listing for stock and price). **[C]** calculated. **[E]** engineering estimate or design choice. **[U]** unverified.

**Withdrawn in round 10:**
- the S-82A1ABT-I6T1U protection IC (0 stock at LCSC/JLC; Verical 87 at MOQ 1250), its R1/C1/R2, R3 33 mΩ and the CSD83325L pair;
- BST2, UVK, LOT-S, LOT-I (TLV3012B × 3, TLV7031 × 2, LPV821), the kill chain (S, T1/T2, Q_K1/Q_K2, reservoirs V_B1/V_B2), the hold/retry (AUP1G74, R_H/C_H, tw 2.20–10.09 s);
- the round-9 permit logic: TPS3831G33 × 2, PE2_X, AUP1G08/1G11/2G17/1G14/1G74, TLV3011B × 2, DMN63D8LDW × 4, Q_CE1/Q_CE2 in series, BLOCK and Q_OV/Q_EN1–3;
- H-LOT-SRC and EL-4 (the parts are gone);
- the readback of G_C/G_D/PE2 on U150 P0.3–P0.6 and AIN1 I_PACK;
- the round-9 values T_OFF 269 ms / stale 469 ms (now 207 ms), the BT1 + store overlap ≤ 269 ms (now ≤ 207 ms), V8 46.5 µA (now 55.6 µA board), install-by "calculated 22.5" (now 22.6), Must +75.2 / +161.7 s (now +64.4 / +149.4 s, 1 s scan);
- the L-T layout rule (no chain node S).

The round-9 §4 and §5 text below is kept for the record and marked superseded; git 2e7266f has it unchanged.

## 0. Verdict and deliverable map

Basis: HSH1840 at 3.37 V, EOL; active-touch load (ACT) at 1.232 W; the **265 cd/m² store cap**; scored from the earliest settled-float declaration; the BT1 refill as a power trajectory, **worst start on a 1 s scan**, plus two ramps; round-10 path resistance; no self-heating credit unless stated.

| Requirement | Result (round 10) | |
|---|---|---|
| **Must at η 0.80** (B-E1 floor): ≥ 15 min + 60 s, 15–25 °C room | 15 °C room **16.1 min, +64.4 s** (+4.4 s over the +60 s line); 25 °C 20.1 min (+305.9 s) | ✓ by design; thin; **B-E1** release-blocking |
| **Must at η 0.85** | 15 °C **17.5 min, +149.4 s**; 25 °C 21.7 min (+400.4 s) | ✓ |
| At 250 cd/m² (UX floor) | η 0.80 +136.5 s; η 0.85 +226.7 s | ✓ (fallback if B-E1 is marginal) |
| At 275 cd/m² | η 0.80 **+28.5 s ✗**; η 0.85 +104.5 s | not used |
| **Should:** ≥ 10 min at a 5 °C room | η 0.80 12.9 min (+173 s); η 0.85 14.1 min (+247 s) | ✓ |
| (a) end of 15 min session → 5 min ≤ 12 min | worst scored 7.0 min | ✓ **+298 s** |
| (b) → settled full ≤ 60 min | worst scored 53.0 min | ✓ +418 s |
| (c) cut-off → 5 min ≤ 45 min, from BT1 READY (19.87 min worst) | worst scored 43.0 min (15 °C, new-max cell) | ✓ **+118 s**; +43 s after one READY loss |
| Double-empty start → store 5 min | ≤ 62.9 min | stated |
| Layer A / B thresholds inside 2.20–3.80 V | UV_A 2.302–2.418, OV_A 3.564–3.686; UV_B 2.253–2.367, OV_B 3.620–3.744 V | ✓ all 13 checks (§R.3) |
| Single fault across the layers | 36-row FMEA; **1 both-layer fault (cell−/GND bridge) excluded by layout L10-1** | Q10-4 |
| Pack-zone hard short | 27 A peak, F1 clears ≤ 8 ms (200 A break) | ✓; X-IDM (AO8810 pulsed rating) |
| Pack-zone soft short 0.5–5 Ω | **E band: ≤ 2.95 A, ≤ 6.47 W at the site, ≤ 28 min to UV_A; TCO1/TCO2 bound** | **✗ against the 3.43 W line → Q10-2** |
| Permits (functional): fail-off ≤ 500 ms at the consumer; WDO dominant; fresh re-arm; break-before-make | **207 ms**; WDO clamp ≤ 0.21 V; new edges only; cross-interlock in hardware | ✓ (§R.8) |
| BT1 outside the permits | unchanged; store charge only after READY + 2 s; overlap after a READY loss ≤ 207 ms | ✓ |
| Unpowered install-by | **21 days, conditional** (calculated 22.6; ≥ 31.4 days to 2.20 V) | §R.13 |
| Part count | **139 → 59** (round-8 basis 84) | §0.2 |

### 0.1 Ruling deliverables (#9 7723315562)

| Ruling item | Where | Result |
|---|---|---|
| Layer A: integrated LIC-capable charger/protector | §R.1, §R.2 | No stocked single-chip protector fits; BQ25173 + TPS22950 + TPS3700 window (Q10-1) |
| Layer B: fuse + TCO1 + independent OV/UV on its own supply and package | §R.2–§R.4 | F1 + TCO1 + TCO2 + TLV6700 on its own VDD RC and Kelvin traces |
| Single-fault criterion across layers, per-part/net FMEA | §R.7, `out.md` §6 | 36 rows; one excluded by layout (Q10-4) |
| Retire discrete BST2/LOT/UVK/heartbeat logic | §R, §0.2 | all retired; permits reduced to passive pumps |
| Candidate ICs, dated LCSC/JLC stock, HSH1840 fit | §R.1, `out.md` §0 | 25 parts, 2026-12-14 20:53 Pacific |
| FMEA | §R.7 | as above |
| Part count well below 84 | §0.2 | **59** |
| Must at η 0.80/0.85, cap ≥ 250 | §0, §R.3 | +64.4 / +149.4 s at 265 |
| Install-by with the new quiescent draws | §R.13 | 125.6 µA; 21 days conditional |
| Firmware permits and BT1 roles | §R.9 | stated |
| #10 boundary and #8 handoff | §R.10, §R.11, §9 | stated |

### 0.2 Part count (protection + permits + readback)

Same scope as round 9 (122 protection/permit + 7 core charge-permit + 10 readback = 139). Hand count from `out.md` §8 [C]. BQ25173, TPS61023, TPS22950, TPS63802, NTC + TLV7042, ADS1115 and ADS7953 are kept and not counted in either round.

| Block | Round 9 | Round 10 | Parts (round 10) |
|---|---|---|---|
| Protection | 55 (kill chain 33 + LOT 22) | **37** (layer A 19 + layer B 18) | TPS3700/TLV6700 + 0.1 % strings, R_fb, C_INA, VDD RC, gate pull-ups, level shifts Q_P/Q_M, AO8810 × 2, override Q_OA/Q_PA/R_gPA/R_SA, F1, TCO1, TCO2 |
| Permits + charge permit | 67 (60 + 7) | **19** | per direction R_pad, C_c, BAT54S, C_h, R_b, R_s, R_pd; BAT54C WDO clamp; Q_ILC/Q_ILD/Q_CE; R_CE 4.7 k |
| Readback | 10 | **3** | M_S divider (2), /CE → U150 100 k |
| **Total** | **139** (round-8 basis 84) | **59** | |


## R. Round 10: two-layer protection (supersedes the round-9 §2.2 IC rows, the §3 permit rows, §4 and §5)

All numbers here are from `store_r10.out.md` (builder run `elec-store-model10`).

### R.1 Integrated candidates and stock (ruling: layer A integrated; Q10-1)

LCSC/JLC snapshot 2026-12-14 20:53 Pacific (`out.md` §0; listings, not quotes). Window needed: OV trip inside 3.48–3.80 V (above float max 3.411 V + 0.15 V nuisance margin, below the 3.80 V rating) and UV trip ≥ 2.20 V and ≤ the burst-minimum terminal − 0.05 V (2.50 V).

| MPN | Role | LCSC | JLC | Fit to HSH1840 | Verdict |
|---|---|---|---|---|---|
| S-82A1ABT-I6T1U | single-chip protector (round 9) | 0 | 0 | VCU 3.715–3.777, VDL 2.340–2.455: fits | **no stock** (Verical 87, MOQ 1250) |
| HY2112-HB | single-chip protector | 0 | 0 | VCU 3.625–3.675 fits; VDL 2.45–2.55 truncates the reserve | no stock, poor fit |
| BQ29706DSER | single-chip protector | 5,102 | 5,102 | OVP 3.85 V > 3.80 V rating | **fails** |
| HY2112-AB / -CB, HT2122ARTZ | LFP protectors | 4,185–17,534 | — | UV 2.0–2.15 V < 2.20 V | **fail** |
| **TPS3700DDCR** | layer A window | 10,485 | 10,483 | resistor-set, VIT+ 396–404 mV | **selected** |
| **TLV6700DDCR** | layer B window | 819 | 819 | resistor-set, VIT+ 396–404 mV | **selected** |
| **AO8810** | FET pairs A and B | 11,290 | 11,290 | 20 V common-drain dual N, 20 mΩ @ 4.5 V | selected; alt FS8205A (127,780) |
| DMG1013T-7 / DMG1012T-7 | level shift, override, interlock | 314,700 / 32,710 | | VGS(th) −0.5…−1.0 / 0.5…1.0 V | selected |
| BQ25173DSGR | charger (kept) | 55 | 118 | CV ≤ 3.411 V by FB | kept; **thin** |
| TPS22950CDDCR / TPS63802DLAR | port / converter (kept) | 4,623 / 30,350 | | | kept |
| TLV7042DDFR | NTC window (kept) | **0** | **0** | | alt RS8907XF (510) **[U]**, not datasheet-checked |
| 3403.0168.11 (Schurter) | F1 | **0** | **0** | 1.6 A T, 200 A @ 63 V | authorised stock elsewhere (round 9: 4,766); LCSC alt SART S6125-H-1.6A (1,000) **[U]**: 50 A @ 125 V, I²t not checked |
| SETfuse B0 | TCO1/TCO2 | 625 | 625 | opens 73 ± 2 °C, 3 A | selected; B18 (81 °C) rejected: above the 70 °C cell rating |

**Deviation (Q10-1).** There is no stocked single-chip LIC protector whose thresholds fit. "Layer A integrated" is therefore BQ25173 (CV, OCP, TSHUT) + TPS22950 (ILIM, reverse block) + a TPS3700 resistor-set window. If the lead wants a true single-chip layer A, the only fitting part is the S-82A1ABT reel (MOQ 1250, Verical); the FMEA does not change.

**Diversity (stated).** TPS3700 and TLV6700 are different TI parts but share the 400 mV window architecture. Random faults are independent; systematic diversity is limited. A different-vendor layer-B window was not searched in this round (Q10-6).

### R.2 Block diagram

```
 V_PRE ─ BQ25173 (CV ≤3.411 V, OCP 0.9–1.1 A latched, TSHUT; /CE ← NTC window ∧ CHG permit via Q_CE)
           OUT ─ TCO2 (B0) ─┐
 cell+ ─ F1 1.6 A T ─ TCO1 (B0 on the can) ─ PACK+ ──┴─ TPS22950 (ILIM 1.09–1.81 A; ON ← DISCH permit) ─ TPS63802 ─ VSYS
 cell− ─ [AO8810 pair A: DSG_A | CHG_A] ─ node M ─ [AO8810 pair B: DSG_B | CHG_B] ─ GND

 Layer A: VDD_A = cell+ Kelvin A ─ R_VDD_A 1 k ─ C_VDD_A 100 nF;  GND_A = cell− Kelvin A
          TPS3700: string R1 422 k / R2 25.5 k / R3 49.9 k (0.1 %), R_fb 3.3 M (UV latch), C_INA 47 nF C0G
          OUTA (UV) ─ R_SA 22 k ─ DSG_A gate (220 k pull-up to VDD_A)   ← override Q_PA (VDD_A) when CHG permit up
          OUTB (OV) ─ Q_P_A ─ Q_M_A (source M) ─ CHG_A gate (220 k pull-up to VDD_A)
 Layer B: VDD_B / GND_B on their own Kelvin traces;
          TLV6700: R1 432 k / R2 30.1 k / R3 53.0 k (0.1 %), R_fb 6.2 M
          OUTA ─ DSG_B gate (220 k);  OUTB ─ Q_P_B ─ Q_M_B (source GND) ─ CHG_B gate (220 k);  no override
          + F1, TCO1, TCO2
```

The pairs are common-drain. DSG gates are driven directly (their source is the more negative end in discharge). CHG gates sit below cell− while charging, so each needs the level shift: OUTB low → Q_P on → Q_M on → CHG gate = its source → off. Q_M VGS ≥ cell voltage (≥ 2.2 V) ≫ VGS(th) max 1.0 V [S].

### R.3 Thresholds and checks (`out.md` §1)

Corners: R ±0.1 %, R_fb ±1 %, R_pu ±1 %, input bias ±25 / ±15 nA, VIT+ 396–404 mV, VIT− 387–400 mV over −40…125 °C [S/C].

| Layer | UV trip V (min/nom/max) | UV release V | OV trip V (min/nom/max) | OV release V | string µA |
|---|---|---|---|---|---|
| A (TPS3700) | 2.302 / 2.366 / 2.418 | 2.643–2.737 | 3.564 / 3.625 / 3.686 | 3.483–3.650 | 6.03 |
| B (TLV6700) | 2.253 / 2.316 / 2.367 | 2.463–2.552 | 3.620 / 3.682 / 3.744 | 3.538–3.707 | 5.82 |

All 13 checks pass: OV_B max 3.744 ≤ 3.80; OV_A max 3.686 ≤ 3.70; OV_A min − float max 0.154 V and OV_B 0.210 V (≥ 0.15); UV_A/UV_B min ≥ 2.20; V_END burst-minimum terminal − UV_A max 0.082 V and − UV_B max 0.133 V (> 0.05); UV_A hysteresis ≥ 0.225 V (> ESR rebound 0.14 V); UV_B hysteresis ≥ 0.096 V; UV_B release max 2.552 ≤ 2.553 (restart); override off-level 0.251 V < 0.4 V; UV_A release max 2.737 < float min 3.330.

**Ordering.** A and B overlap (two ±1.5 % references give each OV band ≈ 120 mV); strict A-inside-B ordering is infeasible inside 3.48–3.80 V. B is placed to stay inside the rating and clear of normal operation; the BQ25173 CV normally acts first, then OV_A, then OV_B.

INA+ filter: 47 nF C0G, τ 3.0 ms (noise only).

### R.4 Fail-to-trip on supply or reference loss (each layer)

- **VDD trace, R_VDD open or C_VDD short:** the gate pull-ups lose supply → DSG and CHG gates fall → that layer is OFF (store lost, safe). R_VDD limits a C_VDD short to 3.8 mA.
- **VDD below UVLO (1.3–1.7 V):** OUTA is driven low → DSG off [S]. OUTB goes Hi-Z → CHG may stay on; this is only reachable with the cell below 1.7 V, already outside the window (FW-LOW, service).
- **Kelvin GND trace open:** that layer's outputs are undefined and it may stay ON; the other layer is intact (FMEA).
- No timing proof inside a layer is needed (ruling); comparator propagation is µs-class [S].

### R.5 Restart after a UV trip (defect found and fixed)

The first round-10 draft latched UV on both layers with R_fb. Release (2.737 V) then needed the cell charged through **both** DSG body diodes, which the BQ25173 headroom cannot do: recharge (c) was infinite. Fix:

- **Layer A override.** While the CHG permit is granted, Q_OA (DMG1012T, gate = the Q_CE gate node) turns on Q_PA (DMG1013T, source VDD_A, R_gPA 1 M pull-up), which drives DSG_A to VDD_A. OUTA reaches the gate through R_SA 22 k, so the override wins. Draw ≤ 124 µA from VDD_A, only while charging. Without the override, the gate sits ≤ 0.25 V (< VGS(th) min 0.4 V).
- The override cannot discharge the cell: with the CHG permit up the port and converter are off (hardware cross-interlock, §R.8). If the interlock also fails (a double fault), layer B's UV still covers.
- **Layer B has no override** and a small hysteresis: release max 2.552 V ≤ B_REL_MAX = V_PRE min 3.678 − 1.0 V body diode − 50 mA × 2.5 Ω = 2.553 V. A dead cell charges through the DSG_B body diode at **≥ 56 mA** at the release point (≥ 50 mA required); diode loss ≤ 192 mW.
- A stuck load after a layer-A failure gives a bounded hiccup on layer B: each on-period ends at UV_B trip, so OCV stays ≥ 2.20 V. No retry timer.
- Body-diode charging is modelled up to the UV_B trip band; recharge (c) uses it (§0).

### R.6 Faults in the PACK+ zone, and the residual band (Q10-2, flagged)

PACK+ zone = F1/TCO1 output → TPS22950 IN, plus the TCO2 → PACK+ charger feed. Faults behind the port are limited by ILIM. Clearing: I ≥ 10 In → t ≤ I²t/I² (F1 I²t 5.89 A²s); 2–10 In → ≤ 120 s (UL 248-14); < 2 In not credited [S/C]. Full grid in `out.md` §4.

| R_f | Outcome (worst row) |
|---|---|
| 0 Ω, new cell, ESR 0.5 × max [E] | 27 A peak, F1 clears ≤ 8 ms; F1 breaks 200 A ✓; AO8810 pulsed rating **X-IDM** to confirm |
| 0–0.3 Ω, other cells | UV_A trips at once (U) or F1 clears ≤ 120 s |
| **0.5–5 Ω** | **E band: I ≤ 2.95 A, ≤ 6.47 W at the site, cell drains to UV_A in ≤ 28 min**; temperature bounded only by TCO1/TCO2 (71–75 °C) plus the gradient [E, bench B-T10] |
| Charger into a PACK+ short | BQ25173 CC ≤ 192 mA, ≤ 0.75 W; TCO2; the permit drops /CE ≤ 207 ms on a hang |

**This is the weak point of round 10.** In round 7b the lead ruled 3.43 W at a fault site a fire risk and the LOT channel was added. The ruling retires LOT, and neither the TPS3700 nor the TLV6700 measures current, so the 0.5–5 Ω band is back at up to 6.47 W. Mitigations in the design: the PACK+ zone is kept tiny with no GND copper adjacent (L10-2), and only open-mode, flex-termination or series-pair MLCCs sit on PACK+, so the credible initiator is an IC-internal short in TPS22950 or BQ25173. **Lead options (Q10-2):**
1. accept the band with L10-2 and the MLCC rule, bounded by TCO1/TCO2 (0 parts);
2. buy the S-82A1ABT reel (its VDIOV1 1.107–1.320 A would trip the band down to ≈ 2.5 Ω [E]; still residual above);
3. add one current-sense comparator channel on a shunt in layer B (≈ +8 parts [E], +33 mΩ path, ≈ −10 s Must [E]), trip ≥ 1.1 A, which reduces but does not close the band above ≈ 3 Ω [E].

### R.7 FMEA summary (`out.md` §6, 36 rows)

Every part and net in both layers, the permits, the charger, the port and the readback. Each row states the effect on layer A, on layer B, and what still covers OV (H1), UV (H2), overcurrent (H3), over-temperature (H4) and cold charge (H5).

- **No shared package, supply trace, reference or GND trace** between layers. Separate Kelvin traces from the cell tabs.
- **Single faults that defeat both layers: 1.** The **cell−/GND bridge** bypasses both FET pairs. H1 is still covered by the BQ25173 CV and H3 by F1/TCO1, but H2 (over-discharge) is left to firmware only. **Excluded by layout rule L10-1** (cell− and GND never adjacent; node M island between them, ≥ 0.5 mm, no shared via field). **Lead ruling Q10-4.**
- Node M short to cell− (pair A bypassed) or to GND (pair B bypassed): the other pair covers.
- Override Q_OA/Q_PA D-S short or R_SA short: UV_A lost; UV_B covers. Override open: the store may not recharge (safe; firmware diagnostic).
- BQ25173 pass short: OV_A and OV_B cut charge; V_PRE ≤ 3.90 V.
- NTC window stuck "OK": cold-charge inhibit lost, no layer-B cold block. Covered by Stefan's room ≥ 0 °C and the low charge rate (0.43 C) [E]; hot by TCO1. **Q10-5:** does the lead accept no second cold block?
- Permits: any permit fault leaves both layers intact (the permits are not a protection layer).

### R.8 Permits (functional; ruling: fail-off ≤ 500 ms at the consumer)

Per direction: GPIO (software-toggled, 100 Hz ± 20 %, period 8.3–12.5 ms) → C_c 47 nF C0G → BAT54S pump → hold C_h 100 nF C0G ∥ R_b 1.5 M ∥ (R_s 100 k + R_pd 2.2 M) → consumer gate. GPIO55 = CHG (→ Q_CE → BQ25173 /CE, 4.7 k pull-up to V_PRE = off), GPIO54 = DISCH (→ TPS22950 ON and TPS63802 EN).

| Property | Bound | Basis |
|---|---|---|
| Fail-off, stuck / stale / missing command | **≤ 207 ms** (TPS22950 ON); 173 ms (/CE via Q_CE); 109 ms (TPS63802 EN) | [C/S] |
| Turn-on | 7 edges, ≤ 88 ms | [C] |
| GPIO stuck high or low | C_c blocks DC → hold decays as above | topology |
| Power-up / brownout / power-down | GPIOs Hi-Z with pad pull-downs → no edges → holds stay 0 or decay | topology |
| WDO asserted | BAT54C clamps both holds ≤ 0.21 V (< 0.35 V) | [E; B-P1] |
| Fresh request after reset or WDO release | only new edges charge the hold; no DC path can hold a grant | topology |
| Interlock | Q_ILD (gate = CHG hold) clamps the DISCH gate; Q_ILC (gate = DISCH hold) clamps Q_CE; both off once either hold ≥ 1.0 V | [S] hardware |
| Break-before-make | firmware T_HANDOFF 2 s ≥ t_off; a firmware fault can overlap ≤ 101 ms | [C] |
| Single faults | R_b open 523 ms, R_pd open 348 ms (functional; both layers intact) | [C] |
| Boot glitch (one edge, fast corner) | enable ≤ 117 ms; harmless | [C] |

WDO_N no longer needs its 1 M pull-down: an open WDO just means no clamp, and the permits still fail off by topology.

### R.9 What the firmware permits and BT1 still do

- **Permits:** functional gating only. CHG = run the charger (after BT1 READY + 2 s, inside the NTC window, cell ≥ 2.2 V); DISCH = run the store session. **New role:** a granted CHG permit also overrides layer-A UV, so a cell below UV_A restarts. Firmware stops CHG below 2.2 V OCV (FW-LOW) and outside window B (FW-NTC, a second block behind the hardware one).
- **Not credited** for protection: OV, UV, OC, OT and cold charge are covered by layers A and B without firmware.
- **Rest protocol:** T_OBS = 207 ms + 10 ms read = 217 ms; T_REGRANT = 7 × 12.5 ms + 50 ms = 138 ms; duty 57.65/60.
- **Settled full:** unchanged from §1.3 (3 qualified rests over ≥ 120 s, ≤ 3.0 mV rise, ≥ 3.270 V, STAT steady LOW), except the qualification sources: the grant is now read as **/CE on a U150 bit** (was G_C/PE2_C on P0.3/P0.5), and G_D is no longer read (the DISCH hold is inferred from the TPS22950 output on AIN1).
- **BT1:** outside the permits, charges from reset, CHG_INH defaults to allowed (B-I1 and the DISCH OR stay withdrawn). Store charging starts only after BT1 READY + 2 s. On a READY loss firmware stops CHG_CMD; BT1 and store charging overlap ≤ **207 ms** (was 269 ms).

### R.10 Changes at the #10 boundary

| Item | Round 9 | Round 10 |
|---|---|---|
| Native pins | GPIO55 CHG, GPIO54 DISCH | unchanged; **period 8.3–12.5 ms** (was 16–20 ms) |
| Stub B parts | TPS3831 × 2, PE2 logic, BLOCK / FET2 permit, kill chain, R3 | **removed** |
| WDO_N | 1 M pull-down required | not required (no clamp when open; still fail-off) |
| U150 expander | P0.3 PE2_C, P0.4 PE2_D, P0.5 G_C, P0.6 G_D | **one bit: /CE readback via 100 k**; three bits freed |
| ADS1115 (0x49) | AIN0 PACK+, AIN1 I_PACK, AIN2 STAT, AIN3 /PG | AIN0 PACK+, **AIN1 TPS22950 OUT**, AIN2 STAT, AIN3 /PG |
| ADS7953 | CELL+_S, CELL−_S | + **M_S** (node M divider) on a spare channel |
| Layout rules | L-T, L-I-1…4, E-M2 | **L10-1, L10-2, MLCC rule** (§R.12); L-T withdrawn; L-I-1…4 and E-M2 stand |

### R.11 #8 handoff

- V3/V4 unchanged (charger branch, /CE 4.7 k pull-up kept).
- V7 always-on 3V3 load ≈ **1.6 mW** [E] (was 3.12): NTC 0.93, STAT/PG 0.14, ADS 0.017, pumps ≈ 0.26 per active direction.
- V7b: BLOCK removed; /CE 3.89 mW while charging.
- V8: board standing draw **55.6 µA** (cell leakage excluded).
- V9: new thresholds (§R.3). V17 removed. V20/V21 replaced (§9).
- BT1 + store overlap after a READY loss ≤ 207 ms (Q-8C, was 269 ms).
- No change to V_PRE timing, the first-second budget or the E2 valley (Q-8A/Q-8B stand).

### R.12 Layout rules for #10 (requirements)

- **L10-1:** cell− and GND copper never adjacent on any layer; the node M island sits between them with ≥ 0.5 mm clearance and no shared via field. Kelvin traces A and B from the cell− tab are separate.
- **L10-2:** the PACK+ zone (F1/TCO1 out → TPS22950 IN, TCO2 feed) is as small as possible, with no GND copper adjacent on the same or the next layer.
- **MLCC rule:** capacitors on PACK+ and VDD_A/VDD_B are open-mode, flex-termination or series pairs.
- Separate VDD_A / VDD_B Kelvin traces from the cell+ tab, routed apart.
- TCO1 thermally bonded to the can; TCO2 inside the PACK+ zone.

### R.13 Quiescent draw and install-by (`out.md` §7)

| Item | µA |
|---|---|
| HSH1840 leakage bound (72 h value) [S] | 70.0 |
| TPS3700 + TLV6700 IDD max [S] | 26.0 |
| Strings A + B incl. R_fb/R_pu branches [C] | 13.2 |
| AO8810 gates through 220 k (IGSS bound [E], **X-IGSS**) | 4.0 |
| Level shifts, BQ25173, TPS22950, TPS63802 off | 2.2 |
| Sense dividers CELL+_S, CELL−_S, PACK+, M_S [E] | 6.8 |
| Split-rail clamp leakage [C/E] | 3.4 |
| **Total** | **125.6** (round 9: 116.5) |

Shipped at 2.95 ± 0.05 V, C new min at 0 °C (510 F), stored 0–25 °C: **22.6 days** to UV_A max; ≥ 31.4 days to 2.20 V after the trip currents. **Install-by 21 days, conditional** on the same conditions as round 9 (ship voltage, storage temperature, the 70 µA leakage bound). Past UV_A, the unit restarts when firmware grants CHG (§R.5), down to 2.20 V; below that FW-LOW → service.

### R.14 Round-10 questions, holds and bench gates

**Lead:**
- **Q10-1:** accept "layer A integrated" = BQ25173 + TPS22950 + TPS3700 window (no stocked single-chip protector fits), or buy the S-82A1ABT reel.
- **Q10-2 (prominent):** the PACK+ 0.5–5 Ω band at ≤ 6.47 W for ≤ 28 min, TCO-bounded. Choose option 1, 2 or 3 in §R.6.
- **Q10-4:** accept the cell−/GND bridge as excluded by layout L10-1.
- **Q10-5:** accept no second cold-charge block in layer B (room ≥ 0 °C).
- **Q10-6:** systematic diversity between TPS3700 and TLV6700 is limited (same TI architecture). Accept, or require a different-vendor layer-B window (search not done).

**Open [E]/[U] items:**
- X-IDM: the AO8810 pulsed rating against the 27 A, ≤ 8 ms peak.
- X-IGSS: the AO8810 IGSS at 3 V (1 µA bound used; spec 10 µA at 8 V).
- The TCO resistance (10 mΩ [U]) and the TCO-to-fault gradient (B-T10).
- Stock: TLV7042 (0 at LCSC/JLC; RS8907XF alternate not datasheet-checked); Schurter F1 (0 at LCSC/JLC; SART alternate's I²t unchecked); BQ25173 thin (55/118).
- A body-diode VSD of 1.0 V at 1 A is used as a conservative bound.

**New bench gates** (each needs Stefan's approval and the lithium review; none is done):
- **B-A1/B-B1:** each window's OV/UV trip and release in circuit, both layers, 3 units, 5/25 °C.
- **B-FM1:** the FMEA fault inserts on a fixture: VDD trace open, Kelvin GND open, node M shorts, override shorts, OUTA/OUTB stuck.
- **B-R2:** restart from 2.25 V (below UV_A, above UV_B trip) and from 2.21 V (below UV_B), CHG permit granted; current ≥ 50 mA.
- **B-T10:** PACK+ 1 Ω and 3 Ω faults with thermocouples at the site, TCO1 and TCO2 (only if Q10-2 option 1 is chosen).
- B-E1 (η ≥ 0.80) stays release-blocking.


## 1. Load, Must and "full"

### 1.1 Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Basis |
|---|---|---|
| ACT at VBUCK (REST awake without the 2 % TX term + FW-TX1 radio 0.4427 W + radar AWAKE) | 1.0977 | [C] contract rev 9 |
| LED driver input at the **265 cd/m² store cap** | **0.564** | [C] (275: 0.586; 300: 0.639; 400: 0.852; 40: 0.085) |
| Converter input at the Must corner (η 0.80, 265 cap) | **0.670** | [C], B-E1 window (§1.4) |

A TX burst adds about 1.15 W at the store for ≤ 10 ms.

**Store backlight cap (finding 5).** While the store supplies the session, firmware caps the backlight at **265 cd/m²**, silently. On line-only power the UX levels are unchanged.

### 1.2 Must at EOL with the BT1 trajectory (finding 5)

> **Round 10:** the method below is unchanged, but the path is now 4 × AO8810 + F1 + TCO1 + copper + TPS22950 (364.8 mΩ at 3.40 V, 399.9 mΩ at V_RES) and the worst start is scanned at 1 s. Current numbers: **265 cd/m² η 0.80 +64.4 s, η 0.85 +149.4 s** (15 °C room), 250 cd/m² +136.5 / +226.7 s, 275 cd/m² η 0.80 +28.5 s ✗ (`store_r10.out.md` §2). The table below is round 9.

EOL = C min × 0.7 and ESR max × 2 [S ELX1491]. The path is R3 + FET pair (both on) + U_P RON + fuse max + copper, 344 mΩ at V_RES.

**BT1 refill (round 9).** BT1 is outside the permits and may refill from its true READY floor (**2.292 V**) to the charger target's upper limit (2.55 V) during a session:
- 19.5 F × (2.55² − 2.292²)/2 / η_BT1 0.85 = 14.33 J at BT1's charger input;
- / η = **17.91 J of cell energy at η 0.80** (16.86 J at η 0.85), with no line credit [C].

It is applied as a **power trajectory**, not a time debit: added cell power 2.55 V × 60 mA / η_BT1 / η (0.225 W at η 0.80) for 80 s, starting at every 30 s step. The **minimum** runtime is scored. The worst start is late in the session, where current and ESR loss are highest. Two admission/transition ramps at 400 cd/m² for 1 s each are added (0.72 J). **One refill per session:** a second READY loss ends the store discharge (FW-5).

**Must with the trajectory (`out.md` §3), EOL, no rise credit; pass = 15 min + 60 s:**

| Store backlight | η | Room °C | min, no refill | **min, trajectory + ramps** | worst start s | margin over 15 min | over +60 s | pass |
|---|---|---|---|---|---|---|---|---|
| 300 cd/m² | 0.80 | 15 | 14.9 | 14.0 | 780 | −58 s | −117.9 s | ✗ |
| 300 cd/m² | 0.85 | 15 | 16.1 | 15.2 | 840 | +13 s | −46.9 s | ✗ |
| 275 cd/m² | 0.80 | 15 | 16.6 | 15.6 | 870 | +36 s | −24.5 s | ✗ |
| 275 cd/m² | 0.85 | 15 | 17.9 | 17.0 | 960 | +119 s | +59.3 s | ✓ |
| **265 cd/m² (cap)** | **0.80** | **15** | 17.3 | **16.3** | 900 | **+75.2 s** | **+15.2 s** | ✓ |
| 265 cd/m² | 0.80 | 25 | 21.2 | 20.3 | 1140 | +317 s | +257.2 s | ✓ |
| **265 cd/m² (cap)** | **0.85** | **15** | 18.7 | **17.7** | 990 | **+161.7 s** | +101.7 s | ✓ |
| 265 cd/m² | 0.85 | 25 | 22.8 | 22.0 | 1260 | +418 s | +358.4 s | ✓ |
| 250 cd/m² | 0.80 | 15 | 18.6 | 17.5 | 990 | +152 s | +91.7 s | ✓ |
| 250 cd/m² | 0.85 | 15 | 20.1 | 19.0 | 1080 | +242 s | +182.0 s | ✓ |

**Smallest fix (finding 5).** 275 cd/m² misses the +60 s line at η 0.80 (+35.5 s). `store_cap()` takes the largest 5 cd/m² step that passes at η 0.80 in both rooms: **265 cd/m²**. No hardware change. More charge-current headroom does not help, because the Must is scored from a full cell.

**FW-5 (store side only).** DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY. A full BT1 recharge is therefore never drawn from the store. That session runs line-only (dimmed, "Saving power") until READY.
### 1.3 "Full" = settled float (STAT polarity; round-9 qualification sources)

Firmware declares "15 min restored" only when all of the following hold:
- **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s; 115 s of charge between the first and the last) rose in total **≤ 3.0 mV**;
- the slowest estimate is **≥ 3.270 V**; and
- BQ25173 **STAT reads a steady LOW** (VOUT > 98 % VREG) over the 1 s before each rest, never blinking.

STAT is open drain: LOW = VOUT > 98 % VREG; HIGH (330 k pull-up) = charging; 1 Hz blink = fault [S SLUSE15]. STAT is necessary but **not credited**: the BQ25173 has no termination current.

The read error on the rise is 2.32 mV one-sided (±1 LSB per channel).

**Qualified (round 9: every bit from a named, fresh source)** means that over the whole interval since the previous reading:
- G_C high on U150 P0.5 and PE2_C high on P0.3 (charge granted), except during the rest itself;
- /PG LOW and STAT read on the ADS1115 (0x49) AIN3/AIN2 at ≥ 4 Hz, no sample older than 1 s;
- NTC_OK high (readback bit);
- no MODE = 1 event, and BT1 READY held;
- G_D low on P0.6 (U_P off).

**Missed-sample rule.** An ADS1115 or U150 read that fails or is stale is **unknown**: it never grants or credits anything, the reading is unqualified, the run resets (N readings needed again) and a diagnostic is raised. A missed rest is rescheduled ≤ 5 s after the blocking event. Every declaration is scored with one missed rest added (+3 × 60 s for full). An inhibited charger therefore cannot produce a "settled" run.

**Why settled implies CV.** A rise of ≤ DV + RES = 5.32 mV over 115 s of charge needs a current ≤ I_settle (19.8 mA at the 15 °C EOL corner). The guaranteed charge current with a BT1 top-off and RX at 10 % is ≥ 103 mA ≥ 2 × I_settle. So a settled reading can only happen in the CV taper, at OCV ≥ float min − settle gap (9.4 mV; settled OCV 3.310 V). The Must is scored from there.

### 1.4 B-E1 (bench gate, release-blocking; one floor η ≥ 0.80)

The TPS63802 VIN pin at the Must corner (15 °C, EOL, 265 cap) sees:
- **VIN:** 3.197 V at the start → 2.606 V at the V_RES stop; burst minimum 2.344 V.
- **Input:** 0.670 W constant, 0.210–0.257 A, plus 0.467 A bursts.
- **Output:** 0.536 W at VOUT 3.00 V (η 0.80).

B-E1 must show **η ≥ 0.80** at VIN 2.34–3.20 V and POUT 0.536–1.511 W (bursts), and again at the 40 cd/m² reserve load. Every η-dependent runtime and recharge row is scored at 0.80; 0.85 is information. If the bench shows η < 0.80, `store_cap()` is re-run with the measured η before release. Datasheet Fig 10-9 is typical only.

### 1.5 Self-heating checks

The cell maximum is the 25 °C room + 12 K = 37 °C. That leaves:
- +11.5 K to the NTC hot-edge minimum (48.53 °C);
- +33 K to Eaton's 70 °C.

The IC's accuracy table covers −20…+60 °C.

## 2. Life and levels

### 2.1 Life (hold H-STORE-LIFE)

`out.md` §4 is a sensitivity, not an assurance. Eaton publishes only the 1000 h endpoint (3.8 V, 70 °C, ΔC ≤ 30 %, ESR ≤ 200 %).

At a 29 °C cell and 3.37 V:

| Case | Life |
|---|---|
| Central | 7.0 y |
| Weak voltage benefit | 4.4 y |
| Floor (no voltage benefit) | 2.0 y |

The hold is tracked by bench and field data (ruling 7717874323).

### 2.2 IC thresholds and firmware levels (F2)

> **Round 10:** the S-82A1ABT rows and UVK are superseded by the layer A/B windows in §R.3. The firmware levels (V_END 2.520 V on the predicted burst minimum, V_RES 2.57 V, FW-LOW, FW-NTC) are unchanged; V_END clears UV_A max by 0.082 V and UV_B max by 0.133 V.

S-82A1ABT-I6T1U [S ABLIC Rev.2.4_00, Tables 2, 4, 6, 13; −20…+60 °C design-guaranteed]. R3 is 33 mΩ ±1.3 %.

| Item | Range | Requirement | Result |
|---|---|---|---|
| Float (BQ25173 VREG) | 3.330–3.411 V | < VCL min | +124 mV |
| VCU (CO off after 0.55–2.0 s) | 3.715–3.777 V | < 3.8 V rated | 23 mV |
| VCL | 3.535–3.657 V | > float max | OK |
| VDL (DO off after 35–128 ms) | 2.340–2.455 V | ≥ 2.2 V; < V_END true min 2.500 V | +140 / +45 mV |
| VDIOV1 (35–128 ms) | 1.107–1.320 A | > normal max 0.858 A (round 9, η 0.80) | +29 % |
| VSHORT (154–560 µs) | 1.197–2.456 A | — | §5 |
| VCIOV | 1.107–1.320 A | > charger max 192 mA | × 5.8 |
| 0 V charge inhibit | 0.7–1.7 V | — | info |

Firmware levels. The sense error is 0.45 % relative plus 7.5 mV absolute (§5.2).

- **V_END** is set at **2.520 V** and evaluated on the **predicted burst minimum**: the steady reading − I_BURST_MAX × (ESR(EOL, NTC T) + path max). The next TX burst is therefore covered before it happens.
  - The true burst-minimum terminal is ≥ 2.5002 V and ≤ 2.539 V.
  - The 210 ms response bounds only the OCV drift (≤ 1 mV), not the dip.
  - The IC never pre-empts firmware (45 mV).
- **V_RES 2.57 V** (stop band 2.551–2.589 V): ≥ 60 s and ≥ 0.779 J of reserve at 40 cd/m², at 25/15/5 °C, EOL.
- **UVK** falls at 2.256–2.368 V (its own TLV3012B on V_B2, round 9) and releases ≤ 2.378 V. That is 122 mV below the lowest legitimate terminal, so it never acts in normal service.
- **FW-LOW:** below 2.2 V OCV, firmware refuses charge (CHG_CMD stopped) and shows the store-service message.
- **FW-NTC:** firmware also stops CHG_CMD outside window B. This is a second block behind the hardware one.

## 3. Charge side: signed bounds by state (F1)

> **Round 10:** the source bounds (≤ 0.434 A at ≥ 3.715 V, ≤ 0.732 A at ≥ 2.2 V) still hold. The overcharge stops are now the BQ25173 CV, then OV_A (pair A CHG off, ≥ 3.564 V) and OV_B (pair B, ≤ 3.744 V); OCV stays < 3.80 V. FET2, Q_OV, BLOCK and Q_EN1–3 are gone: the charge-permit rows below are superseded by §R.8, and the cold/hot block is the NTC window on /CE only (Q10-5).

Sign: + is into the cell. **Source bound.** Every charge source is derived from V_BR:
- U90 TPS2553 from VBUCK, I_OS ≤ 0.459 A;
- BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1].

So even at η = 1, the current into a cell at ≥ VCU min is ≤ VBUCK max × I_OS max / VCU min = **0.434 A**, and into a cell at ≥ 2.2 V it is ≤ **0.732 A** [C]. Both are below the charge-OC minimum (1.107 A). The guaranteed overcharge stop is therefore **VCU** (FET2 off in ≤ 2 s), not the OC trip. Peaks are bounded by the OCV bound + I × ESR (0 °C EOL, 0.443 Ω), without crediting V_PRE.

| State | Path | I into cell, guaranteed | OCV bound | Peak terminal | Independent stops |
|---|---|---|---|---|---|
| Normal | BQ25173 CC/CV | 0…+0.192 A | 3.411 V | 3.411 V | CV; IC VCU; CHG_P → /CE |
| Charger fault (pass short, ISET open) | V_PRE → cell | 0…+0.434 A, ≤ 2 s above VCU | 3.784 V | 3.976 V | IC VCU; Q_OV permit; /CE |
| Depleted (IC in OD; charge OC not monitored [S]) | FET1 body diode | 0…+0.192 A normal / +0.732 A fault | VDL max 2.455 V | 2.779 V | Q_OV permit (CHG_P low below 2.2 V); NTC |
| Reverse, U_P OFF | V_BR → TPS63802 → U_P | 0 | — | — | U_P OFF blocks both directions [S SLVSFJ2B §9.3.4] |
| Reverse, U_P ON (session) | as above, **counted as a source** | 0…+0.434 A | 3.784 V | 3.976 V | IC VCU; firmware ends the session. **RCB and PFM not credited** |
| Power loss | V_BR caps | ≤ +65 µC | — | — | none needed |
| Cold/hot | FET2 held off by Q_OV | 0 (charge) | — | — | NTC window B, hardwired |
| Surge [E]: charger input step | BQ25173 OUT | ≤ +1.1 A for ≤ 100 µs, then latched (OCP) | — | 3.897 V | BQ25173 OCP [S SLUSDY6] |
| Surge [E]: V_PRE capacitor dump at EN | TPS61023 → BQ25173 | ≈ 13 µC | — | ≤ V_PRE | BQ25173 CV |
| [U]: TPS61023 FB open | BQ25173 still regulates | CC | float | VREG | double fault → the source-bound row |

All guaranteed peaks are ≤ 3.976 V < 4.35 V surge, and OCV ≤ 3.784 V < 3.8 V [S ELX1491]. Rev 10 receives these as residuals (V12), not as "blocked".

**Charge permit: series enables, not a wired-AND (round 8 adds Q_EN3, F1).** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever BLOCK is high, and BLOCK has a 100 kΩ pull-up to V_BR (round 9; was 1 MΩ). BLOCK goes low only through **Q_EN1 (gate NTC_OK) in series with (Q_EN2 (gate G_C) ∥ Q_EN3 (gate G_D))**. A permit therefore needs NTC_OK and one grant actively high; high-Z, reset, a missing pull-up or lost 3V3 all read as blocked.

In round 7b FET2 stayed off during a permitted discharge, so the session ran through FET2's body diode. With Q_EN3, FET2 follows CO in a session, and the Must uses the FET-on path. Reverse feed during a session is still stopped by the IC VCU (row above), and the store charger is off in a session (break-before-make, §4).

| Condition | FET2 (charge) |
|---|---|
| In window, charge granted (G_C) | follows IC CO |
| **In window, discharge granted (G_D), round 8** | **on (follows IC CO)**: the Must path, with no body-diode drop |
| Out of window (cold/hot), discharge granted | off: discharge through the FET2 body diode (L-C exception, §7.5); the hardwired cold-charge inhibit is kept |
| Out of window, any grant | off (hardwired) |
| Firmware off / reset / high-Z | off (grant 10 k pull-downs) |
| 3V3 lost, V_BR up | off |
| V_BR lost | follows CO; no charge source exists |
| Q_EN1 or Q_EN2 shorted | the other enable is left; /CE and VCU remain; readback catches Q_EN1 against NTC |
| Q_EN3 shorted | FET2 allowed whenever NTC_OK; /CE (charge off unless granted) and IC VCU remain; latent, so a production test |
| Q_EN3 open | sessions run on the body diode (round-7b behaviour) and end early at the firmware cut-off; safe, seen as a short runtime |
| Q_OV open | follows CO; VCU, VCIOV and /CE remain (TPS61023 EN not credited); firmware sees charge with CHG_P low |
| Q_OV shorted | always off (safe); firmware sees no rise → service |

## 4. Store permits: charge and discharge (round 9: fail-off by topology; findings 1, 2)

> **Superseded in round 10 by §R.8–§R.10** (passive pumps, fail-off ≤ 207 ms, BAT54C WDO clamp, hardware cross-interlock). Kept for the record.

The store owns **CHG_P** and **DISCH_P**. Lead ruling: fail-off **≤ 500 ms at the consumer**, WDO dominant, fresh re-arm and break-before-make at the consumer. Round 8 shared packages between the directions and relied on a NAND on V_BR for /CE, so a single package fault could hold a grant or defeat the interlock. Round 9 builds **each direction from its own packages**, pulls **every consumer to OFF** with a passive part, and gates every consumer with its own direction's PE2_X **in series** with the grant. Full tables: `out.md` §6e.

### 4.1 Circuit (per direction X; C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD; all on V_SYS)

```
 RESET_X: TPS3831G33 (push-pull, valid from V_SYS 0.6 V, VIT− 3.003–3.126 V, td 120–350 ms, MR = V_SYS)
 PE2_X  = RESET_X ∧ WDO_rx                      (own SN74AUP1G08; WDO_rx = TPS3430 WDO, 1 MΩ pull-down: open = asserted)
 HB_X ─10k/10nF C0G─ AUP2G17 ─1k─ 47nF C0G ─ BAT54S pump ─ C_s 470nF C0G ∥ 470k
        TLV3011B (open drain, Hi-Z = idle during POR / low supply), R_h 2.0M, 100k pull-up ─► NP_X (high = idle) ─ AUP1G14 ─► P_X
 Q_PEI (gate PE2_X) holds N_X low; PE2_X low → N_X rises via 1M → Q_SR empties C_s via 1k   (DMN63D8LDW)
 NP_X ─ 100k / 470nF X7R (BAT54 reset) ─ AUP2G17 ─► DD_X (high = X idle ≥ t_dead)
 AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, CLR = PE2_X ∧ NP_Y (own AUP1G08)
 G_X = Q_X ∧ P_X ∧ PE2_X (SN74AUP1G11), 10k pull-down

 Consumers (each pulled to OFF):
 /CE  ── 4.7k ── V_PRE           low only via Q_CE1 (G_C) in series with Q_CE2 (PE2_C); gates 100k to GND
                                 interlock: Q_IL1 (G_D) clamps Q_CE1 gate; Q_IL2 (P_D) clamps Q_CE2 gate
                                 packages: A = {Q_CE1, Q_IL1}, B = {Q_CE2, Q_IL2} (DMN63D8LDW)
 BLOCK ── 100k ── V_BR           low only via Q_EN1 (NTC_OK) in series with (Q_EN2 (G_C) ∥ Q_EN3 (G_D)) → Q_OV → FET2
 G_D  ── 10k ── GND              = U_P TPS22950 ON and TPS63802 EN (G_D already contains PE2_D)
```

### 4.2 Bounds (worst case over tolerances; `out.md` §6e)

| Bound | Value |
|---|---|
| Comparator threshold on V_s, rising / falling | 0.753–0.809 V / 0.719–0.769 V |
| Edges to grant (slow corner) | 8; **t_on max 160 ms** |
| Edges rejected with no bleed (fast corner) | 2 |
| **t_off max** (last edge, stuck, pad released → P_X low) | **268 ms**; T_OFF at the slowest consumer ≤ **269 ms** |
| Longest HB gap with no nuisance drop | 69 ms |
| HB stuck high (C0G insulation) | V_s ≤ 0.17 mV |
| Fast-toggle rejection | > 7.2 kHz never pumps |
| **t_dead** | **21.2–75.3 ms** |
| Slowest consumer turn-off | 1.0 ms [S/E/U; B-PM] |
| **Break-before-make margin** | **20.2 ms** |
| C_s clear after PE2_X falls | 2.34 ms ≪ PE2 low ≥ 120 ms |
| Fresh edges needed after any reset | **≥ 3** |
| /CE with V_SYS collapsed | ≥ 2.49 V (VIH 1.3 V); 3.66 V with the BQ25173 internal pull-down |

### 4.3 Required properties (at the consumer)

| # | Event | Bound |
|---|---|---|
| P1 | HB stuck high/low, pad released, missing | ≤ 269 ms |
| **P2** | **Stale command** (FW-HB2 stops HB and withholds WDI) | **≤ 200 ms + 269 ms = 469 ms ≤ 500 ms**; WDO backstop ≤ 1.84 s |
| P3 | MCU hang | ≤ 269 ms |
| P4 | Toggling > 7.2 kHz | never grants |
| P5 | Slow autonomous toggling (firmware defect) | **residual**, stated; the cell's hardware limits apply |
| P6 | Power-up | PE2_X low until VIT+ + td ≥ 120 ms; C_s held empty; no grant before ≥ 3 fresh edges |
| P7 | Power-down, brownout | ≤ 50 µs [E] + 1 ms |
| **P8** | **WDO assert (dominant)** | PE2_X low → AND input, Q_CE2 series, CLR, C_s cleared: **≤ 1 µs + 1 ms** |
| P8r/P9 | WDO release; brief brownout | **no re-grant without ≥ 3 new edges (hardware)** |
| P10 | Both requested | both latches cleared **and** Q_IL2 (P_D) blocks /CE in hardware |
| P11 | 11 → 10 | no grant until the survivor restarts with the other idle ≥ t_dead |
| **P12** | **Break-before-make** | ≥ **20.2 ms** + the /CE interlock |
| P13/P14 | V_SYS < 0.6 V, or off with V_BR / V_PRE up | /CE ≥ 2.49 V; G_D ≤ 6 mV; FET2 off: **charge and discharge off** |
| P15 | Single stuck output | no single fault defeats both P1 and P8 for the same consumer. Residuals: G_C stuck high → charge until reset/WDO (≤ 1.84 s) or VCU; G_D stuck high → U_P on until the IC limits (B-PM) |

**Honest residuals (not fail-off):**
- **/CE pull-up (4.7 k) open:** /CE floats to the BQ25173 internal pull-down, so the charger is enabled whenever V_PRE is up. Firmware sees STAT while CHG_CMD is idle and asks for service; IC VCU, BST2 and the charger limits remain (B-PM).
- **P5 slow toggling** by a firmware defect.
- **Charger into a PACK+ short** while the charge HB runs (§5.4, V19).

### 4.4 Firmware rules (to firmware via #10)

- **FW-HB0.** Start HB only after reading PE2_C/PE2_D high (U150 P0.3/P0.4).
- **FW-HB1.** HB_X toggled only by direct GPIO writes in the control loop, period 16–20 ms; a late edge is tolerated to 69 ms. No LEDC/RMT/PCNT/MCPWM/timer ISR/ETM/DMA may own GPIO54/55.
- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, only when every store input is fresh (≤ T_stale 200 ms).
- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = 353 ms, then start HB_Y.
- **FW-HB4.** After any reset, brownout or WDO, stop HB ≥ t_off max before restarting (the hardware already needs fresh edges).
- **FW-HB5.** Self-test at each start and every 60 s while active: G_X high (P0.5/P0.6) within 160 ms, and low within t_off on each stop.
- **FW-HB6.** Production: burn DIS_PAD_JTAG; freeze test (#10 BR-P8) with the MCU halted: both grants low.
- **Rests** go through the permit (§6): observe G_C low (≤ 100 ms budget after the scheduled stop), rest 2 s, re-grant 210 ms.

### 4.5 Stub B boundary ports (round 9)

| Port | Dir (stub B) | Domain | Default / fail state |
|---|---|---|---|
| CHG_CMD (GPIO55), DISCH_CMD (GPIO54) | in | 3V3 | 100 k pad pull-down; static = no request |
| WDO_N | in | 3V3 open drain | 1 MΩ pull-down in stub B: open/unpowered = asserted. **TPS3430 VDD and its WDO pull-up (≤ 100 kΩ) on V_SYS (#10)** |
| V_SYS, GND | power | 3V3 | monitored by the two TPS3831G33; < 3.126 V max = clear |
| V_PRE | power | V_PRE | /CE 4.7 k pull-up; TPS61023 EN = VBR_OK (#8 timing) |
| V_BR | power | V_BR | BLOCK 100 k pull-up |
| NTC_OK | in | 3V3 | low = no charge (Q_EN1) |
| CE_N | out | V_PRE, open drain | high unless G_C ∧ PE2_C ∧ ¬G_D ∧ ¬P_D |
| BLOCK chain gates | out | cell | FET2 blocked unless a grant and NTC_OK |
| G_D (CONV_EN / DISCH_P) | out | 3V3 | low (10 k) |
| PE2_C, PE2_D, G_C, G_D readback | out | 3V3 | 10 k series into U150 P0.3–P0.6 |
| STAT, /PG, PACK+, I_PACK | out | 3V3 | ADS1115 (0x49) AIN2, AIN3, AIN0 (1 M/1 M), AIN1 (10 k/100 nF); diagnostic, not credited |

**Acceptance (B-PM, scope at each consumer pin):** WDO asserted during a charge and during a discharge with HB running; WDO_N open; WDO release with HB running (no re-grant before ≥ 3 new edges); V_SYS forced to 0, 0.5, 0.8 and 2.9 V with V_PRE/V_BR up (/CE high, G_D < 0.35 V); each permit FET lifted in turn (P15). Pass: every P1–P15 bound at the pins.

### 4.6 #10 rev 7 alignment; BT1 outside the permits (finding 7 wording)

| #10 item | Store answer |
|---|---|
| T_OFF (BR-P1/P7/P9) | ≤ 269 ms; with staleness ≤ 469 ms ≤ 500 ms |
| BR-P7: I²C stall > 5 s → withdraw | the cell stays inside bus-free hardware limits (IC, BST2, UVK, LOT, NTC window, U_P ILIM, fuse); FW-HB2 withdraws in ≤ 0.47 s |
| BR-P9: unknown ID → withdraw | ≤ 50 ms + 269 ms = 319 ms |
| BR-P8: freeze test | FW-HB6 |
| BR-P6: per-rail safe state | V_SYS < 0.6 V: P13; 0.6 V–VIT−: PE2_X low; MCU in reset/ROM/download: P1; V_SYS off, V_PRE/V_BR up: P14; V_BR off: no charge source |
| TPS61023 EN | = VBR_OK; **not credited** as a charge block |

**BT1.** BT1 is outside the store permits; CHG_INH defaults to charge-allowed; B-I1 and the reset inhibit stay withdrawn. Kept on the store side: **BT1-first**, no store charging until BT1 READY + 2 s.
- **Epoch:** a store charge epoch starts at the first G_C grant after BT1 READY and ends when CHG_CMD stops.
- **READY loss:** firmware stops CHG_CMD at once; the grant falls ≤ 269 ms. So **BT1 and the store can both charge for ≤ T_OFF 269 ms** after a READY loss. The round-8 "never at once" is withdrawn. This line-side transient goes to #8 (V18); the store's own margins include it.

**DISCH OR: not needed for the line budget (dropped).** The binding limit is 3.25 VA sliding 200 ms from 1 s; the #8 recheck with BT1 charging from reset gives E2 = 3.022 VA ≤ 3.25 VA [C]. A store discharge adds no line draw.

**First second and fault limits (finding 7).** The limits are **16 VA in the first second (normal)** and **17 VA under a fault**. Rev 9's 16.94 VA and 5.085 VA are historical baselines, not the current limits. Store side: **zero BT1 modelling delta** in the first second (REST_MAX already includes HOLDCHG; the store charger and U_P are off until a fresh re-arm).

**Low-line (boot state only).** With BT1 charging from reset, the E2 valley is **16.22 V at 17.5 VAC / 4 Ω**, below V_LL min 16.33 V. This goes to **#8**, with the V_PRE timing (TPS61023 EN = VBR_OK).

## 5. Protection architecture and fault behaviour (findings 2–4)

> **Superseded in round 10 by §R.2–§R.7** (two layers, FMEA, PACK+ fault grid). §5.5 (L-I fused bypass → #10) and §5.6 construction rules still apply, reading "the cell−/M island" for "the cell−/R3 island" and dropping the BST2/LOT/R_B elements from C-6; L-T is withdrawn; L10-1/L10-2 are added (§R.12). Kept for the record.

### 5.1 Block diagram (round 9)

```
 V_BR ─[TPS61023, EN = VBR_OK (not credited)]─ V_PRE 3.678–3.921 V ─[BQ25173, ISET 1.74 k → 154/172/192 mA;
        /CE: 4.7k to V_PRE, low only via Q_CE1(G_C) + Q_CE2(PE2_C); interlock Q_IL1(G_D), Q_IL2(P_D)]─┐ OUT
  cell+ ─F1 Schurter UMT 250 T 1.6 A─── PACK+ ─── U_P TPS22950CDDCR (ON = G_D; RILIM 825 Ω, ILIM 1.09–1.81 A)
    │ (≤ 5 mm, on the + pad)             │        ─── TPS63802 VIN (EN = G_D) ─── V_BR
    │                                    └─ 1 M / 1 M → ADS1115 AIN0 (PACK+, diagnostic, not credited)
    ├─ CELL+_S Kelvin (ADC −0.25…+4.50 V)
    ├─ R_B1 1 k ─ C_B1 22 µF = V_B1   (BST2, LOT-S, U_A, hold, T1 pull-up)
    ├─ R_B2 1 k ─ C_B2 22 µF = V_B2   (UVK, LOT-I, IDLE_SEL/BYP, T2 pull-up)
 HSH1840-3R8857-R      NTC B57861S0103F040 on the can → TLV7042 window B → NTC_OK
    │
  cell− ─┬─ CELL−_S Kelvin (ADC CH11, fail-safe input)
   S-82A1ABT-I6T1U (VDD R1/C1 from cell+; VSS/VINI Kelvin at R3; VM via R2 from EB−)
   R3 33 mΩ (WSL2512R0330FEA)            ← cell−/R3 island (C-3)
   FET1 (DO via R_DO 2.2 k; Q_K1/Q_K2 override) ── CSD83325L ── FET2 (CO via R_G 100 k; Q_OV override) ── EB− = GND

   Kill chain (cell domain): every comparator "OK = high", each drives one series FET (DMG1012T, 10 M pull-down)
     S ─ Q_H (hold) ─ Q_BST2 ─ Q_UVK ─ Q_LOTS ─ Q_LOTI (∥ Q_BY) ─ VSS
     BST2  = TLV3012B on R3 (V_B1)                 UVK   = TLV3012B on the terminal (V_B2, own REF)
     LOT-S = TLV7031 (V_B1): LPV821 ×101 on R3 vs session tap     LOT-I = TLV7031 (V_B2) vs idle tap
     T1 (1 M to V_B1) ─┐ BAT54C ─ S         T1 → Q_K1 ─┐
     T2 (1 M to V_B2) ─┘                    T2 → Q_K2 ─┴─► FET1 gate to VSS (each alone)
     Hold: AUP1G74 + TLV3012B + R_H 1 M / C_H 10 µF (V_B1); G1 falling edge clears Q → Q_H off for tw, then retry
   Charge permit: Q_OV holds FET2 off unless Q_EN1 (NTC_OK) and (Q_EN2 (G_C) ∥ Q_EN3 (G_D)); BLOCK 100 k to V_BR
```

The gate pull-downs mean a dead IC leaves both FETs off. Q_K1/Q_K2 can only turn FET1 off.

### 5.2 Sensing, observability, U_P VIN floor, PACK+ (finding 4)

- **ADC.** CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V, offset dividers referenced to the ADS7953 REF (1.16 mV/LSB). Error: relative 0.45 %, absolute 7.5 mV. Cell voltage = CELL+_S − CELL−_S, correct with either FET open.
- **CELL−_S is a fail-safe input, not a classifier.** Any reading outside the normal band → U_P OFF, CHG_CMD and DISCH_CMD stopped at once; diagnosis uses rest readings only.
- **Observability.** Scan ≥ 100 Hz in every state. Every kill-chain trip holds FET1 off ≥ tw min 2.20 s, which is ≥ 220 samples, so every trip is seen.
- **Latch policy.** A trip with U_P OFF (pack-region signature) → NVS latch at once. A trip with U_P ON → one retry after a confirming rest and V5, then latch. Read at boot before any enable; a failed NVS write → RAM latch for that boot. **Limit:** the latch stops only firmware re-enables; the hardware retries every tw (§5.4).

**U_P minimum VIN.** U_P (TPS22950) has no UVLO; VIN min 1.8 V [S]. Floor = UVK fall min **2.256 V** − I × 284 mΩ (fuse max + R3 max + FET pair + copper) [C]:

| Current | VIN floor | vs 1.8 V | Duration |
|---|---|---|---|
| ILIM max 1.81 A | 1.741 V | ✗ (not credited) | ≤ tDIOV1 max 128 ms (the IC opens first) |
| VDIOV1 max current 1.32 A | 1.881 V | ✓ | sustained |
| Normal max 0.86 A | 2.012 V | ✓ | sustained |

**Transient floor.** The lowest legitimate burst minimum is V_WORK 2.500 V, against the UVK release max of **2.378 V**: 122 mV. **E-8** (bench): dip the terminal to 1.741 V for the UVK response and confirm U_P stays on, or turns off and **recovers** on the next G_D grant with no latch-up. A fail is a hold on U_P, not a protection gap.

**Excursion with firmware failed** (`out.md` §6b): at 5 °C and 0 °C EOL, at normal max, OC max or ILIM max, UVK trips in 178–531 µs and FET1 opens for ≥ 2.20 s; the cell returns to its OCV.

**PACK+ observation (finding 4, ruling).** PACK+ → 1 MΩ / 1 MΩ → **ADS1115 (0x49) AIN0**; I_PACK on AIN1, STAT on AIN2, /PG on AIN3. Firmware compares PACK+ with CELL+_S − I·R_path. Diagnostic only, **not credited** in any bound.

### 5.3 Kill chain: fail to TRIP, timing, hold-off (findings 2, 3)

**Series chain (ruling 3).** Two reservoirs from cell+ Kelvin (V_B1, V_B2; 1 kΩ / 22 µF each). Each comparator is "OK = high" (push-pull) and drives one series N-FET. Trip nodes T1 (1.00 MΩ to V_B1) and T2 (1.00 MΩ to V_B2) join S through a BAT54C; T1 drives Q_K1, T2 drives Q_K2, and either alone pulls FET1's gate to VSS against DO through R_DO 2.2 kΩ. Chain closed: T ≤ 0.25 V < Q_K VGS(th) min 0.5 V. **Any** chain FET off lets T1 and T2 rise.

**Supply loss trips.** The TLV3012B output is LOW during tON and below its 1.65–1.8 V supply range [S SBOS300C §9.4.5]; the TLV7031 output is ≤ its own supply.
- V_B1 lost (R_B1 open, C_B1 short, a package short) → BST2 low → Q_BST2 off → T2 (on V_B2) rises → **Q_K2 kills**.
- V_B2 lost → UVK low → Q_UVK off → T1 rises → **Q_K1 kills**.

There is no diode-OR node that one short can hold low. D_Q, U_T and the TLV7034 are removed.

**Timing (no VOH assumption).** Comparator falls → chain FET off (≤ 1 µs [E]) → T rises through 1.00 MΩ into C_T ≤ 100 pF [E] from 0.25 V to **1.8 V, the VGS where DMG1012T RDS(on) ≤ 0.7 Ω is specified** → FET1 gate discharged (≤ 1 µs [E]). **chain_t = 142 µs** at the lowest reservoir (2.315 V), 70 µs at 3.4 V [C]. This slower chain is carried into every response and the fuse I²t.

**DO contention.** DO sources ≤ 0.81 mA into R_DO; Q_K VDS ≤ 0.56 mV ≪ FET1 VGS(th) min 0.7 V. FET1 is held off by a FET that is specified on.

**Hold-off (retry timer, tolerance worst case).** AUP1G74 on V_B1. Any falling edge on FET1's gate (Q_K, or the IC's own DO) clears Q through 1 nF / 100 k → Q_H off → chain open → FET1 held off. Q̄ charges C_H 10 µF through R_H 1.00 MΩ; the hold TLV3012B clocks the flip-flop at REF → retry.
- **tw = 2.20–10.09 s** over R ±1 %, C_H −10 %/−15 %/−25 % (tolerance, temperature, DC bias) to +15.5 %, Q̄ level, REF ± VOS ± hysteresis, and C_H insulation [C/S/E].
- Edge capture: the CLR edge reaches ≥ 2.31 V against 1.61 V needed [C/E; EL-2, B-S3].
- Q stuck 0 → permanent hold (safe, visible). Q stuck 1 → no hold-off: hiccup at chain speed (latent; B-S3; IC and fuse remain).

**Reservoirs.** τ 22 ms; draw ≤ 25 µA each → V_B ≥ 2.315 V during any hold; a ≤ 200 µs fault pulse costs ≤ 21 mV. A collapse long enough to drain a reservoir is itself a trip.

**Remaining latent single point (stated).** A PCB short from **node S to VSS** holds T1 and T2 low and masks every comparator. (A T1 or T2 short masks one side only.) Mitigation: layout rule **L-T** for #10 (S, T1, T2 on an inner keep-out with no VSS copper within 0.5 mm, guarded to V_B, conformal-coat exclusion noted) and production test **B-S1** (each comparator forced through its input, FET1-off observed). The IC (VSHORT/VDIOV1/VDL) and the fuse remain independent.

**Sweep.** A pack-region fault R_f (0–5 Ω) from PACK+ to GND, at each cell state and V0 (float max, V_END, VDL max), with least-favourable values. Outcomes B (BST2), U (UVK), S (IC VSHORT), O (IC VDIOV1), L/Li (LOT), R (residual); table in `out.md` §6c. Every bolted and low-resistance point is B or U; the longest B or U response is **607 µs**. **No residual on the 0–5 Ω grid in either mode.**

**Nuisance immunity:**

| Check | Margin |
|---|---|
| BST2 vs U_P limit (ILIM max × R3 max, 60.6 mV) | 12.1 mV |
| BST2 vs U_P turn-on inrush (39.6 mV) | 33.0 mV |
| BST2 vs a limit overshoot faster than tLIM | **[U]** → B-S2/EL-2 |
| UVK vs the lowest legitimate terminal (2.500 V) | 122 mV (release ≤ 2.378 V) |

**FMEA** (29 rows, `out.md` §6c-L): every reservoir loss, chain-FET open, BAT54C open, Q_K short, R_DO open/short and hold-stuck-low row is **safe** (FET1 held off, visible). Latent rows (chain-FET short, one Q_K open, T1 or T2 short, hold stuck high, LOT no-trip, Q_BY short) each leave the other channels, the IC and the fuse; production tests B-S1, B-S3 and B-L1 cover them. The S-to-VSS short is the only single latent fault that masks every comparator (L-T).

**Proof obligations:** EL-2 (SPICE of comparator → chain → T → Q_K → FET1, and the hold, at 1.8 and 3.4 V, low overdrive); TI-5 (tPD at 20–100 mV overdrive); TI-2 (CSD83325L ISM pulse width); B-S1; B-S2; B-S3; X-ESR.

### 5.3b LOT: low-trip channel on R3 (round 9: two TLV7031, Q_BY bypass)

The lead did not accept round 7's 1.5–5 Ω residual. LOT compares the filtered current against k × the cell voltage, which is a **resistance threshold** at any charge level (the load is constant power; a fault is a resistor). Charge current has the opposite sign, so LOT is discharge-only. The 0.1 % string, the full tolerance stack and the 5 % detection overdrive are unchanged from round 8. Numbers: `out.md` §6c-L.

**Round 9 changes (ruling 2).**
- **LOT-S and LOT-I are two TLV7031** on different reservoirs (V_B1, V_B2), and each drives its own series chain FET. No package or node is shared with UVK or BST2.
- The idle channel is no longer gated by logic. During a permitted session, **Q_BY** is switched on across Q_LOTI, so a LOT-I trip cannot open the chain. Drive: G_D → Q_INV pulls IDLE_SEL low → Q_INV2 off → BYP rises through 10 MΩ → Q_BY on (≤ 1.64 ms after the grant).
- **R_G2 470 k** (was 220 k): IDLE_SEL re-arms **0.74–18.22 s** after G_D falls, so the end-of-session decay (≤ 0.35 s) is done ×2.1 before the idle threshold returns.
- Fail-safe: G_D low, missing or V_SYS off → IDLE_SEL high → Q_BY off → **LOT-I armed** (the most sensitive).

**Thresholds** (fault current that trips; earliest = false-trip side, latest = detection side) [C]:

| Terminal | Session earliest–latest | Session R_th | Idle earliest–latest | Idle R_th | Worst normal filtered I |
|---|---|---|---|---|---|
| 2.256 V | 0.367–0.408 A | 5.52 Ω | 19.5–31.1 mA | 72 Ω | below the normal domain |
| 2.500 V | 0.407–0.452 A | 5.53 Ω | 21.9–33.7 mA | 74 Ω | below the normal domain |
| 2.800 V | 0.456–0.505 A | 5.54 Ω | 24.9–37.0 mA | 76 Ω | 0.322 A |
| 3.100 V | 0.505–0.559 A | 5.55 Ω | 27.8–40.2 mA | 77 Ω | 0.289 A |
| 3.411 V | 0.556–0.614 A | 5.55 Ω | 30.9–43.5 mA | 78 Ω | 0.262 A |

**False-trip analysis [C]:**

| Case | Margin |
|---|---|
| Session, steady + TX bursts through τ_D min and the IN− dip through τ_V min; 0/5/15/25 °C, new and EOL, η 0.80, 265 cap. Worst 0.356 A at 2.543 V against 0.413 A | **×1.159** (≥ ×1.15) |
| Session start, idle channel (armed ≤ 1.64 ms after the grant; filtered current ≤ 10.2 mA) | ×2.19 |
| Session start, session channel | ×1.17 |
| Session end: decay ≤ 0.35 s; re-arm ≥ 0.74 s | **×2.1 in time** |
| Charge → discharge switch | EL-6 [U] |
| Idle: 56 µA against 19.5 mA | ×352 |
| Firmware defects (continuous TX, backlight above the cap) | may trip → store off (safe direction) |

**Coverage and hold-off.** Edges: session ≥ 5.26 Ω, idle ≥ 73 Ω. Onset → FET1 off ≤ **304 ms** over every former-residual grid point (idle alone ≤ 11 ms), then held off tw ≥ 2.20 s. Duty ≤ 12.1 %; fault-site average ≤ 0.245 W in a session and ≤ 0.0106 W idle (peak 3.43 W at 1.5 Ω for ≤ 11–304 ms per retry), against round 7's 3.43 W continuous.

**Remaining bands (stated):**

| Band | When | Bound | Ends |
|---|---|---|---|
| R_f > 73 Ω | any | ≤ 0.149 W | cell discharge to VDL; firmware latch |
| 5.26 Ω < R_f ≤ 73 Ω | **only while DISCH_P is granted** | ≤ 2.10 W at the session edge, falling as 1/R_f; energy ≤ 2.7 kJ (one session) | DISCH_P falls (V_END, session end, or fail-off ≤ 500 ms) → idle threshold after ≤ 18 s → trip ≤ 304 ms |
| Fault masked by the store charger feeding PACK+ | any | charger ≤ 192 mA | charge permit; V19 |

**FW-LOT (not credited):** in a session, cell current > 1.3 × expected P/V for > 1 s → end the session, NVS-latch, report.

**Standing drain.** LOT front end ≤ **5.04 µA** idle (typ 2.23); the whole round-9 protection block ≤ **31.2 µA** max (typ 24.5). V8 (cell-side board draw) ≤ **46.5 µA**. U_T's 20 µA is gone.

**Proof obligations:** EL-6 (SPICE with TI LPV821 + TLV7031 models: start/end transients, TX bursts at 2.5 and 3.41 V, Q_BY timing); B-L1 (1.5–100 Ω faults, both modes, EOL-equivalent, cold); B-L2 (a 265 cd/m² session, forced TX and a BT1 top-off at 2.5 V, no trip over 30 min).

**Stock:** TLV7031DBVR 6,417 authorised (Digi-Key 6,343) [S, store_prices.json]. LPV821DBVR thin (Mouser 4, TME 1,182): **H-LOT-SRC**.

### 5.4 Retry stress and the PACK+ short (findings 3, 4)

Persistent pack-region short, hardware retrying every tw min (`out.md` §6c):

| Item | Value | Limit |
|---|---|---|
| Peak current (ESR min 0.5 × DC max [E]) | 31.9 A | FET ISM 52 A [S] (TI-2) |
| Interrupt bound without an ESR assumption | 116 A | fuse breaking 200 A [S] |
| Longest covered response (B or U) | 607 µs | tw min 2205 ms |
| Duty | ≤ 2.8e-4 | — |
| Fuse I²t per pulse | 0.121 A²s | 1.30 A²s (22 % of 5.89, repetitive derating [E]) |
| Fuse RMS | 0.235 A | In 1.6 A |
| FET pair average | ≤ 1.64 mW | — |
| Cell drain in hiccup | **2.75 mA** (pulses 1.91 + DO contention 0.81 + R_H 0.004 + standing 0.031) | — |
| End state | ≈ 73 h to VDL → IC power-down; no further edges without a load path | — |

**The charger into a PACK+ short (Q-10A ruling).**
- A hung MCU stops HB, so the charge grant falls ≤ 269 ms (P3). **Closed by the permit.**
- A firmware defect that keeps the charge HB running (P5): ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = V3. The firmware PACK+ stop is **not credited**. **Residual → rev 10 (V19).**
- BQ25173 pass shorted: ≤ I_OS max 0.459 A until U90 OS / firmware (rev-9 bound).

### 5.5 L-I: fused bypass (accepted) → #10 requirements

- **L-I-1:** phase-2 DRC net classes for unfused cell+ and the cell−/R3 island, with custom clearance rules for C-2/C-3/C-6, checked in CI.
- **L-I-2:** a pack-region short trigger fixture (B-S1).
- **L-I-3:** heat-shrink sleeving on the + tab and Kapton under the can, inspected at assembly.
- **L-I-4:** B-F2, fuse total clearing and containment on the fused bypass at 0 °C EOL-equivalent.

**Pre-fuse cell+ shorts get no fuse credit.** They are controlled only by C-1, C-2 and L-I-3. No generic ≤ 120 s clearing figure is claimed.

### 5.6 Construction rules [E] (unchanged except C-6)

- **C-1:** fuse on the + pad, ≤ 5 mm of copper.
- **C-2:** 1 mm around unfused cell+ on every face, with no vias.
- **C-3:** a cell−/R3/FET1-source island ≤ 10 × 10 mm, with a 1 mm keepout from PACK+; VSS/VINI Kelvin.
- **C-4:** leads clinched; no test points on unfused copper.
- **C-5:** conformal coat on the island.
- **C-6:** only ≥ 1 kΩ series elements (R_B1/R_B2 1 k, the BST2 input 1 k, the UVK divider, the LOT string) may bridge PACK+ or cell+ to the island; capacitors on PACK+ are series pairs.
- **C-7:** a post-fuse strip ≥ 2 mm wide, with Kapton under the can.

## 6. Charger (finding 6)

> **Round 10:** charge path 320.3 mΩ (4 FETs + F1 + TCO1 + TCO2 + copper); float headroom 0.268 V ≥ VSLEEP 0.255 V. Restart is §R.5 (layer-A override, one body diode on layer B, ≥ 56 mA). Rest protocol: step (3) observes the consumer off through the **/CE readback bit** (T_OBS = 207 ms + 10 ms = 217 ms); step (6) T_REGRANT = 7 edges × 12.5 ms + 50 ms = **138 ms**; duty 57.65/60. The text below is round 9.

V_BR → TPS61023 (V_PRE 3.678–3.921 V; EN = VBR_OK) → BQ25173 → fuse → cell+, returning through FET2/FET1/R3. /CE is the round-9 permit consumer (§4). Path 256 mΩ; headroom at float 0.268 V ≥ 0.255 V.

- **Overdischarge restart** through the FET1 body diode: headroom 0.423 V ≥ dropout 0.278 V; ≤ 153 mW in the diode until VDL.
- **R_ISET 1.74 kΩ → 154/172/192 mA.** The branch asks **0.2697 A** at V_BR 3.30 V, including the /CE pull-up (0.84 mA from V_PRE while charging); the V_BR loop limits it (EL-1).
- **Rest protocol (finding 6).** (1) Sample STAT on AIN2 (steady LOW over the last 1 s for a "full" candidate). (2) Stop CHG_CMD. (3) **Observe the consumer off:** G_C low on U150 P0.5 (≤ t_off 268 ms after the last edge; charge continues meanwhile and is modelled as charging) plus one I²C read, budget T_OBS 100 ms. If G_C is not seen low within 368 ms, the rest is unqualified and a diagnostic is raised. (4) Rest 2 s. (5) Read CELL±. (6) Restart CHG_CMD: ≥ 8 fresh edges (≤ t_on 160 ms) + consumer restart 50 ms [E/U] = **T_REGRANT 210 ms**.
- **Charge duty 57.69/60** (2.1 s off per 60 s interval plus 210 ms after it), integrated exactly. The restart also satisfies FW-HB4.

**H-STORE-ISET:** the fixed R_ISET is reviewed before production against EL-1 and the bench.

## 7. Recharge (findings 6, 7)

### 7.1 Firmware rules

- Every declaration happens only at a rest reading, where est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.
- **V5** is declared when the slowest estimate is ≥ V5_fw (the lower of the fixed table, max over EOL and new-max, and the in-situ C estimate − 10 %).
- **FW-4 split:** D_pre = 2 % urgent-RX allowance below V5; 10 % from V5 to full; free after full.
- **Missed rest:** rescheduled ≤ 5 s after the blocking event; it resets the settled run; every declaration is scored with one missed rest added and the 2 s handoff.
- **Wakes** start a new session.

### 7.2 BT1 first and READY

**BT1 READY, worst case:** 19.5 F (15 F + 30 %) × 2.420 V / 40 mA = 1179.7 s + HU14 admission 2.3 s + one HU cadence 10 s = **1192 s (19.87 min)** [C/S].

**Handshake:** HU READY (HU3) → wait 2 s → start CHG_CMD.

**READY lost** (MODE = 1 or HU13 expiry) → CHG_CMD stopped at once; store /CE goes high ≤ T_OFF 269 ms, so BT1 and the store may overlap for ≤ 269 ms (→ #8). BT1 has priority and the (c) clock pauses. Re-entry from the 2.292 V READY floor (to 2.420 V, plus dwell and cadence) takes **≤ 75 s** per event [C].

**One READY loss during (c)** leaves (c) at **+43 s**, below the 60 s line. So a READY loss is treated as a **wake-class event that restarts (c)**, as in round 7. This is recorded as a rev-10 assumption, not a pass.

**Reset:** the store charger is off until a fresh CHG_CMD re-arm (§4, P6), and BT1 charges by default.

### 7.3 Targets and margins

`out.md` §5c covers 15 and 25 °C rooms, cell = room and room + 2 K, EOL and new-max, window B, the FW-4 split, and BT1 full or empty ((c) counted from READY). Scoring adds one missed rest and the 2 s handoff.

| Cadence | (a) ≤ 12 min, worst margin | (b) ≤ 60 min | (c) ≤ 45 min from READY | Pass ≥ 60 s |
|---|---|---|---|---|
| **60 s** (round 9) | **+298 s** (scored 7.0 min) | **+598 s** (50.0 min) | **+118 s** (43.0 min, 15 °C new-max) | ✓ |
| 60 s, one READY loss during (c) | — | — | +43 s | ✗ → wake-class restart (§7.2) |

The worst session-end OCV is 2.864 V (15 °C, EOL). The 210 ms re-grant and the 100 ms observation are in the duty.

**Double-empty start:** BT1 READY ≤ 19.87 min, then (c) ≤ 43.0 min, so store V5 ≤ **62.9 min** from the start (info). HVAC control is ready at BT1 READY. Until store V5, a wake runs line-only (dimmed, "Saving power").

### 7.4 Guaranteed charge current (dark, 1.232 W; `out.md` §5)

| State | I_CHG min |
|---|---|
| DK, contract | 154 mA |
| DK with BT1 top-off | 119 mA |
| RX 20 % with BT1 top-off | 95 mA |

### 7.5 Option B at 5 °C (L-C exception) and the no-charge floor

> **Round 10:** the NTC window now acts on BQ25173 /CE only; it no longer holds a charge FET off, so a cold session runs with both pairs on, not through a body diode. The 8.3 min body-diode case below therefore no longer arises; the steady-5 °C-cell runtime was not re-run this round [E], so the L-C exception stays recorded until it is (EL-7). The window edges (3.01 °C off, 5.57 °C on) and the 26.0 min cut-off → 5 min at a 5 °C room + 2 K are unchanged (`store_r10.out.md` §3).

- **Window B** (E-3 taken conservatively as can ≥ 0 °C, + 1 K offset + 2 K lag): the nominal cold edge is 4.3 °C.
  - Charge is **guaranteed blocked below 3.01 °C** (lowest falling edge over all tolerances).
  - Charge is **guaranteed allowed above 5.57 °C** (highest rising edge).
  - Between those two, it depends on the unit and the direction.
- In a steady 5 °C room, charging needs ≥ 0.57 K of powered rise (an estimate until TH2).
- With no rise, the Should is met on carried-over charge: **14.2 min** with CO on (in window, FET pair on; 265 cap, before the BT1 debit).
- With CO held off (a steady 5 °C cell below its edge), discharge runs through FET2's body diode: **8.3 min**. This is the **L-C exception**, a Should-tier miss accepted pending TH2; it is not a pass. Q_EN3 does not change it: the NTC override holds FET2 off out of window by design.
- At 0 °C the figures are 11.8 / 6.3 min (info).
- **Q-L1 (ruled, round 7):** the floor stays at 3.01 °C guaranteed-off and 5.57 °C guaranteed-on.

### 7.6 Unpowered storage: install-by is conditional (finding 8)

> **Round 10 (§R.13):** board standing draw 55.6 µA, total 125.6 µA with the 70 µA cell bound. Endpoint is UV_A max 2.418 V (layer A), **22.6 days** from 2.90 V; ≥ 31.4 days to 2.20 V. **Install-by stays 21 days**, with the same conditions except the board term (55.6 µA). The table below is round 9.

**Conditions (all must hold):**
- stored at 0–25 °C;
- shipped at 2.95 ± 0.05 V (worst 2.90 V);
- a new cell (C ≥ 680 F × 0.75 at 0 °C = 510 F);
- cell leakage ≤ 70 µA (the 72 h value used as a bound [S]);
- board ≤ **46.5 µA** max (V8; includes the round-9 protection block, 31.2 µA: 3 × TLV3012B, 2 × TLV7031, dividers, R_T1/R_T2, gate pull-downs, AUP1G74, Q_K IDSS and the LOT front end). Typical board 29.7 µA [E].

Endpoints: **VDL max 2.455 V, the earliest the IC can power down** (the first charge then needs the automatic body-diode restart), and 2.2 V (FW-LOW: refuse charge → service).

| Start | Case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max | 116.5 | **22.5** | 35.5 |
| 2.90 V | board typical | 99.7 | 26.4 | 41.5 |
| 2.95 V | max | 116.5 | 25.1 | 38.0 |
| 2.95 V | board typical | 99.7 | 29.3 | 44.4 |

**Install-by: 21 days (stated, conditional on all of the above)**; the calculated worst case is 22.5 days to the earliest IC power-down. To 2.2 V it is 35 days; below 2.2 V firmware refuses charge and asks for service. The round-6b 43 days is withdrawn. Shipping class is H-SHIP-UN3508 (unchanged).

## 8. Vent, gas path and layout rules (H-STORE-VENT, bench-verify)

**Ruling 7717874323 (F8): no supplier-answer dependency.** The vent design must tolerate a vent at **either** end, and the vent location is inspected on the first samples before the enclosure is printed.

### 8.1 Design (mechanical #9 7713123966; room-side venting only)

- **−y vent (primary):** vent hood **VH** in AISI 304, 0.3 mm, on plate pins, heat-staked, with no adhesive.
  - End wall at y −31.6…−31.9, x 28–48, z 1.2–23.3; lid at z 23.0–23.3; −x flange at x 27.7–28.0.
  - Outlet on +x with a 1.5 mm lip, ≥ 3 mm from the vent.
- **Gas path:** VH → a channel at x 47.25–52.3 → right-wall slots (four 1.6 mm slots, ≈ 122 mm²; UX accepts V1 ≈ 45 mm² or V3 ≈ 115 mm²). Dam ribs at y −21.5…−20.
- **+y (lead-end) tolerance (new, F8):**
  - no sealed pocket at either end;
  - the lead end gets a free path along the cell to the same channel, with no potting and no foam seal over the lead-end shoulder;
  - the protection block (≈ 6 × 8 mm BST2/UVK plus the permit logic) keeps ≥ 3 mm from the can's lead-end face, and its parts sit beside the cell, not over its axis;
  - the absorber is sized for the **whole can's electrolyte** as a worst case (mechanical MECH-2).
- **Never** into the wall cavity; never at the terminals, the board or the panel.
- **V-0 zone:** plate x 22–52.3, y −42…−16, plus the right wall.

### 8.2 E-M1, slot end at −32.4

A 1.25 mm web remains to the M2.5 hole at (+44.3, −35) (pending MECH-1). Electronics needs an NPTH with a Ø6 copper-free ring. The protection and permit parts sit at the +y lead end and beside the cell, so nothing moves toward the slot end [C; verify at layout]. The NTC pads at (+26.5, −7) are outside zone (b).

### 8.3 E-M2, copper-free zones (layout rules, both faces)

- Zone (a): x 47.75–51.8, y −32.4…−20.
- Zone (b): x 24.0–28.25, y −32.4…−22.

No outer copper or footprints in either zone. Inner GND is allowed only ≥ 0.5 mm from any edge [E]; solder mask is not insulation. L-A is still open.

### 8.4 V-0 parts and NTC gate

- **NTC gap pad:** Bergquist GPVOUS-0.040-01-0816 (540 authorised; $25.57 @1 per sheet). V-0 at 1.0 mm [U].
- **Absorber:** aramid or glass non-woven [U].
- **B-N1:** NTC against a can thermocouple at 5/25/45 °C and during charge. Pass: |ΔT| ≤ 1.0 K and ramp lag ≤ 2.0 K, including an inhibited 5 °C start.

### 8.5 Acceptance conditions (mechanical and UX)

- **Probe access:** a 1.6 mm probe must not reach any live conductor, including VH.
- **Slot variant and area** are on the drawing, with no light leak.
- **V-0** at the actual thickness.
- **First-sample vent inspection** (E-6 replacement).

## 9. Rev 10 VA inputs (owner: the H-VA-FAULT agent)

**Round-10 deltas (these replace the rows of the same number in the table below):**

| # | Round 10 |
|---|---|
| V6 | /CE 4.7 k pull-up to V_PRE (off by default); low only via Q_CE (CHG permit hold) and the NTC window; Q_ILC interlock |
| V7 | always-on 3V3 ≈ **1.6 mW** [E]: NTC 0.93, STAT/PG 0.14, ADS1115 0.017, pumps ≈ 0.26 per active direction |
| V7b | BLOCK removed; /CE 4.7 k 3.89 mW while charging |
| V8 | board standing draw **55.6 µA**; + 11.4 µA (A) / + 10.6 µA (B) after a UV trip |
| V9 | V_RES 2.57, V_END 2.520 (burst-min); **UV_A 2.302–2.418 (release 2.643–2.737), OV_A 3.564–3.686; UV_B 2.253–2.367 (release 2.463–2.552), OV_B 3.620–3.744 V** |
| V10 | TPS63802 EN = DISCH hold (via the pump), not G_D |
| V12 | backfeed: TPS22950 OFF blocks; ON counted as a V_BR source; OV_A / OV_B cut the charge FETs (≤ 3.744 V); RCB/PFM not credited |
| V14 | ADC: CELL+_S, CELL−_S and **M_S** on ADS7953 |
| V15 | readback: **/CE on one U150 bit (100 k)**; ADS1115 0x49 AIN0 PACK+, **AIN1 TPS22950 OUT**, AIN2 STAT, AIN3 /PG |
| V16 | GPIO55/54 software-toggled at 8.3–12.5 ms; **WDO_N pull-down not required**; BAT54C WDO clamp; 0 extra GPIO |
| V17 | **removed** (no kill chain or LOT) |
| V18 | BT1 + store charge overlap after a READY loss **≤ 207 ms** (→ #8) |
| V19 | 16 VA first second (normal), 17 VA fault; charger into a PACK+ short ≤ V3, ≤ 0.75 W, TCO2-bounded; hung MCU drops the grant ≤ 207 ms; **PACK+ 0.5–5 Ω residual ≤ 6.47 W, ≤ 28 min (Q10-2)** |
| V20 | cell-domain parts: TPS3700DDCR, TLV6700DDCR, AO8810 × 2, DMG1013T × 3, DMG1012T × 3, F1 3403.0168, SETfuse B0 × 2, 0.1 % strings, R_fb 3.3 M / 6.2 M, 47 nF C0G × 2, VDD RC × 2, 220 k pull-ups × 6, 1 M × 3, R_SA 22 k |
| V21 | permits: per direction 100 k, 47 nF C0G, BAT54S, 100 nF C0G, 1.5 M, 100 k, 2.2 M; BAT54C; DMG1012T × 3 (Q_ILC, Q_ILD, Q_CE); /CE 4.7 k |

V1–V5, V11, V13 and V17b are unchanged.

Baseline rev 9 @ 0253714 (historical; finding 7): I_OS 360/406/459 mA; first second 16.94 VA; persistent fault 5.085 VA; state D 3.20803 VA. **Current limits: 16 VA first second (normal), 17 VA under a fault.** **Inputs only, no pass/fail claim.** The full table is `out.md` §7; round-9 changes are in bold.

| # | Input | Value |
|---|---|---|
| V1 | V_BR capacitance added | +54 µF nom, +65 µF max |
| V2 | U90 enable extra time (I_OS min/nom/max) | +0.63/+0.56/+0.50 ms |
| V3 | Charger branch, loop active (incl. /CE pull-up) | **0.2697 A** |
| V4 | Charger branch, loop failed | **0.2966 A** |
| V5 | Delta vs the S5 charger | **+132 mA** |
| **V6** | Charger sequencing | /CE off by default (**4.7 k pull-up to V_PRE; low only via Q_CE1 ∧ Q_CE2**); TPS61023 EN = VBR_OK (V_PRE timing → #8); no overlap with WIN or the U90 inrush; V_PRE capacitor ≈ 83 µC per enable [E] |
| **V7** | Always-on 3V3 load | **3.12 mW** (0.946 mA): NTC worst 0.93, grant pull-down 1.09, round-9 permit logic 0.155, NP/dead-time/N_X pull-ups 0.24, Q_CE gate networks 0.20 (charging), Q_INV gate 0.10 (session), pumps 0.07, STAT/PG pull-ups 0.14, ADS1115 0.017 |
| **V7b** | V_BR/V_PRE pull-ups | **4.00 mW max** (BLOCK 100 k 0.11; /CE 4.7 k while charging 3.89) |
| **V8** | Cell-side standing draw | **46.5 µA max**; 33.9 µA after a UV trip |
| **V9** | Store thresholds | V_RES 2.57, V_END 2.520 (burst-min), **UVK 2.256–2.368 (release ≤ 2.378)**, VDL 2.340–2.455 V |
| V10 | TPS63802 behind U_P | unchanged; EN = G_D |
| V11 | Debit per TPS63802 enable | 0.25 mJ + IQ × t_on |
| V12 | Backfeed | U_P OFF blocks; U_P ON counted as a V_BR source ≤ 0.434 A, stopped by VCU; RCB/PFM not credited |
| V13 | U_P RILIM 825 Ω | ILIM 1.09–1.81 A |
| V14 | ADC | CH11 = CELL−_S; ranges as §5.2; ≥ 100 Hz |
| **V15** | Readback | **U150 P0.3 PE2_C, P0.4 PE2_D, P0.5 G_C, P0.6 G_D (10 k series); ADS1115 at 0x49: AIN0 PACK+ (1 M/1 M), AIN1 I_PACK (10 k/100 nF), AIN2 STAT (330 k), AIN3 /PG (100 k)**; 74HC165 withdrawn |
| **V16** | Permit inputs | GPIO55/54 dynamic; WDO_N 1 MΩ pull-down in stub B; **TPS3430 VDD and WDO pull-up (≤ 100 kΩ) on V_SYS (#10)**; 0 extra GPIO |
| **V17** | Kill-chain + LOT draw (cell only) | **≤ 31.2 µA** (typ 24.5; in V8); after a trip, for tw: R_H ≤ 3.8 µA + DO 0.81 mA |
| V17b | V8 replenishment (line, dark) | ≤ 0.561 mW, inside the dark-charge allowance |
| **V18** | BT1 order / interlock | BT1 outside the permits (CHG_INH default allowed); store: no charge until READY + 2 s; READY loss → CHG_CMD stopped, **BT1 + store overlap ≤ 269 ms (→ #8)**; B-I1 and the DISCH OR withdrawn (E2 3.022 VA ≤ 3.25 VA) |
| **V19** | Line, first second, faults | **16 VA first second (normal), 17 VA fault**; rev-9 figures historical; **zero BT1 modelling delta**; low-line (boot state only): **E2 valley 16.22 V at 17.5 VAC / 4 Ω < V_LL min 16.33 V → #8**; V_PRE timing → #8; charger into a PACK+ short ≤ V3 (≤ 0.75 W at the site) while the charge HB runs, **firmware PACK+ stop not credited**; hung MCU drops the grant ≤ 269 ms; pass short ≤ I_OS max |
| **V20** | Cell-domain parts (round 9) | TLV3012BIDBVR ×3 (BST2, UVK, hold), TLV7031DBVR ×2, LPV821DBVR, SN74AUP1G74 (hold), DMG1012T ×9, DMN2041L-7 ×5 (Q_OV, Q_EN1–3, Q_INV), BAT54C, BAT54S + BAT54, R_B1/R_B2 1 k + C_B1/C_B2 22 µF, R_T1/R_T2 1.00 M, R_H 1.00 M + C_H 10 µF, UVK 866 k / 1.00 M 0.1 % + 220 pF, LOT string 1.330 M / 1.560 M / 100 k 0.1 %, gain 1.00 M / 10.0 k, τ_D 100 k + 1.0 µF, IDLE_SEL 470 k + 22 µF + 22 Ω, BYP 10 M. **Removed:** TLV7034, LVC1G123, RB751S40 ×5, AUP1G08 (U_G) |
| **V21** | Permit block | per direction: TPS3831G33, AUP1G08 ×2, AUP2G17, AUP1G14, TLV3011B, AUP1G74, AUP1G11, DMN63D8LDW, BAT54S, BAT54, C0G/X7R; shared: DMN63D8LDW ×2 (/CE packages A, B), WDO_rx 1 M, /CE 4.7 k, BLOCK 100 k. **Removed:** SN74LVC08A, AUP2G08, LVC1G38, TPS3831K33 |

Venting is room-side only (§8). The V-0 and E-M2 zones, L-I-1…4 and **L-T** are layout requirements for #10. **Round 10:** L-T is withdrawn; L10-1, L10-2 and the MLCC rule are added (§R.12).

## 10. Sourcing, holds, questions and bench gates

### 10.1 Sourcing (H-STORE-SRC)

> **Round 10:** the LCSC/JLC snapshot for the round-10 parts is §R.1 (`store_stock.out.md`, 2026-12-14 20:53 Pacific). The S-82A1ABT, CSD83325L, R3, TLV3012B, TLV7031, LPV821 and the round-9 logic rows below are withdrawn, and with them H-LOT-SRC and EL-4. H-STORE-SRC item 2 becomes: **a qualified second source for the TPS3700/TLV6700 windows** (pre-freeze). New stock flags: TLV7042 and Schurter F1 at 0 on LCSC/JLC; BQ25173 thin (55/118).

From `out.md` §8, fetched 2026-12-14 15:05 Pacific; listings, not quotes.

| MPN | Role | Authorised stock | Executable @1 / @10 / @100 |
|---|---|---|---|
| HSH1840-3R8857-R | store | 414 (Mouser 374, TTI 40); MOQ 480 | $26.32 / $17.68 / $17.67 |
| **S-82A1ABT-I6T1U** | protection IC | **87 (Verical only), MOQ 1250** | **none** |
| TPS22950CDDCR | U_P | 19,049 | $0.98 / $0.70 / $0.56 |
| CSD83325L | FET pair | 365,325 | $1.01 / $0.46 / $0.24 |
| WSL2512R0330FEA | R3 | 83,514 | $0.34 |
| 3403.0168.24 / .11 | fuse | 7,192 / 4,766 | $0.74 / $0.74 / $0.49 |
| TLV7042DDFR | NTC window | 18,142 | $1.86 / $1.36 / $1.11 |
| B57861S0103F040 | NTC | 253,741 | $1.40 / $0.92 / $0.76 |
| TPS63802DLAR | store converter | 21,984 | $3.40 / $2.55 / $2.10 |
| TPS61023DRLR | pre-boost | 25,017 | $0.38 / $0.28 / $0.19 |
| BQ25173DSGR | charger | **scraper gap [U]** (TI-3) | — |
| DMN2041L-7 | Q_OV, Q_EN1/2/3, Q_INV | 3,523 | $0.04 |
| TLV7031DBVR | LOT-S, LOT-I (round 9) | 6,417 (Digi-Key 6,343, Arrow 37) | $0.66 / $0.41 / $0.66 |
| LPV821DBVR | LOT amplifier | findchips 2026-12-14: Mouser 4, TME 1,182, Chipstock 14,620; authorised status [U] | $1.22–3.20 [S]; **H-LOT-SRC** |
| TLV3012BIDBVR | BST2, UVK, hold (3 total, round 9) | Mouser 3,019 (manual check 2026-12-14 15:56 PT) | $1.63–$3.35 [S]; split [U] |
| **TLV3011BIDBVR ×2, TPS3831G33DQNR ×2, SN74AUP1G11 ×2**, SN74AUP1G08 ×4, SN74AUP1G74 ×3, SN74AUP2G17 ×4, SN74AUP1G14 ×2, DMN63D8LDW ×4, DMG1012T ×9, BAT54C/BAT54S/BAT54, C0G 470 nF | permit block, kill chain, hold, LOT | **not scraped [U]** (EL-4, pre-freeze hold) | [U] |

**H-STORE-SRC, two pre-freeze requirements (unchanged):**
1. **Cell.** Single source, 414 in stock. A buffer-stock decision (lead) and a qualified second LIC source are needed before a larger build. HS1225 is reserved volume only.
2. **Protection IC.** A qualified fallback is needed before freeze; none is qualified today. Candidates are an ABLIC custom-threshold order (A-3) and a BQ2970x-class OTP part. S-8240ADC is excluded (VCU = 3.8 V).

**H-LOT-SRC (new, pre-freeze, F9).** LPV821DBVR has thin authorised stock. Before freeze, qualify a second zero-drift op-amp (VOS ≤ 10 µV, IQ ≤ 1 µA, 1.7 V supply, rail-to-rail input near VSS) or re-derive the LOT string and margins for the alternative's VOS.

**EL-4 (pre-freeze hold, distinct from H-LOT-SRC and the fallback IC).** The round-9 logic and comparator parts above are not yet scraped. TLV3011B, TPS3831G33 and AUP1G11 stock are [U]. The SN74LVC08A and its SCAS283 check are withdrawn with the part.

The C0G 470 nF value is the most likely availability problem; the fallback is 2 × 220 nF C0G in parallel, with the bounds unchanged within ±5 %.

### 10.2 Eaton items (ruling 7717874323: conservative assumption + check; none freeze-blocking)

| Item | Assumption used | Check |
|---|---|---|
| E-1 life | 0.212 V/doubling central, floor 2.0 y | H-STORE-LIFE, bench and field |
| E-2 self-discharge | 70 µA (72 h value) as a bound | storage bench on samples |
| E-2x tripped-state self-discharge (round 10h ruling) | cell share ≤ 16 µA from 2.35 V at EOL, worst temperature | hold the cell at 2.35 V for ≥ 14 d, cold and at 25 °C, measure float current; target ≤ 16 µA (round 10h-C′ ruling). Release-blocking for the 21-day rule |
| X-EN (round 10i) | tripped, no line, 40 °C: EN_SH, VDD_A/B, Q_STR state; board draw from the cell | ≤ 19.77 µA; EN_SH ≤ 0.3 V |
| X-RACE (round 10i) | bolted PACK+ short at cell 2.20 V and 3.8 V | EN_SH ≥ 1.1 V for ≥ 94 ms (until both layers have cleared) |
| X-WIN0 (round 10h; margin only) | window-IC input current at VDD = 0, 1 µA/pin bound [E] | bench ≤ 0.1 µA per pin at 3.8 V, 40 °C (TPS3700, TLV6700) |
| X-SHDN (round 10h; margin only) | TPS7A02 I_SHDN hot 1 µA bound [E] | bench ≤ 0.1 µA at 3.8 V, 40 °C |
| X-IDSS (round 10h; margin only) | small-FET IDSS 1 µA (20 V, 25 °C) used hot [E] | bench ≤ 0.1 µA at ≤ 3.8 V, 40 °C (DMG1012T/1013T/Q_AND), or a part with a published hot maximum |
| E-3 cold charge | can ≥ 0 °C; window B ≥ 3.01 °C, guaranteed on ≥ 5.57 °C | B-N1, TH2, window-B acceptance (bench-verify) |
| E-5 min ESR | 0.5 × DC max | X-ESR incoming |
| E-6 vent | either end tolerated (§8.1) | first-sample inspection |
| E-7 lifecycle | single source | H-STORE-SRC |
| E-7b below 2.2 V | refuse charge → service | — |
| E-8 loaded excursions | terminal < 2.2 V only during the UVK response (≤ 531 µs in the excursion table; ≤ 607 µs anywhere in the sweep); pulses ≤ 31.9 A at ≤ 2.8e-4 duty | B-S1 |
| E-9 terminal 3.8–3.98 V | ≤ 2 s per event (VCU), OCV ≤ 3.784 V | bench IC thresholds |

The questions in the round-6b FAE list are optional confirmations now; nothing waits on them.

### 10.3 Questions and handoffs

> **Round 10:** the current questions are §R.14 (Q10-1, **Q10-2**, Q10-4, Q10-5, Q10-6) plus Q-8A/Q-8B (unchanged) and Q-8C (overlap now ≤ 207 ms). Withdrawn: L-T, EL-2, EL-4, EL-6, FW-LOT, the LOT bands and the kill-chain residuals. New: EL-7 (re-run the steady-5 °C-cell runtime with the pairs on). UX: the 265 cd/m² cap stands.

- **#8 (lead to forward):**
  - **Q-8A:** E2 valley 16.22 V at 17.5 VAC / 4 Ω is below V_LL min 16.33 V (boot state only, BT1 charging from reset).
  - **Q-8B:** V_PRE timing with TPS61023 EN = VBR_OK.
  - **Q-8C:** BT1 + store charge overlap ≤ 269 ms after a READY loss (a line-side transient).
  - Questions 1–2 from `bt1_reset_recheck.out.md` (already forwarded).
- **#10:**
  - **Q-10A (ruled):** U150 P0.3–P0.6 readback; ADS1115 at 0x49 (AIN0 PACK+, AIN1 I_PACK, AIN2 STAT, AIN3 /PG).
  - **Q-10B:** TPS3430 VDD and its WDO pull-up (≤ 100 kΩ) on V_SYS.
  - **L-T (new layout rule):** S, T1, T2 on an inner keep-out with no VSS copper within 0.5 mm, guarded to V_B; conformal-coat exclusion noted.
  - L-I-1…4 (§5.5), E-M2 zones (§8.3).
- **UX:** acknowledge the **265 cd/m²** store cap (inside the pre-accepted ≥ 250; silent; panel spec ≥ 300). UX-B…E unchanged.
- **Firmware (#10):** FW-HB0…6, the rest protocol (§6), the 265 cap, settled-full with the round-9 qualification sources and the missed-sample rule (§1.3), FW-5, FW-LOT, and the READY-loss restart of (c).
- **Mechanical:** no new questions. MECH-1…5 stand.
- **Lead:** Q-L3, the stated LOT bands (5.26–73 Ω only while a session is granted, ≤ 2.10 W; > 73 Ω at any time, ≤ 0.149 W); and the stated single-point residuals (S-to-VSS short under L-T; /CE pull-up open; G_C/G_D stuck high; P5; the charger into a PACK+ short).
- **Vendors (optional):** A-1 (DO into R_DO, ≤ 0.81 mA for ≤ 10.09 s), A-3, TI-2…5, S-1.
- **Mine:** EL-1 (V_BR loop SPICE), EL-2 (kill chain + hold), EL-3 (fallback IC), **EL-4** (scrape the round-9 permit and kill-chain parts), EL-5 (permit SPICE at the tolerance corners), EL-6 (LOT SPICE).

**[E]/[U] items to close:** hold edge capture (EL-2/B-S3); consumer stop times (B-PM); C_T ≤ 100 pF; TLV7031 tPD (typical only, 20 µs bound); DMN63D8LDW RDS; TPS3831 transient response (typical); stock for TLV3011B, TPS3831G33 and AUP1G11.

**Ruled and closed:** Q-L1 (3.01 °C off / 5.57 °C on); Q-L2 (LOT); Q-H1 (no first-second delta); Q-10A (per ruling 7722009409).

**Holds (distinct):**
- H-STORE-LIFE;
- H-STORE-VENT (bench-verify);
- H-STORE-SRC (cell; second LIC source);
- **H-LOT-SRC** (LPV821 second source, pre-freeze);
- **fallback protection IC** (pre-freeze);
- **EL-4** (round-9 logic and comparator stock);
- H-STORE-ISET;
- E-3 (bench-verify);
- H-SHIP-UN3508.

### 10.4 Bench gates (each needs Stefan's approval and the lithium review; none is done)

> **Round 10:** gates 5–7, 17, 18, 19 and 20 (BST2, kill chain, hold, LOT, UVK, Q_EN3) are withdrawn with their parts. Added: B-A1/B-B1, B-FM1, B-R2, B-T10 (§R.14). B-PM now tests the §R.8 table; B-R1's bound is 207 ms.

1. **B-E1:** η ≥ 0.80 over the §1.4 window. **Release-blocking.**
2. Runtime at a 15 °C room, EOL-equivalent, from settled full, 265 cd/m², with a BT1 refill late in the session and the cell temperature logged.
3. V_BR loop with I_CHG 192 mA (H-STORE-ISET).
4. IC thresholds in circuit, and guarded restart by state.
5. **B-S1:** pack-region shorts over R_f 0–5 Ω at EOL-equivalent ESR, 0 and 25 °C; each comparator forced through its input; each Q_K checked alone; reservoir-loss trips (R_B1, R_B2 lifted).
6. **B-S2:** BST2 trip on three units; no trip at ILIM max, U_P turn-on into max C, or TX bursts at V_END.
7. **B-S3:** hold tw at 2.3 V and 3.4 V with the 10 µF C_H; CLR edge capture.
8. **B-T1:** settled-full against a reference meter, with injected missed/unqualified rests and stale ADS1115/U150 reads; STAT polarity.
9. **B-P1:** U_P ILIM at 825 Ω; TSD with firmware in reset; OFF-state reverse block.
10. B-F1: fuse on a FET1-shorted fixture.
11. **B-F2 / L-I-4:** fused bypass at 0 °C EOL-equivalent.
12. B-N1 (§8.4).
13. TH2: self-heating with slots open; the 5 °C-room charge edge.
14. **B-PM:** the §4.5 acceptance matrix at the consumer pins, including WDO dominance, WDO_N open, fresh re-arm, V_SYS 0/0.5/0.8/2.9 V with V_PRE/V_BR up, the /CE interlock, and each permit FET lifted.
15. **B-R1:** a BT1 READY loss during store charge → CHG_CMD stops in ≤ 269 ms; double-empty timing.
16. **B-V1:** first-sample vent inspection before the enclosure print.
17. **B-L1:** LOT trips on 1.5–100 Ω, both modes, EOL-equivalent, cold; Q_BY latent case.
18. **B-L2:** no LOT trip in a 265 cd/m² session with forced TX and a BT1 top-off to 2.5 V, for 30 min.
19. **E-8:** U_P stays on or recovers for terminal dips to 1.741 V for the UVK response.
20. **B-Q3:** Q_EN3 production test (FET2 on in a session, off with no grant).

## 11. Evidence and limits

- **Round 10:** calculation only. `store_r10.py` ran on **builder.mi** in Docker `python:3.12-slim` (`elec-store-model10`, `--rm`, rc 0, 2026-12-14 21:09 Pacific); the stock snapshot `store_stock.py` ran there at 20:53 Pacific. sha256 in the header. No bench data, no SPICE, no schematic, no ERC/DRC.
- Round-10 window thresholds use TPS3700/TLV6700 datasheet limits (VIT± over −40…125 °C, input bias), 0.1 % resistors and ±1 % R_fb/R_pu. The AO8810 IGSS and IDM checks are open (X-IGSS, X-IDM). The TCO resistance and the fault-site gradient are [U]/[E].
- The FMEA is a desk analysis against a block diagram, not a schematic; it must be redone on the #10 schematic.
- The part count is a hand count from `out.md` §8 [C].

Round 9 (kept):

- Calculation only. Run on **builder.mi** in Docker (`elec-store-model9`, round 9, 2026-12-14 20:15 Pacific, rc 0, `--rm`), matching an earlier local Docker run. No bench data, no SPICE, no schematic, no ERC/DRC.
- **Typical-only datasheet values are not credited** in any guaranteed bound; estimates are tagged [E] or [U] in `out.md`.
- The IC thresholds are design-guaranteed over −20…+60 °C. The comparator tPD at low overdrive (20 µs) is assumed (TI-5); the TLV7031 tPD and hysteresis are bounded by estimate. The kill-chain timing uses only the passive R_T·C_T rise with C_T ≤ 100 pF [E]. The U_P ILIM band at 825 Ω is extrapolated (TI-4). The LPV821 IQ above 25 °C (×1.5) is [E].
- The permit bounds use AUP/TLV3011B/TPS3831 datasheet limits, ±5 % C0G and X7R 0.75–1.10. The consumer stop times (BQ25173 after /CE, TPS63802 shutdown) and the TPS3831 transient response are [E]/[U] (B-PM).
- Life is extrapolated; cold C and ESR are interpolated; the self-heating rise is [E] until TH2.
- Price and stock are a dated snapshot. TLV3011B, TPS3831G33, AUP1G11 and the other round-9 logic parts are not scraped (EL-4). BQ25173 is a scraper gap.
- The part counts are hand counts from the `out.md` parts lists [C].

## Appendix: prior art (context only, not design input)

Another agent supplied this; no number above uses it.
- **Nest:** Google lists rechargeable lithium cells in Nest Learning Thermostat Gen 3 and Gen 4 and Nest E, and 2 × AAA in the 2020 Nest [S support.google.com/googlenest/answer/9230098]. Google says a weak no-C-wire supply can disable features or cause HVAC chatter [S answer/9251212].
- **iFixit:** its 380 mAh replacement for Gen 2/3 is explicitly smaller than the original; the OEM capacity is unverified.
- **ecobee:** the Premium and Enhanced are touchscreen models with radar [S ecobee.com].
- **Mysa:** central-HVAC units need a C wire or an adapter (≈ 3 VA each) [S help.getmysa.com].

The common approach is a lithium cell with a protection circuit, which this design follows at a lithium-ion-capacitor scale.
