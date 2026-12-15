# CR-3 H-VA-FAULT plan rev 11a: fixes by design (hard EN gate, resistor precharge with a series bypass chain, bulk re-arm, fail-dark latch, WIN and radar from actual admission)

**Status: plan, not applied; awaiting review (parts reviewer and UX).** Written 2026-12-14 PT.

Rev 11a folds three inputs into rev 11 (5d70c27):
- the lead's rulings on rev 11 (#8 7723398513);
- the UX approval conditions (#8 7723430152);
- the parts-review RETURN of rev 11 (#8 7723459893, F1–F9). The lead asked for these to be fixed **by design, not by proof**.

Where a rev 11 finding came from a circuit that could not guarantee what the model scored, rev 11a changes the circuit so that the scored behaviour is structural. The models then only bill it.

| Input | Rev 11a | Where |
|---|---|---|
| F1: U152 cannot override U121 at U90 EN (two 10 k legs give ≈ 1.65 V) | **U157 LVC1G08: U90 EN = BRANCH_ON′ ∧ HOLD_OK** (HOLD_OK = U152 RESET), 100 k pull-down on EN. The EN pin is driven by one push-pull output: **≤ 0.10 V whenever the hold is asserted, vs V_IL 0.66 V: +0.56 V** at worst-case tolerances. No divider. MR̅152 gets a ≥ 12 µs stretcher (BAT54 + 100 k + 100 pF), so every TRIP̅ pulse meets t_MRW | §2.2, out §A |
| F2: failed-open bypass not latched dark; U151 SENSE 5.9 V at 33 VAC | **BPF latch** (U161b, on the Z152 rail fed from the AC terminals, not from the bulk): bypass commanded ∧ R_PC current high for ≥ 10 ms → BPF set → Q153 holds LMR38020 EN low **until AC is removed** (Z152 POR). A decaying bulk or a store-backed V_SYS cannot clear it. Crest divider **261 k / 32.4 k: SENSE ≤ 5.14 V** at 33 VAC (≤ 5.5 V) | §2.11, out §P |
| F3: first-second bound rests on premises (98 % of the simulated value, assumed post-closure 5.1 VA, 15.65 sampled for the faults, TPS26600 accuracy at 33.2 k) | **U150 TPS26600 removed.** Precharge through **R_PC 2 × 22 Ω 2512** (a resistor has no limit accuracy, SOA mode or fast-trip). The bypass closes only when the bulk is near the crest by **measurement**: PERM is clocked only when the R_PC current is low (Q154 sensor, SD_OK). **Analytic bound per single fault, all line levels, any source-connect phase and any initial bulk: intact 10.58 VA, worst single fault 12.58 VA (one R_PC shorted)** vs 16 VA normal / 17 VA fault / 16.5 VA target | §2.11, §3.3, out §R, §F |
| F4: DP 5.0259 is a model estimate; absorbing OFF invalid with the F1 circuit; 20 µs latency is an allowance | Absorbing OFF is now structural (U157 hard gate + U152 t_D ≥ 0.772 s). **5.0259 VA is labelled a model estimate.** Latency sensitivity: **100 µs billed** (5× the rev 11 allowance), DP re-run at τ max (out §BL). P-OC2 / P-OC5 measure | §3.2 |
| F5: WIN starts on BRANCH_ON′ (upstream of U152), so a retry can use up WIN before EN rises | **WIN is timed from BR_RDY** = U159 Schmitt on the **U90 output** (actual admission), not from the command. A retry can no longer consume WIN. The no-ceiling rows (3.22919 VA) are now reachable only with a WIN-path failure (single fault) | §2.5, §3.4 |
| F6: island-on 3 ms not shown to be single-fault-only | **ISL_OK = U90_EN ∧ BR_RDY** (U158 LVC1G08) is U117's CLR̅. Every U90-off path (BRANCH_ON, OC_OK, TRIP̅, U152, U90's own limit or thermal shutdown, a supply glitch) drops EN or the output, so it clears U117 and the island stays off until a fresh firmware RADAR_EN edge. Island-on short gaps need U117 or U158 to fail (single fault) | §2.4 |
| F7: an EN-low pulse between polls can be missed; 1.76 s omits U152 on a rail restart | **U160 sticky bit EN_LOST**: PRE̅ = ISL_OK, cleared by STAT_LD (read, then clear). Any disable between polls restarts the epoch. First light: **1.79 s with V_SYS held up; 3.21 s after a rail restart (store empty): flagged to UX** | §2.7, §2.11 |
| F8 / lead ruling: re-arm on bulk voltage, not crest only; worst case just above the threshold ≤ 16.5 VA | **U156a / U156b TPS3808G01** on the bulk, on separate nodes: V_RA falling 13.37–13.83 V. Below V_RA the bypass opens (Q157, and PERM is cleared) and the buck stops (D152). **Just above V_RA: 15.62 VA (+0.88)**; re-armed: 10.58 VA. The limiter re-engages on any sag that takes the bulk below V_RA | §2.11, §3.3, out §G2 |
| F9: sourcing, 2N7002 drive check, scenario G | Q151 / Q153 / Q156 / Q157 are **2N7002,215** (V_GS ≥ 4.7 V vs V_GS(th) max 2.5 V). Thin parts are listed for #10 `sourcing_risk`. **`rework.out.md` now carries the scenario-G superseded note in the file** | §5, out §Q |
| Lead: 2N7002 check, cost, scenario G | as F9; cost table §5 with cost-down candidates | §5 |
| UX 1a / 1b | No "retry delayed" text at 70 s; only a neutral **`retry_wait_s`** attribute. 120 s "retry timer fault" repair stays, **conditional on P-OC4** (healthy max ≤ 100 s, else threshold = 1.2 × measured healthy max) | §4, §6 |
| UX 2a–2c | **0.2 and 0.5 ms supply glitches at max backlight and max TX** added to P-OC3 (0 trips); **no garbage frame** after a glitch (bench ride-through, or firmware verify / redraw), camera-checked; a **radar restart after a glitch is off by rule** (not counted toward RADAR_FAULT) | §4, §6, §8 |
| UX: does P_CAP 1.28 W limit the display on C-wire units (Sun Peaks)? | **Yes, the line cap applies at the R/C terminals for every unit**, C-wire or not (the 3.25 VA normal limit is on the transformer). Line-only, minimum panel: **rest awake 257 cd/m² ≥ the 250 floor**; with max TX bursts 166 cd/m² (store-assisted above V_RES). No change proposed; raising P_CAP on C-wire units needs a lead / Stefan ruling on the 3.25 VA limit | §3.5 |

All rev 11a numbers come from `hardware/power/va_rev11a.py` (imports `va_rev11.py` and through it `va_rev10.py`, `vadp.py`, `rework.py`). The output is `hardware/power/va_rev11a.out.md`, assembled from CI run [49469581867](https://github.com/sslivins/thermostat/actions/runs/49469581867) (green) at commit fe6348a (job `rev11a`, 4 matrix jobs, Python 3.12.8, numpy 2.1.3, numba 0.61.0). `rework.out.md` is regenerated by the same run. builder.mi (`hw-elec-r11a-*` containers) was used for quick checks only. The rev 11 job is now dispatch-only (`which = rev11`), so `va_rev11.out.md` stays reproducible. State-D, DP and boot figures not changed by rev 11a are carried from `va_rev11.out.md` (CI 49457690430 @ c607108). **These are calculations, not measurements.**

- **Rulings applied:** #8 7708897687 (basis S1r + S2a + S3 + ceiling); #8 7679578140 (O2); Q-R18 (#8 7681802664); the single-fault margin ruling; the rev 11 change-of-approach ruling; #8 7723398513 (line steps, sag recovery, cost, stock, scenario G, datasheet holds).
- **Earlier revisions:** rev 1 4f04e02 … rev 8 9f6acbc; rev 9 0253714; rev 10 7cf9eb7; rev 10b 749ab35; rev 11 5d70c27 (#8 7723388538). Sections that do not change are carried here unchanged in substance.
- **Baseline:** branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft). Nothing in the interface contract, parts-selection, the BOM or the bench delta changes until the lead approves this plan.

**H-VA-FAULT stays open** until the bench rows in §8 pass. P-CAP3-R, the release-blocking P-OC3 soak and the Gate 2b holds are unchanged. Datasheet unknowns are pre-freeze holds (lead ruling) and are not closed by arithmetic here.

## 0. Answers

### 0.1 Parts review #8 7723459893

| # | Accept-when (reviewer) | Rev 11a |
|---|---|---|
| **1 (blocker)** | Dominant hardware OFF at EN; justified minimum off after a valid set (pulse capture, CT initial state, partial rails, stuck-clear latch); both release orders; real EN / current; 31–93 s nominal; 70 / 120 to UX | **U157 AND gate** drives EN (≤ 0.10 V vs V_IL 0.66 V). **Pulse capture:** MR̅152 = OC_OK ∧ TRIP̅ through U153, then a BAT54 / 100 k / 100 pF stretcher, so any TRIP̅ low ≥ the LVC t_pd is ≥ 12 µs at MR̅ (t_MRW 1 µs). **CT initial state:** t_D 0.772–1.417 s is from CT discharged; CT is discharged by U152 while MR̅ is low, and the shortest TRIP̅ (stretched to 12 µs) is billed with CT not fully discharged as **[verify SBVS339A CT discharge]** (pre-freeze hold, P-OC8 E17). **Partial rails:** below V_POR RESET is undefined, so U157 (powered from V_SYS, I_off) and the **100 k EN pull-down** set EN; with V_SYS < 1.65 V EN ≤ 0.10 V (out §A). **Stuck-clear latch (E10):** OC_OK stuck 1 → each TRIP̅ pulse still drives MR̅152 low → ≥ 0.772 s. Both release orders traced (E5). 31–93 s stays **nominal**. 70 / 120: UX ruled (1a / 1b, §4) |
| **2 (blocker)** | Sustained fail-dark for IR-4 (cold start, slow decay, store-backed rails); U151 MR, SENSE range, zener rail / load, BP_OK thresholds, loaded transitions; commanded vs conducting | **BPF latch on an AC-fed rail** (§2.11): set when the bypass is commanded and the R_PC current stays high ≥ 10 ms; holds the buck off until AC is removed. Cold start: one attempt per AC application (Z152 POR clears it), bounded by phase (a). Slow bulk decay and a store-backed V_SYS cannot clear it (BPF is not on either rail). **U151 MR̅ tied to its V_DD** (Z151); **SENSE ≤ 5.14 V** at 33 VAC; Z151 / Z152 rail loads stated; BP_OK thresholds out §P. **Commanded vs conducting:** U123 bit 6 is now **BP_CMD** (commanded); conducting is inferred from the bus (LL_OK) and latched by BPF; P-IR scopes Q150 V_SD (conducting) against BP_CMD. Datasheet holds stay open |
| **3 (blocker)** | Conservative envelope for the intact path and each stuck / open case; windows across closure, source-connect phase, limiter accuracy / SOA, initial state; 16 / 17 / 16.5 | **No eFuse.** Phase (a): ∫i²R ≤ ½ C_max V′² + leakage, **independent of the source-connect phase, the initial bulk voltage and the precharge timing**. Phase (b): closure error e_c bounded by the **measured** R_PC current (SD-gated) or by the worst-case ODE where SD is the failed element. Table per single fault (out §F, §3.3): **intact 10.58 VA**, **worst single fault 12.58 VA** (one R_PC shorted); every row ≤ 16 VA normal and ≤ 16.5 target. R_PC pulse energy ≤ 0.21 J per resistor per precharge **[verify pulse rating]** (P-IR). The post-closure steady term (5.1 VA billed in every row) is a stated comparison assumption; at 1.5× that term the intact bound is 13.5 VA |
| 4 | Close the off path and the trip / timing envelope; bound the remaining variation or a looser envelope; keep 5.026 labelled a model estimate otherwise | OFF path closed by F1's U157. **5.0259 VA is a model estimate** (grid over-approximation, not a proof). Latency: **100 µs set-chain latency billed** in a DP re-run (out §BL): **5.0363 VA (+63.7 mVA)**. P-OC2 measures the set latency at grazing overdrive; P-OC5 the VA |
| 5 | Align WIN to actual admission, or score late / absent WIN as normal; companion race / timeout; loaded U92 settle in P-OC7 / 10, RAD-VA9 | **WIN from BR_RDY** (U90 output Schmitt). The physical WIN now starts when the branch is actually powered, which is what the state-D model overlays. The no-ceiling rows are reachable only with a WIN failure (single fault, 5.1 VA). Frame-start race / timeout and the loaded U92 settle are added to P-OC7, P-OC10 and RAD-VA9 |
| 6 | Bound CLR and the actual switch; prove every other normal path is long-off or clears U117 | **U117 CLR̅ = ISL_OK = U90_EN ∧ BR_RDY** (U158). Every path that turns U90 off either drops U90 EN (BRANCH_ON, OC_OK, TRIP̅, U152 through U157) or drops the U90 output (U90's own limit, thermal shutdown, VBUCK sag): both clear U117. A pulse too short to meet the LVC CLR̅ width cannot turn U90 off. Island-on short gaps need U117 / U158 failed (single fault; 3.22289 VA ≤ 5.1) |
| 7 | Capture every event that resets the epoch, or a UX exception; valid-rail vs restarted-rail first light | **U160 EN_LOST** sticky (PRE̅ = ISL_OK; read-then-clear on STAT_LD): any U90 disable or output loss between polls is seen at the next poll. First light **1.79 s** (V_SYS held up), **3.21 s** (rail restart, includes U152 power-up t_D 1.417 s): the second is flagged to UX |
| 8 (11a) | Limiter re-engages on the ruled bulk threshold; worst case just above it ≤ 16.5 | **U156a / U156b on the bulk**, V_RA 13.37–13.83 V falling; re-engagement shown (PERM re-sets only on VRA_DLY ∧ SD_OK). Just above V_RA **15.62 VA**; a single fault in either re-arm path leaves the other working |
| 9 | Sourcing to #10; 2N7002 drive; scenario G note; cost | §5 (sourcing_risk list, 2N7002 out §Q), `rework.out.md` note, cost +6.50 USD per unit at qty 100 vs rev 11 |

### 0.2 UX conditions (#8 7723430152)

| # | Condition | Rev 11a |
|---|---|---|
| 1a | No "retry delayed" text at 70 s; neutral `retry_wait_s` attribute only | FW-OC-REPORT (§4): `retry_wait_s` counts seconds since OC_OK fell; no text, no repair, no notification below the fault threshold |
| 1b | 120 s repair, conditional on P-OC4 | "retry timer fault" repair at **T_RF = 120 s if P-OC4's healthy max ≤ 100 s, else 1.2 × the measured healthy max** (a build-time constant set from P-OC4) |
| 2a | 0.2 and 0.5 ms glitches at max backlight / TX in the soak, 0 trips | P-OC3 rows added (§8) |
| 2b | No garbage frame after a glitch (bench ride-through or firmware verify / redraw), camera-checked | FW-PANEL-VERIFY (§4): after EN_LOST with the panel lit, firmware reads the panel status within one poll; if the read fails or shows a reset, BL_EN goes low, the panel is re-initialised and the frame redrawn, then BL_EN returns. P-OC3 camera check (§8) |
| 2c | Radar restart after a glitch is off by rule | FW-RADAR-S3 (§4): a restart after ISL_OK fell (glitch, shed, trip) is off by rule, not counted toward RADAR_FAULT |
| C-wire | Does P_CAP limit the display on C-wire units? | Yes; rest-awake 257 cd/m² ≥ 250 floor (§3.5) |

### 0.3 UX-visible changes from rev 11 (for UX)

| Change | Effect |
|---|---|
| First light after AC return | **≤ 1.79 s** with V_SYS held up (rev 11 1.76 s; the SD-gated closure is ≤ 0.401 s). **≤ 3.21 s after a rail restart** (store empty, U152 power-up hold 1.417 s): **FLAG, needs UX disposition**; proposal: accept for a rail restart (no session exists, the store has been empty) |
| Bypass-failed-open fault | Display dark until AC is removed (power cycle at the breaker); HA `display_fault` cause `supply_path`, "dark > 10 min" repair |
| Retry wait | `retry_wait_s` attribute, no text (UX 1a) |
| After a supply glitch | Panel verified, and if needed redrawn with the backlight off (UX 2b); radar restart off by rule (2c) |

## 1. Summary

| Item | Rev 11a result (calculated) | Requirement |
|---|---|---|
| First second, intact path (power-up or AC return > t_rst; any source phase, any initial bulk) | **≤ 10.58 VA** analytic, worst at 33 VAC (17.5 VAC 7.66; 24 VAC 7.99) | ≤ 16 normal; ≤ 16.5 target |
| First second, worst single fault (one R_PC shorted) | **≤ 12.58 VA** | ≤ 17 fault; ≤ 16.5 target |
| Short dips < t_rst 33.8 ms (bypass held) | **≤ 12.35 VA** | ≤ 16.5 |
| Sag recovery, bulk just above V_RA | **≤ 15.62 VA (+0.88)**; re-armed 10.58 | ≤ 16.5 |
| Persistent single fault from 1 s (DP) | **5.0259 VA at τ max (model estimate)**; 100 µs latency sensitivity **5.0363 VA (+63.7 mVA)** | ≤ 5.1 VA |
| State D, design points | retry p 3.1715 (+78.5 mVA); boot / DU8 / AC return h 3.1707 (+79.3); W at the UX floor k 3.1980 (+52.0); 3 ms supply glitch w 3.1909 (+59.1); 60 mΩ bypass D 3.1752 (+74.8) | ≤ 3.25; ≥ 50 mVA |
| Boot state E2 (BT1 charging, radar off) | **3.0188 VA (+231.2 mVA)** with the 60 mΩ bypass; rework.out 3.022 (+228) | ≤ 3.25; ≥ 50 mVA |
| U90 EN with the hold asserted | **≤ 0.10 V** vs V_IL 0.66 V (**+0.56 V**) | ≤ V_IL with margin |
| U151 SENSE at 33 VAC | **≤ 5.14 V** | ≤ 5.5 V |
| Crest hold at 17.5 VAC between crests | **+2.10 V** above the threshold max | > 0 |
| Loss re-insertion t_rst | **≤ 33.8 ms** | — |
| Bypass closure after AC is first seen | **≤ 0.401 s** (max of T_bp 0.354 s and SD_OK 0.401 s at 33 VAC, slow corner) | ≤ 0.6 s UX flag |
| 17.5 VAC bus minimum vs V_RA fall max 13.83 V | E2 14.62 V (+0.79); B10 / D 14.47 V (+0.64) | > 0 (no false re-arm) |
| Trip current | 565.0 / 581.6 / 598.5 mA (rev 11) | max ≤ 600 mA |
| Nuisance headroom at τ min | +7.1 % (rev 11) | > 0; P-OC3 |
| Minimum off after any trip | **0.772–1.417 s** (U152, now dominant at EN) | ≥ 0.3 s |
| First light after AC return | **1.79 s** held-up V_SYS; **3.21 s** rail restart (UX flag) | ≤ 2.0 s (UX) |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **+154.21 / +77.11 / +43.71 / +27.79 USD; vs rev 8 +91.52 / +45.76 / +31.11 / +20.85; vs rev 11 +35.98 / +17.99 / +10.02 / +6.50** | — |
| Unique external parts | 90 → **115** (rev 11 109); added parts 64 (rev 11 40); added joints 337 | — |

## 2. Circuit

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

### 3.1 No nuisance trip

| Case | Filtered peak at τ min 29.761 ms | Headroom to trip min 565.0 mA |
|---|---|---|
| N2–N5, inrush separated and swept (worst N3, d 12 ms) | **527.4 mA** (P_CAP 1.30; ≤ at 1.28) | **+7.1 %** |
| S1 (every throttle settle 19 ms, sensitivity) | 547.1 mA | +3.3 % |
| S2 (stress) | 515.0 mA | +9.7 % |

P-OC3 (≥ 1000 enables per type, 0 trips) stays release-blocking.

### 3.2 Persistent single fault from 1 s: DP (finding 4)

The model and run are unchanged from rev 11 (`vadp.py`, rows 09–12 of CI 49457690430): the adversary chooses the branch current at every step, a grazing action sits just below the trip, I_th max is 598.5 mA, and τ min and τ max are run separately.

| τ | Worst DP value | Margin to 5.1 |
|---|---|---|
| τ min 29.761 ms | 5.0147 VA | +85.3 mVA |
| τ max 30.641 ms | **5.0259 VA** | +74.1 mVA |
| **τ max, 100 µs set-chain latency** (I_th + 1.5 mA, out §BL) | **5.0363 VA** (worst of 03-BL-a 5.0346 / 04-BL-b 5.0363; model estimate) | +63.7 mVA |

- **OFF is absorbing, by design.** After any set, U157 holds EN low until U152's t_D (≥ 0.772 s) has run (§2.2). That is longer than the DP's 300 ms horizon. The rev 11 objection was that U152 could not override U121 at EN; it now can.
- **Status of the number.** **5.0259 VA is a model estimate**: a value iteration on a finite grid with bilinear interpolation. It is not claimed as an upper bound on the continuous system.
- **Latency.** TLV1821 gives t_pd only as typical. The BL row bills **100 µs**, which is 5× the rev 11 allowance, at the largest DP slope. P-OC2 measures the set latency at grazing overdrive (1.002 × trip max); P-OC5 measures the VA.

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
| AC loss (backlight dark, U94 EN has RUN_ON_AC) | system hold-up from t_rst ≤ 33.8 ms to the closure ≤ 0.401 s after the return (store; S5) |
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

Stock and reference prices come from the JLC / LCSC public library, captured 2026-12-14 PT. They are in `hardware/bom/evidence/jlc-r11a.json` and `jlc-r11a2.json` (README rows). They are reference prices, not a purchase path; franchised stock was not re-verified this round. Rev 11 rows are carried. **Nothing has been ordered.**

| Ref | Part | Role | LCSC stock / p10 / p100 (USD) | Flag |
|---|---|---|---|---|
| R150, R151 | UNI-ROYAL **25121WF220JT4E** 22 Ω 5 % 2512 1 W | R_PC precharge | C118189: 47,206; 0.033 / 0.026 | pulse rating [verify]; billed ±5.65 % |
| Q150a, Q150b | Vishay **SUD50P06-15-GE3** (DPAK) | bypass, in series | C141584: 3,159; 2.94 / 2.36 | largest line |
| Q151, Q153, Q156, Q157 | Nexperia **2N7002,215** | bypass chain; BPF buck hold | C65189: 920,887; 0.016 | drive shown (out §Q): V_GS ≥ 4.7 V vs V_GS(th) ≤ 2.5 V; V_DS ≤ 46.7 V vs 60 V (**+13.3 V; no surge margin beyond the line TVS: flag**) |
| Q154 | onsemi **MMBT3906LT1G** | R_PC current sensor | C53444: 388,379; 0.018 | V_BE(on) range [verify] |
| U156a, U156b | TI **TPS3808G01DBVR** (existing line +2) | bulk re-arm | **LCSC TI stock 0** | **sourcing_risk** |
| U161 | TI **SN74LVC74APWR** | PERM, BPF | C350561: 2,227; 0.31 / 0.23 | **sourcing_risk (thin)** |
| U162 | TI **SN74LVC2G08DCUR** | PERM clock, BP_CMD | C91875: 6,260; 0.41 / 0.32 | — |
| U159, U164 | Nexperia **74LVC2G14GW,125** | BR_RDY; SD_OK / SD_HI | C6085: 23,404; 0.12 / 0.10 | the SN74LVC2G14 hit is TECH PUBLIC: not used |
| U157, U158, U163 | SN74LVC1G08DBVR (existing line +3) | EN gate; ISL_OK; BPF clock | existing | — |
| U160 | SN74LVC1G74DCUR (existing line +1) | EN_LOST | existing | — |
| D151–D155 | Nexperia **BAT54,215** | EN holds, MR̅ stretcher, PERM CLR̅ wired-AND | C85084: 18,689 | BAT54 thin flag carried for D150 / D22 line |
| Z150, Z150b | BZX84C12-7-F | Q150 V_GS clamps | 233 | **sourcing_risk (thin)** |
| Z151, Z152 | BZX84C5V1-7-F | U151 rail; Z152 logic rail | C124209: 5,341 | — |
| D25, D26 | Nexperia BAV70,215 | crest detector; Z152 diode-OR | C2501: 645,447 | — |
| U151, U152 | TI TPS389001DSER | crest supervisor; min-off one-shot | 115 | **sourcing_risk (thin)** |
| C150 | Murata **GRM3195C2A683JA01D** 68 nF C0G 100 V | C_PK | C20879544: 5,549; 0.37 / 0.28 | — |
| Q98 | Diodes DMG1012T-7 | ceiling switch | 41,501 | — |
| MISC37 | crest divider 261 k / 32.4 k 0.1 %, C_IN 0.22 µF 100 V, gate resistors, rails, U156 dividers 1 M / 30.9 k 0.1 %, Q154 10 k / 30 k, stretch 100 nF + 470 k, delay RCs, PERM CLR̅ 2 × 10 k, MR̅152 100 k + 100 pF, U90 EN 100 k pull-down, U159 1 k, decap | passives | est. 0.35 / 0.22 | estimate |
| removed | U150 TPS26600, BSS123 ×2, R_ILIM, UVLO / OVP dividers, Q152 RC | — | — | — |

**#10 `sourcing_risk` list:** TPS3808G01 (LCSC TI 0), SN74LVC74APWR (2,227), TPS389001DSER (115), BZX84C12-7-F (233), SN74LVC1G17DBVR (existing U154 line, TI 2), and the carried C96, REF3125 ×2 and BAT54 flags.

**Cost** (frozen estimator, live `bom-v0.csv`; out §C, CI):

| Build | qty 1 | qty 2 | qty 10 | qty 100 | unique ext. | added parts |
|---|---|---|---|---|---|---|
| rev 8 | +62.69 | +31.34 | +12.60 | +6.95 | 105 | 26 |
| rev 11 | +118.24 | +59.12 | +33.69 | +21.29 | 109 | 40 |
| **rev 11a** | +154.21 | +77.11 | +43.71 | +27.79 **115** | 64 |
| **rev 11a − rev 8** | +91.52 | +45.76 | +31.11 | +20.85 | |
| rev 11a − rev 11 | +35.98 | +17.99 | +10.02 | +6.50 | |

Most of the rise is per-line setup at qty 1–10 (new lines: R_PC, MMBT3906, LVC74A, LVC2G08, LVC2G14, 68 nF) and the second SUD50P06 at qty 100. **Cost-down candidates for the production pass (not chosen now):**
1. One P-FET in a cheaper package (SOT-223, −60 V, ≤ 50 mΩ), with the series redundancy moved to the logic chain (≈ −2.4 USD).
2. A dual supervisor in place of U156a / U156b (one line and part).
3. Merge U157 / U158 / U163 into one LVC3G08-class part, and U159 / U164 into one hex Schmitt.
4. Drop U156b: a single re-arm path, with the crest-only release as fallback (needs a reviewer ruling on single-fault coverage).
5. Replace the two TPS389001s with RC + Schmitt timers, if their datasheet limits are acceptable.

## 6. UX conditions → rules and tests

| UX condition | Implementation | Test |
|---|---|---|
| No flash on a retry; light only after the confirmation | BL_HOLD + FW-BL-HOLD (EN_LOST epoch) | P-OC11 |
| Retry lights only with a live session; session rules; sleep timer paused while dark | FW-BL-HOLD | P-OC11, P-IR |
| HA `display_fault`, `trips_24h`, `last_trip_context`; repair ≥ 3 / 24 h or dark > 10 min | FW-OC-REPORT | P-OC12 |
| **1a: no "retry delayed" text; neutral `retry_wait_s`** | FW-OC-REPORT | P-OC12 |
| **1b: 120 s "retry timer fault" repair, conditional on P-OC4** (healthy max ≤ 100 s, else × 1.2) | FW-OC-REPORT T_RF, E7 | P-OC4, P-OC8, P-OC12 |
| Relight-retrip rules a–e | FW-BL-HOLD / FW-OC-REPORT | P-OC11 |
| First light after AC return ≤ 2.0 s | 1.79 s held up; **3.21 s rail restart: FLAG** | P-IR |
| Permanent dark → own cause + dark > 10 min repair | `supply_path` (two forms), `min_off_stuck` | P-IR, P-OC8 |
| Presence never `away` during a trip | island not on the latch; hold ≤ 1.006 s | RAD-VA9 |
| **2c: radar restart after a glitch, shed or trip is off by rule** | FW-RADAR-S3 | RAD-VA9 |
| Ceiling on every enable ≥ 100 ms | WIN from BR_RDY ≥ 796 ms; exception: BR_RDY low < 0.5 ms → W 0–347 ms (UX accepted in rev 11) | P-OC10 |
| ≥ 1000-enable soak, 0 trips; **2a: 0.2 / 0.5 ms glitches at max BL and max TX** | P-OC3 | P-OC3 |
| **2b: no garbage frame after a glitch** | FW-PANEL-VERIFY, or a bench-shown ride-through | P-OC3 (camera) |
| S2a blanks only below V_RES; rate limits; DU1 / DU8 40 cd/m² | STORE_OK gate + FW-S2A-RATE | P-S2A |
| Line-only floor 250 cd/m² (C-wire units included) | 257 at rest awake (§3.5) | P-OC10 photometer |

## 7. What depends on the store S5 (#9)

**Store-dependent:**
- V_RES and the STORE_OK threshold / hysteresis.
- The cutoff stack and ESR.
- The boost covering the step above V_RES.
- **Hold-up duty: the store carries the system from t_rst ≤ 33.8 ms into a loss until the closure ≤ 0.401 s after the return.** Rev 11 had 26.6 ms / 0.354 s.
- The hang debit above V_RES.
- FW-LL-CHG's effect on BT1 charging.
- The first-light split (held-up vs rail restart, §2.11).

**Handed to #9:** the STORE_OK cutoff at end-of-life capacitance / ESR, and hold-up from t_rst to return + 0.401 s at the worst system load.

**Store-independent:** T2, the retry and U152, U157, the precharge / bypass / re-arm / BPF block, the first-second, short-dip and sag bounds, the DP, WIN, the ceiling and state D. None of them credits the store.

## 8. Bench rows (to add at apply; none run)

| Row | Procedure | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | as rev 11 | 565.0–598.5 mA | VBUCK < 3.30 V |
| P-OC2 trip time / latch | as rev 11, + **set-chain latency at 1.002 × trip max** (scope TRIP̅ vs filter crossing) | one set per step; latency ≤ 100 µs | — |
| **P-OC3 soak (release-blocking)** | ≥ 1000 enables per type, worst corner, max BL, 21 dBm, radar running; **+ 1000 × 0.2 ms and 1000 × 0.5 ms VBUCK-side supply glitches at max BL and max TX** (UX 2a); **camera on the panel** (UX 2b) | **0 trips; no garbage frame lit** | any trip; any lit corrupt frame |
| P-OC4 retry timer | as rev 11 | healthy maximum recorded → sets T_RF (UX 1b); every off ≥ t_rel + 0.772 s | off < 0.77 s after release |
| P-OC5 persistent-fault VA | as rev 11 | ≤ 5.1 VA from 1 s | > 5.1 VA |
| P-OC7 state D | per enable type, real frames and TX, P_CAP 1.28 W; **+ enable during a companion frame-start race and the 1.3 s timeout; adverse loaded U92 settle** | ≤ 3.25 VA | > 3.25 |
| **P-OC8 edge cases** | rev 11 rows, + **U90 EN pin voltage with U152 asserted and U121 high (≤ 0.10 V)**, **E17 minimum TRIP̅ pulse (stretched 12 µs) → off-time measured with CT partly discharged**, V_SYS slow ramp and brown-out to 1.0 V (EN pin ≤ 0.10 V), both release orders | each as stated | U90 EN > 0.66 V with the hold asserted; U90 on < 0.77 s after a release |
| P-OC9 R96 drop | as rev 11 | ≤ 24 mV | V_SYS < 3.15 V |
| **P-OC10 WIN and ceiling** | W from **BR_RDY** after a retry (no WIN consumed during the U152 hold), from cold and after 0.2 / 0.5 / 1 / 3 / 10 ms / 1 s off; U154 V_OH loaded; Q98 V_GS; step at the U92 tap; **U92 settle (loaded, adverse)**; photometer at P_CAP (≥ 250 cd/m² rest awake) | W per §2.5; step ≥ 100 mW; settle ≤ 2 ms | W < 100 ms after ≥ 3 ms off |
| P-OC11 no flash | rev 11 + **EN_LOST**: a 1 µs U90 EN low pulse between polls restarts the epoch | no light before 65 clean polls | light before confirmation |
| P-OC12 reporting | `retry_wait_s` (no text), T_RF repair, `supply_path` × 2, `min_off_stuck`, limiter bypass fault | HA entities and repairs, never on a healthy retry | — |
| **P-IR precharge / bypass (rev 11a)** | Cold starts and AC returns at 17.5 / 24 / 33 VAC, C × 0.8 / × 1.2, every source phase (zero-cross / crest). Scope line current, V_bulk, V_RPC, SD_OK, PERM, BP_CMD, VRA_A / B, BPF, LMR38020 EN, Q150a / b V_GS and V_SD. **R_PC temperature after 20 back-to-back 33 VAC cold starts.** Dips 5 / 20 / 30 / 34 / 100 ms / 1 s. **Sags to bulk 13.0 / 13.9 / 14.5 V then step to 33 VAC.** 17.5 VAC hold 1 h. First light: photodiode, held-up and rail-restart. **Fault inserts IR-1 … IR-14**, each checked for its class and diagnostic. **Bypass commanded vs conducting** shown for IR-4 | first second ≤ 16.5 VA (power meter, sliding 200 ms); closure only with V_RPC < V_SD; no re-arm at 17.5 VAC; t_rst ≤ 33.8 ms; sag recovery ≤ 16.5 VA; first light ≤ 2.0 s held-up; IR-4 dark until AC removal | > 17 VA; R_PC > 155 °C |
| P-LL-CHG, P-S2A | as rev 11 | as rev 11 | as rev 11 |
| **RAD-VA9 (release-blocking)** | rev 11, + **island off through every U90-off path (EN pulse, output short, thermal), restart off by rule**, + frame-start race at enable | as rev 11; no island-on gap | frame inside a hold; island on with ISL_OK low |

## 9. Apply touch list (after approval)

1. **Contract:** §8 / §11a rows for U118, U119, U121, U123 (bits BP_CMD, EN_LOST), U124, U130, U131, U137–U140, U142, **U151–U164, Q150a / b, Q151, Q153, Q154, Q156, Q157, Z150 / Z150b, Z151, Z152, D25, D26, D150–D155, R150 / R151, C150**, Q98, R_C. Nets: TRIP̅, OC_OK, MR̅152, HOLD_OK, U90_EN, BR_RDY, ISL_OK, EN_LOST, WIN, BP_OK, PERM, BP_CMD, BPF, SD_OK, SD_HI, VRA_A, VRA_B, Z152. LMR38020 EN holds. SHED preset = PRE_SHED. P_CAP 1.28 W. Firmware rules §4.
2. **Parts-selection:** the §5 rows and the sourcing_risk list.
3. **BOM:** out §C rows.
4. **`energy-buffer.md`:** hold-up from t_rst 33.8 ms to the closure 0.401 s (S5); FW-LL-CHG.
5. **Bench delta:** §8 rows.
6. **Models:** `va_rev11a.py` + `va_rev11.py` + `va_rev10.py` + `vadp.py` are the record.

## 10. Open items and [verify]

- **UX flag:** first light 3.21 s after a rail restart (store empty). Proposal: accept ≤ 3.3 s for a rail restart.
- **Lead / Stefan:** P_CAP on C-wire units stays at 1.28 W; the floor is met at rest awake (257). Exempting C-wire units would need a ruling on the 3.25 VA limit.
- **DP** 5.0259 VA is a model estimate; P-OC2 / P-OC5 measure the latency and the VA.
- **2N7002 V_DS** margin is +13.3 V at the 33 VAC crest with no surge margin beyond the line TVS. The TVS clamp level must be ≤ 60 V at schematic, or the chain's top element must be a 100 V part.
- **Cost:** see §5; cost-down candidates listed for the production pass.
- **[verify] (pre-freeze holds, P-OC10 / P-IR):**
  - TPS2553 V_IL and EN leakage.
  - LVC V_OL and I_off.
  - TPS389001 CT discharge on a 12 µs MR̅ pulse, t_MRW, V_POR.
  - TPS3808 hysteresis and t_PD.
  - MMBT3906 V_BE(on) range.
  - SUD50P06-15 R_DS(on) at V_GS 9.1 V hot.
  - 2N7002 R_DS(on) at V_GS 4.5 V.
  - R_PC 2512 pulse rating (0.21 J in ≈ 90 ms, repeated).
  - 74LVC2G14 thresholds at 5.1 V and 3.3 V.
  - LVC1G74 PRE̅ / CLR̅ minimum widths.
  - HC165 input clamp current from the Z152-rail signals.
  - U92 settle.
  - BAV70 V_F.
  - LMR38020 V_EN(fall) against the BAT54 + V_OL holds.
- **Stock:** §5 sourcing_risk list. Nothing ordered.
- **Not covered:** nothing here is measured, and it is not an electrical-safety claim.
