# CR-3 H-VA-FAULT plan rev 11f: OV envelope at worst-case slew and cutoff delay, SAG-gated precharge and count clear, every aux current at maximum (incl. C_IN), Q176/Z152 limits, H2 with #9 worst-case timing, F2 first-second DP (on rev 11e)

**Status: plan, not applied; awaiting review (reviewer delta review of rev 11f).** Rev 11f was written 2026-12-15 PT on rev 11e, per lead disposition #8 7747221240 of the rev 11e return 7747204467, and updated per lead ruling 7752879917 (T_W dropped, TI 1G27 primary, UX first-light table, sourcing_risk). **Everything here is calculation. Nothing was built, bought, energised or measured.** This is not an electrical-safety claim.

**How to read this plan.** **§R11f is the only operative apply package.** Every value, part and bench row that is to be applied is in §R11f. §R11e, §R11d, rev 11c and the older sections (§0–§9) are the **non-operative derivation record**. Where they differ from §R11f, §R11f governs, including the §8 bench rows and the §9 apply list. Model `hardware/power/va_rev11f.py`; output `hardware/power/va_rev11f.out.md` (CI run [49672454322](https://github.com/sslivins/thermostat/actions/runs/49672454322), commit 0e52064, 18/18 green; T_W dropped per lead ruling 7752879917).

## R11f. Rev 11f apply package (reviewer RETURN #8 7747204467; lead disposition 7747221240; rulings 7747049033, 7747091679, 7752879917; UX 7747080073)

Every finding is settled by buying margin in the design, not by a tighter proof. Model `hardware/power/va_rev11f.py` imports `va_rev11e.py` and patches the aux currents, the Z152 feed, the OV cutoff and the count / sag logic (T_W hold-off dropped, lead ruling 7752879917; section ATT). Output `hardware/power/va_rev11f.out.md`, from CI run https://github.com/sslivins/thermostat/actions/runs/49672454322 (commit 0e52064, rev11f job, 18). **Calculations, not measurements.**

### R11f.0 Results against the targets

| Target | Rev 11f | Margin | Evidence |
|---|---|---|---|
| First second ≤ 17 VA (design ≤ 16.5), worst corner + worst single fault | precharge method: intact 9.90, worst single fault 11.80 (with the Q162 loss); **F2 control-free DP on the rev 11e/11f precharge → closure → enable sequence: BOUND 12.384 VA (worst row bpdly 12.358; intact 9.738; R_PC short 10.030; D158 9.738; U167 9.738; refine 12.351)** | +4.12 to 16.5 | out §F, §F2 (job 17) |
| Persistent fault from 1 s ≤ 5.1 VA, **≥ +300 mVA** | BL (DP, aux billed at max incl. C_IN): **4.7542 VA VA** | **+345.8 mVA** | jobs 03–06 |
| Normal from 1 s ≤ 3.25 VA | S3: E2 3.0883, B10 3.1186, D 3.1605 | +161.7 / +131.4 / +89.5 mVA | out §S3 |
| **State D ≥ +25 mVA**, every reachable row, aux + C_IN at max | worst row **3.22254 VA** | **+27.5 mVA** | jobs 10–16 |
| Transient envelope ≥ 20 V; buck VIN ≤ ≈ 57.5 V | smallest +22.9 V (buck VIN 57.13 V with a 200 µs cutoff allocation); every 100 V part +30.8 V | ≥ +22.9 V | out §OV3 |
| BPF capture | ≤ 2 precharges (count); precharge gated by SAG; SAG stuck asserted = fail-dark | — | out §CNT |
| Mixed sag / return windows, bypass failed open (single fault + admitted line disturbance); **T_W dropped** | ≤ **11.363 VA** in any 200 ms / 1 s window (control-free DP, unlimited precharge segments; 33 VAC, C ×1.2) | +5.14 VA to 16.5 | out §ATT |
| T_W dependence (ruling 7752879917 item 1) | **no single-fault row depends on T_W** (FMEA, §R11f.2) | — | out §ATT |
| Count-defeat double fault (counter defeated AND bypass failed open), information only | ≤ **3.181 VA** at ≤ 20 VAC (was 1.504 with T_W) | +1.62 VA to 4.80 | out §ATT |
| Q166 short (bleeder always on), State D | **3.855 VA** | +945 mVA to 4.80 (5.1 limit) | out §HS (job 18) |
| H2 bleed to #9's worst PF threshold 12.97 V | **2.281 s** | #9 allowance 0.719 s inside ≤ 3 s | out §H2 |

### R11f.1 OV cutoff and the transient envelope (finding 1)

- **D5 / D6 → ST SM15T56CAY** (SMC 1500 W, V_RM 48 V, V_BR min 53.3 V; SMBJ48CA dropped). From the datasheet R_D and α_T: **V_CL 69.18 V at 7.8 A, 70 °C** (accepted surge spec I_PP ≤ 7.8 A, 10/1000 µs, ≤ 70 °C). The envelope bills **zero bridge drop**.
- **OV cutoff:** U171 TLV3012B with a shared **U181 REF3312** 1.25 V reference (also U173 / U174). Divider 3 × 1.00 M 0.1 % / **R_OVB 76.8 k 0.1 % (0603)**, R_H 15 M 1 %. OV → 470 k → Q165 → Q164 (base 1 M) → Q162 G = S: fully off, no linear region.

| Quantity | Value |
|---|---|
| Rising | **49.45–51.21 V** (REF ±0.15 % + 30 ppm/K × 45 K, V_OS ±9 mV, V_HYS ≤ 8 mV, dividers 0.1 % / 25 ppm) |
| Falling | 48.47–50.37 V; +2.80 V above the 33 VAC bulk 45.67 V |
| Worst slew | (69.2 − rising min) / (R_S × 0.95) / C_BULK min = **9.59 V/ms** (zero bridge drop) |
| Cutoff delay | datasheet sum 25 µs (TLV3012B t_pd 4 µs at 25 °C, Q165 / Q164 5 µs, Q162 Q_g 96 nC / 5.9 mA); **allocation 200 µs** (t_pd has no over-temperature maximum: P-OV1) |
| **Buck VIN max** | rising max + 100 mV-overdrive equivalent + slew × 200 µs = **57.13 V** (datasheet sum 55.46 V) vs LMR38020 80 V: **+22.9 V**; ≤ 57.5 V (lead item 1) |

| Part | Rating | Worst | Headroom |
|---|---|---|---|
| C_IN 100 nF 100 V X7R 0805 (C106243; 250 V part dropped) | 100 V | 69.2 V | +30.8 V |
| Bridge D1–D4 and crowbar D22–D25 MBRS2H100T3G (pinned; STPS3150U dropped) | 100 V | 69.2 V | +30.8 V |
| Q150a / b SUM90P10-19L, Q158 DMP10H400SE, Q162 SQD40P10-40L, BSS123 ×7, C150, C_BULK EEVFK2A331M | 100 V | 69.2 V | +30.8 V |
| MMBT5401 Q154 / Q164 | 150 V | 69.2 V | +80.8 V |
| MMBT5551 Q165; MMDT5551 Q168 / Q176 / Q181 | 160 V | 69.2 V | +90.8 V |
| 0805 150 V bulk / terminal resistors (3 × 1 M OV, 1 M sag, 1 M Q164 base, 220 k R_ZB, 2.2 M) | 150 V | 69.2 V | +80.8 V |
| R_BL 4.53 k 2512 | 200 V | 69.2 V | +130.8 V |
| BAS116 / BAV70 / BAV199 (gate-clamped nets ≤ 13.6 V) | 75 V | 13.6 V | +61.4 V |
| **LMR38020FDDAR VIN** (behind the cutoff) | 80 V | 57.13 V | **+22.9 V** |
| Buck input ceramics | 100 V | 57.13 V | +42.9 V |

Power-on: Q162 conducts only when Q163 (a Z152 logic output) pulls its gate; with Z152 absent the 2.2 M G–S holds Q162 off, so the buck never sees VIN before U171 is powered.

### R11f.2 Count, sag capture and the hold-off (finding 2)

**No hold-clear from a loaded admitted crest.** Sag threshold **20.05–21.19 V** (D164 BAV70 → 1.00 M / R_SAGB 66.5 k 0.1 % → U173 TLV3012B). The lowest loaded admitted crest is 23.19 V; minus 1.0 V and D164 V_F max the ceiling is 21.48 V: **+0.29 V**. The floor is 16.92 V (every abort-capable line is a sag): **+3.12 V**. T_mc **8.68–12.66 ms** (C_T 22 nF C0G 5 % ‖ R_T 422 k 0.1 %, U174 TLV7031): > 8.42 ms (+0.27 ms), < 13.45 ms (+0.79 ms).

**Clear condition (push-pull; Q167 and the 330 k pull-up removed):**
- U178 SN74LVC1G02 (TI DCK): CNT_CLR̅ = NOR(CONF, SAG).
- U177 SN74LVC1G32: U175 MR = PERM̅ OR SAG (CONF restarts on any missing crest).
- U175 74HC4060: Q14 = CONF after 8192 admitted crests while PERM (T_conf ≥ 67.6 s vs unfed-bulk decay to SD ≤ 28.4 s).

**New in rev 11f: SAG gates the precharge (zero added parts).** U169 changes from LVC1G08 to a **3-input NOR: PRE_OK = NOR(PERM, BPF, SAG)**. Its BPF̅ 100 k pull-down becomes a BPF 100 k pull-up to Z152, so an open input reads BPF set (dark). **PRE_OK drives the Q160 gate directly** (the draft U180 AND with W_ok is dropped with T_W).
- A stuck-asserted SAG net now blocks the precharge: **fail-dark by structure**, coarse bound 33 VAC × I_UP 7.21 mA = 0.238 VA.
- A healthy precharge is never paused in range: the lowest precharge-loaded crest is 22.97 V − D164 V_F 0.715 V = 22.25 V vs the threshold max 21.19 V, **+1.06 V**.
- At power-up the precharge waits for the first crest above the threshold: ≤ one half-cycle (8.4 ms) after Z152 is valid. This is added to first light (§R11f.6).

**Hold-off T_W: dropped (lead ruling 7752879917 item 1; −7 parts: U179, U180, D_W, C_W, R_W, 2 decaps).** In the draft it only limited a double fault. Every bound that cited it is re-derived below without it. First light is unchanged, because C_W = 0 at power-up made T_W transparent. `R11F_TW=1` restores the draft for comparison only.

**Direct bounds (control-free DP `att_dp_v0`: at every step the adversary picks precharge, drain or idle, so precharge segments are unlimited and any sag / return shape is covered; zero source resistance; 8 phases; aux, I_UP and the sag divider billed at maximum; no 25 ms cutoff assumed; out §ATT).**

| Case | Class | Bound | Limit (target) |
|---|---|---|---|
| Mixed sag / return, **bypass failed open**, 33 VAC from 0 V, C ×0.8 / ×1.2, 200 ms and 1 s windows | event (single fault + admitted line disturbance) | **≤ 11.363 VA** (200 ms, C ×1.2; 1 s 10.806) | 17 (16.5): **+5.14 VA** |
| same, 24 VAC | event | ≤ 5.680 VA | 17 (16.5) |
| SAG stuck asserted | single fault | **fail-dark**, ≤ 0.238 VA | 5.1 (4.8) |
| Mixed sag / return **from 1 s**, bypass failed open, bulk ≥ restart level 12.78 V, 33 VAC (reviewer's 4.80 question) | information | 10.812 VA | 4.80 **not met**; with T_W it was not met either (5.139) |
| Counter defeated AND bypass failed open (double), ≤ 20 VAC SD-race band | information (double) | 3.181 VA (20 VAC, C ×1.2; 17.5 VAC 2.054) | 5.1 (4.8) |
| Triple: also the SD path missed at 33 VAC | information (triple) | ≤ 10.812 VA | not a design case |

The post-1 s mixed-window class stays an **AC-return event**, as in rev 11e and the rev 11f draft. Each return is a line disturbance. Once the line is steady and in range, the SD path latches BPF on the first failed closure. T_W does not change this answer, which stays open for the reviewer. Healthy-bypass sag / return cycling is the F2 `reopen` row (9.738 VA, any number of reopens), which never used T_W.

**T_W dependence (FMEA; out §ATT).**

| Row that cited T_W in the draft | Single fault? | T_W-free evidence | Result |
|---|---|---|---|
| U170 / U172 inert, CNT_CLR̅ stuck low (counter defeated) | yes | bypass healthy → the attempt closes; State D jobs 10–16 / S3; in range a failed closure latches through SD | pass (no T_W credit) |
| U175 Q14 stuck high (CONF on) | yes | as above | pass |
| U177 / U178 SAG pin stuck high | yes | as above; precharge gate intact | pass |
| SAG net stuck asserted | yes | U169 NOR blocks Q160: fail-dark ≤ 0.238 VA | pass (structural) |
| SAG stuck released / U175 stuck (no CONF) | yes | nuisance-dark; P-ATT2 | unchanged |
| Bypass failed open + admitted mixed sag / return | yes (one fault) | §ATT, unlimited segments: ≤ 11.363 VA | pass vs 16.5 (+5.14 VA) |
| Healthy bypass + mixed sag / return | no fault | F2 `reopen` 9.738 VA | pass |
| First second, worst corner + worst single fault | yes | F2 rows (job 17) | unchanged |
| First light | — | C_W = 0 at power-up | unchanged (1.97 / 2.81 s) |
| Counter defeated AND bypass failed open | **no: double** | ≤ 3.181 VA | information (ruling items 1, 3) |
| Triple (also SD missed at 33 VAC) | no: triple | ≤ 10.812 VA | information (ruling item 3) |

**Result: no single-fault row depends on T_W, so T_W is dropped.**

**FMEA (single faults, out §CNT).**

| Fault | Outcome | Evidence |
|---|---|---|
| U170 / U172 Q stuck high, CNT_CLR̅ stuck high | BPF at the next PERM↑ (nuisance-dark) | P-ATT |
| U170 / U172 inert, CNT_CLR̅ stuck low | healthy bypass: the attempt closes; SD path in range; with a failed bypass (double) §ATT information | State D / S3 |
| U175 stuck (no CONF) | count cleared only by sags: nuisance-dark later | P-ATT2 |
| U175 Q14 stuck high | count held clear; SD path in range | State D / S3; double §ATT |
| **SAG net stuck asserted** (U174 high, C_T short, U173 stuck, divider top open, D164 open) | **no precharge: fail-dark** | §CNT |
| U177 / U178 SAG pin stuck high | count held clear; the precharge gate is intact; healthy bypass → normal | State D / S3; with a failed bypass: §ATT double |
| U169 SAG input open / low | precharge not paused by sags; the counter still sees SAG | N = 2 bounds (rev 11e) |
| U169 BPF input open | pull-up → BPF read high → no precharge | fail-dark |
| SAG stuck released (U174 low, R_T open) | sags no longer clear the count | nuisance-dark; P-ATT2 |
| **D158 short** (forced immediate enable) | enable at closure (T_DLY = 0) | **F2 row d158: 9.738 VA (job 17)** |
| **U167 output stuck (BP_DLYs = 1)** | Q162 forced off in PRE by PC_EN̅ through Q165; BPF may nuisance-latch | **F2 row u167: 9.738 VA (job 17)** |

### R11f.3 Every current at maximum; State D and persistent margin (finding 3)

Bulk aux at 45.67 V (datasheet maximum): **31.1 mW State D** (rev 11e 36.5), **34.1 mW in the precharge / fault states** (billed in every DP bound).

| Load | Rev 11e | Rev 11f |
|---|---|---|
| Q150a / b gate sinks (MMDT5551 Q168) | R_E 27 k: 0.229 mA | **R_E 51.1 k**, V_BE = 0 bound: 0.139 mA, + R_X 2 × 2.2 M: 0.012 mA; **Q181 MMDT5551 + D181 / D182 BAS116 followers** for turn-off |
| Q162 gate | 470 k / 1 M: 0.074 mA | **1 M / 2.2 M: 0.035 mA** |
| U156 dividers; OV divider | 0.089; 0.0136 mA | 0.089; 0.0149 mA |
| C_BULK leakage (0.01 CV, 2 min spec) | 0.330 mA | same (initial absorption: bench P-CL) |
| TVS I_R + Q166 I_DSS | 15 µA | 12 µA |
| PF divider allowance (#9 ≥ 1 MΩ) | 0.050 mA | same |
| Precharge / fault only: Q164 base **1 M** + Q162 G–S 2.2 M | not billed | 0.066 mA |

Line side, instantaneous in the sim and rms-summed in the DP:
- Z152 feed limiter, R_ZS **619 Ω**: ≤ 1.142 mA + I_RB.
- Crest detector |v_t| / 293.1 k.
- Sag divider |v_t| / 1.0665 M.
- **C_IN 100 nF (max 126.5 nF):** the sim uses the signed C dv/dt of the simulated terminal; the DP uses K_H × ω C V_rms with K_H = 2 (sim ratio 1.00).
- At 33 VAC: 1.349 mA + C_IN 3.179 mA rms = 149.4 mVA billed in the DP.
- I_UP is 7.21 mA.

**SD-clear leak (closure timing).** The rev 11b allowance (dividers + 0.25 mA) is replaced by `i_bulk_sdclr`, the precharge-state loads at maximum. With it closure is ≤ 0.523 s (out §R).

**Margin bought (no P_CAP change).** R_E 51.1 k, R_X 2.2 M, Q164 base 1 M (was 220 k), Q165 inputs 470 k, Z152 pull-ups 1 M, R_ZS 619 Ω. State D on the governing proxy point went from +25.5 (R_ZS 649, rev 11f draft) to **+27.5 mVA** (calculation, builder.mi). The full row set is CI jobs 10–16: **3.22254 VA, +27.5 mVA**. P_CAP is unchanged at 1.2360 W (RT 2.49 k): 236 cd/m² line-only (233 with P_ADD), as UX accepted (floor 225).

Rejected levers:
- R_PC 2 × 27 Ω would buy ≈ 450 mVA on the double-fault bound, but first light becomes 2.04 s (> 2.0 s UX).
- U156 dividers ×2 would buy +2.8 mVA, but they change the V_RA thresholds.

**State D (CI jobs 10–16, every reachable row).**

| Job | Rows | Worst VA from 1 s | Margin to 3.25 | Worst point |
|---|---|---|---|---|
| 10-D-ref | p o q a k | 3.22254 | **+27.5 mVA** | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, e 5 ms, τ 198 ms |
| 11-D-por | h l m g n i j | 3.19523 (n) | +54.8 mVA | 33.0 VAC, C ×0.8 |
| 12-D-glitch | y x u w v | 3.18907 | +60.9 mVA | 33.0 VAC, C ×0.8 |
| 13-D-on-a | A B C D E | 3.22254 (D, E) | **+27.5 mVA** | 33.0 VAC, C ×0.8, e 5 ms |
| 14-D-on-b | F G I M z | 3.22254 | **+27.5 mVA** | 33.0 VAC, C ×0.8, e 5 ms |
| 15-D-off-a | J K L N O | 3.18907 | +60.9 mVA | 33.0 VAC, C ×0.8 |
| 16-D-off-b | P Q R S | 3.18907 | +60.9 mVA | 33.0 VAC, C ×0.8 |

All 36 reachable rows govern (lead ruling: every reachable State D row governs). The worst row is +27.5 mVA, against a target of +25.

### R11f.4 Q176 / Z152 (finding 4)

U182 **ATL431LIBQDBZR** shunt (88.7 k / 100 k 1 %) replaces BZX84C4V7. Q176 MMDT5551 limiter with **R_ZS 619 Ω 1 %**, R_ZB 220 k, C_R 10 µF X7R.

| Quantity | Value (datasheet limits) |
|---|---|
| Z152 load at maximum | **0.457 mA** (logic I_CC 10 µA each, 74HC4060 80 µA, comparators, REF3312, ATL431 I_min 80 µA, divider, 1 M pull-ups, Q165 inputs, C_T recharge; rev 11f draft with T_W 0.469) |
| Lowest crest with Z152 required | 22.97 V (early precharge, 17.5 VAC, R_ext 4 Ω) |
| Delivered at the min corner | **0.514 mA, +12 %** (V_BE ≥ 0.4 V, h_FE ≥ 50, BAV70 ≤ 0.855 V, 59.4 Hz) |
| Regulated rail | 4.587–4.901 V |
| **Rail minimum (ripple, C_R min 6.5 µF)** | **4.445 V** |
| Reset / operating margin | LVC1G ≥ +2.79 V; TLV3012B +2.64 V; TLV7031 +2.84 V; 74HC4060 +2.44 V; REF3312 +2.64 V; TPS3808 +2.74 V |
| **Maximum line draw** | ≤ 1.142 mA + I_RB; **1.330 mA at the 33 VAC crest** (V_BE 0.7 V); datasheet-only coarse bound (V_BE ≤ V_BE(sat) 1.0 V) **1.632 mA** |
| R_ZS short (single fault) | ≤ 64 mA peak (h_FE × I_RB): ATL431 over-current, rail may collapse → fail-dark; ≤ 1.5 VA |

**Risk:** MMDT5551 has no datasheet V_BE(on) minimum. The 0.40–0.70 V band is from the typical curves, so it gets bench item **P-Z1**; the coarse bound above is billed as the fallback.

### R11f.5 H2 bleeder and UX condition 3 (finding 5)

- **H2:** Q166 BSS123 (gate = BPF, 100 k G–S) + R_BL 4.53 k 2512. Bulk 45.67 → **12.97 V** (#9 worst PF threshold) in **≤ 2.281 s** (R_BL +1 %, C max 396 µF). This leaves **0.719 s** for #9's takeover inside ≤ 3 s.
- **Q166 open:** dividers only (442 k), **220 s** to 12.97 V. That is VA-safe, but the unit is dark until the store takes over; reported to UX / #9.
- **Q166 short:** 0.465 W in R_BL (1 W part). State D VA **3.855 VA** (+945 mVA to 4.80; job 18).

**UX condition 3, with BPF latched** (bypass failed open, main supply held off until AC is removed):
- **(a) What runs.**
  - Phase 1 (≤ 2.281 s plus #9's takeover, ≤ 3 s in total): nothing.
  - Phase 2 (the store): MCU and radio run. The display runs per S5 / firmware. The relay outputs are held open (HOLD_TRIP / ARM).
- **(b) How long.** The store phase lasts ≈ 37 s typical on the 15 F cell. Only the ≈ 3.1 s hold-up sequence is guaranteed [#9 estimates]. Then the unit is dark until AC is removed.
- **(c) HVAC.** V_DRV is lost at BPF, so every output opens and a call in progress drops. It stays dropped on the store and when the store is flat.
  - **Cool:** fail-safe.
  - **Heat:** the equipment stops under its own limits; the house is unheated until the user acts. That is why the repair is raised.
- **(d) Repair.** Not at once and not guaranteed. **Boot order (lead ruling): write the cause to NVS first, then a best-effort HA publish** of `supply_path`. The cause survives a flat store and is published at the next boot with AC. The HA "device offline" notification goes on the **integration backlog** (not this board).
- **Repair text (UX 2):**
  - "Turn the thermostat's power off for at least 10 s, or lift it off the wall plate for at least 10 s."
  - At Sun Peaks (one transformer feeds five units), body-off-plate only.

**U1 LMR38020FDDAR (SNVSC40, Table 6-1, DDA HSOIC-8):** 1 GND, 2 EN, 3 VIN, 4 RT/SYNC, 5 FB, 6 PG, 7 BOOT, 8 SW, exposed pad GND. There is no VCC pin. The rev 11e order is withdrawn. 'F' = FPWM (Table 4-1); FDDAR has no spread spectrum. **The SDDAR alternate is removed.** FSDDAR stays the production target (0 stock: sourcing hold).

### R11f.6 UX items, store cap and first light

| Item | Rev 11f |
|---|---|
| Line-only rest-awake luminance | 236 cd/m² (233 with P_ADD); UX accepted 233 (#8 7747080073); floor 225 |
| **Store cap** | **255 cd/m²** (lead ruling 7747091679, the #9 basis; 275 withdrawn). It is enforced by the store / boost budget (#9) and **does not share P_CAP** (U92 limits only the line-fed rail) |
| **P-OC10** | photometer through the cover: line-only ≥ 225 cd/m² at RT 2.49 k; store session ≤ 255 cd/m² |
| First light, held up | 1.96 s + SAG release ≤ 8.4 ms = **≤ 1.97 s** (≤ 2.0 s; rev 11e 1.94; §2.11 table updated) |
| First light, rail restart | 2.80 s + 8.4 ms = **≤ 2.81 s** (≤ 3.3 s; rev 11e 2.78; §2.11 table updated) |
| Re-attempt after a brownout / sag | no added hold-off (T_W dropped); the precharge waits only for SAG release (≤ 8.4 ms) |
| Boot order | cause → NVS first; best-effort HA publish |
| HA offline notification | integration backlog |

### R11f.7 Apply list (rev 11f vs rev 11e; LCSC 2026-12-15 PST; `hardware/bom/evidence/jlc-r11f-1.json`, `jlc-r11f-2.search.txt`, `jlc-r11f-3.search.txt` 15:17–15:18)

| Ref | Change | MPN | LCSC (stock, PST) |
|---|---|---|---|
| D5 / D6 | SMBJ48CA → **SM15T56CAY** (SMB → SMC) | ST SM15T56CAY | C1976813, 1,092 (13:48) |
| D1–D4, D22–D25 | STPS3150U reverted → pinned MBRS2H100T3G | onsemi | C83299, 4,369 (13:48) |
| C_IN | 0.22 µF 250 V → **100 nF 100 V X7R 0805** | (C106243) | stocked (rev 11e evidence) |
| U181 (new) | shared 1.25 V reference | TI REF3312AIDBZR | C183104, 12,842 (13:48) |
| U171, U173 | OV / sag-pulse comparators (carried) | TI TLV3012BIDBVR | C20345924, **317 (thin)** (15:17) |
| U174 | SAG timer (TLV3011B → TLV7031) | TI TLV7031DBVR | C2869832, 81,427 (13:48) |
| U177 (new) | MR = PERM̅ OR SAG | TI SN74LVC1G32DBVR | C10096, 123,011 (13:48) |
| U178 (new) | CNT_CLR̅ = NOR(CONF, SAG) | **TI SN74LVC1G02DCKR** (SC-70-5) | C113520, 16,482 (13:49) |
| **U169** | LVC1G08 → **3-input NOR** (BPF pull-up); drives Q160 directly | **TI SN74LVC1G27DCKR** (SC-70-6, DCK; SCES488F: A 1, GND 2, B 3, Y 4, VCC 5, C 6) **primary**; Nexperia 74LVC1G27GW,125 (same land) **unadmitted alternate** until its pin map is verified | C2871289, **326 (thin)**; C548320, 2,572 (15:17) |
| U182 (new) | Z152 shunt (BZX84C4V7 removed) | TI ATL431LIBQDBZR | C701720, 4,646 (13:48) |
| Q181 (new, dual) | Q150 turn-off followers | MMDT5551 (as Q168 / Q176) | see sourcing |
| D181, D182 (new) | low-leakage diodes | Nexperia BAS116,215 | C48502, 103,421 (13:48) |
| R_OVT | 3.32 M → 3 × 1.00 M 0.1 % 0805 | RT0805BRD071ML | C706228 (rev 11e evidence) |
| **R_OVB** | → **76.8 k 0.1 % 25 ppm 0603** | Vishay TNPW060376K8BEEA | C1870357, 4,599 (13:57); alternate RESI PTFR0603B76K8N9 C2692786, 5,206 |
| R_H | → 15 M 1 % 0805 | UNI-ROYAL 0805W8F1505T5E | C42861, 9,586 (13:48) |
| R_SAGB | → 66.5 k 0.1 % 0805 | Vishay TNPW080566K5BEEA | C2088938, **419 (thin)**; Yageo RT0805BRD0766K5L C865607, 8 (13:48) |
| C_T / R_T | 22 nF C0G 5 % 1206 / **422 k 0.1 %** | **Yageo CC1206JRNPO9BN223** (alt. Walsin 1206N223J500CT C880899 835) / Yageo RT0805BRD07422KL | C7500389, 9,964 (15:18); C865483, 2,723 (13:48) |
| R_E ×2 | 27 k → **51.1 k** 1 % | Yageo RC0805FR-0751K1L | C276307, 9,062 (13:48) |
| R_X ×2 | Q150 G–S 100 k → **2.2 M** | Yageo RC0805FR-072M2L | C137552, 22,108 (13:48) |
| Q162 gate | 470 k / 1 M → 1 M / 2.2 M | RC0805 | — |
| Q165 inputs ×3 | 47 k → **470 k** | Yageo RC0805FR-07470KL | C89104, 84,813 (13:48) |
| Q164 base | → **1 M** | RC0805 | — |
| R_ZS | 820 → **619 Ω** 1 % | Yageo RC0805FR-07619RL | C273913, 2,823 (13:48) |
| Z152 pull-ups ×4 | 330 k → 1 M | RC0603 | — |
| BPF (U169) | 100 k pull-down → 100 k pull-up to Z152 | Yageo RC0805FR-07100KL | C96346, 3,206,157 (13:48) |
| U182 R1 / R2, C_R | 88.7 k / 100 k 1 %; 10 µF 16 V X7R 0805 | — | — |
| **Removed** | Q167 (CONF open drain); CNT_CLR̅ 330 k; BZX84C4V7 (Z152); the rev 11e single 3.32 M OV top; **the draft T_W hold-off (U179 TLV7031, U180 LVC1G08, D_W, C_W, R_W, 2 decaps)** | — | — |
| R97 / R98, R_F, U92 RT, RILIM | carried from §R11e.5 / .6 (R97 36.1 k / R98 23.7 k; R_F 453 k; RT 2.49 k; RILIM 69.8 k) | — | — |
| U1 | **LMR38020FDDAR** (FPWM) prototype; FSDDAR production; SDDAR removed | TI | FDDAR C5149193 **2**; FSDDAR C5219334 0 (15:17) |

**Logic-maker rule.** TECH PUBLIC / TWGMC / UMW rows listed under TI MPNs are not used. The rev 11f draft's UMW row for U178 was replaced by the TI DCK part.

**Cost and part count** (pinned base `hardware/bom/pinned/bom-v0@349b910.csv`, out §C; USD per unit at qty 1 / 2 / 10 / 100):

Base: `hardware/bom/pinned/bom-v0@349b910.csv`.

| Build | Δ qty 1 | Δ qty 2 | Δ qty 10 | Δ qty 100 | unique ext. parts | added joints |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 90 → 105 | 191 |
| rev 11c | +171.37 | +85.68 | +47.27 | +30.23 | 90 → 119 | 375 |
| rev 11d | +188.75 | +94.38 | +52.01 | +33.35 | 90 → 122 | 421 |
| rev 11e | +218.49 | +109.24 | +60.25 | +39.01 | 90 → 127 | 513 |
| **rev 11f** | +236.55 | +118.27 | +63.15 | +40.34 | 90 → 132 | 553 |

| Rev 11f vs | 1 | 2 | 10 | 100 |
|---|---|---|---|---|
| rev 8 | +173.86 | +86.93 | +50.55 | +33.39 |
| rev 11c | +65.18 | +32.59 | +15.88 | +10.12 |
| rev 11d | +47.79 | +23.90 | +11.14 | +7.00 |
| rev 11e | +18.06 | +9.03 | +2.90 | +1.33 |

- **Part count vs rev 11e: +16 added, −3 removed, net +13** (lead ruling 7752879917 item 2 accepts +13). Dropping T_W removed 7 parts from the draft's +20 (U179, U180, D_W, C_W, R_W, 2 decaps).
  - Largest blocks: the Z152 shunt (U182, R1, R2, C_R = 4), the shared reference (U181 + 2 caps = 3), the Q150 turn-off followers (3), U177 / U178 + 2 decaps (4).
- Unique external parts: 132 (rev 11e 127, rev 11d 122, rev 11c 119, rev 8 105).

### R11f.8 Bench rows (the operative set; none run; these replace §R11e.8)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| **P-OC1** trip | R97 36.1 k / R98 23.7 k, R96 PCSR, U142 REF3425; ramp the load | trip **487.0–503.8 mA** (nom 495.4) | VBUCK < 3.30 V |
| **P-OC3g** gated S1 | radar step during and after the U90 enable inrush, island gated | peak S1 **< 487.0 mA** (model 462.2); 0 trips in the soak | any trip |
| **D5** TVS | isolated surge, current-limited generator, 10/1000 µs, ≤ 7.8 A | terminal ≤ 69.2 V; buck VIN ≤ 57.13 V | any part above §R11f.1 |
| **P-OV1** OV cutoff | ramp the bulk 40 → 60 V and step at ≥ 9 V/ms, buck at no / max load, at −20 / 25 / 70 °C | Q162 opens at **49.45–51.21 V**, re-closes at **48.47–50.37 V**; **cutoff delay ≤ 200 µs**; VIN ≤ 57.13 V; no linear region | VIN > 58 V |
| **P-ATT** guaranteed window | force the bypass open at a crest and at the loaded trough (17.5 VAC, max load), line in range; D158 short and U167 out high (separate runs); insert U169 / U170 / U172 / U174 / U175 / U177 / U178 faults; hold SAG asserted | **≤ 2 precharge pulses, then BPF set**; with SAG held: **no precharge**; Q158 gate low and Q162 off with BPF set until AC is removed | a 3rd precharge in range; any precharge with BPF or SAG set |
| **P-ATT2** outage return, no nuisance latch | healthy bypass; AC outage then return with equipment-start sags (below the threshold, 1–5 crests) inside the T_conf window; ≥ 20 repeats; also with U175 held reset | **no latch** | BPF set with a healthy bypass |
| **P-SAG** threshold / timing | slow-ramp the line; drop single crests at 59.4 / 60.6 Hz | SAG at a crest **20.05–21.19 V**; T_mc **8.68–12.66 ms**; one missing crest flagged | — |
| **P-H2** bleeder | BPF forced; scope the bulk | 45.7 → 12.97 V in **≤ 2.281 s**; R_BL temperature | > 3 s |
| **P-Z1** Z152 / Q176 | 17.5 VAC, R_ext 4 Ω, max Z152 load, −20 / 70 °C; then 33 VAC | Z152 ≥ **4.44 V** at the trough; line draw ≤ **1.33 mA** peak at 33 VAC; Q176 V_BE inside 0.40–0.70 V | Z152 < 4.4 V |
| **P-AUX** aux | Z152 feed line current at 17.5 / 24 / 33 VAC; bulk aux with the buck off | line ≤ 1.349 mA rms (excl. C_IN) at 33 VAC; bulk aux ≤ 0.68 mA at 45.7 V | — |
| **P-CL** C_BULK leakage | after power-up, bulk aux at 1 s / 10 s / 2 min | ≤ 0.33 mA at 2 min (spec); record the early absorption current | — |
| **P-OC10** luminance | photometer through the cover | line-only ≥ 225 cd/m²; store ≤ 255 cd/m² | — |
| **P-IR** first light | AC return, held up / restart | ≤ 1.97 s / ≤ 2.81 s | > 2.0 / > 3.3 s |

### R11f.9 Flags and handoffs

- **F2 vs the precharge method:** F2 BOUND 12.384 VA vs precharge method 11.80 VA (rev 11f) / 11.85 (rev 11e) = **+4.9 % / +4.5 %**. That is under the 10 % report threshold. The rev 11e F2 port, at the rev 11e aux, gave 12.452 (+5.1 %). The governing figure is the F2 bound, +4.12 VA to 16.5. The legacy F1 DP (rev 10 burst/LL_SHED sequence, jobs 07–09) now samples b2 16.712 VA (C ×1.2, φ 0.375π; half-step 17.22). It does not model the rev 11e/11f architecture, where Q162 blocks the buck until BP_DLYs and precharge is SAG-gated, so F2 supersedes it under ruling 7747049033 item 1. It is reported only, not a design case..
- **Triple / double faults (information only, ruling 7752879917 item 3):** without T_W, the triple (counter defeated + bypass failed open + SD path missed at 33 VAC) is ≤ 10.812 VA and the double in the ≤ 20 VAC band ≤ 3.181 VA (§R11f.2). With T_W they were 5.139 / 1.504. Neither is a design case.
- **Post-1 s mixed sag / return windows (reviewer's 4.80 question):** not met with or without T_W (10.812 / 5.139 VA). Classed as an AC-return event (16.5 target, met at 11.363 VA). Open for the reviewer.
- **[verify]:**
  - TLV3012B t_pd over temperature (allocation 200 µs: P-OV1);
  - MMDT5551 V_BE(on) (P-Z1);
  - REF3312 I_Q / V_IN min (billed 8.5 µA / 1.8 V);
  - Nexperia 74LVC1G27GW pin map from its own datasheet (the Nexperia and LCSC PDFs served HTML to builder.mi). Until then it is an **unadmitted** alternate; TI SN74LVC1G27DCKR is primary (SCES488F: A 1, GND 2, B 3, Y 4, VCC 5, C 6);
  - MMDT5551 second-source datasheets (h_FE 50–300 at 0.1–1 mA, V_CEO ≥ 150 V, SOT-363 pin map) before admission;
  - TLV3012B abs-max input current;
  - LMR38020FDDAR pin table at the schematic.

### R11f.10 #10 `sourcing_risk` (rev 11f; every thin-stock part, with its alternate or "none found")

LCSC / JLC catalogue search on builder.mi, **2026-12-15 15:17:59–15:18:10 PST**, `hardware/bom/evidence/jlc-r11f-3.search.txt` (a first console-only pass at 15:11 PST gave the same figures). This is a stock snapshot only; nothing was ordered.

| Ref | Part (LCSC, stock) | Alternate | Note |
|---|---|---|---|
| U1 | TI LMR38020FDDAR (C5149193, **2**; 7 at 07:33) | **none found** with FPWM: FSDDAR C5219334 0, FSQDDARQ1 C20345530 0, SQDDARQ1 0; SDDAR C3192337 15,660 is not FPWM (rejected) | TI-direct / distributor path [verify]; production FSDDAR hold |
| U169 | TI SN74LVC1G27DCKR (C2871289, **326**) | Nexperia 74LVC1G27GW,125 C548320 2,572 (same land, **unadmitted**: pin map unverified); TI SN74LVC1G27DBVR C128410 726 (SOT-23-6, different land) | TECH PUBLIC / MSKSEMI rows not acceptable |
| U171, U173 | TI TLV3012BIDBVR (C20345924, **317**; 2 per unit) | TLV3012BIDCKR C20345925 81 (SC-70-6, different land); TLV3012AIDBVR C62505 122 (same land; A-grade: OV3 / SAG re-run required) | thin; TLV3011B is open drain (not a drop-in) |
| R_SAGB | Vishay TNPW080566K5BEEA 66.5 k 0.1 % 0805 (C2088938, **419**) | 0603 land: Viking ARG03BTC6652 C2684569 1,430; Vishay TNPW060366K5BEEA C2075645 952; Yageo RT0603BRD0766K5L C861515 842 (all 0.1 % 25 ppm, 75 V; the divider bottom sees ≤ 1.3 V) | footprint choice at schematic freeze |
| R_F | Yageo RT0805BRD07453KL 453 k 0.1 % 0805 (C865502, **234**) | Viking ARG05BTC4533N C2683099 12 (0805); Yageo RT1206BRD07453KL C870746 4,969 (1206 land, 200 V) | thin |
| Q168, Q176, Q181 | Diodes MMDT5551-7-F (C500783, thin: 4 at 09:33) | JSMSEMI MMDT5551-JSM C33960091 55,768; hongjiacheng MMDT5551 C41375116 26,159; CBI MMDT5551DW C2919803 18,881; Jiangsu Changjing C148105 6,387 (h_FE 100–300) | **unadmitted** until the datasheet check above; HFE_Z (50, 300) is the design basis |
| C_T | Yageo CC1206JRNPO9BN223 22 nF C0G 5 % 50 V 1206 (C7500389, 9,964) | Walsin 1206N223J500CT C880899 835 | not thin; now pinned |
| Carried | TPS3808G01DBVR (LCSC 0), SN74LVC74APWR, TPS389001DSER, BZX84C12-7-F, C96, REF3125, BAT54 | rev 11c / 11d lists | unchanged |

### R11f.11 Handoffs

- **#9:**
  - PF divider ≥ 1 MΩ (billed 0.05 mA);
  - store discharge peaks into the system rail < 1.11 A (unchanged);
  - takeover allowance 0.719 s;
  - store cap 255 cd/m².
- **UX:** first light 1.97 s held up / 2.81 s rail restart (§2.11 table updated); store cap 255; Q166-open dark phase 220 s.

## R11e. Rev 11e apply package (non-operative; §R11f governs) (lead disposition #8 7737859032; rulings 7737791764, 7739664011, 7739719581; UX 7739705688)

### R11e.0 Results against the targets

| Target | Rev 11e | Margin | Evidence |
|---|---|---|---|
| First second ≤ 17 VA (design ≤ 16.5) | intact 9.94; worst single fault 11.85 (one R_PC shorted); BP_DLYs stuck high 5.92; F1 sampled b2 16.598 (rev 10 DP, coarse grid; **flag §R11e.9**) | +4.65 to 16.5 | out §F, §F1 (jobs 07–09) |
| Persistent fault from 1 s ≤ 5.1 VA, **≥ +300 mVA** | BL (DP, aux billed): **4.6391 VA** (τ max, φ 0.375π) | **+460.9 mVA** | jobs 03–06 |
| Normal from 1 s ≤ 3.25 VA, ≥ +250 mVA | S3: E2 3.0896, B10 3.1198, D 3.1617 | +160.4 / +130.2 / +88.3 mVA to 3.25 | out §S3 |
| **State D ≥ +25 mVA** (ruling 7739664011; 3.25 hard; every reachable row governs) | worst row **3.22365 VA** (rows p, o, q, a, k, D, E, F, G, I, M) | **+26.4 mVA** | jobs 10–16 |
| Transient envelope ≥ 20 V | smallest +20.1 V (100 V parts at T_j 70 °C), buck VIN +22.6 V | ≥ +20.1 V | out §OV2 |
| BPF capture | ≤ 2 precharges (count), independent of phase / trough / SD edges | — | out §CNT |
| Uncounted (sag-aborted) attempts | ≤ 11.33 VA any window (alternating sag / return to 33 VAC); ≤ 2.374 VA steady below the sag threshold | +5.17 VA / +2.43 VA | out §SAG |

Aux currents are billed at their datasheet maximum in every row: h_FE and V_BE maximum for the limiter, C_BULK leakage 0.01 CV, and comparator / logic I_CC maximum. The corner check is coarse: line 17.5 / 24 / 33 VAC × R_ext × C ×0.8 / ×1.2 × R_S ×0.95 / ×1.05. It found the same controlling corner in every State D row: 33 VAC, 0.5 Ω, C ×0.8, R_S ×0.95. BL is controlled by τ max. The corner sweep is a check, not the deciding evidence.

### R11e.1 Transient envelope and the switching OV cutoff (item 1)

**Circuit.** The rev 11d linear clamp is removed: Z160, its 1 k / 10 k / 22 k / 47 k and Q164 47 k B–E.
- **U171 TLV3012B** (internal 1.242 V reference, push-pull, Z152 rail) compares the divided bulk, 3.32 M 1 % 0805 / 78.7 k 0.1 %. **R_H 7.32 M** provides the hysteresis.
- OV, BPF and PC_EN̅ form a three-input OR, each through 47 k into the **Q165** MMBT5551 base (100 k B–E). Q165's collector drives Q164 (MMBT5401, 100 k B–E) through 100 k, and Q164 pulls the Q162 gate to the source. **Q162 is fully off: there is no linear loop.**
- The Q162 gate network is 470 k / 1 M (it was 47 k / 100 k).

| Quantity | Value |
|---|---|
| OV rising | **51.70–56.72 V** (V_REF ± tempco, V_OS, R_OVT 1 % thick film + 100 ppm/K) |
| OV falling | 49.31–54.79 V; hysteresis ≥ 1.85 V per part |
| Inactive at 33 VAC | bulk ≤ 45.67 V vs falling min 49.31 V: +3.64 V |
| Bulk dV/dt in a surge | ≤ (76.4 − 51.7) V / R_S min 7.79 Ω / C min 264 µF = 12.01 V/ms |
| Response | ≤ 60 µs (TLV3012 t_pd 50 µs [verify fig.] + Q165 / Q164 / Q162 gate 10 µs) |
| Overshoot | 0.72 V |
| **Buck VIN max** | **57.44 V vs LMR38020 80 V: +22.6 V** |

**SMBJ48CA (D5; SMBJ45CA rejected) against the accepted surge spec** (I_PP ≤ 7.8 A, 10/1000 µs, ≤ 70 °C; ruling 7739664011): V_C 77.4 V at 25 °C, 79.3 V at 50 °C and **80.9 V at 70 °C** (+0.1 %/K [verify Littelfuse α]).

| Part | Node | Rating | Worst | Headroom |
|---|---|---|---|---|
| C_IN 0.22 µF X7R **250 V** 1206 (was 100 V) | terminals | 250 V | 80.9 V | +169.1 V |
| Bridge D1–D4 and crowbar bridge D22–D25 **STPS3150U** (150 V; was MBRS2H100) | terminals | 150 V | 80.9 V | +69.1 V |
| Q150a / Q150b SUM90P10-19L; Q158 DMP10H400SE; Q162 SQD40P10-40L (OV open: V_DS = bulk) | bridge (+) / bulk | 100 V | 79.9 V | **+20.1 V** |
| BSS123 (Q151 Q156 Q157 Q159 Q160 Q163 Q166 Q167); C150; **C_BULK EEVFK2A331M** | bulk | 100 V | 79.9 V | **+20.1 V** |
| MMBT5401 Q154 / Q164 | bridge (+) / bulk | 150 V | 79.9 V | +70.1 V |
| MMBT5551 Q165; **MMDT5551 Q168 (sinks), Q176 (limiter)** | bulk / terminal | 160 V | 80.9 V | +79.1 V |
| Bulk / terminal resistors 0805 150 V (3.32 M, 470 k / 1 M, R_ZB 220 k, sag 1.00 M, R_F 453 k) | bulk / terminals | 150 V | 80.9 V | +69.1 V |
| R_BL 4.53 k 2512; R_PC 2 × 22 Ω 2512 | bulk | 200 V | 79.9 V | +120.1 V |
| **LMR38020 VIN** (behind the OV cutoff) | buck VIN | 80 V | 57.4 V | **+22.6 V** |
| Buck input ceramics 100 V X7R | buck VIN | 100 V | 57.4 V | +42.6 V |

The smallest headroom is **+20.1 V**, meeting the ≥ 20 V rule. **P-OV1** confirms the cutoff on the bench.

### R11e.2 Count-based BPF capture, N = 2 (item 2; ruling 7739719581)

**Circuit.** U170 is redrawn as FF_A of a two-stage counter. Its rev 11d D_OK̅ RC, 1 k and D162 are dropped.
- **U170 / U172 SN74LVC1G74** are clocked by PERM↑. Q̅_B → U161b PRE̅, so BPF sets on the **2nd counted PERM↑**. Fix A (U169) then holds Q158 off until AC is removed.
- **CNT_CLR̅** (330 k pull-up, wired-AND) clears the count on either of two conditions:
  - **CONF**: U175 74HC4060 Q14 → Q167. MR = PERM̅. The clock is the U173 crest pulses. This gives T_conf ≥ 67.6 s of PERM held with crests present.
  - **SAG**: U174 open drain, low when ≥ 1 crest is missing at a line that can abort a closure.
- Only attempts that fail **with the line in range throughout** reach the count. Sag-aborted attempts do not count. No U167 section is used; U167 stays at its rev 11d use.

| Item | Value |
|---|---|
| Attempts | **2 precharges, 1 counted failure**, independent of onset phase, trough, sag / return, SD edges and BP_DLYs |
| T_conf vs unfed-bulk decay to SD | 67.6 s vs **≤ 28.4 s** (exact RC on both U156 dividers, C max, 17.5 VAC). This reconciles with rev 11b's ≤ 31 s, which used a constant-current floor and was looser. The escalation's 54.9 s billed one divider: an arithmetic error. SD therefore latches before CONF can clear a count. |
| Second attempt (SD path missed: double fault) | ≤ **4.78 VA** in any 200 ms window at 33 VAC from the billed restart (V_RA fall min − t_assert droop), +20 mVA to 4.80. From 0 V (coarse) 6.38 VA, inside 16.5 VA. ≤ 1.5 VA at 17.5–20 VAC, where the SD race is tight. |
| First second with N = 2 | inside 16.5 VA (out §CNT), and inside the control-free DP for any number of attempts (§R11e.3) |

**BP_DLYs stuck high: independent path.** BPF and PC_EN̅ drive Q165 directly, so with BPF set Q162 is off and Q153 holds the buck EN low, whatever BP_DLYs does. Fix A holds Q158 off. D158 short and U167 stuck high are separate rows (out §F): **5.92 VA** first second, 0.135 VA from 1 s.

**FMEA (out §CNT).**

| Fault | Outcome |
|---|---|
| U170 / U172 Q stuck high, CNT_CLR̅ stuck high | nuisance-dark (safe) |
| Counter inert, CNT_CLR̅ stuck low, U161b PRE̅ open | SD path in range, plus the §R11e.3 bound below range; latent → P-ATT |
| U175 stuck (no CONF) | nuisance-dark → P-ATT2 (CONF case) |
| CONF stuck on | SD path, plus the §R11e.3 bound; latent → P-ATT |
| **Sag detector stuck asserted** (U174 low, C_T short, U173 low, divider top open) | every attempt uncounted: **independent coarse bound ≤ 2.374 VA** steady (§R11e.3); in range the SD path still latches |
| Sag detector stuck released | sags no longer clear the count: outage-return sags can latch (nuisance-dark) → P-ATT2 |
| U173 stuck high (no pulses) | the count clears only at POR (nuisance-dark) |

### R11e.3 Sag detector and the uncounted-attempt bound (ruling 7739719581)

**Circuit.** D164 BAV70 (full wave) → 1.00 M / 57.6 k 0.1 % → **U173** TLV3012B gives one pulse per crest above the threshold. That pulse charges C_T 47 nF C0G 1 % ‖ R_T 200 k 0.1 % through **D163 BAV199** (low leakage; BAT54 rejected). **U174** TLV3011B drives SAG̅.

| Quantity | Value | Requirement |
|---|---|---|
| Sag threshold (terminal crest) | 22.38–24.67 V | ≥ 16.92 V (V_RA max + 2 V_D + ripple): every line that can abort a closure is flagged |
| T_mc | 8.64–13.36 ms | > 8.33 ms (+0.30 ms); one missing crest at c* 25.35 V flagged (+0.72 ms) |

**Bounds.** These extend the rev 11d 8.35 VA argument with a control-free DP. Precharge, drain and idle are chosen adversarially at every step (Fix A forbids precharge and drain together), from any bulk, over 8 window phases. This covers every sequence of sag-aborted attempts, at any count state, onset phase and sag / return shape.
- **Alternating sag / return up to 33 VAC:** any 200 ms or 1 s window ≤ **11.33 VA** vs 16.5. Once the line is steady and in range, the next failed closure latches (SD path, or the count).
- **Steady line below the sag threshold** (≤ 17.25 VAC; also the sag-detector-fault bound): ≤ **2.374 VA** from 1 s vs 4.80, for any number of attempts.

### R11e.4 Aux currents at datasheet maximum and the margin bought (item 3; ruling 7739664011)

| Bulk side at 45.67 V | Rev 11d as drawn | Rev 11e |
|---|---|---|
| Q150a / Q150b gate drive | 2 × 47 k: 1.473 mA | **MMDT5551 dual sink, R_E 27.0 k**: 0.229 mA |
| Q162 gate drive | 0.736 mA | 470 k / 1 M: 0.074 mA |
| U156a / b dividers; OV divider | 0.089 mA | 0.089 + 0.0136 mA |
| C_BULK leakage (0.01 CV); D5 + Q166; PF allowance (#9: ≥ 1 MΩ) | 0.330 / 0.015 / 0.050 mA | same |
| **Total** | 2.693 mA = **123.0 mW** | 0.800 mA = **36.5 mW** |

| Line side (instantaneous, in the sim and the DP) | Rev 11e |
|---|---|
| **Z152 feed: Q176 current limiter** (MMDT5551: pass + sense; R_ZS 820 Ω 1 %, R_ZB 220 k; was a 22 k resistor, 13 k in the escalation) | min(h_FE · I_RB, 0.801 mA) + I_RB, billed at h_FE 300 / V_BE max |
| Crest detector 261 k + 32.4 k; sag divider 1.00 M + 57.6 k | \|v_t\| / 293.1 k; \|v_t\| / 1.047 M |
| **I_rms at 33 VAC** | **1.024 mA = 33.8 mVA** (with 13 k: 2.405 mA = 79.4 mVA) |

- Z152 load: 0.381 mA. Pull-ups go 100 k → **330 k**: the four inherited ones plus CNT_CLR̅ [verify at schematic that no 330 k node drives an edge-rate-limited input].
- Limiter minimum supply: 0.448 mA at the lowest loaded crest of 23.19 V (h_FE 50, V_BE 0.45 V): **+18 %**.
- I_UP: 8.47 mA (rev 11d 9.39).
- Rail pull-downs: UI_ALLOW / CLR_ARM 4.7 k → 47 k; BL_PERMIT 10 k → 100 k (P_ADD 10.2 → 4.3 mW).

**Order of the ruling.**
- **(1) Find ≥ 40 mW before touching P_CAP.**
  - Bulk: 86.5 mW against rev 11d as drawn, ≈ 8 mW against the escalation design.
  - Line: the limiter removes 45.6 mVA at 33 VAC (79.4 → 33.8). At the State D sensitivity (≈ 1.5 mVA per bulk mW) that is worth ≈ 30 mW.
  - Rail: 5.9 mW.
- **(2) P_CAP.** State D does **not** respond to the line-only P_CAP below REST_RX (1239.2 mW): the va_rev10 load is max(P_CAP, REST_RX) outside bursts. Lowering P_CAP further therefore buys nothing there.
  - RT **2.49 k** (P_CAP 1.2360 W) is the highest E192 step at or below REST_RX. 2.46 k / 2.43 k cost 11–27 mVA in State D.
  - Probe evidence (calculation, builder.mi): RT 2.49 k with the 13 k feed, rows D / p = 3.26022, **−10.2 mVA (fail)**. With the limiter, 330 k pull-ups and R_E 27 k, rows D / p / k = **3.22365, +26.4 mVA**.

**Luminance.** Line-only rest-awake luminance is **236 cd/m²** (233 with P_ADD billed). That is below UX's 245 pre-acceptance but above the 225 floor (rev 11d 257), so it is **reported to UX**. **The store cap does not share P_CAP.** The store session is capped at 275 cd/m² by the boost and store budget; U92 limits only the line-fed rail.

**State D (CI jobs 10–16, 7 ms onset, aux billed).**

| Rows (jobs 10–16) | Bound (VA) | Margin to 3.25 |
|---|---|---|
| p, o, q, a, k, D, E, F, G, I, M (11 rows) | **3.22365** | **+26.4 mVA (governs)** |
| n | 3.19635 | +53.6 |
| g | 3.19467 | +55.3 |
| h, l, m, i, j, w, v, N, O, P, Q, R, S | 3.19020 | +59.8 |
| C | 3.18357 | +66.4 |
| B, z | 3.17356 | +76.4 |
| A | 3.16762 | +82.4 |
| y, x, u, J, K, L | 3.16397 | +86.0 |

All 36 reachable rows are at or above +26.4 mVA, so each meets the +25 mVA target. Rev 11d's worst row was 3.22943 VA (+20.6 mVA), with the aux as drawn and not billed at datasheet maximum.

### R11e.5 Trip chain (R_F 453 k; ruling 7739664011)

- R96 PCSR2512BR020M6, U142 REF3425IDBVR.
- **R97 36.1 k (RT0603BRD0736K1L C861351) / R98 23.7 k (RT0603BRD0723K7L C861245)**, 0.1 %. The unconstrained E192 pick, 29.4 k / 19.3 k, has no stocked 19.3 k; the stocked pair costs +0.02 mA.
- **Trip 487.0 / 495.4 / 503.8 mA** (min / nom / max); widened min 485.3 mA; I_th billed 507.05 mA (BL).
- Nuisance basis: gated S1 **462.2 mA** at R_F 453 k (was 523.3 mA at 302 k). Headroom **+5.01 %**.

### R11e.6 Apply list (rev 11e vs rev 11d; LCSC 2026-12-15 PST, `hardware/bom/evidence/jlc-r11e-*.json`)

| Ref | Change | MPN | LCSC (stock, time PST) |
|---|---|---|---|
| D5 | SMBJ48CA (carried from 11d; 45CA rejected) | Littelfuse SMBJ48CA | C151264, 3,503 (07:33) |
| C_BULK | carried | Panasonic EEVFK2A331M 100 V | C178734, 620 (07:33) |
| Q162 | carried; gate 470 k / 1 M | Vishay SQD40P10-40L_GE3 | C141570, 1,865 (07:33) |
| D1–D4, D22–D25 | MBRS2H100 → 150 V | ST STPS3150U | C40041, 1,818 (07:54) |
| C_IN | 100 V → 250 V 0.22 µF X7R 1206 | TDK C3216X7R2E224K160AA (or equivalent) | **not found by MPN** (07:55, 08:21): flag |
| U171, U173 (new) | OV cutoff; sag pulse | TI TLV3012BIDBVR | C20345924, **324** (07:33) |
| U174 (new) | SAG timer | TI TLV3011BIDBVR | C20345920, 905 (07:33) |
| U172 (new) | count FF_B | TI SN74LVC1G74DCUR (line +1) | C70285, 7,777 (07:33) |
| U170 | redrawn as FF_A (no new part) | SN74LVC1G74DCUR | — |
| U175 (new) | CONF timer | Nexperia 74HC4060PW,118 | C547023, 2,209 (07:33) |
| Q166, Q167 (new) | bleeder switch; CONF open drain | BSS123 (line +2) | C79015 89,467 (07:33) |
| Q168 (new, dual) | Q150a / Q150b gate sinks | Diodes MMDT5551-7-F | C500783, **4 (thin)**; alternates hongjiacheng MMDT5551 C41375116 26,179 and YONGYUTAI C6562213 2,963 [verify DS] (09:32) |
| Q176 (new, dual) | Z152 feed limiter | MMDT5551 (as Q168) | as Q168 |
| D163 (new) | sag peak hold | Nexperia BAV199,215 | C40919, 30,322 (07:54) |
| D164 (new) | sag pick-off | Nexperia BAV70,215 (line +1) | C2501, 638,102 (07:33) |
| R_BL (new) | H2 bleeder 4.53 k 1 % 1 W | Yageo RC2512FK-074K53L | C878078, 3,880 (07:33) |
| R_OVT / R_H (new) | 3.32 M 1 % / 7.32 M 1 % 0805 | UNI-ROYAL 0805W8F3321T5E / 0805W8F7321T5E | C32391 13,126 / C35729 3,348 (08:21) |
| R_OVB (new) | 78.7 k 0.1 % | RT0603BRD0778K7L | C861558, 2,537 (07:55) |
| sag divider (new) | 1.00 M 0.1 % 0805 / 57.6 k 0.1 % | RT0805BRD071ML / RT0603BRD0757K6L | C706228 74,778 / C861476 2,693 (07:54) |
| C_T / R_T (new) | 47 nF C0G 1 % / 200 k 0.1 % | (C0G 1 % 0603) / RT0603BRD07200KL | C_T **not found** (07:55, 08:21, 09:02): flag; R_T C728585 216,635 |
| R_ZS / R_ZB (new) | 820 Ω 1 % 0603 / 220 k 1 % 0805 | RC0603FR-07820RL / RC0805FR-07220KL | C114638 100,122 / C137568 26,138 (09:36) |
| R_E ×2 (new) | 27.0 k 1 % | RC0603FR-0727KL | C114614, 539,718 (09:36) |
| CNT_CLR̅ + 4 Z152 pull-ups | 100 k → 330 k | RC0603FR-07330KL | C114618, 330,939 (09:36) |
| Q165 OR / Q164 / Q166 G–S | 47 k ×3, 100 k ×4 | RC0603 (existing lines) | — |
| decaps | 100 nF ×3 | existing line | — |
| R_F | 302 k → 453 k 0.1 % 0805 | RT0805BRD07453KL | C865502, **234** (07:54) |
| U92 RT | 2.37 k → 2.49 k 0.1 % | Vishay TNPW06032K49BEEA | C2075951, 5,122 (08:21, 09:36) |
| RILIM | → 69.8 k (VS.init from P_CAP) | 0.1 % 0603 | not fetched: [verify stock] |
| R97 / R98 | → 36.1 k / 23.7 k 0.1 % | RT0603BRD0736K1L / RT0603BRD0723K7L | C861351 26,002 (09:36) / C861245 9,173 (09:03) |
| UI_ALLOW, CLR_ARM / BL_PERMIT | 4.7 k → 47 k / 10 k → 100 k | RC0603 | — |
| U1 | **LMR38020FDDAR** (FPWM, prototype); **FSDDAR** stays the production target; the **SDDAR alternate is removed** | TI | FDDAR C5149193 **7**; FSDDAR C5219334 **0** (07:33): sourcing risk |
| **Removed** | Z160 BZX84-B51 + 4 resistors; D162; U170 RC (100 k + 1 µF + 1 k); Q150a / b 47 k gate feeds; the Z152 22 k feed | — | — |

**U1 check (ruling 7737791764).** LMR38020FDDAR (SNVSC40E) has FPWM without spread spectrum. It uses the same SO-8 PowerPAD pinout as FSDDAR: 1 BOOT, 2 VIN, 3 EN, 4 RT / SYNC, 5 PG, 6 FB, 7 VCC, 8 SW, PowerPAD GND [verify against the SNVSC40E pin table at schematic]. Non-FPWM SDDAR is removed because PFM at light load breaks the FPWM requirement.

**Cost and part count** (pinned base `hardware/bom/pinned/bom-v0@349b910.csv`, out §C; qty 1 / 2 / 10 / 100 USD per unit):

| | Δ cost |
|---|---|
| rev 11e vs CR-3 base | +218.49 / +109.24 / +60.25 / +39.01 |
| vs rev 11d | **+29.73 / +14.87 / +8.24 / +5.66** |
| vs rev 11c | +47.12 / +23.56 / +12.98 / +8.78 |
| vs rev 8 | +155.80 / +77.90 / +47.64 / +32.06 |

- Unique external parts: **127** (rev 11d 122, rev 11c 119, rev 8 105). Added joints: 513.
- **Part count vs rev 11d: +34 added, −12 removed, net +22.** This is one more than the accepted "about 21".
  - The limiter is +2 (Q176 + R_ZS + R_ZB − the 22 k).
  - Putting both sinks in one MMDT5551 saved 1.
  - **Option to reach +21:** share the U171 decap with U173 / U174 at layout (all on the Z152 rail) [layout check].

### R11e.7 H2 bleeder and UX condition 3 (ruling 7737791764)

**H2 circuit.** Q166 BSS123: gate = BPF (100 k G–S), drain → R_BL 4.53 k 2512 → bulk.
- After BPF the bulk goes from 45.67 V to 13.1 V (PF trip) in **≤ 2.26 s**.
- R_BL peak dissipation 0.465 W, ≤ 0.41 J.

| Fault | Effect |
|---|---|
| Q166 short (bleeder always on) | 0.465 W continuous (≤ 1 W): a single-fault load inside the 5.1 VA envelope |
| Q166 open | no bleed; store takeover after ≤ 27.5 s |

**With BPF latched** (bypass failed open; main supply held off until AC is removed):
- **(a) What keeps running.**
  - Phase 1 (≤ 2.26 s): nothing. MCU, radio, display and relay drivers are all off.
  - Phase 2 (the cell): MCU and radio run. The display runs only per S5 / firmware (BL_EN is an MCU output). The relay drivers are held open by HOLD_TRIP / ARM.
- **(b) How long on the store.** Phase 2 starts ≤ 2.26 s after BPF. It lasts ≈ 37 s typical on the 15 F cell; only the ≈ 3.1 s hold-up sequence is guaranteed [estimates, #9]. Then the unit is dark until AC is removed.
- **(c) HVAC outputs.** At BPF, V_DRV is lost (TPSI3050 UVLO), so **every output opens and a call in progress drops**. It stays dropped on the store (ARM cleared) and once the store is flat.
  - **Cool:** de-energised means no call, so this is fail-safe (compressor min-off is served at the next boot).
  - **Heat:** the equipment stops under its own limits, and the house is unheated until the user acts. That is why the repair is raised.
- **(d) HA repair at once.** **Not at once, and not guaranteed.**
  - Firmware can raise `supply_path` in phase 2 on the signature AC_OK ∧ PFB_OK ∧ ¬RUN_ON_AC ∧ BP_CMD = 0 after a cold boot, **if** boot + Wi-Fi + HA publish fit in the cell run time. Typically they do; it is not guaranteed.
  - H2 shortens the dark phase from ≤ 256 s to ≤ 2.26 s.
- **Repair text (UX 2, carried):**
  - "Turn the thermostat's power off for at least 10 s, or lift it off the wall plate for at least 10 s."
  - At Sun Peaks (one transformer feeds five units), body-off-plate only: "Lift the thermostat off the wall plate for at least 10 s."
- **First light (UX 1, carried):** 1.94 s held up / 2.78 s rail restart (out §R).

### R11e.8 Bench rows (the operative set; none run; P-OC1 / P-OC3g / P-ATT replace the §8 and §R11d.8 rows)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| **P-OC1** trip | R97 36.1 k / R98 23.7 k, R96 PCSR, U142 REF3425; ramp the load | trip in **487.0–503.8 mA** (nom 495.4) | VBUCK < 3.30 V |
| **P-OC3g** gated S1 | radar step during and after the U90 enable inrush, island gated; peak R96 current | peak S1 **< 487.0 mA** (trip min); model 462.2 mA. Optional separate guard: < 485.3 mA (widened min). 0 trips in the soak | any trip |
| **D5** TVS | isolated surge at the terminals (current-limited generator, 10/1000 µs, ≤ 7.8 A) | terminal ≤ 80.9 V, bulk ≤ 79.9 V; buck VIN ≤ 57.44 V | any part above §R11e.1 |
| **P-OV1** OV cutoff | ramp the bulk 40 → 70 V, buck at no / max load; then a fast step | Q162 opens at 51.70–56.72 V, re-closes at 49.31–54.79 V; VIN ≤ 57.44 V; no linear region (Q162 V_DS either < 0.5 V or = bulk) | VIN > 60 V |
| **P-ATT** guaranteed window | force the bypass open at a crest and at the loaded trough (17.5 VAC, max load) with the line in range; force BP_DLYs high (D158 short; U167 out high: separate runs); insert U169 / U170 / U172 / U175 / U174 faults | **≤ 2 precharge pulses, then BPF set** (SD path: within ≤ 28.4 s; count: at the 2nd PERM↑); Q158 gate low and Q162 off with BPF set, until AC is removed | a 3rd precharge pulse with the line in range; any precharge with BPF set |
| **P-ATT2** outage return, no nuisance latch | healthy bypass; AC outage then return, with equipment-start sags (to below the sag threshold, 1–5 crests) inside the T_conf window; repeat ≥ 20 times | **no latch** (BPF clear; the count cleared by SAG); also repeat with U175 held reset (CONF case) | BPF set with a healthy bypass |
| **P-H2** bleeder | BPF forced; scope the bulk | 45.7 → 13.1 V in ≤ 2.26 s; R_BL temperature | > 3 s |
| **P-AUX** aux | measure the Z152 feed line current at 17.5 / 24 / 33 VAC, and the bulk aux with the buck off | line ≤ 1.024 mA rms at 33 VAC; Z152 ≥ 4.4 V at 17.5 VAC, max load | Z152 < 4.4 V |

### R11e.9 Flags and handoffs

- **F1 (first second, rev 10 DP re-run at R_F 453 k; ruling 7739664011 item 5): open for a lead ruling.**
  - The sampled worst is b2 **16.598 VA** (C ×1.2, φ 0.375π, burst 120 ms, o 0; job 07). That is **above the 16.5 design target** and below the 17.0 limit.
  - The job's half-step grid estimate is 17.10 VA. Rev 10's fine grid at the same corner found its worst near burst 99.75 ms (16.837 at rev 10 parameters). The R_F change moved the shared grid point by −0.097 VA (rev 10 16.695 → 16.598). A fine-grid rev 11e estimate is therefore about 16.74 VA. That is not run.
  - This DP models the rev 10 burst / LL_SHED enable sequence (enable ≥ 100 ms after the return). It does not model the rev 11d/11e precharge and SD-qualified closure, in which Q162 blocks the buck VIN until BP_DLYs.
  - The operative bound is the τ-independent precharge method (§F): **intact 9.94, worst single fault 11.85, BP_DLYs stuck high 5.92 VA**.
  - Question for the lead: does the rev 10 b2 DP still need to meet 16.5 for this architecture? If yes, the next step is a fine-grid run plus a design lever (for example a longer first-enable delay).
- **Part count:** **+34 −12 = net +22** against rev 11d, one over "about 21". Option to reach +21: share one 100 nF decoupling capacitor between two adjacent new logic parts on the Z152 rail (layout-dependent; not applied).
- **[verify]:**
  - TLV3012 / 3011 t_pd at 10 mV overdrive;
  - SMBJ48CA V_C tempco;
  - MMDT5551 h_FE 50–300 and V_BE over −20…+70 °C (billed: verify the hongjiacheng / YONGYUTAI datasheets before use);
  - Q176a SOA at V_CE ≤ 80.9 V, 0.8 mA (65 mW pulse);
  - 330 k pull-up edge rates;
  - TPS3808 t_assert (P-IR; carried);
  - LMR38020FDDAR pin table;
  - RA t_assert hold (carried).
- **Sourcing:**
  - C_IN 250 V 0.22 µF and C_T 47 nF C0G 1 %: no LCSC stock found by MPN;
  - LMR38020FDDAR 7 / FSDDAR 0;
  - MMDT5551 (Diodes) 4;
  - TLV3012B 324;
  - R_F 453 k 234;
  - RILIM 69.8 k not fetched.
- **#9:**
  - PF divider ≥ 1 MΩ (billed 0.05 mA);
  - store discharge peaks into the system rail < 1.11 A (unchanged);
  - the cell phase timing in §R11e.7 (b), (d).
- **UX:** 236 cd/m² line-only (below the 245 pre-acceptance, above 225).

## R11d. Rev 11d apply package (non-operative derivation record; §R11e governs) (reviewer RETURN #8 7734299796; lead disposition 7734374511)

### R11d.0 State D: every enable (moved from the file head; rev 11d record) (rev 11d out §D, Q162 series term carried; finding 5)

Rev 11d re-runs every State D event case with the buck-input series term (Q162 SQD40P10-40L billed 0.08 Ω, R_BP 76 mΩ), 7 ms ceiling onset, CI run 49548603979 jobs 07–12. Rev 11c values in brackets.

| Variant | VA from 1 s | Margin | Envelope |
|---|---|---|---|
| p retry enable, −100 mW ceiling | 3.17173 [3.17151] | +78.3 | normal |
| h, l, m, g, n, i, j boot / DU8 / AC return / POR | ≤ 3.17173 [3.17151] | ≥ +78.3 | normal |
| k W at the 100 ms UX floor | 3.19825 [3.19802] | **+51.7** | normal (sensitivity; real W ≥ 796 ms): **lowest normal row, ≥ +50 mVA** |
| J–S glitches 0.2 … 200 ms, island off | ≤ 3.19157 [3.19135] (N) | ≥ +58.4 | normal |
| o −20 mW ceiling (rev 9 step, reference) | 3.19436 | +55.6 | reference |
| q / a no ceiling, no hold | 3.22943 [3.22919] | +20.6 to 3.25 | **single fault only** (WIN path failed) |
| A–I, M, z island on (worst D 3 ms) | ≤ 3.22313 [3.22289] | +26.9 to 3.25; ≥ +1.87 VA to 5.1 | **single fault only** (U117, U158 or U159 failed) |

- The series term costs **+0.2 mVA** on every row (k: +52.0 → +51.7). No design change is needed for the +50 mVA target. The rev 11c ≈ +50.5 estimate (DMP10H400SE 0.6 Ω) no longer applies, because Q162 is now 0.08 Ω.
- **Finding 5.** WIN runs from BR_RDY, so the U152 hold cannot use up the window. The physical ceiling starts with the actual U90 output, with the 7 ms onset billed. A late or absent WIN is reachable only when the WIN path itself fails. Island-on gaps are single-fault rows (finding 6).
- **Boot E2** (S3, with Q162) is 3.0182 VA (+231.8 mVA).


Numbers from `hardware/power/va_rev11d.py` (imports `va_rev11c.py` → `va_rev11b.py` → …; routes `vadp` to the new **`vadp_rs.py`**, the DP kernel with a series resistance in the buck input path), output `hardware/power/va_rev11d.out.md`, assembled from CI run [49548603979](https://github.com/sslivins/thermostat/actions/runs/49548603979) at commit 349b910 (11 / 11 green) (job `rev11d`, 11 matrix jobs; Python 3.12.8, numpy 2.1.3, numba 0.61.0). builder.mi (`hw-elec-r11d-*` containers, `--rm`) was used for the LCSC fetches, datasheet text and quick checks. The rev 11c job is now dispatch-only (`which = rev11c`).

### R11d.1 Transient envelope (blocker 1)

**TVS.** **D5 → Littelfuse SMBJ48CA** (same part as D6; LCSC C151264, 3,503 at 2026-12-15 05:04 PST). V_BR 53.3–58.9 V, V_C 77.4 V at I_PP 7.8 A. It must stay off at the 33 VAC + 10 % crest (51.3 V): V_BR min 53.3 V (+2.0 V). **SMBJ45CA is rejected** (V_BR min 50.0 V conducts at that crest). A lower clamp is therefore not available; the residual stays ≈ 77 V and the parts were raised to it.

**Worst residuals:** terminals (C_IN, bridge reverse) **77.4 V**; bridge (+) / bulk = V_C − 2 V_D min = **76.4 V**. Rule: rating − worst ≥ 20 V for every part in any switching state (bypass open / closed, precharge on / off, buck on / off, BPF latched). Out §V2:

| Part | Node | Rating | Worst | Headroom |
|---|---|---|---|---|
| C_IN 0.22 µF X7R; bridge MBRS2H100 (reverse) | terminals | 100 V | 77.4 V | **+22.6 V** (smallest) |
| Q150a / Q150b SUM90P10-19L-E3 | bridge (+) – bulk | −100 V | 76.4 V | +23.6 V |
| Q158 DMP10H400SE-13 | bridge (+) – R_PC | −100 V | 76.4 V | +23.6 V |
| **Q162 SQD40P10-40L_GE3** (rev 11d) | bulk – buck VIN | −100 V | 76.4 V | +23.6 V |
| Q151 Q156 Q157 Q159 Q160 Q163 BSS123 | bulk / gate nets | 100 V | 76.4 V | +23.6 V |
| C150 GRM3195C2A683 | bulk | 100 V | 76.4 V | +23.6 V |
| **C_BULK Panasonic EEVFK2A331M** (rev 11d; 63 V EEUFR1J331 would be **−13.4 V**) | bulk | 100 V (surge 125 V) | 76.4 V | +23.6 V |
| Q154 / **Q164** MMBT5401 | bridge (+) / bulk | 150 V | 76.4 V | +73.6 V |
| **Q165** MMBT5551 | Q164 base | 160 V | 76.4 V | +83.6 V |
| **Bulk / bridge-net resistors → 0805 150 V** (U156 1 M tops, P-FET 47 k gate feeds, Z152 22 k, R_PK 261 k, Q154 R_B, Q164 22 k / 47 k, SD 47 k; ≈ 14 parts; 0603 75 V would be −1.4 V) | bulk / bridge (+) | 150 V | 76.4 V | +73.6 V |
| R_PC 2 × 22 Ω 2512 | bridge (+) – bulk | 200 V | 76.4 V | +123.6 V |
| **LMR38020 VIN, behind the Q162 OV clamp** (unclamped it would be +3.6 V) | buck VIN | 80 V operating (85 V abs, SNVSC40E) | **55.94 V** | **+24.1 V** |
| Buck input ceramics 100 V X7R 1206 | buck VIN | 100 V | 55.94 V | +44.1 V |
| D150–D161 BAT54 | Z152 side | 30 V | 5.3 V | +24.7 V |
| U156 SENSE; Z152 logic rail | divided / clamped nets | own abs max | 2.3 V; 5.32 V | +4.2 V; +0.18 V (≥ 20 V rule not applicable) |

**C_BULK.** EEVFK2A331M 330 µF 100 V, SMD can **18 × 16.5 mm** (was radial 10 × 20): **footprint and height change → mech / #10**. Ripple bound I_C,rms ≤ 5.1 VA / 17.5 V + 2.75 W / 13.28 V = **498 mA** vs 687.8 mA (LCSC listing; [verify] Panasonic FK table at 105 °C). LCSC C178734, **620** (thin; Rubycon 100ZLH330MEFC12.5X35 C1498065 1,152 is a radial alternate needing its own footprint).

**Buck: Q162 becomes a linear over-voltage clamp** (the buck stays LMR38020FSDDAR):

```
Q162 SQD40P10-40L_GE3 (P, −100 V, TO-252): S = bulk, D = LMR38020 VIN; G–S 100 k ‖ Z154 MMBZ5242B; G → 47 k → Q163 BSS123 (gate = BP_DLYs)
Z160 BZX84-B51,215 (51 V 2 %): K = VIN, A → 1 k → Q165 base; 10 k Q165 B–E
Q165 MMBT5551LT1G: E = GND, C → 22 k → Q164 base
Q164 MMBT5401LT1G: E = bulk, 47 k B–E, C → Q162 gate
```

Clamp **46.83–55.94 V** (V_Z 50.0–52.0 V at 2 mA, S_Z ≤ 57.2 mV/K over ±45 K, knee 1.0 V [verify at 45–120 µA], V_BE 0.40–0.75 V [verify], overshoot 0.5 V billed vs 0.12 V estimated). **Inactive at 33 VAC** (bulk ≤ 45.67 V): +1.16 V, so no VA corner sees it. Q162 in the clamp ≤ 1.73 W for ≤ 258 ms, ≤ 0.45 J ([verify] Vishay SOA). BZX84-B56 was rejected: with the hot tempco the buck headroom fell below 20 V. Single faults: clamp parts open → clamp absent (latent, bench P-OV1); Q164 / Q165 / Z160 short → Q162 held off → buck off → dark. Loop stability (C_iss 4.4 nF via 47 k) is P-OV1 / SPICE; no credit is taken for regulation accuracy.

**Buck replacement survey (LCSC 2026-12-15 05:06 and 05:17 PST, `jlc-r11d-2.json`, `jlc-r11d-4.json`).** LMR38020**FSDDAR** C5219334 **0** (sourcing hold continues); LMR38020**FDDAR** C5149193 **17** (FPWM, no spread spectrum: an approved alternate only if stock appears); LMR38020SDDAR 15,672 (PFM at light load: not a drop-in for the FPWM requirement). 100 V class: LM5013DDAR 17,492 and LM5012DDAR 2,445 (non-synchronous, diode emulation at light load: no FPWM, external Schottky); LM5164DDAR 990 and LM5161PWPR 1,453 (1 A, below the 1.028 A I_VBUCK worst). **No buck fixes both FPWM and stock**; the OV clamp gives the envelope with the verified buck. Lead question Q-R11d-3.

### R11d.2 Fail-dark one-attempt invariant, made structural (blocker 2)

```
Fix A  U169 SN74LVC1G08 (Z152): Q160 gate = PERM̅ ∧ BPF̅   (U161a Q̅, U161b Q̅; 100 k pull-down on the BPF̅ input)
       → Q158 (the only bulk feed while the bypass is open) conducts only while PERM is clear AND BPF is clear.
U170   SN74LVC1G74 (Z152) abort latch: D = D_OK̅, CLK = BP_DLYs̅ (U167 spare), CLR̅ = Z152 POR, PRE̅ = 1; Q̅ → U161b PRE̅
       D_OK̅ = U164 spare Schmitt inverter of BP_DLYs → 100 k → 1 µF; fast reset via D162 BAT54 + 1 k into BP_DLYs low
       → a closure aborted (BP_DLYs falls) within T_ok 26.8–201.7 ms of its rise sets BPF.
```

**Structural statement.** With BPF latched: (1) Q160 gate = 0 → **Q158 off whatever PERM does**; (2) D156 holds PERM clear → CHAIN_A / CHAIN_B off → bypass open; (3) BP_CMD = 0 → BP_DLYs = 0 → Q162 off, buck EN low (also Q153). The bypass FETs are back-to-back (no body-diode path) and the Q158 body diode points bulk → bridge, so the bulk has **no feed path**. A VRA clear or release, a PERM clock, a BP_DLYs edge or any crest / trough onset phase changes none of (1)–(3). BPF clears only at Z152 POR (AC removed).

**Reaching BPF (one attempt).**
- **In-service failure at the loaded trough** (the reviewer's case; 14.42 V at 17.5 VAC, up to 2.749 W incl. Q162 0.08 Ω + 1.719 W branch inrush for 3 ms at 5 offsets + 2 mA leak; V_SD / V_D / C corners; 160 runs at 20,000 steps / cycle): lowest bulk when BPF clocks **14.040 V vs V_RA fall max 13.92 V: +0.116 V**; SD fires ≤ 0.27 ms after the onset. Critical trough 14.31 V vs the model's in-range minimum 14.46 V (§S3): **in range the failure latches BPF directly.**
- **After a closure onto a failed-open bypass:** the rev 11b temporal invariant (SD before VRA) holds for every line **≥ 17.25 VAC** (+0.51 V at 17.5 VAC). U170 additionally latches any abort within T_ok.
- **Residual repeated attempts** need a failed-open bypass **and** a line below 17.25 VAC with aborts later than T_ok. Bound for any number of attempts, any onset phase, sag or return shape: the only line current is precharge through R_PC min path 49.3 Ω plus I_UP, so **VA ≤ 17.25 × (23.40 / 49.3 + 0.00939) = 8.35 VA** (+8.15 vs 16.5). Attempts are spaced ≥ 58 ms.
- **BP_DLYs stuck high** (U167 out, D158 short): BPF latches at the first SD; Fix A then holds Q158 off (rev 11c re-enabled precharge through PERM clear here). From 1 s: **I_UP only, ≤ 0.310 VA.** First second 5.89 VA (out §F).

| New-part single fault | Outcome |
|---|---|
| U169 out stuck low / BPF̅ input open | Q158 never on → dark |
| U169 out stuck high | = Q158 shorted (rev 11b row): latent; with a second fault, precharge continues behind BPF → bench **P-ATT** |
| U170 Q̅ stuck low / D_OK̅ stuck high / C_OK short | BPF set → dark until AC removed (nuisance-dark, safe) |
| U170 inert (Q̅ high, D_OK̅ low, C_OK open, CLR̅ low) | falls back to SD-before-VRA + Fix A (in range); latent → P-ATT |

**Trade-off (lead question Q-R11d-2).** U170 also latches on a *legitimate* abort within ≤ 202 ms of a closure (a sag below V_RA, or a dropout shorter than the Z152 hold-up). The unit then stays dark until AC is removed (§R11d.6 repair text). Without U170 the invariant still holds structurally after BPF (Fix A) and in range (SD before VRA); U170 only removes below-range re-attempts that are already bounded at 8.35 VA. Recommendation: **keep Fix A; fit U170 as DNP-able** (D_OK̅ RC populated, U170 footprint), decided by the lead.

### R11d.3 Rev 11c losses in BL and State D (blocker 3)

Q162 is now **SQD40P10-40L_GE3** (48 mΩ max at −4.5 V per the LCSC listing; billed **0.08 Ω** hot) because the DMP10H400SE 0.6 Ω path left the DP only **+2.1 mVA** (builder check q1: `vadp_rs` with rs = 0 reproduces rev 11c 4.8429 VA exactly; at 0.6 Ω 5.0979). The series term is carried everywhere it matters:
- **BL (DP):** `vadp_rs.py` adds RS_SER · i² to the bulk load in the kernel (quadratic series-R buck current); both τ, all 8 phases: **worst 4.8436 VA (+256.4 mVA ≥ 250)**, per job 4.8314 / 4.8326 / 4.8422 / 4.8436 (rev 11c 4.8308 / 4.8319 / 4.8416 / 4.8429: +0.6 to +0.7 mVA). At the rev 11c 0.6 Ω it would be 5.0979 (+2.1 mVA), so SQD40P10-40L is the margin fix.
- **State D:** every event case re-run with `rework.sim` replaced by the series-R load (`sim_rs`, inherited by the fork pools): **lowest normal row k (W at the 100 ms UX floor) 3.19825 VA, +51.7 mVA ≥ 50** (rev 11c +52.0). Other normal rows: p 3.17173 (+78.3); boot / POR h–n ≤ 3.17173 (+78.3); island-off J–S ≤ 3.19157 (+58.4). Single-fault rows: island on A–I ≤ 3.22313 (+26.9); q / a 3.22943 (+20.6). Every row moves +0.2 mVA. No bounding debit is needed.
- **S3 / §F:** E2 3.0182 (+231.8), B10 3.1325 (+117.5), **D 3.1745 (+75.5 mVA)**; §F first second unchanged (worst single fault 11.88 VA).
- R_BP (the bypass) adds a loss in series with the bulk feed, which lowers the buck's share; omitting it is conservative.

### R11d.4 Trip chain (rev 11c, carried)

R96 PCSR2512BR020M6, U142 REF3425IDBVR, **R97 14.9 k / R98 12.1 k** 0.1 % (RT0603BRD0714K9L / RT0603BRD0712K1L). **Trip 551.4 / 560.2 / 569.1 mA** (min / nom / max); widened min 549.7 mA; I_th billed 572.30 mA. Nuisance basis: gated S1 **523.3 mA** (lead ruling 7734062994): **+5.03 %**, verified on the bench by **P-OC3g**.

### R11d.5 Apply list (rev 11d vs rev 11c)

| Ref | Change | MPN | LCSC (2026-12-15 PST) |
|---|---|---|---|
| D5 | SMBJ45CA → | Littelfuse SMBJ48CA | C151264, 3,503 (05:04); p10 0.1559 |
| C_BULK | EEUFR1J331 63 V → | Panasonic EEVFK2A331M 100 V (18 × 16.5 SMD) | C178734, **620** (05:06); p10 2.524 |
| Q162 | DMP10H400SE-13 → | Vishay SQD40P10-40L_GE3 (TO-252) | C141570, 1,865 (05:04); p10 1.2588 |
| Z160 (new) | OV-clamp reference | Nexperia BZX84-B51,215 | C550925, 2,968 (05:04); p10 0.0239 |
| Q165 (new) | OV-clamp NPN | onsemi MMBT5551LT1G | C41095, 872,701 (05:04) |
| Q164 (new) | OV-clamp PNP | onsemi MMBT5401LT1G (Q154 line +1) | C21488, 72,466 (05:04) |
| U169 (new) | Fix A gate | TI SN74LVC1G08DBVR (existing line +1) | C7666, 197,952 (05:04) |
| U170 (new) | abort latch | TI SN74LVC1G74DCUR (existing line +1) | C70285, 7,771 (05:04) |
| D162 (new) | U170 RC reset | Nexperia BAT54,215 (line +1) | C85084, 18,512 (05:04) |
| passives | OV clamp 1 k / 10 k / 22 k / 47 k; U170 100 k + 1 µF + 1 k; U169 100 k; 2 × 100 nF; ≈ 14 bulk-net resistors 0603 → 0805 150 V (Yageo RC0805FR-07…; RC0805FR-07261KL **4** in stock: use the 0.1 % thin-film 0805 alternative at apply) | — | `jlc-r11d-3.json` (05:07) |
| U1 | unchanged, LMR38020FSDDAR | **sourcing hold** (LCSC 0) | C5219334, 0 (05:06) |

U164 and U167 provide the spare Schmitt sections used by U170 (no new line). `bom-v0.csv` rows D5, C_BULK and U1 are updated in this commit; the D6 row is flagged (priced from MDD C173522 while labelled Littelfuse).

**Cost Δ per unit vs the CR-3 base (qty 1 / 2 / 10 / 100): +188.75 / +94.38 / +52.01 / +33.35 USD.** **vs rev 11c +17.39 / +8.69 / +4.74 / +3.12; vs rev 8 +126.06 / +63.03 / +39.40 / +26.40.** Unique external parts **122** (rev 11c 119, rev 8 105); added parts **81** (rev 11c 75, rev 8 26); added joints 421 (rev 11c 375). Out §C.

### R11d.6 UX conditions 1–2 and the supply_path repair

- **UX 1 — §2.11 first-light table:** **1.94 s held up / 2.78 s rail restart** (closure ≤ 0.506 s + BP_DLY 0.044 s; out §R). §2.11 now carries these values.
- **UX 2 — `supply_path` repair text:** **"Turn the thermostat's power off for at least 10 s, or lift it off the wall plate for at least 10 s."** At **Sun Peaks** (one transformer feeds five units) the text is **body-off-plate only**: "Lift the thermostat off the wall plate for at least 10 s." (A breaker cycle there would reset all five.) 10 s ≫ the Z152 hold-up (≈ 0.1 s), so BPF and U170 clear.
- **UX 3 (question) — what runs with BPF latched:** answered in §R11d.7.

### R11d.7 With BPF latched: what keeps running (UX condition 3)

Facts: TPS61094 (SLVSFS3 §8.4): MODE = 0 with EN = 1 is **forced buck** (charges the cell, never boosts); MODE = 1 is auto buck / boost. Contract §11c / HU7: **MODE = ¬RUN_ON_AC, RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK**, with **PF on V_bus (the bulk), trip ≥ 12.97 V**; HOLD_TRIP (charged by MODE) clears ARM at 1.30–1.60 s of accumulated MODE = 1. With BPF latched the terminals still carry AC (AC_OK = PFB_OK = 1) and, by Fix A, **the bulk is unfed**. So there are two phases:

1. **From BPF until the bulk falls below the PF trip.** The buck is held off, PF_OK = 1, MODE = 0 → no boost → **V_SYS collapses within ms**. The bulk decays only on its buck-off load: U156 dividers (2 × 1.03 MΩ) + PF divider + C_BULK / TVS leakage. Duration [estimate, not bounded above by datasheet leakage]: ≈ 1 s when BPF latches at the loaded trough (14.04 V); ≈ 20–35 s typical from a 24–33 VAC crest with the 0.25 mA leak allowance; **≤ 256 s** on the dividers alone (515 kΩ × C max 396 µF × ln(45.67 / 12.97)).
2. **Bulk below 12.97 V.** PF_OK = 0 → MODE = 1 → the cell boosts V_SYS → **the MCU cold-boots on the cell** with AC_OK = PFB_OK = 1 and RUN_ON_AC = 0 (the contract's "internal cutoff with terminal AC present" signature) and BP_CMD = 0. HOLD_TRIP clears ARM at 1.30–1.60 s, so outputs stay open in hardware. V_SYS lasts until the cell reserve cutoff (#9): **≈ 37 s idle typical on the 15 F cell [estimate]; guaranteed only the hold-up sequence ≈ 3.1 s [estimate, #9]**. Then dark until AC is removed.

- **(a) What keeps running.** Phase 1: **nothing** (MCU, radio, display, relay drivers all off). Phase 2: MCU and radio on the cell; display only per S5 and firmware (BL_EN is an MCU output); relay drivers held open by HOLD_TRIP / ARM.
- **(b) How long on the store.** Phase 1: 0 s. Phase 2: ≈ 37 s typical, ≈ 3.1 s guaranteed [estimates, #9], starting ≈ 1 s to ≤ 256 s after BPF.
- **(c) HVAC outputs.** At BPF, V_DRV is lost (TPSI3050 UVLO) → **every output opens; a call in progress drops** and stays dropped on the store (ARM cleared) and once flat. De-energised = no call: **fail-safe for cooling** (compressor min-off served at the next boot); for **heat** the equipment simply stops (its own limits apply) and the house is unheated until the user acts — the reason the repair must be raised.
- **(d) HA repair at once.** **Not at once, and not guaranteed.** In phase 1 the firmware is not running (HA shows `unavailable` after its timeout). In phase 2 firmware can raise `supply_path` (signature: AC_OK ∧ PFB_OK ∧ ¬RUN_ON_AC ∧ BP_CMD = 0 after a cold boot) **if** boot + Wi-Fi + HA publish fit in the cell run time — typical yes, guaranteed no. The old §2.11 row "RUN_ON_AC = 1 ∧ BP_CMD = 1 ∧ on store" is not reachable for BPF and is replaced there.

**Options (lead question Q-R11d-1; none applied):**
- **H — BPF into RUN_ON_AC** (AND3 → AND4 with BPF̅ from the Z152 domain, level-shifted; one LVC1G08 class gate): MODE = 1 at once → phase 1 removed; firmware raises `supply_path` immediately on the cell. Touches the contract hold-up logic (#9, firmware).
- **H2 — BPF-gated bulk bleeder** (BSS123, gate = BPF, + 4.7 kΩ 2512 bulk → GND; ≤ 0.44 W, ≤ 0.41 J per event): phase 1 ≤ 4.7 k × 396 µF × ln(45.67 / 12.97) = **≤ 2.3 s**, no change to the hold-up logic; it only loads a bulk that is already cut off. Cheaper to review; same cell drain as phase 2 above.
- Either drains the cell once per BPF event; the #9 reserve and firmware behaviour need their owners' sign-off.

### R11d.8 Bench rows added or changed (none run)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| **P-OC1** trip threshold | new divider R97 14.9 k / R98 12.1 k, R96 PCSR, U142 REF3425 | **551.4 / 560.2 / 569.1 mA** (min / nom / max) | VBUCK < 3.30 V |
| **P-OC3g** gated S1 (nuisance basis) | radar step during and after the U90 enable inrush, island physically gated (U117 D = WIN̅, CLR̅ = ISL_OK); peak R96 current | peak ≤ 523.3 mA + allowance; 0 trips in the P-OC3 soak | any trip; peak > 549.7 mA |
| **D5** TVS | isolated bench surge at the terminals (current-limited generator), SMBJ48CA fitted | terminal residual ≤ 77.4 V, bulk ≤ 76.4 V; D5 off at a 36.3 VAC crest (leakage) | any part above the §R11d.1 worst |
| **P-OV1** OV clamp | ramp the bulk 40 → 70 V with the buck at no / max load | buck VIN ≤ 55.94 V; no oscillation (scope); Q162 case temperature | VIN > 60 V; oscillation |
| **P-ATT** one-attempt | force the bypass open at a crest and at the loaded trough (17.5 VAC, max load); force BP_DLYs high; insert U169 / U170 faults; sag below V_RA within 200 ms of a closure | one precharge attempt, then dark until AC removed; Q158 gate low with BPF set | a second precharge pulse with BPF set |

### R11d.9 Lead questions

- **Q-R11d-1 (UX 3):** with BPF latched the unit is dark ≈ 1–256 s, then boots on the cell for ≈ 37 s typical (≈ 3.1 s guaranteed) and may raise the repair. Adopt H (BPF into RUN_ON_AC: immediate) or H2 (BPF-gated bleeder: ≤ 2.3 s), or accept the current behaviour?
- **Q-R11d-2:** keep U170 fitted (any abort within ≤ 202 ms of a closure → dark until AC removed) or DNP it (below-range re-attempts bounded at 8.35 VA)?
- **Q-R11d-3:** the buck sourcing hold: LMR38020FSDDAR 0 / FDDAR 17 at LCSC. Approve FDDAR as the alternate (no spread spectrum), or open a 100 V buck redesign (none in stock meets FPWM and ≥ 1.03 A)?

## Rev 11c (lead rulings #8 7731256059)

Rev 11c changes only the parts and values below; every rev 11b circuit (§2.0) is unchanged. Numbers come from `hardware/power/va_rev11c.py` (imports `va_rev11b.py` and re-runs its sections with the rev 11c constants); output `hardware/power/va_rev11c.out.md`, assembled from CI run [49527758629](https://github.com/sslivins/thermostat/actions/runs/49527758629) (job `rev11c`, 14 matrix jobs) at commit 316b2ec. The rev 11b job is now dispatch-only (`which = rev11b`).

| Ruling | Rev 11c | Where (out) |
|---|---|---|
| **1. FET headroom ≥ 20 V over the worst TVS clamp** | Worst bridge (+) / bulk = SMBJ48CA-class V_C 77.4 V − 2 V_D = **76.4 V**. **Q150a / Q150b → Vishay SUM90P10-19L-E3** (−100 V, 19 mΩ, D2PAK); **Q158 / Q162 → Diodes DMP10H400SE-13** (−100 V, SOT-223): **+23.6 V** each (rev 11b −16.4 V). A lower-clamp TVS is not better: it must not conduct at the 33 VAC crest + 10 % (V_BR min > 51.3 V), and SMBJ45CA (V_BR min 50.0 V) fails that, so the clamp stays ≈ 77 V. **Losses re-run** with R_BP billed 76 mΩ (2 × 19 mΩ × 1.6 hot × 1.25; −4.5 V hot 67 mΩ): S3 state D **3.1759 VA (+74.1 mVA)**, B10 3.1338 (+116.2), E2 3.0195 (+230.5); closed-bypass drop 0.419 V vs V_SD min 0.882 V (**+0.463 V**); bypass turn-on ≤ 1.05 ms vs BP_DLY min 5.9 ms (×5.6). DMP10H400SE billed 0.6 Ω as before (hot −4.5 V 0.48 Ω). V_GS clamps: ≤ 12.64 V vs ±20 V | §V, §S3, §SD, §SD-c |
| **2. Nuisance ≥ +5 % over S1 with DP margin ≥ 250 mVA** | In the lead's order. **(a) Lower the normal peak:** the S1 radar step cannot coincide with the U90 enable inrush by rev 11b hardware (U117 CLR̅ = ISL_OK, D = WIN̅: no radar from EN low until WIN min 796 ms after the enable). Modelled with the branch physically coupled (warm gaps: VBUCK loses the branch draw while EN is low and refills the same charge after; cold enables: full 3 ms inrush, load kept): **S1 design worst 523.3 mA** (ungated rev 11b-style 549.6 mA). **(b) Tighten the spread:** R96 → **RESI PCSR2512BR020M6** (0.1 %, 15 ppm/K: ±0.1975 % vs ±0.988 %), U142 → **TI REF3425IDBVR** (0.05 %, 6 ppm/K: ±0.108 % vs ±0.349 %). **(c) Divider** R97 **14.9 k** / R98 **12.1 k** 0.1 % (E192; the E96 grid has no ratio between 1.1193 and 1.1271 V and would cost 3.4 mA of I_th). **Trip 551.4 / 560.2 / 569.1 mA**, widened min 549.7 mA: **headroom +5.03 %**. I_th billed 572.30 mA: **DP worst 4.8429 VA (+257.1 mVA)**. Trade-off if S1 is read ungated (547.1 mA): I_th 597.59 mA → DP 5.0193 VA (+80.7 mVA): **both targets cannot be met on that reading** | §N, §BL, §BLX |
| **3. BZX84C12 → MMBZ5242B; TPS3808G01 in sourcing_risk** | **Drop-in** (SOT-23 1 A / 2 NC / 3 K [verify at symbol], V_Z 11.40–12.60 V, leakage 1 µA at 9.1 V = 0.9 % of the G–S current, 18 mW vs 225 mW): **onsemi MMBZ5242BLT1G** on Z150 / Z150B / Z153 / Z154 (LCSC C236184 6,592). **TPS3808G01DBVR** (4 per unit) in sourcing_risk: LCSC C19653 **0** (2026-12-15 02:38 PST) | §Z, §C |
| **Correction to rev 11b** | The SUD50P06-15 data sheet is Vishay doc **68940** (rev 11b cited 68986); Q_g max **165 nC** at −10 V (rev 11b billed 60 nC). Rev 11b turn-on recomputed: ≤ 1.73 ms vs 5.9 ms (×3.4): its conclusion held | §SD-c |
| **#9 handoff (round 10b)** | Store discharge peaks into the system rail < 1.11 A: accepted as in rev 11b (no H-VA-FAULT budget assumes more; the store is downstream of V_SYS, not on the precharge / limiter path) | §7 |

- **Kept:** all UX conditions (§0.2; P-OC10 photodiode no TX-correlated dip > 5 %; P-IR first light ≤ 3.3 s after a rail restart, ≤ 2.0 s held up), luminance 257 cd/m² (P_CAP 1.28 W), state D margins (S3 D +74.1 mVA), first-second table (worst 11.88 VA), W / H / RA / G2 / D2 (re-run, unchanged).
- **Layout / mech:** Q150a / b DPAK → **D2PAK** (TO-263), Q158 / Q162 SOT-23 → **SOT-223**, R96 1206 → **2512** (Kelvin), U142 SOT-23-3 → **SOT-23-6** (REF3425, EN tied to IN).
- **Cost Δ per unit vs the CR-3 base (qty 1 / 2 / 10 / 100): +171.37 / +85.68 / +47.27 / +30.23 USD.** Rev 11c − rev 11a **+17.16 / +8.58 / +3.56 / +2.43**; − rev 8 **+108.68 / +54.34 / +34.67 / +23.28**; − rev 11b +6.03 / +3.02 / +1.69 / +1.23. Unique external parts **119** (rev 11b 118, rev 11a 115); added parts 75.

Rev 11b answers (kept below as the base of rev 11c):
- the rev 11a parts-review RETURN (#8 7724990187, F1–F5 and notes 7–8);
- the UX approval conditions on rev 11a (#8 7724966109);
- the lead's rev 11b direction: stop proving tight timing chains; use simpler circuits that are robust by construction.

| Brief item / finding | Rev 11b | Where |
|---|---|---|
| **1 / F1. Hold-off** | **U152 TPS389001 + CT caps + MR̅ stretcher removed.** Two **TPS3808G01 with CT = VDD** (internal delay **180–420 ms**, datasheet min/max, no capacitor state), cascaded: RESET_A drives MR̅_B directly. A **handshake latch L** (U168 LVC1G74: PRE̅ = TRIP̅, CLR̅ = HOLD_OK) holds MR̅_A low until **HOLD_OK** (RESET_B through a Schmitt buffer) has actually asserted. Capture rests on no pulse width, no t_MRW and no CT discharge. **U90 EN = BRANCH_ON′ ∧ HOLD_OK ∧ Q̅_L** (U157 LVC1G11). **OFF ≥ 360 ms after the MR̅_A release** (vs DP horizon 300 ms). Every MR̅ / RESET level checked at the pin | §2.0.1, out §H |
| **2 / F2. Fail-dark** | **Q158 P-FET in series with R_PC, on only while PERM is clear.** After the closure the bulk is fed only through the bypass, so a failed-open bypass makes the bulk fall **at any load (zero load included)** until SD fires at a crest; **BPF latches on that detection**, not on load current. BPF_CLK = SD_HI ∧ BP_DLYs (Schmitt-buffered). **Q154 → MMBT5401 (150 V)**, R_B = R_BE = 10 k, D159 E-B clamp; collector → 47 k → SD node, clamped to the Z152 rail by D157: **SD ≤ 5.32 V vs 5.5 V**; Q154 V_CE ≤ 77.4 V at a TVS clamp vs 150 V. Temporal invariant across a sag: **+0.51 V at 17.5 VAC** (analytic), +2.11 V sampled (1008 runs) | §2.0.2, out §SD |
| **3 / F3. First second** | D151 is removed: the LMR38020 EN pull-up is **sourced from BP_DLYs**. **CHAIN split**: CHAIN_A (BP_OK ∧ PERM) drives Q150a, CHAIN_B (VRA_B ∧ PERM) drives Q150b; a CHAIN-to-GND short turns on one FET only. Loaded precharge (buck running through R_PC) **was 17.08 VA** in the model (LMR38020 EN ignored / EN–VIN bridge), so **Q162 (SI2309CDS) is added in series with the LMR38020 VIN, on only with BP_DLYs**: that fault mode is removed. **Single-fault table: worst 11.88 VA** (one R_PC shorted); intact 9.97 VA | §2.0.3, §3.3, out §F |
| **4 / RETURN 4. Re-arm** | TPS3808G01 **±2 %, hysteresis 3 % max, I_SENSE ±25 nA** (SBVS050N 6.5–6.6): V_RA falling **13.28–13.92 V**, rising ≤ 14.34 V. No credit for the typical SENSE delay: the just-above-threshold bound is tabulated against t_assert (≤ 16.5 VA up to 1 ms; **[verify] hold, P-IR**). Either channel failed: the other still opens the bypass and clears PERM; **every re-admission is SD-qualified** (≤ 124 ms after V_RA rising). VRA_DLY removed | §2.0.4, out §RA |
| **5 / F4. Persistent fault from 1 s** | **Trip cap 598.5 → 566.8 mA** (R97 115 k / R98 90.9 k 0.1 %), DP re-run with **100 µs latency billed** (I_th 569.74 mA), both τ: **worst 4.8249 VA (+275.1 mVA)** by design. P_CAP stays **1.28 W** (1.20 W was tried: 218 cd/m² < the 250 floor, DP gain only 13 mVA). Nuisance headroom falls to **+2.7 %** (flag) | §3.1, §3.2, out §BL, §N, §E |
| **6 / F5. State D** | **ISL_OK = U90_EN ∧ BR_RDY** supplies the WIN RC and comparator; **Q161 resets C99 in ≤ 24 µs** whenever ISL_OK falls (EN low, OUT lost, or a retained OUT with EN low). WIN starts at the actual BR_RDY edge or at an EN rise with a retained OUT; it cannot be consumed or shortened. Ceiling onset billed **7 ms** after the enable (need 6.0 ms). **U117 D = WIN̅, CLR̅ = ISL_OK**: RADAR_EN cannot arm the island during WIN, so the radar-on 3 ms waveform is excluded in normal operation by design | §2.0.5, §3.4, out §W, §D |
| **7. 2N7002 transient path** | Verified: CHAIN / driver drains see bridge (+) through the gate network, ≤ TVS clamp − 2 V_D = **≤ 76.4 V** (SMBJ48CA-class) → 2N7002 −16.4 V. **Chain / driver FETs → BSS123,215 (100 V): +23.6 V.** Q153 (≤ 5 V node) stays 2N7002. The −60 V P-FETs on bridge (+) / bulk are an open lead item | out §Q2 |
| **8. UX** | P-OC10 photodiode: **no radio-burst-correlated brightness dip > 5 %**. P-IR: **first light ≤ 3.3 s after a rail restart (2.78 s)**, ≤ 2.0 s held up (1.94 s). All rev 11 / 11a UX conditions kept | §0.2, §6, §8 |

All rev 11b numbers come from `hardware/power/va_rev11b.py` (imports `va_rev11a.py` and through it `va_rev11.py`, `va_rev10.py`, `vadp.py`, `rework.py`). The output is `hardware/power/va_rev11b.out.md`, assembled from CI run [49493032236](https://github.com/sslivins/thermostat/actions/runs/49493032236) (job `rev11b`, 12 matrix jobs, Python 3.12.8, numpy 2.1.3, numba 0.61.0) at commit 6e1d5ff. builder.mi (`hw-elec-r11b-*` containers, `--rm`) was used for quick checks. The rev 11a job is now dispatch-only (`which = rev11a`). **These are calculations, not measurements.**

- **Rulings applied:** as rev 11a, plus #8 7723398513 (line steps, sag recovery, cost, stock, scenario G, datasheet holds) and the "margin by design" ruling.
- **Earlier revisions:** rev 1 4f04e02 … rev 8 9f6acbc; rev 9 0253714; rev 10 7cf9eb7; rev 10b 749ab35; rev 11 5d70c27; rev 11a c2af17f (#8 7724937460).
- **Baseline:** branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft). Nothing in the interface contract, parts-selection, the BOM or the bench delta changes until the lead approves this plan.
- **How to read §2–§4.** §2.0 is the rev 11b circuit and **supersedes** the matching text of §2.2 (U152), §2.4–§2.5 (ISL_OK, WIN), §2.10 and §2.11 (precharge / bypass / BPF). §3.1 and §3.2 are rewritten for rev 11b. The rest of §2–§4 is rev 11a text, unchanged in substance; where a rev 11a number there differs from §1, §1 governs.

**H-VA-FAULT stays open** until the bench rows in §8 pass. P-CAP3-R, the release-blocking P-OC3 soak and the Gate 2b holds are unchanged. Datasheet unknowns are pre-freeze holds.

## 0. Answers

### 0.1 Parts review #8 7724990187

| # | Accept-when (reviewer) | Rev 11b |
|---|---|---|
| **F1 (blocker)** | Guaranteed low capture, a valid input edge, ≥ 300 ms physical OFF from the actual CT state for every DP-credited case; partial rails at EN | **CT = VDD** on both TPS3808s: the delay is internal (180–420 ms), so there is no CT state. **Capture by handshake:** TRIP̅ sets L (ns PRE̅ width); Q̅_L holds MR̅_A low until RESET_B has asserted at its pin, which needs RESET_A asserted first (MR̅_B = RESET_A). No t_w, MR̅→RESET delay or stretcher is credited. **Valid edges:** RESET_B enters a 74LVC2G14 Schmitt (no slew limit) before U157 / L; MR̅_B is the TPS3808 MR̅ input (no slew spec, driven by RESET_A open-drain into its internal pull-up). **OFF ≥ 360 ms** after MR̅_A releases (2 × t_d min). **Partial rails:** U90 is in UVLO below IN 2.35 V; at V_SYS ≥ 2.35 V every LVC part (≥ 1.65 V) and TPS3808 (≥ 1.7 V) is specified and the RESETs are asserted; below 1.65 V the 100 k pull-down holds EN ≤ 0.10 V. **Premise [verify at schematic]: U90 IN ≤ V_SYS + 0.3 V.** The rev 11a "0.772 s" claim is withdrawn |
| **F2 (blocker)** | Bound SD voltage / current, both edges, all corners; failed-open bypass detected and dark over the full load range incl. sag / slow decay; valid clock edge; keep the U151 SENSE fix | **SD voltage-safe:** Q154 MMBT5401 (V_CEO 150 V), collector → 47 k → SD (100 k to GND, D157 BAT54 to Z152): **SD ≤ 5.32 V** (+0.18 V to 5.5 V), clamp current ≤ 0.89 mA. **Dark at any load:** Q158 removes the R_PC path after the closure, so a failed-open bypass leaves the bulk unfed and it falls until SD fires; the zero-load floor (U156 dividers ≥ 27 µA) fires within ≤ 31 s, REST_DARK within ≤ 162 ms. **Temporal invariant:** at the firing crest the bulk is still above V_RA max, so PERM / BP_CMD / BP_DLYs are still high and BPF latches (+0.51 V at 17.5 VAC analytic, +2.11 V sampled). **Clock edge:** BPF_CLK = SD_HI (U164 Schmitt) ∧ BP_DLYs (U167 Schmitt) through U162a; PERM CLK = SD_OK (Schmitt-buffered stretch). Normal closure cannot clock BPF (bypass on ≤ 0.63 ms vs BP_DLY ≥ 5.9 ms). BPF clears only at Z152 POR (AC removed). U151 SENSE fix kept (≤ 5.14 V). Below 17.5 VAC the invariant is not claimed (latches at the first closure after the line returns) |
| **F3 (blocker)** | Separate D151 and score loaded precharge / closure; contain the CHAIN short and shared control faults; real sliding windows; 16 / 17 / 16.5 explicit | **D151 removed**; buck EN pull-up from BP_DLYs, and **Q162 blocks the buck VIN until BP_DLYs**, so no buck load exists before the SD-qualified closure even with EN ignored. **CHAIN split**: one shorted chain turns on one FET; the other FET still needs PERM. Sampled loaded-precharge rows (200 ms sliding true-RMS at the terminals, every supply × C / R_S corner): without Q162 **17.08 VA** first second and **5.586 VA** from 1 s (fails: hence Q162); with Q162 and BP_DLYs stuck high **5.89 VA**. **Table maximum 11.88 VA** (one R_PC shorted) vs 16 / 17 / 16.5 |
| **4** | TPS3808 ±2 %, 3 % hysteresis, I_SENSE; no typical-delay credit; re-insertion at the extremes with chatter and each surviving path; just-above recovery ≤ 16.5; no nuisance re-arm | Datasheet limits used (±2.385 % incl. divider and I_SENSE). Chatter: every assertion clears PERM and re-charges the SD_OK stretch, so every re-admission is SD-qualified. Either channel failed: the other path re-arms (table in out §RA). Just-above-threshold: **15.68 VA at 20 µs … 16.10 VA at 1 ms**; fails at 2 ms (16.63): **t_assert is a [verify] hold**, P-IR measures it. Normal 17.5 VAC bus ≥ 14.43 V vs V_RA max 13.92 V (+0.50 V) |
| **F4** | Buy margin by design or a conservative joint allowance | Trip cap lowered to 566.8 mA (design change) with the 100 µs latency billed: **4.8249 VA, +275.1 mVA** (target ≥ 250). OFF ≥ 360 ms is structural (F1). P-OC2 / P-OC5 stay release-blocking |
| **F5** | Worst actual OUT / BR_RDY and U92 timing; retained output; shortened / absent WIN | WIN supply and reset from ISL_OK (Q161, ≤ 24 µs); a retained OUT with EN low still drops ISL_OK. Onset billed 7.0 ms vs need 6.0 ms (OUT to V_T+ within the billed inrush charge ≤ 4.0 ms + U92 settle 2 ms). State D re-run at 7 ms onset (out §D): **unchanged to 5 decimals** (the worst windows do not include the onset). A shortened WIN needs a WIN-path failure (single fault) |
| **7** | Verify the clamp and the CHAIN transfer | As item 7 above: BSS123 100 V on every CHAIN / driver node. P-FET −60 V vs clamp is a lead item (§10) |
| **8** | Evidence and UX | CI [49493032236](https://github.com/sslivins/thermostat/actions/runs/49493032236) (all 12 jobs green); 3.21 s case → now **2.78 s**; P-IR R_PC pulse, P-OC4 and #10 sourcing remain open |

### 0.2 UX conditions

| # | Condition | Rev 11b |
|---|---|---|
| 1a | No "retry delayed" text; neutral `retry_wait_s` | unchanged (FW-OC-REPORT) |
| 1b | 120 s repair, conditional on P-OC4 | unchanged |
| 2a | 0.2 / 0.5 ms glitches at max BL / TX in P-OC3, 0 trips | unchanged |
| 2b | No garbage frame after a glitch (FW-PANEL-VERIFY), camera-checked | unchanged |
| 2c | Radar restart after a glitch off by rule | unchanged; also structural now (U117 D = WIN̅) |
| **Rail restart** (#8 7724966109) | ≤ **3.3 s** AC return → first light, photodiode in P-IR; first lit frame `Starting up` or live state; touches before first light discarded | **2.78 s** (U152A/B power-up ≤ 0.84 s replaces 1.417 s). P-IR row |
| Held-up first light | ≤ 2.0 s | **1.94 s** (closure 0.506 s + BP_DLY 0.044 s; was 1.79 s): **+0.06 s** |
| **C-wire, radio-burst dips** (#8 7724966109) | P-OC10 photodiode: no TX-correlated luminance dip > 5 % during a session | P-OC10 row (§8); P_CAP stays 1.28 W, **257 cd/m²** rest awake |

### 0.3 UX-visible changes from rev 11a

| Change | Effect |
|---|---|
| First light after AC return | 1.94 s held up (11a 1.79 s); 2.78 s after a rail restart (11a 3.21 s) |
| Minimum off after a trip | **≥ 0.36 s** after OC_OK rises (11a claimed 0.772 s from an unverified CT state); the 2-FF retry period (31–93 s nominal) is unchanged |
| Bypass-failed-open | goes dark **at any load**, including a dark idle screen (11a could keep running below the SD threshold) |
| Luminance | unchanged (P_CAP 1.28 W) |

## 1. Summary

| Item | Result (calculated; **rev 11d**, CI run 49548603979, where marked; else rev 11c / 11b carried) | Requirement |
|---|---|---|
| First second, intact | **9.97 VA** (33 VAC) | ≤ 16; ≤ 16.5 target |
| First second, worst single fault | **11.88 VA** (one R_PC shorted); CHAIN short, D150 / D152 open, EN ignored: 9.97 | ≤ 17; ≤ 16.5 target |
| Loaded precharge without Q162 (why Q162) | rev 11d 17.33 VA first second (rev 11b 17.08), 5.586 VA from 1 s | removed by Q162 |
| Short dips < t_rst 33.8 ms | **≤ 12.38 VA** | ≤ 16.5 |
| Sag recovery, just above V_RA | **Rev 11d 15.68 VA** (t_assert ≤ 20 µs); 16.10 at 1 ms; 16.63 at 2 ms (fails: P-IR hold) | ≤ 16.5 |
| Persistent single fault from 1 s (DP, 100 µs latency) | **Rev 11d: 4.8436 VA (+256.4 mVA)** with the Q162 0.08 Ω series term (`vadp_rs`), I_th 572.30 mA (rev 11c 4.8429; at 0.6 Ω it would be 5.0979) | ≤ 5.1; ≥ 250 mVA (brief) |
| Normal from 1 s (S3, with Q162) | **Rev 11d (Q162 0.08 Ω, R_BP 76 mΩ):** E2 3.0182 (+231.8); B10 3.1325 (+117.5); D 3.1745 (+75.5) | ≤ 3.25; ≥ 50 mVA |
| State D (7 ms onset) | **Rev 11d, with the Q162 series term:** normal (island cannot arm during WIN, by design): p 3.1717 (+78.3); boot / POR h–n ≤ 3.1717 (+78.3); island-off J–S ≤ 3.1916 (+58.4); W floor k 3.1983 (**+51.7**). Single fault (island gate failed, A–I): ≤ 3.2231 (+26.9); no-ceiling reference q / a 3.2294 (+20.6) | ≤ 3.25; ≥ 50 mVA |
| U90 EN with the hold asserted | ≤ 0.10 V vs 0.66 V (+0.56 V) | — |
| SD node | ≤ 5.32 V vs 5.5 V (+0.18 V) | ≤ 5.5 V |
| Closed-bypass drop vs V_SD min | **0.419 V** vs 0.882 V (**+0.463 V**; rev 11b 60 mΩ +0.551 V) | > 0 |
| Fail-dark race at 17.5 VAC | +0.51 V analytic; +2.11 V sampled; **rev 11d loaded trough +0.116 V** (14.040 vs 13.92 V); **one attempt structural (Fix A + U170)**, residual below 17.25 VAC ≤ 8.35 VA | > 0 |
| Minimum off after the MR̅_A release | **≥ 360 ms** | ≥ 300 ms (DP horizon) |
| Closure after AC is first seen | ≤ 0.506 s | — |
| First light | 1.94 s held up; 2.78 s rail restart | ≤ 2.0 s; ≤ 3.3 s |
| Trip current | **Rev 11c: 551.4 / 560.2 / 569.1 mA** (R97 14.9 k / R98 12.1 k, PCSR 0.1 % shunt, REF3425) | max ≤ 600 mA |
| Nuisance headroom (τ min, widened trip min 549.7 mA) | **Rev 11c: +5.03 %** over the design worst S1 523.3 mA (radar gated off the enable inrush) | ≥ +5 % over S1 (ruling #8 7731256059); P-OC3 |
| Luminance rest awake | 257 cd/m² | ≥ 250 |
| CHAIN / driver V_DS at a TVS clamp | BSS123 +23.6 V | ≥ 0 |
| P-FET V_DS at a TVS clamp (Q150a / b, Q158, Q162) | **Rev 11c −100 V: +23.6 V** (rev 11b −60 V: −16.4 V) | ≥ +20 V (ruling) |
| Cost Δ per unit (qty 1 / 10 / 100) | **Rev 11d +188.75 / +52.01 / +33.35 USD** (vs rev 11c +17.39 / +4.74 / +3.12; vs rev 8 +126.06 / +39.40 / +26.40). Rev 11c +171.37 / +47.27 / +30.23 USD (qty 2 +85.68); vs rev 11a **+17.16 / +3.56 / +2.43**; vs rev 8 **+108.68 / +34.67 / +23.28**; vs rev 11b +6.03 / +1.69 / +1.23 | — |
| Unique external parts | 90 → **122** rev 11d (rev 11c 119, rev 8 105); added parts 81 (rev 11c 75) | — |

## 2. Circuit

### 2.0 Rev 11b circuit (supersedes the matching parts of §2.2, §2.4, §2.5, §2.10, §2.11)

#### 2.0.1 Hold-off (U152A / U152B, latch L, U157)

```
U153 LVC1G11 (V_SYS):  MR̅_A = OC_OK ∧ TRIP̅ ∧ Q̅_L
U152A TPS3808G01DBVR: VDD = V_SYS, SENSE = V_SYS divider, CT = VDD, MR̅ = MR̅_A, RESET (OD, 100 k) = RESET_A
U152B TPS3808G01DBVR: VDD = V_SYS, SENSE = V_SYS divider, CT = VDD, MR̅ = RESET_A, RESET (OD, 100 k) = RESET_B
U166 74LVC2G14 (two inverters in series): HOLD_OK = RESET_B, Schmitt-buffered
U168 SN74LVC1G74 (L): PRE̅ = TRIP̅, CLR̅ = HOLD_OK, D = CLK = GND → Q̅_L
U157 SN74LVC1G11: U90 EN = BRANCH_ON′ ∧ HOLD_OK ∧ Q̅_L (100 k EN pull-down)
```

Removed: U152 TPS389001, its CT capacitors (2 × 470 nF), the MR̅ stretcher (BAT54 / 100 k / 100 pF), U157 LVC1G08 (now LVC1G11). Pin levels, cases E5–E18 and single faults: out §H. A stuck-released U152A / U152B or a stuck L fails dark or latent (P-OC8).

#### 2.0.2 Fail-dark (Q158, Q154 SD, BPF)

```
Q158 DMP10H400SE-13 (rev 11c): S = bridge (+), D → R_PC → bulk; G–S 100 k ‖ Z153 MMBZ5242B; G → 47 k → Q160 BSS123 (gate = U169 PERM̅ ∧ BPF̅, rev 11d Fix A)
Q154 MMBT5401: E = bridge (+), B → 10 k → bulk, B–E 10 k ‖ D159 BAT54; C → 47 k → SD (100 k to GND, D157 BAT54 to Z152)
Z152 rail: BZX84C4V7 (line-fed via BAV70 / 22 k) powers U151, U161, U162, U164, U167 and the RESET151 pull-up
U164 SN74LVC14A: SD → SD_HI; SD_HI / CLR_ALL → D160 / D161 → 220 k ‖ 100 nF → SD_OK (stretch 13.6–51.8 ms)
U161a PERM: CLK = SD_OK, D = 1, CLR̅ = wired-AND (VRA_A, D154 VRA_B, D155 BP_OK, D156 BPF̅)
U162b BP_CMD = BP_OK ∧ PERM → 22 k ‖ D158 → 1 µF → U167 → BP_DLYs (5.9–44.4 ms rise, ≤ 1 µs fall)
U162a BPF_CLK = SD_HI ∧ BP_DLYs → U161b BPF (CLR̅ = Z152 POR only) → Q153 (LMR38020 EN), D156 (PERM clear)
```

V_SD = 2 V_EB = 0.882–1.836 V across the bypass. Z151 BZX84C5V1 and its 47 k bulk feed are removed (U151 moved to the line-fed Z152 rail so the bulk leak is bounded: SD clears ≤ 454 ms at 33 VAC). Stress and race: out §SD.

#### 2.0.3 First second (CHAIN split, buck VIN switch Q162)

```
CHAIN_A: Q151 BSS123 (BP_OK) in series with Q156 BSS123 (PERM) → 47 k → Q150a gate
CHAIN_B: Q157 BSS123 (VRA_B) in series with Q159 BSS123 (PERM) → 47 k → Q150b gate
Q162 SQD40P10-40L_GE3 (rev 11d): S = bulk, D = LMR38020 VIN; G–S 100 k ‖ Z154 MMBZ5242B; G → 47 k → Q163 BSS123 (gate = BP_DLYs); OV clamp Z160 / Q165 / Q164 (§R11d.1)
LMR38020 EN: 100 k pull-up from BP_DLYs; holds D150 (BP_OK), D152 (VRA_B), Q153 (BPF). D151 removed
```

Q162 adds ≤ 0.08 Ω (rev 11d SQD40P10-40L, billed hot) in the buck input, carried in S3, the DP and State D (§R11d.3). Single-fault table: out §F and §3.3 below.

#### 2.0.4 Re-arm (U156a / U156b)

TPS3808G01 on two separate 1 M / 30.9 k 0.1 % dividers from the bulk, CT open (t_d 12–28 ms). V_RA falling 13.28–13.92 V, rising ≤ 14.34 V. U156a drives PERM CLR̅ directly; U156b drives Q157 (CHAIN_B), D154 (PERM CLR̅) and D152 (buck EN). VRA_DLY is removed: PERM re-sets only on a fresh SD_OK edge.

#### 2.0.5 ISL_OK, WIN and the radar gate

```
U158 LVC1G08: ISL_OK = U90_EN ∧ BR_RDY  (BR_RDY = U90 OUT through two U159 SN74LVC14A Schmitt inverters)
U138 TLV1821, supply = ISL_OK; R101 2.00 M / C99 470 nF from ISL_OK; WIN_OD 100 k to ISL_OK
Q161 DMG1012T: C99 → 10 Ω → GND, gate = ISL_OK̅
U117 LVC1G74: CLK = RADAR_EN, D = WIN̅, CLR̅ = ISL_OK
```

U154 LVC1G17 is removed (its role moves to U159).

### 2.10b Added / removed vs rev 11a

- **Added:** U152A / U152B TPS3808G01 (existing line +2, U152 TPS389001 removed), U166 / U167 74LVC2G14, U168 LVC1G74, U159 / U164 SN74LVC14A, Q158 / Q162 SI2309CDS, Q160 / Q163 BSS123 (+ Q151 / Q156 / Q157 / Q159 to BSS123), Z154 BZX84C12, D157–D161 BAT54, Q161 DMG1012T, Z152 → BZX84C4V7LT1G, Q154 → MMBT5401, passives.
- **Removed:** U152 TPS389001, its CT caps, the MR̅152 stretcher, D151, Z151 and its 47 k feed, U154, U163 (BPF clock now in U162a), VRA_DLY RC.

### 2.1 Sense and trip (T2), dedicated reference (pins fixed, envelope widened)

```
LMR38020 out ──R96 20 mΩ 0.5 %── VBUCK ──┬── U90 TPS2553 (display / backlight branch)
                                          ├── radar island (U117-switched; downstream of R96, sensed)
                                          └── rest (MCU, Wi-Fi, sensors)
U118 INA190A3IDCKR (SC-70-6, G 100): IN+ = R96 supply side, IN− = R96 load side (Kelvin), REF = GND, VS = V_SYS + 100 nF, GND
U118 OUT ──R_F 302 k 0.1 %──┬── U119 TLV1821 IN−
                             C96 100 nF C0G 1 % (GCM31C5C1H104FA16L)
U142 REF3425IDBVR (rev 11c; IN = EN = V_SYS, 1 µF in / 1 µF out) 2.500 V ──R97 14.9 k──┬──R98 12.1 k── GND   (0.1 %; 100 nF on the midpoint)
                                                                     └── U119 IN+  (V_TH 1.1632 V)
U119 OUT (open drain, 10 k to V_SYS) = TRIP̅
```

- Error budget as rev 10 (R96 ±0.9875 %, gain ±0.3555 %, R_F ±0.2625 %, C96 ±1.195 %, REF3125 ±0.349 %, TLV1821 V_OS 4 mV and I_B·R), **plus the rev 11 widening** (`va_rev11.py` DI_T2X, finding 4):

  | Term | Rev 10 | Rev 11 | Effect on I_th |
  |---|---|---|---|
  | INA190 V_OS RTI | 37.2 µV (15 µV row at V_S 1.8 V + drift + PSRR + CMRR + REF) | **60 µV** all-in at V_S 3.20–3.45 V [verify SBOS863D §6.5] | ±1.14 mA |
  | Divider ratio | ±0.2 % | **±0.244 %** = (1 − k)(2 × 0.1 % + 2 × 25 ppm/K × 65 K), worst opposite drift | ±0.26 mA |
  | Set-chain delay | none (t_pd ≤ 1 µs assumed) | **20 µs** billed (TLV1821 t_pd is typical only) × the largest DP slope ≈ 15 A/s | +0.3 mA |
  | REF3125 load | not stated | 12.5 µA divider + I_B; load regulation in the ±0.349 % [verify] | — |

  **Rev 11c / 11d trip 551.4 / 560.2 / 569.1 mA** (min / nom / max; R96 PCSR2512BR020M6 0.1 %, U142 REF3425, R97 14.9 k / R98 12.1 k; widened min 549.7 mA; I_th billed 572.30 mA). The rev 11 / 11a figures (565.0 / 581.6 / 598.5 mA, R97 107 k / R98 93.1 k) and the rev 11b 115 k / 90.9 k divider are withdrawn.
- **Start / reset.** At power-up U118 OUT and C96 start at 0 and U142 reaches 2.5 V within ~0.1 ms [verify SBOS…], before U90 can be enabled (SUP_OK presets SHED; U152 holds HOLD_OK low, and so U157 holds U90 EN low, for ≥ 0.36 s after V_SYS valid: U152A / U152B, 2 × t_d min, §2.0.1). No start-up state can enable the branch with the trip chain not yet live.
- Common-reference fix (dedicated U142) and net placement unchanged from rev 10: the island and the rest are downstream of R96 and inside the DP billing.

### 2.2 OC latch, 2-FF retry, U152 minimum off-time and the U157 EN gate (finding 1)

```
U137 TPL5111DDCR (R_EXT 16.9 k 0.1 %, DONE = GND, free-running) ── DRV ── U139 LVC1G17 ── RETRY_CLK ──┬── U140 CLK ┬── U124 CLK
U140 LVC1G74: PRE̅ = TRIP̅, CLR̅ = SUP_OK, D = GND, Q_B ──330 Ω + 22 pF── U124 D
U124 LVC1G74: PRE̅ = TRIP̅, CLR̅ = SUP_OK, D = Q_B,  Q̅ = OC_OK
U153 LVC1G08: MR_RAW = OC_OK ∧ TRIP̅ ──┬── D153 BAT54 (cathode at U153) ──┬── MR̅152      (fall: ≤ U153 t_pd; rise: 100 k × 100 pF)
                                                                         └── 100 k to V_SYS, 100 pF to GND
U152 TPS389001DSER: VDD = V_SYS, SENSE = V_SYS divider (above V_IT when V_SYS is valid), MR̅ = MR̅152,
                    CT = 2 × 470 nF C0G in parallel (0.94 µF), RESET (open drain, 100 k to V_SYS) = HOLD_OK
U121 LVC1G11: BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ TRIP̅
U157 LVC1G08 (VCC = V_SYS): U90 EN = BRANCH_ON′ ∧ HOLD_OK ── U90 EN pin ── 100 k to GND
```

- **EN is one push-pull output (finding 1).** U157 drives the U90 EN pin directly; there is no resistor divider between U121 and U152. With HOLD_OK low (U152 asserted), U157 output ≤ V_OL 0.10 V at the ≤ 1 µA EN load [verify SCES… V_OL at 100 µA]; TPS2553 V_IL 0.66 V (SLVS841G §6.5): **+0.56 V**. HOLD_OK into U157: ≤ 0.25 V (TPS389001 V_OL at 100 k pull-up) vs LVC V_IL 0.7 V: +0.45 V. **V_SYS below 1.65 V** (U157 not specified, U152 below V_POR, RESET undefined): U157 I_off keeps its output high-impedance and the 100 k pull-down holds EN ≤ 0.10 V (EN leakage × 100 k); TPS2553 is also in UVLO there. Out §A.
- **Set.** TRIP̅ low presets both FFs (OC_OK = 0) and drops U121 → U157 → EN in ns. MR_RAW falls in ≤ t_pd, so MR̅152 falls with it (D153 conducts).
- **Pulse capture.** MR̅152 rises through 100 k × 100 pF from the D153 drop: any MR_RAW low pulse becomes ≥ **12 µs** at MR̅152 (to the LVC/TPS389001 V_IH), against t_MRW 1 µs (SBVS339A §7.5, listed as a required pulse width). A TRIP̅ pulse long enough to preset the LVC1G74s (t_w a few ns) therefore always meets t_MRW at U152.
- **Clear.** Two RETRY_CLK rises after TRIP̅ releases clear U124 (as rev 10). OC_OK = 1 releases MR̅152; **U152 then holds HOLD_OK low for t_D = 0.36–0.84 s** (I_CT 0.90–1.35 µA, V_CT 1.17–1.29 V; C_CT 0.94 µF C0G 5 % + 30 ppm/K × 65 K), CT starting discharged. CT discharge while MR̅ is low: for the 12 µs minimum pulse, the CT discharge completeness is a **[verify SBVS339A]** pre-freeze hold (P-OC8 E17). Where it is not complete, the off-time is shorter than 0.36 s only for that minimum-width pulse; a real trip holds TRIP̅ low for the filter decay (tens of ms).
- **No firmware path** reaches CLK, PRE̅, CLR̅, D, MR̅152, CT, HOLD_OK or U157.

**Times (finding 1).** t_set = TRIP̅ fall; t_rel = TRIP̅ release; t_ok = OC_OK rise; t_en = U90 EN rise.

| Interval | Bound | Source |
|---|---|---|
| t_set → U90 EN low | ≤ U121 + U157 t_pd (ns) [verify SCES…] | datasheet |
| U90 EN low → output off | TPS2553 t_off [verify SLVS841G] | not credited: the DP bills I_OS max + T_D 3 ms after the set |
| t_rel → t_ok | 1–2 DRV periods; up to 3 if the release meets an edge (E4); **no production limit** (TPL5111 accuracy typical) | bench P-OC4 |
| t_ok → t_en | **0.36–0.84 s** (U152 via U157; EN dominant) | datasheet limits |
| **t_rel → t_en, earliest** | **≥ 0.36 s** under any TPL5111 / FF behaviour | U152 + U157 |
| t_set → t_en, healthy | t_rel − t_set + (1…3) × 30.55 s + (0.77…1.42) s ≈ **31–93 s, nominal only** | P-OC4 measures the spread |

### 2.3 Edge cases

| # | Case | What happens | Outcome |
|---|---|---|---|
| E1 | Set, TRIP̅ releases between edges | edge 1 arms (U140 ← 0, U124 stays set), edge 2 clears, then U152 t_D | off = t_rel + (1–2) t_IP + t_D |
| E2 | TRIP̅ held across edges | presets dominate | clear needs two edges after the release |
| E3 | Set coincident with an edge | preset wins at or after the edge | as E1 / E2 |
| E4 | PRE̅ release at an edge (recovery violated) | U124 resolves to 1 (D = old Q_B = 1); U140 to 0 or 1 | up to one extra period (≤ 3 periods from the set); metastability resolves ≪ 1 period. Policy split covers it (§6) |
| E5 | SUP_OK low with TRIP̅ low | Q = Q̅ = H on both FFs; SHED preset by SUP_OK; U152 MR̅ low (TRIP̅) | release order TRIP̅ last → set; SUP_OK last → clear. **Either way U152 holds U90 ≥ 0.36 s after MR̅152 rises**, and SHED holds it until firmware clears it |
| E6 | SUP_OK stuck low | FFs clear, SHED held | dark, reported (`supply_path`) |
| E7 | DRV stuck / TPL5111 dead | no edges | no retry; `retry_wait_s` counts (no text); "retry timer fault" repair at T_RF (120 s, conditional on P-OC4) |
| E8 | Fast clock (R_EXT fault, runts) | retries every edge pair | off still ≥ 0.36 s (U152); with a branch fault this is a double fault, but the DP holds anyway because OFF ≥ 0.36 s > 300 ms |
| E9 | U140 Q_B stuck 0 | U124 clears on the first edge | as E8; "sync fault" diagnostic |
| E10 | U124 stuck OC_OK = 1 | U121 TRIP̅ input and U153 act per TRIP̅ pulse | off ≥ 0.36 s after each TRIP̅ release (U152): DP holds (single fault) |
| E11 | U124 stuck OC_OK = 0 / U121 stuck low / U152 RESET stuck low | branch off | dark, reported (`min_off_stuck` when OC_OK = 1 ∧ BRANCH_ON = 1 ∧ EN_LOST = 1 on every poll > 3 s) |
| E12 | Clock skew U140 / U124 | one net, short star | layout check (P-OC8) |
| E13 | MCU reset / hang | no firmware path | none |
| E14 | Pin-quiet | latch structural; GPIO23 BL_EN still pin-quiet | P-OC8 |
| **E15** | Partial V_SYS ramp (brown-in / brown-out) | Below V_POR RESET is undefined; U157 is unpowered (I_off) and the **100 k pull-down holds EN ≤ 0.10 V**; above V_POR TPS389001 holds RESET low while SENSE < V_IT [verify V_POR]; SUP_OK presets SHED | U90 EN low through any partial rail; first enable ≥ 0.36 s after V_SYS valid |
| **E16** | U152 stuck released (RESET high) | OC path still drops U90 through U121 → U157; off-time then rests on the FFs (≥ 1 DRV period) | single fault; DP's OFF horizon then rests on the 2-FF chain (TPL5111 period ≫ 0.3 s at any credible R_EXT); latent → P-OC8 |
| **E17** | Minimum-width TRIP̅ pulse | stretched to ≥ 12 µs at MR̅152 (≥ t_MRW); CT discharge completeness on that pulse is [verify] | off-time ≥ 0.36 s if CT discharges in 12 µs, else shorter for this pulse only; P-OC8 measures |
| **E18** | U157 stuck high | EN high regardless of BRANCH_ON′ / HOLD_OK | **latent, no VA effect alone** (the branch is healthy); with a branch fault it is a double fault. Detected: OC_OK = 0 with EN_LOST = 0 on the next poll → `display_fault` cause `en_gate`; P-OC8 |
| **E19** | U157 stuck low / EN pull-down shorted | branch off | dark, `min_off_stuck` |

### 2.4 Radar island, ISL_OK and U117 (finding 6)

```
U159 74LVC2G14GW (VCC = V_SYS): U90 OUT ──1 k── inverter A ── inverter B ── BR_RDY   (Schmitt; branch actually powered)
U158 LVC1G08: ISL_OK = U90_EN ∧ BR_RDY        (U90_EN = the U90 EN pin node, after U157)
U117 LVC1G74 (island latch): CLK = RADAR_EN (firmware), D = 1, CLR̅ = ISL_OK; Q = island switch enable
```

- **Every U90-off path clears U117.** BRANCH_ON (SHED, RUN_ON_AC), OC_OK, TRIP̅ and U152 all act through U157, so they drop U90_EN; U90's own current limit, thermal shutdown or a VBUCK sag drop the output and BR_RDY. Either input of U158 clears U117, and the island is off until firmware gives a fresh RADAR_EN edge after the confirmation (FW-RADAR-S3).
- **Minimum widths.** An EN-low pulse shorter than the LVC1G74 CLR̅ minimum width (a few ns at 3.3 V [verify SCES…]) cannot turn U90 off (t_off ≫ 100 ns [verify]); so no U90 interruption leaves the island latched on. An output droop that stays above the U159 V_T− max with EN high is a U90-internal event (a fault), scored in the single-fault envelope.
- **Hence** an island-on gap needs U117 or U158 (or U159) to fail: single fault. Scored rows (rev 11 §3.4 A–M): 3 ms **3.22289 VA**, 10 ms 3.22011 VA: ≤ 5.1 (and also ≤ 3.25).
- **Re-arm.** Only a fresh RADAR_EN edge powers the island, after the confirmation. A restart after ISL_OK fell (glitch, shed, trip) is **off by rule** (not counted toward RADAR_FAULT; UX 2c and the rev 9 nit).
- **WIN and the island share BR_RDY**, so the radar can never be on during a branch inrush that the model bills with the island off.

### 2.5 WIN and the companion frame interlock (finding 5)

```
U138 TLV1821 (open drain, 100 k to BR_RDY) = WIN_OD; IN+ = 0.635 × BR_RDY; IN− = C99 470 nF C0G via R101 2.00 M from BR_RDY; D22 + 1 k discharge to BR_RDY
U154 SN74LVC1G17 (VCC = V_SYS): WIN = buffered WIN_OD → Q98 gate (direct), U123, 100 k → companion FT input (STM32L431)
```

- **WIN starts at actual admission (finding 5).** The RC and the comparator are supplied from **BR_RDY** (an LVC push-pull output, high only when the U90 output is up), not from BRANCH_ON′. A retry's U152 hold (0.36–0.84 s) is spent with BR_RDY low, so WIN is not consumed before the branch is powered. The model's overlay (WIN from the actual U90 enable, ceiling onset billed **7 ms**; need 6.0 ms, out §W) matches the circuit.
- **W = 796 / 947 / 1006 ms** from the BR_RDY rise (as rev 10; BR_RDY high level ≥ 3.1 V at V_SYS 3.2 V and µA load [verify]). After a short BR_RDY low, C99 is not fully discharged: 0.2 ms → 0; 0.5 ms → 347 ms; 1 ms → 656; 3 ms → 792; ≥ 5 ms → 794.
- **Frame interlock (FW-RADAR-WIN rev 11, companion; unchanged):**
  1. WIN goes to an EXTI-capable FT pin. Before each frame start the companion samples WIN twice, ≥ 2 µs apart. Either sample = 1 → defer.
  2. A deferred frame starts on the WIN falling EXTI, or at the 1.3 s stuck-WIN timeout (then FW-CEIL-LOG).
  3. Every start ≥ the last **actual** start + 1 frame period; later frames are pushed, never pulled in.
  4. A running frame completes (≤ 8.02 ms); the model bills a frame that started up to 8 ms before the enable.
  5. **Abort:** if BR_RDY falls during WIN, WIN falls; the held frame starts then, with the branch off and the island off (ISL_OK).
- With ISL_OK, a radar frame needs the island, which needs BR_RDY and a post-confirmation RADAR_EN. The frame-start race (a frame starting just before WIN) and the 1.3 s timeout are bench rows (RAD-VA9, P-OC7).
- **Levels.** U154 output V_OH ≥ 2.9 V at V_SYS 3.2 V and ≤ 0.1 mA load [verify SCES…]. Into the 1.8 V companion pin the 100 k limits current to ≤ 34.5 µA [verify DS11453 FT].

### 2.6 Ceiling step network (finding 6)

- **Q98 DMG1012T-7** (Diodes, SOT-523, V_GS(th) ≤ 1.0 V, R_DS(on) ≤ 0.75 Ω at V_GS 1.8 V [verify DS31783]; billed 1.0 Ω), gate driven by U154 (≥ 2.9 V, so ≥ 1.6× the 1.8 V rating point). Switches **R_C 8.06 k 1 % 100 ppm/K** from the U92 set-point tap to GND.
- **U92 divider** stays the assumed REF3125 × 1 k / (2.37 k + 1 k), Thevenin 703 Ω [E: fixed at schematic; R_C scales with it]. P_CAP set point moves to **1.28 W** (one divider resistor value at apply).
- **Step 101.1 / 102.7 / 104.4 mW** (R_C ±1.65 %, divider ±0.1 %, R_DS 0–1.0 Ω).
- **Onset.** U138 t_pd + U154 + gate charge are µs; U92 loop settle is [verify]. **Every state-D run bills the ceiling only from t_en + 7 ms** (rev 11b R10ONSET; need 6.0 ms, out §W), with full I_OS inrush in the first 3 ms. P-OC10 measures the onset and fails if > 6 ms.
- **Width.** W as §2.5. **Short-gap exception (for UX):** after a BR_RDY low < 0.5 ms (a supply glitch; a retry cannot cause it, WIN now runs from BR_RDY), W < 347 ms; ≤ 0.2 ms gives W = 0 (no ceiling, no hold). Rows A / J score W = 0 with no ceiling and no hold: **≥ +75.5 mVA**. A gap that short is a supply glitch with the island off (§2.4), not a firmware enable.
- **Reset:** WIN falls at the end of W or when BRANCH_ON′ falls; Q98 off; set point back to P_CAP.
- **WIN stuck high:** ceiling stays (safe), logged. **WIN stuck low:** no ceiling and no hold (single fault, 5.1 VA; q / a rows).

### 2.7 BL_HOLD, the confirmation epoch and EN_LOST (finding 7)

```
U160 LVC1G74 (VCC = V_SYS): PRE̅ = ISL_OK, D = GND, CLK = STAT_LD (rising edge, after the U123 parallel load) ; Q = EN_LOST → U123 bit 7
```

- U131 BL_HOLD hardware unchanged (PRE̅ = OC_OK, CLK = BL_EN, D = GND; a retry never lights the LED without a fresh BL_EN rise).
- **EN_LOST (finding 7).** Any U90 EN low or U90 output loss (ISL_OK low) for ≥ the LVC1G74 PRE̅ minimum width presets EN_LOST = 1, and it stays 1 until the poll that reads it: STAT_LD loads U123 (PL̅ low), and its rising edge clocks D = 0 into U160. If ISL_OK is still low at that edge, PRE̅ dominates and EN_LOST stays 1. So **every disable between polls is reported at the next poll**, however short; a pulse shorter than the PRE̅ width cannot turn U90 off (§2.4).
- **Epoch (FW-BL-HOLD rev 11a).** The confirmation starts at the first 20 ms poll that reads EN_LOST = 0 ∧ OC_OK = 1 ∧ SHED = 0, and completes after **65 consecutive such polls (1.3 s)**. Any poll with EN_LOST = 1, OC_OK = 0 or SHED = 1 restarts it with BL_EN low (fail-dark). An MCU reset restarts it from scratch (BL_EN low in reset; BL_HOLD keeps a retried LED dark).
- **Where it applies:** after a trip, after an AC return (bypass closure), at boot. After a low-line shed with RUN_ON_AC = 1 throughout, the relight follows DU8 (§2.8; no trip, BL_HOLD not set).
- **Lit panel and a glitch (UX 2b).** EN_LOST = 1 with the backlight lit and OC_OK = 1 (supply glitch, no trip): FW-PANEL-VERIFY reads the panel status; on a failed read or a reset flag the backlight goes dark, the panel is re-initialised and redrawn, then lit. P-OC3 checks it by camera.
- **Relight-retrip rules a–e** (UX, rev 10b) unchanged; P-OC11 asserts them.

### 2.8 S2a: store-gated backlight (finding 8)

- **U94 EN = BL_EN_out ∧ RUN_ON_AC ∧ STORE_OK** (hardware), V_RES 1.06 V, 20 mV hysteresis [E].
- **Hang at any brightness.** The legal brightest state from the store is LED_MAX 140 mA: 1.147 W driver input, ÷ η 0.80 ≈ 1.43 W from the store, × WDO 1.84 s = **2.64 J**. That debit stops at the STORE_OK fall in hardware (≤ 10 µs), so **no hang draws below V_RES**, at any brightness. The 40 cd/m² hang term is **0.1976 J** (107.4 mW × 1.84 s; rev 10 quoted 0.2223 J at 45 cd/m²) and is informational only.
- **No-blank above V_RES** holds **while STORE_OK = 1**: the backlight runs from the store through a low-line shed (boost EN has no SHED term; a shed does not set BL_HOLD). A shed long enough to take the store to V_RES blanks at the crossing; FW-S2A-RATE pre-dims. Store-side debit at the DU1 level: 0.107 W; at LED_MAX 1.43 W.
- **AC loss.** U94 EN has RUN_ON_AC, so the backlight is dark through any loss; after a return the relight is the §2.7 confirmation path (≤ 1.97 s held up, ≤ 2.81 s after a rail restart, §2.11; rev 11f).
- **Below V_RES (line only).** DU8 low-line shed: blank = BRANCH_ON′ low time + U90 turn-on ≤ **816 ms** (DU8 basis). The relight at min(40 cd/m², night cap) is allowed during WIN: line-only minimum at the ceiling is 117 cd/m² ≥ 40, and state D bills the branch at P_CAP − step through W whatever draws it. No 1.3 s confirmation (no trip). This reconciles the 816 ms with rev 10's WIN text.

### 2.9 Status byte (U123)

Bits: OC_OK, WIN, BL_HOLD, STORE_OK, TRIP̅, Q_B, **BP_CMD** (bit 6: bypass commanded = BP_OK ∧ PERM; was BP_OK), **EN_LOST** (bit 7: U160 sticky; was U90_EN). STAT_LD reads, then clears EN_LOST. BP_CMD and the Z152-rail signals enter the 3.3 V HC165 through 10 k (input clamp current ≤ 0.18 mA [verify SCLS…]; or a 2N7002 inverter if the clamp is not allowed at schematic).

### 2.10 Removed / added vs rev 11

| Removed | Was for |
|---|---|
| U150 TPS26600PWPR, R_ILIM 33.2 k, UVLO / OVP dividers | active precharge limit (accuracy at 33.2 k and SOA not guaranteed: finding 3) |
| Q152 BSS123 + 100 k / 100 nF | U150 off after closure |
| Q151 BSS123 → 2N7002,215 | stock (LCSC 0) |
| 10 k + 10 k EN divider (U121 / U152) | replaced by U157 (finding 1) |

Added: R150 / R151 (R_PC), Q150b, Z150b, Q153 / Q154 / Q156 / Q157, U156a / U156b TPS3808G01, U157 / U158 / U163 LVC1G08, U159 / U164 74LVC2G14, U160 LVC1G74, U161 SN74LVC74A, U162 SN74LVC2G08, Z152 + D26, D151–D155 BAT54, C150 68 nF C0G (C_PK), crest divider 32.4 k (was 38.3 k), passives (MISC37).

### 2.11 Precharge, bypass, re-arm and fail-dark latch (rev 11d; replaces the rev 11a text)

The rev 11a circuit text (MMBT3906 ×4 sensor, VRA_DLY, U163, D151, Z151, SUD50P06-15, closure 0.401 s, first light 1.79 / 3.21 s) is withdrawn. Current circuit = rev 11b §2.0.2–§2.0.4 with the rev 11c parts and the rev 11d changes (§R11d):

```
bridge (+) ─┬─ Q158 DMP10H400SE-13 ── R_PC 2 × 22 Ω 2512 ──────────────┬── bulk (C_BULK EEVFK2A331M 330 µF 100 V)
            └─ Q150a ── Q150b SUM90P10-19L-E3 (back-to-back, G–S 100 k ‖ MMBZ5242B) ┘
Q160 BSS123 gate = U169 (PERM̅ ∧ BPF̅): Q158 on only while PERM and BPF are both clear            [rev 11d Fix A]
CHAIN_A = Q151 (BP_OK) · Q156 (PERM) → 47 k → Q150a;   CHAIN_B = Q157 (VRA_B) · Q159 (PERM) → 47 k → Q150b
Q154 MMBT5401 across the bypass → SD (V_SD 0.882–1.836 V) → U164 Schmitt → SD_HI; stretch 220 k ‖ 100 nF → SD_OK (13.6–51.8 ms)
U161a PERM: CLK = SD_OK, D = 1, CLR̅ = VRA_A ∧ VRA_B (D154) ∧ BP_OK (D155) ∧ BPF̅ (D156)
U162b BP_CMD = BP_OK ∧ PERM (U123 bit 6) → 22 k ‖ D158 → 1 µF → U167 → BP_DLYs (rise 5.9–44.4 ms, fall ≤ 1 µs)
U162a BPF_CLK = SD_HI ∧ BP_DLYs → U161b BPF: CLR̅ = Z152 POR only, PRE̅ = U170 Q̅ → Q153 (buck EN), D156, U169
U170 LVC1G74 abort latch: D = D_OK̅ (BP_DLYs high < T_ok 26.8–201.7 ms), CLK = BP_DLYs falling → presets BPF       [rev 11d]
Q162 SQD40P10-40L_GE3: bulk → LMR38020 VIN, gate from BP_DLYs (Q163); OV clamp Z160 / Q165 / Q164: VIN ≤ 55.94 V   [rev 11d]
LMR38020 EN: 100 k pull-up from BP_DLYs; held low by D150 (BP_OK), D152 (VRA_B), Q153 (BPF)
U156a / U156b TPS3808G01, separate 1 M / 30.9 k 0.1 % bulk dividers: V_RA fall 13.28–13.92 V, rise ≤ 14.34 V, t_d 12–28 ms
U151 TPS389001 crest detector on the Z152 rail: BP_OK after T_bp 0.193–0.354 s; loss → BP_OK low ≤ t_rst 33.8 ms
Z152 rail: AC terminals → BAV70 → 22 k → BZX84C4V7 (line-fed); its POR clears PERM, BPF and U170 once per AC application
```

**Sequence (power-up, or AC return after > t_rst; out §R).**
1. AC appears; the Z152 POR holds PERM, BPF and U170 clear. Q158 is on (PERM clear, BPF clear), so the bulk charges through R_PC. The bypass is open and Q162 / the buck EN are held (BP_DLYs low).
2. U151 releases BP_OK at T_bp; U156a / b release VRA_A / VRA_B when the bulk passes V_RA.
3. PERM sets only on an SD_OK edge: the bypass gap has stayed below V_SD for the stretch. Q158 turns off; CHAIN_A / CHAIN_B close the bypass (≤ 1.05 ms).
4. BP_DLYs rises 5.9–44.4 ms after BP_CMD: Q162 conducts and the buck starts. **Closure ≤ 0.506 s, buck enabled ≤ 0.550 s** after AC is first seen (33 VAC slow corner).
5. Normal operation: closed-bypass drop ≤ 0.419 V < V_SD min 0.882 V (+0.463 V), so SD stays low.

**Loss / sag / re-arm.** Any path that opens the bypass (BP_OK, VRA_A, VRA_B, BPF) clears PERM, which drops BP_CMD and BP_DLYs in ≤ 1 µs. Re-admission is SD-qualified, ≤ 124 ms after V_RA rising (out §RA). Just-above-threshold recovery: 15.68 VA at t_assert 20 µs, 16.10 VA at 1 ms (fails at 2 ms: **t_assert [verify], P-IR**). 17.5 VAC loaded bus ≥ 14.46 V vs V_RA fall max 13.92 V (+0.54 V): no nuisance re-arm.

**Fail-dark.** §R11d.2: one attempt, then dark until AC is removed; structurally held by Fix A.

**Diagnostics (rev 11d; the rev 11a "on store with BP_CMD = 1" row is withdrawn: with BPF latched the firmware is not running until the bulk falls below the PF trip, §R11d.7).**

| Firmware sees | Cause | Action |
|---|---|---|
| RUN_ON_AC = 1 ∧ BP_CMD = 0 for > 2 s after boot | `supply_path` (not commanded: detector, PERM or re-arm stuck) | `display_fault` + repair (text below) |
| After a cold boot on the cell: AC_OK = 1 ∧ PFB_OK = 1 ∧ RUN_ON_AC = 0 ∧ BP_CMD = 0 | `supply_path` (bus unfed with AC present: BPF latched, or internal cutoff TCO1 / F1) | raise the repair at once while on the cell (§R11d.7 phase 2; not guaranteed) |
| BP_CMD = 1 when RUN_ON_AC rises | "limiter bypass fault" | `display_fault` |

**`supply_path` repair text (UX condition 2):** "Turn the thermostat's power off for at least 10 s, or lift it off the wall plate for at least 10 s." **Sun Peaks** (one transformer feeds five units): body-off-plate only — "Lift the thermostat off the wall plate for at least 10 s." If the fault returns after that, the text adds "If this happens again, the thermostat needs service."

**First light after an AC return (UX condition 1; rev 11f figures, out §R and §R11f.6).**

| Case | Sum | Result |
|---|---|---|
| V_SYS held up by the store | SAG release ≤ 0.0084 + closure ≤ 0.523 + BP_DLY 0.044 + SHED clear poll 0.020 + EN_LOST-clear poll 0.020 + epoch 1.30 + BL_EN / frame 0.050 | **1.97 s** (≤ 2.0 s; rev 11e 1.94) |
| V_SYS restarted (store empty) | 0.0084 + 0.567 + buck soft start 0.020 + U152A / U152B power-up 0.840 + 0.020 + 1.30 + 0.050 | **2.81 s** (≤ 3.3 s; rev 11e 2.78) |

**Single-fault table (P-IR / P-ATT insert each).** First-second VA from out §F (worst line 33 VAC; rev 11d model):

| Fault | Effect | First second | Class |
|---|---|---|---|
| Intact | SD-gated closure | 9.97 VA | — |
| One R_PC shorted | SD threshold scaled | **11.88 VA** (worst) | latent → P-IR |
| Q150a or Q150b shorted; CHAIN_A or CHAIN_B to GND; CHAIN_A–CHAIN_B bridge; Q151 / Q156 / Q157 / Q159 shorted; U156a stuck released; D150 / D152 open; LMR38020 EN ignored; Q162 / Q163 shorted | other path still needs PERM / Q162 | 9.97 VA | latent → P-IR |
| SD stuck low | closure at T_bp min | 10.33 VA | latent → P-IR |
| BP_DLYs stuck high | BPF at the first SD; Fix A then holds Q158 off | 5.89 VA; from 1 s ≤ 0.310 VA | fail-dark |
| Bypass fails open in service or at a closure | §R11d.2 | ≤ intact; below 17.25 VAC repeated attempts ≤ 8.35 VA | fail-dark, `supply_path` |
| PERM stuck set / Q160, Q158 or R_PC open / Z153 short / U169 out low | no precharge | — | fail-dark |
| BPF stuck set / Q153 short / SD stuck high / PERM stuck clear / U156a or b stuck asserted / U151 RESET stuck low / Q162 or Q163 open / OV-clamp short | never commanded or buck held | precharge only | fail-dark, `supply_path` |
| Q158 / Q160 shorted / U169 out high | R_PC stays in parallel | ≤ intact | latent → P-IR / P-ATT |
| BPF stuck clear / Q153 open / U170 inert | U170 or BPF path lost; the other plus Fix A remain | — | latent → P-ATT |
| OV clamp open (Z160 / Q164 / Q165) | clamp absent | — | latent → P-OV1 |
| Z152 rail lost | PERM, BPF, U156 unpowered → bypass open, buck held | precharge only | fail-dark |

### 2.12 FW-LL-CHG: low-line shed vs BT1 charging (#9 item 1)

After a low-line SHED, firmware holds CHG_INH (BT1 paused) until the bus valley has been **> 18.01 V** (V_REARM 16.90 + ΔV_chg 0.86 + 0.25 V) continuously for 10 s, and at least **60 s** after the shed. Any new low-line SHED restarts both. Without the rule, units at 17.75–18.50 VAC can cycle (charging valley below the band top 16.62 V; paused valley above the 16.90 V re-arm). Consequence (S5): BT1 may not charge for units at about 17.5–18.6 VAC while they sit near the band (§7).

## 3. Behaviour

### 3.1 No nuisance trip (rev 11c: gated radar, tightened trip chain; out §N)

**Ruling (#8 7731256059):** trip min (widened) ≥ 1.05 × S1, with the DP margin kept ≥ 250 mVA; preference: lower the normal peak, then tighten the spread, then raise the trip minimum.

**(a) Normal peak, by design.** S1 (every throttle settle) is billed as a design case. Its 549.6 mA (ungated) comes from the radar step landing on the U90 enable inrush. The rev 11b hardware already forbids that: U117 CLR̅ = ISL_OK (= U90_EN ∧ BR_RDY), D = WIN̅, so RADAR_EN cannot energise the island from EN low until WIN (≥ 796 ms) after the enable. The model (τ min 29.761 ms, enable at 1.0 s + d, d 0…199 ms on a 1 ms grid, no FW-TX1 separation credit) therefore removes the radar step from (EN fall) to (enable + 796 ms) and couples the branch physically:

- **cold enable:** EN low ≥ 360 ms; branch load kept in the waveform (no credit), full billed inrush I_OS max 448.7 mA × 3 ms;
- **warm gap** g ∈ {0.5, 1, 3, 10, 30} ms: the branch runs from C_OUT while EN is low (VBUCK loses I_br), then the same charge refills at I_OS max; I_br ∈ {0.5, 1} × I_OS max.

| Case | Steady | Cold enable, gated | Warm gap, gated | Ungated (rev 11b style) |
|---|---|---|---|---|
| N1 / N2 | 456.4 mA | 499.4 mA | 460.7 mA | — |
| N3 | 482.7 mA | 499.4 mA | 482.7 mA | 525.7 mA |
| N4 | 451.0 mA | 472.2 mA | 451.0 mA | — |
| N5 | 457.7 mA | 473.1 mA | 457.7 mA | — |
| **S1** | 506.6 mA | **523.3 mA** | 506.6 mA | 549.6 mA |

**(b) Spread, by parts.** R96 WSLP1206 (±0.988 % over 25 ± 65 K) → **PCSR2512BR020M6** 20 mΩ 0.1 % 15 ppm/K (**±0.1975 %**); U142 REF3125 (±0.349 %) → **REF3425IDBVR** 0.05 % 6 ppm/K (**±0.108 %**). INA190A3 gain, R_F / C96, TLV1821 and the ±1.705 mA rev 11 widening are unchanged.

**(c) Divider.** R97 **14.9 k** / R98 **12.1 k** 0.1 % (Yageo RT0603BRD0714K9L / RT0603BRD0712K1L, same series as before), V_TH 1.12037 V: the E192 pair with the lowest trip max meeting the target. Two E96 resistors have no ratio between 1.1193 V and 1.1271 V at 2.5 V; the best E96 pair (16.2 k / 13.3 k) would bill I_th 575.70 mA.

| | Rev 11b | **Rev 11c** |
|---|---|---|
| Trip min / nom / max | 537.5 / 551.8 / 566.5 mA | **551.4 / 560.2 / 569.1 mA** |
| Trip min widened | 535.8 mA | **549.7 mA** |
| Design worst (incl. S1) | N3 521.7 mA (S1 not billed) | **S1 523.3 mA** |
| **Headroom** | +2.7 % (S1 −2.1 %) | **+5.03 %** (target ≥ +5 %) |
| DP I_th billed | 569.74 mA | **572.30 mA** |

**Trade-off if S1 is read ungated (the lead's 547.1 mA, rev 11 at 1.30 W).** Trip min ≥ 574.5 mA needs R97 18.4 k / R98 16.2 k, I_th 597.59 mA, **DP 5.0193 VA (+80.7 mVA, CI jobs 13–14)**: on that reading both targets cannot be met with this chain; the gated reading above meets both. The gating is existing rev 11b hardware, not a firmware rule; a failed U117 gate is a single fault (state D single-fault rows A–I) and P-OC3 covers it.

P-OC3 (≥ 1000 enables per type, 0 trips) stays release-blocking.

### 3.2 Persistent single fault from 1 s: DP (finding 4; brief item 5; rev 11c trip)

Same DP (`vadp.py` via `va_rev10.sec_B`): the adversary chooses the branch current at every step, a grazing action sits just below the trip, τ min and τ max are run separately, phases 0…7 × 11 burst placements. The **100 µs set-chain latency** is billed in I_th (**572.30 mA** in rev 11c = trip max 569.09 mA + widening 1.705 mA + 1.5 mA latency). CI 49527758629, jobs 03–06.

| τ | Phases | Worst DP value | Margin to 5.1 |
|---|---|---|---|
| τ min 29.761 ms | 0–3 | 4.8308 VA | +269.2 mVA |
| τ min 29.761 ms | 4–7 | 4.8319 VA | +268.1 mVA |
| τ max 30.641 ms | 0–3 | 4.8416 VA | +258.4 mVA |
| τ max 30.641 ms | 4–7 | **4.8429** VA | **+257.1** (target ≥ 250) mVA |
| Trade-off I_th 597.59 mA, τ max | 0–7 | 5.0193 VA | +80.7 mVA |

- **Where the margin comes from.** The design (rev 11b trip cap; rev 11c tighter R96 / reference so the trip min rises to 1.05 × S1 while the trip max rises only 2.6 mA), not model precision. Rev 11b was 4.8249 VA at 569.74 mA; rev 11a 5.0363 VA. P_CAP stays 1.28 W (1.20 W gives ~13 mVA at 218 cd/m², below the UX floor).
- **OFF is absorbing, by design.** After any set, U157 holds EN low until latch L is cleared by the U152A/U152B timer (OFF ≥ 360 ms datasheet-guaranteed, §2.0.1), longer than the DP's 300 ms horizon.
- **Status of the number.** **4.8429 VA is a model estimate**: a value iteration on a finite grid with bilinear interpolation. It is not claimed as an upper bound on the continuous system. P-OC2 measures the set latency at grazing overdrive (1.002 × trip max); P-OC5 measures the VA.

### 3.3 First second, short dips and sag recovery (rev 11d; out §F, §RA; replaces the rev 11a text)

**Method (conservative, no sampled maxima).** Any 200 ms window splits into two disjoint intervals: before the closure (phase a) and after it (phase b). ∫i² adds across them; I_UP is added at its peak, **9.39 mA** (incl. the Q158 gate network).

- **Phase (a), before the closure.** The buck is held off (BP_DLYs low; Q162 blocks VIN even if EN is ignored), so the only current is the bulk charging through R_PC + Q158. ∫i²R ≤ ½ C_max V′² + V′ I_LEAK × 0.6 s on the smallest precharge R, for every source-connect phase, initial bulk voltage and precharge timing.
- **Phase (b), after the closure.** PERM needs SD_OK, so the bulk starts within **e_c = V_SD max × R_path max / R_PC min + 2 (V_D max − V_D min) = 3.87 V** of V′ (one R_PC shorted 4.68 V; SD path failed: worst-case ODE at T_bp min 5.33 V). Excess recharge √(½ C_max e_c² / R_min / 0.2); the 5.1 VA single-fault steady value is billed in every row.

| Case | Bound (worst line, 33 VAC) | vs 16 normal / 17 fault / 16.5 target |
|---|---|---|
| **Intact** | **9.97 VA** | +6.03 / — / +6.53 |
| **Worst single fault** (one R_PC shorted) | **11.88 VA** | — / +5.12 / +4.62 |
| SD stuck low | 10.33 VA | — / +6.67 / +6.17 |
| BP_DLYs stuck high (BPF at the first SD; Fix A) | 5.89 VA | +10.61 |
| Failed-open bypass, repeated attempts below 17.25 VAC (§R11d.2) | ≤ 8.35 VA in any window | +8.15 |
| Every other fault in the block | precharge only, then dark | fail-dark |

**Short dips (< t_rst 33.8 ms, bypass held):** ≤ 12.38 VA (rev 11b, unchanged by rev 11d: the OV clamp is inactive at ≤ 33 VAC and Q162's 0.08 Ω only adds bulk load).

**Sag recovery:** bulk ≥ V_RA (no re-arm), line to 33 VAC: **15.68 VA** at t_assert 20 µs, 16.10 VA at 1 ms, 16.63 VA at 2 ms (fails): the TPS3808 t_assert is a **[verify] hold measured in P-IR**. Bulk < V_RA or crest lost > t_rst: re-armed, SD-gated closure, ≤ the intact row.

**Pulse energy.** ½ C_max V′² = 0.41 J per precharge, ≤ 0.21 J per R_PC resistor over ≈ 90 ms; **R_PC pulse rating [verify]**, P-IR 20 back-to-back cold starts at 33 VAC.

**Bypass resistance.** R_BP billed **76 mΩ** (2 × SUM90P10-19L, hot, × 1.25); Q162 billed **0.08 Ω** (rev 11d). S3 from 1 s: E2 3.0182, B10 3.1325, D 3.1745 VA.

### 3.4 State D: every enable (rev 11 out §D; finding 5)

The rev 11 runs stand; rev 11a changes what they represent physically.

| Variant | VA from 1 s | Margin | Envelope (rev 11a) |
|---|---|---|---|
| p retry enable, −100 mW ceiling | 3.17151 | +78.5 | normal |
| h boot / DU8 / AC return | 3.17069 | +79.3 | normal |
| k W at the 100 ms UX floor | 3.19802 | **+52.0** | normal (sensitivity; real W ≥ 796 ms) |
| w 3 ms supply glitch, island off | 3.19088 | +59.1 | normal |
| J–S glitches 0.2 … 200 ms, island off | ≤ 3.19088 | ≥ +59.1 | normal |
| D (S2) with the 60 mΩ bypass | 3.1752 | +74.8 | normal |
| q / a no ceiling, no hold | 3.22919 | +20.8 to 3.25; +1871 to 5.1 | **single fault only** (WIN path failed: U138, U154, Q98 or C99) |
| A–M island on, 0.2 … 200 ms (worst D 3 ms) | ≤ 3.22289 | +27.1 to 3.25; +1877 to 5.1 | **single fault only** (U117, U158 or U159 failed) |

- **Finding 5.** WIN runs from BR_RDY. The U152 hold therefore cannot use up the window, and the physical ceiling starts with the actual U90 output (+2 ms onset billed). A late or absent WIN is reachable only when the WIN path itself fails. The rule "every normal row ≥ 50 mVA" holds: the lowest normal row is k at +52.0 (a sensitivity), and the lowest physical design point is w at +59.1.
- **Finding 6.** The island needs ISL_OK. Island-on gaps are single-fault rows.
- **Boot E2** is 3.0188 VA (+231.2 mVA) with the 60 mΩ bypass and the radar off (RADAR_ARM is held by U115 at boot, and ISL_OK is low until the first BR_RDY). `rework.out.md` gives 3.022 (+228 mVA).

### 3.5 Luminance at the ceiling, and C-wire units (UX)

Minimum panel 4.25 cd/m² per mA, line only (rev 11 out §E at 1.28 W and the 100 mW step):

| Set point | Rest awake 679 mW | Rest max 855 mW (TX bursts) |
|---|---|---|
| P_CAP 1.28 W | **257** | 166 |
| Ceiling −100 mW (WIN only, ≤ 1.006 s) | 209 | 117 |

**C-wire units (Sun Peaks).** P_CAP is the line cap that keeps the unit at ≤ 3.25 VA at the R / C terminals. The 3.25 VA normal limit is a transformer budget and applies whether the unit is powered through a C-wire or by power stealing. So **P_CAP 1.28 W does apply to C-wire units.**

- **Peak line-only luminance on a C-wire unit:** 257 cd/m² at rest awake, which is ≥ UX's 250 floor. With max Wi-Fi TX bursts it is 166 cd/m².
- **Store assist:** above V_RES the S2a boost covers the TX dip, and 300 cd/m² is store-assisted (accepted).
- **No fix proposed.** The floor is met at rest awake. Exempting C-wire units from P_CAP would raise their VA above 3.25 and needs a lead / Stefan ruling on the limit. It is not a design change I can make.
- **(d)** The DU1 / DU8 relight level, min(40 cd/m², night cap), fits under both rows.

### 3.6 Store energy by mode (finding 8; S5-dependent)

| Mode / phase | Bound |
|---|---|
| Enable above V_RES, backlight lit through WIN | step ≤ 104.4 mW / η 0.7 × 1.006 s = **150 mJ** per enable |
| DU8 relight at 40 cd/m² per shed (≤ 816 ms) | 107.4 mW × 0.816 s = **87.6 mJ** |
| Low-line shed above V_RES, lit at the DU1 level | **0.107 W** for the shed duration, until STORE_OK falls |
| MCU hang at any brightness until WDO 1.84 s | ≤ **2.64 J above V_RES** (LED_MAX); 0 below V_RES |
| AC loss (backlight dark, U94 EN has RUN_ON_AC) | system hold-up from t_rst ≤ 33.8 ms to the buck enable ≤ 0.550 s after the return (rev 11b; hold-up cell via TPS61094, not the UI store) |
| Store below V_RES | backlight **0** |

Cutoff stack: rev 10's 37.8 F figures (0.952 J between 1.02 V and the STORE_OK falling minimum) are **for the legacy S5 only** and are handed to #9 with the cutoff / ESR tests (§7). Rev 11 does not credit them.

### 3.7 #9 items (store owner)

1. **Shed vs BT1 (section S).** Per unit, 17.5–21.0 VAC in 0.25 V steps, 4 corners, 2 burst phases, Q150 in path: charging valley drop ΔV_chg ≤ **0.86 V** vs band hysteresis **0.28 V** (re-arm 16.90 − band top 16.62). **Cycling possible at 17.75–18.50 VAC** without a rule; at exactly 17.5 VAC the shed persists (E2 14.64 V charging / 15.49 V paused, both below the band). Rule FW-LL-CHG (§2.12).
2. **Boot E2.** 3.0223 VA (+227.7 mVA) in the rev 11 sweep; 3.022 (+228) in `rework.out.md`, relabelled to 3.25 VA with a margin column. Radar off at boot. Passes the 50 mVA rule. Its row G (Q90 short at I_OS max, 5.714 VA, "NO") is the pre-O2 legacy scenario with no OC trip modelled; it is superseded by the DP (§3.2, ≤ 5.0259 VA with the trip) and is not a rev 11 criterion. All normal rows in rework.out.md pass 3.25 VA with ≥ +162 mVA (D).

## 4. Firmware rules (observe-only)

| Rule | Content | Credited for VA? |
|---|---|---|
| FW-RADAR-S3 | RADAR_EN only after the confirmation. A restart after ISL_OK fell (shed, trip, **supply glitch**: UX 2c) is off by rule and is not counted toward RADAR_FAULT | state D h (g / n break it) |
| FW-RADAR-WIN rev 11 (companion) | §2.5 rules 1–5 (EXTI + 2-sample read, deferred start, last-actual-start spacing, abort) | state D p |
| FW-RADAR-BOOT-QUIET, FW-DU8-GAP | unchanged | yes |
| FW-BL-HOLD rev 11a | Confirmation epoch on **EN_LOST** (§2.7): 65 clean polls; EN_LOST = 1, OC_OK = 0 or SHED = 1 restarts it with BL_EN low. Relight-retrip rules a–e; session rules; sleep timer paused while dark | UX only |
| **FW-PANEL-VERIFY** (UX 2b) | EN_LOST = 1 while lit with OC_OK = 1: read the panel status at the next poll. On a failed read or a reset flag: BL_EN low → re-init → redraw → BL_EN high. Never light a frame that has not been redrawn since the last EN_LOST | UX only |
| FW-OC-REPORT rev 11a | trips_24h, last_trip_context, `display_fault`. **`retry_wait_s`**: neutral attribute, seconds since OC_OK fell, with **no text and no notification** (UX 1a). **"retry timer fault" repair at T_RF** = 120 s if P-OC4's healthy maximum is ≤ 100 s, else 1.2 × that maximum (UX 1b). "sync fault". **`min_off_stuck`** (OC_OK = 1 ∧ BRANCH_ON = 1 ∧ EN_LOST = 1 on every poll for > 3 s). **`supply_path`** in two forms (§2.11: not commanded / commanded not conducting) → `display_fault` + dark > 10 min repair. "limiter bypass fault" (BP_CMD = 1 when RUN_ON_AC rises). **`en_gate`** (OC_OK = 0 with EN_LOST = 0: U157 stuck high, E18) | no |
| FW-CEIL-LOG | WIN high > 1.3 s → diagnostic | no |
| FW-S2A-RATE | ≤ 1 blank per 10 s, then step down; ≤ 6 / min | UX only |
| FW-SHED-BP | firmware clears SHED only when BP_CMD = 1 (the hardware preset already enforces BP_OK) | no |
| FW-LL-CHG (#9) | rev 11 §2.12, unchanged | no (store / cycling) |
| FW-AC-RET | retired | no |

No firmware path can clear U124, BPF or PERM, change U152's timing, raise U90 EN while OC_OK = 0 or HOLD_OK is low, close the bypass or release a buck EN hold.


## 5. Parts, stock and cost

**Rev 11d changes:** §R11d.5 (apply list, LCSC 2026-12-15 05:04–05:17 PST, `hardware/bom/evidence/jlc-r11d-1…4.json`) and §R11d.1 (100 V buck survey, `jlc-r11d-4.json`). Rev 11d supersedes the rev 11c rows below for D5 (SMBJ48CA), C_BULK (EEVFK2A331M) and Q162 (SQD40P10-40L_GE3; Q158 stays DMP10H400SE-13). **Cost Δ vs rev 11c +17.39 / +8.69 / +4.74 / +3.12 USD (qty 1 / 2 / 10 / 100); vs rev 8 +126.06 / +63.03 / +39.40 / +26.40; unique external parts 122 (rev 11c 119, rev 8 105).** New sourcing_risk: C_BULK EEVFK2A331M (620 at LCSC), RC0805FR-07261KL (4: use the 0.1 % 0805 alternative); U1 LMR38020FSDDAR stays a zero-stock hold (Q-R11d-3). Nothing ordered.

**Rev 11c changes** (LCSC public library, fetched **2026-12-15 02:25–02:52 PST**, `hardware/bom/evidence/jlc-r11c-1…5.json`; reference prices, not a purchase path; **nothing ordered**):

| Ref | Part | Role | LCSC (2026-12-15 PST), p10 / p100 USD | Flag |
|---|---|---|---|---|
| Q150a, Q150b | Vishay **SUM90P10-19L-E3** (−100 V, 19 / 21 mΩ at −10 / −4.5 V, Q_g 146 nC at −4.5 V; doc 73474) | IR bypass, replaces SUD50P06-15 | C468007: 1,909; 3.6685 / 2.8957 | D2PAK footprint; SQM90P10-19L alt [verify] |
| Q158, Q162 | Diodes **DMP10H400SE-13** (−100 V, 250 / 300 mΩ) | R_PC switch; LMR38020 VIN switch, replaces SI2309CDS | C156277: 8,622; 0.4077 / 0.3017 | SOT-223 footprint |
| Z150, Z150B, Z153, Z154 | onsemi **MMBZ5242BLT1G** (12 V ±5 %) | P-FET V_GS clamps, replaces BZX84C12-7-F (drop-in) | C236184: 6,592; 0.0516 / 0.0411 | pinout [verify at symbol] |
| R96 | RESI **PCSR2512BR020M6** (20 mΩ 0.1 % 15 ppm/K) | trip shunt, replaces WSLP1206R0200DEA (LCSC 0) | C19690158: 3,328; 2.0707 / 1.8376 | 2512, Kelvin; TCR from listing [verify] |
| U142 | TI **REF3425IDBVR** (2.5 V 0.05 % 6 ppm/K) | dedicated trip reference, replaces REF3125 on U142 (U8 stays REF3125) | C187836: 20,057; 0.8316 / 0.6343 | SOT-23-6, EN tied to IN |
| R97, R98 | Yageo RT0603BRD0714K9L / RT0603BRD0712K1L | trip divider 14.9 k / 12.1 k 0.1 % | C861133: 3,384 / C705723: 10,949 | — |

**#10 `sourcing_risk` (rev 11c):** **TPS3808G01DBVR** (U152A / U152B / U156a / U156b, 4 per unit; LCSC C19653 **0**, DBVT 0; TI-direct / DigiKey / Mouser path [verify]); PCSR2512BR020M6 (single LCSC path, 3,328; alternates must be ≤ 0.1 % and ≤ 15 ppm/K or §3.1 re-runs); SUM90P10-19L-E3 (1,909); SN74LVC74APWR (2,227); TPS389001DSER (U151, 91); carried C96 and BAT54 flags. BZX84C12-7-F leaves the list (replaced).

**Cost** (frozen estimator, live `bom-v0.csv`; out §C):

| Build | qty 1 | qty 2 | qty 10 | qty 100 | unique ext. | added parts |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 105 | 26 |
| rev 11a | +154.21 | +77.11 | +43.71 | +27.79 | 115 | 64 |
| rev 11b | +165.33 | +82.67 | +45.59 | +29.00 | 118 | 75 |
| **rev 11c** | **+171.37** | +85.68 | **+47.27** | **+30.23** | **119** | 75 |
| **rev 11c − rev 11a** | **+17.16** | +8.58 | **+3.56** | **+2.43** | +4 | +11 |
| **rev 11c − rev 8** | **+108.68** | +54.34 | **+34.67** | **+23.28** | +14 | +49 |
| rev 11c − rev 11b | +6.03 | +3.02 | +1.69 | +1.23 | +1 | 0 |

The rest of this section is the rev 11b parts list (base of rev 11c).

Stock is from the LCSC public library, fetched **2026-12-14 22:47–22:58 PST** (`hardware/bom/evidence/jlc-r11b-plan.json`, `-plan2`, `-plan3`; README row). Reference prices only, not a purchase path; franchised stock was not re-verified. **Nothing has been ordered.** Rows carried unchanged from rev 11a are not repeated (R_PC, Q150a / b SUD50P06-15, U156a / b, U161, U162, U151, C150, Q98, D25 / D26).

| Ref | Part | Role | LCSC (2026-12-14 PST) | Flag |
|---|---|---|---|---|
| U152A, U152B | TI **TPS3808G01DBVR** (existing line +2; U156a / b on the same line) | hold-off timers, CT = VDD | C19653: **0** (DBVT C702161: 0) | **sourcing_risk**: 4 on the line |
| U153, U157 | TI **SN74LVC1G11DBVR** | MR̅_A; U90 EN gate | C22046: 25,748 | — |
| U168 | TI SN74LVC1G74DCUR (existing line +1) | latch L | existing | — |
| U166, U167 | Nexperia **74LVC2G14GW,125** | HOLD_OK; BP_DLYs | C6085: 23,404 | — |
| U159, U164 | TI **SN74LVC14APWR** | BR_RDY / ISL_OK̅ / WIN (V_SYS); SD / stretch / CLR (Z152) | C7663: 179,284 | thresholds at V_CC 4.4–5.0 V interpolated [verify] |
| Q154 | onsemi **MMBT5401LT1G** | SD sensor, 150 V | C21488: 72,620 | V_BE(on) range [verify] |
| Q158, Q162 | Vishay **SI2309CDS-T1-GE3** (−60 V) | R_PC switch; LMR38020 VIN switch | C10493: 49,569 | −60 V vs TVS clamp (§10) |
| Q151, Q156, Q157, Q159, Q160, Q163 | Nexperia **BSS123,215** (100 V) | CHAIN_A / CHAIN_B; Q158 / Q162 drivers | C78962: 168,249 | — |
| Z150, Z150b, Z153, Z154 | Diodes BZX84C12-7-F | P-FET V_GS clamps | C85186: **233** | **sourcing_risk**; alt MMBZ5242BLT1G (C236184: 7,592) [verify] |
| Z152 | onsemi **BZX84C4V7LT1G** | Z152 logic rail 4.7 V | C82472: 30,127 | — |
| D152, D154–D161 | Nexperia BAT54,215 | EN hold, PERM CLR̅, SD clamp, BP_DLY fall, E-B clamp, stretch OR | C85084: 18,689 | — |
| Q161 | Diodes DMG1012T-7 (existing Q98 line) | C99 reset | C20512: 41,501 | — |
| removed | U152 TPS389001, U154 LVC1G17, U163 LVC1G08, Z151 BZX84C5V1, D151, MR̅ stretcher, 2 × 470 nF CT | — | — | — |

**#10 `sourcing_risk` list:** TPS3808G01 (4 per unit, LCSC TI 0), SN74LVC74APWR (2,227), TPS389001DSER (U151 only now, 91), BZX84C12-7-F (233), and the carried C96, REF3125 and BAT54 flags.

**Cost** (frozen estimator, live `bom-v0.csv`; out §C):

| Build | qty 1 | qty 2 | qty 10 | qty 100 | unique ext. | added parts |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 105 | 26 |
| rev 11a | +154.21 | +77.11 | +43.71 | +27.79 | 115 | 64 |
| **rev 11b** | **+165.33** | +82.67 | **+45.59** | **+29.00** | **118** | 75 |
| **rev 11b − rev 11a** | **+11.12** | +5.56 | **+1.87** | **+1.21** | +3 | +11 |
| **rev 11b − rev 8** | **+102.64** | +51.32 | **+32.98** | **+22.05** | +13 | +49 |

Most of the qty 1 delta is per-line setup for the new lines (LVC1G11, LVC14A, BSS123, SI2309CDS, MMBT5401, BZX84C4V7). Cost-down candidates for the production pass (not chosen now): one dual supervisor for U152A / U152B (and another for U156a / U156b); one P-FET in a cheaper package in place of the SUD50P06 pair; merge the LVC single gates into multi-gate parts.

## 6. UX conditions → rules and tests

| UX condition | Implementation | Test |
|---|---|---|
| No flash on a retry; light only after the confirmation | BL_HOLD + FW-BL-HOLD (EN_LOST epoch) | P-OC11 |
| Retry lights only with a live session; session rules; sleep timer paused while dark | FW-BL-HOLD | P-OC11, P-IR |
| HA `display_fault`, `trips_24h`, `last_trip_context`; repair ≥ 3 / 24 h or dark > 10 min | FW-OC-REPORT | P-OC12 |
| 1a: no "retry delayed" text; neutral `retry_wait_s` | FW-OC-REPORT | P-OC12 |
| 1b: 120 s "retry timer fault" repair, conditional on P-OC4 | FW-OC-REPORT T_RF | P-OC4, P-OC8, P-OC12 |
| Relight-retrip rules a–e | FW-BL-HOLD / FW-OC-REPORT | P-OC11 |
| First light ≤ 2.0 s held up | **1.94 s** | P-IR (photodiode) |
| **First light ≤ 3.3 s after a rail restart; first lit frame `Starting up` or live; touches before first light discarded** | **2.78 s**; FW-PANEL-VERIFY; boot path | **P-IR (photodiode)** |
| Permanent dark → own cause + dark > 10 min repair | `supply_path`, `min_off_stuck` | P-IR, P-OC8 |
| Presence never `away` during a trip | island not on the latch | RAD-VA9 |
| 2c: radar restart after a glitch, shed or trip is off by rule | FW-RADAR-S3; structural via U117 D = WIN̅ / CLR̅ = ISL_OK | RAD-VA9 |
| Ceiling on every enable ≥ 100 ms | WIN from ISL_OK ≥ 794 ms; reset ≤ 24 µs on any loss | P-OC10 |
| ≥ 1000-enable soak, 0 trips; 2a: 0.2 / 0.5 ms glitches at max BL and max TX | P-OC3 | P-OC3 |
| 2b: no garbage frame after a glitch | FW-PANEL-VERIFY | P-OC3 (camera) |
| S2a blanks only below V_RES; DU1 / DU8 40 cd/m² | STORE_OK gate + FW-S2A-RATE | P-S2A |
| Line-only floor 250 cd/m² (C-wire units included) | 257 at rest awake (P_CAP 1.28 W kept) | P-OC10 photometer |
| **No radio-burst-correlated luminance dip > 5 % during a session** | store above V_RES covers bursts; line-only runs at a steady degraded level | **P-OC10 photodiode** |

## 7. What depends on the store S5 (#9)

As rev 11a, with the hold-up interval now **t_rst ≤ 33.8 ms into a loss until the buck enable ≤ 0.550 s after the return** (rev 11a 0.401 s). Handed to #9. Nothing in §2.0 credits the store.

**#9 round 10b handoff: store discharge peaks < 1.11 A (SC_A trip min). Accepted; no H-VA-FAULT budget assumes otherwise.**

- **The precharge / limiter path carries no store current.** U150, R_PC, Q150a/b, Q158, Q162 and U151 sit between bridge (+) and the LMR38020 VIN. The store's only connections are:
  - charge in from V_PRE, which is line-fed; BQ25173 reverse block and Q_FB prevent back-feed;
  - discharge out through the UI boost into V_BR.

  Q90 + Q90B block V_BR → VBUCK in both directions (contract Q-B3). No rev 11b part is on V_BR or the cell side. The rev 11b additions load V_SYS (logic, µA class, fed by the hold-up cell through the TPS61094) and the bulk-derived Z152 rail.
- **H-VA-FAULT uses only store energy and power upper bounds, never a store peak current.**
  - The largest is S2a LED_MAX: 1.43 W at the boost input (η 0.80 assumed). That is **≤ 0.627 A average** at the layer A UV floor of 2.28 V, 57 % of 1.11 A.
  - Boost input ripple, boost start and bulk-cap inrush belong to #9 (X-SC).
  - If #9 lowers the store-side ceiling to meet 1.11 A, every §3.6 term only gets smaller.
- **Losing the store never raises line VA.**
  - If SC_A latches layer A off, STORE_OK falls and U94 turns off, so the backlight goes dark (§2.8).
  - U90 timing, the trip and the DP are unchanged.
  - The charger stays billed at its maximum in the line budget.
- **Rev 11b only changes when the store is used, not its peak.**
  - A trip, SD or BPF with AC present hands the V_BR load to the already-enabled boost as V_BR decays to its set point. That is a load step at ≤ the LED_MAX input, not a capacitor inrush; rev 11a behaved the same way.
  - The longest hold-off per trip falls to **≤ 0.84 s** (rev 11a ≤ 1.417 s), so the store energy per trip falls too.

## 8. Bench rows (to add at apply; none run)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | rev 11c divider R97 14.9 k / R98 12.1 k, R96 PCSR, U142 REF3425 | **551.4 / 560.2 / 569.1 mA** (min / nom / max) | VBUCK < 3.30 V |
| P-OC2 trip time / latch | as rev 11a, set-chain latency at 1.002 × trip max | latency ≤ 100 µs | — |
| **P-OC3 soak (release-blocking)** | as rev 11a (≥ 1000 enables per type, 0.2 / 0.5 ms glitches, camera); **the +5.03 % nuisance headroom over the gated S1 523.3 mA (P-OC3g) is why this row gates release** | 0 trips; no garbage frame | any trip |
| P-OC4 retry timer | as rev 11a | healthy max recorded → T_RF; **every off ≥ 0.36 s after OC_OK rises** | off < 0.36 s |
| P-OC5 persistent-fault VA | as rev 11 | ≤ 5.1 VA from 1 s | > 5.1 VA |
| P-OC7 state D | as rev 11a, P_CAP 1.28 W | ≤ 3.25 VA | > 3.25 |
| **P-OC8 edge cases** | U90 EN pin with HOLD_OK or Q̅_L low (≤ 0.10 V); **minimum TRIP̅ pulse → L set → OFF measured**; U152A / U152B / L / U166 fault inserts; V_SYS slow ramp and brown-out to 1.0 V; both release orders; **U90 IN vs V_SYS during the ramp** | as stated | EN > 0.66 V with the hold asserted; U90 on < 0.36 s after a release |
| P-OC9 R96 drop | as rev 11 | ≤ 24 mV | V_SYS < 3.15 V |
| **P-OC10 WIN, ceiling and luminance** | as rev 11a, WIN from ISL_OK; **C99 voltage after 10 µs / 30 µs / 1 ms EN-low gaps with OUT retained**; photometer ≥ 250 cd/m² rest awake; **photodiode during sessions with max TX bursts: no burst-correlated dip > 5 %** | W per §2.0.5; dip ≤ 5 % | W < 100 ms after ≥ 24 µs off; dip > 5 % |
| P-OC11, P-OC12 | as rev 11a | as rev 11a | — |
| **P-IR precharge / bypass (rev 11b)** | as rev 11a, plus: **SD node voltage** (≤ 5.5 V) at 33 VAC cold start and at a TVS-level surge on the bench supply (isolated, current-limited); **bypass forced open after closure at zero / REST_DARK / max load** → dark, latched until AC removal; **TPS3808 t_assert at a 1 V/ms bulk ramp, 0.5 % overdrive** (≤ 1 ms); **Q162: LMR38020 EN forced high during precharge → no buck load before BP_DLYs**; CHAIN_A / CHAIN_B short to GND inserts; first light (photodiode) held up ≤ 2.0 s and rail restart ≤ 3.3 s | first second ≤ 16.5 VA; IR-4 dark at any load; t_assert ≤ 1 ms | > 17 VA; R_PC > 155 °C; SD > 5.5 V |
| P-LL-CHG, P-S2A, RAD-VA9 | as rev 11a; RAD-VA9 adds RADAR_EN during WIN → island stays off | as rev 11a | as rev 11a |
| **P-OC3g** gated S1 (rev 11c nuisance basis) | radar step during and after the U90 enable inrush, island physically gated (U117 D = WIN̅, CLR̅ = ISL_OK); peak R96 current | peak ≤ 523.3 mA + allowance; 0 trips in the P-OC3 soak | any trip; peak > 549.7 mA |
| **D5** TVS (rev 11d) | isolated, current-limited bench surge at the terminals, SMBJ48CA fitted | terminal residual ≤ 77.4 V, bulk ≤ 76.4 V; D5 leakage at a 36.3 VAC crest | any part above its §R11d.1 envelope |
| **P-OV1** Q162 OV clamp (rev 11d) | bulk ramp 40 → 70 V, buck at no / max load | buck VIN ≤ 55.94 V; no oscillation; Q162 case temperature | VIN > 60 V; oscillation |
| **P-ATT** one attempt (rev 11d) | bypass forced open at a crest and at the loaded trough (17.5 VAC, max load); BP_DLYs forced high; U169 / U170 fault inserts; sag below V_RA within 200 ms of a closure | one precharge attempt, then dark until AC removed; Q158 gate low with BPF set | a second precharge pulse with BPF set |

## 9. Apply touch list (after approval)

1. **Contract:** §8 / §11a rows for the §2.0 parts (U152A / B, U153, U157, U158, U159, U164, U166–U168, Q150a / b, Q151, Q153, Q154, Q156–Q163, Z150, Z150b, Z152–Z154, D150, D152, D154–D161, R150 / R151, C150, C99), removed U152 TPS389001 / U154 / U163 / Z151 / D151. Nets: TRIP̅, OC_OK, MR̅_A, RESET_A, RESET_B, HOLD_OK, Q̅_L, U90_EN, BR_RDY, ISL_OK, WIN, BP_OK, PERM, BP_CMD, BP_DLYs, BPF, SD, SD_HI, SD_OK, VRA_A, VRA_B, CHAIN_A, CHAIN_B, Z152. Trip divider R97 14.9 k / R98 12.1 k (0.1 %), R96 PCSR2512BR020M6, U142 REF3425IDBVR. P_CAP 1.28 W. **Rev 11d additions (§R11d.5):** D5 SMBJ48CA, C_BULK EEVFK2A331M (18 × 16.5 SMD), Q162 SQD40P10-40L_GE3, Z160, Q164, Q165, U169, U170, D162, bulk-net resistors 0805 150 V; nets OVG (Q162 gate clamp), D_OK̅, BPF̅.
2. **Parts-selection:** §5 rows and the sourcing_risk list.
3. **BOM:** out §C rows.
4. **`energy-buffer.md`:** hold-up to 0.550 s after the return (S5).
5. **Bench delta:** §8 rows.
6. **Models:** `va_rev11d.py` + `vadp_rs.py` + `va_rev11c.py` + `va_rev11b.py` + `va_rev11a.py` + `va_rev11.py` + `va_rev10.py` + `vadp.py`.

## 10. Open items and [verify]

**Rev 11d:**
- **Lead questions Q-R11d-1 / 2 / 3** (§R11d.9): BPF dark phase (H / H2 / accept), U170 fitted or DNP, buck alternate or 100 V redesign.
- **Sourcing:** LMR38020FSDDAR LCSC 0 (hold carried); EEVFK2A331M 620; RC0805FR-07261KL 4. Nothing ordered.
- **Mech / #10:** C_BULK 18 × 16.5 mm SMD can (was 10 × 10.2); Q162 TO-252.
- **[verify] rev 11d:** SQD40P10-40L R_DS(on) max at −4.5 V hot (billed 0.08 Ω from the LCSC listing 48 mΩ); Q162 SOA at ≤ 1.73 W for ≤ 258 ms (linear mode, OV clamp); OV-clamp loop stability (P-OV1); BZX84-B51 knee current; MMBT5551 V_BE; Panasonic FK ripple rating 687.8 mA at 100 kHz / 105 °C; Z152 POR (U170 CLR̅) through the rail rise; TPS3808 t_assert (carried); R_PC 2512 pulse rating (carried); SMBJ48CA V_C 77.4 V at the maker.
- **Inherited prose in out §SD** ("below 17.5 VAC ≈ 19.0 V crest", "Q158 SI2309CDS") is rev 11b text; §R11d.2 / out §AT (17.25 VAC; Q158 DMP10H400SE) govern.
- **Rev 11c item "State D omits the Q162 loss": closed** (§R11d.3, out §D re-run with the series term).

**Rev 11c:**
- **−60 V P-FETs vs the TVS clamp: resolved** (−100 V parts, +23.6 V; lower-clamp TVS rejected, §V).
- **Nuisance headroom +5.03 % rests on the U117 radar gate** (rev 11b hardware) keeping the radar step off the enable inrush. Ungated S1 (549.6 mA in this model; 547.1 mA lead figure) would need I_th ≈ 598 mA and DP 5.0193 VA. P-OC3 (release-blocking) decides; a failed gate is a single fault covered by state D rows A–I.
- **Headroom is +5.03 % vs +5 %:** any trip-chain part change (R96, U142, R97 / R98, INA190, TLV1821) re-runs §N / §BL.
- **[verify] rev 11c:** PCSR2512 TCR 15 ppm/K (LCSC listing; RESI data sheet in Chinese) and pulse / power at 0.6 A (7 mW); REF3425 load regulation with the 93 µA divider (14.9 k + 12.1 k); MMBZ5242B / BZX84C12 pinout at the symbol; SMBJ48CA V_C 77.4 V at the maker; SUM90P10 Q_g at −4.5 V (146 nC) and R_DS(on) hot factor 1.6; DMP10H400SE R_DS(on) hot at −4.5 V.
- **Footprints for layout / mech:** D2PAK (Q150a / b), SOT-223 (Q158 / Q162), 2512 Kelvin (R96), SOT-23-6 (U142).
- **Rev 11b correction:** SUD50P06-15 doc 68940, Q_g 165 nC (not 60); conclusion held (×3.4).

**Carried from rev 11b:**
- **TPS3808 t_assert** (typical 20 µs only): the sag bound holds ≤ 16.5 VA up to 1 ms, fails at 2 ms. P-IR hold.
- **U90 IN ≤ V_SYS + 0.3 V** during ramps (E15 premise) [verify at schematic].
- **Z152 rail budget:** now also feeds U151 and the RESET151 pull-up (≈ 0.35 mA load vs ≈ 0.43 mA feed at 17.5 VAC) [verify; 15 k feed if short].
- **Bulk leak allowance 0.25 mA** (electrolytic 0.01 CV class, LMR38020 shutdown current) sets the SD clear time [verify at schematic].
- **LVC Schmitt thresholds at V_CC 4.4–5.0 V** interpolated between datasheet columns [verify].
- ~~State D omits the Q162 loss~~: closed in rev 11d (§R11d.3).
- **DP 4.8249 VA is a model estimate** (finite grid, 100 µs latency billed); P-OC2 / P-OC5 measure.
- **Stock:** §5 sourcing_risk list, especially TPS3808G01 (4 per unit, LCSC 0). Nothing ordered.
- **[verify] datasheet holds:** SI2309CDS R_DS(on) and Q_g; SUD50P06-15 Q_g 60 nC; BSS123 V_GS(th) / R_DS(on) at 4.4 V; MMBT5401 V_BE(on); BZX84C4V7LT1G V_Z at the rail current; R_PC 2512 pulse rating; TPS2553 V_IL; LVC1G74 PRE̅ / CLR̅ widths; U92 settle; TVS_in V_C.
- **Not covered:** nothing here is measured, and it is not an electrical-safety claim.
