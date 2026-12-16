# Simplification study (issue #17)

Status: **plan_review, round 3 (last study round).** Round 3 applies review 7757144486 and lead ruling
7757155090: a pin contract clear of the RGB bus, a supervisor tripping at or above the S31's 3.0 V floor,
terminal states narrowed to call present / no call / unknown, corrected protection wording, the T 0.16 A
option withdrawn, hold times bounded, and the Y restart rule. Everything still conditional is in the
**schematic acceptance list (§13)**.

Round 2 reworked round 1 against review 7756400127 and lead ruling 7756410489:

- U0 (no UI store) and H0 (no hold-up) are the design. U1/H1 appear only in Appendix A.
- KISS: no new discrete logic and no hardware VA monitor.
- Datasheet worst-case values are used wherever a datasheet gives one.

This is a calculation and research study only. Nothing has been built or measured, and no KiCad file
was changed.

Evidence tags:
- **[S]** primary datasheet;
- **[C]** an earlier project calculation or bom-v0 row (cited);
- **[M]** this study's model, run on builder.mi (§14);
- **[E]** estimate, to be replaced by bench data or a schematic choice.

## 1. Short answer

- **Parts:** 553 placed parts today (rev 11f) → **160** proposed, plus 2 fuse clips and the radar
  absorber. That is −393 [M BOM]. The not-yet-built #9 LIC store (~180) is not counted on either side.
  Optional GPIO expander/ADC: +7.
- **Parts cost:** about $302 → **$136 per unit at qty 10**, and $244 → $123 at qty 100. That is −$165
  and −$120 [M BOM]; parts only, no fees.
- **Front end:**
  - F1 T0.25 A, then R_S 8.2 Ω (the BOM part), then one packaged bridge (MB2S), then the SM15T56CAY TVS
    and the 330 µF bulk cap (BOM part);
  - then an **LM5164** 100 V buck. The LM5169 cannot carry the S31 TX peak (§5.2).
  - With no overvoltage cutoff, no count/SAG/CONF logic and no hardware RMS monitor, about 120 parts
    from #8 go away.
- **Screen, no UI store (flag for Stefan):**
  - To keep worst-case steady draw ≤ 3.25 VA with every load at maximum, one resistor caps the backlight
    at **170 cd/m² modeled low case** (worst panel, worst driver tolerance). The cap is **conditional**
    on the TPS61169 V_FB maximum (specified only at T_A ≥ 25 °C) also holding cold, and on the estimated
    buck/boost efficiencies;
    a measured ≤ 3.25 VA at full backlight is acceptance item SA-1. The 170 cd/m² is **32 % below the
    250 target**, beyond the ~20 % the lead asked me to flag. A typical unit gives about 267 cd/m² (§4.1).
  - At the worst corner the 2.0 VA design draw supports almost **no continuous backlight**: 13 cd/m²
    with Wi-Fi quiet, 0 with heavy Wi-Fi. A typical unit supports 49–196 cd/m² (§4.2).
  - **Plainly:** the screen wakes at full (capped) brightness. At the worst corner that lasts about
    13 s with heavy Wi-Fi or 18 s with quiet Wi-Fi, starting from idle; a typical unit lasts about 57 s.
    After that, a continuing session has to dim. At the worst corner it dims to nearly off. A wake soon
    after the last one starts with less than the full burst.
- **Faults (flag for Stefan):** a soft internal fault behind the buck can draw **~11–12 VA**
  indefinitely at 24–33 VAC. The T 0.25 A fuse (the baseline; the T 0.16 A option is withdrawn) is not
  expected to open on it (§5.6).
  - At Sun Peaks, one faulted unit plus four healthy units (~20 VA) is over the ZSR106's 16 VA design
    limit. The ZSR's resettable fuse might then trip, dropping heat to every zone **and** the
    external low-limits, which share that 24 V. This is an open site-acceptance item.
- **Power cuts:**
  - The bulk cap carries the board for **5 ms to about 1.9 s** (bounded range, §6; 5–86 ms are
    examples). Then the supervisor resets the S31 and every output turns off on its own.
  - There is no guaranteed last-gasp message. Settings are written when they change.
  - **Y restart rule:** after any reset and after any detected supply sag, Y1 waits the full 5-minute
    minimum off. A dip the firmware misses relies on the equipment's own anti-short-cycle delay
    (install check).
- **Pins and brownout:** W/Y/G drives and WDI move to GPIO42/46/47/48, clear of the option-E RGB bus
  (GPIO8–19). The supervisor is a **TPS3851H33E** (trip 3.044–3.094 V, at or above the S31's 3.0 V
  floor); its reset holds the drive pads high-Z and the pulldowns hold every call off (§7).

## 2. The philosophy applied

From #17, hardware protects only against **fire, shock and equipment damage**, using standard parts:

- a fuse, a TVS and a series resistor;
- a supervisor with watchdog;
- the TI isolated-switch reference circuit per output;
- one W1/Y1 hardware interlock.

Firmware owns the VA budget, sense checks and alerts. There is no custom logic for double faults or
nuisance single faults.

KISS (Stefan, 2026-12-15): where an IC does the job, use it with the maker's reference circuit. Lifecycle
(EOL/NRND) blocks a part. Stock does not.

## 3. Block inventory and trade-off

The "today" counts reconcile to 553 (§10). Blocks whose rows hide passives in the bom-v0 MISC lumps are
allocated [E].

| # | Block today | Parts now → proposed | Protects against | Likelihood | Consequence if removed | Standard alternative used |
|---|---|---|---|---|---|---|
| 1 | R_S protection domain: crowbar Q95 + D22–D25 + R_CB, TCO1, RMS domain (MISC10). R_S itself is kept. | 31 → 1 | A partial internal fault drawing more than 3.25 VA without blowing the fuse | Low: needs a part failure | A faulted unit can draw ~11–12 VA until repaired (§5.6) | R_S 8.2 Ω AC05 (BOM part) + F1 T 0.25 A; coordination at schematic (SA-4) |
| 2 | #8 rev 11f VA-fault and OV logic: count/SAG/CONF, OV cutoff (U171, U181, Q162–Q165), Z152, reference, followers | 116 → 0 | Surges above the 80 V buck; VA-limit enforcement under fault | Surge: rare | None for surges inside the accepted envelope (10/1000 µs, 7.8 A, ≤ 70 °C): the TVS clamps ≤ 69.2 V, below the LM5164's 100 V | LM5164 + SM15T56CAY |
| 3 | Hold-up: TPS61094, L2, 15 F BT1, U7, Q1 | 15 → 0 | Lost state write, missed last gasp, ride-through of dips ≤ 1 s | Power cuts: common | §6, §11 | Write on change; restart rules (§12) |
| 4 | Supervisors and window watchdog: U3, U4, U5, U6, U79 | 13 → 4 | A hung MCU leaving a call on | Low | Kept, simpler | TPS3851H33EDRBR (§7) |
| 5 | Latch and gate logic: 7 × 1G74, 6 × 1G08, 10 × 1G11, 4 × 1G04, 3 × 1G32, U78, U27 | 81 → 7 | Sequencing and double-fault cases | Very low | Only W1/Y1 lockout is a damage item; it is kept | 2 × SN74LVC1G97 + 3 pulldowns |
| 6 | PF backup chain: U97, U98, D20/21, U101, MISC9 | 22 → 0 | AC-present detector failing | Very low | None: with no hold-up, outputs drop with the rail | Physics (§6) |
| 7 | AC-present comparators and hold timer: U12, U13 | 8 → 0 | Late output-off after AC loss | — | As row 6 | V_bus on the S31 ADC |
| 8 | External ADC chain: REF3125, ADS7953, 2 × OPA4388, MISC3 | 35 → 0 | Precision sense for single-fault proofs | — | Sense is narrowed (§8) | S31 SAR ADC |
| 9 | Terminal sense: 30 × 5 MΩ, taps, caps, high-ohm R (R, C, W1, Y1, G, V_bus) | 52 → 19 | Wiring check; stuck on/off; pickup proofs | — | §8 list | 4 channels + V_bus, referenced to C in firmware |
| 10 | R-feed master switch: 4th TPSI3050, 2 FETs, D6 | 10 → 0 | A shorted W1 or Y1 switch | Low | A shorted switch keeps calling until repaired | Alarm from sense; equipment's own limits |
| 11 | Status shift registers: 2 × 74HC165 | 4 → 0 | GPIO shortage | — | None | Direct GPIO (TCA6416A option) |
| 12 | Body detect: U38, D18/D19, R47/R48, J2 DET_A/DET_B | 7 → 0 | Body pulled off while live | — | None: pulling the body removes its power | — |
| 13 | #6 UI store: R90, INA186, 2 × OPA388, Q90/Q90B, TPS2553, BQ25173, TPS61021A, L90, 2 × TLV7011, C90, C91, MISC7 | 31 → 0 | Long bright sessions under 2.0 VA | — | §4 | Appendix A |
| 14 | #9 LIC store (study/store-upsize) | ~180 not built → 0 | As row 13, for 15 min | — | As row 13 | Not subtracted (§10) |
| 15 | Variants a–d | design load | S31 supply risk | — | One MCU path | S31 option E only |
| 16 | Radar hold-off: U115 + divider, U116, U117 | 7 → 0 | Radar island on before the rail is valid | Very low | None | LDO EN from a pulled-down GPIO |
| 17 | VEML7700 second footprint | 1 → 0 | OPT3001 stock | — | None (stock not a criterion) | — |
| 18 | LMR38020 80 V buck + L1 + passives | 10 → 15 | — | — | Swapped | LM5164 TI reference (§5.3) |

## 4. No UI store (U0): what the line gives the screen

Corners for every "worst" number [M §A, §B]:

- 24 and 33 VAC × 50/60 Hz;
- R_src 0.5/2.0 Ω, fuse R 0.5/0.84 Ω, R_S −5 %;
- C_bulk ±20 %;
- bridge drop at the MB2S maximum, or a low-drop 0.35 V corner [E].

Other inputs:

- Buck efficiency floor 0.75 [E]. LM5164 has no datasheet minimum; 0.75 is below the typical curves.
- Backlight boost efficiency floor 0.78 [E]. TPS61169 gives typical curves only.
- Non-LED rail load at maximum: 0.855 W [C] (awake, radar on, worst Wi-Fi TX averaged), plus
  3 × TPSI3050 VDDP at 4.65 mA. That is 3.1 mA typ [S] × 1.5, since no maximum is published [E]. Total
  **0.903 W**.

### 4.1 The backlight hardware cap (finding 1)

The TPS61169 sets I_LED = V_FB / R_SET. To guarantee the cap, the model uses:

- V_FB max 220 mV [S], with R_SET −1 %;
- LED string max V_f 6.8 V [C];
- boost η 0.78 [E] and buck η 0.75 [E].

| Item | Value [M §A] |
|---|---|
| Largest LED current with worst steady VA ≤ 3.25 | 48.8 mA |
| R_SET (E96, 1 %) | **4.64 Ω** |
| I_LED max / nominal / min | 47.9 / 44.0 / 40.1 mA |
| Worst steady VA at full backlight + 0.903 W, 24 VAC (50 Hz / 60 Hz) | 3.038 / 3.038 |
| Worst steady VA at full backlight + 0.903 W, 33 VAC (50 Hz / 60 Hz) | 3.233 / 3.234 |
| **Modeled low-case luminance**: min panel 4.25 cd/m² per mA [C], linear [E], at 40.1 mA | **170 cd/m²** (−32 % vs 250) |
| Typical luminance: 6.07 cd/m² per mA at 44.0 mA | 267 cd/m² |

**This steady result is conditional.** TI specifies the TPS61169 V_FB limits (188–220 mV) at
T_A ≥ 25 °C, not over the full operating range, and the 0.75/0.78 efficiencies are estimates; at a
0.745 buck efficiency alone the same model gives 3.253 VA (reviewer's rerun). No further analysis is done here. The check
is acceptance item **SA-1**: the worst measured input VA at full backlight is at most 3.25 VA.

The 32 % loss is several worst cases stacked. Three of them are estimates rather than datasheet limits:
the 0.75 and 0.78 efficiency floors and linear luminance. The 6.8 V string maximum is [C].

Bench-measured efficiency at the corners is the cheapest way to win brightness back. Each +0.05 on
buck η is worth roughly +40 cd/m² on the modeled low case [E]. If Stefan wants 250 cd/m² in the low case, the options are
for the lead:
1. Raise the 3.25 VA ceiling.
2. Accept typical rather than low-case brightness.
3. Re-run with bench efficiency data.

The cap holds only in normal operation. Internal faults are covered in §5.6. The window/rolling VA is
the firmware VA meter's job, per the ruling.

### 4.2 Line-only budget with Wi-Fi TX (finding 2)

Rail power available at 2.0 VA: **0.754 W at the worst corner** (33 VAC, 0.5 Ω, C −20 %) and 0.962 W nominal
(24 VAC, 2 Ω, η 0.85) [M §B].

| Case | Continuous backlight at 2.0 VA, Wi-Fi quiet | Continuous, worst TX averaged |
|---|---|---|
| Worst corner (min panel) | 13 cd/m² | **0** (the awake load with TX, 0.903 W, already exceeds 0.754 W) |
| Nominal (typical panel, LED 6.2 V, η_bl 0.85) | 196 cd/m² | 49 cd/m² |

Burst length: backlight at the hardware cap, from a settled idle-dark average (0.25 W [E]), until the
30 s VA² average reaches 2.0 VA:

| Case | VA idle | VA at cap | Full brightness from idle |
|---|---|---|---|
| Worst corner, with TX | 0.79 | 3.23 | **12.6 s** |
| Worst corner, Wi-Fi quiet | 0.79 | 2.86 | 17.8 s |
| Nominal, Wi-Fi quiet | 0.63 | 2.16 | 56.6 s |

**What this means for the screen (no firmware policy implied):**

- The screen wakes at the capped brightness: 170 cd/m² modeled low case (conditional, SA-1), ~267 typical.
- At the worst corner, full brightness lasts about 13–18 s from idle. A typical unit lasts about a
  minute.
- A session longer than that must dim:
  - at the worst corner, to nearly off (to 0 with heavy Wi-Fi);
  - on a typical unit, to about 50–200 cd/m².
- A wake soon after the previous one starts with less credit, because the 30 s average has not
  recovered.

## 5. Front end and buck

### 5.1 Topology

```
R ─ F1 T0.25 A ─ R_S 8.2 Ω AC05 ─┬─ C_IN 0.22 µF 250 V ─┬─ MB2S bridge ─┬─ D5 SM15T56CAY ─ C_BULK 330 µF 100 V ─ LM5164 ─ 3.39 V
C ─────────────────────────────── ┘                      ┘               └ (bus minus = GND)
```

The front end is F1 (2 clips counted separately), R_S, C_IN, the bridge, D5 and C_BULK: 6 placed parts.

### 5.2 LM5169 vs the TX peak: fails, so LM5164 (finding 3)

Peak rail current at the TX burst [M §F]:

| Load | Current |
|---|---|
| Awake + 3 × TPSI | 221 mA |
| S31 TX at 11b 21 dBm [S S31 v0.6 prelim] | 377 mA |
| Backlight at the cap | 127 mA |
| **Total** | **0.725 A** |

- **LM5169:** rated 0.65 A, with a high-side peak limit of min 0.71 A and a 64 ms hiccup [S SNVSBS7B].
  It fails, and would hiccup.
- **LM5164DDAR** (SNVSAU4D, Active):
  - valley limit min 0.95 A, so the current-limit estimate is 0.95 + ΔI_L/2 = **1.08 A** (an estimate,
    not a guaranteed deliverable load). At the 0.725 A load and 0.331 A p-p ripple the inductor peak is
    ~0.891 A, below the 1.25 A minimum peak limit [S];
  - valley limit with no hiccup [S].

### 5.3 LM5164 design, per TI's §8.2 equations (finding 3)

TI's only worked example (Fig. 7-1) is 12 V / 1 A. The values below follow its equations for 3.39 V
output [M §F]:

| Item | Value | Check |
|---|---|---|
| R_RON | 28.7 kΩ → f_sw 295 kHz | t_on at 100 V is 115 ns, above the 50 ns minimum [S] |
| L | 33 µH, Isat ≥ 2.0 A (MPN at schematic [E]) | ΔI_L 0.27–0.33 A over 15–69 V (37–46 % of the 0.725 A peak load) |
| C_OUT | 2 × 22 µF X7R 1210 (~36 µF effective [E]) | — |
| R_FB | 90.9 k / 49.9 k, 1 % | V_out 3.386 V; static band 3.290–3.482 V (V_REF 1.181–1.218 V [S]) |
| Type-3 ripple network: R_A 150 k, C_A 3.3 nF, C_B 330 pF C0G | FB ripple 18–22 mV | ≥ 12 mV at min V_in; C_A ≥ 1.05 nF |
| Ripple DC offset | +31 mV | Band 3.290–3.513 V |
| TX step 0 → 0.377 A | Droop ~36 mV; release overshoot ~19 mV (one-period charge estimate [E]) | Estimated dynamic band 3.254–3.532 V, inside the S31 3.0–3.6 V [S]; not validated TX transient performance (SA-3) |
| C_IN | 2 × 2.2 µF 100 V CGA6N3X7R2A225K230AB (TI's part) | — |
| C_BST | 2.2 nF | — |
| EN/UVLO | 2 resistors, on ≈ 15 V, off ≈ 14 V [E]; EN rising 1.45–1.55 V, falling 1.35–1.44 V [S] | Stops low-bulk restart at high current; divider and tolerance at schematic (SA-3) |

That is 15 placed parts. The droop is a one-switching-period charge estimate [E]. The final L/C bias
and tolerance, the actual S31 load step and the droop at the module pins are acceptance item SA-3.

### 5.4 TVS (finding 6)

- **D5 = ST SM15T56CAY** (SMC, 1500 W).
- Ratings [C rev 11f]: V_RM 48 V; V_BR min 53.3 V; V_CL 69.18 V max at 7.8 A, 10/1000 µs, ≤ 70 °C.
- **Accepted surge envelope:** 10/1000 µs pulses up to 7.8 A peak at ≤ 70 °C. Inside that envelope the
  clamp is ≤ 69.18 V, 30.8 V below the LM5164's 100 V. This is not a universal clamp; surges outside
  the envelope are not claimed.
- It stays off at the 33 VAC + 10 % crest (51.3 V).
- Rejected alternatives:
  - SMBJ45CA: V_BR min 50.0 V conducts at the crest.
  - SMBJ48CA: V_C 80.9 V at 70 °C leaves 19.1 V, under the project's 20 V headroom rule.
- **Lifecycle:** ST eStore lists the exact SM15T56CAY as Active (volume production), per the round-2
  review.

### 5.5 Switch-on [M §D]

Worst case: crest switch-on at 33 VAC, 0.5 Ω, fuse 0.5 Ω, C +20 %.

- Peak **5.2 A**.
- I²t over the first 20 ms is 0.040 A²s, 17 % of F1's typical melting I²t of 0.238 A²s [C]. That is
  favourable for one cold start; it is not a hot or repetitive no-open guarantee. The maker's
  pulse-derating check is acceptance item SA-4.
- 7.4 VA over the first second, against the 17 VA limit.
- Bridge surge rating: 35 A IFSM [S].

### 5.6 Fuse and R_S under fault (finding 6)

**F1 stays T 0.25 A (Schurter FST 0034.3111), the baseline. The T 0.16 A option is withdrawn.**

Maker data [C], stated as the makers state it:

- F1, IEC 60127-2 sheet 3 gates and Schurter's FST table. These are **pre-arcing times**, not total
  clearing times: 1.5 In holds ≥ 60 min (not an indefinite or hot-service rating); 2.1 In pre-arcing
  ≤ 120 s; 2.75 In ≤ 10 s; 4 In ≤ 3 s; 10 In ≤ 0.3 s.
- R_S, Vishay AC05 (AC05000008208JACCS): rated 5 W continuous at 40 °C (P40). The datasheet also gives a
  short-time overload **test** of 50 W for 5 s, fusing characteristics and 1.2/50 µs surge curves. The
  study does not convert these into an energy rating, and it does not claim that other pulse shapes are
  equivalent to the 50 W / 5 s test.

The rail soft fault holds the LM5164 at its current limit: valley max 1.40 A + ΔI_L/2, giving 5.4 W at
the rail [M §G].

| Fault | Corner | I_rms | × In | IEC pre-arcing gate reached | P in R_S | Line VA |
|---|---|---|---|---|---|---|
| Rail soft fault | 17.5 VAC, 2 Ω, fuse 5.2 Ω | 0.26 A | 1.06 | none (below 1.5 In) | 0.6 W | 4.5 (buck cycles on its EN UVLO) |
| Rail soft fault | 24 VAC, 2 Ω, fuse 5.2 Ω | 0.54 A | 2.14 | 2.1 In (≤ 120 s) | 2.5 W | 12.3 |
| Rail soft fault | 24 VAC, 0.5 Ω, fuse 0.5 Ω | 0.50 A | 2.01 | none guaranteed | 2.0 W | 12.0 |
| Rail soft fault | 33 VAC, either | 0.35 A | 1.40 | none (below 1.5 In) | 1.0 W | 11.4–11.5 |
| Bulk/bridge/TVS short | 17.5 VAC, 2 Ω, fuse 5.2 Ω | 0.95 A | 3.8 | 2.75 In (≤ 10 s) | 7.8 W | — |
| Bulk/bridge/TVS short | 33 VAC, 0.5 Ω, fuse 0.5 Ω | 3.28 A | 13.1 | 10 In (≤ 0.3 s) | 84 W | — |

What this shows, and what it does not:

- For the soft faults, R_S dissipates at most 2.5 W, inside the maker's 5 W continuous rating. Its
  surface temperature at 2.5 W, in the enclosure, for an unlimited time is not verified.
- For the hard shorts, R_S sees 7.8 W for up to the 10 s pre-arcing gate, or 84 W for up to the 0.3 s
  gate. Whether R_S survives until F1 opens is **not shown** by these figures. The AC05 overload test,
  fusing and surge curves are different conditions. Per the ruling there is no more coordination
  analysis in this study: the **resistor/fuse pick, with the maker's coordination data, is acceptance
  item SA-4**.
- **A soft fault is not cleared.** The unit draws ~11–12 VA until it is repaired. Firmware may see it
  (V_bus ripple, rail) and alert, but a fault in the MCU's own domain may not. Clearing it is not a
  requirement (ruling 7756410489).
- The bridge carries the soft fault at 0.73 W (+62 °C at R_θJA 85 °C/W [S]): about 105 °C junction at
  43 °C ambient before enclosure rise, against T_J 150 °C.

**Correction to round 1:** the external low-limit is wired across R–W **at the equipment on the same
24 V**. A ZSR106 fuse trip therefore removes the low-limit's heat path too. It does not "back up" a
shared 24 V trip, which matches requirements Safety, Freeze resilience, "Limits".

The ZSR106 aggregate is an **open site-acceptance item**: one faulted unit at ~12 VA plus four healthy
units at 2.0 VA, plus the ZSR's own load, exceeds the 16 VA design limit. The ZSR fuse rating is not
published.

No limited-power-source (UL 1310 / IEC 62368-1 PS1/PS2) or safety claim is made. That needs a qualified
engineer.

## 6. No hold-up (H0): what happens at a power cut

How long the rail holds from the loaded valley to the 14 V EN stop [M §E]. **These four values are
examples** at two line voltages and two loads, C −20 %, η 0.75:

| Line (example) | Full backlight + max load | Awake, backlight off |
|---|---|---|
| 17.5 VAC | 5 ms | 22 ms |
| 24 VAC | 39 ms | 86 ms |

**Bounded range [M §E]: about 5 ms to 1.9 s.**

- Lower bound, 5 ms: 17.5 VAC (the guaranteed-operation minimum), full load, C −20 %, η 0.75.
- Upper bound, 1.89 s: bulk charged to the 33 VAC + 10 % crest (51.3 V) with no bridge drop, C +20 %,
  η 1.0, and the lowest rail load, 0.25 W idle [E] plus 5 mW on the bulk. In general
  t_hold ≤ 0.483 J / P_rail, so a lower idle load would hold longer. The reviewer's illustrative
  33 VAC idle case (~1.15 s) sits inside this range.

So a dip shorter than the hold time may not reset the S31, even though a contactor on the same 24 V
may already have dropped out.

Sequence at a power cut:
1. The LM5164 stops at its EN threshold and the rail falls.
2. At 3.044–3.094 V the TPS3851H33E asserts RESET → CHIP_PU low. The S31 is still inside its
   3.0 V minimum when this happens (§7).
3. In reset the drive pads are high-Z and the 10 k pulldowns hold W/Y/G drive low, so every TPSI3050
   EN is low.
4. Below that, the TPSI3050 switches stop driving their FETs once VDDP falls through 2.35–2.75 V,
   regardless of EN [S]. The TPS3851 keeps RESET low down to its 0.8 V V_POR [S].

No firmware action is needed for outputs-off.

**Y restart rule (ruling 7757155090):**

- After **any reset**, Y1 honours the full **5-minute minimum off** before it can be called.
- After **any detected supply sag** (V_bus below its sag threshold for a half-cycle or more, or a buck
  EN stop without reset), Y1 honours the full 5-minute minimum off, counted from the sag.
- The V_bus trace is smoothed by the bulk cap, so sampling it does **not** prove that every missing
  half-cycle is seen. Where a dip may be missed, protection relies on the **equipment's own
  anti-short-cycle delay**. That is an install check (SA-8): confirm the heat pump at each site has a
  compressor anti-short-cycle delay, and record its length.
- No AC-present hardware is added.

## 7. Outputs, interlock, watchdog: pin contract and brownout (finding 4)

Outputs are 3 × TPSI3050DWZR (Active), in the TI three-wire reference circuit (R_PXFR 7.32 k, as in the
BOM). Each channel has 2 × CSD19538Q3A back-to-back, G-S zener AZ23C12, ACS diode BAS21,
CDIV1/CDIV2/C_VDDP and SMAJ48CA across the output: 10 parts per channel, 30 in total.

### 7.1 Pin contract (clear of the option-E RGB bus)

Round 2 put W/Y/G and WDI on GPIO8–11. Those are RGB DATA0–3 in the retained option-E contract
(`docs/parts-selection.md` §14.7 on hw/cr3-radar: GPIO8–19 RGB data, 35/38/39/3 more data, 40/44/45
PCLK/HS/VS, 43 DCX). That was wrong: LCD activity could drive HVAC or pet the watchdog.

Round 3 uses **GPIO42, 46, 47 and 48**. §14.7 already assigned these four pads to the safety outputs
REQ_W1/Y1/G/M, with "no strap/LCD/JTAG/USB function". The simplified design has fewer safety signals,
so the same pads carry the new ones and GPIO49–53 become spare. No I/O expander is needed.

Pad facts, ESP32-S31 datasheet v0.6 (pre-release), Table 2-1 and the IO MUX table [S]:

- GPIO42, 46 and 47: no pull at reset, input enabled after reset.
- GPIO48: no pull and no input enable, at and after reset.
- None of the four has an LCD_CAM output function. GPIO46–48 list only camera **inputs** (CAM_DATA0–2),
  and option E does not use the camera. GPIO43–45, which do have LCD sync outputs, stay with the panel.
- None is a strap (GPIO36/37/60/61), USB (33/34), flash/PSRAM (SPI pads) or JTAG (MTxx).

| Signal | S31 pad | Pad state in reset [S] | External part | Output state through reset, brownout and rail loss | Firmware duty |
|---|---|---|---|---|---|
| W_DRV | GPIO42 | no pull; high-Z | 10 k to GND | Low → U3 output low → W1 off | Drive push-pull; never with Y_DRV |
| Y_DRV | GPIO46 | no pull; high-Z | 10 k to GND | Low → U4 output low → Y1 off | as above; compressor timers (§6) |
| G_DRV | GPIO47 | no pull; high-Z | 10 k to GND, direct to TPSI EN (G) | Low → G off | — |
| WDI | GPIO48 | no pull, no IE; high-Z | 10 k to GND | Defined low while the pad is high-Z. The TPS3851 ignores WDI while RESET is asserted [S §6.3.4.2] | First falling edge within **1.36 s** (t_WD min) of RESET release, from a bootloader hook if the app starts late. Kick only on control-loop progress. |
| W1_EN | U3 SN74LVC1G97 set as A·¬B (A = W, B = Y) | V_CC 1.65–5.5 V [S] | 100 nF | W ∧ ¬Y; both high gives **both off** | — |
| Y1_EN | U4 SN74LVC1G97 set as A·¬B (A = Y, B = W) | as above | 100 nF | Y ∧ ¬W | — |
| TPSI VDDP | 3.3 V rail | UVLO rising 2.50–2.90 V, falling 2.35–2.75 V [S] | — | VDRV low in UVLO regardless of EN [S] | — |
| RESET + WDO → CHIP_PU | U2 TPS3851H33EDRBR, both open drain, wire-ORed | see §7.2 | one 10 k pull-up + the module's 1 µF EN RC | Low through brownout and for t_RST after a watchdog timeout | — |
| SET1 / CWD / MR | U2 | — | SET1 tied to VDD; CWD open; MR open (internal pull-up [S]) | Watchdog enabled at the fixed 1.36–1.84 s timeout [S Table 5.6] | — |

### 7.2 Brownout: supervisor trip at or above the S31's 3.0 V floor

The ruling offered two standard arrangements. **This study uses the supervisor.**

- **Part:** TI **TPS3851H33EDRBR** (SBVS300B, rev. June 2025; Active in TI's package addendum dated
  15-Aug-2026). It is a supervisor plus watchdog in one IC, so it replaces the TPS3828-33 one for one
  and keeps the block at 4 parts.
- **Trip:** "H" is −7 % of the 3.3 V nominal, so V_ITN = 3.069 V, ±0.8 % over −40 to 125 °C [S §5.5]:
  **3.044–3.094 V falling**. Hysteresis is 0.2–0.8 %, so release is at most 3.119 V.
  - That is at or above the S31-WROOM's 3.0 V minimum supply (the module is in spec until RESET
    asserts).
  - It is below the rail's estimated dynamic minimum of 3.254 V (§5.3), a margin of at least 160 mV, so
    a TX step does not trip it. This depends on SA-3.
  - The G version (−4 %, 3.143–3.193 V) leaves only 61 mV and is not used.
- **Watchdog:** with CWD open and SET1 high, t_WD is 1.36–1.84 s [S Table 5.6]. On a timeout, WDO goes
  low for t_RST (170–230 ms) [S]. WDO is wire-ORed with RESET onto CHIP_PU, so a timeout resets the S31.
  Wire-ORing two open-drain outputs is the maker's normal use, not new logic.
- **Reset delay:** t_RST is 170–230 ms after the rail recovers [S].
- **Through a normal brownout** (rail falling slowly through the trip): the S31 runs in spec until the
  rail reaches 3.094 V at most. RESET then asserts within about 17 µs (typical, at 2.5 % overdrive [S t_RST-DEL]). CHIP_PU goes low,
  and the pads go to their reset state (high-Z, §7.1). The 10 k pulldowns hold W_DRV/Y_DRV/G_DRV low,
  so the 1G97s and every TPSI3050 EN stay low. Below 2.35–2.75 V the TPSI3050 UVLO also forces the
  outputs off. **The round-2 gap (trip as low as 2.86 V, below the 3.0 V floor) is closed.**
- **The S31's internal brownout detector** stays at its default 2.7 V, with mode "system reset"
  [S v0.6 §4.1.4.15]. It is a backstop only and is not relied on, because the datasheet gives only the
  2.7 V default and no list of levels.
- Acceptance item SA-2: re-check the pad reset states and the 3.0 V module minimum against the final S31
  datasheet; measure the first WDI kick at under 1.36 s after RESET release; confirm on the bench that
  no kicks happen while RESET is asserted.

**Break-before-make** is a firmware dead time. Mode changes are minutes apart. The hardware interlock
covers overlapping commands.

## 8. Terminal sense, narrowed (finding 5)

There are four channels: W1, Y1, G and C. Each is 2 × 10 MΩ CRCW120610M0FKEA into the ADC node, with a
1 MΩ CRCW12061M00FKEA to GND (bus minus) and 1 nF C0G. There is no bias network. V_bus uses 1 MΩ + 47 k
+ 1 nF. That is 19 parts, unchanged.

- At 33 VAC the ADC node spans about 0–2.2 V. The S31 ADC attenuation range needs confirming at
  schematic (SA-6).
- Firmware samples the channels in one DMA scan and computes **terminal − C** sample by sample.

**Open-wire classification is dropped.** An open terminal is high impedance. About 1 µA of switch or
TVS leakage into the 21 MΩ sense path can move it by volts to tens of volts, so it need not read as
either class below. The thermostat therefore makes no claim to detect an unwired terminal.

**Three states:**

| State | Rule (thresholds are firmware parameters, set at bench [E]) |
|---|---|
| **Call present** | Sensing valid, and terminal − C follows the line in phase at ≥ 80 % of the V_bus crest for 3 or more consecutive cycles |
| **No call** | Sensing valid, and terminal − C stays ≤ 10 % of the V_bus crest for 3 or more consecutive cycles |
| **Unknown** | Anything else, or sensing not valid |

**Sensing is valid** only when all of these hold:
- V_bus is inside 17.5–33 VAC equivalent and stable;
- the C channel reads inside its expected range;
- the DMA scan completed on time;
- the terminal is configured as wired to a **supported load**.

**Supported load:** a load from the terminal to C (relay, contactor or gas-valve coil, or a zone-control
input) of ≤ 400 kΩ. The basis: with leakage ≤ 5 µA peak, the voltage across 400 kΩ is ≤ 2.0 V. That is
under the 10 % no-call threshold at the 17.5 VAC crest (2.47 V). Terminals with no load, or with a load
of unknown impedance, report **unknown**. The ZSR106 input impedance at Sun Peaks is not published, so
it is an install check (SA-8).

Firmware duties:
- **Stuck call:** commanded off but "call present" raises an alarm **only when sensing is valid**, and
  firmware then refuses the opposing call. If sensing is not valid, the terminal reports unknown and
  no alarm is raised.
- **Commissioning check:** with all outputs off, every configured terminal should read "no call".
  Anything else is reported for the installer to investigate; it is not diagnosed as an open wire.

**No-call leakage** (requirements 8 µA rms), as an implementation check:
- sense ≤ 2.2 µA peak (46.7 V / 21 MΩ);
- CSD19538 I_DSS ≤ 1 µA [C];
- SMAJ48CA I_R ≤ 1 µA [verify].

The total is < 5 µA peak at 25 °C. High temperature is unverified (SA-7). S31 pad leakage of ~50 nA
[E] gives ~50 mV of error, small against the thresholds.

Dropped (see §11):

- open-wire (load present / open) classification;
- pickup-voltage reporting;
- the 3.6 V envelope proof;
- "confirmed off" from magnitude;
- R-terminal sense;
- 1 % accuracy.

## 9. Two one-liners (finding 8)

- **Bridge:** one Vishay MB2S (doc 88661 rev 31-Oct-2025: 200 V, 0.5 A, V_F ≤ 1.0 V at 0.4 A,
  IFSM 35 A) replaces 4 × STPS3150U. It is VA-neutral: 0.754 vs 0.748 W at 2.0 VA, 1.328 vs 1.319 W at
  3.25 VA [M §C]. It costs 0.5 V of low-line bulk headroom (16.3 vs 16.8 V at 17.5 VAC) and saves 3
  parts. Lifecycle: Vishay lists the exact MB2S-E3/80 as a current catalog orderable; no NRND/EOL notice was found (round-2 review).
- **SSR vs TPSI3050:** keep the TPSI3050. It is TI's integrated isolated-switch reference. A 100 V
  PhotoMOS is not verified for 1 A plus inrush, and a 60 V AQV252G fails the 69 V clamp.

## 10. Part count and cost roll-up (finding 9)

From `docs/studies/simplify-bom.csv` through `hardware/power/simplify_bom.py` [M BOM]. Prices are bom-v0
p10/p100 where the part is on it, otherwise [E]. Parts only; this is not a pricing study.

| Block | Main parts | Placed | $ qty 10 | $ qty 100 |
|---|---|---|---|---|
| Plate | J1 WAGO 2601-3107, 7 × Mill-Max pins | 8 | 17.16 | 15.46 |
| Front end | F1 0034.3111, R_S AC05000008208JACCS, MB2S-E3/80, SM15T56CAY, EEVFK2A331M, C3216X7R2E224K160AA | 6 | 4.62 | 3.52 |
| Buck | LM5164DDAR + TI reference | 15 | 2.99 | 2.28 |
| Watchdog | TPS3851H33EDRBR + WDI 10 k + RESET/WDO 10 k + decap | 4 | 1.33 | 1.03 |
| Interlock | 2 × SN74LVC1G97DBVR + 2 decaps + 3 pulldowns | 7 | 0.25 | 0.21 |
| Outputs | 3 × TPSI3050DWZR, 6 × CSD19538Q3A, reference passives, 3 × SMAJ48CA | 30 | 20.94 | 18.21 |
| Sense | 4 channels + V_bus | 19 | 0.55 | 0.35 |
| Sensors | SHT45, OPT3001, SW1, pull-ups | 7 | 5.58 | 5.14 |
| Backlight | TPS61169DCKR + L, D, caps, R_SET 4.64 Ω | 6 | 0.66 | 0.49 |
| MCU/display | S31-WROOM-1U-N16R16V, DS1, J3, J4, ANT1, arrays, EN RC, decaps | 25 | 60.70 | 59.49 |
| Radar | A121, STM32L431, TLV75518, TCA9803, 1T45, crystal, 19 passives | 25 | 18.95 | 15.60 |
| Misc | Board ID, rail decoupling | 8 | 0.16 | 0.12 |
| **Placed total** | | **160** | **133.89** | **121.90** |
| Fuse clips (separate) | | 2 | 0.40 | 0.30 |
| Absorber (not placed, required) | | 1 | 2.00 | 1.00 |
| **Unit parts cost** | | | **136.29** | **123.20** |
| DNP | none | 0 | | |
| Options, not fitted | TCA6416A + 3; ADS7038 + 2 | +7 | | |

**Reconciliation:** the 25 baseline rows in `simplify-baseline.csv` sum to **553**, matching rev 11f
(option E pinned 437 + 116).

| Block | Today | Proposed |
|---|---|---|
| Plate | 8 | 8 |
| Front end (with the R_S domain) | 39 | 6 |
| Buck | 10 | 15 |
| Watchdog | 13 | 4 |
| Interlock | 81 | 7 |
| Outputs | 30 | 30 |
| Sense | 52 | 19 |
| Sensors | 7 | 7 |
| Backlight | 6 | 6 |
| MCU | 25 | 25 |
| Radar | 26 | 25 |
| Misc | 0 | 8 |
| Removed blocks | 256 | 0 |

The #9 LIC store is not built and is not subtracted. Cost goes from $301.77 to $136.29 at qty 10
(−$165.48) and from $243.63 to $123.20 at qty 100 (−$120.43). The TPS3851 supervisor price is an estimate [E].

The XM125 module idea from round 1 is withdrawn from this study. Its certification status and fit were
not verified.

## 11. What Stefan gives up

| Removal | Give-up (one sentence) |
|---|---|
| R_S domain + #8 logic (rows 1–2) | A unit with an internal soft fault can draw ~11–12 VA until it is repaired, and at Sun Peaks that may trip the shared ZSR fuse for every zone. |
| Hardware VA ceiling | The 3.25 VA ceiling becomes a firmware limit plus a resistor-set backlight cap, valid in normal operation only and conditional on a bench check (SA-1). |
| UI store (row 13) | Low-case brightness falls to 170 cd/m² (typical ~267), and at the worst corner sessions longer than ~13–18 s dim to nearly off. |
| Hold-up (row 3) | Dips longer than the hold time (about 5 ms to 1.9 s, depending on line and load) reboot the unit, with no guaranteed state write or last-gasp message, and every reset or detected sag costs a full 5-minute compressor wait. |
| PF and AC-present chains (rows 6–7) | A short dip may be missed, so the equipment's own anti-short-cycle delay has to cover it. |
| External ADC and old sense (rows 8–9) | There is no open-wire detection, no pickup-voltage reading, no "confirmed off" proof, no R-terminal sense, and accuracy is a few percent instead of 1 %. |
| Master switch (row 10) | A shorted W1 or Y1 switch keeps calling until repaired; when sensing is valid the thermostat alarms and refuses the opposing call, but it cannot open the switch. |
| Window watchdog (row 4) | A watchdog kicked too fast by a runaway loop is not caught; the plain timeout still is. |
| Body detect (row 12) | The device no longer knows it was pulled off the plate (it simply loses power). |
| Variants (row 15) | If the S31 slips, the MCU choice is re-planned rather than switched. |

## 12. requirements.md changes (draft for the lead) (finding 7)

This is a study section, not an edit to requirements.md.

**Functional 5:** unchanged; it already says WebSocket. Delete only the Functional 7 phrase "One HA
last-gasp event is then **attempted** on the already-open session …". Keep "HA detects the loss through
availability timeout", with ntfy from HA or a heartbeat observer.

**Functional 7, AC-loss paragraph:** replace from "On loss of 24 VAC" to "never from the loss" with:

> On loss of 24 VAC the bulk capacitor carries the board for roughly 5 ms to 2 s, depending on line
> voltage and load. The supervisor then resets the MCU, and every output turns off without firmware:
> the drive pulldowns hold the switch enables low through reset, and the switch drivers lose supply.
> There is no energy store; settings and timers are written to flash when they change, and Home
> Assistant detects the loss through its availability timeout. **Y1 restart:** after any reset, and
> after any detected supply sag, Y1 honours the full 5-minute compressor minimum-off. A dip short
> enough to be missed by the V_bus sampling relies on the equipment's own anti-short-cycle delay,
> which is an install check. Guaranteed operation at ≥ 17.5 VAC.

Delete the 15 F hold-up, the ≥ 25 % reserve, the 1.0 s W1/G ride-through, the ≤ 2.0 s AC-present
bound and the ≤ 2.6 s backup bound.

**Functional 7, design draw:** the shed order becomes "Wi-Fi power save, screen dim, screen off".

**Functional 7, ceiling:** replace "Hard ceiling (hardware) … carried by the store" with:

> **Ceiling (normal operation): ≤ 3.25 VA steady with the backlight at its hardware maximum (the
> TPS61169 current-set resistor) and every other load at maximum, confirmed by bench measurement;
> firmware keeps any 200 ms window ≤ 3.25 VA from 1 s after power-up; ≤ 17 VA in the first second.**
> Bursts above 2.0 VA are paid back under the average. An internal fault may exceed the ceiling: the
> fuse is intended to open on hard shorts, and a soft fault (up to ~12 VA) is alerted where firmware
> can see it, not prevented.

(The backlight cap is a design intent backed by a model, not a proved guarantee; the bench check is
SA-1.)

**Functional 7, consequences:** replace with:

> Full brightness is 170 cd/m² in the modeled low case (typical ~267). At the worst line corner a
> session longer than about 13–18 s from idle dims, possibly to nearly off.

Delete the store recharge, the random 0–60 s start and "hold-up cell ready in about 20 min".

**Functional 10:**
- Delete "plus a solid-state R-feed master switch".
- Delete "pickup ≥ 3.6 V peak (power-architecture envelope E1–E3)" and "A terminal is reported off only
  when …". Keep the 47 kΩ / bleed-resistor text as an installer note.
- Replace the sense sentences with:

  > W1, Y1, G and C have voltage sense referenced to C. Each wired terminal reports **call present**,
  > **no call** or **unknown**. Sensing is valid only for terminals wired to a supported load
  > (≤ 400 kΩ to C) with V_bus and the C reference in range; otherwise the terminal reports unknown.
  > A stuck call (commanded off but call present) raises an alarm only when sensing is valid. Sense
  > does not detect open wires, report pickup voltage or confirm off.

**Safety, interlock:** replace from "A shorted output switch …" with:

> A shorted output switch shows as a stuck call. When sensing is valid it is alarmed (device, HA,
> ntfy) within about 1 s and firmware refuses the opposing call; when sensing is not valid the
> terminal reports unknown. The thermostat cannot de-energise a shorted switch; the equipment's own
> controls remain the protection.

**Safety, defined off:** "…firmware hang (the hardware watchdog resets the MCU), and brownout (the
supervisor resets the MCU at or above its 3.0 V minimum supply; drive pulldowns and driver
undervoltage hold all outputs off through reset)."

**Interface contract J2:** 9 → 7 pins removes only DET_A/DET_B (pins 1 and 9). The spare adapter pins
S1/S2 (J1-6/7) stay for the v2 furnace adapter.

**Site facts, Sun Peaks:** 5 thermostats are installed, but the sizing uses 6 (12 VA at 2.0 VA, 4 VA
left of 16 VA). I propose keeping 6-unit sizing; the lead decides. Add as an open item: one faulted
unit (~12 VA) plus four healthy units exceeds 16 VA. The ZSR fuse response is a site-acceptance test.

**Install checks (new list):** heat-pump anti-short-cycle delay present (record its length); every
wired terminal reads "no call" with outputs off; the ZSR106 zone-input impedance is a supported load
(≤ 400 kΩ).

## 13. Schematic acceptance list

The study ends here (ruling 7757155090). Every item still conditional moves to this list. Each one is
checked at schematic, on the bench or at install, not in another study round. "Owner" is the role
expected to close it.

| # | Item | Acceptance criterion | Stage | Owner |
|---|---|---|---|---|
| SA-1 | LED cap and line VA (§4.1) | Worst measured input VA at full backlight, every other load at maximum, 24 and 33 VAC, cold and hot, is **≤ 3.25 VA**. If it fails, R_SET is raised. | Bench | electronics |
| SA-2 | Pins and brownout (§7) | Final S31 datasheet confirms GPIO42/46/47/48 are high-Z with no pull through reset, and the 3.0 V module minimum. On the bench, the first WDI kick lands < 1.36 s after RESET release; there are no kicks while RESET is asserted; and a slow rail ramp-down shows every TPSI EN low from the RESET edge down to 0 V. | Schematic + bench | electronics + firmware |
| SA-3 | LM5164 (§5.2–5.3) | Final L (33 µH, Isat ≥ 2 A MPN) and C_OUT with DC bias and tolerance. The rail minimum at the S31 pins under the real TX step stays above the TPS3851 trip maximum (3.094 V) with margin; the study estimate is 3.254 V. If not, C_OUT is increased. EN divider set with the 1.45–1.55 V rising and 1.35–1.44 V falling tolerances. WEBENCH/SIMPLIS or bench. | Schematic + bench | electronics |
| SA-4 | Fuse and R_S pick (§5.5–5.6) | F1 T 0.25 A baseline. The resistor/fuse pair is chosen with the makers' coordination data, so R_S survives until F1 opens on a hard short. F1 pulse derating covers repetitive hot inrush (5.2 A peak, 0.040 A²s per start). | Schematic | electronics |
| SA-5 | TVS envelope (§5.4) | The accepted envelope is 10/1000 µs, 7.8 A, ≤ 70 °C (clamp ≤ 69.18 V). Any wider surge requirement is a new decision for the lead. | Schematic | lead |
| SA-6 | S31 ADC (§8) | The attenuation range covers the 0–2.2 V sense node at 33 VAC; 5 ADC channels are available on non-conflicting pads. | Schematic | electronics |
| SA-7 | Sense leakage (§8) | Total no-call leakage < 8 µA rms at the maximum operating temperature; SMAJ48CA I_R ≤ 1 µA confirmed from the datasheet. | Schematic + bench | electronics |
| SA-8 | Install checks (§6, §8, §12) | Heat-pump anti-short-cycle delay present at each site (recorded). Terminal loads are supported (≤ 400 kΩ), including the ZSR106 zone input. All terminals read "no call" with outputs off. | Install | lead + installer |
| SA-9 | TPSI3050 VDDP current (§4) | Measured I_VDDP ≤ 4.65 mA per channel (1.5 × typ was assumed). | Bench | electronics |
| SA-10 | R_S temperature and LPS (§5.6) | R_S surface temperature at 2.5 W continuous in the enclosure, and any limited-power-source claim, get qualified review. No safety claim is made until then. | Qualified review | lead |
| SA-11 | ZSR106 aggregate (§5.6) | One faulted unit plus healthy units on the ZSR's 16 VA is a Sun Peaks site-acceptance test. | Site | lead |
| SA-12 | Efficiency and luminance (§4) | Bench buck/boost efficiency and panel luminance replace the 0.75 / 0.78 / linear estimates; brightness numbers are re-stated. | Bench | electronics + ux |
| SA-13 | Mechanical (§10) | J2 9 → 7 pins; the C90/BT1 slots and staking go away; C_BULK unchanged. | Schematic | mechanical |
| SA-14 | UX (§4) | hw-ux signs off the burst/dim behaviour and the 170 cd/m² low case against the 225 cd/m² floor. | Design | ux |

**Decisions for Stefan (not acceptance items):** the 170 cd/m² low-case brightness (−32 %, §4.1), and
the ~11–12 VA soft-fault draw (§5.6).

## 14. Evidence

- Model: `hardware/power/simplify.py` → `hardware/power/simplify.out.md`. Run on builder.mi in
  `python:3.12-slim` (`elec-simplify-model`).
- Roll-up: `hardware/power/simplify_bom.py` with `docs/studies/simplify-bom.csv` and
  `simplify-baseline.csv` → `hardware/power/simplify_bom.out.md` (`elec-simplify-bom`).
- SHA-256 values are in the #17 comment for this revision.
- These are simulations and arithmetic, not measurements.

## Appendix A. U1 / H1 (not proposed; for reference only)

- **U1, KISS EDLC store:**
  - parts: BQ25173 charger with ISET setting the line draw, 60 F HV1840-2R7606-R, TPS61021A boost into
    the TPS61169 input, all in the maker reference circuits; about 14 parts plus staking.
  - The power path is **not identified**: whether the boost and the line path can share the backlight
    input without an OR circuit is unchecked.
  - Runtimes are conditional on that. Usable energy is about 0.5 × 60 × (2.6² − 1.0²) × 0.8 ≈ 138 J.
    At the worst corner the store would supply about the backlight's full 0.42 W at the cap, so roughly
    5 min at 170 cd/m² [E].
- **H1, small hold-up:** TPS61094 + 1–5 F, maker reference, about 9 parts. It gives ride-through of
  seconds and a guaranteed state write. Runtimes are conditional on cell selection.
