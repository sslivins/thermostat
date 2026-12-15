# H-VA-FAULT plan rev 11b: model output (va_rev11b.py, rework.py)

Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49493032236 (workflow power-models, job rev11b, 12 matrix jobs, all green) at commit 6e1d5ff. Python 3.12.8, numpy 2.1.3, numba 0.61.0. Each job section ends with its own job/commit/run line. **These are calculations, not measurements.**

---

<!-- r11b-01-calc -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: C D2 E F G2 H N Q2 R RA S3 SD W. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## H. Minimum OFF: U152A / U152B TPS3808G01 (CT = VDD) with the handshake latch L (F1, item 1)

```
U153 LVC1G11 (V_SYS):  MR̅_A = OC_OK ∧ TRIP̅ ∧ Q̅_L
U152A TPS3808G01: VDD = V_SYS, SENSE = V_SYS divider, CT = VDD, MR̅ = MR̅_A, RESET (OD) = RESET_A
U152B TPS3808G01: VDD = V_SYS, SENSE = V_SYS divider, CT = VDD, MR̅ = RESET_A (direct; MR̅ internal 70–90 k pull-up), RESET (OD, 100 k) = RESET_B
U166 74LVC2G14 (two inverters in series): HOLD_OK = RESET_B buffered (Schmitt input)
U168 LVC1G74 (L): PRE̅ = TRIP̅, CLR̅ = HOLD_OK, D = GND, CLK = GND; Q̅_L
U157 LVC1G11: U90 EN = BRANCH_ON′ ∧ HOLD_OK ∧ Q̅_L  (100 k EN pull-down)
```

| Pin / level | Worst value | Threshold | Margin |
|---|---|---|---|
| MR̅_A low (LVC1G11 V_OL ≤ 0.10 V at ≤ 100 µA; MR̅ pull-up ≤ 51 µA) | 0.10 V | V_IL 0.3 V_DD = 0.90 V at V_SYS 3.0 V | **+0.80 V** |
| MR̅_A high (V_OH ≥ V_CC − 0.1 V) | 2.90 V | V_IH 0.7 V_DD = 2.10 V | +0.80 V |
| MR̅_B low = RESET_A V_OL ≤ 0.4 V at 1 mA (actual ≤ 0.051 mA) | 0.40 V | V_IL 0.90 V | +0.50 V |
| RESET_B into U166 (Schmitt, no slew limit): low ≤ 0.40 V; high = V_SYS through 100 k | 0.40 V / 3.0 V | V_T− min 0.6 V / V_T+ max 2.2 V (3 V column) | +0.20 V / +0.80 V |
| U90 EN with HOLD_OK or Q̅_L low (U157 V_OL at ≤ 1 µA) | ≤ 0.10 V | TPS2553 V_IL 0.66 V | **+0.56 V** |

**Capture sequence (no pulse-width premise).** TRIP̅ low ≥ the LVC1G74 PRE̅ minimum width sets L (and the 2-FF retry). Q̅_L = 0 drops U90 EN through U157 at once, and holds MR̅_A low **until HOLD_OK is low**, i.e. until RESET_B has asserted at its pin. RESET_B can only assert after MR̅_B = RESET_A is low, i.e. after RESET_A has asserted at its pin. Only then does L clear (CLR̅ = HOLD_OK); MR̅_A stays low while OC_OK = 0 (2-FF retry). Each MR̅ input is therefore held low until the downstream RESET pin has answered; neither the TPS3808 t_w (typical only) nor its MR̅→RESET delay (typical only) is credited. The CT pins are tied to VDD: the delay is internal, with no capacitor state to discharge.

| Interval | Bound | Source |
|---|---|---|
| MR̅_A release → RESET_A release | 180–420 ms | t_d, CT = VDD (SBVS050N 6.6) |
| RESET_A release (= MR̅_B release) → RESET_B release | 180–420 ms | same |
| **OFF after MR̅_A release (OC_OK rise)** | **≥ 360 ms** (vs DP horizon 300 ms: +60 ms) | datasheet minimum × 2 |
| OFF after the trip | ≥ (TRIP̅ release → OC_OK rise, ≥ 1 DRV period) + 360 ms | 2-FF retry + timer |
| Power-up hold after V_SYS valid | ≤ 840 ms (A then B) | t_d max × 2 |

| # | Case / single fault | Outcome |
|---|---|---|
| E5 | SUP_OK low with TRIP̅ low (either release order) | L set or both outputs high: MR̅_A low until HOLD_OK low; OFF ≥ 360 ms after the last of OC_OK / TRIP̅ / L releases |
| E10 | OC_OK stuck 1 (U124 failed) | L captures every TRIP̅: OFF ≥ 360 ms after each trip (DP holds) |
| E15 | Partial V_SYS ramp | U90 is in UVLO (IN rising 2.35–2.45 V) below 2.35 V; at V_SYS ≥ 2.35 V all LVC parts (1.65 V min) and both TPS3808 (1.7 V min) are specified and RESET_A / RESET_B are asserted while SENSE is below threshold and for t_d after; HOLD_OK low → EN low. **Premise:** U90 IN (VBUCK) ≤ V_SYS + 0.3 V [verify at schematic]; below 1.65 V the 100 k pull-down holds EN ≤ 0.10 V (no I_off credit is needed: U90 is in UVLO) |
| E16a | U152A stuck released (RESET_A never asserts) | MR̅_B never low → HOLD_OK never falls → L never clears → EN low for good: **fail-dark** (`min_off_stuck`) |
| E16b | U152B stuck released / U166 stuck high | L never clears: **fail-dark** |
| E16c | U152A or U152B stuck asserted / U166 stuck low | EN low: fail-dark |
| E16d | L stuck clear (Q̅_L = 1) | MR̅_A follows OC_OK ∧ TRIP̅: OFF rests on the 2-FF retry (≥ 1 DRV period ≫ 0.3 s) plus the TPS3808 chain once MR̅_A is seen; latent → P-OC8 |
| E16e | L stuck set | EN low: fail-dark |
| E17 | Minimum-width TRIP̅ pulse | captured by L (PRE̅ width, ns) → handshake as above: OFF ≥ 360 ms |
| E18 | U157 stuck high | latent, no VA effect alone; `en_gate` diagnostic (as rev 11a) |

## S3. Normal states from 1 s at P_CAP 1.28 W with the Q162 conduction loss (sampled)

As §S2 (R_BP 60 mΩ, every supply × C / R_S corner × 2 burst phases), with Q162 billed 0.6 Ω at the buck input (I² R added to the bulk load).

| State | VA from 1 s without / **with Q162** | Margin to 3.25 | Bus min 17.5 VAC | vs V_RA fall max |
|---|---|---|---|---|
| E2 | 3.0188 / **3.0202** | +229.8 mVA | 14.58 V | +0.66 V |
| B10 | 3.1332 / **3.1347** | +115.3 mVA | 14.43 V | +0.50 V |
| D | 3.1752 / **3.1767** | +73.3 mVA | 14.43 V | +0.50 V |

## SD. Bypass-fail detection and the fail-dark latch (F2, item 2)

```
Q158 SI2309CDS (P, −60 V): S = bridge (+), D → R_PC → bulk; G–S 100 k ‖ Z153 12 V; G → 47 k → Q160 BSS123 (gate = PERM̅, Z152 logic)
      Q158 is ON only while PERM is clear (precharge); after the closure the bulk is fed only by the bypass.
Q154 MMBT5401: E = bridge (+), B → R_B 10 k → bulk, B–E R_BE 10 k ‖ D159 BAT54 (E-B reverse clamp); C → 47 k → SD node (100 k to GND, D157 BAT54 to Z152)
U164 SN74LVC14A (Z152): SD → SD̅ → SD_HI; SD_HI and CLR_ALL → D160 / D161 → 100 nF ‖ 220 k → SD_OK;
      PERM CLR̅ wired-AND (VRA_A, D154 VRA_B, D155 BP_OK, D156 BPF̅) → CLR_ALL → CLR̅s → U161a CLR̅
U161a PERM: CLK = SD_OK, D = 1, CLR̅ = CLR̅s   U162b: BP_CMD = BP_OK ∧ PERM
BP_CMD → 22 k ‖ D158 → 1 µF → U167 (2 × Schmitt) → BP_DLYs → 100 k → LMR38020 EN (holds D150 BP_OK, D152 VRA_B, Q153 BPF)
U162a: BPF_CLK = SD_HI ∧ BP_DLYs → U161b BPF (CLR̅ = Z152 POR only) → Q153 (buck EN), D156 (PERM clear)
```

V_SD = V_EB × 2 = **0.882–1.836 V** across the bypass. Stretch T_ST 13.6–51.8 ms; BP_DLY 5.9–44.4 ms; bypass turn-on ≤ 0.63 ms (Q_g 60 nC at ≥ 95 µA).

| Stress / level | Worst | Rating / threshold | Margin |
|---|---|---|---|
| Q154 V_CE (collector ≥ 0 V, emitter ≤ bridge crest 45.7 V; TVS residual see §Q2) | ≤ 45.7 V (≤ 77.4 V at a TVS clamp) | V_CEO 150 V | +104.3 V (+72.6 V) |
| Q154 V_EB reverse (bulk above bridge (+)), D159 clamp | ≤ 0.8 V | V_EBO 5 V | +4.2 V |
| D159 / R_B current (bulk 45.7 V, bridge 0 V: double fault only; healthy ≤ 2 body diodes) | ≤ 4.61 mA, R_B ≤ 0.21 W pulse | BAT54 200 mA; R_B 0805 0.125 W (pulse) | flag: continuous only with both bypass body diodes open |
| SD node into U164 (clamped to Z152 max 5.0 V + BAT54 0.32 V) | ≤ 5.32 V | V_I max 5.5 V (SN74LVC14A recommended) | **+0.18 V** |
| Clamp current into Z152 | ≤ 0.89 mA | Z152 zener (absorbs; rail rises ≤ r_z × I) | — |
| SD node high at a fire (bridge ≥ V_RA min 13.28 V) | ≥ 4.40 V | V_T+ max 3.6 V | +0.80 V |
| Healthy closed bypass: drop ≤ I_pk 5.51 A × R_BP 60 mΩ | ≤ 0.331 V | V_SD min 0.882 V | **+0.551 V** |
| Bypass on before BPF can clock | t_on ≤ 0.63 ms | BP_DLY min 5.9 ms | ×9 |

**Temporal invariant (failed-open bypass after a closure).** With Q158 off and the bypass open, nothing feeds the bulk, so it falls monotonically and the bypass gap at each crest grows. SD fires at the first crest where the gap exceeds V_SD + δ (δ = 0.25 V overdrive billed). The preceding crest had gap < V_SD max + δ, so at the firing crest the bulk is ≥ crest − V_SD max − δ − Δ_hc, where Δ_hc is the largest one-half-cycle droop. If that exceeds V_RA max, U156 cannot have cleared PERM, BP_CMD and BP_DLYs are still high, and BPF_CLK = SD_HI ∧ BP_DLYs latches. Δ_hc: TX-burst level 2.746 W (bulk) for the whole half-cycle + branch inrush 1.719 W for 3 ms + leak 2.0 mA → ≤ **28.9 mJ** per half-cycle, C min 264 µF.

| Line VAC | Crest min | Start (crest − V_SD max − δ) | Bulk after Δ_hc | V_RA max | Margin |
|---|---|---|---|---|---|
| 17.5 | 22.75 V | 20.66 V | 14.43 V | 13.92 V | **+0.51 V** |
| 20.0 | 26.28 V | 24.20 V | 19.15 V | 13.92 V | **+5.23 V** |
| 24.0 | 31.94 V | 29.86 V | 25.93 V | 13.92 V | **+12.01 V** |
| 26.4 | 35.34 V | 33.25 V | 29.78 V | 13.92 V | **+15.85 V** |
| 30.0 | 40.43 V | 38.34 V | 35.37 V | 13.92 V | **+21.45 V** |
| 33.0 | 44.67 V | 42.58 V | 39.93 V | 13.92 V | **+26.01 V** |

With the rev 11a divider (×4, V_SD max 3.47 V) the 17.5 VAC row would be -1.95 V; the ×2 divider is what closes the race at the lowest line.

Sampled cross-check (1008 runs: 6 lines × V_SD min/max × V_D min/max × C min/max × 7 bulk powers 0.1 … 2.75 W × inrush none / at 0 / at 4 ms; 4000 steps per cycle; fire = gap ≥ V_SD + δ at any instant):

| Line VAC | Lowest bulk at fire | Margin to V_RA max | Longest time to fire | Runs not fired in 3 s |
|---|---|---|---|---|
| 17.5 | 16.04 V | +2.11 V | 16.6 ms | 0 |
| 20.0 | 20.30 V | +6.38 V | 24.8 ms | 0 |
| 24.0 | 26.73 V | +12.81 V | 24.8 ms | 0 |
| 26.4 | 30.46 V | +16.53 V | 24.9 ms | 0 |
| 30.0 | 35.93 V | +22.01 V | 24.9 ms | 0 |
| 33.0 | 40.43 V | +26.50 V | 24.9 ms | 0 |

**Zero load.** The bulk-side floor (U156 dividers alone) is ≥ 27.0 µA at V_RA max, so SD fires within ≤ 31 s even with the buck unloaded (at the lowest real rail load, REST_DARK 0.357 W, ≤ 162 ms); the line VA meanwhile is I_UP only (nothing is fed through the bypass). **The failed-open bypass therefore goes dark at any load, including zero**, and the latch holds until AC is removed (Z152 POR).

**Normal closure cannot clock BPF.** BPF_CLK needs BP_DLYs, which rises ≥ 5.9 ms after BP_CMD; the bypass conducts within 0.63 ms, after which the gap is the bypass drop (≤ 0.331 V < V_SD min). The buck EN pull-up is BP_DLYs itself, so the bulk carries no buck load until the bypass has conducted. Every path that opens the bypass (BP_OK, VRA_A, VRA_B, BPF) clears PERM, which drops BP_CMD and, through D158, BP_DLYs in ≤ 1 µs.

**Below 17.5 VAC** (a sag outside the line range) the invariant needs crest > V_RA max + V_SD max + δ + Δ_hc ≈ 19.0 V; a failed-open bypass may cycle there and latches at the first closure after the line returns to ≥ 17.5 VAC.

## R. Precharge, SD-qualified closure and first light

Path R max = source + fuse (17.5 VAC) + R_S + R_PC + Q158 0.6 Ω; slow-corner ODE (R max, C max, V_D max; larger R and C both lengthen the clear) with the bulk-side leak bounded above by the two U156 dividers + 0.25 mA allowance at V′ (0.339 mA at 33 VAC; U151 now on the line-fed Z152 rail, Z151 and its 47 k bulk feed removed). A larger leak holds the crest current above V_SD longer (the rev 11a 2 mA bill never clears at 33 VAC with the ×2 divider). SD threshold V_SD min 0.882 V across R_PC + Q158; stretch T_ST 13.6–51.8 ms (220 k); BP_DLY 5.9–44.4 ms (22 k).

| Line VAC | Leak bound | SD last above V_SD min | + stretch max = SD_OK | vs T_bp max |
|---|---|---|---|---|
| 17.5 | 0.296 mA | 304 ms | 356 ms | -2 ms |
| 20.0 | 0.303 mA | 321 ms | 373 ms | -18 ms |
| 24.0 | 0.314 mA | 371 ms | 423 ms | -68 ms |
| 26.4 | 0.321 mA | 388 ms | 439 ms | -85 ms |
| 30.0 | 0.330 mA | 429 ms | 481 ms | -127 ms |
| 33.0 | 0.339 mA | 454 ms | 506 ms | -152 ms |

Closure ≤ max(T_bp max 0.354, SD_OK 0.506) = **0.506 s**; buck enabled ≤ BP_DLY max later: 0.550 s.

| First light after an AC return | Sum | Limit |
|---|---|---|
| V_SYS held up by the store | 0.550 + SHED poll 0.020 + EN_LOST poll 0.020 + epoch 1.30 + BL_EN 0.050 = **1.94 s** | ≤ 2.0 s: pass |
| V_SYS restarted (store empty) | 0.550 + soft start 0.020 + U152A/B power-up 0.840 + 0.020 + 1.30 + 0.050 = **2.78 s** | ≤ 3.3 s (UX P-IR): pass |

## F. First second: single-fault table incl. loaded precharge and CHAIN shorts (F3, item 3)

Method as rev 11a §F: phase (a) ≤ ½ C_max V′² + V′ I_LEAK 0.6 s on the smallest precharge R; phase (b) after an SD-qualified closure with error e_c; I_UP at its peak (now incl. the Q158 gate network 0.75 mA: I_UP 9.39 mA). e_c (SD-gated) = V_SD max × R_path max / R_PC min + 2 (V_D max − V_D min) = **3.87 V** (rev 11a 6.37 V).

| Single fault | Rule | worst e_c | **VA (worst line)** | vs 16.5 / 17 |
|---|---|---|---|---|
| Intact | closure = PERM (SD_OK) ∧ BP_OK (CHAIN_A) ∧ VRA_B (CHAIN_B) | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| One R_PC shorted | SD-gated, one R_PC | 4.68 V | **11.88** (33.0 VAC) | +4.62 / +5.12 |
| Q150a or Q150b shorted; Z150 / Z150b open | other FET on its own chain, needs PERM | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| **CHAIN_A or CHAIN_B shorted to GND** (one P-FET on) | other chain still needs PERM (split gate drive) | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| **CHAIN_A bridged to CHAIN_B** | both FETs follow (BP_OK ∨ VRA_B) ∧ PERM: PERM in both | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| Q151 / Q157 shorted; U151 RESET or U156b stuck released | PERM still SD-gated | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| Q156 or Q159 shorted (PERM switch of one chain) | other chain needs PERM | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| U156a stuck released | PERM clocked only by SD_OK; cleared by D154 / D155 | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| **D150 or D152 open** (rev 11a D151 removed) | buck EN pull-up and Q162 both from BP_DLYs: no buck load before BP_CMD | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| **LMR38020 EN ignored / EN–VIN bridge** | Q162 (series, gate = BP_DLYs) blocks VIN until the SD-qualified closure | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| **Q162 or Q163 shorted** | EN still held by D150 / D152 / BP_DLYs pull-up / Q153 | 3.87 V | **9.97** (33.0 VAC) | +6.53 / +7.03 |
| SD stuck low (SD_OK clocks once after CLR̅ releases) | closure ≥ T_bp min, e_c from the ODE | 5.33 V | **10.33** (33.0 VAC) | +6.17 / +6.67 |
| **BP_DLYs stuck high** (U167 out, D158 short) | Q162 on and EN pull-up live once BP_OK ∧ VRA_B; the bulk is then loaded through R_PC and SD_HI ∧ BP_DLYs latches BPF at the first crest; billed 25 ms of load (sampled below) | — | **5.89** | +10.61 / +11.11 |
| PERM stuck set / Q160 or Q158 open / R_PC open / Z153 short | Q158 never on: no precharge path | — | **dark** (precharge never starts) | fail-dark |
| Q158 / Q160 shorted (R_PC stays in parallel after closure) | no VA effect; a later failed-open bypass is then detected on load current only (two faults) | — | ≤ intact | latent → P-IR |
| BPF stuck set / Q153 short / SD stuck high / PERM stuck clear / U156a/b stuck asserted / U151 RESET stuck low / Q162 or Q163 open | never commanded or held | — | precharge only | fail-dark |

**Loaded precharge, sampled** (bulk from 0 V through R_PC min, buck load whenever the bulk > 5 V in the model, every supply × C / R_S corner, 200 ms sliding true-RMS at the terminals). Rows 1–2: the mode **without Q162** (LMR38020 EN ignored, the buck runs during precharge): this is why Q162 is added. Rows 3–4: BP_DLYs stuck high with Q162, load on for 25 ms from the first instant BP_OK ∧ VRA_B allow it (t ≥ T_bp min, bulk ≥ V_RA min), then BPF.

| Case | Load | First second (0–1.2 s) worst | vs 16.5 | From 1 s (1.0–2.6 s) worst | vs 5.1 |
|---|---|---|---|---|---|
| no Q162, EN ignored | state D (bursts + inrush) | 7.50 VA (33.0 VAC, C ×1.2) | +9.00 | 5.586 VA (20.0 VAC, C ×1.2) | -0.486 |
| no Q162, EN ignored | B10 burst level continuous | 17.08 VA (33.0 VAC, C ×1.2) | -0.58 | 17.043 VA (33.0 VAC, C ×1.2) | -11.943 |
| BP_DLYs stuck high, 25 ms | state D (inrush at the enable) | 5.89 VA (33.0 VAC, C ×1.2) | +10.61 | 0.045 VA (33.0 VAC, C ×1.2) | +5.055 |
| BP_DLYs stuck high, 25 ms | B10 burst level continuous | 5.89 VA (33.0 VAC, C ×1.2) | +10.61 | 0.045 VA (33.0 VAC, C ×1.2) | +5.055 |

**Worst single fault with Q162, first second: 11.88 VA** (vs 16.5: +4.62).

## RA. Bulk re-arm with TPS3808G01 data-sheet limits (item 4)

V_RA nominal 13.60 V (1 M / 30.9 k 0.1 %, V_IT 0.405 V). Tolerance: V_IT ±2 % + divider ±0.2 % + I_SENSE ±25 nA × 29.97 k / 0.405 V ±0.185 % = **±2.385 %**.

| Quantity | Value | Source |
|---|---|---|
| V_RA falling | **13.28–13.92 V** | SBVS050N 6.5 (G01 ±2 %) |
| V_RA rising (hysteresis 3 % max) | ≤ **14.34 V** | SBVS050N 6.5 |
| SENSE → RESET assertion | typical 20 µs only: **no credit**; bound below as a function t_assert | SBVS050N 6.6 |
| Release delay (CT open) | 12–28 ms | SBVS050N 6.6 |
| Re-admission after the bulk passes V_RA rising | ≤ t_d 28 ms + SD_OK stretch 52 ms + BP_DLY 44 ms = 124 ms, and only once SD has been low for the stretch (SD-qualified) | — |

| Channel state | Opens the bypass | Clears PERM | Stops the buck | Re-admission |
|---|---|---|---|---|
| Both healthy | Q157 (CHAIN_B) and Q156 / Q159 via PERM | U156a (CLR̅) and D154 | D152 and BP_DLYs | SD-qualified, after both release |
| U156a stuck released | Q157 (CHAIN_B) + PERM via D154 | D154 | D152 + BP_DLYs | SD-qualified (U156b t_d) |
| U156b stuck released | PERM via U156a (both chains) | U156a | BP_DLYs | SD-qualified (U156a t_d) |
| Either stuck asserted | always open | always | always | never: fail-dark |

**Chatter.** Each assertion clears PERM, which (through CLR_ALL) re-charges the SD_OK stretch; PERM can set again only on a fresh SD_OK edge, i.e. with the bypass gap below V_SD for ≥ T_ST min. Every re-admission is therefore SD-qualified, whatever the toggle rate, and is bounded by the §F intact row.

**Just-above-threshold recovery vs the assertion delay** (bulk falls through V_RA min at P_max 4.46 W, C min, during t_assert; then the line returns to 33 VAC with the bypass still closed). Terms as §G2.

| t_assert | Bulk at assertion | e₀ | Bound | vs 16.5 |
|---|---|---|---|---|
| 0.02 ms | 13.25 V | 32.42 V | 15.68 VA | +0.82 |
| 0.1 ms | 13.15 V | 32.52 V | 15.70 VA | +0.80 |
| 0.5 ms | 12.62 V | 33.05 V | 15.86 VA | +0.64 |
| 1 ms | 11.93 V | 33.74 V | 16.10 VA | +0.40 |
| 2 ms | 10.42 V | 35.25 V | 16.63 VA | -0.13 |
| 3 ms | 8.65 V | 37.02 V | 17.25 VA | -0.75 |
| 5 ms | 2.67 V | 43.00 V | 19.40 VA | -2.90 |
| 8 ms | 1.00 V | 44.67 V | 20.00 VA | -3.50 |
| 12 ms | 1.00 V | 44.67 V | 20.00 VA | -3.50 |

The 16.5 VA target holds for t_assert below the first failing row (2 ms). The TPS3808 gives the SENSE delay only as typical (20 µs at 5 % overdrive): **[verify] hold, P-IR measures t_assert at a 1 V/ms bulk ramp with 0.5 % overdrive**. With one channel failed the other channel's t_assert applies (no credit for the faster of two).

**No nuisance re-arm at 17.5 VAC.** Bus minimum ≥ 14.43 V (§S2) vs V_RA falling max 13.92 V.

## G2. Sag recovery with the bulk re-arm (F8)

V_RA falling 13.28–13.92 V, rising ≤ 14.34 V (U156a / U156b, separate nodes). Latency to buck off 50 µs → extra droop 64 mV at P_max.

Any sag (any depth, any duration) ends in one of two states when the line returns to 33 VAC:

1. Bulk ≥ V_RA (no re-arm): bypass still closed, error e₀ ≤ V′ − V_RA min + droop = 32.46 V.
2. Bulk < V_RA, or the crest was lost > t_rst: re-armed (bypass open, buck off); recovery is the precharge phase (a) then an SD-gated closure (b), as the first second.

| Case | Terms | Bound | vs 16.5 |
|---|---|---|---|
| 1. No re-arm needed (bulk ≥ V_RA) | recharge √(½ C_max e₀² / R_min / 0.2) = 0.3547 A + steady (SHED set below V_LL; a stuck U78 gives the normal ≤ 3.25 VA) 0.0985 A + load feedback 0.0128 A + I_UP 0.0094 A | **15.69 VA** | +0.81 |
| 2. Re-armed | as section F intact | **9.97 VA** | +6.53 |
| Single fault in the re-arm (PERM stuck set, U156a dead, Q156 short) | U156b / Q157 still opens the bypass and D152 stops the buck: case 1 bound applies; re-closure by VRA_B at ≥ V_RA rise (e ≤ 31.33 V < e₀), or BPF latches dark if R_PC current persists ≥ 10 ms with BP_CMD high (VA-safe, reported) | ≤ 15.69 VA | +0.81 |
| Single fault on the other path (U156b, Q157, D154) | U156a clears PERM: case 2 | as case 2 | — |

Re-engagement: after a re-arm PERM sets again only on VRA_DLY ∧ SD_OK, i.e. bulk back above V_RA and R_PC current low; the bypass then closes with BP_OK still high (crest present). PERM CLR̅ is a wired-AND of U156a, VRA_B (D154) and BP_OK (D155), so either re-arm path or a crest loss > t_rst clears PERM and BP_CMD (no false BPF on a sag between the two U156 thresholds). Double faults (both U156 paths) fall back to the crest-only release (t_rst) and are outside the bound.

_Rev 11b note on the G2 prose (rev 11a function text): VRA_DLY is removed and PERM re-sets on SD_OK alone; BPF clocks on SD_HI ∧ BP_DLYs (not on a 10 ms R_PC current). The bounds use the rev 11b V_RA band, V_SD and I_UP._

## D2. Dropouts shorter than t_rst (bypass held)

t_rst 33.8 ms; bulk at P_max 4.46 W, C_min: v_lo ≥ 30.70 V (above V_RA max 13.92 V, so U156 does not re-arm). Recharge ½ C_max (V′ − v_lo)² / R_min → 0.1635 A; same-load trajectory ≤ 5.1 VA → 0.1545 A; load feedback P/v_lo − P/V′ → 0.0476 A; I_UP 0.0094 A. **≤ 12.38 VA** (vs 16.5: +4.12).

## W. WIN from the actual branch-ready edge; reset on any loss (F5, item 6)

```
U158 LVC1G08: ISL_OK = U90_EN ∧ BR_RDY        (BR_RDY = U90 OUT through two U159 Schmitt inverters)
U138 TLV1821 (supply = ISL_OK): IN+ = 0.635 × ISL_OK, IN− = C99 via R101 2.00 M from ISL_OK; OD, 100 k to ISL_OK = WIN_OD
Q161 DMG1012T-7: C99 → 10 Ω → GND, gate = ISL_OK̅ (U159)   U159 SN74LVC14A (V_SYS): BR_RDY̅, BR_RDY, ISL_OK̅, WIN̅, WIN, spare
WIN → Q98 (ceiling), U123, companion FT input (100 k)   U117 LVC1G74: CLK = RADAR_EN, D = WIN̅, CLR̅ = ISL_OK
```

| Item | Bound | Requirement / effect |
|---|---|---|
| WIN epoch | ISL_OK rise = BR_RDY rise (OUT up) or EN rise with a retained OUT | the window starts when the branch is actually powered |
| Ceiling onset after the inrush starts | OUT reaches V_T+ within the billed inrush charge (I_OS max × 3 ms at ≥ I_OS min: ≤ 4.0 ms) + U92 settle 2 ms = 6.0 ms | billed **7.0 ms** (R10ONSET) ≥ need |
| C99 reset on ISL_OK low | τ = 470 nF × (10 Ω + R_DS 1.0 Ω) = 5.2 µs; < 1 % in 24 µs; peak 0.19 A | full W after any gap ≥ 24 µs |
| Gap < 24 µs (partial reset) | re-inrush ≤ I_OS max × 24 µs = 10.7 µC | inside row y (0.5 ms inrush, W = 0) |
| Retained OUT (EN low, OUT held by C_OUT) | ISL_OK falls with EN → C99 reset, U117 cleared; EN rise restarts WIN at once | WIN cannot be consumed or shortened by a retained output |
| Radar during WIN | U117 D = WIN̅: a RADAR_EN edge during WIN clocks 0 | the radar-on 3 ms / glitch waveforms need U117, U158, U159 or Q161 to fail (single fault) |

## Q2. CHAIN / Q160 drain stress and the line-transient path (item 7)

CHAIN_A, CHAIN_B and the Q160 drain are fed from bridge (+) only through the P-FET G–S network (100 k ‖ 12 V zener) and a 47 k leg; the off driver's C_oss forms a divider with that network, so the node cannot exceed bridge (+) (no gain path). Bridge (+) ≤ TVS_in clamp − 2 V_D.

| Case | Bridge (+) / V_DS | 2N7002 60 V | **BSS123 100 V (rev 11b)** |
|---|---|---|---|
| Static, 33 VAC crest | 45.7 V | +14.3 V | **+54.3 V** |
| TVS_in SMBJ45CA-class: V_BR min 50.0 V / V_C at I_PP 72.7 V [verify maker] | ≤ 71.7 V | -11.7 V | **+28.3 V** |
| TVS_in SMBJ48CA-class: V_BR min 53.3 V / V_C at I_PP 77.4 V [verify maker] | ≤ 76.4 V | -16.4 V | **+23.6 V** |

The existing clamp does **not** bound the 60 V parts at its rated pulse current, so the six chain / switch drivers (Q151, Q156, Q157, Q159, Q160, Q163) move to **BSS123,215 (100 V)**, same SOT-23 footprint (Q163, the Q162 driver, sits on the bulk-side gate network: bulk ≤ bridge (+)). Q153 (buck EN, ≤ 5 V) stays 2N7002. The −60 V power parts on bridge (+) / bulk (Q150a, Q150b, Q158, Q162) rest on power-architecture §5 'bridge, bulk, buck ≥ 60 V, margin over the clamp': **open item for the lead** (TVS_in selection with clamp ≤ 60 V at the specified surge, or −100 V P-FETs); the contract does not state the surge level.

BSS123 drive from the Z152 rail: V_GS ≥ 4.4 V vs V_GS(th) max 2.0 V [verify Nexperia BSS123] → +2.4 V; R_DS(on) ≤ 10 Ω at 4.5 V billed: chain drop ≤ 30 mV.

## N. Trip window and nuisance headroom (item 5)

Divider R97 115 k / R98 90.9 k 0.1 % (cap 566.8 mA): V_TH 1.10369 V, trip **537.5 / 551.8 / 566.5 mA** (min / nom / max); with the rev 11 widening ±1.705 mA: 535.8 … 568.2 mA. P_CAP 1.28 W, I_CAP 364.8 mA, I_OS max 448.7 mA, τ min 29.761 ms.

| Case | Worst separation | Filtered peak |
|---|---|---|
| N1 | steady | 456.4 mA |
| N2 | steady | 490.4 mA |
| N3 | 12 ms | 521.7 mA |
| N4 | 16 ms | 494.0 mA |
| N5 | 56 ms | 500.2 mA |

**Worst 521.7 mA vs trip min 535.8 mA (widened): headroom +2.7 %** (rev 11 / 11a +7.1 %).

## E. Luminance at the kept P_CAP (UX floor 250 cd/m², rest awake, line only)

Rev 10 section E at the rev 11b P_CAP (its row label 'P_CAP 1.30 W' is rev 10 text; the row is computed at VF.P_CAP = 1.28 W).

## E. Luminance and the 40 cd/m² rule

Min panel 4.25 cd/m² per mA. Line-only LED = I_CAP min × VBUCK min − rest.

| Set point | Rest | LED mA | cd/m² (min panel) | vs 300 |
|---|---|---|---|---|
| P_CAP 1.30 W | REST_AWAKE 679 mW | 60.4 | 257 | -43 |
| P_CAP 1.30 W | REST_MAX 855 mW | 39.0 | 166 | -134 |
| ceiling −20 mW (rev 9) | REST_AWAKE 679 mW | 58.2 | 247 | -53 |
| ceiling −20 mW (rev 9) | REST_MAX 855 mW | 36.7 | 156 | -144 |
| ceiling −100 mW | REST_AWAKE 679 mW | 49.1 | 209 | -91 |
| ceiling −100 mW | REST_MAX 855 mW | 27.6 | 117 | -183 |

DU1 degraded / DU8 relight level: **min(40 cd/m², night cap)** (UX nit; rev 9 said 45). Store load at 45 cd/m² 120.8 mW (DU8 basis 0.0986 J / 816 ms); at 40 cd/m² ≤ 107.4 mW (linear in luminance, conservative for an LED whose efficacy rises at low current).


_P_CAP sensitivity (calculation, builder.mi probe, recorded for the plan): at 1.20 W the same row gives **218 cd/m²** rest awake (< 250 floor), while the DP at one phase moved only 4.8150 → 4.8020 VA (−13 mVA). The DP margin therefore comes from the trip cap, and P_CAP stays 1.28 W._

## C. Cost and parts delta (frozen estimator, live bom-v0.csv)

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints | added parts |
|---|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 | 26 |
| rev 11a | +154.21 | +77.11 | +43.71 | +27.79 | 90 → 115 | 337 | 64 |
| **rev 11b** | +165.33 | +82.67 | +45.59 | +29.00 | 90 → 118 | 371 | 75 |

| Rev 11b vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +102.64 | +51.32 | +32.98 | +22.05 |
| rev 11a | +11.12 | +5.56 | +1.87 | +1.21 |

| Line | Ref | MPN | Block | p10 | p100 | src |
|---|---|---|---|---|---|---|
| R9-3 | C99,C104,C105 | GRM31C5C1E474JE01L | WIN timing C; U151 C_CT 2 x 470 nF in series (U152 C_CT removed: TPS3808 CT = VDD) | 0.925 | 0.43 | newark |
| R11-2 | Q150A,Q150B | SUD50P06-15-GE3 | IR bypass P-FETs in series, -60 V 15 mOhm (LCSC C141584 3,159) | 2.943 | 2.3593 | jlc |
| R11-3 | Q153 | 2N7002,215 | BPF holds LMR38020 EN (<= 5 V node) | 0.0155 | 0.0155 | jlc |
| R11-4 | Z150,Z150B,Z153,Z154 | BZX84C12-7-F | Q150a / Q150b / Q158 / Q162 V_GS clamps 12 V (LCSC 233, thin; alt MMBZ5242BLT1G 7,592 [verify]) | 0.2803 | 0.2221 | jlc |
| R11-6 | D25,D26 | BAV70,215 | crest detector diode-OR; Z152 rail diode-OR (LCSC C2501 645,447) | 0.0105 | 0.0105 | jlc |
| R11-7 | U151 | TPS389001DSER | U151 bypass delay / AC crest supervisor (LCSC 91, thin) | 2.6512 | 2.2175 | jlc |
| R11-9 | Q98,Q161 | DMG1012T-7 | WIN ceiling switch; Q161 C99 reset on ISL_OK low (LCSC 41,501) | 0.0731 | 0.0586 | jlc |
| R11-10 | MISC37 | R_PK 261 k / 32.4 k 0.1 %, C_IN 0.22 uF 100 V, Q150a/b + Q158 + Q162 G-S 4 x 100 k + gate 4 x 47 k, U151 V_DD decap 1 uF, Z152 22 k + 4.7 uF 10 V, pull-ups 100 k (RESET151, RESET_B, VRA_A, VRA_B), U156 dividers 2 x (1 M / 30.9 k 0.1 %), U152A/B SENSE dividers 2 x 2 resistors, Q154 R_B 10 k 0805 + R_BE 10 k, SD 47 k + 100 k, stretch 220 k + 100 nF, BP_DLY 22 k + 1 uF, LMR38020 EN 100 k, U90 EN 100 k, Q161 10 ohm, U159 input 1 k, 10 x 100 nF decap | rev 11b passives | 0.42 | 0.26 | est |
| R11A-1 | R150,R151 | 25121WF220JT4E | R_PC precharge 2 x 22 ohm 5 % 2512 1 W (LCSC C118189 47,206; pulse rating [verify]) | 0.0328 | 0.0263 | jlc |
| R11A-2 | Q154 | MMBT5401LT1G | bypass-gap sensor (SD) PNP 150 V (LCSC C21488 72,620) | 0.0372 | 0.0372 | jlc |
| R11A-3 | U161 | SN74LVC74APWR | PERM and BPF latches on the Z152 rail (LCSC C350561 2,227) | 0.3066 | 0.2299 | jlc |
| R11A-4 | U162 | SN74LVC2G08DCUR | BPF_CLK = SD_HI AND BP_DLYs; BP_CMD = BP_OK AND PERM (LCSC C91875 6,179) | 0.4088 | 0.3191 | jlc |
| R11A-5 | U166,U167 | 74LVC2G14GW,125 | U166 HOLD_OK (RESET_B Schmitt buffer); U167 BP_DLYs (LCSC C6085 23,404) | 0.1241 | 0.0976 | jlc |
| R11A-6 | D152,D154,D155,D156,D157,D158,D159,D160,D161 | BAT54,215 | D152 VRA_B buck hold; D154/D155/D156 PERM CLR wired-AND (VRA_B, BP_OK, BPF); D157 SD clamp; D158 BP_DLY fast fall; D159 Q154 E-B clamp; D160/D161 stretch diode-OR (LCSC C85084 18,689) | 0.0177 | 0.0177 | jlc |
| R11A-7 | C150 | GRM3195C2A683JA01D | C_PK 68 nF C0G 5 % 100 V (LCSC C20879544 5,549) | 0.3653 | 0.2821 | jlc |
| R11B-1 | Q151,Q156,Q157,Q159,Q160,Q163 | BSS123,215 | CHAIN_A (BP_OK, PERM), CHAIN_B (VRA_B, PERM), Q158 / Q162 drivers; 100 V (LCSC C78962 168,249) | 0.0389 | 0.0389 | jlc |
| R11B-2 | Q158,Q162 | SI2309CDS-T1-GE3 | Q158 R_PC series switch, on only while PERM clear; Q162 LMR38020 VIN series switch, on only with BP_DLYs (-60 V; LCSC C10493 49,569) | 0.2052 | 0.1561 | jlc |
| R11B-3 | U159,U164 | SN74LVC14APWR | U159 BR_RDY / ISL_OK_N / WIN (V_SYS); U164 SD / stretch / CLR buffers (Z152) (LCSC C7663 179,284) | 0.2167 | 0.1723 | jlc |
| R11B-4 | Z152 | BZX84C4V7LT1G | Z152 logic rail 4.7 V (SD clamp <= 5.5 V) (LCSC C82472 30,127) | 0.0341 | 0.0341 | jlc |

Added to existing lines (vs base): {'SN74LVC1G74DCUR': 5, 'SN74LVC1G08DBVR': 3, 'SN74LVC1G11DBVR': 3, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 1, 'REF3125AIDBZR': 1, 'TPS3808G01DBVR': 4}. Stock / price: LCSC public library, hardware/bom/evidence/jlc-r11b-plan*.json (2026-12-14 22:47–22:58 PST; reference price, not a purchase path).

## Keys

- R11B-OFF-MIN: 360
- R11B-HOLD-PU: 840
- R11B-S3-E2: 3.0202
- R11B-S3-B10: 3.1347
- R11B-S3-D: 3.1767
- R11B-SD-VI: +0.18
- R11B-SD-CLOSED: +0.551
- R11B-RACE-MARGIN: +0.51
- R11B-RACE-SAMPLED: +2.11
- R11B-ZERO-LOAD-T: 31
- R11B-CLOSURE: 0.506
- R11B-FL-HELD: 1.94
- R11B-FL-RAIL: 2.78
- R11B-F-INTACT: 9.97
- R11B-LP-NOQ162-F1: 17.08
- R11B-LP-NOQ162-FROM1: 17.043
- R11B-LP-BPDLY-F1: 5.89
- R11B-F-WORST: 11.88
- R11B-VRA: 13.28-13.92/14.34
- R11B-G2-TASSERT-LIMIT: 2 ms
- R11B-ONSET-NEED: 6.0
- R11B-ONSET-BILLED: 7.0
- R11B-CHAIN-VDS: +23.6
- R11B-TRIP: 537.5/551.8/566.5
- R11B-NUIS-PEAK: 521.7
- R11B-NUIS-HEADROOM: +2.7
- R11B-COST-VS-R8: +102.64 / +51.32 / +32.98 / +22.05
- R11B-COST-VS-R11A: +11.12 / +5.56 / +1.87 / +1.21
- R11B-UNIQUE: 118 (rev 11a 115)
- R11B-PARTS: 75 (rev 11a 64)
- (11a fn) R11A-SAG-NORA: 15.69
- (11a fn) R11A-SAG-RA: 9.97
- (11a fn) R11A-DIP: 12.38
- R10-E-P_CAP-REST_AWAKE: 257
- R10-E-P_CAP-REST_MAX: 166
- R10-E-ceiling−20-REST_AWAKE: 247
- R10-E-ceiling−20-REST_MAX: 156
- R10-E-ceiling−100-REST_AWAKE: 209
- R10-E-ceiling−100-REST_MAX: 117
- R10-P40-mW: 107.4

_job 01-calc: 37 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-02-rework -->
# Gate 2a rework calculations (rework.py)

Calculations, not measurements. 400 steps per cycle, 60 Hz only. Python 3.12.8. F1 = FST T 0.25 A (0034.3111), FUSE env. Cap set point P_CAP 1.232 W, PCAP env.

## 1. VA at the R/C terminals, true RMS, sliding 200 ms windows from 1 s (#6-1, #6-2)

Model: bridge as envelope.py, 400 steps/cycle, 60 Hz, C_bulk 330 uF x 0.8/1.2, R_S 8.2 ohm x 0.95/1.05, eta 0.8. Terminal current = bridge + PFB divider (2 x 15 k + 2 k per arm). F1 resistance taken as 0 here (lowest series R gives the highest VA). 20-33 VAC: 0.5 ohm source; 17.5 VAC: 4.0 ohm external (PTC1 removed). VA = V_t,rms x I_rms over the same 200 ms window, maximised over every window start (one step resolution) from 1 s to the end. Burst phase swept over 4 points of the line cycle. The EMF-based figure (V_EMF x I_rms) is given as the conservative column.

Rail terms: cap set point max 1.232 W; REST_MAX 0.855 W; 21 dBm burst rail 1.369 W (replaces TXAVG 0.027 W); continuous RX 0.394 W; TPS2553 I_OS max 392 mA -> 1.375 W; boot base (branch off by SHED, CHG_INH asserted, panel logic on, RX on) 1.044 W.

| Scenario | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst terminal VA | Worst EMF VA | Limit (contract) | Margin | Pass? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A: Cap, steady, branch demanding, REST_MAX (hold-up recharge on) | 2.501 | 2.651 | 2.734 | 2.788 | 2.870 | 2.939 | **2.939** | 2.941 | 3.25 | +311 mVA | yes |
| B10: A + one 10 ms TX burst per 200 ms (5 %), recharge on | 2.606 | 2.757 | 2.839 | 2.893 | 2.976 | 3.046 | **3.046** | 3.048 | 3.25 | +204 mVA | yes |
| B1: A + 1 ms TX every 20 ms (5 %, fragmented) | 2.596 | 2.747 | 2.831 | 2.886 | 2.970 | 3.040 | **3.040** | 3.043 | 3.25 | +210 mVA | yes |
| BRX: B10 with continuous RX between bursts | 2.606 | 2.757 | 2.839 | 2.893 | 2.976 | 3.046 | **3.046** | 3.048 | 3.25 | +204 mVA | yes |
| D: B10 + TPS2553 enable inrush (I_OS max for 3 ms) coincident with a burst | 2.647 | 2.799 | 2.880 | 2.934 | 3.018 | 3.088 | **3.088** | 3.091 | 3.25 | +162 mVA | yes |
| E: Boot/prejoin: branch off, CHG_INH, RX on, 10 ms TX per 200 ms | 2.252 | 2.395 | 2.473 | 2.523 | 2.599 | 2.662 | **2.662** | 2.663 | 3.25 | +588 mVA | yes |
| E2: E with the hold-up recharge released (cell below ready) | 2.585 | 2.735 | 2.817 | 2.871 | 2.953 | 3.022 | **3.022** | 3.025 | 3.25 | +228 mVA | yes |
| G: Single fault: Q90 short / loop open, branch at I_OS max, + B10 bursts | 5.502 | 5.422 | 5.450 | 5.506 | 5.614 | 5.714 | **5.714** | 5.888 | 5.1 | -614 mVA | **NO** |

Lowest bus in B10/BRX at 17.5 VAC (4.0 ohm, fuse 0): 16.20 V (P1(g) uses the fuse at its bound, section 4).

**Scenario G is superseded (H-VA-FAULT plan rev 9 onwards).** G is the pre-CR-3 single fault with the display branch held at I_OS max indefinitely (no over-current trip). Since rev 9 the branch has the hardware averaged trip (U118 / U119 / U124) with a guaranteed minimum off-time (U152), so the 5.1 VA single-fault limit is shown by the trip / retry duty-cycle analysis (va_rev10.py section B, va_rev11.py / va_rev11a.py), not by this row. The **NO** above is the untripped reference, kept for traceability; it is not a contract result.

### 1b. AC return after a dropout (bulk recharge; branch off until firmware re-enables)

Steady at the cap, source to 0 V for t_out, load REST_MAX after AC_FAIL. Window VA is the maximum over windows starting from 0.1 s before the dropout (includes the recharge), and separately from 1 s after the return.

| t_out | 17.5 VAC | 20.0 VAC | 24.0 VAC | 26.4 VAC | 30.0 VAC | 33.0 VAC | Worst incl. recharge | Worst from 1 s after return |
|---|---|---|---|---|---|---|---|---|
| 20 ms | 2.46 | 2.56 | 2.59 | 2.62 | 2.68 | 2.73 | **2.73** | 2.153 |
| 50 ms | 3.12 | 3.42 | 3.14 | 3.12 | 3.13 | 3.16 | **3.42** | 2.153 |
| 100 ms | 3.28 | 4.71 | 5.40 | 4.81 | 4.48 | 4.39 | **5.40** | 2.153 |
| 300 ms | 3.28 | 4.71 | 6.69 | 8.09 | 10.49 | 10.50 | **10.50** | 2.153 |

## 2. TX airtime limit and set-point sensitivity

Largest contiguous TX burst per 200 ms window (any placement) that keeps the worst terminal VA <= 3.0, at the worst corners (33 and 30 VAC, all C/R_S corners, 4 phases). Bisection on burst length.

| State | Set point W | Burst ms per 200 ms for 3.0 VA | Airtime % | VA at 10 ms (5 %) |
|---|---|---|---|---|
| awake + recharge | 1.232 | 5.86 | 2.93 | 3.046 |
| awake + recharge + continuous RX | 1.232 | 5.86 | 2.93 | 3.046 |
| boot/prejoin | 1.232 | 30.00 | 15.00 | 2.662 |
| boot + recharge | 1.232 | 7.91 | 3.96 | 3.022 |

- D (TPS2553 enable inrush coincident with a burst) at 4 ms per 200 ms (2.0 % airtime): **3.024 VA**; E2 at the same airtime: 2.956 VA.

- D (TPS2553 enable inrush coincident with a burst) at 5 ms per 200 ms (2.5 % airtime): **3.034 VA**; E2 at the same airtime: 2.966 VA.

Raised set points (option for design point A, section 9), 5 % airtime, worst of all corners:

| Set point W | A | B10 | BRX | D | E2 |
|---|---|---|---|---|---|
| 1.232 | 2.939 | 3.046 | 3.046 | 3.088 | 3.022 |
| 1.260 | 2.996 | 3.099 | 3.099 | 3.142 | 3.022 |
| 1.280 | 3.036 | 3.137 | 3.137 | 3.179 | 3.022 |
| 1.300 | 3.076 | 3.175 | 3.175 | 3.217 | 3.022 |

Set point that keeps B10 (5 % airtime, recharge on) at <= 3.0 VA. BRX is not set-point limited: with continuous RX the unthrottled load REST_MAX - TXAVG + RX = 1.222 W already sits at the cap, so lowering the set point below it does not lower BRX:

- BRX at any set point <= 1.222 W: **3.026 VA** (floor set by REST + RX + bursts).
- **P_set max = 1.208 W** (I_CAP max 0.3444 A, min 0.3267 A, guaranteed line 1.108 W vs REST_MAX 0.855 W, margin +0.253 W).

## 3. Q-B4: throttle equilibrium at 17.5 VAC, store depleted (#6-4)

Fixed point solved, not the zero-current threshold: rail P such that I_CAP_min x ramp(valley(P)) x VBUCK_min = P, ramp zero at V_FB0 = 1.02 x V_LL top x 1.003, full at 1.08 x V_LL top x 1.003, valley from the 60 Hz bridge model (C -20 %, R_S +5 %). Branch W = P - REST; LED input at V_BR 3.30 V; LED mA = branch W x 0.83 / 6.8 V (Vf max). cd/m2 = mA x 80/21 [E: linear from the UX 21 mA ~ 80 cd/m2 point]. UX floor for this case: 45 cd/m2 (~11.8 mA). Store empty: boost off (BUF_LOW), charger gated off (U95), LED fed from the line only.

TX bursts are not averaged: during a 21 dBm burst REST rises by 1.341 W, which exceeds any branch allowance, so the branch is starved for the burst (section 3b).

| V_LL nom | Series path | REST state | V_FB0 V | Eq. rail W | Valley V | Branch W | LED mA | cd/m2 [E] | >= 45? | Valley - P1(g) 14.31 |
|---|---|---|---|---|---|---|---|---|---|---|
| 18.0 | F1 typ 0.84 ohm | awake, recharge inhibited | 18.55 | 0.826 | 19.35 | 0.174 | 20.0 | 76 | yes | +5.04 |
| 18.0 | F1 typ 0.84 ohm | awake + hold-up recharge | 18.55 | REST alone puts the valley below V_FB0 (19.34 V) | | 0 | 0 | 0 | NO | +5.03 |
| 18.0 | F1 bound 5.20 ohm | awake, recharge inhibited | 18.55 | 0.688 | 19.21 | 0.036 | 4.1 | 16 | **NO** | +4.90 |
| 18.0 | F1 bound 5.20 ohm | awake + hold-up recharge | 18.55 | REST alone puts the valley below V_FB0 (18.59 V) | | 0 | 0 | 0 | NO | +4.28 |
| 17.0 | F1 typ 0.84 ohm | awake, recharge inhibited | 17.52 | 1.067 | 18.49 | 0.415 | 47.6 | 181 | yes | +4.18 |
| 17.0 | F1 typ 0.84 ohm | awake + hold-up recharge | 17.52 | 1.067 | 18.49 | 0.239 | 27.4 | 104 | yes | +4.18 |
| 17.0 | F1 bound 5.20 ohm | awake, recharge inhibited | 17.52 | 0.889 | 18.33 | 0.237 | 27.2 | 103 | yes | +4.02 |
| 17.0 | F1 bound 5.20 ohm | awake + hold-up recharge | 17.52 | 0.889 | 18.33 | 0.061 | 7.0 | 27 | **NO** | +4.02 |
| 16.5 | F1 typ 0.84 ohm | awake, recharge inhibited | 17.00 | 1.130 | 18.27 | 0.478 | 54.9 | 209 | yes | +3.96 |
| 16.5 | F1 typ 0.84 ohm | awake + hold-up recharge | 17.00 | 1.130 | 18.27 | 0.302 | 34.7 | 132 | yes | +3.96 |
| 16.5 | F1 bound 5.20 ohm | awake, recharge inhibited | 17.00 | 0.991 | 17.88 | 0.339 | 39.0 | 148 | yes | +3.57 |
| 16.5 | F1 bound 5.20 ohm | awake + hold-up recharge | 17.00 | 0.991 | 17.88 | 0.163 | 18.8 | 71 | yes | +3.57 |
| 16.0 | F1 typ 0.84 ohm | awake, recharge inhibited | 16.49 | 1.130 | 18.27 | 0.478 | 54.9 | 209 | yes | +3.96 |
| 16.0 | F1 typ 0.84 ohm | awake + hold-up recharge | 16.49 | 1.130 | 18.27 | 0.302 | 34.7 | 132 | yes | +3.96 |
| 16.0 | F1 bound 5.20 ohm | awake, recharge inhibited | 16.49 | 1.095 | 17.43 | 0.443 | 50.9 | 194 | yes | +3.12 |
| 16.0 | F1 bound 5.20 ohm | awake + hold-up recharge | 16.49 | 1.095 | 17.43 | 0.267 | 30.7 | 117 | yes | +3.12 |

### 3b. TX burst while depleted (17.5 VAC, F1 bound): bus valley and LED starvation

Equilibrium rail held, a 10 ms 21 dBm burst every 200 ms (REST + burst > I_CAP, branch starved for the burst). Lowest bus during the burst vs the V_LL falling band bottom and P1(g).

| V_LL nom | Base rail W | Bus min V | V_LL falling bottom | Shed during burst? | Bus min - 14.31 |
|---|---|---|---|---|---|
| 18.0 | 0.828 | 15.62 | 17.82 | yes | +1.31 |
| 17.0 | 0.889 | 15.46 | 16.83 | yes | +1.15 |
| 16.5 | 0.991 | 15.20 | 16.33 | yes | +0.89 |
| 16.0 | 1.095 | 14.94 | 15.84 | yes | +0.63 |

## 4. P1(g) and LOWPK at 17.5 VAC with the v0.7 series path

P1(g) restated (lead #3 7634817587): bus valley >= PF max 13.91 + 0.4 = **14.31 V** in every legal state. LOWPK (Q-E23 band max 14.94 V rms-equivalent) is sensed at the terminals, ahead of F1, so only the 4.0 ohm external source drops the terminal peak. States at the cap, with 5 % TX bursts and recharge, C -20 %, R_S +5 %.

| State | F1 R | Bus min V | Margin to 14.31 | Lowest terminal peak (rms-eq) | Margin to LOWPK max 14.94 |
|---|---|---|---|---|---|
| cap, steady | typ 0.84 | 17.91 | +3.60 | 16.62 | +1.68 |
| cap, steady | bound 5.20 | 16.83 | +2.52 | 16.65 | +1.71 |
| cap + 5 % TX (B10) | typ 0.84 | 15.94 | +1.63 | 16.36 | +1.42 |
| cap + 5 % TX (B10) | bound 5.20 | 14.61 | +0.30 | 16.41 | +1.47 |
| single fault + bursts (G) [not a legal state: informational; PF/PFB trip to hold-up] | typ 0.84 | 10.08 | -4.23 | 15.46 | +0.52 |
| single fault + bursts (G) [not a legal state: informational; PF/PFB trip to hold-up] | bound 5.20 | 4.87 | -9.44 | 14.69 | -0.25 |

### 4b. Abrupt sag 24 VAC (0.5 ohm) -> 17.5 VAC (4.0 ohm) with the shed at the V_LL band bottom

Load before the sag: the cap (branch demanding). Shed on the instantaneous bus at the band bottom (no foldback credit); after the shed REST_MAX with a 21 dBm burst at 5 % placed anywhere (5 offsets). 12 sag phases, C -20 %/+20 %, R_S +/-5 %, F1 typ and bound. Pass = bus min >= 14.31 V (P1(g)).

| V_LL nom | Band bottom V | F1 R | Bus min V | Margin to 14.31 |
|---|---|---|---|---|
| 18.0 | 17.82 | typ 0.84 | 15.87 | +1.56 |
| 18.0 | 17.82 | bound 5.20 | 15.30 | +0.99 |
| 17.0 | 16.83 | typ 0.84 | 15.87 | +1.56 |
| 17.0 | 16.83 | bound 5.20 | 14.66 | +0.35 |
| 16.5 | 16.33 | typ 0.84 | 15.87 | +1.56 |
| 16.5 | 16.33 | bound 5.20 | 14.54 | +0.23 |

## 5. Fault currents and protection coordination (#3-2)

F1 = Schurter FST 5x20 T 0.25 A, 0034.3111.PT, R <= 5.20 ohm (drop at In), typ 0.84 ohm (IEC 60127-2 sheet 3 gates, datasheet 16.11.2026): 1.5 In >= 60 min, 2.1 In <= 120 s, 2.75 In 0.6-10 s, 4 In 0.15-3 s, 10 In 20-300 ms; melting I^2t 0.238 A^2s typ at 10 In. R_S = Vishay AC05-CS 8.2 ohm (doc 28909 Rev 05-Dec-2024; P40 5 W (AC03-CS 3 W), 8.1 short-time overload 10 x P40 for 5 s = 50 W / 250 J (AC03-CS 30 W / 150 J) with dR <= 2 % + 0.1 ohm; UL 1412 fusing 4.7-100 ohm: ~45 W -> 3-22 s, 120 W -> 0.5-7 s). PTC1 removed from the series path. Currents are the initial values from the bridge model with a resistive short; the fuse warms as it pre-arcs, which lowers the current [E, bench P-FUSE].

| Fault | Supply | Series R ohm | I rms A | x In | F1 rated clearing | R_S W | R_S energy to the F1 bound | vs AC05-CS 8.1 (50 W, 250 J) | Bridge avg A per diode |
|---|---|---|---|---|---|---|---|---|---|
| Bolted DC-side short (C_bulk, TVS, buck input) | 17.5 VAC, 4.0 ohm, R_S +5 %, F1 bound (min) | 17.81 | 0.902 | 3.61 | <= 10 s (2.75 In) | 7.0 | 70 J | within | 0.40 |
| Bolted DC-side short (C_bulk, TVS, buck input) | 17.5 VAC, 4.0 ohm, R_S -5 %, F1 0 | 11.79 | 1.363 | 5.45 | <= 3 s (4 In) | 14.5 | 43 J | within | 0.60 |
| Bolted DC-side short (C_bulk, TVS, buck input) | 24 VAC, 0.5 ohm | 8.29 | 2.723 | 10.89 | <= 0.300 s (10 In) | 57.7 | 17 J | UL 1412 safe fusing (>= 45 W) | 1.21 |
| Bolted DC-side short (C_bulk, TVS, buck input) | 33 VAC, 0.5 ohm (max) | 8.29 | 3.808 | 15.23 | <= 0.300 s (10 In) | 113.0 | 34 J | UL 1412 safe fusing (>= 45 W) | 1.70 |
| One bridge diode shorted (half-wave) | 17.5 VAC, 4.0 ohm, R_S +5 %, F1 bound (min) | 17.81 | 0.666 | 2.67 | <= 120 s (2.1 In) | 3.8 | 459 J | within P40 (continuous) | 0.42 |
| One bridge diode shorted (half-wave) | 17.5 VAC, 4.0 ohm, R_S -5 %, F1 0 | 11.79 | 1.007 | 4.03 | <= 3 s (4 In) | 7.9 | 24 J | within | 0.63 |
| One bridge diode shorted (half-wave) | 24 VAC, 0.5 ohm | 8.29 | 1.986 | 7.94 | <= 3 s (4 In) | 30.7 | 92 J | within | 1.26 |
| One bridge diode shorted (half-wave) | 33 VAC, 0.5 ohm (max) | 8.29 | 2.754 | 11.01 | <= 0.300 s (10 In) | 59.1 | 18 J | UL 1412 safe fusing (>= 45 W) | 1.74 |

Partial (resistive) faults below the bolted current, R_S at the 17.5 VAC corner:

| Band | Current A | F1 rated behaviour | R_S W (8.61 ohm) | AC03-CS P40 3 W | AC05-CS P40 5 W |
|---|---|---|---|---|---|
| 0.0-1.5 In | 0.000-0.375 | no opening required (< 1.5 In) | 0.00-1.21 | ok | ok |
| 1.5-2.1 In | 0.375-0.525 | undefined (may run > 1 h) | 1.21-2.37 | ok | ok |
| 2.1-2.75 In | 0.525-0.688 | opens <= 120 s | 2.37-4.07 | exceeds above 0.59 A | ok |
| 2.75-4.0 In | 0.688-1.000 | opens <= 10 s | 4.07-8.61 | exceeds above 0.59 A | exceeds above 0.76 A |

Inrush: I^2t 0.0485 A^2s (33 VAC, C +20 %, Gate 2a) = 20 % of F1 melting I^2t (typ, 10 In). Normal: <= 0.171 A rms (3.0 VA at 17.5 VAC) = 0.68 In; single fault 0.291 A = 1.16 In (< 1.5 In: no opening required, F1 is not a VA limiter).

## 6. PFB backup AC-loss detector (#3-1)

- Sense: |v_RC| via 2 x 15.0 k + 2.00 k per arm (R and C), BAT54C diode-OR, ratio 1/16; TLV7011 threshold 0.500 V from V_SYS (independent of REF3125 and of the ACS/LOWPK chain), band 0.476-0.524 V.
- Terminal-peak threshold: **8.4-9.8 V** peak (rms-equivalent 5.9-6.9 V).
- Lowest supported terminal peak: 17.5 VAC EMF behind 4.0 ohm, worst half-cycle at the cap: section 4 gives the rms-equivalent; the margin to the PFB top (9.8 V pk) is > 8 V.
- One-shot SN74LVC1G123, R_T 182 k 1 %, C_T 0.22 uF C0G 5 %: t_w nom 40 ms, band 30-55 ms [E: K from the SCES586 curve family; bench P-PFB measures]. Retriggered every half-cycle (8.33 ms) while AC is present.
- **Detection bound: last qualifying half-cycle peak + t_w max = 63 ms**, independent of C_bulk (330 or 560 uF), bus decay, rail draw and the ACS path. ~Q drives the HOLD_TRIP start through a diode-OR with PF (it does not pass through AC_FAIL/ACS logic), so an ACS stuck 'present' does not mask it.
- **Backup bound (P7(b) replacement): 0.063 + HOLD_TRIP 1.600 + EN off 10 us + decay 0.003 = 1.666 s** from the loss to load de-energised, at every draw and both cap fits (was 2.603 s, fails at low draw at 33 VAC).
- Burden at 33 VAC: I ~ 1.03 mA rms, P ~ 34 mW, included in section 1 (terminal current).
- Residual/ghost bound at 24 VAC with C open: the divider sees V x Z/(Z + X_c); no false 'present' if X_c >= 98 k, i.e. coupling <= **27.1 nF** [E: bridge off, worst threshold]. Bench P-PFB at 10 nF and 22 nF.
- Residual/ghost bound at 33 VAC with C open: the divider sees V x Z/(Z + X_c); no false 'present' if X_c >= 147 k, i.e. coupling <= **18.1 nF** [E: bridge off, worst threshold]. Bench P-PFB at 10 nF and 22 nF.
- Power-up: ~Q is high until the first qualifying peak (one-shot cleared at reset), so HOLD_TRIP sees 'loss' at power-up as today with AC_FAIL.

## 7. BQ25173 empty-store thermal (#6-6)

- Store at 0 V, V_BR 3.509 V (unthrottled max), I_CHG max 165 mA: P = 0.580 W; RthJA 75.2 C/W (SLUSDY6, JEDEC board) -> dT 43.6 C; local ambient 25 C -> T_J 69 C (TREG 125 C: not reached).
- Store at 0 V, V_BR 3.509 V (unthrottled max), I_CHG max 165 mA: P = 0.580 W; RthJA 75.2 C/W (SLUSDY6, JEDEC board) -> dT 43.6 C; local ambient 45 C -> T_J 89 C (TREG 125 C: not reached).
- Store at 0 V, V_BR 3.509 V (unthrottled max), I_CHG max 165 mA: P = 0.580 W; RthJA 75.2 C/W (SLUSDY6, JEDEC board) -> dT 43.6 C; local ambient 55 C -> T_J 99 C (TREG 125 C: not reached).
- Local ambient basis: 25 C room max (#6 7635318110) + enclosure rise; 45 C is the planning value [E], 55 C the sensitivity. TH2 measures it (charge-step test). Throttle FET Q90 worst 0.207 W; boost/charger never run together (U95).

## 8. Hold-up sensitivity: BT1 C and path resistance (#3-3)

holdup_e2 model (guaranteed ride 1.2 s + flash 0.6 s + persist 0.3 s at 2.019 W, eta 0.85, Eq. 4 at I_LIM min 1.7 A). R_path = BT1 ESR + Q_CELL R_DS(on). V0 = 2.37 V = ready threshold 2.39 V - ADS7953 path error 0.02 V [E], and the old Gate 1 floor 2.2725 V. Cells give the true reserve after persist (>= 25 % required) / minimum Eq. 4 margin.


V0 = 2.37 V

| C eff F \ R_path ohm | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 |
|---|---|---|---|---|---|
| 9.45 | 54 % / +396 mV | 52 % / +304 mV | 50 % / +198 mV | 47 % / +66 mV | 43 % / -127 mV **x** |
| 8.98 | 51 % / +378 mV | 49 % / +285 mV | 47 % / +175 mV | 44 % / +37 mV | 40 % / -175 mV **x** |
| 8.2 | 47 % / +344 mV | 44 % / +246 mV | 42 % / +129 mV | 39 % / -23 mV **x** | 33 % / -296 mV **x** |
| 7.6 | 42 % / +313 mV | 40 % / +210 mV | 37 % / +86 mV | 33 % / -82 mV **x** | collapse |
| 7.0 | 37 % / +274 mV | 35 % / +166 mV | 31 % / +32 mV | 27 % / -161 mV **x** | collapse |

V0 = 2.2725 V

| C eff F \ R_path ohm | 0.20 | 0.25 | 0.30 | 0.35 | 0.40 |
|---|---|---|---|---|---|
| 9.45 | 43 % / +261 mV | 40 % / +156 mV | 37 % / +26 mV | 33 % / -159 mV **x** | collapse |
| 8.98 | 40 % / +242 mV | 37 % / +133 mV | 34 % / -2 mV **x** | 29 % / -204 mV **x** | collapse |
| 8.2 | 34 % / +204 mV | 31 % / +89 mV | 27 % / -60 mV **x** | 21 % / -309 mV **x** | collapse |
| 7.6 | 29 % / +168 mV | 25 % / +46 mV | 21 % / -116 mV **x** | 13 % / -490 mV **x** | collapse |
| 7.0 | 22 % / +125 mV **x** | 18 % / -6 mV **x** | 13 % / -191 mV **x** | collapse | collapse |

Basis: C_eff 8.2 F = 15 F x 0.9 (tolerance) x 0.7 (end of life) x 0.87 (cold) [Gate 1 derating; the Kyocera AVX SCC datasheet could not be retrieved this session, so the factors are not re-verified]. R_path 0.25 = ESR 0.15 (Gate 1: end of life x 2, cold x 1.5) + Q_CELL 0.10 (DMG2305UX max at -2.5 V). Cells marked x fail a criterion; the frontier becomes the bench acceptance limit for BT1 (P-MODE/P8: measured C and DC ESR at 0 C after aging).

## 9. Design point A at end of life with tolerances (#6-6)

Store S5 Eaton HV1840-2R7606-R 60 F: C new min 54 F (-10 %), end of life x 0.7 -> 37.8 F [E: EDLC EOL criterion]. Float min 2.470 V (BQ25173 FB -1 %, 0.1 % divider). Cut-off max 1.02 V (BUF_LOW 1.00 V + TLV7011 VIO + divider) [E]. ESR 18 mOhm x 2 (EOL) on the store current. Boost efficiency 0.85 (curves not read) and 0.80 sensitivity. A = 310 s at the 78 mA floor (180 s session + 120 s Low band + 10 s UI floor; ux-wake-buffer 4.2/5.1), awake REST, TX airtime as listed, counted in REST (no branch share while a burst is on). Floor time = usable J / net drain.

| Set point W | TX airtime | Store C F | Boost eta | Branch line W | Net drain W | Need J (310 s) | Usable J | Margin J | Floor time s |
|---|---|---|---|---|---|---|---|---|---|
| 1.232 | 5 % | 37.8 | 0.85 | 0.352 | 0.287 | 89 | 81 | -8 | 282 |
| 1.232 | 5 % | 37.8 | 0.8 | 0.352 | 0.287 | 89 | 76 | -13 | 265 |
| 1.232 | 5 % | 54.0 | 0.85 | 0.352 | 0.287 | 89 | 116 | +27 | 404 |
| 1.232 | 5 % | 54.0 | 0.8 | 0.352 | 0.287 | 89 | 109 | +20 | 380 |
| 1.232 | 2 % | 37.8 | 0.85 | 0.388 | 0.251 | 78 | 81 | +3 | 322 |
| 1.232 | 2 % | 37.8 | 0.8 | 0.388 | 0.251 | 78 | 76 | -2 | 303 |
| 1.232 | 2 % | 54.0 | 0.85 | 0.388 | 0.251 | 78 | 116 | +38 | 461 |
| 1.232 | 2 % | 54.0 | 0.8 | 0.388 | 0.251 | 78 | 109 | +31 | 434 |
| 1.208 | 5 % | 37.8 | 0.85 | 0.334 | 0.305 | 95 | 81 | -14 | 265 |
| 1.208 | 5 % | 37.8 | 0.8 | 0.334 | 0.305 | 95 | 76 | -19 | 249 |
| 1.208 | 5 % | 54.0 | 0.85 | 0.334 | 0.305 | 95 | 116 | +21 | 379 |
| 1.208 | 5 % | 54.0 | 0.8 | 0.334 | 0.305 | 95 | 109 | +14 | 356 |
| 1.208 | 2 % | 37.8 | 0.85 | 0.369 | 0.270 | 84 | 81 | -3 | 300 |
| 1.208 | 2 % | 37.8 | 0.8 | 0.369 | 0.270 | 84 | 76 | -8 | 282 |
| 1.208 | 2 % | 54.0 | 0.85 | 0.369 | 0.270 | 84 | 116 | +32 | 429 |
| 1.208 | 2 % | 54.0 | 0.8 | 0.369 | 0.270 | 84 | 109 | +25 | 403 |
| 1.260 | 5 % | 37.8 | 0.85 | 0.375 | 0.264 | 82 | 81 | -1 | 306 |
| 1.260 | 5 % | 37.8 | 0.8 | 0.375 | 0.264 | 82 | 76 | -6 | 288 |
| 1.260 | 5 % | 54.0 | 0.85 | 0.375 | 0.264 | 82 | 116 | +34 | 438 |
| 1.260 | 5 % | 54.0 | 0.8 | 0.375 | 0.264 | 82 | 109 | +27 | 412 |
| 1.260 | 2 % | 37.8 | 0.85 | 0.410 | 0.229 | 71 | 81 | +10 | 354 |
| 1.260 | 2 % | 37.8 | 0.8 | 0.410 | 0.229 | 71 | 76 | +5 | 333 |
| 1.260 | 2 % | 54.0 | 0.85 | 0.410 | 0.229 | 71 | 116 | +45 | 506 |
| 1.260 | 2 % | 54.0 | 0.8 | 0.410 | 0.229 | 71 | 109 | +38 | 476 |
| 1.280 | 5 % | 37.8 | 0.85 | 0.391 | 0.248 | 77 | 81 | +4 | 326 |
| 1.280 | 5 % | 37.8 | 0.8 | 0.391 | 0.248 | 77 | 76 | -1 | 307 |
| 1.280 | 5 % | 54.0 | 0.85 | 0.391 | 0.248 | 77 | 116 | +39 | 467 |
| 1.280 | 5 % | 54.0 | 0.8 | 0.391 | 0.248 | 77 | 109 | +32 | 439 |
| 1.280 | 2 % | 37.8 | 0.85 | 0.426 | 0.213 | 66 | 81 | +15 | 381 |
| 1.280 | 2 % | 37.8 | 0.8 | 0.426 | 0.213 | 66 | 76 | +10 | 358 |
| 1.280 | 2 % | 54.0 | 0.85 | 0.426 | 0.213 | 66 | 116 | +50 | 545 |
| 1.280 | 2 % | 54.0 | 0.8 | 0.426 | 0.213 | 66 | 109 | +43 | 512 |
| 1.300 | 5 % | 37.8 | 0.85 | 0.407 | 0.232 | 72 | 81 | +9 | 349 |
| 1.300 | 5 % | 37.8 | 0.8 | 0.407 | 0.232 | 72 | 76 | +4 | 328 |
| 1.300 | 5 % | 54.0 | 0.85 | 0.407 | 0.232 | 72 | 116 | +44 | 499 |
| 1.300 | 5 % | 54.0 | 0.8 | 0.407 | 0.232 | 72 | 109 | +37 | 470 |
| 1.300 | 2 % | 37.8 | 0.85 | 0.442 | 0.197 | 61 | 81 | +20 | 412 |
| 1.300 | 2 % | 37.8 | 0.8 | 0.442 | 0.197 | 61 | 76 | +15 | 388 |
| 1.300 | 2 % | 54.0 | 0.85 | 0.442 | 0.197 | 61 | 116 | +55 | 589 |
| 1.300 | 2 % | 54.0 | 0.8 | 0.442 | 0.197 | 61 | 109 | +48 | 554 |

_job 02-rework: 153 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-03-BL-tmin-a -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: BL. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## BL. Persistent single fault from 1 s: DP with the rev 11b trip (item 5)

Trip cap 566.8 mA (R97 115 k / R98 90.9 k): I_th billed = trip max 566.53 + widening 1.705 + 100 µs latency 1.5 = **569.74 mA**; τ 29.761 ms (R10TAUIDX 0); P_CAP 1.28 W; OFF absorbing (≥ 360 ms, §H).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 569.7 mA, τ = τ max 29.761 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.7531 | PRE v 3.0 y 0 mA (36 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.7531 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.7831 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.7973 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.8039 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.8087 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.8081 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.8061 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.7959 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.7531 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.7531 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.7558 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.7558 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.7883 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.8017 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.8077 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.8082 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.8129 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.8068 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.7955 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.7558 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.7558 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.7572 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.7569 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.7935 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.8050 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.8103 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.8074 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.8128 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.8041 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.7945 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.7570 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.7569 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.7511 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.7509 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.7912 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.7996 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.8068 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.8035 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.8056 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.7976 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.7857 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.7509 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.7509 | PRE v 3.0 y 0 mA (31 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **4.8129 VA**.

## Keys

- R10-B-PHASE: 4.8129

_job 03-BL-tmin-a: 1395 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-04-BL-tmin-b -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: BL. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## BL. Persistent single fault from 1 s: DP with the rev 11b trip (item 5)

Trip cap 566.8 mA (R97 115 k / R98 90.9 k): I_th billed = trip max 566.53 + widening 1.705 + 100 µs latency 1.5 = **569.74 mA**; τ 29.761 ms (R10TAUIDX 0); P_CAP 1.28 W; OFF absorbing (≥ 360 ms, §H).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 569.7 mA, τ = τ max 29.761 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.7405 | PRE v 3.0 y 0 mA (19 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.7406 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.7753 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.7846 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.7976 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.7991 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.7969 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.7901 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.7843 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.7406 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.7406 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.7555 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.7555 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.7773 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.7902 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.8024 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.8084 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.8060 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.8139 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.8036 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.7555 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.7556 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.7566 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.7567 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.7829 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.7945 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.8054 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.8109 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.8079 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.8112 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.8006 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.7567 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.7567 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.7503 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.7503 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.7802 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.7919 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.7991 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.8075 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.8040 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.8045 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.7944 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.7503 | PRE v 3.0 y 0 mA (15 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.7503 | PRE v 3.0 y 0 mA (15 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **4.8139 VA**.

## Keys

- R10-B-PHASE: 4.8139

_job 04-BL-tmin-b: 664 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-05-BL-tmax-a -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: BL. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## BL. Persistent single fault from 1 s: DP with the rev 11b trip (item 5)

Trip cap 566.8 mA (R97 115 k / R98 90.9 k): I_th billed = trip max 566.53 + widening 1.705 + 100 µs latency 1.5 = **569.74 mA**; τ 30.641 ms (R10TAUIDX 2); P_CAP 1.28 W; OFF absorbing (≥ 360 ms, §H).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 569.7 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.7644 | PRE v 3.0 y 0 mA (36 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.7644 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.7943 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.8084 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.8150 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.8197 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.8188 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.8180 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.8080 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.7644 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.7644 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.7674 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.7674 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.7999 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.8133 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.8191 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.8193 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.8237 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.8190 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.8077 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.7674 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.7674 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.7687 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.7684 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.8049 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.8164 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.8216 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.8187 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.8239 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.8160 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.8070 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.7685 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.7684 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.7625 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.7623 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.8025 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.8109 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.8178 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.8145 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.8168 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.8095 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.7983 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.7623 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.7623 | PRE v 3.0 y 0 mA (32 s) |

Worst phase: φ_AC 0.250π, burst 90 ms: **4.8239 VA**.

## Keys

- R10-B-PHASE: 4.8239

_job 05-BL-tmax-a: 1394 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-06-BL-tmax-b -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: BL. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## BL. Persistent single fault from 1 s: DP with the rev 11b trip (item 5)

Trip cap 566.8 mA (R97 115 k / R98 90.9 k): I_th billed = trip max 566.53 + widening 1.705 + 100 µs latency 1.5 = **569.74 mA**; τ 30.641 ms (R10TAUIDX 2); P_CAP 1.28 W; OFF absorbing (≥ 360 ms, §H).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 569.7 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.7509 | PRE v 3.0 y 0 mA (36 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.7510 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.7856 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.7949 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.8077 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.8095 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.8089 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.8031 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.7984 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.7510 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.7510 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.7671 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.7672 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.7889 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.8018 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.8140 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.8196 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.8171 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.8249 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.8157 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.7672 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.7673 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.7681 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.7682 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.7943 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.8058 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.8168 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.8222 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.8192 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.8223 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.8126 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.7682 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.7682 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.7616 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.7617 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.7915 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.8032 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.8104 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.8185 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.8150 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.8156 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.8066 | PRE v 3.0 y 0 mA (31 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.7616 | PRE v 3.0 y 0 mA (32 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.7617 | PRE v 3.0 y 0 mA (32 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **4.8249 VA**.

## Keys

- R10-B-PHASE: 4.8249

_job 06-BL-tmax-b: 1389 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-07-D-ref -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: D. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| p: **retry enable: ceiling −100 mW, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s** | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| o: retry enable, ceiling −20 mW (rev 9 step, reference) | 794 ms | 3.19412 | +55.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| q: retry enable, no ceiling (WIN hold) | 794 ms | 3.22919 | +20.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| a: reference: no ceiling, no hold | 794 ms | 3.22919 | +20.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| k: retry enable, W = 100 ms (UX floor) | 100 ms | 3.19802 | +52.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-p: 3.17151
- R10-D-o: 3.19412
- R10-D-q: 3.22919
- R10-D-a: 3.22919
- R10-D-k: 3.19802

_job 07-D-ref: 1471 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-08-D-por -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: D. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 27370 runs at (33.0, 0.5, 0.8, 0.95), stage B 1512 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| h: **boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms** | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| l: boot / DU8, island POR at t_en + 3.0 s | 794 ms | 3.17093 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |
| m: boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| g: sensitivity: island POR at t_en + 0.10 s | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ 0 ms |
| n: S3 broken: island POR at the enable (b = 0) | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| i: boot / DU8, island POR at t_en + 1.5 s | 794 ms | 3.17077 | +79.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 4.0 ms, τ 132.0 ms, ψ -1 ms |
| j: boot / DU8, island POR at t_en + 2.0 s | 794 ms | 3.17081 | +79.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |

## Keys

- R10-D-h: 3.17069
- R10-D-l: 3.17093
- R10-D-m: 3.17069
- R10-D-g: 3.17151
- R10-D-n: 3.17151
- R10-D-i: 3.17077
- R10-D-j: 3.17081

_job 08-D-por: 1572 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-09-D-on-a -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: D. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| A: rev 11 gap 0.2 ms, island ON, W 0 ms, inrush 0.2 ms | 0 ms | 3.17452 | +75.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -8 ms |
| B: rev 11 gap 0.5 ms, island ON, W 347 ms, inrush 0.5 ms | 347 ms | 3.17590 | +74.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 168.0 ms, ψ -30 ms |
| C: rev 11 gap 1 ms, island ON, W 656 ms, inrush 1 ms | 656 ms | 3.18495 | +65.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| D: rev 11 gap 3 ms, island ON, W 792 ms, inrush 3 ms | 792 ms | 3.22289 | +27.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| E: rev 11 gap 10 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22181 | +28.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |

## Keys

- R10-D-A: 3.17452
- R10-D-B: 3.17590
- R10-D-C: 3.18495
- R10-D-D: 3.22289
- R10-D-E: 3.22181

_job 09-D-on-a: 792 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-10-D-on-b -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: D. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| F: rev 11 gap 30 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.21469 | +35.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |
| G: rev 11 gap 60 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.20474 | +45.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |
| I: rev 11 gap 100 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.19154 | +58.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |
| M: rev 11 gap 200 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.17151 | +78.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| z: RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off) | 0 ms | 3.18073 | +69.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |

## Keys

- R10-D-F: 3.21469
- R10-D-G: 3.20474
- R10-D-I: 3.19154
- R10-D-M: 3.17151
- R10-D-z: 3.18073

_job 10-D-on-b: 1462 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-11-D-off-a -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: D. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| J: rev 11 gap 0.2 ms, island off, W 0 ms, inrush 0.2 ms | 0 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| K: rev 11 gap 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| L: rev 11 gap 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| N: rev 11 gap 3 ms, island off, W 792 ms, inrush 3 ms | 792 ms | 3.19135 | +58.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |
| O: rev 11 gap 10 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19046 | +59.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |

## Keys

- R10-D-J: 3.17069
- R10-D-K: 3.17069
- R10-D-L: 3.17069
- R10-D-N: 3.19135
- R10-D-O: 3.19046

_job 11-D-off-a: 1097 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_

---

<!-- r11b-12-D-off-b -->
# H-VA-FAULT plan rev 11b numbers (va_rev11b.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA, ceiling onset 7.0 ms. Sections: D. Sections S2 / G2 / D2 reuse the rev 11a functions with the rev 11b constants (V_RA band, V_SD, R_PC path, I_UP).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| P: rev 11 gap 30 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18326 | +66.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |
| Q: rev 11 gap 60 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17320 | +76.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |
| R: rev 11 gap 100 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| S: rev 11 gap 200 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17069 | +79.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |

## Keys

- R10-D-P: 3.18326
- R10-D-Q: 3.17320
- R10-D-R: 3.17069
- R10-D-S: 3.17069

_job 12-D-off-b: 866 s on 4 cores, commit 6e1d5ff, run https://github.com/sslivins/thermostat/actions/runs/49493032236_
