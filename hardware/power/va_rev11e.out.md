# H-VA-FAULT plan rev 11e: model output (va_rev11e.py, vadp_rs.py)

Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49613891121 (workflow power-models, job rev11e, 16 matrix jobs, all green) at commit 8d29cda. Each job section ends with its own job/commit/run line. **These are calculations, not measurements.**

---

<!-- r11e-01-calc -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: AUX C CNT F H2 OV2 PC R RA S3 SAG SD W Z. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## AUX. Aux currents at datasheet maximum (item 3)

Bulk side at 45.67 V (33 VAC, V_D min):

| Load | Rev 11d as drawn | Rev 11e |
|---|---|---|
| Q150a / Q150b gate drive | 2 × 47 k feed (rev 11d) = 1.473 mA | MMDT5551 dual sink, R_E 27.0 k 1 %, V_B ≤ 3.509 V: 0.229 mA |
| Q162 gate drive | 47 k / G–S 100 k ‖ 11.4 V: 0.736 mA | 470 k / G–S 1 M ‖ 11.4 V: 0.074 mA |
| U156a / U156b dividers (2 × 1.0309 M) | 0.089 mA | same |
| OV cutoff divider 3.32 M + 78.7 k (rev 11e) | — (rev 11d linear clamp: Z160 off below 46.8 V) | 0.0136 mA |
| C_BULK leakage EEVFK2A331M (0.01 CV at rated V) | 0.330 mA | same |
| D5 I_R + Q166 I_DSS (bleeder off) | 0.015 mA (TVS) | 0.015 mA |
| PF divider allowance (#9: ≥ 1 MΩ) | 0.050 mA | same |
| **Total** | **2.693 mA = 123.0 mW** | **0.800 mA = 36.5 mW** |

Saved on the bulk: **86.5 mW**; rail pull-downs (UI_ALLOW, CLR_ARM 4.7 k → 47 k; BL_PERMIT 10 k → 100 k): P_ADD 10.2 → 4.3 mW, **5.9 mW** (rail). Total (C) found: 93.8 mW at the bulk vs the rev 11d as-drawn design. Measured against the escalation design (7739639887, already 100 k gates), the extra (C) found in this pass is ≈ 8 mW on the bulk; the line side (below) adds the Z152 feed limiter. State D does not respond to P_CAP below REST_RX (1239.2 mW; section PC), so the margin is bought on the aux currents.

Line side (instantaneous terminal current, added in the sim; rms triangle inequality in the DP):

| Load | Rev 11e |
|---|---|
| Z152 feed BAV70 → **Q176 current limiter** (R_ZS 820 Ω, R_ZB 220 k; was 22 k) → BZX84C4V7 | min(h_FE I_RB, 0.801 mA) + I_RB, I_RB = (|v_t| − 5.6) / 217.8 k |
| Crest detector 261 k + 32.4 k | |v_t| / 293.1 k |
| Sag detector divider 1.00 M + 57.6 k (new; the rev 11e escalation's separate 1 M clock feed is dropped) | |v_t| / 1.047 M |
| I_rms at 17.5 VAC | 0.863 mA (15.1 mVA) |
| I_rms at 24.0 VAC | 0.935 mA (22.4 mVA) |
| I_rms at 33.0 VAC | 1.024 mA (33.8 mVA) |

DP billing: rest + η × 36.5 mW (bulk aux at 45.67 V, constant) and + V_rms × I_rms,line. I_UP (precharge-state line current bound) with the limiter feed: **8.47 mA** (rev 11d 9.39).

## Z. Z152 logic rail budget with the rev 11e logic

| Load | Current |
|---|---|
| Inherited (rev 11b–11d logic, pull-ups) [verify at schematic freeze] | 0.214 mA |
| U171 TLV3012B (OV) | 3.6 µA |
| U173 TLV3012B (sag pulse) | 3.6 µA |
| U174 TLV3011B (SAG timer) | 3.6 µA |
| U170 + U172 SN74LVC1G74 (count) | 20.0 µA |
| U175 74HC4060 (CONF), I_CC max 85 C 6 V | 80.0 µA |
| CNT_CLR̅ 330 k pull-up (low while CONF / SAG) | 16.1 µA |
| C_T recharge (47 nF to 4.9 V per crest) | 27.6 µA |
| R_T 200 k (C_T at ≤ 4.9 V) | 12.3 µA |
| **Total** | **0.381 mA** |

| Feed | Average into Z152 at the lowest loaded terminal crest | vs load |
|---|---|---|
| 22 k resistor (reference) | 0.417 mA | OK (+9 %) |
| 13 k resistor (reference) | 0.705 mA | OK (+85 %) |
| **Q176 limiter** (R_ZS 820 Ω 1 %, R_ZB 220 k; h_FE ≥ 50, V_BE ≥ 0.45 V, rail 5.0 V + V_D 1.0 V) | **0.448 mA** | OK (+18 %) |

Lowest loaded terminal crest at 17.5 VAC (R_ext 4.0 Ω, F1 + R_S max, state D load with aux, C ×0.8 / ×1.2): **23.19 V**; V_Z max 5.0 V + BAV70 1.0 V. **Z152 feed 22 k → Q176 current limiter**: the line current no longer rises with the line (≤ 0.801 mA + I_RB; a 13 k resistor would draw 3.26 mA at the 33 VAC crest), billed at h_FE max / V_BE max in every model (section AUX). Q176a V_CE ≤ terminal 80.9 V vs 160 V. Pull-ups 100 k → 330 k (four inherited + CNT_CLR̅). Hold-up with the feed absent (AC removed) is unchanged: the rail is fed from the terminals only, so BPF / count clear on AC removal as in rev 11d.

## PC. Line-only P_CAP (U92 set point), luminance and the store cap (ruling 1)

P_CAP = 1.28 W × (2.37 k + 1 k) / (RT + 1 k) (REF3125 → RT / RB 1.00 k 0.1 %; the WIN step network follows). **Rev 11e: RT 2.49 k → P_CAP 1.2360 W** (env R11E_RT; the State D rows in CI decide it, section D).

| RT (E192 0.1 %) | P_CAP (W) | Rest-awake (cd/m², basis rev 10 §E) | with P_ADD billed | Rest-max | vs 245 / 225 |
|---|---|---|---|---|---|
| 2.37 k | 1.2800 | 257 | 255 | 166 | +12 / +32 |
| 2.43 k | 1.2576 | 246 | 244 | 155 | +1 / +21 |
| 2.46 k | 1.2467 | 241 | 239 | 150 | -4 / +16 |
| **2.49 k** | 1.2360 | **236** | 233 | 144 | -9 / +11 |
| 2.52 k | 1.2255 | 231 | 228 | 139 | -14 / +6 |
| 2.55 k | 1.2151 | 226 | 223 | 134 | -19 / +1 |

**Line-only rest-awake luminance at the rev 11e P_CAP: 236 cd/m²** (< 245 but ≥ 225: report to UX (lowest acceptable 225)). Rev 11d (1.28 W): 257.

**Store cap.** The store-supplied (degraded / DU8) session is capped at **275 cd/m²** by the boost and the store budget (docs/ux-wake-buffer.md, store cap), not by U92: on the store the buck input is the boost, and U92 limits only the line-fed rail. **The store cap does not share P_CAP**; lowering the line-only P_CAP leaves it unchanged. On a C-wire unit the rail is fed from the C-wire supply and P_CAP does not bind the luminance (UX condition 3a): the U92 loop is a VA guard for power-stealing only [verify with #9 at the C-wire power path].

## OV2. Switching OV cutoff on Q162 (item 1)

```
U171 TLV3012B (Z152; push-pull, internal 1.242 V reference): IN+ = bulk × 78.7 k / (3.32 M + 78.7 k), R_H 7.32 M OUT → IN+ (hysteresis), IN− = REF
OV = U171 OUT → 47 k ─┐
BPF (U161b Q) → 47 k ─┼─ Q165 MMBT5551 base (100 k B–E); E = GND; C → 100 k → Q164 base
PC_EN̅ (precharge) → 47 k ─┘
Q164 MMBT5401: E = bulk (= Q162 S), 100 k B–E, C → Q162 G  → Q162 fully OFF (no linear region)
Q162 SQD40P10-40L: G–S 1 M ‖ Z154 (11.4 V); G → 470 k → Q163 (BP_DLYs)   [Z160 BZX84-B51 and its 1 k / 10 k / 22 k / 47 k removed]
```

| Quantity | Value | Basis |
|---|---|---|
| Rising threshold (OV asserts) | **51.70–56.72 V** | V_REF 1.223–1.26 V (25 °C) ± 100 ppm/K × 45 K, V_OS ±9 mV, internal hysteresis ≤ 8 mV, R_OVT 3.32 M 1 % + 100 ppm/K (thick film), R_OVB 0.1 % + 25 ppm/K, R_H 1 % + 100 ppm/K |
| Falling threshold (OV releases) | **49.31–54.79 V** | V_OH 4.2–5.32 V through R_H |
| Hysteresis (per part, min) | **1.85 V** | R_OVT × V_OH min / R_H; no linear loop: the comparator switches Q162 fully off / on (the rising / falling spans overlap only across parts) |
| Inactive in the VA corners | bulk ≤ 45.67 V at 33 VAC vs falling min 49.31 V: **+3.64 V** | OV never asserts at ≤ 33 VAC |
| Bulk dV/dt into C_IN / C_BULK during a surge | ≤ (76.4 − 51.7) V / R_S min 7.79 Ω / C min 264 µF = **12.01 V/ms** | the bulk can only rise through R_S into C_BULK |
| Response | ≤ 60 µs | TLV3012B t_pd ≤ 50 µs at 10 mV overdrive [verify SBOS... fig.], Q165 / Q164 5 µs, Q162 gate (Q_g 96 nC at ≥ 25 mA Q164 drive) 5 µs |
| Overshoot | **0.72 V** | response × dV/dt |
| **Buck VIN max** | **57.44 V** vs LMR38020 80 V operating: **+22.6 V** | ≥ 20 V rule |
| Restart | Q162 back on below 49.3 V (and BP_DLYs) | buck VIN steps from 0: LMR38020 soft start |

**SMBJ48CA residual vs the accepted surge spec (I_PP ≤ 7.8 A, 10/1000 µs, ≤ 70 °C; lead ruling 7739664011).** V_BR 53.3–58.9 V, V_C 77.4 V at 7.8 A (25 °C); V_C rises with V_BR at ≈ +0.1 %/K [verify Littelfuse α(V_BR)]:

| T_j | V_C at 7.8 A | Bulk (− 2 V_D min) | 100 V parts headroom |
|---|---|---|---|
| 25 °C | 77.4 V | 76.4 V | +23.6 V |
| 50 °C | 79.3 V | 78.3 V | +21.7 V |
| 70 °C | 80.9 V | 79.9 V | +20.1 V |

| Part | Node | Rating (V) | Worst (V) | Headroom | Note |
|---|---|---|---|---|---|
| D5 / D6 SMBJ48CA | terminals | — | — | — | the clamp; V_BR min 53.3 V vs 51.3 V crest (+2.0 V) |
| **C_IN 0.22 µF X7R 250 V 1206** (TDK C3216X7R2E224K160AA; was 100 V) | terminals | 250 | 80.9 | **+169.1** | rev 11e: 100 V left +19.1 V at 70 °C [LCSC stock not found by MPN: verify] |
| **Bridge D1–D4, crowbar bridge D22–D25 STPS3150U** (150 V 3 A SMB; was MBRS2H100 100 V) | terminals | 150 | 80.9 | **+69.1** | rev 11e: reverse ≈ terminal − V_F; V_F ≤ 1.0 V at the billed currents [verify ST DS]; LCSC C40041 1,818 |
| Q150a / Q150b SUM90P10-19L | bridge (+) – bulk | 100 | 79.9 | **+20.1** | bypass open |
| Q158 DMP10H400SE | bridge (+) – R_PC | 100 | 79.9 | **+20.1** | precharge off |
| Q162 SQD40P10-40L | bulk – buck VIN | 100 | 79.9 | **+20.1** | OV cutoff open: V_DS = bulk |
| Q151 Q156 Q157 Q159 Q160 Q163 **Q166** BSS123 | bulk / gate nets | 100 | 79.9 | **+20.1** | Q166 new (H2 bleeder) |
| C150; **C_BULK EEVFK2A331M** | bulk | 100 | 79.9 | **+20.1** |  |
| Q154 / Q164 MMBT5401 | bridge (+) / bulk | 150 | 79.9 | **+70.1** |  |
| Q165 MMBT5551; **Q168 / Q176 MMDT5551** | Q164 base; Q150 gates; Z152 feed | 160 | 79.9 | **+80.1** | Q168 sinks, Q176 limiter (V_CE ≤ bulk / terminal) new |
| Bulk / bridge-net resistors 0805 150 V (incl. **3.32 M**, **470 k / 1 M**, **R_ZB 220 k**, sag **1.00 M**) | bulk / terminals | 150 | 80.9 | **+69.1** |  |
| **R_BL 4.53 k 2512** (H2 bleeder) | bulk | 200 | 79.9 | **+120.1** | new |
| R_PC 2 × 22 Ω 2512 | bridge (+) – bulk | 200 | 79.9 | **+120.1** |  |
| **LMR38020 VIN** (behind the OV cutoff) | buck VIN | 80 | 57.4 | **+22.6** | rev 11d clamp 55.94 V |
| Buck input ceramics 100 V X7R | buck VIN | 100 | 57.4 | **+42.6** |  |
| U171 IN+ (OV divider) | divided bulk | — | — | — | ≤ 1.85 V < Z152 min |
| U173 IN+ (sag divider) | divided terminal | — | — | — | ≤ 4.41 V; input current ≤ 80 µA through 1 M if Z152 is low |

**Smallest headroom: +20.1 V** (rule ≥ 20 V, at 70 °C T_j).

## CNT. Count-based BPF capture, N = 2 (item 2; ruling 7739719581)

```
U170 SN74LVC1G74 (FF_A, redefined; the rev 11d D_OK̅ RC / 1 k / D162 are removed): D = 1, CLK = PERM, CLR̅ = CNT_CLR̅, PRE̅ = 1
U172 SN74LVC1G74 (FF_B, new):  D = Q_A, CLK = PERM, CLR̅ = CNT_CLR̅, PRE̅ = 1;  Q̅_B → U161b PRE̅  (BPF sets on the 2nd counted PERM↑)
CNT_CLR̅ = 330 k pull-up to Z152, wired-AND (open drain) of:
  CONF: Q167 BSS123, gate = U175 74HC4060 Q14 (8192 clocks); U175 MR = PERM̅ (counts only while PERM is set);
        U175 CLK = U173 sag-pulse output (one pulse per crest above the sag threshold, 120 Hz)
  SAG:  U174 TLV3011B open-drain, low while C_T < 1.242 V (≥ 1 missing crest at an abort-capable line)
Z152 POR: C_T = 0 → SAG low → count cleared at power-up (built-in POR); U161 / BPF unchanged (CLR̅ = Z152 POR)
```

| Quantity | Value | Basis |
|---|---|---|
| T_conf (count clear after a confirmed run) | **≥ 67.6 s** (68.27 s at 60 Hz) | 8192 crests at 2 × 60.6 Hz; = the accepted 67.6 s (Q13 at 60.6 Hz) |
| Unfed-bulk decay to SD at a steady line (dividers only, C max) | **≤ 28.4 s** | worst line 17.5 VAC: 23.75 → 20.66 V on U156 a ‖ b = 516 k (rev 11e removed the 47 k gate feeds, so no other load is credited) |
| **Reconcile** | 28.4 s < 67.6 s | the escalation's 54.9 s used one U156 divider where two are on the bulk (an arithmetic error: half the load). Rev 11b's ≤ 31 s bills the same two dividers but as a constant current floor (27.0 µA, their current at V_RA max), which is valid and looser. **The right number is 28.4 s** (exact RC decay on the same load); both are < T_conf, so SD fires (and latches BPF directly through BPF_CLK = SD_HI AND BP_DLYs) before CONF can clear a count |
| Line step during the run | a step down large enough to make the decay longer is itself a sag (SAG clears the count, the attempt is uncounted and bounded in section SAG); a step that stays above the sag threshold leaves SD armed, and SD latches BPF without the count | count clearing never re-enables precharge while SD can fire |
| Attempts allowed | **2 precharges, 1 counted failure** | the 2nd PERM↑ sets BPF; Fix A (U169) then holds Q158 off |

**What counts.** A PERM↑ increments the count. A detected sag (SAG asserted at any time between two PERM↑) or a confirmed run (PERM held for T_conf with crests present) clears it. So the count reaches 2 only when an attempt ended (PERM cleared) **without a sag and without a confirmed run**: the line stayed above the sag threshold the whole time. The counter is independent of the onset phase, the trough, SD edges and BP_DLYs.

**Independent BP_DLYs-stuck-high path.** BPF and PC_EN̅ drive Q165 directly: with BPF set (count or SD), Q164 holds Q162 off and Q153 holds the buck EN low whatever BP_DLYs does. Fix A holds Q158 off. With BP_DLYs stuck high and the bypass healthy, PERM sets once and the unit runs (no count); with the bypass also failed, the rev 11d SD path latches at the first SD, else the count latches at the 2nd PERM↑.

| Single fault | Outcome | VA class |
|---|---|---|
| U170 / U172 Q stuck high / CNT_CLR̅ stuck high | count can reach 2 without a 2nd attempt → BPF at the next PERM↑ after a restart (nuisance-dark) | dark (safe) |
| U170 / U172 inert (Q stuck low, CLK open) / CNT_CLR̅ stuck low | count never reaches 2: falls back to the SD path in range + section SAG bound below range | latent → P-ATT |
| U175 stuck (no CONF) | the count is cleared only by sags: a 2nd PERM↑ ≥ T_conf later without a sag latches (e.g. a brief < 1-crest dropout); nuisance-dark | dark (safe) → P-ATT2 (CONF case) |
| U175 / Q167 CONF stuck on | count held clear: SD path + section SAG bound | latent → P-ATT |
| SAG stuck asserted (U174 out low, C_T short, U173 out low, sag divider top open) | every attempt uncounted (and no CONF clock): **section SAG independent bound**; in range the SD path still latches | bounded (SAG) |
| SAG stuck released (U174 out open, R_T open) | sags no longer clear the count: an outage-return sag sequence can latch (nuisance-dark) | dark (safe) → P-ATT2 |
| U173 sag comparator stuck high (no pulses) | C_T held high (no SAG) and no CONF clock → count clears only at POR: second restart without POR latches | dark (safe) |
| U161b PRE̅ path open (Q̅_B) | counter inert → as 'U170 / U172 inert' | latent → P-ATT |

## SAG. Sag detector and the uncounted-attempt bound (ruling 7739719581)

```
D164 BAV70 (R / C terminals, full wave) → 1.00 M 0.1 % (0805 150 V) / 57.6 k 0.1 % → U173 TLV3012B IN+ (IN− = REF 1.242 V): one push-pull pulse per crest above the threshold
U173 OUT → D163 BAV199 (low leakage) → C_T 47 nF C0G 1 % ‖ R_T 200 k 0.1 % → U174 TLV3011B IN+ (IN− = REF); U174 open-drain OUT = SAG̅ → CNT_CLR̅
U173 OUT also clocks U175 (CONF)
```

| Quantity | Value | Requirement |
|---|---|---|
| Sag threshold (terminal crest) | **22.38–24.67 V** | min ≥ 16.92 V (V_RA max 13.92 + 2 V_D max + 1 V ripple): any line that can abort a closure is flagged as a sag |
| T_mc (last crest → SAG) | **8.64–13.36 ms** | > 8.33 ms (no false SAG at 120 Hz crests): **+0.30 ms** |
| c* (largest crest where one missing crest can abort) | 25.35 V | bulk ≥ V_RA max after 16.7 ms at 2.78 W from C min |
| One missing crest at c* is flagged | pulse width at c* 2.59 ms → gap 14.07 ms vs T_mc max 13.36 ms: **+0.72 ms** | T_mc max < 16.67 ms − w(c*) |
| BAV199 leakage | ≤ 80 nA (150 °C) vs 6.1 µA in R_T: billed in T_mc min | BAT54 (µA-class leakage) rejected for this node |

Timing meets both requirements. Residuals: (i) a crest that grazes the threshold gives a short pulse that only part-charges C_T → an early SAG (safe: the attempt is uncounted and bounded below); (ii) at 17.5–≈18 VAC with the heaviest load the loaded crest is below the threshold max, so a real failure there is uncounted (bounded below; in range the SD path still latches); (iii) a sag shallower than the threshold cannot abort a closure (threshold min > V_RA max + 2 V_D + ripple).

### Uncounted (sag-aborted) attempts with a failed-open bypass: control-free DP bound

Line current = precharge through R_PC min path (49.3 Ω, source 0 Ω) + I_UP 8.47 mA + sag divider; rms by the triangle inequality. The adversary chooses precharge / drain / idle at every step (Fix A forbids precharge and drain together), from any initial bulk voltage, 8 window phases; a sag is the 'idle' or 'drain' choice. This bounds every sequence of sag-aborted attempts, any count state, any onset phase and any sag / return shape.

| Line | C | Window | Bound (VA) | Limit (target) | Margin |
|---|---|---|---|---|---|
| 33.0 VAC | ×0.8 | 200 ms | **10.88** | 17.0 (16.50) | +5619 mVA |
| 33.0 VAC | ×0.8 | 1000 ms | **10.47** | 17.0 (16.50) | +6026 mVA |
| 33.0 VAC | ×1.2 | 200 ms | **11.33** | 17.0 (16.50) | +5172 mVA |
| 33.0 VAC | ×1.2 | 1000 ms | **10.78** | 17.0 (16.50) | +5724 mVA |
| 24.0 VAC | ×0.8 | 200 ms | **5.40** | 17.0 (16.50) | +11101 mVA |
| 24.0 VAC | ×0.8 | 1000 ms | **5.16** | 17.0 (16.50) | +11342 mVA |
| 24.0 VAC | ×1.2 | 200 ms | **5.67** | 17.0 (16.50) | +10833 mVA |
| 24.0 VAC | ×1.2 | 1000 ms | **5.34** | 17.0 (16.50) | +11161 mVA |
| 17.25 VAC | ×0.8 | 200 ms | **2.20** | 5.1 (4.80) | +2595 mVA |
| 17.25 VAC | ×1.2 | 200 ms | **2.37** | 5.1 (4.80) | +2426 mVA |
| 17.5 VAC (R_ext 4 Ω) | ×0.8 | 200 ms | **2.18** | 5.1 (4.80) | +2616 mVA |
| 17.5 VAC (R_ext 4 Ω) | ×1.2 | 200 ms | **2.35** | 5.1 (4.80) | +2451 mVA |

- **Alternating sag / return, line up to 33 VAC** (each return is an AC-return event): any 200 ms or 1 s window ≤ **11.33 VA** vs the 16.5 VA target. A sustained alternation at 33 VAC is a line disturbance, not a steady fault; when the line becomes steady and in range, the next closure onto the failed bypass latches (SD path, or the count once no sag intervenes).
- **Steady line below the sag threshold** (the only steady state in which attempts stay uncounted; ≤ 17.25 VAC where the SD path is not guaranteed): any 200 ms window ≤ **2.374 VA** vs 4.80 (5.1 − 300 mVA), from 1 s, for any number of attempts. This is also the **independent bound for a sag-detector fault** (SAG stuck asserted): in range the SD path latches; below range the attempts repeat and stay inside this bound.
- Rev 11d's analytic ≤ 8.35 VA (17.25 VAC, bulk ≥ 0) is superseded by the DP numbers above for the persistent case; it remains a valid coarse event bound below 17.25 VAC.

### Counted attempts (N = 2): the second precharge

In range the SD path latches the first failed closure (rev 11b temporal invariant, section SD), so a second precharge needs the SD path to miss (the case the count exists for). PERM then clears on U156 (bulk ≤ V_RA) and Q158 re-precharges once; the 2nd PERM↑ sets BPF. The bulk at the restart is ≥ V_RA fall min less the t_assert droop (section RA: 11.93 V at t_assert 1 ms, [verify] hold P-IR); 0 V is shown as the coarse bound. One re-precharge, C ×1.2, R_PC path min, worst of 16 phases, 200 ms window, + I_UP + sag divider:

| Line | Start bulk | Window VA | vs 16.5 (event) | vs 5.1 (from 1 s) | margin to 4.80 |
|---|---|---|---|---|---|
| 33.0 VAC | 11.93 V | **4.78** | +11.72 | +0.32 | +20 mVA |
| 33.0 VAC | 0.00 V | **6.38** | +10.12 | -1.28 | -1577 mVA |
| 26.4 VAC | 11.93 V | **2.83** | +13.67 | +2.27 | +1972 mVA |
| 26.4 VAC | 0.00 V | **4.11** | +12.39 | +0.99 | +694 mVA |
| 24.0 VAC | 11.93 V | **2.24** | +14.26 | +2.86 | +2558 mVA |
| 24.0 VAC | 0.00 V | **3.40** | +13.10 | +1.70 | +1396 mVA |
| 20.0 VAC | 11.93 V | **1.41** | +15.09 | +3.69 | +3388 mVA |
| 20.0 VAC | 0.00 V | **2.38** | +14.12 | +2.72 | +2421 mVA |
| 17.5 VAC | 11.93 V | **0.99** | +15.51 | +4.11 | +3814 mVA |
| 17.5 VAC | 0.00 V | **1.83** | +14.67 | +3.27 | +2968 mVA |

**Second attempt: ≤ 4.78 VA in any 200 ms window from the billed restart point** (33 VAC). It is a single transient, then BPF holds the unit dark (I_UP only). First second: inside 16.5 VA with N = 2 (and inside the control-free DP above for any number of attempts). From 1 s: inside 5.1 VA at every line. **Margin:** at ≥ 20 VAC the section SD temporal invariant has ≥ +5.2 V (analytic) / +6.4 V (sampled) of margin, so the SD path cannot miss a failed closure there without a second fault (SD-path component) on top of the open bypass; the 33 VAC row is therefore a double-fault transient, inside 5.1 VA and **+20 mVA** to the +300 mVA persistent target (the Q176 limiter lowered I_UP; the rev 11e escalation had −56 mVA). The 0 V start rows are the coarse bound only (the restart is at ≥ V_RA fall min less the t_assert droop). Where the SD race is tight (17.5–20 VAC, the reviewer's loaded trough) the second attempt is ≤ 1.5 VA (+3.3 VA).

## H2. BPF bleeder and the buck (item 5; ruling 7737791764)

```
Q166 BSS123 (100 V): D → R_BL 4.53 k 1 % 2512 (RC2512FK-074K53L) → bulk; S = GND; G = BPF (U161b Q), 100 k G–S
```

| Quantity | Value |
|---|---|
| Bulk 45.67 V → 13.1 V (PF low, store takes over) after BPF | ≤ **2.26 s** (R_BL +1 %, C max) |
| R_BL peak dissipation | 0.465 W (2512 1 W; pulse energy ≤ 0.41 J, decaying with τ 1.81 s) |
| Q166 short (bleeder always on) | 0.465 W continuous in R_BL (≤ 1 W); line 10.2 mA — billed as a single-fault load (≈ 0.49 W at the bulk < the 5.1 VA envelope's load allowance; nuisance: the buck still runs) |
| Q166 open | no bleed: the bulk decays on the dividers (≤ 27.5 s), store takeover later; VA-safe |

**Buck.** **LMR38020FDDAR** (FPWM, no spread spectrum; SNVSC40E: same SO-8 PowerPAD pinout as FSDDAR — pin 1 BOOT, 2 VIN, 3 EN, 4 RT / SYNC, 5 PG, 6 FB, 7 VCC, 8 SW, PowerPAD GND [verify on the SNVSC40E pin table at schematic]) is the prototype buck; **LMR38020FSDDAR** (FPWM + spread spectrum) stays the production target. The non-FPWM LMR38020SDDAR alternate is removed from the BOM (PFM at light load breaks the FPWM requirement). LCSC 2026-12-15 07:33 PST: FDDAR C5149193 **7**, FSDDAR C5219334 **0** — **sourcing risk flagged**.

## S3. Normal states from 1 s at P_CAP 1.24 W with the Q162 conduction loss (sampled)

As §S2 (R_BP 76 mΩ, every supply × C / R_S corner × 2 burst phases), with Q162 billed 0.08 Ω at the buck input (I² R added to the bulk load).

| State | VA from 1 s without / **with Q162** | Margin to 3.25 | Bus min 17.5 VAC | vs V_RA fall max |
|---|---|---|---|---|
| E2 | 3.0894 / **3.0896** | +160.4 mVA | 14.57 V | +0.64 V |
| B10 | 3.1196 / **3.1198** | +130.2 mVA | 14.52 V | +0.60 V |
| D | 3.1615 / **3.1617** | +88.3 mVA | 14.52 V | +0.60 V |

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

V_SD = V_EB × 2 = **0.882–1.836 V** across the bypass. Stretch T_ST 13.6–51.8 ms; BP_DLY 5.9–44.4 ms; bypass turn-on ≤ 3.04 ms (Q_g 146 nC at ≥ 48 µA).

| Stress / level | Worst | Rating / threshold | Margin |
|---|---|---|---|
| Q154 V_CE (collector ≥ 0 V, emitter ≤ bridge crest 45.7 V; TVS residual see §Q2) | ≤ 45.7 V (≤ 77.4 V at a TVS clamp) | V_CEO 150 V | +104.3 V (+72.6 V) |
| Q154 V_EB reverse (bulk above bridge (+)), D159 clamp | ≤ 0.8 V | V_EBO 5 V | +4.2 V |
| D159 / R_B current (bulk 45.7 V, bridge 0 V: double fault only; healthy ≤ 2 body diodes) | ≤ 4.61 mA, R_B ≤ 0.21 W pulse | BAT54 200 mA; R_B 0805 0.125 W (pulse) | flag: continuous only with both bypass body diodes open |
| SD node into U164 (clamped to Z152 max 5.0 V + BAT54 0.32 V) | ≤ 5.32 V | V_I max 5.5 V (SN74LVC14A recommended) | **+0.18 V** |
| Clamp current into Z152 | ≤ 0.89 mA | Z152 zener (absorbs; rail rises ≤ r_z × I) | — |
| SD node high at a fire (bridge ≥ V_RA min 13.28 V) | ≥ 4.40 V | V_T+ max 3.6 V | +0.80 V |
| Healthy closed bypass: drop ≤ I_pk 5.51 A × R_BP 76 mΩ | ≤ 0.419 V | V_SD min 0.882 V | **+0.463 V** |
| Bypass on before BPF can clock | t_on ≤ 3.04 ms | BP_DLY min 5.9 ms | ×2 |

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

**Normal closure cannot clock BPF.** BPF_CLK needs BP_DLYs, which rises ≥ 5.9 ms after BP_CMD; the bypass conducts within 3.04 ms, after which the gap is the bypass drop (≤ 0.419 V < V_SD min). The buck EN pull-up is BP_DLYs itself, so the bulk carries no buck load until the bypass has conducted. Every path that opens the bypass (BP_OK, VRA_A, VRA_B, BPF) clears PERM, which drops BP_CMD and, through D158, BP_DLYs in ≤ 1 µs.

**Below 17.5 VAC** (a sag outside the line range) the invariant needs crest > V_RA max + V_SD max + δ + Δ_hc ≈ 19.0 V; a failed-open bypass may cycle there and latches at the first closure after the line returns to ≥ 17.5 VAC.

## SD-c. Rev 11c bypass numbers (SUM90P10-19L) and the rev 11b Q_g correction

| Item | Value | Bound | Margin |
|---|---|---|---|
| Gate current at V_GS 4.5 V (bulk ≥ V_RA fall min 13.28 V, 47 k − 100 k G–S, 1 %) | ≥ 139 µA | — | — |
| **SUM90P10 turn-on to V_GS 4.5 V** (Q_g max 146 nC at −4.5 V) | ≤ 3.04 ms | BP_DLY min 5.9 ms | **×1.9** |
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

Method as rev 11a §F: phase (a) ≤ ½ C_max V′² + V′ I_LEAK 0.6 s on the smallest precharge R; phase (b) after an SD-qualified closure with error e_c; I_UP at its peak (now incl. the Q158 gate network 0.75 mA: I_UP 8.47 mA). e_c (SD-gated) = V_SD max × R_path max / R_PC min + 2 (V_D max − V_D min) = **3.87 V** (rev 11a 6.37 V).

| Single fault | Rule | worst e_c | **VA (worst line)** | vs 16.5 / 17 |
|---|---|---|---|---|
| Intact | closure = PERM (SD_OK) ∧ BP_OK (CHAIN_A) ∧ VRA_B (CHAIN_B) | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| One R_PC shorted | SD-gated, one R_PC | 4.68 V | **11.85** (33.0 VAC) | +4.65 / +5.15 |
| Q150a or Q150b shorted; Z150 / Z150b open | other FET on its own chain, needs PERM | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| **CHAIN_A or CHAIN_B shorted to GND** (one P-FET on) | other chain still needs PERM (split gate drive) | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| **CHAIN_A bridged to CHAIN_B** | both FETs follow (BP_OK ∨ VRA_B) ∧ PERM: PERM in both | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| Q151 / Q157 shorted; U151 RESET or U156b stuck released | PERM still SD-gated | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| Q156 or Q159 shorted (PERM switch of one chain) | other chain needs PERM | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| U156a stuck released | PERM clocked only by SD_OK; cleared by D154 / D155 | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| **D150 or D152 open** (rev 11a D151 removed) | buck EN pull-up and Q162 both from BP_DLYs: no buck load before BP_CMD | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| **LMR38020 EN ignored / EN–VIN bridge** | Q162 (series, gate = BP_DLYs) blocks VIN until the SD-qualified closure | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| **Q162 or Q163 shorted** | EN still held by D150 / D152 / BP_DLYs pull-up / Q153 | 3.87 V | **9.94** (33.0 VAC) | +6.56 / +7.06 |
| SD stuck low (SD_OK clocks once after CLR̅ releases) | closure ≥ T_bp min, e_c from the ODE | 5.33 V | **10.30** (33.0 VAC) | +6.20 / +6.70 |
| **BP_DLYs stuck high** (U167 out, D158 short) | Q162 on and EN pull-up live once BP_OK ∧ VRA_B; the bulk is then loaded through R_PC and SD_HI ∧ BP_DLYs latches BPF at the first crest; billed 25 ms of load (sampled below) | — | **5.92** | +10.58 / +11.08 |
| PERM stuck set / Q160 or Q158 open / R_PC open / Z153 short | Q158 never on: no precharge path | — | **dark** (precharge never starts) | fail-dark |
| Q158 / Q160 shorted (R_PC stays in parallel after closure) | no VA effect; a later failed-open bypass is then detected on load current only (two faults) | — | ≤ intact | latent → P-IR |
| BPF stuck set / Q153 short / SD stuck high / PERM stuck clear / U156a/b stuck asserted / U151 RESET stuck low / Q162 or Q163 open | never commanded or held | — | precharge only | fail-dark |

**Loaded precharge, sampled** (bulk from 0 V through R_PC min, buck load whenever the bulk > 5 V in the model, every supply × C / R_S corner, 200 ms sliding true-RMS at the terminals). Rows 1–2: the mode **without Q162** (LMR38020 EN ignored, the buck runs during precharge): this is why Q162 is added. Rows 3–4: BP_DLYs stuck high with Q162, load on for 25 ms from the first instant BP_OK ∧ VRA_B allow it (t ≥ T_bp min, bulk ≥ V_RA min), then BPF.

| Case | Load | First second (0–1.2 s) worst | vs 16.5 | From 1 s (1.0–2.6 s) worst | vs 5.1 |
|---|---|---|---|---|---|
| no Q162, EN ignored | state D (bursts + inrush) | 7.47 VA (33.0 VAC, C ×1.2) | +9.03 | 5.588 VA (20.0 VAC, C ×1.2) | -0.488 |
| no Q162, EN ignored | B10 burst level continuous | 17.36 VA (33.0 VAC, C ×1.2) | -0.86 | 17.323 VA (33.0 VAC, C ×1.2) | -12.223 |
| BP_DLYs stuck high, 25 ms | state D (inrush at the enable) | 5.92 VA (33.0 VAC, C ×1.2) | +10.58 | 0.135 VA (33.0 VAC, C ×1.2) | +4.965 |
| BP_DLYs stuck high, 25 ms | B10 burst level continuous | 5.91 VA (33.0 VAC, C ×1.2) | +10.59 | 0.135 VA (33.0 VAC, C ×1.2) | +4.965 |

**Worst single fault with Q162, first second: 11.85 VA** (vs 16.5: +4.65).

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
| 0.02 ms | 13.25 V | 32.42 V | 15.65 VA | +0.85 |
| 0.1 ms | 13.15 V | 32.52 V | 15.67 VA | +0.83 |
| 0.5 ms | 12.62 V | 33.05 V | 15.83 VA | +0.67 |
| 1 ms | 11.93 V | 33.74 V | 16.07 VA | +0.43 |
| 2 ms | 10.42 V | 35.25 V | 16.60 VA | -0.10 |
| 3 ms | 8.65 V | 37.02 V | 17.22 VA | -0.72 |
| 5 ms | 2.67 V | 43.00 V | 19.37 VA | -2.87 |
| 8 ms | 1.00 V | 44.67 V | 19.97 VA | -3.47 |
| 12 ms | 1.00 V | 44.67 V | 19.97 VA | -3.47 |

The 16.5 VA target holds for t_assert below the first failing row (2 ms). The TPS3808 gives the SENSE delay only as typical (20 µs at 5 % overdrive): **[verify] hold, P-IR measures t_assert at a 1 V/ms bulk ramp with 0.5 % overdrive**. With one channel failed the other channel's t_assert applies (no credit for the faster of two).

**No nuisance re-arm at 17.5 VAC.** Bus minimum ≥ 14.52 V (§S2) vs V_RA falling max 13.92 V.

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
| Gap < 24 µs (partial reset) | re-inrush ≤ I_OS max × 24 µs = 10.2 µC | inside row y (0.5 ms inrush, W = 0) |
| Retained OUT (EN low, OUT held by C_OUT) | ISL_OK falls with EN → C99 reset, U117 cleared; EN rise restarts WIN at once | WIN cannot be consumed or shortened by a retained output |
| Radar during WIN | U117 D = WIN̅: a RADAR_EN edge during WIN clocks 0 | the radar-on 3 ms / glitch waveforms need U117, U158, U159 or Q161 to fail (single fault) |

## C. Cost and part count (pinned base BOM)

Base: `hardware/bom/pinned/bom-v0@349b910.csv` (the bom-v0.csv every rev 8–11d cost ran on; sha256 `2835d56e027eb9a6…`). Live bom-v0.csv edits (row text, alternates) no longer move the numbers.

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 |
| rev 11c | +171.37 | +85.68 | +47.27 | +30.23 | 90 → 119 | 375 |
| rev 11d | +188.75 | +94.38 | +52.01 | +33.35 | 90 → 122 | 421 |
| **rev 11e** | +218.49 | +109.24 | +60.25 | +39.01 | 90 → 127 | 513 |

| Rev 11e vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +155.80 | +77.90 | +47.64 | +32.06 |
| rev 11c | +47.12 | +23.56 | +12.98 | +8.78 |
| rev 11d | +29.73 | +14.87 | +8.24 | +5.66 |

**Part count vs rev 11d: +34 added, −12 removed, net **+22**** (lead acceptance: about 21 for the prototype).

| Added | MPN / value | Function |
|---|---|---|
| U171 | TLV3012BIDBVR | OV cutoff comparator |
| U173 | TLV3012BIDBVR | sag pulse comparator |
| U174 | TLV3011BIDBVR | SAG timer comparator |
| U172 | SN74LVC1G74DCUR | count FF_B |
| U175 | 74HC4060PW,118 | CONF timer |
| Q166 | BSS123 | H2 bleeder switch |
| Q167 | BSS123 | CONF open-drain |
| Q168 | MMDT5551 (dual) | Q150a / Q150b gate sinks |
| Q176 | MMDT5551 (dual) | Z152 feed current limiter |
| R_ZS / R_ZB | 820 Ω 1 % 0603 + 220 k 1 % 0805 | limiter sense, base feed (2) |
| D163 | BAV199,215 | sag peak-hold (low leakage) |
| D164 | BAV70,215 | sag full-wave pick-off |
| R_BL | RC2512FK-074K53L | bleeder 4.53 k 2512 |
| C_T | 47 nF C0G 1 % 0603 | SAG timer |
| R_T | 200 k 0.1 % 0603 | SAG timer |
| R sag top / bottom | 1.00 M 0.1 % 0805 + 57.6 k 0.1 % 0603 | sag divider (2) |
| R_OVT / R_OVB / R_H | 3.32 M 0805 + 78.7 k 0.1 % + 7.32 M | OV divider + hysteresis (3) |
| R_E ×2 | 27.0 k 1 % 0603 | sink emitters (2) |
| Q165 OR inputs | 47 k ×3, 100 k B–E, 100 k → Q164, 100 k Q164 B–E | OV / BPF / PC_EN drive (6) |
| CNT_CLR̅ / Q166 G–S | 330 k + 100 k | pull-up, pull-down (2) |
| decaps | 100 nF ×3 (U171; U173 + U174 shared; U172 + U175 shared) | (3) |

| Removed | Note |
|---|---|
| Z160 | BZX84-B51,215 |
| R (Z160 1 k, Q165 10 k B–E, 22 k, Q164 47 k B–E) | 4 resistors |
| D162 | BAT54,215 |
| U170 D_OK̅ RC 100 k + 1 µF + 1 k | 3 passives |
| Q150a / Q150b 47 k gate feeds | 2 resistors |
| Z152 feed 22 k 0805 | 1 resistor (replaced by Q176 limiter) |

Value-only changes (no count): R_F 302 k → 453 k; U92 RT 2.37 k → 2.49 k; R97 / R98 (section N); Z152 / CNT_CLR̅ pull-ups 100 k → 330 k (×5); Q162 gate 47 k / 100 k → 470 k / 1 M; UI_ALLOW / CLR_ARM 4.7 k → 47 k; BL_PERMIT 10 k → 100 k.

## Keys

- R11E-AUX-BULK-mW: 36.5 (11d as drawn 123.0)
- R11E-AUX-LINE-33: 1.024 mA
- R11E-PADD: 4.3
- R11E-IUP: 8.47
- R11E-Z152: 0.448 mA vs 0.381 mA (+18 %)
- R11E-PCAP: 1.2360 W (RT 2.49 k)
- R11E-LUM: 236 cd/m2 rest-awake (233 with P_ADD billed)
- R11E-OV-RISE: 51.70-56.72
- R11E-OV-FALL: 49.31-54.79
- R11E-OV-VINMAX: 57.44 (+22.6)
- R11E-ENV-MIN: +20.1
- R11E-TCONF: 67.6
- R11E-DECAY: 28.4
- R11E-SAG-TH: 22.38-24.67
- R11E-TMC: 8.64-13.36
- R11E-SAG-EVENT: 11.33
- R11E-SAG-PERSIST: 2.374
- R11E-ATT2-VA: 4.78
- R11E-H2-T: 2.26
- R11E-COST: +218.49 / +109.24 / +60.25 / +39.01
- R11E-COST-VS-R11D: +29.73 / +14.87 / +8.24 / +5.66
- R11E-COST-VS-R11C: +47.12 / +23.56 / +12.98 / +8.78
- R11E-COST-VS-R8: +155.80 / +77.90 / +47.64 / +32.06
- R11E-UNIQUE: 127 (rev 11d 122, rev 11c 119, rev 8 105)
- R11E-PARTS-VS-11D: +34 -12 = +22
- (11b fn) R11B-S3-E2: 3.0896
- (11b fn) R11B-S3-B10: 3.1198
- (11b fn) R11B-S3-D: 3.1617
- (11b fn) R11B-SD-VI: +0.18
- (11b fn) R11B-SD-CLOSED: +0.463
- (11b fn) R11B-RACE-MARGIN: +0.51
- (11b fn) R11B-RACE-SAMPLED: +2.11
- (11b fn) R11B-ZERO-LOAD-T: 31
- (11b fn) R11B-CLOSURE: 0.506
- (11b fn) R11B-FL-HELD: 1.94
- (11b fn) R11B-FL-RAIL: 2.78
- (11b fn) R11B-F-INTACT: 9.94
- (11b fn) R11B-LP-NOQ162-F1: 17.36
- (11b fn) R11B-LP-NOQ162-FROM1: 17.323
- (11b fn) R11B-LP-BPDLY-F1: 5.92
- (11b fn) R11B-F-WORST: 11.85
- (11b fn) R11B-VRA: 13.28-13.92/14.34
- (11b fn) R11B-G2-TASSERT-LIMIT: 2 ms
- (11b fn) R11B-ONSET-NEED: 6.0
- (11b fn) R11B-ONSET-BILLED: 7.0
- (11c fn) R11C-BP-ON: 3.04
- (11c fn) R11C-SD-CLOSED: +0.463

_job 01-calc: 44 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-02-N -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: N. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## N. Nuisance and trip at the rev 11e P_CAP 1.2360 W and τ (R_F 453 k: 44.64 / 45.30 / 45.96 ms)

## N. Nuisance headroom with the radar gated by the branch state (ruling 2)

```
Radar gating (rev 11b hardware, no change): ISL_OK = U90_EN ∧ BR_RDY; U117 (radar enable FF) CLR̅ = ISL_OK, D = WIN̅
 → the radar step is absent while the branch is off and for WIN after every enable: it cannot add to the U90 enable inrush.
```

Model: τ min 44.641 ms; U90 enable at 1.0 s + d, d = 0…199 ms (1 ms grid, no FW-TX1 separation credit); radar step absent from EN fall (g before the enable) to W min 796 ms after it (R9 WIN bound with the D22 residual; the Q161 reset makes it a floor).

- **Cold enable**: branch load kept in the waveform through the gap (no credit), full billed inrush I_OS max 428.8 mA × 3 ms; EN low ≥ 360 ms before (a full C_OUT refill with no VBUCK-visible load drop needs C_OUT to discharge by leakage / bleed: seconds, > 10 τ).
- **Warm gap** g ∈ {0.5, 1, 3, 10, 30} ms: while U90 is off the branch draws I_br from C_OUT, not VBUCK, so VBUCK loses I_br for g and the refill after the enable is the same charge, min(I_br × g, I_OS max × 3 ms), at I_OS max. I_br ∈ {0.5, 1} × I_OS max (the TPS2553 limit bounds the branch draw).
- Rev 11b style reference (ungated): radar step free, load kept, 3 ms inrush.

| Case | Steady (no inrush) | Cold enable, gated (d) | Warm gap, gated (d, g, I_br) | Ungated (rev 11b style) |
|---|---|---|---|---|
| N1 | 419.2 mA | **447.1 mA** (7 ms) | 421.1 mA (6 ms, 3 ms, 429 mA) | — |
| N2 | 419.2 mA | **447.1 mA** (7 ms) | 421.1 mA (6 ms, 3 ms, 429 mA) | — |
| N3 | 439.1 mA | **447.1 mA** (7 ms) | 439.1 mA (20 ms, 0.5 ms, 214 mA) | 467.0 mA (16 ms) |
| N4 | 423.1 mA | **427.8 mA** (3 ms) | 423.1 mA (20 ms, 0.5 ms, 214 mA) | — |
| N5 | 432.6 mA | **432.6 mA** (0 ms) | 432.6 mA (0 ms, 0.5 ms, 214 mA) | — |
| S1 | 453.2 mA | **462.2 mA** (7 ms) | 453.2 mA (11 ms, 0.5 ms, 214 mA) | 481.1 mA (7 ms) |

**Design worst (gated, incl. S1) 462.2 mA** (BL jobs bill S1 = 462.2 mA: consistent). Target trip min (widened) ≥ 1.05 × 462.2 = 485.3 mA.

### Trip window (tightened chain)

| Term | Rev 11b | **Rev 11c** |
|---|---|---|
| R96 | WSLP1206R0200DEA ±0.988% (0.5 % + 75 ppm/K × 65 K) | **PCSR2512BR020M6 ±0.1975%** (0.1 % + 15 ppm/K × 65 K) |
| U142 trip reference | REF3125 ±0.349% (0.2 % + 20 ppm/K × 65 K + reg.) | **REF3425 ±0.108%** (0.05 % + 6 ppm/K × 65 K + reg.) |
| Divider, INA190A3 gain, comparator, widening ±1.705 mA | unchanged | unchanged |
| Divider (0.1 % thin film, lowest trip max meeting the target) | 115 k / 90.9 k (E96) | **R97 36.1 k / R98 23.7 k** (E192, V_TH 0.99080 V); E96-only best 16.2 k / 10.7 k → I_th 508.87 mA |
| Trip min / nom / max | 537.5 / 551.8 / 566.5 mA | **487.0 / 495.4 / 503.8 mA** |
| Trip min widened | 535.8 mA | **485.3 mA** |
| DP I_th billed (max + widening + 1.5 mA latency) | 569.74 mA | **507.05 mA** |

**Headroom: trip min (widened) 485.3 mA vs design worst 462.2 mA = +5.01 %** (target ≥ +5 %). DP margin at this I_th: §BL (CI jobs 03–06).

### Trade-off: the lead's S1 figure read literally (ungated)

| S1 basis | S1 | Trip min needed | Divider | I_th | DP (CI) |
|---|---|---|---|---|---|
| gated by design (this rev) | 462.2 mA | 485.3 mA | 36.1 k / 23.7 k | 507.05 mA | §BL (jobs 03–06) |
| ungated, this model (P_CAP 1.28 W, 1 ms grid) | 481.1 mA | 505.1 mA | 15.8 k / 11.1 k | 527.62 mA | ≈ lead row |
| lead figure (rev 11 at 1.30 W) | 547.1 mA | 574.5 mA | 12.6 k / 11.1 k | 597.86 mA | §BLX (jobs 13–14) |

## Keys

- (11c fn) R11C-S1-WARM: 453.2
- (11c fn) R11C-S1-GATED: 462.2
- (11c fn) R11C-S1-UNGATED: 481.1
- (11c fn) R11C-NUIS-WORST: 462.2
- (11c fn) R11C-TRIP: 487.0/495.4/503.8
- (11c fn) R11C-DIV: 36.1k/23.7k
- (11c fn) R11C-ITH: 507.05
- (11c fn) R11C-NUIS-HEADROOM: +5.01
- (11c fn) R11C-ITH-LITERAL: 597.86

_job 02-N: 698 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-03-BL-tmin-a -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: BL. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## BL. Persistent single fault from 1 s: DP with the rev 11e trip, τ, P_CAP and aux

R97 36.1 k / R98 23.7 k; trip 487.04 / 495.40 / 503.84 mA; I_th billed **507.05 mA**; τ 44.641 ms (R10TAUIDX 0); P_CAP 1.2360 W; Q162 0.08 Ω in the kernel; **aux: rest + η × 36.5 mW, + V_rms × I_rms,line** (dp_va wrapped). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 44.641 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.5442 | PRE v 3.0 y 0 mA (43 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.5706 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.6142 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.6175 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.6148 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.6102 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.6039 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.6044 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.6017 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.5442 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.5442 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.5375 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.5660 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.6092 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.6116 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.6067 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.5992 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.5956 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.5957 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.5910 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.5375 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.5375 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.5410 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.5711 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.6134 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.6148 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.6092 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.5989 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.5975 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.5961 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.5932 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.5408 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.5408 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.5494 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.5789 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.6222 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.6210 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.6173 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.6075 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.6074 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.6063 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.6019 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.5493 | PRE v 3.0 y 0 mA (37 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.5491 | PRE v 3.0 y 0 mA (37 s) |

Worst phase: φ_AC 0.375π, burst 70 ms: **4.6222 VA**.

## Keys

- R10-B-PHASE: 4.6222

_job 03-BL-tmin-a: 1634 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-04-BL-tmin-b -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: BL. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## BL. Persistent single fault from 1 s: DP with the rev 11e trip, τ, P_CAP and aux

R97 36.1 k / R98 23.7 k; trip 487.04 / 495.40 / 503.84 mA; I_th billed **507.05 mA**; τ 44.641 ms (R10TAUIDX 0); P_CAP 1.2360 W; Q162 0.08 Ω in the kernel; **aux: rest + η × 36.5 mW, + V_rms × I_rms,line** (dp_va wrapped). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 44.641 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.5386 | PRE v 3.0 y 0 mA (29 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.5622 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.6088 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.6084 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.6098 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.6029 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.5964 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.5941 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.5968 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.5388 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.5389 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.5371 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.5578 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.6065 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.6085 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.6106 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.6054 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.5956 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.5962 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.5934 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.5371 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.5373 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.5404 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.5630 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.6114 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.6121 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.6131 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.6080 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.5971 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.5967 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.5934 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.5404 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.5404 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.5483 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.5717 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.6189 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.6205 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.6188 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.6161 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.6070 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.6071 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.6040 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.5485 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.5484 | PRE v 3.0 y 0 mA (25 s) |

Worst phase: φ_AC 0.875π, burst 75 ms: **4.6205 VA**.

## Keys

- R10-B-PHASE: 4.6205

_job 04-BL-tmin-b: 1097 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-05-BL-tmax-a -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: BL. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## BL. Persistent single fault from 1 s: DP with the rev 11e trip, τ, P_CAP and aux

R97 36.1 k / R98 23.7 k; trip 487.04 / 495.40 / 503.84 mA; I_th billed **507.05 mA**; τ 45.962 ms (R10TAUIDX 2); P_CAP 1.2360 W; Q162 0.08 Ω in the kernel; **aux: rest + η × 36.5 mW, + V_rms × I_rms,line** (dp_va wrapped). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 45.962 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.5617 | PRE v 3.0 y 0 mA (29 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.5881 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.6315 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.6348 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.6320 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.6268 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.6196 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.6209 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.6185 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.5617 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.5617 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.5550 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.5834 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.6263 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.6288 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.6240 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.6166 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.6115 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.6126 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.6079 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.5549 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.5550 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.5584 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.5884 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.6304 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.6319 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.6263 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.6162 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.6138 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.6129 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.6103 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.5582 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.5581 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.5666 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.5961 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.6391 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.6380 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.6342 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.6241 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.6236 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.6229 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.6192 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.5665 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.5663 | PRE v 3.0 y 0 mA (25 s) |

Worst phase: φ_AC 0.375π, burst 70 ms: **4.6391 VA**.

## Keys

- R10-B-PHASE: 4.6391

_job 05-BL-tmax-a: 1098 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-06-BL-tmax-b -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: BL. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## BL. Persistent single fault from 1 s: DP with the rev 11e trip, τ, P_CAP and aux

R97 36.1 k / R98 23.7 k; trip 487.04 / 495.40 / 503.84 mA; I_th billed **507.05 mA**; τ 45.962 ms (R10TAUIDX 2); P_CAP 1.2360 W; Q162 0.08 Ω in the kernel; **aux: rest + η × 36.5 mW, + V_rms × I_rms,line** (dp_va wrapped). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 45.962 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.5546 | PRE v 3.0 y 0 mA (29 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.5782 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.6247 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.6242 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.6256 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.6183 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.6126 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.6116 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.6152 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.5549 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.5550 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.5546 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.5752 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.6237 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.6257 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.6278 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.6228 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.6131 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.6122 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.6103 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.5546 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.5548 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.5577 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.5803 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.6285 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.6292 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.6302 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.6251 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.6143 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.6129 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.6103 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.5578 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.5578 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.5655 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.5888 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.6358 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.6374 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.6357 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.6330 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.6235 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.6232 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.6207 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.5657 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.5655 | PRE v 3.0 y 0 mA (25 s) |

Worst phase: φ_AC 0.875π, burst 75 ms: **4.6374 VA**.

## Keys

- R10-B-PHASE: 4.6374

_job 06-BL-tmax-b: 1097 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-07-F1-b2-C12a -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: F1. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## F1. First second, DP (rev 10 section F re-run at the rev 11e τ / I_th / P_CAP with aux; ruling 7739664011 item 5)

I_th 507.05 mA, τ 45.962 ms. The operative first-second bound is the τ-independent precharge method (rev 11d §3.3, re-run in section F of the calc job); this DP re-run checks the R_F change.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.0000π | 40.00 | 0 | 15.177 |
| b2 | ×1.2 | 0.0000π | 40.00 | 5 | 7.160 |
| b2 | ×1.2 | 0.0000π | 40.00 | 10 | 6.362 |
| b2 | ×1.2 | 0.0000π | 40.00 | 20 | 4.630 |
| b2 | ×1.2 | 0.0000π | 40.00 | 50 | 3.855 |
| b2 | ×1.2 | 0.0000π | 40.00 | 100 | 3.803 |
| b2 | ×1.2 | 0.0000π | 40.00 | 150 | 3.907 |
| b2 | ×1.2 | 0.0000π | 40.00 | 200 | 4.041 |
| b2 | ×1.2 | 0.0000π | 80.00 | 0 | 15.168 |
| b2 | ×1.2 | 0.0000π | 80.00 | 5 | 7.146 |
| b2 | ×1.2 | 0.0000π | 80.00 | 10 | 6.339 |
| b2 | ×1.2 | 0.0000π | 80.00 | 20 | 4.655 |
| b2 | ×1.2 | 0.0000π | 80.00 | 50 | 3.858 |
| b2 | ×1.2 | 0.0000π | 80.00 | 100 | 3.804 |
| b2 | ×1.2 | 0.0000π | 80.00 | 150 | 3.987 |
| b2 | ×1.2 | 0.0000π | 80.00 | 200 | 4.095 |
| b2 | ×1.2 | 0.0000π | 120.00 | 0 | 15.192 |
| b2 | ×1.2 | 0.0000π | 120.00 | 5 | 7.181 |
| b2 | ×1.2 | 0.0000π | 120.00 | 10 | 6.379 |
| b2 | ×1.2 | 0.0000π | 120.00 | 20 | 4.643 |
| b2 | ×1.2 | 0.0000π | 120.00 | 50 | 3.859 |
| b2 | ×1.2 | 0.0000π | 120.00 | 100 | 3.804 |
| b2 | ×1.2 | 0.0000π | 120.00 | 150 | 3.978 |
| b2 | ×1.2 | 0.0000π | 120.00 | 200 | 4.081 |
| b2 | ×1.2 | 0.1250π | 40.00 | 0 | 15.412 |
| b2 | ×1.2 | 0.1250π | 40.00 | 5 | 6.444 |
| b2 | ×1.2 | 0.1250π | 40.00 | 10 | 6.342 |
| b2 | ×1.2 | 0.1250π | 40.00 | 20 | 4.333 |
| b2 | ×1.2 | 0.1250π | 40.00 | 50 | 3.854 |
| b2 | ×1.2 | 0.1250π | 40.00 | 100 | 3.801 |
| b2 | ×1.2 | 0.1250π | 40.00 | 150 | 3.903 |
| b2 | ×1.2 | 0.1250π | 40.00 | 200 | 4.041 |
| b2 | ×1.2 | 0.1250π | 80.00 | 0 | 15.403 |
| b2 | ×1.2 | 0.1250π | 80.00 | 5 | 6.427 |
| b2 | ×1.2 | 0.1250π | 80.00 | 10 | 6.323 |
| b2 | ×1.2 | 0.1250π | 80.00 | 20 | 4.344 |
| b2 | ×1.2 | 0.1250π | 80.00 | 50 | 3.857 |
| b2 | ×1.2 | 0.1250π | 80.00 | 100 | 3.801 |
| b2 | ×1.2 | 0.1250π | 80.00 | 150 | 3.985 |
| b2 | ×1.2 | 0.1250π | 80.00 | 200 | 4.092 |
| b2 | ×1.2 | 0.1250π | 120.00 | 0 | 15.425 |
| b2 | ×1.2 | 0.1250π | 120.00 | 5 | 6.467 |
| b2 | ×1.2 | 0.1250π | 120.00 | 10 | 6.359 |
| b2 | ×1.2 | 0.1250π | 120.00 | 20 | 4.345 |
| b2 | ×1.2 | 0.1250π | 120.00 | 50 | 3.858 |
| b2 | ×1.2 | 0.1250π | 120.00 | 100 | 3.801 |
| b2 | ×1.2 | 0.1250π | 120.00 | 150 | 3.974 |
| b2 | ×1.2 | 0.1250π | 120.00 | 200 | 4.076 |
| b2 | ×1.2 | 0.2500π | 40.00 | 0 | 16.197 |
| b2 | ×1.2 | 0.2500π | 40.00 | 5 | 6.842 |
| b2 | ×1.2 | 0.2500π | 40.00 | 10 | 5.908 |
| b2 | ×1.2 | 0.2500π | 40.00 | 20 | 4.224 |
| b2 | ×1.2 | 0.2500π | 40.00 | 50 | 3.849 |
| b2 | ×1.2 | 0.2500π | 40.00 | 100 | 3.791 |
| b2 | ×1.2 | 0.2500π | 40.00 | 150 | 3.893 |
| b2 | ×1.2 | 0.2500π | 40.00 | 200 | 4.036 |
| b2 | ×1.2 | 0.2500π | 80.00 | 0 | 16.188 |
| b2 | ×1.2 | 0.2500π | 80.00 | 5 | 6.824 |
| b2 | ×1.2 | 0.2500π | 80.00 | 10 | 5.886 |
| b2 | ×1.2 | 0.2500π | 80.00 | 20 | 4.227 |
| b2 | ×1.2 | 0.2500π | 80.00 | 50 | 3.853 |
| b2 | ×1.2 | 0.2500π | 80.00 | 100 | 3.792 |
| b2 | ×1.2 | 0.2500π | 80.00 | 150 | 3.976 |
| b2 | ×1.2 | 0.2500π | 80.00 | 200 | 4.084 |
| b2 | ×1.2 | 0.2500π | 120.00 | 0 | 16.210 |
| b2 | ×1.2 | 0.2500π | 120.00 | 5 | 6.865 |
| b2 | ×1.2 | 0.2500π | 120.00 | 10 | 5.925 |
| b2 | ×1.2 | 0.2500π | 120.00 | 20 | 4.236 |
| b2 | ×1.2 | 0.2500π | 120.00 | 50 | 3.855 |
| b2 | ×1.2 | 0.2500π | 120.00 | 100 | 3.792 |
| b2 | ×1.2 | 0.2500π | 120.00 | 150 | 3.965 |
| b2 | ×1.2 | 0.2500π | 120.00 | 200 | 4.068 |
| b2 | ×1.2 | 0.3750π | 40.00 | 0 | 16.585 |
| b2 | ×1.2 | 0.3750π | 40.00 | 5 | 7.765 |
| b2 | ×1.2 | 0.3750π | 40.00 | 10 | 5.352 |
| b2 | ×1.2 | 0.3750π | 40.00 | 20 | 4.299 |
| b2 | ×1.2 | 0.3750π | 40.00 | 50 | 3.858 |
| b2 | ×1.2 | 0.3750π | 40.00 | 100 | 3.793 |
| b2 | ×1.2 | 0.3750π | 40.00 | 150 | 3.893 |
| b2 | ×1.2 | 0.3750π | 40.00 | 200 | 4.036 |
| b2 | ×1.2 | 0.3750π | 80.00 | 0 | 16.575 |
| b2 | ×1.2 | 0.3750π | 80.00 | 5 | 7.748 |
| b2 | ×1.2 | 0.3750π | 80.00 | 10 | 5.336 |
| b2 | ×1.2 | 0.3750π | 80.00 | 20 | 4.302 |
| b2 | ×1.2 | 0.3750π | 80.00 | 50 | 3.862 |
| b2 | ×1.2 | 0.3750π | 80.00 | 100 | 3.794 |
| b2 | ×1.2 | 0.3750π | 80.00 | 150 | 3.976 |
| b2 | ×1.2 | 0.3750π | 80.00 | 200 | 4.084 |
| b2 | ×1.2 | 0.3750π | 120.00 | 0 | 16.598 |
| b2 | ×1.2 | 0.3750π | 120.00 | 5 | 7.785 |
| b2 | ×1.2 | 0.3750π | 120.00 | 10 | 5.371 |
| b2 | ×1.2 | 0.3750π | 120.00 | 20 | 4.312 |
| b2 | ×1.2 | 0.3750π | 120.00 | 50 | 3.863 |
| b2 | ×1.2 | 0.3750π | 120.00 | 100 | 3.793 |
| b2 | ×1.2 | 0.3750π | 120.00 | 150 | 3.964 |
| b2 | ×1.2 | 0.3750π | 120.00 | 200 | 4.067 |

b2 grid residual (this job): max adjacent Δ 0.083 VA per burst step, 0.924 VA per phase step; half-step estimate 16.598 + 0.504 = **17.102 VA**.

b2 worst **16.598 VA** (C ×1.2, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.504
- R10-F-b2: 16.598

_job 07-F1-b2-C12a: 1719 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-08-F1-b2-C12b -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: F1. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## F1. First second, DP (rev 10 section F re-run at the rev 11e τ / I_th / P_CAP with aux; ruling 7739664011 item 5)

I_th 507.05 mA, τ 45.962 ms. The operative first-second bound is the τ-independent precharge method (rev 11d §3.3, re-run in section F of the calc job); this DP re-run checks the R_F change.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.5000π | 40.00 | 0 | 16.198 |
| b2 | ×1.2 | 0.5000π | 40.00 | 5 | 9.228 |
| b2 | ×1.2 | 0.5000π | 40.00 | 10 | 5.345 |
| b2 | ×1.2 | 0.5000π | 40.00 | 20 | 4.401 |
| b2 | ×1.2 | 0.5000π | 40.00 | 50 | 3.858 |
| b2 | ×1.2 | 0.5000π | 40.00 | 100 | 3.804 |
| b2 | ×1.2 | 0.5000π | 40.00 | 150 | 3.906 |
| b2 | ×1.2 | 0.5000π | 40.00 | 200 | 4.043 |
| b2 | ×1.2 | 0.5000π | 80.00 | 0 | 16.190 |
| b2 | ×1.2 | 0.5000π | 80.00 | 5 | 9.213 |
| b2 | ×1.2 | 0.5000π | 80.00 | 10 | 5.328 |
| b2 | ×1.2 | 0.5000π | 80.00 | 20 | 4.410 |
| b2 | ×1.2 | 0.5000π | 80.00 | 50 | 3.860 |
| b2 | ×1.2 | 0.5000π | 80.00 | 100 | 3.803 |
| b2 | ×1.2 | 0.5000π | 80.00 | 150 | 3.991 |
| b2 | ×1.2 | 0.5000π | 80.00 | 200 | 4.099 |
| b2 | ×1.2 | 0.5000π | 120.00 | 0 | 16.213 |
| b2 | ×1.2 | 0.5000π | 120.00 | 5 | 9.245 |
| b2 | ×1.2 | 0.5000π | 120.00 | 10 | 5.366 |
| b2 | ×1.2 | 0.5000π | 120.00 | 20 | 4.416 |
| b2 | ×1.2 | 0.5000π | 120.00 | 50 | 3.861 |
| b2 | ×1.2 | 0.5000π | 120.00 | 100 | 3.803 |
| b2 | ×1.2 | 0.5000π | 120.00 | 150 | 3.978 |
| b2 | ×1.2 | 0.5000π | 120.00 | 200 | 4.081 |
| b2 | ×1.2 | 0.6250π | 40.00 | 0 | 15.355 |
| b2 | ×1.2 | 0.6250π | 40.00 | 5 | 10.896 |
| b2 | ×1.2 | 0.6250π | 40.00 | 10 | 5.700 |
| b2 | ×1.2 | 0.6250π | 40.00 | 20 | 4.506 |
| b2 | ×1.2 | 0.6250π | 40.00 | 50 | 3.846 |
| b2 | ×1.2 | 0.6250π | 40.00 | 100 | 3.801 |
| b2 | ×1.2 | 0.6250π | 40.00 | 150 | 3.911 |
| b2 | ×1.2 | 0.6250π | 40.00 | 200 | 4.043 |
| b2 | ×1.2 | 0.6250π | 80.00 | 0 | 15.349 |
| b2 | ×1.2 | 0.6250π | 80.00 | 5 | 10.882 |
| b2 | ×1.2 | 0.6250π | 80.00 | 10 | 5.682 |
| b2 | ×1.2 | 0.6250π | 80.00 | 20 | 4.524 |
| b2 | ×1.2 | 0.6250π | 80.00 | 50 | 3.847 |
| b2 | ×1.2 | 0.6250π | 80.00 | 100 | 3.802 |
| b2 | ×1.2 | 0.6250π | 80.00 | 150 | 3.994 |
| b2 | ×1.2 | 0.6250π | 80.00 | 200 | 4.102 |
| b2 | ×1.2 | 0.6250π | 120.00 | 0 | 15.372 |
| b2 | ×1.2 | 0.6250π | 120.00 | 5 | 10.910 |
| b2 | ×1.2 | 0.6250π | 120.00 | 10 | 5.721 |
| b2 | ×1.2 | 0.6250π | 120.00 | 20 | 4.520 |
| b2 | ×1.2 | 0.6250π | 120.00 | 50 | 3.850 |
| b2 | ×1.2 | 0.6250π | 120.00 | 100 | 3.801 |
| b2 | ×1.2 | 0.6250π | 120.00 | 150 | 3.985 |
| b2 | ×1.2 | 0.6250π | 120.00 | 200 | 4.087 |
| b2 | ×1.2 | 0.7500π | 40.00 | 0 | 14.942 |
| b2 | ×1.2 | 0.7500π | 40.00 | 5 | 11.009 |
| b2 | ×1.2 | 0.7500π | 40.00 | 10 | 6.064 |
| b2 | ×1.2 | 0.7500π | 40.00 | 20 | 4.603 |
| b2 | ×1.2 | 0.7500π | 40.00 | 50 | 3.842 |
| b2 | ×1.2 | 0.7500π | 40.00 | 100 | 3.791 |
| b2 | ×1.2 | 0.7500π | 40.00 | 150 | 3.902 |
| b2 | ×1.2 | 0.7500π | 40.00 | 200 | 4.037 |
| b2 | ×1.2 | 0.7500π | 80.00 | 0 | 14.935 |
| b2 | ×1.2 | 0.7500π | 80.00 | 5 | 10.994 |
| b2 | ×1.2 | 0.7500π | 80.00 | 10 | 6.047 |
| b2 | ×1.2 | 0.7500π | 80.00 | 20 | 4.644 |
| b2 | ×1.2 | 0.7500π | 80.00 | 50 | 3.844 |
| b2 | ×1.2 | 0.7500π | 80.00 | 100 | 3.792 |
| b2 | ×1.2 | 0.7500π | 80.00 | 150 | 3.983 |
| b2 | ×1.2 | 0.7500π | 80.00 | 200 | 4.092 |
| b2 | ×1.2 | 0.7500π | 120.00 | 0 | 14.961 |
| b2 | ×1.2 | 0.7500π | 120.00 | 5 | 11.025 |
| b2 | ×1.2 | 0.7500π | 120.00 | 10 | 6.085 |
| b2 | ×1.2 | 0.7500π | 120.00 | 20 | 4.616 |
| b2 | ×1.2 | 0.7500π | 120.00 | 50 | 3.847 |
| b2 | ×1.2 | 0.7500π | 120.00 | 100 | 3.791 |
| b2 | ×1.2 | 0.7500π | 120.00 | 150 | 3.975 |
| b2 | ×1.2 | 0.7500π | 120.00 | 200 | 4.078 |
| b2 | ×1.2 | 0.8750π | 40.00 | 0 | 15.094 |
| b2 | ×1.2 | 0.8750π | 40.00 | 5 | 9.244 |
| b2 | ×1.2 | 0.8750π | 40.00 | 10 | 6.307 |
| b2 | ×1.2 | 0.8750π | 40.00 | 20 | 4.668 |
| b2 | ×1.2 | 0.8750π | 40.00 | 50 | 3.846 |
| b2 | ×1.2 | 0.8750π | 40.00 | 100 | 3.793 |
| b2 | ×1.2 | 0.8750π | 40.00 | 150 | 3.901 |
| b2 | ×1.2 | 0.8750π | 40.00 | 200 | 4.037 |
| b2 | ×1.2 | 0.8750π | 80.00 | 0 | 15.086 |
| b2 | ×1.2 | 0.8750π | 80.00 | 5 | 9.229 |
| b2 | ×1.2 | 0.8750π | 80.00 | 10 | 6.289 |
| b2 | ×1.2 | 0.8750π | 80.00 | 20 | 4.706 |
| b2 | ×1.2 | 0.8750π | 80.00 | 50 | 3.848 |
| b2 | ×1.2 | 0.8750π | 80.00 | 100 | 3.793 |
| b2 | ×1.2 | 0.8750π | 80.00 | 150 | 3.980 |
| b2 | ×1.2 | 0.8750π | 80.00 | 200 | 4.089 |
| b2 | ×1.2 | 0.8750π | 120.00 | 0 | 15.112 |
| b2 | ×1.2 | 0.8750π | 120.00 | 5 | 9.262 |
| b2 | ×1.2 | 0.8750π | 120.00 | 10 | 6.325 |
| b2 | ×1.2 | 0.8750π | 120.00 | 20 | 4.681 |
| b2 | ×1.2 | 0.8750π | 120.00 | 50 | 3.851 |
| b2 | ×1.2 | 0.8750π | 120.00 | 100 | 3.793 |
| b2 | ×1.2 | 0.8750π | 120.00 | 150 | 3.974 |
| b2 | ×1.2 | 0.8750π | 120.00 | 200 | 4.077 |

b2 grid residual (this job): max adjacent Δ 0.084 VA per burst step, 1.766 VA per phase step; half-step estimate 16.213 + 0.925 = **17.138 VA**.

b2 worst **16.213 VA** (C ×1.2, φ_AC 0.5000π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.925
- R10-F-b2: 16.213

_job 08-F1-b2-C12b: 1717 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-09-F1-b2b3-C08 -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: F1. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## F1. First second, DP (rev 10 section F re-run at the rev 11e τ / I_th / P_CAP with aux; ruling 7739664011 item 5)

I_th 507.05 mA, τ 45.962 ms. The operative first-second bound is the τ-independent precharge method (rev 11d §3.3, re-run in section F of the calc job); this DP re-run checks the R_F change.

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×0.8 | 0.0000π | 40.00 | 0 | 12.165 |
| b2 | ×0.8 | 0.0000π | 40.00 | 100 | 3.806 |
| b2 | ×0.8 | 0.0000π | 40.00 | 150 | 3.930 |
| b2 | ×0.8 | 0.0000π | 40.00 | 200 | 4.068 |
| b2 | ×0.8 | 0.0000π | 80.00 | 0 | 12.158 |
| b2 | ×0.8 | 0.0000π | 80.00 | 100 | 3.806 |
| b2 | ×0.8 | 0.0000π | 80.00 | 150 | 4.015 |
| b2 | ×0.8 | 0.0000π | 80.00 | 200 | 4.133 |
| b2 | ×0.8 | 0.0000π | 120.00 | 0 | 12.172 |
| b2 | ×0.8 | 0.0000π | 120.00 | 100 | 3.807 |
| b2 | ×0.8 | 0.0000π | 120.00 | 150 | 4.005 |
| b2 | ×0.8 | 0.0000π | 120.00 | 200 | 4.116 |
| b2 | ×0.8 | 0.1250π | 40.00 | 0 | 12.431 |
| b2 | ×0.8 | 0.1250π | 40.00 | 100 | 3.796 |
| b2 | ×0.8 | 0.1250π | 40.00 | 150 | 3.920 |
| b2 | ×0.8 | 0.1250π | 40.00 | 200 | 4.060 |
| b2 | ×0.8 | 0.1250π | 80.00 | 0 | 12.423 |
| b2 | ×0.8 | 0.1250π | 80.00 | 100 | 3.796 |
| b2 | ×0.8 | 0.1250π | 80.00 | 150 | 4.005 |
| b2 | ×0.8 | 0.1250π | 80.00 | 200 | 4.122 |
| b2 | ×0.8 | 0.1250π | 120.00 | 0 | 12.436 |
| b2 | ×0.8 | 0.1250π | 120.00 | 100 | 3.797 |
| b2 | ×0.8 | 0.1250π | 120.00 | 150 | 3.995 |
| b2 | ×0.8 | 0.1250π | 120.00 | 200 | 4.106 |
| b2 | ×0.8 | 0.2500π | 40.00 | 0 | 13.374 |
| b2 | ×0.8 | 0.2500π | 40.00 | 100 | 3.793 |
| b2 | ×0.8 | 0.2500π | 40.00 | 150 | 3.916 |
| b2 | ×0.8 | 0.2500π | 40.00 | 200 | 4.060 |
| b2 | ×0.8 | 0.2500π | 80.00 | 0 | 13.366 |
| b2 | ×0.8 | 0.2500π | 80.00 | 100 | 3.794 |
| b2 | ×0.8 | 0.2500π | 80.00 | 150 | 4.002 |
| b2 | ×0.8 | 0.2500π | 80.00 | 200 | 4.120 |
| b2 | ×0.8 | 0.2500π | 120.00 | 0 | 13.379 |
| b2 | ×0.8 | 0.2500π | 120.00 | 100 | 3.794 |
| b2 | ×0.8 | 0.2500π | 120.00 | 150 | 3.991 |
| b2 | ×0.8 | 0.2500π | 120.00 | 200 | 4.103 |
| b2 | ×0.8 | 0.3750π | 40.00 | 0 | 13.947 |
| b2 | ×0.8 | 0.3750π | 40.00 | 100 | 3.805 |
| b2 | ×0.8 | 0.3750π | 40.00 | 150 | 3.923 |
| b2 | ×0.8 | 0.3750π | 40.00 | 200 | 4.067 |
| b2 | ×0.8 | 0.3750π | 80.00 | 0 | 13.939 |
| b2 | ×0.8 | 0.3750π | 80.00 | 100 | 3.805 |
| b2 | ×0.8 | 0.3750π | 80.00 | 150 | 4.012 |
| b2 | ×0.8 | 0.3750π | 80.00 | 200 | 4.130 |
| b2 | ×0.8 | 0.3750π | 120.00 | 0 | 13.953 |
| b2 | ×0.8 | 0.3750π | 120.00 | 100 | 3.805 |
| b2 | ×0.8 | 0.3750π | 120.00 | 150 | 3.997 |
| b2 | ×0.8 | 0.3750π | 120.00 | 200 | 4.109 |
| b2 | ×0.8 | 0.5000π | 40.00 | 0 | 13.664 |
| b2 | ×0.8 | 0.5000π | 40.00 | 100 | 3.808 |
| b2 | ×0.8 | 0.5000π | 40.00 | 150 | 3.933 |
| b2 | ×0.8 | 0.5000π | 40.00 | 200 | 4.071 |
| b2 | ×0.8 | 0.5000π | 80.00 | 0 | 13.658 |
| b2 | ×0.8 | 0.5000π | 80.00 | 100 | 3.807 |
| b2 | ×0.8 | 0.5000π | 80.00 | 150 | 4.020 |
| b2 | ×0.8 | 0.5000π | 80.00 | 200 | 4.138 |
| b2 | ×0.8 | 0.5000π | 120.00 | 0 | 13.670 |
| b2 | ×0.8 | 0.5000π | 120.00 | 100 | 3.806 |
| b2 | ×0.8 | 0.5000π | 120.00 | 150 | 4.008 |
| b2 | ×0.8 | 0.5000π | 120.00 | 200 | 4.120 |
| b2 | ×0.8 | 0.6250π | 40.00 | 0 | 12.748 |
| b2 | ×0.8 | 0.6250π | 40.00 | 100 | 3.797 |
| b2 | ×0.8 | 0.6250π | 40.00 | 150 | 3.931 |
| b2 | ×0.8 | 0.6250π | 40.00 | 200 | 4.065 |
| b2 | ×0.8 | 0.6250π | 80.00 | 0 | 12.743 |
| b2 | ×0.8 | 0.6250π | 80.00 | 100 | 3.798 |
| b2 | ×0.8 | 0.6250π | 80.00 | 150 | 4.014 |
| b2 | ×0.8 | 0.6250π | 80.00 | 200 | 4.132 |
| b2 | ×0.8 | 0.6250π | 120.00 | 0 | 12.755 |
| b2 | ×0.8 | 0.6250π | 120.00 | 100 | 3.796 |
| b2 | ×0.8 | 0.6250π | 120.00 | 150 | 4.007 |
| b2 | ×0.8 | 0.6250π | 120.00 | 200 | 4.119 |
| b2 | ×0.8 | 0.7500π | 40.00 | 0 | 12.026 |
| b2 | ×0.8 | 0.7500π | 40.00 | 100 | 3.794 |
| b2 | ×0.8 | 0.7500π | 40.00 | 150 | 3.926 |
| b2 | ×0.8 | 0.7500π | 40.00 | 200 | 4.062 |
| b2 | ×0.8 | 0.7500π | 80.00 | 0 | 12.021 |
| b2 | ×0.8 | 0.7500π | 80.00 | 100 | 3.795 |
| b2 | ×0.8 | 0.7500π | 80.00 | 150 | 4.009 |
| b2 | ×0.8 | 0.7500π | 80.00 | 200 | 4.128 |
| b2 | ×0.8 | 0.7500π | 120.00 | 0 | 12.034 |
| b2 | ×0.8 | 0.7500π | 120.00 | 100 | 3.793 |
| b2 | ×0.8 | 0.7500π | 120.00 | 150 | 4.002 |
| b2 | ×0.8 | 0.7500π | 120.00 | 200 | 4.114 |
| b2 | ×0.8 | 0.8750π | 40.00 | 0 | 12.136 |
| b2 | ×0.8 | 0.8750π | 40.00 | 100 | 3.805 |
| b2 | ×0.8 | 0.8750π | 40.00 | 150 | 3.932 |
| b2 | ×0.8 | 0.8750π | 40.00 | 200 | 4.068 |
| b2 | ×0.8 | 0.8750π | 80.00 | 0 | 12.130 |
| b2 | ×0.8 | 0.8750π | 80.00 | 100 | 3.805 |
| b2 | ×0.8 | 0.8750π | 80.00 | 150 | 4.014 |
| b2 | ×0.8 | 0.8750π | 80.00 | 200 | 4.133 |
| b2 | ×0.8 | 0.8750π | 120.00 | 0 | 12.144 |
| b2 | ×0.8 | 0.8750π | 120.00 | 100 | 3.806 |
| b2 | ×0.8 | 0.8750π | 120.00 | 150 | 4.008 |
| b2 | ×0.8 | 0.8750π | 120.00 | 200 | 4.120 |
| b3 (floor 15.97 V) | ×0.8 | 0.000π | 40.00 | – | 5.557 |
| b3 (floor 15.97 V) | ×0.8 | 0.000π | 80.00 | – | 5.557 |
| b3 (floor 15.97 V) | ×0.8 | 0.000π | 120.00 | – | 5.557 |
| b3 (floor 15.97 V) | ×0.8 | 0.125π | 40.00 | – | 5.420 |
| b3 (floor 15.97 V) | ×0.8 | 0.125π | 80.00 | – | 5.419 |
| b3 (floor 15.97 V) | ×0.8 | 0.125π | 120.00 | – | 5.420 |
| b3 (floor 15.97 V) | ×0.8 | 0.250π | 40.00 | – | 5.494 |
| b3 (floor 15.97 V) | ×0.8 | 0.250π | 80.00 | – | 5.494 |
| b3 (floor 15.97 V) | ×0.8 | 0.250π | 120.00 | – | 5.494 |
| b3 (floor 15.97 V) | ×0.8 | 0.375π | 40.00 | – | 5.852 |
| b3 (floor 15.97 V) | ×0.8 | 0.375π | 80.00 | – | 5.852 |
| b3 (floor 15.97 V) | ×0.8 | 0.375π | 120.00 | – | 5.852 |
| b3 (floor 15.97 V) | ×0.8 | 0.500π | 40.00 | – | 6.589 |
| b3 (floor 15.97 V) | ×0.8 | 0.500π | 80.00 | – | 6.588 |
| b3 (floor 15.97 V) | ×0.8 | 0.500π | 120.00 | – | 6.588 |
| b3 (floor 15.97 V) | ×0.8 | 0.625π | 40.00 | – | 7.680 |
| b3 (floor 15.97 V) | ×0.8 | 0.625π | 80.00 | – | 7.680 |
| b3 (floor 15.97 V) | ×0.8 | 0.625π | 120.00 | – | 7.679 |
| b3 (floor 15.97 V) | ×0.8 | 0.750π | 40.00 | – | 7.850 |
| b3 (floor 15.97 V) | ×0.8 | 0.750π | 80.00 | – | 7.850 |
| b3 (floor 15.97 V) | ×0.8 | 0.750π | 120.00 | – | 7.850 |
| b3 (floor 15.97 V) | ×0.8 | 0.875π | 40.00 | – | 6.493 |
| b3 (floor 15.97 V) | ×0.8 | 0.875π | 80.00 | – | 6.493 |
| b3 (floor 15.97 V) | ×0.8 | 0.875π | 120.00 | – | 6.493 |

b2 grid residual (this job): max adjacent Δ 0.089 VA per burst step, 0.943 VA per phase step; half-step estimate 13.953 + 0.516 = **14.469 VA**.

b2 worst **13.953 VA** (C ×0.8, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

b3 worst **7.850 VA** (C ×0.8, φ_AC 0.7500π, burst 40.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.516
- R10-F-b2: 13.953
- R10-F-b3: 7.850

_job 09-F1-b2b3-C08: 2636 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-10-D-ref -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| p: **retry enable: ceiling −100 mW, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s** | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| o: retry enable, ceiling −20 mW (rev 9 step, reference) | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| q: retry enable, no ceiling (WIN hold) | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| a: reference: no ceiling, no hold | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| k: retry enable, W = 100 ms (UX floor) | 100 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-p: 3.22365
- R10-D-o: 3.22365
- R10-D-q: 3.22365
- R10-D-a: 3.22365
- R10-D-k: 3.22365

_job 10-D-ref: 1621 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-11-D-por -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 27370 runs at (33.0, 0.5, 0.8, 0.95), stage B 1512 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| h: **boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms** | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| l: boot / DU8, island POR at t_en + 3.0 s | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| m: boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| g: sensitivity: island POR at t_en + 0.10 s | 794 ms | 3.19467 | +55.3 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| n: S3 broken: island POR at the enable (b = 0) | 794 ms | 3.19635 | +53.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| i: boot / DU8, island POR at t_en + 1.5 s | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| j: boot / DU8, island POR at t_en + 2.0 s | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-h: 3.19020
- R10-D-l: 3.19020
- R10-D-m: 3.19020
- R10-D-g: 3.19467
- R10-D-n: 3.19635
- R10-D-i: 3.19020
- R10-D-j: 3.19020

_job 11-D-por: 2992 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-12-D-glitch -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| y: RUN_ON_AC glitch ≤ 0.5 ms: W = 0 (no ceiling, no hold), island off (b 1.30 s), inrush 0.5 ms at I_OS max (charge bound: the branch drew ≤ I_OS × t_off while off) | 0 ms | 3.16397 | +86.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| x: RUN_ON_AC glitch 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.16397 | +86.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| u: RUN_ON_AC glitch 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.16397 | +86.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| w: RUN_ON_AC glitch 3 ms, island off, W 792 ms, full 3 ms inrush | 792 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| v: x over-billed: glitch 0.5 ms, W 347 ms, full 3 ms inrush (rev 10 first run) | 347 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-y: 3.16397
- R10-D-x: 3.16397
- R10-D-u: 3.16397
- R10-D-w: 3.19020
- R10-D-v: 3.19020

_job 12-D-glitch: 1924 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-13-D-on-a -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| A: rev 11 gap 0.2 ms, island ON, W 0 ms, inrush 0.2 ms | 0 ms | 3.16762 | +82.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -8 ms |
| B: rev 11 gap 0.5 ms, island ON, W 347 ms, inrush 0.5 ms | 347 ms | 3.17356 | +76.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| C: rev 11 gap 1 ms, island ON, W 656 ms, inrush 1 ms | 656 ms | 3.18357 | +66.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| D: rev 11 gap 3 ms, island ON, W 792 ms, inrush 3 ms | 792 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| E: rev 11 gap 10 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-A: 3.16762
- R10-D-B: 3.17356
- R10-D-C: 3.18357
- R10-D-D: 3.22365
- R10-D-E: 3.22365

_job 13-D-on-a: 2071 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-14-D-on-b -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| F: rev 11 gap 30 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| G: rev 11 gap 60 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| I: rev 11 gap 100 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| M: rev 11 gap 200 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22365 | +26.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| z: RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off) | 0 ms | 3.17356 | +76.4 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |

## Keys

- R10-D-F: 3.22365
- R10-D-G: 3.22365
- R10-D-I: 3.22365
- R10-D-M: 3.22365
- R10-D-z: 3.17356

_job 14-D-on-b: 1400 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-15-D-off-a -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| J: rev 11 gap 0.2 ms, island off, W 0 ms, inrush 0.2 ms | 0 ms | 3.16397 | +86.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| K: rev 11 gap 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.16397 | +86.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| L: rev 11 gap 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.16397 | +86.0 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| N: rev 11 gap 3 ms, island off, W 792 ms, inrush 3 ms | 792 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| O: rev 11 gap 10 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-J: 3.16397
- R10-D-K: 3.16397
- R10-D-L: 3.16397
- R10-D-N: 3.19020
- R10-D-O: 3.19020

_job 15-D-off-a: 1901 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


<!-- r11e-16-D-off-b -->
# H-VA-FAULT plan rev 11e numbers (va_rev11e.py)

Calculations, not measurements. Python 3.12.8. **P_CAP 1.2360 W** (U92 RT 2.49 k), R_F 453 k (τ 44.64–45.96 ms), RILIM 69.80000000000001 k, I_OS max 428.8 mA, REST_RX 1239.2 mW (P_ADD 4.3), bulk aux 36.5 mW at 45.67 V, line aux 1.02 mA rms at 33 VAC, bypass turn-on ≤ 3.04 ms (sinks ≥ 48 µA net), turn-off 6.5 ms. Sections: D. Rev 11b–11d sections re-run through va_rev11d with the rev 11e patches (rework.sim → sim_aux; R10.dp_va → dp_va_aux).

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| P: rev 11 gap 30 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| Q: rev 11 gap 60 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| R: rev 11 gap 100 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| S: rev 11 gap 200 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.19020 | +59.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-P: 3.19020
- R10-D-Q: 3.19020
- R10-D-R: 3.19020
- R10-D-S: 3.19020

_job 16-D-off-b: 1494 s on 4 cores, commit 8d29cda, run https://github.com/sslivins/thermostat/actions/runs/49613891121_


