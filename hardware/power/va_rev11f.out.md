# H-VA-FAULT plan rev 11f: model output (va_rev11f.py, vadp_rs.py)

Assembled from CI run https://github.com/sslivins/thermostat/actions/runs/49657644377 (workflow power-models, job rev11f, 18 matrix jobs, all green) at commit 776d6aa. Each job section ends with its own job/commit/run line. **These are calculations, not measurements.**

---

<!-- r11f-01-calc -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: AUX C CNT F H2 OV3 PC R RA S3 SAG SD TW W Z.

## AUX. Aux currents at datasheet maximum, every state (finding 3)

Bulk side at 45.67 V (33 VAC, V_D min):

| Load | Rev 11e | Rev 11f |
|---|---|---|
| Q150a / Q150b gate sinks (MMDT5551, R_E) | 27.0 k: 0.229 mA (V_BE 0.45) | **51.1 k, V_BE 0 bound: 0.139 mA**; + R_X 2 × 2.2 M at the clamp 0.012 mA |
| Q162 gate (to Q163) | 470 k / 1 M: 0.074 mA | **1 M / 2.2 M: 0.035 mA** |
| U156a / U156b dividers 2 × 1.0309 M | 0.089 mA | same |
| OV divider | 3.32 M + 78.7 k: 0.0136 mA | 3 × 1.00 M 0.1 % + 76.8 k ‖ R_H: 0.0149 mA |
| C_BULK leakage EEVFK2A331M (0.01 CV at rated V) | 0.330 mA | same |
| TVS I_R + Q166 I_DSS | 15 µA (SMBJ48CA est.) | 12 µA (SM15T56CAY I_RM ≤ 1 µA at 85 °C × 2 + BSS123 10 µA) |
| PF divider allowance (#9 ≥ 1 MΩ) | 0.050 mA | same |
| **Precharge / fault states only**: Q164 base 1 M (Q165 on) + Q162 G–S 2.2 M | 47 k / 100 k (rev 11e, not billed) | 0.066 mA (billed in every DP bound) |
| Q164 / Q165 drive check | — | Q164 base ≥ 34 µA vs Q162 gate pull 46 µA / h_FE min 50 = 0.9 µA; Q165 base ≥ 5.7 µA vs Q164 base 46 µA / h_FE min 30 = 1.5 µA |
| **Total, State D** | **36.5 mW** | **31.1 mW** (−5.4) |
| **Total, precharge / fault (DP billing)** | — | **34.1 mW** |

Line side (instantaneous terminal current in the sim; rms triangle inequality in the DP):

| Load | Rev 11f |
|---|---|
| Z152 feed: BAV70 → Q176 limiter (R_ZS 619 Ω 1 %, R_ZB 220 k) → ATL431 shunt | min(h_FE 300 × I_RB, V_BE 0.7 / R_ZS = 1.142 mA) + I_RB |
| Crest detector 261 k + 32.4 k | |v_t| / 293.1 k |
| Sag divider 1.00 M + 66.5 k (via D164) | |v_t| / 1.0665 M |
| **C_IN 100 nF 100 V X7R** (max 126.5 nF) | sim: signed C dv/dt of the simulated terminal voltage; DP: K_H × ω C V_rms, K_H = 2.0 (sim ratio at 33 VAC State D: **1.00**: covered) |
| I_rms at 17.5 VAC | 1.175 mA + C_IN 1.686 mA (50.1 mVA in the DP) |
| I_rms at 24.0 VAC | 1.255 mA + C_IN 2.312 mA (85.6 mVA in the DP) |
| I_rms at 33.0 VAC | 1.349 mA + C_IN 3.179 mA (149.4 mVA in the DP) |

DP billing: rest + η × **34.1 mW** (bulk aux, max of the run / precharge states, at 45.67 V) and + V_rms × (I_rms,line + K_H ω C_IN V_rms). I_UP (precharge-state line current, peak): **7.21 mA** (rev 11e 8.47; C_IN 0.22 → 0.1265 µF max, sag divider now in I_UP). State D bills the run-state bulk aux (Q165 off is structural there: PC_EN̅ inactive, BPF clear, OV below its falling threshold).

## Z. Z152 rail: ATL431 shunt, Q176 limiter, datasheet limits (finding 4)

| Load (datasheet maximum) | Current |
|---|---|
| Inherited rev 11b–11d logic (U156, LVC1G / LVC14 ×6) [verify at schematic freeze] | 150.0 µA |
| Four Z152-domain pull-ups 1 M (all low) | 19.8 µA |
| U171 / U173 TLV3012B I_Q max | 7.2 µA |
| U174 / U179 TLV7031 I_CC max | 1.8 µA |
| U181 REF3312 I_Q max [verify DS] | 8.5 µA |
| U170 / U172 LVC1G74, U177 LVC1G32, U178 LVC1G02, U180 LVC1G08: I_CC 10 µA max each | 50.0 µA |
| U175 74HC4060 I_CC max (85 °C, 6 V) | 80.0 µA |
| C_T recharge (22 nF to V_H max at 121.2 crests / s) | 12.5 µA |
| R_W discharge path (C_W recharge on PERM↑, averaged ≤ 1 / T_W) | 1.5 µA |
| Q165 inputs 3 × 470 k (OV, BPF, PC_EN̅ all high) | 31.6 µA |
| U182 ATL431 I_min max (regulation) | 80.0 µA |
| ATL431 divider 88.7 k + 100 k | 26.2 µA |
| **Total** | **0.469 mA** |

| Quantity | Value | Basis |
|---|---|---|
| Regulated rail (I_KA ≥ 80 µA) | **4.587–4.901 V** | ATL431LI V_REF 2.487–2.512 V ± V_I(dev) 27 mV, R1 88.7 k / R2 100 k 1 %, I_ref ≤ 0.7 µA × R1, ΔV_ref/ΔV_KA −2.7 mV/V, Z_KA 0.65 Ω |
| Lowest terminal crest with Z152 required | **22.97 V** | State D loaded 23.19 V; early precharge (17.5 VAC, R_ext 4 Ω, bulk 0) 22.97 V |
| Limiter, delivered (min corner) | **0.514 mA** average vs load 0.469 mA: **+10 %** | V_BE ≥ 0.4 V, h_FE ≥ 50, Q176a V_BE ≤ 1.0 V, BAV70 ≤ 0.855 V, rail at its max, 59.4 Hz |
| **Rail minimum** (ripple between crests, C_R 10 µF X7R min 6.5 µF) | **4.440 V** | the ATL431 stops sinking below its regulation point; the load is billed in full (incl. its own I_min) |
| Reset / operating margin: SN74LVC1G74 / 1G32 / 1G02 / 1G08 V_CC min | +2.79 V | rail min − 1.65 V |
| Reset / operating margin: TLV3012B V_S min | +2.64 V | rail min − 1.8 V |
| Reset / operating margin: TLV7031 V_DD min | +2.84 V | rail min − 1.6 V |
| Reset / operating margin: 74HC4060 V_CC min | +2.44 V | rail min − 2.0 V |
| Reset / operating margin: REF3312 V_IN min [verify DS] | +2.64 V | rail min − 1.8 V |
| Reset / operating margin: U156 TPS3808 V_DD min | +2.74 V | rail min − 1.7 V |
| Logic-high into the 11b thresholds | rail 4.44–4.90 V ⊂ the billed 4.4–5.0 V | inherited sections keep VZ152 = 4.4–5.0 (superset: pass) |
| **Maximum line draw** | ≤ 1.142 mA + I_RB (h_FE max 300); at the 33 VAC crest **1.330 mA** | V_BE 0.7 V bound (typical-curve guard band); datasheet-only coarse bound V_BE ≤ V_BE(sat) 1.0 V: 1.632 mA (see §R11f risk note) |
| C_Z / R_ZS short (single fault) | Q176 sense lost: I ≤ h_FE max × I_RB ≤ 64 mA peak into the ATL431 (I_KA max 15 mA): **ATL431 over-current at high line** → the rail may collapse (fail-dark: BPF / count POR) | VA: ≤ 63 mA peak line-side, a single-fault load inside 5.1 VA (≤ 33 VAC × 45 mA rms = 1.5 VA worst) |
| Hot-plug / surge | Q176a V_CE ≤ terminal 69.2 V vs 160 V; R_ZB 220 k 0805 150 V: 69.2 V |

## PC. Line-only P_CAP, luminance, store cap (lead 7747080073 / ruling)

U92 RT 2.49 k → **P_CAP 1.2360 W** (unchanged from rev 11e). Line-only rest-awake **236 cd/m²** (233 with P_ADD billed): UX accepted 233 (floor 225). State D (section D) is set by the rest-power retry state, not by P_CAP, so the rev 11f margin is bought on the aux currents.

**Store cap: 255 cd/m²** (lead ruling: the #9 basis, not 275). It is a separate cap enforced by the store / boost budget (#9) and **does not share P_CAP** (U92 limits only the line-fed rail). **P-OC10:** photometer, through the cover, line-only rest-awake ≥ 225 cd/m² at the operative RT, and store session ≤ 255 cd/m².

## OV3. OV cutoff and the transient envelope (finding 1)

```
U181 REF3312 1.25 V (Z152) → REF net: U171 IN−, U173 IN−, U174 IN+, U179 IN+ (one reference; 100 nF out)
U171 TLV3012B: IN+ = bulk × 76.8 k / (3 × 1.00 M 0.1 % + 76.8 k 0.1 %), R_H 15 M 1 % OUT → IN+; OUT = OV → 470 k → Q165 (B–E 1 M)
Q165 → Q164 (base 1 M from the bulk, B–E 100 k) → Q162 gate to source: Q162 fully OFF (no linear region)
```

| Quantity | Value | Basis |
|---|---|---|
| Rising threshold | **49.45–51.21 V** | REF3312 1.2464–1.2536 V (±0.15 %, 30 ppm/K × 45 K), V_OS ±9 mV, V_HYS ≤ 8 mV (TLV3012B, over temp), dividers 0.1 % 25 ppm/K, R_H 1 % 100 ppm/K |
| Falling threshold | **48.47–50.37 V** | V_OH = rail 4.2–4.90 V through R_H |
| Inactive in the VA corners | falling min 48.47 V vs 33 VAC bulk 45.67 V: **+2.80 V** | OV never asserts in a normal state |
| Worst-case slew | (69.2 − 49.5) V / (R_S × 0.95 = 7.79 Ω) / C_BULK min 264 µF = **9.59 V/ms** | zero bridge drop; the clamp at the terminals |
| Overdrive to the t_pd spec point | 100 mV at IN+ = **4.01 V** on the bulk | TLV3012B t_pd is specified at 100 mV overdrive |
| Cutoff delay | datasheet sum 25 µs (t_pd 4 µs at 25 °C + Q165 / Q164 5 µs + Q162 Q_g 96 nC / 5.9 mA); **design allocation 200 µs** (t_pd has no over-temperature limit: bench P-OV1) | allocation is 12× the datasheet sum |
| **Buck VIN max** | rising max 51.21 + 4.01 + 9.59 V/ms × 200 µs = **57.13 V** (datasheet sum: 55.46 V) | LMR38020 80 V: **+22.9 V** (rule ≥ 20 V) |

Search (0.1 % R_OVB × 1 % R_H). Rule (lead disposition item 1): buck VIN max ≤ 57.5 V with the 200 µs allocation and ≥ 20 V headroom; among those, keep the largest falling margin over the 33 VAC bulk. 76.8 k / 15 M qualifies (75 k gives 58.3 V; 78.7 k cuts the falling margin to ≈ +1.1 V). R_OVB is 0603 (≤ 1.7 V across it; no stocked 0805 76.8 k 0.1 % on LCSC 2026-12-15 13:57 PST).

| R_OVB | R_H | Rising | Falling | Falling − (V_B33 + 0.5) | VIN max | Headroom |
|---|---|---|---|---|---|---|
| 73.2 k | 10 M | 51.93–53.78 | 50.46–52.53 | +4.29 | 59.66 | +20.3 |
| 73.2 k | 12 M | 51.87–53.72 | 50.64–52.67 | +4.47 | 59.60 | +20.4 |
| 73.2 k | 15 M | 51.81–53.65 | 50.83–52.82 | +4.66 | 59.54 | +20.5 |
| 75 k | 10 M | 50.73–52.53 | 49.25–51.28 | +3.08 | 58.43 | +21.6 |
| 75 k | 12 M | 50.67–52.47 | 49.43–51.42 | +3.26 | 58.37 | +21.6 |
| 75 k | 15 M | 50.60–52.40 | 49.62–51.57 | +3.45 | 58.31 | +21.7 |
| 76.8 k | 10 M | 49.57–51.34 | 48.10–50.08 | +1.93 | 57.25 | +22.7 |
| 76.8 k | 12 M | 49.51–51.27 | 48.28–50.23 | +2.11 | 57.19 | +22.8 |
| **76.8 k** | 15 M | 49.45–51.21 | 48.47–50.37 | +2.30 | 57.13 | +22.9 |
| 78.7 k | 10 M | 48.42–50.14 | 46.94–48.88 | +0.77 | 56.07 | +23.9 |
| 78.7 k | 12 M | 48.36–50.07 | 47.12–49.03 | +0.95 | 56.01 | +24.0 |
| 78.7 k | 15 M | 48.29–50.01 | 47.31–49.17 | +1.14 | 55.95 | +24.0 |

**SM15T56CAY residual (accepted surge spec I_PP ≤ 7.8 A, 10/1000 µs, ≤ 70 °C).** From the ST datasheet: V_CL 77.4 V at 20 A, R_D 0.925 Ω, α_T 10.3e-4 /K: V_CL(7.8 A) = (77.4 − 0.925 × 12.2) × (1 + α_T × 45 K) = **69.18 V** at 70 °C. V_RM 48 V ≥ 33 VAC crest 46.67 V; V_BR min 53.3 V.

| Part | Node | Rating (V) | Worst (V) | Headroom | Note |
|---|---|---|---|---|---|
| D5 / D6 **SM15T56CAY** (SMC) | terminals | — | — | — | the clamp |
| C_IN 100 nF 100 V X7R 0805 (C106243) | terminals | 100 | 69.2 | **+30.8** | rev 11e 250 V part dropped |
| Bridge D1–D4, crowbar D22–D25 MBRS2H100T3G (pinned part) | terminals | 100 | 69.2 | **+30.8** | STPS3150U dropped |
| Q150a / Q150b SUM90P10-19L | bridge (+) – bulk | 100 | 69.2 | **+30.8** | zero bridge drop billed |
| Q158 DMP10H400SE | bridge (+) – R_PC | 100 | 69.2 | **+30.8** |  |
| Q162 SQD40P10-40L (V_DS = bulk when cut off) | bulk – VIN | 100 | 69.2 | **+30.8** |  |
| BSS123 (Q151 Q156 Q157 Q159 Q160 Q163 Q166) | bulk nets | 100 | 69.2 | **+30.8** |  |
| C150, C_BULK EEVFK2A331M | bulk | 100 | 69.2 | **+30.8** |  |
| MMBT5401 (Q154, Q164) | bulk | 150 | 69.2 | **+80.8** |  |
| MMBT5551 Q165; MMDT5551 Q168 / Q176 / **Q181** | bulk / terminal | 160 | 69.2 | **+90.8** | Q181 follower new |
| BAS116 D181 / D182 / D_W, BAV70, BAV199 | gate / logic nets | 75 | 13.6 | **+61.4** | gate-clamped nodes (Z150 ≤ 12.6 V + V_F) |
| Bulk / terminal resistors 0805 150 V (3 × 1 M OV, 1 M sag, 1 M Q164 base, 220 k R_ZB, 2.2 M) | bulk / terminals | 150 | 69.2 | **+80.8** |  |
| R_BL 4.53 k 2512 | bulk | 200 | 69.2 | **+130.8** |  |
| LMR38020FDDAR VIN (behind the OV cutoff) | buck VIN | 80 | 57.1 | **+22.9** | 200 µs allocation |
| Buck input ceramics 100 V | buck VIN | 100 | 57.1 | **+42.9** |  |

**Smallest headroom: +22.9 V** (rule ≥ 20 V). U171 IN+ ≤ 1.73 V; U173 IN+ ≤ 4.31 V (both < the 5.5 V input limit at rail max + 0.3 only when the rail is up; with Z152 down the input current is ≤ 70 µA through ≥ 1 M, inside the ESD-diode rating [verify TLV3012B abs-max input current 10 mA]).

**Power-on.** Q162 can conduct only when Q163 (BP_DLYs, a Z152 logic output) pulls its gate through 1 M; with Z152 absent Q163 is off and G–S 2.2 M holds Q162 off. So the buck never sees VIN before U171 is powered. P-OV1 (bench): step the bulk through the threshold at 10 V/ms and measure VIN overshoot at −20 / 25 / 70 °C.

## SAG. Sag detector: no hold-clear from a loaded admitted crest (finding 2)

```
D164 BAV70 (R / C terminals) → 1.00 M 0.1 % / 66.5 k 0.1 % → U173 TLV3012B IN+ (IN− = REF): one pulse per crest above the threshold
U173 OUT → D163 BAV199 → C_T 22 nF C0G 5 % ‖ R_T 422 k 0.1 % → U174 TLV7031 IN− (IN+ = REF): OUT = SAG (high while C_T < REF)
```

| Quantity | Value | Requirement |
|---|---|---|
| Sag threshold (terminal crest) | **20.05–21.19 V** | min ≥ 16.92 V (V_RA max + 2 V_D max + 1 V: every abort-capable line is a sag) **+3.12 V**; max ≤ 21.48 V (lowest loaded admitted crest 23.19 − 1.0 V − D164 V_F max: **no hold-clear from a loaded admitted crest**) **+0.29 V** |
| T_mc (last pulse → SAG) | **8.68–12.66 ms** | > 1 / (2 × 59.4) = 8.42 ms: **+0.27 ms**; < one-missing-crest gap at c* (25.34 V, 60.6 Hz) 13.45 ms: **+0.79 ms** |
| BAV199 leakage | ≤ 80 nA billed (150 °C max) vs ≥ 2.94 µA in R_T | in T_mc min |

Stocked-value search (R_SAGB 0.1 %):

| R_SAGB | Threshold | vs min | vs max |
|---|---|---|---|
| 64.9 k | 20.50–21.67 | +3.58 | -0.19 |
| 65.7 k | 20.27–21.43 | +3.35 | +0.05 |
| **66.5 k** | 20.05–21.19 | +3.12 | +0.29 |
| 67.3 k | 19.83–20.96 | +2.90 | +0.52 |
| 68.1 k | 19.61–20.74 | +2.69 | +0.74 |

Timing and window meet every requirement.

## CNT. Count logic (finding 2)

```
U170 / U172 SN74LVC1G74: CLK = PERM, D_A = 1, D_B = Q_A, CLR̅ = CNT_CLR̅; Q̅_B → U161b PRE̅ (BPF on the 2nd counted PERM↑)
U178 SN74LVC1G02: CNT_CLR̅ = NOR(CONF, SAG)      (push-pull; Q167 and the 330 k pull-up removed)
U177 SN74LVC1G32: U175 MR = PERM̅ OR SAG        (CONF restarts on any missing crest)
U175 74HC4060: CLK = U173 pulse (120 Hz), Q14 = CONF (8192 consecutive admitted crests while PERM)
Z152 POR: C_T = 0 → SAG high → count cleared and CONF reset at power-up
U169 SN74LVC1G27 (was LVC1G08): PRE_OK = NOR(PERM, BPF, SAG)   (U161a Q, U161b Q with a 100 k pull-up: open = dark; U174 SAG)
U180 SN74LVC1G08: Q160 gate = PRE_OK AND W_ok   (precharge only while PERM low, BPF clear, no sag and the hold-off over)
```

**SAG gates the precharge (new in rev 11f).** A stuck-asserted SAG net blocks the precharge, so it is fail-dark by structure, not a counted case. At power-up the precharge waits for the first crest above the sag threshold (≤ one half-cycle, 8.4 ms at 59.4 Hz, after Z152 is valid; the 17.5 VAC unloaded crest is 24.7 V). A healthy precharge is never paused in range: the lowest precharge-loaded crest 22.97 V (section Z) − D164 V_F 0.715 V = 22.25 V vs the sag threshold max 21.19 V: **+1.06 V**.

T_conf ≥ **67.6 s** (8192 crests at 2 × 60.6 Hz); unfed-bulk decay to SD ≤ **28.4 s** (U156 dividers only; the rev 11f gate / OV / sink loads are not credited): SD fires before CONF can clear a count.

| Single fault | Outcome | Bound / evidence |
|---|---|---|
| U170 / U172 Q stuck high, CNT_CLR̅ stuck high | BPF at the next PERM↑ (nuisance-dark) | dark; P-ATT |
| U170 / U172 inert, CNT_CLR̅ stuck low (U178 out low) | count never reaches 2: SD path in range; T_W bound below range | section TW single-segment bound |
| U175 stuck (no CONF) | count cleared only by sags: nuisance-dark after a later no-sag restart | dark; P-ATT2 |
| U175 Q14 stuck high (CONF stuck on) | count held clear | SD path + section TW bound |
| **SAG net stuck asserted** (U174 out high, C_T short, U173 out low / stuck high, sag divider top open, D164 open) | U169 NOR input high: **Q160 never on, no precharge** (structural; independent of the counter and the bypass) | **fail-dark; VA ≤ 33 VAC × I_UP 7.21 mA = 0.238 VA** (coarse bound) |
| U177 / U178 SAG input stuck high (pin fault after the net) | count held clear, CONF reset; precharge gating intact. Healthy bypass: the attempt closes → normal operation | alone: State D / S3 envelope; **with a failed-open bypass (double fault): section TW** |
| U169 SAG input open / stuck low | precharge no longer paused by a sag; the counter still sees SAG | count intact: N = 2 bounds (rev 11e) unchanged |
| U169 BPF input open | 100 k pull-up to Z152 → BPF read high → Q160 off | dark (fail-dark) |
| SAG stuck released (U174 out low, R_T open) | sags no longer clear the count (outage-return sequences can latch) | dark; P-ATT2 |
| **D158 short** (forced immediate enable) | enable at closure (T_DLY = 0) | F2 row d158 (own run) |
| **U167 output stuck (BP_DLYs = 1)** | Q162 still forced off in PRE by PC_EN̅ through Q165; BPF may nuisance-latch through BPF_CLK = SD_HI | F2 row u167 (own run) |
| U179 out stuck high (W_ok always) | no hold-off: count + SD paths unchanged | single fault: no effect (count intact); with a count fault AND a failed bypass (triple): rev 11e att DP (reported) |
| U179 out stuck low / U180 out low | Q160 never on: no precharge | dark (fail-dark) |

## TW. Re-attempt hold-off T_W: one precharge segment per 200 ms window (finding 2)

```
PERM → D_W BAS116 → C_W 100 nF C0G 5 % ‖ R_W 3.3 M 1 % → U179 TLV7031 IN− (IN+ = REF): OUT = W_ok
U180 SN74LVC1G08: Q160 gate = PRE_OK (U169) AND W_ok
Power-up: C_W = 0 → W_ok = 1 (first light unchanged)
```

| Quantity | Value | Basis |
|---|---|---|
| T_W (PERM↓ → W_ok) | **0.270–0.456 s** | C_W charged to rail − V_F in µs while PERM is high (≥ ms); discharge R_W with BAS116 I_R 80 nA billed; TLV7031 V_OS / V_HYS; REF |
| Requirement | T_W min > 0.200 s: **+70 ms** | every 200 ms window holds at most ONE precharge segment (a segment ends at PERM↑; the next cannot start for T_W) |
| Restart bulk | ≥ V_RA fall min 13.28 − 0.5 (t_assert droop, rev 11e RA) − aux × T_W max / C min (1.03 V) = **11.75 V** | buck off after PERM↓ (EN held); aux at the precharge-state maximum |
| UX / #9 note | a re-attempt after a brownout / sag waits ≤ 0.46 s more | first light at power-up unchanged (C_W = 0) |

**Bounds (control-free DP: the adversary interleaves precharge and line-absent steps at will; no drain, Fix A).**

| Case | Line | Start bulk | C | Window VA | Limit (target) | Margin |
|---|---|---|---|---|---|---|
| Double: count defeated (U178 out low, CONF stuck high, U177 / U178 SAG pin stuck) AND bypass failed open, SD race not credited (≤ 20 VAC, rev 11d / 11e SD-race band) | 20.0 VAC | 11.75 V | ×0.8 | **1.276** | 5.1 (4.8) | +3524 mVA |
| Double: count defeated (U178 out low, CONF stuck high, U177 / U178 SAG pin stuck) AND bypass failed open, SD race not credited (≤ 20 VAC, rev 11d / 11e SD-race band) | 20.0 VAC | 11.75 V | ×1.2 | **1.504** | 5.1 (4.8) | +3296 mVA |
|  | 17.5 VAC | 11.75 V | ×0.8 | **0.893** | 5.1 (4.8) | +3907 mVA |
|  | 17.5 VAC | 11.75 V | ×1.2 | **1.045** | 5.1 (4.8) | +3755 mVA |
| Triple: the double fault AND the SD path missed in range (the SD path latches BPF on the first failed in-range attempt, independent of the counter) | 33.0 VAC | 11.75 V | ×0.8 | **4.300** | 5.1 (4.8) | +500 mVA |
| Triple: the double fault AND the SD path missed in range (the SD path latches BPF on the first failed in-range attempt, independent of the counter) | 33.0 VAC | 11.75 V | ×1.2 | **5.139** | 5.1 (4.8) | -339 mVA |
|  | 26.4 VAC | 11.75 V | ×0.8 | **2.548** | 5.1 (4.8) | +2252 mVA |
|  | 26.4 VAC | 11.75 V | ×1.2 | **3.031** | 5.1 (4.8) | +1769 mVA |
|  | 24.0 VAC | 11.75 V | ×0.8 | **2.022** | 5.1 (4.8) | +2778 mVA |
|  | 24.0 VAC | 11.75 V | ×1.2 | **2.399** | 5.1 (4.8) | +2401 mVA |
| Mixed sag / return (event): one segment from 0 V | 33.0 VAC | 0.00 V | ×0.8 | **5.713** | 17.0 (16.5) | +10787 mVA |
| Mixed sag / return (event): one segment from 0 V | 33.0 VAC | 0.00 V | ×1.2 | **6.863** | 17.0 (16.5) | +9637 mVA |

**Count-defeat double faults (counter defeated AND bypass failed open; the SD path latches BPF in range, so repeated attempts are possible only in the ≤ 20 VAC SD-race band): ≤ 1.504 VA in any 200 ms window from 1 s** vs 4.80 (+3296 mVA). **Triple fault (also the SD path missed in range): ≤ 5.139 VA** at 33 VAC, C ×1.2 vs 5.1 (-39 mVA; reported, not a design case: three independent faults). **Mixed sag / return windows: ≤ 6.863 VA** (one segment from 0 V) vs 16.5. A 1 s window holds ≤ ⌈1 / T_W min⌉ = 4 segments; each 200 ms sub-window is bounded above. The rev 11e control-free att DP (unlimited segments) stays as the quadruple-fault report (T_W also fails). A stuck-asserted SAG net is fail-dark (section CNT) and needs no T_W credit; every SINGLE fault that leaves the counter defeated also leaves the bypass healthy, so the attempt closes and the State D / S3 envelope applies.

## H2. Bleeder timing with #9's worst PF threshold, buck pin map (finding 5)

| Quantity | Value | Requirement |
|---|---|---|
| BPF → bulk 45.67 → 12.97 V (#9 worst PF threshold), R_BL 4.53 k +1 %, C max 396 µF | **2.281 s** | ≤ 3 s incl. #9 takeover: #9 allowance **0.719 s** |
| Q166 open (no bleed): dividers only (U156 ×2 ‖ OV divider = 442 k) | **220 s** | VA-safe (no line draw beyond I_UP); dark until the store takes over: reported to UX / #9 |
| Q166 short (bleeder always on) | 0.465 W in R_BL (1 W part) | State D VA with R_BL: section HS (CI job) |

**LMR38020FDDAR pin map (SNVSC40, Table 6-1, DDA HSOIC-8):** 1 GND, 2 EN, 3 VIN, 4 RT/SYNC, 5 FB, 6 PG, 7 BOOT, 8 SW, exposed pad GND. There is no VCC pin. (The rev 11e text listed a different order: withdrawn.) FPWM: the 'F' variants are FPWM (Table 4-1); the FDDAR has no spread spectrum. The LMR38020SDDAR alternate is removed. Production target stays FSDDAR (0 stock: sourcing hold).

## S3. Normal states from 1 s at P_CAP 1.24 W with the Q162 conduction loss (sampled)

As §S2 (R_BP 76 mΩ, every supply × C / R_S corner × 2 burst phases), with Q162 billed 0.08 Ω at the buck input (I² R added to the bulk load).

| State | VA from 1 s without / **with Q162** | Margin to 3.25 | Bus min 17.5 VAC | vs V_RA fall max |
|---|---|---|---|---|
| E2 | 3.0881 / **3.0883** | +161.7 mVA | 14.57 V | +0.65 V |
| B10 | 3.1184 / **3.1186** | +131.4 mVA | 14.53 V | +0.61 V |
| D | 3.1603 / **3.1605** | +89.5 mVA | 14.53 V | +0.61 V |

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

V_SD = V_EB × 2 = **0.882–1.836 V** across the bypass. Stretch T_ST 13.6–51.8 ms; BP_DLY 5.9–44.4 ms; bypass turn-on ≤ 4.01 ms (Q_g 146 nC at ≥ 36 µA).

| Stress / level | Worst | Rating / threshold | Margin |
|---|---|---|---|
| Q154 V_CE (collector ≥ 0 V, emitter ≤ bridge crest 45.7 V; TVS residual see §Q2) | ≤ 45.7 V (≤ 77.4 V at a TVS clamp) | V_CEO 150 V | +104.3 V (+72.6 V) |
| Q154 V_EB reverse (bulk above bridge (+)), D159 clamp | ≤ 0.8 V | V_EBO 5 V | +4.2 V |
| D159 / R_B current (bulk 45.7 V, bridge 0 V: double fault only; healthy ≤ 2 body diodes) | ≤ 4.61 mA, R_B ≤ 0.21 W pulse | BAT54 200 mA; R_B 0805 0.125 W (pulse) | flag: continuous only with both bypass body diodes open |
| SD node into U164 (clamped to Z152 max 5.0 V + BAT54 0.32 V) | ≤ 5.32 V | V_I max 5.5 V (SN74LVC14A recommended) | **+0.18 V** |
| Clamp current into Z152 | ≤ 0.89 mA | Z152 zener (absorbs; rail rises ≤ r_z × I) | — |
| SD node high at a fire (bridge ≥ V_RA min 13.28 V) | ≥ 4.40 V | V_T+ max 3.6 V | +0.80 V |
| Healthy closed bypass: drop ≤ I_pk 5.51 A × R_BP 76 mΩ | ≤ 0.419 V | V_SD min 0.882 V | **+0.463 V** |
| Bypass on before BPF can clock | t_on ≤ 4.01 ms | BP_DLY min 5.9 ms | ×1 |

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

**Normal closure cannot clock BPF.** BPF_CLK needs BP_DLYs, which rises ≥ 5.9 ms after BP_CMD; the bypass conducts within 4.01 ms, after which the gap is the bypass drop (≤ 0.419 V < V_SD min). The buck EN pull-up is BP_DLYs itself, so the bulk carries no buck load until the bypass has conducted. Every path that opens the bypass (BP_OK, VRA_A, VRA_B, BPF) clears PERM, which drops BP_CMD and, through D158, BP_DLYs in ≤ 1 µs.

**Below 17.5 VAC** (a sag outside the line range) the invariant needs crest > V_RA max + V_SD max + δ + Δ_hc ≈ 19.0 V; a failed-open bypass may cycle there and latches at the first closure after the line returns to ≥ 17.5 VAC.

## SD-c. Rev 11c bypass numbers (SUM90P10-19L) and the rev 11b Q_g correction

| Item | Value | Bound | Margin |
|---|---|---|---|
| Gate current at V_GS 4.5 V (bulk ≥ V_RA fall min 13.28 V, 47 k − 100 k G–S, 1 %) | ≥ 139 µA | — | — |
| **SUM90P10 turn-on to V_GS 4.5 V** (Q_g max 146 nC at −4.5 V) | ≤ 4.01 ms | BP_DLY min 5.9 ms | **×1.5** |
| Same, billed to the full 10 V swing (Q_g max 326 nC at the rev 11b 95 µA, not needed: 4.5 V already meets R_BP) | ≤ 3.42 ms | BP_DLY min 5.9 ms | ×1.7 |
| Rev 11b SUD50P06-15 corrected (doc 68940: Q_g max 165 nC at −10 V, rev 11b method) | ≤ 1.73 ms (rev 11b printed 0.63 ms from 60 nC) | BP_DLY min 5.9 ms | ×3.4: rev 11b conclusion held |
| Healthy closed bypass drop (I_pk 5.51 A × R_BP 76 mΩ) | ≤ 0.419 V | V_SD min 0.882 V | **+0.463 V** (11b +0.551 V) |

Rev 11f note for section R: the SD-clear bulk leak is i_bulk_sdclr() (the rev 11f precharge-state loads at datasheet maximum), not the rev 11b `+0.25 mA` allowance named in the heading. First light adds ≤ 8.4 ms for the SAG release (the first admitted crest after Z152 POR, section CNT).

## R. Precharge, SD-qualified closure and first light

Path R max = source + fuse (17.5 VAC) + R_S + R_PC + Q158 0.6 Ω; slow-corner ODE (R max, C max, V_D max; larger R and C both lengthen the clear) with the bulk-side leak bounded above by the two U156 dividers + 0.25 mA allowance at V′ (0.541 mA at 33 VAC; U151 now on the line-fed Z152 rail, Z151 and its 47 k bulk feed removed). A larger leak holds the crest current above V_SD longer (the rev 11a 2 mA bill never clears at 33 VAC with the ×2 divider). SD threshold V_SD min 0.882 V across R_PC + Q158; stretch T_ST 13.6–51.8 ms (220 k); BP_DLY 5.9–44.4 ms (22 k).

| Line VAC | Leak bound | SD last above V_SD min | + stretch max = SD_OK | vs T_bp max |
|---|---|---|---|---|
| 17.5 | 0.469 mA | 313 ms | 364 ms | -10 ms |
| 20.0 | 0.480 mA | 338 ms | 389 ms | -35 ms |
| 24.0 | 0.499 mA | 379 ms | 431 ms | -77 ms |
| 26.4 | 0.510 mA | 404 ms | 456 ms | -102 ms |
| 30.0 | 0.527 mA | 446 ms | 498 ms | -143 ms |
| 33.0 | 0.541 mA | 471 ms | 523 ms | -168 ms |

Closure ≤ max(T_bp max 0.354, SD_OK 0.523) = **0.523 s**; buck enabled ≤ BP_DLY max later: 0.567 s.

| First light after an AC return | Sum | Limit |
|---|---|---|
| V_SYS held up by the store | 0.567 + SHED poll 0.020 + EN_LOST poll 0.020 + epoch 1.30 + BL_EN 0.050 = **1.96 s** | ≤ 2.0 s: pass |
| V_SYS restarted (store empty) | 0.567 + soft start 0.020 + U152A/B power-up 0.840 + 0.020 + 1.30 + 0.050 = **2.80 s** | ≤ 3.3 s (UX P-IR): pass |

## F. First second: single-fault table incl. loaded precharge and CHAIN shorts (F3, item 3)

Method as rev 11a §F: phase (a) ≤ ½ C_max V′² + V′ I_LEAK 0.6 s on the smallest precharge R; phase (b) after an SD-qualified closure with error e_c; I_UP at its peak (now incl. the Q158 gate network 0.75 mA: I_UP 7.21 mA). e_c (SD-gated) = V_SD max × R_path max / R_PC min + 2 (V_D max − V_D min) = **3.87 V** (rev 11a 6.37 V).

| Single fault | Rule | worst e_c | **VA (worst line)** | vs 16.5 / 17 |
|---|---|---|---|---|
| Intact | closure = PERM (SD_OK) ∧ BP_OK (CHAIN_A) ∧ VRA_B (CHAIN_B) | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| One R_PC shorted | SD-gated, one R_PC | 4.68 V | **11.80** (33.0 VAC) | +4.70 / +5.20 |
| Q150a or Q150b shorted; Z150 / Z150b open | other FET on its own chain, needs PERM | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| **CHAIN_A or CHAIN_B shorted to GND** (one P-FET on) | other chain still needs PERM (split gate drive) | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| **CHAIN_A bridged to CHAIN_B** | both FETs follow (BP_OK ∨ VRA_B) ∧ PERM: PERM in both | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| Q151 / Q157 shorted; U151 RESET or U156b stuck released | PERM still SD-gated | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| Q156 or Q159 shorted (PERM switch of one chain) | other chain needs PERM | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| U156a stuck released | PERM clocked only by SD_OK; cleared by D154 / D155 | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| **D150 or D152 open** (rev 11a D151 removed) | buck EN pull-up and Q162 both from BP_DLYs: no buck load before BP_CMD | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| **LMR38020 EN ignored / EN–VIN bridge** | Q162 (series, gate = BP_DLYs) blocks VIN until the SD-qualified closure | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| **Q162 or Q163 shorted** | EN still held by D150 / D152 / BP_DLYs pull-up / Q153 | 3.87 V | **9.90** (33.0 VAC) | +6.60 / +7.10 |
| SD stuck low (SD_OK clocks once after CLR̅ releases) | closure ≥ T_bp min, e_c from the ODE | 5.33 V | **10.26** (33.0 VAC) | +6.24 / +6.74 |
| **BP_DLYs stuck high** (U167 out, D158 short) | Q162 on and EN pull-up live once BP_OK ∧ VRA_B; the bulk is then loaded through R_PC and SD_HI ∧ BP_DLYs latches BPF at the first crest; billed 25 ms of load (sampled below) | — | **5.92** | +10.58 / +11.08 |
| PERM stuck set / Q160 or Q158 open / R_PC open / Z153 short | Q158 never on: no precharge path | — | **dark** (precharge never starts) | fail-dark |
| Q158 / Q160 shorted (R_PC stays in parallel after closure) | no VA effect; a later failed-open bypass is then detected on load current only (two faults) | — | ≤ intact | latent → P-IR |
| BPF stuck set / Q153 short / SD stuck high / PERM stuck clear / U156a/b stuck asserted / U151 RESET stuck low / Q162 or Q163 open | never commanded or held | — | precharge only | fail-dark |

**Loaded precharge, sampled** (bulk from 0 V through R_PC min, buck load whenever the bulk > 5 V in the model, every supply × C / R_S corner, 200 ms sliding true-RMS at the terminals). Rows 1–2: the mode **without Q162** (LMR38020 EN ignored, the buck runs during precharge): this is why Q162 is added. Rows 3–4: BP_DLYs stuck high with Q162, load on for 25 ms from the first instant BP_OK ∧ VRA_B allow it (t ≥ T_bp min, bulk ≥ V_RA min), then BPF.

| Case | Load | First second (0–1.2 s) worst | vs 16.5 | From 1 s (1.0–2.6 s) worst | vs 5.1 |
|---|---|---|---|---|---|
| no Q162, EN ignored | state D (bursts + inrush) | 7.47 VA (33.0 VAC, C ×1.2) | +9.03 | 5.594 VA (20.0 VAC, C ×1.2) | -0.494 |
| no Q162, EN ignored | B10 burst level continuous | 17.37 VA (33.0 VAC, C ×1.2) | -0.87 | 17.333 VA (33.0 VAC, C ×1.2) | -12.233 |
| BP_DLYs stuck high, 25 ms | state D (inrush at the enable) | 5.92 VA (33.0 VAC, C ×1.2) | +10.58 | 0.143 VA (33.0 VAC, C ×1.2) | +4.957 |
| BP_DLYs stuck high, 25 ms | B10 burst level continuous | 5.92 VA (33.0 VAC, C ×1.2) | +10.58 | 0.144 VA (33.0 VAC, C ×1.2) | +4.956 |

**Worst single fault with Q162, first second: 11.80 VA** (vs 16.5: +4.70).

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
| 0.02 ms | 13.25 V | 32.42 V | 15.61 VA | +0.89 |
| 0.1 ms | 13.15 V | 32.52 V | 15.63 VA | +0.87 |
| 0.5 ms | 12.62 V | 33.05 V | 15.79 VA | +0.71 |
| 1 ms | 11.93 V | 33.74 V | 16.03 VA | +0.47 |
| 2 ms | 10.42 V | 35.25 V | 16.55 VA | -0.05 |
| 3 ms | 8.65 V | 37.02 V | 17.18 VA | -0.68 |
| 5 ms | 2.67 V | 43.00 V | 19.33 VA | -2.83 |
| 8 ms | 1.00 V | 44.67 V | 19.93 VA | -3.43 |
| 12 ms | 1.00 V | 44.67 V | 19.93 VA | -3.43 |

The 16.5 VA target holds for t_assert below the first failing row (2 ms). The TPS3808 gives the SENSE delay only as typical (20 µs at 5 % overdrive): **[verify] hold, P-IR measures t_assert at a 1 V/ms bulk ramp with 0.5 % overdrive**. With one channel failed the other channel's t_assert applies (no credit for the faster of two).

**No nuisance re-arm at 17.5 VAC.** Bus minimum ≥ 14.53 V (§S2) vs V_RA falling max 13.92 V.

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

Base: `hardware/bom/pinned/bom-v0@349b910.csv` (sha256 `2835d56e027eb9a6…`).

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 |
| rev 11c | +171.37 | +85.68 | +47.27 | +30.23 | 90 → 119 | 375 |
| rev 11d | +188.75 | +94.38 | +52.01 | +33.35 | 90 → 122 | 421 |
| rev 11e | +218.49 | +109.24 | +60.25 | +39.01 | 90 → 127 | 513 |
| **rev 11f** | +240.82 | +120.41 | +64.03 | +40.85 | 90 → 133 | 574 |

| Rev 11f vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +178.13 | +89.06 | +51.43 | +33.90 |
| rev 11c | +69.45 | +34.72 | +16.76 | +10.63 |
| rev 11d | +52.06 | +26.03 | +12.03 | +7.51 |
| rev 11e | +22.33 | +11.16 | +3.79 | +1.84 |

**Part count vs rev 11e: +23 added, −3 removed, net +20** (rev 11e was +22 vs rev 11d; the lead asked for a report above ≈ 10). The rev 11e STPS3150U bridge change is reverted (MBRS2H100, pinned).

| Added | MPN / value | Function |
|---|---|---|
| U181 | REF3312AIDBZR | shared 1.25 V reference |
| C (U181 in / out) | 100 nF ×2 | REF decoupling (2) |
| U177 | SN74LVC1G32DBVR | MR = PERM̅ OR SAG |
| U178 | SN74LVC1G02DCKR | CNT_CLR̅ = NOR(CONF, SAG) |
| U179 | TLV7031DBVR | T_W comparator |
| U180 | SN74LVC1G08DBVR | Q160 gate AND W_ok |
| decaps U177 / U178 / U179 / U180 | 100 nF ×4 | one per IC (4) |
| D_W, C_W, R_W | BAS116 + 100 nF C0G + 3.3 M | T_W timer (3) |
| U182 + R1 / R2 | ATL431LIBQDBZR + 88.7 k + 100 k | Z152 shunt (3) |
| C_R | 10 µF 16 V X7R 0805 | Z152 reservoir |
| Q181 + D181 / D182 | MMDT5551 + BAS116 ×2 | Q150 turn-off followers (3) |
| R_OVT | 3 × 1.00 M 0.1 % (was one 3.32 M) | OV divider (+2) |

| Removed | Note |
|---|---|
| Q167 | BSS123 CONF open drain |
| CNT_CLR̅ 330 k | pull-up |
| Z152 BZX84C4V7LT1G | replaced by U182 |

Value-only changes: D5 / D6 SMBJ48CA → SM15T56CAY (SMB → SMC footprint), C_IN 0.22 µF 250 V → 100 nF 100 V, R_E 27 k → 51.1 k, Q150 G–S 100 k → R_X 2.2 M, Q162 gate 470 k / 1 M → 1 M / 2.2 M, Q165 inputs 47 k → 470 k, Q164 base 100 k → 1 M, U169 SN74LVC1G08 → SN74LVC1G27 (3-input NOR; its BPF̅ 100 k pull-down becomes a BPF 100 k pull-up), Z152 pull-ups 330 k → 1 M, R_ZS 820 → 619 Ω, OV R_OVB / R_H, sag R_SAGB, C_T 47 → 22 nF, R_T 200 k → 422 k, U174 TLV3011B → TLV7031.

## Keys

- R11F-AUX-D-mW: 31.1 (11e 36.5)
- R11F-AUX-PRE-mW: 34.1
- R11F-KH: 1.00 (billed 2.0)
- R11F-IUP: 7.21
- R11F-TBP-ON: 4.01 ms (net 36.4 uA)
- R11F-Z-SUBSET: pass
- R11F-Z-LOAD: 0.469 mA
- R11F-Z-DELIV: 0.514 mA (+10 %)
- R11F-Z-RAILMIN: 4.440 V (regulated 4.587-4.901)
- R11F-Z-LINEMAX: 1.330 mA
- R11F-LUM: 236 (233 with P_ADD)
- R11F-OV-RISE: 49.45-51.21
- R11F-OV-FALL: 48.47-50.37
- R11F-OV-VINMAX: 57.13 (+22.9); datasheet-sum 55.46
- R11F-ENV-MIN: +22.9
- R11F-TVS-VCL: 69.18
- R11F-SAG-TH: 20.05-21.19 (need >= 16.92, <= 21.48)
- R11F-TMC: 8.68-12.66
- R11F-SAG-OK: pass
- R11F-SAG-PRE-MARGIN: +1.06
- R11F-TCONF: 67.6
- R11F-DECAY: 28.4
- R11F-TW: 0.270-0.456
- R11F-TW-PERSIST: 1.504 (double, <= 20 VAC); triple 5.139
- R11F-TW-EVENT: 6.863
- R11F-VRESTART: 11.75
- R11F-H2-T: 2.281 s (#9 allowance 0.719 s)
- R11F-H2-OPEN: 220 s
- R11F-COST: +240.82 / +120.41 / +64.03 / +40.85
- R11F-COST-VS-R11E: +22.33 / +11.16 / +3.79 / +1.84
- R11F-COST-VS-R11D: +52.06 / +26.03 / +12.03 / +7.51
- R11F-COST-VS-R11C: +69.45 / +34.72 / +16.76 / +10.63
- R11F-COST-VS-R8: +178.13 / +89.06 / +51.43 / +33.90
- R11F-UNIQUE: 133 (11e 127, 11d 122, 11c 119, rev 8 105)
- R11F-PARTS-VS-11E: +23 -3 = +20
- (11b fn) R11B-S3-E2: 3.0883
- (11b fn) R11B-S3-B10: 3.1186
- (11b fn) R11B-S3-D: 3.1605
- (11b fn) R11B-SD-VI: +0.18
- (11b fn) R11B-SD-CLOSED: +0.463
- (11b fn) R11B-RACE-MARGIN: +0.51
- (11b fn) R11B-RACE-SAMPLED: +2.11
- (11b fn) R11B-ZERO-LOAD-T: 31
- (11b fn) R11B-CLOSURE: 0.523
- (11b fn) R11B-FL-HELD: 1.96
- (11b fn) R11B-FL-RAIL: 2.80
- (11b fn) R11B-F-INTACT: 9.90
- (11b fn) R11B-LP-NOQ162-F1: 17.37
- (11b fn) R11B-LP-NOQ162-FROM1: 17.333
- (11b fn) R11B-LP-BPDLY-F1: 5.92
- (11b fn) R11B-F-WORST: 11.80
- (11b fn) R11B-VRA: 13.28-13.92/14.34
- (11b fn) R11B-G2-TASSERT-LIMIT: 2 ms
- (11b fn) R11B-ONSET-NEED: 6.0
- (11b fn) R11B-ONSET-BILLED: 7.0
- (11c fn) R11C-BP-ON: 4.01
- (11c fn) R11C-SD-CLOSED: +0.463

_job 01-calc: 49 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-02-N -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: N.

## N. Nuisance / trip at the rev 11f aux (P_CAP 1.2360 W)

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

_job 02-N: 415 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-03-BL-tmin-a -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: BL.

## BL. Persistent single fault from 1 s: DP with the rev 11f aux (incl. C_IN, K_H) 

I_th 507.05 mA; τ 44.641 ms; P_CAP 1.2360 W; aux rest + η × 34.1 mW, + V_rms × (I_rms,line + 2.0 ω C_IN V_rms). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 44.641 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.6595 | PRE v 3.0 y 0 mA (33 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.6852 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.7292 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.7326 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.7300 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.7254 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.7192 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.7197 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.7170 | PRE v 3.0 y 0 mA (24 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.6595 | PRE v 3.0 y 0 mA (24 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.6595 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.6528 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.6806 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.7242 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.7267 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.7219 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.7144 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.7109 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.7110 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.7063 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.6527 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.6528 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.6563 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.6857 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.7284 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.7300 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.7244 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.7142 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.7129 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.7114 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.7085 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.6561 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.6561 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.6647 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.6935 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.7373 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.7362 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.7325 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.7228 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.7228 | PRE v 3.0 y 0 mA (24 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.7216 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.7172 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.6646 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.6644 | PRE v 3.0 y 0 mA (23 s) |

Worst phase: φ_AC 0.375π, burst 70 ms: **4.7373 VA**.

## Keys

- R10-B-PHASE: 4.7373

_job 03-BL-tmin-a: 1037 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-04-BL-tmin-b -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: BL.

## BL. Persistent single fault from 1 s: DP with the rev 11f aux (incl. C_IN, K_H) 

I_th 507.05 mA; τ 44.641 ms; P_CAP 1.2360 W; aux rest + η × 34.1 mW, + V_rms × (I_rms,line + 2.0 ω C_IN V_rms). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 44.641 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.6538 | PRE v 3.0 y 0 mA (33 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.6767 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.7238 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.7234 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.7250 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.7181 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.7117 | PRE v 3.0 y 0 mA (24 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.7094 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.7122 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.6541 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.6542 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.6524 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.6723 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.7214 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.7236 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.7257 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.7206 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.7108 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.7115 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.7087 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.6524 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.6526 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.6556 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.6775 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.7264 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.7272 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.7282 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.7232 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.7123 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.7121 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.7087 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.6557 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.6557 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.6636 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.6863 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.7339 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.7356 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.7340 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.7314 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.7223 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.7225 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.7193 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.6638 | PRE v 3.0 y 0 mA (23 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.6637 | PRE v 3.0 y 0 mA (23 s) |

Worst phase: φ_AC 0.875π, burst 75 ms: **4.7356 VA**.

## Keys

- R10-B-PHASE: 4.7356

_job 04-BL-tmin-b: 1035 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-05-BL-tmax-a -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: BL.

## BL. Persistent single fault from 1 s: DP with the rev 11f aux (incl. C_IN, K_H) 

I_th 507.05 mA; τ 45.962 ms; P_CAP 1.2360 W; aux rest + η × 34.1 mW, + V_rms × (I_rms,line + 2.0 ω C_IN V_rms). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 45.962 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 0 ms | 4.6770 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 40 ms | 4.7026 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 70 ms | 4.7465 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 75 ms | 4.7498 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 80 ms | 4.7472 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 85 ms | 4.7420 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 90 ms | 4.7349 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 95 ms | 4.7362 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 100 ms | 4.7337 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 140 ms | 4.6770 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.000π | 190 ms | 4.6770 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 0 ms | 4.6702 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 40 ms | 4.6979 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 70 ms | 4.7413 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 75 ms | 4.7439 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 80 ms | 4.7391 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 85 ms | 4.7318 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 90 ms | 4.7268 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 95 ms | 4.7278 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 100 ms | 4.7232 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 140 ms | 4.6701 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.125π | 190 ms | 4.6702 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 0 ms | 4.6736 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 40 ms | 4.7030 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 70 ms | 4.7455 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 75 ms | 4.7470 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 80 ms | 4.7415 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 85 ms | 4.7314 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 90 ms | 4.7292 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 95 ms | 4.7282 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 100 ms | 4.7256 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 140 ms | 4.6734 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.250π | 190 ms | 4.6734 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 0 ms | 4.6819 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 40 ms | 4.7107 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 70 ms | 4.7542 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 75 ms | 4.7531 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 80 ms | 4.7494 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 85 ms | 4.7394 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 90 ms | 4.7389 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 95 ms | 4.7382 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 100 ms | 4.7344 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 140 ms | 4.6818 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.375π | 190 ms | 4.6816 | PRE v 3.0 y 0 mA (18 s) |

Worst phase: φ_AC 0.375π, burst 70 ms: **4.7542 VA**.

## Keys

- R10-B-PHASE: 4.7542

_job 05-BL-tmax-a: 789 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-06-BL-tmax-b -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: BL.

## BL. Persistent single fault from 1 s: DP with the rev 11f aux (incl. C_IN, K_H) 

I_th 507.05 mA; τ 45.962 ms; P_CAP 1.2360 W; aux rest + η × 34.1 mW, + V_rms × (I_rms,line + 2.0 ω C_IN V_rms). Target ≥ +300 mVA under 5.1 VA (worst ≤ 4.800).

## B. Persistent single fault, DP upper bound from 1 s (phase)

vadp.py, I_th = trip max 507.0 mA, τ = τ max 45.962 ms, I_OS max 429 mA, T_D 3 ms, rest REST_RX + P_RAD_PK 1550 mW continuous with 21 dBm 10 ms bursts per 200 ms on top, start state = max over every grid state (v, y, mode), free ON↔PRE, OFF absorbing (off ≥ t_IP min). VA_emf over a 200 ms window after 100 ms of history. Limit 5.1 VA.

| Corner | φ_AC | burst phase | DP bound | start state |
|---|---|---|---|---|
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 0 ms | 4.6699 | PRE v 3.0 y 0 mA (25 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 40 ms | 4.6928 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 70 ms | 4.7397 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 75 ms | 4.7392 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 80 ms | 4.7407 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 85 ms | 4.7335 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 90 ms | 4.7278 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 95 ms | 4.7268 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 100 ms | 4.7305 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 140 ms | 4.6701 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.500π | 190 ms | 4.6703 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 0 ms | 4.6698 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 40 ms | 4.6896 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 70 ms | 4.7386 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 75 ms | 4.7407 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 80 ms | 4.7429 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 85 ms | 4.7379 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 90 ms | 4.7283 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 95 ms | 4.7275 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 100 ms | 4.7255 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 140 ms | 4.6698 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.625π | 190 ms | 4.6700 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 0 ms | 4.6730 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 40 ms | 4.6948 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 70 ms | 4.7435 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 75 ms | 4.7443 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 80 ms | 4.7453 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 85 ms | 4.7403 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 90 ms | 4.7295 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 95 ms | 4.7283 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 100 ms | 4.7255 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 140 ms | 4.6730 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.750π | 190 ms | 4.6731 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 0 ms | 4.6808 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 40 ms | 4.7034 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 70 ms | 4.7508 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 75 ms | 4.7525 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 80 ms | 4.7509 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 85 ms | 4.7483 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 90 ms | 4.7387 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 95 ms | 4.7386 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 100 ms | 4.7360 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 140 ms | 4.6810 | PRE v 3.0 y 0 mA (18 s) |
| 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95 | 0.875π | 190 ms | 4.6808 | PRE v 3.0 y 0 mA (18 s) |

Worst phase: φ_AC 0.875π, burst 75 ms: **4.7525 VA**.

## Keys

- R10-B-PHASE: 4.7525

_job 06-BL-tmax-b: 789 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-07-F1-b2-C12a -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: F1.

## F1. First second, rev 10 DP re-run with the rev 11f aux

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.0000π | 40.00 | 0 | 15.290 |
| b2 | ×1.2 | 0.0000π | 40.00 | 5 | 7.272 |
| b2 | ×1.2 | 0.0000π | 40.00 | 10 | 6.475 |
| b2 | ×1.2 | 0.0000π | 40.00 | 20 | 4.742 |
| b2 | ×1.2 | 0.0000π | 40.00 | 50 | 3.967 |
| b2 | ×1.2 | 0.0000π | 40.00 | 100 | 3.915 |
| b2 | ×1.2 | 0.0000π | 40.00 | 150 | 4.020 |
| b2 | ×1.2 | 0.0000π | 40.00 | 200 | 4.155 |
| b2 | ×1.2 | 0.0000π | 80.00 | 0 | 15.281 |
| b2 | ×1.2 | 0.0000π | 80.00 | 5 | 7.259 |
| b2 | ×1.2 | 0.0000π | 80.00 | 10 | 6.452 |
| b2 | ×1.2 | 0.0000π | 80.00 | 20 | 4.768 |
| b2 | ×1.2 | 0.0000π | 80.00 | 50 | 3.969 |
| b2 | ×1.2 | 0.0000π | 80.00 | 100 | 3.915 |
| b2 | ×1.2 | 0.0000π | 80.00 | 150 | 4.100 |
| b2 | ×1.2 | 0.0000π | 80.00 | 200 | 4.209 |
| b2 | ×1.2 | 0.0000π | 120.00 | 0 | 15.305 |
| b2 | ×1.2 | 0.0000π | 120.00 | 5 | 7.294 |
| b2 | ×1.2 | 0.0000π | 120.00 | 10 | 6.492 |
| b2 | ×1.2 | 0.0000π | 120.00 | 20 | 4.755 |
| b2 | ×1.2 | 0.0000π | 120.00 | 50 | 3.971 |
| b2 | ×1.2 | 0.0000π | 120.00 | 100 | 3.915 |
| b2 | ×1.2 | 0.0000π | 120.00 | 150 | 4.092 |
| b2 | ×1.2 | 0.0000π | 120.00 | 200 | 4.195 |
| b2 | ×1.2 | 0.1250π | 40.00 | 0 | 15.526 |
| b2 | ×1.2 | 0.1250π | 40.00 | 5 | 6.557 |
| b2 | ×1.2 | 0.1250π | 40.00 | 10 | 6.455 |
| b2 | ×1.2 | 0.1250π | 40.00 | 20 | 4.445 |
| b2 | ×1.2 | 0.1250π | 40.00 | 50 | 3.966 |
| b2 | ×1.2 | 0.1250π | 40.00 | 100 | 3.912 |
| b2 | ×1.2 | 0.1250π | 40.00 | 150 | 4.016 |
| b2 | ×1.2 | 0.1250π | 40.00 | 200 | 4.154 |
| b2 | ×1.2 | 0.1250π | 80.00 | 0 | 15.517 |
| b2 | ×1.2 | 0.1250π | 80.00 | 5 | 6.540 |
| b2 | ×1.2 | 0.1250π | 80.00 | 10 | 6.436 |
| b2 | ×1.2 | 0.1250π | 80.00 | 20 | 4.456 |
| b2 | ×1.2 | 0.1250π | 80.00 | 50 | 3.968 |
| b2 | ×1.2 | 0.1250π | 80.00 | 100 | 3.913 |
| b2 | ×1.2 | 0.1250π | 80.00 | 150 | 4.098 |
| b2 | ×1.2 | 0.1250π | 80.00 | 200 | 4.206 |
| b2 | ×1.2 | 0.1250π | 120.00 | 0 | 15.539 |
| b2 | ×1.2 | 0.1250π | 120.00 | 5 | 6.580 |
| b2 | ×1.2 | 0.1250π | 120.00 | 10 | 6.471 |
| b2 | ×1.2 | 0.1250π | 120.00 | 20 | 4.457 |
| b2 | ×1.2 | 0.1250π | 120.00 | 50 | 3.970 |
| b2 | ×1.2 | 0.1250π | 120.00 | 100 | 3.913 |
| b2 | ×1.2 | 0.1250π | 120.00 | 150 | 4.087 |
| b2 | ×1.2 | 0.1250π | 120.00 | 200 | 4.190 |
| b2 | ×1.2 | 0.2500π | 40.00 | 0 | 16.311 |
| b2 | ×1.2 | 0.2500π | 40.00 | 5 | 6.955 |
| b2 | ×1.2 | 0.2500π | 40.00 | 10 | 6.021 |
| b2 | ×1.2 | 0.2500π | 40.00 | 20 | 4.336 |
| b2 | ×1.2 | 0.2500π | 40.00 | 50 | 3.961 |
| b2 | ×1.2 | 0.2500π | 40.00 | 100 | 3.903 |
| b2 | ×1.2 | 0.2500π | 40.00 | 150 | 4.007 |
| b2 | ×1.2 | 0.2500π | 40.00 | 200 | 4.149 |
| b2 | ×1.2 | 0.2500π | 80.00 | 0 | 16.302 |
| b2 | ×1.2 | 0.2500π | 80.00 | 5 | 6.937 |
| b2 | ×1.2 | 0.2500π | 80.00 | 10 | 5.999 |
| b2 | ×1.2 | 0.2500π | 80.00 | 20 | 4.339 |
| b2 | ×1.2 | 0.2500π | 80.00 | 50 | 3.965 |
| b2 | ×1.2 | 0.2500π | 80.00 | 100 | 3.904 |
| b2 | ×1.2 | 0.2500π | 80.00 | 150 | 4.089 |
| b2 | ×1.2 | 0.2500π | 80.00 | 200 | 4.198 |
| b2 | ×1.2 | 0.2500π | 120.00 | 0 | 16.324 |
| b2 | ×1.2 | 0.2500π | 120.00 | 5 | 6.978 |
| b2 | ×1.2 | 0.2500π | 120.00 | 10 | 6.038 |
| b2 | ×1.2 | 0.2500π | 120.00 | 20 | 4.348 |
| b2 | ×1.2 | 0.2500π | 120.00 | 50 | 3.967 |
| b2 | ×1.2 | 0.2500π | 120.00 | 100 | 3.903 |
| b2 | ×1.2 | 0.2500π | 120.00 | 150 | 4.078 |
| b2 | ×1.2 | 0.2500π | 120.00 | 200 | 4.182 |
| b2 | ×1.2 | 0.3750π | 40.00 | 0 | 16.699 |
| b2 | ×1.2 | 0.3750π | 40.00 | 5 | 7.878 |
| b2 | ×1.2 | 0.3750π | 40.00 | 10 | 5.464 |
| b2 | ×1.2 | 0.3750π | 40.00 | 20 | 4.411 |
| b2 | ×1.2 | 0.3750π | 40.00 | 50 | 3.970 |
| b2 | ×1.2 | 0.3750π | 40.00 | 100 | 3.905 |
| b2 | ×1.2 | 0.3750π | 40.00 | 150 | 4.006 |
| b2 | ×1.2 | 0.3750π | 40.00 | 200 | 4.149 |
| b2 | ×1.2 | 0.3750π | 80.00 | 0 | 16.689 |
| b2 | ×1.2 | 0.3750π | 80.00 | 5 | 7.861 |
| b2 | ×1.2 | 0.3750π | 80.00 | 10 | 5.448 |
| b2 | ×1.2 | 0.3750π | 80.00 | 20 | 4.415 |
| b2 | ×1.2 | 0.3750π | 80.00 | 50 | 3.974 |
| b2 | ×1.2 | 0.3750π | 80.00 | 100 | 3.905 |
| b2 | ×1.2 | 0.3750π | 80.00 | 150 | 4.089 |
| b2 | ×1.2 | 0.3750π | 80.00 | 200 | 4.199 |
| b2 | ×1.2 | 0.3750π | 120.00 | 0 | 16.712 |
| b2 | ×1.2 | 0.3750π | 120.00 | 5 | 7.898 |
| b2 | ×1.2 | 0.3750π | 120.00 | 10 | 5.484 |
| b2 | ×1.2 | 0.3750π | 120.00 | 20 | 4.424 |
| b2 | ×1.2 | 0.3750π | 120.00 | 50 | 3.975 |
| b2 | ×1.2 | 0.3750π | 120.00 | 100 | 3.905 |
| b2 | ×1.2 | 0.3750π | 120.00 | 150 | 4.077 |
| b2 | ×1.2 | 0.3750π | 120.00 | 200 | 4.182 |

b2 grid residual (this job): max adjacent Δ 0.083 VA per burst step, 0.924 VA per phase step; half-step estimate 16.712 + 0.504 = **17.216 VA**.

b2 worst **16.712 VA** (C ×1.2, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.504
- R10-F-b2: 16.712

_job 07-F1-b2-C12a: 3418 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-08-F1-b2-C12b -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: F1.

## F1. First second, rev 10 DP re-run with the rev 11f aux

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×1.2 | 0.5000π | 40.00 | 0 | 16.312 |
| b2 | ×1.2 | 0.5000π | 40.00 | 5 | 9.341 |
| b2 | ×1.2 | 0.5000π | 40.00 | 10 | 5.457 |
| b2 | ×1.2 | 0.5000π | 40.00 | 20 | 4.513 |
| b2 | ×1.2 | 0.5000π | 40.00 | 50 | 3.970 |
| b2 | ×1.2 | 0.5000π | 40.00 | 100 | 3.915 |
| b2 | ×1.2 | 0.5000π | 40.00 | 150 | 4.020 |
| b2 | ×1.2 | 0.5000π | 40.00 | 200 | 4.156 |
| b2 | ×1.2 | 0.5000π | 80.00 | 0 | 16.304 |
| b2 | ×1.2 | 0.5000π | 80.00 | 5 | 9.326 |
| b2 | ×1.2 | 0.5000π | 80.00 | 10 | 5.441 |
| b2 | ×1.2 | 0.5000π | 80.00 | 20 | 4.522 |
| b2 | ×1.2 | 0.5000π | 80.00 | 50 | 3.971 |
| b2 | ×1.2 | 0.5000π | 80.00 | 100 | 3.915 |
| b2 | ×1.2 | 0.5000π | 80.00 | 150 | 4.104 |
| b2 | ×1.2 | 0.5000π | 80.00 | 200 | 4.213 |
| b2 | ×1.2 | 0.5000π | 120.00 | 0 | 16.327 |
| b2 | ×1.2 | 0.5000π | 120.00 | 5 | 9.358 |
| b2 | ×1.2 | 0.5000π | 120.00 | 10 | 5.479 |
| b2 | ×1.2 | 0.5000π | 120.00 | 20 | 4.528 |
| b2 | ×1.2 | 0.5000π | 120.00 | 50 | 3.973 |
| b2 | ×1.2 | 0.5000π | 120.00 | 100 | 3.915 |
| b2 | ×1.2 | 0.5000π | 120.00 | 150 | 4.092 |
| b2 | ×1.2 | 0.5000π | 120.00 | 200 | 4.195 |
| b2 | ×1.2 | 0.6250π | 40.00 | 0 | 15.469 |
| b2 | ×1.2 | 0.6250π | 40.00 | 5 | 11.009 |
| b2 | ×1.2 | 0.6250π | 40.00 | 10 | 5.812 |
| b2 | ×1.2 | 0.6250π | 40.00 | 20 | 4.619 |
| b2 | ×1.2 | 0.6250π | 40.00 | 50 | 3.958 |
| b2 | ×1.2 | 0.6250π | 40.00 | 100 | 3.912 |
| b2 | ×1.2 | 0.6250π | 40.00 | 150 | 4.025 |
| b2 | ×1.2 | 0.6250π | 40.00 | 200 | 4.156 |
| b2 | ×1.2 | 0.6250π | 80.00 | 0 | 15.462 |
| b2 | ×1.2 | 0.6250π | 80.00 | 5 | 10.995 |
| b2 | ×1.2 | 0.6250π | 80.00 | 10 | 5.794 |
| b2 | ×1.2 | 0.6250π | 80.00 | 20 | 4.636 |
| b2 | ×1.2 | 0.6250π | 80.00 | 50 | 3.959 |
| b2 | ×1.2 | 0.6250π | 80.00 | 100 | 3.913 |
| b2 | ×1.2 | 0.6250π | 80.00 | 150 | 4.107 |
| b2 | ×1.2 | 0.6250π | 80.00 | 200 | 4.216 |
| b2 | ×1.2 | 0.6250π | 120.00 | 0 | 15.486 |
| b2 | ×1.2 | 0.6250π | 120.00 | 5 | 11.024 |
| b2 | ×1.2 | 0.6250π | 120.00 | 10 | 5.834 |
| b2 | ×1.2 | 0.6250π | 120.00 | 20 | 4.633 |
| b2 | ×1.2 | 0.6250π | 120.00 | 50 | 3.962 |
| b2 | ×1.2 | 0.6250π | 120.00 | 100 | 3.913 |
| b2 | ×1.2 | 0.6250π | 120.00 | 150 | 4.098 |
| b2 | ×1.2 | 0.6250π | 120.00 | 200 | 4.201 |
| b2 | ×1.2 | 0.7500π | 40.00 | 0 | 15.056 |
| b2 | ×1.2 | 0.7500π | 40.00 | 5 | 11.122 |
| b2 | ×1.2 | 0.7500π | 40.00 | 10 | 6.177 |
| b2 | ×1.2 | 0.7500π | 40.00 | 20 | 4.715 |
| b2 | ×1.2 | 0.7500π | 40.00 | 50 | 3.954 |
| b2 | ×1.2 | 0.7500π | 40.00 | 100 | 3.903 |
| b2 | ×1.2 | 0.7500π | 40.00 | 150 | 4.015 |
| b2 | ×1.2 | 0.7500π | 40.00 | 200 | 4.151 |
| b2 | ×1.2 | 0.7500π | 80.00 | 0 | 15.048 |
| b2 | ×1.2 | 0.7500π | 80.00 | 5 | 11.108 |
| b2 | ×1.2 | 0.7500π | 80.00 | 10 | 6.160 |
| b2 | ×1.2 | 0.7500π | 80.00 | 20 | 4.756 |
| b2 | ×1.2 | 0.7500π | 80.00 | 50 | 3.956 |
| b2 | ×1.2 | 0.7500π | 80.00 | 100 | 3.904 |
| b2 | ×1.2 | 0.7500π | 80.00 | 150 | 4.097 |
| b2 | ×1.2 | 0.7500π | 80.00 | 200 | 4.206 |
| b2 | ×1.2 | 0.7500π | 120.00 | 0 | 15.074 |
| b2 | ×1.2 | 0.7500π | 120.00 | 5 | 11.138 |
| b2 | ×1.2 | 0.7500π | 120.00 | 10 | 6.197 |
| b2 | ×1.2 | 0.7500π | 120.00 | 20 | 4.729 |
| b2 | ×1.2 | 0.7500π | 120.00 | 50 | 3.959 |
| b2 | ×1.2 | 0.7500π | 120.00 | 100 | 3.903 |
| b2 | ×1.2 | 0.7500π | 120.00 | 150 | 4.088 |
| b2 | ×1.2 | 0.7500π | 120.00 | 200 | 4.192 |
| b2 | ×1.2 | 0.8750π | 40.00 | 0 | 15.207 |
| b2 | ×1.2 | 0.8750π | 40.00 | 5 | 9.357 |
| b2 | ×1.2 | 0.8750π | 40.00 | 10 | 6.420 |
| b2 | ×1.2 | 0.8750π | 40.00 | 20 | 4.780 |
| b2 | ×1.2 | 0.8750π | 40.00 | 50 | 3.958 |
| b2 | ×1.2 | 0.8750π | 40.00 | 100 | 3.904 |
| b2 | ×1.2 | 0.8750π | 40.00 | 150 | 4.014 |
| b2 | ×1.2 | 0.8750π | 40.00 | 200 | 4.150 |
| b2 | ×1.2 | 0.8750π | 80.00 | 0 | 15.199 |
| b2 | ×1.2 | 0.8750π | 80.00 | 5 | 9.342 |
| b2 | ×1.2 | 0.8750π | 80.00 | 10 | 6.401 |
| b2 | ×1.2 | 0.8750π | 80.00 | 20 | 4.818 |
| b2 | ×1.2 | 0.8750π | 80.00 | 50 | 3.959 |
| b2 | ×1.2 | 0.8750π | 80.00 | 100 | 3.905 |
| b2 | ×1.2 | 0.8750π | 80.00 | 150 | 4.093 |
| b2 | ×1.2 | 0.8750π | 80.00 | 200 | 4.203 |
| b2 | ×1.2 | 0.8750π | 120.00 | 0 | 15.225 |
| b2 | ×1.2 | 0.8750π | 120.00 | 5 | 9.376 |
| b2 | ×1.2 | 0.8750π | 120.00 | 10 | 6.438 |
| b2 | ×1.2 | 0.8750π | 120.00 | 20 | 4.794 |
| b2 | ×1.2 | 0.8750π | 120.00 | 50 | 3.963 |
| b2 | ×1.2 | 0.8750π | 120.00 | 100 | 3.905 |
| b2 | ×1.2 | 0.8750π | 120.00 | 150 | 4.087 |
| b2 | ×1.2 | 0.8750π | 120.00 | 200 | 4.191 |

b2 grid residual (this job): max adjacent Δ 0.084 VA per burst step, 1.766 VA per phase step; half-step estimate 16.327 + 0.925 = **17.252 VA**.

b2 worst **16.327 VA** (C ×1.2, φ_AC 0.5000π, burst 120.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.925
- R10-F-b2: 16.327

_job 08-F1-b2-C12b: 1274 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-09-F1-b2b3-C08 -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: F1.

## F1. First second, rev 10 DP re-run with the rev 11f aux

## F. First second (limit 17.0 VA), DP upper bound

b0 (superset, no credit): any bulk voltage from 0 V to peak, any mode, enable at any step, source on. b1: the bulk never left [V_LL min 16.33 V, peak]: any mode, enable at any step (running-state rest). b2: the bulk crossed V_LL (or a cold start): LL_SHED / SUP_OK preset SHED, so the branch is off at the return and the earliest enable is 100 ms after V_bus > 16.90 V (DU8 re-arm, CR-1) or ≥ 300 ms after SUP_OK (cold start); credited as no enable before return + 300 ms (rev 10: 100 ms; rev 10b: the RUN_Q qualified-rise delay, section R). The window starts o after the source return (o = 0: the window starts at the return, cold-start inrush inside). Corner 33 VAC, 0.5 Ω, R_S ×0.95; burst phases swept.

| Case | C | φ_AC | burst (ms) | o (ms) | DP bound |
|---|---|---|---|---|---|
| b2 | ×0.8 | 0.0000π | 40.00 | 0 | 12.278 |
| b2 | ×0.8 | 0.0000π | 40.00 | 100 | 3.917 |
| b2 | ×0.8 | 0.0000π | 40.00 | 150 | 4.044 |
| b2 | ×0.8 | 0.0000π | 40.00 | 200 | 4.182 |
| b2 | ×0.8 | 0.0000π | 80.00 | 0 | 12.271 |
| b2 | ×0.8 | 0.0000π | 80.00 | 100 | 3.918 |
| b2 | ×0.8 | 0.0000π | 80.00 | 150 | 4.128 |
| b2 | ×0.8 | 0.0000π | 80.00 | 200 | 4.247 |
| b2 | ×0.8 | 0.0000π | 120.00 | 0 | 12.285 |
| b2 | ×0.8 | 0.0000π | 120.00 | 100 | 3.919 |
| b2 | ×0.8 | 0.0000π | 120.00 | 150 | 4.118 |
| b2 | ×0.8 | 0.0000π | 120.00 | 200 | 4.230 |
| b2 | ×0.8 | 0.1250π | 40.00 | 0 | 12.545 |
| b2 | ×0.8 | 0.1250π | 40.00 | 100 | 3.908 |
| b2 | ×0.8 | 0.1250π | 40.00 | 150 | 4.034 |
| b2 | ×0.8 | 0.1250π | 40.00 | 200 | 4.174 |
| b2 | ×0.8 | 0.1250π | 80.00 | 0 | 12.537 |
| b2 | ×0.8 | 0.1250π | 80.00 | 100 | 3.908 |
| b2 | ×0.8 | 0.1250π | 80.00 | 150 | 4.119 |
| b2 | ×0.8 | 0.1250π | 80.00 | 200 | 4.236 |
| b2 | ×0.8 | 0.1250π | 120.00 | 0 | 12.550 |
| b2 | ×0.8 | 0.1250π | 120.00 | 100 | 3.909 |
| b2 | ×0.8 | 0.1250π | 120.00 | 150 | 4.109 |
| b2 | ×0.8 | 0.1250π | 120.00 | 200 | 4.220 |
| b2 | ×0.8 | 0.2500π | 40.00 | 0 | 13.488 |
| b2 | ×0.8 | 0.2500π | 40.00 | 100 | 3.905 |
| b2 | ×0.8 | 0.2500π | 40.00 | 150 | 4.030 |
| b2 | ×0.8 | 0.2500π | 40.00 | 200 | 4.173 |
| b2 | ×0.8 | 0.2500π | 80.00 | 0 | 13.480 |
| b2 | ×0.8 | 0.2500π | 80.00 | 100 | 3.906 |
| b2 | ×0.8 | 0.2500π | 80.00 | 150 | 4.115 |
| b2 | ×0.8 | 0.2500π | 80.00 | 200 | 4.234 |
| b2 | ×0.8 | 0.2500π | 120.00 | 0 | 13.493 |
| b2 | ×0.8 | 0.2500π | 120.00 | 100 | 3.906 |
| b2 | ×0.8 | 0.2500π | 120.00 | 150 | 4.105 |
| b2 | ×0.8 | 0.2500π | 120.00 | 200 | 4.217 |
| b2 | ×0.8 | 0.3750π | 40.00 | 0 | 14.061 |
| b2 | ×0.8 | 0.3750π | 40.00 | 100 | 3.917 |
| b2 | ×0.8 | 0.3750π | 40.00 | 150 | 4.037 |
| b2 | ×0.8 | 0.3750π | 40.00 | 200 | 4.181 |
| b2 | ×0.8 | 0.3750π | 80.00 | 0 | 14.053 |
| b2 | ×0.8 | 0.3750π | 80.00 | 100 | 3.917 |
| b2 | ×0.8 | 0.3750π | 80.00 | 150 | 4.125 |
| b2 | ×0.8 | 0.3750π | 80.00 | 200 | 4.244 |
| b2 | ×0.8 | 0.3750π | 120.00 | 0 | 14.067 |
| b2 | ×0.8 | 0.3750π | 120.00 | 100 | 3.916 |
| b2 | ×0.8 | 0.3750π | 120.00 | 150 | 4.110 |
| b2 | ×0.8 | 0.3750π | 120.00 | 200 | 4.223 |
| b2 | ×0.8 | 0.5000π | 40.00 | 0 | 13.778 |
| b2 | ×0.8 | 0.5000π | 40.00 | 100 | 3.920 |
| b2 | ×0.8 | 0.5000π | 40.00 | 150 | 4.046 |
| b2 | ×0.8 | 0.5000π | 40.00 | 200 | 4.184 |
| b2 | ×0.8 | 0.5000π | 80.00 | 0 | 13.772 |
| b2 | ×0.8 | 0.5000π | 80.00 | 100 | 3.919 |
| b2 | ×0.8 | 0.5000π | 80.00 | 150 | 4.133 |
| b2 | ×0.8 | 0.5000π | 80.00 | 200 | 4.252 |
| b2 | ×0.8 | 0.5000π | 120.00 | 0 | 13.784 |
| b2 | ×0.8 | 0.5000π | 120.00 | 100 | 3.917 |
| b2 | ×0.8 | 0.5000π | 120.00 | 150 | 4.122 |
| b2 | ×0.8 | 0.5000π | 120.00 | 200 | 4.234 |
| b2 | ×0.8 | 0.6250π | 40.00 | 0 | 12.861 |
| b2 | ×0.8 | 0.6250π | 40.00 | 100 | 3.909 |
| b2 | ×0.8 | 0.6250π | 40.00 | 150 | 4.044 |
| b2 | ×0.8 | 0.6250π | 40.00 | 200 | 4.179 |
| b2 | ×0.8 | 0.6250π | 80.00 | 0 | 12.857 |
| b2 | ×0.8 | 0.6250π | 80.00 | 100 | 3.909 |
| b2 | ×0.8 | 0.6250π | 80.00 | 150 | 4.127 |
| b2 | ×0.8 | 0.6250π | 80.00 | 200 | 4.246 |
| b2 | ×0.8 | 0.6250π | 120.00 | 0 | 12.868 |
| b2 | ×0.8 | 0.6250π | 120.00 | 100 | 3.908 |
| b2 | ×0.8 | 0.6250π | 120.00 | 150 | 4.121 |
| b2 | ×0.8 | 0.6250π | 120.00 | 200 | 4.234 |
| b2 | ×0.8 | 0.7500π | 40.00 | 0 | 12.140 |
| b2 | ×0.8 | 0.7500π | 40.00 | 100 | 3.906 |
| b2 | ×0.8 | 0.7500π | 40.00 | 150 | 4.040 |
| b2 | ×0.8 | 0.7500π | 40.00 | 200 | 4.176 |
| b2 | ×0.8 | 0.7500π | 80.00 | 0 | 12.134 |
| b2 | ×0.8 | 0.7500π | 80.00 | 100 | 3.907 |
| b2 | ×0.8 | 0.7500π | 80.00 | 150 | 4.123 |
| b2 | ×0.8 | 0.7500π | 80.00 | 200 | 4.242 |
| b2 | ×0.8 | 0.7500π | 120.00 | 0 | 12.147 |
| b2 | ×0.8 | 0.7500π | 120.00 | 100 | 3.905 |
| b2 | ×0.8 | 0.7500π | 120.00 | 150 | 4.115 |
| b2 | ×0.8 | 0.7500π | 120.00 | 200 | 4.229 |
| b2 | ×0.8 | 0.8750π | 40.00 | 0 | 12.249 |
| b2 | ×0.8 | 0.8750π | 40.00 | 100 | 3.916 |
| b2 | ×0.8 | 0.8750π | 40.00 | 150 | 4.046 |
| b2 | ×0.8 | 0.8750π | 40.00 | 200 | 4.182 |
| b2 | ×0.8 | 0.8750π | 80.00 | 0 | 12.242 |
| b2 | ×0.8 | 0.8750π | 80.00 | 100 | 3.917 |
| b2 | ×0.8 | 0.8750π | 80.00 | 150 | 4.128 |
| b2 | ×0.8 | 0.8750π | 80.00 | 200 | 4.248 |
| b2 | ×0.8 | 0.8750π | 120.00 | 0 | 12.257 |
| b2 | ×0.8 | 0.8750π | 120.00 | 100 | 3.918 |
| b2 | ×0.8 | 0.8750π | 120.00 | 150 | 4.121 |
| b2 | ×0.8 | 0.8750π | 120.00 | 200 | 4.234 |
| b3 (floor 15.97 V) | ×0.8 | 0.000π | 40.00 | – | 5.672 |
| b3 (floor 15.97 V) | ×0.8 | 0.000π | 80.00 | – | 5.672 |
| b3 (floor 15.97 V) | ×0.8 | 0.000π | 120.00 | – | 5.672 |
| b3 (floor 15.97 V) | ×0.8 | 0.125π | 40.00 | – | 5.535 |
| b3 (floor 15.97 V) | ×0.8 | 0.125π | 80.00 | – | 5.534 |
| b3 (floor 15.97 V) | ×0.8 | 0.125π | 120.00 | – | 5.535 |
| b3 (floor 15.97 V) | ×0.8 | 0.250π | 40.00 | – | 5.609 |
| b3 (floor 15.97 V) | ×0.8 | 0.250π | 80.00 | – | 5.609 |
| b3 (floor 15.97 V) | ×0.8 | 0.250π | 120.00 | – | 5.609 |
| b3 (floor 15.97 V) | ×0.8 | 0.375π | 40.00 | – | 5.967 |
| b3 (floor 15.97 V) | ×0.8 | 0.375π | 80.00 | – | 5.966 |
| b3 (floor 15.97 V) | ×0.8 | 0.375π | 120.00 | – | 5.966 |
| b3 (floor 15.97 V) | ×0.8 | 0.500π | 40.00 | – | 6.704 |
| b3 (floor 15.97 V) | ×0.8 | 0.500π | 80.00 | – | 6.703 |
| b3 (floor 15.97 V) | ×0.8 | 0.500π | 120.00 | – | 6.703 |
| b3 (floor 15.97 V) | ×0.8 | 0.625π | 40.00 | – | 7.794 |
| b3 (floor 15.97 V) | ×0.8 | 0.625π | 80.00 | – | 7.794 |
| b3 (floor 15.97 V) | ×0.8 | 0.625π | 120.00 | – | 7.794 |
| b3 (floor 15.97 V) | ×0.8 | 0.750π | 40.00 | – | 7.965 |
| b3 (floor 15.97 V) | ×0.8 | 0.750π | 80.00 | – | 7.965 |
| b3 (floor 15.97 V) | ×0.8 | 0.750π | 120.00 | – | 7.965 |
| b3 (floor 15.97 V) | ×0.8 | 0.875π | 40.00 | – | 6.608 |
| b3 (floor 15.97 V) | ×0.8 | 0.875π | 80.00 | – | 6.608 |
| b3 (floor 15.97 V) | ×0.8 | 0.875π | 120.00 | – | 6.608 |

b2 grid residual (this job): max adjacent Δ 0.089 VA per burst step, 0.943 VA per phase step; half-step estimate 14.067 + 0.516 = **14.583 VA**.

b2 worst **14.067 VA** (C ×0.8, φ_AC 0.3750π, burst 120.00 ms, o 0 ms).

b3 worst **7.965 VA** (C ×0.8, φ_AC 0.7500π, burst 40.00 ms, o 0 ms).

## Keys

- R10-F-b2-RESID: 0.516
- R10-F-b2: 14.067
- R10-F-b3: 7.965

_job 09-F1-b2b3-C08: 2006 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-10-D-ref -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| p: **retry enable: ceiling −100 mW, WIN frame hold (rev 10 rule), W min, gap ≥ 0.5 s** | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| o: retry enable, ceiling −20 mW (rev 9 step, reference) | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| q: retry enable, no ceiling (WIN hold) | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| a: reference: no ceiling, no hold | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| k: retry enable, W = 100 ms (UX floor) | 100 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-p: 3.22254
- R10-D-o: 3.22254
- R10-D-q: 3.22254
- R10-D-a: 3.22254
- R10-D-k: 3.22254

_job 10-D-ref: 1823 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-11-D-por -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 27370 runs at (33.0, 0.5, 0.8, 0.95), stage B 1512 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| h: **boot / DU8 / AC-return: island POR at t_en + b (b = 1.30 s), gap 208 ms** | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| l: boot / DU8, island POR at t_en + 3.0 s | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| m: boot / DU8, FW-DU8-GAP broken: gap 100 ms, b 1.30 s | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| g: sensitivity: island POR at t_en + 0.10 s | 794 ms | 3.19354 | +56.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| n: S3 broken: island POR at the enable (b = 0) | 794 ms | 3.19523 | +54.8 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| i: boot / DU8, island POR at t_en + 1.5 s | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| j: boot / DU8, island POR at t_en + 2.0 s | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-h: 3.18907
- R10-D-l: 3.18907
- R10-D-m: 3.18907
- R10-D-g: 3.19354
- R10-D-n: 3.19523
- R10-D-i: 3.18907
- R10-D-j: 3.18907

_job 11-D-por: 3789 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-12-D-glitch -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| y: RUN_ON_AC glitch ≤ 0.5 ms: W = 0 (no ceiling, no hold), island off (b 1.30 s), inrush 0.5 ms at I_OS max (charge bound: the branch drew ≤ I_OS × t_off while off) | 0 ms | 3.16283 | +87.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| x: RUN_ON_AC glitch 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.16283 | +87.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| u: RUN_ON_AC glitch 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.16283 | +87.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| w: RUN_ON_AC glitch 3 ms, island off, W 792 ms, full 3 ms inrush | 792 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| v: x over-billed: glitch 0.5 ms, W 347 ms, full 3 ms inrush (rev 10 first run) | 347 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-y: 3.16283
- R10-D-x: 3.16283
- R10-D-u: 3.16283
- R10-D-w: 3.18907
- R10-D-v: 3.18907

_job 12-D-glitch: 3231 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-13-D-on-a -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| A: rev 11 gap 0.2 ms, island ON, W 0 ms, inrush 0.2 ms | 0 ms | 3.16648 | +83.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 2.0 ms, τ 192.0 ms, ψ -8 ms |
| B: rev 11 gap 0.5 ms, island ON, W 347 ms, inrush 0.5 ms | 347 ms | 3.17242 | +77.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| C: rev 11 gap 1 ms, island ON, W 656 ms, inrush 1 ms | 656 ms | 3.18243 | +67.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |
| D: rev 11 gap 3 ms, island ON, W 792 ms, inrush 3 ms | 792 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| E: rev 11 gap 10 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |

## Keys

- R10-D-A: 3.16648
- R10-D-B: 3.17242
- R10-D-C: 3.18243
- R10-D-D: 3.22254
- R10-D-E: 3.22254

_job 13-D-on-a: 1795 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-14-D-on-b -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| F: rev 11 gap 30 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| G: rev 11 gap 60 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| I: rev 11 gap 100 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| M: rev 11 gap 200 ms, island ON, W 794 ms, inrush 3 ms | 794 ms | 3.22254 | +27.5 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -1 ms |
| z: RUN_ON_AC glitch, U117 clear failed (island on, frames anywhere), W = 0, inrush 0.5 ms (charge = I_OS × t_off) | 0 ms | 3.17242 | +77.6 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 3.0 ms, τ 192.0 ms, ψ -8 ms |

## Keys

- R10-D-F: 3.22254
- R10-D-G: 3.22254
- R10-D-I: 3.22254
- R10-D-M: 3.22254
- R10-D-z: 3.17242

_job 14-D-on-b: 1879 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-15-D-off-a -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 19550 runs at (33.0, 0.5, 0.8, 0.95), stage B 1080 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| J: rev 11 gap 0.2 ms, island off, W 0 ms, inrush 0.2 ms | 0 ms | 3.16283 | +87.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| K: rev 11 gap 0.5 ms, island off, W 347 ms, inrush 0.5 ms | 347 ms | 3.16283 | +87.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| L: rev 11 gap 1 ms, island off, W 656 ms, inrush 1 ms | 656 ms | 3.16283 | +87.2 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 6.0 ms, τ 138.0 ms, ψ 4 ms |
| N: rev 11 gap 3 ms, island off, W 792 ms, inrush 3 ms | 792 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| O: rev 11 gap 10 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-J: 3.16283
- R10-D-K: 3.16283
- R10-D-L: 3.16283
- R10-D-N: 3.18907
- R10-D-O: 3.18907

_job 15-D-off-a: 3249 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-16-D-off-b -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: D.

## D. State D (U90 enable), rev 10 frame-hold rule, VA from 1 s

Hold rule: a frame scheduled in [t_en + 50 µs, t_en + W) starts at WIN fall; every frame start is ≥ the last ACTUAL start + 1 s (later frames are pushed, never pulled in). Frames in [t_en, t_en + 50 µs) are not held (read latency). Stage A 15640 runs at (33.0, 0.5, 0.8, 0.95), stage B 864 runs (neighbours × 24 corners). 21 dBm bursts, no TX cap; island peak for T_FR per frame; branch at P_CAP outside the gap.

| Variant | W | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| P: rev 11 gap 30 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| Q: rev 11 gap 60 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| R: rev 11 gap 100 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |
| S: rev 11 gap 200 ms, island off, W 794 ms, inrush 3 ms | 794 ms | 3.18907 | +60.9 mVA | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5.0 ms, τ 198.0 ms, ψ -500 ms |

## Keys

- R10-D-P: 3.18907
- R10-D-Q: 3.18907
- R10-D-R: 3.18907
- R10-D-S: 3.18907

_job 16-D-off-b: 1958 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-17-F2 -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: F2.

## F2. First second on the rev 11e precharge / closure / enable sequence: control-free DP (ruling 7747049033 item 1)

Value iteration over the bulk voltage and the mode (PRE: bypass open, bulk fed only through Q158 + R_PC, Q162 off; CL: bypass closed; EN: Q162 / buck on). The adversary chooses the window start state (PRE at any bulk 0 … V′; CL / EN at any bulk ≥ the loaded floor), the closure instant (any time the SD / V_RA gate allows: bulk ≥ max(V_RA min, V′ − e_c)), the enable instant (any time after closure: T_DLY ≥ 0) and the buck input power at every step (0 or P_max = TX-burst level + branch inrush billed continuous + Q162 loss). Path resistances at their minimum (R_S × 0.95, R_PC min, Q150 / Q158 / R_BP 0 Ω), V_D min; bulk aux at datasheet maximum. At 17.5 VAC the billed P_max exceeds what the line can carry through the slowest bypass path, so the loaded floor is 0 V and the CL / EN start set is every bulk voltage (a superset). Line VA = V_rms × (√(max ∫i² / 0.2 s) + I_UP + sag divider) (rms triangle inequality). 200 ms window; 64 AC phases over π; 800 steps per cycle; bulk grid 10 mV. **Calculation.**

| Row | Worst VA | Line | C | φ_AC | P_max (W) | closure gate (V) | loaded floor (V) | vs 16.5 |
|---|---|---|---|---|---|---|---|---|
| Intact (2 × R_PC, SD-qualified closure) | **9.738** | 17.5 VAC | ×1.2 | 17π/64 | 4.47 | 19.88 | 0.00 | +6.762 |
| One R_PC shorted (closure error e_c with one R_PC) | **10.030** | 33 VAC | ×1.2 | 17π/64 | 4.47 | 40.98 | 38.02 | +6.470 |
| SD stuck low: closure at any bulk ≥ v_lb(T_bp min) (ODE lower bound) | **9.738** | 17.5 VAC | ×1.2 | 17π/64 | 4.47 | 20.15 | 0.00 | +6.762 |
| **Double fault (reported; not a single fault in rev 11e)**: BP_DLYs stuck high **and** the Q165 / PC_EN force-off failed, so the buck loads the bulk during precharge once bulk ≥ V_RA min | **12.358** | 33 VAC | ×1.2 | 12π/64 | 4.47 | 41.80 | 38.02 | +4.142 |
| Bypass fails open after closure (any number of re-precharges; superset of the N = 2 count) | **9.738** | 17.5 VAC | ×1.2 | 17π/64 | 4.47 | 19.88 | 0.00 | +6.762 |
| **D158 short**: forced immediate enable (T_DLY = 0): the intact DP with the enable instant pinned at closure (⊂ intact; own run) | **9.738** | 17.5 VAC | ×1.2 | 17π/64 | 4.47 | 19.88 | 0.00 | +6.762 |
| **U167 BP_DLYs stuck 1**: Q162 forced off in PRE by PC_EN̅ / Q165 → PRE as intact; own run | **9.738** | 17.5 VAC | ×1.2 | 17π/64 | 4.47 | 19.88 | 0.00 | +6.762 |

| Row | 17.5 VAC C×0.8 | 17.5 VAC C×1.2 | 24 VAC C×0.8 | 24 VAC C×1.2 | 33 VAC C×0.8 | 33 VAC C×1.2 |
|---|---|---|---|---|---|---|
| intact | 9.416 | 9.738 | 7.634 | 7.737 | 8.008 | 8.141 |
| rpc1 | 9.416 | 9.738 | 7.634 | 7.737 | 9.358 | 10.030 |
| sd | 9.416 | 9.738 | 7.634 | 7.737 | 8.008 | 8.141 |
| bpdly | 9.416 | 9.738 | 7.634 | 7.737 | 11.403 | 12.358 |
| reopen | 9.416 | 9.738 | 7.634 | 7.737 | 8.040 | 8.141 |
| d158 | 9.416 | 9.738 | 7.634 | 7.737 | 8.008 | 8.141 |
| u167 | 9.416 | 9.738 | 7.634 | 7.737 | 8.008 | 8.141 |

Phase-grid residual: max adjacent Δ 0.053 VA per π/64 step. Grid refinement at the worst point (bpdly, 33 VAC, C ×1.2): 800 → 1600 steps / cycle, 10 → 5 mV: 12.358 → 12.351 VA. **Bound with residuals: 12.358 + 0.026 + 0.000 = 12.384 VA** (vs 16.5: +4.116).

**F2 vs the precharge method (11.85 VA, rev 11b section F re-run): +4.5 %** (within 10 %). The precharge method stays operative (larger).

## Keys

- R11F-F2-intact: 9.738
- R11F-F2-rpc1: 10.030
- R11F-F2-sd: 9.738
- R11F-F2-bpdly: 12.358
- R11F-F2-reopen: 9.738
- R11F-F2-d158: 9.738
- R11F-F2-u167: 9.738
- R11F-F2-WORST: 12.358 (bpdly)
- R11F-F2-BOUND: 12.384
- R11F-F2-REFINE: 12.351
- R11F-F2-GAP: +4.5 % vs 11.85

_job 17-F2: 2614 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

<!-- r11f-18-HS -->
# H-VA-FAULT plan rev 11f numbers (va_rev11f.py)

Calculations, not measurements. Python 3.12.8. P_CAP 1.2360 W, RILIM 69.80000000000001 k, REST_RX 1239.2 mW, bulk aux (State D) 31.1 mW / (DP) 34.1 mW at 45.67 V, line aux 1.349 mA rms + C_IN 3.179 mA at 33 VAC, Z152 load 0.469 mA, R_ZS 619 Ω, bypass turn-on ≤ 4.01 ms. Sections: HS.

## HS. Q166 short (bleeder always on): State D VA (single fault, fault envelope)

- 33.0 VAC, C ×0.8: 3.8554 VA
- 33.0 VAC, C ×1.2: 3.8464 VA
- 24.0 VAC, C ×0.8: 3.2889 VA
- 24.0 VAC, C ×1.2: 3.2759 VA
- 17.5 VAC, C ×0.8: 2.8777 VA
- 17.5 VAC, C ×1.2: 2.8535 VA

**Worst 3.8554 VA** (33.0 VAC, C ×0.8) vs 5.1 (−300 mVA target 4.80): **+945 mVA**. Proxy State D point (row p worst parameters); calculation.

## Keys

- R11F-HS: 3.8554

_job 18-HS: 2 s on 4 cores, commit 776d6aa, run https://github.com/sslivins/thermostat/actions/runs/49657644377_


---

