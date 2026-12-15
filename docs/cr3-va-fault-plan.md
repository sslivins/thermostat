# CR-3 H-VA-FAULT plan rev 11c: −100 V P-FETs over the TVS clamp, tightened trip chain with nuisance headroom ≥ 5 % and DP margin ≥ 250 mVA, MMBZ5242B clamps (on rev 11b: datasheet-timed hold-off, fail-dark at any load, buck VIN series switch, split bypass chains, WIN and radar from ISL_OK)

**Status: plan, not applied; awaiting review (parts reviewer and UX).** Rev 11c written 2026-12-15 PT on rev 11b (2026-12-14 PT). **Everything here is calculation; nothing was built, bought, energised or measured.**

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

| Item | Result (calculated; rev 11b unless marked rev 11c) | Requirement |
|---|---|---|
| First second, intact | **9.97 VA** (33 VAC) | ≤ 16; ≤ 16.5 target |
| First second, worst single fault | **11.88 VA** (one R_PC shorted); CHAIN short, D150 / D152 open, EN ignored: 9.97 | ≤ 17; ≤ 16.5 target |
| Loaded precharge without Q162 (why Q162) | 17.08 VA first second, 5.586 VA from 1 s | removed by Q162 |
| Short dips < t_rst 33.8 ms | **≤ 12.38 VA** | ≤ 16.5 |
| Sag recovery, just above V_RA | **15.69 VA** (t_assert ≤ 20 µs); 16.10 at 1 ms | ≤ 16.5 |
| Persistent single fault from 1 s (DP, 100 µs latency) | **Rev 11c: 4.8429 VA (+257.1 mVA)** at I_th 572.30 mA (rev 11b 4.8249 at 569.74) | ≤ 5.1; ≥ 250 mVA (brief) |
| Normal from 1 s (S3, with Q162 0.6 Ω) | **Rev 11c (R_BP 76 mΩ):** E2 3.0195 (+230.5); B10 3.1338 (+116.2); D 3.1759 (+74.1) | ≤ 3.25; ≥ 50 mVA |
| State D (7 ms onset) | normal (island cannot arm during WIN, by design): p 3.1715 (+78.5); boot / POR h–n ≤ 3.1715 (+78.5); island-off J–S ≤ 3.1914 (+58.6); W floor k 3.1980 (**+52.0**, ≈ +50.5 with the Q162 loss). Single fault (island gate failed, A–I): ≤ 3.2229 (+27.1); no-ceiling reference q / a 3.2292 (+20.8) | ≤ 3.25; ≥ 50 mVA |
| U90 EN with the hold asserted | ≤ 0.10 V vs 0.66 V (+0.56 V) | — |
| SD node | ≤ 5.32 V vs 5.5 V (+0.18 V) | ≤ 5.5 V |
| Closed-bypass drop vs V_SD min | **0.419 V** vs 0.882 V (**+0.463 V**; rev 11b 60 mΩ +0.551 V) | > 0 |
| Fail-dark race at 17.5 VAC | +0.51 V analytic; +2.11 V sampled | > 0 |
| Minimum off after the MR̅_A release | **≥ 360 ms** | ≥ 300 ms (DP horizon) |
| Closure after AC is first seen | ≤ 0.506 s | — |
| First light | 1.94 s held up; 2.78 s rail restart | ≤ 2.0 s; ≤ 3.3 s |
| Trip current | **Rev 11c: 551.4 / 560.2 / 569.1 mA** (R97 14.9 k / R98 12.1 k, PCSR 0.1 % shunt, REF3425) | max ≤ 600 mA |
| Nuisance headroom (τ min, widened trip min 549.7 mA) | **Rev 11c: +5.03 %** over the design worst S1 523.3 mA (radar gated off the enable inrush) | ≥ +5 % over S1 (ruling #8 7731256059); P-OC3 |
| Luminance rest awake | 257 cd/m² | ≥ 250 |
| CHAIN / driver V_DS at a TVS clamp | BSS123 +23.6 V | ≥ 0 |
| P-FET V_DS at a TVS clamp (Q150a / b, Q158, Q162) | **Rev 11c −100 V: +23.6 V** (rev 11b −60 V: −16.4 V) | ≥ +20 V (ruling) |
| Cost Δ per unit (qty 1 / 10 / 100) | **Rev 11c +171.37 / +47.27 / +30.23 USD** (qty 2 +85.68); vs rev 11a **+17.16 / +3.56 / +2.43**; vs rev 8 **+108.68 / +34.67 / +23.28**; vs rev 11b +6.03 / +1.69 / +1.23 | — |
| Unique external parts | 90 → **119** (rev 11b 118, rev 11a 115); added parts 75 | — |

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
Q158 SI2309CDS: S = bridge (+), D → R_PC → bulk; G–S 100 k ‖ Z153 BZX84C12; G → 47 k → Q160 BSS123 (gate = PERM̅)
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
Q162 SI2309CDS: S = bulk, D = LMR38020 VIN; G–S 100 k ‖ Z154 BZX84C12; G → 47 k → Q163 BSS123 (gate = BP_DLYs)
LMR38020 EN: 100 k pull-up from BP_DLYs; holds D150 (BP_OK), D152 (VRA_B), Q153 (BPF). D151 removed
```

Q162 adds ≤ 0.6 Ω (billed hot) in the buck input: +1.4 to +1.5 mVA in S3. Single-fault table: out §F and §3.3 below.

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
U142 REF3125 (IN = V_SYS, 1 µF in / 1 µF out) 2.500 V ──R97 107 k──┬──R98 93.1 k── GND   (0.1 % 25 ppm/K; 100 nF on the midpoint)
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

  **Trip 565.0 / 581.6 / 598.5 mA** (min / nom / max), τ 29.761 / 30.200 / 30.641 ms. Trip max ≤ TRIP_CAP 600 mA still holds (1.5 mA spare).
- **Start / reset.** At power-up U118 OUT and C96 start at 0 and U142 reaches 2.5 V within ~0.1 ms [verify SBOS…], before U90 can be enabled (SUP_OK presets SHED; U152 holds HOLD_OK low, and so U157 holds U90 EN low, for ≥ 0.772 s after V_SYS valid). No start-up state can enable the branch with the trip chain not yet live.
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
- **Clear.** Two RETRY_CLK rises after TRIP̅ releases clear U124 (as rev 10). OC_OK = 1 releases MR̅152; **U152 then holds HOLD_OK low for t_D = 0.772–1.417 s** (I_CT 0.90–1.35 µA, V_CT 1.17–1.29 V; C_CT 0.94 µF C0G 5 % + 30 ppm/K × 65 K), CT starting discharged. CT discharge while MR̅ is low: for the 12 µs minimum pulse, the CT discharge completeness is a **[verify SBVS339A]** pre-freeze hold (P-OC8 E17). Where it is not complete, the off-time is shorter than 0.772 s only for that minimum-width pulse; a real trip holds TRIP̅ low for the filter decay (tens of ms).
- **No firmware path** reaches CLK, PRE̅, CLR̅, D, MR̅152, CT, HOLD_OK or U157.

**Times (finding 1).** t_set = TRIP̅ fall; t_rel = TRIP̅ release; t_ok = OC_OK rise; t_en = U90 EN rise.

| Interval | Bound | Source |
|---|---|---|
| t_set → U90 EN low | ≤ U121 + U157 t_pd (ns) [verify SCES…] | datasheet |
| U90 EN low → output off | TPS2553 t_off [verify SLVS841G] | not credited: the DP bills I_OS max + T_D 3 ms after the set |
| t_rel → t_ok | 1–2 DRV periods; up to 3 if the release meets an edge (E4); **no production limit** (TPL5111 accuracy typical) | bench P-OC4 |
| t_ok → t_en | **0.772–1.417 s** (U152 via U157; EN dominant) | datasheet limits |
| **t_rel → t_en, earliest** | **≥ 0.772 s** under any TPL5111 / FF behaviour | U152 + U157 |
| t_set → t_en, healthy | t_rel − t_set + (1…3) × 30.55 s + (0.77…1.42) s ≈ **31–93 s, nominal only** | P-OC4 measures the spread |

### 2.3 Edge cases

| # | Case | What happens | Outcome |
|---|---|---|---|
| E1 | Set, TRIP̅ releases between edges | edge 1 arms (U140 ← 0, U124 stays set), edge 2 clears, then U152 t_D | off = t_rel + (1–2) t_IP + t_D |
| E2 | TRIP̅ held across edges | presets dominate | clear needs two edges after the release |
| E3 | Set coincident with an edge | preset wins at or after the edge | as E1 / E2 |
| E4 | PRE̅ release at an edge (recovery violated) | U124 resolves to 1 (D = old Q_B = 1); U140 to 0 or 1 | up to one extra period (≤ 3 periods from the set); metastability resolves ≪ 1 period. Policy split covers it (§6) |
| E5 | SUP_OK low with TRIP̅ low | Q = Q̅ = H on both FFs; SHED preset by SUP_OK; U152 MR̅ low (TRIP̅) | release order TRIP̅ last → set; SUP_OK last → clear. **Either way U152 holds U90 ≥ 0.772 s after MR̅152 rises**, and SHED holds it until firmware clears it |
| E6 | SUP_OK stuck low | FFs clear, SHED held | dark, reported (`supply_path`) |
| E7 | DRV stuck / TPL5111 dead | no edges | no retry; `retry_wait_s` counts (no text); "retry timer fault" repair at T_RF (120 s, conditional on P-OC4) |
| E8 | Fast clock (R_EXT fault, runts) | retries every edge pair | off still ≥ 0.772 s (U152); with a branch fault this is a double fault, but the DP holds anyway because OFF ≥ 0.772 s > 300 ms |
| E9 | U140 Q_B stuck 0 | U124 clears on the first edge | as E8; "sync fault" diagnostic |
| E10 | U124 stuck OC_OK = 1 | U121 TRIP̅ input and U153 act per TRIP̅ pulse | off ≥ 0.772 s after each TRIP̅ release (U152): DP holds (single fault) |
| E11 | U124 stuck OC_OK = 0 / U121 stuck low / U152 RESET stuck low | branch off | dark, reported (`min_off_stuck` when OC_OK = 1 ∧ BRANCH_ON = 1 ∧ EN_LOST = 1 on every poll > 3 s) |
| E12 | Clock skew U140 / U124 | one net, short star | layout check (P-OC8) |
| E13 | MCU reset / hang | no firmware path | none |
| E14 | Pin-quiet | latch structural; GPIO23 BL_EN still pin-quiet | P-OC8 |
| **E15** | Partial V_SYS ramp (brown-in / brown-out) | Below V_POR RESET is undefined; U157 is unpowered (I_off) and the **100 k pull-down holds EN ≤ 0.10 V**; above V_POR TPS389001 holds RESET low while SENSE < V_IT [verify V_POR]; SUP_OK presets SHED | U90 EN low through any partial rail; first enable ≥ 0.772 s after V_SYS valid |
| **E16** | U152 stuck released (RESET high) | OC path still drops U90 through U121 → U157; off-time then rests on the FFs (≥ 1 DRV period) | single fault; DP's OFF horizon then rests on the 2-FF chain (TPL5111 period ≫ 0.3 s at any credible R_EXT); latent → P-OC8 |
| **E17** | Minimum-width TRIP̅ pulse | stretched to ≥ 12 µs at MR̅152 (≥ t_MRW); CT discharge completeness on that pulse is [verify] | off-time ≥ 0.772 s if CT discharges in 12 µs, else shorter for this pulse only; P-OC8 measures |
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

- **WIN starts at actual admission (finding 5).** The RC and the comparator are supplied from **BR_RDY** (an LVC push-pull output, high only when the U90 output is up), not from BRANCH_ON′. A retry's U152 hold (0.772–1.417 s) is spent with BR_RDY low, so WIN is not consumed before the branch is powered. The model's overlay (WIN from the actual U90 enable + 2 ms onset) now matches the circuit.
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
- **Onset.** U138 t_pd + U154 + gate charge are µs; U92 loop settle is [verify]. **Every state-D run bills the ceiling only from t_en + 2 ms** (R10ONSET), with full I_OS inrush in the first 3 ms. P-OC10 measures settle and fails if > 2 ms.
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
- **AC loss.** U94 EN has RUN_ON_AC, so the backlight is dark through any loss; after a return the relight is the §2.7 confirmation path (≤ 1.79 s held up, §2.11).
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

### 2.11 Precharge, bypass, re-arm and fail-dark latch (IR / BP block; findings 2, 3, 8)

```
                 ┌── R150 22 Ω ── R151 22 Ω (2512, 1 W each) ──────────────────────────────────┐
bridge (+) ──────┤                                                                              ├── bulk (C_bulk)
                 └── Q150a SUD50P06-15 ── Q150b SUD50P06-15 (P-FETs in series; each G-S 100 k ‖ 12 V zener Z150 / Z150b,
                         gate pulled down through its own 47 k to the CHAIN node) ────────────────┘
CHAIN ── Q151 2N7002 (gate BP_OK) ── Q156 2N7002 (gate PERM) ── Q157 2N7002 (gate VRA_B) ── GND      (bypass = BP_OK ∧ PERM ∧ VRA_B)

Q154 MMBT3906: E = bridge (+), B ──10 k── E, B ──30 k── bulk;  C ── 470 k ‖ 100 nF ── GND = SD node (rises fast, holds 35–80 ms)
U164 74LVC2G14 (Z152 rail): SD_OK = ¬SD (stretched release), SD_HI = SD

Z152 rail (logic that must not depend on the bulk): AC terminals ── D26 BAV70 (diode-OR) ── 22 k ── 4.7 µF ‖ BZX84C5V1 = 5.1 V
                   (decays ≈ 0.1 s after AC is removed; POR RC on the latch CLR̅ inputs)
U156a TPS3808G01 (VDD = Z152): SENSE = bulk × 30.9 k / (1 M + 30.9 k); RESET (OD) = VRA_A node (100 k to Z152, 100 nF to GND = POR)
U156b TPS3808G01 (VDD = Z152): SENSE = its own bulk divider;              RESET (OD) = VRA_B node (100 k to Z152)
PERM CLR̅ node = VRA_A node, wired-AND with VRA_B (D154 BAT54 + 10 k) and BP_OK (D155 BAT54 + 10 k)
VRA_DLY = VRA_A node through 10 k / 100 nF
U162a: PERM_CLK = VRA_DLY ∧ SD_OK      U162b: BP_CMD = BP_OK ∧ PERM → U123 bit 6; BP_DLY = BP_CMD through 10 k / 1 µF (≈ 10 ms)
U161a (SN74LVC74A, Z152): PERM:  D = 1, CLK = PERM_CLK, CLR̅ = PERM CLR̅ node, PRE̅ = 1
U163 LVC1G08 (Z152): BPF_CLK = SD_HI ∧ BP_DLY
U161b: BPF:  D = 1, CLK = BPF_CLK, CLR̅ = Z152 POR only, PRE̅ = 1;  Q = BPF → Q153 2N7002 gate (Q153 drain on LMR38020 EN)

U151 TPS389001DSER: VDD = Z151 5.1 V rail (47 k from the bulk, 1 µF); MR̅ tied to VDD; SENSE = PK node:
     AC terminals ── D25 BAV70 ── C150 68 nF C0G ── 261 k / 32.4 k 0.1 % ── SENSE ;  CT = 2 × 470 nF C0G in series
     RESET (OD, 100 k to Z151) = BP_OK
LMR38020 EN is held low by any one of: D150 (BP_OK = 0), D151 (PERM = 0), D152 (VRA_B = 0), Q153 (BPF = 1)
U155 LVC1G08: PRE_SHED = SUP_OK ∧ BP_OK → SHED latch preset (as rev 11)
```

**No single stuck element closes the bypass.** Closure needs Q151 (BP_OK: crest seen for T_bp), Q156 (PERM: bulk ≥ V_RA **and** R_PC current low) and Q157 (VRA_B: bulk ≥ V_RA on an independent supervisor) all on, and two series P-FETs. The buck needs all four EN holds released.

**Sequence (power-up, or AC return after > t_rst).**
1. AC appears. The Z152 rail rises in ≲ 20 ms; its POR RC holds PERM and BPF clear. BP_OK = 0 (U151 timing), PERM = 0, VRA_B = 0 until the bulk passes V_RA: the bypass is open and the buck is held off (D150, D151, D152).
2. The bulk charges through R_PC (41.5–46.5 Ω with tolerance and TCR, ±5.65 %). Line current is only the bulk charge plus I_UP 8.65 mA (C_IN 0.22 µF, PFB, crest detector, Z152) and I_LEAK ≤ 2.0 mA.
3. U151 releases BP_OK at **T_bp 0.193–0.354 s** after the crest is first seen. Bulk ≥ V_RA releases VRA_A / VRA_B.
4. **PERM sets only on VRA_DLY ∧ SD_OK**: the bulk is above V_RA and the R_PC voltage has stayed below V_SD for the stretch time (35–80 ms). V_SD = V_EB(on) × 4 = **1.76–3.47 V** across R_PC (MMBT3906 V_BE(on) 0.45–0.85 V over temperature [verify onsemi datasheet]).
5. BP_CMD = BP_OK ∧ PERM closes the bypass (V_GS 9.1–12 V) and releases the buck EN. **Closure ≤ 0.401 s** after the first crest (SD_OK at 33 VAC, slow corner; out §R).
6. Normal operation: V_RPC ≤ 5.6 A peak × 48 mΩ ≈ 0.27 V ≪ V_SD min, so SD stays low and BPF is never clocked.

**Loss.** The PK node decays below the U151 threshold (terminal crest ≈ 10.2 V) ≤ 31.8 ms after the last crest; with gate turn-off **t_rst ≤ 33.8 ms** (out §P). BP_OK falls: the bypass opens (Q151), the buck stops (D150), PERM is cleared (D155), SHED is preset (U155). The store carries V_SYS (§7). The next return is a full precharge and SD-gated closure.

**Sag recovery (lead ruling, F8).** U156a / U156b watch the **bulk**, not the crest: V_RA falling **13.37–13.83 V**, rising ≤ 14.11 V (TPS3808 2 % hysteresis [verify SBVS050]), latency ≤ 50 µs. Below V_RA: Q157 opens the bypass, D152 stops the buck, PERM is cleared (U156a, and D154 from VRA_B). When the line returns at any level up to 33 VAC, the bulk recharges through R_PC and the bypass recloses only when SD_OK says the bulk is near the crest. **Re-engagement is structural**: any sag that takes the bulk below V_RA re-inserts R_PC. A sag that keeps the bulk ≥ V_RA leaves the bypass closed; its recovery is bounded at **15.62 VA** at the threshold (bulk just above V_RA max, line to 33 VAC; out §G2). The 17.5 VAC bus minimum under load is 14.47 V (B10 / D) and 14.62 V (E2), above V_RA max 13.83 V (+0.64 V), so normal low-line operation does not re-arm. A low-low line step with no sag is not a contract event (lead ruling).

**Fail-dark latch (finding 2).** BPF sets when the bypass is commanded (BP_DLY: BP_CMD high ≥ 10 ms) and R_PC current is still high (SD_HI). It holds the buck off through Q153 **until AC is removed** (Z152 POR). It is on the AC-fed Z152 rail, so a decaying bulk, a store-backed V_SYS or an MCU reset cannot clear it. Cold start: Z152 POR clears it once per AC application, so a failed-open bypass gets one precharge and one ≤ 10 ms buck attempt per power-up, then stays dark. Normal closures cannot clock it: PERM (and therefore BP_CMD) is set only with SD_OK, every path that opens the bypass also clears PERM (D154, D155, U156a), and SD_OK guarantees R_PC current low for ≥ 35 ms before BP_CMD rises. Light-load failed-open that stays below V_SD: line current ≤ 83 mA (V_SD max / R_PC min), R_PC ≤ 0.32 W total. The unit keeps working through R_PC (latent; P-IR detects it by forcing load).

**Diagnostics (commanded vs conducting).**
- **Commanded:** BP_CMD (U123 bit 6).
- **Conducting:** the bus is present (LL_OK) with BP_CMD = 1. BPF = 1 means commanded but not conducting. It is not on U123; firmware infers it from BP_CMD = 1 ∧ RUN_ON_AC = 1 with the system on the store.

| Firmware sees for > 2 s | Cause | Action |
|---|---|---|
| RUN_ON_AC = 1 ∧ BP_CMD = 0 | `supply_path` (not commanded: detector, PERM or re-arm stuck) | `display_fault` + dark > 10 min repair |
| RUN_ON_AC = 1 ∧ BP_CMD = 1 ∧ on store (LL_OK = 0) | `supply_path` (commanded, not conducting: BPF latched or Q150 open) | as above; text: "power-cycle the thermostat at the breaker" |
| BP_CMD = 1 when RUN_ON_AC rises | "limiter bypass fault" | `display_fault` |

**First light after an AC return (finding 7, UX ≤ 2.0 s).** Out §R:

| Case | Sum | Result |
|---|---|---|
| V_SYS held up by the store | closure 0.401 + SHED clear poll 0.020 + first EN_LOST-clear poll 0.020 + epoch 1.30 + BL_EN / frame 0.050 | **1.79 s, pass** |
| V_SYS restarted (store empty) | closure 0.401 + buck soft start 0.020 + U152 power-up t_D max 1.417 + 0.020 + 1.30 + 0.050 | **3.21 s, FLAG to UX** |

The rail-restart case is a cold boot: the store has been run flat, no session exists, and U152's 0.77–1.42 s hold is the guaranteed minimum off-time doing its job. Proposal for UX: accept ≤ 3.3 s for a rail restart; keep ≤ 2.0 s for a held-up return. Closure at 0.401 s is under the 0.6 s flag.

**Single-fault table (P-IR inserts each).** VA figures are the out §F first-second bounds (worst line, 33 VAC).

| # | Fault | Effect | First-second VA | Class / diagnostic |
|---|---|---|---|---|
| IR-1 | One R_PC shorted | 22 Ω precharge; SD threshold scaled | **12.58** | latent → P-IR inrush scope |
| IR-2 | R_PC open | no precharge; bulk never reaches V_RA; buck held | precharge only, then dark | fail-dark, `supply_path` (not commanded) |
| IR-3 | Q150a **or** Q150b shorted | other FET still switches | 10.58 | latent → P-IR (V_SD of each FET at closure) |
| IR-4 | Q150a / Q150b open, Z150 / Z150b shorted, Q151 / Q156 / Q157 open | bypass never conducts → SD_HI with BP_CMD → **BPF latch, dark until AC removal** (or not commanded) | ≤ phase (a) + ≤ 15 ms of buck load through R_PC (i ≤ V′ / R_PC min 1.10 A): **≤ 12.5 VA** (hand arithmetic, disjoint intervals) | fail-dark, `supply_path` (commanded, not conducting) |
| IR-5 | Q151 shorted / U151 RESET stuck released / C_CT151 open or short | closure still needs PERM ∧ VRA_B (SD-gated) | 10.58 | detected if BP_CMD = 1 at RUN_ON_AC rise; else latent → P-IR |
| IR-6 | Q156 shorted / PERM stuck set / SD stuck low (SD_OK = 1) | closure at T_bp min, e_c from the worst-case ODE | 10.29 | latent → P-IR |
| IR-7 | Q157 shorted / U156b stuck released | PERM still SD-gated | 10.58 | latent → P-IR (sag insert) |
| IR-8 | U156a stuck released / D154 or D155 open | PERM still cleared by the other inputs and clocked only by SD_OK | 10.58 | latent → P-IR |
| IR-9 | D150, D151 or D152 open | buck still held by the other holds | 10.58 | latent → P-IR (EN probe) |
| IR-10 | SD stuck high / PERM stuck clear / U156a or U156b stuck asserted / U151 RESET stuck low / Z151 or Z152 short | bypass never commanded | precharge only, then dark | fail-dark, `supply_path` (not commanded) |
| IR-11 | BPF stuck set / Q153 shorted | buck held off | precharge only | fail-dark, `supply_path` |
| IR-12 | BPF stuck clear / Q153 open | no VA effect; a later failed-open bypass is then not latched (two faults) | — | latent → P-IR (force IR-4 with BPF observed) |
| IR-13 | One BAV70 half open (D25) | half-wave detection | possible release at low line → fail-dark | latent / fail-dark |
| IR-14 | Z152 rail lost (D26 / 22 k open) | PERM, BPF, U156 unpowered: PERM and VRA_B low → bypass open, buck held | precharge only, then dark | fail-dark, `supply_path` |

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

### 3.3 First second, short dips and sag recovery (findings 3 and 8; out §F, §D2, §G2)

**Method (conservative, no sampled maxima).** Any 200 ms window splits into two disjoint intervals: before the closure (phase a) and after it (phase b). ∫i² adds across them; I_UP is added at its peak (Minkowski).

- **Phase (a), before the closure.**
  - The buck is held off, so the only current is the bulk charging through R_PC.
  - The source never exceeds V′ = √2 V − 2 × 0.5 V.
  - So ∫i²R ≤ ∫i (V′ − v_c) ≤ ½ C_max V′² + V′ I_LEAK × 0.6 s, with R the smallest resistance in the precharge path.
  - This holds for **every source-connect phase, every initial bulk voltage (≥ 0) and any precharge timing**. No limiter accuracy or SOA enters it.
- **Phase (b), after the closure.**
  - The bulk starts e_c below V′.
  - **e_c is bounded by measurement:** PERM needs SD_OK, so at the closure V_RPC < V_SD max. That gives e_c ≤ V_SD max × R_path max / R_PC min + 2 (V_D max − V_D min) = **6.37 V** (one R_PC shorted: 7.86 V).
  - If the SD path is the failed element, e_c comes from the worst-case lower-bound ODE at T_bp min: **5.27 V**.
  - Excess recharge: √(½ C_max e_c² / R_min / 0.2).
  - Same-load steady state: the 5.1 VA single-fault value is billed in every row.
  - Load feedback: an ODE with the buck off below V_RA.
- **Stated assumption.** The excess line current of a trajectory that starts e_c low is bounded by its ½ C e_c² energy, compared with the same-load trajectory that starts full. **Sensitivity: 1.5 × the phase (b) steady term gives 13.5 VA for the intact path** (hand arithmetic from the out §F terms).

| Case | Bound (worst line, 33 VAC) | vs 16 normal / 17 fault / 16.5 target |
|---|---|---|
| **Intact** | **10.58 VA** (17.5 VAC 7.66; 20 VAC 7.2; 24 VAC 7.99; 26.4 VAC 8.56; 30 VAC 9.58) | +5.42 / — / +5.92 |
| **Worst single fault** (one R_PC shorted) | **12.58 VA** | — / +4.42 / +3.92 |
| Q150a or Q150b short; Q151, Q157, U151, U156a/b stuck released; one EN hold open | 10.58 VA | +6.42 / +5.92 |
| Q156 short, PERM stuck set, SD stuck low | 10.29 VA | +6.71 / +6.21 |
| Bypass failed open (IR-4): BPF latch after ≤ 15 ms of buck through R_PC | ≤ 12.5 VA (hand arithmetic) | +4.5 / +4.0 |
| Every other fault in the block | precharge only (phase a), then dark | fail-dark |

**Short dips (< t_rst 33.8 ms, bypass held).** At P_max 4.46 W and C_min the bulk stays ≥ 30.70 V. That is above V_RA max, so U156 does not re-arm. Recharge, same-load, feedback and I_UP give **≤ 12.35 VA** (+4.15).

**Sag recovery (lead ruling).**

| Case | Bound | vs 16.5 |
|---|---|---|
| Bulk stays ≥ V_RA (no re-arm): bypass closed, e₀ ≤ V′ − V_RA min + latency droop = 32.36 V, SHED set below V_LL | **15.62 VA** | **+0.88** |
| Bulk < V_RA, or crest lost > t_rst: re-armed; precharge then SD-gated closure | 10.58 VA | +5.92 |
| Single fault in one re-arm path | the other path still re-arms; or BPF latches dark (VA-safe) | ≤ 15.62 |

**What is not covered.** A double fault (both U156 paths) falls back to the crest-only release and is outside the bound. P-IR inserts each single fault.

**Pulse energy.** ½ C_max V′² = 0.41 J per precharge, split over two resistors: ≤ 0.21 J each over ≈ 5 τ = 90 ms. Back-to-back re-arms are limited by the sag rate. **The pulse rating is a [verify] hold**, checked by P-IR with 20 back-to-back cold starts at 33 VAC.

**Bypass resistance.** Two FETs in series give **60 mΩ** (R_DS(on) billed × 1.25 hot at V_GS 9.1 V). The sampled from-1 s check (out §S2) moves by less than 2 mVA: E2 3.0188, B10 3.1332, D 3.1752 VA.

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
| P-OC1 trip threshold | as rev 11, new divider | **537.5–566.5 mA** | VBUCK < 3.30 V |
| P-OC2 trip time / latch | as rev 11a, set-chain latency at 1.002 × trip max | latency ≤ 100 µs | — |
| **P-OC3 soak (release-blocking)** | as rev 11a (≥ 1000 enables per type, 0.2 / 0.5 ms glitches, camera); **the +2.7 % nuisance headroom is the reason this row gates release** | 0 trips; no garbage frame | any trip |
| P-OC4 retry timer | as rev 11a | healthy max recorded → T_RF; **every off ≥ 0.36 s after OC_OK rises** | off < 0.36 s |
| P-OC5 persistent-fault VA | as rev 11 | ≤ 5.1 VA from 1 s | > 5.1 VA |
| P-OC7 state D | as rev 11a, P_CAP 1.28 W | ≤ 3.25 VA | > 3.25 |
| **P-OC8 edge cases** | U90 EN pin with HOLD_OK or Q̅_L low (≤ 0.10 V); **minimum TRIP̅ pulse → L set → OFF measured**; U152A / U152B / L / U166 fault inserts; V_SYS slow ramp and brown-out to 1.0 V; both release orders; **U90 IN vs V_SYS during the ramp** | as stated | EN > 0.66 V with the hold asserted; U90 on < 0.36 s after a release |
| P-OC9 R96 drop | as rev 11 | ≤ 24 mV | V_SYS < 3.15 V |
| **P-OC10 WIN, ceiling and luminance** | as rev 11a, WIN from ISL_OK; **C99 voltage after 10 µs / 30 µs / 1 ms EN-low gaps with OUT retained**; photometer ≥ 250 cd/m² rest awake; **photodiode during sessions with max TX bursts: no burst-correlated dip > 5 %** | W per §2.0.5; dip ≤ 5 % | W < 100 ms after ≥ 24 µs off; dip > 5 % |
| P-OC11, P-OC12 | as rev 11a | as rev 11a | — |
| **P-IR precharge / bypass (rev 11b)** | as rev 11a, plus: **SD node voltage** (≤ 5.5 V) at 33 VAC cold start and at a TVS-level surge on the bench supply (isolated, current-limited); **bypass forced open after closure at zero / REST_DARK / max load** → dark, latched until AC removal; **TPS3808 t_assert at a 1 V/ms bulk ramp, 0.5 % overdrive** (≤ 1 ms); **Q162: LMR38020 EN forced high during precharge → no buck load before BP_DLYs**; CHAIN_A / CHAIN_B short to GND inserts; first light (photodiode) held up ≤ 2.0 s and rail restart ≤ 3.3 s | first second ≤ 16.5 VA; IR-4 dark at any load; t_assert ≤ 1 ms | > 17 VA; R_PC > 155 °C; SD > 5.5 V |
| P-LL-CHG, P-S2A, RAD-VA9 | as rev 11a; RAD-VA9 adds RADAR_EN during WIN → island stays off | as rev 11a | as rev 11a |

## 9. Apply touch list (after approval)

1. **Contract:** §8 / §11a rows for the §2.0 parts (U152A / B, U153, U157, U158, U159, U164, U166–U168, Q150a / b, Q151, Q153, Q154, Q156–Q163, Z150, Z150b, Z152–Z154, D150, D152, D154–D161, R150 / R151, C150, C99), removed U152 TPS389001 / U154 / U163 / Z151 / D151. Nets: TRIP̅, OC_OK, MR̅_A, RESET_A, RESET_B, HOLD_OK, Q̅_L, U90_EN, BR_RDY, ISL_OK, WIN, BP_OK, PERM, BP_CMD, BP_DLYs, BPF, SD, SD_HI, SD_OK, VRA_A, VRA_B, CHAIN_A, CHAIN_B, Z152. Trip divider R97 115 k / R98 90.9 k. P_CAP 1.28 W.
2. **Parts-selection:** §5 rows and the sourcing_risk list.
3. **BOM:** out §C rows.
4. **`energy-buffer.md`:** hold-up to 0.550 s after the return (S5).
5. **Bench delta:** §8 rows.
6. **Models:** `va_rev11c.py` + `va_rev11b.py` + `va_rev11a.py` + `va_rev11.py` + `va_rev10.py` + `vadp.py`.

## 10. Open items and [verify]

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
- **State D omits the Q162 loss** (≈ +1.5 mVA, from S3): the W-floor row k drops from +52.0 to ≈ +50.5 mVA, still ≥ 50. Row w (3 ms glitch, +59.1) is carried from rev 11, not re-run.
- **DP 4.8249 VA is a model estimate** (finite grid, 100 µs latency billed); P-OC2 / P-OC5 measure.
- **Stock:** §5 sourcing_risk list, especially TPS3808G01 (4 per unit, LCSC 0). Nothing ordered.
- **[verify] datasheet holds:** SI2309CDS R_DS(on) and Q_g; SUD50P06-15 Q_g 60 nC; BSS123 V_GS(th) / R_DS(on) at 4.4 V; MMBT5401 V_BE(on); BZX84C4V7LT1G V_Z at the rail current; R_PC 2512 pulse rating; TPS2553 V_IL; LVC1G74 PRE̅ / CLR̅ widths; U92 settle; TVS_in V_C.
- **Not covered:** nothing here is measured, and it is not an electrical-safety claim.
