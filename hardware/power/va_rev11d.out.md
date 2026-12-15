# H-VA-FAULT plan rev 11d: model output (va_rev11d.py, vadp_rs.py)

Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49548603979 (workflow power-models, job rev11d, 11 matrix jobs, all green) at commit 349b910. Python 3.12.8, numpy 2.1.3, numba 0.61.0. Each job section ends with its own job/commit/run line. **These are calculations, not measurements.**

---

<!-- r11d-01-calc -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: AT C F OV R RA S3 SD V2 W. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## S3. Normal states from 1 s at P_CAP 1.28 W with the Q162 conduction loss (sampled)

As §S2 (R_BP 76 mΩ, every supply × C / R_S corner × 2 burst phases), with Q162 billed 0.08 Ω at the buck input (I² R added to the bulk load).

| State | VA from 1 s without / **with Q162** | Margin to 3.25 | Bus min 17.5 VAC | vs V_RA fall max |
|---|---|---|---|---|
| E2 | 3.0180 / **3.0182** | +231.8 mVA | 14.61 V | +0.69 V |
| B10 | 3.1323 / **3.1325** | +117.5 mVA | 14.46 V | +0.54 V |
| D | 3.1743 / **3.1745** | +75.5 mVA | 14.46 V | +0.54 V |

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

V_SD = V_EB × 2 = **0.882–1.836 V** across the bypass. Stretch T_ST 13.6–51.8 ms; BP_DLY 5.9–44.4 ms; bypass turn-on ≤ 1.05 ms (Q_g 146 nC at ≥ 139 µA).

| Stress / level | Worst | Rating / threshold | Margin |
|---|---|---|---|
| Q154 V_CE (collector ≥ 0 V, emitter ≤ bridge crest 45.7 V; TVS residual see §Q2) | ≤ 45.7 V (≤ 77.4 V at a TVS clamp) | V_CEO 150 V | +104.3 V (+72.6 V) |
| Q154 V_EB reverse (bulk above bridge (+)), D159 clamp | ≤ 0.8 V | V_EBO 5 V | +4.2 V |
| D159 / R_B current (bulk 45.7 V, bridge 0 V: double fault only; healthy ≤ 2 body diodes) | ≤ 4.61 mA, R_B ≤ 0.21 W pulse | BAT54 200 mA; R_B 0805 0.125 W (pulse) | flag: continuous only with both bypass body diodes open |
| SD node into U164 (clamped to Z152 max 5.0 V + BAT54 0.32 V) | ≤ 5.32 V | V_I max 5.5 V (SN74LVC14A recommended) | **+0.18 V** |
| Clamp current into Z152 | ≤ 0.89 mA | Z152 zener (absorbs; rail rises ≤ r_z × I) | — |
| SD node high at a fire (bridge ≥ V_RA min 13.28 V) | ≥ 4.40 V | V_T+ max 3.6 V | +0.80 V |
| Healthy closed bypass: drop ≤ I_pk 5.51 A × R_BP 76 mΩ | ≤ 0.419 V | V_SD min 0.882 V | **+0.463 V** |
| Bypass on before BPF can clock | t_on ≤ 1.05 ms | BP_DLY min 5.9 ms | ×6 |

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

**Normal closure cannot clock BPF.** BPF_CLK needs BP_DLYs, which rises ≥ 5.9 ms after BP_CMD; the bypass conducts within 1.05 ms, after which the gap is the bypass drop (≤ 0.419 V < V_SD min). The buck EN pull-up is BP_DLYs itself, so the bulk carries no buck load until the bypass has conducted. Every path that opens the bypass (BP_OK, VRA_A, VRA_B, BPF) clears PERM, which drops BP_CMD and, through D158, BP_DLYs in ≤ 1 µs.

**Below 17.5 VAC** (a sag outside the line range) the invariant needs crest > V_RA max + V_SD max + δ + Δ_hc ≈ 19.0 V; a failed-open bypass may cycle there and latches at the first closure after the line returns to ≥ 17.5 VAC.

## SD-c. Rev 11c bypass numbers (SUM90P10-19L) and the rev 11b Q_g correction

| Item | Value | Bound | Margin |
|---|---|---|---|
| Gate current at V_GS 4.5 V (bulk ≥ V_RA fall min 13.28 V, 47 k − 100 k G–S, 1 %) | ≥ 139 µA | — | — |
| **SUM90P10 turn-on to V_GS 4.5 V** (Q_g max 146 nC at −4.5 V) | ≤ 1.05 ms | BP_DLY min 5.9 ms | **×5.6** |
| Same, billed to the full 10 V swing (Q_g max 326 nC at the rev 11b 95 µA, not needed: 4.5 V already meets R_BP) | ≤ 3.42 ms | BP_DLY min 5.9 ms | ×1.7 |
| Rev 11b SUD50P06-15 corrected (doc 68940: Q_g max 165 nC at −10 V, rev 11b method) | ≤ 1.73 ms (rev 11b printed 0.63 ms from 60 nC) | BP_DLY min 5.9 ms | ×3.4: rev 11b conclusion held |
| Healthy closed bypass drop (I_pk 5.51 A × R_BP 76 mΩ) | ≤ 0.419 V | V_SD min 0.882 V | **+0.463 V** (11b +0.551 V) |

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
| no Q162, EN ignored | state D (bursts + inrush) | 7.51 VA (33.0 VAC, C ×1.2) | +8.99 | 5.587 VA (20.0 VAC, C ×1.2) | -0.487 |
| no Q162, EN ignored | B10 burst level continuous | 17.33 VA (33.0 VAC, C ×1.2) | -0.83 | 17.293 VA (33.0 VAC, C ×1.2) | -12.193 |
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

**No nuisance re-arm at 17.5 VAC.** Bus minimum ≥ 14.46 V (§S2) vs V_RA falling max 13.92 V.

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

## V2. Transient envelope: every part exposed in any switching state vs the selected TVS (item 1)

**D5 (terminal TVS) → Littelfuse SMBJ48CA** (the same part as D6): V_BR 53.3–58.9 V, V_C 77.4 V at I_PP 7.8 A. Off at the 33 VAC + 10 % crest: V_BR min 53.3 V vs 51.3 V (+2.0 V). SMBJ45CA (V_BR min 50.0 V) would conduct at that crest: rejected. Worst residuals: terminals (C_IN, bridge reverse) **77.4 V**; bridge (+) / bulk V_C − 2 V_D min = **76.4 V**. Rule: rating − worst ≥ 20 V for every part in any switching state (bypass open or closed, precharge on or off, buck on or off, BPF latched).

| Part | Node | Rating | Worst (V) | Headroom | Note |
|---|---|---|---|---|---|
| D5 / D6 SMBJ48CA | terminals | clamp (V_BR min 53.3 V) | — | — | the clamp itself; stand-off checked above |
| C_IN 0.22 µF X7R | terminals | 100 V | 77.4 | **+22.6 V** | MISC37 (rev 11b) |
| Bridge MBRS2H100 (reverse) | terminals | 100 V V_RRM | 77.4 | **+22.6 V** | unchanged |
| Q150a / Q150b SUM90P10-19L | bridge (+) – bulk | −100 V | 76.4 | **+23.6 V** | bypass open: full V_DS (rev 11c) |
| Q158 DMP10H400SE | bridge (+) – R_PC | −100 V | 76.4 | **+23.6 V** | precharge off (BPF or PERM) |
| **Q162 SQD40P10-40L_GE3** | bulk – buck VIN | −100 V | 76.4 | **+23.6 V** | **rev 11d** (was DMP10H400SE); V_DS ≤ bulk − clamp min ≤ 29.6 V in the clamp |
| Q151 Q156 Q157 Q159 Q160 Q163 BSS123 | bulk / gate nets | 100 V | 76.4 | **+23.6 V** | unchanged |
| Q154 / **Q164** MMBT5401 | bridge (+) / bulk | 150 V V_CEO | 76.4 | **+73.6 V** | Q164 new (OV clamp) |
| **Q165** MMBT5551 | Q164 base net | 160 V V_CEO | 76.4 | **+83.6 V** | new (OV clamp) |
| D150–D161 BAT54 (Z152 side) | ≤ Z152 + V_F | 30 V | 5.3 | **+24.7 V** | logic side only |
| C150 GRM3195C2A683 (bypass snubber / gate) | bulk | 100 V | 76.4 | **+23.6 V** | unchanged |
| **C_BULK EEVFK2A331M** | bulk | 100 V (surge 125 V) | 76.4 | **+23.6 V** | **rev 11d** (was EEUFR1J331 63 V: -13.4 V) |
| **LMR38020 VIN** (behind the Q162 OV clamp) | buck VIN ≤ clamp max | 80 V operating (85 V abs) | 55.9 | **+24.1 V** | **rev 11d** (unclamped: +3.6 V) |
| Buck input ceramics (MISC2) 100 V X7R 1206 | buck VIN | 100 V | 55.9 | **+44.1 V** | unchanged |
| Z160 BZX84-B51 + 1 k + 10 k | buck VIN | zener; I ≤ 0.2 mA | — | — | sense only |
| **Resistors on bulk / bridge nets → 0805 150 V** (U156 1 M tops, Q150/Q158/Q162 47 k gate, Z152 22 k feed, R_PK 261 k, Q154 R_B 10 k, Q164 22 k / 47 k, SD 47 k) | bulk / bridge (+) | 150 V (0805 Yageo RC) | 76.4 | **+73.6 V** | 0603 (75 V) would be -1.4 V |
| R_PC 2 × 22 Ω 2512 | bridge (+) – bulk | 200 V (2512) | 76.4 | **+123.6 V** | unchanged |
| U156a / U156b SENSE (1 M / 30.9 k) | divided bulk | TPS3808 SENSE 6.5 V abs | 2.3 | **+4.2 V** | unchanged |
| Z152 logic rail (BZX84C4V7, 22 k feed) | ≤ 5.32 V | SN74LVC 6.5 V abs / 5.5 V rec. | 5.3 | **+0.2 V** | ≥ 20 V rule not applicable (clamped logic; rec. max shown) |

**Smallest headroom on the ≥ 20 V rule: +22.6 V.** SENSE and Z152 rows are clamped low-voltage nets (rated against their own abs max).

C_BULK ripple bound: I_C,rms ≤ I_in,rms + I_load ≤ 5.1 VA / 17.5 V (291 mA, the persistent-fault ceiling) + 2.75 W / 13.28 V (207 mA) = **498 mA** vs EEVFK2A331M rated ripple 120 Hz (LCSC listing 687.8 mA [verify Panasonic FK table at 105 °C]). Footprint 18 × 16.5 mm SMD (was radial 10 × 20): mech / #10 to place.

## OV. Q162 linear over-voltage clamp for the 80 V buck input (item 1)

```
Q162 SQD40P10-40L (P): S = bulk, D = LMR38020 VIN; G–S 100 k ‖ Z154 MMBZ5242B; G → 47 k → Q163 BSS123 (gate = BP_DLYs)  [rev 11b]
Z160 BZX84-B51: K = VIN, A → R_B 1 k → Q165 base; R_BE 10 k (Q165 B–E)
Q165 MMBT5551 (NPN 160 V): E = GND, C → 22 k → Q164 base
Q164 MMBT5401 (PNP 150 V): E = bulk (= Q162 S), B–E 47 k, C → Q162 G
VIN > V_Z + V_BE → Q165 → Q164 pulls the Q162 gate to its source → VIN regulated (linear); off below the threshold
```

| Quantity | Value | Basis |
|---|---|---|
| Clamp max (VIN) | **55.94 V** | V_Z max 52.0 V + 45 K × S_Z max 57.2 mV/K + V_BE max 0.75 V + R_B drop + overshoot 0.5 V (stacked, not temperature-consistent: conservative) |
| Clamp min (VIN) | **46.83 V** | V_Z min 50.0 V − 45 K × 57.2 mV/K − knee 1.0 V [verify] + V_BE min 0.4 V |
| Buck VIN headroom | **+24.1 V** vs 80 V | ≥ 20 V rule |
| Inactive at the highest line | bulk ≤ 45.67 V at 33 VAC (V_D min) vs clamp min 46.83 V: **+1.16 V** | the DP / State D corners see no clamp loss |
| 33 VAC + 10 % (36.3 VAC, outside the VA corners) | bulk ≤ 50.3 V | may regulate: Q162 drops the excess (≤ 1 W class, below) — a loss, not a hazard |
| Zener current at the clamp | ≤ 120 µA (R_BE 10 k + Q165 base for ≤ 3.5 mA collector, h_FE ≥ 80) | below the 2 mA test point: V_Z ≤ spec max |
| Overshoot estimate | bulk dV/dt ≤ (76.4 − 50.0) / R_S min 7.79 Ω / C min 264 µF = 12.8 V/ms × Q162 gate slew ≤ Q_g 96 nC / 10 mA = 9.6 µs → 0.12 V | billed 0.5 V |
| Q162 dissipation in the clamp | ≤ (76.4 − 46.8) V × 59 mA = **1.73 W** for ≤ 258 ms (bulk C max decaying from the residual under the load) → ≤ 0.45 J | TO-252 SOA at 30 V / 0.1 A / 0.3 s [verify Vishay SOA]; sustained over-voltage beyond the TVS is out of scope |
| Single faults | Z160 / Q165 / Q164 open → clamp absent (latent; P-OV1 bench); Q164 C–E short or Q165 short → Q162 held off → buck off → **dark**; Z160 short → Q165 on → dark | fail-dark or latent |

Loop stability (Q162 C_iss 4.4 nF with 47 k / Q164 drive) is a bench / SPICE item (P-OV1); no credit is taken for regulation accuracy, only for the max above.

## AT. Fail-dark one-attempt invariant, made structural (item 2)

```
Fix A  U169 SN74LVC1G08 (Z152): Q160 gate = PERM̅ ∧ BPF̅   (U161a Q̅, U161b Q̅; 100 k pull-down on the BPF̅ input)
       Q158 (the only bulk feed while the bypass is open) is on only while PERM is clear AND BPF is clear.
U170   SN74LVC1G74 (Z152) abort latch: D = D_OK̅, CLK = BP_DLYs̅ (U167a), CLR̅ = Z152 POR, PRE̅ = 1; Q̅ → U161b PRE̅
       D_OK̅ = U164 spare Schmitt inverter of BP_DLYs → 100 k → 1 µF (reset: BAT54 D162 + 1 k into BP_DLYs low)
       → a closure that is aborted (BP_DLYs falls) within T_ok of its rise sets BPF.
```

**Structural statement.** With BPF latched: (1) Q160 gate = 0 → Q158 off regardless of PERM; (2) D156 holds PERM clear → CHAIN_A / CHAIN_B off → bypass open; (3) BP_CMD = BP_OK ∧ PERM = 0 → BP_DLYs = 0 → Q162 off and the buck EN pulled low (also by Q153). The bulk has no feed path: the bypass P-FETs are back-to-back (no body-diode path) and the Q158 body diode points bulk → bridge. A VRA clear, a VRA release, a PERM clock, a BP_DLYs edge or any onset phase changes none of (1)–(3). BPF clears only on Z152 POR (AC removed: the line-fed Z152 rail below its POR threshold for longer than its hold-up).

| U170 timing | Value | Basis |
|---|---|---|
| T_ok (closure → D_OK̅ low) | **26.8–201.7 ms** | 100 k 1 % × 1 µF ±10 %, V_T+ 1.3–3.6 V, V_OH 4.3–5.0 V |
| D_OK̅ stable after the BP_DLYs fall (hold at the CLK edge) | ≥ 0.61 ms | node from ≥ V_T+ max through 1 k + BAT54 to V_T− max; LVC1G74 t_h is ns |
| Node reset after the fall | ≤ 3.3 ms | vs re-arm ≥ U156 t_d min 12 ms + T_ST min 13.6 ms |
| U156 → PERM clear → BP_DLYs fall | ≤ 1 µs after VRA asserts (D158 fast fall) | rev 11b |

### In-service failure at the loaded trough (reviewer's case)

The bypass fails open at the worst onset phase: the bulk at its loaded trough **14.42 V** at 17.5 VAC (any earlier onset in the decay follows the same trajectory to this trough; an onset while the bypass conducts fires SD at once). The bridge then rises past the unfed bulk; SD fires at bridge − bulk ≥ V_SD + δ; BPF clocks 50 µs later (billed). Load on the unfed bulk up to 2.749 W (TX-burst level + Q162 0.08 Ω) + branch inrush 1.719 W for 3 ms at any of 5 offsets + leak 2 mA; V_SD min/max, V_D min/max, C min/max (160 runs, 20,000 steps per cycle).

| Quantity | Value |
|---|---|
| Lowest bulk when BPF clocks | **14.040 V** (V_SD 1.836, V_D 1.0, C 264 µF, p 2.75 W, inrush 0 ms) |
| V_RA fall max (U156 could clear PERM first below this) | 13.92 V |
| **Margin** | **+0.116 V** (SD latches BPF before VRA) |
| SD fires after the onset | ≤ 0.27 ms |
| Model loaded trough at 17.5 VAC with the rev 11d Q162 (§S3 bus min) | 14.46 V |
| Critical trough (margin 0) | 14.31 V: a lower trough can let VRA win once |

Model loaded trough at 17.5 VAC 14.46 V vs critical 14.31 V: **in range the in-service failure latches BPF directly (no re-attempt)**.

If VRA wins (a trough below the critical value: a sag, or the lowest in-range corner if flagged above), PERM clears with BPF clear: **one** precharge attempt follows (an admitted re-arm event, bounded by the §F first-second envelope). Its closure then hits a failed-open bypass from the start: SD fires before VRA by the rev 11b temporal invariant (§SD, in range), or U170 sets BPF if the abort comes within T_ok min 26.8 ms. Either way BPF latches and Fix A holds it.

### Residual repeated attempts (only with a failed-open bypass AND a line below the range)

The after-closure invariant (§SD) needs crest min > V_RA max + V_SD max + δ + Δ_hc: it holds for every line ≥ **17.25 VAC** (17.5 VAC margin +0.51 V). Below that, with a failed-open bypass, a closure whose abort comes later than T_ok can re-arm. Bound per attempt and for any number of attempts: the only line current is the precharge through R_PC min path 49.3 Ω (source 0 Ω) from a bulk ≥ 0 V plus I_UP, so I_rms ≤ crest / R + I_UP and **VA ≤ 17.25 VAC × (23.40 V / 49.3 Ω + 9.39 mA) = 8.35 VA** in any window, at any attempt rate, onset phase or sag shape. Vs the 16.5 VA event envelope: +8.15 VA. It is not a persistent-fault state in the line range (≥ 17.5 VAC the first closure latches). Spacing for the record: ≥ T_ok min + U156 t_d min + T_ST min + T_DLY min = 58 ms per attempt.

### Single faults on the new parts and the BP_DLYs rows

| Fault | Outcome | From 1 s |
|---|---|---|
| **BP_DLYs stuck high** (U167 out, D158 short) | Q162 on and buck EN pull-up live from POR; bulk loaded through R_PC; BPF_CLK = SD_HI ∧ BP_DLYs latches at the first SD (§F, rs-patched sim). **Fix A then holds Q158 off**: rev 11c re-enabled precharge through PERM clear (D156), now nothing feeds the bulk | I_UP only: ≤ 0.310 VA (33 VAC) |
| BP_DLYs stuck low | Q162 off, buck EN low: never runs | dark (precharge then I_UP) |
| U169 out stuck low / BPF̅ input open (100 k → 0) | Q158 never on: no precharge | dark |
| U169 out stuck high | = Q160 / Q158 shorted (rev 11b row): R_PC stays in parallel; latent; with a second fault (failed-open bypass) precharge continues behind BPF | latent → bench P-ATT (Q158 off with BPF set) |
| U170 Q̅ stuck low / D_OK̅ stuck high / C_OK short | BPF set at POR or at any abort after a closure → dark until AC removed (nuisance-dark, safe) | dark |
| U170 Q̅ stuck high / D_OK̅ stuck low / C_OK open / U170 CLR̅ stuck low | U170 inert: falls back to the SD path (§SD invariant in range) + Fix A | latent → bench P-ATT |
| Z152 POR stuck released (never clears) | BPF / U170 may power up set → dark | dark |

**Trade-off (lead ruling requested).** U170 also latches on a *legitimate* abort within T_ok max 202 ms of a closure: a sag below V_RA (bulk < 13.28 V) or an AC dropout shorter than the Z152 hold-up. The unit then stays dark until AC is removed (user power-cycle; at Sun Peaks body-off-plate). Without U170 the invariant still holds structurally after BPF (Fix A) and in range (SD before VRA); U170 only removes the below-range re-attempts, which are already bounded above.

## C. Cost and parts delta (frozen estimator, live bom-v0.csv)

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints | added parts |
|---|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 | 26 |
| rev 11c | +171.37 | +85.68 | +47.27 | +30.23 | 90 → 119 | 375 | 75 |
| **rev 11d** | +188.75 | +94.38 | +52.01 | +33.35 | 90 → 122 | 421 | 81 |

(Rev 11c check against the rev 11c estimator: +171.37 / +85.68 / +47.27 / +30.23, unique 119.)

| Rev 11d vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +126.06 | +63.03 | +39.40 | +26.40 |
| rev 11c | +17.39 | +8.69 | +4.74 | +3.12 |

| Line | Ref | MPN | Block | p10 | p100 | src |
|---|---|---|---|---|---|---|
| R11A-2 | Q154,Q164 | MMBT5401LT1G | Q154 bypass-gap sensor; Q164 Q162 OV-clamp gate pull (PNP 150 V; LCSC C21488 72,466) | 0.0372 | 0.0372 | jlc |
| R11A-6 | D152,D154,D155,D156,D157,D158,D159,D160,D161,D162 | BAT54,215 | D152 VRA_B buck hold; D154/D155/D156 PERM CLR wired-AND (VRA_B, BP_OK, BPF); D157 SD clamp; D158 BP_DLY fast fall; D159 Q154 E-B clamp; D160/D161 stretch diode-OR; D162 U170 D_OK RC fast reset (LCSC C85084 18,512) | 0.0177 | 0.0177 | jlc |
| R11B-2 | Q158 | DMP10H400SE-13 | Q158 R_PC series switch (-100 V; LCSC C156277 8,622) | 0.4077 | 0.3017 | jlc |
| R11D-1 | Q162 | SQD40P10-40L_GE3 | LMR38020 VIN series switch + OV clamp pass element (-100 V, 48 mOhm at -4.5 V; LCSC C141570 1,865) | 1.2588 | 0.9327 | jlc |
| R11D-2 | C_BULK | EEVFK2A331M | bulk 330 uF 100 V SMD 18 x 16.5 (LCSC C178734 620) | 2.524 | 1.981 | jlc |
| R11D-3 | D5 | SMBJ48CA | terminal TVS (V_BR 53.3-58.9, V_C 77.4 V; LCSC C151264 3,503) | 0.1559 | 0.1315 | jlc |
| R11D-4 | Z160 | BZX84-B51,215 | Q162 OV-clamp reference 51 V 2 % (LCSC C550925 2,968) | 0.0239 | 0.0239 | jlc |
| R11D-5 | Q165 | MMBT5551LT1G | OV-clamp NPN 160 V (LCSC C41095 872,701) | 0.0185 | 0.0185 | jlc |
| R11D-6 | MISC38 | rev 11d passives | OV clamp 1 k + 10 k + 22 k + 47 k; U170 RC 100 k + 1 uF + 1 k; U169 BPF_N 100 k pull-down; U169 / U170 decap 2 x 100 nF; ~14 bulk-side resistors 0603 -> 0805 150 V (delta) | 0.06 | 0.04 | est |

Quantity changes on existing lines (vs base): {'SN74LVC1G74DCUR': 6, 'SN74LVC1G08DBVR': 4, 'SN74LVC1G11DBVR': 3, 'SN74HC165PWR': 1, 'SN74LVC1G17DBVR': 1, 'TPS3808G01DBVR': 4, 'EEUFR1J331': -1, 'SMBJ45CA': -1}. Stock / price: LCSC public library, hardware/bom/evidence/jlc-r11d-*.json (2026-12-15 05:04–05:08 PST; reference price, not a purchase path).

| Sourcing (rev 11d) | LCSC 2026-12-15 PST | Note |
|---|---|---|
| LMR38020FSDDAR (U1, FPWM + spread spectrum) | C5219334: **0** | **hold (unchanged)**. FPWM alternates: LMR38020FDDAR (FPWM, no spread spectrum) C5149193: 17 (thin); LMR38020SDDAR (PFM, not FPWM) C3192337: 15,672 is NOT a drop-in for the FPWM requirement. No 100 V FPWM buck adopted (the OV clamp fixes the voltage) |
| EEVFK2A331M (C_BULK) | C178734: 620 | alternates 100 V 330 µF: Rubycon 100ZLH330MEFC12.5X35 C1498065: 1,152 (radial 12.5 × 35: height!) |
| SQD40P10-40L_GE3 (Q162) | C141570: 1,865 | alt SUD50P10-43L / DMP10H400SK3 (re-bill R) |
| BZX84-B51,215 (Z160) | C550925: 2,968 | alt BZX84-C51,215 C503567: 3,003 (wider: re-run §OV) |
| TPS3808G01DBVR | C19653: 0 | unchanged hold (rev 11c) |

## Keys

- R11D-ENV-MIN: +22.6
- R11D-V-BUS: 76.4
- R11D-CBULK-RIPPLE: 498
- R11D-OV-CLAMP: 46.83-55.94
- R11D-OV-BUCK-HEADROOM: +24.1
- R11D-OV-INACTIVE-33: +1.16
- R11D-TOK: 26.8-201.7
- R11D-RACE-TROUGH: +0.116
- R11D-RACE-CRIT: 14.31
- R11D-RACE-INRANGE: direct latch
- R11D-ATT-VLINE: 17.25
- R11D-ATT-VA: 8.35
- R11D-BPDLY-HI-FROM1: 0.310
- R11D-COST: +188.75 / +94.38 / +52.01 / +33.35
- R11D-COST-VS-R8: +126.06 / +63.03 / +39.40 / +26.40
- R11D-COST-VS-R11C: +17.39 / +8.69 / +4.74 / +3.12
- R11D-UNIQUE: 122 (rev 11c 119, rev 8 105)
- R11D-PARTS: 81 (rev 11c 75, rev 8 26)
- (11b fn) R11B-S3-E2: 3.0182
- (11b fn) R11B-S3-B10: 3.1325
- (11b fn) R11B-S3-D: 3.1745
- (11b fn) R11B-SD-VI: +0.18
- (11b fn) R11B-SD-CLOSED: +0.463
- (11b fn) R11B-RACE-MARGIN: +0.51
- (11b fn) R11B-RACE-SAMPLED: +2.11
- (11b fn) R11B-ZERO-LOAD-T: 31
- (11b fn) R11B-CLOSURE: 0.506
- (11b fn) R11B-FL-HELD: 1.94
- (11b fn) R11B-FL-RAIL: 2.78
- (11b fn) R11B-F-INTACT: 9.97
- (11b fn) R11B-LP-NOQ162-F1: 17.33
- (11b fn) R11B-LP-NOQ162-FROM1: 17.293
- (11b fn) R11B-LP-BPDLY-F1: 5.89
- (11b fn) R11B-F-WORST: 11.88
- (11b fn) R11B-VRA: 13.28-13.92/14.34
- (11b fn) R11B-G2-TASSERT-LIMIT: 2 ms
- (11b fn) R11B-ONSET-NEED: 6.0
- (11b fn) R11B-ONSET-BILLED: 7.0
- (11c fn) R11C-BP-ON: 1.05
- (11c fn) R11C-SD-CLOSED: +0.463

_job 01-calc: 26 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-03-BL-tmin-a -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: BL. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## BL. Persistent single fault from 1 s: DP with the rev 11c trip and the Q162 series loss (item 3)

Divider R97 14.9 k / R98 12.1 k; I_th billed **572.30 mA**; τ 29.761 ms (R10TAUIDX 0); P_CAP 1.28 W. **DP kernel vadp_rs: Q162 0.08 Ω between the bulk and the buck input** (buck input current solves i (v − i R) = P / η); R_BP not added to the bulk path (adding it lowers VA by ~5 mVA at the controlling points: conservative). Margin target ≥ 250 mVA under 5.1 VA (worst ≤ 4.850).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 572.3 mA, τ = τ max 29.761 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.7710 | PRE v 3.0 y 0 mA (35 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.7710 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.7994 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.8139 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.8209 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.8261 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.8258 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.8242 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.8139 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.7710 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.7710 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.7744 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.7744 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.8054 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.8192 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.8256 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.8264 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.8314 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.8257 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.8142 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.7744 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.7744 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.7752 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.7750 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.8101 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.8219 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.8277 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.8251 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.8308 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.8223 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.8127 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.7750 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.7750 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.7686 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.7684 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.8074 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.8162 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.8237 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.8207 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.8231 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.8153 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.8035 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.7684 | PRE v 3.0 y 0 mA (30 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.7684 | PRE v 3.0 y 0 mA (30 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **4.8314 VA**.

## Keys

- R10-B-PHASE: 4.8314

_job 03-BL-tmin-a: 1324 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-04-BL-tmin-b -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: BL. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## BL. Persistent single fault from 1 s: DP with the rev 11c trip and the Q162 series loss (item 3)

Divider R97 14.9 k / R98 12.1 k; I_th billed **572.30 mA**; τ 29.761 ms (R10TAUIDX 0); P_CAP 1.28 W. **DP kernel vadp_rs: Q162 0.08 Ω between the bulk and the buck input** (buck input current solves i (v − i R) = P / η); R_BP not added to the bulk path (adding it lowers VA by ~5 mVA at the controlling points: conservative). Margin target ≥ 250 mVA under 5.1 VA (worst ≤ 4.850).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 572.3 mA, τ = τ max 29.761 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.7580 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.7581 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.7913 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.8010 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.8143 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.8163 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.8148 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.8084 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.8026 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.7581 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.7581 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.7741 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.7742 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.7940 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.8074 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.8199 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.8263 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.8243 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.8326 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.8225 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.7742 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.7742 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.7746 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.7747 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.7992 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.8111 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.8224 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.8283 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.8257 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.8292 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.8189 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.7748 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.7747 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.7678 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.7678 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.7962 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.8082 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.8157 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.8245 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.8213 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.8220 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.8122 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.7677 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.7678 | PRE v 3.0 y 0 mA (26 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **4.8326 VA**.

## Keys

- R10-B-PHASE: 4.8326

_job 04-BL-tmin-b: 1172 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-05-BL-tmax-a -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: BL. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## BL. Persistent single fault from 1 s: DP with the rev 11c trip and the Q162 series loss (item 3)

Divider R97 14.9 k / R98 12.1 k; I_th billed **572.30 mA**; τ 30.641 ms (R10TAUIDX 2); P_CAP 1.28 W. **DP kernel vadp_rs: Q162 0.08 Ω between the bulk and the buck input** (buck input current solves i (v − i R) = P / η); R_BP not added to the bulk path (adding it lowers VA by ~5 mVA at the controlling points: conservative). Margin target ≥ 250 mVA under 5.1 VA (worst ≤ 4.850).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 572.3 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.7823 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.7823 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.8106 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.8251 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.8320 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.8372 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.8366 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.8360 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.8260 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.7823 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.7823 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.7861 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.7861 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.8170 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.8307 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.8369 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.8376 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.8422 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.8378 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.8264 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.7861 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.7861 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.7867 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.7864 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.8214 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.8333 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.8389 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.8364 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.8420 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.8342 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.8252 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.7865 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.7864 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.7801 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.7799 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.8187 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.8275 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.8348 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.8317 | PRE v 3.0 y 0 mA (27 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.8343 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.8271 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.8160 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.7798 | PRE v 3.0 y 0 mA (26 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.7799 | PRE v 3.0 y 0 mA (26 s) |

Worst phase: φ_AC 0.125π, burst 90 ms: **4.8422 VA**.

## Keys

- R10-B-PHASE: 4.8422

_job 05-BL-tmax-a: 1175 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-06-BL-tmax-b -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: BL. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## BL. Persistent single fault from 1 s: DP with the rev 11c trip and the Q162 series loss (item 3)

Divider R97 14.9 k / R98 12.1 k; I_th billed **572.30 mA**; τ 30.641 ms (R10TAUIDX 2); P_CAP 1.28 W. **DP kernel vadp_rs: Q162 0.08 Ω between the bulk and the buck input** (buck input current solves i (v − i R) = P / η); R_BP not added to the bulk path (adding it lowers VA by ~5 mVA at the controlling points: conservative). Margin target ≥ 250 mVA under 5.1 VA (worst ≤ 4.850).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 572.3 mA, τ = τ max 30.641 ms, I_OS max 449 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1556 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.7685 | PRE v 3.0 y 0 mA (43 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.7686 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.8017 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.8113 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.8245 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.8266 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.8267 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.8213 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.8167 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.7686 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.7686 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.7858 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.7859 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.8056 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.8189 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.8315 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.8376 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.8354 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.8436 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.8345 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.7858 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.7859 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.7861 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.7862 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.8106 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.8225 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.8338 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.8396 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.8370 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.8403 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.8308 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.7862 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.7862 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.7792 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.7792 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.8075 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.8195 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.8270 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.8355 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.8324 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.8332 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.8242 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.7792 | PRE v 3.0 y 0 mA (38 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.7792 | PRE v 3.0 y 0 mA (38 s) |

Worst phase: φ_AC 0.625π, burst 95 ms: **4.8436 VA**.

## Keys

- R10-B-PHASE: 4.8436

_job 06-BL-tmax-b: 1670 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-07-D-ref -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| p: **retry enable: ceiling −100 mW, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s** | 794 ms | 3.17173 | +78.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| o: retry enable, ceiling −20 mW (rev 9 step, reference) | 794 ms | 3.19436 | +55.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| q: retry enable, no ceiling (WIN hold) | 794 ms | 3.22943 | +20.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| a: reference: no ceiling, no hold | 794 ms | 3.22943 | +20.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| k: retry enable, W = 100 ms (UX floor) | 100 ms | 3.19825 | +51.7 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-p: 3.17173
- R10-D-o: 3.19436
- R10-D-q: 3.22943
- R10-D-a: 3.22943
- R10-D-k: 3.19825

_job 07-D-ref: 961 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-08-D-por -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 27370 runs at (33.0, 0.5, 0.8, 0.95), stage B 1512 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| h: **boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms** | 794 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| l: boot / DU8, island POR at t_en + 3.0 s | 794 ms | 3.17114 | +78.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |
| m: boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s | 794 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| g: sensitivity: island POR at t_en + 0.10 s | 794 ms | 3.17173 | +78.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ 0 ms |
| n: S3 broken: island POR at the enable (b = 0) | 794 ms | 3.17173 | +78.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| i: boot / DU8, island POR at t_en + 1.5 s | 794 ms | 3.17098 | +79.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 4.0 ms, τ 132.0 ms, ψ -1 ms |
| j: boot / DU8, island POR at t_en + 2.0 s | 794 ms | 3.17102 | +79.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 30.0 ms, ψ -4 ms |

## Keys

- R10-D-h: 3.17090
- R10-D-l: 3.17114
- R10-D-m: 3.17090
- R10-D-g: 3.17173
- R10-D-n: 3.17173
- R10-D-i: 3.17098
- R10-D-j: 3.17102

_job 08-D-por: 3162 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-09-D-on-a -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| A: rev 11 gap 0.2 ms, island ON, W 0 ms, inrush 0.2 ms | 0 ms | 3.17473 | +75.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -8 ms |
| B: rev 11 gap 0.5 ms, island ON, W 347 ms, inrush 0.5 ms | 347 ms | 3.17611 | +73.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 168.0 ms, ψ -30 ms |
| C: rev 11 gap 1 ms, island ON, W 656 ms, inrush 1 ms | 656 ms | 3.18517 | +64.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| D: rev 11 gap 3 ms, island ON, W 792 ms, inrush 3 ms | 792 ms | 3.22313 | +26.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| E: rev 11 gap 10 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22205 | +28.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |

## Keys

- R10-D-A: 3.17473
- R10-D-B: 3.17611
- R10-D-C: 3.18517
- R10-D-D: 3.22313
- R10-D-E: 3.22205

_job 09-D-on-a: 1245 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-10-D-on-b -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| F: rev 11 gap 30 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.21493 | +35.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |
| G: rev 11 gap 60 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.20497 | +45.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |
| I: rev 11 gap 100 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.19177 | +58.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 0.0 ms, τ 195.0 ms, ψ -4 ms |
| M: rev 11 gap 200 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.17173 | +78.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -500 ms |
| z: RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off) | 0 ms | 3.18094 | +69.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |

## Keys

- R10-D-F: 3.21493
- R10-D-G: 3.20497
- R10-D-I: 3.19177
- R10-D-M: 3.17173
- R10-D-z: 3.18094

_job 10-D-on-b: 1681 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-11-D-off-a -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| J: rev 11 gap 0.2 ms, island off, W 0 ms, inrush 0.2 ms | 0 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| K: rev 11 gap 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| L: rev 11 gap 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| N: rev 11 gap 3 ms, island off, W 792 ms, inrush 3 ms | 792 ms | 3.19157 | +58.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 7.0 ms, τ 195.0 ms, ψ -500 ms |
| O: rev 11 gap 10 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19068 | +59.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |

## Keys

- R10-D-J: 3.17090
- R10-D-K: 3.17090
- R10-D-L: 3.17090
- R10-D-N: 3.19157
- R10-D-O: 3.19068

_job 11-D-off-a: 1235 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

<!-- r11d-12-D-off-b -->
# H-VA-FAULT plan rev 11d numbers (va_rev11d.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.28 W, RILIM 66.5 k, I_OS max 448.7 mA. Sections: D. Rev 11b / 11c sections are re-run through va_rev11c with the rev 11d changes: Q162 SQD40P10-40L billed 0.08 Ω (S3 rows; rework.sim patched with the series-R load for §F and State D; DP kernel vadp_rs), R_BP 76 mΩ. Rev 11b / 11c prose that names DMP10H400SE for Q162, SMBJ45CA or EEUFR1J331 refers to the rev 11d parts of §V2.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| P: rev 11 gap 30 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18348 | +66.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |
| Q: rev 11 gap 60 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17342 | +76.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 1.0 ms, τ 192.0 ms, ψ -500 ms |
| R: rev 11 gap 100 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| S: rev 11 gap 200 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.17090 | +79.1 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |

## Keys

- R10-D-P: 3.18348
- R10-D-Q: 3.17342
- R10-D-R: 3.17090
- R10-D-S: 3.17090

_job 12-D-off-b: 912 s on 4 cores, commit 349b910, run https://github.com/sslivins/thermostat/actions/runs/49548603979_

